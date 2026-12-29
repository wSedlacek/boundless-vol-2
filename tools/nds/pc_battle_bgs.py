"""Append the 6 handmade PC-port 3D battle stages onto Base BB2's native battle BGs.

Appends directly after Base BB2's 22 native bgIDs (0..21):
  - a/0/1/1: 593 -> 608 files (+15 BMD0/BCA0 models)
  - a/1/5/1[0]: 22 -> 28 bgIDs (22..27)
  - a/1/5/1[1]: 48 -> 54 modelSets (48..53)
  - a/1/5/1[2]: 36 -> 41 pedestalSets (36..40, 2-byte aligned to 4-byte boundary for Pokémon Unwritten)
"""
from __future__ import annotations

from pathlib import Path
import struct

import ndspy.narc
import ndspy.rom

ROOT = Path(__file__).resolve().parents[2]
PC_BG_DIR = ROOT / "patches" / "nds" / "pc_battle_bgs"

PC_BG_FILES = (
    "427.patch",
    "561.patch",
    "585.patch",
    "604.patch",
    "618.patch",
    "roxie_stage.patch",
)

PC_BG_A011_COUNT = 608
PC_BG_ID_COUNT = 28


def _parse_patch_blobs(path: Path) -> list[bytes]:
    d = path.read_bytes()
    magic = d[:4]
    blobs: list[bytes] = []
    if magic == b"HBG1":
        n = struct.unpack_from("<I", d, 4)[0]
        pos = 8
        for _ in range(n):
            _off, sz, _h64 = struct.unpack_from("<QIQ", d, pos)
            pos += 20
            blob = d[pos : pos + sz]
            pos += sz
            if blob[:4] in (b"BMD0", b"BCA0", b"BTA0", b"BMA0", b"BTP0"):
                blobs.append(blob)
    elif magic == b"RXP1":
        _off0, _sz0, n = struct.unpack_from("<QII", d, 4)
        pos = 20
        for _ in range(n):
            _off, sz = struct.unpack_from("<QI", d, pos)
            pos += 12
            blob = d[pos : pos + sz]
            pos += sz
            if blob[:4] in (b"BMD0", b"BCA0", b"BTA0", b"BMA0", b"BTP0"):
                blobs.append(blob)
    else:
        raise ValueError(f"Unknown PC battle BG patch magic {magic!r} in {path}")
    return blobs


