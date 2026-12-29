#!/usr/bin/env python3
"""Cross-hack inventory + milestone composition stats for the research DB + Unwritten base specs."""

from __future__ import annotations

import json
import re
import sqlite3
from contextlib import closing
from datetime import date
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from research.scripts.init_db import DEFAULT_DB_PATH
from research.scripts.synergy_and_story_study import (
    HAZARD_MOVES,
    PIVOT_MOVES,
    SETUP_MOVES,
    STATUS_MOVES,
    classify_synergies,
)

OUT_JSON = Path("research/notes/other_hacks/tracked_hacks_stats.json")


def _milestone_rank(
    db_hacks: dict[str, dict | None], field: str, *, limit: int = 5
) -> list[dict]:
    rows: list[dict] = []
    for slug, h in db_hacks.items():
        if not h:
            continue
        mc = h.get("milestone_composition")
        if not mc or mc.get(field) is None:
            continue
        rows.append(
            {
                "slug": slug,
                "name": h["name"],
                field: mc[field],
                "milestones": mc.get("n"),
            }
        )
    rows.sort(key=lambda r: r[field], reverse=True)
    return rows[:limit]


def build_datapoints_section(db_hacks: dict[str, dict | None]) -> dict:
    """Cross-hack leaderboard rows when milestone_composition exists."""
    cap_rows = [
        {
            "slug": slug,
            "name": h["name"],
            "progression_caps": h["counts"].get("progression_caps", 0),
            "item_availability": h["counts"].get("item_availability", 0),
        }
        for slug, h in db_hacks.items()
        if h
    ]
    cap_rows.sort(key=lambda r: r["progression_caps"], reverse=True)
    item_rows = sorted(cap_rows, key=lambda r: r["item_availability"], reverse=True)
    zero_enc = [
        slug
        for slug, h in db_hacks.items()
        if h and h["counts"].get("encounters", 0) == 0
    ]
    return {
        "top5_setup_mon_pct": _milestone_rank(db_hacks, "setup_mon_pct"),
        "top5_hazard_team_pct": _milestone_rank(db_hacks, "hazard_team_pct"),
        "top5_held_pct": _milestone_rank(db_hacks, "held_pct"),
        "progression_caps_leaders": cap_rows[:8],
        "item_availability_leaders": item_rows[:8],
        "hacks_with_zero_encounters": sorted(zero_enc),
        "dynamic_calc_bias_note": (
            "Dynamic-Calc JSON packs are trainer/move/species oriented; "
            "encounters=0 is common (Renegade, BB2 Redux 1.4, etc.). Low synergy % "
            "or held/setup tags may reflect sparse move/item fields, not weaker design."
        ),
    }


