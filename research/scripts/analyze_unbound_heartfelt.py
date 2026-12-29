#!/usr/bin/env python3
"""Generate documentary statistics, inspectable case studies, and a chart artifact."""
import argparse
import html
import json
from pathlib import Path
import sqlite3

from research.scripts.init_db import DEFAULT_DB_PATH

OUT = Path('research/notes/other_hacks')
SLUGS = ('heartfelt_gold', 'pokemon_unbound')


def rows(conn, query, params=()):
    return [dict(r) for r in conn.execute(query, params)]


def table(records, columns):
    def cell(value):
        return str('unknown' if value is None else value).replace('|', '\\|').replace('\n', ' ')
    return '\n'.join(['| '+' | '.join(columns)+' |', '| '+' | '.join('---' for _ in columns)+' |']+
                     ['| '+' | '.join(cell(row.get(col)) for col in columns)+' |' for row in records])


def team(conn, slug, key, mode):
    found=rows(conn,'''SELECT t.id,t.trainer_key,t.trainer_name,t.difficulty_mode,l.name location,t.context_notes
        FROM trainers t JOIN hacks h ON h.id=t.hack_id LEFT JOIN locations l ON l.id=t.location_id
        WHERE h.slug=? AND t.trainer_key=? AND t.difficulty_mode=?''',(slug,key,mode))
    assert len(found)==1,(slug,key,mode)
    result=found[0]
    result['team']=rows(conn,'''SELECT slot_index,species_name,level,held_item,ability,nature,evs,move1,move2,move3,move4,notes
        FROM trainer_pokemon WHERE trainer_id=? ORDER BY slot_index''',(result['id'],))
    del result['id']
    return result


