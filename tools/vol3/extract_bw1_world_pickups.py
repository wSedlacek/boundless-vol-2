#!/usr/bin/env python3
"""Extract complete, authentic BW1 world data from the local Pokemon Black (USA, Europe)
ROM and Vol. 2 personal stats into tracked, ROM-free `data/vol3/bw1_world_pickups.json`:

- All 57 BW1 wild encounter areas (items, TMs, hidden items, ALL route trainers with full
  Vol. 3-scaled Pokemon parties, abilities, items, movesets, and exact projected map pins)
- All 8 BW1 Gyms and key cities/landmarks (ground items, hidden items, ALL Gym trainers
  with full Pokemon parties, and exact projected map pins)

CI and `export_vol3_guide_data.py` read ONLY the tracked JSON output so no ROM is ever
required during web builds or automated tests.
"""
from __future__ import annotations

import glob
import json
from collections import defaultdict
import re
import struct
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools" / "vol3") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools" / "vol3"))

import ndspy.narc  # noqa: E402
import ndspy.rom  # noqa: E402
import build_vol3_pak  # noqa: E402
from tools.vol3.teams import act_one_teams  # noqa: E402
from tools.vol3.trainer_profiles import personal_stats, upgrade_route_party  # noqa: E402
from guide_maps import FLOORS, SHARED, map_key  # noqa: E402
from research.scripts.ingest_nds_roms import decode_gen5_text  # noqa: E402

OUT_PATH = ROOT / "data" / "vol3" / "bw1_world_pickups.json"
BW1_BOUNDS_PATH = ROOT / "data" / "vol3" / "bw1_map_bounds.json"
ZONE_STRUCT = struct.Struct("<BBHHHHH4HHHHHHHHHiii")
BG_STRUCT = struct.Struct("<HHHH12s")
NPC_STRUCT = struct.Struct("<12HI8s")
WARP_STRUCT = struct.Struct("<HHBBH12s")

AREA_MAP_ZID: dict[str, str] = {
    "Route 1 (BW1)": "317",
    "Route 2 (BW1)": "319",
    "Striaton City (Waters)": "6",
    "Dreamyard (BW1)": "152",
    "Route 3 (BW1)": "321",
    "Wellspring Cave 1F (BW1)": "324",
    "Wellspring Cave B1F (BW1)": "325",
    "Pinwheel Forest Outer (BW1)": "154",
    "Pinwheel Forest Inner (BW1)": "155",
    "Route 4 (BW1 Construction Site)": "326",
    "Desert Resort Outer (BW1)": "157",
    "Desert Resort Inner (BW1)": "158",
    "Relic Castle Entrance (1F-B1F)": "160",
    "Relic Castle Upper Gallery": "161",
    "Route 16 (BW1 Nimbasa East)": "383",
    "Lostlorn Forest (BW1)": "385",
    "Route 5 (BW1 Nimbasa West)": "329",
    "Cold Storage (BW1 Exclusive)": "bw1_cold_storage",
    "Driftveil City (Harbor Waters)": "96",
    "Route 6 (BW1 Seasonal Corridor)": "331",
    "Chargestone Cave 1F (BW1)": "195",
    "Chargestone Cave B1F (BW1)": "196",
    "Chargestone Cave B2F (BW1)": "197",
    "Mistralton Cave (BW1 Cobalion Den)": "333",
    "Relic Castle Mid Halls (A)": "175",
    "Relic Castle Mid Halls (B)": "181",
    "Route 7 (BW1 Highland)": "337",
    "Celestial Tower 2F-3F (BW1)": "338",
    "Celestial Tower 4F-5F (BW1)": "339",
    "Twist Mountain Upper (BW1)": "199",
    "Twist Mountain Lower Mines (BW1)": "200",
    "Icirrus City (BW1 Wetlands)": "113",
    "Moor of Icirrus (BW1)": "346",
    "Route 8 (BW1 Marshland)": "345",
    "Dragonspiral Tower Exterior (BW1)": "206",
    "Dragonspiral Tower Interior (BW1)": "207",
    "Route 9 (BW1 Shopping Mall Highway)": "348",
    "Route 10 (BW1 Exclusive Badge Gate Road)": "635",
    "BW1 Victory Road Lower Caverns": "bw1_victory_road",
    "BW1 Victory Road Mid Terraces": "587",
    "BW1 Victory Road Upper Cliffs": "593",
    "BW1 Victory Road Summit": "594",
    "Route 11 (BW1 Postgame)": "365",
    "Village Bridge (BW1 Postgame)": "255",
    "Route 12 (BW1 Postgame)": "368",
    "Route 13 (BW1 Postgame)": "370",
    "Undella Town & Undella Bay Waters (BW1)": "412",
    "Route 14 (BW1 Postgame)": "374",
    "Abundant Shrine (BW1 Postgame)": "376",
    "Route 15 (BW1 Postgame)": "378",
    "Bridges & Route 17 Waters (BW1)": "423",
    "Route 18 & P2 Laboratory (BW1)": "387",
    "Giant Chasm Exterior & Caves (BW1)": "231",
    "Giant Chasm Crater & Kyurem Cave (BW1)": "232",
    "Relic Castle Deep Sanctum (North)": "178",
    "Relic Castle Deep Sanctum (Volcarona Vault)": "182",
    "Challenger's Cave (BW1 Exclusive)": "bw1_challengers_cave",
}

# These NPC interaction scripts trigger a trainer battle (opcode 0x85) through a
# bookcase, honey switch or roller coaster instead of a 3000-series sight line.
# (zone, NPC ID, interaction script) -> trainer ID
SCRIPTED_GYM_BATTLES = {
    (18, 2, 5): 87, (18, 0, 6): 88,
    (29, 7, 18): 199, (29, 8, 19): 200,
    (63, 4, 9): 67, (63, 0, 10): 69,
}

