"""Import only Celebi's battle model, regular textures and idle from the local Y Legacy image."""

import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from tools.port.banner3d.bnr import unlz11
from tools.workspace import search_roots

# Y Legacy's decrypted RomFS a/0/0/7, GARC members 2708, 2710 and 2713.
MEMBERS = (
    ("model", 360118776, 174848, "5294f1c489e93acc0212bc7f61e5e1180fa5a332c5ab2e2d9afc83ccf82498c5"),
    ("textures", 360295160, 415368, "80a078192939fae711aa94ca0bd6c647e5cd77f3814980e769966aee75c5ad3c"),
    ("motion", 361141280, 72688, "902b7ecbc79fe301e9903a1a4ac1c9d4b2770847de19b36b681d75f667b58656"),
)
SPICA = "bd29a7828595d7839cda2ac61c76bb63f9071250"
CONVERTER = Path(__file__).with_name("Celebi.cs").resolve()


def _rom():
    if os.getenv("Y_LEGACY_ROM"):
        return Path(os.environ["Y_LEGACY_ROM"]).expanduser()
    for root in [*(p / "roms" for p in search_roots()), Path.home() / "ROMs"]:
        for path in root.rglob("Pokemon Y Legacy.3ds"):
            return path
    raise FileNotFoundError("Set Y_LEGACY_ROM to your decrypted Pokemon Y Legacy.3ds")


def _validate(data):
    if len(data) != 756940 or struct.unpack_from("<4I", data) != (2879, 10674, 33792, 38):
        raise ValueError("Unexpected Celebi title mesh layout")
    if (
        struct.unpack_from("<16I", data, 16)
        != (0, 0, 64, 128, 36, 8192, 128, 128, 10002, 24576, 64, 128, 10338, 32768, 32, 32)
        or max(struct.unpack_from("<10674H", data, 80 + 33792 * 2)) >= 2879
    ):
        raise ValueError("Invalid Celebi texture or vertex index")
    return data


def _validate_rig(data: bytes) -> bytes:
    # One joint per vertex, then a 3x4 transform per joint per pose and the mesh normalization.
    if (
        len(data) != 4 + 2879 + 38 * 38 * 48 + 16
        or struct.unpack_from("<I", data)[0] != 38
        or max(data[4 : 4 + 2879]) >= 38
    ):
        raise ValueError("Unexpected Celebi banner rig layout")
    return data


def celebi_assets() -> tuple[bytes, bytes]:
    cache = CONVERTER.parents[2] / "build" / "unwritten-title"
    cache.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(CONVERTER.read_bytes() + SPICA.encode())
    with tempfile.TemporaryDirectory(dir=cache) as work, _rom().open("rb") as rom:
        folder = Path(work)
        for name, offset, size, digest in MEMBERS:
            rom.seek(offset)
            data = rom.read(size)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"Unsupported Y Legacy revision for Celebi's {name}")
            key.update(data)
            (folder / name).write_bytes(unlz11(data))
        result = cache / (key.hexdigest() + ".bin")
        rig = result.with_suffix(".rig")
        if result.is_file() and rig.is_file():
            return _validate(result.read_bytes()), _validate_rig(rig.read_bytes())
        if not all(shutil.which(tool) for tool in ("mono", "mcs", "csc")):
            raise RuntimeError("Mono with csc and mcs is needed to import Y Legacy title assets")
        source = Path(os.environ.get("SPICA_SOURCE", cache / "spica")).resolve()
        if not source.exists():
            subprocess.run(
                ["git", "clone", "--no-checkout", "https://github.com/gdkchan/SPICA.git", source], check=True
            )
            subprocess.run(["git", "checkout", "--detach", SPICA], cwd=source, check=True)
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
        if revision != SPICA or subprocess.check_output(
            ["git", "status", "--porcelain", "--", "SPICA"], cwd=source
        ):
            raise ValueError(f"Expected an unmodified SPICA checkout at {SPICA}")
        refs = ["-r:System.Numerics.dll", "-r:System.Drawing.dll"]
        sources = sorted((source / "SPICA").rglob("*.cs"))
        subprocess.run(
            ["csc", "-nologo", "-target:library", "-out:SPICA.dll", "-nowarn:0169,0649", *refs, *sources],
            cwd=folder,
            check=True,
        )
        subprocess.run(["mcs", "-out:convert.exe", "-r:SPICA.dll", *refs, CONVERTER], cwd=folder, check=True)
        subprocess.run(["mono", "convert.exe"], cwd=folder, check=True)
        output = folder / "celebi.bin"
        data = _validate(output.read_bytes())
        motion = _validate_rig((folder / "rig.bin").read_bytes())
        (folder / "rig.bin").replace(rig)
        output.replace(result)
        return data, motion


def celebi_idle() -> bytes:
    return celebi_assets()[0]
