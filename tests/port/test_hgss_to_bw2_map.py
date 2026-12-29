"""ROM-free unit tests for tools/unwritten/hgss_to_bw2_map.py."""
from __future__ import annotations

import math
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.unwritten import apply_heartfelt_maps as applier  # noqa: E402
from tools.unwritten import import_sinnoh_maps as sinnoh
from tools.unwritten import hgss_to_bw2_map as conv  # noqa: E402


# ---------------------------------------------------------------------------
# Synthetic Nitro / HGSS / BW2 binary builders
# ---------------------------------------------------------------------------


def _build_nitro_dict(names: list[str], datum_size: int) -> bytes:
    """Build a minimal structurally valid Nitro resource dictionary."""
    count = len(names)
    hdr_and_tree = bytearray(12 + 4 * count)
    hdr_and_tree[0] = 0
    hdr_and_tree[1] = count
    datum_hdr = struct.pack("<HH", datum_size, 4 + datum_size * count)
    datums = b"\x00" * (datum_size * count)
    name_bytes = b"".join(n.encode("ascii")[:16].ljust(16, b"\x00") for n in names)
    return bytes(hdr_and_tree) + datum_hdr + datums + name_bytes


def _build_tex0_block(tex_names: list[str], pal_names: list[str]) -> bytes:
    """Build a minimal valid TEX0 block containing texture and palette dictionaries."""
    tex_dict = _build_nitro_dict(tex_names, 8)
    pal_dict = _build_nitro_dict(pal_names, 4)
    hdr = bytearray(64)
    tex_dict_off = 64
    pal_dict_off = tex_dict_off + len(tex_dict)
    struct.pack_into("<H", hdr, 14, tex_dict_off)
    struct.pack_into("<I", hdr, 52, pal_dict_off)
    body = bytes(hdr[8:]) + tex_dict + pal_dict
    while len(body) % 4:
        body += b"\x00"
    return struct.pack("<4sI", b"TEX0", 8 + len(body)) + body


def _build_synthetic_bmd0(
    tex_names: list[str],
    pal_names: list[str],
    *,
    include_tex0: bool = True,
) -> bytes:
    """Build a minimal BMD0 with valid MDL0 material texture/palette pairing dicts."""
    tex_dict = _build_nitro_dict(tex_names, 4)
    pal_dict = _build_nitro_dict(pal_names, 4)

    tex_rel = 4
    pal_rel = 4 + len(tex_dict)
    mat_section = struct.pack("<HH", tex_rel, pal_rel) + tex_dict + pal_dict

    model_hdr = bytearray(20)
    struct.pack_into("<I", model_hdr, 8, len(model_hdr))
    model_body = bytes(model_hdr) + mat_section

    mdl_dict_size = 12 + 4 * 1 + 4 + 4 * 1 + 16 * 1
    model_rel_to_mdl0 = 8 + mdl_dict_size
    mdl_dict = bytearray(mdl_dict_size)
    mdl_dict[0] = 0
    mdl_dict[1] = 1
    datum_hdr_off = 12 + 4
    struct.pack_into("<HH", mdl_dict, datum_hdr_off, 4, 8)
    struct.pack_into("<I", mdl_dict, datum_hdr_off + 4, model_rel_to_mdl0)
    mdl_dict[datum_hdr_off + 8 : datum_hdr_off + 24] = b"test_mdl".ljust(16, b"\x00")

    mdl0_payload = bytes(mdl_dict) + model_body
    while len(mdl0_payload) % 4:
        mdl0_payload += b"\x00"
    mdl0 = struct.pack("<4sI", b"MDL0", 8 + len(mdl0_payload)) + mdl0_payload

    if not include_tex0:
        total = 20 + len(mdl0)
        return struct.pack("<4sHHIHHI", b"BMD0", 0xFEFF, 2, total, 16, 1, 20) + mdl0

    tex0 = _build_tex0_block(tex_names, pal_names)
    off0 = 24
    off1 = off0 + len(mdl0)
    total = off1 + len(tex0)
    return (
        struct.pack("<4sHHIHHII", b"BMD0", 0xFEFF, 2, total, 16, 2, off0, off1)
        + mdl0
        + tex0
    )


def _build_synthetic_btx0(tex_names: list[str], pal_names: list[str]) -> bytes:
    tex0 = _build_tex0_block(tex_names, pal_names)
    total = 20 + len(tex0)
    return struct.pack("<4sHHIHHI", b"BTX0", 0xFEFF, 1, total, 16, 1, 20) + tex0


def _build_synthetic_bdhc(
    pts: list[tuple[float, float]],
    slopes: list[tuple[float, float, float]],
    consts: list[float],
    plates: list[tuple[int, int, int, int]],
    stripes: list[tuple[float, int, int]],
    plate_indices: list[int],
) -> bytes:
    buf = bytearray()
    buf += struct.pack(
        "<4s6H",
        b"BDHC",
        len(pts),
        len(slopes),
        len(consts),
        len(plates),
        len(stripes),
        len(plate_indices),
    )
    for x, z in pts:
        buf += struct.pack("<ii", round(x * 65536), round(z * 65536))
    for nx, ny, nz in slopes:
        buf += struct.pack("<iii", round(nx * 4096), round(ny * 4096), round(nz * 4096))
    for d in consts:
        buf += struct.pack("<i", round(d * 65536))
    for p1, p2, si, ci in plates:
        buf += struct.pack("<4H", p1, p2, si, ci)
    for max_z, cnt, first in stripes:
        buf += struct.pack("<iHH", round(max_z * 65536), cnt, first)
    for idx in plate_indices:
        buf += struct.pack("<H", idx)
    return bytes(buf)


def _build_full_btx0_with_pixels(
    textures: list[tuple[str, bytes]],
    palettes: list[tuple[str, bytes]],
) -> bytes:
    """Build a valid non-4x4 Nitro BTX0 with 4-bit 8x8 textures (32B each) and 16-color palettes (32B each)."""
    tex_entries = []
    texels = bytearray()
    for name, img in textures:
        assert len(img) == 32, "Expected 8x8 4-bit texture (32 bytes)"
        off_u = len(texels) >> 3
        # width=8 (bits20..22=0), height=8 (bits23..25=0), format=3 (4-bit, bits26..28=3)
        params = (3 << 26) | off_u
        tex_entries.append([name, params, 0])
        texels.extend(img)
    pal_entries = []
    pal_data = bytearray()
    for name, colors in palettes:
        assert len(colors) == 32, "Expected 16-color palette (32 bytes)"
        pal_entries.append([name, len(pal_data), 0])
        pal_data.extend(colors)
    ts = conv.NitroTexSet(
        textures=tex_entries,
        palettes=pal_entries,
        texels=bytes(texels),
        palette_data=bytes(pal_data),
    )
    return conv.write_nitro_tex_set(ts)


def _build_minimal_ab_bundle(entries: list[tuple[int, bytes]]) -> bytes:
    """Build a valid BW2 a/2/2/5 AB prop bundle with trailing end-of-file offset sentinel."""
    count = len(entries)
    header_len = 4 + 8 * count + 4
    offsets: list[int] = []
    body = bytearray()
    for rid, _ in entries:
        offsets.append(header_len + len(body))
        body.extend(conv.build_static_prop_resource_info(rid))
    for _, bmd in entries:
        offsets.append(header_len + len(body))
        raw = conv.strip_bmd0_tex0(bmd)
        if len(raw) % 4:
            raw += b"\x00" * (4 - (len(raw) % 4))
        body.extend(raw)
    offsets.append(header_len + len(body))
    hdr = struct.pack(f"<2sBB{2 * count + 1}I", b"AB", (count << 1) & 0xFF, 0, *offsets)
    return hdr + bytes(body)


def _build_synthetic_bmd0_with_mat_pairs(
    pairs: list[tuple[str, str]],
    tex_pixels: dict[str, bytes] | None = None,
    pal_colors: dict[str, bytes] | None = None,
) -> bytes:
    """Build a valid BMD0 with proper Nitro Patricia dicts, mat pairing tables, and optional real TEX0."""
    tex_names: list[str] = []
    pal_names: list[str] = []
    tex_mats: dict[str, list[int]] = {}
    pal_mats: dict[str, list[int]] = {}
    for mi, (tn, pn) in enumerate(pairs):
        if tn not in tex_mats:
            tex_names.append(tn)
            tex_mats[tn] = []
        tex_mats[tn].append(mi)
        if pn not in pal_mats:
            pal_names.append(pn)
            pal_mats[pn] = []
        pal_mats[pn].append(mi)

    # Compute mat index arrays placed after both dictionaries
    td_size = 16 + (20 + 4) * len(tex_names)
    pd_size = 16 + (20 + 4) * len(pal_names)
    tex_rel = 4
    pal_rel = 4 + td_size
    lists_off = pal_rel + pd_size

    mat_lists = bytearray()
    t_recs: list[bytes] = []
    for tn in tex_names:
        ms = tex_mats[tn]
        t_recs.append(struct.pack("<HBB", lists_off + len(mat_lists), len(ms), 0))
        mat_lists.extend(bytes(ms))
    p_recs: list[bytes] = []
    for pn in pal_names:
        ms = pal_mats[pn]
        p_recs.append(struct.pack("<HBB", lists_off + len(mat_lists), len(ms), 0))
        mat_lists.extend(bytes(ms))

    mat_section = (
        struct.pack("<HH", tex_rel, pal_rel)
        + conv.build_nitro_dict(tex_names, t_recs)
        + conv.build_nitro_dict(pal_names, p_recs)
        + bytes(mat_lists)
    )
    while len(mat_section) % 4:
        mat_section += b"\x00"

    # Build full 64-byte NNSG3dResMdl + 1 root node + SBC + MAT
    nd_dict_size = 16 + 24
    node_data = struct.pack("<Hh", 0xF807, 0)
    nd_blob = conv.build_nitro_dict(["root"], [struct.pack("<I", nd_dict_size)]) + node_data
    while len(nd_blob) % 4:
        nd_blob += b"\x00"
    sbc = b"\x01\x00\x00\x00"
    ofs_sbc = 0x40 + len(nd_blob)
    ofs_mat = ofs_sbc + len(sbc)
    ofs_shp = ofs_mat + len(mat_section)
    mdl_hdr = bytearray(0x40)
    struct.pack_into("<5I", mdl_hdr, 0, ofs_shp, ofs_sbc, ofs_mat, ofs_shp, ofs_shp)
    mdl_hdr[0x17] = 1
    struct.pack_into("<ii", mdl_hdr, 0x1C, 262144, 64)
    struct.pack_into("<h", mdl_hdr, 0x2E, 512)
    struct.pack_into("<ii", mdl_hdr, 0x38, 524288, 32)
    model_body = bytes(mdl_hdr) + nd_blob + sbc + mat_section

    mdl_dict_size = 16 + 24
    mdl_dict = conv.build_nitro_dict(["bldg"], [struct.pack("<I", 8 + mdl_dict_size)])
    mdl0 = struct.pack("<4sI", b"MDL0", 8 + len(mdl_dict) + len(model_body)) + mdl_dict + model_body

    if tex_pixels is None or pal_colors is None:
        total = 20 + len(mdl0)
        return struct.pack("<4sHHIHHI", b"BMD0", 0xFEFF, 2, total, 16, 1, 20) + mdl0

    btx = _build_full_btx0_with_pixels(
        [(tn, tex_pixels[tn]) for tn in tex_names],
        [(pn, pal_colors[pn]) for pn in pal_names],
    )
    tex0 = btx[20:]
    off0 = 24
    off1 = off0 + len(mdl0)
    total = off1 + len(tex0)
    return struct.pack("<4sHHIHHII", b"BMD0", 0xFEFF, 2, total, 16, 2, off0, off1) + mdl0 + tex0


