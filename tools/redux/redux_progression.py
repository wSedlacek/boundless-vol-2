"""Campaign validation shared by both ROM builds, the guide and the detailed audit."""
from collections import Counter
from pathlib import Path
import struct
import csv
import json
import math
import re
import zipfile

from ndspy.narc import NARC
from ndspy.rom import NintendoDSRom

from tools.redux.redux_checkpoints import area_roll
from tools.redux.redux_lib import get_personal_entry_idx, read_levelup_moves
from tools.redux.redux_preparation import SEASONS, capture_moves

# One representative grass table per location. Optional detours are included.
# The two Johto branches share the same Act II access assumptions as Law 2c.
WINDOWS = [
    (156, [128, 129, 135, 45]), (157, [46]), (154, [1, 37, 81]),
    (153, [104, 10, 12, 125, 126]), (158, [106]),
    (155, [107, 108, 20, 111, 112]), (159, [48, 61, 121, 120, 97, 119]),
    (160, [118, 130]),
    (1059, [33, 93, 131, 71, 6, 8, 23, 27, 99, 100, 101, 102, 116, 117,
            124, 127, 136, 159, 160, 171]),
    (1061, []), (1070, []),
    (1086, [148,149,150,152,153,154,155,156,157,161,162,163,164,166,173,175,
            178,179,181,182,183,184,201,204,208]),
    (1108, []), (1141, []), (1153, []), (1213, []),
]


def advance(states, roll):
    result = Counter()
    for previous, mass in states.items():
        for mask, chance in roll.items():
            result[previous | mask] += mass * chance
    return result


def survey(audit, milestones, season):
    gyms = [milestones[tid]['answers'] for tid, _ in WINDOWS]
    states = {0: 1.0}
    rolls = {}
    for i, (tid, sources) in enumerate(WINDOWS):
        milestone = milestones[tid]
        for eid in sources:
            names = audit.zones.get(eid, set())
            if len(names) != 1 or next(iter(names)) in rolls:
                raise ValueError(f'Check unique area for enc_{eid}: {names}')
            pool = [c for c in audit.catches[eid] if c.method == 'grass'
                    and c.season in ('all', season) and c.split <= milestone['access_split']
                    and c.high <= milestone['verification_level']]
            if not pool and eid in (116, 117) and season == "winter":
                continue
            if sum(c.pct for c in pool) != 100:
                raise ValueError(f'Check access for enc_{eid} before {tid} in {season}')
            roll = area_roll(audit, pool, i, season, gyms)
            rolls[next(iter(names))] = roll
            states = advance(states, roll)
        bit = 1 << i
        states = Counter({k: v for k, v in states.items() if k & bit})
        chances = {name: round(sum(p for mask, p in roll.items() if mask & bit), 6)
                   for name, roll in rolls.items()}
        def chance(lost=None):
            return 1 - math.prod(1 - p for name, p in chances.items() if name != lost)
        worst = max(chances, key=chances.get)
        yield dict(gym=tid, season=season, areas=len(rolls), coverage=round(chance(), 6),
                   worst=worst, remaining=round(chance(worst), 6), together=sum(states.values()),
                   rolls={name: p for name, p in chances.items() if p})


def evolution_delays(mon, by_id, edges, moves):
    """Flag moves that arrive later or disappear if a player evolves immediately."""
    for target, condition, *_ in edges.get(str(mon['i']), []):
        level = re.fullmatch(r'Lv (\d+)', condition)
        if not level or target not in by_id:
            continue
        child = by_id[target]
        earliest = {}
        for at, mid, *_ in child['ls']:
            earliest.setdefault(mid, at)
        for at, mid, *_ in mon['ls']:
            if at > int(level[1]) and earliest.get(mid, 101) > at:
                yield f"{child['n']} · {moves[str(mid)][0]} {at} → {earliest.get(mid, 'absent')}"


