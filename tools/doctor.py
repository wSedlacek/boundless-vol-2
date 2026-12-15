#!/usr/bin/env python3
"""Quick environment and cross-repo health check for bw2-boundless (`make doctor`)."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from workspace import (  # noqa: E402
    find_bw2_3ds,
    find_cascade_white_patch,
    find_libretro_core,
    find_shared_save_collection,
    find_vanilla_black1,
    find_vanilla_black2,
    find_vanilla_white2,
    search_roots,
)


def _check_bin(name: str, extra_dirs: tuple[Path, ...] = ()) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    for d in extra_dirs:
        cand = d / name
        if cand.is_file():
            return str(cand)
    return None


def main() -> int:
    llvm_dirs = (
        Path.home() / ".swiftly" / "bin",
        Path("/opt/homebrew/opt/llvm/bin"),
        Path("/usr/local/opt/llvm/bin"),
    )
    ok_all = True

    def row(ok: bool, label: str, detail: str) -> None:
        nonlocal ok_all
        if not ok:
            ok_all = False
        mark = "OK  " if ok else "MISS"
        print(f"[{mark}] {label:24s} {detail}")

    print("=== bw2-boundless doctor ===")

    venv_py = ROOT / ".venv" / "bin" / "python3"
    row(venv_py.is_file(), "Python venv", str(venv_py) if venv_py.is_file() else "run `make setup`")
    if venv_py.is_file():
        deps_ok = subprocess.run(
            [str(venv_py), "-c", "import ndspy, capstone, PIL"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode == 0
        row(deps_ok, "Python deps", "ndspy, capstone, pillow" if deps_ok else "run `make setup`")

    for tool, extra in (
        ("xdelta3", ()),
        ("clang", ()),
        ("ld.lld", llvm_dirs),
        ("llvm-objcopy", llvm_dirs),
        ("llvm-nm", llvm_dirs),
        ("bun", (Path.home() / ".proto" / "shims", Path.home() / ".bun" / "bin")),
    ):
        found = _check_bin(tool, extra)
        row(found is not None, f"CLI: {tool}", found or "not found on PATH")

    b2 = find_vanilla_black2()
    w2 = find_vanilla_white2()
    b1 = find_vanilla_black1()
    cw_patch = find_cascade_white_patch()
    row(b2 is not None, "Vanilla Black 2 ROM", str(b2) if b2 else "place in roms/ or set BLACK2_ROM")
    row(w2 is not None, "Vanilla White 2 ROM", str(w2) if w2 else "place in roms/ or set WHITE2_ROM")
    row(b1 is not None, "Vanilla Black 1 ROM", str(b1) if b1 else "place in roms/ or set BLACK1_ROM")
    row(cw_patch is not None, "Local Cascade Patch", str(cw_patch) if cw_patch else "place CascadeWhitePatch_0.1.82.xdelta in patches/local/")

    for label, rel in (
        ("Base BB2 ROM", "roms/boundless_black2.nds"),
        ("Base Cascade ROM", "roms/cascade_white.nds"),
        ("Layer 1 Enhanced ROM", "roms/boundless_black2_enhanced.nds"),
        ("Layer 2 Redux ROM", "build/bb2_enhanced_redux.nds"),
    ):
        found_rom = next((base / rel for base in search_roots() if (base / rel).is_file()), None)
        if found_rom is not None:
            suffix = "" if found_rom.parent.parent == ROOT else f" ({found_rom})"
            row(True, label, f"{found_rom.stat().st_size / 1048576:.1f} MB{suffix}")
        else:
            row(False, label, f"missing ({rel})")

    handoff = ROOT / "output" / "handoff.json"
    if handoff.is_file():
        try:
            data = json.loads(handoff.read_text(encoding="utf-8"))
            variants = ", ".join(sorted(data.get("variants", {}).keys())) or "none"
            row(True, "Handoff contract", f"{handoff.relative_to(ROOT)} (variants: {variants})")
        except Exception as exc:
            row(False, "Handoff contract", f"invalid JSON: {exc}")
    else:
        row(False, "Handoff contract", "missing — run `make handoff`")

    core = find_libretro_core()
    row(core is not None, "libretro melonDS core", str(core) if core else "run `tools/headless_nds.py --ensure-core`")

    repo_3ds = find_bw2_3ds()
    row(repo_3ds is not None, "Sibling bw2-3ds repo", str(repo_3ds) if repo_3ds else "not found (set BW2_3DS_DIR)")

    saves = find_shared_save_collection()
    if saves is not None:
        try:
            cat = json.loads((saves / "catalog.json").read_text(encoding="utf-8"))
            n = len(cat.get("saves", {}))
            row(True, "Shared save collection", f"{saves} ({n} save(s))")
        except Exception as exc:
            row(False, "Shared save collection", f"unreadable catalog: {exc}")
    else:
        row(False, "Shared save collection", "not found")

    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
