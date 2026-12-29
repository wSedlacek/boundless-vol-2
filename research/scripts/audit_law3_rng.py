#!/usr/bin/env python3
"""Law 3 RNG audit for Boundless Vol. II trainer JSON specs.

Scans data/unwritten/base/trainers_*.json for AI-held/moved RNG spice called out in
VOL2_PHILOSOPHY / DESIGN_DECISION_LOG:
  BrightPowder, Quick Claw, King's Rock, Double Team, Minimize, OHKO moves.

Exit 0 when no active violations; prints human report to stdout.
See docs/unwritten/reference/DESIGN_PHILOSOPHY.md (Law 3) and docs/unwritten/reference/BALANCE_AUDIT.md.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRAINER_GLOBS = ("trainers_unova.json", "trainers_johto.json", "trainers_routes.json")

LAW3_HELD = frozenset({"BrightPowder", "Quick Claw", "King's Rock", "Kings Rock"})
LAW3_MOVES = frozenset(
    {
        "Double Team",
        "Minimize",
        "Fissure",
        "Guillotine",
        "Horn Drill",
        "Sheer Cold",
    }
)


def load_trainers(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        root = json.load(fh)
    if isinstance(root, dict):
        return root.get("trainers", [])
    return root if isinstance(root, list) else []


def main() -> int:
    violations: list[dict] = []
    notes_with_fixes: list[str] = []
    trainer_count = 0
    mon_count = 0

    for name in TRAINER_GLOBS:
        path = ROOT / "data" / "unwritten" / "base" / name
        if not path.is_file():
            continue
        for tr in load_trainers(path):
            trainer_count += 1
            note = tr.get("note") or ""
            if "Law 3 fix" in note:
                notes_with_fixes.append(f"{tr.get('name')} ({name}): {note[:120]}")
            for poke in tr.get("pokemon") or []:
                mon_count += 1
                item = (poke.get("item") or "").strip()
                moves = poke.get("moves") or []
                species = poke.get("species", "?")
                if item in LAW3_HELD:
                    violations.append(
                        {
                            "file": name,
                            "trainer": tr.get("name"),
                            "role": tr.get("role"),
                            "mode": tr.get("mode"),
                            "kind": "held",
                            "flag": item,
                            "species": species,
                        }
                    )
                for move in moves:
                    if move in LAW3_MOVES:
                        violations.append(
                            {
                                "file": name,
                                "trainer": tr.get("name"),
                                "role": tr.get("role"),
                                "mode": tr.get("mode"),
                                "kind": "move",
                                "flag": move,
                                "species": species,
                            }
                        )

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    print(f"# Law 3 trainer spec audit ({ts})")
    print(f"Files: {', '.join(TRAINER_GLOBS)}")
    print(f"Trainers scanned: {trainer_count:,} · Pokémon slots: {mon_count:,}")
    print()
    print(f"Active violations: {len(violations)}")
    if violations:
        for row in violations:
            print(row)
    else:
        print("  (none — specs are clean)")
    print()
    print(f"Trainer notes documenting prior Law 3 fixes: {len(notes_with_fixes)}")
    for line in notes_with_fixes[:20]:
        print(f"  · {line}")
    if len(notes_with_fixes) > 20:
        print(f"  … and {len(notes_with_fixes) - 20} more")

    print()
    print(
        "Facility gap: Battle Subway / PWT boss sets in trainers_unova.json "
        "(Ingo/Emmet) are Vol. II-curated; full vanilla Subway/PWT roster tables "
        "live in ROM archives — backlog #94 proposes a binary pass, not JSON-only."
    )
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())