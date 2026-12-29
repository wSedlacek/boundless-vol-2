#include "bb2_overworld.h"
#include "bb2_compat.h"
#include "bb2_ext_save.h"

#include <string.h>

static inline uint16_t rd16(const uint8_t *p)
{
    return (uint16_t)p[0] | (uint16_t)((uint16_t)p[1] << 8);
}

static inline uint32_t rd32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

/* ============================================================================
 * Field State
 * ============================================================================ */

static void *sActiveFieldPartyParam = NULL;
static void *sCoinWindow = NULL;
static uint16_t sCustomCutinIdx = 0xFFFFu;
static uint16_t sDynEncZone = 0xFFFFu;
static uint8_t sDynEncSeason = 0;
static Bb2DexNavState sDexNavState;

/* ============================================================================
 * Respawn & Discovery Tables
 * ============================================================================ */

bool bb2_respawn_find_extra(uint16_t index, uint16_t *out_zone, uint16_t *out_x,
                            uint16_t *out_z, uint16_t *out_main_zone)
{
    const uint8_t *tbl;
    uint32_t i;

    if (index <= 82u) {
        return false;
    }
    tbl = bb2_al4_ptr(0x02217BC8u, 12u * 8u);
    if (tbl == NULL) {
        return false;
    }
    for (i = 0; i < 12u; i++) {
        const uint8_t *e = tbl + i * 8u;
        if (rd16(e + 0) == index) {
            if (out_zone) *out_zone = rd16(e + 0);
            if (out_x) *out_x = rd16(e + 2);
            if (out_z) *out_z = rd16(e + 4);
            if (out_main_zone) *out_main_zone = rd16(e + 6);
            return true;
        }
    }
    return false;
}

bool bb2_respawn_find_discover_flag(uint16_t main_zone, uint16_t *out_flag)
{
    const uint8_t *tbl = bb2_al4_ptr(0x02217C28u, 16u * 4u);
    uint32_t i;

    if (tbl == NULL) {
        return false;
    }
    for (i = 0; i < 16u; i++) {
        const uint8_t *e = tbl + i * 4u;
        if (rd16(e + 0) == main_zone) {
            if (out_flag) *out_flag = rd16(e + 2);
            return true;
        }
    }
    return false;
}

/* ============================================================================
 * Trainer Flags & Extra Hidden Items
 * ============================================================================ */

uint16_t bb2_trainer_flag_id(uint16_t trainer_id)
{
    if (trainer_id <= 816u) {
        return (uint16_t)(trainer_id + 0x5F0u);
    }
    if (trainer_id <= 999u) {
        return (uint16_t)(trainer_id + 0x2ECFu);
    }
    return (uint16_t)(trainer_id + 0x4018u);
}

bool bb2_hidden_item_find_extra(uint16_t script_id, uint16_t zone_id, uint16_t *out_flag)
{
    const uint8_t *scrids = bb2_al4_ptr(0x02217D7Cu, 144u * 2u);
    const uint8_t *items = bb2_al4_ptr(0x02217E9Cu, 144u * 10u);
    uint32_t i;

    if (scrids == NULL || items == NULL) {
        return false;
    }
    for (i = 0; i < 144u; i++) {
        if (rd16(scrids + i * 2u) == script_id) {
            const uint8_t *it = items + i * 10u;
            if (rd16(it + 4) == zone_id) {
                if (out_flag) *out_flag = (uint16_t)(rd16(it + 0) + 0x0B04u);
                return true;
            }
        }
    }
    return false;
}

/* ============================================================================
 * Battle BGM / Cutin Overrides
 * ============================================================================ */

void bb2_battle_override_wild_env(uint16_t zone_id, uint16_t *bgm, uint16_t *win_bgm)
{
    const uint8_t *tbl;
    uint32_t i;

    if (bgm == NULL || *bgm != 0x0468u) {
        return;
    }
    tbl = bb2_al4_ptr(0x02217234u, 84u * 6u);
    if (tbl == NULL) {
        return;
    }
    for (i = 0; i < 84u; i++) {
        const uint8_t *e = tbl + i * 6u;
        if (rd16(e + 0) == zone_id) {
            uint16_t nb = rd16(e + 2);
            uint16_t nw = rd16(e + 4);
            if (nb != 0xFFFFu) *bgm = nb;
            if (nw != 0xFFFFu && win_bgm != NULL) *win_bgm = nw;
            return;
        }
    }
}

