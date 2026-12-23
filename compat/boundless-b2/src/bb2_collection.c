#include "bb2_collection.h"
#include "bb2_battle.h"
#include "bb2_battle_ext.h"
#include "bb2_compat.h"
#include "bb2_ext_save.h"
#include "bb2_nuzlocke.h"
#include "bb2_overworld.h"
#include "bb2_pml.h"

#include "types.h"
#include "battle/battle_main.h"
#include "constants/arc.h"
#include "constants/items.h"
#include "field/effect/effect.h"
#include "field/encounter/encounter.h"
#include "field/map/map.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/gfl_random.h"
#include "pml/pml_pokemon_party.h"
#include "system/battle/battle_setup.h"
#include "system/game/game_config.h"
#include "system/game/game_data.h"
#include "system/game/game_system.h"
#include "system/player/player_my_status.h"
#include "system/save_data/save_data_bag.h"
#include "system/save_data/save_data_high_link.h"
#include "system/save_data/save_data_save_control.h"
#include "system/save_data/save_data_trainer_data.h"
#include "system/sound/sound_system.h"
#include "nitro_port_options.h"

#include <string.h>

/* ============================================================================
 * Save-compatible Options Storage (Config::padding2 & Config[0] bit 15)
 * ============================================================================ */

static uint16_t bb2_col_default_options(void)
{
    /* Local 3D battle backgrounds (a/1/5/1[0] >= 84*44 B) default 3D BACKDROPS ON (0x1721);
     * public Definitive 3D backgrounds (a/1/5/1 count >= 5, [0] = 22*44 B) default OFF (0x1F21).
     * Fast Battles (SPEED_MASTER | FAST_ANIMATIONS = 0x0021) defaults ON in both. */
    static int8_t sLocal3dDefaultOn = 0; /* 0=unprobed, -1=off(Definitive), 1=on(local HQ) */
    if (sLocal3dDefaultOn == 0) {
        uint32_t len0 = GFL_ArcSystemGetDataLength(ARCID_BATTLE_BG_DATA, 0);
        if (len0 > 0u) {
            sLocal3dDefaultOn = (len0 >= 84u * 44u) ? 1 : -1;
        }
    }
    if (sLocal3dDefaultOn > 0) {
        return (uint16_t)(BB2_COL_OPT_BATTLE_INFO | BB2_COL_OPT_HARDLOCKED_MASK |
                          BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_FAST_ANIMATIONS); /* 0x1721 (3D ON, Fast Battles ON) */
    }
    return (uint16_t)BB2_COL_OPT_DEFAULT;
}

uint16_t bb2_col_get_options_from_cfg(const void *config_ptr)
{
    const Config *cfg = (const Config *)config_ptr;
    if (cfg == NULL) {
        return bb2_col_default_options();
    }
    uint16_t raw = cfg->padding2;
    if ((raw & 0x7u) != 1u) {
        return bb2_col_default_options();
    }
    /* Mask off bits 6..9 (repurposed for DS COLOR THEME) and hard-lock
     * SHINY SPARKLE (8), DEXNAV ORAS (9), and SHINY ODDS (10) ON. */
    return (uint16_t)((((uint32_t)raw >> 3) & ~(BB2_COL_OPT_COLOR_THEME_MSK | BB2_COL_OPT_FAST_OVERWORLD)) | BB2_COL_OPT_HARDLOCKED_MASK);
}

void bb2_col_set_options_to_cfg(void *config_ptr, uint16_t opts)
{
    Config *cfg = (Config *)config_ptr;
    if (cfg == NULL) {
        return;
    }
    /* Preserve DS COLOR THEME bits 6..9 (defaulting to ACCENT_DEFAULT = 0xC << 6
     * on uninitialized saves) and always keep hard-locked SHINY ODDS bit 10 set. */
    uint16_t prev = cfg->padding2;
    uint16_t color_bits = ((prev & 0x7u) == 1u)
                              ? (uint16_t)(((uint32_t)prev >> 3) & BB2_COL_OPT_COLOR_THEME_MSK)
                              : (uint16_t)BB2_COL_OPT_COLOR_DEFAULT;
    uint16_t stored = (uint16_t)((opts & ~BB2_COL_OPT_COLOR_THEME_MSK) | color_bits | BB2_COL_OPT_SHINY_ODDS);
    cfg->padding2 = (uint16_t)((stored << 3) | 1u);
}

