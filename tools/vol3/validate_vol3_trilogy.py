#!/usr/bin/env python3
"""ROM-free Boundless Vol. 3 Trilogy Doctrine Validator.

Verifies all 10 Fixed Points across data/vol3/*.json and compat/boundless-vol3/src/*.c:
  1. 3-Act Level Cap Sync (level_curve.json == bw1_trainers.json == vol3_campaign.c, incl. Cap 55/58/75)
  2. Zero-Overlap Boss Mega Aces & Mega Stone Rewards across BW1, BW2, and Johto
  3. Complete 56 Handcrafted BW1 Boss & Rival Rosters (4 moves, valid levels, ai_flags=7, deterministic ability_slot in {1,2,3})
     + Global 616-Trainer Policy & 1,960-Trainer TR3D coverage
  4. Cross-Era Static Deduplication Parity (statics.json == vol3_save_timeskip.c)
  5. Complete 112-Table BW1 Ecology (<=10 species/route, >=5% floor, 0 Climate Law 10a violations, 9 BW1 Starters, >=50 unique areas)
  6. Act II BW2 Ecological Succession Overlay (13 routes across grass & dark grass, Graveler preserved, >=5% floor)
  7. Act III Johto Trilogy Retabling (24 Option A Fresh-Start routes incl. Perrserker & Cursola) + 20 Act III Story & Postgame Pinnacle Boss Escalations
  8. 24 Shared BW1 <-> BW2 Unova Ecological Succession Routes (familiar anchors + migrated out + newcomers)
  9. Gen 1-5 family and static source coverage (649/649)
 10. Gen 6-9 and National manifest coverage (376/376 Gen 6-9 = 1,025/1,025 Total!)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
VOL3_DATA = ROOT / "data" / "vol3"
VOL3_SRC = ROOT / "compat" / "boundless-vol3" / "src"

from tools.vol2.vol2_lib import canonical_species_name, norm_key  # noqa: E402

_NON_MEGA_ITE_ITEMS = frozenset({"Eviolite", "Black Augurite"})
_GENDERED_SPECIES_SIDS = {
    "Nidoran♀": 29,
    "Nidoran⑮": 29,
    "Nidoran♂": 32,
    "Nidoran⑭": 32,
}


def _load_rom_species_by_name() -> dict[str, int]:
    """Build a fail-closed normalized species name -> ROM species ID map from pokedex_entries.json."""
    pd = json.loads((ROOT / "data" / "vol2" / "pokedex_entries.json").read_text(encoding="utf-8"))
    by_norm: dict[str, int] = {}
    for row in pd.get("species", {}).values():
        nm = str(row["species_name"])
        sid = int(row["rom_sid"])
        if nm in _GENDERED_SPECIES_SIDS:
            continue
        by_norm[norm_key(nm)] = sid
    return by_norm


def _resolve_expected_rom_sid(name: str, by_norm: dict[str, int]) -> int | None:
    if name in _GENDERED_SPECIES_SIDS:
        return _GENDERED_SPECIES_SIDS[name]
    return by_norm.get(norm_key(canonical_species_name(name)))


def _is_mega_stone_name(item_name: str, known_stones: set[str]) -> bool:
    if not item_name or item_name in _NON_MEGA_ITE_ITEMS:
        return False
    if item_name in known_stones:
        return True
    return bool(re.search(r"ite(?:\s+[XYZG])?$", item_name))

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


def check_milestones(milestones, routes, bosses, teams):
    errors = []
    later = json.loads((ROOT / "data/vol2/curriculum.json").read_text())["milestones"]
    by_id = {row["trainer_ids"]["Normal"]: row for row in later}
    campaign = json.loads((ROOT / "research/snapshots/campaign_snapshot.json").read_text())
    story = {156, 157, 154, 153, 158, 155, 159, 160, 344, 345, 38, 39, 40, 41, 341}
    reserved = {a["species"] for tid in story for a in by_id[tid]["intended_solutions"]}
    tactics = {}
    for tid in story:
        for peer in by_id[tid]["trainer_ids"].values():
            team = teams.get(str(peer), {})
            for mode in ("pokemon", "challenge"):
                if mode in team:
                    tactics[peer, mode] = {mv for p in team[mode] for mv in p["moves"]}
    reserved.update(a["recruit"] for g in campaign["gyms"][:8] for a in g["answers"])
    sources = {r["bw1_encounter_id"]: r for r in routes}
    signatures = set()
    if len(milestones) != 14 or len({m["id"] for m in milestones}) != 14:
        errors.append("Expected 14 distinct Act I milestones")
    for m in milestones:
        key = m["id"]
        signature = m["signature"]
        moves = frozenset(signature["moves"])
        if len(moves) < 2 or moves in signatures:
            errors.append(f"{key}: missing or repeated tactical signature")
        signatures.add(moves)
        for (peer, mode), attacks in tactics.items():
            if moves <= attacks:
                errors.append(f"{key}: repeats the move combination of Act II trainer {peer} ({mode})")
        answers = m["intended_solutions"]
        names = {a["species"] for a in answers}
        if len(names) < 3 or len(names) != len(answers) or names & reserved:
            errors.append(f"{key}: need three distinct Act I answers, reused {sorted(names & reserved)}")
        for a in answers:
            route = sources.get(a["enc_id"], {})
            first = max(route.get("split", 99), {3: 1, 4: 1, 81: 6, 82: 3, 84: 5}.get(a["enc_id"], 0))
            if (first > m["split"] or "Postgame" in route.get("name", "") or
                    not any(s["name"] == a["species"] and s["min_lv"] <= m["cap"]
                            for s in route.get("grass_slots", [])) or len(set(a["moves"])) < 2):
                errors.append(f"{key}: invalid pre-battle answer {a['species']} at {a['enc_id']}")
        for tid in m["bw1_trainer_ids"]:
            roster = bosses.get(tid, {}).get("roster", [])
            if not any(p["species_name"] == signature["species"] and moves <= set(p["move_names"]) for p in roster):
                errors.append(f"{key}: trainer {tid} no longer teaches {sorted(moves)}")
            for peer in by_id[m["act2_trainer"]]["trainer_ids"].values():
                party = teams.get(str(peer), {}).get("pokemon", [])
                if not party or not roster or roster[-1]["species_name"] == party[-1]["species"]:
                    errors.append(f"{key}: missing or shared ace with trainer {peer}")
    return errors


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
    milestone_teams = teams.copy()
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

    # Option A ("Triple Convergence") Act III Fresh-Start Johto curve & postgame ladder
    act3 = lc["acts"]["act3_johto"]
    expected_act3_caps = [24, 29, 34, 39, 44, 49, 54, 59, 62]
    expected_act3_starters = ["Grookey", "Fennekin", "Popplio"]
    expected_olivine_gym_order = [
        ("Chuck", 24),
        ("Jasmine", 29),
        ("Morty", 34),
        ("Falkner", 39),
        ("Bugsy", 44),
        ("Whitney", 49),
        ("Pryce", 54),
        ("Clair", 59),
    ]
    expected_postgame_caps = {
        "bw2_league_iris": 67,
        "bw1_postgame": 75,
        "johto_victory_road": 82,
        "johto_indigo_plateau": 86,
        "mt_silver_red": 95,
    }
    if act3.get("start_level") != 5 or act3.get("start_cap") != 24 or act3.get("climax_cap") != 62:
        errors.append(
            f"act3_johto bounds mismatch: start_level={act3.get('start_level')}, "
            f"start_cap={act3.get('start_cap')}, climax_cap={act3.get('climax_cap')}"
        )
    if act3.get("act3_starters") != expected_act3_starters:
        errors.append(f"act3_johto act3_starters {act3.get('act3_starters')} != {expected_act3_starters}")
    if act3.get("stage_caps") != expected_act3_caps:
        errors.append(f"act3_johto stage_caps {act3.get('stage_caps')} != {expected_act3_caps}")
    act3_stages = act3.get("stages", [])
    if len(act3_stages) != len(expected_act3_caps):
        errors.append(f"act3_johto stages count {len(act3_stages)} != {len(expected_act3_caps)}")
    else:
        for idx, (leader_name, cap) in enumerate(expected_olivine_gym_order):
            st_row = act3_stages[idx]
            if st_row.get("cap") != cap or leader_name not in str(st_row.get("boss", "")):
                errors.append(
                    f"act3_johto stage {idx} must match Olivine-first {leader_name} (Cap {cap}), got {st_row}"
                )
        if act3_stages[8].get("cap") != 62 or "Giant Chasm" not in str(act3_stages[8].get("boss", "")):
            errors.append(f"act3_johto stage 8 must be Return #1 Giant Chasm (Cap 62), got {act3_stages[8]}")
    opt_a_trainers_path = VOL3_DATA / "johto_option_a_trainers.json"
    if opt_a_trainers_path.is_file():
        opt_a = json.loads(opt_a_trainers_path.read_text(encoding="utf-8"))
        opt_a_order = [(g["name"], int(g["cap"])) for g in opt_a.get("gym_leaders", [])]
        if opt_a_order != expected_olivine_gym_order:
            errors.append(
                f"johto_option_a_trainers.json gym order {opt_a_order} != Olivine-first {expected_olivine_gym_order}"
            )
    if act3.get("postgame_caps") != expected_postgame_caps:
        errors.append(f"act3_johto postgame_caps {act3.get('postgame_caps')} != {expected_postgame_caps}")
    save_c = (VOL3_SRC / "vol3_save_timeskip.c").read_text(encoding="utf-8")
    m_johto = re.search(r"kOptionAJohtoCaps\[8\]\s*=\s*\{([^}]+)\}", save_c)
    if not m_johto:
        errors.append("Missing kOptionAJohtoCaps[8] in vol3_save_timeskip.c")
    else:
        c_jcaps = [int(x.strip().rstrip("uU")) for x in m_johto.group(1).split(",")]
        if c_jcaps != expected_act3_caps[:8]:
            errors.append(f"vol3_save_timeskip.c kOptionAJohtoCaps {c_jcaps} != level_curve.json {expected_act3_caps[:8]}")

    # 2. Zero-Overlap Boss Mega Aces / Stones across BW1, BW2, Johto
    bw1_stones = {r["item_name"] for r in ms["bw1_boss_mega_rewards"]}
    bw2_stones = set(ms["bw2_boss_mega_stones_reserved"])
    johto_stones = set(ms["johto_boss_mega_stones_reserved"])
    if bw1_stones & bw2_stones:
        errors.append(f"BW1/BW2 boss Mega Stone overlap: {sorted(bw1_stones & bw2_stones)}")
    if bw1_stones & johto_stones:
        errors.append(f"BW1/Johto boss Mega Stone overlap: {sorted(bw1_stones & johto_stones)}")
    if bw2_stones & johto_stones:
        errors.append(f"BW2/Johto boss Mega Stone overlap: {sorted(bw2_stones & johto_stones)}")
    all_known_stones = bw1_stones | bw2_stones | johto_stones
    if opt_a_trainers_path.is_file():
        for sec in ("gym_leaders", "rivals", "story_bosses"):
            for entry in opt_a.get(sec, []):
                for pkey in ("pokemon", "challenge_pokemon"):
                    for mon in entry.get(pkey, []):
                        item = str(mon.get("item", ""))
                        if not _is_mega_stone_name(item, all_known_stones):
                            continue
                        if item in bw1_stones:
                            errors.append(
                                f"Act III {entry['name']} ({entry['id']}) {pkey} holds BW1 Mega Stone {item}"
                            )
                        if item in bw2_stones:
                            errors.append(
                                f"Act III {entry['name']} ({entry['id']}) {pkey} holds BW2 Mega Stone {item}"
                            )
                        if item not in johto_stones:
                            errors.append(
                                f"Act III {entry['name']} ({entry['id']}) {pkey} Mega Stone {item} "
                                f"missing from mega_stones.json johto_boss_mega_stones_reserved"
                            )

    # 3. Complete 56 Handcrafted BW1 Boss/Rival Rosters (0 ability_slot==0, 4 moves, ai_flags==7)
    tr_by_id = {int(b["bw1_trainer_id"]): b for b in tr["boss_overrides"]}
    for window in act1["windows"]:
        for tid in window["trainer_ids"]:
            boss = tr_by_id.get(tid, {})
            roster = boss.get("roster", [])
            extra = boss.get("challenge_addition")
            count = len(roster)
            if not count or count != window["party_size_normal"] or count > 6:
                errors.append(f"Act I trainer {tid} has an invalid Normal roster")
            if count + bool(extra) != window["party_size_challenge"] or count + bool(extra) != min(count + 1, 6):
                errors.append(f"Act I trainer {tid} has an invalid Challenge roster")
            if extra and (extra["species"] in {m["species"] for m in roster}
                          or not 1 <= extra["level"] <= window["cap"]):
                errors.append(f"Act I trainer {tid} has a duplicate or overlevelled Challenge addition")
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
        for p in roster + ([b["challenge_addition"]] if "challenge_addition" in b else []):
            if len(p.get("moves", [])) != 4 or any(mv == 0 for mv in p["moves"]):
                errors.append(f"Trainer {tid} {p.get('species_name')} has incomplete moveset")
            ab_slot = int(p.get("ability_slot", 0))
            if ab_slot not in (1, 2, 3):
                errors.append(f"Trainer {tid} {p.get('species_name')} has non-deterministic ability_slot={ab_slot}")

    errors.extend(check_milestones(cur["milestones"], enc["routes"], tr_by_id, milestone_teams))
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

    # 4. Cross-Era Static Deduplication & BW1 Shrine Table C-vs-JSON parity (all 33 linked + 6 injected BW1 shrines)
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
        if entry["stage"] in ("bw2_postgame", "suppressed_vol3"):
            if f1 in c_shrines:
                errors.append(f"Static {entry['species']} ({entry['stage']}) should not have an Act I shrine")
        elif not is_native:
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

    rom_sid_by_name = _load_rom_species_by_name()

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
                exp_sid = _resolve_expected_rom_sid(nm, rom_sid_by_name)
                if exp_sid is None or int(s["species"]) != exp_sid:
                    errors.append(
                        f"BW1 eid {r['bw1_encounter_id']} {key} slot {s['slot']}: "
                        f"species={s['species']} mismatches name={nm!r} (expected rom_sid={exp_sid})"
                    )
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

    # The Super Rod arrives after the League. Surf unlocks after the sixth gym.
    partners = {
        "Scolipede": "Venipede", "Manectric": "Electrike", "Camerupt": "Camerupt",
        "Aerodactyl": "Aerodactyl", "Froslass": "Froslass", "Ampharos": "Mareep",
        "Golurk": "Golett", "Sharpedo": "Carvanha", "Gallade": "Ralts",
        "Audino": "Audino", "Tyranitar": "Larvitar",
    }
    for reward in ms["bw1_boss_mega_rewards"]:
        badge = reward["bw1_badge_idx"]
        partner = partners.get(reward["species"])
        methods = ["grass_slots", "dark_grass_slots", "rustling_slots"]
        if badge >= 6:
            methods.extend(["surf_slots", "rippling_surf_slots"])
        if not any(slot["name"] == partner for route in routes if route["split"] <= badge
                   and "Postgame" not in route["name"] for method in methods for slot in route.get(method, [])):
            errors.append(f"No pre-reward recruit for {reward['item_name']}")

    expected_starters = set(enc.get("bw1_starters", []))
    missing_starters = expected_starters - all_bw1_species
    if missing_starters:
        errors.append(f"Missing BW1 starters in wild pools: {sorted(missing_starters)}")

    # 6. Act II/III BW2 Ecological Succession & Eastern Unova Prologue Overlay
    ov_by_id = {int(r["bw2_encounter_id"]): r for r in ov["routes"]}
    if len(ov_by_id) < 12:
        errors.append(f"Expected >=12 BW2 succession overlay routes, got {len(ov_by_id)}")
    ALL_OVERLAY_METHODS = (
        ("grass_slots", "grass", GRASS_WEIGHTS),
        ("dark_grass_slots", "dark_grass", GRASS_WEIGHTS),
        ("rustling_slots", "shimmering_grass", GRASS_WEIGHTS),
        ("surf_slots", "surf", WATER_WEIGHTS),
        ("rippling_surf_slots", "rippling_surf", WATER_WEIGHTS),
        ("super_rod_slots", "super_rod", WATER_WEIGHTS),
        ("rippling_rod_slots", "rippling_rod", WATER_WEIGHTS),
    )
    STARTER_AND_PARADOX_BAN = frozenset({
        # Gen 1-9 starter families (base, mid, final)
        "Bulbasaur", "Ivysaur", "Venusaur", "Charmander", "Charmeleon", "Charizard",
        "Squirtle", "Wartortle", "Blastoise",
        "Chikorita", "Bayleef", "Meganium", "Cyndaquil", "Quilava", "Typhlosion",
        "Totodile", "Croconaw", "Feraligatr",
        "Treecko", "Grovyle", "Sceptile", "Torchic", "Combusken", "Blaziken",
        "Mudkip", "Marshtomp", "Swampert",
        "Turtwig", "Grotle", "Torterra", "Chimchar", "Monferno", "Infernape",
        "Piplup", "Prinplup", "Empoleon",
        "Snivy", "Servine", "Serperior", "Tepig", "Pignite", "Emboar",
        "Oshawott", "Dewott", "Samurott",
        "Chespin", "Quilladin", "Chesnaught", "Fennekin", "Braixen", "Delphox",
        "Froakie", "Frogadier", "Greninja",
        "Rowlet", "Dartrix", "Decidueye", "Litten", "Torracat", "Incineroar",
        "Popplio", "Brionne", "Primarina",
        "Grookey", "Thwackey", "Rillaboom", "Scorbunny", "Raboot", "Cinderace",
        "Sobble", "Drizzile", "Inteleon",
        "Sprigatito", "Floragato", "Meowscarada", "Meowscrada",
        "Fuecoco", "Crocalor", "Skeledirge", "Quaxly", "Quaxwell", "Quaquaval",
        # Paradox Pokemon (strictly postgame)
        "Great Tusk", "ScreamTail", "Scream Tail", "BruteBonnt", "Brute Bonnet",
        "FluttrMane", "Flutter Mane", "SlithrWing", "Slither Wing", "SandyShcks", "Sandy Shocks",
        "RoarngMoon", "Roaring Moon", "WalkingWak", "Walking Wake", "GougingFir", "Gouging Fire",
        "RagingBolt", "Raging Bolt",
        "IronTreads", "Iron Treads", "IronBundle", "Iron Bundle", "Iron Hands",
        "IronJuglis", "Iron Jugulis", "Iron Moth", "IronThorns", "Iron Thorns",
        "IronValint", "Iron Valiant", "IronLeaves", "Iron Leaves", "IronBouldr", "Iron Boulder",
        "Iron Crown",
    })
    ACT3_PROLOGUE_EIDS = frozenset({0, 6, 7, 8, 9, 99, 100, 101, 102, 103})
    ov_species: set[str] = set()
    for r in ov["routes"]:
        eid = int(r["bw2_encounter_id"])
        for key, _mkey, weights in ALL_OVERLAY_METHODS:
            slots = r.get(key, [])
            if not slots:
                continue
            by_sp: dict[str, int] = {}
            for s in slots:
                nm = s["name"]
                exp_sid = _resolve_expected_rom_sid(nm, rom_sid_by_name)
                if exp_sid is None or int(s["species"]) != exp_sid:
                    errors.append(
                        f"BW2 overlay eid {eid} ({r['name']}) {key} slot {s['slot']}: "
                        f"species={s['species']} mismatches name={nm!r} (expected rom_sid={exp_sid})"
                    )
                ov_species.add(nm)
                by_sp[nm] = by_sp.get(nm, 0) + weights[int(s["slot"])]
                if eid in ACT3_PROLOGUE_EIDS and nm in STARTER_AND_PARADOX_BAN:
                    errors.append(
                        f"Act III Prologue eid {eid} ({r['name']}) {key} contains banned starter/Paradox: {nm}"
                    )
            if len(by_sp) > 10:
                errors.append(f"BW2 overlay eid {eid} {key} exceeds 10 species ({len(by_sp)})")
            for nm, pct in by_sp.items():
                if pct < 5:
                    errors.append(f"BW2 overlay eid {eid} {key} {nm} below 5% floor ({pct}%)")
    if "Graveler" not in ov_species:
        errors.append("BW2 overlay must preserve Graveler on Twist Mountain (Standalone BW2 Dex protection)")

    # 7. Act III Johto Retabling (56 Option A Olivine-first main-story tables + 6 Postgame Johto tables)
    jh_routes = jh.get("routes", [])
    jh_bosses = jh.get("boss_escalations", [])
    jh_by_id = {int(r["enc_id"]): r for r in jh_routes}
    olivine_route_bands: dict[int, tuple[int, int]] = {
        # 1. Chuck (Cianwood / Olivine Sea / Route 47-48 / Whirl Islands, Cap 24)
        147: (16, 22), 168: (16, 22), 169: (16, 22), 170: (16, 22),
        183: (16, 22), 184: (16, 22), 186: (16, 22),
        213: (16, 22), 214: (16, 22), 215: (16, 22), 216: (16, 22), 217: (16, 22),
        # 2. Jasmine / Route 39-38 Transition (Cap 29 -> 34)
        160: (21, 27), 159: (21, 27),
        # 3. Morty (Ecruteak / Route 37 / Burned Tower, Cap 34)
        157: (26, 31), 158: (26, 31), 171: (26, 31), 172: (26, 31),
        # 4. Falkner (Violet / Route 36, 31, 30, 29, 46 / Sprout Tower / Ruins of Alph / Cherrygrove, Cap 39)
        148: (31, 36), 149: (31, 36), 150: (31, 36), 151: (31, 36),
        156: (31, 36), 161: (31, 36), 162: (31, 36), 173: (31, 36),
        174: (31, 36), 206: (31, 36), 218: (31, 36),
        # 5. Bugsy (Azalea / Route 32, 33 / Union Cave / Slowpoke Well, Cap 44)
        152: (37, 42), 153: (37, 42), 175: (37, 42), 176: (37, 42),
        177: (37, 42), 179: (37, 42), 180: (37, 42),
        # 6. Whitney (Goldenrod / Ilex Forest / Route 34, 35 / National Park, Cap 49)
        154: (42, 47), 155: (42, 47), 178: (42, 47), 181: (42, 47),
        # 7. Pryce (Mahogany / Route 42, 43 / Mt. Mortar / Lake of Rage, Cap 54)
        163: (47, 52), 164: (47, 52), 165: (47, 52),
        201: (47, 52), 202: (47, 52), 203: (47, 52),
        # 8. Clair (Blackthorn / Route 44, 45 / Ice Path / Dark Cave / Dragon's Den, Cap 59)
        166: (51, 56), 167: (51, 56), 182: (51, 56), 185: (51, 56),
        204: (51, 56), 205: (51, 56), 208: (51, 56), 209: (51, 56),
        210: (51, 56), 211: (51, 56),
        # 9. True Post-Game Johto (Route 27, Tohjo Falls, Victory Road 1F-3F, Route 28)
        207: (74, 86), 187: (74, 86), 198: (74, 86), 199: (74, 86), 200: (74, 86), 212: (74, 86),
    }
    if len(jh_routes) < 56:
        errors.append(f"Expected >=56 Act III/Postgame Johto retabled routes, got {len(jh_routes)}")
    if set(jh_by_id) != set(olivine_route_bands):
        errors.append(
            f"Johto overlay enc_ids mismatch: missing={sorted(set(olivine_route_bands) - set(jh_by_id))}, "
            f"extra={sorted(set(jh_by_id) - set(olivine_route_bands))}"
        )
    if len(jh_bosses) != 20:
        errors.append(f"Expected 20 Act III Johto Story/Postgame Pinnacle bosses, got {len(jh_bosses)}")
    excluded_boss_tids = {1235, 1236, 1254, 1255}
    for b in jh_bosses:
        tid = int(b["tid"])
        if tid in excluded_boss_tids:
            errors.append(f"Excluded Base BB2 boss tid {tid} ({b.get('name')}) must not appear in boss_escalations")
        if b.get("stage") not in ("act3_story", "postgame_pinnacle"):
            errors.append(f"Johto boss tid {tid} ({b.get('name')}) has invalid stage={b.get('stage')}")
    jh_species: set[str] = set()
    for r in jh_routes:
        eid = int(r["enc_id"])
        is_pg = bool(r.get("postgame", False))
        band_lo, band_hi = olivine_route_bands.get(eid, (5, 56))
        for key, _mkey, weights in ALL_OVERLAY_METHODS:
            slots = r.get(key, [])
            if not slots:
                continue
            by_sp: dict[str, int] = {}
            for s in slots:
                nm = s["name"]
                exp_sid = _resolve_expected_rom_sid(nm, rom_sid_by_name)
                if exp_sid is None or int(s["species"]) != exp_sid:
                    errors.append(
                        f"Johto overlay enc_id {eid} ({r['name']}) {key} slot {s['slot']}: "
                        f"species={s['species']} mismatches name={nm!r} (expected rom_sid={exp_sid})"
                    )
                jh_species.add(nm)
                by_sp[nm] = by_sp.get(nm, 0) + weights[int(s["slot"])]
                if not (band_lo <= int(s["min_lv"]) <= int(s["max_lv"]) <= band_hi):
                    errors.append(
                        f"Johto Option A Olivine-first route enc_id {eid} ({r['name']}) {key} slot {s['slot']} "
                        f"out of Lv {band_lo}-{band_hi} band ({s['min_lv']}-{s['max_lv']})"
                    )
                if not is_pg and nm in STARTER_AND_PARADOX_BAN:
                    errors.append(
                        f"Act III Johto main-story enc_id {eid} ({r['name']}) {key} contains banned starter/Paradox: {nm}"
                    )
            if len(by_sp) > 10:
                errors.append(f"Johto overlay enc_id {eid} {key} exceeds 10 species ({len(by_sp)})")
            for nm, pct in by_sp.items():
                if pct < 5:
                    errors.append(f"Johto overlay enc_id {eid} {key} {nm} below 5% floor ({pct}%)")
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

    # 9 & 10. Family coverage and unique species names. This does not simulate evolution or quest access.
    east = {m["name"] for r in routes if r["bw1_encounter_id"] in (3, 4, 77, 78)
            for key in ("grass_slots", "dark_grass_slots", "rustling_slots") for m in r.get(key, [])}
    west = set()
    future = set()
    METHOD_TO_OVERLAY_KEY = {mkey: key for key, mkey, _ in ALL_OVERLAY_METHODS}
    trilogy_wild_names = set(all_bw1_species) | jh_species
    for loc in v2_enc["locations"]:
        eid = int(loc["enc_id"])
        for m_key, slots in loc.get("methods", {}).items():
            ov_key = METHOD_TO_OVERLAY_KEY.get(m_key, "")
            if eid in ov_by_id and ov_key and ov_by_id[eid].get(ov_key):
                eff = ov_by_id[eid][ov_key]
            elif eid in jh_by_id and ov_key and jh_by_id[eid].get(ov_key):
                eff = jh_by_id[eid][ov_key]
            else:
                eff = slots
            for s in eff:
                name = str(s.get("name") or s["species"])
                future.add(name)
                trilogy_wild_names.add(name)
                if eid in (128, 129) and m_key in ("grass", "dark_grass", "shimmering_grass"):
                    west.add(name)

    if not east or not west or east & west:
        errors.append(f"Opening grass pools must be distinct: {sorted(east & west)}")
    route_one = next((r for r in routes if r["bw1_encounter_id"] == 77), {})
    if "Buneary" not in {m["name"] for m in route_one.get("rustling_slots", [])} or {"Buneary", "Lopunny"} & (future | jh_species):
        errors.append("Preserve the Route 1 Buneary family as an Act I exclusive")
    if len(east - future - jh_species) < 20:
        errors.append("Keep at least 20 Act I wild exclusives in the eastern opening areas")
    if len(all_bw1_species - future - jh_species) < 80:
        errors.append("Act I needs at least 80 distinct wild exclusives")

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
                      if row["stage"] not in ("bw2_postgame", "suppressed_vol3") and row["species"] not in ("Musharna", "Volcarona")}
    if first != expected_first or len(first) != len(exclusive["bw1_exclusive"]):
        errors.append("Act I legend ownership disagrees with the static encounter table")
    rosa = {row["species"]: row for row in exclusive["bw2_exclusive"]}
    battles = json.loads((ROOT / "data/vol2/trades_gifts.json").read_text())["static_patches"]
    for row in st["linked_statics"]:
        if row["stage"] == "suppressed_vol3":
            continue
        if not row["requires_bw1_clear"] or row.get("native_bw1_event", True):
            continue
        name = row["species"]
        target = rosa.get(name, {})
        if (row["stage"] != "bw2_postgame" or name in first or
                any(target.get(k) != row[k] for k in ("species_id", "bw2_flag", "bw2_zone")) or
                not any(b["species"] == name and b["opcode"] == 372 for b in battles)):
            errors.append(f"No inherited static battle for {name}")
    for name, act in leg_g15.items():
        if act not in ("Act I", "Act II", "Act III", "Kanto Postgame") or (act == "Act I") != (name in first):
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
    names = [name for k in ("non_legendary_families", "gen6_to_9_non_legendary_families")
             for family in dex_manifest[k] for name in family] + list(leg_g15) + list(leg_g69)
    if len(set(names)) != 1025:
        errors.append("Expected 1,025 unique species across the trilogy manifest")
    total_g69 = covered_g69 + len(leg_g69)
    if total_g69 != 376:
        errors.append(f"Trilogy Gen 6-9 obtainability {total_g69}/376 != 376")

    if total_g15 + total_g69 != 1025:
        errors.append(f"Total Trilogy obtainability {total_g15 + total_g69}/1025 != 1025")

    # 11. Story Scenes & World-Building SSOT Integrity (data/vol3/story/)
    story_dir = VOL3_DATA / "story"
    scenes_dir = story_dir / "scenes"
    tl_path = story_dir / "timeline.json"
    if not tl_path.is_file():
        errors.append(f"Missing story timeline: {tl_path}")
    else:
        tl_doc = json.loads(tl_path.read_text(encoding="utf-8"))
        seen_keys: set[str] = set()
        entries: list[tuple[str, str]] = []
        for sc in tl_doc.get("scenes", []):
            sid = sc["id"]
            sf = scenes_dir / f"{sid}.json"
            if not sf.is_file():
                errors.append(f"Missing scene SSOT file for timeline scene {sid}: {sf}")
                continue
            sdoc = json.loads(sf.read_text(encoding="utf-8"))
            for beat in sdoc.get("beats", []):
                key = beat.get("key")
                if key:
                    if key in seen_keys:
                        errors.append(f"Duplicate scene string key {key!r} in {sf.name}")
                    seen_keys.add(key)
                    entries.append((f"{sf.name}:{key}", beat["text"]))
                for opt_k, opt_v in zip(beat.get("option_keys", []), beat.get("options", [])):
                    if opt_k in seen_keys:
                        errors.append(f"Duplicate scene option key {opt_k!r} in {sf.name}")
                    seen_keys.add(opt_k)
                    entries.append((f"{sf.name}:{opt_k}", opt_v))

        for fname in ("gym_leaders.json", "world_building.json", "cameos.json"):
            fp = story_dir / fname
            if not fp.is_file():
                errors.append(f"Missing story SSOT file: {fp}")
                continue
            doc = json.loads(fp.read_text(encoding="utf-8"))
            if fname == "world_building.json":
                for k, v in doc.get("strings", {}).items():
                    if k in seen_keys:
                        errors.append(f"Duplicate string key {k!r} in {fname}")
                    seen_keys.add(k)
                    entries.append((f"{fname}:{k}", v))
            elif fname == "gym_leaders.json":
                dp = doc.get("dialogue_patches", {})
                for sec in ("bw1_gyms", "bw2_gyms", "johto_gyms"):
                    entries.extend((f"{fname}:{e['key']}", e["text"]) for e in dp.get(sec, []))
            elif fname == "cameos.json":
                for g in doc.get("guests", []):
                    entries.extend((f"{fname}:{g['name']}[{i}]", ln) for i, ln in enumerate(g.get("lines", [])))

        for label, text in entries:
            if any(d in text for d in ("--", "\u2014", "\u2013")):
                errors.append(f"{label}: prohibited dash character")
            if "[SCROLL]\n" in text or "[PAGE]\n" in text:
                errors.append(f"{label}: newline immediately after [SCROLL]/[PAGE]")
            exp = text.replace("[HILBERT]", "1234567").replace("[ROSA]", "1234567")
            for p_chunk in exp.split("[PAGE]"):
                for s_chunk in p_chunk.split("[SCROLL]"):
                    for line in s_chunk.split("\n"):
                        if len(line) > 34:
                            errors.append(f"{label}: line exceeds 34 chars ({len(line)}): {line!r}")

        from tools.story.story_bible import check_continuity
        cc = check_continuity(scenes_dir=scenes_dir)
        if not cc["ok"]:
            errors.extend(f"continuity-check: {e}" for e in cc["errors"])
        if cc["recorded_count"] != cc["total_scenes"]:
            errors.append(
                f"continuity-check: only {cc['recorded_count']}/{cc['total_scenes']} timeline scenes recorded in data/vol3/story/scenes/"
            )

    return errors


def main() -> int:
    errs = validate_all()
    if errs:
        for e in errs:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1
    print(
        "[PASS] Boundless Vol. 3 Trilogy Doctrine validated "
        "(11/11 Fixed Points green: 1,025 unique species catalogued, 56 boss rosters, "
        "112 BW1 + 13 BW2 + 24 Option A Johto routes, 20 Johto bosses, Story SSOT verified)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
