#!/usr/bin/env python3
"""Emit Boundless Redux prep-window audit stubs from curriculum + trainer JSON specs."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURRICULUM_PATH = ROOT / "data" / "redux" / "curriculum.json"
TRAINER_GLOBS = ("trainers_unova.json", "trainers_johto.json", "trainers_routes.json")
OUT_JSON = ROOT / "docs" / "legacy_research" / "boundless_prep_windows.json"
OUT_MD = ROOT / "docs" / "legacy_research" / "BOUNDLESS_PREP_WINDOWS.md"

OPEN_AUDIT_STUBS = {
    "reachable_species_notes": None,
    "evo_mega_pieces": None,
    "held_items_marts": None,
    "moves_tm_tutors": None,
    "catch_up_cost": None,
    "discover_early_activate_later": None,
    "status_berry_answers": None,
    "ai_preferences": None,
}

CAP_LADDER_MARKDOWN = """\
## Redux Normal level-cap ladder (Edge EXP)

Source: [`src/difficulty_rules.c`](../../src/difficulty_rules.c) (`kUnovaRedux`, `kJohtoReduxCaps`, Ghetsis flag `0x0375`); gym ace targets align with `data/redux/curriculum.json` `cap` fields.

| Phase | Badge / milestone band | Normal cap | Notes |
| --- | --- | ---: | --- |
| Unova | Badge 1 → Badge 8 | **13 → 52** | Maps Layer‑1 `kUnovaBase` 15–58 → Redux 13–52 |
| Unova | Post–Team Plasma (pre-Ghetsis) | **57** | Vanilla hook cap 74 split; flag `0x0375` not set |
| Unova | E4 / Iris (post-Ghetsis) | **62** | After Ghetsis defeat |
| Johto | Chuck → Clair (8 badges) | **66 → 80** | `kJohtoReduxCaps`: +2 per badge |
| Johto | VR Silver #3 done → League | **90** | VR gate (`EventWork 0x5182`); stuck at **87** if VR incomplete |
| Postgame | After Johto HoF | **95** | Mt. Silver / Red window (Challenge **+4** on applicable caps) |
| Postgame | Red defeated | **100** | Flag `0x0AFA` |

**Challenge Mode** (Redux only): adds native zone offsets — Unova **+1..+4** by badge band, Johto **+4** on the same ladder (e.g. first gym **14**, Marlon band **56**, late Unova **61/66**, Johto Chuck **70**, Clair **84**, League **94**, Red **99**).

