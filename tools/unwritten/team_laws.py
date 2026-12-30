"""Judge Unwritten's route tactics, briefings, pacing and early encounters. Needs no ROM.

Vol. II proves these laws against its own reviewed teams and a built ROM. Unwritten replaces nearly every team,
so its text, odds and floors need their own review. See docs/unwritten/DOCTRINE.md.
"""
import json
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from tools.unwritten.base_lib import ENC_TO_LOGICAL_AREA, TYPES, duplicate_species, norm_key
from tools.unwritten.base_matchups import multiplier
from tools.unwritten import wild_laws

DATA = Path(__file__).resolve().parents[2] / 'data'
# Ordinary words that are also moves, and effects a team can cause through an ability.
WORDS = {*TYPES, 'Return', 'Rest', 'Attack', 'Recover', 'Slash', 'Charge', 'Swift', 'Counter', 'Endure', 'Cut', 'Block',
         'Absorb', 'Pressure', 'Powder'}
EFFECTS = {'Grassy Terrain': 'Grassy Surge', 'Psychic Terrain': 'Psychic Surge', 'Electric Terrain': 'Electric Surge',
           'Misty Terrain': 'Misty Surge'}
FLINCHES = {'airslash', 'astonish', 'bite', 'darkpulse', 'extrasensory', 'headbutt', 'iciclecrash', 'ironhead', 'rockslide',
            'stomp', 'waterfall', 'zenheadbutt'}
MAX_HELD_ITEMS, MAX_HELD_ITEMS_OVERALL = 50, 35


@lru_cache(1)
def vocabulary():
    species, core = wild_laws.guide_data()
    terms = {row['n']: 'species' for (_, form), row in species.items() if not form}
    for row in species.values():
        terms.update(dict.fromkeys(filter(None, row['ab']), 'ability'))
    for move in core['MOVES'].values():
        terms[move[0]] = 'move'
    for word in WORDS:
        terms.pop(word, None)
    pattern = '|'.join(re.escape(t) for t in sorted(terms, key=len, reverse=True))
    return terms, re.compile(rf'(?<!\w)(?:{pattern})(?!\w)')


def strangers(text, party):
    """Return the Pokémon, moves and abilities a text names that no party member brings."""
    terms, pattern = vocabulary()
    known = {m['species'] for m in party} | {move for m in party for move in m['moves']}
    for mon in party:
        row = wild_laws.facts({'name': mon['species'], 'form': mon.get('form', 0)})
        known |= {row['n'], mon.get('ability') or ''}
    known |= {effect for effect, ability in EFFECTS.items() if ability in known}
    for item in filter(None, (m.get('item') for m in party)):
        text = text.replace(item, '')
    return sorted({t for t in pattern.findall(text) if t not in known})


@lru_cache(1)
def act_three_teams():
    """The rescaled Act III teams in the guide's export, keyed by trainer. Their moves change with their levels."""
    spec = json.loads((DATA / 'unwritten/johto_option_a_trainers.json').read_text())
    rows = json.loads((DATA.parent / 'web/src/lib/unwritten-parties.json').read_text())
    core = wild_laws.guide_data()[1]
    windows = {t['id']: t.get('cap') for key in ('gym_leaders', 'rivals', 'story_bosses') for t in spec[key]}
    windows |= {tid: zone['split_cap'] for zone in spec['route_and_gym_zones'] for tid in zone['trainer_ids']}

    def party(tid, *, challenge=False):
        if challenge:
            tid = rows[f'{tid}:0'].get('challengeParty', tid)
        found = [rows[f'{tid}:{slot}'] for slot in range(6) if f'{tid}:{slot}' in rows]
        return [{'species': core['BASE_NAMES'][r['i']], 'level': r['lv'], 'ability': r['ab'], 'item': r['it'] or None,
                 'moves': [core['MOVES'][str(m)][0] for m in r['mvs']]} for r in found]
    return windows, party


