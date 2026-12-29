"""Build the small offline methodology dataset from versioned research and game specs."""
import argparse
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.scripts.analyze_difficulty import (HAZARD_MOVES, OFFENSIVE_ITEMS, PIVOT_MOVES,
                                         PRIORITY_MOVES, SPEED_CTRL, SURVIVAL_ITEMS)
from tools.unwritten.base_lib import (_challenge_tier_params, _easy_tier_params, _normal_tier_params,
                                   classify_trainer_tier)
from tools.unwritten.team_design import challenge_roster
from tools.unwritten.teams import campaign_trainers

OUT = ROOT / 'research/snapshots/methodology_snapshot.json'


def read(name):
    return json.loads((ROOT / 'data/unwritten/base' / (name + '.json')).read_text())


def read_unwritten(name):
    return json.loads((ROOT / 'data/unwritten' / (name + '.json')).read_text())


def published(text, heading, size):
    block = text.split(heading, 1)[1].split('\n\n', 1)[0]
    rows = []
    for line in block.splitlines():
        if not line.startswith('| **'):
            continue
        name, *values = line.strip('|').replace('*', '').replace('`', '').split('|')
        name = name.strip().replace('BB2 Redux', 'Blaze Black 2 Redux').replace(' (Norm)', ' · Normal').replace(' (Hard)', ' · Hardcore')
        if name.startswith('Radical Red ·'):
            name = name.replace('Radical Red', 'Radical Red 4.1')
        rows.append(dict(name=name, values=[float(v.strip().rstrip('%')) for v in values[:size]]))
    if not rows or any(len(r['values']) != size for r in rows):
        raise ValueError(f'Check source table {heading}')
    return rows


def metrics(teams, bosses):
    mons = [m for party in teams for m in party]
    def pct(check):
        return round(100 * sum(bool(check(m)) for m in mons) / len(mons), 1)
    def moves(pool):
        return pct(lambda m: pool.intersection(m['moves']))
    # Apply the published study's exact spelling and move lists on both sides.
    avg = round(len(mons) / len(teams), 1 if bosses else 2)
    items = pct(lambda m: m.get('item'))
    if bosses:
        return [avg, items, pct(lambda m: m.get('item') in OFFENSIVE_ITEMS),
                pct(lambda m: m.get('item') in SURVIVAL_ITEMS), moves(PRIORITY_MOVES), moves(PIVOT_MOVES),
                pct(lambda m: SPEED_CTRL.intersection(m['moves']) or m.get('item') == 'Choice Scarf')]
    return [len(teams), avg, items, pct(lambda m: len(m['moves']) >= 4),
            moves(PRIORITY_MOVES), moves(PIVOT_MOVES), moves(HAZARD_MOVES)]


def vol2_species():
    guide = (ROOT / 'docs/unwritten/reference/POKEMON_CHANGES.md').read_text().split('## 4. Complete Rebalanced')[1]
    for line in guide.splitlines():
        if '| Black 2 |' not in line or '(Form ' in line:
            continue
        dex, _, _, types, bst, _, skills = [field.strip().replace('*', '') for field in line.split('|')[1:-1]]
        normal, _, hidden = skills.partition(' (HA: ')
        first, _, second = normal.partition(' / ')
        yield dex, types.split()[0], int(bst.split()[0]), (first, second, hidden.rstrip(')'))


