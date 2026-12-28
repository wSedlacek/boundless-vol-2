#include "vol3_fracture.h"

#include <stdio.h>
#include <string.h>

#if !defined(BB2_HOST_TEST)
#include "bb2_ext_save.h"
#include "battle/battle_main.h"
#include "battle/battle_pokemon_param.h"
#include "battle/battle_result.h"
#include "battle/view/view_core.h"
#include "constants/battle.h"
#include "constants/battle_view_effects.h"
#include "constants/directions.h"
#include "constants/flags.h"
#include "constants/items.h"
#include "constants/moves.h"
#include "field/event/event_hm_event.h"
#include "field/script/script.h"
#include "field/script/script_event.h"
#include "gfl/text/text_string_buffer.h"
#include "move_effect/move_effect_battle_view_effect.h"
#include "pml/pml_move_tool.h"
#include "system/game/game_field_event.h"
#include "system/save_data/save_data_bag.h"
#include "vol3_ui_events.h"
#include "constants/pokemon.h"
#include "constants/sound.h"
#include "constants/vars.h"
#include "field/event/event_data.h"
#include "field/event/event_map_change.h"
#include "field/map/map.h"
#include "field/player/player.h"
#include "field/player/player_state.h"
#include "gfl/heap/heap.h"
#include "gfl/save/save_backup_system.h"
#include "pml/pml_pokemon_party.h"
#include "system/battle/battle_setup.h"
#include "system/game/game_data.h"
#include "system/game/game_event.h"
#include "system/game/game_event_work.h"
#include "system/game/game_system.h"
#include "system/save_data/save_data_box.h"
#include "system/save_data/save_data_player.h"
#include "system/save_data/save_data_pokedex.h"
#include "system/save_data/save_data_save_control.h"
#include "system/sound/sound_system.h"
#include "system/zone/zone_data.h"
#include "vol3_campaign.h"
#include "vol3_fracture_ui.h"
#include "vol3_reunion.h"
#include "vol3_ui_events.h"

#ifdef SDK_PORT_3DS
extern void NitroPort_Log(const char *fmt, ...);
#else
static void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
#endif
#endif /* !BB2_HOST_TEST */

bool vol3_fracture_should_trigger_for_state(uint16_t trainer_id, uint16_t zone_id, bool is_victory)
{
    if (!is_victory || vol3_is_bw1_era()) {
        return false;
    }
    if (vol3_save_get_campaign_stage() != VOL3_STAGE_ACT2) {
        return false;
    }
    return trainer_id == VOL3_GHETSIS_GIANT_CHASM_TRAINER_ID &&
           zone_id == VOL3_GIANT_CHASM_CAVE_ZONE_ID;
}

bool vol3_fracture_should_trigger_return1_for_state(uint16_t trainer_id, uint16_t zone_id, bool is_victory)
{
    if (!is_victory || vol3_is_bw1_era()) {
        return false;
    }
    if (vol3_save_get_campaign_stage() != VOL3_STAGE_ACT3_HILBERT_FOUND) {
        return false;
    }
    return trainer_id == VOL3_GHETSIS_GIANT_CHASM_TRAINER_ID &&
           zone_id == VOL3_GIANT_CHASM_CAVE_ZONE_ID;
}

bool vol3_fracture_check_lethal_lockout_core(
    uint16_t trainer_id,
    uint16_t zone_id,
    bool target_is_enemy,
    uint32_t enemy_alive_count,
    int32_t target_hp,
    uint16_t *io_damage)
{
    if (!target_is_enemy || enemy_alive_count != 1u || io_damage == NULL || target_hp <= 0) {
        return false;
    }
    if (!vol3_fracture_should_trigger_for_state(trainer_id, zone_id, true)) {
        return false;
    }
    if ((int32_t)(*io_damage) < target_hp) {
        return false;
    }
    /* Clamp damage so Ghetsis's final Pokemon survives at 1 HP and never faints. */
    *io_damage = (target_hp > 1) ? (uint16_t)(target_hp - 1) : 0u;
    return true;
}

bool vol3_fracture_check_faint_lockout_core(
    uint16_t trainer_id,
    uint16_t zone_id,
    bool target_is_enemy,
    uint32_t enemy_alive_count)
{
    if (!target_is_enemy || enemy_alive_count != 1u) {
        return false;
    }
    return vol3_fracture_should_trigger_for_state(trainer_id, zone_id, true);
}

bool vol3_fracture_apply_transition_core(
    void *rosa_blocks, uint32_t rosa_blocks_size,
    void *rosa_extra, uint32_t rosa_extra_size,
    void *live_dex_buf, uint32_t live_dex_size,
    bool *out_need_clear_live_roster,
    bool *out_need_aspertia_spawn)
{
    if (out_need_clear_live_roster != NULL) {
        *out_need_clear_live_roster = false;
    }
    if (out_need_aspertia_spawn != NULL) {
        *out_need_aspertia_spawn = false;
    }
    if (vol3_is_bw1_era() || vol3_save_get_campaign_stage() != VOL3_STAGE_ACT2) {
        return false;
    }
    if (!rosa_blocks || !rosa_blocks_size || !rosa_extra || !live_dex_buf || !live_dex_size) {
        return false;
    }
    if (!vol3_rosa_checkpoint(rosa_blocks, rosa_blocks_size, rosa_extra, rosa_extra_size, false)) {
        return false;
    }
    if (!vol3_dex_snapshot_save(VOL3_DEX_SLOT_ACT2, live_dex_buf, live_dex_size)) {
        return false;
    }
    vol3_save_set_act2_fracture_vault_active(true);

    if (vol3_save_get_state()->bw1_completed != 0u) {
        /* Order 1 (Hilbert -> Rosa -> Fracture -> Title -> Act III):
         * Pokédex never resets; ensure union with Act I snapshot while activating Hilbert's Owner ID lock. */
        if (live_dex_size == VOL3_STOCK_DEX_BYTES && vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT1)) {
            uint8_t dex1_snap[VOL3_STOCK_DEX_BYTES];
            if (!vol3_dex_snapshot_load(VOL3_DEX_SLOT_ACT1, dex1_snap, live_dex_size) ||
                !vol3_dex_merge_into(live_dex_buf, dex1_snap, live_dex_size)) {
                return false;
            }
        }
        vol3_save_set_hilbert_dex_active(true);
        vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_JOHTO);
        vol3_save_set_pending_scene(VOL3_SCENE_ACT3_WAKE);
        if (out_need_clear_live_roster != NULL) {
            *out_need_clear_live_roster = true;
        }
        if (out_need_aspertia_spawn != NULL) {
            *out_need_aspertia_spawn = true;
        }
    } else {
        /* Order 2 (Rosa -> Fracture -> Title -> Act I -> Title -> Act III):
         * Keep Rosa's Act II checkpoint safely in 0x180000 and launch Hilbert's Act I on Continue. */
        vol3_save_set_campaign_stage(VOL3_STAGE_ACT2_FRACTURED);
        vol3_save_set_pending_scene(VOL3_SCENE_MEMORIES);
    }
    return true;
}

bool vol3_fracture_apply_return_from_act1_core(
    void *rosa_blocks, uint32_t rosa_blocks_size,
    void *rosa_extra, uint32_t rosa_extra_size,
    void *live_dex_buf, uint32_t live_dex_size,
    bool *out_need_clear_live_roster,
    bool *out_need_aspertia_spawn)
{
    if (out_need_clear_live_roster != NULL) {
        *out_need_clear_live_roster = false;
    }
    if (out_need_aspertia_spawn != NULL) {
        *out_need_aspertia_spawn = false;
    }
    if (!rosa_blocks || !rosa_blocks_size || !rosa_extra || !live_dex_buf || !live_dex_size) {
        return false;
    }
    if (!vol3_save_is_act2_fracture_vault_active()) {
        return false;
    }
    /* Snapshot Hilbert's live Pokédex before restoring Rosa's 0x180000 world state; Pokédex never resets. */
    if (!vol3_dex_snapshot_save(VOL3_DEX_SLOT_ACT1, live_dex_buf, live_dex_size)) {
        return false;
    }
    /* Non-destructive restore from 0x180000: keeps 0x180000 + act2_fracture_vault_active=1 as Vault #2! */
    if (!vol3_rosa_checkpoint(rosa_blocks, rosa_blocks_size, rosa_extra, rosa_extra_size, true)) {
        return false;
    }
    if (live_dex_size == VOL3_STOCK_DEX_BYTES && vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT2)) {
        uint8_t dex2_snap[VOL3_STOCK_DEX_BYTES];
        if (!vol3_dex_snapshot_load(VOL3_DEX_SLOT_ACT2, dex2_snap, live_dex_size) ||
            !vol3_dex_merge_into(live_dex_buf, dex2_snap, live_dex_size)) {
            return false;
        }
    }
    vol3_set_active_era(VOL3_ERA_BW2);
    vol3_save_set_hilbert_dex_active(true);
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_JOHTO);
    if (out_need_clear_live_roster != NULL) {
        *out_need_clear_live_roster = true;
    }
    if (out_need_aspertia_spawn != NULL) {
        *out_need_aspertia_spawn = true;
    }
    return true;
}

static bool vol3_vault2_scan(
    const Vol3Vault2Layout *layout,
    Vol3Vault2IsOccupiedFn is_occupied,
    Vol3Vault2InsertBoxMonFn insert_mon,
    void *ctx,
    uint16_t *out_count)
{
    if (out_count != NULL) {
        *out_count = 0u;
    }
    if (layout == NULL || is_occupied == NULL || layout->box_tray_offsets == NULL ||
        layout->party_mon_stride < VOL3_BOX_MON_RAW_BYTES) {
        return false;
    }
    if (!vol3_rosa_checkpoint_verify(layout->save_size, layout->extra_size)) {
        return false;
    }

    uint16_t total = 0u;
    uint8_t mon136[VOL3_BOX_MON_RAW_BYTES];

    /* 1. Rosa's Act II Party (0..6 mons; first 136 bytes of PartyPkm are BoxPkm). */
    int32_t party_count = 0;
    if (!vol3_rosa_checkpoint_read_slice(layout->party_count_offset, &party_count, (uint32_t)sizeof(party_count))) {
        return false;
    }
    if (party_count < 0) {
        party_count = 0;
    }
    if (party_count > 6) {
        party_count = 6;
    }
    for (int32_t i = 0; i < party_count; ++i) {
        uint32_t off = layout->party_mons_offset + ((uint32_t)i * layout->party_mon_stride);
        if (!vol3_rosa_checkpoint_read_slice(off, mon136, VOL3_BOX_MON_RAW_BYTES)) {
            return false;
        }
        if (!is_occupied(mon136, ctx)) {
            continue;
        }
        if (insert_mon != NULL && !insert_mon(mon136, ctx)) {
            return false;
        }
        total++;
    }

    /* 2. Rosa's Act II Day Care slots (0..2 mons). */
    if (layout->has_daycare) {
        for (uint32_t slot = 0u; slot < 2u; ++slot) {
            uint32_t used = 0u;
            if (!vol3_rosa_checkpoint_read_slice(layout->daycare_used_offsets[slot], &used, (uint32_t)sizeof(used))) {
                return false;
            }
            if (used == 0u) {
                continue;
            }
            if (!vol3_rosa_checkpoint_read_slice(layout->daycare_pkm_offsets[slot], mon136, VOL3_BOX_MON_RAW_BYTES)) {
                return false;
            }
            if (!is_occupied(mon136, ctx)) {
                continue;
            }
            if (insert_mon != NULL && !insert_mon(mon136, ctx)) {
                return false;
            }
            total++;
        }
    }

    /* 3. Rosa's Act II PC Boxes (up to 40 boxes x 30 slots). */
    for (uint32_t tray = 0u; tray < layout->box_tray_count; ++tray) {
        uint32_t tray_base = layout->box_tray_offsets[tray];
        for (uint32_t slot = 0u; slot < layout->box_slots_per_tray; ++slot) {
            uint32_t off = tray_base + (slot * VOL3_BOX_MON_RAW_BYTES);
            if (!vol3_rosa_checkpoint_read_slice(off, mon136, VOL3_BOX_MON_RAW_BYTES)) {
                return false;
            }
            if (!is_occupied(mon136, ctx)) {
                continue;
            }
            if (insert_mon != NULL && !insert_mon(mon136, ctx)) {
                return false;
            }
            total++;
        }
    }

    if (out_count != NULL) {
        *out_count = total;
    }
    return true;
}