def gather(conn):
    result={'coverage':{},'battle_groups':[],'routes':[],'case_teams':[],'caps':[]}
    for slug in SLUGS:
        hid=conn.execute('SELECT id FROM hacks WHERE slug=?',(slug,)).fetchone()[0]
        coverage={}
        for name in ['species_changes','move_changes','pokemon_learnsets','pokemon_evolutions','locations','encounters','trainers','item_availability','progression_caps','design_notes']:
            coverage[name]=conn.execute(f'SELECT COUNT(*) FROM {name} WHERE hack_id=?',(hid,)).fetchone()[0]
        coverage['source_battle_records']=conn.execute('''SELECT COUNT(*) FROM research_source_records r
            JOIN research_import_sources s ON s.id=r.source_id WHERE s.dataset_slug=? AND record_kind='trainer' ''',
            ('heartfelt' if slug=='heartfelt_gold' else 'unbound',)).fetchone()[0]
        result['coverage'][slug]=coverage
        # Unbound shared regular teams are expanded to modes in SQL, but the
        # report separates mode views and never adds them as unique trainers.
        for group in rows(conn,'''SELECT difficulty_mode, CASE
            WHEN ?='heartfelt_gold' AND (json_extract(context_notes,'$.rematch')=1 OR json_extract(context_notes,'$."Rematch type"') IS NOT NULL) THEN 'Rematch'
            WHEN ?='heartfelt_gold' AND json_extract(context_notes,'$.bonus')=1 THEN 'Bonus'
            WHEN ?='heartfelt_gold' THEN 'Main / special'
            WHEN json_extract(context_notes,'$.category')='Trainer Battle' THEN 'Regular (minimum levels)'
            WHEN json_extract(context_notes,'$.category')='Boss Wild Battle' THEN 'Boss wild'
            ELSE 'Documented bosses / specials' END cohort,
            COUNT(*) battles FROM trainers WHERE hack_id=? GROUP BY difficulty_mode,cohort''', (slug,slug,slug,hid)):
            # Compute each cohort in Python to keep the grouping definition identical.
            selected=[]
            for t in rows(conn,'SELECT * FROM trainers WHERE hack_id=? AND difficulty_mode=?',(hid,group['difficulty_mode'])):
                note=json.loads(t['context_notes'])
                cohort=('Rematch' if note.get('Rematch type') or note.get('rematch') else 'Bonus' if note.get('bonus') else 'Main / special') if slug=='heartfelt_gold' else (
                    'Regular (minimum levels)' if note.get('category')=='Trainer Battle' else 'Boss wild' if note.get('category')=='Boss Wild Battle' else 'Documented bosses / specials')
                if cohort==group['cohort']: selected.append(t['id'])
            # CSV rematches use a different raw shape from HTML.
            if not selected: continue
            sizes=[];mons=[]
            for tid in selected:
                members=rows(conn,'SELECT * FROM trainer_pokemon WHERE trainer_id=?',(tid,))
                sizes.append(len(members));mons.extend(members)
            n=len(mons)
            result['battle_groups'].append(dict(hack=slug,mode=group['difficulty_mode'],cohort=group['cohort'],
                battles=len(selected),members=n,avg_team=round(n/len(selected),2),six_mon_pct=round(100*sizes.count(6)/len(sizes),1),
                held_documented_pct=round(100*sum(bool(m['held_item']) for m in mons)/n,1),
                moves_documented_pct=round(100*sum(bool(m['move1']) for m in mons)/n,1)))
        coverage['item_methods']=rows(conn,'''SELECT obtain_method,COUNT(*) records,COUNT(DISTINCT item_name) items
            FROM item_availability WHERE hack_id=? GROUP BY obtain_method''',(hid,))
        coverage['encounter_coverage']=rows(conn,'''SELECT method,COUNT(*) records,COUNT(min_level) known_levels,
            COUNT(encounter_rate) known_rates FROM encounters WHERE hack_id=? GROUP BY method''',(hid,))
    for slug,names,method in [('heartfelt_gold',['Route 29','Route 32','Route 34'],'grass'),
                             ('pokemon_unbound',['Route 2','Route 3','Route 8'],'land')]:
        for name in names:
            entries=rows(conn,'''SELECT e.method,e.slot_index,e.species_name,e.min_level,e.max_level,
                e.encounter_rate,e.condition_note FROM encounters e JOIN hacks h ON h.id=e.hack_id
                JOIN locations l ON l.id=e.location_id WHERE h.slug=? AND l.name=? AND e.method=? ORDER BY e.slot_index''',(slug,name,method))
            assert entries,(slug,name)
            species=sorted(set(e['species_name'] for e in entries))
            levels=[e['min_level'] for e in entries if e['min_level'] is not None]
            rates=[e['encounter_rate'] for e in entries if e['encounter_rate'] is not None]
            result['routes'].append(dict(hack=slug,route=name,method=method,records=len(entries),species=len(species),
                min_level=min(levels) if levels else None,max_level=max(e['max_level'] for e in entries) if levels else None,
                min_share=min(rates) if rates else None,species_list=species,entries=entries))
    keys=[('heartfelt_gold','21','Default'),('heartfelt_gold','739','Default'),('heartfelt_gold','31','Default'),
          ('heartfelt_gold','279','Default'),('heartfelt_gold','245','Default'),
          ('pokemon_unbound','expert-gym-leaders-01','Expert'),('pokemon_unbound','expert-gym-leaders-04','Expert'),
          ('pokemon_unbound','expert-gym-leaders-06','Expert')]
    result['case_teams']=[team(conn,*key) for key in keys]
    result['caps']=rows(conn,'''SELECT p.event_key,p.event_name,p.cap_after_victory,p.condition_note
        FROM progression_caps p JOIN hacks h ON h.id=p.hack_id WHERE h.slug='heartfelt_gold' ORDER BY p.id''')
    result['cap_windows']=[]
    previous_cap=None
    for regular,bonus in [('20','738'),('21','739'),('30','740'),('31','741'),('34','742'),('33','743'),('32','744'),('35','745')]:
        main=team(conn,'heartfelt_gold',regular,'Default');extra=team(conn,'heartfelt_gold',bonus,'Default')
        after=next(c['cap_after_victory'] for c in result['caps'] if c['event_key']==regular)
        ace=max(m['level'] for m in main['team']);bonus_ace=max(m['level'] for m in extra['team'])
        result['cap_windows'].append(dict(boss=main['trainer_name'],incoming_cap_on_guide_order=previous_cap,
            regular_ace=ace,bonus_ace=bonus_ace,cap_after_win=after,
            incoming_margin=previous_cap-ace if previous_cap is not None else None))
        previous_cap=after
    result['sources']=rows(conn,'''SELECT dataset_slug,source_path,source_url,revision,sha256,version,authority
        FROM research_import_sources ORDER BY dataset_slug,source_path''')
    result['unbound_cap_windows']=[]
    for row in rows(conn,'''SELECT payload FROM research_source_records r JOIN research_import_sources s ON s.id=r.source_id
        WHERE s.dataset_slug='unbound' AND r.record_kind='badge_cap' ORDER BY CAST(r.record_key AS INTEGER)'''):
        badge=json.loads(row['payload'])
        result['unbound_cap_windows'].append(dict(gym=int(badge['id']),leader=badge['leader'],
            vanilla_cap=badge['levelCaps']['vanilla'],higher_difficulty_cap=badge['levelCaps']['higherDifficulties'],
            hm_unlock=badge['hmUnlock'],tm_reward=badge['rewardTm']))
    return result