def _build_synthetic_entities(
    *,
    bg_events: list[tuple[int, int, int]] = (),
    npcs: list[tuple[int, int, int]] = (),
    warps: list[tuple[int, int, int, int, int]] = (),
    triggers: list[tuple[int, int, int, int, int]] = (),
) -> bytes:
    """Build a minimal BW2 `a/1/2/6` ZoneEntities blob."""
    body = bytearray()
    body += struct.pack("<4B", len(bg_events), len(npcs), len(warps), len(triggers))
    for i, (gx, gz, gy) in enumerate(bg_events):
        body += struct.pack("<4Hiii", i + 1, 0, 0, 0, gx, gz, gy)
    for i, (gx, gz, gy) in enumerate(npcs):
        body += struct.pack("<12HIHHi", i, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, gx, gz, gy)
    for gx, gz, wy, w, h in warps:
        body += struct.pack(
            "<HHBBHhhhHHH", 100, 0, 2, 3, 0, gx * 16 + 8, wy, gz * 16 + 8, w, h, 0
        )
    for gx, gz, w, h, gy in triggers:
        body += struct.pack("<5H4HhH", 10, 0, 0x4000, 0, 0, gx, gz, w, h, gy, 0)
    return struct.pack("<I", len(body)) + bytes(body)


# ---------------------------------------------------------------------------
# Unit tests
# ---------------------------------------------------------------------------


