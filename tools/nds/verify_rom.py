#!/usr/bin/env python3
"""Exhaustive structural, code, AI script, Overworld Encounters, OST, Collection r29.1 (incl. built-in Nuzlocke, Static Re-roll), Definitive v1.1.0.5 moves, and asset integrity verification."""
import os
import argparse
import base64
import hashlib
import struct
import sys
from pathlib import Path
import ndspy.rom
import ndspy.narc

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from tools.nds.build_patch import (
    blz_decompress, decode_thumb_bl, encode_thumb_bl, encode_thumb_safe_jump,
    encode_thumb_r3_veneer, build_dex_preevo_table, crc16_modbus,
    load_payload_symbols, build_ow_encounters_blobs, build_definitive_moves_al8,
    remap_def_move_addr, load_ost_patch_data, load_transitions_data, apply_transitions_overlay,
    build_ost_al4, build_ost_pwt, build_ost_sdat, extract_autoloads,
    ABILITY_DESC_UPDATES, patch_intro_text,
    START_MENU_TEXT_UPDATES, POKEDEX_TRUNCATED_ENTRY_FIXES,
    DIALOGUE_TYPO_FIXES_003_170, GOLDENROD_RADIO_TOWER_SCRIPT_IDX,
    load_deluxe_dialogue_polish,
    patch_gen5_text_table, patch_missing_battle_move_strings,
    merge_tm_compat_union, fix_definitive_learnsets, patch_goldenrod_radio_tower_script,
    SELECT_MENU_TEXT_ENTRIES, WII_MENU_TEXT_ENTRIES,
    build_select_quick_menu_script, build_wii_cheat_menu_script, remove_mom_key_gift,
    FAST_POKECENTER_SCRIPT_IDX, build_fast_pokecenter_script,
    GLOBAL_FIELD_MOVE_SCRIPT_IDX, patch_global_hm_field_script,
    ABYSSAL_RUINS_STRENGTH_SCRIPT_IDX, patch_abyssal_ruins_strength_script,
    BLACKOUT_FOLLOWER_SCRIPT_IDX, HEAL_FOLLOWER_RECALL_SCRIPT_IDXS,
    patch_blackout_follower_recall, patch_heal_follower_recall,
    load_dexnav_binaries, patch_pokedex_navbar_sprites, patch_mega_evolve_button,
    build_intro_white2_skin_bmds, build_intro_bw1_style_bmds,
    build_bw1_trainer_card_assets, build_bw1_mini_sprite_assets,
    build_bw1_fly_assets, DEDUP_NARCS, deduplicate_narc,
)
from tools.workspace import find_vanilla_black1
from tools.nds.patch_features import (
    COL_BASE_ROM_PATH, DEF_BASE_ROM_PATH,
    COL_AL6_ADDR, COL_AL6_SIZE, COL_AL6_BSS_SIZE, PAYLOAD_ADDR,
    ARENALO_ARM9_ADDR, NDS_HEAP1_SIZE_ADDR, NDS_HEAP1_NEW_SIZE,
    OW_NEW_AL6_BASE, OW_NEW_AL7_BASE, OW_NEW_BSS_BASE, OW_BSS_SIZE, OW_AL4_HOOK_ADDR,
    DEF_MOVES_BASE, DEF_MOVES_TOTAL_SIZE, DEF_MOVES_BSS_SIZE,
    DEF_CUSTOM_RAM_LO, DEF_CUSTOM_RAM_HI,
    DEF_002_MOVE_INDICES, DEF_024_TM_INDICES,
    JUKEBOX_ADDR, JUKEBOX_MAX_SIZE,
    NUZ_ARM9_STATIC_HOOKS, NUZ_AL4_FLAG_ADDR, NUZ_BATTLE_STYLE_ADDR,
    TWL_ORIG_ARM9I_OFF, TWL_ORIG_TOTAL_END, TWL_NEW_BASE, TWL_SHIFT_DELTA,
    LAYER1_FEATURES, validate_feature_registry, collect_hooks,
)


