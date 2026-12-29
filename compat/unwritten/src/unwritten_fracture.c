#include "unwritten_fracture.h"
#include "unwritten_bw1_offsets.h"

#include <stdio.h>
#include <string.h>

#if !defined(BB2_HOST_TEST)
#include "bb2_ext_save.h"
#include "bb2_overworld.h"
#include "app/name_input/name_input_setup.h"
#include "app/pokemon_status/pokemon_status_local.h"
#include "app/ui/ui_shortcut_menu.h"
#include "system/ui/ui_word_set.h"
#include "nitro/os.h"
#include "battle/battle_main.h"
#include "battle/facility/facility_tool.h"
#include "unwritten_arcade.h"
#include "unwritten_bw1_habitat.h"
#include "unwritten_castle.h"
#include "unwritten_factory.h"
#include "unwritten_hall.h"
#include "field/event/event_trial_house_work.h"
#include "battle/battle_pokemon_param.h"
#include "battle/battle_result.h"
#include "battle/view/view_core.h"
#include "constants/abilities.h"
#include "constants/battle.h"
#include "constants/battle_view_effects.h"
#include "constants/directions.h"
#include "constants/flags.h"
#include "constants/items.h"
#include "constants/moves.h"
#include "field/event/event_hm_event.h"
#include "field/script/script.h"
#include "field/actor/actor.h"
#include "field/script/script_event.h"
#include "gfl/text/text_string_buffer.h"
#include "move_effect/move_effect_battle_view_effect.h"
#include "pml/pml_move_tool.h"
#include "pml/pml_item.h"
#include "system/game/game_field_event.h"
#include "system/save_data/save_data_bag.h"
#include "system/save_data/save_data_battle_subway.h"
#include "unwritten_ui_events.h"
#include "constants/pokemon.h"
#include "constants/sound.h"
#include "constants/vars.h"
#include "field/event/event_data.h"
#include "field/event/event_map_change.h"
#include "field/map/map.h"
#include "field/player/player.h"
#include "field/player/player_state.h"
#include "gfl/gfl_random.h"
#include "gfl/gfl_rtc_cache.h"
#include "system/player/player_my_status.h"
#include "gfl/heap/heap.h"
#include "gfl/save/save_backup_system.h"
#include "pml/pml_pokemon_party.h"
#include "system/battle/battle_setup.h"
#include "system/game/game_data.h"
#include "system/game/game_event.h"
#include "system/game/game_event_work.h"
#include "system/game/game_system.h"
#include "system/save_data/save_data_box.h"
#include "system/save_data/save_data_hall_of_fame.h"
#include "system/save_data/save_data_player.h"
#include "system/save_data/save_data_pokedex.h"
#include "system/save_data/save_data_save_control.h"
#include "system/save_data/save_data_trainer_game_info.h"
#include "system/game/game_record.h"
#include "system/sound/sound_system.h"
#include "system/zone/zone_data.h"
#include "constants/arc.h"
#include "gfl/archive/archive_arc_tool.h"
#include "constants/weather.h"
#include "unwritten_campaign.h"
#include "unwritten_fracture_ui.h"
#include "unwritten_reunion.h"
#include "unwritten_ui_events.h"

#ifdef SDK_PORT_3DS
extern void NitroPort_Log(const char *fmt, ...);
#else
static void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
#endif
#endif /* !BB2_HOST_TEST */

bool unwritten_fracture_should_trigger_for_state(uint16_t trainer_id, uint16_t zone_id, bool is_victory)
{
    if (!is_victory || unwritten_is_bw1_era()) {
        return false;
    }
    if (unwritten_save_get_campaign_stage() != UNWRITTEN_STAGE_ACT2) {
        return false;
    }
    return trainer_id == UNWRITTEN_GHETSIS_GIANT_CHASM_TRAINER_ID &&
           zone_id == UNWRITTEN_GIANT_CHASM_CAVE_ZONE_ID;
}

bool unwritten_fracture_should_trigger_return1_for_state(uint16_t trainer_id, uint16_t zone_id, bool is_victory)
{
    if (!is_victory || unwritten_is_bw1_era()) {
        return false;
    }
    if (unwritten_save_get_campaign_stage() != UNWRITTEN_STAGE_ACT3_HILBERT_FOUND) {
        return false;
    }
    return trainer_id == UNWRITTEN_GHETSIS_GIANT_CHASM_TRAINER_ID &&
           zone_id == UNWRITTEN_GIANT_CHASM_CAVE_ZONE_ID;
}

bool unwritten_fracture_check_lethal_lockout_core(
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
    if (!unwritten_fracture_should_trigger_for_state(trainer_id, zone_id, true)) {
        return false;
    }
    if ((int32_t)(*io_damage) < target_hp) {
        return false;
    }
    /* Clamp damage so Ghetsis's final Pokemon survives at 1 HP and never faints. */
    *io_damage = (target_hp > 1) ? (uint16_t)(target_hp - 1) : 0u;
    return true;
}

bool unwritten_fracture_check_faint_lockout_core(
    uint16_t trainer_id,
    uint16_t zone_id,
    bool target_is_enemy,
    uint32_t enemy_alive_count)
{
    if (!target_is_enemy || enemy_alive_count != 1u) {
        return false;
    }
    return unwritten_fracture_should_trigger_for_state(trainer_id, zone_id, true);
}

bool unwritten_fracture_apply_transition_core(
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
    if (unwritten_is_bw1_era() || unwritten_save_get_campaign_stage() != UNWRITTEN_STAGE_ACT2) {
        return false;
    }
    if (!rosa_blocks || !rosa_blocks_size || !rosa_extra || !live_dex_buf || !live_dex_size) {
        return false;
    }
    if (!unwritten_rosa_checkpoint(rosa_blocks, rosa_blocks_size, rosa_extra, rosa_extra_size, false)) {
        return false;
    }
    if (!unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT2, live_dex_buf, live_dex_size)) {
        return false;
    }
    unwritten_save_set_act2_fracture_vault_active(true);

    if (unwritten_save_get_state()->bw1_completed != 0u) {
        /* Order 1 (Hilbert -> Rosa -> Fracture -> Title -> Act III):
         * Pokédex never resets; ensure union with Act I snapshot while activating Hilbert's Owner ID lock. */
        if (live_dex_size == UNWRITTEN_STOCK_DEX_BYTES && unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT1)) {
            uint8_t dex1_snap[UNWRITTEN_STOCK_DEX_BYTES];
            if (!unwritten_dex_snapshot_load(UNWRITTEN_DEX_SLOT_ACT1, dex1_snap, live_dex_size) ||
                !unwritten_dex_merge_into(live_dex_buf, dex1_snap, live_dex_size)) {
                return false;
            }
        }
        unwritten_save_set_hilbert_dex_active(true);
        unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_JOHTO);
        unwritten_save_set_pending_scene(UNWRITTEN_SCENE_ACT3_WAKE);
        if (out_need_clear_live_roster != NULL) {
            *out_need_clear_live_roster = true;
        }
        if (out_need_aspertia_spawn != NULL) {
            *out_need_aspertia_spawn = true;
        }
    } else {
        /* Order 2 (Rosa -> Fracture -> Title -> Act I -> Title -> Act III):
         * Keep Rosa's Act II checkpoint safely in 0x180000 and launch Hilbert's Act I on Continue. */
        unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT2_FRACTURED);
        unwritten_save_set_pending_scene(UNWRITTEN_SCENE_MEMORIES);
    }
    return true;
}

bool unwritten_fracture_apply_return_from_act1_core(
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
    if (!unwritten_save_is_act2_fracture_vault_active()) {
        return false;
    }
    /* Snapshot Hilbert's live Pokédex before restoring Rosa's 0x180000 world state; Pokédex never resets. */
    if (!unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT1, live_dex_buf, live_dex_size)) {
        return false;
    }
    /* Non-destructive restore from 0x180000: keeps 0x180000 + act2_fracture_vault_active=1 as Vault #2! */
    if (!unwritten_rosa_checkpoint(rosa_blocks, rosa_blocks_size, rosa_extra, rosa_extra_size, true)) {
        return false;
    }
    if (live_dex_size == UNWRITTEN_STOCK_DEX_BYTES && unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT2)) {
        uint8_t dex2_snap[UNWRITTEN_STOCK_DEX_BYTES];
        if (!unwritten_dex_snapshot_load(UNWRITTEN_DEX_SLOT_ACT2, dex2_snap, live_dex_size) ||
            !unwritten_dex_merge_into(live_dex_buf, dex2_snap, live_dex_size)) {
            return false;
        }
    }
    unwritten_set_active_era(UNWRITTEN_ERA_BW2);
    unwritten_save_set_hilbert_dex_active(true);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_JOHTO);
    if (out_need_clear_live_roster != NULL) {
        *out_need_clear_live_roster = true;
    }
    if (out_need_aspertia_spawn != NULL) {
        *out_need_aspertia_spawn = true;
    }
    return true;
}

static bool unwritten_vault2_scan(
    const UnwrittenVault2Layout *layout,
    UnwrittenVault2IsOccupiedFn is_occupied,
    UnwrittenVault2InsertBoxMonFn insert_mon,
    void *ctx,
    uint16_t *out_count)
{
    if (out_count != NULL) {
        *out_count = 0u;
    }
    if (layout == NULL || is_occupied == NULL || layout->box_tray_offsets == NULL ||
        layout->party_mon_stride < UNWRITTEN_BOX_MON_RAW_BYTES) {
        return false;
    }
    if (!unwritten_rosa_checkpoint_verify(layout->save_size, layout->extra_size)) {
        return false;
    }

    uint16_t total = 0u;
    uint8_t mon136[UNWRITTEN_BOX_MON_RAW_BYTES];

    /* 1. Rosa's Act II Party (0..6 mons; first 136 bytes of PartyPkm are BoxPkm). */
    int32_t party_count = 0;
    if (!unwritten_rosa_checkpoint_read_slice(layout->party_count_offset, &party_count, (uint32_t)sizeof(party_count))) {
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
        if (!unwritten_rosa_checkpoint_read_slice(off, mon136, UNWRITTEN_BOX_MON_RAW_BYTES)) {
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
            if (!unwritten_rosa_checkpoint_read_slice(layout->daycare_used_offsets[slot], &used, (uint32_t)sizeof(used))) {
                return false;
            }
            if (used == 0u) {
                continue;
            }
            if (!unwritten_rosa_checkpoint_read_slice(layout->daycare_pkm_offsets[slot], mon136, UNWRITTEN_BOX_MON_RAW_BYTES)) {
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
            uint32_t off = tray_base + (slot * UNWRITTEN_BOX_MON_RAW_BYTES);
            if (!unwritten_rosa_checkpoint_read_slice(off, mon136, UNWRITTEN_BOX_MON_RAW_BYTES)) {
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

bool unwritten_fracture_restore_vault2_core(
    const UnwrittenVault2Layout *layout,
    void *live_dex_buf,
    uint32_t live_dex_size,
    UnwrittenVault2IsOccupiedFn is_occupied,
    UnwrittenVault2InsertBoxMonFn insert_mon,
    void *ctx,
    uint16_t *out_restored_count)
{
    if (out_restored_count != NULL) {
        *out_restored_count = 0u;
    }
    if ((unwritten_is_bw1_era() && !unwritten_save_is_true_ending()) || !unwritten_save_is_act2_fracture_vault_active() ||
        unwritten_save_get_campaign_stage() < UNWRITTEN_STAGE_ACT3_HILBERT_FOUND) {
        return false;
    }
    if (layout == NULL || is_occupied == NULL || insert_mon == NULL) {
        return false;
    }
    uint16_t restored = 0u;
    if (!unwritten_vault2_scan(layout, is_occupied, insert_mon, ctx, &restored)) {
        return false;
    }
    /* Merge Rosa's Act II Dex2 back into her live Pokédex (Dex1 + Act III Johto). */
    if (live_dex_buf != NULL && live_dex_size == UNWRITTEN_STOCK_DEX_BYTES &&
        unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT2)) {
        uint8_t dex2_buf[UNWRITTEN_STOCK_DEX_BYTES];
        if (!unwritten_dex_snapshot_load(UNWRITTEN_DEX_SLOT_ACT2, dex2_buf, live_dex_size) ||
            !unwritten_dex_merge_into(live_dex_buf, dex2_buf, live_dex_size)) {
            return false;
        }
    }
    unwritten_save_set_act2_fracture_vault_active(false);
    unwritten_save_set_hilbert_dex_active(false);
    if (unwritten_save_get_campaign_stage() < UNWRITTEN_STAGE_RETURN1_CLEARED) {
        unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_RETURN1_CLEARED);
    }
    if (out_restored_count != NULL) {
        *out_restored_count = restored;
    }
    return true;
}

bool unwritten_story_apply_true_ending_core(void *live_dex_buf, uint32_t live_dex_size)
{
    if (unwritten_save_get_campaign_stage() != UNWRITTEN_STAGE_RETURN1_CLEARED) {
        return false;
    }
    uint8_t ending = unwritten_ending_for_answer(unwritten_save_get_ideology_choice());
    if (ending == UNWRITTEN_ENDING_NONE) return false;
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_TRUE_ENDING);
    if (ending == UNWRITTEN_ENDING_BOTH) {
        unwritten_save_set_vault_claimed_count(unwritten_save_get_state()->vault_mon_count);
        unwritten_legacy_box_mark_claimed();
        unwritten_save_set_act2_fracture_vault_active(false);
    }
    if (live_dex_buf != NULL && live_dex_size == UNWRITTEN_STOCK_DEX_BYTES) {
        uint8_t snap[UNWRITTEN_STOCK_DEX_BYTES];
        if (unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT1) &&
            unwritten_dex_snapshot_load(UNWRITTEN_DEX_SLOT_ACT1, snap, live_dex_size)) {
            (void)unwritten_dex_merge_into(live_dex_buf, snap, live_dex_size);
        }
        if (unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT2) &&
            unwritten_dex_snapshot_load(UNWRITTEN_DEX_SLOT_ACT2, snap, live_dex_size)) {
            (void)unwritten_dex_merge_into(live_dex_buf, snap, live_dex_size);
        }
    }
    unwritten_save_set_hilbert_dex_active(false);
    return true;
}

uint16_t unwritten_story_execute_action_core(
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
    case UNWRITTEN_STORY_ACT_ACT3_FOOTING:
        if (unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT2_FRACTURED) {
            unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_JOHTO);
        }
        res = 1u;
        break;
    case UNWRITTEN_STORY_ACT_ESCAPE_BEGIN:
        if (!unwritten_is_bw1_era() && unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT3_JOHTO &&
            unwritten_save_get_act3_chapter() == UNWRITTEN_ACT3_CH_KANTO) {
            if (out_warp_zone != NULL) {
                *out_warp_zone = (uint16_t)UNWRITTEN_POWER_PLANT_CELLS_ZONE_ID;
            }
            res = 1u;
        }
        break;
    case UNWRITTEN_STORY_ACT_ESCAPE_JOIN:
        if (unwritten_escape_active()) {
            if (out_warp_zone != NULL) {
                *out_warp_zone = (uint16_t)UNWRITTEN_POWER_PLANT_HALL_ZONE_ID;
            }
            res = 1u;
        }
        break;
    case UNWRITTEN_STORY_ACT_GAG_ENDING:
    case UNWRITTEN_STORY_ACT_WALK_THROUGH:
    case UNWRITTEN_STORY_ACT_STEP_ASHORE:
        res = 1u;
        break;
    case UNWRITTEN_STORY_ACT_RETURN1_GIANT_CHASM:
        if (!unwritten_is_bw1_era() &&
            unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_ACT3_HILBERT_FOUND &&
            unwritten_save_get_act3_chapter() == UNWRITTEN_ACT3_CH_SHRINE_LIT) {
            if (out_warp_zone != NULL) {
                *out_warp_zone = (uint16_t)UNWRITTEN_GIANT_CHASM_CAVE_ZONE_ID;
            }
            res = 1u;
        }
        break;
    case UNWRITTEN_STORY_ACT_RETURN2_ACCUMULA:
        if (unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_RETURN1_CLEARED) {
            if (out_warp_zone != NULL) {
                *out_warp_zone = (uint16_t)UNWRITTEN_BW1_ACCUMULA_ZONE;
            }
            res = 1u;
        }
        break;
    case UNWRITTEN_STORY_ACT_TRUE_ENDING:
        res = unwritten_story_apply_true_ending_core(live_dex_buf, live_dex_size) ? 1u : 0u;
        break;
    case UNWRITTEN_STORY_ACT_CHASM_DRAGON_SURGE:
    case UNWRITTEN_STORY_ACT_CHASM_CELEBI_LEAF:
        res = 1u;
        break;
    default:
        break;
    }
    unwritten_save_set_story_action_result(res);
    return res;
}

