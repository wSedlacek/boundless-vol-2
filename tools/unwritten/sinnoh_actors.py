"""Convert Platinum movement models to native twelve-frame field actors."""

from collections import Counter
import struct

from tools.unwritten import hgss_to_bw2_map as maps

ACTOR_BASE = 11000
BERRY_TREE = 283
ACTOR_COUNT = BERRY_TREE + 64 * 3
LARGE_LEGENDS = (154, 155, 156, 160)
SHADOW_DOWN, SHADOW_RIGHT = 274, 275
RETURN_RIFT = 267
LARGE_ACTORS = (*LARGE_LEGENDS, RETURN_RIFT, 184, 203, 230, SHADOW_DOWN, SHADOW_RIGHT)
# Keep temporary actors clear of sequential NPC, obstacle and pickup IDs.
SCENE_ACTOR_BASE = 220
BARRY = ACTOR_BASE + 148
ROWAN = ACTOR_BASE + 99
DAWN = ACTOR_BASE + 97


def walk_frames(sheet):
    # Platinum repeats the standing frame between the two feet in each direction.
    frames = {int(name.rsplit(".", 1)[1]): params for name, params, _ in sheet.textures}
    data = bytearray()
    for direction in range(4):
        for pose in (1, 2, 4):
            params = frames[4 * direction + pose]
            if params >> 16 not in (0x2D20, 0x3120):
                raise ValueError("Unexpected Platinum actor texture format")
            offset, size = maps._nitro_tex_slice(params)
            data.extend(sheet.texels[offset : offset + size])
    if len(data) == 6144 and len(sheet.palette_data) == 32:
        return bytes(data), sheet.palette_data
    if len(data) != 12288 or len(sheet.palette_data) != 64:
        raise ValueError("Invalid Platinum walking sheet")

    # The BW2 billboard uses four-bit pixels. Keep index zero transparent,
    # and merge the least costly pairs in the larger protagonist palettes.
    palette = [color for (color,) in struct.iter_unpack("<H", sheet.palette_data)]
    colors = [tuple(c >> shift & 31 for shift in (0, 5, 10)) for c in palette]
    counts = Counter(data)
    counts.pop(0, None)
    mapping = list(range(len(palette)))
    while len(counts) > 15:
        _, old, new = min(
            (
                counts[i]
                * sum((a - b) ** 2 for a, b in zip(colors[i], colors[j], strict=True)),
                i,
                j,
            )
            for i in counts
            for j in counts
            if i != j
        )
        counts[new] += counts.pop(old)
        mapping = [new if i == old else i for i in mapping]
    kept = [0, *sorted(counts)]
    indices = bytes(kept.index(mapping[i]) for i in data)
    packed = bytes(
        lo | hi << 4 for lo, hi in zip(indices[::2], indices[1::2], strict=True)
    )
    return packed, b"".join(struct.pack("<H", palette[i]) for i in kept).ljust(
        32, b"\0"
    )


def distortion_rift():
    """The permanent crossing between Sinjoh and Spear Pillar."""
    from math import atan2, hypot, sin

    palette = struct.pack("<9H", 0, 0x0801, 0x2408, 0x480E, 0x6415, 0x3C1F, 0x1DDF, 0x7EBF, 0x7FFF)
    pixels = bytearray(64 * 64)
    for y in range(64):
        for x in range(64):
            u, v = x - 31.5, (y - 50) * 2.6
            angle = atan2(v, u)
            radius = hypot(u, v) / 14.8
            wave = sin(5 * angle + 9 * radius - 3)
            edge = radius + 0.055 * wave + 0.035 * sin(11 * angle + 3)
            if edge < 0.88:
                color = 1 + int((wave + 1) * 2 * radius)
            elif edge < 1:
                color = 5 + int(1.5 * (1 + sin(angle * 3 - 3)))
            elif edge < 1.18 and wave > 0.92:
                color = 8
            else:
                continue
            pixels[y * 64 + x] = color
    frame = bytes(a | b << 4 for a, b in zip(pixels[::2], pixels[1::2]))
    return frame * 12 + palette.ljust(32, b"\0")