**Easy Mode:** caps **off** (`difficulty == 0`); prep-window audits still describe intended Normal pacing.
"""


def load_trainers_by_id() -> dict[int, dict]:
    by_id: dict[int, dict] = {}
    for name in TRAINER_GLOBS:
        path = ROOT / "data" / "redux" / name
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for tr in data.get("trainers", []):
            tid = tr.get("id")
            if tid is not None:
                by_id[int(tid)] = tr
    return by_id


def ace_level(trainer: dict | None) -> int | None:
    if not trainer:
        return None
    party = trainer.get("pokemon") or []
    if not party:
        return None
    levels = [int(p["level"]) for p in party if "level" in p]
    return max(levels) if levels else None


def ace_species(trainer: dict | None) -> str | None:
    if not trainer:
        return None
    party = trainer.get("pokemon") or []
    if not party:
        return None
    best = max(party, key=lambda p: int(p.get("level", 0)))
    return best.get("species")


def build_milestone_entry(ms: dict, trainers: dict[int, dict]) -> dict:
    trainer_ids = ms.get("trainer_ids") or {}
    normal_id = trainer_ids.get("Normal")
    challenge_id = trainer_ids.get("Challenge")
    normal_tr = trainers.get(int(normal_id)) if normal_id is not None else None
    challenge_tr = trainers.get(int(challenge_id)) if challenge_id is not None else None

    entry = {
        "name": ms["name"],
        "region": ms.get("region"),
        "split": ms.get("split"),
        "category": ms.get("category"),
        "incoming_cap": ms.get("cap"),
        "trainer_ids": trainer_ids,
        "ace_levels": {
            "Normal": ace_level(normal_tr),
            "Challenge": ace_level(challenge_tr),
        },
        "ace_species": {
            "Normal": ace_species(normal_tr),
            "Challenge": ace_species(challenge_tr),
        },
        "gimmick": ms.get("gimmick"),
        "intended_solutions": ms.get("intended_solutions", []),
        **OPEN_AUDIT_STUBS,
    }
    return entry


def solutions_summary(solutions: list) -> str:
    if not solutions:
        return "*(none in curriculum)*"
    lines: list[str] = []
    for s in solutions[:6]:
        species = s.get("species", "?")
        tier = s.get("tier", "?")
        role = (s.get("role") or "").strip()
        src = s.get("source", "")
        tail = f" — {role}" if role else ""
        lines.append(f"- **T{tier}** `{species}` ({src}){tail}")
    if len(solutions) > 6:
        lines.append(f"- *…+{len(solutions) - 6} more in JSON*")
    return "\n".join(lines)


def render_markdown(payload: dict) -> str:
    today = payload["generated"]
    milestones = payload["milestones"]
    lines = [
        "# Boundless Black 2 Redux — prep-window audit (62 milestones)",
        "",
        f"Generated: {today}. Machine-readable export: [boundless_prep_windows.json](boundless_prep_windows.json).",
        "Checklist schema: [PREP_WINDOW_LEARNINGS.md](PREP_WINDOW_LEARNINGS.md). **Open-audit fields are TODO** until blind playtest / ROM proofs land.",
        "",
        CAP_LADDER_MARKDOWN.strip(),
        "",
        "---",
        "",
        "## Milestone windows",
        "",
    ]
    for i, m in enumerate(milestones, 1):
        cap = m.get("incoming_cap")
        ace_n = m.get("ace_levels", {}).get("Normal")
        ace_c = m.get("ace_levels", {}).get("Challenge")
        ace_line = f"Normal ace **Lv {ace_n}**" if ace_n is not None else "Normal ace *TODO*"
        if ace_c is not None:
            ace_line += f"; Challenge ace **Lv {ace_c}**"
        ids = m.get("trainer_ids") or {}
        id_bits = ", ".join(f"{k}=`{v}`" for k, v in sorted(ids.items()))
        lines.extend(
            [
                f"### {i}. {m['name']}",
                "",
                f"| Field | Value |",
                f"| --- | --- |",
                f"| Region / split | {m.get('region')} / {m.get('split')} |",
                f"| Category | `{m.get('category')}` |",
                f"| Incoming cap | **{cap}** |",
                f"| Trainer IDs | {id_bits or '—'} |",
                f"| Boss ace | {ace_line} |",
                "",
                f"**Gimmick:** {m.get('gimmick') or '—'}",
                "",
                "**Intended solutions (curriculum):**",
                "",
                solutions_summary(m.get("intended_solutions") or []),
                "",
                "**Open audit (TODO):**",
                "",
                "| Check | Status |",
                "| --- | --- |",
            ]
        )
        for key in OPEN_AUDIT_STUBS:
            label = key.replace("_", " ")
            lines.append(f"| {label} | TODO |")
        lines.extend(["", "---", ""])
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    curriculum = json.loads(CURRICULUM_PATH.read_text(encoding="utf-8"))
    milestones_raw = curriculum.get("milestones", [])
    if len(milestones_raw) != 62:
        raise SystemExit(f"expected 62 curriculum milestones, got {len(milestones_raw)}")

    trainers = load_trainers_by_id()
    milestones = [build_milestone_entry(ms, trainers) for ms in milestones_raw]

    missing_aces = [
        m["name"]
        for m in milestones
        if m["ace_levels"]["Normal"] is None and m.get("trainer_ids", {}).get("Normal") is not None
    ]
    if missing_aces:
        print(f"warn: {len(missing_aces)} milestones missing Normal ace level (trainer row not found)")

    today = date.today().isoformat()
    payload = {
        "generated": today,
        "description": curriculum.get("description", ""),
        "source": {
            "curriculum": str(CURRICULUM_PATH.relative_to(ROOT)),
            "trainers": list(TRAINER_GLOBS),
        },
        "cap_ladder_notes": {
            "unova_badge_normal": [13, 18, 24, 30, 35, 41, 47, 52],
            "unova_late_normal": [57, 62],
            "johto_normal": [66, 68, 70, 72, 74, 76, 78, 80, 90],
            "postgame_normal": [95, 100],
            "implementation": "src/difficulty_rules.c",
        },
        "milestones": milestones,
        "open_audit_schema": list(OPEN_AUDIT_STUBS.keys()),
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(render_markdown(payload), encoding="utf-8")
    print(f"Wrote {OUT_JSON} ({len(milestones)} milestones)")
    print(f"Wrote {OUT_MD}")


if __name__ == "__main__":
    main()