"""Veilstone's rail markers and the individual props from Reforged's gym model."""

import struct

from tools.unwritten import hgss_to_bw2_map as maps

ZONE = 133
TAG = 0x5B00
BAGS = ((12, 27), (10, 18), (18, 18), (15, 21), (22, 23))
TIRES = ((8, 25), (11, 18), (16, 21), (20, 21), (26, 19), (23, 14))


def layout(overlay):
    bags = tuple(struct.iter_unpack("<2I", overlay[10484:10524]))
    tires = tuple(struct.iter_unpack("<2I", overlay[10568:10616]))
    rows = [overlay[12489 + i * 33 : 12489 + i * 33 + 32] for i in range(32)]
    if bags != BAGS or tires != TIRES or any(rows[z][x] not in b"-+|" for x, z in bags):
        raise ValueError("Unexpected Veilstone rail layout")
    return b"".join(rows) + bytes(v for pair in bags + tires for v in pair) + bytes(2)


def _tyres(model, start):
    # The backdrop combines the two stacks behind Maylene in one display
    # list. Keep the left stack's strips and center them on one grid tile.
    shapes = start + struct.unpack_from("<I", model, start + 12)[0]
    count = model[shapes + 1]
    shape = shapes + struct.unpack_from("<I", model, shapes + 16 + 4 * count + 4)[0]
    off, size = struct.unpack_from("<II", model, shape + 8)
    at = shape + off
    end = at + size
    groups = []
    while at < end:
        ops = model[at : at + 4]
        at += 4
        for op in ops:
            n = {0: 0, 0x20: 4, 0x22: 4, 0x23: 8, 0x25: 4, 0x28: 4, 0x40: 4, 0x41: 0}[
                op
            ]
            if op == 0x40:
                groups.append([])
            if op:
                groups[-1].append((op, model[at : at + n]))
            at += n
    if len(groups) != 17 or at != end:
        raise ValueError("Unexpected Veilstone tire geometry")
    commands = []
    for group in groups:
        if (
            next(struct.unpack_from("<h", arg)[0] for op, arg in group if op == 0x23)
            > 0
        ):
            continue
        for op, arg in group:
            if op in (0x23, 0x25):
                struct.pack_into(
                    "<h", arg, 0, struct.unpack_from("<h", arg)[0] + 72 * 64
                )
                if op == 0x23:
                    struct.pack_into(
                        "<h", arg, 4, struct.unpack_from("<h", arg, 4)[0] + 210 * 64
                    )
            commands.append((op, arg))
    raw = bytearray()
    for i in range(0, len(commands), 4):
        block = commands[i : i + 4]
        raw.extend(bytes(op for op, _ in block).ljust(4, b"\0"))
        raw.extend(b"".join(args for _, args in block))
    if not 0 < len(raw) <= size:
        raise ValueError("Invalid tire display list")
    model[shape + off : end] = raw.ljust(size, b"\0")


def _prop(raw, pieces):
    model = bytearray(raw)
    block = struct.unpack_from("<I", model, 16)[0]
    start = block + struct.unpack_from("<I", model, block + 28)[0]
    sbc, materials = struct.unpack_from("<II", model, start + 4)
    commands = bytearray.fromhex("26000000000200010b")
    for idx in pieces:
        pair = bytes((4, idx, 5, idx))
        if pair not in model[start + sbc : start + materials]:
            raise ValueError("Missing boxing gym shape")
        commands.extend(pair)
    commands.extend((0x2B, 1))
    model[start + sbc : start + materials] = commands.ljust(materials - sbc, b"\0")
    if pieces == (1,):
        _tyres(model, start)
    return bytes(model)


def bundle(raw, ids):
    parsed = maps.parse_bw2_prop_bundle(raw)
    model = parsed["model_blobs"][parsed["resource_ids"].index(ids.index(286))]
    return maps.append_models_to_prop_bundle(
        raw,
        [
            (len(ids) + i, _prop(model, shapes))
            for i, shapes in enumerate(((9, 12), (10, 13), (1,)))
        ],
    )


def install(archive, data, lands, locations, first):
    _, _, _, (index,) = locations[data["zones"][ZONE]["matrix"]]
    model, grid, props = maps.unpack_bw2_wb_chunk(lands[index - first])
    items = maps.unpack_bw2_props(props)
    base = len(data["prop_models"])
    for i, (x, z) in enumerate(BAGS + TIRES):
        kind = (1, 0, 1, 0, 1)[i] if i < 5 else 2
        items.append(
            dict(
                resource_id=base + kind,
                x=(x * 16 - 248) * 4096,
                y=(54 if i < 5 else 0) * 4096,
                z=(248 - z * 16) * 4096,
                rotation_y=TAG + i,
            )
        )
    rails = archive.read("veilstone.bin")
    if len(grid) != 8196 or len(rails) != 1048:
        raise ValueError("Unexpected Veilstone gym chunk")
    lands[index - first] = maps.pack_bw2_wb_chunk(
        model,
        grid + b"BAGS" + rails,
        maps.pack_bw2_props(items),
        strip_embedded_tex=False,
    )