def timing(dex, moves, milestones, edges):
    """Screen every form against each preparation window, including inaccessible forms."""
    by_id = {m['i']: m for m in dex}
    for mon in dex:
        delays = ' / '.join(evolution_delays(mon, by_id, edges, moves))
        attacks = [(level, mid) for level, mid, *_ in mon['ls'] if moves[str(mid)][3] > 1]
        for ms in milestones.values():
            normal = min(ms['ceilings']['Normal'])
            challenge = min(ms['ceilings']['Challenge'])
            prep = ms['verification_level']
            recent = []
            for lv, mid, *_ in mon['ls']:
                if lv <= prep:
                    if mid in recent:
                        recent.remove(mid)
                    recent.append(mid)
            def label(lv, mid):
                return f'{moves[str(mid)][0]} ({lv})'
            def between(low, high):
                return ', '.join(label(lv, mid) for lv, mid in attacks if low < lv <= high)
            first = mon.get('wildSplit')
            yield [mon['i'], mon['n'], mon['f'], first, ' / '.join(mon['ev']), ms['boss'], prep,
                   normal, challenge, 'unknown' if first is None else 'later' if first > ms['access_split'] else 'check method',
                   between(prep, normal), between(normal, challenge), between(normal, normal + 3),
                   ', '.join(label(lv, mid) for lv, mid in attacks if lv <= prep and mid not in recent[-4:]),
                   ', '.join(moves[str(mid)][0] for mid in recent[-4:]), delays,
                   next((lv for lv, mid in attacks if moves[str(mid)][3] >= 60 and moves[str(mid)][1] in mon['t']), ''),
                   ' / '.join(mon['lc'][:2]).split('||')[0]]


def summary_text(gyms, rows):
    lines = [
        '# Campaign preparation audit', '',
        'Run `make audit-progression` after rebuilding Redux and the guide. '
        'The full move windows are in `build/level_windows.csv`. '
        'Each row compares the recommended preparation level with the earliest Normal and Challenge ceilings. '
        'Easy has no cap. Wild splits only screen for timing. Check the method, season, and evolution requirements separately.',
        '',
        '## First encounters', '',
        'Each percentage is the chance of at least one listed counter from one ordinary grass roll per included area, '
        'with two equally likely regular ability slots. The last column removes the strongest area in the weakest season. '
        'These are shortlist odds. Other teams can win. No rerolls, deaths, catch failures, or starter choices are modeled.',
        '',
        'One table represents each named area. Optional detours count. Johto uses pooled access within each story phase, '
        'so a particular route through the gyms may have fewer options. Johto caps follow badge count.',
        '',
        '| Gym | Spring | Summer | Autumn | Winter | After losing the best area |',
        '| --- | ---: | ---: | ---: | ---: | --- |',
    ]
    for gym in gyms:
        seasons = [row for row in rows if row['gym'] == gym['id']]
        worst = min(seasons, key=lambda row: row['remaining'])
        values = ' | '.join(f"{r['coverage']:.2%}" for r in seasons)
        lines.append(f"| {gym['name']} | {values} | {worst['remaining']:.2%} without {worst['worst']} |")
    lines.extend([
        '', '## Where the choice of grass matters', '',
        '* Clay has three other methods to consider before spending an encounter. Look for Marill and Budew in shimmering grass or Ferroseed in dark grass.',
        '* Morty relies on Strange House in the ordinary grass sample. Check the dark grass options for the other listed counters.',
        '* Falkner has two options in Giant Chasm, which share one encounter. The representative Seaside Cave floor misses Bastiodon on B1F.',
        '',
        'The profile planner lists sources separately from ordinary grass odds. A checked area is spent across gyms and seasons. '
        'The opening three gyms must reproduce the existing Law 16 calculations before the report is written.',
    ])
    return '\n'.join(lines) + '\n'


ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / 'research/snapshots/campaign_snapshot.json'
SUMMARY = ROOT / 'research/notes/audits/CAMPAIGN_AUDIT.md'


def check_learnsets(lut, personal, sets, additions):
    """A merge, trim or form alias must never silently lose an advertised move."""
    count = 0
    for edit in additions:
        species = edit['species']
        form = edit.get('form', 0)
        idx = get_personal_entry_idx(personal, lut.species_id(species), form)
        raw = sets.files[idx]
        for entry in edit.get('add_moves', []):
            move, level = entry['move'], entry['level']
            if lut.move_id(move) not in read_levelup_moves(raw, level):
                raise ValueError(f'{species}:{form} missing {move} by Lv {level} after compilation')
            count += 1
    return count