def apply_pc_battle_bgs(rom_bb: ndspy.rom.NintendoDSRom, pc_dir: Path = PC_BG_DIR) -> None:
    fid_011 = rom_bb.filenames.idOf("a/0/1/1")
    fid_151 = rom_bb.filenames.idOf("a/1/5/1")
    n011 = ndspy.narc.NARC(rom_bb.files[fid_011])
    n151 = ndspy.narc.NARC(rom_bb.files[fid_151])

    assert len(n011.files) == 593, f"Expected 593 base a/0/1/1 files, got {len(n011.files)}"
    f0 = bytearray(n151.files[0])
    f1 = bytearray(n151.files[1])
    f2 = bytearray(n151.files[2])
    assert len(f0) == 22 * 44, f"Expected 22 base bgIDs, got {len(f0)} B"
    assert len(f1) == 48 * 64, f"Expected 48 base modelSets, got {len(f1)} B"
    assert len(f2) == 36 * 66, f"Expected 36 base pedestalSets, got {len(f2)} B"

    def _append_a011(blob: bytes, exp_magic: bytes) -> int:
        assert blob[:4] == exp_magic, f"expected {exp_magic!r}, got {blob[:4]!r}"
        idx = len(n011.files)
        n011.files.append(blob)
        return idx

    def _clone_modelset(src_ms: int, replacements: dict[int, int]) -> int:
        entry = bytearray(f1[src_ms * 64 : (src_ms + 1) * 64])
        for slot, fid in replacements.items():
            struct.pack_into("<H", entry, slot * 2, fid)
        idx = len(f1) // 64
        f1.extend(entry)
        return idx

    def _clone_pedestalset(src_ps: int, replacements: dict[int, int]) -> int:
        entry = bytearray(f2[src_ps * 66 : (src_ps + 1) * 66])
        for slot, fid in replacements.items():
            struct.pack_into("<H", entry, 2 + slot * 2, fid)
        idx = len(f2) // 66
        f2.extend(entry)
        return idx

    def _clone_bg(src_bg: int, ms_map: dict[int, int], ps_map: dict[int, int]) -> int:
        e = bytearray(f0[src_bg * 44 : (src_bg + 1) * 44])
        for j in range(2, 22):
            if e[j] in ms_map:
                e[j] = ms_map[e[j]]
        for j in range(22, 42):
            if e[j] in ps_map:
                e[j] = ps_map[e[j]]
        idx = len(f0) // 44
        f0.extend(e)
        return idx

    # bgID 22: Aspertia Lookout (zone 427) — 4 time-of-day BMD0s on bg[3] / modelSet 3
    b427 = _parse_patch_blobs(pc_dir / "427.patch")
    assert len(b427) == 4
    m427 = [_append_a011(b, b"BMD0") for b in b427]
    ms_aspertia = _clone_modelset(3, {0: m427[0], 1: m427[1], 2: m427[2], 3: m427[3]})
    assert _clone_bg(3, {3: ms_aspertia}, {}) == 22

    # bgID 23: Plasma Frigate (zones 561, 564) — stage + flat pedestal on bg[9]
    b561 = _parse_patch_blobs(pc_dir / "561.patch")
    assert len(b561) == 2
    f_st, f_pd = _append_a011(b561[0], b"BMD0"), _append_a011(b561[1], b"BMD0")
    ms_frigate = _clone_modelset(9, {0: f_st})
    ps_frigate = _clone_pedestalset(3, {0: f_pd, 1: f_pd})
    assert _clone_bg(9, {9: ms_frigate}, {2: ps_frigate, 3: ps_frigate}) == 23

    # bgID 24: Roller Coaster / Nimbasa Gym (zone 585) — stage + flat pedestal on bg[9]
    b585 = _parse_patch_blobs(pc_dir / "585.patch")
    assert len(b585) == 2
    f_st, f_pd = _append_a011(b585[0], b"BMD0"), _append_a011(b585[1], b"BMD0")
    ms_coaster = _clone_modelset(9, {0: f_st})
    ps_coaster = _clone_pedestalset(3, {0: f_pd, 1: f_pd})
    assert _clone_bg(9, {9: ms_coaster}, {2: ps_coaster, 3: ps_coaster}) == 24

    # bgID 25: Ghetsis's Cave / Giant Chasm Inner (zone 604) — stage + pedestal + BCA0 on bg[20]
    b604 = _parse_patch_blobs(pc_dir / "604.patch")
    assert len(b604) == 3
    f_st = _append_a011(b604[0], b"BMD0")
    f_pd = _append_a011(b604[1], b"BMD0")
    f_ca = _append_a011(b604[2], b"BCA0")
    ms_ghetsis = _clone_modelset(37, {0: f_st, 8: f_ca})
    ps_ghetsis = _clone_pedestalset(28, {0: f_pd, 1: f_pd})
    assert _clone_bg(20, {37: ms_ghetsis}, {28: ps_ghetsis}) == 25

    # bgID 26: Mt. Silver Summit (zone 618) — stage + snow pedestal on bg[21]
    b618 = _parse_patch_blobs(pc_dir / "618.patch")
    assert len(b618) == 2
    f_st, f_pd = _append_a011(b618[0], b"BMD0"), _append_a011(b618[1], b"BMD0")
    ms_silver = _clone_modelset(47, {0: f_st, 1: f_st, 2: f_st, 3: f_st})
    ps_silver = _clone_pedestalset(35, {k: f_pd for k in range(8)})
    assert _clone_bg(21, {47: ms_silver}, {35: ps_silver}) == 26

    # bgID 27: Roxie's Gym Stage (zone 502 / Roxie) — stage + flat pedestal on bg[9]
    brox = _parse_patch_blobs(pc_dir / "roxie_stage.patch")
    assert len(brox) == 2
    f_st, f_pd = _append_a011(brox[0], b"BMD0"), _append_a011(brox[1], b"BMD0")
    ms_roxie = _clone_modelset(9, {0: f_st})
    ps_roxie = _clone_pedestalset(3, {0: f_pd, 1: f_pd})
    assert _clone_bg(9, {9: ms_roxie}, {2: ps_roxie, 3: ps_roxie}) == 27

    # Keep pedestalSet table 4-byte aligned (41*66 = 2706 -> +2 pad bytes = 2708) for Pokémon Unwritten.
    if len(f2) % 4:
        f2.extend(bytes(-len(f2) % 4))

    assert len(n011.files) == PC_BG_A011_COUNT
    assert len(f0) == PC_BG_ID_COUNT * 44
    n151.files[0] = bytes(f0)
    n151.files[1] = bytes(f1)
    n151.files[2] = bytes(f2)
    rom_bb.files[fid_011] = n011.save()
    rom_bb.files[fid_151] = n151.save()
    print(
        f"  Merged 6 PC-port 3D stages: a/0/1/1 593->{len(n011.files)}, "
        f"a/1/5/1 bgIDs 22->{len(f0)//44}, modelSets 48->{len(f1)//64}, pedestalSets 36->{len(f2)//66}"
    )