uint16_t unwritten_story_write_virtual_work_core(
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
    case UNWRITTEN_WORK_CAMPAIGN_STAGE:
        unwritten_save_set_campaign_stage((uint8_t)val);
        return (uint16_t)unwritten_save_get_campaign_stage();
    case UNWRITTEN_WORK_IDEOLOGY_CHOICE:
        unwritten_save_set_ideology_choice((uint8_t)val);
        return (uint16_t)unwritten_save_get_ideology_choice();
    case UNWRITTEN_WORK_ACT3_CHAPTER:
        unwritten_save_set_act3_chapter((uint8_t)val);
        return (uint16_t)unwritten_save_get_act3_chapter();
    case UNWRITTEN_WORK_STORY_ACTION:
        return unwritten_story_execute_action_core(val, live_dex_buf, live_dex_size, out_warp_zone);
    case UNWRITTEN_BW1_WORK_IDEOLOGY:
        unwritten_sync_bw1_ideology_from_work(val);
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
bool unwritten_act3_hm_allowed_core(uint8_t stage, bool is_bw1, uint16_t item_id, uint8_t johto_badge_mask)
{
    if (is_bw1 || stage < UNWRITTEN_STAGE_ACT3_JOHTO || stage >= UNWRITTEN_STAGE_TRUE_ENDING) {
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
} UnwrittenJohtoMegaReward;

/* Option A Mainland-First Act III Johto Gym Mega Stone rewards (chronological order).
 * Bit i corresponds to Johto badge flag (0x3F62 + i). */
static const UnwrittenJohtoMegaReward kJohtoMegaRewards[8] = {
    { 3u, 671u, "Sablenite received!",   "Morty entrusted you with Sablenite\nfor your Fog Badge victory!" },
    { 4u, 663u, "Heracronite received!", "Chuck entrusted you with Heracronite\nfor your Storm Badge victory!" },
    { 5u, 678u, "Steelixite received!",  "Jasmine gave you Steelixite\nfor your Mineral Badge victory!" },
    { 0u, 679u, "Pidgeotite received!",  "Falkner gave you Pidgeotite\nfor your Zephyr Badge victory!" },
    { 1u, 725u, "Golisopite received!",  "Bugsy entrusted you with Golisopite\nfor your Hive Badge victory!" },
    { 2u, 683u, "Lopunnite received!",   "Whitney gave you Lopunnite\nfor your Plain Badge victory!" },
    { 6u, 657u, "Abomasite received!",   "Pryce entrusted you with Abomasite\nfor your Glacier Badge victory!" },
    { 7u, 659u, "Gyaradosite received!", "Clair gave you Gyaradosite\nfor your Rising Badge victory!" },
};

uint16_t unwritten_act3_johto_badge_mega_stone(uint8_t badge_bit);
uint16_t unwritten_act3_johto_badge_mega_stone(uint8_t badge_bit)
{
    for (size_t i = 0u; i < (sizeof(kJohtoMegaRewards) / sizeof(kJohtoMegaRewards[0])); ++i) {
        if (kJohtoMegaRewards[i].badge_bit == badge_bit) {
            return kJohtoMegaRewards[i].item_id;
        }
    }
    return 0u;
}

#if !defined(BB2_HOST_TEST)

_Static_assert(sizeof(BoxPkm) == UNWRITTEN_BOX_MON_RAW_BYTES, "BoxPkm size must match UNWRITTEN_BOX_MON_RAW_BYTES");
_Static_assert(sizeof(PartyPkm) >= UNWRITTEN_BOX_MON_RAW_BYTES && sizeof(PartyPkm) <= UNWRITTEN_PARTY_MON_RAW_BYTES,
               "PartyPkm size must contain BoxPkm and fit inside UNWRITTEN_PARTY_MON_RAW_BYTES");
_Static_assert(sizeof(PokemonDexSave) == UNWRITTEN_STOCK_DEX_BYTES, "PokemonDexSave size must match UNWRITTEN_STOCK_DEX_BYTES");

static bool unwritten_setup_is_ghetsis(const BattleSetup *setup)
{
    return setup != NULL &&
           setup->battleType == BTL_TYPE_TRAINER &&
           setup->trainers[1] != NULL &&
           setup->trainers[1]->trainerId == UNWRITTEN_GHETSIS_GIANT_CHASM_TRAINER_ID;
}

uint16_t unwritten_fracture_get_active_zone_id(void)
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

bool unwritten_ruins_dot_visible(uint16_t tag)
{
    extern GameSystem *GSYS_GetActive(void);
    GameSystem *gsys = GSYS_GetActive();
    GameData *game = gsys ? GSYS_GetGameData(gsys) : NULL;
    return game && EventWork_FlagGet(GameData_GetEventWork(game), 80 + (tag & 7));
}

static u16 unwritten_get_active_zone_id(void)
{
    return unwritten_fracture_get_active_zone_id();
}

static bool sFractureLockoutActive = false;
static StringBuf *sLockoutStrBuf = NULL;

static void unwritten_lockout_fill_strbuf(StringBuf *sb, const char *text)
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

void unwritten_fracture_reset_battle_lockout(void)
{
    sFractureLockoutActive = false;
    if (sLockoutStrBuf != NULL) {
        GFL_StringBufFree(sLockoutStrBuf);
        sLockoutStrBuf = NULL;
    }
}

bool unwritten_fracture_is_lockout_active(void)
{
    return sFractureLockoutActive;
}

bool unwritten_fracture_check_lethal_lockout(
    BattleMainModule *mainModule, BattlePokemonCon *pokemonCon, BattleMon *target, u16 *damage)
{
    if (mainModule == NULL || pokemonCon == NULL || target == NULL || damage == NULL) {
        return false;
    }
    BattleSetup *setup = GetBattleSetup(mainModule);
    if (!unwritten_setup_is_ghetsis(setup)) {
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
    if (unwritten_fracture_check_lethal_lockout_core(
            setup->trainers[1]->trainerId,
            unwritten_get_active_zone_id(),
            targetIsEnemy,
            enemyAlive,
            hp,
            damage)) {
        sFractureLockoutActive = true;
        NitroPort_Log("[unwritten] Giant Chasm mid-battle lockout triggered: Ghetsis final mon clamped to 1 HP\n");
        return true;
    }
    return false;
}

bool unwritten_fracture_check_faint_lockout(
    BattleMainModule *mainModule, BattlePokemonCon *pokemonCon, BattleMon *target)
{
    if (mainModule == NULL || pokemonCon == NULL || target == NULL) {
        return false;
    }
    BattleSetup *setup = GetBattleSetup(mainModule);
    if (!unwritten_setup_is_ghetsis(setup)) {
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
    if (unwritten_fracture_check_faint_lockout_core(
            setup->trainers[1]->trainerId,
            unwritten_get_active_zone_id(),
            targetIsEnemy,
            enemyAlive)) {
        sFractureLockoutActive = true;
        NitroPort_Log("[unwritten] Giant Chasm mid-battle lockout triggered on direct faint effect (Perish Song/Destiny Bond)\n");
        return true;
    }
    return false;
}

enum {
    UNWRITTEN_LOCKOUT_SEQ_INIT = 0,
    UNWRITTEN_LOCKOUT_SEQ_WAIT_PULSE_MSG,
    UNWRITTEN_LOCKOUT_SEQ_WAIT_GLACIATE,
    UNWRITTEN_LOCKOUT_SEQ_WAIT_FREEZE,
    UNWRITTEN_LOCKOUT_SEQ_WAIT_RECALL,
    UNWRITTEN_LOCKOUT_SEQ_WAIT_LOCK_MSG_1,
    UNWRITTEN_LOCKOUT_SEQ_WAIT_LOCK_MSG_2,
    UNWRITTEN_LOCKOUT_SEQ_WAIT_SNOW_MSG,
    UNWRITTEN_LOCKOUT_SEQ_WAIT_GHETSIS_IN,
    UNWRITTEN_LOCKOUT_SEQ_WAIT_TAUNT_1,
    UNWRITTEN_LOCKOUT_SEQ_WAIT_TAUNT_2,
    UNWRITTEN_LOCKOUT_SEQ_WAIT_GHETSIS_WINS,
};

static void unwritten_lockout_start_msg(BattleViewCore *viewCore, const char *text)
{
    if (sLockoutStrBuf == NULL) {
        sLockoutStrBuf = GFL_StringBufCreate(256, HEAPID_USER);
    }
    if (sLockoutStrBuf != NULL) {
        unwritten_lockout_fill_strbuf(sLockoutStrBuf, text);
        BattleViewCore_StartMessageString(viewCore, sLockoutStrBuf, 0x78, NULL);
    }
}

BOOL unwritten_fracture_run_lockout_client(BattleMainModule *mainModule, BattleViewCore *viewCore, s32 *seq)
{
    if (mainModule == NULL || viewCore == NULL || seq == NULL) {
        return TRUE;
    }
    switch (*seq) {
    case UNWRITTEN_LOCKOUT_SEQ_INIT:
        GFL_SoundBGMStopImmediate();
        /* Unexpected glacial frost wash across the cavern as Ghetsis's last Pokemon holds at 1 HP. */
        BattleViewEffect_StartPaletteFade(BATTLE_VIEW_EFFECT_FADE_STAGE_FIELD, 0, 10, 2, 0x7F50u);
        unwritten_lockout_start_msg(
            viewCore,
            "Ghetsis's cane surged! A freezing\nshockwave tore across the cave!");
        *seq = UNWRITTEN_LOCKOUT_SEQ_WAIT_PULSE_MSG;
        break;
    case UNWRITTEN_LOCKOUT_SEQ_WAIT_PULSE_MSG:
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
            *seq = UNWRITTEN_LOCKOUT_SEQ_WAIT_GLACIATE;
        }
        break;
    case UNWRITTEN_LOCKOUT_SEQ_WAIT_GLACIATE:
        if (BattleViewCore_WaitMoveEffect(viewCore)) {
            u8 playerPos = BattlePositionToViewPosition(mainModule, 0);
            BattleMon *activeMon = BattleViewCore_GetMonAtViewPosition(viewCore, playerPos);
            if (activeMon != NULL && !IsFainted(activeMon)) {
                BattleViewCore_StartPositionEffect(viewCore, playerPos, BATTLE_VIEW_EFFECT_FREEZE);
                *seq = UNWRITTEN_LOCKOUT_SEQ_WAIT_FREEZE;
            } else {
                BattleViewEffect_StartPaletteFade(BATTLE_VIEW_EFFECT_FADE_STAGE_FIELD, 10, 7, 2, 0x3908u);
                unwritten_lockout_start_msg(
                    viewCore,
                    "Your Pok\xC3\xA9" "dex shrieked and locked\nevery Pok\xC3\xA9 Ball on your belt!");
                *seq = UNWRITTEN_LOCKOUT_SEQ_WAIT_LOCK_MSG_1;
            }
        }
        break;
    case UNWRITTEN_LOCKOUT_SEQ_WAIT_FREEZE:
        if (BattleViewCore_WaitPositionEffect(viewCore)) {
            u8 playerPos = BattlePositionToViewPosition(mainModule, 0);
            BattleViewCore_StartSwitchOut(viewCore, playerPos, BATTLE_VIEW_EFFECT_RECALL);
            *seq = UNWRITTEN_LOCKOUT_SEQ_WAIT_RECALL;
        }
        break;
    case UNWRITTEN_LOCKOUT_SEQ_WAIT_RECALL:
        if (BattleViewCore_WaitSwitchOut(viewCore)) {
            BattleViewEffect_StartPaletteFade(BATTLE_VIEW_EFFECT_FADE_STAGE_FIELD, 10, 7, 2, 0x3908u);
            unwritten_lockout_start_msg(
                viewCore,
                "Your Pok\xC3\xA9" "dex shrieked and locked\nevery Pok\xC3\xA9 Ball on your belt!");
            *seq = UNWRITTEN_LOCKOUT_SEQ_WAIT_LOCK_MSG_1;
        }
        break;
    case UNWRITTEN_LOCKOUT_SEQ_WAIT_LOCK_MSG_1:
        if (BattleViewCore_WaitMessage(viewCore)) {
            unwritten_lockout_start_msg(
                viewCore,
                "Another Trainer's name flashed on\nthe screen... None will open!");
            *seq = UNWRITTEN_LOCKOUT_SEQ_WAIT_LOCK_MSG_2;
        }
        break;
    case UNWRITTEN_LOCKOUT_SEQ_WAIT_LOCK_MSG_2:
        if (BattleViewCore_WaitMessage(viewCore)) {
            unwritten_lockout_start_msg(
                viewCore,
                "The snow blowing into the cave\nstopped in midair.");
            *seq = UNWRITTEN_LOCKOUT_SEQ_WAIT_SNOW_MSG;
        }
        break;
    case UNWRITTEN_LOCKOUT_SEQ_WAIT_SNOW_MSG:
        if (BattleViewCore_WaitMessage(viewCore)) {
            u8 oppClient = GetPlayerOpponentClientID(mainModule, 0);
            BattleViewEffect_SetTrainer(GetClientTrainerClass(mainModule, oppClient), 9, 0, 0, 0);
            BattleViewEffect_Start(BATTLE_VIEW_EFFECT_TRAINER_SLIDE_IN);
            *seq = UNWRITTEN_LOCKOUT_SEQ_WAIT_GHETSIS_IN;
        }
        break;
    case UNWRITTEN_LOCKOUT_SEQ_WAIT_GHETSIS_IN:
        if (!BattleViewEffect_IsBusy()) {
            unwritten_lockout_start_msg(
                viewCore,
                "Ghetsis: Hear that click? Your old\nPok\xC3\xA9" "dex just sealed every Ball!");
            *seq = UNWRITTEN_LOCKOUT_SEQ_WAIT_TAUNT_1;
        }
        break;
    case UNWRITTEN_LOCKOUT_SEQ_WAIT_TAUNT_1:
        if (BattleViewCore_WaitMessage(viewCore)) {
            unwritten_lockout_start_msg(
                viewCore,
                "Ghetsis: Not a single Pok\xC3\xA9mon can\nanswer you now. This bout is mine.");
            *seq = UNWRITTEN_LOCKOUT_SEQ_WAIT_TAUNT_2;
        }
        break;
    case UNWRITTEN_LOCKOUT_SEQ_WAIT_TAUNT_2:
        if (BattleViewCore_WaitMessage(viewCore)) {
            unwritten_lockout_start_msg(
                viewCore,
                "Team Plasma Ghetsis won the\nbattle!");
            *seq = UNWRITTEN_LOCKOUT_SEQ_WAIT_GHETSIS_WINS;
        }
        break;
    case UNWRITTEN_LOCKOUT_SEQ_WAIT_GHETSIS_WINS:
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

bool unwritten_fracture_should_trigger_after_battle(GameData *gameData, const BattleSetup *setup)
{
    bool wasLockout = sFractureLockoutActive;
    unwritten_fracture_reset_battle_lockout();
    if (gameData == NULL || !unwritten_setup_is_ghetsis(setup)) {
        return false;
    }
    if (!wasLockout && setup->result != BATTLE_RESULT_VICTORY) {
        return false;
    }
    PlayerState *ps = GameData_GetPlayerState(gameData);
    u16 zoneId = (ps != NULL) ? PlayerState_GetZoneID(ps) : 0u;
    return unwritten_fracture_should_trigger_for_state(
        setup->trainers[1]->trainerId,
        zoneId,
        true);
}

bool unwritten_fracture_should_trigger_return1_after_battle(GameData *gameData, const BattleSetup *setup)
{
    if (gameData == NULL || !unwritten_setup_is_ghetsis(setup)) {
        return false;
    }
    PlayerState *ps = GameData_GetPlayerState(gameData);
    u16 zoneId = (ps != NULL) ? PlayerState_GetZoneID(ps) : 0u;
    return unwritten_fracture_should_trigger_return1_for_state(
        setup->trainers[1]->trainerId,
        zoneId,
        setup->result == BATTLE_RESULT_VICTORY);
}

static void unwritten_clear_live_roster(SaveControl *save)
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

static void unwritten_set_continue_spawn(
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
        if (unwritten_save_is_true_ending()) {
            ZoneSpawnInfo *spawn = PlayerSave_GetNowSpawnZone(playerSave);
            CreateZoneChangeData(spawn, zone_id, (s16)rotation, pos.x, pos.y, pos.z);
            *PlayerSave_GetNextSpawnZone(playerSave) = *spawn;
            /* Return locations are table indices, not zone IDs. */
            SetCurrentTeleportOrDeathZone(gameData, unwritten_is_bw1_era() ? 1u : 18u);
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

static void unwritten_set_aspertia_house_spawn(SaveControl *save, GameData *gameData)
{
    VecFx32 pos;
    LoadZoneFlyPositionToVecFx32((u16)UNWRITTEN_ASPERTIA_HOUSE_ZONE_ID, &pos);
    unwritten_set_continue_spawn(save, gameData, (u16)UNWRITTEN_ASPERTIA_HOUSE_ZONE_ID, pos, 0u);
}

bool unwritten_fracture_execute(GameData *gameData)
{
    if (gameData == NULL || unwritten_is_bw1_era() ||
        unwritten_save_get_campaign_stage() != UNWRITTEN_STAGE_ACT2) {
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
    if (!unwritten_checkpoint_snapshot_rosa(blocks, size)) {
        return false;
    }
    if (!unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT2, dex, (uint32_t)sizeof(*dex))) {
        return false;
    }
    unwritten_save_set_act2_fracture_vault_active(true);

    if (unwritten_save_get_state()->bw1_completed != 0u) {
        /* Order 1: Hilbert already finished Act I -> Act III wake-up in Aspertia House.
         * Pokédex never resets; merge Act I snapshot BEFORE clearing live roster/HMs. */
        if (unwritten_dex_snapshot_exists(UNWRITTEN_DEX_SLOT_ACT1)) {
            PokemonDexSave dex1_snap;
            if (!unwritten_dex_snapshot_load(UNWRITTEN_DEX_SLOT_ACT1, &dex1_snap, (uint32_t)sizeof(dex1_snap)) ||
                !unwritten_dex_merge_into(dex, &dex1_snap, (uint32_t)sizeof(*dex))) {
                return false;
            }
        }
        unwritten_clear_live_roster(save);
        unwritten_act3_vault_hms(save);
        unwritten_save_set_hilbert_dex_active(true);
        unwritten_set_aspertia_house_spawn(save, gameData);
        unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_JOHTO);
        unwritten_save_set_pending_scene(UNWRITTEN_SCENE_ACT3_WAKE);
        NitroPort_Log("[unwritten] Giant Chasm Fracture (Order 1): Vault #2 sealed, advancing to Act III (z=428)\n");
    } else {
        /* Order 2: Rosa played Act II first -> Title Screen -> Act I (Hilbert). */
        unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT2_FRACTURED);
        unwritten_save_set_pending_scene(UNWRITTEN_SCENE_MEMORIES);
        NitroPort_Log("[unwritten] Giant Chasm Fracture (Order 2): Vault #2 sealed, queuing Act I Memories\n");
    }
    return true;
}

static u8 sFractureSaveRetries;

#define UNWRITTEN_GIANT_CHASM_DEFEAT_SCR_ID     12u
#define UNWRITTEN_FLAG_HIDE_CHASM_DEFEAT_CAST   0x3E61u
#define UNWRITTEN_WORK_FOLLOWER_TOGGLE          0x5004u

static void prepare_chasm_battle(EventWork *ew)
{
    if (ew == NULL) {
        return;
    }
    /* Cave entry 2 uses work 3 to position Ghetsis and the freed dragon after defusion. */
    u16 *story = EventWork_GetWorkPtr(ew, UNWRITTEN_GIANT_CHASM_STORY_WORK_ID);
    if (story != NULL) {
        *story = 3u;
    }
    u16 *follower = EventWork_GetWorkPtr(ew, UNWRITTEN_WORK_FOLLOWER_TOGGLE);
    if (follower != NULL) {
        *follower = 3u;
    }
    EventWork_FlagReset(ew, 0x0375u); /* Ghetsis */
    EventWork_FlagReset(ew, 0x0376u); /* N */
    EventWork_FlagReset(ew, 0x0378u); /* Zekrom or Reshiram */
    EventWork_FlagSet(ew, 0x0379u);   /* Fused Kyurem */
    EventWork_FlagSet(ew, 0x03C8u);   /* Shadow Triad */
    EventWork_FlagSet(ew, 0x03C9u);   /* Colress */
    EventWork_FlagSet(ew, UNWRITTEN_FLAG_HIDE_CHASM_DEFEAT_CAST);
}

static GameEventReturnCode unwritten_fracture_exit_callback(GameEvent *event, u32 *state, void *data)
{
    GameSystem *gsys = GameEvent_GetGameSystem(event);
    GameData *gameData = GSYS_GetGameData(gsys);
    (void)data;

    if (*state == 0u) {
        prepare_chasm_battle(gameData != NULL ? GameData_GetEventWork(gameData) : NULL);
        GFL_SoundBGMStopImmediate();
        GameEvent_ChainNext(event, unwritten_fracture_ui_create_lockout_event(gsys));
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
            EventScriptCall_Create(gsys, UNWRITTEN_GIANT_CHASM_DEFEAT_SCR_ID, NULL, HEAPID_GAME_EVENT));
        *state = 4u;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 4u) {
        /* Stop Celebi leaf overlay cleanly, then fade smoothly to black ONCE before the Pokédex Snap. */
        unwritten_fracture_ui_stop_celebi_leaf();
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
        GameEvent_ChainNext(event, unwritten_fracture_ui_create_snap_event(gsys));
        *state = 7u;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 7u) {
        /* Now pure black: restore temp follower flag, seal Vault #2 + vault HMs + set Act III spawn,
         * and save silently while holding black. */
        EventWork *ew = (gameData != NULL) ? GameData_GetEventWork(gameData) : NULL;
        if (ew != NULL) {
            EventWork_FlagSet(ew, UNWRITTEN_FLAG_HIDE_CHASM_DEFEAT_CAST);
            u16 *flw = EventWork_GetWorkPtr(ew, UNWRITTEN_WORK_FOLLOWER_TOGGLE);
            if (flw != NULL && *flw == 3u) {
                *flw = 0u;
            }
        }
        sFractureSaveRetries = 0u;
        GFL_SoundBGMStopImmediate();
        if (!unwritten_fracture_execute(gameData)) {
            NitroPort_Log("[unwritten] Fracture execute failed; skipping save to preserve pre-battle save\n");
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
            NitroPort_Log("[unwritten] Fracture exit save failed after 3 retries\n");
        } else if (result != SAVE_RESULT_OK) {
            return GAMEEVENT_CONTINUE;
        }
        *state = (result == SAVE_RESULT_OK) ? 9u : 10u;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 9u) {
        GameEvent_ChainNext(event, unwritten_campaign_create_credits_event(gsys));
        *state = 10u;
        return GAMEEVENT_CONTINUE;
    }
    /* Returning GAMEEVENT_DONE with parent==NULL exits GameSystem cleanly to Title Screen. */
    return GAMEEVENT_DONE;
}

GameEvent *unwritten_fracture_create_exit_event(GameSystem *gsys)
{
    return GameEvent_Create(gsys, NULL, unwritten_fracture_exit_callback, 0u);
}

bool unwritten_fracture_prepare_act3_return(SaveControl *save)
{
    if (save == NULL || !unwritten_save_is_act2_fracture_vault_active()) {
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
    if (!unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT1, &act1_dex, (uint32_t)sizeof(act1_dex))) {
        return false;
    }
    /* Non-destructively restore Rosa's Act II world state from 0x180000 (keeps Vault #2 intact!). */
    if (!unwritten_checkpoint_campaign(blocks, size, true)) {
        return false;
    }
    unwritten_clear_live_roster(save);
    unwritten_act3_vault_hms(save);
    if (!unwritten_dex_merge_into(dex, &act1_dex, (uint32_t)sizeof(*dex))) {
        return false;
    }
    unwritten_set_active_era(UNWRITTEN_ERA_BW2);
    unwritten_save_set_hilbert_dex_active(true);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_JOHTO);
    unwritten_set_aspertia_house_spawn(save, NULL);
    NitroPort_Log("[unwritten] Order 2 Return: Rosa world restored, Vault #2 kept active, Dex preserved, spawn z=428\n");
    return true;
}

static bool unwritten_box_pkm_is_occupied_cb(const uint8_t box_mon_136[UNWRITTEN_BOX_MON_RAW_BYTES], void *ctx)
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
} UnwrittenVault2Insert;

/* Fills boxes of their own after the last used one, then any free slot. Pokémon that came back on an
 * earlier visit are skipped; those that don't fit wait for the next one. */
static bool unwritten_box_pkm_insert_cb(const uint8_t box_mon_136[UNWRITTEN_BOX_MON_RAW_BYTES], void *ctx)
{
    UnwrittenVault2Insert *work = ctx;
    UnwrittenReunionState *st = unwritten_save_reunion();
    if (work->index++ < st->vault2_claimed) {
        return true;
    }
    BoxPkm copy;
    memcpy(&copy, box_mon_136, sizeof(copy));
    if (!unwritten_keep_vault_mon(&copy)) {
        st->vault2_claimed++;
        return true;
    }
    bool placed = false;
    for (u32 tray = work->firstTray; tray < BB2_BOX_MAX_TRAY && !placed; ++tray) {
        unwritten_reunion_open_boxes(work->boxes, tray + 1u); /* Inserting into a locked box is a fatal assertion */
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

static u32 unwritten_first_empty_tray(BoxSaveAccessor *boxes)
{
    u32 tray = BB2_BOX_MAX_TRAY;
    while (tray != 0u && countEmptySlotsInBox(boxes, tray - 1u) == BOX_MAX_POSITION) {
        --tray;
    }
    return tray;
}

bool unwritten_fracture_restore_vault2(GameData *gameData, BoxSaveAccessor *boxes)
{
    if (gameData == NULL || boxes == NULL || (unwritten_is_bw1_era() && !unwritten_save_is_true_ending()) ||
        !unwritten_save_is_act2_fracture_vault_active()) {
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

    UnwrittenVault2Layout layout;
    memset(&layout, 0, sizeof(layout));
    layout.save_size = save_size;
    layout.extra_size = unwritten_checkpoint_extra_size();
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

    UnwrittenVault2Insert work = { boxes, 0u, unwritten_first_empty_tray(boxes), 0u, false };
    PokemonDexSave *dex = GameData_GetPokedex(gameData);
    bool done = unwritten_fracture_restore_vault2_core(&layout, dex, (dex != NULL) ? (uint32_t)sizeof(*dex) : 0u,
                                                  unwritten_box_pkm_is_occupied_cb, unwritten_box_pkm_insert_cb, &work, NULL);
    u32 trays = (work.inserted + BOX_MAX_POSITION - 1u) / BOX_MAX_POSITION;
    if (trays > BB2_BOX_MAX_TRAY - work.firstTray) {
        trays = BB2_BOX_MAX_TRAY - work.firstTray;
    }
    unwritten_reunion_name_boxes(gameData, false, work.firstTray, trays);
    if (work.full) {
        unwritten_ui_queue_announcement(
            SEQ_ME_ITEM,
            "Your boxes are too full for your\nwhole Unova team.",
            "The rest are safe. Make room and\ncheck the PC again.");
    }
    if (!done) {
        return false;
    }
    unwritten_save_reunion()->vault2_claimed = 0u;
    NitroPort_Log("[unwritten] Vault #2 restored: %u Act II Pokemon this visit + Dex2 merged\n", (unsigned)work.inserted);
    return true;
}

static bool sReturn1IlexWarpPending = false;

bool unwritten_fracture_on_return1_victory(GameData *gameData)
{
    if (gameData == NULL || unwritten_is_bw1_era() ||
        unwritten_save_get_campaign_stage() != UNWRITTEN_STAGE_ACT3_HILBERT_FOUND) {
        return false;
    }
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(gameData);
    bool vault_restored = false;
    if (unwritten_save_is_act2_fracture_vault_active()) {
        if (boxes != NULL && unwritten_fracture_restore_vault2(gameData, boxes)) {
            vault_restored = true;
        } else {
            /* Keep Vault #2 sealed for PC retry if boxes were full, while advancing stage so Return #1 cannot softlock. */
            unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_RETURN1_CLEARED);
        }
    } else {
        unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_RETURN1_CLEARED);
    }
    /* Living-Memory Return #1: auto-snap Rosa's mind straight back to Ilex Forest Shrine (z=1120)
     * as soon as the field finishes resuming from Giant Chasm battle return. */
    sReturn1IlexWarpPending = true;
    if (vault_restored) {
        unwritten_ui_queue_announcement(
            SEQ_ME_KEYITEM,
            "Your Unova team has returned\nto the PC!",
            "Green light pulls you back to\nIlex Forest's shrine...");
    } else {
        unwritten_ui_queue_announcement(
            SEQ_ME_KEYITEM,
            "Green light pulls you back to\nIlex Forest's shrine...",
            "Free PC Box space and check the PC\nto welcome your Unova team back.");
    }
    NitroPort_Log("[unwritten] Return #1 Giant Chasm victory: vault2_restored=%u stage=%u (ilex snap queued)\n",
                  (unsigned)vault_restored, (unsigned)unwritten_save_get_campaign_stage());
    return true;
}

void unwritten_fracture_check_return1_warp(GameSystem *gsys, GameData *gameData)
{
    if (!sReturn1IlexWarpPending || gsys == NULL || gameData == NULL || unwritten_is_bw1_era() ||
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
        gsys, field, (u16)UNWRITTEN_ILEX_FOREST_ZONE_ID, &shrine_pos, 0u);
    if (ev != NULL) {
        GSYS_SetNowEvent(gsys, ev);
        NitroPort_Log("[unwritten] Return #1 auto-snap -> Ilex Forest Shrine (z=%u, 48, 88)\n",
                      (unsigned)UNWRITTEN_ILEX_FOREST_ZONE_ID);
    }
}

static uint8_t unwritten_read_johto_badge_mask(EventWork *ew)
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

void unwritten_act3_vault_hms(SaveControl *save)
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
    NitroPort_Log("[unwritten] Act III Fracture: vaulted HM01..HM06 from Bag for progressive Johto unlock\n");
}

static uint16_t sLastHmSyncKey = 0xFFFFu;

void unwritten_act3_reset_hm_sync_cache(void)
{
    sLastHmSyncKey = 0xFFFFu;
}

// The gym's WB terrain carries the source rail grid. Positions use z * 32 + x.
static u8 gymRails[1024];
static u16 gymStarts[11];
static struct {
    u32 start;
    int bag, from, to, tire, duration;
} gymPunch;

void unwritten_boxing_load(const u8 *rails)
{
    memcpy(gymRails, rails, sizeof(gymRails));
    gymPunch.duration = 0;
    for (int i = 0; i < 11; ++i) gymStarts[i] = rails[1024 + 2*i] + 32 * rails[1025 + 2*i];
}

static int gym_position(int i)
{
    if (i >= 5) return (*bb2_event_work_get_work_ptr(0x50BE) & (1u << (i-5))) ? -1 : gymStarts[i];
    u16 saved = *bb2_event_work_get_work_ptr(0x50B9 + i);
    return saved && saved < 1024 ? saved : gymStarts[i];
}

static int gym_at(int pos)
{
    for (int i = 0; i < 11; ++i) if (gym_position(i) == pos) return i;
    return -1;
}

bool unwritten_boxing_push(int x, int z, int dx, int dz)
{
    int step = dx + 32 * dz;
    int from = z * 32 + x + step;
    int bag = gym_at(from);
    if (OS_GetVBlankCount() - gymPunch.start < (u32)gymPunch.duration) return true;
    if (bag < 0) return false;
    if (bag >= 5) return true;
    int to = from, tire = -1;
    int axis = dx ? '-' : '|';
    if (gymRails[from] != axis && gymRails[from] != '+') return true;
    for (;;) {
        int next = to + step;
        if ((unsigned)next >= sizeof(gymRails)) break;
        int hit = gym_at(next);
        if (hit >= 5) {
            tire = hit;
            to = next;
            break;
        }
        if (hit >= 0 || (gymRails[next] != axis && gymRails[next] != '+')) break;
        to = next;
        if (gymRails[to] == '+') {
            int beyond = gym_at(to + step);
            if (beyond >= 5) tire = beyond;
            break;
        }
    }
    if (to == from) return true;
    gymPunch.bag = bag;
    gymPunch.from = from;
    gymPunch.to = to;
    gymPunch.tire = tire;
    int distance = (to - from) / step;
    gymPunch.duration = (distance * 4 + 4) * (tire >= 0 ? 2 : 1);
    gymPunch.start = OS_GetVBlankCount();
    if (tire >= 0) *bb2_event_work_get_work_ptr(0x50BE) |= 1u << (tire-5);
    else *bb2_event_work_get_work_ptr(0x50B9 + bag) = to;
    return true;
}

bool unwritten_boxing_draw(unsigned i, s32 *x, s32 *z)
{
    int tile = gym_position(i);
    u32 elapsed = OS_GetVBlankCount() - gymPunch.start;
    int duration = gymPunch.duration;
    if (elapsed < (u32)duration) {
        if ((int)i == gymPunch.tire && elapsed * 2 < (u32)duration) tile = gymStarts[i];
        if ((int)i == gymPunch.bag) {
            if (gymPunch.tire >= 0) {
                duration /= 2;
                if (elapsed > (u32)duration) elapsed = 2 * duration - elapsed;
            }
            int a = gymPunch.from, b = gymPunch.to;
            int t = (int)elapsed * 65536 / duration;
            *x = ((a % 32) * 16 - 248) * 4096 + (b % 32 - a % 32) * t;
            *z = ((a / 32) * 16 - 248) * 4096 + (b / 32 - a / 32) * t;
            return true;
        }
    }
    if (tile < 0) return false;
    *x = ((tile % 32) * 16 - 248) * 4096;
    *z = ((tile / 32) * 16 - 248) * 4096;
    return true;
}

static bool unwritten_in_sinnoh(GameData *gameData)
{
    PlayerState *player = GameData_GetPlayerState(gameData);
    return player != NULL && UNWRITTEN_IS_SINNOH_ZONE(PlayerState_GetZoneID(player));
}

// Keep Unova's last heal point intact throughout the separate Sinnoh journey.
#define SINNOH_CENTER_WORK 0x509Bu
#define SANDGEM_CENTER (UNWRITTEN_SINNOH_ZONE_BASE + 420u)
#define SINNOH_LEAGUE_LOBBY (UNWRITTEN_SINNOH_ZONE_BASE + 175u)

uint32_t unwritten_sinnoh_visited(GameData *gameData)
{
    EventWork *work = GameData_GetEventWork(gameData);
    const u16 *low = EventWork_GetWorkPtr(work, 0x5099u);
    const u16 *high = EventWork_GetWorkPtr(work, 0x509au);
    // Sinnoh scripts reserve the top two bits. Twinleaf is known on pre-discovery saves.
    return 1u | (*low & 0x3fffu) | ((*high & 15u) << 14);
}

void unwritten_sinnoh_discover(GameData *gameData, uint16_t zone)
{
    // The bit order is part of saved progress. Append new destinations at the end.
    static const u16 towns[] = {411, 418, 3, 45, 426, 65, 86, 433, 132, 120, 442, 33, 165, 150, 172, 188, 450, 457};
    for (unsigned i = 0; i < sizeof(towns) / sizeof(towns[0]); ++i) {
        if (zone != UNWRITTEN_SINNOH_ZONE_BASE + towns[i]) continue;
        u16 *visited = EventWork_GetWorkPtr(GameData_GetEventWork(gameData), 0x5099u + i / 14);
        if (visited != NULL) *visited |= 1u << (i % 14);
        return;
    }
}

static bool sinnoh_center(u16 zone)
{
    return UNWRITTEN_IS_SINNOH_ZONE(zone) && GetZoneMatrixId(zone) == GetZoneMatrixId(SANDGEM_CENTER);
}

void unwritten_sinnoh_visit_center(GameData *gameData, uint16_t zone)
{
    if (sinnoh_center(zone)) {
        u16 *center = EventWork_GetWorkPtr(GameData_GetEventWork(gameData), SINNOH_CENTER_WORK);
        if (center != NULL) *center = zone;
    }
}

uint16_t unwritten_sinnoh_return_center(GameData *gameData)
{
    if (!unwritten_in_sinnoh(gameData)) return 0;
    u16 *center = EventWork_GetWorkPtr(GameData_GetEventWork(gameData), SINNOH_CENTER_WORK);
    return center != NULL && sinnoh_center(*center) ? *center : SANDGEM_CENTER;
}

bool unwritten_sinnoh_trainer_back(uint32_t trainerClass, uint16_t *sprite)
{
    // Appended after the native back sprites and four standalone palettes.
    static const uint16_t partners[] = {UNWRITTEN_SINNOH_DAWN_CLASS, 103, 98, 236, 237, 239, 240};
    if (unwritten_fracture_get_active_zone_id() - UNWRITTEN_SINNOH_ZONE_BASE >= UNWRITTEN_SINNOH_ZONE_COUNT) return false;
    for (unsigned i = 0; i < sizeof(partners) / sizeof(partners[0]); ++i) {
        if (trainerClass == partners[i]) {
            *sprite = 36 + i;
            return true;
        }
    }
    return false;
}

bool unwritten_sinnoh_fog_cleared(GameData *gameData, uint16_t zone)
{
    return UNWRITTEN_IS_SINNOH_ZONE(zone) && GetZoneEnvFlagsWeather(zone) == WEATHER_TINT_9 &&
           GetNowWeather(gameData) == WEATHER_SUNNY;
}

uint8_t unwritten_battle_badges(GameData *gameData, uint8_t fallback)
{
    if (!gameData || !unwritten_in_sinnoh(gameData)) return fallback;
    EventWork *ew = GameData_GetEventWork(gameData);
    u16 *progress = ew ? EventWork_GetWorkPtr(ew, UNWRITTEN_SINNOH_STORY_WORK) : NULL;
    return unwritten_sinnoh_badges(progress ? *progress : 0);
}

uint16_t unwritten_obedience_limit(GameData *gameData, uint8_t badges)
{
    if (gameData && unwritten_in_sinnoh(gameData)) badges &= ~1u;
    return (badges + 1) * 10;
}

bool unwritten_sinnoh_pc_locked(GameData *gameData)
{
    if (gameData == NULL || !unwritten_in_sinnoh(gameData)) {
        return false;
    }
    EventWork *ew = GameData_GetEventWork(gameData);
    u16 *progress = ew != NULL ? EventWork_GetWorkPtr(ew, UNWRITTEN_SINNOH_STORY_WORK) : NULL;
    if (unwritten_sinnoh_npc_get(UNWRITTEN_SINNOH_REUNITED)) return false;
    // Older saves could already use Boxes after the League.
    return !progress || *progress < UNWRITTEN_SINNOH_CHAMPION_STAGE || unwritten_sinnoh_npc_get(UNWRITTEN_SINNOH_TRIP);
}

// The Center can take one member from a full party without exposing stored teams.
static u16 sinnoh_center_deposit(GameData *game, unsigned member)
{
    if (!unwritten_sinnoh_pc_locked(game)) return 0;
    u16 zone = PlayerState_GetZoneID(GameData_GetPlayerState(game));
    if (zone != SINNOH_LEAGUE_LOBBY && !sinnoh_center(zone)) {
        return 0;
    }
    PokemonParty *party = GameData_GetParty(game);
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(game);
    if (!party || !boxes || member >= PARTY_SIZE || PokemonParty_GetPkmCount(party) != PARTY_SIZE) return 0;
    PartyPkm *mon = PokemonParty_GetPkm(party, member);
    if (PokemonParty_GetParam(mon, PKM_PARAM_ITEM, NULL)) return 2;
    for (unsigned i = 0; i < PARTY_SIZE; ++i) {
        if (i == member) continue;
        PartyPkm *other = PokemonParty_GetPkm(party, i);
        if (PokemonParty_GetParam(other, PKM_PARAM_EGG_OR_BAD_EGG, NULL) ||
            !PokemonParty_GetParam(other, PKM_PARAM_HP, NULL)) continue;
        int tray = 0, slot = 0;
        if (!BoxSaveAccessor_GetNextFreeBoxSlot(boxes, &tray, &slot) ||
            !BoxSaveAccessor_SetPkm(boxes, tray, slot, PokemonParty_GetBoxPkm(mon))) return 0;
        if (PokemonParty_RemovePkm(party, member)) return 1;
        BoxSaveAccessor_ClearPkm(boxes, tray, slot);
        return 0;
    }
    return 3;
}

static bool sinnoh_party_slots(GameData *gameData, u8 *tray, u8 *slot)
{
    if (!gameData) return false;
    u16 zone = PlayerState_GetZoneID(GameData_GetPlayerState(gameData));
    EventWork *ew = GameData_GetEventWork(gameData);
    u16 *progress = ew ? EventWork_GetWorkPtr(ew, UNWRITTEN_SINNOH_STORY_WORK) : NULL;
    PokemonParty *party = GameData_GetParty(gameData);
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(gameData);
    if (!progress || !party || !boxes) return false;
    if (zone == 1242) {
        if (*progress != 0 || unwritten_save_get_campaign_stage() < UNWRITTEN_STAGE_ACT3_JOHTO) return false;
    } else if (zone != UNWRITTEN_SINNOH_ROUTE_202 - 1u || (*progress != 6 && *progress != 7)) {
        return false;
    }
    int count = PokemonParty_GetPkmCount(party);
    if (count < 0 || count > PARTY_SIZE) {
        return false;
    }
    // Keep mail with its owner. Boxing only stores the BoxPkm portion of a party member.
    for (int i = 0; i < count; ++i) {
        PartyPkm *mon = PokemonParty_GetPkm(party, i);
        if (PML_ItemIsMail(PokemonParty_GetParam(mon, PKM_PARAM_ITEM, NULL))) {
            return false;
        }
    }
    int found = 0;
    for (u32 t = 0; t < BoxSaveAccessor_GetAvailableBoxCount(boxes) && found < count; ++t) {
        for (u32 s = 0; s < BOX_MAX_POSITION && found < count; ++s) {
            if (!BoxSaveAccessor_GetPkmParam(boxes, t, s, PKM_PARAM_SPECIES_VALID, NULL)) {
                tray[found] = t;
                slot[found++] = s;
            }
        }
    }
    return found == count;
}

bool unwritten_sinnoh_begin_party(GameData *gameData, PartyPkm *starter)
{
    u8 tray[PARTY_SIZE], slot[PARTY_SIZE];
    if (!starter || !sinnoh_party_slots(gameData, tray, slot)) return false;
    PokemonParty *party = GameData_GetParty(gameData);
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(gameData);
    int count = PokemonParty_GetPkmCount(party);
    int placed = 0;
    for (; placed < count; ++placed) {
        BoxPkm *mon = PokemonParty_GetBoxPkm(PokemonParty_GetPkm(party, placed));
        if (!BoxSaveAccessor_SetPkm(boxes, tray[placed], slot[placed], mon)) {
            break;
        }
    }
    if (placed == count) {
        PokemonParty original = *party;
        PokemonParty_Init(party);
        if (PokemonParty_AddPkm(party, starter)) {
            u16 positions[PARTY_SIZE] = {0};
            for (int i = 0; i < count; ++i)
                positions[i] = 1 + tray[i] * BOX_MAX_POSITION + slot[i];
            unwritten_sinnoh_store_team(positions);
            return true;
        }
        *party = original;
    }
    while (placed > 0) {
        --placed;
        BoxSaveAccessor_ClearPkm(boxes, tray[placed], slot[placed]);
    }
    return false;
}

static u16 sinnoh_reunite(GameData *game)
{
    u16 room = PlayerState_GetZoneID(GameData_GetPlayerState(game)) - UNWRITTEN_SINNOH_ZONE_BASE;
    if (room != 220 && room != 221 && room != 584 && room != 585) return 0;
    u16 *progress = EventWork_GetWorkPtr(GameData_GetEventWork(game), UNWRITTEN_SINNOH_STORY_WORK);
    if (!progress || *progress < UNWRITTEN_SINNOH_PORTAL_STAGE) return 0;
    if (unwritten_sinnoh_npc_get(UNWRITTEN_SINNOH_REUNITED)) return 1;
    PokemonParty *party = GameData_GetParty(game);
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(game);
    if (!party || !boxes) return 0;
    // Only withdraw into empty slots. Full parties keep their companions in the shared PC.
    for (unsigned i = 0; i < PARTY_SIZE && PokemonParty_GetPkmCount(party) < PARTY_SIZE; ++i) {
        u16 position = unwritten_sinnoh_team_position(i);
        if (!position) break;
        unsigned tray = (position - 1) / BOX_MAX_POSITION, slot = (position - 1) % BOX_MAX_POSITION;
        if (tray >= BoxSaveAccessor_GetAvailableBoxCount(boxes) ||
            !BoxSaveAccessor_GetPkmParam(boxes, tray, slot, PKM_PARAM_SPECIES_VALID, NULL)) continue;
        PartyPkm *mon = boxPkmRegenToPartyPkm(BoxSaveAccessor_GetPkm(boxes, tray, slot), HEAPID_GAME_EVENT);
        if (!mon) break;
        if (PokemonParty_AddPkm(party, mon)) BoxSaveAccessor_ClearPkm(boxes, tray, slot);
        GFL_HeapFree(mon);
    }
    unwritten_sinnoh_npc_set(UNWRITTEN_SINNOH_REUNITED);
    return 2;
}

void unwritten_act3_sync_hms(GameData *gameData, bool announce)
{
    if (gameData == NULL || (unwritten_is_bw1_era() && !unwritten_save_is_true_ending())) {
        return;
    }
    uint8_t stage = unwritten_save_get_campaign_stage();
    /* Rosa's Johto Badges say nothing about what Hilbert carries during his escape. */
    if (stage < UNWRITTEN_STAGE_ACT3_JOHTO || unwritten_escape_active() || unwritten_in_sinnoh(gameData)) {
        return;
    }
    bool in_bw1 = unwritten_is_bw1_era();
    if (in_bw1 && announce) {
        return;
    }
    EventWork *ew = GameData_GetEventWork(gameData);
    BagSave *bag = GameData_GetBag(gameData);
    if (ew == NULL || bag == NULL) {
        return;
    }
    uint8_t bmask = in_bw1 ? 0u : unwritten_read_johto_badge_mask(ew);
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
        bool allow = unwritten_act3_hm_allowed_core(stage, false, kSpecs[i].item, bmask);
        bool has = (BagSave_CheckAmount(bag, kSpecs[i].item, 1u, HEAPID_GAME_EVENT) == TRUE);
        if (!allow && has) {
            (void)BagSave_SubItem(bag, kSpecs[i].item, 1u, HEAPID_GAME_EVENT);
        } else if (!key_unchanged && allow && !has) {
            (void)BagSave_AddItem(bag, kSpecs[i].item, 1u, HEAPID_GAME_EVENT);
            if (announce && !first_load && stage < UNWRITTEN_STAGE_TRUE_ENDING && kSpecs[i].title != NULL) {
                unwritten_ui_queue_announcement(SEQ_ME_KEYITEM, kSpecs[i].title, kSpecs[i].body);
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
                        unwritten_ui_queue_announcement(
                            SEQ_ME_ITEM,
                            kJohtoMegaRewards[i].title,
                            kJohtoMegaRewards[i].body);
                    }
                    NitroPort_Log("[unwritten] Act III Johto Badge bit %u awarded Mega Stone item %u\n",
                                  (unsigned)bit, (unsigned)item_id);
                }
            }
        }
    }
}

