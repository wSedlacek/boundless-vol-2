#!/usr/bin/env python3
"""ROM-free Pokémon Unwritten Trilogy Doctrine Validator.

Verifies all 11 Fixed Points across data/unwritten/*.json and compat/unwritten/src/*.c:
  1. 3-Act Level Cap Sync (level_curve.json == bw1_trainers.json == unwritten_campaign.c, incl. Cap 55/58/75)
  2. Zero-Overlap Boss Mega Aces & Mega Stone Rewards across BW1, BW2, and Johto
  3. Complete 56 Handcrafted BW1 Boss & Rival Rosters (4 moves, valid levels, ai_flags=7, deterministic ability_slot in {1,2,3})
     + Global 616-Trainer Policy & 1,960-Trainer TR3D coverage
  4. Cross-Era Static Deduplication Parity (statics.json == unwritten_save_timeskip.c)
  5. Complete 112-Table BW1 Ecology (<=10 species/route, >=5% floor, 0 Climate Law 10a violations, 9 BW1 Starters, >=50 unique areas)
  6. Act II BW2 Ecological Succession Overlay (13 routes across grass & dark grass, Graveler preserved, >=5% floor)
  7. Act III Johto Trilogy Retabling (24 Option A Fresh-Start routes incl. Perrserker & Cursola) + 20 Act III Story & Postgame Pinnacle Boss Escalations
  8. 24 Shared BW1 <-> BW2 Unova Ecological Succession Routes (familiar anchors + migrated out + newcomers)
  9. Cross-era ownership and reachable wild encounters
 10. National species sources, evolution paths and Sinnoh reservations
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
UNWRITTEN_DATA = ROOT / "data" / "unwritten"
UNWRITTEN_SRC = ROOT / "compat" / "unwritten" / "src"

from tools.unwritten.team_design import challenge_roster, odd_double, odd_doubles  # noqa: E402
from tools.unwritten import build_dex_manifest, kanto_region, placements, team_laws, wild_laws  # noqa: E402
from tools.unwritten.teams import campaign_trainers, gym_partners, johto_extra_trainers, kanto_trainers  # noqa: E402
from tools.unwritten.base_lib import (  # noqa: E402
    BANNED_ITEMS,
    BANNED_MOVES,
    ability_item_issue,
    canonical_species_name,
    item_issue,
    norm_key,
)

_NON_MEGA_ITE_ITEMS = frozenset({"Eviolite", "Black Augurite"})
_GENDERED_SPECIES_SIDS = {
    "Nidoran♀": 29,
    "Nidoran⑮": 29,
    "Nidoran♂": 32,
    "Nidoran⑭": 32,
}


def _load_rom_species_by_name() -> dict[str, int]:
    """Build a fail-closed normalized species name -> ROM species ID map from pokedex_entries.json."""
    pd = json.loads((ROOT / "data" / "unwritten" / "base" / "pokedex_entries.json").read_text(encoding="utf-8"))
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

GRASS_WEIGHTS = wild_laws.WEIGHTS['grass_slots']
WATER_WEIGHTS = wild_laws.WEIGHTS['surf_slots']
ROD_WEIGHTS = wild_laws.WEIGHTS['super_rod_slots']

COLD_ONLY_SPECIES = {"Snom", "Cubchoo", "Snover", "Vanillite", "Swinub", "Cetoddle", "Bergmite", "Spheal", "Snorunt", "Cryogonal", "Baxcalibur"}
VOLCANIC_ONLY_SPECIES = {"Magby", "Slugma", "Torkoal", "Numel"}
COLD_ZONES = {
    "Cold Storage (BW1 Exclusive)",
    "Twist Mountain Upper (BW1)",
    "Twist Mountain Lower Mines (BW1)",
    "Giant Chasm Exterior & Caves (BW1)",
    "Giant Chasm Crater & Kyurem Cave (BW1)",
}

# Unwritten Doctrine Law 14 & Law 15b anti-synergy tables (ROM-free, synced with validate_base.py)
_BANNED_ITEMS_NK = frozenset(norm_key(x) for x in BANNED_ITEMS)
_BANNED_MOVES_NK = frozenset(norm_key(x) for x in BANNED_MOVES)
_LOCK_MOVES_NK = frozenset(norm_key(x) for x in (
    "Outrage", "Thrash", "Petal Dance", "Giga Impact", "Hyper Beam",
    "Blast Burn", "Frenzy Plant", "Hydro Cannon", "Rock Wrecker",
    "Roar of Time", "Eternabeam", "Meteor Assault", "Prismatic Laser",
))
_FILL50_MOVES_NK = frozenset(norm_key(x) for x in (
    "Tackle", "Scratch", "Pound", "Growl", "Tail Whip", "Leer", "String Shot",
    "Splash", "Defense Curl", "Harden", "Withdraw", "Sand Attack", "Smokescreen",
    "Water Gun", "Ember", "Vine Whip", "ThunderShock", "Gust", "Peck",
    "Quick Attack", "Bite", "Confusion", "Mud-Slap", "Astonish", "Lick",
    "Smog", "Poison Sting", "Fury Swipes", "Fury Attack", "DoubleSlap",
    "Comet Punch", "Bind", "Wrap", "Constrict", "Clamp", "Whirlpool",
    "Fire Spin", "Sand Tomb",
))
_WEATHER_DEP_ABS_NK = frozenset(norm_key(x) for x in (
    "Chlorophyll", "Solar Power", "Leaf Guard", "Harvest",
    "Swift Swim", "Rain Dish", "Sand Rush", "Sand Force", "Sand Veil",
    "Slush Rush", "Ice Body", "Snow Cloak",
))
_WEATHER_SETTERS_NK = frozenset(norm_key(x) for x in (
    "Drought", "Drizzle", "Sand Stream", "Snow Warning", "Orichalcum Pulse",
    "Sunny Day", "Rain Dance", "Sandstorm", "Hail", "Snowscape", "Chilly Reception",
))
_RECOIL_MOVES_NK = frozenset(norm_key(x) for x in (
    "Brave Bird", "Flare Blitz", "Head Smash", "Double-Edge", "Wild Charge",
    "Wood Hammer", "Wave Crash", "Volt Tackle", "Head Charge", "Submission",
    "Take Down", "Jump Kick", "Hi Jump Kick", "High Jump Kick", "Light of Ruin",
))
_SETUP_MOVES_NK = frozenset(norm_key(x) for x in (
    "Swords Dance", "Nasty Plot", "Dragon Dance", "Calm Mind", "Bulk Up",
    "Quiver Dance", "Shell Smash", "Shift Gear", "Coil", "Curse", "Work Up",
    "Agility", "Rock Polish", "Autotomize", "Iron Defense", "Amnesia",
    "Acid Armor", "Cotton Guard", "Barrier", "Cosmic Power", "Stockpile",
    "Tail Glow", "Growth", "Hone Claws", "Howl", "Meditate", "Focus Energy",
    "Victory Dance", "Tidy Up", "No Retreat", "Clangorous Soul", "Acupressure",
    "Belly Drum", "Geomancy", "Charge Beam", "Flame Charge", "Power-Up Punch",
    "Trailblaze",
))
_PHYS_SETUP_NK = frozenset(norm_key(x) for x in (
    "Swords Dance", "Dragon Dance", "Bulk Up", "Coil", "Belly Drum",
    "Hone Claws", "Shift Gear", "Victory Dance", "Tidy Up", "Howl",
))
_SPEC_SETUP_NK = frozenset(norm_key(x) for x in (
    "Nasty Plot", "Calm Mind", "Quiver Dance", "Tail Glow", "Geomancy", "Take Heart",
))
_SG_FLINCH_NK = frozenset(norm_key(x) for x in ("Air Slash", "Iron Head", "Rock Slide", "Zen Headbutt"))
_SCREEN_MOVES_NK = frozenset(norm_key(x) for x in ("Reflect", "Light Screen", "Aurora Veil"))
_DOUBLES_ONLY_ABS_NK = frozenset({"friendguard", "telepathy"})


def _load_romfree_battle_metadata() -> tuple[dict[str, str], dict[str, tuple[str, str, str]]]:
    """Load ROM-free move categories and effective Vol. II species abilities from tracked snapshots."""
    vb_path = ROOT / "research" / "snapshots" / "vanilla_base_baseline.json"
    vb = json.loads(vb_path.read_text(encoding="utf-8"))
    move_cats: dict[str, str] = {}
    for mv in vb.get("moves", {}).values():
        nm = str(mv.get("name", ""))
        cat = str(mv.get("category", ""))
        if nm and cat:
            move_cats[norm_key(nm)] = cat
    bm_path = ROOT / "data" / "unwritten" / "base" / "balance_moves.json"
    if bm_path.is_file():
        bm = json.loads(bm_path.read_text(encoding="utf-8"))
        for mv in bm.get("moves", []):
            nm = str(mv.get("move", ""))
            if nm and mv.get("category"):
                move_cats[norm_key(nm)] = str(mv["category"])

    sp_abs: dict[str, tuple[str, str, str]] = {}
    for key, row in vb.get("species", {}).items():
        if not key.endswith(":0"):
            continue
        nm = canonical_species_name(str(row.get("name", "")))
        if nm:
            sp_abs[norm_key(nm)] = (
                str(row.get("ability1", "")),
                str(row.get("ability2", "")),
                str(row.get("ability_hidden", "")),
            )
    bs_path = ROOT / "data" / "unwritten" / "base" / "balance_species.json"
    if bs_path.is_file():
        bs = json.loads(bs_path.read_text(encoding="utf-8"))
        for row in bs.get("species", []):
            if int(row.get("form", 0)) != 0:
                continue
            nk = norm_key(canonical_species_name(str(row.get("species", ""))))
            cur = list(sp_abs.get(nk, ("", "", "")))
            if "ability1" in row:
                cur[0] = str(row["ability1"] or "")
            if "ability2" in row:
                cur[1] = str(row["ability2"] or "")
            if "ability_hidden" in row:
                cur[2] = str(row["ability_hidden"] or "")
            sp_abs[nk] = (cur[0], cur[1], cur[2])
    return move_cats, sp_abs


def _resolve_mon_ability(
    species_name: str,
    declared_ability: str | None,
    ability_slot: int,
    sp_abs: dict[str, tuple[str, str, str]],
) -> str:
    if declared_ability:
        return declared_ability
    slots = sp_abs.get(norm_key(canonical_species_name(species_name)))
    if not slots:
        return ""
    idx = max(0, min(2, ability_slot - 1))
    return slots[idx] or slots[0]


def _audit_trainer_roster_doctrine(
    label: str,
    mons: list[dict],
    *,
    is_boss: bool,
    battle_format: str,
    move_cats: dict[str, str],
    sp_abs: dict[str, tuple[str, str, str]],
    known_stones: set[str],
    errors: list[str],
) -> None:
    """Enforce Doctrine Laws 14, 15a, 15b on a single trainer party (Normal or Challenge)."""
    if not mons:
        errors.append(f"[Law 15a Moveset] {label} has empty roster")
        return

    resolved: list[tuple[str, int, str, str, list[str]]] = []
    for m in mons:
        sp = str(m.get("species_name") or m.get("species") or "")
        lv = int(m["level"])
        ab_slot = int(m.get("ability_slot", 0))
        if ab_slot not in (1, 2, 3):
            errors.append(f"[Law 15a Ability Slot] {label} {sp} has non-deterministic ability_slot={ab_slot}")
        ab = _resolve_mon_ability(sp, m.get("ability"), ab_slot, sp_abs)
        raw_item = str(m.get("item_name") if "item_name" in m else (m.get("item") or "")).strip()
        if raw_item.lower() == "none":
            raw_item = ""
        mvs = [str(mv).strip() for mv in (m.get("move_names") if "move_names" in m else m.get("moves", [])) if str(mv).strip()]
        resolved.append((sp, lv, ab, raw_item, mvs))

    if len({wild_laws.species_key(sp) for sp, *_ in resolved}) != len(resolved):
        errors.append(f"[Law 15b Duplicate Species] {label} repeats a species")

    # Law 15b: Boss Duplicate Held Item Gate
    if is_boss:
        it_counts = Counter(norm_key(it) for _, _, _, it, _ in resolved if it)
        for it_nk, cnt in sorted(it_counts.items()):
            if cnt > 1:
                errors.append(f"[Law 15b Boss Dup Item] {label} carries duplicate held item {it_nk!r} x{cnt}")

    team_mvs_nk = {norm_key(mv) for *_, mvs in resolved for mv in mvs}
    team_abs_nk = {norm_key(ab) for _, _, ab, _, _ in resolved if ab}
    team_its = {it for _, _, _, it, _ in resolved if it}
    has_weather = bool((team_mvs_nk | team_abs_nk) & _WEATHER_SETTERS_NK) or ("Charizardite Y" in team_its)
    is_singles = str(battle_format).lower() in ("0", "single", "singles")

    for sp, lv, ab, raw_item, mvs in resolved:
        it_nk = norm_key(raw_item)
        ab_nk = norm_key(ab)
        mvs_nk = [norm_key(mv) for mv in mvs]
        mset_nk = set(mvs_nk)

        # Law 14: Zero banned RNG-robbery items & OHKO/evasion moves
        if it_nk in _BANNED_ITEMS_NK:
            errors.append(f"[Law 14 Banned Item] {label} {sp} holds banned item {raw_item!r}")
        for mv, mv_nk in zip(mvs, mvs_nk):
            if mv_nk in _BANNED_MOVES_NK:
                errors.append(f"[Law 14 Banned Move] {label} {sp} knows banned move {mv!r}")

        # Law 15a: Moveset completeness & zero duplicate moves
        min_mvs = 2 if lv <= 5 else 3
        if len(mvs) < min_mvs:
            errors.append(f"[Law 15a Moveset] {label} {sp} has {len(mvs)} moves (<{min_mvs})")
        if len(mset_nk) != len(mvs):
            errors.append(f"[Law 15b Duplicate Move] {label} {sp} has duplicate moves {mvs}")

        # Law 15b: AI anti-synergies
        if len(mset_nk & _LOCK_MOVES_NK) >= 2:
            errors.append(f"[Law 15b Double-Lock] {label} {sp} carries 2+ locking moves: {sorted(mset_nk & _LOCK_MOVES_NK)}")
        if lv >= 50 and (mset_nk & _FILL50_MOVES_NK):
            errors.append(f"[Law 15b Lv50 Filler] {label} Lv{lv} {sp} carries filler move(s): {sorted(mset_nk & _FILL50_MOVES_NK)}")
        if it_nk == "lightclay" and not (mset_nk & _SCREEN_MOVES_NK):
            errors.append(f"[Law 15b Dead Light Clay] {label} {sp} holds Light Clay with 0 screen moves")
        if ab_nk == "prankster" and not any(move_cats.get(mk) == "Status" for mk in mset_nk):
            errors.append(f"[Law 15b Dead Prankster] {label} {sp} has Prankster with 0 status moves")
        if ab_nk == "rockhead" and lv >= 15 and not (mset_nk & _RECOIL_MOVES_NK):
            errors.append(f"[Law 15b Dead Rock Head] {label} {sp} has Rock Head with 0 recoil moves")
        if ab_nk == "simple" and not (mset_nk & _SETUP_MOVES_NK):
            errors.append(f"[Law 15b Dead Simple] {label} {sp} has Simple with 0 setup moves")
        if ab_nk == "noguard" and "dynamicpunch" in mset_nk:
            errors.append(f"[Law 15b Guaranteed Confusion] {label} {sp} pairs No Guard + DynamicPunch")
        if ab_nk == "serenegrace" and (mset_nk & _SG_FLINCH_NK):
            errors.append(f"[Law 15b Serene Grace Flinch] {label} {sp} pairs Serene Grace + {sorted(mset_nk & _SG_FLINCH_NK)}")
        if ab_nk in _WEATHER_DEP_ABS_NK and not has_weather and not _is_mega_stone_name(raw_item, known_stones):
            errors.append(f"[Law 15b Inert Weather] {label} {sp} has inert {ab} without team weather setter")
        if ab_nk in ("poisonheal", "toxicboost") and it_nk != "toxicorb":
            errors.append(f"[Law 15b Dead {ab}] {label} {sp} has {ab} without Toxic Orb (holds {raw_item!r})")
        if ab_nk == "quickfeet" and it_nk not in ("toxicorb", "flameorb"):
            errors.append(f"[Law 15b Dead Quick Feet] {label} {sp} has Quick Feet without Toxic/Flame Orb")
        if is_singles and ab_nk in _DOUBLES_ONLY_ABS_NK:
            errors.append(f"[Law 15b Dead Singles {ab}] {label} {sp} has Doubles-only {ab} in Single battle")
        if "acrobatics" in mset_nk and it_nk and not it_nk.endswith("berry") and not it_nk.endswith("gem"):
            errors.append(f"[Law 15b Acrobatics Item] {label} {sp} pairs Acrobatics with permanent item {raw_item!r}")

        cats = [move_cats[mk] for mk in mset_nk if mk in move_cats]
        n_phys = sum(1 for c in cats if c == "Physical")
        n_spec = sum(1 for c in cats if c == "Special")
        if (mset_nk & _PHYS_SETUP_NK) and n_phys == 0 and n_spec > 0:
            errors.append(f"[Law 15b Backwards Setup] {label} {sp} has Physical setup with 0 Physical attacks: {mvs}")
        if (mset_nk & _SPEC_SETUP_NK) and n_spec == 0 and n_phys > 0:
            errors.append(f"[Law 15b Backwards Setup] {label} {sp} has Special setup with 0 Special attacks: {mvs}")
        if it_nk == "assaultvest" and any(c == "Status" for c in cats):
            errors.append(f"[Law 15b Assault Vest] {label} {sp} holds Assault Vest with a Status move")
        if it_nk in ("choiceband", "muscleband") and cats and n_phys == 0:
            errors.append(f"[Law 15b Dead {raw_item}] {label} {sp} holds {raw_item} with 0 Physical moves")
        if it_nk in ("choicespecs", "wiseglasses") and cats and n_spec == 0:
            errors.append(f"[Law 15b Dead {raw_item}] {label} {sp} holds {raw_item} with 0 Special moves")

        ab_it_err = ability_item_issue(ab, raw_item, mvs)
        if ab_it_err:
            errors.append(f"[Law 15b Ability/Item] {label} {sp} ({ab} + {raw_item}): {ab_it_err}")
        it_err = item_issue(it_nk, mset_nk)
        if it_err:
            errors.append(f"[Law 15b Item Purpose] {label} {sp} ({raw_item}): {it_err}")


def check_milestones(milestones, routes, bosses, teams):
    errors = []
    later = json.loads((ROOT / "data/unwritten/base/curriculum.json").read_text())["milestones"]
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

    lc = json.loads((UNWRITTEN_DATA / "level_curve.json").read_text(encoding="utf-8"))
    cur = json.loads((UNWRITTEN_DATA / "curriculum.json").read_text(encoding="utf-8"))
    ms = json.loads((UNWRITTEN_DATA / "mega_stones.json").read_text(encoding="utf-8"))
    st = json.loads((UNWRITTEN_DATA / "statics.json").read_text(encoding="utf-8"))
    enc = json.loads((UNWRITTEN_DATA / "bw1_encounters.json").read_text(encoding="utf-8"))
    ov = json.loads((UNWRITTEN_DATA / "bw2_trilogy_overlay.json").read_text(encoding="utf-8"))
    jh = json.loads((UNWRITTEN_DATA / "johto_trilogy_overlay.json").read_text(encoding="utf-8"))
    tr = json.loads((UNWRITTEN_DATA / "bw1_trainers.json").read_text(encoding="utf-8"))

    teams = json.loads((UNWRITTEN_DATA / "trainer_teams.json").read_text())
    milestone_teams = teams.copy()
    for region in ("unova", "johto", "routes"):
        base = json.loads((ROOT / f"data/unwritten/base/trainers_{region}.json").read_text())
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

    camp_c = (UNWRITTEN_SRC / "unwritten_campaign.c").read_text(encoding="utf-8")
    m = re.search(r"kBw1BadgeCaps\[9\]\s*=\s*\{([^}]+)\}", camp_c)
    if not m:
        errors.append("Missing kBw1BadgeCaps[9] in unwritten_campaign.c")
    else:
        c_caps = [int(x.strip()) for x in m.group(1).split(",")]
        if c_caps != expected_caps:
            errors.append(f"unwritten_campaign.c kBw1BadgeCaps {c_caps} != level_curve.json {expected_caps}")

    # Option A ("Triple Convergence") Act III Fresh-Start Johto curve (Mainland-First) & postgame ladder
    act3 = lc["acts"]["act3_johto"]
    expected_act3_caps = [24, 29, 34, 39, 44, 49, 54, 59, 62]
    expected_act3_starters = ["Grookey", "Fennekin", "Popplio"]
    expected_mainland_gym_order = [
        ("Morty", 24),
        ("Chuck", 29),
        ("Jasmine", 34),
        ("Falkner", 39),
        ("Bugsy", 44),
        ("Whitney", 49),
        ("Pryce", 54),
        ("Clair", 59),
    ]
    expected_johto_mega_rewards = [
        (1, 1070, "0x3F65", 3, "Sableye", 671, "Sablenite"),
        (2, 1059, "0x3F66", 4, "Heracross", 663, "Heracronite"),
        (3, 1061, "0x3F67", 5, "Steelix", 678, "Steelixite"),
        (4, 1086, "0x3F62", 0, "Pidgeot", 679, "Pidgeotite"),
        (5, 1108, "0x3F63", 1, "Golisopod", 725, "Golisopite"),
        (6, 1141, "0x3F64", 2, "Lopunny", 683, "Lopunnite"),
        (7, 1153, "0x3F68", 6, "Abomasnow", 657, "Abomasite"),
        (8, 1213, "0x3F69", 7, "Gyarados", 659, "Gyaradosite"),
    ]
    expected_postgame_caps = {
        "bw2_league_iris": 67,
        "bw1_postgame": 75,
        "johto_victory_road": 82,
        "johto_indigo_plateau": 86,
        "mt_silver_red": 95,
    }
    if act3.get("progression_order") != "mainland_first":
        errors.append(f"act3_johto progression_order must be 'mainland_first', got {act3.get('progression_order')!r}")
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
        for idx, (leader_name, cap) in enumerate(expected_mainland_gym_order):
            st_row = act3_stages[idx]
            if st_row.get("cap") != cap or leader_name not in str(st_row.get("boss", "")):
                errors.append(
                    f"act3_johto stage {idx} must match Mainland-First {leader_name} (Cap {cap}), got {st_row}"
                )
        if act3_stages[8].get("cap") != 62 or "Giant Chasm" not in str(act3_stages[8].get("boss", "")):
            errors.append(f"act3_johto stage 8 must be Return #1 Giant Chasm (Cap 62), got {act3_stages[8]}")
    opt_a_trainers_path = UNWRITTEN_DATA / "johto_option_a_trainers.json"
    opt_a: dict = {}
    if not opt_a_trainers_path.is_file():
        errors.append(f"Missing {opt_a_trainers_path}")
    else:
        opt_a = json.loads(opt_a_trainers_path.read_text(encoding="utf-8"))
        opt_a_order = [(g["name"], int(g["cap"])) for g in opt_a.get("gym_leaders", [])]
        if opt_a_order != expected_mainland_gym_order:
            errors.append(
                f"johto_option_a_trainers.json gym order {opt_a_order} != Mainland-First {expected_mainland_gym_order}"
            )
    if act3.get("postgame_caps") != expected_postgame_caps:
        errors.append(f"act3_johto postgame_caps {act3.get('postgame_caps')} != {expected_postgame_caps}")
    save_c = (UNWRITTEN_SRC / "unwritten_save_timeskip.c").read_text(encoding="utf-8")
    m_johto = re.search(r"kOptionAJohtoCaps\[8\]\s*=\s*\{([^}]+)\}", save_c)
    if not m_johto:
        errors.append("Missing kOptionAJohtoCaps[8] in unwritten_save_timeskip.c")
    else:
        c_jcaps = [int(x.strip().rstrip("uU")) for x in m_johto.group(1).split(",")]
        if c_jcaps != expected_act3_caps[:8]:
            errors.append(f"unwritten_save_timeskip.c kOptionAJohtoCaps {c_jcaps} != level_curve.json {expected_act3_caps[:8]}")

    # Option A Mainland-First HM Unlock DAG & kJohtoMegaRewards C-vs-JSON sync (unwritten_fracture.c)
    fracture_c = (UNWRITTEN_SRC / "unwritten_fracture.c").read_text(encoding="utf-8")
    m_hm_fn = re.search(r"unwritten_act3_hm_allowed_core\([^)]*\)\s*\{(.*?)\n\}", fracture_c, re.S)
    if not m_hm_fn:
        errors.append("Missing unwritten_act3_hm_allowed_core() in unwritten_fracture.c")
    else:
        hm_bits = {
            int(item_id): int(bit)
            for item_id, bit in re.findall(
                r"case\s+(\d+)u\s*:.*?1u\s*<<\s*(\d+)", m_hm_fn.group(1), re.S
            )
        }
        expected_hm_bits = {
            422: 3,  # HM03 Surf -> Fog Badge (Morty #1, before Chuck #2)
            421: 4,  # HM02 Fly -> Storm Badge (Chuck #2, before Jasmine #3)
            423: 0,  # HM04 Strength -> Zephyr Badge (Falkner #4, before Ice Path)
            420: 1,  # HM01 Cut -> Hive Badge (Bugsy #5, before Ilex/Whitney #6)
            424: 7,  # HM05 Waterfall -> Rising Badge (Clair #8)
            425: 7,  # HM06 Dive -> Rising Badge (Clair #8)
        }
        if hm_bits != expected_hm_bits:
            errors.append(
                f"unwritten_fracture.c HM unlock DAG mismatch: C={hm_bits} != Mainland-First {expected_hm_bits}"
            )
        badge_bit_to_order = {row[3]: row[0] for row in expected_johto_mega_rewards}
        if not (
            badge_bit_to_order[hm_bits.get(422, -1)] < 2  # Surf before Chuck #2
            and badge_bit_to_order[hm_bits.get(421, -1)] < 3  # Fly before Jasmine #3
            and badge_bit_to_order[hm_bits.get(423, -1)] < 8  # Strength before Ice Path / Clair #8
            and badge_bit_to_order[hm_bits.get(420, -1)] < 6  # Cut before Ilex / Whitney #6
            and badge_bit_to_order[hm_bits.get(424, -1)] == 8  # Waterfall at Clair #8
            and badge_bit_to_order[hm_bits.get(425, -1)] == 8  # Dive at Clair #8
        ):
            errors.append("Option A Mainland-First HM Unlock DAG ordering violated")

    m_jmega = re.search(r"kJohtoMegaRewards\[\d*\]\s*=\s*\{(.*?)\n\};", fracture_c, re.S)
    if not m_jmega:
        errors.append("Missing kJohtoMegaRewards in unwritten_fracture.c")
    else:
        c_jmega = [
            (int(bit), int(iid))
            for bit, iid in re.findall(r"\{\s*(\d+)u\s*,\s*(\d+)u\s*,", m_jmega.group(1))
        ]
        exp_c_jmega = [(row[3], row[5]) for row in expected_johto_mega_rewards]
        if c_jmega != exp_c_jmega:
            errors.append(
                f"unwritten_fracture.c kJohtoMegaRewards {c_jmega} != mega_stones.json Mainland-First {exp_c_jmega}"
            )

    # 2. Law 8a: Zero-Overlap Boss Mega Aces / Stones across all 5 regions (BW1, BW2, Johto, Kanto, Sinnoh)
    bw1_stones = {r["item_name"] for r in ms["bw1_boss_mega_rewards"]}
    bw2_stones = set(ms["bw2_boss_mega_stones_reserved"])
    johto_stones = set(ms["johto_boss_mega_stones_reserved"])
    kanto_rewards = ms.get("kanto_boss_mega_rewards", [])
    sinnoh_rewards = ms.get("sinnoh_boss_mega_rewards", [])
    kanto_stones = {r["item_name"] for r in kanto_rewards}
    sinnoh_stones = {r["item_name"] for r in sinnoh_rewards}
    stone_sets = [
        ("BW1", bw1_stones),
        ("BW2", bw2_stones),
        ("Johto", johto_stones),
        ("Kanto", kanto_stones),
        ("Sinnoh", sinnoh_stones),
    ]
    for i_a, (na, sa) in enumerate(stone_sets):
        for nb, sb in stone_sets[i_a + 1:]:
            if sa & sb:
                errors.append(f"{na}/{nb} boss Mega Stone overlap: {sorted(sa & sb)}")
    all_known_stones = bw1_stones | bw2_stones | johto_stones | kanto_stones | sinnoh_stones
    if len(kanto_rewards) != 8 or len(kanto_stones) != 8:
        errors.append(f"[Law 8a] kanto_boss_mega_rewards must define 8 unique Mega Stones, got {len(kanto_stones)}")
    if len(sinnoh_rewards) != 11 or len(sinnoh_stones) != 11:
        errors.append(f"[Law 8a] sinnoh_boss_mega_rewards must define 11 unique Mega Stones, got {len(sinnoh_stones)}")

    jh_rewards = ms.get("johto_boss_mega_rewards", [])
    actual_jh_rewards = [
        (
            int(r["gym_order"]),
            int(r["trainer_id"]),
            str(r["badge_flag"]),
            int(r["badge_bit"]),
            str(r["species"]),
            int(r["item_id"]),
            str(r["item_name"]),
        )
        for r in jh_rewards
    ]
    if actual_jh_rewards != expected_johto_mega_rewards:
        errors.append(
            f"[Law 8a] mega_stones.json johto_boss_mega_rewards mismatch: "
            f"actual={actual_jh_rewards} != expected={expected_johto_mega_rewards}"
        )
    jh_reward_stones = [r["item_name"] for r in jh_rewards]
    if len(set(jh_reward_stones)) != 8:
        errors.append(f"[Law 8a] johto_boss_mega_rewards stones must be 8 unique items, got {jh_reward_stones}")
    for st_nm in jh_reward_stones:
        if st_nm not in johto_stones:
            errors.append(f"[Law 8a] johto_boss_mega_rewards stone {st_nm!r} missing from johto_boss_mega_stones_reserved")

    if opt_a:
        jh_reward_by_tid = {int(r["trainer_id"]): r for r in jh_rewards}
        for gym in opt_a.get("gym_leaders", []):
            gtid = int(gym["id"])
            rew = jh_reward_by_tid.get(gtid)
            if rew is None:
                errors.append(f"[Law 8a] Act III Gym {gym['name']} ({gtid}) missing from johto_boss_mega_rewards")
                continue
            if int(gym["gym_order"]) != int(rew["gym_order"]) or str(gym["badge_flag"]) != str(rew["badge_flag"]):
                errors.append(
                    f"[Law 8a] Act III Gym {gym['name']} ({gtid}) order/flag mismatch vs mega_stones.json"
                )
            for pkey in ("pokemon", "challenge_pokemon"):
                party = gym.get(pkey, [])
                matching = [
                    m for m in party
                    if str(m.get("item", "")) == rew["item_name"]
                    and norm_key(str(m.get("species", ""))) == norm_key(rew["species"])
                ]
                if not matching:
                    errors.append(
                        f"[Law 8a] Act III Gym {gym['name']} ({gtid}) {pkey} missing "
                        f"{rew['species']} @ {rew['item_name']}"
                    )
        kanto_reward_by_tid = {int(r["trainer_id"]): r for r in kanto_rewards}
        for sec in ("gym_leaders", "rivals", "story_bosses"):
            for entry in opt_a.get(sec, []):
                etid = int(entry["id"])
                krew = kanto_reward_by_tid.get(etid)
                if krew is not None:
                    for pkey in ("pokemon", "challenge_pokemon"):
                        party = entry.get(pkey)
                        if pkey == "challenge_pokemon" and not party:
                            continue
                        matching = [
                            m for m in (party or [])
                            if str(m.get("item", "")) == krew["item_name"]
                            and norm_key(str(m.get("species", ""))) == norm_key(krew["species"])
                        ]
                        if not matching:
                            errors.append(
                                f"[Law 8a] Kanto Gym {entry['name']} ({etid}) {pkey} missing "
                                f"{krew['species']} @ {krew['item_name']}"
                            )
                allowed_stones = kanto_stones if krew is not None else johto_stones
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
                        if item not in allowed_stones:
                            errors.append(
                                f"Act III {entry['name']} ({entry['id']}) {pkey} Mega Stone {item} "
                                f"missing from mega_stones.json allowed set"
                            )

    # 3. Complete 56 Handcrafted BW1 Boss/Rival Rosters + Act I & Act III Doctrine Laws 14, 15a, 15b, 3e, 16
    move_cats, sp_abs = _load_romfree_battle_metadata()
    kanto = {t["id"]: t for t in kanto_trainers()}
    kanto_region.interior_cast(kanto.values())
    johto_extra = {t["id"]: t for t in johto_extra_trainers()}
    for trainer in gym_partners():
        kanto_region.check_challenger(trainer)
        _audit_trainer_roster_doctrine(
            f"Gym partner {trainer['id']}", trainer['pokemon'], is_boss=False, battle_format="Single",
            move_cats=move_cats, sp_abs=sp_abs, known_stones=all_known_stones, errors=errors,
        )
    for trainer in (*kanto.values(), *johto_extra.values()):
        region = 'Johto' if trainer['id'] in johto_extra else "Kanto"
        if region == "Johto":
            kanto_region.check_challenger(trainer)
        _audit_trainer_roster_doctrine(
            f"{region} {trainer['id']} ({trainer['name']})", trainer['pokemon'],
            is_boss=False, battle_format="Single", move_cats=move_cats, sp_abs=sp_abs,
            known_stones=all_known_stones, errors=errors,
        )
    tr_by_id = {int(b["bw1_trainer_id"]): b for b in tr["boss_overrides"]}
    for window in act1["windows"]:
        wcap = int(window["cap"])
        for tid in window["trainer_ids"]:
            boss = tr_by_id.get(tid, {})
            roster = boss.get("roster", [])
            extra = boss.get("challenge_addition")
            count = len(roster)
            if not count or count != window["party_size_normal"] or count > 6:
                errors.append(f"Act I trainer {tid} has an invalid Normal roster")
            if not extra or not len(challenge_roster(boss)) == window["party_size_challenge"] == min(count + 1, 6):
                errors.append(f"[Law 4 Challenge Team] Act I trainer {tid} needs a Challenge roster of its own")
            if extra and (extra["species"] in {m["species"] for m in roster}
                          or not 1 <= extra["level"] <= wcap):
                errors.append(f"Act I trainer {tid} has a duplicate or overlevelled Challenge addition")
            if roster:
                lvs = [int(m["level"]) for m in roster]
                if max(lvs) > wcap + 1:
                    errors.append(f"[Law 16 Level Cap] Act I tr_{tid} ({boss.get('name')}) max Lv {max(lvs)} > cap+1 ({wcap + 1})")
                if len(lvs) >= 2 and lvs[-1] < max(lvs[:-1]):
                    errors.append(f"[Law 16 Ace Spotlight] Act I tr_{tid} ({boss.get('name')}) final slot Lv {lvs[-1]} < {max(lvs[:-1])}")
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
        _audit_trainer_roster_doctrine(
            f"Act I tr_{tid} ({b.get('name')}) [Normal]",
            roster,
            is_boss=True,
            battle_format="Single",
            move_cats=move_cats,
            sp_abs=sp_abs,
            known_stones=all_known_stones,
            errors=errors,
        )
        if "challenge_addition" in b:
            _audit_trainer_roster_doctrine(
                f"Act I tr_{tid} ({b.get('name')}) [Challenge]",
                challenge_roster(b),
                is_boss=True,
                battle_format="Single",
                move_cats=move_cats,
                sp_abs=sp_abs,
                known_stones=all_known_stones,
                errors=errors,
            )

    # Law 19b: a Double Battle needs an even number of opposing Pokémon in every mode
    errors.extend(f"[Law 19b Even Doubles] {issue}" for issue in odd_doubles(campaign_trainers()))
    curated = {int(e["id"]): e for sec in ("gym_leaders", "rivals", "story_bosses") for e in (opt_a or {}).get(sec, [])}
    for tid, entry in curated.items():
        partner = curated.get(entry.get("paired_with"))
        if "paired_with" in entry and (partner is None or partner.get("paired_with") != tid):
            errors.append(f"Act III tr_{tid} ({entry['name']}) has no matching paired_with partner")
        for party in ("pokemon", "challenge_pokemon"):
            sides = [{"battle_format": entry.get("battle_format"), "pokemon": e.get(party) or e["pokemon"]} for e in (entry, partner) if e]
            if odd_double(*sides):
                errors.append(f"[Law 19b Even Doubles] Act III tr_{tid} ({entry['name']}) has an odd {party} total")

    # Act III curated bosses (Gyms, Rivals, Story Bosses): Laws 14, 15a, 15b, 3e, 16
    if opt_a:
        for sec in ("gym_leaders", "rivals", "story_bosses"):
            for entry in opt_a.get(sec, []):
                etid = int(entry["id"])
                ename = str(entry.get("name", "?"))
                ecap = int(entry["cap"])
                bf = str(entry.get("battle_format", "Single"))
                is_boss = sec in ("gym_leaders", "rivals") or bool(entry.get("is_boss", True))
                norm_party = entry.get("pokemon", [])
                ch_party = entry.get("challenge_pokemon")

                _audit_trainer_roster_doctrine(
                    f"Act III {sec} tr_{etid} ({ename}) [Normal]",
                    norm_party,
                    is_boss=is_boss,
                    battle_format=bf,
                    move_cats=move_cats,
                    sp_abs=sp_abs,
                    known_stones=all_known_stones,
                    errors=errors,
                )
                lvs = [int(m["level"]) for m in norm_party]
                if lvs:
                    if sec == "gym_leaders":
                        if max(lvs) != ecap:
                            errors.append(f"[Law 16 Level Cap] Act III Gym {ename} ({etid}) Normal max Lv {max(lvs)} != cap {ecap}")
                    elif max(lvs) > ecap:
                        errors.append(f"[Law 16 Level Cap] Act III {sec} {ename} ({etid}) Normal max Lv {max(lvs)} > cap {ecap}")
                    if len(lvs) >= 2 and lvs[-1] < max(lvs[:-1]):
                        errors.append(f"[Law 16 Ace Spotlight] Act III {sec} {ename} ({etid}) Normal final slot Lv {lvs[-1]} < {max(lvs[:-1])}")

                if ch_party is not None:
                    _audit_trainer_roster_doctrine(
                        f"Act III {sec} tr_{etid} ({ename}) [Challenge]",
                        ch_party,
                        is_boss=is_boss,
                        battle_format=bf,
                        move_cats=move_cats,
                        sp_abs=sp_abs,
                        known_stones=all_known_stones,
                        errors=errors,
                    )
                    if ch_party == norm_party:
                        errors.append(f"[Law 3e Challenge Diff] Act III {sec} {ename} ({etid}) Challenge roster identical to Normal")
                    ch_lvs = [int(m["level"]) for m in ch_party]
                    if ch_lvs:
                        if sec == "gym_leaders" and max(ch_lvs) not in (ecap, ecap + 1):
                            errors.append(f"[Law 16 Level Cap] Act III Gym {ename} ({etid}) Challenge max Lv {max(ch_lvs)} not in ({ecap}, {ecap + 1})")
                        if len(ch_lvs) >= 2 and ch_lvs[-1] < max(ch_lvs[:-1]):
                            errors.append(f"[Law 16 Ace Spotlight] Act III {sec} {ename} ({etid}) Challenge final slot Lv {ch_lvs[-1]} < {max(ch_lvs[:-1])}")
                    ch_by_sp = {norm_key(str(m["species"])): m for m in ch_party}
                    for nm_mon in norm_party:
                        nm_sp = norm_key(str(nm_mon["species"]))
                        nm_it = str(nm_mon.get("item") or "").strip()
                        ch_mon = ch_by_sp.get(nm_sp)
                        if ch_mon is not None:
                            ch_it = str(ch_mon.get("item") or "").strip()
                            if nm_it and not ch_it:
                                errors.append(f"[Law 15b Challenge Item Drop] Act III {ename} ({etid}) {nm_mon['species']} drops Normal item {nm_it!r}")
                            if _is_mega_stone_name(nm_it, all_known_stones) and not _is_mega_stone_name(ch_it, all_known_stones):
                                errors.append(f"[Law 15b Challenge Mega Drop] Act III {ename} ({etid}) {nm_mon['species']} drops Mega Stone {nm_it!r}")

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
    save_c = (UNWRITTEN_SRC / "unwritten_save_timeskip.c").read_text(encoding="utf-8")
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
    shrines_c = (UNWRITTEN_SRC / "unwritten_bw1_statics.c").read_text(encoding="utf-8")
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
        if entry["stage"] in ("bw2_postgame", "suppressed_unwritten"):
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
    scrcmd_c = (UNWRITTEN_SRC / "unwritten_bw1_scrcmd.c").read_text(encoding="utf-8")
    if "sUnwrittenBw1CmdTable[0x01BCu] = UnwrittenBw1_CmdStubU16;" not in scrcmd_c:
        errors.append("Missing BW1 roaming Tornadus duplicate guard (0x01BC) in unwritten_bw1_scrcmd.c")
    core_patch = (ROOT / "compat" / "unwritten" / "patches" / "0001-unwritten-core-hooks.patch").read_text(encoding="utf-8")
    if "unwritten_static_is_bit_caught(32u)" in core_patch or "EventWork_FlagGet(eventWork, 0x01E0u)" not in core_patch:
        errors.append("Missing unconditional Dragonspiral repeat guard in 0001-unwritten-core-hooks.patch")

    # 5. Complete 112-Table BW1 Ecology & Law 9b >=5% Floor & <=10 Density & Climate Law 10a
    routes = enc.get("routes", [])
    eids = {int(r["bw1_encounter_id"]) for r in routes}
    if eids != set(range(112)):
        errors.append(f"BW1 encounters missing IDs: {sorted(set(range(112)) - eids)}")

    unique_area_names = {r["name"] for r in routes}
    if len(unique_area_names) < 50:
        errors.append(f"Expected >=50 distinct BW1 area identities, got {len(unique_area_names)}")

    rom_sid_by_name = _load_rom_species_by_name()

    # Load trilogy_dex_manifest early for Law 8b evolutionary family checks & Legendary/Mythical wild bans
    dex_manifest = json.loads((UNWRITTEN_DATA / "trilogy_dex_manifest.json").read_text(encoding="utf-8"))
    family_members_by_nk: dict[str, set[str]] = {}
    for fk in ("non_legendary_families", "gen6_to_9_non_legendary_families"):
        for fam in dex_manifest.get(fk, []):
            fam_nks = {norm_key(canonical_species_name(s)) for s in fam}
            for s in fam_nks:
                family_members_by_nk[s] = fam_nks
    g69_legs = dex_manifest.get("gen6_to_9_legendary_shrines", [])
    LEGENDARY_WILD_BAN_NK = frozenset(
        norm_key(canonical_species_name(str(nm)))
        for nm in (
            list(dex_manifest.get("legendary_and_mythical_acts", {}).keys())
            + (list(g69_legs.keys()) if isinstance(g69_legs, dict) else list(g69_legs))
        )
    )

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
            ("super_rod_slots", ROD_WEIGHTS),
            ("rippling_rod_slots", ROD_WEIGHTS),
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
                if "Postgame" not in area_name and norm_key(canonical_species_name(nm)) in LEGENDARY_WILD_BAN_NK:
                    errors.append(f"[Law 9a Legendary Wild] BW1 eid {r['bw1_encounter_id']} ({area_name}) {key} contains legendary {nm}")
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

    # Law 8b (Act I): Every Act I Mega Stone reward has an evolutionary family member catchable at split <= unlock_split.
    # The Super Rod arrives after the League. Surf unlocks after the sixth gym.
    for reward in ms["bw1_boss_mega_rewards"]:
        badge = int(reward["bw1_badge_idx"])
        sp_nk = norm_key(canonical_species_name(str(reward["species"])))
        fam_nks = family_members_by_nk.get(sp_nk, {sp_nk})
        methods = ["grass_slots", "dark_grass_slots", "rustling_slots"]
        if badge >= 6:
            methods.extend(["surf_slots", "rippling_surf_slots"])
        if not any(
            norm_key(canonical_species_name(slot["name"])) in fam_nks
            for route in routes
            if int(route["split"]) <= badge and "Postgame" not in route["name"]
            for method in methods
            for slot in route.get(method, [])
        ):
            errors.append(
                f"[Law 8b Act I Mega Pairing] No pre-reward evolutionary family member for "
                f"{reward['item_name']} ({reward['species']}) at split <= {badge}"
            )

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
        ("super_rod_slots", "super_rod", ROD_WEIGHTS),
        ("rippling_rod_slots", "rippling_rod", ROD_WEIGHTS),
    )
    STARTER_LINES = frozenset({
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
    })
    # Paradox Pokemon stay strictly postgame.
    STARTER_AND_PARADOX_BAN = STARTER_LINES | frozenset({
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
                if norm_key(canonical_species_name(nm)) in LEGENDARY_WILD_BAN_NK:
                    errors.append(
                        f"[Law 9a Legendary Wild] BW2 overlay eid {eid} ({r['name']}) {key} contains legendary: {nm}"
                    )
            if len(by_sp) > 10:
                errors.append(f"BW2 overlay eid {eid} {key} exceeds 10 species ({len(by_sp)})")
            for nm, pct in by_sp.items():
                if pct < 5:
                    errors.append(f"BW2 overlay eid {eid} {key} {nm} below 5% floor ({pct}%)")
    if "Graveler" not in ov_species:
        errors.append("BW2 overlay must preserve Graveler on Twist Mountain (Standalone BW2 Dex protection)")

    # 7. Act III Johto Retabling (56 Option A Mainland-First main-story tables + 7 Postgame Johto tables)
    # Every enc_id below is anchored to its actual ROM a/0/1/2 zone header (never Vol. II's mislabeled names).
    jh_routes = jh.get("routes", [])
    jh_bosses = jh.get("boss_escalations", [])
    jh_by_id = {int(r["enc_id"]): r for r in jh_routes}
    ROM_JOHTO_ENC_ZONES: dict[int, tuple[int, str]] = {
        147: (1024, "Olivine"),
        148: (1027, "Route 29"),
        149: (1032, "Route 30"),
        150: (1033, "Route 31"),
        151: (1034, "Violet City"),
        152: (1036, "Route 32"),
        153: (1037, "Route 33"),
        154: (1039, "Route 34"),
        155: (1041, "Route 35"),
        156: (1042, "Route 36"),
        157: (1043, "Route 37"),
        158: (1044, "Ecruteak City"),
        159: (1045, "Route 38"),
        160: (1046, "Route 39"),
        161: (1048, "Route 46"),
        162: (1049, "Ruins of Alph"),
        163: (1050, "Route 42"),
        164: (1052, "Route 43"),
        165: (1053, "Lake of Rage"),
        166: (1054, "Route 44"),
        167: (1055, "Blackthorn City"),
        168: (1061, "Route 40"),
        169: (1079, "Cianwood"),
        170: (1080, "Route 41"),
        171: (1092, "Burned Tower"),
        172: (1093, "Burned Tower"),
        173: (1108, "Sprout Tower"),
        174: (1109, "Sprout Tower"),
        175: (1113, "Union Cave"),
        176: (1114, "Union Cave"),
        177: (1115, "Union Cave"),
        178: (1120, "Ilex Forest"),
        179: (1123, "Slowpoke Well"),
        180: (1124, "Slowpoke Well"),
        181: (1129, "National Park"),
        182: (1168, "Route 45"),
        183: (1178, "Route 27"),
        184: (1179, "Route 26"),
        185: (1182, "Dragon's Den"),
        186: (1184, "Cliff Edge Gate"),
        187: (1204, "Mt. Mortar"),
        197: (1218, "Tohjo Falls"),
        198: (1219, "Victory Road"),
        199: (1220, "Victory Road"),
        200: (1221, "Victory Road"),
        201: (1222, "Mt. Mortar"),
        202: (1223, "Mt. Mortar"),
        203: (1224, "Mt. Mortar"),
        204: (1225, "Dark Cave"),
        205: (1227, "Dark Cave"),
        206: (1228, "Route 48"),
        207: (1234, "Route 28"),
        208: (1238, "Ice Path"),
        209: (1239, "Ice Path"),
        210: (1240, "Ice Path"),
        211: (1241, "Ice Path"),
        212: (1246, "Route 47"),
        213: (1247, "Cliff Cave"),
        214: (1249, "Whirl Islands"),
        215: (1250, "Whirl Islands"),
        216: (1251, "Whirl Islands"),
        217: (1252, "Whirl Islands"),
        218: (1257, "Ruins of Alph"),
    }
    if len(jh_routes) != 63:
        errors.append(f"Expected 63 Act III/Postgame Johto retabled routes, got {len(jh_routes)}")
    if set(jh_by_id) != set(wild_laws.JOHTO_BANDS):
        errors.append(
            f"Johto overlay enc_ids mismatch: missing={sorted(set(wild_laws.JOHTO_BANDS) - set(jh_by_id))}, "
            f"extra={sorted(set(jh_by_id) - set(wild_laws.JOHTO_BANDS))}"
        )
    if set(ROM_JOHTO_ENC_ZONES) != set(wild_laws.JOHTO_BANDS):
        errors.append("ROM_JOHTO_ENC_ZONES keys drifted from wild_laws.JOHTO_BANDS")
    # If the built Vol. II ROM is available locally, verify ROM_JOHTO_ENC_ZONES directly against a/0/1/2.
    try:
        import struct as _struct
        import ndspy.narc as _narc
        import ndspy.rom as _rom
        from tools import workspace as _ws
        _v2_rom = _ws.unwritten_base_rom()
        if _v2_rom and _v2_rom.is_file():
            _zraw = _narc.NARC(_rom.NintendoDSRom.fromFile(str(_v2_rom)).getFileByName("a/0/1/2")).files[0]
            for _eid, (_zid, _expected_place) in ROM_JOHTO_ENC_ZONES.items():
                _actual_eid = _struct.unpack_from("<H", _zraw, _zid * 48 + 20)[0] & 0x1FFF
                if _actual_eid != _eid:
                    errors.append(
                        f"ROM a/0/1/2 drift: zone {_zid} ({_expected_place}) has enc_id={_actual_eid}, expected {_eid}"
                    )
    except Exception:
        pass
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
    jh_species_by_split: dict[int, set[str]] = {}
    for r in jh_routes:
        eid = int(r["enc_id"])
        is_pg = bool(r.get("postgame", False))
        split_num, band_lo, band_hi = wild_laws.JOHTO_BANDS.get(eid, (9, 5, 56))
        if is_pg != (split_num == 9):
            errors.append(
                f"Johto overlay enc_id {eid} ({r['name']}): postgame={is_pg} contradicts split={split_num}"
            )
        if eid in ROM_JOHTO_ENC_ZONES:
            _zid, _expected_place = ROM_JOHTO_ENC_ZONES[eid]
            if norm_key(_expected_place) not in norm_key(str(r["name"])):
                errors.append(
                    f"Johto overlay enc_id {eid} ({r['name']!r}) does not match ROM zone {_zid} ({_expected_place!r})"
                )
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
                if not is_pg:
                    # Surf unlocks after Morty (Split 1 -> usable from Split 2 onward)
                    eff_split = max(split_num, 2) if key in ("surf_slots", "rippling_surf_slots") else split_num
                    jh_species_by_split.setdefault(eff_split, set()).add(norm_key(canonical_species_name(nm)))
                by_sp[nm] = by_sp.get(nm, 0) + weights[int(s["slot"])]
                if not (band_lo <= int(s["min_lv"]) <= int(s["max_lv"]) <= band_hi):
                    errors.append(
                        f"Johto Option A Mainland-First route enc_id {eid} ({r['name']}) {key} slot {s['slot']} "
                        f"out of Lv {band_lo}-{band_hi} band ({s['min_lv']}-{s['max_lv']})"
                    )
                if not is_pg and (nm in STARTER_AND_PARADOX_BAN or norm_key(canonical_species_name(nm)) in LEGENDARY_WILD_BAN_NK):
                    errors.append(
                        f"Act III Johto main-story enc_id {eid} ({r['name']}) {key} contains banned starter/legendary/Paradox: {nm}"
                    )
            if len(by_sp) > 10:
                errors.append(f"Johto overlay enc_id {eid} {key} exceeds 10 species ({len(by_sp)})")
            for nm, pct in by_sp.items():
                if pct < 5:
                    errors.append(f"Johto overlay enc_id {eid} {key} {nm} below 5% floor ({pct}%)")
    for req_sp in ("Perrserker", "Cursola"):
        if req_sp not in jh_species:
            errors.append(f"Act III Johto overlay missing {req_sp}")

    # Law 8b (Act III): Every Act III Gym Mega Stone reward has an evolutionary family member catchable at split <= gym_order
    for reward in jh_rewards:
        unlock_split = int(reward["gym_order"])
        sp_nk = norm_key(canonical_species_name(str(reward["species"])))
        fam_nks = family_members_by_nk.get(sp_nk, {sp_nk})
        avail_by_split = set().union(*(jh_species_by_split.get(s, set()) for s in range(1, unlock_split + 1)))
        if not (fam_nks & avail_by_split):
            errors.append(
                f"[Law 8b Act III Mega Pairing] No pre-reward evolutionary family member for "
                f"{reward['item_name']} ({reward['species']}) at Johto split <= {unlock_split}"
            )

    act1_partners = {(int(r["bw1_badge_idx"]), norm_key(str(r["species"]))) for r in ms["bw1_boss_mega_rewards"]}
    act3_partners = {(int(r["gym_order"]), norm_key(str(r["species"]))) for r in jh_rewards}
    errors.extend(wild_laws.act_one(routes, expected_caps, act1["bw1_postgame_cap"], act1_partners))
    errors.extend(wild_laws.act_three(jh_routes, wild_laws.JOHTO_BANDS, expected_act3_caps,
                                      expected_postgame_caps["mt_silver_red"], act3_partners))
    kanto_enc_path = UNWRITTEN_DATA / "kanto_encounters.json"
    if kanto_enc_path.is_file():
        kanto_enc_doc = json.loads(kanto_enc_path.read_text(encoding="utf-8"))
        errors.extend(wild_laws.kanto(kanto_enc_doc.get("routes", [])))
    sinnoh_enc_path = UNWRITTEN_DATA / "sinnoh_encounters.json"
    sinnoh_tr_path = UNWRITTEN_DATA / "sinnoh_trainers.json"
    if sinnoh_enc_path.is_file():
        sinnoh_enc_doc = json.loads(sinnoh_enc_path.read_text(encoding="utf-8"))
        sinnoh_partners = {(int(r["sinnoh_badge_idx"]), norm_key(str(r["species"]))) for r in sinnoh_rewards}
        errors.extend(wild_laws.sinnoh(
            sinnoh_enc_doc.get("routes", []), [14, 22, 26, 32, 37, 41, 44, 50, 62], 78, sinnoh_partners
        ))
    if sinnoh_tr_path.is_file():
        sinnoh_tr_doc = json.loads(sinnoh_tr_path.read_text(encoding="utf-8"))
        sinnoh_by_tid = {
            int(b["id"]): b
            for sec in ("gym_leaders", "team_galactic", "league", "rematches")
            for b in sinnoh_tr_doc.get(sec, [])
        }
        for rew in sinnoh_rewards:
            sboss = sinnoh_by_tid.get(int(rew["trainer_id"]))
            if sboss is None:
                errors.append(f"[Law 8a] Sinnoh boss {rew['milestone']} ({rew['trainer_id']}) missing from sinnoh_trainers.json")
                continue
            for pkey in ("pokemon", "challenge_pokemon"):
                party = sboss.get(pkey)
                if not party:
                    continue
                if not any(
                    str(m.get("item", "")) == rew["item_name"]
                    and norm_key(str(m.get("species", ""))) == norm_key(rew["species"])
                    for m in party
                ):
                    errors.append(
                        f"[Law 8a] Sinnoh boss {sboss['name']} ({rew['trainer_id']}) {pkey} missing "
                        f"{rew['species']} @ {rew['item_name']}"
                    )
        for sboss in sinnoh_by_tid.values():
            _audit_trainer_roster_doctrine(
                f"Sinnoh {sboss['id']} ({sboss['name']})", sboss["pokemon"],
                is_boss=True, battle_format="Single", move_cats=move_cats, sp_abs=sp_abs,
                known_stones=all_known_stones, errors=errors,
            )
    starter_lines = {wild_laws.family_root(wild_laws.facts({"name": nm})["i"]) for nm in STARTER_LINES}
    errors.extend(wild_laws.starter_pacing(routes, starter_lines))
    on_teams = {m["species"] for team in milestone_teams.values() for m in team["pokemon"]}
    on_teams |= {m["species_name"] for boss in tr["boss_overrides"] for m in boss["roster"]}
    on_teams |= {s["species"] for g in json.loads((ROOT / "data/unwritten/base/hidden_grottos.json").read_text())["grottos"]
                 for tier in g["pokemon_tiers"] for s in tier}
    errors.extend(wild_laws.distribution(routes, ov_by_id | jh_by_id, LEGENDARY_WILD_BAN_NK, on_teams))

    act_two = campaign_trainers()
    errors.extend(team_laws.challenge(act_two))
    errors.extend(team_laws.pacing(act_two, [t["pokemon"] for t in kanto.values() if t["map"] not in kanto_region.GYMS], johto_extra.values()))
    errors.extend(team_laws.rescaled())
    errors.extend(team_laws.fair_sets(act_two | kanto | johto_extra, tr["boss_overrides"]))
    errors.extend(team_laws.briefings(cur["milestones"], tr["boss_overrides"], act_two))
    rebuilt = {g["id"]: g["pokemon"] for g in opt_a["gym_leaders"]}
    errors.extend(team_laws.spoken({tid: team["pokemon"] for tid, team in act_two.items()} | rebuilt))
    errors.extend(team_laws.kept_sources(ov_by_id))
    errors.extend(team_laws.counterplay(
        act_two, {g["id"]: g for g in opt_a["gym_leaders"]}, ov_by_id, jh_routes))
    parties = {("act_one", boss["bw1_trainer_id"]): boss["roster"] for boss in tr["boss_overrides"]}
    parties |= {("act_two", tid): team["pokemon"] for tid, team in act_two.items()}
    parties |= {("act_three", tid): party for tid, party in rebuilt.items()}
    policy = json.loads((UNWRITTEN_DATA / "progression_policy.json").read_text(encoding="utf-8"))
    errors.extend(team_laws.first_catches(
        team_laws.grass_by_act(routes, wild_laws.JOHTO_BANDS, jh_routes, ov_by_id), parties, policy))
    if sinnoh_enc_path.is_file() and sinnoh_tr_path.is_file() and "sinnoh" in policy:
        sn_routes = json.loads(sinnoh_enc_path.read_text(encoding="utf-8")).get("routes", [])
        sn_grass = [(int(r["split"]), r["name"], r["grass_slots"]) for r in sn_routes if r.get("grass_slots") and int(r["split"]) <= 8]
        sn_by_old = {int(g["old_id"]): g["pokemon"] for g in json.loads(sinnoh_tr_path.read_text(encoding="utf-8")).get("gym_leaders", [])}
        for win in policy["sinnoh"]:
            areas = {}
            for sp, area, slots in sorted(sn_grass, key=lambda t: t[:2]):
                if sp <= win["split"]:
                    areas.setdefault(area, slots)
            if len(areas) < win["min_areas"]:
                errors.append(f"[Law 20a Areas] sinnoh {win['boss']}: {len(areas)}, needs {win['min_areas']}")
            for old_tid in win["trainers"]:
                ace = sn_by_old[old_tid][-1]
                foe = {"name": ace["species"], "form": ace.get("form", 0)}
                chances, cov, after_loss = team_laws.odds(areas, foe, win["cap"])
                if len(chances) < 2:
                    errors.append(f"[Law 20b Second Source] sinnoh {win['boss']} tr_{old_tid}: only {[*chances]}")
                if cov < win["min_coverage_pct"]:
                    errors.append(f"[Law 21 Odds] sinnoh {win['boss']} tr_{old_tid}: coverage {cov:.1f}%, floor {win['min_coverage_pct']}%")
                if after_loss < win["min_after_loss_pct"]:
                    errors.append(f"[Law 21 Odds] sinnoh {win['boss']} tr_{old_tid}: after_loss {after_loss:.1f}%, floor {win['min_after_loss_pct']}%")

    # 8. 24 Shared BW1 <-> BW2 Unova Ecological Succession Routes
    v2_enc = json.loads((ROOT / "data" / "unwritten" / "base" / "encounters.json").read_text(encoding="utf-8"))
    if build_dex_manifest.refresh(dex_manifest) != dex_manifest:
        errors.append("trilogy_dex_manifest.json is out of date. Run tools/unwritten/build_dex_manifest.py")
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
        residents = [{"species": nm, "moves": []} for nm in row["bw1_species"] + row["bw2_species"]]
        if unknown := set(team_laws.strangers(row["succession_note"], residents)) - {"Kyurem"}:
            errors.append(f"Shared route {loc} note names {sorted(unknown)}, which live there in neither act")

    # 9 & 10. Species sources across the playable acts.
    east = {m["name"] for r in routes if r["bw1_encounter_id"] in (3, 4, 77, 78)
            for key in ("grass_slots", "dark_grass_slots", "rustling_slots") for m in r.get(key, [])}
    west = set()
    future = set()
    future_unova = set()
    METHOD_TO_OVERLAY_KEY = {mkey: key for key, mkey, _ in ALL_OVERLAY_METHODS}

    for loc in v2_enc["locations"]:
        eid = int(loc["enc_id"])
        if eid in wild_laws.W2_ONLY_ENC_IDS:
            continue
        is_johto_eid = (137 <= eid <= 144) or (147 <= eid <= 218)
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
                if not is_johto_eid:
                    future_unova.add(name)
                if eid in (128, 129) and m_key in ("grass", "dark_grass", "shimmering_grass"):
                    west.add(name)

    if not east or not west or east & west:
        errors.append(f"Opening grass pools must be distinct: {sorted(east & west)}")
    route_one = next((r for r in routes if r["bw1_encounter_id"] == 77), {})
    if "Buneary" not in {m["name"] for m in route_one.get("rustling_slots", [])} or {"Buneary", "Lopunny"} & future_unova:
        errors.append("Preserve the Route 1 Buneary family as an Act I Unova exclusive (excluded from Act II Unova)")
    if len(east - future - jh_species) < 20:
        errors.append("Keep at least 20 Act I wild exclusives in the eastern opening areas")
    if len(all_bw1_species - future - jh_species) < 80:
        errors.append("Act I needs at least 80 distinct wild exclusives")

    wild = {wild_laws.facts({'name': name, 'form': form})['i']
            for _, _, name, form in wild_laws.trilogy_slots(routes, ov_by_id | jh_by_id)}
    plan = placements.load()
    errors.extend(placements.audit(plan, dex_manifest, st, wild))
    guide = ROOT / 'web/src/lib'
    published = json.loads((guide / 'unwritten-data.json').read_text())
    if (json.loads((guide / 'unwritten-placements.json').read_text()) != placements.guide_index(plan)
            or published['summary']['trilogyObtainable'] != dex_manifest['trilogy_total_summary']['total_obtainable']
            or published['statics']['bw2Exclusives'] != [r['species'] for r in st['era_exclusive_statics']['bw2_exclusive']]):
        errors.append('Stale Unwritten guide encounter data. Run export_unwritten_guide_data.py')

    leg_g15 = dex_manifest.get("legendary_and_mythical_acts", {})
    exclusive = st["era_exclusive_statics"]
    first = {entry["species"]: entry["species_id"] for entry in exclusive["bw1_exclusive"]}
    expected_first = {row["species"]: row["species_id"] for row in st["linked_statics"]
                      if row["stage"] not in ("bw2_postgame", "suppressed_unwritten") and row["species"] not in ("Musharna", "Volcarona")}
    if first != expected_first or len(first) != len(exclusive["bw1_exclusive"]):
        errors.append("Act I legend ownership disagrees with the static encounter table")
    rosa = {row["species"]: row for row in exclusive["bw2_exclusive"]}
    battles = json.loads((ROOT / "data/unwritten/base/trades_gifts.json").read_text())["static_patches"]
    for row in st["linked_statics"]:
        if row["stage"] == "suppressed_unwritten":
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
        if act not in ("Act I", "Act II", "Act III", "Postgame", "Continue after true ending", "Sinnoh (reserved)") or (act == "Act I") != (name in first):
            errors.append(f"Ambiguous or inconsistent legendary encounter for {name}: {act}")
    if first.get("Reshiram") != 643 or leg_g15.get("Zekrom") != "Act II":
        errors.append("Reshiram belongs to N's Castle and Zekrom to Dragonspiral Tower")
    catalog = [n for key in ("non_legendary_families", "gen6_to_9_non_legendary_families")
               for family in dex_manifest[key] for n in family] + list(leg_g15) + dex_manifest["gen6_to_9_legendary_shrines"]
    if len(catalog) != 1025 or len(set(catalog)) != 1025:
        errors.append("Expected 1,025 unique species across the trilogy manifest")

    # 11. Story Scenes & World-Building SSOT Integrity (data/unwritten/story/)
    story_dir = UNWRITTEN_DATA / "story"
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
                f"continuity-check: only {cc['recorded_count']}/{cc['total_scenes']} timeline scenes recorded in data/unwritten/story/scenes/"
            )

    from tools.unwritten.gym_fields import FIELD_BY_SLUG, GYM_FIELDS, parse_c_gym_field_tables
    try:
        enum_to_slug = {f.enum_name: f.slug for f in GYM_FIELDS}
        _, gf_v3_c = parse_c_gym_field_tables()
        gf_v3_json: dict[int, str] = {}
        j_opt = json.loads((ROOT / "data" / "unwritten" / "johto_option_a_trainers.json").read_text(encoding="utf-8"))
        for b in j_opt.get("story_bosses", []):
            fe = b.get("field_effect")
            if fe is not None:
                if fe not in FIELD_BY_SLUG:
                    errors.append(f"gym-fields: Kanto boss {b['id']} unknown field_effect {fe!r}")
                else:
                    gf_v3_json[int(b["id"])] = fe
        bw1_doc = json.loads((ROOT / "data" / "unwritten" / "bw1_trainers.json").read_text(encoding="utf-8"))
        for b in bw1_doc.get("boss_overrides", []):
            fe = b.get("field_effect")
            if fe is not None:
                if fe not in FIELD_BY_SLUG:
                    errors.append(f"gym-fields: BW1 boss {b['bw1_trainer_id']} unknown field_effect {fe!r}")
                else:
                    gf_v3_json[1344 + int(b["bw1_trainer_id"])] = fe
        sinnoh_gf_path = ROOT / "data" / "unwritten" / "sinnoh_trainers.json"
        if sinnoh_gf_path.is_file():
            sn_doc = json.loads(sinnoh_gf_path.read_text(encoding="utf-8"))
            for sec in ("gym_leaders", "team_galactic", "league", "rematches"):
                for b in sn_doc.get(sec, []):
                    fr = b.get("field_rule")
                    if fr is not None:
                        slug = enum_to_slug.get(fr, fr)
                        if slug not in FIELD_BY_SLUG:
                            errors.append(f"gym-fields: Sinnoh boss {b['id']} unknown field_rule {fr!r}")
                        else:
                            gf_v3_json[int(b["id"])] = slug
        if gf_v3_c != gf_v3_json:
            errors.append(
                f"gym-fields: shared/gym_field_rules.h kUnwrittenGymFields ({len(gf_v3_c)}) != Unwritten JSON ({len(gf_v3_json)})"
            )
    except Exception as exc:
        errors.append(f"gym-fields: {exc}")

    return errors


def main() -> int:
    errs = validate_all()
    if errs:
        for e in errs:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1
    held = len(placements.reservations(placements.load()))
    print(f"[PASS] Unwritten trilogy: {1025 - held} species with sources, {held} reserved for Sinnoh")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
