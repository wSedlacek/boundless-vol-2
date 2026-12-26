"""Checks shared by the guide publisher and the release audit."""
import html
import json
import re
import zipfile

from research.scripts.ingest_nds_roms import ENC_SLOTS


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


def validate_strategy_card_caps(chunks_html, dex_entries, locations):
    """Ensure no rendered boss strategy card recommends a Pokémon whose evolution exceeds that boss's cap."""
    evo_reqs = {}
    for entry in (dex_entries if isinstance(dex_entries, list) else dex_entries.values()):
        if not isinstance(entry, dict) or not entry.get('n') or entry.get('f', 0) != 0:
            continue
        parent = entry['n']
        for ev in entry.get('ev') or ():
            m = re.match(r'^Lv (\d+)\b.*?→\s*(.+)$', ev)
            if m:
                evo_reqs.setdefault(m.group(2).strip(), []).append((parent, int(m.group(1))))
            else:
                m2 = re.search(r'→\s*(.+)$', ev)
                if m2:
                    evo_reqs.setdefault(m2.group(1).strip(), []).append((parent, 0))

    wild_min_level = {}
    for loc in locations or ():
        for pool in (loc.get('methods') or {}).values():
            for row in pool or ():
                sp_w = row.get('species')
                if sp_w:
                    lv_w = int(row.get('min') or 1)
                    wild_min_level[sp_w] = min(wild_min_level.get(sp_w, 999), lv_w)
        for sm in (loc.get('season_methods') or {}).values():
            for pool in (sm or {}).values():
                for row in pool or ():
                    sp_w = row.get('species')
                    if sp_w:
                        lv_w = int(row.get('min') or 1)
                        wild_min_level[sp_w] = min(wild_min_level.get(sp_w, 999), lv_w)

    def evo_legal(species, cap, depth=0):
        if depth > 3:
            return True
        if wild_min_level.get(species, 999) <= cap:
            return True
        reqs = evo_reqs.get(species)
        if not reqs:
            return True
        return any(lv <= cap and evo_legal(parent, cap, depth + 1) for parent, lv in reqs)

    starts = [m.start() for m in re.finditer(r'id="boss-[a-z0-9-]+"', chunks_html)]
    starts.append(len(chunks_html))
    for a, b in zip(starts, starts[1:]):
        block = chunks_html[a:b]
        bid_m = re.search(r'id="(boss-[a-z0-9-]+)"', block)
        cap_m = re.search(r'Training target Lv(?:&nbsp;| )(\d+)', block)
        if not bid_m or not cap_m:
            continue
        boss_id, cap = bid_m.group(1), int(cap_m.group(1))
        for card_m in re.finditer(r'<div class="sol-plan-card">.*?(?=<div class="sol-plan-card">|</div></div></div>|$)', block, re.S):
            for sp_m in re.finditer(r'<span class="sol-name">([^<]+)', card_m.group(0)):
                sp = html.unescape(sp_m.group(1)).strip()
                if not evo_legal(sp, cap):
                    raise ValueError(f'{boss_id} strategy card recommends {sp}, which cannot evolve by Lv {cap} cap')


