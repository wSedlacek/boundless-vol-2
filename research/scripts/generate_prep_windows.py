#!/usr/bin/env python3
"""Emit Boundless Vol. II prep-window audit stubs from curriculum + trainer JSON specs.

Also fills structural mart / Mega / TM pointer fields from economy_marts.json
(see research/notes/audits/PREP_WINDOW_MEGA_AND_MART_AUDIT.md).
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.unwritten.base_preparation import battles, ceilings

CURRICULUM_PATH = ROOT / "data" / "unwritten" / "base" / "curriculum.json"
MARTS_PATH = ROOT / "data" / "unwritten" / "base" / "economy_marts.json"
ECONOMY_ITEMS_PATH = ROOT / "data" / "unwritten" / "base" / "economy_items.json"
TRAINER_GLOBS = ("trainers_unova.json", "trainers_johto.json", "trainers_routes.json")
OUT_JSON = ROOT / "research" / "notes" / "audits" / "boundless_prep_windows.json"
OUT_MD = ROOT / "research" / "notes" / "audits" / "BOUNDLESS_PREP_WINDOWS.md"

# Fields left None until blind playtest / ROM proofs land.
OPEN_AUDIT_STUBS = {
    "reachable_species_notes": None,
    "catch_up_cost": None,
    "ai_preferences": None,
}

# Defeat Burgh → Scizorite + Mega Ring (DIFFICULTY_ANATOMY.md; VOL2_PHILOSOPHY Law 6c).
MEGA_RING_UNLOCK = {
    "after_milestone": "Burgh (Castelia Gym)",
    "split_gate": 2,
    "player_can_mega_from_split": 3,  # Elesa onward = symmetric Mega vs Mega
    "notes": (
        "Burgh fields Mega Scizor as the Mega exam *before* the player earns the Ring. "
        "Player Mega Evolution unlocks with Scizorite + Mega Ring on Burgh victory "
        "(Route 4 / Key Stone pacing per DIFFICULTY_ANATOMY.md)."
    ),
}

# Law 6d story Mega Stone unlock splits (tools/unwritten/validate_base.py _STORY_MEGA_STONES_6D).
# Stone listed at split N is the *unlock* band; species line must be obtainable by then.
STORY_MEGA_STONES_BY_SPLIT: dict[int, list[str]] = {
    3: [
        "Scizorite",
        "Manectite",
        "Pyroarite",
        "Mawilite",
        "Garbodorite G",
        "Butterfreeite G",
        "Beedrillite",
        "Clefablite",
        "Pikachunite G",
        "Garchompite",
    ],
    4: [
        "Eelektrossite",
        "Skarmorite",
        "Meowsticite",
        "Chesnaughtite",
        "Delphoxite",
        "Greninjite",
    ],
    5: [
        "Kangaskhanite",
        "Slowbronite",
        "Medichamite",
        "Victreebelite",
        "Absolite",
    ],
    6: [
        "Altarianite",
        "Pinsirite",
        "Alakazite",
        "Audinite",
        "Gyaradosite",
        "Barbaracite",
        "Abomasite",
        "Glalitite",
        "Froslassite",
        "Kinglerite G",
        "Golisopite",
        "Tatsugirinite",
        "Copperajite G",
        "Orbeetlite G",
        "Grimmsnarlite G",
        "Duraludonite G",
        "Falinksite",
        "Cinderacite G",
        "Rillaboomite G",
        "Inteleonite G",
    ],
    7: ["Drampanite", "Sharpedonite", "Laprasite G"],
    8: ["Dragoninite"],
}

# Documented discover-early / activate-later structural candidates (not playtest-proved).
DISCOVER_EARLY_CANDIDATES = [
    {
        "piece": "Beedrillite",
        "discover": "Lostlorn Forest overworld (economy_items mega_swap; Split 3)",
        "activate_later": "Needs Mega Ring (post-Burgh) + Beedrill line under cap",
        "pattern": "Heartfelt Staraptite-style stone-in-bag before full power",
    },
    {
        "piece": "Pinsirite",
        "discover": "Route 12 script gift (Split 6; swapped with Beedrillite for Law 6d)",
        "activate_later": "Pinsir wild on Route 12 band; Mega after Ring already owned",
        "pattern": "Stone + species co-located at midgame",
    },
    {
        "piece": "Scizorite + Mega Ring",
        "discover": "Burgh victory reward (Split 2→3)",
        "activate_later": "First player Mega usable into Elesa window (cap 30)",
        "pattern": "Exam boss Mega → trophy that unlocks player Mega",
    },
    {
        "piece": "Riolu → Lucario",
        "discover": "Floccesy Ranch (curriculum T1 vs Cheren)",
        "activate_later": "Evolves at Lv 24. Lucarionite is League-band",
        "pattern": "Early recruit, delayed fully-evolved / Mega payoff",
    },
    {
        "piece": "Magnemite line → Magnezone",
        "discover": "Virbank Complex (Roxie/Skyla solutions)",
        "activate_later": "Magnetic Field / level evo timing vs Driftveil–Mistralton caps",
        "pattern": "Replacement-team mid-evo loop (#8)",
    },
]

CAP_LADDER_MARKDOWN = """\
## Vol. II Normal level-cap ladder (Edge EXP)

