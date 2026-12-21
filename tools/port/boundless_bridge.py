#!/usr/bin/env python3
"""Bridge connecting the NDS ROM build and 3DS CIA packaging in boundless-vol-2.

Supports Vol. I and Vol. II with standard 3D backgrounds or local-only enhanced
background builds (`--local-3d-bgs` / `LOCAL_3D_BGS=1`):
  - Default: reads/refreshes `build/handoff.json`, builds incremental 3DS resident ELF
    (`--compat boundless-b2`), and packages/repackages `build/cia-variants/boundless-b2/bb2_vol2.cia`
    with animated 3D Kyurem banner, 60 FPS HD intro FMVs, and pre-xBRZ `texcache.bin`.
  - `--local-3d-bgs`: builds `build/nds/bb2_vol2_3d.nds` via untracked
    `patches/local/battle_bg_3d_ext.py`, overlays untracked `patches/local/bb2_battle_bg_3d.c`
    into the 3DS ELF build workspace, and packages `build/cia-variants/boundless-b2-3d/bb2_vol2_3d.cia`
    without ever touching tracked files or public `build/handoff.json`.

Usage:
  python3 tools/port/boundless_bridge.py status
  python3 tools/port/boundless_bridge.py recipe [--variant vol2]
  python3 tools/port/boundless_bridge.py sync [--build-nds] [--rebuild-elf] [--local-3d-bgs]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = ROOT / "tools" / "port"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from prepare_project import load_compat_manifest
from tools.workspace import (  # noqa: E402
    BB2_PATCH_VERSION,
    common_repo_root,
    find_boundless_repo,
    find_vanilla_black2,
    require_boundless_repo,
)


def _python_for_boundless(boundless_repo: Path) -> str:
    venv_py = boundless_repo / ".venv" / "bin" / "python3"
    return str(venv_py) if venv_py.is_file() else sys.executable


def load_handoff(boundless_repo: Path, *, refresh: bool = False) -> dict:
    handoff_path = boundless_repo / "build" / "handoff.json"
    if refresh or not handoff_path.is_file():
        emit_script = boundless_repo / "tools" / "nds" / "emit_handoff.py"
        if not emit_script.is_file():
            raise FileNotFoundError(
                f"Missing {emit_script}; run `make handoff` to emit build/handoff.json."
            )
        subprocess.run(
            [_python_for_boundless(boundless_repo), str(emit_script)],
            cwd=boundless_repo,
            env={**__import__("os").environ, "PYTHONPATH": str(boundless_repo)},
            check=True,
        )
    data = json.loads(handoff_path.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError(f"Unsupported handoff schema_version: {data.get('schema_version')!r}")
    return data


def select_variant(handoff: dict, variant: str | None) -> dict:
    variants = handoff.get("variants", {})
    key = variant or handoff.get("default_variant")
    if not key or key not in variants:
        avail = ", ".join(sorted(variants)) or "none"
        raise ValueError(f"Variant {key!r} not found in handoff.json (available: {avail})")
    return variants[key]


def cia_filename_for_variant(variant_key: str) -> str:
    """Return canonical `<bb2_vol{1,2}[_3d]>.cia` output name matching the NDS ROMs."""
    mapping = {
        "vol2": "bb2_vol2.cia",
        "vol2-3d": "bb2_vol2_3d.cia",
        "enhanced": "bb2_vol1.cia",
        "vol1": "bb2_vol1.cia",
        "vol1-3d": "bb2_vol1_3d.cia",
    }
    return mapping.get(variant_key, f"bb2_{variant_key.replace('-', '_')}.cia")


def build_recipe_from_handoff(
    handoff: dict,
    variant_spec: dict,
    *,
    banner_mode: str = "3d",
    use_xdelta: bool = False,
) -> dict:
    compat = handoff["compat_package"]
    base_rom = handoff["base_rom"]

    patches = []
    if use_xdelta and variant_spec.get("patches_complete"):
        for stage in variant_spec["patches"]:
            patches.append({
                "id": stage["id"],
                "format": stage["format"],
                "path": stage["path"],
                "patch_sha256": stage["patch_sha256"],
                "input_sha256": stage["input_sha256"],
                "output_sha256": stage["output_sha256"],
            })
    else:
        # Provide a valid stage entry even in direct-rom mode so recipe validation passes;
        # `build_cia.py --patched-rom` verifies `expected_final_sha256` directly.
        if variant_spec.get("patches"):
            for stage in variant_spec["patches"]:
                patches.append({
                    "id": stage["id"],
                    "format": stage["format"],
                    "path": stage["path"],
                    "patch_sha256": stage["patch_sha256"],
                    "input_sha256": stage["input_sha256"],
                    "output_sha256": stage["output_sha256"],
                })
        else:
            patches.append({
                "id": f"boundless-b2-{variant_spec['key']}-direct",
                "format": "xdelta",
                "path": variant_spec["rom_path"],
                "patch_sha256": variant_spec["rom_sha256"],
                "input_sha256": base_rom["sha256"],
                "output_sha256": variant_spec["rom_sha256"],
            })

    return {
        "schema_version": 1,
        "game_id": "black2",
        "variant_id": compat["variant_id"],
        "cia_filename": cia_filename_for_variant(variant_spec["key"]),
        "content_version": variant_spec["content_version"],
        "save": {
            "dir": compat["save_dir"],
            "schema": compat["save_schema"],
            "size_bytes": compat["save_size_bytes"],
        },
        "presentation": {
            "title_short": "Boundless Black 2",
            "title_long": variant_spec["title_long"],
            "publisher": "boundless-vol-2",
            "banner_mode": banner_mode,
            "kyurem": "black",
        },
        "base_rom": {
            "game": "black2",
            "sha256": base_rom["sha256"],
            "sha1": base_rom["sha1"],
        },
        "patches": patches,
        "expected_final_sha256": variant_spec["rom_sha256"],
        "compatibility_package": {
            "id": compat["id"],
            "version": load_compat_manifest(compat["id"])["version"],
            "mode": "compat-package",
            "allow_executable_changes": True,
            "expected_executable_sha256": variant_spec["executable_sha256"],
            "resource_limits": {
                "max_nitrofs_files": compat.get("max_nitrofs_files", 512),
            },
        },
        "unique_id": compat["unique_id"],
        "title_id": compat["title_id"],
        "product_code": compat["product_code"],
    }


def stage_directory(variant_id: str, key: str) -> str:
    volume = "-vol1" if key in ("vol1", "vol1-3d") else ""
    return variant_id + volume + ("-3d" if key.endswith("-3d") else "")


def _find_staged_cia_report(variant_id: str = "boundless-b2") -> tuple[Path | None, dict | None]:
    rel = Path("build") / "cia-variants" / variant_id / "report.json"
    candidates = [ROOT / rel]
    common = common_repo_root()
    if common is not None:
        candidates.append(common / rel)
    for cand in candidates:
        if cand.is_file() and (cand.parent / "romfs").is_dir():
            try:
                return cand, json.loads(cand.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass
    return None, None


def staged_rom_matches(report: dict | None, variant: dict) -> bool:
    if not report:
        return False
    recipe = report.get("recipe", {})
    return (
        report.get("cia_filename") == cia_filename_for_variant(variant["key"])
        and report.get("compat_version") == load_compat_manifest("boundless-b2")["version"]
        and recipe.get("content_version") == variant["content_version"]
        and recipe.get("final_rom_sha256") == variant["rom_sha256"]
    )


def cmd_status(args: argparse.Namespace) -> int:
    repo = find_boundless_repo(args.boundless_repo)
    if repo is None:
        print("boundless-vol-2 repo: NOT FOUND (pass --boundless-repo)")
        return 1
    print(f"boundless-vol-2 repo: {repo}")
    handoff, v = _resolve_variant(repo, args)
    git_info = handoff.get("git", {})
    print(
        f"Handoff contract:   {v['key']} ({v['content_version']}) | "
        f"git={git_info.get('branch', '?')}@{str(git_info.get('commit', ''))[:8]}"
        f"{' [dirty]' if git_info.get('dirty') else ''}"
    )
    print(f"  NDS ROM:          {v['rom_path']}")
    print(f"  NDS SHA-256:      {v['rom_sha256']}")
    print(f"  Exec components:  {v['executable_count']} modified ARM9/overlays")
    print(f"  XDelta patches:   {'complete' if v['patches_complete'] else 'not built (direct-ROM ready)'}")

    rep_path, rep = _find_staged_cia_report(stage_directory(handoff["compat_package"]["variant_id"], v["key"]))
    if rep is None:
        print("Staged 3DS CIA:     MISSING (run `make 3ds-cia`)")
        return 0
    staged_sha = rep.get("recipe", {}).get("final_rom_sha256")
    state = "IN SYNC" if staged_rom_matches(rep, v) else "STALE (run `make 3ds-cia`)"
    print(f"Staged 3DS CIA:     {rep_path.parent} [{state}]")
    print(f"  Staged ROM SHA:   {staged_sha or '?'}")
    return 0


def cmd_recipe(args: argparse.Namespace) -> int:
    repo = require_boundless_repo(args.boundless_repo)
    handoff, v = _resolve_variant(repo, args)
    recipe = build_recipe_from_handoff(handoff, v, banner_mode=args.banner, use_xdelta=args.xdelta)
    out = args.out or (ROOT / "build" / "boundless" / f"recipe-{v['key']}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(recipe, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote recipe: {out} (variant={v['key']}, rom={v['rom_sha256'][:12]}, exec={v['executable_count']})")
    return 0


def _build_local_3d_handoff_and_variant(repo: Path, vanilla_rom: Path, volume: str) -> tuple[dict, dict]:
    """Construct an in-memory local-only handoff/variant spec for the selected volume."""
    from tools.nds.emit_handoff import CLEAN_B2_SHA1, CLEAN_B2_SHA256, diff_exec_hashes

    rom_path = (repo / "build" / "nds" / f"bb2_{volume}_3d.nds").resolve()
    if not rom_path.is_file():
        raise FileNotFoundError(
            f"Missing local 3D-BG {volume} ROM: {rom_path}. Run `make nds LOCAL_3D_BGS=1` first."
        )
    raw = rom_path.read_bytes()
    rom_sha256 = hashlib.sha256(raw).hexdigest()
    rom_sha1 = hashlib.sha1(raw).hexdigest()
    del raw
    exec_hashes = diff_exec_hashes(vanilla_rom, rom_path, {})
    handoff = {
        "schema_version": 1,
        "base_rom": {
            "game": "black2",
            "sha256": CLEAN_B2_SHA256,
            "sha1": CLEAN_B2_SHA1,
            "local_path": str(vanilla_rom),
        },
        "compat_package": {
            "id": "boundless-b2",
            "variant_id": "boundless-b2",
            "unique_id": "0xB2D61",
            "title_id": "000400000B2D6100",
            "product_code": "CTR-H-BB2C",
            "save_dir": "sdmc:/3ds/pokebw-3ds/boundless-b2",
            "save_schema": "boundless-1m",
            "save_size_bytes": 1048576,
            "max_nitrofs_files": 512,
        },
    }
    variant_spec = {
        "key": f"{volume}-3d",
        "content_version": f"{BB2_PATCH_VERSION}-{volume}",
        "title_long": "Pokémon Boundless Black 2 Vol. I" if volume == "vol1" else "Pokémon Boundless Black 2 Vol. II",
        "rom_path": str(rom_path),
        "rom_sha256": rom_sha256,
        "rom_sha1": rom_sha1,
        "executable_sha256": exec_hashes,
        "executable_count": len(exec_hashes),
        "patches": [],
        "patches_complete": False,
    }
    return handoff, variant_spec


def _resolve_variant(repo: Path, args: argparse.Namespace) -> tuple[dict, dict]:
    if args.local_3d_bgs:
        vanilla_rom = find_vanilla_black2(args.vanilla_rom)
        if vanilla_rom is None:
            raise FileNotFoundError("Missing clean Black 2 ROM. Pass --vanilla-rom or set BLACK2_ROM.")
        return _build_local_3d_handoff_and_variant(repo, vanilla_rom, args.variant or "vol2")
    handoff = load_handoff(repo, refresh=args.refresh)
    return handoff, select_variant(handoff, args.variant)


def cmd_sync(args: argparse.Namespace) -> int:
    repo = require_boundless_repo(args.boundless_repo)
    local_3d = bool(args.local_3d_bgs)

    if args.build_nds:
        make_cmd = ["make", "-C", str(repo), "nds"]
        if local_3d:
            make_cmd.append("LOCAL_3D_BGS=1")
        print(f"Running `{' '.join(make_cmd)}`...", flush=True)
        subprocess.run(make_cmd, check=True)

    handoff, v = _resolve_variant(repo, args)
    vanilla_rom = find_vanilla_black2(args.vanilla_rom or handoff["base_rom"].get("local_path"))

    # Step 1: Ensure resident ELF is built (fast incremental!)
    elf_path = ROOT / "build" / "project" / "black2-boundless-b2" / "resident" / "black2-resident.elf"
    elf_report = elf_path.parent / "report.json"
    elf_3d_mismatch = False
    if elf_report.is_file():
        try:
            elf_3d_mismatch = bool(json.loads(elf_report.read_text(encoding="utf-8")).get("local_3d_bgs", False)) != local_3d
        except (OSError, ValueError):
            elf_3d_mismatch = True

    if args.rebuild_elf or not elf_path.is_file() or elf_3d_mismatch:
        mode_label = "local 3D BGs" if local_3d else "standard 3D BGs"
        print(f"Building incremental 3DS resident ELF (--compat boundless-b2, {mode_label})...", flush=True)
        cmd = [sys.executable, str(TOOLS_DIR / "build_sdk.py"), "--compat", "boundless-b2"]
        if local_3d:
            cmd.append("--local-3d-bgs")
        if args.clean_elf:
            cmd.append("--clean")
        subprocess.run(cmd, cwd=ROOT, check=True)

    if args.also_debug:
        print("Building incremental 3DS debug ELF (--compat boundless-b2 --debug)...", flush=True)
        cmd_dbg = [sys.executable, str(TOOLS_DIR / "build_sdk.py"), "--compat", "boundless-b2", "--debug"]
        if local_3d:
            cmd_dbg.append("--local-3d-bgs")
        subprocess.run(cmd_dbg, cwd=ROOT, check=True)

    # Step 2: Check whether staged RomFS already matches the NDS ROM and output filename
    base_variant_id = handoff["compat_package"]["variant_id"]
    stage_variant_dir = stage_directory(base_variant_id, v["key"])
    staged_path, staged_rep = _find_staged_cia_report(stage_variant_dir)
    output_dir = ROOT / "build" / "cia-variants" / stage_variant_dir
    if not args.force_romfs and staged_rom_matches(staged_rep, v):
        print(
            f"Staged RomFS already matches {v['key']} ({v['rom_sha256'][:12]}); "
            f"running fast --repackage {stage_variant_dir}...",
            flush=True,
        )
        subprocess.run(
            [sys.executable, str(TOOLS_DIR / "build_cia.py"), "--repackage", str(staged_path.parent),
             "--output-dir", str(output_dir)],
            cwd=ROOT,
            check=True,
        )
        return 0

    # Step 3: Full RomFS refresh (direct-ROM fast path by default)
    if vanilla_rom is None:
        raise FileNotFoundError(
            "Clean Pokémon Black 2 (USA, Europe).nds not found. Pass --vanilla-rom or set BLACK2_ROM."
        )

    use_xdelta = bool(args.xdelta and v.get("patches_complete") and not local_3d)
    recipe = build_recipe_from_handoff(handoff, v, banner_mode="3d", use_xdelta=use_xdelta)
    recipe_path = ROOT / "build" / "boundless" / f"recipe-{v['key']}.json"
    recipe_path.parent.mkdir(parents=True, exist_ok=True)
    recipe_path.write_text(json.dumps(recipe, indent=2) + "\n", encoding="utf-8")

    cia_cmd = [
        sys.executable,
        str(TOOLS_DIR / "build_cia.py"),
        "--recipe",
        str(recipe_path),
        "--rom",
        str(vanilla_rom),
        "--banner",
        "3d",
    ]
    cia_cmd.extend(["--output-dir", str(output_dir)])
    if not use_xdelta:
        cia_cmd.extend(["--patched-rom", v["rom_path"]])

    print(
        f"Packaging Boundless CIA ({v['key']}, "
        f"{'xdelta chain' if use_xdelta else 'direct verified ROM'})...",
        flush=True,
    )
    subprocess.run(cia_cmd, cwd=ROOT, check=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--boundless-repo", default=None, help="Optional repo root override")
        p.add_argument("--variant", choices=("vol1", "vol2"), default=None, help="Variant key (vol2 or vol1; default: vol2)")

        p.add_argument("--vanilla-rom", default=None, help="Path to clean Pokémon Black 2 .nds")
        p.add_argument(
            "--local-3d-bgs",
            action="store_true",
            default=(os.environ.get("LOCAL_3D_BGS") == "1" or os.environ.get("BOUNDLESS_LOCAL_3D_BGS") == "1"),
            help="Local-only build using untracked patches/local/ 3D battle backgrounds",
        )

    p_st = sub.add_parser("status", help="Show NDS <-> 3DS CIA sync status")
    add_common(p_st)
    p_st.add_argument("--refresh", action="store_true", help="Re-run emit_handoff.py before checking")

    p_rec = sub.add_parser("recipe", help="Generate a validated CIA recipe JSON from handoff.json")
    add_common(p_rec)
    p_rec.add_argument("--out", type=Path, default=None)
    p_rec.add_argument("--xdelta", action="store_true", help="Pin full xdelta patch stages")
    p_rec.add_argument("--refresh", action="store_true")

    p_sync = sub.add_parser("sync", help="Build/sync NDS ROM + 3DS resident ELF + 3DS CIA")
    add_common(p_sync)
    p_sync.add_argument("--build-nds", action="store_true", help="Rebuild NDS Vol. I + Vol. II ROM first")
    p_sync.add_argument("--rebuild-elf", action="store_true", help="Rebuild incremental 3DS resident ELF")
    p_sync.add_argument("--clean-elf", action="store_true", help="Force clean 3DS ELF build")
    p_sync.add_argument("--also-debug", action="store_true", help="Also rebuild boundless-b2 debug ELF")
    p_sync.add_argument("--force-romfs", action="store_true", help="Force full RomFS repack even if SHA matches")
    p_sync.add_argument("--xdelta", action="store_true", help="Decode full .xdelta chain instead of direct verified ROM")
    p_sync.set_defaults(refresh=True)

    args = parser.parse_args()
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd == "recipe":
        args.banner = "3d"
        return cmd_recipe(args)
    if args.cmd == "sync":
        return cmd_sync(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
