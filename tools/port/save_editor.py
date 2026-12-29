#!/usr/bin/env python3
"""Full-featured BW2 & Boundless Black 2 Save Editor (NDS + 3DS + Web ABI).

Inspects and edits both 512 KiB vanilla BW2 and 1 MiB Boundless Black 2 saves
(plus DeSmuME `.dsv` wrappers), resealing all block CRC16s, footer CRC16s, and
`B2DEX-native-v2` / `B2DEXEXT` SHA-256 digests so outputs boot cleanly on NDS
and New 3DS alike.

Capabilities:
  - Inspect full save state: format, trainer, zone/pos, badges, money, decrypted
    party (species incl. Gen 6-9, level, moves, PP, item, ability, IVs, EVs,
    nature, shiny, HP/stats), bag pockets, and options.
  - Teleport anywhere: `--zone "Aspertia City"` (name, enum, or ID), `--pos X,Y,Z`,
    `--dir up|down|left|right`.
  - Add / replace / edit / remove party Pokémon (`--add-mon`, `--set-mon`,
    `--remove-mon`, `--clear-party`) using human names or IDs, with real Gen 5
    stat calculation, move PP lookup, shiny PID generation, and full `pk5`
    encryption + checksum.
  - Edit bag items across all 5 pockets (`--give-item "Master Ball:10"`,
    `--remove-item "Potion"`, `--give-all-balls`, `--give-healing-kit`,
    `--give-all-tms`).
  - Set badges, money, EventFlags, EventVars, options, and presets.

Usage:
  python3 tools/port/save_editor.py inspect save.sav [--json]
  python3 tools/port/save_editor.py edit in.sav --out out.sav \\
      --zone "Aspertia City" --pos 15.5,0,20.5 \\
      --add-mon "Garchomp:lv=60:moves=Earthquake,Dragon Claw,Swords Dance,Rock Slide:item=Life Orb:nature=Jolly:ivs=31" \\
      --give-item "Master Ball:10" --give-item "Rare Candy:50" --badges 4 --money 250000
  python3 tools/port/save_editor.py lookup species Dragapult
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
import zipfile
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = ROOT / "tools"
PORT_TOOLS_DIR = TOOLS_DIR / "port"
for _p in (str(ROOT), str(TOOLS_DIR), str(PORT_TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import save_converter  # noqa: E402
import save_factory  # noqa: E402
import save_image  # noqa: E402

NATURES: tuple[str, ...] = (
    "Hardy", "Lonely", "Brave", "Adamant", "Naughty",
    "Bold", "Docile", "Relaxed", "Impish", "Lax",
    "Timid", "Hasty", "Serious", "Jolly", "Naive",
    "Modest", "Mild", "Quiet", "Bashful", "Rash",
    "Calm", "Gentle", "Sassy", "Careful", "Quirky",
)

# Nature stat multipliers: (plus_stat_idx, minus_stat_idx) in [Atk=0, Def=1, Spe=2, SpA=3, SpD=4]
NATURE_MODS: tuple[tuple[int, int], ...] = (
    (0, 0), (0, 1), (0, 2), (0, 3), (0, 4),
    (1, 0), (1, 1), (1, 2), (1, 3), (1, 4),
    (2, 0), (2, 1), (2, 2), (2, 3), (2, 4),
    (3, 0), (3, 1), (3, 2), (3, 3), (3, 4),
    (4, 0), (4, 1), (4, 2), (4, 3), (4, 4),
)

COMMON_ZONES: dict[int, str] = {
    427: "Aspertia City",
    435: "Aspertia City Pokémon Center",
    436: "Aspertia City Gym (Lobby)",
    489: "Aspertia City Gym (Cheren)",
    437: "Route 19",
    439: "Floccesy Town",
    446: "Route 20",
    448: "Virbank City",
    455: "Virbank Gym",
    32: "Castelia City",
    488: "Castelia Gym",
    495: "Castelia Sewers",
    490: "Join Avenue",
    62: "Nimbasa City",
    96: "Driftveil City",
    107: "Mistralton City",
    120: "Opelucid City",
    137: "Pokémon League",
    139: "Victory Road",
    465: "Humilau City",
}

DIR_NAMES = {
    "up": 0, "north": 0, "n": 0, "0": 0,
    "down": 1, "south": 1, "s": 1, "1": 1,
    "left": 2, "west": 2, "w": 2, "2": 2,
    "right": 3, "east": 3, "e": 3, "3": 3,
}

# Compact ROM-free dictionary of common Gen 5 / Boundless item IDs (enriched from ROM if present)
COMMON_ITEMS: dict[int, tuple[str, str]] = {
    1: ("Master Ball", "items"),
    2: ("Ultra Ball", "items"),
    3: ("Great Ball", "items"),
    4: ("Poké Ball", "items"),
    5: ("Safari Ball", "items"),
    6: ("Net Ball", "items"),
    7: ("Dive Ball", "items"),
    8: ("Nest Ball", "items"),
    9: ("Repeat Ball", "items"),
    10: ("Timer Ball", "items"),
    11: ("Luxury Ball", "items"),
    12: ("Premier Ball", "items"),
    13: ("Dusk Ball", "items"),
    14: ("Heal Ball", "items"),
    15: ("Quick Ball", "items"),
    16: ("Cherish Ball", "items"),
    17: ("Potion", "medicine"),
    18: ("Antidote", "medicine"),
    19: ("Burn Heal", "medicine"),
    20: ("Ice Heal", "medicine"),
    21: ("Awakening", "medicine"),
    22: ("Parlyz Heal", "medicine"),
    23: ("Full Restore", "medicine"),
    24: ("Max Potion", "medicine"),
    25: ("Hyper Potion", "medicine"),
    26: ("Super Potion", "medicine"),
    27: ("Full Heal", "medicine"),
    28: ("Revive", "medicine"),
    29: ("Max Revive", "medicine"),
    30: ("Fresh Water", "medicine"),
    31: ("Soda Pop", "medicine"),
    32: ("Lemonade", "medicine"),
    33: ("Moomoo Milk", "medicine"),
    38: ("Ether", "medicine"),
    39: ("Max Ether", "medicine"),
    40: ("Elixir", "medicine"),
    41: ("Max Elixir", "medicine"),
    45: ("HP Up", "medicine"),
    46: ("Protein", "medicine"),
    47: ("Iron", "medicine"),
    48: ("Carbos", "medicine"),
    49: ("Calcium", "medicine"),
    50: ("Rare Candy", "medicine"),
    51: ("PP Up", "medicine"),
    52: ("Zinc", "medicine"),
    53: ("PP Max", "medicine"),
    76: ("Super Repel", "items"),
    77: ("Max Repel", "items"),
    78: ("Escape Rope", "items"),
    79: ("Repel", "items"),
    80: ("Sun Stone", "items"),
    81: ("Moon Stone", "items"),
    82: ("Fire Stone", "items"),
    83: ("Thunder Stone", "items"),
    84: ("Water Stone", "items"),
    85: ("Leaf Stone", "items"),
    107: ("Shiny Stone", "items"),
    108: ("Dusk Stone", "items"),
    109: ("Dawn Stone", "items"),
    149: ("Cheri Berry", "berries"),
    150: ("Chesto Berry", "berries"),
    151: ("Pecha Berry", "berries"),
    152: ("Rawst Berry", "berries"),
    153: ("Aspear Berry", "berries"),
    154: ("Leppa Berry", "berries"),
    155: ("Oran Berry", "berries"),
    156: ("Persim Berry", "berries"),
    157: ("Lum Berry", "berries"),
    158: ("Sitrus Berry", "berries"),
    213: ("BrightPowder", "items"),
    214: ("White Herb", "items"),
    215: ("Macho Brace", "items"),
    216: ("Exp. Share", "items"),
    217: ("Quick Claw", "items"),
    218: ("Soothe Bell", "items"),
    219: ("Mental Herb", "items"),
    220: ("Choice Band", "items"),
    221: ("King's Rock", "items"),
    234: ("Leftovers", "items"),
    265: ("Light Clay", "items"),
    268: ("Expert Belt", "items"),
    270: ("Life Orb", "items"),
    271: ("Power Herb", "items"),
    272: ("Toxic Orb", "items"),
    273: ("Flame Orb", "items"),
    275: ("Focus Sash", "items"),
    287: ("Choice Scarf", "items"),
    296: ("Choice Specs", "items"),
    297: ("Choice Specs", "items"),  # alias guard below
    420: ("HM01", "tms"),
    421: ("HM02", "tms"),
    422: ("HM03", "tms"),
    423: ("HM04", "tms"),
    424: ("HM05", "tms"),
    425: ("HM06", "tms"),
    538: ("Eviolite", "items"),
    540: ("Rocky Helmet", "items"),
    541: ("Air Balloon", "items"),
}
# Fix Choice Specs (297 in Gen 5; 296 is Muscle Band)
COMMON_ITEMS[296] = ("Muscle Band", "items")
COMMON_ITEMS[297] = ("Choice Specs", "items")
# Standard TM01..TM92 = 328..419, TM93..TM95 = 618..620
for _tm_i in range(1, 93):
    COMMON_ITEMS[327 + _tm_i] = (f"TM{_tm_i:02d}", "tms")
for _tm_i, _iid in ((93, 618), (94, 619), (95, 620)):
    COMMON_ITEMS[_iid] = (f"TM{_tm_i:02d}", "tms")

# Common Gen 5 ability IDs (enriched from ROM if available)
COMMON_ABILITIES: dict[int, str] = {
    1: "Stench", 2: "Drizzle", 3: "Speed Boost", 5: "Sturdy", 6: "Damp",
    10: "Volt Absorb", 11: "Water Absorb", 14: "Compound Eyes", 18: "Flash Fire",
    22: "Intimidate", 24: "Rough Skin", 26: "Levitate", 28: "Synchronize",
    30: "Natural Cure", 31: "Lightning Rod", 32: "Serene Grace", 33: "Swift Swim",
    34: "Chlorophyll", 36: "Trace", 37: "Huge Power", 45: "Sand Stream",
    46: "Pressure", 47: "Thick Fat", 55: "Hustle", 62: "Guts", 65: "Overgrow",
    66: "Blaze", 67: "Torrent", 68: "Swarm", 69: "Rock Head", 70: "Drought",
    87: "Dry Skin", 94: "Solar Power", 98: "Magic Guard", 101: "Technician",
    104: "Mold Breaker", 107: "Adaptability", 114: "Storm Drain", 121: "Multitype",
    126: "Contrary", 132: "Friend Guard", 136: "Multiscale", 144: "Regenerator",
    153: "Moxie", 156: "Magic Bounce", 158: "Prankster", 159: "Sand Force",
    160: "Iron Barbs", 164: "Teravolt", 163: "Turboblaze",
}


def _norm_key(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower().replace("é", "e"))


class GameDataIndex:
    """ROM-free game ID/name index backed by `data/guide/guide_assets.zip` (+ optional ROM)."""

    def __init__(self, rom_path: Path | None = None) -> None:
        self.species_by_id: dict[int, dict[str, Any]] = {}
        self.species_by_key: dict[str, tuple[int, int]] = {}  # norm -> (species_id, form_idx)
        self.moves_by_id: dict[int, dict[str, Any]] = {}
        self.moves_by_key: dict[str, int] = {}
        self.zones_by_id: dict[int, str] = dict(COMMON_ZONES)
        self.zones_by_key: dict[str, int] = {}
        self.items_by_id: dict[int, tuple[str, str]] = dict(COMMON_ITEMS)
        self.items_by_key: dict[str, tuple[int, str]] = {}
        self.abilities_by_id: dict[int, str] = dict(COMMON_ABILITIES)
        self.abilities_by_key: dict[str, int] = {}

        self._load_guide_assets()
        if rom_path is not None and rom_path.is_file():
            self._enrich_from_rom(rom_path)
        self._rebuild_reverse_maps()

    def _load_guide_assets(self) -> None:
        zip_path = ROOT / "data" / "guide" / "guide_assets.zip"
        if not zip_path.is_file():
            return
        with zipfile.ZipFile(zip_path) as zf:
            names = zf.namelist()
            dex_name = next((n for n in names if n.startswith("public/data/dex_idx.")), None)
            core_name = next((n for n in names if n.startswith("public/data/core.")), None)
            if dex_name:
                dex = json.loads(zf.read(dex_name))
                for entry in dex:
                    sp_id = int(entry["i"])
                    # Parse form suffix from `s` like "3_f1" -> base_sp=3, form=1
                    s_tag = str(entry.get("s", f"{sp_id}_f0"))
                    m = re.match(r"^(\d+)_f(\d+)$", s_tag)
                    base_sp = int(m.group(1)) if m else sp_id
                    form_idx = int(m.group(2)) if m else 0
                    rec = {
                        "id": sp_id,
                        "base_species": base_sp,
                        "form": form_idx,
                        "name": entry["n"],
                        "stats": entry.get("st", [70, 70, 70, 70, 70, 70, 420])[:6],
                        "abilities": [a for a in entry.get("ab", []) if a],
                    }
                    self.species_by_id[sp_id] = rec
                    nk = _norm_key(entry["n"])
                    if nk and nk not in self.species_by_key:
                        self.species_by_key[nk] = (base_sp, form_idx)
                    # Also index base species by its own ID if form == 0
                    if form_idx == 0 and base_sp not in self.species_by_id:
                        self.species_by_id[base_sp] = rec

            if core_name:
                core = json.loads(zf.read(core_name))
                for mid_s, mv in core.get("MOVES", {}).items():
                    mid = int(mid_s)
                    self.moves_by_id[mid] = {
                        "id": mid,
                        "name": mv[0],
                        "power": int(mv[3]) if len(mv) > 3 else 0,
                        "pp": int(mv[5]) if len(mv) > 5 else 20,
                    }
                    nk = _norm_key(mv[0])
                    if nk and nk not in self.moves_by_key:
                        self.moves_by_key[nk] = mid

                for zid_s, zmeta in core.get("MAPS_META", {}).items():
                    zid = int(zid_s)
                    title = str(zmeta.get("t", f"Zone {zid}"))
                    self.zones_by_id[zid] = title
                    nk = _norm_key(title)
                    if nk and nk not in self.zones_by_key:
                        self.zones_by_key[nk] = zid

    def _enrich_from_rom(self, rom_path: Path) -> None:
        try:
            import ndspy.narc
            import ndspy.rom
            from tools.unwritten.base_lib import decode_gen5_text

            rom = ndspy.rom.NintendoDSRom.fromFile(rom_path)
            n002 = ndspy.narc.NARC(rom.getFileByName("a/0/0/2"))
            item_names = decode_gen5_text(bytes(n002.files[64]))
            ability_names = decode_gen5_text(bytes(n002.files[374]))
            for iid, name in enumerate(item_names):
                if iid > 0 and name and name != "?????":
                    pocket = self.items_by_id.get(iid, ("", save_factory._guess_pocket(iid)))[1]
                    self.items_by_id[iid] = (name, pocket)
            for aid, name in enumerate(ability_names):
                if aid > 0 and name and name != "?????":
                    self.abilities_by_id[aid] = name
        except Exception:
            pass

    def _rebuild_reverse_maps(self) -> None:
        self.items_by_key.clear()
        for iid, (name, pocket) in sorted(self.items_by_id.items()):
            nk = _norm_key(name)
            if nk and nk not in self.items_by_key:
                self.items_by_key[nk] = (iid, pocket)
        self.abilities_by_key.clear()
        for aid, name in sorted(self.abilities_by_id.items()):
            nk = _norm_key(name)
            if nk and nk not in self.abilities_by_key:
                self.abilities_by_key[nk] = aid
        for zid, name in sorted(self.zones_by_id.items()):
            nk = _norm_key(name)
            if nk and nk not in self.zones_by_key:
                self.zones_by_key[nk] = zid

    def resolve_species(self, spec: str | int) -> tuple[int, int]:
        if isinstance(spec, int) or (isinstance(spec, str) and re.fullmatch(r"(?:0x)?[0-9a-fA-F]+", spec) and spec.isdigit()):
            return int(spec), 0
        s = str(spec).strip()
        if s.lower().startswith("0x"):
            return int(s, 16), 0
        nk = _norm_key(s)
        if nk in self.species_by_key:
            return self.species_by_key[nk]
        # Substring fallback
        matches = [v for k, v in self.species_by_key.items() if nk in k]
        if len(matches) == 1:
            return matches[0]
        raise ValueError(f"Unknown species {spec!r}")

    def resolve_move(self, spec: str | int) -> int:
        if isinstance(spec, int) or (isinstance(spec, str) and spec.strip().isdigit()):
            return int(spec)
        s = str(spec).strip()
        if s.lower().startswith("0x"):
            return int(s, 16)
        nk = _norm_key(s)
        if nk in self.moves_by_key:
            return self.moves_by_key[nk]
        raise ValueError(f"Unknown move {spec!r}")

    def resolve_item(self, spec: str | int) -> tuple[int, str]:
        if isinstance(spec, int) or (isinstance(spec, str) and spec.strip().isdigit()):
            iid = int(spec)
            pocket = self.items_by_id[iid][1] if iid in self.items_by_id else save_factory._guess_pocket(iid)
            return iid, pocket
        s = str(spec).strip()
        if s.lower().startswith("0x"):
            iid = int(s, 16)
            return iid, save_factory._guess_pocket(iid)
        nk = _norm_key(s)
        if nk in self.items_by_key:
            return self.items_by_key[nk]
        raise ValueError(f"Unknown item {spec!r}")

    def resolve_ability(self, spec: str | int) -> int:
        if isinstance(spec, int) or (isinstance(spec, str) and spec.strip().isdigit()):
            return int(spec)
        s = str(spec).strip()
        if s.lower().startswith("0x"):
            return int(s, 16)
        nk = _norm_key(s)
        if nk in self.abilities_by_key:
            return self.abilities_by_key[nk]
        raise ValueError(f"Unknown ability {spec!r}")

    def resolve_nature(self, spec: str | int) -> int:
        if isinstance(spec, int) or (isinstance(spec, str) and spec.strip().isdigit()):
            return int(spec) % 25
        nk = _norm_key(str(spec))
        for idx, name in enumerate(NATURES):
            if _norm_key(name) == nk:
                return idx
        raise ValueError(f"Unknown nature {spec!r}")

    def resolve_zone(self, spec: str | int) -> tuple[int, int]:
        if isinstance(spec, int) or (isinstance(spec, str) and spec.strip().isdigit()):
            return int(spec), -1
        s = str(spec).strip()
        nk = _norm_key(s)
        if nk in self.zones_by_key:
            return self.zones_by_key[nk], -1
        # Fall back to save_factory's upstream ZONE_* resolver
        for cand in (s, "ZONE_" + re.sub(r"[^A-Z0-9]+", "_", s.upper()).strip("_")):
            try:
                return save_factory._resolve_zone_and_gimmick(cand)
            except Exception:
                pass
        # Substring fallback against MAPS_META
        cands = [(zid, name) for zid, name in self.zones_by_id.items() if nk in _norm_key(name)]
        if len(cands) == 1:
            return cands[0][0], -1
        if cands:
            sample = ", ".join(f"{z}={n}" for z, n in cands[:5])
            raise ValueError(f"Ambiguous zone {spec!r}; matches: {sample}")
        raise ValueError(f"Unknown zone {spec!r}")


@lru_cache(maxsize=2)
def get_index(rom_path_str: str | None = None) -> GameDataIndex:
    rp = Path(rom_path_str) if rom_path_str else None
    if rp is None:
        cand = ROOT / "build" / "nds" / "unwritten_base.nds"
        if cand.is_file():
            rp = cand
    return GameDataIndex(rp)


# ---------------------------------------------------------------------------
# Gen 5 String Encoding / Decoding & Stat Calculation
# ---------------------------------------------------------------------------

def decode_gen5_str(raw: bytes) -> str:
    chars: list[str] = []
    for i in range(0, len(raw) - 1, 2):
        code = struct.unpack_from("<H", raw, i)[0]
        if code in (0x0000, 0xFFFF):
            break
        if code == 0x246D:
            chars.append("♂")
        elif code == 0x246E:
            chars.append("♀")
        elif 0x20 <= code <= 0x7E or 0xA0 <= code <= 0x24F:
            chars.append(chr(code))
        else:
            chars.append("?")
    return "".join(chars)


def encode_gen5_str(text: str, byte_len: int) -> bytes:
    max_chars = (byte_len // 2) - 1
    out = bytearray(byte_len)
    trimmed = text[:max_chars]
    for i, ch in enumerate(trimmed):
        code = 0x246D if ch == "♂" else 0x246E if ch == "♀" else ord(ch)
        struct.pack_into("<H", out, i * 2, code & 0xFFFF)
    # 0xFFFF terminator, remaining 0xFFFF (Gen 5 padding convention)
    for i in range(len(trimmed), byte_len // 2):
        struct.pack_into("<H", out, i * 2, 0xFFFF)
    return bytes(out)


def calc_gen5_stats(
    base_stats: list[int] | tuple[int, ...],
    level: int,
    ivs: list[int],
    evs: list[int],
    nature: int,
    *,
    is_shedinja: bool = False,
) -> tuple[int, int, int, int, int, int]:
    """Compute Gen 5 [HP, Atk, Def, Spe, SpA, SpD] stats.

    Note: `dex_idx.json` stores `st = [HP, Atk, Def, SpA, SpD, Spe]`, whereas
    Gen 5 `pk5` battle stats are ordered `[HP, Atk, Def, Spe, SpA, SpD]`.
    `base_stats` passed here uses `[HP, Atk, Def, Spe, SpA, SpD]` order.
    """
    lvl = max(1, min(100, level))
    if is_shedinja:
        hp = 1
    else:
        hp = ((2 * base_stats[0] + ivs[0] + (evs[0] // 4)) * lvl) // 100 + lvl + 10

    plus_i, minus_i = NATURE_MODS[nature % 25]
    others: list[int] = []
    for idx in range(5):
        s = ((2 * base_stats[idx + 1] + ivs[idx + 1] + (evs[idx + 1] // 4)) * lvl) // 100 + 5
        if plus_i != minus_i:
            if idx == plus_i:
                s = (s * 110) // 100
            elif idx == minus_i:
                s = (s * 90) // 100
        others.append(max(1, s))
    return (hp, others[0], others[1], others[2], others[3], others[4])


def _dex_stats_to_pk5_order(st: list[int]) -> list[int]:
    """Convert `[HP, Atk, Def, SpA, SpD, Spe]` -> `[HP, Atk, Def, Spe, SpA, SpD]`."""
    return [st[0], st[1], st[2], st[5], st[3], st[4]]


def build_pk5(
    species: int,
    level: int = 50,
    *,
    moves: list[int] | None = None,
    ability: int | None = None,
    item: int = 0,
    nature: int = 0,
    ivs: int | list[int] = 31,
    evs: list[int] | None = None,
    form: int = 0,
    shiny: bool = False,
    nickname: str | None = None,
    ot_name: str = "HILBERT",
    tid: int = 12345,
    sid: int = 54321,
    ball: int = 4,
    friendship: int = 255,
    hp: int | None = None,
    status: str = "none",
    hidden_ability: bool = False,
    index: GameDataIndex | None = None,
) -> bytes:
    """Synthesize a valid, encrypted 220-byte Gen 5 `PartyPkm` struct."""
    idx = index or get_index()
    lvl = max(1, min(100, int(level)))
    iv_list = [int(ivs)] * 6 if isinstance(ivs, int) else [max(0, min(31, int(x))) for x in ivs[:6]]
    iv_list += [31] * (6 - len(iv_list))
    ev_list = [max(0, min(252, int(x))) for x in (evs or [0, 0, 0, 0, 0, 0])[:6]]
    ev_list += [0] * (6 - len(ev_list))

    # Deterministic PID matching shiny request
    low = (species * 2654435761 ^ (lvl << 8) ^ (form << 3) ^ 0x5A3C) & 0xFFFF
    if shiny:
        high = (tid ^ sid ^ low) & 0xFFFF
    else:
        high = ((tid ^ sid ^ low) ^ 0x1000) & 0xFFFF
    pid = (high << 16) | low

    sp_rec = idx.species_by_id.get(species)
    base_pk5 = _dex_stats_to_pk5_order(sp_rec["stats"]) if sp_rec else [80, 80, 80, 80, 80, 80]

    # Resolve default ability if omitted
    ab_id = ability
    if ab_id is None:
        if sp_rec and sp_rec["abilities"]:
            try:
                ab_id = idx.resolve_ability(sp_rec["abilities"][0])
            except ValueError:
                ab_id = 1
        else:
            ab_id = 1

    move_ids = [int(m) for m in (moves or [33])[:4]]  # default Tackle (33)
    while len(move_ids) < 4:
        move_ids.append(0)

    blk_a = bytearray(32)
    struct.pack_into("<H", blk_a, 0x00, species & 0xFFFF)
    struct.pack_into("<H", blk_a, 0x02, item & 0xFFFF)
    struct.pack_into("<H", blk_a, 0x04, tid & 0xFFFF)
    struct.pack_into("<H", blk_a, 0x06, sid & 0xFFFF)
    struct.pack_into("<I", blk_a, 0x08, min(1640000, lvl ** 3))
    blk_a[0x0C] = friendship & 0xFF
    blk_a[0x0D] = ab_id & 0xFF
    blk_a[0x0F] = 0x02  # English language
    for i, ev in enumerate(ev_list):
        blk_a[0x10 + i] = ev

    blk_b = bytearray(32)
    for i, mid in enumerate(move_ids):
        struct.pack_into("<H", blk_b, i * 2, mid & 0xFFFF)
        mv_rec = idx.moves_by_id.get(mid)
        pp = mv_rec["pp"] if mv_rec else (20 if mid else 0)
        blk_b[0x08 + i] = pp & 0xFF
        blk_b[0x0C + i] = 0
    iv32 = 0
    for i, iv in enumerate(iv_list):
        iv32 |= (iv & 0x1F) << (i * 5)
    if nickname is not None:
        iv32 |= 1 << 31  # is_nicknamed flag
    struct.pack_into("<I", blk_b, 0x10, iv32)
    blk_b[0x18] = ((form & 0x1F) << 3)
    blk_b[0x19] = nature % 25
    blk_b[0x1A] = 0x01 if hidden_ability else 0x00

    blk_c = bytearray(32)
    disp_name = nickname if nickname is not None else (sp_rec["name"] if sp_rec else f"PKM{species}")
    blk_c[0x00:0x16] = encode_gen5_str(disp_name, 0x16)
    blk_c[0x17] = 23  # Black 2 origin game ID

    blk_d = bytearray(32)
    blk_d[0x00:0x10] = encode_gen5_str(ot_name, 0x10)
    blk_d[0x10:0x13] = bytes([26, 1, 1])  # met date
    struct.pack_into("<H", blk_d, 0x18, 117)  # Aspertia City met location
    blk_d[0x1B] = ball & 0xFF
    blk_d[0x1C] = lvl & 0x7F  # met level

    mon = bytearray(220)
    struct.pack_into("<I", mon, 0x00, pid)
    save_factory._pk5_encrypt_blocks(mon, 0, pid, {"A": blk_a, "B": blk_b, "C": blk_c, "D": blk_d})

    # Battle stats section (0x88..0xDC, encrypted with PID)
    max_hp, atk, dfn, spe, spa, spd = calc_gen5_stats(
        base_pk5, lvl, iv_list, ev_list, nature, is_shedinja=(species == 292)
    )
    cur_hp = max_hp if hp is None else max(0, min(max_hp, int(hp)))
    st_l = status.lower()
    if st_l not in save_factory.STATUS_CODES:
        raise ValueError(f"Unknown status {status!r}")
    mon[0x88] = save_factory.STATUS_CODES[st_l]
    mon[0x8C] = lvl
    struct.pack_into("<HHHHHHH", mon, 0x8E, cur_hp, max_hp, atk, dfn, spe, spa, spd)
    save_factory._pk5_crypt_range(mon, 0x88, 0x54, pid)
    return bytes(mon)


def decode_pk5(raw_mon: bytes, slot: int, index: GameDataIndex | None = None) -> dict[str, Any]:
    """Decrypt a 220-byte Gen 5 `PartyPkm` into a readable dictionary."""
    idx = index or get_index()
    buf = bytearray(raw_mon)
    pid, blocks = save_factory._pk5_decrypt_blocks(buf, 0)
    blk_a, blk_b, blk_c, blk_d = blocks["A"], blocks["B"], blocks["C"], blocks["D"]

    species = struct.unpack_from("<H", blk_a, 0x00)[0]
    item = struct.unpack_from("<H", blk_a, 0x02)[0]
    tid, sid = struct.unpack_from("<HH", blk_a, 0x04)
    exp = struct.unpack_from("<I", blk_a, 0x08)[0]
    friendship = blk_a[0x0C]
    ability = blk_a[0x0D]
    evs = [blk_a[0x10 + i] for i in range(6)]

    moves = [struct.unpack_from("<H", blk_b, i * 2)[0] for i in range(4)]
    pps = [blk_b[0x08 + i] for i in range(4)]
    iv32 = struct.unpack_from("<I", blk_b, 0x10)[0]
    ivs = [(iv32 >> (i * 5)) & 0x1F for i in range(6)]
    is_egg = bool((iv32 >> 30) & 1)
    form = (blk_b[0x18] >> 3) & 0x1F
    nature = blk_b[0x19] % 25
    hidden_ability = bool(blk_b[0x1A] & 1)

    nickname = decode_gen5_str(bytes(blk_c[0x00:0x16]))
    ot_name = decode_gen5_str(bytes(blk_d[0x00:0x10]))
    ball = blk_d[0x1B]

    save_factory._pk5_crypt_range(buf, 0x88, 0x54, pid)
    status = buf[0x88]
    level = buf[0x8C]
    cur_hp, max_hp, atk, dfn, spe, spa, spd = struct.unpack_from("<HHHHHHH", buf, 0x8E)

    shiny = ((tid ^ sid ^ (pid >> 16) ^ (pid & 0xFFFF)) & 0xFFFF) < 8
    sp_name = idx.species_by_id[species]["name"] if species in idx.species_by_id else f"Species#{species}"
    move_names = [
        idx.moves_by_id[m]["name"] if m in idx.moves_by_id else (f"Move#{m}" if m else "-")
        for m in moves
    ]
    item_name = idx.items_by_id[item][0] if item in idx.items_by_id else (f"Item#{item}" if item else "")
    ab_name = idx.abilities_by_id.get(ability, f"Ability#{ability}")

    return {
        "slot": slot,
        "species": species,
        "species_name": sp_name,
        "form": form,
        "nickname": nickname,
        "ot_name": ot_name,
        "level": level,
        "exp": exp,
        "shiny": shiny,
        "egg": is_egg,
        "item": item,
        "item_name": item_name,
        "ability": ability,
        "ability_name": ab_name,
        "hidden_ability": hidden_ability,
        "nature": nature,
        "nature_name": NATURES[nature],
        "friendship": friendship,
        "ball": ball,
        "hp": cur_hp,
        "max_hp": max_hp,
        "status": status,
        "stats": {"atk": atk, "def": dfn, "spe": spe, "spa": spa, "spd": spd},
        "ivs": ivs,
        "evs": evs,
        "moves": [m for m in moves if m],
        "move_names": [n for m, n in zip(moves, move_names) if m],
        "pp": [p for m, p in zip(moves, pps) if m],
    }


def _active_bank_and_blocks(raw: bytes) -> tuple[bool, int, list[tuple[int, int]]]:
    ver = save_converter.verify_save(raw)
    if ver["inner_schema"] == "boundless-1m":
        base = ver["active_bank"]
        if base is None:
            raise ValueError("No valid Boundless 1 MiB bank found")
        return True, base, save_factory.BB2_BLOCKS
    if ver["inner_schema"] == "vanilla-512k":
        base = ver["active_bank"]
        if base is None:
            raise ValueError("No valid Vanilla 512 KiB bank found")
        return False, base, save_image.BLOCKS
    raise ValueError(f"Cannot inspect save of schema {ver['inner_schema']!r}")


def inspect_save(data: bytes, *, rom_path: Path | None = None) -> dict[str, Any]:
    """Decode trainer, location, badges, money, party, and bag from any supported save."""
    idx = get_index(str(rom_path) if rom_path else None)
    ver = save_converter.verify_save(data)
    raw, _ = save_converter.strip_dsv_footer(data)
    if ver["inner_schema"] in ("blank-512k", "blank-1m", "unknown") or ver["active_bank"] is None:
        return {"verification": ver, "blank_or_invalid": True}

    is_bb2, base, blocks = _active_bank_and_blocks(raw)

    # Trainer block (27)
    tr_off = base + blocks[save_factory.BLK_TRAINER][0]
    trainer_name = decode_gen5_str(raw[tr_off + 0x04 : tr_off + 0x14])
    tid, sid = struct.unpack_from("<HH", raw, tr_off + 0x14)

    # Player location block (28, +0x80)
    loc_off = base + blocks[save_factory.BLK_PLAYER][0] + 0x80
    zone_id = struct.unpack_from("<H", raw, loc_off)[0]
    fx, fy, fz = struct.unpack_from("<iii", raw, loc_off + 4)
    direction = struct.unpack_from("<H", raw, loc_off + 0x1E)[0]

    # Money & badges (52)
    m_off = base + blocks[save_factory.BLK_MISC_MONEY][0]
    money = struct.unpack_from("<I", raw, m_off)[0]
    badge_mask = raw[m_off + 4]

    # Party (26)
    party_off = base + blocks[save_factory.BLK_PARTY][0]
    pcount = min(6, raw[party_off + 4])
    party = [
        decode_pk5(raw[party_off + 8 + s * 220 : party_off + 8 + (s + 1) * 220], s, idx)
        for s in range(pcount)
    ]

    # Bag (25)
    bag_off = base + blocks[save_factory.BLK_BAG][0]
    bag: dict[str, list[dict[str, Any]]] = {}
    for pocket, (p_off, p_cap) in save_factory.BAG_POCKETS.items():
        entries: list[dict[str, Any]] = []
        for i in range(p_cap):
            iid, qty = struct.unpack_from("<HH", raw, bag_off + p_off + i * 4)
            if iid:
                name = idx.items_by_id[iid][0] if iid in idx.items_by_id else f"Item#{iid}"
                entries.append({"id": iid, "name": name, "qty": qty})
        bag[pocket] = entries

    return {
        "verification": ver,
        "schema": "boundless-1m" if is_bb2 else "bw2-vanilla-512k",
        "trainer": {"name": trainer_name, "tid": tid, "sid": sid},
        "location": {
            "zone_id": zone_id,
            "zone_name": idx.zones_by_id.get(zone_id, f"Zone#{zone_id}"),
            "pos": [round(fx / 65536.0, 2), round(fy / 65536.0, 2), round(fz / 65536.0, 2)],
            "dir": direction,
        },
        "money": money,
        "badge_mask": badge_mask,
        "badges": bin(badge_mask).count("1"),
        "party_count": pcount,
        "party": party,
        "bag": bag,
    }


def parse_mon_spec(spec: str, idx: GameDataIndex) -> dict[str, Any]:
    """Parse `'Garchomp:lv=60:moves=Earthquake,Dragon Claw:item=Life Orb:nature=Jolly:ivs=31:shiny=1'`."""
    parts = [p.strip() for p in spec.split(":") if p.strip()]
    if not parts:
        raise ValueError("Empty mon spec")

    out: dict[str, Any] = {}
    start_i = 0
    if "=" not in parts[0]:
        sp_id, form_idx = idx.resolve_species(parts[0])
        out["species"] = sp_id
        if form_idx:
            out["form"] = form_idx
        start_i = 1

    for kv in parts[start_i:]:
        if "=" not in kv:
            raise ValueError(f"Expected key=value in mon spec, got {kv!r}")
        k, v = kv.split("=", 1)
        k = k.strip().lower()
        v = v.strip()
        if k in ("species", "mon"):
            sp_id, form_idx = idx.resolve_species(v)
            out["species"] = sp_id
            if form_idx and "form" not in out:
                out["form"] = form_idx
        elif k in ("lv", "level"):
            out["level"] = max(1, min(100, int(v, 0)))
        elif k == "moves":
            out["moves"] = [idx.resolve_move(m.strip()) for m in v.split(",") if m.strip()]
        elif k == "item":
            out["item"] = 0 if v.lower() in ("none", "0", "") else idx.resolve_item(v)[0]
        elif k == "ability":
            out["ability"] = idx.resolve_ability(v)
        elif k == "nature":
            out["nature"] = idx.resolve_nature(v)
        elif k == "ivs":
            out["ivs"] = int(v, 0) if "," not in v else [int(x.strip(), 0) for x in v.split(",")]
        elif k == "evs":
            out["evs"] = [int(x.strip(), 0) for x in v.split(",")]
        elif k == "form":
            out["form"] = int(v, 0)
        elif k == "shiny":
            out["shiny"] = v.lower() in ("1", "true", "yes", "on")
        elif k in ("ha", "hidden_ability"):
            out["hidden_ability"] = v.lower() in ("1", "true", "yes", "on")
        elif k in ("nick", "nickname"):
            out["nickname"] = v
        elif k == "ball":
            out["ball"] = idx.resolve_item(v)[0]
        elif k == "friendship":
            out["friendship"] = max(0, min(255, int(v, 0)))
        elif k == "hp":
            out["hp"] = int(v, 0)
        elif k == "status":
            out["status"] = v.lower()
        else:
            raise ValueError(f"Unknown mon spec key {k!r}")
    return out


def parse_give_item_spec(spec: str, idx: GameDataIndex) -> tuple[str, int, int]:
    """Parse `'Master Ball:10'`, `'items:Master Ball:10'`, or `'1:10'`."""
    parts = [p.strip() for p in spec.split(":")]
    if len(parts) == 1:
        iid, pocket = idx.resolve_item(parts[0])
        return pocket, iid, 1
    if len(parts) == 2:
        iid, pocket = idx.resolve_item(parts[0])
        return pocket, iid, int(parts[1], 0)
    if len(parts) == 3:
        pocket = parts[0].lower()
        if pocket not in save_factory.BAG_POCKETS:
            raise ValueError(f"Unknown bag pocket {pocket!r}")
        iid, _ = idx.resolve_item(parts[1])
        return pocket, iid, int(parts[2], 0)
    raise ValueError(f"Invalid item spec {spec!r}")


def edit_save(
    data: bytes,
    *,
    zone: str | int | None = None,
    pos: tuple[float, float, float] | None = None,
    direction: int | None = None,
    clear_party: bool = False,
    remove_slots: list[int] | None = None,
    add_mons: list[dict[str, Any]] | None = None,
    set_mons: dict[int, dict[str, Any]] | None = None,
    give_items: list[tuple[str, int, int]] | None = None,
    give_all_balls: int | None = None,
    give_healing_kit: bool = False,
    give_all_tms: bool = False,
    factory_conditions: dict[str, Any] | None = None,
    target_format: str | None = None,
    rom_path: Path | None = None,
) -> tuple[bytes, dict[str, Any]]:
    """Apply rich edits to a BW2/Boundless save and return `(sealed_bytes, summary)`."""
    idx = get_index(str(rom_path) if rom_path else None)
    raw, was_dsv = save_converter.strip_dsv_footer(data)
    if len(raw) not in (save_factory.SAVE_SIZE_VANILLA, save_factory.SAVE_SIZE_BOUNDLESS):
        raise ValueError(f"Unsupported save size {len(raw)}")

    is_bb2 = len(raw) == save_factory.SAVE_SIZE_BOUNDLESS
    banks = (
        (save_factory.BB2_MAIN_OFFSET, save_factory.BB2_BACKUP_OFFSET)
        if is_bb2
        else (0, save_image.COPY_BYTES)
    )
    blocks = save_factory.BB2_BLOCKS if is_bb2 else save_image.BLOCKS

    buf = bytearray(raw)
    valid_banks: list[int] = []
    for base in banks:
        if is_bb2:
            _, tsz, mag = struct.unpack_from("<III", buf, base + save_factory.BB2_FOOTER_OFFSET)
            if tsz == save_factory.BB2_TOTAL_SIZE and mag == save_factory.BB2_MAGIC:
                valid_banks.append(base)
        else:
            _, tsz, mag = struct.unpack_from("<III", buf, base + save_image.SAVE_BYTES - 16)
            if tsz == save_image.SAVE_BYTES and mag == save_image.MAGIC:
                valid_banks.append(base)
    if not valid_banks:
        raise ValueError("Source save has no valid bank")

    # Resolve trainer metadata from first valid bank so synthesized mons match OT/TID/SID
    tr0 = valid_banks[0] + blocks[save_factory.BLK_TRAINER][0]
    ot_name = decode_gen5_str(bytes(buf[tr0 + 0x04 : tr0 + 0x14])) or "HILBERT"
    tid, sid = struct.unpack_from("<HH", buf, tr0 + 0x14)

    modified_blocks: set[int] = set()
    notes: list[str] = []

    zone_gimmick: tuple[int, int] | None = None
    if zone is not None:
        zone_gimmick = idx.resolve_zone(zone)

    # Assemble complete bag item edits
    all_items: list[tuple[str, int, int]] = list(give_items or [])
    if give_all_balls is not None:
        qty = max(1, min(999, int(give_all_balls)))
        for bid in range(1, 17):
            all_items.append(("items", bid, qty))
    if give_healing_kit:
        for iid, qty in ((23, 50), (24, 50), (27, 50), (29, 30), (41, 20), (50, 50), (77, 50)):
            pocket = save_factory._guess_pocket(iid)
            all_items.append((pocket, iid, qty))
    if give_all_tms:
        for iid in list(range(328, 420)) + [618, 619, 620]:
            all_items.append(("tms", iid, 1))

    for b_idx, base in enumerate(valid_banks):
        rec = b_idx == 0

        # 1. Location (zone, 3D pos X,Y,Z, facing dir)
        if zone_gimmick is not None or pos is not None or direction is not None:
            loc_off = base + blocks[save_factory.BLK_PLAYER][0] + 0x80
            if zone_gimmick is not None:
                zid, gid = zone_gimmick
                struct.pack_into("<H", buf, loc_off, zid)
                gim_off = base + blocks[save_factory.BLK_GIMMICK][0]
                struct.pack_into("<i", buf, gim_off, gid)
                buf[gim_off + 4 : gim_off + 0x84] = bytes(0x80)
                modified_blocks.add(save_factory.BLK_GIMMICK)
                if rec:
                    notes.append(f"zone={zid} ({idx.zones_by_id.get(zid, 'unknown')})")
            if pos is not None:
                fx = int(round(pos[0] * 65536))
                fy = int(round(pos[1] * 65536))
                fz = int(round(pos[2] * 65536))
                struct.pack_into("<iii", buf, loc_off + 4, fx, fy, fz)
                buf[loc_off + 16 : loc_off + 28] = bytes(12)
                if rec:
                    notes.append(f"pos=({pos[0]:.2f}, {pos[1]:.2f}, {pos[2]:.2f})")
            if direction is not None:
                struct.pack_into("<H", buf, loc_off + 0x1E, direction & 0xFFFF)
                if rec:
                    notes.append(f"dir={direction}")
            modified_blocks.add(save_factory.BLK_PLAYER)

        # 2. Party structural & rich edits (Block 26)
        if clear_party or remove_slots or add_mons or set_mons:
            party_off = base + blocks[save_factory.BLK_PARTY][0]
            count = min(6, buf[party_off + 4])
            raw_slots: list[bytes] = [
                bytes(buf[party_off + 8 + s * 220 : party_off + 8 + (s + 1) * 220])
                for s in range(count)
            ]

            if clear_party:
                raw_slots = []
                if rec:
                    notes.append("cleared party")

            if remove_slots:
                rm = set(remove_slots)
                raw_slots = [m for i, m in enumerate(raw_slots) if i not in rm]
                if rec:
                    notes.append(f"removed party slot(s) {sorted(rm)}")

            if set_mons:
                for slot_i, spec in sorted(set_mons.items()):
                    if not (0 <= slot_i < len(raw_slots)):
                        raise IndexError(f"Party slot {slot_i} out of range (party has {len(raw_slots)} mon(s))")
                    cur = decode_pk5(raw_slots[slot_i], slot_i, idx)
                    merged_args = {
                        "species": spec.get("species", cur["species"]),
                        "level": spec.get("level", cur["level"]),
                        "moves": spec.get("moves", cur["moves"] or [33]),
                        "ability": spec.get("ability", cur["ability"]),
                        "item": spec.get("item", cur["item"]),
                        "nature": spec.get("nature", cur["nature"]),
                        "ivs": spec.get("ivs", cur["ivs"]),
                        "evs": spec.get("evs", cur["evs"]),
                        "form": spec.get("form", cur["form"]),
                        "shiny": spec.get("shiny", cur["shiny"]),
                        "nickname": spec.get("nickname", cur["nickname"]),
                        "ot_name": cur["ot_name"] or ot_name,
                        "tid": tid,
                        "sid": sid,
                        "ball": spec.get("ball", cur["ball"] or 4),
                        "friendship": spec.get("friendship", cur["friendship"]),
                        "hp": spec.get("hp"),
                        "status": spec.get("status", "none"),
                        "hidden_ability": spec.get("hidden_ability", cur["hidden_ability"]),
                        "index": idx,
                    }
                    raw_slots[slot_i] = build_pk5(**merged_args)
                    if rec:
                        sp_n = idx.species_by_id.get(merged_args["species"], {}).get("name", f"#{merged_args['species']}")
                        notes.append(f"set party[{slot_i}]={sp_n} Lv.{merged_args['level']}")

            if add_mons:
                for spec in add_mons:
                    if len(raw_slots) >= 6:
                        raise ValueError("Cannot add Pokémon: party is already full (6/6)")
                    if "species" not in spec:
                        raise ValueError("add_mon spec requires a species")
                    mon_bytes = build_pk5(
                        species=spec["species"],
                        level=spec.get("level", 50),
                        moves=spec.get("moves"),
                        ability=spec.get("ability"),
                        item=spec.get("item", 0),
                        nature=spec.get("nature", 0),
                        ivs=spec.get("ivs", 31),
                        evs=spec.get("evs"),
                        form=spec.get("form", 0),
                        shiny=spec.get("shiny", False),
                        nickname=spec.get("nickname"),
                        ot_name=ot_name,
                        tid=tid,
                        sid=sid,
                        ball=spec.get("ball", 4),
                        friendship=spec.get("friendship", 255),
                        hp=spec.get("hp"),
                        status=spec.get("status", "none"),
                        hidden_ability=spec.get("hidden_ability", False),
                        index=idx,
                    )
                    raw_slots.append(mon_bytes)
                    if rec:
                        sp_n = idx.species_by_id.get(spec["species"], {}).get("name", f"#{spec['species']}")
                        notes.append(f"added party[{len(raw_slots)-1}]={sp_n} Lv.{spec.get('level', 50)}")

            # Write back compacted party + zero trailing unused slots
            buf[party_off + 4] = len(raw_slots)
            for s in range(6):
                dst = party_off + 8 + s * 220
                if s < len(raw_slots):
                    buf[dst : dst + 220] = raw_slots[s]
                else:
                    buf[dst : dst + 220] = bytes(220)
            modified_blocks.add(save_factory.BLK_PARTY)

        # 3. Bag items (Block 25)
        if all_items:
            bag_off = base + blocks[save_factory.BLK_BAG][0]
            for pocket, iid, qty in all_items:
                save_factory._set_bag_item(buf, bag_off, pocket, iid, qty)
                if rec:
                    iname = idx.items_by_id[iid][0] if iid in idx.items_by_id else f"Item#{iid}"
                    notes.append(f"bag[{pocket}]: {iname} ({iid}) x{qty}")
            modified_blocks.add(save_factory.BLK_BAG)

    # Reseal after direct edits
    if is_bb2:
        seal_info = save_factory._reseal_boundless_1m(buf)
    else:
        save_factory._reseal_vanilla_512k(buf, modified_blocks)
        seal_info = {"banks_sealed": len(valid_banks), "dexext_slots_resigned": 0}

    out_raw = bytes(buf)

    # Apply any additional save_factory conditions (badges, money, flags, vars, options, presets)
    if factory_conditions:
        out_raw, f_sum = save_factory.apply_conditions(out_raw, factory_conditions)
        notes.extend(f_sum.get("applied", []))
        seal_info = {
            "banks_sealed": f_sum["banks_sealed"],
            "dexext_slots_resigned": f_sum["dexext_slots_resigned"],
        }

    # Optional format conversion (or preserve .dsv wrapper)
    if target_format:
        out_bytes, conv_rep = save_converter.convert_save(out_raw, target_format)
        notes.extend(conv_rep["notes"])
    elif was_dsv:
        out_bytes = out_raw + save_converter.build_dsv_footer(len(out_raw))
    else:
        out_bytes = out_raw

    ver = save_converter.verify_save(out_bytes)
    if not ver["valid"]:
        raise ValueError(f"Edited save failed verification: {ver}")

    return out_bytes, {
        "format": ver["format"],
        "size_bytes": len(out_bytes),
        "sha256": hashlib.sha256(out_bytes).hexdigest(),
        "applied": notes,
        **seal_info,
    }


def _cmd_inspect(args: argparse.Namespace) -> int:
    data = args.input.read_bytes()
    info = inspect_save(data, rom_path=args.rom)
    if args.json:
        print(json.dumps(info, indent=2))
        return 0
    ver = info["verification"]
    print(f"Save: {args.input} ({ver['format']}, {ver['total_bytes']} bytes, valid={ver['valid']})")
    if info.get("blank_or_invalid"):
        print("  (blank or invalid save image)")
        return 0 if ver["valid"] else 1
    tr = info["trainer"]
    loc = info["location"]
    print(f"  Trainer : {tr['name']} (TID {tr['tid']:05d} / SID {tr['sid']:05d})")
    print(f"  Location: Zone {loc['zone_id']} ({loc['zone_name']}) @ pos={loc['pos']} dir={loc['dir']}")
    print(f"  Progress: {info['badges']} badge(s) (0x{info['badge_mask']:02x}) | ${info['money']:,}")
    print(f"  Party ({info['party_count']}/6):")
    for mon in info["party"]:
        star = "★" if mon["shiny"] else ""
        item_s = f" @ {mon['item_name']}" if mon["item"] else ""
        mv_s = ", ".join(mon["move_names"])
        print(
            f"    [{mon['slot']}] {star}{mon['species_name']} Lv.{mon['level']}{item_s} "
            f"| {mon['ability_name']} | {mon['nature_name']} "
            f"| HP {mon['hp']}/{mon['max_hp']} | [{mv_s}]"
        )
    bag_counts = ", ".join(f"{k}={len(v)}" for k, v in info["bag"].items())
    print(f"  Bag     : {bag_counts}")
    return 0


def _cmd_edit(args: argparse.Namespace) -> int:
    idx = get_index(str(args.rom) if args.rom else None)
    src_path = save_factory._resolve_base_save(args.input)
    raw = src_path.read_bytes()

    pos_xyz: tuple[float, float, float] | None = None
    if args.pos:
        parts = [float(x.strip()) for x in args.pos.split(",")]
        if len(parts) == 2:
            pos_xyz = (parts[0], 0.0, parts[1])
        elif len(parts) == 3:
            pos_xyz = (parts[0], parts[1], parts[2])
        else:
            raise ValueError("--pos expects X,Z or X,Y,Z")
    elif args.tile:
        parts = [float(x.strip()) for x in args.tile.split(",")]
        pos_xyz = (parts[0], 0.0, parts[1])

    dir_val: int | None = None
    if args.dir is not None:
        dk = args.dir.strip().lower()
        if dk not in DIR_NAMES:
            raise ValueError(f"Unknown --dir {args.dir!r}; use up|down|left|right|0..3")
        dir_val = DIR_NAMES[dk]

    add_mons = [parse_mon_spec(s, idx) for s in args.add_mon]
    set_mons: dict[int, dict[str, Any]] = {}
    for spec in args.set_mon:
        if ":" not in spec:
            raise ValueError(f"--set-mon expects SLOT:k=v..., got {spec!r}")
        slot_s, rest = spec.split(":", 1)
        set_mons[int(slot_s)] = parse_mon_spec(rest, idx)

    give_items = [parse_give_item_spec(s, idx) for s in args.give_item]
    for rm_spec in args.remove_item:
        iid, pocket = idx.resolve_item(rm_spec)
        give_items.append((pocket, iid, 0))

    # Build remaining save_factory conditions (badges, money, flags, vars, options, presets)
    factory_args = argparse.Namespace(
        set_kv=args.set_kv,
        preset=args.preset,
        zone=None,
        tile=None,
        badges=args.badges,
        money=args.money,
        item=[],
        flag=args.flag,
        var=args.var,
        full_heal=args.full_heal,
        party_hp=args.party_hp,
        party_status=args.party_status,
        party_slot=[],
        text_speed=args.text_speed,
        battle_style=args.battle_style,
        battle_scene=args.battle_scene,
        cgear=args.cgear,
        instant_ui=args.instant_ui,
        backdrops_3d=args.backdrops_3d,
        battle_info=args.battle_info,
        ow_encounters=args.ow_encounters,
        bag_autosort=args.bag_autosort,
        quick_save=args.quick_save,
        ui_theme=args.ui_theme,
        color_theme=args.color_theme,
    )
    f_cond = save_factory.conditions_from_args(factory_args)

    out_bytes, summary = edit_save(
        raw,
        zone=args.zone,
        pos=pos_xyz,
        direction=dir_val,
        clear_party=args.clear_party,
        remove_slots=args.remove_mon,
        add_mons=add_mons,
        set_mons=set_mons,
        give_items=give_items,
        give_all_balls=args.give_all_balls,
        give_healing_kit=args.give_healing_kit,
        give_all_tms=args.give_all_tms,
        factory_conditions=f_cond or None,
        target_format=args.to,
        rom_path=args.rom,
    )

    out_path = args.out.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(out_bytes)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(
            f"Wrote {out_path} ({summary['format']}, {summary['size_bytes']} bytes, sha256={summary['sha256'][:12]})"
        )
        for line in summary["applied"][:25]:
            print(f"  + {line}")
        if len(summary["applied"]) > 25:
            print(f"  ... (+{len(summary['applied']) - 25} more)")
        print(
            f"Sealed: banks={summary['banks_sealed']}, dexext_slots={summary['dexext_slots_resigned']}"
        )
    return 0


def _cmd_lookup(args: argparse.Namespace) -> int:
    idx = get_index(str(args.rom) if args.rom else None)
    q = _norm_key(args.query)
    kind = args.kind
    hits: list[str] = []
    if kind == "species":
        for sid, rec in sorted(idx.species_by_id.items()):
            if q in _norm_key(rec["name"]) or args.query == str(sid):
                hits.append(f"{sid:4d}  {rec['name']} (base={rec['base_species']} f={rec['form']})")
    elif kind == "move":
        for mid, rec in sorted(idx.moves_by_id.items()):
            if q in _norm_key(rec["name"]) or args.query == str(mid):
                hits.append(f"{mid:4d}  {rec['name']} (pow={rec['power']} pp={rec['pp']})")
    elif kind == "item":
        for iid, (name, pocket) in sorted(idx.items_by_id.items()):
            if q in _norm_key(name) or args.query == str(iid):
                hits.append(f"{iid:4d}  {name} [{pocket}]")
    elif kind == "ability":
        for aid, name in sorted(idx.abilities_by_id.items()):
            if q in _norm_key(name) or args.query == str(aid):
                hits.append(f"{aid:4d}  {name}")
    elif kind == "zone":
        for zid, name in sorted(idx.zones_by_id.items()):
            if q in _norm_key(name) or args.query == str(zid):
                hits.append(f"{zid:4d}  {name}")
    for h in hits[:30]:
        print(h)
    if not hits:
        print(f"No {kind} match for {args.query!r}")
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="Inspect trainer, location, party, and bag of a save")
    p_ins.add_argument("input", type=Path)
    p_ins.add_argument("--rom", type=Path, default=None, help="Optional ROM for full item/ability names")
    p_ins.add_argument("--json", action="store_true")

    p_ed = sub.add_parser("edit", help="Edit location, party, bag, progression, flags, or options")
    p_ed.add_argument("input", help="Source save path or save-collection slug")
    p_ed.add_argument("--out", type=Path, required=True, help="Output save path")
    p_ed.add_argument("--rom", type=Path, default=None, help="Optional ROM for full item/ability names")
    p_ed.add_argument("--to", default=None, help="Optional target format conversion (boundless-1m, vanilla-512k, dsv-1m, 3ds)")
    p_ed.add_argument("--pos", default=None, help="Player coordinates 'X,Z' or 'X,Y,Z'")
    p_ed.add_argument("--dir", default=None, help="Facing direction: up|down|left|right|0..3")
    p_ed.add_argument("--clear-party", action="store_true", help="Remove all existing party Pokémon first")
    p_ed.add_argument("--remove-mon", type=int, action="append", default=[], help="Remove party slot index 0..5 (repeatable)")
    p_ed.add_argument(
        "--add-mon",
        action="append",
        default=[],
        metavar="SPEC",
        help="Add Pokémon to party (e.g. 'Garchomp:lv=60:moves=Earthquake,Dragon Claw:item=Life Orb:nature=Jolly:ivs=31')",
    )
    p_ed.add_argument(
        "--set-mon",
        action="append",
        default=[],
        metavar="SLOT:SPEC",
        help="Replace/edit party slot (e.g. '0:lv=55:moves=Surf,Ice Beam:shiny=1')",
    )
    p_ed.add_argument(
        "--give-item",
        action="append",
        default=[],
        metavar="ITEM[:QTY]",
        help="Add/set bag item by name or ID (e.g. 'Master Ball:10', 'Rare Candy:50', 'items:1:10')",
    )
    p_ed.add_argument("--remove-item", action="append", default=[], help="Remove bag item by name or ID")
    p_ed.add_argument("--give-all-balls", type=int, nargs="?", const=50, default=None, help="Stock all 16 Poké Ball types")
    p_ed.add_argument("--give-healing-kit", action="store_true", help="Stock Full Restores, Max Potions, Full Heals, Max Revives, Rare Candies, Max Repels")
    p_ed.add_argument("--give-all-tms", action="store_true", help="Stock all 95 stock TMs")
    p_ed.add_argument("--json", action="store_true")
    save_factory.add_condition_args(p_ed)

    p_lu = sub.add_parser("lookup", help="Look up species, move, item, ability, or zone IDs")
    p_lu.add_argument("kind", choices=("species", "move", "item", "ability", "zone"))
    p_lu.add_argument("query")
    p_lu.add_argument("--rom", type=Path, default=None)

    args = parser.parse_args()
    if args.cmd == "inspect":
        return _cmd_inspect(args)
    if args.cmd == "edit":
        return _cmd_edit(args)
    if args.cmd == "lookup":
        return _cmd_lookup(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
