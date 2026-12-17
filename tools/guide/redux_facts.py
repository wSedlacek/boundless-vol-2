"""Checks shared by the guide publisher and the release audit."""
import html
import json
import re
import zipfile

from research.ingest_nds_roms import ENC_SLOTS


def wild_grass(locations, species):
    """Publish a single year-round source only when the tables support it."""
    weights = next(weights for method, _, _, weights in ENC_SLOTS if method == 'grass')
    for loc in locations:
        if loc.get('season_methods'):
            continue
        slots = loc['methods'].get('grass', [])
        selected = [(s, w) for s, w in zip(slots, weights)
                    if s['species'] == species and not s.get('form')]
        if selected:
            low = min(s['min'] for s, _ in selected)
            high = max(s['max'] for s, _ in selected)
            pct = sum(w for _, w in selected)
            return loc['name'], f'Wild Grass ({pct}%, Lv {low}–{high} · all seasons)', low
    raise ValueError(f'No year-round grass source for {species}')


def validate_snapshot(path, trainers, locations):
    """Read the actual shipped chunks, including hand-written story callouts."""
    with zipfile.ZipFile(path) as archive:
        chunks = '\n'.join(html.unescape(json.dumps(json.loads(archive.read(n)), ensure_ascii=False)).replace('\xa0', ' ') for n in archive.namelist()
                           if n.startswith('public/chunks/') and n.endswith('.json'))
    def names(tid):
        return [p['species'] for p in trainers[tid]['pokemon']]
    levels = [p['level'] for p in trainers[870]['pokemon']]
    required = ['/'.join(names(i)) for i in (348, 498)]
    required += [', '.join(names(1254)[:-1]) + ' and ' + names(1254)[-1],
                 f'Lv {min(levels)}–{max(levels)}: Hisuian Electrode',
                 'Evolve Meltan (' + wild_grass(locations, 'Meltan')[0] + ')',
                 'Dragon Statues &amp; Mega ' + next(p['species'] for p in trainers[159]['pokemon']
                                                     if p.get('item') == 'Drampanite')]
    if all(len(names(i)) == 5 for i in (378, 379, 380)):
        required.append('Undella Town · Five-Pokémon Ambush')
    else:
        raise ValueError('Update the Undella ambush description')
    for phrase in required:
        if phrase not in chunks and phrase.replace('&amp;', '&') not in chunks:
            raise ValueError(f'Guide snapshot missing current battle or encounter fact: {phrase}')
    visible = re.sub(r'\s+', ' ', re.sub('<[^>]*>', '', chunks))
    for phrase in ('Calm Mind and Mega Gardevoir', 'Chandelure or Jellicent with TM61',
                   'Chingling sets screens while Elekid attacks', 'Pelipper supplies rain for Golisopod',
                   'Diancie can Protect while Tornadus', 'Genesect can use U-turn while Thundurus',
                   'Use Superpower against Bouffalant', 'Pop Magnezone’s Air Balloon', 'Tinkaton holds a Sitrus Berry',
                   'Press SELECT on the Summary moves screen to relearn',
                   'Challenge Ribombee holds a Focus Sash', 'One team for all five battles',
                   'Chimecho starts at Lv 36–40', 'Dragonite wears Heavy-Duty Boots',
                   'Archeops has Tough Claws', 'Pikachu carries Grass Knot and Brick Break',
                   'Salandit can still poison it with Corrosion and Toxic',
                   'Excadrill has Sand Rush before Mega Evolution and Piercing Drill',
                   'Venusaur can use Sunny Day itself', 'Expect Blastoise to move first', 'Pressure Poliwrath immediately with Energy Ball',
                   'Use Alluring Voice against Pangoro', 'Floccesy Ranch gives a separate chance at Psyduck',
                   'Stealth Rock from Druddigon on Normal or Kommo-o on Challenge',
                   'Bastiodon from Falkner, Zebstrika from Jasmine and Annihilape from Whitney'):
        if phrase not in visible:
            raise ValueError(f'Missing packaged battle advice: {phrase}')
    stale = r'Lanturn[^.]{0,100}before Shell Smash|Power Whip against Bouffalant|Use High Horsepower against Magnezone|Togekiss (?:\(Route 14\) )?with TM61|Calm Mind Bulk \+ Tough Claws Mega Metagross|Mega Swampert core|Mega Heracross / Scizor|Light Clay Bronzor|Chingling, Electabuzz|Rood’s Bronzong|Full 6-Mon Ambush|Evolve Meltan.{0,12}Virbank|Wild Meltan.{0,15}10%|Sneasler/Scizor/Kingambit|Desert Prep Pays Twice'
    stale += (r'|Sand Rush Mega Excadrill|Magnezone and Tinkaton.{0,12}Air Balloons?'
              r'|Magnemite (?:is )?immune to Poison|Archeops.{0,16}Defeatist'
              r'|Venoshock stays stuck at half power|Poison/Steel switch-ins shatter|burn Krookodile or Mega Excadrill'
              r'|Ground.types? wall (?:both )?Voltorb|Steel team floats above Ground attacks')
    stale += (r'|Stealth Rock on Turn 1.it breaks Dragonite|Rock Tomb obliterates Ribombee'
              r'|KO Ariados before Sticky Web|Masquerain with 4[x×]|OHKOs Tyranitar, Weavile'
              r'|before PWT Move Relearner|for Move Relearner access later')
    if match := re.search(stale, visible, re.I):
        raise ValueError(f'Obsolete guide claim: {match[0]}')


def validate_battle_advice(spec, dossier, trainers, lut, mega_forms, machines, compatible):
    """Check named profile Megas and explicit 'species with TM##' material lists."""
    megas = {p['species'] for tid in (spec['normal_tid'], spec.get('challenge_tid')) if tid
             for p in trainers[tid]['pokemon'] if p.get('item')
             and (lut.species_id(p['species']), lut.item_id(p['item'])) in mega_forms}
    profile = ' '.join([dossier.get('signature', ''), dossier.get('bio', ''), spec['gimmick']])
    species = set(lut.species_names)
    invalid = set(re.findall(r'\bMega ([A-Z][A-Za-z-]+)', profile)) & species - megas
    if invalid:
        raise ValueError(f"{spec['key']} profile has unavailable Megas {sorted(invalid)}")
    for _, need, _ in spec['strategies']:
        for clause in re.split(r'\. | \+ | paired with ', need):
            text = re.sub(r'\([^)]*\)', '', clause)
            learners = re.split(r'\b(?:with|carrying) TM\d+', text)[0]
            for num in re.findall(r'\b(?:with|carrying|and) TM(\d+)', text):
                tm = machines[int(num)]
                for name in set(re.findall(r"\b[A-Z][A-Za-z'-]+", learners)) & species:
                    if not compatible(lut.species_id(name), tm['mid']):
                        raise ValueError(f"{spec['key']} {name} cannot learn TM{num} {tm['move']}")
