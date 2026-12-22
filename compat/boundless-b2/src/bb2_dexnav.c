#include "bb2_dexnav.h"
#include "bb2_species_ids.h"
#include "bb2_collection.h"
#include "bb2_compat.h"
#include "bb2_ext_save.h"
#include "bb2_overworld.h"
#ifdef __3DS__
#include <nitro_port_otel.h>
#endif

#include "types.h"
#include "constants/items.h"
#include "constants/pokemon.h"
#include "field/actor/actor.h"
#include "field/encounter/encounter.h"
#include "field/encounter/encounter_event_wild_battle.h"
#include "field/encounter/encounter_pokemon_set.h"
#include "field/event/event_data.h"
#include "field/map/map.h"
#include "field/menu/menu_subscreen.h"
#include "field/player/player.h"
#include "field/player/player_state.h"
#include "field/script/script_event.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/gfl_random.h"
#include "gfl/input/input_key.h"
#include "gfl/task/task_gf_overlay.h"
#include "pml/pml_pokemon_party.h"
#include "pml/pml_pokemon_personal.h"
#include "system/game/game_data.h"
#include "system/game/game_event.h"
#include "system/game/game_system.h"
#include "system/save_data/save_data_bag.h"
#include "system/save_data/save_data_pokedex.h"
#include "system/sound/sound_system.h"
#include "system/ui/ui_wipe.h"

#include <string.h>

#define BB2_DEXNAV_MAX_SPECIES_INDEX 0x04FFu
#define BB2_DEXNAV_MAX_COUNT         999u
#define BB2_DEXNAV_OFF_CHAIN_SP      0x0A00u
#define BB2_DEXNAV_OFF_CHAIN_CNT     0x0A02u
#define BB2_DEXNAV_OFF_LAST_SP       0x0A04u
#define BB2_DEXNAV_OFF_LAST_FORM     0x0A06u
#define BB2_DEXNAV_OFF_LAST_MODE     0x0A07u
#define BB2_DEXNAV_OFF_LAST_EGG      0x0A08u

#define BB2_ARCID_DXNV               296u
#define BB2_FILE_DXNV                58u
#define BB2_DXNV_EGG_TABLE_OFF       0x1444u
#define BB2_DXNV_EGG_TABLE_COUNT     0x060Bu
#define BB2_ARCID_EGG_MOVE           124u

#define BB2_DEXNAV_SE_SELECT         0x054Cu
#define BB2_DEXNAV_SE_FAIL           0x0557u
#define BB2_DEXNAV_SE_FLED           0x056Au
#define BB2_DEXNAV_SE_NO_ROOM        0x0558u
#define BB2_DEXNAV_SCRID_BASE        0x27D8u

#define BB2_AL4_PROB_TABLE_ADDR      0x0221543Au

typedef struct {
    uint8_t shiny_rolls;
    uint8_t ha_pct;
    uint8_t item_pct;
    uint8_t egg_pct;
    uint8_t iv0_pct;
    uint8_t iv1_pct;
    uint8_t iv2_pct;
    uint8_t pad[3];
} Bb2DexNavProbTier;

/* Identical fallback to AL4 0x02214586 (6 x 10B) */
static const Bb2DexNavProbTier kFallbackProbTable[6] = {
    { 0,  0,  0, 10, 100,   0,   0, { 0,   5,   0 } }, /* SLv 0-4   */
    { 1,  5, 10, 20,  50,  50,   0, { 0,  10,   0 } }, /* SLv 5-9   */
    { 2, 10, 15, 30,   0, 100,   0, { 0,  25,   0 } }, /* SLv 10-24 */
    { 3, 15, 20, 40,   0,  50,  50, { 0,  50,   0 } }, /* SLv 25-49 */
    { 4, 20, 25, 50,   0,   0, 100, { 0, 100,   0 } }, /* SLv 50-99 */
    { 6, 25, 30, 60,   0,   0,  50, { 50, 37, 133 } }, /* SLv 100+  */
};

static inline uint16_t rd16le(const uint8_t *p)
{
    return (uint16_t)p[0] | (uint16_t)((uint16_t)p[1] << 8);
}

static inline void wr16le(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)(v >> 8);
}

/* ============================================================================
 * Persistent B2DEXNAV Save Buffer Helpers
 * ============================================================================ */

uint16_t bb2_dexnav_get_search_level(uint16_t species)
{
    const uint8_t *buf = bb2_get_dexnav_buf();
    if (buf == NULL || species > BB2_DEXNAV_MAX_SPECIES_INDEX) {
        return 0u;
    }
    return rd16le(buf + (uint32_t)species * 2u);
}