def rescaled():
    """Laws 14 and 15 for the teams that tools, not people, move to Unwritten's levels."""
    from tools.unwritten.teams import act_one_teams
    from tools.unwritten.trainer_profiles import IDLE_MOVES, UNFAIR_MOVES

    errors = []
    _, _, lineups = act_one_teams()

    def check_species(label, names, bw1_tid=None):
        try:
            ids = [wild_laws.facts({'name': name})['i'] for name in names]
        except KeyError as exc:
            errors.append(f'[Law 15 Species] {label}: unknown species {exc}')
            return
        if duplicate_species(ids, bw1_tid=bw1_tid):
            errors.append(f'[Law 15b Duplicate Species] {label}: {names}')

    for tid, lineup in lineups.items():
        check_species(f'Act I tr_{tid}', lineup, tid)
    windows, party = act_three_teams()
    teams = {f'Act III tr_{tid}': party(tid) for tid in windows}
    for label, team in teams.items():
        check_species(label, [m['species'] for m in team])
    areas = json.loads((DATA / 'unwritten/bw1_world_pickups.json').read_text())
    for area in (*areas['areas'].values(), *areas['landmarks'].values()):
        for trainer in area.get('trainers', []):
            tid = trainer['tid']
            label = f"Act I tr_{tid} {trainer['name']}"
            teams[label] = trainer['party']
            names = [m['species'] for m in trainer['party']]
            if tid in lineups and names != lineups[tid]:
                errors.append(f'[Law 15 Team] {label}: regenerate the Act I guide roster')
            check_species(label, names, tid)
    # Handmade bosses may use Explosion or Trick on purpose. validate_base and doctrine.py judge those sets.
    planned = {'selfdestruct', 'explosion', 'trick', 'switcheroo', 'curse', 'memento', 'focuspunch'}
    power = {move[0]: move[3] for move in wild_laws.guide_data()[1]['MOVES'].values()}
    for label, team in teams.items():
        if not team:
            errors.append(f'[Law 15 Team] {label}: the guide export has no team. Regenerate it.')
        for mon in team:
            moves = {norm_key(m): m for m in mon['moves']}
            if unfair := (UNFAIR_MOVES | IDLE_MOVES - planned) & set(moves):
                errors.append(f"[Law 14 Moves] {label} {mon['species']} knows {sorted(moves[m] for m in unfair)}")
            if not any(power[m] for m in mon['moves']):
                errors.append(f"[Law 15a Attack] {label} {mon['species']} cannot attack")
    return errors


def fair_sets(teams, bosses):
    """Laws 14 and 15 for every written set: no banned moves, flinch locks, or items that disable a move."""
    from tools.unwritten.trainer_profiles import CHOICE_ITEMS, UNFAIR_MOVES

    category = {norm_key(move[0]): move[2] for move in wild_laws.guide_data()[1]['MOVES'].values()}
    rows = [(f"Act I {b['name']}", m['species_name'], m.get('ability_name'), m['item_name'], m['move_names'])
            for b in bosses for m in (*b['roster'], *filter(None, [b.get('challenge_addition')]))]
    for tid, team in teams.items():
        sets = (team.get('challenge') or {}).get('sets', [])
        for slot, mon in enumerate(team['pokemon']):
            for written in (mon, *sets[slot:slot + 1]):
                rows.append((f"tr_{tid} {team['name']}", mon['species'], mon.get('ability'), written.get('item'), written['moves']))
    spec = json.loads((DATA / 'unwritten/johto_option_a_trainers.json').read_text())
    rows += [(f"Act III {t['name']}", m['species'], m.get('ability'), m.get('item'), m['moves'])
             for key in ('gym_leaders', 'rivals', 'story_bosses') for t in spec[key]
             for m in (*t['pokemon'], *(t.get('challenge_pokemon') or []))]
    errors = []
    for label, species, ability, item, names in rows:
        moves, ability, item = {norm_key(m) for m in names if m}, norm_key(ability or ''), norm_key(item or '')
        if unfair := moves & UNFAIR_MOVES:
            errors.append(f'[Law 14 Moves] {label} {species} knows {sorted(unfair)}')
        if ability == 'noguard' and 'dynamicpunch' in moves or ability == 'serenegrace' and moves & FLINCHES:
            errors.append(f'[Law 14 Flinch] {label} {species} pairs {ability} with a lock')
        idle = {m for m in moves if not category[m]} - {'trick', 'switcheroo'}
        if idle and item in CHOICE_ITEMS | {'assaultvest'}:
            errors.append(f'[Law 15a Hygiene] {label} {species} holds {item} with {sorted(idle)}')
    return errors


