"""Encounter-level Unwritten base contracts shared by the simulator and guide."""
import struct
from collections import Counter
from itertools import combinations

from research.scripts.ingest_nds_roms import ENC_SLOTS
from tools.unwritten.base_lib import (UNOVA_BADGE_CAPS, W2_ONLY_ENC_IDS,
                             canonical_species_name, personal_index_for)

SEASONS = ('spring', 'summer', 'autumn', 'winter')
STATUS_STARTS = {'Ditto', 'Smeargle', 'Magikarp'}

TAG_PARTNERS = {342: 356, 732: 733, 376: 377}
RIVAL_BRANCHES = {378: [379, 380], 684: [685, 686]}
ACT_II = {1086, 1108, 1141, 1153, 1213}
TRICK_ROOM_SPEED_CEILING = 65
ALLY_ONLY = {'Helping Hand', 'Follow Me', 'Rage Powder', 'Ally Switch', 'After You'}


FOLLOWUPS = {348: [498, 499], 1235: [1236]}
# Some battles occur before the rest of their split opens. Keep the southern
# stretch of Route 4, but exclude the desert and all Nimbasa purchases.
FIRST_CONTACT = {867: (1, ()), 358: (2, (104,))}
POST_BADGE = {376: 5, 497: 8, 348: 8}


def access(ms):
    return FIRST_CONTACT.get(ms['trainer_ids']['Normal'], (ms['split'], ()))


def battles(ms):
    normal = ms['trainer_ids'].get('Normal')
    if ms.get('opponent_partner') != TAG_PARTNERS.get(normal):
        raise ValueError(f"{ms['name']} missing or incorrect opposing partner")
    if ms.get('starter_variants', []) != RIVAL_BRANCHES.get(normal, []):
        raise ValueError(f"{ms['name']} missing or incorrect starter branches")
    if ms.get('followup_trainers', []) != FOLLOWUPS.get(normal, []):
        raise ValueError(f"{ms['name']} missing or incorrect consecutive battles")
    for mode, tid in ms['trainer_ids'].items():
        if tid is not None:
            yield mode, [tid] + ([TAG_PARTNERS[tid]] if tid in TAG_PARTNERS else [])
    for phase, tid in enumerate(ms.get('followup_trainers', []), 2):
        yield f'Phase-{phase}', [tid]
    for tid in ms.get('starter_variants', []):
        yield f'Normal-{tid}', [tid]


def ceilings(ms):
    """Return possible incoming limits, independent of the suggested training level."""
    tid = ms['trainer_ids'].get('Normal')
    split = POST_BADGE.get(tid, ms['split'])
    if split < 8:
        normal = [UNOVA_BADGE_CAPS[split]]
    elif split == 8:
        normal = [57 if tid in (344, 345, 497, 348) else 62]
    elif tid in ACT_II or tid == 1244:
        normal = list(range(72, 81, 2))
    elif tid in (1059, 1061, 1070, 1083, 1235):
        # Silver at Burned Tower precedes Morty. Radio Tower opens at seven badges.
        normal = [{1059: 66, 1061: 68, 1070: 70, 1083: 70, 1235: 80}[tid]]
    elif tid in (1237, 1238, 1239, 1242, 1243):
        normal = [90]
    elif tid in (834, 1254, 1255):
        normal = [95]
    elif tid in (1260, 1262):
        normal = [87]
    else:
        # Optional post-League opponents may be revisited later.
        normal = [66, 68, 70, 72, 74, 76, 78, 80, 87, 90, 95]
    # Normal & Challenge share the exact same player Edge EXP level cap (nds/payload/difficulty_rules.c).
    return {'Easy': None, 'Normal': normal, 'Challenge': list(normal)}


def overworld_routes(zone_data, entities, labels):
    """Group ordinary NPC trainer references by displayed map name, across floors."""
    routes = {}
    npc = struct.Struct('<12HI8s')
    for offset in range(0, len(zone_data) - 47, 48):
        entity = struct.unpack_from('<H', zone_data, offset + 22)[0]
        if entity >= len(entities) or len(entities[entity]) < 8:
            continue
        data = entities[entity]
        name = labels[struct.unpack_from('<H', zone_data, offset + 26)[0] & 1023]
        start = 8 + data[4] * 20
        for index in range(data[5]):
            pos = start + index * npc.size
            if pos + npc.size > len(data):
                break
            fields = npc.unpack_from(data, pos)
            script = fields[5]
            if not fields[12] and 3000 <= script < 7000:
                routes.setdefault(name, set()).add((script - 3000) % 2000)
    return routes