uint16_t bb2_dexnav_get_chain_species(void)
{
    const uint8_t *buf = bb2_get_dexnav_buf();
    return (buf != NULL) ? rd16le(buf + BB2_DEXNAV_OFF_CHAIN_SP) : 0u;
}

uint16_t bb2_dexnav_get_chain_count(void)
{
    const uint8_t *buf = bb2_get_dexnav_buf();
    return (buf != NULL) ? rd16le(buf + BB2_DEXNAV_OFF_CHAIN_CNT) : 0u;
}

void bb2_dexnav_reset_chain(void)
{
    uint8_t *buf = bb2_get_dexnav_buf();
    if (buf != NULL) {
        wr16le(buf + BB2_DEXNAV_OFF_CHAIN_CNT, 0u);
    }
}

uint16_t bb2_dexnav_lookup_egg_move_file(uint16_t species)
{
    uint16_t file_id = 0u;
    if (species == 0u || species >= BB2_DXNV_EGG_TABLE_COUNT) {
        return 0u;
    }
    GFL_ArcSystemReadRange(&file_id, BB2_ARCID_DXNV, BB2_FILE_DXNV,
                           BB2_DXNV_EGG_TABLE_OFF + (uint32_t)species * 2u, 2u);
    return file_id;
}

/* ============================================================================
 * Zone Encounter Table Scanner
 * ============================================================================ */

static void scan_slot_group(const WildEncounterSlot *slots, uint32_t count, uint8_t mode,
                            PokemonDexSave *dex, Bb2DexNavZoneEntry *out, uint32_t *out_count,
                            uint32_t max_entries)
{
    for (uint32_t i = 0u; i < count; i++) {
        uint16_t sp = slots[i].species;
        uint8_t fm = (uint8_t)slots[i].form;
        uint8_t lo = slots[i].minLevel;
        uint8_t hi = slots[i].maxLevel;
        if (sp == 0u) {
            continue;
        }
        if (fm == WILD_ENCOUNTER_FORM_RANDOM) {
            fm = 0u;
        }
        /* Deduplicate within the same mode */
        bool found = false;
        for (uint32_t j = 0u; j < *out_count; j++) {
            if (out[j].species == sp && out[j].form == fm && out[j].mode == mode) {
                if (lo < out[j].min_lv) out[j].min_lv = lo;
                if (hi > out[j].max_lv) out[j].max_lv = hi;
                found = true;
                break;
            }
        }
        if (!found && *out_count < max_entries) {
            Bb2DexNavZoneEntry *e = &out[(*out_count)++];
            e->species = sp;
            e->form = fm;
            e->mode = mode;
            e->min_lv = lo;
            e->max_lv = hi;
            e->caught = (dex != NULL && PokemonDex_IsCaught(dex, sp)) ? 1u : 0u;
            e->seen = (dex != NULL && PokemonDex_IsSeen(dex, sp)) ? 1u : 0u;
        }
    }
}

uint32_t bb2_dexnav_collect_zone_species(GameData *game_data, Bb2DexNavZoneEntry *out, uint32_t max_entries)
{
    uint32_t count = 0u;
    if (game_data == NULL || out == NULL || max_entries == 0u) {
        return 0u;
    }
    EventData *ev_data = GameData_GetEventData(game_data);
    EncounterData *enc = (ev_data != NULL) ? GetEncounterData(ev_data) : NULL;
    if (enc == NULL || !enc->fishingEnable) {
        return 0u;
    }
    PokemonDexSave *dex = GameData_GetPokedex(game_data);

    /* Land: grass, dark grass, rustling grass */
    if (enc->userData[ENCTYPE_GRASS] != 0u) {
        scan_slot_group(enc->grass, 12u, 1u, dex, out, &count, max_entries);
    }
    if (enc->userData[ENCTYPE_GRASS_RARE] != 0u) {
        scan_slot_group(enc->grassRare, 12u, 1u, dex, out, &count, max_entries);
    }
    if (enc->userData[ENCTYPE_GRASS_SHAKING] != 0u) {
        scan_slot_group(enc->grassShaking, 12u, 1u, dex, out, &count, max_entries);
    }
    /* Water: surf, rippling water */
    if (enc->userData[ENCTYPE_SURF] != 0u) {
        scan_slot_group(enc->surf, 5u, 2u, dex, out, &count, max_entries);
    }
    if (enc->userData[ENCTYPE_SURF_RARE] != 0u) {
        scan_slot_group(enc->surfRare, 5u, 2u, dex, out, &count, max_entries);
    }
    return count;
}

