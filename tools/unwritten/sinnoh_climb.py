"""Rock Climb interactions at the two walkable ends of each Reforged wall."""

import struct
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.sinnoh_lakes import ICICLE
from tools.unwritten.sinnoh_twinleaf import OPENING
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_LT,
    CMP_NE,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
    DIR_DOWN,
)


def spans(tiles):
    for (x, z), kind in tiles.items():
        dx, dz = (0, 1) if kind == 0x4B else (1, 0)
        if tiles.get((x - dx, z - dz)) == kind:
            continue
        u, v = x, z
        while tiles.get((u, v)) == kind:
            u += dx
            v += dz
        yield (x - dx, z - dz), (u, v), (dx, dz)


def walls(archive, data):
    result = {}
    chunks = {}
    for zone in data["zones"]:
        matrix = zone["matrix"]
        if matrix >= len(data["matrices"]) or matrix in result:
            continue
        raw = archive.read(f"matrix/{matrix}.bin")
        shared, _, width, height = struct.unpack_from("<4H", raw)
        size = width * height
        owners = struct.unpack_from(f"<{size}I", raw, 8 + 4 * size) if shared else None
        tiles = {}
        for cell, (chunk,) in enumerate(
            struct.iter_unpack("<I", raw[8 : 8 + 4 * size])
        ):
            if chunk == 0xFFFFFFFF or (owners and owners[cell] in (0, 0xFFFFFFFF)):
                continue
            if chunk not in chunks:
                permissions = archive.read(f"permissions/{chunk}.per")
                chunks[chunk] = [
                    (j % 32, j // 32, k)
                    for j, k in enumerate(permissions[::2])
                    if k in (0x4B, 0x4C)
                ]
            for x, z, k in chunks[chunk]:
                tiles[(32 * (cell % width) + x, 32 * (cell // width) + z)] = k
        result[matrix] = owners, width, list(spans(tiles))
    return result


def install(body, text, table, floor, zone, layout, zone_base):
    owners, width, runs = layout
    first = struct.unpack_from("<H", text, 2)[0]
    count = 0
    for a, b, (dx, dz) in runs:
        if floor(*a) is None or floor(*b) is None:
            continue
        for (x, z), (u, v), step in ((a, b, 1), (b, a, -1)):
            if owners and owners[z // 32 * width + x // 32] != zone:
                continue
            target = owners[v // 32 * width + u // 32] if owners else zone
            if target in (0, 0xFFFFFFFF):
                continue
            direction = (
                (DIR_RIGHT if dx else DIR_DOWN)
                if step == 1
                else (DIR_LEFT if dx else DIR_UP)
            )

            def climb(sb):
                sb.actors_pause()
                sb.work_cmp_const(OPENING, ICICLE)
                sb.jump_if(CMP_LT, "locked")
                sb.emit(struct.pack("<4H", 0xB8, 1178, 1, 0x8010))
                sb.work_cmp_const(0x8010, 1)
                sb.jump_if(CMP_NE, "locked")
                sb.confirm(first + 1, "done")
                sb.actors_unpause()
                sb.map_change_core(
                    zone_base + target,
                    u,
                    round(floor(u, v) / 16) & 0xFFFF,
                    v,
                    direction,
                )
                sb.halt()
                sb.label("locked")
                sb.narrate(first)
                sb.label("done")
                end(sb)

            body, script, _ = append_script_entry(body, climb)
            table["bgs"].append(
                struct.pack(
                    "<4H3i",
                    script,
                    0,
                    (0, 3, 2, 1)[direction],
                    0,
                    x + step * dx,
                    z + step * dz,
                    round(floor(x, z)),
                )
            )
            count += 1
    if count:
        text = patch_gen5_dialogue_table(
            text,
            {
                first: "The wall is steep. You need Rock Climb\nand the Icicle Badge.",
                first + 1: "Use Rock Climb?",
            },
        )
    return body, text, count