def main():
    parser = argparse.ArgumentParser(description='Verify Boundless Black 2 Vol. I ROM (Layer 1 Base or Layer 2 Vol. II)')
    parser.add_argument('--with-unwritten-base', action='store_true',
                        help='Verify all 27 Layer 2 Vol. II data NARCs in addition to Layer 1 Vol. I')
    parser.add_argument('--rom', default=None,
                        help='ROM path to verify (default: build/nds/bb2_vol1.nds, or build/nds/bb2_vol1_3d.nds with BOUNDLESS_LOCAL_EXTENSION)')
    args = parser.parse_args()
    from tools.nds.local_extensions import validate_payload_configuration
    from tools.workspace import find_boundless_black2
    validate_payload_configuration()
    with_unwritten_base = args.with_unwritten_base
    has_local_ext = bool(os.environ.get("BOUNDLESS_LOCAL_EXTENSION"))
    bg_mode = 'local' if has_local_ext else 'native'
    enh_path = args.rom or ('build/nds/bb2_vol1_3d.nds' if has_local_ext else 'build/nds/bb2_vol1.nds')
    def_moves_base = DEF_MOVES_BASE
    bb2_found = find_boundless_black2()
    assert bb2_found is not None, 'Missing roms/boundless_black2.nds. Run `make base-roms` first.'
    bb_path = str(bb2_found)
    print(f'=== Verifying {enh_path} (with_unwritten_base={with_unwritten_base}, 3d_bgs={bg_mode}) ===')

    # 1. Raw NDS header checks
    new_arm9i_off = TWL_ORIG_ARM9I_OFF + TWL_SHIFT_DELTA
    new_dsi_total = TWL_ORIG_TOTAL_END + TWL_SHIFT_DELTA
    with open(enh_path, 'rb') as f:
        hdr = f.read(0x400)
        f.seek(new_arm9i_off)
        enh_dsi = f.read(new_dsi_total - new_arm9i_off)
    with open(bb_path, 'rb') as f:
        f.seek(TWL_ORIG_ARM9I_OFF)
        bb_dsi = f.read(TWL_ORIG_TOTAL_END - TWL_ORIG_ARM9I_OFF)

    arm9_off, arm9_entry, arm9_ram, arm9_sz = struct.unpack_from('<4I', hdr, 0x20)
    total_used = struct.unpack_from('<I', hdr, 0x80)[0]
    hdr_crc = struct.unpack_from('<H', hdr, 0x15E)[0]
    calc_crc = crc16_modbus(hdr[:0x15E])
    assert hdr_crc == calc_crc
    assert hdr[0x014] == 0x0C, f'Header deviceCapacity 0x014={hdr[0x014]:#x} != 0x0C (512 MiB)'
    assert arm9_off == 0x4000
    assert arm9_entry == 0x02004800 and arm9_ram == 0x02004000
    assert total_used <= TWL_NEW_BASE and new_dsi_total <= 0x20000000
    assert struct.unpack_from('<I', hdr, 0x1C0)[0] == new_arm9i_off
    assert struct.unpack_from('<I', hdr, 0x210)[0] == new_dsi_total
    assert enh_dsi == bb_dsi
    print(f'[PASS] Header CRC16={hdr_crc:#06x}, arm9Off={arm9_off:#x}, totalUsed={total_used:#x} <= {TWL_NEW_BASE:#x}, TWL relocated @ {new_arm9i_off:#x}')

    r_enh = ndspy.rom.NintendoDSRom.fromFile(enh_path)
    r_col = ndspy.rom.NintendoDSRom.fromFile(COL_BASE_ROM_PATH)
    r_def = ndspy.rom.NintendoDSRom.fromFile(DEF_BASE_ROM_PATH)
    r_bb = ndspy.rom.NintendoDSRom.fromFile(bb_path)
    ost_c = load_ost_patch_data()
    tr_v32 = load_transitions_data(r_bb)
    syms = load_payload_symbols()
    features = LAYER1_FEATURES
    from tools.unwritten.unwritten_abilities import (
        VOL2_ABILITY_FEATURE, ABILITY_DESCRIPTIONS, load_ability_symbols, verify_ability_slot,
    )
    if with_unwritten_base:
        features += (VOL2_ABILITY_FEATURE,)
        syms.update(load_ability_symbols())
    validate_feature_registry(features, syms)
    hooks = collect_hooks(features)
    verify_ability_slot(r_enh, with_unwritten_base)

    # The battle hooks call these Thumb functions and use the field layout
    # from OV167. Refuse a new base that moves the field or changes its ABI.
    battle = r_enh.loadArm9Overlays([167])[167]
    for addr, signature in (
        (0x021ABB0C, '10b5041c081cf0f799fd011c'),  # MonParty
        (0x021ABB20, '38b5051c081cf0f78ffd011c'),  # AllyParty
        (0x0219D488, '007e704770b5051c287e0024'),  # PartySize
        (0x021ABC8C, '014a024b80181847b81a0000'),  # IsMonInBattle
        (0x021ABC78, '00690004000c704741180148'),  # TurnCounter
        (0x021ABD8C, '10b58068f1f73efa1121041c'),  # CanUseHeldItem
        (0x021ABDD0, 'f8b5051ca868141c1e1cf1f7'),  # IsTargetOutOfRange
        (0x021B47B8, 'f0b585b0151c071c0e1c1c1c'),  # IsUnselectableMove
        (0x021A0380, 'f8b50d1c061c281c0621171c'),  # ServerEvent_GetMovePriority
        (0x021BB3A4, '0149405a7047c04646010000'),  # BattleMon_GetTurnsOnField
        (0x021BB3DC, '18b407220a404905090e0124'),  # GetAdditionalConditionFlag
        (0x021ABE10, '10b5141c081cf1f7d1fa211c'),  # GetSideEffectLayers wrapper
        (0x021BBB14, '89004018c06970474018ac30'),  # condition and elapsed counter
        (0x021CE33C, '0fb400984107c005490f800e'),  # Condition_GetTurns
        (0x021D5A74, '011c0148014b1847e8d81d02'),  # IsFieldEffectActive + sField
        (0x021D5DBE, '281c28300068f8f7bafa0028'),  # conditions at +0x28
        (0x021D5DCC, 'a96c491ca96481420fd3a868'),  # elapsed turns at +0x48
    ):
        offset = addr - battle.ramAddress
        assert battle.data[offset:offset + 12] == bytes.fromhex(signature), f'Battle AI ABI drift at {addr:#x}'

    # Verify BB2 battle-extension (a/0/6/5[0x3fa]) GetTerrain / StickyWeb / AuroraVeil ABI
    n065 = ndspy.narc.NARC(r_enh.getFileByName('a/0/6/5'))
    assert n065.files[0x3FA][0x1EC:0x1F8] == bytes.fromhex('014b18687047c0467c264002'), '0x3fa GetTerrain ABI drift'

    # 2. Simulate boot_BootstrapExec autoload copy loop on ARM9 (9 segs)
    a9_enh = bytes(r_enh.arm9)
    a9_col = bytes(r_col.arm9)
    a9_bb  = blz_decompress(bytes(r_bb.arm9))
    raw_def_a9 = bytes(r_def.arm9)
    def_mp_off = raw_def_a9.find(b'\x21\x06\xc0\xde\xde\xc0\x06\x21') - 0x1C
    a9_def = blz_decompress(raw_def_a9) if struct.unpack_from('<I', raw_def_a9, def_mp_off + 20)[0] else raw_def_a9

    _, mp_enh, segs_enh_list = extract_autoloads(a9_enh)
    _, _, segs_col_list = extract_autoloads(a9_col)
    _, _, segs_bb_list  = extract_autoloads(a9_bb)
    _, _, segs_def_list = extract_autoloads(a9_def)
    expected_segs = 10
    assert mp_enh[5] == 0 and len(segs_enh_list) == expected_segs

    # Verify built-in Layer 1 Nuzlocke ARM9 static hooks match Collection r29.1
    for s_addr, s_len in NUZ_ARM9_STATIC_HOOKS:
        soff = s_addr - 0x02004000
        assert a9_enh[soff : soff + s_len] == a9_col[soff : soff + s_len], f'ARM9 static Nuzlocke mismatch at {s_addr:#x}'
        assert a9_enh[soff : soff + s_len] != a9_bb[soff : soff + s_len], f'ARM9 static Nuzlocke hook missing at {s_addr:#x}'

    # Verify all registered ARM9 static entry hooks, BL hooks, ptr swaps, and bugfix byte patches
    for arm9_addr, sym_name, _ in hooks['arm9_entry']:
        arm9_off = arm9_addr - 0x02004000
        assert a9_enh[arm9_off : arm9_off + 16] == encode_thumb_safe_jump(arm9_addr, syms[sym_name]), (
            f'ARM9 @ {arm9_addr:#x} {sym_name} mismatch!'
        )
    for arm9_addr, sym_name, _ in hooks['arm9_bl']:
        arm9_off = arm9_addr - 0x02004000
        assert decode_thumb_bl(arm9_addr, a9_enh[arm9_off : arm9_off + 4]) == syms[sym_name], (
            f'ARM9 BL @ {arm9_addr:#x} {sym_name} mismatch!'
        )
    for arm9_addr, sym_name, _ in hooks['arm9_blx_to_bl']:
        arm9_off = arm9_addr - 0x02004000
        assert decode_thumb_bl(arm9_addr, a9_enh[arm9_off : arm9_off + 4]) == syms[sym_name], (
            f'ARM9 BLX->BL @ {arm9_addr:#x} {sym_name} mismatch!'
        )
    for arm9_addr, sym_name, _ in hooks['arm9_ptr']:
        arm9_off = arm9_addr - 0x02004000
        got_ptr = struct.unpack_from('<I', a9_enh, arm9_off)[0]
        assert got_ptr == (syms[sym_name] | 1), f'ARM9 ptr @ {arm9_addr:#x} {sym_name}: got {got_ptr:#x}'
    for arm9_addr, _, new_b, desc in hooks['arm9_bytes']:
        arm9_off = arm9_addr - 0x02004000
        assert a9_enh[arm9_off : arm9_off + len(new_b)] == new_b, f'ARM9 byte patch @ {arm9_addr:#x} ({desc}) mismatch!'
    for main_addr, _, new_b64 in ost_c['core'].get('main') or []:
        new_b = base64.b64decode(new_b64)
        arm9_off = main_addr - 0x02004000
        assert a9_enh[arm9_off : arm9_off + len(new_b)] == new_b, f'ARM9 OST hook @ {main_addr:#x} mismatch!'

    with open('build/nds/payload.bin', 'rb') as f:
        payload_buf = bytearray(f.read())
    payload_bin = bytes(payload_buf)
    expected_ow_al6, expected_ow_al7 = build_ow_encounters_blobs()
    expected_def_moves = build_definitive_moves_al8(segs_def_list, def_moves_base=def_moves_base)

    # Verify AL[0..6] match Collection r29.1 (incl. built-in Nuzlocke) + OST AL[4] + Def moves AL[4]/AL[5] + registered hooks
    for i in range(7):
        addr, data, sinit, bss = segs_enh_list[i]
        c_addr, c_data, c_sinit, c_bss = segs_col_list[i]
        exp_bss = COL_AL6_BSS_SIZE if i == 6 else c_bss
        assert addr == c_addr and sinit == c_sinit and bss == exp_bss
        if i == 4:
            expected_al4 = bytearray(c_data)
            bb4, def4 = segs_bb_list[4][1], segs_def_list[4][1]
            ost4 = build_ost_al4(bytes(bb4), ost_c)
            assert data[NUZ_AL4_FLAG_ADDR - addr] == 0x0F, 'Missing built-in Nuzlocke AL[4] intro hook!'
            for j in range(len(bb4)):
                if ost4[j] != bb4[j]:
                    expected_al4[j] = ost4[j]
            expected_al4.extend(ost4[len(bb4):])
            if with_unwritten_base:
                rel = OW_AL4_HOOK_ADDR - addr
                touched_w = set()
                for j in range(len(bb4)):
                    if rel <= j < rel + 4:
                        continue
                    if def4[j] != bb4[j]:
                        expected_al4[j] = def4[j]
                        touched_w.add(j & ~3)
                for woff in sorted(touched_w):
                    if woff + 4 <= len(bb4):
                        v = struct.unpack_from('<I', expected_al4, woff)[0]
                        a = v & ~1
                        if DEF_CUSTOM_RAM_LO <= a < DEF_CUSTOM_RAM_HI:
                            struct.pack_into('<I', expected_al4, woff, remap_def_move_addr(a, def_moves_base=def_moves_base) | (v & 1))
            for h_addr, h_sym, _ in hooks['al4_entry']:
                h_rel = h_addr - addr
                expected_al4[h_rel : h_rel + 16] = encode_thumb_safe_jump(h_addr, syms[h_sym])
            for h_addr, h_sym, _ in hooks['al4_bl']:
                h_rel = h_addr - addr
                expected_al4[h_rel : h_rel + 4] = encode_thumb_bl(h_addr, syms[h_sym])
            for h_addr, h_sym, _ in hooks['al4_blx_to_bl']:
                h_rel = h_addr - addr
                expected_al4[h_rel : h_rel + 4] = encode_thumb_bl(h_addr, syms[h_sym])
            for p_addr, _, p_sym in hooks['al4_ptr']:
                struct.pack_into('<I', expected_al4, p_addr - addr, syms[p_sym] | 1)
            for b_addr, _, b_new, _ in hooks['al4_bytes']:
                b_rel = b_addr - addr
                expected_al4[b_rel : b_rel + len(b_new)] = b_new
            assert data == expected_al4, 'Autoload segment 4 mismatch!'
        elif i == 5:
            expected_al5 = bytearray(c_data)
            if with_unwritten_base:
                bb5, def5 = segs_bb_list[5][1], segs_def_list[5][1]
                touched5 = set()
                for j in range(len(bb5)):
                    if def5[j] != bb5[j]:
                        expected_al5[j] = def5[j]
                        touched5.add(j)
                for woff in sorted({j & ~3 for j in touched5}):
                    if woff + 4 <= len(bb5):
                        v = struct.unpack_from('<I', expected_al5, woff)[0]
                        a = v & ~1
                        if DEF_CUSTOM_RAM_LO <= a < DEF_CUSTOM_RAM_HI:
                            struct.pack_into('<I', expected_al5, woff, remap_def_move_addr(a, def_moves_base=def_moves_base) | (v & 1))
                for hoff in sorted({j & ~1 for j in touched5}):
                    if hoff + 4 <= len(bb5):
                        h1, h2 = struct.unpack_from('<HH', def5, hoff)
                        if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
                            old_t = decode_thumb_bl(addr + hoff, bytes(def5[hoff:hoff + 4]))
                            if DEF_CUSTOM_RAM_LO <= old_t < DEF_CUSTOM_RAM_HI:
                                expected_al5[hoff:hoff + 4] = encode_thumb_bl(addr + hoff, remap_def_move_addr(old_t, def_moves_base=def_moves_base))
            assert data == expected_al5, 'Autoload segment 5 (ITCM) mismatch!'
        elif i == 6:
            expected_al6 = bytearray(c_data)
            for h_addr, h_sym, _ in hooks['al6_entry']:
                h_rel = h_addr - COL_AL6_ADDR
                expected_al6[h_rel : h_rel + 16] = encode_thumb_safe_jump(h_addr, syms[h_sym])
            for p_addr, _, p_sym in hooks['al6_data_ptr']:
                struct.pack_into('<I', expected_al6, p_addr - COL_AL6_ADDR, syms[p_sym])
            for b_addr, _, b_new, _ in hooks['al6_bytes']:
                b_rel = b_addr - COL_AL6_ADDR
                expected_al6[b_rel : b_rel + len(b_new)] = b_new
            assert struct.unpack_from('<I', data, NUZ_BATTLE_STYLE_ADDR - COL_AL6_ADDR)[0] == 0xB5704B0C, (
                'Missing built-in Nuzlocke B2_Nuzlocke_GetBattleStyle in AL[6]!'
            )
            assert data == expected_al6, 'Autoload segment 6 mismatch!'
        else:
            assert data == c_data, f'Autoload segment {i} ({addr:#x}) mismatch!'

    al4_addr, al4_data, _, _ = segs_enh_list[4]
    al6_addr, al6_data, _, _ = segs_enh_list[6]
    al7_addr, al7_data, _, al7_bss = segs_enh_list[7]
    al8_addr, al8_data, _, al8_bss = segs_enh_list[8]
    al9_addr, al9_data, _, al9_bss = segs_enh_list[9]

    with open('build/nds/jukebox_engine.bin', 'rb') as jf:
        exp_jb = bytearray(jf.read())
    if len(exp_jb) % 4:
        exp_jb.extend(b'\x00' * (4 - (len(exp_jb) % 4)))
    exp_jb_bss = syms['__jb_bss_end'] - syms['__jb_bss_start']
    assert al9_addr == JUKEBOX_ADDR and len(al9_data) == len(exp_jb) and al9_bss == exp_jb_bss
    assert len(al9_data) + al9_bss <= JUKEBOX_MAX_SIZE
    assert bytes(al9_data) == bytes(exp_jb), 'Autoload segment 9 (Jukebox Engine) mismatch!'

    assert al4_addr + len(al4_data) == 0x02222464
    assert al6_addr == COL_AL6_ADDR and len(al6_data) == COL_AL6_SIZE
    assert al7_addr == PAYLOAD_ADDR and al7_addr + len(al7_data) == OW_NEW_BSS_BASE and al7_bss == OW_BSS_SIZE
    exp_payload = bytearray(payload_bin)
    opt_def_off = syms['BB2_DEFAULT_OPT_FLAGS'] - PAYLOAD_ADDR
    assert struct.unpack_from('<I', exp_payload, opt_def_off)[0] == 0x1F21
    if bg_mode == 'local':
        struct.pack_into('<I', exp_payload, opt_def_off, 0x1721)
    assert bytes(al7_data[:len(exp_payload)]) == bytes(exp_payload)
    al7_ow6_off = OW_NEW_AL6_BASE - PAYLOAD_ADDR
    al7_ow7_off = OW_NEW_AL7_BASE - PAYLOAD_ADDR
    assert bytes(al7_data[al7_ow6_off : al7_ow6_off + len(expected_ow_al6)]) == expected_ow_al6
    assert bytes(al7_data[al7_ow7_off : al7_ow7_off + len(expected_ow_al7)]) == expected_ow_al7
    assert al8_addr == DEF_MOVES_BASE and len(al8_data) == DEF_MOVES_TOTAL_SIZE and al8_bss == DEF_MOVES_BSS_SIZE
    if with_unwritten_base:
        assert bytes(al8_data) == bytes(expected_def_moves), 'Vol. II Autoload[8] Definitive Moves mismatch!'
    else:
        assert bytes(al8_data) == bytes(DEF_MOVES_TOTAL_SIZE), 'Vol. I Autoload[8] slot must be zero-filled!'

    expected_arena = (JUKEBOX_ADDR + JUKEBOX_MAX_SIZE + 0xFF) & ~0xFF
    expected_h1 = NDS_HEAP1_NEW_SIZE

    new_arena = struct.unpack_from('<I', a9_enh, ARENALO_ARM9_ADDR - 0x2004000)[0]
    assert new_arena == expected_arena, f'Expected ArenaLo {expected_arena:#x}, got {new_arena:#x}'
    h1_sz = struct.unpack_from('<I', a9_enh, NDS_HEAP1_SIZE_ADDR - 0x2004000)[0]
    assert h1_sz == expected_h1, f'Expected Heap1 {expected_h1:#x}, got {h1_sz:#x}'
    assert new_arena + 0x6000 + h1_sz <= 0x023DE000
    print(f'[PASS] ARM9 autoload simulation: {expected_segs} segments verified (Def moves @ {def_moves_base:#x}..{def_moves_base + DEF_MOVES_TOTAL_SIZE:#x}, ArenaLo={new_arena:#x}, Heap1={h1_sz:#x})')

    # 3. Verify ALL hooks across patched overlays and confirm all other overlays match Collection r29.1 untouched
    tbl_enh = r_enh.arm9OverlayTable
    tbl_col = r_col.arm9OverlayTable
    tbl_bb  = r_bb.arm9OverlayTable
    tbl_def = r_def.arm9OverlayTable
    assert len(tbl_enh) == len(tbl_col) == len(tbl_bb)

    bl_map = {}
    for oid, addr, sn, _ in hooks['ov_bl']:
        bl_map.setdefault(oid, []).append((addr, syms[sn], sn))
    entry_map = {}
    for oid, addr, sn, _ in hooks['ov_entry']:
        entry_map.setdefault(oid, []).append((addr, syms[sn], sn))
    ptr_hook_map = {}
    for oid, addr, sn, _ in hooks['ov_ptr']:
        ptr_hook_map.setdefault(oid, []).append((addr, syms[sn] | 1, sn))
    for oid, addr, sn, _ in hooks['ov_data_ptr']:
        ptr_hook_map.setdefault(oid, []).append((addr, syms[sn], sn))
    byte_patch_map = {}
    for oid, addr, _, new_b, desc in hooks['ov_bytes']:
        byte_patch_map.setdefault(oid, []).append((addr, new_b, desc))
    veneer_map = {}
    for oid, addr, sn, _ in hooks['ov_veneers']:
        veneer_map.setdefault(oid, []).append((addr, syms[sn], sn))
    patched_ovs = (
        set(bl_map) | set(entry_map) | set(ptr_hook_map)
        | set(byte_patch_map) | set(veneer_map) | {36, 140, 146, 167, 302}
    )

    with open('build/nds/ov140_ext.bin', 'rb') as of:
        ov140_ext = bytearray(of.read())
    if len(ov140_ext) % 4:
        ov140_ext.extend(b'\x00' * (4 - (len(ov140_ext) % 4)))
    ov140_ext = bytes(ov140_ext)

    with open('build/nds/pokedex_ext.bin', 'rb') as pf:
        pokedex_ext = bytearray(pf.read())
    if len(pokedex_ext) % 4:
        pokedex_ext.extend(b'\x00' * (4 - (len(pokedex_ext) % 4)))
    preevo_off = syms['kDexPreEvoTable'] - 0x021AE5E0
    preevo_exp = build_dex_preevo_table(r_col)
    pokedex_ext[preevo_off:preevo_off + len(preevo_exp)] = preevo_exp
    pokedex_ext = bytes(pokedex_ext)
    # Sanity-check key evolution-line back-edges in preevo_exp
    preevo_u16 = struct.unpack('<1600H', preevo_exp)
    assert preevo_u16[499] == 498 and preevo_u16[500] == 499, 'Tepig -> Pignite -> Emboar pre-evo mismatch!'
    assert preevo_u16[59] == 58 and preevo_u16[1264] == ((1 << 11) | 58), 'Growlithe / Hisuian Growlithe pre-evo mismatch!'
    assert preevo_u16[134] == 133 and preevo_u16[196] == 133 and preevo_u16[197] == 133 and preevo_u16[923] == 133, 'Eevee pre-evo mismatch!'

    basic = ndspy.narc.NARC(r_enh.getFileByName('a/1/6/9')).files[0]
    assert basic[:6] == bytes.fromhex('5100020b0000'), 'Basic AI must start with the ally check'
    with open('build/nds/ai_vm.bin', 'rb') as vm:
        ai_vm = vm.read()
    for off in range(0, len(tbl_enh), 32):
        oid, ram, rsz, bss, si, se, fid, cf = struct.unpack_from('<8I', tbl_enh, off)
        oid_c, ram_c, rsz_c, bss_c, _, _, fid_c, cf_c = struct.unpack_from('<8I', tbl_col, off)
        exp_rsz = (rsz_c + len(pokedex_ext)) if oid == 302 else ((rsz_c + len(ov140_ext)) if oid == 140 else rsz_c)
        if oid == 170:
            assert ram_c + rsz_c == 0x02181EC0 and bss_c == 32 and bss == 0
            exp_rsz += bss_c + len(ai_vm)
            assert ai_vm and ram + exp_rsz <= 0x021922C0
            for peer, start, *_ in struct.iter_unpack('<8I', tbl_enh):
                if peer != oid and start >= ram + rsz_c + bss_c:
                    assert ram + exp_rsz <= start, f'AI VM overlaps overlay {peer}'
            for name, addr in syms.items():
                if name.startswith('Hook_AI_'):
                    # The server applies Illusion in WiFi battles too, where OV 170 is never loaded.
                    in_vm = 0x02181EE0 <= addr < ram + exp_rsz
                    assert in_vm == (name != 'Hook_AI_InitIllusionDisguise'), name
        assert oid == oid_c and ram == ram_c and rsz == exp_rsz
        if oid == 140:
            bss_s = syms['__ov140_ext_bss_start']
            bss_e = syms['__ov140_ext_bss_end']
            assert bss_s == ram + rsz, f'OV 140 BSS start {bss_s:#x} != ram+rsz {ram + rsz:#x}'
            exp_bss = max(bss_c, ((bss_e - bss_s) + 0xFF) & ~0xFF)
            assert bss == exp_bss, f'OV 140 bssSize {bss:#x} != expected {exp_bss:#x}'
        if oid == 302:
            bss_s = syms['__dex_ext_bss_start']
            bss_e = syms['__dex_ext_bss_end']
            assert bss_s == ram + rsz, f'OV 302 BSS start {bss_s:#x} != ram+rsz {ram + rsz:#x}'
            exp_bss = max(bss_c, ((bss_e - bss_s) + 0xFF) & ~0xFF)
            assert bss == exp_bss, f'OV 302 bssSize {bss:#x} != expected {exp_bss:#x}'
            ov302_lo, ov302_hi = ram, ram + rsz + bss
            for peer_id in (296, 297, 298, 299, 304, 305):
                _, p_ram, p_rsz, p_bss, _, _, _, _ = struct.unpack_from('<8I', tbl_enh, peer_id * 32)
                p_hi = p_ram + p_rsz + p_bss
                assert ov302_hi <= p_ram or ov302_lo >= p_hi, (
                    f'OV 302 [{ov302_lo:#x}, {ov302_hi:#x}) overlaps OV {peer_id} [{p_ram:#x}, {p_hi:#x})!'
                )
        if oid not in patched_ovs:
            assert cf == cf_c and r_enh.files[fid] == r_col.files[fid_c]
        else:
            assert ((cf >> 24) & 1) == 0
            d_enh = bytes(r_enh.files[fid])
            d_col = bytearray(blz_decompress(bytes(r_col.files[fid_c])) if ((cf_c >> 24) & 1) else bytes(r_col.files[fid_c]))
            if oid == 36:
                _, _, _, _, _, _, fid_b, cf_b = struct.unpack_from('<8I', tbl_bb, off)
                raw_b36 = bytes(r_bb.files[fid_b])
                d_bb36 = blz_decompress(raw_b36) if ((cf_b >> 24) & 1) else raw_b36
                apply_transitions_overlay(
                    d_col, d_bb36, tr_v32['ov36_hunks'], tr_v32['ov36_sha256'], ram, 36
                )
            if oid == 146:
                _, _, _, _, _, _, fid_b, cf_b = struct.unpack_from('<8I', tbl_bb, off)
                raw_b146 = bytes(r_bb.files[fid_b])
                d_bb146 = blz_decompress(raw_b146) if ((cf_b >> 24) & 1) else raw_b146
                apply_transitions_overlay(
                    d_col, d_bb146, tr_v32['ov146_hunks'], tr_v32['ov146_sha256'], ram, 146
                )
            if oid == 167 and with_unwritten_base:
                _, _, _, _, _, _, fid_b, cf_b = struct.unpack_from('<8I', tbl_bb, off)
                _, _, _, _, _, _, fid_d, cf_d = struct.unpack_from('<8I', tbl_def, off)
                d_bb167 = blz_decompress(bytes(r_bb.files[fid_b])) if ((cf_b >> 24) & 1) else bytes(r_bb.files[fid_b])
                d_def167 = blz_decompress(bytes(r_def.files[fid_d])) if ((cf_d >> 24) & 1) else bytes(r_def.files[fid_d])
                touched_hw = set()
                for j in range(len(d_bb167)):
                    if d_def167[j] != d_bb167[j]:
                        d_col[j] = d_def167[j]
                        touched_hw.add(j & ~1)
                        if j >= 2:
                            touched_hw.add((j - 2) & ~1)
                for hoff in sorted(touched_hw):
                    if hoff + 4 <= len(d_bb167) and d_def167[hoff:hoff + 4] != d_bb167[hoff:hoff + 4]:
                        h1, h2 = struct.unpack_from('<HH', d_def167, hoff)
                        if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
                            old_t = decode_thumb_bl(ram + hoff, d_def167[hoff:hoff + 4])
                            if DEF_CUSTOM_RAM_LO <= old_t < DEF_CUSTOM_RAM_HI:
                                d_col[hoff:hoff + 4] = encode_thumb_bl(ram + hoff, remap_def_move_addr(old_t, def_moves_base=def_moves_base))
            if oid == 170:
                # The only action source we intercept is TrainerAI_GetChosenMove.
                # Verify its entire getter and the following target getter.
                pos = 0x0217F834 - ram
                assert d_col[pos:pos+24] == bytes.fromhex(
                    '08b596f6d1f84630007808bd08b596f6cbf84730007808bd'
                ), 'Unexpected trainer VM decision layout'
                d_col.extend(bytes(bss_c) + ai_vm)
            if oid == 140:
                d_col.extend(ov140_ext)
            if oid == 302:
                d_col.extend(pokedex_ext)
            assert len(d_enh) == len(d_col) == rsz
            patched_offsets = set()
            for addr, tgt, sn in bl_map.get(oid, []):
                rel = addr - ram
                assert decode_thumb_bl(addr, d_enh[rel:rel + 4]) == tgt
                patched_offsets.update(range(rel, rel + 4))
            for addr, tgt, sn in entry_map.get(oid, []):
                rel = addr - ram
                assert d_enh[rel:rel + 16] == encode_thumb_safe_jump(addr, tgt)
                patched_offsets.update(range(rel, rel + 16))
            for ptr_addr, exp_val, sn in ptr_hook_map.get(oid, []):
                rel = ptr_addr - ram
                assert struct.unpack_from('<I', d_enh, rel)[0] == exp_val, f'OV {oid} ptr @ {ptr_addr:#x} ({sn}) mismatch'
                patched_offsets.update(range(rel, rel + 4))
            for patch_addr, new_b, _ in byte_patch_map.get(oid, []):
                rel = patch_addr - ram
                assert d_enh[rel:rel + len(new_b)] == new_b
                patched_offsets.update(range(rel, rel + len(new_b)))
            for v_addr, tgt, sn in veneer_map.get(oid, []):
                rel = v_addr - ram
                assert d_enh[rel:rel + 12] == encode_thumb_r3_veneer(tgt), f'OV {oid} veneer @ {v_addr:#x} ({sn}) mismatch!'
                patched_offsets.update(range(rel, rel + 12))
            for idx in range(rsz):
                if idx not in patched_offsets:
                    assert d_enh[idx] == d_col[idx], f'Unintended byte diff in OV {oid} at {ram+idx:#x}!'
    bl_cnt = sum(len(v) for v in bl_map.values())
    en_cnt = sum(len(v) for v in entry_map.values())
    ptr_cnt = sum(len(v) for v in ptr_hook_map.values())
    bp_cnt = sum(len(v) for v in byte_patch_map.values())
    print(f'[PASS] All {len(LAYER1_FEATURES)} Layer 1 features verified ({bl_cnt} BL, {en_cnt} Entry, {ptr_cnt} Ptr, {bp_cnt} Byte patches + Definitive OV167 + Collection r31 overlays); 0 unintended diffs across all 344 overlays')

    # Verify native AI scripts and expected background assets.
    for name in ('a/1/6/9',):
        assert r_enh.getFileByName(name) == r_col.getFileByName(name), name
    from tools.nds.local_extensions import load_local_extension
    if bg_mode == 'local':
        original_backgrounds = {name: r_col.getFileByName(name) for name in ('a/0/1/1', 'a/1/5/1')}
        load_local_extension().apply(r_col)
        for name in ('a/0/1/1', 'a/1/5/1'):
            assert r_enh.getFileByName(name) == r_col.getFileByName(name), name
        for name, raw in original_backgrounds.items():
            r_col.setFileByName(name, raw)
    else:
        from tools.nds.pc_battle_bgs import apply_pc_battle_bgs
        original_backgrounds = {name: r_col.getFileByName(name) for name in ('a/0/1/1', 'a/1/5/1')}
        apply_pc_battle_bgs(r_col)
        for name in ('a/0/1/1', 'a/1/5/1'):
            assert r_enh.getFileByName(name) == r_col.getFileByName(name), name
        for name, raw in original_backgrounds.items():
            r_col.setFileByName(name, raw)
        assert ndspy.narc.NARC(r_enh.getFileByName('a/0/1/4')).files == ndspy.narc.NARC(r_col.getFileByName('a/0/1/4')).files, 'a/0/1/4 subfile mismatch'
    print(f'[PASS] Native AI and battle background assets verified (mode={bg_mode})')

    # 6. NitroFS integrity
    def list_files(folder, prefix=''):
        res = {prefix + name: folder.idOf(name) for name in folder.files}
        for name, sub in folder.folders:
            res.update(list_files(sub, prefix + name + '/'))
        return res

    f_enh = list_files(r_enh.filenames)
    f_col = list_files(r_col.filenames)
    f_def = list_files(r_def.filenames)
    f_bb = list_files(r_bb.filenames)
    assert set(f_enh.keys()) == set(f_col.keys()) == set(f_bb.keys()) == set(f_def.keys())
    changed_vs_col = [fn for fn in sorted(f_enh) if r_enh.files[f_enh[fn]] != r_col.files[f_col[fn]]]
    expected_changed = [
        'a/0/0/2', 'a/0/0/3',
        'a/0/1/1',
        'a/0/3/0', 'a/0/3/9', 'a/0/5/6', 'a/0/6/5', 'a/0/9/2', 'a/1/1/6', 'a/1/3/2',
        'a/1/5/1', 'a/1/5/7', 'a/1/6/8', 'a/2/4/7',
        'a/2/8/7', 'a/2/9/6', 'swan_sound_data.sdat',
    ]
    if bg_mode != 'local':
        expected_changed = sorted(set(expected_changed) | {'a/0/1/4'})
    if with_unwritten_base:
        expected_changed = sorted(set(expected_changed) | {
            'a/0/1/2', 'a/0/1/6', 'a/0/1/8', 'a/0/1/9', 'a/0/2/1', 'a/0/2/4', 'a/0/2/5',
            'a/0/8/9', 'a/0/9/0', 'a/0/9/1', 'a/1/2/4', 'a/1/2/6', 'a/1/2/7', 'a/1/6/3', 'a/1/7/6',
            'a/2/7/3', 'a/2/8/2', 'a/2/8/3',
            'a/2/1/1', 'a/2/5/0', 'a/2/5/3', 'a/2/5/6', 'a/2/5/7', 'a/2/6/1',
        })
    for name in DEDUP_NARCS:
        original = bytes(r_col.getFileByName(name))
        packed = r_enh.getFileByName(name)
        assert packed == deduplicate_narc(original), f'{name} packing mismatch'
        assert ndspy.narc.NARC(packed).files == ndspy.narc.NARC(original).files, f'{name} member mismatch'
    expected_changed = sorted(expected_changed + list(DEDUP_NARCS))
    assert changed_vs_col == expected_changed, f'Unexpected changed files vs Collection: {changed_vs_col}'

    assert r_enh.files[f_enh['a/2/8/7']] == r_bb.files[f_bb['a/2/8/7']], 'a/2/8/7 still carries C-Gear counter sprites'

    # Verify Pokédex 5-Tab NavBar Sprites (a/1/5/7[13, 28, 45]) in all builds
    n157_enh = ndspy.narc.NARC(r_enh.files[f_enh['a/1/5/7']])
    n157_col = ndspy.narc.NARC(r_col.files[f_col['a/1/5/7']])
    exp_ncgr, exp_ncer, exp_nanr = patch_pokedex_navbar_sprites(
        bytes(n157_col.files[13]), bytes(n157_col.files[28]), bytes(n157_col.files[45])
    )
    assert bytes(n157_enh.files[13]) == exp_ncgr, 'a/1/5/7[13] Pokédex MOVES NCGR mismatch!'
    assert bytes(n157_enh.files[28]) == exp_ncer, 'a/1/5/7[28] Pokédex MOVES NCER mismatch!'
    assert bytes(n157_enh.files[45]) == exp_nanr, 'a/1/5/7[45] Pokédex MOVES NANR mismatch!'
    for idx in range(len(n157_enh.files)):
        if idx not in (13, 28, 45):
            assert bytes(n157_enh.files[idx]) == bytes(n157_col.files[idx]), f'Unintended a/1/5/7[{idx}] change!'

    # Verify White 2 intro skin picker BMD0s ([33..34]) + BW1/BW2 style picker BMD0s ([35..38]) & BW1 protagonist NARCs
    bw1_path = find_vanilla_black1()
    assert bw1_path is not None, 'Missing clean Pokémon Black/White 1 ROM for BW1 protagonist verification!'
    r_bw1 = ndspy.rom.NintendoDSRom.fromFile(str(bw1_path))

    n168_enh = ndspy.narc.NARC(r_enh.files[f_enh['a/1/6/8']])
    n168_col = ndspy.narc.NARC(r_col.files[f_col['a/1/6/8']])
    exp_w2_boy, exp_w2_girl = build_intro_white2_skin_bmds(n168_col)
    exp_b2_sb, exp_b2_sg, exp_w2_sb, exp_w2_sg = build_intro_bw1_style_bmds(n168_col, r_bw1)
    assert len(n168_enh.files) == 39, f'Expected 39 files in a/1/6/8, got {len(n168_enh.files)}'
    for idx in range(33):
        assert bytes(n168_enh.files[idx]) == bytes(n168_col.files[idx]), f'Unintended a/1/6/8[{idx}] change!'
    assert bytes(n168_enh.files[33]) == exp_w2_boy, 'a/1/6/8[33] White 2 Boy skin picker BMD0 mismatch!'
    assert bytes(n168_enh.files[34]) == exp_w2_girl, 'a/1/6/8[34] White 2 Girl skin picker BMD0 mismatch!'
    assert bytes(n168_enh.files[35]) == exp_b2_sb, 'a/1/6/8[35] Black 2 Boy BW1/BW2 style BMD0 mismatch!'
    assert bytes(n168_enh.files[36]) == exp_b2_sg, 'a/1/6/8[36] Black 2 Girl BW1/BW2 style BMD0 mismatch!'
    assert bytes(n168_enh.files[37]) == exp_w2_sb, 'a/1/6/8[37] White 2 Boy BW1/BW2 style BMD0 mismatch!'
    assert bytes(n168_enh.files[38]) == exp_w2_sg, 'a/1/6/8[38] White 2 Girl BW1/BW2 style BMD0 mismatch!'

    # Check both portrait sets directly against Black, independently of the builder.
    bw1_calls = ndspy.narc.NARC(r_bw1.files[r_bw1.filenames.idOf('a/1/3/1')])
    call_assets = [bw1_calls.files[i] for i in (
        19, 26, 27, 47, 48, 49, 50,  # Hilbert
        20, 28, 29, 51, 52, 53, 54,  # Hilda
    )]
    assert len(ndspy.narc.NARC(r_col.files[f_col['a/1/3/2']]).files) == 201
    for narc_path, exp_extra in (
        ('a/0/3/0', build_bw1_mini_sprite_assets(r_bw1)),
        ('a/0/3/9', build_bw1_trainer_card_assets(ndspy.narc.NARC(r_col.files[f_col['a/0/3/9']]), r_bw1)),
        ('a/1/1/6', list(tr_v32['added_files']) + build_bw1_fly_assets(r_bw1)),
        ('a/1/3/2', call_assets),
    ):
        ne = ndspy.narc.NARC(r_enh.files[f_enh[narc_path]])
        nc = ndspy.narc.NARC(r_col.files[f_col[narc_path]])
        assert len(ne.files) == len(nc.files) + len(exp_extra), f'{narc_path} count mismatch!'
        for idx in range(len(nc.files)):
            assert bytes(ne.files[idx]) == bytes(nc.files[idx]), f'Unintended {narc_path}[{idx}] change!'
        for j, exp_b in enumerate(exp_extra):
            assert bytes(ne.files[len(nc.files) + j]) == exp_b, f'{narc_path}[{len(nc.files)+j}] BW1 asset mismatch!'

    # Verify native-BW2 DexNav App (a/2/9/6[58] DXNV) & Overworld Radar Panel (a/2/9/6[59] DXNP) in all builds
    n296_enh = ndspy.narc.NARC(r_enh.files[f_enh['a/2/9/6']])
    n296_col = ndspy.narc.NARC(r_col.files[f_col['a/2/9/6']])
    expected_dxnv, expected_dxnp = load_dexnav_binaries()
    assert bytes(n296_enh.files[58]) == expected_dxnv, 'a/2/9/6[58] (DXNV) binary mismatch!'
    assert bytes(n296_enh.files[59]) == expected_dxnp, 'a/2/9/6[59] (DXNP) binary mismatch!'
    if not with_unwritten_base:
        for idx in range(len(n296_enh.files)):
            if idx not in (58, 59):
                assert bytes(n296_enh.files[idx]) == bytes(n296_col.files[idx]), f'Unintended a/2/9/6[{idx}] change!'

    def _verify_gen5_forward_key(raw_tbl: bytes, indices, label: str) -> None:
        """Independently verify BW2 engine forward decryption key = ((msg_id + 3) * 0x2983) & 0xFFFF."""
        _sc, _cnt, _, _, _soff = struct.unpack_from('<HHIII', raw_tbl, 0)
        for _si in indices:
            _off, _ln, _ = struct.unpack_from('<IHH', raw_tbl, _soff + 4 + _si * 8)
            _words = struct.unpack_from(f'<{_ln}H', raw_tbl, _soff + _off)
            _k = ((_si + 3) * 0x2983) & 0xFFFF
            _dec = []
            for _w in _words:
                _dec.append(_w ^ _k)
                _k = ((_k << 3) | (_k >> 13)) & 0xFFFF
            assert _dec and _dec[-1] == 0xFFFF, (
                f'{label}[{_si}] fails BW2 forward decryption key ((id+3)*0x2983): '
                f'last word={_dec[-1] if _dec else None:#x} (expected 0xFFFF)!'
            )

    # Verify SELECT Quick Menu text (a/0/0/3[479]) & Home Wii text (a/0/0/3[173]) & scripts (1244, 856) in all builds
    n003_enh = ndspy.narc.NARC(r_enh.files[f_enh['a/0/0/3']])
    n003_col = ndspy.narc.NARC(r_col.files[f_col['a/0/0/3']])
    expected_479 = patch_gen5_text_table(bytes(n003_col.files[479]), SELECT_MENU_TEXT_ENTRIES)
    assert bytes(n003_enh.files[479]) == expected_479, 'a/0/0/3[479] SELECT Quick Menu text mismatch!'
    _verify_gen5_forward_key(bytes(n003_enh.files[479]), [0, 1] + list(SELECT_MENU_TEXT_ENTRIES.keys()), 'a/0/0/3[479]')
    expected_173 = patch_gen5_text_table(bytes(n003_col.files[173]), WII_MENU_TEXT_ENTRIES)
    if not with_unwritten_base:  # Vol. II also patches Mom’s send-off and checks the full bank below.
        assert bytes(n003_enh.files[173]) == expected_173, 'a/0/0/3[173] Home Wii Menu text mismatch!'
    _verify_gen5_forward_key(bytes(n003_enh.files[173]), [79, 80] + list(WII_MENU_TEXT_ENTRIES.keys()), 'a/0/0/3[173]')
    expected_170 = patch_gen5_text_table(bytes(n003_col.files[170]), DIALOGUE_TYPO_FIXES_003_170)
    assert bytes(n003_enh.files[170]) == expected_170, 'a/0/0/3[170] Tierno typo fix mismatch!'
    _verify_gen5_forward_key(bytes(n003_enh.files[170]), list(DIALOGUE_TYPO_FIXES_003_170.keys()), 'a/0/0/3[170]')
    deluxe_polish = load_deluxe_dialogue_polish()
    for bid, repl in deluxe_polish['a/0/0/3'].items():
        expected_bid = patch_gen5_text_table(bytes(n003_col.files[bid]), repl)
        if not with_unwritten_base:
            assert bytes(n003_enh.files[bid]) == expected_bid, f'a/0/0/3[{bid}] Deluxe dialogue polish mismatch!'
        _verify_gen5_forward_key(bytes(n003_enh.files[bid]), list(repl.keys()), f'a/0/0/3[{bid}]')
    if not with_unwritten_base:
        allowed_003 = {479, 173, 170} | set(deluxe_polish['a/0/0/3'].keys())
        for idx in range(len(n003_enh.files)):
            if idx not in allowed_003:
                assert bytes(n003_enh.files[idx]) == bytes(n003_col.files[idx]), f'Unintended a/0/0/3[{idx}] change!'

    n056_enh = ndspy.narc.NARC(r_enh.files[f_enh['a/0/5/6']])
    n056_col = ndspy.narc.NARC(r_col.files[f_col['a/0/5/6']])
    expected_1244 = build_select_quick_menu_script(bytes(n056_col.files[1244]))
    assert bytes(n056_enh.files[1244]) == expected_1244, 'a/0/5/6[1244] SELECT Quick Menu script 10091 mismatch!'
    expected_856 = patch_heal_follower_recall(build_wii_cheat_menu_script(remove_mom_key_gift(bytes(n056_col.files[856]))))
    assert bytes(n056_enh.files[856]) == expected_856, 'a/0/5/6[856] Home Wii Cheat Menu / Mom heal script mismatch!'
    expected_1231 = build_fast_pokecenter_script(bytes(n056_col.files[FAST_POKECENTER_SCRIPT_IDX]))
    assert bytes(n056_enh.files[FAST_POKECENTER_SCRIPT_IDX]) == expected_1231, 'a/0/5/6[1231] Fast Pokémon Center Nurse script mismatch!'
    expected_1243 = patch_global_hm_field_script(bytes(n056_col.files[GLOBAL_FIELD_MOVE_SCRIPT_IDX]))
    assert bytes(n056_enh.files[GLOBAL_FIELD_MOVE_SCRIPT_IDX]) == expected_1243, 'a/0/5/6[1243] Global HM field script mismatch!'
    if not with_unwritten_base:
        expected_494 = patch_abyssal_ruins_strength_script(bytes(n056_col.files[ABYSSAL_RUINS_STRENGTH_SCRIPT_IDX]))
        assert bytes(n056_enh.files[ABYSSAL_RUINS_STRENGTH_SCRIPT_IDX]) == expected_494, 'a/0/5/6[494] Abyssal Ruins Strength script mismatch!'
    else:
        assert bytes(n056_enh.files[ABYSSAL_RUINS_STRENGTH_SCRIPT_IDX][0x05B6:0x05BC]) == b'\x1e\x00\x38\x00\x00\x00', (
            'a/0/5/6[494] Abyssal Ruins Strength HM04 fallback jump mismatch!'
        )
    expected_1230 = patch_blackout_follower_recall(bytes(n056_col.files[BLACKOUT_FOLLOWER_SCRIPT_IDX]))
    assert bytes(n056_enh.files[BLACKOUT_FOLLOWER_SCRIPT_IDX]) == expected_1230, 'a/0/5/6[1230] Blackout follower recall script mismatch!'
    expected_1573 = patch_goldenrod_radio_tower_script(bytes(n056_col.files[GOLDENROD_RADIO_TOWER_SCRIPT_IDX]))
    assert bytes(n056_enh.files[GOLDENROD_RADIO_TOWER_SCRIPT_IDX]) == expected_1573, 'a/0/5/6[1573] Goldenrod Radio Tower 1F flag fix mismatch!'
    if not with_unwritten_base:
        for heal_idx in HEAL_FOLLOWER_RECALL_SCRIPT_IDXS:
            if heal_idx == 856:
                continue
            expected_heal = patch_heal_follower_recall(bytes(n056_col.files[heal_idx]))
            assert bytes(n056_enh.files[heal_idx]) == expected_heal, f'a/0/5/6[{heal_idx}] Follower heal recall script mismatch!'
        allowed_056 = {
            1244, 856, FAST_POKECENTER_SCRIPT_IDX, GLOBAL_FIELD_MOVE_SCRIPT_IDX,
            ABYSSAL_RUINS_STRENGTH_SCRIPT_IDX, BLACKOUT_FOLLOWER_SCRIPT_IDX,
            GOLDENROD_RADIO_TOWER_SCRIPT_IDX, *HEAL_FOLLOWER_RECALL_SCRIPT_IDXS,
        }
        for idx in range(len(n056_enh.files)):
            if idx not in allowed_056:
                assert bytes(n056_enh.files[idx]) == bytes(n056_col.files[idx]), f'Unintended a/0/5/6[{idx}] change!'

    # Verify a/0/0/2 text banks (Vol. I has zero Definitive move/TM edits; Vol. II merges Definitive moves + Vol. II text)
    n002_enh = ndspy.narc.NARC(r_enh.files[f_enh['a/0/0/2']])
    n002_col = ndspy.narc.NARC(r_col.files[f_col['a/0/0/2']])
    n002_def = ndspy.narc.NARC(r_def.files[f_def['a/0/0/2']])
    expected_16, exp_mv_added = patch_missing_battle_move_strings(bytes(n002_col.files[16]), bytes(n002_def.files[403]))
    assert exp_mv_added == 64, f'Expected 64 missing battle move-use triplets, got {exp_mv_added}'
    for idx in range(len(n002_enh.files)):
        if idx == 2:
            assert bytes(n002_enh.files[idx]) == patch_gen5_text_table(bytes(n002_col.files[idx]), {0x6C: "That's not your Pokémon!"})
        elif with_unwritten_base and idx == 16:
            assert bytes(n002_enh.files[16]) == expected_16, 'a/0/0/2[16] missing battle move-use strings mismatch!'
            _verify_gen5_forward_key(bytes(n002_enh.files[16]), [99, 560 * 3, 657 * 3, 918 * 3], 'a/0/0/2[16]')
        elif idx == 54:
            expected_54 = patch_intro_text(bytes(n002_col.files[54]), 'II' if with_unwritten_base else 'I')
            assert bytes(n002_enh.files[54]) == expected_54, 'a/0/0/2[54] intro greeting or trainer prompt mismatch!'
            _verify_gen5_forward_key(bytes(n002_enh.files[54]), [6, 11, 40, 41, 49, 50], 'a/0/0/2[54]')
        elif idx == 375:
            expected_375 = patch_gen5_text_table(bytes(n002_col.files[375]), ABILITY_DESCRIPTIONS if with_unwritten_base else ABILITY_DESC_UPDATES)
            assert bytes(n002_enh.files[375]) == expected_375, 'a/0/0/2[375] ability description mismatch!'
            _verify_gen5_forward_key(bytes(n002_enh.files[375]), [1] + list(ABILITY_DESC_UPDATES.keys()), 'a/0/0/2[375]')
        elif idx == 371:
            expected_371 = patch_gen5_text_table(bytes(n002_col.files[371]), START_MENU_TEXT_UPDATES)
            assert bytes(n002_enh.files[371]) == expected_371, 'a/0/0/2[371] New Game overwrite warning mismatch!'
            _verify_gen5_forward_key(bytes(n002_enh.files[371]), [0, 1] + list(START_MENU_TEXT_UPDATES.keys()), 'a/0/0/2[371]')
        elif with_unwritten_base and idx == 63:
            from tools.unwritten.base_lib import souvenir_descriptions, patch_gen5_dialogue_table, BB2Lookup
            expected = patch_gen5_dialogue_table(bytes(n002_def.files[63]), souvenir_descriptions(BB2Lookup(r_enh)))
            assert bytes(n002_enh.files[63]) == expected, 'Vol. II souvenir descriptions differ'
        elif with_unwritten_base and idx in (19, 381, 396, 402, 442, 444, 450, 451, 471):
            if idx == 396:
                _verify_gen5_forward_key(bytes(n002_enh.files[396]), [1, 312], 'a/0/0/2[396]')
            elif idx == 402:
                _verify_gen5_forward_key(bytes(n002_enh.files[402]), [1, 473, 664], 'a/0/0/2[402]')
            continue
        elif idx == 442:
            expected_442 = patch_gen5_text_table(bytes(n002_col.files[442]), POKEDEX_TRUNCATED_ENTRY_FIXES)
            assert bytes(n002_enh.files[442]) == expected_442, 'a/0/0/2[442] truncated Pokédex entry fix mismatch!'
        elif idx in deluxe_polish['a/0/0/2']:
            expected_pol = patch_gen5_text_table(bytes(n002_col.files[idx]), deluxe_polish['a/0/0/2'][idx])
            assert bytes(n002_enh.files[idx]) == expected_pol, f'a/0/0/2[{idx}] Deluxe prose polish mismatch!'
            _verify_gen5_forward_key(bytes(n002_enh.files[idx]), list(deluxe_polish['a/0/0/2'][idx].keys()), f'a/0/0/2[{idx}]')
        elif with_unwritten_base and idx in DEF_002_MOVE_INDICES:
            assert bytes(n002_enh.files[idx]) == bytes(n002_def.files[idx])
        else:
            assert bytes(n002_enh.files[idx]) == bytes(n002_col.files[idx]), f'Unintended a/0/0/2[{idx}] change!'

    base_016_raw, _, base_016_restored = merge_tm_compat_union(
        ndspy.narc.NARC(r_bb.files[f_bb['a/0/1/6']]),
        ndspy.narc.NARC(r_def.files[f_def['a/0/1/6']]),
    )
    assert base_016_restored == 95, f'Expected 95 restored TM bitfields, got {base_016_restored}'
    base_018_raw, base_018_fixed_sp, base_018_fixed_mv = fix_definitive_learnsets(
        ndspy.narc.NARC(r_def.files[f_def['a/0/1/8']])
    )
    assert base_018_fixed_sp == 10 and base_018_fixed_mv == 10, (
        f'Expected 10 restored Definitive learnsets / 10 moves, got {base_018_fixed_sp} / {base_018_fixed_mv}'
    )
    n024_def = ndspy.narc.NARC(r_def.files[f_def['a/0/2/4']])
    if not with_unwritten_base:
        # Vol. I must preserve Base BB2 v1.1.0 moves, TMs, learnsets, egg moves, TM compat & PokéMarts byte-for-byte!
        for fn in ('a/0/1/6', 'a/0/1/8', 'a/0/2/1', 'a/0/2/4', 'a/0/2/5', 'a/0/9/1', 'a/1/2/4', 'a/2/8/2', 'a/2/8/3'):
            assert bytes(r_enh.files[f_enh[fn]]) == bytes(r_bb.files[f_bb[fn]]), f'Vol. I {fn} deviated from Base BB2 v1.1.0!'
        n092_e = ndspy.narc.NARC(r_enh.files[f_enh['a/0/9/2']])
        n092_b = ndspy.narc.NARC(r_bb.files[f_bb['a/0/9/2']])
        assert len(n092_e.files) == len(n092_b.files) + 1 == 1330, f'Expected 1330 files in Vol. I a/0/9/2, got {len(n092_e.files)}'
        for _i92 in range(len(n092_b.files)):
            assert bytes(n092_e.files[_i92]) == bytes(n092_b.files[_i92]), f'Clean BB2 a/0/9/2[{_i92}] restore mismatch!'
        assert bytes(n092_e.files[1329]) == struct.pack('<4sHHII', b'TR3D', 1, 0, 288, 0), 'Vol. I a/0/9/2[1329] TR3D stub mismatch!'
        ne065 = ndspy.narc.NARC(r_enh.files[f_enh['a/0/6/5']])
        nc065 = ndspy.narc.NARC(r_col.files[f_col['a/0/6/5']])
        for idx in range(len(ne065.files)):
            expected_entry = patch_mega_evolve_button(bytes(nc065.files[idx])) if idx == 1017 else nc065.files[idx]
            assert bytes(ne065.files[idx]) == bytes(expected_entry), f'Vol. I a/0/6/5[{idx}] mismatch!'

    if with_unwritten_base:
        from tools.unwritten.base_lib import (
            wild_level_ceiling, TML1_FILE_IDX, MEGA_TABLE_FILE_IDX, SCN1_PRIMARY_FILE_IDX, SCN1_SECONDARY_FILE_IDX,
            TR3D_FILE_IDX, AL4_BOSS_TR_NUM,
            decode_gen5_text, ENC_SLOTS, rebuild_pokedex_habitat_narc, rebuild_pokedex_area_narc,
            read_boss_override_table, sync_boss_trainer_overrides, build_ext_tm_bit_map,
            build_tm_bit_map, patch_tm_compat, patch_tml1_compat, patch_hidden_grotto,
            personal_index_for, BB2Lookup, write_move, write_personal, read_personal,
            apply_evolution_spec, patch_learnset, dedupe_learnset_bytes, patch_script_items, disable_infinite_repel_script, record_red_victory, replace_bianca_habitat_upgrade, patch_early_journey,
            law8z_kit_for_learnset, law8z_mega_battle_context,
            patch_gen5_dialogue_table, patch_trainer_reward_dialogue, encode_trainer, rescale_trainer_levels, patch_encounter_file,
            parse_mega_table, sync_mega_forms, sync_alternate_forms, patch_field_trade, patch_gift_scripts,
            patch_static_encounters, BATTLE_FACILITY_NARCS, sanitize_battle_facility_narc,
            patch_custom_mart_prices,
            patch_egg_moves, normalize_postgame_challenge_offsets,
        )
        from tools.unwritten.validate_base import load_json as load_vol2_json
        lut_rx = BB2Lookup(r_enh)
        n016_rx_cur = ndspy.narc.NARC(r_enh.files[f_enh['a/0/1/6']])
        # Exhaustive inner-record, structural-bounds, AND byte-exact verification of ALL 30 Vol. II-modified NARCs!
        vol2_all_narcs = (
            'a/0/0/2', 'a/0/0/3', 'a/0/1/2', 'a/0/1/6', 'a/0/1/8', 'a/0/1/9', 'a/0/2/1', 'a/0/2/4', 'a/0/2/5',
            'a/0/5/6', 'a/0/6/5', 'a/0/8/9', 'a/0/9/0', 'a/0/9/1', 'a/0/9/2', 'a/1/2/4', 'a/1/2/6', 'a/1/2/7', 'a/1/6/3', 'a/1/7/6',
            'a/2/7/3', 'a/2/8/2', 'a/2/8/3', 'a/2/9/6',
        ) + BATTLE_FACILITY_NARCS
        n021_rx = ndspy.narc.NARC(r_enh.files[f_enh['a/0/2/1']])
        max_move_id = len(n021_rx.files)
        n127_rx = ndspy.narc.NARC(r_enh.files[f_enh['a/1/2/7']])
        n012_enh = ndspy.narc.NARC(r_enh.files[f_enh['a/0/1/2']])
        n085_enh = ndspy.narc.NARC(r_enh.files[f_enh['a/0/8/5']])

        # Independent expected NARC reconstruction from clean base ROMs + data/unwritten/base/*.json
        n021_exp = ndspy.narc.NARC(r_def.files[f_def['a/0/2/1']])
        for m in load_vol2_json('balance_moves.json', {'moves': []}).get('moves', []):
            mid = lut_rx.move_id(m['move'])
            n021_exp.files[mid] = write_move(bytes(n021_exp.files[mid]), m, lut_rx)

        n016_exp = ndspy.narc.NARC(base_016_raw)
        n016_van_exp = ndspy.narc.NARC(base_016_raw)
        sp_cfg_rx = load_vol2_json('balance_species.json', {'species': [], 'evolutions': [], 'mega_overrides': []})
        for s in sp_cfg_rx.get('species', []):
            personal_index = personal_index_for(n016_exp, lut_rx.rom_species(s['species']), int(s.get('form', 0)))
            n016_exp.files[personal_index] = write_personal(bytes(n016_exp.files[personal_index]), s, lut_rx)

        n019_exp = ndspy.narc.NARC(r_col.files[f_col['a/0/1/9']])
        for ev in sp_cfg_rx.get('evolutions', []):
            rom_species = lut_rx.rom_species(ev['species'])
            n019_exp.files[rom_species] = apply_evolution_spec(bytes(n019_exp.files[rom_species]), ev, lut_rx)

        ls_rx_cfg = load_vol2_json('balance_learnsets.json', {'learnsets': [], 'tm_additions': [], 'ext_tm_additions': []})
        n018_exp = ndspy.narc.NARC(base_018_raw)
        n018_van_exp = ndspy.narc.NARC(base_018_raw)
        n065_kit = ndspy.narc.NARC(r_def.files[f_def['a/0/6/5']])
        mega_ovrs_rx = sp_cfg_rx.get('mega_overrides', [])
        law8z_battle_ctx = law8z_mega_battle_context(n016_exp, n065_kit, lut_rx, mega_ovrs_rx, n016_base=n016_van_exp)
        for ls in ls_rx_cfg.get('learnsets', []):
            lidx = personal_index_for(n016_exp, lut_rx.rom_species(ls['species']), int(ls.get('form', 0)))
            p_raw = n016_exp.files[lidx]
            mon_types = (p_raw[6], p_raw[7]) if len(p_raw) >= 8 else None
            mon_kit = law8z_kit_for_learnset(
                n016_exp, lut_rx, lidx, n065=n065_kit, mega_overrides=mega_ovrs_rx, battle_ctx=law8z_battle_ctx,
            )
            n018_exp.files[lidx] = patch_learnset(
                bytes(n018_exp.files[lidx]),
                ls.get('add_moves', []),
                lut_rx,
                n021=n021_exp,
                mon_types=mon_types,
                remove_moves=ls.get('remove_moves'),
                mon_kit=mon_kit,
            )
        for _di in range(1, len(n018_exp.files)):
            n018_exp.files[_di] = dedupe_learnset_bytes(bytes(n018_exp.files[_di]), lut_rx)
        tm_bit_map_rx = build_tm_bit_map(r_enh)
        for te in ls_rx_cfg.get('tm_additions', []):
            personal_index = personal_index_for(n016_exp, lut_rx.rom_species(te['species']), int(te.get('form', 0)))
            n016_exp.files[personal_index] = patch_tm_compat(bytes(n016_exp.files[personal_index]), te['add_tms'], tm_bit_map_rx, lut_rx)

        n025_def = ndspy.narc.NARC(r_def.files[f_def['a/0/2/5']])
        tml_van_exp = bytes(n025_def.files[TML1_FILE_IDX])
        exp_tml = bytearray(tml_van_exp)
        ext_tm_map_rx = build_ext_tm_bit_map(r_enh)
        for te in ls_rx_cfg.get('ext_tm_additions', []):
            personal_index = personal_index_for(n016_exp, lut_rx.rom_species(te['species']), int(te.get('form', 0)))
            patch_tml1_compat(exp_tml, personal_index, te['add_tms'], ext_tm_map_rx, lut_rx)

        n065_exp = ndspy.narc.NARC(r_col.files[f_col['a/0/6/5']])
        n065_def = ndspy.narc.NARC(r_def.files[f_def['a/0/6/5']])
        n065_exp.files[SCN1_PRIMARY_FILE_IDX] = bytes(n065_def.files[SCN1_PRIMARY_FILE_IDX])
        n065_exp.files[SCN1_SECONDARY_FILE_IDX] = bytes(n065_def.files[SCN1_SECONDARY_FILE_IDX])
        n065_exp.files[MEGA_TABLE_FILE_IDX] = patch_mega_evolve_button(bytes(n065_exp.files[MEGA_TABLE_FILE_IDX]))
        sync_alternate_forms(
            n065_exp, n016_exp, n018_exp, exp_tml,
            n016_van_exp, n018_van_exp, tml_van_exp, n021_exp, lut_rx,
        )
        sync_mega_forms(
            n065_exp, n016_exp, n018_exp, exp_tml, n016_van_exp,
            sp_cfg_rx.get('mega_overrides', []), lut_rx,
        )

        n003_exp = ndspy.narc.NARC(r_col.files[f_col['a/0/0/3']])
        n003_exp.files[479] = patch_gen5_text_table(bytes(n003_exp.files[479]), SELECT_MENU_TEXT_ENTRIES)
        n003_exp.files[173] = patch_gen5_text_table(bytes(n003_exp.files[173]), WII_MENU_TEXT_ENTRIES)
        n003_exp.files[170] = patch_gen5_text_table(bytes(n003_exp.files[170]), DIALOGUE_TYPO_FIXES_003_170)
        for bid, repl in deluxe_polish['a/0/0/3'].items():
            n003_exp.files[bid] = patch_gen5_text_table(bytes(n003_exp.files[bid]), repl)
        by_bank_rx: dict[int, dict[int, str]] = {}
        for h in load_vol2_json('dialogue_hints.json', {'hints': []}).get('hints', []):
            by_bank_rx.setdefault(int(h['bank_id']), {})[int(h['line_id'])] = h['text']
        for bid, repl in by_bank_rx.items():
            n003_exp.files[bid] = patch_gen5_dialogue_table(bytes(n003_exp.files[bid]), repl)

        n056_exp = ndspy.narc.NARC(r_col.files[f_col['a/0/5/6']])
        n056_exp.files[1244] = build_select_quick_menu_script(bytes(n056_exp.files[1244]))
        n056_exp.files[856] = build_wii_cheat_menu_script(remove_mom_key_gift(bytes(n056_exp.files[856])))
        n056_exp.files[FAST_POKECENTER_SCRIPT_IDX] = build_fast_pokecenter_script(bytes(n056_exp.files[FAST_POKECENTER_SCRIPT_IDX]))
        n056_exp.files[GLOBAL_FIELD_MOVE_SCRIPT_IDX] = patch_global_hm_field_script(bytes(n056_exp.files[GLOBAL_FIELD_MOVE_SCRIPT_IDX]))
        n056_exp.files[ABYSSAL_RUINS_STRENGTH_SCRIPT_IDX] = patch_abyssal_ruins_strength_script(
            bytes(n056_exp.files[ABYSSAL_RUINS_STRENGTH_SCRIPT_IDX])
        )
        n056_exp.files[BLACKOUT_FOLLOWER_SCRIPT_IDX] = patch_blackout_follower_recall(bytes(n056_exp.files[BLACKOUT_FOLLOWER_SCRIPT_IDX]))
        for heal_idx in HEAL_FOLLOWER_RECALL_SCRIPT_IDXS:
            n056_exp.files[heal_idx] = patch_heal_follower_recall(bytes(n056_exp.files[heal_idx]))
        n056_exp.files[GOLDENROD_RADIO_TOWER_SCRIPT_IDX] = patch_goldenrod_radio_tower_script(
            bytes(n056_exp.files[GOLDENROD_RADIO_TOWER_SCRIPT_IDX])
        )
        center_script = bytes(n056_exp.files[FAST_POKECENTER_SCRIPT_IDX])
        items_rx_cfg = load_vol2_json('economy_items.json', {'items': []})
        tg_rx_cfg = load_vol2_json('trades_gifts.json', {'trades': [], 'gift_patches': [], 'static_patches': []})
        if items_rx_cfg.get('items'):
            patch_script_items(n056_exp, items_rx_cfg['items'], lut_rx)
        if tg_rx_cfg.get('gift_patches'):
            patch_gift_scripts(n056_exp, tg_rx_cfg['gift_patches'], lut_rx)
        if tg_rx_cfg.get('static_patches'):
            patch_static_encounters(n056_exp, tg_rx_cfg['static_patches'], lut_rx)
        disable_infinite_repel_script(n056_exp)
        record_red_victory(n056_exp)
        replace_bianca_habitat_upgrade(n056_exp, n003_exp, lut_rx)
        actors = ndspy.narc.NARC(r_col.getFileByName('a/1/2/6'))
        patch_early_journey(n056_exp, n003_exp, actors, lut_rx)
        assert bytes(n056_exp.files[FAST_POKECENTER_SCRIPT_IDX]) == center_script, (
            'Vol. II may not change the shared Pokémon Center script'
        )

        n163_exp = ndspy.narc.NARC(r_col.files[f_col['a/1/6/3']])
        for tr_s in tg_rx_cfg.get('trades', []):
            tidx = int(tr_s['index'])
            n163_exp.files[tidx] = patch_field_trade(bytes(n163_exp.files[tidx]), tr_s, lut_rx)

        n127_exp = ndspy.narc.NARC(r_col.files[f_col['a/1/2/7']])
        encounter_splits = {}
        for loc in load_vol2_json('encounters.json', {'locations': []}).get('locations', []):
            encounter_splits[int(loc['enc_id'])] = loc.get('split')
            n127_exp.files[int(loc['enc_id'])] = patch_encounter_file(bytes(n127_exp.files[int(loc['enc_id'])]), loc, lut_rx)

        n024_exp = ndspy.narc.NARC(r_col.files[f_col['a/0/2/4']])
        for idx in DEF_024_TM_INDICES:
            n024_exp.files[idx] = bytes(n024_def.files[idx])
        econ_rx_cfg = load_vol2_json('economy_marts.json', {'marts': [], 'item_prices': []})
        for pe in econ_rx_cfg.get('item_prices', []):
            iid = lut_rx.item_id(pe['item'])
            buf_p = bytearray(n024_exp.files[iid])
            struct.pack_into('<H', buf_p, 0, int(pe['price']) // 10)
            n024_exp.files[iid] = bytes(buf_p)

        n282_exp = ndspy.narc.NARC(r_col.files[f_col['a/2/8/2']])
        n282_def = ndspy.narc.NARC(r_def.files[f_def['a/2/8/2']])
        n282_exp.files[26] = bytes(n282_def.files[26])
        n282_exp.files[103] = bytes(n282_def.files[103])
        n283_exp = ndspy.narc.NARC(r_col.files[f_col['a/2/8/3']])
        n283_def = ndspy.narc.NARC(r_def.files[f_def['a/2/8/3']])
        n283_exp.files[0] = bytes(n283_def.files[0])
        mart_counts_exp = bytearray(n283_exp.files[0])
        econ_exp_cfg = load_vol2_json('economy_marts.json', {'marts': []})
        for mart in econ_exp_cfg.get('marts', []):
            midx = int(mart['mart_id'])
            if 'replace_items' in mart:
                m_items = [lut_rx.item_id(it) for it in mart['replace_items']]
            else:
                orig_cnt = mart_counts_exp[midx] if midx < len(mart_counts_exp) else (len(n282_exp.files[midx]) // 2)
                max_u16 = min(orig_cnt, len(n282_exp.files[midx]) // 2)
                m_items = [struct.unpack_from('<H', n282_exp.files[midx], j * 2)[0] for j in range(max_u16)]
                for it in mart.get('add_items', []):
                    iid = lut_rx.item_id(it)
                    if iid not in m_items:
                        m_items.append(iid)
            n282_exp.files[midx] = b''.join(struct.pack('<H', x) for x in m_items)
            mart_counts_exp[midx] = len(m_items)
        if econ_exp_cfg.get('custom_mart_prices'):
            patch_custom_mart_prices(n282_exp, mart_counts_exp, econ_exp_cfg['custom_mart_prices'], lut_rx)
        n283_exp.files[0] = bytes(mart_counts_exp)

        for fn in vol2_all_narcs:
            raw_narc_bytes = bytes(r_enh.files[f_enh[fn]])
            assert len(raw_narc_bytes) >= 16 and raw_narc_bytes[:4] == b'NARC', f'Vol. II {fn} invalid NARC magic!'
            n_bom, n_ver, n_declared_sz, n_hdr_sz, n_chunks = struct.unpack_from('<HHIHH', raw_narc_bytes, 4)
            assert n_bom == 0xFFFE and n_hdr_sz == 16 and n_chunks == 3, f'Vol. II {fn} corrupt NARC header {(n_bom, n_hdr_sz, n_chunks)}'
            assert n_declared_sz == len(raw_narc_bytes), f'Vol. II {fn} NARC container file_size mismatch ({n_declared_sz} != {len(raw_narc_bytes)})!'
            n_rx = ndspy.narc.NARC(raw_narc_bytes)
            assert raw_narc_bytes == n_rx.save(), f'Vol. II {fn} NARC container bytes deviate from canonical serialization!'
            n_ref = ndspy.narc.NARC(r_col.files[f_col[fn]])
            exp_cnt = len(n_ref.files) + (1 if fn == 'a/0/9/2' else 0)
            assert len(n_rx.files) == exp_cnt, f'Vol. II {fn} file count mismatch: {len(n_rx.files)} vs {exp_cnt}'
            if fn == 'a/0/0/2':
                dex_cfg_rx = load_vol2_json('pokedex_entries.json', {'bank442_overrides': {}, 'bank450_overrides': {}, 'megas': {}})
                dex_ov_rx = {int(k): str(v) for k, v in dex_cfg_rx.get('bank442_overrides', {}).items()}
                dex_ov_450_rx = {int(k): str(v) for k, v in dex_cfg_rx.get('bank450_overrides', {}).items()}
                dex_ov_451_rx: dict[int, str] = {}
                dex_ov_471_rx: dict[int, str] = {}
                for _mrec in dex_cfg_rx.get('megas', {}).values():
                    _mi = int(_mrec['bank442_idx'])
                    _mega_rom_species = int(_mrec['rom_sid'])
                    _mform = int(_mrec['form'])
                    _fp = struct.unpack_from('<H', n016_exp.files[_mega_rom_species], 0x1C)[0]
                    _dm, _hg = struct.unpack_from('<HH', n016_exp.files[_fp + _mform - 1], 0x24)
                    _in = int(round(_dm * 3.93700787))
                    dex_ov_451_rx[_mi] = f"{_in // 12}'{_in % 12:02d}\""
                    dex_ov_471_rx[_mi] = f'{round(_hg * 0.220462262, 1):.1f} lbs.'
                base_442 = patch_gen5_text_table(bytes(n002_col.files[442]), POKEDEX_TRUNCATED_ENTRY_FIXES)
                exp_442 = patch_gen5_dialogue_table(base_442, dex_ov_rx) if dex_ov_rx else base_442
                dex_ov_444 = {k: v for k, v in dex_ov_rx.items() if 1 <= k <= 493}
                exp_444 = patch_gen5_dialogue_table(bytes(n002_col.files[444]), dex_ov_444) if dex_ov_444 else bytes(n002_col.files[444])
                exp_450 = patch_gen5_dialogue_table(bytes(n002_col.files[450]), dex_ov_450_rx) if dex_ov_450_rx else bytes(n002_col.files[450])
                exp_451 = patch_gen5_dialogue_table(bytes(n002_col.files[451]), dex_ov_451_rx) if dex_ov_451_rx else bytes(n002_col.files[451])
                exp_471 = patch_gen5_dialogue_table(bytes(n002_col.files[471]), dex_ov_471_rx) if dex_ov_471_rx else bytes(n002_col.files[471])
                assert bytes(n_rx.files[442]) == exp_442, 'Vol. II a/0/0/2[442] curated Pokédex entries mismatch!'
                assert bytes(n_rx.files[444]) == exp_444, 'Vol. II a/0/0/2[444] curated Pokédex entries mismatch!'
                assert bytes(n_rx.files[450]) == exp_450, 'Vol. II a/0/0/2[450] Mega form names mismatch!'
                assert bytes(n_rx.files[451]) == exp_451, 'Vol. II a/0/0/2[451] Mega heights mismatch!'
                assert bytes(n_rx.files[471]) == exp_471, 'Vol. II a/0/0/2[471] Mega weights mismatch!'
                from tools.unwritten.gym_fields import battle_start_message_overrides as _gf_msgs_fn
                _gf_msgs_rx = _gf_msgs_fn()
                exp_19 = patch_gen5_dialogue_table(bytes(n002_def.files[19]), _gf_msgs_rx)
                assert bytes(n_rx.files[19]) == exp_19, 'Vol. II a/0/0/2[19] gym field battle-start banners mismatch!'
                _verify_gen5_forward_key(bytes(n_rx.files[19]), sorted(_gf_msgs_rx.keys()), 'Vol. II a/0/0/2[19]')
                if dex_ov_rx:
                    _verify_gen5_forward_key(bytes(n_rx.files[442]), sorted(dex_ov_rx.keys()), 'Vol. II a/0/0/2[442]')
                    _verify_gen5_forward_key(bytes(n_rx.files[444]), sorted(dex_ov_444.keys()), 'Vol. II a/0/0/2[444]')
                    if dex_ov_450_rx:
                        _verify_gen5_forward_key(bytes(n_rx.files[450]), sorted(dex_ov_450_rx.keys()), 'Vol. II a/0/0/2[450]')
                    if dex_ov_451_rx:
                        _verify_gen5_forward_key(bytes(n_rx.files[451]), sorted(dex_ov_451_rx.keys()), 'Vol. II a/0/0/2[451]')
                    if dex_ov_471_rx:
                        _verify_gen5_forward_key(bytes(n_rx.files[471]), sorted(dex_ov_471_rx.keys()), 'Vol. II a/0/0/2[471]')
                    from tools.unwritten.base_lib import species_ids_from_rom
                    _species_ids = species_ids_from_rom(lut_rx)
                    for _dn_s, _sp_rec in dex_cfg_rx.get('species', {}).items():
                        _dn = int(_dn_s)
                        _exp_idx = _dn if _dn <= 649 else (_species_ids.to_rom_species(_dn) + 23)
                        assert int(_sp_rec['bank442_idx']) == _exp_idx, (
                            f'Curated Pokédex bank442_idx mismatch for #{_dn} ({_sp_rec.get("species_name")}): '
                            f'got {_sp_rec["bank442_idx"]}, expected {_exp_idx}'
                        )
                    for _mk, _mrec in dex_cfg_rx.get('megas', {}).items():
                        _mi = int(_mrec['bank442_idx'])
                        assert 1271 <= _mi < 1271 + len(dex_cfg_rx.get('megas', {})), f'Bad Mega bank442_idx {_mi} for {_mk}'
                        assert str(_mi) in dex_cfg_rx.get('bank442_overrides', {}), f'Missing bank442 override for Mega {_mk}'
                        assert str(_mi) in dex_cfg_rx.get('bank450_overrides', {}), f'Missing bank450 override for Mega {_mk}'
            elif fn == 'a/0/0/3':
                for idx in range(len(n_rx.files)):
                    if bytes(n_rx.files[idx]) != bytes(n_ref.files[idx]):
                        rec = bytes(n_rx.files[idx])
                        sec_cnt, str_cnt, _, _, sec_off = struct.unpack_from('<HHIII', rec, 0)
                        s_old = struct.unpack_from('<HH', n_ref.files[idx], 0)
                        if idx == 479:
                            exp_hdr = (1, max(s_old[1], max(SELECT_MENU_TEXT_ENTRIES) + 1))
                        elif idx in (198, 315):
                            exp_hdr = (1, s_old[1] + 1)
                            _verify_gen5_forward_key(rec, [s_old[1]], f'a/0/0/3[{idx}]')
                        elif idx == 173:
                            exp_hdr = (1, max(s_old[1], max(WII_MENU_TEXT_ENTRIES) + 1))
                        else:
                            exp_hdr = s_old
                        assert (sec_cnt, str_cnt) == exp_hdr, f'Vol. II a/0/0/3[{idx}] text header mismatch'
                        assert sec_cnt == 1 and sec_off == 16 and sec_off + 4 <= len(rec), f'Vol. II a/0/0/3[{idx}] bad section offset {sec_off:#x}'
                        sec_size = struct.unpack_from('<I', rec, sec_off)[0]
                        assert sec_off + sec_size <= len(rec), f'Vol. II a/0/0/3[{idx}] section overflow'
                        for si in range(str_cnt):
                            soff, slen, _ = struct.unpack_from('<IHH', rec, sec_off + 4 + si * 8)
                            assert soff + slen * 2 <= sec_size, f'Vol. II a/0/0/3[{idx}][{si}] string bounds overflow'
                        decoded = decode_gen5_text(rec)
                        assert len(decoded) == str_cnt, f'Vol. II a/0/0/3[{idx}] decode count mismatch'
                        if idx in by_bank_rx:
                            _verify_gen5_forward_key(rec, list(by_bank_rx[idx].keys()), f'Vol. II a/0/0/3[{idx}]')
                    assert bytes(n_rx.files[idx]) == bytes(n003_exp.files[idx]), f'Vol. II a/0/0/3[{idx}] dialogue mismatch vs dialogue_hints.json!'
            elif fn == 'a/0/1/6':
                for idx, rec in enumerate(n_rx.files):
                    assert len(rec) >= 76, f'Vol. II a/0/1/6[{idx}] truncated ({len(rec)} B)'
                    if idx != 709:  # 709 is BB2's untouched Gen-6 boundary metadata table
                        assert rec[6] < 18 and rec[7] < 18, f'Vol. II a/0/1/6[{idx}] invalid personal types ({rec[6]}, {rec[7]})'
                    assert bytes(rec) == bytes(n016_exp.files[idx]), f'Vol. II a/0/1/6[{idx}] personal record mismatch!'
            elif fn == 'a/0/1/8':
                for idx, rec in enumerate(n_rx.files):
                    assert len(rec) <= 104 and len(rec) >= 4 and len(rec) % 4 == 0, f'Vol. II a/0/1/8[{idx}] invalid learnset length {len(rec)} B'
                    end_m, end_l = struct.unpack_from('<HH', rec, len(rec) - 4)
                    assert (end_m, end_l) == (0xFFFF, 0xFFFF), f'Vol. II a/0/1/8[{idx}] missing 0xFFFF terminator'
                    for off in range(0, len(rec) - 4, 4):
                        mid, lv = struct.unpack_from('<HH', rec, off)
                        assert 1 <= mid < max_move_id, f'Vol. II a/0/1/8[{idx}] invalid move ID {mid} (>= {max_move_id})'
                        assert lv <= 100, f'Vol. II a/0/1/8[{idx}] invalid level {lv}'
                    assert bytes(rec) == bytes(n018_exp.files[idx]), f'Vol. II a/0/1/8[{idx}] learnset mismatch!'
            elif fn == 'a/0/1/9':
                for idx, rec in enumerate(n_rx.files):
                    assert len(rec) % 6 == 0, f'Vol. II a/0/1/9[{idx}] non-6B evo table ({len(rec)} B)'
                    for off in range(0, len(rec), 6):
                        m, _p, tw = struct.unpack_from('<HHH', rec, off)
                        if m != 0:
                            assert tw != 0, f'Vol. II a/0/1/9[{idx}] active evo method {m} has zero target species'
                            base_t = tw & 0x7FF
                            assert 1 <= base_t <= 1085 and not (650 <= base_t <= 699), f'Vol. II a/0/1/9[{idx}] invalid evo target {tw:#x} (base={base_t})'
                    assert bytes(rec) == bytes(n019_exp.files[idx]), f'Vol. II a/0/1/9[{idx}] evolution table mismatch!'
            elif fn == 'a/0/2/1':
                for idx, rec in enumerate(n_rx.files):
                    assert len(rec) == 36, f'Vol. II a/0/2/1[{idx}] invalid move length {len(rec)} B'
                    if idx > 0:
                        assert rec[0] < 18, f'Vol. II a/0/2/1[{idx}] invalid move type {rec[0]}'
                        assert rec[2] <= 2, f'Vol. II a/0/2/1[{idx}] invalid move category {rec[2]}'
                    assert bytes(rec) == bytes(n021_exp.files[idx]), f'Vol. II a/0/2/1[{idx}] move record mismatch!'
                # Verify Vol. II Cut/Rock Smash & Rock Slide balance parity (runtime Vol. II cap layer marker is TR3D @ a/0/9/2[1329])
                assert n_rx.files[15][3] == 65 and n_rx.files[249][3] == 60, (
                    f'Vol. II HM balance mismatch in a/0/2/1: Cut={n_rx.files[15][3]} (need 65), Rock Smash={n_rx.files[249][3]} (need 60)'
                )
                assert n_ref.files[15][3] == 50 and n_ref.files[249][3] == 40, (
                    f'Base HM balance unexpected in a/0/2/1: Cut={n_ref.files[15][3]}, Rock Smash={n_ref.files[249][3]}'
                )
                assert n_rx.files[157][4] == 95 and n_rx.files[157][15] == 20, (
                    f'Rock Slide Champions parity mismatch: acc={n_rx.files[157][4]}, flinch={n_rx.files[157][15]}'
                )
            elif fn == 'a/0/2/4':
                for idx, rec in enumerate(n_rx.files):
                    assert bytes(rec) == bytes(n024_exp.files[idx]), f'Vol. II a/0/2/4[{idx}] item data/price mismatch!'
            elif fn == 'a/0/2/5':
                for idx in range(len(n_rx.files)):
                    if idx != TML1_FILE_IDX:
                        assert bytes(n_rx.files[idx]) == bytes(n_ref.files[idx]), f'Vol. II a/0/2/5[{idx}] unintended modification!'
                tml = bytes(n_rx.files[TML1_FILE_IDX])
                assert len(tml) == len(n025_def.files[TML1_FILE_IDX]) == 29884, f'Vol. II TML1 length {len(tml)} != 29884'
                magic, entries, stride = struct.unpack_from('<4sHH', tml, 0)
                assert magic == b'TML1' and entries == 1547 and stride == 194, f'Vol. II TML1 corrupt header {(magic, entries, stride)}'
                assert tml == bytes(exp_tml), f'Vol. II a/0/2/5[{TML1_FILE_IDX}] TML1 compiled bitfield does not match declared ext_tm_additions + Mega sync!'
            elif fn == 'a/0/6/5':
                for idx in range(len(n_rx.files)):
                    assert bytes(n_rx.files[idx]) == bytes(n065_exp.files[idx]), f'Vol. II a/0/6/5[{idx}] mismatch!'
                # Independent compiled-ROM Law 5f Mega Evolution parity checks across all 128 Megas
                mega_recs_cur = parse_mega_table(bytes(n_rx.files[MEGA_TABLE_FILE_IDX]), lut_rx)
                n018_rx_cur = ndspy.narc.NARC(r_enh.files[f_enh['a/0/1/8']])
                seen_mk = set()
                for mr in mega_recs_cur:
                    mk = (mr['rom_species'], mr['form'])
                    if mk in seen_mk:
                        continue
                    seen_mk.add(mk)
                    p0 = personal_index_for(n016_rx_cur, mr['rom_species'], int(mr.get('u0', 0)))
                    pf = personal_index_for(n016_rx_cur, mr['rom_species'], mr['form'])
                    b0_v = read_personal(bytes(n016_van_exp.files[p0]))
                    mf_v = read_personal(bytes(n016_van_exp.files[pf]))
                    b0_c = read_personal(bytes(n016_rx_cur.files[p0]))
                    mf_c = read_personal(bytes(n016_rx_cur.files[pf]))
                    exp_hp = max(1, min(255, b0_c['hp'] + (mf_v['hp'] - b0_v['hp'])))
                    assert mf_c['hp'] == exp_hp, f'Mega {lut_rx.species_names[mr["rom_species"]]} F{mr["form"]} HP {mf_c["hp"]} != expected {exp_hp}'
                    assert (mf_c['ability1'], mf_c['ability2'], mf_c['ability_hidden']) == (mr['ability_id'], mr['ability_id'], mr['ability_id']), (
                        f'Mega {lut_rx.species_names[mr["rom_species"]]} F{mr["form"]} a/0/1/6 abilities != a/0/6/5[{MEGA_TABLE_FILE_IDX}] ({mr["ability_id"]})'
                    )
                    assert bytes(n018_rx_cur.files[pf]) == bytes(n018_rx_cur.files[p0]), (
                        f'Mega {lut_rx.species_names[mr["rom_species"]]} F{mr["form"]} learnset out of sync with Form 0'
                    )
                    assert bytes(n016_rx_cur.files[pf])[0x28:0x35] == bytes(n016_rx_cur.files[p0])[0x28:0x35], (
                        f'Mega {lut_rx.species_names[mr["rom_species"]]} F{mr["form"]} TM01-95 bits out of sync with Form 0'
                    )
                assert len(seen_mk) == 128, f'Expected 128 unique Mega forms in a/0/6/5[{MEGA_TABLE_FILE_IDX}], found {len(seen_mk)}'
            elif fn == 'a/1/2/6':
                assert n_rx.files == actors.files, 'Vol. II field actor mismatch'
            elif fn == 'a/0/5/6':
                extended_056 = {1244, 856, 890, 1132, BLACKOUT_FOLLOWER_SCRIPT_IDX, *HEAL_FOLLOWER_RECALL_SCRIPT_IDXS}
                for idx in range(len(n_rx.files)):
                    if idx not in extended_056:
                        assert len(n_rx.files[idx]) == len(n_ref.files[idx]), f'Vol. II a/0/5/6[{idx}] script byte-length drift!'
                    assert bytes(n_rx.files[idx]) == bytes(n056_exp.files[idx]), f'Vol. II a/0/5/6[{idx}] overworld/reward script mismatch!'
                # Independent hardcoded byte check for Infinite Repel removal in Xtransceiver script a/0/5/6[1286]
                sc_repel = bytes(n_rx.files[1286])
                assert len(sc_repel) == 949, f'Vol. II a/0/5/6[1286] unexpected len {len(sc_repel)}'
                assert sc_repel[0x0304:0x0310] == bytes.fromhex('1E 00 1D 00 00 00 00 00 00 00 00 00'), (
                    f'Vol. II a/0/5/6[1286]@0x0304 Infinite Repel skip jump mismatch: {sc_repel[0x0304:0x0310].hex()}'
                )
                assert sc_repel[0x0391:0x0397] == bytes.fromhex('28 00 11 50 00 00'), (
                    f'Vol. II a/0/5/6[1286]@0x0391 Infinite Repel setter mismatch: {sc_repel[0x0391:0x0397].hex()}'
                )
            elif fn == 'a/1/6/3':
                assert len(n_rx.files) == 35, f'Vol. II a/1/6/3 trade count {len(n_rx.files)} != 35'
                for idx, rec in enumerate(n_rx.files):
                    assert len(rec) == 108, f'Vol. II a/1/6/3[{idx}] invalid length {len(rec)}'
                    u_tr = struct.unpack('<27I', rec)
                    assert u_tr[0] == idx, f'Vol. II a/1/6/3[{idx}] index mismatch {u_tr[0]}'
                    assert u_tr[11] not in (0, 6, 12, 18, 24, 255), f'Vol. II a/1/6/3[{idx}] neutral/random nature {u_tr[11]}'
                    assert all(15 <= v <= 31 for v in u_tr[4:10]), f'Vol. II a/1/6/3[{idx}] invalid IVs {u_tr[4:10]}'
                    assert u_tr[19] != 0, f'Vol. II a/1/6/3[{idx}] missing held item'
                    assert bytes(rec) == bytes(n163_exp.files[idx]), f'Vol. II a/1/6/3[{idx}] compiled trade mismatch vs trades_gifts.json!'
            elif fn == 'a/1/2/7':
                rate_off = {'grass': 0, 'dark_grass': 1, 'shimmering_grass': 2, 'surf': 3, 'rippling_surf': 4, 'super_rod': 5, 'rippling_rod': 6}
                for idx, rec in enumerate(n_rx.files):
                    assert len(rec) in (232, 928) or len(rec) == len(n_ref.files[idx]), f'Vol. II a/1/2/7[{idx}] invalid length {len(rec)}'
                    if len(rec) in (232, 928):
                        for s in range(len(rec) // 232):
                            b = s * 232
                            for mname, moff, cnt, _ in ENC_SLOTS:
                                if rec[b + rate_off[mname]] == 0:
                                    continue
                                for k in range(cnt):
                                    w, mn, mx = struct.unpack_from('<HBB', rec, b + moff + k * 4)
                                    sp = w & 0x7FF
                                    if sp != 0:
                                        assert 1 <= sp <= 1085 and not (650 <= sp <= 699), f'Vol. II a/1/2/7[{idx}] s={s} invalid species {sp}'
                                        ceiling = wild_level_ceiling(idx, encounter_splits.get(idx), mname)
                                        assert 1 <= mn <= mx <= ceiling, f'Vol. II a/1/2/7[{idx}] s={s} wild levels {mn}-{mx} exceed Law 9c Lore Cap Lv {ceiling}'
                    assert bytes(rec) == bytes(n127_exp.files[idx]), f'Vol. II a/1/2/7[{idx}] encounter table mismatch!'
            elif fn == 'a/2/9/6':
                n296_exp, hab_cnts = rebuild_pokedex_habitat_narc(n127_rx, n_ref)
                for hidx in range(58):
                    assert bytes(n_rx.files[hidx]) == bytes(n296_exp.files[hidx]), f'Vol. II Pokédex Habitat a/2/9/6[{hidx}] out of sync with a/1/2/7!'
                    assert hab_cnts[hidx] <= 30, f'Vol. II Pokédex Habitat a/2/9/6[{hidx}] exceeds 30 species ({hab_cnts[hidx]})'
                assert bytes(n_rx.files[58]) == expected_dxnv, (
                    'Vol. II a/2/9/6[58] (DXNV) binary mismatch!'
                )
                assert bytes(n_rx.files[59]) == expected_dxnp, (
                    'Vol. II a/2/9/6[59] (DXNP) binary mismatch!'
                )
                for extra_i in range(60, len(n_rx.files)):
                    assert bytes(n_rx.files[extra_i]) == bytes(n_ref.files[extra_i]), f'Vol. II a/2/9/6[{extra_i}] (VFLP/PLST) modified!'
            elif fn == 'a/1/7/6':
                n176_exp, _ = rebuild_pokedex_area_narc(n127_rx, n012_enh, n085_enh, n_ref)
                for fid_a in range(len(n_rx.files)):
                    assert len(n_rx.files[fid_a]) == 345, f'Vol. II Pokédex Area a/1/7/6[{fid_a}] bad len {len(n_rx.files[fid_a])}'
                    assert bytes(n_rx.files[fid_a]) == bytes(n176_exp.files[fid_a]), f'Vol. II Pokédex Area a/1/7/6[{fid_a}] out of sync with a/1/2/7!'
            elif fn == 'a/2/7/3':
                gr_cfg = load_vol2_json('hidden_grottos.json', {'grottos': []})
                gr_by_id = {int(g['grotto_id']): g for g in gr_cfg.get('grottos', [])}
                for gi in range(len(n_rx.files)):
                    rec_g = bytes(n_rx.files[gi])
                    assert len(rec_g) == 220, f'Vol. II Hidden Grotto a/2/7/3[{gi}] bad len {len(rec_g)}'
                    for ver_base in (0x00, 0x4E):
                        for t_idx in range(3):
                            off_g = ver_base + t_idx * 26
                            for k_g in range(4):
                                sp_g = struct.unpack_from('<H', rec_g, off_g + k_g * 2)[0]
                                mx_g = rec_g[off_g + 8 + k_g]
                                mn_g = rec_g[off_g + 12 + k_g]
                                if sp_g != 0:
                                    assert 1 <= mn_g <= mx_g <= 58, (
                                        f'Vol. II Hidden Grotto a/2/7/3[{gi}] tier {t_idx} slot {k_g} Lv {mn_g}-{mx_g} exceeds Law 9c Lore Cap Lv 58!'
                                    )
                    exp_g = patch_hidden_grotto(bytes(n_ref.files[gi]), gr_by_id[gi], lut_rx) if gi in gr_by_id else bytes(n_ref.files[gi])
                    assert rec_g == exp_g, f'Vol. II Hidden Grotto a/2/7/3[{gi}] mismatch!'
            elif fn == 'a/2/8/2':
                for idx, rec in enumerate(n_rx.files):
                    assert len(rec) % 2 == 0, f'Vol. II a/2/8/2[{idx}] odd mart byte length {len(rec)}'
                    assert bytes(rec) == bytes(n282_exp.files[idx]), f'Vol. II a/2/8/2[{idx}] mart inventory mismatch!'
            elif fn == 'a/2/8/3':
                n282_rx = ndspy.narc.NARC(r_enh.files[f_enh['a/2/8/2']])
                counts = n_rx.files[0]
                assert len(counts) == len(n_ref.files[0]), 'Vol. II a/2/8/3[0] length mismatch'
                for midx in range(min(len(counts), len(n282_rx.files))):
                    assert counts[midx] <= len(n282_rx.files[midx]) // 2, f'Vol. II a/2/8/3[0][{midx}] count {counts[midx]} > {len(n282_rx.files[midx])//2}'
                    if counts[midx] != n_ref.files[0][midx]:
                        assert counts[midx] == len(n282_rx.files[midx]) // 2, f'Vol. II modified mart {midx} count {counts[midx]} != {len(n282_rx.files[midx])//2}'
                assert bytes(counts) == bytes(n283_exp.files[0]), 'Vol. II a/2/8/3[0] mart counts mismatch!'
        # Cross-check ALL a/0/9/1 headers & a/0/9/2 party blobs (structural bounds + byte-exact match + 55 boss overrides!)
        n091_rx = ndspy.narc.NARC(r_enh.files[f_enh['a/0/9/1']])
        n092_rx = ndspy.narc.NARC(r_enh.files[f_enh['a/0/9/2']])
        n091_base = ndspy.narc.NARC(r_bb.files[f_bb['a/0/9/1']])
        n091_exp = ndspy.narc.NARC(r_bb.files[f_bb['a/0/9/1']])
        n092_exp = ndspy.narc.NARC(r_bb.files[f_bb['a/0/9/2']])
        all_tr_rx = {}
        for tfn in ('trainers_unova.json', 'trainers_johto.json', 'trainers_routes.json'):
            for t in load_vol2_json(tfn, {'trainers': []}).get('trainers', []):
                tid = int(t['id'])
                all_tr_rx[tid] = t
                hdr_e, party_e = encode_trainer(bytes(n091_exp.files[tid]), t, lut_rx, n016_exp)
                n091_exp.files[tid] = hdr_e
                n092_exp.files[tid] = party_e
        for band in load_vol2_json('trainer_polish.json', {'level_bands': []}).get('level_bands', []):
            tmin, tmax = int(band['min_level']), int(band['max_level'])
            for tid in band.get('trainer_ids', []):
                tid = int(tid)
                if tid in all_tr_rx or tid >= len(n091_exp.files) or len(n091_exp.files[tid]) < 4 or n091_exp.files[tid][3] == 0:
                    continue
                n092_exp.files[tid] = rescale_trainer_levels(bytes(n091_exp.files[tid]), bytes(n092_exp.files[tid]), tmin, tmax)
        _n012_exp = ndspy.narc.NARC(r_enh.files[f_enh['a/0/1/2']])
        sync_boss_trainer_overrides(n092_exp, bytes(r_enh.arm9), all_tr_rx, lut_rx, n016_exp, n021_exp, n091=n091_exp, n012=_n012_exp)
        assert len(n092_rx.files) == TR3D_FILE_IDX + 1 and bytes(n092_rx.files[TR3D_FILE_IDX]) == bytes(n092_exp.files[TR3D_FILE_IDX]), f'Vol. II Law 3 TR3D table a/0/9/2[{TR3D_FILE_IDX}] mismatch!'

        # Verify trainer reward dialogue tables (a/0/8/9, a/0/9/0, a/0/0/2[381]) byte-for-byte & live overworld completeness!
        n089_col = ndspy.narc.NARC(r_col.files[f_col['a/0/8/9']])
        n090_col = ndspy.narc.NARC(r_col.files[f_col['a/0/9/0']])
        base_381 = patch_gen5_text_table(bytes(n002_col.files[381]), deluxe_polish['a/0/0/2'][381])
        exp_089, exp_090, exp_381, exp_rew_tids = patch_trainer_reward_dialogue(
            bytes(n089_col.files[0]), bytes(n090_col.files[0]), base_381, n091_exp, lut_rx,
        )
        n089_rx = ndspy.narc.NARC(r_enh.files[f_enh['a/0/8/9']])
        n090_rx = ndspy.narc.NARC(r_enh.files[f_enh['a/0/9/0']])
        assert bytes(n089_rx.files[0]) == exp_089, 'Vol. II a/0/8/9[0] trainer dialogue table mismatch!'
        assert bytes(n090_rx.files[0]) == exp_090, 'Vol. II a/0/9/0[0] trainer dialogue offset table mismatch!'
        assert bytes(n002_enh.files[381]) == exp_381, 'Vol. II a/0/0/2[381] trainer dialogue text mismatch!'
        _orig_381_cnt = struct.unpack_from('<HH', bytes(n002_col.files[381]), 0)[1]
        _new_381_cnt = struct.unpack_from('<HH', bytes(n002_enh.files[381]), 0)[1]
        assert _new_381_cnt == len(exp_089) // 4 and len(exp_089) <= 0xFFFC
        _verify_gen5_forward_key(bytes(n002_enh.files[381]), list(range(_orig_381_cnt, _new_381_cnt)), 'Vol. II a/0/0/2[381]')
        _dec_381 = decode_gen5_text(bytes(n002_enh.files[381]))
        assert all(s.strip() for s in _dec_381), 'Vol. II a/0/0/2[381] contains an empty trainer dialogue line!'
        # Independently scan every overworld trainer (3000..6999 in a/1/2/6) to guarantee 0 blank post-battle boxes!
        _n126_rx = ndspy.narc.NARC(r_enh.files[f_enh['a/1/2/6']])
        _ow_s, _ow_d = set(), set()
        for _ev_raw in _n126_rx.files:
            if len(_ev_raw) < 8:
                continue
            _, _fc_e, _nc_e, _, _ = struct.unpack_from('<IBBBB', _ev_raw, 0)
            _ev_off = 8 + _fc_e * 20
            if _ev_off + _nc_e * 36 > len(_ev_raw):
                continue
            for _ni in range(_nc_e):
                _scr_e = struct.unpack_from('<H', _ev_raw, _ev_off + _ni * 36 + 10)[0]
                if 3000 <= _scr_e < 5000:
                    _ow_s.add(_scr_e - 3000)
                elif 5000 <= _scr_e < 7000:
                    _ow_d.add(_scr_e - 5000)
        for _tid_ow in sorted(_ow_s | _ow_d):
            if _tid_ow >= len(n091_rx.files) or len(n091_rx.files[_tid_ow]) < 20:
                continue
            _h_ow = n091_rx.files[_tid_ow]
            _off_ow = struct.unpack_from('<H', exp_090, _tid_ow * 2)[0]
            _mts_ow: dict[int, int] = {}
            _p_ow = _off_ow
            while _p_ow + 4 <= len(exp_089):
                _et_ow, _em_ow = struct.unpack_from('<HH', exp_089, _p_ow)
                if _et_ow != _tid_ow:
                    break
                _mts_ow[_em_ow] = _p_ow // 4
                _p_ow += 4
            _heal_ow = _h_ow[16] & 1
            _rew_ow = struct.unpack_from('<H', _h_ow, 18)[0]
            if _heal_ow:
                assert 13 in _mts_ow and 14 in _mts_ow, f'Healer tr_{_tid_ow} missing mt=13/14 in a/0/8/9!'
            elif _rew_ow:
                assert 15 in _mts_ow and 16 in _mts_ow, f'Reward tr_{_tid_ow} missing mt=15/16 in a/0/8/9!'
                # Verify mt=15 ends with [PAGE] (required before ActorMessageClose) and mt=16 does not
                from tools.unwritten.base_lib import _decrypt_gen5_entry_codes
                _c15 = _decrypt_gen5_entry_codes(exp_381, 16, _mts_ow[15])
                _c16 = _decrypt_gen5_entry_codes(exp_381, 16, _mts_ow[16])
                assert _c15[-4:] == [0xF000, 0xBE01, 0x0000, 0xFFFF], f'Reward tr_{_tid_ow} mt=15 missing trailing [PAGE]!'
                assert _c16[-4:] != [0xF000, 0xBE01, 0x0000, 0xFFFF], f'Reward tr_{_tid_ow} mt=16 has unexpected trailing [PAGE]!'
            elif _tid_ow in _ow_d:
                assert {3, 5, 7, 9} <= set(_mts_ow), f'Double tr_{_tid_ow} missing mt=3/5/7/9!'
            else:
                assert {0, 2} <= set(_mts_ow), f'Single tr_{_tid_ow} missing mt=0/2!'

        for tid in range(len(n091_rx.files)):
            h = n091_rx.files[tid]
            if len(h) >= 4 and h[3] > 0:
                fmt = h[0]
                btype = h[2]
                if tid < len(n091_base.files) and len(n091_base.files[tid]) >= 4:
                    base_btype = n091_base.files[tid][2]
                    if base_btype != 0:
                        assert btype == base_btype, f'Vol. II tr_{tid} altered Base BB2 battle format {base_btype} -> {btype}!'
                if btype == 1:
                    assert h[3] >= 2, f'Vol. II Double trainer tr_{tid} has only {h[3]} mons (min 2)!'
                elif btype in (2, 3):
                    assert h[3] >= 3, f'Vol. II Triple/Rotation trainer tr_{tid} has only {h[3]} mons (min 3)!'
                base_ai = struct.unpack_from('<I', n091_base.files[tid], 12)[0] if (tid < len(n091_base.files) and len(n091_base.files[tid]) >= 16) else 0
                if btype in (1, 2) or (base_ai & 0x80):
                    ai_val = struct.unpack_from('<I', h, 12)[0]
                    assert (ai_val & 0x80) != 0, f'Vol. II Multi/Double/Triple trainer tr_{tid} missing 0x80 AI flag ({ai_val:#x})!'
            assert bytes(h) == bytes(n091_exp.files[tid]), f'Vol. II trainer header a/0/9/1[{tid}] mismatch!'
            if len(h) >= 4 and h[3] > 0:
                fmt = h[0]
                rec_sz = {0: 8, 1: 16, 2: 10, 3: 18}.get(fmt)
                assert rec_sz is not None, f'Vol. II tr_{tid} invalid format flag {fmt}'
                pblob = bytes(n092_rx.files[tid])
                assert len(pblob) >= h[3] * rec_sz, f'Vol. II tr_{tid} truncated party blob'
                for k in range(h[3]):
                    off = k * rec_sz
                    lv = struct.unpack_from('<H', pblob, off + 2)[0]
                    sp = struct.unpack_from('<H', pblob, off + 4)[0]
                    assert 1 <= lv <= 100, f'Vol. II tr_{tid} slot {k} invalid level {lv}'
                    assert 1 <= sp <= 1085 and not (650 <= sp <= 699), f'Vol. II tr_{tid} slot {k} invalid species ID {sp}'
                    if fmt in (1, 3):
                        mv_off = off + (10 if fmt == 3 else 8)
                        for m_i in range(4):
                            mid = struct.unpack_from('<H', pblob, mv_off + m_i * 2)[0]
                            assert mid < max_move_id, f'Vol. II tr_{tid} slot {k} invalid move ID {mid}'
            assert bytes(n092_rx.files[tid]) == bytes(n092_exp.files[tid]), f'Vol. II trainer party a/0/9/2[{tid}] mismatch!'

        boss_tbl = read_boss_override_table(bytes(r_enh.arm9))
        assert len(boss_tbl) == AL4_BOSS_TR_NUM, f'Unexpected boss override table length {len(boss_tbl)}'
        for b_idx, (btid, max_slots) in enumerate(boss_tbl):
            ovr = bytes(n092_rx.files[1272 + b_idx])
            assert len(ovr) >= max_slots * 16 and len(ovr) % 16 == 0, f'Vol. II boss override a/0/9/2[{1272+b_idx}] bad len {len(ovr)}'
            for k in range(len(ovr) // 16):
                e = ovr[k * 16 : (k + 1) * 16]
                if e[0] == 0:
                    continue
                assert e[1] < 25, f'Vol. II boss tr_{btid} slot {k} invalid nature {e[1]}'
                assert all(v <= 31 or v == 0xFF for v in e[2:8]), f'Vol. II boss tr_{btid} slot {k} invalid IVs {list(e[2:8])}'
                assert sum(e[8:14]) <= 510 and all(v <= 252 for v in e[8:14]), f'Vol. II boss tr_{btid} slot {k} invalid EVs {list(e[8:14])}'
            assert ovr == bytes(n092_exp.files[1272 + b_idx]), f'Vol. II boss override a/0/9/2[{1272+b_idx}] (tr_{btid}) does not match expected Nature/IV/EV spread!'

        # Verify all 6 Battle Facility (Subway + PWT) NARCs byte-for-byte against Law 14 sanitization!
        for _fac_fn in BATTLE_FACILITY_NARCS:
            _nfac_exp = ndspy.narc.NARC(r_col.files[f_col[_fac_fn]])
            sanitize_battle_facility_narc(_nfac_exp, lut_rx, n016_exp, n018_exp, n021_exp, tm_bit_by_move=tm_bit_map_rx)
            _nfac_rx = ndspy.narc.NARC(r_enh.files[f_enh[_fac_fn]])
            assert len(_nfac_rx.files) == len(_nfac_exp.files), f'{_fac_fn} file count mismatch!'
            for _fi_idx in range(len(_nfac_exp.files)):
                assert bytes(_nfac_rx.files[_fi_idx]) == bytes(_nfac_exp.files[_fi_idx]), f'Vol. II {_fac_fn}[{_fi_idx}] mismatch!'

        # Verify a/1/2/4 Egg Moves byte-for-byte against Definitive + Vol. II egg_move_additions!
        n124_exp = ndspy.narc.NARC(r_def.files[f_def['a/1/2/4']])
        patch_egg_moves(n124_exp, load_vol2_json('balance_learnsets.json', {}).get('egg_move_additions', []), lut_rx)
        n124_rx = ndspy.narc.NARC(r_enh.files[f_enh['a/1/2/4']])
        assert len(n124_rx.files) == len(n124_exp.files), 'a/1/2/4 file count mismatch!'
        for _ei in range(len(n124_exp.files)):
            assert bytes(n124_rx.files[_ei]) == bytes(n124_exp.files[_ei]), f'Vol. II a/1/2/4[{_ei}] mismatch!'

        # Verify a/0/1/2 native B2W2 Challenge Mode zone level offsets (byte 35 >> 5) byte-for-byte & 0 Unova +5 leaks!
        n012_exp = ndspy.narc.NARC(r_col.files[f_col['a/0/1/2']])
        normalize_postgame_challenge_offsets(n012_exp)
        _zd_narc = ndspy.narc.NARC(r_enh.files[f_enh['a/0/1/2']])
        assert bytes(_zd_narc.files[0]) == bytes(n012_exp.files[0]), 'Vol. II a/0/1/2 ZoneData normalization mismatch!'
        _zd_raw = bytes(_zd_narc.files[0])
        _unova_plus5 = [z for z in range(min(640, len(_zd_raw) // 48)) if (_zd_raw[z * 48 + 35] >> 5) == 5]
        assert not _unova_plus5, f'Unova postgame zones still at +5 Challenge offset: {_unova_plus5[:10]}'
        _expected_zone_offsets = {
            489: 1, 502: 1, 488: 2, 63: 2, 97: 3, 108: 3, 121: 4, 473: 4,   # Unova Gyms 1..8 (+1/+1/+2/+2/+3/+3/+4/+4)
            555: 4, 604: 4, 140: 4, 144: 4,                                 # Plasma Frigate, Giant Chasm, Unova E4 & Iris (+4)
            1087: 4, 1076: 4, 1098: 4, 1111: 4, 1126: 4, 1164: 4, 1146: 4, 1172: 4, # All 8 Johto Gyms (+4)
            1194: 4, 1199: 4, 1203: 4, 618: 4,                              # Radio Tower, Johto E4/Lance, Mt. Silver Red (+4)
        }
        for _zid_c, _exp_off in _expected_zone_offsets.items():
            _got_off = _zd_raw[_zid_c * 48 + 35] >> 5
            assert _got_off == _exp_off, f'Zone {_zid_c} native Challenge offset {_got_off} != expected +{_exp_off} (active Challenge bonus above shared cap)!'

        # Verify compiled Opelucid Mart (a/2/8/2[14]) includes Ability Patch & Choice items (prevents silent replace_items+add_items drop!)
        _n282_rx = ndspy.narc.NARC(r_enh.files[f_enh['a/2/8/2']])
        _m14_items = {struct.unpack_from('<H', _n282_rx.files[14], j * 2)[0] for j in range(len(_n282_rx.files[14]) // 2)}
        for _req_m14 in ('Ability Patch', 'Choice Band', 'Choice Specs', 'Choice Scarf'):
            assert lut_rx.item_id(_req_m14) in _m14_items, f'Opelucid Mart a/2/8/2[14] missing {_req_m14}!'

        # Verify compiled cosmetic/mid-battle alt forms (Cramorant f1/f2, Flabébé line, Mimikyu f1, etc.) mirror Form 0 learnsets
        from tools.unwritten.base_lib import EXACT_MIRROR_COSMETIC_FORMS as _COSMETIC_FORMS_V
        _n018_cos_v = ndspy.narc.NARC(r_enh.files[f_enh['a/0/1/8']])
        for _csp_nm, _cfm in sorted(_COSMETIC_FORMS_V):
            _cosmetic_rom_species = lut_rx.rom_species(_csp_nm)
            _cosmetic_personal_index = personal_index_for(n016_exp, _cosmetic_rom_species, _cfm)
            assert bytes(_n018_cos_v.files[_cosmetic_personal_index]) == bytes(_n018_cos_v.files[_cosmetic_rom_species]), (
                f'Cosmetic/battle alt form {_csp_nm} f{_cfm} (pid={_cosmetic_personal_index}) learnset desynced from Form 0!'
            )

        # Verify ALL 6 compiled Battle Facility NARCs have 0 antisynergistic natures & <=2 severe Atk/SpA mismatches
        from tools.unwritten.base_lib import norm_key as _norm_key_sub, BATTLE_FACILITY_NARCS as _FAC_NARCS_V
        _sub_exempt = {'bodypress', 'foulplay', 'knockoff', 'uturn', 'flipturn', 'voltswitch', 'rapidspin', 'fakeout', 'icywind', 'bulldoze', 'nightshade', 'seismictoss'}
        for _fac_narc in _FAC_NARCS_V:
            _nfac_rx = ndspy.narc.NARC(r_enh.files[f_enh[_fac_narc]])
            _sub_mis = []
            _sub_bad_nat = []
            for _si_sub, _sraw in enumerate(_nfac_rx.files):
                if len(_sraw) != 16:
                    continue
                _ssp, _sm1, _sm2, _sm3, _sm4, _sev, _snat, _sit, _sfm = struct.unpack('<HHHHHBBHH', _sraw)
                if not (0 < _ssp < len(n016_exp.files)):
                    continue
                _spr = read_personal(bytes(n016_exp.files[personal_index_for(n016_exp, _ssp, _sfm)]))
                _smvs = [m for m in (_sm1, _sm2, _sm3, _sm4) if 0 < m < len(n021_exp.files)]
                _ne_dmg = [n021_exp.files[m][2] for m in _smvs if n021_exp.files[m][2] in (1, 2) and n021_exp.files[m][3] > 0 and _norm_key_sub(lut_rx.move_names[m]) not in _sub_exempt]
                if set(_ne_dmg) == {1} and _snat in (5, 10, 15, 20):
                    _sub_bad_nat.append((_si_sub, lut_rx.species_names[_ssp], _snat))
                elif set(_ne_dmg) == {2} and _snat in (3, 8, 13, 23):
                    _sub_bad_nat.append((_si_sub, lut_rx.species_names[_ssp], _snat))
                if abs(_spr['atk'] - _spr['spa']) < 35:
                    continue
                _pref_c = 1 if _spr['atk'] > _spr['spa'] else 2
                _wrong_c = 2 if _pref_c == 1 else 1
                _snks = {_norm_key_sub(lut_rx.move_names[m]) for m in _smvs}
                _setup_w = ({'nastyplot', 'calmmind', 'quiverdance', 'tailglow'} if _wrong_c == 2
                            else ({'swordsdance', 'dragondance', 'bulkup', 'coil', 'bellydrum', 'shiftgear'}
                                  if abs(_spr['atk'] - _spr['spa']) >= 40
                                  else {'swordsdance', 'dragondance', 'bulkup', 'curse', 'coil', 'bellydrum', 'shiftgear'}))
                if len(_ne_dmg) >= 1 and all(c == _wrong_c for c in _ne_dmg) and not (_snks & _setup_w):
                    _sub_mis.append((_si_sub, lut_rx.species_names[_ssp]))
            assert not _sub_bad_nat, f'Compiled facility {_fac_narc} has {len(_sub_bad_nat)} antisynergistic natures: {_sub_bad_nat[:8]}'
            assert not _sub_mis, f'Compiled facility {_fac_narc} still has {len(_sub_mis)} severe Atk/SpA mismatches: {_sub_mis[:8]}'

        print(f'[PASS] All {len(vol2_all_narcs)} Vol. II NARCs verified byte-for-byte & structurally bounded (0 corruptions across personal, moves, learnsets, egg moves, evos, TML1, scripts, dialogue, encounters, grottos, marts, trainers, {len(boss_tbl)} boss overrides, {len(_expected_zone_offsets)}/{len(_expected_zone_offsets)} Challenge zone offsets + 0 Unova +5 leaks, Pokédex Habitats & Areas, and 6 Battle Facility NARCs)!')

    # Verify Pokédex Strategy Guide live data invariants (Egg-form table, Mega SCN1 table, Mew 206 TMs/HMs)
    dexnav_egg_tbl = bytes(n296_col.files[58][0x1474 : 0x1474 + 50 * 6])
    assert dexnav_egg_tbl in pokedex_ext, 'Pokédex kEggFormTable does not match Collection a/2/9/6[58]+0x1474!'
    n065_enh = ndspy.narc.NARC(r_enh.files[f_enh['a/0/6/5']])
    raw_mega = bytes(n065_enh.files[1017])
    assert raw_mega[:4] == b'SCN1' and len(raw_mega) >= 8586, f'Unexpected Mega table a/0/6/5[1017] ({len(raw_mega)} B)'
    # Verify Mew (species=151) total TM/HM count (101 std + 105 ext = 206) and HM07 compatibility
    n016_check = ndspy.narc.NARC(r_enh.files[f_enh['a/0/1/6']])
    mew_bits = n016_check.files[151][0x28 : 0x28 + 13]
    mew_std = sum(1 for b in range(101) if (mew_bits[b >> 3] >> (b & 7)) & 1)
    n025_check = ndspy.narc.NARC(r_enh.files[f_enh['a/0/2/5']])
    tml_raw = bytes(n025_check.files[1687])
    assert tml_raw[:4] == b'TML1'
    tml_entries, tml_stride = struct.unpack_from('<HH', tml_raw, 4)
    assert 151 < tml_entries and (151 >> 3) < tml_stride
    # Verify Mew (species=151) learns all 101 standard TMs/HMs + extended TMs (Vol. I: TM96-194 + HM07 = 100; Vol. II: TM96-199 + HM07 = 105)!
    mew_ext_tids = (list(range(101, 205)) if with_unwritten_base else list(range(101, 200))) + [254]
    exp_mew_ext = 105 if with_unwritten_base else 100
    mew_ext = sum(1 for tid in mew_ext_tids if (tml_raw[8 + (tid - 101) * tml_stride + (151 >> 3)] >> (151 & 7)) & 1)
    mew_hm7 = (tml_raw[8 + (254 - 101) * tml_stride + (151 >> 3)] >> (151 & 7)) & 1
    assert mew_std == 101 and mew_ext == exp_mew_ext and mew_hm7 == 1, (
        f'Unexpected Mew TM/HM compat: std={mew_std} ext={mew_ext} (expected {exp_mew_ext}) hm7={mew_hm7}'
    )
    print(f'[PASS] Pokédex live data invariants verified (50-entry Egg-form table matches a/2/9/6[58], SCN1 Mega table valid, Mew {mew_std}+{mew_ext}={mew_std+mew_ext} TMs/HMs <= MAX_TM_MOVES=224)!')

    assert bytes(r_enh.files[f_enh['a/2/4/7']]) == build_ost_pwt(ost_c, bytes(r_bb.files[f_bb['a/2/4/7']]))
    sdat_enh = bytes(r_enh.files[f_enh['swan_sound_data.sdat']])
    exp_sdat = build_ost_sdat(bytes(r_bb.files[f_bb['swan_sound_data.sdat']]), ost_c, quiet=True)
    assert hashlib.sha256(sdat_enh).hexdigest() == hashlib.sha256(exp_sdat).hexdigest()
    # Verify every non-zero Jukebox catalog track in shared/jukebox_catalog.h resolves to a live SDAT entry
    import re as _re_jb
    _jb_hdr = open('shared/jukebox_catalog.h', encoding='utf-8').read()
    _jb_arr = _re_jb.search(r'kBb2JukeboxTrackIds\[.*?\]\s*=\s*\{(.*?)\};', _jb_hdr, _re_jb.S)
    assert _jb_arr, 'shared/jukebox_catalog.h missing kBb2JukeboxTrackIds!'
    _jb_ids = [int(x, 16) for x in _re_jb.findall(r'0x[0-9A-Fa-f]+', _jb_arr.group(1))]
    _info_off = struct.unpack_from('<I', sdat_enh, 0x18)[0]
    _seq_tbl = _info_off + struct.unpack_from('<I', sdat_enh, _info_off + 8)[0]
    _seq_cnt, _gap_start, _gap_size = struct.unpack_from('<IHH', sdat_enh, _seq_tbl)
    _dead_jb = []
    for _jbi, _jbs in enumerate(_jb_ids):
        if _jbs == 0:
            continue
        _si = _jbs - _gap_size if _jbs >= _gap_start else _jbs
        if _jbs >= _seq_cnt or (_jbs >= _gap_start and _si < _gap_start):
            _dead_jb.append((_jbi, hex(_jbs)))
            continue
        _fid = struct.unpack_from('<I', sdat_enh, _seq_tbl + 8 + _si * 12)[0] & 0xFFFFFF
        if _fid == 0xFFFFFF:
            _dead_jb.append((_jbi, hex(_jbs)))
    assert not _dead_jb, f'Jukebox catalog contains dead/NULL SDAT track IDs: {_dead_jb}'
    print(f'[PASS] Jukebox SDAT integrity: all {len(_jb_ids) - 1} non-default catalog tracks resolve to live SSEQ/STRM entries!')
    print(f'[PASS] NitroFS integrity: ONLY {len(changed_vs_col)} expected files modified (Definitive moves/TMs, backgrounds, AI, OST verified; 0 non-move Definitive leaks; all {len(f_enh) - len(changed_vs_col)} other Collection files 100% intact!)')
    print('\nALL VERIFICATION CHECKS PASSED!')


if __name__ == '__main__':
    main()
