"""Behavior contracts for Boundless AI policy (info, hazards, switch, reveal, KO)."""
from pathlib import Path
import re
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

    int32_t hits[3] = {0};
    bai_setup_hits(hits, 40, 420, 1, bai_moves_first(1, 100, 120, 0), 2);
    assert(hits[2] == 80); /* Ice Shard beats a boosted 120 Speed user. */
    int32_t normal[3] = {0};
    bai_setup_hits(normal, 40, 33, 1, bai_moves_first(0, 100, 120, 0), 2);
    assert(normal[2] == 40);
    bai_setup_hits(normal, 36, 389, 1, 1, 2);
    assert(normal[2] == 76); /* Tackle then Sucker Punch, never two Suckers. */
    int32_t limited[3] = {0};
    bai_setup_hits(limited, 80, 420, 1, 1, 0);
    assert(!limited[2]);
    bai_setup_hits(limited, 42, 420, 1, 1, 1);
    assert(limited[2] == 42);
    bai_setup_hits(limited, 30, 33, 1, 0, 3);
    assert(limited[2] == 72);
    int32_t conditional[3] = {0};
    bai_setup_hits(conditional, 35, 389, 1, 1, 3);
    assert(!conditional[0] && conditional[2] == 35);
    bai_setup_hits(conditional, 40, 252, 1, 1, 3);
    assert(conditional[2] == 75);
    assert(bai_next_room(1, 5, 3, 349));
    assert(!bai_next_room(1, 5, 4, 349));
    assert(bai_next_room(0, 0, 0, 433));
    assert(!bai_next_room(1, 5, 1, 433));
    assert(!bai_moves_first(0, 120, 120, 1));
    assert(!bai_moves_first(-1, 100, 120, 1));
    assert(bai_moves_first(1, 150, 120, 1));
    assert(bai_priority_blocked(1, 296) && !bai_priority_blocked(0, 296));
    assert(bai_priority_blocked(1, 214) && bai_priority_blocked(1, 219));

    assert(bai_setup_speed_boost_kind(97) == BAI_SPEED_BOOST_DOUBLE); /* Agility */
    assert(bai_setup_speed_boost_kind(349) == BAI_SPEED_BOOST_PLUS_50); /* DD */
    assert(bai_setup_speed_boost_kind(872) == BAI_SPEED_BOOST_PLUS_50); /* Aqua Step */
    int speed = bai_adjust_speed_for_setup(bai_setup_speed_boost_kind(872), 100);
    assert(!bai_moves_first(0, 120, speed, 0));
    assert(bai_moves_first(0, 120, speed, 1));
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
    assert(bai_status_fails(86, 1, 1<<4, 0, 0, 0, 0));
    assert(!bai_status_fails(137, 1, 1<<4, 0, 0, 0, 0));
    assert(bai_status_fails(137, 1, 1<<12, 0, 0, 0, 0));
    assert(bai_status_fails(92, 5, 1<<8, 0, 0, 0, 0));
    assert(!bai_status_fails(92, 5, 1<<8, 0, 0, 212, 0));
    assert(bai_status_fails(92, 5, 1<<3, 0, 0, 212, 17));
    assert(bai_status_fails(261, 4, 1<<9, 0, 0, 0, 0));
    assert(bai_status_fails(261, 4, 0, 0, 0, 0, 85)); /* Heatproof */
    assert(bai_status_fails(261, 4, 0, 1, 0, 0, 0));
    assert(bai_status_fails(281, 14, 0, 5, 0, 0, 0));
    assert(bai_status_fails(281, 14, 0, 0, 1, 0, 0));
    assert(bai_status_fails(95, 2, 0, 0, 0, 0, 72));
    assert(!bai_status_fails(109, 6, 0, 5, 0, 0, 0));
    assert(bai_status_fails(109, 6, 0, 0, 1, 0, 0));
    assert(bai_status_fails(73, 18, 1<<11, 0, 0, 0, 0));
    assert(!bai_status_fails(73, 18, 0, 2, 0, 0, 0));
    assert(bai_status_fails(73, 18, 0, 0, 1, 0, 0));
    assert(bai_side_effect(33) == -1);
    unsigned moves[] = {115, 113, 219, 366, 191, 390, 446, 564};
    int effects[] = {0, 1, 2, 4, 6, 7, 8, 9};
    unsigned caps[] = {1, 1, 1, 1, 3, 2, 1, 1};
    for (unsigned i=0; i<8; ++i) {
        assert(bai_side_effect(moves[i]) == effects[i]);
        assert(!bai_side_full(effects[i], caps[i]-1));
        assert(bai_side_full(effects[i], caps[i]));
    }
    assert(!bai_grounded(541, 0, 0));
    assert(bai_grounded(541, 1, 0));
    assert(bai_grounded(278, 0, 1));
    assert(!bai_grounded(0, 0, 1));
    assert(bai_grounded(0, 1, 1));
    assert(bai_ground_hits_air(614, 541, 0));
    assert(bai_ground_hits_air(89, 541, 1));
    assert(!bai_ground_hits_air(89, 541, 0));
    assert(bai_balloon_blocks(4, 89, 541));
    assert(!bai_balloon_blocks(4, 614, 541));
    assert(!bai_balloon_blocks(4, 89, 0));
    assert(!bai_balloon_blocks(3, 89, 541));
    assert(bai_hp_power_scale(0) == 0);
    assert(bai_hp_power_scale(1) == 28);
    for (int hp = 1; hp <= 100; hp++) {
        int scale = bai_hp_power_scale(hp * 4096);
        assert(scale == (hp * 4096 + 50) / 100);
        assert(scale > (int)bai_hp_power_scale((hp - 1) * 4096));
    }
    assert(bai_hp_power_scale(101 * 4096) == 4096);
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
    def test_faq_matches_information_policy(self):
        faq = (ROOT / 'docs/unwritten/reference/BATTLE_AI_PLAYER_FAQ.md').read_text()
        for mode, detail in [('Easy', 'revealed'), ('Normal', 'match the user’s type'),
                             ('Challenge', 'full current moveset')]:
            row = next(line for line in faq.splitlines() if line.startswith(f'| {mode} |'))
            self.assertIn(detail, row)
        for claim in ('no PP', 'random rolls', 'Aqua Step', 'Trick Room',
                      'nds/payload/battle_ai.c', 'shared/battle_ai_policy.c'):
            self.assertIn(claim, faq)
        self.assertNotIn('src/ai_overhaul.c', faq)

    def test_compare_offensive_stats_uses_attack_and_sp_attack(self):
        source = (ROOT / 'nds/payload/battle_ai.c').read_text()
        start = source.index('// ops 117-119')
        end = source.index('/* OV167 IsFieldEffectActive', start)
        block = source[start:end].replace('__attribute__((section(".ai_vm"), noinline))', '').replace('__attribute__((used, section(".ai_vm")))', '')
        program = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
