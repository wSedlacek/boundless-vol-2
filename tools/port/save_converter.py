#!/usr/bin/env python3
"""Cross-version BW2 & Boundless Black 2 save verifier and converter.

Converts cleanly between:
  - `vanilla-512k` (512 KiB stock Black 2 / White 2 raw .sav, cartridge or legacy-native)
  - `boundless-1m` (1 MiB Boundless Black 2 NDS / 3DS `save.sav`, 90 blocks + B2DEXEXT)
  - `dsv-512k`     (DeSmuME 512 KiB .dsv with 122-byte `|-DESMUME SAVE-|` footer)
  - `dsv-1m`       (DeSmuME 1 MiB .dsv with 122-byte `|-DESMUME SAVE-|` footer)

Also supports Boundless v1.0.10 -> v1.1.0 migration (`--from-v1010`), cleaning up
the v1.0.10 TM120..TM125 slot layout shift while preserving all party/box/dex data
and recomputing every CRC16 and `B2DEX-native-v2` / `B2DEXEXT` SHA-256 checksum.

Usage:
  python3 tools/port/save_converter.py detect path/to/save.sav
  python3 tools/port/save_converter.py verify path/to/save.sav [--json]
  python3 tools/port/save_converter.py convert input.sav output.sav --to boundless-1m [--from-v1010]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = ROOT / "tools"
PORT_TOOLS_DIR = TOOLS_DIR / "port"
for _p in (str(ROOT), str(TOOLS_DIR), str(PORT_TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import save_factory  # noqa: E402
import save_image  # noqa: E402

DESMUME_FOOTER_SIZE = 122
DESMUME_FOOTER_MAGIC = b"|-DESMUME SAVE-|"

# Matches compat/boundless-b2/src/bb2_ext_save.c
BB2_DEXEXT_SCHEMA_UUID = bytes(
    [
        0x93, 0x31, 0xC9, 0xA0, 0xCD, 0xB7, 0x46, 0x25,
        0x90, 0x48, 0xC4, 0x8A, 0x27, 0x6C, 0xE1, 0xAF,
    ]
)
BB2_DEXEXT_MIN_PAYLOAD = 0x44E0
BB2_DEXEXT_MAX_PAYLOAD = 0x5658
BB2_DEXEXT_PAGE_SIZE = 0x1000
BB2_DEXEXT_SLOT_SIZE = 0x20000
BB2_DEXNAV_MAGIC = b"B2DEXNAV"
BB2_DEXNAV_COMMIT = b"B2NAV-COMMIT-v1!"
BB2_DEXNAV_SLOTS = (0xC0000, 0xC1000)
BB2_DEXNAV_HEADER_SIZE = 0x40
BB2_DEXNAV_PAYLOAD_SIZE = 0x0FA0
BB2_DEXNAV_COMMIT_OFFSET = 0x0FF0

STOCK_DEX_OFFSET = 0x21400
STOCK_DEX_SIZE = 0x04DC

FORMAT_ALIASES = {
    "boundless-1m": "boundless-1m",
    "boundless": "boundless-1m",
    "1m": "boundless-1m",
    "nds-1m": "boundless-1m",
    "3ds": "boundless-1m",
    "vanilla-512k": "vanilla-512k",
    "vanilla": "vanilla-512k",
    "base": "vanilla-512k",
    "512k": "vanilla-512k",
    "nds-512k": "vanilla-512k",
    "dsv-1m": "dsv-1m",
    "dsv-boundless": "dsv-1m",
    "dsv-512k": "dsv-512k",
    "dsv-vanilla": "dsv-512k",
}


def strip_dsv_footer(data: bytes) -> tuple[bytes, bool]:
    """Strip a 122-byte DeSmuME `.dsv` footer if present."""
    if len(data) >= DESMUME_FOOTER_SIZE and data.endswith(DESMUME_FOOTER_MAGIC):
        return data[:-DESMUME_FOOTER_SIZE], True
    return data, False


def build_dsv_footer(raw_size: int) -> bytes:
    """Build a standard 122-byte DeSmuME `.dsv` footer for `raw_size` bytes."""
    # Standard DeSmuME footer layout:
    #   "|--Snip--|" cookie + version + raw_size + type + size_bits + magic
    footer = bytearray(DESMUME_FOOTER_SIZE)
    prefix = b"|<--Snip above here to create a raw sav by excluding this DeSmuME savedata footer:"
    footer[: len(prefix)] = prefix
    # Pack size metadata in the trailing bytes before the 16-byte magic
    # (DeSmuME reads raw_size at -24 and magic at -16)
    struct.pack_into("<I", footer, DESMUME_FOOTER_SIZE - 28, raw_size)
    struct.pack_into("<I", footer, DESMUME_FOOTER_SIZE - 24, raw_size)
    struct.pack_into("<I", footer, DESMUME_FOOTER_SIZE - 20, 0)
    footer[DESMUME_FOOTER_SIZE - 16 :] = DESMUME_FOOTER_MAGIC
    return bytes(footer)


def _is_all_byte(data: bytes | bytearray | memoryview, val: int) -> bool:
    return all(b == val for b in data)


def _inspect_bb2_bank(buf: bytes, base: int) -> dict[str, Any]:
    save_count, total_size, magic, _, footer_crc = struct.unpack_from(
        "<IIIHH", buf, base + save_factory.BB2_FOOTER_OFFSET
    )
    info: dict[str, Any] = {
        "offset": base,
        "save_count": save_count,
        "valid": False,
        "bad_blocks": [],
        "main_save_sha256": None,
    }
    if total_size != save_factory.BB2_TOTAL_SIZE or magic != save_factory.BB2_MAGIC:
        info["error"] = (
            f"invalid footer (total_size=0x{total_size:x}, magic=0x{magic:08x})"
        )
        return info

    crc_table = buf[
        base + save_factory.BB2_CRCS_OFFSET : base
        + save_factory.BB2_CRCS_OFFSET
        + save_factory.BB2_BLOCK_COUNT * 2
    ]
    calc_footer_crc = save_image.crc(crc_table)
    if footer_crc != calc_footer_crc:
        info["error"] = (
            f"footer CRC mismatch (stored=0x{footer_crc:04x}, calc=0x{calc_footer_crc:04x})"
        )
        return info

    sha = hashlib.sha256()
    sha.update(save_factory.BB2_DEX_NATIVE_V2)
    for i, (off, sz) in enumerate(save_factory.BB2_BLOCKS):
        start = base + off
        block = buf[start : start + sz]
        calc = save_image.crc(block)
        stored_blk = struct.unpack_from("<H", buf, start + sz + 2)[0]
        stored_tbl = struct.unpack_from("<H", crc_table, i * 2)[0]
        if calc != stored_blk or calc != stored_tbl:
            info["bad_blocks"].append(i)
        sha.update(struct.pack("<II", i, sz))
        sha.update(block)

    sha.update(
        buf[base + save_factory.BB2_CRCS_OFFSET : base + save_factory.BB2_CRCS_OFFSET + 0xC4]
    )
    info["main_save_sha256"] = sha.hexdigest()
    info["valid"] = len(info["bad_blocks"]) == 0
    if not info["valid"]:
        info["error"] = f"{len(info['bad_blocks'])} bad block CRC(s)"
    return info


def _inspect_dexext_slot(
    buf: bytes,
    slot_idx: int,
    bank_shas: dict[int, str],
) -> dict[str, Any]:
    base = save_factory.BB2_DEXEXT_SLOTS[slot_idx]
    slot = buf[base : base + BB2_DEXEXT_SLOT_SIZE]
    info: dict[str, Any] = {
        "slot": slot_idx,
        "offset": base,
        "state": "erased" if _is_all_byte(slot, 0xFF) else "invalid",
        "valid": False,
    }
    if info["state"] == "erased":
        return info

    commit = slot[save_factory.BB2_DEXEXT_COMMIT_OFFSET : save_factory.BB2_DEXEXT_COMMIT_OFFSET + 16]
    if commit != save_factory.BB2_DEXEXT_COMMIT:
        info["error"] = "missing B2DEX-COMMIT-v1! trailer"
        return info

    hdr = slot[: save_factory.BB2_DEXEXT_HEADER_SIZE]
    (
        magic,
        version,
        header_size,
        payload_size,
        page_size,
        save_count,
        reserved,
        ext_generation,
    ) = struct.unpack_from("<8sHHIIIIQ", hdr, 0)
    schema_uuid = hdr[0x24:0x34]
    main_sha = hdr[0x34:0x54]
    slot_sha = hdr[0x54:0x74]
    padding = hdr[0x74:0x80]

    info.update(
        {
            "version": version,
            "payload_size": payload_size,
            "save_count": save_count,
            "ext_generation": ext_generation,
            "main_save_sha256": main_sha.hex(),
        }
    )

    if magic != save_factory.BB2_DEXEXT_MAGIC:
        info["error"] = f"bad magic {magic!r}"
        return info
    if (
        version != 1
        or header_size != save_factory.BB2_DEXEXT_HEADER_SIZE
        or not (BB2_DEXEXT_MIN_PAYLOAD <= payload_size <= BB2_DEXEXT_MAX_PAYLOAD)
        or page_size != BB2_DEXEXT_PAGE_SIZE
        or reserved != 0
        or schema_uuid != BB2_DEXEXT_SCHEMA_UUID
        or any(b != 0 for b in padding)
    ):
        info["error"] = "header field invariant failed"
        return info

    # Verify slot SHA-256 over (header with slot_sha zeroed || payload)
    hdr_zero = bytearray(hdr)
    hdr_zero[0x54:0x74] = bytes(32)
    payload = slot[
        save_factory.BB2_DEXEXT_HEADER_SIZE : save_factory.BB2_DEXEXT_HEADER_SIZE + payload_size
    ]
    calc_slot_sha = hashlib.sha256(bytes(hdr_zero) + payload).digest()
    if calc_slot_sha != slot_sha:
        info["error"] = "slot_sha256 mismatch"
        return info

    # Tail [0x80 + payload_size .. 0x1FFF0) must be all 0xFF
    tail = slot[
        save_factory.BB2_DEXEXT_HEADER_SIZE + payload_size : save_factory.BB2_DEXEXT_COMMIT_OFFSET
    ]
    if not _is_all_byte(tail, 0xFF):
        info["error"] = "non-0xFF byte in B2DEXEXT tail padding"
        return info

    expected_main = bank_shas.get(save_count)
    info["matches_bank"] = expected_main == main_sha.hex()
    if not info["matches_bank"]:
        info["error"] = f"main_save_sha256 does not match any valid bank for save_count={save_count}"
        return info

    info["state"] = "valid"
    info["valid"] = True
    return info


def detect_format(data: bytes) -> dict[str, Any]:
    """Identify save container & inner schema."""
    raw, is_dsv = strip_dsv_footer(data)
    raw_len = len(raw)
    if raw_len == save_factory.SAVE_SIZE_VANILLA:
        if _is_all_byte(raw, 0xFF) or _is_all_byte(raw, 0x00):
            inner = "blank-512k"
        else:
            inner = "vanilla-512k"
    elif raw_len == save_factory.SAVE_SIZE_BOUNDLESS:
        if _is_all_byte(raw, 0xFF) or _is_all_byte(raw, 0x00):
            inner = "blank-1m"
        else:
            inner = "boundless-1m"
    else:
        inner = "unknown"

    fmt = f"dsv-{inner}" if is_dsv else inner
    return {
        "format": fmt,
        "inner_schema": inner,
        "is_dsv": is_dsv,
        "total_bytes": len(data),
        "raw_bytes": raw_len,
    }


def verify_save(data: bytes) -> dict[str, Any]:
    """Deeply verify block CRCs, footer CRCs, and B2DEXEXT SHA-256 integrity."""
    det = detect_format(data)
    raw, _ = strip_dsv_footer(data)
    report: dict[str, Any] = {
        **det,
        "valid": False,
        "active_bank": None,
        "banks": [],
        "dexext_slots": [],
        "warnings": [],
    }

    if det["inner_schema"] in ("blank-512k", "blank-1m"):
        report["valid"] = True
        report["warnings"].append("Save image is blank (new game)")
        return report

    if det["inner_schema"] == "vanilla-512k":
        copies = save_image.inspect(raw)
        report["banks"] = copies
        valid_copies = [c for c in copies if c["layout"] != "invalid"]
        if valid_copies:
            best = max(valid_copies, key=lambda c: c["count"])
            report["valid"] = True
            report["active_bank"] = best["offset"]
            report["active_save_count"] = best["count"]
            if best["layout"] == "legacy-native":
                report["warnings"].append("Legacy native 3DS layout; convert to cartridge/boundless-1m")
        return report

    if det["inner_schema"] == "boundless-1m":
        banks = [
            _inspect_bb2_bank(raw, save_factory.BB2_MAIN_OFFSET),
            _inspect_bb2_bank(raw, save_factory.BB2_BACKUP_OFFSET),
        ]
        report["banks"] = banks
        valid_banks = [b for b in banks if b["valid"]]
        bank_shas = {b["save_count"]: b["main_save_sha256"] for b in valid_banks}
        slots = [
            _inspect_dexext_slot(raw, 0, bank_shas),
            _inspect_dexext_slot(raw, 1, bank_shas),
        ]
        report["dexext_slots"] = slots
        if valid_banks:
            best = max(valid_banks, key=lambda b: b["save_count"])
            report["active_bank"] = best["offset"]
            report["active_save_count"] = best["save_count"]
            valid_slots = [s for s in slots if s["valid"]]
            erased_all = all(s["state"] == "erased" for s in slots)
            if valid_slots:
                report["valid"] = True
            elif erased_all:
                report["valid"] = True
                report["warnings"].append("B2DEXEXT slots are erased (fresh init on next load)")
            else:
                report["valid"] = False
                report["warnings"].append("B2DEXEXT present but failed SHA-256 / header verification")
        return report

    report["warnings"].append(f"Unsupported raw save size {len(raw)} bytes")
    return report


def _build_initial_dexext_payload(main_bank: bytes) -> bytes:
    """Build a valid 0x44E0-byte B2DEXEXT virtual payload synced from stock Pokédex."""
    payload = bytearray(BB2_DEXEXT_MIN_PAYLOAD)
    # 0x2000..0x4000: display form table defaults to 0xFF (matches map_virtual_byte)
    payload[0x2000:0x4000] = b"\xFF" * 0x2000

    stock_dex = main_bank[STOCK_DEX_OFFSET : STOCK_DEX_OFFSET + STOCK_DEX_SIZE]
    if len(stock_dex) == STOCK_DEX_SIZE:
        # 1. Copy 9 species bitfields for stock species 1..649
        #    Stock stores species sp at bit (sp-1); B2DEXEXT stores at bit sp
        for sec in range(9):
            src = stock_dex[8 + sec * 0x54 : 8 + (sec + 1) * 0x54]
            dst_base = sec * 0x200
            for sp in range(1, 650):
                sb = sp - 1
                if (src[sb >> 3] >> (sb & 7)) & 1:
                    payload[dst_base + (sp >> 3)] |= 1 << (sp & 7)

        # 2. Copy 7 language bitfields for species 1..493
        stock_langs = stock_dex[0x328:]
        for sp in range(1, 494):
            base_bit = (sp - 1) * 7
            for lang in range(7):
                b = base_bit + lang
                if (b >> 3) < len(stock_langs) and ((stock_langs[b >> 3] >> (b & 7)) & 1):
                    payload[0x1200 + lang * 0x200 + (sp >> 3)] |= 1 << (sp & 7)

        # 3. Copy raw stock dex mirror to virtual offset 0x4000..0x44DC
        payload[0x4000 : 0x4000 + STOCK_DEX_SIZE] = stock_dex

    # 4. form_count = 0 at 0x44DC..0x44E0
    struct.pack_into("<I", payload, 0x44DC, 0)
    return bytes(payload)


def _write_dexext_slot(
    buf: bytearray,
    slot_idx: int,
    *,
    payload: bytes,
    save_count: int,
    main_save_sha256: bytes,
    ext_generation: int = 1,
) -> None:
    base = save_factory.BB2_DEXEXT_SLOTS[slot_idx]
    buf[base : base + BB2_DEXEXT_SLOT_SIZE] = b"\xFF" * BB2_DEXEXT_SLOT_SIZE

    hdr = bytearray(save_factory.BB2_DEXEXT_HEADER_SIZE)
    struct.pack_into(
        "<8sHHIIIIQ",
        hdr,
        0,
        save_factory.BB2_DEXEXT_MAGIC,
        1,
        save_factory.BB2_DEXEXT_HEADER_SIZE,
        len(payload),
        BB2_DEXEXT_PAGE_SIZE,
        save_count,
        0,
        ext_generation,
    )
    hdr[0x24:0x34] = BB2_DEXEXT_SCHEMA_UUID
    hdr[0x34:0x54] = main_save_sha256
    hdr[0x54:0x74] = bytes(32)  # zeroed before hashing
    hdr[0x74:0x80] = bytes(12)  # padding must be 0x00

    slot_sha = hashlib.sha256(bytes(hdr) + payload).digest()
    hdr[0x54:0x74] = slot_sha

    buf[base : base + len(hdr)] = hdr
    buf[base + len(hdr) : base + len(hdr) + len(payload)] = payload
    buf[
        base + save_factory.BB2_DEXEXT_COMMIT_OFFSET : base
        + save_factory.BB2_DEXEXT_COMMIT_OFFSET
        + 16
    ] = save_factory.BB2_DEXEXT_COMMIT


def _vanilla_to_boundless_1m(raw_512k: bytes) -> tuple[bytes, list[str]]:
    """Upgrade a 512 KiB vanilla BW2 save into a verified 1 MiB Boundless save."""
    notes: list[str] = []
    if _is_all_byte(raw_512k, 0xFF) or _is_all_byte(raw_512k, 0x00):
        notes.append("Converted blank 512 KiB image to blank 1 MiB image")
        return b"\xFF" * save_factory.SAVE_SIZE_BOUNDLESS, notes

    copies = save_image.inspect(raw_512k)
    if any(c["layout"] == "legacy-native" for c in copies):
        raw_512k = save_image.convert(raw_512k)
        copies = save_image.inspect(raw_512k)
        notes.append("Normalized legacy-native 512 KiB layout to cartridge layout first")

    valid_copies = [c for c in copies if c["layout"] == "cartridge"]
    if not valid_copies:
        raise ValueError(f"Source 512 KiB save has no valid bank: {copies}")

    out = bytearray(b"\xFF" * save_factory.SAVE_SIZE_BOUNDLESS)
    # Preserve vanilla extra-save regions (0x4C000..0x80000: Hall of Fame, Pokéstar Studios,
    # Battle Videos, Musical, PWT, skins) which sit below B2DEXEXT (0x80000) in 1 MiB layout.
    out[0x4C000:0x80000] = raw_512k[0x4C000:0x80000]
    active_copy = max(valid_copies, key=lambda c: c["count"])
    # Mirror the active (newest) vanilla bank to BOTH Boundless main (0x00000) and
    # backup (0xC5000) banks so both banks have identical save_count and main_save_sha256.
    src_for_target = [
        (save_factory.BB2_MAIN_OFFSET, active_copy),
        (save_factory.BB2_BACKUP_OFFSET, active_copy),
    ]

    bank_shas: dict[int, bytes] = {}
    newest_bank_data: bytes | None = None
    newest_count = -1

    for dst_base, src_copy in src_for_target:
        src_base = src_copy["offset"]
        # Zero the 90-block save region before copying blocks so extra boxes 25..40 & block 89 start clean
        out[dst_base : dst_base + save_factory.BB2_TOTAL_SIZE] = bytes(save_factory.BB2_TOTAL_SIZE)

        # Copy 73 stock blocks (offsets 0..72 match identically between vanilla & BB2!)
        for idx, (off, sz) in enumerate(save_image.BLOCKS):
            bb_off, bb_sz = save_factory.BB2_BLOCKS[idx]
            assert bb_off == off and bb_sz == sz, f"Block {idx} layout mismatch"
            out[dst_base + bb_off : dst_base + bb_off + bb_sz] = raw_512k[
                src_base + off : src_base + off + sz
            ]
            # Preserve block sequence counter (u16 at +sz)
            blk_seq = struct.unpack_from("<H", raw_512k, src_base + off + sz)[0]
            struct.pack_into("<H", out, dst_base + bb_off + bb_sz, blk_seq)

        # Initialize extra blocks 73..89 sequence counters to match block 0
        blk0_seq = struct.unpack_from("<H", raw_512k, src_base + save_image.BLOCKS[0][1])[0]
        for idx in range(len(save_image.BLOCKS), save_factory.BB2_BLOCK_COUNT):
            bb_off, bb_sz = save_factory.BB2_BLOCKS[idx]
            struct.pack_into("<H", out, dst_base + bb_off + bb_sz, blk0_seq)

        # Write Boundless footer (count, total_size=0x362C4, magic=0x31053527)
        scount = src_copy["count"]
        struct.pack_into(
            "<IIIH",
            out,
            dst_base + save_factory.BB2_FOOTER_OFFSET,
            scount,
            save_factory.BB2_TOTAL_SIZE,
            save_factory.BB2_MAGIC,
            0,
        )
        sc, main_sha = save_factory._compute_bb2_main_sha256(out, dst_base)
        bank_shas[sc] = main_sha
        if sc >= newest_count:
            newest_count = sc
            newest_bank_data = bytes(out[dst_base : dst_base + save_factory.BB2_TOTAL_SIZE])

    assert newest_bank_data is not None
    payload = _build_initial_dexext_payload(newest_bank_data)
    _write_dexext_slot(
        out,
        0,
        payload=payload,
        save_count=newest_count,
        main_save_sha256=bank_shas[newest_count],
        ext_generation=1,
    )
    notes.append(
        f"Converted 512 KiB vanilla BW2 -> 1 MiB bw2-boundless-1m (save_count={newest_count}, initialized B2DEXEXT slot 0)"
    )
    return bytes(out), notes


def _boundless_1m_to_vanilla(raw_1m: bytes) -> tuple[bytes, list[str]]:
    """Downgrade a 1 MiB Boundless save to a 512 KiB vanilla BW2 save."""
    notes: list[str] = []
    if _is_all_byte(raw_1m, 0xFF) or _is_all_byte(raw_1m, 0x00):
        notes.append("Converted blank 1 MiB image to blank 512 KiB image")
        return b"\xFF" * save_factory.SAVE_SIZE_VANILLA, notes

    b0 = _inspect_bb2_bank(raw_1m, save_factory.BB2_MAIN_OFFSET)
    b1 = _inspect_bb2_bank(raw_1m, save_factory.BB2_BACKUP_OFFSET)
    valid_banks = [b for b in (b0, b1) if b["valid"]]
    if not valid_banks:
        raise ValueError(f"Source 1 MiB save has no valid Boundless bank: {[b0, b1]}")

    active = max(valid_banks, key=lambda b: b["save_count"])
    out = bytearray(b"\xFF" * save_factory.SAVE_SIZE_VANILLA)

    # Check for Boundless-only species/moves/items in active bank party & bag and warn
    party_off = active["offset"] + save_factory.BB2_BLOCKS[save_factory.BLK_PARTY][0]
    pcount = min(6, raw_1m[party_off + 4])
    tmp_buf = bytearray(raw_1m)
    for slot in range(pcount):
        mon_off = party_off + 8 + slot * 220
        _, blks = save_factory._pk5_decrypt_blocks(tmp_buf, mon_off)
        sp = struct.unpack_from("<H", blks["A"], 0)[0]
        if sp > 649:
            notes.append(f"WARNING: party[{slot}] has Boundless-only species ID {sp} (>649); vanilla BW2 will not recognize it")
        for m_i in range(4):
            mid = struct.unpack_from("<H", blks["B"], m_i * 2)[0]
            if mid > 559:
                notes.append(f"WARNING: party[{slot}] move[{m_i}] has Boundless-only move ID {mid} (>559)")

    pairs = [
        (0, b0 if b0["valid"] else active),
        (save_image.COPY_BYTES, b1 if b1["valid"] else active),
    ]
    for dst_base, src_bank in pairs:
        src_base = src_bank["offset"]
        out[dst_base : dst_base + save_image.SAVE_BYTES] = bytes(save_image.SAVE_BYTES)
        for idx, (off, sz) in enumerate(save_image.BLOCKS):
            out[dst_base + off : dst_base + off + sz] = raw_1m[src_base + off : src_base + off + sz]
            blk_seq = struct.unpack_from("<H", raw_1m, src_base + off + sz)[0]
            csum = save_image.crc(out[dst_base + off : dst_base + off + sz])
            struct.pack_into("<HH", out, dst_base + off + sz, blk_seq, csum)
            struct.pack_into("<H", out, dst_base + save_image.CRC_OFFSET + idx * 2, csum)
        table = out[
            dst_base + save_image.CRC_OFFSET : dst_base
            + save_image.CRC_OFFSET
            + save_image.CRC_BYTES
        ]
        footer_crc = save_image.crc(table)
        struct.pack_into(
            "<IIIHH",
            out,
            dst_base + save_image.SAVE_BYTES - 16,
            src_bank["save_count"],
            save_image.SAVE_BYTES,
            save_image.MAGIC,
            0,
            footer_crc,
        )

    notes.append(
        f"Converted 1 MiB bw2-boundless-1m -> 512 KiB vanilla BW2 (save_count={active['save_count']})"
    )
    return bytes(out), notes


def _migrate_v1010_to_v110(raw_1m: bytes) -> tuple[bytes, list[str]]:
    """Apply Boundless v1.0.10 -> v1.1.0 migration on a 1 MiB save.

    In v1.0.10, TM120..TM125 overlapped unused item IDs shifted in v1.1.0's
    extended TM/HM table. Strip stale stock-pocket TM item IDs >= 639 from
    the stock TM pocket so v1.1.0's virtual TM/HM pocket (`TMHM` TLV) stays
    clean, then reseal both banks and B2DEXEXT slots.
    """
    buf = bytearray(raw_1m)
    notes: list[str] = []
    cleaned = 0
    for base in (save_factory.BB2_MAIN_OFFSET, save_factory.BB2_BACKUP_OFFSET):
        _, tsz, mag = struct.unpack_from("<III", buf, base + save_factory.BB2_FOOTER_OFFSET)
        if tsz != save_factory.BB2_TOTAL_SIZE or mag != save_factory.BB2_MAGIC:
            continue
        bag_off = base + save_factory.BB2_BLOCKS[save_factory.BLK_BAG][0]
        tm_off, tm_cap = save_factory.BAG_POCKETS["tms"]
        # Compact valid stock TMs/HMs (328..427, 618..620) and drop extended IDs >= 639
        kept: list[tuple[int, int]] = []
        for i in range(tm_cap):
            iid, qty = struct.unpack_from("<HH", buf, bag_off + tm_off + i * 4)
            if iid == 0:
                continue
            if iid >= 639:
                cleaned += 1
                continue
            kept.append((iid, qty))
        for i in range(tm_cap):
            iid, qty = kept[i] if i < len(kept) else (0, 0)
            struct.pack_into("<HH", buf, bag_off + tm_off + i * 4, iid, qty)
    seal = save_factory._reseal_boundless_1m(buf)
    notes.append(
        f"Applied Boundless v1.0.10 -> v1.1.0 migration (cleaned {cleaned} legacy TM entries, "
        f"resealed {seal['banks_sealed']} bank(s) and {seal['dexext_slots_resigned']} B2DEXEXT slot(s))"
    )
    return bytes(buf), notes


def convert_save(
    data: bytes,
    target_format: str,
    *,
    from_v1010: bool = False,
) -> tuple[bytes, dict[str, Any]]:
    """Convert any supported BW2/Boundless save to `target_format` and verify the result."""
    key = target_format.strip().lower()
    if key not in FORMAT_ALIASES:
        raise ValueError(
            f"Unknown target format {target_format!r}; expected one of {sorted(set(FORMAT_ALIASES.values()))}"
        )
    canonical = FORMAT_ALIASES[key]
    want_dsv = canonical.startswith("dsv-")
    want_inner = "boundless-1m" if canonical.endswith("1m") else "vanilla-512k"

    det = detect_format(data)
    raw, _ = strip_dsv_footer(data)
    notes: list[str] = []

    if det["inner_schema"] == "unknown":
        raise ValueError(f"Unsupported input save size: {len(raw)} bytes (total {len(data)})")

    if det["inner_schema"] in ("vanilla-512k", "blank-512k"):
        if want_inner == "boundless-1m":
            out_raw, conv_notes = _vanilla_to_boundless_1m(raw)
            notes.extend(conv_notes)
        else:
            if det["inner_schema"] == "vanilla-512k":
                copies = save_image.inspect(raw)
                if any(c["layout"] == "legacy-native" for c in copies):
                    out_raw = save_image.convert(raw)
                    notes.append("Converted legacy-native 512 KiB save to cartridge layout")
                else:
                    out_raw = raw
            else:
                out_raw = raw
    else:
        # boundless-1m or blank-1m
        cur_1m = raw
        if from_v1010 and det["inner_schema"] == "boundless-1m":
            cur_1m, mig_notes = _migrate_v1010_to_v110(cur_1m)
            notes.extend(mig_notes)
        if want_inner == "vanilla-512k":
            out_raw, conv_notes = _boundless_1m_to_vanilla(cur_1m)
            notes.extend(conv_notes)
        else:
            out_raw = cur_1m

    out_bytes = out_raw + build_dsv_footer(len(out_raw)) if want_dsv else out_raw
    verification = verify_save(out_bytes)
    if not verification["valid"]:
        raise ValueError(f"Converted save failed verification: {verification}")

    report = {
        "source_format": det["format"],
        "target_format": canonical,
        "output_bytes": len(out_bytes),
        "sha256": hashlib.sha256(out_bytes).hexdigest(),
        "notes": notes,
        "verification": verification,
    }
    return out_bytes, report


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_det = sub.add_parser("detect", help="Detect save format (vanilla-512k, boundless-1m, dsv)")
    p_det.add_argument("input", type=Path)

    p_ver = sub.add_parser("verify", help="Verify all block CRCs, footer CRCs, and B2DEXEXT SHA-256")
    p_ver.add_argument("input", type=Path)
    p_ver.add_argument("--json", action="store_true", help="Emit JSON output")

    p_conv = sub.add_parser("convert", help="Convert save between formats / versions")
    p_conv.add_argument("input", type=Path)
    p_conv.add_argument("output", type=Path)
    p_conv.add_argument(
        "--to",
        required=True,
        choices=sorted(FORMAT_ALIASES.keys()),
        help="Target format (boundless-1m, vanilla-512k, dsv-1m, dsv-512k, 3ds)",
    )
    p_conv.add_argument(
        "--from-v1010",
        action="store_true",
        help="Apply Boundless v1.0.10 -> v1.1.0 TM pocket migration",
    )
    p_conv.add_argument("--json", action="store_true", help="Emit JSON output")

    args = parser.parse_args()
    data = args.input.read_bytes()

    if args.cmd == "detect":
        print(json.dumps(detect_format(data), indent=2))
        return 0

    if args.cmd == "verify":
        rep = verify_save(data)
        if args.json:
            print(json.dumps(rep, indent=2))
        else:
            status = "VALID" if rep["valid"] else "INVALID"
            print(f"{args.input}: {status} ({rep['format']}, {rep['total_bytes']} bytes)")
            if rep.get("active_bank") is not None:
                print(
                    f"  active_bank=0x{rep['active_bank']:x}, save_count={rep.get('active_save_count')}"
                )
            for s in rep.get("dexext_slots", []):
                print(f"  B2DEXEXT[{s['slot']}]: {s['state']}" + (f" ({s['error']})" if s.get("error") else ""))
            for w in rep.get("warnings", []):
                print(f"  warning: {w}")
        return 0 if rep["valid"] else 1

    if args.cmd == "convert":
        out_bytes, rep = convert_save(data, args.to, from_v1010=args.from_v1010)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(out_bytes)
        if args.json:
            print(json.dumps(rep, indent=2))
        else:
            print(
                f"Converted {args.input} ({rep['source_format']}) -> {args.output} "
                f"({rep['target_format']}, {rep['output_bytes']} bytes, sha256={rep['sha256'][:12]})"
            )
            for n in rep["notes"]:
                print(f"  * {n}")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
