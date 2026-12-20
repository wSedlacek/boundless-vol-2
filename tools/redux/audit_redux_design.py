"""Read-only supplement to make audit-redux audit-items verify-redux. Run from repo root."""
import hashlib
import json
import re
import statistics
import struct
from collections import Counter
from pathlib import Path

from ndspy.narc import NARC
from ndspy.rom import NintendoDSRom

from tools.redux.redux_preparation import arrival_screen
from tools.guide.mart_directory import ROM_MART_DIRECTORY
from tools.redux.redux_balance import SEASONS, pools
from tools.redux.redux_items import audit_items, bp_stock, collect_sources
from tools.redux.redux_lib import (
    BB2Lookup, REDUX_DATA_DIR, TYPES, ZoneHMAnalyzer,
    BATTLE_FACILITY_NARCS, facility_ability_item_issue, facility_progress, item_issue, norm_key, get_personal_entry_idx,
)


def spec(name):
    return json.loads((Path(REDUX_DATA_DIR) / f'{name}.json').read_text())


def window_screen(laws, personal, lut):
    windows = {w['boss']: w for w in laws['2d-ii']}
    findings = []
    for ms in spec('curriculum')['milestones']:
        w = windows[ms['name']]
        answers = w['answers']
        if len(answers) != len(ms['intended_solutions']):
            raise ValueError(f"Missing preparation paths for {ms['name']}")
        row = dict(boss=w['boss'], target=w['cap'], budget=w['modeled_budget'],
                   sources=sorted({a['source'] for a in answers}), lines=len(answers),
                   over_budget=[], seasonal_recruits=[], role_type_review=[])
        for a, sol in zip(answers, ms['intended_solutions']):
            if (sol['species'], sol['source_enc_id']) != (a['species'], a['source']):
                raise ValueError('Regenerate balance report before running design audit')
            if not a['within_budget']:
                row['over_budget'].append([a['species'], a['required'], a['cash'], a['capture_scenario']])
            # Compare every method and rate, including seasons the optimizer did not select.
            seasons = {c['source'].split('/')[1] for c in laws['8ac']
                       if c['species'] == a['recruit'] and c['source'].startswith(f"enc_{a['source']}/")
                       and c['split'] <= w['split'] and c['levels'][0] <= w['cap']}
            if 'all' not in seasons and seasons != set(SEASONS):
                row['seasonal_recruits'].append(dict(recruit=a['recruit'], source=a['source'],
                                                       absent=sorted(set(SEASONS) - seasons)))
            stated = re.match(r'([A-Za-z]+(?:/[A-Za-z]+)?) answer\b', sol.get('role', ''))
            if stated:
                idx = get_personal_entry_idx(personal, lut.species_id(sol['species']), sol.get('form', 0))
                actual = sorted({TYPES[t] for t in personal.files[idx][6:8]})
                if sorted(stated[1].split('/')) != actual:
                    row['role_type_review'].append([sol['species'], stated[1], actual])
        findings.append(row)
    return findings


def facility_context(narc, lut, personal):
    """Check final sets, then screen possible Subway partners, not generated teams."""
    move_table = narc('a/0/2/1')
    moves = move_table.files
    counts = Counter()
    subway = {}
    for path in BATTLE_FACILITY_NARCS:
        for i, raw in enumerate(narc(path).files):
            if len(raw) != 16:
                continue
            sp, *ids, ev, nature, item, form = struct.unpack('<HHHHHBBHH', raw)
            names = {norm_key(lut.move_names[m]) for m in ids if m}
            held = norm_key(lut.item_names[item])
            cats = {moves[m][2] for m in ids if m}
            conflict = facility_ability_item_issue(personal, lut, sp, form, item, names)
            if conflict:
                raise ValueError(f'Invalid final facility set {path}[{i}] {conflict}')
            counts['sets'] += 1
            if cats == {0}:
                counts['indirect_only'] += 1
            if names & {'followme', 'helpinghand', 'allyswitch', 'afteryou', 'ragepowder'}:
                counts['support'] += 1
            locked = held in {'choiceband', 'choicespecs', 'choicescarf'} and not names & {'trick', 'switcheroo'}
            if (item_issue(held, names) or (0 in cats and (locked or held == 'assaultvest'))
                    or (sp and not facility_progress(ids, lut, move_table))
                    or len(names) != sum(bool(m) for m in ids)):
                raise ValueError(f'Invalid final facility set {path}[{i}]')
            if path == 'a/2/1/1' and sp:
                raw_p = personal.files[get_personal_entry_idx(personal, sp, form)]
                subway[i] = sp, item, names, set(raw_p[6:8])

    # Each ordered pair is a possible attacker and partner in a shared pool.
    # Protect is an option, never an assumed AI action. No ability rolls inferred.
    samples = {}
    trainers = narc('a/2/1/2').files
    for tid in (1, 100, 200, 300, *range(324, 330)):
        raw = trainers[tid]
        count = struct.unpack_from('<H', raw, 2)[0]
        pool = struct.unpack_from(f'<{count}H', raw, 4)
        pairs = Counter()
        for i in pool:
            sp, item, attacks, _ = subway[i]
            for j in pool:
                ally, other, kit, types = subway[j]
                if sp == ally or (item and item == other):
                    continue
                for move, immune in (('earthquake', 2), ('discharge', 4), ('surf', None),
                                     ('explosion', 7), ('selfdestruct', 7)):
                    if move not in attacks:
                        continue
                    if immune in types:
                        pairs['immune'] += 1
                    elif kit & {'protect', 'detect', 'wideguard'}:
                        pairs['guard_available'] += 1
                    else:
                        pairs['exposed'] += 1
        samples[tid] = dict(sets=count, first=lut.species_names[subway[pool[0]][0]], **pairs)
    return dict(counts=counts, subway_pool_samples=samples)