bool vol3_fracture_restore_vault2_core(
    const Vol3Vault2Layout *layout,
    void *live_dex_buf,
    uint32_t live_dex_size,
    Vol3Vault2IsOccupiedFn is_occupied,
    Vol3Vault2InsertBoxMonFn insert_mon,
    void *ctx,
    uint16_t *out_restored_count)
{
    if (out_restored_count != NULL) {
        *out_restored_count = 0u;
    }
    if ((vol3_is_bw1_era() && !vol3_save_is_true_ending()) || !vol3_save_is_act2_fracture_vault_active() ||
        vol3_save_get_campaign_stage() < VOL3_STAGE_ACT3_HILBERT_FOUND) {
        return false;
    }
    if (layout == NULL || is_occupied == NULL || insert_mon == NULL) {
        return false;
    }
    uint16_t restored = 0u;
    if (!vol3_vault2_scan(layout, is_occupied, insert_mon, ctx, &restored)) {
        return false;
    }
    /* Merge Rosa's Act II Dex2 back into her live Pokédex (Dex1 + Act III Johto). */
    if (live_dex_buf != NULL && live_dex_size == VOL3_STOCK_DEX_BYTES &&
        vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT2)) {
        uint8_t dex2_buf[VOL3_STOCK_DEX_BYTES];
        if (!vol3_dex_snapshot_load(VOL3_DEX_SLOT_ACT2, dex2_buf, live_dex_size) ||
            !vol3_dex_merge_into(live_dex_buf, dex2_buf, live_dex_size)) {
            return false;
        }
    }
    vol3_save_set_act2_fracture_vault_active(false);
    vol3_save_set_hilbert_dex_active(false);
    if (vol3_save_get_campaign_stage() < VOL3_STAGE_RETURN1_CLEARED) {
        vol3_save_set_campaign_stage(VOL3_STAGE_RETURN1_CLEARED);
    }
    if (out_restored_count != NULL) {
        *out_restored_count = restored;
    }
    return true;
}

bool vol3_story_apply_true_ending_core(void *live_dex_buf, uint32_t live_dex_size)
{
    if (vol3_save_get_campaign_stage() != VOL3_STAGE_RETURN1_CLEARED) {
        return false;
    }
    uint8_t ending = vol3_ending_for_answer(vol3_save_get_ideology_choice());
    if (ending == VOL3_ENDING_NONE) return false;
    vol3_save_set_campaign_stage(VOL3_STAGE_TRUE_ENDING);
    if (ending != VOL3_ENDING_HILBERT) {
        vol3_save_set_vault_claimed_count(vol3_save_get_state()->vault_mon_count);
        vol3_legacy_box_mark_claimed();
    }
    if (ending != VOL3_ENDING_ROSA) vol3_save_set_act2_fracture_vault_active(false);
    if (live_dex_buf != NULL && live_dex_size == VOL3_STOCK_DEX_BYTES) {
        uint8_t snap[VOL3_STOCK_DEX_BYTES];
        if (vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT1) &&
            vol3_dex_snapshot_load(VOL3_DEX_SLOT_ACT1, snap, live_dex_size)) {
            (void)vol3_dex_merge_into(live_dex_buf, snap, live_dex_size);
        }
        if (vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT2) &&
            vol3_dex_snapshot_load(VOL3_DEX_SLOT_ACT2, snap, live_dex_size)) {
            (void)vol3_dex_merge_into(live_dex_buf, snap, live_dex_size);
        }
    }
    vol3_save_set_hilbert_dex_active(false);
    return true;
}

uint16_t vol3_story_execute_action_core(
    uint16_t action,
    void *live_dex_buf,
    uint32_t live_dex_size,
    uint16_t *out_warp_zone)
{
    if (out_warp_zone != NULL) {
        *out_warp_zone = 0u;
    }
    uint16_t res = 0u;
    switch (action) {
    case VOL3_STORY_ACT_ACT3_FOOTING:
        if (vol3_save_get_campaign_stage() == VOL3_STAGE_ACT2_FRACTURED) {
            vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_JOHTO);
        }
        res = 1u;
        break;
    case VOL3_STORY_ACT_ESCAPE_BEGIN:
        if (!vol3_is_bw1_era() && vol3_save_get_campaign_stage() == VOL3_STAGE_ACT3_JOHTO &&
            vol3_save_get_act3_chapter() == VOL3_ACT3_CH_KANTO) {
            if (out_warp_zone != NULL) {
                *out_warp_zone = (uint16_t)VOL3_POWER_PLANT_CELLS_ZONE_ID;
            }
            res = 1u;
        }
        break;
    case VOL3_STORY_ACT_ESCAPE_JOIN:
        if (vol3_escape_active()) {
            if (out_warp_zone != NULL) {
                *out_warp_zone = (uint16_t)VOL3_POWER_PLANT_HALL_ZONE_ID;
            }
            res = 1u;
        }
        break;
    case VOL3_STORY_ACT_GAG_ENDING:
    case VOL3_STORY_ACT_WALK_THROUGH:
    case VOL3_STORY_ACT_STEP_ASHORE:
        res = 1u;
        break;
    case VOL3_STORY_ACT_RETURN1_GIANT_CHASM:
        if (!vol3_is_bw1_era() &&
            vol3_save_get_campaign_stage() == VOL3_STAGE_ACT3_HILBERT_FOUND &&
            vol3_save_get_act3_chapter() == VOL3_ACT3_CH_SHRINE_LIT) {
            if (out_warp_zone != NULL) {
                *out_warp_zone = (uint16_t)VOL3_GIANT_CHASM_CAVE_ZONE_ID;
            }
            res = 1u;
        }
        break;
    case VOL3_STORY_ACT_RETURN2_ACCUMULA:
        if (vol3_save_get_campaign_stage() == VOL3_STAGE_RETURN1_CLEARED) {
            if (out_warp_zone != NULL) {
                *out_warp_zone = (uint16_t)VOL3_BW1_ACCUMULA_ZONE;
            }
            res = 1u;
        }
        break;
    case VOL3_STORY_ACT_TRUE_ENDING:
        res = vol3_story_apply_true_ending_core(live_dex_buf, live_dex_size) ? 1u : 0u;
        break;
    case VOL3_STORY_ACT_CHASM_DRAGON_SURGE:
    case VOL3_STORY_ACT_CHASM_CELEBI_LEAF:
        res = 1u;
        break;
    default:
        break;
    }
    vol3_save_set_story_action_result(res);
    return res;
}

uint16_t vol3_story_write_virtual_work_core(
    uint16_t work_id,
    uint16_t val,
    void *live_dex_buf,
    uint32_t live_dex_size,
    uint16_t *out_warp_zone)
{
    if (out_warp_zone != NULL) {
        *out_warp_zone = 0u;
    }
    switch (work_id) {
    case VOL3_WORK_CAMPAIGN_STAGE:
        vol3_save_set_campaign_stage((uint8_t)val);
        return (uint16_t)vol3_save_get_campaign_stage();
    case VOL3_WORK_IDEOLOGY_CHOICE:
        vol3_save_set_ideology_choice((uint8_t)val);
        return (uint16_t)vol3_save_get_ideology_choice();
    case VOL3_WORK_ACT3_CHAPTER:
        vol3_save_set_act3_chapter((uint8_t)val);
        return (uint16_t)vol3_save_get_act3_chapter();
    case VOL3_WORK_STORY_ACTION:
        return vol3_story_execute_action_core(val, live_dex_buf, live_dex_size, out_warp_zone);
    case VOL3_BW1_WORK_IDEOLOGY:
        vol3_sync_bw1_ideology_from_work(val);
        return val;
    default:
        return val;
    }
}

/* Pure Act III Option A Mainland-First HM lockdown & progressive Johto Badge restoration policy.
 * Bitmask layout: bit i = Johto badge flag (0x3F62 + i):
 *   Gym #1 Morty   (Fog,     0x3F65, bit 3) -> HM03 Surf (422)
 *   Gym #2 Chuck   (Storm,   0x3F66, bit 4) -> HM02 Fly (421)
 *   Gym #3 Jasmine (Mineral, 0x3F67, bit 5) -> Route 37 / Violet West Gate (no HM)
 *   Gym #4 Falkner (Zephyr,  0x3F62, bit 0) -> HM04 Strength (423)
 *   Gym #5 Bugsy   (Hive,    0x3F63, bit 1) -> HM01 Cut (420)
 *   Gym #6 Whitney (Plain,   0x3F64, bit 2) -> Route 42 East (no HM)
 *   Gym #7 Pryce   (Glacier, 0x3F68, bit 6) -> No HM
 *   Gym #8 Clair   (Rising,  0x3F69, bit 7) -> HM05 Waterfall (424) & HM06 Dive (425) */
