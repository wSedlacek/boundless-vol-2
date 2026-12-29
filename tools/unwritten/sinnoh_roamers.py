"""Release Sinnoh roamers into independent persistent encounter records."""

import struct

from tools.unwritten.unwritten_layout import (
    UNWRITTEN_SINNOH_ZONE_BASE,
    UNWRITTEN_MOLTRES_STATE,
    UNWRITTEN_ZAPDOS_STATE,
    UNWRITTEN_ARTICUNO_STATE,
)

BIRDS = (
    (UNWRITTEN_MOLTRES_STATE, 342),
    (UNWRITTEN_ZAPDOS_STATE, 343),
    (UNWRITTEN_ARTICUNO_STATE, 344),
)


def start_roamer(sb, work, route):
    sb.work_set_const(work, 1)
    sb.work_set_const(work + 1, UNWRITTEN_SINNOH_ZONE_BASE + route)
    sb.emit(struct.pack("<3H", 0xCB, work + 2, 0x3FFF))
    sb.work_set_const(work + 3, 0)
    sb.work_set_const(work + 4, 0)
