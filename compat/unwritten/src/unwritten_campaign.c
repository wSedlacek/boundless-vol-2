#include "unwritten_campaign.h"
#include "unwritten_dragon_branch.h"
#include "unwritten_fracture.h"
#include "unwritten_reunion.h"
#include "unwritten_save_timeskip.h"
#include "unwritten_ui_events.h"
#include "constants/arc.h"
#include "constants/flags.h"
#include "constants/items.h"
#include "field/map/map.h"
#include "field/menu/menu_subscreen.h"
#include "field/script/script.h"
#include "field/field_grid.h"
#include "field/player/player.h"
#include "field/player/player_state.h"
#include "gfl/heap/heap.h"
#include "gfl/gfl_random.h"
#include "gfl/archive/archive_arc_tool.h"
#include "system/save_data/save_data_player.h"
#include "constants/sound.h"
#include "nnsys/snd.h"
#include "constants/text_banks.h"
#include "bb2_battle.h"
#include "bb2_compat.h"
#include "bb2_collection.h"
#include "bb2_ext_save.h"
#include "bb2_nuzlocke.h"
#include "bb2_pml.h"
#include "bb2_ui.h"
#include "battle/battle_pokemon_param.h"
#include "battle/battle_result.h"
#include "constants/pokemon.h"
#include "constants/vars.h"
#include "demo/ending/ending_staff_roll.h"
#include "demo/ending/ending_the_end.h"
#include "demo/title/title_game_start.h"
#include "gfl/save/save_backup_system.h"
#include "nitro/mi.h"
#include "nitro/os.h"
#include "nitro/rtc.h"
#include "pml/pml_pokemon_party.h"
#include "pml/pml_pokemon_personal.h"
#include "pml/pml_trainer_tool.h"
#include "system/battle/battle_setup.h"
#include "system/game/game_data.h"
#include "system/game/game_rtc.h"
#include "system/game/game_event.h"
#include "system/game/game_event_work.h"
#include "system/game/game_field_event.h"
#include "system/game/game_system.h"
#include "system/net/net_game_comm.h"
#ifdef __3DS__
#include <nitro_port_otel.h>
#endif
#include "system/player/player_my_status.h"
#include "system/save_data/save_data_bag.h"
#include "system/save_data/save_data_box.h"
#include "system/save_data/save_data_pokedex.h"
#include "system/save_data/save_data_save_control.h"
#include "system/save_data/save_data_trainer_game_info.h"
#include "system/save_data/save_data_trainer_data.h"
#include "system/zone/zone_data.h"
#include "system/sound/sound_system.h"
#include "system/ui/ui_key_info.h"
#include "system/ui/ui_word_set.h"

#include <string.h>

#ifdef SDK_PORT_3DS
extern void NitroPort_Log(const char *fmt, ...);
#else
static void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
#endif

static uint8_t sUnwrittenPendingNewGameEra = UNWRITTEN_ERA_BW1;

void unwritten_campaign_set_boot_era_override(uint8_t era)
{
    unwritten_campaign_set_pending_new_game_era(era);
}

void unwritten_campaign_set_pending_new_game_era(uint8_t era)
{
    if (era == UNWRITTEN_ERA_BW1 || era == UNWRITTEN_ERA_BW2) {
        sUnwrittenPendingNewGameEra = era;
    }
}

uint8_t unwritten_campaign_get_pending_new_game_era(void)
{
    return sUnwrittenPendingNewGameEra;
}

void unwritten_campaign_select_new_game_era(uint8_t era)
{
    unwritten_save_start_campaign();
    unwritten_set_active_era(era);
    unwritten_save_set_campaign_stage(era == UNWRITTEN_ERA_BW1 ? UNWRITTEN_STAGE_ACT1 : UNWRITTEN_STAGE_ACT2);
    if (era == UNWRITTEN_ERA_BW2) {
        /* Order 2 (Act II first): 50/50 coin flip decides Black 2 vs. White 2 at game creation. */
        u64 tick = OS_GetTick();
        uint32_t entropy = (uint32_t)(tick ^ (tick >> 17) ^ (tick >> 33));
        uint8_t dragon = unwritten_save_roll_act2_dragon_coinflip(entropy);
        NitroPort_Log("[unwritten] Order 2 Act II dragon coin flip: %s\n",
                      dragon == UNWRITTEN_ACT2_DRAGON_WHITE2 ? "White 2 (White Kyurem)" : "Black 2 (Black Kyurem)");
    } else {
        unwritten_save_set_act2_dragon_version(UNWRITTEN_ACT2_DRAGON_UNSET);
    }
    NitroPort_Log("[unwritten] New Game era selected: %s (start_zone=%u)\n",
                  era == UNWRITTEN_ERA_BW1 ? "BW1 Prologue" : "BW2 Story",
                  era == UNWRITTEN_ERA_BW1 ? (unsigned)UNWRITTEN_BW1_START_ZONE : 0u);
}

void unwritten_campaign_apply_era_protagonist(void)
{
    bb2_set_alt_style(unwritten_playing_hilbert() ? 2u : 0u);
}

void unwritten_campaign_prepare_act_intro(SaveControl *save, Config *config)
{
    TrainerDataSave *trainer = getTrainerDataBlkAddress(save);
    u8 scene = unwritten_save_get_state()->bw2_intro_pending;
    if (scene == UNWRITTEN_SCENE_TWO_YEARS_LATER || scene == UNWRITTEN_SCENE_MEMORIES) {
        // A new trainer inherits shared options, but starts with their own gender default.
        bb2_col_set_color_theme_to_cfg(config, 0);
    } else {
        // Rosa's checkpoint has replaced the trainer block since the intro copied Config.
        setTrainerGender(&trainer->playerInfo, GENDER_FEMALE);
        initConfig(&trainer->config, config);
    }
    bb2_col_sync_themes_from_cfg(config);
}

bool unwritten_campaign_load_new_game_spawn(ZoneSpawnInfo *spawn)
{
    if (!unwritten_is_bw1_era()) {
        return false;
    }
    LoadZoneSpawnInfoCheckRail(spawn, (u16)UNWRITTEN_BW1_START_ZONE);
    NitroPort_Log("[unwritten] Spawning New Game in BW1 Nuvema Bedroom (zone=%u)\n",
                  (unsigned)UNWRITTEN_BW1_START_ZONE);
    return true;
}

u16 unwritten_relocate_bw1_zone_if_needed(u16 zoneId)
{
    if (unwritten_map_is_past() && zoneId < UNWRITTEN_BW1_ZONE_COUNT) {
        return (u16)(zoneId + UNWRITTEN_BW1_ZONE_BASE);
    }
    return zoneId;
}

/*
 * BW1 zones keep Black 2's zone numbering, except these: the place differs (Cold Storage became
 * the PWT, a Route 10 zone the Badge Check Ruins, ...) or Black 2 leaves the zone without BW1's
 * wild Pokemon (Relic Castle's and Victory Road's BW1 floors). build_unwritten_pak.py rebuilds this
 * list from both cartridges and fails if it drifts.
 */
static const u16 kBw1OnlyPlaceZones[] = {
    57u,  96u,  162u, 163u, 164u, 165u, 166u, 167u, 168u, 169u, 170u, 171u, 172u, 173u, 174u, 177u, 179u,
    183u, 184u, 185u, 186u, 187u, 188u, 189u, 190u, 191u, 192u, 193u, 214u, 215u, 216u, 217u, 218u, 219u,
    220u, 221u, 222u, 223u, 224u, 225u, 226u, 227u, 229u, 352u, 353u, 354u, 355u, 356u, 358u, 414u,
};

/* Act I's zones that run on rails: {BW1 zone, rail header, whether Fly arrives on the rail}. build_unwritten_pak.py
 * adds the headers and fails if this differs from Black's table. */
static const struct { u16 zone; u8 header, flyByRail; } kBw1Rails[] = {
    {28, 1, 1}, {249, 28, 1}, {30, 2, 0}, {214, 27, 1}, {338, 20, 0},
    {339, 21, 0}, {340, 22, 0}, {341, 23, 0}, {114, 5, 0}, {209, 13, 1},
    {211, 14, 1}, {66, 4, 1}, {121, 25, 0}, {241, 16, 1}, {242, 16, 1},
    {243, 16, 1}, {244, 16, 1}, {36, 3, 1}, {255, 18, 0}, {137, 26, 0},
};

u32 unwritten_bw1_rail_header(u16 zone, bool *flyByRail)
{
    for (unsigned i = 0; i < sizeof(kBw1Rails) / sizeof(kBw1Rails[0]); ++i) {
        if (zone == UNWRITTEN_BW1_ZONE_BASE + kBw1Rails[i].zone) {
            if (flyByRail) *flyByRail = kBw1Rails[i].flyByRail;
            return kBw1Rails[i].header;
        }
    }
    if (flyByRail) *flyByRail = false;
    return UNWRITTEN_RAIL_NONE;
}

u32 unwritten_bb2_equivalent_zone(u32 zoneId)
{
    if (!UNWRITTEN_IS_BW1_ZONE(zoneId)) {
        return zoneId;
    }
    zoneId -= UNWRITTEN_BW1_ZONE_BASE;
    for (u32 i = 0u; i < (u32)(sizeof(kBw1OnlyPlaceZones) / sizeof(kBw1OnlyPlaceZones[0])); i++) {
        if (kBw1OnlyPlaceZones[i] == zoneId) {
            return UNWRITTEN_NO_BB2_ZONE;
        }
    }
    return zoneId;
}

u16 unwritten_bb2_battle_bg_zone(u16 zoneId)
{
    u32 bb2Zone = unwritten_bb2_equivalent_zone(zoneId);
    if (bb2Zone == UNWRITTEN_NO_BB2_ZONE || GetZoneBattleBGID(zoneId) != GetZoneBattleBGID((u16)bb2Zone)) {
        return zoneId;
    }
    return (u16)bb2Zone;
}

u16 unwritten_relocate_bw1_trainer_if_needed(u16 trainerId)
{
    if (unwritten_is_bw1_era() && trainerId > 0u && trainerId < UNWRITTEN_BW1_TRAINER_COUNT) {
        return (u16)(trainerId + UNWRITTEN_BW1_TRAINER_BASE);
    }
    return trainerId;
}

