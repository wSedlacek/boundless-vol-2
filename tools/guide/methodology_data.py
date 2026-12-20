"""Build the small offline methodology dataset from versioned research and game specs."""
import argparse
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.scripts.analyze_difficulty import (HAZARD_MOVES, OFFENSIVE_ITEMS, PIVOT_MOVES,
                                         PRIORITY_MOVES, SPEED_CTRL, SURVIVAL_ITEMS)

OUT = ROOT / 'research/snapshots/methodology_snapshot.json'


def read(name):
    return json.loads((ROOT / 'data/redux' / (name + '.json')).read_text())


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


def redux_species():
    guide = (ROOT / 'docs/redux/POKEMON_CHANGES.md').read_text().split('## 4. Complete Rebalanced')[1]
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
    from tools.redux.redux_lib import (BASE_ENHANCED_ROM, BB2Lookup, TYPES, _read_ls_pairs,
                                 get_personal_entry_idx, read_personal)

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
            level, sid, form = struct.unpack_from('<HHH', raw, off + 2)
            item = struct.unpack_from('<H', raw, off + 8)[0] if fmt & 2 else 0
            if fmt & 1:
                moves = struct.unpack_from('<4H', raw, off + stride - 8)
            else:
                idx = get_personal_entry_idx(personal, sid, form)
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
    source = (ROOT / 'docs/redux/DIFFICULTY_ANATOMY.md').read_text()
    routes = published(source, '### A. "Route Tax"', 7)
    bosses = published(source, '### B. Milestone Action Economy', 7)
    study = (ROOT / 'docs/redux/REDUX_PHILOSOPHY.md').read_text().split('### Core Synthesis')[0]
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
        label = 'Redux · ' + mode
        routes.insert(0, dict(name=label, values=metrics([party(t) for t in active], False)))
        bosses.insert(0, dict(name=label, values=metrics(teams, True)))
    for index, (mode, stats) in enumerate(enhanced['modes'].items(), 2):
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
    return dict(enhanced=enhanced, redux=species_sample(base['species'], 'Redux', redux_species()), routes=routes, bosses=bosses, groups=groups, gyms=gyms[::-1], seasons=seasons, examples=examples,
                changes=changes, learn=counts, moves=len(moves), species=len(species['species']),
                evolutions=len(species['evolutions']), locations=len(read('encounters')['locations']),
                shops=len(read('economy_marts')['marts']), trades=len(read('trades_gifts')['trades']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--refresh-base', action='store_true', help='Re-extract the local Layer 1 Enhanced ROM')
    args = parser.parse_args()
    if args.check and args.refresh_base:
        parser.error('Use --refresh-base separately from --check')
    data = json.dumps(build(args.refresh_base), ensure_ascii=False, indent=2) + '\n'
    if args.check:
        if OUT.read_text() != data:
            raise SystemExit('Refresh methodology charts with PYTHONPATH=. python3 tools/guide/methodology_data.py')
    else:
        OUT.write_text(data)
