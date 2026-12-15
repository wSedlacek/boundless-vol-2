#!/usr/bin/env python3
"""Declarative headless NDS test harness for bw2-boundless.

Mirrors bw2-3ds's `tools/replay_harness.py` CLI and scenario structure while
running 100% headless in-process via libretro melonDS DS (`tools/headless_nds.py`):

  - Shares the save collection with sibling `bw2-3ds` (`build/save-collection/catalog.json`)
    so NDS and 3DS tests run on the exact same 1 MiB Boundless saves.
  - Caches ROM-SHA + save-SHA bound overworld boot savestates under
    `build/nds-state-cache/` so repeated UI/battle checks boot in <1 second and
    automatically invalidate on any ROM rebuild.
  - Generates labeled contact sheets (`sheet.png`), split top/bot PNGs, Main RAM
    dumps, and structured `report.json` assertion reports.

Usage:
  .venv/bin/python3 tools/nds_harness.py saves list
  .venv/bin/python3 tools/nds_harness.py scenarios list
  .venv/bin/python3 tools/nds_harness.py run nds-route19-overworld
  .venv/bin/python3 tools/nds_harness.py run --tag smoke
  .venv/bin/python3 tools/nds_harness.py adhoc --save boundless-route19-starter \\
      --name check-menu --keys "X,WAIT:45,shot:01_xmenu"
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import struct
import sys
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = ROOT / "tools"
sys.path.insert(0, str(TOOLS_DIR))

import headless_nds  # noqa: E402
from workspace import (  # noqa: E402
    find_bw2_3ds,
    find_libretro_core,
    find_shared_save_collection,
    search_roots,
)


def _load_save_factory():
    repo_3ds = find_bw2_3ds()
    if repo_3ds is None:
        return None
    tools_3ds = str(repo_3ds / "tools")
    if tools_3ds not in sys.path:
        sys.path.append(tools_3ds)
    try:
        import save_factory  # type: ignore
        return save_factory
    except ImportError:
        return None

SCENARIOS_PATH = ROOT / "tests" / "replays" / "nds_scenarios.json"
OUT_ROOT = ROOT / "build" / "nds-replays"
STATE_CACHE_DIR = ROOT / "build" / "nds-state-cache"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(2 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Save collection & ROM resolution
# ---------------------------------------------------------------------------

def load_save_catalog() -> tuple[Path | None, dict]:
    col_dir = find_shared_save_collection()
    if col_dir is None:
        return None, {}
    cat_path = col_dir / "catalog.json"
    if not cat_path.is_file():
        return col_dir, {}
    data = json.loads(cat_path.read_text(encoding="utf-8"))
    return col_dir, data.get("saves", {})


def resolve_save(slug_or_path: str) -> tuple[str, Path]:
    p = Path(slug_or_path).expanduser()
    if p.is_file():
        return p.stem, p.resolve()
    col_dir, saves = load_save_catalog()
    if col_dir is not None and slug_or_path in saves:
        entry = saves[slug_or_path]
        rel = entry.get("file") or f"{slug_or_path}.sav"
        cand = col_dir / rel
        if cand.is_file():
            return slug_or_path, cand.resolve()
    raise FileNotFoundError(
        f"Save {slug_or_path!r} not found as file or in shared save collection "
        f"(collection={col_dir})."
    )


def resolve_rom(variant: str = "redux", explicit: str | None = None) -> Path:
    if explicit:
        p = Path(explicit).expanduser()
        if not p.is_file():
            raise FileNotFoundError(f"ROM not found: {p}")
        return p.resolve()

    # Prefer handoff.json if present
    for base in search_roots():
        hf = base / "output" / "handoff.json"
        if hf.is_file():
            try:
                data = json.loads(hf.read_text(encoding="utf-8"))
                v = data.get("variants", {}).get(variant)
                if v and v.get("rom_path"):
                    rp = Path(v["rom_path"])
                    if rp.is_file():
                        return rp.resolve()
            except (OSError, ValueError):
                pass

    rel_map = {
        "redux": "build/bb2_enhanced_redux.nds",
        "enhanced": "roms/boundless_black2_enhanced.nds",
        "nuzlocke": "build/bb2_enhanced_nuzlocke.nds",
        "redux-nuzlocke": "build/bb2_enhanced_redux_nuzlocke.nds",
    }
    rel = rel_map.get(variant)
    if rel:
        for base in search_roots():
            cand = base / rel
            if cand.is_file():
                return cand.resolve()
    raise FileNotFoundError(
        f"Could not find NDS ROM for variant {variant!r}. Run `make dev` or pass --rom PATH."
    )


def ensure_core() -> Path:
    found = find_libretro_core()
    if found is not None:
        return found
    return headless_nds.ensure_core()


# ---------------------------------------------------------------------------
# Pure-Python PNG helpers (split top/bot + labeled contact sheet, zero Pillow dep)
# ---------------------------------------------------------------------------

def _write_png_rgb(path: Path, width: int, height: int, rgb: bytes) -> None:
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw.extend(rgb[y * stride : (y + 1) * stride])

    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def _capture_shot(
    nds: headless_nds.HeadlessNDS,
    out_dir: Path,
    label: str,
    crop: str = "both",
) -> dict:
    w, h, rgb = nds.get_rgb_frame()
    full_path = out_dir / f"{label}.png"
    _write_png_rgb(full_path, w, h, rgb)
    half = h // 2
    stride = w * 3
    top_rgb = rgb[: half * stride]
    bot_rgb = rgb[half * stride :]
    top_path = out_dir / f"{label}_top.png"
    bot_path = out_dir / f"{label}_bot.png"
    _write_png_rgb(top_path, w, half, top_rgb)
    _write_png_rgb(bot_path, w, h - half, bot_rgb)

    if crop == "top":
        tile = (w, half, top_rgb)
    elif crop == "bot":
        tile = (w, h - half, bot_rgb)
    else:
        tile = (w, h, rgb)

    return {
        "label": label,
        "path": str(full_path),
        "top_path": str(top_path),
        "bot_path": str(bot_path),
        "width": w,
        "height": h,
        "nonblack_top_pct": round(nds.nonblack_pct("top"), 2),
        "nonblack_bot_pct": round(nds.nonblack_pct("bot"), 2),
        "_tile": tile,
    }


def _build_contact_sheet(shots: list[dict], out_path: Path, cols: int = 3) -> Path | None:
    if not shots:
        return None
    tw, th, _ = shots[0]["_tile"]
    cols = max(1, min(cols, len(shots)))
    rows = (len(shots) + cols - 1) // cols
    pad = 8
    header = 18
    sheet_w = cols * (tw + pad) + pad
    sheet_h = rows * (th + header + pad) + pad
    buf = bytearray(sheet_w * sheet_h * 3)
    # Dark slate background (#181a20)
    for i in range(0, len(buf), 3):
        buf[i : i + 3] = b"\x18\x1a\x20"

    def blit(tile_rgb: bytes, ox: int, oy: int, w: int, h: int) -> None:
        s_stride = sheet_w * 3
        t_stride = w * 3
        for y in range(h):
            dst = (oy + y) * s_stride + ox * 3
            src = y * t_stride
            buf[dst : dst + t_stride] = tile_rgb[src : src + t_stride]

    # Tiny 3x5 bitmap font for sheet labels (zero external dependencies)
    FONT = {
        "A": ["010", "101", "111", "101", "101"],
        "B": ["110", "101", "110", "101", "110"],
        "C": ["011", "100", "100", "100", "011"],
        "D": ["110", "101", "101", "101", "110"],
        "E": ["111", "100", "110", "100", "111"],
        "F": ["111", "100", "110", "100", "100"],
        "G": ["011", "100", "101", "101", "011"],
        "H": ["101", "101", "111", "101", "101"],
        "I": ["111", "010", "010", "010", "111"],
        "J": ["001", "001", "001", "101", "010"],
        "K": ["101", "101", "110", "101", "101"],
        "L": ["100", "100", "100", "100", "111"],
        "M": ["101", "111", "101", "101", "101"],
        "N": ["110", "101", "101", "101", "101"],
        "O": ["010", "101", "101", "101", "010"],
        "P": ["110", "101", "110", "100", "100"],
        "Q": ["010", "101", "101", "111", "001"],
        "R": ["110", "101", "110", "101", "101"],
        "S": ["011", "100", "010", "001", "110"],
        "T": ["111", "010", "010", "010", "010"],
        "U": ["101", "101", "101", "101", "111"],
        "V": ["101", "101", "101", "101", "010"],
        "W": ["101", "101", "101", "111", "101"],
        "X": ["101", "101", "010", "101", "101"],
        "Y": ["101", "101", "010", "010", "010"],
        "Z": ["111", "001", "010", "100", "111"],
        "0": ["111", "101", "101", "101", "111"],
        "1": ["010", "110", "010", "010", "111"],
        "2": ["110", "001", "010", "100", "111"],
        "3": ["110", "001", "010", "001", "110"],
        "4": ["101", "101", "111", "001", "001"],
        "5": ["111", "100", "110", "001", "110"],
        "6": ["011", "100", "111", "101", "111"],
        "7": ["111", "001", "010", "010", "010"],
        "8": ["111", "101", "111", "101", "111"],
        "9": ["111", "101", "111", "001", "110"],
        "_": ["000", "000", "000", "000", "111"],
        "-": ["000", "000", "111", "000", "000"],
        " ": ["000", "000", "000", "000", "000"],
    }

    def draw_text(text: str, ox: int, oy: int) -> None:
        cx = ox
        for ch in text.upper():
            glyph = FONT.get(ch, FONT[" "])
            for gy, row_bits in enumerate(glyph):
                for gx, bit in enumerate(row_bits):
                    if bit == "1":
                        for sy in range(2):
                            for sx in range(2):
                                px = cx + gx * 2 + sx
                                py = oy + gy * 2 + sy
                                if 0 <= px < sheet_w and 0 <= py < sheet_h:
                                    idx = (py * sheet_w + px) * 3
                                    buf[idx : idx + 3] = b"\xe8\xec\xf4"
            cx += 8

    for idx, shot in enumerate(shots):
        r, c = divmod(idx, cols)
        ox = pad + c * (tw + pad)
        oy = pad + r * (th + header + pad)
        draw_text(shot["label"][: tw // 8], ox + 2, oy + 4)
        w, h, tile_rgb = shot["_tile"]
        blit(tile_rgb, ox, oy + header, w, h)

    _write_png_rgb(out_path, sheet_w, sheet_h, bytes(buf))
    return out_path


# ---------------------------------------------------------------------------
# Boot sequence with ROM+save SHA-bound savestate caching
# ---------------------------------------------------------------------------

def boot_into_overworld(
    nds: headless_nds.HeadlessNDS,
    *,
    rom_sha: str,
    sav_sha: str,
    mode: str = "cgear_no",
    use_cache: bool = True,
) -> bool:
    """Boot a Boundless save into the overworld (returns True if loaded from cache)."""
    cache_key = f"{rom_sha[:12]}_{sav_sha[:12]}_{mode}.state"
    state_path = STATE_CACHE_DIR / cache_key
    if use_cache and state_path.is_file():
        try:
            nds.load_state(state_path)
            nds.run_frames(2)  # populate framebuffer after state restore
            return True
        except Exception:
            state_path.unlink(missing_ok=True)

    # Fresh boot through intro -> Title -> Main Menu -> Continue -> Overworld
    nds.run_frames(900)
    nds.tap("A", hold=6, gap=180)      # Skip intro
    nds.tap("A", hold=6, gap=180)      # Reach Title screen
    nds.tap("START", hold=6, gap=260)  # Enter Main Menu (CONTINUE highlighted)
    nds.tap("A", hold=6, gap=160)      # Select CONTINUE
    if mode == "cgear_no":
        nds.tap("DOWN", hold=6, gap=30)   # C-Gear -> NO
        nds.tap("A", hold=6, gap=100)     # Confirm NO
        nds.tap("A", hold=6, gap=680)     # "Some functions restricted -> YES" + Season splash -> Overworld
    else:
        nds.run_frames(640)               # Early-game save + Season splash -> Overworld

    if use_cache:
        STATE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        try:
            nds.save_state(state_path)
        except Exception:
            pass
    return False


# ---------------------------------------------------------------------------
# Scenario execution
# ---------------------------------------------------------------------------

def run_scenario(
    name: str,
    spec: dict,
    *,
    variant_override: str | None = None,
    rom_override: str | None = None,
    use_cache: bool = True,
) -> dict:
    t0 = time.monotonic()
    variant = variant_override or spec.get("variant", "redux")
    rom_path = resolve_rom(variant=variant, explicit=rom_override)
    save_slug, save_path = resolve_save(spec["save"])
    core_path = ensure_core()

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_name = re.sub(r"[^a-zA-Z0-9._-]+", "-", name).strip("-") or "nds-run"
    out_dir = OUT_ROOT / f"{stamp}-{safe_name}"
    out_dir.mkdir(parents=True, exist_ok=True)

    cond_summary: dict | None = None
    if spec.get("save_conditions"):
        sf = _load_save_factory()
        if sf is None:
            raise RuntimeError("save_conditions requires sibling bw2-3ds/tools/save_factory.py")
        cond_bytes, cond_summary = sf.apply_conditions(save_path.read_bytes(), spec["save_conditions"])
        cond_path = out_dir / "_conditioned.sav"
        cond_path.write_bytes(cond_bytes)
        save_path = cond_path

    rom_sha = sha256_file(rom_path)
    sav_sha = sha256_file(save_path)

    crop = spec.get("crop", "both")
    cols = int(spec.get("cols", 3))
    shots: list[dict] = []
    ram_reads: dict[str, dict] = {}
    boot_cached = False
    failures: list[str] = []

    with headless_nds.HeadlessNDS(
        rom_path=rom_path,
        sav_path=save_path,
        core_path=core_path,
    ) as nds:
        for step in spec.get("steps", []):
            if "boot" in step:
                boot_cached = boot_into_overworld(
                    nds,
                    rom_sha=rom_sha,
                    sav_sha=sav_sha,
                    mode=str(step["boot"]),
                    use_cache=use_cache,
                )
            elif "wait" in step:
                nds.run_frames(int(step["wait"]))
            elif "tap" in step:
                btn = str(step["tap"]).upper()
                frames = int(step.get("frames", 6))
                gap = int(step.get("gap", 60))
                repeat = int(step.get("repeat", 1))
                for _ in range(repeat):
                    nds.tap(btn, hold=frames, gap=gap)
            elif "hold" in step:
                btn = str(step["hold"]).upper()
                frames = int(step.get("frames", 30))
                gap = int(step.get("gap", 0))
                nds.tap(btn, hold=frames, gap=gap)
            elif "touch" in step:
                xy = step["touch"]
                frames = int(step.get("frames", 6))
                gap = int(step.get("gap", 60))
                nds.touch(int(xy[0]), int(xy[1]), hold=frames, gap=gap)
            elif "shot" in step:
                shots.append(_capture_shot(nds, out_dir, str(step["shot"]), crop=crop))
            elif "read_ram" in step:
                rr = step["read_ram"]
                addr = int(rr["addr"], 0) if isinstance(rr["addr"], str) else int(rr["addr"])
                size = int(rr["size"])
                label = str(rr.get("label", f"ram_{addr:08x}"))
                raw = nds.read_main_ram(addr, size)
                ram_reads[label] = {
                    "addr": f"0x{addr:08x}",
                    "size": size,
                    "hex": raw.hex(),
                }
            elif "assert_nonblack" in step:
                which = str(step["assert_nonblack"])
                min_pct = float(step.get("min_pct", 1.0))
                pct = nds.nonblack_pct(which)
                if pct < min_pct:
                    failures.append(f"nonblack({which})={pct:.2f}% < {min_pct:.2f}%")
            else:
                raise ValueError(f"Unknown NDS scenario step: {step!r}")

    sheet_path = _build_contact_sheet(shots, out_dir / "sheet.png", cols=cols) if shots else None

    # Evaluate assertions
    asserts = spec.get("assert", {})
    min_shots = int(asserts.get("min_shots", 0))
    if len(shots) < min_shots:
        failures.append(f"captured {len(shots)} shots < min_shots {min_shots}")
    if asserts.get("no_black", True):
        for s in shots:
            if s["nonblack_top_pct"] < 0.5 and s["nonblack_bot_pct"] < 0.5:
                failures.append(f"shot {s['label']!r} is completely black")

    elapsed = round(time.monotonic() - t0, 2)
    clean_shots = [{k: v for k, v in s.items() if k != "_tile"} for s in shots]
    report = {
        "schema": 1,
        "platform": "nds",
        "name": name,
        "variant": variant,
        "rom_path": str(rom_path),
        "rom_sha256": rom_sha,
        "save": save_slug,
        "save_path": str(save_path),
        "save_sha256": sav_sha,
        "save_conditions": cond_summary,
        "boot_cached": boot_cached,
        "elapsed_sec": elapsed,
        "out_dir": str(out_dir),
        "sheet": str(sheet_path) if sheet_path else None,
        "shots": clean_shots,
        "ram_reads": ram_reads,
        "passed": len(failures) == 0,
        "failures": failures,
    }
    (out_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def parse_adhoc_keys(keys_str: str) -> list[dict]:
    steps: list[dict] = []
    for raw_tok in keys_str.split(","):
        tok = raw_tok.strip()
        if not tok:
            continue
        parts = tok.split(":")
        head = parts[0].strip()
        upper = head.upper()
        if upper == "WAIT":
            steps.append({"wait": int(parts[1]) if len(parts) > 1 else 60})
        elif head.lower() == "shot":
            steps.append({"shot": parts[1] if len(parts) > 1 else f"shot_{len(steps):02d}"})
        elif head.lower() == "touch":
            x, y = int(parts[1]), int(parts[2])
            gap = int(parts[3]) if len(parts) > 3 else 60
            steps.append({"touch": [x, y], "frames": 6, "gap": gap})
        elif upper in headless_nds.BUTTON_MAP:
            frames = int(parts[1]) if len(parts) > 1 else 6
            gap = int(parts[2]) if len(parts) > 2 else 45
            steps.append({"tap": upper, "frames": frames, "gap": gap})
        else:
            raise ValueError(f"Unrecognized adhoc token: {tok!r}")
    return steps


def print_summary(rep: dict) -> None:
    status = "PASS" if rep["passed"] else "FAIL"
    cache_tag = "cached-boot" if rep.get("boot_cached") else "fresh-boot"
    print(
        f"[{status}] {rep['name']} (nds/{rep['variant']}, {cache_tag}, "
        f"{len(rep['shots'])} shots, {rep['elapsed_sec']}s)"
    )
    if rep.get("sheet"):
        print(f"       sheet:  {rep['sheet']}")
    print(f"       report: {Path(rep['out_dir']) / 'report.json'}")
    for fail in rep.get("failures", []):
        print(f"       FAIL:   {fail}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def load_scenarios() -> dict[str, dict]:
    if not SCENARIOS_PATH.is_file():
        return {}
    return json.loads(SCENARIOS_PATH.read_text(encoding="utf-8")).get("scenarios", {})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sf = _load_save_factory()

    p_saves = sub.add_parser("saves", help="Inspect or mint saves in the shared save collection")
    sub_s = p_saves.add_subparsers(dest="saves_cmd", required=True)
    sub_s.add_parser("list", help="List saves in the shared save collection")
    sub_s.add_parser("presets", help="List built-in save_factory condition presets")
    sub_s.add_parser("settings", help="List all DS/Boundless save.sav & auto-discovered 3DS settings.bin keys")
    p_sm = sub_s.add_parser("make", help="Mint a conditioned 512 KiB or 1 MiB test save into the shared collection")
    p_sm.add_argument("id", help="New catalog slug for the conditioned save")
    p_sm.add_argument("--from", dest="base_save", required=True, help="Base save slug or .sav path")
    p_sm.add_argument("--variant", default=None)
    p_sm.add_argument("--tags", default=None)
    p_sm.add_argument("--desc", default=None)
    p_sm.add_argument("--force", action="store_true")
    if sf is not None:
        sf.add_condition_args(p_sm)

    p_scen = sub.add_parser("scenarios", help="List declarative NDS scenarios")
    p_scen.add_argument("action", choices=("list",), default="list", nargs="?")

    p_run = sub.add_parser("run", help="Run one or more named NDS scenarios")
    p_run.add_argument("target", nargs="?", default=None, help="Scenario name or 'all'")
    p_run.add_argument("--tag", default=None, help="Run all scenarios matching tag")
    p_run.add_argument("--variant", default=None, help="ROM variant override (redux, enhanced, nuzlocke)")
    p_run.add_argument("--rom", default=None, help="Explicit .nds ROM path")
    p_run.add_argument("--no-cache", action="store_true", help="Disable boot savestate caching")

    p_adhoc = sub.add_parser("adhoc", help="Run a one-off NDS key/touch macro")
    p_adhoc.add_argument("--save", required=True, help="Save slug from catalog or .sav path")
    p_adhoc.add_argument("--name", default="adhoc", help="Run label")
    p_adhoc.add_argument("--keys", required=True, help="Comma-separated macro, e.g. 'X,WAIT:45,shot:01_menu,touch:120:96'")
    p_adhoc.add_argument("--variant", default="redux", help="ROM variant (default: redux)")
    p_adhoc.add_argument("--rom", default=None, help="Explicit .nds ROM path")
    p_adhoc.add_argument("--no-boot", action="store_true", help="Skip automatic overworld boot sequence")
    p_adhoc.add_argument("--no-cache", action="store_true", help="Disable boot savestate caching")
    p_adhoc.add_argument("--crop", choices=("both", "top", "bot"), default="both")
    if sf is not None:
        sf.add_condition_args(p_adhoc)

    p_rep = sub.add_parser("report", help="Print summary for a completed run directory")
    p_rep.add_argument("run_dir", type=Path)

    args = parser.parse_args()

    if args.cmd == "saves":
        if args.saves_cmd == "list":
            col_dir, saves = load_save_catalog()
            print(f"Save collection: {col_dir}")
            for slug, info in sorted(saves.items()):
                sz = info.get("size_bytes", 0) // 1024
                tags = ",".join(info.get("tags", []))
                zone = info.get("zone_name", "?")
                print(f"  • {slug:30s} | {sz:4d} KiB | {zone:22s} | {tags}")
            return 0
        if args.saves_cmd == "presets":
            if sf is None:
                print("ERROR: sibling bw2-3ds/tools/save_factory.py not found", file=sys.stderr)
                return 1
            for pname, pspec in sorted(sf.PRESETS.items()):
                print(f"  • {pname:20s} — {pspec['description']}")
            return 0
        if args.saves_cmd == "settings":
            repo_3ds = find_bw2_3ds()
            if repo_3ds is None:
                print("ERROR: sibling bw2-3ds repo not found (set BW2_3DS_DIR)", file=sys.stderr)
                return 1
            import subprocess
            return subprocess.run(
                [sys.executable, str(repo_3ds / "tools" / "replay_harness.py"), "saves", "settings"],
                cwd=repo_3ds,
            ).returncode
        if args.saves_cmd == "make":
            repo_3ds = find_bw2_3ds()
            if repo_3ds is None:
                print("ERROR: sibling bw2-3ds repo not found (set BW2_3DS_DIR)", file=sys.stderr)
                return 1
            import subprocess
            fwd = [sys.executable, str(repo_3ds / "tools" / "replay_harness.py"), "saves", "make"] + sys.argv[3:]
            return subprocess.run(fwd, cwd=repo_3ds).returncode
        return 2

    if args.cmd == "scenarios":
        scenarios = load_scenarios()
        for name, spec in sorted(scenarios.items()):
            tags = ",".join(spec.get("tags", []))
            print(f"  • {name:30s} | save={spec.get('save', '?'):26s} | [{tags}]")
            if spec.get("description"):
                print(f"      {spec['description']}")
        return 0

    if args.cmd == "run":
        scenarios = load_scenarios()
        selected: list[tuple[str, dict]] = []
        if args.tag:
            selected = [(k, v) for k, v in scenarios.items() if args.tag in v.get("tags", [])]
        elif args.target == "all":
            selected = list(scenarios.items())
        elif args.target in scenarios:
            selected = [(args.target, scenarios[args.target])]
        else:
            print(f"ERROR: scenario {args.target!r} not found. Run `scenarios list`.", file=sys.stderr)
            return 2

        if not selected:
            print("ERROR: no matching scenarios found.", file=sys.stderr)
            return 2

        ok = True
        for name, spec in selected:
            rep = run_scenario(
                name,
                spec,
                variant_override=args.variant,
                rom_override=args.rom,
                use_cache=not args.no_cache,
            )
            print_summary(rep)
            if not rep["passed"]:
                ok = False
        return 0 if ok else 1

    if args.cmd == "adhoc":
        steps = ([] if args.no_boot else [{"boot": "continue"}]) + parse_adhoc_keys(args.keys)
        spec: dict = {
            "save": args.save,
            "variant": args.variant,
            "crop": args.crop,
            "steps": steps,
            "assert": {"no_black": True},
        }
        if sf is not None:
            cond = sf.conditions_from_args(args)
            if cond:
                spec["save_conditions"] = cond
        rep = run_scenario(
            args.name,
            spec,
            variant_override=args.variant,
            rom_override=args.rom,
            use_cache=not args.no_cache,
        )
        print_summary(rep)
        return 0 if rep["passed"] else 1

    if args.cmd == "report":
        rp = args.run_dir / "report.json" if args.run_dir.is_dir() else args.run_dir
        print_summary(json.loads(rp.read_text(encoding="utf-8")))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
