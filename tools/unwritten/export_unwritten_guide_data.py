#!/usr/bin/env python3
"""Export compact Pokémon Unwritten Trilogy dataset for the Strategy Guide PWA (web/src/lib/unwritten-data.json).

Uses campaign specs, shared preparation windows and exported web data (100% ROM-free)
so the web companion stays bit-for-bit aligned with the compiled Unwritten Trilogy specs
and renders with full Vol. II sprite, type, stat, move, item, map, and pickup fidelity.
"""
from __future__ import annotations

import glob
import json
import sys
import unicodedata
from pathlib import Path
from urllib.parse import quote

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.guide.atlas_frame import atlas_frame  # noqa: E402
from tools.unwritten.planner_windows import WINDOWS  # noqa: E402
from tools.unwritten import placements, team_laws, wild_laws  # noqa: E402
from tools.unwritten.cameos import GUESTS  # noqa: E402
from tools.unwritten.unwritten_layout import UNWRITTEN_BW1_TRAINER_BASE  # noqa: E402
from tools.unwritten.base_lib import norm_key  # noqa: E402
from tools.unwritten.teams import JOHTO_LOCATIONS, act_one_teams, gym_partners, johto_extra_trainers, kanto_trainers  # noqa: E402
from tools.unwritten.trainer_profiles import (  # noqa: E402
    Member, PackedTeams, act_one_tier, act_three_tier, build_tr3d_trainer_block, decode_profiles,
)

UNWRITTEN_DATA = ROOT / "data" / "unwritten"
OUT_PATH = ROOT / "web" / "src" / "lib" / "unwritten-data.json"
TRAINERS_OUT_PATH = ROOT / "web" / "src" / "lib" / "unwritten-trainers.json"

GRASS_WEIGHTS = wild_laws.WEIGHTS['grass_slots']
WATER_WEIGHTS = wild_laws.WEIGHTS['surf_slots']
ROD_WEIGHTS = wild_laws.WEIGHTS['super_rod_slots']

# Index by the game's nature ID.
NATURES = ('Hardy', 'Lonely', 'Brave', 'Adamant', 'Naughty', 'Bold', 'Docile', 'Relaxed', 'Impish', 'Lax', 'Timid',
           'Hasty', 'Serious', 'Jolly', 'Naive', 'Modest', 'Mild', 'Quiet', 'Bashful', 'Rash', 'Calm', 'Gentle',
           'Sassy', 'Careful', 'Quirky')

METHOD_SPECS = (
    ("grass_slots", "Grass", GRASS_WEIGHTS),
    ("dark_grass_slots", "Dark Grass", GRASS_WEIGHTS),
    ("rustling_slots", "Rustling / Dust", GRASS_WEIGHTS),
    ("surf_slots", "Surf", WATER_WEIGHTS),
    ("rippling_surf_slots", "Rippling Surf", WATER_WEIGHTS),
    ("super_rod_slots", "Super Rod", ROD_WEIGHTS),
    ("rippling_rod_slots", "Rippling Rod", ROD_WEIGHTS),
)


def _league_hub(bosses: list[dict]) -> dict:
    # Map 137 has no exported warp records. Mark the four staircases, central lift and exit on the 386×423 atlas.
    names = {boss['id']: boss['name'] for boss in bosses}
    pins = []

    def exit_pin(arrow: str, label: str, x: int, y: int, target: str) -> None:
        px, py = round(100 * x / 386, 2), round(100 * y / 423, 2)
        pins.append(dict(k='warp', c=arrow, l=f'{arrow} {label}', x=px, ax=px, y=py, ay=py, th=target))

    for name, x, y in [('Shauntal', 44, 263), ('Grimsley', 82, 88), ('Caitlin', 305, 88), ('Marshal', 341, 263)]:
        boss = names['bw1_e4_' + name.lower()]
        exit_pin('↑', name, x, y, 'unwritten-boss-' + quote(boss, safe="!~*'()"))
    exit_pin('↓', "N's Castle", 193, 284, 'uw-lm-ns-castle')
    exit_pin('↓', 'Victory Road', 193, 386, 'unwritten-route-' + quote('BW1 Victory Road Summit'))
    return dict(items=[], hidden=[], trainers=[], pins=pins, layers=['137'], mapW=386, mapH=423)


def _map_frames(worlds: list[dict]) -> dict:
    keys = {str(key) for world in worlds for key in (world.get('layers') or [world.get('mapZid')]) if key}
    cached = {}
    if TRAINERS_OUT_PATH.is_file():
        cached = json.loads(TRAINERS_OUT_PATH.read_text(encoding='utf-8')).get('frames', {})
    frames = {}
    for key in sorted(keys | {'137'}):
        asset = f'bw1_map_{key}' if key.isdigit() else key
        img_path = ROOT / 'web/public/maps' / f'{asset}.webp'
        if img_path.is_file():
            with Image.open(img_path) as image:
                width, height = image.size
            classes, _ = atlas_frame(width, height)
            frames[key] = dict(width=width, height=height, classes=classes, asset=asset)
        elif key in cached:
            frames[key] = cached[key]
        else:
            raise FileNotFoundError(img_path)
    return frames


def _norm(text: str) -> str:
    text = (
        text.replace("\u2640", "f")
        .replace("\u246e", "f")
        .replace("\u2642", "m")
        .replace("\u246d", "m")
    )
    ascii_s = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return "".join(ch for ch in ascii_s.lower() if ch.isalnum())


def _clean_copy(text: str) -> str:
    return text.replace("\u2014", " - ").replace("\u2192", "->")


def _load_dex_lookup() -> tuple[dict[str, tuple[int, dict]], list[str]]:
    dex_paths = sorted(glob.glob(str(ROOT / "web/public/data/dex.*.json")))
    dex = json.loads(Path(dex_paths[0]).read_text(encoding="utf-8")) if dex_paths else wild_laws.snapshot("dex")
    meta_path = ROOT / "web/src/generated/meta.json"
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        types = list(meta["types"])
    else:
        from tools.unwritten.base_lib import TYPES
        types = list(TYPES)
    by_name: dict[str, tuple[int, dict]] = {}
    for idx, entry in enumerate(dex):
        for nm in (entry.get("n", ""), entry.get("rx", "")):
            if nm:
                k = _norm(nm)
                if k not in by_name:
                    by_name[k] = (idx, entry)
    return by_name, types


def _load_core_lookups() -> tuple[dict[str, tuple[str, list]], dict[str, str]]:
    core_paths = sorted(glob.glob(str(ROOT / "web/public/data/core.*.json")))
    core = json.loads(Path(core_paths[0]).read_text(encoding="utf-8")) if core_paths else wild_laws.snapshot("core")
    moves_by_name: dict[str, tuple[str, list]] = {}
    for mid, row in core["MOVES"].items():
        if row and row[0]:
            k = _norm(str(row[0]))
            if k not in moves_by_name:
                moves_by_name[k] = (str(mid), row)
    items_by_key: dict[str, str] = {}
    for ikey, row in core["ITEMS_DB"].items():
        if row and row[0]:
            items_by_key[ikey] = str(row[0])
            items_by_key[_norm(str(row[0]))] = ikey
    return moves_by_name, items_by_key


def _collapse_slots(slots: list[dict], weights: list[int], dex_by_name: dict[str, tuple[int, dict]]) -> list[dict]:
    agg: dict[str, dict] = {}
    # Shellos and a few other forms share one Pokédex entry, so an unlisted form keeps its species name.
    forms = {(entry["d"], entry.get("f", 0)): entry for _, entry in dex_by_name.values()}
    for s in slots:
        raw_nm = s["name"]
        hit = dex_by_name.get(_norm(raw_nm))
        nm = hit[1]["n"] if hit else raw_nm
        if (form := int(s.get("form", 0))) and (entry := forms.get((hit[1]["d"], form))):
            nm = entry["n"]
        w = weights[int(s["slot"])]
        mn = int(s["min_lv"])
        mx = int(s["max_lv"])
        if nm not in agg:
            agg[nm] = {"species": nm, "rate": w, "minLv": mn, "maxLv": mx}
        else:
            agg[nm]["rate"] += w
            agg[nm]["minLv"] = min(agg[nm]["minLv"], mn)
            agg[nm]["maxLv"] = max(agg[nm]["maxLv"], mx)
    return sorted(agg.values(), key=lambda x: (-x["rate"], x["species"]))


