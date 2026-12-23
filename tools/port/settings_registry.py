#!/usr/bin/env python3
"""Data-driven Settings Registry for the native 3DS and NDS test harnesses.

Scales automatically as new settings are added across BOTH storage layers:

  1. 3DS Port Settings (`settings.bin` TLV binary + CRC32):
     Dynamically parsed from `patches/port/0002-nitro-platform-fs-os-options.patch`
     (`sDefs[]`, `TAG_*`, `NITRO_ACCENT_*`, `SETTINGS_BIN_*`). Whenever a new
     `NITRO_OPT_*` option is added in C, every test harness automatically supports
     `--set <name>=<value>`, binary `settings.bin` encoding/decoding, and range
     validation with ZERO Python code changes.

  2. DS / Boundless Save Settings (`save.sav` Block 27 `Config` + EventVars):
     Declarative table (`SAVE_SETTINGS`) where adding a new in-save setting is a
     single descriptor row. Settings shared across DS & 3DS (e.g. `ui_theme`,
     `accent_theme`/`color_theme`) automatically mirror between `save.sav` and
     `settings.bin` so both layers stay in sync.
"""
from __future__ import annotations

import re
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PORT_OPTIONS_PATCH = ROOT / "patches" / "port" / "0002-nitro-platform-fs-os-options.patch"

SETTINGS_BIN_MAGIC = 0x53574250  # "PBWS"
SETTINGS_BIN_VERSION = 1
SETTINGS_BIN_HDR_SZ = 16

# Boundless Collection option constants in Config::padding2 (stored as (opts << 3) | 1)
OPT_COLOR_MASK = 0x03C0
OPT_COLOR_SHIFT = 6
OPT_DEFAULT_OPTS = 0x1721 | (0xC << OPT_COLOR_SHIFT)
OPT_HARDLOCKED_STORED = 1 << 10  # SHINY_ODDS bit stays set

# Map between 3DS accent_theme (0..8) and DS Boundless color_theme (0xC=default, 0..7=colors)
ACCENT_3DS_TO_DS = {0: 0xC, 1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 6, 8: 7}
ACCENT_DS_TO_3DS = {v: k for k, v in ACCENT_3DS_TO_DS.items()}
ACCENT_NAMES = {
    "default": 0, "blue": 1, "pink": 2, "red": 3, "green": 4,
    "purple": 5, "gold": 6, "teal": 7, "black": 8,
}


@dataclass(frozen=True)
class PortSettingDef:
    key: str
    enum_name: str
    tag: int
    values: int
    default: int
    aliases: dict[str, int]


@dataclass(frozen=True)
class SaveSettingDef:
    key: str
    kind: str  # cfg0_field | cfg0_bit | cfg0_bit_inv | pad2_bit | pad2_bit_inv | pad2_mask | pad2_field
    mask: int
    shift: int
    values: int
    default: int
    scope: str  # vanilla | boundless
    description: str
    aliases: dict[str, int]
    mirrors_port_key: str | None = None


# ---------------------------------------------------------------------------
# Declarative DS / Boundless Save Settings Table (add new save settings here)
# ---------------------------------------------------------------------------

_BOOL_ALIASES = {"off": 0, "false": 0, "no": 0, "0": 0, "on": 1, "true": 1, "yes": 1, "1": 1}

