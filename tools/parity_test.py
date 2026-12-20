#!/usr/bin/env python3
"""Unified cross-platform NDS + 3DS parity test runner.

Runs paired headless scenarios across:
  - NDS: sibling `bw2-boundless/tools/nds_harness.py` (in-process libretro melonDS DS)
  - 3DS: local `bw2-3ds/tools/port/replay_harness.py` (hidden zero-keyboard Azahar sandbox)

Both platforms share the exact same 1 MiB Boundless save fixtures so feature
parity (UI, battle info, overworld, menus, options) can be verified side by side.

Usage:
  python3 tools/parity_test.py list
  python3 tools/parity_test.py run route19-overworld
  python3 tools/parity_test.py run all
  python3 tools/parity_test.py run route19-overworld --nds-only
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = ROOT / "tools"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.workspace import require_bw2_boundless  # noqa: E402

PARITY_SUITES: dict[str, dict] = {
    "route19-overworld": {
        "description": "Route 19 early-game overworld + X-Menu parity on identical 1 MiB save.",
        "save": "boundless-route19-starter",
        "nds_scenario": "nds-route19-overworld",
        "3ds_scenario": "boundless-route19-overworld",
        "3ds_target": "boundless-b2-debug",
    },
    "castelia-double-battle": {
        "description": "Castelia Sewers double battle HUD, Move Select, and Battle Info parity.",
        "save": "boundless-castelia-double",
        "nds_scenario": "nds-castelia-double-battle",
        "3ds_scenario": "boundless-target-select-info",
        "3ds_target": "boundless-b2-debug",
    },
}


def _newest_dir(parent: Path, suffix: str) -> Path | None:
    if not parent.is_dir():
        return None
    matches = sorted(
        (p for p in parent.iterdir() if p.is_dir() and p.name.endswith(suffix)),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return matches[0] if matches else None


def run_nds_side(boundless_repo: Path, scenario: str, variant: str) -> dict:
    venv_py = boundless_repo / ".venv" / "bin" / "python3"
    py = str(venv_py) if venv_py.is_file() else sys.executable
    t0 = time.monotonic()
    proc = subprocess.run(
        [py, str(boundless_repo / "tools" / "nds" / "nds_harness.py"), "run", scenario, "--variant", variant],
        cwd=boundless_repo,
        env={**__import__("os").environ, "PYTHONPATH": str(boundless_repo)},
        capture_output=True,
        text=True,
    )
    elapsed = round(time.monotonic() - t0, 2)
    run_dir = _newest_dir(boundless_repo / "build" / "nds" / "replays", f"-{scenario}")
    rep: dict = {
        "passed": proc.returncode == 0,
        "exit_code": proc.returncode,
        "elapsed_sec": elapsed,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }
    if run_dir and (run_dir / "report.json").is_file():
        rep["report_path"] = str(run_dir / "report.json")
        rep["report"] = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
        rep["sheet"] = rep["report"].get("sheet")
    return rep


def run_3ds_side(scenario: str, target: str) -> dict:
    t0 = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(TOOLS_DIR / "port" / "replay_harness.py"), "run", scenario, "--target", target],
        cwd=ROOT,
        env={**__import__("os").environ, "PYTHONPATH": f"{ROOT}:{TOOLS_DIR / 'port'}"},
        capture_output=True,
        text=True,
    )
    elapsed = round(time.monotonic() - t0, 2)
    run_dir = _newest_dir(ROOT / "build" / "replays", f"-{scenario}")
    rep: dict = {
        "passed": proc.returncode == 0,
        "exit_code": proc.returncode,
        "elapsed_sec": elapsed,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }
    if run_dir and (run_dir / "report.json").is_file():
        rep["report_path"] = str(run_dir / "report.json")
        rep["report"] = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
        sheet = run_dir / "sheet.png"
        if sheet.is_file():
            rep["sheet"] = str(sheet)
    return rep


def run_suite(
    name: str,
    *,
    boundless_repo: Path | None,
    variant: str,
    run_nds: bool,
    run_3ds: bool,
) -> dict:
    spec = PARITY_SUITES[name]
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = ROOT / "build" / "parity" / f"{stamp}-{name}"
    out_dir.mkdir(parents=True, exist_ok=True)

    result: dict = {
        "schema": 1,
        "suite": name,
        "save": spec["save"],
        "out_dir": str(out_dir),
        "nds": None,
        "3ds": None,
    }

    if run_nds:
        assert boundless_repo is not None
        nds_res = run_nds_side(boundless_repo, spec["nds_scenario"], variant)
        if nds_res.get("sheet") and Path(nds_res["sheet"]).is_file():
            dst = out_dir / "nds_sheet.png"
            shutil.copy2(nds_res["sheet"], dst)
            nds_res["copied_sheet"] = str(dst)
        result["nds"] = nds_res

    if run_3ds:
        r3ds_res = run_3ds_side(spec["3ds_scenario"], spec["3ds_target"])
        if r3ds_res.get("sheet") and Path(r3ds_res["sheet"]).is_file():
            dst = out_dir / "3ds_sheet.png"
            shutil.copy2(r3ds_res["sheet"], dst)
            r3ds_res["copied_sheet"] = str(dst)
        result["3ds"] = r3ds_res

    nds_ok = True if result["nds"] is None else bool(result["nds"]["passed"])
    r3ds_ok = True if result["3ds"] is None else bool(result["3ds"]["passed"])
    result["passed"] = nds_ok and r3ds_ok

    (out_dir / "parity_report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def print_result(res: dict) -> None:
    overall = "PASS" if res["passed"] else "FAIL"
    print(f"\n=== Parity Suite: {res['suite']} [{overall}] (save={res['save']}) ===")
    for plat in ("nds", "3ds"):
        sub = res.get(plat)
        if sub is None:
            continue
        st = "PASS" if sub["passed"] else "FAIL"
        print(f"  {plat.upper():3s} [{st}] ({sub['elapsed_sec']}s)")
        if sub.get("copied_sheet"):
            print(f"      sheet:  {sub['copied_sheet']}")
        if not sub["passed"]:
            msg = sub.get("stderr") or sub.get("stdout") or f"exit {sub['exit_code']}"
            for line in msg.splitlines()[-6:]:
                print(f"      err:    {line}")
    print(f"  report: {Path(res['out_dir']) / 'parity_report.json'}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List available cross-platform parity suites")

    p_run = sub.add_parser("run", help="Run one parity suite or 'all'")
    p_run.add_argument("target", help="Suite name or 'all'")
    p_run.add_argument("--boundless-repo", default=None, help="Path to sibling bw2-boundless repo")
    p_run.add_argument("--variant", default="redux", help="NDS ROM variant (default: redux)")
    group = p_run.add_mutually_exclusive_group()
    group.add_argument("--nds-only", action="store_true", help="Run only the headless NDS side")
    group.add_argument("--3ds-only", dest="only_3ds", action="store_true", help="Run only the headless 3DS side")

    args = parser.parse_args()
    if args.cmd == "list":
        for name, spec in sorted(PARITY_SUITES.items()):
            print(f"  • {name:26s} | save={spec['save']:26s} | nds={spec['nds_scenario']} | 3ds={spec['3ds_scenario']}")
            print(f"      {spec['description']}")
        return 0

    names = list(PARITY_SUITES) if args.target == "all" else [args.target]
    for n in names:
        if n not in PARITY_SUITES:
            print(f"ERROR: unknown parity suite {n!r}. Run `parity_test.py list`.", file=sys.stderr)
            return 2

    run_nds = not args.only_3ds
    run_3ds = not args.nds_only
    boundless_repo = require_bw2_boundless(args.boundless_repo) if run_nds else None

    ok = True
    for n in names:
        res = run_suite(
            n,
            boundless_repo=boundless_repo,
            variant=args.variant,
            run_nds=run_nds,
            run_3ds=run_3ds,
        )
        print_result(res)
        if not res["passed"]:
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