void bb2_battle_override_trainer_env(uint16_t trainer_id, uint16_t zone_id,
                                     unsigned int *effect, uint16_t *bgm, uint16_t *win_bgm)
{
    const uint8_t *z_tbl = bb2_al4_ptr(0x02216FB0u, 28u * 8u);
    uint32_t t_addr = bb2_al4_u32(0x02216EBCu);
    uint32_t t_count = bb2_al4_u8(0x02216E66u);
    const uint8_t *t_tbl = (t_count > 0u) ? bb2_al4_ptr(t_addr, t_count * 8u) : NULL;
    uint32_t i;

    if (t_tbl == NULL) {
        t_tbl = bb2_al4_ptr(0x02217090u, 20u * 8u);
        t_count = 20u;
    }

    if (z_tbl != NULL) {
        for (i = 0; i < 28u; i++) {
            const uint8_t *e = z_tbl + i * 8u;
            uint16_t zmin = rd16(e + 0);
            uint16_t zmax = rd16(e + 2);
            if (zone_id >= zmin && zone_id <= zmax) {
                uint16_t nb = rd16(e + 4);
                uint16_t nw = rd16(e + 6);
                if (nb != 0xFFFFu && bgm != NULL && *bgm == 0x046Au) {
                    *bgm = nb;
                }
                if (nw != 0xFFFFu && win_bgm != NULL && *win_bgm == 0x047Du) {
                    *win_bgm = nw;
                }
                break;
            }
        }
    }

    if (t_tbl != NULL) {
        for (i = 0; i < t_count; i++) {
            const uint8_t *e = t_tbl + i * 8u;
            if (rd16(e + 0) == trainer_id) {
                uint16_t ne = rd16(e + 2);
                uint16_t nb = rd16(e + 4);
                uint16_t nw = rd16(e + 6);
                if (ne != 0xFFFFu && effect != NULL) *effect = ne;
                if (nb != 0xFFFFu && bgm != NULL) *bgm = nb;
                if (nw != 0xFFFFu && win_bgm != NULL) *win_bgm = nw;
                return;
            }
        }
    }

    /* 2026-12-22 OST secondary trainer BGM table @ AL[4] 0x022170A8
     * (branch 0xE111 at 0x02216E6A -> `add r3, pc, #20; movs r2, #N` at 0x02217090). */
    if (bgm != NULL && bb2_al4_u16(0x02216E6Au) == 0xE111u &&
        bb2_al4_u16(0x02217090u) == 0xA305u && bb2_al4_u8(0x02217093u) == 0x22u) {
        uint32_t extra_count = bb2_al4_u8(0x02217092u);
        const uint8_t *extra_tbl = (extra_count > 0u) ? bb2_al4_ptr(0x022170A8u, extra_count * 4u) : NULL;
        if (extra_tbl != NULL) {
            for (i = 0; i < extra_count; i++) {
                const uint8_t *e = extra_tbl + i * 4u;
                if (rd16(e + 0) == trainer_id) {
                    *bgm = rd16(e + 2);
                    return;
                }
            }
        }
    }
}

bool bb2_battle_has_ost_wild_species_table(void)
{
    uint32_t count = 0;
    return bb2_wild_bgm_table(&count) != NULL && count > 0u;
}

bool bb2_battle_decide_wild_species_ost(int32_t species, int32_t form,
                                        unsigned int *encounter_effect, uint16_t *bgm)
{
    uint32_t count = 0;
    const uint8_t *tbl = bb2_wild_bgm_table(&count);
    uint32_t i;

    if (tbl == NULL || species <= 0 || species > 0xFFFF) {
        return false;
    }
    for (i = 0; i < count; i++) {
        const uint8_t *e = tbl + i * 4u;
        uint16_t sp = rd16(e + 0);
        if (sp == 0u) {
            break;
        }
        if (sp == (uint16_t)species) {
            uint16_t packed = rd16(e + 2);
            uint16_t bgm_val = (uint16_t)(packed & 0x0FFFu);
            uint32_t eff_val = 0x20u + (uint32_t)(packed >> 12);
            if (bgm_val == 0x0FFFu) {
                if (form == 1) {
                    bgm_val = 0x04E7u; /* SEQ_BGM_VS_KYURAMU */
                } else if (form == 2) {
                    bgm_val = 0x04E8u; /* SEQ_BGM_VS_KYUROMU */
                } else {
                    bgm_val = 0x0476u; /* SEQ_BGM_VS_RAI */
                }
            }
            if (bgm != NULL) *bgm = bgm_val;
            if (encounter_effect != NULL) *encounter_effect = eff_val;
            return true;
        }
    }
    return false;
}