static int32_t mon_atk, mon_spa, last_cmp, last_l, last_r, last_off;
static int vm_idx;
static uint32_t vm_args[2] = { 0u, 22u };
#define B2_VM_Read32(vm) ((void)(vm), vm_args[vm_idx++])
#define B2_AIGetTargetMonID(ai, side) ((void)(ai), (side))
#define B2_AIGetPokeParam(ai, id) ((void)(ai), (void*)(uintptr_t)((id) + 1))
#define B2_GetBattleMonStat(m, s) ((void)(m), ((s) == 8 ? mon_atk : (s) == 10 ? mon_spa : -1))
#define B2_AIConditionalJump(vm, op, l, r, off) do { (void)(vm); last_cmp=(op); last_l=(l); last_r=(r); last_off=(off); } while (0)
''' + block + r'''
int main(void) {
    _Alignas(8) uint8_t ai[0xD0];
    memset(ai, 0, sizeof(ai));
    *(uint32_t*)(ai + 0xC4) = 1u;
    mon_atk = 130; mon_spa = 65;
    vm_idx = 0; assert(Hook_AI_Op117_AtkLtSpA(0, ai) == 1u);
    assert(last_cmp == 0 && last_l == 130 && last_r == 65 && last_off == 22);
    vm_idx = 0; assert(Hook_AI_Op118_AtkGtSpA(0, ai) == 1u);
    assert(last_cmp == 1 && last_l == 130 && last_r == 65 && last_off == 22);
    vm_idx = 0; assert(Hook_AI_Op119_AtkEqSpA(0, ai) == 1u);
    assert(last_cmp == 2 && last_l == 130 && last_r == 65 && last_off == 22);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / 'cmp_off'
            subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-x', 'c', '-', '-o', str(binary)],
                           input=program, text=True, check=True)
            subprocess.run([str(binary)], check=True)

    def test_forecast_and_bench_share_hp_and_item_rules(self):
        source = (ROOT / 'nds/payload/battle_ai.c').read_text()
        self.assertIn('bai_balloon_blocks(moveType, moveId, enemyItem)', source)
        self.assertIn('bai_balloon_blocks(moveParam[6], moveId, B2_GetBattleMonHeldItem(def)', source)
        self.assertIn('bai_balloon_blocks(', (ROOT / 'nds/payload/battle_info.c').read_text())
        self.assertRegex(source, r'MOVE_ERUPTION \|\| moveId == MOVE_WATER_SPOUT \|\| moveId == 820u\) \{\s+return bai_hp_power_scale')
        for pair in ('atk, def', 'candMon, enemyMon'):
            self.assertIn(f'get_move_power_scale(sf, {pair}, moveId,', source)

    def test_weather_ball_switch_power_scaled_once(self):
        # Exercise the actual switch and scaling expressions with a stubbed weather query.
        source = (ROOT / 'nds/payload/battle_ai.c').read_text()
        switch = source.split('// Dynamic move types', 1)[1].split('} else if (moveId == MOVE_NATURAL_GIFT)', 1)[0]
        scale = source.split('// Weather Ball: 2x in weather', 1)[1].split('}', 1)[0]
        program = '''
#include <assert.h>
#include <stdint.h>
#define B2_ServerEvent_GetWeather(sf) (sf)
enum { MOVE_WEATHER_BALL=311, TYPE_FIRE=9, TYPE_WATER=10, TYPE_ICE=14, TYPE_ROCK=5 };
static uint32_t factor(uint32_t sf, uint32_t moveId) {
''' + scale + '''
    }
    return 4096;
}
int main(void) {
    unsigned types[] = {0, 9, 10, 14, 5};
    for (unsigned sf=0; sf<=4; sf++) {
        unsigned moveId=MOVE_WEATHER_BALL, moveType=0, bp=50;
''' + switch + '''
        }
        assert(moveType == types[sf]);
        assert((bp * factor(sf, moveId) >> 12) == (sf ? 100u : 50u));
    }
}
'''
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / 'weather'
            subprocess.run(['clang', '-std=c11', '-x', 'c', '-', '-o', str(binary)],
                           input=program, text=True, check=True)
            subprocess.run([str(binary)], check=True)

    def test_conditional_power(self):
        source = (ROOT / 'nds/payload/battle_ai.c').read_text()
        enums = source[source.index('enum {'):source.index('};', source.index('ITEM_POWER_HERB')) + 2]
        status = source[source.index('// Facade excludes'):source.index('// Brine:')]
        charge = source[source.index('// SolarBeam / Solar Blade'):source.index('// 2-hit moves')]
        program = r'''
#include <assert.h>
#include "battle_ai_policy.h"
#define B2_CheckCondition(mon,cond) ((mon)==(cond))
#define B2_GetBattleMonStatus(mon) (mon)
#define active_item(sf,mon) (mon)
#define B2_ServerEvent_GetWeather(sf) (sf)
#define B2_BattleRandRange(a,b) 99
''' + enums + '''
static unsigned scale(unsigned moveId, unsigned atk, unsigned def, unsigned sf) {
    unsigned useRandomRoll = 0;
''' + status + charge + '''
    return 4096;
}
int main(void) {
    assert(scale(138,0,0,0)==0 && scale(138,0,2,0)==4096);
    assert(scale(358,0,0,0)==4096 && scale(358,0,2,0)==8192);
    for (unsigned i=0; i<=5; ++i)
        assert(scale(263,i,0,0)==((i==1 || i==4 || i==5) ? 8192 : 4096));
    unsigned moves[] = {76,669,905,130,143,800};
    for (unsigned i=0; i<6; ++i) {
        assert(scale(moves[i],271,0,0)==4096);
        assert(scale(moves[i],0,0,0)==(i<3 ? 0 : 2048));
    }
    assert(scale(76,0,0,1)==4096 && scale(669,0,0,2)==0);
    assert(scale(905,0,0,1)==0 && scale(905,0,0,2)==4096);
}
'''
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / 'conditional'
            subprocess.run(['clang', '-std=c11', '-I', str(ROOT / 'shared'), '-x', 'c', '-', '-o', str(binary)],
                           input=program, text=True, check=True)
            subprocess.run([str(binary)], check=True)

    def test_switch_hooks_with_controlled_opponents(self):
        # Compile the actual switch decisions with the overlay calls replaced.
        source = (ROOT / 'nds/payload/battle_ai.c').read_text()

        def function(name):
            start = source.index(name)
            return source[start:source.index('\n}', start) + 2]

        program = r'''
#include <stdint.h>
#include <assert.h>
#include "battle_ai_policy.h"
static uint16_t foe[180], self[180];
static int fixture_blocked, fixture_ability, fixture_move, fixture_pp, fixture_damage, fixture_revealed, fixture_mode, fixture_replacement, fixture_opps = 1;
#define B2_Server_GetServerFlow(server) (server)
typedef struct { int live, safe; } Bench;
static Bench fixture_bench = {1,1};
static int fixture_loop;
#define switch_loop(sf,mon,foe) fixture_loop
#define inspect_bench(sf,mon,foe) fixture_bench
#define B2_GetMonPos(sf,id) 0
#define B2_ExpandOpponents(sf,pos,ids) ((ids)[0]=0, (uint32_t)fixture_opps)
#define B2_GetBattleMonMoveCount(mon) 1
#define B2_GetMonID(mon) 0
static int fake_spent, asleep;
#define B2_GetTurnsOnField(mon) (((uint16_t*)(mon))[0x146/2])
#define B2_GetAdditionalConditionFlag(mon,i) fake_spent
#define B2_GetMovePP(mon,i) fixture_pp
#define B2_MoveGetID(mon,i) fixture_move
#define B2_Unselectable(client,mon,id,msg) fixture_blocked
#define B2_CheckCondition(mon,id) ((id)==2 && asleep)
#define B2_GetBattleMonStat(mon,id) fixture_ability
#define B2_GetBattleMon(sf,id) foe
#define B2_BattleRandRange(a,b) 1
#define B2_CheckIfMonToSwitchToWithSE(c,e,t) fixture_replacement
#define Hook_AI_CalcDamage(sf,a,d,m,t,r) fixture_damage
#define has_mold_breaker(mon) 0
#define ai_is_sound_or_bulletproof_blocked(m,a) ((a)==43)
#define B2_PML_MoveIsDamaging(m) ((m)!=575)
#define B2_PML_MoveGetType(m) ((m)==89 ? TYPE_GROUND : TYPE_ICE)
#define B2_ServerEvent_GetWeather(sf) 0
#define ai_opp_move_is_known(sf,mon,i,m) bai_move_is_known(fixture_mode,fixture_pp,fixture_revealed,0)
#define is_immune_by_ability(t,m,c) 0
static unsigned target_type, target_mode, move_quality, target_status, fixture_terrain, fixture_grounded = 1, fixture_cond = 1;
#define B2_AL4_GetTerrain() fixture_terrain
#define active_item(sf,mon) 0u
#define grounded_mon(mon,it) ((int)fixture_grounded)
#define B2_GetPokeType(mon) target_type
#define B2_GetBattleMonStatus(mon) target_status
#define B2_PML_MoveGetParam(move,id) ((id)==1 ? move_quality : (id)==27 ? target_mode : (id)==11 ? fixture_cond : 0)
#define B2_PokeTypePair_GetType1(pair) (pair)
#define B2_PokeTypePair_GetType2(pair) (pair)
#define B2_PokeTypePair_IsMonotype(pair) 1
#define calc_type_eff_vs_mon(t,m,a,d,g) ((t)==TYPE_ICE && (d)==TYPE_DRAGON ? 4 : 3)
''' + source[source.index('enum {'):source.index('};', source.index('MOVE_FLIP_TURN')) + 2]
        for name in ['static int attack_unavailable(', 'static int is_pivot_move(', 'static uint32_t should_switch_non_choiced(',
                     'static uint32_t converted_type(', 'static uint32_t incoming_type(',
                     'static uint32_t incoming_effectiveness(', 'static int status_wasted(']:
            program += '\n' + function(name)
        program += r'''
int main(void) {
    void *server[3] = {0}, *client = server;
    foe[7] = foe[8] = 100;
    self[0x146/2] = 3;
    target_type = TYPE_GROUND;
    move_quality = 1;
    assert(status_wasted(server, self, foe, 86, 0, 0));
    assert(!status_wasted(server, self, foe, 137, 0, 0));
    target_mode = 5; /* EnemyAll (e.g. Dark Void): wasted in Singles, not Doubles. */
    fixture_opps = 1;
    assert(status_wasted(server, self, foe, 86, 0, 0));
    fixture_opps = 2;
    assert(!status_wasted(server, self, foe, 86, 0, 0));
    fixture_opps = 1;
    target_mode = 0;
    target_type = TYPE_NORMAL;
    target_status = BAI_POISON;
    assert(status_wasted(server, self, foe, 86, 0, 0));
    move_quality = 4; /* Secondary paralysis is not the whole move. */
    assert(!status_wasted(server, self, foe, 85, 0, 0));
    target_status = 0;
    fixture_move = 881; /* Chilly Reception status pivot blocks hard switch */
    fixture_pp = fixture_replacement = 1;
    assert(!should_switch_non_choiced(&client, self, foe));
    fixture_move = MOVE_PARTING_SHOT;
    fixture_pp = fixture_replacement = 1;
    assert(!should_switch_non_choiced(&client, self, foe));
    fixture_bench.safe = 0;
    assert(should_switch_non_choiced(&client, self, foe));
    fixture_bench.live = 0;
    assert(!should_switch_non_choiced(&client, self, foe));
    fixture_bench.live = fixture_bench.safe = 1;
    fixture_blocked = 1; /* Native Taunt / Disable rejection releases the pivot veto. */
    fixture_loop = 1;
    assert(!should_switch_non_choiced(&client, self, foe));
    fixture_loop = 0;
    assert(should_switch_non_choiced(&client, self, foe));
    fixture_replacement = 0;
    assert(!should_switch_non_choiced(&client, self, foe));
    fixture_replacement = 1;
    fixture_blocked = 0;
    fixture_ability = 283;
    assert(should_switch_non_choiced(&client, self, foe));
    fixture_ability = 0;
    fixture_move = MOVE_VOLT_SWITCH;
    assert(should_switch_non_choiced(&client, self, foe));
    fixture_damage = 10;
    assert(!should_switch_non_choiced(&client, self, foe));
    fixture_blocked = 1;
    fixture_damage = 100; /* Disabled damage cannot veto a hard switch either. */
    assert(should_switch_non_choiced(&client, self, foe));

    fixture_move = 58; /* Ice Beam on a Normal-type opponent. */
    fixture_mode = BAI_DIFF_EASY;
    assert(incoming_effectiveness(0, foe, self, TYPE_DRAGON, 0, 0) == 3);
    fixture_mode = BAI_DIFF_NORMAL;
    assert(incoming_effectiveness(0, foe, self, TYPE_DRAGON, 0, 0) == 3);
    fixture_revealed = 1;
    int weak = incoming_effectiveness(0, foe, self, TYPE_DRAGON, 0, 0);
    int safe = incoming_effectiveness(0, foe, self, TYPE_NORMAL, 0, 0);
    assert(weak == 4 && safe == 3);
    assert(bai_rank_after_hazards(100,100,100,12,weak) <
           bai_rank_after_hazards(100,100,100,12,safe));
    fixture_revealed = 0;
    fixture_mode = BAI_DIFF_CHALLENGE;
    assert(incoming_effectiveness(0, foe, self, TYPE_DRAGON, 0, 0) == 4);
    fixture_pp = 0;
    assert(incoming_effectiveness(0, foe, self, TYPE_DRAGON, 0, 0) == 3);
    fixture_pp = 2;
    fixture_move = 252;
    assert(incoming_effectiveness(0, foe, self, TYPE_DRAGON, 0, 0) == 4);
    fake_spent = 1;
    assert(incoming_effectiveness(0, foe, self, TYPE_DRAGON, 0, 0) == 3);
    fixture_move = 660;
    assert(incoming_effectiveness(0, foe, self, TYPE_DRAGON, 0, 0) == 4);
    foe[0x146/2] = 1;
    assert(incoming_effectiveness(0, foe, self, TYPE_DRAGON, 0, 0) == 3);
    fixture_move = MOVE_DREAM_EATER;
    assert(incoming_effectiveness(0, foe, self, TYPE_DRAGON, 0, 0) == 3);
    asleep = 1;
    assert(incoming_effectiveness(0, foe, self, TYPE_DRAGON, 0, 0) == 4);
    fixture_move = 89;
    assert(incoming_effectiveness(0, foe, self, TYPE_NORMAL, 541, 0) == 0);
    assert(incoming_effectiveness(0, foe, self, TYPE_NORMAL, 541, 1) == 3);
    /* Misty Terrain (3) blocks status on grounded foes; Electric Terrain (1) blocks Sleep/Yawn on grounded foes */
    move_quality = 1; target_mode = 0; target_type = TYPE_NORMAL; target_status = 0;
    fixture_cond = BAI_PARALYSIS; fixture_terrain = 0; fixture_grounded = 1;
    assert(status_wasted(0, self, foe, 86, 0, 0) == 0);
    fixture_terrain = 3; /* Misty */
    assert(status_wasted(0, self, foe, 86, 0, 0) == 1);
    fixture_grounded = 0; /* Flying / Levitate not protected */
    assert(status_wasted(0, self, foe, 86, 0, 0) == 0);
    fixture_grounded = 1; fixture_terrain = 1; /* Electric Terrain */
    assert(status_wasted(0, self, foe, 86, 0, 0) == 0); /* Para still works */
    fixture_cond = BAI_SLEEP;
    assert(status_wasted(0, self, foe, 147, 0, 0) == 1); /* Sleep blocked */
    /* Custom BB2 immunities in bai_status_or_damage_blocked */
    assert(bai_status_or_damage_blocked(12, 1, 0, 0, 410, 0, 0, 0, 0) == 1); /* Thunder Fist */
    assert(bai_status_or_damage_blocked(10, 1, 0, 0, 411, 0, 0, 0, 0) == 1); /* Storm Commander */
}
'''
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / 'switch'
            subprocess.run(['clang', '-std=c11', '-Ishared', '-Inds/include', 'shared/battle_ai_policy.c',
                            '-x', 'c', '-', '-o', str(binary)], cwd=ROOT,
                           input=program, text=True, check=True)
            subprocess.run([str(binary)], check=True)

    def test_strategy_contract_coverage(self):
        doctrine = (ROOT / 'docs/nds/AI.md').read_text()
        self.assertEqual(re.findall(r'^\| AI-(\d+) \|', doctrine, re.M),
                         [f'{law:02}' for law in range(1, 15)])
        # A permanent caller could outlive the trainer overlay.
        self.assertIn('NOCROSSREFS_TO(.ai_vm .text .rodata .data)',
                      (ROOT / 'nds/payload/linker.ld').read_text())

    def test_trainer_strategy_laws(self):
        source = (ROOT / 'nds/payload/battle_ai.c').read_text()
        fixture = (ROOT / 'tests/native/battle_ai_strategy.c').read_text()
        parts = [source[source.index('// --- Types'):source.index('// --- Real Boundless Black 2 Item')]]
        helpers = ('has_mold_breaker', 'calc_type_eff_vs_mon', 'converted_type', 'active_item',
                     'grounded_mon', 'entry_cost', 'inspect_bench', 'switch_loop', 'is_pivot_move',
                     'setup_speed', 'ai_opp_move_is_known', 'surviving_hit', 'residual',
                     'setup_danger', 'Hook_AI_RecordChoice',
                     'has_reserve', 'hazardous_side', 'roost_hit',
                     'recovery', 'can_finish', 'setup_score', 'partner_score', 'strategy_score')
        vm_helpers = set(re.findall(r'^static AI_VM \w+ (\w+)\(', source, re.M))
        self.assertFalse(vm_helpers.difference(helpers), 'Add host cases for new strategy helpers')
        for name in helpers:
            start = next(line for line in source.splitlines()
                         if f' {name}(' in line and line.endswith(' {') and not line.startswith(' '))
            index = source.index(start)
            if name == 'inspect_bench':
                index = source.index('typedef struct { int live, safe')
            parts.append(source[index:source.index('\n}', index)+2])
        runtime = '\n'.join(parts)
        # Only replace the verified native VM_GetEnv call with an identity stub.
        getter = '((fn_ptr_ptr)0x020159DD)(vm)'
        self.assertEqual(runtime.count(getter), 1)
        runtime = runtime.replace(getter, 'vm')
        self.assertNotIn('B2_BattleRand', runtime)
        self.assertNotIn('B2_BtlClient', runtime)
        # Native a/1/6/9 calls opcodes 66/68/89/96/100/105 with vanilla signatures; never hijack them.
        pf = (ROOT / 'tools/nds/patch_features.py').read_text()
        for stale in ('Op46_', 'Op66_', 'Op68_', 'Op89_', 'Op96_', 'Op100_', 'Op105_'):
            self.assertNotIn(stale, pf)
        for fixed in ('Hook_AI_Op117_AtkLtSpA', 'Hook_AI_Op118_AtkGtSpA', 'Hook_AI_Op119_AtkEqSpA'):
            self.assertIn(fixed, pf)
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / 'strategy'
            subprocess.run(['clang', '-std=c11', '-Ishared', '-Inds/include', 'shared/battle_ai_policy.c',
                            '-x', 'c', '-', '-o', str(binary)], cwd=ROOT,
                           input=fixture.replace('/* INSERT_RUNTIME */', runtime), text=True, check=True)
            subprocess.run([str(binary)], check=True)

    def test_policy_contracts(self):
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / 'policy_test.c'
            binary = Path(directory) / 'policy_test'
            src.write_text(POLICY_TEST_C)
            compiled = subprocess.run([
                'clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-Ishared', '-Inds/include',
                'shared/battle_ai_policy.c', str(src), '-o', str(binary),
            ], cwd=ROOT, capture_output=True, text=True)
            if compiled.returncode != 0:
                self.fail(compiled.stderr or compiled.stdout)
            result = subprocess.run([str(binary)], check=True, capture_output=True, text=True)
            self.assertIn('PASS: Boundless AI policy contracts', result.stdout)

    def test_op81_unflagged_ally_attack_guard(self):
        source = (ROOT / 'nds/payload/battle_ai.c').read_text()
        enums = source[source.index('// --- Types'):source.index('static uint32_t g_IllusionDisguiseIdx')]
        is_opp = source[source.index('static int is_opponent_targeting_move('):source.index('\n}', source.index('static int is_opponent_targeting_move(')) + 2]
        op81_start = source.index('uint32_t Hook_AI_Op81_IfTargetIsAlly(')
        op81 = source[op81_start:source.index('\n}', op81_start) + 2]
        program = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "battle_ai_policy.h"