bool bb2_col_is_ow_encounters_enabled_from_cfg(const void *config_ptr)
{
    if (config_ptr == NULL) {
        return true;
    }
    uint16_t raw0 = 0u;
    memcpy(&raw0, config_ptr, sizeof(raw0));
    return (raw0 & BB2_CFG0_OW_ENC_OFF_BIT) == 0u;
}

void bb2_col_set_ow_encounters_enabled_to_cfg(void *config_ptr, bool enabled)
{
    if (config_ptr == NULL) {
        return;
    }
    uint16_t raw0 = 0u;
    memcpy(&raw0, config_ptr, sizeof(raw0));
    if (enabled) {
        raw0 = (uint16_t)(raw0 & (uint16_t)~BB2_CFG0_OW_ENC_OFF_BIT);
    } else {
        raw0 = (uint16_t)(raw0 | (uint16_t)BB2_CFG0_OW_ENC_OFF_BIT);
    }
    memcpy(config_ptr, &raw0, sizeof(raw0));
}

int bb2_col_get_ui_theme_from_cfg(const void *config_ptr)
{
    if (config_ptr == NULL) {
        return 0;
    }
    uint16_t raw0 = 0u;
    memcpy(&raw0, config_ptr, sizeof(raw0));
    return (raw0 & BB2_CFG0_UI_THEME_WHITE2_BIT) != 0u ? 1 : 0;
}

void bb2_col_set_ui_theme_to_cfg(void *config_ptr, int white2)
{
    if (config_ptr == NULL) {
        return;
    }
    uint16_t raw0 = 0u;
    memcpy(&raw0, config_ptr, sizeof(raw0));
    if (white2) {
        raw0 = (uint16_t)(raw0 | (uint16_t)BB2_CFG0_UI_THEME_WHITE2_BIT);
    } else {
        raw0 = (uint16_t)(raw0 & (uint16_t)~BB2_CFG0_UI_THEME_WHITE2_BIT);
    }
    memcpy(config_ptr, &raw0, sizeof(raw0));
}

int bb2_col_get_color_theme_from_cfg(const void *config_ptr)
{
    const Config *cfg = (const Config *)config_ptr;
    if (cfg == NULL) {
        return NITRO_ACCENT_DEFAULT;
    }
    uint16_t raw = cfg->padding2;
    if ((raw & 0x7u) != 1u) {
        return NITRO_ACCENT_DEFAULT;
    }
    uint32_t encoded = ((uint32_t)raw >> 9) & 0xFu;
    uint32_t theme = encoded ^ 0xCu;
    return (theme < (uint32_t)NITRO_ACCENT_COUNT) ? (int)theme : NITRO_ACCENT_DEFAULT;
}

void bb2_col_set_color_theme_to_cfg(void *config_ptr, int theme)
{
    Config *cfg = (Config *)config_ptr;
    if (cfg == NULL) {
        return;
    }
    if (theme < NITRO_ACCENT_DEFAULT || theme >= NITRO_ACCENT_COUNT) {
        theme = NITRO_ACCENT_DEFAULT;
    }
    uint16_t prev = cfg->padding2;
    uint16_t base = ((prev & 0x7u) == 1u)
                        ? (uint16_t)((uint32_t)prev >> 3)
                        : bb2_col_default_options();
    uint16_t color_bits = (uint16_t)((((uint32_t)theme ^ 0xCu) & 0xFu) << 6);
    uint16_t stored = (uint16_t)((base & ~BB2_COL_OPT_COLOR_THEME_MSK) | color_bits | BB2_COL_OPT_SHINY_ODDS);
    cfg->padding2 = (uint16_t)((stored << 3) | 1u);
}