def challenge(teams):
    """Laws 13c, 18b and 19a: each tough team teaches its own tactic, and its text names only what it brings."""
    errors, windows, tips = [], defaultdict(list), json.loads((DATA / 'unwritten/route_tactics.json').read_text())['tips']
    checkpoints = json.loads((DATA / 'unwritten/base/checkpoints.json').read_text())['checkpoints']
    minibosses = {tid for c in checkpoints if c['kind'] == 'miniboss' for tid in c['ids']}
    if {int(tid) for tid in tips} != minibosses:
        errors.append('[Law 19a Prize Card] The three early minibosses need a tip each')
    act_three, played = act_three_teams()
    for tid, team in teams.items():
        if tid in act_three:
            team = {**team, 'pokemon': played(tid)}
        if plan := team.get('challenge'):
            label = f"tr_{tid} {team['name']}"
            party = played(tid, challenge=True) if tid in act_three else [{**mon, **{k: v for k, v in alt.items() if v}} for mon, alt in zip(team['pokemon'], plan['sets'])]
            if len(plan['responses']) != 2 or not all((plan['tactic'], plan['title'], plan['plan'], *plan['responses'])):
                errors.append(f'[Law 18b Tactic] {label}: needs a title, an opening play and two responses')
            if unknown := strangers(f"{plan['title']}. {plan['plan']}", party):
                errors.append(f'[Law 13c Claims] {label}: the plan names {unknown}')
            if int(plan['party_id']) <= 930:
                windows[f'Act III cap {act_three[tid]}' if tid in act_three else plan['window']].append((plan['tactic'], label))
        if tip := tips.get(str(tid)):
            if unknown := strangers(tip, team['pokemon']):
                errors.append(f"[Law 13c Claims] tr_{tid} {team['name']}: the tip names {unknown}")
        if lesson := team.get('lesson'):
            mon, mechanic = team['pokemon'][lesson['slot']], lesson['mechanic']
            taught = {re.sub(r'\W', '', x) for x in (mon.get('ability') or '', *mon['moves'])}
            if re.sub(r'\W', '', mechanic) not in taught:
                errors.append(f"[Law 18b Specialist] tr_{tid} {team['name']}: {mon['species']} cannot show {mechanic}")
    for window, plans in windows.items():
        for tactic, count in Counter(tactic for tactic, _ in plans).items():
            if count > 1:
                errors.append(f'[Law 18b Variety] {window} repeats {tactic}: {[who for t, who in plans if t == tactic]}')
    return errors


def pacing(teams, kanto, johto_extra):
    """Law 17. Unwritten routes hold more items than Vol. II's on purpose, but stay as short."""
    errors, regions = [], defaultdict(list)
    for route in json.loads((DATA / 'unwritten/base/trainers_routes.json').read_text())['trainers']:
        if team := teams.get(route['id']):
            regions[route['region']].append(team['pokemon'])
    regions["Kanto"] = kanto
    regions["Johto"].extend(t["pokemon"] for t in johto_extra)
    for region, parties in regions.items():
        size = sum(map(len, parties)) / len(parties)
        if not 2.2 <= size <= 2.8:
            errors.append(f'[Law 17 Pacing] {region}: {size:.2f} Pokémon a team')
        if any(len(p) > 5 for p in parties):
            errors.append(f'[Law 17 Pacing] {region}: a route trainer brings six Pokémon')
    limits = [(region, parties, MAX_HELD_ITEMS) for region, parties in regions.items()]
    for region, parties, limit in [*limits, ('All routes', sum(regions.values(), []), MAX_HELD_ITEMS_OVERALL)]:
        mons = [m for p in parties for m in p]
        rate = 100 * sum(bool(m.get('item')) for m in mons) / len(mons)
        if rate > limit:
            errors.append(f'[Law 17 Items] {region}: {rate:.1f}% hold items, limit {limit}%')
    return errors