bool unwritten_act3_hm_item_allowed(GameData *gameData, u16 item_id)
{
    if (gameData == NULL || item_id < ITEM_HM01 || item_id > ITEM_HM06) {
        return true;
    }
    if (unwritten_in_sinnoh(gameData)) {
        return true;
    }
    uint8_t bmask = unwritten_read_johto_badge_mask(GameData_GetEventWork(gameData));
    return unwritten_act3_hm_allowed_core(unwritten_save_get_campaign_stage(), unwritten_is_bw1_era(), item_id, bmask);
}

static bool unwritten_field_hm_allowed(GameData *gameData, u16 item)
{
    if (!unwritten_in_sinnoh(gameData)) {
        return unwritten_act3_hm_item_allowed(gameData, item);
    }
    // Other campaigns can leave field moves and HMs in the postgame save.
    if (item == ITEM_HM02 || item == ITEM_HM03 || item == ITEM_HM04 || item == ITEM_HM05) {
        EventWork *ew = GameData_GetEventWork(gameData);
        u16 *progress = ew != NULL ? EventWork_GetWorkPtr(ew, UNWRITTEN_SINNOH_STORY_WORK) : NULL;
        u16 required = item == ITEM_HM02 ? 61u : // Looker leaves the Veilstone warehouse floor open.
                       item == ITEM_HM03 ? UNWRITTEN_SINNOH_SURF_STAGE :
                       item == ITEM_HM04 ? UNWRITTEN_SINNOH_STRENGTH_STAGE : UNWRITTEN_SINNOH_WATERFALL_STAGE;
        if (progress == NULL || *progress < required) {
            return false;
        }
        if (item == ITEM_HM03) {
            return true;
        }
    }
    BagSave *bag = GameData_GetBag(gameData);
    return bag != NULL && BagSave_GetExistingItemCount(bag, item) != 0u;
}