def area_counts(answers, zones):
    # Collection's first-encounter rule follows the displayed location.
    # Floors with the same map name consume one opportunity.
    result = Counter()
    for answer in answers:
        names = zones.get(answer['source'], set())
        if len(names) != 1:
            raise ValueError(f"Ambiguous first-encounter location for {answer['source']}: {names}")
        result[next(iter(names))] += 1
    return result


def location_names(zone_data, labels):
    zones = {}
    for offset in range(0, len(zone_data) - 47, 48):
        encounter = zone_data[offset + 20]
        if encounter != 255:
            index = struct.unpack_from('<H', zone_data, offset + 26)[0] & 1023
            zones.setdefault(encounter, set()).add(labels[index])
    return zones


def capture_moves(raw, level):
    """Four recent distinct level moves, before any free SELECT changes."""
    recent = []
    for off in range(0, len(raw) - 3, 4):
        mid, learned = struct.unpack_from('<HH', raw, off)
        if mid == 0xffff:
            break
        if mid and learned <= level:
            if mid in recent:
                recent.remove(mid)
            recent.append(mid)
    return recent[-4:]


def recruit_key(answer):
    return (answer['species'], answer['source'], answer['recruit'], answer.get('ability'), tuple(sorted(answer['consumables'])))


def feasible_party(answers, supply, budget, season, size, *, owned=(), used=None, trained=()):
    """Cheapest simultaneous witness. Shared pickups and machines count once."""
    best = None
    best_training = 0
    for group in combinations(answers, size):
        if len({a['family'] for a in group}) != size:
            continue
        if any(a['unverified'] or season not in a['available_seasons'] or
               a['capture_scenario'] is None for a in group):
            continue
        machines = {k: v for a in group for k, v in a['machine_costs'].items() if k not in owned}
        cost = sum(machines.values())
        consumed = Counter(used or {})
        recruits = []
        for a in group:
            key = recruit_key(a)
            if key in trained:
                continue
            recruits.append(key)
            cost += a['capture_scenario']
            for item, price in a['consumables'].items():
                consumed[item] += 1
                if consumed[item] > supply[item]:
                    if price is None:
                        break
                    cost += price
            else:
                continue
            break
        else:
            # The opening pickup is a shared stack, credited once.
            cost -= min(sum(a['capture_scenario'] for a in group), group[0]['free_balls'])
            # Equal cash costs should favor the party needing less training.
            # Campaign callers supply the actual level of each returning recruit.
            training = sum(max(0, a['ready_level'] - trained.get(recruit_key(a), a['levels'][0]))
                           for a in group) if isinstance(trained, dict) else 0
            if cost <= budget and (best is None or (cost, training) < (best['cost'], best_training)):
                best_training = training
                best = dict(team=[a['species'] for a in group], cost=cost, purchases=sorted(machines),
                            consumed=dict(consumed), recruits=recruits, roster=[recruit_key(a) for a in group])
    return best


# The two branches may interleave, but each branch keeps its own prerequisites.
WEST = (1086, 1108, 1141)
EAST = (1153, 1213)
INDIGO = (1237, 1238, 1239, 1242, 1243)
JOHTO_CORE = {1059, 1061, 1070, *ACT_II, *INDIGO, 834}
OPTIONAL = {822, 867, 823, 833, 868, 869, 856, 858, 857, 859,
            582, 844, 849, 854, 5, 456, 1254, 1255}


def branch_orders():
    for positions in combinations(range(5), len(WEST)):
        west, east = iter(WEST), iter(EAST)
        yield tuple(next(west if i in positions else east) for i in range(5))


def campaign_order(windows, branch=WEST + EAST, include_optional=True):
    """Place optional fights at explicit checkpoints. No extra income for them."""
    if branch not in branch_orders():
        raise ValueError('Invalid Act II prerequisites')
    if not any(w.get('trainer') in JOHTO_CORE for w in windows):
        return sorted(windows, key=lambda w: (w['split'], w.get('access_split', w['split'])))
    order = (156, 822, 157, 867, 342, 154, 358, 732, 823, 833, 153, 346, 158,
             376, 868, 869, 155, 378, 856, 159, 583, 584, 857, 858, 160, 497,
             348, 344, 345, 859, 684, 38, 40, 39, 41, 341,
             582, 844, 849, 854, 5, 456, 1059, 1061, 1083, 1070,
             *branch, 1235, 1262, 1260, *INDIGO, 834, 1254, 1255)
    by_id = {w['trainer']: w for w in windows}
    if len(by_id) != len(windows) or set(by_id) != set(order):
        raise ValueError('Update campaign order for changed milestones')
    result = []
    for tid in order:
        if not include_optional and tid in OPTIONAL:
            continue
        w = by_id[tid]
        if tid in ACT_II:
            # Validate builds at the earliest cap, then budget training to the
            # actual badge count on each route, even when that exceeds the example.
            level = 72 + 2 * branch.index(tid)
            w = dict(w, answers=[dict(a, ready_level=level) for a in w['answers']])
        result.append(w)
    return result