SAVE_SETTINGS: tuple[SaveSettingDef, ...] = (
    SaveSettingDef(
        key="text_speed", kind="cfg0_field", mask=0x000F, shift=0, values=3, default=2,
        scope="vanilla", description="Dialogue text speed (slow|mid|fast)",
        aliases={"slow": 0, "mid": 1, "medium": 1, "fast": 2},
    ),
    SaveSettingDef(
        key="sound", kind="cfg0_field", mask=0x0003, shift=4, values=2, default=0,
        scope="vanilla", description="Audio output mode (stereo|mono)",
        aliases={"stereo": 0, "mono": 1},
    ),
    SaveSettingDef(
        key="battle_style", kind="cfg0_bit", mask=1, shift=6, values=2, default=0,
        scope="vanilla", description="Battle switch rule (shift|set)",
        aliases={"shift": 0, "switch": 0, "set": 1},
    ),
    SaveSettingDef(
        key="battle_scene", kind="cfg0_bit_inv", mask=1, shift=7, values=2, default=1,
        scope="vanilla", description="Battle animations (on|off)",
        aliases=_BOOL_ALIASES,
    ),
    SaveSettingDef(
        key="kanji", kind="cfg0_bit", mask=1, shift=8, values=2, default=0,
        scope="vanilla", description="Kanji mode (off|on)",
        aliases=_BOOL_ALIASES,
    ),
    SaveSettingDef(
        key="save_before_ir", kind="cfg0_bit", mask=1, shift=9, values=2, default=0,
        scope="vanilla", description="Save before IR (off|on)",
        aliases=_BOOL_ALIASES,
    ),
    SaveSettingDef(
        key="cgear", kind="cfg0_bit", mask=1, shift=10, values=2, default=0,
        scope="vanilla", description="C-Gear communications active (off|on)",
        aliases=_BOOL_ALIASES,
    ),
    SaveSettingDef(
        key="ui_theme", kind="cfg0_bit", mask=1, shift=11, values=2, default=0,
        scope="boundless", description="Runtime UI theme (b2|w2)",
        aliases={"b2": 0, "black2": 0, "black": 0, "0": 0, "w2": 1, "white2": 1, "white": 1, "1": 1},
        mirrors_port_key="ui_theme",
    ),
    SaveSettingDef(
        key="quick_save", kind="cfg0_bit", mask=1, shift=13, values=2, default=0,
        scope="boundless", description="Boundless DS Quick Save skipping animation (off|on; always on in 3DS builds)",
        aliases=_BOOL_ALIASES,
    ),
    SaveSettingDef(
        key="bag_autosort", kind="cfg0_bit_inv", mask=1, shift=14, values=2, default=1,
        scope="boundless", description="Boundless Bag Auto-Sort on open (on|off)",
        aliases=_BOOL_ALIASES,
    ),
    SaveSettingDef(
        key="ow_encounters", kind="cfg0_bit_inv", mask=1, shift=15, values=2, default=1,
        scope="boundless", description="Boundless roaming overworld encounters (on|off)",
        aliases=_BOOL_ALIASES,
    ),
    SaveSettingDef(
        key="instant_ui", kind="pad2_speed_mask", mask=0x000E, shift=0, values=2, default=1,
        scope="boundless", description="Boundless Instant UI (instant text, HP/EXP bars) (on|off)",
        aliases=_BOOL_ALIASES,
    ),
    SaveSettingDef(
        key="fast_battles", kind="pad2_speed_mask", mask=0x0020, shift=0, values=2, default=1,
        scope="boundless", description="Boundless Fast Battles (2x battle animations) (on|off)",
        aliases=_BOOL_ALIASES,
    ),
    SaveSettingDef(
        key="3d_backdrops", kind="pad2_bit_inv", mask=1, shift=11, values=2, default=0,
        scope="boundless", description="3D animated battle backgrounds (Definitive default off; local override default on) (on|off)",
        aliases=_BOOL_ALIASES,
    ),
    SaveSettingDef(
        key="battle_info", kind="pad2_bit", mask=1, shift=12, values=2, default=1,
        scope="boundless", description="Boundless Battle Info HUD (type badges & pills) (on|off)",
        aliases=_BOOL_ALIASES,
    ),
    SaveSettingDef(
        key="color_theme", kind="pad2_field", mask=0x000F, shift=6, values=13, default=0xC,
        scope="boundless", description="Boundless accent color (default|blue|pink|red|green|purple|gold|teal|black or 0..12)",
        aliases={name: ACCENT_3DS_TO_DS[idx] for name, idx in ACCENT_NAMES.items()},
        mirrors_port_key="accent_theme",
    ),
)

SAVE_SETTINGS_BY_KEY: dict[str, SaveSettingDef] = {s.key: s for s in SAVE_SETTINGS}
# Friendly key aliases so `--set backdrops_3d=off` or `--set color=red` always work
KEY_ALIASES: dict[str, str] = {
    "backdrops_3d": "3d_backdrops",
    "accent": "accent_theme",
    "color": "color_theme",
    "theme": "ui_theme",
    "ow_enc": "ow_encounters",
    "autosort": "bag_autosort",
    "fps": "fps_counter",
    "sprites": "sprite_style",
    "fast_speed": "fast_battles",
    "fast_anims": "fast_battles",
}


# ---------------------------------------------------------------------------
# Auto-Discovery of 3DS Port Settings (`settings.bin`) from patch 0002
# ---------------------------------------------------------------------------

_PORT_CACHE: dict[str, PortSettingDef] | None = None