u16 unwritten_remap_bw1_bgm_if_needed(u16 bgmId)
{
    if (!unwritten_is_bw1_era()) {
        return bgmId;
    }
    /* Exact BW1 -> Unwritten SDAT BGM ID remaps (27 BW1-only tracks imported at 3020..3046). */
    switch (bgmId) {
    case 0x0406u: return 3020u;   /* SEQ_BGM_C_05 (BW1 Driftveil City) */
    case 0x0427u: return 3021u;   /* SEQ_BGM_GYM_C05 */
    case 0x042Fu: return 3022u;   /* SEQ_BGM_PALACE2 */
    case 0x0430u: return 0x042Fu; /* SEQ_BGM_UNITED_NATIONS */
    case 0x0431u: return 0x0430u; /* SEQ_BGM_POKEMON_LEAGUE */
    case 0x0432u: return 0x0431u; /* SEQ_BGM_POKEMON_LEAGUE2 */
    case 0x0433u: return 3023u;   /* SEQ_BGM_N_CASTLE_BRIDGE */
    case 0x0434u: return 3024u;   /* SEQ_BGM_N_CASTLE */
    case 0x0435u: return 0x0433u; /* SEQ_BGM_D_01 */
    case 0x0436u: return 0x0434u; /* SEQ_BGM_D_02 */
    case 0x0437u: return 0x0435u; /* SEQ_BGM_D_03 */
    case 0x0438u: return 0x0436u; /* SEQ_BGM_D_04 */
    case 0x0439u: return 0x0437u; /* SEQ_BGM_D_05 */
    case 0x043Au: return 0x0438u; /* SEQ_BGM_D_06 */
    case 0x043Bu: return 3025u;   /* SEQ_BGM_D_07 */
    case 0x043Cu: return 0x0439u; /* SEQ_BGM_D_CHAMPROAD */
    case 0x043Du: return 3026u;   /* SEQ_BGM_E_TSURETEKE1 */
    case 0x043Fu: return 3027u;   /* SEQ_BGM_E_RIVAL (BW1 Cheren) */
    case 0x0440u: return 3028u;   /* SEQ_BGM_E_SUPPORT (BW1 Bianca) */
    case 0x0443u: return 0x04F2u; /* SEQ_BGM_E_PLASMA */
    case 0x0444u: return 3029u;   /* SEQ_BGM_E_N */
    case 0x0445u: return 0x0444u; /* SEQ_BGM_E_SAGE */
    case 0x0446u: return 3030u;   /* SEQ_BGM_E_G_CIS */
    case 0x0447u: return 3031u;   /* SEQ_BGM_E_GL_UNION */
    case 0x0448u: return 0x0446u; /* SEQ_BGM_E_INISHIE */
    case 0x0449u: return 0x0447u; /* SEQ_BGM_E_EMOTION */
    case 0x044Au: return 3032u;   /* SEQ_BGM_E_TROUBLE */
    case 0x044Bu: return 3033u;   /* SEQ_BGM_E_LAST */
    case 0x044Cu: return 3034u;   /* SEQ_BGM_E_HANDSOME */
    case 0x044Eu: return 3035u;   /* SEQ_BGM_E_OPENING */
    case 0x0450u: return 3036u;   /* SEQ_BGM_E_N_CASTLE */
    case 0x0451u: return 0x048Eu; /* SEQ_BGM_E_LEGEND_BORN_B */
    case 0x0452u: return 0x048Fu; /* SEQ_BGM_E_LEGEND_BORN_W */
    case 0x0467u: return 3037u;   /* SEQ_BGM_EYE_PLASMA */
    case 0x046Eu: return 3038u;   /* SEQ_BGM_VS_PLASMA */
    case 0x0471u: return 3039u;   /* SEQ_BGM_VS_N */
    case 0x0472u: return 3040u;   /* SEQ_BGM_VS_N_2 (Final N Battle) */
    case 0x0473u: return 3041u;   /* SEQ_BGM_VS_G_CIS (BW1 Ghetsis!) */
    case 0x0489u: return 3042u;   /* SEQ_BGM_E_FRIEND (Cheren & Bianca) */
    case 0x048Au: return 3043u;   /* SEQ_BGM_E_SOUND_DESIGNER */
    case 0x048Eu: return 3044u;   /* SEQ_BGM_E_LEGEND_COME_B */
    case 0x048Fu: return 3045u;   /* SEQ_BGM_E_LEGEND_COME_W */
    case 0x0492u: return 3046u;   /* SEQ_BGM_N_ROOM */
    default: return bgmId;
    }
}

bool unwritten_remap_bw1_demo3d_if_needed(u16 *demoIdInOut)
{
    if (!unwritten_is_bw1_era() || demoIdInOut == NULL) {
        return true;
    }
    switch (*demoIdInOut) {
    case 1u: /* Royal Unova Cruise */
    case 2u: /* Liberty Pier Boat */
    case 3u: /* Nimbasa Ferris Wheel */
    case 4u: /* Castelia Ferry */
        return true;
    case 8u: /* N departing on Reshiram/Zekrom -> BW2 retained BW1 Epilogue at 6 */
        *demoIdInOut = 6u;
        return true;
    case 9u:
    case 11u:
    case 14u: /* Reshiram awakening -> BW2 retained BW1 Legend Born B at 8 */
        *demoIdInOut = 8u;
        return true;
    case 10u:
    case 12u:
    case 13u: /* Zekrom awakening -> BW2 retained BW1 Legend Born W at 9 */
        *demoIdInOut = 9u;
        return true;
    default:
        /* Skip removed BW1-only demos so BW2 cutscenes (e.g. Plasma Frigate) never play in BW1. */
        return false;
    }
}

static fx16 sUnwrittenBw1Slopes[UNWRITTEN_BW1_SLOPE_TABLE_COUNT * 3u];
static fx32 sUnwrittenBw1Offsets[UNWRITTEN_BW1_OFFSET_TABLE_COUNT];
static u32 sUnwrittenBw1SlopeCount = 0u;
static u32 sUnwrittenBw1OffsetCount = 0u;
static bool sUnwrittenBw1HeightsReady = false;

bool unwritten_bw1_heights_load(const uint8_t *buf, size_t len)
{
    if (buf == NULL || len < 12u) {
        return false;
    }
    if (buf[0] != 'U' || buf[1] != 'W' || buf[2] != 'H' || buf[3] != 'T') {
        return false;
    }
    u32 sc = (u32)buf[4] | ((u32)buf[5] << 8) | ((u32)buf[6] << 16) | ((u32)buf[7] << 24);
    u32 oc = (u32)buf[8] | ((u32)buf[9] << 8) | ((u32)buf[10] << 16) | ((u32)buf[11] << 24);
    if (sc == 0u || oc == 0u || sc > UNWRITTEN_BW1_SLOPE_TABLE_COUNT || oc > UNWRITTEN_BW1_OFFSET_TABLE_COUNT) {
        return false;
    }
    size_t slope_bytes = (size_t)sc * 6u;
    size_t offset_bytes = (size_t)oc * 4u;
    if (len < 12u + slope_bytes + offset_bytes) {
        return false;
    }
    memcpy(sUnwrittenBw1Slopes, buf + 12u, slope_bytes);
    memcpy(sUnwrittenBw1Offsets, buf + 12u + slope_bytes, offset_bytes);
    sUnwrittenBw1SlopeCount = sc;
    sUnwrittenBw1OffsetCount = oc;
    sUnwrittenBw1HeightsReady = true;
    NitroPort_Log("[unwritten] loaded BW1 terrain height tables: %u slopes, %u offsets\n",
                  (unsigned)sc, (unsigned)oc);
    return true;
}

bool unwritten_bw1_heights_ready(void)
{
    return sUnwrittenBw1HeightsReady;
}

const fx16 *unwritten_bw1_get_slope_table(u32 *out_count)
{
    if (out_count != NULL) {
        *out_count = sUnwrittenBw1SlopeCount;
    }
    return sUnwrittenBw1Slopes;
}

const fx32 *unwritten_bw1_get_offset_table(u32 *out_count)
{
    if (out_count != NULL) {
        *out_count = sUnwrittenBw1OffsetCount;
    }
    return sUnwrittenBw1Offsets;
}

bool unwritten_compat_verify_romfs(const char *compat_version_txt, char *err_buf, size_t err_buf_len)
{
#ifdef __3DS__
    NitroPort_OtelSetBuildVariant("unwritten");
#endif
    if (compat_version_txt != NULL && compat_version_txt[0] != '\0') {
        size_t len = strlen(compat_version_txt);
        while (len > 0u &&
               (compat_version_txt[len - 1u] == '\n' || compat_version_txt[len - 1u] == '\r' ||
                compat_version_txt[len - 1u] == ' ' || compat_version_txt[len - 1u] == '\t')) {
            len--;
        }
        const size_t v3_len = sizeof(UNWRITTEN_COMPAT_VERSION_STAMP) - 1u;
        if (len == v3_len && memcmp(compat_version_txt, UNWRITTEN_COMPAT_VERSION_STAMP, v3_len) == 0) {
            /* Delegate AL4/AL6/AL8 checks to Vol. 2 verifier with its expected stamp. */
            return bb2_compat_verify_romfs(BB2_COMPAT_VERSION_STAMP, err_buf, err_buf_len);
        }
    }
    if (err_buf != NULL && err_buf_len > 0u) {
        strncpy(err_buf, "RomFS version mismatch (expected '" UNWRITTEN_COMPAT_VERSION_STAMP "'); rebuild the Unwritten CIA",
                err_buf_len - 1u);
        err_buf[err_buf_len - 1u] = '\0';
    }
    return false;
}

void unwritten_campaign_on_bw1_hof_clear(GameData *gameData)
{
    if (gameData == NULL || !unwritten_is_bw1_era() || unwritten_reunited() ||
        unwritten_save_get_campaign_stage() >= UNWRITTEN_STAGE_ACT3_JOHTO) {
        return;
    }
    PlayerInfo *playerInfo = GetGameDataPlayerInfo(gameData);
    u8 gender = (playerInfo != NULL) ? (u8)getTrainerGender(playerInfo) : 0u;
    const u16 *bw1Name = (playerInfo != NULL) ? GetPlayerName(playerInfo) : NULL;
    EventWork *eventWork = GameData_GetEventWork(gameData);
    u16 *starterPtr = (eventWork != NULL) ? EventWork_GetWorkPtr(eventWork, EVENT_WORK_STARTER) : NULL;
    u8 starter = (starterPtr != NULL) ? (u8)(*starterPtr) : 0u;

    PokemonDexSave *dex = GameData_GetPokedex(gameData);
    if (dex != NULL) {
        (void)unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT1, dex, (uint32_t)sizeof(*dex));
    }
    unwritten_save_mark_bw1_completed(gender, starter, bw1Name);
}

_Static_assert(sizeof(PlayerInfo) == 32, "Unwritten partner record");
_Static_assert(sizeof(EventWork) == sizeof(((UnwrittenSaveState *)0)->other_events), "Unwritten event block");
extern void Unwritten_SetPlayerSex(FieldPlayer *player, u32 sex);

enum { MAP_NORMAL, MAP_FLY_WITH_CELEBI, MAP_TRAVEL_HERE, MAP_TRAVEL_OTHER };
static u8 sMapMode;
static bool is_kanto_zone(u16 zone)
{
    return zone >= UNWRITTEN_KANTO_ZONE_BASE && zone < UNWRITTEN_SINNOH_ZONE_BASE;
}

static bool sKantoPage, sChangeRegion;

void unwritten_map_select_region(u16 zone)
{
    bool inKanto = is_kanto_zone(zone) || (zone >= 1268 && zone <= 1272 && is_kanto_zone(GetZoneParentZone(zone)));
    sKantoPage = !unwritten_map_is_past() && (inKanto != sChangeRegion);
}

bool unwritten_map_is_kanto(void) { return sKantoPage; }
void unwritten_map_toggle_region(void) { sChangeRegion = !sChangeRegion; }

bool unwritten_time_map_open(void) { return sMapMode >= MAP_TRAVEL_HERE; }
bool unwritten_map_can_toggle(void) { return sMapMode != MAP_NORMAL; }
bool unwritten_map_is_past(void) { return unwritten_is_bw1_era() != (sMapMode == MAP_TRAVEL_OTHER); }
void unwritten_enable_map_toggle(void) { sMapMode = MAP_FLY_WITH_CELEBI; }
void unwritten_open_time_map(void) { sMapMode = MAP_TRAVEL_OTHER; }
void unwritten_toggle_time_map(void) { sMapMode = sMapMode == MAP_TRAVEL_OTHER ? MAP_TRAVEL_HERE : MAP_TRAVEL_OTHER; }
void unwritten_close_time_map(void)
{
    sMapMode = MAP_NORMAL;
    sChangeRegion = sKantoPage = false;
}

enum { UNWRITTEN_BW1_WORK_EAST_GATE = 0x40D0 };

void unwritten_travel_to_era(GameSystem *gsys, u16 zone)
{
    GameData *gd = GSYS_GetGameData(gsys);
    if (!gd || !unwritten_can_cross_era_to_zone(zone)) return;
    EventWork *ew = GameData_GetEventWork(gd);
    unwritten_cross_time(ew, unwritten_is_bw1_era() ? 0 : (u8)unwritten_get_effective_level_cap(0xffu));
    if (unwritten_is_bw1_era()) {
        EventWork_FlagSet(ew, EVENT_FLAG_FIELD_MENU_HAS_POKEMON);
        EventWork_FlagSet(ew, EVENT_FLAG_FIELD_MENU_HAS_POKEDEX);
        /* Saves from before the Act I ending ran this kept the road past Opelucid shut. The script only
         * opens it on the first clear, so forget the flag that earlier trips set by hand. */
        if (unwritten_reunited() && *EventWork_GetWorkPtr(ew, UNWRITTEN_BW1_WORK_EAST_GATE) == 0) {
            EventWork_FlagReset(ew, EVENT_FLAG_GAME_CLEARED);
            FieldScript_CallPlayerPostHOFSetup(gsys, 4);
        }
    }
}

bool unwritten_can_travel(GameData *gd)
{
    if (!gd || !unwritten_reunited() || !(unwritten_save_get_state()->header_flags & UNWRITTEN_HDR_FLAG_PARTNER)) return false;
    if (UNWRITTEN_IS_SINNOH_ZONE(PlayerState_GetZoneID(GameData_GetPlayerState(gd)))) return false;
    /* Leave the way home open even if Celebi was boxed. */
    if (unwritten_is_bw1_era()) return true;
    PokemonParty *party = GameData_GetParty(gd);
    for (int i = 0; i < PokemonParty_GetPkmCount(party); ++i) {
        PartyPkm *mon = PokemonParty_GetPkm(party, i);
        if (PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL) == 251 &&
            !PokemonParty_GetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL)) return true;
    }
    return false;
}

