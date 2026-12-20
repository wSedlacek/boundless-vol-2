#!/usr/bin/env python3
"""Pinned, lossless documentary imports; never extract or distribute a ROM.

Run from the repository root: PYTHONPATH=. python3 research/scripts/ingest_unbound_heartfelt.py
Raw downloaded files/SQLite are ignored; the lock and this importer reproduce them.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import urllib.request
import unicodedata

from research.scripts.init_db import DEFAULT_DB_PATH, init_db

LOCK = Path(__file__).with_name('comparison_sources.lock.json')
CACHE = Path('research/sources')


def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def integer(value):
    return int(str(value)) if re.fullmatch(r'\d+', str(value)) else None


def percent(value):
    try:
        return float(str(value).rstrip('%'))
    except (TypeError, ValueError):
        return None


def name_key(value):
    return ''.join(c for c in unicodedata.normalize('NFKD',value) if not unicodedata.combining(c)).casefold()


class Importer:
    def __init__(self, conn):
        self.conn = conn
        self.sources = {}
        self.files = {}
        self.locations = {}
        self.counts = {}

    def load_sources(self):
        for entry in json.loads(LOCK.read_text()):
            key = (entry['dataset_slug'], entry['source_path'])
            path = CACHE / key[0] / key[1]
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                request = urllib.request.Request(entry['source_url'], headers={'User-Agent': 'Boundless-research'})
                content = urllib.request.urlopen(request, timeout=90).read()
                if hashlib.sha256(content).hexdigest() != entry['sha256']:
                    raise ValueError(f'Source checksum mismatch: {key}')
                path.write_bytes(content)
            content = path.read_bytes()
            if hashlib.sha256(content).hexdigest() != entry['sha256']:
                raise ValueError(f'Cached source checksum mismatch: {path}')
            self.files[key] = content.decode('utf-8-sig')
            columns = list(entry)
            self.conn.execute(
                f"INSERT INTO research_import_sources ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)}) "
                'ON CONFLICT(dataset_slug,source_path) DO UPDATE SET '
                + ','.join(f'{k}=excluded.{k}' for k in columns if k not in ('dataset_slug', 'source_path')),
                list(entry.values()),
            )
            sid = self.conn.execute('SELECT id FROM research_import_sources WHERE dataset_slug=? AND source_path=?', key).fetchone()[0]
            self.sources[key] = sid
            self.conn.execute('DELETE FROM research_source_records WHERE source_id=?', (sid,))

    def raw(self, source, kind, key, value):
        self.conn.execute('INSERT INTO research_source_records VALUES (?,?,?,?)',
                          (self.sources[source], kind, str(key), dump(value)))

    def location(self, hack, name):
        if not name:
            return None
        key = (hack, name)
        if key not in self.locations:
            self.conn.execute('INSERT OR IGNORE INTO locations(hack_id,name) VALUES (?,?)', key)
            self.locations[key] = self.conn.execute('SELECT id FROM locations WHERE hack_id=? AND name=?', key).fetchone()[0]
        return self.locations[key]

    def hack(self, slug, name, base, gen, dex, version, modes, source):
        self.conn.execute('DELETE FROM hacks WHERE slug=?', (slug,))
        return self.conn.execute('''INSERT INTO hacks
            (slug,name,base_game,base_gen,dex_gen_max,category,version,difficulty_modes,source_url,level_cap_style)
            VALUES (?,?,?,?,?,'enhancement',?,?,?,'mode_dependent')''',
            (slug, name, base, gen, dex, version, dump(modes), source)).lastrowid

    def item(self, hack, source, key, name, location, method, condition='', cost=None,
             currency=None, badges=None, status='documented'):
        self.conn.execute('''INSERT INTO item_availability
            (hack_id,source_id,source_key,item_name,location,obtain_method,cost_amount,
             cost_currency,badge_requirement,condition_note,evidence_status)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
            (hack,self.sources[source],str(key),name,location,method,cost,currency,badges,condition,status))

    def species(self, hack, name, dex, stats, types, abilities, hidden, notes):
        assert len(stats) == 6 and all(isinstance(v, int) for v in stats), name
        self.conn.execute('''INSERT INTO species_changes
            (hack_id,species_name,dex_number,hp_new,atk_new,def_new,spa_new,spd_new,spe_new,
             bst_new,type1_new,type2_new,ability1_new,ability2_new,hidden_abil_new,notes)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (hack,name,dex,*stats,sum(stats),types[0] if types else None,
             types[1] if len(types)>1 else None,*(abilities+['',''])[:2],hidden,notes))

    def learn(self, hack, name, move, method, level=None, code=''):
        if move:
            self.conn.execute('''INSERT INTO pokemon_learnsets
                (hack_id,species_name,move_name,learn_method,learn_level,source_code)
                VALUES (?,?,?,?,?,?)''', (hack,name,move,method,level,code))

    def encounter(self, hack, location, method, slot, name, low, high, rate, note):
        method={'Wild':'land','Tree':'headbutt','Rock':'rock_smash','Raid Den':'raid'}.get(method,method)
        method=method.lower().replace(' ','_')
        self.conn.execute('''INSERT INTO encounters
            (hack_id,location_id,method,slot_index,species_name,min_level,max_level,encounter_rate,condition_note)
            VALUES (?,?,?,?,?,?,?,?,?)''',
            (hack,self.location(hack,location),method,slot,name,low,high,rate,note))

    def trainer(self, hack, key, name, location, mode, milestone, category, battle_format, optional, note, cls=None):
        category={'Gym Leader':'gym','Rival':'rival','Boss Wild Battle':'boss_wild',
                  'Trainer Battle':None,'Mega Trainer':'miniboss','Other Boss':'miniboss',
                  'Pokémon League':'champion' if name=='Jax' else 'e4',
                  'Title Defense':'champion','Battleground':'rematch',
                  'Team Shadow':'evil_boss','Team Light of Ruin':'evil_boss'}.get(category,category)
        return self.conn.execute('''INSERT INTO trainers
            (hack_id,trainer_key,trainer_name,trainer_class,location_id,difficulty_mode,
             is_milestone,milestone_type,battle_format,is_mandatory,context_notes)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
            (hack,key,name,cls,self.location(hack,location),mode,int(milestone),category,
             battle_format,0 if optional else None,note)).lastrowid

    def mon(self, trainer, slot, name, level, held, ability, moves, note, nature=None, evs=None):
        assert isinstance(level, int) and 1 <= level <= 100, (name, level)
        assert len(moves) <= 4, (name, moves)
        self.conn.execute('''INSERT INTO trainer_pokemon
            (trainer_id,slot_index,species_name,level,held_item,ability,move1,move2,move3,move4,notes,nature,evs)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (trainer,slot,name,level,held or None,ability or None,*(moves+[None]*4)[:4],note,nature,evs))

    def design_note(self, hack, topic, title, summary, source):
        self.conn.execute('''INSERT INTO design_notes
            (hack_id,topic,title,summary,source_url,source_type) VALUES (?,?,?,?,?,'research_analysis')''',
            (hack,topic,title,summary,self.conn.execute('SELECT source_url FROM research_import_sources WHERE id=?',
                                                      (self.sources[source],)).fetchone()[0]))

    def heartfelt(self):
        prefix = 'Docs/Player-Guide/site/'
        source = ('heartfelt', prefix+'index.html')
        text = self.files[source]
        start = text.index('window.GUIDE_DATA=')+len('window.GUIDE_DATA=')
        data = json.JSONDecoder().raw_decode(text, start)[0]
        species_by_icon = {m['icon']:m['name'] for m in data['pokedex']['pokemon']}
        release = json.loads(self.files[('heartfelt',prefix+'release.json')])
        self.raw(('heartfelt',prefix+'release.json'),'release','metadata',release)
        hack = self.hack('heartfelt_gold','Pokemon Heartfelt Gold','HeartGold',4,9,'1.0.15',['Default'],
                         'https://github.com/Trinsic64/Heartfelt-Gold')
        for trainer in data['trainers']:
            self.raw(source,'trainer',trainer['id'],trainer)
            tid = self.trainer(hack,str(trainer['id']),trainer['name'],trainer['location'],
                               'Default',trainer['major'] or trainer['bonus'],'bonus' if trainer['bonus'] else None,
                               'Unknown',trainer['bonus'] or trainer['rematch'],dump({k:v for k,v in trainer.items() if k!='team'}),trainer['class'])
            for slot, mon in enumerate(trainer['team'],1):
                self.mon(tid,slot,mon['name'],integer(mon['level']),mon.get('held'),mon.get('ability'),mon['moves'],dump(mon))
            cap = re.search(r'sets the level cap to (\d+)',trainer.get('storyNote',''))
            if cap:
                self.conn.execute('''INSERT INTO progression_caps
                    (hack_id,trainer_id,source_id,event_key,event_name,cap_after_victory,condition_note)
                    VALUES (?,?,?,?,?,?,?)''',
                    (hack,tid,self.sources[source],str(trainer['id']),trainer['name'],int(cap[1]),trainer['storyNote']))
        # Rematches have their own CSV and are not included in GUIDE_DATA.trainers.
        src = ('heartfelt',prefix+'Rematch-Trainers.csv')
        grouped = {}
        for index,row in enumerate(csv.DictReader(io.StringIO(self.files[src]))):
            self.raw(src,'trainer_slot',index,row)
            grouped.setdefault(row['Trainer ID'],[]).append(row)
        for key,rows in grouped.items():
            row=rows[0]
            tid=self.trainer(hack,key,row['Trainer'],row['Location'],'Default',bool(row['Major battle']),
                             'rematch','Unknown',True,dump(row))
            for row in rows:
                self.mon(tid,int(row['Party slot']),species_by_icon.get(row['Pokémon icon'],row['Pokémon']),int(row['Level']),row['Held item'],row['Ability'],
                         row['Moves'].split('; ') if row['Moves'] else [],dump(row))
        machines=data['pokedex']['machineMoves']
        for mon in data['pokedex']['pokemon']:
            self.raw(source,'species',mon['token'],mon)
            self.species(hack,mon['name'],mon['dexNumber'],mon['stats'],mon['types'],mon['abilitySlots'],mon['hidden'],'Configured v31 guide data, not a vanilla diff')
            for level,move in mon['level']: self.learn(hack,mon['name'],move,'level_up',level)
            for method in ['egg','tutor']:
                for move in mon[method]: self.learn(hack,mon['name'],move,method)
            for code in mon['machines']:
                self.learn(hack,mon['name'],machines[code],'hm' if code.startswith('HM') else 'tm',code=code)
        for i,evo in enumerate(data['evos']):
            self.raw(source,'evolution',i,evo)
            self.conn.execute('''INSERT INTO pokemon_evolutions
                (hack_id,from_species,to_species,evo_method,evo_param) VALUES (?,?,?,?,?)''',
                (hack,evo['from'],evo['to'],evo['method'],evo['requirement']))
        for filename in ['Wild-Grass.csv','Wild-Surfing-Fishing.csv','Wild-Headbutt-Rock-Smash.csv']:
            src=('heartfelt',prefix+filename)
            for i,row in enumerate(csv.DictReader(io.StringIO(self.files[src]))):
                self.raw(src,'encounter',i,row)
                self.encounter(hack,row['Area'],row['Method'],i,row['Pokémon'],integer(row['Min level']),integer(row['Max level']),
                               percent(row['Slot share']),dump(row))
                for field in ['Common held','Rare held']:
                    if row.get(field) and row[field]!='No item':
                        self.item(hack,src,f'{i}:{field}',row[field],row['Area'],'wild_held',
                                  dump({'holder':row['Pokémon'],'slot':field,'time':row['Time'],'method':row['Method']}),status='configured_held_slot; probability not inferred')
        for i,row in enumerate(data['statics']):
            self.raw(source,'static',i,row)
            self.encounter(hack,row['area'],'static',i,row['name'],integer(row['level']),integer(row['level']),None,dump(row))
        for filename,method,status,loc in [
            ('Release-v22-Ground-Pickups.csv','ground_pickup','v22 event evidence carried forward by v1.0.15 manifest','Area'),
            ('Release-v22-Script-Item-Interactions.csv','script_interaction','script operand only; reachability unproven','Map areas using bank'),
            ('Marts-and-Department-Stores.csv','mart_purchase','configured shop stock; story state may apply','Shop'),
            ('Item-Locations.csv','historical_reference','historical; excluded from current availability','Location / holder')]:
            src=('heartfelt',prefix+filename)
            for i,row in enumerate(csv.DictReader(io.StringIO(self.files[src]))):
                self.raw(src,'item',i,row)
                if method=='historical_reference': continue
                self.item(hack,src,i,row['Item'],row[loc],method,dump(row),integer(row.get('Price')),
                          'pokedollars' if row.get('Price') else None,integer(row.get('Badges required')),status)
        self.counts['heartfelt_guide']=data['counts']
        for topic,title,summary in [
            ('level_curve','Cap windows leave room above regular bosses',
             'In guide order, incoming caps from Bugsy through Pryce exceed the regular ace by two and match the bonus ace. These are roster relationships, not proof of optional battle timing or nonlinear scaling.'),
            ('encounters','Route 32 offers a themed preparation pool',
             'Grass shares total 30% for Electrike/Mareep/Shinx and 40% for Spearow/Rookidee/Starly/Fletchling. Candidate Bugsy preparation, subject to move/evolution access.'),
            ('items','Training and battle tradeoffs in early route pickups',
             'Carried-forward event evidence places Lucky Egg on Route 29 and Life Orb/Shell Bell on Route 32. Exact coordinates and event identifiers are retained in item_availability; reachability is not playtested.'),
            ('trainers','Morty and Joey illustrate item/ability purposes',
             'Morty uses Power Herb with charge moves and status plus Hex. Joey rematch 279 uses Guts/Flame Orb and Simple/Swords Dance. Rematch stage labels do not establish early access.'),
        ]:
            self.design_note(hack,topic,title,summary,source)

    def unbound(self):
        source=('unbound','data/guide-data.json')
        data=json.loads(self.files[source])
        hack=self.hack('pokemon_unbound','Pokemon Unbound','FireRed',3,8,'2.1.1.1',
                       ['Vanilla','Difficult','Expert','Insane'],'https://github.com/Skeli789/Dynamic-Pokemon-Expansion/tree/Unbound')
        config_source=('unbound','config/game-config.json')
        config=json.loads(self.files[config_source])
        badges={name_key(b['leader']):b for b in config['badges']}
        for badge in config['badges']:
            self.raw(config_source,'badge_cap',badge['id'],badge)
        moves={m['id']:m['name'] for m in data['moves']}
        machine_codes={item['unboundMachine']['moveId']:item['unboundMachine']['code']
                       for item in json.loads(self.files[('unbound','data/items-data.json')]) if item.get('unboundMachine')}
        pokemon={m['id']:m['key'] for m in data['pokemon']}
        for mon in data['pokemon']:
            self.raw(source,'species',mon['id'],mon)
            verify=mon.get('hackVerification',{})
            if all(verify.get(k) for k in ('stats','types','abilities')):
                hp,atk,df,spe,spa,spd=mon['stats']
                self.species(hack,mon['key'],mon['dexId'],[hp,atk,df,spa,spd,spe],mon['types'],
                             [a['name'] for a in mon['abilities'] if not a['hidden']],
                             next((a['name'] for a in mon['abilities'] if a['hidden']),None),dump(verify))
            for method,check in [('level','levelCompatibility'),('egg','eggCompatibility'),('tm','tmCompatibility'),('tutor','tutorCompatibility')]:
                if not verify.get(check): continue
                for entry in mon['learnset'].get(method,[]):
                    mid=entry['moveId'] if isinstance(entry,dict) else entry
                    if mid not in moves: raise ValueError(f'Unresolved move ID {mid}')
                    code=machine_codes.get(mid,'') if method=='tm' else ''
                    learn_method='level_up' if method=='level' else 'hm' if code.startswith('HM') else method
                    self.learn(hack,mon['key'],moves[mid],learn_method,
                               entry.get('level') if isinstance(entry,dict) else None,code)
            for i,evo in enumerate(mon['evolutions']):
                self.conn.execute('''INSERT INTO pokemon_evolutions
                    (hack_id,from_species,to_species,evo_method,evo_param) VALUES (?,?,?,?,?)''',
                    (hack,mon['key'],pokemon[evo['targetId']],'documented',evo['method']))
        for move in data['moves']:
            self.raw(source,'move',move['id'],move)
            # Baseline-only move definitions are retained raw, never asserted as hack data.
            if 'power' not in move['_provenance']['overriddenFields']: continue
            self.conn.execute('''INSERT INTO move_changes
                (hack_id,move_name,type_new,category_new,power_new,accuracy_new,pp_new,priority_new,effect_new,notes)
                VALUES (?,?,?,?,?,?,?,?,?,?)''',
                (hack,move['name'],move['type'],move['category'],move['power'],move['accuracy'],move['pp'],move['priority'],move['description'],dump(move['_provenance'])))
        for loc in data['locations']:
            self.raw(source,'location',loc['name'],loc)
            # Lists repeat all-day species in day and night: deduplicate exact
            # records across display buckets, preserving explicit period/subarea.
            seen=set()
            for period in ('day','night'):
                for row in loc.get(period,[]):
                    key=dump(row)
                    if key in seen: continue
                    seen.add(key)
                    self.encounter(hack,loc['name'],row.get('rod') or row['method'],len(seen),row['pokemon'],None,None,
                                   None,dump({'display_period':period,**row}))
        src=('unbound','data/battle-data.json')
        battles=json.loads(self.files[src])
        self.raw(src,'metadata','meta',battles['meta'])
        for battle in battles['battles']:
            self.raw(src,'trainer',battle['id'],battle)
            for mode in battle.get('modes',[battle.get('mode')]):
                tid=self.trainer(hack,battle['id'],battle['trainer'],battle['location'],mode,
                                 battle['boss'],battle['category'],'Double' if battle['doubleBattle'] else 'Single',
                                 battle['rematch'],dump({k:v for k,v in battle.items() if k!='team'}))
                if battle['category']=='Gym Leader' and not battle['rematch'] and name_key(battle['trainer']) in badges:
                    badge=badges[name_key(battle['trainer'])]
                    cap=badge['levelCaps']['vanilla' if mode=='Vanilla' else 'higherDifficulties']
                    self.conn.execute('UPDATE trainers SET level_cap=?,split_index=? WHERE id=?',
                                      (cap,int(badge['id'])-1,tid))
                for slot,mon in enumerate(battle['team'],1):
                    held=mon['heldItem']
                    if mon.get('heldItemModes') and mode not in mon['heldItemModes']: held=None
                    evs=mon.get('evs')
                    self.mon(tid,slot,mon['name'],mon['level'],held,mon['ability'],mon['moves'],dump(mon),mon.get('nature'),dump(evs) if evs else None)
        src=('unbound','data/items-data.json')
        for item in json.loads(self.files[src]):
            self.raw(src,'item',item['key'],item)
            documented='locations' in item['_provenance']['overriddenFields']
            if documented:
                for i,loc in enumerate(item['locations']):
                    self.item(hack,src,f'{item["key"]}:loc:{i}',item['name'],loc,'documented_location',
                              status='community documentation; exact access not inferred')
            for i,cost in enumerate(item.get('costs',[])):
                if cost.get('location')=='Mainline baseline': continue
                self.item(hack,src,f'{item["key"]}:cost:{i}',item['name'],cost.get('location','Unspecified'),
                          'documented_shop',dump(cost),cost['amount'],cost['currency'])
            machine=item.get('unboundMachine')
            if machine and documented:
                for loc in item['locations']:
                    self.conn.execute('''INSERT INTO tm_availability
                        (hack_id,move_name,machine_type,code,location,obtain_method,investment_tier,prereq_notes,cost_amount,cost_currency)
                        VALUES (?,?,?,?,?,'documented_location',?, ?,NULL,'unknown')''',
                        (hack,item['move'],machine['code'][:2],machine['code'],loc,0,
                         'Investment tier 0 = unclassified; see item_availability for documented costs.'))
        src=('unbound','data/acquisition-data.json')
        acquisition=json.loads(self.files[src])
        for kind in ('special','gifts','trades','raids'):
            for i,row in enumerate(acquisition[kind]):
                self.raw(src,kind,i,row)
                self.encounter(hack,row['location'],row['method'],i,row['pokemon'],row.get('levelMin'),row.get('levelMax'),None,dump(row))
                for j,drop in enumerate(row.get('drops',[])):
                    self.item(hack,src,f'{kind}:{i}:{j}',drop['item'],row['location'],'raid_drop',
                              dump({'pokemon':row['pokemon'],'stars':row['starTier'],'requirements':row.get('requirement'),
                                    'availability':row.get('availability'),'drop':drop}),status='per raid species/star tier; not unique physical pickups')
        self.counts['unbound_source_battles']=len(battles['battles'])
        for topic,title,summary,src in [
            ('trainers','Galavan Expert integrates field, ability and speed control',
             'The documented Electric/Steel Magnet Rise field lets Heatproof Bronzong cover Fire while field protection handles Ground. Mental Herb, Trick Room and lead Protect support a slow-team doubles plan.',('unbound','data/battle-data.json')),
            ('encounters','Routes 3 and 8 maintain distinct habitat identities',
             'Route 3 land entries emphasize waterside species; Route 8 emphasizes cold habitat species. Time qualifiers are retained and neither rates nor levels are invented.',source),
            ('items','Rewards can improve persistent preparation tools',
             'Notebook is a Dresco Basic Literacy quest reward; Route 2 Lopunnite rewards Mega Trainers. Locations alone do not establish first-visit availability.',('unbound','data/items-data.json')),
        ]:
            self.design_note(hack,topic,title,summary,src)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',default=DEFAULT_DB_PATH)
    args=parser.parse_args()
    conn=init_db(args.db)
    try:
        with conn:
            importer=Importer(conn)
            importer.load_sources()
            importer.heartfelt()
            importer.unbound()
            violations=conn.execute('PRAGMA foreign_key_check').fetchall()
            if violations: raise ValueError(violations)
        print(json.dumps(importer.counts,indent=2))
        for row in conn.execute('''SELECT h.slug, COUNT(DISTINCT t.id), COUNT(tp.id)
            FROM hacks h JOIN trainers t ON t.hack_id=h.id JOIN trainer_pokemon tp ON tp.trainer_id=t.id
            WHERE h.slug IN ('heartfelt_gold','pokemon_unbound') GROUP BY h.id'''):
            print(row)
    finally:
        conn.close()


if __name__=='__main__':
    main()
