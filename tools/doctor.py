#!/usr/bin/env python3
"""Unified environment health check for pokemon-unwritten (NDS + Native 3DS + Strategy Guide)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.workspace import (  # noqa: E402
    find_libretro_core,
    find_shared_save_collection,
    find_sinnoh_rom,
    find_vanilla_black1,
    find_vanilla_black2,
    find_vanilla_white2,
    resolve_shared_dir,
    resolve_upstream_dir,
    search_roots,
)


def _check_bin(name: str, extra_dirs: tuple[Path, ...] = (), *, probe_arg: str | None = None) -> str | None:
    candidates: list[str] = []
    found = shutil.which(name)
    if found:
        candidates.append(found)
    for d in extra_dirs:
        cand = d / name
        if cand.is_file() and str(cand) not in candidates:
            candidates.append(str(cand))
    for cand in candidates:
        if probe_arg is None:
            return cand
        try:
            res = subprocess.run([cand, probe_arg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
            if res.returncode == 0:
                return cand
        except (OSError, subprocess.SubprocessError):
            continue
    return None


def main() -> int:
    llvm_dirs = (
        Path.home() / ".swiftly" / "bin",
        Path("/opt/homebrew/opt/llvm/bin"),
        Path("/usr/local/opt/llvm/bin"),
        Path.home() / "Library" / "Developer" / "Toolchains" / "swift-latest.xctoolchain" / "usr" / "bin",
    )
    dkp = Path(os.environ.get("DEVKITPRO", "/opt/devkitpro"))
    arm_dirs = (dkp / "devkitARM" / "bin",)
    ok_all = True

    def row(ok: bool, label: str, detail: str, *, optional: bool = False) -> None:
        nonlocal ok_all
        if not ok and not optional:
            ok_all = False
        mark = "OK  " if ok else ("WARN" if optional else "MISS")
        print(f"[{mark}] {label:26s} {detail}")

    print("=== pokemon-unwritten doctor (NDS + 3DS + Web) ===")

    # Proto toolchain pins (.prototools)
    proto_shims = (Path.home() / ".proto" / "shims", Path.home() / ".proto" / "bin")
    proto_bin = _check_bin("proto", proto_shims)
    row(proto_bin is not None, "Toolchain: proto", proto_bin or "not found (https://moonrepo.dev/proto)", optional=True)
    prototools_path = ROOT / ".prototools"
    pinned_tools: dict[str, str] = {}
    if prototools_path.is_file():
        raw_pins = tomllib.loads(prototools_path.read_text(encoding="utf-8"))
        pinned_tools = {k: v for k, v in raw_pins.items() if isinstance(v, str)}
        for tool, expected in pinned_tools.items():
            cand = _check_bin(tool, proto_shims)
            actual = None
            if cand is not None:
                try:
                    out = subprocess.check_output([cand, "--version"], text=True, stderr=subprocess.STDOUT, timeout=5).strip()
                    m = re.search(r"\d+\.\d+\.\d+", out)
                    actual = m.group(0) if m else out.split()[-1].removeprefix("v")
                except (OSError, subprocess.SubprocessError):
                    actual = None
            matches = actual == expected
            detail = (
                f"{actual} ({cand})"
                if matches
                else f"expected {expected}, got {actual or 'missing'} — run `proto install`"
            )
            row(matches, f"proto: {tool}", detail, optional=True)

    # Python & deps (check current worktree or main checkout venv)
    venv_py = next((base / ".venv" / "bin" / "python3" for base in search_roots() if (base / ".venv" / "bin" / "python3").is_file()), None)
    row(venv_py is not None, "Python venv", str(venv_py) if venv_py else "run `make setup`")
    if venv_py is not None:
        deps_ok = subprocess.run(
            [str(venv_py), "-c", "import ndspy, capstone, PIL"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode == 0
        row(deps_ok, "Python deps", "ndspy, capstone, pillow" if deps_ok else "run `make setup`")
        if "python" in pinned_tools:
            try:
                venv_out = subprocess.check_output([str(venv_py), "--version"], text=True, stderr=subprocess.STDOUT, timeout=5).strip()
                m = re.search(r"\d+\.\d+\.\d+", venv_out)
                venv_ver = m.group(0) if m else venv_out
            except (OSError, subprocess.SubprocessError):
                venv_ver = None
            if venv_ver and venv_ver != pinned_tools["python"]:
                row(
                    False,
                    "Python venv version",
                    f"{venv_ver} (differs from .prototools {pinned_tools['python']} — rerun `make setup`)",
                    optional=True,
                )

    # NDS / Web CLI tools
    for tool, extra, probe in (
        ("xdelta3", (), None),
        ("clang", (), None),
        ("ld.lld", llvm_dirs, "--version"),
        ("llvm-objcopy", llvm_dirs, "--version"),
        ("llvm-nm", llvm_dirs, "--version"),
        ("bun", (Path.home() / ".proto" / "shims", Path.home() / ".bun" / "bin"), None),
    ):
        found = _check_bin(tool, extra, probe_arg=probe)
        row(found is not None, f"CLI: {tool}", found or "not found on PATH")

    # 3DS devkitARM & Azahar
    arm_gcc = _check_bin("arm-none-eabi-gcc", arm_dirs)
    row(arm_gcc is not None, "3DS: devkitARM gcc", arm_gcc or f"not found ({dkp}/devkitARM/bin)", optional=True)
    azahar = _check_bin("azahar", (Path("/Applications/Azahar.app/Contents/MacOS"),))
    row(azahar is not None, "3DS: Azahar", azahar or "not found (needed for `make test-3ds`)", optional=True)

    # 3DS upstream pins & caches
    for name in ("pokebw2", "ezequiel", "platinum", "platinum-reforged-anvil", "griseous-platinum"):
        d = resolve_upstream_dir(name)
        hint = "missing — run `make bootstrap`" if name in ("pokebw2", "ezequiel", "platinum") else f"optional — `python3 tools/port/bootstrap.py --source {name} --shallow`"
        row(d.is_dir(), f"3DS upstream: {name}", str(d) if d.is_dir() else hint, optional=True)
    cia_tools = resolve_shared_dir("build/cia-tools", require_file="bin/makerom")
    row((cia_tools / "bin" / "makerom").is_file(), "3DS CIA tools", str(cia_tools) if (cia_tools / "bin" / "makerom").is_file() else "run `make cia-tools`", optional=True)

    # Vanilla ROMs
    b2 = find_vanilla_black2()
    w2 = find_vanilla_white2()
    b1 = find_vanilla_black1()
    sinnoh = find_sinnoh_rom()
    row(b2 is not None, "Vanilla Black 2 ROM", str(b2) if b2 else "place in roms/ or set BLACK2_ROM")
    row(w2 is not None, "Vanilla White 2 ROM", str(w2) if w2 else "place in roms/ or set WHITE2_ROM")
    row(b1 is not None, "Vanilla Black 1 ROM", str(b1) if b1 else "place in roms/ or set BLACK1_ROM")
    row(sinnoh is not None, "Platinum Reforged ROM (Sinnoh)", str(sinnoh) if sinnoh else "required for Pokémon Unwritten — place in roms/ or set SINNOH_ROM", optional=True)

    # Built NDS ROMs & handoff contract
    for label, rel in (
        ("Base BB2 ROM", "roms/boundless_black2.nds"),
        ("Layer 1 Vol. I ROM", "build/nds/bb2_vol1.nds"),
        ("Layer 2 Vol. II ROM", "build/nds/unwritten_base.nds"),
    ):
        found_rom = next((base / rel for base in search_roots() if (base / rel).is_file()), None)
        if found_rom is not None:
            row(True, label, f"{found_rom.stat().st_size / 1048576:.1f} MB ({found_rom.relative_to(ROOT) if found_rom.is_relative_to(ROOT) else found_rom})")
        else:
            row(False, label, f"missing ({rel})", optional=True)

    handoff = ROOT / "build" / "handoff.json"
    if handoff.is_file():
        try:
            data = json.loads(handoff.read_text(encoding="utf-8"))
            variants = ", ".join(sorted(data.get("variants", {}).keys())) or "none"
            row(True, "Handoff contract", f"build/handoff.json (variants: {variants})")
        except Exception as exc:
            row(False, "Handoff contract", f"invalid JSON: {exc}", optional=True)
    else:
        row(False, "Handoff contract", "missing — run `make handoff`", optional=True)

    core = find_libretro_core()
    row(core is not None, "libretro melonDS core", str(core) if core else "run `tools/nds/headless_nds.py --ensure-core`", optional=True)

    saves = find_shared_save_collection()
    if saves is not None:
        try:
            cat = json.loads((saves / "catalog.json").read_text(encoding="utf-8"))
            n = len(cat.get("saves", {}))
            row(True, "Shared save collection", f"{saves} ({n} save(s))")
        except Exception as exc:
            row(False, "Shared save collection", f"unreadable catalog: {exc}", optional=True)
    else:
        row(False, "Shared save collection", "not found (seed under build/save-collection)", optional=True)

    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
