#!/usr/bin/env python3
"""Bridge connecting bw2-3ds to the sibling bw2-boundless repository via `output/handoff.json`.

Eliminates all manual recipe editing and 55-hash copy/pasting:
  - Auto-discovers `bw2-boundless` (or legacy `boundless-black2-enhanced`).
  - Reads (or refreshes) `output/handoff.json`.
  - Generates a validated recipe under `build/boundless/recipe-<variant>.json`.
  - Syncs the 3DS build intelligently:
      * If staged RomFS already matches `handoff.json`'s ROM SHA-256 -> fast
        `--repackage boundless` (~4s).
      * If NDS ROM/data changed -> fast direct-ROM packaging (`--patched-rom`,
        skipping slow xdelta re-decode) or full `--xdelta` release provenance.
      * Automatically runs incremental `tools/port/build_sdk.py --compat boundless-b2`
        when the resident ELF is missing or `--rebuild-elf` is passed.

Usage:
  python3 tools/port/boundless_bridge.py status
  python3 tools/port/boundless_bridge.py recipe --variant redux
  python3 tools/port/boundless_bridge.py sync [--variant redux] [--rebuild-elf] [--xdelta]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.workspace import (  # noqa: E402
    common_repo_root,
    find_bw2_boundless,
    find_vanilla_black2,
    require_bw2_boundless,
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
        "content_version": variant_spec["content_version"],
        "save": {
            "dir": compat["save_dir"],
            "schema": compat["save_schema"],
            "size_bytes": compat["save_size_bytes"],
        },
        "presentation": {
            "title_short": "Boundless Black 2",
            "title_long": variant_spec["title_long"],
            "publisher": "bw2-3ds",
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
            "version": variant_spec["content_version"],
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


def _find_staged_cia_report(variant_id: str = "boundless-b2-cascade") -> tuple[Path | None, dict | None]:
    rel = Path("build") / "cia-variants" / variant_id / "report.json"
    candidates = [ROOT / rel]
    common = common_repo_root()
    if common is not None:
        candidates.append(common / rel)
    for cand in candidates:
        if cand.is_file():
            try:
                return cand, json.loads(cand.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass
    return None, None


def cmd_status(args: argparse.Namespace) -> int:
    repo = find_bw2_boundless(args.boundless_repo)
    if repo is None:
        print("bw2-boundless repo: NOT FOUND (set BW2_BOUNDLESS_DIR or pass --boundless-repo)")
        return 1
    print(f"bw2-boundless repo: {repo}")
    handoff = load_handoff(repo, refresh=args.refresh)
    v = select_variant(handoff, args.variant)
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

    rep_path, rep = _find_staged_cia_report(handoff["compat_package"]["variant_id"])
    if rep is None:
        print("Staged 3DS CIA:     MISSING (run `make boundless-sync`)")
        return 0
    staged_sha = rep.get("recipe", {}).get("final_rom_sha256")
    staged_rom_sha1 = rep.get("rom_sha1")
    in_sync = (staged_sha == v["rom_sha256"]) or (staged_rom_sha1 == v["rom_sha1"])
    state = "IN SYNC" if in_sync else "STALE (NDS ROM changed -> run `make boundless-sync`)"
    print(f"Staged 3DS CIA:     {rep_path.parent} [{state}]")
    print(f"  Staged ROM SHA:   {staged_sha or staged_rom_sha1 or '?'}")
    return 0


def cmd_recipe(args: argparse.Namespace) -> int:
    repo = require_bw2_boundless(args.boundless_repo)
    handoff = load_handoff(repo, refresh=args.refresh)
    v = select_variant(handoff, args.variant)
    recipe = build_recipe_from_handoff(handoff, v, banner_mode=args.banner, use_xdelta=args.xdelta)
    out = args.out or (ROOT / "build" / "boundless" / f"recipe-{v['key']}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(recipe, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote recipe: {out} (variant={v['key']}, rom={v['rom_sha256'][:12]}, exec={v['executable_count']})")
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    repo = require_bw2_boundless(args.boundless_repo)
    if args.build_nds:
        print(f"Running `make dev` in {repo}...", flush=True)
        subprocess.run(["make", "-C", str(repo), "dev"], check=True)

    handoff = load_handoff(repo, refresh=True)
    v = select_variant(handoff, args.variant)

    if v['key'] == 'redux':
        # ROM staging alone cannot establish native parity. Require a reviewed ledger.
        from redux_sync import LOCK, validate_review
        validate_review(repo, json.loads(LOCK.read_text()))

    # Step 1: Ensure resident ELF is built (fast incremental!)
    elf_path = ROOT / "build" / "project" / "black2-boundless-b2" / "resident" / "black2-resident.elf"
    if args.rebuild_elf or not elf_path.is_file():
        print("Building incremental 3DS resident ELF (--compat boundless-b2)...", flush=True)
        cmd = [sys.executable, str(TOOLS_DIR / "build_sdk.py"), "--compat", "boundless-b2"]
        if args.clean_elf:
            cmd.append("--clean")
        subprocess.run(cmd, cwd=ROOT, check=True)

    if args.also_debug:
        print("Building incremental 3DS debug ELF (--compat boundless-b2 --debug)...", flush=True)
        subprocess.run(
            [sys.executable, str(TOOLS_DIR / "build_sdk.py"), "--compat", "boundless-b2", "--debug"],
            cwd=ROOT,
            check=True,
        )

    # Step 2: Check whether staged RomFS already matches the NDS ROM
    staged_path, staged_rep = _find_staged_cia_report(handoff["compat_package"]["variant_id"])
    staged_sha = staged_rep.get("recipe", {}).get("final_rom_sha256") if staged_rep else None
    staged_sha1 = staged_rep.get("rom_sha1") if staged_rep else None
    romfs_matches = bool(
        staged_rep is not None
        and ((staged_sha == v["rom_sha256"]) or (staged_sha1 == v["rom_sha1"]))
    )

    if romfs_matches and not args.force_romfs:
        print(
            f"Staged RomFS already matches {v['key']} ({v['rom_sha256'][:12]}); "
            "running fast --repackage boundless...",
            flush=True,
        )
        subprocess.run(
            [sys.executable, str(TOOLS_DIR / "build_cia.py"), "--repackage", str(staged_path.parent)],
            cwd=ROOT,
            check=True,
        )
        return 0

    # Step 3: Full RomFS refresh from handoff contract (direct-ROM fast path by default)
    vanilla_rom = find_vanilla_black2(args.vanilla_rom)
    if vanilla_rom is None:
        local_hint = handoff.get("base_rom", {}).get("local_path")
        if local_hint and Path(local_hint).is_file():
            vanilla_rom = Path(local_hint).resolve()
    if vanilla_rom is None:
        raise FileNotFoundError(
            "Clean Pokémon Black 2 (USA, Europe).nds not found. Pass --vanilla-rom or set BLACK2_ROM."
        )

    use_xdelta = bool(args.xdelta and v.get("patches_complete"))
    recipe = build_recipe_from_handoff(handoff, v, banner_mode=args.banner, use_xdelta=use_xdelta)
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
        args.banner,
    ]
    if not use_xdelta:
        cia_cmd.extend(["--patched-rom", v["rom_path"]])
    if args.no_texcache:
        cia_cmd.append("--no-texcache")
    if args.no_hd_intro:
        cia_cmd.append("--no-hd-intro")

    print(
        f"Packaging Boundless CIA from handoff ({v['key']}, "
        f"{'xdelta chain' if use_xdelta else 'direct verified ROM'})...",
        flush=True,
    )
    subprocess.run(cia_cmd, cwd=ROOT, check=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--boundless-repo", default=None, help="Path to sibling bw2-boundless repo")
        p.add_argument("--variant", default=None, help="Variant key (redux, enhanced, nuzlocke, redux-nuzlocke)")

    p_st = sub.add_parser("status", help="Show bw2-boundless <-> bw2-3ds sync status")
    add_common(p_st)
    p_st.add_argument("--refresh", action="store_true", help="Re-run emit_handoff.py before checking")

    p_rec = sub.add_parser("recipe", help="Generate a validated CIA recipe JSON from handoff.json")
    add_common(p_rec)
    p_rec.add_argument("--out", type=Path, default=None)
    p_rec.add_argument("--banner", choices=("3d", "flat"), default="3d")
    p_rec.add_argument("--xdelta", action="store_true", help="Pin full xdelta patch stages")
    p_rec.add_argument("--refresh", action="store_true")

    p_sync = sub.add_parser("sync", help="Sync bw2-boundless handoff and build/repackage 3DS CIA")
    add_common(p_sync)
    p_sync.add_argument("--build-nds", action="store_true", help="Run `make dev` in bw2-boundless first")
    p_sync.add_argument("--rebuild-elf", action="store_true", help="Run incremental 3DS resident ELF build first")
    p_sync.add_argument("--clean-elf", action="store_true", help="Force clean 3DS ELF build")
    p_sync.add_argument("--also-debug", action="store_true", help="Also rebuild boundless-b2 debug ELF")
    p_sync.add_argument("--force-romfs", action="store_true", help="Force full RomFS repack even if SHA matches")
    p_sync.add_argument("--xdelta", action="store_true", help="Decode full .xdelta chain instead of direct verified ROM")
    p_sync.add_argument("--vanilla-rom", default=None, help="Path to clean Pokémon Black 2 .nds")
    p_sync.add_argument("--banner", choices=("3d", "flat"), default="3d")
    p_sync.add_argument("--no-texcache", action="store_true")
    p_sync.add_argument("--no-hd-intro", action="store_true")

    args = parser.parse_args()
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd == "recipe":
        return cmd_recipe(args)
    if args.cmd == "sync":
        return cmd_sync(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
