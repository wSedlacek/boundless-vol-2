#!/usr/bin/env python3
"""HOME Menu 3D banner harness: static hardware-rule checks (+ optional Azahar probe).

Real 3DS HOME Menu freezes cannot be reproduced by this repo's Azahar setup unless a
full system NAND (with the HOME Menu applet) is present. Azahar NAND here is typically
empty (~0.5 MB), so the default harness is a structural validator that encodes the
crash/freeze rules learnt on hardware (see README.md and pokeplatinum-3ds / CBC).

Usage:
  python3 tools/port/banner3d/harness.py --bnr path/to/banner.bnr
  python3 tools/port/banner3d/harness.py --cgfx path/to/banner.cgfx
  python3 tools/port/banner3d/harness.py --pack romfs/black2-nitrofs-1.pak --manifest romfs/manifest.json
  python3 tools/port/banner3d/harness.py --cia-variant boundless-b2
  python3 tools/port/banner3d/harness.py --bnr banner.bnr --azahar-probe
"""
from __future__ import annotations

import argparse
import json
import os
import struct
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bnr  # noqa: E402
import make_banner  # noqa: E402
import to_cgfx  # noqa: E402

# Hardware-learnt limits (README.md). Platinum's working banner is the upper bound.
MAX_MESHES = 11
MAX_MATERIALS = 5
# Our Boundless / BW2 Kyurem banners that work on hardware stay at these counts.
EXPECTED_MESHES_BW2 = 9
EXPECTED_MATERIALS_BW2 = 3

SOBJ_MESH = 0x1000000
SOBJ_SHAPE = 0x10000001
TXOB_IMAGE = 0x20000011
TXOB_REF = 0x20000004


@dataclass
class Finding:
    severity: str  # error | warn | info
    code: str
    message: str


@dataclass
class Report:
    source: str
    cgfx_bytes: int
    meshes: int = 0
    materials: int = 0
    textures: int = 0
    material_names: list[str] = field(default_factory=list)
    mesh_names: list[str] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(f.severity == "error" for f in self.findings)

    def add(self, severity: str, code: str, message: str) -> None:
        self.findings.append(Finding(severity, code, message))

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "source": self.source,
            "cgfx_bytes": self.cgfx_bytes,
            "meshes": self.meshes,
            "materials": self.materials,
            "textures": self.textures,
            "material_names": self.material_names,
            "mesh_names": self.mesh_names,
            "findings": [asdict(f) for f in self.findings],
        }


def extract_cgfx_from_bnr(data: bytes) -> bytes:
    if data[:4] != b"CBMD":
        raise ValueError("not a CBMD/.bnr banner")
    cwav_off = struct.unpack_from("<I", data, 0x84)[0]
    if cwav_off <= 0x88 or cwav_off > len(data):
        raise ValueError(f"invalid CWAV offset {cwav_off}")
    return bnr.unlz11(data[0x88:cwav_off])


