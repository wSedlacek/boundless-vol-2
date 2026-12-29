#!/usr/bin/env python3
"""
Build the internal Pokémon Unwritten base from Vol. I.

Compiles curated data/unwritten/base/*.json onto Layer 1 Vol. I
(build/nds/bb2_vol1.nds) after passing the full 23-Law Doctrine
Validator (tools/unwritten/validate_base.py), writes build/nds/unwritten_base.nds,
and preserves exact TWL/DSi relocation + header CRC16.

Modifies 30 data NARCs and installs the Unwritten-only ability rules in reserved
ARM9 space with OV 167 hooks. Layer 1 Vol. I retains native abilities.
"""
from __future__ import annotations

import argparse
import os
import struct
import sys
from pathlib import Path
import ndspy.rom
import ndspy.narc

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from tools.nds.build_patch import (
    TWL_ORIG_ARM9I_OFF, TWL_ORIG_TOTAL_END, TWL_NEW_BASE, TWL_SHIFT_DELTA,
    crc16_modbus, patch_gen5_text_table, patch_intro_text,
)
from tools.unwritten.unwritten_abilities import install_ability_rules, ABILITY_DESCRIPTIONS
from tools.unwritten.base_lib import (
    BASE_ENHANCED_ROM, UNWRITTEN_BASE_ROM_OUT,
    TML1_FILE_IDX, MEGA_TABLE_FILE_IDX, AL4_BOSS_TR_NUM,
    BB2Lookup, personal_index_for, write_personal, write_move,
    apply_evolution_spec, patch_learnset, dedupe_learnset_bytes, patch_script_items, disable_infinite_repel_script, record_red_victory, replace_bianca_habitat_upgrade, patch_early_journey,
    law8z_kit_for_learnset, law8z_mega_battle_context,
    patch_gen5_dialogue_table, patch_trainer_reward_dialogue, encode_trainer, rescale_trainer_levels, patch_encounter_file,
    build_tm_bit_map, build_ext_tm_bit_map, patch_tm_compat, patch_tml1_compat,
    rebuild_pokedex_habitat_narc, rebuild_pokedex_area_narc,
    sync_boss_trainer_overrides, patch_hidden_grotto, sync_mega_forms, sync_alternate_forms,
    patch_field_trade, patch_gift_scripts, patch_static_encounters, BATTLE_FACILITY_NARCS, sanitize_battle_facility_narc,
    patch_custom_mart_prices,
    patch_egg_moves, normalize_postgame_challenge_offsets,
)
from tools.unwritten.validate_base import load_json, validate_all
from tools.unwritten.base_definitive_moves import (
    apply_definitive_moves_narcs,
    install_definitive_moves_code,
    load_clean_and_definitive_roms,
)