bool bb2_dexnav_find_species_in_enc(const EncounterData *enc, uint16_t species, uint8_t form, uint8_t mode,
                                    uint8_t *out_min_lv, uint8_t *out_max_lv)
{
    uint8_t min_lv = 255u;
    uint8_t max_lv = 0u;

    if (enc == NULL || species == 0u || !enc->fishingEnable) {
        return false;
    }

    const WildEncounterSlot *groups[3];
    uint32_t counts[3];
    uint8_t rates[3];
    uint32_t num_groups = 0u;

    if (mode == 1u) {
        groups[0] = enc->grass;        counts[0] = 12u; rates[0] = enc->userData[ENCTYPE_GRASS];
        groups[1] = enc->grassRare;    counts[1] = 12u; rates[1] = enc->userData[ENCTYPE_GRASS_RARE];
        groups[2] = enc->grassShaking; counts[2] = 12u; rates[2] = enc->userData[ENCTYPE_GRASS_SHAKING];
        num_groups = 3u;
    } else if (mode == 2u) {
        groups[0] = enc->surf;         counts[0] = 5u;  rates[0] = enc->userData[ENCTYPE_SURF];
        groups[1] = enc->surfRare;     counts[1] = 5u;  rates[1] = enc->userData[ENCTYPE_SURF_RARE];
        num_groups = 2u;
    } else {
        return false;
    }

    for (uint32_t g = 0u; g < num_groups; g++) {
        if (rates[g] == 0u) {
            continue;
        }
        for (uint32_t i = 0u; i < counts[g]; i++) {
            uint16_t sp = groups[g][i].species;
            uint8_t fm = (uint8_t)groups[g][i].form;
            if (fm == WILD_ENCOUNTER_FORM_RANDOM) {
                fm = 0u;
            }
            if (sp == species && fm == form) {
                if (groups[g][i].minLevel < min_lv) min_lv = groups[g][i].minLevel;
                if (groups[g][i].maxLevel > max_lv) max_lv = groups[g][i].maxLevel;
            }
        }
    }

    if (min_lv <= max_lv) {
        if (out_min_lv != NULL) *out_min_lv = min_lv;
        if (out_max_lv != NULL) *out_max_lv = max_lv;
        return true;
    }
    return false;
}

/* ============================================================================
 * Zone Validation & Subscreen Coordination (AL4 0x022139bc..0x02213cc0)
 * ============================================================================ */

bool bb2_dexnav_is_active_in_current_zone(GameSystem *gsys)
{
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    if (dn->active_mode == 0u || gsys == NULL) {
        return false;
    }
    GameData *gd = GSYS_GetGameData(gsys);
    if (gd == NULL) {
        return false;
    }
    uint16_t cur_zone = PlayerState_GetZoneID(GameData_GetPlayerState(gd));
    return cur_zone == dn->zone_id;
}

uint8_t bb2_dexnav_validate_zone(GameData *game_data)
{
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    if (dn->active_mode == 0u || game_data == NULL) {
        return dn->active_mode;
    }
    uint16_t cur_zone = PlayerState_GetZoneID(GameData_GetPlayerState(game_data));
    if (cur_zone != dn->zone_id) {
        dn->active_mode = 0u;
        dn->status = 1u;
        bb2_dexnav_reset_chain();
        return 0u;
    }
    return dn->active_mode;
}

void bb2_dexnav_ensure_subscreen(Field *field)
{
    if (field == NULL) {
        return;
    }
    FieldSubscreen *sub = Field_GetSubscreen(field);
    if (sub == NULL) {
        return;
    }
    GameSystem *gsys = Field_GetGameSystem(field);
    if (!bb2_dexnav_is_active_in_current_zone(gsys)) {
        return;
    }
    if (!FieldSubscreen_IsReady(sub)) {
        return;
    }
    u32 cur_id = FieldSubscreen_GetScreenID(sub);
    if (cur_id == FIELD_SUBSCREEN_ID_DEFAULT || cur_id == FIELD_SUBSCREEN_ID_BLANK_STANDBY_2) {
        FieldSubscreen_RequestChange(sub, FIELD_SUBSCREEN_ID_DEFAULT);
    }
}

u32 bb2_dexnav_filter_subscreen_id(GameSystem *gsys, u32 requested_mode, u32 resolved_id)
{
    if (gsys == NULL) {
        return resolved_id;
    }
    bool active = bb2_dexnav_is_active_in_current_zone(gsys);

    if (requested_mode == BB2_DEXNAV_SUBSCREEN_ID && !active) {
        return FIELD_SUBSCREEN_ID_DEFAULT;
    }
    if (requested_mode == FIELD_SUBSCREEN_ID_DEFAULT &&
        (resolved_id == FIELD_SUBSCREEN_ID_DEFAULT || resolved_id == FIELD_SUBSCREEN_ID_BLANK_STANDBY_2) &&
        active) {
        return BB2_DEXNAV_SUBSCREEN_ID;
    }
    return resolved_id;
}

