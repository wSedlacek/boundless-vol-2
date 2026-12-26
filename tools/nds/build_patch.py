#!/usr/bin/env python3
"""
Builds a Boundless Black 2 v1.1.0 ROM enhanced with Layer 1 Vol. I feature suites:
  1. Boundless Black 2 Extra Collection r30.1 (Speed 2x/3x/5x, Shiny Sparkle, DexNav touch/ORAS/cap/hunt,
     Battle Info type icons & catch rate, Static Re-roll, Fly to 15 Landmarks,
     Mom's Poké Ball Changer, Shiny Escape, built-in opt-in Nuzlocke Challenge)
  2. Boundless Black 2 Definitive Edition — Moves Only (63 extra unique moves / 64 filled slots over Base v1.1.0,
     bringing 758 -> 822 moves + battle handlers in OV 167/AL4/AL5/AL8, move animations, retained learnset &
     egg-move expansions, and TM195-TM199; excludes 3D backdrops, stylist, EV/IV editor, and overworld catching)
  3. Complete Trainers & Legendary OST Patch (V26) + In-Game Jukebox (AL[9], 242 tracks)
  4. Battle Scan (hold L/R when opening Pokémon/Summary in battle to inspect enemy teams)
  5. Native Battle Backgrounds (private local 3D backgrounds opt-in via LOCAL_3D_BGS=1)
  6. Boundless Enemy AI Policy hooks (native a/1/6/9 scripts + nds/payload/battle_ai*.c + shared/battle_ai_strategy.h)
  7. Overworld Encounters & Temperaments (ported & relocated cleanly from BB2 v1.0.9 Overworld Encounters BPS,
     chained cleanly with Boundless Collection r30.1's wild-battle/Nuzlocke hook @ 0x02234200)

All custom Layer 1 features are declared in `tools/nds/patch_features.py` with automatic
cross-feature byte-range conflict detection.
"""
import argparse
import base64
import hashlib
import json
import lzma
import os
import re
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path
import ndspy.rom
import ndspy.narc

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from tools.workspace import find_vanilla_black1
from tools.nds.patch_features import (
    OST_HTML_PATH, TRANSITIONS_V28_PATH, COL_XDELTA_PATH, COL_BASE_ROM_PATH,
    DEF_BPS_PATH, DEF_BASE_ROM_PATH, DEF_EXPECTED_ROM_SHA256,
    COL_AL6_ADDR, COL_AL6_SIZE, COL_AL6_BSS_SIZE, COL_ARENALO_ORIG,
    COL_WILD_BATTLE_HOOK, CLEAN_WILD_BATTLE_FN,
    NUZ_AL4_FLAG_ADDR,
    PAYLOAD_ADDR, ARENALO_ARM9_ADDR, NDS_HEAP1_SIZE_ADDR, NDS_HEAP1_COL_SIZE, NDS_HEAP1_NEW_SIZE,
    OW_OLD_AL6_BASE, OW_AL6_SIZE, OW_OLD_AL7_BASE, OW_AL7_SIZE, OW_OLD_BSS_BASE, OW_BSS_SIZE,
    OW_NEW_AL6_BASE, OW_NEW_AL7_BASE, OW_NEW_BSS_BASE,
    OW_AL4_V9_TO_V10, DEF_MOVES_BASE, DEF_MOVES_TOTAL_SIZE, DEF_MOVES_BSS_SIZE, DEF_MOVE_BLOBS,
    DEF_CUSTOM_RAM_LO, DEF_CUSTOM_RAM_HI, JUKEBOX_ADDR, JUKEBOX_MAX_SIZE,
    TWL_ORIG_ARM9I_OFF, TWL_ORIG_TOTAL_END, TWL_NEW_BASE, TWL_SHIFT_DELTA,
    LAYER1_FEATURES, validate_feature_registry, collect_hooks,
)


DEXNAV_APP_BIN_PATH   = 'build/nds/dexnav_app.bin'
DEXNAV_PANEL_BIN_PATH = 'build/nds/dexnav_panel.bin'
DEXNAV_APP_BASE       = 0x021998C0
DEXNAV_APP_MAX_SIZE   = 0x0004BF20
DEXNAV_PANEL_BASE     = 0x021EA860
DEXNAV_PANEL_MAX_SIZE = 0x00004420


def load_dexnav_binaries() -> tuple[bytes, bytes]:
    """Load compiled native-BW2 DexNav App (DXNV) & Overworld Radar Panel (DXNP) binaries."""
    with open(DEXNAV_APP_BIN_PATH, 'rb') as f:
        dxnv = f.read()
    with open(DEXNAV_PANEL_BIN_PATH, 'rb') as f:
        dxnp = f.read()
    assert dxnv[:4] == b'DXNV', f'Bad DXNV magic: {dxnv[:4]!r}'
    assert len(dxnv) <= DEXNAV_APP_MAX_SIZE, f'DXNV size {len(dxnv):#x} exceeds {DEXNAV_APP_MAX_SIZE:#x}'
    for i, ptr in enumerate(struct.unpack_from('<3I', dxnv, 4)):
        assert (ptr & 1) == 1 and DEXNAV_APP_BASE <= (ptr & ~1) < DEXNAV_APP_BASE + len(dxnv), (
            f'Invalid DXNV entry[{i}] pointer: {ptr:#010x}'
        )
    assert dxnp[:4] == b'DXNP', f'Bad DXNP magic: {dxnp[:4]!r}'
    assert len(dxnp) <= DEXNAV_PANEL_MAX_SIZE, f'DXNP size {len(dxnp):#x} exceeds {DEXNAV_PANEL_MAX_SIZE:#x}'
    for i, ptr in enumerate(struct.unpack_from('<3I', dxnp, 4)):
        assert (ptr & 1) == 1 and DEXNAV_PANEL_BASE <= (ptr & ~1) < DEXNAV_PANEL_BASE + len(dxnp), (
            f'Invalid DXNP entry[{i}] pointer: {ptr:#010x}'
        )
    return dxnv, dxnp

def encode_thumb_r3_veneer(target_addr: int) -> bytes:
    """Encode 12-byte 4-byte-aligned Thumb leaf veneer: ldr r3,[pc,#0]; bx r3; .word target|1; nop; nop."""
    return b'\x00\x4b\x18\x47' + struct.pack('<I', target_addr | 1) + b'\xc0\x46\xc0\x46'


def build_dex_preevo_table(rom: ndspy.rom.NintendoDSRom, cap: int = 1600) -> bytes:
    """Build exact reverse pre-evolution table (entry_idx -> (pre_form << 11) | pre_species) from live a/0/1/6 & a/0/1/9."""
    pers_narc = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    evo_narc  = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/9')])

    # Pass 1: identify all alternate-form entry indices referenced by form_base
    is_alt_form: set[int] = set()
    for sp in range(1, len(pers_narc.files)):
        if 650 <= sp <= 699:
            continue
        rec = pers_narc.files[sp]
        if len(rec) < 0x24:
            continue
        fb = struct.unpack_from('<H', rec, 0x1C)[0]
        fc = rec[0x20]
        if fb > 0 and fc > 1:
            for f in range(1, fc):
                idx = fb + (f - 1)
                if idx < len(pers_narc.files):
                    is_alt_form.add(idx)

    # Pass 2: exact 1-to-1 entry <-> (species, form) map
    entry_to_sf: dict[int, tuple[int, int]] = {}
    sf_to_entry: dict[tuple[int, int], int] = {}
    for sp in range(1, len(pers_narc.files)):
        if sp in is_alt_form or (650 <= sp <= 699):
            continue
        rec = pers_narc.files[sp]
        if len(rec) < 0x24:
            continue
        entry_to_sf[sp] = (sp, 0)
        sf_to_entry[(sp, 0)] = sp
        fb = struct.unpack_from('<H', rec, 0x1C)[0]
        fc = rec[0x20]
        if fb > 0 and fc > 1:
            for f in range(1, fc):
                idx = fb + (f - 1)
                if idx < len(pers_narc.files):
                    entry_to_sf[idx] = (sp, f)
                    sf_to_entry[(sp, f)] = idx

    # Pass 3: direct reverse evolution edges from live a/0/1/9
    tbl = [0] * cap
    for src_entry, (src_sp, src_form) in sorted(entry_to_sf.items()):
        if src_entry >= len(evo_narc.files):
            continue
        raw = evo_narc.files[src_entry]
        for off in range(0, len(raw) - 5, 6):
            method, _, raw_t = struct.unpack_from('<HHH', raw, off)
            if method == 0:
                continue
            tgt_sp = raw_t & 0x7FF
            if tgt_sp == 0:
                continue
            ef = (raw_t >> 11) & 0x1F
            if ef > 0:
                tgt_form = ef - 1
            elif src_form > 0 and (tgt_sp, src_form) in sf_to_entry:
                tgt_form = src_form
            else:
                tgt_form = 0
            tgt_entry = sf_to_entry.get((tgt_sp, tgt_form), tgt_sp)
            if 0 < tgt_entry < cap and tbl[tgt_entry] == 0:
                tbl[tgt_entry] = ((src_form & 0x1F) << 11) | (src_sp & 0x7FF)

    # Boundless Black 2 engine injects Eevee's 8th evolution (Water Stone -> Vaporeon) outside a/0/1/9[133]
    if 134 < cap and tbl[134] == 0:
        tbl[134] = 133

    # Pass 4: fallback for regional evolved forms (e.g. Alolan Raichu, Galarian Weezing) whose pre-evo is base form's pre-evo
    for idx, (sp, fm) in entry_to_sf.items():
        if fm > 0 and 0 < idx < cap and tbl[idx] == 0 and sp < cap and tbl[sp] != 0:
            tbl[idx] = tbl[sp]

    return struct.pack(f'<{cap}H', *tbl)