def main():
    path = Path('build/nds/bb2_enhanced_redux.nds')
    report = json.loads(Path('build/nds/redux_balance.json').read_text())
    laws, policy = report['laws'], report['policy']
    rom = NintendoDSRom.fromFile(str(path))
    lut = BB2Lookup(rom)

    def narc(name):
        return NARC(rom.getFileByName(name))

    personal, tables = narc('a/0/1/6'), narc('a/1/2/7')
    locations = spec('encounters')['locations']
    trainers = {t['id']: t for region in ('unova', 'johto', 'routes')
                for t in spec('trainers_' + region)['trainers']}
    wild = {c.idx for group in pools(locations, tables, personal) for c in group}
    marts, counts = narc('a/2/8/2').files, narc('a/2/8/3').files[0]
    directory = {mid: label for mid, _, label, *_ in ROM_MART_DIRECTORY}
    stock = {i: struct.unpack_from(f'<{counts[i]}H', marts[i]) for i in directory}
    prices = narc('a/0/2/4').files
    story = {m['mart_id'] for m in spec('economy_marts')['marts'] if m['split'] <= 8}

    def affordable_tms(ids):
        return {lut.item_names[i] for mid in ids for i in struct.unpack_from(f'<{counts[mid]}H', marts[mid])
                if re.fullmatch(r'TM[0-9]+', lut.item_names[i]) and int.from_bytes(prices[i][:2], 'little') * 10 <= 10000}

    configured = affordable_tms(story)
    listed = affordable_tms(story.intersection(directory))
    sources = collect_sources(lut, ZoneHMAnalyzer(rom), narc('a/0/5/6').files, stock, wild,
                              personal.files, narc('a/2/7/3').files, narc('a/1/6/3').files,
                              spec('trades_gifts')['gift_patches'])
    for iid, source in bp_stock(rom):
        sources[iid].add(source)
    headers = narc('a/0/9/1').files
    for tid in trainers:
        header = headers[tid]
        if len(header) >= 20 and header[3]:
            sources[int.from_bytes(header[18:20], 'little')].add(f'trainer {tid} victory reward')
    inventory, errors = audit_items(lut.item_names, sources, spec('item_obtainability'))
    if errors or inventory != json.loads(Path('build/nds/redux_items.json').read_text()):
        raise ValueError(f'Compiled item sources differ from the inventory. {errors}')
    grass = [x for x in laws['8aa'] if 'aligned_pct' in x and not x['source'].startswith('enc_218/')]
    splits = {f"enc_{x['enc_id']}": x.get('split') for x in locations}
    early = policy['income']
    with path.open('rb') as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            digest.update(chunk)
    result = {
        'rom_sha256': digest.hexdigest(),
        'inventory_match': {k: len(v) for k, v in inventory.items()},
        'trainers': len(trainers), 'party_slots': sum(len(t['pokemon']) for t in trainers.values()),
        'story_mart_tms': dict(configured=len(configured), in_directory=len(listed),
                               difference=sorted(configured - listed)),
        'facilities': facility_context(narc, lut, personal),
        'windows': window_screen(laws, personal, lut),
        'status_only_last_four_model': arrival_screen(locations, tables, personal, narc('a/0/1/8'),
                                                       narc('a/0/2/1'), lut),
        'habitat_excluding_unown_puzzle': {
            'grass_pools': len(grass),
            'confirmed': sum(x['aligned_pct'] >= policy['habitat_share_pct']
                             and x['families'] >= policy['habitat_families'] for x in grass),
            'entirely_unknown': sum(x['unknown_pct'] == 100 for x in grass),
            'median_unknown': statistics.median(x['unknown_pct'] for x in grass),
            'unclassified_by_pool_count': Counter(s for x in grass for s in sorted(set(x['unclassified']))).most_common(),
        },
        'grass_replacement': Counter((str(splits[x['source'].split('/')[0]]) +
                                      (' near' if x['near_cap_pct'] else ' distant')) for x in laws['8ad']),
        'stock_only_threats': [x for x in laws['11d'] if x['items'] and not x['counters'] and not x['move_options']],
        'shop_crosswalk': [[x['mart_id'], x['location'], directory.get(x['mart_id']), counts[x['mart_id']]]
                           for x in spec('economy_marts')['marts']],
        'school_pair_payouts': [sum(headers[t][17] * trainers[t]['pokemon'][-1]['level'] *
                                    early['payout_scale'] for t in pair) for pair in early['opening_trials']],
    }
    if report['warnings']:
        raise ValueError(f"Open balance findings: {report['warnings'][:5]}")
    if configured != listed or result['stock_only_threats']:
        raise ValueError('Inactive clerk or item-only threat response')
    if result['status_only_last_four_model'] != report['arrival_exceptions']:
        raise ValueError('Compiled wild starting moves differ from the validator')
    for row in result['windows']:
        if row['over_budget'] or row['role_type_review']:
            raise ValueError(f"Invalid preparation window: {row}")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