void bb2_col_sync_themes_from_cfg(const void *config_ptr)
{
    NitroPort_OptionSetSession(NITRO_OPT_UI_THEME, bb2_col_get_ui_theme_from_cfg(config_ptr));
    NitroPort_OptionSetSession(NITRO_OPT_ACCENT_THEME, bb2_col_get_color_theme_from_cfg(config_ptr));
}

bool bb2_col_is_bag_autosort_enabled_from_cfg(const void *config_ptr)
{
    if (config_ptr == NULL) {
        return true;
    }
    uint16_t raw0 = 0u;
    memcpy(&raw0, config_ptr, sizeof(raw0));
    return (raw0 & BB2_CFG0_BAG_AUTOSORT_OFF_BIT) == 0u;
}

void bb2_col_set_bag_autosort_enabled_to_cfg(void *config_ptr, bool enabled)
{
    if (config_ptr == NULL) {
        return;
    }
    uint16_t raw0 = 0u;
    memcpy(&raw0, config_ptr, sizeof(raw0));
    if (enabled) {
        raw0 = (uint16_t)(raw0 & (uint16_t)~BB2_CFG0_BAG_AUTOSORT_OFF_BIT);
    } else {
        raw0 = (uint16_t)(raw0 | (uint16_t)BB2_CFG0_BAG_AUTOSORT_OFF_BIT);
    }
    memcpy(config_ptr, &raw0, sizeof(raw0));
}

bool bb2_col_is_bag_autosort_enabled(void)
{
    SaveControl *sc = SaveControl_GetInstance();
    if (sc == NULL) {
        return true;
    }
    TrainerDataSave *td = getTrainerDataBlkAddress(sc);
    if (td == NULL) {
        return true;
    }
    return bb2_col_is_bag_autosort_enabled_from_cfg(&td->config);
}

bool bb2_col_is_ow_encounters_enabled(void)
{
    SaveControl *sc = SaveControl_GetInstance();
    if (sc == NULL) {
        return true;
    }
    TrainerDataSave *td = getTrainerDataBlkAddress(sc);
    if (td == NULL) {
        return true;
    }
    return bb2_col_is_ow_encounters_enabled_from_cfg(&td->config);
}

bool bb2_col_is_battle_style_locked(void)
{
    /* Set battle style is strictly governed by Difficulty Mode (Easy = player choice,
     * Normal & Challenge = forced Set), matching boundless-vol-2 Layer 1 doctrine. */
    return bb2_battle_get_difficulty_mode() != 0u;
}

uint16_t bb2_col_get_options(void)
{
    SaveControl *sc = SaveControl_GetInstance();
    if (sc == NULL) {
        return bb2_col_default_options();
    }
    TrainerDataSave *td = getTrainerDataBlkAddress(sc);
    if (td == NULL) {
        return bb2_col_default_options();
    }
    return bb2_col_get_options_from_cfg(&td->config);
}

bool bb2_col_is_instant_ui_from_opts(uint16_t opts)
{
    return ((opts & BB2_COL_OPT_SPEED_MASTER) != 0u) &&
           ((opts & BB2_COL_OPT_INSTANT_UI_MASK) != 0u);
}

bool bb2_col_is_fast_speed_from_opts(uint16_t opts)
{
    return ((opts & BB2_COL_OPT_SPEED_MASTER) != 0u) &&
           ((opts & BB2_COL_OPT_FAST_SPEED_MASK) != 0u);
}

bool bb2_col_is_instant_text(void)
{
    return (bb2_col_get_options() & (BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_INSTANT_TEXT)) ==
           (BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_INSTANT_TEXT);
}

bool bb2_col_is_instant_hp(void)
{
    return (bb2_col_get_options() & (BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_INSTANT_HP)) ==
           (BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_INSTANT_HP);
}

bool bb2_col_is_instant_exp(void)
{
    return (bb2_col_get_options() & (BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_INSTANT_EXP)) ==
           (BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_INSTANT_EXP);
}

bool bb2_col_is_fast_overworld(void)
{
    return (bb2_col_get_options() & (BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_FAST_OVERWORLD)) ==
           (BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_FAST_OVERWORLD);
}

