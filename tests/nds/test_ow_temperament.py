"""Overworld temperament audit (data/ow_temperament.json -> nds/include/ow_temperament.h) and the
chase rule in shared/ow_interact.h. ROM-free."""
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
    def test_reaction_rule_in_c(self):
        source = (ROOT / 'nds' / 'payload' / 'overworld_qol.c').read_text(encoding='utf-8')
        rule = source[source.index('static const uint8_t s_ow_tier_give_up'):source.index('// First party member that can battle')]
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
        shy_rom_species = BY_DEX[133]['sid']
        ter_rom_species = BY_DEX[509]['sid']
        agg_rom_species = BY_DEX[510]['sid']
        fer_rom_species = BY_DEX[130]['sid']
        calm_rom_species = BY_DEX[143]['sid']
        noise_check = f'''
    int flee_cnt = 0, calm_cnt = 0;
    for (uint32_t p = 1u; p <= 256u; ++p) {{
        int32_t r = eval({shy_rom_species}u, 20u, 20u, 0u, p);
        if (r < 0) flee_cnt++; else if (r == 0) calm_cnt++;
    }}
    if (flee_cnt == 0 || calm_cnt == 0) {{
        printf("expected PID noise mix near boundary, got flee=%d calm=%d\\n", flee_cnt, calm_cnt);
        exit(1);
    }}
    // Higher-tier base aggression: strictly fewer chasers as level gap grows, never hits 0 even at Lv1 vs Lv100.
    int agg_10 = count_chase({agg_rom_species}u, 20u, 30u, 0u, 4096u);
    int agg_25 = count_chase({agg_rom_species}u, 20u, 45u, 0u, 4096u);
    int agg_50 = count_chase({agg_rom_species}u, 20u, 70u, 0u, 4096u);
    int agg_99 = count_chase({agg_rom_species}u,  1u, 100u, 0u, 4096u);
    if (!(agg_10 > agg_25 && agg_25 > agg_50 && agg_50 > agg_99 && agg_99 > 0)) {{
        printf("expected strictly decreasing nonzero aggressive chase counts: %d %d %d %d\\n", agg_10, agg_25, agg_50, agg_99);
        exit(1);
    }}
    int fer_20 = count_chase({fer_rom_species}u, 20u, 40u, 0u, 4096u);
    int fer_40 = count_chase({fer_rom_species}u, 20u, 60u, 0u, 4096u);
    int fer_60 = count_chase({fer_rom_species}u, 20u, 80u, 0u, 4096u);
    int fer_99 = count_chase({fer_rom_species}u,  1u, 100u, 0u, 4096u);
    if (!(fer_20 > fer_40 && fer_40 > fer_60 && fer_60 > fer_99 && fer_99 > agg_99)) {{
        printf("expected strictly decreasing nonzero ferocious chase counts > aggressive: %d %d %d %d (agg_99=%d)\\n",
               fer_20, fer_40, fer_60, fer_99, agg_99);
        exit(1);
    }}
    // Territorial stays 0% chase when heavily outleveled (base floor is higher tiers only).
    if (count_chase({ter_rom_species}u, 20u, 40u, 0u, 4096u) != 0) {{
        printf("expected territorial to stop chasing at +20 levels\\n");
        exit(1);
    }}
    // Repel ON: zero lower-level spawns chase (even ferocious across all PIDs), and all lower-level spawns flee.
    const uint32_t repel_rom_species[5] = {{ {shy_rom_species}u, {calm_rom_species}u, {ter_rom_species}u, {agg_rom_species}u, {fer_rom_species}u }};
    for (int t = 0; t < 5; ++t) {{
        for (uint32_t p = 1u; p <= 512u; ++p) {{
            int32_t r_low = eval(repel_rom_species[t], 19u, 20u, 1u, p);
            if (r_low >= 0) {{
                printf("expected Repel to force flee for rom_species=%u L19 vs L20 pid=%u, got %d\\n", repel_rom_species[t], p, r_low);
                exit(1);
            }}
            int32_t r_eq_on  = eval(repel_rom_species[t], 20u, 20u, 1u, p);
            int32_t r_eq_off = eval(repel_rom_species[t], 20u, 20u, 0u, p);
            if (r_eq_on != r_eq_off) {{
                printf("expected Repel to leave equal-level rom_species=%u untouched: %d vs %d\\n", repel_rom_species[t], r_eq_on, r_eq_off);
                exit(1);
            }}
        }}
    }}
    // Chase/flee pace: bell-curve ranked Base Speed between fixed limits (ticks per tile summed
    // over the 4-step dither): never bike speed (2), never as slow as walking (8).
    for (uint32_t chasing = 0u; chasing < 2u; ++chasing) {{
        for (uint32_t tier = 0u; tier < 7u; ++tier) {{
            uint32_t prev = 1000u;
            for (uint32_t spe = 0u; spe <= 400u; spe += 5u) {{
                uint32_t sum = 0u;
                for (uint32_t frame = 0u; frame < 4u; ++frame) {{
                    uint32_t stride = 9u;
                    uint32_t w = ow_move_pace(tier, spe, 0x3000u, frame, chasing, &stride);
                    if (w < 3u || w > 7u || stride != (w < 4u ? OW_STRIDE_DASH : OW_STRIDE_RUN)) {{
                        printf("pace %u stride %u out of range (tier %u spe %u)\\n", w, stride, tier, spe); exit(1);
                    }}
                    sum += w;
                }}
                if (sum > prev) {{ printf("pace not monotonic at tier %u spe %u\\n", tier, spe); exit(1); }}
                prev = sum;
            }}
        }}
    }}
    uint32_t st = 0u, slow = 0u, fast = 0u, mid = 0u, fer = 0u, ter = 0u;
    for (uint32_t frame = 0u; frame < 4u; ++frame) {{
        slow += ow_move_pace(2u, 3u, 0u, frame, 0u, &st);
        fast += ow_move_pace(6u, 255u, 0x7000u, frame, 1u, &st);
        mid  += ow_move_pace(3u, 65u, 0x3000u, frame, 1u, &st);
        fer  += ow_move_pace(6u, 100u, 0x3000u, frame, 1u, &st);
        ter  += ow_move_pace(4u, 100u, 0x3000u, frame, 1u, &st);
    }}
    if (slow >= 32u) {{ printf("slowest fleer should outpace a walking player: %u/4\\n", slow); exit(1); }}
    if (fast <= 8u || fast >= 16u) {{ printf("fastest chaser should sit between run and bike: %u/4\\n", fast); exit(1); }}
    if (mid < 18u || mid > 24u) {{ printf("median chaser should be mid-range: %u/4\\n", mid); exit(1); }}
    if (fer >= ter) {{ printf("ferocious should chase harder than territorial: %u vs %u\\n", fer, ter); exit(1); }}
    // Running makes borderline shy/wary mons flee and borderline territorial mons chase.
    if (eval_run({shy_rom_species}u, 20u, 20u, 0u, {neutral_pid}u, 0u) != 0 ||
        eval_run({shy_rom_species}u, 20u, 20u, 0u, {neutral_pid}u, 1u) >= 0) {{
        printf("expected running to spook equal-level shy mon\\n"); exit(1);
    }}
    if (eval_run({ter_rom_species}u, 20u, 25u, 0u, {neutral_pid}u, 0u) != 0 ||
        eval_run({ter_rom_species}u, 20u, 25u, 0u, {neutral_pid}u, 1u) <= 0) {{
        printf("expected running to provoke borderline territorial mon\\n"); exit(1);
    }}
'''
        program = ('#include <stdint.h>\n#include <stdio.h>\n#include <stdlib.h>\n'
                   f'#include "{ROOT / "shared" / "ow_interact.h"}"\n' + rule + r'''
enum { NORMAL, FIGHTING, GROUND = 4, GHOST = 7, FIRE = 9, WATER = 10, GRASS = 11, ELECTRIC = 12 };
/* The only matchups used below: 0 immune, 2 resisted, 4 neutral, 8 super effective. */
static uint8_t chart[18 * 18];
static void init_chart(void) {
    for (int i = 0; i < 18 * 18; ++i) chart[i] = 4;
    chart[NORMAL * 18 + GHOST] = chart[GHOST * 18 + NORMAL] = chart[FIGHTING * 18 + GHOST] = 0;
    chart[WATER * 18 + FIRE] = chart[FIRE * 18 + GRASS] = chart[GRASS * 18 + WATER] = 8;
    chart[FIRE * 18 + WATER] = chart[GRASS * 18 + FIRE] = chart[WATER * 18 + GRASS] = 2;
    chart[WATER * 18 + WATER] = chart[FIRE * 18 + FIRE] = chart[GRASS * 18 + GRASS] = 2;
}
/* A Pokémon whose six stats all come from `base` (31 IVs, no EVs). */
static OwCombatant mon(uint32_t level, uint32_t base, uint32_t t1, uint32_t t2) {
    uint32_t each = (2u * base + 31u) * level / 100u;
    OwCombatant c = { ow_stat_power(6u * each + level + 35u, level), { (uint8_t)t1, (uint8_t)t2 }, 0 };
    return c;
}
static OwCombatant with(OwCombatant c, uint16_t ability) {
    c.ability = ability;
    return c;
}
static int32_t gap(uint32_t level, OwCombatant wild, OwCombatant lead) {
    return ow_threat_gap(chart, level, &wild, &lead);
}
/* An even matchup, so only the level difference counts. */
static int32_t eval_run(uint32_t species, uint32_t level, uint32_t lead, uint32_t repel, uint32_t pid, uint32_t running) {
    uint8_t slot[0x20] __attribute__((aligned(4))) = {0};
    *(uint32_t *)(slot + 0x1C) = pid;
    OwCombatant own = { (uint16_t)(level * 10u), { NORMAL, NORMAL }, 0 };
    OwCombatant foe = { (uint16_t)(lead * 10u), { NORMAL, NORMAL }, 0 };
    return ow_reaction(ow_species_temperament(species), ow_pid_hash(slot), gap(level, own, foe),
                       repel && level < lead, running);
}
static int32_t eval(uint32_t species, uint32_t level, uint32_t lead, uint32_t repel, uint32_t pid) {
    return eval_run(species, level, lead, repel, pid, 0u);
}
static void expect(const char *name, int ok) {
    if (!ok) { printf("FAIL %s\n", name); exit(1); }
}
static void check_matchups(void) {
    /* Equal levels: the stronger species wins, in both directions. */
    expect("weaker stats", gap(20, mon(20, 40, NORMAL, NORMAL), mon(20, 90, NORMAL, NORMAL)) <= -12);
    expect("stronger stats", gap(20, mon(20, 90, NORMAL, NORMAL), mon(20, 40, NORMAL, NORMAL)) >= 8);
    /* Better stats make up for a lower level. */
    expect("strong underdog", gap(30, mon(30, 100, NORMAL, NORMAL), mon(35, 50, NORMAL, NORMAL)) > 0);
    /* Types tip an otherwise even fight either way, and 4x weighs more than 2x. */
    int32_t scared = gap(40, mon(40, 80, FIRE, FIRE), mon(40, 80, WATER, WATER));
    int32_t bold = gap(40, mon(40, 80, WATER, WATER), mon(40, 80, FIRE, FIRE));
    expect("bad type matchup", scared <= -5);
    expect("good type matchup", bold >= 5);
    expect("immunity helps", gap(40, mon(40, 80, GHOST, GHOST), mon(40, 80, NORMAL, NORMAL)) == 0);
    chart[WATER * 18 + NORMAL] = 8;
    expect("4x scares more", gap(40, mon(40, 80, FIRE, NORMAL), mon(40, 80, WATER, WATER)) < scared);
    chart[WATER * 18 + NORMAL] = 4;
    /* Abilities change how a type lands, both on the wild Pokémon and on the lead. */
    OwCombatant water = mon(40, 80, WATER, WATER), fire = mon(40, 80, FIRE, FIRE);
    OwCombatant plain = mon(40, 80, NORMAL, NORMAL), ghost = mon(40, 80, GHOST, GHOST);
    expect("mirror is even", gap(40, water, water) == 0);
    expect("Water Absorb lead scares Water", gap(40, water, with(water, 11)) <= -5);
    expect("Water Absorb wild stands up to Water", gap(40, with(water, 11), water) >= 5);
    expect("Storm Drain", gap(40, water, with(water, 114)) == gap(40, water, with(water, 11)));
    expect("Dry Skin blocks Water", gap(40, water, with(plain, 87)) < gap(40, water, plain));
    expect("Dry Skin fears Fire", gap(40, fire, with(plain, 87)) > gap(40, fire, plain));
    expect("Flash Fire", gap(40, fire, with(plain, 18)) < gap(40, fire, plain));
    expect("Volt Absorb", gap(40, mon(40, 80, ELECTRIC, ELECTRIC), with(plain, 10)) < 0);
    expect("Levitate", gap(40, mon(40, 80, GROUND, GROUND), with(plain, 26)) < 0);
    expect("Eelevate", gap(40, mon(40, 80, GROUND, GROUND), with(plain, 312)) < 0);
    expect("Thick Fat", gap(40, fire, with(plain, 47)) < gap(40, fire, plain));
    expect("Wonder Guard shrugs off neutral hits", gap(40, plain, with(plain, 25)) < 0);
    expect("Wonder Guard still fears weaknesses", gap(40, water, with(fire, 25)) == bold);
    expect("Mold Breaker ignores Water Absorb", gap(40, with(water, 104), with(water, 11)) == 0);
    expect("Scrappy hits Ghosts", gap(40, with(plain, 113), ghost) > gap(40, plain, ghost));
    expect("Mind's Eye hits Ghosts", gap(40, with(plain, 299), ghost) == gap(40, with(plain, 113), ghost));
    expect("unrelated ability changes nothing", gap(40, water, with(water, 22)) == 0);
    /* No lead and extreme gaps stay finite. */
    OwCombatant none = { 0, { 0, 0 }, 0 };
    expect("no lead", gap(20, mon(20, 80, NORMAL, NORMAL), none) == 20);
    expect("hopeless", gap(2, mon(2, 20, FIRE, FIRE), mon(100, 150, WATER, WATER)) < -100);
    for (uint32_t h = 0; h < 4096u; ++h)
        expect("ferocious never flees", ow_reaction(OW_TEMP_FEROCIOUS, h * 0x9E3779B9u, -500, 0, 0) >= 0);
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
    init_chart();
    check_matchups();
''' + '\n'.join(cases) + noise_check + '\n    return 0;\n}\n')
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / 'rule'
            subprocess.run(['cc', '-I', ROOT / 'nds/include', '-std=c11', '-x', 'c', '-', '-o', exe], input=program, text=True, check=True)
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

    expect_eq("slow_walk", ow_wander_walk(59), 4);
    expect_eq("normal_walk", ow_wander_walk(60), 8);
    for (unsigned speed = 1; speed <= 255; ++speed) {{
        unsigned shortest = ow_wander_interval(speed, 0);
        unsigned longest = ow_wander_interval(speed, 0xffffffffu);
        expect_eq("shorter_with_speed", shortest <= ow_wander_interval(speed - 1, 0), 1);
        expect_eq("no_idle_sprint", ow_wander_walk(speed) <= 8, 1);
        expect_eq("at_least_two_seconds_between_starts", shortest >= 60, 1);
        expect_eq("wander_variation", longest > shortest, 1);
    }}
    expect_eq("different_pacing", ow_wander_interval(15, 0) > ow_wander_interval(130, 0xffffffffu), 1);

    OwPursuit p = {{0}};
    expect_eq("wild_moves", ow_pursuit_step(&p, 0, 0, 3, 0, 1), 0);
    expect_eq("first_step", ow_pursuit_step(&p, 1, 0, 4, 0, 1), 0);
    for (int i = 0; i < 7; ++i)
        expect_eq("walking", ow_pursuit_step(&p, 1, 0, 5, 0, 1), 0);
    expect_eq("follow_retreat", ow_pursuit_step(&p, 2, 0, 5, 0, 1), 1);
    for (int i = 0; i < 30; ++i) ow_pursuit_step(&p, 2, 0, 5, 0, 1);
    expect_eq("settled", ow_pursuit_step(&p, 2, 0, 5, 0, 1), 0);
    expect_eq("back_off", ow_pursuit_step(&p, 1, 0, 5, 0, 1), 0);
    expect_eq("off_terrain", ow_pursuit_step(&p, 2, 0, 5, 0, 0), 0);
    expect_eq("fresh_approach", ow_pursuit_step(&p, 3, 0, 5, 0, 1), 0);
    expect_eq("close_in", ow_pursuit_step(&p, 4, 0, 5, 0, 1), 1);
    expect_eq("break_contact", ow_pursuit_step(&p, 3, 0, 5, 0, 1), 0);

    for (unsigned tier = 0; tier < 7; ++tier) {{
        for (unsigned nature = 0; nature < 25; ++nature) {{
            uint8_t state = OW_AGGRO_IDLE, ticks = 0, bubble = OW_MARK_CLEAR;
            expect_eq("turn_first", ow_threat_step(1, tier, nature, 0, 1, 2, 0, 3u, 0u, 1, 1, 15, 60,
                      &state, &ticks, &bubble), OW_REACT_ACT_LOOK_PLAYER);
            unsigned base = tier < OW_TEMP_TERRITORIAL ? 3 + tier : 9 - tier;
            if (tier != OW_TEMP_CALM) {{
                expect_eq("bounded_nature", ticks >= base - 2 && ticks <= base + 2, 1);
                if (nature == 10) expect_eq("timid", ticks, base - 2);
                if (nature == 2) expect_eq("brave", ticks, base + 2);
            }}
            ticks = 0;
            unsigned expected = tier < OW_TEMP_CALM ? OW_REACT_ACT_FLEE :
                                tier == OW_TEMP_CALM ? OW_REACT_ACT_LOOK_PLAYER : OW_REACT_ACT_CHASE;
            expect_eq("species_response", ow_threat_step(1, tier, nature, 0, 1, 2, 0, 3u, 0u, 1, 1, 15, 60,
                      &state, &ticks, &bubble), expected);
            expect_eq("calm_down", ow_threat_step(0, tier, nature, 0, 1, 2, 0, 3u, 0u, 1, 1, 15, 60,
                      &state, &ticks, &bubble), OW_REACT_ACT_CLEAR);
            state = OW_AGGRO_FLEEING;
            expect_eq("repel_wins", ow_threat_step(1, tier, nature, -4, 1, 2, 0, 3u, 0u, 1, 1, 15, 60,
                      &state, &ticks, &bubble), OW_REACT_ACT_FLEE);
        }}
    }}

    /* Even the slowest initial chase starts within 17 ticks of spawning. */
    for (unsigned tier = OW_TEMP_TERRITORIAL; tier <= OW_TEMP_FEROCIOUS; ++tier) {{
        unsigned notice = ow_notice_ticks(tier, 4, 0, 0xffffffffu, 0u);
        expect_eq("chase_grace", OW_SPAWN_GRACE_TICKS + notice + 2 <= 17, 1);
        expect_eq("run_notice_faster", ow_notice_ticks(tier, 4, 0, 0xffffffffu, 1u) < notice, 1);
        uint8_t state = OW_AGGRO_NOTICE, ticks = notice, bubble = OW_MARK_CLEAR;
        ow_threat_step(1, tier, 0, 4, 1, 2, 0, 3u, 0u, 1, 1, notice, 60, &state, &ticks, &bubble);
        expect_eq("shorten_existing_notice", ticks, 9 - tier);
    }}

    /* 8. Aggressive wild mon notices player OUTSIDE grass (when facing them), holds '...' and never chases off-terrain. */
    uint8_t st = OW_AGGRO_IDLE, wait = 0u, mark = OW_MARK_CLEAR;
    expect_eq("agg_off_notice", ow_react_step(4, 1u, 3, 2, 3u, 0u, 0u, 3u, 3u, 64u, &st, &wait, &mark), OW_REACT_ACT_LOOK_PLAYER);
    expect_eq("agg_off_st", st, OW_AGGRO_NOTICE);
    expect_eq("agg_off_wait", wait, 3u);
    expect_eq("agg_off_mark", mark, OW_MARK_ELLIPSIS);
    while (--wait) {{
        expect_eq("agg_off_hold", ow_react_step(4, 1u, 3, 2, 3u, 0u, 0u, 3u, 3u, 64u, &st, &wait, &mark), OW_REACT_ACT_LOOK_PLAYER);
        expect_eq("agg_off_hold_st", st, OW_AGGRO_NOTICE);
        expect_eq("agg_off_hold_mark", mark, OW_MARK_ELLIPSIS);
    }}
    expect_eq("agg_relax", ow_react_step(4, 1, 3, 2, 3u, 0u, 0, 3, 3, 64, &st, &wait, &mark), OW_REACT_ACT_CLEAR);
    expect_eq("agg_clear_mark", mark, OW_MARK_CLEAR);
    for (int t = 0; t < 300; ++t) {{
        expect_eq("agg_free_to_wander", ow_react_step(4, 1, 3, 2, 3u, 0u, 0, 3, 3, 64, &st, &wait, &mark), OW_REACT_ACT_IDLE);
    }}

    /* 9. Stepping INTO grass after noticing off-terrain resumes chasing with a 2-tick re-engage buffer. */
    expect_eq("agg_enter_chase", ow_react_step(4, 1u, 3, 2, 3u, 0u, 1u, 3u, 3u, 64u, &st, &wait, &mark), OW_REACT_ACT_CHASE);
    expect_eq("agg_enter_st", st, OW_AGGRO_CHASING);
    expect_eq("agg_enter_wait", wait, 2u);
    expect_eq("agg_enter_mark", mark, OW_MARK_ANGRY);

    /* 10. Stepping OUT of grass within sight ends the chase without wiping stepWait; re-entering keeps it. */
    wait = 5u;
    expect_eq("agg_leave_settle", ow_react_step(4, 1u, 2, 1, 3u, 0u, 0u, 3u, 10u, 64u, &st, &wait, &mark), OW_REACT_ACT_CLEAR);
    expect_eq("agg_leave_st", st, OW_AGGRO_SETTLED);
    expect_eq("agg_leave_wait", wait, 5u);
    expect_eq("agg_leave_mark", mark, OW_MARK_CLEAR);
    expect_eq("agg_reenter_chase", ow_react_step(4, 1u, 2, 1, 3u, 0u, 1u, 3u, 10u, 64u, &st, &wait, &mark), OW_REACT_ACT_CHASE);
    expect_eq("agg_reenter_st", st, OW_AGGRO_CHASING);
    expect_eq("agg_reenter_wait", wait, 5u);

    /* 11. Breaking sight while CHASING enters SEARCHING ('?'); looking away keeps searching, facing spots again. */
    expect_eq("agg_chase_lost", ow_react_step(4, 1u, 5, 0, 3u, 0u, 0u, 3u, 10u, 2u, &st, &wait, &mark), OW_REACT_ACT_LOOK_AROUND);
    expect_eq("agg_chase_search_st", st, OW_AGGRO_SEARCHING);
    expect_eq("agg_chase_search_mark", mark, OW_MARK_QUESTION);
    /* Sneaking behind a searching mon (facing LEFT=2 while player is at dx=+2) does NOT re-spot while walking. */
    expect_eq("agg_search_behind_walk", ow_react_step(4, 1u, 2, 0, 2u, 0u, 1u, 3u, 10u, 2u, &st, &wait, &mark), OW_REACT_ACT_LOOK_AROUND);
    expect_eq("agg_search_behind_st", st, OW_AGGRO_SEARCHING);
    /* Walking back into sight outside grass while SEARCHING (facing RIGHT=3) ends the search. */
    expect_eq("agg_search_off_sight", ow_react_step(4, 1u, 2, 0, 3u, 0u, 0u, 3u, 10u, 2u, &st, &wait, &mark), OW_REACT_ACT_CLEAR);
    expect_eq("agg_search_off_st", st, OW_AGGRO_SETTLED);
    expect_eq("agg_search_off_wait", wait, 0u);
    /* Walking 1 tile past sight off-terrain (no giveUp leash off-terrain) clears cleanly to IDLE without '?'. */
    expect_eq("agg_off_walk_away", ow_react_step(4, 1u, 5, 0, 3u, 0u, 0u, 3u, 10u, 64u, &st, &wait, &mark), OW_REACT_ACT_CLEAR);
    expect_eq("agg_off_idle_st", st, OW_AGGRO_IDLE);
    expect_eq("agg_off_idle_mark", mark, OW_MARK_CLEAR);

    /* 12. Fearful / repelled wild mon notices OUTSIDE grass ('...') and flees even while player stays off-terrain. */
    st = OW_AGGRO_IDLE; wait = 0u;
    expect_eq("flee_off_notice", ow_react_step(-4, 1u, 4, 0, 3u, 0u, 0u, 2u, 2u, 0u, &st, &wait, &mark), OW_REACT_ACT_LOOK_PLAYER);
    expect_eq("flee_off_st", st, OW_AGGRO_SPOOKED);
    expect_eq("flee_off_mark", mark, OW_MARK_ELLIPSIS);
    while (--wait) {{
        expect_eq("flee_off_hold", ow_react_step(-4, 1u, 4, 0, 3u, 0u, 0u, 2u, 2u, 0u, &st, &wait, &mark), OW_REACT_ACT_LOOK_PLAYER);
        expect_eq("flee_off_hold_st", st, OW_AGGRO_SPOOKED);
    }}
    expect_eq("flee_off_run", ow_react_step(-4, 1u, 4, 0, 3u, 0u, 0u, 2u, 2u, 0u, &st, &wait, &mark), OW_REACT_ACT_FLEE);
    expect_eq("flee_off_run_st", st, OW_AGGRO_FLEEING);
    expect_eq("flee_off_run_mark", mark, OW_MARK_SCARED);
    /* Keeps fleeing within sight + giveUp even with its back turned (facing LEFT=2 while player is at dx=+6). */
    expect_eq("flee_off_leash", ow_react_step(-4, 1u, 6, 0, 2u, 0u, 0u, 2u, 2u, 0u, &st, &wait, &mark), OW_REACT_ACT_FLEE);
    expect_eq("flee_off_leash_st", st, OW_AGGRO_FLEEING);
    /* Entering grass and stepping back out while fleeing never interrupts the retreat. */
    expect_eq("flee_enter", ow_react_step(-4, 1u, 4, 0, 2u, 0u, 1u, 2u, 2u, 0u, &st, &wait, &mark), OW_REACT_ACT_FLEE);
    expect_eq("flee_enter_st", st, OW_AGGRO_FLEEING);
    expect_eq("flee_leave_keep", ow_react_step(-4, 1u, 3, 0, 2u, 0u, 0u, 2u, 8u, 0u, &st, &wait, &mark), OW_REACT_ACT_FLEE);
    expect_eq("flee_leave_st", st, OW_AGGRO_FLEEING);
    expect_eq("flee_leave_mark", mark, OW_MARK_SCARED);
    /* Running past sight + giveUp clears back to IDLE. */
    expect_eq("flee_walk_away", ow_react_step(-4, 1u, 7, 0, 2u, 0u, 0u, 2u, 8u, 0u, &st, &wait, &mark), OW_REACT_ACT_CLEAR);
    expect_eq("flee_idle_st", st, OW_AGGRO_IDLE);
    expect_eq("notice_again", ow_react_step(-4, 1u, 3, 0, 3u, 0u, 0u, 2u, 2u, 0u, &st, &wait, &mark), OW_REACT_ACT_LOOK_PLAYER);
    /* A previously settled off-terrain spawn flees immediately if it becomes afraid (e.g. Repel turned on). */
    st = OW_AGGRO_SETTLED; wait = 0u;
    expect_eq("settled_to_flee_off", ow_react_step(-4, 1u, 3, 0, 3u, 0u, 0u, 2u, 2u, 0u, &st, &wait, &mark), OW_REACT_ACT_FLEE);
    expect_eq("settled_to_flee_st", st, OW_AGGRO_FLEEING);
    /* Pursuit outside terrain never lets an aggressive spawn chase, but still lets a fearful spawn flee. */
    st = OW_AGGRO_IDLE; wait = 0u;
    expect_eq("pursuit_off_agg_notice", ow_threat_step(1u, OW_TEMP_AGGRESSIVE, 0u, 4, 1u, 2, 0, 3u, 0u, 0u, 3u, 6u, 64u, &st, &wait, &mark), OW_REACT_ACT_LOOK_PLAYER);
    wait = 0u;
    expect_eq("pursuit_off_agg_settle", ow_threat_step(1u, OW_TEMP_AGGRESSIVE, 0u, 4, 1u, 2, 0, 3u, 0u, 0u, 3u, 6u, 64u, &st, &wait, &mark), OW_REACT_ACT_CLEAR);
    expect_eq("pursuit_off_agg_st", st, OW_AGGRO_SETTLED);
    st = OW_AGGRO_IDLE; wait = 0u;
    expect_eq("pursuit_off_flee_notice", ow_threat_step(1u, OW_TEMP_TIMID, 0u, -5, 1u, 2, 0, 3u, 0u, 0u, 2u, 6u, 0u, &st, &wait, &mark), OW_REACT_ACT_LOOK_PLAYER);
    wait = 0u;
    expect_eq("pursuit_off_flee_run", ow_threat_step(1u, OW_TEMP_TIMID, 0u, -5, 1u, 2, 0, 3u, 0u, 0u, 2u, 6u, 0u, &st, &wait, &mark), OW_REACT_ACT_FLEE);
    expect_eq("pursuit_off_flee_st", st, OW_AGGRO_FLEEING);
    st = OW_AGGRO_IDLE;

    /* 12b. Stealth vision cone & running noise: walking behind/beside stays undetected; running breaks stealth. */
    expect_eq("stealth_behind_walk", ow_can_detect(0, 1, 0u, 4, 0u), 0u);   /* facing UP, player 1 tile south */
    expect_eq("stealth_side_walk", ow_can_detect(1, 0, 0u, 4, 0u), 0u);     /* facing UP, player 1 tile east */
    expect_eq("stealth_front_walk", ow_can_detect(0, -4, 0u, 4, 0u), 1u);   /* facing UP, player 4 tiles north */
    expect_eq("stealth_diag_walk", ow_can_detect(2, -1, 0u, 4, 0u), 1u);    /* within side <= fwd + 1 */
    expect_eq("stealth_wide_walk", ow_can_detect(3, -1, 0u, 4, 0u), 0u);    /* outside cone (3 > 2) */
    expect_eq("stealth_behind_run", ow_can_detect(0, 4, 0u, 4, 1u), 1u);    /* running heard 360 deg within sight */
    expect_eq("stealth_front_run_ext", ow_can_detect(0, -5, 0u, 4, 1u), 1u);/* running seen +1 tile ahead */
    expect_eq("stealth_behind_far_run", ow_can_detect(0, 5, 0u, 4, 1u), 0u);/* behind beyond sight still silent */
    st = OW_AGGRO_IDLE; wait = 0u;
    expect_eq("sneak_up_timid", ow_react_step(-5, 1u, 0, 1, 0u, 0u, 1u, 2u, 4u, 0u, &st, &wait, &mark), OW_REACT_ACT_IDLE);
    expect_eq("sneak_up_agg", ow_react_step(5, 1u, 0, 1, 0u, 0u, 1u, 5u, 4u, 64u, &st, &wait, &mark), OW_REACT_ACT_IDLE);
    expect_eq("run_alerts_behind", ow_react_step(-5, 1u, 0, 1, 0u, 1u, 1u, 2u, 4u, 0u, &st, &wait, &mark), OW_REACT_ACT_LOOK_PLAYER);
    expect_eq("run_alerts_st", st, OW_AGGRO_SPOOKED);
    uint8_t runTimer = 0u;
    expect_eq("acmd_walk_quiet", ow_run_noise_step(0x0Cu, &runTimer), 0u);
    expect_eq("acmd_dash_noisy", ow_run_noise_step(0x58u, &runTimer), 1u);
    expect_eq("run_timer_set", runTimer, OW_RUN_NOISE_TICKS);
    for (unsigned t = 1u; t < OW_RUN_NOISE_TICKS; ++t)
        expect_eq("run_timer_lingers", ow_run_noise_step(0x0Cu, &runTimer), 1u);
    expect_eq("run_timer_decays", ow_run_noise_step(0x0Cu, &runTimer), 0u);
    expect_eq("acmd_bike_noisy", ow_run_noise_step(0x14u, &runTimer), 1u);
    expect_eq("acmd_surf_quiet", ow_acmd_is_fast(0x10u), 0u);
    st = OW_AGGRO_IDLE;

    /* 13. Different elevation layer never reacts. */
    expect_eq("diff_layer", ow_react_step(5, 0u, 1, 1, 3u, 0u, 0u, 5u, 10u, 64u, &st, &wait, &mark), OW_REACT_ACT_IDLE);
    expect_eq("diff_layer_st", st, OW_AGGRO_IDLE);

    /* 14. Entering grass mid-notice finishes remaining countdown before chasing. */
    st = OW_AGGRO_IDLE; wait = 0u;
    expect_eq("mid_off", ow_react_step(3, 1u, 2, 0, 3u, 0u, 0u, 1u, 3u, 64u, &st, &wait, &mark), OW_REACT_ACT_LOOK_PLAYER);
    wait--; /* 2 */
    expect_eq("mid_in_wait2", ow_react_step(3, 1u, 2, 0, 3u, 0u, 1u, 1u, 3u, 64u, &st, &wait, &mark), OW_REACT_ACT_LOOK_PLAYER);
    wait--; /* 1 */
    expect_eq("mid_in_wait1", ow_react_step(3, 1u, 2, 0, 3u, 0u, 1u, 1u, 3u, 64u, &st, &wait, &mark), OW_REACT_ACT_LOOK_PLAYER);
    wait--; /* 0 */
    expect_eq("mid_in_chase", ow_react_step(3, 1u, 2, 0, 3u, 0u, 1u, 1u, 3u, 64u, &st, &wait, &mark), OW_REACT_ACT_CHASE);

    /* 15. Real-time grace clock: 1x advances 1/frame, 4x FF advances 1 every 4 frames, pause clamps to 1 tick. */
    expect_eq("grace_st_grace", ow_is_grace_state(OW_AGGRO_GRACE), 1u);
    expect_eq("grace_st_notice", ow_is_grace_state(OW_AGGRO_NOTICE), 1u);
    expect_eq("grace_st_spooked", ow_is_grace_state(OW_AGGRO_SPOOKED), 1u);
    expect_eq("grace_st_chase", ow_is_grace_state(OW_AGGRO_CHASING), 0u);
    expect_eq("grace_st_flee", ow_is_grace_state(OW_AGGRO_FLEEING), 0u);
    expect_eq("grace_st_search", ow_is_grace_state(OW_AGGRO_SEARCHING), 0u);

    const uint64_t T = 8963040ull;
    uint8_t init = 0u;
    uint64_t last = 0u, frac = 0u, now = 1000000ull;
    expect_eq("rt_init", ow_real_tick_step(now, T, &init, &last, &frac), 1u);
    /* 1x speed: 12 frames = 12 real ticks. */
    uint32_t sum1x = 0u;
    for (int f = 0; f < 12; ++f) {{
        now += T;
        sum1x += ow_real_tick_step(now, T, &init, &last, &frac);
    }}
    expect_eq("rt_1x_12", sum1x, 12u);
    /* 4x FF: 48 frames (same real wall-clock duration) = 12 real ticks, NOT 48. */
    uint32_t sum4x = 0u;
    for (int f = 0; f < 48; ++f) {{
        now += T / 4u;
        sum4x += ow_real_tick_step(now, T, &init, &last, &frac);
    }}
    expect_eq("rt_4x_48f_eq_12", sum4x, 12u);
    /* Toggle mid-grace: 24 frames at 4x FF (6 real ticks) + 6 frames at 1x (6 real ticks) = 12 real ticks. */
    uint32_t sumMix = 0u;
    for (int f = 0; f < 24; ++f) {{
        now += T / 4u;
        sumMix += ow_real_tick_step(now, T, &init, &last, &frac);
    }}
    for (int f = 0; f < 6; ++f) {{
        now += T;
        sumMix += ow_real_tick_step(now, T, &init, &last, &frac);
    }}
    expect_eq("rt_mix_12", sumMix, 12u);
    /* Long pause (e.g. HOME Menu for 10 seconds): clamped to 1 real tick instead of expiring timers. */
    now += T * 300u;
    expect_eq("rt_pause_clamp", ow_real_tick_step(now, T, &init, &last, &frac), 1u);

    return 0;
}}
'''
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / 'ow_interact_test'
            subprocess.run(['cc', '-I', ROOT / 'nds/include', '-std=c11', '-Wall', '-Wextra', '-Werror', '-x', 'c', '-', '-o', exe],
                           input=program, text=True, check=True)
            subprocess.run([exe], check=True)

    def test_flee_plan_avoids_dead_ends(self):
        program = f'''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "{ROOT / 'shared' / 'ow_interact.h'}"
