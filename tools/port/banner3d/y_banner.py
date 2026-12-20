"""Import the common HOME Menu scene from a local, decrypted Pokémon Y cartridge."""
from __future__ import annotations

import argparse
import hashlib
import struct
from pathlib import Path

import bnr
import pngio
import private_inputs

ROOT = Path(__file__).resolve().parents[3]
SOURCE = private_inputs.path("pokemon-y.cgfx")
# Pin the layout before using the y_bg TXOB image offset below.
SCENE_SHA256 = "e102407b6b4f895d9b0e1a0eaa3b076d862df807caf3c466e47c2d2058c42865"


def extract(path):
    with path.open("rb") as stream:
        def header(offset, magic):
            stream.seek(offset)
            data = stream.read(512)
            if len(data) != 512 or data[256:260] != magic:
                raise ValueError(f"Expected {magic.decode()} header")
            return data

        partition = struct.unpack_from("<I", header(0, b"NCSD"), 0x120)[0] * 512
        ncch = header(partition, b"NCCH")
        if ncch[0x150:0x15a] != b"CTR-P-EK2A" or not ncch[0x18f] & 4:
            raise ValueError("Expected a decrypted Pokémon Y cartridge")
        exefs = partition + struct.unpack_from("<I", ncch, 0x1a0)[0] * 512
        stream.seek(exefs)
        entries = stream.read(160)
        for name, offset, size in struct.iter_unpack("<8sII", entries):
            if name == b"banner\0\0" and 136 < size <= 2**20:
                stream.seek(exefs + 512 + offset)
                banner = stream.read(size)
                if banner[:4] == b"CBMD" and len(banner) == size:
                    start = struct.unpack_from("<I", banner, 8)[0]
                    if banner[start:start+4] == b"\x11\x00\xb7\x03":
                        scene = bnr.unlz11(banner[start:])
                        if hashlib.sha256(scene).hexdigest() == SCENE_SHA256:
                            return scene
    raise ValueError("Unsupported Pokémon Y banner revision")


# PICA ETC1 uses little-endian 4x4 blocks in 8x8 tiles.
MODIFIERS = ((2, 8), (5, 17), (9, 29), (13, 42), (18, 60), (24, 80), (33, 106), (47, 183))


def decode(data, width):
    rgba = bytearray(width * width * 4)
    offset = 0
    for y in range(0, width, 8):
        for x in range(0, width, 8):
            for quad in range(4):
                bits, = struct.unpack_from("<Q", data, offset)
                offset += 8
                for i in range(16):
                    u, v = divmod(i, 4)
                    half = (v if bits >> 32 & 1 else u) // 2
                    table = MODIFIERS[bits >> (37 - 3 * half) & 7]
                    delta = table[bits >> i & 1]
                    if bits >> (16 + i) & 1:
                        delta = -delta
                    col = x + 4 * (quad % 2) + u
                    row = y + 4 * (quad // 2) + v
                    dest = (row * width + col) * 4
                    for channel, shift in enumerate((56, 48, 40)):
                        value = bits >> shift & 255
                        if bits >> 33 & 1:
                            base = (value >> 3) + half * ((value & 3) - (value & 4))
                            color = base * 8 + (base >> 2)
                        else:
                            color = (value >> (4 - 4 * half) & 15) * 17
                        rgba[dest + channel] = max(0, min(255, color + delta))
                    rgba[dest + 3] = 255
    return rgba


def backdrop(source, work):
    scene = Path(source).read_bytes()
    if hashlib.sha256(scene).hexdigest() != SCENE_SHA256:
        raise ValueError("Unexpected Pokémon Y scene. Reimport with y_banner.py")
    background = decode(scene[0x31700:0x33700], 128)
    # Cool the sunburst to match Black Kyurem's electric blue highlights.
    for i in range(0, len(background), 4):
        r, g, b = background[i:i+3]
        # Concentrate the light behind Kyurem while keeping the logo legible.
        x, y = (i//4 % 128)/128, (i//4//128)/128
        falloff = min(1.0, 1.65*(x-.68)**2 + 2*(y-.48)**2)
        light = round((r + 2*g + b) / 4 * (1.05 - .55*falloff))
        background[i:i+3] = bytes((light**3 // 145000, light**2 // 405, light * 4 // 5 + 20))

    path = Path(work) / "y_bg.png"
    pngio.write(path, 128, 128, background)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    args = parser.parse_args()
    scene = extract(args.rom)
    out = private_inputs.shared_dir() / "pokemon-y.cgfx"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(scene)
    print(out)
