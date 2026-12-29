#!/usr/bin/env python3
"""ROM-free unit tests for Unwritten Option A Fresh-Start Johto trainers."""
from __future__ import annotations

import json
import re
import struct
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.unwritten.johto_trainers import (  # noqa: E402
    CHALLENGE_PARTY_MAX_ID,
    CHALLENGE_PARTY_MIN_ID,
    LEGACY_BOSS_OVERRIDE_MAX_ID,
    LEGACY_BOSS_OVERRIDE_MIN_ID,
    MEGA_STONE_MIN_ID,
    ORAN_BERRY_ID,
    SITRUS_BERRY_ID,
    build_reverse_evolution_map,
    deevolve_species_for_level,
    excluded_trainer_ids,
    load_johto_option_a_spec,
    min_evolution_level,
    postgame_untouched_ids,
    rescale_party_levels,
    reused_slot_ids,
    sanitize_route_item,
    scale_route_trainer_binary,
)
from tools.unwritten.trainer_profiles import RouteSets, pick_moves  # noqa: E402

EXPECTED_OPTION_A_CAPS = [24, 29, 34, 39, 44, 49, 54, 59]
EXPECTED_FLARE_IDS = {
    1109, 1110, 1111, 1112,
    1146, 1147,
    1168, 1169, 1170, 1171, 1172, 1173, 1174, 1175, 1176, 1177, 1178, 1179, 1181, 1182,
    1214, 1215, 1216, 1217, 1218, 1219, 1220, 1222, 1224, 1225, 1226, 1227, 1228, 1229, 1232, 1233, 1234,
    1235, 1236,
}
EXPECTED_EXCLUDED_BOSSES = {1235, 1236, 1254, 1255}
EXPECTED_POSTGAME_BOSSES = {456, 582, 834, 1237, 1238, 1239, 1242, 1243, 1260, 1261}


def _make_personal_record(
    stats: tuple[int, int, int, int, int, int] = (70, 70, 70, 70, 70, 70),
    abilities: tuple[int, int, int] = (1, 2, 3),
    form_base: int = 0,
    form_cnt: int = 1,
) -> bytes:
    buf = bytearray(76)
    struct.pack_into("<6B", buf, 0, *stats)
    buf[24], buf[25], buf[26] = abilities
    struct.pack_into("<H", buf, 28, form_base)
    buf[32] = form_cnt
    return bytes(buf)


def _make_evo_record(entries: list[tuple[int, int, int]]) -> bytes:
    buf = bytearray(42)
    for idx, (method, param, target) in enumerate(entries[:7]):
        struct.pack_into("<HHH", buf, idx * 6, method, param, target)
    return bytes(buf)


def _make_learnset(pairs: list[tuple[int, int]]) -> bytes:
    buf = bytearray()
    for lv, mid in pairs:
        buf.extend(struct.pack("<HH", mid, lv))
    buf.extend(struct.pack("<HH", 0xFFFF, 0xFFFF))
    return bytes(buf)


def _make_move(category: int, power: int) -> bytes:
    buf = bytearray(36)
    buf[2] = category
    buf[3] = power
    return bytes(buf)


def _route_sets(personal, learnsets, moves) -> RouteSets:
    sets = object.__new__(RouteSets)
    sets.personal, sets.moves = personal, moves
    sets.learnsets = SimpleNamespace(files=learnsets)
    sets.names, sets.items, sets.unfair_items = [""] * len(moves), [""] * 700, set()
    sets.lookup = SimpleNamespace(ability_names=[""] * 400, item_names=[""] * 700)
    sets.tms, sets.extended, sets.tml = {}, {}, b""
    return sets


