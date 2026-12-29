#ifndef BOUNDLESS_HM_FIELD_POLICY_H
#define BOUNDLESS_HM_FIELD_POLICY_H

#include <stdbool.h>
#include <stdint.h>

/*
 * Cross-platform HM overworld field-use policy shared by NDS (ARM5TE) and New 3DS (ARM11).
 *
 * A player does not need to teach an HM move to use it outside of battle if:
 *   1. They own the corresponding HM item in their Bag,
 *   2. They have the ability to use it outside of battle (valid context + badge clearance), and
 *   3. At least one non-egg Pokemon on their team can use it (already knows it, or can learn
 *      the HM via its TM/HM compatibility table).
 */

#define HM_FIELD_PARTY_NONE      6u
#define HM_FIELD_EVENT_NONE      0xFFu

/* Virtual Party Menu item IDs for untaught HMs: BASE + HM_EVENT_* (Cut=40..Dive=50).
 * Kept disjoint from vanilla 0..23, Unwritten Time Travel (33), and Bottle Cap (64..69). */
#define HM_FIELD_PARTY_MENU_BASE 40u
#define HM_FIELD_PARTY_MENU_MAX  50u

#define HM_FIELD_ITEM_HM01       420u  /* Cut */
#define HM_FIELD_ITEM_HM02       421u  /* Fly */
#define HM_FIELD_ITEM_HM03       422u  /* Surf */
#define HM_FIELD_ITEM_HM04       423u  /* Strength */
#define HM_FIELD_ITEM_HM05       424u  /* Waterfall */
#define HM_FIELD_ITEM_HM06       425u  /* Dive */
#define HM_FIELD_ITEM_HM07       1178u /* Rock Climb (extended AL8/TML1 HM) */

#define HM_FIELD_MOVE_CUT         15u
#define HM_FIELD_MOVE_FLY         19u
#define HM_FIELD_MOVE_SURF        57u
#define HM_FIELD_MOVE_STRENGTH    70u
#define HM_FIELD_MOVE_DIG         91u
#define HM_FIELD_MOVE_TELEPORT    100u
#define HM_FIELD_MOVE_WATERFALL   127u
#define HM_FIELD_MOVE_SOFTBOILED  135u
#define HM_FIELD_MOVE_FLASH       148u
#define HM_FIELD_MOVE_MILK_DRINK  208u
#define HM_FIELD_MOVE_SWEET_SCENT 230u
#define HM_FIELD_MOVE_DIVE        291u
#define HM_FIELD_MOVE_ROCK_CLIMB  431u
#define HM_FIELD_MOVE_CHATTER     448u

#define HM_FIELD_EVT_CUT         0u
#define HM_FIELD_EVT_SURF        1u
#define HM_FIELD_EVT_WATERFALL   2u
#define HM_FIELD_EVT_STRENGTH    3u
#define HM_FIELD_EVT_FLY         4u
#define HM_FIELD_EVT_DIVE        10u

#define HM_FIELD_RESULT_DONE        0u  /* PARTY_LIST_RESULT_DONE */
#define HM_FIELD_RESULT_CUT         11u /* PARTY_LIST_RESULT_CUT */
#define HM_FIELD_RESULT_FLY         15u /* PARTY_LIST_RESULT_FLY */
#define HM_FIELD_RESULT_FLASH       16u /* PARTY_LIST_RESULT_FLASH */
#define HM_FIELD_RESULT_TELEPORT    17u /* PARTY_LIST_RESULT_TELEPORT */
#define HM_FIELD_RESULT_DIG         18u /* PARTY_LIST_RESULT_DIG */
#define HM_FIELD_RESULT_SWEET_SCENT 19u /* PARTY_LIST_RESULT_SWEET_SCENT */
#define HM_FIELD_RESULT_CHATTER     20u /* PARTY_LIST_RESULT_CHATTER */
#define HM_FIELD_RESULT_MILK_DRINK  22u /* PARTY_LIST_RESULT_MILK_DRINK */
#define HM_FIELD_RESULT_SOFTBOILED  23u /* PARTY_LIST_RESULT_SOFTBOILED */

typedef struct {
    uint16_t item_id;
    uint16_t move_id;
    uint8_t  event_kind;
} HmFieldEntry;

static const HmFieldEntry kHmFieldTable[7] = {
    { HM_FIELD_ITEM_HM01, HM_FIELD_MOVE_CUT,        HM_FIELD_EVT_CUT       },
    { HM_FIELD_ITEM_HM02, HM_FIELD_MOVE_FLY,        HM_FIELD_EVT_FLY       },
    { HM_FIELD_ITEM_HM03, HM_FIELD_MOVE_SURF,       HM_FIELD_EVT_SURF      },
    { HM_FIELD_ITEM_HM04, HM_FIELD_MOVE_STRENGTH,   HM_FIELD_EVT_STRENGTH  },
    { HM_FIELD_ITEM_HM05, HM_FIELD_MOVE_WATERFALL,  HM_FIELD_EVT_WATERFALL },
    { HM_FIELD_ITEM_HM06, HM_FIELD_MOVE_DIVE,       HM_FIELD_EVT_DIVE      },
    { HM_FIELD_ITEM_HM07, HM_FIELD_MOVE_ROCK_CLIMB, HM_FIELD_EVENT_NONE    },
};

