#!/usr/bin/env python3
"""Cross-platform NDS + 3DS parity test runner (thin wrapper over `tools/testbed.py`).

Parity scenarios are declared directly in `tests/replays/scenarios.json` with
`"platforms": ["nds", "3ds"]`. Both platforms share the exact same 1 MiB
Boundless save collection, step DSL, contact-sheet format, and `report.json`
schema.

Usage:
  python3 tools/parity_test.py list
  python3 tools/parity_test.py run boundless-route19-overworld
  python3 tools/parity_test.py run route19-overworld        # alias supported
  python3 tools/parity_test.py run all
  python3 tools/parity_test.py run route19-overworld --nds-only
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = ROOT / "tools"
for _p in (str(ROOT), str(TOOLS_DIR), str(TOOLS_DIR / "port"), str(TOOLS_DIR / "nds")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import testbed  # noqa: E402


def list_parity_scenarios() -> dict[str, dict]:
    scenarios = testbed.load_scenarios_doc().get("scenarios", {})
    return {
        name: spec
        for name, spec in sorted(scenarios.items())
        if "nds" in testbed.scenario_platforms(spec) and "3ds" in testbed.scenario_platforms(spec)
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List dual-platform NDS + 3DS parity scenarios")

    p_run = sub.add_parser("run", help="Run one parity scenario or 'all'")
    p_run.add_argument("target", help="Scenario name/alias or 'all'")
    p_run.add_argument("--variant", default="redux", help="NDS ROM variant (default: redux)")
    p_run.add_argument("--rom", default=None, help="Explicit NDS .nds ROM path")
    p_run.add_argument("--save", default=None, help="Override save slug or .sav path")
    group = p_run.add_mutually_exclusive_group()
    group.add_argument("--nds-only", action="store_true", help="Run only the headless NDS side")
    group.add_argument("--3ds-only", dest="only_3ds", action="store_true", help="Run only the headless 3DS side")

    args = parser.parse_args(argv)
    parity_map = list_parity_scenarios()

    if args.cmd == "list":
        for name, spec in parity_map.items():
            aliases = ", ".join(spec.get("aliases", ()))
            alias_str = f" (aliases: {aliases})" if aliases else ""
            print(f"  • {name:30s} | save={spec.get('save', '?'):26s}{alias_str}")
            if spec.get("description"):
                print(f"      {spec['description']}")
        return 0

    all_scenarios = testbed.load_scenarios_doc().get("scenarios", {})
    try:
        names = testbed.select_scenarios(all_scenarios, name=args.target, platform="both")
    except (KeyError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    run_nds = not args.only_3ds
    run_3ds = not args.nds_only

    ok = True
    for name in names:
        res = testbed.run_parity_scenario(
            name,
            all_scenarios[name],
            run_nds=run_nds,
            run_3ds=run_3ds,
            save_override=args.save,
            variant_override=args.variant,
            rom_override=args.rom,
        )
        testbed.print_report_summary(res)
        if not res["passed"]:
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