def analyze_hack(conn: sqlite3.Connection, slug: str) -> dict | None:
    h = conn.execute("SELECT * FROM hacks WHERE slug=?", (slug,)).fetchone()
    if not h:
        return None
    hid = h["id"]
    trainers = conn.execute("SELECT * FROM trainers WHERE hack_id=?", (hid,)).fetchall()
    mons = conn.execute(
        """SELECT tp.* FROM trainer_pokemon tp
           JOIN trainers t ON t.id=tp.trainer_id WHERE t.hack_id=?""",
        (hid,),
    ).fetchall()
    by_tr: dict[int, list] = defaultdict(list)
    for m in mons:
        by_tr[m["trainer_id"]].append(m)

    def count(table: str) -> int:
        return conn.execute(f"SELECT COUNT(*) c FROM {table} WHERE hack_id=?", (hid,)).fetchone()["c"]

    miles = [t for t in trainers if t["is_milestone"]]
    syn_c: Counter[str] = Counter()
    sizes: list[int] = []
    held = slots = setup = pivot = haz = status = syn_teams = 0
    for t in miles:
        party = sorted(by_tr[t["id"]], key=lambda m: m["slot_index"] or 0)
        if not party:
            continue
        sizes.append(len(party))
        slots += len(party)
        team = []
        all_moves: set[str] = set()
        for m in party:
            moves = [x for x in (m["move1"], m["move2"], m["move3"], m["move4"]) if x]
            item = m["held_item"] or ""
            if item:
                held += 1
            all_moves.update(moves)
            if set(moves) & SETUP_MOVES:
                setup += 1
            if set(moves) & PIVOT_MOVES:
                pivot += 1
            team.append(
                {
                    "slot": m["slot_index"],
                    "sp": m["species_name"],
                    "form": m["form_name"] or "",
                    "lv": m["level"],
                    "item": item,
                    "abil": m["ability"] or "",
                    "nat": m["nature"] or "",
                    "moves": moves,
                }
            )
        if all_moves & HAZARD_MOVES:
            haz += 1
        if all_moves & STATUS_MOVES:
            status += 1
        tags = classify_synergies(team, t["battle_format"] or "Single")
        if tags:
            syn_teams += 1
            for tag in tags:
                syn_c[tag] += 1

    n = len(sizes) or 1
    bsts = [
        r["bst_new"]
        for r in conn.execute(
            "SELECT bst_new FROM species_changes WHERE hack_id=? AND bst_new IS NOT NULL",
            (hid,),
        )
    ]
    pairs = conn.execute(
        """SELECT bst_old, bst_new FROM species_changes
           WHERE hack_id=? AND bst_old IS NOT NULL AND bst_new IS NOT NULL""",
        (hid,),
    ).fetchall()
    deltas = [r["bst_new"] - r["bst_old"] for r in pairs if r["bst_old"] and r["bst_new"]]
    modes = json.loads(h["difficulty_modes"]) if h["difficulty_modes"] else None

    return {
        "slug": slug,
        "name": h["name"],
        "version": h["version"],
        "base_game": h["base_game"],
        "category": h["category"],
        "level_cap_style": h["level_cap_style"],
        "difficulty_modes": modes,
        "philosophy_summary": h["philosophy_summary"],
        "counts": {
            "species_rows": count("species_changes"),
            "move_changes": count("move_changes"),
            "ability_changes": count("ability_changes"),
            "evolutions": count("pokemon_evolutions"),
            "learnsets": count("pokemon_learnsets"),
            "locations": count("locations"),
            "encounters": count("encounters"),
            "trainers": len(trainers),
            "trainer_pokemon": len(mons),
            "milestones": len(miles),
            "item_availability": count("item_availability"),
            "progression_caps": count("progression_caps"),
            "design_notes": count("design_notes"),
            "tm_availability": count("tm_availability"),
            "trainers_with_level_cap_field": sum(1 for t in trainers if t["level_cap"] is not None),
        },
        "modes": Counter(t["difficulty_mode"] or "unknown" for t in trainers).most_common(),
        "milestone_types": Counter(
            t["milestone_type"] or "none" for t in trainers if t["is_milestone"]
        ).most_common(),
        "species_bst": {
            "with_bst": len(bsts),
            "median": median(bsts) if bsts else None,
            "mean": round(sum(bsts) / len(bsts), 1) if bsts else None,
            "diff_pairs": len(deltas),
            "mean_bst_delta": round(sum(deltas) / len(deltas), 1) if deltas else None,
        },
        "milestone_composition": (
            {
                "n": len(sizes),
                "avg_team": round(sum(sizes) / n, 2),
                "six_pct": round(100 * sum(s >= 6 for s in sizes) / n, 1),
                "held_pct": round(100 * held / slots, 1) if slots else 0,
                "setup_mon_pct": round(100 * setup / slots, 1) if slots else 0,
                "pivot_mon_pct": round(100 * pivot / slots, 1) if slots else 0,
                "hazard_team_pct": round(100 * haz / n, 1),
                "status_team_pct": round(100 * status / n, 1),
                "synergy_team_pct": round(100 * syn_teams / n, 1),
                "top_synergies": [
                    {"tag": k, "count": v, "pct": round(100 * v / n, 1)}
                    for k, v in syn_c.most_common(8)
                ],
            }
            if sizes
            else None
        ),
    }


