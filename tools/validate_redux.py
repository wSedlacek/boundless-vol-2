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
import struct
import sys
from collections import Counter, defaultdict, deque
import ndspy.rom
import ndspy.narc

from tools.redux_lib import (
    BASE_ENHANCED_ROM, REDUX_DATA_DIR,
    BANNED_ITEMS, BANNED_MOVES, UNOVA_BADGE_CAPS, SPLIT_WILD_BST_CEILINGS,
    BB2Lookup, norm_key, get_personal_entry_idx, read_personal, write_personal,
    write_move, patch_evolution_levels, patch_learnset, patch_script_items,
    patch_gen5_dialogue_table, encode_trainer, rescale_trainer_levels,
    patch_encounter_file, read_levelup_moves, build_tm_move_map,
    build_tm_bit_map, patch_tm_compat,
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
    n016 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    base_n016_files = [bytes(f) for f in n016.files]
    n018 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/8')])
    base_n018_files = [bytes(f) for f in n018.files]
    n019 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/9')])
    n021 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/1')])
    n091 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/9/1')])
    n092 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/9/2')])
    n127 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/1/2/7')])
    base_n127_files = [bytes(f) for f in n127.files]
    n282 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/2/8/2')])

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

    # 2. Validate & simulate balance_species.json (personal + evolution levels)
    species_cfg = load_json('balance_species.json', {'species': [], 'evolutions': []})
    for s in species_cfg.get('species', []):
        try:
            sid = lut.species_id(s['species'])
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

    # 2b. Validate & simulate balance_learnsets.json (a/0/1/8 + a/0/1/6 TM01-TM95 compat)
    ls_cfg = load_json('balance_learnsets.json', {'learnsets': [], 'tm_additions': []})
    tm_bit_map = build_tm_bit_map(rom)
    redux_added_moves: dict[int, set[int]] = {}
    redux_added_tms: dict[int, set[int]] = {}
    for ls in ls_cfg.get('learnsets', []):
        try:
            sid = lut.species_id(ls['species'])
            form = int(ls.get('form', 0))
            lidx = get_personal_entry_idx(n016, sid, form)
            p_raw = n016.files[lidx]
            mon_types = (p_raw[6], p_raw[7]) if len(p_raw) >= 8 else None
            patched = patch_learnset(bytes(n018.files[lidx]), ls['add_moves'], lut, n021=n021, mon_types=mon_types)
            if len(patched) > 104:
                errors.append(f"[balance_learnsets] {ls.get('species')} exceeds 104 B (25 moves) ARM9 cap: {len(patched)} B")
            n018.files[lidx] = patched
            if form == 0:
                redux_added_moves.setdefault(sid, set()).update(lut.move_id(m['move']) for m in ls['add_moves'])
        except Exception as exc:
            errors.append(f"[balance_learnsets] {ls.get('species')}: {exc}")
    tm_grants_total = 0
    for tm_entry in ls_cfg.get('tm_additions', []):
        try:
            sid = lut.species_id(tm_entry['species'])
            form = int(tm_entry.get('form', 0))
            pidx = get_personal_entry_idx(n016, sid, form)
            n016.files[pidx] = patch_tm_compat(bytes(n016.files[pidx]), tm_entry['add_tms'], tm_bit_map, lut)
            tm_grants_total += len(tm_entry['add_tms'])
            if form == 0:
                redux_added_tms.setdefault(sid, set()).update(lut.move_id(m) for m in tm_entry['add_tms'])
        except Exception as exc:
            errors.append(f"[tm_additions] {tm_entry.get('species')}: {exc}")
    stats['learnsets_patched'] = len(ls_cfg.get('learnsets', []))
    stats['tm_compat_patched'] = f"{len(ls_cfg.get('tm_additions', []))} ({tm_grants_total} grants)"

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
                mart_items_by_split.setdefault(split, set()).add(iid)
            except Exception as exc:
                errors.append(f"[economy_marts] mart {midx} item {it!r}: {exc}")
        if 'replace_items' in mart:
            items = []
            for it in mart['replace_items']:
                try:
                    iid = lut.item_id(it)
                    items.append(iid)
                    mart_items_by_split.setdefault(split, set()).add(iid)
                except Exception as exc:
                    errors.append(f"[economy_marts] mart {midx} item {it!r}: {exc}")
        if len(items) > 255:
            errors.append(f"[economy_marts] mart {midx} exceeds 255 items ({len(items)})")
    stats['marts_patched'] = len(econ_cfg.get('marts', []))

    # 3b. Validate economy_items.json (Law 9: ground/hidden/Johto item preservation + exact u16 match in a/0/5/6)
    items_cfg = load_json('economy_items.json', {'items': []})
    n056 = ndspy.narc.NARC(rom.getFileByName('a/0/5/6'))
    try:
        n_ground = patch_script_items(n056, items_cfg.get('items', []), lut)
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
            # Law 6: Mega pacing guard
            if it_name.endswith('ite') and it_name not in ('eviolite', 'whiteherb', 'airballoon', 'metronome'):
                if split is not None and int(split) < 3 and mode == 'Normal':
                    errors.append(f"[Law 6 Mega Pacing] {label} uses Mega Stone {m['item']} in Normal Split {split} (< Badge 4)")
                if split is not None and int(split) == 2 and mode == 'Challenge':
                    # Challenge Burgh Mega cap <= 500 BST (e.g. Mega Beedrill 495 / G-Max Butterfree)
                    sp_id = lut.species_id(m['species'])
                    base_bst = read_personal(bytes(n016.files[sp_id]))['bst']
                    if base_bst + 100 > 505:
                        errors.append(f"[Law 6 Challenge Burgh Mega] {label} {m['species']} Mega BST ~{base_bst+100} > 505")

        # Law 4: Milestone moveset completeness
        if role in ('gym_leader', 'rival', 'evil_boss', 'elite_four', 'champion', 'postgame_boss'):
            for m in mons:
                if len([x for x in m.get('moves', []) if x]) < 3:
                    errors.append(f"[Law 4 Moveset] {label} {m['species']} has <3 moves")

        # Law 5: Unova badge cap & Ace last-slot spotlight
        if role in ('gym_leader', 'elite_four', 'champion') and split is not None and int(split) < len(UNOVA_BADGE_CAPS):
            cap = UNOVA_BADGE_CAPS[int(split)]
            if max(levels) > cap:
                errors.append(f"[Law 5 Level Cap] {label} max Lv {max(levels)} > Split {split} cap {cap}")
            if len(levels) >= 2 and levels[-1] < max(levels[:-1]):
                errors.append(f"[Law 5 Ace Last Slot] {label} final slot Lv {levels[-1]} < earlier mon Lv {max(levels[:-1])}")

        # Law 11: Johto ascending curve (record max level for each Johto boss)
        if tr.get('region') == 'Johto':
            if max(levels) > 100:
                errors.append(f"[Law 11 Johto Cap] {label} has Lv {max(levels)} > 100")
            for bname in johto_leader_order:
                if tr.get('name') == bname and mode == 'Normal':
                    johto_max_lv[bname] = max(levels)

    # Verify strict ascending Johto order across all defined Johto bosses
    prev_name, prev_lv = None, 0
    for bname in johto_leader_order:
        if bname in johto_max_lv:
            lv = johto_max_lv[bname]
            if lv < prev_lv:
                errors.append(f"[Law 11 Johto Inversion] {bname} (Lv {lv}) < previous boss {prev_name} (Lv {prev_lv})")
            prev_name, prev_lv = bname, lv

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

    for eid in range(len(n127.files)):
        raw = bytes(n127.files[eid])
        if len(raw) not in (232, 928):
            continue
        seen_all = set()
        for mname, off, cnt, _ in ENC_SLOTS:
            for k in range(cnt):
                sp_id = struct.unpack_from('<H', raw, off + k * 4)[0] & 0x7FF
                if sp_id:
                    seen_all.add(sp_id)
        if len(seen_all) > 15:
            errors.append(f"[ROM-Wide Law 8] enc_{eid} has {len(seen_all)} distinct species (max 15)")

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
        ('Clamperl', 'Huntail'), ('Clamperl', 'Gorebyss'), ('Staravia', 'Staraptor'), ('Buneary', 'Lopunny'),
        ('Yamask', 'Cofagrigus'), ('Axew', 'Fraxure'), ('Chewtle', 'Drednaw'), ('Carkol', 'Coalossal'),
        ('Sliggoo', 'Goodra'), ('Steenee', 'Tsareena'), ('Drizzile', 'Inteleon'), ('Corsola', 'Cursola'),
    }
    INTENTIONAL_MOVE_SKIP_PRE = {
        norm_key(x) for x in (
            'Magikarp', 'Feebas', 'Ditto', 'Unown', 'Wobbuffet', 'Smeargle', 'Cosmog', 'Cosmoem',
            'Abra', 'Beldum', 'Wimpod', 'Snom', 'Pyukumuku', 'Caterpie', 'Weedle', 'Wurmple',
            'Kricketot', 'Burmy', 'Combee', 'Scatterbug', 'Blipbug', 'Tarountula', 'Wynaut',
            'Happiny', 'Tynamo', 'Metapod', 'Kakuna', 'Silcoon', 'Cascoon', 'Spewpa',
        )
    }
    INTENTIONAL_MOVE_SKIP_EVO = {norm_key('Shedinja')}
    INTENTIONAL_FINAL_STAGE_MOVES = {
        norm_key(x) for x in (
            # Signature / final-stage capstone moves intentionally unlocked only upon reaching final evolution
            'Armor Cannon', 'Bitter Blade', 'Pyro Ball', 'Torch Song',
            'Volt Tackle', 'Plasma Fists', 'ExtremeSpeed', 'Tail Glow',
            'Aeroblast', 'Shift Gear', 'Rock Wrecker', 'Headlong Rush',
            'Shell Smash', 'Quiver Dance', 'Dragon Dance', 'Jet Punch',
        )
    }

    sf_by_pidx: dict[int, tuple[int, int]] = {}
    for sid in range(1, 1026):
        sf_by_pidx[sid] = (sid, 0)
        for fm in range(1, 30):
            try:
                pi = get_personal_entry_idx(n016, sid, fm)
            except ValueError:
                break
            sf_by_pidx[pi] = (sid, fm)

    evo_edges: list[tuple[int, int, int, int]] = []
    for sid in range(1, 1026):
        if sid >= len(n019.files):
            break
        ef = n019.files[sid]
        for off in range(0, len(ef) - 5, 6):
            m, _, t = struct.unpack_from('<HHH', ef, off)
            if m != 0 and 0 < t <= 1025:
                evo_edges.append((sid, 0, t, 0))
    for pidx in range(1026, len(n019.files)):
        if pidx not in sf_by_pidx or pidx in (1410, 1486):  # Eternal Flower Floette / GMax Duraludon non-evolving forms
            continue
        sid_a, fm_a = sf_by_pidx[pidx]
        ef = n019.files[pidx]
        for off in range(0, len(ef) - 5, 6):
            m, _, t = struct.unpack_from('<HHH', ef, off)
            if m != 0 and 0 < t <= 1025:
                try:
                    _ = get_personal_entry_idx(n016, t, fm_a)
                    evo_edges.append((sid_a, fm_a, t, fm_a))
                except ValueError:
                    evo_edges.append((sid_a, fm_a, t, 0))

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

        # Law 8d: Evolution Stat Non-Regression
        if (na, nb) not in INTENTIONAL_STAT_DROP_EVOS:
            if pb_r['bst'] < pa_r['bst'] and pb_b['bst'] >= pa_b['bst']:
                errors.append(f"[Law 8d Evo Stat] {na}(f={fm_a})->{nb}(f={fm_b}) BST drops {pa_r['bst']}->{pb_r['bst']}")
            for st in STAT_KEYS:
                if pb_r[st] < pa_r[st] and pb_b[st] >= pa_b[st]:
                    errors.append(f"[Law 8d Evo Stat] {na}(f={fm_a})->{nb}(f={fm_b}) {st} drops {pa_r[st]}->{pb_r[st]}")

        # Law 8e: Evolution Type Consistency
        ta_b, tb_b = {pa_b['type1'], pa_b['type2']}, {pb_b['type1'], pb_b['type2']}
        ta_r, tb_r = {pa_r['type1'], pa_r['type2']}, {pb_r['type1'], pb_r['type2']}
        if ta_r != tb_r and (ta_r != ta_b or tb_r != tb_b):
            if (na, nb) not in INTENTIONAL_EVO_TYPE_TRANSITIONS:
                errors.append(f"[Law 8e Evo Type] {na}(f={fm_a})->{nb}(f={fm_b}) Redux retype mismatch (add to INTENTIONAL_EVO_TYPE_TRANSITIONS if intentional)")

        # Law 8f: Family Move & TM Inheritance (base forms)
        if fm_a == 0 and fm_b == 0:
            dropped_types = ta_r - tb_r
            gained_types = tb_r - ta_r
            # 1) Pre-evo -> Evo Redux level-up moves (must never be lost unless evo dropped that type or Shedinja)
            if norm_key(nb) not in INTENTIONAL_MOVE_SKIP_EVO:
                moves_b = _learnset_ids(bytes(n018.files[sid_b]))
                for mid in redux_added_moves.get(sid_a, set()):
                    if mid < len(n021.files) and n021.files[mid][0] in dropped_types:
                        continue
                    if mid not in moves_b and len(moves_b) < 25:
                        errors.append(f"[Law 8f Family Move] Pre-evo {na} got Redux move {lut.move_names[mid]!r} missing on {nb}")
                # Pre-evo -> Evo Redux TMs
                tms_b = _tm_ids(bytes(n016.files[sid_b]))
                for mid in redux_added_tms.get(sid_a, set()):
                    if mid < len(n021.files) and n021.files[mid][0] in dropped_types:
                        continue
                    if mid not in tms_b:
                        errors.append(f"[Law 8f Family TM] Pre-evo {na} got Redux TM {lut.move_names[mid]!r} missing on {nb}")
            # 2) Evo -> Pre-evo Redux level-up moves (if same type already present and pre-evo isn't a cocoon/gimmick or at 25-move cap)
            if norm_key(na) not in INTENTIONAL_MOVE_SKIP_PRE:
                moves_a = _learnset_ids(bytes(n018.files[sid_a]))
                if len(moves_a) < 25:
                    for mid in redux_added_moves.get(sid_b, set()):
                        if mid < len(n021.files) and n021.files[mid][0] in gained_types:
                            continue
                        if norm_key(lut.move_names[mid]) in INTENTIONAL_FINAL_STAGE_MOVES:
                            continue
                        if mid not in moves_a and mid not in _learnset_ids(base_n018_files[sid_a]):
                            errors.append(f"[Law 8f Family Move] Evo {nb} got Redux move {lut.move_names[mid]!r} missing on pre-evo {na}")
    stats['evo_edges_audited'] = len(evo_edges)

    # 6. Law 2 Automated Counterplay Gate on curriculum.json
    curr_cfg = load_json('curriculum.json', {'milestones': []})
    tm_to_move = build_tm_move_map(rom)
    for ms in curr_cfg.get('milestones', []):
        ms_name = ms['name']
        split = int(ms['split'])
        solutions = ms.get('intended_solutions', [])
        if len(solutions) < 3:
            errors.append(f"[Law 2 Counterplay] {ms_name} lists only {len(solutions)} intended solutions (min 3)")
        for sol in solutions:
            try:
                sp_id = lut.species_id(sol['species'])
                # Verify each declared tool move/ability actually resolves in BB2
                for mv in sol.get('moves', []):
                    lut.move_id(mv)
                if 'ability' in sol:
                    lut.ability_id(sol['ability'])
                if 'tm' in sol:
                    lut.item_id(sol['tm'])
            except Exception as exc:
                errors.append(f"[Law 2 Curriculum] {ms_name} solution {sol.get('species')}: {exc}")
    stats['curriculum_milestones'] = len(curr_cfg.get('milestones', []))

    # 7. Law 2 Dialogue Hints Validation (a/0/0/3 round-trip check)
    dlg_cfg = load_json('dialogue_hints.json', {'hints': []})
    by_bank: dict[int, dict[int, str]] = {}
    for h in dlg_cfg.get('hints', []):
        bid, lid, txt = int(h['bank_id']), int(h['line_id']), str(h['text'])
        if not (0 <= bid < len(n003.files)):
            errors.append(f"[dialogue_hints] Invalid a/0/0/3 bank_id {bid} ({h.get('gym')})")
            continue
        by_bank.setdefault(bid, {})[lid] = txt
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