def giratina_shadows(model):
    """Project Reforged's untextured XZ shadow mesh onto a native actor cell."""
    from PIL import Image, ImageDraw

    if model[52:66] != b"gira_shadow01c" or len(model) != 1188:
        raise ValueError("Unexpected Giratina shadow model")
    offset, size = struct.unpack_from("<II", model, 360)
    stream = memoryview(model)[352 + offset : 352 + offset + size]
    faces = []
    pos = 0
    x = z = 0
    while pos < len(stream):
        commands = stream[pos : pos + 4]
        pos += 4
        for command in commands:
            if not command:
                continue
            if command == 0x40:
                mode = stream[pos]
                vertices = []
            elif command == 0x41:
                if mode == 3:
                    for i in range(0, len(vertices) - 2, 2):
                        faces.append([vertices[i + j] for j in (0, 1, 3, 2)])
                elif mode in (0, 1):
                    width = mode + 3
                    faces.extend(
                        vertices[i : i + width] for i in range(0, len(vertices), width)
                    )
                else:
                    raise ValueError("Unknown shadow primitive")
                continue
            elif command in (0x23, 0x25, 0x26):
                x, other = struct.unpack_from("<hh", stream, pos)
                if command == 0x23:
                    pos += 4
                    z = struct.unpack_from("<h", stream, pos)[0]
                elif command == 0x26:
                    z = other
                vertices.append((x, z))
            elif command != 0x21:
                raise ValueError("Unknown shadow display command")
            pos += 4
    if len(faces) != 59:
        raise ValueError("Incomplete Giratina shadow")
    xs, zs = zip(*(v for face in faces for v in face))
    scale = 63 / max(max(xs) - min(xs), max(zs) - min(zs))
    left, top = min(xs), min(zs)
    mask = Image.new("L", (64, 64))
    draw = ImageDraw.Draw(mask)
    for face in faces:
        draw.polygon(
            [(round((x - left) * scale), round((z - top) * scale)) for x, z in face],
            fill=1,
        )
    # Large actors can keep the standing pose while moving. Bake each heading.
    palette = struct.pack("<2H", 0, 0x1041).ljust(32, b"\0")
    for gfx, angle in ((SHADOW_DOWN, 180), (SHADOW_RIGHT, 270)):
        pixels = mask.rotate(angle).tobytes()
        frame = bytes(a | b << 4 for a, b in zip(pixels[::2], pixels[1::2]))
        yield gfx, frame * 12 + palette


# The variable sprites for Veilstone and Snowpoint resolve to a bird and
# Machop. Use the matching species from Reforged's two-pose party icon bank.
FIELD_ICONS = {399: 272, 460: 273}


