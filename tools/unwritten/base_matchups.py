"""Shared chart and static checks for Vol. II battle recommendations."""
import re
from math import prod

from tools.unwritten.base_lib import TYPES, personal_index_for
from tools.unwritten.base_preparation import TAG_PARTNERS

TYPE_EFFECTIVENESS: dict[str, dict[str, float]] = {
    'Normal':   {'Rock': 0.5, 'Ghost': 0, 'Steel': 0.5},
    'Fighting': {'Normal': 2, 'Flying': 0.5, 'Poison': 0.5, 'Rock': 2, 'Bug': 0.5, 'Ghost': 0, 'Steel': 2, 'Psychic': 0.5, 'Ice': 2, 'Dark': 2, 'Fairy': 0.5},
    'Flying':   {'Fighting': 2, 'Rock': 0.5, 'Bug': 2, 'Steel': 0.5, 'Grass': 2, 'Electric': 0.5},
    'Poison':   {'Poison': 0.5, 'Ground': 0.5, 'Rock': 0.5, 'Ghost': 0.5, 'Steel': 0, 'Grass': 2, 'Fairy': 2},
    'Ground':   {'Flying': 0, 'Poison': 2, 'Rock': 2, 'Bug': 0.5, 'Steel': 2, 'Fire': 2, 'Grass': 0.5, 'Electric': 2},
    'Rock':     {'Fighting': 0.5, 'Flying': 2, 'Ground': 0.5, 'Bug': 2, 'Steel': 0.5, 'Fire': 2, 'Ice': 2},
    'Bug':      {'Fighting': 0.5, 'Flying': 0.5, 'Poison': 0.5, 'Ghost': 0.5, 'Steel': 0.5, 'Fire': 0.5, 'Grass': 2, 'Psychic': 2, 'Dark': 2, 'Fairy': 0.5},
    'Ghost':    {'Normal': 0, 'Ghost': 2, 'Psychic': 2, 'Dark': 0.5},
    'Steel':    {'Rock': 2, 'Steel': 0.5, 'Fire': 0.5, 'Water': 0.5, 'Electric': 0.5, 'Ice': 2, 'Fairy': 2},
    'Fire':     {'Rock': 0.5, 'Bug': 2, 'Steel': 2, 'Fire': 0.5, 'Water': 0.5, 'Grass': 2, 'Ice': 2, 'Dragon': 0.5},
    'Water':    {'Ground': 2, 'Rock': 2, 'Fire': 2, 'Water': 0.5, 'Grass': 0.5, 'Dragon': 0.5},
    'Grass':    {'Flying': 0.5, 'Poison': 0.5, 'Ground': 2, 'Rock': 2, 'Bug': 0.5, 'Steel': 0.5, 'Fire': 0.5, 'Water': 2, 'Grass': 0.5, 'Dragon': 0.5},
    'Electric': {'Flying': 2, 'Ground': 0, 'Water': 2, 'Grass': 0.5, 'Electric': 0.5, 'Dragon': 0.5},
    'Psychic':  {'Fighting': 2, 'Poison': 2, 'Steel': 0.5, 'Psychic': 0.5, 'Dark': 0},
    'Ice':      {'Flying': 2, 'Ground': 2, 'Steel': 0.5, 'Fire': 0.5, 'Water': 0.5, 'Grass': 2, 'Ice': 0.5, 'Dragon': 2},
    'Dragon':   {'Steel': 0.5, 'Dragon': 2, 'Fairy': 0},
    'Dark':     {'Fighting': 0.5, 'Ghost': 2, 'Psychic': 2, 'Dark': 0.5, 'Fairy': 0.5},
    'Fairy':    {'Fighting': 2, 'Poison': 0.5, 'Steel': 0.5, 'Fire': 0.5, 'Dragon': 2, 'Dark': 2},
}


def multiplier(kind, types):
    return prod(TYPE_EFFECTIVENESS[kind].get(t, 1) for t in set(types))