bool vol3_act3_hm_allowed_core(uint8_t stage, bool is_bw1, uint16_t item_id, uint8_t johto_badge_mask)
{
    if (is_bw1 || stage < VOL3_STAGE_ACT3_JOHTO || stage >= VOL3_STAGE_TRUE_ENDING) {
        return true;
    }
    switch (item_id) {
    case 422u: /* ITEM_HM03 Surf -> Gym #1 Morty (Fog Badge, 0x3F65, bit 3) */
        return (johto_badge_mask & (1u << 3)) != 0u;
    case 421u: /* ITEM_HM02 Fly -> Gym #2 Chuck (Storm Badge, 0x3F66, bit 4) */
        return (johto_badge_mask & (1u << 4)) != 0u;
    case 423u: /* ITEM_HM04 Strength -> Gym #4 Falkner (Zephyr Badge, 0x3F62, bit 0) */
        return (johto_badge_mask & (1u << 0)) != 0u;
    case 420u: /* ITEM_HM01 Cut -> Gym #5 Bugsy (Hive Badge, 0x3F63, bit 1) */
        return (johto_badge_mask & (1u << 1)) != 0u;
    case 424u: /* ITEM_HM05 Waterfall -> Gym #8 Clair (Rising Badge, 0x3F69, bit 7) */
        return (johto_badge_mask & (1u << 7)) != 0u;
    case 425u: /* ITEM_HM06 Dive -> Gym #8 Clair (Rising Badge, 0x3F69, bit 7) */
        return (johto_badge_mask & (1u << 7)) != 0u;
    default:
        return true;
    }
}

typedef struct {
    uint8_t     badge_bit;
    uint16_t    item_id;
    const char *title;
    const char *body;
} Vol3JohtoMegaReward;

/* Option A Mainland-First Act III Johto Gym Mega Stone rewards (chronological order).
 * Bit i corresponds to Johto badge flag (0x3F62 + i). */
static const Vol3JohtoMegaReward kJohtoMegaRewards[8] = {
    { 3u, 671u, "Sablenite received!",   "Morty entrusted you with Sablenite\nfor your Fog Badge victory!" },
    { 4u, 663u, "Heracronite received!", "Chuck entrusted you with Heracronite\nfor your Storm Badge victory!" },
    { 5u, 678u, "Steelixite received!",  "Jasmine gave you Steelixite\nfor your Mineral Badge victory!" },
    { 0u, 679u, "Pidgeotite received!",  "Falkner gave you Pidgeotite\nfor your Zephyr Badge victory!" },
    { 1u, 725u, "Golisopite received!",  "Bugsy entrusted you with Golisopite\nfor your Hive Badge victory!" },
    { 2u, 683u, "Lopunnite received!",   "Whitney gave you Lopunnite\nfor your Plain Badge victory!" },
    { 6u, 657u, "Abomasite received!",   "Pryce entrusted you with Abomasite\nfor your Glacier Badge victory!" },
    { 7u, 659u, "Gyaradosite received!", "Clair gave you Gyaradosite\nfor your Rising Badge victory!" },
};

uint16_t vol3_act3_johto_badge_mega_stone(uint8_t badge_bit);
uint16_t vol3_act3_johto_badge_mega_stone(uint8_t badge_bit)
{
    for (size_t i = 0u; i < (sizeof(kJohtoMegaRewards) / sizeof(kJohtoMegaRewards[0])); ++i) {
        if (kJohtoMegaRewards[i].badge_bit == badge_bit) {
            return kJohtoMegaRewards[i].item_id;
        }
    }
    return 0u;
}

#if !defined(BB2_HOST_TEST)

_Static_assert(sizeof(BoxPkm) == VOL3_BOX_MON_RAW_BYTES, "BoxPkm size must match VOL3_BOX_MON_RAW_BYTES");
_Static_assert(sizeof(PartyPkm) >= VOL3_BOX_MON_RAW_BYTES && sizeof(PartyPkm) <= VOL3_PARTY_MON_RAW_BYTES,
               "PartyPkm size must contain BoxPkm and fit inside VOL3_PARTY_MON_RAW_BYTES");
_Static_assert(sizeof(PokemonDexSave) == VOL3_STOCK_DEX_BYTES, "PokemonDexSave size must match VOL3_STOCK_DEX_BYTES");

static bool vol3_setup_is_ghetsis(const BattleSetup *setup)
{
    return setup != NULL &&
           setup->battleType == BTL_TYPE_TRAINER &&
           setup->trainers[1] != NULL &&
           setup->trainers[1]->trainerId == VOL3_GHETSIS_GIANT_CHASM_TRAINER_ID;
}

uint16_t vol3_fracture_get_active_zone_id(void)
{
    extern GameSystem *GSYS_GetActive(void);
    GameSystem *gsys = GSYS_GetActive();
    if (gsys == NULL) {
        return 0u;
    }
    GameData *gd = GSYS_GetGameData(gsys);
    if (gd == NULL) {
        return 0u;
    }
    PlayerState *ps = GameData_GetPlayerState(gd);
    return (ps != NULL) ? PlayerState_GetZoneID(ps) : 0u;
}

static u16 vol3_get_active_zone_id(void)
{
    return vol3_fracture_get_active_zone_id();
}

static bool sFractureLockoutActive = false;
static StringBuf *sLockoutStrBuf = NULL;

static void vol3_lockout_fill_strbuf(StringBuf *sb, const char *text)
{
    GFL_StringBufClear(sb);
    if (text == NULL) {
        return;
    }
    for (const u8 *p = (const u8 *)text; *p != 0u; ++p) {
        if (*p == (u8)'\n') {
            GFL_StringBufAppend(sb, CHAR_NEWLINE);
        } else if ((*p & 0xE0u) == 0xC0u && (p[1] & 0xC0u) == 0x80u) {
            u16 cp = (u16)(((u16)(p[0] & 0x1Fu) << 6) | (u16)(p[1] & 0x3Fu));
            GFL_StringBufAppend(sb, cp);
            ++p;
        } else {
            GFL_StringBufAppend(sb, (u16)(*p));
        }
    }
}

void vol3_fracture_reset_battle_lockout(void)
{
    sFractureLockoutActive = false;
    if (sLockoutStrBuf != NULL) {
        GFL_StringBufFree(sLockoutStrBuf);
        sLockoutStrBuf = NULL;
    }
}

bool vol3_fracture_is_lockout_active(void)
{
    return sFractureLockoutActive;
}

bool vol3_fracture_check_lethal_lockout(
    BattleMainModule *mainModule, BattlePokemonCon *pokemonCon, BattleMon *target, u16 *damage)
{
    if (mainModule == NULL || pokemonCon == NULL || target == NULL || damage == NULL) {
        return false;
    }
    BattleSetup *setup = GetBattleSetup(mainModule);
    if (!vol3_setup_is_ghetsis(setup)) {
        return false;
    }
    u8 playerSide = GetClientSide(mainModule, GetPlayerClientID(mainModule));
    u8 targetSide = GetSideFromMonID(GetMonID(target));
    bool targetIsEnemy = (targetSide != playerSide);
    u32 enemyAlive = 0u;
    for (u32 cid = 0u; cid < 4u; ++cid) {
        if (DoesClientExist(mainModule, cid) && GetClientSide(mainModule, (u8)cid) != playerSide) {
            BattleParty *party = GetPartyData(pokemonCon, cid);
            if (party != NULL) {
                enemyAlive += GetAlivePartyCount(party);
            }
        }
    }
    int32_t hp = (int32_t)GetBattleMonStat(target, BATTLEMON_HP);
    if (vol3_fracture_check_lethal_lockout_core(
            setup->trainers[1]->trainerId,
            vol3_get_active_zone_id(),
            targetIsEnemy,
            enemyAlive,
            hp,
            damage)) {
        sFractureLockoutActive = true;
        NitroPort_Log("[vol3] Giant Chasm mid-battle lockout triggered: Ghetsis final mon clamped to 1 HP\n");
        return true;
    }
    return false;
}

bool vol3_fracture_check_faint_lockout(
    BattleMainModule *mainModule, BattlePokemonCon *pokemonCon, BattleMon *target)
{
    if (mainModule == NULL || pokemonCon == NULL || target == NULL) {
        return false;
    }
    BattleSetup *setup = GetBattleSetup(mainModule);
    if (!vol3_setup_is_ghetsis(setup)) {
        return false;
    }
    u8 playerSide = GetClientSide(mainModule, GetPlayerClientID(mainModule));
    u8 targetSide = GetSideFromMonID(GetMonID(target));
    bool targetIsEnemy = (targetSide != playerSide);
    u32 enemyAlive = 0u;
    for (u32 cid = 0u; cid < 4u; ++cid) {
        if (DoesClientExist(mainModule, cid) && GetClientSide(mainModule, (u8)cid) != playerSide) {
            BattleParty *party = GetPartyData(pokemonCon, cid);
            if (party != NULL) {
                enemyAlive += GetAlivePartyCount(party);
            }
        }
    }
    if (vol3_fracture_check_faint_lockout_core(
            setup->trainers[1]->trainerId,
            vol3_get_active_zone_id(),
            targetIsEnemy,
            enemyAlive)) {
        sFractureLockoutActive = true;
        NitroPort_Log("[vol3] Giant Chasm mid-battle lockout triggered on direct faint effect (Perish Song/Destiny Bond)\n");
        return true;
    }
    return false;
}

enum {
    VOL3_LOCKOUT_SEQ_INIT = 0,
    VOL3_LOCKOUT_SEQ_WAIT_PULSE_MSG,
    VOL3_LOCKOUT_SEQ_WAIT_GLACIATE,
    VOL3_LOCKOUT_SEQ_WAIT_FREEZE,
    VOL3_LOCKOUT_SEQ_WAIT_RECALL,
    VOL3_LOCKOUT_SEQ_WAIT_LOCK_MSG_1,
    VOL3_LOCKOUT_SEQ_WAIT_LOCK_MSG_2,
    VOL3_LOCKOUT_SEQ_WAIT_SNOW_MSG,
    VOL3_LOCKOUT_SEQ_WAIT_GHETSIS_IN,
    VOL3_LOCKOUT_SEQ_WAIT_TAUNT_1,
    VOL3_LOCKOUT_SEQ_WAIT_TAUNT_2,
    VOL3_LOCKOUT_SEQ_WAIT_GHETSIS_WINS,
};

static void vol3_lockout_start_msg(BattleViewCore *viewCore, const char *text)
{
    if (sLockoutStrBuf == NULL) {
        sLockoutStrBuf = GFL_StringBufCreate(256, HEAPID_USER);
    }
    if (sLockoutStrBuf != NULL) {
        vol3_lockout_fill_strbuf(sLockoutStrBuf, text);
        BattleViewCore_StartMessageString(viewCore, sLockoutStrBuf, 0x78, NULL);
    }
}