int32_t bb2_cutin_on_start_event(int32_t effect)
{
    uint32_t idx = (uint32_t)(effect - 256);
    if (idx <= 7u) {
        const uint8_t *e = bb2_al4_ptr(0x02217130u + idx * 8u, 8u);
        if (e != NULL) {
            sCustomCutinIdx = (uint16_t)idx;
            return (int32_t)rd16(e + 2);
        }
    }
    sCustomCutinIdx = 0xFFFFu;
    return effect;
}

const void *bb2_cutin_get_param(uint32_t selection)
{
    if (sCustomCutinIdx <= 7u) {
        const uint8_t *e = bb2_al4_ptr(0x02217130u + (uint32_t)sCustomCutinIdx * 8u, 8u);
        if (e != NULL && rd16(e + 4) == selection) {
            return bb2_al4_ptr(0x02217170u + (uint32_t)sCustomCutinIdx * 12u, 12u);
        }
    }
    return NULL;
}

uint32_t bb2_cutin_remap_file(uint32_t arc_id, uint32_t file_id)
{
    if (sCustomCutinIdx <= 7u && arc_id == 268u) {
        const uint8_t *e = bb2_al4_ptr(0x02217130u + (uint32_t)sCustomCutinIdx * 8u, 8u);
        if (e != NULL && rd16(e + 6) == file_id) {
            return (uint32_t)rd16(e + 0);
        }
    }
    return file_id;
}

/* ============================================================================
 * Zone Projection, Quicksand, Rail, PWT, Shop Tables
 * ============================================================================ */

bool bb2_get_custom_proj_mtx_offset(uint16_t zone_id, uint16_t *out_val)
{
    const uint8_t *tbl = bb2_al4_ptr(0x0221882Cu, 14u * 4u);
    uint32_t i;

    if (tbl == NULL) {
        return false;
    }
    for (i = 0; i < 14u; i++) {
        const uint8_t *e = tbl + i * 4u;
        if (rd16(e + 0) == zone_id) {
            if (out_val) *out_val = rd16(e + 2);
            return true;
        }
    }
    return false;
}

bool bb2_quicksand_should_skip_draw_in(uint16_t zone_id)
{
    static const uint16_t kSkipZones[15] = {
        1065, 1221, 1239, 1254, 1255, 1256, 1258, 1259,
        1260, 1261, 1262, 1264, 1265, 1266, 1267
    };
    uint32_t i;
    for (i = 0; i < 15u; i++) {
        if (kSkipZones[i] == zone_id) {
            return true;
        }
    }
    return false;
}

const void *bb2_get_rail_multipatt_table(unsigned int *out_count)
{
    const uint8_t *tbl = bb2_al4_ptr(0x02218864u, 14u * 4u);
    if (tbl != NULL) {
        if (out_count) *out_count = 14u;
        return tbl;
    }
    return NULL;
}

const void *bb2_get_pwt_tournament_info(int32_t tournament)
{
    if (tournament < 1 || tournament >= 22) {
        return NULL;
    }
    return bb2_al4_ptr(0x0221BAB0u + (uint32_t)(tournament - 1) * 10u, 10u);
}

const void *bb2_get_bp_shop_items_normal(unsigned int *out_count)
{
    const uint8_t *tbl = bb2_al4_ptr(0x0221AB74u, 45u * 8u);
    if (tbl != NULL) {
        if (out_count) *out_count = 45u;
        return tbl;
    }
    return NULL;
}

uint32_t bb2_pwt_extra_win_count(void)
{
    static const uint16_t kWorks[6] = { 0x5010u, 0x5016u, 0x5017u, 0x5018u, 0x5014u, 0x5015u };
    uint32_t total = 0;
    uint32_t i;
    for (i = 0; i < 6u; i++) {
        uint16_t *w = bb2_event_work_get_work_ptr(kWorks[i]);
        if (w != NULL) {
            total += *w;
        }
    }
    return total;
}