# Landmark ID -> (mapId, BW1 zone IDs to scan, expected Gym trainers)
LANDMARK_ZONES: dict[str, tuple[str, list[int], list[int]]] = {
    "v3-lm-nuvema": ("389", [389], []),
    "v3-lm-accumula": ("397", [397], []),
    "v3-lm-striaton-gym": ("bw1_striaton_gym", [7], [9, 10]),
    "v3-lm-nacrene": ("16", [16], []),
    "v3-lm-nacrene-gym": ("bw1_nacrene_gym", [18], [86, 87, 88]),
    "v3-lm-castelia-park": ("bw1_zone_30", [30], []),
    "v3-lm-castelia-gym": ("bw1_castelia_gym", [29], [196, 198, 199, 200]),
    "v3-lm-liberty-garden": ("bw1_liberty_garden", [235, 236, 237], []),
    "v3-lm-nimbasa": ("62", [62], []),
    "v3-lm-nimbasa-park": ("bw1_nimbasa_park", [64], []),
    "v3-lm-nimbasa-gym": ("bw1_nimbasa_gym", [63], [66, 67, 68, 69]),
    "v3-lm-cold-freezer": ("bw1_cold_storage_freezer", [192, 193], []),
    "v3-lm-driftveil-gym": ("bw1_driftveil_gym", [97], [95, 168, 201, 202, 203]),
    "v3-lm-mistralton": ("107", [107], []),
    "v3-lm-mistralton-gym": ("bw1_mistralton_gym", [108], [70, 71, 125, 127, 128]),
    "v3-lm-icirrus-gym": ("bw1_icirrus_gym", [114], [212, 213, 214, 215, 216, 217]),
    "v3-lm-opelucid": ("120", [120], []),
    "v3-lm-opelucid-gym": ("bw1_opelucid_gym", [121], [265, 266, 267, 270, 271, 272, 275]),
    "v3-lm-lacunosa": ("406", [406], []),
    "v3-lm-undella-bay": ("240", [240], []),
    "v3-lm-black-city": ("bw1_black_city", [0], []),
    "v3-lm-ns-castle": ("bw1_ns_castle", [264], []),
}


def _norm(text: str) -> str:
    ascii_s = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return "".join(ch for ch in ascii_s.lower() if ch.isalnum())


def parse_scr_offsets(blob: bytes) -> list[int]:
    offs: list[int] = []
    pos = 0
    while pos + 4 <= len(blob):
        v = struct.unpack_from("<I", blob, pos)[0]
        if (v & 0xFFFF) == 0xFD13:
            break
        offs.append(pos + 4 + v)
        pos += 4
    return offs


# Standard NPC gift call 0x0AF0 takes six consecutive SetVar arguments
# (item, quantity, flag and three dialogue indices), then the NPC ID.
_GIFT_CALL = re.compile(
    b"".join(re.escape(struct.pack("<HH", 0x2A, 0x8000 + i)) + b"(..)" for i in range(6))
    + struct.pack("<HHHH", 0xCC, 0x8006, 0x1C, 0xAF0), re.DOTALL
)


def npc_item_gifts(blob: bytes) -> dict[int, tuple[int, int]]:
    offsets = parse_scr_offsets(blob)
    bounds = sorted(set(offsets) | {len(blob)})
    end = dict(zip(bounds, bounds[1:]))
    gifts = {}
    for script, offset in enumerate(offsets, 1):
        matches = list(_GIFT_CALL.finditer(blob, offset, end.get(offset, offset)))
        if len(matches) == 1:
            item, qty = (int.from_bytes(value, "little") for value in matches[0].groups()[:2])
            if 0 < item < 0x4000 and 0 < qty < 1000:
                gifts[script] = item, qty
    return gifts


def build_map_projections(core: dict, bounds: dict) -> dict[str, dict]:
    projections = json.loads(BW1_BOUNDS_PATH.read_text(encoding="utf-8"))
    for key, (x, z, span_x, span_z, tilt) in bounds["maps"].items():
        meta = core["MAPS_META"].get(key)
        if meta:
            projections[key] = dict(w=meta["w"], h=meta["h"], wMinX=x, wMinZ=z, tilt=tilt,
                                    scale=meta["w"] / span_x, scaleZ=meta["h"] / span_z)
    return projections


def project_point(proj: dict | None, gx: float, gz: float, gy: float) -> tuple[float, float] | None:
    if not proj:
        return None
    wx = (gx + 0.5) * 16.0 - 256.0
    wz = (gz + 0.5) * 16.0 - 256.0
    scale = float(proj["scale"])
    tilt = float(proj.get("tilt", 0.30))
    sx = (wx - float(proj["wMinX"])) * scale - float(proj.get("cropX", 0))
    sy = (wz - float(proj["wMinZ"]) - tilt * gy) * proj.get("scaleZ", scale) - float(proj.get("cropY", 0))
    xp = sx * 100.0 / float(proj["w"])
    yp = sy * 100.0 / float(proj["h"])
    if -3.0 <= xp <= 103.0 and -3.0 <= yp <= 103.0:
        return (round(max(2.5, min(97.5, xp)), 2), round(max(3.0, min(97.0, yp)), 2))
    return None