BOOL vol3_fracture_run_lockout_client(BattleMainModule *mainModule, BattleViewCore *viewCore, s32 *seq)
{
    if (mainModule == NULL || viewCore == NULL || seq == NULL) {
        return TRUE;
    }
    switch (*seq) {
    case VOL3_LOCKOUT_SEQ_INIT:
        GFL_SoundBGMStopImmediate();
        /* Unexpected glacial frost wash across the cavern as Ghetsis's last Pokemon holds at 1 HP. */
        BattleViewEffect_StartPaletteFade(BATTLE_VIEW_EFFECT_FADE_STAGE_FIELD, 0, 10, 2, 0x7F50u);
        vol3_lockout_start_msg(
            viewCore,
            "Ghetsis's cane surged! A freezing\nshockwave tore across the cave!");
        *seq = VOL3_LOCKOUT_SEQ_WAIT_PULSE_MSG;
        break;
    case VOL3_LOCKOUT_SEQ_WAIT_PULSE_MSG:
        if (BattleViewCore_WaitMessage(viewCore)) {
            /* Unexpected Glaciate shockwave slams straight across Rosa's active Pokemon out of turn! */
            BattleViewCore_StartMoveEffect(
                viewCore,
                1u,
                0u,
                MOVE_GLACIATE,
                PML_MoveGetParam(MOVE_GLACIATE, MOVE_PARAM_TARGET),
                0u,
                0u);
            *seq = VOL3_LOCKOUT_SEQ_WAIT_GLACIATE;
        }
        break;
    case VOL3_LOCKOUT_SEQ_WAIT_GLACIATE:
        if (BattleViewCore_WaitMoveEffect(viewCore)) {
            u8 playerPos = BattlePositionToViewPosition(mainModule, 0);
            BattleMon *activeMon = BattleViewCore_GetMonAtViewPosition(viewCore, playerPos);
            if (activeMon != NULL && !IsFainted(activeMon)) {
                BattleViewCore_StartPositionEffect(viewCore, playerPos, BATTLE_VIEW_EFFECT_FREEZE);
                *seq = VOL3_LOCKOUT_SEQ_WAIT_FREEZE;
            } else {
                BattleViewEffect_StartPaletteFade(BATTLE_VIEW_EFFECT_FADE_STAGE_FIELD, 10, 7, 2, 0x3908u);
                vol3_lockout_start_msg(
                    viewCore,
                    "Your Pok\xC3\xA9" "dex shrieked and locked\nevery Pok\xC3\xA9 Ball on your belt!");
                *seq = VOL3_LOCKOUT_SEQ_WAIT_LOCK_MSG_1;
            }
        }
        break;
    case VOL3_LOCKOUT_SEQ_WAIT_FREEZE:
        if (BattleViewCore_WaitPositionEffect(viewCore)) {
            u8 playerPos = BattlePositionToViewPosition(mainModule, 0);
            BattleViewCore_StartSwitchOut(viewCore, playerPos, BATTLE_VIEW_EFFECT_RECALL);
            *seq = VOL3_LOCKOUT_SEQ_WAIT_RECALL;
        }
        break;
    case VOL3_LOCKOUT_SEQ_WAIT_RECALL:
        if (BattleViewCore_WaitSwitchOut(viewCore)) {
            BattleViewEffect_StartPaletteFade(BATTLE_VIEW_EFFECT_FADE_STAGE_FIELD, 10, 7, 2, 0x3908u);
            vol3_lockout_start_msg(
                viewCore,
                "Your Pok\xC3\xA9" "dex shrieked and locked\nevery Pok\xC3\xA9 Ball on your belt!");
            *seq = VOL3_LOCKOUT_SEQ_WAIT_LOCK_MSG_1;
        }
        break;
    case VOL3_LOCKOUT_SEQ_WAIT_LOCK_MSG_1:
        if (BattleViewCore_WaitMessage(viewCore)) {
            vol3_lockout_start_msg(
                viewCore,
                "Another Trainer's name flashed on\nthe screen... None will open!");
            *seq = VOL3_LOCKOUT_SEQ_WAIT_LOCK_MSG_2;
        }
        break;
    case VOL3_LOCKOUT_SEQ_WAIT_LOCK_MSG_2:
        if (BattleViewCore_WaitMessage(viewCore)) {
            vol3_lockout_start_msg(
                viewCore,
                "The snow blowing into the cave\nstopped in midair.");
            *seq = VOL3_LOCKOUT_SEQ_WAIT_SNOW_MSG;
        }
        break;
    case VOL3_LOCKOUT_SEQ_WAIT_SNOW_MSG:
        if (BattleViewCore_WaitMessage(viewCore)) {
            u8 oppClient = GetPlayerOpponentClientID(mainModule, 0);
            BattleViewEffect_SetTrainer(GetClientTrainerClass(mainModule, oppClient), 9, 0, 0, 0);
            BattleViewEffect_Start(BATTLE_VIEW_EFFECT_TRAINER_SLIDE_IN);
            *seq = VOL3_LOCKOUT_SEQ_WAIT_GHETSIS_IN;
        }
        break;
    case VOL3_LOCKOUT_SEQ_WAIT_GHETSIS_IN:
        if (!BattleViewEffect_IsBusy()) {
            vol3_lockout_start_msg(
                viewCore,
                "Ghetsis: Hear that click? Your old\nPok\xC3\xA9" "dex just sealed every Ball!");
            *seq = VOL3_LOCKOUT_SEQ_WAIT_TAUNT_1;
        }
        break;
    case VOL3_LOCKOUT_SEQ_WAIT_TAUNT_1:
        if (BattleViewCore_WaitMessage(viewCore)) {
            vol3_lockout_start_msg(
                viewCore,
                "Ghetsis: Not a single Pok\xC3\xA9mon can\nanswer you now. This bout is mine.");
            *seq = VOL3_LOCKOUT_SEQ_WAIT_TAUNT_2;
        }
        break;
    case VOL3_LOCKOUT_SEQ_WAIT_TAUNT_2:
        if (BattleViewCore_WaitMessage(viewCore)) {
            vol3_lockout_start_msg(
                viewCore,
                "Team Plasma Ghetsis won the\nbattle!");
            *seq = VOL3_LOCKOUT_SEQ_WAIT_GHETSIS_WINS;
        }
        break;
    case VOL3_LOCKOUT_SEQ_WAIT_GHETSIS_WINS:
        if (BattleViewCore_WaitMessage(viewCore)) {
            if (sLockoutStrBuf != NULL) {
                GFL_StringBufFree(sLockoutStrBuf);
                sLockoutStrBuf = NULL;
            }
            GFL_SoundBGMStopImmediate();
            return TRUE;
        }
        break;
    default:
        if (sLockoutStrBuf != NULL) {
            GFL_StringBufFree(sLockoutStrBuf);
            sLockoutStrBuf = NULL;
        }
        return TRUE;
    }
    return FALSE;
}

bool vol3_fracture_should_trigger_after_battle(GameData *gameData, const BattleSetup *setup)
{
    bool wasLockout = sFractureLockoutActive;
    vol3_fracture_reset_battle_lockout();
    if (gameData == NULL || !vol3_setup_is_ghetsis(setup)) {
        return false;
    }
    if (!wasLockout && setup->result != BATTLE_RESULT_VICTORY) {
        return false;
    }
    PlayerState *ps = GameData_GetPlayerState(gameData);
    u16 zoneId = (ps != NULL) ? PlayerState_GetZoneID(ps) : 0u;
    return vol3_fracture_should_trigger_for_state(
        setup->trainers[1]->trainerId,
        zoneId,
        true);
}

bool vol3_fracture_should_trigger_return1_after_battle(GameData *gameData, const BattleSetup *setup)
{
    if (gameData == NULL || !vol3_setup_is_ghetsis(setup)) {
        return false;
    }
    PlayerState *ps = GameData_GetPlayerState(gameData);
    u16 zoneId = (ps != NULL) ? PlayerState_GetZoneID(ps) : 0u;
    return vol3_fracture_should_trigger_return1_for_state(
        setup->trainers[1]->trainerId,
        zoneId,
        setup->result == BATTLE_RESULT_VICTORY);
}

static void vol3_clear_live_roster(SaveControl *save)
{
    if (save == NULL) {
        return;
    }
    PokemonParty *party = SaveControl_GetPokemonPartySave(save);
    if (party != NULL) {
        PokemonParty_Init(party);
    }
    BoxSaveAccessor *boxes = BoxSaveAccessor_Create(HEAPID_USER, save);
    if (boxes != NULL) {
        for (u32 tray = 0u; tray < BB2_BOX_MAX_TRAY; ++tray) {
            BoxTraySave *box = BoxSaveAccessor_GetBox(boxes, tray);
            if (box != NULL) {
                initFullBox(box);
            }
        }
        BoxSaveAccessor_Free(boxes);
    }
    DayCareSave *dayCare = getDaycareBlockAddress(save);
    if (dayCare != NULL) {
        for (int slot = 0; slot < DAY_CARE_SLOTS; ++slot) {
            DayCareSave_DisablePkmStatus(dayCare, slot);
        }
    }
}

static void vol3_set_continue_spawn(
    SaveControl *save, GameData *gameData, u16 zone_id, VecFx32 pos, u16 rotation)
{
    if (save == NULL) {
        return;
    }

    if (gameData != NULL) {
        PlayerState *ps = GameData_GetPlayerState(gameData);
        if (ps != NULL) {
            PlayerState_SetZoneID(ps, zone_id);
            PlayerState_SetWPosition(ps, &pos);
            PlayerState_SetIsRail(ps, FALSE);
            PlayerState_SetRotation(ps, rotation);
            SaveControl_SavePlayerState(save, ps);
        }
    }

    PlayerSave *playerSave = SaveControl_GetPlayerSave(save);
    if (playerSave != NULL) {
        playerSave->location.zoneId = zone_id;
        playerSave->location.pos = pos;
        playerSave->location.rotation = (s16)rotation;
        playerSave->location.isRail = FALSE;
        playerSave->location.exState = 0u;
        PlayerSave_SetPlaceNameZoneID(playerSave, zone_id);
        /* A fresh Continue rebuild uses nowSpawn, not location. The house fly point
         * would start the kitchen walk at the table and take Hilbert into the wall. */
        if (vol3_save_is_true_ending()) {
            ZoneSpawnInfo *spawn = PlayerSave_GetNowSpawnZone(playerSave);
            CreateZoneChangeData(spawn, zone_id, (s16)rotation, pos.x, pos.y, pos.z);
            *PlayerSave_GetNextSpawnZone(playerSave) = *spawn;
            /* Return locations are table indices, not zone IDs. */
            SetCurrentTeleportOrDeathZone(gameData, vol3_is_bw1_era() ? 1u : 18u);
            GameData_SetEscapeRopeZone(gameData, spawn);
        } else {
            LoadZoneSpawnInfoCheckRail(PlayerSave_GetNowSpawnZone(playerSave), zone_id);
            LoadZoneSpawnInfoCheckRail(PlayerSave_GetNextSpawnZone(playerSave), zone_id);
        }
    }

    /* Trigger EventFieldContinue's fresh zone/actor rebuild on Continue without running script 0x83b. */
    EventWork *ew = (gameData != NULL) ? GameData_GetEventWork(gameData) : getConstDataBlock(save);
    if (ew != NULL) {
        EventWork_FlagSet(ew, EVENT_FLAG_CONTINUE_SCRIPT);
        u16 *contScript = EventWork_GetWorkPtr(ew, EVENT_WORK_CONTINUE_SCRIPT);
        if (contScript != NULL) {
            *contScript = 0u;
        }
    }
}

