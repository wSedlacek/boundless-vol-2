#!/usr/bin/env python3
"""Generate complete player-facing Markdown documentation under docs/unwritten/reference/
directly from Vol. I ROM + Definitive Moves + data/unwritten/base/*.json (single source of truth)."""
from __future__ import annotations

import json
import struct
import sys
from collections import Counter
from pathlib import Path

import ndspy.narc
import ndspy.rom

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.scripts.ingest_nds_roms import ENC_SLOTS, TYPES
from tools.species_ids import SpeciesIds
from tools.unwritten.base_lib import (
    BASE_ENHANCED_ROM,
    VOL2_DATA_DIR,
    BB2Lookup,
    decode_evo_target,
    evolution_spec_label,
    personal_index_for,
    law8z_kit_for_learnset,
    law8z_mega_battle_context,
    norm_key,
    patch_encounter_file,
    patch_learnset_detailed,
    read_move,
    read_personal,
    write_move,
    write_personal,
)

OUT_DIR = ROOT / 'docs' / 'unwritten' / 'reference'
CAT_NAMES = {0: 'Status', 1: 'Phys', 2: 'Spec'}


def load_json(name: str):
    with open(ROOT / VOL2_DATA_DIR / name, 'r', encoding='utf-8') as f:
        return json.load(f)


def fmt_type(t1: int, t2: int) -> str:
    return TYPES[t1] if t1 == t2 else f'{TYPES[t1]}/{TYPES[t2]}'