def check_campaign(milestones, trainers, headers):
    """Count each milestone once, regardless of rematches, phases or starter branches."""
    for tid, ability in ((161, 'Rock Head'), (162, 'Torrent'), (163, 'Overgrow')):
        team = trainers[tid]['pokemon']
        if (len(team) != 1 or team[0].get('ability') != ability or team[0]['level'] != 5
                or set(team[0]['moves']) != {'Tackle', 'Leer' if tid == 163 else 'Tail Whip'}):
            raise ValueError(f'Opening duel tr_{tid} needs neutral abilities and mirrored moves')
    formats = {}
    for ms in milestones:
        tid = ms['trainer_ids']['Normal']
        tr = trainers[tid]
        if tid in TAG_PARTNERS:
            formats[tid] = 'Tag'
        elif tr['battle_format'] in ('Double', 'Triple'):
            raw = headers.files[tid]
            if raw[2] != {'Double': 1, 'Triple': 2}[tr['battle_format']] or not raw[12] & 128:
                raise ValueError(f'{tid} missing compiled multi format or AI')
            leads = tr['pokemon'][:2]
            if not all(p['species'] in ms.get('pair_plan', '') for p in leads):
                raise ValueError(f'{tid} missing paired lead briefing')
            formats[tid] = tr['battle_format']
        elif ms.get('pair_plan'):
            raise ValueError(f'{tid} paired briefing on a single battle')
    if (not 5 * len(formats) <= len(milestones) <= 10 * len(formats)
            or not any(trainers[t]['region'] == 'Johto' for t in formats)):
        raise ValueError('Expected 10–20% multi milestones including Johto')
    return formats


# Match the immunity families used by nds/payload/battle_ai.c. Mold Breaker does
# not disable held items, so check the balloon before the ability bypass.
ABSORPTION = {
    'Ground': {'Levitate', 'Earth Eater', 'Eelevate'},
    'Fire': {'Flash Fire', 'Well-Baked Body'},
    'Electric': {'Motor Drive', 'Volt Absorb', 'Lightning Rod', 'Lightningrod'},
    'Water': {'Water Absorb', 'Dry Skin', 'Storm Drain'},
    'Grass': {'Sap Sipper'},
}
BLOCKED_MOVES = {
    'Bulletproof': {491, 396, 140, 331, 121, 486, 412, 411, 360, 301, 443, 426,
                    190, 350, 439, 402, 247, 188, 311, 192},
    'Wind Rider': {403, 542, 257, 466, 318, 16, 59, 572, 584, 177, 196, 366, 239, 18, 314},
}


def blocked_by(kind, mid, attacker, ability, item):
    if kind == 'Ground' and mid != 614 and item == 'Air Balloon':
        return item
    if attacker not in {'Mold Breaker', 'Teravolt', 'Turboblaze'} and (
            ability in ABSORPTION.get(kind, ()) or mid in BLOCKED_MOVES.get(ability, ())):
        return ability


def check_variants(ms, variants, lut, personal, moves, megas):
    """Partners share a battlefield. Modes, rival teams and phases never do."""
    for sol in ms['intended_solutions']:
        scope = sol.get('applies_to', list(variants))
        if not scope or set(scope) - variants.keys() or ('applies_to' in sol and not ms.get('followup_trainers')):
            raise ValueError(f"{ms['name']} invalid phase scope for {sol['species']}")
    result = {}
    for mode, party in variants.items():
        answers = [a for a in ms['intended_solutions'] if mode in a.get('applies_to', variants)]
        if not answers:
            raise ValueError(f"{ms['name']} no answers for {mode}")
        try:
            check_matchups(dict(ms, intended_solutions=answers), party, lut, personal, moves, megas)
        except ValueError as exc:
            raise ValueError(f"{ms['name']} {mode}: {exc}") from exc
        result[mode] = [a['species'] for a in answers]
    return result