def validate_snapshot(path, trainers, locations):
    """Read the actual shipped chunks, including hand-written story callouts."""
    with zipfile.ZipFile(path) as archive:
        chunks = '\n'.join(html.unescape(json.dumps(json.loads(archive.read(n)), ensure_ascii=False)).replace('\xa0', ' ') for n in archive.namelist()
                           if n.startswith('public/chunks/') and n.endswith('.json'))
        raw_chunks = '\n'.join(
            '\n'.join(x for x in json.loads(archive.read(n)) if isinstance(x, str))
            if isinstance(json.loads(archive.read(n)), list) else str(json.loads(archive.read(n)))
            for n in archive.namelist()
            if n.startswith('public/chunks/') and n.endswith('.json')
        )
        dex_names = [n for n in archive.namelist() if re.match(r'^public/data/dex\.[^/]+\.json$', n)]
        dex_entries = json.loads(archive.read(dex_names[0])) if dex_names else []
    validate_strategy_card_caps(raw_chunks, dex_entries, locations)
    def names(tid):
        return [p['species'] for p in trainers[tid]['pokemon']]
    levels = [p['level'] for p in trainers[870]['pokemon']]
    required = [', '.join(names(i)) for i in (348, 498)]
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
                   'Chimecho starts at Lv 58–62', 'Dragonite wears Heavy-Duty Boots',
                   'Archeops has Tough Claws', 'Pikachu carries Grass Knot and Brick Break',
                   'Salandit can still poison it with Corrosion and Toxic',
                   'Excadrill has Sand Rush before Mega Evolution and Piercing Drill',
                   'Venusaur can set Sunny Day itself', 'Expect Blastoise to move first', 'Pressure Poliwrath immediately with Energy Ball',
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
              r'|before PWT Move Relearner|for Move Relearner access later'
              r'|Infiltrator Mega Chandelure|Mega Chandelure.s Infiltrator'
              r'|Trick Room Bronzong|reverse the turn order with Trick Room'
              r'|Choice Specs Lucario|Magnet Pull Magnezone|Sharpness Mega Absol'
              r'|Shadow Tag Gothitelle|Gothitelle.s Shadow Tag'
              r'|Hydreigon &amp; Drapion|Hydreigon & Drapion|Drapion or Toxicroak|max-Frustration'
              r'|Scrappy/Parental Bond|Bad Dreams Mega Gengar|Moxie/Strong Jaw sweepers'
              r'|Rain-boosted Surfs|stop Wish, Toxic, and Protect|Flame Charge hits hard'
              r'|Mega Altaria threatens Earthquake|Mega Dragalge melts pure Fairies with Sludge Wave'
              r'|immune to Sludge Wave, resist Dragon')
    if match := re.search(stale, visible, re.I):
        raise ValueError(f'Obsolete guide claim: {match[0]}')


def validate_battle_advice(spec, dossier, trainers, lut, mega_forms, machines, compatible, mega_abilities=None):
    """Check named profile Megas, boss ability citations, and explicit 'species with TM##' lists."""
    megas = {p['species'] for tid in (spec['normal_tid'], spec.get('challenge_tid')) if tid
             for p in trainers[tid]['pokemon'] if p.get('item')
             and (lut.rom_species(p['species']), lut.item_id(p['item'])) in mega_forms}
    profile = ' '.join([dossier.get('signature', ''), dossier.get('bio', ''), spec['gimmick']])
    species = set(lut.species_names)
    invalid = set(re.findall(r'\bMega ([A-Z][A-Za-z-]+)', profile)) & species - megas
    if invalid:
        raise ValueError(f"{spec['key']} profile has unavailable Megas {sorted(invalid)}")
    # Verify any explicit '<Ability> <Species>' or '<Ability> Mega <Species>' citation against compiled boss teams
    _english_verb_abs = {'Pressure'}
    _ab_names = {a for a in getattr(lut, 'ability_names', ()) if a and not a.startswith('-') and a not in _english_verb_abs}
    _team_by_sp: dict[str, set[str]] = {}
    _mega_abs_by_sp: dict[str, set[str]] = {}
    for tid in (spec['normal_tid'], spec.get('challenge_tid')):
        if not tid or tid not in trainers:
            continue
        for p in trainers[tid]['pokemon']:
            sp = p['species']
            _team_by_sp.setdefault(sp, set()).add(p.get('ability') or '')
            if p.get('item'):
                _mkey = (lut.rom_species(sp), lut.item_id(p['item']))
                if _mkey in mega_forms:
                    _mab = (mega_abilities or {}).get(_mkey)
                    if _mab:
                        _mega_abs_by_sp.setdefault(sp, set()).add(_mab)
    # Scan boss-describing fields (profile, prep, strategy bodies); skip strategy counter headers (player's mons)
    boss_text = ' '.join([profile, spec.get('prep', ''), *(b for _, _, b in spec['strategies'])])
    for sp, abs_set in _team_by_sp.items():
        for m in re.finditer(rf'\b([A-Z][a-z]+(?: [A-Z][a-z]+)?)\s+(Mega\s+)?{re.escape(sp)}\b', boss_text):
            cand_ab = m.group(1)
            is_mega_ref = bool(m.group(2))
            if cand_ab not in _ab_names:
                continue
            allowed = _mega_abs_by_sp.get(sp, set()) if (is_mega_ref and _mega_abs_by_sp.get(sp)) else (abs_set | _mega_abs_by_sp.get(sp, set()))
            if allowed and cand_ab not in allowed:
                raise ValueError(f"{spec['key']} cites {cand_ab!r} on {'Mega ' if is_mega_ref else ''}{sp}, but compiled team has {sorted(allowed)}")
    for _, need, _ in spec['strategies']:
        for clause in re.split(r'\. | \+ | paired with ', need):
            text = re.sub(r'\([^)]*\)', '', clause)
            learners = re.split(r'\b(?:with|carrying) TM\d+', text)[0]
            for num in re.findall(r'\b(?:with|carrying|and) TM(\d+)', text):
                tm = machines[int(num)]
                for name in set(re.findall(r"\b[A-Z][A-Za-z'-]+", learners)) & species:
                    if not compatible(lut.rom_species(name), tm['mid']):
                        raise ValueError(f"{spec['key']} {name} cannot learn TM{num} {tm['move']}")