bool unwritten_act3_hm_event_allowed(GameData *gameData, u32 hm_event_kind)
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
    return unwritten_field_hm_allowed(gameData, item_id);
}

bool unwritten_act3_hm_move_allowed(GameData *gameData, u16 move_id)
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
    return unwritten_field_hm_allowed(gameData, item_id);
}

void unwritten_prepare_true_ending_continue_spawn(GameSystem *gsys, GameData *gameData)
{
    if (gameData == NULL) {
        return;
    }
    const u8 ending = unwritten_ending();
    EventWork *ew = GameData_GetEventWork(gameData);
    SaveControl *save = GameData_GetSaveControl(gameData);
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(gameData);
    if (ending == UNWRITTEN_ENDING_ROSA) {
        /* The plaza always uses Hilbert. Restore Rosa's event block before accessing her house. */
        if (unwritten_is_bw1_era()) unwritten_cross_time(ew, 0u);
        if (unwritten_save_get_state()->header_flags & UNWRITTEN_HDR_FLAG_HILBERT) unwritten_campaign_swap_trainer(gameData);
        EventWork_FlagReset(ew, 0x02E4u);
        EventWork_FlagSet(ew, 0x02E3u);
        *EventWork_GetWorkPtr(ew, 0x41ADu) = 4u;
        (void)unwritten_fracture_restore_vault2(gameData, boxes);
        unwritten_act3_sync_hms(gameData, false);
        VecFx32 home;
        LoadZoneFlyPositionToVecFx32(UNWRITTEN_ASPERTIA_HOUSE_ZONE_ID, &home);
        home.x = (4 << 16) + 0x8000;
        home.z = (6 << 16) + 0x8000;
        unwritten_set_continue_spawn(save, gameData, UNWRITTEN_ASPERTIA_HOUSE_ZONE_ID, home, 0u);
        return;
    }
    if (!unwritten_is_bw1_era()) unwritten_cross_time(ew, 67u);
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
    *EventWork_GetWorkPtr(ew, 0x41F1u) = ending == UNWRITTEN_ENDING_HILBERT ? 2u : 3u;
    if (ending == UNWRITTEN_ENDING_HILBERT) {
        (void)unwritten_campaign_deposit_legacy_box_to_pc_ex(gameData, boxes, false);
    }
    unwritten_act3_sync_hms(gameData, false);
    if (ending == UNWRITTEN_ENDING_BOTH) {
        VecFx32 room = { (5 << 16) + 0x8000, 0, (6 << 16) + 0x8000 };
        unwritten_set_continue_spawn(save, gameData, UNWRITTEN_BW1_START_ZONE, room, 0u);
        return;
    }
    VecFx32 home = { (5 << 16) + 0x8000, 0, (8 << 16) + 0x8000 };
    unwritten_set_continue_spawn(save, gameData, UNWRITTEN_BW1_ZONE_BASE + UNWRITTEN_BW1_RAW_PLAYER_HOUSE_1F, home, 0u);
}

