#!/usr/bin/env python3
"""Headless NDS testbed backend for pokemon-unwritten (in-process libretro melonDS DS).

Shares the unified scenario catalog (`tests/replays/scenarios.json`), step DSL,
save collection/conditioning (`tools/port/save_factory.py`), contact-sheet
generator, and `report.json` schema via `tools/testbed.py`.

Prefer `python3 tools/testbed.py ... --platform nds` for unified cross-platform
usage; this CLI remains available for direct NDS invocations and exports
helpers (`boot_into_overworld`, `resolve_rom`, `resolve_save`, `ensure_core`)
used by `tools/nds/battle_lab.py`.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = ROOT / "tools"
NDS_TOOLS_DIR = TOOLS_DIR / "nds"
PORT_TOOLS_DIR = TOOLS_DIR / "port"
for _p in (str(ROOT), str(TOOLS_DIR), str(NDS_TOOLS_DIR), str(PORT_TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import headless_nds  # noqa: E402
import replay_harness  # noqa: E402
import save_factory  # noqa: E402
import testbed  # noqa: E402
from workspace import find_libretro_core, global_store_dir, prune_lru, search_roots, sha256_file  # noqa: E402

SCENARIOS_PATH = testbed.SCENARIOS_PATH
OUT_ROOT = ROOT / "build" / "replays" / "nds"
STATE_CACHE_DIR = global_store_dir("nds-state-cache", create=False)

parse_adhoc_keys = testbed.parse_adhoc_keys
print_summary = testbed.print_report_summary


# ---------------------------------------------------------------------------
# Save collection & ROM resolution
# ---------------------------------------------------------------------------

def resolve_save(slug_or_path: str) -> tuple[str, Path]:
    """Resolve a save by shared catalog ID or filesystem path."""
    path, entry = replay_harness.resolve_save(slug_or_path)
    return str(entry.get("id") or path.stem), path


def resolve_rom(variant: str = "vol2", explicit: str | None = None) -> Path:
    if explicit:
        p = Path(explicit).expanduser()
        if not p.is_file():
            raise FileNotFoundError(f"ROM not found: {p}")
        return p.resolve()

    for base in search_roots():
        hf = base / "build" / "handoff.json"
        if hf.is_file():
            try:
                data = json.loads(hf.read_text(encoding="utf-8"))
                v = data.get("variants", {}).get(variant)
                if v and v.get("rom_path"):
                    rp = Path(v["rom_path"])
                    if rp.is_file():
                        return rp.resolve()
            except (OSError, ValueError):
                pass

    rel_map = {
        "vol2": "build/nds/unwritten_base.nds",
        "vol1": "build/nds/bb2_vol1.nds",
        "enhanced": "build/nds/bb2_vol1.nds",
    }
    rel = rel_map.get(variant)
    if rel:
        for base in search_roots():
            cand = base / rel
            if cand.is_file():
                return cand.resolve()
    raise FileNotFoundError(
        f"Could not find NDS ROM for variant {variant!r}. Run `make nds` or pass --rom PATH."
    )


def ensure_core() -> Path:
    found = find_libretro_core()
    if found is not None:
        return found
    return headless_nds.ensure_core()


# ---------------------------------------------------------------------------
# Screenshot capture (writes unified top/bottom/both PNGs)
# ---------------------------------------------------------------------------

def _capture_shot(
    nds: headless_nds.HeadlessNDS,
    out_dir: Path,
    label: str,
    crop: str = "both",
) -> dict:
    w, h, rgb = nds.get_rgb_frame()
    full_path = out_dir / f"{label}.png"
    testbed.write_png_rgb(full_path, w, h, rgb)
    half = h // 2
    stride = w * 3
    top_rgb = rgb[: half * stride]
    bot_rgb = rgb[half * stride :]
    top_path = out_dir / f"{label}_top.png"
    bot_path = out_dir / f"{label}_bot.png"
    testbed.write_png_rgb(top_path, w, half, top_rgb)
    testbed.write_png_rgb(bot_path, w, h - half, bot_rgb)

    norm_crop = testbed.normalize_crop(crop)
    if norm_crop == "top":
        tile = (w, half, top_rgb)
    elif norm_crop == "bottom":
        tile = (w, h - half, bot_rgb)
    else:
        tile = (w, h, rgb)

    return {
        "label": label,
        "top": str(top_path),
        "bottom": str(bot_path),
        "both": str(full_path),
        "path": str(full_path),
        "top_path": str(top_path),
        "bot_path": str(bot_path),
        "width": w,
        "height": h,
        "nonblack_top_pct": round(nds.nonblack_pct("top"), 2),
        "nonblack_bot_pct": round(nds.nonblack_pct("bot"), 2),
        "_tile": tile,
    }


# ---------------------------------------------------------------------------
# Boot sequence with ROM+save SHA-bound savestate caching
# ---------------------------------------------------------------------------

def boot_into_overworld(
    nds: headless_nds.HeadlessNDS,
    *,
    rom_sha: str,
    sav_sha: str,
    mode: str = "cgear_no",
    use_cache: bool = True,
) -> bool:
    """Boot a Boundless save into the overworld (returns True if loaded from cache)."""
    cache_key = f"{rom_sha[:12]}_{sav_sha[:12]}_{mode}.state"
    state_dir = global_store_dir("nds-state-cache")
    state_path = state_dir / cache_key
    if use_cache:
        candidates = [state_path] + [r / "build" / "nds" / "state-cache" / cache_key for r in search_roots()]
        for cand in candidates:
            if cand.is_file():
                try:
                    nds.load_state(cand)
                    nds.run_frames(2)
                    return True
                except Exception:
                    if cand == state_path:
                        cand.unlink(missing_ok=True)

    nds.run_frames(900)
    nds.tap("A", hold=6, gap=180)
    nds.tap("A", hold=6, gap=180)
    nds.tap("START", hold=6, gap=260)
    nds.tap("A", hold=6, gap=160)
    if mode == "cgear_no":
        nds.tap("DOWN", hold=6, gap=30)
        nds.tap("A", hold=6, gap=100)
        nds.tap("A", hold=6, gap=680)
    else:
        nds.run_frames(640)

    if use_cache:
        state_dir.mkdir(parents=True, exist_ok=True)
        try:
            nds.save_state(state_path)
            prune_lru(state_dir, max_entries=30, pattern="*.state", sidecar_suffixes=(".rom_sha256",))
        except Exception:
            pass
    return False


# ---------------------------------------------------------------------------
# Unified Step DSL execution on NDS
# ---------------------------------------------------------------------------

def _execute_steps(
    nds: headless_nds.HeadlessNDS,
    steps: list[dict],
    *,
    out_dir: Path,
    crop: str,
    rom_sha: str,
    sav_sha: str,
    use_cache: bool,
    shots: list[dict],
    ram_reads: dict[str, dict],
    failures: list[str],
    state: dict,
    range_ctx: dict | None = None,
) -> None:
    def advance(n: int) -> None:
        if n <= 0:
            return
        if range_ctx is None:
            nds.run_frames(n)
            return
        step_f = range_ctx["step"]
        prefix = range_ctx["prefix"]
        for _ in range(n):
            nds.run_frames(1)
            if range_ctx["counter"] % step_f == 0:
                idx = range_ctx["idx"]
                shots.append(_capture_shot(nds, out_dir, f"{prefix}_{idx:03d}", crop=crop))
                range_ctx["idx"] = idx + 1
            range_ctx["counter"] += 1

    def press_or_touch(token: str, hold: int, gap: int) -> None:
        touch_xy = testbed.parse_touch_token(token)
        if touch_xy is not None:
            x, y = touch_xy
            if range_ctx is None:
                nds.touch(x, y, hold=hold, gap=gap)
            else:
                nds.set_touch(x, y)
                advance(hold)
                nds.clear_touch()
                advance(gap)
            return
        btn = token.upper()
        # Strip ZL (3DS fast-forward key) gracefully when running shared specs on NDS
        parts = [p for p in btn.split("+") if p and p != "ZL"]
        if not parts:
            advance(hold + gap)
            return
        if len(parts) == 1 and range_ctx is None:
            nds.tap(parts[0], hold=hold, gap=gap)
        else:
            nds.set_buttons(parts)
            advance(hold)
            nds.set_buttons([])
            advance(gap)

    for step in steps:
        if "boot" in step:
            state["boot_cached"] = boot_into_overworld(
                nds,
                rom_sha=rom_sha,
                sav_sha=sav_sha,
                mode=str(step["boot"]),
                use_cache=use_cache,
            )
        elif "wait" in step:
            advance(int(step["wait"]))
        elif "tap" in step:
            tok = str(step["tap"])
            frames = int(step.get("frames", 6))
            gap = int(step.get("gap", 60))
            repeat = int(step.get("repeat", 1))
            for _ in range(repeat):
                press_or_touch(tok, frames, gap)
        elif "hold" in step:
            tok = str(step["hold"])
            frames = int(step.get("frames", 30))
            gap = int(step.get("gap", 0))
            press_or_touch(tok, frames, gap)
        elif "keys" in step and "frames" in step:
            raw_keys = step["keys"]
            tok = "+".join(raw_keys) if isinstance(raw_keys, list) else str(raw_keys)
            press_or_touch(tok, int(step["frames"]), int(step.get("gap", 0)))
        elif "touch" in step:
            xy = step["touch"]
            frames = int(step.get("frames", 6))
            gap = int(step.get("gap", 60))
            repeat = int(step.get("repeat", 1))
            tok = testbed.format_touch_token(int(xy[0]), int(xy[1]))
            for _ in range(repeat):
                press_or_touch(tok, frames, gap)
        elif "shot" in step:
            shots.append(_capture_shot(nds, out_dir, str(step["shot"]), crop=crop))
        elif "shot_done" in step:
            if step["shot_done"]:
                shots.append(_capture_shot(nds, out_dir, "done", crop=crop))
        elif "shot_range" in step and "actions" in step:
            cfg = step["shot_range"]
            sub_ctx = {
                "step": max(1, int(cfg.get("step", 15))),
                "prefix": testbed.validate_slug(str(cfg.get("prefix", "seq"))),
                "counter": 0,
                "idx": 0,
            }
            _execute_steps(
                nds,
                step["actions"],
                out_dir=out_dir,
                crop=crop,
                rom_sha=rom_sha,
                sav_sha=sav_sha,
                use_cache=use_cache,
                shots=shots,
                ram_reads=ram_reads,
                failures=failures,
                state=state,
                range_ctx=sub_ctx,
            )
        elif "repeat" in step and "actions" in step:
            for _ in range(int(step["repeat"])):
                _execute_steps(
                    nds,
                    step["actions"],
                    out_dir=out_dir,
                    crop=crop,
                    rom_sha=rom_sha,
                    sav_sha=sav_sha,
                    use_cache=use_cache,
                    shots=shots,
                    ram_reads=ram_reads,
                    failures=failures,
                    state=state,
                    range_ctx=range_ctx,
                )
        elif "read_ram" in step:
            rr = step["read_ram"]
            addr = int(rr["addr"], 0) if isinstance(rr["addr"], str) else int(rr["addr"])
            size = int(rr["size"])
            label = str(rr.get("label", f"ram_{addr:08x}"))
            raw = nds.read_main_ram(addr, size)
            ram_reads[label] = {"addr": f"0x{addr:08x}", "size": size, "hex": raw.hex()}
        elif "assert_nonblack" in step:
            which = str(step["assert_nonblack"])
            min_pct = float(step.get("min_pct", 1.0))
            pct = nds.nonblack_pct(which)
            if pct < min_pct:
                failures.append(f"nonblack({which})={pct:.2f}% < {min_pct:.2f}%")
        else:
            raise ValueError(f"Unknown NDS scenario step: {step!r}")


def run_scenario(
    name: str,
    spec: dict,
    *,
    variant_override: str | None = None,
    rom_override: str | None = None,
    use_cache: bool = True,
    out_dir: Path | None = None,
) -> dict:
    t0 = time.monotonic()
    variant = variant_override or spec.get("variant", "vol2")
    rom_path = resolve_rom(variant=variant, explicit=rom_override)
    save_path, save_entry = replay_harness.resolve_save(spec["save"])
    save_slug = str(save_entry.get("id") or save_path.stem)
    core_path = ensure_core()

    run_dir = testbed.allocate_run_dir(OUT_ROOT, name, out_dir=out_dir)

    cond_summary: dict | None = None
    temp_cond_dir: tempfile.TemporaryDirectory | None = None
    if spec.get("save_conditions") or spec.get("settings"):
        temp_cond_dir = tempfile.TemporaryDirectory(prefix="bw2-nds-cond-")
        save_path, cond_summary, _, _ = testbed.prepare_conditioned_save(
            save_path,
            save_entry,
            spec,
            collection_dir=replay_harness.COLLECTION_DIR,
            temp_dir=Path(temp_cond_dir.name),
        )

    rom_sha = sha256_file(rom_path)
    sav_sha = sha256_file(save_path)
    crop = testbed.normalize_crop(spec.get("crop", "both"))
    cols = int(spec.get("cols", 3))

    shots: list[dict] = []
    ram_reads: dict[str, dict] = {}
    failures: list[str] = []
    state = {"boot_cached": False}

    try:
        with headless_nds.HeadlessNDS(
            rom_path=rom_path,
            sav_path=save_path,
            core_path=core_path,
            clock=spec.get("clock"),
        ) as nds:
            _execute_steps(
                nds,
                spec.get("steps", []),
                out_dir=run_dir,
                crop=crop,
                rom_sha=rom_sha,
                sav_sha=sav_sha,
                use_cache=use_cache and not spec.get("clock"),
                shots=shots,
                ram_reads=ram_reads,
                failures=failures,
                state=state,
            )
    finally:
        if temp_cond_dir is not None:
            temp_cond_dir.cleanup()

    sheet_path = testbed.build_contact_sheet(shots, run_dir / "sheet.png", crop=crop, cols=cols) if shots else None

    asserts = spec.get("assert", {})
    min_shots = int(asserts.get("min_shots", 0))
    if len(shots) < min_shots:
        failures.append(f"captured {len(shots)} shots < min_shots {min_shots}")
    if asserts.get("distinct_shots"):
        seen = {}
        for shot in shots:
            frame = shot["_tile"][2]
            if frame in seen:
                failures.append(f"shot {shot['label']!r} is identical to {seen[frame]!r}")
            seen[frame] = shot["label"]
    if asserts.get("no_black", True):
        for s in shots:
            if s["nonblack_top_pct"] < 0.5 and s["nonblack_bot_pct"] < 0.5:
                failures.append(f"shot {s['label']!r} is completely black")

    elapsed = round(time.monotonic() - t0, 2)
    clean_shots = [{k: v for k, v in s.items() if k != "_tile"} for s in shots]
    passed = len(failures) == 0
    report = {
        "schema": 2,
        "platform": "nds",
        "scenario": name,
        "name": name,
        "variant": variant,
        "rom_path": str(rom_path),
        "rom_sha256": rom_sha,
        "save": {
            "id": save_slug,
            "sha256": sav_sha,
            "zone_name": save_entry.get("zone_name"),
            "size_bytes": save_entry.get("size_bytes"),
        },
        "save_conditions": cond_summary,
        "clock": spec.get("clock"),
        "boot_cached": state["boot_cached"],
        "duration_sec": elapsed,
        "elapsed_sec": elapsed,
        "output_dir": str(run_dir),
        "out_dir": str(run_dir),
        "sheet": str(sheet_path) if sheet_path else None,
        "shots": clean_shots,
        "ram_reads": ram_reads,
        "result": "pass" if passed else "fail",
        "passed": passed,
        "failures": failures,
    }
    (run_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


# ---------------------------------------------------------------------------
# Direct NDS CLI (delegates shared catalog & saves cleanly to testbed)
# ---------------------------------------------------------------------------

def load_scenarios() -> dict[str, dict]:
    doc = testbed.load_scenarios_doc(SCENARIOS_PATH)
    return {
        k: v for k, v in doc.get("scenarios", {}).items()
        if "nds" in testbed.scenario_platforms(v)
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_saves = sub.add_parser("saves", help="Manage the shared NDS + 3DS save collection")
    replay_harness.add_saves_subparsers(p_saves)

    p_scen = sub.add_parser("scenarios", help="List declarative NDS scenarios")
    p_scen.add_argument("action", choices=("list",), default="list", nargs="?")
    p_scen.add_argument("--tag", default=None)

    p_run = sub.add_parser("run", help="Run one or more NDS scenarios")
    p_run.add_argument("target", nargs="?", default=None, help="Scenario name/alias or 'all'")
    p_run.add_argument("--tag", default=None, help="Run all NDS scenarios matching tag")
    p_run.add_argument("--save", default=None, help="Override save slug or .sav path")
    p_run.add_argument("--variant", default=None, help="ROM variant override (vol2, vol1)")
    p_run.add_argument("--rom", default=None, help="Explicit .nds ROM path")
    p_run.add_argument("--out", type=Path, default=None, help="Output directory")
    p_run.add_argument("--no-cache", action="store_true", help="Disable boot savestate caching")

    p_adhoc = sub.add_parser("adhoc", help="Run a one-off NDS key/touch macro")
    p_adhoc.add_argument("--save", required=True, help="Save slug from catalog or .sav path")
    p_adhoc.add_argument("--name", default="adhoc", help="Run label")
    p_adhoc.add_argument("--keys", required=True, help="Comma-separated macro, e.g. 'X,wait:45,shot:01_menu,touch:120:96'")
    p_adhoc.add_argument("--variant", default="vol2", help="ROM variant (default: vol2)")
    p_adhoc.add_argument("--rom", default=None, help="Explicit .nds ROM path")
    p_adhoc.add_argument("--no-boot", action="store_true", help="Skip automatic overworld boot sequence")
    p_adhoc.add_argument("--no-cache", action="store_true", help="Disable boot savestate caching")
    p_adhoc.add_argument("--crop", choices=("both", "top", "bottom", "bot"), default="both")
    p_adhoc.add_argument("--out", type=Path, default=None)
    save_factory.add_condition_args(p_adhoc)

    p_rep = sub.add_parser("report", help="Print summary for a completed run directory")
    p_rep.add_argument("run_dir", type=Path)

    args = parser.parse_args(argv)

    if args.cmd == "saves":
        return replay_harness.cmd_saves(args)

    if args.cmd == "scenarios":
        scenarios = load_scenarios()
        for name, spec in sorted(scenarios.items()):
            if args.tag and args.tag not in spec.get("tags", []):
                continue
            tags = ",".join(spec.get("tags", []))
            print(f"  • {name:32s} | save={spec.get('save', '?'):26s} | [{tags}]")
            if spec.get("description"):
                print(f"      {spec['description']}")
        return 0

    if args.cmd == "run":
        all_scenarios = testbed.load_scenarios_doc(SCENARIOS_PATH).get("scenarios", {})
        selected = testbed.select_scenarios(all_scenarios, name=args.target, tag=args.tag, platform="nds")
        ok = True
        for name in selected:
            spec = testbed.resolve_scenario_for_platform(name, all_scenarios[name], "nds")
            if args.save:
                spec["save"] = args.save
            rep = run_scenario(
                name,
                spec,
                variant_override=args.variant,
                rom_override=args.rom,
                use_cache=not args.no_cache,
                out_dir=args.out if len(selected) == 1 else None,
            )
            print_summary(rep)
            if not rep["passed"]:
                ok = False
        return 0 if ok else 1

    if args.cmd == "adhoc":
        steps = ([] if args.no_boot else [{"boot": "continue"}]) + parse_adhoc_keys(args.keys)
        spec: dict = {
            "save": args.save,
            "variant": args.variant,
            "crop": testbed.normalize_crop(args.crop),
            "steps": steps,
            "assert": {"no_black": True},
        }
        cond = save_factory.conditions_from_args(args)
        if cond:
            spec["save_conditions"] = cond
        rep = run_scenario(
            args.name,
            spec,
            variant_override=args.variant,
            rom_override=args.rom,
            use_cache=not args.no_cache,
            out_dir=args.out,
        )
        print_summary(rep)
        return 0 if rep["passed"] else 1

    if args.cmd == "report":
        rp = args.run_dir / "report.json" if args.run_dir.is_dir() else args.run_dir
        print_summary(json.loads(rp.read_text(encoding="utf-8")))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
