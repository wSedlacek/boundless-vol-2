"""Install Definitive Edition v1.1.0.5 Moves, TMs (TM195-TM199), Learnsets, Egg Moves & TM Compatibility for Vol. II only.

Vol. I preserves Base Boundless Black 2 v1.1.0 moves (758), TMs (TM01-TM194), learnsets,
egg moves, TM compatibility, move animations, and PokéMarts verbatim, reserving a zero-filled
AL[8] slot at DEF_MOVES_BASE. Vol. II populates that AL[8] slot, applies the AL[4]/AL[5]/OV 167
move-handler hooks, and merges the Definitive move/TM/learnset/egg-move NARC base before
compiling data/unwritten/base/*.json on top.
"""
from __future__ import annotations

import os
import struct
import ndspy.narc
import ndspy.rom

from tools.nds.build_patch import (
    apply_bps_patch,
    blz_decompress,
    build_definitive_moves_al8,
    decode_thumb_bl,
    encode_thumb_bl,
    extract_autoloads,
    fix_definitive_learnsets,
    merge_tm_compat_union,
    MOVE_DESC_TYPO_UPDATES,
    patch_gen5_text_table,
    patch_missing_battle_move_strings,
    remap_def_move_addr,
)
from tools.nds.patch_features import (
    DEF_002_MOVE_INDICES,
    DEF_024_TM_INDICES,
    DEF_BASE_ROM_PATH,
    DEF_BPS_PATH,
    DEF_CUSTOM_RAM_HI,
    DEF_CUSTOM_RAM_LO,
    DEF_EXPECTED_ROM_SHA256,
    DEF_MOVES_BASE,
    DEF_MOVES_BSS_SIZE,
    DEF_MOVES_TOTAL_SIZE,
    OW_AL4_HOOK_ADDR,
)
from tools.workspace import find_boundless_black2


def load_clean_and_definitive_roms() -> tuple[ndspy.rom.NintendoDSRom, ndspy.rom.NintendoDSRom]:
    """Load clean BB2 v1.1.0 and ensure Definitive Edition v1.1.0.5 base ROM exists."""
    bb2_path = find_boundless_black2()
    assert bb2_path is not None, 'Missing roms/boundless_black2.nds. Run `make base-roms` first.'
    bb2_str = str(bb2_path)
    if not os.path.isfile(DEF_BASE_ROM_PATH):
        os.makedirs(os.path.dirname(DEF_BASE_ROM_PATH), exist_ok=True)
        apply_bps_patch(bb2_str, DEF_BPS_PATH, DEF_BASE_ROM_PATH, DEF_EXPECTED_ROM_SHA256)
    return (
        ndspy.rom.NintendoDSRom.fromFile(bb2_str),
        ndspy.rom.NintendoDSRom.fromFile(DEF_BASE_ROM_PATH),
    )


