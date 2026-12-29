"""Challenge route contracts and a reproducible opening attrition screen."""
import json
from pathlib import Path
from collections import Counter
from functools import lru_cache
from random import Random
from struct import unpack_from

from tools.unwritten.base_lib import (TYPES, CHALLENGE_PARTIES, read_personal, BATTLE_FORMAT_TO_ID, TR3D_FILE_IDX, challenge_team,
                             personal_index_for, item_issue, norm_key, _decode_raw_n092_party)
from tools.unwritten.base_matchups import blocked_by, multiplier
from tools.unwritten.base_preparation import ALLY_ONLY, OPTIONAL, SEASONS, battles, capture_moves, branch_orders, campaign_order

# Independently reviewed requirements shared with the guide workbench.
DATA = Path(__file__).resolve().parents[2] / 'data' / 'unwritten' / 'base'
PLAYS = {int(k): v for k, v in json.loads((DATA / 'route_tactics.json').read_text()).items()}


def check_tactic(tid, team):
    slots = PLAYS[tid]
    if len(slots) != len(team):
        raise ValueError(f'Law 18b: tr_{tid} changed team size')
    for mon, required in zip(team, slots, strict=True):
        for key in ('species', 'ability', 'item'):
            if key in required and mon.get(key) != required[key]:
                raise ValueError(f'Law 18b: tr_{tid} lost {required[key]}')
        for move in required['moves']:
            if move not in mon['moves']:
                raise ValueError(f'Law 18b: tr_{tid} lost {move}')


def check_partners(tid, team, typing, move_id):
    """Reserves can replace either lead. Require persistent immunity, even after a balloon pops."""
    spread = {'Earthquake': 'Ground', 'Bulldoze': 'Ground', 'Surf': 'Water',
              'Discharge': 'Electric', 'Lava Plume': 'Fire', 'Sludge Wave': 'Poison',
              'Boomburst': 'Normal', 'Explosion': 'Normal', 'Self-Destruct': 'Normal'}
    for slot, user in enumerate(team):
        for move in user['moves']:
            if move not in spread:
                continue
            kind = spread[move]
            for other, ally in enumerate(team):
                if slot == other or not multiplier(kind, typing(ally)):
                    continue
                if not blocked_by(kind, move_id(move), user['ability'], ally['ability'], None):
                    raise ValueError(f'Law 23b: tr_{tid} slot {slot+1} {move} hits partner {other+1}')


SCHOOL_ENDINGS = {'Snivy': 817, 'Tepig': 818, 'Oshawott': 819}


def school_sequence(raw):
    """Guard the existing Trevor -> Tierno -> one Shauna branch and common prize."""
    offsets = (1061, 1145, 1234, 1267, 1281)
    ids = (821, 820, *SCHOOL_ENDINGS.values())
    for off, tid in zip(offsets, ids, strict=True):
        if unpack_from('<4H', raw, off) != (0x85, tid, 0, 1):
            raise ValueError(f'Law 18c: school battle changed at {off}')
    for off, starter in ((1215, 0), (1248, 1)):
        if unpack_from('<4H', raw, off) != (9, 0x4030, 8, starter):
            raise ValueError(f'Law 18c: school starter condition changed at {off}')
    if unpack_from('<8H', raw, 1377) != (42, 0x8000, 1000, 42, 0x8001, 1, 28, 0xaf5):
        raise ValueError('Law 19a: missing school completion reward')
    return dict(script=872, order=list(ids[:2]), endings=list(ids[2:]), reward_id=1000)


