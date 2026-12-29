"""Stage Boundless Black 2 ROM-derived constant tables into CIA RomFS.

Extracts AL[4] (0x021FD080..end), optional AL[6] (0x02232080..end for
Boundless Collection r27/r29.1 tables), optional AL[8] (relocated Definitive
Moves v1.1.0.5 TM96-TM199 table, 0x0223FA00..0x0223FCC0+), and optional OST wild species
BGM table (from OV 36 V24/V35 or AL[4] V25) from the user's locally patched
Boundless Black 2 ROM so native C compatibility hooks can read all constant
lookup tables at runtime without committing any ROM-derived data to the
repository.
"""
from __future__ import annotations

import hashlib
import struct
import zlib
from pathlib import Path

AL4_EXPECTED_ADDR = 0x021FD080
AL6_EXPECTED_ADDR = 0x02232080
AL8_ADDR_MIN = 0x02230000
AL8_ADDR_MAX = 0x02260000
MAGIC_AL4 = b"BB2AL4\0\0"
MAGIC_AL6 = b"BB2AL6\0\0"
MAGIC_AL8 = b"BB2AL8\0\0"
MAGIC_OST_WILD = b"BB2OWLD\0"

# OST V25+ / 2026-12-22 (BB2 v1.1.0) wild species BGM table in AL[4]:
# 0x022171F0: bl 0x02221B34 (0x0AF0 0xFCA0)
# 0x02221B76: add r3, pc, #184 (0xA32E); movs r2, #<count> (0x22<N>) -> count=84 in 2026-12-22 OST
# 0x02221C30: <count> entries of {u16 species, u16 bgm} (default encounter effect 0x20)
AL4_OST_V25_HOOK_ADDR = 0x022171F0
AL4_OST_V25_HOOK_BYTES = b"\x0a\xf0\xa0\xfc"
AL4_OST_V25_COUNT_SIG_ADDR = 0x02221B76
AL4_OST_V25_TBL_ADDR = 0x02221C30
AL4_OST_V25_TBL_COUNT = 106

OV36_OST_SIG_OFF = 0x46916
OV36_OST_SIG_BYTES = b"\x12\xa0\x01\x88"  # OST V24: add r0, pc, #72; ldrh r1, [r0]
OV36_OST_TBL_OFF = 0x46960
OV36_OST_TBL_END = 0x46AAC

# OST V35+ compacted wild BGM table in OV 36:
# 0x46960: add r0, pc, #28 (0x46980); ldrh r1, [r0]; cmp r1, #0; beq done
# Entries at 0x46980..0x46A34: u16 (species_11b | (lut_idx_5b << 11)), 0-terminated
# LUT at 0x46A34..0x46AAC: u16 packed (bgm_12b | (flag_4b << 12))
OV36_OST_V35_SIG_OFF = 0x46960
OV36_OST_V35_SIG_BYTES = b"\x07\xa0\x01\x88\x00\x29\x0a\xd0"
OV36_OST_V35_TBL_OFF = 0x46980
OV36_OST_V35_LUT_OFF = 0x46A34


def _decompress_blz(data: bytes) -> bytes:
    if len(data) < 8:
        raise ValueError("BLZ payload too short")
    buffertop_and_bottom, extra_len = struct.unpack_from("<II", data, len(data) - 8)
    header_len = (buffertop_and_bottom >> 24) & 0xFF
    compressed_len = buffertop_and_bottom & 0xFFFFFF
    if compressed_len == 0 or compressed_len > len(data) or header_len < 8 or header_len > compressed_len:
        raise ValueError("invalid BLZ footer bounds")
    prefix_len = len(data) - compressed_len
    out_len = len(data) + extra_len
    out = bytearray(out_len)
    out[:prefix_len] = data[:prefix_len]
    src = len(data) - header_len
    dst = out_len
    while src > prefix_len and dst > prefix_len:
        src -= 1
        flags = data[src]
        for bit in range(8):
            if src <= prefix_len or dst <= prefix_len:
                break
            if not (flags & (0x80 >> bit)):
                src -= 1
                dst -= 1
                out[dst] = data[src]
            else:
                b1 = data[src - 1]
                b2 = data[src - 2]
                src -= 2
                length = ((b1 >> 4) & 0xF) + 3
                disp = (((b1 & 0xF) << 8) | b2) + 3
                for _ in range(length):
                    dst -= 1
                    out[dst] = out[dst + disp]
    return bytes(out)