Source: [`nds/payload/difficulty_rules.c`](../../nds/payload/difficulty_rules.c) (`kUnovaVol2`, `kJohtoBaseCaps`, Ghetsis flag `0x0375`); gym ace targets align with `data/unwritten/base/curriculum.json` `cap` fields.

| Phase | Badge / milestone band | Normal cap | Notes |
| --- | --- | ---: | --- |
| Unova | Badge 1 → Badge 8 | **13 → 52** | Maps Layer‑1 `kUnovaBase` 15–58 → Vol. II 13–52 |
| Unova | Post–Team Plasma (pre-Ghetsis) | **57** | Vanilla hook cap 74 split; flag `0x0375` not set |
| Unova | E4 / Iris (post-Ghetsis) | **62** | After Ghetsis defeat |
| Johto | Chuck → Clair (8 badges) | **66 → 80** | `kJohtoBaseCaps`: +2 per badge |
| Johto | VR Silver #3 done → League | **90** | VR gate (`EventWork 0x5182`); stuck at **87** if VR incomplete |
| Postgame | After Johto HoF | **95** | Mt. Silver / Red window (Challenge shares player cap **95** while enemies get `+4` offsets) |
| Postgame | Red defeated | **100** | Flag `0x0AFA` |

**Challenge Mode** (Vol. II only): shares the **same Edge EXP player cap ladder** as Normal (`13 → 62`, `66 → 80 → 87 → 90 → 95`), so native zone offsets (Unova `+1..+4`, Johto `+4`) stay active *above* the player cap.

**Easy Mode:** caps **off** (`difficulty == 0`); prep-window audits still describe intended Normal pacing.

