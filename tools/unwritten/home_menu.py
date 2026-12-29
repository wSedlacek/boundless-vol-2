"""Build Unwritten's HOME Menu scene from the same local assets as the ending."""

import struct
import subprocess
import tempfile
from pathlib import Path

from ndspy.soundArchive import SDAT
from PIL import Image, ImageDraw, ImageFilter

from tools.unwritten.celebi import celebi_assets
from tools.unwritten.title_art import ART, hd

from tools.port.banner3d import bnr, harness, linalg, scene, title_audio, to_cgfx
from tools.port.banner3d.make_banner import SAFE_CGFX


def model():
    data, rig = celebi_assets()
    count, indices, pixels, frames = struct.unpack_from("<4I", data)
    batches = list(struct.iter_unpack("<4I", data[16:80]))
    start = 80 + pixels * 2
    ids = struct.unpack_from(f"<{indices}H", data, start)
    start += indices * 2
    uv = list(struct.iter_unpack("<hh", data[start : start + count * 4]))
    start += count * 4
    points = list(struct.iter_unpack("<3h", data[start : start + count * 6]))
    (bones,) = struct.unpack_from("<I", rig)
    joints = rig[4 : 4 + count]
    cx, cy, cz, scale = struct.unpack_from("<4f", rig, len(rig) - 16)
    poses = []
    for f in range(0, frames, 3):
        rows = struct.iter_unpack("<4f", rig[4 + count + 48 * bones * f : 4 + count + 48 * bones * (f + 1)])
        poses.append([[list(next(rows)) for _ in range(3)] + [[0, 0, 0, 1]] for _ in range(bones)])
    poses.append(poses[0])

    images, materials, triangles = {}, [], []
    for m, (first, offset, w, h) in enumerate(batches):
        raw = data[80 + 2 * offset : 80 + 2 * (offset + w * h)]
        rgba = bytearray()
        for (c,) in struct.iter_unpack("<H", raw):
            rgba.extend((c >> shift & 31) * 255 // 31 for shift in (0, 5, 10))
            rgba.append(255 if c & 32768 else 0)
        images[str(m)] = (w, h, rgba)
        materials.append({"texture": str(m)})
        end = batches[m + 1][0] if m + 1 < len(batches) else indices
        # Merge nearby body vertices on the same joint, preserving seams and facial details.
        cells = {}
        vertices = {}
        for i in sorted(set(ids[first:end])):
            x, y, z = points[i]
            u, v = uv[i]
            u = u / (16 * w)
            u = u % 1 if m == 3 else 1 - abs(u % 2 - 1)
            v = v / (16 * h) % 1
            p = [x / scale + cx, y / scale + cy, z / scale + cz]
            vertex = (joints[i], p, (u, v), None, (0, 0, 1))
            # Joints 20–33 carry the narrow antennae.
            if m == 1 and not 20 <= joints[i] <= 33:
                key = (
                    joints[i],
                    round(x / 1024),
                    round(y / 1024),
                    round(z / 1024),
                    round(u * 8),
                    round(v * 8),
                )
                vertex = cells.setdefault(key, vertex)
            vertices[i] = vertex
        for k in range(first, end, 3):
            tri = [vertices[i] for i in ids[k : k + 3]]
            if tri[0] != tri[1] and tri[1] != tri[2] and tri[2] != tri[0]:
                triangles.append((m, tri))
    return (
        {"materials": materials},
        [linalg.eye() for _ in range(bones)],
        triangles,
        poses,
        images,
    )


def pokeball_icon():
    icon = Image.new("RGB", (192, 192), "black")
    draw = ImageDraw.Draw(icon)
    ink = "#10182a"
    draw.ellipse((8, 9, 184, 185), fill=ink)
    draw.ellipse((15, 15, 177, 177), fill="#a5bbce")
    draw.ellipse((16, 15, 169, 163), fill="#f6fcff")
    draw.chord((15, 15, 177, 177), 180, 360, fill="#c01832")
    draw.chord((16, 15, 169, 172), 180, 360, fill="#ff3640")
    draw.ellipse((36, 39, 65, 60), fill="#ffb2a7")
    draw.ellipse((43, 40, 61, 52), fill="white")
    draw.rectangle((12, 88, 180, 104), fill=ink)
    draw.ellipse((62, 62, 130, 130), fill=ink)
    draw.ellipse((71, 71, 121, 121), fill="#d1e3f0")
    draw.ellipse((78, 78, 114, 114), fill="white", outline="#7a94ab", width=3)
    return icon.resize((48, 48), Image.Resampling.LANCZOS)


def artwork(pak, out):
    forest = Image.open(ART / "clearing.png").convert("RGBA")
    forest.resize((128, 128), Image.Resampling.LANCZOS).save(out / "forest.png")
    pokeball_icon().save(out / "icon.png")

    title_logo(pak).save(out / "logo.png")


def title_logo(pak: Path) -> Image.Image:
    _, narc = hd.rom.file_from_pak(pak, pak.parent / "manifest.json", hd.TITLE_ARCHIVE_PATH)
    word = hd.decode_logo_canvas(narc, 2 * hd.BANK_STRIDE).crop((29, 33, 225, 105))
    logo = Image.new("RGBA", (256, 128))
    logo.alpha_composite(hd._premul_lanczos_resize(hd._xbrz_4x_image(word), (222, 82)), (17, 2))
    signature = Image.open(ART / "title_unwritten.png").convert("RGBA").resize((244, 45), Image.Resampling.LANCZOS)
    mask = signature.getchannel("A")
    for y, color, radius in [
        (81, "#071f33", 9),
        (79, "#166255", 7),
        (77, "#ffdd88", 5),
    ]:
        logo.paste(color, (6, y, 250, y + 45), mask.filter(ImageFilter.MaxFilter(radius)))
    logo.alpha_composite(signature, (6, 77))
    return logo


def farewell(bw1_rom: Path):
    """Play the same Black sequence imported as Unwritten jukebox track 3033."""
    with bw1_rom.open("rb") as rom:
        offset, size = hd.rom.file_span(rom, "wb_sound_data.sdat")
        rom.seek(offset)
        archive = SDAT(rom.read(size))
    name, seq = archive.sequences[1099]
    bank = archive.banks[seq.bankID][1]
    if name != "SEQ_BGM_E_LAST" or len(bank.waveArchiveIDs) != 1:
        raise ValueError("Expected Black's Farewell sequence and single wave archive")
    waves = archive.waveArchives[bank.waveArchiveIDs[0]][1]
    manifest = Path(__file__).resolve().parent / "banner-audio/Cargo.toml"
    target = manifest.parents[3] / "build/banner-audio"
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        for ext, asset in (("sseq", seq), ("sbnk", bank), ("swar", waves)):
            (Path(tmp) / f"farewell.{ext}").write_bytes(asset.save()[0])
        pcm = subprocess.check_output(
            ["cargo", "run", "--quiet", "--release", "--locked", "--manifest-path", manifest, "--target-dir", target],
            cwd=tmp,
        )

    # The DS mixer reserves headroom for 16 channels. Normalize both sides together.
    rate = 32728
    count = round(2.95 * rate)
    samples = struct.unpack_from(f"<{count * 2}h", pcm)
    peak = max(map(abs, samples))
    if not peak:
        raise ValueError("Silent Farewell playback")
    channels = [[s * 27000 / peak for s in samples[i::2]] for i in range(2)]
    shaped = title_audio._shape_chime_channels(channels, rate)
    return [bnr.resample_pcm(ch, rate, bnr.BANNER_AUDIO_RATE) for ch in shaped]


def build(pak: Path, banner: Path, out: Path, bw1_rom: Path):
    out.mkdir(parents=True, exist_ok=True)
    mesh = model()
    artwork(pak, out)
    gltf = scene.build(
        "celebi",
        None,
        None,
        out,
        out,
        title_art=out / "logo.png",
        backdrop_art=out / "forest.png",
        emblem="unwritten",
        celebi=mesh,
    )
    cgfx = to_cgfx.convert(gltf)
    report = harness.validate_cgfx(cgfx)
    if not report.ok or len(cgfx) > SAFE_CGFX:
        raise ValueError(harness.format_report(report))
    banner.write_bytes(bnr.banner(cgfx, farewell(bw1_rom)))
    print(harness.format_report(report))