/* Older reunion saves retained Hilbert's name and isolated flags but not
 * his original ID. Never interpret an old party mirror as EventWork. */
void unwritten_campaign_restore_act1_partner(GameData *gd)
{
    const UnwrittenSaveState *st = unwritten_save_get_state();
    if (st->header_flags & UNWRITTEN_HDR_FLAG_PARTNER) return;
    PlayerInfo *rosa = GetGameDataPlayerInfo(gd);
    PlayerInfo partner = *rosa;
    partner.id = unwritten_distinct_trainer_id(partner.id, rosa->id);
    static const u16 hilbert[8] = {'H', 'i', 'l', 'b', 'e', 'r', 't', 0xFFFFu};
    static const u16 hil[8] = {'H', 'i', 'l', 0xFFFFu};
    const u16 *name = st->bw1_player_name;
    if (!name[0] || name[0] == 0xFFFFu || unwritten_same_trainer_name(name, rosa->name)) {
        name = unwritten_same_trainer_name(hilbert, rosa->name) ? hil : hilbert;
    }
    copyTrainerName(&partner, name);
    setTrainerGender(&partner, GENDER_MALE);
    unwritten_set_partner(&partner, 0);
}

bool unwritten_prepare_partner(GameData *gd)
{
    if (!gd || !unwritten_partner_unlocked()) return false;
    const UnwrittenSaveState *st = unwritten_save_get_state();
    if (st->header_flags & UNWRITTEN_HDR_FLAG_PARTNER) return true;
    if (!st->vault_mon_count && unwritten_legacy_box_has_unclaimed_team()) {
        unwritten_ui_queue_announcement(SEQ_ME_ITEM, "Open the PC first.", "Claim the original team.");
        return false;
    }
    unwritten_campaign_restore_act1_partner(gd);
    if (!unwritten_is_bw1_era() && st->campaign_stage < UNWRITTEN_STAGE_ACT3_JOHTO) {
        EventWork empty = {0};
        unwritten_store_events(&empty);
    }
    return true;
}

void unwritten_campaign_swap_trainer(GameData *gd)
{
    PlayerInfo *info = GetGameDataPlayerInfo(gd);
    TrainerDataSave *trainer = getTrainerDataBlkAddress(GameData_GetSaveControl(gd));
    Config *config = &trainer->config;
    uint8_t accent = unwritten_swap_partner(info, bb2_col_get_color_theme_from_cfg(config));
    setTrainerGender(info, unwritten_playing_hilbert() ? GENDER_MALE : GENDER_FEMALE);
    trainer->playerInfo = *info;
    bb2_col_set_color_theme_to_cfg(config, accent);
    bb2_col_sync_themes_from_cfg(config);
    unwritten_campaign_apply_era_protagonist();
}

static void unwritten_switch_trainer_impl(GameSystem *gsys, bool redraw_now)
{
    if (!gsys || !unwritten_partner_unlocked()) return;
    GameData *gd = GSYS_GetGameData(gsys);
    if (!unwritten_prepare_partner(gd)) return;
    Field *field = GSYS_GetField(gsys);
    unwritten_campaign_swap_trainer(gd);
    if (redraw_now && field != NULL) {
        Unwritten_SetPlayerSex(Field_GetPlayer(field), getTrainerGender(GetGameDataPlayerInfo(gd)));
        // Both C-Gear and its standby screen load the accent only at startup.
        FieldSubscreen *sub = Field_GetSubscreen(field);
        if (sub && FieldSubscreen_IsReady(sub)) {
            u32 id = FieldSubscreen_GetScreenID(sub);
            if (id == FIELD_SUBSCREEN_ID_DEFAULT || id == FIELD_SUBSCREEN_ID_BLANK_STANDBY ||
                id == FIELD_SUBSCREEN_ID_BLANK_STANDBY_2) {
                FieldSubscreen_ChangeImm(sub, id);
            }
        }
    }
}

void unwritten_switch_trainer(GameSystem *gsys)
{
    if (!gsys || !unwritten_can_switch_trainer()) return;
    unwritten_switch_trainer_impl(gsys, true);
}

void unwritten_ensure_playing_character(GameSystem *gsys, bool want_hilbert)
{
    if (!gsys || !unwritten_partner_unlocked()) return;
    if (unwritten_playing_hilbert() != want_hilbert) {
        unwritten_switch_trainer_impl(gsys, true);
    }
}

void unwritten_ensure_playing_character_for_warp(GameSystem *gsys, bool want_hilbert)
{
    if (!gsys || !unwritten_partner_unlocked()) return;
    if (unwritten_playing_hilbert() != want_hilbert) {
        unwritten_switch_trainer_impl(gsys, false);
    }
}

static bool archive_team(SaveControl *save, BoxSaveAccessor *boxes)
{
    PokemonParty *party = SaveControl_GetBlockPtr(save, SAVE_BLOCK_PARTY);
    u8 count = (party != NULL) ? (u8)PokemonParty_GetPkmCount(party) : 0u;
    if (count > UNWRITTEN_LEGACY_BOX_MAX_MONS) {
        count = UNWRITTEN_LEGACY_BOX_MAX_MONS;
    }
    uint8_t raw_mons[UNWRITTEN_LEGACY_BOX_MAX_MONS][UNWRITTEN_PARTY_MON_RAW_BYTES];
    memset(raw_mons, 0, sizeof(raw_mons));
    u32 raw_size = PokemonParty_GetPkmRawSize();
    if (raw_size > UNWRITTEN_PARTY_MON_RAW_BYTES) {
        raw_size = UNWRITTEN_PARTY_MON_RAW_BYTES;
    }
    for (u8 i = 0u; i < count; i++) {
        PartyPkm *pkm = PokemonParty_GetPkm(party, i);
        if (pkm != NULL) {
            memcpy(raw_mons[i], pkm, raw_size);
        }
    }
    PlayerInfo *playerInfo = SaveControl_GetPlayerInfo(save);
    const u16 *bw1Name = GetPlayerName(playerInfo);
    u8 starter = unwritten_save_get_state()->bw1_starter;

    /* Keep the ending save intact until the incoming character saves. */
    uint16_t vaulted_total = 0u;
    UnwrittenFlashWriteFn wr = unwritten_save_get_flash_write();
    DayCareSave *dayCare = (save != NULL) ? getDaycareBlockAddress(save) : NULL;
    if (!boxes || !party || !save || !unwritten_vault_write_begin(wr)) return false;
    for (u8 i = 0; i < count; ++i) {
        if (!unwritten_vault_write_mon(wr, raw_mons[i])) return false;
    }
    if (dayCare) {
        for (int slot = 0; slot < 2; ++slot) {
            if (!DayCareSave_GetPkmStatus(dayCare, slot)) continue;
            PartyPkm *pkm = DayCareSave_GetPkm(dayCare, slot);
            if (!pkm || !unwritten_vault_write_mon(wr, (const uint8_t *)pkm)) return false;
        }
    }
    for (u32 tray = 0; tray < BB2_BOX_MAX_TRAY; ++tray) {
        for (u32 slot = 0; slot < BOX_MAX_POSITION; ++slot) {
            if (!BoxSaveAccessor_GetPkmParam(boxes, tray, slot, PKM_PARAM_SPECIES, NULL)) continue;
            BoxPkm *pkm = BoxSaveAccessor_GetPkm(boxes, tray, slot);
            if (!pkm || !unwritten_vault_write_mon(wr, (const uint8_t *)pkm)) return false;
        }
    }
    if (!unwritten_vault_write_commit(wr)) return false;
    {
        PokemonDexSave *dex = getPokedexSaveAddress(save);
        if (dex != NULL) {
            (void)unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT1, dex, (uint32_t)sizeof(*dex));
        }
        BagSave *act1Bag = (BagSave *)SaveControl_GetBlockPtr(save, SAVE_BLOCK_BAG);
        if (act1Bag != NULL) {
            (void)unwritten_bag_snapshot_save(act1Bag, (uint32_t)sizeof(*act1Bag));
        }
    }
    vaulted_total = unwritten_save_get_state()->vault_mon_count;
    unwritten_timeskip_archive_bw1_team(&raw_mons[0][0], count, 0, starter, bw1Name);
    if (!vaulted_total) return false;
    unwritten_store_events(SaveControl_GetBlockPtr(save, SAVE_BLOCK_EVENT_WORK));
    unwritten_set_partner(playerInfo, bb2_col_get_color_theme_from_cfg(&getTrainerDataBlkAddress(save)->config));
    unwritten_reunion_archive_extras(save);
    unwritten_save_set_vault_claimed_count(0u);
    NitroPort_Log("[unwritten] archived %u Pokemon on Continue\n", (unsigned)vaulted_total);
    return true;
}

bool unwritten_campaign_prepare_continue(SaveControl *save)
{
    PlayerSave *player = SaveControl_GetPlayerSave(save);
    u16 *zones[] = {
        &player->location.zoneId, &player->returnZoneId, &player->placeNameZoneId,
        (u16 *)&player->nowSpawn.zoneId, (u16 *)&player->nextSpawn.zoneId,
        (u16 *)&player->escapeRopeSpawn.zoneId,
        bb2_event_work_get_work_ptr(0x509Bu), // last Sinnoh Pokémon Center
        bb2_event_work_get_work_ptr(UNWRITTEN_SINNOH_SURFACE_WORK),
        bb2_event_work_get_work_ptr(UNWRITTEN_MESPRIT_STATE + 1),
        unwritten_event_work_get_work_ptr(UNWRITTEN_CRESSELIA_STATE + 1),
        unwritten_event_work_get_work_ptr(UNWRITTEN_MOLTRES_STATE + 1),
        unwritten_event_work_get_work_ptr(UNWRITTEN_ZAPDOS_STATE + 1),
        unwritten_event_work_get_work_ptr(UNWRITTEN_ARTICUNO_STATE + 1),
    };
    unwritten_save_relocate_sinnoh(*bb2_event_work_get_work_ptr(UNWRITTEN_SINNOH_STORY_WORK),
                              zones, sizeof(zones) / sizeof(zones[0]));
    unwritten_campaign_apply_era_protagonist();
    const UnwrittenSaveState *st = unwritten_save_get_state();
    if (unwritten_reunited() || !unwritten_is_bw1_era() || !st->bw1_completed ||
        st->campaign_stage >= UNWRITTEN_STAGE_ACT3_JOHTO ||
        (st->bw2_intro_pending != UNWRITTEN_SCENE_TWO_YEARS_LATER &&
         st->bw2_intro_pending != UNWRITTEN_SCENE_RETURN)) {
        return true;
    }
    BoxSaveAccessor *boxes = BoxSaveAccessor_Create(HEAPID_USER, save);
    if (!boxes) return false;
    bool ok = archive_team(save, boxes);
    BoxSaveAccessor_Free(boxes);
    return ok;
}

u16 unwritten_sinnoh_npc_action(GameData *game, u16 action)
{
    PokemonParty *party = game ? GameData_GetParty(game) : NULL;
    if (!party) return 0;
    if (action >= 0x580 && action <= 0x584) {
        int count = PokemonParty_GetPkmCount(party);
        for (int i = 0; i < count; ++i) {
            PartyPkm *mon = PokemonParty_GetPkm(party, i);
            if (!PokemonParty_GetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL))
                return PokemonParty_GetParam(mon, PKM_PARAM_CONTEST_COOL + (action - 0x580), NULL);
        }
    }
    return 0;
}