/* ============================================================================
 * Encounter Probability Roller (AL4 0x02213fb8 + Collection r26 ORAS/LevelCap)
 * ============================================================================ */

static const Bb2DexNavProbTier *get_prob_tier(uint32_t search_lv)
{
    uint32_t tier = 0u;
    if (search_lv >= 100u)      tier = 5u;
    else if (search_lv >= 50u)  tier = 4u;
    else if (search_lv >= 25u)  tier = 3u;
    else if (search_lv >= 10u)  tier = 2u;
    else if (search_lv >= 5u)   tier = 1u;

    const uint8_t *al4_tbl = bb2_al4_ptr(BB2_AL4_PROB_TABLE_ADDR, 6u * 10u);
    if (al4_tbl != NULL) {
        return (const Bb2DexNavProbTier *)(al4_tbl + tier * 10u);
    }
    return &kFallbackProbTable[tier];
}

void bb2_dexnav_roll_encounter(GameData *game_data)
{
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    uint16_t sp = dn->species;
    uint8_t fm = dn->form;

    uint32_t search_lv = bb2_dexnav_get_search_level(sp);
    uint32_t chain = (bb2_dexnav_get_chain_species() == sp) ? bb2_dexnav_get_chain_count() : 0u;

    /* Next-encounter search level & chain (AL4 0x02213fea..0x02213ffc) */
    uint32_t next_slv = search_lv;
    if (sp <= BB2_DEXNAV_MAX_SPECIES_INDEX && next_slv < BB2_DEXNAV_MAX_COUNT) {
        next_slv++;
    }
    uint32_t next_chain = chain;
    if (next_chain < BB2_DEXNAV_MAX_COUNT) {
        next_chain++;
    }

    /* Level boost: +1 per 5 chain, max +10, capped at 100 and Collection Level Cap */
    uint32_t lv_bonus = next_chain / 5u;
    if (lv_bonus > 10u) {
        lv_bonus = 10u;
    }
    uint32_t range = (dn->max_lv >= dn->min_lv) ? (uint32_t)(dn->max_lv - dn->min_lv + 1u) : 1u;
    uint32_t lv = (uint32_t)dn->min_lv + GFL_RandomLCAlt(range) + lv_bonus;
    if (lv > 100u) {
        lv = 100u;
    }
    dn->rolled_lv = bb2_col_cap_dexnav_level((uint8_t)lv);

    const Bb2DexNavProbTier *t = get_prob_tier(next_slv);

    /* Shiny rolls */
    uint32_t shiny_rolls = t->shiny_rolls;
    if (next_chain >= 100u) {
        shiny_rolls += 12u;
    } else if (next_chain >= 50u) {
        shiny_rolls += 4u;
    }
    dn->rolled_shiny = 0u;
    for (uint32_t r = 0u; r < shiny_rolls; r++) {
        if (GFL_RandomLCAlt(4096u) == 0u) {
            dn->rolled_shiny = 1u;
            break;
        }
    }
    if (dn->rolled_shiny == 0u && bb2_col_is_dexnav_oras()) {
        bool has_charm = false;
        if (game_data != NULL) {
            BagSave *bag = GameData_GetBag(game_data);
            if (bag != NULL) {
                has_charm = BagSave_CheckAmount(bag, ITEM_SHINY_CHARM, 1, 4) != FALSE;
            }
        }
        if (bb2_col_dexnav_oras_shiny_roll(sp, next_chain, has_charm)) {
            dn->rolled_shiny = 1u;
        }
    }

    /* Hidden Ability */
    dn->rolled_ha = 0u;
    if (GFL_RandomLCAlt(100u) < t->ha_pct) {
        if (PML_PersonalGetParamSingle(sp, fm, PERSONAL_ABILITY_HIDDEN) != 0u) {
            dn->rolled_ha = 1u;
        }
    }

    /* Held Item */
    dn->rolled_item = 0u;
    if (GFL_RandomLCAlt(100u) < t->item_pct) {
        for (u32 param = PERSONAL_ITEM_1; param <= PERSONAL_ITEM_3; param++) {
            u32 it = PML_PersonalGetParamSingle(sp, fm, param);
            if (it != 0u) {
                dn->rolled_item = (uint16_t)it;
                break;
            }
        }
    }

    /* Guaranteed 31 IV count (0..3) */
    uint32_t iv_roll = GFL_RandomLCAlt(100u);
    uint8_t perf_ivs = 0u;
    if (iv_roll < t->iv0_pct) {
        perf_ivs = 0u;
    } else if (iv_roll < (uint32_t)t->iv0_pct + t->iv1_pct) {
        perf_ivs = 1u;
    } else if (iv_roll < (uint32_t)t->iv0_pct + t->iv1_pct + t->iv2_pct) {
        perf_ivs = 2u;
    } else {
        perf_ivs = 3u;
    }
    dn->rolled_perfect_ivs = perf_ivs;

    /* Egg Move */
    dn->rolled_egg_move = 0u;
    if (dn->egg_move_file != 0u && GFL_RandomLCAlt(100u) < t->egg_pct) {
        uint16_t move_cnt = 0u;
        GFL_ArcSystemReadRange(&move_cnt, BB2_ARCID_EGG_MOVE, dn->egg_move_file, 0u, 2u);
        if (move_cnt > 0u) {
            uint16_t idx = (uint16_t)(GFL_RandomLCAlt(move_cnt) + 1u);
            uint16_t mv = 0u;
            GFL_ArcSystemReadRange(&mv, BB2_ARCID_EGG_MOVE, dn->egg_move_file, (uint32_t)idx * 2u, 2u);
            dn->rolled_egg_move = mv;
        }
    }

    /* Regular Ability Slot (1 or 2 when not HA and species has Ability 2) */
    dn->rolled_ability_slot = 0u;
    if (dn->rolled_ha == 0u) {
        if (PML_PersonalGetParamSingle(sp, fm, PERSONAL_ABILITY_2) != 0u) {
            dn->rolled_ability_slot = (uint8_t)(GFL_RandomLCAlt(2u) + 1u);
        }
    }

    dn->rolled = 1u;
}

