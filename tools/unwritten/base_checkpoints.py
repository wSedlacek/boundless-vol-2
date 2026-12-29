"""Early route plans and exact first-encounter stress tests for Laws 14–16."""
from collections import Counter
import struct

from tools.unwritten.base_lib import BATTLE_FORMAT_TO_ID, UNOVA_BADGE_CAPS
from tools.unwritten.base_preparation import SEASONS


# Slots are zero-based. A pivot requires a live partner behind the lead.
LESSONS = {
    181: [(0, 'Cottonee', 'Leech Seed'), (1, 'Spritzee', 'Echoed Voice')],
    738: [(0, 'Noibat', 'U-turn'), (1, 'Abra', 'Reflect')],
    226: [(0, 'Cleffa', 'Charm'), (1, 'Petilil', 'Giga Drain')],
    171: [(2, 'Litleo', 'Work Up')],
    172: [(0, 'Buneary', 'Fake Out')],
    821: [(1, 'Inkay', 'Reflect')],
    820: [(0, 'Spinda', 'Copycat')],
    **{tid: [(0, 'Swirlix', 'Protect')] for tid in (817, 818, 819)},
    269: [(0, 'Finneon', 'Blizzard'), (2, 'Altaria', 'Air Slash')],
    270: [(2, 'Cinccino', 'Tail Slap'), (2, 'Cinccino', 'Bullet Seed')],
}


def check_lesson(tid, party):
    for slot, species, move in LESSONS.get(tid, ()):
        if slot >= len(party) or party[slot]['species'] != species or move not in party[slot]['moves']:
            raise ValueError(f'Law 18a: tr_{tid} needs {species} with {move} in slot {slot + 1}')
    if tid == 226 and min(m['level'] for m in party) < UNOVA_BADGE_CAPS[2]:
        raise ValueError('Law 18a: Route 4 twins must meet the previous Gym cap')


def check_routes(audit, plans, trainers, headers):
    seen = set()
    counts = Counter()
    for plan in plans:
        ids, kind, split = plan['ids'], plan['kind'], plan['split']
        area, fmt = plan['area'], plan['format']
        if (not ids or not plan['tip'].strip() or kind not in ('miniboss', 'school', 'gym', 'format')
                or not 0 <= split < len(UNOVA_BADGE_CAPS) or not plan['moves']
                or (kind == 'school' and len(plan['moves']) != 3)
                or (kind == 'gym' and (ids != [171, 172] or len(plan['moves']) != len(ids)))):
            raise ValueError(f'Law 18a: incomplete checkpoint at {area}')
        if plan['access'] != ('required' if kind == 'gym' else 'optional'):
            raise ValueError(f'Law 18a: unexpected access at {area}')
        if kind == 'miniboss':
            counts[split] += 1
        if kind in ('miniboss', 'format'):
            if counts[split] > 2 or not set(ids) <= audit.routes.get(area, set()) or len(ids) != 1:
                raise ValueError(f'Law 18a: check map and miniboss density at {area}')
        if kind == 'school' and (ids[:2] != [821, 820] or ids[2:] != audit.policy['income']['alternative_groups'][0]):
            raise ValueError('Law 18a: preserve Trevor, Tierno and all three Shauna branches')
        for index, tid in enumerate(ids):
            tr, hdr = trainers[tid], headers.files[tid]
            party = tr['pokemon']
            if (tid in seen or tr['split'] != split or tr['battle_format'] != fmt
                    or hdr[2] != BATTLE_FORMAT_TO_ID[fmt.lower()] or hdr[3] != len(party)
                    or len(party) > 3 or max(m['level'] for m in party) > UNOVA_BADGE_CAPS[split]):
                raise ValueError(f'Law 18a: invalid checkpoint tr_{tid}')
            seen.add(tid)
            check_lesson(tid, party)
            if kind == 'miniboss' and tr['role'] != 'specialist_route':
                raise ValueError(f'Law 18a: tr_{tid} must retain route move limits')
            if tid == 226 and fmt != 'Double':
                raise ValueError('Law 18a: preserve the Route 4 Double Battle')
            if fmt == 'Double':
                if len(party) < 2 or not hdr[12] & 128:
                    raise ValueError(f'Law 18a: missing doubles partner or AI tr_{tid}')
                if tid == 226 and (party[0]['ability'] != 'Friend Guard' or party[1]['ability'] != 'Triage'
                                   or 'Giga Drain' not in party[1]['moves']):
                    raise ValueError(f'Law 18a: broken support pair tr_{tid}')
            elif kind == 'format':
                if (fmt not in ('Triple', 'Rotation') or len(party) < 3
                        or (fmt == 'Triple' and not hdr[12] & 128)):
                    raise ValueError(f'Law 18a: invalid format lesson tr_{tid}')
            elif fmt != 'Single':
                raise ValueError(f'Law 18a: unreviewed format for tr_{tid}')
            if kind == 'miniboss' or (kind == 'school' and index >= 2):
                if (tr.get('victory_item') != plan.get('reward') or tr.get('victory_location') != area
                        or struct.unpack_from('<H', hdr, 18)[0] != audit.lut.item_id(plan['reward'])):
                    raise ValueError(f'Law 18a: missing prize tr_{tid}')
            expected = plan['moves'] if kind in ('miniboss', 'format') else [plan['moves'][min(index, 2)]]
            if not set(expected) <= {move for mon in party for move in mon['moves']}:
                raise ValueError(f'Law 18a: missing lesson tr_{tid}')
        audit.rows['18a'].append(plan)
    if not {181, 738, 226, 269, 270, 171, 172, 820, 821, 817, 818, 819} <= seen:
        raise ValueError('Law 18a: missing opening checkpoint')