uint32_t bb2_col_get_fast_anim_mult(void)
{
    uint16_t opts = bb2_col_get_options();
    if ((opts & (BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_FAST_ANIMATIONS)) !=
        (BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_FAST_ANIMATIONS)) {
        return 1u;
    }
    return 2u;
}

bool bb2_col_is_shiny_sparkle(void)
{
    return (bb2_col_get_options() & BB2_COL_OPT_SHINY_SPARKLE) != 0u;
}

bool bb2_col_is_dexnav_oras(void)
{
    return (bb2_col_get_options() & BB2_COL_OPT_DEXNAV_ORAS) != 0u;
}

bool bb2_col_is_shiny_odds(void)
{
    return (bb2_col_get_options() & BB2_COL_OPT_SHINY_ODDS) != 0u;
}

bool bb2_col_is_3d_backdrops_enabled(void)
{
    return (bb2_col_get_options() & BB2_COL_OPT_3D_BACKDROPS_OFF) == 0u;
}

bool bb2_col_is_battle_info(void)
{
    return (bb2_col_get_options() & BB2_COL_OPT_BATTLE_INFO) != 0u;
}

/* ============================================================================
 * DexNav Level Cap, ORAS Shiny Bonus & Shiny Odds Calculation
 * ============================================================================ */

uint8_t bb2_col_cap_dexnav_level(uint8_t lv)
{
    uint32_t cap = bb2_battle_get_level_cap();
    if (cap != 0u && cap < 100u && lv >= cap) {
        if (cap < 2u) cap = 2u;
        lv = (uint8_t)(cap - 1u);
    }
    return lv;
}

static uint32_t dexnav_oras_target(uint32_t search_lv)
{
    uint32_t s = (search_lv > 999u) ? 999u : search_lv;
    uint32_t num;
    if (search_lv > 200u) {
        num = s + 600u;
    } else if (search_lv > 100u) {
        num = (s + 200u) * 2u;
    } else {
        num = s * 6u;
    }
    return (num + 99u) / 100u;
}

bool bb2_col_dexnav_oras_shiny_roll(uint16_t species, uint32_t chain, bool has_charm)
{
    if (!bb2_col_is_dexnav_oras()) {
        return false;
    }
    const uint16_t *dn_buf = (const uint16_t *)bb2_get_dexnav_buf();
    uint32_t search_lv = (dn_buf != NULL && species <= 0x4FFu) ? dn_buf[species] : 0u;
    uint32_t target = dexnav_oras_target(search_lv);
    if (target == 0u) {
        return false;
    }
    uint32_t c = chain % 100u;
    uint32_t charm_rolls = has_charm ? 3u : 1u;
    uint32_t oras_rolls;
    if (c % 5u == 0u) {
        if (c == 0u) {
            oras_rolls = charm_rolls + 14u;
        } else if (c == 50u) {
            oras_rolls = charm_rolls + 9u;
        } else {
            oras_rolls = charm_rolls + 4u;
        }
    } else {
        oras_rolls = (GFL_RandomLCAlt(100) <= 3u) ? (charm_rolls + 4u) : charm_rolls;
    }
    bool hit = false;
    for (uint32_t i = 0; i < oras_rolls; i++) {
        if (GFL_RandomLCAlt(10000) < target) {
            hit = true;
        }
    }
    return hit;
}

static uint32_t q32_mul_hi(uint32_t a, uint32_t b)
{
    return (uint32_t)(((uint64_t)a * (uint64_t)b) >> 32);
}

static uint32_t q32_pow(uint32_t base, uint32_t exp)
{
    uint32_t res = 0xFFFFFFFFu;
    while (exp > 0u) {
        if (exp & 1u) {
            res = q32_mul_hi(res, base);
        }
        base = q32_mul_hi(base, base);
        exp >>= 1;
    }
    return res;
}