uint32_t bb2_item_get_tm_display_num(uint16_t item_id)
{
    if (bb2_extra_tmhm_find_index(item_id) >= 0) {
        return (uint32_t)(bb2_extra_tmhm_num_flags(item_id) & 0x7FFFu);
    }
    if (item_id >= 328u && item_id <= 419u) {
        return (uint32_t)(item_id - 328u + 1u);
    }
    if (item_id >= 618u && item_id <= 620u) {
        return (uint32_t)(item_id - 618u + 93u);
    }
    if (item_id >= 420u && item_id <= 425u) {
        return (uint32_t)(item_id - 420u + 1u);
    }
    return 1u;
}

uint32_t bb2_shop_get_custom_mart_price(const uint16_t *items_buf, uint32_t file_id,
                                        uint16_t item_id, uint32_t stock_price)
{
    uint32_t len = 0;
    int32_t found = -1;
    uint32_t aligned_off;
    uint32_t custom_price;

    if (items_buf == NULL || file_id <= 79u) {
        return stock_price;
    }
    while (len < 256u && items_buf[len] != 0xFFFFu) {
        if (found < 0 && items_buf[len] == item_id) {
            found = (int32_t)len;
        }
        len++;
    }
    if (found < 0) {
        return stock_price;
    }
    aligned_off = ((len + 2u) & ~1u) * 2u;
    custom_price = rd32((const uint8_t *)items_buf + aligned_off + (uint32_t)found * 4u);
    return custom_price != 0u ? custom_price : stock_price;
}

/* ============================================================================
 * QoL / EventWork Toggles
 * ============================================================================ */

uint32_t bb2_apply_autorun_keys(uint32_t held_keys)
{
    uint16_t *w = bb2_event_work_get_work_ptr(0x500Fu);
    if (w != NULL && *w == 1u) {
        held_keys ^= 2u; /* PAD_BUTTON_B */
    }
    return held_keys;
}

bool bb2_is_infinite_repel_active(void)
{
    uint16_t *w = bb2_event_work_get_work_ptr(0x5011u);
    return w != NULL && *w == 1u;
}

/* Fake RTC (EventWork 0x5015):
 *   0 (default): 1 real hour (3600 s) = full 24h in-game day cycle (150 real s = 1 in-game hour).
 *   1:           Real 24h hardware clock.
 * Matches pokemon-unwritten PR #29 (nds/payload/overworld_qol.c) bit-for-bit. */
void bb2_apply_fake_rtc_time(uint32_t *hour, uint32_t *minute, uint32_t *second)
{
    if (hour == NULL || minute == NULL || second == NULL) {
        return;
    }
    uint32_t h = (*hour < 24u) ? *hour : 0u;
    uint32_t m = (*minute < 60u) ? *minute : 0u;
    uint32_t s = (*second < 60u) ? *second : 0u;

    uint16_t *mode = bb2_event_work_get_work_ptr(0x5015u);
    if (mode != NULL && *mode == 1u) {
        *hour = h;
        *minute = m;
        *second = s;
        return;
    }

    uint32_t real_sec = m * 60u + s;
    uint32_t fh = (real_sec * 437u) >> 16;
    if (fh >= 24u) {
        fh = 23u;
    }
    uint32_t rem_sec = (real_sec - fh * 150u) * 24u;
    uint32_t fm = (rem_sec * 34953u) >> 21;
    if (fm >= 60u) {
        fm = 59u;
    }
    uint32_t fs = rem_sec - fm * 60u;
    *hour = fh;
    *minute = fm;
    *second = fs;
}

uint16_t bb2_get_custom_protagonist_work(void)
{
    uint16_t *w = bb2_event_work_get_work_ptr(0x5062u);
    if (w == NULL) {
        return 0;
    }
    if (*w >= 1u && *w <= 5u) {
        return *w;
    }
    return 0;
}

uint32_t bb2_subway_resume_partner_base(uint32_t gender)
{
    uint16_t custom = bb2_get_custom_protagonist_work();
    if (custom != 0u) {
        return (uint32_t)custom * 3u + 311u;
    }
    return (gender == 0u) ? 303u : 300u;
}

uint32_t bb2_subway_create_partner_base(uint8_t variant)
{
    uint16_t custom = bb2_get_custom_protagonist_work();
    if (custom != 0u) {
        return (uint32_t)custom * 3u + 311u;
    }
    return (variant != 0u) ? 303u : 300u;
}