def report(conn,data):
    lines=['# Unbound and Heartfelt Gold — Database Statistics and Design Case Studies','',
        'Generated by `research/scripts/analyze_unbound_heartfelt.py` from the pinned documentary imports. '
        'These statistics describe documented configurations, not measured battle difficulty or playtest quality.','',
        '## Coverage and interpretation','',
        '- **Heartfelt Gold 1.0.15:** primary guide data, two camera variants with matching gameplay; ground-item evidence carries forward from v22. '
        'Main/special battles, optional bonuses, and phone/Dojo rematches are separate cohorts.',
        '- **Unbound 2.1.1.1:** community WIP trainer workbooks and location data, plus pinned DPE/CFRU engine definitions. '
        'There are 705 source battle records: 419 regular records shared across four modes and 286 mode-specific boss/special records. '
        'The database expands shared records for per-mode queries (1,962 battle-mode rows), not 1,962 unique encounters. '
        'Boss-wild records are explicitly separated from trainers.',
        '- Unbound regular levels are **minimums**, not fixed battle levels. Most regular moves/abilities and all ordinary wild levels/rates are undocumented here; '
        'NULL means unknown. Vanilla boss coverage contains only eight Gym rosters. Conditional Gen 8 replacements remain alternatives in raw records, not extra party slots.',
        '- Species/form counts include configured engine entries, not a claim of obtainable species. `species_changes` stores current definitions with old values NULL; '
        'these imports do not claim every definition changed from vanilla. Baseline-only Unbound move definitions/prices are excluded from hack assertions.',
        '- Item rows are opportunities or evidence records: raid drops repeat across species/star tiers, held slots repeat across encounter methods, and shop rows repeat by store/state. '
        'They must not be summed as unique physical placements. Script-only interactions do not prove reachability. Historical Heartfelt item lists are retained raw and excluded from current availability.','']
    coverage=[]
    for slug,c in data['coverage'].items():
        coverage.append(dict(hack=slug,species_forms=c['species_changes'],learnset_links=c['pokemon_learnsets'],
                             evolution_links=c['pokemon_evolutions'],encounter_records=c['encounters'],battle_mode_rows=c['trainers'],cap_events=c['progression_caps']))
    lines += [table(coverage,list(coverage[0])),'','## Team statistics','',
              'Held-item percentages count documented nonempty slots, not confirmed absence in undocumented slots. '
              'Move coverage counts slots with at least one documented move; it does not imply four known moves. '
              'Each Unbound regular cohort is the same source roster viewed under that mode, including mode-specific item restrictions.','',
              table(data['battle_groups'],list(data['battle_groups'][0])),'','## Heartfelt cap windows','',
              'Incoming caps below follow the guide’s suggested Johto order. They are not a proof that alternate branch orders scale correctly. '
              'Initial cap is unknown here. Post-victory updates apply while the stored cap is below 100. '
              'Bonus encounters follow their own event branches: do not read a bonus ace as the enforced cap at the time the optional fight starts.','',
              table(data['cap_windows'],list(data['cap_windows'][0])),'',
              '**Design reading:** the six known incoming windows from Bugsy through Pryce leave two levels over the regular ace and match the bonus ace. '
              'Clair has a larger margin, so there is no universal “cap = next regular ace” formula. '
              'Clair’s victory opens a substantially larger preparation window for the League. '
              'Cap transitions, boss rosters, evolution timing, and available tools deserve joint evaluation; these numbers alone do not prove good pacing.','',
              '## Unbound documented cap windows','',
              'The community guide configuration records separate Vanilla and higher-difficulty caps for each Gym. '
              'These are pre-Gym windows when capped EXP is enabled, not Heartfelt-style post-victory event operands. '
              'The raw badge records preserve their workbook/wiki references and obedience levels separately. '
              'Do not confuse obedience thresholds with EXP caps. Matching first-visit Gym rows use these values in `trainers.level_cap`.','',
              table(data['unbound_cap_windows'],['gym','leader','vanilla_cap','higher_difficulty_cap','hm_unlock','tm_reward']),'',
              '## Specific trainers worth studying','']
    callouts=[
        ('heartfelt_gold','21','Default','Bugsy: reward several forms of preparation',
         'The team mixes powders, Tailwind, Electroweb, healing, and a Mega Beedrill ace. Charti Berries on several Bug/Flying members soften the obvious Rock answer. '
         'This is a useful study of giving a themed boss resistance to a single-type sweep while leaving several routes of counterplay. '
         'The optional team (ID 739, included in the JSON export) changes species and roles rather than merely adding levels.'),
        ('heartfelt_gold','31','Default','Morty: items make slow moves operational',
         'Dhelmise pairs Power Herb with Solar Blade/Phantom Force; Drakloak also carries Power Herb with Phantom Force. '
         'Mismagius has Will-O-Wisp + Hex, while Gengar has Toxic + Hex. '
         'The roster contains inspectable item/move and status/damage relationships. This supports a concrete audit rule: ask what each held item enables.'),
        ('heartfelt_gold','279','Default','Joey rematch: preserve character identity while upgrading the lesson',
         'The first phone rematch keeps the early-route mammal identity. Guts Raticate holds Flame Orb; Simple Bibarel has Swords Dance; '
         'several members carry U Turn. This is a good model for evolving a familiar trainer’s tactical role. '
         'The guide’s stage label reflects original location, not proof that this rematch is available during the opening.'),
        ('pokemon_unbound','expert-gym-leaders-01','Expert','Mirskle: support roles are visible in a doubles roster',
         'Comfey carries Helping Hand, Flower Shield, and Floral Healing alongside its attack. Weedle supplies Electroweb/String Shot; '
         'Gloom supplies sleep and sustain. The documented doubles/fog field makes this more than a collection of Grass attacks. '
         'Some ability cells contain alternatives separated by a slash; those are preserved as uncertainty rather than resolved arbitrarily.'),
        ('pokemon_unbound','expert-gym-leaders-04','Expert','Mel: one explicit rule reframes familiar type knowledge',
         'The documented Inverse Battle gives a Normal roster a distinctive decision problem. Porygon-Z uses Adaptability, Miltank mixes recovery and pressure, '
         'and Mega Lopunny combines Fake Out with offense. The transferable idea is a clearly communicated battle rule with a coherent team; '
         'adding inverse mechanics to Boundless would require the type HUD and AI to agree with that rule.'),
        ('pokemon_unbound','expert-gym-leaders-06','Expert','Galavan: field rule, ability choice, and speed control agree',
         'Permanent Magnet Rise for Electric/Steel types removes the obvious Ground plan. Heatproof Bronzong can use that field protection while covering Fire '
         'with its ability; Mental Herb supports its Trick Room setup, and Protect appears on both leads. Slow Mega Ampharos and Escavalier benefit from '
         'the speed-control plan. Study this as an integrated doubles puzzle, while evaluating its special rules against Boundless’s own fairness goals.'),
    ]
    for slug,key,mode,title,text in callouts:
        case=next(t for t in data['case_teams'] if t['trainer_key']==key and t['difficulty_mode']==mode)
        lines += [f'### {title}','',f'`{slug}` / `{key}` / {mode} / {case["location"]}. {text}','']
        members=[dict(slot=m['slot_index'],species=m['species_name'],level=m['level'],item=m['held_item'],ability=m['ability'],
                      moves=' / '.join(m[f'move{i}'] for i in range(1,5) if m[f'move{i}'])) for m in case['team']]
        lines += [table(members,list(members[0])),'']
    lines += ['### A useful counterexample: Will’s Psychic Seed','',
        'Heartfelt Will (ID 245) has Terrain Extender + Psychic Terrain Slowking, but its Psychic Seed Bronzong is listed with Levitate. '
        'Under standard terrain rules, an ungrounded holder does not activate that Seed. This is a candidate inert-item defect, '
        'pending confirmation of hg-engine behavior. Armarouge’s White Herb + Armor Cannon and Mega Gardevoir’s Pixilate + Hyper Voice '
        'are stronger item/move callouts. The research should preserve successful ideas and possible mistakes.','',
        '## Specific routes worth studying','',
        'These are land pools only. Fishing, Surf, Headbutt, raids, gifts, and conditional substitutions are excluded from this summary. '
        'Unbound lists preserve time/subarea qualifiers and have unknown rates; unique species across periods are not simultaneous encounter odds.','',
        table(data['routes'],['hack','route','method','records','species','min_level','max_level','min_share']),'',
        '- **Heartfelt Route 29:** nine land species, levels 3–5, smallest documented share 6%. Caterpie/Weedle/Scatterbug/Sewaddle give the opening a strong Bug identity, '
        'with Hoppip, Lotad, Budew, Pansage, and Applin extending the plant theme. Variety stays within a legible habitat rather than sampling the entire dex.',
        '- **Heartfelt Route 32:** Electric candidates Electrike/Mareep/Shinx total 30% of the grass table; Flying candidates Spearow/Rookidee/Starly/Fletchling total 40%. '
        'That is a 70% combined share of these disjoint candidates before Bugsy in the guide order. The 1% Beautifly/Dustox slots have more common earlier-stage options '
        'in the pool. This is an interesting preparation route; evolution/learnset viability and exact access still need to be checked before calling every catch a complete answer.',
        '- **Heartfelt Route 34:** Tandemaus and Minccino accompany the more familiar early-route mammals, with Cottonee, Shuckle, and Goomy providing contrasting roles. '
        'Do not count the route’s late fishing tables as early Whitney counterplay. Goomy is a 2% land encounter, an acquisition-cost tradeoff worth evaluating.',
        '- **Unbound Route 2:** a broad land pool includes Electrike, Inkay, Riolu, Scraggy, Stufful, and Clobbopus. Pikipek/Patrat are day entries and Hoothoot/Rattata night entries. '
        'This is useful breadth with time-of-day identity, but no rarity or level claims are supported by this import.',
        '- **Unbound Route 3:** Wingull, Slowpoke, Shellos, Buizel, Poliwag, and Chewtle give a coherent watery land habitat. Cherubi/Dewpider are day entries and Surskit is night-only. '
        'The route has a different ecological identity from Route 2 without needing to reduce choice.',
        '- **Unbound Route 8:** Snover, Snorunt, Cubchoo, and night Sneasel establish the cold habitat, with Flaaffy/Deerling/Stantler broadening it. '
        'The value is regional identity plus alternative roles, not a claim that every entry is available in every story state.','',
        '## Item placement and economy callouts','']
    selections=[('heartfelt_gold','Lucky Egg','Route 29','ground_pickup'),
                ('heartfelt_gold','Life Orb','Route 32','ground_pickup'),('heartfelt_gold','Shell Bell','Route 32','ground_pickup'),
                ('heartfelt_gold','Tart Apple','Goldenrod Department Store','mart_purchase'),
                ('heartfelt_gold','Syrupy Apple','Goldenrod Department Store','mart_purchase'),
                ('heartfelt_gold','Adamant Mint','Goldenrod Department Store','mart_purchase'),
                ('pokemon_unbound','Notebook',None,'documented_location'),('pokemon_unbound','Lopunnite',None,'documented_location'),
                ('pokemon_unbound','TM118',None,'documented_location')]
    examples=[]
    for slug,item,loc,method in selections:
        found=rows(conn,'''SELECT h.slug hack,a.item_name,a.location,a.obtain_method,a.cost_amount,a.cost_currency,a.evidence_status,a.condition_note
            FROM item_availability a JOIN hacks h ON h.id=a.hack_id
            WHERE h.slug=? AND a.item_name=? AND a.obtain_method=? AND (? IS NULL OR a.location=?)''',(slug,item,method,loc,loc))
        assert found,(slug,item,loc)
        examples.extend(found)
    data['item_examples']=examples
    lines += [table(examples,['hack','item_name','location','obtain_method','cost_amount','cost_currency','evidence_status']),'',
        '- **Route 29 Lucky Egg:** visible pickup at (654, 386), map header 33, event file 0030, object 8. This is an opening training-time reward rather than another damage boost. '
        'Combined with caps, faster training can support trying replacements without necessarily permitting unlimited overleveling. Collision/path reachability has not been playtested here.',
        '- **Route 32 Life Orb and Shell Bell:** visible pickups at (456, 365) and (475, 439). They offer different offense/sustain tradeoffs on the same preparation route. '
        'These coordinates come from carried-forward event evidence; the earlier historical Markdown stone list is not the source.',
        '- **Goldenrod Apples and Mints:** configured stock provides Tart/Sweet/Syrupy Apples at ₽1,000 and Adamant Mint at ₽1,500. '
        'Applin appears in Route 29’s grass pool; the later shop supplies branches for a creature encountered much earlier. '
        'Story-state checks remain necessary before claiming a specific badge unlock. This is a promising example of connecting capture placement with later evolution access.',
        '- **Unbound Notebook / Basic Literacy:** a Dresco quest reward upgrades a lasting preparation tool. The reward improves how the player uses move services rather than merely adding another consumable.',
        '- **Unbound Route 2 Lopunnite:** documented reward for defeating the Mega Trainers on that route. The challenge and its thematic equipment reward reinforce each other. '
        'Its presence on an early-numbered route does not prove the Mega Trainer encounter is available on the first visit.',
        '- **Unbound Blizzard shop:** TM34 Shock Wave and TM39 Rock Tomb each cost ₽10,000; their coverage and speed-control utility are relevant to Alice’s Flying/Tailwind theme. '
        'The same mart also sells Brine, Venoshock, Low Sweep, Pluck, and Bulldoze. Availability is documented; affordability before Alice is not established by item prices alone.',
        '- **Unbound TM118 Aurora Veil:** a Blizzard City house gift reinforces the cold-region theme and gives weather-oriented teams a reusable strategic tool. '
        'Its usefulness depends on compatible Pokémon and weather access; placement alone is not proof of immediate usability.','',
        '## Item evidence totals','']
    for slug,c in data['coverage'].items():
        lines += [f'### {slug}','',table(c['item_methods'],['obtain_method','records','items']),'']
    lines += ['## Implications for Boundless','',
        '1. Evaluate each split as an incoming cap plus reachable species, evolutions, moves, and equipment; keep optional challenge windows explicit.',
        '2. Check an item’s tactical purpose on its actual holder. Distinguish positive interactions from visually plausible but inert combinations.',
        '3. Use ecological route themes to organize broad choice. Count currently reachable methods and periods rather than the union of every future visit.',
        '4. Pair optional challenges with relevant rewards and make quest rewards improve lasting preparation tools.',
        '5. Validate pickup operands and successful use separately from coordinate presence. Keep unknown access conditions out of assertions about guaranteed counterplay.','',
        '## Reproduction and source provenance','',
        '```sh','PYTHONPATH=. python3 research/scripts/ingest_unbound_heartfelt.py',
        'PYTHONPATH=. python3 research/scripts/analyze_unbound_heartfelt.py','```','',
        'The importer verifies SHA-256 hashes in [`research/scripts/comparison_sources.lock.json`](../../scripts/comparison_sources.lock.json), preserves raw records in '
        '`research_source_records`, and writes shared tables in `research/romhack_analysis.sqlite`. '
        'Sources are pinned by commit, not downloaded from a moving branch. No ROM is needed.','']
    for source in data['sources']:
        lines += [f'- [{source["dataset_slug"]}: {source["source_path"]}]({source["source_url"]}) — '
                  f'version {source["version"]}, SHA-256 `{source["sha256"]}`.']
    return '\n'.join(lines)+'\n'