def check_windows(milestones, policy, lut, sets, evolutions, trainers):
    for ms in milestones.values():
        caps = ms['ceilings']
        if caps['Easy'] is not None or any(ms['verification_level'] > min(caps[m]) for m in ('Normal', 'Challenge')):
            raise ValueError(f"{ms['boss']} preparation exceeds the earliest cap or Easy has a cap")
        for answer in ms['answers']:
            if answer['ready_level'] > ms['verification_level']:
                raise ValueError(f"{answer['species']} misses the {ms['boss']} preparation level")
            for option in answer['options']:
                if option['source'] != 'level' and not re.fullmatch(r'TM[0-9]+', option['source']):
                    raise ValueError(f"{ms['boss']} cannot rely on {option['source']} for {option['move']}")
    for gym, species, move, level in policy['moves']:
        raw = sets.files[lut.species_id(species)]
        mid = lut.move_id(move)
        if mid in read_levelup_moves(raw, level - 1) or mid not in read_levelup_moves(raw, level):
            raise ValueError(f'{species} must first learn {move} at Lv {level}')
        for mode in ('Normal', 'Challenge'):
            cap = min(milestones[gym]['ceilings'][mode])
            if mid not in capture_moves(raw, cap):
                raise ValueError(f'{species} needs {move} in the latest four by {mode} tr_{gym} cap {cap}')
    for gym, mode, species, target, level in policy['evolutions']:
        cap = min(milestones[gym]['ceilings'][mode])
        raw = evolutions.files[lut.species_id(species)]
        if level > cap or (4, level, lut.species_id(target)) not in struct.iter_unpack('<HHH', raw):
            raise ValueError(f'{species} must evolve into {target} at {level} by {mode} tr_{gym} cap {cap}')
    for tid, move, minimum in policy['setters']:
        if sum(move in mon['moves'] for mon in trainers[tid]['pokemon']) < minimum:
            raise ValueError(f'tr_{tid} needs {minimum} distinct {move} users')


def trainer_prizes(routes, headers, base, lut):
    for t in routes:
        if t['role'] == 'unused_placeholder':
            continue
        tid = t['id']
        raw = headers.files[tid]
        prize = int.from_bytes(raw[18:20], 'little')
        inherited = int.from_bytes(base.files[tid][18:20], 'little')
        if inherited and prize != inherited:
            raise ValueError(f'tr_{tid} overwrites inherited reward {lut.item_names[inherited]}')
        item, area = t.get('victory_item'), t.get('victory_location')
        if bool(item) != bool(area) or (item and (not area.strip() or lut.item_id(item) != prize)):
            raise ValueError(f'tr_{tid} needs a matching victory item and location')
        if not prize:
            continue
        if not raw[3] or (not item and not inherited):
            raise ValueError(f'tr_{tid} has an inactive or undeclared prize')
        yield dict(id=tid, name=t['name'], location=area or '', prize=lut.item_names[prize], split=t['split'])


def check_resilience(rows, floors):
    expected = {(tid, s) for tid, _ in WINDOWS for s in SEASONS}
    if len(rows) != len(expected) or {(r['gym'], r['season']) for r in rows} != expected:
        raise ValueError('Every gym needs exactly one result per season')
    if {(int(tid), s) for tid, values in floors.items() for s in values} != expected:
        raise ValueError('Missing or obsolete gym/season in progression_policy.json')
    for row in rows:
        tid, season = row['gym'], row['season']
        coverage, remaining = floors[str(tid)][season]
        if not 0 <= remaining <= coverage <= 1:
            raise ValueError(f'Invalid coverage floors for tr_{tid} {season}')
        if row['coverage'] < coverage or row['remaining'] < remaining:
            raise ValueError(f"tr_{tid} {season} encounter coverage regressed to {row['coverage']} "
                             f"or {row['remaining']} without {row['worst']} (minimum {coverage}, {remaining})")