def check_journey(audit, trainers, headers, parties, milestones, personal, learnsets, moves, windows, spreads, scripts, stage, milestone_stages):
    lut = audit.lut
    audit.report['school'] = school_sequence(scripts.files[872])
    records = parties.files[TR3D_FILE_IDX]
    if set(PLAYS) != {tid for tid, t in trainers.items() if t.get('challenge') and int(t['challenge'].get('party_id', 0)) <= 930}:
        raise ValueError('Law 18b: missing or unreviewed Challenge team')
    for tid, play in PLAYS.items():
        t = trainers[tid]
        plan = t['challenge']
        header = headers.files[tid]
        fmt = t['battle_format']
        team = challenge_team(t)['pokemon']
        check_tactic(tid, team)
        if fmt == 'Double':
            def typing(mon):
                idx = personal_index_for(personal, lut.rom_species(mon['species']), mon.get('form', 0))
                return tuple(TYPES[i] for i in personal.files[idx][6:8])
            check_partners(tid, team, typing, lut.move_id)
        for mon in team:
            if not any(moves.files[lut.move_id(m)][2] for m in mon['moves']):
                raise ValueError(f'Law 18b: tr_{tid} needs a damaging move')
            reason = item_issue(norm_key(mon.get('item') or ''), {norm_key(m) for m in mon['moves']})
            if reason:
                raise ValueError(f'Law 18b: tr_{tid} {reason}')
            if fmt == 'Single' and ALLY_ONLY.intersection(mon['moves']):
                raise ValueError(f'Law 23b: unusable partner move tr_{tid}')
        audit.rows['18b'].append(dict(trainer=tid, title=plan['title'], requirements=play,
                                     moves=[m for slot in play for m in slot['moves']], responses=plan['responses']))
        ids = [unpack_from('<H', records, 16 + (tid * 3 + mode) * 96 + 14)[0] for mode in range(3)]
        if ids != [0, 0, plan['party_id']] or ids[2] not in CHALLENGE_PARTIES:
            raise ValueError(f'Law 4: Challenge party selection tr_{tid}')
        decoded = _decode_raw_n092_party(headers.files[ids[2]], parties.files[ids[2]])
        ordinary = _decode_raw_n092_party(header, parties.files[tid])
        def loadout(party):
            return [(row['item_id'], sorted(row['move_ids'])) for row in party]
        if loadout(decoded) == loadout(ordinary):
            raise ValueError(f'Law 4: identical encoded loadouts tr_{tid}')
        for source, actual in zip(team, decoded, strict=True):
            expected = dict(rom_species=lut.rom_species(source['species']), form=source.get('form', 0),
                            level=source['level'], item_id=lut.item_id(source.get('item')),
                            move_ids=[lut.move_id(m) for m in source['moves']])
            if actual != expected:
                raise ValueError(f'Law 4: alternate party mismatch tr_{tid}')
        audit.rows['4'].append(dict(trainer=tid, sources=[tid, tid, ids[2]]))
        area = t['victory_location']
        prize = unpack_from('<H', header, 18)[0]
        if tid not in audit.routes.get(area, ()) or not prize or prize != lut.item_id(t['victory_item']):
            raise ValueError(f'Law 19a: check reward and map tr_{tid}')
        audit.rows['19a'].append(dict(trainer=tid, location=area, prize=t['victory_item']))
        if header[12] & 7 != 7 or (fmt in ('Double', 'Triple') and not header[12] & 128):
            raise ValueError(f'Law 23b: missing AI flags tr_{tid}')
        audit.rows['23b'].append(dict(trainer=tid, flags=header[12], format=fmt))
    predecessors = {}
    for order in branch_orders():
        previous = None
        for event in campaign_order(audit.rows['13d'], order, include_optional=False):
            predecessors.setdefault(event['trainer'], set()).add(previous)
            previous = event['trainer']
    for ms in milestones:
        tid = ms['trainer_ids']['Normal']
        encounters = list(battles(ms))
        audit.rows['18c'].append(dict(trainer=tid, optional=tid in OPTIONAL, battles=encounters,
                                     prior_core=sorted(predecessors.get(tid, ())),
                                     consecutive=ms.get('followup_trainers', [])))
    opening_areas = {(w['gym'], w['season']): w for w in audit.rows['20a']}
    for row in audit.rows['13d']:
        for season in SEASONS:
            # Only count complete, in-cap ordinary grass pools. For the opening,
            # prefer the explicitly reviewed list over the broader split estimate.
            named_grass = set()
            for eid, pool in audit.catches.items():
                names = audit.zones.get(eid, set())
                if len(names) != 1 or stage(eid) > milestone_stages.get(row['trainer'], 0):
                    continue
                total = sum(c.pct for c in pool if c.method == 'grass' and c.season in (season, 'all')
                            and c.split <= row['access_split'] and c.high <= row['verification_level'])
                if total == 100:
                    named_grass.update(names)
            if (row['trainer'], season) in opening_areas:
                named_grass = set(opening_areas[row['trainer'], season]['areas'])
            sources = {}
            for a in row['answers']:
                if a['unverified'] or season not in a['available_seasons'] or a['tier'] > 2:
                    continue
                names = audit.zones.get(a['source'], set())
                if len(names) == 1:
                    roles = {o['tag'] for o in a['options']} or set(a['tools'])
                    sources.setdefault(next(iter(names)), set()).update(roles)
            if len(sources) < 2:
                raise ValueError(f"Law 20b: tr_{row['trainer']} needs two independent sources in {season}")
            audit.rows['20b'].append(dict(trainer=row['trainer'], season=season,
                                         grass_by_split=sorted(named_grass),
                                         roster_after_one_loss=min(6, len(named_grass)),
                                         areas={k: sorted(v) for k, v in sources.items()},
                                         remaining_after_loss=max(0, len(sources) - 1)))
    for tid in [226, 269, 270] + [i for i in PLAYS if i != 226 and trainers[i]['battle_format'] != 'Single']:
        t = trainers[tid]
        fmt = t['battle_format']
        if headers.files[tid][2] != BATTLE_FORMAT_TO_ID[fmt.lower()] or len(t['pokemon']) < (2 if fmt == 'Double' else 3):
            raise ValueError(f'Law 19b: incomplete format lesson tr_{tid}')
        audit.rows['19b'].append(dict(trainer=tid, format=fmt, split=t['split']))
    check_route_tiers(audit, trainers, personal, learnsets, moves, windows, spreads, stage)
    args = audit, trainers, personal, learnsets, moves, windows[0]['grass'], spreads
    runs = list(opening(*args))
    # Counterfactual control only. It must never decide the starter fairness gate.
    audit.report['opening_matched_endings'] = list(opening(*args, matched=True))
    audit.rows['22'].extend(runs)
    for mode in ('Normal', 'Challenge'):
        cohort = [r for r in runs if r['mode'] == mode]
        rates = [r['wiped'] / r['trials'] for r in cohort]
        gap = round(100 * (max(rates) - min(rates)), 2)
        audit.report.setdefault('opening_starter_gap_pct', {})[mode] = gap
        if gap > audit.policy['opening_starter_gap_pct']:
            audit.warn('22', mode, f'Opening starter gap of {gap} percentage points needs replay review')


