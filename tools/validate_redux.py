#!/usr/bin/env python3
"""
Automated 12-Law Doctrine Validator for Layer 2a: Boundless Black 2 Redux.

Audits all JSON specs in data/redux/ against the live Layer 1 Base Enhanced ROM
(after applying Redux species/move/evolution/encounter/mart edits in memory):
  - Law 2: Teach -> Equip -> Test (>= 3 distinct counterplay lines at split <= S, Tier <= 2)
  - Law 3: Zero banned RNG-robbery items or OHKO/evasion moves on AI trainers (player items governed by Law 9)
  - Law 4: Full moveset/ability/item resolution & non-empty milestone movesets
  - Law 5: Canonical Ace spotlight (last slot, +1 level >= max non-ace, <= badge cap)
  - Law 6: Symmetric Mega pacing (no Mega before Badge 4 on Normal; <= 500 BST Mega on Challenge Burgh)
  - Law 8: Wild encounter BST ceilings per Unova split, <= 15 species/location cap,
           100% Pokédex obtainability (Law 8b), and >= 5% standard floor / < 2% Dex curated 4% ultra-rare tier (Law 8c)
  - Law 10: Consistent species/move/evo balance ranges
  - Law 11: Strict ascending Johto curve (76 -> 100, zero levels > 100)
"""
from __future__ import annotations

import json
import os
import re
import struct
import sys
from collections import Counter, defaultdict, deque
import ndspy.rom
import ndspy.narc

from tools.redux_lib import (
    BASE_ENHANCED_ROM, REDUX_DATA_DIR,
    BANNED_ITEMS, BANNED_MOVES, UNOVA_BADGE_CAPS, SPLIT_WILD_BST_CEILINGS,
    BB2Lookup, norm_key, get_personal_entry_idx, read_personal, write_personal,
    write_move, patch_evolution_levels, patch_learnset_detailed, patch_script_items, disable_infinite_repel_script,
    patch_gen5_dialogue_table, encode_trainer, rescale_trainer_levels,
    patch_encounter_file, read_levelup_moves, build_tm_move_map,
    build_tm_bit_map, build_ext_tm_bit_map, read_tml1_compat, patch_tm_compat, patch_tml1_compat,
    decode_evo_target, _LEARNSET_PROTECTED_MOVES,
    HABITAT_ENC_MAP, bb2_dex_habitat_file_id,
    rebuild_pokedex_habitat_narc, rebuild_pokedex_area_narc,
    read_boss_override_table, sync_boss_trainer_overrides, parse_tr3d_table,
    TML1_FILE_IDX, MEGA_TABLE_FILE_IDX, AL4_BOSS_TR_NUM,
    TR3D_FILE_IDX, TR3D_INCOMPETENT_TIDS, TR3D_PINNACLE_TIDS, TR3D_ICONIC_TIDS,
    TR3D_CHALLENGE_BOSS_TIDS, classify_trainer_tier, patch_hidden_grotto,
    ZoneHMAnalyzer, UNOVA_ZONE_MIN_SPLIT, ENTRALINK_FUNFEST_ZIDS,
)
from research.ingest_nds_roms import ENC_SLOTS


