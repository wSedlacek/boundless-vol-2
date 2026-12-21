#!/usr/bin/env python3
"""Unified NDS + 3DS headless testbed core and CLI for boundless-vol-2.

Provides one shared scenario catalog (`tests/replays/scenarios.json`), one shared
step DSL (`boot`, `wait`, `tap`, `hold`, `touch`, `shot`, `shot_range`, `repeat`),
one shared save collection & conditioning pipeline (`tools/port/save_factory.py`),
one shared PNG/contact-sheet generator, and one unified `report.json` schema across:

  - NDS backend (`tools/nds/nds_harness.py`): in-process libretro melonDS DS
  - 3DS backend (`tools/port/replay_harness.py`): hidden zero-keyboard Azahar sandbox
  - Parity mode (`--platform both`): runs both platforms on the exact same save and
    collects side-by-side contact sheets + `parity_report.json` under `build/parity/`

Usage:
  python3 tools/testbed.py saves list
  python3 tools/testbed.py scenarios list [--platform nds|3ds|both] [--tag smoke]
  python3 tools/testbed.py run boundless-route19-overworld --platform both
  python3 tools/testbed.py run --platform nds --tag smoke
  python3 tools/testbed.py run --platform 3ds --tag smoke
  python3 tools/testbed.py adhoc --platform nds --save boundless-route19-starter --keys "X,wait:45,shot:menu"
  python3 tools/testbed.py report <run_dir>
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import struct
import sys
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
TOOLS_DIR = ROOT / "tools"
PORT_TOOLS_DIR = TOOLS_DIR / "port"
NDS_TOOLS_DIR = TOOLS_DIR / "nds"
for _p in (str(ROOT), str(TOOLS_DIR), str(PORT_TOOLS_DIR), str(NDS_TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

SCENARIOS_PATH = ROOT / "tests" / "replays" / "scenarios.json"
PLATFORMS = ("nds", "3ds")
PLATFORM_CHOICES = ("nds", "3ds", "both")

VALID_BUTTONS = frozenset({
    "A", "B", "SELECT", "START", "RIGHT", "LEFT", "UP", "DOWN", "R", "L", "X", "Y", "ZL",
})

# Default deterministic 3DS boot macros matching NDS `{"boot": "continue" | "cgear_no"}`.
BOOT_3DS_STEPS: dict[str, list[dict]] = {
    "continue": [
        {"wait": 300, "zl": True},
        {"tap": "A", "frames": 8, "gap": 150, "repeat": 8, "zl": True},
        {"wait": 180, "zl": False},
    ],
    "cgear_no": [
        {"wait": 300, "zl": True},
        {"tap": "A", "frames": 8, "gap": 150, "repeat": 8, "zl": True},
        {"wait": 120, "zl": True},
    ],
}


# ---------------------------------------------------------------------------
# Basic utilities
# ---------------------------------------------------------------------------

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(2 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def validate_slug(slug: str) -> str:
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}", slug):
        raise ValueError(f'invalid save/scenario id {slug!r}: use letters, digits, ".", "_", "-"')
    return slug


def normalize_crop(crop: str | None) -> str:
    val = (crop or "both").strip().lower()
    if val in ("bot", "bottom"):
        return "bottom"
    if val == "top":
        return "top"
    if val == "both":
        return "both"
    raise ValueError(f"unsupported crop {crop!r} (expected top, bottom, or both)")


def allocate_run_dir(out_root: Path, name: str, out_dir: Path | None = None) -> Path:
    """Create a collision-free output directory even when parallel runs start in the same second."""
    if out_dir is not None:
        resolved = Path(out_dir).resolve()
        resolved.mkdir(parents=True, exist_ok=True)
        return resolved
    out_root.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^a-zA-Z0-9._-]+", "-", name).strip("-") or "run"
    slug = validate_slug(safe[:64])
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    base = out_root / f"{stamp}-{slug}"
    try:
        base.mkdir(parents=True, exist_ok=False)
        return base.resolve()
    except FileExistsError:
        for _ in range(32):
            candidate = out_root / f"{stamp}-{slug}-{os.getpid()}-{secrets.token_hex(2)}"
            try:
                candidate.mkdir(parents=True, exist_ok=False)
                return candidate.resolve()
            except FileExistsError:
                continue
        raise


# ---------------------------------------------------------------------------
# Unified Step DSL & Adhoc Macro Parser
# ---------------------------------------------------------------------------

def parse_touch_token(token: str) -> tuple[int, int] | None:
    """Parse `T<x>_<y>` into validated DS touch coordinates (0..255, 0..191)."""
    m = re.fullmatch(r"T(\d+)_(\d+)", token.strip().upper())
    if not m:
        return None
    x, y = int(m.group(1)), int(m.group(2))
    if not (0 <= x < 256 and 0 <= y < 192):
        raise ValueError(f"touch coordinate out of DS bounds (256x192): {token!r}")
    return x, y


def format_touch_token(x: int, y: int) -> str:
    ix, iy = int(x), int(y)
    if not (0 <= ix < 256 and 0 <= iy < 192):
        raise ValueError(f"touch coordinate out of DS bounds (256x192): ({ix}, {iy})")
    return f"T{ix}_{iy}"


def parse_replay_clock(value: str) -> str:
    try:
        clock = dt.datetime.strptime(value, "%Y-%m-%d-%H-%M")
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Expected a valid YYYY-MM-DD-HH-MM clock") from exc
    if not 2000 <= clock.year <= 2099 or value != clock.strftime("%Y-%m-%d-%H-%M"):
        raise argparse.ArgumentTypeError("Use YYYY-MM-DD-HH-MM with a year from 2000 to 2099")
    return value


def parse_adhoc_keys(spec: str, *, zl: bool = False) -> list[dict]:
    """Parse concise CLI macro shared across NDS & 3DS.

    Supported tokens (comma-separated):
      - `wait:N` / `WAIT:N`           -> wait N frames
      - `shot:label`                  -> capture screenshot
      - `touch:x:y[:gap]`             -> DS touchscreen tap at (x, y)
      - `T<x>_<y>[:frames]`           -> DS touchscreen hold/tap at (x, y)
      - `BTN*repeat`                  -> tap BTN repeat times
      - `BTN:frames`                  -> hold BTN for frames
      - `BTN:frames:gap`              -> tap BTN for frames then wait gap
      - `BTN`                         -> single tap
      - trailing `+` on any token     -> hold ZL (4x fast-forward on 3DS)
    """
    steps: list[dict] = []
    for raw in spec.split(","):
        token = raw.strip()
        if not token:
            continue
        step_zl = zl
        if token.endswith("+") and len(token) > 1:
            token = token[:-1].strip()
            step_zl = True
        low = token.lower()
        if low.startswith("wait:"):
            steps.append({"wait": int(token.split(":", 1)[1]), "zl": step_zl})
        elif low == "wait":
            steps.append({"wait": 60, "zl": step_zl})
        elif low.startswith("shot:"):
            steps.append({"shot": token.split(":", 1)[1].strip()})
        elif low == "shot":
            steps.append({"shot": f"shot_{len(steps):02d}"})
        elif low.startswith("touch:"):
            parts = token.split(":")
            if len(parts) < 3:
                raise ValueError(f"invalid touch token {token!r}; expected touch:x:y[:gap]")
            x, y = int(parts[1]), int(parts[2])
            gap = int(parts[3]) if len(parts) > 3 else 60
            steps.append({"touch": [x, y], "frames": 6, "gap": gap, "zl": step_zl})
        elif ":" in token:
            parts = token.split(":")
            btn = parts[0].strip().upper()
            frames = int(parts[1])
            if len(parts) >= 3:
                gap = int(parts[2])
                steps.append({"tap": btn, "frames": frames, "gap": gap, "zl": step_zl})
            else:
                steps.append({"hold": btn, "frames": frames, "zl": step_zl})
        elif "*" in token:
            btn, rep = token.split("*", 1)
            steps.append({"tap": btn.strip().upper(), "frames": 6, "gap": 18, "repeat": int(rep), "zl": step_zl})
        else:
            steps.append({"tap": token.upper(), "frames": 6, "gap": 20, "zl": step_zl})
    return steps


def expand_3ds_boot_step(mode: str, *, wait_after: int | None = None) -> list[dict]:
    """Expand a declarative `{"boot": mode}` step into 3DS script steps."""
    key = mode.strip().lower()
    if key not in BOOT_3DS_STEPS:
        raise ValueError(f"unsupported boot mode {mode!r} (expected {', '.join(sorted(BOOT_3DS_STEPS))})")
    steps = [dict(s) for s in BOOT_3DS_STEPS[key]]
    if wait_after is not None:
        steps[-1] = {**steps[-1], "wait": int(wait_after)}
    return steps


# ---------------------------------------------------------------------------
# Unified Scenario Catalog (`tests/replays/scenarios.json`)
# ---------------------------------------------------------------------------

def load_scenarios_doc(path: Path = SCENARIOS_PATH) -> dict:
    if not path.is_file():
        return {"schema": 2, "scenarios": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def scenario_platforms(spec: dict) -> tuple[str, ...]:
    raw = spec.get("platforms")
    if raw is None:
        # Backwards compatibility with legacy single-platform specs
        if spec.get("target"):
            return ("3ds",)
        if spec.get("variant"):
            return ("nds",)
        return ("3ds",)
    plats = tuple(str(p).lower() for p in raw)
    for p in plats:
        if p not in PLATFORMS:
            raise ValueError(f"unsupported platform {p!r} in scenario spec")
    return plats


def resolve_scenario_name(scenarios: dict[str, dict], query: str) -> str | None:
    """Resolve a canonical scenario ID or declared alias."""
    if query in scenarios:
        return query
    for canonical, spec in scenarios.items():
        if query in spec.get("aliases", ()):
            return canonical
    return None


def resolve_scenario_for_platform(name: str, spec: dict, platform: str) -> dict:
    """Materialize a flat platform-specific scenario spec from a unified catalog entry."""
    if platform not in PLATFORMS:
        raise ValueError(f"unsupported platform {platform!r}")
    plats = scenario_platforms(spec)
    if platform not in plats:
        raise ValueError(f"scenario {name!r} supports platforms {list(plats)}, not {platform!r}")

    steps_by_plat = spec.get("steps_by_platform") or {}
    steps = steps_by_plat.get(platform, spec.get("steps"))
    if steps is None and "script_file" not in spec:
        raise ValueError(f"scenario {name!r} has no steps for platform {platform!r}")

    asserts = dict(spec.get("assert") or {})
    assert_by_plat = (spec.get("assert_by_platform") or {}).get(platform)
    if assert_by_plat:
        asserts.update(assert_by_plat)

    crop_by_plat = spec.get("crop_by_platform") or {}
    cols_by_plat = spec.get("cols_by_platform") or {}
    crop = normalize_crop(crop_by_plat.get(platform, spec.get("crop", "both")))
    cols = int(cols_by_plat.get(platform, spec.get("cols", 3)))

    resolved: dict = {
        "name": name,
        "platform": platform,
        "description": spec.get("description", ""),
        "save": spec.get("save"),
        "tags": list(spec.get("tags", ())),
        "crop": crop,
        "cols": cols,
        "assert": asserts,
    }
    if steps is not None:
        resolved["steps"] = steps
    for opt_key in (
        "script_file",
        "variant",
        "target",
        "timeout",
        "until",
        "clock",
        "remaster_text",
        "options_text",
        "settings",
        "save_conditions",
        "sheet",
    ):
        if opt_key in spec:
            resolved[opt_key] = spec[opt_key]
    return resolved


def select_scenarios(
    scenarios: dict[str, dict],
    *,
    name: str | None = None,
    tag: str | None = None,
    platform: str | None = None,
) -> list[str]:
    """Select canonical scenario names filtered by name/alias, tag, and platform."""
    def matches_platform(spec: dict) -> bool:
        if not platform:
            return True
        plats = scenario_platforms(spec)
        if platform == "both":
            return "nds" in plats and "3ds" in plats
        return platform in plats

    if tag:
        found = [
            k for k, v in sorted(scenarios.items())
            if tag in v.get("tags", []) and matches_platform(v)
        ]
        if not found:
            raise ValueError(f"no scenarios matched tag={tag!r}, platform={platform!r}")
        return found
    if name == "all":
        found = [k for k, v in sorted(scenarios.items()) if matches_platform(v)]
        if not found:
            raise ValueError(f"no scenarios matched platform={platform!r}")
        return found
    if name:
        canonical = resolve_scenario_name(scenarios, name)
        if canonical is None:
            raise KeyError(f'unknown scenario {name!r} (run "scenarios list" to see available ones)')
        if not matches_platform(scenarios[canonical]):
            raise ValueError(
                f"scenario {canonical!r} supports {list(scenario_platforms(scenarios[canonical]))}, "
                f"not platform={platform!r}"
            )
        return [canonical]
    raise ValueError('specify a scenario name, "all", or --tag <tag>')


# ---------------------------------------------------------------------------
# Shared Save Conditioning
# ---------------------------------------------------------------------------

def prepare_conditioned_save(
    save_path: Path,
    save_entry: dict,
    scenario: dict,
    *,
    collection_dir: Path,
    temp_dir: Path,
) -> tuple[Path, dict | None, bytes | None, str | None]:
    """Apply sidecar settings.bin and scenario `save_conditions`/`settings` uniformly."""
    import save_factory  # type: ignore

    settings_bin: bytes | None = None
    options_text: str | None = None
    summary: dict | None = None

    if save_entry.get("settings_bin"):
        sidecar = collection_dir / save_entry["settings_bin"]
        if sidecar.is_file():
            settings_bin = sidecar.read_bytes()

    effective = dict(scenario.get("save_conditions") or {})
    if scenario.get("settings"):
        merged_s = dict(effective.get("settings") or {})
        merged_s.update(scenario["settings"])
        effective["settings"] = merged_s

    if not effective:
        return save_path, None, settings_bin, options_text

    cond_bytes, summary = save_factory.apply_conditions(save_path.read_bytes(), effective)
    temp_dir.mkdir(parents=True, exist_ok=True)
    cond_path = temp_dir / "conditioned.sav"
    cond_path.write_bytes(cond_bytes)
    if summary.get("settings_bin_hex"):
        settings_bin = bytes.fromhex(summary["settings_bin_hex"])
    if summary.get("options_text"):
        options_text = summary["options_text"]
    return cond_path, summary, settings_bin, options_text


# ---------------------------------------------------------------------------
# Shared PNG Writer & Contact Sheet Builder (Pillow with pure-Python fallback)
# ---------------------------------------------------------------------------

def write_png_rgb(path: Path, width: int, height: int, rgb: bytes) -> None:
    """Write an RGB888 PNG without requiring Pillow."""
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


def _read_png_rgb(path: Path) -> tuple[int, int, bytes] | None:
    """Minimal stdlib RGB888 PNG reader (supports filter-0 PNGs written by `write_png_rgb`)."""
    data = path.read_bytes()
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos = 8
    width = height = 0
    idat = bytearray()
    while pos + 12 <= len(data):
        length = struct.unpack_from(">I", data, pos)[0]
        tag = data[pos + 4 : pos + 8]
        payload = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR" and len(payload) >= 13:
            width, height, bit_depth, color_type = struct.unpack_from(">IIBB", payload, 0)
            if bit_depth != 8 or color_type != 2:
                return None
        elif tag == b"IDAT":
            idat.extend(payload)
        elif tag == b"IEND":
            break
    if width <= 0 or height <= 0 or not idat:
        return None
    raw = zlib.decompress(bytes(idat))
    stride = width * 3
    if len(raw) != height * (1 + stride):
        return None
    rgb = bytearray(height * stride)
    for y in range(height):
        row_off = y * (1 + stride)
        if raw[row_off] != 0:
            return None
        rgb[y * stride : (y + 1) * stride] = raw[row_off + 1 : row_off + 1 + stride]
    return width, height, bytes(rgb)


_MINI_FONT = {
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


def build_contact_sheet(
    shots: list[dict],
    dest: Path,
    *,
    crop: str = "both",
    cols: int = 3,
) -> Path | None:
    """Build a uniform labeled contact sheet for NDS or 3DS shot lists."""
    if not shots:
        return None
    key = normalize_crop(crop)
    cols = max(1, min(int(cols), len(shots)))

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        Image = None  # type: ignore
        ImageDraw = None  # type: ignore

    if Image is not None:
        paths = [(s["label"], Path(s[key])) for s in shots if s.get(key) and Path(s[key]).is_file()]
        if not paths:
            return None
        with Image.open(paths[0][1]) as sample:
            tw, th = sample.size
        pad = 6
        header = 18
        rows = (len(paths) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + header + pad) + pad), (24, 26, 32))
        draw = ImageDraw.Draw(sheet)
        for idx, (label, p) in enumerate(paths):
            with Image.open(p) as im:
                tile = im.convert("RGB")
                if tile.size != (tw, th):
                    tile = tile.resize((tw, th))
            r, c = divmod(idx, cols)
            ox = pad + c * (tw + pad)
            oy = pad + r * (th + header + pad)
            draw.rectangle([ox, oy, ox + tw, oy + header - 1], fill=(14, 16, 20))
            draw.text((ox + 4, oy + 3), label, fill=(240, 232, 130))
            sheet.paste(tile, (ox, oy + header))
        dest.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(dest)
        return dest

    # Pure-Python fallback when Pillow is not installed (reads `_tile` or RGB888 PNG from disk)
    tiles: list[tuple[str, tuple[int, int, bytes]]] = []
    for s in shots:
        if "_tile" in s:
            tiles.append((s["label"], s["_tile"]))
        elif s.get(key) and Path(s[key]).is_file():
            decoded = _read_png_rgb(Path(s[key]))
            if decoded is not None:
                tiles.append((s["label"], decoded))
    if not tiles:
        return None
    tw, th, _ = tiles[0][1]
    pad = 8
    header = 18
    rows = (len(tiles) + cols - 1) // cols
    sheet_w = cols * (tw + pad) + pad
    sheet_h = rows * (th + header + pad) + pad
    buf = bytearray(sheet_w * sheet_h * 3)
    for i in range(0, len(buf), 3):
        buf[i : i + 3] = b"\x18\x1a\x20"

    def draw_text(text: str, ox: int, oy: int) -> None:
        cx = ox
        for ch in text.upper():
            glyph = _MINI_FONT.get(ch, _MINI_FONT[" "])
            for gy, row_bits in enumerate(glyph):
                for gx, bit in enumerate(row_bits):
                    if bit == "1":
                        for sy in range(2):
                            for sx in range(2):
                                px, py = cx + gx * 2 + sx, oy + gy * 2 + sy
                                if 0 <= px < sheet_w and 0 <= py < sheet_h:
                                    idx = (py * sheet_w + px) * 3
                                    buf[idx : idx + 3] = b"\xf0\xe8\x82"
            cx += 8

    for idx, (label, (w, h, tile_rgb)) in enumerate(tiles):
        r, c = divmod(idx, cols)
        ox = pad + c * (tw + pad)
        oy = pad + r * (th + header + pad)
        draw_text(label[: tw // 8], ox + 2, oy + 4)
        s_stride = sheet_w * 3
        t_stride = w * 3
        for y in range(min(h, th)):
            dst = (oy + header + y) * s_stride + ox * 3
            src = y * t_stride
            buf[dst : dst + t_stride] = tile_rgb[src : src + t_stride]

    write_png_rgb(dest, sheet_w, sheet_h, bytes(buf))
    return dest


# ---------------------------------------------------------------------------
# Unified Report Summary Printer
# ---------------------------------------------------------------------------

def print_report_summary(report: dict) -> None:
    """Print a consistent human-readable summary for NDS, 3DS, or parity reports."""
    if report.get("platform") == "parity" or ("nds" in report and "3ds" in report):
        overall = "PASS" if report.get("passed") else "FAIL"
        save_id = report.get("save") or "?"
        print(f"\n=== Parity: {report.get('scenario') or report.get('suite')} [{overall}] (save={save_id}) ===")
        for plat in PLATFORMS:
            sub = report.get(plat)
            if sub is None:
                continue
            st = "PASS" if sub.get("passed") else "FAIL"
            dur = sub.get("duration_sec", sub.get("elapsed_sec", "?"))
            print(f"  {plat.upper():3s} [{st}] ({dur}s, {len(sub.get('shots', []))} shots)")
            if sub.get("copied_sheet") or sub.get("sheet"):
                print(f"      sheet:  {sub.get('copied_sheet') or sub.get('sheet')}")
            for fail in sub.get("failures", [])[:6]:
                print(f"      FAIL:   {fail}")
        out_dir = report.get("output_dir") or report.get("out_dir")
        if out_dir:
            print(f"  report: {Path(out_dir) / 'parity_report.json'}")
        return

    passed = report.get("passed")
    if passed is None:
        passed = report.get("result") == "pass"
    status = "PASS" if passed else "FAIL"
    plat = report.get("platform") or ("3ds" if "telemetry" in report else "nds")
    name = report.get("scenario") or report.get("name") or "?"
    dur = report.get("duration_sec", report.get("elapsed_sec", "?"))
    out_dir = report.get("output_dir") or report.get("out_dir") or "?"

    if plat == "nds":
        cache_tag = "cached-boot" if report.get("boot_cached") else "fresh-boot"
        variant = report.get("variant", "vol2")
        print(f"[{status}] {name} (nds/{variant}, {cache_tag}, {len(report.get('shots', []))} shots, {dur}s) -> {out_dir}")
    else:
        tel = report.get("telemetry", {})
        dfps = tel.get("display_fps")
        gfps = tel.get("game_fps")
        dfps_s = f"display p50={dfps['p50']} (min={dfps['min']})" if dfps else "display n/a"
        gfps_s = f"game max={gfps['max']} p50={gfps['p50']}" if gfps else "game n/a"
        print(f"[{status}] {name} (3ds/{report.get('target', '?')}, {dur}s) -> {out_dir}")
        print(
            f"  perf: {dfps_s} | {gfps_s} | underruns={tel.get('sound_underruns_total', 0)} "
            f"| shots={len(report.get('shots', []))}"
        )
        if tel.get("captures"):
            print(f"  captures: {len(tel['captures'])} ({tel['captures'][-1]})")

    if report.get("sheet"):
        print(f"  sheet:  {report['sheet']}")
    print(f"  report: {Path(out_dir) / 'report.json'}")
    for fail in report.get("failures", []):
        print(f"  FAIL:   {fail}")


# ---------------------------------------------------------------------------
# Cross-platform parity runner
# ---------------------------------------------------------------------------

def run_parity_scenario(
    name: str,
    spec: dict,
    *,
    run_nds: bool = True,
    run_3ds: bool = True,
    save_override: str | None = None,
    variant_override: str | None = None,
    rom_override: str | None = None,
    target_override: str | None = None,
    use_cache: bool = True,
    window_mode: str | None = None,
    window_scale: float | None = None,
    out_dir: Path | None = None,
) -> dict:
    """Run a dual-platform scenario on NDS and/or 3DS and collect side-by-side sheets."""
    import nds_harness  # type: ignore
    import replay_harness  # type: ignore

    parity_dir = allocate_run_dir(BUILD / "parity", name, out_dir=out_dir)
    result: dict = {
        "schema": 2,
        "platform": "parity",
        "scenario": name,
        "suite": name,
        "save": save_override or spec.get("save"),
        "output_dir": str(parity_dir),
        "out_dir": str(parity_dir),
        "nds": None,
        "3ds": None,
    }

    if run_nds:
        nds_spec = resolve_scenario_for_platform(name, spec, "nds")
        if save_override:
            nds_spec["save"] = save_override
        nds_rep = nds_harness.run_scenario(
            name,
            nds_spec,
            variant_override=variant_override,
            rom_override=rom_override,
            use_cache=use_cache,
            out_dir=parity_dir / "nds",
        )
        if nds_rep.get("sheet") and Path(nds_rep["sheet"]).is_file():
            dst = parity_dir / "nds_sheet.png"
            shutil.copy2(nds_rep["sheet"], dst)
            nds_rep["copied_sheet"] = str(dst)
        result["nds"] = nds_rep

    if run_3ds:
        r3ds_spec = resolve_scenario_for_platform(name, spec, "3ds")
        r3ds_rep = replay_harness.run_script_scenario(
            name,
            r3ds_spec,
            save_override=save_override,
            target_override=target_override,
            out_dir=parity_dir / "3ds",
            window_mode=window_mode,
            window_scale=window_scale,
        )
        if r3ds_rep.get("sheet") and Path(r3ds_rep["sheet"]).is_file():
            dst = parity_dir / "3ds_sheet.png"
            shutil.copy2(r3ds_rep["sheet"], dst)
            r3ds_rep["copied_sheet"] = str(dst)
        result["3ds"] = r3ds_rep

    nds_ok = True if result["nds"] is None else bool(result["nds"]["passed"])
    r3ds_ok = True if result["3ds"] is None else bool(result["3ds"]["passed"])
    result["passed"] = nds_ok and r3ds_ok
    result["result"] = "pass" if result["passed"] else "fail"
    (parity_dir / "parity_report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


# ---------------------------------------------------------------------------
# Unified CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    import replay_harness  # type: ignore
    import run_azahar_test  # type: ignore
    import save_factory  # type: ignore

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    # Shared save collection management (identical for NDS & 3DS)
    p_saves = sub.add_parser("saves", help="Manage the shared NDS + 3DS save collection")
    replay_harness.add_saves_subparsers(p_saves)

    # Unified scenario listing
    p_sc = sub.add_parser("scenarios", help="List unified NDS + 3DS scenarios")
    sub_sc = p_sc.add_subparsers(dest="sc_cmd", required=True)
    p_scl = sub_sc.add_parser("list", help="List available scenarios")
    p_scl.add_argument("--platform", choices=PLATFORM_CHOICES, default=None)
    p_scl.add_argument("--tag", default=None)
    p_scl.add_argument("--include-widescreen", action="store_true")

    # Unified run command
    p_run = sub.add_parser("run", help="Run scenarios on nds, 3ds, or both (parity)")
    p_run.add_argument("name", nargs="?", default=None, help="Scenario name/alias, 'all', or 'widescreen:<route>'")
    p_run.add_argument("--platform", choices=PLATFORM_CHOICES, default="both", help="Target platform (default: both)")
    p_run.add_argument("--tag", default=None, help="Run all matching scenarios with this tag")
    p_run.add_argument("--save", default=None, help="Override save (catalog ID or file path)")
    p_run.add_argument("--variant", default=None, help="NDS ROM variant override (vol2, vol1)")
    p_run.add_argument("--rom", default=None, help="Explicit NDS .nds ROM path")
    p_run.add_argument("--no-cache", action="store_true", help="Disable NDS boot savestate caching")
    p_run.add_argument("--target", choices=sorted(replay_harness.TARGETS.keys()), default=None, help="3DS target override")
    p_run.add_argument("--out", type=Path, default=None, help="Output directory")
    p_run_mode = p_run.add_mutually_exclusive_group()
    p_run_mode.add_argument("--window-mode", choices=run_azahar_test.WINDOW_MODES)
    p_run_mode.add_argument("--hidden", action="store_true")
    p_run_mode.add_argument("--background", action="store_true")
    p_run_mode.add_argument("--visible", action="store_true")
    p_run.add_argument("--window-scale", type=float, default=None)

    # Unified adhoc macro command
    p_ad = sub.add_parser("adhoc", help="Run a one-off macro on nds, 3ds, or both")
    p_ad.add_argument("--platform", choices=PLATFORM_CHOICES, required=True)
    p_ad.add_argument("--save", required=True, help="Save catalog ID or .sav path")
    p_ad.add_argument("--clock", type=parse_replay_clock, help="Initial emulated local time (YYYY-MM-DD-HH-MM)")
    p_ad.add_argument("--name", default="adhoc")
    p_ad.add_argument("--keys", required=True, help='Macro e.g. "X,wait:45,touch:120:96,shot:menu"')
    p_ad.add_argument("--boot", choices=("continue", "cgear_no", "none"), default="continue")
    p_ad.add_argument("--no-boot", action="store_true", help="Alias for --boot none")
    p_ad.add_argument("--zl", action="store_true", help="Hold ZL fast-forward on 3DS during --keys")
    p_ad.add_argument("--variant", default="vol2", help="NDS ROM variant (default: vol2)")
    p_ad.add_argument("--rom", default=None, help="Explicit NDS .nds ROM path")
    p_ad.add_argument("--no-cache", action="store_true", help="Disable NDS boot savestate caching")
    p_ad.add_argument("--target", choices=sorted(replay_harness.TARGETS.keys()), default=None)
    p_ad.add_argument("--remaster", default=None, help="3DS remaster.txt override")
    p_ad.add_argument("--crop", choices=("both", "top", "bottom", "bot"), default="both")
    p_ad.add_argument("--out", type=Path, default=None)
    p_ad.add_argument("--keep-sandbox", action="store_true")
    p_ad_mode = p_ad.add_mutually_exclusive_group()
    p_ad_mode.add_argument("--window-mode", choices=run_azahar_test.WINDOW_MODES)
    p_ad_mode.add_argument("--hidden", action="store_true")
    p_ad_mode.add_argument("--background", action="store_true")
    p_ad_mode.add_argument("--visible", action="store_true")
    p_ad.add_argument("--window-scale", type=float, default=None)
    save_factory.add_condition_args(p_ad)

    # Unified report summary command
    p_rep = sub.add_parser("report", help="Print summary for any NDS, 3DS, or parity run directory")
    p_rep.add_argument("run_dir", type=Path)

    # Live WebSocket remote-control session / RPC command
    p_live = sub.add_parser("live", help="Start or query a live WebSocket testbed session (NDS or 3DS)")
    sub_live = p_live.add_subparsers(dest="live_cmd", required=True)

    p_lsrv = sub_live.add_parser("serve", help="Boot an isolated NDS or 3DS instance exposing ws://127.0.0.1:<port>/ws/debug")
    p_lsrv.add_argument("--platform", choices=PLATFORMS, required=True)
    p_lsrv.add_argument("--save", default=None, help="Save catalog ID, .sav path, or 'blank' (optional when --setup is set)")
    p_lsrv.add_argument("--setup", default=None, help="Run a pre-recorded setup from tests/replays/setups.json before serving")
    p_lsrv.add_argument("--param", action="append", default=[], help="Setup parameter override as key=value (repeatable)")
    p_lsrv.add_argument("--port", type=int, default=18765)
    p_lsrv.add_argument("--boot", choices=("continue", "cgear_no", "none"), default=None)
    p_lsrv.add_argument("--variant", default="vol2")
    p_lsrv.add_argument("--rom", default=None)
    p_lsrv.add_argument("--target", choices=sorted(replay_harness.TARGETS.keys()), default="boundless-b2-debug")
    p_lsrv.add_argument("--no-fast-forward", action="store_true")
    p_lsrv.add_argument("--window-mode", choices=run_azahar_test.WINDOW_MODES, default="hidden")

    # Pre-recorded setup recipes (tests/replays/setups.json)
    p_set = sub.add_parser("setup", help="List or run pre-recorded testbed setup scripts (NDS, 3DS, or both)")
    sub_set = p_set.add_subparsers(dest="setup_cmd", required=True)

    p_setl = sub_set.add_parser("list", help="List available pre-recorded setup scripts")
    p_setl.add_argument("--platform", choices=PLATFORM_CHOICES, default=None)
    p_setl.add_argument("--tag", default=None)

    p_setr = sub_set.add_parser("run", help="Run a pre-recorded setup script on nds, 3ds, or both")
    p_setr.add_argument("name", help="Setup ID or alias from tests/replays/setups.json")
    p_setr.add_argument("--platform", choices=PLATFORM_CHOICES, default="3ds")
    p_setr.add_argument("--param", action="append", default=[], help="Setup parameter override as key=value (repeatable)")
    p_setr.add_argument("--save", default=None, help="Override setup save (catalog ID, .sav path, or 'blank')")
    p_setr.add_argument("--variant", default="vol2")
    p_setr.add_argument("--rom", default=None)
    p_setr.add_argument("--target", choices=sorted(replay_harness.TARGETS.keys()), default="boundless-b2-debug")
    p_setr.add_argument("--out", type=Path, default=None, help="Output directory for screenshots and setup_report.json")
    p_setr.add_argument("--port", type=int, default=None, help="Optional fixed WebSocket port (useful with --keep-open)")
    p_setr.add_argument("--keep-open", action="store_true", help="Keep the live WebSocket server running after setup completes")
    p_setr.add_argument("--no-fast-forward", action="store_true")
    p_setr.add_argument("--window-mode", choices=run_azahar_test.WINDOW_MODES, default="hidden")

    p_lrpc = sub_live.add_parser("rpc", help="Send a JSON-RPC command to a running testbed WebSocket server")
    p_lrpc.add_argument("method", help="RPC method, e.g. state, battle.trigger, warp, bag.give, party.set")
    p_lrpc.add_argument("--params", default="{}", help="JSON object params string")
    p_lrpc.add_argument("--host", default="127.0.0.1")
    p_lrpc.add_argument("--port", type=int, default=18765)

    p_lshot = sub_live.add_parser("screenshot", help="Capture a live screenshot from a running testbed server")
    p_lshot.add_argument("out_png", type=Path)
    p_lshot.add_argument("--host", default="127.0.0.1")
    p_lshot.add_argument("--port", type=int, default=18765)

    # Mock in-game battle simulator (debug-only on 3DS, live RAM on NDS)
    p_btl = sub.add_parser("battle", help="Trigger and simulate a mock in-game battle on nds, 3ds, or both")
    p_btl.add_argument("--platform", choices=PLATFORM_CHOICES, default="3ds")
    p_btl.add_argument("--save", default="boundless-route19-starter")
    p_btl.add_argument("--mode", choices=("wild", "trainer", "custom"), default="wild")
    p_btl.add_argument("--style", choices=("single", "double", "triple", "rotation"), default="single")
    p_btl.add_argument("--trainer-id", type=int, default=0)
    p_btl.add_argument("--trainer-id2", type=int, default=0)
    p_btl.add_argument("--partner-id", type=int, default=0)
    p_btl.add_argument("--species", type=int, default=25, help="Wild foe NatDex species ID")
    p_btl.add_argument("--level", type=int, default=50, help="Wild foe level")
    p_btl.add_argument("--form", type=int, default=0)
    p_btl.add_argument("--ability", type=int, default=None)
    p_btl.add_argument("--item", type=int, default=None)
    p_btl.add_argument("--moves", default=None, help="Comma-separated foe move IDs")
    p_btl.add_argument("--spec-json", default=None, help="Full JSON battle spec (overrides individual flags)")
    p_btl.add_argument("--turns", type=int, default=2, help="Number of turns to execute")
    p_btl.add_argument("--move-slot", type=int, default=0, help="Player move slot (0..3) each turn")
    p_btl.add_argument("--weather", type=int, default=None)
    p_btl.add_argument("--rng-seed", type=int, default=None)
    p_btl.add_argument("--capture-anim", action="store_true")
    p_btl.add_argument("--out", type=Path, default=None)
    p_btl.add_argument("--variant", default="vol2")
    p_btl.add_argument("--rom", default=None)
    p_btl.add_argument("--target", choices=sorted(replay_harness.TARGETS.keys()), default="boundless-b2-debug")

    return parser


def main(argv: list[str] | None = None) -> int:
    import nds_harness  # type: ignore
    import replay_harness  # type: ignore
    import save_factory  # type: ignore

    parser = build_parser()
    args = parser.parse_args(argv)
    signal.signal(signal.SIGTERM, lambda s, _f: sys.exit(128 + s))
    signal.signal(signal.SIGINT, lambda s, _f: sys.exit(128 + s))

    if args.cmd == "saves":
        return replay_harness.cmd_saves(args)

    if args.cmd == "scenarios":
        doc = load_scenarios_doc()
        scenarios = doc.get("scenarios", {})
        print(f"{'SCENARIO':32s} {'PLATFORMS':10s} {'SAVE':26s} TAGS")
        for name, spec in sorted(scenarios.items()):
            plats = scenario_platforms(spec)
            if args.platform == "both" and not ("nds" in plats and "3ds" in plats):
                continue
            if args.platform in PLATFORMS and args.platform not in plats:
                continue
            if args.tag and args.tag not in spec.get("tags", []):
                continue
            print(
                f"{name:32s} {','.join(plats):10s} {(spec.get('save') or '-'):26s} "
                f"{','.join(spec.get('tags', []))}"
            )
        if args.include_widescreen and replay_harness.WIDESCREEN_FIXTURES_PATH.is_file():
            ws = json.loads(replay_harness.WIDESCREEN_FIXTURES_PATH.read_text(encoding="utf-8"))
            for rname in sorted(ws.get("routes", {})):
                print(f"{'widescreen:' + rname:32s} {'3ds':10s} {'(by sha256)':26s} widescreen")
        return 0

    if args.cmd == "run":
        mode = replay_harness._window_mode_from_args(args)
        if args.name and args.name.startswith("widescreen:"):
            rep = replay_harness.run_widescreen_route(
                args.name.split(":", 1)[1],
                save_override=args.save,
                out_dir=args.out,
                window_mode=mode,
                window_scale=args.window_scale,
            )
            print_report_summary(rep)
            return 0 if rep["passed"] else 1

        scenarios = load_scenarios_doc().get("scenarios", {})
        selected = select_scenarios(scenarios, name=args.name, tag=args.tag, platform=args.platform)
        failed = 0
        for name in selected:
            spec = scenarios[name]
            out_override = args.out if len(selected) == 1 else None
            if args.platform == "both":
                rep = run_parity_scenario(
                    name,
                    spec,
                    run_nds=True,
                    run_3ds=True,
                    save_override=args.save,
                    variant_override=args.variant,
                    rom_override=args.rom,
                    target_override=args.target,
                    use_cache=not args.no_cache,
                    window_mode=mode,
                    window_scale=args.window_scale,
                    out_dir=out_override,
                )
            elif args.platform == "nds":
                nds_spec = resolve_scenario_for_platform(name, spec, "nds")
                if args.save:
                    nds_spec["save"] = args.save
                rep = nds_harness.run_scenario(
                    name,
                    nds_spec,
                    variant_override=args.variant,
                    rom_override=args.rom,
                    use_cache=not args.no_cache,
                    out_dir=out_override,
                )
            else:
                r3ds_spec = resolve_scenario_for_platform(name, spec, "3ds")
                rep = replay_harness.run_script_scenario(
                    name,
                    r3ds_spec,
                    save_override=args.save,
                    target_override=args.target,
                    out_dir=out_override,
                    window_mode=mode,
                    window_scale=args.window_scale,
                )
            print_report_summary(rep)
            if not rep.get("passed", rep.get("result") == "pass"):
                failed += 1
        return 1 if failed else 0

    if args.cmd == "adhoc":
        boot_mode = "none" if args.no_boot else args.boot
        steps: list[dict] = []
        if boot_mode != "none":
            steps.append({"boot": boot_mode})
        steps.extend(parse_adhoc_keys(args.keys, zl=args.zl))
        cond = save_factory.conditions_from_args(args)
        spec: dict = {
            "platforms": list(PLATFORMS) if args.platform == "both" else [args.platform],
            "save": args.save,
            "variant": args.variant,
            "target": args.target,
            "crop": normalize_crop(args.crop),
            "steps": steps,
            "assert": {"no_black": True, "no_fatal": True},
        }
        if args.clock:
            spec["clock"] = args.clock
        if args.remaster:
            spec["remaster_text"] = args.remaster.replace("\\n", "\n").rstrip("\n") + "\n"
        if cond:
            spec["save_conditions"] = cond

        mode = replay_harness._window_mode_from_args(args)
        if args.platform == "both":
            rep = run_parity_scenario(
                args.name,
                spec,
                run_nds=True,
                run_3ds=True,
                save_override=args.save,
                variant_override=args.variant,
                rom_override=args.rom,
                target_override=args.target,
                use_cache=not args.no_cache,
                window_mode=mode,
                window_scale=args.window_scale,
                out_dir=args.out,
            )
        elif args.platform == "nds":
            rep = nds_harness.run_scenario(
                args.name,
                resolve_scenario_for_platform(args.name, spec, "nds"),
                variant_override=args.variant,
                rom_override=args.rom,
                use_cache=not args.no_cache,
                out_dir=args.out,
            )
        else:
            steps_3ds = list(steps) + [{"shot_done": True}]
            spec_3ds = resolve_scenario_for_platform(args.name, {**spec, "steps": steps_3ds}, "3ds")
            rep = replay_harness.run_script_scenario(
                args.name,
                spec_3ds,
                save_override=args.save,
                target_override=args.target,
                out_dir=args.out,
                window_mode=mode,
                window_scale=args.window_scale,
                keep_sandbox=True if args.keep_sandbox else None,
            )
        print_report_summary(rep)
        return 0 if rep.get("passed", rep.get("result") == "pass") else 1

    if args.cmd == "report":
        target = args.run_dir
        if target.is_dir():
            rp = target / "parity_report.json" if (target / "parity_report.json").is_file() else target / "report.json"
        else:
            rp = target
        if not rp.is_file():
            raise FileNotFoundError(f"no report.json or parity_report.json in {args.run_dir}")
        print_report_summary(json.loads(rp.read_text(encoding="utf-8")))
        return 0

    if args.cmd == "live":
        import testbed_client  # type: ignore

        if args.live_cmd == "rpc":
            params = json.loads(args.params)
            with testbed_client.TestbedClient(args.host, args.port) as cl:
                res = cl.rpc(args.method, params)
                print(json.dumps(res, indent=2))
            return 0
        if args.live_cmd == "screenshot":
            with testbed_client.TestbedClient(args.host, args.port) as cl:
                info = cl.screenshot(args.out_png)
                print(json.dumps(info, indent=2))
            return 0
        if args.live_cmd == "serve":
            import testbed_setups  # type: ignore

            setup_spec = None
            setup_canonical = None
            setup_params = testbed_setups.parse_param_overrides(args.param)
            if args.setup:
                setup_canonical, setup_spec = testbed_setups.get_setup(args.setup)
            save_ref = args.save or (str(setup_spec["save"]) if setup_spec else None)
            if not save_ref:
                raise SystemExit("error: specify --save or --setup")
            if args.boot is not None:
                boot_mode = args.boot
            elif setup_spec is not None:
                boot_by_plat = setup_spec.get("boot_by_platform") or {}
                boot_mode = str(boot_by_plat.get(args.platform, setup_spec.get("boot", "continue")))
            else:
                boot_mode = "continue"

            sess = testbed_client.TestbedSession(
                platform=args.platform,
                save=save_ref,
                variant=args.variant,
                rom=args.rom,
                target=args.target,
                port=args.port,
                boot=boot_mode,
                fast_forward=not args.no_fast_forward,
                window_mode=args.window_mode,
            )
            cl = sess.start()
            try:
                if setup_canonical is not None:
                    rep = testbed_setups.run_setup(
                        cl,
                        setup_canonical,
                        params=setup_params,
                        fast_forward=not args.no_fast_forward,
                    )
                    status = "PASS" if rep["passed"] else "FAIL"
                    print(
                        f"[setup:{setup_canonical}:{args.platform}] {status} in {rep['elapsed_sec']}s "
                        f"(in_overworld={rep['in_overworld']}, in_battle={rep['in_battle']}, party={rep['party_count']})",
                        flush=True,
                    )
                    for fail in rep["failures"]:
                        print(f"  FAIL: {fail}", flush=True)
                print(
                    f"[live:{args.platform}] ready at http://127.0.0.1:{sess.port} "
                    f"(ws://127.0.0.1:{sess.port}/ws/debug); Ctrl+C to stop",
                    flush=True,
                )
                while True:
                    cl.poll_events(wait_s=0.5)
            except KeyboardInterrupt:
                pass
            finally:
                sess.stop()
            return 0

    if args.cmd == "setup":
        import testbed_client  # type: ignore
        import testbed_setups  # type: ignore

        if args.setup_cmd == "list":
            setups = testbed_setups.list_setups(platform=args.platform, tag=args.tag)
            print(f"{'SETUP':26s} {'PLATFORMS':10s} {'SAVE':26s} {'TAGS':24s} DESCRIPTION")
            for name, spec in setups.items():
                plats = ",".join(spec.get("platforms", ("nds", "3ds")))
                tags = ",".join(spec.get("tags", ()))
                print(f"{name:26s} {plats:10s} {str(spec.get('save', '-')):26s} {tags:24s} {spec.get('description', '')}")
            return 0

        if args.setup_cmd == "run":
            canonical, spec = testbed_setups.get_setup(args.name)
            params = testbed_setups.parse_param_overrides(args.param)
            if args.keep_open and args.platform == "both":
                raise SystemExit("error: --keep-open requires --platform nds or --platform 3ds")

            plats = list(PLATFORMS) if args.platform == "both" else [args.platform]
            out_root = allocate_run_dir(BUILD / "replays" / "setups", canonical, out_dir=args.out)
            summary: dict = {"setup": canonical, "params": params, "results": {}}
            all_passed = True

            for plat in plats:
                plat_dir = out_root / plat if len(plats) > 1 else out_root
                boot_by_plat = spec.get("boot_by_platform") or {}
                boot_mode = str(boot_by_plat.get(plat, spec.get("boot", "continue")))
                save_ref = args.save or str(spec["save"])
                sess = testbed_client.TestbedSession(
                    platform=plat,
                    save=save_ref,
                    variant=args.variant,
                    rom=args.rom,
                    target=args.target,
                    port=args.port,
                    boot=boot_mode,
                    fast_forward=not args.no_fast_forward,
                    window_mode=args.window_mode,
                )
                cl = sess.start()
                try:
                    rep = testbed_setups.run_setup(
                        cl,
                        canonical,
                        params=params,
                        out_dir=plat_dir,
                        fast_forward=not args.no_fast_forward,
                    )
                    summary["results"][plat] = rep
                    status = "PASS" if rep["passed"] else "FAIL"
                    if not rep["passed"]:
                        all_passed = False
                    print(
                        f"[{status}] setup={canonical} ({plat}, {rep['elapsed_sec']}s) "
                        f"in_overworld={rep['in_overworld']} in_battle={rep['in_battle']} "
                        f"party={rep['party_count']} sheet={rep.get('sheet')}"
                    )
                    for fail in rep["failures"]:
                        print(f"  FAIL: {fail}")
                    if args.keep_open:
                        print(
                            f"[live:{plat}] setup ready at http://127.0.0.1:{sess.port} "
                            f"(ws://127.0.0.1:{sess.port}/ws/debug); Ctrl+C to stop",
                            flush=True,
                        )
                        try:
                            while True:
                                cl.poll_events(wait_s=0.5)
                        except KeyboardInterrupt:
                            pass
                finally:
                    sess.stop()

            report_path = out_root / "setup_report.json"
            report_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
            print(f"[setup] report: {report_path}")
            return 0 if all_passed else 1

    if args.cmd == "battle":
        import testbed_client  # type: ignore

        if args.spec_json:
            bspec = json.loads(args.spec_json)
        else:
            bspec = {"mode": args.mode, "style": args.style, "no_blackout": True}
            if args.mode == "trainer":
                bspec["trainer_id"] = args.trainer_id
                if args.trainer_id2:
                    bspec["trainer_id2"] = args.trainer_id2
                if args.partner_id:
                    bspec["partner_id"] = args.partner_id
            else:
                bspec["species"] = args.species
                bspec["level"] = args.level
                bspec["form"] = args.form
                if args.ability is not None:
                    bspec["ability"] = args.ability
                if args.item is not None:
                    bspec["item"] = args.item
                if args.moves:
                    bspec["moves"] = [int(m.strip(), 0) for m in args.moves.split(",") if m.strip()]
            if args.weather is not None:
                bspec["weather"] = args.weather
            if args.rng_seed is not None:
                bspec["rng_seed"] = args.rng_seed

        plats = list(PLATFORMS) if args.platform == "both" else [args.platform]
        out_root = allocate_run_dir(BUILD / "replays" / "battle-sim", f"{args.mode}-sim", out_dir=args.out)
        summary: dict = {"spec": bspec, "results": {}}
        for plat in plats:
            plat_dir = out_root / plat
            with testbed_client.TestbedSession(
                platform=plat,
                save=args.save,
                variant=args.variant,
                rom=args.rom,
                target=args.target,
            ) as cl:
                res = testbed_client.simulate_battle(
                    cl,
                    bspec,
                    turns=[{"move_slot": args.move_slot} for _ in range(max(0, args.turns))],
                    capture_dir=plat_dir,
                    capture_anim=args.capture_anim,
                )
                summary["results"][plat] = res
        report_path = out_root / "battle_sim_report.json"
        report_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(f"[battle-sim] report: {report_path}")
        for plat, res in summary["results"].items():
            actions = res["turns"]
            gaps = sum((step["elapsed_turns"] or 0) > 1 for step in actions)
            detail = f" ({gaps} multi-turn)" if gaps else ""
            print(f"  {plat.upper():3s}: {len(actions)} action(s){detail} in {res['elapsed_sec']}s | sheet={res.get('sheet')}")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