def apply_definitive_moves_narcs(
    rom: ndspy.rom.NintendoDSRom,
    rom_clean: ndspy.rom.NintendoDSRom | None = None,
    rom_def: ndspy.rom.NintendoDSRom | None = None,
    *,
    quiet: bool = False,
) -> None:
    """Merge Definitive Edition v1.1.0.5 moves, TM195-199, learnsets, egg moves, animations & TM compat onto a Vol. I ROM."""
    if rom_clean is None or rom_def is None:
        rom_clean, rom_def = load_clean_and_definitive_roms()

    # 1. a/0/0/2: Definitive battle move strings [17, 19], TM120-125/195-199 [63, 64], Move descs/names [402, 403],
    #    missing battle move-use triplets [16], and move desc typo fix [402].
    fid_002 = rom.filenames.idOf('a/0/0/2')
    fid_002_def = rom_def.filenames.idOf('a/0/0/2')
    n002 = ndspy.narc.NARC(rom.files[fid_002])
    n002_def = ndspy.narc.NARC(rom_def.files[fid_002_def])
    for idx in DEF_002_MOVE_INDICES:
        n002.files[idx] = bytes(n002_def.files[idx])
    n002.files[16], battle_str_added = patch_missing_battle_move_strings(
        bytes(n002.files[16]), bytes(n002.files[403])
    )
    n002.files[402] = patch_gen5_text_table(bytes(n002.files[402]), MOVE_DESC_TYPO_UPDATES)
    rom.files[fid_002] = n002.save()
    if not quiet:
        print(
            f'  Merged Vol. II Definitive a/0/0/2: {battle_str_added} move-use triplets [16] + '
            f'moves/TM text {list(DEF_002_MOVE_INDICES)}'
        )

    # 2. a/0/1/6: Bitwise-OR Definitive TM01-TM95/HM01-HM06 bits with BB2 v1.1.0
    fid_016 = rom.filenames.idOf('a/0/1/6')
    n016_clean = ndspy.narc.NARC(rom_clean.files[rom_clean.filenames.idOf('a/0/1/6')])
    n016_def = ndspy.narc.NARC(rom_def.files[rom_def.filenames.idOf('a/0/1/6')])
    rom.files[fid_016], tm_compat_changed, tm_compat_restored = merge_tm_compat_union(n016_clean, n016_def)
    if not quiet:
        print(
            f'  Merged Vol. II Definitive a/0/1/6: {tm_compat_changed} species TM bitfields updated '
            f'({tm_compat_restored} restored BB2 TM bits via OR union, bytes 40..52 only)'
        )

    # 3. a/0/1/8: Definitive learnsets with 10 deduped entries restoring canonical moves
    fid_018 = rom.filenames.idOf('a/0/1/8')
    rom.files[fid_018], ls_fixed_sp, ls_fixed_mv = fix_definitive_learnsets(
        ndspy.narc.NARC(rom_def.files[rom_def.filenames.idOf('a/0/1/8')])
    )
    if not quiet:
        print(
            f'  Merged Vol. II Definitive a/0/1/8: 1,193 updated learnsets '
            f'({ls_fixed_mv} wiped iconic/Cosplay moves restored across {ls_fixed_sp} deduped entries)'
        )

    # 4. a/0/2/1 (moves) & a/1/2/4 (egg moves)
    for fn, desc in (
        ('a/0/2/1', '63 extra moves / 143 added-or-updated move records'),
        ('a/1/2/4', '729 updated egg-move lists'),
    ):
        fid = rom.filenames.idOf(fn)
        rom.files[fid] = rom_def.files[rom_def.filenames.idOf(fn)]
        if not quiet:
            print(f'  Merged Vol. II Definitive {fn}: {desc}')

    # 5. a/0/2/4: TM195-199 item records
    fid_024 = rom.filenames.idOf('a/0/2/4')
    n024 = ndspy.narc.NARC(rom.files[fid_024])
    n024_def = ndspy.narc.NARC(rom_def.files[rom_def.filenames.idOf('a/0/2/4')])
    for idx in DEF_024_TM_INDICES:
        n024.files[idx] = bytes(n024_def.files[idx])
    rom.files[fid_024] = n024.save()

    # 6. Surgical per-entry NARC merges for TML1, move animations, and Shopping Mall Nine TM marts
    for fn, idx, desc in (
        ('a/0/2/5', 1687, 'extended TM96-TM199 compatibility table (TML1)'),
        ('a/0/6/5', 1016, 'move animation table (SCN1 primary)'),
        ('a/0/6/5', 1018, 'move animation table (SCN1 secondary)'),
        ('a/2/8/2', 26,   'Shopping Mall Nine upstairs TM mart (TM159-160, 164-167)'),
        ('a/2/8/2', 103,  'Shopping Mall Nine TM mart (TM180, TM195-199)'),
        ('a/2/8/3', 0,    'Shopping Mall Nine mart entry counts'),
    ):
        fid = rom.filenames.idOf(fn)
        n_dst = ndspy.narc.NARC(rom.files[fid])
        n_def = ndspy.narc.NARC(rom_def.files[rom_def.filenames.idOf(fn)])
        n_dst.files[idx] = bytes(n_def.files[idx])
        rom.files[fid] = n_dst.save()
        if not quiet:
            print(f'  Merged Vol. II Definitive {fn}[{idx}]: {desc}')