def briefings(milestones, bosses, teams):
    """Law 13c for Act I. A lesson describes the leader or the player's reviewed answers, never an old roster."""
    errors = []
    by_id = {boss['bw1_trainer_id']: boss for boss in bosses}
    for m in milestones:
        party = [{'species': p['species_name'], 'moves': p['move_names'], 'ability': p.get('ability_name')}
                 for tid in m['bw1_trainer_ids'] for p in by_id[tid]['roster']]
        party += [{'species': a['species'], 'moves': a['moves']} for a in m['intended_solutions']]
        for field in ('lesson', 'title'):
            if unknown := strangers(m[field], party):
                errors.append(f"[Law 13c Claims] {m['id']} {field} names {unknown}")
        for answer in m['intended_solutions']:
            if unknown := strangers(answer['role'], party):
                errors.append(f"[Law 13c Claims] {m['id']} {answer['species']} names {unknown}")
        if unknown := strangers(m['bw2_contrast'], teams[m['act2_trainer']]['pokemon']):
            errors.append(f"[Law 13c Claims] {m['id']} contrast names {unknown}")
    return errors


def spoken(parties):
    """Law 13a. Unwritten's own gym guides and cameo introductions describe the team the player is about to meet."""
    errors = []
    guides = json.loads((DATA / 'unwritten/story/gym_leaders.json').read_text())['dialogue_patches']['briefings']
    replaced = {(g['text_bank'], g['msg_id']) for g in guides}
    hints = json.loads((DATA / 'unwritten/base/dialogue_hints.json').read_text())['hints']
    rebuilt = json.loads((DATA / 'unwritten/johto_option_a_trainers.json').read_text())['gym_leaders']
    for guide in guides:
        text = ' '.join(re.sub(r'\[\w+\]', ' ', guide['text']).split())
        if unknown := strangers(text, parties[guide['trainer_id']]):
            errors.append(f"[Law 13a Briefing] {guide['key']} names {unknown}")
    for hint in hints:
        leader = next((g for g in rebuilt if f"({g['name']}" in hint['gym']), None)
        if leader and hint.get('kind') != 'reactivity' and (hint['bank_id'], hint['line_id']) not in replaced:
            text = ' '.join(re.sub(r'\[\w+\]', ' ', hint['text']).split())
            if unknown := strangers(text, parties[leader['id']]):
                errors.append(f"[Law 13a Briefing] {hint['gym']} still names {unknown}")
    return errors


def attacks(slot, foe, cap):
    """Yield the same-type attacks a recruit learns by the cap that are strong against the ace."""
    row, target = wild_laws.facts(slot), wild_laws.facts(foe)
    moves = wild_laws.guide_data()[1]['MOVES']
    defence = [TYPES[t] for t in target['t']]
    for level, move, *_ in row['ls']:
        _, kind, category, power, *_ = moves[str(move)]
        if level <= cap and category and power and kind in row['t'] and multiplier(TYPES[kind], defence) > 1:
            yield kind, category, power


def answers(slot, foe, cap):
    return any(attacks(slot, foe, cap))


def odds(areas, foe, cap):
    """Chance that one first encounter per area yields an answer, and again without the best area."""
    chances = {}
    for area, slots in areas.items():
        weights = wild_laws.WEIGHTS['grass_slots']
        if share := sum(w for slot, w in zip(slots, weights) if answers(slot, foe, cap)):
            chances[area] = share / 100

    def reach(values):
        miss = 1
        for value in values:
            miss *= 1 - value
        return 100 * (1 - miss)
    ranked = sorted(chances.values())
    return chances, reach(ranked), reach(ranked[:-1])


def area_name(route, key):
    """Floors of one dungeon count as one area."""
    if key == 'enc_id':
        return ENC_TO_LOGICAL_AREA[route[key]]
    return re.sub(r' (?:Outer|Inner|B?\d+F)$', '', re.sub(r' \(.*\)$', '', route['name']))


def endures(slot, foe):
    row, target = wild_laws.facts(slot), wild_laws.facts(foe)
    return all(multiplier(TYPES[kind], [TYPES[t] for t in row['t']]) < 1 for kind in target['t'])