def _dict_names(cgfx: bytes, dict_off: int) -> list[str]:
    if cgfx[dict_off:dict_off + 4] != b"DICT":
        return []
    _size, n_nodes = struct.unpack_from("<II", cgfx, dict_off + 4)
    names: list[str] = []
    node0 = dict_off + 12
    # nNodes under-reports by one in pycgfx output; walk by size when possible.
    nbytes = _size - 12
    n_fit = max(n_nodes, nbytes // 16)
    for i in range(1, n_fit):
        noff = node0 + i * 16
        if noff + 16 > dict_off + _size:
            break
        _refbit, _left, _right, name_rel, _data_rel = struct.unpack_from("<iHHii", cgfx, noff)
        if not name_rel:
            continue
        na = noff + 8 + name_rel
        if not (0 <= na < len(cgfx)):
            continue
        end = cgfx.find(b"\0", na)
        if end < 0:
            continue
        name = cgfx[na:end].decode("ascii", errors="replace")
        if name and name not in names:
            names.append(name)
    return names


def _patricia_lookup(cgfx: bytes, dict_off: int, query: str) -> str | None:
    """NW4C ResDic::FindIndex walk (unsigned refbit compare)."""
    if cgfx[dict_off:dict_off + 4] != b"DICT":
        return None
    _size, n_nodes = struct.unpack_from("<II", cgfx, dict_off + 4)
    if n_nodes <= 1:
        return None
    node0 = dict_off + 12
    nbytes = _size - 12
    n_fit = max(n_nodes, nbytes // 16)

    def node(i: int):
        noff = node0 + i * 16
        refbit, left, right, name_rel, _ = struct.unpack_from("<iHHii", cgfx, noff)
        name = ""
        if name_rel:
            na = noff + 8 + name_rel
            if 0 <= na < len(cgfx):
                name = cgfx[na:cgfx.find(b"\0", na)].decode("ascii", errors="replace")
        return refbit, left, right, name

    q = query.encode("utf-8")

    def bit_at(refbit: int) -> int:
        byte_idx = refbit >> 3
        bit_idx = refbit & 7
        if byte_idx >= len(q):
            return 0
        return (q[byte_idx] >> bit_idx) & 1

    def u32(x: int) -> int:
        return x & 0xFFFFFFFF

    parent_i = 0
    child_i = node(0)[1]  # left of root
    steps = 0
    while True:
        steps += 1
        if steps > n_fit + 5 or child_i >= n_fit:
            return None
        pref, left, right, _ = node(parent_i)
        cref, cleft, cright, cname = node(child_i)
        if u32(pref) <= u32(cref):
            return cname
        parent_i = child_i
        child_i = cright if bit_at(cref) else cleft


def validate_cgfx(cgfx: bytes, *, source: str = "cgfx", expect_bw2_counts: bool = True) -> Report:
    """Validate a banner CGFX against hardware-learnt HOME Menu rules."""
    report = Report(source=source, cgfx_bytes=len(cgfx))
    if cgfx[:4] != b"CGFX":
        report.add("error", "magic", f"expected CGFX magic, got {cgfx[:4]!r}")
        return report

    if len(cgfx) > to_cgfx.CGFX_LIMIT:
        report.add(
            "error",
            "cgfx_limit",
            f"CGFX is {len(cgfx)} bytes; HOME Menu rejects over {to_cgfx.CGFX_LIMIT}",
        )
    elif len(cgfx) > make_banner.SAFE_CGFX:
        report.add(
            "warn",
            "cgfx_safe",
            f"CGFX is {len(cgfx)} bytes; above SAFE_CGFX={make_banner.SAFE_CGFX} (may freeze)",
        )
    else:
        report.add("info", "cgfx_size", f"CGFX {len(cgfx)} bytes (under SAFE_CGFX)")

    file_sz = struct.unpack_from("<I", cgfx, 0xC)[0]
    if file_sz != len(cgfx):
        report.add("error", "cgfx_size_field", f"header file_sz={file_sz} != actual {len(cgfx)}")

    data_size = struct.unpack_from("<I", cgfx, 0x18)[0]
    imag_off = 0x14 + data_size
    if imag_off + 8 > len(cgfx) or cgfx[imag_off:imag_off + 4] != b"IMAG":
        report.add("error", "imag", f"IMAG section missing/invalid at {imag_off}")
        return report

    imag_size = struct.unpack_from("<I", cgfx, imag_off + 4)[0]
    if imag_off + imag_size != len(cgfx):
        report.add("error", "imag_size", "IMAG length must include its eight-byte header")

    # DATA texture dict (index 1)
    tex_cnt, tex_rel = struct.unpack_from("<ii", cgfx, 0x1C + 1 * 8)
    tex_dict = 0x1C + 1 * 8 + 4 + tex_rel if tex_cnt else 0
    tex_names = _dict_names(cgfx, tex_dict) if tex_dict else []
    report.textures = len(tex_names)

    meshes: list[tuple[int, str, int, int]] = []  # off, name, shape_i, mat_i
    shapes: list[tuple[int, str]] = []
    materials: list[tuple[int, str, int, int]] = []  # off, name, tkind, depth_flags

    pos = 0
    while True:
        idx = cgfx.find(b"SOBJ", pos)
        if idx == -1 or idx >= imag_off:
            break
        off = idx - 4
        stype, _sig, _rev, name_rel = struct.unpack_from("<I4sii", cgfx, off)
        na = off + 12 + name_rel
        name = cgfx[na:cgfx.find(b"\0", na)].decode("ascii", errors="replace")
        if stype == SOBJ_MESH:
            shape_i, mat_i = struct.unpack_from("<ii", cgfx, off + 24)
            meshes.append((off, name, shape_i, mat_i))
            if expect_bw2_counts:
                if off + 128 > imag_off or any(cgfx[off+116:off+128]):
                    report.add("error", "mesh_storage", f"{name}: missing zeroed runtime storage")
                if off + 116 <= imag_off:
                    field = off + 112
                    node = field + struct.unpack_from("<i", cgfx, field)[0]
                    end = cgfx.find(b"\0", node, imag_off) if 0 <= node < imag_off else -1
                    if end < 0 or end <= node or not all(32 <= c < 127 for c in cgfx[node:end]):
                        report.add("error", "mesh_node_name", f"{name}: expected a node name string")
        elif stype == SOBJ_SHAPE:
            shapes.append((off, name))
        pos = idx + 4

    pos = 0
    while True:
        idx = cgfx.find(b"MTOB", pos)
        if idx == -1 or idx >= imag_off:
            break
        off = idx - 4
        _t, _s, _r, name_rel, _udc, _udo, _flags, _tcc, tkind = struct.unpack_from(
            "<i4siiiiiii", cgfx, off
        )
        na = off + 12 + name_rel
        name = cgfx[na:cgfx.find(b"\0", na)].decode("ascii", errors="replace")
        # DepthOperation follows MaterialColor(224) + Rasterization(20) after 36-byte header
        depth_flags = struct.unpack_from("<i", cgfx, off + 36 + 224 + 20)[0]
        materials.append((off, name, tkind, depth_flags))
        pos = idx + 4

    report.meshes = len(meshes)
    report.materials = len(materials)
    report.mesh_names = [m[1] for m in meshes]
    report.material_names = [m[1] for m in materials]

    if report.meshes > MAX_MESHES:
        report.add("error", "mesh_count", f"{report.meshes} meshes; HOME Menu froze above {MAX_MESHES}")
    elif expect_bw2_counts and report.meshes > EXPECTED_MESHES_BW2:
        report.add(
            "error",
            "mesh_count_bw2",
            f"{report.meshes} meshes; hardware-proven BW2 banners use {EXPECTED_MESHES_BW2} "
            f"(extra meshes like titledepth have frozen real HOME Menus)",
        )
    else:
        report.add("info", "mesh_count", f"{report.meshes} meshes")

    if report.materials > MAX_MATERIALS:
        report.add(
            "error",
            "material_count",
            f"{report.materials} materials; HOME Menu froze above {MAX_MATERIALS}",
        )
    elif expect_bw2_counts and report.materials > EXPECTED_MATERIALS_BW2:
        report.add(
            "error",
            "material_count_bw2",
            f"{report.materials} materials; hardware-proven BW2 banners use {EXPECTED_MATERIALS_BW2}",
        )
    else:
        report.add("info", "material_count", f"{report.materials} materials")

    if report.meshes != len(shapes):
        report.add(
            "error",
            "mesh_shape_mismatch",
            f"{report.meshes} meshes vs {len(shapes)} shapes",
        )

    # DepthFlag(0) freezes real HOME Menus (observed with #13 title overlays).
    for _off, name, tkind, depth_flags in materials:
        if depth_flags == 0:
            report.add(
                "error",
                "depth_flag_zero",
                f"material {name!r} has DepthFlag(0); freezes real HOME Menu "
                f"(use TestEnabled=1 for translucent, or Test|Mask=3 for opaque)",
            )
        if name in ("vortex", "title", "titledepth") and tkind != 1:
            report.add(
                "error",
                "translucency",
                f"BLEND material {name!r} has transluscency_kind={tkind}, expected 1",
            )

    # Forbidden until re-proven on hardware: extruded titledepth overlay from #13.
    if any(n == "titledepth" for _o, n, *_ in materials) or any(
        "titledepth" in n for _o, n, *_ in meshes
    ):
        report.add(
            "error",
            "titledepth",
            "titledepth mesh/material present; extruded overlay froze HOME Menu on hardware "
            "(reverted pending a proven-safe design)",
        )

    # Every material should resolve a texture (image or ref). Untetextured unlit stages crash.
    img_txob = 0
    pos = 0
    while True:
        idx = cgfx.find(b"TXOB", pos)
        if idx == -1 or idx >= imag_off:
            break
        off = idx - 4
        ttype = struct.unpack_from("<I", cgfx, off)[0]
        if ttype == TXOB_IMAGE:
            img_txob += 1
            if expect_bw2_counts:
                if off + 60 > imag_off:
                    report.add("error", "texture_record", "Truncated image texture")
                    break
                image = off + 56 + struct.unpack_from("<i", cgfx, off + 56)[0]
                if not 0 <= image <= imag_off - 32:
                    report.add("error", "texture_record", "Invalid image descriptor")
                    break
                size, rel = struct.unpack_from("<Ii", cgfx, image + 8)
                start = image + 12 + rel
                if start < imag_off + 8 or start + size > len(cgfx) or not size:
                    report.add("error", "texture_range", "Texture data outside IMAG")
                elif start % 128:
                    report.add("error", "texture_alignment", f"Unaligned texture at {start:#x}")
        pos = idx + 4
    if img_txob < 1:
        report.add("error", "textures", "no ImageTexture TXOBs found")
    elif img_txob < report.materials and report.materials > 0:
        # Shared textures are OK (refs); only warn if fewer images than expected names.
        report.add("info", "texture_share", f"{img_txob} image textures for {report.materials} materials")

    # Patricia round-trip for texture names (broken bone dicts freeze HOME Menu).
    if tex_dict and tex_names:
        bad = []
        for name in tex_names:
            got = _patricia_lookup(cgfx, tex_dict, name)
            if got != name:
                bad.append((name, got))
        if bad:
            report.add("error", "texture_dict", f"texture DICT lookup mismatches: {bad}")
        else:
            report.add("info", "texture_dict", f"texture DICT ok ({len(tex_names)} names)")

    # mesh_node_name must point at a Bone (relative ptr); check last int of SOBJMesh lands in DATA.
    for off, name, _shape_i, mat_i in meshes:
        if mat_i < 0 or mat_i >= report.materials:
            report.add("error", "mesh_material", f"mesh {name!r} material_index={mat_i} out of range")
        # mesh_node_name is the final i32 of the SOBJMesh struct (after 18 pad ints)
        mnode_rel_off = off + 24 + 16 + 72
        if mnode_rel_off + 4 > imag_off:
            report.add("error", "mesh_node", f"mesh {name!r} mesh_node_name field past DATA")
            continue
        mnode_rel = struct.unpack_from("<i", cgfx, mnode_rel_off)[0]
        mnode_abs = mnode_rel_off + mnode_rel
        if not (0x40 <= mnode_abs < imag_off):
            report.add(
                "error",
                "mesh_node",
                f"mesh {name!r} mesh_node_name points outside DATA (@{mnode_abs})",
            )

    if report.ok and not any(f.severity == "error" for f in report.findings):
        report.add("info", "summary", "passed hardware-rule checks")
    return report


def validate_bnr(path: Path | str, **kwargs) -> Report:
    data = Path(path).read_bytes()
    cgfx = extract_cgfx_from_bnr(data)
    return validate_cgfx(cgfx, source=str(path), **kwargs)


def build_cgfx_from_pack(
    pack: Path | str,
    manifest: Path | str,
    *,
    kyurem: str = "black",
    title_art: Path | str | None = None,
) -> tuple[bytes, dict]:
    """Build banner CGFX bytes from a staged .pak (same path as make_banner)."""
    import rom
    import title_logo
    import pngio
    import scene

    pack_s, man_s = os.fspath(pack), os.fspath(manifest)
    _, archive = rom.file_from_pak(pack_s, man_s, make_banner.TITLE_ARCHIVE)
    tag, nsbmd, nsbca, _ = make_banner.kyurem_from_archive(archive, kyurem)
    title_logo_archive = None
    if title_art is None:
        try:
            _, title_logo_archive = rom.file_from_pak(pack_s, man_s, make_banner.TITLE_LOGO_ARCHIVE)
        except Exception:
            title_logo_archive = None

    with tempfile.TemporaryDirectory() as tmp:
        title_path = None
        if title_art is not None:
            title_path = os.fspath(title_art)
        elif title_logo_archive is not None:
            lw, lh, lrgba = title_logo.build_banner_logo_rgba(title_logo_archive)
            title_path = os.path.join(tmp, "rom_title.png")
            pngio.write(title_path, lw, lh, lrgba)
        art = str(HERE / "art")
        backdrop = os.path.join(art, scene.BACKDROPS.get(tag, scene.VORTEX[0]))
        if not os.path.isfile(backdrop):
            backdrop = os.path.join(art, scene.VORTEX[0])
        cgfx = b""
        step = make_banner.KEY_STEPS[-1]
        for step in make_banner.KEY_STEPS:
            gltf = scene.build(
                tag, nsbmd, nsbca, art, tmp, step, title_art=title_path, backdrop_art=backdrop
            )
            cgfx = to_cgfx.convert(gltf)
            if len(cgfx) <= make_banner.SAFE_CGFX:
                break
        meta = {"kyurem": tag, "key_step": step, "cgfx_bytes": len(cgfx)}
        return cgfx, meta


def resolve_cia_variant_paths(variant: str) -> tuple[Path, Path, Path | None]:
    """Return (pack, manifest, bnr_or_none) for a staged CIA variant."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from tools.workspace import search_roots

    candidates = [base / "build" / "cia-variants" / variant for base in search_roots(ROOT)]
    # Prefer a worktree-local variant that has romfs; fall back to main checkout.
    for base in candidates:
        pack = base / "romfs" / "black2-nitrofs-1.pak"
        man = base / "romfs" / "manifest.json"
        bnr_path = base / f"{variant}.bnr"
        if pack.is_file() and man.is_file():
            return pack, man, bnr_path if bnr_path.is_file() else None
    raise FileNotFoundError(
        f"staged pack/manifest not found for variant {variant!r}; "
        f"tried: {', '.join(str(c) for c in candidates)}"
    )


def azahar_home_menu_available() -> tuple[bool, str]:
    """Return whether Azahar's host NAND looks like it has a HOME Menu applet."""
    nand = Path.home() / "Library" / "Application Support" / "Azahar" / "nand"
    if not nand.is_dir():
        return False, f"Azahar NAND missing ({nand})"
    # HOME Menu / System Menu titles live under title/00040030 or 00040010.
    hits = list(nand.glob("**/title/00040030/**")) + list(nand.glob("**/title/00040010/**"))
    size = sum(p.stat().st_size for p in nand.rglob("*") if p.is_file())
    if not hits or size < 8 * 1024 * 1024:
        return (
            False,
            f"Azahar NAND has no HOME Menu system titles ({size} bytes); "
            "dump a 3DS system NAND into Azahar to enable --azahar-probe",
        )
    return True, f"HOME Menu titles present ({len(hits)} paths, nand={size} bytes)"


def azahar_probe_note() -> Finding:
    ok, msg = azahar_home_menu_available()
    if ok:
        return Finding(
            "info",
            "azahar_probe",
            msg + " — full HOME Menu render probe is not automated yet; use hardware NSA for freezes",
        )
    return Finding("warn", "azahar_probe", msg)


def format_report(report: Report) -> str:
    lines = [
        f"{'PASS' if report.ok else 'FAIL'}  {report.source}",
        f"  cgfx={report.cgfx_bytes}  meshes={report.meshes}  materials={report.materials}  "
        f"textures={report.textures}",
    ]
    if report.material_names:
        lines.append(f"  materials: {', '.join(report.material_names)}")
    for f in report.findings:
        lines.append(f"  [{f.severity}] {f.code}: {f.message}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--bnr", type=Path, help="validate an existing .bnr")
    src.add_argument("--cgfx", type=Path, help="validate a raw .cgfx")
    src.add_argument("--pack", type=Path, help="build from BW2PAK and validate")
    src.add_argument(
        "--cia-variant",
        help="build/validate from staged build/cia-variants/<name>/romfs (or .bnr if present)",
    )
    parser.add_argument("--manifest", type=Path, help="manifest.json for --pack")
    parser.add_argument("--kyurem", choices=("black", "white"), default="black")
    parser.add_argument("--title-art", type=Path, default=None)
    parser.add_argument("--json-out", type=Path, help="write machine-readable report JSON")
    parser.add_argument(
        "--azahar-probe",
        action="store_true",
        help="note whether Azahar can render HOME Menu banners on this machine",
    )
    parser.add_argument(
        "--allow-extra-meshes",
        action="store_true",
        help="do not fail BW2 banners that exceed the proven 9-mesh / 3-material counts",
    )
    args = parser.parse_args(argv)

    expect_bw2 = not args.allow_extra_meshes
    if args.bnr:
        report = validate_bnr(args.bnr, expect_bw2_counts=expect_bw2)
    elif args.cgfx:
        report = validate_cgfx(args.cgfx.read_bytes(), source=str(args.cgfx), expect_bw2_counts=expect_bw2)
    elif args.pack:
        if args.manifest is None:
            parser.error("--pack requires --manifest")
        cgfx, meta = build_cgfx_from_pack(args.pack, args.manifest, kyurem=args.kyurem, title_art=args.title_art)
        report = validate_cgfx(cgfx, source=f"pack:{args.pack}", expect_bw2_counts=expect_bw2)
        report.add("info", "build", f"built kyurem={meta['kyurem']} key_step={meta['key_step']}")
    else:
        pack, man, bnr_path = resolve_cia_variant_paths(args.cia_variant)
        if bnr_path is not None and args.title_art is None:
            report = validate_bnr(bnr_path, expect_bw2_counts=expect_bw2)
        else:
            cgfx, meta = build_cgfx_from_pack(pack, man, kyurem=args.kyurem, title_art=args.title_art)
            report = validate_cgfx(
                cgfx, source=f"cia-variant:{args.cia_variant}", expect_bw2_counts=expect_bw2
            )
            report.add("info", "build", f"built kyurem={meta['kyurem']} key_step={meta['key_step']}")

    if args.azahar_probe:
        report.findings.append(azahar_probe_note())

    print(format_report(report))
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8")
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