def _extract_autoloads(rom_bytes: bytes) -> dict[int, tuple[int, bytes]]:
    arm9_off, _entry, arm9_ram, arm9_size = struct.unpack_from("<IIII", rom_bytes, 0x20)
    arm9 = rom_bytes[arm9_off : arm9_off + arm9_size]
    mp_pos = arm9.find(b"\x21\x06\xc0\xde")
    if mp_pos < 0x1C:
        raise ValueError("Could not locate Nitro moduleParams in patched ARM9")
    al_start, al_end, al_data_start = struct.unpack_from("<III", arm9, mp_pos - 0x1C)
    off_list = al_start - arm9_ram
    off_end = al_end - arm9_ram
    stride = 16 if ((off_end - off_list) % 16 == 0 and (off_end - off_list) > 0) else 12
    cur_off = al_data_start - arm9_ram
    segments: dict[int, tuple[int, bytes]] = {}
    idx = 0
    for pos in range(off_list, off_end, stride):
        if stride == 16:
            addr, size, _init, _bss = struct.unpack_from("<IIII", arm9, pos)
        else:
            addr, size, _bss = struct.unpack_from("<III", arm9, pos)
        segments[idx] = (addr, arm9[cur_off : cur_off + size])
        cur_off += size
        idx += 1
    return segments


def _extract_ost_wild_bgm(rom_bytes: bytes) -> tuple[int, bytes] | None:
    fat_off, _fat_size = struct.unpack_from("<II", rom_bytes, 0x48)
    y9_off, y9_size = struct.unpack_from("<II", rom_bytes, 0x50)
    for pos in range(y9_off, y9_off + y9_size, 32):
        ov_id, _ram_addr, _ram_size, _bss, _sinit, _sinit_end, file_id, flags = struct.unpack_from(
            "<IIIIIIII", rom_bytes, pos
        )
        if ov_id != 36:
            continue
        f_start, f_end = struct.unpack_from("<II", rom_bytes, fat_off + file_id * 8)
        raw = rom_bytes[f_start:f_end]
        if (flags >> 24) & 1:
            raw = _decompress_blz(raw)
        if len(raw) < OV36_OST_TBL_END:
            return None
        entries = bytearray()
        count = 0
        if raw[OV36_OST_SIG_OFF : OV36_OST_SIG_OFF + 4] == OV36_OST_SIG_BYTES:
            for off in range(OV36_OST_TBL_OFF, OV36_OST_TBL_END, 4):
                species, packed = struct.unpack_from("<HH", raw, off)
                if species == 0:
                    break
                entries += struct.pack("<HH", species, packed)
                count += 1
        elif raw[OV36_OST_V35_SIG_OFF : OV36_OST_V35_SIG_OFF + len(OV36_OST_V35_SIG_BYTES)] == OV36_OST_V35_SIG_BYTES:
            for off in range(OV36_OST_V35_TBL_OFF, OV36_OST_V35_LUT_OFF, 2):
                val, = struct.unpack_from("<H", raw, off)
                if val == 0:
                    break
                species = val & 0x7FF
                lut_idx = val >> 11
                lut_pos = OV36_OST_V35_LUT_OFF + lut_idx * 2
                if lut_pos + 2 > len(raw):
                    break
                packed, = struct.unpack_from("<H", raw, lut_pos)
                entries += struct.pack("<HH", species, packed)
                count += 1
        else:
            return None
        return (count, bytes(entries)) if count > 0 else None
    return None


def _extract_ost_wild_bgm_al4(al4_addr: int, al4: bytes) -> tuple[int, bytes] | None:
    hook_off = AL4_OST_V25_HOOK_ADDR - al4_addr
    tbl_off = AL4_OST_V25_TBL_ADDR - al4_addr
    if hook_off < 0 or tbl_off < 0 or hook_off + len(AL4_OST_V25_HOOK_BYTES) > len(al4):
        return None
    if al4[hook_off : hook_off + len(AL4_OST_V25_HOOK_BYTES)] != AL4_OST_V25_HOOK_BYTES:
        return None
    tbl_count = AL4_OST_V25_TBL_COUNT
    sig_off = AL4_OST_V25_COUNT_SIG_ADDR - al4_addr
    if 0 <= sig_off and sig_off + 4 <= len(al4):
        if al4[sig_off : sig_off + 2] == b"\x2e\xa3" and al4[sig_off + 3] == 0x22:
            tbl_count = al4[sig_off + 2]
    tbl_end = tbl_off + tbl_count * 4
    if tbl_end > len(al4):
        return None
    entries = bytearray()
    count = 0
    for off in range(tbl_off, tbl_end, 4):
        species, bgm = struct.unpack_from("<HH", al4, off)
        if species == 0:
            break
        entries += struct.pack("<HH", species, bgm & 0x0FFF)
        count += 1
    # OST 2026-12-28+ appends a 4-entry overflow table at 0x02221BA0 dispatched by
    # `add r3, pc, #16; movs r2, #N` (0xA304 0x22<N>) at 0x02221B8C.
    ext_sig_off = 0x02221B8C - al4_addr
    ext_tbl_off = 0x02221BA0 - al4_addr
    if 0 <= ext_sig_off and ext_sig_off + 4 <= len(al4):
        if al4[ext_sig_off : ext_sig_off + 2] == b"\x04\xa3" and al4[ext_sig_off + 3] == 0x22:
            ext_count = al4[ext_sig_off + 2]
            if ext_tbl_off + ext_count * 4 <= len(al4):
                for off in range(ext_tbl_off, ext_tbl_off + ext_count * 4, 4):
                    species, bgm = struct.unpack_from("<HH", al4, off)
                    if species == 0:
                        break
                    entries += struct.pack("<HH", species, bgm & 0x0FFF)
                    count += 1
    return (count, bytes(entries)) if count > 0 else None


