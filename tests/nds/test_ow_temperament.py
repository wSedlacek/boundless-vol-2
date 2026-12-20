"""Overworld temperament audit (data/ow_temperament.json -> nds/include/ow_temperament.h) and the
chase rule in nds/payload/overworld_qol.c. ROM-free."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.nds import ow_temperament as ot  # noqa: E402

DOC = json.loads((ROOT / 'data' / 'ow_temperament.json').read_text(encoding='utf-8'))
BY_DEX = {row['dex']: row for row in DOC['species']}


class TemperamentDataTests(unittest.TestCase):
    def test_header_matches_json(self):
        header = (ROOT / 'nds' / 'include' / 'ow_temperament.h').read_text(encoding='utf-8')
        self.assertEqual(header, ot.render_header(ot.tiers_from_json()),
                         'nds/include/ow_temperament.h is stale; run tools/nds/ow_temperament.py')

    def test_every_species_once(self):
        self.assertEqual(sorted(BY_DEX), list(range(1, 1026)))
        self.assertEqual(len({row['sid'] for row in DOC['species']}), 1025)

    def test_legendaries_never_chase(self):
        for dex in ot.SPECIAL:
            self.assertEqual(BY_DEX[dex]['tier'], 'calm', BY_DEX[dex]['name'])

    def test_every_wild_species_was_reviewed(self):
        unreviewed = [row['name'] for row in DOC['species'] if row['wild'] and row['source'] == 'evidence']
        self.assertEqual(unreviewed, [])

    def test_known_temperaments(self):
        expect = {130: 'ferocious', 445: 'ferocious', 143: 'calm', 113: 'calm', 79: 'calm',
                  63: 'timid', 767: 'timid', 280: 'timid', 133: 'shy', 25: 'shy', 504: 'shy',
                  16: 'wary', 263: 'wary', 819: 'wary',
                  509: 'territorial', 510: 'aggressive', 610: 'territorial', 611: 'aggressive',
                  612: 'ferocious', 447: 'territorial', 448: 'aggressive', 355: 'aggressive'}
        for dex, tier in expect.items():
            self.assertEqual(BY_DEX[dex]['tier'], tier, BY_DEX[dex]['name'])


class ChaseRuleTests(unittest.TestCase):
    def test_lookup_and_level_rule_in_c(self):
        source = (ROOT / 'nds' / 'payload' / 'overworld_qol.c').read_text(encoding='utf-8')
        rule = source[source.index('static const uint8_t s_ow_tier_sight'):source.index('// Level of the first party')]
        rule += source[source.index('static int32_t ow_slot_reaction'):source.index('// Can the encounter')]
        # Pick a PID whose hash gives bias == 0, sight delta == 0 (sv in {1, 2}),
        # and high upper byte (>= 0xF0) so baseline boundary tests do not roll base-aggro.
        neutral_pid = None
        for pid in range(1, 50000):
            h = (pid ^ (pid >> 16)) & 0xFFFFFFFF
            h = (h * 0x45D9F3B) & 0xFFFFFFFF
            h = (h ^ (h >> 16)) & 0xFFFFFFFF
            bias = (h & 3) + ((h >> 2) & 3) - 3
            sv = (h >> 4) & 3
            if bias == 0 and sv in (1, 2) and (h >> 24) >= 0xF0:
                neutral_pid = pid
                break
        self.assertIsNotNone(neutral_pid)
        cases = []
        for dex, level, lead, repel, want in [
            # Aggressive tiers: chase & outleveled intimidation (repel off, non-defiant PID)
            (130, 20, 35, 0, 5), (130, 20, 36, 0, 0), (130, 20, 60, 0, 0),   # ferocious: chases -15, never flees
            (510, 20, 27, 0, 4), (510, 20, 28, 0, 0), (510, 20, 40, 0, -4),  # aggressive: chases -7, flees at +20
            (509, 20, 23, 0, 3), (509, 20, 24, 0, 0), (509, 20, 32, 0, -3),  # territorial: chases -3, flees at +12
            # Calm: never chases, never flees without Repel
            (143, 50, 1, 0, 0), (143, 1, 50, 0, 0),
            # Fearful inverse tiers
            (819, 20, 24, 0, 0), (819, 20, 25, 0, -3),                       # wary: flees at +5
            (133, 20, 20, 0, 0), (133, 20, 21, 0, -4),                       # shy: flees at +1
            (63,  20, 15, 0, -5), (63, 20, 14, 0, 0),                        # timid: flees at -5 (even weaker leads)
            # Repel ON: any spawn strictly lower-level than lead flees (even calm & ferocious)
            (130, 19, 20, 1, -5), (130, 20, 20, 1, 5), (130, 25, 20, 1, 5),  # ferocious
            (510, 19, 20, 1, -4), (510, 20, 20, 1, 4),                       # aggressive
            (509, 19, 20, 1, -3), (509, 20, 20, 1, 3),                       # territorial
            (143, 19, 20, 1, -3), (143, 20, 20, 1, 0),                       # calm
            (819, 19, 20, 1, -3), (819, 20, 20, 1, 0),                       # wary
            (133, 19, 20, 1, -4), (133, 20, 20, 1, 0),                       # shy
            (63,  19, 20, 1, -5),                                            # timid
        ]:
            cases.append(f'    check({BY_DEX[dex]["sid"]}u, {level}u, {lead}u, {repel}u, {neutral_pid}u, {want});')
        # Also verify PID noise, higher-tier base aggression decay + nonzero floor, and Repel override across PIDs
        shy_sid = BY_DEX[133]['sid']
        ter_sid = BY_DEX[509]['sid']
        agg_sid = BY_DEX[510]['sid']
        fer_sid = BY_DEX[130]['sid']
        calm_sid = BY_DEX[143]['sid']
        noise_check = f'''
    int flee_cnt = 0, calm_cnt = 0;
    for (uint32_t p = 1u; p <= 256u; ++p) {{
        int32_t r = eval({shy_sid}u, 20u, 20u, 0u, p);
        if (r < 0) flee_cnt++; else if (r == 0) calm_cnt++;
    }}
    if (flee_cnt == 0 || calm_cnt == 0) {{
        printf("expected PID noise mix near boundary, got flee=%d calm=%d\\n", flee_cnt, calm_cnt);
        exit(1);
    }}
    // Higher-tier base aggression: strictly fewer chasers as level gap grows, never hits 0 even at Lv1 vs Lv100.
    int agg_10 = count_chase({agg_sid}u, 20u, 30u, 0u, 4096u);
    int agg_25 = count_chase({agg_sid}u, 20u, 45u, 0u, 4096u);
    int agg_50 = count_chase({agg_sid}u, 20u, 70u, 0u, 4096u);
    int agg_99 = count_chase({agg_sid}u,  1u, 100u, 0u, 4096u);
    if (!(agg_10 > agg_25 && agg_25 > agg_50 && agg_50 > agg_99 && agg_99 > 0)) {{
        printf("expected strictly decreasing nonzero aggressive chase counts: %d %d %d %d\\n", agg_10, agg_25, agg_50, agg_99);
        exit(1);
    }}
    int fer_20 = count_chase({fer_sid}u, 20u, 40u, 0u, 4096u);
    int fer_40 = count_chase({fer_sid}u, 20u, 60u, 0u, 4096u);
    int fer_60 = count_chase({fer_sid}u, 20u, 80u, 0u, 4096u);
    int fer_99 = count_chase({fer_sid}u,  1u, 100u, 0u, 4096u);
    if (!(fer_20 > fer_40 && fer_40 > fer_60 && fer_60 > fer_99 && fer_99 > agg_99)) {{
        printf("expected strictly decreasing nonzero ferocious chase counts > aggressive: %d %d %d %d (agg_99=%d)\\n",
               fer_20, fer_40, fer_60, fer_99, agg_99);
        exit(1);
    }}
    // Territorial stays 0% chase when heavily outleveled (base floor is higher tiers only).
    if (count_chase({ter_sid}u, 20u, 40u, 0u, 4096u) != 0) {{
        printf("expected territorial to stop chasing at +20 levels\\n");
        exit(1);
    }}
    // Repel ON: zero lower-level spawns chase (even ferocious across all PIDs), and all lower-level spawns flee.
    const uint32_t repel_sids[5] = {{ {shy_sid}u, {calm_sid}u, {ter_sid}u, {agg_sid}u, {fer_sid}u }};
    for (int t = 0; t < 5; ++t) {{
        for (uint32_t p = 1u; p <= 512u; ++p) {{
            int32_t r_low = eval(repel_sids[t], 19u, 20u, 1u, p);
            if (r_low >= 0) {{
                printf("expected Repel to force flee for sid=%u L19 vs L20 pid=%u, got %d\\n", repel_sids[t], p, r_low);
                exit(1);
            }}
            int32_t r_eq_on  = eval(repel_sids[t], 20u, 20u, 1u, p);
            int32_t r_eq_off = eval(repel_sids[t], 20u, 20u, 0u, p);
            if (r_eq_on != r_eq_off) {{
                printf("expected Repel to leave equal-level sid=%u untouched: %d vs %d\\n", repel_sids[t], r_eq_on, r_eq_off);
                exit(1);
            }}
        }}
    }}
    // Verify chase speed & temperament scaling (neutral PID jitter: ((h>>12)&7)==3 -> 0x3000)
    uint32_t wk = 0;
    uint8_t slow_t = ow_move_pace(5u, 20u, 0x3000u, 0u, 1u, &wk);
    if (wk != 12u || slow_t != 9u) {{ printf("slow pace %u/%u\\n", wk, slow_t); exit(1); }}
    uint8_t norm_t = ow_move_pace(5u, 75u, 0x3000u, 0u, 1u, &wk);
    if (wk != 16u || norm_t != 7u) {{ printf("norm pace %u/%u\\n", wk, norm_t); exit(1); }}
    uint8_t fast_t = ow_move_pace(5u, 125u, 0x3000u, 0u, 1u, &wk);
    if (wk != 20u || fast_t != 2u) {{ printf("fast pace %u/%u\\n", wk, fast_t); exit(1); }}
    uint8_t fer_t  = ow_move_pace(6u, 112u, 0x3000u, 0u, 1u, &wk);
    uint8_t ter_t  = ow_move_pace(4u, 112u, 0x3000u, 0u, 1u, &wk);
    if (fer_t >= ter_t) {{ printf("ferocious should chase harder than territorial: %u vs %u\\n", fer_t, ter_t); exit(1); }}
'''
        program = ('#include <stdint.h>\n#include <stdio.h>\n#include <stdlib.h>\n'
                   f'#include "{ROOT / "nds" / "include" / "ow_temperament.h"}"\n' + rule + r'''
static int32_t eval(uint32_t species, uint32_t level, uint32_t lead, uint32_t repel, uint32_t pid) {
    uint8_t slot[0x24] = {0};
    slot[0x10] = (uint8_t)species; slot[0x11] = (uint8_t)(species >> 8);
    slot[0x14] = (uint8_t)level;
    slot[0x1C] = (uint8_t)pid; slot[0x1D] = (uint8_t)(pid >> 8);
    slot[0x1E] = (uint8_t)(pid >> 16); slot[0x1F] = (uint8_t)(pid >> 24);
    return ow_slot_reaction(slot, lead, repel);
}
static int count_chase(uint32_t species, uint32_t level, uint32_t lead, uint32_t repel, uint32_t n) {
    int c = 0;
    for (uint32_t p = 1u; p <= n; ++p) {
        if (eval(species, level, lead, repel, p) > 0) c++;
    }
    return c;
}
static void check(uint32_t species, uint32_t level, uint32_t lead, uint32_t repel, uint32_t pid, int32_t want) {
    int32_t got = eval(species, level, lead, repel, pid);
    if (got != want) { printf("species %u L%u vs lead L%u (repel=%u): react %d, want %d\n", species, level, lead, repel, got, want); exit(1); }
}
int main(void) {
''' + '\n'.join(cases) + noise_check + '\n    return 0;\n}\n')
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / 'rule'
            subprocess.run(['cc', '-std=c11', '-x', 'c', '-', '-o', exe], input=program, text=True, check=True)
            subprocess.run([exe], check=True)


class OwInteractRuleTests(unittest.TestCase):
    def test_shared_ow_interact_helpers(self):
        program = f'''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "{ROOT / "shared" / "ow_interact.h"}"

static void expect_eq(const char *name, uint32_t got, uint32_t want) {{
    if (got != want) {{
        printf("FAIL %s: got=%u want=%u\\n", name, got, want);
        exit(1);
    }}
}}

int main(void) {{
    uint8_t buf = 0;

    /* 1. Idle A-press triggers immediately and clears buffer. */
    expect_eq("idle_a", ow_interact_a_step(1u, 1u, OW_PLAYER_MOVE_NONE, OW_PLAYER_OBSERVE_NONE, 0u, &buf), 1u);
    expect_eq("idle_buf", buf, 0u);

    /* 2. Mid-turn (GRID_STATE_TURN with observe=MOVING) accepts A immediately even when vanillaA=0. */
    expect_eq("turn_a", ow_interact_a_step(1u, 0u, OW_PLAYER_MOVE_TURN, OW_PLAYER_OBSERVE_MOVING, 0u, &buf), 1u);
    expect_eq("turn_buf", buf, 0u);

    /* 3. Same-frame DIR+A (pendingTurn=1) defers by 1 tick even when idle (vanillaA=1), then fires once. */
    expect_eq("same_frame_t0", ow_interact_a_step(1u, 1u, OW_PLAYER_MOVE_NONE, OW_PLAYER_OBSERVE_NONE, 1u, &buf), 0u);
    expect_eq("same_frame_buf", buf, OW_INTERACT_A_BUF_TICKS - 1u);
    expect_eq("same_frame_t1", ow_interact_a_step(0u, 0u, OW_PLAYER_MOVE_TURN, OW_PLAYER_OBSERVE_MOVING, 0u, &buf), 1u);
    expect_eq("same_frame_cleared", buf, 0u);
    expect_eq("same_frame_t2", ow_interact_a_step(0u, 0u, OW_PLAYER_MOVE_TURN, OW_PLAYER_OBSERVE_MOVING, 0u, &buf), 0u);

    /* 4. Mid-step early A buffers across moving ticks and fires on observe=END. */
    expect_eq("step_a_t0", ow_interact_a_step(1u, 0u, OW_PLAYER_MOVE_STEP, OW_PLAYER_OBSERVE_MOVING, 0u, &buf), 0u);
    expect_eq("step_a_t1", ow_interact_a_step(0u, 0u, OW_PLAYER_MOVE_STEP, OW_PLAYER_OBSERVE_MOVING, 0u, &buf), 0u);
    expect_eq("step_a_end", ow_interact_a_step(0u, 0u, OW_PLAYER_MOVE_STEP, OW_PLAYER_OBSERVE_END, 0u, &buf), 1u);
    expect_eq("step_a_cleared", buf, 0u);

    /* 5. Buffered A expires after OW_INTERACT_A_BUF_TICKS moving ticks without firing. */
    expect_eq("exp_start", ow_interact_a_step(1u, 0u, OW_PLAYER_MOVE_STEP, OW_PLAYER_OBSERVE_MOVING, 0u, &buf), 0u);
    for (uint32_t t = 1u; t < OW_INTERACT_A_BUF_TICKS; ++t) {{
        expect_eq("exp_tick", ow_interact_a_step(0u, 0u, OW_PLAYER_MOVE_STEP, OW_PLAYER_OBSERVE_MOVING, 0u, &buf), 0u);
    }}
    expect_eq("exp_done_buf", buf, 0u);
    expect_eq("exp_no_fire", ow_interact_a_step(0u, 0u, OW_PLAYER_MOVE_NONE, OW_PLAYER_OBSERVE_NONE, 0u, &buf), 0u);

    /* 6. Tile match & rank accept gPos (rank 2) and initGPosition ONLY while isMoving != 0 (rank 1). */
    expect_eq("tile_gpos", ow_interact_tile_match(10, 1, 20, 10, 1, 20, 0u, 9, 1, 20), 1u);
    expect_eq("tile_rank_gpos", ow_interact_tile_rank(10, 1, 20, 10, 1, 20, 1u, 9, 1, 20), 2u);
    expect_eq("tile_init_stopped", ow_interact_tile_match(9, 1, 20, 10, 1, 20, 0u, 9, 1, 20), 0u);
    expect_eq("tile_rank_stopped", ow_interact_tile_rank(9, 1, 20, 10, 1, 20, 0u, 9, 1, 20), 0u);
    expect_eq("tile_init_moving", ow_interact_tile_match(9, 1, 20, 10, 1, 20, 1u, 9, 1, 20), 1u);
    expect_eq("tile_rank_moving", ow_interact_tile_rank(9, 1, 20, 10, 1, 20, 1u, 9, 1, 20), 1u);
    expect_eq("tile_layer_mismatch", ow_interact_tile_match(9, 2, 20, 10, 1, 20, 1u, 9, 1, 20), 0u);

    /* 7. Target dir & front tile helpers resolve same-frame DIR+A and cardinal offsets. */
    expect_eq("target_dir_idle", ow_interact_target_dir(3u, 0u, 0u), 3u);
    expect_eq("target_dir_turn", ow_interact_target_dir(3u, 0u, 1u), 0u);
    {{
        int16_t fx = 0, fy = 0, fz = 0;
        ow_interact_front_tile(10, 2, 20, 0u, &fx, &fy, &fz);
        expect_eq("front_up_x", (uint32_t)(int32_t)fx, 10u);
        expect_eq("front_up_y", (uint32_t)(int32_t)fy, 2u);
        expect_eq("front_up_z", (uint32_t)(int32_t)fz, 19u);
        ow_interact_front_tile(10, 2, 20, 1u, &fx, &fy, &fz);
        expect_eq("front_down_z", (uint32_t)(int32_t)fz, 21u);
        ow_interact_front_tile(10, 2, 20, 2u, &fx, &fy, &fz);
        expect_eq("front_left_x", (uint32_t)(int32_t)fx, 9u);
        ow_interact_front_tile(10, 2, 20, 3u, &fx, &fy, &fz);
        expect_eq("front_right_x", (uint32_t)(int32_t)fx, 11u);
    }}
    expect_eq("center_pos", (uint32_t)ow_interact_tile_center_fx32(5), 0x00058000u);
    expect_eq("center_neg", (uint32_t)ow_interact_tile_center_fx32(-1), 0xFFFF8000u);

    /* 8. Opposite direction helper (UP<->DOWN, LEFT<->RIGHT). */
    expect_eq("opp_up", ow_opposite_dir(0u), 1u);
    expect_eq("opp_down", ow_opposite_dir(1u), 0u);
    expect_eq("opp_left", ow_opposite_dir(2u), 3u);
    expect_eq("opp_right", ow_opposite_dir(3u), 2u);

    return 0;
}}
'''
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / 'ow_interact_test'
            subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-x', 'c', '-', '-o', exe],
                           input=program, text=True, check=True)
            subprocess.run([exe], check=True)

    def test_nds_and_3ds_share_ow_interact_header(self):
        nds_src = (ROOT / 'nds' / 'payload' / 'overworld_qol.c').read_text(encoding='utf-8')
        ctr_src = (ROOT / 'compat' / 'boundless-b2' / 'src' / 'bb2_ow_encounters.c').read_text(encoding='utf-8')
        for label, src in (('NDS', nds_src), ('3DS', ctr_src)):
            self.assertIn('#include "ow_interact.h"', src, label)
            self.assertIn('ow_interact_a_step(', src, label)
            self.assertIn('ow_interact_target_dir(', src, label)
            self.assertIn('ow_interact_front_tile(', src, label)
            self.assertIn('ow_interact_tile_center_fx32(', src, label)
            self.assertIn('ow_interact_tile_rank(', src, label)
            self.assertIn('ow_halt_slot_on_tile(', src, label)
            self.assertIn('ow_opposite_dir(', src, label)


if __name__ == '__main__':
    unittest.main()