def generate_all(out_dir: Path = OUT_DIR) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    from tools.unwritten.base_definitive_moves import load_vol2_base_rom
    rom = load_vol2_base_rom(str(ROOT / BASE_ENHANCED_ROM))
    lut = BB2Lookup(rom)

    n016_base = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    n016_vol2 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    n018_base = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/8')])
    n019_base = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/9')])
    n021_base = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/1')])
    n021_vol2 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/1')])
    n024_base = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/4')])
    n024_vol2 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/4')])
    n127_base = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/1/2/7')])
    mart_counts = ndspy.narc.NARC(rom.getFileByName('a/2/8/3')).files[0]
    n282_base = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/2/8/2')])
    n065_base = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/6/5')])

    moves_cfg = load_json('balance_moves.json')
    sp_cfg = load_json('balance_species.json')
    ls_cfg = load_json('balance_learnsets.json')
    enc_cfg = load_json('encounters.json')
    marts_cfg = load_json('economy_marts.json')
    items_cfg = load_json('economy_items.json')
    unova_cfg = load_json('trainers_unova.json')
    johto_cfg = load_json('trainers_johto.json')
    routes_cfg = load_json('trainers_routes.json')
    dlg_cfg = load_json('dialogue_hints.json')
    curr_cfg = load_json('curriculum.json')

    # Apply moves, species & item prices in memory for exact before/after diffs
    for m in moves_cfg['moves']:
        mid = lut.move_id(m['move'])
        n021_vol2.files[mid] = write_move(bytes(n021_vol2.files[mid]), m, lut)

    for s in sp_cfg['species']:
        rom_species = lut.rom_species(s['species'])
        fm = int(s.get('form', 0))
        personal_index = personal_index_for(n016_vol2, rom_species, fm)
        n016_vol2.files[personal_index] = write_personal(bytes(n016_vol2.files[personal_index]), s, lut)

    for ov in marts_cfg.get('item_prices', []):
        iid = lut.item_id(ov['item'])
        buf = bytearray(n024_vol2.files[iid])
        struct.pack_into('<H', buf, 0, int(ov['price']) // 10)
        n024_vol2.files[iid] = bytes(buf)

    # Load canonical vanilla base-game baseline (Gen 1–5 -> Vanilla Black 2; Gen 6–9 -> Native-Gen Official Base Game)
    _van_path = ROOT / 'research' / 'snapshots' / 'vanilla_base_baseline.json'
    _van_db = json.loads(_van_path.read_text(encoding='utf-8')) if _van_path.is_file() else {'species': {}, 'moves': {}}
    _van_sp = _van_db.get('species', {})
    _van_mv = _van_db.get('moves', {})
    _TYPE_IDX = {t: i for i, t in enumerate(TYPES)}
    species_ids = SpeciesIds.load()

    def _van_personal(rom_species: int, fm: int, fallback: dict) -> tuple[dict, str]:
        rec = _van_sp.get(f'{species_ids.to_national_dex(rom_species)}:{fm}')
        if not rec:
            return fallback, ('Black 2' if rom_species <= 649 and fm == 0 else 'Base Game')
        return {
            'hp': rec['hp'], 'atk': rec['atk'], 'def': rec['def'],
            'spa': rec['spa'], 'spd': rec['spd'], 'spe': rec['spe'], 'bst': rec['bst'],
            'type1': _TYPE_IDX.get(rec['type1'], fallback['type1']),
            'type2': _TYPE_IDX.get(rec['type2'], fallback['type2']),
        }, rec.get('base_game', 'Black 2')

    # =========================================================================
    # 1. POKEMON_CHANGES.md
    # =========================================================================
    retype_rows = []
    nerf_rows = []
    all_sp_rows = []
    for s in sp_cfg['species']:
        rom_species = lut.rom_species(s['species'])
        fm = int(s.get('form', 0))
        personal_index = personal_index_for(n016_base, rom_species, fm)
        b_bb2 = read_personal(bytes(n016_base.files[personal_index]))
        b, b_game = _van_personal(rom_species, fm, b_bb2)
        r = read_personal(bytes(n016_vol2.files[personal_index]))
        nm = lut.species_names[rom_species] + (f' (Form {fm})' if fm else '')
        bt, rt = fmt_type(b['type1'], b['type2']), fmt_type(r['type1'], r['type2'])
        dbst = r['bst'] - b['bst']
        a1 = lut.ability_names[r['ability1']]
        a2 = lut.ability_names[r['ability2']]
        ah = lut.ability_names[r['ability_hidden']]
        ab_str = f'{a1} / {a2}' if a2 and a2 != a1 and a2 != '--' else a1
        if ah and ah != '--':
            ab_str += f' *(HA: {ah})*'
        stats_str = f"{r['hp']}/{r['atk']}/{r['def']}/{r['spa']}/{r['spd']}/{r['spe']}"
        all_sp_rows.append((rom_species, fm, nm, bt, rt, b['bst'], r['bst'], dbst, stats_str, ab_str, b_game))
        if fm == 0 and {b['type1'], b['type2']} != {r['type1'], r['type2']}:
            retype_rows.append((rom_species, nm, f'{bt} ({b_game})', rt, r['bst'], ab_str, s.get('note', '')))
        if dbst < 0:
            nerf_rows.append((rom_species, fm, nm, b['bst'], r['bst'], dbst, stats_str, s.get('note', '')))

    all_sp_rows.sort(key=lambda x: (x[0], x[1]))
    retype_rows.sort(key=lambda x: x[0])
    nerf_rows.sort(key=lambda x: (x[5], x[0]))

    # Compute exact live FE non-legendary BST distribution directly from compiled personal data
    fe_base_bsts, fe_vol2_bsts = [], []
    for rom_species in range(1, min(len(lut.species_names), len(n016_vol2.files))):
        if 650 <= rom_species <= 699 or not lut.species_names[rom_species] or lut.species_names[rom_species].startswith('-'):
            continue
        ef = n019_base.files[rom_species] if rom_species < len(n019_base.files) else b''
        has_evo = any(struct.unpack_from('<HHH', ef, o)[0] != 0 and struct.unpack_from('<HHH', ef, o)[2] != 0 for o in range(0, len(ef) - 5, 6))
        if has_evo:
            continue
        pb = read_personal(bytes(n016_base.files[rom_species]))
        pr = read_personal(bytes(n016_vol2.files[rom_species]))
        if pb['bst'] >= 570:
            continue
        fe_base_bsts.append(pb['bst'])
        fe_vol2_bsts.append(pr['bst'])
    fe_base_bsts.sort()
    fe_vol2_bsts.sort()
    fe_avg = sum(fe_vol2_bsts) / len(fe_vol2_bsts) if fe_vol2_bsts else 0.0
    fe_med = fe_vol2_bsts[len(fe_vol2_bsts) // 2] if fe_vol2_bsts else 0
    fe_p10_b = fe_base_bsts[len(fe_base_bsts) // 10] if fe_base_bsts else 0
    fe_p10_r = fe_vol2_bsts[len(fe_vol2_bsts) // 10] if fe_vol2_bsts else 0

    pk_lines = [
        '# Boundless Black 2 Vol. II — Pokémon, Retype & Evolution Changes',
        '',
        f'> Auto-generated from `data/unwritten/base/balance_species.json` ({len(sp_cfg["species"])} species/forms, {len(retype_rows)} audited base-species retypes, {len(nerf_rows)} surgical outlier trims, {len(sp_cfg["evolutions"])} evolution adjustments).',
        '',
        '## Highlights',
        '- **Zero Dud Slot 1/2 Abilities From Lv 5:** Every playable non-legendary Pokémon, all **27 starter lines**, **389 non-starter pre-evolutions**, **all 24 regional pre-evolutions**, and **102 regional/alternate/mid-battle forms** roll meaningful, build-defining abilities in Slots 1 & 2.',
        f'- **Cascade-White-2-Scale Viability Floor:** Fully-evolved non-legendaries (`n={len(fe_vol2_bsts)}`) average **`{fe_avg:.1f}` BST** (`{fe_med}` median; bottom 10th percentile lifted from `{fe_p10_b} → {fe_p10_r}`) while preserving pseudo-legendary and Legendary prestige.',
        '- **100% 3-Pillar Audited Retypes:** Every retype combines authentic lore/biology, competitive/defensive value, and native level-up STAB moves in `a/0/1/8` (`0` fake-STAB retypes).',
        '',
        f'## 1. Audited Retypes ({len(retype_rows)} Base Species)',
        '',
        '| # | Pokémon | Vanilla Type | Vol. II Type | BST | Vol. II Abilities | Design Rationale |',
        '|---:|---|---|---|---:|---|---|',
    ]
    for rom_species, nm, bt, rt, bst, ab_str, note in retype_rows:
        pk_lines.append(f'| {rom_species} | **{nm}** | {bt} | **{rt}** | {bst} | {ab_str} | {note} |')

    pk_lines += [
        '',
        f'## 2. Surgical Gen 8–9 Outlier Trims ({len(nerf_rows)} Species/Forms)',
        '',
        '| Pokémon | Old BST | New BST | ΔBST | New Stats (HP/Atk/Def/SpA/SpD/Spe) | Rationale |',
        '|---|---:|---:|---:|---|---|',
    ]
    for _rom_species, _fm, nm, bbst, rbst, dbst, st, note in nerf_rows:
        pk_lines.append(f'| **{nm}** | {bbst} | **{rbst}** | {dbst:+d} | `{st}` | {note} |')

    pk_lines += [
        '',
        f'## 3. Evolution Adjustments ({len(sp_cfg["evolutions"])})',
        '',
        '| Pokémon | Target | New Condition | Note |',
        '|---|---|---:|---|',
    ]
    for e in sp_cfg['evolutions']:
        pk_lines.append(f"| **{e['species']}** | {e.get('target', '—')} | **{evolution_spec_label(e)}** | {e.get('note', '')} |")

    pk_lines += [
        '',
        f'## 4. Complete Rebalanced Species & Forms Index ({len(all_sp_rows)} Entries — vs Vanilla Black 2 / Native-Gen Base)',
        '',
        '| # | Pokémon | Baseline | Type | BST (Δ) | Stats (HP/Atk/Def/SpA/SpD/Spe) | Abilities |',
        '|---:|---|---|---|---:|---|---|',
    ]
    for rom_species, _fm, nm, bt, rt, bbst, rbst, dbst, st, ab_str, b_game in all_sp_rows:
        t_disp = f'**{rt}** *(was {bt})*' if bt != rt else rt
        d_disp = f'{rbst} ({dbst:+d})' if dbst != 0 else f'{rbst}'
        pk_lines.append(f'| {rom_species} | {nm} | {b_game} | {t_disp} | {d_disp} | `{st}` | {ab_str} |')

    (out_dir / 'POKEMON_CHANGES.md').write_text('\n'.join(pk_lines) + '\n', encoding='utf-8')

    # =========================================================================
    # 2. MOVE_AND_LEARNSET_CHANGES.md
    # =========================================================================
    buff_mv_rows, trim_mv_rows = [], []
    for m in moves_cfg['moves']:
        mid = lut.move_id(m['move'])
        b_bb2 = read_move(bytes(n021_base.files[mid]))
        vm = _van_mv.get(norm_key(m['move']))
        b = {
            'power': vm['power'], 'accuracy': vm['accuracy'], 'pp': vm['pp'],
            'effect_chance': b_bb2['effect_chance'],
        } if vm else b_bb2
        r = read_move(bytes(n021_vol2.files[mid]))
        is_trim = (
            r['power'] < b['power']
            or (0 < r['accuracy'] < b['accuracy'])
            or r['pp'] < b['pp']
            or (r['effect_chance'] < b['effect_chance'])
        )
        row = (
            m['move'], TYPES[r['type']], CAT_NAMES.get(r['category'], '?'),
            f"{b['power']} → **{r['power']}**" if b['power'] != r['power'] else str(r['power']),
            f"{b['accuracy']} → **{r['accuracy']}**" if b['accuracy'] != r['accuracy'] else ('—' if r['accuracy'] in (0, 101) else str(r['accuracy'])),
            f"{b['pp']} → **{r['pp']}**" if b['pp'] != r['pp'] else str(r['pp']),
            m.get('note', ''),
        )
        (trim_mv_rows if is_trim else buff_mv_rows).append(row)

    egg_adds = ls_cfg.get('egg_move_additions', [])
    mv_lines = [
        '# Boundless Black 2 Vol. II — Move, Level-Up Learnset & TM Compatibility Changes',
        '',
        f'> Auto-generated from `data/unwritten/base/balance_moves.json` ({len(moves_cfg["moves"])} moves) and `data/unwritten/base/balance_learnsets.json` ({len(ls_cfg["learnsets"])} custom level-up learnsets, {len(ls_cfg.get("tm_additions", []))} TM01–TM95 compatibility additions, {len(ls_cfg.get("ext_tm_additions", []))} TML1 TM96–TM199 compatibility additions, {len(egg_adds)} retyped breedable egg-move lines in `a/1/2/4`).',
        '> **Technician Note (`<= 60 BP`):** Because `Aerial Ace` is buffed to **70 BP** and `Pounce` to **65 BP**, both moves intentionally rise above Technician\'s `<= 60 BP` threshold—so Burgh\'s `Mega Scizor` receives Technician boosts strictly on `Bullet Punch` and `Dual Wingbeat`.',
        f'> **Egg Moves & Breeding (`a/1/2/4`):** All **{len(egg_adds)}** Vol. II-retyped breedable families receive matching STAB egg moves in `a/1/2/4`; mid-game **`Ditto` (`5%`)** is catchable in Split 5 **Chargestone Cave B2F (`enc_22`)**, while BW2\'s Route 3 Day Care unlocks in the Postgame.',
        '',
        f'## 1. Move Buffs & Modernizations ({len(buff_mv_rows)})',
        '',
        '| Move | Type | Cat | Power | Acc | PP | Notes |',
        '|---|---|---|---:|---:|---:|---|',
    ]
    for r in sorted(buff_mv_rows, key=lambda x: x[0]):
        mv_lines.append(f'| **{r[0]}** | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} |')

    mv_lines += [
        '',
        f'## 2. Champions 2026 Nerfs & Tactical PP Discipline ({len(trim_mv_rows)})',
        '',
        '| Move | Type | Cat | Power | Acc | PP | Notes |',
        '|---|---|---|---:|---:|---:|---|',
    ]
    for r in sorted(trim_mv_rows, key=lambda x: x[0]):
        mv_lines.append(f'| **{r[0]}** | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} |')

    mv_lines += [
        '',
        f'## 3. Custom Level-Up Learnset Additions ({len(ls_cfg["learnsets"])} Pokémon/Forms)',
        '',
        '| Pokémon | Added Level-Up Moves | Trimmed Filler (25-Move Cap) | Rationale |',
        '|---|---|---|---|',
    ]
    mega_ovrs = sp_cfg.get('mega_overrides', [])
    law8z_battle_ctx = law8z_mega_battle_context(n016_vol2, n065_base, lut, mega_ovrs, n016_base=n016_base)
    for ls in sorted(ls_cfg['learnsets'], key=lambda x: (lut.rom_species(x['species']), int(x.get('form', 0)))):
        rom_species = lut.rom_species(ls['species'])
        fm = int(ls.get('form', 0))
        lidx = personal_index_for(n016_vol2, rom_species, fm)
        p_raw = n016_vol2.files[lidx]
        mtypes = (p_raw[6], p_raw[7]) if len(p_raw) >= 8 else None
        mon_kit = law8z_kit_for_learnset(
            n016_vol2, lut, lidx, n065=n065_base, mega_overrides=mega_ovrs, battle_ctx=law8z_battle_ctx,
        )
        _, trimmed = patch_learnset_detailed(
            bytes(n018_base.files[lidx]),
            ls.get('add_moves', []),
            lut,
            n021=n021_vol2,
            mon_types=mtypes,
            remove_moves=ls.get('remove_moves'),
            mon_kit=mon_kit,
        )
        tr_str = ', '.join(f"Lv {lv} {lut.move_names[mid]}" for lv, mid in sorted(trimmed)) if trimmed else '—'
        flbl = f" (F{fm})" if fm else ''
        mvs_parts = [f"Lv {a['level']} {a['move']}" for a in sorted(ls.get('add_moves', []), key=lambda z: (z['level'], z['move']))]
        if ls.get('remove_moves'):
            added_keys = {norm_key(a['move']) for a in ls.get('add_moves', [])}
            mvs_parts.extend(f"~~{rm}~~ *(removed)*" for rm in ls['remove_moves'] if norm_key(rm) not in added_keys)
        mvs = ', '.join(mvs_parts)
        mv_lines.append(f"| **{ls['species']}{flbl}** | {mvs} | {tr_str} | {ls.get('reason', ls.get('note', ''))} |")

    tm_adds = ls_cfg.get('tm_additions', [])
    mv_lines += [
        '',
        f'## 4. TM01–TM95 Compatibility Additions ({len(tm_adds)} Pokémon/Forms)',
        '',
        '| Pokémon | Added Compatible TMs |',
        '|---|---|',
    ]
    for te in sorted(tm_adds, key=lambda x: (lut.rom_species(x['species']), int(x.get('form', 0)))):
        fm = int(te.get('form', 0))
        flbl = f" (F{fm})" if fm else ''
        mv_lines.append(f"| **{te['species']}{flbl}** | {', '.join(te['add_tms'])} |")

    ext_tm_adds = ls_cfg.get('ext_tm_additions', [])
    mv_lines += [
        '',
        f'## 5. Extended TML1 TM96–TM199 Compatibility Additions ({len(ext_tm_adds)} Pokémon/Forms)',
        '',
        '> Note: BB2 v1.1.0 + Definitive v1.1.0.5 stores extended TM96–TM199 + HM07 compatibility in `a/0/2/5[1687]` (TML1), granting modern Fairy, Terrain, and Gen 8–9 TMs cleanly across retyped and archetype lines.',
        '',
        '| Pokémon | Added Extended TMs (`a/0/2/5[1687]`) |',
        '|---|---|',
    ]
    for te in sorted(ext_tm_adds, key=lambda x: (lut.rom_species(x['species']), int(x.get('form', 0)))):
        fm = int(te.get('form', 0))
        flbl = f" (F{fm})" if fm else ''
        mv_lines.append(f"| **{te['species']}{flbl}** | {', '.join(te['add_tms'])} |")

    (out_dir / 'MOVE_AND_LEARNSET_CHANGES.md').write_text('\n'.join(mv_lines) + '\n', encoding='utf-8')

    # =========================================================================
    # 3. WILD_ENCOUNTERS.md
    # =========================================================================
    RATE_OFF = {'grass': 0, 'dark_grass': 1, 'shimmering_grass': 2, 'surf': 3, 'rippling_surf': 4, 'super_rod': 5, 'rippling_rod': 6}
    SEASON_NAMES = ('Spring', 'Summer', 'Autumn', 'Winter')
    enc_lines = [
        '# Boundless Black 2 Vol. II — Complete Wild Encounter Guide (All 219 Locations)',
        '',
        '> Auto-generated from `data/unwritten/base/encounters.json`. Guarantees enforced by `validate_base.py`:',
        '> - **Law 9a:** `<= 15` curated species per location & strict split BST ceilings across Unova Splits 0–7.',
        '> - **Law 11a:** **100% Pokédex Obtainability** (`421/421` wild families, `418/418` base forms, `55/55` non-cosmetic regional/alternate forms, plus untouched starters, gifts, fossils, Hidden Grottos, and static Legendaries). All `27/27` wild starters intentionally spawn as Stage-1 base forms (`0` Splits 0–3, `1/split` Splits 4–8, `22` Postgame/Johto across all 4 seasons) so players can complete Stage-1 Pokédex entries directly without waiting for postgame Day Care breeding.',
        '> - **Law 9b:** **`>= 5%` Standard Floor + `< 2%` Dex Curated `1%` Ultra-Rare Tier** (16 iconic rare species at native `1%` with `>= 5%` phenomenon rescue; zero `2%`–`4%` twilight band anywhere in the ROM!). Zero-rate seasonal methods are omitted.',
        '> - **Seasonal catches:** Use **SELECT → Change Season → Winter** for Alolan Vulpix and Alolan Sandshrew in Route 6 grass or Cubchoo, Snover and Snorunt in Route 7 shimmering grass. Look for Magmar in Reversal Mountain (Interior 1) year-round.',
        '> - **Law 11c (Pokédex Visibility):** `438/438` (**100%**) of all pre-evolutions are either directly wild-obtainable (`a/1/2/7`/`a/2/7/3`) OR fielded by an active trainer by end-of-game — zero breeding required to register any "Seen" entry.',
        "> - **Law 9c (Wild Level Lore Cap & Two-Region EXP-Calibrated Balance)** Wild encounters in story splits 0–7 stop at level 52 and split 8 normally stops at 56. Other postgame encounters, fishing and all 20 Hidden Grottos cap at level 58. Two areas have higher limits. Victory Road reaches level 65 in Johto and through postgame fishing in Unova. Before Iris, Unova Victory Road stops at the Normal Edge cap of 62. Mt. Silver reaches level 70 at the summit and apex. The 16 Starter Johto zones retain their base-stage restriction.",
        "> - **Deliberate Early Evolved Landmarks, Mid-Game `Ditto` & 18/18 Monotype Depth:** A small handful of signature cave/desert/tower landmarks intentionally spawn already-evolved Pokémon below their normal evolution level as rewarding exploration spikes (`Boldore` & `Lairon` in Relic Passage, `Magneton` in Desert Resort, `Fraxure` in Chargestone Cave, `Dusclops` in Celestial Tower). Mid-game **`Ditto` (`5%`)** is catchable in Split 5 Chargestone Cave B2F (`enc_22`) ahead of Route 3's postgame Day Care, and every single one of the 18 types has `>= 4` land-accessible lines by Split 2 (Burgh).",
        '',
    ]
    for loc in sorted(enc_cfg['locations'], key=lambda x: x['enc_id']):
        eid = int(loc['enc_id'])
        patched = patch_encounter_file(bytes(n127_base.files[eid]), loc, lut)
        seasons = len(patched) // 232
        split_lbl = f"Split {loc['split']}" if loc.get('split') is not None else 'Postgame/Special'
        enc_lines.append(f"### {loc['name']} (`enc_{eid}`, {split_lbl})")
        enc_lines.append('')

        def _render_season(s_idx: int) -> list[str]:
            base_off = s_idx * 232
            lines_s = []
            for mname, off, cnt, rates in ENC_SLOTS:
                if patched[base_off + RATE_OFF[mname]] == 0:
                    continue
                pcts: Counter[tuple[int, int]] = Counter()
                lvs: dict[tuple[int, int], tuple[int, int]] = {}
                for k in range(cnt):
                    word, mn, mx = struct.unpack_from('<HBB', patched, base_off + off + k * 4)
                    sp, fm = word & 0x7FF, (word >> 11) & 0x1F
                    if sp:
                        pcts[(sp, fm)] += rates[k]
                        if (sp, fm) not in lvs:
                            lvs[(sp, fm)] = (mn, mx)
                        else:
                            old_mn, old_mx = lvs[(sp, fm)]
                            lvs[(sp, fm)] = (min(old_mn, mn), max(old_mx, mx))
                if not pcts:
                    continue
                parts = []
                for (sp, fm), pct in sorted(pcts.items(), key=lambda x: (-x[1], x[0])):
                    mn, mx = lvs[(sp, fm)]
                    flbl = f' [F{fm}]' if fm else ''
                    lv_s = f'Lv {mn}' if mn == mx else f'Lv {mn}–{mx}'
                    parts.append(f'{lut.species_names[sp]}{flbl} ({pct}%, {lv_s})')
                lines_s.append(f"- **{mname.replace('_', ' ').title()}:** " + ', '.join(parts))
            return lines_s

        s0_lines = _render_season(0)
        if seasons == 4:
            other_seasons = [(s, _render_season(s)) for s in (1, 2, 3)]
            has_diff = any(ls != s0_lines for _, ls in other_seasons)
            if has_diff:
                enc_lines.append('**Spring:**')
                enc_lines.extend(s0_lines)
                for s, ls in other_seasons:
                    if ls != s0_lines:
                        enc_lines.append(f'**{SEASON_NAMES[s]}:**')
                        enc_lines.extend(ls)
            else:
                enc_lines.extend(s0_lines)
        else:
            enc_lines.extend(s0_lines)
        enc_lines.append('')

    (out_dir / 'WILD_ENCOUNTERS.md').write_text('\n'.join(enc_lines) + '\n', encoding='utf-8')

    # =========================================================================
    # 4. ITEMS_AND_MARTS.md
    # =========================================================================
    im_lines = [
        '# Boundless Black 2 Vol. II — PokéMarts & Overworld Items Guide',
        '',
        f'> Auto-generated from `data/unwritten/base/economy_marts.json` ({len(marts_cfg["marts"])} PokéMarts) and `data/unwritten/base/economy_items.json` ({len(items_cfg["items"])} ground/hidden/Johto items).',
        '> **Law 12a Player Item Preservation:** All unique held items (`BrightPowder`, `Sticky Barb`, `Grip Claw`, `Smoke Ball`), all 9 Driftveil Breeding Incenses, all 8 Shopping Mall Nine X-Items, all Mega Stones, Evolution Items, Key Items, and HMs are 100% preserved.',
        '',
        f'## 1. Curated PokéMarts ({len(marts_cfg["marts"])})',
        '',
        '| Mart ID | Location / Clerk | Mode | Inventory / Additions |',
        '|---:|---|---|---|',
    ]
    for m in marts_cfg['marts']:
        if 'replace_items' in m:
            mode = 'Curated Stock'
            merged = list(m['replace_items'])
            for it in m.get('add_items', []):
                if it not in merged:
                    merged.append(it)
            inv = ', '.join(merged)
        else:
            mode = 'Expanded (`add_items`)'
            inv = '+ ' + ', '.join(m.get('add_items', []))
        im_lines.append(f"| {m['mart_id']} | **{m.get('name', m.get('location', '?'))}** | {mode} | {inv} |")

    # Live-compute exact compiled Split 0-8 Mart TMs <= ₽10,000 directly from economy_marts.json + a/2/8/2 + a/0/2/4
    tm95_cheap_set, tm125_cheap_set = set(), set()
    for m_c in marts_cfg['marts']:
        if int(m_c.get('split', 99)) > 8:
            continue
        midx_c = int(m_c['mart_id'])
        if 'replace_items' in m_c:
            iids_c = [lut.item_id(x) for x in m_c['replace_items']]
        else:
            iids_c = [struct.unpack_from('<H', n282_base.files[midx_c], j)[0] for j in range(0, 2 * mart_counts[midx_c], 2)]
            for x in m_c.get('add_items', []):
                xi = lut.item_id(x)
                if xi not in iids_c:
                    iids_c.append(xi)
        for xi in iids_c:
            xnm = lut.item_names[xi] if xi < len(lut.item_names) else ''
            if xnm.startswith('TM') and xnm[2:].isdigit():
                xp = struct.unpack_from('<H', n024_vol2.files[xi], 0)[0] * 10
                if xp <= 10000:
                    tnum = int(xnm[2:])
                    tm125_cheap_set.add(tnum)
                    if tnum <= 95:
                        tm95_cheap_set.add(tnum)
    n_tm95_cheap, n_tm125_cheap = len(tm95_cheap_set), len(tm125_cheap_set)

    price_ovs = marts_cfg.get('item_prices', [])
    if price_ovs:
        im_lines += [
            '',
            f'## 1b. Curated Item Price Overrides (`a/0/2/4`, {len(price_ovs)} Items)',
            '',
            f'All Poké Balls are lowered 50% across the board (base **Poké Ball = ₽100**, scaled proportionally), all three **Repels = ₽10** (and BB2\'s **Infinite Repel** Xtransceiver cheat toggle is cleanly removed in `a/0/5/6[1286]`, keeping `Auto Run`), **Ability Capsule = ₽5,000**, postgame **Rare Candy = ₽1,200** (Edge-EXP-capped), **Ether = ₽1,200** in League Mart 5 & postgame Mart 14 for between-room E4 PP refills, all four **Weather TMs = ₽10,000** (bringing curated Split 0–8 Marts to **`{n_tm125_cheap}` TMs ≤ ₽10,000**, incl. **`{n_tm95_cheap}/95` TM01–TM95**), and the three vanilla `₽0` Mart 86 Gen 9 evolution items (`Metal Alloy`, `Black Augurite`, `Peat Block`) are fixed to **₽3,000**:',
            '',
            '| Item | Vanilla Price | Vol. II Price | Note |',
            '|---|---:|---:|---|',
        ]
        for ov in price_ovs:
            iid = lut.item_id(ov['item'])
            old_p = struct.unpack_from('<H', n024_base.files[iid], 0)[0] * 10
            new_p = struct.unpack_from('<H', n024_vol2.files[iid], 0)[0] * 10
            im_lines.append(f"| **{ov['item']}** | ₽{old_p:,} | **₽{new_p:,}** | {ov.get('note') or ov.get('reason', '')} |")

    # Build Recovery & Evolution Item Availability summary directly from economy_items.json (scarce early rewards) + economy_marts.json (late/postgame unlimited)
    featured_items = [
        'Heart Scale', 'Ability Capsule',
        'Protector', 'Whipped Dream', 'Electirizer', 'Magmarizer', 'Up-Grade', 'Dubious Disc',
        "King's Rock", 'Syrupy Apple', 'Reaper Cloth', 'Razor Fang', 'Black Augurite',
        'Metal Coat', 'Fire Stone', 'Sun Stone', 'Thunderstone', 'Leaf Stone', 'Water Stone',
        'Moon Stone', 'Linking Cord', 'Shiny Stone', 'Dusk Stone', 'Razor Claw', 'Dawn Stone', 'Ice Stone',
        'Red Shard', 'Blue Shard', 'Yellow Shard', 'Green Shard',
    ]
    im_lines += [
        '',
        '## 2. Recovery, Ability & Evolution Item Availability (Field Rewards and Repeatable Stock by Split)',
        '',
        '| Item | Earliest Earned Ground/Hidden Reward | Unlimited Mart Stock | Mart Price |',
        '|---|---|---|---|',
    ]
    for it_nm in featured_items:
        iid = lut.item_id(it_nm)
        price = struct.unpack_from('<H', n024_vol2.files[iid], 0)[0] * 10 if iid < len(n024_vol2.files) else 0
        best_g = None
        for git in items_cfg['items']:
            if lut.item_id(git['new_item']) == iid and git.get('split') is not None:
                gspl = int(git['split'])
                if best_g is None or gspl < best_g[0]:
                    best_g = (gspl, git.get('zone') or git.get('location') or '?')
        best_m = None
        for m in marts_cfg['marts']:
            stock = m.get('replace_items', []) + m.get('add_items', [])
            if any(lut.item_id(x) == iid for x in stock):
                spl = int(m.get('split', 99))
                if best_m is None or spl < best_m[0]:
                    best_m = (spl, m['mart_id'], m.get('name', m.get('location', '?')))
        g_str = f"Split {best_g[0]} — {best_g[1]} (Free)" if best_g else '—'
        m_str = f"Mart {best_m[1]} (Split {best_m[0]})" if best_m else 'Mart 86 (Postgame)'
        im_lines.append(f"| **{it_nm}** | {g_str} | {m_str} | ₽{price:,} |")

    # Live-computed Early Evolution Stone / Item Opportunity Cost Matrix (Splits 1-6 scarce pickups, base + regional forms + Linking Cord)
    earliest_wild_split: dict[tuple[int, int], int] = {}
    for loc in enc_cfg['locations']:
        lspl = loc.get('split')
        if lspl is None:
            continue
        lspl = int(lspl)
        eid = int(loc['enc_id'])
        patched_enc = patch_encounter_file(bytes(n127_base.files[eid]), loc, lut)
        for s_i in range(len(patched_enc) // 232):
            bo = s_i * 232
            for mname, off, cnt, _rates in ENC_SLOTS:
                if patched_enc[bo + RATE_OFF[mname]] == 0:
                    continue
                for k in range(cnt):
                    w, _mn, _mx = struct.unpack_from('<HBB', patched_enc, bo + off + k * 4)
                    sp_i, fm_i = w & 0x7FF, (w >> 11) & 0x1F
                    if sp_i:
                        cur = earliest_wild_split.get((sp_i, fm_i))
                        if cur is None or lspl < cur:
                            earliest_wild_split[(sp_i, fm_i)] = lspl

    REGIONAL_PREFIX = {
        (27, 1): 'Alolan ', (28, 1): 'Alolan ',
        (37, 1): 'Alolan ', (38, 1): 'Alolan ',
        (58, 1): 'Hisuian ', (59, 1): 'Hisuian ',
        (75, 1): 'Alolan ', (76, 1): 'Alolan ',
        (100, 1): 'Hisuian ', (101, 1): 'Hisuian ',
        (157, 1): 'Hisuian ',
        (215, 1): 'Hisuian ',
        (503, 1): 'Hisuian ',
        (549, 1): 'Hisuian ',
        (554, 1): 'Galarian ', (555, 2): 'Galarian ',
        (628, 1): 'Hisuian ',
        (713, 1): 'Hisuian ',
        (724, 1): 'Hisuian ',
    }
    COSMETIC_SKIP = {(25, 15), (133, 1)} | {(670, f) for f in range(1, 7)}

    def _fmt_sp_form(sp_i: int, fm_i: int) -> str:
        nm = lut.species_names[sp_i]
        if fm_i == 0:
            return nm
        pref = REGIONAL_PREFIX.get((sp_i, fm_i))
        return f'{pref}{nm}' if pref else f'{nm} (F{fm_i})'

    species_form_by_personal_index: dict[int, tuple[int, int]] = {}
    for rom_species_e in range(1, min(len(lut.species_names), len(n016_base.files))):
        if 650 <= rom_species_e <= 699 or not lut.species_names[rom_species_e] or lut.species_names[rom_species_e].startswith('-'):
            continue
        species_form_by_personal_index[rom_species_e] = (rom_species_e, 0)
        raw_p = bytes(n016_base.files[rom_species_e])
        if len(raw_p) >= 34:
            ft = struct.unpack_from('<H', raw_p, 28)[0]
            fc = raw_p[32]
            if ft > 0 and fc > 1:
                for fm_e in range(1, fc):
                    idx_e = ft + fm_e - 1
                    if idx_e < len(n016_base.files) and (rom_species_e, fm_e) not in COSMETIC_SKIP:
                        species_form_by_personal_index[idx_e] = (rom_species_e, fm_e)

    linking_cord_iid = lut.item_id('Linking Cord')
    evo_items_by_iid: dict[int, list[tuple[int, str]]] = {}
    for personal_index_e, (rom_species_e, fm_e) in sorted(species_form_by_personal_index.items()):
        if personal_index_e >= len(n019_base.files):
            continue
        ef = bytes(n019_base.files[personal_index_e])
        for o_e in range(0, len(ef) - 5, 6):
            em, ep, tw = struct.unpack_from('<HHH', ef, o_e)
            if tw == 0:
                continue
            target_rom_species, eff_tfm = decode_evo_target(tw, fm_e, n016_base)
            if not (1 <= target_rom_species < len(lut.species_names)):
                continue
            if em in (5, 7):
                item_key = linking_cord_iid
            elif em in (6, 8, 17, 18, 19, 20, 41, 44):
                item_key = ep
            else:
                continue
            spl_w = earliest_wild_split.get((rom_species_e, fm_e), 99)
            spl_tag = f' [S{spl_w}]' if spl_w < 99 else ''
            lbl = f"{_fmt_sp_form(rom_species_e, fm_e)}→{_fmt_sp_form(target_rom_species, eff_tfm)}{spl_tag}"
            evo_items_by_iid.setdefault(item_key, []).append((spl_w, lbl))

    im_lines += [
        '',
        '## 2b. Scarce Early Evolution Stone & Item Opportunity Cost (Base + Regional Forms) & Normal-Mode Replacement Budget',
        '',
        'The first free copy can serve one branch. Check the stock table above for repeat purchases, including Fire Stones in Nimbasa and Sun Stones in Mistralton. **Split 8+ League Mart 5** has a wider selection. Bracketed `[S#]` gives the earliest Unova wild split for the pre-evolution.',
        '',
        '| Earned Item (Splits 1–6) | First Earned Location | Competing Evolution Branches (Base + Regional) |',
        '|---|---|---|',
    ]
    for it_nm in featured_items:
        if lut.item_id(it_nm) not in evo_items_by_iid:
            continue
        iid = lut.item_id(it_nm)
        best_g = None
        for git in items_cfg['items']:
            if lut.item_id(git['new_item']) == iid and git.get('split') is not None:
                gspl = int(git['split'])
                if best_g is None or gspl < best_g[0]:
                    best_g = (gspl, git.get('zone') or git.get('location') or '?')
        seen_br = {}
        for spl_w, lbl in sorted(evo_items_by_iid.get(iid, []), key=lambda x: (x[0], x[1])):
            seen_br.setdefault(lbl, spl_w)
        branches = list(seen_br.keys())
        if best_g and branches:
            im_lines.append(f"| **{it_nm}** | Split {best_g[0]} — {best_g[1]} | {len(branches)} lines: {', '.join(branches)} |")

    # Live-computed Normal-Mode Counter Replacement Resource Budget from curriculum.json + compiled a/0/2/4 prices
    def _cap_for(ms_sub: str) -> int:
        for ms in curr_cfg['milestones']:
            if ms_sub.lower() in ms['name'].lower():
                return int(ms['cap'])
        raise KeyError(f'Milestone cap not found for {ms_sub}')

    def _price_of(it_nm: str) -> int:
        return struct.unpack_from('<H', n024_vol2.files[lut.item_id(it_nm)], 0)[0] * 10

    roxie_cap = _cap_for('Roxie')
    skyla_cap = _cap_for('Skyla')
    iris_cap = _cap_for('Iris')
    p_pokeball = _price_of('Poké Ball')
    p_greatball = _price_of('Great Ball')
    p_duskball = _price_of('Dusk Ball')
    p_repel = _price_of('Repel')
    p_heart = _price_of('Heart Scale')
    p_shard = _price_of('Red Shard')
    p_caps = _price_of('Ability Capsule')
    m1_entry = next(m for m in marts_cfg['marts'] if m['mart_id'] == 1)
    m1_tm_prices = sorted({_price_of(it) for it in m1_entry.get('add_items', []) if it.startswith('TM')})
    m1_tm_str = f"₽{m1_tm_prices[0]:,}" if len(m1_tm_prices) == 1 else f"₽{m1_tm_prices[0]:,}–₽{m1_tm_prices[-1]:,}"
    m5_entry = next(m for m in marts_cfg['marts'] if m['mart_id'] == 5)
    m5_evo_prices = sorted({
        _price_of(it) for it in m5_entry.get('add_items', [])
        if not it.startswith('TM') and it not in ('Heart Scale', 'Ability Capsule', 'Red Shard', 'Blue Shard', 'Yellow Shard', 'Green Shard')
    })
    m5_evo_str = f"₽{m5_evo_prices[0]:,}–₽{m5_evo_prices[-1]:,}"

    im_lines += [
        '',
        '### Normal-Mode Counter Replacement Resource Budget (Live-Computed from `curriculum.json` & `a/0/2/4`)',
        f'- **Before Roxie (Split 1, Cap Lv {roxie_cap}):** Standard wild counters spawn at **>=5% floor** (with only `4` iconic ultra-rares at `1%`, `<2%` of Dex, plus `>=5%` phenomenon rescue; expected `20` encounters at `5%`, `64%` within `20` rolls, `90%` within `45` vs `230` at vanilla `1%`); 1–2 Poké Balls = **₽{p_pokeball:,}–₽{p_pokeball * 2:,}** (`₽{p_repel}` Repels); press SELECT on the Summary moves screen to relearn level-up moves for free, including earlier stages; optional Mart 1 counterplay TMs = **{m1_tm_str}** each; **0 BP / 0 Shard grind**.',
        f'- **Before Skyla (Split 5, Cap Lv {skyla_cap}):** Wild counters at **>=5% floor** (1–2 Great/Dusk Balls = **₽{p_greatball:,}–₽{p_duskball * 2:,}**, `₽{p_repel}` Repels); SELECT relearning is free; Color Shards = **₽{p_shard:,}** each in Mart 2+; Ability Capsule = **₽{p_caps:,}** (optional since Slot 1/2 are both viable).',
        f'- **Before Unova League (Split 8, Cap Lv {iris_cap}):** Unlimited Evolution Stones & Items in **League Mart 5** (**{m5_evo_str}**, from `₽{_price_of("Metal Coat"):,}` Metal Coat to `₽{_price_of("Ice Stone"):,}` Ice Stone / Linking Cord), `₽{_price_of("Ether"):,}` **Ether** (between-room E4 PP refills while keeping 5-PP in-battle discipline), `₽{p_heart:,}` Heart Scales, `₽{p_shard:,}` Shards, `₽{p_repel}` Repels, `₽{_price_of("Rare Candy"):,}` Edge-EXP-capped Rare Candies, and `₽{p_caps:,}` Ability Capsules allow full team re-tooling in minutes with zero Hidden Grotto or BP grind. *(Note: Route 4 Split 3 `Petilil`/`Cottonee` is the earliest vanilla B2W2 in-game trade NPC, complemented earlier by Split 2\'s `Pokéstar Pikachu` Lv 20 gift.)*',
    ]

    im_lines += [
        '',
        f'## 3. Overworld, Hidden & Johto Item Upgrades ({len(items_cfg["items"])})',
        '',
        '| Kind | Location / Script | Replaced Item | New Vol. II Reward |',
        '|---|---|---|---|',
    ]
    for it in items_cfg['items']:
        qty = int(it.get('new_qty', 1))
        rew = f"**{it['new_item']}**" + (f' ×{qty}' if qty > 1 else '')
        loc_lbl = it.get('zone') or it.get('location') or it.get('note') or f"script_{it['script_file']}"
        im_lines.append(f"| `{it['kind']}` | {loc_lbl} | ~~{it['expected_old']}~~ | {rew} |")

    (out_dir / 'ITEMS_AND_MARTS.md').write_text('\n'.join(im_lines) + '\n', encoding='utf-8')

    # =========================================================================
    # 5. MILESTONES_AND_BOSSES.md
    # =========================================================================
    route_tr = [t for t in routes_cfg['trainers'] if t.get('role') != 'unused_placeholder']
    r_all_avg = sum(len(t['pokemon']) for t in route_tr) / len(route_tr)
    r_all_pct = 100.0 * sum(1 for t in route_tr for m in t['pokemon'] if m.get('item')) / sum(len(t['pokemon']) for t in route_tr)
    u_rt = [t for t in route_tr if t.get('region') == 'Unova']
    j_rt = [t for t in route_tr if t.get('region') == 'Johto']
    r_u_avg = sum(len(t['pokemon']) for t in u_rt) / len(u_rt)
    r_u_pct = 100.0 * sum(1 for t in u_rt for m in t['pokemon'] if m.get('item')) / sum(len(t['pokemon']) for t in u_rt)
    r_j_avg = sum(len(t['pokemon']) for t in j_rt) / len(j_rt)
    r_j_pct = 100.0 * sum(1 for t in j_rt for m in t['pokemon'] if m.get('item')) / sum(len(t['pokemon']) for t in j_rt)
    n_tr_total = len(unova_cfg['trainers']) + len(johto_cfg['trainers']) + len(routes_cfg['trainers'])
    mb_lines = [
        '# Boundless Black 2 Vol. II — Milestones, Difficulty Modes, Boss Rosters & Gym Briefings',
        '',
        f'> Auto-generated from `trainers_unova.json` ({len(unova_cfg["trainers"])}), `trainers_johto.json` ({len(johto_cfg["trainers"])}), `trainers_routes.json` ({len(routes_cfg["trainers"])} route/dungeon/Plasma/Johto records = **{n_tr_total:,} / {n_tr_total:,} curated trainers**, excl. 8 unused Lv 1 placeholders from pacing averages), `curriculum.json` ({len(curr_cfg["milestones"])} granular Law 13 counterplay milestones), and `dialogue_hints.json` ({len(dlg_cfg["hints"])} Law 13 Gym Guide, Cameo & League briefings).',
        '',
        '## 1. Difficulty Mode Scaling & Postgame Flow',
        '',
        '- **Choosing Difficulty (New Game):** Difficulty (**Easy**, **Normal**, or **Challenge**) is chosen when starting a **New Game** and stays locked to that save file (changing difficulty requires starting a New Game; starting a New Game without saving never modifies an existing save\'s difficulty). **Memory Link** is always enabled on all volumes.',
        '- **Easy Mode (Classic Rules):** Level Caps **OFF** (`Hook_Difficulty_GetLevelCap` returns `0`), Shift/Set choice unlocked, **Bag items allowed in battle**, B2W2 dynamic `-1..-5` enemy level scaling (with recalculated stats), and Normal boss rosters with **light organic IVs (`1–20`) & EVs (`0–240`)** strictly below Normal Mode (`Law 3b`; Neutral Natures everywhere except the 6 Pinnacle Aces, and Bianca kept at `<= 6` IV / `<= 16` scattered EVs).',
        f'- **Normal Mode:** Full-game **Edge EXP Level Caps ON** (Unova `13→62`, Johto Gyms `66→80` [+2/badge with dynamic Act II scaling], Johto Act III Victory Road `87`, Indigo Plateau `90`, and Mt. Silver Red `95`; **every major capped boss Ace sits `+1` above your cap** — `14→53`, `58`, `63`, Johto `67→81`, `88`, `91`, Red `96`), **Forced Set** (Battle Style hidden in Options), **Native No Bag Items in Trainer Battles** (BW2 native `client->noItemFlag` on human player clients; Wild battles allow Poké Balls), brisk Law 17 route pacing (`{r_all_avg:.2f}` avg mons & `{r_all_pct:.1f}%` items overall — Unova `{r_u_avg:.2f}`/`{r_u_pct:.1f}%`, Johto `{r_j_avg:.2f}`/`{r_j_pct:.1f}%`, `0` 6-mon route teams), and organic middle-tier `TR3D` IV/EV progression (`4–16` IV / `0–88` EV early ramping into `384–468` EVs on late iconic bosses, with `31 IV / 508 EV` strictly reserved for at most one Pinnacle Ace on Iris, Cynthia, Lance, Hilda, Hilbert & Red; Bianca kept at `<= 12` IV / `<= 40` scattered EVs).',
        '- **Challenge Mode:** Shares the **exact same Edge EXP Level Cap table as Normal** (`13→62` Unova, `66→80→87→90` Johto, `95` Mt. Silver Red) so B2W2\'s native `+1..+4` zone bonus levels (`+1/+1/+2/+2/+3/+3/+4/+4` Unova, `+4` Johto & postgame, zero Unova `+5` leaks) stay **active above your cap** (boss Aces reach `+1..+4` above your cap, up to **Lv 99** Mt. Silver Red), **Forced Set** (Battle Style hidden in Options), **Native No Bag Items in Trainer Battles** (BW2 native `client->noItemFlag` enabled strictly on human player clients `clientType == 0` in Trainer battles; AI clients untouched; Wild battles still allow Poké Balls), B2W2 `+1..+4` native zone enemy level scaling with recalculated stats (all 18 boss headers share `aiFlags = 0x07` Basic+CheckBadMove+Expert + native BW2 AI), all **18/18 dedicated Unova Challenge boss pairs (`tr_764..781`)** upgraded with `+1` synergy slot on 11 first-clear fights (`4→5→5→6→6→6→6→6` Gyms, `6`-mon E4 R1), **19 inline Challenge boss rosters (`tr_931..949`)** covering Unova climax/postgame & Johto Gyms/E4/Lance/Red/Silver/Lysandre, **60 curated Challenge route sets (`tr_871..930`)**, full competitive held items, distinct Challenge-exclusive roster/Mega threats, and strictly escalated competitive Natures, IVs & **508 effective EVs** from Split 7 (`Lv >= 44`) through Mt. Silver Red (**`TR3D` @ `a/0/9/2[1329]` + 57/57 synced boss overrides in `a/0/9/2[1272..1328]`**).',
        '- **Postgame & Black Tower Progressive Curve:** After Champion Iris (`Lv 62`), all Unova postgame bosses (`Alder`, `Guzma`, `Lusamine`, `Cyrus`, `King N`, `Undella Cynthia`, `Iono`, `Unova E4/Iris Rematches`) sit cleanly at **Cap 66** before sailing to Johto (`66→80→87 [Victory Road]→90 [Indigo Plateau]→95 [Red]`). Optional **Black Tower Areas 1–10 (`tr_183–202`, `504`: `Lv 62–80`, with Areas 4–10 `Lv 67–80` scaling in parallel with Johto Badges 1–8 `Cap 66→80`)** remain available throughout.',
        '',
        '## 2. Law 13 Gym Guide & League Tactical Briefings (`a/0/0/3`)',
        '',
    ]
    for h in dlg_cfg['hints']:
        if 'alt line' in h['gym']:
            continue
        clean = h['text'].replace('[PAGE]\n', ' / ').replace('[SCROLL]\n', ' ').replace('\n', ' ')
        mb_lines.append(f"- **{h['gym']}:** *\"{clean}\"*")

    mb_lines += [
        '',
        f'## 3. Law 13 Verified Counterplay Curriculum ({len(curr_cfg["milestones"])} Milestones)',
        '',
        'Targets are suggested training levels. Easy has no cap. Normal and Challenge limits depend on badges and story flags. Use SELECT to change seasons. Each first-encounter note treats linked maps as one area.', '',
        '| Milestone | Split / Target | Normal / Challenge ceilings | Tier 1–2 preparation options |',
        '|---|---|---|---|',
    ]
    from tools.unwritten.base_preparation import ceilings
    for ms in curr_cfg['milestones']:
        limits = ceilings(ms)
        def band(mode):
            values = limits[mode]
            return str(values[0]) if len(values) == 1 else '–'.join(map(str, (values[0], values[-1])))
        options = []
        for sol in ms['intended_solutions']:
            upgrade = f", optional {sol['optional_tm']}" if sol.get('optional_tm') else ''
            options.append(f"**{sol['species']}** ({sol['source']}, {', '.join(sol['moves'])}{upgrade})")
            if sol.get('matchups'):
                options.append(sol['role'])
        if ms.get('pair_plan'):
            options.append('**Double Battle** — ' + ms['pair_plan'])
        if ms.get('arrival_tip'):
            options.append(ms['arrival_tip'])
        if ms.get('first_encounter_tip'):
            options.append('**First encounter** — ' + ms['first_encounter_tip'])
        mb_lines.append(f"| **{ms['name']}** | Split {ms['split']} / Lv {ms['cap']} | {band('Normal')} / {band('Challenge')} | {'<br>'.join(options)} |")

    mb_lines += ['', '### Route checkpoints through Route 7', '',
                 '| Area | Trainers | Access | Format | Battle prize | Tactic |',
                 '|---|---|---|---|---|---|']
    names = {tr['id']: tr['name'] for tr in route_tr + unova_cfg['trainers']}
    for plan in load_json('checkpoints.json')['checkpoints']:
        opponents = ', '.join(dict.fromkeys(names[tid] for tid in plan['ids']))
        mb_lines.append(f"| {plan['area']} | {opponents} | {plan['access'].title()} | "
                        f"{plan['format']} | {plan.get('reward', '—')} | {plan['tip']} |")

    mb_lines.extend(['', '### Challenge teams in Unova and Johto', '',
                     'The levels below are base levels. Challenge adds the local level adjustment. '
                     'Each prize is separate from the items the opposing team holds.', ''])
    from tools.unwritten.base_journey import GYM_WINDOWS
    progression = (*GYM_WINDOWS[:8], 'Unova League', 'Unova return', 'Unova east', 'Unova deep',
                   'Johto coast', *GYM_WINDOWS[8:], 'Indigo Plateau')
    access = load_json('checkpoints.json')['route_access']
    marked = [t for t in route_tr if t.get('challenge')]
    mb_lines.extend(['Minibosses are the toughest route battles in each stretch, while other tough trainers run a focused tactic. '
                     'The three early minibosses use their signature tactics on Easy and Normal too. '
                     'Gym names group nearby battles, and Johto lets you tackle branches in your preferred order. '
                     'Listed battles are optional detours, though trainer sight lines and story flags can still pull you into a fight if you walk past carelessly.', '',
                     '| Stretch | Minibosses | Other tough trainers |', '|---|---|---|'])
    for window in progression:
        group = [t for t in marked if t['challenge']['window'] == window]
        labels = [', '.join(t['name'] for t in group if t['challenge']['tier'] == tier) or '—'
                  for tier in ('miniboss', 'tough')]
        mb_lines.append(f"| {window} | {labels[0]} | {labels[1]} |")
    mb_lines.extend(['', 'On Route 5 and Route 47, check HP and status before facing the second team. '
                     'Veteran Murphy in Lostlorn Forest is a level 58 return visit.', ''])
    for tr in sorted(marked, key=lambda t: (progression.index(t['challenge']['window']), t['id'])):
        plan = tr['challenge']
        route = access[str(tr['id'])]
        mb_lines.extend([f"#### {plan['tier'].title()} · {tr['name']} · {tr['victory_location']} · {tr['battle_format']}", '',
                         f"**{plan['title']}.** {plan['plan']} {' '.join(plan['responses'])}", '',
                         f"{route['access'].title()} battle · Heal up at {route['prepare']} · Victory prize · {tr['victory_item']}", '',
                         '| Base Lv | Pokémon | Ability | Held item | Moves |', '|---:|---|---|---|---|'])
        for mon, edit in zip(tr['pokemon'], plan['sets'], strict=True):
            mb_lines.append(f"| {mon['level']} | {mon['species']} | {mon['ability']} | "
                            f"{edit['item'] or '—'} | {' · '.join(edit['moves'])} |")
        mb_lines.append('')

    mb_lines.extend(['### Specialist lessons', '', '| Trainer | Pokémon | Lesson | Move or ability |',
                     '|---|---|---|---|'])
    for tr in route_tr:
        if lesson := tr.get('lesson'):
            mon = tr['pokemon'][lesson['slot']]
            mb_lines.append(f"| {tr['name']} | {mon['species']} | {lesson['lesson']} | {lesson['mechanic']} |")
    mb_lines.append('')

    def render_boss_section(title: str, trainers: list[dict]):
        from tools.unwritten.gym_fields import FIELD_BY_SLUG
        inline_chal_cnt = sum(1 for tr in trainers if tr.get('challenge') and tr['challenge'].get('party_id') and tr['challenge'].get('sets'))
        cnt_lbl = f'{len(trainers)} Trainers + {inline_chal_cnt} Inline Challenge Rosters' if inline_chal_cnt else f'{len(trainers)} Trainers'
        mb_lines.extend(['', f'## {title} ({cnt_lbl})', ''])
        def _emit_roster(name: str, mode_lbl: str, tid: int, role: str, split: str, mons: list[dict], field_slug: str | None = None):
            mb_lines.append(f"### {name} [{mode_lbl}] (`tr_{tid}`, `{role}`{split})")
            mb_lines.append('')
            if field_slug and field_slug in FIELD_BY_SLUG:
                spec = FIELD_BY_SLUG[field_slug]
                mb_lines.append(f'> **Field Effect — {spec.name}:** {spec.summary}')
                mb_lines.append('')
            mb_lines.append('| Lv | Pokémon | Ability | Held Item | Moveset |')
            mb_lines.append('|---:|---|---|---|---|')
            for m in mons:
                fm = f" (F{m['form']})" if m.get('form') else ''
                sh = ' ✨ *(Shiny)*' if m.get('shiny') else ''
                ab = m.get('ability') or (f"Slot {m['ability_slot']}" if m.get('ability_slot') else 'Default')
                it = m.get('item') or '—'
                mvs = ', '.join(m.get('moves', []))
                mb_lines.append(f"| {m['level']} | **{m['species']}{fm}**{sh} | {ab} | {it} | {mvs} |")
            mb_lines.append('')
        for tr in trainers:
            role = tr.get('role', 'boss')
            mode = tr.get('mode', 'Normal')
            split = f", Split {tr['split']}" if tr.get('split') is not None else ''
            _emit_roster(tr['name'], mode, int(tr['id']), role, split, tr['pokemon'], tr.get('field_effect'))
            chp = tr.get('challenge')
            if chp and chp.get('party_id') and chp.get('sets'):
                cmons = []
                for pm, cs in zip(tr['pokemon'], chp['sets']):
                    mc = dict(pm)
                    if cs.get('moves'):
                        mc['moves'] = list(cs['moves'])
                    if 'item' in cs:
                        mc['item'] = cs['item']
                    for kov in ('level', 'ability', 'form', 'species'):
                        if cs.get(kov) is not None:
                            mc[kov] = int(cs[kov]) if kov in ('level', 'form') else cs[kov]
                    cmons.append(mc)
                _emit_roster(tr['name'], 'Challenge', int(chp['party_id']), role, split, cmons, tr.get('field_effect'))

    render_boss_section('4. Unova Milestone & Key Trainers', unova_cfg['trainers'])
    render_boss_section('5. Johto Gyms, Elite Four, Champion & Legends', johto_cfg['trainers'])
    (out_dir / 'MILESTONES_AND_BOSSES.md').write_text('\n'.join(mb_lines) + '\n', encoding='utf-8')

    # =========================================================================
    # 6. docs/unwritten/reference/README.md (Player Hub — crisp, jargon-free player handbook)
    # =========================================================================
    tm_grants_cnt = sum(len(x['add_tms']) for x in ls_cfg.get('tm_additions', []))
    ext_tm_grants_cnt = sum(len(x['add_tms']) for x in ls_cfg.get('ext_tm_additions', []))
    total_tr_cnt = len(unova_cfg['trainers']) + len(johto_cfg['trainers']) + len(routes_cfg['trainers'])
    total_boss_cnt = len(unova_cfg['trainers']) + len(johto_cfg['trainers'])
    hub = f"""# Boundless Black 2 Vol. II — Player Reference Hub

**Since when is Drilbur that fast?** In Driftveil Gym, Worker Pasqual’s Baltoy whips up a sandstorm. Suddenly his Drilbur has twice the Speed. When Clay sends out Hippowdon and the sand starts blowing again, you’ve got a decision to make. Clear the weather with Rain Dance, save Aqua Jet for Excadrill or predict a switch to Seismitoad and go for Giga Drain? [Explore other ways to beat each Leader](MILESTONES_AND_BOSSES.md).

**Vol. II** (`build/release/boundless-black-2-v1.1.0-vol1.xdelta`) builds on **Vol. I**, including its optional Nuzlocke rules. Across 16 badges, look for hints in the teams you face, check [shops and field rewards](ITEMS_AND_MARTS.md) and build a plan around your favorite catches. On Normal and Challenge, the level cap rises from 62 at Iris to 95 at Red. Five Johto Gyms scale with your badges so you can choose their order. Easy leaves you free to level up without a cap.

On New 3DS, [Unwritten](../unwritten/README.md) places this story in a 24-badge trilogy that begins with the events of Pokémon Black.

> **Starting a New Save (Required):** Always start a **fresh save file** for Vol. II. Gen 5 saves store each caught Pokémon's ability ID directly, so loading a pre-Vol. II save leaves older party Pokémon with outdated abilities and movesets.

## Difficulty Modes & Built-In QoL
Choose your difficulty when starting a **New Game** (locked to that save; Memory Link is always active on all volumes):

| Mode | Level Caps | Battle Rules | Enemy Scaling |
|---|---|---|---|
| **Easy (Classic Rules)** | **OFF** | Shift/Set + Bag items **ON** | `-1..-5` levels, light organic IVs (`1–20`) & EVs (`0–240`) |
| **Normal** | **ON** (Shared Edge EXP Cap) | **Forced Set**, **No Bag Items** in Trainer battles | Major boss Aces sit `+1` above cap, balanced IV/EV spreads, smart AI |
| **Challenge** | **ON** (Same Edge EXP Cap as Normal) | **Forced Set**, **No Bag Items** in Trainer battles | `+1..+4` bonus levels active above cap (`+1..+4` on boss Aces, up to Lv 99 Red), 18 bespoke Unova boss pairs + 19 inline Challenge boss rosters (`tr_931..949`) + 60 Challenge route sets (`tr_871..930`), competitive spreads & full move-knowledge AI |

Detailed mode rules, Edge EXP vs. soft/hard caps & prep checklist: **[LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md)** · at-cap expectations: [AT_CAP_TEAM_STRENGTH.md](AT_CAP_TEAM_STRENGTH.md) · Battle AI FAQ: [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md).

- **Save-Tied Difficulty:** Difficulty is set on New Game and tied to the save file—changing difficulty requires starting a New Game, and starting a New Game without saving never alters an existing saved game's difficulty.
- **Built-In QoL Controls:** Hold **L/R** in battle for **Battle Scan**, and press **SELECT** in the overworld for **Portable PC / Change Season / Auto Run**.

## Progression, Level Caps & Field Unlocks

| Stage | Shared Player Cap | Normal Ace | Challenge Ace | Key Unlocks & Notes |
|---|---:|---:|---:|---|
| **Unova Gyms 1–8** | `13 → 52` | `14 → 53` | `14 → 56` | **Cut** (Split 1), **Strength** (Split 3), **Surf & Fly** (Split 5, Route 6), **Waterfall** (Split 8, Victory Road); Castelia/Driftveil Mints, Power Items, EV Berries, Vitamins & Rare Candy |
| **Giant Chasm Climax** | `57` | `58` | `62` | Colress & Ghetsis (`Ace Lv 58` Normal / `Lv 62` Challenge) |
| **Unova League** | `62` | `63` | `66` | Elite Four (`Ace 61 / 64`), Champion Iris (`Ace 63 / 66`) & Tier 5 League Mart (unlimited Evo Stones, `₽1,200 Ether`, `₽1,200 Rare Candy`) |
| **Unova Postgame & Johto Act I** | `66 → 70` | `67 → 71` | `71 → 75` | **Super Rod** from Looker in Nuvema Town (`Lv 50–58` Unova fishing revisits); Chuck (`67`), Jasmine (`69`), Morty (`71`) |
| **Johto Act II (Open Order) & Black Tower** | `72 → 80` | `73 → 81` | `77 → 85` | Tackle **Falkner, Bugsy, Pryce, Whitney & Clair** in any order—Gyms, Route 44 & Silver #2 scale dynamically to your Johto Badge count (`72→80`, preserving `+1` Ace bonus). Optional **Black Tower Areas 4–10 (`Lv 67–80`) & Benga (`80`)** clamp cleanly to your live Johto cap, while Crasher Wake awaits on Route 18 at fixed `Lv 70–72`. |
| **Johto Act III & Victory Road** | `87` | `88` | `92` | Kimono Girls, Bell Tower, AZ, Act III legendaries (`Lv 87`), and Johto Victory Road (`Silver #3 Ace 88 / 92`) |
| **Indigo Plateau** | `90` | `91` | `95` | Unlocks after defeating Silver #3 at the Victory Road exit; Johto E4 (`Ace 89–90 / 93–94`) & Champion Lance (`Ace 91 / 95`) |
| **Mt. Silver & Post-Red** | `95 → 100` | `96` | `100` | Trainer Red (`Ace 96` Normal / `100` Challenge vs Cap `95`); beating Red lifts the cap to `100` |

## What's Inside Pokémon Unwritten (Base Balance & Data)
- **Pokémon & Evolutions:** **{len(sp_cfg['species'])}** rebalanced species and forms (**{len(retype_rows)}** audited base retypes, **{len(nerf_rows)}** outlier trims, smoothed catch rates including `Beldum` `3 → 45`, **{len(sp_cfg['evolutions'])}** evolution adjustments, and **1,308** curated Mega & Regional Pokédex entries in `a/0/0/2`).
- **Moves, Learnsets & TMs:** **{len(moves_cfg['moves'])}** updated moves (including **Pokémon Champions 2026** changes, raised staple accuracy floors, and `5–10 PP` tactical setup/stall limits), **{len(ls_cfg['learnsets'])}** custom learnsets, **{len(ls_cfg.get('tm_additions', []))}** TM01–TM95 upgrades ({tm_grants_cnt} grants), **{len(ls_cfg.get('ext_tm_additions', []))}** TM96–TM199 upgrades ({ext_tm_grants_cnt} grants), and **{len(egg_adds)}** retyped egg-move lines.
- **Wild Encounters & Grottos:** All **{len(enc_cfg['locations'])}** locations curated across 4 seasons with **100% Pokédex obtainability** (including all 27 wild Starters, 55 regional forms, distinct Surfing/Fishing/Dark Grass/Phenomenon pools, zero 1%-only grinds, synced Unova Pokédex Habitat & Area Maps, and 20 upgraded Hidden Grottos).
- **Trainers & Battle Facilities:** All **{total_tr_cnt:,}** active trainers rebuilt—**{total_boss_cnt}** Unova & Johto boss milestones, **{len(route_tr):,}** brisk route trainers (`{r_all_avg:.2f}` avg Pokémon), **+20% boosted prize-money payouts** to match the modernized economy, **{len(curr_cfg['milestones'])}** boss counterplay plans, **{len(dlg_cfg['hints'])}** in-game Gym Guide/Cameo/League briefings, and **7,136** Battle Subway & PWT sets cleared of evasion/OHKO/flinch RNG cheese.
- **Marts, Items & Trades:** **{len(marts_cfg['marts'])}** decluttered PokéMarts (**{n_tm125_cheap}** affordable Story TMs `<= ₽10,000`, `₽1,000` Heart Scale, `₽5,000` Ability Capsule, `₽1,200` League Ether, `₽1,200` Rare Candy, 50%-off Poké Balls, `₽10` Repels), **{len(items_cfg['items'])}** upgraded field items, and **35** upgraded in-game trades.

## Detailed Player Guides
- **[Interactive Official Strategy Guide, National Pokédex & Client-Side Patcher (unwritten.pokebw.dev)](https://unwritten.pokebw.dev/)** — Unified Svelte 5 + Vite offline PWA with lossless WebP 3D maps/sprites, genuine in-game B2ST pixel-art animations, lazy chapter chunks, National Pokédex, Trainer Profile LiveSync suite & client-side 3DS CIA / NDS ROM VCDIFF patcher
- **[Features page (`/features`)](https://unwritten.pokebw.dev/features)** — Player-facing catalog comparing Base Boundless Black 2 `v1.1.0`, Vol. I, Pokémon Unwritten, and New 3DS presentation (widescreen, 60 FPS, stereo 3D, CIA)
- [POKEMON_CHANGES.md](POKEMON_CHANGES.md) — Retypes, outlier trims, smoothed evolutions, and all {len(sp_cfg['species'])} species/forms
- [MOVE_AND_LEARNSET_CHANGES.md](MOVE_AND_LEARNSET_CHANGES.md) — All {len(moves_cfg['moves'])} move changes, {len(ls_cfg['learnsets'])} learnsets, TM01–TM199 & {len(egg_adds)} retyped egg-move lines
- [WILD_ENCOUNTERS.md](WILD_ENCOUNTERS.md) — All {len(enc_cfg['locations'])} locations with exact rates, seasonal ecology, and distinct phenomenon pools
- [ITEMS_AND_MARTS.md](ITEMS_AND_MARTS.md) — All {len(marts_cfg['marts'])} PokéMarts, item prices, and {len(items_cfg['items'])} field item upgrades
- [MILESTONES_AND_BOSSES.md](MILESTONES_AND_BOSSES.md) — Difficulty scaling, {len(dlg_cfg['hints'])} in-game briefings, {len(curr_cfg['milestones'])} counterplay plans, and all {total_boss_cnt} boss rosters
- [LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md) — Edge EXP cap ladder, Easy/Normal/Challenge rules, and prep-window checklist
- [AT_CAP_TEAM_STRENGTH.md](AT_CAP_TEAM_STRENGTH.md) — Cap vs boss ace expectations
- [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md) — What the battle AI knows by difficulty mode, speed forecasts, and switching rules
- [DIFFICULTY_ANATOMY.md](DIFFICULTY_ANATOMY.md) — Quantitative difficulty breakdown, Easy/Normal/Challenge knobs, and Mega/regional pacing
- [TEAM_DESIGN_CASE_STUDIES.md](TEAM_DESIGN_CASE_STUDIES.md) — Boss synergy patterns, character arcs, Johto curve, and wild BST ceilings
- [BALANCE_AUDIT.md](BALANCE_AUDIT.md) — 25 balance checks across the 23 Doctrine Laws, opening trials, and reproducible checks
- [ITEM_OBTAINABILITY.md](ITEM_OBTAINABILITY.md) — Law 12a player item obtainability audit
- [DESIGN_DECISION_LOG.md](DESIGN_DECISION_LOG.md) — Cross-hack adopted, rejected, and deferred design decisions

*Looking for developer internals, NARC tables, or automated 23-Law doctrine gates? See [DESIGN_PHILOSOPHY.md](DESIGN_PHILOSOPHY.md) and [FEATURE_CATALOG.md](../nds/FEATURE_CATALOG.md).*
"""
    (out_dir / 'README.md').write_text(hub, encoding='utf-8')
    # Normalize all 27 ROM 10-char truncated species names & raw Trainer glyphs across all 6 generated Markdown docs
    import re as _re
    from tools.unwritten.base_lib import ROM_TRUNCATED_FULL_NAMES as _MD_FULL_NAMES
    _md_sp_re = _re.compile(r'\b(' + '|'.join(_re.escape(k) for k in _MD_FULL_NAMES) + r')\b', _re.IGNORECASE)
    for _md_fn in ('README.md', 'POKEMON_CHANGES.md', 'MOVE_AND_LEARNSET_CHANGES.md', 'WILD_ENCOUNTERS.md', 'ITEMS_AND_MARTS.md', 'MILESTONES_AND_BOSSES.md'):
        _mp = out_dir / _md_fn
        _mt = _mp.read_text(encoding='utf-8')
        _mt = _mt.replace('⒆⒇', 'Pokémon').replace('FirstImpression', 'First Impression').replace('ExtremeSpeed', 'Extreme Speed').replace('Hi Jump Kick', 'High Jump Kick')
        _mt = _md_sp_re.sub(lambda _m: _MD_FULL_NAMES[_m.group(1).lower()], _mt)
        _mp.write_text(_mt, encoding='utf-8')
    if out_dir == OUT_DIR:
        print(f'Generated 6 player-facing Markdown guides in {out_dir}/!')


def main() -> None:
    import argparse

    argparse.ArgumentParser(description=__doc__).parse_args()
    generate_all(OUT_DIR)


if __name__ == '__main__':
    main()