SPECIALIST_NOTES = {
    'Intimidate': '{user} lowers your Attack on switch-in with Intimidate.',
    'Will-O-Wisp': 'Watch for {user}’s Will-O-Wisp burning physical attackers.',
    'Sucker Punch': 'Watch for {user}’s Sucker Punch punishing direct attacks with priority.',
    'Stealth Rock': 'Watch for {user} setting Stealth Rock entry hazards.',
    'Toxic': 'Watch for {user}’s Toxic wearing down bulky Pokémon.',
    'Yawn': 'Watch for {user}’s Yawn forcing switches or sleep.',
    'Rapid Spin': '{user} can clear entry hazards and boost Speed with Rapid Spin.',
    'Knock Off': 'Watch for {user}’s Knock Off removing held items.',
    'Fake Out': 'Watch for {user} opening with a turn-1 Fake Out flinch.',
    'FirstImpression': 'Watch for {user}’s turn-1 First Impression priority hit.',
    'Stun Spore': 'Watch for {user}’s Stun Spore inflicting paralysis.',
    'Reflect': 'Watch for {user} setting Reflect to halve physical damage.',
    'Swords Dance': 'Don’t let {user} set up Swords Dance uncontested.',
    'U-turn': 'Watch for {user} pivoting out with U-turn.',
    'Volt Switch': 'Watch for {user} pivoting out with Volt Switch.',
    'Toxic Spikes': 'Watch for {user} laying Toxic Spikes — a grounded Poison type absorbs them.',
    'Roost': 'Keep pressure on {user} so it can’t stall with Roost.',
    'Protect': 'Expect {user} to scout or stall turns with Protect.',
    'Dragon Dance': 'Don’t let {user} boost Attack and Speed with Dragon Dance.',
    'Icy Wind': 'Watch for {user}’s Icy Wind lowering your Speed.',
    'Rock Tomb': 'Watch for {user}’s Rock Tomb lowering your Speed.',
    'Thunder Wave': 'Watch for {user}’s Thunder Wave — bring a Ground type or Cheri Berry.',
    'Sunny Day': 'Watch for {user} setting harsh sunlight with Sunny Day.',
}


def specialist_note(user, mechanic):
    if template := SPECIALIST_NOTES.get(mechanic):
        return template.format(user=user)
    return f"Watch for {user}’s {mechanic.replace('FirstImpression', 'First Impression')}."