typedef struct {{ const char *const *rows; int32_t h; }} Map;
static uint32_t open_tile(void *user, int32_t x, int32_t z) {{
    const Map *m = (const Map *)user;
    if (z < 0 || z >= m->h || x < 0) return 0u;
    for (int32_t i = 0; i <= x; ++i) if (!m->rows[z][i]) return 0u;
    return m->rows[z][x] != '#';
}}
static uint32_t plan(const char *const *rows, int32_t h, int32_t mx, int32_t mz,
                     int32_t px, int32_t pz, uint32_t seed) {{
    Map m = {{ rows, h }};
    int16_t threat[2] = {{ (int16_t)px, (int16_t)pz }};
    return ow_flee_plan(mx, mz, threat, 1u, seed, open_tile, &m);
}}
static void expect(const char *name, int ok) {{
    if (!ok) {{ printf("FAIL %s\\n", name); exit(1); }}
}}
int main(void) {{
    /* Straight away from the player runs into a dead-end strip; the neck leads to open ground. */
    static const char *const pocket[] = {{
        "###############",
        "###.......#####",
        "###.......#####",
        "###.......#####",
        "######.########",
        "#.....M......##",
        "###############",
    }};
    for (uint32_t seed = 0u; seed < 4u; ++seed)
        expect("takes the neck, not the dead end", plan(pocket, 7, 6, 5, 1, 5, seed) == 0u);
    /* Open ground: anything but toward the player. */
    static const char *const field[] = {{
        ".....................", ".....................", ".....................",
        ".....................", ".....................", ".....................",
        ".....................", ".....................", ".....................",
        ".....................", ".....................", ".....................",
        ".....................", ".....................", ".....................",
        ".....................", ".....................", ".....................",
        ".....................", ".....................", ".....................",
    }};
    for (uint32_t seed = 0u; seed < 4u; ++seed) {{
        uint32_t d = plan(field, 21, 10, 10, 8, 10, seed);
        expect("flees in the open", d < 4u && d != 2u);
    }}
    /* Slides along a wall it backed into instead of freezing, and never toward the player. */
    static const char *const wall[] = {{
        "...........",
        "...........",
        "...........",
        "###########",
    }};
    for (uint32_t seed = 0u; seed < 4u; ++seed) {{
        uint32_t d = plan(wall, 4, 5, 2, 5, 0, seed);
        expect("slides along the wall", d == 2u || d == 3u);
    }}
    /* Cut off in a corner: report it so the Pokémon can turn and fight. */
    static const char *const corner[] = {{
        "######",
        "#....#",
        "#....#",
        "#....#",
        "######",
    }};
    expect("cornered is trapped", plan(corner, 5, 1, 1, 2, 2, 0u) == OW_FLEE_TRAPPED);
    expect("far corner with the player at a distance just waits", plan(corner, 5, 1, 1, 4, 3, 0u) == 0xFFu);
    /* A lone tile is only a trap once the player closes in. */
    static const char *const lone[] = {{ "###", "#.#", "###" }};
    expect("lone tile, player far", plan(lone, 3, 1, 1, 1, 5, 0u) == 0xFFu);
    expect("lone tile, player close", plan(lone, 3, 1, 1, 1, 3, 0u) == OW_FLEE_TRAPPED);
    expect("cornered fights", ow_cornered_react(-4, 1u) == 4);
    expect("not cornered still flees", ow_cornered_react(-4, 0u) == -4);
    expect("calm stays calm", ow_cornered_react(0, 1u) == 0);
    return 0;
}}
'''
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / 'flee'
            subprocess.run(['cc', '-I', ROOT / 'nds/include', '-std=c11', '-Wall', '-Wextra', '-Werror',
                            '-x', 'c', '-', '-o', exe], input=program, text=True, check=True)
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
            self.assertIn('ow_pursuit_step(', src, label)
            self.assertIn('ow_threat_step(', src, label)
            self.assertIn('ow_reaction(', src, label)
            self.assertIn('ow_threat_gap(', src, label)
            self.assertIn('->ability = ', src, label)
            self.assertIn('ow_can_detect(', src, label)
            self.assertIn('ow_run_noise_step(', src, label)
        self.assertIn('ow_real_tick_step(', ctr_src)
        self.assertIn('ow_is_grace_state(', ctr_src)


if __name__ == '__main__':
    unittest.main()