def field_icons(game):
    from ndspy.narc import NARC

    files = NARC(game.getFileByName("poketool/icongra/pl_poke_icon.narc")).files
    for species, gfx in FIELD_ICONS.items():
        raw = files[7 + species]
        if raw[:4] != b"RGCN" or len(raw) != 1072 or files[0][:4] != b"RLCN":
            raise ValueError(f"Unexpected Reforged icon for {species}")
        # Reforged ARM9's species-to-icon-palette table.
        color = game.arm9[0xF587C + species]
        if color != {399: 2, 460: 1}[species]:
            raise ValueError(f"Unexpected icon palette for {species}")
        palette = files[0][40 + color * 32 : 72 + color * 32]
        poses = []
        for base in (48, 560):
            frame = bytearray()
            for y in range(32):
                for x in range(4):
                    offset = base + (y // 8 * 4 + x) * 32 + y % 8 * 4
                    frame.extend(raw[offset : offset + 4])
            poses.append(frame)
        yield gfx, (poses[0] + poses[1] + poses[0]) * 4 + palette


def fruit_trees(files):
    yield 281, bytes(6176)
    for gfx, member in enumerate((95, 96, 97, 98, *range(171, 360)), 282):
        sheet = maps.read_nitro_tex_set(files[member])
        height = 16 if member == 95 else 32
        if (
            not sheet.textures[0][0].startswith("seed")
            or len(sheet.texels) != height * 16
        ):
            raise ValueError("Unexpected berry tree sheet")
        frame = bytearray(512)
        for y in range(height):
            off = (32 - height + y) * 16 + 4
            frame[off : off + 8] = sheet.texels[y * 8 : y * 8 + 8]
        yield gfx, bytes(frame) * 12 + sheet.palette_data[:32].ljust(32, b"\0")


def stage_actors(game, write, shadow):
    from ndspy.narc import NARC

    files = NARC(game.getFileByName("data/mmodel/mmodel.narc")).files
    overlay = game.loadArm9Overlays(idsToLoad={5})[5].data
    # Pinned Reforged overlay 5 maps object graphics IDs to mmodel members.
    pairs = dict(struct.iter_unpack("<II", overlay[0x456D8:0x464C0]))
    if any(
        pairs.get(gfx) != index
        for gfx, index in ((0, 90), (97, 91), (99, 94), (140, 119), (148, 127))
    ):
        raise ValueError("Unexpected Reforged movement model table")
    available = []
    for gfx in range(281):
        if gfx == 118:
            sheet = maps.read_nitro_tex_set(files[426])
            if (
                sheet.textures[0][:2] != ["r09_o01.1", 0x2D200000]
                or len(sheet.texels) != 2048
                or len(sheet.palette_data) != 16
            ):
                raise ValueError("Unexpected Snowpoint snowball")
            write(
                f"actors/{gfx}.bin",
                sheet.texels[:512] * 12 + sheet.palette_data.ljust(32, b"\0"),
            )
            available.append(gfx)
            continue
        member = gfx - 21 if 151 <= gfx <= 153 else pairs.get(gfx)
        if member is None:
            continue
        raw = files[member]
        if raw[:4] != b"BTX0":
            continue
        sheet = maps.read_nitro_tex_set(raw)
        if gfx == 230:
            if (
                sheet.textures[0][0] != "giratinaorigin.1"
                or len(sheet.texels) != 8192
                or len(sheet.palette_data) != 32
            ):
                raise ValueError("Unexpected Giratina Origin sheet")
            # Reforged's two 128x64 poses fit the native large field actor
            # with a 2:1 reduction anchored at the bottom of its 64x64 cell.
            poses = []
            for start in (0, 4096):
                frame = bytearray(2048)
                for row in range(32):
                    for col in range(32):
                        offset = start + row * 128 + col * 2
                        frame[(32 + row) * 32 + col] = (sheet.texels[offset] & 15) | (
                            (sheet.texels[offset + 1] & 15) << 4
                        )
                poses.append(bytes(frame))
            write(
                f"actors/{gfx}.bin",
                (poses[0] + poses[1] + poses[0]) * 4 + sheet.palette_data,
            )
            available.append(gfx)
            continue
        if gfx in (151, 152, 153, 157, 159, 161, 195, *LARGE_LEGENDS):
            name = "koiking" if gfx == 195 else f"sppoke{gfx - 150}"
            if (
                [t[0] for t in sheet.textures] != [name + ".1", name + ".2"]
                or len(sheet.texels) != (4096 if gfx in LARGE_LEGENDS else 1024)
                or len(sheet.palette_data) != 32
            ):
                raise ValueError("Unexpected two-pose Pokémon frames")
            write(
                f"actors/{gfx}.bin",
                (sheet.texels + sheet.texels[: len(sheet.texels) // 2]) * 4
                + sheet.palette_data,
            )
            available.append(gfx)
            continue
        if gfx == 184:
            if (
                sheet.textures[0][0] != "sppoke12"
                or len(sheet.texels) != 2048
                or len(sheet.palette_data) != 32
            ):
                raise ValueError("Unexpected Snowpoint Temple statue")
            write(f"actors/{gfx}.bin", sheet.texels * 12 + sheet.palette_data)
            available.append(gfx)
            continue
        if gfx in (250, 251):
            if (
                sheet.textures[0][:2] != ["t5_o02_c", 0x2D300000]
                or len(sheet.texels) != 1024
                or len(sheet.palette_data) != 16
            ):
                raise ValueError("Unexpected Mt. Coronet mural fragments")
            # Both models reference the same 64x32 sheet, one half per side.
            x = (gfx - 250) * 16
            frame = b"".join(
                sheet.texels[row + x : row + x + 16] for row in range(0, 1024, 32)
            )
            write(f"actors/{gfx}.bin", frame * 12 + sheet.palette_data.ljust(32, b"\0"))
            available.append(gfx)
            continue
        if gfx == 203:
            if (
                [t[0] for t in sheet.textures] != ["t5_o01_c", "t5_o01_c_"]
                or [(n, off) for n, off, _ in sheet.palettes]
                != [("t5_o01_c__pl", 0), ("t5_o01_c_pl", 16)]
                or len(sheet.texels) != 2048
                or len(sheet.palette_data) != 32
            ):
                raise ValueError("Unexpected Mt. Coronet mural")
            # Bricks use opaque index zero. The transparent painting has its
            # own palette, stored before the bricks in the texture bank.
            frame = bytearray(2048)
            for i, (bricks, paint) in enumerate(
                zip(sheet.texels[:1024], sheet.texels[1024:], strict=True)
            ):
                for shift in (0, 4):
                    top = (paint >> shift) & 15
                    below = (bricks >> shift) & 15
                    color = 8 + top if top else 1 + below
                    frame[512 + i] |= color << shift
            palette = bytes(2) + sheet.palette_data[16:] + sheet.palette_data[2:16]
            write(f"actors/{gfx}.bin", bytes(frame) * 12 + palette)
            available.append(gfx)
            continue
        if gfx == 202:
            if (
                sheet.textures[0][:2] != ["ginga_door", 0x0D100000]
                or len(sheet.texels) != 256
                or len(sheet.palette_data) != 32
            ):
                raise ValueError("Unexpected Galactic warehouse door")
            frame = bytearray(512)
            for row in range(32):
                start = row * 16 + 4
                frame[start : start + 8] = sheet.texels[row * 8 : row * 8 + 8]
            write(f"actors/{gfx}.bin", bytes(frame) * 12 + sheet.palette_data)
            available.append(gfx)
            continue
        if gfx == 86:
            if (
                sheet.textures[0][:2] != ["tree", 0x2D200000]
                or len(sheet.texels) != 512
                or len(sheet.palette_data) != 32
            ):
                raise ValueError("Unexpected Cut tree sprite")
            write(f"actors/{gfx}.bin", bytes(sheet.texels) * 12 + sheet.palette_data)
            available.append(gfx)
            continue
        if gfx in (84, 85, 87):
            name = {84: "rock", 85: "breakrock", 87: "monstarball"}[gfx]
            if (
                len(sheet.texels) != 128
                or len(sheet.palette_data) != 16
                or sheet.textures[0][:2] != [name, 0x2C900000]
            ):
                raise ValueError("Unexpected static field sprite")
            frame = bytearray(512)
            for row in range(16):
                start = (16 + row) * 16 + 4
                frame[start : start + 8] = sheet.texels[8 * row : 8 * row + 8]
            write(
                f"actors/{gfx}.bin",
                bytes(frame) * 12 + sheet.palette_data.ljust(32, b"\0"),
            )
            available.append(gfx)
            continue
        if len(sheet.textures) < 16 or sheet.textures[0][0].startswith("ketsuban"):
            continue
        pixels, palette = walk_frames(sheet)
        write(f"actors/{gfx}.bin", pixels + palette)
        available.append(gfx)
    for gfx, sheet in (
        *giratina_shadows(shadow),
        (RETURN_RIFT, distortion_rift()),
        *field_icons(game),
        *fruit_trees(files),
    ):
        if gfx in available:
            raise ValueError("Generated sheet overlaps a field actor")
        write(f"actors/{gfx}.bin", sheet)
        available.append(gfx)
    return available


def install_actors(rom, archive, available):
    from tools.unwritten import build_unwritten_pak as pak

    table = bytearray(pak.load_narc(rom, "a/0/4/7")[0])
    textures = pak.load_narc(rom, "a/0/4/8")
    first = pak.UNWRITTEN_BW1_ACTOR_TABLE_BASE + pak.UNWRITTEN_BW1_ACTOR_COUNT_MAX
    if (
        struct.unpack_from("<I", table)[0] != first
        or len(table) != 4 + first * pak.ACTOR_STRUCT.size
    ):
        raise ValueError("Unexpected actor table before Sinnoh")
    template = list(pak.ACTOR_STRUCT.unpack_from(table, 4 + 34 * pak.ACTOR_STRUCT.size))
    sheet = maps.read_nitro_tex_set(textures[template[15]])
    if template[8] != 3 or len(sheet.texels) != 6144:
        raise ValueError("Expected a twelve-frame walking actor")
    table.extend(bytes(ACTOR_COUNT * pak.ACTOR_STRUCT.size))
    for gfx in available:
        raw = archive.read(f"actors/{gfx}.bin")
        if gfx in LARGE_ACTORS:
            large = list(
                pak.ACTOR_STRUCT.unpack_from(table, 4 + 160 * pak.ACTOR_STRUCT.size)
            )
            tex = maps.read_nitro_tex_set(textures[large[15]])
            if len(raw) != 24608 or len(tex.texels) != 24576:
                raise ValueError("Invalid large field actor")
            tex.texels, tex.palette_data = raw[:-32], raw[-32:]
            large[0], large[15] = ACTOR_BASE + gfx, len(textures)
            pak.ACTOR_STRUCT.pack_into(
                table, 4 + (first + gfx) * pak.ACTOR_STRUCT.size, *large
            )
            textures.append(maps.write_nitro_tex_set(tex))
            continue
        if len(raw) != 6176 or not 0 <= gfx < ACTOR_COUNT:
            raise ValueError("Invalid staged Sinnoh actor")
        sheet.texels, sheet.palette_data = raw[:6144], raw[6144:]
        template[0], template[15] = ACTOR_BASE + gfx, len(textures)
        pak.ACTOR_STRUCT.pack_into(
            table, 4 + (first + gfx) * pak.ACTOR_STRUCT.size, *template
        )
        textures.append(maps.write_nitro_tex_set(sheet))
    struct.pack_into("<I", table, 0, first + ACTOR_COUNT)
    pak.save_narc(rom, "a/0/4/7", [bytes(table)])
    pak.save_narc(rom, "a/0/4/8", textures)