static void vol3_set_aspertia_house_spawn(SaveControl *save, GameData *gameData)
{
    VecFx32 pos;
    LoadZoneFlyPositionToVecFx32((u16)VOL3_ASPERTIA_HOUSE_ZONE_ID, &pos);
    vol3_set_continue_spawn(save, gameData, (u16)VOL3_ASPERTIA_HOUSE_ZONE_ID, pos, 0u);
}

bool vol3_fracture_execute(GameData *gameData)
{
    if (gameData == NULL || vol3_is_bw1_era() ||
        vol3_save_get_campaign_stage() != VOL3_STAGE_ACT2) {
        return false;
    }
    SaveControl *save = GameData_GetSaveControl(gameData);
    if (save == NULL) {
        return false;
    }
    PlayerState *ps = GameData_GetPlayerState(gameData);
    if (ps != NULL) {
        SaveControl_SavePlayerState(save, ps);
    }
    u32 size = 0u;
    void *blocks = SaveData_GetData(save->sv, &size);
    PokemonDexSave *dex = GameData_GetPokedex(gameData);
    if (blocks == NULL || size == 0u || dex == NULL) {
        return false;
    }
    /* Snapshot Rosa's full Act II save into 0x180000 without wiping live RAM buffers. */
    if (!vol3_checkpoint_snapshot_rosa(blocks, size)) {
        return false;
    }
    if (!vol3_dex_snapshot_save(VOL3_DEX_SLOT_ACT2, dex, (uint32_t)sizeof(*dex))) {
        return false;
    }
    vol3_save_set_act2_fracture_vault_active(true);

    if (vol3_save_get_state()->bw1_completed != 0u) {
        /* Order 1: Hilbert already finished Act I -> Act III wake-up in Aspertia House.
         * Pokédex never resets; merge Act I snapshot BEFORE clearing live roster/HMs. */
        if (vol3_dex_snapshot_exists(VOL3_DEX_SLOT_ACT1)) {
            PokemonDexSave dex1_snap;
            if (!vol3_dex_snapshot_load(VOL3_DEX_SLOT_ACT1, &dex1_snap, (uint32_t)sizeof(dex1_snap)) ||
                !vol3_dex_merge_into(dex, &dex1_snap, (uint32_t)sizeof(*dex))) {
                return false;
            }
        }
        vol3_clear_live_roster(save);
        vol3_act3_vault_hms(save);
        vol3_save_set_hilbert_dex_active(true);
        vol3_set_aspertia_house_spawn(save, gameData);
        vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_JOHTO);
        vol3_save_set_pending_scene(VOL3_SCENE_ACT3_WAKE);
        NitroPort_Log("[vol3] Giant Chasm Fracture (Order 1): Vault #2 sealed, advancing to Act III (z=428)\n");
    } else {
        /* Order 2: Rosa played Act II first -> Title Screen -> Act I (Hilbert). */
        vol3_save_set_campaign_stage(VOL3_STAGE_ACT2_FRACTURED);
        vol3_save_set_pending_scene(VOL3_SCENE_MEMORIES);
        NitroPort_Log("[vol3] Giant Chasm Fracture (Order 2): Vault #2 sealed, queuing Act I Memories\n");
    }
    return true;
}

static u8 sFractureSaveRetries;

#define VOL3_GIANT_CHASM_DEFEAT_SCR_ID     12u
#define VOL3_FLAG_HIDE_CHASM_DEFEAT_CAST   0x3E61u
#define VOL3_WORK_FOLLOWER_TOGGLE          0x5004u

static void prepare_chasm_battle(EventWork *ew)
{
    if (ew == NULL) {
        return;
    }
    /* Cave entry 2 uses work 3 to position Ghetsis and the freed dragon after defusion. */
    u16 *story = EventWork_GetWorkPtr(ew, VOL3_GIANT_CHASM_STORY_WORK_ID);
    if (story != NULL) {
        *story = 3u;
    }
    u16 *follower = EventWork_GetWorkPtr(ew, VOL3_WORK_FOLLOWER_TOGGLE);
    if (follower != NULL) {
        *follower = 3u;
    }
    EventWork_FlagReset(ew, 0x0375u); /* Ghetsis */
    EventWork_FlagReset(ew, 0x0376u); /* N */
    EventWork_FlagReset(ew, 0x0378u); /* Zekrom or Reshiram */
    EventWork_FlagSet(ew, 0x0379u);   /* Fused Kyurem */
    EventWork_FlagSet(ew, 0x03C8u);   /* Shadow Triad */
    EventWork_FlagSet(ew, 0x03C9u);   /* Colress */
    EventWork_FlagSet(ew, VOL3_FLAG_HIDE_CHASM_DEFEAT_CAST);
}

static GameEventReturnCode vol3_fracture_exit_callback(GameEvent *event, u32 *state, void *data)
{
    GameSystem *gsys = GameEvent_GetGameSystem(event);
    GameData *gameData = GSYS_GetGameData(gsys);
    (void)data;

    if (*state == 0u) {
        prepare_chasm_battle(gameData != NULL ? GameData_GetEventWork(gameData) : NULL);
        GFL_SoundBGMStopImmediate();
        GameEvent_ChainNext(event, vol3_fracture_ui_create_lockout_event(gsys));
        *state = 1u;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 1u) {
        GameEvent_ChainNext(event, EventFieldOpen_CreateHeadless(gsys));
        *state = 2u;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 2u) {
        Field *field = GSYS_GetField(gsys);
        if (field != NULL) {
            GameEvent_ChainNext(
                event,
                CallFieldMapEntranceInTransition(gsys, field, FIELD_TRANSITION_FADE_BLACK, 0, 1, 0, 0));
        }
        *state = 3u;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 3u) {
        GameEvent_ChainNext(
            event,
            EventScriptCall_Create(gsys, VOL3_GIANT_CHASM_DEFEAT_SCR_ID, NULL, HEAPID_GAME_EVENT));
        *state = 4u;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 4u) {
        /* Stop Celebi leaf overlay cleanly, then fade smoothly to black ONCE before the Pokédex Snap. */
        vol3_fracture_ui_stop_celebi_leaf();
        GFL_SoundBGMFadeOut(30);
        Field *field = GSYS_GetField(gsys);
        if (field != NULL) {
            GameEvent_ChainNext(
                event,
                CallFieldMapEntranceOutTransitionDefault(gsys, field, FIELD_TRANSITION_FADE_BLACK, 0));
        }
        *state = 5u;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 5u) {
        /* Panel 11 opens the Pokédex itself, which needs the field's screens and memory. */
        GFL_SoundBGMStopImmediate();
        Field *field = GSYS_GetField(gsys);
        if (field != NULL) {
            GameEvent_ChainNext(event, EventFieldCloseKeepSound_Create(gsys, field));
        }
        *state = 6u;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 6u) {
        GameEvent_ChainNext(event, vol3_fracture_ui_create_snap_event(gsys));
        *state = 7u;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 7u) {
        /* Now pure black: restore temp follower flag, seal Vault #2 + vault HMs + set Act III spawn,
         * and save silently while holding black. */
        EventWork *ew = (gameData != NULL) ? GameData_GetEventWork(gameData) : NULL;
        if (ew != NULL) {
            EventWork_FlagSet(ew, VOL3_FLAG_HIDE_CHASM_DEFEAT_CAST);
            u16 *flw = EventWork_GetWorkPtr(ew, VOL3_WORK_FOLLOWER_TOGGLE);
            if (flw != NULL && *flw == 3u) {
                *flw = 0u;
            }
        }
        sFractureSaveRetries = 0u;
        GFL_SoundBGMStopImmediate();
        if (!vol3_fracture_execute(gameData)) {
            NitroPort_Log("[vol3] Fracture execute failed; skipping save to preserve pre-battle save\n");
            *state = 10u;
            return GAMEEVENT_CONTINUE;
        }
        GameData_StartSave(gameData);
        *state = 8u;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 8u) {
        int result = SAVE_RESULT_CONTINUE;
        for (int step = 0; step < 32; ++step) {
            if (GFL_SoundIsLoadThreadRunning() == TRUE) {
                return GAMEEVENT_CONTINUE;
            }
            result = GameData_UpdateSave(gameData);
            if (result == SAVE_RESULT_OK || result == SAVE_RESULT_NG) {
                break;
            }
        }
        if (result == SAVE_RESULT_NG) {
            if (sFractureSaveRetries < 3u) {
                sFractureSaveRetries++;
                GameData_StartSave(gameData);
                return GAMEEVENT_CONTINUE;
            }
            NitroPort_Log("[vol3] Fracture exit save failed after 3 retries\n");
        } else if (result != SAVE_RESULT_OK) {
            return GAMEEVENT_CONTINUE;
        }
        *state = (result == SAVE_RESULT_OK) ? 9u : 10u;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 9u) {
        GameEvent_ChainNext(event, vol3_campaign_create_credits_event(gsys));
        *state = 10u;
        return GAMEEVENT_CONTINUE;
    }
    /* Returning GAMEEVENT_DONE with parent==NULL exits GameSystem cleanly to Title Screen. */
    return GAMEEVENT_DONE;
}

GameEvent *vol3_fracture_create_exit_event(GameSystem *gsys)
{
    return GameEvent_Create(gsys, NULL, vol3_fracture_exit_callback, 0u);
}

bool vol3_fracture_prepare_act3_return(SaveControl *save)
{
    if (save == NULL || !vol3_save_is_act2_fracture_vault_active()) {
        return false;
    }
    u32 size = 0u;
    void *blocks = SaveData_GetData(save->sv, &size);
    PokemonDexSave *dex = getPokedexSaveAddress(save);
    if (blocks == NULL || size == 0u || dex == NULL) {
        return false;
    }
    /* Keep Hilbert's live Pokédex (which never reset) before restoring Rosa's 0x180000 save blocks. */
    PokemonDexSave act1_dex = *dex;
    if (!vol3_dex_snapshot_save(VOL3_DEX_SLOT_ACT1, &act1_dex, (uint32_t)sizeof(act1_dex))) {
        return false;
    }
    /* Non-destructively restore Rosa's Act II world state from 0x180000 (keeps Vault #2 intact!). */
    if (!vol3_checkpoint_campaign(blocks, size, true)) {
        return false;
    }
    vol3_clear_live_roster(save);
    vol3_act3_vault_hms(save);
    if (!vol3_dex_merge_into(dex, &act1_dex, (uint32_t)sizeof(*dex))) {
        return false;
    }
    vol3_set_active_era(VOL3_ERA_BW2);
    vol3_save_set_hilbert_dex_active(true);
    vol3_save_set_campaign_stage(VOL3_STAGE_ACT3_JOHTO);
    vol3_set_aspertia_house_spawn(save, NULL);
    NitroPort_Log("[vol3] Order 2 Return: Rosa world restored, Vault #2 kept active, Dex preserved, spawn z=428\n");
    return true;
}

