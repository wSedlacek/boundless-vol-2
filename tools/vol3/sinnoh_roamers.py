"""Release Sinnoh roamers into independent persistent encounter records."""

import struct

from tools.vol3.vol3_layout import (
    VOL3_SINNOH_ZONE_BASE,
    VOL3_MOLTRES_STATE,
    VOL3_ZAPDOS_STATE,
    VOL3_ARTICUNO_STATE,
)

BIRDS = (
    (VOL3_MOLTRES_STATE, 342),
    (VOL3_ZAPDOS_STATE, 343),
    (VOL3_ARTICUNO_STATE, 344),
)


def start_roamer(sb, work, route):
    sb.work_set_const(work, 1)
    sb.work_set_const(work + 1, VOL3_SINNOH_ZONE_BASE + route)
    sb.emit(struct.pack("<3H", 0xCB, work + 2, 0x3FFF))
    sb.work_set_const(work + 3, 0)
    sb.work_set_const(work + 4, 0)