uint32_t bb2_col_dexnav_calc_shiny_denom(uint16_t search_lv, uint32_t next_chain,
                                         uint32_t wild_rolls, bool has_charm)
{
    static const uint16_t kTierThresh[6] = { 0, 5, 10, 25, 50, 100 };
    static const uint8_t kTierRolls[6] = { 0, 1, 2, 3, 4, 6 };

    uint32_t slv_next = (uint32_t)search_lv + 1u;
    uint32_t tier_rolls = 0u;
    for (int i = 5; i >= 0; i--) {
        if (slv_next >= kTierThresh[i]) {
            tier_rolls = kTierRolls[i];
            break;
        }
    }
    uint32_t dexnav_rolls = tier_rolls + (next_chain >= 100u ? 12u : (next_chain >= 50u ? 4u : 0u));
    uint32_t p_not = q32_mul_hi(q32_pow(0xFFF00000u, dexnav_rolls), q32_pow(0xFFF80000u, wild_rolls));

    if (bb2_col_is_dexnav_oras()) {
        uint32_t target = dexnav_oras_target(search_lv);
        uint32_t q_oras = ~(target * 0x00068DB9u);
        uint32_t charm_rolls = has_charm ? 3u : 1u;
        uint32_t c = next_chain % 100u;
        uint32_t p_oras;
        if (c == 50u) {
            p_oras = q32_pow(q_oras, charm_rolls + 9u);
        } else if (c == 0u) {
            p_oras = q32_pow(q_oras, charm_rolls + 14u);
        } else if (c % 5u == 0u) {
            p_oras = q32_pow(q_oras, charm_rolls + 4u);
        } else {
            p_oras = q32_mul_hi(q32_pow(q_oras, charm_rolls + 4u), 0x0A3D70A4u) +
                     q32_mul_hi(q32_pow(q_oras, charm_rolls), 0xF5C28F5Cu);
        }
        p_not = q32_mul_hi(p_not, p_oras);
    }

    uint32_t p_shiny = ~p_not;
    if (p_shiny == 0u) {
        return 99999u;
    }
    uint32_t denom = 0xFFFFFFFFu / p_shiny;
    if (denom > 99999u) {
        denom = 99999u;
    }
    if (denom == 0u) {
        denom = 1u;
    }
    return denom;
}

/* ============================================================================
 * Shiny Sparkle Overworld Phenomenon & DexNav Spot Pre-Roll + Sparkle Effect
 * ============================================================================ */

typedef struct {
    bool dexnav_valid;
    bool dexnav_shiny;
    bool dexnav_sound_played;
    uint16_t dexnav_species;
    uint8_t dexnav_sig_mode;
    uint8_t dexnav_sig_lv;
    uint16_t dexnav_sig_zone;
    uint16_t dexnav_sig_item;
    uint16_t dexnav_sig_egg;

    bool phenom_valid;
    bool phenom_shiny;
    bool phenom_sound_played;
    int16_t phenom_x;
    int16_t phenom_z;
    uint8_t phenom_kind;

    FieldEffectTask *sparkle_obj;
    Field *sparkle_field;
    int16_t sparkle_x;
    int16_t sparkle_z;
} Bb2ShinySparkleState;

static Bb2ShinySparkleState sSparkle;

static bool sparkle_pre_roll_shiny(GameData *gd, uint16_t species, uint8_t form)
{
    if (gd == NULL) {
        return false;
    }
    PlayerInfo *pi = GetGameDataPlayerInfo(gd);
    uint32_t tid_sid = (pi != NULL) ? getIDAsUInt(pi) : 0u;
    BagSave *bag = GameData_GetBag(gd);
    bool has_charm = (bag != NULL) && (BagSave_CheckAmount(bag, ITEM_SHINY_CHARM, 1, HEAPID_FIELD_MAP) != FALSE);
    uint32_t rolls = PassPower_ApplyLuckyShiny(has_charm ? 3u : 1u);

    /* PML_GenPID already runs Boundless's 16-roll 1/512 check against raw PID;
     * do not clobber bit 31 afterward (matching Collection r30.1's shiny-odds fix). */
    for (uint32_t i = 0; i < rolls; i++) {
        uint32_t pid = PML_GenPID(tid_sid, species, form, 2, 2, 2);
        if (PML_UtilPIDIsRare(tid_sid, pid)) {
            return true;
        }
    }
    return false;
}