/* ============================================================================
 * Spot Spawning & Phenomenon Hooks (AL4 0x02213d60, 0x02213e6c, 0x022141cc)
 * ============================================================================ */

void bb2_dexnav_update_phenomenon(EncounterSystem *enc_sys)
{
    if (enc_sys == NULL) {
        return;
    }
    uint8_t mode = bb2_dexnav_validate_zone(enc_sys->gameData);
    if (mode == 0u) {
        UpdatePhenomenon(enc_sys);
        return;
    }
    BB2_EffectEncounter_ForceDexNavUpdate(enc_sys, mode);
}

static GameEvent *trigger_dexnav_status_script(EncounterSystem *enc_sys, uint8_t status)
{
    u32 se = (status == 1u) ? BB2_DEXNAV_SE_FLED : BB2_DEXNAV_SE_NO_ROOM;
    GFL_SoundSEPlay(se);
    return EventScriptCall_Create(enc_sys->gsys, (u16)(BB2_DEXNAV_SCRID_BASE + status), NULL,
                                  Field_GetHeapID(enc_sys->field));
}

static GameEvent *call_phenomenon_masked(EncounterSystem *enc_sys)
{
    EncounterState *es = GameData_GetEncounterState(enc_sys->gameData);
    u8 saved_kind = es->rareSpot.kind;
    if (saved_kind == 4u || saved_kind == 7u) {
        /* Mask Dust Cloud / Flying Shadow so DexNav spot ALWAYS triggers a wild battle, never an item */
        es->rareSpot.kind = 0u;
    }
    GameEvent *ev = CreateRandomPhenomenonEvent(enc_sys);
    es->rareSpot.kind = saved_kind;
    return ev;
}