/*
 * Field moves that can be activated directly by pressing A in the overworld
 * (trees, water, boulders/Abyssal Ruins 3F pillar, waterfalls, Undella Bay dive
 * spots, rock-climb walls). Omitting them from the Party Menu prevents menu
 * overflow (PARTY_LIST_MENU_MAX = 8 alongside Summary/Switch/Item/Move Relearner/Quit).
 */
static inline bool hm_field_is_overworld_activated_move(uint16_t move_id)
{
    switch (move_id) {
    case HM_FIELD_MOVE_CUT:
    case HM_FIELD_MOVE_SURF:
    case HM_FIELD_MOVE_STRENGTH:
    case HM_FIELD_MOVE_WATERFALL:
    case HM_FIELD_MOVE_DIVE:
    case HM_FIELD_MOVE_ROCK_CLIMB:
        return true;
    default:
        return false;
    }
}

/*
 * Return the PARTY_LIST_RESULT_* code for a known field move that belongs in
 * the Party Menu, or 0 (PARTY_LIST_RESULT_DONE) for non-field moves and moves
 * activated directly in the overworld.
 */
static inline uint32_t hm_field_party_menu_known_move_result(uint16_t move_id)
{
    switch (move_id) {
    case HM_FIELD_MOVE_FLY:
        return HM_FIELD_RESULT_FLY;
    case HM_FIELD_MOVE_FLASH:
        return HM_FIELD_RESULT_FLASH;
    case HM_FIELD_MOVE_TELEPORT:
        return HM_FIELD_RESULT_TELEPORT;
    case HM_FIELD_MOVE_DIG:
        return HM_FIELD_RESULT_DIG;
    case HM_FIELD_MOVE_SWEET_SCENT:
        return HM_FIELD_RESULT_SWEET_SCENT;
    case HM_FIELD_MOVE_CHATTER:
        return HM_FIELD_RESULT_CHATTER;
    case HM_FIELD_MOVE_MILK_DRINK:
        return HM_FIELD_RESULT_MILK_DRINK;
    case HM_FIELD_MOVE_SOFTBOILED:
        return HM_FIELD_RESULT_SOFTBOILED;
    default:
        return HM_FIELD_RESULT_DONE;
    }
}

/* Untaught HMs shown in the Party Menu: only menu-only HMs (overworld-activated
 * Cut/Surf/Waterfall/Strength/Dive are triggered directly in the overworld). */
static const uint8_t kHmPartyMenuOrder[1] = {
    HM_FIELD_EVT_FLY,
};

static inline uint16_t hm_field_move_to_item(uint16_t move_id)
{
    for (uint32_t i = 0u; i < 7u; ++i) {
        if (kHmFieldTable[i].move_id == move_id) {
            return kHmFieldTable[i].item_id;
        }
    }
    return 0u;
}

static inline uint16_t hm_field_event_to_item(uint32_t event_kind)
{
    if (event_kind == HM_FIELD_EVENT_NONE) {
        return 0u;
    }
    for (uint32_t i = 0u; i < 7u; ++i) {
        if (kHmFieldTable[i].event_kind == event_kind) {
            return kHmFieldTable[i].item_id;
        }
    }
    return 0u;
}

static inline uint16_t hm_field_event_to_move(uint32_t event_kind)
{
    if (event_kind == HM_FIELD_EVENT_NONE) {
        return 0u;
    }
    for (uint32_t i = 0u; i < 7u; ++i) {
        if (kHmFieldTable[i].event_kind == event_kind) {
            return kHmFieldTable[i].move_id;
        }
    }
    return 0u;
}

static inline uint16_t hm_field_party_menu_move(uint32_t menu_item)
{
    if (menu_item < HM_FIELD_PARTY_MENU_BASE || menu_item > HM_FIELD_PARTY_MENU_MAX) {
        return 0u;
    }
    return hm_field_event_to_move(menu_item - HM_FIELD_PARTY_MENU_BASE);
}

static inline uint32_t hm_field_party_menu_result(uint32_t menu_item)
{
    if (hm_field_party_menu_move(menu_item) == 0u) {
        return 0u;
    }
    return HM_FIELD_RESULT_CUT + (menu_item - HM_FIELD_PARTY_MENU_BASE);
}

typedef bool (*HmFieldHasItemFn)(void *ctx, uint16_t item_id);
typedef bool (*HmFieldKnowsMoveFn)(void *ctx, uint32_t slot, uint16_t move_id);
typedef bool (*HmFieldCanLearnSlotFn)(void *ctx, uint32_t slot, uint16_t item_id);
typedef bool (*HmFieldCanLearnMonFn)(void *ctx, uint16_t item_id);
typedef bool (*HmFieldCanUseHereFn)(void *ctx, uint32_t event_kind);