def johto_slots(routes):
    """Yield (split, method, slot) for every Act III wild slot before the postgame."""
    for route in routes:
        split = wild_laws.JOHTO_BANDS.get(route['enc_id'], (9,))[0]
        for method in wild_laws.WEIGHTS:
            opens = wild_laws.JOHTO_UNLOCKS['surf'] if method in wild_laws.SURF else 0
            if split < 9:
                yield from ((max(split, opens), method, slot) for slot in route.get(method) or ())


def johto_picks(leader, routes, limit=6):
    """The strongest wild answers to a Johto leader's ace, one per family. The guide's planner lists them."""
    foe = {'name': leader['pokemon'][-1]['species'], 'form': leader['pokemon'][-1].get('form', 0)}
    target = wild_laws.facts(foe)
    best = {}
    for split, _, slot in johto_slots(routes):
        if split > leader['gym_order'] or slot['min_lv'] > leader['cap']:
            continue
        row = wild_laws.facts(slot)
        blow = max((power * row['st'][1 if category == 1 else 3] * multiplier(TYPES[kind], [TYPES[t] for t in target['t']])
                    for kind, category, power in attacks(slot, foe, leader['cap'])), default=0)
        family = wild_laws.family_root(row['i'])
        score = (blow, endures(slot, foe), row['st'][6])
        if (blow or score[1]) and score > best.get(family, ((0,),))[0]:
            best[family] = (score, slot)
    return [slot for _, slot in sorted(best.values(), key=lambda pick: pick[0], reverse=True)[:limit]]


def counterplay(teams, rebuilt, overlay, act_three):
    """Law 13 for Acts II and III: three wild species a player can already own answer each boss's ace.

    An answer hits it hard with a move of its own type, or resists every type the ace shares.

    Act I names its answers in curriculum.json. Vol. II's named answers fit its own teams, not these ones.
    """
    def slots(route, splits):
        return [(splits, s) for key, rows in route.items() if key.endswith('_slots') for s in rows]

    wild = {'act_two': [], 'act_three': []}
    for place in json.loads((DATA / 'unwritten/base/encounters.json').read_text())['locations']:
        route = overlay.get(place['enc_id'], {})
        base = [{'name': s['species'], 'form': s.get('form', 0), 'min_lv': s['min']}
                for method, rows in place['methods'].items() if f'{method}_slots' not in route for s in rows]
        wild['act_two'] += [(place['split'], s) for s in base] + slots(route, place['split'])
    wild['act_three'] = [(split, slot) for split, _, slot in johto_slots(act_three)]

    fights = [('act_two', m['name'], m['split'], m['cap'], teams[m['trainer_ids']['Normal']]['pokemon'])
              for m in json.loads((DATA / 'unwritten/base/curriculum.json').read_text())['milestones']
              if m['trainer_ids']['Normal'] not in rebuilt]
    fights += [('act_three', g['name'], g['gym_order'], g['cap'], g['pokemon']) for g in rebuilt.values()]
    errors = []
    for act, boss, split, cap, party in fights:
        ace = {'name': party[-1]['species'], 'form': party[-1].get('form', 0)}
        pool = {s['name']: s for at, s in wild[act] if at <= split and s['min_lv'] <= cap}
        found = [name for name, slot in pool.items() if answers(slot, ace, cap) or endures(slot, ace)]
        if len(found) < 3:
            errors.append(f"[Law 13 Counterplay] {act} {boss}: only {found} answer {ace['name']} by Lv. {cap}")
    return errors