GameEvent *bb2_dexnav_check_phenomenon_event(EncounterSystem *enc_sys)
{
    if (enc_sys == NULL) {
        return NULL;
    }
    uint8_t mode = bb2_dexnav_validate_zone(enc_sys->gameData);
    if (mode == 0u) {
        return CreateRandomPhenomenonEvent(enc_sys);
    }

    Bb2DexNavState *dn = bb2_dexnav_get_state();
    EncounterState *es = GameData_GetEncounterState(enc_sys->gameData);
    EncounterData *enc = enc_sys->encounterData;
    int target_type = (mode == 1u) ? ENCTYPE_GRASS_SHAKING : ENCTYPE_SURF_RARE;

    if (es->rareSpot.active) {
        GridPosition gpos;
        FieldActor_GetGPosition(FieldPlayer_GetActor(Field_GetPlayer(enc_sys->field)), &gpos);
        int dx = (int)gpos.x - (int)es->rareSpot.x;
        int dz = (int)gpos.z - (int)es->rareSpot.z;
        if (dx < 0) dx = -dx;
        if (dz < 0) dz = -dz;
        int dist = (dx >= dz) ? dx : dz;

        if (dist != 0) {
            if (dn->step_timer == 0u || --dn->step_timer == 0u) {
                EncounterSystem_CancelPhenomenon(enc_sys);
                dn->active_mode = 0u;
                dn->status = 1u;
                bb2_dexnav_reset_chain();
                return trigger_dexnav_status_script(enc_sys, 1u);
            }
        }
    } else {
        if (dn->pending_spawn == 0u && dn->grace_steps == 0u) {
            dn->active_mode = 0u;
            dn->status = 2u;
            return trigger_dexnav_status_script(enc_sys, 2u);
        }
    }

    /* If the zone lacks shaking/rippling encounter slots, temporarily mirror normal grass/surf slots */
    if (enc != NULL && enc->userData[target_type] == 0u) {
        WildEncounterSlot backup[12];
        WildEncounterSlot *dst = (mode == 1u) ? enc->grassShaking : enc->surfRare;
        const WildEncounterSlot *src = (mode == 1u) ? enc->grass : enc->surf;
        uint32_t cnt = (mode == 1u) ? 12u : 5u;

        memcpy(backup, dst, cnt * sizeof(WildEncounterSlot));
        memcpy(dst, src, cnt * sizeof(WildEncounterSlot));
        enc->userData[target_type] = 1u;

        GameEvent *ev = call_phenomenon_masked(enc_sys);

        enc->userData[target_type] = 0u;
        memcpy(dst, backup, cnt * sizeof(WildEncounterSlot));
        return ev;
    }

    return call_phenomenon_masked(enc_sys);
}

void bb2_dexnav_start_search_spot(Field *field, EncounterSystem *enc_sys)
{
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    uint8_t *buf = bb2_get_dexnav_buf();

    if (buf != NULL) {
        wr16le(buf + BB2_DEXNAV_OFF_LAST_SP, dn->species);
        buf[BB2_DEXNAV_OFF_LAST_FORM] = dn->form;
        buf[BB2_DEXNAV_OFF_LAST_MODE] = dn->last_mode;
        wr16le(buf + BB2_DEXNAV_OFF_LAST_EGG, dn->egg_move_file);
    }

    dn->pending_spawn = 0u;
    bb2_dexnav_roll_encounter((enc_sys != NULL) ? enc_sys->gameData : NULL);
#ifdef __3DS__
    {
        NitroOtelAttr attrs[4];
        uint16_t nationalDex = bb2_rom_species_to_national_dex(dn->species);
        NitroOtel_AttrStr(&attrs[0], "game.dexnav.event", "search_start");
        NitroOtel_AttrInt(&attrs[1], "game.pokemon.species", (int64_t)nationalDex);
        NitroOtel_AttrInt(&attrs[2], "game.pokemon.form", (int64_t)dn->form);
        NitroOtel_AttrInt(&attrs[3], "game.pokemon.level", (int64_t)dn->rolled_lv);
        NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_DEBUG, "game.dexnav", attrs, 4u,
                                "dexnav search spot species=%u form=%u lv=%u",
                                (unsigned)nationalDex, (unsigned)dn->form, (unsigned)dn->rolled_lv);
    }
#endif

    /* AL4 0x022141fc: strh 0x0314 -> step_timer=20 (0x14), grace_steps=3 (0x03) */
    dn->step_timer = 20u;
    dn->grace_steps = 3u;

    if (enc_sys != NULL) {
        bb2_dexnav_update_phenomenon(enc_sys);
    }
    if (field != NULL) {
        bb2_dexnav_ensure_subscreen(field);
    }
}

void bb2_dexnav_on_app_exit(void *unused)
{
    (void)unused;
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    GameSystem *gsys = (GameSystem *)dn->saved_gsys;
    if (gsys == NULL) {
        return;
    }
    Field *field = GSYS_GetField(gsys);
    if (field == NULL) {
        return;
    }
    EncounterSystem *enc_sys = Field_GetEncounterSystem(field);
    if (enc_sys == NULL) {
        return;
    }
    if (dn->active_mode == 0u || dn->pending_spawn == 0u) {
        return;
    }
    bb2_dexnav_start_search_spot(field, enc_sys);
}

/* ============================================================================
 * Overworld Frame Check: Battle Return, Zone Check, R Quick Re-Search (AL4 0x02214224)
 * ============================================================================ */