static bool vol3_box_pkm_is_occupied_cb(const uint8_t box_mon_136[VOL3_BOX_MON_RAW_BYTES], void *ctx)
{
    (void)ctx;
    BoxPkm copy;
    memcpy(&copy, box_mon_136, sizeof(copy));
    return PML_PkmGetParam(&copy, PKM_PARAM_SPECIES, NULL) != 0u;
}

typedef struct {
    BoxSaveAccessor *boxes;
    u32 index;    /* Of the Pokémon being read, in the checkpoint's fixed order */
    u32 firstTray;
    u32 inserted;
    bool full;
} Vol3Vault2Insert;

/* Fills boxes of their own after the last used one, then any free slot. Pokémon that came back on an
 * earlier visit are skipped; those that don't fit wait for the next one. */
static bool vol3_box_pkm_insert_cb(const uint8_t box_mon_136[VOL3_BOX_MON_RAW_BYTES], void *ctx)
{
    Vol3Vault2Insert *work = ctx;
    Vol3ReunionState *st = vol3_save_reunion();
    if (work->index++ < st->vault2_claimed) {
        return true;
    }
    BoxPkm copy;
    memcpy(&copy, box_mon_136, sizeof(copy));
    vol3_tag_collection(&copy, VOL3_ENDING_ROSA);
    bool placed = false;
    for (u32 tray = work->firstTray; tray < BB2_BOX_MAX_TRAY && !placed; ++tray) {
        vol3_reunion_open_boxes(work->boxes, tray + 1u); /* Inserting into a locked box is a fatal assertion */
        placed = BoxSaveAccessor_InsertPkmCore(work->boxes, tray, &copy) == TRUE;
    }
    if (!placed && BoxSaveAccessor_InsertPkm(work->boxes, &copy) != TRUE) {
        work->full = true;
        return false;
    }
    st->vault2_claimed++;
    work->inserted++;
    return true;
}

static u32 vol3_first_empty_tray(BoxSaveAccessor *boxes)
{
    u32 tray = BB2_BOX_MAX_TRAY;
    while (tray != 0u && countEmptySlotsInBox(boxes, tray - 1u) == BOX_MAX_POSITION) {
        --tray;
    }
    return tray;
}

bool vol3_fracture_restore_vault2(GameData *gameData, BoxSaveAccessor *boxes)
{
    if (gameData == NULL || boxes == NULL || (vol3_is_bw1_era() && !vol3_save_is_true_ending()) ||
        !vol3_save_is_act2_fracture_vault_active()) {
        return false;
    }
    SaveControl *save = GameData_GetSaveControl(gameData);
    if (save == NULL) {
        return false;
    }
    u32 save_size = 0u;
    const uint8_t *base = (const uint8_t *)SaveData_GetData(save->sv, &save_size);
    const uint8_t *party_ptr = (const uint8_t *)SaveControl_GetBlockPtr(save, SAVE_BLOCK_PARTY);
    const uint8_t *dc_ptr = (const uint8_t *)getDaycareBlockAddress(save);
    if (base == NULL || save_size == 0u || party_ptr == NULL) {
        return false;
    }

    uint32_t tray_offsets[BB2_BOX_MAX_TRAY];
    for (u32 tray = 0u; tray < BB2_BOX_MAX_TRAY; ++tray) {
        const uint8_t *tray_ptr = (const uint8_t *)BoxSaveAccessor_GetBox(boxes, tray);
        if (tray_ptr == NULL || tray_ptr < base) {
            return false;
        }
        tray_offsets[tray] = (uint32_t)(tray_ptr - base);
    }

    Vol3Vault2Layout layout;
    memset(&layout, 0, sizeof(layout));
    layout.save_size = save_size;
    layout.extra_size = vol3_checkpoint_extra_size();
    layout.party_count_offset = (uint32_t)(party_ptr - base) + (uint32_t)offsetof(PokemonParty, count);
    layout.party_mons_offset = (uint32_t)(party_ptr - base) + (uint32_t)offsetof(PokemonParty, pkms);
    layout.party_mon_stride = (uint32_t)sizeof(PartyPkm);
    layout.box_tray_count = BB2_BOX_MAX_TRAY;
    layout.box_tray_offsets = tray_offsets;
    layout.box_slots_per_tray = BOX_MAX_POSITION;
    if (dc_ptr != NULL && dc_ptr >= base) {
        layout.has_daycare = true;
        for (uint32_t slot = 0u; slot < 2u; ++slot) {
            layout.daycare_used_offsets[slot] =
                (uint32_t)(dc_ptr - base) + (uint32_t)offsetof(DayCareSave, slots) +
                (slot * (uint32_t)sizeof(DayCareSlot)) + (uint32_t)offsetof(DayCareSlot, used);
            layout.daycare_pkm_offsets[slot] =
                (uint32_t)(dc_ptr - base) + (uint32_t)offsetof(DayCareSave, slots) +
                (slot * (uint32_t)sizeof(DayCareSlot)) + (uint32_t)offsetof(DayCareSlot, pkm);
        }
    }

    Vol3Vault2Insert work = { boxes, 0u, vol3_first_empty_tray(boxes), 0u, false };
    PokemonDexSave *dex = GameData_GetPokedex(gameData);
    bool done = vol3_fracture_restore_vault2_core(&layout, dex, (dex != NULL) ? (uint32_t)sizeof(*dex) : 0u,
                                                  vol3_box_pkm_is_occupied_cb, vol3_box_pkm_insert_cb, &work, NULL);
    u32 trays = (work.inserted + BOX_MAX_POSITION - 1u) / BOX_MAX_POSITION;
    if (trays > BB2_BOX_MAX_TRAY - work.firstTray) {
        trays = BB2_BOX_MAX_TRAY - work.firstTray;
    }
    vol3_reunion_name_boxes(gameData, false, work.firstTray, trays);
    if (work.full) {
        vol3_ui_queue_announcement(
            SEQ_ME_ITEM,
            "Your boxes are too full for your\nwhole Unova team.",
            "The rest are safe. Make room and\ncheck the PC again.");
    }
    if (!done) {
        return false;
    }
    vol3_save_reunion()->vault2_claimed = 0u;
    NitroPort_Log("[vol3] Vault #2 restored: %u Act II Pokemon this visit + Dex2 merged\n", (unsigned)work.inserted);
    return true;
}

static bool sReturn1IlexWarpPending = false;

bool vol3_fracture_on_return1_victory(GameData *gameData)
{
    if (gameData == NULL || vol3_is_bw1_era() ||
        vol3_save_get_campaign_stage() != VOL3_STAGE_ACT3_HILBERT_FOUND) {
        return false;
    }
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(gameData);
    bool vault_restored = false;
    if (vol3_save_is_act2_fracture_vault_active()) {
        if (boxes != NULL && vol3_fracture_restore_vault2(gameData, boxes)) {
            vault_restored = true;
        } else {
            /* Keep Vault #2 sealed for PC retry if boxes were full, while advancing stage so Return #1 cannot softlock. */
            vol3_save_set_campaign_stage(VOL3_STAGE_RETURN1_CLEARED);
        }
    } else {
        vol3_save_set_campaign_stage(VOL3_STAGE_RETURN1_CLEARED);
    }
    /* Living-Memory Return #1: auto-snap Rosa's mind straight back to Ilex Forest Shrine (z=1120)
     * as soon as the field finishes resuming from Giant Chasm battle return. */
    sReturn1IlexWarpPending = true;
    if (vault_restored) {
        vol3_ui_queue_announcement(
            SEQ_ME_KEYITEM,
            "Your Unova team has returned\nto the PC!",
            "Green light pulls you back to\nIlex Forest's shrine...");
    } else {
        vol3_ui_queue_announcement(
            SEQ_ME_KEYITEM,
            "Green light pulls you back to\nIlex Forest's shrine...",
            "Free PC Box space and check the PC\nto welcome your Unova team back.");
    }
    NitroPort_Log("[vol3] Return #1 Giant Chasm victory: vault2_restored=%u stage=%u (ilex snap queued)\n",
                  (unsigned)vault_restored, (unsigned)vol3_save_get_campaign_stage());
    return true;
}

void vol3_fracture_check_return1_warp(GameSystem *gsys, GameData *gameData)
{
    if (!sReturn1IlexWarpPending || gsys == NULL || gameData == NULL || vol3_is_bw1_era() ||
        GSYS_CheckNowEvent(gsys)) {
        return;
    }
    Field *field = GSYS_GetField(gsys);
    if (field == NULL) {
        return;
    }
    sReturn1IlexWarpPending = false;
    VecFx32 shrine_pos;
    shrine_pos.x = (48 << 16) + 0x8000;
    shrine_pos.y = 0;
    shrine_pos.z = (88 << 16) + 0x8000;
    GameEvent *ev = EventMapChange_CreateGridDefault(
        gsys, field, (u16)VOL3_ILEX_FOREST_ZONE_ID, &shrine_pos, 0u);
    if (ev != NULL) {
        GSYS_SetNowEvent(gsys, ev);
        NitroPort_Log("[vol3] Return #1 auto-snap -> Ilex Forest Shrine (z=%u, 48, 88)\n",
                      (unsigned)VOL3_ILEX_FOREST_ZONE_ID);
    }
}

static uint8_t vol3_read_johto_badge_mask(EventWork *ew)
{
    if (ew == NULL) {
        return 0u;
    }
    uint8_t mask = 0u;
    for (u16 i = 0u; i < 8u; ++i) {
        if (EventWork_FlagGet(ew, (u16)(0x3F62u + i)) == TRUE) {
            mask |= (uint8_t)(1u << i);
        }
    }
    return mask;
}

void vol3_act3_vault_hms(SaveControl *save)
{
    if (save == NULL) {
        return;
    }
    BagSave *bag = (BagSave *)SaveControl_GetBlockPtr(save, SAVE_BLOCK_BAG);
    if (bag == NULL) {
        return;
    }
    static const u16 kHms[6] = {
        ITEM_HM01, ITEM_HM02, ITEM_HM03, ITEM_HM04, ITEM_HM05, ITEM_HM06
    };
    for (u32 i = 0u; i < 6u; ++i) {
        if (BagSave_CheckAmount(bag, kHms[i], 1u, HEAPID_GAME_EVENT) == TRUE) {
            (void)BagSave_SubItem(bag, kHms[i], 1u, HEAPID_GAME_EVENT);
        }
    }
    NitroPort_Log("[vol3] Act III Fracture: vaulted HM01..HM06 from Bag for progressive Johto unlock\n");
}

static uint16_t sLastHmSyncKey = 0xFFFFu;

void vol3_act3_reset_hm_sync_cache(void)
{
    sLastHmSyncKey = 0xFFFFu;
}