void unwritten_campaign_reset_other_daily(EventWork *live)
{
    u16 *visitor = EventWork_GetWorkPtr(live, UNWRITTEN_VILLA_VISITOR);
    if (visitor && *visitor >= UNWRITTEN_VILLA_NO_GUEST) *visitor = 0;
    u16 *targetTurns = EventWork_GetWorkPtr(live, UNWRITTEN_MAID_TARGET);
    if (targetTurns) *targetTurns = 0;
    u16 *first = EventWork_GetWorkPtr(live, UNWRITTEN_RESTAURANT_FIRST);
    u16 *last = EventWork_GetWorkPtr(live, UNWRITTEN_RESTAURANT_LAST);
    if (first) *first = 0;
    if (last) *last = 0;
    u16 *news = EventWork_GetWorkPtr(live, UNWRITTEN_NEWS_WORK);
    if (news) *news = unwritten_news_next_day(*news);
    u16 *receipts = EventWork_GetWorkPtr(live, 0x50B2u);
    if (receipts) *receipts &= ~0xC900u; /* Berry Master, Amity caretaker, spa and Julia */
    /* The Route 221 collector holds a prize across midnight if the Bag was full. */
    u16 *target = EventWork_GetWorkPtr(live, 0x51F7u);
    if (target && *target != 102u) *target = 0;
    u16 *garden = EventWork_GetWorkPtr(live, UNWRITTEN_SINNOH_GARDEN_TODAY);
    if (garden) *garden = 0;
    u16 *flowers = EventWork_GetWorkPtr(live, 0x50B7u);
    if (flowers) *flowers &= 0x7FFFu; /* Floaroma Berry. Preserve outbreak news and prizes. */
    unwritten_sinnoh_npc_new_day();
    EventWork_FlagReset(live, 0x454Fu); /* Friday Drifloon at Valley Windworks */
    u16 *lineup = EventWork_GetWorkPtr(live, UNWRITTEN_SINNOH_BATTLEGROUND_WORK);
    if (lineup) *lineup = 0;
    /* Barry and the four Battleground seats share RGNV across eras. */
    EventWork_FlagResetRange(live, 0x4597u, 0x459Bu);
    if (!unwritten_reunited()) return;
    if (!unwritten_is_bw1_era()) {
        EventWork_FlagResetRange(live, UNWRITTEN_BW1_FLAG_BASE + EVENT_FLAG_DAILY_0x0aa0,
                                 UNWRITTEN_BW1_FLAG_BASE + EVENT_FLAG_DAILY_0x0b03);
    }
    unwritten_save_reset_parked_daily(offsetof(EventWork, flags), EVENT_FLAG_DAILY_0x0aa0, EVENT_FLAG_DAILY_0x0b03,
                                 offsetof(EventWork, hiddenItemRespawn));
}

static bool sRedSavePending;
static bool sEndingSpawnPending;
static bool sReturnToTitle;
static u16 sSaveFailedZone; /* 0 unless the last ending save failed there */
static u8 sFinalSaveRetries;
static bool sTrueEndingSpawnPrepared;
static bool sGagCredits;
static bool sGagEndingPending;
static u16 sLostToTrainer;

void unwritten_campaign_red_defeated(void)
{
    if (!unwritten_is_bw1_era() && unwritten_save_get_state()->bw1_completed && (unwritten_save_get_state()->header_flags & UNWRITTEN_HDR_FLAG_IRIS_CLEARED))
        sRedSavePending = true;
}

bool unwritten_campaign_return_to_title(void)
{
    bool ending = sReturnToTitle || unwritten_save_is_bw2_intro_pending();
    sReturnToTitle = false;
    return ending;
}

static GameEventReturnCode final_save(GameEvent *event, u32 *state, void *data)
{
    GameSystem *gsys = GameEvent_GetGameSystem(event);
    GameData *gameData = GSYS_GetGameData(gsys);
    (void)data;
    if (*state == 0) {
        /* Fade smoothly to black ONCE before saving so the scene never flashes back before Title Screen. */
        sFinalSaveRetries = 0u;
        GFL_SoundBGMFadeOut(30);
        GameEvent_ChainNext(event, CallFieldMapEntranceOutTransitionDefault(
            gsys, GSYS_GetField(gsys), FIELD_TRANSITION_FADE_BLACK, 0));
        *state = 1;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 1) {
        GFL_SoundBGMStopImmediate();
        if (sEndingSpawnPending) {
            sEndingSpawnPending = false;
            unwritten_prepare_true_ending_continue_spawn(gsys, gameData);
            sTrueEndingSpawnPrepared = true;
        }
        GameData_StartSave(gameData);
        *state = 2;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 2) {
        int result = SAVE_RESULT_CONTINUE;
        /* Step up to 32 RAM-batched flash chunks per tick so the 2 MiB ending save finishes in ~0.5s. */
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
            if (sFinalSaveRetries < 3u) {
                sFinalSaveRetries++;
                NitroPort_Log("[unwritten] final_save retry %u/3 on black\n", (unsigned)sFinalSaveRetries);
                GameData_StartSave(gameData);
                return GAMEEVENT_CONTINUE;
            }
            NitroPort_Log("[unwritten] final_save failed after 3 retries (SAVE_RESULT_NG)\n");
            if (sTrueEndingSpawnPrepared) {
                sTrueEndingSpawnPrepared = false;
                sReturnToTitle = true;
                GameEvent_ChainNext(event, EventFieldCloseKeepSound_Create(gsys, GSYS_GetField(gsys)));
                *state = 4;
                return GAMEEVENT_CONTINUE;
            }
            sRedSavePending = true;
            sSaveFailedZone = PlayerState_GetZoneID(GameData_GetPlayerState(gameData));
            GameEvent_ChainNext(event, CallFieldMapEntranceInTransition(
                gsys, GSYS_GetField(gsys), FIELD_TRANSITION_FADE_BLACK, 0, 1, 0, 0));
            unwritten_ui_queue_announcement(SEQ_ME_KEYITEM, "Save failed.", "The game will try again when\nyou leave this area.");
            return GAMEEVENT_DONE;
        }
        if (result != SAVE_RESULT_OK) return GAMEEVENT_CONTINUE;
        sTrueEndingSpawnPrepared = false;
        NitroPort_Log("[unwritten] final_save complete on black -> closing field to Title Screen\n");
        sReturnToTitle = true;
        GameEvent_ChainNext(event, EventFieldCloseKeepSound_Create(gsys, GSYS_GetField(gsys)));
        *state = 3;
        return GAMEEVENT_CONTINUE;
    }
    if (*state == 3) {
        GameEvent_ChainNext(event, unwritten_campaign_create_credits_event(gsys));
        *state = 4;
        return GAMEEVENT_CONTINUE;
    }
    return GAMEEVENT_DONE;
}

/* How many times the ordinary speed the staff roll runs at: 1, or a multiple of 4. */
u32 unwritten_campaign_credits_speed(void)
{
    return sGagCredits ? 48u : 1u;
}

static GameEventReturnCode credits_event(GameEvent *event, u32 *state, void *data)
{
    GameSystem *gsys = GameEvent_GetGameSystem(event);
    GameCommSystem *comm = GSYS_GetGameCommSystem(gsys);
    StaffRollParam *param = data;
    switch (*state) {
    case 0:
        if (GameCommSystem_BootCheck(comm)) {
            GameCommSystem_ExitRequest(comm);
        }
        break;
    case 1:
        if (GameCommSystem_BootCheck(comm)) return GAMEEVENT_CONTINUE;
        param->skippable = TRUE;
        param->playerInfo = GetGameDataPlayerInfo(GSYS_GetGameData(gsys));
        GFL_SoundBGMStopImmediate();
        GFL_SoundBGMPlay(SEQ_BGM_ENDING, 0xffff);
        if (sGagCredits) { /* twice the tempo, an octave up */
            GFL_SoundBGMSetParams(0xffff, 512, 768, -1);
        }
        NitroPort_Log("[unwritten] ending: credits at %ux\n", (unsigned)unwritten_campaign_credits_speed());
        GSYS_QueueProc(gsys, OVERLAY_STAFF_ROLL, &STAFF_ROLL_PROC_FUNCTIONS, param);
        break;
    case 2:
        if (GSYS_GetProcManagerState(gsys)) return GAMEEVENT_CONTINUE;
        sGagCredits = false;
        if (GFL_SoundBGMIsPlaying() == TRUE) {
            GFL_SoundBGMFadeOut(64);
        }
        break;
    case 3:
        if (GFL_SoundBGMIsFading() == TRUE) return GAMEEVENT_CONTINUE;
        GFL_SoundBGMStopImmediate();
        GFL_SoundBGMPlay(SEQ_BGM_THEEND, 0xffff);
        NitroPort_Log("[unwritten] ending: THE END\n");
        GSYS_QueueProcAsEvent(event, OVERLAY_THE_END, &THE_END_PROC_FUNCTIONS, NULL);
        break;
    default:
        return GAMEEVENT_DONE;
    }
    ++*state;
    return GAMEEVENT_CONTINUE;
}

GameEvent *unwritten_campaign_create_credits_event(GameSystem *gsys)
{
    GameEvent *event = GameEvent_Create(gsys, NULL, credits_event, sizeof(StaffRollParam));
    MI_CpuFill8(GameEvent_GetData(event), 0, sizeof(StaffRollParam));
    return event;
}

static GameEvent *create_gag_credits_event(GameSystem *gsys)
{
    sGagCredits = true;
    return unwritten_campaign_create_credits_event(gsys);
}

/* sReturnToTitle stays clear, so GameSystem_End resets the console and drops everything since the last save. */
static GameEventReturnCode gag_ending(GameEvent *event, u32 *state, void *data)
{
    GameSystem *gsys = GameEvent_GetGameSystem(event);
    (void)data;
    if (*state == 0) {
        NitroPort_Log("[unwritten] gag ending: not saved\n");
        GameEvent_ChainNext(event, EventFieldCloseKeepSound_Create(gsys, GSYS_GetField(gsys)));
    } else if (*state == 1) {
        GameEvent_ChainNext(event, create_gag_credits_event(gsys));
    } else {
        return GAMEEVENT_DONE;
    }
    ++*state;
    return GAMEEVENT_CONTINUE;
}

/* Act III battles in reused trainer slots. Without this they keep Team Flare's battle song. */
enum {
    UNWRITTEN_VS_JOHTO_TRAINER = 2443,
    UNWRITTEN_WIN_JOHTO = 2444,
    UNWRITTEN_VS_KIMONO = 1288,
    UNWRITTEN_VS_ROCKET = 2459,
    UNWRITTEN_VS_SILVER = 2476,
    UNWRITTEN_VS_KANTO_LEADER = 1245,
    UNWRITTEN_VS_KANTO_CHAMPION = 1246,
    UNWRITTEN_VS_PLASMA = 1257,
};

static const struct {
    u16 trainerId;
    u16 bgm;
} UNWRITTEN_ACT3_BATTLE_BGM[] = {
    { 1170, UNWRITTEN_VS_PLASMA }, { 1175, UNWRITTEN_VS_PLASMA }, { 1220, UNWRITTEN_VS_PLASMA },
    { 1222, UNWRITTEN_VS_PLASMA }, { 1224, UNWRITTEN_VS_PLASMA },
    { 1225, UNWRITTEN_VS_SILVER },
    { 1168, UNWRITTEN_VS_ROCKET }, { 1169, UNWRITTEN_VS_ROCKET }, { 1171, UNWRITTEN_VS_ROCKET },
    { 1172, UNWRITTEN_VS_ROCKET }, { 1173, UNWRITTEN_VS_ROCKET }, { 1174, UNWRITTEN_VS_ROCKET },
    { 1176, UNWRITTEN_VS_ROCKET }, { 1177, UNWRITTEN_VS_ROCKET }, { 1205, UNWRITTEN_VS_ROCKET },
    { 1206, UNWRITTEN_VS_ROCKET }, { 1207, UNWRITTEN_VS_ROCKET }, { 1219, UNWRITTEN_VS_ROCKET },
    { 1245, UNWRITTEN_VS_ROCKET }, { 1246, UNWRITTEN_VS_ROCKET },
    { 1214, UNWRITTEN_VS_KIMONO }, { 1215, UNWRITTEN_VS_KIMONO }, { 1216, UNWRITTEN_VS_KIMONO },
    { 1217, UNWRITTEN_VS_KIMONO }, { 1218, UNWRITTEN_VS_KIMONO },
    { 1109, UNWRITTEN_VS_KANTO_LEADER }, { 1110, UNWRITTEN_VS_KANTO_LEADER }, { 1111, UNWRITTEN_VS_KANTO_LEADER },
    { 1112, UNWRITTEN_VS_KANTO_LEADER }, { 1146, UNWRITTEN_VS_KANTO_LEADER }, { 1147, UNWRITTEN_VS_KANTO_LEADER },
    { 1178, UNWRITTEN_VS_KANTO_LEADER }, { 1179, UNWRITTEN_VS_KANTO_LEADER }, { 1181, UNWRITTEN_VS_KANTO_LEADER },
    { 1182, UNWRITTEN_VS_KANTO_CHAMPION },
};

enum { UNWRITTEN_GB_SOUNDS = 0x3ECD };