def parse_port_settings_from_text(patch_text: str) -> dict[str, PortSettingDef]:
    """Parse `TAG_*`, `NITRO_ACCENT_*`, and `sDefs[]` directly from patch/source text."""
    # Strip unified diff leading '+' on added/context lines so both raw C and patch work
    lines: list[str] = []
    for raw in patch_text.splitlines():
        if raw.startswith("+++") or raw.startswith("---") or raw.startswith("@@"):
            continue
        if raw.startswith("-"):
            continue
        lines.append(raw[1:] if raw.startswith("+") else raw)
    text = "\n".join(lines)

    consts: dict[str, int] = {}
    for m in re.finditer(r"\b(TAG_[A-Z0-9_]+|NITRO_ACCENT_[A-Z0-9_]+)\s*=\s*(0x[0-9a-fA-F]+|\d+)u?", text):
        consts[m.group(1)] = int(m.group(2), 0)

    def _eval_int(tok: str) -> int:
        t = tok.strip().rstrip("uU")
        if t in consts:
            return consts[t]
        return int(t, 0)

    # Known friendly aliases for standard 3DS options
    known_aliases: dict[str, dict[str, int]] = {
        "fps_counter": _BOOL_ALIASES,
        "screen_800px": _BOOL_ALIASES,
        "pixel_field": _BOOL_ALIASES,
        "livesync_autostart": _BOOL_ALIASES,
        "sprite_style": {"smooth": 0, "crisp": 1, "0": 0, "1": 1},
        "ui_theme": {"b2": 0, "black2": 0, "black": 0, "0": 0, "w2": 1, "white2": 1, "white": 1, "1": 1},
        "accent_theme": dict(ACCENT_NAMES),
        "smooth3d": {"off": 0, "nearest": 0, "linear": 1, "hq": 2, "xbrz": 2},
    }

    defs: dict[str, PortSettingDef] = {}
    # Match `[NITRO_OPT_FOO] = { "foo", TAG_FOO, <values>, <default> }` (handles #if/#else defaults)
    entry_re = re.compile(
        r"\[(NITRO_OPT_[A-Z0-9_]+)\]\s*=\s*\{\s*\"([a-z0-9_]+)\"\s*,\s*(TAG_[A-Z0-9_]+)\s*,\s*([^,]+?)\s*,\s*([^}]+?)\}",
        re.S,
    )
    for m in entry_re.finditer(text):
        enum_name, key, tag_name, val_expr, def_expr = m.groups()
        if tag_name not in consts:
            continue
        values = _eval_int(val_expr)
        # If default has #if defined(WHITE2) ... #else <val> #endif, pick the #else (Black 2) default
        if "#else" in def_expr:
            else_part = def_expr.split("#else", 1)[1].split("#endif", 1)[0].strip()
            default = _eval_int(else_part)
        else:
            default = _eval_int(def_expr)
        aliases = known_aliases.get(key, _BOOL_ALIASES if values == 2 else {})
        defs[key] = PortSettingDef(
            key=key,
            enum_name=enum_name,
            tag=consts[tag_name],
            values=values,
            default=default,
            aliases=aliases,
        )
    return defs


def load_port_settings(patch_path: Path = PORT_OPTIONS_PATCH, *, use_cache: bool = True) -> dict[str, PortSettingDef]:
    global _PORT_CACHE
    if use_cache and _PORT_CACHE is not None and patch_path == PORT_OPTIONS_PATCH:
        return _PORT_CACHE
    if not patch_path.is_file():
        return {}
    parsed = parse_port_settings_from_text(patch_path.read_text(encoding="utf-8"))
    if patch_path == PORT_OPTIONS_PATCH:
        _PORT_CACHE = parsed
    return parsed


# ---------------------------------------------------------------------------
# Unified Value Parsing, Save Application, & settings.bin Codec
# ---------------------------------------------------------------------------

def normalize_key(key: str) -> str:
    k = key.strip().lower().replace("-", "_")
    return KEY_ALIASES.get(k, k)


def parse_setting_value(raw: Any, values: int, aliases: dict[str, int], key: str) -> int:
    if isinstance(raw, bool):
        val = int(raw)
    elif isinstance(raw, int):
        val = raw
    else:
        s = str(raw).strip().lower()
        if s in aliases:
            val = aliases[s]
        else:
            try:
                val = int(s, 0)
            except ValueError:
                valid = ", ".join(sorted(aliases)) if aliases else f"0..{values - 1}"
                raise ValueError(f"Invalid value {raw!r} for setting {key!r} (valid: {valid})") from None
    if not (0 <= val < values):
        raise ValueError(f"Value {val} out of range for {key!r} (expected 0..{values - 1})")
    return val