void bb2_shiny_sparkle_on_dexnav_update(void *game_data)
{
    GameData *gd = (GameData *)game_data;
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    if (!bb2_col_is_shiny_sparkle() || dn == NULL || dn->active_mode == 0u || dn->rolled == 0u) {
        return;
    }
    if (!sSparkle.dexnav_valid ||
        sSparkle.dexnav_species != dn->species ||
        sSparkle.dexnav_sig_mode != dn->active_mode ||
        sSparkle.dexnav_sig_lv != dn->rolled_lv ||
        sSparkle.dexnav_sig_zone != dn->zone_id ||
        sSparkle.dexnav_sig_item != dn->rolled_item ||
        sSparkle.dexnav_sig_egg != dn->rolled_egg_move) {
        sSparkle.dexnav_shiny = (dn->rolled_shiny != 0u) ? true : sparkle_pre_roll_shiny(gd, dn->species, dn->form);
        sSparkle.dexnav_valid = true;
        sSparkle.dexnav_species = dn->species;
        sSparkle.dexnav_sig_mode = dn->active_mode;
        sSparkle.dexnav_sig_lv = dn->rolled_lv;
        sSparkle.dexnav_sig_zone = dn->zone_id;
        sSparkle.dexnav_sig_item = dn->rolled_item;
        sSparkle.dexnav_sig_egg = dn->rolled_egg_move;
        sSparkle.dexnav_sound_played = false;
    }
}

void bb2_shiny_sparkle_on_phenom_update(void *game_data)
{
    GameData *gd = (GameData *)game_data;
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    if (!bb2_col_is_shiny_sparkle() || gd == NULL) {
        return;
    }
    if (dn != NULL && dn->active_mode != 0u) {
        return;
    }
    EncounterState *es = GameData_GetEncounterState(gd);
    if (es == NULL || es->rareSpot.active == 0 || es->rareSpot.kind > 4u) {
        return;
    }
    if (!sSparkle.phenom_valid ||
        sSparkle.phenom_x != es->rareSpot.x ||
        sSparkle.phenom_z != es->rareSpot.z ||
        sSparkle.phenom_kind != es->rareSpot.kind) {
        sSparkle.phenom_shiny = sparkle_pre_roll_shiny(gd, 0u, 0u);
        sSparkle.phenom_valid = true;
        sSparkle.phenom_x = es->rareSpot.x;
        sSparkle.phenom_z = es->rareSpot.z;
        sSparkle.phenom_kind = es->rareSpot.kind;
        sSparkle.phenom_sound_played = false;
    }
}

