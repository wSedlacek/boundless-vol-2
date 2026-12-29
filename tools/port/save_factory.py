#!/usr/bin/env python3
"""Save Fixture Factory for the native 3DS port and NDS.

Rapidly derives isolated, CRC- and SHA-256-verified BW2 test saves (both 512 KiB
vanilla and 1 MiB Boundless Black 2) with exact gameplay conditions:

  - Location & map gimmick (--zone, --tile X,Z)
  - Progression (--badges, --money)
  - Bag items (--item ID:QTY or POCKET:ID:QTY)
  - EventWork flags & vars (--flag ID=0|1, --var ID=VAL)
  - Options & Boundless toggles (--text-speed, --battle-style, --battle-scene,
    --cgear, --instant-ui, --3d-backdrops, --battle-info, --ow-encounters,
    --bag-autosort, --quick-save, --ui-theme, --color-theme)
  - Party battle conditions (--full-heal, --party-hp SLOT:PCT, --party-status SLOT:STATUS)
  - One-word presets (--preset rich-tester | low-hp-battle | postgame-8badges |
    fresh-overworld | white2-theme | classic-menu)

Reseals all modified block CRC16s (both main & backup copies) and, for 1 MiB
Boundless saves, recomputes the exact `B2DEX-native-v2` `main_save_sha256` and
`B2DEXEXT` `slot_sha256` so saves load cleanly on BOTH NDS and 3DS.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = ROOT / "tools"
PORT_TOOLS_DIR = TOOLS_DIR / "port"
for _p in (str(ROOT), str(TOOLS_DIR), str(PORT_TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import save_image  # noqa: E402
import settings_registry  # noqa: E402
from tools.workspace import resolve_shared_dir, resolve_upstream_dir  # noqa: E402

SAVE_SIZE_VANILLA = 512 * 1024
SAVE_SIZE_BOUNDLESS = 1024 * 1024
SAVE_SIZE_UNWRITTEN = 2 * SAVE_SIZE_BOUNDLESS
REPLAY_TARGET_BY_SIZE = {
    SAVE_SIZE_VANILLA: "black2-debug",
    SAVE_SIZE_BOUNDLESS: "boundless-b2-debug",
    SAVE_SIZE_UNWRITTEN: "unwritten-debug",
}

# Boundless 1 MiB geometry (matches compat/boundless-b2/src/bb2_ext_save.h)
BB2_MAIN_OFFSET = 0x000000
BB2_BACKUP_OFFSET = 0x0C5000
BB2_CRCS_OFFSET = 0x036200
BB2_FOOTER_OFFSET = 0x0362B4
BB2_TOTAL_SIZE = 0x0362C4
BB2_BLOCK_COUNT = 90
BB2_MAGIC = 0x31053527
BB2_DEXEXT_MAGIC = b"B2DEXEXT"
BB2_DEXEXT_COMMIT = b"B2DEX-COMMIT-v1!"
BB2_DEX_NATIVE_V2 = b"B2DEX-native-v2\x00"
BB2_DEXEXT_SLOTS = (0x80000, 0xA0000)
BB2_DEXEXT_HEADER_SIZE = 0x80
BB2_DEXEXT_COMMIT_OFFSET = 0x1FFF0

# Boundless 90-block sizes (0..72 stock DS_SIZES, 73..88 extra PC boxes, 89 BoxExtraMainSave)
BB2_DS_SIZES = tuple(save_image.DS_SIZES) + ((4080,) * 16) + (0x290,)


def _build_bb2_blocks() -> list[tuple[int, int]]:
    blocks: list[tuple[int, int]] = []
    off = 0
    for sz in BB2_DS_SIZES:
        aligned = save_image.align(sz, 4)
        blocks.append((off, aligned))
        off = save_image.align(off + aligned + 4, 256)
    return blocks


BB2_BLOCKS = _build_bb2_blocks()

# Block indices (identical between vanilla 73-block and Boundless 90-block layouts)
BLK_BAG = 25          # 0x18400 (0x9EC)
BLK_PARTY = 26        # 0x18E00 (0x534)
BLK_TRAINER = 27      # 0x19400 (0x0B0) — Config at +0x00 (4 bytes)
BLK_PLAYER = 28       # 0x19500 (0x0A8) — location at +0x80
BLK_FIELD_ACTORS = 41 # 0x1E200 (0x1400) — saved overworld NPCs (64 x 80B)
BLK_EVENT_WORK = 45   # 0x1FF00 (0x4E0) — vars @ +0x00, flags @ +0x35E
BLK_GIMMICK = 48      # 0x20800 (0x094)
BLK_MISC_MONEY = 52   # 0x21100 (0x0F0) — u32 money @ +0x00, u8 badges @ +0x04

BAG_POCKETS = {
    "items": (0x000, 310),
    "key_items": (0x4D8, 83),
    "tms": (0x624, 109),
    "medicine": (0x7D8, 48),
    "berries": (0x898, 64),
}

# Boundless Collection option bits in Config::padding2 (stored as (opts << 3) | 1)
OPT_BIT_INSTANT_UI = 0x003F      # bits 0..5 combined in Vol. I
OPT_BIT_BATTLE_INFO = 1 << 12
OPT_BIT_3D_BACKDROPS = 1 << 11
OPT_HARDLOCKED = (1 << 8) | (1 << 9) | (1 << 10)  # Shiny Sparkle + DexNav ORAS + Shiny Odds
OPT_COLOR_MASK = 0x03C0          # bits 6..9 (4-bit accent color)
OPT_COLOR_SHIFT = 6
OPT_DEFAULT_OPTS = 0x1721 | (0xC << OPT_COLOR_SHIFT)

# Config word 0 extra Boundless bits (matches nds/include/bw2_addrs.h)
CFG0_UI_THEME_W2_BIT = 1 << 11
CFG0_QUICK_SAVE_ON_BIT = 1 << 13
CFG0_BAG_AUTOSORT_OFF_BIT = 1 << 14
CFG0_OW_ENC_OFF_BIT = 1 << 15

STATUS_CODES = {
    "none": 0x00,
    "slp": 0x03,
    "psn": 0x08,
    "brn": 0x10,
    "frz": 0x20,
    "par": 0x40,
    "tox": 0x80,
}

PRESETS: dict[str, dict] = {
    "fresh-overworld": {
        "description": "Full-heal party, fast text, Instant UI ON, Battle Info ON, C-Gear OFF",
        "full_heal": True,
        "text_speed": "fast",
        "cgear": False,
        "instant_ui": True,
        "battle_info": True,
    },
    "low-hp-battle": {
        "description": "Lead Pokémon at 1 HP + Burned, stocked with Master/Ultra Balls & Full Restores",
        "full_heal": True,
        "party_hp": {"0": 1},
        "party_status": {"0": "brn"},
        "items": ["items:1:10", "items:2:50", "medicine:23:20"],
        "text_speed": "fast",
        "battle_info": True,
    },
    "rich-tester": {
        "description": "999,999 money + Master Balls x99, Ultra Balls x99, Rare Candies x99, Max Repels x99, Full Restores x99",
        "money": 999999,
        "items": [
            "items:1:99",
            "items:2:99",
            "items:77:99",
            "medicine:23:99",
            "medicine:50:99",
        ],
        "full_heal": True,
        "text_speed": "fast",
    },
    "postgame-8badges": {
        "description": "All 8 Unova badges, 999,999 money, full-healed party, fast text",
        "badges": 8,
        "money": 999999,
        "full_heal": True,
        "text_speed": "fast",
    },
    "white2-theme": {
        "description": "White 2 UI theme enabled",
        "ui_theme": "w2",
    },
    "classic-menu": {
        "description": "Instant UI OFF, 3D Backdrops OFF, Bag Auto-Sort OFF",
        "bag_autosort": False,
        "instant_ui": False,
        "backdrops_3d": False,
    },
}


# ---------------------------------------------------------------------------
# Gen 5 pk5 (220-byte party Pokémon) full Block A/B/C/D + battle-stats crypto
# ---------------------------------------------------------------------------

PK5_BLOCK_ORDERS = (
    "ABCD", "ABDC", "ACBD", "ACDB", "ADBC", "ADCB",
    "BACD", "BADC", "BCAD", "BCDA", "BDAC", "BDCA",
    "CABD", "CADB", "CBAD", "CBDA", "CDAB", "CDBA",
    "DABC", "DACB", "DBAC", "DBCA", "DCAB", "DCBA",
)


def _pk5_crypt_range(buf: bytearray, offset: int, length: int, seed: int) -> None:
    s = seed & 0xFFFFFFFF
    for pos in range(offset, offset + length, 2):
        s = (s * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
        word = struct.unpack_from("<H", buf, pos)[0] ^ ((s >> 16) & 0xFFFF)
        struct.pack_into("<H", buf, pos, word)


def _pk5_decrypt_blocks(buf: bytearray, mon_off: int) -> tuple[int, dict[str, bytearray]]:
    """Decrypt & unshuffle Gen 5 pk5 blocks A, B, C, D (32 bytes each)."""
    pid = struct.unpack_from("<I", buf, mon_off)[0]
    checksum = struct.unpack_from("<H", buf, mon_off + 6)[0]
    raw = bytearray(buf[mon_off + 0x08 : mon_off + 0x88])
    _pk5_crypt_range(raw, 0, 0x80, checksum)
    order = PK5_BLOCK_ORDERS[((pid >> 13) & 31) % 24]
    blocks = {letter: bytearray(raw[i * 32 : (i + 1) * 32]) for i, letter in enumerate(order)}
    return pid, blocks


def _pk5_encrypt_blocks(buf: bytearray, mon_off: int, pid: int, blocks: dict[str, bytearray]) -> int:
    """Re-shuffle blocks A..D, recompute Gen 5 pk5 u16 checksum, and re-encrypt."""
    order = PK5_BLOCK_ORDERS[((pid >> 13) & 31) % 24]
    plain = bytearray(0x80)
    for i, letter in enumerate(order):
        plain[i * 32 : (i + 1) * 32] = blocks[letter]
    checksum = sum(struct.unpack("<64H", plain)) & 0xFFFF
    _pk5_crypt_range(plain, 0, 0x80, checksum)
    struct.pack_into("<H", buf, mon_off + 6, checksum)
    buf[mon_off + 0x08 : mon_off + 0x88] = plain
    return checksum


def parse_party_slot_spec(spec: str) -> tuple[str, dict]:
    """Parse CLI `--party-slot SLOT:species=248:ability=45:item=270:moves=444,242:level=55`."""
    parts = [p.strip() for p in spec.split(":") if p.strip()]
    if len(parts) < 2:
        raise ValueError(f"Invalid --party-slot {spec!r}; expected SLOT:k=v[:k=v...]")
    slot_key = parts[0]
    out: dict = {}
    stats: dict[str, int] = {}
    for kv in parts[1:]:
        if "=" not in kv:
            raise ValueError(f"Invalid field {kv!r} in --party-slot {spec!r}")
        k, v = kv.split("=", 1)
        k = k.strip().lower()
        v = v.strip()
        if k in ("species", "ability", "item", "level", "nature", "form", "hp", "max_hp", "friendship", "exp"):
            out[k] = int(v, 0)
        elif k == "moves":
            out["moves"] = [int(m.strip(), 0) for m in v.split(",") if m.strip()]
        elif k == "ivs":
            out["ivs"] = int(v, 0) if "," not in v else [int(x.strip(), 0) for x in v.split(",")]
        elif k == "evs":
            out["evs"] = [int(x.strip(), 0) for x in v.split(",")]
        elif k in ("atk", "def", "spe", "spa", "spd"):
            stats[k] = int(v, 0)
        elif k == "status":
            out["status"] = v
        else:
            raise ValueError(f"Unknown --party-slot key {k!r}")
    if stats:
        out["stats"] = stats
    return slot_key, out


def _patch_party_block(
    buf: bytearray,
    block_off: int,
    *,
    full_heal: bool = False,
    party_hp: dict[str, int] | None = None,
    party_status: dict[str, str] | None = None,
    party_slots: dict[str, dict] | None = None,
) -> list[str]:
    notes: list[str] = []
    count = min(6, buf[block_off + 4])
    if count == 0:
        return notes
    for slot in range(count):
        mon_off = block_off + 8 + slot * 220
        pid = struct.unpack_from("<I", buf, mon_off)[0]
        if pid == 0 and struct.unpack_from("<H", buf, mon_off + 6)[0] == 0:
            continue

        slot_spec = None
        if party_slots:
            slot_spec = party_slots.get(str(slot)) or party_slots.get("all")

        # 1. Encrypted core blocks A/B/C/D (species, item, ability, moves, IVs, EVs, nature, form)
        slot_notes: list[str] = []
        if slot_spec:
            _, blocks = _pk5_decrypt_blocks(buf, mon_off)
            blk_a = blocks["A"]
            blk_b = blocks["B"]
            blk_c = blocks["C"]
            blk_d = blocks["D"]
            core_changed = False

            if "species" in slot_spec:
                struct.pack_into("<H", blk_a, 0x00, int(slot_spec["species"]) & 0xFFFF)
                slot_notes.append(f"species={slot_spec['species']}")
                core_changed = True
            if "item" in slot_spec:
                struct.pack_into("<H", blk_a, 0x02, int(slot_spec["item"]) & 0xFFFF)
                slot_notes.append(f"item={slot_spec['item']}")
                core_changed = True
            if "exp" in slot_spec:
                struct.pack_into("<I", blk_a, 0x08, int(slot_spec["exp"]) & 0xFFFFFFFF)
                slot_notes.append(f"exp={slot_spec['exp']}")
                core_changed = True
            elif "level" in slot_spec:
                # Keep Block A EXP aligned with requested level (n^3 matches Medium-Fast exactly & all curves closely)
                lvl = max(1, min(100, int(slot_spec["level"])))
                struct.pack_into("<I", blk_a, 0x08, min(1640000, lvl ** 3))
                core_changed = True
            if "friendship" in slot_spec:
                blk_a[0x0C] = int(slot_spec["friendship"]) & 0xFF
                core_changed = True
            if "ability" in slot_spec:
                blk_a[0x0D] = int(slot_spec["ability"]) & 0xFF
                slot_notes.append(f"ability={slot_spec['ability']}")
                core_changed = True
            if "evs" in slot_spec:
                evs = list(slot_spec["evs"])[:6]
                for i, ev in enumerate(evs):
                    blk_a[0x10 + i] = max(0, min(252, int(ev)))
                slot_notes.append(f"evs={evs}")
                core_changed = True
            if "moves" in slot_spec:
                moves = [int(m) for m in slot_spec["moves"][:4]]
                for i in range(4):
                    mid = moves[i] if i < len(moves) else 0
                    struct.pack_into("<H", blk_b, i * 2, mid & 0xFFFF)
                    blk_b[0x08 + i] = 20 if mid else 0
                    blk_b[0x0C + i] = 0
                slot_notes.append(f"moves={moves}")
                core_changed = True
            if "ivs" in slot_spec:
                raw_ivs = slot_spec["ivs"]
                iv_list = [int(raw_ivs)] * 6 if isinstance(raw_ivs, int) else [int(x) for x in raw_ivs[:6]]
                iv_list += [31] * (6 - len(iv_list))
                old_iv32 = struct.unpack_from("<I", blk_b, 0x10)[0]
                iv32 = old_iv32 & 0xC0000000
                for i, iv in enumerate(iv_list[:6]):
                    iv32 |= (max(0, min(31, iv)) & 0x1F) << (i * 5)
                struct.pack_into("<I", blk_b, 0x10, iv32)
                slot_notes.append(f"ivs={iv_list[:6]}")
                core_changed = True
            if "form" in slot_spec:
                blk_b[0x18] = (blk_b[0x18] & 0x07) | ((int(slot_spec["form"]) & 0x1F) << 3)
                slot_notes.append(f"form={slot_spec['form']}")
                core_changed = True
            if "nature" in slot_spec:
                blk_b[0x19] = int(slot_spec["nature"]) % 25
                slot_notes.append(f"nature={slot_spec['nature']}")
                core_changed = True
            if "nickname" in slot_spec:
                nick = str(slot_spec["nickname"])[:10]
                words = [ord(ch) for ch in nick] + [0xFFFF] * (11 - len(nick))
                for i, w in enumerate(words):
                    struct.pack_into("<H", blk_c, i * 2, w)
                blk_b[0x13] |= 0x80
                core_changed = True
            if "ot_name" in slot_spec:
                ot = str(slot_spec["ot_name"])[:7]
                words = [ord(ch) for ch in ot] + [0xFFFF] * (8 - len(ot))
                for i, w in enumerate(words):
                    struct.pack_into("<H", blk_d, i * 2, w)
                core_changed = True
            if "ot_gender" in slot_spec:
                if int(slot_spec["ot_gender"]):
                    blk_d[0x1C] |= 0x80
                else:
                    blk_d[0x1C] &= 0x7F
                core_changed = True

            if core_changed:
                _pk5_encrypt_blocks(buf, mon_off, pid, blocks)

        # 2. Decrypt battle-stats block (0x88..0xDC, 84 bytes, seeded by PID)
        _pk5_crypt_range(buf, mon_off + 0x88, 0x54, pid)
        status_val = buf[mon_off + 0x88]
        level_val = buf[mon_off + 0x8C]
        cur_hp, max_hp = struct.unpack_from("<HH", buf, mon_off + 0x8E)

        changed = False
        if slot_spec:
            if "level" in slot_spec:
                level_val = max(1, min(100, int(slot_spec["level"])))
                buf[mon_off + 0x8C] = level_val
                slot_notes.append(f"lv={level_val}")
                changed = True
            if "max_hp" in slot_spec:
                max_hp = max(1, min(999, int(slot_spec["max_hp"])))
                struct.pack_into("<H", buf, mon_off + 0x90, max_hp)
                if cur_hp > max_hp:
                    cur_hp = max_hp
                changed = True
            if "hp" in slot_spec:
                cur_hp = max(0, min(max_hp, int(slot_spec["hp"])))
                changed = True
            if "status" in slot_spec:
                st_l = str(slot_spec["status"]).lower()
                if st_l not in STATUS_CODES:
                    raise ValueError(f"Unknown status {slot_spec['status']!r}; expected one of {sorted(STATUS_CODES)}")
                status_val = STATUS_CODES[st_l]
                changed = True
            if "stats" in slot_spec:
                for sk, soff in (("atk", 0x92), ("def", 0x94), ("spe", 0x96), ("spa", 0x98), ("spd", 0x9A)):
                    if sk in slot_spec["stats"]:
                        struct.pack_into("<H", buf, mon_off + soff, max(1, min(999, int(slot_spec["stats"][sk]))))
                slot_notes.append(f"stats={slot_spec['stats']}")
                changed = True

        if full_heal and max_hp > 0:
            cur_hp = max_hp
            status_val = 0
            changed = True

        if party_hp:
            for key, target in party_hp.items():
                if key == "all" or key == str(slot):
                    if max_hp > 0:
                        if target <= 1:
                            cur_hp = max(1, target)
                        elif target >= 100:
                            cur_hp = max_hp
                        else:
                            cur_hp = max(1, (max_hp * target) // 100)
                        changed = True

        if party_status:
            for key, st_name in party_status.items():
                if key == "all" or key == str(slot):
                    key_l = st_name.lower()
                    if key_l not in STATUS_CODES:
                        raise ValueError(f"Unknown status {st_name!r}; expected one of {sorted(STATUS_CODES)}")
                    status_val = STATUS_CODES[key_l]
                    changed = True

        if changed:
            buf[mon_off + 0x88] = status_val
            struct.pack_into("<H", buf, mon_off + 0x8E, cur_hp)
        if changed or slot_notes:
            extra = (" " + " ".join(slot_notes)) if slot_notes else ""
            notes.append(f"party[{slot}]: hp={cur_hp}/{max_hp} status=0x{status_val:02x}{extra}")

        # Re-encrypt battle-stats block
        _pk5_crypt_range(buf, mon_off + 0x88, 0x54, pid)
    return notes


# ---------------------------------------------------------------------------
# Bag, Config, Location, Progression, EventWork mutators
# ---------------------------------------------------------------------------

def _guess_pocket(item_id: int) -> str:
    if 17 <= item_id <= 54:
        return "medicine"
    if 149 <= item_id <= 212:
        return "berries"
    if (328 <= item_id <= 427) or (618 <= item_id <= 620):
        return "tms"
    return "items"


def _parse_item_spec(spec: str) -> tuple[str, int, int]:
    parts = [p.strip() for p in spec.split(":")]
    if len(parts) == 2:
        item_id, qty = int(parts[0], 0), int(parts[1], 0)
        pocket = _guess_pocket(item_id)
    elif len(parts) == 3:
        pocket, item_id, qty = parts[0].lower(), int(parts[1], 0), int(parts[2], 0)
        if pocket not in BAG_POCKETS:
            raise ValueError(f"Unknown bag pocket {pocket!r}; expected one of {sorted(BAG_POCKETS)}")
    else:
        raise ValueError(f"Invalid item spec {spec!r}; use ID:QTY or POCKET:ID:QTY")
    if not (1 <= item_id <= 0xFFFF and 0 <= qty <= 999):
        raise ValueError(f"Invalid item id/qty in {spec!r}")
    return pocket, item_id, qty


def _set_bag_item(buf: bytearray, bag_off: int, pocket: str, item_id: int, qty: int) -> None:
    p_off, p_cap = BAG_POCKETS[pocket]
    base = bag_off + p_off
    empty_slot = None
    for i in range(p_cap):
        cur_id, _cur_qty = struct.unpack_from("<HH", buf, base + i * 4)
        if cur_id == item_id:
            if qty == 0:
                struct.pack_into("<HH", buf, base + i * 4, 0, 0)
            else:
                struct.pack_into("<HH", buf, base + i * 4, item_id, qty)
            return
        if cur_id == 0 and empty_slot is None:
            empty_slot = i
    if qty == 0:
        return
    if empty_slot is None:
        raise ValueError(f"Bag pocket {pocket!r} is full (cap={p_cap})")
    struct.pack_into("<HH", buf, base + empty_slot * 4, item_id, qty)


def _coordinate_fx32(text: str | float | int) -> int:
    try:
        value = Decimal(str(text)) * 65536
        if not value.is_finite() or value != value.to_integral_value() or not 0 <= value <= 0x7FFFFFFF:
            raise ValueError()
        return int(value)
    except (InvalidOperation, ValueError):
        raise ValueError(f"Invalid fx32 tile coordinate: {text!r}") from None


def _resolve_zone_and_gimmick(zone_spec: str | int) -> tuple[int, int]:
    if isinstance(zone_spec, int) or (isinstance(zone_spec, str) and zone_spec.isdigit()):
        return int(zone_spec), -1
    import subprocess
    lock = json.loads((ROOT / "upstream.lock").read_text(encoding="utf-8"))
    commit = lock["sources"]["pokebw2"]["commit"]
    up = resolve_upstream_dir("pokebw2")

    def _git_show(path: str) -> str:
        return subprocess.check_output(["git", "-C", str(up), "show", f"{commit}:{path}"], text=True)

    names: dict[str, int] = {}
    val = -1
    for line in _git_show("generated/zones.txt").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        fields = line.split("=", 1)
        val = int(fields[1].strip(), 0) if len(fields) == 2 else val + 1
        names[fields[0].strip()] = val

    key = str(zone_spec).strip()
    if key not in names and f"ZONE_{key}" in names:
        key = f"ZONE_{key}"
    if key not in names:
        raise ValueError(f"Unknown zone name {zone_spec!r}")
    table = json.loads(_git_show("res/field/zone_gimmicks/zone_gimmicks.json"))
    rows = next(v for v in table.values() if isinstance(v, list))
    gimmicks = {row["zone"]: row["gimmick"] for row in rows}
    return names[key], gimmicks.get(key, -1)


def _patch_config(buf: bytearray, trainer_off: int, cond: dict) -> tuple[list[str], dict[str, int]]:
    """Apply all DS/Boundless save settings via the data-driven settings_registry.

    Returns `(notes, mirrored_3ds_port_settings)`.
    """
    raw_settings: dict = {}
    # Pull any legacy top-level keys that match known settings or aliases
    for k in (
        "text_speed", "sound", "battle_style", "battle_scene", "kanji",
        "save_before_ir", "cgear", "ow_encounters", "ui_theme", "bag_autosort",
        "quick_save", "instant_ui", "fast_battles", "backdrops_3d", "3d_backdrops",
        "battle_info", "color_theme", "accent_theme",
    ):
        if k in cond and cond[k] is not None:
            raw_settings[k] = cond[k]
    # Overlay explicit `settings` dict (`--set key=val` takes highest precedence)
    for k, v in (cond.get("settings") or {}).items():
        if v is not None:
            raw_settings[k] = v
    if not raw_settings:
        return [], {}
    save_vals, port_vals = settings_registry.partition_settings(raw_settings)
    notes = settings_registry.apply_save_settings_to_config(buf, trainer_off, save_vals)
    for pk, pv in sorted(port_vals.items()):
        if pk not in save_vals:
            notes.append(f"3ds_setting:{pk}={pv}")
    return notes, port_vals


# ---------------------------------------------------------------------------
# Resealing & Verification (512 KiB Vanilla AND 1 MiB Boundless)
# ---------------------------------------------------------------------------

def _reseal_vanilla_512k(buf: bytearray, modified_blocks: set[int]) -> None:
    for base in (0, save_image.COPY_BYTES):
        # Skip empty/uninitialized backup bank
        _, size, magic = struct.unpack_from("<III", buf, base + save_image.SAVE_BYTES - 16)
        if size != save_image.SAVE_BYTES or magic != save_image.MAGIC:
            continue
        for idx in modified_blocks:
            off, sz = save_image.BLOCKS[idx]
            start = base + off
            csum = save_image.crc(buf[start : start + sz])
            struct.pack_into("<H", buf, start + sz + 2, csum)
            struct.pack_into("<H", buf, base + save_image.CRC_OFFSET + idx * 2, csum)
        table = buf[base + save_image.CRC_OFFSET : base + save_image.CRC_OFFSET + save_image.CRC_BYTES]
        struct.pack_into("<H", buf, base + save_image.SAVE_BYTES - 2, save_image.crc(table))

    copies = save_image.inspect(bytes(buf))
    if not any(c["layout"] == "cartridge" and not c["bad_blocks"] for c in copies):
        raise ValueError(f"Vanilla 512 KiB reseal failed CRC check: {copies}")


def _compute_bb2_main_sha256(buf: bytearray, bank_base: int) -> tuple[int, bytes]:
    """Recompute all 90 block CRC16s + footer CRC16 + exact B2DEX-native-v2 main_save_sha256."""
    sha = hashlib.sha256()
    sha.update(BB2_DEX_NATIVE_V2)
    for i, (off, sz) in enumerate(BB2_BLOCKS):
        start = bank_base + off
        block = buf[start : start + sz]
        csum = save_image.crc(block)
        struct.pack_into("<H", buf, start + sz + 2, csum)
        struct.pack_into("<H", buf, bank_base + BB2_CRCS_OFFSET + i * 2, csum)
        sha.update(struct.pack("<II", i, sz))
        sha.update(block)
    footer_crc = save_image.crc(buf[bank_base + BB2_CRCS_OFFSET : bank_base + BB2_CRCS_OFFSET + BB2_BLOCK_COUNT * 2])
    struct.pack_into("<H", buf, bank_base + BB2_FOOTER_OFFSET + 14, footer_crc)
    sha.update(buf[bank_base + BB2_CRCS_OFFSET : bank_base + BB2_CRCS_OFFSET + 0xC4])
    save_count = struct.unpack_from("<I", buf, bank_base + BB2_FOOTER_OFFSET)[0]
    return save_count, sha.digest()


def _reseal_boundless_1m(buf: bytearray) -> dict:
    """Reseal valid Boundless 1 MiB main/backup banks AND re-sign matching B2DEXEXT slots."""
    bank_shas: dict[int, bytes] = {}
    banks_sealed = 0
    for base in (BB2_MAIN_OFFSET, BB2_BACKUP_OFFSET):
        _, total_sz, magic = struct.unpack_from("<III", buf, base + BB2_FOOTER_OFFSET)
        if total_sz != BB2_TOTAL_SIZE or magic != BB2_MAGIC:
            continue
        scount, main_sha = _compute_bb2_main_sha256(buf, base)
        bank_shas[scount] = main_sha
        banks_sealed += 1

    if not bank_shas:
        raise ValueError("No valid Boundless 1 MiB save bank found at 0x00000 or 0xC5000")

    updated_slots = 0
    for slot_base in BB2_DEXEXT_SLOTS:
        if buf[slot_base : slot_base + 8] != BB2_DEXEXT_MAGIC:
            continue
        if buf[slot_base + BB2_DEXEXT_COMMIT_OFFSET : slot_base + BB2_DEXEXT_COMMIT_OFFSET + 16] != BB2_DEXEXT_COMMIT:
            continue
        hdr = bytearray(buf[slot_base : slot_base + BB2_DEXEXT_HEADER_SIZE])
        payload_size = struct.unpack_from("<I", hdr, 12)[0]
        slot_save_count = struct.unpack_from("<I", hdr, 20)[0]
        target_sha = bank_shas.get(slot_save_count)
        if target_sha is None:
            # Fall back to newest bank if slot count didn't match directly
            newest_count = max(bank_shas)
            target_sha = bank_shas[newest_count]
            struct.pack_into("<I", hdr, 20, newest_count)
        # Update main_save_sha256 (offset 0x34..0x54)
        hdr[0x34:0x54] = target_sha
        # Zero slot_sha256 (offset 0x54..0x74) and recompute over header || payload
        hdr[0x54:0x74] = bytes(32)
        slot_sha = hashlib.sha256(
            bytes(hdr) + bytes(buf[slot_base + BB2_DEXEXT_HEADER_SIZE : slot_base + BB2_DEXEXT_HEADER_SIZE + payload_size])
        ).digest()
        if len(buf) == 0x200000:
            # Keep each UNWR commit bound to the same B2DEXEXT slot across conditioning.
            old_slot = bytes(buf[slot_base + 84:slot_base + 116])
            for off in (0xFC000, 0xFE000):
                digest = bytes(buf[off + 2948:off + 2980])
                marker = off + 0x1FF0
                extension = struct.unpack_from("<H", buf, off + 566)[0]
                size = {0x5057: 168, 0x5058: 772, 0x5059: 2188, 0x505A: 2656, 0x505B: 5072, 0x505C: 5168}.get(extension, 0)
                start = off + (0xBC0 if extension == 0x505C else 0xC00)
                digest_data = digest + buf[start:start + size]
                if buf[marker:marker + 16] == hashlib.sha256(old_slot + digest_data).digest()[:16]:
                    if hashlib.sha256(buf[off:off + 2948]).digest() != digest:
                        raise ValueError("Invalid Unwritten campaign digest")
                    buf[marker:marker + 16] = hashlib.sha256(slot_sha + digest_data).digest()[:16]
        hdr[0x54:0x74] = slot_sha
        buf[slot_base : slot_base + BB2_DEXEXT_HEADER_SIZE] = hdr
        updated_slots += 1

    return {"banks_sealed": banks_sealed, "dexext_slots_resigned": updated_slots}


# ---------------------------------------------------------------------------
# High-level Condition Applicator
# ---------------------------------------------------------------------------

def _parse_badges(val: int | str) -> int:
    if isinstance(val, int):
        return (1 << val) - 1 if 0 <= val <= 8 else (val & 0xFF)
    s = str(val).strip()
    if s.lower().startswith("0x"):
        return int(s, 16) & 0xFF
    if "," in s:
        mask = 0
        for tok in s.split(","):
            idx = int(tok.strip())
            if not 1 <= idx <= 8:
                raise ValueError(f"Badge number must be 1..8, got {idx}")
            mask |= 1 << (idx - 1)
        return mask
    n = int(s)
    if not 0 <= n <= 8:
        raise ValueError(f"Badge count must be 0..8, got {n}")
    return (1 << n) - 1


def merge_conditions(conditions: dict) -> dict:
    """Expand any named `preset` (or list of presets) into a concrete conditions dict."""
    merged: dict = {}
    presets = conditions.get("preset")
    if presets:
        if isinstance(presets, str):
            presets = [p.strip() for p in presets.split(",") if p.strip()]
        for p in presets:
            if p not in PRESETS:
                raise ValueError(f"Unknown preset {p!r}; available: {sorted(PRESETS)}")
            for k, v in PRESETS[p].items():
                if k == "description":
                    continue
                if k == "items":
                    merged.setdefault("items", []).extend(v)
                elif isinstance(v, dict):
                    merged.setdefault(k, {}).update(v)
                else:
                    merged[k] = v
    for k, v in conditions.items():
        if k == "preset" or v is None:
            continue
        if k == "items":
            merged.setdefault("items", []).extend(v)
        elif isinstance(v, dict):
            merged.setdefault(k, {}).update(v)
        else:
            merged[k] = v
    return merged


def apply_conditions(raw_save: bytes, conditions: dict) -> tuple[bytes, dict]:
    """Return `(patched_save_bytes, summary_report)` without mutating inputs."""
    size = len(raw_save)
    if size not in (SAVE_SIZE_VANILLA, SAVE_SIZE_BOUNDLESS, SAVE_SIZE_UNWRITTEN):
        raise ValueError(f"Unsupported save size {size} (expected 512 KiB, 1 MiB, or 2 MiB)")
    is_boundless = size in (SAVE_SIZE_BOUNDLESS, SAVE_SIZE_UNWRITTEN)
    cond = merge_conditions(conditions)

    buf = bytearray(raw_save)
    banks = (BB2_MAIN_OFFSET, BB2_BACKUP_OFFSET) if is_boundless else (0, save_image.COPY_BYTES)
    blocks = BB2_BLOCKS if is_boundless else save_image.BLOCKS
    valid_banks: list[int] = []
    for base in banks:
        if is_boundless:
            _, tsz, mag = struct.unpack_from("<III", buf, base + BB2_FOOTER_OFFSET)
            if tsz == BB2_TOTAL_SIZE and mag == BB2_MAGIC:
                valid_banks.append(base)
        else:
            _, tsz, mag = struct.unpack_from("<III", buf, base + save_image.SAVE_BYTES - 16)
            if tsz == save_image.SAVE_BYTES and mag == save_image.MAGIC:
                valid_banks.append(base)
    if not valid_banks:
        raise ValueError("Source save has no valid main or backup bank")

    modified_blocks: set[int] = set()
    notes: list[str] = []
    port_settings: dict[str, int] = {}

    # Resolve zone/gimmick once if requested
    zone_gimmick: tuple[int, int] | None = None
    if "zone" in cond:
        zone_gimmick = _resolve_zone_and_gimmick(cond["zone"])

    tile_xz: tuple[int, int] | None = None
    if "tile" in cond:
        t = cond["tile"]
        if isinstance(t, str):
            tx, tz = [p.strip() for p in t.split(",")]
        else:
            tx, tz = t[0], t[1]
        tile_xz = (_coordinate_fx32(tx), _coordinate_fx32(tz))
    elif "tile_x" in cond or "tile_z" in cond:
        if "tile_x" not in cond or "tile_z" not in cond:
            raise ValueError("Both tile_x and tile_z are required when setting tile coordinates")
        tile_xz = (_coordinate_fx32(cond["tile_x"]), _coordinate_fx32(cond["tile_z"]))

    rail = cond.get("rail_position")
    if rail is not None:
        if tile_xz is not None or zone_gimmick is None:
            raise ValueError("A rail position requires a zone and cannot be combined with a tile")
        try:
            rail_bytes = struct.pack("<HBBhH", *rail)
        except (TypeError, struct.error) as exc:
            raise ValueError("Expected rail component, line flag, direction, side, front") from exc
        if rail[1] > 1:
            raise ValueError("Rail line flag must be zero or one")

    weather = cond.get("field_weather")
    if weather is not None and (type(weather) is not int or not 0 <= weather < 15):
        raise ValueError("Field weather must be a weather ID from 0 to 14")

    parsed_items = [_parse_item_spec(spec) for spec in cond.get("items", [])]

    for b_idx, base in enumerate(valid_banks):
        record_notes = b_idx == 0

        # 1. Location, Saved Field Actors & Gimmick (Blocks 28 + 41 + 48)
        if zone_gimmick is not None or tile_xz is not None:
            loc_off = base + blocks[BLK_PLAYER][0] + 0x80
            if zone_gimmick is not None:
                z_id, g_id = zone_gimmick
                prev_zone = struct.unpack_from("<H", buf, loc_off)[0]
                struct.pack_into("<H", buf, loc_off, z_id)
                if prev_zone != z_id:
                    act_off, act_sz = blocks[BLK_FIELD_ACTORS]
                    buf[base + act_off : base + act_off + act_sz] = bytes(act_sz)
                    modified_blocks.add(BLK_FIELD_ACTORS)
                gim_off = base + blocks[BLK_GIMMICK][0]
                struct.pack_into("<i", buf, gim_off, g_id)
                buf[gim_off + 4 : gim_off + 0x84] = bytes(0x80)
                modified_blocks.add(BLK_GIMMICK)
                if record_notes:
                    notes.append(f"zone={cond['zone']} (id={z_id}, gimmick={g_id})")
            if tile_xz is not None:
                struct.pack_into("<iii", buf, loc_off + 4, tile_xz[0], 0, tile_xz[1])
                buf[loc_off + 16 : loc_off + 28] = bytes(12)
                if record_notes:
                    notes.append(f"tile=({tile_xz[0]/65536:.2f}, {tile_xz[1]/65536:.2f})")
            if rail is not None:
                # SaveLocation keeps a rail position alongside the grid coordinates.
                buf[loc_off + 4 : loc_off + 16] = bytes(12)
                struct.pack_into("<8shBB", buf, loc_off + 16, rail_bytes, 0, 1, 0)
                if record_notes:
                    notes.append(f"rail_position={rail}")
            modified_blocks.add(BLK_PLAYER)

        if weather is not None:
            buf[base + blocks[BLK_PLAYER][0] + 0x74] = weather
            modified_blocks.add(BLK_PLAYER)
            if record_notes:
                notes.append(f"field_weather={weather}")

        # 2. Money & Unova Badges (Block 52)
        if "money" in cond or "badges" in cond:
            m_off = base + blocks[BLK_MISC_MONEY][0]
            if "money" in cond:
                money = max(0, min(9999999, int(cond["money"])))
                struct.pack_into("<I", buf, m_off, money)
                if record_notes:
                    notes.append(f"money={money}")
            if "badges" in cond:
                mask = _parse_badges(cond["badges"])
                buf[m_off + 4] = mask
                if record_notes:
                    notes.append(f"badges=0x{mask:02x} ({bin(mask).count('1')} badges)")
            modified_blocks.add(BLK_MISC_MONEY)

        # 3. Bag Items (Block 25)
        if parsed_items:
            bag_off = base + blocks[BLK_BAG][0]
            for pocket, item_id, qty in parsed_items:
                _set_bag_item(buf, bag_off, pocket, item_id, qty)
                if record_notes:
                    notes.append(f"bag[{pocket}]: item {item_id} x{qty}")
            modified_blocks.add(BLK_BAG)

        # 4. EventWork Flags & Vars (Block 45)
        if cond.get("flags") or cond.get("vars"):
            ev_off = base + blocks[BLK_EVENT_WORK][0]
            for raw_k, raw_v in (cond.get("vars") or {}).items():
                vid = int(raw_k, 0) if isinstance(raw_k, str) else int(raw_k)
                vval = int(raw_v, 0) if isinstance(raw_v, str) else int(raw_v)
                idx = vid - 0x4000 if vid >= 0x4000 else vid
                if not 0 <= idx < 0x1AF:
                    raise ValueError(f"Standard EventVar 0x{vid:04x} out of Block 45 bounds (0x4000..0x41AE)")
                struct.pack_into("<H", buf, ev_off + idx * 2, vval & 0xFFFF)
                if record_notes:
                    notes.append(f"var[0x{0x4000 + idx:04x}]={vval}")
            for raw_k, raw_v in (cond.get("flags") or {}).items():
                fid = int(raw_k, 0) if isinstance(raw_k, str) else int(raw_k)
                fval = bool(int(raw_v, 0) if isinstance(raw_v, str) else raw_v)
                if not 0 <= fid < 0x180 * 8:
                    raise ValueError(f"Standard EventFlag 0x{fid:04x} out of Block 45 bounds (0..3071)")
                byte_pos = ev_off + 0x35E + (fid >> 3)
                bit = 1 << (fid & 7)
                if fval:
                    buf[byte_pos] |= bit
                else:
                    buf[byte_pos] &= ~bit
                if record_notes:
                    notes.append(f"flag[0x{fid:04x}]={int(fval)}")
            modified_blocks.add(BLK_EVENT_WORK)

        # 5. Config / Options (Block 27) + mirrored 3DS settings.bin values
        cfg_notes, p_vals = _patch_config(buf, base + blocks[BLK_TRAINER][0], cond)
        if cfg_notes:
            if any(n.startswith("setting:") for n in cfg_notes):
                modified_blocks.add(BLK_TRAINER)
            if record_notes:
                notes.extend(cfg_notes)
                port_settings.update(p_vals)

        # 6. Party HP / Status / Full Heal / Full pk5 Slot Edits (Block 26)
        if cond.get("full_heal") or cond.get("party_hp") or cond.get("party_status") or cond.get("party_slots"):
            p_notes = _patch_party_block(
                buf,
                base + blocks[BLK_PARTY][0],
                full_heal=bool(cond.get("full_heal")),
                party_hp=cond.get("party_hp"),
                party_status=cond.get("party_status"),
                party_slots=cond.get("party_slots"),
            )
            if p_notes:
                modified_blocks.add(BLK_PARTY)
                if record_notes:
                    notes.extend(p_notes)

    if is_boundless:
        seal_info = _reseal_boundless_1m(buf)
    else:
        _reseal_vanilla_512k(buf, modified_blocks)
        seal_info = {"banks_sealed": len(valid_banks), "dexext_slots_resigned": 0}

    out_bytes = bytes(buf)
    settings_bin = settings_registry.encode_settings_bin(port_settings) if port_settings else None
    options_text = settings_registry.encode_options_text_overlay(port_settings) if port_settings else None
    summary = {
        "schema": "unwritten" if size == SAVE_SIZE_UNWRITTEN else "boundless-1m" if is_boundless else "bw2-vanilla-512k",
        "size_bytes": len(out_bytes),
        "sha256": hashlib.sha256(out_bytes).hexdigest(),
        "modified_blocks": sorted(modified_blocks),
        "applied": notes,
        "port_settings": port_settings,
        "has_settings_bin": settings_bin is not None,
        "options_text": options_text,
        **seal_info,
    }
    if settings_bin is not None:
        summary["settings_bin_hex"] = settings_bin.hex()
    return out_bytes, summary


# ---------------------------------------------------------------------------
# CLI Argument Helpers (reused by replay_harness.py and nds_harness.py)
# ---------------------------------------------------------------------------

def add_condition_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--set",
        dest="set_kv",
        action="append",
        default=[],
        metavar="KEY=VAL",
        help="Set ANY DS/Boundless save setting or 3DS settings.bin option (repeatable; run `saves settings` to list all)",
    )
    parser.add_argument("--preset", action="append", default=[], help=f"Named preset ({', '.join(sorted(PRESETS))})")
    parser.add_argument("--zone", default=None, help="Zone enum name or numeric ID (e.g. ZONE_CASTELIA_CITY)")
    parser.add_argument("--field-weather", type=int, choices=range(15), help="Saved field weather (0 clear, 2 rain, 6 thunderstorm)")
    parser.add_argument("--tile", default=None, help="Player tile coordinates 'X,Z' (e.g. '11.5,2.5')")
    parser.add_argument("--badges", default=None, help="Badge count 0..8, hex mask 0xFF, or list '1,2,3'")
    parser.add_argument("--money", type=int, default=None, help="Pokédollars (0..9999999)")
    parser.add_argument("--item", action="append", default=[], help="Add/set bag item 'ID:QTY' or 'POCKET:ID:QTY' (repeatable)")
    parser.add_argument("--flag", action="append", default=[], help="Set EventFlag 'ID=0|1' (repeatable)")
    parser.add_argument("--var", action="append", default=[], help="Set EventVar '0x40XX=VAL' (repeatable)")
    parser.add_argument("--full-heal", action="store_true", help="Full HP & clear status for all party Pokémon")
    parser.add_argument("--party-hp", action="append", default=[], help="Set party HP percent 'SLOT:PCT' or 'all:1' (repeatable)")
    parser.add_argument("--party-status", action="append", default=[], help="Set party status 'SLOT:brn|par|psn|slp|frz|tox|none'")
    parser.add_argument(
        "--party-slot",
        action="append",
        default=[],
        metavar="SLOT:k=v",
        help="Full Gen 5 pk5 edit (e.g. '0:species=248:ability=45:item=270:moves=444,242,89,349:level=55', repeatable)",
    )
    parser.add_argument("--text-speed", choices=("slow", "mid", "fast"), default=None)
    parser.add_argument("--battle-style", choices=("shift", "set"), default=None)
    parser.add_argument("--battle-scene", choices=("on", "off"), default=None)
    parser.add_argument("--cgear", choices=("on", "off"), default=None)
    parser.add_argument("--instant-ui", choices=("on", "off"), default=None)
    parser.add_argument("--fast-battles", choices=("on", "off"), default=None)
    parser.add_argument("--3d-backdrops", dest="backdrops_3d", choices=("on", "off"), default=None)
    parser.add_argument("--battle-info", choices=("on", "off"), default=None)
    parser.add_argument("--ow-encounters", choices=("on", "off"), default=None)
    parser.add_argument("--bag-autosort", choices=("on", "off"), default=None)
    parser.add_argument("--quick-save", choices=("on", "off"), default=None)
    parser.add_argument("--ui-theme", choices=("b2", "w2"), default=None)
    parser.add_argument("--color-theme", type=int, default=None, help="Boundless accent color index (0..12)")


def conditions_from_args(args: argparse.Namespace) -> dict:
    def _opt_bool(v: str | None) -> bool | None:
        return None if v is None else (v.lower() == "on")

    cond: dict = {}
    if getattr(args, "set_kv", None):
        kv_map: dict[str, str] = {}
        for item in args.set_kv:
            if "=" not in item:
                raise ValueError(f"--set expects KEY=VAL, got {item!r}")
            k, v = item.split("=", 1)
            kv_map[k.strip()] = v.strip()
        cond["settings"] = kv_map
    if getattr(args, "preset", None):
        cond["preset"] = list(args.preset)
    for attr in ("zone", "tile", "field_weather", "badges", "money", "text_speed", "battle_style", "ui_theme", "color_theme"):
        val = getattr(args, attr, None)
        if val is not None:
            cond[attr] = val
    for attr in ("battle_scene", "cgear", "instant_ui", "fast_battles", "backdrops_3d", "battle_info", "ow_encounters", "bag_autosort", "quick_save"):
        val = _opt_bool(getattr(args, attr, None))
        if val is not None:
            cond[attr] = val
    if getattr(args, "full_heal", False):
        cond["full_heal"] = True
    if getattr(args, "item", None):
        cond["items"] = list(args.item)
    if getattr(args, "flag", None):
        flags = {}
        for item in args.flag:
            k, v = item.split("=", 1)
            flags[k.strip()] = int(v.strip(), 0)
        cond["flags"] = flags
    if getattr(args, "var", None):
        evars = {}
        for item in args.var:
            k, v = item.split("=", 1)
            evars[k.strip()] = int(v.strip(), 0)
        cond["vars"] = evars
    if getattr(args, "party_hp", None):
        hp = {}
        for item in args.party_hp:
            k, v = item.split(":", 1)
            hp[k.strip()] = int(v.strip())
        cond["party_hp"] = hp
    if getattr(args, "party_status", None):
        st = {}
        for item in args.party_status:
            k, v = item.split(":", 1)
            st[k.strip()] = v.strip()
        cond["party_status"] = st
    if getattr(args, "party_slot", None):
        ps: dict[str, dict] = {}
        for item in args.party_slot:
            sk, spec = parse_party_slot_spec(item)
            ps.setdefault(sk, {}).update(spec)
        cond["party_slots"] = ps
    return cond


def _resolve_base_save(slug_or_path: str) -> Path:
    p = Path(slug_or_path).expanduser()
    if p.is_file():
        return p.resolve()
    col = resolve_shared_dir("build/save-collection", require_file="catalog.json")
    cat_path = col / "catalog.json"
    if cat_path.is_file():
        saves = json.loads(cat_path.read_text(encoding="utf-8")).get("saves", {})
        if slug_or_path in saves:
            cand = col / (saves[slug_or_path].get("file") or f"{slug_or_path}.sav")
            if cand.is_file():
                return cand.resolve()
    raise FileNotFoundError(f"Base save {slug_or_path!r} not found as path or save-collection slug")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list-presets", action="store_true", help="Print built-in condition presets and exit")
    parser.add_argument("--from", dest="base_save", default=None, help="Base save slug or .sav path")
    parser.add_argument("--out", type=Path, default=None, help="Output .sav path (must be under build/)")
    parser.add_argument("--register", default=None, help="Also register output save under this slug in build/save-collection")
    parser.add_argument("--tags", default="synthetic,factory", help="Comma-separated tags when using --register")
    parser.add_argument("--description", default="", help="Description when using --register")
    add_condition_args(parser)
    args = parser.parse_args()

    if args.list_presets:
        for name, spec in sorted(PRESETS.items()):
            print(f"  • {name:20s} — {spec['description']}")
        return 0

    if not args.base_save:
        parser.error("--from <slug|path> is required (or pass --list-presets)")

    cond = conditions_from_args(args)
    if not cond:
        parser.error("Provide at least one condition flag or --preset")

    base_path = _resolve_base_save(args.base_save)
    out_bytes, summary = apply_conditions(base_path.read_bytes(), cond)

    if args.out is not None:
        out_path = args.out.resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(out_bytes)
        print(f"Wrote {out_path} ({summary['schema']}, sha256={summary['sha256'][:12]})")

    if args.register:
        import replay_harness
        tmp_path = args.out
        if tmp_path is None:
            tmp_path = ROOT / "build" / "save-collection" / f"{args.register}.sav"
            tmp_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path.write_bytes(out_bytes)
        desc = args.description or f"Factory save from {args.base_save}: {', '.join(summary['applied'][:6])}"
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        variant = REPLAY_TARGET_BY_SIZE[len(out_bytes)]
        replay_harness.cmd_saves_add_programmatic(
            slug=args.register,
            src_path=tmp_path,
            variant=variant,
            tags=tags,
            description=desc,
        )

    for line in summary["applied"]:
        print(f"  + {line}")
    print(f"Sealed: banks={summary['banks_sealed']}, dexext_slots={summary['dexext_slots_resigned']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