def kept_sources(overlay):
    """Law 13: a land catch that Vol. II's curriculum names must survive Act II's changes. The pack refuses it otherwise."""
    bases = {x['enc_id']: x['methods'] for x in json.loads((DATA / 'unwritten/base/encounters.json').read_text())['locations']}
    land = [m for m, key in wild_laws.METHODS.items() if key in wild_laws.LAND]
    errors = []

    def families(slots):
        return {wild_laws.family_root(wild_laws.facts(s)['i']) for s in slots}
    for boss in json.loads((DATA / 'unwritten/base/curriculum.json').read_text())['milestones']:
        for answer in boss['intended_solutions'] if boss.get('region') != 'Johto' else ():
            route = overlay.get(answer['source_enc_id'])
            if not route:
                continue
            base = {m: [{'name': s['species'], 'form': s.get('form', 0)} for s in bases[answer['source_enc_id']].get(m, ())]
                    for m in land}
            now = [s for m in land for s in route.get(wild_laws.METHODS[m]) or base[m]]
            root = wild_laws.family_root(wild_laws.facts({'name': answer['species'].split(':')[0]})['i'])
            if root in families(s for m in land for s in base[m]) and root not in families(now):
                errors.append(f"[Law 13 Sources] {boss['name']}: {route['name']} no longer has {answer['species']}")
    return errors


def grass_by_act(act_one, bands, act_three, overlay):
    """Yield (act, area, split, slots) for the ordinary grass a player can reach in each act."""
    for route in act_one:
        if route.get('grass_slots') and 'Postgame' not in route['name']:
            yield 'act_one', area_name(route, 'bw1_encounter_id'), route['split'], route['grass_slots']
    locations = {x['enc_id']: x for x in json.loads((DATA / 'unwritten/base/encounters.json').read_text())['locations']}
    for split, window in enumerate(json.loads((DATA / 'unwritten/base/checkpoints.json').read_text())['windows']):
        for eid in window['grass']:
            base = [{'name': s['species'], 'form': s.get('form', 0)} for s in locations[eid]['methods']['grass']]
            yield 'act_two', ENC_TO_LOGICAL_AREA[eid], split, overlay.get(eid, {}).get('grass_slots') or base
    for route in act_three:
        if route.get('grass_slots') and route['enc_id'] in bands:
            yield 'act_three', area_name(route, 'enc_id'), bands[route['enc_id']][0], route['grass_slots']


def first_catches(grass, parties, policy):
    """Laws 20 to 22: enough areas, two sources for every ace, and floors that hold on every starter branch."""
    errors, acts = [], defaultdict(list)
    gifts = json.loads((DATA / 'unwritten/bw1_gifts.json').read_text())['v3-ch-1']
    monkeys = [g for g in gifts if g['id'] == 'v3-gf-dreamyard-monkey']
    if (len(monkeys) != 1 or monkeys[0]['kind'] != 'gift' or monkeys[0]['zone'] != 152
            or monkeys[0]['script'] != 1 or monkeys[0]['level'] != 10
            or set(monkeys[0]['species']) != {'Pansage', 'Pansear', 'Panpour'}):
        errors.append('[Law 20b Gift] Missing Dreamyard starter counter')

    for act, area, split, slots in grass:
        acts[act].append((split, area, slots))
    for act, tables in acts.items():
        for window in policy[act]:
            areas = {}
            for split, area, slots in sorted(tables, key=lambda t: t[:2]):
                if split <= window['split']:
                    areas.setdefault(area, slots)
            if len(areas) < window['min_areas']:
                errors.append(f"[Law 20a Areas] {act} {window['boss']}: {len(areas)}, needs {window['min_areas']}")
            for tid in window['trainers']:
                ace = parties[act, tid][-1]
                foe = {'name': ace.get('species_name') or ace['species'], 'form': ace.get('form', 0)}
                chances, *reached = odds(areas, foe, window['cap'])
                label = f"{act} {window['boss']} tr_{tid} {foe['name']}"
                gift = (act == 'act_one' and window['boss'] == 'Striaton'
                        and window.get('gift') == 'Dreamyard monkey' and tid in (11, 12, 13))
                if 'gift' in window and not gift:
                    errors.append(f'[Law 20b Gift] {label}: unknown gift')
                if len(chances) + gift < 2:
                    errors.append(f'[Law 20b Second Source] {label}: only {[*chances]} answers the ace')
                for name, value in zip(('coverage', 'after_loss'), reached):
                    if value < window[f'min_{name}_pct']:
                        errors.append(f"[Law 21 Odds] {label}: {name} {value:.1f}%, floor {window[f'min_{name}_pct']}%")
    return errors