void bb2_dexnav_on_field_check(GameSystem *gsys, Field *field, u32 pressed_keys)
{
    if (gsys == NULL || field == NULL) {
        return;
    }
    GameData *gd = GSYS_GetGameData(gsys);
    if (gd == NULL) {
        return;
    }
    Bb2DexNavState *dn = bb2_dexnav_get_state();

    /* Post-battle chain resolution */
    if (dn->in_battle_flag != 0u) {
        dn->in_battle_flag = 0u;
        u32 battle_res = GameData_GetLastBattleResult(gd);
        if (battle_res == 3u) {
            /* Player ran away */
            bb2_dexnav_reset_chain();
            dn->status = 3u;
        } else if (battle_res == 0u) {
            /* Loss / non-victory */
            bb2_dexnav_reset_chain();
        }
    }

    bb2_dexnav_validate_zone(gd);

    /* R button quick re-search when no search is currently active */
    if ((pressed_keys & PAD_BUTTON_R) != 0u && dn->active_mode == 0u) {
        if (dn->species == 0u) {
            const uint8_t *buf = bb2_get_dexnav_buf();
            if (buf != NULL) {
                uint16_t last_sp = rd16le(buf + BB2_DEXNAV_OFF_LAST_SP);
                if (last_sp != 0u) {
                    dn->species = last_sp;
                    dn->form = buf[BB2_DEXNAV_OFF_LAST_FORM];
                    dn->last_mode = buf[BB2_DEXNAV_OFF_LAST_MODE];
                    dn->egg_move_file = rd16le(buf + BB2_DEXNAV_OFF_LAST_EGG);
                }
            }
        }
        if (dn->species != 0u) {
            EncounterSystem *enc_sys = Field_GetEncounterSystem(field);
            if (enc_sys != NULL && GFL_WipeIsFinished()) {
                EventData *ev_data = GameData_GetEventData(gd);
                EncounterData *enc = (ev_data != NULL) ? GetEncounterData(ev_data) : NULL;
                uint8_t mode = (dn->last_mode == 2u) ? 2u : 1u;
                uint8_t min_lv = 0u, max_lv = 0u;
                bool ok = bb2_dexnav_find_species_in_enc(enc, dn->species, dn->form, mode, &min_lv, &max_lv);
                if (!ok) {
                    mode = (uint8_t)(3u - mode);
                    ok = bb2_dexnav_find_species_in_enc(enc, dn->species, dn->form, mode, &min_lv, &max_lv);
                }
                if (ok) {
                    dn->min_lv = min_lv;
                    dn->max_lv = max_lv;
                    dn->active_mode = mode;
                    dn->last_mode = mode;
                    dn->zone_id = PlayerState_GetZoneID(GameData_GetPlayerState(gd));
                    dn->status = 0u;
                    GFL_SoundSEPlay(BB2_DEXNAV_SE_SELECT);
                    bb2_dexnav_start_search_spot(field, enc_sys);
                } else {
                    GFL_SoundSEPlay(BB2_DEXNAV_SE_FAIL);
                }
            }
        }
    }

    bb2_dexnav_ensure_subscreen(field);
}

/* ============================================================================
 * Wild Encounter Injection Hooks (AL4 0x0221446c, 0x0221438c, 0x02214424)
 * ============================================================================ */