/* The same door, camera and walk-in as when the player uses the entrance by hand. */
static GameEvent *unwritten_walk_through_event(GameSystem *gsys)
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

/* Reforged resolves duplicate indices once in order, even when an increment
 * collides with an earlier byte again. */
static u16 plot_model(const UnwrittenBerryPlot *p, u16 original)
{
    if (!p || !p->stage) return original;
    if (p->stage == 6 || p->stage == 1) return 11281;
    if (p->stage == 2) return 11282;
    return 11283 + (p->item - 149) * 3 + p->stage - 3;
}

u16 unwritten_berry_model(unsigned index, u16 original)
{
    return plot_model(unwritten_berry_plot(index, RTC_ConvertSecondsCached() / 60), original);
}

typedef struct {
    GameSystem *gsys;
    NameEntryParam *input;
    ScriptWork *work;
    u16 *result;
} TabletEntry;

static GameEventReturnCode tablet_input(GameEvent *event, u32 *state, void *data)
{
    TabletEntry *entry = data;
    if (!*state) {
        GameEvent_ChainNext(event, ReturnToField_CreateNameInputEvent(
            entry->gsys, GSYS_GetField(entry->gsys), entry->input, TRUE));
        *state = 1;
        return FALSE;
    }
    StringBuf *name = entry->input->name;
    if (!entry->input->canceled && GFL_StringBufGetCharCount(name)) {
        /* Keep unconfirmed text in this script only. */
        const u16 *letters = GFL_StringBufGetStringPtr(name);
        unsigned length = GFL_StringBufGetCharCount(name);
        ScriptWork_SetWorkValue(entry->work, 0x8000, length);
        for (unsigned i = 0; i < length; i++)
            ScriptWork_SetWorkValue(entry->work, 0x8001 + i, letters[i]);
        GFL_WordSetSetStringBuffer(ScriptWork_GetWordSet(entry->work), 0, name, 0, 1, 2);
        *entry->result = 1;
    }
    NameEntryParam_Free(entry->input);
    return TRUE;
}

bool unwritten_tablet_interact(FieldScriptEnv *env, u16 *result, u16 action)
{
    *result = 0;
    GameData *game = FieldScriptEnv_GetGameData(env);
    if (!game || !unwritten_in_sinnoh(game)) return false;
    ScriptWork *work = FieldScriptEnv_GetScriptWork(env);
    WordSet *words = ScriptWork_GetWordSet(work);
    if (action == 0x207) {
        u16 letters[UNWRITTEN_THANKS_LENGTH];
        unsigned length = ScriptWork_ResolveHybridValue(work, game, 0x8000);
        if (!length || length > UNWRITTEN_THANKS_LENGTH) return false;
        for (unsigned i = 0; i < length; i++)
            letters[i] = ScriptWork_ResolveHybridValue(work, game, 0x8001 + i);
        unwritten_tablet_write(letters, length);
        *result = 1;
        return false;
    }
    if (action == 0x206) {
        u16 saved[UNWRITTEN_THANKS_LENGTH + 1];
        if (!unwritten_tablet_read(saved)) return false;
        StringBuf *name = GFL_StringBufCreate(UNWRITTEN_THANKS_LENGTH + 1, HEAPID_GAME_EVENT);
        GFL_StringBufLoadString(name, saved);
        GFL_WordSetSetStringBuffer(words, 0, name, 0, 1, 2);
        GFL_StringBufFree(name);
        *result = 1;
        return false;
    }
    GameSystem *gsys = FieldScriptEnv_GetGameSystem(env);
    GameEvent *event = GameEvent_Create(gsys, 0, tablet_input, sizeof(TabletEntry));
    TabletEntry *entry = GameEvent_GetData(event);
    entry->gsys = gsys;
    entry->work = work;
    entry->result = result;
    entry->input = setupNameEntry(HEAPID_GAME_EVENT, NAME_ENTRY_THANKS,
                                  getTrainerGender(GetGameDataPlayerInfo(game)), 0, UNWRITTEN_THANKS_LENGTH,
                                  NULL, getTrainerGameInfoAddress(GameData_GetSaveControl(game)));
    ScriptWork_CallEvent(work, event);
    return true;
}

u16 unwritten_berry_interact(FieldScriptEnv *env, u16 action)
{
    ScriptWork *work = FieldScriptEnv_GetScriptWork(env);
    GameData *game = FieldScriptEnv_GetGameData(env);
    FieldActor *actor = ScriptWork_GetParentActor(work);
    if (!actor || !game || !unwritten_in_sinnoh(game)) return 0;
    unsigned index = GetActorUserParam(actor, 0) - UNWRITTEN_SINNOH_PLOT_TAG;
    u32 now = RTC_ConvertSecondsCached() / 60;
    UnwrittenBerryPlot *p = unwritten_berry_plot(index, now);
    if (!p) return 0;
    BagSave *bag = GameData_GetBag(game);
    u16 item = p->stage ? p->item : GetActorUserParam(actor, 1);
    u16 count = p->stage ? ((p->growth >> 11) & 3u) * p->rating : GetActorUserParam(actor, 2);
    if (p->stage && count < 2) count = 2;
    if (action == 0x201) {
        u16 seed = ScriptWork_ResolveHybridValue(work, game, 0x8013);
        u16 growth = ScriptWork_ResolveHybridValue(work, game, 0x8014);
        if (p->stage != 6 || seed < 149 || seed > 212 || !(growth & 31) ||
            !BagSave_SubItem(bag, seed, 1, HEAPID_GAME_EVENT)) return 0;
        u16 *planted = bb2_event_work_get_work_ptr(UNWRITTEN_VILLA_PLANTINGS);
        if (planted && *planted < 50) ++*planted;
        growth |= p->growth & 0xE000;
        *p = (UnwrittenBerryPlot){now, growth, seed, 1, unwritten_berry_duration(growth, false), 100, 5, 0};
    } else if (action == 0x202) {
        if (!p->stage || p->stage >= 5) return 0;
        p->moisture = 100;
    } else if (action == 0x203) {
        if ((p->stage && p->stage != 5) || !BagSave_AddItem(bag, item, count, HEAPID_GAME_EVENT)) return 0;
        *p = (UnwrittenBerryPlot){.stage = 6};
    } else if (action == 0x204) {
        u16 mulch = ScriptWork_ResolveHybridValue(work, game, 0x8018);
        if (p->stage != 6 || p->growth || mulch < 95 || mulch > 98 ||
            !BagSave_SubItem(bag, mulch, 1, HEAPID_GAME_EVENT)) return 0;
        p->growth = (mulch - 94) << 13;
    }
    u16 model = plot_model(p, FieldActor_GetObjCode(actor));
    if (model != FieldActor_GetObjCode(actor)) FieldActor_UpdateBlInfoForNewObjCode(actor, model);
    ScriptWork_SetWorkValue(work, 0x8010, item);
    ScriptWork_SetWorkValue(work, 0x8011, count);
    ScriptWork_SetWorkValue(work, 0x8012, p->moisture);
    if (action == 0x200 && p->stage == 6) {
        unsigned pages = 0;
        for (unsigned i = 0; i < 64; i++)
            if (BagSave_GetExistingItemCount(bag, 149 + i)) pages |= 1u << (i / 24);
        ScriptWork_SetWorkValue(work, 0x8015, pages);
        ScriptWork_SetWorkValue(work, 0x8018, p->growth ? 94 + (p->growth >> 13) : 0);
    }
    return p->stage ? p->stage : 5;
}

static bool honey_rare_tree(u32 id, u32 tree)
{
    u8 indices[4];
    for (u32 i = 0; i < 4; ++i) {
        indices[i] = ((id >> (24 - 8 * i)) & 255) % 21;
        for (u32 j = 0; j < i; ++j) {
            if (indices[i] == indices[j]) indices[i] = (indices[i] + 1) % 21;
        }
        if (indices[i] == tree) return true;
    }
    return false;
}

static u16 honey_group(bool rare, u32 roll)
{
    if (rare && roll == 0) return 3;
    if (roll < 10) return 0;
    return (roll < 30) == rare ? 1 : 2;
}

static u16 honey_slot(u32 roll)
{
    return roll < 5 ? 5 : roll < 10 ? 4 : roll < 20 ? 3 : roll < 40 ? 2 : roll < 60 ? 1 : 0;
}

static u16 honey_strength(u16 group, u32 roll)
{
    if (group == 3) return roll < 5 ? 2 : roll < 6 ? 1 : roll < 7 ? 0 : 3;
    if (group == 2) return roll < 75 ? 2 : roll < 95 ? 1 : roll < 96 ? 0 : 3;
    if (group == 1) return roll < 19 ? 2 : roll < 79 ? 1 : roll < 99 ? 0 : 3;
    return roll < 1 ? 2 : roll < 19 ? 1 : roll < 99 ? 0 : 3;
}

static u16 honey_status(const u16 *record)
{
    u16 slot = record[2] & 0xff;
    u32 start = record[0] | ((u32)record[1] << 16);
    if (!start || !slot || slot > 18) return 0;
    u32 age = (u32)(RTC_ConvertSecondsCached() / 60) - start;
    return age >= 1440 ? 0 : age < 360 ? 1 : 1 + slot;
}

u16 unwritten_sinnoh_marsh_visitor(GameData *game, u16 zone)
{
    if (!game || !UNWRITTEN_IS_MARSH_ZONE(zone)) return 0;
    u16 file = GetZoneEncounterID(zone);
    if (file == 0x1fff || GFL_ArcSystemGetDataLength(ARCID_ENCOUNTDATA, file) !=
        UNWRITTEN_MARSH_POOL_OFFSET + UNWRITTEN_MARSH_POOL_SIZE) return 0;
    EventWork *work = GameData_GetEventWork(game);
    const u16 *progress = EventWork_GetWorkPtr(work, UNWRITTEN_SINNOH_STORY_WORK);
    u32 seed = unwritten_sinnoh_daily_seed(getIDAsUInt(GetGameDataPlayerInfo(game)), RTC_ConvertSecondsCached() / 86400);
    // Each of the six areas uses five bits. Repeated entries carry the original weights.
    u32 index = (seed >> (5 * (zone - UNWRITTEN_SINNOH_MARSH_FIRST))) & 31;
    if (progress && *progress >= UNWRITTEN_SINNOH_CHAMPION_STAGE) index += 32;
    u16 species = 0;
    GFL_ArcSystemReadRange(&species, ARCID_ENCOUNTDATA, file,
                           UNWRITTEN_MARSH_POOL_OFFSET + index * sizeof(species), sizeof(species));
    return species;
}