bool unwritten_toggle_gb_sounds(GameData *gd)
{
    EventWork *ew = GameData_GetEventWork(gd);
    bool enable = !EventWork_FlagGet(ew, UNWRITTEN_GB_SOUNDS);
    if (enable) {
        EventWork_FlagSet(ew, UNWRITTEN_GB_SOUNDS);
    } else {
        EventWork_FlagReset(ew, UNWRITTEN_GB_SOUNDS);
    }
    return enable;
}

u16 unwritten_music(GameData *gd, u16 seq)
{
    /* Before the ending, postgame object flags read as set to hide their actors. */
    if (unwritten_save_get_campaign_stage() < UNWRITTEN_STAGE_TRUE_ENDING || unwritten_is_bw1_era() ||
        !EventWork_FlagGet(GameData_GetEventWork(gd), UNWRITTEN_GB_SOUNDS) ||
        NNS_SndArcGetSeqInfo(UNWRITTEN_HG_OFFSET + 1328 - 33) == NULL) {
        return seq;
    }
    /* Johto's existing BB2 music IDs in order from Azalea through Violet.
     * Zero keeps the original cue when Heartfelt has no GB counterpart. */
    static const u16 johto[] = {
        1021, 0, 1077, 1027, 1076, 1019, 1025, 1035, 0, 0,
        1068, 1080, 0, 1081, 1023, 1105, 1022, 1069, 0, 1085,
        1124, 1065, 1118, 1131, 1063, 1064, 1117, 1129, 1116, 1128,
        0, 0, 1111, 1078, 1026, 1107, 0, 1073, 1075, 1018,
        1024, 1102, 1120, 1112, 1079, 1062, 1028, 1029, 1030, 1031,
        1032, 1033, 1034, 1035, 1036, 1035, 1073, 1158, 1157, 1119,
        1088, 0, 1072, 1073, 0, 1084, 1020,
    };
    u16 hg = 0;
    if (seq >= 2417 && seq < 2417 + NELEMS(johto)) {
        hg = johto[seq - 2417];
    } else if (seq >= UNWRITTEN_HG_OFFSET + 1004 && seq <= UNWRITTEN_HG_OFFSET + 1182) {
        hg = seq - UNWRITTEN_HG_OFFSET;
    } else if (seq == UNWRITTEN_HG_OFFSET + 1216 - 33) {
        return UNWRITTEN_HG_OFFSET + 1356 - 33;
    }
    /* GB Sounds follows the main score, with the 33 item jingles omitted. */
    if (hg >= 1011 && hg <= 1131) return UNWRITTEN_HG_OFFSET + hg + 212 - 33;
    if (hg >= 1134 && hg <= 1141) return UNWRITTEN_HG_OFFSET + hg + 210 - 33;
    if (hg == 1154) return UNWRITTEN_HG_OFFSET + 1352 - 33;
    if (hg >= 1157 && hg <= 1159) return UNWRITTEN_HG_OFFSET + hg + 196 - 33;
    return seq;
}

void unwritten_battle_music(GameData *gd, u16 *bgm, u16 *win)
{
    *bgm = unwritten_music(gd, *bgm);
    *win = unwritten_music(gd, *win);
}

static bool sinnoh_audio_ready(void)
{
    const NNSSndArcSeqInfo *info = NNS_SndArcGetSeqInfo(UNWRITTEN_PT_OFFSET + 1116);
    return info != NULL && info->param.volume != 0u;
}

u8 unwritten_zone_bgm_season(GameData *gd, s32 zoneId, u8 season)
{
    if (gd != NULL && UNWRITTEN_IS_SINNOH_ZONE(zoneId)) {
        return IsDayPeriodNight((int)GameData_GetDayPeriod(gd)) ? 1u : 0u;
    }
    return season;
}

u32 unwritten_travel_bgm(u16 zone, u32 original)
{
    if (UNWRITTEN_IS_SINNOH_ZONE(zone) && sinnoh_audio_ready()) {
        return original == SEQ_BGM_BICYCLE ? UNWRITTEN_PT_BICYCLE : UNWRITTEN_PT_SURF;
    }
    if (is_kanto_zone(zone) || (zone >= 1024u && zone < 1268u && NNS_SndArcGetSeqInfo(UNWRITTEN_HG_SURF) != NULL &&
                                NNS_SndArcGetSeqInfo(UNWRITTEN_HG_SURF)->param.volume != 0u)) {
        return original == SEQ_BGM_BICYCLE ? UNWRITTEN_HG_CYCLING : UNWRITTEN_HG_SURF;
    }
    return original;
}

void unwritten_campaign_override_wild_bgm(u16 zone, u16 species, u16 *bgm, u16 *winBgm)
{
    if (UNWRITTEN_IS_SINNOH_ZONE(zone) && sinnoh_audio_ready()) {
        *winBgm = UNWRITTEN_PT_OFFSET + 1127; /* SEQ_WINPOKE */
        switch (species) {
        case 480u: case 481u: case 482u: /* Uxie, Mesprit, Azelf */
            *bgm = UNWRITTEN_PT_OFFSET + 1118;
            return;
        case 483u: case 484u: /* Dialga, Palkia */
            *bgm = UNWRITTEN_PT_OFFSET + 1121;
            return;
        case 487u: /* Giratina */
            *bgm = UNWRITTEN_PT_OFFSET + 1201;
            return;
        case 493u: /* Arceus */
            *bgm = UNWRITTEN_PT_OFFSET + 1126;
            return;
        case 377u: case 378u: case 379u: case 486u: /* Regirock, Regice, Registeel, Regigigas */
        case 1070u: case 1071u: /* Regieleki, Regidrago */
            *bgm = UNWRITTEN_PT_OFFSET + 1204;
            return;
        case 144u: case 145u: case 146u: /* Legendary Birds */
        case 442u: case 479u: case 485u: case 488u: case 491u: case 492u: /* Spiritomb, Rotom, Heatran, Cresselia, Darkrai, Shaymin */
        case 967u: case 1030u: /* Diancie, Enamorus */
            *bgm = UNWRITTEN_PT_OFFSET + 1125;
            return;
        default:
            *bgm = UNWRITTEN_PT_OFFSET + 1116;
            return;
        }
    }
    if (is_kanto_zone(zone) && *bgm == SEQ_BGM_VS_NORAPOKE) {
        *bgm = UNWRITTEN_HG_OFFSET + 1125;
        *winBgm = UNWRITTEN_HG_OFFSET + 1128;
    }
}

void unwritten_campaign_override_frontier_bgm(u16 zone, u16 trainerFileNo, u16 *bgm, u16 *winBgm)
{
    if (!UNWRITTEN_IS_SINNOH_ZONE(zone) || !sinnoh_audio_ready()) {
        return;
    }
    /* Sinnoh Frontier pools start at 329; Brains occupy pool indices 305..314 (634..643). */
    if (trainerFileNo >= 329u + 305u) {
        *bgm = UNWRITTEN_PT_OFFSET + 1202; /* SEQ_PL_BA_BRAIN */
        *winBgm = UNWRITTEN_PT_OFFSET + 1203; /* SEQ_PL_WINBRAIN */
    } else {
        *bgm = UNWRITTEN_PT_OFFSET + 1137; /* SEQ_BA_TOWER */
        *winBgm = UNWRITTEN_PT_OFFSET + 1128; /* SEQ_WINTRAIN */
    }
}

void unwritten_campaign_override_trainer_bgm(u16 trainerId, u16 zone, u16 *bgm, u16 *winBgm)
{
    if (unwritten_is_bw1_era() || unwritten_save_get_campaign_stage() < UNWRITTEN_STAGE_ACT3_JOHTO) {
        return;
    }
    if ((UNWRITTEN_IS_SINNOH_ZONE(zone) || unwritten_is_sinnoh_trainer(trainerId)) && sinnoh_audio_ready()) {
        u32 cls = TrainerData_GetParam((int)trainerId, TRAINER_PARAM_CLASS);
        switch (cls) {
        case 99u: case 47u: case 208u: case 206u:
        case 205u: case 203u: case 209u: case 210u: /* Sinnoh Gym Leaders */
            *bgm = UNWRITTEN_PT_OFFSET + 1117;
            *winBgm = UNWRITTEN_PT_OFFSET + 1129;
            return;
        case 211u: case 212u: case 213u: case 214u: /* Sinnoh Elite Four */
            *bgm = UNWRITTEN_PT_OFFSET + 1136;
            *winBgm = UNWRITTEN_PT_OFFSET + 1133;
            return;
        case 215u: /* Champion Cynthia */
            *bgm = UNWRITTEN_PT_OFFSET + 1122;
            *winBgm = UNWRITTEN_PT_OFFSET + 1130;
            return;
        case 103u: /* Rival Barry */
            *bgm = UNWRITTEN_PT_OFFSET + 1124;
            *winBgm = UNWRITTEN_PT_OFFSET + 1128;
            return;
        case 204u: /* Galactic Boss Cyrus */
            *bgm = UNWRITTEN_PT_OFFSET + 1120;
            *winBgm = UNWRITTEN_PT_OFFSET + 1132;
            return;
        case 94u: case 56u: case 207u: /* Mars, Saturn, Jupiter */
            *bgm = UNWRITTEN_PT_OFFSET + 1134;
            *winBgm = UNWRITTEN_PT_OFFSET + 1131;
            return;
        case 93u: case 82u: /* Galactic Grunts */
            *bgm = UNWRITTEN_PT_OFFSET + 1123;
            *winBgm = UNWRITTEN_PT_OFFSET + 1131;
            return;
        case 264u: case 259u: case 267u: case 261u: case 270u: case 262u: /* Frontier Brains */
            *bgm = UNWRITTEN_PT_OFFSET + 1202;
            *winBgm = UNWRITTEN_PT_OFFSET + 1203;
            return;
        default:
            *bgm = UNWRITTEN_PT_OFFSET + 1119;
            *winBgm = UNWRITTEN_PT_OFFSET + 1128;
            return;
        }
    }
    if (trainerId >= UNWRITTEN_KANTO_TRAINER_BASE && trainerId < UNWRITTEN_KANTO_TRAINER_BASE + UNWRITTEN_KANTO_TRAINER_COUNT) {
        *bgm = UNWRITTEN_HG_OFFSET + 1126;
        *winBgm = UNWRITTEN_HG_OFFSET + 1129;
        return;
    }
    if (trainerId >= UNWRITTEN_KANTO_TRAINER_BASE + UNWRITTEN_KANTO_TRAINER_COUNT && unwritten_uses_extended_trainer_data(trainerId)) {
        *bgm = UNWRITTEN_VS_JOHTO_TRAINER;
        *winBgm = UNWRITTEN_WIN_JOHTO;
        return;
    }
    for (u32 i = 0; i < NELEMS(UNWRITTEN_ACT3_BATTLE_BGM); i++) {
        if (UNWRITTEN_ACT3_BATTLE_BGM[i].trainerId == trainerId) {
            *bgm = UNWRITTEN_ACT3_BATTLE_BGM[i].bgm;
            if (is_kanto_zone(zone) && (*bgm == UNWRITTEN_VS_KANTO_LEADER || *bgm == UNWRITTEN_VS_KANTO_CHAMPION)) {
                *bgm = UNWRITTEN_HG_OFFSET + (*bgm == UNWRITTEN_VS_KANTO_LEADER ? 1127 : 1124);
                *winBgm = UNWRITTEN_HG_OFFSET + 1131;
                return;
            }
            if (trainerId != 1220u) { /* Pinwheel Forest is in Unova */
                *winBgm = UNWRITTEN_WIN_JOHTO;
            }
            return;
        }
    }
}

// Outdoor encounter maps on Routes 201 through 222. Lost Tower shares Route 209's label.
static const u16 roamingRoutes[] = {
    342, 343, 344, 345, 346, 347, 349, 350, 353, 354, 356, 362, 363, 365, 366,
    367, 371, 373, 380, 382, 383, 385, 388, 391, 467, 392, 395
};

const UnwrittenRoamer unwritten_roamers[UNWRITTEN_ROAMER_COUNT] = {
    {UNWRITTEN_MESPRIT_STATE, 481, 50},
    {UNWRITTEN_CRESSELIA_STATE, 488, 50},
    {UNWRITTEN_MOLTRES_STATE, 146, 60},
    {UNWRITTEN_ZAPDOS_STATE, 145, 60},
    {UNWRITTEN_ARTICUNO_STATE, 144, 60},
};