void bb2_record_johto_badge_date(uint16_t effect_id, uint8_t year, uint8_t month, uint8_t day)
{
    uint16_t *slot;
    if (effect_id < 0xA0u || effect_id > 0xAFu) {
        return;
    }
    slot = bb2_event_work_get_work_ptr((uint16_t)(0x5110u + (effect_id & 7u)));
    if (slot != NULL && *slot == 0u) {
        *slot = (uint16_t)(((uint16_t)year << 9) | ((uint16_t)month << 5) | (uint16_t)day);
    }
}

/* ============================================================================
 * Dynamic Encounter Season Table
 * ============================================================================ */

bool bb2_dyn_enc_eval_season(uint16_t zone_id, uint8_t *out_season)
{
    const uint8_t *tbl = bb2_al4_ptr(0x0221755Cu, 16u * 6u);
    uint32_t i;

    if (tbl == NULL) {
        return false;
    }
    for (i = 0; i < 16u; i++) {
        const uint8_t *e = tbl + i * 6u;
        if (rd16(e + 0) == zone_id) {
            uint16_t work_id = rd16(e + 2);
            uint16_t threshold = rd16(e + 4);
            uint16_t *w = bb2_event_work_get_work_ptr(work_id);
            uint8_t s = (w != NULL && *w >= threshold) ? 1u : 0u;
            if (out_season) *out_season = s;
            return true;
        }
    }
    return false;
}

bool bb2_dyn_enc_needs_reload(uint16_t zone_id, uint8_t *out_season)
{
    uint8_t s = 0;
    if (!bb2_dyn_enc_eval_season(zone_id, &s)) {
        return false;
    }
    if (sDynEncZone == zone_id && sDynEncSeason == s) {
        return false;
    }
    if (out_season) *out_season = s;
    return true;
}

void bb2_dyn_enc_set_cached(uint16_t zone_id, uint8_t season)
{
    sDynEncZone = zone_id;
    sDynEncSeason = season;
}

/* ============================================================================
 * Hidden Hollow Starter Grottoes
 * ============================================================================ */

bool bb2_hollow_get_starter_species(uint8_t hollow, uint16_t out_species[4])
{
    const uint8_t *tbl = bb2_al4_ptr(0x0221AEE0u, 9u * 10u);
    uint32_t i;

    if (tbl == NULL) {
        return false;
    }
    for (i = 0; i < 9u; i++) {
        const uint8_t *e = tbl + i * 10u;
        if (rd16(e + 0) == hollow) {
            if (out_species != NULL) {
                out_species[0] = rd16(e + 2);
                out_species[1] = rd16(e + 4);
                out_species[2] = rd16(e + 6);
                out_species[3] = rd16(e + 8);
            }
            return true;
        }
    }
    return false;
}

bool bb2_hollow_find_custom_objcode(uint16_t species, uint16_t *out_objcode)
{
    const uint8_t *tbl = bb2_al4_ptr(0x0221AF3Au, 15u * 4u);
    uint32_t i;

    if (tbl == NULL) {
        return false;
    }
    for (i = 0; i < 15u; i++) {
        const uint8_t *e = tbl + i * 4u;
        if (rd16(e + 0) == species) {
            if (out_objcode) *out_objcode = rd16(e + 2);
            return true;
        }
    }
    return false;
}

/* ============================================================================
 * DayCare Regional Forms & Extended Baby Tables
 * ============================================================================ */

bool bb2_breed_find_regional(uint16_t species, uint16_t form, Bb2RegionalBreedEntry *out)
{
    const uint8_t *tbl = bb2_al4_ptr(0x0220717Cu, 50u * 16u);
    uint32_t i;

    if (tbl == NULL) {
        return false;
    }
    for (i = 0; i < 50u; i++) {
        const uint8_t *e = tbl + i * 16u;
        if (rd16(e + 0) == species && rd16(e + 2) == form) {
            if (out != NULL) {
                out->species = rd16(e + 0);
                out->form = rd16(e + 2);
                out->child_species = rd16(e + 4);
                out->child_form = rd16(e + 6);
                out->egg_moves_addr = rd32(e + 8);
                out->egg_move_count = rd32(e + 12);
            }
            return true;
        }
    }
    return false;
}

bool bb2_breed_has_regional_child(uint16_t child_species)
{
    const uint8_t *tbl = bb2_al4_ptr(0x0220717Cu, 50u * 16u);
    uint32_t i;

    if (tbl == NULL || child_species == 0u) {
        return false;
    }
    for (i = 0; i < 50u; i++) {
        const uint8_t *e = tbl + i * 16u;
        if (rd16(e + 4) == child_species) {
            return true;
        }
    }
    return false;
}