def campaign_wallet(windows, size, season, *, branch=WEST + EAST, include_optional=True):
    """Replay a fixed season. Within a split no new payouts are credited."""
    owned, used, trained = set(), Counter(), {}
    spent = 0
    ledger = []
    for w in campaign_order(windows, branch, include_optional):
        party = feasible_party([a for a in w['answers'] if a['tier'] <= 2], Counter(w['supply']),
                               w['modeled_budget'] - spent, season, size,
                               owned=owned, used=used, trained=trained)
        if not party:
            raise ValueError(f"{w['boss']} has no affordable {season} party after spending ₽{spent}")
        spent += party['cost']
        for a in w['answers']:
            key = recruit_key(a)
            if key in party['roster']:
                trained[key] = max(trained.get(key, 0), a['ready_level'])
        owned.update(party['purchases'])
        used = Counter(party['consumed'])
        ledger.append(dict(boss=w['boss'], spent=spent, remaining=w['modeled_budget'] - spent,
                           team=party['team'], purchases=party['purchases'], roster=party['roster']))
    return ledger


def training_ledger(windows, wallet, candy_price, reserve=0, *, branch=WEST + EAST, include_optional=True):
    """Replay actual selected recruits, reserving future shopping and optional losses.

    The low roll is charged once. Levels already earned follow that individual.
    Unfunded levels require play, without assuming any particular EXP yield.
    """
    ordered = campaign_order(windows, branch, include_optional)
    headroom = []
    available = wallet[-1]['remaining'] - reserve
    for entry in reversed(wallet):
        available = min(available, entry['remaining'])
        headroom.append(available)
    if available < 0 or candy_price <= 0:
        raise ValueError('Invalid training budget')
    trained = {}
    spent = earned = total = 0
    ledger = []
    for w, entry, ceiling in zip(ordered, wallet, reversed(headroom), strict=True):
        if entry['boss'] != w['boss']:
            raise ValueError('Training ledger out of order')
        choices = {recruit_key(a): a for a in w['answers']}
        gaps = {}
        for key in entry['roster']:
            a = choices[key]
            start = trained.get(key, a['levels'][0])
            target = max(start, a['ready_level'])
            gaps[a['species']] = target - start
            trained[key] = target
        levels = sum(gaps.values())
        bought = min(levels, (ceiling - spent) // candy_price) if w['candy_available'] else 0
        spent += bought * candy_price
        total += levels
        earned += levels - bought
        ledger.append(dict(boss=w['boss'], trainer=w['trainer'], gaps=gaps, bought=bought,
                           additional_levels=levels, optional=w['trainer'] in OPTIONAL,
                           earn_levels=levels - bought, cumulative_levels=total,
                           cumulative_earned_required=earned, cumulative_candy_cost=spent,
                           remaining_after_training=entry['remaining'] - spent,
                           cash_only_shortfall=max(0, total * candy_price - ceiling)))
    return ledger


def arrival_screen(locations, tables, personal, learnsets, moves, lut):
    """Screen actual slot levels for four recent status moves. Native move assignment may differ."""
    results = {}
    for loc in locations:
        eid = loc['enc_id']
        if eid in W2_ONLY_ENC_IDS:
            continue
        raw = tables.files[eid]
        for base in range(0, len(raw), 232):
            season = SEASONS[base // 232] if len(raw) == 928 else 'all'
            for rate, (method, offset, count, _) in enumerate(ENC_SLOTS):
                if not raw[base + rate]:
                    continue
                for slot in range(count):
                    word, low, high = struct.unpack_from('<HBB', raw, base + offset + slot * 4)
                    rom_species, form = word & 2047, word >> 11
                    if not rom_species:
                        continue
                    idx = personal_index_for(personal, rom_species, form)
                    name = canonical_species_name(lut.species_names[rom_species]) + (f':{form}' if form else '')
                    for level in range(low, high + 1):
                        recent = capture_moves(learnsets.files[idx], level)
                        if any(moves.files[m][2] for m in recent):
                            continue
                        source = f'enc_{eid}/{season}/{method}'
                        results[source, name, level] = dict(source=source, species=name, level=level,
                                                           moves=[lut.move_names[m] for m in recent])
    return list(results.values())


def recovery_budget(windows, wallets, candy_price):
    """Fund an extra new recruit at each checkpoint after reserving all planned spending.

    These are independent captures, even when the species was previously trained.
    Charge the low level roll, no trainer XP, and no one-off items or machine credit.
    """
    checkpoints = (1141, 1238, 834)  # Goldenrod, Indigo Plateau, Mt. Silver
    reports = {}
    for season, ledger in wallets.items():
        remaining = ledger[-1]['remaining']
        options = {}
        for w in windows:
            if w['split'] != 9:
                continue
            prices = []
            for a in w['answers']:
                if (a['tier'] > 2 or a['unverified'] or season not in a['available_seasons']
                        or a['capture_scenario'] is None or a['candy_scenario'] is None
                        or None in a['consumables'].values()):
                    continue
                gap = max(0, w['verification_level'] - a['levels'][0])
                cost = (a['capture_scenario'] + gap * candy_price + sum(a['machine_costs'].values())
                        + sum(a['consumables'].values()))
                prices.append((cost, gap, a['species']))
            if not prices:
                raise ValueError(f"{w['boss']} missing renewable {season} replacement")
            cost, gap, recruit = min(prices)
            if cost > remaining:
                raise ValueError(f"{w['boss']} exceeds {season} recovery budget")
            options[w['trainer']] = dict(boss=w['boss'], recruit=recruit, levels=gap, cost=cost)
        losses = []
        for tid in checkpoints:
            remaining -= options[tid]['cost']
            losses.append(dict(**options[tid], remaining=remaining))
            if remaining < 0:
                raise ValueError(f'{season} cumulative replacement budget exceeded at {tid}')
        reports[season] = dict(single=options, consecutive=losses)
    return reports


def league_party(group, windows, wallets, candy_price):
    """Prepare all six before entry. A loss means a new attempt, never mid-run shopping."""
    first = group[0]
    team = first.get('league_team', [])
    if len(set(team)) != 6 or len(team) != 6 or not all(n in first.get('arrival_tip', '') for n in team):
        raise ValueError(f"{first['name']} needs one reusable six-member team")
    by_id = {w['trainer']: w for w in windows}
    entry = by_id[first['trainer_ids']['Normal']]
    sets, recruits = {}, {}
    for ms in group:
        window = by_id[ms['trainer_ids']['Normal']]
        if not set(team).intersection(s['species'] for s in ms['intended_solutions']):
            raise ValueError(f"{ms['name']} needs an assigned member of the reusable six-member team")
        for sol, answer in zip(ms['intended_solutions'], window['answers'], strict=True):
            name = sol['species']
            if name not in team:
                continue
            if name != answer['species'] or len(sol['moves']) > 4 or (
                    name in sets and any(sol.get(k) != sets[name].get(k) for k in
                                         ('moves', 'item', 'tm', 'ability', 'form', 'source_enc_id'))):
                raise ValueError(f'{name} needs a consistent League set')
            sets[name], recruits[name] = sol, answer
    if set(sets) != set(team):
        raise ValueError('Missing member of reusable six-member team')
    target = max(a['ready_level'] for a in recruits.values())
    if target > min(entry['ceilings']['Normal']):
        raise ValueError('League training exceeds entry cap')
    # Pay for all renewable items even when a pickup may still be available.
    # One reusable TM serves the whole team. Reserve the most expensive single
    # replacement, including its evolution and equipment, after a failed attempt.
    budgets = {}
    for season, ledger in wallets.items():
        index = next(i for i, row in enumerate(ledger) if row['boss'] == entry['boss'])
        before = ledger[:index]
        remaining = entry['modeled_budget'] - (before[-1]['spent'] if before else 0)
        owned = {tm for row in before for tm in row['purchases']}
        trained = {}
        sources = {w['boss']: w for w in windows}
        for row in before:
            for a in sources[row['boss']]['answers']:
                key = recruit_key(a)
                if key in row['roster']:
                    trained[key] = max(trained.get(key, 0), a['ready_level'])
        party = feasible_party(list(recruits.values()), Counter(), remaining, season, 6,
                               owned=owned, trained=trained)
        if not party:
            raise ValueError(f"{first['name']} cannot prepare six in {season}")
        gaps = {n: max(0, target - trained.get(recruit_key(a), a['levels'][0])) for n, a in recruits.items()}
        if any(None in a['consumables'].values() for a in recruits.values()):
            raise ValueError('League replacements need renewable equipment')
        replacements = {n: a['capture_scenario'] + sum(a['consumables'].values()) + max(0, target - a['levels'][0]) * candy_price
                        for n, a in recruits.items()}
        reserve = max(replacements.values())
        spare = remaining - party['cost'] - reserve
        if spare < 0 or not entry['candy_available']:
            raise ValueError(f"{first['name']} cannot fund a replacement in {season}")
        budgets[season] = dict(target=target, cost=party['cost'], purchases=party['purchases'],
                               remaining=spare, replacement_costs=replacements, levels=gaps,
                               earned_levels=max(0, sum(gaps.values()) - spare // candy_price))
    return list(sets.values()), budgets