void unwritten_roamers_move(GameData *game, u16 zone)
{
    if (!UNWRITTEN_IS_SINNOH_ZONE(zone)) return;
    const unsigned count = sizeof(roamingRoutes) / sizeof(roamingRoutes[0]);
    unsigned route = 0;
    while (route < count && zone != UNWRITTEN_SINNOH_ZONE_BASE + roamingRoutes[route]) ++route;
    if (route == count) return;
    EventWork *work = GameData_GetEventWork(game);
    for (unsigned i = 0; i < UNWRITTEN_ROAMER_COUNT; ++i) {
        u16 *record = EventWork_GetWorkPtr(work, unwritten_roamers[i].stateWork);
        // Older saves already received the Lunar Wing without releasing Cresselia.
        if (unwritten_roamers[i].stateWork == UNWRITTEN_CRESSELIA_STATE && !record[0] &&
            *EventWork_GetWorkPtr(work, UNWRITTEN_LUNAR_QUEST) >= 2) {
            record[0] = 1;
            record[2] = GFL_RandomLCAlt(0x3fff);
        }
        if (record[0] != 1 || record[1] == zone) continue;
        record[1] = GFL_RandomLCAlt(4) == 0 ? zone :
            UNWRITTEN_SINNOH_ZONE_BASE + roamingRoutes[GFL_RandomLCAlt(count)];
    }
}

void unwritten_roamers_battle_end(GameData *game, BattleSetup *setup)
{
    if (!UNWRITTEN_IS_SINNOH_ZONE(PlayerState_GetZoneID(GameData_GetPlayerState(game))) ||
        !BattleSetup_CheckFlag(setup, BATTLE_SETUP_FLAG_ROAMING)) return;
    PartyPkm *foe = PokemonParty_GetPkm(BattleSetup_GetParty(setup, 1), 0);
    if (!foe) return;
    u32 species = PokemonParty_GetParam(foe, PKM_PARAM_SPECIES, NULL);
    for (unsigned i = 0; i < UNWRITTEN_ROAMER_COUNT; ++i) {
        if (species != unwritten_roamers[i].species) continue;
        u16 *record = EventWork_GetWorkPtr(GameData_GetEventWork(game), unwritten_roamers[i].stateWork);
        if (record[0] != 1) return;
        if (setup->result == BATTLE_RESULT_CAPTURE) {
            record[0] = 3;
        } else if (setup->result == BATTLE_RESULT_VICTORY) {
            record[0] = 2;
        } else {
            record[3] = PokemonParty_GetParam(foe, PKM_PARAM_HP, NULL);
            record[4] = PokemonParty_GetParam(foe, PKM_PARAM_STATUS, NULL);
            record[1] = 0;
        }
        return;
    }
}

void unwritten_campaign_note_trainer_battle(const BattleSetup *setup)
{
    sLostToTrainer = IsBattleResultDefeat(setup->result, 1) ? setup->trainers[1]->trainerId : 0u;
    if (setup->result == BATTLE_RESULT_VICTORY && setup->trainers[1]) {
        unsigned id = setup->trainers[1]->trainerId;
        if (id >= UNWRITTEN_SINNOH_TRAINER_BASE + 896 && id <= UNWRITTEN_SINNOH_TRAINER_BASE + 900) {
            /* The battle server increments its counter at end of turn.
             * The winning action ends the battle before that increment. */
            u16 *turns = bb2_event_work_get_work_ptr(UNWRITTEN_MAID_TURNS);
            if (turns) *turns += setup->turnCount + 1u;
        }
    }
}

u32 unwritten_campaign_boss_loss_message(void)
{
    u32 stage = unwritten_save_get_campaign_stage();
    bool act1 = unwritten_is_bw1_era() && stage <= UNWRITTEN_STAGE_ACT2_FRACTURED; /* Rosa-first plays Act I at stage 2 */
    if (bb2_nuzlocke_clause(0u)) { /* a Nuzlocke loss has its own game over */
        return UNWRITTEN_LOSS_NONE;
    }
    switch (sLostToTrainer) {
    case UNWRITTEN_BW1_TRAINER_N_BLACK:
    case UNWRITTEN_BW1_TRAINER_N_WHITE:
        return act1 ? UNWRITTEN_LOSS_N : UNWRITTEN_LOSS_NONE;
    case UNWRITTEN_BW1_TRAINER_GHETSIS:
        return act1 ? UNWRITTEN_LOSS_GHETSIS_CASTLE : UNWRITTEN_LOSS_NONE;
    case UNWRITTEN_GHETSIS_GIANT_CHASM_TRAINER_ID:
        return stage == UNWRITTEN_STAGE_ACT2                 ? UNWRITTEN_LOSS_GHETSIS_CHASM
               : stage == UNWRITTEN_STAGE_ACT3_HILBERT_FOUND ? UNWRITTEN_LOSS_GHETSIS_RETURN
                                                        : UNWRITTEN_LOSS_NONE;
    case UNWRITTEN_TRAINER_GIOVANNI_SILPH:
        return stage == UNWRITTEN_STAGE_ACT3_HILBERT_FOUND ? UNWRITTEN_LOSS_GIOVANNI : UNWRITTEN_LOSS_NONE;
    default:
        return UNWRITTEN_LOSS_NONE;
    }
}

GameEvent *unwritten_campaign_create_boss_loss_ending(GameSystem *gsys)
{
    NitroPort_Log("[unwritten] gag ending: lost to trainer %u, not saved\n", sLostToTrainer);
    sLostToTrainer = 0u;
    return create_gag_credits_event(gsys);
}

void unwritten_campaign_request_gag_ending(void)
{
    sGagEndingPending = true;
}

void unwritten_campaign_request_final_save(void)
{
    sEndingSpawnPending = true;
    sSaveFailedZone = 0;
    sFinalSaveRetries = 0u;
    sTrueEndingSpawnPrepared = false;
    sRedSavePending = true;
}

void unwritten_campaign_check_final_save(GameSystem *gsys, GameData *gameData)
{
    if (gameData != NULL && !GSYS_CheckNowEvent(gsys)) {
        unwritten_act3_sync_hms(gameData, true);
    }
    if (sGagEndingPending && gameData && !GSYS_CheckNowEvent(gsys)) {
        GameEvent *ev = GameEvent_Create(gsys, NULL, gag_ending, 0);
        if (ev) {
            sGagEndingPending = false;
            GSYS_SetNowEvent(gsys, ev);
        }
        return;
    }
    if (!sRedSavePending || !gameData || GSYS_CheckNowEvent(gsys) ||
        SaveControl_IsNewGameOverSave(GameData_GetSaveControl(gameData))) return;
    if (sSaveFailedZone && sSaveFailedZone == PlayerState_GetZoneID(GameData_GetPlayerState(gameData))) return;
    GameEvent *ev = GameEvent_Create(gsys, NULL, final_save, 0);
    if (ev) {
        sSaveFailedZone = 0;
        sRedSavePending = false;
        GSYS_SetNowEvent(gsys, ev);
    }
}

u16 unwritten_campaign_deposit_legacy_box_to_pc(GameData *gameData, BoxSaveAccessor *boxes)
{
    unwritten_reunion_on_pc_open(gameData);
    return unwritten_campaign_deposit_legacy_box_to_pc_ex(gameData, boxes, true);
}

u16 unwritten_campaign_deposit_legacy_box_to_pc_ex(GameData *gameData, BoxSaveAccessor *boxes, bool announce)
{
    if (gameData == NULL || boxes == NULL || (unwritten_is_bw1_era() && !unwritten_save_is_true_ending()) ||
        !unwritten_vault1_is_claimable() || !unwritten_legacy_box_has_unclaimed_team()) {
        return 0u;
    }
    u16 deposited = 0u;
    bool all_claimed = true;
    UnwrittenFlashReadFn rd = unwritten_save_get_flash_read();
    uint16_t vcount = (rd != NULL) ? unwritten_vault_read_begin(rd) : 0u;
    uint16_t start_idx = unwritten_save_get_vault_claimed_count();

    if (vcount != unwritten_save_get_state()->vault_mon_count) return 0u;
    if (vcount > 0u) {
        uint16_t i = start_idx;
        for (; i < vcount; i++) {
            uint8_t raw136[UNWRITTEN_BOX_MON_RAW_BYTES];
            if (!unwritten_vault_read_mon(rd, i, raw136)) {
                all_claimed = false;
                break;
            } else {
                BoxPkm boxCopy;
                memcpy(&boxCopy, raw136, sizeof(BoxPkm));
                if (!unwritten_keep_vault_mon(&boxCopy)) continue;
                if (BoxSaveAccessor_InsertPkm(boxes, &boxCopy)) {
                    deposited++;
                } else {
                    /* PC boxes full: preserve remaining vaulted Pokemon safely for next claim! */
                    all_claimed = false;
                    break;
                }
            }
        }
        unwritten_save_set_vault_claimed_count(i);
    } else {
        const UnwrittenSaveState *st = unwritten_save_get_state();
        uint16_t i = start_idx;
        for (; i < st->legacy_box_count && i < UNWRITTEN_LEGACY_BOX_MAX_MONS; i++) {
            BoxPkm boxCopy;
            memcpy(&boxCopy, st->legacy_box_mons[i], sizeof(BoxPkm));
            if (!unwritten_keep_vault_mon(&boxCopy)) continue;
            if (BoxSaveAccessor_InsertPkm(boxes, &boxCopy)) {
                deposited++;
            } else {
                all_claimed = false;
                break;
            }
        }
        unwritten_save_set_vault_claimed_count(i);
    }

    if (unwritten_ending() == UNWRITTEN_ENDING_ROSA) {
        if (all_claimed) unwritten_legacy_box_mark_claimed();
        return deposited;
    }

    /* Dump all vaulted Act I Bag items directly into the live Bag on Reunion (HM access stays badge-driven). */
    BagSave *bag = GameData_GetBag(gameData);
    uint32_t items_restored = 0u;
    bool stones_pending = bag == NULL && (unwritten_save_get_bw1_mega_stone_count() != 0u || unwritten_bag_snapshot_has_unclaimed());
    if (bag != NULL && unwritten_bag_snapshot_has_unclaimed()) {
        BagSave act1Bag;
        if (unwritten_bag_snapshot_load(&act1Bag, (uint32_t)sizeof(act1Bag))) {
            if (unwritten_reunion_claim_bag(bag, &act1Bag, unwritten_save_reunion()->bag_claimed)) {
                unwritten_bag_snapshot_mark_claimed();
            } else {
                stones_pending = true;
            }
            items_restored++;
        }
    }
    /* Legacy fallback: also ensure all recorded Act I Mega Stones are present in the Bag. */
    if (bag != NULL) {
        uint8_t mcount = unwritten_save_get_bw1_mega_stone_count();
        for (uint8_t i = 0u; i < mcount; i++) {
            uint16_t stone = unwritten_save_get_bw1_mega_stone(i);
            if (stone != 0u && BagSave_GetExistingItemCount(bag, stone) == 0u) {
                if (!BagSave_AddItem(bag, stone, 1u, HEAPID_USER)) {
                    stones_pending = true;
                } else {
                    items_restored++;
                }
            }
        }
    }

    if (stones_pending) {
        if (announce) {
            unwritten_ui_queue_announcement(SEQ_ME_ITEM, "Some items couldn't fit.",
                                       "Make room in your Bag and\ncheck the PC again.");
        }
    } else if (all_claimed && (deposited > 0u || items_restored > 0u || unwritten_save_get_bw1_mega_stone_count() > 0u)) {
        unwritten_legacy_box_mark_claimed();
        if (announce) {
            unwritten_ui_queue_announcement(
                SEQ_ME_KEYITEM,
                "Both Trainers' teams and items\nare together again!",
                "Check the PC for your Pok\xC3\xA9mon\nand your Bag for your items.");
        }
        NitroPort_Log("[unwritten] Legacy PC Reunion: restored %u BW1 Pokemon + %u Bag items\n",
                      (unsigned)deposited, (unsigned)items_restored);
    } else if (!all_claimed) {
        if (announce) {
            unwritten_ui_queue_announcement(
                SEQ_ME_ITEM,
                "Your PC Boxes filled up before\nevery Pok\xC3\xA9mon arrived.",
                "The rest stay safe until you\nfree up Box space.");
        }
        NitroPort_Log("[unwritten] Legacy PC partial deposit: %u restored, more remain safely in UWPC\n",
                      (unsigned)deposited);
    }
    return deposited;
}

