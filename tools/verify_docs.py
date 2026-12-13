#!/usr/bin/env python3
"""Single-source documentation parity verifier for Boundless Black 2 Redux.

Asserts that:
  1. All shared summary counts in README.md, docs/FEATURE_CATALOG.md,
     docs/REDUX_PHILOSOPHY.md, and docs/redux/README.md match live data/redux/*.json.
  2. No legacy/stale count strings remain in player-facing or doctrine docs.
  3. All 6 generated guides in docs/redux/ exist and are non-empty.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from tools.generate_redux_docs import generate_all

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data' / 'redux'


def load(name: str) -> dict:
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def verify_docs() -> list[str]:
    errs: list[str] = []
    moves = load('balance_moves.json')['moves']
    sp = load('balance_species.json')
    ls = load('balance_learnsets.json')
    marts = load('economy_marts.json')['marts']
    items = load('economy_items.json')['items']
    enc = load('encounters.json')['locations']
    unova = load('trainers_unova.json')['trainers']
    johto = load('trainers_johto.json')['trainers']
    routes = load('trainers_routes.json')['trainers']
    curr = load('curriculum.json')['milestones']
    dlg = load('dialogue_hints.json')['hints']

    n_moves = len(moves)
    n_sp = len(sp['species'])
    n_evos = len(sp['evolutions'])
    n_ls = len(ls['learnsets'])
    n_tm = len(ls.get('tm_additions', []))
    n_tm_grants = sum(len(x['add_tms']) for x in ls.get('tm_additions', []))
    n_ext_tm = len(ls.get('ext_tm_additions', []))
    n_ext_grants = sum(len(x['add_tms']) for x in ls.get('ext_tm_additions', []))
    n_tr = len(unova) + len(johto) + len(routes)
    n_curr = len(curr)
    n_dlg = len(dlg)

    expected_tokens = {
        'Makefile': [
            'Verify all 15 Redux NARCs',
        ],
        'README.md': [
            '15 NARCs',
            f'`{n_sp:,}` species/forms',
            f'`{n_moves}` moves',
            f'`{n_ls}` bio/anatomy-audited custom level-up learnsets',
            f'`{n_tm}` TM01–TM95 upgrades with `{n_tm_grants}` grants',
            f'`{n_ext_tm}` TML1 TM96–TM125 upgrades with `{n_ext_grants}` grants',
            f'`{n_evos}` smoothed evolutions',
            f'`{len(enc)}/{len(enc)}` encounter tables',
            f'`{n_tr:,}/{n_tr:,}` active trainers',
            f'`{len(marts)}` PokéMarts',
            f'`{len(items)}` ground/hidden/Johto items',
            f'`{n_curr}` granular Law 2 curriculum milestones',
            f'`{n_dlg}` Law 2 Gym Guide & League briefings',
        ],
        'docs/FEATURE_CATALOG.md': [
            '15 NARCs:',
            'a/0/2/5',
            'a/2/7/3',
            f'**{n_moves}** moves',
            f'**{n_sp:,}** species/forms',
            f'**{n_ls}** bio/anatomy-audited custom learnsets',
            f'**{n_tm}** TM01–TM95 compatibility upgrades (`{n_tm_grants}` grants)',
            f'**{n_ext_tm}** TML1 TM96–TM125 upgrades (`{n_ext_grants}` grants',
            f'**{n_evos}** smoothed evolutions',
            f'**{len(marts)}** PokéMarts',
            f'**{len(items)}** overworld/hidden/Johto items',
            f'**{len(enc)}/{len(enc)}** encounter tables',
            f'**{n_tr:,}/{n_tr:,}** active trainers',
            f'**{n_curr}** granular Law 2 curriculum milestones',
            f'**{n_dlg}** Law 2 Gym Guide & League briefings',
        ],
        'docs/REDUX_PHILOSOPHY.md': [
            f'**{n_sp:,} species/forms**',
            f'**{n_moves}** rebalanced moves',
            f'**{n_ls}** bio/anatomy-audited custom level-up learnsets',
            f'**{n_tm}** TM01–TM95 compatibility upgrades (`{n_tm_grants}` grants)',
            f'**{n_ext_tm}** extended TML1 TM96–TM125 compatibility upgrades (`{n_ext_grants}` grants',
            f'**{n_evos}** smoothed late evolutions',
            'aiFlags = 0x07',
            '508 effective EVs',
            '102/102',
            'Ghetsis → Malamarite',
            'Law 8n (Ecological & Biome Integrity)',
            '532',
        ],
        'docs/redux/README.md': [
            f'**{n_sp} Rebalanced Pokémon & Forms**',
            f'**{n_moves} Rebalanced Moves, {n_ls} Custom Level-Up Learnsets, {n_tm} TM01–TM95 Additions ({n_tm_grants} grants) & {n_ext_tm} TML1 TM96–TM125 Additions ({n_ext_grants} grants)**',
            f'`{len(enc)} / {len(enc)}` tables',
            f'`{n_tr:,} / {n_tr:,}` active trainers',
            f'**{n_curr} granular Law 2 counterplay milestones**',
            f'**{n_dlg} in-game Law 2 Gym Guide & League briefings**',
        ],
    }

    forbidden_legacy = [
        '~494 Species + 85 Learnsets',
        'Across all `496` base and regional evolution edges',
        '13 Redux NARCs',
        '13 NARCs:',
        '14 Redux NARCs',
        '14 NARCs:',
        'heightened AI flags',
        '510 EVs',
        '62/62',
        'Shadow Triad → Malamarite',
        'different AI flags',
        'higher AI flags',
    ]

    for rel, tokens in expected_tokens.items():
        fp = ROOT / rel
        if not fp.exists():
            errs.append(f'Missing doc file: {rel}')
            continue
        txt = fp.read_text(encoding='utf-8')
        for tok in tokens:
            if tok not in txt:
                errs.append(f'{rel}: missing expected single-source token {tok!r}')
        for bad in forbidden_legacy:
            if bad in txt:
                errs.append(f'{rel}: contains stale legacy string {bad!r}')

    # Byte-for-byte parity check: regenerate all 6 docs/redux/*.md into a temp dir and diff!
    with tempfile.TemporaryDirectory() as td:
        tmp_out = Path(td)
        generate_all(tmp_out)
        for guide_name in (
            'README.md',
            'POKEMON_CHANGES.md',
            'MOVE_AND_LEARNSET_CHANGES.md',
            'WILD_ENCOUNTERS.md',
            'ITEMS_AND_MARTS.md',
            'MILESTONES_AND_BOSSES.md',
        ):
            committed = ROOT / 'docs' / 'redux' / guide_name
            generated = tmp_out / guide_name
            if not committed.exists():
                errs.append(f'docs/redux/{guide_name}: missing')
            elif committed.read_bytes() != generated.read_bytes():
                errs.append(f'docs/redux/{guide_name}: byte-for-byte drift vs tools/generate_redux_docs.py (regenerate guides!)')

    return errs


def main():
    errs = verify_docs()
    if errs:
        print(f'[FAIL] {len(errs)} documentation parity violation(s):')
        for e in errs:
            print('  -', e)
        sys.exit(1)
    print('[PASS] Single-source documentation parity verified across README.md, FEATURE_CATALOG.md, REDUX_PHILOSOPHY.md & all 6 docs/redux/ guides!')


if __name__ == '__main__':
    main()