def campaign_artifacts(audit, report, routes, headers, base, policy):
    milestones = {r['trainer']: r for r in report['laws']['2d-ii']}
    rows = [row for season in SEASONS for row in survey(audit, milestones, season)]
    check_resilience(rows, policy['grass_floors'])
    for ref in report['laws']['16']:
        row = next(r for r in rows if (r['gym'], r['season']) == (ref['gym'], ref['season']))
        if (row['coverage'], row['remaining'], round(row['together'], 6)) != (
                ref['coverage'], min(ref['after_loss'].values()), ref['all_gyms']):
            raise ValueError('Opening model diverged from Law 16')
    rewards = list(trainer_prizes(routes, headers, base, audit.lut))
    gyms = []
    for tid, _ in WINDOWS:
        ms = milestones[tid]
        gyms.append(dict(name=ms['boss'].split(' (')[0], id=tid,
                         answers=[dict(species=a['species'], recruit=a['recruit'],
                                       area=' / '.join(sorted(audit.zones[a['source']])),
                                       method=a['method'].replace('_', ' '),
                                       ability=a['ability'] if a['ability_required'] else '',
                                       seasons=a['available_seasons'], level=a['ready_level'])
                                  for a in ms['answers'] if a['tier'] <= 2 and not a['unverified']],
                         seasons=[r['rolls'] for r in rows if r['gym'] == tid]))
    # Johto Act II has five badge-dependent ceilings, irrespective of leader order.
    cap_stages = [tid for tid, _ in WINDOWS[:8]] + [344, 341, 1059, 1061, 1070, 1086, 1260, 1237, 834]
    caps = []
    for tid in cap_stages:
        limits = milestones[tid]['ceilings']
        caps.extend(zip(limits['Normal'], limits['Challenge'], strict=True))
    snapshot = dict(caps=caps, gyms=gyms, prizes=sorted(rewards, key=lambda r: (r['split'], r['location'], r['id'])))
    return rows, snapshot, summary_text(gyms, rows)


def sync_campaign(snapshot, summary, refresh=False):
    for path, content in [(SNAPSHOT, json.dumps(snapshot, ensure_ascii=False, indent=2) + '\n'), (SUMMARY, summary)]:
        if refresh:
            path.write_text(content, encoding='utf-8')
        elif not path.exists() or path.read_text(encoding='utf-8') != content:
            raise ValueError(f'{path.name} is stale. Run make refresh-progression and review the diff.')


def guide_tables():
    with zipfile.ZipFile(ROOT / 'data/guide/guide_assets.zip') as archive:
        def data(stem):
            names = [n for n in archive.namelist() if n.startswith('public/data/' + stem + '.')]
            if len(names) != 1:
                raise ValueError(f'Expected one guide {stem} table, got {len(names)}')
            return json.loads(archive.read(names[0]))
        dex = data('dex')
        if sorted(m['i'] for m in dex) != sorted(m['i'] for m in data('dex_idx')):
            raise ValueError('Guide Pokédex and index disagree on available forms')
        return dex, data('core')


def check_guide_sets(dex, sets):
    seen = set()
    for mon in dex:
        idx = mon['i']
        if idx in seen or not 0 < idx < len(sets.files):
            raise ValueError(f'Duplicate or invalid guide form {idx}')
        seen.add(idx)
        expected = [(at, mid) for mid, at in struct.iter_unpack('<HH', sets.files[idx])
                    if mid not in (0, 65535)]
        if expected != [(at, mid) for at, mid, *_ in mon['ls']]:
            raise ValueError(f"Stale guide learnset for {mon['n']} ({idx}). Rebuild the guide.")
    if not seen:
        raise ValueError('Empty guide Pokédex')


def main():
    report = json.loads(Path('build/nds/redux_balance.json').read_text())
    milestones = {r['trainer']: r for r in report['laws']['2d-ii']}
    rows = report['encounter_resilience']
    Path('build/encounter_resilience.json').write_text(json.dumps(rows, indent=2))
    dex, core = guide_tables()
    rom = NintendoDSRom.fromFile('build/nds/bb2_enhanced_redux.nds')
    check_guide_sets(dex, NARC(rom.getFileByName('a/0/1/8')))
    moves = core['MOVES']
    with Path('build/level_windows.csv').open('w', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['ID','Species','Form','Wild split','Evolution','Battle','Prep','Normal min','Challenge min',
                         'Wild timing','After prep by Normal','Challenge window','1–3 past Normal','Earlier attacks displaced','Latest four','Evolution tradeoffs','First 60+ power STAB','Example source'])
        writer.writerows(timing(dex, moves, milestones, core['EVO_EDGES']))
    print(len(dex), 'forms ×', len(milestones), 'milestones')
    for row in rows[:16]:
        print(row['gym'],row['coverage'],row['worst'],row['remaining'],row['together'])


if __name__ == '__main__':
    main()
