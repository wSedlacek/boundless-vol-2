"""Optional first meetings. The later story battles retain their own flags."""
from dataclasses import dataclass
import struct


@dataclass(frozen=True)
class Guest:
    name: str
    source: int
    model: int
    zone: int
    x: int
    z: int
    lines: tuple[str, str, str]


# Lore-grounded Act I visitors only: each adult Gym Leader has an explicit,
# in-character reason to visit that exact Unova landmark (Valerie from Kalos for
# Elesa's Nimbasa show; Clemont from Lumiose City to study Chargestone Cave).
GUESTS = {
    1341: Guest("Valerie", 823, 8323, 385, 15, 32, (
        "I came from Kalos for Elesa's show,\nthen wandered into this quiet wood.",
        "Such graceful footwork!",
        "The light through these leaves will\nmake a lovely pattern for a gown.",
    )),
    1342: Guest("Clemont", 868, 8331, 331, 121, 365, (
        "I traveled from Lumiose City to\nstudy Chargestone Cave's current!",
        "My meter went off the scale!",
        "Even back in Kalos, I've never\nseen magnetic stones like these.",
    )),
}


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