void bb2_shiny_sparkle_on_field_update(void *field_ptr)
{
    Field *field = (Field *)field_ptr;
    if (field == NULL) {
        return;
    }
    if (sSparkle.sparkle_obj != NULL && sSparkle.sparkle_field != field) {
        sSparkle.sparkle_obj = NULL;
        sSparkle.sparkle_field = NULL;
    }

    GameSystem *gsys = Field_GetGameSystem(field);
    GameData *gd = (gsys != NULL) ? GSYS_GetGameData(gsys) : NULL;
    EncounterState *es = (gd != NULL) ? GameData_GetEncounterState(gd) : NULL;
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    bool opt_on = bb2_col_is_shiny_sparkle();
    bool phenom_active = (es != NULL && es->rareSpot.active != 0);
    bool dn_active = (dn != NULL && dn->active_mode != 0u);

    if (!opt_on || !phenom_active) {
        sSparkle.phenom_valid = false;
    }
    if (!opt_on || !dn_active) {
        sSparkle.dexnav_valid = false;
    }

    bool should_sparkle = false;
    if (opt_on && phenom_active) {
        if (dn_active) {
            should_sparkle = sSparkle.dexnav_valid && sSparkle.dexnav_shiny;
        } else {
            should_sparkle = sSparkle.phenom_valid && sSparkle.phenom_shiny &&
                             sSparkle.phenom_x == es->rareSpot.x &&
                             sSparkle.phenom_z == es->rareSpot.z;
        }
    }

    if (!should_sparkle) {
        if (sSparkle.sparkle_obj != NULL) {
            FieldEffects_DeleteObject(sSparkle.sparkle_obj);
            sSparkle.sparkle_obj = NULL;
            sSparkle.sparkle_field = NULL;
        }
        return;
    }

    int16_t gx = es->rareSpot.x;
    int16_t gz = es->rareSpot.z;
    if (sSparkle.sparkle_obj != NULL && (sSparkle.sparkle_x != gx || sSparkle.sparkle_z != gz)) {
        FieldEffects_DeleteObject(sSparkle.sparkle_obj);
        sSparkle.sparkle_obj = NULL;
        sSparkle.sparkle_field = NULL;
    }
    if (sSparkle.sparkle_obj == NULL) {
        FieldEffects *effects = Field_GetFieldEffects(field);
        if (effects != NULL) {
            sSparkle.sparkle_obj = FieldEffectFunfestSparkle_Start(effects);
            if (sSparkle.sparkle_obj != NULL) {
                VecFx32 pos;
                pos.x = ((fx32)gx << 16) + 0x8000;
                pos.y = es->rareSpot.height + 0x8000;
                pos.z = ((fx32)gz << 16) + 0x8000;
                FieldEffectFunfestSparkle_Show(sSparkle.sparkle_obj, 0, 0, &pos);
                sSparkle.sparkle_field = field;
                sSparkle.sparkle_x = gx;
                sSparkle.sparkle_z = gz;
                if (dn_active) {
                    if (!sSparkle.dexnav_sound_played) {
                        sSparkle.dexnav_sound_played = true;
                        GFL_SoundSEPlay(0x0614);
                    }
                } else {
                    if (!sSparkle.phenom_sound_played) {
                        sSparkle.phenom_sound_played = true;
                        GFL_SoundSEPlay(0x0614);
                    }
                }
            }
        }
    }
}

void bb2_shiny_sparkle_on_map_unload(void *field_ptr)
{
    Field *field = (Field *)field_ptr;
    if (sSparkle.sparkle_obj != NULL && sSparkle.sparkle_field == field) {
        FieldEffects_DeleteObject(sSparkle.sparkle_obj);
        sSparkle.sparkle_obj = NULL;
        sSparkle.sparkle_field = NULL;
    }
}

void bb2_shiny_sparkle_apply_wild_lock(uint32_t encounter_mode, uint16_t species,
                                       uint8_t *io_shiny_lock)
{
    if (io_shiny_lock == NULL) {
        return;
    }
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    if (dn != NULL && dn->in_battle_flag != 0u) {
        if (sSparkle.dexnav_valid && species == sSparkle.dexnav_species) {
            *io_shiny_lock = sSparkle.dexnav_shiny ? 2u : 1u; /* WILD_SHINY_FORCED / WILD_SHINY_NEVER */
            sSparkle.dexnav_valid = false;
        }
        return;
    }
    if (sSparkle.phenom_valid && encounter_mode == 1u /* ENCOUNTER_MODE_EFFECT */) {
        *io_shiny_lock = sSparkle.phenom_shiny ? 2u : 1u;
        sSparkle.phenom_valid = false;
    }
}

/* ============================================================================
 * Definitive Edition 3D Animated Battle Backgrounds Runtime Hooks
 * Lives here (not bb2_battle_ext.c) so local overrides of bb2_battle_ext.c link cleanly
 * and automatically bypass Definitive's table when a/1/5/1 has < 5 subfiles.
 * ============================================================================ */

static inline u16 def_bg_rd16(const u8 *p)
{
    return (u16)p[0] | (u16)((u16)p[1] << 8);
}

static bool bb2_def_3d_bg_present(void)
{
    static int8_t sDef3dPresent = 0; /* 0=unprobed, -1=absent(local HQ table), 1=present(Definitive) */
    if (sDef3dPresent == 0) {
        uint32_t count = GFL_ArcSystemGetDataMax(ARCID_BATTLE_BG_DATA);
        if (count > 0u) {
            sDef3dPresent = (count >= 5u) ? 1 : -1;
        }
    }
    return sDef3dPresent > 0;
}