def partition_settings(
    settings: dict[str, Any],
    *,
    port_defs: dict[str, PortSettingDef] | None = None,
) -> tuple[dict[str, int], dict[str, int]]:
    """Split a unified `{key: value}` map into `(save_values, port_values)` with auto-mirroring."""
    pdefs = load_port_settings() if port_defs is None else port_defs
    save_vals: dict[str, int] = {}
    port_vals: dict[str, int] = {}

    for raw_k, raw_v in settings.items():
        if raw_v is None:
            continue
        key = normalize_key(raw_k)
        matched = False

        if key in SAVE_SETTINGS_BY_KEY:
            sdef = SAVE_SETTINGS_BY_KEY[key]
            val = parse_setting_value(raw_v, sdef.values, sdef.aliases, key)
            save_vals[key] = val
            matched = True
            # Mirror DS -> 3DS port option if applicable
            if sdef.mirrors_port_key and sdef.mirrors_port_key in pdefs:
                if key == "color_theme":
                    port_vals[sdef.mirrors_port_key] = ACCENT_DS_TO_3DS.get(val, 0)
                else:
                    port_vals[sdef.mirrors_port_key] = val

        if key in pdefs:
            pdef = pdefs[key]
            val = parse_setting_value(raw_v, pdef.values, pdef.aliases, key)
            port_vals[key] = val
            matched = True
            # Mirror 3DS -> DS save option if applicable
            if key == "accent_theme" and "color_theme" not in save_vals:
                save_vals["color_theme"] = ACCENT_3DS_TO_DS.get(val, 0xC)
            elif key == "ui_theme" and "ui_theme" not in save_vals:
                save_vals["ui_theme"] = val

        if not matched:
            known = sorted(set(SAVE_SETTINGS_BY_KEY) | set(pdefs))
            raise ValueError(f"Unknown setting {raw_k!r}. Known settings: {', '.join(known)}")

    return save_vals, port_vals


def apply_save_settings_to_config(buf: bytearray, trainer_off: int, save_vals: dict[str, int]) -> list[str]:
    """Apply parsed DS/Boundless `save_vals` into Block 27 `Config` (4 bytes at `trainer_off`)."""
    if not save_vals:
        return []
    cfg0, pad2 = struct.unpack_from("<HH", buf, trainer_off)
    pad2_touched = False
    opts = ((pad2 >> 3) & 0x1FFF) if (pad2 & 0x7) == 1 else OPT_DEFAULT_OPTS
    notes: list[str] = []

    for key, val in save_vals.items():
        sdef = SAVE_SETTINGS_BY_KEY[key]
        if sdef.kind == "cfg0_field":
            cfg0 = (cfg0 & ~(sdef.mask << sdef.shift)) | ((val & sdef.mask) << sdef.shift)
        elif sdef.kind == "cfg0_bit":
            cfg0 = (cfg0 | (1 << sdef.shift)) if val else (cfg0 & ~(1 << sdef.shift))
        elif sdef.kind == "cfg0_bit_inv":
            cfg0 = (cfg0 & ~(1 << sdef.shift)) if val else (cfg0 | (1 << sdef.shift))
        elif sdef.kind in ("pad2_bit", "pad2_bit_inv"):
            enabled = bool(val) != (sdef.kind == "pad2_bit_inv")
            opts = (opts | (1 << sdef.shift)) if enabled else (opts & ~(1 << sdef.shift))
            pad2_touched = True
        elif sdef.kind == "pad2_mask":
            opts = (opts | sdef.mask) if val else (opts & ~sdef.mask)
            pad2_touched = True
        elif sdef.kind == "pad2_speed_mask":
            opts = (opts | sdef.mask) if val else (opts & ~sdef.mask)
            # Clear legacy FAST_OVERWORLD (bit 4) and sync SPEED_MASTER (bit 0) with bits 1..3 | 5.
            opts &= ~0x0010
            if opts & 0x002E:
                opts |= 0x0001
            else:
                opts &= ~0x0001
            pad2_touched = True
        elif sdef.kind == "pad2_field":
            opts = (opts & ~(sdef.mask << sdef.shift)) | ((val & sdef.mask) << sdef.shift)
            pad2_touched = True
        else:
            raise ValueError(f"Unsupported storage kind {sdef.kind!r}")
        notes.append(f"setting:{key}={val}")

    if pad2_touched:
        opts |= OPT_HARDLOCKED_STORED
        pad2 = ((opts & 0x1FFF) << 3) | 1

    struct.pack_into("<HH", buf, trainer_off, cfg0, pad2)
    return notes