def analyze_boundless_vol2() -> dict:
    trainers: list[dict] = []
    for p in Path("data/unwritten/base").glob("trainers*.json"):
        data = json.loads(p.read_text())
        trainers.extend(data.get("trainers", []))
    normal = [t for t in trainers if t.get("mode") == "Normal"]
    miles = [
        t
        for t in normal
        if t.get("role")
        in ("gym_leader", "elite_four", "champion", "evil_boss", "rival", "postgame_boss")
    ]
    species = json.loads(Path("data/unwritten/base/balance_species.json").read_text())["species"]
    bst_re = re.compile(r"BST\s+(\d+)\s*->\s*(\d+)", re.I)
    deltas = []
    for s in species:
        m = bst_re.search(s.get("note") or "")
        if m:
            deltas.append(int(m.group(2)) - int(m.group(1)))
    enc = json.loads(Path("data/unwritten/base/encounters.json").read_text())
    slots = sum(len(v) for loc in enc["locations"] for v in (loc.get("methods") or {}).values())
    sig_ab = len(json.loads(Path("data/unwritten/base/signature_abilities.json").read_text())["signatures"])
    sig_mv = len(json.loads(Path("data/unwritten/base/signature_moves.json").read_text())["signatures"])
    curriculum = json.loads(Path("data/unwritten/base/curriculum.json").read_text())["milestones"]

    syn_c: Counter[str] = Counter()
    sizes: list[int] = []
    held = tot = setup = pivot = haz = status = syn_teams = 0
    for t in miles:
        party = t.get("pokemon") or []
        if not party:
            continue
        sizes.append(len(party))
        tot += len(party)
        team = []
        all_moves: set[str] = set()
        for i, m in enumerate(party, 1):
            moves = list(m.get("moves") or [])
            item = m.get("item") or ""
            if item:
                held += 1
            all_moves.update(moves)
            if set(moves) & SETUP_MOVES:
                setup += 1
            if set(moves) & PIVOT_MOVES:
                pivot += 1
            team.append(
                {
                    "slot": i,
                    "sp": m.get("species", ""),
                    "form": "",
                    "lv": m.get("level", 0),
                    "item": item,
                    "abil": m.get("ability") or "",
                    "nat": "",
                    "moves": moves,
                }
            )
        if all_moves & HAZARD_MOVES:
            haz += 1
        if all_moves & STATUS_MOVES:
            status += 1
        tags = classify_synergies(team, t.get("battle_format") or "Single")
        if tags:
            syn_teams += 1
            for tag in tags:
                syn_c[tag] += 1
    n = len(sizes) or 1
    return {
        "slug": "boundless_vol2",
        "name": "Pokémon Unwritten base",
        "version": "source specs",
        "base_game": "Black 2",
        "category": "boundless",
        "level_cap_style": "full_game_edge_exp",
        "counts": {
            "balance_species": len(species),
            "bst_note_buffs": len(deltas),
            "mean_bst_delta": round(sum(deltas) / len(deltas), 1) if deltas else None,
            "signature_abilities": sig_ab,
            "signature_moves": sig_mv,
            "trainers": len(normal),
            "milestones": len(miles),
            "encounter_slots": slots,
            "curriculum_milestones": len(curriculum),
            "economy_items": len(
                json.loads(Path("data/unwritten/base/economy_items.json").read_text()).get("items", [])
            ),
            "marts": len(
                json.loads(Path("data/unwritten/base/economy_marts.json").read_text()).get("marts", [])
            ),
        },
        "caps": {
            "unova_normal": [13, 18, 24, 30, 35, 41, 47, 52],
            "unova_late": [57, 62],
            "johto_normal": [66, 68, 70, 72, 74, 76, 78, 80, 87, 90],
            "source": "nds/payload/difficulty_rules.c",
        },
        "milestone_composition": {
            "n": len(sizes),
            "avg_team": round(sum(sizes) / n, 2),
            "six_pct": round(100 * sum(s >= 6 for s in sizes) / n, 1),
            "held_pct": round(100 * held / tot, 1) if tot else 0,
            "setup_mon_pct": round(100 * setup / tot, 1) if tot else 0,
            "pivot_mon_pct": round(100 * pivot / tot, 1) if tot else 0,
            "hazard_team_pct": round(100 * haz / n, 1),
            "status_team_pct": round(100 * status / n, 1),
            "synergy_team_pct": round(100 * syn_teams / n, 1),
            "top_synergies": [
                {"tag": k, "count": v, "pct": round(100 * v / n, 1)}
                for k, v in syn_c.most_common(8)
            ],
        },
    }


PEER_CATEGORIES = {"difficulty", "enhancement", "legacy"}