void bb2_dexnav_on_gen_wilds(const EncounterManager *manager, WildPkmParam *params, int count)
{
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    dn->pending_param = NULL;
    dn->in_battle_flag = 0u;

    if (count == 0 || manager == NULL || params == NULL) {
        return;
    }
    uint8_t mode = bb2_dexnav_validate_zone(manager->gameData);
    if (mode == 0u || manager->mode != ENCOUNTER_MODE_EFFECT) {
        return;
    }
    int expected_type = (mode == 1u) ? ENCTYPE_GRASS_SHAKING : ENCTYPE_SURF_RARE;
    if (manager->encounterType != expected_type) {
        return;
    }
    if (count == 1 && GameData_CheckPairFlag(manager->gameData)) {
        return;
    }

    if (dn->rolled == 0u) {
        bb2_dexnav_roll_encounter(manager->gameData);
    }

    uint16_t sp = dn->species;
    uint8_t *buf = bb2_get_dexnav_buf();
    if (buf != NULL) {
        if (sp <= BB2_DEXNAV_MAX_SPECIES_INDEX) {
            uint16_t slv = rd16le(buf + (uint32_t)sp * 2u);
            if (slv < BB2_DEXNAV_MAX_COUNT) {
                wr16le(buf + (uint32_t)sp * 2u, (uint16_t)(slv + 1u));
            }
        }
        uint16_t cur_chain_sp = rd16le(buf + BB2_DEXNAV_OFF_CHAIN_SP);
        if (cur_chain_sp != sp) {
            wr16le(buf + BB2_DEXNAV_OFF_CHAIN_SP, sp);
            wr16le(buf + BB2_DEXNAV_OFF_CHAIN_CNT, 0u);
        }
        uint16_t ch = rd16le(buf + BB2_DEXNAV_OFF_CHAIN_CNT);
        if (ch < BB2_DEXNAV_MAX_COUNT) {
            wr16le(buf + BB2_DEXNAV_OFF_CHAIN_CNT, (uint16_t)(ch + 1u));
        }
    }

    params[0].species = sp;
    params[0].item = dn->rolled_item;
    params[0].level = dn->rolled_lv;
    params[0].form = dn->form;
    if (dn->rolled_shiny != 0u) {
        params[0].shinyLock = WILD_SHINY_FORCED;
    }
    if (dn->rolled_ha != 0u) {
        params[0].hiddenAbility = TRUE;
    }

    if (dn->rolled_egg_move != 0u || dn->rolled_perfect_ivs != 0u || dn->rolled_ability_slot != 0u) {
        dn->pending_param = &params[0];
        dn->pending_species = sp;
        dn->pending_egg_move = dn->rolled_egg_move;
        dn->pending_perfect_ivs = dn->rolled_perfect_ivs;
        dn->pending_ability_slot = dn->rolled_ability_slot;
    }

    dn->rolled = 0u;
    dn->in_battle_flag = 1u;
    dn->active_mode = 0u;
#ifdef __3DS__
    {
        NitroOtelAttr attrs[6];
        uint16_t nationalDex = bb2_rom_species_to_national_dex(sp);
        uint16_t chain = (buf != NULL) ? rd16le(buf + BB2_DEXNAV_OFF_CHAIN_CNT) : 0u;
        NitroOtel_AttrStr(&attrs[0], "game.dexnav.event", "encounter");
        NitroOtel_AttrInt(&attrs[1], "game.pokemon.species", (int64_t)nationalDex);
        NitroOtel_AttrInt(&attrs[2], "game.pokemon.level", (int64_t)dn->rolled_lv);
        NitroOtel_AttrInt(&attrs[3], "game.dexnav.chain", (int64_t)chain);
        NitroOtel_AttrBool(&attrs[4], "game.pokemon.shiny", dn->rolled_shiny ? 1 : 0);
        NitroOtel_AttrBool(&attrs[5], "game.dexnav.hidden_ability", dn->rolled_ha ? 1 : 0);
        NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_DEBUG, "game.dexnav", attrs, 6u,
                                "dexnav encounter species=%u lv=%u chain=%u shiny=%u ha=%u",
                                (unsigned)nationalDex, (unsigned)dn->rolled_lv, (unsigned)chain,
                                dn->rolled_shiny ? 1u : 0u, dn->rolled_ha ? 1u : 0u);
    }
#endif
}

void bb2_dexnav_on_create_wild_pkm(PartyPkm *pkm, WildPkmParam *param)
{
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    if (pkm == NULL || param == NULL || dn->pending_param != (void *)param ||
        param->species != dn->pending_species) {
        return;
    }

    if (dn->pending_egg_move != 0u) {
        if (PokemonParty_LearnMove(pkm, dn->pending_egg_move) == 0xFFFFu) {
            PokemonParty_SetMove(pkm, dn->pending_egg_move, 0u);
        }
    }

    uint32_t used_mask = 0u;
    for (uint8_t i = 0u; i < dn->pending_perfect_ivs && i < 6u; i++) {
        uint32_t stat;
        do {
            stat = GFL_RandomLCAlt(6u);
        } while ((used_mask & (1u << stat)) != 0u);
        used_mask |= (1u << stat);
        PokemonParty_SetParam(pkm, PKM_PARAM_IV_HP + stat, 31u);
    }

    PokemonParty_RecalcStats(pkm);
    dn->pending_param = NULL;
}

u32 bb2_dexnav_filter_wild_pid(u32 pid, WildPkmParam *param)
{
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    if (dn->pending_ability_slot == 0u || param == NULL ||
        dn->pending_param != (void *)param || param->species != dn->pending_species) {
        return pid;
    }
    if (dn->pending_ability_slot == 2u) {
        return pid | 0x00010000u;
    }
    return pid & ~0x00010000u;
}

/* ============================================================================
 * Event Launcher (replaces BB2_EventFieldDexNavStub_Callback for eventId == 7)
 * ============================================================================ */

GameEvent *bb2_dexnav_create_open_event(GameSystem *gsys, Field *field)
{
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    dn->saved_gsys = gsys;
    return EventFieldSubprocessTransition_CreateWithCallback(
        gsys, field, OVERLAY_NONE, &kBb2DexNavProcFunctions, gsys, bb2_dexnav_on_app_exit, NULL);
}
