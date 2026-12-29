#!/usr/bin/env python3
"""Export full-fidelity regional world datasets for Kanto, Sinnoh, and Johto extra trainers:

  1. `web/src/lib/unwritten-kanto-world.json` (lazy-loaded):
     - All 70 Kanto 3D map frames (`kanto_<id>`)
     - All 40 Kanto route/Gym/Dojo trainers with full movesets, abilities, held items,
       Easy/Normal/Challenge training profiles, and projected map pins
     - All 5 Kanto Legendaries (Mewtwo, Articuno, Zapdos, Moltres, Deoxys)
     - All 26 Kanto Hidden Grottos pinned at their exact route entrances
     - Key warps/exits, gifts (GB Sounds), and landmark notes across every town, route, dungeon, and Gym

  2. `web/src/lib/unwritten-sinnoh-world.json` (lazy-loaded):
     - All 157 Sinnoh 3D map frames (`sinnoh_<zid>`) with multi-floor layer tabs
     - All 334 field items (balls/TMs/HMs/Plates/Secret Key) with projected map pins
     - All 279 hidden items with projected map pins
     - All ~400+ field, Gym, Galactic, and Dungeon trainers from `build/sinnoh/maps.zip`
       with full Platinum Reforged / Unwritten movesets, abilities, held items,
       Easy/Normal/Challenge profiles, and projected map pins
     - All 21 Honey Trees, 21 Hidden Grottos, 4 In-Game Trades, 23 NPC Item/TM Gifts,
       and all Sinnoh Legendary/Static encounters
     - Key warps/stairs (with `targetMap` floor switching on multi-floor dungeons!)

  3. `web/src/lib/unwritten-johto-extras.json` (lazy-loaded):
     - All 69 `johto_extra_trainers` keyed by `zone-<id>` in full `UnwrittenWorldTrainer` schema

  4. Syncs the 13 missing Sinnoh Battleground + League Rematches into `web/src/lib/unwritten-sinnoh-bosses.json`
     and ensures 100% of species/moves used across Kanto, Sinnoh, and Johto exist in `web/src/lib/unwritten-data.json`.
"""
from __future__ import annotations

import collections
import glob
import itertools
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import ndspy.narc  # noqa: E402
import ndspy.rom  # noqa: E402

from tools.unwritten import kanto_region as kr  # noqa: E402
from tools.unwritten.teams import gym_partners  # noqa: E402
from tools.unwritten import sinnoh_canalave as canalave  # noqa: E402
from tools.unwritten import sinnoh_hearthome as hearthome  # noqa: E402
from tools.unwritten import sinnoh_grotto, sinnoh_honey, sinnoh_items, sinnoh_trainers  # noqa: E402
from tools.unwritten.base_lib import BB2Lookup, decode_gen5_text, personal_index_for, read_personal  # noqa: E402
from tools.unwritten.import_sinnoh_maps import message_words  # noqa: E402
from tools.unwritten.sinnoh_scripts import TRAINER_TYPES, dialogue, trainer_hours  # noqa: E402
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_TRAINER_BASE  # noqa: E402
from tools.workspace import unwritten_base_rom  # noqa: E402

KANTO_BOUNDS_PATH = ROOT / "data" / "unwritten" / "kanto_map_bounds.json"
SINNOH_BOUNDS_PATH = ROOT / "data" / "unwritten" / "sinnoh_map_bounds.json"
SINNOH_ZIP = ROOT / "build" / "sinnoh" / "maps.zip"