void vol3_act3_sync_hms(GameData *gameData, bool announce)
{
    if (gameData == NULL || (vol3_is_bw1_era() && !vol3_save_is_true_ending())) {
        return;
    }
    uint8_t stage = vol3_save_get_campaign_stage();
    /* Rosa's Johto Badges say nothing about what Hilbert carries during his escape. */
    if (stage < VOL3_STAGE_ACT3_JOHTO || vol3_escape_active()) {
        return;
    }
    bool in_bw1 = vol3_is_bw1_era();
    if (in_bw1 && announce) {
        return;
    }
    EventWork *ew = GameData_GetEventWork(gameData);
    BagSave *bag = GameData_GetBag(gameData);
    if (ew == NULL || bag == NULL) {
        return;
    }
    uint8_t bmask = in_bw1 ? 0u : vol3_read_johto_badge_mask(ew);
    uint16_t key = (uint16_t)(((uint16_t)stage << 8) | bmask);
    bool first_load = (sLastHmSyncKey == 0xFFFFu);
    uint8_t prev_bmask = first_load ? 0u : (uint8_t)(sLastHmSyncKey & 0xFFu);
    bool key_unchanged = !in_bw1 && (announce && key == sLastHmSyncKey);
    if (!in_bw1) {
        sLastHmSyncKey = key;
    }

    typedef struct {
        u16 item;
        const char *title;
        const char *body;
    } HmSpec;
    /* Option A Mainland-First chronological HM restoration order. */
    static const HmSpec kSpecs[6] = {
        { ITEM_HM03, "HM03 Surf restored!",      "The Fog Badge restored your\nSurf clearance on Johto waters." },
        { ITEM_HM02, "HM02 Fly restored!",       "The Storm Badge restored your\nFly clearance for visited towns." },
        { ITEM_HM04, "HM04 Strength restored!",  "The Zephyr Badge restored your\nStrength clearance for boulders." },
        { ITEM_HM01, "HM01 Cut restored!",       "The Hive Badge restored your\nCut clearance for Ilex Forest." },
        { ITEM_HM05, "HM05 Waterfall restored!", "The Rising Badge restored your\nWaterfall and Dive clearances." },
        { ITEM_HM06, NULL,                       NULL },
    };

    for (u32 i = 0u; i < 6u; ++i) {
        bool allow = vol3_act3_hm_allowed_core(stage, false, kSpecs[i].item, bmask);
        bool has = (BagSave_CheckAmount(bag, kSpecs[i].item, 1u, HEAPID_GAME_EVENT) == TRUE);
        if (!allow && has) {
            (void)BagSave_SubItem(bag, kSpecs[i].item, 1u, HEAPID_GAME_EVENT);
        } else if (!key_unchanged && allow && !has) {
            (void)BagSave_AddItem(bag, kSpecs[i].item, 1u, HEAPID_GAME_EVENT);
            if (announce && !first_load && stage < VOL3_STAGE_TRUE_ENDING && kSpecs[i].title != NULL) {
                vol3_ui_queue_announcement(SEQ_ME_KEYITEM, kSpecs[i].title, kSpecs[i].body);
            }
        }
    }

    if (!in_bw1 && !key_unchanged) {
        uint8_t check_mask = first_load ? bmask : (uint8_t)(bmask & (uint8_t)~prev_bmask);
        for (u32 i = 0u; i < 8u; ++i) {
            uint8_t bit = kJohtoMegaRewards[i].badge_bit;
            u16 item_id = kJohtoMegaRewards[i].item_id;
            if ((check_mask & (1u << bit)) != 0u && BagSave_GetExistingItemCount(bag, item_id) == 0u) {
                if (BagSave_AddItem(bag, item_id, 1u, HEAPID_GAME_EVENT)) {
                    if (announce && !first_load) {
                        vol3_ui_queue_announcement(
                            SEQ_ME_ITEM,
                            kJohtoMegaRewards[i].title,
                            kJohtoMegaRewards[i].body);
                    }
                    NitroPort_Log("[vol3] Act III Johto Badge bit %u awarded Mega Stone item %u\n",
                                  (unsigned)bit, (unsigned)item_id);
                }
            }
        }
    }
}

bool vol3_act3_hm_item_allowed(GameData *gameData, u16 item_id)
{
    if (gameData == NULL || item_id < ITEM_HM01 || item_id > ITEM_HM06) {
        return true;
    }
    uint8_t bmask = vol3_read_johto_badge_mask(GameData_GetEventWork(gameData));
    return vol3_act3_hm_allowed_core(vol3_save_get_campaign_stage(), vol3_is_bw1_era(), item_id, bmask);
}

bool vol3_act3_hm_event_allowed(GameData *gameData, u32 hm_event_kind)
{
    if (gameData == NULL) {
        return true;
    }
    u16 item_id = 0u;
    switch (hm_event_kind) {
    case HM_EVENT_CUT:       item_id = ITEM_HM01; break;
    case HM_EVENT_FLY:       item_id = ITEM_HM02; break;
    case HM_EVENT_SURF:      item_id = ITEM_HM03; break;
    case HM_EVENT_STRENGTH:  item_id = ITEM_HM04; break;
    case HM_EVENT_WATERFALL: item_id = ITEM_HM05; break;
    case HM_EVENT_DIVE:      item_id = ITEM_HM06; break;
    default:
        return true;
    }
    uint8_t bmask = vol3_read_johto_badge_mask(GameData_GetEventWork(gameData));
    return vol3_act3_hm_allowed_core(vol3_save_get_campaign_stage(), vol3_is_bw1_era(), item_id, bmask);
}

bool vol3_act3_hm_move_allowed(GameData *gameData, u16 move_id)
{
    if (gameData == NULL) {
        return true;
    }
    u16 item_id = 0u;
    switch (move_id) {
    case MOVE_CUT:       item_id = ITEM_HM01; break;
    case MOVE_FLY:       item_id = ITEM_HM02; break;
    case MOVE_SURF:      item_id = ITEM_HM03; break;
    case MOVE_STRENGTH:  item_id = ITEM_HM04; break;
    case MOVE_WATERFALL: item_id = ITEM_HM05; break;
    case MOVE_DIVE:      item_id = ITEM_HM06; break;
    default:
        return true;
    }
    uint8_t bmask = vol3_read_johto_badge_mask(GameData_GetEventWork(gameData));
    return vol3_act3_hm_allowed_core(vol3_save_get_campaign_stage(), vol3_is_bw1_era(), item_id, bmask);
}

void vol3_prepare_true_ending_continue_spawn(GameSystem *gsys, GameData *gameData)
{
    if (gameData == NULL) {
        return;
    }
    const u8 ending = vol3_ending();
    EventWork *ew = GameData_GetEventWork(gameData);
    SaveControl *save = GameData_GetSaveControl(gameData);
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(gameData);
    if (ending == VOL3_ENDING_ROSA) {
        /* The plaza always uses Hilbert. Restore Rosa's event block before accessing her house. */
        if (vol3_is_bw1_era()) vol3_cross_time(ew, 0u);
        if (vol3_save_get_state()->header_flags & VOL3_HDR_FLAG_HILBERT) vol3_campaign_swap_trainer(gameData);
        EventWork_FlagReset(ew, 0x02E4u);
        EventWork_FlagSet(ew, 0x02E3u);
        *EventWork_GetWorkPtr(ew, 0x41ADu) = 4u;
        (void)vol3_fracture_restore_vault2(gameData, boxes);
        vol3_act3_sync_hms(gameData, false);
        VecFx32 home;
        LoadZoneFlyPositionToVecFx32(VOL3_ASPERTIA_HOUSE_ZONE_ID, &home);
        home.x = (4 << 16) + 0x8000;
        home.z = (6 << 16) + 0x8000;
        vol3_set_continue_spawn(save, gameData, VOL3_ASPERTIA_HOUSE_ZONE_ID, home, 0u);
        return;
    }
    if (!vol3_is_bw1_era()) vol3_cross_time(ew, 67u);
    if (ew != NULL) {
        EventWork_FlagSet(ew, EVENT_FLAG_FIELD_MENU_HAS_POKEMON);
        EventWork_FlagSet(ew, EVENT_FLAG_FIELD_MENU_HAS_POKEDEX);
        /* Re-hide Return #2's temporary Accumula Plaza staging actors (Act I N & Cheren). */
        EventWork_FlagSet(ew, 0x020Cu);
        EventWork_FlagSet(ew, 0x0210u);
        u16 *bedroom_wk = EventWork_GetWorkPtr(ew, 0x4081u);
        if (bedroom_wk != NULL && *bedroom_wk < 2u) {
            *bedroom_wk = 2u;
        }
        EventWork_FlagSet(ew, 0x01F4u); /* Intro Cheren */
        EventWork_FlagSet(ew, 0x01F5u); /* Intro Bianca */
        EventWork_FlagSet(ew, 0x02A8u); /* Starter gift box */
        EventWork_FlagSet(ew, 0x02ABu); /* Intro starter balls */
        EventWork_FlagSet(ew, 0x02ACu);
        EventWork_FlagSet(ew, 0x02ADu);
        u16 *house1f_wk = EventWork_GetWorkPtr(ew, 0x4085u);
        if (house1f_wk != NULL && *house1f_wk == 0u) {
            *house1f_wk = 2u; /* Post-E4 state on 1F (skip Act I first-departure Xtransceiver intro) */
        }
        u16 *east_gate_wk = EventWork_GetWorkPtr(ew, 0x40D0u);
        if (gsys != NULL && east_gate_wk != NULL && *east_gate_wk == 0u) {
            EventWork_FlagReset(ew, EVENT_FLAG_GAME_CLEARED);
            FieldScript_CallPlayerPostHOFSetup(gsys, 4);
        }
        EventWork_FlagSet(ew, EVENT_FLAG_GAME_CLEARED);
    }
    EventWork_FlagSet(ew, 0x02E0u);
    EventWork_FlagSet(ew, 0x0217u);
    *EventWork_GetWorkPtr(ew, 0x41F1u) = ending == VOL3_ENDING_HILBERT ? 2u : 3u;
    if (ending == VOL3_ENDING_HILBERT) {
        (void)vol3_campaign_deposit_legacy_box_to_pc_ex(gameData, boxes, false);
    }
    vol3_act3_sync_hms(gameData, false);
    if (ending == VOL3_ENDING_BOTH) {
        VecFx32 room = { (5 << 16) + 0x8000, 0, (6 << 16) + 0x8000 };
        vol3_set_continue_spawn(save, gameData, VOL3_BW1_START_ZONE, room, 0u);
        return;
    }
    VecFx32 home = { (5 << 16) + 0x8000, 0, (8 << 16) + 0x8000 };
    vol3_set_continue_spawn(save, gameData, VOL3_BW1_ZONE_BASE + VOL3_BW1_RAW_PLAYER_HOUSE_1F, home, 0u);
}