/*
 * Return the first party slot (0..party_count-1) that can perform `move_id`, or
 * HM_FIELD_PARTY_NONE (6) if none qualifies.
 *
 * Pass 1 preserves vanilla behavior (first non-egg party member that knows `move_id`).
 * Pass 2 falls back to the first non-egg party member that can learn the HM item when
 * `move_id` is an HM, outside-battle clearance is granted, and the HM item is in the Bag.
 */
static inline uint32_t hm_field_find_party_slot(
    uint32_t party_count,
    uint16_t move_id,
    bool allowed_outside_battle,
    HmFieldHasItemFn has_item_fn,
    HmFieldKnowsMoveFn knows_move_fn,
    HmFieldCanLearnSlotFn can_learn_fn,
    void *ctx)
{
    uint16_t hm_item = hm_field_move_to_item(move_id);
    if (party_count > HM_FIELD_PARTY_NONE) {
        party_count = HM_FIELD_PARTY_NONE;
    }
    if (hm_item != 0u && !allowed_outside_battle) {
        return HM_FIELD_PARTY_NONE;
    }
    if (knows_move_fn != (HmFieldKnowsMoveFn)0) {
        for (uint32_t i = 0u; i < party_count; ++i) {
            if (knows_move_fn(ctx, i, move_id)) {
                return i;
            }
        }
    }
    if (hm_item != 0u &&
        has_item_fn != (HmFieldHasItemFn)0 &&
        can_learn_fn != (HmFieldCanLearnSlotFn)0 &&
        has_item_fn(ctx, hm_item)) {
        for (uint32_t i = 0u; i < party_count; ++i) {
            if (can_learn_fn(ctx, i, hm_item)) {
                return i;
            }
        }
    }
    return HM_FIELD_PARTY_NONE;
}

/*
 * Collect virtual Party Menu item IDs (HM_FIELD_PARTY_MENU_BASE + HM_EVENT_*) for
 * untaught HMs that this Pokemon can use right here outside of battle.
 */
static inline uint32_t hm_field_collect_party_menu_items(
    bool is_egg,
    const uint16_t known_moves[4],
    uint32_t max_out,
    HmFieldHasItemFn has_item_fn,
    HmFieldCanLearnMonFn can_learn_fn,
    HmFieldCanUseHereFn can_use_here_fn,
    void *ctx,
    uint16_t *out_menu_items)
{
    uint32_t count = 0u;
    if (is_egg || max_out == 0u || out_menu_items == (uint16_t *)0 ||
        has_item_fn == (HmFieldHasItemFn)0 ||
        can_learn_fn == (HmFieldCanLearnMonFn)0 ||
        can_use_here_fn == (HmFieldCanUseHereFn)0) {
        return 0u;
    }
    for (uint32_t i = 0u; i < (uint32_t)(sizeof(kHmPartyMenuOrder) / sizeof(kHmPartyMenuOrder[0])) && count < max_out; ++i) {
        uint32_t kind = kHmPartyMenuOrder[i];
        uint16_t item_id = hm_field_event_to_item(kind);
        uint16_t move_id = hm_field_event_to_move(kind);
        bool already_known = false;
        if (item_id == 0u || move_id == 0u) {
            continue;
        }
        for (uint32_t s = 0u; s < 4u; ++s) {
            if (known_moves[s] == move_id) {
                already_known = true;
                break;
            }
        }
        if (already_known) {
            continue;
        }
        if (!can_use_here_fn(ctx, kind)) {
            continue;
        }
        if (!has_item_fn(ctx, item_id)) {
            continue;
        }
        if (!can_learn_fn(ctx, item_id)) {
            continue;
        }
        out_menu_items[count++] = (uint16_t)(HM_FIELD_PARTY_MENU_BASE + kind);
    }
    return count;
}

/*
 * Count non-empty move slots (0..4) for standalone move forgetting in Summary.
 */
static inline uint32_t hm_field_count_known_moves(const uint16_t moves[4])
{
    uint32_t n = 0u;
    for (uint32_t i = 0u; i < 4u; ++i) {
        if (moves[i] != 0u) {
            ++n;
        }
    }
    return n;
}

/*
 * Any move (including HMs) can be forgotten standalone as long as the Pokemon
 * keeps at least one move.
 */
static inline bool hm_field_can_forget_move_slot(const uint16_t moves[4], uint32_t slot)
{
    if (slot >= 4u || moves[slot] == 0u) {
        return false;
    }
    return hm_field_count_known_moves(moves) > 1u;
}

/*
 * Return the next valid move cursor slot after shifting moves above `deleted_slot` down.
 */
static inline uint8_t hm_field_post_forget_cursor(const uint16_t moves_after[4], uint32_t deleted_slot)
{
    uint32_t n = hm_field_count_known_moves(moves_after);
    if (n == 0u) {
        return 0u;
    }
    if (deleted_slot >= n) {
        return (uint8_t)(n - 1u);
    }
    return (uint8_t)deleted_slot;
}

#endif /* BOUNDLESS_HM_FIELD_POLICY_H */