OUT_KANTO = ROOT / "web" / "src" / "lib" / "unwritten-kanto-world.json"
OUT_SINNOH_A = ROOT / "web" / "src" / "lib" / "unwritten-sinnoh-world-a.json"
OUT_SINNOH_B = ROOT / "web" / "src" / "lib" / "unwritten-sinnoh-world-b.json"
OUT_JOHTO_EXTRAS = ROOT / "web" / "src" / "lib" / "unwritten-johto-extras.json"
SINNOH_BOSSES_PATH = ROOT / "web" / "src" / "lib" / "unwritten-sinnoh-bosses.json"
UNWRITTEN_DATA_PATH = ROOT / "web" / "src" / "lib" / "unwritten-data.json"


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _slug_area(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _dir_arrow(xp: float, yp: float, default: str = "→") -> str:
    if yp <= 20.0:
        return "↑"
    if yp >= 80.0:
        return "↓"
    if xp <= 20.0:
        return "←"
    if xp >= 80.0:
        return "→"
    return default


OutdoorGrid = dict[tuple[int, int], tuple[int, bytes]]


def _open_border_tiles(tiles: bytes, adjacent: bytes, dx: int, dz: int):
    for offset in range(32):
        x = offset if not dx else (31 if dx > 0 else 0)
        z = offset if not dz else (31 if dz > 0 else 0)
        here = 32 * z + x
        there = 32 * ((z + dz) % 32) + (x + dx) % 32
        # Gen IV stores collision in bit 7 of each tile's second permission byte.
        if not (tiles[2 * here + 1] | adjacent[2 * there + 1]) & 0x80:
            yield x, z


def _matrix_crossings(grid: OutdoorGrid, own_id: int) -> dict[int, tuple[float, float, str]]:
    """Center each exit on the widest continuous opening shared by both maps."""
    edges = collections.defaultdict(list)
    for (cx, cz), (zone, tiles) in grid.items():
        if zone != own_id:
            continue
        for dx, dz, arrow in ((0, -1, "↑"), (0, 1, "↓"), (-1, 0, "←"), (1, 0, "→")):
            neighbor = grid.get((cx + dx, cz + dz))
            if not neighbor or neighbor[0] == own_id:
                continue
            for x, z in _open_border_tiles(tiles, neighbor[1], dx, dz):
                gx, gz = cx * 32 + x, cz * 32 + z
                fixed, offset = (gx, gz) if dx else (gz, gx)
                edges[neighbor[0], arrow, fixed].append(offset)

    crossings = {}
    widths = {}
    for (dest, arrow, fixed), offsets in edges.items():
        for _, run in itertools.groupby(enumerate(sorted(offsets)), lambda pair: pair[1] - pair[0]):
            span = [offset for _, offset in run]
            if len(span) > widths.get(dest, 0):
                widths[dest] = len(span)
                center = (span[0] + span[-1]) / 2
                x, z = (fixed, center) if arrow in "←→" else (center, fixed)
                crossings[dest] = (x, z, arrow)
    return crossings


def _door_centers(doors):
    """Adjacent trigger tiles leading through the same door share a marker."""
    remaining = {(x, z, dest) for x, z, dest, *_ in doors}
    for x, z, dest, *_ in doors:
        if (x, z, dest) not in remaining:
            continue
        dx, dz = (1, 0) if (x + 1, z, dest) in remaining or (x - 1, z, dest) in remaining else (0, 1)
        while (x - dx, z - dz, dest) in remaining:
            x, z = x - dx, z - dz
        end_x, end_z = x, z
        remaining.remove((x, z, dest))
        while (end_x + dx, end_z + dz, dest) in remaining:
            end_x, end_z = end_x + dx, end_z + dz
            remaining.remove((end_x, end_z, dest))
        yield (x + end_x) / 2, (z + end_z) / 2, dest


def _frame_classes(w: int, h: int) -> str:
    aspect = w / max(1, h)
    if aspect >= 2.05:
        return "rs-body rs-body-pano"
    if aspect >= 1.45:
        return "rs-body rs-body-wide"
    if aspect >= 1.15:
        return "rs-body rs-body-land"
    if aspect <= 0.78:
        return "rs-body rs-body-port"
    return "rs-body"


def _make_frames(bounds: dict[str, dict]) -> dict[str, dict]:
    return {
        slug: {
            "width": int(b["w"]),
            "height": int(b["h"]),
            "classes": _frame_classes(int(b["w"]), int(b["h"])),
            "asset": slug,
        }
        for slug, b in sorted(bounds.items())
    }


def _project(proj: dict | None, gx: float, gz: float, gy: float = 0.0) -> tuple[float, float] | None:
    if not proj:
        return None
    wx = (gx + 0.5) * 16.0 - 256.0
    wz = (gz + 0.5) * 16.0 - 256.0
    scale = float(proj["scale"])
    tilt = float(proj.get("tilt", 0.35))
    sx = (wx - float(proj["wMinX"])) * scale - float(proj.get("cropX", 0))
    sy = (wz - float(proj["wMinZ"]) - tilt * gy) * scale - float(proj.get("cropY", 0))
    xp = sx * 100.0 / float(proj["w"])
    yp = sy * 100.0 / float(proj["h"])
    if -4.0 <= xp <= 104.0 and -4.0 <= yp <= 104.0:
        return (round(max(2.5, min(97.5, xp)), 2), round(max(3.0, min(97.0, yp)), 2))
    return None


def _deoverlap_pins(pins: list[dict]) -> list[dict]:
    """Gently separate overlapping pin coordinates so every pin badge is clickable."""
    placed: list[tuple[str, float, float]] = []
    out: list[dict] = []
    offsets = (
        (0.0, 0.0),
        (2.4, 0.0),
        (-2.4, 0.0),
        (0.0, 2.8),
        (0.0, -2.8),
        (2.4, 2.6),
        (-2.4, 2.6),
        (2.4, -2.6),
        (-2.4, -2.6),
        (4.2, 0.0),
        (-4.2, 0.0),
        (0.0, 4.8),
        (0.0, -4.8),
    )
    for pin in pins:
        layer = str(pin.get("map", ""))
        ax, ay = float(pin["ax"]), float(pin["ay"])
        bx, by = ax, ay
        for dx, dy in offsets:
            cx = round(max(2.5, min(97.5, ax + dx)), 2)
            cy = round(max(3.0, min(97.0, ay + dy)), 2)
            if not any(pl == layer and abs(px - cx) < 2.1 and abs(py - cy) < 2.3 for pl, px, py in placed):
                bx, by = cx, cy
                break
        placed.append((layer, bx, by))
        rec = dict(pin)
        rec["x"] = bx
        rec["y"] = by
        out.append(rec)
    return out


class GuideLookup:
    """Shared lookup against web core/dex/unwritten-data/BB2 ROM so every item/species/move resolves cleanly."""

    def __init__(self) -> None:
        core_path = sorted(glob.glob(str(ROOT / "web/public/data/core.*.json")))[0]
        dex_path = sorted(glob.glob(str(ROOT / "web/public/data/dex.*.json")))[0]
        self.core = json.loads(Path(core_path).read_text(encoding="utf-8"))
        self.dex = json.loads(Path(dex_path).read_text(encoding="utf-8"))
        self.unwritten_data = json.loads(UNWRITTEN_DATA_PATH.read_text(encoding="utf-8"))
        self.parties = json.loads((ROOT / "web/src/lib/unwritten-parties.json").read_text(encoding="utf-8"))

        meta = json.loads((ROOT / "web/src/generated/meta.json").read_text(encoding="utf-8"))
        self.types: list[str] = list(meta.get("types", []))
        self.moves_by_norm: dict[str, tuple[str, list]] = {}
        for mid, row in self.core.get("MOVES", {}).items():
            if row and row[0]:
                self.moves_by_norm[_norm(str(row[0]))] = (str(mid), row)

        self.items_by_key: dict[str, str] = {}
        for ik, row in self.core.get("ITEMS", {}).items():
            self.items_by_key[ik] = ik
            if isinstance(row, list) and row and row[0]:
                self.items_by_key[_norm(str(row[0]))] = ik

        self.dex_by_i: dict[int, dict] = {int(e["i"]): e for e in self.dex}
        self.dex_by_nat_form: dict[tuple[int, int], dict] = {
            (int(e["d"]), int(e.get("f", 0))): e for e in self.dex
        }
        self.dex_by_norm: dict[str, dict] = {}
        for e in self.dex:
            for nm in (e.get("n", ""), e.get("rx", "")):
                if nm and _norm(nm) not in self.dex_by_norm:
                    self.dex_by_norm[_norm(nm)] = e

        rom_path = unwritten_base_rom()
        self.rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
        self.lk = BB2Lookup(self.rom)
        self.n016 = ndspy.narc.NARC(self.rom.getFileByName("a/0/1/6"))
        self.sys_txt = ndspy.narc.NARC(self.rom.getFileByName("a/0/0/2")).files
        self.native_item_names = decode_gen5_text(bytes(self.sys_txt[64]))
        self.native_item_articles = decode_gen5_text(bytes(self.sys_txt[481]))

        self.species_meta: dict[str, dict] = self.unwritten_data["speciesMeta"]
        self.move_meta: dict[str, dict] = self.unwritten_data["moveMeta"]
        self.added_species = 0
        self.added_moves = 0

    def item_key(self, raw_item: str) -> str:
        if not raw_item or raw_item in ("None", "-----"):
            return ""
        # Strip TM/HM move suffix e.g. "TM26 Earthquake" -> "TM26"
        m = re.match(r"^((?:TM|HM)\d+)\b", raw_item.strip(), re.I)
        if m:
            k = _norm(m.group(1))
            if k in self.items_by_key:
                return self.items_by_key[k]
        k = _norm(raw_item)
        return self.items_by_key.get(k, k)

    def register_species(self, raw_name: str, form: int = 0) -> str:
        if form > 0:
            # Resolve by national dex + form if base matches
            base = self.dex_by_norm.get(_norm(raw_name))
            if base:
                fentry = self.dex_by_nat_form.get((int(base["d"]), form))
                if fentry:
                    raw_name = str(fentry["n"])
        if raw_name in self.species_meta:
            existing = self.species_meta[raw_name]
            if any(isinstance(ti, int) for ti in existing.get("t", [])):
                existing["t"] = [
                    self.types[int(ti)] if isinstance(ti, int) and int(ti) < len(self.types) else str(ti)
                    for ti in existing["t"]
                ]
                self.added_species += 1
            return raw_name
        entry = self.dex_by_norm.get(_norm(raw_name))
        if not entry:
            return raw_name
        canon = str(entry["n"])
        if canon not in self.species_meta:
            raw_types = entry.get("t", [])
            type_names = [
                self.types[int(ti)] if isinstance(ti, int) and int(ti) < len(self.types) else str(ti)
                for ti in raw_types
            ] or ["Normal"]
            self.species_meta[canon] = {
                "i": int(entry["i"]),
                "d": int(entry["d"]),
                "pidx": int(entry["i"]),
                "s": str(entry.get("s", "")),
                "t": type_names,
                "st": list(entry.get("st", [50] * 6))[:6],
                "abilities": list(entry.get("ab", [])),
            }
            self.added_species += 1
        else:
            existing = self.species_meta[canon]
            if any(isinstance(ti, int) for ti in existing.get("t", [])):
                existing["t"] = [
                    self.types[int(ti)] if isinstance(ti, int) and int(ti) < len(self.types) else str(ti)
                    for ti in existing["t"]
                ]
                self.added_species += 1
        return canon

    def register_species_by_id(self, species_id: int, form: int = 0) -> tuple[str, dict | None]:
        p_idx = personal_index_for(self.n016, species_id, form)
        entry = self.dex_by_i.get(p_idx) or self.dex_by_nat_form.get((species_id, form)) or self.dex_by_nat_form.get((species_id, 0))
        if entry:
            name = self.register_species(str(entry["n"]))
            return name, entry
        name = self.lk.species_names[species_id] if species_id < len(self.lk.species_names) else f"Species #{species_id}"
        return self.register_species(name), None

    def register_move(self, raw_move: str) -> str:
        if not raw_move or raw_move == "-----":
            return ""
        hit = self.moves_by_norm.get(_norm(raw_move))
        if not hit:
            return raw_move
        mid, row = hit
        canon = str(row[0])
        if canon not in self.move_meta:
            t_idx = int(row[1])
            cat_idx = int(row[2])
            cat_lbl = "STA" if cat_idx == 0 else ("PHY" if cat_idx == 1 else "SPC")
            self.move_meta[canon] = {
                "id": mid,
                "t": self.types[t_idx] if t_idx < len(self.types) else "Normal",
                "c": cat_lbl,
                "bp": int(row[3]) if str(row[3]).isdigit() else 0,
                **({"priority": int(row[9])} if len(row) > 9 and row[9] else {}),
            }
            self.added_moves += 1
        return canon

    def register_move_by_id(self, move_id: int) -> str:
        if move_id <= 0 or move_id >= len(self.lk.move_names):
            return ""
        return self.register_move(self.lk.move_names[move_id])

    def save_unwritten_data_if_changed(self) -> None:
        # Ensure all speciesMeta types are canonical type name strings & moveMeta types match core MOVES
        for entry in self.species_meta.values():
            if any(isinstance(ti, int) for ti in entry.get("t", [])):
                entry["t"] = [
                    self.types[int(ti)] if isinstance(ti, int) and int(ti) < len(self.types) else str(ti)
                    for ti in entry["t"]
                ]
                self.added_species += 1
        for mname, mval in self.move_meta.items():
            hit = self.moves_by_norm.get(_norm(mname))
            if hit:
                t_idx = int(hit[1][1])
                real_t = self.types[t_idx] if t_idx < len(self.types) else "Normal"
                if mval.get("t") != real_t:
                    mval["t"] = real_t
                    self.added_moves += 1
        if self.added_species or self.added_moves:
            text = json.dumps(self.unwritten_data, separators=(",", ":"), ensure_ascii=False)
            UNWRITTEN_DATA_PATH.write_text(text + "\n", encoding="utf-8")
            print(f"[lookup] Synced {self.added_species} speciesMeta & {self.added_moves} moveMeta -> {UNWRITTEN_DATA_PATH}")


def _training_from_parties(lk: GuideLookup, tid: int, slot: int, fallback_iv: int = 15) -> dict[str, list[int]]:
    rec = lk.parties.get(f"{tid}:{slot}")
    if rec and "tr3" in rec:
        out: dict[str, list[int]] = {}
        for diff_name, idx in (("easy", 0), ("normal", 1), ("challenge", 2)):
            tier = rec["tr3"][idx]
            nat_name = tier[0]
            nat_idx = NATURE_INDEX.get(nat_name, 0)
            ivs = [int(v) for v in tier[3][:6]]
            evs = [int(v) for v in tier[4][:6]]
            out[diff_name] = [nat_idx, *ivs, *evs]
        return out
    return {
        "easy": [0, *([max(0, fallback_iv - 6)] * 6), *([0] * 6)],
        "normal": [0, *([fallback_iv] * 6), *([0] * 6)],
        "challenge": [0, *([min(31, fallback_iv + 6)] * 6), *([40] * 6)],
    }


NATURE_NAMES = (
    "Hardy", "Lonely", "Brave", "Adamant", "Naughty",
    "Bold", "Docile", "Relaxed", "Impish", "Lax",
    "Timid", "Hasty", "Serious", "Jolly", "Naive",
    "Modest", "Mild", "Quiet", "Bashful", "Rash",
    "Calm", "Gentle", "Sassy", "Careful", "Quirky",
)
NATURE_INDEX = {name: idx for idx, name in enumerate(NATURE_NAMES)}


def _build_json_trainer(lk: GuideLookup, tr: dict, class_name: str, is_double: bool = False) -> dict:
    tid = int(tr["id"])
    party = []
    for slot, mon in enumerate(tr["pokemon"]):
        sp = lk.register_species(str(mon["species"]), int(mon.get("form", 0)))
        item = str(mon.get("item") or "")
        moves = [lk.register_move(m) for m in mon.get("moves", ()) if m]
        party.append(
            {
                "species": sp,
                "level": int(mon["level"]),
                "ability": str(mon.get("ability") or ""),
                "item": item if item else "None",
                "itemKey": lk.item_key(item),
                "moves": moves,
                "training": _training_from_parties(lk, tid, slot, fallback_iv=20),
            }
        )
    levels = [m["level"] for m in party]
    return {
        "tid": tid,
        "classId": int(tr.get("trainer_class", 0)),
        "className": class_name,
        "name": str(tr["name"]),
        "minLv": min(levels) if levels else 1,
        "maxLv": max(levels) if levels else 1,
        "isDouble": is_double,
        "isHealer": False,
        "party": party,
    }


# ---------------------------------------------------------------------------
# 1. KANTO WORLD EXPORT
# ---------------------------------------------------------------------------

def build_kanto_world(lk: GuideLookup) -> dict:
    kbounds: dict[str, dict] = json.loads(KANTO_BOUNDS_PATH.read_text(encoding="utf-8"))
    rr = json.loads((ROOT / "web/src/lib/unwritten-regional-routes.json").read_text(encoding="utf-8"))
    ktrainers = json.loads((ROOT / "data/unwritten/kanto_trainers.json").read_text(encoding="utf-8"))
    placements = json.loads((ROOT / "data/unwritten/placements.json").read_text(encoding="utf-8"))

    src = kr.sources()
    if src is None:
        raise FileNotFoundError("Heartfelt Gold ROM missing")
    ref = kr.Reference(src)

    # Map Kanto map_id -> route display name in guide
    map_to_guide_name: dict[int, str] = {}
    for r in rr["kanto"]:
        if r.get("mapId") is not None:
            map_to_guide_name[int(r["mapId"])] = str(r["name"])

    # Add cities, landmarks, and Gyms that aren't in wild-only routes!
    EXTRA_KANTO_AREAS: dict[str, tuple[list[int], dict[int, str], list[str]]] = {
        "Pewter City": (
            [51, 473],
            {51: "City", 473: "Pewter Gym"},
            ["Visit Pewter Museum of Science (north) and Pewter Gym (Brock, Cap 67)."],
        ),
        "Lavender Town": (
            [53],
            {53: "Town"},
            ["Links Rock Tunnel (north), Route 8 (west), and Silence Bridge / Route 12 (south)."],
        ),
        "Saffron City": (
            [59, 410, 398, 402, 404],
            {59: "City", 410: "Saffron Gym", 398: "Fighting Dojo", 402: "Silph Co.", 404: "Magnet Train"},
            [
                "Home to Sabrina's Saffron Gym (Cap 67), Fighting Dojo, Silph Co. (Giovanni story climax), and the Magnet Train back to Goldenrod City."
            ],
        ),
        "Power Plant": (
            [467],
            {467: "Power Plant"},
            ["Act III story hub (Proton & Hilbert reunion) and Route 10 riverside destination."],
        ),
        "Oak's Lab": (
            [505],
            {505: "Oak's Lab"},
            ["Professor Oak's laboratory in southern Pallet Town."],
        ),
    }

    # Attach Gyms & key interiors as secondary floor layers on their host cities too!
    CITY_EXTRA_LAYERS: dict[str, tuple[list[int], dict[int, str]]] = {
        "Pallet Town (Waters)": ([49, 505], {49: "Pallet Town", 505: "Oak's Lab"}),
        "Viridian City (Pond)": ([50, 496], {50: "Viridian City", 496: "Viridian Gym"}),
        "Cerulean City (Waters)": ([52, 427], {52: "Cerulean City", 427: "Cerulean Gym"}),
        "Vermilion City (Harbor)": ([54, 365, 307], {54: "Vermilion City", 365: "Vermilion Gym", 307: "S.S. Aqua Pier"}),
        "Celadon City (Pond)": ([55, 395], {55: "Celadon City", 395: "Celadon Gym"}),
        "Fuchsia City (Pond)": ([56, 480], {56: "Fuchsia City", 480: "Fuchsia Gym"}),
        "Seafoam Islands (1F)": ([146, 457], {146: "Seafoam Islands 1F", 457: "Seafoam Gym"}),
    }

    # Build parent door lookup so every Hidden Grotto knows which outdoor route leads into it
    grotto_entrances: dict[int, list[tuple[int, int, str]]] = collections.defaultdict(list)
    all_doors: dict[int, list] = {}
    all_obj_sprites: dict[int, set[int]] = {}
    for mid in range(len(ref.headers)):
        try:
            objs, doors = ref.entities(mid)
        except Exception:
            continue
        all_doors[mid] = doors
        all_obj_sprites[mid] = {int(o[1]) for o in objs}
        for x, z, dest, _j, _y in doors:
            if dest in kr.GROTTOS:
                grotto_entrances[mid].append((x, z, kr.GROTTOS[dest]))

    # Parse Kanto Matrix 0 for seamless outdoor route-to-route border warps
    kanto_grid: OutdoorGrid = {}
    for bank in sorted({ref.header(mid)[1] for mid in kr.OUTDOORS}):
        for pos, chunk in ref.chunks(0, bank=bank).items():
            if any(chunk.tiles):  # Empty matrix padding has no collision flags.
                kanto_grid[pos] = (chunk.zone, chunk.tiles)

    # Assemble all Kanto folio specs up front so every warp can resolve its target folio anchor!
    kanto_specs: list[tuple[str, list[int], dict[int, str], list[str]]] = []
    for r in rr["kanto"]:
        name = str(r["name"])
        mid = int(r["mapId"])
        if name in CITY_EXTRA_LAYERS:
            mids, lbls = CITY_EXTRA_LAYERS[name]
            kanto_specs.append((name, mids, lbls, []))
        else:
            kanto_specs.append((name, [mid], {mid: name}, []))
    for name, (mids, lbls, extra_notes) in EXTRA_KANTO_AREAS.items():
        kanto_specs.append((name, mids, lbls, extra_notes))

    map_to_folio: dict[int, tuple[str, str, str]] = {}
    for area_name, mids, lbls, _notes in kanto_specs:
        anchor = f"v3-kanto-area-{_slug_area(area_name)}"
        for mid in mids:
            if mid not in map_to_folio:
                map_to_folio[mid] = (area_name, anchor, lbls.get(mid, area_name))

    KANTO_NAMED_INTERIORS: dict[int, tuple[str, str]] = {
        471: ("B", "Pewter Museum"),
        362: ("B", "Pokémon Fan Club"),
        370: ("M", "Celadon Dept. Store"),
        376: ("B", "Celadon Condos"),
        537: ("B", "Celadon Game Corner"),
        479: ("B", "Pal Park Gate"),
        386: ("→", "Vermilion Harbor (S.S. Aqua)"),
        400: ("B", "Copycat's House"),
        399: ("B", "Mr. Psychic's House"),
        505: ("B", "Oak's Lab"),
        398: ("B", "Fighting Dojo"),
        402: ("B", "Silph Co."),
        404: ("→", "Magnet Train Station"),
        467: ("→", "Power Plant"),
    }

    # Index Kanto trainers by map_id
    trainers_by_map: dict[int, list[dict]] = collections.defaultdict(list)
    ktrainers.extend(t for t in gym_partners() if "map" in t)
    for tr in ktrainers:
        trainers_by_map[int(tr["map"])].append(tr)

    # Index Kanto legendaries by map_id
    legends_by_map: dict[int, list[dict]] = collections.defaultdict(list)
    for site in placements.get("kanto_postgame", ()):
        legends_by_map[int(site["map"])].append(site)

    # Kanto gifts/special highlights
    SPECIAL_EVENTS: dict[int, list[tuple[int, int, str, str]]] = {
        55: [(1198, 242, "GB Sounds Gift (Celadon Condos 3F)", "gift")],
        513: [(8, 12, "Clefairy Moon Dance Clearing", "static")],
        365: [(6, 15, "Trash Can Switch #1 (2nd at x=8, z=15)", "static")],
        307: [(23, 17, "S.S. Aqua Ferry to Olivine City", "warp")],
        404: [(10, 6, "Magnet Train to Goldenrod City", "warp")],
    }

    place_names = {
        **kr.OUTDOORS,
        **kr.LANDMARKS,
        **{i: g.place for i, g in kr.GYMS.items()},
    }

    def build_area(area_name: str, map_ids: list[int], labels_by_id: dict[int, str], extra_notes: list[str]) -> dict:
        layers: list[str] = []
        layer_labels: dict[str, str] = {}
        trainers: list[dict] = []
        pins: list[dict] = []
        notes: list[str] = list(extra_notes)
        t_idx = 0

        for mid in map_ids:
            slug = f"kanto_{mid}"
            proj = kbounds.get(slug)
            if not proj:
                continue
            layers.append(slug)
            if mid in labels_by_id:
                layer_labels[slug] = labels_by_id[mid]

            # 1. Trainers on this map
            for tr in trainers_by_map.get(mid, ()):
                t_idx += 1
                cls_name = kr.TRAINER_CLASSES.get(int(tr["trainer_class"]), (0, "Trainer"))[1]
                wtr = _build_json_trainer(lk, tr, cls_name)
                trainers.append(wtr)
                pt = _project(proj, float(tr["x"]), float(tr["z"]))
                if pt:
                    pins.append(
                        {
                            "k": "trainer",
                            "map": slug,
                            "c": f"T{t_idx}",
                            "x": pt[0],
                            "y": pt[1],
                            "ax": pt[0],
                            "ay": pt[1],
                            "l": f"{cls_name} {tr['name']}",
                            "tid": wtr["tid"],
                        }
                    )

            # 2. Legendaries on this map
            for site in legends_by_map.get(mid, ()):
                sp_name = next(iter(site["captures"]))
                lv = int(site["level"])
                pt = _project(proj, float(site["x"]), float(site["z"]))
                if pt:
                    pins.append(
                        {
                            "k": "static",
                            "map": slug,
                            "c": "★",
                            "x": pt[0],
                            "y": pt[1],
                            "ax": pt[0],
                            "ay": pt[1],
                            "l": f"{sp_name} (Lv {lv})",
                        }
                    )
                notes.append(f"Static Legendary: {sp_name} (Lv {lv}) awaits here after the true ending.")

            # 3. Hidden Grottos entering from this map
            for gx, gz, g_sp in grotto_entrances.get(mid, ()):
                pt = _project(proj, float(gx), float(gz))
                if pt:
                    pins.append(
                        {
                            "k": "static",
                            "map": slug,
                            "c": "G",
                            "x": pt[0],
                            "y": pt[1],
                            "ax": pt[0],
                            "ay": pt[1],
                            "l": f"Hidden Grotto · {g_sp} (Lv 60)",
                        }
                    )

            # 4. Special events/gifts on this map
            for sx, sz, lbl, kind in SPECIAL_EVENTS.get(mid, ()):
                pt = _project(proj, float(sx), float(sz))
                if pt:
                    pins.append(
                        {
                            "k": kind,
                            "map": slug,
                            "c": "★" if kind != "warp" else "→",
                            "x": pt[0],
                            "y": pt[1],
                            "ax": pt[0],
                            "ay": pt[1],
                            "l": lbl,
                        }
                    )

            # 5. Complete warps, gates, Gyms, PokéCenters, PokéMarts, and dungeon transitions
            seen_door_clusters: set[tuple[int, int, int]] = set()
            seen_interior_labels: set[str] = set()
            dest_pin_counts: collections.Counter[int] = collections.Counter()
            linked_folio_targets: set[str] = set()
            for dx, dz, dest in _door_centers(all_doors.get(mid, ())):
                if dest in kr.GROTTOS or dest == mid or dest >= len(ref.headers):
                    continue
                hdr_area = int(ref.header(dest)[1])
                resolved = dest
                # Follow gatehouses (area 63) through to the destination route/city on the other side
                if hdr_area == 63 and dest not in map_to_folio:
                    other = next((d[2] for d in all_doors.get(dest, ()) if d[2] != mid and d[2] != dest), None)
                    if other is not None:
                        resolved = other
                cluster = (resolved, int(round(dx / 6.0)), int(round(dz / 6.0)))
                if cluster in seen_door_clusters or dest_pin_counts[resolved] >= 3:
                    continue
                pt = _project(proj, float(dx), float(dz))
                if not pt:
                    continue

                pin: dict | None = None
                if resolved in kr.GYMS:
                    lbl = place_names.get(resolved, "Gym")
                    if lbl not in seen_interior_labels:
                        seen_interior_labels.add(lbl)
                        pin = {
                            "k": "interior",
                            "map": slug,
                            "c": "G",
                            "x": pt[0],
                            "y": pt[1],
                            "ax": pt[0],
                            "ay": pt[1],
                            "l": lbl,
                        }
                        if resolved in map_ids and f"kanto_{resolved}" in kbounds:
                            pin["targetMap"] = f"kanto_{resolved}"
                        elif resolved in map_to_folio:
                            pin["th"] = map_to_folio[resolved][1]
                elif hdr_area == 26 and dest not in map_to_folio:
                    if "Pokémon Center" not in seen_interior_labels:
                        seen_interior_labels.add("Pokémon Center")
                        pin = {
                            "k": "interior",
                            "map": slug,
                            "c": "P",
                            "x": pt[0],
                            "y": pt[1],
                            "ax": pt[0],
                            "ay": pt[1],
                            "l": "Pokémon Center",
                        }
                elif hdr_area == 27 and dest not in map_to_folio and (all_obj_sprites.get(dest, set()) & {193, 299, 334}):
                    if "Poké Mart" not in seen_interior_labels:
                        seen_interior_labels.add("Poké Mart")
                        pin = {
                            "k": "interior",
                            "map": slug,
                            "c": "M",
                            "x": pt[0],
                            "y": pt[1],
                            "ax": pt[0],
                            "ay": pt[1],
                            "l": "Poké Mart",
                        }
                elif resolved in map_ids and f"kanto_{resolved}" in kbounds:
                    arrow = _dir_arrow(pt[0], pt[1])
                    lbl = labels_by_id.get(resolved, place_names.get(resolved, f"Area {resolved}"))
                    pin = {
                        "k": "warp",
                        "map": slug,
                        "c": arrow,
                        "x": pt[0],
                        "y": pt[1],
                        "ax": pt[0],
                        "ay": pt[1],
                        "l": f"{arrow} {lbl}",
                        "targetMap": f"kanto_{resolved}",
                    }
                elif resolved in map_to_folio:
                    target_area, target_anchor, _flbl = map_to_folio[resolved]
                    if target_area != area_name:
                        arrow = _dir_arrow(pt[0], pt[1])
                        linked_folio_targets.add(target_area)
                        pin = {
                            "k": "warp",
                            "map": slug,
                            "c": arrow,
                            "x": pt[0],
                            "y": pt[1],
                            "ax": pt[0],
                            "ay": pt[1],
                            "l": f"{arrow} {target_area}",
                            "th": target_anchor,
                        }
                elif dest in KANTO_NAMED_INTERIORS:
                    code_ch, lbl = KANTO_NAMED_INTERIORS[dest]
                    if lbl not in seen_interior_labels:
                        seen_interior_labels.add(lbl)
                        pin = {
                            "k": "interior" if code_ch != "→" else "warp",
                            "map": slug,
                            "c": code_ch,
                            "x": pt[0],
                            "y": pt[1],
                            "ax": pt[0],
                            "ay": pt[1],
                            "l": lbl,
                        }
                elif resolved in kr.LANDMARKS:
                    arrow = _dir_arrow(pt[0], pt[1])
                    pin = {
                        "k": "warp",
                        "map": slug,
                        "c": arrow,
                        "x": pt[0],
                        "y": pt[1],
                        "ax": pt[0],
                        "ay": pt[1],
                        "l": f"{arrow} {kr.LANDMARKS[resolved]}",
                    }
                if pin is not None:
                    seen_door_clusters.add(cluster)
                    dest_pin_counts[resolved] += 1
                    pins.append(pin)

            # 6. Seamless outdoor Matrix-0 border connections to adjacent Kanto areas
            if mid in kr.OUTDOORS:
                for nzid, (bx, bz, arrow) in _matrix_crossings(kanto_grid, mid).items():
                    target = map_to_folio.get(nzid)
                    if not target or target[0] == area_name or target[0] in linked_folio_targets:
                        continue
                    pt = _project(proj, bx, bz)
                    if not pt:
                        continue
                    linked_folio_targets.add(target[0])
                    pins.append(
                        {
                            "k": "warp",
                            "map": slug,
                            "c": arrow,
                            "x": pt[0],
                            "y": pt[1],
                            "ax": pt[0],
                            "ay": pt[1],
                            "l": f"{arrow} {target[0]}",
                            "th": target[1],
                        }
                    )

        # Deduplicate notes
        notes = list(dict.fromkeys(notes))
        return {
            "layers": layers,
            **({"layerLabels": layer_labels} if len(layers) > 1 and layer_labels else {}),
            "items": [],
            "hidden": [],
            "trainers": trainers,
            "pins": _deoverlap_pins(pins),
            **({"notes": notes} if notes else {}),
        }

    areas: dict[str, dict] = {}
    for name, mids, lbls, extra_notes in kanto_specs:
        areas[name] = build_area(name, mids, lbls, extra_notes)

    return {
        "frames": _make_frames(kbounds),
        "areas": areas,
    }


# ---------------------------------------------------------------------------
# 2. SINNOH WORLD EXPORT
# ---------------------------------------------------------------------------

# Maps every Sinnoh guide area name -> ordered list of (zone_id, floor_label)
SINNOH_AREA_ZONES: dict[str, list[tuple[int, str]]] = {
    # Towns & Cities (new full folios!)
    "Twinleaf Town": [(411, "Town")],
    "Sandgem Town": [(418, "Town")],
    "Jubilife City": [(3, "City"), (29, "Trainers' School")],
    "Oreburgh City": [(45, "City"), (47, "Oreburgh Gym")],
    "Floaroma Town": [(426, "Town"), (256, "Floaroma Meadow")],
    "Eterna City": [(65, "City"), (67, "Eterna Gym"), (72, "T.G. Bldg 1F"), (73, "T.G. Bldg 2F"), (74, "T.G. Bldg 3F"), (75, "T.G. Bldg 4F")],
    "Hearthome City": [
        (86, "City"), (hearthome.ENTRANCE, "Hearthome Gym"), (89, "Clue Room 1"),
        (90, "Clue Room 2"), (hearthome.GYM, "Fantina"), (253, "Amity Square"),
    ],
    "Solaceon Town": [(433, "Town")],
    "Veilstone City": [(132, "City"), (133, "Veilstone Gym")],
    "Pastoria City": [(120, "City"), (122, "Pastoria Gym")],
    "Celestic Town": [(442, "Town")],
    "Canalave City": [(33, "City"), (canalave.GYM, "Canalave Gym")] + [
        (zone, f"Gym {level}F") for level, zone in enumerate(canalave.FLOORS[1:], 2)
    ],
    "Snowpoint City": [(165, "City"), (167, "Snowpoint Gym")],
    "Sunyshore City": [(150, "City"), (154, "Sunyshore Gym"), (155, "Gym Rm 2"), (156, "Gym Rm 3")],
    "Fight Area": [(188, "Fight Area"), (322, "Battle Park")],
    "Survival Area": [(450, "Survival Area")],
    "Resort Area": [(457, "Resort Area")],
    # Story Dungeons & Landmarks
    "Galactic Veilstone HQ": [(497, "Warehouse"), (305, "HQ 1F"), (306, "HQ 2F"), (307, "HQ 3F"), (308, "HQ 4F"), (310, "HQ B2F")],
    "Spear Pillar & Distortion World": [(220, "Spear Pillar"), (570, "Distortion Entry"), (573, "Platforms 1"), (575, "Platforms 2"), (579, "Giratina Core")],
    "Fullmoon & Newmoon Islands": [(261, "Fullmoon Island"), (321, "Newmoon Island")],
    "Flower Paradise & Hall of Origin": [(274, "Flower Paradise"), (510, "Hall of Origin")],
    # Wild Routes & Caves (exact names matching unwritten-regional-routes.json!)
    "Route 201": [(342, "Route 201")],
    "Lake Verity": [(311, "Lake Verity"), (334, "Verity Lakefront")],
    "Route 202": [(343, "Route 202")],
    "Route 203": [(344, "Route 203")],
    "Oreburgh Gate": [(258, "1F"), (259, "B1F")],
    "Oreburgh Mine": [(198, "B1F"), (199, "B2F")],
    "Route 204": [(345, "South"), (346, "North")],
    "Ravaged Path": [(254, "Ravaged Path")],
    "Route 205 (South)": [(347, "South")],
    "Valley Windworks": [(200, "Exterior"), (201, "Interior")],
    "Eterna Forest": [(203, "Forest Interior"), (202, "Exterior")],
    "Old Chateau": [(295, "1F"), (297, "2F")],
    "Route 205 (North)": [(349, "North")],
    "Route 211 (West)": [(365, "West")],
    "Route 206": [(350, "Cycling Road")],
    "Wayward Cave": [(284, "Main Cavern"), (285, "Secret B1F (Gible)")],
    "Route 207": [(353, "Route 207")],
    "Mt. Coronet (South 1F)": [(207, "South 1F")],
    "Route 208": [(354, "Route 208")],
    "Route 209": [(356, "Route 209")],
    "Lost Tower": [(357, "1F"), (358, "2F"), (359, "3F"), (360, "4F"), (361, "5F")],
    "Solaceon Ruins": [(225, "Entrance"), (231, "Treasure Room")],
    "Route 210 (South)": [(362, "South"), (492, "Café Cabin")],
    "Route 215": [(382, "Route 215")],
    "Route 214": [(380, "Route 214")],
    "Ruin Maniac Cave": [(286, "Cave"), (513, "Maniac Tunnel")],
    "Valor Lakefront": [(336, "Valor Lakefront")],
    "Route 213": [(373, "Route 213")],
    "Great Marsh": [(504, "Full Marsh (Areas 1-6)")],
    "Route 212 (North)": [(367, "North")],
    "Route 212 (South)": [(371, "South")],
    "Trophy Garden": [(287, "Garden"), (369, "Mansion Hall"), (370, "Backlot's Office")],
    "Route 210 (North / Fog)": [(363, "North / Fog")],
    "Route 211 (East)": [(366, "East")],
    "Route 218": [(388, "Route 218")],
    "Iron Island": [(288, "Exterior"), (289, "1F"), (290, "B1F West"), (291, "B1F East"), (292, "B2F East"), (293, "B2F West (Riley)"), (294, "B3F")],
    "Fuego Ironworks": [(204, "Exterior"), (205, "Interior")],
    "Route 219": [(391, "Route 219")],
    "Route 220": [(467, "Route 220")],
    "Route 221": [(392, "Route 221")],
    "Lake Valor": [(315, "Lake Valor")],
    "Route 216": [(383, "Route 216")],
    "Route 217": [(385, "Route 217")],
    "Acuity Lakefront": [(340, "Acuity Lakefront")],
    "Lake Acuity": [(318, "Lake Acuity")],
    "Mt. Coronet (North / Peak)": [
        (208, "2F"), (209, "3F"), (210, "Snow South"), (211, "Snow North"),
        (212, "4F"), (213, "5F"), (214, "6F"), (215, "7F"),
        (216, "Tunnel"), (217, "B1F"), (218, "North 1F"), (219, "Waterfall"),
    ],
    "Route 222": [(395, "Route 222")],
    "Route 223": [(468, "Route 223")],
    "Victory Road": [(244, "1F"), (245, "2F"), (246, "B1F"), (247, "Marley Escort")],
    "Pokemon League": [(172, "Pokémon League")],
    "Sendoff Spring": [(267, "Sendoff Spring")],
    "Turnback Cave": [(271, "Entrance"), (273, "Giratina Chamber")],
    "Route 224": [(399, "Route 224")],
    "Route 225": [(400, "Route 225")],
    "Route 226": [(469, "Route 226")],
    "Route 227": [(403, "Route 227")],
    "Stark Mountain": [(262, "Exterior"), (263, "Entrance"), (264, "Main Cavern (Buck)")],
    "Route 228": [(406, "Route 228")],
    "Route 229": [(407, "Route 229")],
    "Route 230": [(471, "Route 230")],
    "Snowpoint Temple": [(278, "1F"), (279, "B1F"), (280, "B2F"), (281, "B3F"), (282, "B4F"), (283, "B5F (Regigigas)")],
}

# Clean Platinum trainer class names (fallbacks for classes whose messages/619 contain Gen4-only glyphs)
SINNOH_CLASS_FALLBACKS: dict[int, str] = {
    0: "Pokémon Trainer", 1: "Pokémon Trainer", 2: "Youngster", 3: "Lass",
    4: "Camper", 5: "Picnicker", 6: "Bug Catcher", 7: "Aroma Lady",
    8: "Twins", 9: "Hiker", 10: "Battle Girl", 11: "Fisherman",
    12: "Cyclist", 13: "Cyclist", 14: "Black Belt", 15: "Artist",
    16: "Pokémon Breeder", 17: "Pokémon Breeder", 18: "Cowgirl", 19: "Jogger",
    20: "Pokéfan", 21: "Pokéfan", 22: "Poké Kid", 23: "Young Couple",
    24: "Ace Trainer", 25: "Ace Trainer", 26: "Waitress", 27: "Veteran",
    28: "Ninja Boy", 29: "Dragon Tamer", 30: "Bird Keeper", 31: "Double Team",
    32: "Rich Boy", 33: "Lady", 34: "Gentleman", 35: "Socialite",
    36: "Beauty", 37: "Collector", 38: "Policeman", 39: "Pokémon Ranger",
    40: "Pokémon Ranger", 41: "Scientist", 42: "Swimmer", 43: "Swimmer",
    44: "Tuber", 45: "Tuber", 46: "Sailor", 47: "Sis and Bro",
    48: "Ruin Maniac", 49: "Psychic", 50: "Psychic", 51: "PI",
    52: "Guitarist", 53: "Ace Trainer", 54: "Ace Trainer", 55: "Skier",
    56: "Skier", 57: "Roughneck", 58: "Clown", 59: "Worker",
    60: "School Kid", 61: "School Kid", 62: "Leader", 63: "Pokémon Trainer",
    64: "Leader", 65: "Elite Four", 66: "Elite Four", 67: "Elite Four",
    68: "Elite Four", 69: "Champion", 70: "Tuber", 71: "Tuber",
    72: "Commander", 73: "Team Galactic", 74: "Leader", 75: "Leader",
    76: "Leader", 77: "Leader", 78: "Leader", 79: "Leader",
    80: "Parasol Lady", 81: "Waiter", 82: "Interviewer", 83: "Cameraman",
    84: "Reporter", 85: "Idol", 86: "Galactic Boss", 87: "Commander",
    88: "Commander", 89: "Team Galactic", 90: "Pokémon Trainer", 91: "Pokémon Trainer",
    92: "Pokémon Trainer", 93: "Pokémon Trainer", 94: "Pokémon Trainer",
    95: "Tower Tycoon", 96: "Maid", 97: "Hall Matron", 98: "Factory Head",
    99: "Arcade Star", 100: "Castle Valet", 101: "Pokémon Trainer", 102: "Pokémon Trainer",
}

# Notable Sinnoh NPC gifts, trades, and static legendaries by zone_id
SINNOH_TRADES_BY_ZONE: dict[int, list[tuple[int, int, str]]] = {
    45: [(264, 744, "In-Game Trade: Trade Machop for Kazza (Abra) in Oreburgh Condo")],
    65: [(328, 520, "In-Game Trade: Trade Buizel for Charap (Chatot) in Eterna Condo")],
    165: [(355, 240, "In-Game Trade: Trade Medicham for Gaspar (Haunter) in Snowpoint House")],
    469: [(690, 315, "In-Game Trade: Trade Finneon for Meister's Foppa (Magikarp) on Route 226")],
}

SINNOH_STATICS_BY_ZONE: dict[int, list[tuple[int, int, str]]] = {
    200: [(282, 650, "Static Friday Encounter: Drifloon (Lv 15) outside Valley Windworks")],
    297: [(14, 7, "Static Encounter: Rotom (Lv 20) inside the 2F TV at night")],
    356: [(517, 682, "Hallowed Tower: Place Odd Keystone & battle 32 Grotto Pokémon for Spiritomb")],
    33: [(78, 756, "Canalave Library / Sailor Eldritch: Manaphy Egg & Fullmoon Island ferry")],
    294: [(16, 12, "Iron Island B3F Cavern: Diancie static encounter & Riley's Riolu Egg")],
    311: [(31, 47, "Lake Verity Cavern: Mesprit (Roamer) after Spear Pillar")],
    315: [(31, 47, "Lake Valor Cavern: Azelf (Lv 50) after Spear Pillar")],
    318: [(31, 47, "Lake Acuity Cavern: Uxie (Lv 50) after Spear Pillar")],
    220: [(31, 22, "Spear Pillar: Dialga (Adamant Orb) & Palkia (Lustrous Orb) post-League")],
    579: [(31, 31, "Distortion World Core: Giratina (Origin Forme, Lv 47)")],
    267: [(31, 31, "Sendoff Spring: Enamorus & gateway to Turnback Cave")],
    264: [(48, 22, "Stark Mountain Inner Chamber: Heatran (Lv 50) after Buck's quest")],
    283: [(8, 8, "Snowpoint Temple B5F: Regigigas (Lv 50), Regieleki & Regidrago")],
    261: [(16, 15, "Fullmoon Island: Cresselia & Lunar Wing")],
    321: [(16, 15, "Newmoon Island: Darkrai (Lv 50)")],
    274: [(16, 15, "Flower Paradise: Shaymin (Lv 30)")],
    510: [(31, 31, "Hall of Origin: Arceus (Lv 80)")],
}


def _safe_sinnoh_class(cls_id: int, bank: bytes) -> str:
    try:
        name = dialogue(message_words(bank, cls_id)).strip()
        if name:
            return name
    except Exception:
        pass
    return SINNOH_CLASS_FALLBACKS.get(cls_id, "Trainer")


def _safe_sinnoh_trainer_name(tid_1based: int, bank: bytes) -> str:
    try:
        name = sinnoh_trainers.trainer_name(message_words(bank, tid_1based)).strip()
        if name and name != "-":
            return name
    except Exception:
        pass
    return f"Trainer #{tid_1based}"


def _clean_article(text: str) -> str:
    """Turn 'a Super Potion' / 'an Ultra Ball' into 'Super Potion' / 'Ultra Ball'."""
    s = text.strip()
    s = re.sub(r"^(?:an?|the)\s+", "", s, flags=re.I)
    return s


def _gym_events(archive, zid, events):
    if zid in canalave.FLOORS:
        level = canalave.FLOORS.index(zid)
        lifts = [
            (x, z, canalave.FLOORS[target], 0, 0)
            for _, _, x, z, target, _, _, _ in canalave.platforms(archive, level)
            if target != level
        ]
        return {
            **events,
            "objects": [obj for obj in events["objects"] if obj[15] == level * 10],
            "warps": ([] if level else events["warps"]) + lifts,
        }
    if zid in hearthome.CLUE_ROOMS:
        # The matching door moves on each visit. Only the return door has a fixed destination.
        return {**events, "warps": events["warps"][:1]}
    if zid == hearthome.ENTRANCE:
        return {**events, "warps": [events["warps"][i] for i in (1, 3, hearthome.SHORTCUT)]}
    if zid == hearthome.GYM:
        return {**events, "warps": events["warps"][3:]}
    return events


def build_sinnoh_world(lk: GuideLookup) -> dict:
    sbounds: dict[str, dict] = json.loads(SINNOH_BOUNDS_PATH.read_text(encoding="utf-8"))
    sinnoh_overrides = sinnoh_trainers.load_unwritten_sinnoh_overrides()

    with zipfile.ZipFile(SINNOH_ZIP, "r") as zf:
        mf = json.loads(zf.read("manifest.json"))
        zones = mf["zones"]
        events = mf["events"]
        names = mf["names"]

        # Load field items & hidden items via canonical sinnoh_items functions!
        field_item_map = sinnoh_items.field_items(zf, mf, lk.sys_txt)
        hidden_item_map = sinnoh_items.hidden_items(zf, lk.sys_txt)

        # Load Honey Tree coordinates & Hidden Grotto entrances
        honey_locs = sinnoh_honey.locations(zf, mf)  # zone_id -> (idx, x, z, y)
        grotto_entrances: dict[int, list[tuple[int, int, int]]] = collections.defaultdict(list)
        for zid, header in enumerate(zones):
            for rec in events[header["events"]]["background"]:
                ev_id, _, gx, _, gz, *_ = rec
                if sinnoh_grotto.FIRST <= ev_id < sinnoh_grotto.FIRST + sinnoh_grotto.COUNT:
                    grotto_entrances[zid].append((ev_id - sinnoh_grotto.FIRST, gx, gz))

        # Load Platinum Reforged trainer data & names
        trdata = ndspy.narc.NARC(zf.read("trainers/trdata.narc")).files
        trpoke = ndspy.narc.NARC(zf.read("trainers/trpoke.narc")).files
        tr_names_bank = zf.read("messages/618.bin")
        tr_class_bank = zf.read("messages/619.bin")

        # Map Sinnoh NPC item/TM gifts by zone_id
        npc_gifts_by_zone: dict[int, list[tuple[int, int, str, bool]]] = collections.defaultdict(list)
        for zid, (obj_id, src_item, _receipt, _lines) in sinnoh_items.GIFTS.items():
            item_id = 1041 if zid == 79 else src_item
            is_tm = zid in sinnoh_items.TM_GIFTS
            item_name = lk.native_item_names[item_id] if item_id < len(lk.native_item_names) else f"Item #{item_id}"
            ev = events[zones[zid]["events"]]
            donor = next((o for o in ev["objects"] if o[0] == obj_id), None)
            if donor:
                npc_gifts_by_zone[zid].append((int(donor[12]), int(donor[13]), item_name, is_tm))

        # Helper to decode a Reforged field trainer (with Unwritten override support)
        def decode_sinnoh_trainer(old_id: int) -> dict | None:
            source = old_id + sinnoh_trainers.BLOCK
            if source >= len(trdata) or source >= len(trpoke):
                return None
            hdr = trdata[source]
            party_raw = trpoke[source]
            if len(hdr) != 20 or hdr[0] != 4 or not (1 <= hdr[3] <= 6):
                return None
            if len(party_raw) != hdr[3] * sinnoh_trainers.MEMBER.size:
                return None
            cls_id = int(hdr[1])
            if cls_id not in sinnoh_trainers.CLASSES:
                return None
            tid = UNWRITTEN_SINNOH_TRAINER_BASE + old_id - 1
            cls_name = _safe_sinnoh_class(cls_id, tr_class_bank)
            tname = _safe_sinnoh_trainer_name(old_id, tr_names_bank)
            is_double = hdr[16] == 2

            # If this trainer has an Unwritten handcrafted override, skip duplicating Gym/Galactic bosses
            # that already have full BattleSpread dossiers in the chapter!
            if old_id in sinnoh_overrides:
                return None

            mons = []
            for (
                packed,
                item_id,
                m1,
                m2,
                m3,
                m4,
                level,
                nature,
                traits,
                _pad,
                ivs,
                evs,
            ) in sinnoh_trainers.MEMBER.iter_unpack(party_raw):
                sp_id, fm = packed & 1023, packed >> 10
                m1, m2, m3, m4 = sinnoh_trainers.gym_moves(old_id, sp_id, (m1, m2, m3, m4))
                ab_slot = traits & 3
                sp_name, entry = lk.register_species_by_id(sp_id, fm)
                p_idx = personal_index_for(lk.n016, sp_id, fm)
                pdata = read_personal(bytes(lk.n016.files[p_idx]))
                ab_id = pdata["ability1"]
                if ab_slot == 1 and pdata["ability2"]:
                    ab_id = pdata["ability2"]
                elif ab_slot == 2 and pdata["ability_hidden"]:
                    ab_id = pdata["ability_hidden"]
                ab_name = lk.lk.ability_names[ab_id] if 0 < ab_id < len(lk.lk.ability_names) else ""
                it_name = lk.native_item_names[item_id] if 0 < item_id < len(lk.native_item_names) else ""
                if it_name in ("None", "-----"):
                    it_name = ""
                moves = [m for m in (lk.register_move_by_id(mv) for mv in (m1, m2, m3, m4)) if m]
                # Reorder IVs/EVs from HP,Atk,Def,Spe,SpA,SpD -> HP,Atk,Def,SpA,SpD,Spe
                iv_ord = [int(ivs[k]) for k in (0, 1, 2, 4, 5, 3)]
                ev_ord = [int(evs[k]) for k in (0, 1, 2, 4, 5, 3)]
                nat_i = int(nature) if nature < 25 else 0
                profile = [nat_i, *iv_ord, *ev_ord]
                easy_iv = [max(0, v - 8) for v in iv_ord]
                chal_iv = [min(31, v + 6) for v in iv_ord]
                chal_ev = [min(252, v + 32) for v in ev_ord]
                mons.append(
                    {
                        "species": sp_name,
                        "level": int(level),
                        "ability": ab_name,
                        "item": it_name if it_name else "None",
                        "itemKey": lk.item_key(it_name),
                        "moves": moves,
                        "training": {
                            "easy": [nat_i, *easy_iv, *([0] * 6)],
                            "normal": profile,
                            "challenge": [nat_i, *chal_iv, *chal_ev],
                        },
                    }
                )
            if not mons:
                return None
            levels = [m["level"] for m in mons]
            return {
                "tid": tid,
                "classId": cls_id,
                "className": cls_name,
                "name": tname,
                "minLv": min(levels),
                "maxLv": max(levels),
                "isDouble": is_double,
                "isHealer": False,
                "party": mons,
            }

        # Precompute Great Marsh zones (504..509 all live on matrix 240 and render on sinnoh_504!)
        GREAT_MARSH_ZONES = (504, 505, 506, 507, 508, 509)

        # Build global Sinnoh zone -> (area_name, anchor_id, floor_label) lookup for cross-area warps
        zone_to_folio: dict[int, tuple[str, str, str]] = {}
        for aname, zspecs in SINNOH_AREA_ZONES.items():
            anchor = f"v3-sinnoh-area-{_slug_area(aname)}"
            for zid_i, flbl_i in zspecs:
                if zid_i not in zone_to_folio:
                    zone_to_folio[zid_i] = (aname, anchor, flbl_i)
        for gmz in GREAT_MARSH_ZONES:
            zone_to_folio.setdefault(gmz, ("Great Marsh", "v3-sinnoh-area-great-marsh", "Full Marsh"))

        # Parse Sinnoh Matrix 0 for seamless outdoor route-to-route border warps
        raw_sm0 = zf.read("matrix/0.bin")
        sm0_has_z, _, sm0_w, sm0_h = struct.unpack_from("<4H", raw_sm0)
        sm0_n = sm0_w * sm0_h
        sm0_cids = struct.unpack_from(f"<{sm0_n}I", raw_sm0, 8)
        sm0_zids = struct.unpack_from(f"<{sm0_n}I", raw_sm0, 8 + 4 * sm0_n) if sm0_has_z else None
        sinnoh_grid: OutdoorGrid = {}
        if sm0_zids is not None:
            for idx, cid in enumerate(sm0_cids):
                if cid != 0xFFFFFFFF:
                    zi = int(sm0_zids[idx])
                    if zi in zone_to_folio:
                        sinnoh_grid[idx % sm0_w, idx // sm0_w] = (zi, zf.read(f"permissions/{cid}.per"))

        SINNOH_GYM_LABELS: dict[int, str] = {
            47: "Oreburgh Gym",
            67: "Eterna Gym",
            hearthome.ENTRANCE: "Hearthome Gym",
            133: "Veilstone Gym",
            122: "Pastoria Gym",
            35: "Canalave Gym",
            167: "Snowpoint Gym",
            154: "Sunyshore Gym",
        }
        SINNOH_PC_AREAS = {3, 6, 21}
        SINNOH_MART_AREAS = {22}
        SINNOH_GATE_AREAS = {31, 50, 53}
        sinnoh_outdoor_labels = {
            names[zones[z_i]["label"]].strip()
            for z_i in zone_to_folio
            if z_i < len(zones) and zones[z_i]["matrix"] == 0 and zones[z_i]["label"] < len(names)
        }

        areas: dict[str, dict] = {}
        total_items = 0
        total_hidden = 0
        total_trainers = 0

        for area_name, zone_specs in SINNOH_AREA_ZONES.items():
            layers: list[str] = []
            layer_labels: dict[str, str] = {}
            items_out: list[dict] = []
            hidden_out: list[dict] = []
            trainers_out: list[dict] = []
            pins: list[dict] = []
            notes: list[str] = []
            seen_tids: set[int] = set()
            seen_item_scripts: set[int] = set()
            seen_hidden_scripts: set[int] = set()
            zone_id_set = {zid for zid, _ in zone_specs}

            for zid, flabel in zone_specs:
                slug = f"sinnoh_{zid}"
                proj = sbounds.get(slug)
                if not proj:
                    continue
                layers.append(slug)
                layer_labels[slug] = flabel
                base_y = float(proj.get("baseY", 0.0))

                # Great Marsh aggregates events across all 6 marsh zones onto the single full-marsh canvas
                event_zids = GREAT_MARSH_ZONES if zid == 504 else (zid,)
                linked_folio_targets: set[str] = set()
                seen_warp_clusters: set[tuple[int, int, int]] = set()
                seen_interior_labels: set[str] = set()
                dest_pin_counts: collections.Counter[int] = collections.Counter()

                for ezid in event_zids:
                    source = canalave.GYM if ezid in canalave.FLOORS else ezid
                    ev = _gym_events(zf, ezid, events[zones[source]["events"]])
                    cur_label = names[zones[source]["label"]] if zones[source]["label"] < len(names) else ""

                    # 1. Field items (obj[1] == 87, 7000 <= scr <= 7332)
                    for obj in ev["objects"]:
                        scr = int(obj[5])
                        if obj[1] == 87 and scr in field_item_map and scr not in seen_item_scripts:
                            seen_item_scripts.add(scr)
                            _flag, item_id, raw_name = field_item_map[scr]
                            clean_name = _clean_article(raw_name)
                            is_tm = sinnoh_items.machine(item_id)
                            items_out.append(
                                {
                                    "name": clean_name,
                                    "label": clean_name,
                                    "qty": 1,
                                    "isTm": is_tm,
                                    "itemKey": lk.item_key(clean_name),
                                }
                            )
                            code = str(len(items_out))
                            pt = _project(proj, float(obj[12]), float(obj[13]), base_y)
                            if pt:
                                pins.append(
                                    {
                                        "k": "item",
                                        "map": slug,
                                        "c": code,
                                        "x": pt[0],
                                        "y": pt[1],
                                        "ax": pt[0],
                                        "ay": pt[1],
                                        "l": clean_name,
                                        "itemKey": lk.item_key(clean_name),
                                    }
                                )

                    # 2. NPC Item/TM Gifts in this zone
                    for gx, gz, gname, is_tm in npc_gifts_by_zone.get(ezid, ()):
                        items_out.append(
                            {
                                "name": gname,
                                "label": f"{gname} (NPC Gift)",
                                "qty": 1,
                                "isTm": is_tm,
                                "itemKey": lk.item_key(gname),
                                "npcGift": True,
                            }
                        )
                        code = str(len(items_out))
                        pt = _project(proj, float(gx), float(gz), base_y)
                        if pt:
                            pins.append(
                                {
                                    "k": "gift",
                                    "map": slug,
                                    "c": code,
                                    "x": pt[0],
                                    "y": pt[1],
                                    "ax": pt[0],
                                    "ay": pt[1],
                                    "l": f"NPC Gift: {gname}",
                                    "itemKey": lk.item_key(gname),
                                }
                            )

                    # 3. Hidden items (bg[1] == 2, entry in hidden_item_map)
                    for bg in ev["background"]:
                        if bg[1] != 2:
                            continue
                        entry_id = int(bg[0])
                        if entry_id not in hidden_item_map or entry_id in seen_hidden_scripts:
                            continue
                        seen_hidden_scripts.add(entry_id)
                        _item_id, qty, raw_name = hidden_item_map[entry_id]
                        clean_name = _clean_article(raw_name)
                        hidden_out.append(
                            {
                                "name": clean_name,
                                "qty": int(qty),
                                "itemKey": lk.item_key(clean_name),
                            }
                        )
                        code = f"H{len(hidden_out)}"
                        pt = _project(proj, float(bg[2]), float(bg[4]), base_y)
                        if pt:
                            pins.append(
                                {
                                    "k": "hidden",
                                    "map": slug,
                                    "c": code,
                                    "x": pt[0],
                                    "y": pt[1],
                                    "ax": pt[0],
                                    "ay": pt[1],
                                    "l": f"{clean_name}" + (f" x{qty}" if qty > 1 else ""),
                                    "itemKey": lk.item_key(clean_name),
                                }
                            )

                    # 4. Field/Gym/Galactic/Dungeon Trainers
                    for obj in ev["objects"]:
                        scr = int(obj[5])
                        if (
                            obj[3] in TRAINER_TYPES
                            and (obj[4] in (0, 421, 448, 509, 567, 655) or trainer_hours(obj[4]))
                            and 3000 <= scr < 3000 + sinnoh_trainers.BLOCK - 1
                        ):
                            old_id = scr - 2999
                            wtr = decode_sinnoh_trainer(old_id)
                            if not wtr or wtr["tid"] in seen_tids:
                                continue
                            seen_tids.add(wtr["tid"])
                            trainers_out.append(wtr)
                            code = f"T{len(trainers_out)}"
                            pt = _project(proj, float(obj[12]), float(obj[13]), base_y)
                            if pt:
                                pins.append(
                                    {
                                        "k": "trainer",
                                        "map": slug,
                                        "c": code,
                                        "x": pt[0],
                                        "y": pt[1],
                                        "ax": pt[0],
                                        "ay": pt[1],
                                        "l": f"{wtr['className']} {wtr['name']}",
                                        "tid": wtr["tid"],
                                    }
                                )

                    # 5. Honey Tree in this zone
                    if ezid in honey_locs:
                        _hidx, hx, hz, _hy = honey_locs[ezid]
                        pt = _project(proj, float(hx), float(hz), base_y)
                        if pt:
                            pins.append(
                                {
                                    "k": "static",
                                    "map": slug,
                                    "c": "★",
                                    "x": pt[0],
                                    "y": pt[1],
                                    "ax": pt[0],
                                    "ay": pt[1],
                                    "l": "Honey Tree (Slather Honey for Munchlax, Heracross, Combee & more)",
                                }
                            )
                        notes.append("Honey Tree located on this route (slather Honey to attract rare tree encounters).")

                    # 6. Hidden Grotto entrances
                    for gidx, gx, gz in grotto_entrances.get(ezid, ()):
                        pt = _project(proj, float(gx), float(gz), base_y)
                        if pt:
                            pins.append(
                                {
                                    "k": "static",
                                    "map": slug,
                                    "c": "G",
                                    "x": pt[0],
                                    "y": pt[1],
                                    "ax": pt[0],
                                    "ay": pt[1],
                                    "l": f"Hidden Grotto Entrance #{gidx + 1}",
                                }
                            )

                    # 7. Trades, Static Legendaries & Unwritten Sinnoh Placements
                    for tx, tz, lbl in SINNOH_TRADES_BY_ZONE.get(ezid, ()):
                        pt = _project(proj, float(tx), float(tz), base_y)
                        if pt:
                            pins.append({"k": "trade", "map": slug, "c": "★", "x": pt[0], "y": pt[1], "ax": pt[0], "ay": pt[1], "l": lbl})
                        notes.append(lbl)

                    for sx, sz, lbl in SINNOH_STATICS_BY_ZONE.get(ezid, ()):
                        pt = _project(proj, float(sx), float(sz), base_y)
                        if pt:
                            pins.append({"k": "static", "map": slug, "c": "★", "x": pt[0], "y": pt[1], "ax": pt[0], "ay": pt[1], "l": lbl})
                        notes.append(lbl)

                    # 8. Complete warps, gates, Gyms, PokéCenters, PokéMarts, named buildings, and multi-floor stairs
                    for wx, wz, dest_z in _door_centers(ev["warps"]):
                        if dest_z == ezid or (dest_z >= len(zones) and dest_z not in canalave.FLOORS):
                            continue
                        dest_zone = zones[canalave.GYM if dest_z in canalave.FLOORS else dest_z]
                        dest_area = int(dest_zone["area"])
                        resolved_z = dest_z
                        # Follow gatehouses through to the actual area on the other side
                        if dest_z not in zone_to_folio and dest_area in SINNOH_GATE_AREAS:
                            dev = events[dest_zone["events"]]
                            other = next(
                                (w[2] for w in dev["warps"] if w[2] != ezid and w[2] != dest_z and w[2] < len(zones)),
                                None,
                            )
                            if other is not None:
                                resolved_z = other
                        cluster = (resolved_z, int(round(wx / 6.0)), int(round(wz / 6.0)))
                        lift = ezid in canalave.FLOORS and resolved_z in canalave.FLOORS
                        if not lift and (cluster in seen_warp_clusters or dest_pin_counts[resolved_z] >= 3):
                            continue
                        pt = _project(proj, float(wx), float(wz), base_y)
                        if not pt:
                            continue

                        pin: dict | None = None
                        if resolved_z in SINNOH_GYM_LABELS and ezid == zone_specs[0][0]:
                            lbl = SINNOH_GYM_LABELS[resolved_z]
                            if lbl not in seen_interior_labels:
                                seen_interior_labels.add(lbl)
                                pin = {
                                    "k": "interior",
                                    "map": slug,
                                    "c": "G",
                                    "x": pt[0],
                                    "y": pt[1],
                                    "ax": pt[0],
                                    "ay": pt[1],
                                    "l": lbl,
                                }
                                if resolved_z in zone_id_set and f"sinnoh_{resolved_z}" in sbounds:
                                    pin["targetMap"] = f"sinnoh_{resolved_z}"
                                elif resolved_z in zone_to_folio:
                                    pin["th"] = zone_to_folio[resolved_z][1]
                        elif dest_area in SINNOH_PC_AREAS and dest_z not in zone_to_folio:
                            if "Pokémon Center" not in seen_interior_labels:
                                seen_interior_labels.add("Pokémon Center")
                                pin = {
                                    "k": "interior",
                                    "map": slug,
                                    "c": "P",
                                    "x": pt[0],
                                    "y": pt[1],
                                    "ax": pt[0],
                                    "ay": pt[1],
                                    "l": "Pokémon Center",
                                }
                        elif dest_area in SINNOH_MART_AREAS and dest_z not in zone_to_folio:
                            if "Poké Mart" not in seen_interior_labels:
                                seen_interior_labels.add("Poké Mart")
                                pin = {
                                    "k": "interior",
                                    "map": slug,
                                    "c": "M",
                                    "x": pt[0],
                                    "y": pt[1],
                                    "ax": pt[0],
                                    "ay": pt[1],
                                    "l": "Poké Mart",
                                }
                        elif resolved_z in zone_id_set and f"sinnoh_{resolved_z}" in sbounds:
                            arrow = _dir_arrow(pt[0], pt[1])
                            target_lbl = dict(zone_specs)[resolved_z]
                            if lift:
                                arrow = "↑" if resolved_z > ezid else "↓"
                            if {ezid, resolved_z} == {hearthome.ENTRANCE, hearthome.GYM}:
                                target_lbl += " (Relic Badge shortcut)"
                            pin = {
                                "k": "warp",
                                "map": slug,
                                "c": arrow,
                                "x": pt[0],
                                "y": pt[1],
                                "ax": pt[0],
                                "ay": pt[1],
                                "l": f"{arrow} {target_lbl}",
                                "targetMap": f"sinnoh_{resolved_z}",
                            }
                        elif resolved_z in zone_to_folio:
                            target_area, target_anchor, _flbl = zone_to_folio[resolved_z]
                            if target_area != area_name:
                                arrow = _dir_arrow(pt[0], pt[1])
                                linked_folio_targets.add(target_area)
                                pin = {
                                    "k": "warp",
                                    "map": slug,
                                    "c": arrow,
                                    "x": pt[0],
                                    "y": pt[1],
                                    "ax": pt[0],
                                    "ay": pt[1],
                                    "l": f"{arrow} {target_area}",
                                    "th": target_anchor,
                                }
                        else:
                            rz_label_id = zones[resolved_z]["label"]
                            dest_name = names[rz_label_id].strip() if rz_label_id < len(names) else ""
                            if (
                                dest_name
                                and dest_name != cur_label
                                and dest_name not in sinnoh_outdoor_labels
                                and dest_name not in seen_interior_labels
                            ):
                                seen_interior_labels.add(dest_name)
                                pin = {
                                    "k": "interior",
                                    "map": slug,
                                    "c": "B",
                                    "x": pt[0],
                                    "y": pt[1],
                                    "ax": pt[0],
                                    "ay": pt[1],
                                    "l": dest_name,
                                }
                        if pin is not None and pin not in pins:
                            seen_warp_clusters.add(cluster)
                            dest_pin_counts[resolved_z] += 1
                            pins.append(pin)

                # 9. Seamless outdoor Matrix-0 border connections to adjacent Sinnoh areas
                if zid < len(zones) and zones[zid]["matrix"] == 0:
                    for nzid, (bx, bz, arrow) in _matrix_crossings(sinnoh_grid, zid).items():
                        target = zone_to_folio.get(nzid)
                        if not target or target[0] == area_name or target[0] in linked_folio_targets:
                            continue
                        pt = _project(proj, bx, bz, base_y)
                        if not pt:
                            continue
                        linked_folio_targets.add(target[0])
                        pins.append(
                            {
                                "k": "warp",
                                "map": slug,
                                "c": arrow,
                                "x": pt[0],
                                "y": pt[1],
                                "ax": pt[0],
                                "ay": pt[1],
                                "l": f"{arrow} {target[0]}",
                                "th": target[1],
                            }
                        )

            total_items += len(items_out)
            total_hidden += len(hidden_out)
            total_trainers += len(trainers_out)
            notes = list(dict.fromkeys(notes))
            areas[area_name] = {
                "layers": layers,
                **({"layerLabels": layer_labels} if len(layers) > 1 and layer_labels else {}),
                "items": items_out,
                "hidden": hidden_out,
                "trainers": trainers_out,
                "pins": _deoverlap_pins(pins),
                **({"notes": notes} if notes else {}),
            }

    print(
        f"[sinnoh-world] Exported {len(areas)} areas: "
        f"{total_items} items/gifts, {total_hidden} hidden items, {total_trainers} trainers"
    )
    return {
        "frames": _make_frames(sbounds),
        "areas": areas,
    }


# ---------------------------------------------------------------------------
# 3. JOHTO EXTRA TRAINERS EXPORT
# ---------------------------------------------------------------------------

def build_johto_extras(lk: GuideLookup) -> dict[str, list[dict]]:
    raw = json.loads((ROOT / "data/unwritten/johto_extra_trainers.json").read_text(encoding="utf-8"))
    raw.extend(t for t in gym_partners() if "zone" in t)
    by_zone: dict[str, list[dict]] = collections.defaultdict(list)
    for tr in raw:
        cls_name = kr.TRAINER_CLASSES.get(int(tr["trainer_class"]), (0, "Trainer"))[1]
        wtr = _build_json_trainer(lk, tr, cls_name)
        by_zone[f"zone-{int(tr['zone'])}"].append(wtr)
    return dict(sorted(by_zone.items()))


# ---------------------------------------------------------------------------
# 4. SYNC SINNOH REMATCH BOSSES (13 Battleground + League Rematches)
# ---------------------------------------------------------------------------

def sync_sinnoh_rematch_bosses(lk: GuideLookup) -> int:
    st = json.loads((ROOT / "data/unwritten/sinnoh_trainers.json").read_text(encoding="utf-8"))
    existing: list[dict] = json.loads(SINNOH_BOSSES_PATH.read_text(encoding="utf-8"))
    seen_tids = {int(b["tid"]) for b in existing}
    added = 0

    def build_boss_mon(m: dict) -> dict:
        sp = lk.register_species(str(m["species"]), int(m.get("form", 0)))
        item = str(m.get("item") or "None")
        moves = [lk.register_move(mv) for mv in m.get("moves", ()) if mv]
        return {
            "species": sp,
            "level": int(m["level"]),
            "ability": str(m.get("ability") or ""),
            "item": item,
            "itemKey": lk.item_key(item),
            "moves": moves,
            "training": {
                "easy": [0, 15, 15, 15, 15, 15, 15, 0, 0, 0, 0, 0, 0],
                "normal": [0, 26, 26, 26, 26, 26, 26, 48, 48, 48, 48, 48, 48],
                "challenge": [0, 31, 31, 31, 31, 31, 31, 84, 84, 84, 84, 84, 84],
            },
        }

    for idx, row in enumerate(st.get("rematches", ()), 1):
        tid = int(row["id"])
        if tid in seen_tids:
            continue
        mons = [build_boss_mon(m) for m in row["pokemon"]]
        chal_mons = [build_boss_mon(m) for m in row["challenge_pokemon"]] if row.get("challenge_pokemon") else None
        rec = {
            "tid": tid,
            "kind": "story",
            "gymOrder": 20 + idx,
            "cap": int(row["cap"]),
            "name": str(row["name"]),
            "location": str(row.get("location", "Battleground")),
            "badge": "Rematch",
            "mons": mons,
            **({"challengeMons": chal_mons} if chal_mons else {}),
        }
        existing.append(rec)
        seen_tids.add(tid)
        added += 1

    if added:
        SINNOH_BOSSES_PATH.write_text(json.dumps(existing, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"[sinnoh-bosses] Added {added} rematch bosses -> {SINNOH_BOSSES_PATH} (total {len(existing)})")
    return added


def main() -> int:
    lk = GuideLookup()

    kanto = build_kanto_world(lk)
    OUT_KANTO.write_text(json.dumps(kanto, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    k_tr = sum(len(a["trainers"]) for a in kanto["areas"].values())
    k_pins = sum(len(a["pins"]) for a in kanto["areas"].values())
    print(
        f"[kanto-world] Wrote {OUT_KANTO} ({OUT_KANTO.stat().st_size / 1024:.1f} KiB): "
        f"{len(kanto['frames'])} frames, {len(kanto['areas'])} areas, {k_tr} trainers, {k_pins} pins"
    )

    sinnoh = build_sinnoh_world(lk)
    area_items = list(sinnoh["areas"].items())
    mid = len(area_items) // 2
    part_a_areas = dict(area_items[:mid])
    part_b_areas = dict(area_items[mid:])
    part_a_layers = {l for a in part_a_areas.values() for l in a["layers"]}
    part_b_layers = {l for a in part_b_areas.values() for l in a["layers"]}
    sinnoh_a = {"frames": {k: v for k, v in sinnoh["frames"].items() if k in part_a_layers}, "areas": part_a_areas}
    sinnoh_b = {"frames": {k: v for k, v in sinnoh["frames"].items() if k in part_b_layers}, "areas": part_b_areas}
    OUT_SINNOH_A.write_text(json.dumps(sinnoh_a, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    OUT_SINNOH_B.write_text(json.dumps(sinnoh_b, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    s_pins = sum(len(a["pins"]) for a in sinnoh["areas"].values())
    print(
        f"[sinnoh-world] Wrote {OUT_SINNOH_A.name} ({OUT_SINNOH_A.stat().st_size / 1024:.1f} KiB) & "
        f"{OUT_SINNOH_B.name} ({OUT_SINNOH_B.stat().st_size / 1024:.1f} KiB): "
        f"{len(sinnoh['frames'])} frames, {len(sinnoh['areas'])} areas, {s_pins} pins"
    )

    johto_extras = build_johto_extras(lk)
    OUT_JOHTO_EXTRAS.write_text(json.dumps(johto_extras, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    j_cnt = sum(len(v) for v in johto_extras.values())
    print(
        f"[johto-extras] Wrote {OUT_JOHTO_EXTRAS} ({OUT_JOHTO_EXTRAS.stat().st_size / 1024:.1f} KiB): "
        f"{j_cnt} trainers across {len(johto_extras)} Johto zones"
    )

    sync_sinnoh_rematch_bosses(lk)
    lk.save_unwritten_data_if_changed()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