/* The same door, camera and walk-in as when the player uses the entrance by hand. */
static GameEvent *vol3_walk_through_event(GameSystem *gsys)
{
    Field *field = GSYS_GetField(gsys);
    if (field == NULL) {
        return NULL;
    }
    GameData *gameData = GSYS_GetGameData(gsys);
    EventData *eventData = GameData_GetEventData(gameData);
    FieldPlayer *player = Field_GetPlayer(field);
    VecFx32 pos;
    VecFx32 step;
    FieldPlayer_GetWPosition(player, &pos);
    s32 id = GetWarpAtPosition(eventData, &pos);
    VecFx32 at = pos;
    if (id == WARP_ID_NONE) {
        FieldPlayer_GetMoveOffsetInDirection(player, FieldPlayer_GetFaceDirection(player), &step);
        VEC_MultAdd(FX32_CONST(16), &step, &pos, &at);
        id = GetWarpAtPosition(eventData, &at);
    }
    ZoneWarp *warp = GetZoneWarpByID(eventData, (u16)id);
    if (warp == NULL) {
        return NULL;
    }
    ZoneSpawnInfo spawn;
    SetupZoneWarpArrivalGrid(&spawn, Field_GetPlayerStateZoneID(field), (s16)id, 0, 0, pos.x, pos.y, pos.z);
    SetGameDataOutboundWarpRememberInfo(gameData, &spawn);
    return EventMapChangeWarp_CreateFromEntity(gsys, field, warp,
                                               ZoneWarp_CalculationPositionWeightBitsGrid(warp, &at));
}

u16 vol3_story_execute_action_ex(GameSystem *gsys, u16 action, bool *out_chained_event)
{
    if (out_chained_event != NULL) {
        *out_chained_event = false;
    }
    GameData *gameData = (gsys != NULL) ? GSYS_GetGameData(gsys) : NULL;
    PokemonDexSave *dex = (gameData != NULL) ? GameData_GetPokedex(gameData) : NULL;
    if (action == VOL3_STORY_ACT_TRUE_ENDING) {
        u8 ending = vol3_ending_for_answer(vol3_save_get_ideology_choice());
        if (vol3_save_get_campaign_stage() != VOL3_STAGE_RETURN1_CLEARED ||
            !gameData || !ending || !vol3_is_bw1_era() ||
            !vol3_finish_collection(gameData, ending)) {
            vol3_save_set_story_action_result(0u);
            return 0u;
        }
    }
    uint16_t warp_zone = 0u;
    uint16_t res = vol3_story_execute_action_core(
        action, dex, (dex != NULL) ? (uint32_t)sizeof(*dex) : 0u, &warp_zone);
    if (res == 0u) {
        return 0u;
    }

    switch (action) {
    case VOL3_STORY_ACT_ACT3_FOOTING:
        if (gameData != NULL) {
            EventWork *ew = GameData_GetEventWork(gameData);
            if (ew != NULL) {
                EventWork_FlagSet(ew, EVENT_FLAG_FIELD_MENU_HAS_POKEMON);
                EventWork_FlagSet(ew, EVENT_FLAG_FIELD_MENU_HAS_POKEDEX);
                EventWork_FlagSet(ew, 0x0329u); /* Unlock Castelia Skyarrow Bridge gate for Eastern Unova prologue */
            }
        }
        NitroPort_Log("[vol3] Story Action 1: Act III footing flags confirmed\n");
        break;

    case VOL3_STORY_ACT_ESCAPE_BEGIN:
    case VOL3_STORY_ACT_ESCAPE_JOIN: {
        const bool begin = action == VOL3_STORY_ACT_ESCAPE_BEGIN;
        Field *field = (gsys != NULL) ? GSYS_GetField(gsys) : NULL;
        bool unreadable = false;
        if (field == NULL ||
            !(begin ? vol3_reunion_begin_escape(gameData) : vol3_reunion_join(gameData, &unreadable))) {
            if (unreadable) {
                EventWork_FlagSet(GameData_GetEventWork(gameData), VOL3_FLAG_JOIN_UNREADABLE);
            }
            vol3_save_set_story_action_result(0u);
            return 0u;
        }
        /* The map change rebuilds the player as the other Trainer. */
        VecFx32 pos;
        pos.x = (begin ? VOL3_ESCAPE_START_X : VOL3_JOIN_X) * FX32_ONE * 16 + 8 * FX32_ONE;
        pos.y = 0;
        pos.z = (begin ? VOL3_ESCAPE_START_Z : VOL3_JOIN_Z) * FX32_ONE * 16 + 8 * FX32_ONE;
        GameEvent *ev = EventMapChangeWarp_CreateGrid(gsys, field, warp_zone, &pos, 0u, FALSE);
        if (ev != NULL) {
            GameEvent *now = GSYS_GetNowEvent(gsys);
            if (now != NULL) {
                GameEvent_ChainNext(now, ev);
            } else {
                GSYS_SetNowEvent(gsys, ev);
            }
            if (out_chained_event != NULL) {
                *out_chained_event = true;
            }
        }
        break;
    }

    case VOL3_STORY_ACT_RETURN1_GIANT_CHASM:
        if (gsys != NULL && gameData != NULL && warp_zone != 0u) {
            /* Only Rosa stood inside Giant Chasm; ensure control is on Rosa for Return #1. */
            vol3_ensure_playing_character_for_warp(gsys, false);
            prepare_chasm_battle(GameData_GetEventWork(gameData));
            GameEvent *ev = NULL;
            Field *field = GSYS_GetField(gsys);
            if (field != NULL) {
                VecFx32 pos = {(VOL3_RETURN1_X << 16) + 0x8000, 0, (VOL3_RETURN1_Z << 16) + 0x8000};
                ev = EventMapChangeWarp_CreateGrid(gsys, field, warp_zone, &pos, DIR_RIGHT, FALSE);
            }
            if (ev != NULL) {
                GameEvent *now = GSYS_GetNowEvent(gsys);
                if (now != NULL) {
                    GameEvent_ChainNext(now, ev);
                } else {
                    GSYS_SetNowEvent(gsys, ev);
                }
                if (out_chained_event != NULL) {
                    *out_chained_event = true;
                }
            }
            NitroPort_Log("[vol3] Story Action 3: Constrained Celebi warp -> Giant Chasm (z=%u)\n",
                          (unsigned)warp_zone);
        }
        break;

    case VOL3_STORY_ACT_RETURN2_ACCUMULA:
        if (gsys != NULL && warp_zone != 0u) {
            Field *field = GSYS_GetField(gsys);
            GameEvent *ev = NULL;
            if (field != NULL) {
                /* Only Hilbert stood in Accumula Plaza; ensure control is on Hilbert for Return #2. */
                vol3_ensure_playing_character_for_warp(gsys, true);
                /* Drop Return #2 right back into Act I's exact S1-02 Accumula Plaza frame:
                 * Hilbert at (786, 658) facing UP, Cheren (uid=10, flag=0x0210) at (785, 658) UP,
                 * and N (uid=11, flag=0x020C) positioned at (786, 657) DOWN by pre-fade init. */
                vol3_travel_to_era(gsys, warp_zone);
                if (gameData != NULL) {
                    EventWork *ew = GameData_GetEventWork(gameData);
                    if (ew != NULL) {
                        EventWork_FlagSet(ew, 0x0208u);
                        EventWork_FlagSet(ew, 0x0209u);
                        EventWork_FlagSet(ew, 0x020Au);
                        EventWork_FlagSet(ew, 0x020Bu);
                        EventWork_FlagReset(ew, 0x020Cu);
                        /* The two bystanders and the rally crowd leave separately in Act I. */
                        EventWork_FlagSet(ew, 0x027Du);
                        EventWork_FlagSet(ew, 0x020Du);
                        EventWork_FlagReset(ew, 0x0210u);
                    }
                }
                VecFx32 plaza_pos;
                plaza_pos.x = (786 << 16) + 0x8000;
                plaza_pos.y = 0;
                plaza_pos.z = (658 << 16) + 0x8000;
                ev = EventMapChangeWarp_CreateGrid(gsys, field, warp_zone, &plaza_pos, 0u, FALSE);
            } else {
                ev = EventMapChangeTimeTravel_Create(gsys, warp_zone);
            }
            if (ev != NULL) {
                GameEvent *now = GSYS_GetNowEvent(gsys);
                if (now != NULL) {
                    GameEvent_ChainNext(now, ev);
                } else {
                    GSYS_SetNowEvent(gsys, ev);
                }
                if (out_chained_event != NULL) {
                    *out_chained_event = true;
                }
            }
            NitroPort_Log("[vol3] Story Action 4: Constrained Celebi warp -> BW1 Accumula Plaza (z=%u)\n",
                          (unsigned)warp_zone);
        }
        break;

    case VOL3_STORY_ACT_TRUE_ENDING:
        if (gsys != NULL && gameData != NULL) {
            /* Queue top-level final_save via vol3_campaign_check_final_save() so EventScript
             * finishes cleanly first, fades once to black, and then runs
             * vol3_prepare_true_ending_continue_spawn() once on black before saving & Title Screen. */
            vol3_campaign_request_final_save();
        }
        NitroPort_Log("[vol3] Story Action 5: Return #2 True Ending -> queuing fade-to-black save & Title Screen\n");
        break;

    case VOL3_STORY_ACT_GAG_ENDING:
        vol3_campaign_request_gag_ending();
        break;

    case VOL3_STORY_ACT_STEP_ASHORE:
        if (gameData != NULL) {
            SetPlayerSpecialState(GameData_GetPlayerState(gameData), FIELD_PLAYER_EXSTATE_NONE);
        }
        break;

    case VOL3_STORY_ACT_WALK_THROUGH: {
        GameEvent *ev = (gsys != NULL) ? vol3_walk_through_event(gsys) : NULL;
        GameEvent *now = (ev != NULL) ? GSYS_GetNowEvent(gsys) : NULL;
        if (now != NULL) {
            GameEvent_ChainNext(now, ev);
        } else if (ev != NULL) {
            GSYS_SetNowEvent(gsys, ev);
        }
        if (ev != NULL && out_chained_event != NULL) {
            *out_chained_event = true;
        }
        break;
    }

    case VOL3_STORY_ACT_CHASM_DRAGON_SURGE:
        if (gsys != NULL) {
            GameEvent *ev = vol3_fracture_ui_create_dragon_surge_event(gsys);
            if (ev != NULL) {
                GameEvent *now = GSYS_GetNowEvent(gsys);
                if (now != NULL) {
                    GameEvent_ChainNext(now, ev);
                } else {
                    GSYS_SetNowEvent(gsys, ev);
                }
                if (out_chained_event != NULL) {
                    *out_chained_event = true;
                }
            }
            NitroPort_Log("[vol3] Story Action 7: Giant Chasm route-aware dragon roar & surge\n");
        }
        break;

    case VOL3_STORY_ACT_CHASM_CELEBI_LEAF:
        vol3_fracture_ui_start_celebi_leaf(gsys);
        NitroPort_Log("[vol3] Story Action 8: Giant Chasm drifting emerald Celebi leaf started\n");
        break;

    default:
        break;
    }
    return res;
}

u16 vol3_story_execute_action(GameSystem *gsys, u16 action)
{
    return vol3_story_execute_action_ex(gsys, action, NULL);
}

#endif /* !BB2_HOST_TEST */
