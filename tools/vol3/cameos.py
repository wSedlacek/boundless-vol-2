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


# The four unused trainer slots immediately before the relocated trainer bank.
GUESTS = {
    1340: Guest("Tierno", 820, 8321, 319, 752, 634, (
        "I'm Tierno! Can you keep up with\nmy dance team?",
        "Whoa! I missed a step!",
        "Spinda never dances the same way\ntwice. I love that!",
    )),
    1341: Guest("Valerie", 823, 8323, 158, 47, 39, (
        "See the patterns in the sand?\nMy Sylveon made those.",
        "Such graceful footwork!",
        "I think I'll sew that pattern\ninto my next dress.",
    )),
    1342: Guest("Clemont", 868, 8331, 331, 138, 377, (
        "I'm measuring how much power\nHeliolisk can store. Care to help?",
        "My meter went off the scale!",
        "Next time I'll bring a bigger meter.",
    )),
    1343: Guest("Korrina", 869, 8329, 337, 111, 250, (
        "I left my skates at the foot of\nthe hill. Let's train together!",
        "You knocked me off balance!",
        "Hawlucha can land on a rail.\nI'm still working on it!",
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