def main() -> int:
    vol2 = ndspy.rom.NintendoDSRom.fromFile(str(build_vol3_pak.vol2_rom(local_3d_bgs=False)))
    stats = personal_stats(ndspy.narc.NARC(vol2.files[vol2.filenames.idOf("a/0/1/6")]).files)
    guest_classes = ndspy.narc.NARC(vol2.getFileByName("a/0/9/1")).files
    route_levels, guest_teams = act_one_teams()
    del vol2
    rom = ndspy.rom.NintendoDSRom.fromFile(str(build_vol3_pak.find_bw1_rom()))

    def load_narc(path: str) -> list[bytes]:
        return ndspy.narc.NARC(rom.files[rom.filenames.idOf(path)]).files

    sys_txt = load_narc("a/0/0/2")
    item_names = decode_gen5_text(bytes(sys_txt[54]))
    species_names = decode_gen5_text(bytes(sys_txt[70]))
    tr_names = decode_gen5_text(bytes(sys_txt[190]))
    tr_classes = decode_gen5_text(bytes(sys_txt[191]))
    move_names = decode_gen5_text(bytes(sys_txt[203]))

    core_path = sorted(glob.glob(str(ROOT / "web/public/data/core.*.json")))[0]
    core = json.loads(Path(core_path).read_text(encoding="utf-8"))
    dex_path = sorted(glob.glob(str(ROOT / "web/public/data/dex.*.json")))[0]
    dex_list = json.loads(Path(dex_path).read_text(encoding="utf-8"))
    moves_db = core["MOVES"]

    bounds = json.loads((ROOT / "web/public/extras/map_bounds.json").read_text(encoding="utf-8"))
    projections = build_map_projections(core, bounds)
    # A physical zone may have several cropped atlas images. Ignore postgame overlay copies.
    splits = {key: [key, *[m for m in parts if m.startswith(key) and m != key]]
              for key, parts in bounds["byZone"].items() if len(parts) > 1}
    split_parent = {part: key for key, parts in splits.items() for part in parts[1:]}

    def locate(layer, *pos):
        for candidate in splits.get(layer, [layer]):
            point = project_point(projections.get(candidate), *pos)
            if point:
                return candidate, point
        return layer, None

    print(f"Calibrated {len(projections)} map projections (BW1-exclusive + shared Vol. II)")

    dex_by_norm: dict[str, dict] = {}
    for entry in dex_list:
        for nm in (entry.get("n", ""), entry.get("rx", "")):
            if nm:
                k = _norm(nm)
                if k not in dex_by_norm:
                    dex_by_norm[k] = entry

    tm_label_map: dict[str, str] = {}
    for entry in core.get("TM_STD", []):
        if isinstance(entry, list) and len(entry) >= 2:
            code = str(entry[0])
            mv_id = str(entry[1])
            mv_name = moves_db.get(mv_id, [""])[0]
            if mv_name:
                tm_label_map[code] = f"{code} {mv_name}"
    tm_label_map.update(
        {
            "HM01": "HM01 Cut",
            "HM02": "HM02 Fly",
            "HM03": "HM03 Surf",
            "HM04": "HM04 Strength",
            "HM05": "HM05 Waterfall",
            "HM06": "HM06 Dive",
        }
    )

    tr_policy = json.loads((ROOT / "data/vol3/bw1_trainers.json").read_text(encoding="utf-8"))
    policy = tr_policy["global_bw1_trainer_policy"]
    fair_rivals = {int(t) for t in policy.get("fair_opening_rival_tids", [])}
    boss_override_tids = {int(b["bw1_trainer_id"]) for b in tr_policy["boss_overrides"]}

    scrs = load_narc("a/0/5/7")
    ents = load_narc("a/1/2/5")
    zd = load_narc("a/0/1/2")[0]
    build_vol3_pak.place_guests(ents, zd, ZONE_STRUCT)
    trd_files = load_narc("a/0/9/2")
    trp_files = load_narc("a/0/9/3")

    b864 = scrs[864]
    item_balls: dict[int, tuple[int, int]] = {}
    for idx, st in enumerate(parse_scr_offsets(b864)):
        if st + 14 <= len(b864) and b864[st : st + 6] == b"\x2e\x00\x28\x00\x0c\x80":
            it_id = struct.unpack_from("<H", b864, st + 6)[0]
            qty = struct.unpack_from("<H", b864, st + 12)[0]
            item_balls[7000 + idx] = (it_id, qty)

    b865 = scrs[865]
    hidden_items: dict[int, tuple[int, int]] = {}
    for idx, st in enumerate(parse_scr_offsets(b865)):
        if st + 14 <= len(b865) and b865[st : st + 6] == b"\x2e\x00\x2a\x00\x00\x80":
            it_id = struct.unpack_from("<H", b865, st + 6)[0]
            qty = struct.unpack_from("<H", b865, st + 12)[0]
            hidden_items[8000 + idx] = (it_id, qty)

    def default_moves_at_level(dex_entry: dict | None, lv: int) -> list[str]:
        if not dex_entry:
            return []
        learned: list[str] = []
        for row in dex_entry.get("ls", []):
            if int(row[0]) <= lv:
                mid = str(row[1])
                mn = moves_db.get(mid, [""])[0]
                if mn and mn not in learned:
                    learned.append(mn)
        return learned[-4:]

    def build_trainer_record(tid: int, force_double: bool = False, pos_xyz: tuple[float, float, float] | None = None) -> dict | None:
        if tid in build_vol3_pak.GUESTS:
            guest = build_vol3_pak.GUESTS[tid]
            title = 'Pokémon Trainer' if guest.name == 'Tierno' else 'Leader'
            party = guest_teams[tid]
            levels = [mon['level'] for mon in party]
            return dict(tid=tid, className=title, classId=guest_classes[guest.source][1],
                        name=guest.name, mons=len(levels), minLv=min(levels), maxLv=max(levels),
                        isDouble=False, isHealer=False, party=party, _pos=pos_xyz)
        if tid <= 0 or tid >= len(trd_files) or tid >= len(trp_files) or tid in boss_override_tids:
            return None
        td = trd_files[tid]
        tp = trp_files[tid]
        if len(td) < 4:
            return None
        td, tp, _ = upgrade_route_party(td, tp, stats, policy, ace_level=route_levels.get(tid),
                                     fair=tid in fair_rivals)
        fmt, tcls, btype, num_mons = td[0], td[1], td[2], td[3]
        if num_mons == 0 or num_mons > 6:
            return None
        stride = {0: 8, 1: 16, 2: 10, 3: 18}.get(fmt, 8)
        cls_nm = (
            tr_classes[tcls]
            .replace("\u2486\u2487", "Pokemon")
            .replace("\u246c\u246d", "Pokemon")
            .replace("\u246d", "♂")
            .replace("\u246e", "♀")
            .strip()
            if tcls < len(tr_classes)
            else "Trainer"
        )
        nm = tr_names[tid].strip() if tid < len(tr_names) else ""
        if not nm or nm == "-":
            nm = f"#{tid}"
        is_healer = cls_nm in ("Doctor", "Nurse")

        party: list[dict] = []
        for i in range(num_mons):
            base = i * stride
            if base + 8 > len(tp):
                break
            _dv, lv, sp_id, _form = struct.unpack_from("<HHHH", tp, base)
            if sp_id <= 0 or sp_id >= len(species_names):
                continue
            raw_sp = species_names[sp_id]
            d_entry = dex_by_norm.get(_norm(raw_sp))
            canon_sp = d_entry["n"] if d_entry else raw_sp

            item_nm = "None"
            explicit_moves: list[str] = []
            if fmt == 1 and base + 16 <= len(tp):
                mids = struct.unpack_from("<4H", tp, base + 8)
                explicit_moves = [move_names[m] for m in mids if 0 < m < len(move_names)]
            elif fmt == 2 and base + 10 <= len(tp):
                it_id = struct.unpack_from("<H", tp, base + 8)[0]
                if 0 < it_id < len(item_names):
                    item_nm = item_names[it_id]
            elif fmt == 3 and base + 18 <= len(tp):
                it_id = struct.unpack_from("<H", tp, base + 8)[0]
                if 0 < it_id < len(item_names):
                    item_nm = item_names[it_id]
                mids = struct.unpack_from("<4H", tp, base + 10)
                explicit_moves = [move_names[m] for m in mids if 0 < m < len(move_names)]

            moves = explicit_moves if explicit_moves else default_moves_at_level(d_entry, lv)
            ab = (d_entry.get("ab", [""])[0] if d_entry else "") or ""
            party.append(
                {
                    "species": canon_sp,
                    "level": lv,
                    "item": item_nm,
                    "ability": ab,
                    "moves": moves[:4],
                }
            )

        if not party:
            return None
        lvs = [m["level"] for m in party]
        rec_out = {
            "tid": tid,
            "className": cls_nm,
            "classId": tcls,
            "name": nm,
            "mons": len(party),
            "minLv": min(lvs),
            "maxLv": max(lvs),
            "isDouble": force_double or btype == 1,
            "isHealer": is_healer,
            "party": party,
        }
        if pos_xyz is not None:
            rec_out["_pos"] = pos_xyz
        return rec_out

    def scan_zone_entities(zi: int, rec: dict) -> None:
        f = ZONE_STRUCT.unpack_from(zd, zi * 48)
        ent_id = f[12]
        if ent_id >= len(ents):
            return
        ed = ents[ent_id]
        if len(ed) < 8:
            return
        gifts = npc_item_gifts(scrs[f[4]])
        n_bg, n_npc = ed[4], ed[5]
        off = 8
        for _ in range(n_bg):
            if off + 20 > len(ed):
                break
            scr, cond, _d, is_r, u = BG_STRUCT.unpack_from(ed, off)
            off += 20
            pos_xyz = None
            if not is_r:
                gx, gz, gy = struct.unpack_from("<iii", u)
                pos_xyz = (float(gx), float(gz), float(gy))
            if scr in hidden_items:
                it_id, qty = hidden_items[scr]
                nm = item_names[it_id] if it_id < len(item_names) else f"Item#{it_id}"
                rec["hidden"].append({"name": nm, "qty": qty, "_pos": pos_xyz})
        for _ in range(n_npc):
            if off + 36 > len(ed):
                break
            _uid, _obj, _mv, _ev, _fl, scr, _dr, _p0, _p1, _p2, _w, _h, is_r, u = NPC_STRUCT.unpack_from(ed, off)
            off += 36
            pos_xyz = None
            if not is_r:
                gx, gz, gy_fx = struct.unpack_from("<HHi", u)
                pos_xyz = (float(gx), float(gz), gy_fx / 4096.0)
            if scr in item_balls or scr in gifts:
                it_id, qty = gifts[scr] if scr in gifts else item_balls[scr]
                nm = item_names[it_id] if it_id < len(item_names) else f"Item#{it_id}"
                label = tm_label_map.get(nm, nm)
                rec["items"].append(
                    {"name": nm, "label": label, "qty": qty, "isTm": nm.startswith(("TM", "HM")), "_pos": pos_xyz,
                     **({"npcGift": True} if scr in gifts else {})}
                )
                continue
            tid = SCRIPTED_GYM_BATTLES.get((zi, _uid, scr))
            double = 5000 <= scr < 5700
            if tid is not None:
                if struct.pack("<HH", 0x85, tid) not in scrs[f[4]]:
                    raise ValueError(f"Missing gym battle {tid} in zone {zi} script {f[4]}")
            elif double or 3000 <= scr < 3700 or scr - 3000 in build_vol3_pak.GUESTS:
                tid = scr - (5000 if double else 3000)
            if tid is not None and tid not in rec["_seen_tids"]:
                rec["_seen_tids"].add(tid)
                trainer = build_trainer_record(tid, double, pos_xyz)
                if trainer:
                    rec["trainers"].append(trainer)

    def finalize_bucket(raw: dict) -> dict:
        map_zid = raw.get("mapZid")
        proj = projections.get(str(map_zid)) if map_zid else None

        trainers_raw = sorted(raw["trainers"], key=lambda x: (not x["isHealer"], x["maxLv"], x["name"]))
        trainers_sorted = [{fk: fv for fk, fv in t.items() if not fk.startswith("_")} for t in trainers_raw]

        pins: list[dict] = []
        def pickups(kind, entries):
            rows = []
            for entry in entries:
                row = {k: v for k, v in entry.items() if not k.startswith("_")}
                rows.append(row)
                if not entry.get("_pos"):
                    continue
                layer, pt = locate(entry["_map"], *entry["_pos"])
                if not pt:
                    continue
                label = row.get("label", row["name"])
                pins.append({
                    "k": kind, "c": ("H" if kind == "hidden" else "") + str(len(rows)),
                    "map": layer, "x": pt[0], "y": pt[1], "ax": pt[0], "ay": pt[1],
                    "l": f"{row['qty']}x {label}" if row["qty"] > 1 else label,
                    "itemName": row["name"],
                })
            return rows

        items_sorted = pickups("item", sorted(raw["items"], key=lambda x: (bool(x.get("npcGift")), not x["isTm"], x["label"])))
        hidden_sorted = pickups("hidden", sorted(raw["hidden"], key=lambda x: x["name"]))
        for idx, tr_r in enumerate(trainers_raw):
            pos_xyz = tr_r.get("_pos")
            if not pos_xyz:
                continue
            layer = tr_r["_map"]
            layer, pt = locate(layer, *pos_xyz)
            if pt:
                pins.append(
                    {
                        "k": "trainer",
                        "c": f"T{idx + 1}",
                        "map": layer, "x": pt[0],
                        "y": pt[1],
                        "ax": pt[0],
                        "ay": pt[1],
                        "l": f"{tr_r['className']} {tr_r['name']} (Lv {tr_r['maxLv']})",
                        "tid": int(tr_r["tid"]),
                    }
                )
        out = {
            "mapZid": map_zid,
            "items": items_sorted,
            "hidden": hidden_sorted,
            "trainerCount": len(trainers_sorted),
            "healers": [t for t in trainers_sorted if t["isHealer"]],
            "trainers": trainers_sorted,
            "pins": pins,
        }
        if proj:
            out["mapW"] = int(proj["w"])
            out["mapH"] = int(proj["h"])
        return out

    from urllib.parse import quote

    def route_anchor(name: str) -> str:
        return "vol3-route-" + quote(name, safe="!~*'()")

    zone_maps = {z: map_key(z) for zones in FLOORS.values() for z in zones}
    zone_maps.update({191: "bw1_cold_storage"})
    zid_to_anchor: dict[int, str] = {}
    area_zones = {}
    for name, slug in AREA_MAP_ZID.items():
        zones = FLOORS.get(name) or [int(slug) if slug.isdigit() else int(projections[slug]["zid"])]
        area_zones[name] = zones
        for zone in zones:
            zid_to_anchor[zone] = route_anchor(name)
    for lm_id, (slug, zones, _) in LANDMARK_ZONES.items():
        for zone in FLOORS.get(lm_id, zones):
            zid_to_anchor[zone] = lm_id
    # Extra well-known BW1 landmark mappings
    zid_to_anchor.setdefault(62, "v3-lm-nimbasa")
    zid_to_anchor.setdefault(64, "v3-lm-nimbasa-park")
    zid_to_anchor.setdefault(252, "v3-lm-skyarrow")
    zid_to_anchor.setdefault(253, "v3-lm-driftveil-bridge")
    zid_to_anchor.setdefault(254, "v3-lm-tubeline")
    zid_to_anchor.setdefault(263, "v3-lm-marvelous-bridge")
    zid_to_anchor.setdefault(264, "v3-lm-ns-castle")
    zid_to_anchor.setdefault(137, "v3-lm-league")
    zid_to_anchor.setdefault(234, "v3-lm-kyurem-cave")
    zid_to_anchor.setdefault(235, "v3-lm-liberty-garden")
    zid_to_anchor.setdefault(32, "v3-lm-castelia-park")
    zid_to_anchor.setdefault(28, "v3-lm-castelia-park")
    zid_to_anchor.setdefault(192, "v3-lm-cold-freezer")
    zid_to_anchor.setdefault(193, "v3-lm-cold-freezer")

    name_to_anchor: dict[str, str] = {}
    for aname in AREA_MAP_ZID:
        anchor = route_anchor(aname)
        base_nm = aname.split("(")[0].strip().lower()
        name_to_anchor.setdefault(base_nm, anchor)
    name_to_anchor.update(
        {
            "route 17": route_anchor('Bridges & Route 17 Waters (BW1)'),
            "route 18": route_anchor('Route 18 & P2 Laboratory (BW1)'),
            "nuvema town": "v3-lm-nuvema",
            "accumula town": "v3-lm-accumula",
            "striaton city": route_anchor('Striaton City (Waters)'),
            "nacrene city": "v3-lm-nacrene",
            "castelia city": "v3-lm-castelia-park",
            "nimbasa city": "v3-lm-nimbasa",
            "nimbasa gate": "v3-lm-nimbasa",
            "driftveil city": route_anchor('Driftveil City (Harbor Waters)'),
            "cold storage": route_anchor('Cold Storage (BW1 Exclusive)'),
            "mistralton city": "v3-lm-mistralton",
            "icirrus city": route_anchor('Icirrus City (BW1 Wetlands)'),
            "opelucid city": "v3-lm-opelucid",
            "lacunosa town": "v3-lm-lacunosa",
            "undella town": route_anchor('Undella Town & Undella Bay Waters (BW1)'),
            "undella bay": "v3-lm-undella-bay",
            "black city": "v3-lm-black-city",
            "skyarrow bridge": "v3-lm-skyarrow",
            "driftveil drawbridge": "v3-lm-driftveil-bridge",
            "tubeline bridge": "v3-lm-tubeline",
            "marvelous bridge": "v3-lm-marvelous-bridge",
            "pokemon league": "v3-lm-league",
            "unova league": "v3-lm-league",
            "desert resort": route_anchor('Desert Resort Outer (BW1)'),
            "desert resort gate": route_anchor('Desert Resort Outer (BW1)'),
            "wellspring cave": route_anchor('Wellspring Cave 1F (BW1)'),
            "chargestone cave": route_anchor('Chargestone Cave 1F (BW1)'),
            "twist mountain": route_anchor('Twist Mountain Upper (BW1)'),
            "dragonspiral tower": route_anchor('Dragonspiral Tower Exterior (BW1)'),
            "celestial tower": route_anchor('Celestial Tower 2F-3F (BW1)'),
            "victory road": route_anchor('BW1 Victory Road Lower Caverns'),
            "giant chasm": route_anchor('Giant Chasm Exterior & Caves (BW1)'),
        }
    )

    bw2_only_terms = (
        "strange house",
        "relic passage",
        "castelia sewers",
        "clay tunnel",
        "underground ruins",
        "nature preserve",
        "hidden grotto",
        "pokestar",
        "plasma frigate",
        "lentimas",
        "humilau",
        "virbank",
        "aspertia",
        "floccesy",
        "seaside cave",
        "reversal mountain",
        "marine tube",
        "pledge grove",
    )

    maps_meta = core.get("MAPS_META", {})
    bw1_loc_names = decode_gen5_text(bytes(sys_txt[89]))
    bw1_bounds = json.loads(BW1_BOUNDS_PATH.read_text(encoding="utf-8")) if BW1_BOUNDS_PATH.is_file() else {}

    def _dir_arrow(label: str, xp: float, yp: float) -> str:
        for ch in ("↑", "↓", "←", "→"):
            if ch in label:
                return ch
        if yp <= 18:
            return "↑"
        if yp >= 82:
            return "↓"
        if xp <= 18:
            return "←"
        if xp >= 82:
            return "→"
        return "→"

    def _clean_warp_label(raw_lbl: str) -> str:
        lbl = raw_lbl.replace("—", "-").replace("↔", "-").strip()
        for ch in ("↑", "↓", "←", "→", "🚪"):
            lbl = lbl.replace(ch, "")
        lbl = " ".join(lbl.split()).strip(" -")
        if " - " in lbl:
            lbl = lbl.split(" - ", 1)[0].strip()
        return lbl

    def gate_destination(source: int, gate: int) -> int:
        # Follow the opposite door in the BW1 gate, independent of the order in its display name.
        ent = ZONE_STRUCT.unpack_from(zd, gate * 48)[12]
        data = ents[ent]
        start = 8 + data[4] * 20 + data[5] * 36
        destinations = {WARP_STRUCT.unpack_from(data, start + i * 20)[0] for i in range(data[6])}
        if source not in destinations or len(destinations) != 2:
            raise ValueError(f"Unexpected gate {gate} from {source}: {destinations}")
        return (destinations - {source}).pop()

    def gate_label(zone: int) -> str:
        if zone in (157, 158):
            return "Desert Resort Entrance" if zone == 157 else "Desert Resort"
        return bw1_loc_names[zd[zone * 48 + 26]].strip()

    # The destination can be a different crop of a multi-part zone.
    arrivals = {(326, 28): "bw1_zone_32", (326, 32): "bw1_zone_32",(195, 331): "33102", (199, 337): "33702", (406, 370): "37002",
                (231, 370): "37002", (96, 253): "25302", (378, 263): "26302",
                (0, 374): "37402", (28, 326): "32601", (32, 326): "32601"}

    def destination(source: int, zone: int) -> dict:
        anchor = zid_to_anchor.get(zone)
        if not anchor:
            return {}
        target = arrivals.get((source, zone)) or zone_maps.get(zone)
        if str(zone) in splits:
            target = target or str(zone)
        return {"th": anchor, **({"targetMap": target} if target else {})}

    def door_points(zone, layer):
        data = ents[ZONE_STRUCT.unpack_from(zd, zone * 48)[12]]
        start = 8 + data[4] * 20 + data[5] * 36
        for i in range(data[6]):
            target, _, _, _, relative, raw = WARP_STRUCT.unpack_from(data, start + 20 * i)
            if relative:
                continue
            x, y, z, width, height, _ = struct.unpack_from("<Hh4H", raw)
            pt = project_point(projections[layer], x / 16 - .5 + (max(1, width) - 1) / 2,
                               z / 16 - .5 + (max(1, height) - 1) / 2, y)
            if pt:
                yield target, pt

    def align_doors(layer, pins):
        source = int(split_parent.get(layer, layer))
        # Prop-relative stair triggers use the atlas positions on the tower floors.
        if 207 <= source <= 213:
            return pins
        doors = defaultdict(list)
        for zone, point in door_points(source, layer):
            doors[zone].append(point)
        # Village Bridge uses prop-relative triggers on the raised deck.
        if source == 255:
            for zone, x, y in ((256, 135, 206), (257, 205, 200), (258, 275, 194),
                               (259, 685, 194), (260, 755, 200), (261, 825, 206)):
                doors[zone].append((round(100*x/960, 2), round(100*y/540, 2)))
        result = []
        for pin in pins:
            if pin["k"] == "interior":
                target = pin["iz"]
                # The museum and Clay's lift have separate entrance and battle maps.
                room = {18: 17, 97: 98}.get(target, target)
                if not doors[room]:
                    continue
                point = min(doors[room], key=lambda pt: (pin["ax"]-pt[0])**2 + (pin["ay"]-pt[1])**2)
                doors[room].remove(point)
                pin.update(x=point[0], ax=point[0], y=point[1], ay=point[1])
                pin["l"] = pin["l"].split(" (")[0]
            elif pin.get("iz", 0) >= len(zd) // 48:
                continue
            result.append(pin)
        for zone, label in {106: "House", 414: "Villa", 417: "House", 262: "Café", 386: "Trailer",
                            **{z: f"Bridge House {z - 255}" for z in range(256, 262)}}.items():
            for x, y in doors.get(zone, []):
                result.append(dict(k="interior", iz=zone, l=label, x=x, ax=x, y=y, ay=y))
        connections = {
            348: (352, "Challenger’s Cave"),
            158: (190, "Relic Castle"),
            161: (162, "Relic Castle"),
            206: (205, "Dragonspiral Tower"),
            231: (233, "Frozen Crater"),
        }
        if source in connections:
            zone, label = connections[source]
            for x, y in doors[zone]:
                result.append(dict(k="warp", c="↓", l=f"↓ {label}", x=x, ax=x, y=y, ay=y,
                                   **destination(source, zone)))
        for i, pin in enumerate((p for p in result if p["k"] == "interior"), 1):
            pin["c"] = f"B{i}"
        return result

    def collect_warps_for_map(map_zid: str | None) -> list[dict]:
        if not map_zid:
            return []
        out_w: list[dict] = []
        seen_keys: set[tuple[str, int, int]] = set()

        # 1) Shared Vol. II maps: pull exact border + gate warps from MAPS_META and adapt BW2-era names to BW1
        if map_zid.isdigit() and map_zid in maps_meta:
            for p in maps_meta[map_zid].get("p", []):
                pk = p.get("k")
                if pk not in ("warp", "interior"):
                    continue
                raw_l = str(p.get("l") or "")
                raw_s = str(p.get("s") or "")
                tz = int(p.get("tz") or p.get("iz") or 0)
                gate = pk == "interior" and "gate" in raw_l.lower()
                interior = pk == "interior" and not gate
                source = int(split_parent.get(map_zid, map_zid))
                if tz >= 1000 and str(tz) not in split_parent:
                    continue
                # Discard sequel connections before matching original doors.
                if (source, tz) in {(231, 474), (231, 475), (412, 414)}:
                    continue
                low_text = (raw_l + " " + raw_s).lower()
                if any(term in low_text for term in bw2_only_terms):
                    continue
                xp = round(max(2.0, min(98.0, float(p.get("ax", p["x"])))), 2)
                yp = round(max(3.0, min(97.0, float(p.get("ay", p["y"])))), 2)
                if gate or tz == 490:
                    tz = gate_destination(source, {634: 132, 490: 90}.get(tz, tz))
                    clean_l = gate_label(tz)
                elif tz == 191 or "pwt" in low_text:
                    clean_l = "Cold Storage"
                    tz = 191
                elif (source, tz) == (155, 32):
                    tz, clean_l = 252, "Skyarrow Bridge"
                elif (source, tz) == (231, 370):
                    tz, clean_l = 230, "Giant Chasm Entrance"
                elif (source, tz) == (96, 98):
                    tz, clean_l = 97, "Driftveil Gym"
                elif (source, tz) == (6, 7):
                    clean_l = "Striaton Gym"
                elif (source, tz) == (16, 17):
                    tz, clean_l = 18, "Nacrene Gym"
                elif (source, tz) == (120, 121):
                    clean_l = "Opelucid Gym"
                else:
                    clean_l = _clean_warp_label(raw_l).lstrip("🏠🪜 ")
                if not clean_l:
                    continue
                # The shared atlas uses → as a generic connection symbol. A tall
                # trigger spans a horizontal path, a wide one spans a vertical path.
                meta = maps_meta[map_zid]
                width = float(p.get("w", 0)) * meta["w"]
                height = float(p.get("h", 0)) * meta["h"]
                if interior:
                    arrow = str(p["c"])
                elif height > 1.4 * width and (gate or raw_l.startswith("→")):
                    arrow = "←" if xp < 50 else "→"
                elif width > 1.4 * height and (gate or raw_l.startswith("→")):
                    arrow = "↑" if yp < 50 else "↓"
                else:
                    arrow = _dir_arrow(raw_l if raw_l.startswith(("←", "↑", "↓")) else "", xp, yp)
                dedupe_k = (str(tz) if tz else clean_l.lower(), round(xp * 100), round(yp * 100))
                if dedupe_k in seen_keys:
                    continue
                seen_keys.add(dedupe_k)
                w_pin: dict = {
                    "k": "warp",
                    "c": arrow,
                    "x": xp,
                    "y": yp,
                    "ax": xp,
                    "ay": yp,
                    "l": f"{arrow} {clean_l}",
                }
                if interior:
                    w_pin.update(k="interior", iz=tz, l=clean_l)
                if p.get("w"):
                    w_pin["w"] = float(p["w"])
                if p.get("h"):
                    w_pin["h"] = float(p["h"])
                if str(tz) in split_parent:
                    w_pin.update(th=zid_to_anchor[int(split_parent[str(tz)])], targetMap=str(tz))
                else:
                    w_pin.update(destination(source, tz))
                if not w_pin.get("th") and not interior:
                    anchor = name_to_anchor.get(clean_l.lower())
                    if anchor:
                        w_pin["th"] = anchor
                if w_pin.get("th") == zid_to_anchor.get(source) and "targetMap" not in w_pin:
                    w_pin.pop("th", None)
                if not w_pin.get("th") and tz in (66, 77, 156, 350, 381):
                    w_pin["iz"] = tz
                out_w.append(w_pin)

            out_w = align_doors(map_zid, out_w)

        # 2) BW1-exclusive maps: project authentic BW1 a/1/2/5 warps directly from ROM
        elif map_zid in bw1_bounds:
            binfo = bw1_bounds[map_zid]
            b_zid = int(binfo["zid"])
            f = ZONE_STRUCT.unpack_from(zd, b_zid * 48)
            ed = ents[f[12]] if f[12] < len(ents) else b""
            if len(ed) >= 8:
                nb, nn, nw = ed[4], ed[5], ed[6]
                pos = 8 + nb * 20 + nn * 36
                for _ in range(nw):
                    if pos + 20 > len(ed):
                        break
                    tz, _ew, _c, _r, is_r, u = WARP_STRUCT.unpack_from(ed, pos)
                    pos += 20
                    if is_r:
                        continue
                    wx_px, wy_px, wz_px, ww, wh, _ = struct.unpack_from("<Hh4H", u)
                    gx = wx_px / 16.0 - 0.5 + (max(1, ww) - 1) * 0.5
                    gz = wz_px / 16.0 - 0.5 + (max(1, wh) - 1) * 0.5
                    gy = wy_px
                    pt = project_point(binfo, gx, gz, gy)
                    if not pt:
                        continue
                    if tz * 48 >= len(zd):
                        continue
                    # Name lookup from BW1 zone's map_name_id (byte 26 in 48-byte zone header)
                    loc_id = zd[tz * 48 + 26] if tz * 48 + 27 <= len(zd) else 0
                    tnm = bw1_loc_names[loc_id].strip() if 0 < loc_id < len(bw1_loc_names) else ""
                    if not tnm:
                        tnm = f"Zone {tz}"
                    if tz in (192, 193):
                        tnm = "Cold Storage Freezer"
                    if tz in (51, 132, 347, 349, 375, 379):
                        tz = gate_destination(b_zid, tz)
                        tnm = gate_label(tz)
                    elif (b_zid, tz) in {(18, 17), (29, 31), (264, 139)}:
                        tz = {17: 16, 31: 28, 139: 137}[tz]
                    arrow = "↑" if (b_zid, tz) == (191, 192) else _dir_arrow("", pt[0], pt[1])
                    if (b_zid, tz) == (64, 63):
                        arrow, tnm = "↑", "Nimbasa Roller Coaster Gym"
                    elif (b_zid, tz) == (63, 64):
                        arrow, tnm = "↓", "Nimbasa Amusement Park"
                    if 356 <= b_zid <= 364 and (355 <= tz <= 364 or tz == 214):
                        arrow = "↑" if tz == 214 or tz > b_zid else "↓"
                    dedupe_k = (tnm.lower(), round(pt[0] * 100), round(pt[1] * 100))
                    if dedupe_k in seen_keys:
                        continue
                    seen_keys.add(dedupe_k)
                    w_pin = {
                        "k": "warp",
                        "c": arrow,
                        "x": pt[0],
                        "y": pt[1],
                        "ax": pt[0],
                        "ay": pt[1],
                        "l": f"{arrow} {tnm}",
                    }
                    w_pin.update(destination(b_zid, tz))
                    if ww > 1:
                        w_pin["w"] = round(ww * 1600 * binfo["scale"] / binfo["w"], 2)
                    if wh > 1:
                        w_pin["h"] = round(wh * 1600 * binfo["scale"] / binfo["h"], 2)
                    out_w.append(w_pin)

        # Driftveil and Cold Storage share a continuous bridge, with no warp event in either zone.
        if map_zid == "bw1_cold_storage":
            out_w.append(dict(k="warp", c="↑", l="↑ Driftveil City", x=27.34, y=4.69,
                              ax=27.34, ay=4.69, w=9.38, th=zid_to_anchor[96], targetMap="96"))
        return out_w

    zone_layers: dict[int, str] = {}

    def build_area(name, zones, slug, expected_tids=()):
        # A floor has its own tile origin. Never project a basement onto the outdoor map.
        rec = {"mapZid": slug, "items": [], "hidden": [], "trainers": [], "_seen_tids": set()}
        layers = []
        for zone in zones:
            layer = zone_maps.get(zone, slug) if name in FLOORS else slug
            zone_layers.setdefault(zone, layer)
            if layer not in layers:
                layers.extend(splits.get(layer, [layer]))
            for key in ("items", "hidden", "trainers"):
                rec[key + "_start"] = len(rec[key])
            scan_zone_entities(zone, rec)
            for key in ("items", "hidden", "trainers"):
                for entry in rec[key][rec[key + "_start"]:]:
                    entry["_map"] = layer
        rec["mapZid"] = layers[0]
        out = finalize_bucket(rec)
        pinned = {pin["tid"] for pin in out["pins"] if pin["k"] == "trainer"}
        missing = set(expected_tids) - pinned
        if missing:
            raise ValueError(f"{name}: missing gym trainer pins {sorted(missing)}")
        out["layers"] = layers
        for layer in layers:
            for pin in collect_warps_for_map(layer):
                pin["map"] = layer
                out["pins"].append(pin)
        return out

    out_areas = {name: build_area(name, zones, AREA_MAP_ZID[name]) for name, zones in sorted(area_zones.items())}
    out_landmarks = {
        name: build_area(name, FLOORS.get(name, zones), slug, tids)
        for name, (slug, zones, tids) in LANDMARK_ZONES.items()
    }

    # Also ensure landmark-only maps with warps (e.g. Tubeline Bridge, N's Castle, League, Skyarrow, Driftveil Bridge, Marvelous Bridge) are included
    extra_warp_only_landmarks = {
        "v3-lm-skyarrow": "252",
        "v3-lm-driftveil-bridge": "253",
        "v3-lm-tubeline": "bw1_tubeline_bridge",
        "v3-lm-league": "137",
        "v3-lm-marvelous-bridge": "263",
        "v3-lm-kyurem-cave": "234",
    }
    for lm_id, map_id in extra_warp_only_landmarks.items():
        if lm_id not in out_landmarks:
            layers = splits.get(map_id, [map_id])
            w_pins = [dict(pin, map=layer) for layer in layers for pin in collect_warps_for_map(layer)]
            if w_pins:
                out_landmarks[lm_id] = {
                    "mapZid": map_id,
                    "layers": layers,
                    "items": [],
                    "hidden": [],
                    "trainers": [],
                    "healers": [],
                    "trainerCount": 0,
                    "pins": w_pins,
                }

    worlds = {**out_areas, **out_landmarks}
    by_layer = {layer: world for world in worlds.values() for layer in world["layers"]}
    # Project interior exits with the original room coordinates.
    rooms = {390: "Home 1F", 391: "Bedroom 2F", 23: "Trade House", 101: "Trade House",
             343: "Trade House", 382: "Trailer", 388: "Rest Cabin", 415: "Trade House"}
    for room, label in rooms.items():
        layer = str(room)
        world = next(w for w in worlds.values() if any(p.get("iz") == room for p in w["pins"]))
        anchor = zid_to_anchor[int(world["layers"][0])]
        for pin in world["pins"]:
            if pin.get("iz") == room:
                pin.update(l=label, targetMap=layer, th=anchor)
        world["layers"].append(layer)
        by_layer[layer] = world
        for target, (x, y) in door_points(room, layer):
            arrow = "↑" if target == 391 else "↓"
            name = rooms.get(target, bw1_loc_names[zd[target * 48 + 26]].strip())
            world["pins"].append(dict(k="warp", map=layer, c=arrow, l=f"{arrow} {name}", x=x, y=y,
                                      ax=x, ay=y, iz=target, targetMap=str(target), th=anchor))

    gifts = json.loads((ROOT / "data/vol3/bw1_gifts.json").read_text(encoding="utf-8"))
    for group in gifts.values():
        for gift in group:
            zone = gift["zone"]
            data = ents[ZONE_STRUCT.unpack_from(zd, zone * 48)[12]]
            actors = [NPC_STRUCT.unpack_from(data, 8 + 20 * data[4] + 36 * i) for i in range(data[5])]
            actor, = [a for a in actors if a[5] == gift["script"] and not a[-2]]
            gx, gz, height = struct.unpack_from("<HHi", actor[-1])
            layer, point = locate(str(zone), gx, gz, height / 4096)
            if not point or layer != str(zone):
                raise ValueError(f"Check BW1 gift map for {gift['id']}")
            x, y = point
            by_layer[layer]["pins"].append(dict(k=gift["kind"], map=layer, c="G1" if gift["kind"] == "gift" else "T1",
                                                l=gift["title"], th=gift["id"], x=x, y=y, ax=x, ay=y))

    # Injected shrines carry their own tile; native events reuse the BW1 actor gated by the same flag.
    # Landorus's flag actor is an off-map cutscene trigger, so pin the shrine it materializes at.
    native_tiles = {"Landorus": (22, 14, 80.0)}
    # BW1 hardcodes the Undella Bay dive spots outside zone entities, so Abyssal Ruins has no map tile.
    unmapped = {"Tapu Fini"}
    statics = json.loads((ROOT / "data/vol3/statics.json").read_text(encoding="utf-8"))["linked_statics"]
    for st in statics:
        species = st["species"]
        if species in unmapped:
            continue
        zone = st["bw1_zone"] - build_vol3_pak.VOL3_BW1_ZONE_BASE
        if species in native_tiles:
            gx, gz, gy = native_tiles[species]
        elif st["native_bw1_event"]:
            data = ents[ZONE_STRUCT.unpack_from(zd, zone * 48)[12]]
            actors = [NPC_STRUCT.unpack_from(data, 8 + 20 * data[4] + 36 * i) for i in range(data[5])]
            actor, = [a for a in actors if a[4] == int(st["bw1_flag"], 16) and not a[-2]]
            gx, gz, height = struct.unpack_from("<HHi", actor[-1])
            gy = height / 4096
        else:
            gx, gz, gy = st["bw1_x"], st["bw1_z"], st["bw1_y_fx"] / 4096
        layer, point = locate(zone_layers.get(zone, str(zone)), gx, gz, gy)
        if layer not in by_layer:
            # A room without its own atlas floor gets the pin on the door that leads into it.
            door = next((p for w in worlds.values() for p in w["pins"] if p.get("iz") == zone), None)
            layer, point = (door["map"], (door["x"], door["y"])) if door else (layer, None)
        if not point:
            raise ValueError(f"Check BW1 static map for {species}")
        x, y = point
        pins = by_layer[layer]["pins"]
        code = "★" + str(sum(p["k"] == "static" and p["map"] == layer for p in pins) + 1)
        pins.append(dict(k="static", map=layer, c=code, l=f"Static: {species} (Lv {st['bw1_level']})",
                         th="vol3-static-" + quote(species, safe="!~*'()"), x=x, y=y, ax=x, ay=y))

    opening_rivals = {}
    for script, first, name in (
        (782, 59, "Bianca"), (782, 53, "Cheren"), (638, 498, "Bianca"),
        (30, 287, "Cheren"), (642, 56, "Cheren"),
    ):
        for tid in range(first, first + 3):
            trainer = build_trainer_record(tid)
            if not trainer or trainer["name"] != name or struct.pack("<HH", 0x85, tid) not in scrs[script]:
                raise ValueError(f"Missing {name} battle {tid} in script {script}")
            opening_rivals[tid] = trainer

    payload = {
        "schema": 3,
        "source": "Extracted from Pokemon Black (USA, Europe) IRBO entities (a/1/2/5), item scripts (#864/#865), NPC gifts (0x0AF0), trainers (a/0/9/2 + a/0/9/3) with Vol. 3 scaling, and exact tile-projected map pins.",
        "areaCount": len(out_areas),
        "landmarkCount": len(out_landmarks),
        "openingRivals": opening_rivals,
        "areas": out_areas,
        "landmarks": out_landmarks,
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    total_area_pins = sum(len(a["pins"]) for a in out_areas.values())
    total_lm_pins = sum(len(lm["pins"]) for lm in out_landmarks.values())
    areas_with_pins = sum(1 for a in out_areas.values() if a["pins"])
    print(
        f"Wrote {OUT_PATH}: {len(out_areas)} areas ({areas_with_pins} with pins, {total_area_pins} route pins), "
        f"{len(out_landmarks)} landmarks ({total_lm_pins} landmark pins)"
    )
    print("  Route 1 (BW1) pins:", out_areas["Route 1 (BW1)"]["pins"])
    print("  Route 2 (BW1) pins:", out_areas["Route 2 (BW1)"]["pins"][:5])
    print("  Cold Storage pins:", out_areas["Cold Storage (BW1 Exclusive)"]["pins"][:5])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
