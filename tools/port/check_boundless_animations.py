"""Audit Vol. I / Vol. II move animation coverage directly from an NDS or staged pak."""
import argparse
import pathlib
import struct
import subprocess
import tempfile

from banner3d.rom import file_from_pak, file_span, narc_member

ROOT = pathlib.Path(__file__).resolve().parents[2]


def archive(path, name):
    if path.suffix == ".pak":
        return file_from_pak(path, path.with_name("manifest.json"), name)[1]
    with path.open("rb") as stream:
        offset, size = file_span(stream, name)
        stream.seek(offset)
        return stream.read(size)


def members(data):
    count = struct.unpack_from("<H", data, struct.unpack_from("<H", data, 12)[0] + 8)[0]
    return [narc_member(data, i) for i in range(count)]


def audit(path, checker):
    scripts = members(archive(path, "a/0/6/5"))
    moves = members(archive(path, "a/0/2/1"))
    table = scripts[1016][26516:26516 + 263 * 6]
    rows = list(struct.iter_unpack("<HHH", table))
    expected = {i for i, move in enumerate(moves) if i >= 560 and move[5]}
    if len(rows) != len(expected) or {row[0] for row in rows} != expected:
        raise ValueError("animation table does not cover each usable extended move once")
    if (681, 500, 717) not in rows:
        raise ValueError("unexpected Power Trip route")
    backgrounds = members(archive(path, "a/0/9/4"))
    for i in range(0, 229, 3):
        screen, tiles, palette = backgrounds[i:i+3]
        if (screen[:4], tiles[:4], palette[:4]) != (b"RCSN", b"RGCN", b"RLCN"):
            raise ValueError(f"missing move background triplet {i}")
        width, height = struct.unpack_from("<HH", screen, 24)
        if width != 512 or height not in (256, 512) or len(screen) != 36 + width*height//32:
            raise ValueError(f"unsupported move background dimensions {i}")
    variants = 0
    for i in [*range(560), *sorted({script for _, _, script in rows if script})]:
        script = scripts[i]
        if not script or not script[0] or len(script) < 4 + 56 * script[0]:
            raise ValueError(f"missing native move script {i}")
        variants += script[0]
        # Every variant has fourteen script entry points for different battle contexts.
        start = 4 + 56 * script[0]
        for (offset,) in struct.iter_unpack("<I", script[4:start]):
            if offset < start or offset + 2 > len(script) or offset % 2:
                raise ValueError(f"invalid entry point in move script {i}")
    assets = {i: d for i, d in enumerate(scripts) if d[:4] == b"B2MA"}
    active = set()
    for move, base, script in rows:
        if not script or script == 581:
            continue
        wrapper = scripts[script]
        if wrapper[-12:] != struct.pack("<HIHHH", 256, script+1, 77, 65535, 0) or script+1 not in assets:
            raise ValueError(f"broken animation wrapper {script} for move {move}")
        active.add(script+1)
    if len(active) != 194 or len(assets) != 205:
        raise ValueError("unexpected B2MA inventory")
    payload = table + b"".join(struct.pack("<II", i, len(d)) + d for i, d in assets.items())
    subprocess.run([checker], input=payload, check=True)
    frames = sum(sum(struct.unpack_from("<HH", d, 8)) for d in assets.values())
    print(f"{path.name}  {len(rows)} extended moves, {len(active)} custom routes, "
          f"{len(assets)} animation assets, {frames} frames, {variants} script variants, 77 backgrounds")
    return scripts[:1016], table, backgrounds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=pathlib.Path, nargs="+")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        checker = pathlib.Path(tmp) / "check"
        subprocess.run(["cc", "-std=c11", "-I", ROOT/"compat/boundless-b2/src",
                        ROOT/"tests/port/boundless_animation_check.c", "-o", checker], check=True)
        baseline = audit(args.paths[0], checker)
        for path in args.paths[1:]:
            if audit(path, checker) != baseline:
                raise ValueError(f"move scripts or routes differ in {path}")


if __name__ == "__main__":
    main()