u16 unwritten_sinnoh_outbreak(GameData *game)
{
    if (!game) return 0;
    const u16 *progress = EventWork_GetWorkPtr(GameData_GetEventWork(game), UNWRITTEN_SINNOH_STORY_WORK);
    if (!progress || *progress <= UNWRITTEN_SINNOH_CHAMPION_STAGE) return 0;
    u32 id = getIDAsUInt(GetGameDataPlayerInfo(game));
    return 1 + unwritten_sinnoh_daily_seed(id, RTC_ConvertSecondsCached() / 86400) % 22;
}

u8 unwritten_honey_shakes(u32 tree)
{
    if (tree >= 21) return 0;
    const u16 *record = unwritten_event_work_get_work_ptr(UNWRITTEN_BW1_WORK_BASE + 0x1a1 + 3 * tree);
    if (!record || !(record[2] & 0x300) || honey_status(record) < 2) return 0;
    return (record[2] >> 8) & 3;
}

/* The existing UNWR works 41A0..41DF hold the last tree, then a minute
 * timestamp, one-based slot and shake strength per tree. Use the shared RTC
 * rather than the accelerated field clock for the six-hour wait. */
static u16 honey_action(GameData *game, u16 action)
{
    u32 tree = action & 31;
    u16 *last = unwritten_event_work_get_work_ptr(UNWRITTEN_BW1_WORK_BASE + 0x1a0);
    if (!game || !last || tree >= 21) return 0;
    u16 *record = last + 1 + 3 * tree;
    if (action < 0x120) return honey_status(record);
    if (action < 0x140) {
        u32 now = (u32)(RTC_ConvertSecondsCached() / 60);
        u16 slot = record[2] & 0xff;
        u16 group;
        bool reuse = *last == tree + 1 && slot <= 18 && GFL_RandomLCAlt(100) < 90;
        if (reuse) {
            group = slot && !(record[2] & 0x400) ? 1 + (slot - 1) / 6 : 0;
        } else {
            u32 id = getIDAsUInt(GetGameDataPlayerInfo(game));
            group = honey_group(honey_rare_tree(id, tree), GFL_RandomLCAlt(100));
        }
        *last = tree + 1;
        /* Reusing a failed roll draws from pool one but retains group zero's
         * shake odds, including on subsequent applications (bit 10). */
        if (group || reuse) {
            slot = 1 + (group ? group - 1 : 0) * 6 + honey_slot(GFL_RandomLCAlt(100));
        } else {
            now = slot = 0;
        }
        record[0] = now;
        record[1] = now >> 16;
        record[2] = slot | (honey_strength(group, GFL_RandomLCAlt(100)) << 8)
            | (group ? 0 : 0x400);
        return 1;
    }
    record[0] = record[1] = 0;
    u16 level = 5 + GFL_RandomLCAlt(11);
    PartyPkm *lead = PokemonParty_GetPkm(GameData_GetParty(game), 0);
    if (lead && !PokemonParty_GetParam(lead, PKM_PARAM_IS_EGG, NULL)) {
        u32 ability = PokemonParty_GetParam(lead, PKM_PARAM_ABILITY, NULL);
        if ((ability == ABILITY_PRESSURE || ability == ABILITY_HUSTLE || ability == ABILITY_VITAL_SPIRIT)
            && GFL_RandomLCAlt(2)) level = 15;
    }
    return level;
}

// Reforged command 0x2F4 consumes the eighth draw but always leaves that seat empty.
static void sinnoh_villa_roll(EventWork *work)
{
    u16 *guest = EventWork_GetWorkPtr(work, UNWRITTEN_VILLA_VISITOR);
    const u16 *first = EventWork_GetWorkPtr(work, UNWRITTEN_VILLA_OWNED);
    const u16 *last = EventWork_GetWorkPtr(work, UNWRITTEN_VILLA_OWNED + 1);
    if (!guest || *guest || !first || !last || !(*first & 1u)) return;

    unsigned count = __builtin_popcount(*first & 1023u) + __builtin_popcount(*last & 1023u);
    unsigned chance = count >= 12 ? 90 : count >= 8 ? 75 : 25;
    unsigned pool = count >= 12 ? 15 : count >= 8 ? 12 : 4;
    // Keep the day's guest and conversation together across area changes.
    *guest = GFL_RandomLCAlt(100) < chance
        ? 100 + 5 * GFL_RandomLCAlt(pool) + GFL_RandomLCAlt(5)
        : UNWRITTEN_VILLA_NO_GUEST;
}

static u16 sinnoh_guest_leader(u16 first, u16 second)
{
    for (unsigned attempt = 1; ; ++attempt) {
        u16 pick = GFL_RandomLCAlt(65536) % 9;
        if (pick == 8 || attempt == 8) return 8;
        if (pick != first && pick != second) return pick;
    }
}

static u16 sinnoh_battleground(EventWork *work)
{
    u16 *saved = EventWork_GetWorkPtr(work, UNWRITTEN_SINNOH_BATTLEGROUND_WORK);
    if (!saved) return 0;
    if (!(*saved & 0x8000u)) {
        u16 first = GFL_RandomLCAlt(65536) & 7;
        u16 second = sinnoh_guest_leader(first, 8);
        u16 third = sinnoh_guest_leader(first, second);
        u16 partner = GFL_RandomLCAlt(65536) % 6;
        u16 dialogue = GFL_RandomLCAlt(2);
        *saved = 0x8000u | first | (second << 3) | (third << 7) | (partner << 11) | (dialogue << 14);
    }
    // Local work 0x4015..18 holds the four sprite indices, including empty seats.
    *EventWork_GetWorkPtr(work, 0x4015) = *saved & 7;
    *EventWork_GetWorkPtr(work, 0x4016) = (*saved >> 3) & 15;
    *EventWork_GetWorkPtr(work, 0x4017) = (*saved >> 7) & 15;
    *EventWork_GetWorkPtr(work, 0x4018) = (*saved >> 11) & 7;
    return (*saved >> 14) & 1;
}

static GameEventReturnCode sinnoh_register_team(GameEvent *event, u32 *state, void *data)
{
    GameData *game = GSYS_GetGameData(GameEvent_GetGameSystem(event));
    SaveControl *save = GameData_GetSaveControl(game);
    const u32 block = SAVE_EXTRA_ID_HALL_OF_FAME;
    (void)data;
    if (*state == 0) {
        u32 load = SaveControl_OpenExtraBlock(save, block, HEAPID_GAME_EVENT);
        HallOfFameSave *history = getAddressOfExtraSaveBlk(save, block, 0);
        if ((load != SAVE_LOAD_RESULT_NONE && load != SAVE_LOAD_RESULT_OK &&
             load != SAVE_LOAD_RESULT_OK_PARTIAL) || history == NULL ||
            history->next >= HALL_OF_FAME_TEAMS || history->count >= HALL_OF_FAME_MAX_COUNT) {
            freeIntermediateSaveExtraBlksAfterLoad(save, block);
            return GAMEEVENT_DONE;
        }
        RTCDate today;
        RTC_GetCachedDate(&today);
        HallOfFameSave_AddTeam(history, GameData_GetParty(game), &today, HEAPID_GAME_EVENT);
        GameData_StartSaveBlock(game, block);
        *state = 1;
        return GAMEEVENT_CONTINUE;
    }
    u32 result = GameData_UpdateSaveBlock(game, block);
    if (result != SAVE_RESULT_OK && result != SAVE_RESULT_NG) return GAMEEVENT_CONTINUE;
    freeIntermediateSaveExtraBlksAfterLoad(save, block);
    unwritten_save_set_story_action_result(result == SAVE_RESULT_OK);
    return GAMEEVENT_DONE;
}

/* Reforged script banks 119 and 148. Keep flavor order Spicy, Dry, Sweet, Bitter, Sour. */
static UnwrittenPoffin sinnoh_poffin_recipe(unsigned recipe)
{
    if (recipe == 10) return (UnwrittenPoffin){{60, 30, 30, 30, 30}, 40};
    UnwrittenPoffin result = {{0}, 20};
    for (unsigned i = 0; i < 4; ++i) {
        for (unsigned j = i + 1; j < 5; ++j) {
            if (!recipe--) {
                result.flavor[i] = result.flavor[j] = 32;
                return result;
            }
        }
    }
    return result;
}

static u16 remove_poffin(UnwrittenPoffinCase *box, unsigned index)
{
    --box->count;
    memmove(&box->entries[index], &box->entries[index + 1], (box->count - index) * sizeof(UnwrittenPoffin));
    memset(&box->entries[box->count], 0, sizeof(UnwrittenPoffin));
    return 1;
}

static u16 sinnoh_poffin_action(GameData *game, u16 action)
{
    UnwrittenPoffinCase *box = unwritten_poffin_case();
    if (action == 0x167) return box->count;
    if (action == 0x165 || action == 0x166) {
        bool first = !box->hall_visit;
        box->hall_visit = 1;
        if (box->hall_gift || (action == 0x165 && !first)) return 18;
        if (action == 0x165) return 12;
        if (box->count >= UNWRITTEN_POFFIN_CAPACITY) return first ? 20 : 19;
        box->entries[box->count++] = sinnoh_poffin_recipe(10);
        box->hall_gift = 1;
        return first ? 16 : 17;
    }
    if (action >= 0x170 && action <= 0x179) {
        if (box->count >= UNWRITTEN_POFFIN_CAPACITY) return 0;
        box->entries[box->count++] = sinnoh_poffin_recipe(action - 0x170);
        return 1;
    }
    bool discard = action >= 0x1D2;
    unsigned recipe = discard ? action - 0x1D2 : action >= 0x190 ? (action - 0x190) / 6 : action - 0x180;
    if (recipe > 10) return 0;
    UnwrittenPoffin food = sinnoh_poffin_recipe(recipe);
    unsigned index = 0;
    while (index < box->count && memcmp(&box->entries[index], &food, sizeof(food))) ++index;
    if (index == box->count) return 0;
    if (discard) return remove_poffin(box, index);
    if (action < 0x190) {
        u16 count = 1;
        for (++index; index < box->count; ++index)
            if (!memcmp(&box->entries[index], &food, sizeof(food))) ++count;
        return count;
    }
    PokemonParty *party = GameData_GetParty(game);
    int member = (action - 0x190) % 6;
    if (!party || member >= PokemonParty_GetPkmCount(party)) return 0;
    PartyPkm *mon = PokemonParty_GetPkm(party, member);
    if (PokemonParty_GetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL)) return 2;
    u32 sheen = PokemonParty_GetParam(mon, PKM_PARAM_CONTEST_SHEEN, NULL);
    if (sheen >= 255) return 3;
    u32 nature = PokemonParty_GetParam(mon, PKM_PARAM_NATURE, NULL);
    static const u8 flavors[5] = {0, 4, 2, 1, 3};
    unsigned likes = flavors[nature / 5 % 5], dislikes = flavors[nature % 5];
    for (unsigned i = 0; i < 5; ++i) {
        unsigned gain = food.flavor[i];
        if (likes != dislikes && (i == likes || i == dislikes))
            gain = gain * (i == likes ? 11 : 9) / 10;
        unsigned value = PokemonParty_GetParam(mon, PKM_PARAM_CONTEST_COOL + i, NULL) + gain;
        PokemonParty_SetParam(mon, PKM_PARAM_CONTEST_COOL + i, value > 255 ? 255 : value);
    }
    sheen += food.smoothness;
    PokemonParty_SetParam(mon, PKM_PARAM_CONTEST_SHEEN, sheen > 255 ? 255 : sheen);
    u32 friendship = PokemonParty_GetParam(mon, PKM_PARAM_HAPPINESS, NULL);
    if (friendship < 255) PokemonParty_SetParam(mon, PKM_PARAM_HAPPINESS, friendship + 1);
    return remove_poffin(box, index);
}

enum {
    SYNDICATE_MEMBER = 0x2000,
    SPA_TODAY = 0x4000,
    JULIA_TODAY = 0x8000,
    SINNOH_RIBBON = PKM_PARAM_RIBBON_CHAMPION_SINNOH,
};

static u16 sinnoh_ribbons(GameData *game, u16 action)
{
    PokemonParty *party = GameData_GetParty(game);
    unsigned count = party ? PokemonParty_GetPkmCount(party) : 0;
    u16 *receipts = bb2_event_work_get_work_ptr(0x50B2);
    unsigned zone = PlayerState_GetZoneID(GameData_GetPlayerState(game)) - UNWRITTEN_SINNOH_ZONE_BASE;
    PartyPkm *lead = NULL;
    if (!receipts || count > 6) return 0;
    for (unsigned i = 0; i < count; i++) {
        PartyPkm *mon = PokemonParty_GetPkm(party, i);
        if (PokemonParty_GetParam(mon, PKM_PARAM_IS_EGG, NULL)) continue;
        if (action == 0x221) return i;
        if (!lead) lead = mon;
        if (action == 0x220 && zone == 187)
            PokemonParty_SetParam(mon, SINNOH_RIBBON, 1);
    }
    if (action == 0x221) return 6;
    if (action == 0x222 && zone == 375 && lead) {
        u32 h = PokemonParty_GetParam(lead, PKM_PARAM_HAPPINESS, NULL);
        return h < 70 ? 0 : h < 150 ? 1 : h < 200 ? 2 : h < 255 ? 3 : 4;
    }
    if (action == 0x223 && zone == 462)
        return !(*receipts & SYNDICATE_MEMBER) || (*receipts & SPA_TODAY) ? 9 : 4 + GFL_RandomLCAlt(4);
    if (action == 0x223 && zone == 158) return (*receipts & JULIA_TODAY) != 0;
    if (zone == 461 && action == 0x217) {
        if (*receipts & SYNDICATE_MEMBER) return 2;
        // Count each ribbon type once across the entire party.
        unsigned total = 0;
        for (unsigned r = 0; r < RIBBON_COUNT; r++) {
            for (unsigned i = 0; i < count; i++) {
                PartyPkm *mon = PokemonParty_GetPkm(party, i);
                if (PokemonParty_GetParam(mon, PKM_PARAM_IS_EGG, NULL) ||
                    !PokemonParty_GetParam(mon, Ribbon_GetData(r, RIBBON_DATA_PARAM), NULL)) continue;
                if (++total == 10) {
                    *receipts |= SYNDICATE_MEMBER;
                    return 1;
                }
                break;
            }
        }
        return 0;
    }
    if (!lead) return 0;
    if (zone == 461 && (*receipts & SYNDICATE_MEMBER)) {
        unsigned tier = 0;
        for (unsigned i = 0; i < 3; i++)
            if (PokemonParty_GetParam(lead, SINNOH_RIBBON + 14 + i, NULL)) tier = i + 1;
        if (action == 0x218) return tier + 1;
        if (tier == 3 || action != 0x219 + tier) return 0;
        static const u32 price[] = {10000, 100000, 999999};
        TrainerGameInfoSave *info = getTrainerCardDataBlkAddress(game);
        if (!info || getCash(info) < price[tier]) return 0;
        PokemonParty_SetParam(lead, SINNOH_RIBBON + 14 + tier, 1);
        subCashFromTotal(info, price[tier]);
        return 1;
    }
    if (zone == 462 && (*receipts & SYNDICATE_MEMBER) && action == 0x21C) {
        if (*receipts & SPA_TODAY) return 9;
        unsigned roll = GFL_RandomLCAlt(100);
        unsigned gain = roll < 5 ? 30 : roll < 30 ? 10 : 5;
        unsigned value = PokemonParty_GetParam(lead, PKM_PARAM_HAPPINESS, NULL) + gain;
        PokemonParty_SetParam(lead, PKM_PARAM_HAPPINESS, value > 255 ? 255 : value);
        *receipts |= SPA_TODAY;
        return gain == 30 ? 8 : gain == 10 ? 10 : 11;
    }
    unsigned param;
    if (zone == 157 && action == 0x21D) {
        unsigned ev = 0;
        for (unsigned i = 0; i < 6; i++) ev += PokemonParty_GetParam(lead, PKM_PARAM_EV_HP + i, NULL);
        if (ev < 510) return 0;
        param = PKM_PARAM_RIBBON_G3_COOL + 24;
    } else if (zone == 375 && action == 0x21E) {
        if (PokemonParty_GetParam(lead, PKM_PARAM_HAPPINESS, NULL) < 255) return 0;
        param = SINNOH_RIBBON + 17;
    } else if (zone == 158 && action == 0x21F) {
        if (*receipts & JULIA_TODAY) return 3;
        param = SINNOH_RIBBON + 7 + (getCurrentDayOfWeek(game) + 6) % 7;
        if (PokemonParty_GetParam(lead, param, NULL)) return 2;
        *receipts |= JULIA_TODAY;
    } else return 0;
    if (PokemonParty_GetParam(lead, param, NULL)) return 2;
    PokemonParty_SetParam(lead, param, 1);
    return 1;
}