class TestHgssToBw2Map(unittest.TestCase):
    def test_sinnoh_binding_requires_identical_donor_data(self) -> None:
        original = _build_full_btx0_with_pixels([("floor", bytes(32))], [("base", bytes(32))])
        shadow = ("shadow", bytes(range(32)))
        palette = ("shade", bytes(reversed(range(32))))
        first = _build_full_btx0_with_pixels([shadow], [palette])
        second = _build_full_btx0_with_pixels([("extra", bytes(32)), shadow], [palette])
        request = (0, {"textures": ["shadow"], "palettes": ["shade"]})
        banks = [original, first, second]
        self.assertEqual(len(sinnoh.restore_bindings(banks, [request])), 1)
        merged = conv.read_nitro_tex_set(banks[0])
        self.assertEqual(merged.texels, bytes(32) + shadow[1])
        self.assertEqual(merged.palette_data, bytes(32) + palette[1])
        self.assertEqual(banks[1:], [first, second])

        for incompatible in (
            _build_full_btx0_with_pixels([("shadow", bytes(32))], [palette]),
            _build_full_btx0_with_pixels([shadow], [("shade", bytes(32))]),
        ):
            banks = [original, first, incompatible]
            self.assertFalse(sinnoh.restore_bindings(banks, [request]))
            self.assertEqual(banks[0], original)

    def test_sinnoh_matrix_keeps_elevations_separate_from_zone_and_land_ids(self) -> None:
        raw = struct.pack("<5B3s2H2B2H", 2, 1, 1, 1, 3, b"map", 411, 65535, 6, 0, 0, 65535)
        data, matrix = sinnoh.convert_matrix(raw, 1)
        self.assertEqual(matrix["heights"], [6, 0])
        self.assertEqual(struct.unpack("<4H4I", data), (1, 0, 2, 1, 0, 0xFFFFFFFF, 411, 0xFFFFFFFF))
        for broken in (raw[:-1], raw + b"x", raw[:-2] + b"\x01\x00"):
            with self.assertRaises(ValueError):
                sinnoh.convert_matrix(broken, 1)

    def test_sinnoh_placement_trailer_and_model_remap(self) -> None:
        model = _build_synthetic_bmd0(["floor"], ["floor_pl"])
        height = _build_synthetic_bdhc(
            [(-16, -16), (16, 16)], [(0, 1, 0)], [0], [(0, 1, 0, 0)], [(16, 1, 0)], [0]
        )
        buildings = b"".join(
            struct.pack("<IiiiIIIiiiII", mid, 1, 2, 3, 0, 0, 0, 4096, 4096, 4096, 0, 0)
            for mid in (253, 253, 621)
        )
        header = struct.pack("<4I", 2048, 146, len(model), len(height))
        raw = header + bytes(2048) + buildings + b"\r\n" + model + height
        resources = {}
        wb, used = sinnoh.convert_land(506, raw, resources)
        props = conv.unpack_bw2_props(conv.unpack_bw2_wb_chunk(wb)[2])
        self.assertEqual(used, {253, 621})
        self.assertEqual(resources, {253: 0, 621: 1})
        self.assertEqual([p["resource_id"] for p in props], [0, 0, 1])
        self.assertEqual(props[2]["z"], -3)
        with self.assertRaises(ValueError):
            sinnoh.convert_land(505, raw, {})
        with self.assertRaises(ValueError):
            sinnoh.convert_land(506, raw.replace(b"\r\n", b"xx"), {})

    def test_parse_hgss_per_valid_and_invalid_sizes(self) -> None:
        raw = bytearray(conv.HGSS_PER_SIZE)
        raw[0] = 0x02  # (0, 0) tall grass
        raw[1] = 0x00
        raw[2 * (5 * 32 + 7)] = 0x3B  # (7, 5) ledge down
        raw[2 * (5 * 32 + 7) + 1] = 0x80
        grid = conv.parse_hgss_per(bytes(raw))
        self.assertEqual(len(grid), 32)
        self.assertTrue(all(len(row) == 32 for row in grid))
        self.assertEqual(grid[0][0], (0x02, 0x00))
        self.assertEqual(grid[5][7], (0x3B, 0x80))

        with self.assertRaises(ValueError):
            conv.parse_hgss_per(b"\x00" * 100)

    def test_overpass_preserves_first_plate_and_exposes_the_lower_road(self) -> None:
        bdhc = _build_synthetic_bdhc(
            pts=[(-16.0, -16.0), (16.0, 16.0)],
            slopes=[(0.0, 1.0, 0.0)],
            consts=[-4.0, -2.0, -3.0],
            plates=[(0, 1, 0, i) for i in range(3)],
            stripes=[(16.0, 3, 0)],
            plate_indices=[0, 1, 2],
        )
        self.assertEqual(conv.parse_hgss_bdhc(bdhc)[8][8].y_world, 64)
        self.assertEqual(conv.parse_hgss_bdhc(bdhc, lowest=True)[8][8].y_world, 32)
        self.assertEqual(conv.parse_hgss_bdhc(bdhc, first_plate=2)[8][8].y_world, 48)

    def test_parse_hgss_bdhc_flat_sloped_and_fallback(self) -> None:
        for bad in (b"", b"NOPE" + b"\x00" * 32, b"BDHC" + b"\x00" * 12):
            flat = conv.parse_hgss_bdhc(bad)
            self.assertEqual(len(flat), 32)
            self.assertEqual(len(flat[0]), 32)
            self.assertEqual(flat[16][16].y_world, 0.0)
            self.assertFalse(flat[16][16].found)

        s = math.sqrt(0.5)
        bdhc = _build_synthetic_bdhc(
            pts=[(-16.0, -16.0), (16.0, 0.0), (-16.0, 0.0), (16.0, 16.0)],
            slopes=[(0.0, 1.0, 0.0), (0.0, s, s)],
            consts=[-1.0, -s * 8.0],
            plates=[(0, 1, 0, 0), (2, 3, 1, 1)],
            stripes=[(0.0, 1, 0), (16.0, 1, 1)],
            plate_indices=[0, 1],
        )
        grid = conv.parse_hgss_bdhc(bdhc)
        self.assertTrue(grid[5][10].found)
        self.assertAlmostEqual(grid[5][10].y_world, 16.0, delta=0.05)
        self.assertAlmostEqual(grid[5][10].ny, 1.0, delta=0.01)

        self.assertTrue(grid[20][10].found)
        self.assertAlmostEqual(grid[20][10].y_world, 56.0, delta=0.25)
        self.assertAlmostEqual(grid[20][10].nz, s, delta=0.01)

    def test_translate_per_to_bw2_sec1_exact_layout_and_behaviors(self) -> None:
        per = [[(0x00, 0x00) for _ in range(32)] for _ in range(32)]
        cases = [
            ((0, 0), (0x00, 0x80), 0x00810001),  # blocked wall
            ((1, 0), (0x00, 0x04), 0x0080001F),  # short grass
            ((2, 0), (0x02, 0x00), 0x00240004),  # tall grass
            ((3, 0), (0x03, 0x00), 0x00240008),  # really tall grass
            ((4, 0), (0x08, 0x0A), 0x0084000A),  # cave floor
            ((5, 0), (0x10, 0x00), 0x0056003D),  # pond water
            ((6, 0), (0x11, 0x80), 0x0013003F),  # whirlpool
            ((7, 0), (0x13, 0x00), 0x00130040),  # waterfall
            ((8, 0), (0x15, 0x00), 0x0016003F),  # ocean surf water
            ((9, 0), (0x17, 0x00), 0x00100017),  # shallow splash water
            ((10, 0), (0x20, 0x06), 0x00800018),  # sliding ice
            ((11, 0), (0x21, 0x05), 0x00880019),  # beach sand
            ((12, 0), (0x38, 0x80), 0x00010072),  # ledge right
            ((13, 0), (0x39, 0x80), 0x00010073),  # ledge left
            ((14, 0), (0x3A, 0x80), 0x00010074),  # ledge up
            ((15, 0), (0x3B, 0x80), 0x00010075),  # ledge down
            ((16, 0), (0x4B, 0x80), 0x0081004B),  # rock climb
            ((17, 0), (0x69, 0x80), 0x00810001),  # door warp
            ((18, 0), (0x65, 0x80), 0x00810000),  # cave exit warp
            ((19, 0), (0x06, 0x80), 0x00810001),  # headbutt tree
        ]
        for (tx, tz), pair, _ in cases:
            per[tz][tx] = pair

        heights = [[conv.BdhcSample(y_world=32.0) for _ in range(32)] for _ in range(32)]
        sec1 = conv.translate_per_to_bw2_sec1(per, heights, y_shift_world=-16.0)
        self.assertEqual(len(sec1), conv.BW2_SEC1_SIZE)
        self.assertEqual(len(sec1), 8196)
        self.assertEqual(struct.unpack_from("<HH", sec1, 0), (32, 32))

        for (tx, tz), _, expected_tt in cases:
            tile = conv.decode_bw2_sec1_tile(sec1, tx, tz)
            self.assertEqual(tile["tile_type"], expected_tt)
            self.assertAlmostEqual(tile["y_world"], 16.0, delta=0.05)

    def test_wb_chunk_pack_unpack_and_tex0_stripping(self) -> None:
        bmd_with_tex = _build_synthetic_bmd0(
            ["grass01", "path01"], ["grass01_pl", "path01_pl"], include_tex0=True
        )
        stripped = conv.strip_bmd0_tex0(bmd_with_tex)
        self.assertEqual(stripped[:4], b"BMD0")
        self.assertEqual(struct.unpack_from("<H", stripped, 14)[0], 1)
        self.assertLess(len(stripped), len(bmd_with_tex))
        self.assertEqual(
            conv.extract_bmd0_material_bindings(stripped),
            (["grass01", "path01"], ["grass01_pl", "path01_pl"]),
        )

        per = [[(0x00, 0x00) for _ in range(32)] for _ in range(32)]
        sec1 = conv.translate_per_to_bw2_sec1(per)
        props = struct.pack("<IiiiHBB", 1, 0, 0, 0, 0, 0, 42)
        chunk = conv.pack_bw2_wb_chunk(
            bmd_with_tex, sec1, props=props, strip_embedded_tex=True
        )

        self.assertEqual(chunk[:2], b"WB")
        _, sc, o0, o1, o2, o3 = struct.unpack_from("<2sHIIII", chunk, 0)
        self.assertEqual(sc, 3)
        self.assertEqual(o0, 20)
        self.assertEqual(o0 % 4, 0)
        self.assertEqual(o1 % 4, 0)
        self.assertEqual(o2 % 4, 0)
        self.assertEqual(o3, len(chunk))
        self.assertEqual(o2 - o1, conv.BW2_SEC1_SIZE)

        u_bmd, u_sec1, u_props = conv.unpack_bw2_wb_chunk(chunk)
        self.assertEqual(u_bmd, stripped)
        self.assertEqual(u_sec1, sec1)
        self.assertEqual(u_props, props)

        with self.assertRaises(ValueError):
            conv.pack_bw2_wb_chunk(b"NOPE" + b"\x00" * 20, sec1)
        with self.assertRaises(ValueError):
            conv.pack_bw2_wb_chunk(stripped, b"\x00" * 100)
        with self.assertRaises(ValueError):
            conv.pack_bw2_wb_chunk(stripped, sec1, props=struct.pack("<I", 2))

    def test_verify_nsbmd_textures_match_and_missing(self) -> None:
        bmd = _build_synthetic_bmd0(
            ["grass01", "cliff02"], ["grass01_pl", "cliff02_pl"], include_tex0=False
        )
        btx_ok = _build_synthetic_btx0(
            ["grass01", "cliff02", "extra_water"],
            ["grass01_pl", "cliff02_pl", "extra_pl"],
        )
        res_ok = conv.verify_nsbmd_textures(bmd, btx_ok)
        self.assertTrue(res_ok.ok)
        self.assertEqual(res_ok.missing_textures, [])
        self.assertEqual(res_ok.missing_palettes, [])

        btx_bad = _build_synthetic_btx0(["grass01"], ["cliff02_pl"])
        res_bad = conv.verify_nsbmd_textures(bmd, btx_bad)
        self.assertFalse(res_bad.ok)
        self.assertEqual(res_bad.missing_textures, ["cliff02"])
        self.assertEqual(res_bad.missing_palettes, ["grass01_pl"])

    def test_wall_warp_height_requires_a_unique_matching_approach(self) -> None:
        per = [[(0, 0x80) for _ in range(32)] for _ in range(32)]
        per[4][5] = (0, 0)
        heights = [[24.0] * 32 for _ in range(32)]
        heights[4][4] = 32.0
        entities = _build_synthetic_entities(warps=[(36, 68, 24, 1, 1)])
        terrain = conv.translate_per_to_bw2_sec1(per, heights)
        fixed = conv.align_wall_warp_heights(terrain, entities, 32, 64)
        tile = conv.decode_bw2_sec1_tile(fixed, 4, 4)
        self.assertTrue(tile["blocked"])
        self.assertAlmostEqual(tile["y_world"], 24.0, delta=0.05)
        self.assertEqual(conv.audit_entity_walkability(fixed, terrain, entities, 32, 64).warning_count, 0)

        for approach_y, second_open in ((0.0, False), (24.0, True)):
            heights[4][5] = approach_y
            per[4][3] = (0, 0 if second_open else 0x80)
            terrain = conv.translate_per_to_bw2_sec1(per, heights)
            self.assertEqual(conv.align_wall_warp_heights(terrain, entities, 32, 64), terrain)
            self.assertEqual(conv.audit_entity_walkability(terrain, terrain, entities, 32, 64).warning_count, 1)

    def test_audit_entity_walkability_detects_all_drifts_and_clean_pass(self) -> None:
        base_per = [[(0x00, 0x00) for _ in range(32)] for _ in range(32)]
        base_per[4][4] = (0x69, 0x80)  # door warp (blocked)
        base_per[9][9] = (0x00, 0x80)  # BG sign (blocked)
        base_sec1 = conv.translate_per_to_bw2_sec1(base_per)

        ox, oz = 64, 96
        ent_blob = _build_synthetic_entities(
            bg_events=[(ox + 9, oz + 9, 0)],
            npcs=[(ox + 2, oz + 2, 0), (ox + 40, oz + 2, 0)],
            warps=[
                (ox + 4, oz + 4, 0, 1, 1),
                (ox + 6, oz + 6, 0, 1, 1),
            ],
            triggers=[(ox + 10, oz + 10, 2, 1, 0)],
        )

        clean = conv.audit_entity_walkability(base_sec1, base_sec1, ent_blob, ox, oz)
        self.assertEqual(clean.checked_bg, 1)
        self.assertEqual(clean.checked_npcs, 1)
        self.assertEqual(clean.checked_warps, 2)
        self.assertEqual(clean.checked_triggers, 1)
        self.assertEqual(clean.critical_count, 0)
        self.assertEqual(clean.warning_count, 0)
        self.assertEqual(clean.collision_match_pct, 100.0)
        self.assertAlmostEqual(clean.median_y_delta, 0.0, delta=0.01)

        new_per = [row[:] for row in base_per]
        new_per[2][2] = (0x00, 0x80)  # NPC walkable -> blocked (critical)
        new_per[4][4] = (0x00, 0x00)  # door warp blocked -> walkable (critical)
        new_per[6][6] = (0x00, 0x80)  # mat warp walkable -> blocked (critical)
        new_per[10][11] = (0x00, 0x80)  # 2nd trigger tile walkable -> blocked (critical)
        new_per[9][9] = (0x00, 0x00)  # BG sign blocked -> walkable (info)
        new_sec1 = conv.translate_per_to_bw2_sec1(new_per, y_shift_world=16.0)

        report = conv.audit_entity_walkability(new_sec1, base_sec1, ent_blob, ox, oz)
        self.assertEqual(report.critical_count, 4)
        self.assertEqual(report.warning_count, 2)
        self.assertEqual(report.info_count, 1)
        self.assertAlmostEqual(report.median_y_delta, 16.0, delta=0.1)
        kinds_and_sevs = {(d.kind, d.severity) for d in report.drifts}
        self.assertIn(("npc", "critical"), kinds_and_sevs)
        self.assertIn(("warp", "critical"), kinds_and_sevs)
        self.assertIn(("warp", "warning"), kinds_and_sevs)
        self.assertIn(("trigger", "critical"), kinds_and_sevs)
        self.assertIn(("bg_event", "info"), kinds_and_sevs)

    def test_parse_hgss_bld_pdsmap_and_matrix(self) -> None:
        bld_raw = struct.pack(
            "<IiiiIIIiiiII",
            21,
            round(-1.5 * 65536),
            round(1.0 * 65536),
            round(-8.0 * 65536),
            0,
            0,
            0,
            4096,
            4096,
            4096,
            0,
            0,
        )
        recs = conv.parse_hgss_bld(bld_raw)
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0].model_id, 21)
        self.assertEqual((recs[0].x, recs[0].y, recs[0].z), (-1.5, 1.0, -8.0))

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pds = root / "demo.pdsmap"
            pds.write_text("mapstart\n21 12\nareaindex\n2\nmapstart\n0 3\nareaindex\n87\n")
            self.assertEqual(conv.parse_pdsmap_areas(pds), {(21, 12): 2, (0, 3): 87})

            mtx = root / "m.mtx"
            mtx.write_bytes(
                struct.pack("<BBBBB", 2, 1, 1, 1, 3)
                + b"map"
                + struct.pack("<2H", 60, 33)
                + struct.pack("<2B", 0, 2)
                + struct.pack("<2H", 10, 11)
            )
            parsed = conv.parse_hgss_matrix(mtx)
            self.assertEqual(parsed["width"], 2)
            self.assertEqual(parsed["height"], 1)
            self.assertEqual(parsed["headers"], [60, 33])
            self.assertEqual(parsed["map_ids"], [10, 11])

    def _build_full_bmd0_with_nodes(
        self,
        *,
        node_flags: list[int],
        node_trans: list[tuple[int, int, int] | None],
        box_y: int = 512,
        box_pos_scale: int = 524288,
        include_tex0: bool = False,
    ) -> bytes:
        """Build a structurally complete BMD0 with 64-byte NNSG3dResMdl + nodeInfo + SBC + MAT + SHP."""
        tex_names = ["grass01", "path01"]
        pal_names = ["grass01_pl", "path01_pl"]
        tex_dict = _build_nitro_dict(tex_names, 4)
        pal_dict = _build_nitro_dict(pal_names, 4)
        mat_section = struct.pack("<HH", 4, 4 + len(tex_dict)) + tex_dict + pal_dict
        while len(mat_section) % 4:
            mat_section += b"\x00"

        sbc_section = bytes([0x26, 0x00, 0x00, 0x00, 0x00, 0x02, 0x00, 0x01, 0x0B, 0x01, 0x00, 0x00])
        shp_section = b"\xAA\xBB\xCC\xDD" * 4

        # Build nodeInfo dict (at m_off + 0x40) + node data records
        nd_cnt = len(node_flags)
        nd_dict_size = 12 + 4 * nd_cnt + 4 + 4 * nd_cnt + 16 * nd_cnt
        node_records = bytearray()
        node_rels: list[int] = []
        for idx, (fl, tr) in enumerate(zip(node_flags, node_trans)):
            node_rels.append(nd_dict_size + len(node_records))
            node_records += struct.pack("<Hh", fl, 0)
            if not (fl & 1):
                tx, ty, tz = tr if tr is not None else (0, 0, 0)
                node_records += struct.pack("<iii", tx, ty, tz)

        nd_dict = bytearray(nd_dict_size)
        nd_dict[0] = 0
        nd_dict[1] = nd_cnt
        nd_dh = 12 + 4 * nd_cnt
        struct.pack_into("<HH", nd_dict, nd_dh, 4, 4 + 4 * nd_cnt)
        for i, nr in enumerate(node_rels):
            struct.pack_into("<I", nd_dict, nd_dh + 4 + 4 * i, nr)
        names_off = nd_dh + 4 + 4 * nd_cnt
        for i in range(nd_cnt):
            name = f"node_{i}".encode("ascii").ljust(16, b"\x00")
            nd_dict[names_off + 16 * i : names_off + 16 * (i + 1)] = name

        node_info_blob = bytes(nd_dict) + bytes(node_records)
        while len(node_info_blob) % 4:
            node_info_blob += b"\x00"

        ofs_sbc = 0x40 + len(node_info_blob)
        ofs_mat = ofs_sbc + len(sbc_section)
        ofs_shp = ofs_mat + len(mat_section)
        ofs_evp = ofs_shp + len(shp_section)
        model_size = ofs_evp

        model_hdr = bytearray(0x40)
        struct.pack_into("<5I", model_hdr, 0, model_size, ofs_sbc, ofs_mat, ofs_shp, ofs_evp)
        model_hdr[0x17] = nd_cnt
        struct.pack_into("<ii", model_hdr, 0x1C, 262144, 64)  # posScale=64, inv=1/64
        struct.pack_into("<h", model_hdr, 0x2E, box_y)
        struct.pack_into("<ii", model_hdr, 0x38, box_pos_scale, 32)
        model_body = bytes(model_hdr) + node_info_blob + sbc_section + mat_section + shp_section

        mdl_dict_size = 12 + 4 + 4 + 4 + 16
        model_rel = 8 + mdl_dict_size
        mdl_dict = bytearray(mdl_dict_size)
        mdl_dict[0] = 0
        mdl_dict[1] = 1
        struct.pack_into("<HH", mdl_dict, 16, 4, 8)
        struct.pack_into("<I", mdl_dict, 20, model_rel)
        mdl_dict[24:40] = b"world_root".ljust(16, b"\x00")

        mdl0_payload = bytes(mdl_dict) + model_body
        mdl0 = struct.pack("<4sI", b"MDL0", 8 + len(mdl0_payload)) + mdl0_payload

        if not include_tex0:
            total = 20 + len(mdl0)
            return struct.pack("<4sHHIHHI", b"BMD0", 0xFEFF, 2, total, 16, 1, 20) + mdl0

        tex0 = _build_tex0_block(tex_names, pal_names)
        off0 = 24
        off1 = off0 + len(mdl0)
        total = off1 + len(tex0)
        return (
            struct.pack("<4sHHIHHII", b"BMD0", 0xFEFF, 2, total, 16, 2, off0, off1)
            + mdl0
            + tex0
        )

    def test_shift_bmd0_y_from_trans_zero_and_with_existing_translation(self) -> None:
        # Case 1: TRANS_ZERO set (flag bit 0 = 1), 2 nodes, with trailing TEX0 block
        raw = self._build_full_bmd0_with_nodes(
            node_flags=[0xF807, 0xF807],
            node_trans=[None, None],
            box_y=512,  # +16.0 world at boxPosScale=128.0
            box_pos_scale=524288,
            include_tex0=True,
        )
        # Zero shift is an exact no-op
        self.assertEqual(conv.shift_bmd0_y(raw, 0.0), raw)

        shifted = conv.shift_bmd0_y(raw, -16.0)
        self.assertEqual(len(shifted), len(raw) + 12)
        self.assertEqual(struct.unpack_from("<I", shifted, 8)[0], len(shifted))
        # Both MDL0 materials and trailing TEX0 block remain intact after +12 relocation
        self.assertEqual(
            conv.extract_bmd0_material_bindings(shifted),
            (["grass01", "path01"], ["grass01_pl", "path01_pl"]),
        )
        self.assertEqual(
            conv.extract_btx0_resources(shifted),
            (["grass01", "path01"], ["grass01_pl", "path01_pl"]),
        )

        # Inspect root node flag, inserted VecFx32(0, -16*4096, 0), node[1] offset, and boxY
        mdl_off = struct.unpack_from("<I", shifted, 16)[0]
        m_rel = struct.unpack_from("<I", shifted, mdl_off + 8 + 16 + 4)[0]
        m_off = mdl_off + m_rel
        self.assertEqual(struct.unpack_from("<h", shifted, m_off + 0x2E)[0], 0)
        nd_off = m_off + 0x40
        nd_dh = nd_off + 12 + 4 * 2
        n0_rel, n1_rel = struct.unpack_from("<II", shifted, nd_dh + 4)
        n0_flag = struct.unpack_from("<H", shifted, nd_off + n0_rel)[0]
        self.assertEqual(n0_flag, 0xF806)
        self.assertEqual(
            struct.unpack_from("<iii", shifted, nd_off + n0_rel + 4),
            (0, -16 * 4096, 0),
        )
        # Node 1 data still intact after being shifted +12 bytes
        self.assertEqual(n1_rel - n0_rel, 16)
        self.assertEqual(struct.unpack_from("<H", shifted, nd_off + n1_rel)[0], 0xF807)

        # Case 2: TRANS_ZERO already clear (explicit translation present) -> in-place update!
        shifted_again = conv.shift_bmd0_y(shifted, -16.0)
        self.assertEqual(len(shifted_again), len(shifted))
        self.assertEqual(
            struct.unpack_from("<iii", shifted_again, nd_off + n0_rel + 4),
            (0, -32 * 4096, 0),
        )
        self.assertEqual(struct.unpack_from("<h", shifted_again, m_off + 0x2E)[0], -512)

        # Preserve existing X/Z translation when shifting Y in place
        with_xz = self._build_full_bmd0_with_nodes(
            node_flags=[0xF806],
            node_trans=[(4096 * 3, 4096 * 8, -4096 * 5)],
            box_y=256,
            box_pos_scale=524288,
            include_tex0=False,
        )
        xz_shifted = conv.shift_bmd0_y(with_xz, -16.0)
        self.assertEqual(len(xz_shifted), len(with_xz))
        mdl_off2 = struct.unpack_from("<I", xz_shifted, 16)[0]
        m_off2 = mdl_off2 + struct.unpack_from("<I", xz_shifted, mdl_off2 + 8 + 16 + 4)[0]
        nd_off2 = m_off2 + 0x40
        n0_rel2 = struct.unpack_from("<I", xz_shifted, nd_off2 + 12 + 4 + 4)[0]
        self.assertEqual(
            struct.unpack_from("<iii", xz_shifted, nd_off2 + n0_rel2 + 4),
            (4096 * 3, -4096 * 8, -4096 * 5),
        )

    def test_heartfelt_manifest_schema_and_graceful_skip(self) -> None:
        import json

        manifest = json.loads(applier.DEFAULT_MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertEqual(applier.validate_manifest(manifest), [])
        ow_chunks = [c for c in manifest["chunks"] if c["hg_stem"].startswith("Maps/Overworld/")]
        cave_chunks = [c for c in manifest["chunks"] if c["hg_stem"].startswith("Maps/Caves/")]
        self.assertEqual(len(ow_chunks), 231)
        self.assertEqual(len(cave_chunks), 95)
        self.assertEqual(len(manifest["chunks"]), 326)
        ow_matrices = {c.get("bb2_matrix_id") for c in ow_chunks}
        cave_matrices = {c.get("bb2_matrix_id") for c in cave_chunks}
        self.assertEqual(ow_matrices, set(range(664, 676)))
        expected_cave_matrices = {
            421, 422, 424, 425,  # Mt. Silver Cave 1F, 3F, Chambers A/B
            514, 515, 516,       # Union Cave 1F, B1F, B2F
            522, 523, 524,       # Slowpoke Well Ent, B1F, B2F
            578, 579,            # Dragon's Den Ent, Main
            581,                 # Cliff Edge Gate
            601, 619, 620, 621,  # Mt. Mortar 1F, 1F Back, B1F, 2F
            617, 618,            # Victory Road 2F, 3F
            622, 624,            # Dark Cave North, South
            634, 635, 636, 637,  # Ice Path 1F, B1F/B2F, B3F
            641,                 # Tohjo Falls Back
            643,                 # Cliff Cave
            645, 646,            # Whirl Islands 1F, B1F
        }
        self.assertEqual(cave_matrices, expected_cave_matrices)
        self.assertTrue(
            all(c["building_strategy"] == "inject_hgss_props" for c in manifest["chunks"])
        )
        # Verify Dark Cave North & Mt. Silver push-in warps preserve BW2 wall-warp collision
        pbt_by_cid = {
            c["bb2_chunk_id"]: c.get("preserve_base_tiles", [])
            for c in cave_chunks
            if c.get("preserve_base_tiles")
        }
        self.assertEqual(pbt_by_cid[2020], [[26, 4]])
        self.assertEqual(pbt_by_cid[1101], [[15, 12]])
        self.assertEqual(pbt_by_cid[1102], [[0, 9]])
        self.assertEqual(pbt_by_cid[1104], [[2, 15]])
        self.assertEqual(pbt_by_cid[1097], [[20, 1]])

        # Negative schema validation cases
        bad_manifest = {
            "schema": 1,
            "chunks": [
                {
                    "id": "a",
                    "label": "A",
                    "bb2_chunk_id": 10,
                    "bb2_zone_id": 5,
                    "bb2_area_id": 1,
                    "bb2_entities_id": 0,
                    "chunk_origin": [0, 0],
                    "hg_stem": "Maps/a",
                    "area_nsbtx": "Maps/Area_1.nsbtx",
                    "y_shift_world": -16.0,
                    "building_strategy": "invalid_mode",
                },
                {
                    "id": "b",
                    "label": "B",
                    "bb2_chunk_id": 10,  # duplicate chunk_id
                    "bb2_zone_id": 5,
                    "bb2_area_id": 1,
                    "bb2_entities_id": 0,
                    "chunk_origin": [32, 0],
                    "hg_stem": "Maps/b",
                    "area_nsbtx": "Maps/Area_2.nsbtx",  # conflicting nsbtx on zone 5
                    "y_shift_world": -16.0,
                    "building_strategy": "baked",
                },
            ],
        }
        errs = applier.validate_manifest(bad_manifest)
        self.assertTrue(any("invalid building_strategy" in e for e in errs))
        self.assertTrue(any("duplicate bb2_chunk_id" in e for e in errs))
        self.assertTrue(any("conflicting area_nsbtx" in e for e in errs))

        # Graceful skip when upstream Heartfelt-Gold directory is absent
        with tempfile.TemporaryDirectory() as td:
            missing_dir = Path(td) / "no-heartfelt-gold"
            res = applier.apply_heartfelt_johto_maps(
                None, heartfelt_dir=missing_dir
            )
            self.assertEqual(res["applied"], 0)
            self.assertTrue(res["skipped"])

    def test_apply_heartfelt_johto_maps_area_cloning_and_fail_closed(self) -> None:
        import json
        import ndspy.narc  # type: ignore[import-untyped]

        class FakeRom:
            def __init__(self, files: dict[str, bytes]) -> None:
                self._files = dict(files)

            def getFileByName(self, path: str) -> bytes:
                return self._files[path]

            def setFileByName(self, path: str, blob: bytes) -> None:
                self._files[path] = blob

        def pack_narc(items: list[bytes]) -> bytes:
            n = ndspy.narc.NARC()
            n.files = list(items)
            return bytes(n.save())

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            hg_dir = root / "hg"
            (hg_dir / "Maps/Overworld").mkdir(parents=True)

            bmd = self._build_full_bmd0_with_nodes(
                node_flags=[0xF807],
                node_trans=[None],
                box_y=512,
                box_pos_scale=524288,
                include_tex0=True,
            )
            btx = _build_synthetic_btx0(["grass01", "path01"], ["grass01_pl", "path01_pl"])
            per_walk = bytearray(conv.HGSS_PER_SIZE)
            bdhc = _build_synthetic_bdhc(
                pts=[(-16.0, -16.0), (16.0, 16.0)],
                slopes=[(0.0, 1.0, 0.0)],
                consts=[-1.0],
                plates=[(0, 1, 0, 0)],
                stripes=[(16.0, 1, 0)],
                plate_indices=[0],
            )
            stem = hg_dir / "Maps/Overworld/demo_00_00"
            stem.with_suffix(".nsbmd").write_bytes(bmd)
            stem.with_suffix(".per").write_bytes(bytes(per_walk))
            stem.with_suffix(".bdhc").write_bytes(bdhc)
            (hg_dir / "Maps/Overworld/Area_2.nsbtx").write_bytes(btx)

            # Base ROM has 2 zones sharing area_id=0: zone 0 (modified) and zone 1 (unmodified)
            base_sec1 = conv.translate_per_to_bw2_sec1(
                [[(0x00, 0x00) for _ in range(32)] for _ in range(32)]
            )
            base_props = struct.pack("<IiiiHBB", 1, 65536, 0, -65536, 0, 1, 0xF4)
            base_chunk = conv.pack_bw2_wb_chunk(bmd, base_sec1, props=base_props)
            z0 = bytearray(48)
            struct.pack_into("<H", z0, 2, 0)  # area_id=0
            z1 = bytearray(48)
            struct.pack_into("<H", z1, 2, 0)  # unmodified zone also uses area_id=0!
            area0 = struct.pack("<HHBBBBBB", 76, 0, 0, 0, 1, 0, 0, 0)
            ent0 = _build_synthetic_entities(warps=[(5, 5, 0, 1, 1)])

            rom = FakeRom(
                {
                    "a/0/0/8": pack_narc([base_chunk]),
                    "a/0/1/2": pack_narc([bytes(z0) + bytes(z1)]),
                    "a/0/1/3": area0,
                    "a/0/1/4": pack_narc([btx]),
                    "a/1/2/6": pack_narc([ent0]),
                }
            )
            manifest_path = root / "manifest.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "schema": 1,
                        "chunks": [
                            {
                                "id": "demo",
                                "label": "Demo Chunk",
                                "role": "playable",
                                "bb2_chunk_id": 0,
                                "bb2_zone_id": 0,
                                "bb2_area_id": 0,
                                "bb2_entities_id": 0,
                                "chunk_origin": [0, 0],
                                "hg_stem": "Maps/Overworld/demo_00_00",
                                "area_nsbtx": "Maps/Overworld/Area_2.nsbtx",
                                "y_shift_world": -16.0,
                                "building_strategy": "preserve_bb2_props",
                                "entity_overrides": {},
                                "acknowledged_critical_drifts": [],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            report = applier.apply_heartfelt_johto_maps(
                rom, heartfelt_dir=hg_dir, manifest_path=manifest_path
            )
            self.assertEqual(report["applied"], 1)
            self.assertFalse(report["skipped"])
            self.assertEqual(report["appended_textures"]["Maps/Overworld/Area_2.nsbtx"], 1)
            self.assertEqual(len(report["cloned_areas"]), 1)
            self.assertEqual(report["cloned_areas"][0]["cloned_area_id"], 1)

            # Verify unmodified zone 1 STILL points to area 0 (tex 0), while zone 0 points to cloned area 1 (tex 1)
            new_zdata = ndspy.narc.NARC(rom.getFileByName("a/0/1/2")).files[0]
            self.assertEqual(struct.unpack_from("<H", new_zdata, 2)[0], 1)
            self.assertEqual(struct.unpack_from("<H", new_zdata, 48 + 2)[0], 0)
            new_areas = rom.getFileByName("a/0/1/3")
            self.assertEqual(struct.unpack_from("<H", new_areas, 2)[0], 0)
            self.assertEqual(struct.unpack_from("<H", new_areas, 12)[0], 1)

            # Verify converted chunk preserved base_props and applied shift_bmd0_y(-16.0)
            new_chunk = ndspy.narc.NARC(rom.getFileByName("a/0/0/8")).files[0]
            u_bmd, u_sec1, u_props = conv.unpack_bw2_wb_chunk(bytes(new_chunk))
            self.assertEqual(u_props, base_props)
            self.assertAlmostEqual(conv.decode_bw2_sec1_tile(u_sec1, 5, 5)["y_world"], 0.0, delta=0.05)
            mdl_off = struct.unpack_from("<I", u_bmd, 16)[0]
            m_off = mdl_off + struct.unpack_from("<I", u_bmd, mdl_off + 8 + 16 + 4)[0]
            self.assertEqual(struct.unpack_from("<h", u_bmd, m_off + 0x2E)[0], 0)

            # Verify fail-closed when warp tile becomes blocked (unacknowledged critical drift)
            per_blocked = bytearray(per_walk)
            per_blocked[2 * (5 * 32 + 5) + 1] = 0x80
            stem.with_suffix(".per").write_bytes(bytes(per_blocked))
            rom2 = FakeRom(
                {
                    "a/0/0/8": pack_narc([base_chunk]),
                    "a/0/1/2": pack_narc([bytes(z0) + bytes(z1)]),
                    "a/0/1/3": area0,
                    "a/0/1/4": pack_narc([btx]),
                    "a/1/2/6": pack_narc([ent0]),
                }
            )
            with self.assertRaises(ValueError):
                applier.apply_heartfelt_johto_maps(
                    rom2, heartfelt_dir=hg_dir, manifest_path=manifest_path
                )

    def test_nitro_patricia_dict_and_mdl0_rename(self) -> None:
        names = [
            "grass01", "grass02", "cliff_a", "cliff_b", "water.1",
            "water.2", "road_en1", "wk_labo_a", "wk_labo_b", "h_mado",
        ]
        recs = [struct.pack("<I", 100 + i) for i in range(len(names))]
        nd = conv.build_nitro_dict(names, recs)
        for idx, nm in enumerate(names):
            self.assertEqual(conv.lookup_nitro_dict(nd, 0, nm), idx)
        self.assertIsNone(conv.lookup_nitro_dict(nd, 0, "does_not_exist"))

        bmd = _build_synthetic_bmd0_with_mat_pairs(
            [("grass01", "grass01_pl"), ("wk_labo_a", "wk_labo_a_pl")]
        )
        renamed = conv.rename_bmd0_material_bindings(
            bmd,
            {"wk_labo_a": "b21_0"},
            {"wk_labo_a_pl": "b21p_0"},
        )
        self.assertEqual(len(renamed), len(bmd))
        self.assertEqual(
            conv.extract_bmd0_material_bindings(renamed),
            (["grass01", "b21_0"], ["grass01_pl", "b21p_0"]),
        )
        # Verify Patricia lookup inside the renamed MDL0 material dicts
        mdl_off = struct.unpack_from("<I", renamed, 16)[0]
        m_rel = struct.unpack_from("<I", renamed, mdl_off + 8 + 16 + 4)[0]
        m_off = mdl_off + m_rel
        mat_off = m_off + struct.unpack_from("<I", renamed, m_off + 8)[0]
        t_rel, p_rel = struct.unpack_from("<HH", renamed, mat_off)
        self.assertEqual(conv.lookup_nitro_dict(renamed, mat_off + t_rel, "b21_0"), 1)
        self.assertEqual(conv.lookup_nitro_dict(renamed, mat_off + p_rel, "b21p_0"), 1)
        self.assertIsNone(conv.lookup_nitro_dict(renamed, mat_off + t_rel, "wk_labo_a"))

    def test_mixed_palette_merge_preserves_gx_palette_bases(self) -> None:
        target = conv.NitroTexSet(palettes=[["door", 0, 1]], palette_data=b"\xff" * 8)
        roof = bytes(range(32))
        source = conv.read_nitro_tex_set(
            _build_full_btx0_with_pixels([("tiles", bytes(32))], [("roof", roof)])
        )
        conv.merge_nitro_tex_set(target, source)
        merged = conv.read_nitro_tex_set(conv.write_nitro_tex_set(target))
        self.assertEqual(merged.palettes, [["door", 0, 1], ["roof", 16, 0]])
        self.assertEqual(merged.palette_data[16:48], roof)

    def test_nitro_tex_set_roundtrip_and_collision_merge(self) -> None:
        img_same = bytes(range(32))
        img_a = b"\x11" * 32
        img_b = b"\x22" * 32
        img_new = b"\x33" * 32
        pal_same = bytes(range(32))
        pal_a = b"\xAA" * 32
        pal_b = b"\xBB" * 32
        pal_new = b"\xCC" * 32

        btx_tgt = _build_full_btx0_with_pixels(
            [("shared", img_same), ("wall", img_a)],
            [("shared_pl", pal_same), ("wall_pl", pal_a)],
        )
        btx_src = _build_full_btx0_with_pixels(
            [("shared", img_same), ("wall", img_b), ("roof", img_new)],
            [("shared_pl", pal_same), ("wall_pl", pal_b), ("roof_pl", pal_new)],
        )
        ts_tgt = conv.read_nitro_tex_set(btx_tgt)
        self.assertEqual(conv.write_nitro_tex_set(ts_tgt), btx_tgt)

        ts_src = conv.read_nitro_tex_set(btx_src)
        t_ren, p_ren = conv.merge_nitro_tex_set(
            ts_tgt, ts_src, rename_prefix="b21", allow_rename=True
        )
        # 'shared' identical -> deduplicated; 'wall' differs -> renamed; 'roof' added directly
        self.assertNotIn("shared", t_ren)
        self.assertNotIn("roof", t_ren)
        self.assertIn("wall", t_ren)
        self.assertIn("wall_pl", p_ren)
        self.assertLessEqual(len(t_ren["wall"]), 16)
        self.assertLessEqual(len(p_ren["wall_pl"]), 16)

        merged_blob = conv.write_nitro_tex_set(ts_tgt)
        avail_t, avail_p = conv.extract_btx0_resources(merged_blob)
        self.assertEqual(set(avail_t), {"shared", "wall", "roof", t_ren["wall"]})
        self.assertEqual(set(avail_p), {"shared_pl", "wall_pl", "roof_pl", p_ren["wall_pl"]})

    def test_bw2_prop_bundle_and_hgss_bld_props(self) -> None:
        m0 = _build_synthetic_bmd0_with_mat_pairs([("t0", "p0")])
        m1 = _build_synthetic_bmd0_with_mat_pairs([("t1", "p1")])
        base_ab = _build_minimal_ab_bundle([(10, m0)])
        self.assertEqual(conv.append_models_to_prop_bundle(base_ab, []), base_ab)

        alloc = conv.allocate_prop_resource_ids({10, 511}, 2)
        self.assertEqual(alloc, [510, 509])
        extended = conv.append_models_to_prop_bundle(base_ab, [(alloc[0], m1)])
        parsed = conv.parse_bw2_prop_bundle(extended)
        self.assertEqual(parsed["count"], 2)
        self.assertEqual(parsed["resource_ids"], [10, 510])
        # Verify trailing end-of-file offset sentinel in AB header
        end_off = struct.unpack_from("<I", extended, 4 + 8 * 2)[0]
        self.assertEqual(end_off, len(extended))

        # Verify FieldPropSourceInfo coordinate conversion (Z negated, y_shift applied)
        rec = conv.BldRecord(21, -1.5, 1.0, -8.0, 0, 0, 0, 1.0, 1.0, 1.0)
        prop = conv.hgss_bld_to_bw2_prop(rec, 510, y_shift_world=-16.0)
        self.assertEqual(prop["x"], round(-1.5 * 65536))
        self.assertEqual(prop["y"], 0)
        self.assertEqual(prop["z"], round(8.0 * 65536))
        self.assertEqual(prop["resource_id"], 510)

        # Verify matrix-global deduplication across chunk boundaries & particle skipping
        door_border = conv.BldRecord(15, 0.5, 1.0, 17.61, 0, 0, 0, 1.0, 1.0, 1.0)  # global z = 3*32 + 17.61 = 113.61
        wind_fx = conv.BldRecord(28, 0.5, 0.0, 0.5, 0, 0, 0, 1.0, 1.0, 1.0)
        house = conv.BldRecord(21, -1.5, 1.0, -8.0, 0, 0, 0, 1.0, 1.0, 1.0)
        # Adjacent cell (4,4) has Base BB2 door at local z=-14.39 -> global z = 4*32 - 14.39 = 113.61!
        bb2_global = [(4 * 32 + 0.5, 4 * 32 - 14.39)]
        kept = conv.filter_new_hgss_blds([door_border, wind_fx, house], 4, 3, bb2_global)
        self.assertEqual([r.model_id for r in kept], [21])

        # Static buildings whose Base BB2 sec2 prop at the same (x, z) is only a sign/beacon/door
        # (Poké Marts 1/39/63, Glitter Lighthouse 110, Olivine Café 118) must NEVER be dropped.
        for bld_id in (1, 39, 63, 110, 118):
            rec_bld = conv.BldRecord(bld_id, 0.5, 1.0, 17.61, 0, 0, 0, 1.0, 1.0, 1.0)
            kept_bld = conv.filter_new_hgss_blds([rec_bld], 4, 3, bb2_global)
            self.assertEqual([r.model_id for r in kept_bld], [bld_id])

    def test_apply_heartfelt_4slot_seasonal_and_building_injection(self) -> None:
        import json
        import ndspy.narc  # type: ignore[import-untyped]

        class FakeRom:
            def __init__(self, files: dict[str, bytes]) -> None:
                self._files = dict(files)

            def getFileByName(self, path: str) -> bytes:
                return self._files[path]

            def setFileByName(self, path: str, blob: bytes) -> None:
                self._files[path] = blob

        def pack_narc(items: list[bytes]) -> bytes:
            n = ndspy.narc.NARC()
            n.files = list(items)
            return bytes(n.save())

        def make_4slot_areas(pb_id: int, tex_ids: tuple[int, int, int, int]) -> bytes:
            buf = bytearray()
            for tid in tex_ids:
                buf.extend(struct.pack("<HHBBBBBB", pb_id, tid, 0, 0, 1, 0, 0, 1))
            return bytes(buf)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            hg_dir = root / "hg"
            (hg_dir / "Maps/Overworld").mkdir(parents=True)

            # Terrain BMD0 + BTX0 (with real pixel data for NitroTexSet)
            t_px = {"grass01": b"\x11" * 32, "path01": b"\x22" * 32}
            t_pl = {"grass01_pl": b"\xAA" * 32, "path01_pl": b"\xBB" * 32}
            terrain_bmd = _build_synthetic_bmd0_with_mat_pairs(
                [("grass01", "grass01_pl"), ("path01", "path01_pl")],
                tex_pixels=t_px,
                pal_colors=t_pl,
            )
            terrain_btx = _build_full_btx0_with_pixels(list(t_px.items()), list(t_pl.items()))

            # Base prop bundle (pb=0) has 1 animated door model using 'wall'/'wall_pl' (0x44/0xDD)
            base_prop_bmd = _build_synthetic_bmd0_with_mat_pairs([("wall", "wall_pl")])
            base_prop_btx = _build_full_btx0_with_pixels(
                [("wall", b"\x44" * 32)], [("wall_pl", b"\xDD" * 32)]
            )
            base_ab = _build_minimal_ab_bundle([(464, base_prop_bmd)])

            # HGSS building model_id=0 (door, will deduplicate) & model_id=1 (house with COLLIDING 'wall'!)
            hg_house_bmd = _build_synthetic_bmd0_with_mat_pairs(
                [("wall", "wall_pl"), ("roof", "roof_pl")],
                tex_pixels={"wall": b"\x55" * 32, "roof": b"\x66" * 32},
                pal_colors={"wall_pl": b"\xEE" * 32, "roof_pl": b"\xFF" * 32},
            )
            hg_models = [base_prop_bmd, hg_house_bmd]

            # Chunk files: .nsbmd, .per (with 0x6E cave warp at (5,5) that Base BB2 marks blocked!), .bdhc, .bld
            per_raw = bytearray(conv.HGSS_PER_SIZE)
            per_raw[2 * (5 * 32 + 5)] = 0x6E  # walkable in HGSS .per, blocked in Base BB2
            bdhc = _build_synthetic_bdhc(
                pts=[(-16.0, -16.0), (16.0, 16.0)],
                slopes=[(0.0, 1.0, 0.0)],
                consts=[-1.0],
                plates=[(0, 1, 0, 0)],
                stripes=[(16.0, 1, 0)],
                plate_indices=[0],
            )
            # .bld has: mid=0 at (2.0, 1.0, -3.0) [matches BB2 door], mid=1 at (-4.0, 1.0, -5.0) [NEW house!]
            bld_raw = struct.pack(
                "<IiiiIIIiiiII", 0, round(2.0 * 65536), round(1.0 * 65536), round(-3.0 * 65536),
                0, 0, 0, 4096, 4096, 4096, 0, 0,
            ) + struct.pack(
                "<IiiiIIIiiiII", 1, round(-4.0 * 65536), round(1.0 * 65536), round(-5.0 * 65536),
                0, 0, 0, 4096, 4096, 4096, 0, 0,
            )
            stem = hg_dir / "Maps/Overworld/town_00_00"
            stem.with_suffix(".nsbmd").write_bytes(terrain_bmd)
            stem.with_suffix(".per").write_bytes(bytes(per_raw))
            stem.with_suffix(".bdhc").write_bytes(bdhc)
            stem.with_suffix(".bld").write_bytes(bld_raw)
            (hg_dir / "Maps/Overworld/Area_2.nsbtx").write_bytes(terrain_btx)

            # Base BB2 chunk has blocked cave warp at (5,5) and 1 animated door at (2.0, 0.0, -3.0)
            base_per = [[(0x00, 0x00) for _ in range(32)] for _ in range(32)]
            base_per[5][5] = (0x69, 0x80)
            base_sec1 = conv.translate_per_to_bw2_sec1(base_per)
            base_props = conv.pack_bw2_props(
                [{"x": round(2.0 * 65536), "y": 0, "z": round(3.0 * 65536), "rotation_y": 0, "resource_id": 464}]
            )
            base_chunk = conv.pack_bw2_wb_chunk(terrain_bmd, base_sec1, props=base_props)
            mat0 = struct.pack("<IHHII", 1, 1, 1, 0, 0)  # 1x1 matrix: cid=0, zone=0
            ent0 = _build_synthetic_entities(warps=[(5, 5, 0, 1, 1)])

            manifest_path = root / "manifest.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "schema": 1,
                        "chunks": [
                            {
                                "id": "town_0",
                                "label": "Test Town",
                                "role": "playable",
                                "bb2_chunk_id": 0,
                                "bb2_zone_id": 0,
                                "bb2_area_id": 0,
                                "bb2_entities_id": 0,
                                "bb2_matrix_id": 0,
                                "matrix_cell": [0, 0],
                                "chunk_origin": [0, 0],
                                "hg_stem": "Maps/Overworld/town_00_00",
                                "area_nsbtx": "Maps/Overworld/Area_2.nsbtx",
                                "y_shift_world": -16.0,
                                "building_strategy": "inject_hgss_props",
                                "preserve_base_tiles": [[5, 5]],
                                "entity_overrides": {},
                                "acknowledged_critical_drifts": [],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            # Case A: In-place 4-slot seasonal AreaData + static building injection
            z0 = bytearray(48)
            struct.pack_into("<HH", z0, 2, 0, 0)  # area_id=0, matrix_id=0
            rom_inplace = FakeRom(
                {
                    "a/0/0/8": pack_narc([base_chunk]),
                    "a/0/0/9": pack_narc([mat0]),
                    "a/0/1/2": pack_narc([bytes(z0)]),
                    "a/0/1/3": make_4slot_areas(0, (0, 0, 0, 0)),
                    "a/0/1/4": pack_narc([terrain_btx]),
                    "a/1/2/6": pack_narc([ent0]),
                    "a/2/2/5": pack_narc([base_ab]),
                    "a/1/7/4": pack_narc([base_prop_btx]),
                }
            )
            rep_a = applier.apply_heartfelt_johto_maps(
                rom_inplace,
                heartfelt_dir=hg_dir,
                manifest_path=manifest_path,
                hg_building_models=hg_models,
            )
            self.assertEqual(rep_a["applied"], 1)
            self.assertEqual(rep_a["buildings_injected"], 1)
            self.assertEqual(len(rep_a["cloned_areas"]), 0)
            self.assertEqual(len(rep_a["prop_bundles_cloned"]), 1)
            # ALL 4 seasonal slots (Spring..Winter) must point to new tex=1 AND cloned propBundle=1!
            areas_a = rom_inplace.getFileByName("a/0/1/3")
            for slot in range(4):
                pb_s, tex_s = struct.unpack_from("<HH", areas_a, slot * 10)
                self.assertEqual((pb_s, tex_s), (1, 1))
            # Cloned AB bundle has 2 models (464 + 511), and chunk sec2 has 2 props (door + injected house)
            bm_list = ndspy.narc.NARC(rom_inplace.getFileByName("a/2/2/5")).files
            bt_list = ndspy.narc.NARC(rom_inplace.getFileByName("a/1/7/4")).files
            self.assertEqual(len(bm_list), 2)
            self.assertEqual(len(bt_list), 2)
            parsed_pb = conv.parse_bw2_prop_bundle(bytes(bm_list[1]))
            self.assertEqual(parsed_pb["resource_ids"], [464, 511])
            self.assertTrue(conv.verify_nsbmd_textures(parsed_pb["model_blobs"][1], bytes(bt_list[1])).ok)
            ch_out = ndspy.narc.NARC(rom_inplace.getFileByName("a/0/0/8")).files[0]
            _, out_sec1, out_props = conv.unpack_bw2_wb_chunk(bytes(ch_out))
            props_out = conv.unpack_bw2_props(out_props)
            self.assertEqual(len(props_out), 2)
            self.assertEqual(props_out[1]["resource_id"], 511)
            self.assertEqual((props_out[1]["x"], props_out[1]["y"], props_out[1]["z"]), (round(-4.0 * 65536), 0, round(5.0 * 65536)))
            # preserve_base_tiles kept cave warp at (5,5) blocked for BW2 CheckWallWarpEvent!
            self.assertTrue(conv.decode_bw2_sec1_tile(out_sec1, 5, 5)["blocked"])

            # Case B: Cloned 4-slot seasonal AreaData (zone 0 modified, zone 1 unmodified sharing aid=0)
            z1 = bytearray(48)
            struct.pack_into("<HH", z1, 2, 0, 99)  # unmodified zone on different matrix sharing aid=0!
            rom_cloned = FakeRom(
                {
                    "a/0/0/8": pack_narc([base_chunk]),
                    "a/0/0/9": pack_narc([mat0]),
                    "a/0/1/2": pack_narc([bytes(z0) + bytes(z1)]),
                    "a/0/1/3": make_4slot_areas(0, (0, 0, 0, 0)),
                    "a/0/1/4": pack_narc([terrain_btx]),
                    "a/1/2/6": pack_narc([ent0]),
                    "a/2/2/5": pack_narc([base_ab]),
                    "a/1/7/4": pack_narc([base_prop_btx]),
                }
            )
            rep_b = applier.apply_heartfelt_johto_maps(
                rom_cloned,
                heartfelt_dir=hg_dir,
                manifest_path=manifest_path,
                hg_building_models=hg_models,
            )
            self.assertEqual(len(rep_b["cloned_areas"]), 1)
            self.assertEqual(rep_b["cloned_areas"][0]["season_span"], 4)
            self.assertEqual(rep_b["cloned_areas"][0]["cloned_area_id"], 4)
            zdata_b = ndspy.narc.NARC(rom_cloned.getFileByName("a/0/1/2")).files[0]
            self.assertEqual(struct.unpack_from("<H", zdata_b, 2)[0], 4)  # zone 0 -> cloned aid 4..7
            self.assertEqual(struct.unpack_from("<H", zdata_b, 48 + 2)[0], 0)  # zone 1 -> original aid 0..3
            areas_b = rom_cloned.getFileByName("a/0/1/3")
            for slot in range(4):
                # Original slots 0..3 completely untouched (pb=0, tex=0)
                self.assertEqual(struct.unpack_from("<HH", areas_b, slot * 10), (0, 0))
                # Cloned slots 4..7 ALL updated (pb=1, tex=1) — protecting Spring/Summer/Autumn/Winter!
                self.assertEqual(struct.unpack_from("<HH", areas_b, (4 + slot) * 10), (1, 1))

            # Case C: Graceful degradation when HGSS ROM is absent (CI-safe)
            rom_no_hg = FakeRom(
                {
                    "a/0/0/8": pack_narc([base_chunk]),
                    "a/0/0/9": pack_narc([mat0]),
                    "a/0/1/2": pack_narc([bytes(z0)]),
                    "a/0/1/3": make_4slot_areas(0, (0, 0, 0, 0)),
                    "a/0/1/4": pack_narc([terrain_btx]),
                    "a/1/2/6": pack_narc([ent0]),
                    "a/2/2/5": pack_narc([base_ab]),
                    "a/1/7/4": pack_narc([base_prop_btx]),
                }
            )
            rep_c = applier.apply_heartfelt_johto_maps(
                rom_no_hg,
                heartfelt_dir=hg_dir,
                manifest_path=manifest_path,
                hg_rom_path=root / "does_not_exist.nds",
            )
            self.assertEqual(rep_c["applied"], 1)
            self.assertFalse(rep_c["hg_rom_present"])
            self.assertEqual(rep_c["buildings_injected"], 0)
            self.assertEqual(len(rep_c["prop_bundles_cloned"]), 0)


    def test_cave_conversion_y_shift_non_seasonal_and_interior_props(self) -> None:
        import json
        import ndspy.narc  # type: ignore[import-untyped]

        # 1. Verify cave ladder/staircase tile behaviors (0x3C..0x3E, 0x5E..0x5F)
        for beh in (0x3C, 0x3D, 0x3E, 0x5E, 0x5F):
            self.assertEqual(conv.translate_hgss_tile(beh, 0x0A), 0x0084000A)
            self.assertEqual(conv.translate_hgss_tile(beh, 0x00), 0x00800000)
            self.assertEqual(conv.translate_hgss_tile(beh, 0x80), 0x00810001)

        class FakeRom:
            def __init__(self, files: dict[str, bytes]) -> None:
                self._files = dict(files)

            def getFileByName(self, path: str) -> bytes:
                return self._files[path]

            def setFileByName(self, path: str, blob: bytes) -> None:
                self._files[path] = blob

        def pack_narc(items: list[bytes]) -> bytes:
            n = ndspy.narc.NARC()
            n.files = list(items)
            return bytes(n.save())

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            hg_dir = root / "hg"
            (hg_dir / "Maps/Caves").mkdir(parents=True)

            # Cave terrain BMD0 + BTX0
            c_px = {"cave_fl": b"\x33" * 32}
            c_pl = {"cave_fl_pl": b"\xCC" * 32}
            cave_bmd = _build_synthetic_bmd0_with_mat_pairs(
                [("cave_fl", "cave_fl_pl")], tex_pixels=c_px, pal_colors=c_pl
            )
            cave_btx = _build_full_btx0_with_pixels(list(c_px.items()), list(c_pl.items()))

            # Interior prop bundle (a/2/2/6 + a/1/7/5) + HGSS ladder model (model_id=0)
            base_rock_bmd = _build_synthetic_bmd0_with_mat_pairs([("rock", "rock_pl")])
            base_int_btx = _build_full_btx0_with_pixels(
                [("rock", b"\x44" * 32)], [("rock_pl", b"\xDD" * 32)]
            )
            base_int_ab = _build_minimal_ab_bundle([(258, base_rock_bmd)])
            hg_ladder_bmd = _build_synthetic_bmd0_with_mat_pairs(
                [("dun_st", "dun_st_pl")],
                tex_pixels={"dun_st": b"\x77" * 32},
                pal_colors={"dun_st_pl": b"\xEE" * 32},
            )
            hg_models = [hg_ladder_bmd]

            # Cave chunk sitting at HGSS y = +32.0 (const = -2.0 tile units -> y_shift_world = -32.0!)
            # Tile (6,6) is a walkable HGSS ladder warp (0x3C, 0x0A); tile (10,4) is push-in warp (0x6E, 0x0A).
            per_raw = bytearray(conv.HGSS_PER_SIZE)
            for i in range(conv.CHUNK_TILE_COUNT):
                per_raw[2 * i] = 0x08
                per_raw[2 * i + 1] = 0x0A
            per_raw[2 * (6 * 32 + 6)] = 0x3C
            per_raw[2 * (6 * 32 + 6) + 1] = 0x0A
            per_raw[2 * (4 * 32 + 10)] = 0x6E
            per_raw[2 * (4 * 32 + 10) + 1] = 0x0A

            bdhc_32 = _build_synthetic_bdhc(
                pts=[(-16.0, -16.0), (16.0, 16.0)],
                slopes=[(0.0, 1.0, 0.0)],
                consts=[-2.0],  # y = +2.0 tiles = +32.0 world units
                plates=[(0, 1, 0, 0)],
                stripes=[(16.0, 1, 0)],
                plate_indices=[0],
            )
            # Ladder .bld at y = +2.0 tiles (+32.0 world units) -> shifted by -32.0 to y = 0!
            bld_raw = struct.pack(
                "<IiiiIIIiiiII",
                0,
                round(-9.5 * 65536),
                round(2.0 * 65536),
                round(-9.5 * 65536),
                0, 0, 0,
                4096, 4096, 4096,
                0, 0,
            )
            stem = hg_dir / "Maps/Caves/cave_00_00"
            stem.with_suffix(".nsbmd").write_bytes(cave_bmd)
            stem.with_suffix(".per").write_bytes(bytes(per_raw))
            stem.with_suffix(".bdhc").write_bytes(bdhc_32)
            stem.with_suffix(".bld").write_bytes(bld_raw)
            (hg_dir / "Maps/Caves/Area_87.nsbtx").write_bytes(cave_btx)

            # Base BB2 cave chunk at y = 0.0 with walkable ladder warp at (6,6) & blocked wall warp at (10,4)
            base_per = [[(0x08, 0x0A) for _ in range(32)] for _ in range(32)]
            base_per[4][10] = (0x65, 0x80)
            base_sec1 = conv.translate_per_to_bw2_sec1(base_per)
            base_chunk = conv.pack_bw2_wb_chunk(cave_bmd, base_sec1)

            mat0 = struct.pack("<IHHII", 1, 1, 1, 0, 0)
            ent0 = _build_synthetic_entities(
                warps=[
                    (6, 6, 0, 1, 1),   # walkable ladder warp
                    (10, 4, 0, 1, 1),  # blocked push-in cave warp (preserved via preserve_base_tiles)
                ]
            )
            manifest_path = root / "cave_manifest.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "schema": 1,
                        "chunks": [
                            {
                                "id": "cave_test_0_0",
                                "label": "Dark Cave Test (0,0)",
                                "role": "playable",
                                "bb2_chunk_id": 0,
                                "bb2_zone_id": 0,
                                "bb2_area_id": 0,
                                "bb2_entities_id": 0,
                                "bb2_matrix_id": 0,
                                "matrix_cell": [0, 0],
                                "chunk_origin": [0, 0],
                                "hg_stem": "Maps/Caves/cave_00_00",
                                "area_nsbtx": "Maps/Caves/Area_87.nsbtx",
                                "y_shift_world": -32.0,
                                "building_strategy": "inject_hgss_props",
                                "preserve_base_tiles": [[10, 4]],
                                "entity_overrides": {},
                                "acknowledged_critical_drifts": [],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            # Case A: Non-seasonal cave AreaData with byte 9 == 0 (adjacent slot +1 belongs to zone 1)
            z0 = bytearray(48)
            struct.pack_into("<HH", z0, 2, 0, 0)
            z1 = bytearray(48)
            struct.pack_into("<HH", z1, 2, 1, 99)
            areas_b9_zero = (
                struct.pack("<HHHHBB", 0, 0, 58, 8192, 0, 0)  # aid=0: byte 9 == 0 (non-seasonal)
                + struct.pack("<HHHHBB", 0, 0, 58, 8192, 0, 0)  # aid=1: adjacent unmodified zone 1
                + struct.pack("<HHHHBB", 0, 0, 58, 8192, 0, 0)
                + struct.pack("<HHHHBB", 0, 0, 58, 8192, 0, 0)
            )
            rom_a = FakeRom(
                {
                    "a/0/0/8": pack_narc([base_chunk]),
                    "a/0/0/9": pack_narc([mat0]),
                    "a/0/1/2": pack_narc([bytes(z0) + bytes(z1)]),
                    "a/0/1/3": areas_b9_zero,
                    "a/0/1/4": pack_narc([cave_btx]),
                    "a/1/2/6": pack_narc([ent0]),
                    "a/2/2/5": pack_narc([base_int_ab]),
                    "a/1/7/4": pack_narc([base_int_btx]),
                }
            )
            rep_a = applier.apply_heartfelt_johto_maps(
                rom_a,
                heartfelt_dir=hg_dir,
                manifest_path=manifest_path,
                hg_building_models=hg_models,
            )
            self.assertEqual(rep_a["applied"], 1)
            self.assertEqual(rep_a["total_critical_drifts"], 0)
            self.assertEqual(len(rep_a["cloned_areas"]), 0)
            self.assertEqual(rep_a["area_updates"][0]["season_span"], 1)
            out_areas_a = rom_a.getFileByName("a/0/1/3")
            # Slot 0 updated to (pb=1, tex=1); slot 1 (zone 1) completely untouched (pb=0, tex=0)!
            self.assertEqual(struct.unpack_from("<HH", out_areas_a, 0), (1, 1))
            self.assertEqual(struct.unpack_from("<HH", out_areas_a, 10), (0, 0))
            # Verify y_shift_world = -32.0 landed both sec1 height and ladder prop at y == 0.0!
            out_chunk_a = ndspy.narc.NARC(rom_a.getFileByName("a/0/0/8")).files[0]
            out_bmd_a, out_sec1_a, out_props_a = conv.unpack_bw2_wb_chunk(bytes(out_chunk_a))
            self.assertAlmostEqual(conv.decode_bw2_sec1_tile(out_sec1_a, 6, 6)["y_world"], 0.0, delta=0.05)
            self.assertFalse(conv.decode_bw2_sec1_tile(out_sec1_a, 6, 6)["blocked"])
            self.assertTrue(conv.decode_bw2_sec1_tile(out_sec1_a, 10, 4)["blocked"])
            props_a = conv.unpack_bw2_props(out_props_a)
            self.assertEqual(len(props_a), 1)
            self.assertEqual(props_a[0]["y"], 0)  # +32.0 shifted by -32.0 == 0!
            # Verify shift_bmd0_y(-32.0) updated BMD0 root trans.y to -32 * 4096
            mdl_off = struct.unpack_from("<I", out_bmd_a, 16)[0]
            m_rel = struct.unpack_from("<I", out_bmd_a, mdl_off + 8 + 16 + 4)[0]
            m_abs = mdl_off + m_rel
            nd_off = m_abs + 0x40
            n0_rel = struct.unpack_from("<I", out_bmd_a, nd_off + 16 + 4)[0]
            self.assertEqual(struct.unpack_from("<i", out_bmd_a, nd_off + n0_rel + 8)[0], round(-32.0 * 4096))

            # Case B: Real Base BB2 interior cave layout (byte 8 == 1, byte 9 == 1, packed 1 slot apart)
            # Uses interior prop bundle archive a/2/2/6 + a/1/7/5 and leaves a/2/2/5 untouched!
            areas_int = (
                struct.pack("<HHHHBB", 0, 0, 58, 8192, 1, 1)  # aid=0: interior cave (b8=1, b9=1)
                + struct.pack("<HHHHBB", 0, 0, 58, 8192, 1, 1)  # aid=1: adjacent cave (zone 1)
                + struct.pack("<HHHHBB", 0, 0, 58, 8192, 1, 1)
                + struct.pack("<HHHHBB", 0, 0, 58, 8192, 1, 1)
            )
            rom_b = FakeRom(
                {
                    "a/0/0/8": pack_narc([base_chunk]),
                    "a/0/0/9": pack_narc([mat0]),
                    "a/0/1/2": pack_narc([bytes(z0) + bytes(z1)]),
                    "a/0/1/3": areas_int,
                    "a/0/1/4": pack_narc([cave_btx]),
                    "a/1/2/6": pack_narc([ent0]),
                    "a/2/2/5": pack_narc([base_int_ab]),
                    "a/1/7/4": pack_narc([base_int_btx]),
                    "a/2/2/6": pack_narc([base_int_ab]),
                    "a/1/7/5": pack_narc([base_int_btx]),
                }
            )
            rep_b = applier.apply_heartfelt_johto_maps(
                rom_b,
                heartfelt_dir=hg_dir,
                manifest_path=manifest_path,
                hg_building_models=hg_models,
            )
            self.assertEqual(rep_b["applied"], 1)
            self.assertEqual(len(rep_b["cloned_areas"]), 0)
            self.assertEqual(rep_b["area_updates"][0]["season_span"], 1)
            self.assertEqual(len(rep_b["prop_bundles_cloned"]), 1)
            self.assertEqual(rep_b["prop_bundles_cloned"][0]["archive"], "a/2/2/6")
            self.assertEqual(rep_b["prop_bundles_cloned"][0]["tex_archive"], "a/1/7/5")
            # Interior a/2/2/6 + a/1/7/5 grew to 2; exterior a/2/2/5 + a/1/7/4 stayed at 1!
            self.assertEqual(len(ndspy.narc.NARC(rom_b.getFileByName("a/2/2/6")).files), 2)
            self.assertEqual(len(ndspy.narc.NARC(rom_b.getFileByName("a/1/7/5")).files), 2)
            self.assertEqual(len(ndspy.narc.NARC(rom_b.getFileByName("a/2/2/5")).files), 1)
            self.assertEqual(len(ndspy.narc.NARC(rom_b.getFileByName("a/1/7/4")).files), 1)
            # Slot 0 updated to (pb=1, tex=1); slot 1 (adjacent cave) untouched!
            out_areas_b = rom_b.getFileByName("a/0/1/3")
            self.assertEqual(struct.unpack_from("<HH", out_areas_b, 0), (1, 1))
            self.assertEqual(struct.unpack_from("<HH", out_areas_b, 10), (0, 0))


if __name__ == "__main__":
    unittest.main()