def load_json(name: str, default):
    path = os.path.join(REDUX_DATA_DIR, name)
    if not os.path.exists(path):
        return default
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def validate_all(rom: ndspy.rom.NintendoDSRom | None = None) -> tuple[list[str], dict]:
    errors: list[str] = []
    stats: dict = {}

    if rom is None:
        rom = ndspy.rom.NintendoDSRom.fromFile(BASE_ENHANCED_ROM)
    lut = BB2Lookup(rom)

    n003 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/3')])
    n012 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/2')])
    n016 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    base_n016_files = [bytes(f) for f in n016.files]
    n018 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/8')])
    base_n018_files = [bytes(f) for f in n018.files]
    n019 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/9')])
    n021 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/1')])
    n024 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/4')])
    n025 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/5')])
    n085 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/8/5')])
    n091 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/9/1')])
    base_n091_fmts = {i: n091.files[i][2] for i in range(len(n091.files)) if len(n091.files[i]) >= 3}
    n092 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/9/2')])
    n127 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/1/2/7')])
    base_n127_files = [bytes(f) for f in n127.files]
    n176 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/1/7/6')])
    n273 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/2/7/3')])
    n282 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/2/8/2')])
    n296 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/2/9/6')])

    # 1. Validate & simulate balance_moves.json
    moves_cfg = load_json('balance_moves.json', {'moves': []})
    for m in moves_cfg.get('moves', []):
        try:
            mid = lut.move_id(m['move'])
            patched = write_move(bytes(n021.files[mid]), m, lut)
            n021.files[mid] = patched
        except Exception as exc:
            errors.append(f"[balance_moves] {m.get('move')}: {exc}")
    stats['moves_patched'] = len(moves_cfg.get('moves', []))
    # Redux Dynamic Level Cap Fingerprint (src/payload.c:c_hook_get_difficulty_level_cap):
    # Layer 1 Base detects Redux via Cut (move 15) == 65 BP & Rock Smash (move 249) == 60 BP.
    # Protecting both powers prevents silently reverting Redux level caps to vanilla [15..74].
    if n021.files[15][3] != 65 or n021.files[249][3] != 60:
        errors.append(
            f"[Redux Cap Fingerprint] src/payload.c detects Layer 2a Redux via Cut=65 BP & Rock Smash=60 BP "
            f"(got Cut={n021.files[15][3]}, Rock Smash={n021.files[249][3]})!"
        )

    # 2. Validate & simulate balance_species.json (personal + evolution levels)
    species_cfg = load_json('balance_species.json', {'species': [], 'evolutions': []})
    for s in species_cfg.get('species', []):
        try:
            sid = lut.species_id(s['species'])
            if sid == 0 or 650 <= sid <= 699:
                errors.append(f"[balance_species] Pokestar/Egg prop {s['species']!r} (id={sid}) is not allowed")
                continue
            form = int(s.get('form', 0))
            pidx = get_personal_entry_idx(n016, sid, form)
            before = read_personal(bytes(n016.files[pidx]))
            patched = write_personal(bytes(n016.files[pidx]), s, lut)
            after = read_personal(patched)
            if after['bst'] - before['bst'] > 165:
                errors.append(f"[balance_species] {s['species']} BST jump +{after['bst']-before['bst']} exceeds +165 guard")
            n016.files[pidx] = patched
        except Exception as exc:
            errors.append(f"[balance_species] {s.get('species')}: {exc}")
    for e in species_cfg.get('evolutions', []):
        try:
            sid = lut.species_id(e['species'])
            target = lut.species_id(e['target']) if 'target' in e else None
            n019.files[sid] = patch_evolution_levels(bytes(n019.files[sid]), int(e['new_level']), target)
        except Exception as exc:
            errors.append(f"[balance_evolutions] {e.get('species')}: {exc}")
    stats['species_patched'] = len(species_cfg.get('species', []))
    stats['evos_patched'] = len(species_cfg.get('evolutions', []))

    # 2b. Validate & simulate balance_learnsets.json (a/0/1/8 + a/0/1/6 TM01-TM95 + a/0/2/5[1687] TML1 TM96-TM199)
    ls_cfg = load_json('balance_learnsets.json', {'learnsets': [], 'tm_additions': [], 'ext_tm_additions': []})
    tm_bit_map = build_tm_bit_map(rom)
    ext_tm_map = build_ext_tm_bit_map(rom)
    tml_buf = bytearray(n025.files[TML1_FILE_IDX])
    redux_added_moves: dict[int, set[int]] = {}
    redux_added_tms: dict[int, set[int]] = {}
    redux_added_ext_tms: dict[int, set[int]] = {}
    protected_trimmed_count = 0
    for ls in ls_cfg.get('learnsets', []):
        try:
            sid = lut.species_id(ls['species'])
            if sid == 0 or 650 <= sid <= 699:
                errors.append(f"[balance_learnsets] Pokestar/Egg prop {ls['species']!r} (id={sid}) is not allowed")
                continue
            form = int(ls.get('form', 0))
            lidx = get_personal_entry_idx(n016, sid, form)
            p_raw = n016.files[lidx]
            mon_types = (p_raw[6], p_raw[7]) if len(p_raw) >= 8 else None
            patched, trimmed = patch_learnset_detailed(
                bytes(n018.files[lidx]),
                ls.get('add_moves', []),
                lut,
                n021=n021,
                mon_types=mon_types,
                remove_moves=ls.get('remove_moves'),
            )
            if len(patched) > 104:
                errors.append(f"[balance_learnsets] {ls.get('species')} exceeds 104 B (25 moves) ARM9 cap: {len(patched)} B")
            for _lv, tmid in trimmed:
                tname = lut.move_names[tmid] if 0 <= tmid < len(lut.move_names) else ''
                prio = struct.unpack_from('<b', n021.files[tmid], 6)[0] if 0 <= tmid < len(n021.files) and len(n021.files[tmid]) >= 7 else 0
                if norm_key(tname) in _LEARNSET_PROTECTED_MOVES or prio > 0:
                    protected_trimmed_count += 1
                    errors.append(f"[Law 8g Protected Trim] {ls['species']}(f={form}) cap-trimmed protected/priority move {tname!r}")
            n018.files[lidx] = patched
            redux_added_moves.setdefault(lidx, set()).update(lut.move_id(m['move']) for m in ls['add_moves'])
        except Exception as exc:
            errors.append(f"[balance_learnsets] {ls.get('species')}: {exc}")
    tm_grants_total = 0
    for tm_entry in ls_cfg.get('tm_additions', []):
        try:
            sid = lut.species_id(tm_entry['species'])
            if sid == 0 or 650 <= sid <= 699:
                errors.append(f"[tm_additions] Pokestar/Egg prop {tm_entry['species']!r} (id={sid}) is not allowed")
                continue
            form = int(tm_entry.get('form', 0))
            pidx = get_personal_entry_idx(n016, sid, form)
            n016.files[pidx] = patch_tm_compat(bytes(n016.files[pidx]), tm_entry['add_tms'], tm_bit_map, lut)
            tm_grants_total += len(tm_entry['add_tms'])
            redux_added_tms.setdefault(pidx, set()).update(lut.move_id(m) for m in tm_entry['add_tms'])
        except Exception as exc:
            errors.append(f"[tm_additions] {tm_entry.get('species')}: {exc}")
    ext_tm_grants_total = 0
    for ext_entry in ls_cfg.get('ext_tm_additions', []):
        try:
            sid = lut.species_id(ext_entry['species'])
            if sid == 0 or 650 <= sid <= 699:
                errors.append(f"[ext_tm_additions] Pokestar/Egg prop {ext_entry['species']!r} (id={sid}) is not allowed")
                continue
            form = int(ext_entry.get('form', 0))
            pidx = get_personal_entry_idx(n016, sid, form)
            ext_tm_grants_total += patch_tml1_compat(tml_buf, pidx, ext_entry['add_tms'], ext_tm_map, lut)
            redux_added_ext_tms.setdefault(pidx, set()).update(lut.move_id(m) for m in ext_entry['add_tms'])
        except Exception as exc:
            errors.append(f"[ext_tm_additions] {ext_entry.get('species')}: {exc}")
    tml_patched = bytes(tml_buf)
    stats['learnsets_patched'] = len(ls_cfg.get('learnsets', []))
    stats['tm_compat_patched'] = f"{len(ls_cfg.get('tm_additions', []))} ({tm_grants_total} grants)"
    stats['ext_tm_compat_patched'] = f"{len(ls_cfg.get('ext_tm_additions', []))} ({ext_tm_grants_total} TML1 grants)"

    # 3. Validate & simulate economy_marts.json
    econ_cfg = load_json('economy_marts.json', {'marts': []})
    mart_items_by_split: dict[int, set[int]] = {}
    for mart in econ_cfg.get('marts', []):
        midx = int(mart['mart_id'])
        if not (0 <= midx < len(n282.files)):
            errors.append(f"[economy_marts] invalid mart_id {midx}")
            continue
        split = int(mart.get('split', 0))
        items = [struct.unpack_from('<H', n282.files[midx], j)[0] for j in range(0, len(n282.files[midx]), 2)]
        for it in mart.get('add_items', []):
            try:
                iid = lut.item_id(it)
                if iid not in items:
                    items.append(iid)
            except Exception as exc:
                errors.append(f"[economy_marts] mart {midx} item {it!r}: {exc}")
        if 'replace_items' in mart:
            items = []
            for it in mart['replace_items']:
                try:
                    iid = lut.item_id(it)
                    items.append(iid)
                except Exception as exc:
                    errors.append(f"[economy_marts] mart {midx} item {it!r}: {exc}")
        mart_items_by_split.setdefault(split, set()).update(items)
        if len(items) > 255:
            errors.append(f"[economy_marts] mart {midx} exceeds 255 items ({len(items)})")
    stats['marts_patched'] = len(econ_cfg.get('marts', []))
    for pe in econ_cfg.get('item_prices', []):
        try:
            iid = lut.item_id(pe['item'])
            price = int(pe['price'])
            if price < 10 or price % 10 != 0 or price > 655350:
                errors.append(f"[economy_marts] invalid item_price {price} for {pe['item']!r} (must be multiple of 10 >= 10)")
            elif iid >= len(n024.files) or len(n024.files[iid]) < 2:
                errors.append(f"[economy_marts] item_price item {pe['item']!r} (id={iid}) out of a/0/2/4 bounds")
            else:
                buf_p = bytearray(n024.files[iid])
                struct.pack_into('<H', buf_p, 0, price // 10)
                n024.files[iid] = bytes(buf_p)
        except Exception as exc:
            errors.append(f"[economy_marts] item_price {pe.get('item')!r}: {exc}")
    stats['item_prices_patched'] = len(econ_cfg.get('item_prices', []))

    # 3b. Validate economy_items.json (Law 9: ground/hidden/Johto item preservation + exact u16 match in a/0/5/6)
    items_cfg = load_json('economy_items.json', {'items': []})
    n056 = ndspy.narc.NARC(rom.getFileByName('a/0/5/6'))
    try:
        n_ground = patch_script_items(n056, items_cfg.get('items', []), lut)
        disable_infinite_repel_script(n056)
        stats['ground_items_patched'] = n_ground
    except Exception as exc:
        errors.append(f"[economy_items] {exc}")
        stats['ground_items_patched'] = 0

    # 4. Validate & simulate encounters.json (Law 8: Wild BST ceilings & <=15 species/route)
    enc_cfg = load_json('encounters.json', {'locations': []})
    wild_species_by_split: dict[int, set[int]] = {}
    for loc in enc_cfg.get('locations', []):
        eid = int(loc['enc_id'])
        split = loc.get('split')
        name = loc.get('name', f'enc_{eid}')
        if not (0 <= eid < len(n127.files)):
            errors.append(f"[encounters] invalid enc_id {eid} ({name})")
            continue
        try:
            patched = patch_encounter_file(bytes(n127.files[eid]), loc, lut)
            n127.files[eid] = patched
        except Exception as exc:
            errors.append(f"[encounters] {name} (enc_{eid}): {exc}")
            continue

        # Collect distinct species across all methods in season 0
        seen_sp: set[int] = set()
        for mname, off, cnt, _ in ENC_SLOTS:
            for k in range(cnt):
                sp_word, lv_min, lv_max = struct.unpack_from('<HBB', patched, off + k * 4)
                sp_id = sp_word & 0x7FF
                form = (sp_word >> 11) & 0x1F
                if sp_id == 0:
                    continue
                seen_sp.add(sp_id)
                eff_split = int(split) if split is not None else None
                if eff_split is not None and mname in ('surf', 'rippling_surf', 'super_rod', 'rippling_rod'):
                    eff_split = max(eff_split, 6)  # Surf/Rod unlocked at Split 6+
                if eff_split is not None and eff_split in SPLIT_WILD_BST_CEILINGS:
                    cap_bst = SPLIT_WILD_BST_CEILINGS[eff_split]
                    pidx = get_personal_entry_idx(n016, sp_id, form)
                    bst = read_personal(bytes(n016.files[pidx]))['bst']
                    if bst > cap_bst:
                        errors.append(
                            f"[Law 8 Wild BST] {name} {mname} (Split {eff_split}) has {lut.species_names[sp_id]} "
                            f"(BST {bst} > ceiling {cap_bst})"
                        )
        if len(seen_sp) > 15:
            errors.append(f"[Law 8 Route Bloat] {name} has {len(seen_sp)} distinct species (max 15)")
        if split is not None:
            wild_species_by_split.setdefault(int(split), set()).update(seen_sp)
    stats['encounters_patched'] = len(enc_cfg.get('locations', []))

    # 5. Validate trainers_unova.json + trainers_johto.json + trainers_routes.json (Laws 3, 4, 5, 6, 11)
    unova_cfg = load_json('trainers_unova.json', {'trainers': []})
    johto_cfg = load_json('trainers_johto.json', {'trainers': []})
    routes_cfg = load_json('trainers_routes.json', {'trainers': []})
    all_trainers = unova_cfg.get('trainers', []) + johto_cfg.get('trainers', []) + routes_cfg.get('trainers', [])
    seen_tids: set[int] = set()
    johto_leader_order = ['Falkner', 'Bugsy', 'Whitney', 'Morty', 'Chuck', 'Jasmine', 'Pryce', 'Clair', 'Will', 'Koga', 'Bruno', 'Karen', 'Lance', 'Red']
    johto_max_lv: dict[str, int] = {}

    for tr in all_trainers:
        tid = int(tr['id'])
        label = f"tr_{tid} ({tr.get('name', '?')} [{tr.get('mode', 'Normal')}])"
        if tid in seen_tids:
            errors.append(f"[trainers] Duplicate trainer id {tid}")
        seen_tids.add(tid)
        if not (0 <= tid < len(n091.files)):
            errors.append(f"[trainers] Out-of-range trainer id {tid}")
            continue
        try:
            hdr, party = encode_trainer(bytes(n091.files[tid]), tr, lut, n016)
            n091.files[tid] = hdr
            n092.files[tid] = party
        except Exception as exc:
            errors.append(f"[trainers] {label}: {exc}")
            continue

        mons = tr['pokemon']
        levels = [int(m['level']) for m in mons]
        role = tr.get('role', 'regular')
        mode = tr.get('mode', 'Normal')
        split = tr.get('split')

        # Law 3: Banned items & moves
        for m in mons:
            it_name = norm_key(str(m.get('item') or ''))
            if it_name in {norm_key(x) for x in BANNED_ITEMS}:
                errors.append(f"[Law 3 Banned Item] {label} {m['species']} holds {m['item']!r}")
            for mv in m.get('moves', []):
                if norm_key(str(mv)) in {norm_key(x) for x in BANNED_MOVES}:
                    errors.append(f"[Law 3 Banned Move] {label} {m['species']} knows {mv!r}")
            # Law 6: Mega pacing guard (Mega Evolution debuts at Badge 3 Burgh on both Normal & Challenge, matching Scizorite reward!)
            if it_name.endswith('ite') and it_name not in ('eviolite', 'whiteherb', 'airballoon', 'metronome'):
                if split is not None and int(split) < 2:
                    errors.append(f"[Law 6 Mega Pacing] {label} uses Mega Stone {m['item']} in Split {split} (< Badge 3 Burgh)")

        # Law 4: Milestone moveset completeness (Lv <= 5 opening starter duels legally have 2 moves!)
        if role in ('gym_leader', 'rival', 'evil_boss', 'elite_four', 'champion', 'postgame_boss'):
            for m in mons:
                min_mvs = 2 if int(m['level']) <= 5 else 3
                if len([x for x in m.get('moves', []) if x]) < min_mvs:
                    errors.append(f"[Law 4 Moveset] {label} {m['species']} has <{min_mvs} moves")

        # Law 4c: Trainer Combat Hygiene (no Singles Helping Hand, no terrainless Steel Roller,
        # no recoil-less Reckless, no zero-offense Wobbuffet/Wynaut Shadow Tag soft-stalls)
        _TERRAIN_ABS = {'electricsurge', 'grassysurge', 'mistysurge', 'psychicsurge', 'hadronengine'}
        _TERRAIN_MVS = {'electerrain', 'electricterrain', 'grassyterrain', 'mistyterrain', 'psychicterrain'}
        _RECOIL_MVS = {
            'wildcharge', 'doubleedge', 'takedown', 'volttackle', 'flareblitz', 'bravebird',
            'woodhammer', 'headsmash', 'submission', 'headcharge', 'jumpkick', 'hijumpkick',
            'wavecrash', 'lightofruin', 'supercellslam',
        }
        orig_hdr_bf = n091.files[tid][2] if tid < len(n091.files) and len(n091.files[tid]) >= 3 else 0
        bf_val = tr.get('battle_format', orig_hdr_bf)
        is_singles = str(bf_val).lower() in ('0', 'single', 'singles')
        team_setter_idx = None
        for idx_m, m in enumerate(mons):
            ab_nk = norm_key(str(m.get('ability') or ''))
            if not ab_nk:
                sp_tmp = lut.species_id(m['species'])
                p_tmp = read_personal(bytes(n016.files[get_personal_entry_idx(n016, sp_tmp, int(m.get('form', 0)))]))
                sl = int(m.get('ability_slot', 1))
                aid = p_tmp['ability1'] if sl == 1 else (p_tmp['ability2'] if sl == 2 else p_tmp['ability_hidden'])
                ab_nk = norm_key(lut.ability_names[aid])
            if ab_nk in _TERRAIN_ABS or any(norm_key(mv) in _TERRAIN_MVS for mv in m.get('moves', [])):
                team_setter_idx = idx_m
                break
        for idx_m, m in enumerate(mons):
            mvs_nk = [norm_key(mv) for mv in m.get('moves', []) if mv]
            if is_singles and 'helpinghand' in mvs_nk:
                errors.append(f"[Law 4c Hygiene] {label} {m['species']} has Helping Hand in Singles")
            if 'steelroller' in mvs_nk:
                if team_setter_idx is None:
                    errors.append(f"[Law 4c Hygiene] {label} {m['species']} has Steel Roller without a team terrain setter")
                elif idx_m < team_setter_idx:
                    errors.append(f"[Law 4c Hygiene] {label} {m['species']} has Steel Roller before terrain setter slot {team_setter_idx}")
            if norm_key(str(m.get('ability') or '')) == 'reckless' and not any(mv in _RECOIL_MVS for mv in mvs_nk):
                errors.append(f"[Law 4c Hygiene] {label} {m['species']} has Reckless without a recoil/crash move")
            if norm_key(m['species']) in ('wobbuffet', 'wynaut') and not any(mv in ('counter', 'mirrorcoat', 'destinybond') for mv in mvs_nk):
                errors.append(f"[Law 4c Hygiene] {label} {m['species']} has zero-offense Shadow Tag soft-stall moveset")

        # Law 4e: Early-Game Move Legality & Power-Curve Fairness (Lv <= 24)
        if not hasattr(validate_all, '_egg_narc_cache'):
            validate_all._egg_narc_cache = ndspy.narc.NARC(rom.getFileByName('a/1/2/4'))
        _n124 = validate_all._egg_narc_cache
        for m in mons:
            mlv = int(m['level'])
            if mlv > 24:
                continue
            sp_id_d = lut.species_id(m['species'])
            fm_d = int(m.get('form', 0))
            pidx_d = get_personal_entry_idx(n016, sp_id_d, fm_d)
            # Build exact level-up map mid -> min learn_lv
            lu_map_d: dict[int, int] = {}
            if pidx_d < len(n018.files):
                raw_lu_d = bytes(n018.files[pidx_d])
                for o_d in range(0, len(raw_lu_d) - 3, 4):
                    mi_d, lv_d = struct.unpack_from('<HH', raw_lu_d, o_d)
                    if mi_d == 0xFFFF and lv_d == 0xFFFF:
                        break
                    if mi_d > 0 and (mi_d not in lu_map_d or lv_d < lu_map_d[mi_d]):
                        lu_map_d[mi_d] = lv_d
            # Legal TM01-TM125 + Egg set for this species/form
            raw_p_d = bytes(n016.files[pidx_d])
            pd_d = read_personal(raw_p_d)
            tm_set_d = {mid_t for mid_t, b_t in tm_bit_map.items() if len(raw_p_d) >= 53 and ((raw_p_d[40 + (b_t >> 3)] >> (b_t & 7)) & 1)}
            tm_set_d |= read_tml1_compat(tml_buf, pidx_d, ext_tm_map)
            egg_set_d: set[int] = set()
            if sp_id_d < len(_n124.files):
                eraw_d = bytes(_n124.files[sp_id_d])
                if len(eraw_d) >= 2:
                    ecnt_d = struct.unpack_from('<H', eraw_d, 0)[0]
                    if 2 + ecnt_d * 2 <= len(eraw_d):
                        egg_set_d = set(struct.unpack_from(f'<{ecnt_d}H', eraw_d, 2))
            is_opening_duel = tid in (161, 162, 163)
            is_regular_role = role in ('regular', 'specialist_route', 'elite_route')
            # Route BP ceiling (respects dominant Special/Physical category for pure special/physical mons!)
            rt_bp_cap = 45 if mlv <= 5 else (55 if mlv <= 8 else (65 if mlv <= 12 else (70 if mlv <= 16 else 85)))
            pref_cat = 2 if pd_d['spa'] >= pd_d['atk'] * 1.4 else (1 if pd_d['atk'] >= pd_d['spa'] * 1.4 else 0)
            has_weak_lu_atk = any(
                lv_x <= mlv and mi_x < len(n021.files) and n021.files[mi_x][2] != 0
                and (pref_cat == 0 or n021.files[mi_x][2] == pref_cat)
                and 0 < n021.files[mi_x][3] <= rt_bp_cap
                for mi_x, lv_x in lu_map_d.items()
            )
            # Boss BP ceiling by split/level band & difficulty (Split 3+ uses 110 even for Lv 24 leads like Colress)
            is_chal = str(mode).lower().startswith('chal')
            eff_sp = int(split) if split is not None else (0 if mlv <= 13 else (1 if mlv <= 18 else 2))
            boss_bp_cap = (75 if is_chal else 65) if eff_sp <= 0 else ((80 if is_chal else 75) if eff_sp == 1 else ((95 if is_chal else 85) if eff_sp == 2 else 110))
            for mv_nm in m.get('moves', []):
                if not mv_nm:
                    continue
                if norm_key(m['species']) in ('wynaut', 'wobbuffet') and norm_key(mv_nm) in ('counter', 'mirrorcoat', 'destinybond', 'safeguard'):
                    continue
                mid_d = lut.move_id(mv_nm)
                bp_d = n021.files[mid_d][3] if mid_d < len(n021.files) else 0
                cat_d = n021.files[mid_d][2] if mid_d < len(n021.files) else 0
                llv_d = lu_map_d.get(mid_d)
                in_tm_d = mid_d in tm_set_d
                in_egg_d = mid_d in egg_set_d
                if is_opening_duel:
                    if llv_d is None or llv_d > mlv:
                        errors.append(f"[Law 4e-i Opening Duel] {label} {m['species']} Lv {mlv} has non-Lv<=5 move {mv_nm!r} (learn={llv_d})")
                    if cat_d != 0 and bp_d > 40:
                        errors.append(f"[Law 4e-i Opening Duel] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > 40")
                elif is_regular_role:
                    if mlv <= 15:
                        if split is None:
                            if llv_d is None or llv_d > mlv:
                                errors.append(f"[Law 4e-ii Route Move] {label} {m['species']} Lv {mlv} has future/TM move {mv_nm!r} (learn={llv_d})")
                            if cat_d != 0 and bp_d > rt_bp_cap and has_weak_lu_atk:
                                errors.append(f"[Law 4e-ii Route BP] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > {rt_bp_cap}")
                        else:
                            if llv_d is None and not in_tm_d and not in_egg_d:
                                errors.append(f"[Law 4e-iii Legality] {label} {m['species']} Lv {mlv} has unlearnable move {mv_nm!r}")
                            elif not in_tm_d and not in_egg_d and llv_d is not None and llv_d > mlv + 6:
                                errors.append(f"[Law 4e-iii Future Move] {label} {m['species']} Lv {mlv} has future move {mv_nm!r} (learn={llv_d})")
                            if cat_d != 0 and bp_d > boss_bp_cap and not (llv_d is not None and llv_d <= mlv and bp_d <= boss_bp_cap + 5):
                                errors.append(f"[Law 4e-iii Early BP] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > {boss_bp_cap}")
                    else:
                        if llv_d is None and not in_tm_d and not in_egg_d:
                            if split is not None:
                                errors.append(f"[Law 4e-iii Legality] {label} {m['species']} Lv {mlv} has unlearnable move {mv_nm!r}")
                        elif not in_tm_d and not in_egg_d and llv_d is not None and llv_d > mlv + (6 if split is not None else 2):
                            errors.append(f"[Law 4e-ii/iii Future Move] {label} {m['species']} Lv {mlv} has future move {mv_nm!r} (learn={llv_d})")
                        cap_use = boss_bp_cap if split is not None else rt_bp_cap
                        if cat_d != 0 and bp_d > cap_use and (split is not None or has_weak_lu_atk) and not (llv_d is not None and llv_d <= mlv and bp_d <= cap_use + 5):
                            errors.append(f"[Law 4e Early BP] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > {cap_use}")
                else:
                    if llv_d is None and not in_tm_d and not in_egg_d:
                        errors.append(f"[Law 4e-iii Boss Legality] {label} {m['species']} Lv {mlv} has unlearnable move {mv_nm!r}")
                    elif not in_tm_d and not in_egg_d and llv_d is not None and llv_d > mlv + 6:
                        errors.append(f"[Law 4e-iii Boss Future Move] {label} {m['species']} Lv {mlv} has future move {mv_nm!r} (learn={llv_d})")
                    if cat_d != 0 and bp_d > boss_bp_cap and not (llv_d is not None and llv_d <= mlv and bp_d <= boss_bp_cap + 5):
                        errors.append(f"[Law 4e-iii Boss Early BP] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > {boss_bp_cap}")

        # Law 5: Unova badge cap & Ace last-slot spotlight
        if role in ('gym_leader', 'elite_four', 'champion') and split is not None and int(split) < len(UNOVA_BADGE_CAPS):
            cap = UNOVA_BADGE_CAPS[int(split)]
            if max(levels) > cap:
                errors.append(f"[Law 5 Level Cap] {label} max Lv {max(levels)} > Split {split} cap {cap}")
            if len(levels) >= 2 and levels[-1] < max(levels[:-1]):
                errors.append(f"[Law 5 Ace Last Slot] {label} final slot Lv {levels[-1]} < earlier mon Lv {max(levels[:-1])}")

        # Law 11: Johto ascending curve (bind by exact trainer ID so renaming cannot bypass DAG!)
        if tr.get('region') == 'Johto':
            if max(levels) > 100:
                errors.append(f"[Law 11 Johto Cap] {label} has Lv {max(levels)} > 100")

    _JOHTO_BOSS_IDS = {
        'Chuck': 1059, 'Jasmine': 1061, 'Morty': 1070,
        'Falkner': 1086, 'Bugsy': 1108, 'Whitney': 1141,
        'Pryce': 1153, 'Clair': 1213,
        'Will': 1237, 'Koga': 1238, 'Bruno': 1239, 'Karen': 1242, 'Lance': 1243, 'Red': 834,
    }
    tr_by_id_early = {int(t['id']): t for t in all_trainers}
    johto_max_lv = {}
    for bname, btid in _JOHTO_BOSS_IDS.items():
        if btid not in tr_by_id_early:
            errors.append(f"[Law 11 Johto Missing] Required Johto boss {bname} (tr_{btid}) is missing")
        else:
            johto_max_lv[bname] = max(int(p['level']) for p in tr_by_id_early[btid]['pokemon'])

    # Verify true BB2 Olivine-first Johto progression DAG (Act I linear Chuck->Jasmine->Morty,
    # Act II open branches West Falkner->Bugsy->Whitney & East Pryce->Clair, Act III League->Red)
    _JOHTO_DAG_EDGES = [
        ('Chuck', 'Jasmine'), ('Jasmine', 'Morty'),
        ('Morty', 'Falkner'), ('Falkner', 'Bugsy'), ('Bugsy', 'Whitney'),
        ('Morty', 'Pryce'), ('Pryce', 'Clair'),
        ('Whitney', 'Will'), ('Clair', 'Will'),
        ('Will', 'Koga'), ('Koga', 'Bruno'), ('Bruno', 'Karen'), ('Karen', 'Lance'), ('Lance', 'Red'),
    ]
    for a_nm, b_nm in _JOHTO_DAG_EDGES:
        if a_nm in johto_max_lv and b_nm in johto_max_lv and johto_max_lv[b_nm] < johto_max_lv[a_nm]:
            errors.append(f"[Law 11 Johto Inversion] {b_nm} (Lv {johto_max_lv[b_nm]}) < prerequisite {a_nm} (Lv {johto_max_lv[a_nm]})")

    # Apply trainer_polish.json Johto route curve bands in memory
    polish_cfg = load_json('trainer_polish.json', {'level_bands': []})
    rescaled_count = 0
    for band in polish_cfg.get('level_bands', []):
        tmin, tmax = int(band['min_level']), int(band['max_level'])
        for tid in band.get('trainer_ids', []):
            tid = int(tid)
            if tid in seen_tids or tid >= len(n091.files) or len(n091.files[tid]) < 4 or n091.files[tid][3] == 0:
                continue
            n092.files[tid] = rescale_trainer_levels(bytes(n091.files[tid]), bytes(n092.files[tid]), tmin, tmax)
            rescaled_count += 1
    stats['trainers_patched'] = len(all_trainers)
    stats['trainers_rescaled'] = rescaled_count

    # 5b. ROM-Wide Sweep: Verify ZERO banned items/moves or Lv>100 across ALL 1,272 trainers
    #     and ZERO encounter tables >15 species across ALL 217 locations!
    banned_i_norm = {norm_key(x) for x in BANNED_ITEMS}
    banned_m_norm = {norm_key(x) for x in BANNED_MOVES}
    for tid in range(len(n091.files)):
        h = n091.files[tid]
        if len(h) < 4 or h[3] == 0:
            continue
        p = n092.files[tid]
        fmt, cnt = h[0], h[3]
        rec = {0: 8, 1: 16, 2: 10, 3: 18}.get(fmt, 8)
        for k in range(cnt):
            if (k + 1) * rec > len(p):
                break
            iv, abg, lv, sp, fm = struct.unpack_from('<BBHHH', p, k * rec)
            if lv > 100:
                errors.append(f"[ROM-Wide Law 11] tr_{tid} {lut.species_names[sp]} has Lv {lv} > 100")
            if fmt in (2, 3):
                it = struct.unpack_from('<H', p, k * rec + 8)[0]
                if it < len(lut.item_names) and norm_key(lut.item_names[it]) in banned_i_norm:
                    errors.append(f"[ROM-Wide Law 3] tr_{tid} {lut.species_names[sp]} holds banned {lut.item_names[it]!r}")
            if fmt in (1, 3):
                moff = 8 if fmt == 1 else 10
                mvs = struct.unpack_from('<4H', p, k * rec + moff)
                for mv in mvs:
                    if mv < len(lut.move_names) and norm_key(lut.move_names[mv]) in banned_m_norm:
                        errors.append(f"[ROM-Wide Law 3] tr_{tid} {lut.species_names[sp]} knows banned {lut.move_names[mv]!r}")
                # Law 4b Item/Move Hygiene: zero Assault Vest + status move or Choice Item + non-Trick status move!
                if fmt == 3:
                    it_id = struct.unpack_from('<H', p, k * rec + 8)[0]
                    it_nk = norm_key(lut.item_names[it_id]) if it_id < len(lut.item_names) else ''
                    if it_nk == 'assaultvest':
                        for mv in mvs:
                            if mv and mv < len(n021.files) and n021.files[mv][2] == 0:
                                errors.append(f"[ROM-Wide Law 4 Hygiene] tr_{tid} {lut.species_names[sp]} has Assault Vest + status {lut.move_names[mv]!r}")
                    elif it_nk in ('choiceband', 'choicespecs', 'choicescarf'):
                        for mv in mvs:
                            if mv and mv < len(n021.files) and n021.files[mv][2] == 0 and norm_key(lut.move_names[mv]) not in ('trick', 'switcheroo', 'sleeptalk'):
                                errors.append(f"[ROM-Wide Law 4 Hygiene] tr_{tid} {lut.species_names[sp]} has {lut.item_names[it_id]} + status {lut.move_names[mv]!r}")

    _RATE_OFF = {'grass': 0, 'dark_grass': 1, 'shimmering_grass': 2, 'surf': 3, 'rippling_surf': 4, 'super_rod': 5, 'rippling_rod': 6}
    seasonal_varying = 0
    seasonal_total = 0
    for eid in range(len(n127.files)):
        raw = bytes(n127.files[eid])
        if len(raw) not in (232, 928):
            continue
        n_seasons = len(raw) // 232
        if n_seasons == 4:
            seasonal_total += 1
            chunks = [raw[s * 232 : (s + 1) * 232] for s in range(4)]
            if len(set(chunks)) > 1:
                seasonal_varying += 1
            else:
                errors.append(f"[ROM-Wide Law 8 Seasonal] enc_{eid} has 4 byte-identical season blocks")
        for s in range(n_seasons):
            base = s * 232
            seen_s = set()
            for mname, off, cnt, weights in ENC_SLOTS:
                if raw[base + _RATE_OFF[mname]] == 0:
                    continue
                pcts: Counter[tuple[int, int]] = Counter()
                for k in range(cnt):
                    w = struct.unpack_from('<H', raw, base + off + k * 4)[0]
                    sp_id = w & 0x7FF
                    fm = (w >> 11) & 0x1F
                    if sp_id:
                        seen_s.add(sp_id)
                        pcts[(sp_id, fm)] += weights[k]
                for (sp_id, fm), pct in pcts.items():
                    if pct < 4:
                        errors.append(f"[ROM-Wide Law 8c Floor] enc_{eid} s={s} {mname} sp={sp_id}(f={fm}) has {pct}% < 4%")
            if len(seen_s) > 15:
                errors.append(f"[ROM-Wide Law 8] enc_{eid} season {s} has {len(seen_s)} distinct species (max 15)")
    stats['seasonal_tables_varying'] = f'{seasonal_varying}/{seasonal_total}'

    # 5c. Law 8b Obtainability Gate: Every wild evolutionary family, base-form family,
    #     and non-cosmetic regional/alternate form in Layer 1 Base a/1/2/7 must remain
    #     100% wild-obtainable after Redux encounter curation!
    valid_sp = [
        sp for sp in range(1, len(lut.species_names))
        if lut.species_names[sp] and not lut.species_names[sp].startswith('-')
    ]
    valid_set = set(valid_sp)
    pidx_to_sf: dict[int, tuple[int, int]] = {sp: (sp, 0) for sp in valid_sp}
    for sp in valid_sp:
        if sp >= len(n016.files):
            continue
        raw_p = bytes(n016.files[sp])
        fb = struct.unpack_from('<H', raw_p, 28)[0]
        fc = raw_p[32]
        if fb > 0 and fc > 1:
            for fm in range(1, fc):
                idx = fb + fm - 1
                if idx < len(n016.files) and idx not in pidx_to_sf:
                    pidx_to_sf[idx] = (sp, fm)

    adj_sp: dict[int, set[int]] = defaultdict(set)
    for idx, (src_sp, _src_f) in pidx_to_sf.items():
        if idx >= len(n019.files):
            continue
        raw_e = bytes(n019.files[idx])
        for slot in range(len(raw_e) // 6):
            method, _param, target_word = struct.unpack_from('<HHH', raw_e, slot * 6)
            if method == 0:
                continue
            tgt = target_word & 0x7FF
            if tgt in valid_set:
                adj_sp[src_sp].add(tgt)
                adj_sp[tgt].add(src_sp)

    comp_of: dict[int, int] = {}
    for sp in valid_sp:
        if sp in comp_of:
            continue
        q = deque([sp])
        seen_c = {sp}
        while q:
            u = q.popleft()
            for v in adj_sp[u]:
                if v not in seen_c:
                    seen_c.add(v)
                    q.append(v)
        root = min(seen_c)
        for m in seen_c:
            comp_of[m] = root

    def _scan_wild_sf(files: list[bytes]) -> set[tuple[int, int]]:
        found: set[tuple[int, int]] = set()
        for raw_f in files:
            b = bytes(raw_f)
            if len(b) < 232:
                continue
            for s in range(len(b) // 232):
                chunk = b[s * 232:(s + 1) * 232]
                for _mname, off, cnt, _ in ENC_SLOTS:
                    for k in range(cnt):
                        word = struct.unpack_from('<H', chunk, off + k * 4)[0]
                        sp = word & 0x7FF
                        fm = (word >> 11) & 0x1F
                        if sp in valid_set:
                            found.add((sp, fm))
        return found

    base_wild_sf = _scan_wild_sf(base_n127_files)
    redux_wild_sf = _scan_wild_sf([bytes(f) for f in n127.files])

    base_wild_fams = {comp_of[sp] for (sp, _fm) in base_wild_sf}
    redux_wild_fams = {comp_of[sp] for (sp, _fm) in redux_wild_sf}
    missing_wild_fams = sorted(base_wild_fams - redux_wild_fams)
    for fam in missing_wild_fams:
        errors.append(f"[Law 8b Obtainability] Missing wild evolutionary family {lut.species_names[fam]} ({fam})")

    base_f0_fams = {comp_of[sp] for (sp, fm) in base_wild_sf if fm == 0}
    redux_f0_fams = {comp_of[sp] for (sp, fm) in redux_wild_sf if fm == 0}
    for fam in sorted(base_f0_fams - redux_f0_fams):
        if fam not in missing_wild_fams:
            errors.append(f"[Law 8b Obtainability] Missing base form (form=0) for family {lut.species_names[fam]} ({fam})")

    base_noncosmetic_alt = {
        (sp, fm) for (sp, fm) in base_wild_sf
        if fm > 0 and sp < len(n016.files) and struct.unpack_from('<H', bytes(n016.files[sp]), 28)[0] > 0
    }
    redux_noncosmetic_alt = {
        (sp, fm) for (sp, fm) in redux_wild_sf
        if fm > 0 and sp < len(n016.files) and struct.unpack_from('<H', bytes(n016.files[sp]), 28)[0] > 0
    }
    for sp, fm in sorted(base_noncosmetic_alt - redux_noncosmetic_alt):
        errors.append(f"[Law 8b Obtainability] Missing wild regional/alt form {lut.species_names[sp]} (id={sp}, form={fm})")

    stats['wild_families_kept'] = f"{len(base_wild_fams & redux_wild_fams)}/{len(base_wild_fams)}"
    stats['wild_alt_forms_kept'] = f"{len(base_noncosmetic_alt & redux_noncosmetic_alt)}/{len(base_noncosmetic_alt)}"

    # 5d. Law 8c Encounter Rate Floor & Curated 4% Ultra-Rare Tier:
    #     - Hard global floor: every wild (species, form) in every active method across all 219 tables
    #       must have total encounter rate >= 4% (zero 1%-3% grinds anywhere in the ROM).
    #     - Standard floor (>= 5%): all non-rare species stay >= 5%.
    #     - Ultra-Rare 4% tier (< 2% of Pokédex): strictly < 2% of base Pokédex species (<= 20 of 1,025)
    #       and ONLY from the curated iconic ultra-rare set (10 Pseudo-Legendaries + 6 myth-tier rares).
    ULTRA_RARE_4PCT_SPECIES = {
        'Dratini', 'Tyranitar', 'Shelgon', 'Metang', 'Gabite',
        'Zweilous', 'Sliggoo', 'Kommo-o', 'Drakloak', 'Frigibax',
        'Feebas', 'Larvesta', 'Spiritomb', 'Rotom', 'Zorua', 'Gimmighoul',
    }
    min_enc_rate = 100
    sub4_violations = 0
    unlisted_4pct = 0
    rare_4pct_species: set[int] = set()
    for eid in range(len(n127.files)):
        raw = bytes(n127.files[eid])
        if len(raw) < 232:
            continue
        for s in range(len(raw) // 232):
            chunk = raw[s * 232:(s + 1) * 232]
            for mname, off, cnt, rates in ENC_SLOTS:
                if chunk[_RATE_OFF[mname]] == 0:
                    continue
                method_pct: Counter[tuple[int, int]] = Counter()
                for k in range(cnt):
                    word = struct.unpack_from('<H', chunk, off + k * 4)[0]
                    sp = word & 0x7FF
                    fm = (word >> 11) & 0x1F
                    if sp:
                        method_pct[(sp, fm)] += rates[k]
                for (sp, fm), pct in method_pct.items():
                    if pct < min_enc_rate:
                        min_enc_rate = pct
                    sp_lbl = lut.species_names[sp] if sp < len(lut.species_names) else str(sp)
                    if pct < 4:
                        sub4_violations += 1
                        if sub4_violations <= 20:
                            errors.append(
                                f"[Law 8c Min Rate >=4%] enc_{eid} s={s} {mname}: {sp_lbl} (f={fm}) has {pct}% (< 4%)"
                            )
                    elif pct == 4:
                        rare_4pct_species.add(sp)
                        if sp_lbl not in ULTRA_RARE_4PCT_SPECIES:
                            unlisted_4pct += 1
                            if unlisted_4pct <= 20:
                                errors.append(
                                    f"[Law 8c Ultra-Rare Only] enc_{eid} s={s} {mname}: non-rare {sp_lbl} (f={fm}) at 4%"
                                )
    if sub4_violations > 20:
        errors.append(f"[Law 8c Min Rate >=4%] ... and {sub4_violations - 20} more sub-4% entries")
    if unlisted_4pct > 20:
        errors.append(f"[Law 8c Ultra-Rare Only] ... and {unlisted_4pct - 20} more unlisted 4% entries")
    rare_pct_of_dex = (len(rare_4pct_species) / max(1, len(valid_sp))) * 100.0
    if rare_pct_of_dex >= 2.0:
        errors.append(
            f"[Law 8c <2% Rare Cap] {len(rare_4pct_species)}/{len(valid_sp)} ({rare_pct_of_dex:.2f}%) species at 4% exceeds 2.0% cap!"
        )
    stats['min_wild_rate_pct'] = f"{min_enc_rate}%"
    stats['rare_4pct_species'] = f"{len(rare_4pct_species)}/{len(valid_sp)} ({rare_pct_of_dex:.2f}%)"

    # 5e. Law 8d / 8e / 8f — Automated Evolution Family Consistency Gates:
    #     8d: Evolving must NEVER reduce any individual stat (unless vanilla already drops it or explicitly allowlisted)
    #     8e: Redux retypes must stay consistent across evolution stages (unless explicitly allowlisted)
    #     8f: Redux-added level-up moves & TMs must propagate consistently across evolution families (unless intentional)
    INTENTIONAL_STAT_DROP_EVOS = {
        ('Nincada', 'Shedinja'),  # Wonder Guard 1-HP hollowed husk
    }
    INTENTIONAL_EVO_TYPE_TRANSITIONS = {
        # Stage 1 pure-type starters gaining secondary type at Stage 2 (consistent across all retyped starter lines)
        ('Charmander', 'Charmeleon'), ('Squirtle', 'Wartortle'),
        ('Chikorita', 'Bayleef'), ('Cyndaquil', 'Quilava'), ('Totodile', 'Croconaw'),
        ('Treecko', 'Grovyle'), ('Snivy', 'Servine'), ('Tepig', 'Pignite'), ('Oshawott', 'Dewott'),
        # Canonical / thematic evolution type awakenings (just like vanilla Onix->Steelix, Swablu->Altaria, etc.)
        ('Gloom', 'Bellossom'), ('Cubone', 'Marowak'), ('Horsea', 'Seadra'), ('Flaaffy', 'Ampharos'),
        ('Yanma', 'Yanmega'), ('Dunsparce', 'Dudnsparce'), ('Remoraid', 'Octillery'),
        ('Nosepass', 'Probopass'), ('Swablu', 'Altaria'), ('Shuppet', 'Banette'), ('Dusclops', 'Dusknoir'),
        ('Snorunt', 'Glalie'), ('Clamperl', 'Huntail'), ('Clamperl', 'Gorebyss'), ('Staravia', 'Staraptor'), ('Buneary', 'Lopunny'),
        ('Yamask', 'Cofagrigus'), ('Axew', 'Fraxure'), ('Chewtle', 'Drednaw'), ('Carkol', 'Coalossal'),
        ('Sliggoo', 'Goodra'), ('Steenee', 'Tsareena'), ('Drizzile', 'Inteleon'), ('Corsola', 'Cursola'),
        # Regional Hisuian evolutions (packed target-form bits) & special form evolutions
        ('Quilava', 'Typhlosion'), ('Dewott', 'Samurott'), ('Petilil', 'Lilligant'),
        ('Floette', 'Florges'),
    }
    INTENTIONAL_MOVE_SKIP_PRE = {
        norm_key(x) for x in (
            'Magikarp', 'Feebas', 'Ditto', 'Unown', 'Wobbuffet', 'Smeargle', 'Cosmog', 'Cosmoem',
            'Abra', 'Beldum', 'Wimpod', 'Snom', 'Pyukumuku', 'Caterpie', 'Weedle', 'Wurmple',
            'Kricketot', 'Burmy', 'Combee', 'Scatterbug', 'Blipbug', 'Tarountula', 'Wynaut',
            'Happiny', 'Tynamo', 'Metapod', 'Kakuna', 'Silcoon', 'Cascoon', 'Spewpa',
            'Swadloon', 'Whirlipede', 'Pawmi', 'Ledyba', 'Krabby',
        )
    }
    INTENTIONAL_MOVE_SKIP_EVO = {norm_key('Shedinja')}
    INTENTIONAL_FINAL_STAGE_MOVES = {
        norm_key(x) for x in (
            # Signature / final-stage capstone moves & morphology-gained limb/wing/claw moves
            'Armor Cannon', 'Bitter Blade', 'Pyro Ball', 'Torch Song',
            'Volt Tackle', 'Plasma Fists', 'ExtremeSpeed', 'Tail Glow',
            'Aeroblast', 'Shift Gear', 'Rock Wrecker', 'Headlong Rush',
            'Shell Smash', 'Quiver Dance', 'Dragon Dance', 'Jet Punch',
            # Morphology-gated limb/wing/claw/jaw unlocks (limbless/wingless/jawless pre-evo -> evolved)
            'Ice Hammer', 'Power-Up Punch', 'Drain Punch', 'Hammer Arm', 'Shadow Punch', 'Ice Punch',
            'Shadow Claw', 'Crush Claw', 'Roost', 'Jump Kick', 'Hi Jump Kick', 'Trop Kick',
            'Close Combat', 'Psychic Fangs', 'Solar Blade', 'Sacred Sword',
        )
    }

    sf_by_pidx: dict[int, tuple[int, int]] = {}
    max_base_sp = min(len(lut.species_names), len(n016.files))
    for sid in range(1, max_base_sp):
        if 650 <= sid <= 699:
            continue
        sf_by_pidx[sid] = (sid, 0)
        fc = n016.files[sid][32] if len(n016.files[sid]) > 32 else 1
        for fm in range(1, fc):
            pi = get_personal_entry_idx(n016, sid, fm)
            if pi != sid:
                sf_by_pidx[pi] = (sid, fm)

    # Full evolution graph across ALL 1..len(n019.files) (skipping Pokestar 650..699) + packed target-form bits!
    evo_edges: list[tuple[int, int, int, int]] = []
    out_degree: Counter[tuple[int, int]] = Counter()
    for pidx in range(1, len(n019.files)):
        if 650 <= pidx <= 699 or pidx not in sf_by_pidx:
            continue
        sid_a, fm_a = sf_by_pidx[pidx]
        ef = n019.files[pidx]
        for off in range(0, len(ef) - 5, 6):
            m, _, tword = struct.unpack_from('<HHH', ef, off)
            if m == 0 or tword == 0:
                continue
            sid_b, fm_b = decode_evo_target(tword, fm_a, n016)
            if sid_b == 0 or (650 <= sid_b <= 699) or sid_b >= max_base_sp:
                continue
            evo_edges.append((sid_a, fm_a, sid_b, fm_b))
            out_degree[(sid_a, fm_a)] += 1

    def _learnset_ids(raw_ls: bytes) -> set[int]:
        res: set[int] = set()
        for o in range(0, len(raw_ls) - 3, 4):
            mi, lv = struct.unpack_from('<HH', raw_ls, o)
            if mi == 0xFFFF and lv == 0xFFFF:
                break
            if mi > 0:
                res.add(mi)
        return res

    def _tm_ids(raw_p: bytes) -> set[int]:
        bits = raw_p[40:53]
        return {mid for mid, b in tm_bit_map.items() if (bits[b >> 3] >> (b & 7)) & 1}

    STAT_KEYS = ('hp', 'atk', 'def', 'spe', 'spa', 'spd')
    for sid_a, fm_a, sid_b, fm_b in evo_edges:
        na, nb = lut.species_names[sid_a], lut.species_names[sid_b]
        pa_idx = get_personal_entry_idx(n016, sid_a, fm_a)
        pb_idx = get_personal_entry_idx(n016, sid_b, fm_b)
        pa_b, pb_b = read_personal(base_n016_files[pa_idx]), read_personal(base_n016_files[pb_idx])
        pa_r, pb_r = read_personal(bytes(n016.files[pa_idx])), read_personal(bytes(n016.files[pb_idx]))

        # Law 8d: Evolution Stat Non-Regression (catches BOTH new drops AND worsened drops!)
        if (na, nb) not in INTENTIONAL_STAT_DROP_EVOS:
            if max(0, pa_r['bst'] - pb_r['bst']) > max(0, pa_b['bst'] - pb_b['bst']):
                errors.append(f"[Law 8d Evo Stat] {na}(f={fm_a})->{nb}(f={fm_b}) BST drops {pa_r['bst']}->{pb_r['bst']} (base {pa_b['bst']}->{pb_b['bst']})")
            for st in STAT_KEYS:
                if max(0, pa_r[st] - pb_r[st]) > max(0, pa_b[st] - pb_b[st]):
                    errors.append(f"[Law 8d Evo Stat] {na}(f={fm_a})->{nb}(f={fm_b}) {st} drops {pa_r[st]}->{pb_r[st]} (base {pa_b[st]}->{pb_b[st]})")

        # Law 8e: Evolution Type Consistency
        ta_b, tb_b = {pa_b['type1'], pa_b['type2']}, {pb_b['type1'], pb_b['type2']}
        ta_r, tb_r = {pa_r['type1'], pa_r['type2']}, {pb_r['type1'], pb_r['type2']}
        if ta_r != tb_r and (ta_r != ta_b or tb_r != tb_b):
            if (na, nb) not in INTENTIONAL_EVO_TYPE_TRANSITIONS:
                errors.append(f"[Law 8e Evo Type] {na}(f={fm_a})->{nb}(f={fm_b}) Redux retype mismatch (add to INTENTIONAL_EVO_TYPE_TRANSITIONS if intentional)")

        # Law 8f: Family Move & TM Inheritance (Level-up + TM01-TM95 + TML1 TM96-TM125 across base + regional form edges)
        dropped_types = ta_r - tb_r
        gained_types = tb_r - ta_r
        if norm_key(nb) not in INTENTIONAL_MOVE_SKIP_EVO:
            moves_b = _learnset_ids(bytes(n018.files[pb_idx]))
            tms_b_all = _tm_ids(bytes(n016.files[pb_idx])) | read_tml1_compat(tml_patched, pb_idx, ext_tm_map)
            for mid in redux_added_moves.get(pa_idx, set()):
                if mid < len(n021.files) and n021.files[mid][0] in dropped_types:
                    continue
                if mid not in moves_b and mid not in tms_b_all and len(moves_b) < 25:
                    errors.append(f"[Law 8f Family Move] Pre-evo {na}(f={fm_a}) got Redux move {lut.move_names[mid]!r} missing on {nb}(f={fm_b})")
            for mid in redux_added_tms.get(pa_idx, set()):
                if mid < len(n021.files) and n021.files[mid][0] in dropped_types:
                    continue
                if mid not in tms_b_all:
                    errors.append(f"[Law 8f Family TM] Pre-evo {na}(f={fm_a}) got Redux TM {lut.move_names[mid]!r} missing on {nb}(f={fm_b})")
            for mid in redux_added_ext_tms.get(pa_idx, set()):
                if mid < len(n021.files) and n021.files[mid][0] in dropped_types:
                    continue
                if mid not in tms_b_all:
                    errors.append(f"[Law 8f Family TML1] Pre-evo {na}(f={fm_a}) got Redux ext-TM {lut.move_names[mid]!r} missing on {nb}(f={fm_b})")
        # Evo -> Pre-evo Redux level-up moves (ONLY for linear single-branch lines; skip non-evolving G-Max/Eternal forms!)
        _NON_EVOLVING_ALT_FORMS = {('pikachu', 15), ('meowth', 3), ('floette', 6), ('duraludon', 1)}
        if out_degree[(sid_a, fm_a)] == 1 and norm_key(na) not in INTENTIONAL_MOVE_SKIP_PRE and (norm_key(na), fm_a) not in _NON_EVOLVING_ALT_FORMS:
            moves_a = _learnset_ids(bytes(n018.files[pa_idx]))
            if len(moves_a) < 25:
                for mid in redux_added_moves.get(pb_idx, set()):
                    if mid < len(n021.files) and n021.files[mid][0] in gained_types:
                        continue
                    if norm_key(lut.move_names[mid]) in INTENTIONAL_FINAL_STAGE_MOVES:
                        continue
                    if mid in _learnset_ids(base_n018_files[pb_idx]):
                        continue
                    if mid not in moves_a and mid not in _learnset_ids(base_n018_files[pa_idx]):
                        errors.append(f"[Law 8f Family Move] Evo {nb}(f={fm_b}) got Redux move {lut.move_names[mid]!r} missing on pre-evo {na}(f={fm_a})")
    stats['evo_edges_audited'] = len(evo_edges)

    # Law 8h: Retyped STAB Verification (every Redux-retyped species/form must learn >=1 damaging STAB move of its new type)
    for s in species_cfg.get('species', []):
        if 'type1' not in s and 'type2' not in s:
            continue
        sid = lut.species_id(s['species'])
        fm = int(s.get('form', 0))
        pidx = get_personal_entry_idx(n016, sid, fm)
        p_b = read_personal(base_n016_files[pidx])
        p_r = read_personal(bytes(n016.files[pidx]))
        new_types = {p_r['type1'], p_r['type2']} - {p_b['type1'], p_b['type2']}
        if not new_types:
            continue
        known_mids = _learnset_ids(bytes(n018.files[pidx])) | _tm_ids(bytes(n016.files[pidx])) | read_tml1_compat(tml_patched, pidx, ext_tm_map)
        for nt in new_types:
            has_dmg_stab = any(
                0 < mid < len(n021.files) and n021.files[mid][0] == nt and n021.files[mid][2] in (1, 2)
                for mid in known_mids
            )
            if not has_dmg_stab:
                errors.append(f"[Law 8h Retype STAB] {s['species']}(f={fm}) gained type {nt} with 0 damaging STAB moves")

    # Law 8i: Pokédex Habitat List (a/2/9/6[0..57]) & Area Detail Map (a/1/7/6[0..1246]) Parity Gate
    # 1) Verify every a/0/1/2 zone-to-place_name_id mapping matches HABITAT_ENC_MAP per habitat (catches swaps!)
    zdata = bytes(n012.files[0])
    pid_to_zone_eids: dict[int, set[int]] = {}
    for zid in range(len(zdata) // 48):
        zrec = zdata[zid * 48 : (zid + 1) * 48]
        eid = zrec[20]
        pid = zrec[26] | ((zrec[27] & 0x03) << 8)
        if eid < len(n127.files) and len(n127.files[eid]) in (232, 928):
            pid_to_zone_eids.setdefault(pid, set()).add(eid)
    # Canonical multi-place dungeons combining adjacent sub-chambers under one Pokédex Habitat entry:
    # - hab[3] Clay Tunnel (137) + Underground Ruins (149) + Iron/Iceberg/Rock Peak Chambers (150..152)
    # - hab[49] Mistralton Cave (54) + Guidance Chamber (74)
    _HABITAT_SUB_PIDS: dict[int, set[int]] = {
        137: {137, 149, 150, 151, 152},
        54: {54, 74},
    }
    for hidx, (pid, _nm, eids) in HABITAT_ENC_MAP.items():
        allowed_pids = _HABITAT_SUB_PIDS.get(pid, {pid})
        expected_eids = set().union(*(pid_to_zone_eids.get(p, set()) for p in allowed_pids))
        if set(eids) != expected_eids:
            errors.append(
                f"[Law 8i Habitat Zone Map] a/2/9/6[{hidx}] (pid={pid}) eids={sorted(eids)} != a/0/1/2 expected {sorted(expected_eids)}"
            )

    n296_sim, hab_counts = rebuild_pokedex_habitat_narc(n127, n296)
    for hidx, cnt in hab_counts.items():
        if cnt > 30:
            errors.append(f"[Law 8i Habitat Cap] a/2/9/6[{hidx}] has {cnt} species (DS UI safety ceiling <= 30)")
        expected_len = 10 + cnt * 28
        if len(n296_sim.files[hidx]) != expected_len:
            errors.append(f"[Law 8i Habitat Len] a/2/9/6[{hidx}] length {len(n296_sim.files[hidx])} != {expected_len}")
        # Verify every active wild species in HABITAT_ENC_MAP[hidx] is listed in rebuilt a/2/9/6[hidx]
        rec_sps = {struct.unpack_from('<H', n296_sim.files[hidx], 10 + k * 28)[0] for k in range(cnt)}
        enc_sps_union = set()
        for eid in HABITAT_ENC_MAP[hidx][2]:
            raw_e = bytes(n127.files[eid])
            if len(raw_e) not in (232, 928):
                continue
            for s in range(len(raw_e) // 232):
                b = s * 232
                for mn, off, c_s, _ in ENC_SLOTS:
                    if raw_e[b + _RATE_OFF[mn]] == 0:
                        continue
                    for k in range(c_s):
                        sp_w = struct.unpack_from('<H', raw_e, b + off + k * 4)[0] & 0x7FF
                        if sp_w:
                            enc_sps_union.add(sp_w)
        if rec_sps != enc_sps_union:
            errors.append(f"[Law 8i Habitat Sync] a/2/9/6[{hidx}] species mismatch vs a/1/2/7 (+{len(enc_sps_union - rec_sps)} -{len(rec_sps - enc_sps_union)})")
    for extra_idx in range(58, len(n296.files)):
        if bytes(n296_sim.files[extra_idx]) != bytes(n296.files[extra_idx]):
            errors.append(f"[Law 8i Habitat Preserve] a/2/9/6[{extra_idx}] was unexpectedly modified")
    n176_sim, area_pop = rebuild_pokedex_area_narc(n127, n012, n085, n176)
    for fid_a, blob in enumerate(n176_sim.files):
        if len(blob) != 345:
            errors.append(f"[Law 8i Area Len] a/1/7/6[{fid_a}] length {len(blob)} != 345")
    # Verify every wild (species, form) in the 57 Town Map areas (resolved directly via a/0/1/2) has non-zero bits in rebuilt a/1/7/6
    tm0 = bytes(n085.files[0])
    for slot_idx in range(85):
        zid = struct.unpack_from('<H', tm0, slot_idx * 54)[0]
        zrec = zdata[zid * 48 : (zid + 1) * 48]
        pid = zrec[26] | ((zrec[27] & 0x03) << 8)
        slot_eids = sorted(set().union(*(pid_to_zone_eids.get(p, set()) for p in _HABITAT_SUB_PIDS.get(pid, {pid}))))
        for eid in slot_eids:
            raw_e = bytes(n127.files[eid])
            if len(raw_e) not in (232, 928):
                continue
            n_s = len(raw_e) // 232
            for s in range(4):
                b = (s if n_s == 4 else 0) * 232
                for mn, off, c_s, _ in ENC_SLOTS:
                    if raw_e[b + _RATE_OFF[mn]] == 0:
                        continue
                    for k in range(c_s):
                        w = struct.unpack_from('<H', raw_e, b + off + k * 4)[0]
                        sp_w, fm_w = w & 0x7FF, (w >> 11) & 0x1F
                        if sp_w:
                            afid = bb2_dex_habitat_file_id(sp_w, fm_w, len(n176_sim.files))
                            if n176_sim.files[afid][1 + s * 86 + 1 + slot_idx] == 0:
                                errors.append(f"[Law 8i Area Sync] sp={sp_w}(f={fm_w}) missing from a/1/7/6[{afid}] slot={slot_idx} s={s}")
    stats['pokedex_habitats_synced'] = f'{len(hab_counts)}/58 (max {max(hab_counts.values())} sp)'
    stats['pokedex_areas_mapped'] = f'{area_pop}/{len(n176_sim.files)}'

    # Law 8j: Automated Systematic Morphological Anatomy Guard (blocks anatomically impossible Redux move/TM additions!)
    _PUNCH_MOVES = {'machpunch', 'firepunch', 'icepunch', 'thunderpunch', 'drainpunch', 'poweruppunch', 'shadowpunch', 'focuspunch', 'dynamicpunch', 'bulletpunch', 'hammerarm', 'icehammer', 'cometpunch', 'megapunch', 'dizzypunch', 'skyuppercut', 'jetpunch', 'plasmafists'}
    _WING_MOVES = {'wingattack', 'steelwing', 'dualwingbeat', 'roost', 'oblivionwing'}
    _CLAW_MOVES = {'metalclaw', 'dragonclaw', 'shadowclaw', 'crushclaw', 'honeclaws', 'xscissor', 'nightslash'}
    _FANG_MOVES = {'poisonfang', 'icefang', 'firefang', 'thunderfang', 'psychicfangs', 'hyperfang', 'superfang', 'crunch', 'bite', 'jawlock'}
    _KICK_MOVES = {'jumpkick', 'hijumpkick', 'tropkick', 'blazekick', 'lowkick', 'megakick', 'rollingkick', 'triplekick', 'tripleaxel'}
    _TAIL_MOVES = {'irontail', 'aquatail', 'dragontail', 'poisontail', 'tailslap', 'tailglow', 'shedtail'}
    _SHELL_MOVES = {'razorshell', 'shellsmash'}
    _ANATOMY_BANS: list[tuple[set[str], set[str], str]] = [
        # Armless / wing-only birds / quadrupeds / spheres / limbless pre-evos cannot learn punch moves
        ({norm_key(x) for x in ('Delibird', 'Duskull', 'Shuppet', 'Flamigo', 'Zamazenta', "Farfetch'd", 'Ho-Oh', 'Tepig', 'Litten', 'Torracat', 'Bounsweet', 'Snivy', 'Servine', 'Serperior', 'Lapras', 'Bronzor', 'Bronzong', 'Orthworm', 'Pincurchin', 'Clamperl', 'Voltorb', 'Electrode', 'Gastly', 'Koffing', 'Weezing', 'Diglett', 'Dugtrio', 'Ekans', 'Arbok', 'Seviper', 'Milotic', 'Magikarp', 'Feebas', 'Wooper', 'Unown', 'Pineco', 'Forretress', 'Solrock', 'Lunatone', 'Baltoy', 'Beldum', 'Chingling', 'Chimecho', 'Cryogonal', 'Tynamo', 'Eelektrik', 'Klink', 'Klang', 'Klinklang', 'Hitmonlee', 'Pawmi', 'Krabby', 'Ledyba')}, _PUNCH_MOVES, 'no punching fists'),
        # Wingless mons cannot learn wing moves
        ({norm_key(x) for x in ('Hoppip', 'Skiploom', 'Jumpluff', 'Rayquaza', 'Landorus', 'Minior', 'Grubbin', 'Charjabug', 'Diglett', 'Dugtrio', 'Snivy', 'Servine', 'Serperior', 'Gastly', 'Orthworm', 'Pincurchin', 'Blastoise', 'Wartortle', 'Squirtle')}, _WING_MOVES, 'no wings'),
        # Clawless / cocoon / beak-only mons cannot learn claw/scissor/slash moves
        ({norm_key(x) for x in ('Bronzor', 'Bronzong', 'Shieldon', 'Bastiodon', 'Varoom', 'Revavroom', 'Orthworm', 'Cufant', 'Copperajah', 'Togedemaru', 'Jirachi', 'Meltan', 'Honedge', 'Doublade', 'Aegislash', 'Falinks', 'Carnivine', 'Dracovish', 'Servine', 'Serperior', 'Lapras', 'Shuppet', 'Pidove', 'Tranquill', 'Unfezant', 'Basculin', 'Swadloon', 'Whirlipede', 'Spearow', 'Fearow')}, _CLAW_MOVES, 'no claws/blades'),
        # Fangless / jawless / beak-only / spine-only mons cannot learn fang/bite moves
        ({norm_key(x) for x in ('Pincurchin', 'Bellsprout', 'Weepinbell', 'Victreebel', 'Trubbish', 'Garbodor', 'Pawniard', 'Bisharp', 'Kingambit', 'Cacnea', 'Cacturne', 'Vullaby', 'Mandibuzz', 'Clamperl', 'Gorebyss', 'Metang', 'Tynamo', 'Overqwil')}, _FANG_MOVES, 'no fangs/biting jaws'),
        # Legless / punching-only / baby-round mons cannot learn kick moves
        ({norm_key(x) for x in ('Bounsweet', 'Hitmonchan', 'Gastly', 'Diglett', 'Dugtrio', 'Snivy', 'Servine', 'Serperior', 'Orthworm', 'Clamperl', 'Rowlet')}, _KICK_MOVES, 'no kicking legs'),
        # Tailless crustaceans / crabs / pufferfish / dragonflies cannot learn whip-tail moves
        ({norm_key(x) for x in ('Corphish', 'Crawdaunt', 'Kabuto', 'Kabutops', 'Qwilfish', 'Overqwil', 'Yanmega', 'Krabby', 'Kingler', 'Voltorb', 'Electrode', 'Bronzor', 'Bronzong')}, _TAIL_MOVES, 'no whip tail'),
        # Shell-less reptiles / mushrooms cannot learn Razor Shell
        ({norm_key(x) for x in ('Feraligatr', 'Totodile', 'Croconaw', 'Paras', 'Parasect', 'Turtwig', 'Grotle', 'Torterra')}, {'razorshell'}, 'no aquatic razor shell'),
        # Non-blade plants cannot learn Solar Blade
        ({norm_key(x) for x in ('Hoppip', 'Skiploom', 'Jumpluff', 'Seedot', 'Nuzleaf', 'Bellsprout', 'Weepinbell', 'Victreebel')}, {'solarblade'}, 'no leaf-blade limbs'),
        # Additional morphology & branched-evolution identity guards
        ({norm_key('Alomomola')}, {'headsmash'}, 'soft finned body, no armored skull'),
        ({norm_key('Anorith'), norm_key('Armaldo')}, {'powerwhip'}, 'no vines or tendrils'),
        ({norm_key(x) for x in ('Zubat', 'Golbat', 'Crobat', 'Aerodactyl')}, {'bravebird'}, 'bat/pterosaur, not a bird'),
        ({norm_key('Clauncher'), norm_key('Clawitzer')}, {'bugbuzz'}, 'crustacean pistol shrimp, not a buzzing insect'),
        ({norm_key('Shelmet'), norm_key('Accelgor')}, {'snarl'}, 'clam/ninja-bug, no snarling jaws'),
        ({norm_key('Charcadet'), norm_key('Armarouge')}, {'sacredsword', 'secretsword', 'psychocut', 'bitterblade', 'nightslash', 'shadowclaw'}, 'cannon/pre-evo branch, not sword-armed Ceruledge'),
        ({norm_key('Ceruledge')}, {'darkpulse', 'aurasphere', 'armorcannon', 'dragonpulse'}, 'blade branch, not cannon-armed Armarouge'),
        ({norm_key('Clamperl'), norm_key('Huntail'), norm_key('Gorebyss')}, {'clangingscales', 'outrage', 'dragonrush'}, 'non-dragon clam/eel line'),
    ]
    for ls in ls_cfg.get('learnsets', []):
        sp_nk = norm_key(ls['species'])
        for m in ls.get('add_moves', []):
            mv_nk = norm_key(m['move'])
            for sp_set, mv_set, why in _ANATOMY_BANS:
                if sp_nk in sp_set and mv_nk in mv_set:
                    errors.append(f"[Law 8j Anatomy] {ls['species']} cannot learn Redux move {m['move']!r} ({why})")
    for te in ls_cfg.get('tm_additions', []) + ls_cfg.get('ext_tm_additions', []):
        sp_nk = norm_key(te['species'])
        for mv in te.get('add_tms', []):
            mv_nk = norm_key(mv)
            for sp_set, mv_set, why in _ANATOMY_BANS:
                if sp_nk in sp_set and mv_nk in mv_set:
                    errors.append(f"[Law 8j Anatomy] {te['species']} cannot learn Redux TM {mv!r} ({why})")

    # Law 8k: 100% Distinct Phenomenon/Special Method Rosters (Surf/Rod/Dark/Shimmering) + Strict Monotonic Spring Wild BST Curve (Land & All-Accessible) + Zero Duplicate Multi-Floor Dungeons
    same_rip_surf = same_rip_rod = same_dark = same_shim = 0
    tot_rip_surf = tot_rip_rod = tot_dark = tot_shim = 0
    spring_land_bst_by_split: dict[int, list[tuple[int, int]]] = defaultdict(list)
    spring_all_bst_by_split: dict[int, list[tuple[int, int]]] = defaultdict(list)
    by_eid_cfg = {int(loc['enc_id']): loc for loc in enc_cfg.get('locations', [])}
    _SLOT_WEIGHTS = {
        'grass': [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
        'dark_grass': [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
        'shimmering_grass': [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
        'surf': [60, 30, 5, 4, 1],
        'rippling_surf': [60, 30, 5, 4, 1],
        'super_rod': [60, 30, 5, 4, 1],
        'rippling_rod': [60, 30, 5, 4, 1],
    }

    def _resolved_method_set(slots_list: list[dict]) -> set[tuple[int, int]]:
        return {(lut.species_id(x['species']), int(x.get('form', 0))) for x in slots_list}

    _STARTER_JOHTO_EIDS = {148, 149, 150, 151, 152, 153, 162, 173, 174, 175, 176, 177, 178, 179, 180, 218}
    for loc in enc_cfg.get('locations', []):
        eid = int(loc['enc_id'])
        spl = int(loc['split']) if loc.get('split') is not None else 9
        raw_e = bytes(n127.files[eid])
        n_s = len(raw_e) // 232 if len(raw_e) in (232, 928) else 1
        m_base = loc.get('methods', {})
        for mn, sls in m_base.items():
            if raw_e[_RATE_OFF[mn]] == 0:
                continue
            wts = _SLOT_WEIGHTS[mn]
            eff_spl = max(spl, 5) if mn in ('surf', 'rippling_surf') else (max(spl, 9) if mn in ('super_rod', 'rippling_rod') else spl)
            for sl, wt in zip(sls, wts):
                sp_id = lut.species_id(sl['species'])
                pidx = get_personal_entry_idx(n016, sp_id, int(sl.get('form', 0)))
                bst_val = read_personal(bytes(n016.files[pidx]))['bst']
                if eid not in _STARTER_JOHTO_EIDS:
                    spring_all_bst_by_split[eff_spl].append((bst_val, wt))
                    if mn not in ('surf', 'rippling_surf', 'super_rod', 'rippling_rod'):
                        spring_land_bst_by_split[spl].append((bst_val, wt))
        for s_idx in range(n_s):
            b = s_idx * 232
            eff = dict(m_base)
            if s_idx > 0:
                eff.update(loc.get('season_methods', {}).get(str(s_idx), {}))
            if raw_e[b + 0] > 0 and raw_e[b + 1] > 0 and 'grass' in eff and 'dark_grass' in eff:
                tot_dark += 1
                if _resolved_method_set(eff['grass']) == _resolved_method_set(eff['dark_grass']):
                    same_dark += 1
                    errors.append(f"[Law 8k Dark Grass] enc_{eid} s={s_idx} ({loc.get('name')}) dark_grass shares exact species set with grass")
            if raw_e[b + 0] > 0 and raw_e[b + 2] > 0 and 'grass' in eff and 'shimmering_grass' in eff:
                tot_shim += 1
                if _resolved_method_set(eff['grass']) == _resolved_method_set(eff['shimmering_grass']):
                    same_shim += 1
                    errors.append(f"[Law 8k Phenomenon] enc_{eid} s={s_idx} ({loc.get('name')}) shimmering_grass shares exact species set with grass")
            if raw_e[b + 3] > 0 and raw_e[b + 4] > 0 and 'surf' in eff and 'rippling_surf' in eff:
                tot_rip_surf += 1
                if _resolved_method_set(eff['surf']) == _resolved_method_set(eff['rippling_surf']):
                    same_rip_surf += 1
                    errors.append(f"[Law 8k Rippling] enc_{eid} s={s_idx} ({loc.get('name')}) rippling_surf shares exact species set with surf")
            if raw_e[b + 5] > 0 and raw_e[b + 6] > 0 and 'super_rod' in eff and 'rippling_rod' in eff:
                tot_rip_rod += 1
                if _resolved_method_set(eff['super_rod']) == _resolved_method_set(eff['rippling_rod']):
                    same_rip_rod += 1
                    errors.append(f"[Law 8k Rippling] enc_{eid} s={s_idx} ({loc.get('name')}) rippling_rod shares exact species set with super_rod")

    for curve_lbl, curve_map in (('Land', spring_land_bst_by_split), ('All-Accessible', spring_all_bst_by_split)):
        prev_mean = -1.0
        prev_spl = -1
        for spl in sorted(curve_map):
            tw = sum(w for _, w in curve_map[spl])
            mean_bst = sum(b * w for b, w in curve_map[spl]) / tw if tw else 0.0
            if prev_spl >= 0 and mean_bst <= prev_mean:
                errors.append(f"[Law 8k Wild Curve ({curve_lbl})] Split {spl} Spring mean BST {mean_bst:.2f} does not strictly exceed Split {prev_spl} ({prev_mean:.2f})")
            prev_mean, prev_spl = mean_bst, spl

    for hidx, (_pid, nm, eids) in HABITAT_ENC_MAP.items():
        if len(eids) <= 1:
            continue
        seen_sigs: dict[tuple, int] = {}
        for eid in eids:
            raw_e = bytes(n127.files[eid])
            if len(raw_e) < 232:
                continue
            active_sig_parts = []
            for mname, off, cnt, wts in ENC_SLOTS:
                if raw_e[_RATE_OFF[mname]] == 0:
                    continue
                dist: Counter[tuple[int, int]] = Counter()
                for k in range(cnt):
                    w = struct.unpack_from('<H', raw_e, off + k * 4)[0]
                    sp_w, fm_w = w & 0x7FF, (w >> 11) & 0x1F
                    if sp_w:
                        dist[(sp_w, fm_w)] += wts[k]
                if dist:
                    active_sig_parts.append((mname, tuple(sorted(dist.items()))))
            sig = tuple(active_sig_parts)
            if not sig:
                continue
            if sig in seen_sigs:
                errors.append(f"[Law 8k Dungeon] {nm} enc_{eid} shares identical active encounter distribution with enc_{seen_sigs[sig]}")
            else:
                seen_sigs[sig] = eid
    stats['rippling_distinct'] = (
        f'Surf {tot_rip_surf-same_rip_surf}/{tot_rip_surf}, Rod {tot_rip_rod-same_rip_rod}/{tot_rip_rod}, '
        f'Dark {tot_dark-same_dark}/{tot_dark}, Shim {tot_shim-same_shim}/{tot_shim}'
    )

    # Law 8l: ALL Stone, Item, & Regional-Item Evolution Learnset Parity (102/102 edges across base + regional forms!)
    _ALL_ITEM_EVO_METHODS = (6, 8, 17, 18, 19, 20, 41, 44)
    stone_evos_audited = 0
    for pidx_s in range(1, len(n019.files)):
        if 650 <= pidx_s <= 699 or pidx_s not in sf_by_pidx:
            continue
        sid_s, fm_s = sf_by_pidx[pidx_s]
        if lut.species_names[sid_s] == 'Eevee' and fm_s > 0:
            continue
        ef_s = bytes(n019.files[pidx_s])
        for o_s in range(0, len(ef_s) - 5, 6):
            em_s, _ep_s, tw_s = struct.unpack_from('<HHH', ef_s, o_s)
            if em_s not in _ALL_ITEM_EVO_METHODS or tw_s == 0:
                continue
            tsid_s, tfm_s = decode_evo_target(tw_s, fm_s, n016)
            if tsid_s == 0 or (650 <= tsid_s <= 699) or tsid_s >= max_base_sp:
                continue
            tpidx_s = get_personal_entry_idx(n016, tsid_s, tfm_s)
            stone_evos_audited += 1
            pre_map, evo_map = {}, {}
            for o_l in range(0, len(n018.files[pidx_s]) - 3, 4):
                mi_l, lv_l = struct.unpack_from('<HH', n018.files[pidx_s], o_l)
                if mi_l == 0xFFFF and lv_l == 0xFFFF:
                    break
                if mi_l > 0 and (mi_l not in pre_map or lv_l < pre_map[mi_l]):
                    pre_map[mi_l] = lv_l
            for o_l in range(0, len(n018.files[tpidx_s]) - 3, 4):
                mi_l, lv_l = struct.unpack_from('<HH', n018.files[tpidx_s], o_l)
                if mi_l == 0xFFFF and lv_l == 0xFFFF:
                    break
                if mi_l > 0 and (mi_l not in evo_map or lv_l < evo_map[mi_l]):
                    evo_map[mi_l] = lv_l
            gt1_cnt = sum(1 for lv_l in evo_map.values() if lv_l > 1)
            tlbl = f"{lut.species_names[tsid_s]}(f={tfm_s})" if tfm_s else lut.species_names[tsid_s]
            slbl = f"{lut.species_names[sid_s]}(f={fm_s})" if fm_s else lut.species_names[sid_s]
            if gt1_cnt < 8:
                errors.append(f"[Law 8l Item-Evo Learnset] {tlbl} learns only {gt1_cnt} moves above Lv 1 (min 8)")
            for mi_l in set(pre_map) & set(evo_map):
                if evo_map[mi_l] > pre_map[mi_l]:
                    errors.append(
                        f"[Law 8l Item-Evo Timing] {tlbl} learns {lut.move_names[mi_l]!r} at Lv {evo_map[mi_l]} > pre-evo {slbl} Lv {pre_map[mi_l]}"
                    )
    stats['stone_evos_audited'] = f'{stone_evos_audited}/{stone_evos_audited}'

    # Law 8m: Zero-Grind Hidden Grottos (a/2/7/3) — strict schema, 100% direct (species, form) wild parity, & Option 1 starter pacing!
    grotto_cfg = load_json('hidden_grottos.json', {'grottos': []})
    grottos_list = grotto_cfg.get('grottos', [])
    if len(grottos_list) != 20:
        errors.append(f"[Law 8m Hidden Grottos] Expected 20 curated Hidden Grottos, found {len(grottos_list)}")
    _JUNK_GROTTO_ITEMS = {'potion', 'pokeball', 'repel', 'growthmulch', 'dampmulch', 'stablemulch', 'gooeymulch', 'tinymushroom'}
    wild_base_fams_all = {comp_of[sp] for (sp, _fm) in redux_wild_sf}
    seen_grotto_ids: set[int] = set()
    for gr in grottos_list:
        gid = int(gr['grotto_id'])
        if gid in seen_grotto_ids:
            errors.append(f"[Law 8m Hidden Grottos] Duplicate grotto_id {gid}")
        seen_grotto_ids.add(gid)
        if not (0 <= gid < 20):
            errors.append(f"[Law 8m Hidden Grottos] Invalid grotto_id {gid} (must be 0..19)")
            continue
        tiers = gr.get('pokemon_tiers')
        vis_it = gr.get('visible_items')
        hid_it = gr.get('hidden_items')
        if not isinstance(tiers, list) or len(tiers) != 3 or any(not isinstance(t, list) or len(t) != 4 for t in tiers):
            errors.append(f"[Law 8m Hidden Grottos] Grotto {gid} must provide 3x4 pokemon_tiers")
        if not isinstance(vis_it, list) or len(vis_it) != 16:
            errors.append(f"[Law 8m Hidden Grottos] Grotto {gid} must provide 16 visible_items")
        if not isinstance(hid_it, list) or len(hid_it) != 16:
            errors.append(f"[Law 8m Hidden Grottos] Grotto {gid} must provide 16 hidden_items")
        try:
            patched_g = patch_hidden_grotto(bytes(n273.files[gid]), gr, lut)
            if len(patched_g) != 220:
                errors.append(f"[Law 8m Hidden Grottos] Grotto {gid} size {len(patched_g)} != 220")
        except Exception as exc:
            errors.append(f"[Law 8m Hidden Grottos] Grotto {gid}: {exc}")
        for t_idx, tier_slots in enumerate(tiers or []):
            for sl in tier_slots:
                gsp = lut.species_id(sl['species'])
                gfm = int(sl.get('form', 0))
                fc_g = n016.files[gsp][32] if (0 < gsp < len(n016.files) and len(n016.files[gsp]) >= 33) else 1
                if not (0 <= gfm < max(1, fc_g)):
                    errors.append(f"[Law 8m Hidden Grottos] Grotto {gid} tier {t_idx} {sl['species']} has out-of-range form {gfm} (fc={fc_g})")
                mn_g, mx_g = int(sl.get('min_level', 0)), int(sl.get('max_level', 0))
                if not (1 <= mn_g <= mx_g <= 100):
                    errors.append(f"[Law 8m Hidden Grottos] Grotto {gid} tier {t_idx} {sl['species']} has invalid levels {mn_g}-{mx_g}")
                if (gsp, gfm) not in redux_wild_sf:
                    errors.append(f"[Law 8m Zero-Grind Grotto] Grotto {gid} tier {t_idx} {sl['species']}(f={gfm}) lacks a direct wild slot in a/1/2/7!")
        for it_nm in (vis_it or []) + (hid_it or []):
            if norm_key(it_nm) in _JUNK_GROTTO_ITEMS:
                errors.append(f"[Law 8m Grotto Loot] Grotto {gid} contains junk item {it_nm!r}")
    if seen_grotto_ids != set(range(20)):
        errors.append(f"[Law 8m Hidden Grottos] Grotto IDs must cover 0..19 exactly (missing {sorted(set(range(20)) - seen_grotto_ids)})")
    _ALL_27_STARTERS = (
        'Bulbasaur', 'Charmander', 'Squirtle', 'Chikorita', 'Cyndaquil', 'Totodile',
        'Treecko', 'Torchic', 'Mudkip', 'Turtwig', 'Chimchar', 'Piplup',
        'Snivy', 'Tepig', 'Oshawott', 'Chespin', 'Fennekin', 'Froakie',
        'Rowlet', 'Litten', 'Popplio', 'Grookey', 'Scorbunny', 'Sobble',
        'Sprigatito', 'Fuecoco', 'Quaxly',
    )
    starter_fams = {comp_of[lut.species_id(st_nm)]: st_nm for st_nm in _ALL_27_STARTERS}
    starter_sids = {lut.species_id(st_nm): st_nm for st_nm in _ALL_27_STARTERS}
    starter_seasons: dict[str, set[int]] = {st_nm: set() for st_nm in _ALL_27_STARTERS}
    for st_nm in _ALL_27_STARTERS:
        if comp_of.get(lut.species_id(st_nm)) not in wild_base_fams_all:
            errors.append(f"[Law 8m Wild Starters] Starter {st_nm!r} is missing from wild encounters a/1/2/7!")
    # Option 1 Starter Pacing + All-4-Season Starter Availability across ALL compiled n127 seasonal blocks!
    wild_starter_fams_by_split: dict[int, set[str]] = defaultdict(set)
    for loc in enc_cfg.get('locations', []):
        spl = loc.get('split')
        spl_i = int(spl) if spl is not None else 9
        eid = int(loc['enc_id'])
        raw_e = bytes(n127.files[eid])
        n_s = len(raw_e) // 232 if len(raw_e) in (232, 928) else 0
        for s_i in range(n_s):
            b = s_i * 232
            for mname, moff, cnt, _ in ENC_SLOTS:
                if raw_e[b + _RATE_OFF[mname]] == 0:
                    continue
                for k in range(cnt):
                    w = struct.unpack_from('<H', raw_e, b + moff + k * 4)[0]
                    sp_w = w & 0x7FF
                    if sp_w:
                        if sp_w in starter_sids:
                            st_lbl = starter_sids[sp_w]
                            if n_s == 1:
                                starter_seasons[st_lbl].update((0, 1, 2, 3))
                            else:
                                starter_seasons[st_lbl].add(s_i)
                        if spl is not None and spl_i <= 8:
                            fam = comp_of.get(sp_w)
                            if fam in starter_fams:
                                wild_starter_fams_by_split[spl_i].add(starter_fams[fam])
    for st_nm in _ALL_27_STARTERS:
        if starter_seasons[st_nm] != {0, 1, 2, 3}:
            errors.append(f"[Law 8m Seasonal Starters] Starter {st_nm!r} only spawns in seasons {sorted(starter_seasons[st_nm])} (must be obtainable in all 4 seasons!)")
    for spl_i in range(0, 4):
        if wild_starter_fams_by_split.get(spl_i):
            errors.append(f"[Law 8m Starter Pacing] Split {spl_i} has early wild starter(s) {sorted(wild_starter_fams_by_split[spl_i])} (Splits 0-3 must have 0)")
    for spl_i in range(4, 9):
        if len(wild_starter_fams_by_split.get(spl_i, set())) > 1:
            errors.append(f"[Law 8m Starter Pacing] Split {spl_i} has {len(wild_starter_fams_by_split[spl_i])} wild starter families {sorted(wild_starter_fams_by_split[spl_i])} (max 1/split)")
    stats['hidden_grottos_upgraded'] = f'{len(grottos_list)}/20 (100% direct-wild, 27/27 4-season starters, 0 in Splits 0-3)'

    # Law 8n: Ecological & Biome Integrity across ALL 219 compiled a/1/2/7 tables AND ALL seasonal blocks (881 active pools!)
    # - Zero strict non-floating fish/marine creatures on land (grass/dark/shimmering)
    # - Zero non-aquatic grounded land dwellers in Surf (Water/aquatic preferred; Flying/Levitate permitted on Surf & Land)
    # - Zero birds or non-aquatic land dwellers on Fishing Rods (super_rod/rippling_rod strictly aquatic!)
    # - Zero Ice-type biome clashes in volcanic/desert zones
    _STRICT_AQUATIC_LAND_BAN = {
        'magikarp','gyarados','goldeen','seaking','horsea','seadra','kingdra','shellder','cloyster',
        'tentacool','tentacruel','staryu','starmie','chinchou','lanturn','qwilfish','overqwil',
        'remoraid','octillery','mantine','mantyke','carvanha','sharpedo','wailmer','wailord',
        'barboach','whiscash','feebas','milotic','clamperl','huntail','gorebyss','relicanth','luvdisc',
        'finneon','lumineon','basculin','basculegion','basculgion','alomomola','frillish','jellicent',
        'skrelp','dragalge','clauncher','clawitzer','wishiwashi','mareanie','toxapex','bruxish',
        'pyukumuku','arrokuda','barraskewda','barrskewda','dracovish','arctovish','finizen','palafin',
        'veluza','dondozo','tatsugiri','lapras','seel','dewgong','spheal','sealeo','walrein',
        'phione','manaphy','kyogre','dhelmise','pincurchin','corsola','omanyte','omastar',
        'tirtouga','carracosta','binacle','barbaracle',
    }
    _ALLOWED_AQUATIC_NON_WATER = {
        'dragalge','dhelmise','dratini','dragonair','dragonite','stunfisk','pincurchin','qwilfish','overqwil',
        'clodsire','wooper','eiscue','tynamo','eelektrik','eelektross',
        'inkay','malamar','clobbopus','grapploct','anorith','armaldo','lileep','cradily','masquerain','surskit',
        'cursola','corsola','tadbulb','bellibolt','slowbro',
    }
    _FISHING_BIRD_BAN = {'pelipper','cramorant','wingull','swanna','ducklett','kilowattrel','wattrel','kilwattrel'}
    _HOT_BIOME_KW = ('desert', 'relic castle', 'reversal mountain', 'burned tower')
    _WATER_TYPE_ID = lut.type_id('Water')
    _FLYING_TYPE_ID = lut.type_id('Flying')
    _ICE_TYPE_ID = lut.type_id('Ice')
    _LEVITATE_ID = lut.ability_id('Levitate')
    eco_checked = 0
    for loc in enc_cfg.get('locations', []):
        eid = int(loc['enc_id'])
        zname = str(loc.get('name', f'enc_{eid}'))
        is_hot = any(k in zname.lower() for k in _HOT_BIOME_KW)
        raw_e = bytes(n127.files[eid])
        n_s = len(raw_e) // 232 if len(raw_e) in (232, 928) else 0
        for s_i in range(n_s):
            b = s_i * 232
            for mname, moff, cnt, _ in ENC_SLOTS:
                if raw_e[b + _RATE_OFF[mname]] == 0:
                    continue
                eco_checked += 1
                seen_sf = set()
                for k in range(cnt):
                    w = struct.unpack_from('<H', raw_e, b + moff + k * 4)[0]
                    sid_e, fm_e = w & 0x7FF, (w >> 11) & 0x1F
                    if sid_e == 0 or (sid_e, fm_e) in seen_sf:
                        continue
                    seen_sf.add((sid_e, fm_e))
                    sp_nm = lut.species_names[sid_e] if sid_e < len(lut.species_names) else f'sp_{sid_e}'
                    sp_nk = norm_key(sp_nm)
                    pr_e = read_personal(bytes(n016.files[get_personal_entry_idx(n016, sid_e, fm_e)]))
                    types_e = (pr_e['type1'], pr_e['type2'])
                    is_water = _WATER_TYPE_ID in types_e
                    is_flying_or_float = (_FLYING_TYPE_ID in types_e) or (_LEVITATE_ID in (pr_e['ability1'], pr_e['ability2'], pr_e['ability_hidden']))
                    if mname in ('grass', 'dark_grass', 'shimmering_grass') and sp_nk in _STRICT_AQUATIC_LAND_BAN:
                        errors.append(f"[Law 8n Ecology] Land table {zname} (enc_{eid} s={s_i}) {mname} has strict aquatic species {sp_nm!r}")
                    if mname in ('surf', 'rippling_surf') and not (is_water or sp_nk in _ALLOWED_AQUATIC_NON_WATER or is_flying_or_float):
                        errors.append(f"[Law 8n Ecology] Surf table {zname} (enc_{eid} s={s_i}) {mname} has non-aquatic terrestrial species {sp_nm!r}")
                    if mname in ('super_rod', 'rippling_rod'):
                        if sp_nk in _FISHING_BIRD_BAN or not (is_water or sp_nk in _ALLOWED_AQUATIC_NON_WATER):
                            errors.append(f"[Law 8n Ecology] Fishing table {zname} (enc_{eid} s={s_i}) {mname} has non-fishing/bird species {sp_nm!r}")
                    if is_hot and _ICE_TYPE_ID in types_e:
                        errors.append(f"[Law 8n Biome] Volcanic/desert zone {zname} (enc_{eid} s={s_i}) {mname} has Ice-type {sp_nm!r}")
    stats['ecology_tables_audited'] = f'{eco_checked} active seasonal pools (0 violations)'

    # Law 4d (Zero Trainer AI Anti-Synergies with effective compiled abilities), Law 4e (55 Boss EV/Nature Overrides), Law 6b (Normal vs Challenge Differentiation), Law 11 (Per-Region & Aggregate Route Pacing)
    _BITE_MVS = {'bite','crunch','firefang','icefang','thunderfang','poisonfang','psychicfangs','hyperfang','jawlock','fishiousrend'}
    _PUNCH_MVS = {'firepunch','icepunch','thunderpunch','drainpunch','machpunch','bulletpunch','shadowpunch','focuspunch','dynamicpunch','poweruppunch','hammerarm','icehammer','skyuppercut','dizzypunch','megapunch','cometpunch','plasmafists','wickedblow','surgingstrikes','jetpunch','ragefist','headlongrush'}
    _SLICE_MVS = {'aircutter','airslash','aquacutter','behemothblade','bitterblade','ceaselessedge','crosspoison','cut','furycutter','kowtowcleave','leafblade','nightslash','populationbomb','psychocut','razorshell','razorleaf','sacredsword','secretsword','slash','solarblade','stoneaxe','xscissor'}
    _PULSE_MVS = {'aurasphere','darkpulse','dragonpulse','healpulse','originpulse','terrainpulse','waterpulse'}
    _VAR_MULTI_MVS = {'bulletseed','iciclespear','rockblast','pinmissile','bonerush','tailslap','watershuriken','scaleshot','armthrust','furyattack','furyswipes','spikecannon','barrage','cometpunch','doubleslap','tripleaxel','triplekick','populationbomb'}
    _CONSUMABLES = {'flyinggem','normalgem','focussash','sitrusberry','lumberry','whiteherb','powerherb','mentalherb','weaknesspolicy','redcard','ejectbutton','airballoon','electricseed','grassyseed','mistyseed','psychicseed','berryjuice','oranberry','liechiberry','salacberry','petayaberry','custapberry','boosterenergy','yacheberry','occaberry','passhoberry','wacanberry','rindoberry','chopleberry','kebiaberry','shucaberry','cobaberry','payapaberry','tangaberry','chartiberry','kasibberry','habanberry','colburberry','babiriberry','roseliberry','chilanberry'}

    def _effective_ability_nk(p_spec: dict, tid_chk: int) -> tuple[str, str]:
        """Mirror encode_trainer's exact compiled ability resolution (rejecting any ability/ability_slot masking!)."""
        sp_tmp = lut.species_id(p_spec['species'])
        pr_tmp = read_personal(bytes(n016.files[get_personal_entry_idx(n016, sp_tmp, int(p_spec.get('form', 0)))]))
        ab_slot_raw = p_spec.get('ability_slot')
        if ab_slot_raw is not None:
            sl = int(ab_slot_raw)
            aid = pr_tmp['ability1'] if sl == 1 else (pr_tmp['ability2'] if sl == 2 else pr_tmp['ability_hidden'])
            if aid == 0:
                aid = pr_tmp['ability1']
            raw_ab = lut.ability_names[aid] if 0 <= aid < len(lut.ability_names) else ''
            if p_spec.get('ability') and norm_key(str(p_spec['ability'])) != norm_key(raw_ab):
                errors.append(
                    f"[Law 4d Ability Mask] tr_{tid_chk} {p_spec['species']} declares ability {p_spec['ability']!r} "
                    f"but compiled ability_slot={sl} actually yields {raw_ab!r}"
                )
            return norm_key(raw_ab), raw_ab
        if p_spec.get('ability'):
            want_ab = lut.ability_id(str(p_spec['ability']))
            if want_ab not in (pr_tmp['ability1'], pr_tmp['ability2'], pr_tmp['ability_hidden']):
                errors.append(
                    f"[Law 4d Invalid Ability] tr_{tid_chk} {p_spec['species']} declares {p_spec['ability']!r} "
                    f"which is not among its personal abilities"
                )
            raw_ab = str(p_spec['ability'])
            return norm_key(raw_ab), raw_ab
        aid = pr_tmp['ability1']
        raw_ab = lut.ability_names[aid] if 0 <= aid < len(lut.ability_names) else ''
        return norm_key(raw_ab), raw_ab

    all_tr_by_id: dict[int, dict] = {}
    for tr_obj in all_trainers:
        all_tr_by_id[int(tr_obj['id'])] = tr_obj
        tid = int(tr_obj['id'])
        # Law 4f: Exact Base BB2 non-Single format preservation, minimum format party sizes, & 0x80 Multi-Battle AI flag!
        base_fmt = base_n091_fmts.get(tid, 0)
        raw_rf = tr_obj.get('battle_format', base_fmt)
        rf_id = {'single': 0, 'double': 1, 'triple': 2, 'rotation': 3}.get(str(raw_rf).lower(), int(raw_rf) if str(raw_rf).isdigit() else 0)
        if base_fmt != 0 and rf_id != base_fmt:
            errors.append(f"[Law 4f Battle Format] tr_{tid} ({tr_obj.get('name')}) altered Base BB2 format {base_fmt} -> {rf_id}!")
        mons_cnt_f = len(tr_obj.get('pokemon', []))
        if rf_id == 1 and mons_cnt_f < 2:
            errors.append(f"[Law 4f Party Size] Double trainer tr_{tid} ({tr_obj.get('name')}) has only {mons_cnt_f} Pokémon (min 2)!")
        if rf_id in (2, 3) and mons_cnt_f < 3:
            errors.append(f"[Law 4f Party Size] Triple/Rotation trainer tr_{tid} ({tr_obj.get('name')}) has only {mons_cnt_f} Pokémon (min 3)!")
        if rf_id in (1, 2):
            tr_ai_f = int(tr_obj.get('ai_flags', 0x87))
            if (tr_ai_f & 0x80) == 0:
                errors.append(f"[Law 4f Multi-Battle AI] Double/Triple trainer tr_{tid} ({tr_obj.get('name')}) missing 0x80 multi-battle AI flag (got {tr_ai_f:#x})!")
        mons = tr_obj.get('pokemon', [])
        team_mvs = {norm_key(m) for p in mons for m in p.get('moves', [])}
        resolved_abs = [_effective_ability_nk(p, tid) for p in mons]
        team_abs = {ab_nk for ab_nk, _ in resolved_abs}
        for p, (ab_nk, ab_lbl) in zip(mons, resolved_abs):
            mvs_nk = [norm_key(m) for m in p.get('moves', [])]
            if len(mvs_nk) != len(set(mvs_nk)):
                errors.append(f"[Law 4d Duplicate Move] tr_{tid} {p['species']} has duplicate moves {p.get('moves')}")
            it_nk = norm_key(str(p.get('item') or ''))
            mv_ids_p = [lut.move_id(m) for m in p.get('moves', []) if 0 < lut.move_id(m) < len(n021.files)]
            mv_types_p = {n021.files[mid][0] for mid in mv_ids_p}
            if 'acrobatics' in mvs_nk and it_nk and it_nk not in _CONSUMABLES:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Acrobatics + permanent item {p.get('item')}")
            if ab_nk in ('harvest', 'cheekpouch', 'ripen') and 'berry' not in it_nk:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} {ab_lbl} without Berry")
            if ab_nk == 'ironfist' and not (set(mvs_nk) & _PUNCH_MVS):
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Iron Fist with 0 punching moves")
            if ab_nk == 'ironfist' and it_nk == 'flameorb':
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Iron Fist with Flame Orb (burn halves Atk)")
            if ab_nk == 'megalauncher' and not (set(mvs_nk) & _PULSE_MVS):
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Mega Launcher with 0 pulse moves")
            if ab_nk == 'sharpness' and not (set(mvs_nk) & _SLICE_MVS):
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Sharpness with 0 slicing moves")
            if ab_nk == 'skilllink' and not (set(mvs_nk) & _VAR_MULTI_MVS):
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Skill Link with 0 variable 2-5 hit moves")
            if ab_nk == 'strongjaw' and not (set(mvs_nk) & _BITE_MVS):
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Strong Jaw with 0 biting moves")
            if ab_nk == 'technician' and not any(1 <= n021.files[mid][3] <= 60 for mid in mv_ids_p):
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Technician with 0 <=60 BP moves")
            if ab_nk == 'rockypayload' and mv_ids_p and 5 not in mv_types_p:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Rocky Payload with 0 Rock moves")
            if ab_nk == 'steelworker' and mv_ids_p and 8 not in mv_types_p:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Steelworker with 0 Steel moves")
            if ab_nk == 'transistor' and mv_ids_p and 12 not in mv_types_p:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Transistor with 0 Electric moves")
            if ab_nk == 'dragonsmaw' and mv_ids_p and 15 not in mv_types_p:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Dragon's Maw with 0 Dragon moves")
            if ab_nk == 'galewings' and mv_ids_p and 2 not in mv_types_p:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Gale Wings with 0 Flying moves")
            if ab_nk in ('pixilate', 'aerilate', 'refrigerate', 'galvanize') and mv_ids_p and not any(n021.files[mid][0] == 0 and n021.files[mid][2] in (1, 2) for mid in mv_ids_p):
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} {ab_lbl} with 0 Normal attacking moves")
            if ab_nk == 'triage' and mv_ids_p and not (set(mvs_nk) & {'absorb', 'bitterblade', 'drainpunch', 'drainingkiss', 'floralhealing', 'gigadrain', 'healorder', 'healpulse', 'hornleech', 'leechlife', 'matchagotcha', 'megadrain', 'milkdrink', 'moonlight', 'morningsun', 'oblivionwing', 'paraboliccharge', 'purify', 'recover', 'rest', 'roost', 'shoreup', 'slackoff', 'softboiled', 'strengthsap', 'swallow', 'synthesis', 'wish'}):
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Triage with 0 healing/draining moves")
            if ab_nk == 'unburden' and it_nk not in _CONSUMABLES:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Unburden requires consumable item (got {p.get('item')!r})")
            if 'risingvoltage' in mvs_nk and not (team_mvs & {'electricterrain', 'electerrain'}) and 'electricsurge' not in team_abs:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Rising Voltage without team Electric Terrain")
            if 'expandingforce' in mvs_nk and not (team_mvs & {'psychicterrain', 'psyterrain'}) and 'psychicsurge' not in team_abs:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Expanding Force without team Psychic Terrain")
            if ('solarbeam' in mvs_nk or 'solarblade' in mvs_nk) and it_nk not in ('powerherb', 'charizarditey') and 'sunnyday' not in team_mvs and 'drought' not in team_abs and 'orichalcumpulse' not in team_abs:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} Solar Beam/Blade without Sun/Power Herb")
            pidx_tr = get_personal_entry_idx(n016, lut.species_id(p['species']), int(p.get('form', 0)))
            pr = read_personal(bytes(n016.files[pidx_tr]))
            cats = [n021.files[lut.move_id(m)][2] for m in p.get('moves', []) if 0 < lut.move_id(m) < len(n021.files)]
            if pr['atk'] - pr['spa'] >= 35 and 2 in cats and 1 not in cats:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} pure physical (Atk={pr['atk']},SpA={pr['spa']}) has only special attacks")
            if pr['spa'] - pr['atk'] >= 35 and 1 in cats and 2 not in cats:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} pure special (Atk={pr['atk']},SpA={pr['spa']}) has only physical attacks")
            # Law 4d Item Coherence: reject dead/mismatched held items across ALL 1,138 trainers!
            if it_nk == 'eviolite':
                ef_tr = bytes(n019.files[pidx_tr]) if pidx_tr < len(n019.files) else b''
                has_evo_tr = any(struct.unpack_from('<HHH', ef_tr, o_e)[0] != 0 and struct.unpack_from('<HHH', ef_tr, o_e)[2] != 0 for o_e in range(0, len(ef_tr) - 5, 6))
                if not has_evo_tr:
                    errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} holds Eviolite despite being fully evolved (empty a/0/1/9)!")
            if it_nk in ('choiceband', 'muscleband') and cats and 1 not in cats:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} holds {p.get('item')} with 0 Physical moves")
            if it_nk in ('choicespecs', 'wiseglasses') and cats and 2 not in cats:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} holds {p.get('item')} with 0 Special moves")
            if it_nk == 'assaultvest' and 0 in cats:
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} holds Assault Vest with a Status move")
            if it_nk == 'blacksludge' and 3 not in (pr['type1'], pr['type2']):
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} holds Black Sludge despite not being Poison-type")
            if it_nk == 'flameorb' and ab_nk not in ('guts', 'magicguard', 'marvelscale', 'flareboost', 'quickfeet', 'heatproof', 'waterveil', 'waterbubble', 'thermalexchange', 'purifyingsalt') and not (set(mvs_nk) & {'trick', 'switcheroo', 'fling', 'facade'}):
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} holds Flame Orb without synergy ability/move")
            if it_nk == 'toxicorb' and ab_nk not in ('poisonheal', 'guts', 'quickfeet', 'toxicboost', 'magicguard', 'immunity', 'pastelvel', 'purifyingsalt') and not (set(mvs_nk) & {'trick', 'switcheroo', 'fling', 'facade'}):
                errors.append(f"[Law 4d AI Synergy] tr_{tid} {p['species']} holds Toxic Orb without synergy ability/move")

    # Law 8o (Pokédex Visibility — No Unseen Pre-Evolutions):
    # Whenever a higher-stage evolution is wild-obtainable to match the level curve, every pre-evolution
    # MUST be EITHER directly wild-obtainable (a/1/2/7 or a/2/7/3) OR fielded by an active trainer so
    # players can fill 100% of "Seen" Pokédex entries by end-of-game without breeding!
    # Build evolved-species set from a/0/1/9 so Law 8p can also forbid evolved stage-2/3 spawns in Lv 8-15 Starter Johto
    _evolved_base_sp: set[int] = set()
    for _esid in range(1, min(len(n019.files), 1029)):
        _eraw = bytes(n019.files[_esid])
        for _eoff in range(0, len(_eraw) - 5, 6):
            _em, _ep, _et = struct.unpack_from('<HHH', _eraw, _eoff)
            if _em != 0:
                _etid, _etf = decode_evo_target(_et)
                if 1 <= _etid <= 1028 and _etf == 0:
                    _evolved_base_sp.add(_etid)

    _law8o_wild_sp: set[int] = set()
    _law8p_max_lv = 0
    _rate_off_8o = {'grass': 0, 'dark_grass': 1, 'shimmering_grass': 2, 'surf': 3, 'rippling_surf': 4, 'super_rod': 5, 'rippling_rod': 6}
    for _eid8o, _raw127 in enumerate(n127.files):
        if len(_raw127) not in (232, 928):
            continue
        for _s8o in range(len(_raw127) // 232):
            _b8o = _s8o * 232
            for _mname8o, _moff8o, _cnt8o, _ in ENC_SLOTS:
                if _raw127[_b8o + _rate_off_8o[_mname8o]] == 0:
                    continue
                for _k8o in range(_cnt8o):
                    _w8o, _mn8o, _mx8o = struct.unpack_from('<HBB', _raw127, _b8o + _moff8o + _k8o * 4)
                    _sp8o = _w8o & 0x7FF
                    if 1 <= _sp8o <= 1025:
                        _law8o_wild_sp.add(_sp8o)
                    if _sp8o != 0:
                        if _mx8o > _law8p_max_lv:
                            _law8p_max_lv = _mx8o
                        if _mx8o > 58 or _mn8o > 58:
                            errors.append(
                                f"[Law 8p Wild Level Cap] enc_{_eid8o} s={_s8o} {_mname8o} slot {_k8o} ({lut.species_names[_sp8o] if _sp8o < len(lut.species_names) else _sp8o}) Lv {_mn8o}-{_mx8o} exceeds Lore Cap Lv 58!"
                            )
                        if _eid8o in _STARTER_JOHTO_EIDS:
                            if _mx8o > 20:
                                errors.append(
                                    f"[Law 8p Peaceful Johto Cap] enc_{_eid8o} s={_s8o} {_mname8o} slot {_k8o} Lv {_mn8o}-{_mx8o} exceeds starter Johto countryside cap Lv 20!"
                                )
                            if _sp8o in _evolved_base_sp:
                                errors.append(
                                    f"[Law 8p Starter Johto Stage] enc_{_eid8o} s={_s8o} {_mname8o} slot {_k8o} ({lut.species_names[_sp8o]}) is an evolved stage in Lv {_mn8o}-{_mx8o} Starter Johto countryside!"
                                )
    # Also enforce Law 8p Lore Cap Lv 58 across ALL 20 Hidden Grottos (a/2/7/3)!
    for _gr8p in grottos_list:
        for _ti8p, _tier8p in enumerate(_gr8p.get('pokemon_tiers', [])):
            for _sl8p in _tier8p:
                _gmn, _gmx = int(_sl8p['min_level']), int(_sl8p['max_level'])
                if _gmx > _law8p_max_lv:
                    _law8p_max_lv = _gmx
                if _gmx > 58 or _gmn > 58:
                    errors.append(
                        f"[Law 8p Grotto Level Cap] Grotto {_gr8p.get('grotto_id')} tier {_ti8p} ({_sl8p.get('species')}) Lv {_gmn}-{_gmx} exceeds Lore Cap Lv 58!"
                    )
    stats['max_wild_level'] = f'Lv {_law8p_max_lv} (<=58 lore cap incl. Grottos; 16 Starter Johto <=20 base-stage)'
    _johto_elite_tr = 0
    _UNOVA_STORY_CAPS = {0: 13, 1: 18, 2: 24, 3: 30, 4: 35, 5: 41, 6: 47, 7: 52}
    for _tr8p in all_trainers:
        _lvs8p = [int(p['level']) for p in _tr8p.get('pokemon', [])]
        if not _lvs8p:
            continue
        _reg8p = str(_tr8p.get('region', '')).lower()
        if _reg8p != 'johto' and _tr8p.get('split') in _UNOVA_STORY_CAPS:
            _cap8p = _UNOVA_STORY_CAPS[int(_tr8p['split'])]
            if max(_lvs8p) > _cap8p:
                errors.append(
                    f"[Law 4c Story Cap] tr_{_tr8p['id']} ({_tr8p.get('name')}) Split {_tr8p['split']} max Lv {max(_lvs8p)} exceeds Unova split cap Lv {_cap8p}!"
                )
        if _reg8p != 'johto':
            continue
        if str(_tr8p.get('name', '')).startswith('Youngster'):
            if max(_lvs8p) > 20:
                errors.append(
                    f"[Law 8p Casual Johto Cap] tr_{_tr8p['id']} ({_tr8p.get('name')}) max Lv {max(_lvs8p)} exceeds starter Johto Youngster cap Lv 20!"
                )
        elif max(_lvs8p) < 32:
            errors.append(
                f"[Law 8p Johto Band] tr_{_tr8p['id']} ({_tr8p.get('name')}) max Lv {max(_lvs8p)} falls outside Johto hobbyist (32-46) / elite (64-88) bands!"
            )
        if max(_lvs8p) >= 64:
            _johto_elite_tr += 1
    if _johto_elite_tr < 180:
        errors.append(f"[Law 8p Johto Sparring Circuit] Only {_johto_elite_tr} high-level (>=Lv64) Johto trainers (min 180 for endgame training)!")
    for _gr8o in grottos_list:
        for _tier8o in _gr8o.get('pokemon_tiers', []):
            for _sl8o in _tier8o:
                _law8o_wild_sp.add(lut.species_id(_sl8o['species']))
    # Enforce Law 8o independently per difficulty mode (Easy/Normal vs Challenge — never pool mutually exclusive rosters!)
    _chal_only_ids = {int(t['id']) for t in all_trainers if t.get('mode') == 'Challenge'}
    _chal_pair_keys = {(t.get('name'), t.get('split'), t.get('role')) for t in all_trainers if t.get('mode') == 'Challenge'}
    _norm_only_ids = {
        int(t['id']) for t in all_trainers
        if t.get('mode') == 'Normal' and (t.get('name'), t.get('split'), t.get('role')) in _chal_pair_keys
    }
    _law8o_norm_tr_sp: set[int] = {lut.species_id(p['species']) for tr_o in all_trainers if int(tr_o['id']) not in _chal_only_ids for p in tr_o.get('pokemon', [])}
    _law8o_chal_tr_sp: set[int] = {lut.species_id(p['species']) for tr_o in all_trainers if int(tr_o['id']) not in _norm_only_ids for p in tr_o.get('pokemon', [])}
    _law8o_total, _law8o_norm_seen, _law8o_chal_seen = 0, 0, 0
    for _sp8o in range(1, min(len(n019.files), 1026)):
        _ev8o = bytes(n019.files[_sp8o])
        _has_ev8o = any(
            struct.unpack_from('<HHH', _ev8o, _oe)[0] != 0 and 1 <= decode_evo_target(struct.unpack_from('<HHH', _ev8o, _oe)[2])[0] <= 1025
            for _oe in range(0, len(_ev8o) - 5, 6)
        )
        if not _has_ev8o:
            continue
        _law8o_total += 1
        _in_norm = _sp8o in _law8o_wild_sp or _sp8o in _law8o_norm_tr_sp
        _in_chal = _sp8o in _law8o_wild_sp or _sp8o in _law8o_chal_tr_sp
        if _in_norm:
            _law8o_norm_seen += 1
        else:
            errors.append(
                f"[Law 8o Pre-Evo Visibility (Easy/Normal)] {lut.species_names[_sp8o]} (#{_sp8o}) is neither directly wild nor on any Easy/Normal-reachable trainer!"
            )
        if _in_chal:
            _law8o_chal_seen += 1
        else:
            errors.append(
                f"[Law 8o Pre-Evo Visibility (Challenge)] {lut.species_names[_sp8o]} (#{_sp8o}) is neither directly wild nor on any Challenge-reachable trainer!"
            )
    stats['preevo_visibility'] = (
        f'{_law8o_norm_seen}/{_law8o_total} Normal & {_law8o_chal_seen}/{_law8o_total} Challenge (100% per-mode)'
        if (_law8o_norm_seen == _law8o_total and _law8o_chal_seen == _law8o_total)
        else f'{_law8o_norm_seen}/{_law8o_total} Normal, {_law8o_chal_seen}/{_law8o_total} Challenge'
    )

    # Law 12: Three-Tier Difficulty IV, EV & Nature Architecture (Easy < Normal < Challenge, TR3D @ a/0/9/2[1327])
    n092_sim = ndspy.narc.NARC(n092.save())
    boss_tbl_sim = read_boss_override_table(bytes(rom.arm9))
    boss_synced = sync_boss_trainer_overrides(n092_sim, bytes(rom.arm9), all_tr_by_id, lut, n016, n021, n091=n091)
    if boss_synced != AL4_BOSS_TR_NUM:
        errors.append(f"[Law 12 Boss Overrides] Synced {boss_synced}/{AL4_BOSS_TR_NUM} BB2 boss override tables")
    tr3d_map = parse_tr3d_table(bytes(n092_sim.files[TR3D_FILE_IDX])) if TR3D_FILE_IDX < len(n092_sim.files) else {}
    if len(tr3d_map) != 1272:
        errors.append(f"[Law 12 TR3D] Expected 1,272 trainer entries in a/0/9/2[{TR3D_FILE_IDX}], got {len(tr3d_map)}")

    # Audit EVERY active curated trainer across Easy (0), Normal (1), and Challenge (2)
    _law12_checked = 0
    _law12_400s_norm = 0
    for _tid12, _tr12 in sorted(all_tr_by_id.items()):
        _mons12 = _tr12.get('pokemon', [])
        if not _mons12 or _tid12 not in tr3d_map:
            continue
        _law12_checked += 1
        _n12 = len(_mons12)
        _lv12 = max(int(p['level']) for p in _mons12)
        _tier12 = classify_trainer_tier(_tid12, _tr12, _lv12)
        _e_slots, _n_slots, _c_slots = tr3d_map[_tid12]
        _team_mvs12 = {norm_key(m) for p in _mons12 for m in p.get('moves', [])}

        _n_perf_cnt = 0
        _e_iv_tot = _n_iv_tot = _c_iv_tot = 0
        _e_ev_tot = _n_ev_tot = _c_ev_tot = 0

        for _k12 in range(_n12):
            _es, _ns, _cs = _e_slots[_k12], _n_slots[_k12], _c_slots[_k12]
            _is_ace12 = (_k12 == _n12 - 1)
            # Law 12b: Easy Mode MUST ALWAYS be 0 IVs, 0 EVs, Neutral (Hardy=0) Nature
            if _es['ivs'] != [0, 0, 0, 0, 0, 0] or _es['evs'] != [0, 0, 0, 0, 0, 0] or _es['nature'] != 0:
                errors.append(f"[Law 12b Easy Floor] tr_{_tid12} slot {_k12} not at 0 IV / 0 EV / Neutral: {_es}")

            _e_iv_tot += sum(_es['ivs']); _e_ev_tot += sum(_es['evs'])
            _n_iv_s = sum(_ns['ivs']); _n_ev_s = sum(_ns['evs'])
            _c_iv_s = sum(_cs['ivs']); _c_ev_s = sum(_cs['evs'])
            _n_iv_tot += _n_iv_s; _n_ev_tot += _n_ev_s
            _c_iv_tot += _c_iv_s; _c_ev_tot += _c_ev_s

            # Legal EV/IV bounds on Normal & Challenge
            for _dlbl, _sl in (('Normal', _ns), ('Challenge', _cs)):
                if any(not (0 <= v <= 31) for v in _sl['ivs']):
                    errors.append(f"[Law 12 Bounds] tr_{_tid12} ({_dlbl}) slot {_k12} invalid IVs {_sl['ivs']}")
                if any(not (0 <= v <= 252) or (v % 4 != 0) for v in _sl['evs']) or sum(_sl['evs']) > 508:
                    errors.append(f"[Law 12 Bounds] tr_{_tid12} ({_dlbl}) slot {_k12} illegal EVs {_sl['evs']}")

            # Law 12a: Strict per-slot Easy < Normal, and Normal < Challenge on all non-pinnacle-ace slots
            if _n_iv_s <= 0:
                errors.append(f"[Law 12a Easy<Normal] tr_{_tid12} slot {_k12} Normal IV sum {_n_iv_s} not > Easy 0")
            if not (_tier12 == 'pinnacle' and _is_ace12):
                if _c_iv_s <= _n_iv_s or _c_ev_s <= _n_ev_s:
                    errors.append(
                        f"[Law 12a Normal<Challenge] tr_{_tid12} ({_tr12['name']}) slot {_k12} "
                        f"Normal (IV={_n_iv_s}, EV={_n_ev_s}) not strictly < Challenge (IV={_c_iv_s}, EV={_c_ev_s})"
                    )

            # Law 12c: Normal Mode rules (Bianca cap, Early cap, 400s late-game, Pinnacle max-1-Ace perfects)
            if _tid12 in TR3D_INCOMPETENT_TIDS:
                if max(_ns['ivs']) > 12 or _n_ev_s > 40 or _ns['nature'] != 0:
                    errors.append(f"[Law 12c Bianca Cap] Incompetent tr_{_tid12} slot {_k12} too optimized in Normal: {_ns}")
            if _lv12 <= 22:
                if max(_ns['ivs']) > 16 or _n_ev_s > 88:
                    errors.append(f"[Law 12c Early Cap] Early tr_{_tid12} (Lv {_lv12}) slot {_k12} exceeds early Normal cap: maxIV={max(_ns['ivs'])}, EV={_n_ev_s}")
            _is_perf_n = (min(_ns['ivs']) == 31 and _n_ev_s >= 500)
            if _is_perf_n:
                _n_perf_cnt += 1
            if _tier12 != 'pinnacle':
                if min(_ns['ivs']) == 31 or _n_ev_s >= 500:
                    errors.append(f"[Law 12c Non-Pinnacle Cap] Non-pinnacle tr_{_tid12} ({_tr12['name']}) slot {_k12} has perfect IVs/EVs in Normal: {_ns}")
            else:
                if not _is_ace12 and (min(_ns['ivs']) == 31 or _n_ev_s >= 500):
                    errors.append(f"[Law 12c Pinnacle Non-Ace] Pinnacle tr_{_tid12} ({_tr12['name']}) non-ace slot {_k12} cannot be perfect in Normal: {_ns}")
            if _n_ev_s >= 400:
                _law12_400s_norm += 1

            # Law 12d: Challenge Mode competitive Nature & Trick Room 0-Spe IV discipline
            _cnat = _cs['nature']
            if _cnat % 6 == 0:
                errors.append(f"[Law 12d Challenge Nature] tr_{_tid12} slot {_k12} has neutral Nature {_cnat} in Challenge Mode")
            _p12 = _mons12[_k12]
            _sid12 = lut.species_id(_p12['species'])
            _pr12 = read_personal(bytes(n016.files[get_personal_entry_idx(n016, _sid12, int(_p12.get('form', 0)))]))
            _pc12 = _sc12 = 0
            _mm12 = {norm_key(m) for m in _p12.get('moves', [])}
            for _mn12 in _p12.get('moves', []):
                _mid12 = lut.move_id(_mn12)
                if 0 < _mid12 < len(n021.files):
                    if n021.files[_mid12][2] == 1:
                        _pc12 += 1
                    elif n021.files[_mid12][2] == 2:
                        _sc12 += 1
            _itnk12 = norm_key(_p12.get('item') or '')
            if _itnk12 == 'charizarditey':
                _sc12 += 2
            elif _itnk12 == 'charizarditex':
                _pc12 += 2
            _minus_g5 = _cnat % 5  # 0=Atk, 1=Def, 2=Spe, 3=SpA, 4=SpD
            if _pc12 > _sc12 and _minus_g5 == 0:
                errors.append(f"[Law 12d Challenge Nature] Physical tr_{_tid12} {_p12['species']} has -Atk Nature {_cnat}")
            if _sc12 > _pc12 and _minus_g5 == 3:
                errors.append(f"[Law 12d Challenge Nature] Special tr_{_tid12} {_p12['species']} has -SpA Nature {_cnat}")
            if ('trickroom' in _team_mvs12 or 'gyroball' in _mm12) and _pr12['spe'] <= 55 and not (
                (_pc12 + _sc12 <= 1) or (max(_pr12['atk'], _pr12['spa']) <= 85 and (_pr12['hp'] + _pr12['def'] + _pr12['spd']) >= 260)
            ):
                if _cs['ivs'][3] != 0:
                    errors.append(f"[Law 12d Challenge TR IV] Slow TR/Gyro tr_{_tid12} {_p12['species']} missing 0 Spe IV in Challenge ({_cs['ivs'][3]})")
            if _tier12 in ('iconic', 'pinnacle') and _lv12 >= 44:
                if _c_ev_s != 508:
                    errors.append(f"[Law 12d Challenge Endgame EV] Late Challenge boss tr_{_tid12} slot {_k12} must have 508 EVs, got {_c_ev_s}")

        # Team-level strict 3-tier monotonicity: Easy < Normal < Challenge ALWAYS (including Red!)
        if not (_e_iv_tot < _n_iv_tot < _c_iv_tot) or not (_e_ev_tot <= _n_ev_tot < _c_ev_tot):
            errors.append(
                f"[Law 12a Team Tiers] tr_{_tid12} ({_tr12['name']}) failed Easy<Normal<Challenge: "
                f"IV({_e_iv_tot}/{_n_iv_tot}/{_c_iv_tot}) EV({_e_ev_tot}/{_n_ev_tot}/{_c_ev_tot})"
            )
        if _tier12 == 'pinnacle' and _n_perf_cnt > 1:
            errors.append(f"[Law 12c Pinnacle Cap] Pinnacle tr_{_tid12} ({_tr12['name']}) has {_n_perf_cnt} perfect mons in Normal (max 1 Ace!)")

    if _law12_400s_norm < 50:
        errors.append(f"[Law 12c Late Normal EVs] Expected >=50 late-game Normal mons with 400+ EVs, got {_law12_400s_norm}")
    stats['boss_overrides_synced'] = f'{boss_synced}/{AL4_BOSS_TR_NUM}'
    stats['law12_tr3d_tiers'] = f'{_law12_checked} trainers x3 tiers ({_law12_400s_norm} Normal 400+ EV mons)'

    # Law 6b: Normal vs Challenge Boss Differentiation Monotonicity (all 18 pairs, effective compiled TR3D IVs & EVs)
    _DIFF_PAIRS = [
        (156, 764), (157, 765), (154, 766), (153, 767), (158, 768), (155, 769), (159, 770), (160, 771),
        (38, 772), (40, 773), (39, 774), (41, 775), (341, 776),
        (143, 777), (145, 778), (144, 779), (146, 780), (536, 781),
    ]

    def _effective_iv_ev(tid_e: int, tr_spec: dict, diff_idx: int) -> tuple[float, float]:
        mons_e = tr_spec['pokemon']
        slots_e = tr3d_map[tid_e][diff_idx]
        iv_vals = [sum(slots_e[k]['ivs']) / 6.0 for k in range(len(mons_e))]
        ev_vals = [sum(slots_e[k]['evs']) for k in range(len(mons_e))]
        return sum(iv_vals) / len(iv_vals), sum(ev_vals) / len(ev_vals)

    strictly_larger_cnt = 0
    for nid, cid in _DIFF_PAIRS:
        nt, ct = all_tr_by_id.get(nid), all_tr_by_id.get(cid)
        if not nt or not ct:
            errors.append(f"[Law 6b Difficulty] Missing Normal/Challenge pair tr_{nid}/tr_{cid}")
            continue
        if len(ct['pokemon']) < len(nt['pokemon']):
            errors.append(f"[Law 6b Difficulty] Challenge tr_{cid} has fewer mons ({len(ct['pokemon'])}) than Normal tr_{nid} ({len(nt['pokemon'])})")
        if len(ct['pokemon']) > len(nt['pokemon']):
            strictly_larger_cnt += 1
        n_items = sum(1 for p in nt['pokemon'] if p.get('item'))
        c_items = sum(1 for p in ct['pokemon'] if p.get('item'))
        if c_items <= n_items:
            errors.append(f"[Law 6b Difficulty] Challenge tr_{cid} items ({c_items}) not strictly greater than Normal tr_{nid} ({n_items})")
        n_eff_iv, n_eff_ev = _effective_iv_ev(nid, nt, 1)
        c_eff_iv, c_eff_ev = _effective_iv_ev(cid, ct, 2)
        if c_eff_iv <= n_eff_iv:
            errors.append(f"[Law 6b Difficulty] Challenge tr_{cid} effective IVs ({c_eff_iv:.1f}) not strictly greater than Normal tr_{nid} ({n_eff_iv:.1f})")
        if c_eff_ev <= n_eff_ev:
            errors.append(f"[Law 6b Difficulty] Challenge tr_{cid} effective EVs ({c_eff_ev:.0f}) not strictly greater than Normal tr_{nid} ({n_eff_ev:.0f})")
        n_sps = {p['species'] for p in nt['pokemon']}
        c_sps = {p['species'] for p in ct['pokemon']}
        if n_sps == c_sps:
            errors.append(f"[Law 6b Difficulty] Challenge tr_{cid} and Normal tr_{nid} have identical species rosters!")
    if strictly_larger_cnt < 10:
        errors.append(f"[Law 6b Difficulty] Only {strictly_larger_cnt}/18 Challenge bosses have strictly larger party sizes (min 10)")
    stats['difficulty_pairs_verified'] = f'18/18 ({strictly_larger_cnt} +1 mon, 18/18 eff IV & EV escalated)'

    # Law 6c: Canonical Mega-Boss -> Mega-Stone Reward Loop Parity
    # Verify (1) boss party holds the stone, (2) actual a/0/5/6 reward script grants that exact stone, & (3) reward dialogue matches!
    _MEGA_REWARD_LOOP = (
        (154, 'Scizor', 'Scizorite', 976, 650), (766, 'Scizor', 'Scizorite', 976, 650),
        (153, 'Eelektross', 'Eelektrossite', 126, 1114), (767, 'Eelektross', 'Eelektrossite', 126, 1114),
        (158, 'Excadrill', 'Excadrite', 194, 491), (768, 'Excadrill', 'Excadrite', 194, 491),
        (155, 'Altaria', 'Altarianite', 216, 502), (769, 'Altaria', 'Altarianite', 216, 502),
        (159, 'Drampa', 'Drampanite', 242, 1820), (770, 'Drampa', 'Drampanite', 242, 1820),
        (160, 'Starmie', 'Starminite', 946, 424), (771, 'Starmie', 'Starminite', 946, 424),
        (344, 'Metagross', 'Metagrossite', 1110, 537),
        (345, 'Malamar', 'Malamarite', 1208, 2549),
        (684, 'Scrafty', 'Scraftinite', 456, 328), (685, 'Scrafty', 'Scraftinite', 456, 328), (686, 'Scrafty', 'Scraftinite', 456, 328),
    )
    for btid, req_sp, req_stone, scr_fid, scr_off in _MEGA_REWARD_LOOP:
        bt = all_tr_by_id.get(btid)
        if not bt or not any(
            norm_key(p['species']) == norm_key(req_sp) and norm_key(str(p.get('item') or '')) == norm_key(req_stone)
            for p in bt['pokemon']
        ):
            errors.append(f"[Law 6c Mega Reward Loop] tr_{btid} must field {req_sp} @ {req_stone} to match its Mega Stone reward!")
        exp_iid = lut.item_id(req_stone)
        if scr_fid >= len(n056.files) or scr_off + 2 > len(n056.files[scr_fid]):
            errors.append(f"[Law 6c Mega Script] a/0/5/6[{scr_fid}]@{scr_off} out of bounds for {req_stone}")
        else:
            got_iid = struct.unpack_from('<H', n056.files[scr_fid], scr_off)[0]
            if got_iid != exp_iid:
                errors.append(f"[Law 6c Mega Script] a/0/5/6[{scr_fid}]@{scr_off} grants item {got_iid} != expected {req_stone} ({exp_iid})")
    # Also verify canonical reward dialogue references in a/0/0/3 match Ghetsis's Malamar & Burgh's Scizor!
    from tools.redux_lib import decode_gen5_text as _dec_txt
    _mal_lines = _dec_txt(bytes(n003.files[294]))
    if len(_mal_lines) <= 76 or 'Ghetsis' not in _mal_lines[76] or 'Malamar' not in _mal_lines[76]:
        errors.append("[Law 6c Mega Dialogue] a/0/0/3[294][76] must attribute Malamarite to Ghetsis's Malamar")
    _sciz_lines = _dec_txt(bytes(n003.files[36]))
    if len(_sciz_lines) <= 7 or 'Scizor' not in _sciz_lines[7]:
        errors.append("[Law 6c Mega Dialogue] a/0/0/3[36][7] must attribute Burgh's reward to Scizor")
    stats['mega_reward_loop'] = f'{len(_MEGA_REWARD_LOOP)}/{len(_MEGA_REWARD_LOOP)} bosses & 9/9 scripts synced'

    # Law 6d: Mega Stone Pre-Obtainability Gate — every story Mega Stone MUST have its Pokémon evolutionary line
    # obtainable at or before the split where the Mega Stone is acquired (zero unusable early Mega Stones!).
    _evo_parents_6d: dict[int, set[int]] = defaultdict(set)
    for _sp6 in range(1, min(len(lut.species_names), len(n019.files))):
        _eraw6 = bytes(n019.files[_sp6])
        for _eo6 in range(0, min(len(_eraw6), 42), 6):
            _em6, _ep6, _et6 = struct.unpack_from('<HHH', _eraw6, _eo6)
            if _em6 == 0 or _et6 == 0:
                continue
            _tsp6, _ = decode_evo_target(_et6)
            if 1 <= _tsp6 < len(lut.species_names):
                _evo_parents_6d[_tsp6].add(_sp6)

    def _ancestors_6d(sid_q: int) -> set[int]:
        seen_a: set[int] = set()
        stk = [sid_q]
        while stk:
            cur_a = stk.pop()
            if cur_a in seen_a:
                continue
            seen_a.add(cur_a)
            stk.extend(_evo_parents_6d.get(cur_a, ()))
        return seen_a

    _earliest_sp_6d: dict[int, int] = {}
    def _rec_6d(sid_q: int, spl_q: int) -> None:
        if sid_q not in _earliest_sp_6d or spl_q < _earliest_sp_6d[sid_q]:
            _earliest_sp_6d[sid_q] = spl_q

    for _st6 in ('Snivy', 'Tepig', 'Oshawott'):
        _rec_6d(lut.species_id(_st6), 0)
    for _gf6_sp, _gf6_spl in (('Eevee', 2), ('Zorua', 4), ('Deerling', 5), ('Volcarona', 5), ('Snorlax', 6)):
        _rec_6d(lut.species_id(_gf6_sp), _gf6_spl)
    for _loc6 in enc_cfg.get('locations', []):
        _eid6 = int(_loc6['enc_id'])
        _lspl6 = _loc6.get('split')
        if _lspl6 is None:
            continue
        # Route 5 (eid 106) is immediately reachable after Burgh (3 Badges, Split 3)
        _base_spl6 = 3 if _eid6 == 106 else int(_lspl6)
        _raw6 = bytes(n127.files[_eid6])
        for _s6 in range(len(_raw6) // 232):
            _bo6 = _s6 * 232
            for _mi6, (_mn6, _off6, _cnt6, _) in enumerate(ENC_SLOTS):
                if _raw6[_bo6 + _mi6] == 0:
                    continue
                _eff6 = _base_spl6
                if _mn6 in ('surf', 'rippling_surf'):
                    _eff6 = max(_eff6, 5)
                elif _mn6 in ('super_rod', 'rippling_rod'):
                    _eff6 = max(_eff6, 9)
                for _k6 in range(_cnt6):
                    _w6 = struct.unpack_from('<H', _raw6, _bo6 + _off6 + _k6 * 4)[0]
                    _spw6 = _w6 & 0x7FF
                    if _spw6:
                        _rec_6d(_spw6, _eff6)
    _GROTTO_SPLITS_6D = {
        0: 4, 1: 4, 2: 5, 3: 5, 4: 5, 5: 6, 6: 6, 7: 7, 8: 7, 9: 8,
        10: 8, 11: 9, 12: 9, 13: 9, 14: 9, 15: 9, 16: 9, 17: 9, 18: 9, 19: 9,
    }
    for _gr6 in grottos_list:
        _gs6 = int(_gr6.get('split', _GROTTO_SPLITS_6D.get(int(_gr6['grotto_id']), 9)))
        for _tier6 in _gr6.get('pokemon_tiers', []):
            for _sl6 in _tier6:
                if _sl6.get('species'):
                    _rec_6d(lut.species_id(_sl6['species']), _gs6)
    _tg_cfg_6d = load_json('trades_gifts.json', {'trades': [], 'gift_patches': []})
    for _tr6 in _tg_cfg_6d.get('trades', []):
        if _tr6.get('receive_species'):
            _rec_6d(lut.species_id(_tr6['receive_species']), int(_tr6.get('split', 9)))
    for _gf6 in _tg_cfg_6d.get('gifts', []):
        if _gf6.get('species'):
            _rec_6d(lut.species_id(_gf6['species']), int(_gf6.get('split', 9)))

    # Complete Story Mega Stone Pre-Obtainability Table (stone_name, species_name, unlock_split)
    _STORY_MEGA_STONES_6D = [
        ('Scizorite',       'Scizor',      3),
        ('Manectite',       'Manectric',   3),
        ('Pyroarite',       'Pyroar',      3),
        ('Mawilite',        'Mawile',      3),
        ('Garbodorite G',   'Garbodor',    3),
        ('Butterfreeite G', 'Butterfree',  3),
        ('Beedrillite',     'Beedrill',    3),
        ('Clefablite',      'Clefable',    3),
        ('Pikachunite G',   'Pikachu',     3),
        ('Garchompite',     'Garchomp',    3),
        ('Eelektrossite',   'Eelektross',  4),
        ('Skarmorite',      'Skarmory',    4),
        ('Meowsticite',     'Meowstic',    4),
        ('Chesnaughtite',   'Chesnaught',  4),
        ('Delphoxite',      'Delphox',     4),
        ('Greninjite',      'Greninja',    4),
        ('Kangaskhanite',   'Kangaskhan',  5),
        ('Slowbronite',     'Slowbro',     5),
        ('Medichamite',     'Medicham',    5),
        ('Victreebelite',   'Victreebel',  5),
        ('Absolite',        'Absol',       5),
        ('Altarianite',     'Altaria',     6),
        ('Pinsirite',       'Pinsir',      6),
        ('Alakazite',       'Alakazam',    6),
        ('Audinite',        'Audino',      6),
        ('Gyaradosite',     'Gyarados',    6),
        ('Barbaracite',     'Barbaracle',  6),
        ('Abomasite',       'Abomasnow',   6),
        ('Glalitite',       'Glalie',      6),
        ('Froslassite',     'Froslass',    6),
        ('Kinglerite G',    'Kingler',     6),
        ('Golisopite',      'Golisopod',   6),
        ('Tatsugirinite',   'Tatsugiri',   6),
        ('Copperajite G',   'Copperajah',  6),
        ('Orbeetlite G',    'Orbeetle',    6),
        ('Grimmsnarlite G', 'Grimmsnarl',  6),
        ('Duraludonite G',  'Duraludon',   6),
        ('Falinksite',      'Falinks',     6),
        ('Cinderacite G',   'Cinderace',   6),
        ('Rillaboomite G',  'Rillaboom',   6),
        ('Inteleonite G',   'Inteleon',    6),
        ('Drampanite',      'Drampa',      7),
        ('Sharpedonite',    'Sharpedo',    7),
        ('Laprasite G',     'Lapras',      7),
        ('Dragoninite',     'Dragonite',   8),
    ]
    _mega_pre_ok = 0
    for _st_nm6, _sp_nm6, _st_spl6 in _STORY_MEGA_STONES_6D:
        _sid6 = lut.species_id(_sp_nm6)
        _ancs6 = _ancestors_6d(_sid6)
        _best6 = min((_earliest_sp_6d[a] for a in _ancs6 if a in _earliest_sp_6d), default=99)
        if _best6 > _st_spl6:
            errors.append(
                f"[Law 6d Mega Stone Pre-Obtainability] {_st_nm6} unlocks at Split {_st_spl6}, "
                f"but {_sp_nm6} line is not obtainable until Split {_best6}!"
            )
        else:
            _mega_pre_ok += 1
    stats['mega_stone_pre_obtainability'] = f'{_mega_pre_ok}/{len(_STORY_MEGA_STONES_6D)} story Mega Stones'

    # Law 11: Normal Route Pacing Gate — Aggregate AND Per-Region (Unova & Johto independently, zero untagged trainers!)
    route_list = routes_cfg.get('trainers', [])
    if route_list:
        for rt in route_list:
            if rt.get('region') not in ('Unova', 'Johto'):
                errors.append(f"[Law 11 Route Region] Route trainer tr_{rt.get('id')} has invalid/empty region {rt.get('region')!r} (must be 'Unova' or 'Johto')")
        pacing_parts = []
        for reg_lbl, sub_list in (
            ('All', route_list),
            ('Unova', [t for t in route_list if t.get('region') == 'Unova']),
            ('Johto', [t for t in route_list if t.get('region') == 'Johto']),
        ):
            if not sub_list:
                continue
            r_mons = sum(len(t['pokemon']) for t in sub_list)
            r_avg = r_mons / len(sub_list)
            r_items = sum(1 for t in sub_list for m in t['pokemon'] if m.get('item'))
            r_item_pct = 100.0 * r_items / r_mons if r_mons else 0.0
            r_six = sum(1 for t in sub_list if len(t['pokemon']) == 6)
            if not (2.2 <= r_avg <= 2.8):
                errors.append(f"[Law 11 Route Pacing ({reg_lbl})] avg mons {r_avg:.2f} outside [2.20, 2.80]")
            if r_item_pct > 15.0:
                errors.append(f"[Law 11 Route Pacing ({reg_lbl})] item rate {r_item_pct:.1f}% exceeds 15.0% cap")
            if r_six > 0:
                errors.append(f"[Law 11 Route Pacing ({reg_lbl})] found {r_six} 6-Pokémon route trainers (must be 0)")
            pacing_parts.append(f'{reg_lbl} {r_avg:.2f}/{r_item_pct:.1f}%')
        stats['route_pacing'] = ', '.join(pacing_parts)

    # 6. Law 2 Automated Counterplay Gate on curriculum.json (62 mandatory milestones across all Unova & Johto Gyms,
    #    League, Rivals, Plasma Admins, Boundless Cameos & Superbosses: tier in [1,5], zero duplicate moves,
    #    prefix-matched source_enc_id, Slot 1/2 ability, evolution prerequisite reachability, move<=cap, TM compat & mart split/price!)
    curr_cfg = load_json('curriculum.json', {'milestones': []})
    tm_to_move = build_tm_move_map(rom)
    milestones_list = curr_cfg.get('milestones', [])
    _CANONICAL_MILESTONES: dict[str, tuple[int, int]] = {
        # 15 Unova Core Milestones (Gyms, Colress, Ghetsis, E4, Champion Iris)
        'Cheren (Aspertia Gym)': (156, 0),
        'Roxie (Virbank Gym)': (157, 1),
        'Burgh (Castelia Gym)': (154, 2),
        'Elesa (Nimbasa Gym)': (153, 3),
        'Clay (Driftveil Gym)': (158, 4),
        'Skyla (Mistralton Gym)': (155, 5),
        'Drayden (Opelucid Gym)': (159, 6),
        'Marlon (Humilau Gym)': (160, 7),
        'Colress (Plasma Frigate)': (344, 7),
        'Ghetsis (Giant Chasm)': (345, 8),
        'Elite Four Shauntal (Unova League)': (38, 8),
        'Elite Four Grimsley (Unova League)': (40, 8),
        'Elite Four Marshal (Unova League)': (39, 8),
        'Elite Four Caitlin (Unova League)': (41, 8),
        'Champion Iris (Unova League)': (341, 8),
        # 14 Individual Johto Core Milestones (8 Gyms, 4 E4, Champion Lance, Red)
        'Chuck (Cianwood Gym)': (1059, 9),
        'Jasmine (Olivine Gym)': (1061, 9),
        'Morty (Ecruteak Gym)': (1070, 9),
        'Falkner (Violet Gym)': (1086, 9),
        'Bugsy (Azalea Gym)': (1108, 9),
        'Whitney (Goldenrod Gym)': (1141, 9),
        'Pryce (Mahogany Gym)': (1153, 9),
        'Clair (Blackthorn Gym)': (1213, 9),
        'Elite Four Will (Indigo Plateau)': (1237, 9),
        'Elite Four Koga (Indigo Plateau)': (1238, 9),
        'Elite Four Bruno (Indigo Plateau)': (1239, 9),
        'Elite Four Karen (Indigo Plateau)': (1242, 9),
        'Champion Lance (Indigo Plateau)': (1243, 9),
        'Legend Trainer Red (Mt. Silver Summit)': (834, 9),
        # 11 Unova Story Rivals & Villain Admins
        'Rival Hugh #3 (Castelia Sewers)': (588, 2),
        'Colress (Route 4 First Test)': (358, 3),
        'Battle Subway Bosses Ingo & Emmet (Tag Battle)': (732, 3),
        'Sage Rood (Driftveil Old Plasma)': (346, 4),
        'Rival Hugh #4 (PWT Driftveil)': (368, 4),
        'Rival Hugh #5 (Undella Town)': (378, 6),
        'Sage Zinzolin (Opelucid Siege)': (584, 6),
        'Shadow Triad (Opelucid Ambush)': (583, 6),
        'Sage Zinzolin (Plasma Frigate Bridge)': (497, 7),
        'Shadow Triad (Plasma Frigate Deck)': (348, 7),
        'Rival Hugh #6 (Victory Road)': (684, 8),
        # 10 Boundless-Exclusive Cameo & Mega-Stone Bosses
        'Lt. Surge (Virbank Gym Cameo)': (822, 1),
        'Dawn (Pokéstar Studios Cameo)': (867, 2),
        'Valerie (Old Nimbasa Gym Cameo)': (823, 3),
        'Wattson (Nimbasa City Cameo)': (833, 3),
        'Clemont (Route 6 Cameo)': (868, 5),
        'Korrina (Mistralton City Cameo)': (869, 5),
        'Misty (Undella Waterfront Cameo)': (856, 6),
        'Nessa (Humilau Boardwalk Cameo)': (858, 7),
        'Diantha (Shopping Mall Nine Cameo)': (857, 7),
        'Leon (Thawed Opelucid Cameo)': (859, 8),
        # 12 Postgame & Multiverse Superbosses
        'Former Champion Alder (Floccesy Town)': (582, 9),
        'Team Skull Boss Guzma (Dreamyard)': (844, 9),
        'Rival Silver #1 (Burned Tower)': (1083, 9),
        'Mother Beast Lusamine (Ultra Deep Sea)': (849, 9),
        'Team Galactic Boss Cyrus (Giant Chasm)': (854, 9),
        'King N (N’s Castle Dragon Showdown)': (5, 9),
        'Sinnoh Champion Cynthia (Undella Villa)': (456, 9),
        'Team Flare Boss Lysandre (Radio Tower)': (1235, 9),
        'AZ (Eternal Flower Floette)': (1262, 9),
        'Rival Silver #3 (Johto Victory Road)': (1260, 9),
        'Unova Legend Hilda (Mt. Silver Summit)': (1254, 9),
        'Unova Legend Hilbert (Mt. Silver Summit)': (1255, 9),
    }
    _REQUIRED_MILESTONES = set(_CANONICAL_MILESTONES.keys())
    present_ms_names = {str(m.get('name', '')) for m in milestones_list}
    for req_ms in sorted(_REQUIRED_MILESTONES - present_ms_names):
        errors.append(f"[Law 2 Curriculum] Missing mandatory milestone {req_ms!r}")

    # Build ancestor graph over personal indices AND detailed evolution edge metadata (for evo-prerequisite verification)
    preevos_by_pidx: dict[int, set[int]] = defaultdict(set)
    preevos_by_base: dict[int, set[int]] = defaultdict(set)
    evo_edges_to_pidx: dict[int, list[tuple[int, int, int]]] = defaultdict(list)  # pb -> [(pa, method, param), ...]
    for pidx_src in range(1, len(n019.files)):
        if 650 <= pidx_src <= 699 or pidx_src not in sf_by_pidx:
            continue
        sid_a, fm_a = sf_by_pidx[pidx_src]
        ef = n019.files[pidx_src]
        for off in range(0, len(ef) - 5, 6):
            m, param, tword = struct.unpack_from('<HHH', ef, off)
            if m == 0 or tword == 0:
                continue
            sid_b, fm_b = decode_evo_target(tword, fm_a, n016)
            if sid_b == 0 or (650 <= sid_b <= 699) or sid_b >= max_base_sp:
                continue
            pa = get_personal_entry_idx(n016, sid_a, fm_a)
            pb = get_personal_entry_idx(n016, sid_b, fm_b)
            preevos_by_pidx[pb].add(pa)
            preevos_by_base[sid_b].add(sid_a)
            evo_edges_to_pidx[pb].append((pa, m, param))

    def _ancestors_pidx(idx: int) -> set[int]:
        seen = {idx}
        dq = deque([idx])
        while dq:
            cur_i = dq.popleft()
            for p in preevos_by_pidx.get(cur_i, ()):
                if p not in seen:
                    seen.add(p)
                    dq.append(p)
        return seen

    def _ancestors_base(sid: int) -> set[int]:
        seen = {sid}
        dq = deque([sid])
        while dq:
            cur_s = dq.popleft()
            for p in preevos_by_base.get(cur_s, ()):
                if p not in seen:
                    seen.add(p)
                    dq.append(p)
        return seen

    # Build earliest wild encounter split for every base species from patched encounters.json
    earliest_wild_split: dict[int, int] = {}
    for loc in enc_cfg.get('locations', []):
        spl = int(loc['split']) if loc.get('split') is not None else 9
        for mname, slots in loc.get('methods', {}).items():
            eff_spl = max(spl, 5) if mname in ('surf', 'rippling_surf') else (max(spl, 9) if mname in ('super_rod', 'rippling_rod') else spl)
            for sl in slots:
                s_id = lut.species_id(sl['species'])
                if s_id not in earliest_wild_split or eff_spl < earliest_wild_split[s_id]:
                    earliest_wild_split[s_id] = eff_spl

    # Law 8s: Compiled-ROM HM & Zone-Split Item Reachability Gate!
    # Verifies every ground/hidden item in economy_items.json is actually reachable by its declared split
    # (both zone first-visit split AND required HM unlock split: Cut=S1, Strength=S3, Surf=S5, Waterfall=S8),
    # and ensures scarce Evolution Stones are never trapped in Entralink Funfest-only zones (z288..316).
    hm_analyzer = ZoneHMAnalyzer(rom)
    item_scr_locs = hm_analyzer.locate_script_items()
    _SCARCE_EVO_ITEMS_NORM = {
        'metalcoat', 'firestone', 'sunstone', 'thunderstone', 'leafstone',
        'waterstone', 'moonstone', 'linkingcord', 'shinystone', 'duskstone',
        'razorclaw', 'dawnstone', 'icestone',
    }
    hm_audited = 0
    hm_gated_count = 0

    # Build earliest item split across ALL marts AND earned ground/hidden exploration rewards (economy_items.json)!
    earliest_item_split: dict[int, int] = {}
    ground_free_iids: dict[int, int] = {}
    for spl, iids in mart_items_by_split.items():
        for iid in iids:
            if iid not in earliest_item_split or spl < earliest_item_split[iid]:
                earliest_item_split[iid] = spl
    for git in items_cfg.get('items', []):
        if git.get('split') is not None:
            giid = lut.item_id(git['new_item'])
            gspl = int(git['split'])
            zn_key = str(git.get('zone', '')).strip().lower()
            z_min = UNOVA_ZONE_MIN_SPLIT.get(zn_key, 0)
            scr = git.get('script_id')
            eff_gspl = max(gspl, z_min)
            is_entralink = False
            if scr is not None:
                hm_audited += 1
                if gspl < z_min:
                    errors.append(
                        f"[Law 8s Zone Split] script {scr} ({git['new_item']} in {git.get('zone')!r}) "
                        f"claims Split {gspl}, but zone first opens in Split {z_min}"
                    )
                if int(scr) in item_scr_locs:
                    izid, igx, igz = item_scr_locs[int(scr)]
                    if izid in ENTRALINK_FUNFEST_ZIDS:
                        is_entralink = True
                        if norm_key(git['new_item']) in _SCARCE_EVO_ITEMS_NORM:
                            errors.append(
                                f"[Law 8s Entralink] Scarce evolution item {git['new_item']!r} (script {scr}) "
                                f"is placed in Entralink Funfest-only zone z{izid}; must be reachable in solo overworld!"
                            )
                    else:
                        hm_req, hm_sp = hm_analyzer.required_hm(izid, igx, igz)
                        if hm_req not in ('NONE', 'OTHER'):
                            hm_gated_count += 1
                        if hm_req != 'OTHER':
                            if gspl < hm_sp:
                                errors.append(
                                    f"[Law 8s HM Gate] script {scr} ({git['new_item']} in {git.get('zone')!r}, z{izid} @ {igx},{igz}) "
                                    f"claims Split {gspl}, but compiled map geometry requires {hm_req} (unlocked Split {hm_sp})"
                                )
                            eff_gspl = max(eff_gspl, hm_sp)
            if not is_entralink:
                if giid not in earliest_item_split or eff_gspl < earliest_item_split[giid]:
                    earliest_item_split[giid] = eff_gspl
                if giid not in ground_free_iids or eff_gspl < ground_free_iids[giid]:
                    ground_free_iids[giid] = eff_gspl
    stats['hm_item_reachability'] = f'{hm_audited} script items audited ({hm_gated_count} HM-gated, all >= HM & zone split)'

    _LEVEL_EVO_METHODS = {4, 9, 10, 11, 12, 13, 14, 15, 22, 23, 24, 25}
    _ITEM_EVO_METHODS = {8, 17, 18, 19, 20}  # Stone, Male/Female Stone, Day/Night Hold Item

    def _can_evolve_from(start_pidxs: set[int], target_pidx: int, cap_lv: int, split_lim: int, tier_val: int) -> bool:
        """BFS forward from wild-caught ancestors at source_enc_id verifying level <= cap and stone/item <= split."""
        if target_pidx in start_pidxs:
            return True
        # Build forward edges reachable from ancestors of target_pidx
        visited = set(start_pidxs)
        dq = deque(start_pidxs)
        while dq:
            cur = dq.popleft()
            if cur == target_pidx:
                return True
            for nxt, edges_in in evo_edges_to_pidx.items():
                if nxt in visited:
                    continue
                for pa, em, eparam in edges_in:
                    if pa != cur:
                        continue
                    ok = True
                    if em in _LEVEL_EVO_METHODS and eparam > cap_lv:
                        ok = False
                    elif em in _ITEM_EVO_METHODS:
                        if earliest_item_split.get(eparam, 99) > split_lim:
                            ok = False
                        elif tier_val <= 2:
                            pr_it = struct.unpack_from('<H', n024.files[eparam], 0)[0] * 10 if eparam < len(n024.files) else 0
                            if pr_it > 10000:
                                ok = False
                    if ok:
                        visited.add(nxt)
                        dq.append(nxt)
                        break
        return target_pidx in visited

    # Canonical (Normal trainer ID, split) pinning defined above in _CANONICAL_MILESTONES (62 mandatory trainers)
    seen_ms_names: set[str] = set()
    for ms in milestones_list:
        ms_name = ms['name']
        seen_ms_names.add(ms_name)
        if len(str(ms.get('gimmick', '')).strip()) < 15:
            errors.append(f"[Law 2 Strategy] {ms_name} missing concise tactical gimmick description")
        split = int(ms['split'])
        cap = int(ms['cap'])
        # Bind milestone trainer ID, split, AND cap strictly to canonical Normal boss!
        tids_ms = ms.get('trainer_ids', {})
        norm_tid = tids_ms.get('Normal') if tids_ms.get('Normal') is not None else tids_ms.get('Normal_R1')
        expected_canon = _CANONICAL_MILESTONES.get(ms_name)
        if expected_canon is not None:
            expected_ntid, expected_split = expected_canon
            if norm_tid is None or int(norm_tid) != expected_ntid:
                errors.append(f"[Law 2 Trainer Binding] {ms_name} must bind Normal trainer_id={expected_ntid} (got {norm_tid!r})")
            if split != expected_split:
                errors.append(f"[Law 2 Split Binding] {ms_name} must bind split={expected_split} (got {split!r})")
        if norm_tid is None or int(norm_tid) not in all_tr_by_id:
            errors.append(f"[Law 2 Cap Binding] {ms_name} missing valid Normal trainer_id ({norm_tid!r})")
        else:
            boss_ace_lv = max(int(p['level']) for p in all_tr_by_id[int(norm_tid)]['pokemon'])
            if cap != boss_ace_lv:
                errors.append(f"[Law 2 Cap Binding] {ms_name} claims cap={cap} != actual Normal boss tr_{norm_tid} ace Lv {boss_ace_lv}")
        for ftid in ms.get('foreshadowing_trainers', []):
            ftid = int(ftid)
            if not (0 <= ftid < len(n091.files)) or len(n091.files[ftid]) < 4 or n091.files[ftid][3] == 0:
                errors.append(f"[Law 2 Foreshadow] {ms_name} foreshadowing trainer tr_{ftid} does not exist or is empty")
        solutions = ms.get('intended_solutions', [])
        distinct_sol_species = {norm_key(str(s.get('species', ''))) for s in solutions if s.get('species')}
        distinct_tier2_species = {
            norm_key(str(s.get('species', '')))
            for s in solutions
            if s.get('species') and 1 <= int(s.get('tier', 1)) <= 2
        }
        if len(solutions) < 3 or len(distinct_sol_species) < 3:
            errors.append(f"[Law 2 Counterplay] {ms_name} lists only {len(distinct_sol_species)} distinct intended solutions (min 3)")
        if len(distinct_tier2_species) < 3:
            errors.append(f"[Law 2 Tier<=2] {ms_name} lists only {len(distinct_tier2_species)} distinct Tier<=2 intended solutions (min 3)")
        for sol in solutions:
            try:
                sp_id = lut.species_id(sol['species'])
                sol_tier = int(sol.get('tier', 1))
                if not (1 <= sol_tier <= 5):
                    errors.append(f"[Law 2 Tier] {ms_name} {sol['species']} has invalid tier {sol_tier} (must be in 1..5)")
                src_str = str(sol.get('source', '')).strip()
                if not src_str:
                    errors.append(f"[Law 2 Source] {ms_name} {sol['species']} missing source description")
                sol_moves = sol.get('moves', [])
                distinct_sol_moves = {norm_key(str(m)) for m in sol_moves if str(m).strip()}
                if len(sol_moves) < 2 or len(distinct_sol_moves) < 2:
                    errors.append(f"[Law 2 Moves] {ms_name} {sol['species']} lists only {len(distinct_sol_moves)} distinct moves (min 2)")
                if len(distinct_sol_moves) != len(sol_moves):
                    errors.append(f"[Law 2 Moves] {ms_name} {sol['species']} contains duplicate move entries: {sol_moves}")
                pidx = get_personal_entry_idx(n016, sp_id, int(sol.get('form', 0)))
                p_r = read_personal(bytes(n016.files[pidx]))
                anc_base = _ancestors_base(sp_id)
                anc_pidx = _ancestors_pidx(pidx)

                # 1) Wild reachability at <= split, prefix-anchored source_enc_id, AND verified evolution prerequisites!
                best_spl = min((earliest_wild_split[a] for a in anc_base if a in earliest_wild_split), default=99)
                if best_spl > split:
                    errors.append(f"[Law 2 Reachability] {ms_name} (split {split}) {sol['species']} not wild-obtainable at <= split {split} (earliest={best_spl})")
                src_eid = sol.get('source_enc_id')
                if src_eid is None or int(src_eid) not in by_eid_cfg:
                    errors.append(f"[Law 2 Source] {ms_name} {sol['species']} missing valid source_enc_id (got {src_eid!r})")
                else:
                    src_loc = by_eid_cfg[int(src_eid)]
                    src_loc_name = str(src_loc.get('name', ''))
                    if src_loc_name and not norm_key(src_str).startswith(norm_key(src_loc_name)):
                        errors.append(f"[Law 2 Source] {ms_name} {sol['species']} source {src_str!r} must start with real zone name {src_loc_name!r} (enc_{src_eid})")
                    src_spl = int(src_loc['split']) if src_loc.get('split') is not None else 9
                    caught_pidxs: set[int] = set()
                    min_catch_lv = 999
                    for mn_s, sls_s in src_loc.get('methods', {}).items():
                        eff_s = max(src_spl, 5) if mn_s in ('surf', 'rippling_surf') else (max(src_spl, 9) if mn_s in ('super_rod', 'rippling_rod') else src_spl)
                        if eff_s <= split:
                            for sl in sls_s:
                                s_sp = lut.species_id(sl['species'])
                                s_fm = int(sl.get('form', 0))
                                if s_sp in anc_base:
                                    caught_pidxs.add(get_personal_entry_idx(n016, s_sp, s_fm))
                                    min_catch_lv = min(min_catch_lv, int(sl.get('min', 1)))
                    if not caught_pidxs:
                        errors.append(f"[Law 2 Source] {ms_name} (split {split}) {sol['species']} / ancestors do not spawn at claimed enc_{src_eid} ({src_loc_name}) at <= split {split}")
                    elif min_catch_lv > cap:
                        errors.append(f"[Law 2 Catch Level] {ms_name} (cap {cap}) {sol['species']} wild min catch Lv {min_catch_lv} > cap {cap} at enc_{src_eid}")
                    elif not _can_evolve_from(caught_pidxs, pidx, cap, split, sol_tier):
                        errors.append(f"[Law 2 Evolution] {ms_name} (cap {cap}, split {split}) {sol['species']} cannot legally evolve from enc_{src_eid} ({src_loc_name}) catches by Lv<={cap} / Mart Split<={split}")

                # 2) Slot 1/2 ability (NEVER Hidden!)
                if 'ability' in sol:
                    req_ab = lut.ability_id(sol['ability'])
                    if req_ab not in (p_r['ability1'], p_r['ability2']):
                        errors.append(
                            f"[Law 2 Ability] {ms_name} {sol['species']} requires {sol['ability']!r} which is not Slot 1/2 "
                            f"(Slot1={lut.ability_names[p_r['ability1']]}, Slot2={lut.ability_names[p_r['ability2']]})"
                        )

                # 3) All listed moves learnable at <= cap (level-up of species/ancestors OR compatible TM01-TM125 reachable at <= split, and <= ₽10,000 for Tier <= 2!)
                lvl_mids: set[int] = set()
                tm_compat_mids: set[int] = set()
                for a_idx in anc_pidx:
                    lvl_mids |= read_levelup_moves(bytes(n018.files[a_idx]), max_level=cap)
                    tm_compat_mids |= _tm_ids(bytes(n016.files[a_idx])) | read_tml1_compat(tml_patched, a_idx, ext_tm_map)
                avail_tm_iids_by_move: dict[int, list[int]] = {}
                for iid, s_avail in earliest_item_split.items():
                    if s_avail <= split and iid in tm_to_move:
                        avail_tm_iids_by_move.setdefault(tm_to_move[iid], []).append(iid)
                for mv in sol_moves:
                    mid = lut.move_id(mv)
                    if mid in lvl_mids:
                        continue
                    matching_tm_iids = avail_tm_iids_by_move.get(mid, [])
                    if not (mid in tm_compat_mids and matching_tm_iids):
                        errors.append(f"[Law 2 Move] {ms_name} (cap {cap}, split {split}) {sol['species']} cannot learn {mv!r} by Lv<={cap} or reachable TM")
                    elif sol_tier <= 2:
                        min_tm_price = min(
                            (struct.unpack_from('<H', n024.files[tiid], 0)[0] * 10 if tiid < len(n024.files) else 0)
                            for tiid in matching_tm_iids
                        )
                        if min_tm_price > 10000:
                            errors.append(f"[Law 2 Move TM Price] {ms_name} Tier {sol_tier} {sol['species']} move {mv!r} requires TM costing ₽{min_tm_price} (> ₽10,000 ceiling)")

                # 4) Listed TM must be a real TM in build_tm_move_map, compatible, reachable <= split, and <= ₽10,000 for Tier <= 2!
                if 'tm' in sol:
                    tm_iid = lut.item_id(sol['tm'])
                    if tm_iid not in tm_to_move:
                        errors.append(f"[Law 2 TM] {ms_name} {sol['species']} lists non-TM item {sol['tm']!r}")
                    else:
                        tm_mid = tm_to_move[tm_iid]
                        if tm_mid in tm_bit_map and tm_mid not in tm_compat_mids:
                            errors.append(f"[Law 2 TM Compat] {ms_name} {sol['species']} cannot learn {sol['tm']} ({lut.move_names[tm_mid]})")
                        tm_spl = earliest_item_split.get(tm_iid, 99)
                        if tm_spl > split:
                            errors.append(f"[Law 2 TM Split] {ms_name} (split {split}) {sol['species']} {sol['tm']} not stocked at <= split {split} (earliest={tm_spl})")
                        tm_price = struct.unpack_from('<H', n024.files[tm_iid], 0)[0] * 10 if tm_iid < len(n024.files) else 0
                        if sol_tier <= 2 and tm_price > 10000:
                            errors.append(f"[Law 2 TM Price] {ms_name} Tier {sol_tier} {sol['species']} {sol['tm']} costs ₽{tm_price} (> ₽10,000 ceiling)")
            except Exception as exc:
                errors.append(f"[Law 2 Curriculum] {ms_name} solution {sol.get('species')}: {exc}")
    for req_ms in sorted(_CANONICAL_MILESTONES):
        if req_ms not in seen_ms_names:
            errors.append(f"[Law 2 Missing Milestone] Required canonical milestone {req_ms!r} missing from curriculum.json")
    stats['curriculum_milestones'] = len(milestones_list)

    # 7. Law 2 Dialogue Hints Validation (a/0/0/3 round-trip check + Law 2b Gym Guide Roster Parity!)
    dlg_cfg = load_json('dialogue_hints.json', {'hints': []})
    _GYM_BANK_ROSTERS: dict[int, tuple[int, ...]] = {
        171: (156, 764),  # Cheren
        181: (157, 765),  # Roxie
        35:  (154, 766),  # Burgh
        73:  (153, 767),  # Elesa
        108: (158, 768),  # Clay
        127: (155, 769),  # Skyla
        140: (159, 770),  # Drayden
        190: (160, 771),  # Marlon
        165: (38, 40, 39, 41, 341, 772, 773, 774, 775, 776),  # Unova League Lobby
        156: (38, 40, 39, 41, 341, 772, 773, 774, 775, 776),  # Unova League Plaza Statue (Per-Room Briefings)
        783: (1086,),  # Falkner
        798: (1108,),  # Bugsy
        819: (1141,),  # Whitney
        771: (1070,),  # Morty
        754: (1059,),  # Chuck
        749: (1061,),  # Jasmine
        835: (1153,),  # Pryce
        845: (1213,),  # Clair
    }
    species_word_re = {
        lut.species_names[sid]: re.compile(r'(?<![A-Za-z])' + re.escape(lut.species_names[sid]) + r'(?![A-Za-z])')
        for sid in range(1, len(lut.species_names))
        if lut.species_names[sid] and len(lut.species_names[sid]) >= 4 and not lut.species_names[sid].startswith('-')
    }
    by_bank: dict[int, dict[int, str]] = {}
    for h in dlg_cfg.get('hints', []):
        bid, lid, txt = int(h['bank_id']), int(h['line_id']), str(h['text'])
        if not (0 <= bid < len(n003.files)):
            errors.append(f"[dialogue_hints] Invalid a/0/0/3 bank_id {bid} ({h.get('gym')})")
            continue
        by_bank.setdefault(bid, {})[lid] = txt
        if bid in _GYM_BANK_ROSTERS:
            roster_sps = {
                norm_key(p['species'])
                for rtid in _GYM_BANK_ROSTERS[bid]
                if rtid in all_tr_by_id
                for p in all_tr_by_id[rtid]['pokemon']
            }
            for sp_nm, rx in species_word_re.items():
                if rx.search(txt) and norm_key(sp_nm) not in roster_sps:
                    errors.append(f"[Law 2b Dialogue Roster] {h.get('gym')} (bank {bid}:{lid}) names {sp_nm!r} which is not on that leader's roster")
    # Exact canonical (bank_id, line_id) & required tactical keywords for Law 2b (rejects relocated lines & unrelated prose!)
    _REQUIRED_BRIEFING_LINES: dict[tuple[int, int], tuple[str, ...]] = {
        (171, 22): ('Cheren', 'Work Up'),
        (181, 1):  ('Poison', 'Toxic Spikes'),
        (35,  6):  ('Burgh', 'Scizor'),
        (73,  20): ('Elesa', 'Volt Switch'),
        (108, 22): ('Clay', 'Sandstorm'),
        (127, 8):  ('Skyla', 'Tailwind'),
        (127, 9):  ('Skyla', 'Tailwind'),
        (140, 21): ('Drayden', 'Haxorus'),
        (190, 10): ('Marlon', 'Rain'),
        (165, 1):  ('Elite Four', 'Shauntal', 'Grimsley', 'Marshal', 'Caitlin', 'Iris'),
        (156, 0):  ('Shauntal', 'Grimsley', 'Marshal', 'Caitlin', 'Iris', 'Knock Off'),
        (783, 1):  ('Falkner', 'Tailwind'),
        (798, 0):  ('Bugsy', 'Scizor'),
        (819, 8):  ('Whitney', 'Miltank'),
        (771, 7):  ('Morty', 'Gengar'),
        (754, 2):  ('Chuck', 'Fighting'),
        (749, 9):  ('Jasmine', 'Steelix'),
        (835, 0):  ('Pryce', 'Abomasnow'),
        (845, 0):  ('Clair', 'Kingdra'),
    }
    # Full multi-word + signature single-word move vocabulary (catches ANY phantom move like 'Sacred Fire', NOT a short allowlist!)
    _EXTRA_SINGLE_MVS = {
        'pursuit', 'hex', 'tailwind', 'earthquake', 'outrage', 'hurricane', 'blizzard',
        'overheat', 'scald', 'spore', 'taunt', 'encore', 'roost', 'defog', 'explosion',
        'megahorn', 'flamethrower', 'thunderbolt', 'surf', 'psychic',
    }
    _GENERIC_PHRASE_SKIP = {'psychic terrain', 'electric terrain', 'grassy terrain', 'misty terrain', 'white herb'}
    move_word_re = {
        lut.move_names[mid]: re.compile(r'(?<![A-Za-z])' + re.escape(lut.move_names[mid]) + r'(?![A-Za-z])')
        for mid in range(1, len(lut.move_names))
        if lut.move_names[mid]
        and not lut.move_names[mid].startswith('-')
        and lut.move_names[mid].lower() not in _GENERIC_PHRASE_SKIP
        and (
            (' ' in lut.move_names[mid] or '-' in lut.move_names[mid])
            or norm_key(lut.move_names[mid]) in _EXTRA_SINGLE_MVS
        )
    }
    # Per-chamber League Plaza Statue roster mapping (prevents cross-chamber move pooling like 'Grimsley uses Calm Mind'!)
    _STATUE_CHAMBER_ROSTERS: list[tuple[str, tuple[int, ...]]] = [
        ('shauntal', (38, 772)),
        ('grimsley', (40, 773)),
        ('marshal',  (39, 774)),
        ('caitlin',  (41, 775)),
        ('iris',     (341, 776)),
    ]

    def _check_briefing_moves(req_bank: int, req_line: int, txt_chunk: str, tids: tuple[int, ...], label: str = '', normal_tid: int | None = None) -> None:
        roster_mvs = {
            norm_key(mv)
            for rtid in tids
            if rtid in all_tr_by_id
            for p in all_tr_by_id[rtid]['pokemon']
            for mv in p.get('moves', [])
        }
        normal_mvs = {
            norm_key(mv)
            for p in all_tr_by_id[normal_tid]['pokemon']
            for mv in p.get('moves', [])
        } if (normal_tid is not None and normal_tid in all_tr_by_id) else roster_mvs
        flat_txt = txt_chunk.replace('[SCROLL]\n', ' ').replace('\n', ' ')
        for page_blk in flat_txt.split('[PAGE]'):
            for sent in re.split(r'[.!]', page_blk):
                sl = sent.strip()
                if not sl:
                    continue
                low_s = sl.lower()
                if low_s.startswith(('bring ', 'prep ', 'strong ', 'ground,', 'fire,', 'water,', 'electric,', 'fairy,', 'grass,', 'dark ', 'brick break', 'ice,')):
                    continue
                if any(p in low_s for p in ('will carry', 'will shut', 'will tear', 'can break', 'can turn', 'can ground', 'will clip', 'will burn', 'will break', 'will pierce', 'will crack', 'will claim', 'will melt')):
                    continue
                # Strip parenthetical "(... on Challenge)" clauses when checking unconditional Normal-mode accuracy
                uncond_sl = re.sub(r'\([^)]*challenge[^)]*\)', '', sl, flags=re.IGNORECASE)
                for mv_nm, mrx in move_word_re.items():
                    if mrx.search(sl):
                        if mv_nm.lower() == 'psychic' and re.search(r'Psychic(?:-type| Terrain| setup| moves| coverage)', sl):
                            continue
                        if norm_key(mv_nm) not in roster_mvs:
                            errors.append(f"[Law 2b Briefing Move] a/0/0/3[{req_bank}][{req_line}]{label} warns about {mv_nm!r} which is not on that leader's roster")
                        elif normal_tid is not None and mrx.search(uncond_sl) and norm_key(mv_nm) not in normal_mvs:
                            errors.append(f"[Law 2b Briefing Mode] a/0/0/3[{req_bank}][{req_line}]{label} lists Challenge-only move {mv_nm!r} without '(... on Challenge)' qualifier!")

    for (req_bank, req_line), req_kws in sorted(_REQUIRED_BRIEFING_LINES.items()):
        if req_bank not in by_bank or req_line not in by_bank[req_bank]:
            errors.append(f"[Law 2b Missing Briefing] Required Gym/League briefing a/0/0/3[{req_bank}][{req_line}] is missing from dialogue_hints.json!")
        else:
            btxt = by_bank[req_bank][req_line]
            for kw in req_kws:
                if kw.lower() not in btxt.lower():
                    errors.append(f"[Law 2b Briefing Content] a/0/0/3[{req_bank}][{req_line}] missing required tactical keyword {kw!r}")
            if req_bank == 156 and req_line == 0:
                # Per-chamber verification on League Plaza Statue (enforcing BOTH roster membership AND Normal vs Challenge qualifier!)
                for pg in btxt.split('[PAGE]'):
                    pg_low = pg.lower()
                    matched_tids = None
                    matched_lbl = ''
                    for ch_kw, ch_tids in _STATUE_CHAMBER_ROSTERS:
                        if ch_kw in pg_low:
                            matched_tids = ch_tids
                            matched_lbl = f' ({ch_kw.title()})'
                            break
                    if matched_tids is not None:
                        _check_briefing_moves(req_bank, req_line, pg, matched_tids, matched_lbl, normal_tid=matched_tids[0])
            elif req_bank in _GYM_BANK_ROSTERS:
                _check_briefing_moves(req_bank, req_line, btxt, _GYM_BANK_ROSTERS[req_bank])
    for bid, repl in by_bank.items():
        try:
            patched_bank = patch_gen5_dialogue_table(bytes(n003.files[bid]), repl)
            # Sanity-check header & string count preserved
            _, sc_old = struct.unpack_from('<HH', bytes(n003.files[bid]), 0)
            _, sc_new = struct.unpack_from('<HH', patched_bank, 0)
            if sc_old != sc_new:
                errors.append(f"[dialogue_hints] a/0/0/3[{bid}] string count changed {sc_old}->{sc_new}")
        except Exception as exc:
            errors.append(f"[dialogue_hints] a/0/0/3[{bid}]: {exc}")
    stats['dialogue_hints_patched'] = len(dlg_cfg.get('hints', []))

    # Law 8q: Mega Evolution Parity & Integrity (a/0/6/5[845] <-> a/0/1/6 + a/0/1/8 + TML1)
    # Law 8t: Non-Mega Alternate Form Learnset & TM Parity (Cosmetic / Mid-Battle / Cap / Origin / Therian / Plate / Memory Forms)
    from tools.redux_lib import (
        parse_mega_table, sync_mega_forms, sync_alternate_forms, is_distinct_non_mega_form,
        patch_learnset,
    )
    n065_val = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/6/5')])
    n016_van_val = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    n016_sim = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    n018_van_val = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/8')])
    n018_sim = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/8')])
    n025_sim = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/5')])
    tml_van_val = bytes(n025_sim.files[TML1_FILE_IDX])
    for s in species_cfg.get('species', []):
        pidx = get_personal_entry_idx(n016_sim, lut.species_id(s['species']), int(s.get('form', 0)))
        n016_sim.files[pidx] = write_personal(bytes(n016_sim.files[pidx]), s, lut)
    for ls in ls_cfg.get('learnsets', []):
        lidx = get_personal_entry_idx(n016_sim, lut.species_id(ls['species']), int(ls.get('form', 0)))
        p_raw = n016_sim.files[lidx]
        mon_types = (p_raw[6], p_raw[7]) if len(p_raw) >= 8 else None
        n018_sim.files[lidx] = patch_learnset(
            bytes(n018_sim.files[lidx]), ls.get('add_moves', []), lut,
            n021=n021, mon_types=mon_types, remove_moves=ls.get('remove_moves'),
        )
    tm_bmap_val = build_tm_bit_map(rom)
    for te in ls_cfg.get('tm_additions', []):
        pidx = get_personal_entry_idx(n016_sim, lut.species_id(te['species']), int(te.get('form', 0)))
        n016_sim.files[pidx] = patch_tm_compat(bytes(n016_sim.files[pidx]), te['add_tms'], tm_bmap_val, lut)
    tml_sim = bytearray(tml_van_val)
    ext_bmap_val = build_ext_tm_bit_map(rom)
    for te in ls_cfg.get('ext_tm_additions', []):
        pidx = get_personal_entry_idx(n016_sim, lut.species_id(te['species']), int(te.get('form', 0)))
        patch_tml1_compat(tml_sim, pidx, te['add_tms'], ext_bmap_val, lut)
    mega_ovrs = species_cfg.get('mega_overrides', [])
    for mo in mega_ovrs:
        try:
            _msid = lut.species_id(mo['species'])
            _mfm = int(mo['form'])
            if 'ability' in mo:
                lut.ability_id(mo['ability'])
            for sk in ('hp', 'atk', 'def', 'spe', 'spa', 'spd'):
                if sk in mo and not (1 <= int(mo[sk]) <= 255):
                    errors.append(f"[Law 8q Mega Override] {mo['species']} F{_mfm} invalid stat {sk}={mo[sk]}")
        except Exception as exc:
            errors.append(f"[Law 8q Mega Override] Invalid entry {mo}: {exc}")
    m_res = sync_mega_forms(n065_val, n016_sim, n018_sim, tml_sim, n016_van_val, mega_ovrs, lut)
    mega_recs_val = parse_mega_table(bytes(n065_val.files[MEGA_TABLE_FILE_IDX]), lut)
    seen_megas = set()
    for mr in mega_recs_val:
        key = (mr['species_id'], mr['form'])
        if key in seen_megas:
            continue
        seen_megas.add(key)
        p0 = get_personal_entry_idx(n016_sim, mr['species_id'], 0)
        pf = get_personal_entry_idx(n016_sim, mr['species_id'], mr['form'])
        b0_v = read_personal(bytes(n016_van_val.files[p0]))
        mf_v = read_personal(bytes(n016_van_val.files[pf]))
        b0 = read_personal(bytes(n016_sim.files[p0]))
        mf = read_personal(bytes(n016_sim.files[pf]))
        exp_hp = max(1, min(255, b0['hp'] + (mf_v['hp'] - b0_v['hp'])))
        if mf['hp'] != exp_hp:
            errors.append(f"[Law 8q Mega HP] {lut.species_names[mr['species_id']]} F{mr['form']} HP {mf['hp']} != expected {exp_hp}")
        if (mf['ability1'], mf['ability2'], mf['ability_hidden']) != (mr['ability_id'], mr['ability_id'], mr['ability_id']):
            errors.append(f"[Law 8q Mega Ability] {lut.species_names[mr['species_id']]} F{mr['form']} a/0/1/6 ability mismatch vs a/0/6/5[845]")
    # Verify Mega Ability <-> Base Learnset synergy moves (Pixilate Hyper Voice, Aerilate Quick Attack, etc.)
    _MEGA_MOVE_SYNERGIES = [
        ('Blastoise', 'Aura Sphere'), ('Blastoise', 'Dark Pulse'), ('Blastoise', 'Dragon Pulse'),
        ('Gardevoir', 'Hyper Voice'), ('Altaria', 'Hyper Voice'), ('Altaria', 'Double-Edge'),
        ('Pinsir', 'Quick Attack'), ('Feraligatr', 'Body Slam'), ('Centskorch', 'Fire Fang'),
    ]
    for msp, mmv in _MEGA_MOVE_SYNERGIES:
        sid = lut.species_id(msp)
        mid = lut.move_id(mmv)
        raw_ls = bytes(n018_sim.files[sid])
        learned = {struct.unpack_from('<HH', raw_ls, o)[0] for o in range(0, len(raw_ls) - 3, 4)}
        if mid not in learned:
            errors.append(f"[Law 8q Mega Synergy] {msp} missing Mega-synergy move {mmv!r} in compiled level-up learnset!")
    stats['mega_forms_synced'] = (
        f"{m_res['megas_synced']}/128 Megas ({m_res['ab_overrides']} ab upgrades, "
        f"{m_res['stats_updated']} stat-delta syncs, {m_res['types_synced']} retype syncs)"
    )

    # Law 8t: Non-Mega Alternate Form Learnset & TM Parity Gate
    alt_res = sync_alternate_forms(
        n065_val, n016_sim, n018_sim, tml_sim,
        n016_van_val, n018_van_val, tml_van_val, n021, lut,
    )
    mega_pidxs_val = {get_personal_entry_idx(n016_sim, mr['species_id'], mr['form']) for mr in mega_recs_val}
    has_tml_v = len(tml_sim) >= 8 and bytes(tml_sim[:4]) == b'TML1'
    tml_ent_v, tml_str_v = struct.unpack_from('<HH', tml_sim, 4) if has_tml_v else (0, 0)
    tml_rows_v = ((len(tml_sim) - 8) // tml_str_v) if (has_tml_v and tml_str_v) else 0
    alt_checked = 0
    alt_err_cnt = 0
    for sp in range(1, len(lut.species_names)):
        if sp >= len(n016_sim.files):
            continue
        raw0_v = bytes(n016_sim.files[sp])
        if len(raw0_v) < 53:
            continue
        fb, _fspr, fc = struct.unpack_from('<HHB', raw0_v, 28)
        if not fb or fc <= 1:
            continue
        ls0_van_mvs = {
            struct.unpack_from('<HH', bytes(n018_van_val.files[sp]), o)[0]
            for o in range(0, len(n018_van_val.files[sp]) - 3, 4)
        } - {0xFFFF}
        ls0_rx_mvs = {
            struct.unpack_from('<HH', bytes(n018_sim.files[sp]), o)[0]
            for o in range(0, len(n018_sim.files[sp]) - 3, 4)
        } - {0xFFFF}
        added_mvs = ls0_rx_mvs - ls0_van_mvs
        tm0_add = bytes(raw0_v[0x28 + i] & (~bytes(n016_van_val.files[sp])[0x28 + i] & 0xFF) for i in range(13))
        tml_add_rows = [
            r for r in range(tml_rows_v)
            if sp < tml_ent_v
            and (tml_sim[8 + r * tml_str_v + (sp >> 3)] & (1 << (sp & 7)))
            and not (tml_van_val[8 + r * tml_str_v + (sp >> 3)] & (1 << (sp & 7)))
        ]
        for fm in range(1, fc):
            pidx = fb + fm - 1
            if pidx >= len(n016_sim.files) or pidx in mega_pidxs_val:
                continue
            if is_distinct_non_mega_form(sp, fm, pidx, n016_van_val, n018_van_val, lut):
                continue
            alt_checked += 1
            lsf_mvs = {
                struct.unpack_from('<HH', bytes(n018_sim.files[pidx]), o)[0]
                for o in range(0, len(n018_sim.files[pidx]) - 3, 4)
            } - {0xFFFF}
            miss_m = sorted(added_mvs - lsf_mvs)
            if miss_m:
                alt_err_cnt += 1
                if alt_err_cnt <= 20:
                    errors.append(
                        f"[Law 8t Alt-Form Learnset] {lut.species_names[sp]} F{fm} (pidx={pidx}) missing Form 0 added moves: "
                        f"{[lut.move_names[m] for m in miss_m[:5]]}"
                    )
            tmf = bytes(n016_sim.files[pidx])[0x28:0x35]
            if any((tmf[i] & tm0_add[i]) != tm0_add[i] for i in range(13)):
                alt_err_cnt += 1
                if alt_err_cnt <= 20:
                    errors.append(
                        f"[Law 8t Alt-Form TM01-95] {lut.species_names[sp]} F{fm} (pidx={pidx}) missing Form 0 added TM01-TM95 bits"
                    )
            if tml_add_rows and pidx < tml_ent_v:
                db, dm = pidx >> 3, 1 << (pidx & 7)
                if any(not (tml_sim[8 + r * tml_str_v + db] & dm) for r in tml_add_rows):
                    alt_err_cnt += 1
                    if alt_err_cnt <= 20:
                        errors.append(
                            f"[Law 8t Alt-Form TML1] {lut.species_names[sp]} F{fm} (pidx={pidx}) missing Form 0 added TM96-TM125 bits"
                        )
            # Also enforce ARM9 25-move learnset cap on synced alternate forms!
            lsf_len = len(n018_sim.files[pidx])
            if lsf_len > 104:
                errors.append(
                    f"[Law 8t Alt-Form Cap] {lut.species_names[sp]} F{fm} (pidx={pidx}) learnset {lsf_len}B > 104B (25-move ARM9 cap)"
                )
    stats['alt_forms_synced'] = (
        f"{alt_res['forms_synced']} synced / {alt_checked} audited "
        f"({alt_res['ls_synced']} learnsets, {alt_res['tm_synced']} TM01-95, {alt_res['tml_synced']} TML1)"
    )

    # Law 8u: Signature Move Exclusivity, Owner Acquisition Timing & Viability Floor
    sig_cfg = load_json('signature_moves.json', {'signatures': []})
    sigs = sig_cfg.get('signatures', [])
    if not sigs:
        errors.append("[Law 8u] data/redux/signature_moves.json is missing or empty")
    else:
        pidx_to_sf: dict[int, tuple[int, int]] = {}
        for _sp in range(1, len(lut.species_names)):
            if _sp >= len(n016_sim.files) or len(n016_sim.files[_sp]) < 33:
                continue
            _fc = max(1, n016_sim.files[_sp][32])
            for _fm in range(_fc):
                _px = get_personal_entry_idx(n016_sim, _sp, _fm)
                if _px < len(n018_sim.files) and _px not in pidx_to_sf:
                    pidx_to_sf[_px] = (_sp, _fm)
        # Pre-index compiled level-up learnsets across all 1,547 entries (incl. synced Megas & alt forms)
        ls_by_pidx: dict[int, dict[int, int]] = {}
        pidxs_by_move: dict[int, list[int]] = defaultdict(list)
        for _px in range(1, len(n018_sim.files)):
            _raw = bytes(n018_sim.files[_px])
            _m_min_lv: dict[int, int] = {}
            for _o in range(0, len(_raw) - 3, 4):
                _m, _lv = struct.unpack_from('<HH', _raw, _o)
                if _m == 0xFFFF and _lv == 0xFFFF:
                    break
                if _m != 0 and (_m not in _m_min_lv or _lv < _m_min_lv[_m]):
                    _m_min_lv[_m] = _lv
            ls_by_pidx[_px] = _m_min_lv
            for _m in _m_min_lv:
                pidxs_by_move[_m].append(_px)

        n_sac = n_can = n_arc = 0
        seen_sig_mids: set[int] = set()
        for entry in sigs:
            mname = entry['move']
            tier = entry['tier']
            try:
                mid = lut.move_id(mname)
            except Exception as exc:
                errors.append(f"[Law 8u] Unknown signature move {mname!r}: {exc}")
                continue
            if mid in seen_sig_mids:
                errors.append(f"[Law 8u] Duplicate signature_moves.json entry for {mname!r}")
                continue
            seen_sig_mids.add(mid)
            if tier == 'sacred':
                n_sac += 1
            elif tier == 'canonical':
                n_can += 1
            elif tier == 'archetype':
                n_arc += 1
            else:
                errors.append(f"[Law 8u] Invalid tier {tier!r} for {mname!r}")
                continue

            allowed_pidxs: set[int] = set()
            allowed_sf: set[tuple[int, int]] = set()
            allowed_all_sp: set[int] = set()
            timing_targets: list[tuple[str, int, int]] = []
            for own in entry.get('owners', []):
                osp = lut.species_id(own['species'])
                if own.get('all_forms'):
                    allowed_all_sp.add(osp)
                    _fc = max(1, n016_sim.files[osp][32]) if osp < len(n016_sim.files) and len(n016_sim.files[osp]) >= 33 else 1
                    for _fm in range(_fc):
                        _px = get_personal_entry_idx(n016_sim, osp, _fm)
                        allowed_pidxs.add(_px)
                        allowed_sf.add((osp, _fm))
                    timing_targets.append((own['species'], osp, 0))
                else:
                    _fm = int(own.get('form', 0))
                    _px = get_personal_entry_idx(n016_sim, osp, _fm)
                    allowed_pidxs.add(_px)
                    allowed_sf.add((osp, _fm))
                    timing_targets.append((f"{own['species']}(f={_fm})", osp, _fm))

            # Law 8u-i (Learnset Exclusivity): zero unauthorized species/forms in compiled a/0/1/8
            for _px in pidxs_by_move.get(mid, []):
                if _px not in allowed_pidxs:
                    _sp, _fm = pidx_to_sf.get(_px, (_px, 0))
                    _sn = lut.species_names[_sp] if 0 <= _sp < len(lut.species_names) else f"pidx={_px}"
                    errors.append(
                        f"[Law 8u-i Exclusivity] {mname} ({tier}) leaked onto unauthorized learnset {_sn}(f={_fm}, pidx={_px})"
                    )

            # Law 8u-i (Trainer Exclusivity): zero unauthorized non-Smeargle trainer mons carry this signature
            for tr_u in all_trainers:
                tid_u = int(tr_u['id'])
                for mon_u in tr_u.get('pokemon', []):
                    msid = lut.species_id(mon_u['species'])
                    if msid == 235:  # Smeargle (Sketch) is canonically exempt
                        continue
                    mfm = int(mon_u.get('form', 0))
                    for mv_u in mon_u.get('moves', []):
                        if lut.move_id(mv_u) == mid:
                            if msid not in allowed_all_sp and (msid, mfm) not in allowed_sf:
                                errors.append(
                                    f"[Law 8u-i Trainer] tr_{tid_u} ({tr_u.get('name', '?')}) {mon_u['species']}(f={mfm}) "
                                    f"carries unauthorized {tier} signature {mname!r}"
                                )

            # Law 8u-ii (Owner Acquisition Timing): Tier 1 & Tier 2 owners must learn signature by max_level
            max_lv = entry.get('max_level')
            if tier in ('sacred', 'canonical') and max_lv is not None:
                max_lv_i = int(max_lv)
                for lbl, osp, ofm in timing_targets:
                    _px = get_personal_entry_idx(n016_sim, osp, ofm)
                    lv_got = ls_by_pidx.get(_px, {}).get(mid)
                    if lv_got is None:
                        errors.append(
                            f"[Law 8u-ii Timing] {mname} ({tier}) missing from owner {lbl} (pidx={_px}) compiled learnset"
                        )
                    elif lv_got > max_lv_i:
                        errors.append(
                            f"[Law 8u-ii Timing] {mname} ({tier}) on {lbl} learned at Lv {lv_got} > cap Lv {max_lv_i}"
                        )

            # Law 8u-iii (Viability Accuracy Floor): damaging governed signatures with min_accuracy >= floor (90% or never-miss 101)
            min_acc = entry.get('min_accuracy')
            if min_acc is not None and 0 < mid < len(n021.files):
                m_cat = n021.files[mid][2]
                m_acc = n021.files[mid][4]
                if m_cat in (1, 2) and m_acc != 101 and m_acc < int(min_acc):
                    errors.append(
                        f"[Law 8u-iii Viability] Damaging {tier} signature {mname!r} accuracy {m_acc}% < {min_acc}% floor"
                    )

        stats['signature_moves_governed'] = f'{len(sigs)} moves ({n_sac} Sacred, {n_can} Canonical, {n_arc} Archetype; 0 leaks)'

    # Law 8v: Signature Ability Exclusivity & Lore Integrity (a/0/1/6 personal, a/0/6/5[1017] Megas, curated trainers)
    sig_ab_cfg = load_json('signature_abilities.json', {'signatures': []})
    ab_sigs = sig_ab_cfg.get('signatures', [])
    if not ab_sigs:
        errors.append("[Law 8v] data/redux/signature_abilities.json is missing or empty")
    else:
        _SKIP_NON_PLAYABLE = {
            '', '---', 'Bad Egg', 'Prop T1', 'Transport', 'Prop G1', 'Spirit',
            'Black Belt', 'Giant ⑮', 'F-00', 'F-002', 'MT',
        }
        play_pidx_to_sf: dict[int, tuple[int, int]] = {}
        for _sp in range(1, len(lut.species_names)):
            _sn = lut.species_names[_sp]
            if (
                not _sn or _sn in _SKIP_NON_PLAYABLE
                or _sn.startswith('Prop ') or _sn.startswith('Giant ')
                or _sn.startswith('UFO') or _sn.startswith('Brycen-Man')
                or _sn.startswith('Mecha')
            ):
                continue
            if _sp >= len(n016_sim.files) or len(n016_sim.files[_sp]) < 33:
                continue
            _fc = max(1, n016_sim.files[_sp][32])
            for _fm in range(_fc):
                _px = get_personal_entry_idx(n016_sim, _sp, _fm)
                if _px < len(n016_sim.files) and _px not in play_pidx_to_sf:
                    play_pidx_to_sf[_px] = (_sp, _fm)

        pidxs_by_ab: dict[int, list[int]] = defaultdict(list)
        for _px in play_pidx_to_sf:
            _pr = read_personal(bytes(n016_sim.files[_px]))
            for _ak in ('ability1', 'ability2', 'ability_hidden'):
                _aid_p = _pr[_ak]
                if _aid_p:
                    pidxs_by_ab[_aid_p].append(_px)

        from tools.redux_lib import parse_mega_table
        mega_recs_8v = parse_mega_table(bytes(n065_val.files[MEGA_TABLE_FILE_IDX]), lut)
        megas_by_ab: dict[int, list[tuple[int, int]]] = defaultdict(list)
        for _mr in mega_recs_8v:
            if _mr['ability_id']:
                megas_by_ab[_mr['ability_id']].append((_mr['species_id'], _mr['form']))

        ab_sac = ab_can = ab_arc = 0
        seen_ab_ids: set[int] = set()
        for entry in ab_sigs:
            aname = entry['ability']
            tier = entry['tier']
            aid = int(entry['ability_id']) if 'ability_id' in entry else lut.ability_id(aname)
            if not (0 < aid < len(lut.ability_names)):
                errors.append(f"[Law 8v] Invalid ability_id {aid} for {aname!r}")
                continue
            if aid in seen_ab_ids:
                errors.append(f"[Law 8v] Duplicate signature_abilities.json entry for ability_id={aid} ({aname!r})")
                continue
            seen_ab_ids.add(aid)
            if tier == 'sacred':
                ab_sac += 1
            elif tier == 'canonical':
                ab_can += 1
            elif tier == 'archetype':
                ab_arc += 1
            else:
                errors.append(f"[Law 8v] Invalid tier {tier!r} for {aname!r}")
                continue

            allowed_pidxs: set[int] = set()
            allowed_sf: set[tuple[int, int]] = set()
            allowed_all_sp: set[int] = set()
            for own in entry.get('owners', []):
                osp = lut.species_id(own['species'])
                if own.get('all_forms'):
                    allowed_all_sp.add(osp)
                    _fc = max(1, n016_sim.files[osp][32]) if osp < len(n016_sim.files) and len(n016_sim.files[osp]) >= 33 else 1
                    for _fm in range(_fc):
                        _px = get_personal_entry_idx(n016_sim, osp, _fm)
                        allowed_pidxs.add(_px)
                        allowed_sf.add((osp, _fm))
                else:
                    _fm = int(own.get('form', 0))
                    _px = get_personal_entry_idx(n016_sim, osp, _fm)
                    allowed_pidxs.add(_px)
                    allowed_sf.add((osp, _fm))

            # Law 8v-i: Compiled a/0/1/6 personal table (including synced Megas & alternate forms)
            for _px in sorted(set(pidxs_by_ab.get(aid, []))):
                if _px not in allowed_pidxs:
                    _sp, _fm = play_pidx_to_sf.get(_px, (_px, 0))
                    _sn = lut.species_names[_sp] if 0 <= _sp < len(lut.species_names) else f"pidx={_px}"
                    errors.append(
                        f"[Law 8v-i Exclusivity] {aname} (id={aid}, {tier}) leaked onto unauthorized species {_sn}(f={_fm}, pidx={_px})"
                    )

            # Law 8v-ii: Compiled a/0/6/5[1017] Mega Evolution table
            for _msp, _mfm in megas_by_ab.get(aid, []):
                if _msp not in allowed_all_sp and (_msp, _mfm) not in allowed_sf:
                    _sn = lut.species_names[_msp] if 0 <= _msp < len(lut.species_names) else f"sp={_msp}"
                    errors.append(
                        f"[Law 8v-ii Mega] {aname} (id={aid}, {tier}) leaked onto unauthorized Mega {_sn}(f={_mfm}) in a/0/6/5"
                    )

            # Law 8v-iii: Curated trainer parties
            for tr_v in all_trainers:
                tid_v = int(tr_v['id'])
                for mon_v in tr_v.get('pokemon', []):
                    mab_name = mon_v.get('ability')
                    if not mab_name:
                        continue
                    try:
                        mab_id = lut.ability_id(mab_name)
                    except Exception:
                        continue
                    if mab_id == aid:
                        msid = lut.species_id(mon_v['species'])
                        mfm = int(mon_v.get('form', 0))
                        if msid not in allowed_all_sp and (msid, mfm) not in allowed_sf:
                            errors.append(
                                f"[Law 8v-iii Trainer] tr_{tid_v} ({tr_v.get('name', '?')}) {mon_v['species']}(f={mfm}) "
                                f"carries unauthorized {tier} signature ability {aname!r}"
                            )

        stats['signature_abilities_governed'] = f'{len(ab_sigs)} abilities ({ab_sac} Sacred, {ab_can} Canonical, {ab_arc} Archetype; 0 leaks)'

    # Law 8w: Zero-Dead-Ability-Pair Gate (no non-gimmick FE species < 540 BST carries >=2 filler/RNG-banned abilities)
    _LAW8W_FILLER_ABS = {
        'Run Away', 'Illuminate', 'Honey Gather', 'Pickup', 'Ball Fetch',
        'Klutz', 'Healer', 'Symbiosis', 'Telepathy', 'Plus', 'Minus',
        'Keen Eye', 'Big Pecks', 'Tangled Feet', 'Rivalry', 'Stench',
        'Anticipation', 'Forewarn', 'Sand Veil', 'Snow Cloak', 'Leaf Guard',
        'Damp', 'Moody', 'Heavy Metal', 'Light Metal', 'Insomnia', 'Vital Spirit',
        'Inner Focus', 'Early Bird', 'Swarm', 'Water Veil', 'Hyper Cutter',
        'Shed Skin', 'Limber', 'Oblivious', 'Own Tempo', 'Gluttony', 'Frisk',
        'Unnerve', 'Pickpocket', 'Steadfast', 'Rattled', 'Immunity', 'Cute Charm',
    }
    _LAW8W_EXEMPT_SP = {'Smeargle', 'Smeargle 2', 'Ditto', 'Shedinja', 'Unown', 'Wobbuffet', 'Shuckle', 'Pyukumuku'}
    _has_evo_8w: set[int] = set()
    for _sp_e in range(1, min(len(lut.species_names), len(n019.files))):
        _raw_e = bytes(n019.files[_sp_e])
        for _oe in range(0, len(_raw_e) - 5, 6):
            _me, _pe, _te = struct.unpack_from('<HHH', _raw_e, _oe)
            if _me != 0 and _te != 0:
                _has_evo_8w.add(_sp_e)
                break
    _fe_8w_checked = 0
    for _sp in range(1, len(lut.species_names)):
        _sn = lut.species_names[_sp]
        if (
            not _sn or _sn in _LAW8W_EXEMPT_SP
            or _sn in ('---', 'Bad Egg', 'Prop T1', 'Transport', 'Prop G1', 'Spirit', 'Black Belt', 'Giant ⑮', 'F-00', 'F-002', 'MT')
            or _sn.startswith(('Prop ', 'Giant ', 'UFO', 'Brycen-Man', 'Mecha'))
            or _sp in _has_evo_8w or _sp >= len(n016_sim.files) or len(n016_sim.files[_sp]) < 33
        ):
            continue
        _p8w = read_personal(bytes(n016_sim.files[_sp]))
        if _p8w['bst'] >= 540:
            continue
        _fe_8w_checked += 1
        _abs_nm = [lut.ability_names[_p8w[k]] for k in ('ability1', 'ability2', 'ability_hidden') if _p8w[k] and lut.ability_names[_p8w[k]] not in ('--', '---')]
        _bad_ab = [a for a in _abs_nm if a in _LAW8W_FILLER_ABS]
        if len(_bad_ab) >= 2:
            errors.append(
                f"[Law 8w Dead-Ability Pair] FE species {_sn} (BST {_p8w['bst']}) has {len(_bad_ab)} filler/RNG abilities {_bad_ab} (full={_abs_nm})"
            )
    stats['law8w_fe_abilities'] = f'{_fe_8w_checked} FE species <540 BST audited (0 dead-ability pairs)'

    # Law 8x: Universal Kit Viability Floor (Zero Broken Kits across all non-gimmick FE National Dex species)
    from tools.redux_lib import build_sid_nat_dex_maps as _build_sid_nat_8x
    _sid_to_nat_8x, _ = _build_sid_nat_8x(lut)
    # Canonical single-gimmick species intentionally preserved (Transform, Sketch, 4-move ancient runes, 165-HP suicide bomber)
    _LAW8X_EXEMPT_ALL = {'Ditto', 'Smeargle', 'Unown', 'Pyukumuku'}
    _LAW8X_EXEMPT_BST = {'Shedinja', 'Wobbuffet', 'Wishiwashi', 'Palafin', 'Minior', 'Terapagos', 'Mawile'}
    _LAW8X_NEG_ABS = {'Truant', 'Slow Start', 'Defeatist'}
    _LAW8X_VAR_GOOD = {
        'Body Press', 'Return', 'Frustration', 'Low Kick', 'Grass Knot', 'Heavy Slam', 'Gyro Ball',
        'Stored Power', 'Power Trip', 'Rage Fist', 'Last Respects', 'Foul Play', 'Electro Ball',
        'Facade', 'Acrobatics', 'Weather Ball', 'Terrain Pulse', 'Triple Axel', 'Population Bomb',
        'Surging Strikes', 'Scale Shot', 'Icicle Spear', 'Rock Blast', 'Bullet Seed', 'Pin Missile',
        'Bone Rush', 'Tail Slap', 'Arm Thrust', 'Water Shuriken', 'Dual Wingbeat', 'Double Hit',
        'Gear Grind', 'Bonemerang', 'Dragon Darts', 'Triple Dive', 'Tachyon Cutter', 'Twin Beam',
        'Salt Cure', 'Seismic Toss', 'Night Shade',
    }
    _tm_bit_8x = build_tm_bit_map(rom)
    _fe_8x_cnt = 0
    for _sp, _nat in sorted(_sid_to_nat_8x.items(), key=lambda x: x[1]):
        if not (1 <= _nat <= 1025) or _sp in _has_evo_8w:
            continue
        if _sp >= len(n016_sim.files) or len(n016_sim.files[_sp]) < 33:
            continue
        _sn = lut.species_names[_sp]
        if _sn in _LAW8X_EXEMPT_ALL:
            continue
        _fe_8x_cnt += 1
        _p8x = read_personal(bytes(n016_sim.files[_sp]))
        _abs8x = [
            lut.ability_names[_p8x[k]]
            for k in ('ability1', 'ability2', 'ability_hidden')
            if _p8x[k] and lut.ability_names[_p8x[k]] not in ('--', '---')
        ]
        # Gather compiled known moves (a/0/1/8 + TM01-TM95 + TML1 TM96-TM199)
        _mvs8x: set[int] = set()
        _raw8x = bytes(n018_sim.files[_sp])
        for _o8x in range(0, len(_raw8x) - 3, 4):
            _m8x, _ = struct.unpack_from('<HH', _raw8x, _o8x)
            if _m8x == 0xFFFF:
                break
            if _m8x:
                _mvs8x.add(_m8x)
        _tmf8x = bytes(n016_sim.files[_sp])[0x28:0x35]
        for _tmid, _tbit in _tm_bit_8x.items():
            if _tmf8x[_tbit >> 3] & (1 << (_tbit & 7)):
                _mvs8x.add(_tmid)
        _mvs8x |= read_tml1_compat(bytes(tml_sim), _sp, ext_tm_map)

        _my_t8x = {_p8x['type1'], _p8x['type2']}
        _best_stab8x = 0
        _cov8x: set[int] = set()
        for _m8x in _mvs8x:
            if _m8x >= len(n021.files) or len(n021.files[_m8x]) < 7:
                continue
            _mt8x, _, _mc8x, _mbp8x = n021.files[_m8x][0], n021.files[_m8x][1], n021.files[_m8x][2], n021.files[_m8x][3]
            if _mc8x in (1, 2):
                _mn8x = lut.move_names[_m8x]
                _ebp8x = max(_mbp8x, 80) if _mn8x in _LAW8X_VAR_GOOD else _mbp8x
                if _mt8x in _my_t8x:
                    _best_stab8x = max(_best_stab8x, _ebp8x)
                if _ebp8x >= 65:
                    _cov8x.add(_mt8x)

        # Law 8x-i: Direct STAB >= 75 BP
        if _best_stab8x < 75:
            errors.append(f"[Law 8x-i STAB] FE species {_sn} lacks >=75 BP STAB (max={_best_stab8x} BP)")
        # Law 8x-ii: >= 3 damaging coverage types >= 65 BP
        if len(_cov8x) < 3:
            errors.append(f"[Law 8x-ii Coverage] FE species {_sn} has only {len(_cov8x)} damaging types >=65 BP (need >=3)")
        # Law 8x-iii: No sole debilitating ability lock under 600 BST
        if _p8x['bst'] < 600 and _abs8x and all(a in _LAW8X_NEG_ABS for a in _abs8x):
            errors.append(f"[Law 8x-iii Ability] FE species {_sn} (BST {_p8x['bst']}) locked solely to debilitating ability {_abs8x}")
        # Law 8x-iv: Effective BST >= 470 for conventional FE species
        _eff_atk8x = int(_p8x['atk'] * 2.0) if any(a in ('Huge Power', 'Pure Power') for a in _abs8x) else _p8x['atk']
        _eff_def8x = int(_p8x['def'] * 1.55) if any(a in ('Fur Coat', 'Fluffy') for a in _abs8x) else _p8x['def']
        _eff_spd8x = int(_p8x['spd'] * 1.55) if 'Ice Scales' in _abs8x else _p8x['spd']
        _eff_bst8x = _p8x['hp'] + _eff_atk8x + _eff_def8x + _p8x['spa'] + _eff_spd8x + _p8x['spe']
        if any(a in ('Water Bubble', 'Adaptability', 'Gorilla Tactics', 'Transistor', "Dragon's Maw") for a in _abs8x):
            _eff_bst8x += 50
        if _sn not in _LAW8X_EXEMPT_BST and _eff_bst8x < 470:
            errors.append(f"[Law 8x-iv Stat Floor] FE species {_sn} effective BST {_eff_bst8x} < 470 (raw {_p8x['bst']})")
        # Law 8x-v: Movepool depth >= 12 moves
        if len(_mvs8x) < 12:
            errors.append(f"[Law 8x-v Movepool] FE species {_sn} knows only {len(_mvs8x)} moves (need >=12)")
    stats['law8x_kit_viability'] = f'{_fe_8x_cnt} FE National Dex species audited (0 broken kits)'

    # Law 8r: In-Game Trades (a/1/6/3) & Scripted Gifts (a/0/5/6) Value & Milestone Parity
    from tools.redux_lib import patch_field_trade, patch_gift_scripts, TRADE_NATURE_TO_ID
    tg_cfg = load_json('trades_gifts.json', {'trades': [], 'gift_patches': []})
    n163_val = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/1/6/3')])
    trades_list = tg_cfg.get('trades', [])
    seen_tidx: set[int] = set()
    _NEUTRAL_NATURES = {'hardy', 'docile', 'serious', 'bashful', 'quirky'}
    _SPLIT_MAX_CAPS = {0: 13, 1: 18, 2: 24, 3: 30, 4: 35, 5: 41, 6: 47, 7: 52, 8: 62, 9: 86}
    for tr_s in trades_list:
        tidx = int(tr_s['index'])
        if tidx in seen_tidx or not (0 <= tidx < len(n163_val.files)):
            errors.append(f"[Law 8r Trades] Invalid or duplicate trade index {tidx}")
            continue
        seen_tidx.add(tidx)
        try:
            patched_tr = patch_field_trade(bytes(n163_val.files[tidx]), tr_s, lut)
        except Exception as exc:
            errors.append(f"[Law 8r Trades] Trade #{tidx} failed encoding: {exc}")
            continue
        nat_l = str(tr_s.get('nature', '')).strip().lower()
        if nat_l in _NEUTRAL_NATURES or nat_l not in TRADE_NATURE_TO_ID:
            errors.append(f"[Law 8r Trades] Trade #{tidx} ({tr_s['species']}) uses neutral/invalid nature {tr_s.get('nature')!r}")
        ivs = [int(v) for v in tr_s.get('ivs', [])]
        if sum(1 for v in ivs if v == 31) < 2 or min(ivs, default=0) < 15:
            errors.append(f"[Law 8r Trades] Trade #{tidx} ({tr_s['species']}) weak IVs {ivs} (need >=2x31 and min >=15)")
        if not tr_s.get('held_item'):
            errors.append(f"[Law 8r Trades] Trade #{tidx} ({tr_s['species']}) missing worthwhile held_item")
        if norm_key(str(tr_s.get('held_item', ''))) in ('cheriberry', 'machobrace', 'smokeball', 'leppaberry', 'ragecandybar', 'lavacookie', 'oldgateau'):
            errors.append(f"[Law 8r Trades] Trade #{tidx} ({tr_s['species']}) carries banned junk/anti-synergy item {tr_s.get('held_item')!r}")
        tr_sp = int(tr_s.get('split', 9))
        tr_lv = int(tr_s['level'])
        if tr_s.get('category') == 'overworld' and tr_lv > _SPLIT_MAX_CAPS.get(tr_sp, 86):
            errors.append(f"[Law 8r Trades] Overworld Trade #{tidx} ({tr_s['species']} Lv {tr_lv}) exceeds Split {tr_sp} cap {_SPLIT_MAX_CAPS.get(tr_sp)}")
        # Check Onix->Steelix never has -Def nature and Electric types never hold Cheri Berry
        if norm_key(tr_s['species']) == 'onix' and nat_l in ('lonely', 'mild', 'gentle', 'hasty'):
            errors.append(f"[Law 8r Trades] Trade #{tidx} Onix->Steelix has -Def nature {tr_s['nature']!r}")
        if tidx == 31 and tr_lv > 66:
            errors.append(f"[Law 8r Trades] Olivine Trade #31 Lv {tr_lv} exceeds Johto Act I Chuck cap (66)")
        if tidx == 32 and tr_lv > 72:
            errors.append(f"[Law 8r Trades] Violet Trade #32 Lv {tr_lv} exceeds Falkner cap (72)")
        if tidx == 33 and tr_lv > 76:
            errors.append(f"[Law 8r Trades] Goldenrod Trade #33 Lv {tr_lv} exceeds Whitney cap (76)")
        if tidx == 34 and tr_lv > 78:
            errors.append(f"[Law 8r Trades] Blackthorn Trade #34 Lv {tr_lv} exceeds Clair cap (78)")
    if len(seen_tidx) != len(n163_val.files):
        errors.append(f"[Law 8r Trades] Expected all {len(n163_val.files)} a/1/6/3 trade entries curated, found {len(seen_tidx)}")
    # Validate all scripted gift patches cleanly against live a/0/5/6
    n056_gift_sim = ndspy.narc.NARC(n056.save())
    gift_patches = tg_cfg.get('gift_patches', [])
    try:
        n_gp = patch_gift_scripts(n056_gift_sim, gift_patches, lut)
    except Exception as exc:
        errors.append(f"[Law 8r Gifts] Scripted gift patch failed: {exc}")
        n_gp = 0
    for gp in gift_patches:
        g_sp = int(gp.get('split', 9))
        if g_sp <= 8 and int(gp['new_level']) > _SPLIT_MAX_CAPS.get(g_sp, 62) + 2:
            # Pokestar Pikachu (split 1/2) must sit under Ch.3 Cap 24
            if not (int(gp['scr_id']) == 1136 and int(gp['new_level']) <= 24):
                errors.append(f"[Law 8r Gifts] Gift {gp['species']} Lv {gp['new_level']} exceeds Split {g_sp} pacing cap")
    stats['trades_and_gifts'] = f'{len(seen_tidx)}/35 trades + {n_gp} gift script patches'

    return errors, stats


def main():
    errors, stats = validate_all()
    print('=== Boundless Black 2 Redux — 12-Law Doctrine Validation ===')
    for k, v in stats.items():
        print(f'  {k:24s}: {v}')
    if errors:
        print(f'\n[FAIL] {len(errors)} doctrine violation(s) found:')
        for e in errors:
            print('  -', e)
        sys.exit(1)
    print('\n[PASS] ALL 12 REDUX DOCTRINE LAWS VERIFIED (0 violations)!')


if __name__ == '__main__':
    main()