/* The Institute copies the entrants in selection order. Award the originals,
 * including when the player chose a different lead or left slots on the bench. */
static void sinnoh_tower_ribbon(GameData *game, TrialHouseWork *work, u32 ribbon)
{
    PokemonParty *party = GameData_GetParty(game);
    unsigned count = PokemonParty_GetPkmCount(party);
    for (unsigned i = 0; i < PokemonParty_GetPkmCount(work->party); i++) {
        PartyPkm *entrant = PokemonParty_GetPkm(work->party, i);
        u32 species = PokemonParty_GetParam(entrant, PKM_PARAM_SPECIES, NULL);
        u32 pid = PokemonParty_GetParam(entrant, PKM_PARAM_PID, NULL);
        u32 owner = PokemonParty_GetParam(entrant, PKM_PARAM_ID, NULL);
        for (unsigned j = 0; j < count; j++) {
            PartyPkm *mon = PokemonParty_GetPkm(party, j);
            if (PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL) != species ||
                PokemonParty_GetParam(mon, PKM_PARAM_PID, NULL) != pid ||
                PokemonParty_GetParam(mon, PKM_PARAM_ID, NULL) != owner ||
                PokemonParty_GetParam(mon, PKM_PARAM_IS_EGG, NULL)) continue;
            PokemonParty_SetParam(mon, ribbon, 1);
            break;
        }
    }
}

static u16 towerOpponents[7];
static unsigned towerNext;

static bool frontier_party(GameData *game, TrialHouseWork *work, UnwrittenFrontierRest *r, bool restore)
{
    PokemonParty *party = GameData_GetParty(game);
    unsigned total = PokemonParty_GetPkmCount(party);
    unsigned count = r->facility == REST_HALL ? 1 + r->mode : r->facility == REST_TOWER ? 3 + r->mode : 3;
    if (!restore && (unsigned)PokemonParty_GetPkmCount(work->party) != count) return false;
    unsigned used = 0;
    u16 signature = 0;
    for (unsigned i = 0; i < count; i++) {
        PartyPkm *copy = restore ? NULL : PokemonParty_GetPkm(work->party, i);
        if (copy) {
            r->pid[i] = PokemonParty_GetParam(copy, PKM_PARAM_PID, NULL);
            r->ot[i] = PokemonParty_GetParam(copy, PKM_PARAM_ID, NULL);
        }
        unsigned j;
        for (j = 0; j < total; j++) {
            if ((used & (1u << j)) || (restore && r->slots[i] != j)) continue;
            PartyPkm *mon = PokemonParty_GetPkm(party, j);
            if (PokemonParty_GetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL) ||
                PokemonParty_GetParam(mon, PKM_PARAM_PID, NULL) != r->pid[i] ||
                PokemonParty_GetParam(mon, PKM_PARAM_ID, NULL) != r->ot[i] ||
                (copy && PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL) !=
                         PokemonParty_GetParam(copy, PKM_PARAM_SPECIES, NULL))) continue;
            static const u8 fields[] = {PKM_PARAM_SPECIES, PKM_PARAM_FORM, PKM_PARAM_ITEM, PKM_PARAM_ABILITY,
                                        PKM_PARAM_MOVE1, PKM_PARAM_MOVE2, PKM_PARAM_MOVE3, PKM_PARAM_MOVE4};
            for (unsigned k = 0; k < sizeof(fields); k++)
                signature = signature * 31 + PokemonParty_GetParam(mon, fields[k], NULL);
            if (restore) {
                if (r->levels[i] != PokemonParty_GetLevel(mon)) return false;
                PokemonParty_AddPkm(work->party, mon);
            } else {
                r->slots[i] = j;
                r->levels[i] = PokemonParty_GetLevel(mon);
            }
            used |= 1u << j;
            break;
        }
        if (j == total) return false;
    }
    if (!restore) r->party_signature = signature;
    return signature == r->party_signature;
}

static bool frontier_capture(GameData *game, TrialHouseWork *work, UnwrittenFrontierRest *r)
{
    switch (r->facility) {
    case REST_TOWER:
        if (!towerNext || towerNext >= 7 || work->battleType > 1) return false;
        r->round = towerNext;
        r->mode = work->battleType;
        memcpy(r->trainers, towerOpponents, sizeof(towerOpponents));
        break;
    case REST_FACTORY: return unwritten_factory_suspend(work, r);
    case REST_HALL: if (!unwritten_hall_suspend(work, r)) return false; break;
    case REST_CASTLE: if (!unwritten_castle_suspend(work, r)) return false; break;
    case REST_ARCADE: if (!unwritten_arcade_suspend(work, r)) return false; break;
    default: return false;
    }
    return frontier_party(game, work, r, false);
}

static bool frontier_resume(GameData *game, TrialHouseWork *work, UnwrittenFrontierRest *r)
{
    TrialHouse_SetBattleMode(work, r->mode & 1);
    if (r->facility == REST_FACTORY) {
        work->capacity = 3;
        return unwritten_factory_resume(work, r);
    }
    if (!frontier_party(game, work, r, true)) return false;
    switch (r->facility) {
    case REST_TOWER:
        if (!r->round || r->round >= 7) return false;
        for (unsigned i = 0; i < 7; i++)
            if (r->trainers[i] >= 300 && !(i == 6 && !r->mode &&
                (r->trainers[i] == 305 || r->trainers[i] == 306))) return false;
        towerNext = r->round;
        memcpy(towerOpponents, r->trainers, sizeof(towerOpponents));
        return true;
    case REST_HALL: return unwritten_hall_resume(work, r);
    case REST_CASTLE: return unwritten_castle_resume(work, r);
    case REST_ARCADE: return unwritten_arcade_resume(work, r);
    default: return false;
    }
}

static u16 frontier_rest_action(GameData *game, unsigned zone, u16 action)
{
    static UnwrittenFrontierRest backup;
    unsigned facility = zone == 326 ? REST_TOWER : zone >= 562 && zone <= 565 ? zone - 560 : 0;
    if (!facility) return 0;
    const UnwrittenFrontierRest *saved = unwritten_frontier_rest();
    if (action == 0x2D2) {
        backup.facility = 0;
        return saved ? saved->facility : 0;
    }
    TrialHouseWork *work = *GetTrialHouseWorkPPtr(game);
    if (action == 0x2D3 && work && !saved) {
        UnwrittenFrontierRest r = {.facility = facility};
        if (!frontier_capture(game, work, &r)) return 0;
        unwritten_frontier_store(&r);
        return 1;
    }
    // A failed native save must leave the previous checkpoint usable.
    if (action == 0x2D6 && work && !saved && backup.facility == facility) {
        unwritten_frontier_store(&backup);
        backup.facility = 0;
        return 1;
    }
    if (!saved || saved->facility != facility || saved->mode >= (facility == REST_FACTORY ? 4 : 2)) return 0;
    if (action == 0x2D4 && work) {
        backup = *saved;
        if (!frontier_resume(game, work, &backup)) return 0;
        unwritten_frontier_mark_resumed();
    } else if (action == 0x2D7) {
        unwritten_frontier_retire();
    } else if (action == 0x2D5 && work) {
        unwritten_frontier_store(NULL);
    } else return 0;
    return 1;
}

static u16 sinnoh_tower(GameData *game, u16 action)
{
    static const u8 awards[] = {3, 3, 4, 4, 5, 5, 7};
    UnwrittenTowerRecords records = unwritten_tower_records();
    if (action == 0x224 || action == 0x225) return records.rooms[action - 0x224] * 7;
    if (action == 0x226 || action == 0x227) return records.best[action - 0x226];
    TrialHouseWork *work = *GetTrialHouseWorkPPtr(game);
    if (!work || work->battleType > 1 || work->capacity != 3 + work->battleType) return 0;
    unsigned mode = work->battleType;
    unsigned room = records.rooms[mode];
    unsigned tier = room < 7 ? room : 7;
    if (action == 0x213) {
        u16 ranges[16][2];
        if (GFL_ArcSystemGetDataLength(211, 2608) != sizeof(ranges)) return 0;
        GFL_ArcSystemRead(ranges, 211, 2608);
        for (unsigned i = 0; i < 7; i++) {
            const u16 *range = ranges[tier + (i == 6 ? 8 : 0)];
            if (range[1] >= 300 || range[1] < range[0] + 6) return 0;
            unsigned id = range[0] + GFL_RandomLCAlt(range[1] - range[0] + 1);
            for (unsigned j = 0; j < i; ) {
                if (towerOpponents[j++] != id) continue;
                id = id == range[1] ? range[0] : id + 1;
                j = 0;
            }
            towerOpponents[i] = id;
        }
        if (!mode && (room == 2 || room == 6)) towerOpponents[6] = room == 2 ? 305 : 306;
        towerNext = 0;
        return room * 7;
    }
    if (action == 0x214 && towerNext < 7) {
        unsigned id = towerOpponents[towerNext];
        u16 *pool = BattleInst_MakeRomTrainer(&work->trainer, 212, 329 + id, 15, work->heapId);
        BattleInst_MakeRomTeam(pool, id, work->trainer.pokemon, work->capacity, 211, NULL, NULL, NULL,
                               NULL, BattleSubwayScript_GetMonIv(id), work->heapId);
        GFL_HeapFree(pool);
        work->stats[7] = 0;
        return towerNext + 1;
    }
    if (action == 0x216 || (action == 0x215 && towerNext < 7 && !work->stats[7])) {
        records.rooms[mode] = 0;
        unwritten_tower_store(&records);
        towerNext = 7;
        return 0;
    }
    if (action != 0x215 || towerNext >= 7) return 0;
    work->stats[7] = 0;
    ++towerNext;
    unsigned wins = room * 7 + towerNext;
    if (wins > records.best[mode]) {
        records.best[mode] = wins > 9999 ? 9999 : wins;
        unwritten_tower_store(&records);
    }
    // Fifty falls one battle into set eight. Retiring afterwards keeps the ribbon.
    if (room >= 7 && towerNext == 1) {
        sinnoh_tower_ribbon(game, work, SINNOH_RIBBON + (mode ? 3 : 2));
        return room == 7 ? 50 : 1;
    }
    if (towerNext < 7) return 1;
    if (room < 9999 / 7) records.rooms[mode]++;
    unwritten_tower_store(&records);
    u16 bp = towerOpponents[6] >= 305 ? 20 : awards[tier < 6 ? tier : 6];
    BSubwayScoreData_AddBattlePoints(GameData_GetBSubwayScoreData(game), bp);
    if (towerOpponents[6] >= 305) {
        sinnoh_tower_ribbon(game, work, SINNOH_RIBBON + (room == 2 ? 1 : 2));
        return room == 2 ? 21 : 49;
    }
    return bp;
}

// The Gen 5 bicycle has no gear selector. Measure uninterrupted northward
// travel before the bank, allowing a short pause for the tile event itself.
static struct {
    s32 x, z, distance;
    u32 last;
    u16 zone;
} mud;

void unwritten_mud_tick(Field *field)
{
    u16 zone = Field_GetPlayerStateZoneID(field);
    switch (zone - UNWRITTEN_SINNOH_ZONE_BASE) {
    case 285: case 353: case 356: case 362: case 406: break;
    default: mud.distance = 0; return;
    }
    FieldPlayer *player = Field_GetPlayer(field);
    if (!player) return;
    VecFx32 pos;
    FieldPlayer_GetWPosition(player, &pos);
    u32 now = OS_GetVBlankCount();
    s32 dz = mud.z - pos.z;
    if (mud.zone != zone || mud.x != pos.x || dz < 0 || dz > 16 * FX32_ONE || now - mud.last > 6)
        mud.distance = 0;
    else if (dz && mud.distance < 48 * FX32_ONE)
        mud.distance += dz;
    if (dz || mud.x != pos.x || mud.zone != zone) mud.last = now;
    mud.x = pos.x;
    mud.z = pos.z;
    mud.zone = zone;
}

