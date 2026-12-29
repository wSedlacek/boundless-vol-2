#!/usr/bin/env python3
"""Export all genuine in-game Boundless Black 2 Vol. II B2ST pixel-art Pokémon animations
from build/nds/unwritten_base.nds (a/0/0/4 sub=8) into a single compact binary archive:
  data/guide/rom_ani.bin

Archive format:
  [uint32_le hdrLen][UTF-8 JSON {mkey: [off, len]}][raw concatenated .b2a payloads]

Each .b2a payload (one per Pokémon, covers BOTH Normal + Shiny via 16-color palette swap!):
  [4B magic 'B2A1'][u16 w][u16 h][u16 nf][u16 nseq]
  [48B normal_rgb (16x3)][48B shiny_rgb (16x3)]
  [nseq * 4B: (u16 frameIdx, u16 durationMs)]
  [zlib-deflated XOR-delta 4bpp frames (nf * (w*h//2) bytes)]
"""
from __future__ import annotations

import json
import struct
import sys
import time
import zlib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import ndspy.narc
import ndspy.rom
from tools.guide.build_full_guide import decomp_ds, load_al4_form_sprite_table

ROM_PATH = REPO / 'build' / 'nds' / 'unwritten_base.nds'
OUT_PATH = REPO / 'data' / 'guide' / 'rom_ani.bin'


def _read_pal_rgb(n004: ndspy.narc.NARC, idx: int) -> bytes:
    raw = bytes(n004.files[idx]) if 0 <= idx < len(n004.files) else b''
    if len(raw) < 32:
        return b'\x00' * 48
    nclr = decomp_ds(raw)
    ppos = nclr.find(b'TTLP')
    if ppos < 0 or ppos + 0x18 + 32 > len(nclr):
        return b'\x00' * 48
    pal_raw = nclr[ppos + 0x18:]
    out = bytearray(48)
    for i in range(16):
        c = struct.unpack_from('<H', pal_raw, i * 2)[0]
        out[i * 3] = (c & 31) * 255 // 31
        out[i * 3 + 1] = ((c >> 5) & 31) * 255 // 31
        out[i * 3 + 2] = ((c >> 10) & 31) * 255 // 31
    return bytes(out)


def encode_b2a(n004: ndspy.narc.NARC, bidx: int) -> bytes | None:
    if bidx < 0 or bidx + 19 >= len(n004.files):
        return None
    raw8 = bytes(n004.files[bidx + 8])
    if len(raw8) <= 0x64 or raw8[0x40:0x44] != b'B2ST':
        return None
    w, h = struct.unpack_from('<HH', raw8, 4)
    if w == 0 or h == 0 or w > 256 or h > 256 or (w * h) % 2 != 0:
        return None
    b2 = raw8[0x40:]
    ver, nf = struct.unpack_from('<HH', b2, 4)
    fsz, tot = struct.unpack_from('<II', b2, 8)
    nseq = struct.unpack_from('<I', b2, 0x18)[0]
    expected_fsz = (w * h) // 2
    if nf < 2 or nseq < 2 or fsz < expected_fsz:
        return None
    if 0x20 + (nf + 1) * 4 > len(b2):
        return None
    offs = struct.unpack_from(f'<{nf + 1}I', b2, 0x20)
    seq_off = offs[0]
    seq_end = seq_off + nseq * 4
    if seq_end > len(b2):
        return None

    seq_bytes = bytearray()
    for i in range(nseq):
        fi, dur_ticks = struct.unpack_from('<HH', b2, seq_off + i * 4)
        fi = fi if fi < nf else 0
        dur_ms = max(20, min(5000, round(dur_ticks * 1000 / 60)))
        seq_bytes += struct.pack('<HH', fi, dur_ms)

    # B2ST v6 stores an uncompressed fsz-byte preset dictionary between the sequence table and frame 0,
    # and encodes each frame as raw deflate (-15) against that dictionary.
    zdict = b2[seq_end:offs[1]] if (ver == 6 and offs[1] > seq_end) else b''

    prev = bytearray(expected_fsz)
    deltas = bytearray()
    for fi in range(nf):
        s0 = offs[1 + fi]
        s1 = offs[2 + fi] if (fi + 1 < nf) else tot
        if s0 >= len(b2) or s1 <= s0:
            return None
        chunk = b2[s0:min(s1, len(b2))]
        if ver == 6:
            try:
                dec = zlib.decompressobj(-15, zdict=zdict) if zdict else zlib.decompressobj(-15)
                cur = dec.decompress(chunk) + dec.flush()
            except zlib.error:
                return None
            if len(cur) < expected_fsz:
                return None
        else:
            cur = decomp_ds(chunk)
            if len(cur) < expected_fsz:
                cur = cur + b'\x00' * (expected_fsz - len(cur))
        for j in range(expected_fsz):
            deltas.append(cur[j] ^ prev[j])
        prev = cur

    pal_n = _read_pal_rgb(n004, bidx + 18)
    pal_s = _read_pal_rgb(n004, bidx + 19)
    if pal_s == b'\x00' * 48:
        pal_s = pal_n

    comp = zlib.compress(bytes(deltas), 9)
    hdr = struct.pack('<4sHHHH', b'B2A1', w, h, nf, nseq)
    return hdr + pal_n + pal_s + bytes(seq_bytes) + comp


def main() -> None:
    t0 = time.time()
    rom_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROM_PATH
    print(f'[rom_ani] Reading {rom_path}...')
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    n004 = ndspy.narc.NARC(rom.getFileByName('a/0/0/4'))
    al4 = load_al4_form_sprite_table(rom.arm9)

    targets: dict[str, int] = {}
    # Gen 6-9 base species (rom_species 710..1085)
    for rom_species in range(710, 1086):
        bidx = 15065 + (rom_species - 710) * 20
        if bidx + 19 < len(n004.files):
            targets[f'{rom_species}_f0'] = bidx
    # All 307 AL[4] Mega / Regional / Alt forms
    for (rom_species, fm), bidx in sorted(al4.items()):
        targets[f'{rom_species}_f{fm}'] = bidx

    index: dict[str, list[int]] = {}
    blobs: list[bytes] = []
    offset = 0
    for mkey, bidx in sorted(targets.items()):
        blob = encode_b2a(n004, bidx)
        if not blob:
            continue
        index[mkey] = [offset, len(blob)]
        blobs.append(blob)
        offset += len(blob)

    hdr = json.dumps(index, separators=(',', ':')).encode('utf-8')
    payload = struct.pack('<I', len(hdr)) + hdr + b''.join(blobs)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_bytes(payload)
    print(f'[rom_ani] Wrote {len(index)} genuine B2ST animations to {OUT_PATH} ({len(payload)/1024/1024:.2f} MB) in {time.time()-t0:.1f}s')


if __name__ == '__main__':
    main()