def patch_pokedex_navbar_sprites(ncgr_b: bytes, ncer_b: bytes, nanr_b: bytes) -> tuple[bytes, bytes, bytes]:
    """Append native 32x24 MOVES bottom-bar button (tiles 216..227, cells 41/42, anims 31/32) to a/1/5/7."""
    # 1. NCGR (file 13): clone FORMS 32x24 chamfered hex bezel (tiles 36..47), draw crisp MOVES glyphs, append 12 tiles
    rahc_off = ncgr_b.find(b'RAHC')
    rahc_sz, h_t, w_t, fmt, map_m, tiled, data_sz, data_off = struct.unpack_from('<IHHIIIII', ncgr_b, rahc_off + 4)
    t_start = rahc_off + 8 + data_off
    tiles = bytearray(ncgr_b[t_start : t_start + data_sz])
    assert len(tiles) == 216 * 32, f'Unexpected a/1/5/7[13] tile count: {len(tiles) // 32}'

    grid = [[0] * 32 for _ in range(24)]
    def read_block(t0: int, y0: int, w_tiles: int, h_tiles: int):
        t = t0
        for ty in range(h_tiles):
            for tx in range(w_tiles):
                off = t * 32
                for py in range(8):
                    for px in range(0, 8, 2):
                        b = tiles[off + py * 4 + px // 2]
                        grid[y0 + ty * 8 + py][tx * 8 + px]     = b & 0xF
                        grid[y0 + ty * 8 + py][tx * 8 + px + 1] = (b >> 4) & 0xF
                t += 1
    read_block(36, 0, 4, 2)
    read_block(44, 16, 4, 1)

    for y in range(9, 15):
        for x in range(5, 27):
            grid[y][x] = 1

    # Exact 6px-tall pixel-art glyphs matching FORMS/AREA anti-aliasing (indices 6,7,8 on interior 1)
    # Width: M(4) + 1 + O(3) + 1 + V(3) + 1 + E(3) + 1 + S(3) = 20px at x=6..25
    moves_rows = (
        '61161767161616661866',  # y=9
        '67861616161616111611',  # y=10
        '66661616161616671868',  # y=11
        '68161616161616111116',  # y=12
        '61161616176716111116',  # y=13
        '61161767116116661668',  # y=14 (crisp pointed V!)
    )
    for dy, row_s in enumerate(moves_rows):
        for dx, ch in enumerate(row_s):
            grid[9 + dy][6 + dx] = int(ch)

    new_tiles = bytearray()
    def write_block(y0: int, w_tiles: int, h_tiles: int):
        for ty in range(h_tiles):
            for tx in range(w_tiles):
                for py in range(8):
                    for px in range(0, 8, 2):
                        lo = grid[y0 + ty * 8 + py][tx * 8 + px] & 0xF
                        hi = grid[y0 + ty * 8 + py][tx * 8 + px + 1] & 0xF
                        new_tiles.append(lo | (hi << 4))
    write_block(0, 4, 2)
    write_block(16, 4, 1)
    assert len(new_tiles) == 12 * 32

    ncgr_out = bytearray(ncgr_b[:t_start + data_sz]) + new_tiles + bytearray(ncgr_b[t_start + data_sz:])
    struct.pack_into('<I', ncgr_out, 8, len(ncgr_out))
    struct.pack_into('<I', ncgr_out, rahc_off + 4, rahc_sz + len(new_tiles))
    struct.pack_into('<I', ncgr_out, rahc_off + 24, data_sz + len(new_tiles))

    # 2. NCER (file 28): append cell 41 (MOVES normal, pal 0) & cell 42 (MOVES blink, pal 1)
    kbec_off = ncer_b.find(b'KBEC')
    kbec_sz, n_cells, bank_attr, cell_ofs, map_mode_c = struct.unpack_from('<IHHII', ncer_b, kbec_off + 4)
    assert n_cells == 41 and bank_attr == 1 and map_mode_c == 2
    stride = 16
    cell_tbl_off = kbec_off + 8 + cell_ofs
    oam_pool_off = cell_tbl_off + n_cells * stride
    kbec_end = kbec_off + kbec_sz
    orig_oam_pool = bytearray(ncer_b[oam_pool_off : kbec_end])
    c1_hdr = bytearray(ncer_b[cell_tbl_off + 1 * stride : cell_tbl_off + 2 * stride])
    c2_hdr = bytearray(ncer_b[cell_tbl_off + 2 * stride : cell_tbl_off + 3 * stride])
    c1_oam_ofs = struct.unpack_from('<I', c1_hdr, 4)[0]
    c2_oam_ofs = struct.unpack_from('<I', c2_hdr, 4)[0]
    c1_oams = bytearray(orig_oam_pool[c1_oam_ofs : c1_oam_ofs + 12])
    c2_oams = bytearray(orig_oam_pool[c2_oam_ofs : c2_oam_ofs + 12])
    for oams, pal in ((c1_oams, 0), (c2_oams, 1)):
        for oi, tile_u in ((0, 54), (1, 56)):
            a2 = struct.unpack_from('<H', oams, oi * 6 + 4)[0]
            a2 = (a2 & ~0xF3FF) | (pal << 12) | tile_u
            struct.pack_into('<H', oams, oi * 6 + 4, a2)

    new_c41_ofs = len(orig_oam_pool); orig_oam_pool += c1_oams
    new_c42_ofs = len(orig_oam_pool); orig_oam_pool += c2_oams
    while (len(orig_oam_pool) % 4) != 0:
        orig_oam_pool.append(0)
    struct.pack_into('<I', c1_hdr, 4, new_c41_ofs)
    struct.pack_into('<I', c2_hdr, 4, new_c42_ofs)

    new_kbec_body = bytearray(ncer_b[kbec_off + 8 : oam_pool_off]) + c1_hdr + c2_hdr + orig_oam_pool
    struct.pack_into('<H', new_kbec_body, 0, n_cells + 2)
    new_kbec = b'KBEC' + struct.pack('<I', 8 + len(new_kbec_body)) + new_kbec_body
    ncer_out = bytearray(ncer_b[:kbec_off]) + new_kbec + bytearray(ncer_b[kbec_end:])
    struct.pack_into('<I', ncer_out, 8, len(ncer_out))

    # 3. NANR (file 45): append anim 31 (normal: cell 41) & anim 32 (blink: 42, 41, 42, 41)
    knba_off = nanr_b.find(b'KNBA')
    knba_sz, n_anims, n_frames_tot, bank_ofs, frame_ofs, fd_ofs = struct.unpack_from('<IHHIII', nanr_b, knba_off + 4)
    assert n_anims == 31
    knba_end = knba_off + knba_sz
    knba_base = knba_off + 8
    banks  = bytearray(nanr_b[knba_base + bank_ofs : knba_base + frame_ofs])
    frames = bytearray(nanr_b[knba_base + frame_ofs : knba_base + fd_ofs])
    fdata  = bytearray(nanr_b[knba_base + fd_ofs : knba_end])
    b0 = banks[0:16]
    b4 = banks[4 * 16 : 5 * 16]
    d41_ofs = len(fdata); fdata += struct.pack('<HH', 41, 0)
    d42_ofs = len(fdata); fdata += struct.pack('<HH', 42, 0)
    a31_fofs = len(frames); frames += struct.pack('<IHH', d41_ofs, 4, 0)
    a32_fofs = len(frames)
    for do in (d42_ofs, d41_ofs, d42_ofs, d41_ofs):
        frames += struct.pack('<IHH', do, 4, 0)
    b31 = bytearray(b0); struct.pack_into('<I', b31, 12, a31_fofs)
    b32 = bytearray(b4); struct.pack_into('<I', b32, 12, a32_fofs)
    banks += b31 + b32
    while (len(fdata) % 4) != 0:
        fdata.append(0)
    new_frame_ofs = bank_ofs + len(banks)
    new_fd_ofs = new_frame_ofs + len(frames)
    knba_hdr = bytearray(nanr_b[knba_base : knba_base + bank_ofs])
    struct.pack_into('<HHIII', knba_hdr, 0, n_anims + 2, n_frames_tot + 5, bank_ofs, new_frame_ofs, new_fd_ofs)
    new_knba_body = knba_hdr + banks + frames + fdata
    new_knba = b'KNBA' + struct.pack('<I', 8 + len(new_knba_body)) + new_knba_body
    nanr_out = bytearray(nanr_b[:knba_off]) + new_knba + bytearray(nanr_b[knba_end:])
    struct.pack_into('<I', nanr_out, 8, len(nanr_out))
    return bytes(ncgr_out), bytes(ncer_out), bytes(nanr_out)


def patch_mega_evolve_button(raw_1017: bytes) -> bytes:
    """Upgrade the Battle Move-Select Mega Evolve button inside SCN1 module a/0/6/5[1017].

    Replaces the 2x nearest-neighbor upscaled 16x16 orb with:
      - Standard battles (Singles/Doubles/Triples): 80x48 (10x6 tile) Gen 5 hexagonal
        button on the bottom-left (x=0, y=18 -> px 0..79, 144..191), mirroring the
        exact 80x44 silhouette, carbon-grid upper/lower plates, and angled center band
        of the bottom-right Back button. Features a mounted 1px-native 18x18 Key Stone
        with diagonal Mega DNA double-helix, crisp drop-shadowed Gen 5 'MEGA' lettering,
        and a full 80x44 touch hitbox (top=146, bottom=189, left=0, right=79).
      - Rotation battles: 32x32 (4x4 tile) Gen 5 octagonal Mega Medallion at
        (x=18, y=18 -> px 144..175, 144..175) with a 22x22 Key Stone DNA double-helix
        and matching 30x30 touch hitbox (top=145, bottom=174, left=145, right=174),
        leaving the left side clear for Rotation controls.
      - Cohesive 16-color BGR555 OFF (brushed metallic steel) -> ON (luminous Mega
        magenta/cyan/sapphire frame, deep cosmic indigo face, iridescent rainbow gem)
        palettes using a/0/6/5[1017]'s native 16-frame smooth RGB555 crossfade.
    Preserves the 135x18-byte Mega Evolution table (0x180C..0x218A) byte-for-byte.
    """
    assert len(raw_1017) == 24576, f'Unexpected a/0/6/5[1017] size: {len(raw_1017)}'
    magic, code_end, n_exp, n_rel = struct.unpack_from('<4sIII', raw_1017, 0)
    assert magic == b'SCN1' and code_end == 0x2A5C and n_exp == 14 and n_rel == 78, (
        f'Unexpected a/0/6/5[1017] SCN1 header: {(magic, hex(code_end), n_exp, n_rel)}'
    )
    # Guard original callsite at code 0x0C28 (file 0x0C38): ldr r3, [pc, #0xe4]; blx r3
    assert raw_1017[0x0C38:0x0C3C] == bytes.fromhex('39 4b 98 47'), (
        f'Unexpected a/0/6/5[1017]@0x0C38 bytes: {raw_1017[0x0C38:0x0C3C].hex()}'
    )

    def rgb555(r: int, g: int, b: int) -> int:
        return ((r >> 3) & 31) | (((g >> 3) & 31) << 5) | (((b >> 3) & 31) << 10)

    pal_off = [
        rgb555(  0,   0,   0),  # 0: transparent
        rgb555( 16,  18,  24),  # 1: Deep obsidian outline / text drop shadow
        rgb555( 36,  38,  44),  # 2: Center pill face & carbon plate base (matches Back)
        rgb555( 54,  58,  66),  # 3: Carbon grid 2x2 dots / pill top sheen
        rgb555( 72,  82,  98),  # 4: Frame bevel dark steel
        rgb555(126, 138, 156),  # 5: Frame wings brushed steel
        rgb555(188, 198, 214),  # 6: Frame top highlight silver
        rgb555(204, 212, 226),  # 7: Text 'MEGA' (crisp silver-white)
        rgb555(234, 238, 246),  # 8: Gem specular crystal glint
        rgb555(170, 176, 192),  # 9: Gem top facet (frosted silver)
        rgb555(138, 146, 162),  # 10: Gem upper-mid facet
        rgb555( 96, 106, 122),  # 11: Gem mid-deep facet
        rgb555(114, 124, 140),  # 12: Gem lower facet
        rgb555(150, 158, 172),  # 13: Gem bottom rim
        rgb555( 28,  32,  44),  # 14: DNA Helix core
        rgb555( 72,  80,  96),  # 15: DNA Helix soft edge
    ]
    pal_on = [
        rgb555(  0,   0,   0),  # 0: transparent
        rgb555( 16,  10,  34),  # 1: Deep cosmic outline / shadow
        rgb555( 32,  18,  72),  # 2: Center pill face & carbon base (cosmic indigo)
        rgb555( 64,  40, 128),  # 3: Carbon grid glow / pill top luminous violet
        rgb555( 36, 124, 224),  # 4: Frame bevel electric sapphire
        rgb555( 78, 218, 255),  # 5: Frame wings radiant Mega cyan
        rgb555(255, 132, 236),  # 6: Frame top highlight vivid Mega magenta-pink
        rgb555(255, 255, 255),  # 7: Text 'MEGA' (pure radiant white)
        rgb555(255, 255, 255),  # 8: Gem specular pure crystal white
        rgb555(255, 108, 218),  # 9: Gem top (vivid Key Stone rose-magenta)
        rgb555( 82, 230, 255),  # 10: Gem upper-mid (luminous sky-cyan)
        rgb555( 40, 118, 234),  # 11: Gem mid-deep (rich cobalt sapphire)
        rgb555( 60, 226, 108),  # 12: Gem lower (vibrant emerald)
        rgb555(255, 224,  56),  # 13: Gem bottom rim (radiant warm gold)
        rgb555( 20,  16,  74),  # 14: DNA Helix deep royal indigo
        rgb555( 66,  48, 174),  # 15: DNA Helix violet highlight
    ]

    hex_map = {'.': 0, '1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7,
               '8': 8, '9': 9, 'a': 10, 'b': 11, 'c': 12, 'd': 13, 'e': 14, 'f': 15}

    orb_18 = [
        '......111111......',
        '....1199999911....',
        '...198899999aa1...',
        '..1988899e99aaa1..',
        '.19889aa9ee99eab1.',
        '.1999aaaeefeeabb1.',
        '199aaaaeeaaeebbbb1',
        '1aaaaaeeaaaeebbbb1',
        '1aaaaeeaaaaeebbbb1',
        '1bbbbeeaaaaeebbbb1',
        '1bbbbeeaaaeebbbbc1',
        '1bbccaeeaaeeccccc1',
        '.1bcceefeeaccccc1.',
        '.1ccecccecdccccc1.',
        '..1ccddedddddcc1..',
        '...1ccddddddcc1...',
        '....11dddddd11....',
        '......111111......',
    ]

    orb_22 = [
        '.......11111111.......',
        '.....119999999911.....',
        '...119889999999aa11...',
        '..198888999e999aaaa1..',
        '..19888999ee999eaaa1..',
        '.19889aaaaeee9eeaaab1.',
        '.1999aaaaaeefeeaaaab1.',
        '1999aaaaaeeaaaeebbbbb1',
        '1aaaaaaaeeaaaaeebbbbb1',
        '1aaaaaaeeaaaaaeebbbbb1',
        '1aaaaaaeeaaaaaeebbbbb1',
        '1bbbbbbeeaaaaaeebbbbb1',
        '1bbbbbbeeaaaaaeebbbbc1',
        '1bbbbbbbeeaaaaeebbbcc1',
        '1bbbccaaeeaaaeeabbccc1',
        '.1bbbccaeefeeaaccccc1.',
        '.1bbccceeceeeccccccc1.',
        '..1cccceccceccccccc1..',
        '..1cccdddddeddddccc1..',
        '...11cddddddddddcc11..',
        '.....11dddddddd11.....',
        '.......11111111.......',
    ]

    font_mega = {
        'M': ['1100011', '1110111', '1111111', '1101011', '1100011', '1100011', '1100011'],
        'E': ['11111',   '11000',   '11000',   '11110',   '11000',   '11000',   '11111'],
        'G': ['01111',   '11000',   '11000',   '11011',   '11001',   '11001',   '01110'],
        'A': ['01110',   '11011',   '11011',   '11111',   '11011',   '11011',   '11011'],
    }

    def grid_to_4bpp_tiles(grid: list[list[int]]) -> bytes:
        h_px, w_px = len(grid), len(grid[0])
        assert h_px % 8 == 0 and w_px % 8 == 0
        out = bytearray()
        for ty in range(h_px // 8):
            for tx in range(w_px // 8):
                for py in range(8):
                    row = grid[ty * 8 + py]
                    for px in range(0, 8, 2):
                        lo = row[tx * 8 + px] & 0xF
                        hi = row[tx * 8 + px + 1] & 0xF
                        out.append(lo | (hi << 4))
        return bytes(out)

    # 1. Build Standard 80x48 (10x6 tile) bottom-left Gen 5 hex button mirroring Back (x=0..79, sub_y=144..191)
    W, H = 80, 48
    g_wide = [[0] * W for _ in range(H)]
    for ly in range(H):
        y = 144 + ly
        if y < 146 or y > 189:
            continue
        if y in (146, 147, 188, 189):
            x0, x1 = 13, 66
        elif y in (148, 149, 186, 187):
            x0, x1 = 12, 67
        elif y in (150, 151, 184, 185):
            x0, x1 = 11, 68
        elif y in (152, 153, 182, 183):
            x0, x1 = 10, 69
        elif y in (154, 155, 180, 181):
            x0, x1 = 9, 70
        elif y in (156, 157, 178, 179):
            x0, x1 = 8, 71
        elif y in (158, 177):
            x0, x1 = 7, 72
        elif y in (159, 176):
            x0, x1 = 5, 74
        elif y in (160, 175):
            x0, x1 = 4, 75
        elif y in (161, 162, 173, 174):
            x0, x1 = 3, 76
        elif y in (163, 164, 171, 172):
            x0, x1 = 2, 77
        elif y in (165, 166, 169, 170):
            x0, x1 = 1, 78
        else:  # y in (167, 168): widest hex wing tips (80px)
            x0, x1 = 0, 79

        for lx in range(x0, x1 + 1):
            if y in (146, 189) or lx in (x0, x1):
                g_wide[ly][lx] = 1  # crisp 1px outer obsidian rim
            elif y == 147:
                g_wide[ly][lx] = 6  # bright top frame line
            elif y == 188:
                g_wide[ly][lx] = 4  # shaded bottom frame line
            elif y in (148, 187):
                if lx <= x0 + 3 or lx >= x1 - 3:
                    g_wide[ly][lx] = 5 if lx in (x0 + 2, x0 + 3, x1 - 2, x1 - 3) else 4
                else:
                    g_wide[ly][lx] = 1
            elif y in (159, 176):
                if lx <= x0 + 2 or lx >= x1 - 2:
                    g_wide[ly][lx] = 1
                elif lx <= x0 + 5 or lx >= x1 - 5:
                    g_wide[ly][lx] = 5 if y == 159 else 4
                else:
                    g_wide[ly][lx] = 1
            elif y == 160:
                g_wide[ly][lx] = 6  # bright top border of center hex band
            elif y == 175:
                g_wide[ly][lx] = 4  # shaded bottom border of center hex band
            elif 161 <= y <= 174:
                if lx <= x0 + 4 or lx >= x1 - 4:
                    g_wide[ly][lx] = 5 if y <= 168 else 4
                elif lx == x0 + 5 or lx == x1 - 5 or y == 174:
                    g_wide[ly][lx] = 1
                elif y == 161:
                    g_wide[ly][lx] = 3  # subtle top inner bevel sheen
                else:
                    g_wide[ly][lx] = 2  # center pill face
            else:
                # Upper (149..158) & lower (177..186) carbon-grid trapezoid plates
                if lx <= x0 + 3 or lx >= x1 - 3:
                    g_wide[ly][lx] = 4 if (lx == x0 + 1 or lx == x1 - 1 or y >= 160) else 5
                elif lx == x0 + 4 or lx == x1 - 4:
                    g_wide[ly][lx] = 1
                else:
                    # Exact Gen 5 2x2 carbon micro-grid on 3x3 pitch (soft base 2 + dots 3)
                    gy = (y - 149) % 3
                    gx = (lx - 14) % 3
                    g_wide[ly][lx] = 3 if (gy in (1, 2) and gx in (0, 1)) else 2

    # Mount 18x18 Key Stone orb centered vertically on center band (ly=15..32 -> sub_y=159..176, lx=12..29)
    for ry, row in enumerate(orb_18):
        for rx, ch in enumerate(row):
            c = hex_map[ch]
            if c != 0:
                g_wide[15 + ry][12 + rx] = c

    # Stamp crisp Gen 5 'MEGA' text centered inside center pill (lx=34..61, ly=20..26 -> sub_y=164..170)
    tx, ty = 34, 20
    for ch in 'MEGA':
        rows = font_mega[ch]
        cw = len(rows[0])
        for ry, r in enumerate(rows):
            for rx, bit in enumerate(r):
                if bit == '1':
                    g_wide[ty + ry + 1][tx + rx] = 1
                    g_wide[ty + ry + 1][tx + rx + 1] = 1
        for ry, r in enumerate(rows):
            for rx, bit in enumerate(r):
                if bit == '1':
                    g_wide[ty + ry][tx + rx] = 7
        tx += cw + 2

    wide_tiles = grid_to_4bpp_tiles(g_wide)
    assert len(wide_tiles) == 1920

    # 2. Build Rotation 32x32 (4x4 tile) Gen 5 octagonal Mega Medallion
    g_rot = [[0] * 32 for _ in range(32)]
    for y in range(1, 31):
        dy = min(y - 1, 30 - y)
        ins = max(0, 7 - dy)
        for x in range(1 + ins, 31 - ins):
            g_rot[y][x] = 2
    rim_r = [
        (x, y)
        for y in range(32)
        for x in range(32)
        if g_rot[y][x] == 2 and (
            y == 0 or y == 31 or x == 0 or x == 31
            or any(g_rot[y + dy][x + dx] == 0 for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        )
    ]
    for x, y in rim_r:
        g_rot[y][x] = 1
    bz_r = [
        (x, y)
        for y in range(1, 31)
        for x in range(1, 31)
        if g_rot[y][x] == 2 and any(g_rot[y + dy][x + dx] == 1 for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
    ]
    for x, y in bz_r:
        g_rot[y][x] = 6 if y <= 4 else (4 if y >= 27 else 5)
    for y in range(2, 30):
        for x in range(2, 30):
            if g_rot[y][x] == 2:
                if y <= 5:
                    g_rot[y][x] = 3
                elif y == 29:
                    g_rot[y][x] = 1
    for ry, row in enumerate(orb_22):
        for rx, ch in enumerate(row):
            c = hex_map[ch]
            if c != 0:
                g_rot[5 + ry][5 + rx] = c

    rot_tiles = grid_to_4bpp_tiles(g_rot)
    assert len(rot_tiles) == 512

    # 3. Assemble Thumb callsite (code 0x0C28) & MegaBtn_CreateAndFill helper (code 0x2A5C)
    def thumb_bl(pc: int, target: int) -> bytes:
        rel = (target - (pc + 4)) >> 1
        return struct.pack('<HH', 0xF000 | ((rel >> 11) & 0x7FF), 0xF800 | (rel & 0x7FF))

    def thumb_b_cond(pc: int, target: int, cond: int) -> bytes:
        off = (target - (pc + 4)) >> 1
        assert -128 <= off <= 127
        return struct.pack('<H', 0xD000 | (cond << 8) | (off & 0xFF))

    def thumb_b(pc: int, target: int) -> bytes:
        off = (target - (pc + 4)) >> 1
        assert -1024 <= off <= 1023
        return struct.pack('<H', 0xE000 | (off & 0x7FF))

    def thumb_ldr_pc(pc: int, rt: int, pool_addr: int) -> bytes:
        diff = pool_addr - ((pc + 4) & ~3)
        assert diff >= 0 and (diff & 3) == 0 and (diff >> 2) <= 255
        return struct.pack('<H', 0x4800 | (rt << 8) | (diff >> 2))

    HELPER_BASE = code_end  # 0x2A5C
    labels: dict[str, int] = {}
    helper = bytearray()
    for _pass in range(2):
        helper = bytearray()
        def hpc() -> int:
            return HELPER_BASE + len(helper)
        def w16(v: int) -> None:
            helper.extend(struct.pack('<H', v))

        pool_addr = labels.get('pool', HELPER_BASE + 0x78)
        wide_addr = labels.get('wide', HELPER_BASE + 0x90)

        w16(0xB5F0)                                                 # push {r4, r5, r6, r7, lr}
        w16(0xB083)                                                 # sub sp, #12
        w16(0x1C04)                                                 # movs r4, r0 (BattleMon*)
        helper += thumb_ldr_pc(hpc(), 3, pool_addr + 0)             # ldr r3, =isRotation
        w16(0x4798)                                                 # blx r3
        w16(0x1C06)                                                 # movs r6, r0 (isRotation)
        w16(0x200E); w16(0x9001)                                    # pal = 14 -> [sp, #4]
        w16(0x2001); w16(0x9002)                                    # heap = 1 -> [sp, #8]
        w16(0x2E00)                                                 # cmp r6, #0
        helper += thumb_b_cond(hpc(), labels.get('rot', hpc() + 4), 1)
        w16(0x2006); w16(0x9000)                                    # Std: h = 6 tiles (48px) -> [sp, #0]
        w16(0x2100); w16(0x230A)                                    # Std: x = 0 (0px), w = 10 tiles (80px)
        helper += thumb_b(hpc(), labels.get('create', hpc() + 4))
        labels['rot'] = hpc()
        w16(0x2004); w16(0x9000)                                    # Rot: h = 4 tiles (32px) -> [sp, #0]
        w16(0x2112); w16(0x2304)                                    # Rot: x = 18 (144px), w = 4 tiles (32px)
        labels['create'] = hpc()
        w16(0x2006); w16(0x2212)                                    # bg=6 (Sub BG2), y=18 (144px)
        helper += thumb_ldr_pc(hpc(), 5, pool_addr + 4)             # ldr r5, =GFL_BmpWin_Create
        w16(0x47A8)                                                 # blx r5
        helper += thumb_ldr_pc(hpc(), 5, pool_addr + 8)             # ldr r5, =MegaBtnState
        w16(0x6068)                                                 # str r0, [r5, #4]
        w16(0x2800)                                                 # cmp r0, #0
        helper += thumb_b_cond(hpc(), labels.get('done', hpc() + 4), 0)
        w16(0x1C07)                                                 # movs r7, r0 (bmpWin)
        w16(0x1C20)                                                 # movs r0, r4 (BattleMon*)
        helper += thumb_ldr_pc(hpc(), 3, pool_addr + 12)            # ldr r3, =isMegaArmed
        w16(0x4798)                                                 # blx r3
        w16(0x60E8)                                                 # str r0, [r5, #12] (state->armed)
        w16(0x1E43); w16(0x4198); w16(0x0100)                       # t_anim = armed ? 16 : 0
        w16(0x6028)                                                 # str r0, [r5, #0]
        w16(0x68F9); w16(0x6809)                                    # r1 = bmpWin->bmp->charBuf
        w16(0x2E00)                                                 # cmp r6, #0
        helper += thumb_b_cond(hpc(), labels.get('rotsrc', hpc() + 4), 1)
        helper += thumb_ldr_pc(hpc(), 2, pool_addr + 16)            # ldr r2, =WIDE_BMP
        w16(0x230F); w16(0x01DB)                                    # r3 = 15 << 7 = 1920 B (10x6 tiles)
        helper += thumb_b(hpc(), labels.get('copy', hpc() + 4))
        labels['rotsrc'] = hpc()
        helper += thumb_ldr_pc(hpc(), 2, pool_addr + 20)            # ldr r2, =ROT_BMP
        w16(0x2301); w16(0x025B)                                    # r3 = 1 << 9 = 512 B (4x4 tiles)
        labels['copy'] = hpc()
        w16(0x2000)                                                 # r0 = 0
        labels['loop'] = hpc()
        w16(0x5C14); w16(0x540C)                                    # dst[r0] = src[r0]
        w16(0x3001); w16(0x4298)                                    # r0++; cmp r0, r3
        helper += thumb_b_cond(hpc(), labels['loop'], 1)            # bne .loop
        w16(0x1C38)                                                 # return bmpWin
        labels['done'] = hpc()
        w16(0xB003); w16(0xBDF0)                                    # add sp, #12; pop {r4-r7, pc}
        while len(helper) % 4 != 0:
            w16(0x46C0)                                             # nop
        labels['pool'] = hpc()
        for v in (0x02400331, 0x020480C1, 0x02402944, 0x02400401, 0x02400000 + wide_addr, 0x024021CA):
            helper.extend(struct.pack('<I', v))
        labels['wide'] = hpc()

    callsite = bytearray()
    callsite += struct.pack('<H', 0x1C20)                           # 0x0C28: movs r0, r4
    callsite += thumb_bl(0x0C2A, HELPER_BASE)                       # 0x0C2A: bl MegaBtn_CreateAndFill
    callsite += thumb_ldr_pc(0x0C2E, 5, 0x0CF8)                     # 0x0C2E: ldr r5, [pc, #0xC8] (=MegaBtnState)
    callsite += struct.pack('<H', 0x2800)                           # 0x0C30: cmp r0, #0
    callsite += thumb_b_cond(0x0C32, 0x0BC0, 0)                     # 0x0C32: beq 0x0BC0
    callsite += thumb_b(0x0C34, 0x0C78)                             # 0x0C34: b 0x0C78 (UpdatePalette + Trans)

    # 4. Rebuild SCN1 container inside fixed 24,576 B file
    orig_code = bytearray(raw_1017[0x10 : 0x10 + code_end])
    orig_exps = bytes(raw_1017[0x10 + code_end : 0x10 + code_end + n_exp * 4])
    orig_rels = list(struct.unpack_from(f'<{n_rel}H', raw_1017, 0x10 + code_end + n_exp * 4))

    # In-place updates: callsite, palettes, hitboxes, Rotation 32x32 medallion bitmap
    orig_code[0x0C28 : 0x0C28 + len(callsite)] = callsite
    orig_code[0x217A : 0x219A] = struct.pack('<16H', *pal_off)
    orig_code[0x219A : 0x21BA] = struct.pack('<16H', *pal_on)
    # GFL_UI_TP_HITTBL {top, bottom, left, right, 0xFF, 0, 0, 0}
    orig_code[0x21BA : 0x21C2] = bytes([145, 174, 145, 174, 0xFF, 0, 0, 0])  # Rotation 30x30 medallion
    orig_code[0x21C2 : 0x21CA] = bytes([146, 189,   0,  79, 0xFF, 0, 0, 0])  # Standard bottom-left 80x44 button
    orig_code[0x21CA : 0x23CA] = rot_tiles

    # Append helper + 80x48 bottom-left button tiles and 5 new word-index relocations
    new_code = bytes(orig_code) + bytes(helper) + wide_tiles
    new_code_end = len(new_code)
    assert new_code_end == labels['wide'] + 1920
    pool_w = labels['pool'] // 4
    new_rels = orig_rels + [pool_w + 0, pool_w + 2, pool_w + 3, pool_w + 4, pool_w + 5]
    new_rel_bytes = struct.pack(f'<{len(new_rels)}H', *new_rels)

    hdr = struct.pack('<4sIII', b'SCN1', new_code_end, n_exp, len(new_rels))
    body = hdr + new_code + orig_exps + new_rel_bytes
    assert len(body) <= len(raw_1017), f'Patched a/0/6/5[1017] overflowed 24 KB ({len(body)} B)'
    return body + bytes(len(raw_1017) - len(body))

# Updated in-game ability descriptions in a/0/0/2[375] matching modernized OV 167 hooks
ABILITY_DESC_UPDATES = {}


def _gen5_dialogue(text: str) -> list[int]:
    """Encode dialogue with \\n (next line), [SCROLL] (BE00), [PAGE] (BE01), and [VAR:TAG[:ARGS]] into Gen 5 codewords (no terminator)."""
    codes: list[int] = []
    for part in re.split(r'(\[SCROLL\]|\[PAGE\]|\[VAR:[0-9A-Fa-f]{4}(?::[0-9A-Fa-f]{4}(?:,[0-9A-Fa-f]{4})*)?\])', text):
        if not part:
            continue
        if part == '[SCROLL]':
            codes += [0xF000, 0xBE00, 0x0000]
        elif part == '[PAGE]':
            codes += [0xF000, 0xBE01, 0x0000]
        elif part.startswith('[VAR:') and part.endswith(']'):
            body = part[5:-1].split(':')
            tag = int(body[0], 16)
            args = [int(x, 16) for x in body[1].split(',')] if len(body) > 1 and body[1] else []
            codes += [0xF000, tag, len(args)] + args
        else:
            codes += [0xFFFE if ch == '\n' else ord(ch) for ch in part]
    return codes


def patch_intro_text(raw: bytes, volume: str) -> bytes:
    return patch_gen5_text_table(raw, {
        6: _gen5_dialogue(
            f"Hi there! Welcome to\nBoundless Black Vol. {volume}![PAGE]\n"
            "wSedlacek created this expansion of\nmagickappy's Boundless Black 2![PAGE]"
        ),
        49: _gen5_dialogue('Which Trainer would you like to be?[PAGE]'),
        50: _gen5_dialogue('You want to play as this Trainer?[PAGE]'),
    })


# Start Menu New Game warning (a/0/0/2[371]): vanilla Gen V says you cannot save over an
# existing file. With SaveControl_IsNewGameOverSave stubbed, saving overwrites — update the copy.
START_MENU_TEXT_UPDATES: dict[int, str] = {
    33: (
        "There's already a saved\n"
        'game file. If you save during your new\n'
        'adventure, it will overwrite that file.\n'
        'Are you sure you want to start anyway?'
    ),
}

# Deluxe Edition clean text bugfixes:
#   - a/0/0/2[402][664]: Sparkling Aria missing é in "Pokémon"
#   - a/0/0/2[442][799, 913, 1021]: 3 truncated mid-sentence BB2 v1.1.0 Pokédex entries
#   - a/0/0/3[170][31, 32, 38]: "Tierny" -> "Tierno" & "Ahaha-ll right!" -> "Aha, all right!"
MOVE_DESC_TYPO_UPDATES: dict[int, str] = {
    664: (
        'The user bursts into song, emitting\n'
        'bubbles. Pokémon with a burn are healed\n'
        'by the touch of these bubbles.'
    ),
}
POKEDEX_TRUNCATED_ENTRY_FIXES: dict[int, str] = {
    799: (
        'Its scent is so overpowering that most\n'
        'Trainers keep away, unless they\n'
        'really enjoy the smell.'
    ),
    913: (
        'Eating the seeds in its pocket-like\n'
        'pouches does more than feed it. It\n'
        'also generates electricity.'
    ),
    1021: (
        'These Pokémon constantly run through\n'
        'shallow waters to train their legs, then\n'
        'compete for the most graceful kick.'
    ),
}
DIALOGUE_TYPO_FIXES_003_170: dict[int, list[int]] = {
    31: _gen5_dialogue("Shauna: Nice! Tierno, you're next! ♪[PAGE]"),
    32: _gen5_dialogue("Tierno: Aha, all right!\nShow me your moves![PAGE]"),
    38: (
        [ord(c) for c in 'Shauna: See ya, ']
        + [0xF000, 0x0100, 0x0001, 0x0000]
        + _gen5_dialogue("! ♪\nC'mon, Tierno! Trevor![PAGE]")
    ),
}
GOLDENROD_RADIO_TOWER_SCRIPT_IDX = 1573
DELUXE_DIALOGUE_POLISH_PATH = os.path.join(_ROOT, 'data', 'nds', 'deluxe_dialogue_polish.json')


def load_deluxe_dialogue_polish() -> dict[str, dict[int, dict[int, list[int]]]]:
    """Load the 130 Deluxe Edition stylistic dialogue polish entries keyed by NARC -> bank -> string idx."""
    with open(DELUXE_DIALOGUE_POLISH_PATH, 'r', encoding='utf-8') as f:
        raw = json.load(f)
    out: dict[str, dict[int, dict[int, list[int]]]] = {}
    for narc_name in ('a/0/0/2', 'a/0/0/3'):
        banks: dict[int, dict[int, list[int]]] = {}
        for bank_str, lines in raw.get(narc_name, {}).items():
            banks[int(bank_str)] = {int(si): _gen5_dialogue(text) for si, text in lines.items()}
        out[narc_name] = banks
    return out


def _decode_gen5_text_codes(raw: bytes) -> list[list[int]]:
    """Decode every string in a single-section Gen 5 text container into raw u16 codewords (without 0xFFFF)."""
    sec_cnt, str_cnt, _, _, sec_off = struct.unpack_from('<HHIII', raw, 0)
    assert sec_cnt == 1 and sec_off == 16
    out: list[list[int]] = []
    for i in range(str_cnt):
        off, length, _ = struct.unpack_from('<IHH', raw, sec_off + 4 + i * 8)
        words = struct.unpack_from(f'<{length}H', raw, sec_off + off)
        if not words:
            out.append([])
            continue
        key = words[-1] ^ 0xFFFF
        dec = []
        for w in reversed(words):
            dec.append(w ^ key)
            key = ((key >> 3) | (key << 13)) & 0xFFFF
        dec.reverse()
        out.append(dec[:-1] if dec and dec[-1] == 0xFFFF else dec)
    return out


def patch_missing_battle_move_strings(raw_16: bytes, raw_403: bytes) -> tuple[bytes, int]:
    """Populate blank a/0/0/2[16] battle move-use triplets for real moves defined in a/0/0/2[403]."""
    tbl_16 = _decode_gen5_text_codes(raw_16)
    tbl_403 = _decode_gen5_text_codes(raw_403)
    user_tag = [0xF000, 0x0102, 0x0001, 0x0000]
    used_tail = [ord(c) for c in ' used'] + [0xFFFE]
    wild_pfx = [ord(c) for c in 'The wild ']
    foe_pfx = [ord(c) for c in "The foe's "]
    repl: dict[int, list[int]] = {}
    moves_added = 0
    for mid, name_codes in enumerate(tbl_403):
        if mid == 0 or mid * 3 + 2 >= len(tbl_16):
            continue
        if tbl_16[mid * 3]:
            continue
        plain = ''.join(chr(c) for c in name_codes if 0x20 <= c < 0x7F or c == 0xE9).strip()
        if not plain or plain.strip('-') == '':
            continue
        mv_suffix = used_tail + name_codes + [ord('!')]
        repl[mid * 3 + 0] = user_tag + mv_suffix
        repl[mid * 3 + 1] = wild_pfx + user_tag + mv_suffix
        repl[mid * 3 + 2] = foe_pfx + user_tag + mv_suffix
        moves_added += 1
    if not repl:
        return raw_16, 0
    return patch_gen5_text_table(raw_16, repl), moves_added


# Minimal Layer 1 learnset restoration: Definitive left 2-5 duplicate move IDs inside
# these 10 25-move tables, pushing out canonical Cosplay/Evo/signature moves.
# Deduplicating ONLY those 10 entries frees 2-5 slots under the 25-move cap so each move
# learns naturally on level-up/evolution without an overflow table.
DEFINITIVE_LEARNSET_RESTORATIONS: dict[int, tuple[tuple[int, int], ...]] = {
    720:  ((0,  400),),  # Pangoro:          Lv 0  Night Slash (Evo)
    820:  ((0,  680),),  # Salazzle:         Lv 0  Fire Lash (Evo)
    964:  ((34, 861),),  # Aurorus:          Lv 34 Ice Spinner
    1030: ((70, 361),),  # Enamorus (f=0):   Lv 70 Healing Wish (above Lv 66 wild static)
    1235: ((26, 309),),  # Pikachu (f=2):    Lv 26 Meteor Mash (Cosplay Rock Star)
    1236: ((26, 556),),  # Pikachu (f=3):    Lv 26 Icicle Crash (Cosplay Belle)
    1237: ((26, 577),),  # Pikachu (f=4):    Lv 26 Draining Kiss (Cosplay Pop Star)
    1239: ((38, 136),),  # Pikachu (f=6):    Lv 38 Hi Jump Kick (Cosplay Libre)
    1262: ((36, 575),),  # Persian (f=1):    Lv 36 Parting Shot (Alolan Persian)
    1533: ((70, 361),),  # Enamorus (f=1):   Lv 70 Healing Wish (above Lv 66 wild static)
}


def fix_definitive_learnsets(n018_def: ndspy.narc.NARC) -> tuple[bytes, int, int]:
    """Deduplicate duplicate move IDs inside the 10 affected Definitive a/0/1/8 entries
    and restore their wiped canonical Cosplay/Evo/signature moves directly under the 25-move cap."""
    out = ndspy.narc.NARC(n018_def.save())
    species_fixed = 0
    moves_restored = 0
    for personal_index, adds in DEFINITIVE_LEARNSET_RESTORATIONS.items():
        raw = bytes(out.files[personal_index])
        seen: set[int] = set()
        kept: list[tuple[int, int]] = []
        for off in range(0, len(raw) - 3, 4):
            mid, lv = struct.unpack_from('<HH', raw, off)
            if mid == 0xFFFF and lv == 0xFFFF:
                break
            if mid != 0 and mid not in seen:
                seen.add(mid)
                kept.append((lv, mid))
        added_here = 0
        for lv, mid in adds:
            if mid not in seen:
                seen.add(mid)
                kept.append((lv, mid))
                added_here += 1
        assert len(kept) <= 25, f'Layer 1 restored learnset a/0/1/8[{personal_index}] exceeded 25 moves ({len(kept)})!'
        kept.sort(key=lambda x: (x[0], x[1]))
        buf = bytearray()
        for lv, mid in kept:
            buf.extend(struct.pack('<HH', mid, lv))
        buf.extend(struct.pack('<HH', 0xFFFF, 0xFFFF))
        out.files[personal_index] = bytes(buf)
        species_fixed += 1
        moves_restored += added_here
    return out.save(), species_fixed, moves_restored


# Non-canon / broken BB2 v1.1.0 Collection TM bits intentionally cleaned up by Definitive
# (e.g., Single Strike Dark Urshifu learning Surf/Roar while Rapid Strike Water Urshifu did not).
TM_RESTORE_EXCLUDE_BITS: dict[int, tuple[int, ...]] = {
    746: (12, 13),  # Barraskewda: Ice Beam, Blizzard
    847: (91,),     # Klefki: Trick Room
    853: (29,),     # Sneasler: Shadow Ball
    912: (60,),     # Cinderace: Will-O-Wisp
    962: (4, 94),   # Urshifu (Single Strike): Roar, Surf
    1047: (94,),    # Zarude: Surf
    1048: (94,),    # Calyrex: Surf
}


def merge_tm_compat_union(n016_clean: ndspy.narc.NARC, n016_def: ndspy.narc.NARC) -> tuple[bytes, int, int]:
    """Merge Definitive a/0/1/6 TM01-TM95/HM01-HM06 bitfields (bytes 40..52) via bitwise OR with BB2 v1.1.0,
    excluding known non-canon Collection TM bugs in TM_RESTORE_EXCLUDE_BITS."""
    assert len(n016_clean.files) == len(n016_def.files)
    out = ndspy.narc.NARC(n016_def.save())
    tm_changed = 0
    restored = 0
    for i, (b_c, b_d) in enumerate(zip(n016_clean.files, n016_def.files)):
        if b_c != b_d:
            assert len(b_c) == len(b_d)
            for off in range(len(b_c)):
                if b_c[off] != b_d[off]:
                    assert 40 <= off <= 52, f'Unexpected non-TM change in Definitive a/0/1/6[{i}] @ offset {off}!'
            excl = TM_RESTORE_EXCLUDE_BITS.get(i, ())
            merged = bytearray(b_d)
            had_restore = False
            for off in range(40, 53):
                c_byte = b_c[off]
                if excl:
                    base_bit = (off - 40) * 8
                    for eb in excl:
                        if base_bit <= eb < base_bit + 8:
                            c_byte &= ~(1 << (eb - base_bit))
                u = c_byte | b_d[off]
                if u != b_d[off]:
                    merged[off] = u
                    had_restore = True
            if had_restore:
                out.files[i] = bytes(merged)
                restored += 1
            if bytes(merged) != bytes(b_c):
                tm_changed += 1
    return out.save(), tm_changed, restored


def patch_goldenrod_radio_tower_script(raw_1573: bytes) -> bytes:
    """Fix BB2 v1.1.0 flag collision in Goldenrod Radio Tower 1F (script 1573 @ 0xEE: CheckFlag 0x3FBC -> 0x35BC)."""
    out = bytearray(raw_1573)
    assert out[0xED:0xF3] == b'\x25\x00\xbc\x3f\x10\x80', (
        f'Unexpected Goldenrod Radio Tower script 1573 bytes @ 0xED: {out[0xED:0xF3].hex()}'
    )
    assert b'\x23\x00\xbc\x35' in raw_1573, 'Missing SetFlag 0x35BC in script 1573!'
    out[0xF0] = 0x35
    return bytes(out)


def patch_gen5_text_table(raw: bytes, replacements: dict[int, str | list[int]]) -> bytes:
    """Replace or append specific strings in a single-section Gen 5 text container, preserving all other entries verbatim."""
    sec_cnt, str_cnt, _, unk, sec_off = struct.unpack_from('<HHIII', raw, 0)
    assert sec_cnt == 1 and sec_off == 16
    new_cnt = max(str_cnt, max(replacements) + 1) if replacements else str_cnt
    entries: list[tuple[bytes, int, int]] = []
    for i in range(new_cnt):
        if i in replacements:
            val = replacements[i]
            if isinstance(val, str):
                codes = [0xFFFE if ch == '\n' else ord(ch) for ch in val] + [0xFFFF]
            else:
                codes = list(val) + [0xFFFF]
            n = len(codes)
            key = (0x2983 * (i + 3)) & 0xFFFF
            enc = []
            for c in codes:
                enc.append(c ^ key)
                key = ((key << 3) | (key >> 13)) & 0xFFFF
            blob = struct.pack(f'<{n}H', *enc)
            entries.append((blob, n, 0))
        elif i < str_cnt:
            off, length, flags = struct.unpack_from('<IHH', raw, sec_off + 4 + i * 8)
            pos = sec_off + off
            entries.append((raw[pos : pos + length * 2], length, flags))
        else:
            key = (0x2983 * (i + 3)) & 0xFFFF
            entries.append((struct.pack('<H', 0xFFFF ^ key), 1, 0))

    header_table_sz = 4 + new_cnt * 8
    cur_off = header_table_sz
    table_buf = bytearray()
    str_buf = bytearray()
    for blob, length, flags in entries:
        table_buf.extend(struct.pack('<IHH', cur_off, length, flags))
        str_buf.extend(blob)
        cur_off += len(blob)
    sec_sz = header_table_sz + len(str_buf)
    out = bytearray(struct.pack('<HHIII', sec_cnt, new_cnt, sec_sz, unk, sec_off))
    out.extend(struct.pack('<I', sec_sz))
    out.extend(table_buf)
    out.extend(str_buf)
    return bytes(out)


# SELECT Quick Menu (script 10091 in a/0/5/6[1244], text entries 42..62 in a/0/0/3[479])
SELECT_MENU_TEXT_ENTRIES = {
    42: 'Quick Menu: What would you like to use?',
    43: 'Portable PC',
    44: 'Season: Auto',
    45: 'Season: Spring',
    46: 'Season: Summer',
    47: 'Season: Autumn',
    48: 'Season: Winter',
    49: 'Auto Run: OFF',
    50: 'Auto Run: ON',
    51: 'Close',
    52: 'Choose a season (applies on next area change).',
    53: 'Auto (DS Clock)',
    54: 'Spring',
    55: 'Summer',
    56: 'Autumn',
    57: 'Winter',
    58: 'Back',
    59: 'Day Cycle: 1h',
    60: 'Day Cycle: Real',
    61: 'Infinite Repel: OFF',
    62: 'Infinite Repel: ON',
}

# Aspertia Home Wii Cheat Menu (a/0/5/6[856], text entries 81..82 in a/0/0/3[173])
WII_MENU_TEXT_ENTRIES = {
    81: 'Infinite Repel: OFF',
    82: 'Infinite Repel: ON',
}


def build_select_quick_menu_script(orig_1244: bytes) -> bytes:
    """Append common script 10091 (SELECT Quick Menu: Portable PC, Season, Day Cycle, Auto Run,
    optional Wii-unlocked Infinite Repel, Close) to a/0/5/6[1244] (PC System script 10090),
    preserving script 10090 verbatim.

    Persistent EventWork variables used:
      - 0x5014: Season Override (0=Auto/DS Clock, 1=Spring, 2=Summer, 3=Autumn, 4=Winter)
      - 0x5015: Day Cycle mode  (0=1h Fake RTC [default], 1=Real DS Clock)
      - 0x500F: Auto Run toggle (0=OFF, 1=ON)
      - 0x5017: Infinite Repel menu unlock (0=Hidden [default], 1=Enabled via Home Wii)
      - 0x5011: Infinite Repel active (0=OFF, 1=ON)
    """
    assert len(orig_1244) == 1632, f'Unexpected a/0/5/6[1244] len {len(orig_1244)}'
    assert orig_1244[:6] == b'\x1a\x00\x00\x00\x13\xfd', f'Unexpected 1244 header: {orig_1244[:6].hex()}'
    assert orig_1244[0x001E:0x0026] == b'\x2e\x00\x28\x00\x24\x80\x00\x00', (
        f'Unexpected 1244 PC entry @ 0x001E: {orig_1244[0x001E:0x0026].hex()}'
    )

    # New header adds 4 bytes (rel1) right before 0xFD13, shifting original body by +4:
    #   0x0000: rel0 = 0x001E  (4 + 0x1E = 0x22 -> LockAll of script 10090)
    #   0x0004: rel1 = len(orig_1244) + 4 - 8  (8 + rel1 = 1636 -> entry of script 10091)
    #   0x0008: 13 fd
    #   0x000A..0x0663: orig_1244[6:] verbatim
    #   0x0664..: script 10091 bytecode
    s10091_base = len(orig_1244) + 4
    pc_after_lockall_abs = 0x0020 + 4  # 0x0024: SetVar 8024=0 right after 10090's LockAll

    buf = bytearray()
    labels: dict[str, int] = {'pc_after_lockall': pc_after_lockall_abs}
    fixups: list[tuple[int, str]] = []  # (patch_pos_in_buf, target_label)

    def cur_abs() -> int:
        return s10091_base + len(buf)

    def label(name: str) -> None:
        assert name not in labels
        labels[name] = cur_abs()

    def emit(b: bytes) -> None:
        buf.extend(b)

    def set_var(var_id: int, val: int) -> None:
        emit(struct.pack('<HHH', 0x0028, var_id, val))

    def cmp_var(var_id: int, val: int) -> None:
        emit(struct.pack('<HHH', 0x0019, var_id, val))

    def msg(msg_id: int) -> None:
        emit(struct.pack('<HHH', 0x0034, msg_id, 2))

    def list_create(cursor_var: int, result_var: int) -> None:
        emit(struct.pack('<HBBHBH', 0x00B2, 31, 1, cursor_var, 1, result_var))

    def list_add(msg_id: int, ret_val: int) -> None:
        emit(struct.pack('<HHHH', 0x00AF, msg_id, 0xFFFF, ret_val))

    def jump(target: str) -> None:
        emit(struct.pack('<H', 0x001E))
        fixups.append((len(buf), target))
        emit(b'\x00\x00\x00\x00')

    def jump_eq(target: str) -> None:
        emit(struct.pack('<HB', 0x001F, 0x01))
        fixups.append((len(buf), target))
        emit(b'\x00\x00\x00\x00')

    def set_cursor_row(tag: str, row_with_pc: int) -> None:
        # Row index shifts up by 1 when Portable PC is hidden (party count == 0)
        cmp_var(0x8027, 0); jump_eq(f'{tag}_cur_nopc')
        set_var(0x8026, row_with_pc); jump(f'{tag}_cur_done')
        label(f'{tag}_cur_nopc')
        set_var(0x8026, row_with_pc - 1)
        label(f'{tag}_cur_done')

    # Entry of script 10091
    emit(struct.pack('<H', 0x002E))                   # LockAll
    emit(struct.pack('<HHH', 0x0103, 0x8027, 0))      # PokemonPartyGetCount(0x8027, POKEMON_PARTY_COUNT_ALL)
    emit(struct.pack('<HHH', 0x0025, 0x0963, 0x8028)) # FlagGet(EVENT_FLAG_RUNNING_SHOES, 0x8028)
    set_var(0x8026, 0)                                # main menu initial cursor = 0

    label('main_loop')
    msg(42)                          # "Quick Menu — What would you like to use?"
    set_var(0x8025, 3)               # default result = Close
    list_create(0x8026, 0x8025)
    # Hide Portable PC until the player has at least one Pokemon in their party
    cmp_var(0x8027, 0); jump_eq('pc_lbl_done')
    list_add(43, 0)                  # 0: Portable PC
    label('pc_lbl_done')

    # Dynamic Season label from EventWork 0x5014 (0=Auto, 1=Spring, 2=Summer, 3=Autumn, 4=Winter)
    cmp_var(0x5014, 1); jump_eq('s_lbl_1')
    cmp_var(0x5014, 2); jump_eq('s_lbl_2')
    cmp_var(0x5014, 3); jump_eq('s_lbl_3')
    cmp_var(0x5014, 4); jump_eq('s_lbl_4')
    list_add(44, 1); jump('s_lbl_done')
    label('s_lbl_1'); list_add(45, 1); jump('s_lbl_done')
    label('s_lbl_2'); list_add(46, 1); jump('s_lbl_done')
    label('s_lbl_3'); list_add(47, 1); jump('s_lbl_done')
    label('s_lbl_4'); list_add(48, 1)
    label('s_lbl_done')

    # Dynamic Day Cycle label from EventWork 0x5015 (0=1h Fake RTC [default], 1=Real DS Clock)
    cmp_var(0x5015, 1); jump_eq('dc_lbl_real')
    list_add(59, 4); jump('dc_lbl_done')
    label('dc_lbl_real'); list_add(60, 4)
    label('dc_lbl_done')

    # Dynamic Auto Run label (shown only after obtaining Running Shoes: flag 0x0963)
    cmp_var(0x8028, 0); jump_eq('ar_lbl_done')
    cmp_var(0x500F, 1); jump_eq('ar_lbl_on')
    list_add(49, 2); jump('ar_lbl_done')
    label('ar_lbl_on'); list_add(50, 2)
    label('ar_lbl_done')

    # Dynamic Infinite Repel label (shown only when unlocked at Aspertia Home Wii: 0x5017 == 1)
    cmp_var(0x5017, 0); jump_eq('ir_lbl_done')
    cmp_var(0x5011, 1); jump_eq('ir_lbl_on')
    list_add(61, 5); jump('ir_lbl_done')
    label('ir_lbl_on'); list_add(62, 5)
    label('ir_lbl_done')

    list_add(51, 3)                  # 3: Close
    emit(struct.pack('<H', 0x00B0))  # ListMenuShow
    emit(struct.pack('<H', 0x003F))  # CloseMessage

    cmp_var(0x8025, 0); jump_eq('pc_after_lockall')
    cmp_var(0x8025, 1); jump_eq('season_menu')
    cmp_var(0x8025, 4); jump_eq('toggle_daycycle')
    cmp_var(0x8025, 2); jump_eq('toggle_autorun')
    cmp_var(0x8025, 5); jump_eq('toggle_infrepel')
    jump('do_close')                 # Close (3) or B-cancel (0xFFFE)

    label('toggle_daycycle')
    set_cursor_row('dc', 2)
    cmp_var(0x5015, 1); jump_eq('dc_turn_1h')
    set_var(0x5015, 1); jump('main_loop')
    label('dc_turn_1h')
    set_var(0x5015, 0); jump('main_loop')

    label('toggle_autorun')
    set_cursor_row('ar', 3)
    cmp_var(0x500F, 1); jump_eq('ar_turn_off')
    set_var(0x500F, 1); jump('main_loop')
    label('ar_turn_off')
    set_var(0x500F, 0); jump('main_loop')

    label('toggle_infrepel')
    # Row index = 2 (Season + Day Cycle) + (has_pc != 0) + (has_shoes != 0)
    cmp_var(0x8027, 0); jump_eq('ir_cur_nopc')
    cmp_var(0x8028, 0); jump_eq('ir_cur_pc_noshoes')
    set_var(0x8026, 4); jump('ir_cur_done')
    label('ir_cur_pc_noshoes')
    set_var(0x8026, 3); jump('ir_cur_done')
    label('ir_cur_nopc')
    cmp_var(0x8028, 0); jump_eq('ir_cur_nopc_noshoes')
    set_var(0x8026, 3); jump('ir_cur_done')
    label('ir_cur_nopc_noshoes')
    set_var(0x8026, 2)
    label('ir_cur_done')
    cmp_var(0x5011, 1); jump_eq('ir_turn_off')
    set_var(0x5011, 1); jump('main_loop')
    label('ir_turn_off')
    set_var(0x5011, 0); jump('main_loop')

    label('season_menu')
    set_cursor_row('season', 1)
    set_var(0x8024, 0)
    msg(52)                          # "Choose a season (applies on next area change)."
    set_var(0x8025, 0)
    list_create(0x8024, 0x8025)
    list_add(53, 0)                  # Auto (DS Clock)
    list_add(54, 1)                  # Spring
    list_add(55, 2)                  # Summer
    list_add(56, 3)                  # Autumn
    list_add(57, 4)                  # Winter
    list_add(58, 5)                  # Back
    emit(struct.pack('<H', 0x00B0))  # ListMenuShow
    emit(struct.pack('<H', 0x003F))  # CloseMessage

    cmp_var(0x8025, 0); jump_eq('set_s0')
    cmp_var(0x8025, 1); jump_eq('set_s1')
    cmp_var(0x8025, 2); jump_eq('set_s2')
    cmp_var(0x8025, 3); jump_eq('set_s3')
    cmp_var(0x8025, 4); jump_eq('set_s4')
    jump('main_loop')                # Back (5) or B-cancel (0xFFFE)

    for sv in range(5):
        label(f'set_s{sv}')
        set_var(0x5014, sv)
        jump('main_loop')

    label('do_close')
    set_var(0x8026, 0)
    set_var(0x8027, 0)
    set_var(0x8028, 0)
    emit(struct.pack('<HHH', 0x0030, 0x002F, 0x0002))  # CloseWait, UnlockAll, End

    # Resolve all relative 32-bit jump offsets
    for patch_pos, target_lbl in fixups:
        next_ip = s10091_base + patch_pos + 4
        rel = labels[target_lbl] - next_ip
        struct.pack_into('<i', buf, patch_pos, rel)

    out = bytearray()
    out.extend(struct.pack('<IIH', 0x001E, s10091_base - 8, 0xFD13))
    out.extend(orig_1244[6:])
    assert len(out) == s10091_base
    out.extend(buf)
    return bytes(out)


FAST_POKECENTER_SCRIPT_IDX = 1231


def build_fast_pokecenter_script(orig_1231: bytes) -> bytes:
    """Fast Pokémon Center: patch the Nurse script (script 1 in a/0/5/6[1231], shared by every
    Unova & Johto Pokémon Center) so talking to the Nurse heals immediately.

    Zero-shift design: five in-place jump/call detours inside script 1, file length unchanged.
    Skipped: the greeting (time-of-day / birthday / first-visit / Trainer Card variants), the
    "rest your Pokémon?" Yes/No, the player's Poké Ball hand-off animations, "OK, I'll take
    your Pokémon...", "Thank you for waiting..." and the Nurse's farewell bow.
    Kept: the healing-machine sequence & jingle (0x0635), PokePartyRecoverAll (Nuzlocke's
    skip-the-dead hook still applies), RecordAdd(0xB), the one-time Pokérus notice and the
    v4078 / v5004 bookkeeping. Ends with a single "We hope to see you again!" line.
    """
    assert len(orig_1231) == 4328, f'Unexpected a/0/5/6[1231] len {len(orig_1231)}'
    assert orig_1231[:8] == bytes.fromhex('3e0300006c060000'), f'Unexpected 1231 header: {orig_1231[:8].hex()}'
    expected = {
        # ActorPauseAll; SEPlay(0x547); ActorSetEyeToEye; CMD_CE(v8021) <- detour 1 here
        0x0342: '2e00a60047057400ce002180',
        # PlayerSetSpecialSequence(0x40); ActorCmdExec(0xFF, ...) <- detour 2 (skip hand-off + msg 6)
        0x0414: '75004000 6400ff00',
        # VMCall heal sub; PokePartyRecoverAll; RecordAdd(0xB, 1); MsgActorClose <- detour 3 after RecordAdd
        0x043A: '0400f5010000 0401 27020b000100 3e00 75004000',
        # MsgActor(0x400, 7); VMCall farewell (bow + msg 8) <- detour 4
        0x049B: '3d000004070000000000 0400db000000',
        # Farewell tail: MsgActor(0x400, 8); InputWaitLast; MsgActorClose; VMReturn
        0x0590: '3d000004080000000000 3200 3e00 0500',
        # Heal sub: WorkSetConst(v8029, 0) ... PokecenPlayHealingSequence ... VMReturn
        0x0635: '28002980 0000',
        # Pokérus check entry
        0x045C: '0001 2080',
    }
    for off, hx in expected.items():
        exp = bytes.fromhex(hx.replace(' ', ''))
        assert orig_1231[off:off + len(exp)] == exp, (
            f'Unexpected a/0/5/6[1231]@{off:#06x}: {orig_1231[off:off + len(exp)].hex()} != {exp.hex()}'
        )

    buf = bytearray(orig_1231)

    def jump(at: int, target: int) -> None:
        struct.pack_into('<Hi', buf, at, 0x001E, target - (at + 6))

    def call(at: int, target: int) -> None:
        struct.pack_into('<Hi', buf, at, 0x0004, target - (at + 6))

    jump(0x034A, 0x03F1)   # skip greeting & Yes/No -> v4078 / v5004 setup
    jump(0x0414, 0x043A)   # skip player hand-off animation & "OK, I'll take your Pokémon"
    jump(0x0448, 0x045C)   # skip MsgActorClose & player return animation -> Pokérus check
    call(0x049B, 0x0590)   # "We hope to see you again!" (no "Thank you for waiting", no bow)
    jump(0x04A1, 0x04AB)   # -> StackPop(v5004); finish
    assert len(buf) == len(orig_1231)
    return bytes(buf)


BLACKOUT_FOLLOWER_SCRIPT_IDX = 1230

HEAL_FOLLOWER_RECALL_SCRIPT_IDXS = (
    124, 240, 522, 644, 656, 672, 688, 776, 780, 856, 880,
    890, 952, 1054, 1152, 1162, 1239, 1280, 1281, 1603, 1653, 1747,
)

# Exact overworld party-heal bytecode sequences shared across BW2 (a/0/5/6) and BW1 (a/0/5/7).
_FOLLOWER_HEAL_PATTERNS = (
    # FadeEx(3,0,16,2); FadeExWait; PokemonPartyRecoverAll; MEPlay(0x514); MEWait; FadeEx(3,16,0,2); FadeExWait
    bytes.fromhex('b3000300000010000200b4000401a9001405aa00b3000300100000000200b400'),
    # FadeEx(3,0,16,2); FadeExWait; ActorMessageClose; MEPlay(0x514); MEWait; PokemonPartyRecoverAll; FadeEx(3,16,0,2); FadeExWait
    bytes.fromhex('b3000300000010000200b4003e00a9001405aa000401b3000300100000000200b400'),
    # SEPlay(0x56f); SEWait; PokemonPartyRecoverAll
    bytes.fromhex('a6006f05a8000401'),
    # PokemonPartyRecoverAll; SEPlay(0x56f); SEWait
    bytes.fromhex('0401a6006f05a800'),
)


def patch_blackout_follower_recall(orig: bytes) -> bytes:
    """Keep the follower in its Poké Ball during Pokémon Center blackout recovery
    (BB2 a/0/5/6[1230] and BW1 a/0/5/7[854]): PokemonPartyRecoverAll runs at 0x0072 before
    PokecenPlayHealingSequence at 0x015A, so wrap 0x0060..0x0111 with v5004 push/set/pop."""
    exp_sub = bytes.fromhex('270021800200')  # WorkSub(0x8021, 2)
    exp_clr = bytes.fromhex('280020800000')  # WorkSetConst(0x8020, 0)
    assert orig[0x0060:0x0066] == exp_sub, f'Unexpected blackout script@0x0060: {orig[0x0060:0x0066].hex()}'
    assert orig[0x0111:0x0117] == exp_clr, f'Unexpected blackout script@0x0111: {orig[0x0111:0x0117].hex()}'
    out = bytearray(orig)
    if len(out) & 1:
        out.append(0)
    push_off = len(out)
    out.extend(struct.pack('<HHHHH', 0x0009, 0x5004, 0x0028, 0x5004, 1))
    out.extend(exp_sub)
    out.extend(struct.pack('<H', 0x0005))  # VMReturn
    pop_off = len(out)
    out.extend(struct.pack('<HH', 0x000A, 0x5004))
    out.extend(exp_clr)
    out.extend(struct.pack('<H', 0x0005))  # VMReturn
    out[0x0060:0x0066] = struct.pack('<Hi', 0x0004, push_off - 0x0066)
    out[0x0111:0x0117] = struct.pack('<Hi', 0x0004, pop_off - 0x0117)
    return bytes(out)


def patch_heal_follower_recall(orig: bytes) -> bytes:
    """Zero-shift detour wrapping overworld fade/chime party heals (Mom, Doctors, Nurses,
    healing beds, rest houses, NPC healers) so the follower returns to its Poké Ball before
    healing and pops back out afterward while preserving any prior EventWork 0x5004 state."""
    out = bytearray(orig)
    orig_len = len(orig)
    patched = False
    for pat in _FOLLOWER_HEAL_PATTERNS:
        pos = 0
        pat_len = len(pat)
        while True:
            idx = out.find(pat, pos, orig_len)
            if idx < 0:
                break
            if len(out) & 1:
                out.append(0)
            helper_off = len(out)
            # Push v5004; if v5004 == 0, set v5004 = 1 and wait 8 frames for recall VFX;
            # run original heal sequence; pop v5004; return.
            out.extend(struct.pack('<HH', 0x0009, 0x5004))        # VMStackPush(0x5004)
            out.extend(struct.pack('<HHH', 0x0019, 0x5004, 0))    # WorkCmpConst(0x5004, 0)
            out.extend(struct.pack('<HBi', 0x001F, 5, 10))        # VMJumpIf(CMP_NE, +10)
            out.extend(struct.pack('<HHH', 0x0028, 0x5004, 1))    # WorkSetConst(0x5004, 1)
            out.extend(struct.pack('<HH', 0x0003, 8))             # VMSleep(8)
            out.extend(pat)
            out.extend(struct.pack('<HH', 0x000A, 0x5004))        # VMStackPop(0x5004)
            out.extend(struct.pack('<H', 0x0005))                 # VMReturn
            call_bytes = struct.pack('<Hi', 0x0004, helper_off - (idx + 6))
            if pat_len >= 12:
                jump_over = struct.pack('<Hi', 0x001E, pat_len - 12)
                out[idx:idx + pat_len] = call_bytes + jump_over + b'\x00' * (pat_len - 12)
            else:
                out[idx:idx + pat_len] = call_bytes + b'\x00' * (pat_len - 6)
            patched = True
            pos = idx + pat_len
    assert patched, 'Expected at least one overworld heal sequence to patch'
    return bytes(out)


def remove_mom_key_gift(orig_856: bytes) -> bytes:
    """Drop the Easy/Challenge Key gift and difficulty picker Mom adds before you leave home
    (a/0/5/6[856] @ 0x0308..0x0363): difficulty is chosen on New Game and locked to the save.
    A jump to the walk-out keeps every offset."""
    assert len(orig_856) == 3784, f'Unexpected a/0/5/6[856] len {len(orig_856)}'
    gift = bytes.fromhex('3c 00 00 04 37 00 00 00 01 00 00 00 3f 00 b0 02 00 00 b0 02 01 00')
    assert orig_856[0x0308:0x031E] == gift, f'Unexpected a/0/5/6[856]@0x0308 key gift: {orig_856[0x0308:0x031E].hex()}'
    assert orig_856[0x0363:0x0365] == b'\x4f\x02', f'Unexpected a/0/5/6[856]@0x0363 walk-out: {orig_856[0x0363:0x0365].hex()}'
    out = bytearray(orig_856)
    out[0x0308:0x030E] = struct.pack('<Hi', 0x001E, 0x0363 - 0x030E)  # VMJump
    return bytes(out)


def build_wii_cheat_menu_script(orig_856: bytes) -> bytes:
    """Patch Aspertia Home Wii cheat menu (script 5 in a/0/5/6[856]) to add an
    'Infinite Repel: OFF/ON' toggle (EventWork 0x5017) right below 'Egg Move Relearner: OFF/ON'.

    Zero-shift detour design: preserves all existing script headers, body offsets, and trailing
    movement tables verbatim by patching two 6-byte Jumps at 0x08B3 and 0x098A to appended code
    at offset len(orig_856) = 0x0EC8.
      - Toggling Infinite Repel ON  sets EventWork 0x5017 = 1 (shows Infinite Repel in SELECT menu).
      - Toggling Infinite Repel OFF sets EventWork 0x5017 = 0 AND clears 0x5011 = 0 (deactivates).
    """
    assert len(orig_856) == 3784, f'Unexpected a/0/5/6[856] len {len(orig_856)}'
    exp_list = bytes.fromhex(
        '19 00 8a 50 01 00 1f 00 01 0e 00 00 00 '
        'af 00 4f 00 ff ff 09 00 1e 00 08 00 00 00 '
        'af 00 50 00 ff ff 09 00'
    )
    assert orig_856[0x08B3:0x08D6] == exp_list, (
        f'Unexpected a/0/5/6[856]@0x08B3 Egg Move Relearner list block: {orig_856[0x08B3:0x08D6].hex()}'
    )
    exp_disp = bytes.fromhex('19 00 25 80 09 00 1f 00 01 6d 03 00 00')
    assert orig_856[0x098A:0x0997] == exp_disp, (
        f'Unexpected a/0/5/6[856]@0x098A Egg Move Relearner dispatch block: {orig_856[0x098A:0x0997].hex()}'
    )

    out = bytearray(orig_856)
    ext_base = len(orig_856)  # 0x0EC8
    buf = bytearray()
    labels: dict[str, int] = {
        'wii_menu_loop':     0x089F,
        'wii_after_toggles': 0x08D6,
        'wii_do_exit':       0x0997,
        'wii_toggle_emr':    0x0D04,
    }
    fixups: list[tuple[int, str]] = []

    def cur_abs() -> int:
        return ext_base + len(buf)

    def label(name: str) -> None:
        assert name not in labels
        labels[name] = cur_abs()

    def emit(b: bytes) -> None:
        buf.extend(b)

    def set_var(var_id: int, val: int) -> None:
        emit(struct.pack('<HHH', 0x0028, var_id, val))

    def cmp_var(var_id: int, val: int) -> None:
        emit(struct.pack('<HHH', 0x0019, var_id, val))

    def list_add(msg_id: int, ret_val: int) -> None:
        emit(struct.pack('<HHHH', 0x00AF, msg_id, 0xFFFF, ret_val))

    def jump(target: str) -> None:
        emit(struct.pack('<H', 0x001E))
        fixups.append((len(buf), target))
        emit(b'\x00\x00\x00\x00')

    def jump_eq(target: str) -> None:
        emit(struct.pack('<HB', 0x001F, 0x01))
        fixups.append((len(buf), target))
        emit(b'\x00\x00\x00\x00')

    label('wii_add_toggles')
    cmp_var(0x508A, 1); jump_eq('emr_on')
    list_add(79, 9); jump('emr_done')
    label('emr_on'); list_add(80, 9)
    label('emr_done')
    cmp_var(0x5017, 1); jump_eq('ir_on')
    list_add(81, 10); jump('ir_done')
    label('ir_on'); list_add(82, 10)
    label('ir_done')
    jump('wii_after_toggles')

    label('wii_dispatch_toggles')
    cmp_var(0x8025, 9); jump_eq('wii_toggle_emr')
    cmp_var(0x8025, 10); jump_eq('wii_toggle_ir')
    jump('wii_do_exit')

    label('wii_toggle_ir')
    cmp_var(0x5017, 1); jump_eq('wii_ir_off')
    set_var(0x5017, 1)
    jump('wii_menu_loop')
    label('wii_ir_off')
    set_var(0x5017, 0)
    set_var(0x5011, 0)
    jump('wii_menu_loop')

    for patch_pos, target_lbl in fixups:
        next_ip = ext_base + patch_pos + 4
        rel = labels[target_lbl] - next_ip
        struct.pack_into('<i', buf, patch_pos, rel)

    out[0x08B3:0x08B9] = struct.pack('<Hi', 0x001E, labels['wii_add_toggles'] - 0x08B9)
    out[0x098A:0x0990] = struct.pack('<Hi', 0x001E, labels['wii_dispatch_toggles'] - 0x0990)
    out.extend(buf)
    return bytes(out)

def blz_decompress(raw: bytes) -> bytes:
    """Standard NDS MIi_UncompressBackward (handles non-0xFF padding bytes)."""
    size_and_top, extra = struct.unpack_from('<II', raw, len(raw) - 8)
    top = size_and_top >> 24
    bottom = size_and_top & 0xFFFFFF
    out_len = len(raw) + extra
    out = bytearray(out_len)
    pe = len(raw) - bottom
    out[:pe] = raw[:pe]
    src, dst = len(raw) - top, out_len
    while src > pe:
        src -= 1
        fl = raw[src]
        for _ in range(8):
            if src <= pe:
                break
            if fl & 0x80:
                src -= 2
                b1, b2 = raw[src + 1], raw[src]
                ln = (b1 >> 4) + 3
                dp = (((b1 & 0xF) << 8) | b2) + 3
                for _ in range(ln):
                    dst -= 1
                    out[dst] = out[dst + dp]
            else:
                src -= 1
                dst -= 1
                out[dst] = raw[src]
            fl <<= 1
    return bytes(out)


def encode_thumb_bl(src_addr: int, dst_addr: int) -> bytes:
    """Encode a 32-bit Thumb-1 BL instruction from src_addr to dst_addr."""
    disp = dst_addr - (src_addr + 4)
    assert -(1 << 22) <= disp < (1 << 22), f'BL out of range: {src_addr:#x} -> {dst_addr:#x} (disp={disp:#x})'
    assert (disp & 1) == 0, f'BL unaligned disp {disp:#x}'
    hi = 0xF000 | ((disp >> 12) & 0x7FF)
    lo = 0xF800 | ((disp >> 1) & 0x7FF)
    return struct.pack('<HH', hi, lo)


def decode_thumb_bl(src_addr: int, raw4: bytes) -> int:
    h1, h2 = struct.unpack('<HH', raw4)
    assert (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800, f'Not a Thumb BL at {src_addr:#x}: {raw4.hex()}'
    imm_hi = h1 & 0x7FF
    if imm_hi & 0x400:
        imm_hi -= 0x800
    imm_lo = h2 & 0x7FF
    return src_addr + 4 + ((imm_hi << 12) | (imm_lo << 1))


def encode_thumb_safe_jump(entry_addr: int, dst_addr: int) -> bytes:
    """Encode a 16-byte register/stack-preserving Thumb-1 jump for a 4-byte-aligned function entry."""
    assert (entry_addr & 3) == 0, f'Entry hook must be 4-byte aligned: {entry_addr:#x}'
    return struct.pack('<6HI', 0xB401, 0x4802, 0x4684, 0xBC01, 0x4760, 0x46C0, dst_addr | 1)


def remap_ow_target(addr: int) -> int:
    """Relocate a BB2 v1.0.9 Overworld Encounters code/data/BSS address to its BB2 v1.1.0 location."""
    if OW_OLD_AL6_BASE <= addr < OW_OLD_AL6_BASE + OW_AL6_SIZE:
        return (addr - OW_OLD_AL6_BASE) + OW_NEW_AL6_BASE
    if OW_OLD_AL7_BASE <= addr < OW_OLD_AL7_BASE + OW_AL7_SIZE:
        return (addr - OW_OLD_AL7_BASE) + OW_NEW_AL7_BASE
    if OW_OLD_BSS_BASE <= addr < OW_OLD_BSS_BASE + OW_BSS_SIZE:
        return (addr - OW_OLD_BSS_BASE) + OW_NEW_BSS_BASE
    if addr == CLEAN_WILD_BATTLE_FN:
        return COL_WILD_BATTLE_HOOK
    if addr in OW_AL4_V9_TO_V10:
        return OW_AL4_V9_TO_V10[addr]
    # Ensure no unmapped v1.0.9 Autoload[4] reference slips through!
    assert not (0x021FD080 <= addr < 0x02221680), f'Unmapped v1.0.9 AL4/OW address {addr:#010x}!'
    return addr


def relocate_ow_segment(raw: bytes, old_base: int, new_base: int) -> tuple[bytes, int, int]:
    """Relocate all Thumb BL instructions and PC-relative literal pool pointers in an OW segment."""
    buf = bytearray(raw)
    sz = len(buf)
    assert (old_base & 3) == 0 and (new_base & 3) == 0

    # 1. Identify all literal pool word addresses referenced by ldr rN, [pc, #imm]
    lit_words = set()
    for off in range(0, sz - 1, 2):
        h = struct.unpack_from('<H', buf, off)[0]
        if (h & 0xF800) == 0x4800:
            t = ((old_base + off + 4) & ~3) + ((h & 0xFF) << 2)
            if old_base <= t <= old_base + sz - 4:
                lit_words.add(t - old_base)

    # 2. Relocate all Thumb BL instructions outside literal pools
    bl_count = 0
    for off in range(0, sz - 3, 2):
        if off in lit_words or (off - 2) in lit_words:
            continue
        h1, h2 = struct.unpack_from('<HH', buf, off)
        if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
            old_t = decode_thumb_bl(old_base + off, bytes(buf[off:off + 4]))
            new_t = remap_ow_target(old_t)
            buf[off:off + 4] = encode_thumb_bl(new_base + off, new_t)
            assert decode_thumb_bl(new_base + off, bytes(buf[off:off + 4])) == new_t
            bl_count += 1

    # 3. Relocate all 32-bit addresses inside literal pools
    ptr_relocs = 0
    for off in sorted(lit_words):
        v = struct.unpack_from('<I', buf, off)[0]
        thumb = v & 1
        a = v & ~1
        if 0x01FF8000 <= a < 0x02400000:
            new_a = remap_ow_target(a)
            if new_a != a:
                struct.pack_into('<I', buf, off, new_a | thumb)
                ptr_relocs += 1

    return bytes(buf), bl_count, ptr_relocs


def apply_bps_patch(src_path: str, bps_path: str, dst_path: str, expected_sha256: str | None = None) -> None:
    """Apply a BPS1 binary patch (pure Python, no external flips required) with SHA-256 cache check."""
    if os.path.exists(dst_path) and expected_sha256:
        h = hashlib.sha256()
        with open(dst_path, 'rb') as f:
            for chunk in iter(lambda: f.read(1 << 20), b''):
                h.update(chunk)
        if h.hexdigest() == expected_sha256:
            print(f'  Reusing cached {dst_path} (SHA-256 verified)')
            return

    with open(src_path, 'rb') as f:
        src = f.read()
    with open(bps_path, 'rb') as f:
        patch = f.read()
    assert patch[:4] == b'BPS1', f'Invalid BPS header in {bps_path}'

    pos = 4
    def read_num() -> int:
        nonlocal pos
        data = 0
        shift = 1
        while True:
            x = patch[pos]
            pos += 1
            data += (x & 0x7F) * shift
            if x & 0x80:
                return data
            shift <<= 7
            data += shift

    src_sz = read_num()
    dst_sz = read_num()
    meta_sz = read_num()
    pos += meta_sz
    assert src_sz == len(src), f'BPS source size mismatch: {src_sz} != {len(src)}'

    end_pos = len(patch) - 12
    dst = bytearray(dst_sz)
    out_off = 0
    src_rel = 0
    dst_rel = 0
    while pos < end_pos:
        cmd = read_num()
        action = cmd & 3
        length = (cmd >> 2) + 1
        if action == 0:  # SourceRead
            dst[out_off:out_off + length] = src[out_off:out_off + length]
            out_off += length
        elif action == 1:  # TargetRead
            dst[out_off:out_off + length] = patch[pos:pos + length]
            pos += length
            out_off += length
        elif action == 2:  # SourceCopy
            d = read_num()
            src_rel += -(d >> 1) if (d & 1) else (d >> 1)
            dst[out_off:out_off + length] = src[src_rel:src_rel + length]
            src_rel += length
            out_off += length
        else:  # TargetCopy
            d = read_num()
            dst_rel += -(d >> 1) if (d & 1) else (d >> 1)
            for _ in range(length):
                dst[out_off] = dst[dst_rel]
                out_off += 1
                dst_rel += 1

    assert out_off == dst_sz, f'BPS output size mismatch: {out_off} != {dst_sz}'
    actual_sha = hashlib.sha256(dst).hexdigest()
    if expected_sha256:
        assert actual_sha == expected_sha256, (
            f'BPS output SHA-256 mismatch: {actual_sha} != {expected_sha256}'
        )
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with open(dst_path, 'wb') as f:
        f.write(dst)
    print(f'  Applied {bps_path} -> {dst_path} ({len(dst):,} B, SHA-256 verified)')


def remap_def_move_addr(addr: int, def_moves_base: int = DEF_MOVES_BASE) -> int:
    """Relocate a Definitive Edition move-handler/table address to def_moves_base."""
    for name, _, _, old_base, sz, rel_off, _, _, _, _ in DEF_MOVE_BLOBS:
        if old_base <= addr < old_base + sz:
            return (addr - old_base) + (def_moves_base + rel_off)
        if name == 'DEF_AL13_TMTBL' and addr == old_base + sz:
            return (def_moves_base + rel_off) + sz
    assert not (DEF_CUSTOM_RAM_LO <= addr < DEF_CUSTOM_RAM_HI), (
        f'Unmapped Definitive custom RAM address {addr:#010x} (belongs to non-move feature)!'
    )
    return addr


def relocate_def_move_blob(raw: bytes, old_base: int, new_base: int,
                           code_start: int, code_end: int,
                           def_moves_base: int = DEF_MOVES_BASE) -> tuple[bytes, int, int]:
    """Relocate Thumb BL instructions and literal pool pointers inside a Definitive move blob."""
    buf = bytearray(raw)
    sz = len(buf)
    assert (old_base & 3) == 0 and (new_base & 3) == 0

    lit_words = set()
    for off in range(code_start, code_end - 1, 2):
        h = struct.unpack_from('<H', buf, off)[0]
        if (h & 0xF800) == 0x4800:
            t = ((old_base + off + 4) & ~3) + ((h & 0xFF) << 2)
            if old_base <= t <= old_base + sz - 4:
                lit_words.add(t - old_base)

    bl_count = 0
    for off in range(code_start, code_end - 3, 2):
        if off in lit_words or (off - 2) in lit_words:
            continue
        h1, h2 = struct.unpack_from('<HH', buf, off)
        if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
            old_t = decode_thumb_bl(old_base + off, bytes(buf[off:off + 4]))
            new_t = remap_def_move_addr(old_t, def_moves_base=def_moves_base)
            buf[off:off + 4] = encode_thumb_bl(new_base + off, new_t)
            assert decode_thumb_bl(new_base + off, bytes(buf[off:off + 4])) == new_t
            bl_count += 1

    ptr_relocs = 0
    for off in sorted(lit_words):
        v = struct.unpack_from('<I', buf, off)[0]
        thumb = v & 1
        a = v & ~1
        if 0x01FF8000 <= a < 0x02400000:
            new_a = remap_def_move_addr(a, def_moves_base=def_moves_base)
            if new_a != a:
                struct.pack_into('<I', buf, off, new_a | thumb)
                ptr_relocs += 1

    return bytes(buf), bl_count, ptr_relocs


def build_definitive_moves_al8(segs_def: list, def_moves_base: int = DEF_MOVES_BASE) -> bytearray:
    """Extract and relocate the 6 self-contained Definitive Edition move/TM blobs into Autoload[8]."""
    al8_image = bytearray(DEF_MOVES_TOTAL_SIZE)
    for name, seg_idx, src_off, old_base, sz, rel_off, c_start, c_end, exp_bls, exp_ptrs in DEF_MOVE_BLOBS:
        new_base = def_moves_base + rel_off
        seg_addr, seg_data, _, _ = segs_def[seg_idx]
        assert seg_addr + src_off == old_base, f'{name}: expected {old_base:#x}, got {seg_addr + src_off:#x}'
        raw = bytes(seg_data[src_off : src_off + sz])
        assert len(raw) == sz, f'{name}: truncated blob {len(raw):#x} < {sz:#x}'
        rel, bl_cnt, ptr_cnt = relocate_def_move_blob(raw, old_base, new_base, c_start, c_end, def_moves_base=def_moves_base)
        assert bl_cnt == exp_bls and ptr_cnt == exp_ptrs, (
            f'{name}: unexpected relocs (bls={bl_cnt} vs {exp_bls}, ptrs={ptr_cnt} vs {exp_ptrs})'
        )
        al8_image[rel_off : rel_off + sz] = rel
        print(f'  Relocated {name:14s}: {old_base:#010x} -> {new_base:#010x} ({sz:#05x} B, {bl_cnt} BLs, {ptr_cnt} ptrs)')
    return al8_image


def load_transitions_v28_data() -> dict:
    """Load the clean-room BB2 Transitions V28 bundle (125 a/1/1/6[310..434] assets + sparse OV 36/146 diffs)."""
    with open(TRANSITIONS_V28_PATH, 'rb') as f:
        raw = f.read()
    assert raw[:8] == b'BB2TRV28', f'Unexpected Transitions V28 magic in {TRANSITIONS_V28_PATH}'
    ver, flags = struct.unpack_from('<II', raw, 8)
    assert ver == 1 and flags == 0, f'Unsupported Transitions V28 version={ver} flags={flags}'
    data = lzma.decompress(raw[16:])
    pos = 0
    ov36_sha = data[pos : pos + 32].hex()
    ov146_sha = data[pos + 32 : pos + 64].hex()
    added_sha = data[pos + 64 : pos + 96].hex()
    pos += 96

    def read_hunks() -> list[tuple[int, bytes, bytes]]:
        nonlocal pos
        (cnt,) = struct.unpack_from('<I', data, pos)
        pos += 4
        out = []
        for _ in range(cnt):
            off, ln = struct.unpack_from('<II', data, pos)
            pos += 8
            old_b = data[pos : pos + ln]
            pos += ln
            new_b = data[pos : pos + ln]
            pos += ln
            out.append((off, old_b, new_b))
        return out

    ov36_hunks = read_hunks()
    ov146_hunks = read_hunks()
    (file_cnt,) = struct.unpack_from('<I', data, pos)
    pos += 4
    added_files: list[bytes] = []
    h_added = hashlib.sha256()
    for _ in range(file_cnt):
        (ln,) = struct.unpack_from('<I', data, pos)
        pos += 4
        blob = data[pos : pos + ln]
        pos += ln
        h_added.update(struct.pack('<I', ln))
        h_added.update(blob)
        added_files.append(blob)
    assert pos == len(data), f'Trailing bytes in {TRANSITIONS_V28_PATH}'
    assert file_cnt == 125 and h_added.hexdigest() == added_sha, 'Transitions V28 asset checksum mismatch!'
    return {
        'ov36_sha256': ov36_sha,
        'ov146_sha256': ov146_sha,
        'added_sha256': added_sha,
        'ov36_hunks': ov36_hunks,
        'ov146_hunks': ov146_hunks,
        'added_files': added_files,
    }


def apply_transitions_v28_overlay(
    data: bytearray,
    clean_ov: bytes,
    hunks: list[tuple[int, bytes, bytes]],
    expected_v28_sha256: str,
    ram_addr: int,
    ov_id: int,
) -> int:
    """Apply Transitions V28 sparse overlay hunks with strict 0-conflict & SHA-256 verification."""
    assert len(data) == len(clean_ov), f'OV {ov_id} length mismatch for Transitions V28'
    v28_check = bytearray(clean_ov)
    total = 0
    for off, old_b, new_b in hunks:
        ln = len(new_b)
        assert clean_ov[off : off + ln] == old_b, f'Clean OV {ov_id} mismatch at {ram_addr + off:#010x}'
        for k in range(ln):
            assert data[off + k] == old_b[k], (
                f'OV {ov_id} conflict with Transitions V28 at {ram_addr + off + k:#010x}!'
            )
        data[off : off + ln] = new_b
        v28_check[off : off + ln] = new_b
        total += ln
    assert hashlib.sha256(bytes(v28_check)).hexdigest() == expected_v28_sha256, (
        f'Transitions V28 OV {ov_id} SHA-256 verification failed!'
    )
    return total


def load_ost_patch_data() -> dict:
    """Parse the embedded JSON data payloads from patches/nds/upstream/bb2-ost-patch/index.html.

    Handles the multi-version OST format (deflate-compressed sharedAudio() tail,
    GLADIO SSEQ 1292 bank, Johto Gym Leaders SSEQ 2439, and 9-STRM removal chain).
    Resolves ost_c['v11']['arm'] / ['newArmHash'] through musicArms -> testArms -> cleanArms.
    """
    with open(OST_HTML_PATH, 'r', encoding='utf-8') as f:
        html = f.read()
    script = html[html.rfind('<script>'):]
    dec = json.JSONDecoder()

    def raw_json_after(marker: str, start: int = 0):
        idx = script.index(marker, start) + len(marker)
        return dec.raw_decode(script, idx)

    ost_c, _ = raw_json_after('const C=')

    # Multi-version OST extensions (Gladion + Johto + 9-STRM removal + sharedAudio)
    if 'const GLADIO=' in script:
        gi = script.index('const GLADIO=') + len('const GLADIO=')
        gj = script.index(';\nfunction gladioPWT', gi)
        gladio_raw = re.sub(r'(\{|,)\s*([a-zA-Z_]\w*)\s*:', r'\1"\2":', script[gi:gj])
        ost_c['_gladio'] = json.loads(gladio_raw)

        ce_start = script.index('const CURRENT_ENGINE = (() => {')
        ce_c, _ = raw_json_after('const C=', ce_start)
        ost_c['_shared_data'] = ce_c['data']
        m_splices = re.search(r'for\(const \[offset,dest,size\] of (\[\[.*?\]\])\)', script)
        assert m_splices, f'Could not parse sharedAudio splice table from {OST_HTML_PATH}'
        ost_c['_shared_splices'] = json.loads(m_splices.group(1))

        music_arms, _ = raw_json_after('const musicArms=')
        test_arms, _ = raw_json_after('const testArms=')
        removals, rem_end = raw_json_after('const removals=')
        clean_arms, _ = raw_json_after('cleanArms=', rem_end)
        ost_c['_removals'] = removals

        # Walk the v11 ARM9 patch chain: v11 -> musicArms (Johto+Gladion) -> testArms -> cleanArms (-9 STRMs)
        k0 = ost_c['v11']['newArmHash']
        assert k0 in music_arms, f'v11 ARM9 {k0} missing from musicArms'
        k1, _ = music_arms[k0]
        assert k1 in test_arms, f'musicArms {k1} missing from testArms'
        k2, _ = test_arms[k1]
        assert k2 in clean_arms, f'testArms {k2} missing from cleanArms'
        k3, arm3_b64 = clean_arms[k2]
        ost_c['v11']['arm'] = arm3_b64
        ost_c['v11']['newArmHash'] = k3

    return ost_c


def build_ost_pwt(ost_c: dict) -> bytes:
    """Build verified a/2/4/7 (PWT music table) with Gladion (1292) & Johto Gym Leaders (2439)."""
    orig_pwt = base64.b64decode(ost_c['pwt'])
    assert hashlib.sha256(orig_pwt).hexdigest() == ost_c['newPWTHash']
    pwt = bytearray(orig_pwt)
    assert pwt[:4] == b'NARC' and len(pwt) == 3500
    gladio = ost_c.get('_gladio')
    if gladio is not None:
        o = 60 + 16 * gladio['pwt']
        assert struct.unpack_from('<HHHH', pwt, o) == (17, 8388, 10, 65280), 'Unexpected Gladion PWT entry'
        struct.pack_into('<H', pwt, o + 10, gladio['id'])
        # Johto Gym Leaders (entries 27..34 -> SSEQ 2439)
        for i in range(27, 35):
            t = 60 + 16 * i
            assert struct.unpack_from('<H', pwt, t + 2)[0] == 232 + i
            assert struct.unpack_from('<H', pwt, t + 10)[0] == 1247
            struct.pack_into('<H', pwt, t + 10, 2439)
    return bytes(pwt)


def _apply_ost_gladio_sdat(old: bytes, gladio: dict) -> bytes:
    """Append Gladion's dedicated SSEQ/SBNK/SWAR (ID 1292) to compacted SDAT."""
    fo, po, io = struct.unpack_from('<I', old, 32)[0], struct.unpack_from('<I', old, 40)[0], struct.unpack_from('<I', old, 24)[0]
    start = po + 16
    meta = old[:start]
    n = struct.unpack_from('<I', meta, fo + 8)[0]
    gid = gladio['id']
    assert meta[:4] == b'SDAT' and struct.unpack_from('<I', meta, 8)[0] == len(old)
    assert meta[io + 60 : io + 64] == b'B2CT' and fo + 12 + n * 16 <= po and n + 3 < 65535

    def table(k: int) -> int:
        return io + struct.unpack_from('<I', meta, io + 8 + 4 * k)[0]

    seq = io + 72 + (gid - 996) * 12
    bank = table(2) + 8 + (gid - 309) * 12
    wave = table(3) + 8 + (gid - 309) * 4
    assert seq + 12 <= table(1) and bank + 12 <= table(3) and wave + 4 <= table(4)
    assert struct.unpack_from('<I', meta, seq)[0] == 0xFFFFFFFF
    assert struct.unpack_from('<I', meta, bank)[0] == 0xFFFFFFFF
    assert struct.unpack_from('<I', meta, wave)[0] == 0xFFFFFFFF

    assets = [base64.b64decode(a['data']) for a in gladio['assets']]
    for k, a in enumerate(assets):
        assert len(a) == gladio['assets'][k]['size']
        assert hashlib.sha256(a).hexdigest() == gladio['assets'][k]['hash']

    shift = 64
    newpo = po + shift
    M = bytearray(start + shift)
    M[:po] = meta[:po]
    M[newpo : newpo + (start - po)] = meta[po:start]
    for k in range(n):
        a, sz = struct.unpack_from('<II', meta, fo + 12 + k * 16)
        if sz:
            assert a >= start and a + sz <= len(old)
            struct.pack_into('<I', M, fo + 12 + k * 16, a + shift)
    struct.pack_into('<I', M, fo + 4, struct.unpack_from('<I', meta, fo + 4)[0] + shift)
    struct.pack_into('<I', M, fo + 8, n + 3)
    struct.pack_into('<I', M, 36, struct.unpack_from('<I', meta, 36)[0] + shift)
    struct.pack_into('<I', M, 40, newpo)
    struct.pack_into('<HHH6B', M, seq, n, 0, gid, 108, 30, 64, 0, 0, 0)
    struct.pack_into('<HHHHHH', M, bank, n + 1, 0, gid, 65535, 65535, 65535)
    struct.pack_into('<HH', M, wave, n + 2, 0)

    parts = [M, old[start:]]
    pos = len(old) + shift
    for k, a in enumerate(assets):
        dst = (pos + 31) & ~31
        struct.pack_into('<II', M, fo + 12 + (n + k) * 16, dst, len(a))
        if dst > pos:
            parts.append(bytes(dst - pos))
        parts.append(a)
        pos = dst + len(a)
    end = (pos + 31) & ~31
    if end > pos:
        parts.append(bytes(end - pos))
    struct.pack_into('<I', M, 8, end)
    struct.pack_into('<I', M, 44, end - newpo)
    struct.pack_into('<I', M, newpo + 4, end - newpo)
    struct.pack_into('<I', M, newpo + 8, n + 3)
    out = b''.join(parts)
    assert len(out) == end
    return out


def _remove_ost_strms(old: bytes, removals: list) -> bytes:
    """Strip the 9 redundant STRM tracks replaced by SSEQs from SDAT."""
    sy, io, fo, po = struct.unpack_from('<I', old, 16)[0], struct.unpack_from('<I', old, 24)[0], struct.unpack_from('<I', old, 32)[0], struct.unpack_from('<I', old, 40)[0]
    assert old[:4] == b'SDAT' and struct.unpack_from('<I', old, 8)[0] == len(old) and po < 2_000_000
    meta = bytearray(old[: po + 16])
    q = io + struct.unpack_from('<I', meta, io + 36)[0]
    names = sy + struct.unpack_from('<I', meta, sy + 36)[0]
    n = struct.unpack_from('<I', meta, fo + 8)[0]

    def rec(i: int) -> int:
        return fo + 12 + 16 * i

    def stream(i: int) -> int:
        return io + struct.unpack_from('<I', meta, q + 4 + 4 * i)[0]

    drop = set()
    cuts = []
    removal_ids = {r[0] for r in removals}
    for sid, seq, digest in removals:
        fid = struct.unpack_from('<H', meta, stream(sid))[0]
        r = rec(fid)
        x, length = struct.unpack_from('<II', meta, r)
        assert fid < n and x >= len(meta) and x + length <= len(old)
        assert hashlib.sha256(old[x : x + length]).hexdigest() == digest, f'Unexpected STRM {sid}'
        target = struct.unpack_from('<H', meta, io + 72 + 12 * (seq - 996))[0]
        sa = struct.unpack_from('<I', meta, rec(target))[0]
        assert target < n and old[sa : sa + 4] == b'SSEQ', f'Missing SSEQ {seq}'
        drop.add(fid)
        cuts.append((x, x + (length // 32) * 32, x + length))

    assert len(drop) == 9 and struct.unpack_from('<I', meta, q)[0] == 39 and struct.unpack_from('<I', meta, names)[0] == 39
    for i in range(39):
        if i in removal_ids:
            struct.pack_into('<I', meta, stream(i), 0)
            struct.pack_into('<I', meta, q + 4 + i * 4, 0)
            struct.pack_into('<I', meta, names + 4 + i * 4, 0)
        else:
            assert struct.unpack_from('<H', meta, stream(i))[0] not in drop

    cuts.sort(key=lambda c: c[0])
    parts = [meta]
    cur = len(meta)
    saved = 0
    for x, y, z in cuts:
        assert cur <= x
        parts.append(old[cur:x])
        if z > y:
            parts.append(bytes(z - y))
        cur = z
        saved += y - x
    parts.append(old[cur:])

    for i in range(n):
        r = rec(i)
        x, length = struct.unpack_from('<II', meta, r)
        if i in drop:
            meta[r : r + 16] = bytes(16)
            continue
        if not length:
            continue
        shift = 0
        for lo, y, z in cuts:
            assert x + length <= lo or x >= z
            if x >= z:
                shift += y - lo
        struct.pack_into('<I', meta, r, x - shift)

    for off in (8, 44, po + 4):
        struct.pack_into('<I', meta, off, struct.unpack_from('<I', meta, off)[0] - saved)
    out = b''.join(parts)
    assert len(out) == len(old) - saved
    return out


def build_ost_sdat(old_sdat: bytes, ost_c: dict, *, quiet: bool = False) -> bytes:
    """Rebuild and deduplicate swan_sound_data.sdat for BB2 v1.1.0 using OST patch's v11 manifest,
    plus Gladion (SSEQ 1292) and 9-STRM removal when present."""
    v11_s = ost_c['v11']['sound']
    sh = hashlib.sha256(old_sdat).hexdigest()
    assert sh == v11_s['oldHash'], f'Unrecognized v1.1.0 source SDAT SHA-256: {sh}'
    meta = base64.b64decode(v11_s['meta'])
    if '_shared_data' in ost_c:
        source = zlib.decompress(base64.b64decode(ost_c['_shared_data']))
        tail_ba = bytearray(zlib.decompress(base64.b64decode(ost_c['tail'])))
        for off, dst, sz in ost_c['_shared_splices']:
            tail_ba[dst : dst + sz] = source[off : off + sz]
        tail = bytes(tail_ba)
    else:
        tail = base64.b64decode(ost_c['tail'])
    assert hashlib.sha256(meta).hexdigest() == v11_s['metaHash']
    assert hashlib.sha256(tail).hexdigest() == ost_c['tailHash']

    out = bytearray(v11_s['size'])
    out[:len(meta)] = meta
    cursor = len(meta)
    for source_idx, off, length, dst in v11_s['manifest']:
        assert dst >= cursor and length > 0 and source_idx in (0, 1)
        chunk = old_sdat[off : off + length] if source_idx == 0 else tail[off : off + length]
        assert len(chunk) == length
        out[dst : dst + length] = chunk
        cursor = dst + length
    assert cursor <= v11_s['size']
    out_sdat = bytes(out)
    out_hash = hashlib.sha256(out_sdat).hexdigest()
    assert out_hash == v11_s['hash'], f'Compacted v1.1.0 SDAT mismatch: sha256={out_hash}'
    if '_gladio' in ost_c:
        out_sdat = _apply_ost_gladio_sdat(out_sdat, ost_c['_gladio'])
    if '_removals' in ost_c:
        out_sdat = _remove_ost_strms(out_sdat, ost_c['_removals'])
    if not quiet:
        print(f'  Rebuilt swan_sound_data.sdat (v1.1.0): {len(old_sdat):,} -> {len(out_sdat):,} B ({len(v11_s["manifest"])} chunks + Gladion + -9 STRMs, SHA-256 verified)')
    return out_sdat


OW_BUMP_CHECK_OFF = 0x0221F5D2 - OW_OLD_AL6_BASE   # `ldr r0, [sp, #0x60]` (bump flag test)
OW_BUMP_CHECK_END = 0x0221F5FC - OW_OLD_AL6_BASE   # `str r7, [sp, #0x64]; b 0x0221F65E` (kept)
OW_SPAWN_ENC_INIT_OFF = 0x0221FB46 - OW_OLD_AL6_BASE  # `ldr r6,[pc,#0xc0]; movs r0,r5; movs r1,r4; movs r2,r7; blx r6`
OW_SPAWN_ENC_INIT_END = 0x0221FB50 - OW_OLD_AL6_BASE  # `movs r0, #0x28; ldrb r0, [r5, r0]` (kept)


def patch_ow_bump_check(al6: bytes) -> bytes:
    """Route the OW tick's per-slot "player bumped this encounter" test through
    c_hook_ow_bump_check(slot, tick_sp), so aggressive encounters can start the
    battle themselves once they stand next to the player."""
    buf = bytearray(al6)
    orig = bytes.fromhex('18980028')  # ldr r0,[sp,#0x60]; cmp r0,#0 (then beq.n)
    assert buf[OW_BUMP_CHECK_OFF:OW_BUMP_CHECK_OFF + 4] == orig[:4] and buf[OW_BUMP_CHECK_OFF + 5] == 0xD0, \
        f'Unexpected OW bump check bytes: {buf[OW_BUMP_CHECK_OFF:OW_BUMP_CHECK_OFF + 6].hex()}'
    assert buf[OW_BUMP_CHECK_END:OW_BUMP_CHECK_END + 4] == bytes.fromhex('19972ee0')
    target = load_payload_symbols()['c_hook_ow_bump_check'] & ~1
    base = OW_NEW_AL6_BASE + OW_BUMP_CHECK_OFF
    code = bytearray()
    code += struct.pack('<HH', 0x0038, 0x4669)          # movs r0, r7 ; mov r1, sp
    code += encode_thumb_bl(base + len(code), target)    # bl c_hook_ow_bump_check
    code += struct.pack('<HH', 0x2800, 0xD001)          # cmp r0, #0 ; beq +2
    code += struct.pack('<HH', 0x950E, 0x9713)          # str r5,[sp,#0x38] ; str r7,[sp,#0x4c]
    b_pc = base + len(code)
    code += struct.pack('<H', 0xE000 | (((OW_NEW_AL6_BASE + OW_BUMP_CHECK_END - (b_pc + 4)) >> 1) & 0x7FF))
    pad = (OW_BUMP_CHECK_END - OW_BUMP_CHECK_OFF) - len(code)
    assert pad >= 0 and pad % 2 == 0
    code += b'\xc0\x46' * (pad // 2)                     # nop
    buf[OW_BUMP_CHECK_OFF:OW_BUMP_CHECK_END] = code
    return bytes(buf)


def patch_ow_spawn_repel(al6: bytes) -> bytes:
    """Route the OW ambient spawner's EncCtx_Init call through c_hook_ow_spawn_enc_init,
    clearing the Repel active flag so Repels never suppress overworld spawns (instead,
    ow_slot_reaction makes lower-level wild spawns flee and refuse to attack)."""
    buf = bytearray(al6)
    orig = bytes.fromhex('304e280021003a00b047')  # ldr r6,[pc,#0xc0]; movs r0,r5; movs r1,r4; movs r2,r7; blx r6
    assert buf[OW_SPAWN_ENC_INIT_OFF:OW_SPAWN_ENC_INIT_END] == orig, \
        f'Unexpected OW spawn EncCtx_Init bytes: {buf[OW_SPAWN_ENC_INIT_OFF:OW_SPAWN_ENC_INIT_END].hex()}'
    assert buf[OW_SPAWN_ENC_INIT_END:OW_SPAWN_ENC_INIT_END + 4] == bytes.fromhex('2820285c')
    target = load_payload_symbols()['c_hook_ow_spawn_enc_init'] & ~1
    base = OW_NEW_AL6_BASE + OW_SPAWN_ENC_INIT_OFF
    code = bytearray()
    code += struct.pack('<HHH', 0x0028, 0x0021, 0x003A)  # movs r0,r5 ; movs r1,r4 ; movs r2,r7
    code += encode_thumb_bl(base + len(code), target)     # bl c_hook_ow_spawn_enc_init
    assert len(code) == OW_SPAWN_ENC_INIT_END - OW_SPAWN_ENC_INIT_OFF
    buf[OW_SPAWN_ENC_INIT_OFF:OW_SPAWN_ENC_INIT_END] = code
    return bytes(buf)


def patch_ow_wander(al6: bytes) -> bytes:
    """Keep the original wander bounds and tile checks. Save the selected walk
    command in the stack word that formerly held the fixed delay base."""
    buf = bytearray(al6)
    schedule = 0x0221F8AA - OW_OLD_AL6_BASE
    walk = 0x0221FA04 - OW_OLD_AL6_BASE
    assert buf[schedule:schedule + 10] == bytes.fromhex('6002800e0e9908187060')
    assert buf[walk:walk + 4] == bytes.fromhex('08210698')
    target = load_payload_symbols()['c_hook_ow_wander'] & ~1
    code = struct.pack('<HH', 0x0028, 0x0021)  # movs r0,r5 (slot index); movs r1,r4 (seed)
    code += encode_thumb_bl(OW_NEW_AL6_BASE + schedule + 4, target)
    code += struct.pack('<H', 0x900E)  # str r0,[sp,#0x38]
    buf[schedule:schedule + 10] = code
    struct.pack_into('<H', buf, walk, 0x990E)  # ldr r1,[sp,#0x38]
    return bytes(buf)


def build_ow_encounters_blobs() -> tuple[bytes, bytes]:
    """Build the relocated Overworld Encounters AL6 and AL7 blobs (chained with Collection wild-battle/Nuzlocke hook)."""
    with open('patches/nds/ow_encounters_al6.bin', 'rb') as f:
        raw6 = f.read()
    with open('patches/nds/ow_encounters_al7.bin', 'rb') as f:
        raw7 = f.read()
    assert len(raw6) == OW_AL6_SIZE and len(raw7) == OW_AL7_SIZE

    rel6, bl6, ptr6 = relocate_ow_segment(raw6, OW_OLD_AL6_BASE, OW_NEW_AL6_BASE)
    rel7, bl7, ptr7 = relocate_ow_segment(raw7, OW_OLD_AL7_BASE, OW_NEW_AL7_BASE)
    assert bl6 == 29 and bl7 == 14, f'Unexpected OW BL counts: {bl6}, {bl7}'
    rel6 = patch_ow_bump_check(rel6)
    rel6 = patch_ow_spawn_repel(rel6)
    rel6 = patch_ow_wander(rel6)
    print(f'  Relocated Overworld Encounters AL6 -> {OW_NEW_AL6_BASE:#010x} ({bl6} BLs, {ptr6} ptrs)')
    print(f'  Relocated Overworld Encounters AL7 -> {OW_NEW_AL7_BASE:#010x} ({bl7} BLs, {ptr7} ptrs)')
    print(f'  Allocated Overworld Encounters BSS -> {OW_NEW_BSS_BASE:#010x} ({OW_BSS_SIZE:#x} bytes via AL[7].bss)')
    return rel6, rel7


def _find_llvm_nm() -> str:
    candidates = [
        os.environ.get('LLVM_NM'),
        shutil.which('llvm-nm'),
        os.path.expanduser('~/.swiftly/bin/llvm-nm'),
        '/opt/homebrew/opt/llvm/bin/llvm-nm',
        '/usr/local/opt/llvm/bin/llvm-nm',
        os.path.expanduser('~/Library/Developer/Toolchains/swift-latest.xctoolchain/usr/bin/llvm-nm'),
    ]
    for c in candidates:
        if not c or not os.path.exists(c):
            continue
        try:
            res = subprocess.run([c, '--version'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
            if res.returncode == 0:
                return c
        except (OSError, subprocess.SubprocessError):
            continue
    raise FileNotFoundError('llvm-nm not found; set LLVM_NM or add LLVM binutils to PATH')


def load_payload_symbols() -> dict[str, int]:
    syms = {}
    for elf_path in ('build/nds/payload.elf', 'build/nds/ov140_ext.elf', 'build/nds/pokedex_ext.elf', 'build/nds/jukebox_engine.elf'):
        out = subprocess.check_output([_find_llvm_nm(), '-n', elf_path], text=True)
        for line in out.splitlines():
            parts = line.split()
            if len(parts) == 3:
                syms[parts[2]] = int(parts[0], 16)
    if syms['BB2_OW_AL6'] != OW_NEW_AL6_BASE:
        raise ValueError('Overworld payload calls do not match the relocated AL6 base')
    # Add relocated Overworld Encounters entry points
    syms['Hook_OW_SpriteHook']    = OW_NEW_AL6_BASE + (0x0221F414 - OW_OLD_AL6_BASE)
    syms['Hook_OW_FieldTick']     = OW_NEW_AL6_BASE + (0x0221F470 - OW_OLD_AL6_BASE)
    syms['Hook_OW_FieldInit']     = OW_NEW_AL6_BASE + (0x0221FD1C - OW_OLD_AL6_BASE)
    syms['Hook_OW_WildEncounter'] = OW_NEW_AL6_BASE + (0x0221FDA4 - OW_OLD_AL6_BASE)
    for name, target in (
        ('BB2_OW_FIELD_TICK_SYM', syms['Hook_OW_FieldTick']),
        ('BB2_OW_DESPAWN_SLOT_SYM', OW_NEW_AL6_BASE + 0x804),
        ('BB2_OW_WILD_ENCOUNTER_SYM', syms['Hook_OW_WildEncounter']),
        ('BB2_OW_GET_SLOT_ACTOR_SYM', OW_NEW_AL6_BASE + 0x820),
        ('BB2_OW_MAP_CTX_INIT_SYM', OW_NEW_AL6_BASE + 0xC3C),
        ('BB2_OW_SPACING_SYM', OW_NEW_AL6_BASE + 0xC90),
        ('BB2_OW_SPAWN_SLOT_SYM', OW_NEW_AL6_BASE + 0x860),
    ):
        if syms.get(name) != target | 1:
            raise ValueError(f'{name} must point to relocated OW AL6 Thumb entry {target | 1:#010x}')
    return syms


def extract_autoloads(a9: bytes, base_ram: int = 0x02004000):
    """Parse ARM9 moduleParams and return (mp_off, mp_fields, list of [addr, data, sinit, bss])."""
    mp_magic_off = a9.find(b'\x21\x06\xc0\xde\xde\xc0\x06\x21')
    assert mp_magic_off >= 0x1C
    mp_off = mp_magic_off - 0x1C
    mp_fields = struct.unpack_from('<7I', a9, mp_off)
    al_list_start, al_list_end, al_data_start = mp_fields[:3]
    al_tbl = a9[al_list_start - base_ram : al_list_end - base_ram]
    cur = al_data_start - base_ram
    segs = []
    for i in range(0, len(al_tbl), 16):
        addr, sz, sinit, bss = struct.unpack_from('<4I', al_tbl, i)
        segs.append([addr, bytearray(a9[cur : cur + sz]), sinit, bss])
        cur += sz
    assert cur == al_list_start - base_ram
    return mp_off, mp_fields, segs


def patch_arm9(rom_col: ndspy.rom.NintendoDSRom, rom_clean: ndspy.rom.NintendoDSRom,
               rom_def: ndspy.rom.NintendoDSRom, payload_bytes: bytes,
               ow_al6: bytes, ow_al7: bytes, ost_c: dict, syms: dict[str, int],
               hooks: dict[str, list]) -> int:
    """
    Start from Boundless Collection r29.1 ARM9 (AL[0..6], including built-in opt-in Nuzlocke Challenge),
    merge OST AL[4] + Definitive moves AL[4]/AL[5]/AL[8] + OW Encounters + Payload,
    apply all Layer 1 feature ARM9/AL[4]/AL[6] hooks, and update ArenaLo & NDS Heap 1.
    """
    base_ram = rom_col.arm9RamAddress
    assert base_ram == 0x02004000

    # Parse clean BB2 v1.1.0, OST v1.1.0, Definitive v1.1.0.5, and Collection r29.1 ARM9 autoloads
    a9_clean = blz_decompress(bytes(rom_clean.arm9))
    ost_v11 = ost_c['v11']
    ost_arm_comp = base64.b64decode(ost_v11['arm'])
    assert hashlib.sha256(ost_arm_comp).hexdigest() == ost_v11['newArmHash']
    a9_ost = blz_decompress(ost_arm_comp)
    raw_def_a9 = bytes(rom_def.arm9)
    def_mp_off = raw_def_a9.find(b'\x21\x06\xc0\xde\xde\xc0\x06\x21') - 0x1C
    def_comp_end = struct.unpack_from('<I', raw_def_a9, def_mp_off + 20)[0]
    a9_def = blz_decompress(raw_def_a9) if def_comp_end else raw_def_a9
    a9_col = bytearray(bytes(rom_col.arm9))

    _, _, segs_clean = extract_autoloads(a9_clean, base_ram)
    _, _, segs_ost   = extract_autoloads(a9_ost, base_ram)
    _, _, segs_def   = extract_autoloads(a9_def, base_ram)
    mp_off, mp_fields, segs_col = extract_autoloads(bytes(a9_col), base_ram)
    al_list_start, al_list_end, al_data_start, bss_s, bss_e, comp_end, sdk_ver = mp_fields
    assert comp_end == 0 and len(segs_col) == 7 and len(segs_def) == 14
    assert segs_col[6][0] == COL_AL6_ADDR and len(segs_col[6][1]) == COL_AL6_SIZE
    assert segs_col[4][1][NUZ_AL4_FLAG_ADDR - segs_col[4][0]] == 0x0F, 'Missing built-in Nuzlocke AL[4] intro hook!'
    print(f'ARM9 (Collection r29.1 + Nuzlocke) before: len={len(a9_col):#x}, al_list=[{al_list_start:#x}..{al_list_end:#x}], 7 autoloads')

    # Apply all registered ARM9 static hooks & byte patches
    for arm9_addr, sym_name, exp_hex in hooks['arm9_entry']:
        arm9_off = arm9_addr - base_ram
        assert bytes(a9_col[arm9_off : arm9_off + 4]).hex() == exp_hex, (
            f'ARM9 @ {arm9_addr:#x}: expected {exp_hex}, got {bytes(a9_col[arm9_off:arm9_off+4]).hex()}'
        )
        a9_col[arm9_off : arm9_off + 16] = encode_thumb_safe_jump(arm9_addr, syms[sym_name])
        print(f'  Patched ARM9 @ {arm9_addr:#010x}: ENTRY_JUMP -> {syms[sym_name]:#010x} ({sym_name})')

    for arm9_addr, sym_name, exp_tgt in hooks['arm9_bl']:
        arm9_off = arm9_addr - base_ram
        orig_tgt = decode_thumb_bl(arm9_addr, bytes(a9_col[arm9_off : arm9_off + 4]))
        assert orig_tgt == exp_tgt, f'ARM9 @ {arm9_addr:#x}: expected BL {exp_tgt:#x}, got {orig_tgt:#x}'
        new_tgt = syms[sym_name]
        a9_col[arm9_off : arm9_off + 4] = encode_thumb_bl(arm9_addr, new_tgt)
        assert decode_thumb_bl(arm9_addr, bytes(a9_col[arm9_off : arm9_off + 4])) == new_tgt
        print(f'  Patched ARM9 @ {arm9_addr:#010x}: BL {orig_tgt:#010x} -> {new_tgt:#010x} ({sym_name})')

    for arm9_addr, sym_name, exp_bytes in hooks['arm9_blx_to_bl']:
        arm9_off = arm9_addr - base_ram
        assert bytes(a9_col[arm9_off : arm9_off + 4]) == exp_bytes, (
            f'ARM9 BLX @ {arm9_addr:#x}: expected {exp_bytes.hex()}, got {bytes(a9_col[arm9_off:arm9_off+4]).hex()}'
        )
        new_tgt = syms[sym_name]
        a9_col[arm9_off : arm9_off + 4] = encode_thumb_bl(arm9_addr, new_tgt)
        assert decode_thumb_bl(arm9_addr, bytes(a9_col[arm9_off : arm9_off + 4])) == new_tgt
        print(f'  Patched ARM9 @ {arm9_addr:#010x}: BLX -> BL {new_tgt:#010x} ({sym_name})')

    for arm9_addr, sym_name, exp_ptr in hooks['arm9_ptr']:
        arm9_off = arm9_addr - base_ram
        orig_ptr = struct.unpack_from('<I', a9_col, arm9_off)[0]
        assert orig_ptr == exp_ptr, f'ARM9 ptr @ {arm9_addr:#x}: expected {exp_ptr:#x}, got {orig_ptr:#x}'
        new_ptr = syms[sym_name] | 1
        struct.pack_into('<I', a9_col, arm9_off, new_ptr)
        print(f'  Patched ARM9 ptr @ {arm9_addr:#010x}: {orig_ptr:#010x} -> {new_ptr:#010x} ({sym_name})')

    for arm9_addr, exp_b, new_b, desc in hooks['arm9_bytes']:
        arm9_off = arm9_addr - base_ram
        assert bytes(a9_col[arm9_off : arm9_off + len(exp_b)]) == exp_b, (
            f'ARM9 @ {arm9_addr:#x} ({desc}): expected {exp_b.hex()}, got {bytes(a9_col[arm9_off:arm9_off+len(exp_b)]).hex()}'
        )
        a9_col[arm9_off : arm9_off + len(new_b)] = new_b
        print(f'  Patched ARM9 @ {arm9_addr:#010x}: {desc}')

    # Merge OST's AL[4] diff (in-place bytes + 0x670 appended bytes) onto Collection's AL[4] with 0-conflict check!
    al4_addr = segs_col[4][0]
    assert al4_addr == 0x021FD080 == segs_clean[4][0] == segs_ost[4][0] == segs_def[4][0]
    al4_clean = segs_clean[4][1]
    al4_ost   = segs_ost[4][1]
    al4_col   = segs_col[4][1]
    assert len(al4_clean) == len(al4_col) == 0x24A74 and len(al4_ost) == 0x250E4
    ost_in_place = 0
    for i in range(len(al4_clean)):
        if al4_ost[i] != al4_clean[i]:
            assert al4_col[i] == al4_clean[i], f'AL[4] conflict between Collection and OST at {al4_addr + i:#010x}!'
            al4_col[i] = al4_ost[i]
            ost_in_place += 1
    al4_col.extend(al4_ost[len(al4_clean):])
    assert len(al4_col) == 0x250E4 and al4_addr + len(al4_col) == 0x02222164
    print(f'  Merged OST into AL[4]: {ost_in_place} in-place bytes + {len(al4_ost)-len(al4_clean):#x} B tail -> end 0x02222164 (0 conflicts)')

    # Vol. I keeps AL[4] and AL[5] (ITCM) free of Definitive move/TM hooks (relegated to Vol. II).
    assert segs_col[5][0] == 0x01FF93A0 == segs_clean[5][0] and len(segs_col[5][1]) == 0x6C28

    # Apply all registered AL[4] hooks
    for addr, sym_name, expected_hex in hooks['al4_entry']:
        rel = addr - al4_addr
        assert bytes(al4_col[rel:rel + 4]).hex() == expected_hex, (
            f'AL[4] @ {addr:#x}: expected {expected_hex}, got {bytes(al4_col[rel:rel + 4]).hex()}'
        )
        al4_col[rel:rel + 16] = encode_thumb_safe_jump(addr, syms[sym_name])
        print(f'  Patched AL[4] @ {addr:#010x}: ENTRY_JUMP -> {syms[sym_name]:#010x} ({sym_name})')
    for addr, sym_name, exp_orig in hooks['al4_bl']:
        rel = addr - al4_addr
        orig_t = decode_thumb_bl(addr, bytes(al4_col[rel:rel + 4]))
        assert orig_t == exp_orig, f'AL[4] @ {addr:#x}: expected BL {exp_orig:#x}, got {orig_t:#x}'
        new_t = syms[sym_name]
        al4_col[rel:rel + 4] = encode_thumb_bl(addr, new_t)
        assert decode_thumb_bl(addr, bytes(al4_col[rel:rel + 4])) == new_t
        print(f'  Patched AL[4] @ {addr:#010x}: BL {orig_t:#010x} -> {new_t:#010x} ({sym_name})')
    for addr, sym_name, exp_bytes in hooks['al4_blx_to_bl']:
        rel = addr - al4_addr
        assert bytes(al4_col[rel:rel + 4]) == exp_bytes, (
            f'AL[4] BLX @ {addr:#x}: expected {exp_bytes.hex()}, got {bytes(al4_col[rel:rel+4]).hex()}'
        )
        new_t = syms[sym_name]
        al4_col[rel:rel + 4] = encode_thumb_bl(addr, new_t)
        assert decode_thumb_bl(addr, bytes(al4_col[rel:rel + 4])) == new_t
        print(f'  Patched AL[4] @ {addr:#010x}: -> BL {new_t:#010x} ({sym_name})')
    for ptr_addr, exp_orig, sym_name in hooks['al4_ptr']:
        rel = ptr_addr - al4_addr
        orig_ptr = struct.unpack_from('<I', al4_col, rel)[0]
        assert orig_ptr == exp_orig, f'AL[4] ptr @ {ptr_addr:#x}: expected {exp_orig:#x}, got {orig_ptr:#x}'
        new_ptr = syms[sym_name] | 1
        struct.pack_into('<I', al4_col, rel, new_ptr)
        print(f'  Patched AL[4] ptr @ {ptr_addr:#010x}: {orig_ptr:#010x} -> {new_ptr:#010x} ({sym_name})')
    for patch_addr, exp_b, new_b, desc in hooks['al4_bytes']:
        rel = patch_addr - al4_addr
        assert bytes(al4_col[rel : rel + len(exp_b)]) == exp_b, (
            f'AL[4] @ {patch_addr:#x} ({desc}): expected {exp_b.hex()}, got {bytes(al4_col[rel:rel+len(exp_b)]).hex()}'
        )
        al4_col[rel : rel + len(new_b)] = new_b
        print(f'  Patched AL[4] @ {patch_addr:#010x}: {desc}')

    # Apply all registered AL[6] hooks & byte patches
    al6_buf = segs_col[6][1]
    for addr, sym_name, expected_hex in hooks['al6_entry']:
        rel = addr - COL_AL6_ADDR
        assert bytes(al6_buf[rel:rel + 4]).hex() == expected_hex, (
            f'AL[6] @ {addr:#x}: expected {expected_hex}, got {bytes(al6_buf[rel:rel + 4]).hex()}'
        )
        al6_buf[rel:rel + 16] = encode_thumb_safe_jump(addr, syms[sym_name])
        print(f'  Patched AL[6] @ {addr:#010x}: ENTRY_JUMP -> {syms[sym_name]:#010x} ({sym_name})')
    for ptr_addr, exp_orig, sym_name in hooks['al6_data_ptr']:
        rel = ptr_addr - COL_AL6_ADDR
        orig_ptr = struct.unpack_from('<I', al6_buf, rel)[0]
        assert orig_ptr == exp_orig, f'AL[6] ptr @ {ptr_addr:#x}: expected {exp_orig:#x}, got {orig_ptr:#x}'
        struct.pack_into('<I', al6_buf, rel, syms[sym_name])
        print(f'  Patched AL[6] ptr @ {ptr_addr:#010x}: {orig_ptr:#010x} -> {syms[sym_name]:#010x} ({sym_name})')
    for patch_addr, exp_b, new_b, desc in hooks['al6_bytes']:
        rel = patch_addr - COL_AL6_ADDR
        assert bytes(al6_buf[rel : rel + len(exp_b)]) == exp_b, (
            f'AL[6] @ {patch_addr:#x} ({desc}): expected {exp_b.hex()}, got {bytes(al6_buf[rel:rel+len(exp_b)]).hex()}'
        )
        al6_buf[rel : rel + len(new_b)] = new_b
        print(f'  Patched AL[6] @ {patch_addr:#010x}: {desc}')

    # Hardware-zero payload .bss right after Collection r29.1 AL[6] (0x02236500..0x02236780 = 0x280 B) via AL[6].bss
    assert segs_col[6][0] == COL_AL6_ADDR and len(segs_col[6][1]) == COL_AL6_SIZE and segs_col[6][3] == 0
    assert COL_AL6_ADDR + COL_AL6_SIZE + COL_AL6_BSS_SIZE == PAYLOAD_ADDR
    segs_col[6][3] = COL_AL6_BSS_SIZE

    # Build Autoload[7]: payload.bin [PAYLOAD_ADDR..OW_NEW_AL6_BASE] + OW AL6 + OW AL7 + .bss = OW_BSS
    al7_payload_slot = OW_NEW_AL6_BASE - PAYLOAD_ADDR
    assert len(payload_bytes) <= al7_payload_slot, (
        f'Payload len {len(payload_bytes):#x} exceeds slot {al7_payload_slot:#x}!'
    )
    al7_ow6_off = OW_NEW_AL6_BASE - PAYLOAD_ADDR
    al7_ow7_off = OW_NEW_AL7_BASE - PAYLOAD_ADDR
    assert al7_ow6_off + len(ow_al6) <= al7_ow7_off
    al7_image = bytearray(OW_NEW_BSS_BASE - PAYLOAD_ADDR)
    al7_image[0 : len(payload_bytes)] = payload_bytes
    al7_image[al7_ow6_off : al7_ow6_off + len(ow_al6)] = ow_al6
    al7_image[al7_ow7_off : al7_ow7_off + len(ow_al7)] = ow_al7
    assert len(al7_image) == OW_NEW_BSS_BASE - PAYLOAD_ADDR

    # Reserve zero-filled Autoload[8] slot @ DEF_MOVES_BASE (populated by Vol. II with Definitive moves + TM96-199)
    def_moves_image = bytearray(DEF_MOVES_TOTAL_SIZE)
    assert OW_NEW_BSS_BASE + OW_BSS_SIZE <= DEF_MOVES_BASE
    assert ((DEF_MOVES_BASE + len(def_moves_image) + DEF_MOVES_BSS_SIZE + 0xFF) & ~0xFF) <= JUKEBOX_ADDR

    # Build always-resident In-Game Jukebox Engine in Autoload[9] @ 0x02242F00 (protected below ArenaLo)
    with open('build/nds/jukebox_engine.bin', 'rb') as jf:
        jb_image = bytearray(jf.read())
    if len(jb_image) % 4:
        jb_image.extend(b'\x00' * (4 - (len(jb_image) % 4)))
    jb_bss = syms['__jb_bss_end'] - syms['__jb_bss_start']
    assert syms['__jb_bss_start'] == JUKEBOX_ADDR + len(jb_image), (
        f'Jukebox BSS start {syms["__jb_bss_start"]:#x} != {JUKEBOX_ADDR + len(jb_image):#x}'
    )
    assert len(jb_image) + jb_bss <= JUKEBOX_MAX_SIZE, (
        f'Jukebox engine {len(jb_image) + jb_bss:#x} exceeds slot {JUKEBOX_MAX_SIZE:#x}!'
    )
    new_arena_lo = (JUKEBOX_ADDR + JUKEBOX_MAX_SIZE + 0xFF) & ~0xFF  # 0x02243500
    heap1_target = NDS_HEAP1_NEW_SIZE
    print(f'  Packed Jukebox Engine AL[9] @ {JUKEBOX_ADDR:#010x}: {len(jb_image)} B + {jb_bss} B .bss')

    segs_final = segs_col + [
        [PAYLOAD_ADDR, al7_image, 0, OW_BSS_SIZE],
        [DEF_MOVES_BASE, def_moves_image, 0, DEF_MOVES_BSS_SIZE],
        [JUKEBOX_ADDR, jb_image, 0, jb_bss],
    ]

    # Update ArenaLo @ 0x0207B3F0 and NDS Heap 1 @ 0x0208EE70 in static section
    arena_off = ARENALO_ARM9_ADDR - base_ram
    old_arena = struct.unpack_from('<I', a9_col, arena_off)[0]
    assert old_arena == COL_ARENALO_ORIG, f'Unexpected Collection ArenaLo: {old_arena:#x}'
    struct.pack_into('<I', a9_col, arena_off, new_arena_lo)
    print(f'  Updated ArenaLo @ {ARENALO_ARM9_ADDR:#x}: {old_arena:#x} -> {new_arena_lo:#x} (+{new_arena_lo - old_arena:#x} bytes)')

    h1_off = NDS_HEAP1_SIZE_ADDR - base_ram
    old_h1 = struct.unpack_from('<I', a9_col, h1_off)[0]
    assert old_h1 == NDS_HEAP1_COL_SIZE, f'Unexpected Collection Heap 1 size: {old_h1:#x}'
    struct.pack_into('<I', a9_col, h1_off, heap1_target)
    print(f'  Adjusted NDS Heap 1 @ {NDS_HEAP1_SIZE_ADDR:#x}: {old_h1:#x} -> {heap1_target:#x} (-{old_h1 - heap1_target:#x} bytes)')

    new_a9 = bytearray(a9_col[:al_data_start - base_ram])
    new_al_table = bytearray()
    for idx, (addr, data, sinit, bss) in enumerate(segs_final):
        new_a9.extend(data)
        new_al_table.extend(struct.pack('<4I', addr, len(data), sinit, bss))
        print(f'  Autoload[{idx}]: ram={addr:#010x} size={len(data):#07x} init={sinit:#x} bss={bss:#x}')
    new_al_list_start = base_ram + len(new_a9)
    new_a9.extend(new_al_table)
    new_al_list_end = base_ram + len(new_a9)

    struct.pack_into('<7I', new_a9, mp_off,
                     new_al_list_start, new_al_list_end, al_data_start,
                     bss_s, bss_e, 0, sdk_ver)
    assert al_data_start + sum(len(s[1]) for s in segs_final) == new_al_list_start
    assert new_al_list_end < bss_e, f'ARM9 end {new_al_list_end:#x} collides with BSS end {bss_e:#x}'

    rom_col.arm9 = new_a9
    print(f'ARM9 after:  len={len(new_a9):#x}, al_list=[{new_al_list_start:#x}..{new_al_list_end:#x}], comp_end=0x0')
    return new_arena_lo


DEF_OV168_BG_START   = 0x021DEE08
DEF_OV168_BG_END     = 0x021DF138
DEF_OV168_BG_LOAD_BL = 0x021DEEE8


def patch_overlays(rom_col: ndspy.rom.NintendoDSRom, rom_clean: ndspy.rom.NintendoDSRom,
                   rom_def: ndspy.rom.NintendoDSRom, ost_c: dict, tr_v28: dict, syms: dict[str, int],
                   hooks: dict[str, list], *, bg_mode: str = 'definitive'):
    """Decompress and patch overlays (preserving Collection r30.1 hooks, plus OST, Definitive moves/3D BGs & all Layer 1 features)."""
    ost_v11 = ost_c['v11']
    ost_ov36_comp = base64.b64decode(ost_v11['overlay'])
    assert hashlib.sha256(ost_ov36_comp).hexdigest() == ost_v11['newOverlayHash']
    ost_ov36_decomp = blz_decompress(ost_ov36_comp)

    tbl = bytearray(rom_col.arm9OverlayTable)
    tbl_clean = rom_clean.arm9OverlayTable
    tbl_def = rom_def.arm9OverlayTable

    bl_by_ov: dict[int, list] = {}
    for oid, addr, sym_name, expected_tgt in hooks['ov_bl']:
        bl_by_ov.setdefault(oid, []).append((addr, sym_name, expected_tgt))

    entry_by_ov: dict[int, list] = {}
    for oid, addr, sym_name, expected_hex in hooks['ov_entry']:
        entry_by_ov.setdefault(oid, []).append((addr, sym_name, expected_hex))

    ptr_hooks_by_ov: dict[int, list] = {}
    for oid, addr, sym_name, exp_ptr in hooks['ov_ptr']:
        ptr_hooks_by_ov.setdefault(oid, []).append((addr, sym_name, exp_ptr))

    data_ptr_by_ov: dict[int, list] = {}
    for oid, addr, sym_name, exp_ptr in hooks['ov_data_ptr']:
        data_ptr_by_ov.setdefault(oid, []).append((addr, sym_name, exp_ptr))

    byte_patches_by_ov: dict[int, list] = {}
    for oid, addr, exp_b, new_b, desc in hooks['ov_bytes']:
        byte_patches_by_ov.setdefault(oid, []).append((addr, exp_b, new_b, desc))

    veneers_by_ov: dict[int, list] = {}
    for oid, addr, sym_name, exp_b in hooks['ov_veneers']:
        veneers_by_ov.setdefault(oid, []).append((addr, sym_name, exp_b))

    target_ovs = (
        set(bl_by_ov) | set(entry_by_ov) | set(ptr_hooks_by_ov) | set(data_ptr_by_ov)
        | set(byte_patches_by_ov) | set(veneers_by_ov) | {36, 140, 146, 167, 168, 302}
    )

    for off in range(0, len(tbl), 32):
        ovId, ramAddr, ramSize, bssSize, sInitS, sInitE, fileId, compFlags = struct.unpack_from('<8I', tbl, off)
        if ovId not in target_ovs:
            continue
        raw = bytes(rom_col.files[fileId])
        flags = compFlags >> 24
        data = bytearray(blz_decompress(raw) if (flags & 1) else raw)
        assert len(data) == ramSize

        if ovId == 36:
            # Merge OST's 0x196-byte OV 36 music selector diff onto Collection's OV 36 with 0-conflict assertion!
            _, _, _, _, _, _, fid_c, cf_c = struct.unpack_from('<8I', tbl_clean, off)
            raw_c = bytes(rom_clean.files[fid_c])
            assert hashlib.sha256(raw_c).hexdigest() == ost_v11['overlayHash']
            clean_ov36 = blz_decompress(raw_c)
            assert len(clean_ov36) == len(ost_ov36_decomp) == len(data)
            ost_ov36_cnt = 0
            for i in range(len(clean_ov36)):
                if ost_ov36_decomp[i] != clean_ov36[i]:
                    assert data[i] == clean_ov36[i], f'OV 36 conflict between Collection and OST at {ramAddr + i:#010x}!'
                    data[i] = ost_ov36_decomp[i]
                    ost_ov36_cnt += 1
            print(f'  Merged OST OV 36 diff onto Collection OV 36 ({ost_ov36_cnt} bytes, 0 conflicts)')
            tr36_cnt = apply_transitions_v28_overlay(
                data, clean_ov36, tr_v28['ov36_hunks'], tr_v28['ov36_sha256'], ramAddr, 36
            )
            print(f'  Merged Transitions V28 OV 36 diff ({tr36_cnt} bytes, 0 conflicts, SHA-256 verified)')

        if ovId == 146:
            _, _, _, _, _, _, fid_c, cf_c = struct.unpack_from('<8I', tbl_clean, off)
            raw_c = bytes(rom_clean.files[fid_c])
            clean_ov146 = blz_decompress(raw_c) if ((cf_c >> 24) & 1) else raw_c
            tr146_cnt = apply_transitions_v28_overlay(
                data, clean_ov146, tr_v28['ov146_hunks'], tr_v28['ov146_sha256'], ramAddr, 146
            )
            print(f'  Merged Transitions V28 OV 146 diff ({tr146_cnt} bytes, 0 conflicts, SHA-256 verified)')

        for addr, sym_name, expected_tgt in bl_by_ov.get(ovId, []):
            rel = addr - ramAddr
            orig_tgt = decode_thumb_bl(addr, bytes(data[rel:rel + 4]))
            assert orig_tgt == expected_tgt, (
                f'OV {ovId} @ {addr:#010x}: expected BL -> {expected_tgt:#010x}, found {orig_tgt:#010x}'
            )
            new_tgt = syms[sym_name]
            data[rel:rel + 4] = encode_thumb_bl(addr, new_tgt)
            assert decode_thumb_bl(addr, bytes(data[rel:rel + 4])) == new_tgt
            print(f'  Patched OV {ovId:3d} @ {addr:#010x}: BL {orig_tgt:#010x} -> {new_tgt:#010x} ({sym_name})')

        for addr, sym_name, expected_hex in entry_by_ov.get(ovId, []):
            rel = addr - ramAddr
            orig4 = bytes(data[rel:rel + 4]).hex()
            assert orig4 == expected_hex
            new_tgt = syms[sym_name]
            data[rel:rel + 16] = encode_thumb_safe_jump(addr, new_tgt)
            print(f'  Patched OV {ovId:3d} @ {addr:#010x}: ENTRY_JUMP -> {new_tgt:#010x} ({sym_name})')

        for ptr_addr, sym_name, exp_ptr in ptr_hooks_by_ov.get(ovId, []):
            rel = ptr_addr - ramAddr
            orig_val = struct.unpack_from('<I', data, rel)[0]
            assert orig_val == exp_ptr, (
                f'OV {ovId} ptr @ {ptr_addr:#010x}: expected {exp_ptr:#010x}, got {orig_val:#010x}'
            )
            new_val = syms[sym_name] | 1
            struct.pack_into('<I', data, rel, new_val)
            print(f'  Patched OV {ovId:3d} ptr @ {ptr_addr:#010x}: {orig_val:#010x} -> {new_val:#010x} ({sym_name})')

        for ptr_addr, sym_name, exp_ptr in data_ptr_by_ov.get(ovId, []):
            rel = ptr_addr - ramAddr
            orig_val = struct.unpack_from('<I', data, rel)[0]
            assert orig_val == exp_ptr, (
                f'OV {ovId} data ptr @ {ptr_addr:#010x}: expected {exp_ptr:#010x}, got {orig_val:#010x}'
            )
            new_val = syms[sym_name]
            struct.pack_into('<I', data, rel, new_val)
            print(f'  Patched OV {ovId:3d} data ptr @ {ptr_addr:#010x}: {orig_val:#010x} -> {new_val:#010x} ({sym_name})')

        for patch_addr, exp_b, new_b, desc in byte_patches_by_ov.get(ovId, []):
            rel = patch_addr - ramAddr
            assert bytes(data[rel:rel + len(exp_b)]) == exp_b, (
                f'OV {ovId} @ {patch_addr:#010x}: expected {exp_b.hex()}, got {bytes(data[rel:rel+len(exp_b)]).hex()}'
            )
            data[rel:rel + len(new_b)] = new_b
            print(f'  Patched OV {ovId:3d} @ {patch_addr:#010x}: {exp_b.hex()} -> {new_b.hex()} ({desc})')

        for v_addr, sym_name, exp_orig in veneers_by_ov.get(ovId, []):
            rel = v_addr - ramAddr
            assert bytes(data[rel:rel + 12]) == exp_orig, (
                f'OV {ovId} veneer @ {v_addr:#010x}: expected {exp_orig.hex()}, got {bytes(data[rel:rel+12]).hex()}'
            )
            data[rel:rel + 12] = encode_thumb_r3_veneer(syms[sym_name])
            print(f'  Patched OV {ovId:3d} veneer @ {v_addr:#010x} -> {syms[sym_name]:#010x} ({sym_name})')

        if ovId == 170:
            assert ramAddr + len(data) == 0x02181EC0 and bssSize == 32
            with open('build/nds/ai_vm.bin', 'rb') as vm:
                extension = vm.read()
            assert extension and len(extension) % 4 == 0
            data.extend(bytes(bssSize))
            data.extend(extension)
            assert ramAddr + len(data) <= 0x021922C0
            struct.pack_into('<II', tbl, off + 8, len(data), 0)
            print(f'  Extended trainer VM with {len(extension)} bytes of AI code')

        if ovId == 140:
            # Append compiled Options Menu extension @ 0x0219F314 (0 bytes permanent Main RAM!)
            with open('build/nds/ov140_ext.bin', 'rb') as of:
                ov140_ext = bytearray(of.read())
            if len(ov140_ext) % 4:
                ov140_ext.extend(b'\x00' * (4 - (len(ov140_ext) % 4)))
            assert ramAddr + len(data) == 0x0219F314, f'Unexpected OV 140 end: {ramAddr + len(data):#x}'
            data.extend(ov140_ext)
            struct.pack_into('<I', tbl, off + 8, len(data))
            bss_s = syms['__ov140_ext_bss_start']
            bss_e = syms['__ov140_ext_bss_end']
            assert bss_s == ramAddr + len(data), (
                f'OV 140 BSS start {bss_s:#x} != ramAddr+ramSize {ramAddr + len(data):#x}'
            )
            req_bss = ((bss_e - bss_s) + 0xFF) & ~0xFF
            new_bss = max(bssSize, req_bss)
            ov140_hi = ramAddr + len(data) + new_bss
            struct.pack_into('<I', tbl, off + 12, new_bss)
            print(f'  Extended OV 140 @ 0x0219f314: +{len(ov140_ext)} B -> ramSize={len(data):#x}, bssSize={new_bss:#x} (end={ov140_hi:#x}, Options Menu Extension)')

        if ovId == 168 and bg_mode == 'definitive':
            # Merge Definitive Edition's self-contained 3D Battle BG loader (BattleViewEffect_Init + zone table resolver)
            # and route its a/1/5/1 table load through Hook_Def3DBg_LoadTable (unified 3D BACKDROPS option, OFF by default).
            _, _, _, _, _, _, fid_c, cf_c = struct.unpack_from('<8I', tbl_clean, off)
            _, _, _, _, _, _, fid_d, cf_d = struct.unpack_from('<8I', tbl_def, off)
            raw_c = bytes(rom_clean.files[fid_c])
            raw_d = bytes(rom_def.files[fid_d])
            clean_ov168 = blz_decompress(raw_c) if ((cf_c >> 24) & 1) else raw_c
            def_ov168 = blz_decompress(raw_d) if ((cf_d >> 24) & 1) else raw_d
            lo = DEF_OV168_BG_START - ramAddr
            hi = DEF_OV168_BG_END - ramAddr
            assert bytes(data[lo:hi]) == clean_ov168[lo:hi], 'OV 168 conflict in Definitive 3D BG region!'
            data[lo:hi] = def_ov168[lo:hi]
            bl_off = DEF_OV168_BG_LOAD_BL - ramAddr
            orig_tgt = decode_thumb_bl(DEF_OV168_BG_LOAD_BL, bytes(data[bl_off : bl_off + 4]))
            assert orig_tgt == 0x0204A934, f'Unexpected Definitive OV 168 BG load BL target: {orig_tgt:#x}'
            data[bl_off : bl_off + 4] = encode_thumb_bl(DEF_OV168_BG_LOAD_BL, syms['Hook_Def3DBg_LoadTable'])
            print(f'  Merged Definitive 3D Battle BG loader into OV 168 ({hi - lo} B @ {DEF_OV168_BG_START:#x}..{DEF_OV168_BG_END:#x}, hooked @ {DEF_OV168_BG_LOAD_BL:#x} -> Hook_Def3DBg_LoadTable)')

        if ovId == 302:
            # Append compiled Pokédex Strategy Guide extension @ 0x021AE5E0 (0 bytes permanent Main RAM!)
            with open('build/nds/pokedex_ext.bin', 'rb') as pf:
                dex_ext = bytearray(pf.read())
            if len(dex_ext) % 4:
                dex_ext.extend(b'\x00' * (4 - (len(dex_ext) % 4)))
            assert ramAddr + len(data) == 0x021AE5E0, f'Unexpected OV 302 end: {ramAddr + len(data):#x}'
            # Inject exact build-time reverse pre-evolution table into kDexPreEvoTable (.rodata)
            preevo_addr = syms['kDexPreEvoTable']
            preevo_off = preevo_addr - 0x021AE5E0
            assert dex_ext[preevo_off:preevo_off + 4] == struct.pack('<HH', 0x5052, 0x4556), (
                f'kDexPreEvoTable sentinel mismatch @ {preevo_addr:#x}: {bytes(dex_ext[preevo_off:preevo_off+4]).hex()}'
            )
            preevo_bytes = build_dex_preevo_table(rom_col)
            dex_ext[preevo_off:preevo_off + len(preevo_bytes)] = preevo_bytes
            data.extend(dex_ext)
            struct.pack_into('<I', tbl, off + 8, len(data))
            # Derive OV 302 BSS size directly from linker __dex_ext_bss_start..__dex_ext_bss_end!
            bss_s = syms['__dex_ext_bss_start']
            bss_e = syms['__dex_ext_bss_end']
            assert bss_s == ramAddr + len(data), (
                f'OV 302 BSS start {bss_s:#x} != ramAddr+ramSize {ramAddr + len(data):#x}'
            )
            req_bss = ((bss_e - bss_s) + 0xFF) & ~0xFF
            new_bss = max(bssSize, req_bss)
            ov302_lo, ov302_hi = ramAddr, ramAddr + len(data) + new_bss
            for peer_id in (296, 297, 298, 299, 304, 305):
                _, p_ram, p_rsz, p_bss, _, _, _, _ = struct.unpack_from('<8I', tbl, peer_id * 32)
                p_hi = p_ram + p_rsz + p_bss
                assert ov302_hi <= p_ram or ov302_lo >= p_hi, (
                    f'OV 302 [{ov302_lo:#x}, {ov302_hi:#x}) overlaps co-resident OV {peer_id} [{p_ram:#x}, {p_hi:#x})!'
                )
            struct.pack_into('<I', tbl, off + 12, new_bss)
            print(f'  Extended OV 302 @ 0x021ae5e0: +{len(dex_ext)} B -> ramSize={len(data):#x}, bssSize={new_bss:#x} (end={ov302_hi:#x}, Pokédex Strategy Panel + Pre-Evo Table)')

        new_flags = flags & ~1
        new_comp_flags = (new_flags << 24) | (len(data) & 0xFFFFFF)
        struct.pack_into('<I', tbl, off + 28, new_comp_flags)
        rom_col.files[fileId] = bytes(data)

    rom_col.arm9OverlayTable = bytes(tbl)


def build_intro_white2_skin_bmds(n168: ndspy.narc.NARC) -> tuple[bytes, bytes]:
    """Build White 2 intro trainer skin picker BMD0s (a/1/6/8[33]=Boy, [34]=Girl).

    Boundless Black 2 cloned Black 2's intro BMD0 (a/1/6/8[22], int_bgb* textures)
    to create [31] (Boy skin picker) and [32] (Girl skin picker), replacing only the
    four 128x256 256-color trainer textures (int_swan_f/m.1/2) and their four 512 B
    palettes. White 2's intro BMD0 (a/1/6/8[23], int_bgw* textures) has identical
    trainer texture/palette layout, so splicing [31]/[32]'s trainer textures and
    palettes into [23] yields exact White 2 style skin picker models.
    """
    assert len(n168.files) == 33, f'Expected 33 files in BB2 a/1/6/8, got {len(n168.files)}'
    f22 = bytes(n168.files[22])
    f23 = bytes(n168.files[23])
    f31 = bytes(n168.files[31])
    f32 = bytes(n168.files[32])
    assert len(f22) == len(f31) == len(f32) == 137072, (
        f'Unexpected Black 2 intro BMD0 sizes: 22={len(f22)}, 31={len(f31)}, 32={len(f32)}'
    )
    assert len(f23) == 137040, f'Unexpected White 2 intro BMD0 size: {len(f23)}'

    b2_tex_off, b2_pltt_off = 3888, 135024
    w2_tex_off, w2_pltt_off = 3840, 134992
    tex_sz, pltt_sz = 131072, 2048

    assert f23[w2_tex_off : w2_tex_off + tex_sz] == f22[b2_tex_off : b2_tex_off + tex_sz], (
        'a/1/6/8[23] trainer textures do not match a/1/6/8[22]!'
    )
    assert f23[w2_pltt_off : w2_pltt_off + pltt_sz] == f22[b2_pltt_off : b2_pltt_off + pltt_sz], (
        'a/1/6/8[23] trainer palettes do not match a/1/6/8[22]!'
    )

    out = []
    for src in (f31, f32):
        w2 = bytearray(f23)
        w2[w2_tex_off : w2_tex_off + tex_sz] = src[b2_tex_off : b2_tex_off + tex_sz]
        w2[w2_pltt_off : w2_pltt_off + pltt_sz] = src[b2_pltt_off : b2_pltt_off + pltt_sz]
        out.append(bytes(w2))
    return out[0], out[1]


def build_intro_bw1_style_bmds(
    n168: ndspy.narc.NARC, rom_bw1: ndspy.rom.NintendoDSRom
) -> tuple[bytes, bytes, bytes, bytes]:
    """Build BW1 vs BW2 intro trainer style picker BMD0s (a/1/6/8[35..38]).

    Slots inside Black 2 (a/1/6/8[22]) & White 2 (a/1/6/8[23]) intro BMD0s:
      - Slots 0, 1 (int_swan_f.1/.2) = RIGHT side (selection 1 -> Original BW1: Hilbert / Hilda)
      - Slots 2, 3 (int_swan_m.1/.2) = LEFT  side (selection 0 -> BW2: Nate / Rosa)
    Returns (b2_boy, b2_girl, w2_boy, w2_girl).
    """
    assert len(n168.files) >= 33, f'Expected >=33 files in a/1/6/8, got {len(n168.files)}'
    f22 = bytes(n168.files[22])
    f23 = bytes(n168.files[23])
    assert len(f22) == 137072 and len(f23) == 137040

    n170_1 = ndspy.narc.NARC(rom_bw1.files[rom_bw1.filenames.idOf('a/1/7/0')])
    bw1_bmd = bytes(n170_1.files[25])
    assert len(bw1_bmd) == 137888, f'Unexpected BW1 a/1/7/0[25] size: {len(bw1_bmd)}'

    def _pad512(p: bytes) -> bytes:
        assert len(p) <= 512
        return p + b'\x00' * (512 - len(p))

    # BW1 Hilbert (int_main_m.1/.2) & Hilda (int_main_f.1/.2) textures + 512 B palettes
    hilda_tex = bw1_bmd[3696 : 3696 + 65536]
    hilbert_tex = bw1_bmd[69232 : 69232 + 65536]
    hilda_pal = _pad512(bw1_bmd[135856:136352]) + _pad512(bw1_bmd[136352:136864])
    hilbert_pal = _pad512(bw1_bmd[136864:137344]) + _pad512(bw1_bmd[137344:137856])

    # BW2 Nate (slots 2,3 of f22) & Rosa (slots 0,1 of f22)
    b2_tex_off, b2_pltt_off = 3888, 135024
    w2_tex_off, w2_pltt_off = 3840, 134992
    rosa_tex = f22[b2_tex_off : b2_tex_off + 65536]
    nate_tex = f22[b2_tex_off + 65536 : b2_tex_off + 131072]
    rosa_pal = f22[b2_pltt_off : b2_pltt_off + 1024]
    nate_pal = f22[b2_pltt_off + 1024 : b2_pltt_off + 2048]

    def _make(base: bytes, t_off: int, p_off: int,
              right_tex: bytes, right_pal: bytes,
              left_tex: bytes, left_pal: bytes) -> bytes:
        buf = bytearray(base)
        buf[t_off : t_off + 65536] = right_tex
        buf[t_off + 65536 : t_off + 131072] = left_tex
        buf[p_off : p_off + 1024] = right_pal
        buf[p_off + 1024 : p_off + 2048] = left_pal
        return bytes(buf)

    b2_boy  = _make(f22, b2_tex_off, b2_pltt_off, hilbert_tex, hilbert_pal, nate_tex, nate_pal)
    b2_girl = _make(f22, b2_tex_off, b2_pltt_off, hilda_tex,   hilda_pal,   rosa_tex, rosa_pal)
    w2_boy  = _make(f23, w2_tex_off, w2_pltt_off, hilbert_tex, hilbert_pal, nate_tex, nate_pal)
    w2_girl = _make(f23, w2_tex_off, w2_pltt_off, hilda_tex,   hilda_pal,   rosa_tex, rosa_pal)
    return b2_boy, b2_girl, w2_boy, w2_girl


def build_bw1_trainer_card_assets(
    n39_bb: ndspy.narc.NARC, rom_bw1: ndspy.rom.NintendoDSRom
) -> list[bytes]:
    """Build BW1 Trainer Card assets for a/0/3/9[98..111] (1 RGCN + 13 rank NCLRs)."""
    assert len(n39_bb.files) == 98, f'Expected 98 files in BB2 a/0/3/9, got {len(n39_bb.files)}'
    n40_1 = ndspy.narc.NARC(rom_bw1.files[rom_bw1.filenames.idOf('a/0/4/0')])
    bw1_rgcn = bytes(n40_1.files[31])
    assert bw1_rgcn[:4] == b'RGCN' and len(bw1_rgcn) == 7104
    bw1_pal = bytes(n40_1.files[5])
    t1 = bw1_pal.find(b'TTLP')
    assert t1 >= 0 and len(bw1_pal) == 552
    # Rows 4 (Hilbert) and 5 (Hilda): 64 B at TTLP + 0x18 + 4*32
    bw1_rows45 = bw1_pal[t1 + 0x18 + 4 * 32 : t1 + 0x18 + 6 * 32]
    assert len(bw1_rows45) == 64

    out = [bw1_rgcn]
    for pal_idx in (8, 9, 10, 11, 12, 13, 14, 18, 19, 20, 21, 22, 23):
        p = bytearray(n39_bb.files[pal_idx])
        t2 = p.find(b'TTLP')
        assert t2 >= 0 and len(p) == 552
        p[t2 + 0x18 + 4 * 32 : t2 + 0x18 + 6 * 32] = bw1_rows45
        out.append(bytes(p))
    return out


def build_bw1_mini_sprite_assets(rom_bw1: ndspy.rom.NintendoDSRom) -> list[bytes]:
    """Extract BW1 mini walking sprites for a/0/3/0[26..29] from BW1 a/0/3/1[4..7]."""
    n31_1 = ndspy.narc.NARC(rom_bw1.files[rom_bw1.filenames.idOf('a/0/3/1')])
    out = [bytes(n31_1.files[i]) for i in (4, 5, 6, 7)]
    assert [len(x) for x in out] == [552, 12336, 552, 12336]
    return out


def build_bw1_fly_assets(rom_bw1: ndspy.rom.NintendoDSRom) -> list[bytes]:
    """Extract BW1 Fly animation 3D BMD0s for a/1/1/6[435..438] (after Transitions V28 [310..434]) from BW1 a/1/1/5[58,66,107,111]."""
    n115_1 = ndspy.narc.NARC(rom_bw1.files[rom_bw1.filenames.idOf('a/1/1/5')])
    out = [bytes(n115_1.files[i]) for i in (58, 66, 107, 111)]
    assert [len(x) for x in out] == [27600, 28132, 27600, 28132]
    assert all(x[:4] == b'BMD0' for x in out)
    return out


def build_bw1_xtransceiver_assets(rom_bw1: ndspy.rom.NintendoDSRom) -> list[bytes]:
    """Extract BW1 Xtransceiver portraits + eyes/mouth for a/1/3/2[201..214] from BW1 a/1/3/1."""
    n131_1 = ndspy.narc.NARC(rom_bw1.files[rom_bw1.filenames.idOf('a/1/3/1')])
    # Hilbert [201..207], then Hilda [208..214]. Each portrait uses a
    # palette and two graphics followed by its four animated eye/mouth files.
    indices = (19, 26, 27, 47, 48, 49, 50, 20, 28, 29, 51, 52, 53, 54)
    out = [bytes(n131_1.files[i]) for i in indices]
    assert len(out[0]) == 570 and len(out[1]) == 24640 and len(out[7]) == 570 and len(out[8]) == 24640
    return out


def merge_narcs(rom_bb: ndspy.rom.NintendoDSRom, rom_clean: ndspy.rom.NintendoDSRom,
                rom_def: ndspy.rom.NintendoDSRom,
                rom_bw1: ndspy.rom.NintendoDSRom, tr_v28: dict, *, bg_mode: str = 'definitive'):
    """Merge Vol. I text/scripts/UI/BW1 assets & optional 3D Backgrounds while preserving Base BB2 moves, TMs, learnsets, egg moves & TM compat untouched."""
    # 1. a/0/0/2: Vol. I UI/intro/Battle Scan text only (zero move/TM text changes; Definitive moves belong to Vol. II)
    fid_002_bb = rom_bb.filenames.idOf('a/0/0/2')
    n002_bb = ndspy.narc.NARC(rom_bb.files[fid_002_bb])
    n002_bb.files[2] = patch_gen5_text_table(bytes(n002_bb.files[2]), {0x6C: "That's not your Pokémon!"})
    n002_bb.files[442] = patch_gen5_text_table(bytes(n002_bb.files[442]), POKEDEX_TRUNCATED_ENTRY_FIXES)
    n002_bb.files[54] = patch_intro_text(bytes(n002_bb.files[54]), 'I')
    n002_bb.files[375] = patch_gen5_text_table(bytes(n002_bb.files[375]), ABILITY_DESC_UPDATES)
    n002_bb.files[371] = patch_gen5_text_table(bytes(n002_bb.files[371]), START_MENU_TEXT_UPDATES)
    deluxe_polish = load_deluxe_dialogue_polish()
    for bank_id, repl in deluxe_polish['a/0/0/2'].items():
        n002_bb.files[bank_id] = patch_gen5_text_table(bytes(n002_bb.files[bank_id]), repl)
    rom_bb.files[fid_002_bb] = n002_bb.save()
    polish_002_cnt = sum(len(v) for v in deluxe_polish['a/0/0/2'].values())
    print(
        f'  Merged a/0/0/2: Battle Scan [2] + Intro BW1 trainer prompts [54] + '
        f'{len(POKEDEX_TRUNCATED_ENTRY_FIXES)} truncated Pokédex fixes [442] + '
        f'{len(ABILITY_DESC_UPDATES)} ability descriptions [375] + '
        f'{len(START_MENU_TEXT_UPDATES)} New Game overwrite warning [371] + '
        f'{polish_002_cnt} Deluxe prose polish lines {sorted(deluxe_polish["a/0/0/2"])}'
    )

    # Drop the Collection C-Gear counter's digit/button sprites (its only a/2/8/7 changes)
    fid_287 = rom_bb.filenames.idOf('a/2/8/7')
    rom_bb.files[fid_287] = rom_clean.files[fid_287]

    # Restore clean BB2 v1.1.0 trainer data/teams
    for fn in ('a/0/9/1', 'a/0/9/2'):
        fid = rom_bb.filenames.idOf(fn)
        rom_bb.files[fid] = rom_clean.files[fid]
    # Append empty TR3D stub as a/0/9/2[1329] (count=0) so Vol. I ROM runs untouched while Vol. II populates all 1,272 trainers x 3 tiers
    fid_092 = rom_bb.filenames.idOf('a/0/9/2')
    n092_bb = ndspy.narc.NARC(rom_bb.files[fid_092])
    assert len(n092_bb.files) == 1329, f'Expected 1329 files in clean BB2 v1.1.0 a/0/9/2, got {len(n092_bb.files)}'
    n092_bb.files.append(struct.pack('<4sHHII', b'TR3D', 1, 0, 288, 0))
    rom_bb.files[fid_092] = n092_bb.save()
    print('  Restored clean BB2 v1.1.0 a/0/9/1 & a/0/9/2 + appended TR3D stub at a/0/9/2[1329]')

    # Upgrade Battle Move-Select Mega Evolve button in a/0/6/5[1017] (SCN1)
    fid_065 = rom_bb.filenames.idOf('a/0/6/5')
    n065_bb = ndspy.narc.NARC(rom_bb.files[fid_065])
    n065_bb.files[1017] = patch_mega_evolve_button(bytes(n065_bb.files[1017]))
    rom_bb.files[fid_065] = n065_bb.save()
    print('  Patched Battle Mega Evolve Button (a/0/6/5[1017]): 80x48 bottom-left Gen 5 hex button + 32x32 Rotation medallion')

    if bg_mode == 'local':
        from tools.nds.local_extensions import load_local_extension
        load_local_extension().apply(rom_bb)
    elif bg_mode == 'definitive':
        for bg_narc in ('a/0/1/1', 'a/1/5/1'):
            rom_bb.setFileByName(bg_narc, bytes(rom_def.getFileByName(bg_narc)))
        # Deduplicate a/0/1/4 using Definitive's subfile-identical FAT-deduped NARC (-18.1 MB, keeps NTR < TWL_NEW_BASE)
        n014_bb = ndspy.narc.NARC(rom_bb.getFileByName('a/0/1/4'))
        n014_def_raw = bytes(rom_def.getFileByName('a/0/1/4'))
        n014_def = ndspy.narc.NARC(n014_def_raw)
        assert n014_def.files == n014_bb.files, 'Definitive a/0/1/4 subfiles differ from base!'
        rom_bb.setFileByName('a/0/1/4', n014_def_raw)
        print(f'  Merged Definitive 3D Battle Backgrounds (a/0/1/1={len(rom_bb.getFileByName("a/0/1/1")):,} B, a/1/5/1={len(rom_bb.getFileByName("a/1/5/1")):,} B; deduped a/0/1/4={len(n014_def_raw):,} B)')

    # 5. SELECT Quick Menu (10091 in a/0/5/6[1244], a/0/0/3[479]), Home Wii Infinite Repel unlock,
    #    Fast Pokémon Center, Goldenrod Radio Tower 1F flag fix (1573), and Tierno dialogue typo fix (170).
    fid_003_bb = rom_bb.filenames.idOf('a/0/0/3')
    n003_bb = ndspy.narc.NARC(rom_bb.files[fid_003_bb])
    n003_bb.files[479] = patch_gen5_text_table(bytes(n003_bb.files[479]), SELECT_MENU_TEXT_ENTRIES)
    n003_bb.files[173] = patch_gen5_text_table(bytes(n003_bb.files[173]), WII_MENU_TEXT_ENTRIES)
    n003_bb.files[170] = patch_gen5_text_table(bytes(n003_bb.files[170]), DIALOGUE_TYPO_FIXES_003_170)
    for bank_id, repl in deluxe_polish['a/0/0/3'].items():
        n003_bb.files[bank_id] = patch_gen5_text_table(bytes(n003_bb.files[bank_id]), repl)
    rom_bb.files[fid_003_bb] = n003_bb.save()

    fid_056_bb = rom_bb.filenames.idOf('a/0/5/6')
    n056_bb = ndspy.narc.NARC(rom_bb.files[fid_056_bb])
    n056_bb.files[1244] = build_select_quick_menu_script(bytes(n056_bb.files[1244]))
    n056_bb.files[856] = build_wii_cheat_menu_script(remove_mom_key_gift(bytes(n056_bb.files[856])))
    n056_bb.files[FAST_POKECENTER_SCRIPT_IDX] = build_fast_pokecenter_script(bytes(n056_bb.files[FAST_POKECENTER_SCRIPT_IDX]))
    n056_bb.files[BLACKOUT_FOLLOWER_SCRIPT_IDX] = patch_blackout_follower_recall(bytes(n056_bb.files[BLACKOUT_FOLLOWER_SCRIPT_IDX]))
    for heal_idx in HEAL_FOLLOWER_RECALL_SCRIPT_IDXS:
        n056_bb.files[heal_idx] = patch_heal_follower_recall(bytes(n056_bb.files[heal_idx]))
    n056_bb.files[GOLDENROD_RADIO_TOWER_SCRIPT_IDX] = patch_goldenrod_radio_tower_script(
        bytes(n056_bb.files[GOLDENROD_RADIO_TOWER_SCRIPT_IDX])
    )
    rom_bb.files[fid_056_bb] = n056_bb.save()
    print(f'  Patched SELECT Quick Menu: a/0/5/6[1244] (+script 10091, {len(n056_bb.files[1244])} B) & a/0/0/3[479] (+{len(SELECT_MENU_TEXT_ENTRIES)} lines)')
    print(f'  Patched Home Wii Menu: a/0/5/6[856] (-Mom key gift, +Infinite Repel toggle, {len(n056_bb.files[856])} B) & a/0/0/3[173] (+{len(WII_MENU_TEXT_ENTRIES)} lines)')
    print(f'  Patched Fast Pokémon Center: a/0/5/6[{FAST_POKECENTER_SCRIPT_IDX}] Nurse heals instantly (no greeting / Yes-No / hand-off / bow)')
    print(f'  Patched Follower Heal Recall: a/0/5/6[{BLACKOUT_FOLLOWER_SCRIPT_IDX}] blackout + {len(HEAL_FOLLOWER_RECALL_SCRIPT_IDXS)} overworld heal scripts')
    print(f'  Patched Goldenrod Radio Tower 1F: a/0/5/6[{GOLDENROD_RADIO_TOWER_SCRIPT_IDX}] fixed 0x3FBC->0x35BC flag collision & a/0/0/3[170] Tierno typo')

    # 6. Native-BW2 DexNav App (a/2/9/6[58] DXNV) & Overworld Radar Panel (a/2/9/6[59] DXNP)
    dxnv_bin, dxnp_bin = load_dexnav_binaries()
    fid_296_bb = rom_bb.filenames.idOf('a/2/9/6')
    n296_bb = ndspy.narc.NARC(rom_bb.files[fid_296_bb])
    n296_bb.files[58] = dxnv_bin
    n296_bb.files[59] = dxnp_bin
    rom_bb.files[fid_296_bb] = n296_bb.save()
    print(f'  Installed native-BW2 DexNav UI: a/2/9/6[58] DXNV ({len(dxnv_bin)} B) & a/2/9/6[59] DXNP ({len(dxnp_bin)} B)')

    # 7. Native Pokédex 5-Tab Bottom Bar Sprite (a/1/5/7[13, 28, 45]): append crisp 32x24 MOVES button
    fid_157_bb = rom_bb.filenames.idOf('a/1/5/7')
    n157_bb = ndspy.narc.NARC(rom_bb.files[fid_157_bb])
    ncgr_m, ncer_m, nanr_m = patch_pokedex_navbar_sprites(
        bytes(n157_bb.files[13]), bytes(n157_bb.files[28]), bytes(n157_bb.files[45])
    )
    n157_bb.files[13] = ncgr_m
    n157_bb.files[28] = ncer_m
    n157_bb.files[45] = nanr_m
    rom_bb.files[fid_157_bb] = n157_bb.save()
    print(f'  Patched Pokédex NavBar Sprites (a/1/5/7): appended native MOVES 32x24 button (NCGR {len(ncgr_m)} B, NCER {len(ncer_m)} B, NANR {len(nanr_m)} B)')

    # 8. Intro Trainer Skin Picker White 2 3D Models (a/1/6/8[33]=Boy, [34]=Girl)
    #    + BW1 vs BW2 Trainer Style Picker Models (a/1/6/8[35..38])
    fid_168_bb = rom_bb.filenames.idOf('a/1/6/8')
    n168_bb = ndspy.narc.NARC(rom_bb.files[fid_168_bb])
    w2_boy_bmd, w2_girl_bmd = build_intro_white2_skin_bmds(n168_bb)
    b2_st_boy, b2_st_girl, w2_st_boy, w2_st_girl = build_intro_bw1_style_bmds(n168_bb, rom_bw1)
    n168_bb.files.extend([w2_boy_bmd, w2_girl_bmd, b2_st_boy, b2_st_girl, w2_st_boy, w2_st_girl])
    rom_bb.files[fid_168_bb] = n168_bb.save()
    print(f'  Patched Intro 3D Models (a/1/6/8): appended W2 skin [33..34] & BW1/BW2 style picker [35..38] ({len(n168_bb.files)} files)')

    # 9. Original BW1 Protagonist Assets (Hilbert & Hilda): Mini Sprites, Trainer Card, Fly BMD0s, Xtransceiver
    fid_030 = rom_bb.filenames.idOf('a/0/3/0')
    n030 = ndspy.narc.NARC(rom_bb.files[fid_030])
    assert len(n030.files) == 26
    n030.files.extend(build_bw1_mini_sprite_assets(rom_bw1))
    rom_bb.files[fid_030] = n030.save()

    fid_039 = rom_bb.filenames.idOf('a/0/3/9')
    n039 = ndspy.narc.NARC(rom_bb.files[fid_039])
    n039.files.extend(build_bw1_trainer_card_assets(n039, rom_bw1))
    rom_bb.files[fid_039] = n039.save()

    fid_116 = rom_bb.filenames.idOf('a/1/1/6')
    n116 = ndspy.narc.NARC(rom_bb.files[fid_116])
    assert len(n116.files) == 310
    n116.files.extend(tr_v28['added_files'])
    assert len(n116.files) == 435
    n116.files.extend(build_bw1_fly_assets(rom_bw1))
    assert len(n116.files) == 439
    rom_bb.files[fid_116] = bytes(deduplicate_narc(n116.save()))

    fid_132 = rom_bb.filenames.idOf('a/1/3/2')
    n132 = ndspy.narc.NARC(rom_bb.files[fid_132])
    assert len(n132.files) == 201
    n132.files.extend(build_bw1_xtransceiver_assets(rom_bw1))
    rom_bb.files[fid_132] = n132.save()
    print('  Installed Transitions V28 assets: a/1/1/6[310..434] (125 files, 35 legendary cut-ins, deduped)')
    print('  Installed BW1 protagonist assets: a/0/3/0[26..29], a/0/3/9[98..111], a/1/1/6[435..438], a/1/3/2[201..214]')


def crc16_modbus(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc >> 1) ^ 0xA001) if (crc & 1) else (crc >> 1)
    return crc


# Only archives read by member ID. Keep streamed data and edited NARCs out.
DEDUP_NARCS = (
    'a/0/0/4', 'a/0/0/8', 'a/0/5/1', 'a/1/5/8', 'a/1/7/4',
    'a/1/7/5', 'a/2/1/5', 'a/2/2/5', 'a/2/2/6',
)


def deduplicate_narc(raw: bytes) -> bytearray:
    """Keep the original member IDs and name table, sharing identical GMIF spans."""
    fat_size, count = struct.unpack_from('<II', raw, 0x14)
    names = 0x10 + fat_size
    image = names + struct.unpack_from('<I', raw, names + 4)[0]
    if (raw[:4] != b'NARC' or raw[16:20] != b'BTAF' or fat_size != 12 + count * 8
            or raw[names:names+4] != b'BTNF' or raw[image:image+4] != b'GMIF'
            or image + struct.unpack_from('<I', raw, image + 4)[0] != len(raw)):
        raise ValueError('Unexpected NARC block layout')
    base = image + 8
    packed = bytearray(raw[:base])
    offsets = {}
    for i in range(count):
        entry = 28 + 8 * i
        start, end = struct.unpack_from('<II', raw, entry)
        if not start <= end <= len(raw) - base:
            raise ValueError(f'Invalid NARC member {i}')
        member = raw[base + start:base + end]
        if member not in offsets:
            offsets[member] = len(packed) - base
            packed.extend(member)
            packed.extend(bytes(-len(member) % 4))
        offset = offsets[member]
        struct.pack_into('<II', packed, entry, offset, offset + len(member))
    struct.pack_into('<I', packed, 8, len(packed))
    struct.pack_into('<I', packed, image + 4, len(packed) - image)
    return packed


def main():
    parser = argparse.ArgumentParser(description='Build Boundless Black 2 Vol. I Layer 1 ROM (with built-in opt-in Nuzlocke Challenge)')
    parser.add_argument('--out', default=None,
                        help='Output ROM path (default: build/nds/bb2_vol1.nds, or build/nds/bb2_vol1_3d.nds with BOUNDLESS_LOCAL_EXTENSION)')
    args = parser.parse_args()
    from tools.nds.local_extensions import validate_payload_configuration
    from tools.workspace import find_boundless_black2
    validate_payload_configuration()
    has_local_ext = bool(os.environ.get("BOUNDLESS_LOCAL_EXTENSION"))
    bg_mode = 'local' if has_local_ext else 'definitive'
    out_rom = args.out or ('build/nds/bb2_vol1_3d.nds' if has_local_ext else 'build/nds/bb2_vol1.nds')
    Path(out_rom).parent.mkdir(parents=True, exist_ok=True)
    bb2_path = find_boundless_black2()
    assert bb2_path is not None, 'Missing roms/boundless_black2.nds. Run `make base-roms` first.'
    bb2_str = str(bb2_path)

    print(f'=== Step 1: Load compiled payload, validate Layer 1 feature registry & relocate Overworld Encounters (3D BGs={bg_mode}) ===')
    with open('build/nds/payload.bin', 'rb') as f:
        payload_buf = bytearray(f.read())
    ost_c = load_ost_patch_data()
    tr_v28 = load_transitions_v28_data()
    ow_al6, ow_al7 = build_ow_encounters_blobs()
    syms = load_payload_symbols()
    opt_def_off = syms['BB2_DEFAULT_OPT_FLAGS'] - PAYLOAD_ADDR
    assert struct.unpack_from('<I', payload_buf, opt_def_off)[0] == 0x1F21
    if bg_mode == 'local':
        # Local 3D background extensions override Definitive and default 3D BACKDROPS to ON (bit 11 = 0).
        struct.pack_into('<I', payload_buf, opt_def_off, 0x1721)
    payload_bytes = bytes(payload_buf)
    feat_counts = validate_feature_registry(LAYER1_FEATURES, syms)
    hooks = collect_hooks(LAYER1_FEATURES)
    print(f'Payload size: {len(payload_bytes)} B ({len(payload_bytes):#x}); OW AL6: {len(ow_al6):#x} B, OW AL7: {len(ow_al7):#x} B')
    print(f'Validated {len(LAYER1_FEATURES)} disjoint Layer 1 features ({sum(feat_counts.values())} hook/patch sites, 0 collisions)')

    print('\n=== Step 2: Apply Boundless Collection r30.1 & Definitive Edition bases & load Clean BB2 ===')
    subprocess.run(
        ['xdelta3', '-f', '-d', '-B', '536870912', '-s', bb2_str, COL_XDELTA_PATH, COL_BASE_ROM_PATH],
        check=True,
    )
    apply_bps_patch(bb2_str, DEF_BPS_PATH, DEF_BASE_ROM_PATH, DEF_EXPECTED_ROM_SHA256)
    bw1_path = find_vanilla_black1()
    assert bw1_path is not None, (
        'Missing clean Pokémon Black/White 1 ROM (set BLACK1_ROM or place in ~/ROMS/Pokémon/NDS/)'
    )
    rom_bb    = ndspy.rom.NintendoDSRom.fromFile(COL_BASE_ROM_PATH)
    rom_clean = ndspy.rom.NintendoDSRom.fromFile(bb2_str)
    rom_def   = ndspy.rom.NintendoDSRom.fromFile(DEF_BASE_ROM_PATH)
    rom_bw1   = ndspy.rom.NintendoDSRom.fromFile(str(bw1_path))

    print('\n=== Step 3: Patch ARM9 (Collection r30.1 + Nuzlocke + OST AL[4] + OW + Payload + reserved AL[8] + ArenaLo) ===')
    patch_arm9(rom_bb, rom_clean, rom_def, payload_bytes, ow_al6, ow_al7, ost_c, syms, hooks)

    print('\n=== Step 4: Patch Overlays (Collection r30.1 + OST + Transitions V28 + optional 3D BGs + all Vol. I features) ===')
    patch_overlays(rom_bb, rom_clean, rom_def, ost_c, tr_v28, syms, hooks, bg_mode=bg_mode)

    print('\n=== Step 5: Merge NARCs & OST Audio/PWT (Vol. I UI/QoL, Transitions V28, optional 3D BGs, AI, BW1 Trainers, PWT, SDAT) ===')
    merge_narcs(rom_bb, rom_clean, rom_def, rom_bw1, tr_v28, bg_mode=bg_mode)

    # OST PWT music table (a/2/4/7, fid 594)
    pwt_fid = ost_c['pwtFID']
    assert rom_bb.filenames.filenameOf(pwt_fid) == 'a/2/4/7'
    assert hashlib.sha256(bytes(rom_bb.files[pwt_fid])).hexdigest() == ost_c['pwtHash']
    ost_pwt = build_ost_pwt(ost_c)
    rom_bb.files[pwt_fid] = ost_pwt
    print(f'  Patched a/2/4/7 (PWT music table, fid {pwt_fid}): {len(ost_pwt)} B (Gladion + Johto, SHA-256 verified)')

    # OST compacted swan_sound_data.sdat (fid 346)
    sdat_fid = rom_bb.filenames.idOf('swan_sound_data.sdat')
    assert sdat_fid == 346
    rom_bb.files[sdat_fid] = build_ost_sdat(bytes(rom_bb.files[sdat_fid]), ost_c)

    print(f'\n=== Step 6: Save patched ROM to {out_rom} ===')
    for name in DEDUP_NARCS:
        raw = bytes(rom_bb.getFileByName(name))
        packed = deduplicate_narc(raw)
        rom_bb.setFileByName(name, packed)
        print(f'  Deduplicated {name}: saved {len(raw) - len(packed):,} bytes')
    rom_bb.pad200 = bytes(rom_bb.pad200[:0x3E00])
    ntr_data = bytearray(rom_bb.save(updateDeviceCapacity=True))

    with open(bb2_str, 'rb') as f:
        f.seek(0x1C0)
        arm9i_off = struct.unpack('<I', f.read(4))[0]
        f.seek(0x210)
        dsi_total = struct.unpack('<I', f.read(4))[0]
        assert arm9i_off == TWL_ORIG_ARM9I_OFF and dsi_total == TWL_ORIG_TOTAL_END
        f.seek(arm9i_off)
        dsi_region = f.read(dsi_total - arm9i_off)

    new_arm9i_off = TWL_ORIG_ARM9I_OFF + TWL_SHIFT_DELTA  # 0x1F803000
    new_dsi_total = TWL_ORIG_TOTAL_END + TWL_SHIFT_DELTA  # 0x1F86C400
    assert len(ntr_data) <= TWL_NEW_BASE, f'Packed NTR {len(ntr_data):#x} exceeds TWL base {TWL_NEW_BASE:#x}!'
    assert new_dsi_total <= 0x20000000, f'Final ROM {new_dsi_total:#x} exceeds 512 MB NDS limit!'

    # Update TWL/DSi region pointers in header so NTR and TWL regions never overlap, and recompute NDS header CRC16
    twl_blk = TWL_NEW_BASE >> 19  # 0x03F0
    struct.pack_into('<HH', ntr_data, 0x90, twl_blk, twl_blk)
    for hdr_off in (0x1C0, 0x1D0, 0x1E8, 0x220):
        old_v = struct.unpack_from('<I', ntr_data, hdr_off)[0]
        struct.pack_into('<I', ntr_data, hdr_off, old_v + TWL_SHIFT_DELTA)
    struct.pack_into('<I', ntr_data, 0x210, new_dsi_total)
    struct.pack_into('<H', ntr_data, 0x15E, crc16_modbus(bytes(ntr_data[:0x15E])))

    print(f'  Packed NTR size: {len(ntr_data):#010x} ({len(ntr_data)/(1024*1024):.2f} MB), relocated arm9iOff={new_arm9i_off:#010x}')
    ntr_data.extend(b'\xFF' * (new_arm9i_off - len(ntr_data)))
    ntr_data.extend(dsi_region)
    assert len(ntr_data) == new_dsi_total
    with open(out_rom, 'wb') as f:
        f.write(ntr_data)
    sz = os.path.getsize(out_rom)
    print(f'Saved {out_rom}: {sz:,} bytes ({sz / (1024 * 1024):.2f} MB)')


if __name__ == '__main__':
    main()
