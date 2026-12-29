"""Behavior contracts for Boundless AI policy (info, hazards, switch, reveal, KO)."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]

POLICY_TEST_C = r'''
#include <assert.h>
#include <stdio.h>
#include "battle_ai_policy.h"

static void test_info_policy(void) {
    assert(!bai_move_is_known(BAI_DIFF_EASY, 0, 1, 1));
    assert(bai_move_is_known(BAI_DIFF_EASY, 5, 1, 0));
    assert(!bai_move_is_known(BAI_DIFF_EASY, 5, 0, 1));
    assert(bai_move_is_known(BAI_DIFF_NORMAL, 5, 0, 1));
    assert(!bai_move_is_known(BAI_DIFF_NORMAL, 5, 0, 0));
    assert(bai_move_is_known(BAI_DIFF_CHALLENGE, 5, 0, 0));
    assert(!bai_move_is_known(BAI_DIFF_CHALLENGE, 0, 0, 0));
}

static void test_hazards(void) {
    assert(bai_hazard_damage(100, 3, 0, 1, 1) == 0); /* Boots */
    assert(bai_hazard_damage(100, 3, 0, 1, 0) == ((100 * 4) >> 5)); /* 1x SR */
    assert(bai_hazard_damage(100, 4, 0, 1, 0) == ((100 * 8) >> 5)); /* 2x SR */
    assert(bai_hazard_damage(100, 5, 0, 1, 0) == ((100 * 16) >> 5)); /* 4x SR */
    assert(bai_hazard_damage(100, 3, 1, 1, 0) == ((100 * 4) >> 5) + (100 >> 3));
    assert(bai_hazard_damage(100, 0, 2, 1, 0) == ((100 * 43) >> 8));
    assert(bai_hazard_damage(100, 0, 3, 1, 0) == (100 >> 2));
    assert(bai_hazard_damage(100, 0, 3, 0, 0) == 0); /* ungrounded spikes */
    assert(bai_hazard_damage(1, 3, 0, 1, 0) == 1); /* min 1 SR chip */

    uint16_t lethal = bai_rank_after_hazards(40, 20, 100, 25, 3);
    uint16_t support = bai_rank_after_hazards(0, 80, 100, 10, 3);
    uint16_t survivor = bai_rank_after_hazards(40, 80, 100, 10, 3);
    uint16_t low_hp = bai_rank_after_hazards(40, 30, 100, 10, 3);
    assert(lethal == 1);
    assert(support == 2);
    assert(survivor >= 3);
    assert(lethal < support);
    assert(support < survivor);
    assert(low_hp < survivor); /* hazard chip down-ranks offense */
}

static void test_eligibility(void) {
    assert(bai_status_or_damage_blocked(11, 0, 0, 0, 157, 0, 0, 0, 0)); /* Sap Sipper status */
    assert(bai_status_or_damage_blocked(11, 0, 1, 0, 0, 1, 0, 0, 0)); /* powder vs Grass */
    assert(bai_status_or_damage_blocked(11, 0, 1, 0, 142, 0, 0, 0, 0)); /* Overcoat powder */
    assert(!bai_status_or_damage_blocked(11, 0, 0, 0, 157, 0, 1, 0, 0)); /* Mold Breaker */
    assert(!bai_status_or_damage_blocked(11, 0, 0, 0, 157, 0, 0, 1, 0)); /* Gastro Acid */
    assert(bai_status_or_damage_blocked(0, 0, 0, 0, 283, 0, 0, 0, 0)); /* Good as Gold */
    assert(!bai_status_or_damage_blocked(0, 1, 0, 0, 283, 0, 0, 0, 0)); /* GaG ignores damage */
    assert(bai_status_or_damage_blocked(0, 1, 0, 1, 219, 0, 0, 0, 0)); /* Dazzling priority */
    assert(bai_status_or_damage_blocked(4, 1, 0, 0, 26, 0, 0, 0, 0)); /* Levitate damage */
    assert(!bai_status_or_damage_blocked(4, 0, 0, 0, 26, 0, 0, 0, 0)); /* Levitate status OK */
    assert(bai_status_or_damage_blocked(4, 0, 0, 0, 297, 0, 0, 0, 0)); /* Earth Eater status */
    assert(bai_status_or_damage_blocked(12, 0, 0, 0, 78, 0, 0, 0, 0)); /* Motor Drive */
    assert(bai_apply_immunity_score_penalty(15, 1) == 0);
    assert(bai_apply_immunity_score_penalty(30, 1) == 10);
    assert(bai_apply_immunity_score_penalty(30, 0) == 30);
    assert(!bai_unflagged_ally_penalize_target(1)); /* UserOrAlly (Acupressure) */
    assert(!bai_unflagged_ally_penalize_target(2)); /* Ally (Helping Hand) */
    assert(bai_unflagged_ally_penalize_target(0));  /* Selected */
    assert(bai_unflagged_ally_penalize_target(7));  /* Self (Focus Energy) */
    assert(bai_unflagged_ally_penalize_target(10)); /* Field */
    assert(bai_unflagged_ally_penalize_target(12)); /* UserSide */
}

static void test_pivots_and_switches(void) {
    /* Exhausted U-turn does not block a hard switch. */
    assert(!bai_usable_pivot_blocks_hard_switch(1, 0, 0, 50));
    /* Damaging pivot with damage blocks hard switch. */
    assert(bai_usable_pivot_blocks_hard_switch(1, 5, 0, 10));
    /* Damaging pivot into immunity does not block. */
    assert(!bai_usable_pivot_blocks_hard_switch(1, 5, 0, 0));
    /* Baton Pass / Parting Shot with PP always blocks. */
    assert(bai_usable_pivot_blocks_hard_switch(1, 5, 1, 0));
    assert(!bai_usable_pivot_blocks_hard_switch(0, 5, 0, 10));

    assert(bai_walled_switch_tier(9, 100) == BAI_WALL_SOFT);   /* <10% */
    assert(bai_walled_switch_tier(15, 100) == BAI_WALL_MED);   /* <~16.7% */
    assert(bai_walled_switch_tier(24, 100) == BAI_WALL_MILD);  /* <25% */
    assert(bai_walled_switch_tier(30, 100) == BAI_WALL_STAY);

    assert(!bai_walled_switch_roll_ok(BAI_WALL_SOFT, 0, 1)); /* need turns */
    assert(bai_walled_switch_roll_ok(BAI_WALL_SOFT, 1, 13)); /* <= 1*4+9 */
    assert(!bai_walled_switch_roll_ok(BAI_WALL_SOFT, 1, 14));
    assert(!bai_walled_switch_roll_ok(BAI_WALL_MED, 2, 1));
    assert(bai_walled_switch_roll_ok(BAI_WALL_MED, 3, 7)); /* < 3+5 */

    assert(bai_choiced_switch_desire(0, 100, 100) == BAI_SWITCH_IF_REPLACEMENT);
    assert(bai_choiced_switch_desire(60, 100, 100) == BAI_SWITCH_STAY); /* 2HKO */
    assert(bai_choiced_switch_desire(10, 100, 100) == BAI_SWITCH_IF_REPLACEMENT);
    assert(bai_choiced_switch_desire(20, 100, 100) == BAI_SWITCH_ROLL_75);
    assert(bai_choiced_switch_desire(33, 100, 100) == BAI_SWITCH_ROLL_60);
    assert(bai_choiced_switch_desire(40, 100, 100) == BAI_SWITCH_STAY);
}

static void test_ko_and_setup_speed(void) {
    assert(bai_move_kos_defender(50, 50));
    assert(bai_move_kos_defender(51, 50));
    assert(!bai_move_kos_defender(49, 50));
    assert(!bai_move_kos_defender(50, 0));
    /* Opcode 96 direction: AI attack vs defender HP (not swapped). */
    assert(bai_move_kos_defender(80, 70));
    assert(!bai_move_kos_defender(70, 80));

    assert(bai_moves_first(0, 120, 100, 0));
    assert(!bai_moves_first(0, 120, 100, 1));
    assert(bai_moves_first(1, 100, 120, 0));

    assert(bai_setup_speed_boost_kind(97) == BAI_SPEED_BOOST_DOUBLE); /* Agility */
    assert(bai_setup_speed_boost_kind(349) == BAI_SPEED_BOOST_PLUS_50); /* DD */
    assert(bai_setup_speed_boost_kind(33) == BAI_SPEED_BOOST_NONE);
    assert(bai_adjust_speed_for_setup(BAI_SPEED_BOOST_DOUBLE, 100) == 200);
    assert(bai_adjust_speed_for_setup(BAI_SPEED_BOOST_PLUS_50, 100) == 150);
}

static void test_disguise_multihit(void) {
    assert(bai_multihit_scale_vs_disguise(0x2000, 2, 1, 0) == 0x1000);
    assert(bai_multihit_scale_vs_disguise(0x3000, 3, 1, 0) == 0x2000);
    assert(bai_multihit_scale_vs_disguise(0x2000, 2, 1, 1) == 0x2000); /* Mold Breaker */
    assert(bai_multihit_scale_vs_disguise(0x2000, 2, 0, 0) == 0x2000); /* already broken */
    assert(bai_multihit_scale_vs_disguise(0x1000, 1, 1, 0) == 0x1000);
}

static void test_reveal_memory(void) {
    BaiRevealState st;
    bai_reveal_reset(&st);

    /* Observe Earthquake (89); Easy only knows revealed IDs. */
    assert(bai_reveal_observe(&st, 0x1000, 0, 89, 89));
    assert(bai_move_is_known(BAI_DIFF_EASY, 5, 1, 0));
    assert(!bai_reveal_observe(&st, 0x1000, 0, 89, 57)); /* Surf not revealed */
    assert(bai_reveal_observe(&st, 0x1000, 0, 57, 57)); /* now Surf is */

    /* Transform/Mimic/Sketch: exact IDs — knowing 89 does not grant slot-based 33. */
    assert(!bai_reveal_observe(&st, 0x1000, 0, 0, 33));

    /* New battle key clears memory even if address reuse is simulated. */
    assert(!bai_reveal_observe(&st, 0x2000, 0, 0, 89));
    assert(bai_reveal_observe(&st, 0x2000, 0, 89, 89));

    /* Global reset clears BSS state used by runtime hooks. */
    assert(bai_reveal_observe(ai_reveal_state(), 0x3000, 1, 100, 100));
    ai_reset_revealed_moves();
    assert(ai_reveal_state()->battle_key == 0);
    assert(!bai_reveal_observe(ai_reveal_state(), 0x3000, 1, 0, 100));
}

int main(void) {
    test_info_policy();
    test_hazards();
    test_eligibility();
    test_pivots_and_switches();
    test_ko_and_setup_speed();
    test_disguise_multihit();
    test_reveal_memory();
    puts("PASS: Boundless AI policy contracts");
    return 0;
}
'''


class BattleAIPolicyTests(unittest.TestCase):
    def test_policy_contracts(self):
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / 'policy_test.c'
            binary = Path(directory) / 'policy_test'
            src.write_text(POLICY_TEST_C)
            compiled = subprocess.run([
                'clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-Ishared', '-Icompat/boundless-b2/src',
                'shared/battle_ai_policy.c', str(src), '-o', str(binary),
            ], cwd=ROOT, capture_output=True, text=True)
            if compiled.returncode != 0:
                self.fail(compiled.stderr or compiled.stdout)
            result = subprocess.run([str(binary)], check=True, capture_output=True, text=True)
            self.assertIn('PASS: Boundless AI policy contracts', result.stdout)


if __name__ == '__main__':
    unittest.main()
