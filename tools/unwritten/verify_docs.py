#!/usr/bin/env python3
"""Single-source documentation parity verifier for the Unwritten base.

Asserts that:
  1. All shared summary counts in README.md, docs/nds/FEATURE_CATALOG.md,
     docs/unwritten/reference/DESIGN_PHILOSOPHY.md, and docs/unwritten/reference/README.md match live data/unwritten/base/*.json.
  2. No legacy/stale count strings remain in player-facing or doctrine docs.
  3. All 6 generated guides in docs/unwritten/reference/ exist and are non-empty.
"""
from __future__ import annotations

import json
import re
import struct
import sys
import tempfile
from pathlib import Path

import ndspy.narc
import ndspy.rom

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.unwritten.generate_base_docs import generate_all
from tools.unwritten.base_progression import check_guide_sets, guide_tables, check_learnsets
from tools.unwritten.base_lib import BB2Lookup

DATA = ROOT / 'data' / 'unwritten' / 'base'
COMPILED_BASE_ROM = ROOT / 'build' / 'nds' / 'unwritten_base.nds'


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
    from tools.unwritten.base_preparation import ceilings
    caps_doc = (ROOT / 'docs/unwritten/reference/AT_CAP_TEAM_STRENGTH.md').read_text()
    for ms in curr:
        if ms['trainer_ids']['Normal'] not in (38, 39, 40, 41, 341):
            continue
        label = 'Champion Iris' if ms['trainer_ids']['Normal'] == 341 else 'Unova E4'
        limits = ceilings(ms)
        if f"| {label} | {limits['Normal'][0]} | {limits['Challenge'][0]} |" not in caps_doc:
            errs.append(f'Wrong Edge ceilings for {label}')
        if label == 'Unova E4' and f"Suggested training target of Lv {ms['cap']}" not in caps_doc:
            errs.append('Separate E4 training target from incoming cap')
    if 'can earn EXP from wild battles and trainers up to the active cap' not in caps_doc:
        errs.append('Explain Edge catch-up below cap')

    n_moves = len(moves)
    n_sp = len(sp['species'])
    n_evos = len(sp['evolutions'])
    n_ls = len(ls['learnsets'])
    n_tm = len(ls.get('tm_additions', []))
    n_tm_grants = sum(len(x['add_tms']) for x in ls.get('tm_additions', []))
    n_ext_tm = len(ls.get('ext_tm_additions', []))
    n_ext_grants = sum(len(x['add_tms']) for x in ls.get('ext_tm_additions', []))
    n_egg = len(ls.get('egg_move_additions', []))
    n_prices = len(load('economy_marts.json').get('item_prices', []))
    n_tr = len(unova) + len(johto) + len(routes)
    n_curr = len(curr)
    n_dlg = len(dlg)

    # Live-compute exact compiled Split 0-8 Mart TMs <= ₽10,000 directly from compiled Unwritten base ROM (zero hard-coded fallback!)
    if not COMPILED_BASE_ROM.exists():
        errs.append(f'Missing compiled Unwritten base ROM at {COMPILED_BASE_ROM} — run make rom unwritten-base first.')
        return errs
    _rom_rx = ndspy.rom.NintendoDSRom.fromFile(str(COMPILED_BASE_ROM))
    _lut_rx = BB2Lookup(_rom_rx)
    try:
        dex, _ = guide_tables()
        sets = ndspy.narc.NARC(_rom_rx.getFileByName('a/0/1/8'))
        check_guide_sets(dex, sets)
        check_learnsets(_lut_rx, ndspy.narc.NARC(_rom_rx.getFileByName('a/0/1/6')), sets, ls['learnsets'])
    except (ValueError, KeyError, OSError) as exc:
        errs.append(f'[Progression] {exc}')
    _n282_rx = ndspy.narc.NARC(_rom_rx.files[_rom_rx.filenames.idOf('a/2/8/2')])
    _n024_rx = ndspy.narc.NARC(_rom_rx.files[_rom_rx.filenames.idOf('a/0/2/4')])
    _counts = ndspy.narc.NARC(_rom_rx.getFileByName('a/2/8/3')).files[0]
    _em_all = load('economy_marts.json')
    _s95, _s125 = set(), set()
    for _mc in _em_all['marts']:
        if int(_mc.get('split', 99)) > 8:
            continue
        _midx = int(_mc['mart_id'])
        _iids = [struct.unpack_from('<H', _n282_rx.files[_midx], j)[0] for j in range(0, 2 * _counts[_midx], 2)]
        for xi in _iids:
            xnm = _lut_rx.item_names[xi] if xi < len(_lut_rx.item_names) else ''
            if xnm.startswith('TM') and xnm[2:].isdigit():
                xp = struct.unpack_from('<H', _n024_rx.files[xi], 0)[0] * 10
                if xp <= 10000:
                    tnum = int(xnm[2:])
                    _s125.add(tnum)
                    if tnum <= 95:
                        _s95.add(tnum)
    n_tm95_cheap, n_tm125_cheap = len(_s95), len(_s125)

    expected_tokens = {
        'README.md': [
            '30 NARCs',
            'a/0/0/2',
            'a/0/1/2',
            'a/0/2/4',
            'a/0/6/5',
            'a/1/2/4',
            'a/1/6/3',
            'Starting a New Save (Required)',
            'Choosing Difficulty (New Game)',
            'Law 5f',
            'Law 12b',
            'Law 7a',
            'Law 7b',
            'Law 6a',
            'Law 6b',
            'Law 11b',
            'noItemFlag',
            'Law 11c',
            'Law 9c',
            '438/438',
            '<= Lv 58', 'Victory Road `<= Lv 65`', 'Mt. Silver `<= Lv 70`',
            '881` active seasonal pools',
            '629` active zone-method pairs',
            '133/133` Unova Town-Map tables',
            f'`{n_tm125_cheap}` Split 0–8 Mart TMs `<= ₽10,000`** incl. `{n_tm95_cheap}/95` TM01–TM95',
            f'`{n_prices}` `a/0/2/4` price updates',
            f'`{n_egg}` retyped breedable egg-move lines',
            f'`{n_sp:,}` species/forms',
            f'`{n_moves}` rebalanced moves',
            f'`{n_ls}` bio/anatomy-audited custom level-up learnsets',
            f'`{n_tm}` TM01–TM95 upgrades with `{n_tm_grants}` grants',
            f'`{n_ext_tm}` TML1 TM96–TM199 upgrades with `{n_ext_grants}` grants',
            f'`{n_evos}` evolution adjustments',
            f'`{len(enc)}/{len(enc)}` encounter tables',
            f'`{n_tr:,}/{n_tr:,}` active trainers',
            f'`{len(marts)}` PokéMarts',
            f'`{len(items)}` ground/hidden/Johto items',
            f'`{n_curr}` granular Law 13 curriculum milestones',
            f'`{n_dlg}` Law 13 Gym Guide, Cameo Mega & League briefings',
        ],
        'docs/nds/FEATURE_CATALOG.md': [
            '30 NARCs:',
            'a/0/0/2',
            'a/0/1/2',
            'a/0/2/4',
            'a/0/2/5',
            'a/0/6/5',
            'a/1/2/4',
            'a/1/6/3',
            'a/2/7/3',
            'Hook_Challenge_NoBattleItems',
            'Law 6a',
            'Law 6b',
            '881` active seasonal pools',
            '629` active zone-method pairs',
            '133/133` Unova Town-Map tables',
            'Built-in Nuzlocke Challenge (Vol. I)',
            f'**`{n_tm125_cheap}`** Split 0–8 Mart TMs `<= ₽10,000` incl. `{n_tm95_cheap}/95` TM01–TM95',
            f'**{n_prices}** `a/0/2/4` price updates',
            f'**{n_egg}** retyped breedable egg-move lines',
            f'**{n_moves}** moves',
            f'**{n_sp:,}** species/forms',
            f'**{n_ls}** bio/anatomy-audited custom learnsets',
            f'**{n_tm}** TM01–TM95 compatibility upgrades (`{n_tm_grants}` grants)',
            f'**{n_ext_tm}** TML1 TM96–TM199 upgrades (`{n_ext_grants}` grants',
            f'**{n_evos}** evolution adjustments',
            f'**{len(marts)}** PokéMarts',
            f'**{len(items)}** overworld/hidden/Johto items',
            f'**{len(enc)}/{len(enc)}** encounter tables',
            f'**{n_tr:,}/{n_tr:,}** curated trainers',
            f'**{n_curr}** granular Law 13 curriculum milestones',
            f'**{n_dlg}** Law 13 Gym Guide, Cameo Mega & League briefings',
        ],
        'docs/unwritten/reference/DESIGN_PHILOSOPHY.md': [
            f'**{n_sp:,} species/forms**',
            f'**{n_moves}** rebalanced moves',
            f'**{n_ls}** bio/anatomy-audited custom level-up learnsets',
            f'**{n_tm}** TM01–TM95 compatibility upgrades (`{n_tm_grants}` grants)',
            f'**{n_ext_tm}** extended TML1 TM96–TM199 compatibility upgrades (`{n_ext_grants}` grants',
            f'**{n_evos}** evolution adjustments',
            f'**{n_prices}** `a/0/2/4` price updates',
            f'`{n_egg}` retyped breedable egg-move lines',
            '72 → 74 → 76 → 78 → 80',
            '13→62',
            '66→80→87→90→95',
            'aiFlags = 0x07',
            '508 effective EVs',
            '102/102',
            'Ghetsis → Malamarite',
            'Law 10a (Ecological & Biome Integrity)',
            'Law 11c (Pokédex Visibility',
            'Law 9c (Wild Ecology Level Ceiling',
            'Law 7a (Signature Move Exclusivity',
            'Law 7b (Signature Ability Exclusivity',
            'Law 6a (Zero-Dead-Ability-Pair Parity',
            'Law 6b (Universal Kit Viability Floor',
            'Law 6c (Level-Up Move Purpose)',
            '438/438',
            '<= Lv 58', 'Victory Road `<= Lv 65`', 'Mt. Silver `<= Lv 70`',
            '881` active seasonal pools',
            '629` active zone-method pairs',
            '133/133` Unova Town-Map tables',
            f'`{n_tm125_cheap}` Split 0–8 Mart TMs',
            'Native No Bag Items in Trainer Battles',
            'Three-Tier Difficulty IV, EV & Nature Architecture',
            'TR3D',
            '532',
        ],
        'docs/unwritten/reference/README.md': [
            'Starting a New Save (Required)',
            'Difficulty Modes & Built-In QoL',
            'Progression, Level Caps & Field Unlocks',
            'Super Rod',
            '₽5,000` Ability Capsule',
            '₽1,200` League Ether',
            f'**{n_tm125_cheap}** affordable Story TMs `<= ₽10,000`',
            f'**{n_sp}** rebalanced species and forms',
            f'**{n_moves}** updated moves',
            f'**{n_ls}** custom learnsets',
            f'**{len(enc)}** locations curated',
            f'**{n_tr:,}** active trainers rebuilt',
            f'**{n_curr}** boss counterplay plans',
            f'**{n_dlg}** in-game Gym Guide/Cameo/League briefings',
        ],
        'docs/unwritten/reference/DIFFICULTY_ANATOMY.md': [
            'Locked Design Invariant',
            'Mega Scizor',
            'TR3D',
            '13→62',
            '66→80→87→90→95',
        ],
    }

    forbidden_legacy = [
        'Keep Burgh Mega-free',
        'No enemy Megas until Badge 6+',
        '~494 Species + 85 Learnsets',
        '1,058 Species/Forms + 783 Learnsets',
        '1,062 Species/Forms + 834 Learnsets',
        '1,062 Species/Forms + 837 Learnsets',
        '837 bio/anatomy-audited',
        'Across all `496` base and regional evolution edges',
        '13 Vol. II NARCs',
        '13 NARCs:',
        '14 Vol. II NARCs',
        '14 NARCs:',
        '15 Vol. II NARCs',
        '15 NARCs:',
        '15 NARCs',
        '25 Vol. II NARCs',
        '25 NARCs:',
        '25 NARCs',
        '50 `a/0/2/4` price updates',
        '₽10,000 Ability Capsule',
        'Cap Lv 72–62',
        '72 → 74 → 75 → 76 → 78',
        '72→74→75→76→78',
        '+1..+5',
        '+2..+5',
        '+2…+5',
        'Lv 100 Red',
        'Lv 100** Mt. Silver Red',
        'Challenge +5',
        'Will (80–82)',
        '632` pools',
        '(or Base + Vol. II)',
        'Base + Vol. II →',
        '93.2%',
        'heightened AI flags',
        '510 EVs',
        '62/62',
        'Shadow Triad → Malamarite',
        'different AI flags',
        'higher AI flags',
        'TM124 Misty Terrain',
        'boundless-black2-nuzlocke.xdelta',
        'vol2-on-nuzlocke.xdelta',
        'vol2-with-nuzlocke.xdelta',
        'Layer 2b: Optional Nuzlocke',
        '0 IVs across all 6 stats',
        '0 IV / 0 EV',
    ]

    forbidden_patterns = [
        (re.compile(r'Base\s*\+\s*Vol. II[^\n]*(?:nuzlocke|vol2-on-nuzlocke)', re.I), 'contradicting Base + Vol. II -> Nuzlocke patch order'),
        (re.compile(r'Vol. II\s*(?:→|->)\s*Nuzlocke', re.I), 'contradicting Vol. II -> Nuzlocke patch order'),
        (re.compile(r'Vol. II\b[^\n.]{0,35}\bfirst\b[^\n.]{0,40}\bNuzlocke\b', re.I), 'contradicting Vol. II-first then Nuzlocke prose'),
        (re.compile(r'(?:then|after(?:\s+installing)?)\s+Vol. II\b[^\n.]{0,25}\bthen\s+Nuzlocke\b', re.I), 'contradicting Base, then Vol. II, then Nuzlocke prose'),
        (re.compile(r'Vol. II,\s*then\s+Nuzlocke\b', re.I), 'contradicting Vol. II, then Nuzlocke prose'),
        (re.compile(r'\bNuzlocke(?:\.xdelta|\s+patch)?\s+(?:onto|on\s+top\s+of|after(?:\s+installing)?)\s+(?:your\s+|a\s+|the\s+)?(?:Base\s*\+\s*)?Vol. II\b', re.I), 'contradicting applying Nuzlocke onto/after Vol. II prose'),
        (re.compile(r'vol2-on-nuzlocke\.xdelta[^\n.]{0,40}(?:onto|on\s+top\s+of|to)\s+(?:the\s+|a\s+|your\s+)?(?:plain\s+|Layer\s+1\s+)?(?:Base(?:\s+Enhanced)?|Enhanced\s+ROM|Vol\. II?)\b(?![^\n.]{0,25}Nuzlocke)', re.I), 'contradicting vol2-on-nuzlocke target ROM'),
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
        for pat, desc in forbidden_patterns:
            if pat.search(txt):
                errs.append(f'{rel}: contains {desc}')
    for rel_cap in ('docs/unwritten/reference/MILESTONES_AND_BOSSES.md', 'web/src/lib/features-data.ts', 'web/src/lib/profile-enhancements.ts'):
        fp_cap = ROOT / rel_cap
        if fp_cap.exists():
            txt_cap = fp_cap.read_text(encoding='utf-8')
            for bad_cap in ('+2..+5', '+2…+5', 'Lv 100 Red', 'Lv 100** Mt. Silver Red'):
                if bad_cap in txt_cap:
                    errs.append(f'{rel_cap}: contains stale Challenge cap prose {bad_cap!r} (compiled ROM is +1..+4, max Lv 99 Red)')

    # Independent factual verification directly against compiled Unwritten base ROM + JSON (catches generator-side bugs!)
    def _eff_price(it_nm: str) -> int:
        iid = _lut_rx.item_id(it_nm)
        return struct.unpack_from('<H', _n024_rx.files[iid], 0)[0] * 10

    roxie_cap = next(int(m['cap']) for m in curr if 'roxie' in m['name'].lower())
    skyla_cap = next(int(m['cap']) for m in curr if 'skyla' in m['name'].lower())
    m1_tm_prices = sorted({_eff_price(it) for it in next(m for m in marts if m['mart_id'] == 1)['add_items'] if it.startswith('TM')})
    m5_evo_prices = sorted({
        _eff_price(it) for it in next(m for m in marts if m['mart_id'] == 5)['add_items']
        if not it.startswith('TM') and it not in ('Heart Scale', 'Ability Capsule', 'Red Shard', 'Blue Shard', 'Yellow Shard', 'Green Shard')
    })

    im_path = ROOT / 'docs' / 'unwritten' / 'reference' / 'ITEMS_AND_MARTS.md'
    if im_path.exists():
        im_txt = im_path.read_text(encoding='utf-8')
        factual_im_tokens = [
            f'Before Roxie (Split 1, Cap Lv {roxie_cap})',
            f'Before Skyla (Split 5, Cap Lv {skyla_cap})',
            f'₽{_eff_price("Poké Ball"):,}–₽{_eff_price("Poké Ball") * 2:,}',
            f'`₽{_eff_price("Repel")}` Repels',
            f'₽{m1_tm_prices[0]:,}',
            f'₽{m5_evo_prices[0]:,}–₽{m5_evo_prices[-1]:,}',
            '| **Linking Cord** |',
            'Alolan Sandshrew→Alolan Sandslash',
            'Hisuian Growlithe→Hisuian Arcanine',
            'Petilil→Hisuian Lilligant',
            'Scyther→Scizor [S4]',
        ]
        for tok in factual_im_tokens:
            if tok not in im_txt:
                errs.append(f'docs/unwritten/reference/ITEMS_AND_MARTS.md: factual ROM/JSON check failed — missing {tok!r}')
        for stale in ('Cap Lv 15', 'Cap Lv 45', '₽3,000–₽5,000', 'max ~20 wild encounters'):
            if stale in im_txt:
                errs.append(f'docs/unwritten/reference/ITEMS_AND_MARTS.md: factual error — stale string {stale!r}')

    mb_path = ROOT / 'docs' / 'unwritten' / 'reference' / 'MILESTONES_AND_BOSSES.md'
    if mb_path.exists():
        mb_txt = mb_path.read_text(encoding='utf-8')
        if 'Native No Bag Items in Trainer Battles' not in mb_txt:
            errs.append('docs/unwritten/reference/MILESTONES_AND_BOSSES.md: missing Challenge Mode Native No Bag Items documentation')
        if 'Grimsley' in mb_txt and 'Pursuit' in mb_txt.split('## 3. Law 13')[0]:
            errs.append('docs/unwritten/reference/MILESTONES_AND_BOSSES.md: Plaza Statue briefing still references phantom Pursuit')

    # Byte-for-byte parity check: regenerate all 6 docs/unwritten/reference/*.md into a temp dir and diff!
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
            committed = ROOT / 'docs' / 'unwritten' / 'reference' / guide_name
            generated = tmp_out / guide_name
            if not committed.exists():
                errs.append(f'docs/unwritten/reference/{guide_name}: missing')
            elif committed.read_bytes() != generated.read_bytes():
                errs.append(f'docs/unwritten/reference/{guide_name}: byte-for-byte drift vs tools/unwritten/generate_base_docs.py (regenerate guides!)')

    # Permanent Guide Dossier Level Parity Gate: every CHAPTER_STORY_DOSSIERS badge Lv NN must match live trainer max level!
    from tools.guide import guide_content as _gc_v
    _all_tr_v = {int(t['id']): t for t in (unova + johto + routes)}
    for _ch_v, _ds_v in _gc_v.CHAPTER_STORY_DOSSIERS.items():
        for _d_v in _ds_v:
            _tids_v = [int(x) for x in _d_v.get('trainer_ids', [])]
            if not _tids_v:
                continue
            _real_mx = max((max(p['level'] for p in _all_tr_v[tid]['pokemon']) for tid in _tids_v if tid in _all_tr_v), default=0)
            for _mv in re.finditer(r'Lv\.?\s*(\d+)(?:\s*[–-]\s*(\d+))?', str(_d_v.get('badge', ''))):
                _hi_v = int(_mv.group(2) or _mv.group(1))
                if _hi_v != _real_mx:
                    errs.append(f"tools/guide/guide_content.py: dossier {_d_v['title']!r} badge {_d_v['badge']!r} says Lv {_hi_v} != actual trainer max Lv {_real_mx}!")

    # Permanent Guide Heart Scale Price & Fishing Odds Weight Guards
    for _gfile in ('tools/guide/guide_content.py', 'tools/guide/build_full_guide.py', 'tools/guide/build_strategy_guide.py'):
        _gp = ROOT / _gfile
        if _gp.is_file():
            _gtxt = _gp.read_text(encoding='utf-8')
            if re.search(r'₽100\s+Heart\s+Scale|Heart\s+Scales?\s*(?:\(₽100\)|cost\s+only\s+₽100|are\s+now\s+just\s+₽100|₽100)', _gtxt, re.I):
                errs.append(f'{_gfile}: stale ₽100 Heart Scale prose (actual ROM price is ₽1,000)!')
    _bfg_txt = (ROOT / 'tools/guide/build_full_guide.py').read_text(encoding='utf-8')
    if "'super_rod':        [40, 40, 15, 4, 1]" not in _bfg_txt or "'rippling_rod':     [40, 40, 15, 4, 1]" not in _bfg_txt:
        errs.append("tools/guide/build_full_guide.py: SLOT_WEIGHTS super_rod/rippling_rod must use Gen 5 fishing weights [40, 40, 15, 4, 1]!")

    # Permanent Stale Johto Level & Extended-Class (+256) Mislabel Guard
    for _chk_doc in ('docs/unwritten/reference/DESIGN_PHILOSOPHY.md', 'docs/unwritten/reference/MILESTONES_AND_BOSSES.md'):
        _cp = ROOT / _chk_doc
        if _cp.is_file():
            _ct = _cp.read_text(encoding='utf-8')
            for _bad_tok in ('Victory Road (82–84)', 'Victory Road `82–84`', 'Kimono Girls (83–88)', 'Kimono Girls `83–88`', 'AZ (86–88)', 'AZ `86–88`', 'Fantina Grunt', 'Maylene Grunt', 'Juan Al'):
                if _bad_tok in _ct:
                    errs.append(f'{_chk_doc}: contains stale/mislabelled string {_bad_tok!r}!')

    from tools.guide.campaign_facts import validate_snapshot
    try:
        validate_snapshot(ROOT / 'data/guide/guide_assets.zip', {t['id']: t for t in unova + johto + routes}, enc)
    except (ValueError, OSError) as exc:
        errs.append(str(exc))

    # Permanent PWA web/public/data/dex.*.json Freshness Gate vs Compiled Unwritten base ROM
    _rx_rom_p = ROOT / 'build' / 'nds' / 'unwritten_base.nds'
    _dex_jsons = sorted((ROOT / 'web' / 'public' / 'data').glob('dex.*.json'))
    if _rx_rom_p.is_file() and _dex_jsons:
        try:
            import ndspy.narc as _narc_v, ndspy.rom as _rom_v
            from tools.unwritten.base_lib import BB2Lookup as _LutV, read_personal as _rpV
            _r_v = _rom_v.NintendoDSRom.fromFile(str(_rx_rom_p))
            _lut_v = _LutV(_r_v)
            _n016_v = _narc_v.NARC(_r_v.getFileByName('a/0/1/6'))
            _dex_data = json.loads(_dex_jsons[-1].read_text(encoding='utf-8'))
            _stale_pwa = []
            for _row in (_dex_data if isinstance(_dex_data, list) else _dex_data.values()):
                if not isinstance(_row, dict):
                    continue
                _personal_index_v = _row.get('pidx') or _row.get('id')
                _ty_v = _row.get('types') or _row.get('t')
                if isinstance(_personal_index_v, int) and 0 < _personal_index_v < len(_n016_v.files) and isinstance(_ty_v, list) and _ty_v:
                    _pr_v = _rpV(bytes(_n016_v.files[_personal_index_v]))
                    _exp_ty = [_pr_v['type1']] if _pr_v['type1'] == _pr_v['type2'] else [_pr_v['type1'], _pr_v['type2']]
                    if _ty_v != _exp_ty:
                        _stale_pwa.append((_row.get('name', _personal_index_v), _ty_v, _exp_ty))
            if _stale_pwa:
                errs.append(f"PWA {_dex_jsons[-1].name} is stale vs compiled Unwritten base ROM ({len(_stale_pwa)} type mismatches, e.g. {_stale_pwa[:3]}); rebuild with tools/guide/build_full_guide.py!")
            # Permanent PWA core.*.json ABILITIES_DB & ITEMS_DB PokéMart Completeness Gate
            _core_jsons = sorted((ROOT / 'web' / 'public' / 'data').glob('core.*.json'))
            if _core_jsons:
                _core_data = json.loads(_core_jsons[-1].read_text(encoding='utf-8'))
                _ab_db = _core_data.get('ABILITIES_DB', {})
                if '' in _ab_db:
                    errs.append(f"PWA {_core_jsons[-1].name} ABILITIES_DB contains empty '' key (ability ID 0 leak)!")
                _items_db = _core_data.get('ITEMS_DB', {})
                import struct as _st_v
                from tools.guide.build_full_guide import MART_LABELS as _ML_V
                from tools.unwritten.base_lib import norm_key as _nk_v
                _n282_v = _narc_v.NARC(_r_v.getFileByName('a/2/8/2'))
                _n283_v = _narc_v.NARC(_r_v.getFileByName('a/2/8/3'))
                _mcounts_v = list(_n283_v.files[0]) if _n283_v.files else []
                _missing_mart_src = []
                for _mid_v in sorted(_ML_V.keys()):
                    if _mid_v >= len(_n282_v.files):
                        continue
                    _mraw = bytes(_n282_v.files[_mid_v])
                    _mcnt = _mcounts_v[_mid_v] if _mid_v < len(_mcounts_v) else (len(_mraw) // 2)
                    for _j_v in range(min(_mcnt, len(_mraw) // 2)):
                        _iid_v = _st_v.unpack_from('<H', _mraw, _j_v * 2)[0]
                        if 0 < _iid_v < len(_lut_v.item_names):
                            _inm_v = (_lut_v.item_names[_iid_v] or '').strip()
                            if _inm_v and not _inm_v.startswith('-'):
                                _ik_v = _nk_v(_inm_v)
                                _rec_v = _items_db.get(_ik_v)
                                if not _rec_v or not _rec_v[4]:
                                    _missing_mart_src.append((_inm_v, _mid_v))
                if _missing_mart_src:
                    errs.append(f"PWA {_core_jsons[-1].name} ITEMS_DB has {len(_missing_mart_src)} mart-sold item(s) with empty sources (e.g. {_missing_mart_src[:5]})!")
            # Permanent PWA tr_mons.*.json Inline Challenge Boss Parity Gate vs Compiled a/0/9/2
            _trm_jsons = sorted((ROOT / 'web' / 'public' / 'data').glob('tr_mons.*.json'))
            if _trm_jsons:
                _trm_data = json.loads(_trm_jsons[-1].read_text(encoding='utf-8'))
                _n092_v = _narc_v.NARC(_r_v.getFileByName('a/0/9/2'))
                _chal_mismatches = []
                for _tb_v in unova + johto:
                    _ch_v = _tb_v.get('challenge')
                    if not (_ch_v and _ch_v.get('party_id') and _ch_v.get('sets')):
                        continue
                    _cpid_v = int(_ch_v['party_id'])
                    if _cpid_v >= len(_n092_v.files):
                        continue
                    _praw_v = bytes(_n092_v.files[_cpid_v])
                    _n_slots_v = len(_tb_v['pokemon'])
                    for _si_v in range(_n_slots_v):
                        _tmk_v = f'{_cpid_v}:{_si_v}'
                        _tm_rec = _trm_data.get(_tmk_v)
                        if not _tm_rec:
                            _chal_mismatches.append(f'{_tmk_v} missing from {_trm_jsons[-1].name}')
                            continue
                        # Each a/0/9/2 slot (flag 3: item+moves) is 18 bytes: u8 ivs, u8 ab_g, u16 lv, u16 sp, u16 fm, u16 item, 4*u16 moves
                        if (_si_v + 1) * 18 <= len(_praw_v):
                            _rom_lv = _st_v.unpack_from('<H', _praw_v, _si_v * 18 + 2)[0]
                            _rom_it = _st_v.unpack_from('<H', _praw_v, _si_v * 18 + 8)[0]
                            _rom_mvs = [m for m in _st_v.unpack_from('<4H', _praw_v, _si_v * 18 + 10) if m > 0]
                            if int(_tm_rec.get('lv', -1)) != _rom_lv:
                                _chal_mismatches.append(f'{_tmk_v} lv={_tm_rec.get("lv")} != ROM {_rom_lv}')
                            _exp_it_nm = (_lut_v.item_names[_rom_it] if 0 < _rom_it < len(_lut_v.item_names) else '').strip()
                            if (_tm_rec.get('it') or '').strip() != _exp_it_nm:
                                _chal_mismatches.append(f'{_tmk_v} item={_tm_rec.get("it")!r} != ROM {_exp_it_nm!r}')
                            if [int(x) for x in (_tm_rec.get('mvs') or [])] != _rom_mvs:
                                _chal_mismatches.append(f'{_tmk_v} moves={_tm_rec.get("mvs")} != ROM {_rom_mvs}')
                if _chal_mismatches:
                    errs.append(f"PWA {_trm_jsons[-1].name} inline Challenge boss parity failed ({len(_chal_mismatches)} mismatches, e.g. {_chal_mismatches[:5]})!")
        except Exception as _exc_v:
            errs.append(f'PWA freshness check error: {_exc_v}')
    return errs


def main():
    import argparse

    argparse.ArgumentParser(description=__doc__).parse_args()
    errs = verify_docs()
    if errs:
        print(f'[FAIL] {len(errs)} documentation parity violation(s):')
        for e in errs:
            print('  -', e)
        sys.exit(1)
    print('[PASS] Single-source documentation parity verified across README.md, FEATURE_CATALOG.md, DESIGN_PHILOSOPHY.md & all 6 docs/unwritten/reference/ guides!')


if __name__ == '__main__':
    main()