void unwritten_campaign_on_bw1_trainer_defeated(GameData *gameData, u16 trainerId)
{
    if (gameData == NULL || !unwritten_is_bw1_era()) {
        return;
    }
    u16 rawTid = trainerId;
    if (UNWRITTEN_IS_BW1_TRAINER(trainerId)) {
        rawTid = (u16)(trainerId - UNWRITTEN_BW1_TRAINER_BASE);
    }
    uint16_t stone = 0u;
    const char *msg = NULL;
    switch (rawTid) {
    case 228u: /* Shauntal (BW1 tr_228) */
        unwritten_save_mark_bw1_e4_member_defeated(UNWRITTEN_HDR_FLAG_E4_SHAUNTAL);
        stone = 722u; /* Golurkite */
        msg = "Shauntal bestowed Golurkite upon\nyou for conquering her chamber!";
        break;
    case 230u: /* Grimsley (BW1 tr_230) */
        unwritten_save_mark_bw1_e4_member_defeated(UNWRITTEN_HDR_FLAG_E4_GRIMSLEY);
        stone = 676u; /* Sharpedonite */
        msg = "Grimsley tossed you Sharpedonite\nin honor of your bold gamble!";
        break;
    case 229u: /* Marshal (BW1 tr_229) */
        unwritten_save_mark_bw1_e4_member_defeated(UNWRITTEN_HDR_FLAG_E4_MARSHAL);
        stone = 673u; /* Galladite */
        msg = "Marshal entrusted you with Galladite\nfor matching his fighting spirit!";
        break;
    case 231u: /* Caitlin (BW1 tr_231) */
        unwritten_save_mark_bw1_e4_member_defeated(UNWRITTEN_HDR_FLAG_E4_CAITLIN);
        stone = 674u; /* Audinite */
        msg = "Caitlin gifted you Audinite for\nweathering her psychic calm!";
        break;
    case 232u: /* Ghetsis (BW1 tr_232) */
        stone = 652u; /* Tyranitarite */
        msg = "You claimed Ghetsis's Tyranitarite\namid the ruins of N's Castle!";
        break;
    default:
        return;
    }
    if (stone != 0u) {
        unwritten_save_record_bw1_mega_stone(stone);
        BagSave *bag = GameData_GetBag(gameData);
        if (bag != NULL && BagSave_GetExistingItemCount(bag, stone) == 0u) {
            (void)BagSave_AddItem(bag, stone, 1u, HEAPID_USER);
            if (msg != NULL) {
                unwritten_ui_queue_announcement(SEQ_ME_ITEM, msg, NULL);
            }
        }
    }
}

bool unwritten_memory_link_is_active(void)
{
    const UnwrittenSaveState *st = unwritten_save_get_state();
    return (!unwritten_is_bw1_era()) && (st != NULL) && (st->bw1_completed != 0u) && (st->memory_link_flags != 0u);
}

u8 unwritten_memory_link_get_gender(void)
{
    const UnwrittenSaveState *st = unwritten_save_get_state();
    return (st != NULL) ? st->bw1_gender : 0u;
}

u8 unwritten_memory_link_get_starter(void)
{
    const UnwrittenSaveState *st = unwritten_save_get_state();
    return (st != NULL) ? st->bw1_starter : 0u;
}

u16 unwritten_memory_link_get_var(u16 index)
{
    const UnwrittenSaveState *st = unwritten_save_get_state();
    if (st == NULL) {
        return 0u;
    }
    /* Exact BW1 -> BW2 wb_save_convert.c sEventVars[3]: 0=0x4030 starter, 1=0x408E, 2=0x40BC. */
    switch (index) {
    case 0u: return (u16)st->bw1_starter;
    case 1u: return st->bw1_works[0x008Eu];
    case 2u: return st->bw1_works[0x00BCu];
    default: return 0u;
    }
}

const u16 *unwritten_memory_link_get_player_name(void)
{
    const UnwrittenSaveState *st = unwritten_save_get_state();
    if (st != NULL && st->bw1_player_name[0] != 0u && st->bw1_player_name[0] != 0xFFFFu) {
        return st->bw1_player_name;
    }
    return bb2_default_memory_link_player_name();
}

u32 unwritten_bw1_remap_arc_file(u32 arcId, u32 fileId)
{
    if (!unwritten_map_is_past()) {
        return fileId;
    }
    switch (arcId) {
    case ARCID_TOWNMAP_GRA:
        return fileId < UNWRITTEN_BW1_TOWNMAP_GRA_COUNT ? UNWRITTEN_BW1_TOWNMAP_GRA_BASE + fileId : fileId;
    case ARCID_TOWNMAP_GRA + 1u: /* the places table (town_map_data.c) */
        return fileId < UNWRITTEN_BW1_TOWNMAP_DATA_FILE ? UNWRITTEN_BW1_TOWNMAP_DATA_FILE : fileId;
    case ARCID_POKEDEX_AREA:
        return fileId < UNWRITTEN_BW1_AREA_FILE_BASE ? UNWRITTEN_BW1_AREA_FILE_BASE + fileId : fileId;
    case ARCID_SYSTEM_MESSAGE:
        return fileId == TEXT_BANK_TOWN_MAP ? UNWRITTEN_BW1_TOWNMAP_TEXT_BANK : fileId;
    default:
        return fileId;
    }
}

static u16 *unwritten_badge_date_work(u8 badge)
{
    return badge < 8u ? unwritten_event_work_get_work_ptr(
                            (u16)(UNWRITTEN_BW1_WORK_BASE + (UNWRITTEN_BW1_WORK_BADGE_DATE - 0x4000u) + badge))
                      : NULL;
}

u32 unwritten_badge_case_file(u32 file)
{
    u32 starter = unwritten_memory_link_get_starter();
    if (starter > 2u) {
        starter = 0u;
    }
    switch (file) {
    case 28u: return UNWRITTEN_BW1_BADGE_CASE_BASE;                /* background chars */
    case 38u: return UNWRITTEN_BW1_BADGE_CASE_BASE + 1u + starter; /* screen, per Striaton brother */
    case 0u:  return UNWRITTEN_BW1_BADGE_CASE_BASE + 4u + starter; /* colour palettes */
    case 1u:  return UNWRITTEN_BW1_BADGE_CASE_BASE + 7u + starter; /* grey palettes */
    case 31u: return UNWRITTEN_BW1_BADGE_CASE_BASE + 10u;          /* badge sprites */
    case 4u:  return UNWRITTEN_BW1_BADGE_CASE_BASE + 11u;
    case 52u: return UNWRITTEN_BW1_BADGE_CASE_BASE + 12u;
    case 54u: return UNWRITTEN_BW1_BADGE_CASE_BASE + 13u;
    default:  return file;
    }
}

u16 unwritten_badge_case_leader_class(u8 badge)
{
    /* Snivy -> Chili, Tepig -> Cress, Oshawott -> Cilan; then Lenora, Burgh, Elesa, Clay, Skyla, Brycen, Drayden. */
    static const u16 kStriaton[3] = { 10u, 12u, 11u };
    static const u16 kLeaders[8] = { 0u, 19u, 113u, 112u, 117u, 114u, 54u, 118u };
    u8 starter = unwritten_memory_link_get_starter();
    if (badge == 0u) {
        return kStriaton[starter <= 2u ? starter : 0u];
    }
    return kLeaders[badge & 7u];
}

int unwritten_badge_case_model(u8 badge)
{
    /* Black 2 shares Basic, Insect, Bolt, Quake, Jet and Legend; it has no Trio or Freeze model. */
    static const s8 kModels[8] = { -1, 0, 2, 3, 4, 5, -1, 6 };
    return kModels[badge & 7u];
}

void unwritten_badge_case_get_date(u8 badge, u8 *year, u8 *month, u8 *day)
{
    const u16 *work = unwritten_badge_date_work(badge);
    u16 packed = work != NULL ? *work : 0u;
    *year = (u8)((packed >> 9) & 0x7Fu);
    *month = (u8)((packed >> 5) & 0x0Fu);
    *day = (u8)(packed & 0x1Fu);
}

void unwritten_campaign_on_bw1_badge_awarded(GameData *gameData, u8 badge_idx)
{
    u16 *dateWork = unwritten_badge_date_work(badge_idx);
    if (dateWork != NULL) {
        RTCDate date;
        RTC_GetCachedDate(&date);
        *dateWork = (u16)(((date.year & 0x7Fu) << 9) | ((date.month & 0x0Fu) << 5) | (date.day & 0x1Fu));
    }
    /* Fixed Point 3: Unique zero-overlap BW1 Gym Mega Stone rewards (Badges 2..7). */
    static const uint16_t kBw1BadgeMegaStone[8] = {
        0u,   /* Badge 0: Striaton Trio */
        0u,   /* Badge 1: Lenora */
        685u, /* Badge 2: Burgh   -> Beedrillite */
        665u, /* Badge 3: Elesa   -> Manectite */
        682u, /* Badge 4: Clay    -> Cameruptite */
        655u, /* Badge 5: Skyla   -> Aerodactylite */
        693u, /* Badge 6: Brycen  -> Froslassite */
        641u, /* Badge 7: Drayden -> Ampharosite */
    };
    static const char *const kBw1BadgeMegaMsg[8] = {
        NULL,
        NULL,
        "Burgh entrusted you with Beedrillite!\nSeek the Ancient Key Stone in the desert!",
        "Elesa entrusted you with Manectite\nin honor of your Volt Badge victory!",
        "Clay entrusted you with Cameruptite\nin honor of your Quake Badge victory!",
        "Skyla entrusted you with Aerodactylite\nin honor of your Jet Badge victory!",
        "Brycen entrusted you with Froslassite\nin honor of your Freeze Badge victory!",
        "Drayden entrusted you with Ampharosite\nin honor of your Legend Badge victory!",
    };
    if (badge_idx >= 8u || kBw1BadgeMegaStone[badge_idx] == 0u) {
        return;
    }
    uint16_t stone = kBw1BadgeMegaStone[badge_idx];
    unwritten_save_record_bw1_mega_stone(stone);
    if (gameData != NULL) {
        BagSave *bag = GameData_GetBag(gameData);
        if (bag != NULL && BagSave_GetExistingItemCount(bag, stone) == 0u) {
            (void)BagSave_AddItem(bag, stone, 1u, HEAPID_USER);
        }
    }
    if (kBw1BadgeMegaMsg[badge_idx] != NULL) {
        unwritten_ui_queue_announcement(SEQ_ME_ITEM, kBw1BadgeMegaMsg[badge_idx], NULL);
    }
    NitroPort_Log("[unwritten] BW1 Badge %u awarded unique Mega Stone item %u\n",
                  (unsigned)badge_idx, (unsigned)stone);
}

void unwritten_sinnoh_sync_badge_dates(GameData *gd)
{
    if (gd == NULL) return;
    EventWork *ew = GameData_GetEventWork(gd);
    if (ew == NULL) return;
    u16 *progress = EventWork_GetWorkPtr(ew, UNWRITTEN_SINNOH_STORY_WORK);
    uint8_t count = unwritten_sinnoh_badges(progress != NULL ? *progress : 0u);
    if (count == 0u) return;
    RTCDate d;
    RTC_GetDate(&d);
    u16 packed = (u16)((((u32)d.year & 0x7Fu) << 9) | (((u32)d.month & 0x0Fu) << 5) | ((u32)d.day & 0x1Fu));
    if (packed == 0u) packed = 1u;
    for (uint8_t i = 0u; i < count && i < 8u; ++i) {
        u16 *slot = EventWork_GetWorkPtr(ew, (u16)(UNWRITTEN_SINNOH_BADGE_DATE_WORK + i));
        if (slot != NULL && *slot == 0u) {
            *slot = packed;
        }
    }
}

u16 unwritten_sinnoh_badge_leader_class(u8 badge)
{
    static const u16 kSinnohLeaders[8] = { 99u, 47u, 208u, 206u, 205u, 203u, 209u, 210u };
    return kSinnohLeaders[badge & 7u];
}

bool unwritten_sinnoh_badge_obtained(GameData *gd, u8 badge)
{
    if (gd == NULL || badge >= 8u) return false;
    EventWork *ew = GameData_GetEventWork(gd);
    if (ew == NULL) return false;
    u16 *progress = EventWork_GetWorkPtr(ew, UNWRITTEN_SINNOH_STORY_WORK);
    return progress != NULL && unwritten_sinnoh_badges(*progress) > badge;
}