def chart(data):
    # Small, self-contained native-resolution chart; no remote scripts or assets.
    caps=data['cap_windows']
    width=690;height=250;left=34;top=16;plotheight=190
    def points(key):
        return ' '.join(f'{left+i*86},{top+plotheight-row[key]/70*plotheight:.1f}' for i,row in enumerate(caps))
    labels=''.join(f'<text x="{left+i*86}" y="232" text-anchor="middle">{html.escape(r["boss"])}</text>' for i,r in enumerate(caps))
    series=''.join(f'<polyline points="{points(key)}" stroke="var(--chart-{i})" fill="none" stroke-width="3"/>'
                   for i,key in enumerate(['regular_ace','bonus_ace','cap_after_win'],1))
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
    body{{font-family:var(--font-sans);color:var(--foreground)}}h3{{margin:8px 0}}p{{color:var(--muted-foreground);font-size:13px;line-height:1.5}}
    svg{{width:100%;height:250px;overflow:visible}}text{{fill:var(--foreground);font-size:11px}}
    .legend{{display:flex;gap:16px;flex-wrap:wrap;font-size:12px}}.legend span{{border-top:3px solid;padding-top:5px}}
    </style></head><body><h3>Heartfelt Gold: bosses and cap transitions</h3>
    <p>Johto guide order · level scale 0–70 · the cap line shows the value set <b>after</b> each victory.</p>
    <div class="legend"><span style="border-color:var(--chart-1)">Regular ace</span><span style="border-color:var(--chart-2)">Bonus ace</span><span style="border-color:var(--chart-3)">Cap after victory</span></div>
    <svg viewBox="0 0 {width} {height}" role="img" aria-label="Johto regular and bonus ace levels and post-victory cap values">
    <line x1="30" x2="660" y1="206" y2="206" stroke="var(--border)"/>
    <text x="4" y="20">70</text><text x="4" y="210">0</text>{series}{labels}</svg>
    <p>Regular/bonus rosters are different encounters. Branch order, bonus timing, and initial cap require event checks. Source: pinned v1.0.15 player guide.</p>
    </body></html>'''


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--db',default=DEFAULT_DB_PATH)
    args=parser.parse_args();conn=sqlite3.connect(args.db);conn.row_factory=sqlite3.Row
    data=gather(conn);text=report(conn,data)
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'UNBOUND_HEARTFELT_STATS.md').write_text(text)
    (OUT/'unbound_heartfelt_stats.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    (OUT/'unbound_heartfelt_caps.html').write_text(chart(data))
    print(json.dumps(data['coverage'],indent=2));conn.close()


if __name__=='__main__':main()