u32 bb2_battle_bg_table_id(void)
{
    if (!bb2_def_3d_bg_present()) {
        return 0u;
    }
    return bb2_col_is_3d_backdrops_enabled() ? 3u : 4u;
}

void bb2_battle_resolve_def_3d_bg(const void *bgTableBytes, u32 tableSize,
                                   BattleMainModule *mainModule, u32 battleStyle, u32 battleType,
                                   u32 bgType, u32 terrain, u16 zoneId, u8 envSeason, u16 studioMode,
                                   u8 *ioFieldId, u8 *ioFieldSeason, u8 *ioStageId)
{
    if (!bb2_def_3d_bg_present() || bgTableBytes == NULL || tableSize < 970u ||
        ioFieldId == NULL || ioFieldSeason == NULL || ioStageId == NULL) {
        return;
    }

    u8 fieldId = *ioFieldId;
    u8 fieldSeason = *ioFieldSeason;
    u8 stageId = *ioStageId;

    /* Definitive special-zone defaults (OV 168 @ 0x021DF03E..0x021DF066) */
    s32 z = (s32)zoneId - 0xFF;
    if (fieldId == 0u && z == 0x52) {
        fieldId = 0x31u;
        fieldSeason = envSeason;
    } else if (fieldId == 1u && z == 0xBF) {
        fieldId = 0x30u;
    } else if (fieldId == 2u && (z == -2 || z == 10)) {
        fieldId = 0x34u;
    }

    u8 defFieldId = fieldId;
    u8 defFieldSeason = fieldSeason;
    u8 defStageId = stageId;

    /* Per-zone 3D BG lookup table at offset 968 (0x3C8) in a/1/5/1[3] (numZones=0 in [4]) */
    if (battleType <= 1u && studioMode == 0u && mainModule != NULL &&
        (terrain <= 0x0Eu || terrain == 0x11u)) {
        const u8 *ztbl = (const u8 *)bgTableBytes + 968u;
        u32 ztblLen = tableSize - 968u;
        u16 numZones = def_bg_rd16(ztbl);
        if (zoneId < numZones && (u32)(2u + (u32)zoneId * 2u + 2u) <= ztblLen) {
            u16 rel = def_bg_rd16(ztbl + 2u + (u32)zoneId * 2u);
            if (rel != 0u && (u32)rel + 6u <= ztblLen) {
                const u8 *rec = ztbl + rel;
                if (rec[0] == (u8)bgType) {
                    u8 key = (u8)terrain;
                    if (battleType == 0u) {
                        if (key == 5u && BattleSetup_IsBattleType(mainModule, 0x20u)) {
                            key = 0x14u;
                        }
                    } else if (rec[1] != 0u && zoneId == 0x01ABu && battleStyle == 0u) {
                        u8 opp = GetPlayerOpponentClientID(mainModule, 0);
                        u32 tclass = GetClientTrainerClass(mainModule, opp);
                        if (tclass >= 0xA1u && tclass <= 0xA3u) {
                            key = 0x15u;
                        }
                    }
                    const u8 *p = rec + 2u;
                    const u8 *end = ztbl + ztblLen;
                    while (p + 4u <= end) {
                        if (p[0] == key || p[0] == 0xFFu) {
                            break;
                        }
                        p += 4u;
                    }
                    if (p + 4u <= end && p[2] != 0xFFu) {
                        fieldId = p[1];
                        u8 s = p[3];
                        if (s != 0xFFu && !(s == 0x24u && battleStyle == 2u && battleType == 1u)) {
                            stageId = s;
                        } else {
                            stageId = defStageId;
                        }
                        u8 m = p[2];
                        if (m < 8u) {
                            fieldSeason = m;
                        } else if (m == 0x10u) {
                            fieldSeason = defFieldSeason;
                        } else {
                            fieldSeason = (u8)((m - 8u) + envSeason);
                        }
                        *ioFieldId = fieldId;
                        *ioFieldSeason = fieldSeason;
                        *ioStageId = stageId;
                        return;
                    }
                }
            }
        }
    }

    *ioFieldId = defFieldId;
    *ioFieldSeason = defFieldSeason;
    *ioStageId = defStageId;
}