static bool unwritten_gd_in_sinnoh(GameData *gd)
{
    if (gd == NULL) return false;
    PlayerState *ps = GameData_GetPlayerState(gd);
    return ps != NULL && UNWRITTEN_IS_SINNOH_ZONE(PlayerState_GetZoneID(ps));
}

bool unwritten_sinnoh_badge_case_unlocked(GameData *gd)
{
    if (gd == NULL || unwritten_is_bw1_era()) return false;
    if (GFL_ArcSystemGetDataLength(ARCID_SYSTEM_MESSAGE, UNWRITTEN_SINNOH_BADGE_TEXT_BANK) == 0u) return false;
    if (unwritten_gd_in_sinnoh(gd)) return true;
    EventWork *ew = GameData_GetEventWork(gd);
    if (ew == NULL) return false;
    u16 *progress = EventWork_GetWorkPtr(ew, UNWRITTEN_SINNOH_STORY_WORK);
    return progress != NULL && *progress != 0u;
}

void unwritten_sinnoh_badge_get_date(GameData *gd, u8 badge, u8 *year, u8 *month, u8 *day)
{
    unwritten_sinnoh_sync_badge_dates(gd);
    u16 packed = 0u;
    if (gd != NULL && badge < 8u) {
        EventWork *ew = GameData_GetEventWork(gd);
        u16 *slot = ew != NULL ? EventWork_GetWorkPtr(ew, (u16)(UNWRITTEN_SINNOH_BADGE_DATE_WORK + badge)) : NULL;
        if (slot != NULL) packed = *slot;
    }
    if (year != NULL) *year = (u8)((packed >> 9) & 0x7Fu);
    if (month != NULL) *month = (u8)((packed >> 5) & 0x0Fu);
    if (day != NULL) *day = (u8)(packed & 0x1Fu);
}

static uint8_t unwritten_count_johto_badges(EventWork *ew)
{
    if (ew == NULL) {
        return 0u;
    }
    uint8_t jb = 0u;
    for (u16 f = 0x3F62u; f <= 0x3F69u; ++f) {
        if (EventWork_FlagGet(ew, f)) {
            ++jb;
        }
    }
    return jb;
}

u32 unwritten_get_effective_level_cap(u32 bw2_badge_mask)
{
    if (!unwritten_is_bw1_era()) {
        GameData *gd = (GameData *)bb2_get_cached_game_data();
        if (unwritten_gd_in_sinnoh(gd)) {
            if (bb2_battle_get_difficulty_mode() == 0u) {
                return 0u; /* Easy Mode disables level caps in all acts */
            }
            u16 over = bb2_get_level_cap_override();
            if (over > 99u) {
                return 0u;
            }
            EventWork *ew = GameData_GetEventWork(gd);
            u16 *prog = ew != NULL ? EventWork_GetWorkPtr(ew, UNWRITTEN_SINNOH_STORY_WORK) : NULL;
            u16 stage = prog != NULL ? *prog : 0u;
            u32 cap;
            if (stage >= UNWRITTEN_SINNOH_CHAMPION_STAGE) {
                cap = 100u;
            } else {
                /* Platinum Reforged Gym & Champion ace levels: Roark 14 .. Volkner 50, Cynthia 62. */
                static const uint8_t kSinnohBadgeCaps[9] = { 14u, 22u, 26u, 32u, 37u, 41u, 44u, 50u, 62u };
                uint8_t sb = unwritten_sinnoh_badges(stage);
                if (sb > 8u) sb = 8u;
                cap = kSinnohBadgeCaps[sb];
            }
            if (over > cap) {
                cap = over;
            }
            return cap;
        }
        uint8_t stage = unwritten_save_get_campaign_stage();
        if (stage >= UNWRITTEN_STAGE_ACT3_JOHTO) {
            if (bb2_battle_get_difficulty_mode() == 0u) {
                return 0u; /* Easy Mode disables level caps in all acts */
            }
            u16 over = bb2_get_level_cap_override();
            if (over > 99u) {
                return 0u;
            }
            SaveControl *sc = SaveControl_GetInstance();
            EventWork *ew = (sc != NULL) ? getConstDataBlock(sc) : NULL;
            uint8_t jb = unwritten_count_johto_badges(ew);
            uint16_t *vr_done = bb2_event_work_get_work_ptr(0x5182u);
            bool johto_vr_done = (vr_done != NULL && *vr_done != 0u);
            bool johto_hof_done = (ew != NULL && EventWork_FlagGet(ew, 0x352Bu));
            bool red_defeated = (ew != NULL && EventWork_FlagGet(ew, UNWRITTEN_RED_DEFEATED));
            u32 cap = unwritten_compute_act3_level_cap(stage, jb, johto_vr_done, johto_hof_done, red_defeated);
            if (over > cap) {
                cap = over;
            }
            return cap;
        }
        return bb2_get_level_cap(bw2_badge_mask);
    }
    if (bb2_battle_get_difficulty_mode() == 0u) {
        return 0u; /* Easy Mode disables level caps in both eras */
    }
    u16 over = bb2_get_level_cap_override();
    if (over > 99u) {
        return 0u;
    }
    /* Fixed Point 1: BW1 Act I level cap ladder (0..7 badges -> 15..48; 8 badges E4 -> 55; N/Ghetsis -> 58; Postgame -> 75). */
    static const uint8_t kBw1BadgeCaps[9] = { 15, 21, 25, 30, 35, 40, 44, 48, 55 };
    uint8_t badges = unwritten_bw1_badge_count();
    if (badges > 8u) {
        badges = 8u;
    }
    u32 cap = kBw1BadgeCaps[badges];
    if (badges >= 8u) {
        if (unwritten_save_get_state()->bw1_completed != 0u) {
            u8 current = unwritten_save_get_state()->return_cap;
            cap = current && current < 75u ? current : 75u; /* BW1 Postgame (East Unova / Alder / Cynthia / E4 Rematches) */
        } else if (unwritten_save_is_bw1_e4_cleared()) {
            cap = 58u; /* N's Castle (King N & Ghetsis Climax) */
        }
    }
    if (over > cap) {
        cap = over;
    }
    return cap;
}

u32 unwritten_apply_level_cap_and_get_level(BattleMon *mon, u32 *expInOut)
{
    if (!unwritten_is_bw1_era()) {
        return bb2_apply_level_cap_and_get_level(mon, expInOut);
    }
    u32 lvl = GetBattleMonStat(mon, BATTLEMON_LEVEL);
    u32 cap = unwritten_get_effective_level_cap(0u);
    if (cap != 0u && cap < 100u) {
        if (lvl > cap) {
            return 100u;
        }
        extern u32 PML_UtilGetPkmLvExp(u16 species, u16 form, u16 level);
        u32 edgeExp = PML_UtilGetPkmLvExp(mon->core.species, mon->form, (u16)(cap + 1u)) - 1u;
        if (mon->core.exp >= edgeExp) {
            return 100u;
        }
        if (expInOut != NULL) {
            u32 maxGain = edgeExp - mon->core.exp;
            if (*expInOut > maxGain) {
                *expInOut = maxGain;
            }
        }
    }
    return lvl;
}

BOOL unwritten_party_is_level_capped_for_candy(PartyPkm *pkm)
{
    if (pkm == NULL) {
        return FALSE;
    }
    u32 badgeMask = 0u;
    if (!unwritten_is_bw1_era()) {
        GameData *gd = (GameData *)bb2_get_cached_game_data();
        if (gd != NULL) {
            TrainerCardSave *tc = getTrainerCardDataBlkAddress(gd);
            if (tc != NULL) {
                badgeMask = ((const u32 *)tc)[1];
            }
        }
    }
    u32 cap = unwritten_get_effective_level_cap(badgeMask);
    if (cap == 0u || cap >= 100u) {
        return FALSE;
    }
    u32 lvl = PokemonParty_GetParam(pkm, PKM_PARAM_LEVEL, NULL);
    return (lvl >= cap) ? TRUE : FALSE;
}

static bool unwritten_copy_u16_name_if_valid(const u16 *src, u16 out_u16[8])
{
    if (src == NULL) return false;
    if (src[0] == 0u || src[0] == 0xFFFFu) return false;
    size_t i = 0u;
    for (; i < 7u; ++i) {
        u16 ch = src[i];
        if (ch == 0u || ch == 0xFFFFu) break;
        out_u16[i] = ch;
    }
    if (i == 0u) return false;
    out_u16[i] = 0xFFFFu;
    return true;
}

static void unwritten_copy_ascii_name_u16(const char *ascii, u16 out_u16[8])
{
    size_t i = 0u;
    for (; i < 7u && ascii[i] != '\0'; ++i) {
        out_u16[i] = (u16)(u8)ascii[i];
    }
    out_u16[i] = 0xFFFFu;
}

void unwritten_campaign_get_protagonist_name_u16(bool hilbert, u16 out_u16[8])
{
    extern GameSystem *GSYS_GetActive(void);
    GameSystem *gsys = GSYS_GetActive();
    GameData *gd = (gsys != NULL) ? GSYS_GetGameData(gsys) : NULL;
    PlayerInfo *live = (gd != NULL) ? GetGameDataPlayerInfo(gd) : NULL;
    const UnwrittenSaveState *st = unwritten_save_get_state();
    bool live_is_hilbert = unwritten_playing_hilbert();

    if (hilbert) {
        if (live_is_hilbert && live != NULL && unwritten_copy_u16_name_if_valid(GetPlayerName(live), out_u16)) {
            return;
        }
        if (!live_is_hilbert && (st->header_flags & UNWRITTEN_HDR_FLAG_PARTNER) != 0u) {
            PlayerInfo partner_copy;
            memcpy(&partner_copy, st->partner, sizeof(partner_copy));
            if (unwritten_copy_u16_name_if_valid(GetPlayerName(&partner_copy), out_u16)) {
                return;
            }
        }
        if (unwritten_copy_u16_name_if_valid(st->bw1_player_name, out_u16)) {
            return;
        }
        unwritten_copy_ascii_name_u16("Hilbert", out_u16);
        return;
    }

    if (!live_is_hilbert && live != NULL && unwritten_copy_u16_name_if_valid(GetPlayerName(live), out_u16)) {
        return;
    }
    if (live_is_hilbert && (st->header_flags & UNWRITTEN_HDR_FLAG_PARTNER) != 0u) {
        PlayerInfo partner_copy;
        memcpy(&partner_copy, st->partner, sizeof(partner_copy));
        if (unwritten_copy_u16_name_if_valid(GetPlayerName(&partner_copy), out_u16)) {
            return;
        }
    }
    unwritten_copy_ascii_name_u16("Rosa", out_u16);
}

void unwritten_campaign_get_protagonist_name_utf8(bool hilbert, char out_utf8[24])
{
    u16 raw[8];
    unwritten_campaign_get_protagonist_name_u16(hilbert, raw);
    size_t pos = 0u;
    for (size_t i = 0u; i < 7u && raw[i] != 0u && raw[i] != 0xFFFFu; ++i) {
        u16 ch = raw[i];
        if (ch < 0x80u && pos + 1u < 24u) {
            out_utf8[pos++] = (char)ch;
        } else if (ch < 0x800u && pos + 2u < 24u) {
            out_utf8[pos++] = (char)(0xC0u | (ch >> 6));
            out_utf8[pos++] = (char)(0x80u | (ch & 0x3Fu));
        }
    }
    out_utf8[pos] = '\0';
    if (pos == 0u) {
        strcpy(out_utf8, hilbert ? "Hilbert" : "Rosa");
    }
}

void unwritten_campaign_fill_wordset_slot(WordSet *wordSet, u32 index)
{
    if (wordSet == NULL || (index != 6u && index != 7u)) {
        return;
    }
    u16 name[8];
    /* Sinnoh imports Platinum's player placeholder into slot 6. Elsewhere
     * slots 6 and 7 explicitly address Hilbert and Rosa, including offstage. */
    bool hilbert = index == 6u;
    if (hilbert) {
        const u32 zone = unwritten_fracture_get_active_zone_id();
        if (zone - UNWRITTEN_SINNOH_ZONE_BASE < UNWRITTEN_SINNOH_ZONE_COUNT) {
            hilbert = unwritten_playing_hilbert();
        }
    }
    unwritten_campaign_get_protagonist_name_u16(hilbert, name);
    GFL_WordSetLoadString(wordSet, index, name);
}