static int jumped;
static uint32_t cond_flag9;
#define B2_BtlSetup_GetBattleStyle(mod) 1
#define B2_GetMonID(m) 0
#define B2_Turn(sf) 0
#define B2_GetPokeType(m) 0
#define bb2_get_difficulty_mode() BAI_DIFF_NORMAL
#define B2_IsIllusionEnabled(m) 0
#define is_ally_fainted_last_turn(sf,id) 0
#define calc_type_eff_vs_mon(t,m,a,p,g) 3
#define B2_VM_Read32(vm) 0x10u
#define B2_PML_MoveGetParam(m,p) ((p)==27 ? ((m)==270u ? 2u : (m)==367u ? 1u : (m)==116u ? 7u : 0u) : 0u)
#define B2_GetAdditionalConditionFlag(m,f) ((f)==9u ? cond_flag9 : 0u)
#define B2_GetSideConditionCount(sf,s,e) 0u
#define hazardous_side(sf,a,e,b) 0
#define B2_PML_MoveIsDamaging(m) ((m)==116u ? 0u : 1u)
#define B2_PML_MoveGetType(m) 10u
#define B2_GetBattleMonStat(m,s) 0
#define converted_type(t,a) (t)
#define B2_BattleField_GetWeather() 0u
#define B2_ServerEvent_GetWeather(sf) 0u
#define bb2_ext_side_flag(s,f) 0u
#define B2_MovePriority(sf,m,a) 7
#define B2_AL4_GetTerrain() 0u
#define grounded_mon(m,it) 1
#define active_item(sf,m) 0u
#define B2_PML_MoveGetFlag(m,f) 0
#define is_powder_move(m) 0
#define B2_DoesMonHaveType(m,t) 0u
#define B2_GetBattleMonHeldItem(m) 0u
#define bai_gravity() 0
#define attack_unavailable(a,d,m) 0
#define status_wasted(sf,a,d,m,aa,da) 0
#define has_mold_breaker(m) 0
#define B2_CheckCondition(m,c) 0u
#define ai_is_sound_or_bulletproof_blocked(m,a) 0
#define strategy_score(sf,a,d,m,i) 0
#define B2_AIConditionalJump(vm,op,l,r,off) (jumped = ((op)==2 && (l)==(r)))
''' + enums + '\n' + is_opp + '\n' + op81 + r'''
static int32_t run_case(uint32_t ai_flags, uint8_t script_idx, uint8_t atk_pos, uint8_t def_pos, uint16_t move_id) {
    _Alignas(8) uint8_t ai[0xD0];
    static uint8_t dummy_mon[8];
    memset(ai, 0, sizeof(ai));
    ai[1] = 2; /* slot 2 */
    *(uint16_t*)(ai + 2) = move_id;
    *(int32_t*)(ai + 4 + 2 * 4) = 100;
    *(int32_t*)(ai + 0x14 + 2 * 4) = 100;
    *(uint32_t*)(ai + 0x40) = ai_flags;
    ai[0x45] = script_idx;
    ai[0x94] = atk_pos;
    ai[0x95] = def_pos;
    *(void**)(ai + 0xBC) = dummy_mon;
    *(void**)(ai + 0xC0) = dummy_mon;
    jumped = -1;
    Hook_AI_Op81_IfTargetIsAlly(0, ai);
    return *(int32_t*)(ai + 4 + 2 * 4);
}
int main(void) {
    /* Unflagged trainer (0x07) evaluating ally with Aqua Jet (453): penalized below 100 so OV170 rejects ally. */
    assert(run_case(0x07u, 0, 2, 0, 453u) == 80 && jumped == 1);
    /* Self-targeting move (Focus Energy 116, target=7) is also penalized on the un-scored ally slot. */
    assert(run_case(0x07u, 0, 2, 0, 116u) == 80 && jumped == 1);
    /* Ally-support moves (Helping Hand 270 target=2, Acupressure 367 target=1) are left untouched. */
    assert(run_case(0x07u, 0, 2, 0, 270u) == 100 && jumped == 1);
    assert(run_case(0x07u, 0, 2, 0, 367u) == 100 && jumped == 1);
    /* Properly flagged multi/double trainer (0x87) delegates ally scoring to native script 7 (a/1/6/9[7]). */
    assert(run_case(0x87u, 0, 2, 0, 453u) == 100 && jumped == 1);
    /* Non-Basic script does not double-penalize. */
    assert(run_case(0x07u, 1, 2, 0, 453u) == 100 && jumped == 1);
    /* Focus Energy vs foe: allowed when flag 9 is clear, penalized (-20) when already active. */
    cond_flag9 = 0u;
    assert(run_case(0x07u, 0, 1, 0, 116u) == 100 && jumped == 0);
    cond_flag9 = 1u;
    assert(run_case(0x07u, 0, 1, 0, 116u) == 80 && jumped == 0);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / 'op81_ally'
            subprocess.run(['clang', '-std=c11', '-Ishared', '-Inds/include', 'shared/battle_ai_policy.c',
                            '-x', 'c', '-', '-o', str(binary)], cwd=ROOT,
                           input=program, text=True, check=True)
            subprocess.run([str(binary)], check=True)

    def test_setup_status_and_id_contracts(self):
        probe = r'''
#include <assert.h>
#include "battle_ai_strategy.h"
int main(void) {
    /* Coil (489) boosts Def; Hone Claws (468) boosts Atk only (no Def). */
    assert(bai_defense_delta(489, 0, 0, 0) == 1 && bai_defense_delta(489, 1, 0, 0) == 0);
    assert(bai_defense_delta(468, 0, 0, 0) == 0 && bai_defense_delta(468, 1, 0, 0) == 0);
    assert(bai_defense_delta(538, 0, 0, 0) == 3 && bai_defense_delta(837, 0, 0, 0) == 1);
    assert(bai_setup_mask(489) == 6 && bai_setup_mask(468) == 2);
    assert(bai_setup_mask(837) == 38 && bai_setup_mask(882) == 34);
    assert(bai_setup_mask(868) == 42 && bai_setup_mask(748) == 62);
    assert(bai_setup_speed_boost_kind(868) == BAI_SPEED_BOOST_DOUBLE);
    assert(bai_setup_speed_boost_kind(837) == BAI_SPEED_BOOST_PLUS_50);
    assert(bai_setup_speed_boost_kind(882) == BAI_SPEED_BOOST_PLUS_50);
    /* Modern status-immune abilities in bai_status_fails */
    assert(bai_status_fails(261, BAI_BURN, 0, 0, 0, 0, 272) == 1);      /* Purifying Salt */
    assert(bai_status_fails(92, BAI_POISON, 0, 0, 0, 0, 213) == 1);     /* Comatose */
    assert(bai_status_fails(147, BAI_SLEEP, 0, 0, 0, 0, 175) == 1);     /* Sweet Veil */
    assert(bai_status_fails(261, BAI_BURN, 0, 0, 0, 0, 199) == 1);      /* Water Bubble */
    assert(bai_status_fails(261, BAI_BURN, 0, 0, 0, 0, 270) == 1);      /* Thermal Exchange */
    assert(bai_status_fails(92, BAI_POISON, 0, 0, 0, 0, 257) == 1);     /* Pastel Veil */
    assert(bai_status_fails(86, BAI_PARALYSIS, 0, 0, 0, 0, 199) == 0);  /* Water Bubble is NOT para-immune */
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / 'setup_status'
            subprocess.run([
                'clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-Ishared', '-Inds/include',
                'shared/battle_ai_policy.c', '-x', 'c', '-', '-o', str(binary),
            ], cwd=ROOT, input=probe, text=True, check=True)
            subprocess.run([str(binary)], check=True)

    def test_c_ai_commented_ids_match_rom(self):
        rom_path = ROOT / 'build/nds/unwritten_base.nds'
        if not rom_path.exists():
            rom_path = ROOT / 'build/nds/bb2_vol1.nds'
        if not rom_path.exists():
            self.skipTest('Compiled ROM not present')
        import ndspy.rom
        from tools.unwritten.base_lib import BB2Lookup, norm_key
        lut = BB2Lookup(ndspy.rom.NintendoDSRom.fromFile(str(rom_path)))
        # Verify every inline `NNNu /* MoveOrAbil */` and `case NNN: ... /* Names */` in AI headers/policy
        strat = (ROOT / 'shared/battle_ai_strategy.h').read_text()
        for line in strat.splitlines():
            m = re.search(r'/\*\s*([^*]+?)\s*\*/', line)
            if not m:
                continue
            names = [norm_key(x) for x in m.group(1).split(',') if x.strip()]
            cases = [int(x) for x in re.findall(r'(?:case|move\s*==)\s*(\d+)', line)]
            if cases and len(cases) == len(names):
                for mid, expected in zip(cases, names):
                    actual = norm_key(lut.move_names[mid])
                    self.assertEqual(actual, expected, f'shared/battle_ai_strategy.h mismatch: ID {mid} is {lut.move_names[mid]!r}, comment says {expected!r}')
        # Verify all inline `NNNu /* MoveName */` literals in nds/payload/battle_ai.c
        ai_c = (ROOT / 'nds/payload/battle_ai.c').read_text()
        for mid_s, label in re.findall(r'\b(\d{2,3})u\s*/\*\s*([A-Z][A-Za-z0-9 \-\']+?)\s*\*/', ai_c):
            mid = int(mid_s)
            nk = norm_key(label)
            if nk in ('widelens',):
                self.assertEqual(norm_key(lut.item_names[mid]), nk)
            elif mid < len(lut.move_names) and norm_key(lut.move_names[mid]) == nk:
                continue
            elif mid < len(lut.ability_names) and norm_key(lut.ability_names[mid]) == nk:
                continue
            else:
                self.fail(f'nds/payload/battle_ai.c ID {mid}u /* {label} */ matches neither move ({lut.move_names[mid] if mid < len(lut.move_names) else "?"}) nor ability ({lut.ability_names[mid] if mid < len(lut.ability_names) else "?"})')

if __name__ == '__main__':
    unittest.main()
