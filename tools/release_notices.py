"""Package license texts with Guide builds and downloadable patches."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def guide_notices(directory: Path) -> Iterator[str]:
    dependencies = json.loads((directory / "dependencies.json").read_text(encoding="utf-8"))
    if not dependencies:
        raise ValueError("Missing Guide bundle dependency inventory")
    for package in dependencies:
        label = f"{package['name']}@{package['version']}"
        text = (package.get("text") or "").strip()
        if not text and label == "@neoconfetti/svelte@2.2.2":
            # The npm tarball names Puru Vijay and MIT but omits the license file.
            text = (ROOT / "LICENSES/neoconfetti.txt").read_text(encoding="utf-8")
        if not text:
            raise ValueError(f"Missing license text for {label}")
        yield f"{label}\n{text}"
    for font in ("fraunces", "instrument-sans", "jetbrains-mono"):
        path = ROOT / "web/node_modules/@fontsource-variable" / font / "LICENSE"
        yield f"{font}\n{path.read_text(encoding='utf-8')}"
    yield (ROOT / "LICENSES/Lucide.txt").read_text(encoding="utf-8")


def write_notices(directory: Path, *, guide: bool = False) -> None:
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "wSedlacek/pokemon-unwritten")
    source = os.environ.get("BOUNDLESS_SOURCE_URL") or f"https://github.com/{repo}/tree/{revision}"
    dirty = subprocess.check_output(
        ["git", "status", "--porcelain", "--ignore-submodules=untracked"], cwd=ROOT
    )
    state = " (local changes, base revision only)" if dirty else ""
    sections = [f"Boundless Black 2\nSource revision: {revision}{state}\nSource: {source}"]
    for name in ("NOTICE.md", "PERMISSIONS.md", "LICENSE", "LICENSES/BB2-LiveSync.txt"):
        sections.append((ROOT / name).read_text(encoding="utf-8"))
    if guide:
        sections.extend(guide_notices(directory))
    else:
        for name in ("libctru", "citro3d", "pl_mpeg"):
            sections.append(f"{name}\n" + (ROOT / f"LICENSES/{name}.txt").read_text(encoding="utf-8"))
        stb = (ROOT / "3ds_port/nitro/third_party/stb_image.h").read_text(encoding="utf-8")
        sections.append(stb[stb.index("This software is available under 2 licenses"):].removesuffix("*/\n"))
        sections.append((ROOT / "tools/port/banner3d/dev/fonts/OFL.txt").read_text(encoding="utf-8"))
    target = directory / "licenses.txt"
    temporary = target.with_suffix(".tmp")
    temporary.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
    temporary.replace(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--guide", action="store_true")
    args = parser.parse_args()
    write_notices(args.directory, guide=args.guide)
