"""Optional Act I cameo meetings, loaded from `data/unwritten/story/cameos.json` (single source of truth)."""
from __future__ import annotations

from dataclasses import dataclass
import struct

from tools.unwritten.story_dialogue import STORY_DATA_DIR, load_story_json

CAMEOS_JSON_PATH = STORY_DATA_DIR / "cameos.json"


@dataclass(frozen=True)
class Guest:
    name: str
    source: int
    model: int
    zone: int
    x: int
    z: int
    lines: tuple[str, str, str]


def _load_guests() -> dict[int, Guest]:
    doc = load_story_json("cameos.json")
    out: dict[int, Guest] = {}
    for entry in doc["guests"]:
        lines = tuple(entry["lines"])
        if len(lines) != 3:
            raise ValueError(f"Guest {entry['name']} must have exactly 3 dialogue lines")
        out[int(entry["trainer_id"])] = Guest(
            name=str(entry["name"]),
            source=int(entry["source"]),
            model=int(entry["model"]),
            zone=int(entry["zone"]),
            x=int(entry["x"]),
            z=int(entry["z"]),
            lines=(lines[0], lines[1], lines[2]),
        )
    return out


GUESTS: dict[int, Guest] = _load_guests()


def place_guests(entities, zones, zone_struct):
    for tid, guest in GUESTS.items():
        index = zone_struct.unpack_from(zones, guest.zone * zone_struct.size)[12]
        blob = entities[index]
        size, bg, count, warps, triggers = struct.unpack_from("<IBBBB", blob)
        start = 8 + bg * 20
        end = start + count * 36
        actors = list(struct.iter_unpack("<12HIHHi", blob[start:end]))
        if any(a[-3:-1] == (guest.x, guest.z) for a in actors):
            raise ValueError(f"Occupied guest tile for {guest.name}")
        uid = max(a[0] for a in actors) + 1
        actor = struct.pack("<12HIHHi", uid, guest.model, 0, 1, 0, 3000 + tid,
                            1, 0, 0, 0, 0, 0, 0, guest.x, guest.z, 0)
        header = struct.pack("<IBBBB", size + len(actor), bg, count + 1, warps, triggers)
        entities[index] = header + blob[8:end] + actor + blob[end:]