def render_report(payload):
    peers = {k: v for k, v in payload["db_hacks"].items() if v["category"] in PEER_CATEGORIES}
    base = payload["boundless_vol2"]
    lines = [
        "# Cross-hack roster comparison",
        "",
        f"Generated {payload['generated']} from [the research database](../../README.md#rebuilding--running-analyses) "
        "and [Unwritten base specs](../../../data/unwritten/base/). "
        "The [JSON export](tracked_hacks_stats.json) also includes the vanilla, Definitive Edition and Champions reference datasets.",
        "",
        "## Coverage matrix",
        "",
        f"Across {len(peers)} projects the import contains "
        + ", ".join(f"{sum(p['counts'][key] for p in peers.values()):,} {label}" for key, label in (
            ("trainers", "trainer rows"), ("milestones", "milestone rows"),
            ("trainer_pokemon", "party slots"), ("encounters", "encounter slots")))
        + ". Counts include rematches and difficulty variants. Empty encounter columns reflect missing source data.",
        "",
        "| Project | Version | Trainers | Milestones | Species rows | Encounter slots |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for h in peers.values():
        c = h["counts"]
        lines.append(f"| {h['name']} | {h['version'] or 'Unspecified'} | {c['trainers']} | "
                     f"{c['milestones']} | {c['species_rows']} | {c['encounters'] or '—'} |")
    c = base["counts"]
    lines.extend([
        f"| {base['name']} | Normal specs | {c['trainers']} | {c['milestones']} | "
        f"{c['balance_species']} | {c['encounter_slots']} |",
        "",
        "## Milestone composition (synergy classifier)",
        "",
        "The [classifier](../../scripts/synergy_and_story_study.py) checks nonempty milestone parties. "
        "Held, setup and pivot percentages count Pokémon. Six-member teams, hazards and synergy tags count parties. "
        "A tag identifies a possible combination. Missing moves or items reduce detection.",
        "",
        "| Project | Teams | Avg size | Six % | Held % | Setup % | Pivot % | Hazard % | Tagged % |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for h in [*peers.values(), base]:
        mc = h["milestone_composition"]
        if mc:
            lines.append(f"| {h['name']} | {mc['n']} | {mc['avg_team']} | {mc['six_pct']} | {mc['held_pct']} | "
                         f"{mc['setup_mon_pct']} | {mc['pivot_mon_pct']} | {mc['hazard_team_pct']} | {mc['synergy_team_pct']} |")
    lines.extend([
        "",
        "## Interpreting the results",
        "",
        "- [Cascade White 2](../battle_ai_design/cascade_white.md) uses local White 2 party data. "
        "The milestone filter includes Leaders and named opponents and excludes ordinary Plasma grunts. "
        "Roster data cannot verify AI decisions, cap enforcement or reachability.",
        "- Unbound expands regular battles across modes. See [source-level counts](UNBOUND_HEARTFELT_STATS.md).",
        "- The Unwritten row covers Normal trainer specs before [campaign changes](../../../docs/unwritten/README.md). "
        "Its boss roles and the [62 preparation windows](../audits/BOUNDLESS_PREP_WINDOWS.md) select different sets of battles.",
        "- [Creator notes](../creator_callouts/README.md) cover projects without imported teams, including Elite Redux and Emerald Imperium.",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    db = Path(DEFAULT_DB_PATH)
    if not db.is_file() or not db.stat().st_size:
        raise SystemExit(f"Missing research data in {db}. See research/README.md for imports.")
    with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        slugs = [r[0] for r in conn.execute("SELECT slug FROM hacks ORDER BY slug")]
        if not slugs:
            raise SystemExit(f"No hacks imported into {db}. Keeping the existing export.")
        db_hacks = {slug: analyze_hack(conn, slug) for slug in slugs}
    payload = {
        "generated": date.today().isoformat(),
        "db_path": str(DEFAULT_DB_PATH),
        "db_hacks": db_hacks,
        "datapoints": build_datapoints_section({k: v for k, v in db_hacks.items() if v["category"] in PEER_CATEGORIES}),
        "boundless_vol2": analyze_boundless_vol2(),
        "documentary_only": {
            k: v
            for k, v in {
                "yellow_legacy": {
                    "note": "Ingest requires local Pokemon_Yellow_Legacy sources (not cached here)"
                },
                "crystal_legacy": {"note": "Ingest requires local Crystal Legacy sources"},
                "emerald_legacy": {"note": "Ingest requires local Emerald Legacy sources"},
                "run_and_bun": {
                    "note": "Ingest requires research/sources/run_and_bun/gen8_sets.js"
                },
                "elite_redux": {
                    "note": "Creator callouts only — see research/notes/creator_callouts/README.md"
                },
                "emerald_imperium": {
                    "note": "Creator callouts only — see research/notes/creator_callouts/README.md"
                },
                "cascade_white_2": {
                    "note": "Thin public creator docs — see research/notes/creator_callouts/README.md"
                },
            }.items()
            if k not in db_hacks
        },
        "notes": [
            "Milestone composition uses research.scripts.synergy_and_story_study.classify_synergies.",
            "Dynamic-Calc imports often lack encounter tables (encounters=0 is expected).",
            "Unbound trainer rows expand shared regular battles across difficulty modes.",
            "Heartfelt/Unbound species_rows are configured definitions; bst_old often NULL.",
            "Leaderboards include difficulty, enhancement and legacy projects only.",
        ],
    }
    if OUT_JSON.is_file():
        missing = set(json.loads(OUT_JSON.read_text())["db_hacks"]) - db_hacks.keys()
        if missing:
            raise SystemExit(f"Refusing to drop datasets from report: {sorted(missing)}")
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    report = render_report(payload)
    OUT_JSON.with_name("TRACKED_HACKS_FULL_REPORT.md").write_text(report, encoding="utf-8")
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n")
    print(f"Wrote {OUT_JSON} ({len(payload['db_hacks'])} DB hacks + boundless_vol2)")


if __name__ == "__main__":
    main()