# Use the ROM move ID so that shortened and localized names are immaterial.
HIT_RULES = json.loads((DATA / 'move_hits.json').read_text())
FIXED_HITS = {int(mid): n for mid, n in HIT_RULES['fixed'].items()}
VARIABLE_HITS = set(HIT_RULES['variable'])


def hit_count(mid, ability, rng=None):
    if mid not in VARIABLE_HITS:
        return FIXED_HITS.get(mid, 1)
    if ability == 'Skill Link':
        return 5
    # Gen V uses 3:3:1:1. Use the mean only for move selection.
    return 3 if rng is None else rng.choice((2, 2, 2, 3, 3, 3, 4, 5))


def damage_model(audit, trainers, personal, learnsets, moves, spreads):
    lut = audit.lut

    @lru_cache(None)
    def build(idx, level, tid=0, slot=0, mode=0, alternate=True):
        raw = personal.files[idx]
        if tid:
            t = trainers[tid]
            party = (challenge_team(t) if alternate and mode == 2 and t.get('challenge') else t)['pokemon']
            mon = party[slot]
            ids = [lut.move_id(m) for m in mon['moves']]
            spread = spreads[tid][mode][slot]
            iv, ev, nat = spread['ivs'], spread['evs'], spread['nature']
            berry = mon.get('item')
            ability = mon['ability']
            partner = party[1-slot] if t.get('battle_format') == 'Double' and slot < 2 else {}
        else:
            ids = capture_moves(learnsets.files[idx], level)
            ability = lut.ability_names[read_personal(raw)['ability1']]
            partner = {}
            iv, ev, nat, berry = [15]*6, [0]*6, 0, False
        stats = [(2*base + iv[i] + ev[i]//4)*level//100 + (level+10 if not i else 5)
                 for i, base in enumerate(raw[:6])]
        if nat//5 != nat%5:
            stats[1+nat//5] = stats[1+nat//5]*11//10
            stats[1+nat%5] = stats[1+nat%5]*9//10
        attacks = tuple((TYPES[m[0]], m[2], m[3], m[4] or 100, int.from_bytes(m[6:7], 'little', signed=True), mid)
                        for mid in ids if (m := moves.files[mid])[2] and m[3] > 1)
        return (tuple(stats), tuple(TYPES[k] for k in raw[6:8]), level, attacks, berry, ability,
                partner.get('ability') == 'Friend Guard', 'Helping Hand' in partner.get('moves', ()))

    @lru_cache(None)
    def best(a, b, entered=True, burned=False):
        # The caller supplies current held items, including after consumption.
        hits = [(0, 0, 100, 0, 0)]
        for kind, cat, bp, acc, priority, mid in a[3]:
            if mid in (252, 660) and not entered:  # Fake Out, First Impression
                continue
            if mid == 809 and not b[4]:  # Poltergeist
                continue
            if mid == 682 and (burned or 'Fire' not in a[1]):  # Burn Up
                continue
            if mid in (138, 562, 798):  # No sleep, previously eaten berry or terrain assumed
                continue
            if mid == 512 and not a[4]:  # Acrobatics
                bp *= 2
            if mid == 282 and b[4]:  # Knock Off
                bp = bp * 3 // 2
            if blocked_by(kind, mid, a[5], b[5], b[4]):
                continue
            atk, defense = (1, 2) if cat == 1 else (4, 5)
            if mid in (473, 540):  # Psyshock, Psystrike
                defense = 2
            if mid == 776:  # Body Press
                atk = 2
            if a[5] == 'Technician' and bp <= 60:
                bp = bp * 3 // 2
            if a[5] == 'Huge Power' and cat == 1:
                bp *= 2
            if a[5] == 'Adaptability' and kind in a[1]:
                stab = 2
            else:
                stab = 1.5 if kind in a[1] else 1
            base = (2*a[2]//5+2)*bp*a[0][atk]//b[0][defense]//50+2
            power = base * stab * multiplier(kind, b[1])
            if b[6]:
                power *= .75
            if a[7]:
                power *= 1.5
            if a[4] == 'Life Orb':
                power *= 1.3
            if b[5] == 'Thick Fat' and kind in ('Fire', 'Ice') and a[5] != 'Mold Breaker':
                power *= .5
            hits.append((power * acc * hit_count(mid, a[5]), power, acc, priority, mid))
        return max(hits)

    def duel(a, b, hp, foe_hp, berry, rng, berries, states=None):
        # State lasts until a switch, even if the opposing slot is replaced.
        if states is None:
            states = [set(), set()]
        left = [hp, foe_hp]
        for _ in range(32):
            sides = [current(a, 'Oran Berry' if berries else a[4], states[0]), current(b, berry, states[1])]
            hits = [best(sides[i], sides[1-i], not states[i], 'burned_up' in states[i]) for i in (0, 1)]
            first = int((hits[1][3], b[0][3], rng.random()) > (hits[0][3], a[0][3], .5))
            for state in states:
                state.add('acted')
            for i in (first, 1-first):
                _, power, acc, _, mid = hits[i]
                source, target = sides[i], sides[1-i]
                if not power or rng.randrange(100) >= acc:
                    continue
                if mid == 682:
                    states[i].add('burned_up')
                for _ in range(hit_count(mid, source[5], rng)):
                    damage = max(1, int(power*rng.randint(85, 100)/100))
                    full = left[1-i] == target[0][0]
                    if full and target[5] == 'Sturdy' and source[5] != 'Mold Breaker':
                        damage = min(damage, left[1-i]-1)
                    left[1-i] -= damage
                    if left[1-i] <= 0:
                        break
                    if i and berries and left[0]*2 <= a[0][0]:
                        left[0] = min(a[0][0], left[0]+10)
                        berries.pop()
                    if not i and berry in ('Oran Berry', 'Sitrus Berry') and left[1]*2 <= b[0][0]:
                        left[1] = min(b[0][0], left[1] + (10 if berry == 'Oran Berry' else b[0][0]//4))
                        berry = False
                    if not i and (berry == 'Air Balloon' or mid == 282):
                        berry = False
                    if i and mid == 282 and berries:
                        berries.clear()
                if (berry if i else source[4]) == 'Life Orb' and source[5] != 'Magic Guard':
                    left[i] -= max(1, source[0][0]//10)
                if min(left) <= 0:
                    return left, berry
                if mid == 252 and target[5] != 'Inner Focus':
                    break
        return [0, left[1]], berry

    return build, best, duel


def current(mon, item, state):
    types = tuple(t for t in mon[1] if t != 'Fire') if 'burned_up' in state else mon[1]
    return mon if item == mon[4] and types == mon[1] else (mon[0], types, *mon[2:4], item, *mon[5:])


def choose(best, party, hp, keys, active, target, state, equipped):
    """Select a surviving recruit, resetting its entry moves only on a switch."""
    def score(k):
        player_state = active[1] if active[0] == k else set()
        player = current(party[k], 'Oran Berry' if equipped.get(k) else False, player_state)
        offense = best(player, target, not player_state, 'burned_up' in player_state)[0]
        defense = best(target, player, not state, 'burned_up' in state)[0]
        return hp[k] * offense / max(1, defense)
    key = max(keys, key=score)
    if active[0] != key:
        active[:] = [key, set()]
    return key


def opening(audit, trainers, personal, learnsets, moves, areas, spreads, trials=1000, *, matched=False):
    """Paired attack-only trials. No claims about actual AI or win rates.

    Compare currently available attacks by expected damage. Choose the best ratio of
    outgoing damage to incoming damage, weighted by current HP. No mid-duel switches. Train between stops,
    heal survivors at the Center, and never bring a fainted recruit back.
    """
    lut = audit.lut
    build, best, duel = damage_model(audit, trainers, personal, learnsets, moves, spreads)
    for starter in ('Snivy', 'Tepig', 'Oshawott'):
        for mode in (1, 2):
            losses, reached, totals = Counter(), Counter(), []
            for run in range(trials):
                rng = Random(run + 72491)
                season = SEASONS[run % 4]
                alive = {0: lut.rom_species(starter)}
                for eid in areas:
                    pool = [c for c in audit.catches[eid] if c.method == 'grass' and c.season in ('all', season)]
                    alive[eid] = rng.choices(pool, weights=[c.pct for c in pool])[0].idx
                rewards = 0
                ending = tuple(SCHOOL_ENDINGS.values())[run % 3] if matched else SCHOOL_ENDINGS[starter]
                for level, group in [(9, [181]), (10, [821, 820, ending]), (13, [171]), (13, [172]),
                                     (13, [764 if mode == 2 else 156])]:
                    # Normal & Challenge share the Lv 13 Edge EXP cap: extra Challenge EXP still helps
                    # reach pre-cap stops slightly earlier, but the player caps at Lv 13 for the Gym.
                    level = min(13, level + mode - 1)
                    party = {k: build(idx, level) for k, idx in alive.items()}
                    hp = {k: p[0][0] for k, p in party.items()}
                    for tid in group:
                        if not alive:
                            break
                        reached[tid] += 1
                        # Reserve earned berries for the Gym leader. Each holder gets one.
                        equipped = {k: [1] for k in list(alive)[:rewards]} if tid in (156, 764) else {}
                        active = [None, set()]
                        for slot, mon in enumerate(trainers[tid]['pokemon']):
                            idx = personal_index_for(personal, lut.rom_species(mon['species']), mon.get('form', 0))
                            foe = build(idx, mon['level'] + mode - 1, tid, slot, mode)
                            remaining, berry = foe[0][0], foe[4]
                            state = set()
                            while alive and remaining > 0:
                                key = choose(best, party, hp, alive, active, current(foe, berry, state), state, equipped)
                                (hp[key], remaining), berry = duel(party[key], foe, hp[key], remaining, berry, rng,
                                                                   equipped.get(key), (active[1], state))
                                if hp[key] > 0:
                                    break
                                del alive[key]
                                losses[tid] += 1
                        if alive and trainers[tid].get('victory_item') == 'Oran Berry':
                            rewards += 1
                totals.append(len(areas)+1-len(alive))
            yield dict(starter=starter, mode=('Normal' if mode == 1 else 'Challenge'), trials=trials,
                       deathless=totals.count(0), wiped=totals.count(len(areas)+1), losses=dict(losses),
                       reached=dict(reached), worst_quartile_mean=sum(sorted(totals)[-trials//4:])/(trials//4))

GYM_WINDOWS = ('Cheren', 'Roxie', 'Burgh', 'Elesa', 'Clay', 'Skyla', 'Drayden', 'Marlon',
               'Chuck', 'Jasmine', 'Morty', 'Falkner', 'Bugsy', 'Whitney', 'Pryce', 'Clair')


def route_density(trainers):
    """Windows are geographical, independent of a trainer's stat scaling band."""
    windows, tactics, bosses, areas = Counter(), set(), Counter(), Counter()
    lessons = {}
    for tid, t in trainers.items():
        if lesson := t.get('lesson'):
            slot = lesson['slot']
            if t.get('challenge') or not 0 <= slot < len(t['pokemon']):
                raise ValueError(f'Law 18b: invalid specialist tr_{tid}')
            mon = t['pokemon'][slot]
            if lesson['mechanic'] not in [mon.get('ability'), *mon['moves']] or not lesson['lesson'].strip():
                raise ValueError(f'Law 18b: missing specialist mechanic tr_{tid}')
            lessons[tid] = lesson
        if not (plan := t.get('challenge')) or int(plan.get('party_id', 0)) > 930:
            continue
        window = plan['window']
        tactic = window, plan['tactic']
        if window not in (*GYM_WINDOWS, 'Unova League', 'Unova return', 'Unova east', 'Unova deep',
                          'Johto coast', 'Indigo Plateau'):
            raise ValueError(f'Law 18c: unknown window tr_{tid}')
        if tactic in tactics or not tactic[1] or plan['tier'] not in ('miniboss', 'tough'):
            raise ValueError(f'Law 18b: repeated or invalid tactic tr_{tid} in {window}')
        tactics.add(tactic)
        windows[window] += 1
        areas[t['victory_location']] += 1
        if plan['tier'] == 'miniboss':
            bosses[window] += 1
    if set(GYM_WINDOWS) - windows.keys() or max(bosses.values(), default=0) > 2:
        raise ValueError('Law 18c: missing Gym window or more than two minibosses per window')
    if not (50 <= sum(windows.values()) <= len(CHALLENGE_PARTIES) and 18 <= sum(bosses.values()) <= 24 and 50 <= len(lessons) <= 90):
        raise ValueError('Law 18c: route tier counts outside pacing budget')
    if max(areas.values()) > 2:
        raise ValueError('Law 18c: more than two tough fights in one area')
    return dict(windows=windows, minibosses=bosses, specialists=lessons, areas=areas)


def check_route_tiers(audit, trainers, personal, learnsets, moves, windows, spreads, stage):
    summary = audit.report['route_balance'] = route_density(trainers)
    build, best, duel = damage_model(audit, trainers, personal, learnsets, moves, spreads)
    # Use only ordinary level evolutions. Never assume access to a stone,
    # trade, friendship threshold, alternate form or other conditional branch.
    evolutions = {}
    for child, edges in audit.paths.items():
        for parent, method, threshold in edges:
            if method == 4:
                evolutions.setdefault(parent, []).append((threshold, child))

    def train(idx, level):
        seen = set()
        while idx not in seen:
            seen.add(idx)
            options = [child for threshold, child in evolutions.get(idx, ()) if threshold <= level]
            if len(options) != 1:
                break
            idx = options[0]
        return build(idx, level)

    results = summary['trials'] = {}
    summary['recovery'] = []
    # Identical draws and training in both arms. Multi battles are screened
    # as individual matchups only, without targeting or spread damage.
    for tid in PLAYS:
        t = trainers[tid]
        level = max(m['level'] for m in t['pokemon'])
        enemies = [[build(personal_index_for(personal, audit.lut.rom_species(m['species']), m.get('form', 0)),
                          m['level'], tid, slot, 2, alt) for slot, m in enumerate(t['pokemon'])] for alt in (False, True)]
        prior = min(8, max(0, t['split'] - 1))
        pools, answers = {}, {}
        for season in SEASONS:
            named = {}
            for eid, pool in sorted(audit.catches.items()):
                names = audit.zones.get(eid, set())
                if len(names) != 1 or stage(eid) or t['victory_location'] in names:
                    continue
                if t['split'] <= 2 and not any(eid in w['grass'] for w in windows[:t['split'] + 1]):
                    continue
                available = [c for c in pool if c.method == 'grass' and c.season in ('all', season)
                             and c.high <= level and (t['split'] <= 2 or c.split <= prior)]
                if sum(c.pct for c in available) == 100:
                    named.setdefault(next(iter(names)), available)
            if len(named) < 2:
                raise ValueError(f'Law 20b: insufficient earlier grass for tr_{tid} in {season}')
            pools[season] = named
            if t['challenge']['tier'] == 'miniboss':
                answers[season] = []
                for area, pool in named.items():
                    for c in pool:
                        player = build(c.idx, level)
                        foe = enemies[1][0]
                        if (best(player, foe)[0] > 0 and
                                player[0][0] * best(player, foe)[0] >= foe[0][0] * best(foe, player)[0]):
                            answers[season].append([area, audit.name(c.rom_species, c.form)])
                            break
                if len(answers[season]) < 2:
                    raise ValueError(f'Law 20b: missing second lead answer for tr_{tid} in {season}: {answers[season]}')

        other = next((i for i in PLAYS if i != tid and trainers[i]['victory_location'] == t['victory_location']), None)
        if other:
            second = [build(personal_index_for(personal, audit.lut.rom_species(m['species']), m.get('form', 0)),
                            m['level'], other, slot, 2) for slot, m in enumerate(trainers[other]['pokemon'])]
            boosted_second = second
            second = [(*foe[:7], False) for foe in second]
            recovery = dict(first=tid, second=other, no_heal=0, heal_survivors=0)
            stress_pair = enemies[1][0][7] or boosted_second[0][7]
            if stress_pair:
                recovery.update(boosted_no_heal=0, boosted_heal_survivors=0)
            summary['recovery'].append(recovery)

        def run(team, opponents, seed, hp):
            rng = Random(seed)
            active = [None, set()]
            for pos, foe in enumerate(opponents):
                # Only the first lead can rely on a still-active partner in sequential trials.
                if pos:
                    foe = (*foe[:6], False, False)
                remaining, berry = foe[0][0], foe[4]
                state = set()
                while remaining > 0 and any(hp):
                    keys = (k for k in range(len(team)) if hp[k])
                    key = choose(best, team, hp, keys, active, current(foe, berry, state), state, {})
                    (hp[key], remaining), berry = duel(team[key], foe, hp[key], remaining, berry, rng, None,
                                                       (active[1], state))
                    hp[key] = max(0, hp[key])
            return hp.count(0)

        # A full turn of Helping Hand consumes the partner's action. Keep the
        # all-boosted bound separate from independent attack-only comparisons.
        supported = enemies[1][0][7]
        support_wipes = 0
        unassisted = [[(*foe[:7], False) for foe in side] for side in enemies]
        trials = 96
        losses = [0, 0]
        wipes = [0, 0]
        for n in range(trials):
            seed = tid * 1000 + n
            rng = Random(seed)
            pools_here = pools[SEASONS[n % 4]]
            draws = rng.sample(list(pools_here.values()), min(5, len(pools_here)))
            starter = audit.lut.rom_species(('Snivy', 'Tepig', 'Oshawott')[n % 3])
            team = [train(starter, level)] + [train(rng.choices(pool, weights=[c.pct for c in pool])[0].idx, level) for pool in draws]
            if supported or (other and stress_pair):
                boosted_hp = [m[0][0] for m in team]
                support_wipes += int(run(team, enemies[1], seed, boosted_hp) == len(team))
                if other and stress_pair:
                    healed = [m[0][0] if hp else 0 for m, hp in zip(team, boosted_hp, strict=True)]
                    recovery['boosted_no_heal'] += int(run(team, boosted_second, seed+100, boosted_hp) == len(team))
                    recovery['boosted_heal_survivors'] += int(run(team, boosted_second, seed+100, healed) == len(team))
            for side, opponents in enumerate(unassisted):
                hp = [m[0][0] for m in team]
                lost = run(team, opponents, seed, hp)
                if other and side == 1:
                    healed = [m[0][0] if remaining else 0 for m, remaining in zip(team, hp, strict=True)]
                    recovery['no_heal'] += int(run(team, second, seed+100, hp) == len(team))
                    recovery['heal_survivors'] += int(run(team, second, seed+100, healed) == len(team))
                losses[side] += lost
                wipes[side] += int(lost == len(team))
        results[tid] = dict(samples=trials, losses=losses, wipes=wipes, lead_answers=answers,
                            window=t['challenge']['window'], area=t['victory_location'])
        if supported:
            results[tid]['helping_hand_wipes'] = support_wipes
            if support_wipes > trials * 2 // 3:
                audit.warn('22', tid, 'Repeated Helping Hand wiped over two thirds of samples')
        if losses[1] < (trials + 19) // 20:
            audit.warn('22', tid, 'Marked team averaged fewer than one knockout in twenty samples')
        if wipes[0] - wipes[1] > trials // 8 or losses[0] - losses[1] > trials // 2:
            audit.warn('22', tid, 'Alternate team lost over 12.5 points of wipe pressure or half a knockout per trial')
        if other and max(recovery['heal_survivors'], recovery.get('boosted_heal_survivors', 0)) > trials * 2 // 3:
            audit.warn('18c', tid, 'Paired fights wiped over two thirds of teams even after healing survivors')
        if wipes[1] > trials * 2 // 3:
            audit.warn('22', tid, 'Route set wiped over two thirds of the sampled teams')
        if wipes[1] - wipes[0] > trials // 8:
            audit.warn('22', tid, 'Alternate route set increased modeled wipes by more than 12.5 points')