def check_matchups(ms, party, lut, personal, moves, megas, *, league_sets=None):
    def evolution(p):
        rom_species = lut.rom_species(p['species'])
        return megas.get((rom_species, lut.item_id(p['item']))) if p.get('item') else None

    def types(p):
        rom_species = lut.rom_species(p['species'])
        mega = evolution(p)
        idx = personal_index_for(personal, rom_species, mega['form'] if mega else p.get('form', 0))
        return {TYPES[i] for i in personal.files[idx][6:8]}

    def attack(move):
        raw = moves.files[lut.move_id(move)]
        return TYPES[raw[0]], raw[2]

    tid = ms['trainer_ids']['Normal']

    def stats(p):
        rom_species = lut.rom_species(p['species'])
        mega = evolution(p)
        idx = personal_index_for(personal, rom_species, mega['form'] if mega else p.get('form', 0))
        raw = personal.files[idx]
        return raw[0], raw[1], raw[2], raw[4], raw[5], raw[3]  # hp, atk, def, spa, spd, spe

    def invalid_attack(sol, move, target, minimum):
        user = types(sol)
        mid = lut.move_id(move)
        raw_mv = moves.files[mid]
        kind, category, bp = TYPES[raw_mv[0]], raw_mv[2], raw_mv[3]
        foe = target['species']
        mega = evolution(target)
        ability = lut.ability_names[mega['ability_id']] if mega else target.get('ability')
        obstacle = blocked_by(kind, mid, sol.get('ability'), ability, target.get('item'))
        if obstacle:
            return (f'{tid} {obstacle} blocks {move} against {foe}')
        eff = multiplier(kind, types(target))
        if (not category or eff < minimum
                or (move == 'Synchronoise' and not user & types(target))):
            return (f'{tid} ineffective recommendation {move} against {foe}')
        # Real damage sanity check: reject fixed-BP recommendations that tickle (< 20% of equal-level foe HP)
        if bp > 1 and move not in (
            'Fake Out', 'Rapid Spin', 'Clear Smog', 'U-turn', 'Volt Switch', 'Flip Turn', 'Icy Wind',
            'Rock Tomb', 'Bulldoze', 'Struggle Bug', 'Nuzzle', 'Flame Charge', 'Trailblaze', 'Power-Up Punch',
            'Acid Spray', 'Triple Axel', 'Population Bomb', 'Seismic Toss', 'Night Shade', 'Super Fang', 'Body Press',
        ):
            _, u_atk, _, u_spa, _, _ = stats(sol)
            t_hp, _, t_def, _, t_spd, _ = stats(target)
            lv = max(10, int(target.get('level', 50)))
            atk_st = ((2 * (u_atk if category == 1 else u_spa) + 15) * lv) // 100 + 5
            def_st = max(1, ((2 * (t_def if category == 1 else t_spd) + 15) * lv) // 100 + 5)
            hp_st = max(1, ((2 * t_hp + 15) * lv) // 100 + lv + 10)
            stab = 1.5 if kind in user else 1.0
            hits = 2 if move in ('Dual Wingbeat', 'Bonemerang', 'Dragon Darts', 'Double Hit', 'Gear Grind', 'Tachyon Cutter', 'Twin Beam') else (
                3 if move in ('Rock Blast', 'Bullet Seed', 'Icicle Spear', 'Pin Missile', 'Bone Rush', 'Scale Shot', 'Tail Slap', 'Arm Thrust', 'Water Shuriken', 'Surging Strikes') else 1
            )
            est_dmg = (((2 * lv // 5 + 2) * bp * atk_st // def_st) // 50 + 2) * stab * eff * hits
            if est_dmg < hp_st * 0.20:
                return (f"{tid} {sol['species']} {move} deals too little damage ({est_dmg:.0f}/{hp_st}) against {foe}")
        for counter in target['moves']:
            element, damaging = attack(counter)
            if damaging and multiplier(element, user) >= 4:
                return (f"{tid} {sol['species']} risks 4x {counter} from {foe}")
        if foe == 'Bewear' and target.get('ability') == 'Fluffy' and category != 2:
            return ('Use special coverage against Fluffy Bewear')

    if league_sets is not None:
        # A coverage witness is a legal attack, not a promised KO or safe switch.
        coverage = []
        for mon in party:
            answers = {}
            for sol in league_sets:
                for move in sol['moves']:
                    if move not in ('Counter', 'Mirror Coat', 'Fake Out', 'Sucker Punch', 'Endeavor') and not invalid_attack(sol, move, mon, 2):
                        answers[sol['species']] = move
                        break
            if not answers:
                raise ValueError(f"{ms['name']} fixed party lacks coverage against {mon['species']}")
            coverage.append(dict(target=mon['species'], answers=answers))
        return coverage

    targets = {}
    for opponent in party:
        targets.setdefault(opponent['species'], []).append(opponent)
    # These role assignments promise specific attacks against specific opponents.
    required = {1141: {'Clefable', 'Bewear', 'Miltank'},
                834: {'Blastoise', 'Charizard', 'Snorlax'}, 1238: {'Crobat'},
                1059: {'Medicham', 'Annihilape', 'Poliwrath'},
                869: {'Hawlucha', 'Pangoro', 'Hakamo-o'}, 684: {'Bouffalant'},
                1061: {'Magnezone'}}
    if tid == 844:
        for mon in targets.get('Masquerain', ()):
            if any(multiplier(element, types(mon)) != 2 for element in ('Rock', 'Electric')):
                raise ValueError('Recalculate Masquerain weaknesses using Vol. II types')
    moves_in_party = {move for p in party for move in p['moves']}
    covered = set()
    attacks = set()
    elements = set()
    categories = set()
    for sol in ms['intended_solutions']:
        if any(term in sol.get('role', '') for term in ('that breaks through', 'that demolishes')):
            raise ValueError(f'{tid} give a specific matchup instead of a blanket counter claim')
        if tid in required and tid != 1061 and not sol.get('matchups'):
            raise ValueError(f'{tid} missing distinct matchup for {sol["species"]}')
        # The curriculum has no player IV/EV or nature guarantees.
        role = sol.get('role', '')
        if (re.search(r'\b(?:outspeeds?|moves? first against|before screens go up)\b', role, re.I)
                or any(re.search(r'\bbefore (?:it uses )?' + re.escape(move) + r'\b', role, re.I)
                       for move in moves_in_party)):
            raise ValueError(f'{tid} unsupported turn order for {sol["species"]}')
        user = types(sol)
        for move in sol['moves']:
            if move == 'Synchronoise' and not any(user & types(p) for p in party):
                raise ValueError(f"{ms['name']} Synchronoise has no shared-type target")
        support = sol.get('support_move')
        strong, neutral = sol.get('matchups', {}), sol.get('neutral_matchups', {})
        if not role.strip() or not (support or strong or neutral) or strong.keys() & neutral.keys():
            raise ValueError(f"{tid} missing distinct matchup or support role for {sol['species']}")
        if support and (support not in sol['moves'] or attack(support)[1] or support not in role):
            raise ValueError(f"{tid} invalid listed status move for {sol['species']}")
        for foe, move in {**strong, **neutral}.items():
            if foe not in targets or move not in sol['moves'] or foe not in sol['role'] or move not in sol['role']:
                raise ValueError(f'{tid} unsupported matchup {foe} / {move}')
            kind, category = attack(move)
            attacks.add(move)
            elements.add(kind)
            for target in targets[foe]:
                reason = invalid_attack(sol, move, target, 1 if foe in neutral else 2)
                if reason:
                    raise ValueError(reason)
            if foe in strong:
                covered.add(foe)
            categories.add(category)
    if required.get(tid, set()) - covered:
        raise ValueError(f'{tid} missing distinct matchup coverage')
    if tid == 1141 and categories != {1, 2}:
        raise ValueError('Whitney needs both physical and special responses')

    if sum(bool(s.get('matchups')) for s in ms['intended_solutions']) >= 3:
        if len(covered) < 2 or len(attacks) < 2:
            raise ValueError(f'{tid} repeated single tactical answer')
        if not any(moves.files[lut.move_id(m)][4] in (0, 100, 101) for m in attacks):
            raise ValueError(f'{tid} needs a reliable accuracy option')
    if tid == 869 and len(elements) < 2:
        raise ValueError('Korrina needs independent coverage types')
    if tid == 1059 and not any('Belly Drum' in s['role'] and 'Poliwrath' in s['matchups']
                               for s in ms['intended_solutions']):
        raise ValueError('Chuck needs an explicit Belly Drum response')


def check_battle_facts(tid, party, text, mega_abilities):
    """Validate tactical prerequisites against each actual opponent variant."""
    mons = {p['species']: p for p in party}

    def require(name, ability=None, item=None, moves=()):
        mon = mons.get(name)
        if (not mon or (ability and ability != mon.get('ability'))
                or (item and item != mon.get('item')) or not set(moves) <= set(mon['moves'])):
            raise ValueError(f'tr_{tid} review tactical facts for {name}')

    if tid == 772:
        require('Golurk', item='Choice Band')
        require('Gengar', item='Focus Sash')
    if tid in (378, 379, 380, 684, 685, 686):
        monkey, starter = [('Simipour', 'Emboar'), ('Simisage', 'Samurott'),
                           ('Simisear', 'Serperior')][tid % 3]
        require(monkey, item='Sitrus Berry' if tid < 684 else 'Focus Sash')
        require(starter, item='Life Orb')
        if f'{monkey} with {starter}' not in text:
            raise ValueError(f'tr_{tid} explain the {monkey} and {starter} branch')

    # Include plural and possessive phrases, e.g. "A and B’s Air Balloons".
    for name, mon in mons.items():
        subject = r'\b' + re.escape(name) + r'\b'
        for item in ('Air Balloon', 'Sitrus Berry', 'Rocky Helmet', 'Leftovers'):
            label = re.escape(item) + r's?\b'
            if re.search(subject + r"(?:[’']s| holds| has| carries| with)(?: an?| its)? " + label, text):
                require(name, item=item)
        for ability in ('Defeatist', 'Tough Claws', 'Corrosion', 'Sand Rush', 'Piercing Drill'):
            if re.search(subject + r"(?:[’']s| has| with) " + ability + r'\b', text):
                if ability not in (mon.get('ability'), mega_abilities.get(name)):
                    raise ValueError(f'tr_{tid} wrong ability for {name}: {ability}')

    # A guaranteed knockout needs a damage proof. A type advantage is insufficient.
    if re.search(r'\bOHKO|one.hit (?:KO|knockout)|KO .{1,30} before Sticky Web', text, re.I):
        raise ValueError(f'tr_{tid} unsupported knockout claim')
    if tid in (766, 844):
        holder = {766: 'Ribombee', 844: 'Ariados'}[tid]
        require(holder, item='Focus Sash')
        if not re.search(holder + r'[^.]{0,40}Focus Sash', text):
            raise ValueError(f'tr_{tid} missing Focus Sash warning for {holder}')
    if tid == 1260:
        require('Weavile', item='Heavy-Duty Boots')
    if tid == 844:
        require('Ariados', moves=['Sticky Web'])
        require('Masquerain', 'Intimidate')
        if 'Rock and Electric both deal 2×' not in text or re.search(r'4[x×]', text, re.I):
            raise ValueError('Review Masquerain type multipliers')
    if tid in (341, 776, 1243):
        require('Dragonite', 'Multiscale', 'Heavy-Duty Boots')
        if re.search(r'Stealth Rock[^.]{0,70}(?:break|chip)[^.]{0,30}(?:Dragonite|Multiscale)|Multiscale Dragonite[^.]{0,40}Stealth Rock', text, re.I):
            raise ValueError('Heavy-Duty Boots protect Dragonite from hazards')
    if tid == 5:
        require('Archeops', 'Tough Claws', 'Sitrus Berry', ['Acrobatics'])
        require('Klinklang', item='Air Balloon')
        if 'Defeatist' in text:
            raise ValueError('N’s Archeops does not have Defeatist')
    elif tid == 1061:
        require('Magnezone', item='Air Balloon')
        require('Tinkaton', item='Sitrus Berry')
        if re.search(r'Tinkaton(?:[’\x27]s)? Air Balloon|Air Balloons? (?:on )?(?:Magnezone (?:and|&) )?Tinkaton', text, re.I):
            raise ValueError('Incorrect Air Balloon ownership for Tinkaton')
    elif tid == 822:
        require('Pikachu', moves=['Grass Knot', 'Brick Break'])
        require('Voltorb', moves=['SonicBoom'])
        if re.search(r'Ground.types? wall|wall (?:both )?Voltorb', text, re.I) or not all(
                move in text for move in ('Grass Knot', 'Brick Break')):
            raise ValueError('Surge needs both coverage warnings')
    elif tid in (157, 765):
        require('Salandit', 'Corrosion', moves=['Toxic'])
        if 'Corrosion' not in text or re.search(r'immune to Poison|blocks Poison attacks', text, re.I):
            raise ValueError('Roxie needs the Corrosion exception')
    elif tid in (158, 768):
        require('Excadrill', 'Sand Rush', 'Excadrite')
        if mega_abilities.get('Excadrill') != 'Piercing Drill' or 'Sand Rush Mega Excadrill' in text:
            raise ValueError('Clay needs separate base and Mega abilities')
    elif tid == 834:
        require('Venusaur', 'Chlorophyll', moves=['Sunny Day', 'Weather Ball'])
        if mega_abilities.get('Charizard') != 'Drought':
            raise ValueError('Red needs Drought on Mega Charizard Y')
