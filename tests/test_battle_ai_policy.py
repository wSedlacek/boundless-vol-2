"""Behavior contracts for Boundless AI policy (info filter, hazards, eligibility)."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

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
    /* rock_eff 3 => 1x SR = max/8; 1 spike layer = max/8 */
    assert(bai_hazard_damage(100, 3, 1, 1, 0) == ((100 * 4) >> 5) + (100 >> 3));
    assert(bai_hazard_damage(100, 0, 3, 0, 0) == 0); /* ungrounded spikes */
    assert(bai_rank_after_hazards(40, 20, 100, 25, 3) == 1); /* lethal */
    assert(bai_rank_after_hazards(0, 80, 100, 10, 3) == 2); /* support survivor */
    assert(bai_rank_after_hazards(40, 80, 100, 10, 3) >= 3);
}

static void test_eligibility(void) {
    assert(bai_status_or_damage_blocked(11, 0, 0, 0, 157, 0, 0, 0, 0)); /* Sap Sipper */
    assert(bai_status_or_damage_blocked(11, 0, 1, 0, 0, 1, 0, 0, 0)); /* powder vs Grass */
    assert(!bai_status_or_damage_blocked(11, 0, 0, 0, 157, 0, 1, 0, 0)); /* Mold Breaker */
    assert(bai_status_or_damage_blocked(0, 0, 0, 0, 283, 0, 0, 0, 0)); /* Good as Gold */
    assert(bai_status_or_damage_blocked(0, 1, 0, 1, 219, 0, 0, 0, 0)); /* Dazzling priority */
}

int main(void) {
    test_info_policy();
    test_hazards();
    test_eligibility();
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
            subprocess.run([
                'clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-Isrc',
                'src/battle_ai_policy.c', str(src), '-o', str(binary),
            ], cwd=ROOT, check=True, capture_output=True, text=True)
            result = subprocess.run([str(binary)], check=True, capture_output=True, text=True)
            self.assertIn('PASS: Boundless AI policy contracts', result.stdout)


if __name__ == '__main__':
    unittest.main()