def encode_settings_bin(
    port_vals: dict[str, int],
    *,
    port_defs: dict[str, PortSettingDef] | None = None,
    include_defaults: bool = True,
) -> bytes:
    """Encode 3DS port settings into exact CRC32-verified `settings.bin` bytes."""
    pdefs = load_port_settings() if port_defs is None else port_defs
    payload = bytearray()
    for key, val in sorted(port_vals.items()):
        if key not in pdefs:
            raise ValueError(f"Unknown 3DS port setting {key!r}")
        pdef = pdefs[key]
        if not include_defaults and val == pdef.default:
            continue
        payload += struct.pack("<HHI", pdef.tag, 4, int(val) & 0xFFFFFFFF)

    hdr_body = struct.pack("<HHI", SETTINGS_BIN_VERSION, 0, len(payload))
    crc = zlib.crc32(hdr_body + bytes(payload)) & 0xFFFFFFFF
    hdr = struct.pack("<I", SETTINGS_BIN_MAGIC) + hdr_body + struct.pack("<I", crc)
    return hdr + bytes(payload)


def decode_settings_bin(
    data: bytes,
    *,
    port_defs: dict[str, PortSettingDef] | None = None,
) -> dict[str, int]:
    """Decode & verify CRC32 of a `settings.bin` file into `{key: value}`."""
    if len(data) < SETTINGS_BIN_HDR_SZ:
        raise ValueError("settings.bin too short")
    magic, version, _flags, pay_len, stored_crc = struct.unpack_from("<IHHII", data, 0)
    if magic != SETTINGS_BIN_MAGIC or version != SETTINGS_BIN_VERSION:
        raise ValueError(f"Invalid settings.bin header (magic=0x{magic:08x}, version={version})")
    if SETTINGS_BIN_HDR_SZ + pay_len > len(data):
        raise ValueError("settings.bin payload truncated")
    payload = data[SETTINGS_BIN_HDR_SZ : SETTINGS_BIN_HDR_SZ + pay_len]
    calc_crc = zlib.crc32(data[4:12] + payload) & 0xFFFFFFFF
    if calc_crc != stored_crc:
        raise ValueError(f"settings.bin CRC32 mismatch: stored=0x{stored_crc:08x}, calc=0x{calc_crc:08x}")

    pdefs = load_port_settings() if port_defs is None else port_defs
    tag_to_key = {d.tag: d.key for d in pdefs.values()}
    result: dict[str, int] = {}
    pos = 0
    while pos + 4 <= len(payload):
        tag, length = struct.unpack_from("<HH", payload, pos)
        pos += 4
        if pos + length > len(payload):
            raise ValueError("Truncated TLV record in settings.bin")
        val_bytes = payload[pos : pos + length]
        pos += length
        if length == 4 and tag in tag_to_key:
            result[tag_to_key[tag]] = struct.unpack_from("<I", val_bytes, 0)[0]
    return result


def encode_options_text_overlay(port_vals: dict[str, int]) -> str:
    """Encode 3DS port settings as plaintext `options.txt` overlay (for debug replays)."""
    return "".join(f"{k} {v}\n" for k, v in sorted(port_vals.items()))


def format_settings_catalog() -> str:
    pdefs = load_port_settings()
    lines = ["=== DS / Boundless Save Settings (save.sav Block 27 Config) ==="]
    for s in SAVE_SETTINGS:
        mirror = f" [mirrors 3DS:{s.mirrors_port_key}]" if s.mirrors_port_key else ""
        lines.append(f"  • {s.key:20s} | {s.scope:9s} | default={s.default:<2d} | {s.description}{mirror}")
    lines.append("")
    lines.append("=== 3DS Port Settings (settings.bin — auto-discovered from port_options.c) ===")
    for key, p in sorted(pdefs.items()):
        al = f" ({'|'.join(sorted(k for k in p.aliases if not k.isdigit()))})" if p.aliases else ""
        lines.append(
            f"  • {key:20s} | tag=0x{p.tag:04x} | 0..{p.values - 1:<2d} | default={p.default}{al}"
        )
    return "\n".join(lines)
