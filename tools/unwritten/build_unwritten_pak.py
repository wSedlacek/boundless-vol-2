#!/usr/bin/env python3
"""Build the 3DS-exclusive Pokémon Unwritten dual-era `.pak` from Vol. 2 + BW1 ROMs.

Reads:
  1. Vol. 2 Boundless Black 2 Enhanced/Redux ROM (default: build/nds/bb2_enhanced_redux.nds
     or roms/boundless_black2_enhanced.nds via tools/workspace.py)
  2. Clean Pokemon Black (USA, Europe) ROM (roms/Pokémon Black (USA, Europe).nds,
     SHA-1 verified against IRBO No-Intro)

Relocates and appends all 427 BW1 zones, 282 areas, 255 matrices, 649 map chunks,
282 texture sets, 116 prop bundles + textures, 764 OW models + actor configs,
428 zone entity tables, 899 field scripts, 472 story text banks, 616 trainers,
and 112 wild encounter tables into Vol. 2's NitroFS at deterministic base indices
from `unwritten_layout.py`. Local builds append Platinum Reforged and its battle
backgrounds and write the pak and manifest under `build/unwritten/`.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
import re
import struct
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import ndspy.narc  # noqa: E402
import ndspy.rom  # noqa: E402

from tools.port.cia_inputs import write_pak_v2  # noqa: E402
from tools.nds.build_patch import (  # noqa: E402
    patch_blackout_follower_recall,
    patch_heal_follower_recall,
    patch_intro_text,
)
from tools.story.stage_inspect import (  # noqa: E402
    CHUNK_TILES, decode_sec1_tile, extract_sec1_from_chunk, parse_matrix_blob, parse_zone_entities,
)
from tools.unwritten.field_events import audit_events, map_events  # noqa: E402
from tools.unwritten.cameos import GUESTS, place_guests  # noqa: E402
from tools.unwritten.teams import act_one_teams, compile_teams, encode_guests, encode_regional_trainer, gym_partners, johto_extra_trainers, kanto_trainers, reunion_bosses, verify_base_parties  # noqa: E402
from tools.unwritten.bw1_badge_case import build_badge_case  # noqa: E402
from tools.unwritten.aspertia import lookout_dialogue, lookout_script  # noqa: E402
from tools.unwritten.apply_heartfelt_maps import apply_heartfelt_johto_maps  # noqa: E402
from tools.unwritten.johto_trainers import apply_johto_option_a_trainers  # noqa: E402
from tools.unwritten.story_scripts import apply_unwritten_story_scripts  # noqa: E402
from tools.unwritten.story_act2_and_gyms import apply_act2_and_gym_story_patches  # noqa: E402
from tools.unwritten.gag_endings import add_loss_messages, apply_gag_endings  # noqa: E402
from tools.unwritten import kanto_region  # noqa: E402
from tools.unwritten.kanto import NEW_ZONES, PWT_CAMEO_SHEETS, apply_kanto, patch_chargestone_pokedex, patch_mistralton_colress, patch_pwt_cameo_sheet  # noqa: E402
from tools.unwritten.stage_exits import audit_stage_exits  # noqa: E402
from tools.unwritten.story_act3_expansion import (  # noqa: E402
    apply_unwritten_act3_expansion,
    patch_unwritten_cameo_mart_rewards,
)
from tools.unwritten.story_johto_siege import (  # noqa: E402
    GIOVANNI_OW_TEX_ID,
    SCRIPT_LANDINGS,
    apply_johto_siege_and_epilogue_patches,
    patch_giovanni_ow_sprite,
)
from tools.unwritten.team_design import challenge_roster  # noqa: E402
from tools.unwritten.base_lib import BB2Lookup, _decode_raw_n092_party, duplicate_species  # noqa: E402
from tools.unwritten.trainer_profiles import (  # noqa: E402
    PackedTeams, RouteSets, act_one_tier, build_tr3d_trainer_block, personal_stats, upgrade_route_party,
)
from tools.unwritten.unwritten_layout import (  # noqa: E402
    BW1_BLACK_US_SHA1,
    BW1_HIDDEN_ITEM_FLAG_START,
    BW1_OV010_HIDDEN_ITEM_TABLE_ADDR,
    BW1_OV021_OFFSET_TABLE_ADDR,
    BW1_OV021_SLOPE_TABLE_ADDR,
    ROSA_COMPANION_OW_TEX_ID,
    UNWRITTEN_BW1_ACTOR_COUNT_MAX,
    UNWRITTEN_BW1_ACTOR_TABLE_BASE,
    UNWRITTEN_BW1_AREA_BASE,
    UNWRITTEN_BW1_FRONT_SPRITE_BASE,
    UNWRITTEN_BW1_ENCOUNTER_BASE,
    UNWRITTEN_BW1_ENTITY_BASE,
    UNWRITTEN_BW1_EXT_PROP_BASE,
    UNWRITTEN_BW1_FLAG_BASE,
    UNWRITTEN_BW1_HABITAT_TABLE_FILE,
    UNWRITTEN_BW1_HIDDEN_ITEM_COUNT,
    UNWRITTEN_BW1_HIDDEN_ITEM_SCRIPT_START,
    UNWRITTEN_BW1_INT_PROP_BASE,
    UNWRITTEN_BW1_MAP_BASE,
    UNWRITTEN_BW1_MATRIX_BASE,
    UNWRITTEN_BW1_OBJ_CODE_BASE,
    UNWRITTEN_BW1_OFFSET_TABLE_COUNT,
    UNWRITTEN_BW1_OW_GFX_BASE,
    UNWRITTEN_BW1_SCRIPT_FILE_BASE,
    UNWRITTEN_BW1_SLOPE_TABLE_COUNT,
    UNWRITTEN_BW1_TEX_BASE,
    UNWRITTEN_BW1_AREA_FILE_BASE,
    UNWRITTEN_BW1_BADGE_TEXT_BANK,
    UNWRITTEN_BW1_TOWNMAP_DATA_FILE,
    UNWRITTEN_BW1_TOWNMAP_GRA_BASE,
    UNWRITTEN_BW1_TOWNMAP_GRA_COUNT,
    UNWRITTEN_BW1_TOWNMAP_PLACE_COUNT,
    UNWRITTEN_BW1_TOWNMAP_TEXT_BANK,
    UNWRITTEN_BW1_TEXT_BANK_BASE,
    UNWRITTEN_BW1_TRAINER_BASE,
    UNWRITTEN_BW1_WORK_BASE,
    UNWRITTEN_BW1_XTRANS_CALL_COUNT,
    UNWRITTEN_BW1_XTRANS_GFX_BASE,
    UNWRITTEN_BW1_XTRANS_PERSON_BASE,
    UNWRITTEN_BW1_XTRANS_SCRIPT_BASE,
    UNWRITTEN_BW1_XTRANS_TEXT_BASE,
    UNWRITTEN_BW1_ZONE_BASE,
    UNWRITTEN_BW1_ZONE_COUNT,
    UNWRITTEN_PAK_BUILD_ID,
    CELEBI_OW_TEX_ID,
    SNEASEL_OW_TEX_ID,
    UNWRITTEN_CELEBI_OBJ_CODE,
    UNWRITTEN_ROSA_COMPANION_OBJ_CODE,
    UNWRITTEN_SNEASEL_OBJ_CODE,
    UNWRITTEN_WEAVILE_OBJ_CODE,
    WEAVILE_OW_TEX_ID,
)
from tools.workspace import REFORGED_REQUIRED, battle_bg_mode, find_sinnoh_rom, find_vanilla_black2, find_vanilla_white1, find_vanilla_white2, search_roots, sha1_file, unwritten_base_rom  # noqa: E402

ZONE_STRUCT = struct.Struct("<BBHHHHH4HHHHHHHHHiii")
AREA_STRUCT = struct.Struct("<HHBBBBBB")
ACTOR_STRUCT = struct.Struct("<HBBBBBBBBBBBbbbHHHHHH")
BG_STRUCT = struct.Struct("<HHHH12s")
NPC_STRUCT = struct.Struct("<12HI8s")
WARP_STRUCT = struct.Struct("<HHBBH12s")
TRIGGER_STRUCT = struct.Struct("<5H10sH")

assert ZONE_STRUCT.size == 48
assert AREA_STRUCT.size == 10
assert ACTOR_STRUCT.size == 28


def load_narc(rom: ndspy.rom.NintendoDSRom, path: str) -> list[bytes]:
    return [bytes(f) for f in ndspy.narc.NARC(rom.files[rom.filenames.idOf(path)]).files]


def save_narc(rom: ndspy.rom.NintendoDSRom, path: str, files: list[bytes]) -> int:
    narc = ndspy.narc.NARC()
    narc.files = list(files)
    blob = narc.save()
    rom.files[rom.filenames.idOf(path)] = blob
    return len(blob)


def read_nds_nitrofs_file(rom_path: Path, rel_path: str) -> bytes:
    """Read one NitroFS file directly via NDS FNT/FAT seek without loading the full ROM."""
    parts = [p for p in rel_path.strip("/").split("/") if p]
    with rom_path.open("rb") as fp:
        fp.seek(0x40)
        fnt_off, fnt_size, fat_off, fat_size = struct.unpack("<4I", fp.read(16))
        fp.seek(fnt_off)
        fnt = fp.read(fnt_size)
        dir_id = 0xF000
        file_id: int | None = None
        for depth, target in enumerate(parts):
            want_dir = depth < len(parts) - 1
            sub_off, cur_fid, _ = struct.unpack_from("<IHH", fnt, (dir_id & 0x0FFF) * 8)
            pos = sub_off
            matched = False
            while pos < len(fnt):
                hdr = fnt[pos]
                pos += 1
                if hdr == 0:
                    break
                is_dir = bool(hdr & 0x80)
                name_len = hdr & 0x7F
                name = fnt[pos : pos + name_len].decode("latin1")
                pos += name_len
                if is_dir:
                    sub_dir = struct.unpack_from("<H", fnt, pos)[0]
                    pos += 2
                    if want_dir and name == target:
                        dir_id = sub_dir
                        matched = True
                        break
                else:
                    if not want_dir and name == target:
                        file_id = cur_fid
                        matched = True
                        break
                    cur_fid += 1
            if not matched:
                raise FileNotFoundError(f"{rel_path!r} not found in {rom_path}")
        assert file_id is not None and (file_id + 1) * 8 <= fat_size
        fp.seek(fat_off + file_id * 8)
        start, end = struct.unpack("<II", fp.read(8))
        fp.seek(start)
        return fp.read(end - start)


def find_bw1_rom() -> Path:
    names = [
        "roms/Pokémon Black (USA, Europe).nds",
        "roms/Pokemon Black (USA, Europe).nds",
        "roms/black.nds",
    ]
    for root in search_roots(ROOT):
        for rel in names:
            p = root / rel
            if p.is_file():
                return p
    raise FileNotFoundError(
        "Could not locate clean Pokemon Black (USA, Europe) ROM in roms/."
    )


def _read_sdat_symb_list(sdat_bytes: bytes, list_idx: int) -> dict[int, str]:
    symb_off, symb_sz = struct.unpack_from("<II", sdat_bytes, 0x10)
    if symb_off == 0 or symb_sz == 0:
        return {}
    lst_off = struct.unpack_from("<I", sdat_bytes, symb_off + 8 + list_idx * 4)[0]
    count = struct.unpack_from("<I", sdat_bytes, symb_off + lst_off)[0]
    out: dict[int, str] = {}
    for i in range(count):
        str_off = struct.unpack_from("<I", sdat_bytes, symb_off + lst_off + 4 + i * 4)[0]
        if str_off and str_off < symb_sz:
            end = sdat_bytes.index(0, symb_off + str_off)
            out[i] = sdat_bytes[symb_off + str_off : end].decode("ascii", errors="replace")
    return out


def merge_bgm_into_sdat(source: bytes, target: bytes, *, heartfelt=False, platinum=False) -> tuple[bytes, dict[int, int], list[tuple[int, int, str]]]:
    """Append local Nitro music and its bank and wave dependencies to the compact BB2 archive."""
    src_seq_names = _read_sdat_symb_list(source, 0)
    src_bnk_names = _read_sdat_symb_list(source, 2)
    src_wa_names = _read_sdat_symb_list(source, 3)

    def target_ids(table):
        # Heartfelt and Platinum use their own instrument banks even where symbol names match.
        if heartfelt or platinum:
            return {}
        return {name: i for i, name in _read_sdat_symb_list(target, table).items()}

    dst_seq_by_name = target_ids(0)
    dst_bnk_by_name = target_ids(2)
    dst_wa_by_name = target_ids(3)

    # Parse source SDAT INFO + FAT (standard Nitro offset-table layout)
    io1 = struct.unpack_from("<I", source, 0x18)[0]
    fo1 = struct.unpack_from("<I", source, 0x20)[0]
    fat1_cnt = struct.unpack_from("<I", source, fo1 + 8)[0]
    fat1 = [struct.unpack_from("<II", source, fo1 + 12 + i * 16) for i in range(fat1_cnt)]
    l1_seq = struct.unpack_from("<I", source, io1 + 8)[0]
    l1_bnk = struct.unpack_from("<I", source, io1 + 16)[0]
    l1_wa = struct.unpack_from("<I", source, io1 + 20)[0]

    def src_file(fid: int, magic: bytes) -> bytes:
        off, sz = fat1[fid]
        if source[off : off + 4] != magic or off + sz > len(source):
            raise ValueError(f"Invalid {magic!r} dependency at SDAT file {fid}")
        return source[off : off + sz]

    # Parse BB2 B2CT SDAT header & packed INFO tables
    io2, isz2, fo2, fsz2, po2, psz2 = struct.unpack_from("<6I", target, 0x18)
    assert target[:4] == b"SDAT" and struct.unpack_from("<I", target, 8)[0] == len(target)
    assert target[io2 + 60 : io2 + 64] == b"B2CT", "Expected B2CT compacted BB2 SDAT"

    tbl_rel = [struct.unpack_from("<I", target, io2 + 8 + 4 * k)[0] for k in range(8)]
    old_seq_cnt = struct.unpack_from("<I", target, io2 + tbl_rel[0])[0]
    old_bnk_cnt = struct.unpack_from("<I", target, io2 + tbl_rel[2])[0]
    old_wa_cnt = struct.unpack_from("<I", target, io2 + tbl_rel[3])[0]
    old_fat_cnt = struct.unpack_from("<I", target, fo2 + 8)[0]

    pad_seqs = 0
    if heartfelt:
        # Main score and GB Sounds, excluding tests, item jingles and sound effects.
        if old_seq_cnt != 3047:
            raise ValueError("Heartfelt sequence base no longer matches UNWRITTEN_HG_OFFSET")
        missing = [(i, src_seq_names[i]) for i in (*range(1004, 1183), *range(1216, 1358))]
    elif platinum:
        # Keep Platinum sequences at a fixed base (3368) whether Heartfelt Gold is present or not.
        if old_seq_cnt == 3047:
            pad_seqs = 321
        elif old_seq_cnt != 3368:
            raise ValueError(f"Platinum sequence base {old_seq_cnt} disagrees with UNWRITTEN_PT_BASE (3368)")
        missing = [(i, src_seq_names[i]) for i in range(1004, 1223) if i in src_seq_names]
    else:
        missing = sorted((i, name) for i, name in src_seq_names.items()
                         if "BGM" in name and name not in dst_seq_by_name)

    new_blobs: list[bytes] = []
    new_seq_recs = bytearray()
    if pad_seqs:
        # Volume=0 sentinel entries keep UNWRITTEN_PT_BASE stable while letting Jukebox detect absent HG.
        new_seq_recs.extend(bytes(12) * pad_seqs)
    new_bnk_recs = bytearray()
    new_wa_recs = bytearray()

    added_bnk_map: dict[int, int] = {}
    added_wa_map: dict[int, int] = {}
    imported: list[tuple[int, int, str]] = []
    id_map: dict[int, int] = {}

    for sid, name in src_seq_names.items():
        if name in dst_seq_by_name:
            id_map[sid] = dst_seq_by_name[name]

    def alloc_file(blob: bytes) -> int:
        fid = old_fat_cnt + len(new_blobs)
        new_blobs.append(blob)
        return fid

    for k, (sid, name) in enumerate(missing):
        unwritten_sid = old_seq_cnt + pad_seqs + k
        seo = struct.unpack_from("<I", source, io1 + l1_seq + 4 + sid * 4)[0]
        sfid, _sunk, src_bank, vol, cpr, ppr, ply = struct.unpack_from("<HHHBBBB", source, io1 + seo)
        if heartfelt or platinum:
            ply = 0  # Gen V routes both field and battle music to the BGM player.
        new_sfid = alloc_file(src_file(sfid, b"SSEQ"))

        bname = src_bnk_names[src_bank]
        if bname in dst_bnk_by_name:
            unwritten_bank = dst_bnk_by_name[bname]
        elif src_bank in added_bnk_map:
            unwritten_bank = added_bnk_map[src_bank]
        else:
            beo = struct.unpack_from("<I", source, io1 + l1_bnk + 4 + src_bank * 4)[0]
            bfid, _bunk, w0, w1, w2, w3 = struct.unpack_from("<HHHHHH", source, io1 + beo)
            new_bfid = alloc_file(src_file(bfid, b"SBNK"))
            out_waves = []
            for w in (w0, w1, w2, w3):
                if w == 0xFFFF:
                    out_waves.append(0xFFFF)
                else:
                    wname = src_wa_names[w]
                    if wname in dst_wa_by_name:
                        out_waves.append(dst_wa_by_name[wname])
                    elif w in added_wa_map:
                        out_waves.append(added_wa_map[w])
                    else:
                        weo = struct.unpack_from("<I", source, io1 + l1_wa + 4 + w * 4)[0]
                        wfid, _wunk = struct.unpack_from("<HH", source, io1 + weo)
                        new_wfid = alloc_file(src_file(wfid, b"SWAR"))
                        unwritten_wa = old_wa_cnt + len(added_wa_map)
                        added_wa_map[w] = unwritten_wa
                        new_wa_recs.extend(struct.pack("<HH", new_wfid, 0))
                        out_waves.append(unwritten_wa)
            unwritten_bank = old_bnk_cnt + len(added_bnk_map)
            added_bnk_map[src_bank] = unwritten_bank
            new_bnk_recs.extend(struct.pack("<HHHHHH", new_bfid, 0, *out_waves))

        new_seq_recs.extend(struct.pack("<HHH6B", new_sfid, 0, unwritten_bank, vol, cpr, ppr, ply, 0, 0))
        id_map[sid] = unwritten_sid
        imported.append((sid, unwritten_sid, name))

    # Rebuild INFO block cleanly: append to packed tables 0 (seq), 2 (bank), 3 (wave)
    d0 = len(new_seq_recs)
    d2 = len(new_bnk_recs)
    d3 = len(new_wa_recs)
    d_tail = d0 + d2 + d3
    new_info_sz = isz2 + d_tail
    if new_info_sz > 0x14000:
        raise ValueError(f"Merged SDAT INFO size 0x{new_info_sz:x} exceeds static sBoundlessSndArcInfoBuf (0x14000)")

    old_info = target[io2 : io2 + isz2]
    t0, t1, t2, t3, t4 = tbl_rel[0], tbl_rel[1], tbl_rel[2], tbl_rel[3], tbl_rel[4]

    seg_hdr_t0 = bytearray(old_info[:t1])
    struct.pack_into("<I", seg_hdr_t0, t0, old_seq_cnt + pad_seqs + len(imported))
    seg_t1_t2 = bytearray(old_info[t1:t3])
    struct.pack_into("<I", seg_t1_t2, t2 - t1, old_bnk_cnt + len(added_bnk_map))
    seg_t3 = bytearray(old_info[t3:t4])
    struct.pack_into("<I", seg_t3, 0, old_wa_cnt + len(added_wa_map))
    seg_tail = bytearray(old_info[t4:])

    # Relocate info-relative offsets inside INFO[4..7] offset tables
    for k in range(4, 8):
        rel_in_tail = tbl_rel[k] - t4
        cnt = struct.unpack_from("<I", seg_tail, rel_in_tail)[0]
        for i in range(cnt):
            p = rel_in_tail + 4 + i * 4
            o = struct.unpack_from("<I", seg_tail, p)[0]
            if o != 0:
                struct.pack_into("<I", seg_tail, p, o + d_tail)

    new_info = bytearray()
    new_info.extend(seg_hdr_t0)
    new_info.extend(new_seq_recs)
    new_info.extend(seg_t1_t2)
    new_info.extend(new_bnk_recs)
    new_info.extend(seg_t3)
    new_info.extend(new_wa_recs)
    new_info.extend(seg_tail)
    assert len(new_info) == new_info_sz

    # Patch INFO header block size and table offsets 1..7
    struct.pack_into("<I", new_info, 4, new_info_sz)
    new_tbl_rel = [
        tbl_rel[0],
        tbl_rel[1] + d0,
        tbl_rel[2] + d0,
        tbl_rel[3] + d0 + d2,
        tbl_rel[4] + d_tail,
        tbl_rel[5] + d_tail,
        tbl_rel[6] + d_tail,
        tbl_rel[7] + d_tail,
    ]
    for k, v in enumerate(new_tbl_rel):
        struct.pack_into("<I", new_info, 8 + 4 * k, v)

    # Rebuild FAT + FILE sections (preserving all existing BB2 file bytes verbatim)
    new_fat_cnt = old_fat_cnt + len(new_blobs)
    assert new_fat_cnt < 65535
    new_fo = io2 + new_info_sz
    new_po = (new_fo + 12 + new_fat_cnt * 16 + 31) & ~31
    new_fat_sz = new_po - new_fo
    file_shift = new_po - po2

    new_fat = bytearray(new_fat_sz)
    new_fat[0:4] = b"FAT "
    struct.pack_into("<II", new_fat, 4, new_fat_sz, new_fat_cnt)
    old_payload_start = po2 + 16
    for i in range(old_fat_cnt):
        a, sz = struct.unpack_from("<II", target, fo2 + 12 + i * 16)
        if sz:
            assert a >= old_payload_start and a + sz <= len(target)
            struct.pack_into("<II", new_fat, 12 + i * 16, a + file_shift, sz)
        else:
            struct.pack_into("<II", new_fat, 12 + i * 16, a, 0)

    # Assemble appended FILE blobs at 32-byte boundaries
    appended_parts: list[bytes] = []
    pos = len(target) + file_shift
    for k, blob in enumerate(new_blobs):
        dst = (pos + 31) & ~31
        if dst > pos:
            appended_parts.append(bytes(dst - pos))
        struct.pack_into("<II", new_fat, 12 + (old_fat_cnt + k) * 16, dst, len(blob))
        appended_parts.append(blob)
        pos = dst + len(blob)
    end = (pos + 31) & ~31
    if end > pos:
        appended_parts.append(bytes(end - pos))

    new_hdr = bytearray(target[:io2])
    struct.pack_into("<I", new_hdr, 0x08, end)
    struct.pack_into("<I", new_hdr, 0x1C, new_info_sz)
    struct.pack_into("<I", new_hdr, 0x20, new_fo)
    struct.pack_into("<I", new_hdr, 0x24, new_fat_sz)
    struct.pack_into("<I", new_hdr, 0x28, new_po)
    struct.pack_into("<I", new_hdr, 0x2C, end - new_po)

    new_file_hdr = struct.pack("<4sIII", b"FILE", end - new_po, new_fat_cnt, 0)
    merged = b"".join([new_hdr, new_info, new_fat, new_file_hdr, target[old_payload_start:], *appended_parts])
    assert len(merged) == end
    return merged, id_map, imported


def pad_and_extend_narc(base_files: list[bytes], base_index: int, add_files: list[bytes], pad_blob: bytes = b"") -> list[bytes]:
    if len(base_files) > base_index:
        raise ValueError(
            f"Vol. 2 NARC has {len(base_files)} entries which exceeds deterministic base {base_index}"
        )
    out = list(base_files)
    while len(out) < base_index:
        out.append(pad_blob)
    out.extend(add_files)
    return out


def relocate_matrix(data: bytes) -> bytes:
    has_zones, unk, w, h = struct.unpack_from("<HHHH", data, 0)
    count = w * h
    maps = list(struct.unpack_from(f"<{count}I", data, 8))
    rel_maps = [m if m == 0xFFFFFFFF else (m + UNWRITTEN_BW1_MAP_BASE) for m in maps]
    buf = bytearray(struct.pack("<HHHH", has_zones, unk, w, h))
    buf.extend(struct.pack(f"<{count}I", *rel_maps))
    if has_zones:
        zones = list(struct.unpack_from(f"<{count}I", data, 8 + count * 4))
        rel_zones = [z if z == 0xFFFFFFFF else (z + UNWRITTEN_BW1_ZONE_BASE) for z in zones]
        buf.extend(struct.pack(f"<{count}I", *rel_zones))
    return bytes(buf)


def bw1_prop_bundle(area_idx: int, exterior: int) -> int:
    # In BW1, AreaData[0] is NOT the prop bundle index (BW2 added propBundleId there);
    # BW1 indexes exterior prop bundles a/2/2/9[0..51] by (area_idx - 2) // 4 for seasonal
    # exterior areas 2..209 and interior prop bundles a/2/3/0[0..63] by (area_idx - 210)
    # for interior areas 210..273.
    if exterior:
        return (area_idx - 2) // 4 if 2 <= area_idx < 210 else 0
    return area_idx - 210 if 210 <= area_idx < 274 else 0


def relocate_area_record(area_idx: int, rec: bytes) -> bytes:
    _bw1_f0, tex_set, srt_anim, pat_anim, exterior, lights, edge_tbl, actor_mat = AREA_STRUCT.unpack(rec)
    base = UNWRITTEN_BW1_EXT_PROP_BASE if exterior else UNWRITTEN_BW1_INT_PROP_BASE
    prop_bundle = base + bw1_prop_bundle(area_idx, exterior)
    return AREA_STRUCT.pack(
        prop_bundle,
        tex_set + UNWRITTEN_BW1_TEX_BASE,
        srt_anim,
        pat_anim,
        exterior,
        lights,
        edge_tbl,
        actor_mat,
    )


def relocate_bw1_flag(flag: int) -> int:
    # 0 = none; 0x0001..0x0063 = map-local flags (reset per zone); 0x4000+ = temp flags
    if flag == 0 or flag <= 0x0063 or flag >= 0x4000:
        return flag
    return UNWRITTEN_BW1_FLAG_BASE + flag


def relocate_bw1_work(var_id: int) -> int:
    # 0x4000..0x401F = map-local work vars; 0x4020..0x41FF = saved BW1 work vars
    if 0x4020 <= var_id <= 0x41FF:
        return UNWRITTEN_BW1_WORK_BASE + (var_id - 0x4000)
    return var_id


def relocate_bw1_script_id(scr: int) -> int:
    # Trainer scripts: 3000..4999 (normal) and 5000..6999 (pair second)
    if 3000 <= scr < 5000:
        tr = scr - 3000
        if tr < 1000:
            return 3000 + UNWRITTEN_BW1_TRAINER_BASE + tr
    elif 5000 <= scr < 7000:
        tr = scr - 5000
        if tr < 1000:
            return 5000 + UNWRITTEN_BW1_TRAINER_BASE + tr
    return scr


# Object codes the engine tests by number, with the same record and model in both games: Strength boulders (109 and
# some 0x2000 models), codes that read their sprite from a work value (162..177) and the wide barrier 185.
# Relocating them would leave the actor invisible, one tile wide or impossible to push.
BW1_ENGINE_OBJ_CODES = frozenset({109, *range(162, 178), 185, *range(0x2000, 0x200A)}) - {0x2004}


def relocate_zone_entities(data: bytes, bw1_code_to_new: dict[int, int]) -> bytes:
    if len(data) <= 4:
        return data
    body_sz = struct.unpack_from("<I", data, 0)[0]
    bg_cnt, ow_cnt, wp_cnt, tr_cnt = data[4], data[5], data[6], data[7]
    out = bytearray(data[:8])
    off = 8

    # BG events (20B)
    for _ in range(bg_cnt):
        scr, kind, u2, u3, tail = BG_STRUCT.unpack_from(data, off)
        out.extend(BG_STRUCT.pack(relocate_bw1_script_id(scr), kind, u2, u3, tail))
        off += BG_STRUCT.size

    # NPCs (36B)
    for _ in range(ow_cnt):
        vals = list(NPC_STRUCT.unpack_from(data, off))
        # vals[0]=id, vals[1]=obj_code, vals[2]=move_code, vals[3]=event_type, vals[4]=flag, vals[5]=script
        obj_code = vals[1]
        if obj_code in bw1_code_to_new and obj_code != 0:
            vals[1] = bw1_code_to_new[obj_code]
        vals[4] = relocate_bw1_flag(vals[4])
        vals[5] = relocate_bw1_script_id(vals[5])
        out.extend(NPC_STRUCT.pack(*vals))
        off += NPC_STRUCT.size

    # Warps (20B)
    for _ in range(wp_cnt):
        dest_zone, dest_warp, direction, trans, rail, tail = WARP_STRUCT.unpack_from(data, off)
        if dest_zone != 0xFFFF:
            dest_zone += UNWRITTEN_BW1_ZONE_BASE
        out.extend(WARP_STRUCT.pack(dest_zone, dest_warp, direction, trans, rail, tail))
        off += WARP_STRUCT.size

    # Triggers (22B)
    for _ in range(tr_cnt):
        scr, val, var_id, u3, u4, mid, tail_u16 = TRIGGER_STRUCT.unpack_from(data, off)
        out.extend(
            TRIGGER_STRUCT.pack(
                relocate_bw1_script_id(scr),
                val,
                relocate_bw1_work(var_id),
                u3,
                u4,
                mid,
                tail_u16,
            )
        )
        off += TRIGGER_STRUCT.size

    # Init scripts trailer (relocate any saved var refs in conditional init scripts)
    # Structure: u32 init_size followed by entries of type/script or (type, offset)
    out.extend(data[off:])
    assert len(out) == len(data), f"Entity size drift: {len(out)} != {len(data)}"
    assert struct.unpack_from("<I", out, 0)[0] == body_sz
    return bytes(out)


def relocate_zone_header(rec: bytes, bgm_map: dict[int, int], camera_bounds: dict[int, int],
                         cold_storage_place_id: int = 36) -> bytes:
    vals = list(ZONE_STRUCT.unpack(rec))
    # map_type(0), npc_cache(1), area(2), matrix(3), scripts(4), init_scripts(5), text(6),
    # bgm[4](7..10), encounters(11), entities(12), parent(13), place(14), env(15), flags(16),
    # cam_bound(17), icon(18), fly_x(19), fly_y(20), fly_z(21)
    vals[1] = 24  # NPC_CACHE_NONE: always read relocated actors directly from a/0/4/7[0]
    vals[2] += UNWRITTEN_BW1_AREA_BASE
    vals[3] += UNWRITTEN_BW1_MATRIX_BASE
    vals[4] += UNWRITTEN_BW1_SCRIPT_FILE_BASE
    vals[5] += UNWRITTEN_BW1_SCRIPT_FILE_BASE
    vals[6] += UNWRITTEN_BW1_TEXT_BANK_BASE
    for i in range(7, 11):
        vals[i] = bgm_map.get(vals[i], vals[i])
    enc_raw = vals[11]
    enc_tbl = enc_raw & 0x1FFF
    if enc_tbl != 0x1FFF:
        vals[11] = (enc_raw & ~0x1FFF) | (enc_tbl + UNWRITTEN_BW1_ENCOUNTER_BASE)
    vals[12] += UNWRITTEN_BW1_ENTITY_BASE
    vals[13] += UNWRITTEN_BW1_ZONE_BASE
    vals[17] = camera_bounds.get(vals[17], vals[17])
    # BW1 has no place-name icons (0 everywhere), and Black 2's file at icon 0 + 2 isn't a sprite:
    # entering a map would crash the banner. Use Black 2's generic banner icon.
    if vals[18] & 0x1FFF == 0:
        vals[18] |= 15
    if (vals[14] & 0x3FF) == 36 and cold_storage_place_id != 36:
        vals[14] = (vals[14] & ~0x3FF) | (cold_storage_place_id & 0x3FF)
    return ZONE_STRUCT.pack(*vals)


# Habitat icon for BW1 places Black 2 has no habitat for.
BW1_ONLY_HABITAT_ICONS = {
    10: 6,  # Driftveil City (water)
    23: 0,  # Route 10
    36: 3,  # Cold Storage
    40: 5,  # Victory Road
    59: 3,  # Challenger's Cave
    73: 3,  # Trial Chamber
    74: 3,  # Guidance Chamber
}
BW1_HABITAT_MAX_SPECIES = 30
BW1_HABITAT_ENTRY = struct.Struct("<HBBB3x")  # zone, file, visit flag index, stamp slot


BW1_XTRANS_SCRIPT_FILE = 63     # BW1 a/1/3/1: faces + backgrounds are [0..62], call k's script is file 62+k
BW1_XTRANS_TEXT_BANK = 192      # BW1 a/0/0/2: call k's text is bank 191+k
BW1_TRAINER_CARD_TEXT_BANK = 187  # BW1 a/0/0/2: the badge case's leader and badge lines
BW1_TOWNMAP_TEXT_BANK = 185       # BW1 a/0/0/2: the town map's descriptions and landmarks
TOWNMAP_PLACE_SIZE = 54           # 27 u16 parameters (town_map_data.h)
TOWNMAP_PLACE_SLOTS = 85          # Black 2's TOWNMAP_PLACE_COUNT: the Pokédex map loops over every slot


def import_bw1_town_map(bw1_gra: list[bytes], bw1_data: bytes, v2_gra: list[bytes], v2_data: list[bytes]) -> dict:
    """Act I's town map: BW1's art after Black 2's, and BW1's places padded to Black 2's slot count."""
    if len(v2_gra) != UNWRITTEN_BW1_TOWNMAP_GRA_BASE or len(bw1_gra) != UNWRITTEN_BW1_TOWNMAP_GRA_COUNT:
        raise ValueError(f"town map art: Black 2 has {len(v2_gra)} files, BW1 {len(bw1_gra)}")
    if len(v2_data) != UNWRITTEN_BW1_TOWNMAP_DATA_FILE or len(bw1_data) != UNWRITTEN_BW1_TOWNMAP_PLACE_COUNT * TOWNMAP_PLACE_SIZE:
        raise ValueError(f"town map data: Black 2 has {len(v2_data)} files, BW1 {len(bw1_data)} bytes")
    # A slot no place uses: no zone, flags or text, and its touch capsule off the screen.
    pad = struct.pack("<27H", 0xFFFF, 0, 1023, 1023, 1023, 1023, 1023, 1023, 1023, 1023, 0, 1, 0, 0, 0,
                      0xFFFF, 0xFFFF, 0xFFFF, *([0xFFFF] * 6), 0, 1023, 1023)
    v2_gra += bw1_gra
    v2_data.append(bw1_data + pad * (TOWNMAP_PLACE_SLOTS - UNWRITTEN_BW1_TOWNMAP_PLACE_COUNT))
    from tools.unwritten.habitats import habitat_maps
    habitat_maps(v2_gra, v2_data, pad, TOWNMAP_PLACE_SLOTS)
    return {"art_files": len(bw1_gra), "places": UNWRITTEN_BW1_TOWNMAP_PLACE_COUNT}