def export_guide_data(*, trainers_out_path: Path = TRAINERS_OUT_PATH) -> dict:
    lc = json.loads((UNWRITTEN_DATA / "level_curve.json").read_text(encoding="utf-8"))
    cur = json.loads((UNWRITTEN_DATA / "curriculum.json").read_text(encoding="utf-8"))
    ms = json.loads((UNWRITTEN_DATA / "mega_stones.json").read_text(encoding="utf-8"))
    st = json.loads((UNWRITTEN_DATA / "statics.json").read_text(encoding="utf-8"))
    enc = json.loads((UNWRITTEN_DATA / "bw1_encounters.json").read_text(encoding="utf-8"))
    ov = json.loads((UNWRITTEN_DATA / "bw2_trilogy_overlay.json").read_text(encoding="utf-8"))
    jh = json.loads((UNWRITTEN_DATA / "johto_trilogy_overlay.json").read_text(encoding="utf-8"))
    tr = json.loads((UNWRITTEN_DATA / "bw1_trainers.json").read_text(encoding="utf-8"))
    dex_manifest = json.loads((UNWRITTEN_DATA / "trilogy_dex_manifest.json").read_text(encoding="utf-8"))
    pickups_path = UNWRITTEN_DATA / "bw1_world_pickups.json"
    pickups_raw = json.loads(pickups_path.read_text(encoding="utf-8")) if pickups_path.is_file() else {}
    pickups_map = pickups_raw.get("areas", {})
    landmarks_raw = pickups_raw.get("landmarks", {})

    dex_by_name, type_names = _load_dex_lookup()
    moves_by_name, items_by_key = _load_core_lookups()

    # Collect compact species/move/item metadata tables for every referenced entity.
    species_meta: dict[str, dict] = {}
    move_meta: dict[str, dict] = {}

    def _register_species(raw_name: str) -> str:
        hit = dex_by_name.get(_norm(raw_name))
        if not hit:
            return raw_name
        personal_index, entry = hit
        canon = entry["n"]
        if canon not in species_meta:
            t_list = [type_names[int(ti)] for ti in entry.get("t", []) if int(ti) < len(type_names)]
            species_meta[canon] = {
                "i": int(entry["i"]),
                "d": int(entry["d"]),
                "pidx": personal_index,
                "abilities": list(dict.fromkeys(a for a in entry.get("ab", []) if a)),
                "s": str(entry["s"]),
                "t": t_list,
                "st": list(entry.get("st", [50, 50, 50, 50, 50, 50])[:6]),
            }
        return canon

    campaign = json.loads((ROOT / "research/snapshots/campaign_snapshot.json").read_text(encoding="utf-8"))
    planner_aliases = {}
    for gym in campaign["gyms"]:
        for answer in gym["answers"]:
            for name in (answer["species"], answer["recruit"]):
                base, _, form = name.partition(":")
                if form:
                    national = dex_by_name[_norm(base)][1]["d"]
                    entry = next(row for _, row in dex_by_name.values()
                                 if row["d"] == national and row.get("f") == int(form))
                    base = entry["n"]
                canonical = _register_species(base)
                if canonical not in species_meta:
                    raise ValueError(f"Missing planner species: {name}")
                if name != canonical:
                    planner_aliases[name] = canonical

    def _register_move(raw_move: str) -> str:
        hit = moves_by_name.get(_norm(raw_move))
        if not hit:
            return raw_move
        mid, row = hit
        canon = str(row[0])
        if canon not in move_meta:
            t_idx = int(row[1])
            cat_idx = int(row[2])
            cat_lbl = "STA" if cat_idx == 0 else ("PHY" if cat_idx == 1 else "SPC")
            move_meta[canon] = {
                "id": mid,
                "t": type_names[t_idx] if t_idx < len(type_names) else "Normal",
                "c": cat_lbl,
                "bp": int(row[3]) if str(row[3]).isdigit() else 0,
                **({"priority": int(row[9])} if row[9] else {}),
            }
        return canon

    def _item_key(raw_item: str) -> str:
        if not raw_item or raw_item == "None":
            return ""
        k = _norm(raw_item)
        if k in items_by_key:
            val = items_by_key[k]
            return val if val in items_by_key else k
        return k

    def _pickup(it: dict) -> dict:
        return {
            "name": it["name"],
            "label": it["label"],
            "qty": int(it["qty"]),
            "isTm": bool(it["isTm"]),
            "itemKey": _item_key(it["name"]),
            **({"npcGift": True} if it.get("npcGift") else {}),
        }

    # Group BW1 routes by area name and merge ALL methods across multi-table areas
    grouped: dict[str, dict] = {}
    for r in enc["routes"]:
        nm = _clean_copy(r["name"])
        if nm not in grouped:
            world = pickups_map.get(r["name"]) or pickups_map.get(nm) or {}
            if nm == "Driftveil Drawbridge (BW1)":
                world = landmarks_raw["uw-lm-driftveil-bridge"]
            grouped[nm] = {
                "name": nm,
                "split": int(r["split"]),
                "tableCount": 0,
                "mapZid": world.get("mapZid"),
                "trainerCount": int(world.get("trainerCount", 0)),
                "healers": [
                    {
                        "tid": int(h["tid"]),
                        "className": h["className"],
                        "name": h["name"],
                        "mons": int(h["mons"]),
                        "minLv": int(h["minLv"]),
                        "maxLv": int(h["maxLv"]),
                        "isDouble": bool(h["isDouble"]),
                        "isHealer": True,
                    }
                    for h in world.get("healers", [])
                ],
                "notableTrainers": [
                    {
                        "tid": int(t["tid"]),
                        "className": t["className"],
                        "name": t["name"],
                        "mons": int(t["mons"]),
                        "minLv": int(t["minLv"]),
                        "maxLv": int(t["maxLv"]),
                        "isDouble": bool(t["isDouble"]),
                        "isHealer": bool(t["isHealer"]),
                    }
                    for t in world.get("trainers", [])[:6]
                ],
                "items": [_pickup(it) for it in world.get("items", [])],
                "hidden": [
                    {
                        "name": h["name"],
                        "qty": int(h["qty"]),
                        "itemKey": _item_key(h["name"]),
                    }
                    for h in world.get("hidden", [])
                ],
                "methods": {},
            }
        grouped[nm]["tableCount"] += 1
        methods = grouped[nm]["methods"]
        for key, label, weights in METHOD_SPECS:
            if r.get(key) and label not in methods:
                collapsed = _collapse_slots(r[key], weights, dex_by_name)
                for row in collapsed:
                    row["species"] = _register_species(row["species"])
                methods[label] = collapsed
    bw1_routes = sorted(grouped.values(), key=lambda x: (x["split"], x["name"]))

    def overlay_entries(route: dict, key: str, weights: list[int] = GRASS_WEIGHTS) -> list[dict]:
        rows = _collapse_slots(route[key], weights, dex_by_name)
        for row in rows:
            row["species"] = _register_species(row["species"])
        return rows

    # Writing slots does not enable a disabled encounter method (e.g. Route 4 dark grass).
    base_tables = json.loads((ROOT / "data/unwritten/base/encounters.json").read_text(encoding="utf-8"))
    active_methods = {int(row["enc_id"]): row["methods"] for row in base_tables["locations"]}
    BW2_METHOD_MAP = (
        ("grass_slots", "grass", "Grass", GRASS_WEIGHTS),
        ("dark_grass_slots", "dark_grass", "Dark Grass", GRASS_WEIGHTS),
        ("rustling_slots", "shimmering_grass", "Shimmer", GRASS_WEIGHTS),
        ("surf_slots", "surf", "Surf", WATER_WEIGHTS),
        ("rippling_surf_slots", "rippling_surf", "Ripple Surf", WATER_WEIGHTS),
        ("super_rod_slots", "super_rod", "Super Rod", ROD_WEIGHTS),
        ("rippling_rod_slots", "rippling_rod", "Ripple Rod", ROD_WEIGHTS),
    )
    bw2_routes = [
        {
            "name": route["name"].split(" (")[0],
            "encId": int(route["bw2_encounter_id"]),
            "methods": {
                label: overlay_entries(route, key, weights)
                for key, base_key, label, weights in BW2_METHOD_MAP
                if route.get(key) and base_key in active_methods[route["bw2_encounter_id"]]
            },
        }
        for route in ov["routes"]
    ]
    johto_routes = [
        {
            "name": _clean_copy(route["name"]),
            "encId": int(route["enc_id"]),
            "methods": {
                label: overlay_entries(route, key, weights)
                for key, base_key, label, weights in BW2_METHOD_MAP
                if route.get(key) and base_key in active_methods[route["enc_id"]]
            },
            "split": wild_laws.JOHTO_BANDS[route["enc_id"]][0],
            **({"postgame": True} if route.get("postgame") else {}),
        }
        for route in jh["routes"]
    ]

    johto_leaders = {g["id"]: g for g in json.loads(
        (ROOT / "data/unwritten/johto_option_a_trainers.json").read_text(encoding="utf-8"))["gym_leaders"]}

    # Profile progress uses National Dex IDs across all active methods in each season.
    locations = {row["enc_id"]: row for row in base_tables["locations"]}
    zone_seasons = {}

    def national_dex_of(name: str) -> int:
        return int(dex_by_name[_norm(name)][1]["d"])

    for route in bw2_routes + johto_routes:
        eid = route["encId"]
        loc = locations[eid]
        methods = route["methods"] if "methods" in route else {"Grass": route["entries"]}
        label_to_base = {
            "Grass": "grass",
            "Dark Grass": "dark_grass",
            "Shimmer": "shimmering_grass",
            "Surf": "surf",
            "Ripple Surf": "rippling_surf",
            "Super Rod": "super_rod",
            "Ripple Rod": "rippling_rod",
        }
        replaced = {label_to_base.get(label, label.lower().replace(" ", "_")) for label in methods}
        species = {national_dex_of(row["species"]) for rows in methods.values() for row in rows}
        seasons = []
        for season in range(4):
            active = loc["methods"] | loc.get("season_methods", {}).get(str(season), {})
            retained = {
                national_dex_of(slot["species"]) for method, slots in active.items()
                if method not in replaced for slot in slots
            }
            seasons.append(sorted(species | retained))
        zone_seasons[eid] = seasons

    def member(name: str, level: int, moves: list[str], item: str, ability: str) -> Member:
        entry = dex_by_name[_norm(name)][1]
        hp, atk, defense, spa, spd, speed = entry["st"][:6]
        types = entry["t"]
        base = dict(hp=hp, atk=atk, spa=spa, spd=spd, spe=speed, type1=types[0], type2=types[-1])
        rows = [moves_by_name[_norm(move)][1] for move in moves]
        # The pack chooses training before Mega Evolution, so pass the base species and its ability.
        return Member(int(entry["i"]), level, base | {"def": defense},
                      [(norm_key(row[0]), int(row[1]), int(row[2]), int(row[3] or 0)) for row in rows],
                      norm_key(item) if item and item != "None" else "", norm_key(ability))

    def trainer_profiles(party: list[Member], tier: str) -> list[dict]:
        return decode_profiles(build_tr3d_trainer_block(party, tier), len(party))

    trainers_path = ROOT / "web/src/lib/unwritten-parties.json"
    trainers = json.loads(trainers_path.read_text(encoding="utf-8"))

    def reunion_profiles(tid: int) -> dict:
        team = [trainers[f"{tid}:{slot}"] for slot in range(6) if f"{tid}:{slot}" in trainers]
        indexed = {
            str(mon["i"]): {diff: [NATURES.index(nature), *ivs, *evs]
                            for diff, (nature, _, _, ivs, evs) in zip(("easy", "normal", "challenge"), mon["tr3"])}
            for mon in team
        }
        if not team or len(indexed) != len(team):
            raise ValueError(f"Missing or ambiguous reunion trainer slots for {tid}")
        return indexed

    johto_bosses = [
        {
            "tid": int(b["tid"]),
            "name": _clean_copy(b["name"]),
            "levelDelta": int(b["level_delta"]),
            "evTier": str(b["ev_tier"]),
            "stage": str(b.get("stage", "act3_story")),
            "training": reunion_profiles(int(b["tid"])),
        }
        for b in jh["boss_escalations"]
    ]

    oa_trainers = json.loads((UNWRITTEN_DATA / "johto_option_a_trainers.json").read_text(encoding="utf-8"))

    ACT3_MEGA_PAIRS = {
        ("Heracross", "Heracronite"): "Mega Heracross",
        ("Steelix", "Steelixite"): "Mega Steelix",
        ("Sableye", "Sablenite"): "Mega Sableye",
        ("Feraligatr", "Feraligite"): "Mega Feraligatr",
        ("Pidgeot", "Pidgeotite"): "Mega Pidgeot",
        ("Golisopod", "Golisopite"): "Mega Golisopod",
        ("Lopunny", "Lopunnite"): "Mega Lopunny",
        ("Abomasnow", "Abomasite"): "Mega Abomasnow",
        ("Houndoom", "Houndoominite"): "Mega Houndoom",
        ("Gyarados", "Gyaradosite"): "Mega Gyarados",
        ("Kangaskhan", "Kangaskhanite"): "Mega Kangaskhan",
        ("Alakazam", "Alakazite"): "Mega Alakazam",
        ("Gengar", "Gengarite G"): "Mega Gengar G",
        ("Lucario", "Lucarionite Z"): "Mega Lucario Z",
        ("Swampert", "Swampertite"): "Mega Swampert",
        ("Mawile", "Mawilite"): "Mega Mawile",
        ("Glalie", "Glalitite"): "Mega Glalie",
        ("Raichu", "Raichunite Y"): "Mega Raichu Y",
        ("Orbeetle", "Orbeetlite G"): "Mega Orbeetle G",
        ("Sandaconda", "Sandacondite G"): "Mega Sandaconda G",
        ("Blaziken", "Blazikenite"): "Mega Blaziken",
        ("Chimecho", "Chimechite"): "Mega Chimecho",
        ("Garchomp", "Garchompite Z"): "Mega Garchomp Z",
    }

    def _serialize_act3_team(raw_mons: list[dict], tier: str) -> list[dict]:
        mons_out = []
        members = []
        for p in raw_mons:
            base_sp = str(p["species"])
            it_name = str(p.get("item") or "")
            if it_name == "None":
                it_name = ""
            mega_name = ACT3_MEGA_PAIRS.get((base_sp, it_name))
            is_mega = mega_name is not None
            base_canon = _register_species(base_sp)
            sp = _register_species(mega_name) if mega_name else base_canon
            moves = [_register_move(mv) for mv in p.get("moves", [])]
            entry = dex_by_name.get(_norm(sp))
            abilities = entry[1].get("ab", []) if entry else []
            slot = 0 if is_mega else int(p.get("ability_slot", 1)) - 1
            fallback_ab = abilities[slot] if 0 <= slot < len(abilities) else ""
            ability = fallback_ab if is_mega else str(p.get("ability") or fallback_ab)
            lv = int(p["level"])
            base_ability = str(p.get("ability") or dex_by_name[_norm(base_canon)][1]["ab"][int(p.get("ability_slot", 1)) - 1])
            members.append(member(base_canon, lv, moves, it_name, base_ability))
            mons_out.append(
                {
                    "species": sp,
                    "level": lv,
                    "item": it_name,
                    "itemKey": _item_key(it_name),
                    "ability": ability,
                    "moves": moves,
                }
            )
        for mon, profile in zip(mons_out, trainer_profiles(members, tier), strict=True):
            mon["training"] = profile
        return mons_out

    act3_bosses = []
    for kind, group_key in (("gym", "gym_leaders"), ("rival", "rivals"), ("story", "story_bosses")):
        for entry in oa_trainers.get(group_key, []):
            tier = act_three_tier(entry)
            normal_mons = _serialize_act3_team(entry["pokemon"], tier)
            chal_raw = entry.get("challenge_pokemon")
            chal_mons = _serialize_act3_team(chal_raw, tier) if chal_raw else None
            chal_tid = int(entry["challenge_party_id"]) if entry.get("challenge_party_id") else None
            act3_bosses.append(
                {
                    "tid": int(entry["id"]),
                    **({"chalTid": chal_tid} if chal_tid else {}),
                    "kind": kind,
                    "gymOrder": int(entry.get("gym_order", 0)),
                    "cap": int(entry.get("cap", 0)),
                    "name": _clean_copy(str(entry["name"])),
                    "location": _clean_copy(str(entry.get("city") or entry.get("location") or "")),
                    "badge": str(entry.get("badge") or ""),
                    "mons": normal_mons,
                    **({"challengeMons": chal_mons} if chal_mons else {}),
                }
            )

    for sp in ("Grookey", "Fennekin", "Popplio"):
        _register_species(sp)

    tr_by_id = {int(b["bw1_trainer_id"]): b for b in tr["boss_overrides"]}
    stone_by_milestone = {r["milestone"]: r["item_name"] for r in ms["bw1_boss_mega_rewards"]}

    mega_pairs = {(r["species"], r["item_id"]) for r in ms["bw1_boss_mega_rewards"]}

    fair_rivals = set(json.loads((ROOT / "data/unwritten/bw1_trainers.json").read_text(encoding="utf-8"))
                      ["global_bw1_trainer_policy"]["fair_opening_rival_tids"])
    guests = act_one_teams()[1]

    def _serialize_roster(b: dict) -> dict:
        mons_out, members = [], []
        extra = b.get("challenge_addition")
        replaced = next((i for i, m in enumerate(b["roster"]) if extra and m["species_name"] == extra.get("replaces")), None)
        for p in [*b["roster"][:-1], extra, b["roster"][-1]] if extra else b["roster"]:
            base = _register_species(p["species_name"])
            mega = (base, p["item"]) in mega_pairs
            sp = _register_species("Mega " + base) if mega else base
            moves = [_register_move(mv) for mv in p["move_names"]]
            it_name = p["item_name"]
            entry = dex_by_name.get(_norm(sp))
            abilities = entry[1].get("ab", []) if entry else []
            slot = 0 if mega else int(p.get("ability_slot", 1)) - 1
            ability = abilities[slot] if 0 <= slot < len(abilities) else ""
            base_abilities = dex_by_name[_norm(base)][1]["ab"]
            members.append(member(base, int(p["level"]), moves, it_name, base_abilities[int(p.get("ability_slot", 1)) - 1]))
            mons_out.append(
                {
                    "species": sp,
                    "level": int(p["level"]),
                    "item": it_name,
                    "itemKey": _item_key(it_name),
                    "ability": ability if mega else p.get("ability_name") or ability or "",
                    "moves": moves,
                }
            )
        tier = act_one_tier(int(b["bw1_trainer_id"]), handcrafted=True, opening=int(b["bw1_trainer_id"]) in fair_rivals)
        if extra:
            # Challenge packs a second party, so Easy and Normal never see the new teammate.
            normal = trainer_profiles([*members[:-2], members[-1]], tier)
            profiles = [*normal[:-1], {}, normal[-1]]
            challenge = [i for i in range(len(members)) if i != replaced]
            for i, profile in zip(challenge, trainer_profiles([members[i] for i in challenge], tier), strict=True):
                profiles[i] = {**profile, **{k: v for k, v in profiles[i].items() if k != "challenge"}}
        else:
            profiles = trainer_profiles(members, tier)
        for mon, profile in zip(mons_out, profiles, strict=True):
            mon["training"] = profile
        addition = mons_out.pop(-2) if extra else None
        return {
            "tid": int(b["bw1_trainer_id"]),
            "trainerName": _clean_copy(b["name"]),
            "mons": mons_out,
            **({"challengeAddition": addition} if addition else {}),
            **({"challengeReplaces": replaced} if replaced is not None else {}),
        }

    bosses = []
    sources = {r["bw1_encounter_id"]: r for r in enc["routes"]}
    for m in cur["milestones"]:
        picks = []
        for answer in m["intended_solutions"]:
            route = sources[answer["enc_id"]]
            name = _register_species(answer["species"])
            level = min(s["min_lv"] for s in route["grass_slots"] if s["name"] == answer["species"])
            picks.append({
                "species": name, "ability": "",
                "location": f"{route['name'].replace(' (BW1)', '')} · Lv {level}",
                "moves": [_register_move(mv) for mv in answer["moves"]],
                "role": answer["role"],
            })
        rosters = []
        for tid in m["bw1_trainer_ids"]:
            b = tr_by_id.get(int(tid))
            if not b or not b.get("roster"):
                continue
            rosters.append(_serialize_roster(b))
        fe_slug = next((tr_by_id[int(tid)].get("field_effect") for tid in m["bw1_trainer_ids"] if int(tid) in tr_by_id and tr_by_id[int(tid)].get("field_effect")), None)
        fe_prefix = ""
        if fe_slug:
            from tools.unwritten.gym_fields import FIELD_BY_SLUG
            spec = FIELD_BY_SLUG.get(fe_slug)
            if spec:
                fe_prefix = f"Field Effect ({spec.name}): {spec.summary} "
        raw_lesson = _clean_copy(m["lesson"])
        bosses.append(
            {
                "id": m["id"],
                "name": _clean_copy(m["boss"]),
                "split": int(m["split"]),
                "cap": int(m["cap"]),
                "bw1Lesson": f"{fe_prefix}{raw_lesson}",
                "plan": {"title": m["title"], "tag": f"{len(picks)} PICKS",
                         "prep": f"Catch these partners in grass at the listed levels. Keep the moves shown as you train to Lv {m['cap']}.",
                         "gameplan": raw_lesson, "counters": picks},
                "bw2Contrast": _clean_copy(m["bw2_contrast"]),
                "megaAce": m.get("mega_ace"),
                "megaStone": stone_by_milestone.get(m["id"]),
                "rosters": rosters,
            }
        )

    def _serialize_world_trainer(t: dict) -> dict:
        party_out = []
        for pm in t.get("party", []):
            sp = _register_species(pm["species"])
            mvs = [_register_move(mv) for mv in pm.get("moves", [])]
            it_name = pm.get("item", "None")
            party_out.append(
                {
                    "species": sp,
                    "level": int(pm["level"]),
                    "item": it_name if it_name != "None" else "",
                    "itemKey": _item_key(it_name) if it_name != "None" else "",
                    "ability": pm.get("ability", ""),
                    "moves": mvs,
                }
            )
        tid = int(t["tid"])
        tier = "route_tough" if tid in guests else act_one_tier(tid, handcrafted=tid in tr_by_id, opening=tid in fair_rivals)
        members = [member(m["species"], m["level"], m["moves"], m["item"], m["ability"]) for m in party_out]
        for mon, profile in zip(party_out, trainer_profiles(members, tier), strict=True):
            mon["training"] = profile
        return {
            "tid": int(t["tid"]),
            "className": t["className"],
            "classId": t["classId"],
            "name": t["name"],
            "minLv": int(t["minLv"]),
            "maxLv": int(t["maxLv"]),
            "isDouble": bool(t.get("isDouble", False)),
            "isHealer": bool(t.get("isHealer", False)),
            "party": party_out,
        }

    extra_encounters_spec = [
        ("bw1_bianca_nuvema", "Bianca (Nuvema Town)", 0, 15, [59, 60, 61], "Bianca challenges you as soon as you open the gift box. You have only your starter for this fight."),
        ("bw1_cheren_nuvema", "Cheren (Nuvema Town)", 0, 15, [53, 54, 55], "Cheren heals your team after Bianca’s battle and challenges you before you go downstairs."),
        ("bw1_bianca_r2", "Bianca (Route 2)", 0, 15, [498, 499, 500], "Bianca catches up to you just before Striaton City. She leads with Lillipup and sends out her starter second."),
        ("bw1_cheren_school", "Cheren (Trainers’ School)", 0, 15, [287, 288, 289], "Find Cheren inside the Trainers’ School in Striaton. His starter now has an elemental attack and an Oran Berry."),
        ("bw1_cheren_r3", "Cheren (Route 3)", 1, 21, [56, 57, 58], "Heal after the Gym before heading west. Cheren stops you on Route 3 before the chase into Wellspring Cave."),
        ("bw1_n_accumula", "N (Accumula Town)", 0, 15, [64], "First ideological clash in Accumula Town plaza right after Ghetsis's Team Plasma speech."),
        ("bw1_n_nacrene", "N (Nacrene Museum Plaza)", 1, 21, [65], "Ambushes you outside Nacrene Museum before Lenora's Gym with an early Unova trio."),
        ("bw1_bianca_r4", "Bianca (Route 4)", 2, 25, [507, 508, 509], "Tests your post-Castelia team at the Route 4 gate before entering Desert Resort."),
        ("bw1_cheren_r4", "Cheren (Route 4)", 2, 25, [403, 404, 405], "Pushes your post-Burgh squad with a four-Pokemon team along Route 4's construction road."),
        ("bw1_n_nimbasa", "N (Nimbasa Ferris Wheel)", 3, 30, [89], "Reveals his crown as Team Plasma's King on the Ferris Wheel before Elesa's Gym."),
        ("bw1_cheren_r5", "Cheren (Route 5)", 4, 35, [90, 91, 92], "Challenges you west of Nimbasa before Elesa lowers Driftveil Drawbridge."),
        ("bw1_bianca_driftveil", "Bianca (Driftveil Gate)", 4, 35, [491, 492, 493], "Greets you on Route 6 outside Driftveil before the climb to Chargestone Cave."),
        ("bw1_n_chargestone", "N (Chargestone Cave)", 5, 40, [218], "Tests your team's resolve inside Chargestone Cave B2F with Steel and Electric pressure."),
        ("bw1_cheren_twist", "Cheren (Twist Mountain)", 6, 44, [539, 540, 541], "Meets you at Twist Mountain's entrance as your roster hits fully evolved power spikes."),
        ("bw1_bianca_r8", "Bianca (Route 8)", 7, 48, [494, 495, 496], "Challenges you in the Route 8 wetlands on the approach to Tubeline Bridge."),
        ("bw1_cheren_r10", "Cheren (Route 10)", 8, 55, [588, 589, 590], "Final rival duel along Route 10's Badge Gate road right before BW1 Victory Road."),
        ("bw1_post_bianca", "Bianca (Nuvema Lab Postgame)", 9, 75, [594, 595, 596], "Full six-Pokemon Cap 75 postgame rematch inside Professor Juniper's Nuvema Lab."),
        ("bw1_post_cheren", "Cheren (Victory Road Postgame)", 9, 75, [591, 592, 593], "Full six-Pokemon Cap 75 postgame rematch deep inside BW1 Victory Road."),
        ("bw1_post_e4_rematch", "BW1 Elite Four Rematches", 9, 75, [563, 564, 565, 566], "Upgraded six-Pokemon Lv 74 Elite Four rematches guarding Champion Alder's chamber."),
        ("bw1_post_alder", "Champion Alder (BW1 Postgame)", 9, 75, [407], "True BW1 Champion showdown at Cap 75 led by Volcarona, Escavalier, and Bouffalant."),
        ("bw1_post_cynthia", "Champion Cynthia (Undella Villa)", 9, 75, [567], "Undella Town villa superboss anchored by Spiritomb, Milotic, Lucario, and Garchomp."),
        ("bw1_post_morimoto", "Game Freak Morimoto (Castelia)", 9, 75, [542], "Daily Castelia Game Freak HQ superboss rematch tuned to Cap 75."),
    ]
    extra_bosses = []
    for eid, ename, esplit, ecap, tids, note in extra_encounters_spec:
        rosters = []
        for tid in tids:
            b = tr_by_id.get(int(tid))
            if b and b.get("roster"):
                rosters.append(_serialize_roster(b))
            else:
                trainer = _serialize_world_trainer(pickups_raw["openingRivals"][str(tid)])
                party = trainer["party"]
                ace = next(i for i, mon in enumerate(party) if mon["species"] in {"Snivy", "Tepig", "Oshawott"})
                rosters.append({"tid": tid, "trainerName": trainer["name"], "mons": party, "aceSlot": ace})
        if rosters:
            extra_bosses.append(
                {
                    "id": eid,
                    "name": ename,
                    "split": esplit,
                    "cap": ecap,
                    "note": note,
                    "rosters": rosters,
                }
            )

    succession = []
    for row in dex_manifest["shared_route_succession"]:
        anchors = [
            " -> ".join(_register_species(name) for name in _clean_copy(a).split(" -> "))
            for a in row["familiar_anchors"]
        ]
        migrated = [_register_species(s) for s in row["migrated_out"]]
        newcomers = [_register_species(s) for s in row["newcomers"]]
        succession.append(
            {
                "location": _clean_copy(row["location"]),
                "anchors": anchors,
                "migratedOut": migrated,
                "newcomers": newcomers,
                "note": _clean_copy(row["succession_note"]),
                "hasOverlay": bool(row["has_unwritten_overlay"]),
            }
        )

    suppressed_static_anchors: set[str] = set()
    linked_statics = []
    for s in st["linked_statics"]:
        if s.get("stage") == "suppressed_unwritten":
            suppressed_static_anchors.add("unwritten-static-" + quote(str(s["species"]), safe="!~*'()"))
            continue
        sp = _register_species(s["species"])
        linked_statics.append(
            {
                "species": sp,
                "speciesId": s["species_id"],
                "primaryEra": s["primary_era"],
                "stage": s["stage"],
                "location": _clean_copy(s["bw1_location"]),
                "level": int(s["bw1_level"]),
                "minBadges": int(s["min_badges"]),
                "requiresBw1Clear": bool(s["requires_bw1_clear"]),
                "note": _clean_copy(s["note"]),
            }
        )

    # Also pre-register common Act I counterpick species & moves used in editorial playbooks
    editorial_extra_species = [
        "Machop", "Wartortle", "Spheal",
        "Pansage", "Pansear", "Panpour", "Lillipup", "Herdier", "Stoutland", "Roggenrola", "Boldore", "Gigalith",
        "Timburr", "Gurdurr", "Conkeldurr", "Riolu", "Lucario", "Throh", "Sawk", "Tinkatink", "Tinkatuff", "Tinkaton",
        "Pidove", "Tranquill", "Unfezant", "Darumaka", "Darmanitan", "Sandile", "Krokorok", "Krookodile",
        "Drilbur", "Excadrill", "Zebstrika", "Blitzle", "Magnemite", "Magneton", "Magnezone", "Palpitoad", "Seismitoad",
        "Quagsire", "Clodsire", "Gastrodon", "Swadloon", "Leavanny", "Whirlipede", "Scolipede", "Lilligant", "Whimsicott",
        "Joltik", "Galvantula", "Ferroseed", "Ferrothorn", "Litwick", "Lampent", "Chandelure", "Mienfoo", "Mienshao",
        "Scraggy", "Scrafty", "Bisharp", "Pawniard", "Sneasel", "Weavile", "Mamoswine", "Piloswine", "Swinub",
        "Vanilluxe", "Cryogonal", "Beartic", "Haxorus", "Fraxure", "Axew", "Hydreigon", "Zweilous", "Garchomp", "Gabite",
        "Volcarona", "Larvesta", "Jellicent", "Frillish", "Cofagrigus", "Sigilyph", "Reuniclus", "Gothitelle",
        "Musharna", "Espeon", "Umbreon", "Sylveon", "Clefable", "Azumarill", "Gyarados", "Starmie", "Lapras",
        "Corviknight", "Skarmory", "Aegislash", "Doublade", "Mimikyu", "Hatterene", "Grimmsnarl", "Kingambit",
        "Archeops", "Carracosta", "Zoroark", "Eelektross", "Flygon", "Swampert", "Blaziken", "Venusaur", "Charizard", "Blastoise",
        "Croagunk", "Toxicroak", "Shroomish", "Breloom", "Growlithe", "Arcanine", "Houndoom", "Rotom", "Gligar", "Gliscor",
    ]
    for sp in editorial_extra_species:
        _register_species(sp)

    editorial_extra_moves = [
        "Karate Chop", "Shock Wave",
        "Low Kick", "Rock Smash", "Brick Break", "Close Combat", "Drain Punch", "Mach Punch", "High Jump Kick",
        "Bite", "Crunch", "Knock Off", "Sucker Punch", "Dark Pulse", "Night Slash", "Foul Play",
        "Flame Charge", "Fire Fang", "Flamethrower", "Flare Blitz", "Will-O-Wisp", "Incinerate",
        "Surf", "Scald", "Waterfall", "Aqua Jet", "Water Pulse", "Ice Beam", "Ice Punch", "Ice Shard", "Avalanche", "Freeze-Dry",
        "Thunderbolt", "Volt Switch", "Discharge", "Wild Charge", "Thunder Wave",
        "Earthquake", "Bulldoze", "Dig", "Earth Power", "Rock Slide", "Rock Tomb", "Stone Edge", "Stealth Rock",
        "Giga Drain", "Leaf Blade", "Energy Ball", "Leech Seed", "Spore", "Seed Bomb", "Razor Leaf",
        "Shadow Ball", "Shadow Claw", "Shadow Sneak", "Hex", "Moonblast", "Dazzling Gleam", "Play Rough", "Draining Kiss",
        "Dragon Claw", "Outrage", "Dragon Dance", "Flash Cannon", "Iron Head", "Bullet Punch",
        "Aerial Ace", "Acrobatics", "Air Slash", "Brave Bird", "Roost", "U-turn", "Bug Buzz", "X-Scissor",
        "Psychic", "Psyshock", "Calm Mind", "Swords Dance", "Bulk Up", "Quiver Dance", "Protect", "Taunt", "Encore", "Fake Out",
    ]
    for mv in editorial_extra_moves:
        _register_move(mv)

    # Serialize complete BW1 route & gym trainer parties into separate compact unwritten-trainers.json
    def _serialize_pins(raw_pins: list[dict]) -> list[dict]:
        out: list[dict] = []
        for p in raw_pins:
            if p.get("k") == "static" and str(p.get("th") or "") in suppressed_static_anchors:
                continue
            rec = {
                "k": p["k"],
                "c": p["c"],
                "x": float(p["x"]),
                "y": float(p["y"]),
                "ax": float(p.get("ax", p["x"])),
                "ay": float(p.get("ay", p["y"])),
                "l": p["l"],
            }
            for field in ("map", "targetMap", "iz"):
                if field in p:
                    rec[field] = p[field]
            if p.get("itemName"):
                rec["itemKey"] = _item_key(p["itemName"])
            if p.get("tid"):
                rec["tid"] = int(p["tid"])
            if p.get("th"):
                rec["th"] = str(p["th"])
            if p.get("w"):
                rec["w"] = float(p["w"])
            if p.get("h"):
                rec["h"] = float(p["h"])
            out.append(rec)
        return out

    route_trainers_by_area: dict[str, list[dict]] = {}
    area_pins_by_area: dict[str, dict] = {}
    for aname, world in pickups_map.items():
        clean_nm = _clean_copy(aname)
        trs = [_serialize_world_trainer(t) for t in world.get("trainers", [])]
        if trs:
            route_trainers_by_area[clean_nm] = trs
        pins_out = _serialize_pins(world.get("pins", []))
        if pins_out:
            area_pins_by_area[clean_nm] = {
                "w": int(world.get("mapW", 0)),
                "h": int(world.get("mapH", 0)),
                "pins": pins_out,
                "layers": world.get("layers", []),
            }

    landmark_world: dict[str, dict] = {}
    for lm_id, world in landmarks_raw.items():
        items_out = [_pickup(it) for it in world.get("items", [])]
        hidden_out = [
            {"name": h["name"], "qty": int(h["qty"]), "itemKey": _item_key(h["name"])}
            for h in world.get("hidden", [])
        ]
        trs_out = [_serialize_world_trainer(t) for t in world.get("trainers", [])]
        pins_out = _serialize_pins(world.get("pins", []))
        if items_out or hidden_out or trs_out or pins_out:
            landmark_world[lm_id] = {
                "items": items_out,
                "hidden": hidden_out,
                "trainers": trs_out,
                "pins": pins_out,
                "layers": world.get("layers", []),
                "mapW": int(world.get("mapW", 0)),
                "mapH": int(world.get("mapH", 0)),
            }

    # Pre-register gift/trade Pokemon species too
    for sp in ("Snivy", "Tepig", "Oshawott", "Cottonee", "Petilil", "Tirtouga", "Archen", "Minccino", "Basculin", "Emolga", "Magikarp", "Ditto", "Rotom", "Cinccino", "Munchlax"):
        _register_species(sp)

    landmark_world['uw-lm-league'] = _league_hub(bosses)
    maps_dir = ROOT / "web" / "public" / "maps"
    room_assets: dict[str, str] = {}
    for src in [*area_pins_by_area.values(), *landmark_world.values()]:
        for pin in src.get("pins", []):
            iz = pin.get("iz")
            if iz is None:
                continue
            key = str(iz)
            if key in room_assets:
                continue
            for cand in (f"bw1_room_{key}", f"bw1_map_{key}", key):
                if (maps_dir / f"{cand}.webp").is_file():
                    room_assets[key] = cand
                    break

    trainers_payload = {
        "frames": _map_frames([*pickups_map.values(), *landmarks_raw.values()]),
        "roomAssets": room_assets,
        "trainerBase": UNWRITTEN_BW1_TRAINER_BASE,
        "guestBase": min(GUESTS),
        "areas": route_trainers_by_area,
        "areaPins": area_pins_by_area,
        "landmarks": landmark_world,
    }
    trainers_out_path.parent.mkdir(parents=True, exist_ok=True)
    tr_text = json.dumps(trainers_payload, separators=(",", ":"), ensure_ascii=False)
    trainers_out_path.write_text(tr_text + "\n", encoding="utf-8")
    print(
        f"Wrote {trainers_out_path} ({len(tr_text) / 1024:.1f} KiB) - "
        f"{sum(len(v) for v in route_trainers_by_area.values())} route trainers, "
        f"{sum(len(v['pins']) for v in area_pins_by_area.values())} route map pins, "
        f"{sum(len(v['trainers']) for v in landmark_world.values())} gym/city trainers, "
        f"{sum(len(v['pins']) for v in landmark_world.values())} landmark pins"
    )

    act1_lc = lc["acts"]["act1_bw1_unova"]
    act2_lc = lc["acts"]["act2_bw2_unova"]
    act3_lc = lc["acts"]["act3_johto"]

    act1_caps = list(act1_lc["bw1_badge_caps"]) + [int(act1_lc["bw1_climax_cap"]), int(act1_lc["bw1_postgame_cap"])]
    act2_caps = [int(w["cap"]) for w in act2_lc["windows"]]
    act3_caps = [int(c) for c in act3_lc["stage_caps"]]

    g15 = dex_manifest["gen1_to_5_summary"]
    g69 = dex_manifest["gen6_to_9_summary"]
    tot = dex_manifest["trilogy_total_summary"]

    story_milestones = [
        {
            "id": "ancient_key_stone",
            "act": "Act I",
            "title": "Ancient Key Stone & Beedrillite",
            "when": "After Badge 3 (Burgh)",
            "detail": "Enter Desert Resort with 3 Badges during Hilbert's journey to uncover the Ancient Key Stone near Relic Castle and unlock Mega Evolution.",
        },
        {
            "id": "liberty_pass",
            "act": "Act I",
            "title": "Liberty Pass (Victini)",
            "when": "After Badge 3 (Burgh)",
            "detail": "Visit Castelia Liberty Pier after Burgh to claim the Liberty Pass and sail to Liberty Garden for Victini.",
        },
        {
            "id": "bw1_e4_climax",
            "act": "Act I",
            "title": "Unova League & N's Castle",
            "when": "Cap 55 -> Cap 58",
            "detail": "Clear all four Unova Elite Four chambers (Golurkite, Sharpedonite, Galladite, Audinite) to unlock Cap 58 for King N and Ghetsis (Tyranitarite).",
        },
        {
            "id": "bw1_postgame",
            "act": "Act I",
            "title": "N's Castle Finale & Timeskip",
            "when": "Cap 58",
            "detail": "Clearing King N and Ghetsis (Kingambit, Ursaluna, Mega Tyranitar) stores Hilbert's party and PC Boxes safely until you reunite later while keeping the Pokedex unwiped before continuing two years later.",
        },
        {
            "id": "act2_timeskip",
            "act": "Act II",
            "title": "Two Years Later & Unwiped Pokedex",
            "when": "Two Years Later",
            "detail": "Start fresh at Lv 5 as Rosa on Aspertia Overlook, where Bianca hands you Hilbert's tuned-up, corner-scratched Pokedex with all prior entries still intact and Memory Link active.",
        },
        {
            "id": "act3_reunion",
            "act": "Act III",
            "title": "Eastern Unova Prologue, Johto & Convergence",
            "when": "After Giant Chasm (Cap 57)",
            "detail": "Begin fresh at Lv 5 (Grookey, Fennekin, or Popplio) through the Eastern Unova Prologue (Cap 18: Pinwheel Forest, Hilbert's Mom in Nuvema Town, Castelia Pier) into Mainland-first Johto across 24 routes and 8 Gyms (Cap 24 -> 59), then the Ilex Siege, Ho-Oh and Kanto, where Hilbert joins for good (SELECT switching and his boxes), and Return #1/#2 into Postgame (Champion Iris Cap 67, Champion Alder Cap 75, Indigo Plateau Cap 86, and Red on Mt. Silver at Cap 95).",
        },
    ]

    act3_bosses_path = ROOT / "web/src/lib/unwritten-act3-bosses.json"
    act3_bosses_path.write_text(
        json.dumps(act3_bosses, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    sinnoh_tr = json.loads((UNWRITTEN_DATA / "sinnoh_trainers.json").read_text(encoding="utf-8"))
    sinnoh_bosses = []
    for kind, group_key in (("gym", "gym_leaders"), ("gym", "league"), ("story", "team_galactic")):
        for idx_s, entry in enumerate(sinnoh_tr.get(group_key, [])):
            tier = "postgame" if group_key == "league" or int(entry.get("cap", 0)) >= 58 else act_three_tier(entry)
            normal_mons = _serialize_act3_team(entry["pokemon"], tier)
            chal_raw = entry.get("challenge_pokemon")
            chal_mons = _serialize_act3_team(chal_raw, tier) if chal_raw else None
            gym_order = int(entry.get("gym_order", 0))
            if group_key == "league":
                gym_order = 9 + idx_s
            sinnoh_bosses.append(
                {
                    "tid": int(entry["id"]),
                    "kind": kind,
                    "gymOrder": gym_order,
                    "cap": int(entry.get("cap", 0)),
                    "name": _clean_copy(str(entry["name"])),
                    "location": _clean_copy(str(entry.get("location") or "")),
                    "badge": str(entry.get("badge") or ""),
                    "mons": normal_mons,
                    **({"challengeMons": chal_mons} if chal_mons else {}),
                }
            )
    sinnoh_bosses_path = ROOT / "web/src/lib/unwritten-sinnoh-bosses.json"
    sinnoh_bosses_path.write_text(
        json.dumps(sinnoh_bosses, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    def _index_regional_encounters(enc_data: dict, region_label: str) -> dict[str, list[dict]]:
        by_species: dict[str, dict[tuple[str, str], list[int]]] = {}

        def _add(sp_name: str, area: str, method: str, rate: int, lo: int, hi: int) -> None:
            key = _register_species(sp_name)
            bucket = by_species.setdefault(key, {})
            cur = bucket.get((area, method))
            if cur is None:
                bucket[(area, method)] = [rate, lo, hi]
            else:
                cur[0] += rate
                cur[1] = min(cur[1], lo)
                cur[2] = max(cur[2], hi)

        for route in enc_data.get("routes", []):
            area = _clean_copy(str(route.get("name", "")))
            if not area:
                continue
            for field, m_label, weights in METHOD_SPECS:
                slots = route.get(field) or []
                for idx_w, slot in enumerate(slots):
                    sp = slot.get("name") or slot.get("species")
                    if not sp or isinstance(sp, int):
                        continue
                    w = weights[idx_w] if idx_w < len(weights) else 10
                    _add(str(sp), area, m_label, int(w), int(slot.get("min_lv", route.get("min_lv", 1))), int(slot.get("max_lv", route.get("max_lv", 1))))

        raw_grottos = enc_data.get("grottos")
        if isinstance(raw_grottos, dict):
            for gid, g in raw_grottos.items():
                if isinstance(g, str):
                    _add(g, f"{region_label} Hidden Grotto", "Hidden Grotto", 20, 58, 62)
                elif isinstance(g, dict):
                    area = _clean_copy(str(g.get("area") or g.get("name") or f"{region_label} Grotto {gid}"))
                    lv = int(g.get("level", 58))
                    for sp in g.get("pokemon", g.get("species", [])):
                        nm = sp.get("name") if isinstance(sp, dict) else sp
                        if nm and isinstance(nm, str):
                            _add(nm, area, "Hidden Grotto", 20, lv, lv)
        elif isinstance(raw_grottos, list):
            for g in raw_grottos:
                area = _clean_copy(str(g.get("area") or g.get("name") or f"{region_label} Hidden Grotto"))
                lo = int(g.get("min_lv", g.get("level", 30)))
                hi = int(g.get("max_lv", lo))
                for sp in g.get("species", g.get("pokemon", [])):
                    nm = sp.get("name") if isinstance(sp, dict) else sp
                    if nm and isinstance(nm, str):
                        _add(nm, area, "Hidden Grotto", 20, lo, hi)

        for sp_key, label, lo, hi in (
            ("honey_trees", "Honey Trees", 10, 15),
            ("trophy_garden", "Trophy Garden", 18, 22),
            ("great_marsh_daily", "Great Marsh (Daily)", 26, 30),
        ):
            for item in enc_data.get(sp_key, []):
                nm = item.get("name") or item.get("species") if isinstance(item, dict) else item
                if nm and isinstance(nm, str):
                    _add(nm, label, label, int(item.get("rate", 10)) if isinstance(item, dict) else 10, lo, hi)

        out: dict[str, list[dict]] = {}
        for sp_name, pairs in sorted(by_species.items()):
            entries = [
                {"a": area, "m": method, "r": vals[0], "lo": vals[1], "hi": vals[2]}
                for (area, method), vals in sorted(pairs.items(), key=lambda kv: (-kv[1][0], kv[0][0], kv[0][1]))
            ]
            out[sp_name] = entries[:6]
        return out

    def _collapse_regional_methods(route: dict) -> list[list]:
        methods: list[list] = []
        for field, m_label, weights in METHOD_SPECS:
            slots = route.get(field) or []
            if not slots:
                continue
            agg: dict[str, dict] = {}
            for idx_w, slot in enumerate(slots):
                sp = slot.get("name") or slot.get("species")
                if not sp or isinstance(sp, int):
                    continue
                nm = _register_species(str(sp))
                w = int(weights[idx_w] if idx_w < len(weights) else 10)
                lo = int(slot.get("min_lv", route.get("min_lv", 1)))
                hi = int(slot.get("max_lv", route.get("max_lv", lo)))
                if nm not in agg:
                    agg[nm] = {"species": nm, "rate": w, "minLv": lo, "maxLv": hi}
                else:
                    agg[nm]["rate"] += w
                    agg[nm]["minLv"] = min(agg[nm]["minLv"], lo)
                    agg[nm]["maxLv"] = max(agg[nm]["maxLv"], hi)
            if agg:
                entries = sorted(agg.values(), key=lambda x: (-x["rate"], x["species"]))
                methods.append([m_label, entries])
        return methods

    kanto_enc = json.loads((UNWRITTEN_DATA / "kanto_encounters.json").read_text(encoding="utf-8"))
    sinnoh_enc = json.loads((UNWRITTEN_DATA / "sinnoh_encounters.json").read_text(encoding="utf-8"))
    kanto_tr_raw = json.loads((UNWRITTEN_DATA / "kanto_trainers.json").read_text(encoding="utf-8"))
    kanto_tr_by_map: dict[int, list[dict]] = {}
    kanto_tr_raw.extend(t for t in gym_partners() if "map" in t)
    for kt in kanto_tr_raw:
        mid = int(kt["map"])
        mons = []
        for pm in kt.get("pokemon", []):
            sp_nm = _register_species(str(pm["species"]))
            mons.append({"species": sp_nm, "level": int(pm["level"])})
        kanto_tr_by_map.setdefault(mid, []).append(
            {"tid": int(kt["id"]), "name": _clean_copy(str(kt["name"])), "mons": mons}
        )

    KANTO_CHAPTER_BY_MAP = {
        # K-01: Pallet, Pewter, Mt. Moon & Cerulean
        27: "v3-kanto-1", 9: "v3-kanto-1", 49: "v3-kanto-1", 10: "v3-kanto-1", 414: "v3-kanto-1",
        147: "v3-kanto-1", 11: "v3-kanto-1", 107: "v3-kanto-1", 448: "v3-kanto-1", 449: "v3-kanto-1",
        513: "v3-kanto-1", 12: "v3-kanto-1", 52: "v3-kanto-1", 28: "v3-kanto-1", 29: "v3-kanto-1",
        # K-02: Vermilion, Rock Tunnel & Celadon
        13: "v3-kanto-2", 14: "v3-kanto-2", 54: "v3-kanto-2", 106: "v3-kanto-2", 19: "v3-kanto-2",
        17: "v3-kanto-2", 18: "v3-kanto-2", 388: "v3-kanto-2", 108: "v3-kanto-2", 452: "v3-kanto-2",
        15: "v3-kanto-2", 16: "v3-kanto-2", 55: "v3-kanto-2",
        # K-03: Silence Bridge, Cycling Road, Fuchsia & Saffron
        20: "v3-kanto-3", 21: "v3-kanto-3", 22: "v3-kanto-3", 23: "v3-kanto-3", 24: "v3-kanto-3",
        422: "v3-kanto-3", 25: "v3-kanto-3", 26: "v3-kanto-3", 56: "v3-kanto-3", 109: "v3-kanto-3",
        # K-04: Seafoam, Cinnabar, Viridian & Cerulean Cave
        91: "v3-kanto-4", 92: "v3-kanto-4", 93: "v3-kanto-4", 620: "v3-kanto-4", 57: "v3-kanto-4",
        621: "v3-kanto-4", 146: "v3-kanto-4", 453: "v3-kanto-4", 454: "v3-kanto-4", 455: "v3-kanto-4",
        456: "v3-kanto-4", 50: "v3-kanto-4", 145: "v3-kanto-4", 450: "v3-kanto-4", 451: "v3-kanto-4",
    }
    SINNOH_CHAPTER_BY_AREA = {
        "Route 222": "v3-sinnoh-9",
        "Sunyshore City": "v3-sinnoh-9",
        "Route 223": "v3-sinnoh-9",
    }

    sinnoh_grotto_by_area: dict[str, list[str]] = {}
    for g in sinnoh_enc.get("grottos", []):
        area_nm = _clean_copy(str(g.get("area") or g.get("name") or ""))
        for sp in g.get("species", g.get("pokemon", [])):
            nm = sp.get("name") if isinstance(sp, dict) else sp
            if area_nm and nm and isinstance(nm, str):
                sinnoh_grotto_by_area.setdefault(area_nm, []).append(_register_species(nm))

    kanto_route_cards = []
    for r in kanto_enc.get("routes", []):
        mid = int(r["map_id"])
        nm = _clean_copy(str(r["name"]))
        kanto_route_cards.append(
            {
                "name": nm,
                "mapId": mid,
                "chapter": KANTO_CHAPTER_BY_MAP.get(mid, "v3-kanto-4"),
                "methods": _collapse_regional_methods(r),
                "trainers": kanto_tr_by_map.get(mid, []),
            }
        )

    sinnoh_route_cards = []
    for r in sinnoh_enc.get("routes", []):
        nm = _clean_copy(str(r["name"]))
        sp_idx = int(r.get("split", 0))
        ch_id = SINNOH_CHAPTER_BY_AREA.get(nm, f"v3-sinnoh-{min(10, sp_idx + 1)}")
        sinnoh_route_cards.append(
            {
                "name": nm,
                "chapter": ch_id,
                "methods": _collapse_regional_methods(r),
                "grottos": sinnoh_grotto_by_area.get(nm, []),
            }
        )

    regional_routes_payload = {
        "kanto": kanto_route_cards,
        "kantoGrottos": [
            {"id": str(gid), "species": _register_species(str(sp))}
            for gid, sp in kanto_enc.get("grottos", {}).items()
            if isinstance(sp, str)
        ],
        "sinnoh": sinnoh_route_cards,
        "sinnohSpecial": {
            "honeyTrees": [
                _register_species(str(x.get("name") if isinstance(x, dict) else x))
                for x in sinnoh_enc.get("honey_trees", [])
            ],
            "trophyGarden": [
                _register_species(str(x.get("name") if isinstance(x, dict) else x))
                for x in sinnoh_enc.get("trophy_garden", [])
            ],
            "greatMarshDaily": [
                _register_species(str(x.get("name") if isinstance(x, dict) else x))
                for x in sinnoh_enc.get("great_marsh_daily", [])
            ],
        },
    }
    regional_routes_path = ROOT / "web/src/lib/unwritten-regional-routes.json"
    regional_routes_path.write_text(
        json.dumps(regional_routes_payload, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    regional_encounters = {
        "kantoRouteCount": len(kanto_enc.get("routes", [])),
        "kantoGrottoCount": len(kanto_enc.get("grottos", {})),
        "sinnohRouteCount": len(sinnoh_enc.get("routes", [])),
        "sinnohGrottoCount": len(sinnoh_enc.get("grottos", [])),
        "kanto": _index_regional_encounters(kanto_enc, "Kanto"),
        "sinnoh": _index_regional_encounters(sinnoh_enc, "Sinnoh"),
    }
    regional_enc_path = ROOT / "web/src/lib/unwritten-regional-encounters.json"
    regional_enc_path.write_text(
        json.dumps(regional_encounters, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    return {
        "summary": {
            "bw1Tables": int(enc["total_tables"]),
            "bw1Areas": len(bw1_routes),
            "sharedRoutes": len(succession),
            "overlayRoutes": len(ov["routes"]),
            "johtoRoutes": len(johto_routes),
            "johtoBosses": len(johto_bosses),
            "bw1BossMilestones": len(bosses),
            "handcraftedRosters": len(tr["boss_overrides"]),
            "tr3dTrainers": int(tr["global_bw1_trainer_policy"]["tr3d_total_trainers"]) + len(kanto_trainers()) + len(johto_extra_trainers()),
            "bw1Starters": list(enc["bw1_starters"]),
            "gen1To5Obtainable": int(g15["total_obtainable"]),
            "gen1To5Total": int(g15["total_species"]),
            "gen6To9Obtainable": int(g69["total_obtainable"]),
            "gen6To9Total": int(g69["total_species"]),
            "bw1Gen6To9Wild": int(g69["bw1_direct_wild_count"]),
            "trilogyObtainable": int(tot["total_obtainable"]),
            "trilogyTotal": int(tot["total_species"]),
            "wildAndEvoObtainable": int(g15["wild_and_evo_obtainable"]) + int(g69["wild_and_evo_obtainable"]),
            "legendaryStatics": int(g15["legendary_and_mythical_statics"]) + int(g69["legendary_paradox_statics"]),
            "saveFormat": "2 MiB Native Flash (Full Multi-Act PC Storage, up to 1,206 BoxPkm)",
        },
        "speciesMeta": species_meta,
        "moveMeta": move_meta,
        "acts": [
            {
                "id": "act1",
                "title": "Act I - BW1 Unova (2 Years Earlier)",
                "protagonist": "Hilbert",
                "levelRange": "Lv 5 -> 58 (Postgame 75)",
                "caps": act1_caps,
                "highlight": "Full Unova campaign two years earlier with dynamic Reshiram/Zekrom branching, all 8 rebuilt Gyms, cross-gen boss rosters, Ancient Key Stone at Desert Resort, Liberty Pass at Castelia Pier, 112 encounter tables, and 56 handcrafted bosses and rivals.",
            },
            {
                "id": "act2",
                "title": "Act II - BW2 Unova (2 Years Later)",
                "protagonist": "Rosa",
                "levelRange": "Lv 5 -> 57 (Postgame Iris 67)",
                "caps": act2_caps,
                "highlight": "Hilbert's team and PC Boxes are kept safe for later while the Pokedex carries straight through unwiped; Rosa starts fresh across 24 shared Unova routes reshaped by 2-year ecological succession leading to Giant Chasm's mid-battle lockout.",
            },
            {
                "id": "act3",
                "title": "Act III - Eastern Unova Prologue, Johto & Convergence",
                "protagonist": "Rosa & Hilbert",
                "levelRange": "Lv 5 -> 62 (Postgame 67 -> 95)",
                "progressionOrder": str(act3_lc.get("progression_order", "mainland_first")),
                "starters": list(act3_lc.get("act3_starters", [])),
                "caps": act3_caps,
                "stages": [
                    {
                        "key": str(s["key"]),
                        "badges": int(s["badges"]),
                        "cap": int(s["cap"]),
                        "boss": _clean_copy(str(s["boss"])),
                    }
                    for s in act3_lc.get("stages", [])
                ],
                "postgameCaps": dict(act3_lc["postgame_caps"]),
                "highlight": "Eastern Unova Prologue (Lv 5 -> Cap 18: Bianca, Pinwheel Forest, Hilbert's Mom in Nuvema Town, Castelia Pier) into Mainland-first Johto across 24 routes and 8 Gyms (Morty 24 -> Chuck 29 -> Jasmine 34 -> Falkner 39 -> Bugsy 44 -> Whitney 49 -> Pryce 54 -> Clair 59), then the Ilex Siege, catching Ho-Oh, crossing to Kanto (Hilbert joins at the Power Plant with SELECT switching, his Act I team, Bag and Mega Stones), Silph Co., Return #1 (Rosa's Act II team comes back) and Return #2, and unlocking Postgame (Champion Iris Cap 67, Champion Alder Cap 75, Indigo Plateau Cap 86, and Red atop Mt. Silver at Cap 95).",
            },
        ],
        "milestones": story_milestones,
        "megaOrigin": {
            "location": "BW1 Desert Resort / Relic Castle (after Badge 3 Burgh)",
            "rewards": ["Key Stone", "Beedrillite"],
            "bossStones": [
                {"boss": r["milestone"], "stone": r["item_name"], "species": r["species"]}
                for r in ms["bw1_boss_mega_rewards"]
            ],
        },
        "bw1Routes": bw1_routes,
        "bw2Routes": bw2_routes,
        "zoneSeasons": zone_seasons,
        "plannerAliases": planner_aliases,
        "plannerSources": [
            {"gym": m["trainer_ids"]["Normal"], "species": a["species"], "encId": a["source_enc_id"],
             "location": locations[a["source_enc_id"]]["name"]}
            for m in json.loads((ROOT / "data/unwritten/base/curriculum.json").read_text())["milestones"]
            if m.get("category") == "gym" and m["trainer_ids"]["Normal"] not in johto_leaders
            for a in m["intended_solutions"]
        ],
        "plannerAreas": [
            {"encId": eid, "name": locations[eid]["name"].split(" (")[0], "gym": tid}
            for tid, sources in WINDOWS for eid in sources
            if eid in zone_seasons and tid not in johto_leaders
        ],
        "johtoAnswers": [
            {"gym": leader["name"], "cap": leader["cap"],
             "species": [_register_species(row["species"]) for row in _collapse_slots(
                 team_laws.johto_picks(leader, jh["routes"]), GRASS_WEIGHTS, dex_by_name)]}
            for leader in johto_leaders.values()
        ],
        "johtoRoutes": johto_routes,
        "johtoBosses": johto_bosses,
        "successionRoutes": succession,
        "bosses": bosses,
        "extraBosses": extra_bosses,
        "statics": {
            "linked": linked_statics,
            "bw1Exclusives": [x["species"] for x in st["era_exclusive_statics"]["bw1_exclusive"]],
            "bw2Exclusives": [x["species"] for x in st["era_exclusive_statics"]["bw2_exclusive"]],
            "johtoExclusives": [x["species"] for x in st["era_exclusive_statics"]["johto_exclusive"]],
        },
    }


def _sync_act3_parties_from_rom(*, check=False) -> int:
    """Sync Act III Eastern Unova & Johto rescaled trainers into web/src/lib/unwritten-parties.json."""
    import struct
    import ndspy.narc
    import ndspy.rom
    from tools.unwritten.base_lib import BB2Lookup, personal_index_for, read_personal
    from tools.unwritten.johto_trainers import apply_johto_option_a_trainers, load_johto_option_a_spec
    from tools.guide.campaign_facts import specialist_note
    from tools.unwritten.teams import campaign_trainers, compile_teams, encode_regional_trainer
    from tools.unwritten.kanto_region import OUTDOORS, LANDMARKS, GYMS, TRAINER_CLASSES
    from tools.workspace import search_roots

    rom_path = None
    for root in search_roots(ROOT):
        cand = root / "build/nds/unwritten_base.nds"
        if cand.is_file():
            rom_path = cand
            break
    if rom_path is None:
        if check:
            raise ValueError("Build Vol. II before checking the Act III teams")
        return 0

    NATURE_META = (
        ("Hardy", -1, -1), ("Lonely", 1, 2), ("Brave", 1, 5), ("Adamant", 1, 3), ("Naughty", 1, 4),
        ("Bold", 2, 1), ("Docile", -1, -1), ("Relaxed", 2, 5), ("Impish", 2, 3), ("Lax", 2, 4),
        ("Timid", 5, 1), ("Hasty", 5, 2), ("Serious", -1, -1), ("Jolly", 5, 3), ("Naive", 5, 4),
        ("Modest", 3, 1), ("Mild", 3, 2), ("Quiet", 3, 5), ("Bashful", -1, -1), ("Rash", 3, 4),
        ("Calm", 4, 1), ("Gentle", 4, 2), ("Sassy", 4, 5), ("Careful", 4, 3), ("Quirky", -1, -1),
    )

    def calc_stats(bases: list[int], lv: int, ivs: list[int], evs: list[int], pi: int, mi: int) -> list[int]:
        hp = 1 if bases[0] == 1 else ((2 * bases[0] + ivs[0] + evs[0] // 4) * lv) // 100 + lv + 10
        out = [hp]
        for idx in range(1, 6):
            val = ((2 * bases[idx] + ivs[idx] + evs[idx] // 4) * lv) // 100 + 5
            if idx == pi:
                val = (val * 110) // 100
            elif idx == mi:
                val = (val * 90) // 100
            out.append(val)
        return out

    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    lk = BB2Lookup(rom)
    n016 = ndspy.narc.NARC(rom.getFileByName("a/0/1/6"))
    headers, parties = compile_teams(rom)
    trd = list(headers.files)
    trp = list(parties.files)
    apply_johto_option_a_trainers(rom, trd, trp)

    tr3d = bytes(trp[-1]) if trp and bytes(trp[-1]).startswith(b"TR3D") else b""
    tr3d_count = struct.unpack_from("<H", tr3d, 6)[0] if len(tr3d) >= 16 else 0

    ACT3_MEGA_PAIRS = {
        ("Heracross", "Heracronite"),
        ("Steelix", "Steelixite"),
        ("Sableye", "Sablenite"),
        ("Feraligatr", "Feraligite"),
        ("Pidgeot", "Pidgeotite"),
        ("Golisopod", "Golisopite"),
        ("Lopunny", "Lopunnite"),
        ("Abomasnow", "Abomasite"),
        ("Houndoom", "Houndoominite"),
        ("Gyarados", "Gyaradosite"),
        ("Kangaskhan", "Kangaskhanite"),
    }

    spec = load_johto_option_a_spec()
    touched: set[int] = set()
    meta_fallback: dict[int, dict[str, str]] = {}
    reused: set[int] = set()
    for g in spec["gym_leaders"]:
        touched.add(int(g["id"]))
        meta_fallback[int(g["id"])] = {"tr": str(g["name"]), "md": "Normal", "f": "SINGLE"}
        if g.get("challenge_party_id"):
            ctid = int(g["challenge_party_id"])
            touched.add(ctid)
            meta_fallback[ctid] = {"tr": str(g["name"]), "md": "Challenge", "f": "SINGLE"}
    for r in spec["rivals"]:
        touched.add(int(r["id"]))
        meta_fallback[int(r["id"])] = {"tr": str(r["name"]), "md": "Normal", "f": "SINGLE"}
        if r.get("challenge_party_id"):
            ctid = int(r["challenge_party_id"])
            touched.add(ctid)
            meta_fallback[ctid] = {"tr": str(r["name"]), "md": "Challenge", "f": "SINGLE"}
    for s in spec.get("story_bosses", []):
        touched.add(int(s["id"]))
        meta_fallback[int(s["id"])] = {
            "tr": str(s["name"]), "md": "Normal", "f": str(s["battle_format"]).upper()}
        if s.get("reuses_retired_slot"):
            reused.add(int(s["id"]))
        if s.get("challenge_party_id"):
            ctid = int(s["challenge_party_id"])
            touched.add(ctid)
            meta_fallback[ctid] = {"tr": str(s["name"]), "md": "Challenge", "f": "SINGLE"}
    for z in spec["route_and_gym_zones"]:
        for tid in z["trainer_ids"]:
            touched.add(int(tid))

    # Route trainers name their rescaled Challenge party only in the compiled table.
    for tid in list(touched):
        offset = 16 + tid * 288 + 206
        if tid < tr3d_count and (alternate := struct.unpack_from("<H", tr3d, offset)[0]):
            touched.add(alternate)

    parties_path = ROOT / "web/src/lib/unwritten-parties.json"
    records = json.loads(parties_path.read_text(encoding="utf-8"))
    dex_files = [] if check else list((ROOT / "web/public/data").glob("dex.*.json"))
    dex = json.loads(dex_files[0].read_text(encoding="utf-8")) if dex_files else wild_laws.snapshot('dex')
    dex_by_i = {int(e["i"]): e for e in dex}
    dex_by_norm = {_norm(e["n"]): e for e in dex}

    packed = PackedTeams(lk, n016, ndspy.narc.NARC(rom.getFileByName("a/0/1/8")),
                         ndspy.narc.NARC(rom.getFileByName("a/0/2/1")))
    regional = {}
    places = OUTDOORS | LANDMARKS | {i: gym.place for i, gym in GYMS.items()}
    johto_places = {**JOHTO_LOCATIONS, 1076: "Olivine Gym"}
    for trainer in (*kanto_trainers(), *johto_extra_trainers(), *gym_partners()):
        tid = trainer["id"]
        place = johto_places[trainer["zone"]] if "zone" in trainer else places[trainer["map"]]
        header, party = encode_regional_trainer(trainer, lk, n016)
        profiles = build_tr3d_trainer_block(packed.party(header, party), "route_tough")
        regional[tid] = (header, party, profiles)
        name = TRAINER_CLASSES[trainer["trainer_class"]][1] + " " + trainer["name"]
        meta_fallback[tid] = {"tr": name, "md": "Normal", "f": "SINGLE", "loc": place}
        touched.add(tid)
        reused.add(tid)

    def decode_tr3_block(tid: int, slot: int) -> list:
        if tid not in regional and tid >= tr3d_count:
            return [["Hardy", -1, -1, [15] * 6, [0] * 6]] * 3
        block = regional[tid][2] if tid in regional else tr3d[16 + tid * 288 : 16 + (tid + 1) * 288]
        tiers = []
        for diff in range(3):
            row = block[diff * 96 + slot * 16 : diff * 96 + (slot + 1) * 16]
            if len(row) < 16:
                tiers.append(["Hardy", -1, -1, [15] * 6, [0] * 6])
                continue
            nat_id = row[1] if row[1] < 25 else 0
            nat_name, pi, mi = NATURE_META[nat_id]
            # TR3D orders stats HP, Atk, Def, Spe, SpA, SpD. The guide puts Speed last.
            ivs, evs = ([row[start + i] for i in (0, 1, 2, 4, 5, 3)] for start in (2, 8))
            tiers.append([nat_name, pi, mi, ivs, evs])
        return tiers

    updated = 0
    teams = campaign_trainers()
    for tid in sorted(touched):
        if tid not in regional and (tid >= len(trd) or len(trd[tid]) < 4):
            continue
        existing_meta = None
        if tid in reused:  # The exported rows still describe the trainer who had this ID before.
            for s in range(6):
                records.pop(f"{tid}:{s}", None)
        for s in range(6):
            if f"{tid}:{s}" in records:
                existing_meta = records[f"{tid}:{s}"]
                break
        if existing_meta is None:
            existing_meta = meta_fallback.get(tid)
        if existing_meta is None:
            continue

        d, p = regional[tid][:2] if tid in regional else (trd[tid], trp[tid])
        fmt, cnt = d[0], d[3]
        stride = {0: 8, 1: 16, 2: 10, 3: 18}.get(fmt)
        if stride is None or cnt == 0 or len(p) < cnt * stride:
            continue

        # Remove trimmed slots (e.g. early Prologue trainers capped from 5 -> 2 or 3 mons)
        for s in range(cnt, 6):
            records.pop(f"{tid}:{s}", None)

        for s in range(cnt):
            off = s * stride
            iv_b, ab_b, lv, sp_raw, fm_raw = struct.unpack_from("<BBHHH", p, off)
            sp = sp_raw & 0x7FF
            fm = fm_raw
            item_id = struct.unpack_from("<H", p, off + 8)[0] if (fmt & 2) else 0
            mv_off = off + (10 if (fmt & 2) else 8)
            moves = [m for m in struct.unpack_from("<4H", p, mv_off) if m > 0] if (fmt & 1) else []

            p_idx = personal_index_for(n016, sp, fm)
            pdata = read_personal(bytes(n016.files[p_idx]))
            ab_slot = (ab_b >> 4) & 0xF
            ab_id = pdata["ability1"]
            if ab_slot == 2 and pdata["ability2"]:
                ab_id = pdata["ability2"]
            elif ab_slot == 3 and pdata["ability_hidden"]:
                ab_id = pdata["ability_hidden"]
            ab_name = lk.ability_names[ab_id] if 0 < ab_id < len(lk.ability_names) else ""
            it_name = lk.item_names[item_id] if 0 < item_id < len(lk.item_names) else ""
            if it_name in ("None", "-----"):
                it_name = ""

            d_entry = dex_by_i.get(p_idx)
            base_name = d_entry["n"] if d_entry else (lk.species_names[sp] if sp < len(lk.species_names) else "")
            is_mega = (base_name, it_name) in ACT3_MEGA_PAIRS
            mega_entry = dex_by_norm.get(_norm("Mega " + base_name)) if is_mega else None

            base_stats = list(d_entry["st"])[:6] if d_entry else [
                pdata["hp"], pdata["atk"], pdata["def"], pdata["spa"], pdata["spd"], pdata["spe"]
            ]
            if mega_entry:
                display_i = int(mega_entry["i"])
                bases = list(mega_entry["st"])[:6]
                mega_abs = mega_entry.get("ab", [])
                if mega_abs:
                    ab_name = str(mega_abs[0])
            else:
                display_i = p_idx
                bases = base_stats
                is_mega = False

            tr3 = decode_tr3_block(tid, s)
            nat_name, pi, mi, ivs, evs = tr3[1]
            st = calc_stats(bases, lv, ivs, evs, pi, mi)

            key = f"{tid}:{s}"
            prev = records.get(key, existing_meta)
            row = {
                "i": display_i,
                "lv": lv,
                "g": ab_b & 0x3,
                "ab": ab_name,
                "it": it_name,
                "mvs": moves,
                "bs": bases,
                "st": st,
                "tr3": tr3,
                "mg": 1 if is_mega else 0,
                "nat": nat_name,
                "pi": pi,
                "mi": mi,
                "iv": ivs,
                "ev": evs,
                "sh": 0,
                "tid": tid,
                "tr": prev.get("tr", existing_meta.get("tr", "")),
                "md": prev.get("md", existing_meta.get("md", "")),
                "f": prev.get("f", existing_meta.get("f", "SINGLE")),
            }
            if is_mega:
                row["preMegaSpe"] = int(base_stats[5])
            row |= {key: prev[key] for key in ("dd", "tough", "lesson") if key in prev}
            if tid in regional and not s:
                row["regionalLocation"] = existing_meta["loc"]
            records[key] = row
        if lesson := teams.get(tid, {}).get("lesson"):
            user = records[f"{tid}:{lesson['slot']}"]
            records[f"{tid}:0"]["lesson"] = specialist_note(dex_by_i[user["i"]]["n"], lesson["mechanic"])
        updated += 1

    # A Challenge replacement can add members and change species, not just moves.
    for tid in range(tr3d_count):
        lead = records.get(f"{tid}:0")
        if not lead:
            continue
        lead.pop("challengeParty", None)
        alternate = struct.unpack_from("<H", tr3d, 16 + tid * 288 + 206)[0]
        if alternate:
            if f"{alternate}:0" not in records:
                raise ValueError(f"Missing Challenge party {alternate} for trainer {tid}")
            lead["challengeParty"] = alternate

    if check:
        if json.loads(json.dumps(records)) != json.loads(parties_path.read_text(encoding="utf-8")):
            raise ValueError("Act III guide teams differ from the compiled parties. Run export_unwritten_guide_data.py")
        return updated
    parties_path.write_text(json.dumps(records, separators=(",", ":")) + "\n", encoding="utf-8")
    return updated


def main() -> int:
    updated_tr = _sync_act3_parties_from_rom()
    if updated_tr:
        print(f"Synced {updated_tr} Act III trainers into web/src/lib/unwritten-parties.json")
    data = export_guide_data()
    OUT_PATH.with_name('unwritten-placements.json').write_text(
        json.dumps(placements.guide_index(placements.load()), indent=2, ensure_ascii=False) + "\n")
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    OUT_PATH.write_text(text + "\n", encoding="utf-8")
    print(
        f"Wrote {OUT_PATH} ({len(text) / 1024:.1f} KiB) - "
        f"{len(data['speciesMeta'])} speciesMeta, {len(data['moveMeta'])} moveMeta, "
        f"{data['summary']['bw1Areas']} BW1 areas, {len(data['bosses'])} main bosses, "
        f"{len(data['extraBosses'])} extra bosses"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