**Mega Ring:** post-Burgh (`Scizorite` + Ring). See [PREP_WINDOW_MEGA_AND_MART_AUDIT.md](PREP_WINDOW_MEGA_AND_MART_AUDIT.md).
"""


def load_trainers_by_id() -> dict[int, dict]:
    by_id: dict[int, dict] = {}
    for name in TRAINER_GLOBS:
        path = ROOT / "data" / "unwritten" / "base" / name
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for tr in data.get("trainers", []):
            tid = tr.get("id")
            if tid is not None:
                by_id[int(tid)] = tr
    return by_id


def mart_stock(mart: dict) -> list[str]:
    return list(mart.get("replace_items") or []) + list(mart.get("add_items") or [])


def load_mart_index() -> dict:
    data = json.loads(MARTS_PATH.read_text(encoding="utf-8"))
    by_split: dict[int, list[dict]] = {}
    specialty: list[dict] = []
    tm_clerks: list[dict] = []
    for mart in data.get("marts", []):
        split = int(mart.get("split", 99))
        loc = mart.get("location") or ""
        entry = {
            "mart_id": mart.get("mart_id"),
            "split": split,
            "location": loc,
            "items": mart_stock(mart),
            "note": mart.get("note") or "",
        }
        by_split.setdefault(split, []).append(entry)
        if entry["mart_id"] > 5:
            specialty.append(entry)
        if any(item.startswith("TM") for item in entry["items"]):
            tm_clerks.append(entry)
    return {"by_split": by_split, "specialty": specialty, "tm_clerks": tm_clerks}


def specialty_available_at_split(specialty: list[dict], split: int | None) -> list[dict]:
    if split is None:
        return []
    return [m for m in specialty if int(m["split"]) <= int(split)]


def status_answers_from_marts(marts: list[dict]) -> list[str]:
    keys = (
        "Pecha Berry",
        "Chesto Berry",
        "Cheri Berry",
        "Rawst Berry",
        "Aspear Berry",
        "Lum Berry",
        "Sitrus Berry",
        "Oran Berry",
    )
    found: list[str] = []
    seen: set[str] = set()
    for m in marts:
        for item in m["items"]:
            if item in keys and item not in seen:
                seen.add(item)
                found.append(item)
    return found


def setup_sponsors_from_marts(marts: list[dict]) -> list[str]:
    keys = (
        "Power Herb",
        "White Herb",
        "Mental Herb",
        "Focus Sash",
        "Heavy-Duty Boots",
        "Safety Goggles",
        "Life Orb",
        "Choice Band",
        "Choice Specs",
        "Choice Scarf",
        "Weakness Policy",
        "Assault Vest",
        "Ability Capsule",
    )
    found: list[str] = []
    seen: set[str] = set()
    for m in marts:
        for item in m["items"]:
            if item in keys and item not in seen:
                seen.add(item)
                found.append(item)
    return found


def stones_unlocking_by_split(split: int | None) -> list[str]:
    if split is None:
        return []
    out: list[str] = []
    for s, stones in sorted(STORY_MEGA_STONES_BY_SPLIT.items()):
        if s <= int(split):
            out.extend(stones)
    return out


def load_economy_mega_notes() -> list[dict]:
    if not ECONOMY_ITEMS_PATH.is_file():
        return []
    data = json.loads(ECONOMY_ITEMS_PATH.read_text(encoding="utf-8"))
    notes: list[dict] = []
    for it in data.get("items", []):
        new_item = it.get("new_item") or ""
        if it.get("mega_swap") or (
            new_item.endswith("ite") and new_item not in ("Eviolite", "Meteorite")
        ):
            notes.append(
                {
                    "item": new_item,
                    "zone": it.get("zone"),
                    "split": it.get("split"),
                    "reason": (it.get("reason") or "")[:160],
                }
            )
    return notes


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


def candidate_gate_coverage(solutions: list) -> dict:
    """Summarize curriculum intended_solutions as candidate-gate coverage (#10)."""
    by_tier: dict[str, list[str]] = {}
    for s in solutions:
        tier = str(s.get("tier", "?"))
        sp = s.get("species", "?")
        by_tier.setdefault(f"T{tier}", []).append(sp)
    return {
        "count": len(solutions),
        "by_tier": {k: v for k, v in sorted(by_tier.items())},
        "species": [s.get("species") for s in solutions],
    }


def tm_notes_for_milestone(ms: dict, tm_clerks: list[dict]) -> dict:
    """Honest TM pointers — no fabricated field-TM inventory (#5)."""
    split = ms.get("split")
    sols = ms.get("intended_solutions") or []
    curriculum_tms = sorted(
        {s.get("tm") for s in sols if s.get("tm")},
        key=lambda x: (len(str(x)), str(x)),
    )
    clerks_here = [
        {
            "mart_id": c["mart_id"],
            "location": c["location"],
            "split": c["split"],
            "tm_count": len([i for i in c["items"] if str(i).startswith("TM")]),
        }
        for c in tm_clerks
        if split is not None and int(c["split"]) <= int(split)
    ]
    return {
        "curriculum_solution_tms": curriculum_tms,
        "optional_tms": sorted({s["optional_tm"] for s in sols if s.get("optional_tm")}),
        "tm_clerks_unlocked_by_split": clerks_here,
        "docs": [
            "docs/unwritten/reference/MOVE_AND_LEARNSET_CHANGES.md",
            "docs/unwritten/reference/ITEMS_AND_MARTS.md",
            "data/unwritten/base/balance_learnsets.json",
        ],
        "todo": (
            "Per-window field TM / tutor inventory under incoming cap is not fully "
            "machine-mapped (no machines.json in repo). Expand via ROM/script audit."
        ),
    }


def build_milestone_entry(
    ms: dict,
    trainers: dict[int, dict],
    mart_index: dict,
    economy_mega: list[dict],
) -> dict:
    trainer_ids = ms.get("trainer_ids") or {}
    normal_id = trainer_ids.get("Normal")
    challenge_id = trainer_ids.get("Challenge")
    normal_tr = trainers.get(int(normal_id)) if normal_id is not None else None
    challenge_tr = trainers.get(int(challenge_id)) if challenge_id is not None else None

    split = ms.get("split")
    specialty = specialty_available_at_split(mart_index["specialty"], split)
    specialty_summary = [
        {
            "mart_id": m["mart_id"],
            "split": m["split"],
            "location": m["location"],
            "item_count": len(m["items"]),
            "highlights": setup_sponsors_from_marts([m])
            + [i for i in status_answers_from_marts([m]) if i in ("Lum Berry", "Sitrus Berry")],
        }
        for m in specialty
    ]

    ring_owned = split is not None and int(split) >= MEGA_RING_UNLOCK["player_can_mega_from_split"]
    stones = stones_unlocking_by_split(split)
    mega_field = [n for n in economy_mega if split is not None and int(n.get("split") or 99) <= int(split)]

    discover = [
        c
        for c in DISCOVER_EARLY_CANDIDATES
        # attach all candidates as global research leads; mark relevance by split loosely
    ]

    solutions = ms.get("intended_solutions", [])
    entry = {
        "name": ms["name"],
        "region": ms.get("region"),
        "split": split,
        "category": ms.get("category"),
        "training_target": ms["cap"],
        "ceilings": ceilings(ms),
        "opponents": dict(battles(ms)),
        "first_encounter_tip": ms.get("first_encounter_tip"),
        "arrival_tip": (ms.get("arrival_tip") or "").strip(),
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
        "intended_solutions": solutions,
        "candidate_gate_coverage": candidate_gate_coverage(solutions),
        "held_items_marts": {
            "specialty_clerks_unlocked": specialty_summary,
            "setup_sponsors_available": setup_sponsors_from_marts(specialty),
            "source": "data/unwritten/base/economy_marts.json",
        },
        "status_berry_answers": {
            "available": status_answers_from_marts(specialty),
            "source": "data/unwritten/base/economy_marts.json specialty replace/add_items",
        },
        "evo_mega_pieces": {
            "mega_ring": {
                **MEGA_RING_UNLOCK,
                "player_mega_usable_this_window": bool(ring_owned),
            },
            "story_mega_stones_unlocked_by_split": stones,
            "economy_mega_placements_seen": mega_field,
        },
        "moves_tm_tutors": tm_notes_for_milestone(ms, mart_index["tm_clerks"]),
        "discover_early_activate_later": {
            "candidates": discover,
            "window_note": (
                "Structural candidates; verify bag-before-power feel in playtest #71. "
                "See PREP_WINDOW_MEGA_AND_MART_AUDIT.md."
            ),
        },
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
        "# Boundless Black 2 Vol. II — prep-window audit (62 milestones)",
        "",
        f"Generated: {today}. Machine-readable export: [boundless_prep_windows.json](boundless_prep_windows.json).",
        "Checklist schema: [PREP_WINDOW_LEARNINGS.md](../other_hacks/PREP_WINDOW_LEARNINGS.md). "
        "Mart/Mega enrichment: [PREP_WINDOW_MEGA_AND_MART_AUDIT.md](PREP_WINDOW_MEGA_AND_MART_AUDIT.md).",
        "**Remaining open-audit fields** (`reachable_species_notes`, `catch_up_cost`, `ai_preferences`) "
        "stay TODO until blind playtest / ROM proofs land.",
        "",
        CAP_LADDER_MARKDOWN.strip(),
        "",
        "---",
        "",
        "## Milestone windows",
        "",
    ]
    for i, m in enumerate(milestones, 1):
        cap = m["training_target"]
        ace_n = m.get("ace_levels", {}).get("Normal")
        ace_c = m.get("ace_levels", {}).get("Challenge")
        ace_line = f"Normal ace **Lv {ace_n}**" if ace_n is not None else "Normal ace *TODO*"
        if ace_c is not None:
            ace_line += f"; Challenge ace **Lv {ace_c}**"
        ids = m.get("trainer_ids") or {}
        id_bits = ", ".join(f"{k}=`{v}`" for k, v in sorted(ids.items()))
        marts = m.get("held_items_marts") or {}
        sponsors = marts.get("setup_sponsors_available") or []
        berries = (m.get("status_berry_answers") or {}).get("available") or []
        mega = m.get("evo_mega_pieces") or {}
        ring = mega.get("mega_ring") or {}
        gates = m.get("candidate_gate_coverage") or {}
        tm = m.get("moves_tm_tutors") or {}
        lines.extend(
            [
                f"### {i}. {m['name']}",
                "",
                "| Field | Value |",
                "| --- | --- |",
                f"| Region / split | {m.get('region')} / {m.get('split')} |",
                f"| Category | `{m.get('category')}` |",
                f"| Training target | **{cap}** |",
                f"| Caps | Easy uncapped · Normal {m['ceilings']['Normal']} · Challenge {m['ceilings']['Challenge']} |",
                f"| Opponents | {m['opponents']} |",
                f"| First encounter | {m['first_encounter_tip'] or 'Separate areas available'} |",
                *([f"| Preparation | {m['arrival_tip']} |"] if m['arrival_tip'] else []),
                f"| Trainer IDs | {id_bits or '—'} |",
                f"| Boss ace | {ace_line} |",
                f"| Specialty marts ≤ split | {len(marts.get('specialty_clerks_unlocked') or [])} |",
                f"| Setup sponsors (mart) | {', '.join(f'`{x}`' for x in sponsors) or '—'} |",
                f"| Status berries (mart) | {', '.join(f'`{x}`' for x in berries) or '—'} |",
                f"| Player Mega usable | {'yes' if ring.get('player_mega_usable_this_window') else 'no (pre-Ring or Burgh exam)'} |",
                f"| Candidate gates | {gates.get('count', 0)} solutions |",
                f"| Curriculum TMs cited | {', '.join(f'`{t}`' for t in (tm.get('curriculum_solution_tms') or [])) or '—'} |",
                "",
                f"**Gimmick:** {m.get('gimmick') or '—'}",
                "",
                "**Intended solutions (curriculum / candidate-gate coverage):**",
                "",
                solutions_summary(m.get("intended_solutions") or []),
                "",
                "**Open audit (remaining TODO):**",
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
    mart_index = load_mart_index()
    economy_mega = load_economy_mega_notes()
    milestones = [
        build_milestone_entry(ms, trainers, mart_index, economy_mega) for ms in milestones_raw
    ]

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
            "marts": str(MARTS_PATH.relative_to(ROOT)),
            "economy_items": str(ECONOMY_ITEMS_PATH.relative_to(ROOT)),
        },
        "mega_ring": MEGA_RING_UNLOCK,
        "discover_early_candidates": DISCOVER_EARLY_CANDIDATES,
        "story_mega_stones_by_split": STORY_MEGA_STONES_BY_SPLIT,
        "cap_ladder_notes": {
            "unova_badge_normal": [13, 18, 24, 30, 35, 41, 47, 52],
            "unova_late_normal": [57, 62],
            "johto_normal": [66, 68, 70, 72, 74, 76, 78, 80, 90],
            "postgame_normal": [95, 100],
            "implementation": "nds/payload/difficulty_rules.c",
        },
        "milestones": milestones,
        "open_audit_schema": list(OPEN_AUDIT_STUBS.keys()),
        "enriched_audit_schema": [
            "candidate_gate_coverage",
            "held_items_marts",
            "status_berry_answers",
            "evo_mega_pieces",
            "moves_tm_tutors",
            "discover_early_activate_later",
        ],
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(render_markdown(payload), encoding="utf-8")
    print(f"Wrote {OUT_JSON} ({len(milestones)} milestones)")
    print(f"Wrote {OUT_MD}")


if __name__ == "__main__":
    main()