bool bb2_breed_find_ext_baby(uint16_t parent_species, Bb2ExtBabyEntry *out)
{
    const uint8_t *tbl = bb2_al4_ptr(0x02206C5Cu, 164u * 8u);
    uint32_t i;

    if (tbl == NULL) {
        return false;
    }
    for (i = 0; i < 164u; i++) {
        const uint8_t *e = tbl + i * 8u;
        if (rd16(e + 0) == parent_species) {
            if (out != NULL) {
                out->parent_species = rd16(e + 0);
                out->child_species = rd16(e + 2);
                out->form_check_species = rd16(e + 4);
                out->child_form = rd16(e + 6);
            }
            return true;
        }
    }
    return false;
}

bool bb2_breed_is_ext_baby_form(uint16_t species, uint16_t form)
{
    const uint8_t *tbl = bb2_al4_ptr(0x02206C5Cu, 164u * 8u);
    uint32_t i;

    if (tbl == NULL || form == 0u) {
        return false;
    }
    for (i = 0; i < 164u; i++) {
        const uint8_t *e = tbl + i * 8u;
        if (rd16(e + 4) == species && rd16(e + 6) == form) {
            return true;
        }
    }
    return false;
}

/* ============================================================================
 * Shared Handles & DexNav State
 * ============================================================================ */

void bb2_set_active_field_party_param(void *param)
{
    sActiveFieldPartyParam = param;
}

void *bb2_get_active_field_party_param(void)
{
    return sActiveFieldPartyParam;
}

void bb2_set_coin_window(void *win)
{
    sCoinWindow = win;
}

void *bb2_get_coin_window(void)
{
    return sCoinWindow;
}

Bb2DexNavState *bb2_dexnav_get_state(void)
{
    return &sDexNavState;
}

/* ============================================================================
 * Follower / Overworld Encounter Dense Sprite Index Lookup (AL4_0x0220D930)
 * ============================================================================ */

static uint32_t popcount32(uint32_t v)
{
    v = v - ((v >> 1) & 0x55555555u);
    v = (v & 0x33333333u) + ((v >> 2) & 0x33333333u);
    return (((v + (v >> 4)) & 0x0F0F0F0Fu) * 0x01010101u) >> 24;
}

int32_t bb2_follower_get_sprite_index(uint16_t species, uint32_t form)
{
    const uint8_t *mask_tbl;
    const uint8_t *pref_tbl;
    const uint8_t *alt_tbl;
    uint32_t word_idx, bit_idx, word, has_base, lower_mask, base_before;
    uint16_t key;
    uint32_t lo = 0u, hi = 238u;

    if (species > 0x043Fu || form > 31u) {
        return -1;
    }
    mask_tbl = bb2_al4_ptr(0x0220FE74u, 34u * 4u);
    pref_tbl = bb2_al4_ptr(0x0220F75Cu, 34u * 2u);
    alt_tbl = bb2_al4_ptr(0x0220FC98u, 238u * 2u);
    if (mask_tbl == NULL || pref_tbl == NULL || alt_tbl == NULL) {
        return -1;
    }

    word_idx = (uint32_t)species >> 5;
    bit_idx = (uint32_t)species & 31u;
    word = rd32(mask_tbl + word_idx * 4u);
    has_base = (word >> bit_idx) & 1u;
    lower_mask = (bit_idx == 0u) ? 0u : ((1u << bit_idx) - 1u);
    base_before = (uint32_t)rd16(pref_tbl + word_idx * 2u) + popcount32(word & lower_mask);

    key = (uint16_t)(((uint32_t)species << 5) | form);
    while (lo < hi) {
        uint32_t mid = (lo + hi) >> 1;
        uint16_t cur = rd16(alt_tbl + mid * 2u);
        if (cur < key) {
            lo = mid + 1u;
        } else {
            hi = mid;
        }
    }

    if (form == 0u) {
        if (has_base == 0u) {
            return -1;
        }
        return (int32_t)(base_before + lo);
    }
    if (lo >= 238u || rd16(alt_tbl + lo * 2u) != key) {
        return -1;
    }
    return (int32_t)(has_base + base_before + lo);
}

uint8_t bb2_follower_get_sprite_flags(uint32_t sprite_idx)
{
    if (sprite_idx >= 1263u) {
        return 0;
    }
    return bb2_al4_u8(0x0220F7A8u + sprite_idx);
}