def coverage(rolls):
    """Exact probability of covering every gym bit with one persistent roll per area."""
    states = Counter({0: 1.0})
    for pool in rolls:
        following = Counter()
        for prior, probability in states.items():
            for mask, weight in pool.items():
                following[prior | mask] += probability * weight
        states = following
    return states


def area_roll(audit, pool, split, season, gyms):
    """Map each species/form and regular ability roll to the gyms it can answer."""
    result = Counter()
    for slot in pool:
        name = audit.name(slot.rom_species, slot.form)
        for ability in (0, 1):
            mask = 0
            for i in range(split, len(gyms)):
                if any(a['tier'] <= 2 and not a['unverified'] and season in a['available_seasons']
                       and name in (a['recruit'], a.get('direct_recruit'))
                       and slot.high <= a['ready_level']
                       and (not a['ability_required'] or ability in a['ability_slots'])
                       for a in gyms[i]):
                    mask |= 1 << i
            result[mask] += slot.pct / 200
    return result


def campaign(audit, windows):
    answers = {w['trainer']: w for w in audit.rows['13d']}
    if [w['gym'] for w in windows] != [156, 157, 154]:
        raise ValueError('Law 20a: keep the opening three gyms in story order')
    gyms = [answers[w['gym']]['answers'] for w in windows]
    for season in SEASONS:
        rolls = {}
        for split, window in enumerate(windows):
            gym = window['gym']
            for eid in window['grass']:
                names = audit.zones.get(eid, set())
                if len(names) != 1 or next(iter(names)) in rolls:
                    raise ValueError(f'Law 20a: duplicate or ambiguous area enc_{eid}')
                pool = [c for c in audit.catches[eid] if c.method == 'grass' and
                        c.season in ('all', season) and c.split <= split and c.high <= UNOVA_BADGE_CAPS[split]]
                if sum(c.pct for c in pool) != 100:
                    raise ValueError(f'Law 20a: inaccessible grass enc_{eid} in {season}')
                rolls[next(iter(names))] = area_roll(audit, pool, split, season, gyms)
            if len(rolls) < window['min_areas']:
                raise ValueError(f'Law 20a: insufficient areas before tr_{gym}')
            audit.rows['20a'].append(dict(gym=gym, season=season, starter=1, areas=list(rolls),
                                         party_after_loss=min(6, len(rolls))))
            bit = 1 << split
            states = coverage(rolls.values())
            # Future matchup bits are already present on returning recruits.
            required = 2 * bit - 1
            together = sum(p for mask, p in states.items() if mask & required == required)
            current = sum(p for mask, p in states.items() if mask & bit)
            losses = {}
            for lost in rolls:
                remaining = coverage(pool for name, pool in rolls.items() if name != lost)
                losses[lost] = sum(p for mask, p in remaining.items() if mask & bit)
            worst = min(losses.values())
            for metric, value in [('coverage', current), ('after_loss', worst), ('campaign', together)]:
                floor = window[f'min_{metric}_pct']
                if not 0 < floor <= 100 or round(value * 100, 8) < floor:
                    raise ValueError(f'Law 21: tr_{gym} {season} {metric} {value:.2%}, floor {floor}%')
            audit.rows['21'].append(dict(gym=gym, season=season, coverage=round(current, 6),
                                         all_gyms=round(together, 6),
                                         after_loss={k: round(v, 6) for k, v in losses.items()}))


def route_access(plans, trainers, zones, entities, labels):
    """Bind each planning window to an independent ROM map and its actual NPC script(s)."""
    marked = {tid for tid, t in trainers.items() if t.get('challenge') and int(t['challenge'].get('party_id', 0)) <= 930}
    if {str(tid) for tid in marked} != set(plans):
        raise ValueError('Law 18c: every marked trainer needs an access review')
    reviewed = {}
    for tid in sorted(marked):
        plan, trainer = plans[str(tid)], trainers[tid]
        zone = plan['zone']
        if not 0 <= zone < len(zones) // 48:
            raise ValueError(f'Law 18c: invalid zone for tr_{tid}')
        entity = struct.unpack_from('<H', zones, zone * 48 + 22)[0]
        area = labels[struct.unpack_from('<H', zones, zone * 48 + 26)[0] & 1023]
        if (area != plan['area'] or area != trainer['victory_location']
                or trainer['challenge']['window'] != plan['window']
                or plan['access'] not in ('required', 'optional') or not plan['prepare'].strip()
                or not 1 <= plan['chapter'] <= 13 or entity >= len(entities)):
            raise ValueError(f'Law 18c: inconsistent access review for tr_{tid}')
        raw = entities[entity]
        actors = []
        for i in range(raw[5]):
            npc = struct.unpack_from('<12HI4H', raw, 8 + raw[4] * 20 + i * 36)
            if npc[5] in (3000 + tid, 5000 + tid) and not npc[12]:
                actors.append(dict(script=npc[5], flag=npc[4], x=npc[13], y=npc[14]))
        scripts = {3000 + tid}
        if trainer['battle_format'] == 'Double':
            scripts.add(5000 + tid)
        if {a['script'] for a in actors} != scripts:
            raise ValueError(f'Law 18c: missing overworld actor for tr_{tid} in zone {zone}')
        reviewed[tid] = dict(**plan, actors=actors, path_verified=False)
    return reviewed