class TestJohtoOptionASpec(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.spec = load_johto_option_a_spec()
        cls.level_curve = json.loads((ROOT / "data" / "unwritten" / "level_curve.json").read_text(encoding="utf-8"))

    def test_gym_caps_match_level_curve_and_are_strictly_monotonic(self) -> None:
        caps = self.spec["option_a_gym_caps"]
        self.assertEqual(caps, EXPECTED_OPTION_A_CAPS)
        self.assertEqual(caps, self.level_curve["acts"]["act3_johto"]["stage_caps"][:8])
        self.assertEqual(caps, sorted(set(caps)))

        gyms = self.spec["gym_leaders"]
        self.assertEqual(len(gyms), 8)
        self.assertEqual([g["gym_order"] for g in gyms], list(range(1, 9)))
        self.assertEqual([g["cap"] for g in gyms], EXPECTED_OPTION_A_CAPS)
        self.assertEqual(
            [(g["name"], g["id"], g["cap"]) for g in gyms],
            [
                ("Morty", 1070, 24),
                ("Chuck", 1059, 29),
                ("Jasmine", 1061, 34),
                ("Falkner", 1086, 39),
                ("Bugsy", 1108, 44),
                ("Whitney", 1141, 49),
                ("Pryce", 1153, 54),
                ("Clair", 1213, 59),
            ],
        )

        prev_size = 0
        for gym in gyms:
            cap = gym["cap"]
            party = gym["pokemon"]
            ch_party = gym["challenge_pokemon"]
            self.assertGreaterEqual(len(party), 3)
            self.assertLessEqual(len(party), 6)
            self.assertGreaterEqual(len(party), prev_size)
            prev_size = len(party)
            self.assertGreaterEqual(len(ch_party), len(party))
            self.assertLessEqual(len(ch_party), 6)

            lvs = [m["level"] for m in party]
            self.assertEqual(max(lvs), cap, f"Gym {gym['name']} normal ace should equal cap {cap}")
            self.assertEqual(lvs, sorted(lvs), f"Gym {gym['name']} levels should be non-decreasing")

            ch_lvs = [m["level"] for m in ch_party]
            self.assertIn(max(ch_lvs), (cap, cap + 1), f"Gym {gym['name']} challenge ace must be cap or cap+1")
            self.assertEqual(ch_lvs, sorted(ch_lvs))

            for mon in party + ch_party:
                self.assertEqual(len(mon["moves"]), 4)
                self.assertEqual(len(set(mon["moves"])), 4)
                self.assertTrue(all(isinstance(mv, str) and mv.strip() for mv in mon["moves"]))
                self.assertIn(mon["ability_slot"], (1, 2, 3))
                self.assertTrue(bool(mon.get("item")))

        # First gym party size starts at 3, final gym reaches 6
        self.assertEqual(len(gyms[0]["pokemon"]), 3)
        self.assertEqual(len(gyms[-1]["pokemon"]), 6)

    def test_rivals_schema_and_caps(self) -> None:
        rivals = self.spec["rivals"]
        self.assertEqual({r["id"] for r in rivals}, {1083, 1244})
        by_id = {r["id"]: r for r in rivals}
        self.assertEqual(len(by_id[1083]["pokemon"]), 4)
        self.assertEqual(len(by_id[1244]["pokemon"]), 5)
        self.assertEqual(by_id[1244].get("ai_flags"), 7)
        for rival in rivals:
            lvs = [m["level"] for m in rival["pokemon"]]
            self.assertLessEqual(max(lvs), rival["cap"])
            self.assertEqual(lvs, sorted(lvs))
            for mon in rival["pokemon"]:
                self.assertEqual(len(mon["moves"]), 4)
                self.assertEqual(len(set(mon["moves"])), 4)
                self.assertIn(mon["ability_slot"], (1, 2, 3))

    def test_all_cutscene_siege_battles_are_curated_with_valid_classes_names_and_caps(self) -> None:
        from tools.unwritten.story_johto_siege import (
            TRAINER_BLACKTHORN_GRUNT,
            TRAINER_GIOVANNI_ILEX,
            TRAINER_ILEX_SENTRY_1,
            TRAINER_ILEX_SENTRY_2,
            TRAINER_MAHOGANY_GRUNT_1,
            TRAINER_MAHOGANY_GRUNT_2,
            TRAINER_PROTON,
            TRAINER_SILVER_1,
            TRAINER_SILVER_2,
            TRAINER_SILVER_ILEX,
        )

        curated_by_id = {
            int(entry["id"]): entry
            for entry in (self.spec["rivals"] + self.spec.get("story_bosses", []))
        }
        required_cutscene_ids = {
            TRAINER_SILVER_1,
            TRAINER_SILVER_2,
            TRAINER_SILVER_ILEX,
            TRAINER_MAHOGANY_GRUNT_1,
            TRAINER_MAHOGANY_GRUNT_2,
            TRAINER_BLACKTHORN_GRUNT,
            TRAINER_PROTON,
            TRAINER_ILEX_SENTRY_1,
            TRAINER_ILEX_SENTRY_2,
            TRAINER_GIOVANNI_ILEX,
        }
        self.assertTrue(
            required_cutscene_ids <= set(curated_by_id.keys()),
            f"Uncurated cutscene trainers: {sorted(required_cutscene_ids - set(curated_by_id.keys()))}",
        )

        # Verify Giovanni boss setup (Team Rocket Boss class 274 -> Giovanni sprite 108, name "Giovanni", 6 mons)
        gio = curated_by_id[TRAINER_GIOVANNI_ILEX]
        self.assertEqual(gio.get("trainer_class"), 274)
        self.assertEqual(gio.get("trainer_name"), "Giovanni")
        self.assertEqual(gio.get("ai_flags"), 7)
        self.assertEqual(len(gio["pokemon"]), 6)
        self.assertEqual(max(m["level"] for m in gio["pokemon"]), 62)

        # Verify Proton executive setup (Executive class 437, 5 mons, Cap 55)
        proton = curated_by_id[TRAINER_PROTON]
        self.assertEqual(proton.get("trainer_class"), 437)
        self.assertEqual(proton.get("trainer_name"), "Proton")
        self.assertEqual(len(proton["pokemon"]), 5)
        self.assertLessEqual(max(m["level"] for m in proton["pokemon"]), 59)

        # Verify Mahogany street patrols stay strictly under Mahogany Gym #7 Cap 48
        for tid in (TRAINER_MAHOGANY_GRUNT_1, TRAINER_MAHOGANY_GRUNT_2):
            entry = curated_by_id[tid]
            self.assertEqual(entry["cap"], 54)
            self.assertLess(max(m["level"] for m in entry["pokemon"]), 54)

        for entry in self.spec.get("story_bosses", []):
            lvs = [m["level"] for m in entry["pokemon"]]
            self.assertLessEqual(max(lvs), entry["cap"])
            self.assertEqual(lvs, sorted(lvs))
            for mon in entry["pokemon"]:
                self.assertEqual(len(mon["moves"]), 4)
                self.assertEqual(len(set(mon["moves"])), 4)
                self.assertTrue(bool(mon.get("item")))

    def test_zero_overlap_and_complete_johto_partition(self) -> None:
        gym_ids = {int(g["id"]) for g in self.spec["gym_leaders"]}
        rival_ids = {int(r["id"]) for r in self.spec["rivals"]}
        story_boss_ids = {int(s["id"]) for s in self.spec.get("story_bosses", [])}
        excluded = excluded_trainer_ids(self.spec)
        postgame = postgame_untouched_ids(self.spec)

        self.assertEqual(set(self.spec["excluded_trainers"]["team_flare"]), EXPECTED_FLARE_IDS)
        self.assertEqual(len(self.spec["excluded_trainers"]["team_flare"]), 39)
        self.assertTrue(EXPECTED_EXCLUDED_BOSSES <= excluded)
        self.assertTrue(EXPECTED_POSTGAME_BOSSES <= postgame)

        route_ids: set[int] = set()
        for zone in self.spec["route_and_gym_zones"]:
            go = int(zone["gym_order"])
            cap = 18 if go == 0 else EXPECTED_OPTION_A_CAPS[go - 1]
            self.assertEqual(zone["split_cap"], cap)
            self.assertGreaterEqual(zone["min_lv"], 6)
            self.assertLessEqual(zone["min_lv"], zone["max_lv"])
            self.assertLess(zone["max_lv"], cap)
            for tid in zone["trainer_ids"]:
                self.assertNotIn(tid, route_ids, f"Duplicate route trainer ID {tid}")
                route_ids.add(int(tid))

        buckets = [
            ("gym_leaders", gym_ids),
            ("rivals", rival_ids),
            ("story_bosses", story_boss_ids),
            ("routes", route_ids),
            ("excluded", excluded),
            ("postgame", postgame),
        ]
        for i, (n1, s1) in enumerate(buckets):
            for n2, s2 in buckets[i + 1 :]:
                self.assertEqual(s1 & s2, set(), f"Overlap between {n1} and {n2}: {sorted(s1 & s2)}")

        johto_covered = (gym_ids | rival_ids | story_boss_ids | route_ids | excluded | postgame) & set(range(1000, 1272))
        self.assertEqual(johto_covered, set(range(1000, 1272)))

    def test_trainer_and_challenge_ids_avoid_legacy_boss_bank_and_fit_native_range(self) -> None:
        banned_legacy_bank = set(range(LEGACY_BOSS_OVERRIDE_MIN_ID, LEGACY_BOSS_OVERRIDE_MAX_ID + 1))
        self.assertTrue(set(range(1272, 1327)) <= banned_legacy_bank)

        all_written_tids: set[int] = set()
        challenge_ids: list[int] = []
        curated_by_id: dict[int, dict] = {}
        for sec in ("gym_leaders", "rivals", "story_bosses"):
            for entry in self.spec.get(sec, []):
                tid = int(entry["id"])
                curated_by_id[tid] = entry
                self.assertNotIn(
                    tid,
                    banned_legacy_bank,
                    f"{sec} trainer {tid} ({entry['name']}) collides with legacy boss override bank 1272..1329",
                )
                all_written_tids.add(tid)
                if "challenge_party_id" in entry:
                    ch_id = int(entry["challenge_party_id"])
                    self.assertNotIn(
                        ch_id,
                        banned_legacy_bank,
                        f"{sec} challenge_party_id {ch_id} ({entry['name']}) collides with legacy boss bank",
                    )
                    self.assertTrue(
                        CHALLENGE_PARTY_MIN_ID <= ch_id <= CHALLENGE_PARTY_MAX_ID,
                        f"{sec} challenge_party_id {ch_id} ({entry['name']}) outside native 871..999 range",
                    )
                    challenge_ids.append(ch_id)

        for zone in self.spec["route_and_gym_zones"]:
            for tid in zone["trainer_ids"]:
                self.assertNotIn(int(tid), banned_legacy_bank)
                all_written_tids.add(int(tid))

        self.assertEqual(len(challenge_ids), len(set(challenge_ids)), "Duplicate challenge_party_id in Option A spec")
        self.assertEqual(set(challenge_ids) & all_written_tids, set(), "challenge_party_id collides with regular trainer ID")

        # Verify relocated story trainers and Challenge party IDs (990..993)
        self.assertTrue({1220, 1222, 1224} <= set(curated_by_id.keys()))
        self.assertEqual(curated_by_id[1083]["challenge_party_id"], 990)
        self.assertEqual(curated_by_id[1244]["challenge_party_id"], 991)
        self.assertEqual(curated_by_id[1207]["challenge_party_id"], 992)
        self.assertEqual(curated_by_id[1249]["challenge_party_id"], 993)

    def test_battles_in_team_flares_slots_do_not_keep_team_flares_song(self) -> None:
        source = (ROOT / "compat/unwritten/src/unwritten_campaign.c").read_text(encoding="utf-8")
        table = source.split("UNWRITTEN_ACT3_BATTLE_BGM[] = {")[1].split("};")[0]
        with_song = {int(t) for t in re.findall(r"\{ (\d+), UNWRITTEN_VS_\w+ \}", table)}
        self.assertLessEqual(reused_slot_ids(self.spec), with_song)

    def test_johto_boss_mega_stones_zero_overlap_with_bw1_and_bw2(self) -> None:
        ms = json.loads((ROOT / "data" / "unwritten" / "mega_stones.json").read_text(encoding="utf-8"))
        bw1_stones = {r["item_name"] for r in ms["bw1_boss_mega_rewards"]}
        bw2_stones = set(ms["bw2_boss_mega_stones_reserved"])
        johto_stones = set(ms["johto_boss_mega_stones_reserved"])
        kanto_stones = {r["item_name"] for r in ms["kanto_boss_mega_rewards"]}
        sinnoh_stones = {r["item_name"] for r in ms["sinnoh_boss_mega_rewards"]}
        pools = [bw1_stones, bw2_stones, johto_stones, kanto_stones, sinnoh_stones]
        for i in range(len(pools)):
            for j in range(i + 1, len(pools)):
                self.assertEqual(pools[i] & pools[j], set())

        kanto_gym_ids = {int(r["trainer_id"]) for r in ms["kanto_boss_mega_rewards"]}
        all_known = bw1_stones | bw2_stones | johto_stones | kanto_stones | sinnoh_stones
        used_stones: dict[int, set[str]] = {}
        for sec in ("gym_leaders", "rivals", "story_bosses"):
            for entry in self.spec.get(sec, []):
                tid = int(entry["id"])
                allowed = kanto_stones if tid in kanto_gym_ids else johto_stones
                for pkey in ("pokemon", "challenge_pokemon"):
                    for mon in entry.get(pkey, []):
                        it = str(mon.get("item", ""))
                        if it in all_known or (
                            it.endswith(("ite", "ite X", "ite Y", "ite Z", "ite G"))
                            and it not in ("Eviolite", "Black Augurite")
                        ):
                            self.assertNotIn(it, bw1_stones)
                            self.assertNotIn(it, bw2_stones)
                            self.assertNotIn(it, sinnoh_stones)
                            self.assertIn(it, allowed)
                            used_stones.setdefault(tid, set()).add(it)

        self.assertEqual(used_stones[1070], {"Sablenite"})
        self.assertEqual(used_stones[1059], {"Heracronite"})
        self.assertEqual(used_stones[1061], {"Steelixite"})
        self.assertEqual(used_stones[1086], {"Pidgeotite"})
        self.assertEqual(used_stones[1108], {"Golisopite"})
        self.assertEqual(used_stones[1141], {"Lopunnite"})
        self.assertEqual(used_stones[1153], {"Abomasite"})
        self.assertEqual(used_stones[1213], {"Gyaradosite"})
        self.assertEqual(used_stones[1249], {"Kangaskhanite"})
        self.assertEqual(used_stones[1083], {"Feraligite"})
        self.assertEqual(used_stones[1225], {"Feraligite"})
        self.assertEqual(used_stones[1244], {"Feraligite"})

        # Verify johto_boss_mega_rewards and kanto_boss_mega_rewards match all 16 Gyms 1-to-1
        bosses_by_id = {
            b["id"]: b
            for sec in ("gym_leaders", "rivals", "story_bosses")
            for b in self.spec.get(sec, [])
        }
        for key in ("johto_boss_mega_rewards", "kanto_boss_mega_rewards"):
            rewards = ms[key]
            self.assertEqual(len(rewards), 8)
            self.assertEqual(len({r["item_name"] for r in rewards}), 8)
            for r in rewards:
                g = bosses_by_id[r["trainer_id"]]
                if key == "johto_boss_mega_rewards":
                    self.assertEqual(g["gym_order"], r["gym_order"])
                    self.assertEqual(g["badge_flag"], r["badge_flag"])
                self.assertEqual(used_stones[r["trainer_id"]], {r["item_name"]})


class TestJohtoScalingMath(unittest.TestCase):
    def test_rescale_party_levels(self) -> None:
        self.assertEqual(rescale_party_levels([82], 10, 12, split_cap=15), [12])
        self.assertEqual(rescale_party_levels([80, 80, 80], 10, 12, split_cap=15), [10, 10, 12])
        self.assertEqual(rescale_party_levels([80, 81, 82], 10, 12, split_cap=15), [10, 11, 12])
        # Never reaches or exceeds split_cap
        self.assertEqual(rescale_party_levels([80, 82], 14, 16, split_cap=15), [14, 14])
        self.assertEqual(rescale_party_levels([], 10, 12, split_cap=15), [])

    def test_reverse_evolution_and_form_preservation(self) -> None:
        self.assertEqual(min_evolution_level(4, 30), 30)
        self.assertEqual(min_evolution_level(34, (16 << 8) | 32), 32)
        self.assertEqual(min_evolution_level(1, 0), 12)
        self.assertEqual(min_evolution_level(36, 160), 25)
        self.assertEqual(min_evolution_level(8, 83), 28)

        # Synthetic personal table:
        # 1=Dratini -> 2=Dragonair (Lv 30) -> 3=Dragonite (Lv 55)
        # 4=Abra -> 5=Kadabra (Lv 16) -> 6=Alakazam (trade method=5 -> threshold 28)
        # 7=Mr. Mime (form_base=9, form_cnt=2), 9=Galarian Mr. Mime -> 8=Mr. Rime (Lv 42)
        n016_files = [b""] * 10
        for sid in range(1, 9):
            n016_files[sid] = _make_personal_record()
        n016_files[7] = _make_personal_record(form_base=9, form_cnt=2)
        # Form entry intentionally repeats form_base=9, form_cnt=2 as BB2's a/0/1/6 does!
        n016_files[9] = _make_personal_record(form_base=9, form_cnt=2)

        n019_files = [b""] * 10
        n019_files[1] = _make_evo_record([(4, 30, 2)])
        n019_files[2] = _make_evo_record([(4, 55, 3)])
        n019_files[4] = _make_evo_record([(4, 16, 5)])
        n019_files[5] = _make_evo_record([(5, 0, 6)])
        n019_files[9] = _make_evo_record([(4, 42, 8)])

        pre_evo = build_reverse_evolution_map(n016_files, n019_files)
        self.assertEqual(deevolve_species_for_level(3, 0, 12, pre_evo), (1, 0))
        self.assertEqual(deevolve_species_for_level(3, 0, 35, pre_evo), (2, 0))
        self.assertEqual(deevolve_species_for_level(3, 0, 55, pre_evo), (3, 0))
        self.assertEqual(deevolve_species_for_level(6, 0, 12, pre_evo), (4, 0))
        self.assertEqual(deevolve_species_for_level(6, 0, 20, pre_evo), (5, 0))
        self.assertEqual(deevolve_species_for_level(6, 0, 30, pre_evo), (6, 0))
        # Galarian Mr. Mime maps back to base species (7, form=1), never raw personal index 9!
        self.assertEqual(deevolve_species_for_level(8, 0, 10, pre_evo), (7, 1))

    def test_route_moves_and_item_sanitization(self) -> None:
        moves = [
            _make_move(0, 0),
            _make_move(1, 40),  # 1: damaging physical
            _make_move(2, 50),  # 2: damaging special
            _make_move(0, 0),   # 3: status
            _make_move(0, 0),   # 4: status
            _make_move(0, 0),   # 5: status
            _make_move(0, 0),   # 6: status
            _make_move(1, 120), # 7: late-game move at Lv 50
        ]
        ls = _make_learnset([(1, 1), (4, 2), (6, 3), (8, 4), (10, 5), (12, 6), (50, 7)])
        chosen = pick_moves(ls, 12, moves)
        self.assertEqual(len(chosen), 4)
        self.assertNotIn(7, chosen)
        # Must preserve >=2 damaging moves even when last 4 learned moves are all status
        self.assertGreaterEqual(sum(1 for m in chosen if m in (1, 2)), 2)
        # A written move survives only while the level allows it. Banned moves never come back.
        chosen = pick_moves(ls, 12, moves, authored=[7, 3], avoid=frozenset({5, 6}))
        self.assertEqual(sorted(chosen), [1, 2, 3, 4])

        sp_stats = {1: (70, 110, 70, 100, 60, 70)}
        self.assertEqual(sanitize_route_item(MEGA_STONE_MIN_ID + 5, 45, True, sp_stats, 1), 266)
        self.assertEqual(sanitize_route_item(270, 12, True, sp_stats, 1), ORAN_BERRY_ID)
        self.assertEqual(sanitize_route_item(270, 12, False, sp_stats, 1), 0)
        self.assertEqual(sanitize_route_item(270, 28, True, sp_stats, 1), SITRUS_BERRY_ID)

    def test_scale_route_trainer_binary_roundtrip(self) -> None:
        n016_files = [
            b"",
            _make_personal_record((45, 64, 45, 50, 50, 50), (1, 0, 3)),  # 1: Dratini (no ability2)
            _make_personal_record((61, 84, 65, 70, 70, 70), (1, 2, 3)),  # 2: Dragonair
        ]
        n019_files = [b"", _make_evo_record([(4, 30, 2)]), b""]
        moves = [
            _make_move(0, 0),
            _make_move(1, 40),   # 1: Wrap
            _make_move(0, 0),    # 2: Leer
            _make_move(2, 40),   # 3: Twister
            _make_move(1, 120),  # 4: Outrage (Lv 60)
        ]
        n018_files = [
            b"",
            _make_learnset([(1, 1), (5, 2), (10, 3), (60, 4)]),
            _make_learnset([(1, 1), (5, 2), (10, 3), (60, 4)]),
        ]
        # Give the ace a separate evolution line with the same level and move rules.
        n016_files.extend(n016_files[1:3])
        n019_files.extend([_make_evo_record([(4, 30, 4)]), b""])
        n018_files.extend(n018_files[1:3])
        pre_evo = build_reverse_evolution_map(n016_files, n019_files)
        n016 = SimpleNamespace(files=n016_files)
        sp_stats = {1: (45, 64, 45, 50, 50, 50), 2: (61, 84, 65, 70, 70, 70)}

        sp_stats.update({3: sp_stats[1], 4: sp_stats[2]})
        trd = bytearray(20)
        trd[0] = 3  # fmt=3 (moves + items)
        trd[3] = 2  # 2 mons
        # Two evolved species holding Life Orb (270) with Outrage (4) and ability_slot=2
        trp = bytearray()
        for lv, species in ((79, 2), (81, 4)):
            trp.extend(struct.pack("<BBHHHHHHHH", 255, (2 << 4), lv, species, 0, 270, 4, 4, 4, 4))

        new_d, new_p, mons, deev = scale_route_trainer_binary(
            bytes(trd),
            bytes(trp),
            target_min=10,
            target_max=12,
            split_cap=15,
            pre_evo=pre_evo,
            n016=n016,
            sp_stats=sp_stats,
            sets=_route_sets(n016, n018_files, moves),
        )
        self.assertEqual(new_d[0], 3)
        self.assertEqual(new_d[3], 2)
        self.assertEqual(struct.unpack_from("<I", new_d, 12)[0] & 0x07, 0x07)
        self.assertEqual(len(new_p), 2 * 18)
        self.assertEqual(deev, 2)
        self.assertEqual(mons, [(1, 10), (3, 12)])

        # Slot 0: de-evolved to Dratini, ability_slot clamped 2 -> 1, Life Orb stripped, no Outrage
        iv0, ab0, lv0, sp0, fm0, it0, *mvs0 = struct.unpack_from("<BBHHHHHHHH", new_p, 0)
        self.assertEqual((lv0, sp0, fm0, ab0 >> 4, it0), (10, 1, 0, 1, 0))
        self.assertNotIn(4, mvs0)
        # Slot 1 (ace): Oran Berry replaces Life Orb at Lv 12
        iv1, ab1, lv1, sp1, fm1, it1, *mvs1 = struct.unpack_from("<BBHHHHHHHH", new_p, 18)
        self.assertEqual((lv1, sp1, fm1, ab1 >> 4, it1), (12, 3, 0, 1, ORAN_BERRY_ID))
        self.assertNotIn(4, mvs1)

    def test_dummy_slot_709_ignored_and_legendaries_banned_on_routes(self) -> None:
        from tools.unwritten.johto_trainers import (
            EARLY_BASE_POOL_BY_TYPE,
            _downtier_high_bst_early_species,
            _personal_index_to_species_form,
        )

        # Ensure no starter or pseudo-legendary sneaks into EARLY_BASE_POOL_BY_TYPE
        all_early = {sp for pool in EARLY_BASE_POOL_BY_TYPE.values() for sp in pool}
        for banned in (979, 147, 443):
            self.assertNotIn(banned, all_early)

        # Dummy container slot 709 (form_cnt=231) must never claim Gen 9 indices
        files = [_make_personal_record() for _ in range(1030)]
        files[709] = _make_personal_record(form_base=999, form_cnt=231)
        mapping = _personal_index_to_species_form(files)
        self.assertEqual(mapping[1027], (1027, 0))
        self.assertEqual(mapping[1028], (1028, 0))

        # Legendaries (Thundurus 642, Latios 381) must be swapped out even at Lv 47 / Lv 55
        n016 = SimpleNamespace(files=files)
        sp_stats = {i: (70, 70, 70, 70, 70, 70) for i in range(1030)}
        sp_t, _ = _downtier_high_bst_early_species(642, 0, 47, n016, sp_stats, 1221)
        sp_l, _ = _downtier_high_bst_early_species(381, 0, 55, n016, sp_stats, 1201)
        self.assertNotEqual(sp_t, 642)
        self.assertNotEqual(sp_l, 381)

        # Custom banned_species (e.g. Gen 6-9 Legendaries/Paradoxes) must be filtered by scale_route_trainer_binary
        moves = [_make_move(0, 0), _make_move(1, 50), _make_move(2, 50)]
        n018_files = [_make_learnset([(1, 1), (5, 2)]) for _ in range(1030)]
        trd = bytearray(20)
        trd[0] = 3
        trd[3] = 1
        trp = struct.pack("<BBHHHHHHHH", 200, (1 << 4), 75, 1020, 0, 0, 1, 2, 0, 0)
        _, _, mons, deev = scale_route_trainer_binary(
            bytes(trd),
            trp,
            target_min=48,
            target_max=50,
            split_cap=54,
            pre_evo={},
            n016=n016,
            sp_stats=sp_stats,
            sets=_route_sets(n016, n018_files, moves),
            tid_seed=999,
            banned_species=frozenset({1020}),
        )
        self.assertEqual(deev, 1)
        self.assertNotEqual(mons[0][0], 1020)


if __name__ == "__main__":
    unittest.main()