def stage_extra_romfs(patched_rom_bytes: bytes, romfs_dir: Path) -> dict:
    segments = _extract_autoloads(patched_rom_bytes)
    if 4 not in segments:
        raise ValueError("Patched ROM does not contain autoload AL[4]")
    al4_addr, al4 = segments[4]
    if al4_addr != AL4_EXPECTED_ADDR:
        raise ValueError(f"Unexpected AL[4] load address 0x{al4_addr:08x} != 0x{AL4_EXPECTED_ADDR:08x}")

    staged: dict = {}

    crc4 = zlib.crc32(al4) & 0xFFFFFFFF
    hdr4 = struct.pack("<8sIII", MAGIC_AL4, al4_addr, len(al4), crc4)
    (romfs_dir / "boundless_al4.bin").write_bytes(hdr4 + al4)
    staged["boundless_al4.bin"] = {
        "base_addr": f"0x{al4_addr:08x}",
        "payload_size": len(al4),
        "crc32": f"0x{crc4:08x}",
        "sha256": hashlib.sha256(hdr4 + al4).hexdigest(),
    }

    if 6 in segments:
        al6_addr, al6 = segments[6]
        if al6_addr == AL6_EXPECTED_ADDR and len(al6) > 0:
            crc6 = zlib.crc32(al6) & 0xFFFFFFFF
            hdr6 = struct.pack("<8sIII", MAGIC_AL6, al6_addr, len(al6), crc6)
            (romfs_dir / "boundless_al6.bin").write_bytes(hdr6 + al6)
            staged["boundless_al6.bin"] = {
                "base_addr": f"0x{al6_addr:08x}",
                "payload_size": len(al6),
                "crc32": f"0x{crc6:08x}",
                "sha256": hashlib.sha256(hdr6 + al6).hexdigest(),
            }

    if 8 in segments:
        al8_addr, al8 = segments[8]
        if AL8_ADDR_MIN <= al8_addr < AL8_ADDR_MAX and len(al8) > 0:
            crc8 = zlib.crc32(al8) & 0xFFFFFFFF
            hdr8 = struct.pack("<8sIII", MAGIC_AL8, al8_addr, len(al8), crc8)
            (romfs_dir / "boundless_al8.bin").write_bytes(hdr8 + al8)
            staged["boundless_al8.bin"] = {
                "base_addr": f"0x{al8_addr:08x}",
                "payload_size": len(al8),
                "crc32": f"0x{crc8:08x}",
                "sha256": hashlib.sha256(hdr8 + al8).hexdigest(),
            }

    wild = _extract_ost_wild_bgm(patched_rom_bytes)
    if wild is None:
        wild = _extract_ost_wild_bgm_al4(al4_addr, al4)
    if wild is not None:
        w_count, w_bytes = wild
        crcw = zlib.crc32(w_bytes) & 0xFFFFFFFF
        hdrw = struct.pack("<8sII", MAGIC_OST_WILD, w_count, crcw)
        (romfs_dir / "boundless_ost_wild.bin").write_bytes(hdrw + w_bytes)
        staged["boundless_ost_wild.bin"] = {
            "entry_count": w_count,
            "payload_size": len(w_bytes),
            "crc32": f"0x{crcw:08x}",
            "sha256": hashlib.sha256(hdrw + w_bytes).hexdigest(),
        }

    mega_src = Path(__file__).resolve().parents[1] / "assets" / "mega_anim.bin"
    if mega_src.is_file():
        mega_bytes = mega_src.read_bytes()
        (romfs_dir / "mega_anim.bin").write_bytes(mega_bytes)
        staged["mega_anim.bin"] = {
            "payload_size": len(mega_bytes),
            "sha256": hashlib.sha256(mega_bytes).hexdigest(),
        }

    return staged