u16 unwritten_story_execute_action_ex(GameSystem *gsys, u16 action, bool *out_chained_event)
{
    if (out_chained_event != NULL) {
        *out_chained_event = false;
    }
    GameData *gameData = (gsys != NULL) ? GSYS_GetGameData(gsys) : NULL;
    if (gameData && action == 0x2DB &&
        PlayerState_GetZoneID(GameData_GetPlayerState(gameData)) == 1242)
        return unwritten_sinjoh_lunge(GSYS_GetField(gsys));
    if (action == 0x2D9 && gameData) return sinnoh_reunite(gameData);
    if (action == 0x2DA && gameData) return unwritten_sinnoh_pc_locked(gameData);
    if (action == 0x2D8 && gameData && unwritten_in_sinnoh(gameData))
        return mud.distance >= 24 * FX32_ONE;
    if (gameData && action >= 0x580 && action < 0x600 && unwritten_in_sinnoh(gameData))
        return unwritten_sinnoh_npc_action(gameData, action);
    if (gameData && action >= 0x400 && action < 0x580 && unwritten_in_sinnoh(gameData)) {
        return action < 0x4C0 ? unwritten_sinnoh_npc_get(action - 0x400) : unwritten_sinnoh_npc_set(action - 0x4C0);
    }
    if (gameData && action >= 0x230 && action <= 0x3FF) {
        unsigned zone = PlayerState_GetZoneID(GameData_GetPlayerState(gameData));
        if (action >= 0x2D2 && action <= 0x2D7)
            return frontier_rest_action(gameData, zone - UNWRITTEN_SINNOH_ZONE_BASE, action);
        if (zone == UNWRITTEN_SINNOH_ZONE_BASE + 562 && action <= 0x278)
            return unwritten_factory_action(gsys, action, out_chained_event);
        if (zone == UNWRITTEN_SINNOH_ZONE_BASE + 563 && action >= 0x280 && action <= 0x2C0)
            return unwritten_hall_action(gsys, action, out_chained_event);
        if (action == 0x2D1 && (zone == UNWRITTEN_SINNOH_ZONE_BASE + 346 || zone == UNWRITTEN_SINNOH_ZONE_BASE + 354 ||
                                zone == UNWRITTEN_SINNOH_ZONE_BASE + 373 || zone == UNWRITTEN_SINNOH_ZONE_BASE + 288))
            return unwritten_habitat_sinnoh_reward(gameData);
        if (zone == UNWRITTEN_SINNOH_ZONE_BASE + 564 && action >= 0x300 && action <= 0x37F)
            return unwritten_castle_action(gsys, action, out_chained_event);
        if (zone == UNWRITTEN_SINNOH_ZONE_BASE + 565 && action >= 0x380)
            return unwritten_arcade_action(gsys, action, out_chained_event);
    }
    if (action >= 0x217 && action <= 0x223 && gameData && unwritten_in_sinnoh(gameData))
        return sinnoh_ribbons(gameData, action);
    if (((action >= 0x213 && action <= 0x216) || (action >= 0x224 && action <= 0x227)) && gameData &&
        PlayerState_GetZoneID(GameData_GetPlayerState(gameData)) == UNWRITTEN_SINNOH_ZONE_BASE + 326)
        return sinnoh_tower(gameData, action);
    if (action == 0x212 && gameData &&
        PlayerState_GetZoneID(GameData_GetPlayerState(gameData)) == UNWRITTEN_SINNOH_ZONE_BASE + 560) {
        return BSubwayScoreData_GetBattlePoints(GameData_GetBSubwayScoreData(gameData));
    }
    if (action >= 0x20C && action < 0x212 && gameData &&
        PlayerState_GetZoneID(GameData_GetPlayerState(gameData)) == UNWRITTEN_AMITY_ZONE) {
        PokemonParty *party = GameData_GetParty(gameData);
        u32 slot = action - 0x20C;
        if (!party || slot >= PokemonParty_GetPkmCount(party)) return 0;
        PartyPkm *mon = PokemonParty_GetPkm(party, slot);
        if (!mon || PokemonParty_GetParam(mon, PKM_PARAM_IS_EGG, NULL)) return 0;
        u16 species = PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL);
        if (bb2_follower_get_sprite_index(species, 0) < 0) return 0;
        // Include all three Unwritten starter families in the park's original roster.
        return (species >= 387 && species <= 395) || species == 977 || species == 978 || species == 975 ||
               (species >= 910 && species <= 912) || species == 25 || species == 35 ||
               species == 39 || species == 54 || species == 255 || species == 285 ||
               species == 300 || species == 417 || species == 425 || species == 427 || species == 440;
    }
    if ((action == 0x20A || action == 0x20B) && gameData && unwritten_in_sinnoh(gameData)) {
        u32 seed = unwritten_sinnoh_daily_seed(getIDAsUInt(GetGameDataPlayerInfo(gameData)),
                                          RTC_ConvertSecondsCached() / 86400);
        // Amity Square reruns its map initializer on every trip through a ruin.
        return action == 0x20A ? (seed >> 8) % 4 : (seed >> 16) % 16;
    }
    if (action == 0x209 && gameData && unwritten_in_sinnoh(gameData)) {
        sinnoh_villa_roll(GameData_GetEventWork(gameData));
        return 1;
    }
    if (action == 0x208 && gameData) {
        return RecordGet(GameData_GetRecords(gameData), 0) >= 300000;
    }
    // Villa prices exceed a field work's range. The script sends hundreds.
    if (action > 0x2000 && action <= 0x2000 + 2200 && gameData &&
        PlayerState_GetZoneID(GameData_GetPlayerState(gameData)) == UNWRITTEN_SINNOH_ZONE_BASE + 464) {
        TrainerGameInfoSave *info = getTrainerCardDataBlkAddress(gameData);
        u32 price = (action - 0x2000u) * 100u;
        if (!info || getCash(info) < price) return 0;
        subCashFromTotal(info, price);
        return 1;
    }
    if (action == 0x1E5 && gameData && unwritten_in_sinnoh(gameData)) {
        EventWork *work = GameData_GetEventWork(gameData);
        u16 *first = EventWork_GetWorkPtr(work, UNWRITTEN_RESTAURANT_FIRST);
        u16 *last = EventWork_GetWorkPtr(work, UNWRITTEN_RESTAURANT_LAST);
        if (!first || !last || *first || *last) return 0;
        /* Five of nine tables. Each uses two dialogue bits (0 = empty)
         * and a win bit shared by both diners until the daily reset. */
        unsigned remaining = 5;
        for (unsigned i = 0; remaining && i < 9; ++i) {
            if (GFL_RandomLCAlt(9 - i) >= remaining) continue;
            u16 *seats = i < 5 ? first : last;
            *seats |= (1u + GFL_RandomLCAlt(3)) << (3 * (i % 5));
            --remaining;
        }
        return 0;
    }
    if (action == 0x1E4 && gameData && unwritten_in_sinnoh(gameData)) {
        /* Pick uniformly from local species the player has seen. */
        u32 bytes = GFL_ArcSystemGetDataLength(ARCID_POKEDEX_HABITAT, UNWRITTEN_SINNOH_NEWS_FILE);
        u16 candidates[256];
        if (!bytes || bytes > sizeof(candidates) || bytes % 2) return 0;
        GFL_ArcSystemRead(candidates, ARCID_POKEDEX_HABITAT, UNWRITTEN_SINNOH_NEWS_FILE);
        PokemonDexSave *dex = GameData_GetPokedex(gameData);
        unsigned count = 0;
        for (unsigned i = 0; i < bytes / sizeof(u16); i++) {
            if (PokemonDex_IsSeen(dex, candidates[i])) candidates[count++] = candidates[i];
        }
        if (count) return candidates[GFL_RandomLCAlt(count)];
        PokemonParty *party = GameData_GetParty(gameData);
        for (unsigned i = 0; i < (unsigned)PokemonParty_GetPkmCount(party); i++) {
            PartyPkm *mon = PokemonParty_GetPkm(party, i);
            if (!PokemonParty_GetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL))
                return PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL);
        }
        return 0;
    }
    if (action == 0x1E3 && gameData && unwritten_in_sinnoh(gameData)) {
        u16 *session = bb2_event_work_get_work_ptr(UNWRITTEN_MARSH_SESSION);
        if (!session) return 0;
        if (UNWRITTEN_MARSH_ACTIVE(*session)) return 2;
        int tray = 0, slot = 0;
        if (PokemonParty_GetPkmCount(GameData_GetParty(gameData)) >= 6 &&
            !BoxSaveAccessor_GetNextFreeBoxSlot(GameData_GetBoxSaveAccessor(gameData), &tray, &slot)) return 0;
        *session = 0x8000u | (500u << 5) | 30u;
        return 1;
    }
    if (action >= 0x1DD && action <= 0x1E2 && gameData && unwritten_in_sinnoh(gameData))
        return unwritten_sinnoh_marsh_visitor(gameData, UNWRITTEN_SINNOH_MARSH_FIRST + action - 0x1DD);
    if (action >= 0x165 && action <= 0x1DC && gameData && unwritten_in_sinnoh(gameData))
        return sinnoh_poffin_action(gameData, action);
    if (action >= 0x162 && action <= 0x164 && gameData && unwritten_in_sinnoh(gameData)) {
        static const u8 natures[] = {12, 14, 24};
        PokemonParty *party = GameData_GetParty(gameData);
        int count = party ? PokemonParty_GetPkmCount(party) : 0;
        for (int i = 0; i < count; i++) {
            PartyPkm *mon = PokemonParty_GetPkm(party, i);
            if (!PokemonParty_GetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL) &&
                PokemonParty_GetParam(mon, PKM_PARAM_NATURE, NULL) == natures[action - 0x162])
                return PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL);
        }
        return 0;
    }
    if (action == 0x161 && gameData && unwritten_in_sinnoh(gameData)) {
        PokemonParty *party = GameData_GetParty(gameData);
        int count = party ? PokemonParty_GetPkmCount(party) : 0;
        u16 seen = 0;
        for (int i = 0; i < count; i++) {
            PartyPkm *mon = PokemonParty_GetPkm(party, i);
            if (PokemonParty_GetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL) ||
                PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL) != 415) continue;
            u32 sex = PokemonParty_GetParam(mon, PKM_PARAM_SEX, NULL);
            if (sex < 2) seen |= 1u << sex;
        }
        return seen;
    }
    if (action == 0x160 && gameData) {
        return unwritten_sinnoh_fog_cleared(gameData, PlayerState_GetZoneID(GameData_GetPlayerState(gameData)));
    }
    if (action == 0x15F && gameData && unwritten_in_sinnoh(gameData)) {
        return sinnoh_battleground(GameData_GetEventWork(gameData));
    }
    if (action == 0x15E && gameData && unwritten_in_sinnoh(gameData)) {
        SaveControl *save = GameData_GetSaveControl(gameData);
        const u32 block = SAVE_EXTRA_ID_HALL_OF_FAME;
        u32 load = SaveControl_OpenExtraBlock(save, block, HEAPID_GAME_EVENT);
        HallOfFameSave *history = getAddressOfExtraSaveBlk(save, block, 0);
        u16 count = 0;
        if ((load == SAVE_LOAD_RESULT_OK || load == SAVE_LOAD_RESULT_OK_PARTIAL) && history &&
            history->count <= HALL_OF_FAME_MAX_COUNT && history->next < HALL_OF_FAME_TEAMS) {
            count = (u16)history->count;
        }
        freeIntermediateSaveExtraBlksAfterLoad(save, block);
        return count;
    }
    if (action == 0x15D) {
        if (!gameData || !out_chained_event ||
            PlayerState_GetZoneID(GameData_GetPlayerState(gameData)) != SINNOH_LEAGUE_LOBBY ||
            SaveControl_IsNewGameOverSave(GameData_GetSaveControl(gameData))) return 0;
        u16 *progress = EventWork_GetWorkPtr(GameData_GetEventWork(gameData), UNWRITTEN_SINNOH_STORY_WORK);
        if (!progress || *progress < UNWRITTEN_SINNOH_CHAMPION_STAGE) return 0;
        GameEvent *now = GSYS_GetNowEvent(gsys);
        if (!now) return 0;
        GameEvent *record = GameEvent_Create(gsys, NULL, sinnoh_register_team, 0);
        if (!record) return 0;
        GameEvent_ChainNext(now, record);
        *out_chained_event = true;
        return 0;
    }
    if (action >= 0x157 && action < 0x157 + PARTY_SIZE) return sinnoh_center_deposit(gameData, action - 0x157);
    if (action == 0x156) {
        u8 tray[PARTY_SIZE], slot[PARTY_SIZE];
        return sinnoh_party_slots(gameData, tray, slot);
    }
    if (action == 0x155) return unwritten_sinnoh_outbreak(gameData);
    if (action >= 0x100 && action < 0x155) return honey_action(gameData, action);
    PokemonDexSave *dex = (gameData != NULL) ? GameData_GetPokedex(gameData) : NULL;
    if (action == UNWRITTEN_STORY_ACT_TRUE_ENDING) {
        u8 ending = unwritten_ending_for_answer(unwritten_save_get_ideology_choice());
        if (unwritten_save_get_campaign_stage() != UNWRITTEN_STAGE_RETURN1_CLEARED ||
            !gameData || !ending || !unwritten_is_bw1_era() ||
            !unwritten_finish_collection(gameData, ending)) {
            unwritten_save_set_story_action_result(0u);
            return 0u;
        }
    }
    uint16_t warp_zone = 0u;
    uint16_t res = unwritten_story_execute_action_core(
        action, dex, (dex != NULL) ? (uint32_t)sizeof(*dex) : 0u, &warp_zone);
    if (res == 0u) {
        return 0u;
    }

    switch (action) {
    case UNWRITTEN_STORY_ACT_ACT3_FOOTING:
        if (gameData != NULL) {
            EventWork *ew = GameData_GetEventWork(gameData);
            if (ew != NULL) {
                EventWork_FlagSet(ew, EVENT_FLAG_FIELD_MENU_HAS_POKEMON);
                EventWork_FlagSet(ew, EVENT_FLAG_FIELD_MENU_HAS_POKEDEX);
                EventWork_FlagSet(ew, 0x0329u); /* Unlock Castelia Skyarrow Bridge gate for Eastern Unova prologue */
            }
        }
        NitroPort_Log("[unwritten] Story Action 1: Act III footing flags confirmed\n");
        break;

    case UNWRITTEN_STORY_ACT_ESCAPE_BEGIN:
    case UNWRITTEN_STORY_ACT_ESCAPE_JOIN: {
        const bool begin = action == UNWRITTEN_STORY_ACT_ESCAPE_BEGIN;
        Field *field = (gsys != NULL) ? GSYS_GetField(gsys) : NULL;
        bool unreadable = false;
        if (field == NULL ||
            !(begin ? unwritten_reunion_begin_escape(gameData) : unwritten_reunion_join(gameData, &unreadable))) {
            if (unreadable) {
                EventWork_FlagSet(GameData_GetEventWork(gameData), UNWRITTEN_FLAG_JOIN_UNREADABLE);
            }
            unwritten_save_set_story_action_result(0u);
            return 0u;
        }
        /* The map change rebuilds the player as the other Trainer. */
        VecFx32 pos;
        pos.x = (begin ? UNWRITTEN_ESCAPE_START_X : UNWRITTEN_JOIN_X) * FX32_ONE * 16 + 8 * FX32_ONE;
        pos.y = 0;
        pos.z = (begin ? UNWRITTEN_ESCAPE_START_Z : UNWRITTEN_JOIN_Z) * FX32_ONE * 16 + 8 * FX32_ONE;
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

    case UNWRITTEN_STORY_ACT_RETURN1_GIANT_CHASM:
        if (gsys != NULL && gameData != NULL && warp_zone != 0u) {
            /* Only Rosa stood inside Giant Chasm; ensure control is on Rosa for Return #1. */
            unwritten_ensure_playing_character_for_warp(gsys, false);
            prepare_chasm_battle(GameData_GetEventWork(gameData));
            GameEvent *ev = NULL;
            Field *field = GSYS_GetField(gsys);
            if (field != NULL) {
                VecFx32 pos = {(UNWRITTEN_RETURN1_X << 16) + 0x8000, 0, (UNWRITTEN_RETURN1_Z << 16) + 0x8000};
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
            NitroPort_Log("[unwritten] Story Action 3: Constrained Celebi warp -> Giant Chasm (z=%u)\n",
                          (unsigned)warp_zone);
        }
        break;

    case UNWRITTEN_STORY_ACT_RETURN2_ACCUMULA:
        if (gsys != NULL && warp_zone != 0u) {
            Field *field = GSYS_GetField(gsys);
            GameEvent *ev = NULL;
            if (field != NULL) {
                /* Only Hilbert stood in Accumula Plaza; ensure control is on Hilbert for Return #2. */
                unwritten_ensure_playing_character_for_warp(gsys, true);
                /* Drop Return #2 right back into Act I's exact S1-02 Accumula Plaza frame:
                 * Hilbert at (786, 658) facing UP, Cheren (uid=10, flag=0x0210) at (785, 658) UP,
                 * and N (uid=11, flag=0x020C) positioned at (786, 657) DOWN by pre-fade init. */
                unwritten_travel_to_era(gsys, warp_zone);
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
            NitroPort_Log("[unwritten] Story Action 4: Constrained Celebi warp -> BW1 Accumula Plaza (z=%u)\n",
                          (unsigned)warp_zone);
        }
        break;

    case UNWRITTEN_STORY_ACT_TRUE_ENDING:
        if (gsys != NULL && gameData != NULL) {
            /* Queue top-level final_save via unwritten_campaign_check_final_save() so EventScript
             * finishes cleanly first, fades once to black, and then runs
             * unwritten_prepare_true_ending_continue_spawn() once on black before saving & Title Screen. */
            unwritten_campaign_request_final_save();
        }
        NitroPort_Log("[unwritten] Story Action 5: Return #2 True Ending -> queuing fade-to-black save & Title Screen\n");
        break;

    case UNWRITTEN_STORY_ACT_GAG_ENDING:
        unwritten_campaign_request_gag_ending();
        break;

    case UNWRITTEN_STORY_ACT_STEP_ASHORE:
        if (gameData != NULL) {
            SetPlayerSpecialState(GameData_GetPlayerState(gameData), FIELD_PLAYER_EXSTATE_NONE);
        }
        break;

    case UNWRITTEN_STORY_ACT_WALK_THROUGH: {
        GameEvent *ev = (gsys != NULL) ? unwritten_walk_through_event(gsys) : NULL;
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

    case UNWRITTEN_STORY_ACT_CHASM_DRAGON_SURGE:
        if (gsys != NULL) {
            GameEvent *ev = unwritten_fracture_ui_create_dragon_surge_event(gsys);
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
            NitroPort_Log("[unwritten] Story Action 7: Giant Chasm route-aware dragon roar & surge\n");
        }
        break;

    case UNWRITTEN_STORY_ACT_CHASM_CELEBI_LEAF:
        unwritten_fracture_ui_start_celebi_leaf(gsys);
        NitroPort_Log("[unwritten] Story Action 8: Giant Chasm drifting emerald Celebi leaf started\n");
        break;

    default:
        break;
    }
    return res;
}

u16 unwritten_story_execute_action(GameSystem *gsys, u16 action)
{
    return unwritten_story_execute_action_ex(gsys, action, NULL);
}

#endif /* !BB2_HOST_TEST */
