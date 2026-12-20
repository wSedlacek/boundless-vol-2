#!/usr/bin/env python3
"""The HOME Menu's animated 3D banner, made from your own copy of the game:
the title screen's Kyurem (Black Kyurem from Black 2, White Kyurem from White
2) turning in front of the project's vortex, under its title.

Give it your ROM and the port's .cia (in any order) to swap the banner in a
non-RomFS .cia, or pass -o banner.bnr for tools/port/build_cia.py:

    python3 tools/port/banner3d/make_banner.py --rom black2.nds -o banner.bnr
    python3 tools/port/banner3d/make_banner.py --rom white2.nds --kyurem white -o banner.bnr
    python3 tools/port/banner3d/make_banner.py --pack build/data/white2/white2-nitrofs-1.pak \\
        --manifest build/data/white2/extracted/manifest.json -o banner.bnr

Needs Python 3.10 or later, nothing else (the standard library only: vendored
MIT pycgfx and the stand-ins for its libraries are in this folder). The banner
contains the game's model, so generated .bnr / .cia files stay under build/
and are never committed or shared. See README.md for hardware constraints."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import struct
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

TITLE_ARCHIVE = "a/1/5/8"      # ARCID_DEMO3D_RESOURCE: the title screen's 3D
TITLE_LOGO_ARCHIVE = "a/0/2/6" # ARCID_TITLE: the title screen's official 2D logo
# The largest CGFX known to work on a real HOME Menu is about 431 KB: a bigger
# one is automatically remade with fewer animation keyframes, one step at a
# time, so each Kyurem keeps the smoothest idle loop that fits.
SAFE_CGFX = 430000
KEY_STEPS = tuple(range(8, 25))
ART_FILES = ("backdrop_black.png", "backdrop_white.png", "vortex.png", "title.png")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: str | os.PathLike) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def banner_generator_fingerprint() -> str:
    """Deterministic SHA-256 over tools/port/banner3d generator code and bundled art."""
    root = Path(HERE)
    digest = hashlib.sha256()
    candidates: list[Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(root).parts
        if "__pycache__" in rel_parts or rel_parts[0] == "dev":
            continue
        if path.suffix in (".py", ".png"):
            candidates.append(path)
    import legacy_motion
    if legacy_motion.SOURCE.is_file():
        digest.update(legacy_motion.SOURCE.read_bytes())
    for path in candidates:
        rel = path.relative_to(root).as_posix().encode("utf-8")
        digest.update(rel + b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def kyurem_from_archive(archive: bytes, tag: str):
    """Extract (tag, nsbmd, nsbca, (model_id, anim_id)) from a/1/5/8 NARC bytes."""
    import rom
    import scene

    if tag not in scene.KYUREM_FILES:
        raise ValueError(f"unsupported Kyurem form {tag!r}; expected 'black' or 'white'")
    model_id, anim_id = scene.KYUREM_FILES[tag]
    nsbmd, nsbca = rom.narc_member(archive, model_id), rom.narc_member(archive, anim_id)
    if nsbmd[:4] != b"BMD0" or nsbca[:4] != b"BCA0":
        raise ValueError("the title screen's archive doesn't hold Kyurem where expected")
    return tag, nsbmd, nsbca, (model_id, anim_id)


def kyurem_from_rom(rom_bytes: bytes, which: str | None = None):
    """(tag, model, animation) of the ROM's version's Kyurem (or which)."""
    import rom

    game = rom.game(rom_bytes)
    if game is None:
        raise ValueError("this isn't a Pokemon Black 2 or White 2 ROM")
    tag = which or ("black" if game == "black2" else "white")
    archive = rom.file(rom_bytes, TITLE_ARCHIVE)
    tag, nsbmd, nsbca, _members = kyurem_from_archive(archive, tag)
    return tag, nsbmd, nsbca


def make_bnr_from_archive(
    archive: bytes,
    tag: str,
    *,
    chime_path: str | os.PathLike | None = None,
    chime_samples: list[int] | tuple[list[int], list[int]] | None = None,
    chime_rate: int | None = None,
    chime_source: str | None = None,
    keep: str | None = None,
    source_kind: str = "archive",
    title_art: str | os.PathLike | None = None,
    title_logo_archive: bytes | None = None,
    y_scene: Path | None = None,
    emblem: str | None = None,
):
    """Build (tag, bnr_bytes, metadata_dict) from a/1/5/8 (and optional a/0/2/6 & chime)."""
    import bnr
    import pngio
    import scene
    import title_logo
    import legacy_motion
    import to_cgfx

    tag, nsbmd, nsbca, members = kyurem_from_archive(archive, tag)
    art_dir = os.path.join(HERE, "art")

    backdrop_name = scene.BACKDROPS.get(tag, "vortex.png")
    backdrop_path = os.path.join(art_dir, backdrop_name)
    if not os.path.isfile(backdrop_path):
        backdrop_name = "vortex.png"
        backdrop_path = os.path.join(art_dir, backdrop_name)

    samples = None
    rate = bnr.BANNER_AUDIO_RATE
    chime_sha256 = None
    resolved_chime_source = "silent"
    if chime_path is not None and os.path.isfile(chime_path):
        (left, right), rate = bnr.read_wav_stereo(chime_path)
        if rate > bnr.BANNER_AUDIO_RATE:
            left = bnr.resample_pcm(left, rate, bnr.BANNER_AUDIO_RATE)
            right = bnr.resample_pcm(right, rate, bnr.BANNER_AUDIO_RATE)
            rate = bnr.BANNER_AUDIO_RATE
        samples = (left, right)
        chime_sha256 = _sha256_file(chime_path)
        resolved_chime_source = "custom-wav"
    elif chime_samples is not None and chime_rate is not None:
        rate = int(chime_rate)
        if (
            isinstance(chime_samples, (tuple, list))
            and len(chime_samples) == 2
            and isinstance(chime_samples[0], (list, tuple))
            and isinstance(chime_samples[1], (list, tuple))
        ):
            left, right = list(chime_samples[0]), list(chime_samples[1])
            samples = (left, right)
            chime_sha256 = _sha256_bytes(
                struct.pack(f"<{len(left)}h", *left) + struct.pack(f"<{len(right)}h", *right)
            )
        else:
            mono = list(chime_samples)
            samples = mono
            chime_sha256 = _sha256_bytes(struct.pack(f"<{len(mono)}h", *mono))
        resolved_chime_source = chime_source or "rom-sdat"

    chosen_step = KEY_STEPS[-1]
    cgfx = b""
    with tempfile.TemporaryDirectory() as tmp:
        work = keep or tmp
        os.makedirs(work, exist_ok=True)

        if y_scene is not None and emblem is None:
            emblem = "boundless"
        if emblem is not None:
            import title_mesh
            if emblem not in title_mesh.EMBLEMS or title_art is not None:
                raise ValueError("Choose one version emblem or a custom title PNG")
            effective_title_path = Path(art_dir) / f"emblem_{emblem}.png"
            title_source = f"emblem-{emblem}"
        elif title_art is not None:
            effective_title_path = os.fspath(title_art)
            if not os.path.isfile(effective_title_path):
                raise ValueError(f"banner title art not found: {effective_title_path}")
            title_source = "custom-png"
        elif title_logo_archive is not None:
            lw, lh, lrgba = title_logo.build_banner_logo_rgba(title_logo_archive)
            effective_title_path = os.path.join(work, "rom_title.png")
            pngio.write(effective_title_path, lw, lh, lrgba)
            title_source = "rom-archive"
        else:
            effective_title_path = os.path.join(art_dir, "title.png")
            if not os.path.isfile(effective_title_path):
                raise ValueError(f"banner title art not found: {effective_title_path}")
            title_source = "fallback-png"

        if y_scene is not None:
            import y_banner
            backdrop_path = y_banner.backdrop(y_scene, work)
            backdrop_name = backdrop_path.name

        art_hashes = {
            backdrop_name: _sha256_file(backdrop_path),
            "vortex.png": _sha256_file(backdrop_path),
            "title.png": _sha256_file(effective_title_path),
        }

        for step in KEY_STEPS:
            chosen_step = step
            gltf = scene.build(
                tag,
                nsbmd,
                nsbca,
                art_dir,
                work,
                step,
                title_art=effective_title_path,
                backdrop_art=backdrop_path,
                emblem=emblem,
            )
            cgfx = to_cgfx.convert(gltf)
            if len(cgfx) <= SAFE_CGFX:
                break
        if emblem and len(cgfx) > SAFE_CGFX:
            raise ValueError("Relief banner exceeds the HOME Menu size budget")
        if keep:
            with open(os.path.join(keep, "banner.cgfx"), "wb") as handle:
                handle.write(cgfx)

    banner_bytes = bnr.banner(cgfx, samples=samples, rate=rate)
    cwav_off = struct.unpack_from("<I", banner_bytes, 0x84)[0]
    cwav_bytes = len(banner_bytes) - cwav_off
    chime_sample_count = (
        len(samples[0])
        if isinstance(samples, tuple)
        else (len(samples) if samples is not None else rate)
    )
    meta = {
        "banner_mode": "3d",
        "source_kind": source_kind,
        "kyurem": tag,
        "title_archive": TITLE_ARCHIVE,
        "title_logo_archive": TITLE_LOGO_ARCHIVE if title_source == "rom-archive" else None,
        "title_source": title_source,
        "title_relief": emblem is not None,
        "backdrop": backdrop_name,
        "archive_members": list(members),
        "key_step": chosen_step,
        "motion": (("legacy-y-battle" if legacy_motion.SOURCE.is_file() else "wingbeat-idle")
                   if emblem == "boundless" and tag == "black"
                   else "shared-yaw" if emblem else "idle-turntable"),
        "cgfx_bytes": len(cgfx),
        "cgfx_sha256": _sha256_bytes(cgfx),
        "bnr_bytes": len(banner_bytes),
        "bnr_sha256": _sha256_bytes(banner_bytes),
        "art_sha256": art_hashes,
        "title_art": str(Path(title_art).resolve()) if title_art is not None else None,
        "chime_source": resolved_chime_source,
        "chime_encoding": "dsp_adpcm",
        "chime_channels": 2,
        "chime_cwav_bytes": cwav_bytes,
        "chime_sha256": chime_sha256,
        "chime_rate_hz": rate,
        "chime_samples": chime_sample_count,
        "generator_sha256": banner_generator_fingerprint(),
    }
    if y_scene is not None:
        meta["y_scene_sha256"] = y_banner.SCENE_SHA256
    return tag, banner_bytes, meta


def make_bnr(
    rom_bytes: bytes,
    which: str | None = None,
    keep: str | None = None,
    chime_path: str | os.PathLike | None = None,
    title_art: str | os.PathLike | None = None,
    no_chime: bool = False,
):
    """The .bnr's bytes (and the CGFX's size), matching upstream make_bnr()."""
    import rom
    import title_audio

    game = rom.game(rom_bytes)
    if game is None:
        raise ValueError("this isn't a Pokemon Black 2 or White 2 ROM")
    tag = which or ("black" if game == "black2" else "white")
    archive = rom.file(rom_bytes, TITLE_ARCHIVE)
    logo_archive = None
    if title_art is None:
        try:
            logo_archive = rom.file(rom_bytes, TITLE_LOGO_ARCHIVE)
        except ValueError:
            logo_archive = None
    chime_samples = None
    chime_rate = None
    if chime_path is None and not no_chime:
        try:
            stream = io.BytesIO(rom_bytes)
            sdat_off, sdat_sz = rom.file_span(stream, title_audio.TITLE_SDAT_PATH)
            chime_samples, chime_rate = title_audio.extract_title_chime_stereo_from_sdat_stream(
                stream, sdat_off, sdat_sz
            )
        except ValueError:
            chime_samples, chime_rate = None, None
    tag, banner_bytes, meta = make_bnr_from_archive(
        archive,
        tag,
        chime_path=chime_path,
        chime_samples=chime_samples,
        chime_rate=chime_rate,
        chime_source="rom-sdat" if chime_samples is not None else None,
        keep=keep,
        source_kind="rom",
        title_art=title_art,
        title_logo_archive=logo_archive,
    )
    return tag, banner_bytes, meta["cgfx_bytes"]


def main():
    if sys.version_info < (3, 10):
        sys.exit("The 3D banner needs Python 3.10 or later.")
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog="Example: python3 tools/port/banner3d/make_banner.py --rom black2.nds -o banner3d.bnr",
    )
    ap.add_argument("files", nargs="*", help="your ROM (.nds) and optionally a non-RomFS .cia")
    ap.add_argument("--rom", help="your Pokemon Black 2 or White 2 ROM (.nds)")
    ap.add_argument("--data-pack", help="extracted NitroFS folder containing a/1/5/8")
    ap.add_argument("--pack", help="BW2PAK .pak file containing a/1/5/8")
    ap.add_argument("--manifest", help="manifest.json corresponding to --pack")
    ap.add_argument("--cia", help="a non-RomFS .cia to swap the banner into")
    ap.add_argument("--chime", help="optional 16-bit PCM WAV chime override (<= 3s; defaults to ROM title screen music)")
    ap.add_argument("--no-chime", action="store_true", help="disable ROM title screen music and emit a silent banner")
    ap.add_argument(
        "--bannertool",
        help="accepted for CLI compatibility (pure-Python bnr.py builds the CBMD directly)",
    )
    ap.add_argument("-o", "--output", help="the .bnr (or, with --cia, the .cia) to write")
    ap.add_argument("--kyurem", choices=("black", "white"), help="explicitly select Black or White Kyurem")
    ap.add_argument("--title-art", help="optional custom 256x64 RGBA PNG for the 3D banner title card")
    ap.add_argument("--keep", help="keep the glTF scene and CGFX in this folder")
    ap.add_argument("--emblem", choices=("black2", "white2", "boundless"), help="use a version emblem with its matching Kyurem layout")
    ap.add_argument("--y-scene", type=Path, help="imported Pokémon Y CGFX for the Boundless relief layout")
    ap.add_argument("--meta-out", help="write banner provenance JSON (CGFX/BNR/art hashes) here")
    args = ap.parse_args()

    for f in args.files:
        low = f.lower()
        if low.endswith(".cia"):
            args.cia = f
        elif low.endswith((".nds", ".srl")):
            args.rom = f
        else:
            ap.error(f"{f}: give a .nds ROM and/or a .cia")

    sources = [bool(args.rom), bool(args.data_pack), bool(args.pack)]
    if sum(sources) != 1:
        ap.error("specify exactly one of --rom, --data-pack, or --pack")
    if not args.cia and not args.output:
        ap.error("needs --cia or -o/--output")

    import rom
    import title_audio

    try:
        logo_archive = None
        chime_samples = None
        chime_rate = None
        want_rom_chime = (not args.chime) and (not args.no_chime)
        if args.rom:
            with open(args.rom, "rb") as handle:
                rom_bytes = handle.read()
            detected_game = rom.game(rom_bytes)
            if detected_game is None and not args.kyurem:
                raise ValueError("this isn't a Pokemon Black 2 or White 2 ROM")
            tag = args.kyurem or ("black" if detected_game == "black2" else "white")
            archive = rom.file(rom_bytes, TITLE_ARCHIVE)
            if not (args.title_art or args.emblem or args.y_scene):
                try:
                    logo_archive = rom.file(rom_bytes, TITLE_LOGO_ARCHIVE)
                except ValueError:
                    logo_archive = None
            if want_rom_chime:
                try:
                    chime_samples, chime_rate = title_audio.extract_title_chime_stereo_from_rom_file(args.rom)
                except ValueError:
                    chime_samples, chime_rate = None, None
            source_kind = "rom"
        elif args.data_pack:
            archive_path = Path(args.data_pack) / Path(*TITLE_ARCHIVE.split("/"))
            if not archive_path.is_file():
                raise ValueError(f"missing {TITLE_ARCHIVE} under {args.data_pack}")
            archive = archive_path.read_bytes()
            if not (args.title_art or args.emblem or args.y_scene):
                logo_path = Path(args.data_pack) / Path(*TITLE_LOGO_ARCHIVE.split("/"))
                if logo_path.is_file():
                    logo_archive = logo_path.read_bytes()
            if want_rom_chime:
                try:
                    chime_samples, chime_rate = title_audio.extract_title_chime_stereo_from_data_pack(args.data_pack)
                except ValueError:
                    chime_samples, chime_rate = None, None
            tag = args.kyurem or "black"
            source_kind = "data_pack"
        else:
            pak_path = Path(args.pack)
            manifest_path = Path(args.manifest) if args.manifest else (
                pak_path.parent / "manifest.json"
                if (pak_path.parent / "manifest.json").is_file()
                else pak_path.parent / "extracted" / "manifest.json"
            )
            detected_game, archive = rom.file_from_pak(pak_path, manifest_path, TITLE_ARCHIVE)
            if not (args.title_art or args.emblem or args.y_scene):
                try:
                    _, logo_archive = rom.file_from_pak(pak_path, manifest_path, TITLE_LOGO_ARCHIVE)
                except ValueError:
                    logo_archive = None
            if want_rom_chime:
                try:
                    chime_samples, chime_rate = title_audio.extract_title_chime_stereo_from_pak(pak_path, manifest_path)
                except ValueError:
                    chime_samples, chime_rate = None, None
            tag = args.kyurem or ("white" if detected_game == "white2" else "black")
            source_kind = "pack"

        print(f"Making the 3D banner ({tag.capitalize()} Kyurem) from your game assets...")
        tag, banner_bytes, meta = make_bnr_from_archive(
            archive,
            tag,
            chime_path=None if args.no_chime else args.chime,
            chime_samples=chime_samples,
            chime_rate=chime_rate,
            chime_source="rom-sdat" if chime_samples is not None else None,
            keep=args.keep,
            source_kind=source_kind,
            title_art=args.title_art,
            title_logo_archive=logo_archive,
            y_scene=args.y_scene,
            emblem=args.emblem,
        )
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))

    if args.meta_out:
        meta_path = Path(args.meta_out)
        meta_path.parent.mkdir(parents=True, exist_ok=True)
        meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    if not args.cia:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(banner_bytes)
        print(
            f"Made {out_path} ({tag.capitalize()} Kyurem, step={meta['key_step']}, "
            f"chime={meta['chime_source']}@{meta['chime_rate_hz']}Hz, "
            f"CGFX {meta['cgfx_bytes']} bytes, sha256={meta['cgfx_sha256'][:12]})"
        )
        return

    import cia

    with open(args.cia, "rb") as handle:
        original = handle.read()
    try:
        out = cia.replace_banner(original, banner_bytes)
    except ValueError as exc:
        sys.exit(f"{args.cia}: {exc}")
    output = args.output or os.path.splitext(args.cia)[0] + "-3D.cia"
    with open(output, "wb") as handle:
        handle.write(out)
    print(f"Made {output} ({tag.capitalize()} Kyurem). Install it with FBI; it's yours alone: don't share it.")


if __name__ == "__main__":
    main()
