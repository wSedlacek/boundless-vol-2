import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

HARNESS_C = r"""
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include "hm_field_policy.h"

typedef struct {
    bool is_egg;
    uint16_t moves[4];
    uint16_t learnable_items[8];
    uint32_t learnable_count;
} FakeMon;

typedef struct {
    FakeMon party[6];
    uint32_t party_count;
    uint16_t bag_items[8];
    uint32_t bag_count;
    uint32_t allowed_events_mask;
    uint32_t active_slot;
} FakeState;

static bool has_item(void *ctx, uint16_t item_id) {
    const FakeState *st = (const FakeState *)ctx;
    for (uint32_t i = 0; i < st->bag_count; ++i) {
        if (st->bag_items[i] == item_id) return true;
    }
    return false;
}

static bool knows_move(void *ctx, uint32_t slot, uint16_t move_id) {
    const FakeState *st = (const FakeState *)ctx;
    if (slot >= st->party_count || st->party[slot].is_egg) return false;
    for (uint32_t s = 0; s < 4; ++s) {
        if (st->party[slot].moves[s] == move_id) return true;
    }
    return false;
}

static bool can_learn_slot(void *ctx, uint32_t slot, uint16_t item_id) {
    const FakeState *st = (const FakeState *)ctx;
    if (slot >= st->party_count || st->party[slot].is_egg) return false;
    for (uint32_t i = 0; i < st->party[slot].learnable_count; ++i) {
        if (st->party[slot].learnable_items[i] == item_id) return true;
    }
    return false;
}

static bool can_learn_active(void *ctx, uint16_t item_id) {
    const FakeState *st = (const FakeState *)ctx;
    return can_learn_slot(ctx, st->active_slot, item_id);
}

static bool can_use_here(void *ctx, uint32_t event_kind) {
    const FakeState *st = (const FakeState *)ctx;
    return (st->allowed_events_mask & (1u << event_kind)) != 0u;
}

int main(void) {
    /* 1. All 7 HMs map cleanly. */
    assert(hm_field_move_to_item(HM_FIELD_MOVE_CUT) == HM_FIELD_ITEM_HM01);
    assert(hm_field_move_to_item(HM_FIELD_MOVE_FLY) == HM_FIELD_ITEM_HM02);
    assert(hm_field_move_to_item(HM_FIELD_MOVE_SURF) == HM_FIELD_ITEM_HM03);
    assert(hm_field_move_to_item(HM_FIELD_MOVE_STRENGTH) == HM_FIELD_ITEM_HM04);
    assert(hm_field_move_to_item(HM_FIELD_MOVE_WATERFALL) == HM_FIELD_ITEM_HM05);
    assert(hm_field_move_to_item(HM_FIELD_MOVE_DIVE) == HM_FIELD_ITEM_HM06);
    assert(hm_field_move_to_item(HM_FIELD_MOVE_ROCK_CLIMB) == HM_FIELD_ITEM_HM07);
    assert(hm_field_move_to_item(148u /* Flash */) == 0u);
    assert(hm_field_move_to_item(33u /* Tackle */) == 0u);

    /* 2. Untaught HM works when Bag has HM + compatible non-egg party mon exists; picks THAT slot. */
    FakeState st = {0};
    st.party_count = 3;
    st.party[0].is_egg = true;
    st.party[0].learnable_items[0] = HM_FIELD_ITEM_HM03;
    st.party[0].learnable_count = 1;
    st.party[1].moves[0] = 33u; /* Caterpie: cannot learn Surf */
    st.party[2].moves[0] = 55u; /* Samurott: can learn Surf + Waterfall + Cut */
    st.party[2].learnable_items[0] = HM_FIELD_ITEM_HM03;
    st.party[2].learnable_items[1] = HM_FIELD_ITEM_HM05;
    st.party[2].learnable_items[2] = HM_FIELD_ITEM_HM01;
    st.party[2].learnable_count = 3;
    st.bag_items[0] = HM_FIELD_ITEM_HM03;
    st.bag_items[1] = HM_FIELD_ITEM_HM02;
    st.bag_items[2] = HM_FIELD_ITEM_HM07;
    st.bag_count = 3;

    /* Slot 0 is an egg, slot 1 cannot learn Surf -> returns slot 2. */
    assert(hm_field_find_party_slot(st.party_count, HM_FIELD_MOVE_SURF, true,
                                    has_item, knows_move, can_learn_slot, &st) == 2u);

    /* 3. Bag has HM02 Fly and HM07 Rock Climb, but NO party mon can learn them -> PARTY_NONE (6). */
    assert(hm_field_find_party_slot(st.party_count, HM_FIELD_MOVE_FLY, true,
                                    has_item, knows_move, can_learn_slot, &st) == HM_FIELD_PARTY_NONE);
    assert(hm_field_find_party_slot(st.party_count, HM_FIELD_MOVE_ROCK_CLIMB, true,
                                    has_item, knows_move, can_learn_slot, &st) == HM_FIELD_PARTY_NONE);

    /* 4. Party mon CAN learn HM05 Waterfall, but Bag does NOT have HM05 -> PARTY_NONE (6). */
    assert(hm_field_find_party_slot(st.party_count, HM_FIELD_MOVE_WATERFALL, true,
                                    has_item, knows_move, can_learn_slot, &st) == HM_FIELD_PARTY_NONE);

    /* 5. Outside-battle clearance false (e.g. Unwritten Act III badge gate) -> blocked even with HM + compatible mon. */
    assert(hm_field_find_party_slot(st.party_count, HM_FIELD_MOVE_SURF, false,
                                    has_item, knows_move, can_learn_slot, &st) == HM_FIELD_PARTY_NONE);

    /* 6. Known move takes priority over earlier compatible untaught slot, and works even without HM in bag. */
    st.party[1].learnable_items[0] = HM_FIELD_ITEM_HM03;
    st.party[1].learnable_count = 1;
    st.party[2].moves[1] = HM_FIELD_MOVE_SURF;
    st.party[2].moves[2] = HM_FIELD_MOVE_WATERFALL;
    assert(hm_field_find_party_slot(st.party_count, HM_FIELD_MOVE_SURF, true,
                                    has_item, knows_move, can_learn_slot, &st) == 2u);
    assert(hm_field_find_party_slot(st.party_count, HM_FIELD_MOVE_WATERFALL, true,
                                    has_item, knows_move, can_learn_slot, &st) == 2u);
    /* Blocked when clearance is false even if taught. */
    assert(hm_field_find_party_slot(st.party_count, HM_FIELD_MOVE_SURF, false,
                                    has_item, knows_move, can_learn_slot, &st) == HM_FIELD_PARTY_NONE);

    /* 7. Non-HM moves ignore outside-battle HM gate and bag fallback. */
    assert(hm_field_find_party_slot(st.party_count, 33u, false,
                                    has_item, knows_move, can_learn_slot, &st) == 1u);

    /* 8. HM07 Rock Climb succeeds once a non-egg party mon can learn it. */
    st.party[1].learnable_items[1] = HM_FIELD_ITEM_HM07;
    st.party[1].learnable_count = 2;
    assert(hm_field_find_party_slot(st.party_count, HM_FIELD_MOVE_ROCK_CLIMB, true,
                                    has_item, knows_move, can_learn_slot, &st) == 1u);

    /* 9. Overworld-activatable field moves are excluded from the Party Menu; menu-only field moves stay. */
    assert(hm_field_is_overworld_activated_move(HM_FIELD_MOVE_CUT));
    assert(hm_field_is_overworld_activated_move(HM_FIELD_MOVE_SURF));
    assert(hm_field_is_overworld_activated_move(HM_FIELD_MOVE_STRENGTH));
    assert(hm_field_is_overworld_activated_move(HM_FIELD_MOVE_WATERFALL));
    assert(hm_field_is_overworld_activated_move(HM_FIELD_MOVE_DIVE));
    assert(hm_field_is_overworld_activated_move(HM_FIELD_MOVE_ROCK_CLIMB));
    assert(!hm_field_is_overworld_activated_move(HM_FIELD_MOVE_FLY));
    assert(!hm_field_is_overworld_activated_move(HM_FIELD_MOVE_FLASH));
    assert(!hm_field_is_overworld_activated_move(HM_FIELD_MOVE_DIG));
    assert(!hm_field_is_overworld_activated_move(HM_FIELD_MOVE_TELEPORT));
    assert(!hm_field_is_overworld_activated_move(HM_FIELD_MOVE_SWEET_SCENT));
    assert(!hm_field_is_overworld_activated_move(HM_FIELD_MOVE_CHATTER));
    assert(!hm_field_is_overworld_activated_move(HM_FIELD_MOVE_MILK_DRINK));
    assert(!hm_field_is_overworld_activated_move(HM_FIELD_MOVE_SOFTBOILED));

    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_CUT) == 0u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_SURF) == 0u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_STRENGTH) == 0u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_WATERFALL) == 0u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_DIVE) == 0u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_ROCK_CLIMB) == 0u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_FLY) == 15u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_FLASH) == 16u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_TELEPORT) == 17u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_DIG) == 18u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_SWEET_SCENT) == 19u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_CHATTER) == 20u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_MILK_DRINK) == 22u);
    assert(hm_field_party_menu_known_move_result(HM_FIELD_MOVE_SOFTBOILED) == 23u);
    assert(hm_field_party_menu_known_move_result(33u /* Tackle */) == 0u);

    /* 10. Party menu untaught HM collection: only menu-only HM (Fly); overworld HMs (Cut/Surf/etc.) omitted. */
    st.bag_items[st.bag_count++] = HM_FIELD_ITEM_HM01;
    st.party[2].learnable_items[st.party[2].learnable_count++] = HM_FIELD_ITEM_HM02;
    st.allowed_events_mask = (1u << HM_FIELD_EVT_CUT) | (1u << HM_FIELD_EVT_SURF) |
                             (1u << HM_FIELD_EVT_WATERFALL) | (1u << HM_FIELD_EVT_STRENGTH) |
                             (1u << HM_FIELD_EVT_FLY) | (1u << HM_FIELD_EVT_DIVE);
    st.active_slot = 2u;
    uint16_t menu_items[4] = {0};
    /* Even with Cut/Surf/Waterfall/Strength/Dive allowed, only Fly is added to the Party Menu. */
    uint32_t n = hm_field_collect_party_menu_items(
        false, st.party[2].moves, 4u, has_item, can_learn_active, can_use_here, &st, menu_items);
    assert(n == 1u);
    assert(menu_items[0] == HM_FIELD_PARTY_MENU_BASE + HM_FIELD_EVT_FLY);
    assert(hm_field_party_menu_move(menu_items[0]) == HM_FIELD_MOVE_FLY);
    assert(hm_field_party_menu_result(menu_items[0]) == 15u);

    /* Already knowing Fly suppresses duplicate untaught Fly entry. */
    uint16_t knows_fly[4] = { HM_FIELD_MOVE_FLY, 0u, 0u, 0u };
    n = hm_field_collect_party_menu_items(
        false, knows_fly, 4u, has_item, can_learn_active, can_use_here, &st, menu_items);
    assert(n == 0u);

    /* Respects max_out = 0 cap. */
    n = hm_field_collect_party_menu_items(
        false, st.party[2].moves, 0u, has_item, can_learn_active, can_use_here, &st, menu_items);
    assert(n == 0u);

    /* Eggs never get untaught HMs. */
    st.active_slot = 0u;
    n = hm_field_collect_party_menu_items(
        true, st.party[0].moves, 4u, has_item, can_learn_active, can_use_here, &st, menu_items);
    assert(n == 0u);

    /* Out-of-range menu IDs decode to 0. */
    assert(hm_field_party_menu_move(39u) == 0u);
    assert(hm_field_party_menu_result(39u) == 0u);
    assert(hm_field_party_menu_move(45u) == 0u); /* HM_EVENT_FLASH (5) is not an HM */
    assert(hm_field_party_menu_result(45u) == 0u);
    assert(hm_field_party_menu_move(44u) == HM_FIELD_MOVE_FLY);
    assert(hm_field_party_menu_result(44u) == 15u);

    /* 11. Standalone Summary move forgetting: allows forgetting any move (incl. HMs), blocks last move. */
    uint16_t four_hms[4] = { HM_FIELD_MOVE_CUT, HM_FIELD_MOVE_SURF, HM_FIELD_MOVE_STRENGTH, HM_FIELD_MOVE_WATERFALL };
    assert(hm_field_count_known_moves(four_hms) == 4u);
    assert(hm_field_can_forget_move_slot(four_hms, 0u));
    assert(hm_field_can_forget_move_slot(four_hms, 3u));
    assert(!hm_field_can_forget_move_slot(four_hms, 4u));

    uint16_t after_del_last[4] = { HM_FIELD_MOVE_CUT, HM_FIELD_MOVE_SURF, HM_FIELD_MOVE_STRENGTH, 0u };
    assert(hm_field_post_forget_cursor(after_del_last, 3u) == 2u);
    assert(hm_field_post_forget_cursor(after_del_last, 1u) == 1u);
    assert(!hm_field_can_forget_move_slot(after_del_last, 3u));

    uint16_t one_hm[4] = { HM_FIELD_MOVE_SURF, 0u, 0u, 0u };
    assert(hm_field_count_known_moves(one_hm) == 1u);
    assert(!hm_field_can_forget_move_slot(one_hm, 0u));

    puts("PASS hm_field_policy");
    return 0;
}
"""


class HmFieldPolicyTests(unittest.TestCase):
    def test_shared_hm_field_policy_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "test_hm_field_policy.c"
            exe = Path(tmp) / "test_hm_field_policy"
            src.write_text(HARNESS_C, encoding="utf-8")
            subprocess.run(
                [
                    "cc",
                    "-std=c99",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    f"-I{ROOT / 'shared'}",
                    str(src),
                    "-o",
                    str(exe),
                ],
                check=True,
            )
            res = subprocess.run([str(exe)], check=True, capture_output=True, text=True)
            self.assertIn("PASS hm_field_policy", res.stdout)


if __name__ == "__main__":
    unittest.main()