def build_unwritten_base(base_rom_path: str = BASE_ENHANCED_ROM, out_rom_path: str = UNWRITTEN_BASE_ROM_OUT):
    print(f'=== Step 1: Load Vol. I ROM ({base_rom_path}) & install Unwritten base Definitive Moves base ===')
    rom = ndspy.rom.NintendoDSRom.fromFile(base_rom_path)
    rom_clean, rom_def = load_clean_and_definitive_roms()
    apply_definitive_moves_narcs(rom, rom_clean=rom_clean, rom_def=rom_def)
    install_definitive_moves_code(rom, rom_clean=rom_clean, rom_def=rom_def)

    print('=== Step 2: Run 23-Law Doctrine Validation Gate ===')
    rom_val = ndspy.rom.NintendoDSRom.fromFile(base_rom_path)
    apply_definitive_moves_narcs(rom_val, rom_clean=rom_clean, rom_def=rom_def, quiet=True)
    install_definitive_moves_code(rom_val, rom_clean=rom_clean, rom_def=rom_def, quiet=True)
    errors, stats = validate_all(rom_val)
    if errors:
        print(f'[FAIL] Aborting build — {len(errors)} doctrine violation(s):')
        for e in errors:
            print('  -', e)
        sys.exit(1)
    print(f'  [PASS] 0 violations across {stats}')

    lut = BB2Lookup(rom)

    # Load target data NARCs
    fid_002 = rom.filenames.idOf('a/0/0/2')
    fid_003 = rom.filenames.idOf('a/0/0/3')
    fid_012 = rom.filenames.idOf('a/0/1/2')
    fid_016 = rom.filenames.idOf('a/0/1/6')
    fid_018 = rom.filenames.idOf('a/0/1/8')
    fid_019 = rom.filenames.idOf('a/0/1/9')
    fid_021 = rom.filenames.idOf('a/0/2/1')
    fid_024 = rom.filenames.idOf('a/0/2/4')
    fid_025 = rom.filenames.idOf('a/0/2/5')
    fid_056 = rom.filenames.idOf('a/0/5/6')
    fid_065 = rom.filenames.idOf('a/0/6/5')
    fid_085 = rom.filenames.idOf('a/0/8/5')
    fid_089 = rom.filenames.idOf('a/0/8/9')
    fid_090 = rom.filenames.idOf('a/0/9/0')
    fid_091 = rom.filenames.idOf('a/0/9/1')
    fid_092 = rom.filenames.idOf('a/0/9/2')
    fid_127 = rom.filenames.idOf('a/1/2/7')
    fid_163 = rom.filenames.idOf('a/1/6/3')
    fid_176 = rom.filenames.idOf('a/1/7/6')
    fid_273 = rom.filenames.idOf('a/2/7/3')
    fid_282 = rom.filenames.idOf('a/2/8/2')
    fid_283 = rom.filenames.idOf('a/2/8/3')
    fid_296 = rom.filenames.idOf('a/2/9/6')

    n002 = ndspy.narc.NARC(rom.files[fid_002])
    n003 = ndspy.narc.NARC(rom.files[fid_003])
    n012 = ndspy.narc.NARC(rom.files[fid_012])
    n016 = ndspy.narc.NARC(rom.files[fid_016])
    n016_vanilla = ndspy.narc.NARC(rom.files[fid_016])
    n018 = ndspy.narc.NARC(rom.files[fid_018])
    n018_vanilla = ndspy.narc.NARC(rom.files[fid_018])
    n019 = ndspy.narc.NARC(rom.files[fid_019])
    n021 = ndspy.narc.NARC(rom.files[fid_021])
    n024 = ndspy.narc.NARC(rom.files[fid_024])
    n025 = ndspy.narc.NARC(rom.files[fid_025])
    tml_vanilla = bytes(n025.files[TML1_FILE_IDX])
    n056 = ndspy.narc.NARC(rom.files[fid_056])
    n065 = ndspy.narc.NARC(rom.files[fid_065])
    n085 = ndspy.narc.NARC(rom.files[fid_085])
    n089 = ndspy.narc.NARC(rom.files[fid_089])
    n090 = ndspy.narc.NARC(rom.files[fid_090])
    n091 = ndspy.narc.NARC(rom.files[fid_091])
    n092 = ndspy.narc.NARC(rom.files[fid_092])
    n127 = ndspy.narc.NARC(rom.files[fid_127])
    n163 = ndspy.narc.NARC(rom.files[fid_163])
    n176 = ndspy.narc.NARC(rom.files[fid_176])
    n273 = ndspy.narc.NARC(rom.files[fid_273])
    n282 = ndspy.narc.NARC(rom.files[fid_282])
    n283 = ndspy.narc.NARC(rom.files[fid_283])
    n296 = ndspy.narc.NARC(rom.files[fid_296])

    # Step 3: Apply Move Balance (a/0/2/1)
    moves_cfg = load_json('balance_moves.json', {'moves': []})
    for m in moves_cfg.get('moves', []):
        mid = lut.move_id(m['move'])
        n021.files[mid] = write_move(bytes(n021.files[mid]), m, lut)
    if moves_cfg.get('moves'):
        rom.files[fid_021] = n021.save()
        print(f'  Patched a/0/2/1: {len(moves_cfg["moves"])} moves rebalanced')

    # Step 4: Apply Species & Evolution Balance (a/0/1/6 & a/0/1/9)
    sp_cfg = load_json('balance_species.json', {'species': [], 'evolutions': []})
    personal_rows = {}
    for s in sp_cfg.get('species', []):
        rom_species = lut.rom_species(s['species'])
        form = int(s.get('form', 0))
        personal_index = personal_index_for(n016, rom_species, form)
        if personal_index in personal_rows:
            raise ValueError(f"Duplicate personal entry {personal_index} for {s['species']} and {personal_rows[personal_index]}")
        personal_rows[personal_index] = s['species']
        n016.files[personal_index] = write_personal(bytes(n016.files[personal_index]), s, lut)
    if sp_cfg.get('species'):
        rom.files[fid_016] = n016.save()
        print(f'  Patched a/0/1/6: {len(sp_cfg["species"])} species/forms rebalanced')

    for e in sp_cfg.get('evolutions', []):
        rom_species = lut.rom_species(e['species'])
        n019.files[rom_species] = apply_evolution_spec(bytes(n019.files[rom_species]), e, lut)
    if sp_cfg.get('evolutions'):
        rom.files[fid_019] = n019.save()
        print(f'  Patched a/0/1/9: {len(sp_cfg["evolutions"])} late evolutions smoothed')

    # Step 4b: Apply Holistic Learnset Upgrades (a/0/1/8) & TM01-TM95 Compatibility Additions (a/0/1/6 bytes 40..52)
    ls_cfg = load_json('balance_learnsets.json', {'learnsets': [], 'tm_additions': []})
    mega_ovrs = sp_cfg.get('mega_overrides', [])
    law8z_battle_ctx = law8z_mega_battle_context(n016, n065, lut, mega_ovrs, n016_base=n016_vanilla)
    for ls in ls_cfg.get('learnsets', []):
        rom_species = lut.rom_species(ls['species'])
        form = int(ls.get('form', 0))
        lidx = personal_index_for(n016, rom_species, form)
        p_raw = n016.files[lidx]
        mon_types = (p_raw[6], p_raw[7]) if len(p_raw) >= 8 else None
        mon_kit = law8z_kit_for_learnset(
            n016, lut, lidx, n065=n065, mega_overrides=mega_ovrs, battle_ctx=law8z_battle_ctx,
        )
        n018.files[lidx] = patch_learnset(
            bytes(n018.files[lidx]),
            ls.get('add_moves', []),
            lut,
            n021=n021,
            mon_types=mon_types,
            remove_moves=ls.get('remove_moves'),
            mon_kit=mon_kit,
        )
    deduped_ls = 0
    for _di in range(1, len(n018.files)):
        _orig_ls = bytes(n018.files[_di])
        _clean_ls = dedupe_learnset_bytes(_orig_ls, lut)
        if _clean_ls != _orig_ls:
            n018.files[_di] = _clean_ls
            deduped_ls += 1
    if ls_cfg.get('learnsets') or deduped_ls:
        rom.files[fid_018] = n018.save()
        print(f'  Patched a/0/1/8: {len(ls_cfg["learnsets"])} holistic level-up learnsets upgraded ({deduped_ls} vanilla duplicates deduplicated)')

    tm_adds = ls_cfg.get('tm_additions', [])
    if tm_adds:
        tm_bit_map = build_tm_bit_map(rom)
        tm_grants = 0
        for entry in tm_adds:
            rom_species = lut.rom_species(entry['species'])
            form = int(entry.get('form', 0))
            personal_index = personal_index_for(n016, rom_species, form)
            n016.files[personal_index] = patch_tm_compat(bytes(n016.files[personal_index]), entry['add_tms'], tm_bit_map, lut)
            tm_grants += len(entry['add_tms'])
        rom.files[fid_016] = n016.save()
        print(f'  Patched a/0/1/6 TM compat: {len(tm_adds)} species ({tm_grants} TM01-TM95 grants)')

    ext_tm_adds = ls_cfg.get('ext_tm_additions', [])
    if ext_tm_adds:
        ext_tm_map = build_ext_tm_bit_map(rom)
        tml_buf = bytearray(n025.files[TML1_FILE_IDX])
        ext_grants = 0
        for entry in ext_tm_adds:
            rom_species = lut.rom_species(entry['species'])
            form = int(entry.get('form', 0))
            personal_index = personal_index_for(n016, rom_species, form)
            ext_grants += patch_tml1_compat(tml_buf, personal_index, entry['add_tms'], ext_tm_map, lut)
        n025.files[TML1_FILE_IDX] = bytes(tml_buf)
        rom.files[fid_025] = n025.save()
        print(f'  Patched a/0/2/5[{TML1_FILE_IDX}] TML1 compat: {len(ext_tm_adds)} species ({ext_grants} TM96-TM199 grants)')

    # Step 4c: Audit & Sync Non-Mega Alternate Forms FIRST (so alt base forms like Tatsugiri f1/f2 are synced),
    # then Sync All 128 Mega / G-Max / Ultra Forms against their true base_form u0 (Law 5f & Law 5g)
    tml_mega_buf = bytearray(n025.files[TML1_FILE_IDX])
    alt_stats = sync_alternate_forms(
        n065, n016, n018, tml_mega_buf,
        n016_vanilla, n018_vanilla, tml_vanilla, n021, lut,
    )
    mega_stats = sync_mega_forms(
        n065, n016, n018, tml_mega_buf, n016_vanilla,
        sp_cfg.get('mega_overrides', []), lut,
    )
    n025.files[TML1_FILE_IDX] = bytes(tml_mega_buf)
    rom.files[fid_065] = n065.save()
    rom.files[fid_016] = n016.save()
    rom.files[fid_018] = n018.save()
    rom.files[fid_025] = n025.save()
    print(
        f'  Synced Mega Forms (a/0/6/5[{MEGA_TABLE_FILE_IDX}] + a/0/1/6 + a/0/1/8 + TML1): '
        f'{mega_stats["megas_synced"]} Megas ({mega_stats["ab_overrides"]} ability upgrades, '
        f'{mega_stats["stats_updated"]} stat-delta syncs, {mega_stats["types_synced"]} retype syncs)'
    )
    print(
        f'  Synced Alternate Forms (Law 5g a/0/1/8 + TM01-TM199): '
        f'{alt_stats["forms_synced"]} forms ({alt_stats["ls_synced"]} learnsets, '
        f'{alt_stats["tm_synced"]} TM01-TM95, {alt_stats["tml_synced"]} TML1)'
    )

    # Step 5: Apply Economy / PokéMart Tier 1-2 Counterplay TMs (a/2/8/2 & a/2/8/3)
    econ_cfg = load_json('economy_marts.json', {'marts': []})
    mart_counts = bytearray(n283.files[0])
    for mart in econ_cfg.get('marts', []):
        midx = int(mart['mart_id'])
        if 'replace_items' in mart:
            items = [lut.item_id(it) for it in mart['replace_items']]
        else:
            orig_cnt = mart_counts[midx] if midx < len(mart_counts) else (len(n282.files[midx]) // 2)
            max_u16 = min(orig_cnt, len(n282.files[midx]) // 2)
            items = [struct.unpack_from('<H', n282.files[midx], j * 2)[0] for j in range(max_u16)]
        for it in mart.get('add_items', []):
            iid = lut.item_id(it)
            if iid not in items:
                items.append(iid)
        n282.files[midx] = b''.join(struct.pack('<H', x) for x in items)
        mart_counts[midx] = len(items)
    if econ_cfg.get('custom_mart_prices'):
        n_cmp = patch_custom_mart_prices(n282, mart_counts, econ_cfg['custom_mart_prices'], lut)
        print(f'  Patched a/2/8/2 custom mart prices: {n_cmp} entries')
    if econ_cfg.get('marts') or econ_cfg.get('custom_mart_prices'):
        n283.files[0] = bytes(mart_counts)
        rom.files[fid_282] = n282.save()
        rom.files[fid_283] = n283.save()
        print(f'  Patched a/2/8/2 & a/2/8/3: {len(econ_cfg["marts"])} PokéMarts updated')

    # Step 5a: Apply Item Price Overrides in a/0/2/4 (Poké Balls scaled 50% from ₽100, Repels -> ₽10)
    item_prices = econ_cfg.get('item_prices', [])
    if item_prices:
        for pe in item_prices:
            iid = lut.item_id(pe['item'])
            price = int(pe['price'])
            assert price >= 10 and price % 10 == 0, f"Invalid item price {price} for {pe['item']}"
            buf = bytearray(n024.files[iid])
            struct.pack_into('<H', buf, 0, price // 10)
            n024.files[iid] = bytes(buf)
        rom.files[fid_024] = n024.save()
        print(f'  Patched a/0/2/4: {len(item_prices)} item prices updated (Poké Balls & Repels)')

    # Step 5b: Apply Overworld Ground Itemball / Hidden Item / Johto Item Rebalance, Gift Polish & Remove Infinite Repel Cheat (a/0/5/6)
    items_cfg = load_json('economy_items.json', {'items': []})
    tg_cfg = load_json('trades_gifts.json', {'trades': [], 'gift_patches': [], 'static_patches': []})
    if items_cfg.get('items') or tg_cfg.get('gift_patches') or tg_cfg.get('static_patches'):
        n_items = patch_script_items(n056, items_cfg.get('items', []), lut)
        n_gifts = patch_gift_scripts(n056, tg_cfg.get('gift_patches', []), lut)
        n_statics = patch_static_encounters(n056, tg_cfg.get('static_patches', []), lut)
        disable_infinite_repel_script(n056)
        record_red_victory(n056)
        replace_bianca_habitat_upgrade(n056, n003, lut)
        actors = ndspy.narc.NARC(rom.getFileByName('a/1/2/6'))
        patch_early_journey(n056, n003, actors, lut)
        rom.setFileByName('a/1/2/6', actors.save())
        rom.files[fid_056] = n056.save()
        rom.files[fid_003] = n003.save()
        print(f'  Patched a/0/5/6: {n_items} ground items + {n_gifts} scripted gift patches + {n_statics} static encounter cap patches + Infinite Repel cheat removed (a/0/5/6[1286]) + Bianca gives an Amulet Coin (a/0/5/6[878])')

    # Step 5c: Apply Curated In-Game Trades Rebalance (a/1/6/3: 11 Overworld + 24 Xtransceiver)
    if tg_cfg.get('trades'):
        for tr_spec in tg_cfg['trades']:
            tidx = int(tr_spec['index'])
            n163.files[tidx] = patch_field_trade(bytes(n163.files[tidx]), tr_spec, lut)
        rom.files[fid_163] = n163.save()
        print(f'  Patched a/1/6/3: {len(tg_cfg["trades"])}/35 in-game trades upgraded (natures, IVs, abilities, milestone held items)')

    # Step 6: Apply Curated Encounters (a/1/2/7) & Sync Pokédex Habitat List (a/2/9/6) + Area Map (a/1/7/6)
    enc_cfg = load_json('encounters.json', {'locations': []})
    for loc in enc_cfg.get('locations', []):
        eid = int(loc['enc_id'])
        n127.files[eid] = patch_encounter_file(bytes(n127.files[eid]), loc, lut)
    if enc_cfg.get('locations'):
        rom.files[fid_127] = n127.save()
        print(f'  Patched a/1/2/7: {len(enc_cfg["locations"])} wild encounter tables curated')
        n296_new, hab_counts = rebuild_pokedex_habitat_narc(n127, n296)
        rom.files[fid_296] = n296_new.save()
        n176_new, area_pop = rebuild_pokedex_area_narc(n127, n012, n085, n176)
        rom.files[fid_176] = n176_new.save()
        # Immediate round-trip self-check: re-parse saved NARCs to guarantee 0 habitat/area drift
        n296_chk = ndspy.narc.NARC(rom.files[fid_296])
        n176_chk = ndspy.narc.NARC(rom.files[fid_176])
        assert all(bytes(n296_chk.files[i]) == bytes(n296_new.files[i]) for i in range(len(n296_new.files))), 'a/2/9/6 save drift!'
        assert all(bytes(n176_chk.files[i]) == bytes(n176_new.files[i]) for i in range(len(n176_new.files))), 'a/1/7/6 save drift!'
        print(f'  Synced Pokédex Habitats (a/2/9/6): 58/58 areas (max {max(hab_counts.values())} species/area; [58..61] untouched)')
        print(f'  Synced Pokédex Area Map (a/1/7/6): {area_pop}/{len(n176_new.files)} species/forms mapped across 85 Town Map slots')

    # Step 6b: Apply Reward-First Hidden Grottos (a/2/7/3)
    grotto_cfg = load_json('hidden_grottos.json', {'grottos': []})
    for gr in grotto_cfg.get('grottos', []):
        gid = int(gr['grotto_id'])
        n273.files[gid] = patch_hidden_grotto(bytes(n273.files[gid]), gr, lut)
    if grotto_cfg.get('grottos'):
        rom.files[fid_273] = n273.save()
        print(f'  Patched a/2/7/3: {len(grotto_cfg["grottos"])}/20 Hidden Grottos upgraded to zero-grind HA & treasure jackpots')

    # Step 7: Apply ALL Curated Unova, Johto & Route Trainers (a/0/9/1 & a/0/9/2)
    unova_cfg = load_json('trainers_unova.json', {'trainers': []})
    johto_cfg = load_json('trainers_johto.json', {'trainers': []})
    routes_cfg = load_json('trainers_routes.json', {'trainers': []})
    polish_cfg = load_json('trainer_polish.json', {'level_bands': []})
    curated_ids: set[int] = set()
    all_trainers = unova_cfg.get('trainers', []) + johto_cfg.get('trainers', []) + routes_cfg.get('trainers', [])
    for tr in all_trainers:
        tid = int(tr['id'])
        curated_ids.add(tid)
        hdr, party = encode_trainer(bytes(n091.files[tid]), tr, lut, n016)
        n091.files[tid] = hdr
        n092.files[tid] = party
    rescaled_count = 0
    for band in polish_cfg.get('level_bands', []):
        tmin, tmax = int(band['min_level']), int(band['max_level'])
        for tid in band.get('trainer_ids', []):
            tid = int(tid)
            if tid in curated_ids or tid >= len(n091.files) or len(n091.files[tid]) < 4 or n091.files[tid][3] == 0:
                continue
            n092.files[tid] = rescale_trainer_levels(bytes(n091.files[tid]), bytes(n092.files[tid]), tmin, tmax)
            rescaled_count += 1
    if all_trainers or rescaled_count:
        _n012_tr = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/2')])
        boss_synced = sync_boss_trainer_overrides(
            n092, bytes(rom.arm9), {int(t['id']): t for t in all_trainers}, lut, n016, n021, n091=n091, n012=_n012_tr,
        )
        rom.files[fid_091] = n091.save()
        rom.files[fid_092] = n092.save()
        print(f'  Patched a/0/9/1 & a/0/9/2: {len(all_trainers)} curated trainers + {rescaled_count} Johto route trainers rescaled + {boss_synced}/{AL4_BOSS_TR_NUM} boss overrides + 1,272x3 Law 3 TR3D table')

        new_089, new_090, new_381, patched_rew_tids = patch_trainer_reward_dialogue(
            bytes(n089.files[0]), bytes(n090.files[0]), bytes(n002.files[381]), n091, lut,
        )
        if patched_rew_tids:
            n089.files[0] = new_089
            n090.files[0] = new_090
            n002.files[381] = new_381
            rom.files[fid_089] = n089.save()
            rom.files[fid_090] = n090.save()
            print(f'  Patched a/0/8/9, a/0/9/0 & a/0/0/2[381]: {len(patched_rew_tids)} victory_item trainers given mt=15/16 dialogue (0 blank boxes)')

    # Step 7b: Apply Law 13 Milestone Gym Guide Dialogue Hints (a/0/0/3)
    dlg_cfg = load_json('dialogue_hints.json', {'hints': []})
    if dlg_cfg.get('hints'):
        by_bank: dict[int, dict[int, str]] = {}
        for h in dlg_cfg['hints']:
            by_bank.setdefault(int(h['bank_id']), {})[int(h['line_id'])] = h['text']
        for bid, repl in by_bank.items():
            n003.files[bid] = patch_gen5_dialogue_table(bytes(n003.files[bid]), repl)
        rom.files[fid_003] = n003.save()
        print(f'  Patched a/0/0/3: {len(dlg_cfg["hints"])} Law 13 Gym Guide dialogue briefings updated')

    # Step 7c: Apply Curated All-Game Pokédex Entries (a/0/0/2[442], [444], [450] names, [451] heights, [471] weights) + Battle Description Clarifications (402, 396)
    dex_cfg = load_json('pokedex_entries.json', {'bank442_overrides': {}, 'bank450_overrides': {}, 'megas': {}})
    dex_ov = {int(k): str(v) for k, v in dex_cfg.get('bank442_overrides', {}).items()}
    dex_ov_450 = {int(k): str(v) for k, v in dex_cfg.get('bank450_overrides', {}).items()}
    dex_ov_451: dict[int, str] = {}
    dex_ov_471: dict[int, str] = {}
    for mrec in dex_cfg.get('megas', {}).values():
        mi = int(mrec['bank442_idx'])
        mega_rom_species = int(mrec['rom_sid'])
        mform = int(mrec['form'])
        form_ptr = struct.unpack_from('<H', n016.files[mega_rom_species], 0x1C)[0]
        dm, hg = struct.unpack_from('<HH', n016.files[form_ptr + mform - 1], 0x24)
        inches = int(round(dm * 3.93700787))
        dex_ov_451[mi] = f"{inches // 12}'{inches % 12:02d}\""
        dex_ov_471[mi] = f'{round(hg * 0.220462262, 1):.1f} lbs.'
    if dex_ov:
        n002.files[442] = patch_gen5_dialogue_table(bytes(n002.files[442]), dex_ov)
        dex_ov_444 = {k: v for k, v in dex_ov.items() if 1 <= k <= 493}
        if dex_ov_444:
            n002.files[444] = patch_gen5_dialogue_table(bytes(n002.files[444]), dex_ov_444)
    if dex_ov_450:
        n002.files[450] = patch_gen5_dialogue_table(bytes(n002.files[450]), dex_ov_450)
    if dex_ov_451:
        n002.files[451] = patch_gen5_dialogue_table(bytes(n002.files[451]), dex_ov_451)
    if dex_ov_471:
        n002.files[471] = patch_gen5_dialogue_table(bytes(n002.files[471]), dex_ov_471)
    from tools.unwritten.base_lib import souvenir_descriptions
    n002.files[63] = patch_gen5_dialogue_table(bytes(n002.files[63]), souvenir_descriptions(lut))
    n002.files[402] = patch_gen5_dialogue_table(bytes(n002.files[402]), {
        473: "The user materializes an odd psychic wave to attack using its Sp. Atk against the target's Defense.",
    })
    n002.files[396] = patch_gen5_dialogue_table(bytes(n002.files[396]), {
        312: "Eelevate, huh... Pokémon with this Ability float, so they are immune to most Ground-type moves. What's more... When it knocks out a Pokémon, its highest stat goes up.",
    })
    n002.files[54] = patch_intro_text(bytes(n002.files[54]), unwritten=True)
    n002.files[375] = patch_gen5_text_table(bytes(n002.files[375]), ABILITY_DESCRIPTIONS)
    from tools.unwritten.gym_fields import battle_start_message_overrides
    gf_msgs = battle_start_message_overrides()
    n002.files[19] = patch_gen5_dialogue_table(bytes(n002.files[19]), gf_msgs)
    rom.files[fid_002] = n002.save()
    print(
        f'  Patched a/0/0/2[19,54,63,375,396,402,442,444,450,451,471]: {len(dex_ov)} curated Pokédex entries '
        f'+ {len(dex_ov_450)} Mega form names/heights/weights + {len(gf_msgs)} gym field banners updated'
    )

    # Step 7d: Law 14 Battle Facilities Sanitization (Battle Subway + PWT: 6 NARCs, zero RNG cheese)
    fac_items_tot = fac_moves_tot = 0
    _tm_bit_fac = build_tm_bit_map(rom)
    for fac_path in BATTLE_FACILITY_NARCS:
        fid_fac = rom.filenames.idOf(fac_path)
        n_fac = ndspy.narc.NARC(rom.files[fid_fac])
        fi, fm = sanitize_battle_facility_narc(n_fac, lut, n016, n018, n021, tm_bit_by_move=_tm_bit_fac)
        fac_items_tot += fi
        fac_moves_tot += fm
        rom.files[fid_fac] = n_fac.save()
    print(f'  Sanitized Battle Facilities ({len(BATTLE_FACILITY_NARCS)} NARCs): {fac_items_tot} item + {fac_moves_tot} move substitutions')

    # Step 7e: Patch Egg Moves (a/1/2/4) for Unwritten base-retyped lines
    egg_adds = ls_cfg.get('egg_move_additions', [])
    if egg_adds:
        fid_124 = rom.filenames.idOf('a/1/2/4')
        n124 = ndspy.narc.NARC(rom.files[fid_124])
        n_egg_sp, n_egg_mv = patch_egg_moves(n124, egg_adds, lut)
        rom.files[fid_124] = n124.save()
        print(f'  Patched a/1/2/4 egg moves: {n_egg_sp} retyped lines ({n_egg_mv} STAB egg moves added)')

    # Step 7f: Normalize Unova postgame +5 Challenge zone offsets -> +4 in a/0/1/2 (100% chal_rx parity)
    fid_012 = rom.filenames.idOf('a/0/1/2')
    n012 = ndspy.narc.NARC(rom.files[fid_012])
    n_z012 = normalize_postgame_challenge_offsets(n012)
    rom.files[fid_012] = n012.save()
    print(f'  Patched a/0/1/2 Challenge offsets: {n_z012} Unova postgame zones normalized +5 -> +4')

    # Step 8: Save ROM with exact Vol. I TWL/DSi region & header CRC16 preservation
    print(f'=== Step 8: Save Unwritten base ROM to {out_rom_path} ===')
    os.makedirs(os.path.dirname(out_rom_path), exist_ok=True)
    rom.pad200 = bytes(rom.pad200[:0x3E00])
    install_ability_rules(rom)
    ntr_data = bytearray(rom.save(updateDeviceCapacity=True))
    assert len(ntr_data) <= TWL_NEW_BASE, (
        f'Packed NTR ROM ({len(ntr_data):#x}) exceeds TWL_NEW_BASE ({TWL_NEW_BASE:#x})!'
    )

    new_arm9i_off = TWL_ORIG_ARM9I_OFF + TWL_SHIFT_DELTA
    new_dsi_total = TWL_ORIG_TOTAL_END + TWL_SHIFT_DELTA
    with open(base_rom_path, 'rb') as f:
        f.seek(new_arm9i_off)
        base_twl_data = f.read(new_dsi_total - new_arm9i_off)
        f.seek(0x180)
        base_twl_hdr = f.read(0x280)

    ntr_data[0x180:0x400] = base_twl_hdr
    ntr_data[0x014] = 0x0C  # 512 MiB cartridge (128 KiB << 0x0C; matches Layer 1 / vanilla Black 2)
    struct.pack_into('<I', ntr_data, 0x080, len(ntr_data))
    struct.pack_into('<H', ntr_data, 0x15E, crc16_modbus(bytes(ntr_data[:0x15E])))

    with open(out_rom_path, 'wb') as f:
        f.write(ntr_data)
        f.write(b'\xFF' * (new_arm9i_off - len(ntr_data)))
        f.write(base_twl_data)

    print(f'Saved {out_rom_path}: {new_dsi_total:,} bytes (NTR={len(ntr_data):#x}, TWL @ {new_arm9i_off:#x})')


def main():
    parser = argparse.ArgumentParser(description='Compile the internal Unwritten base ROM')
    parser.add_argument('--base', default=BASE_ENHANCED_ROM)
    parser.add_argument('--out', default=UNWRITTEN_BASE_ROM_OUT)
    args = parser.parse_args()
    build_unwritten_base(args.base, args.out)


if __name__ == '__main__':
    main()