def install_definitive_moves_code(
    rom: ndspy.rom.NintendoDSRom,
    rom_clean: ndspy.rom.NintendoDSRom | None = None,
    rom_def: ndspy.rom.NintendoDSRom | None = None,
    *,
    quiet: bool = False,
) -> None:
    """Install Definitive Edition v1.1.0.5 move-engine hooks into ARM9 AL[4]/AL[5]/AL[8] and OV 167 for Vol. II."""
    if rom_clean is None or rom_def is None:
        rom_clean, rom_def = load_clean_and_definitive_roms()

    base_ram = rom.arm9RamAddress
    raw_clean_a9 = bytes(rom_clean.arm9)
    clean_mp_off = raw_clean_a9.find(b'\x21\x06\xc0\xde\xde\xc0\x06\x21') - 0x1C
    a9_clean = blz_decompress(raw_clean_a9) if struct.unpack_from('<I', raw_clean_a9, clean_mp_off + 20)[0] else raw_clean_a9
    raw_def_a9 = bytes(rom_def.arm9)
    def_mp_off = raw_def_a9.find(b'\x21\x06\xc0\xde\xde\xc0\x06\x21') - 0x1C
    a9_def = blz_decompress(raw_def_a9) if struct.unpack_from('<I', raw_def_a9, def_mp_off + 20)[0] else raw_def_a9

    _, fields_vol1, segs_vol1 = extract_autoloads(bytes(rom.arm9), base_ram)
    _, _, segs_clean = extract_autoloads(a9_clean, rom_clean.arm9RamAddress)
    _, _, segs_def = extract_autoloads(a9_def, rom_def.arm9RamAddress)

    # Locate exact byte offsets of each autoload segment inside rom.arm9
    seg_offsets: list[int] = []
    pos = fields_vol1[2] - base_ram
    for _, data, _, _ in segs_vol1:
        seg_offsets.append(pos)
        pos += len(data)

    arm9 = bytearray(rom.arm9)

    # 1. AL[4]: Merge Definitive moves/TM96-199 in-place diff (14 remapped pointers, skipping OW hook)
    al4_addr = segs_vol1[4][0]
    al4_vol1 = bytearray(segs_vol1[4][1])
    al4_clean = segs_clean[4][1]
    al4_def = segs_def[4][1]
    assert al4_addr == segs_clean[4][0] == segs_def[4][0]
    ow_skip_lo = OW_AL4_HOOK_ADDR - al4_addr
    ow_skip_hi = ow_skip_lo + 4
    def_al4_bytes = 0
    def_al4_touched_words: set[int] = set()
    for i in range(len(al4_clean)):
        if ow_skip_lo <= i < ow_skip_hi:
            continue
        if al4_def[i] != al4_clean[i]:
            assert al4_vol1[i] == al4_clean[i], (
                f'AL[4] conflict between Vol. I and Definitive Moves at {al4_addr + i:#010x}!'
            )
            al4_vol1[i] = al4_def[i]
            def_al4_bytes += 1
            def_al4_touched_words.add(i & ~3)
    def_al4_ptrs = 0
    for woff in sorted(def_al4_touched_words):
        if woff + 4 <= len(al4_clean):
            v = struct.unpack_from('<I', al4_vol1, woff)[0]
            a = v & ~1
            if DEF_CUSTOM_RAM_LO <= a < DEF_CUSTOM_RAM_HI:
                struct.pack_into('<I', al4_vol1, woff, remap_def_move_addr(a, def_moves_base=DEF_MOVES_BASE) | (v & 1))
                def_al4_ptrs += 1
    assert def_al4_ptrs == 14, f'Expected 14 remapped AL[4] pointers for Definitive moves/TMs, got {def_al4_ptrs}'
    arm9[seg_offsets[4] : seg_offsets[4] + len(al4_vol1)] = al4_vol1

    # 2. AL[5] (ITCM): Merge Definitive moves in-place diff (5 ptrs, 2 BLs)
    al5_addr = segs_vol1[5][0]
    al5_vol1 = bytearray(segs_vol1[5][1])
    al5_clean = segs_clean[5][1]
    al5_def = segs_def[5][1]
    assert al5_addr == 0x01FF93A0 == segs_clean[5][0] == segs_def[5][0]
    assert len(al5_clean) == len(al5_vol1) == len(al5_def) == 0x6C28
    def_al5_bytes = 0
    def_al5_touched: set[int] = set()
    for i in range(len(al5_clean)):
        if al5_def[i] != al5_clean[i]:
            assert al5_vol1[i] == al5_clean[i], (
                f'AL[5] conflict between Vol. I and Definitive Moves at {al5_addr + i:#010x}!'
            )
            al5_vol1[i] = al5_def[i]
            def_al5_bytes += 1
            def_al5_touched.add(i)
    def_al5_ptrs = 0
    for woff in sorted({i & ~3 for i in def_al5_touched}):
        if woff + 4 <= len(al5_clean):
            v = struct.unpack_from('<I', al5_vol1, woff)[0]
            a = v & ~1
            if DEF_CUSTOM_RAM_LO <= a < DEF_CUSTOM_RAM_HI:
                struct.pack_into('<I', al5_vol1, woff, remap_def_move_addr(a, def_moves_base=DEF_MOVES_BASE) | (v & 1))
                def_al5_ptrs += 1
    def_al5_bls = 0
    for hoff in sorted({i & ~1 for i in def_al5_touched}):
        if hoff + 4 <= len(al5_clean):
            h1, h2 = struct.unpack_from('<HH', al5_def, hoff)
            if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
                old_t = decode_thumb_bl(al5_addr + hoff, bytes(al5_def[hoff : hoff + 4]))
                if DEF_CUSTOM_RAM_LO <= old_t < DEF_CUSTOM_RAM_HI:
                    new_t = remap_def_move_addr(old_t, def_moves_base=DEF_MOVES_BASE)
                    al5_vol1[hoff : hoff + 4] = encode_thumb_bl(al5_addr + hoff, new_t)
                    assert decode_thumb_bl(al5_addr + hoff, bytes(al5_vol1[hoff : hoff + 4])) == new_t
                    def_al5_bls += 1
    assert def_al5_ptrs == 5 and def_al5_bls == 2, (
        f'Expected 5 ptrs & 2 BLs in AL[5], got ptrs={def_al5_ptrs}, bls={def_al5_bls}'
    )
    arm9[seg_offsets[5] : seg_offsets[5] + len(al5_vol1)] = al5_vol1

    # 3. AL[8]: Populate reserved zero-filled DEF_MOVES_BASE slot
    al8_addr, al8_existing, _, al8_bss = segs_vol1[8]
    assert al8_addr == DEF_MOVES_BASE and len(al8_existing) == DEF_MOVES_TOTAL_SIZE and al8_bss == DEF_MOVES_BSS_SIZE
    assert not any(al8_existing), 'Vol. II Definitive Moves AL[8] slot is already occupied in the supplied Vol. I ROM!'
    def_moves_image = build_definitive_moves_al8(segs_def, def_moves_base=DEF_MOVES_BASE)
    assert len(def_moves_image) == DEF_MOVES_TOTAL_SIZE
    arm9[seg_offsets[8] : seg_offsets[8] + DEF_MOVES_TOTAL_SIZE] = def_moves_image
    rom.arm9 = bytes(arm9)

    # 4. OV 167: Merge Definitive battle move-handler diff (19 remapped Thumb BLs, 0 conflicts)
    off = 167 * 32
    _, ram_addr, size, _, _, _, fid_v, cf_v = struct.unpack_from('<8I', rom.arm9OverlayTable, off)
    assert (cf_v >> 24) & 1 == 0, 'Vol. I OV 167 must already be decompressed'
    _, _, _, _, _, _, fid_c, cf_c = struct.unpack_from('<8I', rom_clean.arm9OverlayTable, off)
    _, _, _, _, _, _, fid_d, cf_d = struct.unpack_from('<8I', rom_def.arm9OverlayTable, off)
    raw_c = bytes(rom_clean.files[fid_c])
    raw_d = bytes(rom_def.files[fid_d])
    clean_ov167 = blz_decompress(raw_c) if ((cf_c >> 24) & 1) else raw_c
    def_ov167 = blz_decompress(raw_d) if ((cf_d >> 24) & 1) else raw_d
    data = bytearray(rom.files[fid_v])
    assert len(clean_ov167) == len(def_ov167) == len(data) == size

    def_ov167_bytes = 0
    touched_halfwords: set[int] = set()
    touched_words: set[int] = set()
    for i in range(len(clean_ov167)):
        if def_ov167[i] != clean_ov167[i]:
            assert data[i] == clean_ov167[i], (
                f'OV 167 conflict between Vol. I and Definitive Moves at {ram_addr + i:#010x}!'
            )
            data[i] = def_ov167[i]
            def_ov167_bytes += 1
            touched_halfwords.add(i & ~1)
            if i >= 2:
                touched_halfwords.add((i - 2) & ~1)
            touched_words.add(i & ~3)

    def_ov167_bls = 0
    for hoff in sorted(touched_halfwords):
        if hoff + 4 <= len(clean_ov167) and def_ov167[hoff : hoff + 4] != clean_ov167[hoff : hoff + 4]:
            h1, h2 = struct.unpack_from('<HH', def_ov167, hoff)
            if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
                old_t = decode_thumb_bl(ram_addr + hoff, def_ov167[hoff : hoff + 4])
                if DEF_CUSTOM_RAM_LO <= old_t < DEF_CUSTOM_RAM_HI:
                    new_t = remap_def_move_addr(old_t, def_moves_base=DEF_MOVES_BASE)
                    data[hoff : hoff + 4] = encode_thumb_bl(ram_addr + hoff, new_t)
                    assert decode_thumb_bl(ram_addr + hoff, bytes(data[hoff : hoff + 4])) == new_t
                    def_ov167_bls += 1
    for woff in sorted(touched_words):
        if woff + 4 <= len(clean_ov167) and def_ov167[woff : woff + 4] != clean_ov167[woff : woff + 4]:
            v = struct.unpack_from('<I', data, woff)[0] & ~1
            assert not (DEF_CUSTOM_RAM_LO <= v < DEF_CUSTOM_RAM_HI), (
                f'Unexpected unmapped OV 167 pointer to Definitive custom RAM at {ram_addr + woff:#010x} -> {v:#010x}'
            )
    assert def_ov167_bls == 19, f'Expected 19 remapped OV 167 BLs for Definitive moves, got {def_ov167_bls}'
    rom.files[fid_v] = bytes(data)

    if not quiet:
        print(
            f'  Installed Vol. II Definitive Moves engine: AL[8]={DEF_MOVES_TOTAL_SIZE} B @ {DEF_MOVES_BASE:#x}, '
            f'AL[4]={def_al4_bytes} B/{def_al4_ptrs} ptrs, AL[5]={def_al5_bytes} B/{def_al5_ptrs} ptrs/{def_al5_bls} BLs, '
            f'OV 167={def_ov167_bytes} B/{def_ov167_bls} BLs (0 conflicts)'
        )


def load_vol2_base_rom(base_rom_path: str, *, quiet: bool = True) -> ndspy.rom.NintendoDSRom:
    """Load a Vol. I ROM and apply the Definitive Edition moves/TMs/learnsets NARCs + code in memory for Vol. II tools."""
    rom = ndspy.rom.NintendoDSRom.fromFile(base_rom_path)
    rom_clean, rom_def = load_clean_and_definitive_roms()
    apply_definitive_moves_narcs(rom, rom_clean=rom_clean, rom_def=rom_def, quiet=quiet)
    install_definitive_moves_code(rom, rom_clean=rom_clean, rom_def=rom_def, quiet=quiet)
    return rom