def build_bw1_area_maps(n176: list[bytes], bw1_data: bytes, zd_b1: bytes, enc_out: list[bytes]) -> list[bytes]:
    """Act I's Pokédex area maps from its own encounter tables, one per Black 2 area file, in BW1's place order."""
    from tools.unwritten.base_lib import build_area_files

    if len(n176) != UNWRITTEN_BW1_AREA_FILE_BASE:
        raise ValueError(f"a/1/7/6 has {len(n176)} files; Act I's area maps expect to start at {UNWRITTEN_BW1_AREA_FILE_BASE}")
    place_encs: dict[int, list[int]] = {}
    for i in range(len(zd_b1) // ZONE_STRUCT.size):
        vals = ZONE_STRUCT.unpack_from(zd_b1, i * ZONE_STRUCT.size)
        if vals[11] & 0x1FFF != 0x1FFF:
            place_encs.setdefault(vals[14] & 0x3FF, []).append(UNWRITTEN_BW1_ENCOUNTER_BASE + (vals[11] & 0x1FFF))
    slot_encs = []
    for slot in range(UNWRITTEN_BW1_TOWNMAP_PLACE_COUNT):
        zone = struct.unpack_from("<H", bw1_data, slot * TOWNMAP_PLACE_SIZE)[0]
        pid = ZONE_STRUCT.unpack_from(zd_b1, zone * ZONE_STRUCT.size)[14] & 0x3FF
        slot_encs.append(tuple(place_encs.get(pid, ())))
    return build_area_files(slot_encs, enc_out, UNWRITTEN_BW1_AREA_FILE_BASE, TOWNMAP_PLACE_SLOTS)


def convert_bw1_xtransceiver_script(blob: bytes) -> bytes:
    """BW1 call header is persons u8[4] + backgrounds u8[4]; BW2's is persons u8[4] + zones u16[4].

    Persons move to the BW1 person range and the zone slots carry BW1 background ids (0 forest,
    1 desert), which the patched script mode reads for BW1 calls. Commands share BW2's format.
    """
    persons = [p if p == 0xFF else UNWRITTEN_BW1_XTRANS_PERSON_BASE + p for p in blob[:4]]
    if any(p != 0xFF and p >= UNWRITTEN_BW1_XTRANS_PERSON_BASE + 6 for p in persons) or any(b > 1 for b in blob[4:8]):
        raise ValueError(f"unexpected BW1 Xtransceiver call header {blob[:8].hex()}")
    return bytes(persons) + struct.pack("<4H", *blob[4:8]) + blob[8:]


def import_bw1_xtransceiver(
    bw1_tvt: list[bytes], bw1_text: list[bytes],
    v2_scripts: list[bytes], v2_gfx: list[bytes], v2_text: list[bytes],
) -> dict:
    """Act I's Xtransceiver calls: BW1's scripts, talk banks, faces and backgrounds, appended after BW2's."""
    for name, have, want in (
        ("a/2/3/4", len(v2_scripts), UNWRITTEN_BW1_XTRANS_SCRIPT_BASE),
        ("a/1/3/2", len(v2_gfx), UNWRITTEN_BW1_XTRANS_GFX_BASE),
        ("a/0/0/2", len(v2_text), UNWRITTEN_BW1_XTRANS_TEXT_BASE),
    ):
        if have != want:
            raise ValueError(f"{name} has {have} files; BW1 Xtransceiver data expects to start at {want}")
    calls = range(UNWRITTEN_BW1_XTRANS_CALL_COUNT)
    v2_scripts += [convert_bw1_xtransceiver_script(bw1_tvt[BW1_XTRANS_SCRIPT_FILE + k]) for k in calls]
    v2_text += [bw1_text[BW1_XTRANS_TEXT_BANK + k] for k in calls]
    v2_gfx += bw1_tvt[:BW1_XTRANS_SCRIPT_FILE]
    return {"calls": len(calls), "gfx_files": BW1_XTRANS_SCRIPT_FILE}


def check_bw1_only_place_zones(zd_v2: bytes, zd_b1: bytes, places_v2: list[str], places_b1: list[str]) -> list[int]:
    """BW1 zones with no Black 2 counterpart at the same number must match unwritten_campaign.c.

    A zone has none when its place differs, or when Black 2 leaves it without BW1's wild Pokemon.
    """
    def zone(zd: bytes, z: int, names: list[str]) -> tuple[str, bool]:
        vals = ZONE_STRUCT.unpack_from(zd, z * ZONE_STRUCT.size)
        pid = vals[14] & 0x3FF
        return (names[pid] if pid < len(names) else f"#{pid}"), (vals[11] & 0x1FFF) != 0x1FFF

    def bw1_only(z: int) -> bool:
        if z >= len(zd_v2) // ZONE_STRUCT.size:
            return True
        (place_b1, wild_b1), (place_v2, wild_v2) = zone(zd_b1, z, places_b1), zone(zd_v2, z, places_v2)
        return place_b1 != place_v2 or (wild_b1 and not wild_v2)

    expected = [z for z in range(len(zd_b1) // ZONE_STRUCT.size) if bw1_only(z)]
    source = (ROOT / "compat/unwritten/src/unwritten_campaign.c").read_text()
    table = re.search(r"kBw1OnlyPlaceZones\[\] = \{([^}]*)\}", source)
    native = [int(v) for v in re.findall(r"(\d+)u", table.group(1))] if table else None
    if native != expected:
        raise ValueError(f"unwritten_campaign.c kBw1OnlyPlaceZones {native} != cartridges' BW1-only places {expected}")
    return expected


BW1_RAIL_TABLE_OFF = 0x9A010  # ARM9: 11 zones that Fly reaches by rail, then 20 of zone:11 | rail header:5
BW1_RAIL_ARRIVALS, BW1_RAIL_ZONES = 11, 20


def import_bw1_rails(rails: list[bytes], headers: list[bytes], bw1: ndspy.rom.NintendoDSRom) -> int:
    """Give Act I's curved maps (Castelia, Skyarrow Bridge, ...) their rails.

    Black 2 kept most of Black's rails, so only the changed ones are added. unwritten_campaign.c maps zones to headers.
    """
    source, source_headers = load_narc(bw1, "a/0/7/9"), load_narc(bw1, "a/1/0/9")
    if len(rails) != 50 or len(headers) != 25 or len(source) != 34 or len(source_headers) != 17:
        raise ValueError("Unexpected rail layout")
    half, header_of = len(rails) // 2, {}
    new_rails, new_tiles = [], []
    for i, header in enumerate(source_headers):
        rail_id, camera = struct.unpack("<HH", header)
        pair = source[rail_id], source[rail_id + 17]
        for j, ours in enumerate(headers):
            file_id, our_camera = struct.unpack("<HH", ours)
            if file_id < half and our_camera == camera and (rails[file_id], rails[file_id + half]) == pair:
                header_of[i] = j
                break
        else:
            header_of[i] = 25 + len(new_rails)
            headers.append(struct.pack("<HH", half + len(new_rails), camera))
            new_rails.append(pair[0])
            new_tiles.append(pair[1])
    # The game finds a rail's tiles halfway through the archive.
    rails[half:half] = new_rails
    rails.extend(new_tiles)
    table = struct.unpack_from(f"<{BW1_RAIL_ARRIVALS + BW1_RAIL_ZONES}H", ndspy.codeCompression.decompress(bw1.arm9),
                               BW1_RAIL_TABLE_OFF)
    arrivals = table[:BW1_RAIL_ARRIVALS]
    expected = {v & 0x7FF: (header_of[v >> 11], int((v & 0x7FF) in arrivals)) for v in table[BW1_RAIL_ARRIVALS:]}
    source_c = (ROOT / "compat/unwritten/src/unwritten_campaign.c").read_text()
    body = re.search(r"kBw1Rails\[\] = \{(.*?)\};", source_c, re.S)
    native = {int(z): (int(h), int(a)) for z, h, a in re.findall(r"\{(\d+), (\d+), (\d)\}", body.group(1))} if body else None
    if native != expected:
        raise ValueError(f"unwritten_campaign.c kBw1Rails {native} != the cartridge's rails {expected}")
    return len(new_rails)


def build_bw1_habitats(n296: list[bytes], zd_b1: bytes, enc_out: list[bytes]) -> dict:
    """Append Act I's habitat table and files to a/2/9/6.

    Each BW1 place with wild encounters gets a habitat file built from its imported encounter
    tables; a place with more species than a habitat page holds is split by zone.
    """
    from tools.unwritten.base_lib import HABITAT_ENC_MAP, build_habitat_file
    from tools.unwritten.habitats import EXTRA_PAGES, PAST_STAMPS

    if len(n296) != UNWRITTEN_BW1_HABITAT_TABLE_FILE:
        raise ValueError(f"a/2/9/6 has {len(n296)} files; expected {UNWRITTEN_BW1_HABITAT_TABLE_FILE} before Act I habitats")
    places: dict[int, list[tuple[int, int]]] = {}
    for i in range(len(zd_b1) // ZONE_STRUCT.size):
        vals = ZONE_STRUCT.unpack_from(zd_b1, i * ZONE_STRUCT.size)
        enc = vals[11] & 0x1FFF
        if enc != 0x1FFF:
            places.setdefault(vals[14] & 0x3FF, []).append((UNWRITTEN_BW1_ZONE_BASE + i, UNWRITTEN_BW1_ENCOUNTER_BASE + enc))
    bw2_by_place = {pid: hidx for hidx, (pid, _name, _eids) in HABITAT_ENC_MAP.items()}
    encounters = SimpleNamespace(files=enc_out)

    def habitat(zone_encs: list[tuple[int, int]], icon: int) -> tuple[bytes, int]:
        blob = build_habitat_file(sorted({e for _z, e in zone_encs}), encounters, icon)
        return blob, struct.unpack_from("<H", blob, 8)[0]

    entries = bytearray()
    zones = bytearray()
    files = list(n296) + [b""] * 7
    pages = []
    overflow = []
    for pid, zone_encs in sorted(places.items()):
        bw2_file = bw2_by_place.get(pid)
        if bw2_file is not None:
            icon = struct.unpack_from("<H", n296[bw2_file], 6)[0]
        elif pid in BW1_ONLY_HABITAT_ICONS:
            icon = BW1_ONLY_HABITAT_ICONS[pid]
        else:
            raise ValueError(f"BW1 place {pid} has encounters but no habitat icon")
        # Preserve visit and Nuzlocke flag indices on existing saves, even when
        # a rebalanced dungeon would now fit on fewer pages.
        areas = [[]]
        for zone_enc in zone_encs:
            if areas[-1] and zone_enc[0] - UNWRITTEN_BW1_ZONE_BASE in (155, 226, 232, 354):
                areas.append([])
            areas[-1].append(zone_enc)
        for area in areas:
            owner = len(pages)
            for group in EXTRA_PAGES.values():
                extra = [pair for pair in area if pair[0] - UNWRITTEN_BW1_ZONE_BASE in group]
                if extra:
                    overflow.append((extra, icon, owner))
                    area = [pair for pair in area if pair not in extra]
            pages.append((area, icon, owner))
    for (area, icon, owner), slot in zip(pages + overflow, PAST_STAMPS, strict=True):
        blob, count = habitat(area, icon)
        if count > BW1_HABITAT_MAX_SPECIES:
            raise ValueError(f"BW1 area {area[0][0]} has {count} habitat species (max {BW1_HABITAT_MAX_SPECIES})")
        file_id = len(files)
        files.append(blob)
        rep_zone = area[0][0]
        entries.extend(BW1_HABITAT_ENTRY.pack(rep_zone, file_id, owner, slot))
        for zone, _enc in area:
            zones.extend(struct.pack("<HH", zone, rep_zone))
    n_areas = len(entries) // BW1_HABITAT_ENTRY.size
    files[UNWRITTEN_BW1_HABITAT_TABLE_FILE] = (
        b"UWHB" + struct.pack("<HH", n_areas, len(zones) // 4) + bytes(entries) + bytes(zones)
    )
    return {"files": files, "areas": n_areas, "zones": len(zones) // 4, "table_file": UNWRITTEN_BW1_HABITAT_TABLE_FILE}


# Exact BW1 -> BW2 FIELD_BILLBOARD_ANIM_SETS index permutation (derived from matching
# FieldActorConfig records between Pokemon Black a/0/4/8 and Black 2 a/0/4/7).
BW1_TO_BW2_SPRITE_CONTROLLER: dict[int, int] = {
    1: 1,
    4: 5,
    5: 2,
    6: 3,
    7: 6,
    8: 4,
    9: 7,
    10: 8,
    11: 9,
    12: 15,
    13: 13,
    14: 14,
    15: 10,
    16: 11,
    17: 12,
    18: 24,
    19: 22,
    21: 23,
    22: 25,
    23: 16,  # Cheren
    24: 17,  # Bianca
    25: 18,  # N
    26: 19,
    27: 20,
    28: 21,
    29: 26,
}


def _nsbmd_textures(model: bytes) -> tuple[int, int, int, dict[str, int], dict[str, int]]:
    """TEX0 offset, texture/palette data offsets and the texture/palette dictionaries of an NSBMD."""
    if model[:4] != b"BMD0":
        raise ValueError("not an NSBMD")
    sections = struct.unpack_from(f"<{struct.unpack_from('<H', model, 0xE)[0]}I", model, 0x10)
    tex0 = next(o for o in sections if model[o : o + 4] == b"TEX0")

    def entries(d: int) -> dict[str, int]:
        count = model[d + 1]
        entry = d + struct.unpack_from("<H", model, d + 6)[0]
        unit, names = struct.unpack_from("<HH", model, entry)
        return {
            model[entry + names + 16 * i : entry + names + 16 * i + 16].rstrip(b"\0").decode("ascii"): entry + 4 + i * unit
            for i in range(count)
        }

    textures = {k: (struct.unpack_from("<I", model, v)[0] & 0xFFFF) << 3 for k, v in entries(tex0 + struct.unpack_from("<H", model, tex0 + 0xE)[0]).items()}
    palettes = {k: struct.unpack_from("<H", model, v)[0] << 3 for k, v in entries(tex0 + struct.unpack_from("<H", model, tex0 + 0x34)[0]).items()}
    return tex0, struct.unpack_from("<I", model, tex0 + 0x14)[0], struct.unpack_from("<I", model, tex0 + 0x38)[0], textures, palettes


def swap_intro_panels(model: bytes, style_model: bytes) -> bytes:
    """Puts the style model's right-hand panel (Hilbert) in the gender model's boy panel (Nate).

    Both are the intro's 128x256 8bpp character panels, two animation frames each.
    """
    out = bytearray(model)
    tex0, tex_data, pal_data, textures, palettes = _nsbmd_textures(model)
    s_tex0, s_tex_data, s_pal_data, s_textures, s_palettes = _nsbmd_textures(style_model)
    for frame in ("1", "2"):
        dst, src = f"int_swan_m.{frame}", f"int_swan_f.{frame}"
        d, s = tex0 + tex_data + textures[dst], s_tex0 + s_tex_data + s_textures[src]
        out[d : d + 128 * 256] = style_model[s : s + 128 * 256]
        d, s = tex0 + pal_data + palettes[dst + "_pl"], s_tex0 + s_pal_data + s_palettes[src + "_pl"]
        out[d : d + 512] = style_model[s : s + 512]
    return bytes(out)


def merge_actor_tables(bb2_tbl_bytes: bytes, bw1_tbl_bytes: bytes) -> tuple[bytes, dict[int, int]]:
    """Preserve BB2's GetIndexOfObjID indices, pad to UNWRITTEN_BW1_ACTOR_TABLE_BASE,
    and append BW1's FieldActorConfig records densely at `UNWRITTEN_BW1_OBJ_CODE_BASE + idx`."""
    bb2_cnt = struct.unpack_from("<I", bb2_tbl_bytes, 0)[0]
    bw1_cnt = struct.unpack_from("<I", bw1_tbl_bytes, 0)[0]
    if bb2_cnt > UNWRITTEN_BW1_ACTOR_TABLE_BASE:
        raise ValueError(f"BB2 actor table ({bb2_cnt}) exceeds UNWRITTEN_BW1_ACTOR_TABLE_BASE ({UNWRITTEN_BW1_ACTOR_TABLE_BASE})")
    if bw1_cnt > UNWRITTEN_BW1_ACTOR_COUNT_MAX:
        raise ValueError(f"BW1 actor table ({bw1_cnt}) exceeds UNWRITTEN_BW1_ACTOR_COUNT_MAX ({UNWRITTEN_BW1_ACTOR_COUNT_MAX})")

    bb2_recs = [
        ACTOR_STRUCT.unpack_from(bb2_tbl_bytes, 4 + i * ACTOR_STRUCT.size)
        for i in range(bb2_cnt)
    ]
    bb2_by_uid = {r[0]: r for r in bb2_recs}
    dummy_rec = (0,) * 21
    while len(bb2_recs) < UNWRITTEN_BW1_ACTOR_TABLE_BASE:
        bb2_recs.append(dummy_rec)

    bw1_recs = []
    bw1_code_to_new: dict[int, int] = {}
    for i in range(bw1_cnt):
        vals = list(ACTOR_STRUCT.unpack_from(bw1_tbl_bytes, 4 + i * ACTOR_STRUCT.size))
        orig_code = vals[0]
        new_code = UNWRITTEN_BW1_OBJ_CODE_BASE + i
        if orig_code != 0xFFFF and orig_code not in BW1_ENGINE_OBJ_CODES:
            bw1_code_to_new[orig_code] = new_code
        vals[0] = new_code
        # Remap BW1 billboard animation controller index to BW2's FIELD_BILLBOARD_ANIM_SETS.
        # Keep BW1's original spriteAtlasSize (vals[7]) because the texture comes from BW1 a/0/4/9.
        if vals[1] == 1:
            ref = bb2_by_uid.get(orig_code)
            if ref is not None and ref[1] == 1 and ref[2] == vals[2]:
                vals[8] = ref[8]
            elif vals[8] in BW1_TO_BW2_SPRITE_CONTROLLER:
                vals[8] = BW1_TO_BW2_SPRITE_CONTROLLER[vals[8]]
        # Relocate rscIndices (resource1=vals[15], resource2=vals[16], animations=vals[17..19])
        if vals[1] != 0 and vals[15] != 0xFFFF:
            vals[15] += UNWRITTEN_BW1_OW_GFX_BASE
        for slot in range(16, 20):
            if vals[slot] != 0xFFFF and vals[slot] != 0:
                vals[slot] += UNWRITTEN_BW1_OW_GFX_BASE
        bw1_recs.append(tuple(vals))

    # Reserve the final 4 slots (`10892..10895`) for custom Unwritten overworld actors:
    # Sneasel (10892), Weavile (10893), Celebi (10894), and unremapped Rosa companion (10895).
    if 240 in bb2_by_uid and len(bw1_recs) <= UNWRITTEN_BW1_ACTOR_COUNT_MAX - 4:
        while len(bw1_recs) < UNWRITTEN_BW1_ACTOR_COUNT_MAX - 4:
            bw1_recs.append(dummy_rec)
        mon_base = bb2_by_uid.get(0x200B, bb2_by_uid[240])
        for obj_code, tex_id in (
            (UNWRITTEN_SNEASEL_OBJ_CODE, SNEASEL_OW_TEX_ID),
            (UNWRITTEN_WEAVILE_OBJ_CODE, WEAVILE_OW_TEX_ID),
            (UNWRITTEN_CELEBI_OBJ_CODE, CELEBI_OW_TEX_ID),
        ):
            rec = list(mon_base)
            rec[0] = obj_code
            rec[15] = tex_id
            bw1_recs.append(tuple(rec))
        rosa_vals = list(bb2_by_uid[240])
        rosa_vals[0] = UNWRITTEN_ROSA_COMPANION_OBJ_CODE
        rosa_vals[15] = ROSA_COMPANION_OW_TEX_ID
        bw1_recs.append(tuple(rosa_vals))

    all_recs = bb2_recs + bw1_recs
    out = bytearray(struct.pack("<I", len(all_recs)))
    for r in all_recs:
        out.extend(ACTOR_STRUCT.pack(*r))
    return bytes(out), bw1_code_to_new


def extract_bw1_height_tables(bw1_rom: ndspy.rom.NintendoDSRom) -> bytes:
    """Extract BW1 ov021 MAP_HEIGHT_SLOPE_TABLE (328x3 s16) and MAP_HEIGHT_OFFSET_TABLE (1314 s32)."""
    ov21 = bw1_rom.loadArm9Overlays([21])[21]
    slope_off = BW1_OV021_SLOPE_TABLE_ADDR - ov21.ramAddress
    offset_off = BW1_OV021_OFFSET_TABLE_ADDR - ov21.ramAddress
    slope_bytes = bytes(ov21.data[slope_off : slope_off + UNWRITTEN_BW1_SLOPE_TABLE_COUNT * 6])
    offset_bytes = bytes(ov21.data[offset_off : offset_off + UNWRITTEN_BW1_OFFSET_TABLE_COUNT * 4])
    s0 = struct.unpack_from("<hhh", slope_bytes, 0)
    o0 = struct.unpack_from("<i", offset_bytes, 0)[0]
    if s0 != (0, 0x0FFE, 0) or o0 != 0:
        raise ValueError(f"Unexpected BW1 ov021 height tables: slope[0]={s0}, offset[0]={o0}")
    return (
        b"UWHT"
        + struct.pack("<II", UNWRITTEN_BW1_SLOPE_TABLE_COUNT, UNWRITTEN_BW1_OFFSET_TABLE_COUNT)
        + slope_bytes
        + offset_bytes
    )


HIDDEN_ITEM_STRUCT = struct.Struct("<HBBHHH")  # HiddenItem in event_hidden_item.h
BW2_HIDDEN_ITEM_FLAG_START = 0x0B04  # HIDDEN_ITEM_FLAG_START: the engine reads an item's flag as index + this
BW1_HIDDEN_ITEM_SCRIPT_FILE = 865  # BW1 a/0/5/7: scripts 8000+k


def extract_bw1_hidden_items(bw1_rom: ndspy.rom.NintendoDSRom, bw1_scripts: list[bytes]) -> bytes:
    """BW1's hidden item table, relocated so Black 2's dowsing and pickup code read Act I's items.

    Each record keeps BW1's position and outdoors/respawn bits, moves to its Unwritten zone, and turns
    its index into the saved BW1 flag the item's own script sets (BW1 flag 0x384+k)."""
    ov10 = bw1_rom.loadArm9Overlays([10])[10]
    table = BW1_OV010_HIDDEN_ITEM_TABLE_ADDR - ov10.ramAddress
    scripts = bw1_scripts[BW1_HIDDEN_ITEM_SCRIPT_FILE]
    out = bytearray(b"V3HI" + struct.pack("<I", UNWRITTEN_BW1_HIDDEN_ITEM_COUNT))
    for k in range(UNWRITTEN_BW1_HIDDEN_ITEM_COUNT):
        index, outdoors, respawn, zone, x, z = HIDDEN_ITEM_STRUCT.unpack_from(ov10.data, table + k * HIDDEN_ITEM_STRUCT.size)
        start = 4 + 4 * k + struct.unpack_from("<I", scripts, 4 * k)[0]
        # ActorsPauseAll; WorkSet 0x8000 item; WorkSet 0x8001 count; WorkSet 0x8002 flag
        sets_flag = scripts[start : start + 2] == b"\x2e\x00" and scripts[start + 14 : start + 18] == b"\x2a\x00\x02\x80"
        flag = struct.unpack_from("<H", scripts, start + 18)[0] if sets_flag else None
        if index != k or zone >= UNWRITTEN_BW1_ZONE_COUNT or flag != BW1_HIDDEN_ITEM_FLAG_START + k:
            raise ValueError(f"Unexpected BW1 hidden item {k}: index={index} zone={zone} script {UNWRITTEN_BW1_HIDDEN_ITEM_SCRIPT_START + k} flag={flag}")
        bw1_flag = UNWRITTEN_BW1_FLAG_BASE + BW1_HIDDEN_ITEM_FLAG_START + k
        out += HIDDEN_ITEM_STRUCT.pack(bw1_flag - BW2_HIDDEN_ITEM_FLAG_START, outdoors, respawn, UNWRITTEN_BW1_ZONE_BASE + zone, x, z)
    return bytes(out)


def extract_bw1_global_script_table(bw1_rom: ndspy.rom.NintendoDSRom) -> list[dict]:
    ov10 = bw1_rom.loadArm9Overlays([10])[10]
    off = 0x021701A8 - ov10.ramAddress
    rows = []
    for i in range(128):
        start, end, fid, arc, msg = struct.unpack_from("<5H", ov10.data, off + i * 10)
        if start == 0 and end == 0:
            break
        if start < 1000 or end < start or fid >= 900:
            break
        rows.append(
            {
                "start": start,
                "end": end,
                "file_id": fid + UNWRITTEN_BW1_SCRIPT_FILE_BASE,
                "message_arc_id": arc,
                "message_file_number": (msg + UNWRITTEN_BW1_TEXT_BANK_BASE) if arc == 3 else msg,
                "raw_file_id": fid,
                "raw_message_file": msg,
            }
        )
    return rows



def check_milestone_sources(rom, base, final):
    lookup = BB2Lookup(rom)
    # The later campaigns inherit named sources, including unevolved recruits.
    # Follow evolution edges backwards so a replacement on another route cannot mask a loss.
    parents = {}
    for rom_species, raw in enumerate(ndspy.narc.NARC(rom.getFileByName("a/0/1/9")).files):
        for method, _, target in struct.iter_unpack("<HHH", raw):
            if method:
                parents.setdefault(target & 2047, set()).add(rom_species)
    later = json.loads((ROOT / "data/unwritten/base/curriculum.json").read_text())["milestones"]
    for milestone in later:
        # Act III Johto is fresh-start Olivine-first and bans wild starters from main-story routes.
        if milestone.get("region") == "Johto":
            continue
        for answer in milestone["intended_solutions"]:
            eid = answer["source_enc_id"]
            if eid is None or base[eid] == final[eid]:
                continue
            target = lookup.rom_species(answer["species"].split(":")[0])
            family = {target}
            pending = [target]
            while pending:
                for parent in parents.get(pending.pop(), set()) - family:
                    family.add(parent)
                    pending.append(parent)
            for offset in range(0, len(base[eid]), 232):
                old, new = ({sp & 2047 for method in range(3) if bank[eid][offset + method]
                             for sp, _, _ in struct.iter_unpack("<HBB", bank[eid][offset+8+48*method:offset+56+48*method])}
                            for bank in (base, final))
                if (old & family) and not (new & family):
                    raise ValueError(f"{milestone['name']}: lost {answer['species']} source {old & family} at {eid}")
    learnsets = ndspy.narc.NARC(rom.getFileByName("a/0/1/8")).files
    data = ROOT / "data/unwritten"
    routes = {r["bw1_encounter_id"]: r for r in json.loads((data / "bw1_encounters.json").read_text())["routes"]}
    for m in json.loads((data / "curriculum.json").read_text())["milestones"]:
        for answer in m["intended_solutions"]:
            name = answer["species"]
            slots = routes[answer["enc_id"]]["grass_slots"]
            level = min(s["min_lv"] for s in slots if s["name"] == name)
            rom_species = lookup.rom_species(name)
            learned = [(move, lv) for move, lv in struct.iter_unpack("<HH", learnsets[rom_species]) if lv <= m["cap"]]
            known = [move for move, lv in learned if lv <= level][-4:]
            known.extend(move for move, lv in learned if lv > level)
            for move in answer["moves"]:
                if lookup.move_id(move) not in known:
                    raise ValueError(f"{m['id']}: {name} cannot retain or learn {move} by Lv {m['cap']}")
    for boss in json.loads((data / "bw1_trainers.json").read_text())["boss_overrides"]:
        for mon in boss["roster"] + ([boss["challenge_addition"]] if "challenge_addition" in boss else []):
            if [lookup.move_id(move) for move in mon["move_names"]] != mon["moves"]:
                raise ValueError(f"Trainer {boss['bw1_trainer_id']} move IDs disagree with the guide")


def normalize_bw1_trainer_nmar(blob: bytes) -> bytes:
    """Reorder a BW1 trainer front-sprite NMAR (a/0/7/2 part 5) to BW2's convention.

    BW1 puts the static pre-intro pose at seq 0, the battle-start animation at
    seq 1, and an optional post-battle static pose at seq 2 (Bianca). BW2 plays
    seq 0 on battle start (`trainer_appear`) and forces seq 1 on slide-in after
    defeat (`client.c` + `TrainerMove`).
    """
    if len(blob) < 0x28 or blob[:4] != b"RAMN" or blob[16:20] != b"KNBA":
        raise ValueError("Expected RAMN/KNBA NMAR blob for BW1 trainer front sprite")
    num_seq = struct.unpack_from("<H", blob, 24)[0]
    if num_seq < 2:
        return blob
    seq_off = struct.unpack_from("<I", blob, 28)[0]
    seq_base = 24 + seq_off
    end = seq_base + num_seq * 16
    if end > len(blob):
        raise ValueError(f"Truncated NMAR sequence table ({end} > {len(blob)})")
    seqs = [blob[seq_base + i * 16 : seq_base + (i + 1) * 16] for i in range(num_seq)]
    out = bytearray(blob)
    intro = seqs[1]
    post_battle = seqs[2] if num_seq >= 3 else seqs[0]
    out[seq_base : seq_base + 16] = intro
    out[seq_base + 16 : seq_base + 32] = post_battle
    if num_seq >= 3:
        # The SDK relocates frame pointers in place once per sequence. Give
        # TrainerMove its own copy of the slide-in pose in the unused first slot.
        frame_base = 24 + struct.unpack_from("<I", blob, 32)[0]
        first, post = (struct.unpack_from("<I", seq, 12)[0] for seq in (seqs[0], post_battle))
        if (struct.unpack_from("<H", seqs[0])[0] != 1 or struct.unpack_from("<H", post_battle)[0] != 1
                or first == post or frame_base + max(first, post) + 8 > len(blob)):
            raise ValueError("Expected separate static BW1 trainer poses")
        out[frame_base + first : frame_base + first + 8] = blob[frame_base + post : frame_base + post + 8]
        struct.pack_into("<I", out, seq_base + 16 + 12, first)
    return bytes(out)


# Every (zone, x, z) that native code puts the player at
CODE_LANDINGS = (
    (604, 15, 16),    # unwritten_fracture.h UNWRITTEN_RETURN1_X/Z
    (1120, 48, 88),   # unwritten_fracture_check_return1_warp
    (1677, 786, 658),  # UNWRITTEN_STORY_ACT_RETURN2_ACCUMULA
    (1671, 5, 6),     # Act I opening
    (1670, 5, 8),     # Continue in Nuvema
    (428, 4, 6),      # Continue in Aspertia
    (1299, 5, 17),    # unwritten_bw1_gyms.c, Nacrene Gym's stairs
    (428, 13, 5),     # UNWRITTEN_ASPERTIA_HOUSE_ZONE_ID's own arrival position
    (1269, 3, 5),     # UNWRITTEN_ESCAPE_START_X/Z
    (1270, 12, 18),   # UNWRITTEN_JOIN_X/Z
)
# Their way out is a script, not a door: tools/unwritten/kanto.py
SCRIPTED_EXIT_ZONES = set(NEW_ZONES) | set(kanto_region.ZONE.values())
# Where the town map flies instead of the place's own zone (TownMap_SequenceMain)
FLY_REDIRECTS = {490: 157, 1219: 1179}
# No floor tiles to check: Castelia and Black's Victory Road arrive on a rail, and the League is one 64x64 map
UNTILED_ARRIVAL_ZONES = {28, 136, 214}
WATER_TILES = {0x10, 0x11, 0x12, 0x15, 0x16, 0x17, 0x3D, 0x3E, 0x3F, 0x42, 0x43}


def fly_landings(zone_data: bytes, places: list[bytes]) -> list[tuple[int, int, int]]:
    """Where Fly and Celebi's map put the player: each flyable place's position in its zone header."""
    out = []
    tables = [(places[1], 0), (places[UNWRITTEN_BW1_TOWNMAP_DATA_FILE], UNWRITTEN_BW1_ZONE_BASE)]
    if len(places) > 4:
        tables.append((places[4], 0))
    for table, base in tables:
        for row in range(0, len(table), 54):
            place = struct.unpack_from("<27H", table, row)
            if place[12] and (zone := FLY_REDIRECTS.get(place[0], place[0]) if not base else place[0]) not in UNTILED_ARRIVAL_ZONES:
                x, _, z = struct.unpack_from("<3i", zone_data, (zone + base) * ZONE_STRUCT.size + 36)
                out.append((zone + base, x, z))
    return out


def check_actor_floors(original: list[bytes], entities: list[bytes], zone_data: bytes,
                       matrices: list[bytes], maps: list[bytes], places: list[bytes]) -> int:
    """Every character this build adds or moves must be on open floor, and every arrival must also have a way out."""
    grids: dict[int, bytes | None] = {}
    checked, buried = 0, []

    def tile_at(matrix: int, x: int, z: int):
        width, height, chunks, _ = parse_matrix_blob(matrices[matrix])
        col, row = x // CHUNK_TILES, z // CHUNK_TILES
        if not (0 <= col < width and 0 <= row < height):
            return None
        chunk = chunks[row * width + col]
        if chunk not in grids:
            grids[chunk] = extract_sec1_from_chunk(maps[chunk]) if chunk < len(maps) else None
        grid = grids[chunk]
        return None if grid is None else decode_sec1_tile(grid, x % CHUNK_TILES, z % CHUNK_TILES, x, z)

    def check(matrix: int, x: int, z: int, what: str) -> None:
        nonlocal checked
        if (tile := tile_at(matrix, x, z)) is None:
            return
        checked += 1
        if tile.blocked:
            buried.append(f"{what} at ({x}, {z})")

    def check_arrival(zone_id: int, x: int, z: int) -> None:
        nonlocal checked
        header = struct.unpack_from("<24H", zone_data, zone_id * ZONE_STRUCT.size)
        checked += 1
        where = f"arrival in zone {zone_id} at ({x}, {z})"
        tile = tile_at(header[2], x, z)
        if tile is None or tile.blocked or tile.terrain in WATER_TILES:
            buried.append(where)
            return
        if zone_id in SCRIPTED_EXIT_ZONES:
            return
        exits = {(warp.x + dx, warp.z + dz) for warp in parse_zone_entities(entities[header[11]])["warps"]
                 for dx in range(warp.width) for dz in range(warp.height)}
        seen, stack = {(x, z)}, [(x, z)]
        while stack:
            px, pz = stack.pop()
            for spot in ((px + 1, pz), (px - 1, pz), (px, pz + 1), (px, pz - 1)):
                if spot in exits:
                    return
                if spot in seen or (tile := tile_at(header[2], *spot)) is None:
                    continue
                if not tile.blocked and tile.terrain not in WATER_TILES:
                    seen.add(spot)
                    stack.append(spot)
        buried.append(f"{where} has no way out of its {len(seen)} tiles")

    for zone_id in range(len(zone_data) // ZONE_STRUCT.size):
        header = struct.unpack_from("<24H", zone_data, zone_id * ZONE_STRUCT.size)
        matrix, entity = header[2], header[11]
        if entity >= len(entities) or matrix >= len(matrices) or entities[entity] == original[entity]:
            continue
        ours = parse_zone_entities(entities[entity])["npcs"]
        before = parse_zone_entities(original[entity])["npcs"] if len(original[entity]) >= 8 else []  # new zone
        theirs = {(npc.x, npc.z) for npc in before}
        for npc in ours:
            if not npc.is_rail and (npc.x, npc.z) not in theirs:
                check(matrix, npc.x, npc.z, f"zone {zone_id} uid {npc.uid}")
    for arrival in sorted({*SCRIPT_LANDINGS, *CODE_LANDINGS, *fly_landings(zone_data, places)}):
        check_arrival(*arrival)
    if buried:
        raise ValueError(f"Placed inside a wall or shut in: {'; '.join(buried)}")
    return checked


def build_unwritten_pak(
    unwritten_base_rom_path: Path,
    bw1_rom_path: Path,
    out_dir: Path,
    *,
    sinnoh_rom: Path | None = None,
) -> dict:
    from tools.unwritten.validate_unwritten_trilogy import validate_all
    from tools.unwritten.teams import trainer_source_digest
    trainer_sources = trainer_source_digest()
    if os.environ.get("PUBLIC_RELEASE") == "1":
        if sinnoh_rom:
            raise ValueError("Public packages cannot include local assets")
    elif sinnoh_rom is None:
        raise ValueError(REFORGED_REQUIRED)
    if errors := validate_all():
        raise ValueError("Trilogy validation failed: " + "; ".join(errors))
    if sinnoh_rom is not None:
        from tools.unwritten.import_sinnoh_maps import import_maps

        import_maps(sinnoh_rom, out_dir / "maps.zip")
    t0 = time.monotonic()
    out_dir.mkdir(parents=True, exist_ok=True)

    bw1_sha1 = sha1_file(bw1_rom_path)
    if bw1_sha1 != BW1_BLACK_US_SHA1:
        raise ValueError(
            f"BW1 ROM SHA-1 mismatch: got {bw1_sha1}, expected {BW1_BLACK_US_SHA1} (Pokemon Black US/EU IRBO)"
        )
    base_sha1 = sha1_file(unwritten_base_rom_path)

    print(f"[unwritten-pak] Loading Vol. 2 ROM: {unwritten_base_rom_path.name} ({base_sha1[:12]}...)")
    vol2 = ndspy.rom.NintendoDSRom.fromFile(str(unwritten_base_rom_path))
    verify_base_parties(load_narc(vol2, "a/0/9/2"))
    bg_mode = battle_bg_mode(bytes(vol2.getFileByName("a/1/5/1")))
    if bg_mode != "native":
        raise ValueError("Rebuild the standard Unwritten base ROM with make unwritten-base")

    bw1 = ndspy.rom.NintendoDSRom.fromFile(str(bw1_rom_path))
    # Build SDAT BGM remap table & append all 27 authentic BW1-only BGM tracks into swan_sound_data.sdat
    bw1_sdat = bw1.files[bw1.filenames.idOf("wb_sound_data.sdat")]
    sdat_fid = vol2.filenames.idOf("swan_sound_data.sdat")
    bw2_sdat = vol2.files[sdat_fid]
    merged_sdat, bgm_map, imported_bgms = merge_bgm_into_sdat(bw1_sdat, bw2_sdat)
    print(
        f"[unwritten-pak] SDAT BGM merged: {len(bgm_map)} sequences mapped, "
        f"{len(imported_bgms)} authentic BW1-only BGM tracks appended (IDs {imported_bgms[0][1]}..{imported_bgms[-1][1]}, "
        f"+{(len(merged_sdat) - len(bw2_sdat)) / (1024 * 1024):.2f} MiB)"
    )
    path = kanto_region.sources()
    if sinnoh_rom is not None and path is None:
        raise FileNotFoundError("Unwritten requires Heartfelt Gold v1.0.15 for connected Kanto")
    region_source = kanto_region.Reference(path) if path else None
    regional_tracks = []
    if region_source:
        sound = region_source.rom.getFileByName("data/sound/gs_sound_data.sdat")
        merged_sdat, regional_bgm, regional_tracks = merge_bgm_into_sdat(sound, merged_sdat, heartfelt=True)
        print(f"[unwritten-pak] Heartfelt Gold: {len(regional_tracks)} regional music tracks")
    vol2.files[sdat_fid] = merged_sdat


    stats: dict[str, dict] = {}

    # 1. Map Chunks (a/0/0/8)
    m_v2 = load_narc(vol2, "a/0/0/8")
    m_b1 = load_narc(bw1, "a/0/0/8")
    m_out = pad_and_extend_narc(m_v2, UNWRITTEN_BW1_MAP_BASE, m_b1)
    stats["a/0/0/8"] = {"base": UNWRITTEN_BW1_MAP_BASE, "added": len(m_b1), "total": len(m_out), "bytes": save_narc(vol2, "a/0/0/8", m_out)}

    # 2. Map Matrices (a/0/0/9)
    mat_v2 = load_narc(vol2, "a/0/0/9")
    mat_b1 = [relocate_matrix(x) for x in load_narc(bw1, "a/0/0/9")]
    mat_out = pad_and_extend_narc(mat_v2, UNWRITTEN_BW1_MATRIX_BASE, mat_b1)
    stats["a/0/0/9"] = {"base": UNWRITTEN_BW1_MATRIX_BASE, "added": len(mat_b1), "total": len(mat_out), "bytes": save_narc(vol2, "a/0/0/9", mat_out)}

    # 2b. Dynamic Map Replacements (a/0/1/0: messy bedroom, N's Castle, seasonal snow, bridges)
    mr_v2 = load_narc(vol2, "a/0/1/0")[0]
    mr_b1 = load_narc(bw1, "a/0/1/0")[0]
    mr_out = bytearray(mr_v2)
    mr_added = 0
    for off in range(0, len(mr_b1), 16):
        entry_id, kind, cond, v0, v1, v2, v3, v4, pad = struct.unpack_from("<HBBHHHHHH", mr_b1, off)
        vals = [v0, v1, v2, v3, v4]
        active_n = 4 if cond == 0 else (5 if cond == 2 else 2)
        val_base = UNWRITTEN_BW1_MAP_BASE if kind == 0 else UNWRITTEN_BW1_MATRIX_BASE
        for k in range(active_n):
            vals[k] = (vals[k] + val_base) & 0xFFFF
        mr_out.extend(struct.pack("<HBBHHHHHH", (entry_id + UNWRITTEN_BW1_MATRIX_BASE) & 0xFFFF, kind, cond, *vals, pad))
        mr_added += 1
    stats["a/0/1/0"] = {"added": mr_added, "total": len(mr_out) // 16, "bytes": save_narc(vol2, "a/0/1/0", [bytes(mr_out)])}

    # 3. Map Textures (a/0/1/4)
    tex_v2 = load_narc(vol2, "a/0/1/4")
    tex_b1 = load_narc(bw1, "a/0/1/4")
    tex_out = pad_and_extend_narc(tex_v2, UNWRITTEN_BW1_TEX_BASE, tex_b1)
    stats["a/0/1/4"] = {"base": UNWRITTEN_BW1_TEX_BASE, "added": len(tex_b1), "total": len(tex_out), "bytes": save_narc(vol2, "a/0/1/4", tex_out)}

    # 4. Exterior & Interior Props + Prop Textures
    for label, v2_p, b1_p, base in [
        ("ext_prop_models", "a/2/2/5", "a/2/2/9", UNWRITTEN_BW1_EXT_PROP_BASE),
        ("int_prop_models", "a/2/2/6", "a/2/3/0", UNWRITTEN_BW1_INT_PROP_BASE),
        ("ext_prop_tex", "a/1/7/4", "a/1/7/6", UNWRITTEN_BW1_EXT_PROP_BASE),
        ("int_prop_tex", "a/1/7/5", "a/1/7/7", UNWRITTEN_BW1_INT_PROP_BASE),
    ]:
        f_v2 = load_narc(vol2, v2_p)
        f_b1 = load_narc(bw1, b1_p)
        f_out = pad_and_extend_narc(f_v2, base, f_b1)
        stats[v2_p] = {"label": label, "base": base, "added": len(f_b1), "total": len(f_out), "bytes": save_narc(vol2, v2_p, f_out)}

    # 5. AreaData (a/0/1/3 raw 10-byte array)
    ad_v2 = vol2.files[vol2.filenames.idOf("a/0/1/3")]
    ad_b1 = bw1.files[bw1.filenames.idOf("a/0/1/3")]
    v2_area_cnt = len(ad_v2) // AREA_STRUCT.size
    b1_area_cnt = len(ad_b1) // AREA_STRUCT.size
    if v2_area_cnt > UNWRITTEN_BW1_AREA_BASE:
        raise ValueError(f"Vol. 2 areas ({v2_area_cnt}) > UNWRITTEN_BW1_AREA_BASE ({UNWRITTEN_BW1_AREA_BASE})")
    ad_out = bytearray(ad_v2)
    ad_out.extend(b"\0" * ((UNWRITTEN_BW1_AREA_BASE - v2_area_cnt) * AREA_STRUCT.size))
    for i in range(b1_area_cnt):
        ad_out.extend(relocate_area_record(i, ad_b1[i * AREA_STRUCT.size : (i + 1) * AREA_STRUCT.size]))
    vol2.files[vol2.filenames.idOf("a/0/1/3")] = bytes(ad_out)
    stats["a/0/1/3"] = {"base": UNWRITTEN_BW1_AREA_BASE, "added": b1_area_cnt, "total": len(ad_out) // AREA_STRUCT.size, "bytes": len(ad_out)}

    # 6. OW Graphics (a/0/4/8 <- BW1 a/0/4/9) & Field Actor Table (a/0/4/7 <- BW1 a/0/4/8)
    ow_v2 = load_narc(vol2, "a/0/4/8")
    ow_v2[GIOVANNI_OW_TEX_ID] = patch_giovanni_ow_sprite(ow_v2[GIOVANNI_OW_TEX_ID])
    for sheet in PWT_CAMEO_SHEETS:
        ow_v2[sheet] = patch_pwt_cameo_sheet(ow_v2[sheet])
    ow_b1 = load_narc(bw1, "a/0/4/9")
    ow_out = pad_and_extend_narc(ow_v2, UNWRITTEN_BW1_OW_GFX_BASE, ow_b1)
    if len(ow_v2) > 218 and len(ow_out) > ROSA_COMPANION_OW_TEX_ID:
        ow_out[ROSA_COMPANION_OW_TEX_ID] = ow_v2[218]
    stats["a/0/4/8"] = {"base": UNWRITTEN_BW1_OW_GFX_BASE, "added": len(ow_b1), "total": len(ow_out), "bytes": save_narc(vol2, "a/0/4/8", ow_out)}

    tbl_v2 = load_narc(vol2, "a/0/4/7")[0]
    tbl_b1 = load_narc(bw1, "a/0/4/8")[0]
    merged_tbl, bw1_code_to_new = merge_actor_tables(tbl_v2, tbl_b1)
    stats["a/0/4/7"] = {
        "table_base": UNWRITTEN_BW1_ACTOR_TABLE_BASE,
        "added_codes": len(bw1_code_to_new),
        "bytes": save_narc(vol2, "a/0/4/7", [merged_tbl]),
    }

    # 7-9. Story Text (a/0/0/3), Field Scripts (a/0/5/6 <- BW1 a/0/5/7), and ZoneEntities (a/1/2/6 <- BW1 a/1/2/5)
    txt_v2 = load_narc(vol2, "a/0/0/3")
    txt_v2[169] = lookout_dialogue(txt_v2[169])
    txt_b1 = load_narc(bw1, "a/0/0/3")

    scr_v2 = load_narc(vol2, "a/0/5/6")
    scr_v2[854] = lookout_script(scr_v2[854])
    scr_v2[426] = dragonspiral_script(scr_v2[426])
    scr_b1 = load_narc(bw1, "a/0/5/7")
    scr_b1[780] = looker_visit_script(scr_b1[780])
    scr_b1[854] = patch_blackout_follower_recall(scr_b1[854])
    scr_b1[855] = fast_pokecenter_script(scr_b1[855])
    for heal_idx in BW1_HEAL_FOLLOWER_RECALL_SCRIPT_IDXS:
        scr_b1[heal_idx] = patch_heal_follower_recall(scr_b1[heal_idx])
    # N's Castle and the fallback tower battle must give the same partner
    # regardless of which version the host engine reports to the old scripts.
    for file_id in (426, 556):
        script = scr_b1[file_id]
        for species in (643, 644):
            if script.count(struct.pack("<HHH", 0x178, species, 50)) != 1:
                raise ValueError(f"Unexpected Act I dragon battle in script {file_id}")
        scr_b1[file_id] = script.replace(struct.pack("<HHH", 0x178, 644, 50),
                                         struct.pack("<HHH", 0x178, 643, 50))

    ent_v2 = load_narc(vol2, "a/1/2/6")
    ent_b1 = [relocate_zone_entities(x, bw1_code_to_new) for x in load_narc(bw1, "a/1/2/5")]
    original_entities = pad_and_extend_narc(list(ent_v2), UNWRITTEN_BW1_ENTITY_BASE, list(ent_b1), pad_blob=b"\0\0\0\0")
    stats["story_scripts"] = apply_unwritten_story_scripts(scr_v2, txt_v2, ent_v2, scr_b1, txt_b1, bw1_entities=ent_b1)
    stats["act2_and_gyms"] = apply_act2_and_gym_story_patches(scr_v2, txt_v2, scr_b1, txt_b1)
    stats["johto_siege"] = apply_johto_siege_and_epilogue_patches(scr_v2, txt_v2, ent_v2)
    stats["act3_expansion"] = apply_unwritten_act3_expansion(scr_v2, txt_v2, ent_v2)
    marts_v2 = load_narc(vol2, "a/2/8/2")
    stats["cameo_mart_rewards"] = patch_unwritten_cameo_mart_rewards(marts_v2)
    save_narc(vol2, "a/2/8/2", marts_v2)
    # New place names follow Johto's in the bank: Act I's Cold Storage, then Kanto's.
    cold_storage_place_id = struct.unpack_from("<H", load_narc(vol2, "a/0/0/2")[109], 2)[0]
    new_places = ["Cold Storage", *dict.fromkeys(place for _, _, place in NEW_ZONES.values())]
    if region_source:
        new_places.extend(place for place in kanto_region.PLACES if place not in new_places)
    place_ids = {name: cold_storage_place_id + i for i, name in enumerate(new_places)}
    kanto_zones, stats["kanto"] = apply_kanto(
        scr_v2, txt_v2, ent_v2, load_narc(vol2, "a/0/1/2")[0],
        place_ids, connected=bool(region_source),
    )
    save_narc(vol2, "a/0/1/2", [kanto_zones])
    stats["chargestone_pokedex"] = patch_chargestone_pokedex(scr_b1, txt_b1)
    stats["mistralton_colress"] = patch_mistralton_colress(scr_b1, txt_b1, ent_b1)
    stats["gag_endings"] = apply_gag_endings(scr_v2, txt_v2, scr_b1, txt_b1)
    faults = audit_stage_exits(
        (scr_v2, txt_v2, ent_v2, list(ZONE_STRUCT.iter_unpack(kanto_zones))),
        (scr_b1, txt_b1, ent_b1, list(ZONE_STRUCT.iter_unpack(load_narc(bw1, "a/0/1/2")[0]))),
    )
    if faults:
        raise ValueError("Someone misses their exit:\n  " + "\n  ".join(faults))

    from tools.unwritten import placements
    placements.check_gifts(scr_b1, scr_v2, ent_b1, load_narc(bw1, "a/0/1/2")[0], ZONE_STRUCT)
    stats["postgame_encounters"] = placements.install(
        scr_v2, txt_v2, ent_v2, list(ZONE_STRUCT.iter_unpack(kanto_zones)))

    partners = gym_partners()
    kanto_region.install_johto_challengers(scr_v2, txt_v2, ent_v2, kanto_zones, [t for t in partners if "zone" in t])
    extra_rows = johto_extra_trainers()
    kanto_region.install_johto_challengers(scr_v2, txt_v2, ent_v2, kanto_zones, extra_rows)
    stats["johto_extra_trainers"] = len(extra_rows)

    txt_out = pad_and_extend_narc(txt_v2, UNWRITTEN_BW1_TEXT_BANK_BASE, txt_b1)
    stats["a/0/0/3"] = {"base": UNWRITTEN_BW1_TEXT_BANK_BASE, "added": len(txt_b1), "total": len(txt_out), "bytes": save_narc(vol2, "a/0/0/3", txt_out)}

    scr_out = pad_and_extend_narc(scr_v2, UNWRITTEN_BW1_SCRIPT_FILE_BASE, scr_b1)
    stats["a/0/5/6"] = {"base": UNWRITTEN_BW1_SCRIPT_FILE_BASE, "added": len(scr_b1), "total": len(scr_out), "bytes": save_narc(vol2, "a/0/5/6", scr_out)}

    # Inject Act I (BW1) Spread Static Legendary OW Sprites
    zd_b1_pre = load_narc(bw1, "a/0/1/2")[0]
    statics_spec_path = ROOT / "data" / "unwritten" / "statics.json"
    bw1_statics_injected = 0
    if statics_spec_path.is_file():
        statics_spec = json.loads(statics_spec_path.read_text(encoding="utf-8"))
        all_patches = []
        shrines_by_ent: dict[int, list[dict]] = {}
        for st in statics_spec.get("linked_statics", []):
            if st["stage"] == "suppressed_unwritten":
                continue
            if st["stage"] == "bw2_postgame":
                if not all_patches:
                    all_patches = json.loads((ROOT / "data/unwritten/base/trades_gifts.json").read_text())["static_patches"]
                patch = next(row for row in all_patches if row["species"] == st["species"])
                script = scr_v2[patch["scr_id"]]
                expected_battle = struct.pack("<HHH", 372, st["species_id"], patch["new_level"])
                if expected_battle not in script or struct.pack("<H", int(st["bw2_flag"], 16)) not in script:
                    raise ValueError(f"Missing inherited encounter for {st['species']}")
                continue
            if st.get("native_bw1_event", True):
                continue
            b1_zone = int(st["bw1_zone"]) - UNWRITTEN_BW1_ZONE_BASE
            if 0 <= b1_zone < (len(zd_b1_pre) // ZONE_STRUCT.size):
                ent_id = ZONE_STRUCT.unpack_from(zd_b1_pre, b1_zone * ZONE_STRUCT.size)[12]
                if 0 <= ent_id < len(ent_b1):
                    shrines_by_ent.setdefault(ent_id, []).append(st)
        for ent_id, st_list in shrines_by_ent.items():
            blob = ent_b1[ent_id]
            if len(blob) < 8:
                continue
            body_sz, bg_cnt, ow_cnt, wp_cnt, tr_cnt = struct.unpack_from("<IBBBB", blob, 0)
            npc_start = 8 + bg_cnt * BG_STRUCT.size
            npc_end = npc_start + ow_cnt * NPC_STRUCT.size
            used_uids = {
                struct.unpack_from("<H", blob, npc_start + i * NPC_STRUCT.size)[0]
                for i in range(ow_cnt)
            }
            next_uid = (max(used_uids) + 1) if used_uids else 0
            extra = bytearray()
            for st in st_list:
                while next_uid in used_uids:
                    next_uid += 1
                used_uids.add(next_uid)
                reloc_flag = UNWRITTEN_BW1_FLAG_BASE + int(st["bw1_flag"], 16)
                extra.extend(
                    struct.pack(
                        "<12HIHHi",
                        next_uid,
                        int(st["bw1_model_id"]),
                        0,          # MOVE_CODE_NONE (stationary shrine)
                        0,          # ACTOR_EVENT_TYPE_NORMAL
                        reloc_flag, # Routed through unwritten_static_is_flag_suppressed()
                        0,          # Native interaction via unwritten_bw1_statics.c
                        1,          # DIR_DOWN
                        0, 0, 0,    # userParam0..2
                        0, 0,       # areaW, areaH
                        0,          # isRail = FALSE
                        int(st["bw1_x"]),
                        int(st["bw1_z"]),
                        int(st.get("bw1_y_fx", int(st.get("bw1_y", 0)) << 16)),
                    )
                )
                bw1_statics_injected += 1
            new_hdr = struct.pack("<IBBBB", body_sz + len(extra), bg_cnt, ow_cnt + len(st_list), wp_cnt, tr_cnt)
            ent_b1[ent_id] = new_hdr + blob[8:npc_end] + bytes(extra) + blob[npc_end:]
    place_guests(ent_b1, zd_b1_pre, ZONE_STRUCT)
    ent_out = pad_and_extend_narc(ent_v2, UNWRITTEN_BW1_ENTITY_BASE, ent_b1, pad_blob=b"\0\0\0\0")
    stats["a/1/2/6"] = {
        "base": UNWRITTEN_BW1_ENTITY_BASE,
        "added": len(ent_b1),
        "bw1_statics_injected": bw1_statics_injected,
        "total": len(ent_out),
        "bytes": save_narc(vol2, "a/1/2/6", ent_out),
    }

    # 10. Trainers (a/0/9/1 <- BW1 a/0/9/2, a/0/9/2 <- BW1 a/0/9/3)
    # Keep each eight-file animation together, in GetTrainerSpriteBaseDataID order.
    front_base = UNWRITTEN_BW1_FRONT_SPRITE_BASE * 8
    bw1_fronts = load_narc(bw1, "a/0/7/2")
    # Cheren, Bianca, Elesa, Iris, Plasma grunts (M/F), Ghetsis, Hilbert (slot 0 for Act II Fracture Pokédex UI)
    sprites = (37, 38, 21, 54, 39, 76, 81, 0)
    extra = [
        normalize_bw1_trainer_nmar(bw1_fronts[slot * 8 + part])
        if part == 5
        else bw1_fronts[slot * 8 + part]
        for slot in sprites
        for part in range(8)
    ]
    fronts = pad_and_extend_narc(load_narc(vol2, "a/0/7/1"), front_base, extra)
    stats["a/0/7/1"] = {
        "base": front_base, "added": len(extra), "total": len(fronts),
        "bytes": save_narc(vol2, "a/0/7/1", fronts),
    }

    # Remap BW1 trainer classes whose slots were reassigned in BW2 / Boundless Black 2.
    BW1_TO_BB2_TRAINER_CLASS = {
        20: 113,  # Leader Burgh -> TRAINER_CLASS_LEADER_BURGH
        21: 112,  # Leader Elesa -> TRAINER_CLASS_LEADER_ELESA
        22: 117,  # Leader Clay -> TRAINER_CLASS_LEADER_CLAY
        23: 114,  # Leader Skyla -> TRAINER_CLASS_LEADER_SKYLA
        37: 197,  # PKMN Trainer Cheren -> TRAINER_CLASS_PKMN_TRAINER_CHEREN
        39: 187,  # Team Plasma Grunt M -> TRAINER_CLASS_TEAM_PLASMA_GRUNT_M
        47: 40,   # Team Plasma N -> TRAINER_CLASS_PKMN_TRAINER_N
        55: 116,  # Iris uses Roxie’s vacant Act I Leader class. Class 55 belongs to guest Korrina.
        56: 118,  # Leader Drayden -> TRAINER_CLASS_LEADER_DRAYDEN
        77: 188,  # Team Plasma Grunt F -> TRAINER_CLASS_TEAM_PLASMA_GRUNT_F
        82: 189,  # Team Plasma Ghetsis -> TRAINER_CLASS_TEAM_PLASMA_GHETSIS
        93: 41,   # The Riches Draco -> TRAINER_CLASS_RICH_BOY
        94: 42,   # The Riches Trish -> TRAINER_CLASS_LADY
        95: 75,   # The Riches Clairdonna -> TRAINER_CLASS_SOCIALITE
        96: 76,   # The Riches Zillion -> TRAINER_CLASS_GENTLEMAN
        98: 42,   # The Riches Susan -> TRAINER_CLASS_LADY
        99: 41,   # The Riches Miles -> TRAINER_CLASS_RICH_BOY
        101: 40,  # Team Plasma N (castle) -> TRAINER_CLASS_PKMN_TRAINER_N
        103: 104, # Unused BW1 class -> TRAINER_CLASS_PKMN_TRAINER_M_104
    }

    # Load optional Unwritten Redux BW1 trainer, Johto boss escalation, and personal stat specs
    unwritten_redux_dir = ROOT / "data" / "unwritten"
    bw1_trainer_overrides: dict[int, dict] = {}
    bw1_global_policy: dict = {}
    tr_spec_path = unwritten_redux_dir / "bw1_trainers.json"
    if tr_spec_path.is_file():
        tr_spec = json.loads(tr_spec_path.read_text(encoding="utf-8"))
        bw1_global_policy = tr_spec.get("global_bw1_trainer_policy", {})
        for ov in tr_spec.get("boss_overrides", []):
            bw1_trainer_overrides[int(ov["bw1_trainer_id"])] = ov

    sp_stats = personal_stats(load_narc(vol2, "a/0/1/6"))
    route_sets = RouteSets(vol2)

    # First pass: inspect BW1 route trainer max levels so trdata + trpoke stay 100% format-synced
    trd_b1_raw = load_narc(bw1, "a/0/9/2")
    trp_b1_raw = load_narc(bw1, "a/0/9/3")
    bw1_upgraded_route_count = 0
    route_levels, _, lineups = act_one_teams()
    fair_rivals = {int(t) for t in bw1_global_policy.get("fair_opening_rival_tids", [])}

    def remap_and_upgrade_bw1_trainer(tid: int, trdata_blob: bytes, trpoke_blob: bytes, *, challenge=False) -> tuple[bytes, bytes, list[tuple[int, int]]]:
        nonlocal bw1_upgraded_route_count
        if len(trdata_blob) < 16:
            return trdata_blob, trpoke_blob, []
        out_d = bytearray(trdata_blob)
        old_cls = out_d[1]
        if old_cls in BW1_TO_BB2_TRAINER_CLASS:
            out_d[1] = BW1_TO_BB2_TRAINER_CLASS[old_cls]
        # Upgrade EVERY BW1 trainer to full Gen 5 smart AI (Basic + CheckBadMove + Expert = 0x07)
        cur_ai = struct.unpack_from("<I", out_d, 12)[0]
        struct.pack_into("<I", out_d, 12, cur_ai | int(bw1_global_policy.get("min_ai_flags", 7)))

        ov = bw1_trainer_overrides.get(tid)
        if ov and ov.get("roster"):
            out_d[0] = 0x03  # Gen 5 Format 3: custom moves + held items
            roster = ov["roster"]
            if challenge:
                roster = challenge_roster(ov)
            out_d[3] = len(roster)
            if "ai_flags" in ov:
                struct.pack_into("<I", out_d, 12, cur_ai | int(ov["ai_flags"]))
            out_p = bytearray()
            mons: list[tuple[int, int]] = []
            for m in roster:
                iv = max(0, min(255, int(m.get("iv_byte", 200))))
                ab = int(m.get("ability_slot", 1)) << 4
                lv = max(1, min(100, int(m["level"])))
                sp = int(m["species"])
                fm = int(m.get("form", 0))
                it = int(m.get("item", 0))
                mv = list(m.get("moves", [0, 0, 0, 0]))
                while len(mv) < 4:
                    mv.append(0)
                out_p.extend(struct.pack("<BBHHHHHHHH", iv, ab, lv, sp, fm, it, mv[0], mv[1], mv[2], mv[3]))
                mons.append((sp, lv))
            return bytes(out_d), bytes(out_p), mons

        data, party, slots = upgrade_route_party(
            bytes(out_d), trpoke_blob, sp_stats, bw1_global_policy, ov, tid=tid, lineup=lineups.pop(tid, None),
            ace_level=route_levels.get(tid), fair=tid in fair_rivals, sets=route_sets,
        )
        if slots:
            bw1_upgraded_route_count += 1
        return data, party, slots

    # TRDATA (a/0/9/1 <- BW1 a/0/9/2) + Act III Option A Johto trainer curve
    headers, parties = compile_teams(vol2)
    trd_v2 = list(headers.files)
    trp_v2_all = list(parties.files)
    stats["johto_option_a_trainers"] = apply_johto_option_a_trainers(vol2, trd_v2, trp_v2_all)
    trp_v2_body = trp_v2_all[:-1]
    tr3d_footer = trp_v2_all[-1]

    trd_b1: list[bytes] = []
    trp_b1: list[bytes] = []
    bw1_mons_by_tid: list[list[tuple[int, int]]] = []
    for tid in range(len(trd_b1_raw)):
        d_new, p_new, mons = remap_and_upgrade_bw1_trainer(tid, trd_b1_raw[tid], trp_b1_raw[tid])
        trd_b1.append(d_new)
        trp_b1.append(p_new)
        bw1_mons_by_tid.append(mons)

    if lineups:
        raise ValueError(f"Unused Act I lineups: {sorted(lineups)}")
    trd_out = pad_and_extend_narc(trd_v2, UNWRITTEN_BW1_TRAINER_BASE, trd_b1, pad_blob=trd_v2[0])
    if max(len(trd_v2), len(trp_v2_body)) > min(GUESTS) or max(GUESTS) >= UNWRITTEN_BW1_TRAINER_BASE:
        raise ValueError("Act I guest slots overlap the trainer banks")
    guest_records = encode_guests(vol2, GUESTS, trd_v2)
    for trainer in partners:
        tid = trainer["id"]
        if tid < max(len(trd_v2), len(trp_v2_body)) or tid in guest_records or tid >= UNWRITTEN_BW1_TRAINER_BASE:
            raise ValueError(f"Gym trainer slot {tid} is occupied")
        guest_records[tid] = encode_regional_trainer(trainer, route_sets.lookup, route_sets.personal)
    for tid, (header, _) in guest_records.items():
        trd_out[tid] = header
    # TRPOKE (a/0/9/2 <- BW1 a/0/9/3) + three difficulty profiles per trainer
    trp_out = pad_and_extend_narc(trp_v2_body, UNWRITTEN_BW1_TRAINER_BASE, trp_b1, pad_blob=trp_v2_body[0])
    kanto_rows = kanto_trainers()
    regional_rows = kanto_rows + extra_rows
    for trainer in regional_rows:
        if trainer["id"] != len(trd_out) or len(trp_out) != len(trd_out):
            raise ValueError("Regional trainer bank overlaps an existing party")
        header, party = encode_regional_trainer(trainer, route_sets.lookup, route_sets.personal)
        trd_out.append(header)
        trp_out.append(party)
    tr3d_total_trainers = len(trp_out)
    tr3d_buf = bytearray(struct.pack("<4sHHII", b"TR3D", 1, tr3d_total_trainers, 288, 0))
    tr3d_buf.extend(b"\0" * (tr3d_total_trainers * 288))

    # The rebuilt bank includes all Challenge source IDs and their new slot spreads.
    tr3d_buf[16:len(tr3d_footer)] = tr3d_footer[16:]

    # Native TrainerUtil accepts alternate parties in 871..999. Vol. II uses 871..949.
    source = 950
    # Populate ALL 616 BW1 trainers (1344..1959) in TR3D across Easy/Normal/Challenge
    packed = PackedTeams(BB2Lookup(vol2), *(
        ndspy.narc.NARC(vol2.getFileByName(path)) for path in ("a/0/1/6", "a/0/1/8", "a/0/2/1")))

    def write_profiles(tid: int, tier: str, alternate: int = 0) -> None:
        challenge = packed.party(trd_out[alternate], trp_out[alternate]) if alternate else None
        offset = 16 + tid * 288
        tr3d_buf[offset:offset + 288] = build_tr3d_trainer_block(
            packed.party(trd_out[tid], trp_out[tid]), tier, challenge=challenge, source=alternate)

    for b1_tid in range(len(bw1_mons_by_tid)):
        boss = bw1_trainer_overrides.get(b1_tid, {})
        alternate = 0
        if boss.get("challenge_addition"):
            if source > 999 or any(trd_out[source]) or any(trp_out[source]) or source in guest_records:
                raise ValueError(f"Occupied Challenge party {source}")
            trd_out[source], trp_out[source], _ = remap_and_upgrade_bw1_trainer(
                b1_tid, trd_b1_raw[b1_tid], trp_b1_raw[b1_tid], challenge=True)
            alternate = source
            source += 1
        tier = act_one_tier(b1_tid, handcrafted=bool(boss.get("roster")), opening=b1_tid in fair_rivals)
        write_profiles(UNWRITTEN_BW1_TRAINER_BASE + b1_tid, tier, alternate)

    for tid, (_, party) in guest_records.items():
        trp_out[tid] = party
        write_profiles(tid, "route_tough")
    for trainer in regional_rows:
        write_profiles(trainer["id"], "route_tough")
    trp_out.append(bytes(tr3d_buf))
    stats["a/0/9/1"] = {
        "base": UNWRITTEN_BW1_TRAINER_BASE,
        "added": len(trd_b1) + len(regional_rows),
        "bw1_handcrafted_bosses": len(bw1_trainer_overrides),
        "bw1_upgraded_route_trainers": bw1_upgraded_route_count,
        "johto_escalated_bosses": len(reunion_bosses()),
        "total": len(trd_out),
        "bytes": save_narc(vol2, "a/0/9/1", trd_out),
    }

    stats["a/0/9/2"] = {
        "base": UNWRITTEN_BW1_TRAINER_BASE,
        "added": len(trp_b1) + len(regional_rows),
        "tr3d_trainer_count": tr3d_total_trainers,
        "tr3d_bytes": len(tr3d_buf),
        "total": len(trp_out),
        "bytes": save_narc(vol2, "a/0/9/2", trp_out),
    }

    packed_headers = load_narc(vol2, "a/0/9/1")
    packed_parties = load_narc(vol2, "a/0/9/2")
    for tid, header in enumerate(packed_headers):
        if len(header) < 4 or not header[3]:
            continue
        party = _decode_raw_n092_party(header, packed_parties[tid])
        if len(party) != header[3]:
            raise ValueError(f"Invalid packed party size for trainer {tid}")
        species = [m["rom_species"] & 0x7FF for m in party]
        if repeated := duplicate_species(species, bw1_tid=tid - UNWRITTEN_BW1_TRAINER_BASE):
            raise ValueError(f"Packed trainer {tid} repeats species {sorted(repeated)}")
    for tid, boss in bw1_trainer_overrides.items():
        if not boss.get("challenge_addition"):
            continue
        mapped = UNWRITTEN_BW1_TRAINER_BASE + tid
        alternate = struct.unpack_from("<H", packed_parties[-1], 16 + mapped * 288 + 206)[0]
        size = len(challenge_roster(boss))
        if (not 950 <= alternate <= 999 or size > 6 or packed_headers[alternate][3] != size
                or len(packed_parties[alternate]) != size * 18):
            raise ValueError(f"Invalid packed Challenge roster for Act I trainer {tid}")

    # 10b. Merge BW1 Trainer Names (a/0/0/2[190] -> BB2[382]) and Trainer Battle Dialogue
    # (a/0/0/2[189] -> BB2[381], TRTBL a/0/9/0 -> a/0/8/9, TRTBLOFS a/0/9/1 -> a/0/9/0).
    def parse_gen5_text_entries(blob: bytes) -> list[tuple[list[int], int]]:
        _num_sec, num_entries = struct.unpack_from("<HH", blob, 0)
        sec_off = struct.unpack_from("<I", blob, 12)[0]
        entries: list[tuple[list[int], int]] = []
        for i in range(num_entries):
            off, length, flag = struct.unpack_from("<IHH", blob, sec_off + 4 + i * 8)
            words = list(struct.unpack_from(f"<{length}H", blob, sec_off + off))
            entries.append((words, flag))
        return entries

    def rekey_gen5_words(words: list[int], old_id: int, new_id: int) -> list[int]:
        if old_id == new_id:
            return words
        k_old = ((old_id + 3) * 0x2983) & 0xFFFF
        k_new = ((new_id + 3) * 0x2983) & 0xFFFF
        out_w: list[int] = []
        for w in words:
            out_w.append(w ^ k_old ^ k_new)
            k_old = ((k_old >> 13) | ((k_old << 3) & 0xFFFF)) & 0xFFFF
            k_new = ((k_new >> 13) | ((k_new << 3) & 0xFFFF)) & 0xFFFF
        return out_w

    def pack_gen5_text_bank(entries: list[tuple[list[int], int]]) -> bytes:
        num = len(entries)
        table_size = 4 + num * 8
        cur_off = table_size
        table_buf = bytearray()
        data_buf = bytearray()
        for words, flag in entries:
            table_buf.extend(struct.pack("<IHH", cur_off, len(words), flag))
            if words:
                data_buf.extend(struct.pack(f"<{len(words)}H", *words))
            cur_off += len(words) * 2
        sec_size = table_size + len(data_buf)
        header = struct.pack("<HHIII", 1, num, sec_size, 0, 16)
        return header + struct.pack("<I", sec_size) + bytes(table_buf) + bytes(data_buf)

    def make_empty_gen5_entry(msg_id: int) -> tuple[list[int], int]:
        key = ((msg_id + 3) * 0x2983) & 0xFFFF
        return ([0xFFFF ^ key], 0)

    sys_txt_v2 = load_narc(vol2, "a/0/0/2")
    sys_txt_b1 = load_narc(bw1, "a/0/0/2")
    sys_txt_v2[54] = patch_intro_text(sys_txt_v2[54], unwritten=True)
    stats["gag_endings"].update(add_loss_messages(sys_txt_v2))

    # FieldTradeInput_Create selects this suffix in Act I. The offer's two
    # message indices are relative to BW1's own nickname and OT bank.
    trades = load_narc(vol2, "a/1/6/3")
    past_trades = load_narc(bw1, "a/1/6/5")
    if (len(trades), len(past_trades)) != (35, 13):
        raise ValueError("Unexpected field trade archive sizes")
    names = parse_gen5_text_entries(sys_txt_v2[37])
    past_names = parse_gen5_text_entries(sys_txt_b1[35])
    for record in past_trades:
        offer = bytearray(record)
        nickname, trainer = struct.unpack_from("<II", offer, 100)
        if len(offer) != 108 or max(nickname, trainer) >= len(past_names):
            raise ValueError("Invalid BW1 field trade")
        struct.pack_into("<II", offer, 100, len(names) + nickname, len(names) + trainer)
        trades.append(bytes(offer))
    for idx, (words, flag) in enumerate(past_names):
        names.append((rekey_gen5_words(words, idx, len(names)), flag))
    sys_txt_v2[37] = pack_gen5_text_bank(names)
    # Rescale Act III Eastern Unova & Johto in-game trades (a/1/6/3[29..34]) to Act III level bands
    # so none hand out Lv 62-70 disobedience bombs during the fresh-start Act III progression.
    # Fields in 108-byte FieldTradeOfferData (<27I): u[3]=level, u[19]=held_item.
    ACT3_TRADE_SCALES: dict[int, tuple[int, int]] = {
        29: (14, 251),  # Accumula Ambipom: Lv 14, Silk Scarf
        30: (14, 248),  # Accumula Alakazam: Lv 14, TwistedSpoon
        31: (22, 242),  # Olivine Hisuian Electrode: Lv 22, Magnet
        32: (35, 233),  # Violet Onix: Lv 35, Metal Coat (evolves to Steelix)
        33: (45, 273),  # Goldenrod Machoke: Lv 45, Flame Orb (evolves to Machamp)
        34: (54, 244),  # Blackthorn Dodrio: Lv 54, Sharp Beak
    }
    for tidx, (new_lv, new_item) in ACT3_TRADE_SCALES.items():
        u = list(struct.unpack("<27I", trades[tidx]))
        u[3] = new_lv
        u[19] = new_item
        trades[tidx] = struct.pack("<27I", *u)
    save_narc(vol2, "a/1/6/3", trades)

    # Trainer names: BB2[382] + pad to UNWRITTEN_BW1_TRAINER_BASE + BW1[190]
    v2_names = parse_gen5_text_entries(sys_txt_v2[382])
    b1_names = parse_gen5_text_entries(sys_txt_b1[190])
    while len(v2_names) < UNWRITTEN_BW1_TRAINER_BASE:
        v2_names.append(make_empty_gen5_entry(len(v2_names)))
    for old_idx, (words, flag) in enumerate(b1_names):
        new_idx = UNWRITTEN_BW1_TRAINER_BASE + old_idx
        v2_names.append((rekey_gen5_words(words, old_idx, new_idx), flag))
    for tid, guest in GUESTS.items():
        words, flag = v2_names[guest.source]
        v2_names[tid] = (rekey_gen5_words(words, guest.source, tid), flag)
    def encode_gen5_ascii(text: str, msg_id: int) -> tuple[list[int], int]:
        key = ((msg_id + 3) * 0x2983) & 0xFFFF
        out_w: list[int] = []
        for ch in text:
            out_w.append(ord(ch) ^ key)
            key = ((key >> 13) | ((key << 3) & 0xFFFF)) & 0xFFFF
        out_w.append(0xFFFF ^ key)
        return (out_w, 0)

    for trainer in partners:
        v2_names[trainer["id"]] = encode_gen5_ascii(trainer["name"], trainer["id"])
    for tid, custom_name in stats["johto_option_a_trainers"].get("trainer_name_overrides", {}).items():
        if 0 <= tid < len(v2_names):
            v2_names[tid] = encode_gen5_ascii(custom_name, tid)
    for trainer in regional_rows:
        if trainer["id"] != len(v2_names):
            raise ValueError(f"Regional trainer name misalignment at {len(v2_names)}")
        v2_names.append(encode_gen5_ascii(trainer["name"], trainer["id"]))
    sys_txt_v2[382] = pack_gen5_text_bank(v2_names)

    # Trainer messages: BB2[381] + BW1[189]
    v2_trmsgs = parse_gen5_text_entries(sys_txt_v2[381])
    b1_trmsgs = parse_gen5_text_entries(sys_txt_b1[189])
    trmsg_base_idx = len(v2_trmsgs)
    from tools.unwritten.base_lib import patch_gen5_dialogue_table
    guest_text = {}
    guest_table = bytearray()
    guest_offsets = {}
    for tid, guest in GUESTS.items():
        guest_offsets[tid] = 4 * trmsg_base_idx + len(guest_table)
        for kind, line in enumerate(guest.lines):
            guest_text[trmsg_base_idx + len(guest_table) // 4] = line
            guest_table.extend(struct.pack("<HH", tid, kind))
    v2_trmsgs.extend(make_empty_gen5_entry(i) for i in guest_text)
    for old_idx, (words, flag) in enumerate(b1_trmsgs):
        new_idx = len(v2_trmsgs)
        v2_trmsgs.append((rekey_gen5_words(words, old_idx, new_idx), flag))
    sys_txt_v2[381] = patch_gen5_dialogue_table(pack_gen5_text_bank(v2_trmsgs), guest_text)

    # Fix BW1 Leader/Champion class titles in BB2[383] (Cilan/Chili/Cress, Lenora, Brycen, Alder)
    v2_cls = parse_gen5_text_entries(sys_txt_v2[383])
    for cid, title in ((10, "Leader"), (11, "Leader"), (12, "Leader"), (19, "Leader"), (54, "Leader"), (89, "Champion"),
                       (120, "Leader"), (123, "Leader"), (124, "Leader"), (125, "Leader"), (175, "Leader")):  # Brock, Erika, Sabrina, Blaine, Blue
        if cid < len(v2_cls):
            v2_cls[cid] = encode_gen5_ascii(title, cid)
    sys_txt_v2[383] = pack_gen5_text_bank(v2_cls)

    # Place names BB2[109] has no entry for: without its own, BW1's Cold Storage displays "PWT".
    v2_places = parse_gen5_text_entries(sys_txt_v2[109])
    for place in new_places:
        v2_places.append(encode_gen5_ascii(place, len(v2_places)))
    sys_txt_v2[109] = pack_gen5_text_bank(v2_places)

    # Juniper's catching demo (BW1 bank 20) after Bianca's (BW2 bank 23): Act I reads lines 2 and 3.
    demo_v2 = parse_gen5_text_entries(sys_txt_v2[23])
    demo_b1 = parse_gen5_text_entries(sys_txt_b1[20])
    if len(demo_v2) != 2 or len(demo_b1) != 2:
        raise ValueError("unexpected capture demo text banks")
    for old_id, (words, flag) in enumerate(demo_b1):
        demo_v2.append((rekey_gen5_words(words, old_id, len(demo_v2)), flag))
    if sinnoh_rom is not None:
        demo_v2.append(encode_gen5_ascii("Dawn used a Poké Ball!", len(demo_v2)))
    sys_txt_v2[23] = pack_gen5_text_bank(demo_v2)

    # Black 2 left N's Ferris wheel lines blank: they are the first three of the cutscene's messages.
    wheel = parse_gen5_text_entries(sys_txt_v2[412])
    wheel[:3] = parse_gen5_text_entries(sys_txt_b1[205])[:3]
    sys_txt_v2[412] = pack_gen5_text_bank(wheel)

    # Act I Xtransceiver calls (BW1 opcode 0x155 -> UnwrittenBw1_CmdCallXTransceiver)
    xtrans_scripts = load_narc(vol2, "a/2/3/4")
    xtrans_gfx = load_narc(vol2, "a/1/3/2")
    stats["xtransceiver"] = import_bw1_xtransceiver(
        load_narc(bw1, "a/1/3/1"), sys_txt_b1, xtrans_scripts, xtrans_gfx, sys_txt_v2
    )
    save_narc(vol2, "a/2/3/4", xtrans_scripts)
    save_narc(vol2, "a/1/3/2", xtrans_gfx)

    # Act I's Gym Badge case: BW1's badges, leaders and trainer card text
    if len(sys_txt_v2) != UNWRITTEN_BW1_BADGE_TEXT_BANK:
        raise ValueError(f"a/0/0/2 has {len(sys_txt_v2)} banks; BW1's trainer card bank expects {UNWRITTEN_BW1_BADGE_TEXT_BANK}")
    sys_txt_v2.append(sys_txt_b1[BW1_TRAINER_CARD_TEXT_BANK])
    if len(sys_txt_v2) != UNWRITTEN_BW1_TOWNMAP_TEXT_BANK:
        raise ValueError(f"a/0/0/2 has {len(sys_txt_v2)} banks; BW1's town map bank expects {UNWRITTEN_BW1_TOWNMAP_TEXT_BANK}")
    sys_txt_v2.append(sys_txt_b1[BW1_TOWNMAP_TEXT_BANK])
    townmap_gra, townmap_data = load_narc(vol2, "a/0/8/4"), load_narc(vol2, "a/0/8/5")
    bw1_townmap = load_narc(bw1, "a/0/8/6")[0]
    stats["town_map"] = import_bw1_town_map(load_narc(bw1, "a/0/8/5"), bw1_townmap, townmap_gra, townmap_data)
    save_narc(vol2, "a/0/8/4", townmap_gra)
    save_narc(vol2, "a/0/8/5", townmap_data)
    card = load_narc(vol2, "a/0/3/9")
    card_files = build_badge_case(card, load_narc(bw1, "a/0/4/0"), load_narc(bw1, "a/1/8/0"))
    stats["badge_case"] = {"files": len(card_files), "bytes": save_narc(vol2, "a/0/3/9", card + card_files)}

    stats["a/0/0/2"] = {
        "trainer_names_total": len(v2_names),
        "trainer_msgs_total": len(v2_trmsgs),
        "cold_storage_place_id": cold_storage_place_id,
        "bytes": save_narc(vol2, "a/0/0/2", sys_txt_v2),
    }

    # TRTBL (BB2 a/0/8/9 <- BW1 a/0/9/0) and TRTBLOFS (BB2 a/0/9/0 <- BW1 a/0/9/1)
    trtbl_v2 = load_narc(vol2, "a/0/8/9")[0]
    trtbl_b1 = load_narc(bw1, "a/0/9/0")[0]
    trtbl_byte_base = len(trtbl_v2)
    if trtbl_byte_base != trmsg_base_idx * 4:
        raise ValueError(f"TRTBL size ({trtbl_byte_base}) != 4 * BB2 trainer messages ({trmsg_base_idx * 4})")
    trtbl_out = bytearray(trtbl_v2) + guest_table
    trtbl_byte_base = len(trtbl_out)
    for off in range(0, len(trtbl_b1), 4):
        tr_id, msg_type = struct.unpack_from("<HH", trtbl_b1, off)
        trtbl_out.extend(struct.pack("<HH", tr_id + UNWRITTEN_BW1_TRAINER_BASE, msg_type))
    if len(trtbl_out) > 0xFFFF:
        raise ValueError(f"Merged TRTBL exceeds u16 offset range: {len(trtbl_out)} bytes")
    stats["a/0/8/9"] = {"bytes": save_narc(vol2, "a/0/8/9", [bytes(trtbl_out)])}

    trofs_v2 = load_narc(vol2, "a/0/9/0")[0]
    trofs_b1 = load_narc(bw1, "a/0/9/1")[0]
    trofs_out = bytearray(trofs_v2)
    v2_trofs_cnt = len(trofs_v2) // 2
    for tid in stats["johto_option_a_trainers"]["silent_trainers"]:
        struct.pack_into("<H", trofs_out, tid * 2, len(trtbl_v2))
    while v2_trofs_cnt < UNWRITTEN_BW1_TRAINER_BASE:
        trofs_out.extend(struct.pack("<H", guest_offsets.get(v2_trofs_cnt, len(trtbl_v2))))
        v2_trofs_cnt += 1
    for off in range(0, len(trofs_b1), 2):
        old_ofs = struct.unpack_from("<H", trofs_b1, off)[0]
        new_ofs = min(old_ofs + trtbl_byte_base, len(trtbl_out))
        trofs_out.extend(struct.pack("<H", new_ofs))
    # Regional challengers speak through their field scripts.
    for trainer in regional_rows:
        if trainer["id"] * 2 != len(trofs_out):
            raise ValueError(f"Regional dialogue offset misalignment at {len(trofs_out)//2}")
        trofs_out.extend(struct.pack("<H", len(trtbl_out)))
    stats["a/0/9/0"] = {"bytes": save_narc(vol2, "a/0/9/0", [bytes(trofs_out)])}

    # 11. Wild Encounters (a/1/2/7 <- BW1 a/1/2/6) + Unwritten Trilogy Ecological Rebalance
    enc_v2 = list(load_narc(vol2, "a/1/2/7"))
    original_encounters = enc_v2.copy()
    enc_b1 = list(load_narc(bw1, "a/1/2/6"))

    ENC_METHOD_LAYOUT = (
        ("grass_slots",          8,   12),
        ("dark_grass_slots",     56,  12),
        ("rustling_slots",       104, 12),
        ("surf_slots",           152, 5),
        ("rippling_surf_slots",  172, 5),
        ("super_rod_slots",      192, 5),
        ("rippling_rod_slots",   212, 5),
    )

    def apply_enc_route(blob: bytes, route: dict) -> bytes:
        if len(blob) not in (232, 928):
            raise ValueError(f"Invalid encounter file for {route['name']}")
        buf = bytearray(blob)
        seasons = len(buf) // 232
        for rate, (key, _, count) in enumerate(ENC_METHOD_LAYOUT):
            slots = route.get(key, [])
            if slots and (not any(blob[rate::232]) or sorted(s["slot"] for s in slots) != list(range(count))):
                raise ValueError(f"Inactive or incomplete encounter method: {route['name']} {key}")
        for s_idx in range(seasons):
            base = s_idx * 232
            for key, m_off, max_slots in ENC_METHOD_LAYOUT:
                for entry in route.get(key, []):
                    slot = int(entry["slot"])
                    if 0 <= slot < max_slots:
                        sp_form = int(entry["species"]) | (int(entry.get("form", 0)) << 11)
                        struct.pack_into("<HBB", buf, base + m_off + slot * 4, sp_form, int(entry["min_lv"]), int(entry["max_lv"]))
        return bytes(buf)

    enc_spec_path = unwritten_redux_dir / "bw1_encounters.json"
    enc_patched = 0
    if enc_spec_path.is_file():
        enc_spec = json.loads(enc_spec_path.read_text(encoding="utf-8"))
        for route in enc_spec.get("routes", []):
            eid = int(route["bw1_encounter_id"])
            if 0 <= eid < len(enc_b1):
                enc_b1[eid] = apply_enc_route(enc_b1[eid], route)
                enc_patched += 1

    bw2_ov_path = unwritten_redux_dir / "bw2_trilogy_overlay.json"
    bw2_ov_patched = 0
    if bw2_ov_path.is_file():
        bw2_ov = json.loads(bw2_ov_path.read_text(encoding="utf-8"))
        for route in bw2_ov.get("routes", []):
            eid = int(route["bw2_encounter_id"])
            if 0 <= eid < len(enc_v2):
                enc_v2[eid] = apply_enc_route(enc_v2[eid], route)
                bw2_ov_patched += 1

    johto_ov = json.loads((unwritten_redux_dir / "johto_trilogy_overlay.json").read_text())
    johto_ov_patched = 0
    for route in johto_ov.get("routes", []):
        eid = int(route["enc_id"])
        if 0 <= eid < len(enc_v2):
            enc_v2[eid] = apply_enc_route(enc_v2[eid], route)
            johto_ov_patched += 1

    enc_out = pad_and_extend_narc(enc_v2, UNWRITTEN_BW1_ENCOUNTER_BASE, enc_b1, pad_blob=enc_v2[0])
    stats["a/1/2/7"] = {
        "base": UNWRITTEN_BW1_ENCOUNTER_BASE,
        "added": len(enc_b1),
        "redux_reworked_bw1": enc_patched,
        "redux_overlay_bw2": bw2_ov_patched,
        "redux_overlay_johto": johto_ov_patched,
        "total": len(enc_out),
        "bytes": save_narc(vol2, "a/1/2/7", enc_out),
    }

    # 11b. BW1 Starter Gift Box 3D Assets (a/2/0/2[42..47] <- BW1 a/2/0/5[34..39])
    psel_v2 = load_narc(vol2, "a/2/0/2")
    psel_b1 = load_narc(bw1, "a/2/0/5")
    psel_out = pad_and_extend_narc(psel_v2, 42, psel_b1[34:40])
    stats["a/2/0/2"] = {"base": 42, "added": 6, "total": len(psel_out), "bytes": save_narc(vol2, "a/2/0/2", psel_out)}

    # 11b'. Juniper's boy/girl question: Hilbert (left) picks Act I, Rosa (right) picks Act II.
    intro = load_narc(vol2, "a/1/6/8")
    for model in (22, 23):  # Black 2 and White 2 gender models
        intro[model] = swap_intro_panels(intro[model], intro[35])
    stats["a/1/6/8"] = {"hilbert_from": 35, "bytes": save_narc(vol2, "a/1/6/8", intro)}

    # 11c. Merge BW1 Field Gimmick Table (BW1 a/1/0/1 -> BB2 a/1/0/2 ARCID_GIMMICK_TBL)
    # Map supported BW1 gimmicks, Skyarrow/Tubeline bridges,
    # Route Gates, Chargestone Cave, League Statues/Lift, Battle Subway, and Nuvema.
    BW1_TO_BW2_GIMMICK_ID = {
        1: 1,   # Skyarrow Bridge
        2: 48,  # BW1 Nimbasa Roller Coaster Gym -> BW2 RollerCoaster_Init at slot 48!
        # 3 (Nacrene), 4 (Striaton), 5 (Mistralton), 6 (Castelia), 7 (Driftveil elevators),
        # 10 (Opelucid twin dragons) were gutted/redesigned in BW2; handled natively by unwritten_bw1_gyms.c.
        8: 8,   # Driftveil Lift
        9: 9,   # Icirrus Gym (BW1 ice switches — intact in BW2)
        11: 11, # Tubeline Bridge
        **{i: 12 for i in (12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 30, 41, 42, 43, 44)},  # Route Gates
        25: 13, 26: 13, 27: 13,          # Chargestone Cave
        28: 14,                          # League Statue
        29: 15,                          # League Lift
        32: 16, 33: 17, 34: 18, 35: 19, 36: 20, 37: 21, 38: 22, 39: 23, 40: 24, 51: 31,  # Subway
        45: 25,                          # Passing Vehicles
        46: 26, 53: 26,                  # Special Pokemon A
        47: 27,                          # Special Pokemon C
        48: 28,                          # Special Pokemon B
        49: 29,                          # Funfest
        54: 32,                          # Nuvema / Route 1 / Accumula
    }
    gim_v2 = bytearray(load_narc(vol2, "a/1/0/2")[0])
    gim_b1 = load_narc(bw1, "a/1/0/1")[0]
    gim_added = 0
    for off in range(0, len(gim_b1), 8):
        b1_zone, b1_gim = struct.unpack_from("<II", gim_b1, off)
        mapped_gim = BW1_TO_BW2_GIMMICK_ID.get(b1_gim)
        if mapped_gim is not None:
            gim_v2.extend(struct.pack("<II", b1_zone + UNWRITTEN_BW1_ZONE_BASE, mapped_gim))
            gim_added += 1
    # Member zero remains the zone table. Native Act I scenes use the rest in source order.
    gym_files = [bytes(gim_v2)]
    for path, start, types in (
        ("a/1/2/2", 1, "DCT" * 3 + "DC" * 3),  # Striaton
        ("a/1/1/0", 16, "DC"),                  # Nacrene
        ("a/1/3/5", 18, "D" * 6 + "CTCTCPTP" + "CCCCC" + "TPMCCCCDD"),  # Castelia
        ("a/1/3/8", 46, "DDDTTTTC"),             # Driftveil
        ("a/1/2/1", 54, "D" + "CM" * 4 + "-" * 14),  # Mistralton
        ("a/1/6/2", 77, "DDDD" + "C" * 12 + "DPT"),  # Opelucid
    ):
        files = load_narc(bw1, path)
        if len(gym_files) != start or len(files) != len(types):
            raise ValueError(f"Unexpected BW1 gym archive layout at {path}")
        signatures = {"D": b"BMD0", "C": b"BCA0", "T": b"BTA0", "P": b"BTP0", "M": b"BMA0"}
        for i, (kind, member) in enumerate(zip(types, files)):
            if kind == "-":
                count = struct.unpack_from("<I", member)[0]
                if len(member) != 8 + count * 12 or not 1 <= count <= 120:
                    raise ValueError(f"Invalid cannon trajectory {i}")
            elif member[:4] != signatures[kind]:
                raise ValueError(f"Unexpected gym resource at {path}[{i}]")
        gym_files.extend(files)
    stats["a/1/0/2"] = {"added": gim_added, "bytes": save_narc(vol2, "a/1/0/2", gym_files)}

    rails, headers = load_narc(vol2, "a/0/7/8"), load_narc(vol2, "a/1/1/0")
    added = import_bw1_rails(rails, headers, bw1)
    stats["a/0/7/8"] = {"added": added * 2, "bytes": save_narc(vol2, "a/0/7/8", rails)}
    stats["a/1/1/0"] = {"added": added, "bytes": save_narc(vol2, "a/1/1/0", headers)}

    # 11b. BW1-only 3D Badge Cut-In Models (Trio & Freeze, Male + Female)
    # Appended deterministically at a/1/1/8 slots 178..181 (0xB2..0xB5) and paired with
    # unwritten_resolve_bw1_field_effect_id() in ScriptCommand_FieldWipe3dobj_PlayFieldEffect.
    ci_res_b1 = load_narc(bw1, "a/1/1/5")
    ci_file_b1 = load_narc(bw1, "a/1/1/7")
    ci_res_v2 = load_narc(vol2, "a/1/1/6")
    ci_file_v2 = load_narc(vol2, "a/1/1/8")
    ci_bmp_v2 = load_narc(vol2, "a/2/6/8")
    if len(ci_file_v2) != 178 or len(ci_bmp_v2) != 178:
        raise ValueError(f"Unexpected Vol. 2 fld3d_ci table size: file={len(ci_file_v2)} bmp={len(ci_bmp_v2)}")
    bw1_badge_imports = (
        (178, 2, 3),    # Trio Badge (Male)   -> BW2 male badge keyList 3
        (179, 9, 3),    # Freeze Badge (Male) -> BW2 male badge keyList 3
        (180, 42, 22),  # Trio Badge (Female) -> BW2 female badge keyList 22
        (181, 48, 22),  # Freeze Badge (Female) -> BW2 female badge keyList 22
    )
    for expected_slot, bw1_ci_id, bw2_key_list in bw1_badge_imports:
        if len(ci_file_v2) != expected_slot:
            raise ValueError(f"Expected BW1 badge cutin slot {expected_slot}, got {len(ci_file_v2)}")
        u = list(struct.unpack("<18H", ci_file_b1[bw1_ci_id]))
        src_mdl = u[5]
        src_a0, src_a1, src_a2 = u[12], u[13], u[14]
        new_base = len(ci_res_v2)
        for src_id in (src_mdl, src_a0, src_a1, src_a2):
            ci_res_v2.append(bytes(ci_res_b1[src_id]))
        u[5] = new_base
        u[12] = new_base + 1
        u[13] = new_base + 2
        u[14] = new_base + 3
        u[17] = bw2_key_list
        ci_file_v2.append(struct.pack("<18H", *u))
        ci_bmp_v2.append(b"\x00\x00\x00\x00")
    stats["a/1/1/6"] = {"added": 16, "total": len(ci_res_v2), "bytes": save_narc(vol2, "a/1/1/6", ci_res_v2)}
    stats["a/1/1/8"] = {"added": 4, "total": len(ci_file_v2), "bytes": save_narc(vol2, "a/1/1/8", ci_file_v2)}
    stats["a/2/6/8"] = {"added": 4, "total": len(ci_bmp_v2), "bytes": save_narc(vol2, "a/2/6/8", ci_bmp_v2)}

    # 12. ZoneData (a/0/1/2 single entry of 48-byte records)
    zd_v2 = load_narc(vol2, "a/0/1/2")[0]
    zd_b1 = load_narc(bw1, "a/0/1/2")[0]
    v2_zone_cnt = len(zd_v2) // ZONE_STRUCT.size
    b1_zone_cnt = len(zd_b1) // ZONE_STRUCT.size
    if v2_zone_cnt > UNWRITTEN_BW1_ZONE_BASE:
        raise ValueError(f"Vol. 2 zones ({v2_zone_cnt}) > UNWRITTEN_BW1_ZONE_BASE ({UNWRITTEN_BW1_ZONE_BASE})")
    # Act I inherits Black 2's per-zone follower rules wherever both games share the zone
    from tools.unwritten.base_lib import decode_gen5_text
    bw1_only_places = check_bw1_only_place_zones(
        zd_v2, zd_b1, decode_gen5_text(bytes(sys_txt_v2[109])), decode_gen5_text(bytes(sys_txt_b1[89]))
    )
    bounds = load_narc(vol2, "a/1/0/9")
    camera_bounds, kept_bounds = {}, len(bounds)
    for i, data in enumerate(load_narc(bw1, "a/1/0/8")):
        if data not in bounds:
            bounds.append(data)
        camera_bounds[i] = i if bounds[i] == data else bounds.index(data)
    stats["a/1/0/9"] = {"added": len(bounds) - kept_bounds, "bytes": save_narc(vol2, "a/1/0/9", bounds)}
    zd_out = bytearray(zd_v2)
    zd_out.extend(b"\0" * ((UNWRITTEN_BW1_ZONE_BASE - v2_zone_cnt) * ZONE_STRUCT.size))
    for i in range(b1_zone_cnt):
        zd_out.extend(relocate_zone_header(zd_b1[i * ZONE_STRUCT.size : (i + 1) * ZONE_STRUCT.size], bgm_map,
                                           camera_bounds, cold_storage_place_id))
    stats["a/0/1/2"] = {
        "base": UNWRITTEN_BW1_ZONE_BASE,
        "added": b1_zone_cnt,
        "bw1_only_places": len(bw1_only_places),
        "total": len(zd_out) // ZONE_STRUCT.size,
        "bytes": save_narc(vol2, "a/0/1/2", [bytes(zd_out)]),
    }

    # Derive all dex pages after the last encounter overlay, including the original Unova map.
    from tools.unwritten.habitats import compile_habitats, check_ecology
    from tools.unwritten.base_lib import rebuild_pokedex_area_narc
    final_enc = ndspy.narc.NARC(vol2.getFileByName("a/1/2/7"))
    check_milestone_sources(vol2, original_encounters, final_enc.files)
    stats["ecology"] = check_ecology(final_enc.files, enc_spec["routes"])
    habitats = compile_habitats(load_narc(vol2, "a/2/9/6"), zd_v2, zd_b1, final_enc,
                                ZONE_STRUCT, build_bw1_habitats)
    packed = habitats.pop("files")
    save_narc(vol2, "a/2/9/6", packed)
    if load_narc(vol2, "a/2/9/6") != packed:
        raise ValueError("Habitat archive readback failed")
    stats["a/2/9/6"] = habitats
    area = rebuild_pokedex_area_narc(final_enc, *(ndspy.narc.NARC(vol2.getFileByName(path))
                                        for path in ("a/0/1/2", "a/0/8/5", "a/1/7/6")))[0].files
    area_b1 = build_bw1_area_maps(area, load_narc(bw1, "a/0/8/6")[0], zd_b1, enc_out)
    stats["a/1/7/6"] = {"base": UNWRITTEN_BW1_AREA_FILE_BASE, "added": len(area_b1), "bytes": save_narc(vol2, "a/1/7/6", area + area_b1)}

    # Extract BW1 global script table and exact 3D terrain height/slope tables
    global_scripts = extract_bw1_global_script_table(bw1)
    dispatch = (ROOT / "compat/unwritten/src/unwritten_bw1_scrcmd.c").read_text()
    fields = ("start", "end", "file_id", "message_arc_id", "message_file_number")
    row = r"\{\s*" + r"u,\s*".join([r"(\d+)"] * len(fields)) + r"u\s*\}"
    if [tuple(map(int, m)) for m in re.findall(row, dispatch)] != [
        tuple(entry[key] for key in fields) for entry in global_scripts
    ]:
        raise ValueError("Native field script dispatch does not match the source cartridge")
    entities_b1 = load_narc(bw1, "a/1/2/5")
    event_counts = audit_events(
        (scr_b1, txt_b1, entities_b1, zd_b1),
        (load_narc(vol2, "a/0/5/6"), load_narc(vol2, "a/0/0/3"),
         load_narc(vol2, "a/1/2/6"), load_narc(vol2, "a/0/1/2")[0]),
        global_scripts, ZONE_STRUCT,
    )
    guide = json.loads((ROOT / "data/unwritten/field_events.json").read_text())
    raw_scr_b1 = load_narc(bw1, "a/0/5/7")
    expected = Counter(
        (zone_id, event.script, event.x, event.z, event.actor)
        for zone_id, zone in enumerate(ZONE_STRUCT.iter_unpack(zd_b1))
        for event in map_events(entities_b1[zone[12]], raw_scr_b1[zone[5]])
    )
    listed = Counter(
        (area["zone"], e["script"], e["x"], e["z"], e["actor"])
        for area in guide for e in area["entries"]
    )
    if expected != listed:
        raise ValueError("Stale field event index. Run tools/unwritten/export_field_events.py")
    heights_blob = extract_bw1_height_tables(bw1)
    (out_dir / "unwritten_bw1_heights.bin").write_bytes(heights_blob)
    (out_dir / "unwritten_bw1_hidden_items.bin").write_bytes(extract_bw1_hidden_items(bw1, raw_scr_b1))

    stats["heartfelt_johto_maps"] = apply_heartfelt_johto_maps(vol2)
    if sinnoh_rom is not None and not stats["heartfelt_johto_maps"]["applied"]:
        raise FileNotFoundError("Unwritten requires the Heartfelt Gold Johto Maps directory")

    if region_source:
        stats["kanto_region"] = kanto_region.Region(vol2, region_source, place_ids, regional_bgm).build(kanto_rows + [t for t in partners if "map" in t])
        townmap_data = load_narc(vol2, "a/0/8/5")
    else:
        print("[unwritten-pak] Heartfelt Gold reference ROM absent. Using standalone Kanto Gyms.")

    final_entities = load_narc(vol2, "a/1/2/6")
    original_entities.extend([b""] * (len(final_entities) - len(original_entities)))
    stats["a/0/1/2"]["actors_on_floor"] = check_actor_floors(
        original_entities, final_entities, load_narc(vol2, "a/0/1/2")[0],
        load_narc(vol2, "a/0/0/9"), load_narc(vol2, "a/0/0/8"), townmap_data)
    if sinnoh_rom is not None:
        from tools.unwritten.sinnoh import add_sinnoh
        stats["sinnoh"] = add_sinnoh(vol2, out_dir / "maps.zip")

    from tools.unwritten.habitats import install_regional_pokedex_maps
    stats["regional_pokedex_maps"] = install_regional_pokedex_maps(vol2, has_kanto=bool(region_source))

    stats["a/0/1/2"]["total"] = len(load_narc(vol2, "a/0/1/2")[0]) // ZONE_STRUCT.size
    stats["a/0/1/2"]["bytes"] = len(vol2.getFileByName("a/0/1/2"))

    # Collect all NitroFS files in Vol. 2's file ID space and write the 3DS `.pak`
    stats["dynamic_title_screens"] = pack_unwritten_dynamic_title_screens(vol2, bw1)
    from tools.unwritten import style_case
    stats["style_case"] = style_case.install(vol2)

    def collect_nitrofs(folder, prefix: str, out_triples: list[tuple[int, str, bytes]]):
        for fn in folder.files:
            fid = folder.idOf(fn)
            out_triples.append((fid, prefix + fn, bytes(vol2.files[fid])))
        for subname, sub in folder.folders:
            collect_nitrofs(sub, prefix + subname + "/", out_triples)

    pak_triples: list[tuple[int, str, bytes]] = []
    collect_nitrofs(vol2.filenames, "", pak_triples)
    pak_triples.sort(key=lambda t: t[0])
    pak_files = [(fid, blob) for fid, _, blob in pak_triples]
    path_by_id = {fid: rel_path for fid, rel_path, _ in pak_triples}
    pak_path = out_dir / f"{UNWRITTEN_PAK_BUILD_ID}.pak"
    tmp_pak = out_dir / f".{UNWRITTEN_PAK_BUILD_ID}.pak.tmp"
    with tmp_pak.open("wb") as fp:
        pak_size = write_pak_v2(fp, pak_files, build_id=UNWRITTEN_PAK_BUILD_ID, rom_sha1=base_sha1, path_by_id=path_by_id)
    tmp_pak.replace(pak_path)
    from tools.workspace import sha256_file

    # Emit exact matching RomFS manifest.json and rom_sha1.txt for 3ds_port/pak validation
    romfs_manifest = {
        "rom_sha1": base_sha1,
        "files": [
            {"id": fid, "path": rel_path, "size": len(blob)}
            for fid, rel_path, blob in pak_triples
        ],
    }
    (out_dir / "manifest.json").write_text(json.dumps(romfs_manifest, indent=2) + "\n", encoding="utf-8")
    (out_dir / "rom_sha1.txt").write_text(f"{base_sha1}\n", encoding="utf-8")

    manifest = {
        "schema": 1,
        "unwritten_base_rom": str(unwritten_base_rom_path),
        "base_sha1": base_sha1,
        "battle_bg_mode": bg_mode,
        "bw1_rom": str(bw1_rom_path),
        "bw1_sha1": bw1_sha1,
        "pak_path": str(pak_path),
        "pak_size_bytes": pak_size,
        "pak_sha256": sha256_file(pak_path),
        "trainer_sources": trainer_sources,
        "pak_size_mib": round(pak_size / (1024 * 1024), 2),
        "nitrofs_file_count": len(pak_files),
        "narc_stats": stats,
        "bw1_field_events": event_counts,
        "bw1_global_scripts_count": len(global_scripts),
        "bw1_global_scripts": global_scripts,
        "imported_bw1_bgms_count": len(imported_bgms),
        "imported_heartfelt_bgms_count": len(regional_tracks),
        "elapsed_seconds": round(time.monotonic() - t0, 2),
    }
    (out_dir / "unwritten_pak_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        f"[unwritten-pak] Wrote {pak_path} ({manifest['pak_size_mib']:.2f} MiB, "
        f"{len(pak_files)} NitroFS files, {b1_zone_cnt} BW1 zones) in {manifest['elapsed_seconds']}s"
    )
    return manifest


def dragonspiral_script(script: bytes) -> bytes:
    """Keep N's Zekrom battle and retire the bonus Light Stone interaction."""
    data = bytearray(script)
    bonus = 16 + struct.unpack_from("<I", data, 12)[0]
    if data[bonus:bonus + 14] != bytes.fromhex("0900 1b41 0800 0200 1100 0400 1000"):
        raise ValueError("Unexpected Dragonspiral bonus script")
    # Black 2's version branch and the bonus script both contain battle commands.
    # Keep relative offsets intact and make even a stale save resolve to Zekrom.
    struct.pack_into("<H", data, bonus, 2)
    for cmd in (0x00AB, 0x0174):
        old = struct.pack("<HH", cmd, 643)
        if data.count(old) != 2:
            raise ValueError("Unexpected Dragonspiral dragon commands")
        data = data.replace(old, struct.pack("<HH", cmd, 644))
    return bytes(data)


BW1_HEAL_FOLLOWER_RECALL_SCRIPT_IDXS = (
    472, 522, 534, 644, 654, 672, 688, 776, 780, 863,
)


def fast_pokecenter_script(script: bytes) -> bytes:
    """Give BW1's shared nurse (2100) the same one-press heal and follower recall as Black 2."""
    # These in-place branches depend on the exact layout of Black's a/0/5/7[855].
    if hashlib.sha256(script).hexdigest() != "759cc0fcab91929cf1cd384c981ca00cfc82a14e65258a334d4fa24e5e8a51b6":
        raise ValueError("Unexpected Act I Pokémon Center script")
    data = bytearray(script)

    def jump(at: int, target: int) -> None:
        struct.pack_into("<Hi", data, at, 0x1E, target - (at + 6))

    jump(0x05E, 0x105)  # Skip greeting and prompt, keep work 0x407B update.
    # Recall follower into its ball (matching BB2 a/0/5/6[1231] @ 0x040A), then heal.
    data[0x11E:0x128] = struct.pack("<HHHHH", 0x0009, 0x5004, 0x0028, 0x5004, 1)
    jump(0x128, 0x144)  # Go straight to the machine, party recovery and visit record.
    jump(0x152, 0x166)  # Skip hand-back and keep the one-time Pokérus check.
    struct.pack_into("<Hi", data, 0x1A5, 0x04, 0x290 - 0x1AB)  # Call farewell without the bow.
    jump(0x1AB, 0x1B5)
    # Both Pokérus (0x19F -> 0x1B5) and normal farewell (0x1AB -> 0x1B5) restore work 0x5004.
    data[0x1B5:0x1B9] = struct.pack("<HH", 0x000A, 0x5004)
    jump(0x1B9, 0x1C1)
    return bytes(data)


def looker_visit_script(script: bytes) -> bytes:
    """Looker's visit always walks Hilbert down from his bedroom. Celebi drops him outside instead, and from
    the front door those steps leave him stuck outside the room, so give that entrance its own route."""
    walk = 0x049F  # ActorCommandExec: player, relative offset of the steps
    stairs = bytes.fromhex("0d000300 0f000100 fe000000")
    if script[walk:walk + 4] != bytes.fromhex("6400ff00") or len(script) % 4:
        raise ValueError("Unexpected Looker visit script")
    steps = walk + 8 + struct.unpack_from("<i", script, walk + 4)[0]
    if script[steps:steps + len(stairs)] != stairs:
        raise ValueError("Unexpected steps in Looker's visit")
    # Up 1, left 2, up 4, face right: the tile beside Mom where the stairs route ends.
    door = struct.pack("<10H", 0x0C, 1, 0x0E, 2, 0x0C, 4, 0x03, 1, 0xFE, 0)
    data = bytearray(script + door)
    routine = len(data)
    data += struct.pack("<3H", 0x68, 0x8000, 0x8001)  # PlayerGetGPosition x, z
    data += struct.pack("<5H", 0x09, 0x8001, 0x08, 10, 0x11) + struct.pack("<H", 1)  # z == 10, the doormat
    data += struct.pack("<HBi", 0x1F, 0xFF, 10)  # otherwise skip the door route
    data += struct.pack("<HHiH", 0x64, 0xFF, len(script) - (len(data) + 8), 0x05)
    data += struct.pack("<HHiH", 0x64, 0xFF, steps - (len(data) + 8), 0x05)
    struct.pack_into("<HiH", data, walk, 0x04, routine - (walk + 6), 0)  # call it; pad with a no-op
    return bytes(data)



def _invert_nclr_for_white_fallback(nclr: bytes) -> bytes:
    """Synthesize a light-mode NCLR palette fallback when White 1 / White 2 ROM is absent."""
    if len(nclr) < 0x2A or nclr[:4] != b"RLCN":
        return nclr
    out = bytearray(nclr)
    for off in range(0x28, min(len(out) - 1, 0x228), 2):
        bgr = struct.unpack_from("<H", out, off)[0]
        r, g, b = bgr & 31, (bgr >> 5) & 31, (bgr >> 10) & 31
        if off == 0x28:
            r, g, b = 31, 31, 31
        else:
            r, g, b = 31 - r, 31 - g, 31 - b
        struct.pack_into("<H", out, off, (b << 10) | (g << 5) | r)
    return bytes(out)


def _make_white_2d_title_fallback(dark_bank: list[bytes]) -> list[bytes]:
    out = list(dark_bank[:15])
    for idx in (2, 4, 8):
        if idx < len(out):
            out[idx] = _invert_nclr_for_white_fallback(out[idx])
    return out


def chapter_title_models() -> list[bytes]:
    from tools.workspace import _find_vanilla_rom
    from tools.unwritten.apply_heartfelt_maps import find_heartfelt_gold_rom

    models = []
    for env, filenames, archive, index, digest in (
        ("HEARTGOLD_ROM", ("Pokémon HeartGold (USA).nds", "heartgold.nds"), "a/0/4/6", 25, "905111c7676cdd8fa783bb060ef8a0d99c530a897862d26ab9661458c3452d20"),
        ("PLATINUM_ROM", ("Pokémon Platinum (Rev 1) (USA).nds", "Pokémon Platinum (Rev 0) (USA).nds",
                          "platinum.nds"), "demo/title/titledemo.narc", 1, "4f4a983ce5a42f6a05445a2085a0f51e087168b2f5d3003007f1637687890df0"),
    ):
        path = _find_vanilla_rom(None, env, filenames)
        if path is None and os.environ.get("PUBLIC_RELEASE") != "1":
            path = find_heartfelt_gold_rom() if env == "HEARTGOLD_ROM" else find_sinnoh_rom()
        if path is None:
            raise FileNotFoundError(f"Set {env} to the local {filenames[0]} for its title model")
        files = ndspy.narc.NARC(read_nds_nitrofs_file(path, archive)).files
        model, animation = files[index:index + 2]
        if hashlib.sha256(model + animation).hexdigest() != digest:
            raise ValueError(f"Unexpected title model or animation in {path.name}")
        models.extend((model, animation))
    return models


def pack_unwritten_dynamic_title_screens(vol2: ndspy.rom.NintendoDSRom, bw1: ndspy.rom.NintendoDSRom) -> dict:
    """Pack the seven title scenes into the native model and background archives."""
    from tools.unwritten.celebi import celebi_idle
    from tools.unwritten.title_backdrops import chapter_banks
    def _load_title2d(rom_path: Path) -> list[bytes]:
        return [bytes(f) for f in ndspy.narc.NARC(read_nds_nitrofs_file(rom_path, "a/0/2/6")).files[:15]]

    # 1. 3D scenes (a/1/5/8): B2 (446..453) & W2 (454..461) already exist in Black 2;
    #    append BW1 Reshiram (a/1/6/0[226..233]) at 600..607 and Zekrom ([234..241]) at 608..615.
    demo3d_v2 = load_narc(vol2, "a/1/5/8")
    demo3d_b1 = load_narc(bw1, "a/1/6/0")
    if len(demo3d_v2) > 600:
        raise ValueError(f"Expected a/1/5/8 <= 600 files before Unwritten title append, got {len(demo3d_v2)}")
    bw1_title_3d = demo3d_b1[226:242]
    if len(bw1_title_3d) != 16:
        raise ValueError(f"Expected 16 BW1 title 3D files at a/1/6/0[226..241], got {len(bw1_title_3d)}")
    demo3d_out = pad_and_extend_narc(demo3d_v2, 600, bw1_title_3d)
    demo3d_out.extend(chapter_title_models())
    demo3d_out.append(celebi_idle())
    demo3d_bytes = save_narc(vol2, "a/1/5/8", demo3d_out)

    # Each scene uses a bank of 15 files. The later chapters inherit the Black 2 sprite layout.
    b2_vanilla_path = find_vanilla_black2()
    if b2_vanilla_path is not None:
        t_b2 = _load_title2d(b2_vanilla_path)
        b2_src = b2_vanilla_path.name
    else:
        t_b2 = load_narc(vol2, "a/0/2/6")[:15]
        b2_src = "unwritten_base_rom"
    t_b1 = load_narc(bw1, "a/0/2/6")[:15]

    w2_path = find_vanilla_white2()
    if w2_path is not None:
        t_w2 = _load_title2d(w2_path)
        w2_src = w2_path.name
    else:
        t_w2 = _make_white_2d_title_fallback(t_b2)
        w2_src = "fallback_light_palette"

    w1_path = find_vanilla_white1()
    if w1_path is not None:
        t_w1 = _load_title2d(w1_path)
        w1_src = w1_path.name
    else:
        t_w1 = _make_white_2d_title_fallback(t_b1)
        w1_src = "fallback_light_palette"

    title2d_out = t_b2 + t_w2 + t_b1 + t_w1 + chapter_banks(t_b2)
    title2d_bytes = save_narc(vol2, "a/0/2/6", title2d_out)
    return {
        "a/1/5/8_total": len(demo3d_out),
        "a/1/5/8_bytes": demo3d_bytes,
        "a/0/2/6_total": len(title2d_out),
        "a/0/2/6_bytes": title2d_bytes,
        "b2_2d_source": b2_src,
        "w2_2d_source": w2_src,
        "w1_2d_source": w1_src,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bw1-rom", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--sinnoh-rom", type=Path, help="Import a local, pinned Platinum Reforged ROM")
    args = parser.parse_args()

    if os.environ.get("PUBLIC_RELEASE") == "1":
        if args.sinnoh_rom or not args.out_dir:
            parser.error("Public builds require a clean, explicit release output directory")
    else:
        args.sinnoh_rom = find_sinnoh_rom(args.sinnoh_rom)
        if not args.sinnoh_rom:
            parser.error(REFORGED_REQUIRED)
    bw1_rom = args.bw1_rom or find_bw1_rom()
    build_unwritten_pak(unwritten_base_rom(), bw1_rom, args.out_dir or ROOT / "build/unwritten",
                   sinnoh_rom=args.sinnoh_rom)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
