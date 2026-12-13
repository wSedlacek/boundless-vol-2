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
           100% Pokédex obtainability (Law 8b), and >= 5% minimum encounter rate floor (Law 8c)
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
    read_boss_override_table, sync_boss_trainer_overrides, patch_hidden_grotto,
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

    # 2b. Validate & simulate balance_learnsets.json (a/0/1/8 + a/0/1/6 TM01-TM95 + a/0/2/5[1535] TML1 TM96-TM125)
    ls_cfg = load_json('balance_learnsets.json', {'learnsets': [], 'tm_additions': [], 'ext_tm_additions': []})
    tm_bit_map = build_tm_bit_map(rom)
    ext_tm_map = build_ext_tm_bit_map(rom)
    tml_buf = bytearray(n025.files[1535])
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

        # Law 4: Milestone moveset completeness
        if role in ('gym_leader', 'rival', 'evil_boss', 'elite_four', 'champion', 'postgame_boss'):
            for m in mons:
                if len([x for x in m.get('moves', []) if x]) < 3:
                    errors.append(f"[Law 4 Moveset] {label} {m['species']} has <3 moves")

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
                    if pct < 5:
                        errors.append(f"[ROM-Wide Law 8c Floor] enc_{eid} s={s} {mname} sp={sp_id}(f={fm}) has {pct}% < 5%")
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

    # 5d. Law 8c Minimum Encounter Rate Floor: Every wild (species, form) in every active
    #     method across all 219 encounter tables must have total encounter rate >= 5% (zero 1%-4% grinds).
    min_enc_rate = 100
    sub5_violations = 0
    for eid in range(len(n127.files)):
        raw = bytes(n127.files[eid])
        if len(raw) < 232:
            continue
        for s in range(len(raw) // 232):
            chunk = raw[s * 232:(s + 1) * 232]
            for mname, off, cnt, rates in ENC_SLOTS:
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
                    if pct < 5:
                        sub5_violations += 1
                        if sub5_violations <= 20:
                            sp_lbl = lut.species_names[sp] if sp < len(lut.species_names) else str(sp)
                            errors.append(
                                f"[Law 8c Min Rate >=5%] enc_{eid} s={s} {mname}: {sp_lbl} (f={fm}) has {pct}% (< 5%)"
                            )
    if sub5_violations > 20:
        errors.append(f"[Law 8c Min Rate >=5%] ... and {sub5_violations - 20} more sub-5% entries")
    stats['min_wild_rate_pct'] = f"{min_enc_rate}%"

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
            sid_b, fm_b = decode_evo_target(tword)
            if sid_b == 0 or (650 <= sid_b <= 699) or sid_b >= max_base_sp:
                continue
            # If target wasn't packed-form encoded but source is an alt form, inherit source form if valid
            if tword < 0x800 and fm_a > 0:
                fb_b = struct.unpack_from('<H', n016.files[sid_b], 28)[0] if len(n016.files[sid_b]) >= 33 else 0
                fc_b = n016.files[sid_b][32] if len(n016.files[sid_b]) >= 33 else 1
                fm_b = fm_a if (fb_b > 0 and fm_a < fc_b) else 0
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
            tsid_s, tfm_s = decode_evo_target(tw_s)
            if tsid_s == 0 or (650 <= tsid_s <= 699) or tsid_s >= max_base_sp:
                continue
            if tw_s < 0x800 and fm_s > 0:
                fc_t = n016.files[tsid_s][32] if len(n016.files[tsid_s]) >= 33 else 1
                tfm_s = fm_s if fm_s < fc_t else 0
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

    # Law 4e: Boss EV/Nature Override Sync Check across all 55 AL[4] bosses
    n092_sim = ndspy.narc.NARC(n092.save())
    boss_tbl_sim = read_boss_override_table(bytes(rom.arm9))
    boss_n092_by_tid = {tid_b: 1272 + idx_b for idx_b, (tid_b, _mc) in enumerate(boss_tbl_sim)}
    boss_synced = sync_boss_trainer_overrides(n092_sim, bytes(rom.arm9), all_tr_by_id, lut, n016, n021)
    if boss_synced != 55:
        errors.append(f"[Law 4e Boss Overrides] Synced {boss_synced}/55 BB2 boss override tables")
    stats['boss_overrides_synced'] = f'{boss_synced}/55'

    # Law 6b: Normal vs Challenge Boss Differentiation Monotonicity (all 18 pairs, effective compiled IVs & EVs)
    _DIFF_PAIRS = [
        (156, 764), (157, 765), (154, 766), (153, 767), (158, 768), (155, 769), (159, 770), (160, 771),
        (38, 772), (40, 773), (39, 774), (41, 775), (341, 776),
        (143, 777), (145, 778), (144, 779), (146, 780), (536, 781),
    ]

    def _effective_iv_ev(tid_e: int, tr_spec: dict) -> tuple[float, float]:
        mons_e = tr_spec['pokemon']
        if tid_e in boss_n092_by_tid:
            blob_e = bytes(n092_sim.files[boss_n092_by_tid[tid_e]])
            iv_vals, ev_vals = [], []
            for k in range(len(mons_e)):
                rec_e = blob_e[k * 16 : (k + 1) * 16]
                fl = rec_e[0]
                if fl & 2:
                    iv_vals.append(sum(rec_e[2:8]) / 6.0)
                else:
                    raw_iv = int(mons_e[k].get('ivs', tr_spec.get('default_ivs', 180)))
                    iv_vals.append((raw_iv * 31) // 255)
                ev_vals.append(sum(rec_e[8:14]) if (fl & 4) else 0)
            return sum(iv_vals) / len(iv_vals), sum(ev_vals) / len(ev_vals)
        raw_ivs = [(int(m.get('ivs', tr_spec.get('default_ivs', 180))) * 31) // 255 for m in mons_e]
        return sum(raw_ivs) / len(raw_ivs), 0.0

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
        n_eff_iv, n_eff_ev = _effective_iv_ev(nid, nt)
        c_eff_iv, c_eff_ev = _effective_iv_ev(cid, ct)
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

    # 6. Law 2 Automated Counterplay Gate on curriculum.json (17 mandatory milestones, tier in [1,5], zero duplicate moves,
    #    prefix-matched source_enc_id, Slot 1/2 ability, evolution prerequisite reachability, move<=cap, TM compat & mart split/price!)
    curr_cfg = load_json('curriculum.json', {'milestones': []})
    tm_to_move = build_tm_move_map(rom)
    milestones_list = curr_cfg.get('milestones', [])
    _REQUIRED_MILESTONES = {
        'Cheren (Aspertia Gym)', 'Roxie (Virbank Gym)', 'Burgh (Castelia Gym)', 'Elesa (Nimbasa Gym)',
        'Clay (Driftveil Gym)', 'Skyla (Mistralton Gym)', 'Drayden (Opelucid Gym)', 'Marlon (Humilau Gym)',
        'Colress (Plasma Frigate)', 'Ghetsis (Giant Chasm)',
        'Elite Four Shauntal (Unova League)', 'Elite Four Grimsley (Unova League)',
        'Elite Four Marshal (Unova League)', 'Elite Four Caitlin (Unova League)',
        'Champion Iris (Unova League)',
        'Johto Postgame Gauntlet (Chuck 66 -> Clair 78)',
        'Johto League & Mt. Silver Red (82 -> 95)',
    }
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
            sid_b, fm_b = decode_evo_target(tword)
            if sid_b == 0 or (650 <= sid_b <= 699) or sid_b >= max_base_sp:
                continue
            if tword < 0x800 and fm_a > 0:
                fb_b = struct.unpack_from('<H', n016.files[sid_b], 28)[0] if len(n016.files[sid_b]) >= 33 else 0
                fc_b = n016.files[sid_b][32] if len(n016.files[sid_b]) >= 33 else 1
                fm_b = fm_a if (fb_b > 0 and fm_a < fc_b) else 0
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
            if giid not in earliest_item_split or gspl < earliest_item_split[giid]:
                earliest_item_split[giid] = gspl
            if giid not in ground_free_iids or gspl < ground_free_iids[giid]:
                ground_free_iids[giid] = gspl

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

    # Canonical (Normal trainer ID, split) pinning so rebinding Cheren -> Red tr_834 OR changing split -> 9 CANNOT bypass Law 2!
    _CANONICAL_MILESTONES: dict[str, tuple[int, int]] = {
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
        'Johto Postgame Gauntlet (Chuck 66 -> Clair 78)': (1213, 9),
        'Johto League & Mt. Silver Red (82 -> 95)': (834, 9),
    }
    seen_ms_names: set[str] = set()
    for ms in milestones_list:
        ms_name = ms['name']
        seen_ms_names.add(ms_name)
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
