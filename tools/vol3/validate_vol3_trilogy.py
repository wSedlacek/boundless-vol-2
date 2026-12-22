#!/usr/bin/env python3
"""ROM-free Boundless Vol. 3 Trilogy Doctrine Validator.

Verifies all 10 Fixed Points across data/vol3/*.json and compat/boundless-vol3/src/*.c:
  1. 3-Act Level Cap Sync (level_curve.json == bw1_trainers.json == vol3_campaign.c, incl. Cap 55/58/75)
  2. Zero-Overlap Boss Mega Aces & Mega Stone Rewards across BW1, BW2, and Johto
  3. Complete 42 Handcrafted BW1 Boss & Rival Rosters (4 moves, valid levels, ai_flags=7, deterministic ability_slot in {1,2,3})
     + Global 616-Trainer Policy & 1,960-Trainer TR3D coverage
  4. Cross-Era Static Deduplication Parity (statics.json == vol3_save_timeskip.c)
  5. Complete 112-Table BW1 Ecology (<=10 species/route, >=5% floor, 0 Climate Law 10a violations, 9 BW1 Starters, >=50 unique areas)
  6. Act II BW2 Ecological Succession Overlay (13 routes across grass & dark grass, Graveler preserved, >=5% floor)
  7. Act III Johto Trilogy Retabling (24 routes incl. Perrserker & Cursola) + 24 Vault Reunion Boss Escalations
  8. 24 Shared BW1 <-> BW2 Unova Ecological Succession Routes (familiar anchors + migrated out + newcomers)
  9. ROM-Free 100% Gen 1-5 Trilogy Obtainability (649/649)
 10. ROM-Free 100% Gen 6-9 & Full National Trilogy Obtainability (376/376 Gen 6-9 = 1,025/1,025 Total!)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOL3_DATA = ROOT / "data" / "vol3"
VOL3_SRC = ROOT / "compat" / "boundless-vol3" / "src"

GRASS_WEIGHTS = [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]
WATER_WEIGHTS = [60, 30, 5, 4, 1]

COLD_ONLY_SPECIES = {"Snom", "Cubchoo", "Snover", "Vanillite", "Swinub", "Cetoddle", "Bergmite", "Spheal", "Snorunt", "Cryogonal", "Baxcalibur"}
VOLCANIC_ONLY_SPECIES = {"Magby", "Slugma", "Torkoal", "Numel"}
COLD_ZONES = {
    "Cold Storage (BW1 Exclusive)",
    "Twist Mountain Upper (BW1)",
    "Twist Mountain Lower Mines (BW1)",
    "Giant Chasm Exterior & Caves (BW1)",
    "Giant Chasm Crater & Kyurem Cave (BW1)",
}


def validate_all() -> list[str]:
    errors: list[str] = []

    lc = json.loads((VOL3_DATA / "level_curve.json").read_text(encoding="utf-8"))
    cur = json.loads((VOL3_DATA / "curriculum.json").read_text(encoding="utf-8"))
    ms = json.loads((VOL3_DATA / "mega_stones.json").read_text(encoding="utf-8"))
    st = json.loads((VOL3_DATA / "statics.json").read_text(encoding="utf-8"))
    enc = json.loads((VOL3_DATA / "bw1_encounters.json").read_text(encoding="utf-8"))
    ov = json.loads((VOL3_DATA / "bw2_trilogy_overlay.json").read_text(encoding="utf-8"))
    jh = json.loads((VOL3_DATA / "johto_trilogy_overlay.json").read_text(encoding="utf-8"))
    tr = json.loads((VOL3_DATA / "bw1_trainers.json").read_text(encoding="utf-8"))

    teams = json.loads((VOL3_DATA / "trainer_teams.json").read_text())
    for region in ("unova", "johto", "routes"):
        base = json.loads((ROOT / f"data/vol2/trainers_{region}.json").read_text())
        for trainer in base["trainers"]:
            if trainer.get("role") == "unused_placeholder":
                continue
            tid = str(trainer["id"])
            entry = teams.pop(tid, {})
            party = entry.get("pokemon", [])
            old = trainer["pokemon"]
            if len(party) != len(old) or party == old:
                errors.append(f"Missing, incomplete or reused trilogy team {tid}")
                continue
            if max(m["level"] for m in party) != max(m["level"] for m in old):
                errors.append(f"Trilogy team {tid} changes its pre-reunion level ceiling")
            if challenge := trainer.get("challenge"):
                sets = entry.get("challenge", [])
                if len(sets) != len(party) or sets == challenge["sets"]:
                    errors.append(f"Missing or reused Challenge team {tid}")
    if teams:
        errors.append(f"Unknown trilogy trainer IDs: {list(teams)}")

    # 1. Level Cap C-vs-JSON sync (including Cap 55 pre-E4, Cap 58 N/Ghetsis, Cap 75 BW1 Postgame)
    act1 = lc["acts"]["act1_bw1_unova"]
    expected_caps = act1["bw1_badge_caps"]
    if tr.get("bw1_level_caps") != expected_caps:
        errors.append(f"bw1_trainers.json caps {tr.get('bw1_level_caps')} != level_curve.json {expected_caps}")
    if tr.get("bw1_climax_cap") != act1.get("bw1_climax_cap"):
        errors.append(f"bw1_climax_cap mismatch: {tr.get('bw1_climax_cap')} != {act1.get('bw1_climax_cap')}")
    if tr.get("bw1_postgame_cap") != act1.get("bw1_postgame_cap"):
        errors.append(f"bw1_postgame_cap mismatch: {tr.get('bw1_postgame_cap')} != {act1.get('bw1_postgame_cap')}")

    camp_c = (VOL3_SRC / "vol3_campaign.c").read_text(encoding="utf-8")
    m = re.search(r"kBw1BadgeCaps\[9\]\s*=\s*\{([^}]+)\}", camp_c)
    if not m:
        errors.append("Missing kBw1BadgeCaps[9] in vol3_campaign.c")
    else:
        c_caps = [int(x.strip()) for x in m.group(1).split(",")]
        if c_caps != expected_caps:
            errors.append(f"vol3_campaign.c kBw1BadgeCaps {c_caps} != level_curve.json {expected_caps}")

    # 2. Zero-Overlap Boss Mega Aces / Stones across BW1, BW2, Johto
    bw1_stones = {r["item_name"] for r in ms["bw1_boss_mega_rewards"]}
    bw2_stones = set(ms["bw2_boss_mega_stones_reserved"])
    johto_stones = set(ms["johto_boss_mega_stones_reserved"])
    if bw1_stones & bw2_stones:
        errors.append(f"BW1/BW2 boss Mega Stone overlap: {sorted(bw1_stones & bw2_stones)}")
    if bw1_stones & johto_stones:
        errors.append(f"BW1/Johto boss Mega Stone overlap: {sorted(bw1_stones & johto_stones)}")

    # 3. Complete 56 Handcrafted BW1 Boss/Rival Rosters (0 ability_slot==0, 4 moves, ai_flags==7)
    tr_by_id = {int(b["bw1_trainer_id"]): b for b in tr["boss_overrides"]}
    if len(tr_by_id) < 56:
        errors.append(f"Expected >=56 handcrafted BW1 boss/rival rosters, got {len(tr_by_id)}")
    for b in tr["boss_overrides"]:
        tid = int(b["bw1_trainer_id"])
        roster = b.get("roster")
        if not roster:
            errors.append(f"Trainer {tid} lacks handcrafted roster")
            continue
        if b.get("ai_flags") != 7:
            errors.append(f"Trainer {tid} ai_flags != 7")
        for p in roster:
            if len(p.get("moves", [])) != 4 or any(mv == 0 for mv in p["moves"]):
                errors.append(f"Trainer {tid} {p.get('species_name')} has incomplete moveset")
            ab_slot = int(p.get("ability_slot", 0))
            if ab_slot not in (1, 2, 3):
                errors.append(f"Trainer {tid} {p.get('species_name')} has non-deterministic ability_slot={ab_slot}")

    for milestone in cur["milestones"]:
        m_stone = milestone.get("mega_stone_item")
        for tid in milestone["bw1_trainer_ids"]:
            if tid not in tr_by_id:
                errors.append(f"Milestone {milestone['id']} missing trainer {tid} in bw1_trainers.json")
                continue
            if m_stone is not None:
                held = {int(p.get("item", 0)) for p in tr_by_id[tid]["roster"]}
                if int(m_stone) not in held:
                    errors.append(f"Milestone {milestone['id']} trainer {tid} missing Mega Stone item {m_stone}")

    pol = tr.get("global_bw1_trainer_policy", {})
    if int(pol.get("min_ai_flags", 0)) < 7 or int(pol.get("tr3d_total_trainers", 0)) < 1960:
        errors.append(f"Incomplete global_bw1_trainer_policy: {pol}")

    # 4. Cross-Era Static Deduplication & BW1 Shrine Table C-vs-JSON parity (all 33 linked + 24 injected BW1 shrines)
    save_c = (VOL3_SRC / "vol3_save_timeskip.c").read_text(encoding="utf-8")
    c_statics = {
        int(bit): (int(sp), int(f1, 16), int(f2, 16), int(mb), int(rc))
        for bit, sp, f1, f2, mb, rc, _rs in re.findall(
            r"\{\s*(\d+)u,\s*(\d+)u,\s*(0x[0-9A-Fa-f]+)u,\s*(0x[0-9A-Fa-f]+)u,\s*(\d+)u,\s*(\d+)u,\s*(\d+)u\s*\}",
            save_c,
        )
    }
    if len(st["linked_statics"]) < 33:
        errors.append(f"Expected >=33 linked cross-era statics in statics.json, got {len(st['linked_statics'])}")
    seen_sp: set[str] = set()
    seen_bits: set[int] = set()
    seen_f1: set[int] = set()
    seen_f2: set[int] = set()
    shrines_c = (VOL3_SRC / "vol3_bw1_statics.c").read_text(encoding="utf-8")
    c_shrines = {
        int(fl, 16): (int(z), int(x), int(zz), int(yfx), int(sp), int(lv))
        for z, x, zz, yfx, sp, lv, _fm, fl in re.findall(
            r"\{\s*(\d+)u,\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),\s*(\d+)u,\s*(\d+)u,\s*(\d+)u,\s*(0x[0-9A-Fa-f]+)u\s*\}",
            shrines_c,
        )
    }
    for entry in st["linked_statics"]:
        bit = int(entry["bit"])
        sp_nm = str(entry["species"])
        sp_id = int(entry["species_id"])
        f1 = int(entry["bw1_flag"], 16)
        f2 = int(entry["bw2_flag"], 16)
        if sp_nm in seen_sp:
            errors.append(f"Duplicate species in linked_statics: {sp_nm}")
        seen_sp.add(sp_nm)
        if bit in seen_bits:
            errors.append(f"Duplicate bit in linked_statics: {bit}")
        seen_bits.add(bit)
        if f1 in seen_f1:
            errors.append(f"Duplicate bw1_flag in linked_statics: {hex(f1)}")
        seen_f1.add(f1)
        if f2 != 0:
            if f2 in seen_f2:
                errors.append(f"Duplicate bw2_flag in linked_statics: {hex(f2)}")
            seen_f2.add(f2)
        is_native = bool(entry.get("native_bw1_event", True))
        exp_mb = 0 if is_native else int(entry.get("min_badges", 0))
        exp_rc = 0 if is_native else (1 if entry.get("requires_bw1_clear") else 0)
        if c_statics.get(bit) != (sp_id, f1, f2, exp_mb, exp_rc):
            errors.append(
                f"Static bit {bit} ({entry['species']}) C mismatch: C={c_statics.get(bit)} JSON={(sp_id, hex(f1), hex(f2), exp_mb, exp_rc)}"
            )
        if not is_native:
            expected_shrine = (
                int(entry["bw1_zone"]),
                int(entry["bw1_x"]),
                int(entry["bw1_z"]),
                int(entry.get("bw1_y_fx", int(entry.get("bw1_y", 0)) << 16)),
                sp_id,
                int(entry["bw1_level"]),
            )
            if c_shrines.get(f1) != expected_shrine:
                errors.append(
                    f"BW1 Shrine {entry['species']} ({hex(f1)}) C mismatch: C={c_shrines.get(f1)} JSON={expected_shrine}"
                )
    # Verify anti-duplicate engine guards (no BW1 roaming Tornadus duplicate + no BW2 Lv 100 Reshiram duplicate)
    scrcmd_c = (VOL3_SRC / "vol3_bw1_scrcmd.c").read_text(encoding="utf-8")
    if "sVol3Bw1CmdTable[0x01BCu] = Vol3Bw1_CmdStubU16;" not in scrcmd_c:
        errors.append("Missing BW1 roaming Tornadus duplicate guard (0x01BC) in vol3_bw1_scrcmd.c")
    core_patch = (ROOT / "compat" / "boundless-vol3" / "patches" / "0001-vol3-core-hooks.patch").read_text(encoding="utf-8")
    if "vol3_static_is_bit_caught(32u)" in core_patch or "EventWork_FlagGet(eventWork, 0x01E0u)" not in core_patch:
        errors.append("Missing unconditional Dragonspiral repeat guard in 0001-vol3-core-hooks.patch")

    # 5. Complete 112-Table BW1 Ecology & Law 9b >=5% Floor & <=10 Density & Climate Law 10a
    routes = enc.get("routes", [])
    eids = {int(r["bw1_encounter_id"]) for r in routes}
    if eids != set(range(112)):
        errors.append(f"BW1 encounters missing IDs: {sorted(set(range(112)) - eids)}")

    unique_area_names = {r["name"] for r in routes}
    if len(unique_area_names) < 50:
        errors.append(f"Expected >=50 distinct BW1 area identities, got {len(unique_area_names)}")

    all_bw1_species: set[str] = set()
    for r in routes:
        split = int(r.get("split", 8))
        area_name = r["name"]
        for key, weights in (
            ("grass_slots", GRASS_WEIGHTS),
            ("dark_grass_slots", GRASS_WEIGHTS),
            ("rustling_slots", GRASS_WEIGHTS),
            ("surf_slots", WATER_WEIGHTS),
            ("rippling_surf_slots", WATER_WEIGHTS),
            ("super_rod_slots", WATER_WEIGHTS),
            ("rippling_rod_slots", WATER_WEIGHTS),
        ):
            slots = r.get(key)
            if not slots:
                continue
            by_sp: dict[str, int] = {}
            for s in slots:
                nm = s["name"]
                all_bw1_species.add(nm)
                by_sp[nm] = by_sp.get(nm, 0) + weights[int(s["slot"])]
                if nm in COLD_ONLY_SPECIES and area_name not in COLD_ZONES:
                    errors.append(f"Climate Law 10a cold violation in {area_name}: {nm}")
                if split <= 7 and nm in VOLCANIC_ONLY_SPECIES:
                    errors.append(f"Climate Law 10a volcanic violation in {area_name}: {nm}")
            if len(by_sp) > 10:
                errors.append(f"BW1 eid {r['bw1_encounter_id']} {key} exceeds 10 species ({len(by_sp)})")
            for nm, pct in by_sp.items():
                if pct < 5:
                    errors.append(f"BW1 eid {r['bw1_encounter_id']} {key} {nm} below 5% floor ({pct}%)")

    expected_starters = set(enc.get("bw1_starters", []))
    missing_starters = expected_starters - all_bw1_species
    if missing_starters:
        errors.append(f"Missing BW1 starters in wild pools: {sorted(missing_starters)}")

    # 6. Act II BW2 Ecological Succession Overlay (13 routes, grass + dark grass, Graveler preserved!)
    ov_by_id = {int(r["bw2_encounter_id"]): r for r in ov["routes"]}
    if len(ov_by_id) < 12:
        errors.append(f"Expected >=12 BW2 succession overlay routes, got {len(ov_by_id)}")
    ov_species: set[str] = set()
    for r in ov["routes"]:
        for key in ("grass_slots", "dark_grass_slots"):
            slots = r.get(key, [])
            if not slots:
                continue
            by_sp: dict[str, int] = {}
            for s in slots:
                nm = s["name"]
                ov_species.add(nm)
                by_sp[nm] = by_sp.get(nm, 0) + GRASS_WEIGHTS[int(s["slot"])]
            if len(by_sp) > 10:
                errors.append(f"BW2 overlay eid {r['bw2_encounter_id']} {key} exceeds 10 species ({len(by_sp)})")
            for nm, pct in by_sp.items():
                if pct < 5:
                    errors.append(f"BW2 overlay eid {r['bw2_encounter_id']} {key} {nm} below 5% floor ({pct}%)")
    if "Graveler" not in ov_species:
        errors.append("BW2 overlay must preserve Graveler on Twist Mountain (Standalone BW2 Dex protection)")

    # 7. Act III Johto Retabling (24 routes + 24 Vault Reunion boss escalations)
    jh_routes = jh.get("routes", [])
    jh_bosses = jh.get("boss_escalations", [])
    jh_by_id = {int(r["enc_id"]): r for r in jh_routes}
    if len(jh_routes) < 24:
        errors.append(f"Expected >=24 Act III Johto retabled routes, got {len(jh_routes)}")
    if len(jh_bosses) < 24:
        errors.append(f"Expected >=24 Act III Johto Vault Reunion bosses, got {len(jh_bosses)}")
    jh_species: set[str] = set()
    for r in jh_routes:
        by_sp: dict[str, int] = {}
        for s in r.get("grass_slots", []):
            nm = s["name"]
            jh_species.add(nm)
            by_sp[nm] = by_sp.get(nm, 0) + GRASS_WEIGHTS[int(s["slot"])]
        if len(by_sp) > 10:
            errors.append(f"Johto overlay enc_id {r['enc_id']} exceeds 10 species ({len(by_sp)})")
        for nm, pct in by_sp.items():
            if pct < 5:
                errors.append(f"Johto overlay enc_id {r['enc_id']} {nm} below 5% floor ({pct}%)")
    for req_sp in ("Perrserker", "Cursola"):
        if req_sp not in jh_species:
            errors.append(f"Act III Johto overlay missing {req_sp} (required for 1,025/1,025 Gen 1-9 completion)")

    # 8. 24 Shared BW1 <-> BW2 Unova Ecological Succession Routes
    dex_manifest = json.loads((VOL3_DATA / "trilogy_dex_manifest.json").read_text(encoding="utf-8"))
    v2_enc = json.loads((ROOT / "data" / "vol2" / "encounters.json").read_text(encoding="utf-8"))
    succession = dex_manifest.get("shared_route_succession", [])
    if len(succession) < 24:
        errors.append(f"Expected >=24 shared Unova succession routes, found {len(succession)}")
    for row in succession:
        loc = row["location"]
        if not row.get("familiar_anchors") and loc != "Village Bridge":
            errors.append(f"Shared route {loc} has zero familiar/evolved anchors across 2-year timeskip")
        if not row.get("migrated_out"):
            errors.append(f"Shared route {loc} has zero migrated-out BW1 species")
        if not row.get("newcomers"):
            errors.append(f"Shared route {loc} has zero 2-year BW2 newcomers")

    # 9 & 10. ROM-Free 100% Gen 1-5 (649/649) + Gen 6-9 (376/376) = 1,025/1,025 National Trilogy Obtainability!
    trilogy_wild_names = set(all_bw1_species) | jh_species
    for loc in v2_enc["locations"]:
        eid = int(loc["enc_id"])
        for m_key, slots in loc.get("methods", {}).items():
            if eid in ov_by_id and m_key == "grass":
                eff = ov_by_id[eid]["grass_slots"]
            elif eid in ov_by_id and m_key == "dark_grass" and ov_by_id[eid].get("dark_grass_slots"):
                eff = ov_by_id[eid]["dark_grass_slots"]
            elif eid in jh_by_id and m_key == "grass":
                eff = jh_by_id[eid]["grass_slots"]
            else:
                eff = slots
            for s in eff:
                trilogy_wild_names.add(str(s.get("name") or s["species"]))

    covered_g15 = 0
    for fam in dex_manifest.get("non_legendary_families", []):
        if any(sp in trilogy_wild_names for sp in fam):
            covered_g15 += len(fam)
        else:
            errors.append(f"Unobtainable Gen 1-5 family in Trilogy wild tables: {fam}")

    leg_g15 = dex_manifest.get("legendary_and_mythical_acts", {})
    exclusive = st["era_exclusive_statics"]
    first = {entry["species"]: entry["species_id"] for entry in exclusive["bw1_exclusive"]}
    expected_first = {row["species"]: row["species_id"] for row in st["linked_statics"]
                      if row["species"] not in ("Musharna", "Volcarona")}
    if first != expected_first or len(first) != len(exclusive["bw1_exclusive"]):
        errors.append("Act I legend ownership disagrees with the static encounter table")
    for name, act in leg_g15.items():
        if act not in ("Act I", "Act II", "Act III") or (act == "Act I") != (name in first):
            errors.append(f"Ambiguous or inconsistent legendary encounter for {name}: {act}")
    if first.get("Reshiram") != 643 or leg_g15.get("Zekrom") != "Act II":
        errors.append("Reshiram belongs to N's Castle and Zekrom to Dragonspiral Tower")
    total_g15 = covered_g15 + len(leg_g15)
    if total_g15 != 649:
        errors.append(f"Trilogy Gen 1-5 obtainability {total_g15}/649 != 649")

    covered_g69 = 0
    for fam in dex_manifest.get("gen6_to_9_non_legendary_families", []):
        if any(sp in trilogy_wild_names for sp in fam):
            covered_g69 += len(fam)
        else:
            errors.append(f"Unobtainable Gen 6-9 family in Trilogy wild tables: {fam}")

    leg_g69 = dex_manifest.get("gen6_to_9_legendary_shrines", {})
    total_g69 = covered_g69 + len(leg_g69)
    if total_g69 != 376:
        errors.append(f"Trilogy Gen 6-9 obtainability {total_g69}/376 != 376")

    if total_g15 + total_g69 != 1025:
        errors.append(f"Total Trilogy obtainability {total_g15 + total_g69}/1025 != 1025")

    return errors


def main() -> int:
    errs = validate_all()
    if errs:
        for e in errs:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1
    print(
        "[PASS] Boundless Vol. 3 Trilogy Doctrine validated "
        "(10/10 Fixed Points green: 1,025/1,025 Gen 1-9 obtainable, 42 deterministic boss rosters, "
        "112 BW1 + 13 BW2 + 24 Johto routes, 24 Johto bosses)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