def species_sample(baseline, name, rows):
    """Apply the same Black 2 inclusion rule to both patches."""
    deltas = []
    retyped = abilities = 0
    for dex, types, bst, skills in rows:
        old = baseline[f'{dex}:0']
        diff = bst - old['bst']
        old_types = '/'.join(dict.fromkeys(filter(None, (old['type1'], old['type2']))))
        changed = types != old_types
        if diff or changed or skills[0] != old['ability1']:
            deltas.append(diff)
            retyped += changed
            abilities += skills != (old['ability1'], old['ability2'], old['ability_hidden'])
    n = len(deltas)
    return dict(name=name + ' · Gen I–V', count=n, mean=round(sum(deltas)/n, 1),
                median=sorted(deltas)[n//2], retype=round(100*retyped/n, 1), ability=round(100*abilities/n, 1))


BASE = ROOT / 'research/snapshots/methodology_base.json'


def extract_base(route_ids, boss_ids, vanilla):
    """Extract Layer 1 aggregates once. The web build and documentation checks need no ROM."""
    import ndspy.narc
    import ndspy.rom
    from tools.unwritten.base_lib import (BASE_ENHANCED_ROM, BB2Lookup, TYPES, _read_ls_pairs,
                                 personal_index_for, read_personal)

    path = ROOT / BASE_ENHANCED_ROM
    rom = ndspy.rom.NintendoDSRom.fromFile(str(path))
    lut = BB2Lookup(rom)
    headers, parties, personal, learn = [ndspy.narc.NARC(rom.getFileByName('a/0/' + key))
                                         for key in ('9/1', '9/2', '1/6', '1/8')]

    def party(tid):
        hdr, raw = headers.files[tid], parties.files[tid]
        fmt, count = hdr[0], hdr[3]
        stride = 8 + (2 if fmt & 2 else 0) + (8 if fmt & 1 else 0)
        if not 1 <= count <= 6 or len(raw) != stride * count:
            raise ValueError(f'Unexpected Boundless Black 2 party {tid}')
        team = []
        for off in range(0, len(raw), stride):
            level, rom_species, form = struct.unpack_from('<HHH', raw, off + 2)
            item = struct.unpack_from('<H', raw, off + 8)[0] if fmt & 2 else 0
            if fmt & 1:
                moves = struct.unpack_from('<4H', raw, off + stride - 8)
            else:
                idx = personal_index_for(personal, rom_species, form)
                moves = []
                for lv, mid in _read_ls_pairs(learn.files[idx]):
                    if mid and lv <= level and mid not in moves:
                        moves = (moves + [mid])[-4:]
            team.append(dict(item=lut.item_names[item] if item else '',
                             moves=[lut.move_names[mid] for mid in moves if mid]))
        return team

    rows = []
    for dex in range(1, 650):
        mon = read_personal(personal.files[dex])
        types = '/'.join(dict.fromkeys(TYPES[mon[k]] for k in ('type1', 'type2')))
        a, b, hidden = [lut.ability_names[mon[k]] if mon[k] else ''
                        for k in ('ability1', 'ability2', 'ability_hidden')]
        rows.append((dex, types, mon['bst'], (a, b, hidden)))
    routes = metrics([party(tid) for tid in route_ids], False)
    modes = {}
    for mode, ids in boss_ids.items():
        teams = [party(tid) for tid in ids]
        modes[mode] = dict(bosses=metrics(teams, True), gyms=[len(t) for t in teams[:8]])
    with path.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    return dict(rom_sha256=digest, routes=routes, modes=modes, species=species_sample(vanilla, 'Boundless Black 2', rows),
                default_routes=sum(not headers.files[i][0] & 1 for i in route_ids))


def build(refresh_base=False):
    source = (ROOT / 'docs/unwritten/reference/DIFFICULTY_ANATOMY.md').read_text()
    routes = published(source, '### A. "Route Tax"', 7)
    bosses = published(source, '### B. Milestone Action Economy', 7)
    study = (ROOT / 'docs/unwritten/reference/DESIGN_PHILOSOPHY.md').read_text().split('### Core Synthesis')[0]
    groups = []
    for line in study.splitlines():
        if line.startswith('| **'):
            name, _, n, _lead, _item, _setup, _ace, _gap, lift, retype, ability = [
                x.strip().strip('*') for x in line.strip('|').replace('`', '').split('|')]
            groups.append(dict(name=name, battles=int(n), mean=float(lift.split('/')[0]),
                               median=int(lift.split('/')[1]), retype=float(retype.rstrip('%')),
                               ability=None if 'varies' in ability else float(ability.rstrip('%'))))
    trainers = {t['id']: t for region in ('unova', 'johto', 'routes')
                for t in read('trainers_' + region)['trainers'] if t['role'] != 'unused_placeholder'}
    milestones = read('curriculum')['milestones']
    primary = {t['trainer_ids']['Normal'] for t in milestones}
    active = [t for t in read('trainers_routes')['trainers']
              if t['id'] in trainers and t['id'] not in primary]
    vanilla = json.loads((ROOT / 'research/snapshots/vanilla_base_baseline.json').read_text())
    route_ids = sorted(t['id'] for t in active)
    boss_ids = {mode: [m['trainer_ids'].get(mode, m['trainer_ids']['Normal']) for m in milestones]
                for mode in ('Normal', 'Challenge')}
    sample = hashlib.sha256(json.dumps([route_ids, boss_ids], sort_keys=True).encode()).hexdigest()
    if refresh_base:
        enhanced = extract_base(route_ids, boss_ids, vanilla['species'])
        enhanced['sample'] = sample
        BASE.write_text(json.dumps(enhanced, ensure_ascii=False, indent=2) + '\n')
    enhanced = json.loads(BASE.read_text())
    if enhanced['sample'] != sample:
        raise ValueError('Trainer sample changed. Regenerate with --refresh-base using Layer 1.')
    gyms = []
    for mode in ('Challenge', 'Normal'):
        def party(t):
            if mode == 'Challenge' and 'challenge' in t:
                return [{**base, **edit} for base, edit in zip(t['pokemon'], t['challenge']['sets'], strict=True)]
            return t['pokemon']
        teams = [party(trainers[i]) for i in boss_ids[mode]]
        gyms.append(dict(mode=mode, sizes=[len(team) for team in teams[:8]]))
        label = 'Vol. II · ' + mode
        routes.insert(0, dict(name=label, values=metrics([party(t) for t in active], False)))
        bosses.insert(0, dict(name=label, values=metrics(teams, True)))

    # Unwritten trilogy metrics: 974 matched Act II/III route teams + all 76 trilogy milestones (14 Act I + 62 Act II/III).
    v3_trainers = campaign_trainers()
    v3_bw1 = read_unwritten('bw1_trainers')
    v3_cur = read_unwritten('curriculum')
    v3_lc = read_unwritten('level_curve')
    v3_enc = read_unwritten('bw1_encounters')
    v3_johto = read_unwritten('johto_trilogy_overlay')
    v3_bw1_by_id = {int(b['bw1_trainer_id']): b for b in v3_bw1['boss_overrides']}
    v3_act1_primary = [m['bw1_trainer_ids'][0] for m in v3_cur['milestones']]

    def bw1_mon(mon):
        item = mon.get('item_name') or ''
        return dict(item='' if item == 'None' else item, moves=mon.get('move_names', []))

    def bw1_party(boss, mode):
        challenge = mode == 'Challenge' and 'challenge_addition' in boss
        return [bw1_mon(mon) for mon in (challenge_roster(boss) if challenge else boss['roster'])]

    def v3_party(t, mode):
        if mode == 'Challenge' and 'challenge' in t:
            return [{**base, **edit} for base, edit in zip(t['pokemon'], t['challenge']['sets'], strict=True)]
        return t['pokemon']

    v3_bosses_62 = {}
    for offset, mode in enumerate(('Normal', 'Challenge')):
        v3_route_teams = [v3_party(v3_trainers[i], mode) for i in route_ids]
        v3_act1_teams = [bw1_party(v3_bw1_by_id[tid], mode) for tid in v3_act1_primary]
        v3_act23_teams = [v3_party(v3_trainers[i], mode) for i in boss_ids[mode]]
        v3_bosses_62[mode] = metrics(v3_act23_teams, True)
        label = 'Unwritten · ' + mode
        routes.insert(2 + offset, dict(name=label, values=metrics(v3_route_teams, False)))
        bosses.insert(2 + offset, dict(name=label, values=metrics(v3_act1_teams + v3_act23_teams, True)))

    for index, (mode, stats) in enumerate(enhanced['modes'].items(), 4):
        label = 'Boundless Black 2 · ' + mode
        routes.insert(index, dict(name=label, values=enhanced['routes']))
        bosses.insert(index, dict(name=label, values=stats['bosses']))
    route = next(t for t in read('encounters')['locations'] if t['name'] == 'Route 20')
    seasons = []
    for i in range(4):
        grass = route['season_methods'].get(str(i), {}).get('grass', route['methods']['grass'])
        counts = Counter()
        for mon, weight in zip(grass, [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1], strict=True):
            counts[mon['species']] += weight
        seasons.append([dict(name=n, chance=c) for n, c in counts.most_common()])
    base = vanilla
    species = read('balance_species')
    examples = []
    stats = ('hp', 'atk', 'def', 'spa', 'spd', 'spe')
    for dex in (6, 24, 15, 567):
        original = base['species'][f'{dex}:0']
        edit = next(m for m in species['species'] if m['species'] == original['name'] and not m.get('form'))
        def profile(m):
            return dict(stats=[m[k] for k in stats], types='/'.join(dict.fromkeys(filter(None, [m['type1'], m['type2']]))),
                        abilities=' / '.join(filter(None, [m['ability1'], m['ability2']])))
        examples.append(dict(name=original['name'], before=profile(original), after=profile({**original, **edit})))
    learn = read('balance_learnsets')
    moves = read('balance_moves')['moves']
    changes = []
    for name in ('Cut', 'Pounce', 'Aerial Ace'):
        original = next(m for m in base['moves'].values() if m['name'] == name)
        edit = next(m for m in moves if m['move'] == name)
        changes.append(dict(name=name, source=original['base_game'], before=original['power'], after=edit['power']))
    counts = [len(learn[k]) for k in ('learnsets', 'tm_additions', 'ext_tm_additions', 'egg_move_additions')]

    # 1. Campaign curve across Unova + Johto (19 major stops) with TR3D EV/IV scaling and tool unlocks.
    campaign_stops = [
        ('Cheren', 156, 13, 'Unova', False, ''),
        ('Roxie', 157, 18, 'Unova', False, ''),
        ('Burgh', 154, 24, 'Unova', False, 'Castelia: Mints, Ability Capsule, Rare Candy'),
        ('Elesa', 153, 30, 'Unova', False, ''),
        ('Clay', 158, 35, 'Unova', False, 'Driftveil: Power Items, Vitamins, EV Berries'),
        ('Skyla', 155, 41, 'Unova', False, ''),
        ('Drayden', 159, 47, 'Unova', False, ''),
        ('Marlon', 160, 52, 'Unova', False, ''),
        ('Ghetsis', 345, 57, 'Unova', False, ''),
        ('Iris', 341, 62, 'Unova', False, ''),
        ('Chuck', 1059, 66, 'Johto', False, ''),
        ('Jasmine', 1061, 68, 'Johto', False, ''),
        ('Morty', 1070, 70, 'Johto', False, ''),
        ('Act II #1', 1086, 72, 'Johto', True, ''),
        ('Act II #3', 1141, 76, 'Johto', True, ''),
        ('Act II #5', 1213, 80, 'Johto', True, ''),
        ('Johto VR', 1235, 87, 'Johto', False, ''),
        ('Lance', 1254, 90, 'Johto', False, ''),
        ('Red', 1255, 95, 'Johto', False, ''),
    ]
    campaign = []
    for name, tid, cap, region, dynamic, unlock in campaign_stops:
        spec = trainers[tid]
        tier = classify_trainer_tier(tid, spec, cap)
        e_slot = _easy_tier_params(tier, cap, False)
        n_slot = _normal_tier_params(tier, cap, False)
        n_ace = _normal_tier_params(tier, cap, True)
        c_slot = _challenge_tier_params(tier, cap, False)
        e_ace = _easy_tier_params(tier, cap, True)
        c_ace = _challenge_tier_params(tier, cap, True)
        campaign.append(dict(
            name=name, region=region, cap=cap, dynamic=dynamic, pinnacle=(tier == 'pinnacle'),
            easyEv=e_slot[2], normalEv=n_slot[2], normalAceEv=n_ace[2], challengeEv=c_slot[2],
            easyIv=e_ace[1], normalIv=n_ace[1], challengeIv=c_ace[1], unlock=unlock,
        ))

    # 2. Before vs. after BST distribution across all edited Form-0 base species.
    by_nf = {}
    for k, v in sorted(base['species'].items(), key=lambda kv: (kv[1].get('dex', 99999), kv[0])):
        part = k.split(':')[1]
        if not part.isdigit():
            continue
        key = (v['name'], int(part))
        if key not in by_nf:
            by_nf[key] = v
    bst_ranges = [
        (0, 399, '<400'), (400, 439, '400–439'), (440, 479, '440–479'),
        (480, 519, '480–519'), (520, 559, '520–559'), (560, 599, '560–599'), (600, 999, '600+'),
    ]
    b_counts, a_counts = Counter(), Counter()
    vol2_bst = {k: v['bst'] for k, v in by_nf.items()}
    edited_base_total = 0
    for e in species['species']:
        fm = int(e.get('form', 0) or 0)
        orig = by_nf.get((e['species'], fm)) or by_nf.get((e['species'], 0))
        if not orig:
            continue
        a_bst = sum(e.get(k, orig[k]) for k in stats)
        vol2_bst[(e['species'], fm)] = a_bst
        if fm == 0 and (e['species'], 0) in by_nf:
            edited_base_total += 1
            b_bst = by_nf[(e['species'], 0)]['bst']
            for lo, hi, lbl in bst_ranges:
                if lo <= b_bst <= hi:
                    b_counts[lbl] += 1
                if lo <= a_bst <= hi:
                    a_counts[lbl] += 1
    bst_bins = [dict(label=lbl, before=b_counts[lbl], after=a_counts[lbl]) for _, _, lbl in bst_ranges]

    # 3. Wild land BST per split (0..7) against Law 9a ceilings + documented Base BB2 leaks plugged.
    enc_locs = read('encounters')['locations']
    split_bsts = defaultdict(list)
    sp_counts = []
    for loc in enc_locs:
        seen = set()
        for m, slots in loc.get('methods', {}).items():
            for s in slots:
                fm = int(s.get('form', 0) or 0)
                seen.add((s['species'], fm))
                sp = loc.get('split')
                if sp is not None and sp <= 7 and 'rod' not in m and 'surf' not in m:
                    b = vol2_bst.get((s['species'], fm)) or vol2_bst.get((s['species'], 0))
                    if b:
                        split_bsts[sp].append((b, s['species']))
        if seen:
            sp_counts.append(len(seen))
    ceilings = [410, 425, 460, 490, 505, 520, 540, 555]
    split_labels = ['Cheren', 'Roxie', 'Burgh', 'Elesa', 'Clay', 'Skyla', 'Drayden', 'Marlon']
    base_leaks = {
        0: dict(species='Miltank', bst=490),
        2: dict(species='Excadrill', bst=508),
        6: dict(species='Goodra', bst=600),
        7: dict(species='Metagross', bst=600),
    }
    wild_splits = []
    for sp in range(8):
        vals = sorted(split_bsts[sp])
        wild_splits.append(dict(
            split=sp, label=split_labels[sp], ceiling=ceilings[sp],
            max=vals[-1][0], maxSpecies=vals[-1][1], median=vals[len(vals) // 2][0],
            leak=base_leaks.get(sp),
        ))
    ecology_stats = dict(
        baseAvgSpecies=21.05,
        vol2AvgSpecies=round(sum(sp_counts) / len(sp_counts), 2),
        baseMaxAreas=19,
        vol2MaxAreas=8,
        zeroBreedingBase=354,
        ultraRareCount=16,
    )

    # 4. Unova Gym first-encounter reliability odds (worst season: full vs. after losing strongest area),
    # computed directly from the live campaign_snapshot.json encounter roll tables.
    camp_snap = json.loads((ROOT / 'research/snapshots/campaign_snapshot.json').read_text())
    by_gym_id = {str(g['id']): g for g in camp_snap['gyms']}
    unova_gyms = [
        ('Cheren', '156'), ('Roxie', '157'), ('Burgh', '154'), ('Elesa', '153'),
        ('Clay', '158'), ('Skyla', '155'), ('Drayden', '159'), ('Marlon', '160'),
    ]
    gym_floors = []
    for gname, gid in unova_gyms:
        fulls, losses = [], []
        for rolls in by_gym_id[gid]['seasons']:
            fulls.append(1 - math.prod(1 - p for p in rolls.values()))
            best = max(rolls, key=rolls.get)
            losses.append(1 - math.prod(1 - p for k, p in rolls.items() if k != best))
        gym_floors.append(dict(name=gname, full=round(min(fulls) * 100, 1), afterLoss=round(min(losses) * 100, 1)))

    # 5. Live Battle AI & Unwritten trilogy summary snapshots.
    v2_all_mons = [m for t in trainers.values() for m in t['pokemon']]
    v3_act23_mons = [m for t in v3_trainers.values() for m in t['pokemon']]
    v3_bw1_mons = [p for b in v3_bw1['boss_overrides'] for p in b['roster']]
    ai_counts = dict(
        vol2Trainers=len(trainers),
        vol2Pokemon=len(v2_all_mons),
        vol2FocusSash=sum(1 for m in v2_all_mons if m.get('item') == 'Focus Sash'),
        vol2Sturdy=sum(1 for m in v2_all_mons if m.get('ability') == 'Sturdy'),
        unwrittenTrainers=len(v3_trainers) + len(v3_bw1['boss_overrides']),
        unwrittenPokemon=len(v3_act23_mons) + len(v3_bw1_mons),
        unwrittenFocusSash=(sum(1 for m in v3_act23_mons if m.get('item') == 'Focus Sash')
                       + sum(1 for p in v3_bw1_mons if p.get('item_name') == 'Focus Sash')),
    )

    act1_labels = [
        'Striaton', 'Lenora', 'Burgh', 'Elesa', 'Clay', 'Skyla', 'Brycen', 'Drayden',
        'BW1 E4', 'N & Ghetsis',
    ]
    act1_windows = v3_lc['acts']['act1_bw1_unova']['windows']
    v3_routes_raw = read('trainers_routes')['trainers']
    v3_regions = []
    for reg_name in ('Unova', 'Johto'):
        rs = [v3_trainers[t['id']] for t in v3_routes_raw
              if t.get('region') == reg_name and t.get('role') != 'unused_placeholder']
        sl = [m for t in rs for m in t['pokemon']]
        v3_regions.append(dict(name=reg_name, trainers=len(rs), slots=len(sl),
                               items=sum(1 for m in sl if m.get('item'))))
    unwritten_summary = dict(
        milestones=len(v3_cur['milestones']) + len(milestones),
        act1Milestones=len(v3_cur['milestones']),
        act23Milestones=len(milestones),
        act1Bosses=len(v3_bw1['boss_overrides']),
        act1ChallengeAdditions=sum(1 for b in v3_bw1['boss_overrides'] if 'challenge_addition' in b),
        act1Encounters=len(v3_enc['routes']),
        act1Solutions=sum(len(m['intended_solutions']) for m in v3_cur['milestones']),
        johtoEscalations=len(v3_johto['boss_escalations']),
        act1Gyms=dict(
            leaders=act1_labels[:8],
            normal=[w['party_size_normal'] for w in act1_windows[:8]],
            challenge=[w['party_size_challenge'] for w in act1_windows[:8]],
        ),
        act1Campaign=[
            dict(name=lbl, cap=w['cap'], region='Act I (BW1)')
            for lbl, w in zip(act1_labels, act1_windows, strict=True)
        ],
        regions=v3_regions,
        bosses62=v3_bosses_62,
    )

    # 6. Opening 30,000-run Monte Carlo simulation results (reproducible via
    # research/scripts/opening_preview.py against pre-change rev 4347e48).
    opening_sim = dict(
        totalRuns=30000,
        runsPerStarter=1000,
        totalBefore=1759,
        totalAfter=1680,
        normalDeathlessBefore=2416,
        normalDeathlessAfter=2464,
        starters=[
            dict(name='Snivy', before=554, after=528),
            dict(name='Tepig', before=599, after=568),
            dict(name='Oshawott', before=606, after=584),
        ],
    )

    return dict(vol1=enhanced, vol2=species_sample(base['species'], 'Vol. II & Unwritten', vol2_species()), unwritten=unwritten_summary,
                aiCounts=ai_counts, routes=routes, bosses=bosses, groups=groups, gyms=gyms[::-1], seasons=seasons,
                examples=examples, changes=changes, learn=counts, moves=len(moves), species=len(species['species']),
                evolutions=len(species['evolutions']), locations=len(enc_locs),
                shops=len(read('economy_marts')['marts']), trades=len(read('trades_gifts')['trades']),
                campaign=campaign, bstBins=bst_bins, editedBaseTotal=edited_base_total,
                wildSplits=wild_splits, ecologyStats=ecology_stats, gymFloors=gym_floors, openingSim=opening_sim)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--refresh-base', action='store_true', help='Re-extract the local Layer 1 Vol. I ROM')
    args = parser.parse_args()
    if args.check and args.refresh_base:
        parser.error('Use --refresh-base separately from --check')
    data = json.dumps(build(args.refresh_base), ensure_ascii=False, indent=2) + '\n'
    if args.check:
        if OUT.read_text() != data:
            raise SystemExit('Refresh methodology charts with PYTHONPATH=. python3 tools/guide/methodology_data.py')
    else:
        OUT.write_text(data)
