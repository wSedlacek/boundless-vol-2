#!/usr/bin/env python3
"""ROM-free unit tests for tools/nds/battle_driver.py and shared AI bridge."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "nds")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import battle_driver as bd  # noqa: E402
import testbed  # noqa: E402


def _mon(
    *,
    species: int = 1,
    level: int = 50,
    hp: int = 150,
    max_hp: int = 150,
    type1: int = 0,
    type2: int = 0,
    ability: int = 0,
    item: int = 0,
    atk: int = 100,
    dfn: int = 100,
    spa: int = 100,
    spd: int = 100,
    spe: int = 100,
    moves: list[tuple[int, int]] | None = None,
    conditions: dict | None = None,
) -> dict:
    return {
        "species": species,
        "level": level,
        "hp": hp,
        "max_hp": max_hp,
        "type1": type1,
        "type2": type2,
        "ability": ability,
        "held_item": item,
        "stats": {"atk": atk, "def": dfn, "spa": spa, "spd": spd, "spe": spe},
        "stat_stages": {"atk": 0, "def": 0, "spa": 0, "spd": 0, "spe": 0},
        "moves": [{"slot": idx, "id": mid, "pp": pp} for idx, (mid, pp) in enumerate(moves or [(33, 35)])],
        "conditions": conditions or {},
    }


class TestBattleDriver(unittest.TestCase):
    def test_action_script_parsing_and_testbed_keys_roundtrip(self) -> None:
        steps = bd.parse_action_script(
            "fight:0+mega@foe_right,switch:2,bag:balls:0,quick_throw,run,yes,no,advance:3"
        )
        keys = bd.steps_to_keys(steps)
        self.assertIn("touch:", keys.lower())
        parsed = testbed.parse_adhoc_keys(keys)
        self.assertGreater(len(parsed), 10)
        # Confirm Mega touch coordinate was emitted
        mega_touches = [s for s in parsed if s.get("touch") == list(bd.TOUCH_MEGA)]
        self.assertEqual(len(mega_touches), 1)
        # Confirm target touch for foe_right was emitted
        target_touches = [s for s in parsed if s.get("touch") == list(bd.TOUCH_DOUBLE_TARGETS["foe_right"])]
        self.assertEqual(len(target_touches), 1)

    def test_type_effectiveness_gen6_fairy(self) -> None:
        # Dragon (15) vs Fairy (17) = 0.0
        self.assertEqual(bd.type_effectiveness(15, 17, 17), 0.0)
        # Ice (14) vs Dragon/Ground (15, 4) = 4.0
        self.assertEqual(bd.type_effectiveness(14, 15, 4), 4.0)
        self.assertEqual(bd.type_eff_code(4.0), 5)

    def test_shared_battle_ai_native_policy_rules(self) -> None:
        ai = bd.SharedBattleAI(compile_native=True)
        # Air Balloon (541) blocks Ground (4)
        self.assertTrue(
            ai.is_blocked(
                move_id=89,
                move_type=4,
                damaging=True,
                powder=False,
                priority=0,
                def_ability=0,
                def_types=(12, 12),
                def_item=541,
            )
        )
        # Mold Breaker bypasses Levitate (26)
        self.assertTrue(
            ai.is_blocked(
                move_id=89,
                move_type=4,
                damaging=True,
                powder=False,
                priority=0,
                def_ability=26,
                def_types=(7, 3),
                mold_breaker=False,
            )
        )
        self.assertFalse(
            ai.is_blocked(
                move_id=89,
                move_type=4,
                damaging=True,
                powder=False,
                priority=0,
                def_ability=26,
                def_types=(7, 3),
                mold_breaker=True,
            )
        )
        # Spore (powder) blocked by Grass type (11)
        self.assertTrue(
            ai.is_blocked(
                move_id=147,
                move_type=11,
                damaging=False,
                powder=True,
                priority=0,
                def_ability=0,
                def_types=(11, 3),
            )
        )
        # KO and speed helpers
        self.assertTrue(ai.move_kos(120, 100))
        self.assertFalse(ai.move_kos(80, 100))
        self.assertTrue(ai.moves_first(120, 100, 0, 0))
        self.assertTrue(ai.moves_first(50, 200, 1, 0))
        self.assertEqual(ai.apply_immunity_penalty(100, True), 80)

    def test_ai_prefers_super_effective_ko_over_immune_or_status(self) -> None:
        ai = bd.SharedBattleAI(compile_native=True)
        moves = bd.load_move_table(None)
        # Player has: 0=Earthquake (blocked by Levitate), 1=Growl (status), 2=Shadow Ball (SE vs Ghost/Poison Gengar)
        player = _mon(
            level=50,
            type1=7,
            type2=7,
            spa=130,
            atk=130,
            moves=[(89, 10), (45, 40), (247, 15)],
        )
        foe = _mon(
            level=50,
            hp=90,
            max_hp=120,
            type1=7,
            type2=3,
            ability=26,  # Levitate
            spd=80,
            moves=[(247, 15)],
        )
        dec = bd.choose_battle_action(player, foe, moves_db=moves, ai=ai, strategy="ai")
        self.assertEqual(dec.action, "fight")
        self.assertEqual(dec.slot, 2)  # Shadow Ball
        self.assertEqual(dec.move_id, 247)
        self.assertGreater(dec.expected_dmg, 0)

    def test_lose_strategy_picks_zero_damage_status_move(self) -> None:
        ai = bd.SharedBattleAI(compile_native=True)
        moves = bd.load_move_table(None)
        player = _mon(level=5, type1=11, type2=11, moves=[(33, 35), (43, 30)])  # Tackle, Leer
        foe = _mon(level=5, hp=20, max_hp=20, type1=9, type2=9, moves=[(33, 35)])
        dec = bd.choose_battle_action(player, foe, moves_db=moves, ai=ai, strategy="lose")
        self.assertEqual(dec.action, "fight")
        self.assertEqual(dec.slot, 1)  # Leer
        self.assertEqual(dec.expected_dmg, 0)

    def test_capture_strategy_throws_ball_when_low_hp(self) -> None:
        ai = bd.SharedBattleAI(compile_native=True)
        moves = bd.load_move_table(None)
        player = _mon(level=20, moves=[(33, 35)])
        foe_low = _mon(level=15, hp=10, max_hp=50, moves=[(33, 35)])
        dec = bd.choose_battle_action(player, foe_low, moves_db=moves, ai=ai, strategy="capture", is_wild=True)
        self.assertEqual(dec.action, "quick_throw")


if __name__ == "__main__":
    unittest.main()
