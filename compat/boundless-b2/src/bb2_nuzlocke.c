#include "bb2_nuzlocke.h"
#include "bb2_collection.h"
#include "bb2_compat.h"

#include "types.h"
#include "battle/battle_main.h"
#include "battle/battle_pokemon_param.h"
#include "constants/battle.h"
#include "constants/pokemon.h"
#include "field/player/player_state.h"
#include "gfl/input/input_key.h"
#include "gfl/input/input_ui.h"
#include "pml/pml_item.h"
#include "pml/pml_pokemon_party.h"
#include "system/battle/battle_setup.h"
#include "system/game/game_config.h"
#include "system/game/game_data.h"
#include "system/game/game_event_work.h"
#include "system/game/game_system.h"
#include "system/save_data/save_data_pokedex.h"
#include "system/save_data/save_data_save_control.h"
#include "system/save_data/save_data_trainer_data.h"
#include "system/zone/zone_data.h"

#include <stddef.h>
#ifdef __3DS__
#include <nitro_port_otel.h>
extern uint16_t LiveSyncExt_NormalizeSpecies(uint16_t species);
#endif

/* AL[6] constant table & UTF-16 string addresses (r27 base + dynamic delta for r29.1+) */
#define AL6_NUZ_STR_48          0x02235184u
#define AL6_NUZ_STR_47          0x02235200u
#define AL6_NUZ_STR_46          0x0223529Eu
#define AL6_NUZ_STR_45          0x02235324u
#define AL6_NUZ_STR_44          0x022353A4u
#define AL6_NUZ_STR_43          0x02235444u
#define AL6_NUZ_STR_42          0x02235598u
#define AL6_NUZ_STR_BALL_REFUSE 0x0223588Eu
#define AL6_NUZ_DUPES_EXC_TBL   0x0223591Au /* 48 * 4B: {u16 sp, u16 root} */
#define AL6_NUZ_DUPES_EXC_CNT   48u
#define AL6_NUZ_DUPES_DELTA_TBL 0x022359DAu /* 1086 * 1B */
#define AL6_NUZ_DUPES_MAX_SP    1085u
#define AL6_NUZ_PLACE_TBL       0x02235E18u /* 122 * 2B */
#define AL6_NUZ_PLACE_CNT       122u
#define AL6_NUZ_STR_GAMEOVER    0x02235F0Cu

static uint32_t sNuzPendingMask = 0u;
static bool sNuzAreaBlocked = false;
static bool sNuzBallRefused = false;
static bool sNuzDeadMenu = false;
static bool sNuzGameOver = false;
static int8_t sNuzAl6Resolved = 0; /* 0=unprobed, -1=absent/stripped, 1=ready */
static int32_t sNuzAl6Delta = 0;

static void resolve_nuz_al6_layout(void)
{
    if (sNuzAl6Resolved != 0) {
        return;
    }
    /* Anchor on the unique UTF-16LE string "You already met this area" in AL[6].
     * Works identically on Collection r27 (delta=0) and Collection r29.1 (delta=+0x2F0/+0x300). */
    static const uint8_t kBallNeedle[] = {
        'Y',0,'o',0,'u',0,' ',0,'a',0,'l',0,'r',0,'e',0,'a',0,'d',0,'y',0,' ',0,
        'm',0,'e',0,'t',0,' ',0,'t',0,'h',0,'i',0,'s',0,' ',0,'a',0,'r',0,'e',0,'a',0
    };
    uint32_t found = bb2_al6_find(kBallNeedle, sizeof(kBallNeedle));
    if (found == 0u) {
        sNuzAl6Resolved = -1;
        return;
    }
    int32_t delta = (int32_t)found - (int32_t)AL6_NUZ_STR_BALL_REFUSE;
    uint32_t place_addr = (uint32_t)((int32_t)AL6_NUZ_PLACE_TBL + delta);
    if (bb2_al6_ptr(place_addr, AL6_NUZ_PLACE_CNT * 2u) == NULL) {
        sNuzAl6Resolved = -1;
        return;
    }
    sNuzAl6Delta = delta;
    sNuzAl6Resolved = 1;
}

static inline uint32_t nuz_addr(uint32_t r27_addr)
{
    resolve_nuz_al6_layout();
    return (sNuzAl6Resolved > 0) ? (uint32_t)((int32_t)r27_addr + sNuzAl6Delta) : 0u;
}

static uint16_t rd16le(const uint8_t *p)
{
    return (uint16_t)p[0] | (uint16_t)((uint16_t)p[1] << 8);
}

static EventWork *get_active_event_work(void)
{
    SaveControl *sc = SaveControl_GetInstance();
    if (sc == NULL) {
        return NULL;
    }
    return getConstDataBlock(sc);
}

bool bb2_nuzlocke_is_supported(void)
{
    /* Auto-detect Nuzlocke data in AL[6] (built-in opt-in in Collection r29.1 Layer 1;
     * returns false on legacy ROMs where Nuzlocke was stripped out of AL[6]). */
    resolve_nuz_al6_layout();
    return sNuzAl6Resolved > 0;
}

bool bb2_nuzlocke_clause(uint32_t idx)
{
    EventWork *ew = get_active_event_work();
    if (ew == NULL) {
        return false;
    }
    if (!EventWork_FlagGet(ew, BB2_NUZ_FLAG_ACTIVE)) {
        return false;
    }
    if (idx == 0u) {
        return true;
    }
    if (idx <= 4u) {
        return EventWork_FlagGet(ew, (u16)(BB2_NUZ_FLAG_ACTIVE + idx)) != FALSE;
    }
    return false;
}

bool bb2_nuzlocke_is_pkm_dead(const void *party_pkm)
{
    if (party_pkm == NULL || !bb2_nuzlocke_clause(0u)) {
        return false;
    }
    return (PokemonParty_GetParam((PartyPkm *)party_pkm, PKM_PARAM_SPARE_WORD, NULL) & 1u) != 0u;
}

/* ============================================================================
 * New Game Intro Opt-In & Clauses
 * ============================================================================ */

void bb2_nuzlocke_intro_cmd(int32_t arg)
{
    if (arg == 0xFF) {
        sNuzPendingMask = 0u;
    } else if (arg >= 0 && arg < 8) {
        sNuzPendingMask |= (1u << (uint32_t)arg);
    }
}

void bb2_nuzlocke_intro_commit(void *save_control)
{
    SaveControl *save = (SaveControl *)save_control;
    if ((sNuzPendingMask & 1u) != 0u && save != NULL) {
        EventWork *ew = getConstDataBlock(save);
        if (ew != NULL) {
            for (uint32_t bit = 0u; bit <= 4u; bit++) {
                if ((sNuzPendingMask >> bit) & 1u) {
                    EventWork_FlagSet(ew, (u16)(BB2_NUZ_FLAG_ACTIVE + bit));
                }
            }
        }
        if ((sNuzPendingMask & (1u << 4)) != 0u) {
            TrainerDataSave *td = getTrainerDataBlkAddress(save);
            if (td != NULL) {
                Config_SetBattleStyle(&td->config, CONFIG_BATTLE_STYLE_SET);
            }
        }
    }
    sNuzPendingMask = 0u;
}

const uint16_t *bb2_nuzlocke_get_intro_string(uint32_t msg_id)
{
    uint32_t addr = 0u;
    switch (msg_id) {
    case 42u: addr = AL6_NUZ_STR_42; break;
    case 43u: addr = AL6_NUZ_STR_43; break;
    case 44u: addr = AL6_NUZ_STR_44; break;
    case 45u: addr = AL6_NUZ_STR_45; break;
    case 46u: addr = AL6_NUZ_STR_46; break;
    case 47u: addr = AL6_NUZ_STR_47; break;
    case 48u: addr = AL6_NUZ_STR_48; break;
    default:  return NULL;
    }
    return (const uint16_t *)bb2_al6_ptr(nuz_addr(addr), 2u);
}

/* ============================================================================
 * Set Battle Style Enforcement
 * ============================================================================ */

uint32_t bb2_nuzlocke_filter_battle_style(uint32_t style)
{
    if (bb2_col_is_battle_style_locked()) {
        return CONFIG_BATTLE_STYLE_SET;
    }
    return style;
}

/* ============================================================================
 * Area Tracking, Dupes Clause, Shiny Clause, Gifts & Poké Ball Refusal
 * ============================================================================ */

static int32_t find_area_flag_idx(uint16_t place_id)
{
    const uint8_t *tbl = bb2_al6_ptr(nuz_addr(AL6_NUZ_PLACE_TBL), AL6_NUZ_PLACE_CNT * 2u);
    if (tbl == NULL) {
        return -1;
    }
    for (uint32_t i = 0u; i < AL6_NUZ_PLACE_CNT; i++) {
        if (rd16le(tbl + i * 2u) == place_id) {
            return (int32_t)i;
        }
    }
    return -1;
}

static uint16_t dupes_family_root(uint16_t sp)
{
    if (sp > AL6_NUZ_DUPES_MAX_SP) {
        return sp;
    }
    const uint8_t *deltas = bb2_al6_ptr(nuz_addr(AL6_NUZ_DUPES_DELTA_TBL), AL6_NUZ_DUPES_MAX_SP + 1u);
    if (deltas == NULL) {
        return sp;
    }
    uint8_t d = deltas[sp];
    if (d != 0xFFu) {
        return (uint16_t)(sp - d);
    }
    const uint8_t *exc = bb2_al6_ptr(nuz_addr(AL6_NUZ_DUPES_EXC_TBL), AL6_NUZ_DUPES_EXC_CNT * 4u);
    if (exc != NULL) {
        for (uint32_t i = 0u; i < AL6_NUZ_DUPES_EXC_CNT; i++) {
            if (rd16le(exc + i * 4u) == sp) {
                return rd16le(exc + i * 4u + 2u);
            }
        }
    }
    return sp;
}

void bb2_nuzlocke_on_wild_battle_start(void *gsys_ptr, void *setup_ptr, bool is_special)
{
    GameSystem *gsys = (GameSystem *)gsys_ptr;
    BattleSetup *setup = (BattleSetup *)setup_ptr;

    sNuzAreaBlocked = false;
    sNuzBallRefused = false;

    if (gsys == NULL || setup == NULL || !bb2_nuzlocke_clause(0u)) {
        return;
    }
    if (is_special && !bb2_nuzlocke_clause(3u)) {
        return;
    }

    uint16_t place_id = (uint16_t)ZoneData_GetPlaceNameID(setup->fieldSituation.env.zoneId);
    int32_t idx = find_area_flag_idx(place_id);
    if (idx < 0) {
        return;
    }

    GameData *gd = GSYS_GetGameData(gsys);
    EventWork *ew = (gd != NULL) ? GameData_GetEventWork(gd) : get_active_event_work();
    if (ew == NULL) {
        return;
    }
    uint16_t flag_id = (uint16_t)(BB2_NUZ_AREA_FLAG_BASE + (uint32_t)idx);

    bool shiny_override = false;
    PokemonParty *foe_party = setup->party[1];
    if (bb2_nuzlocke_clause(2u) && foe_party != NULL) {
        u32 cnt = PokemonParty_GetPkmCount(foe_party);
        for (u32 i = 0u; i < cnt; i++) {
            PartyPkm *foe = PokemonParty_GetPkm(foe_party, i);
            if (foe != NULL && PokemonParty_IsRare(foe)) {
                shiny_override = true;
                break;
            }
        }
    }

    if (EventWork_FlagGet(ew, flag_id)) {
        sNuzAreaBlocked = !shiny_override;
#ifdef __3DS__
        {
            NitroOtelAttr attrs[3];
            NitroOtel_AttrInt(&attrs[0], "game.zone.id", (int64_t)setup->fieldSituation.env.zoneId);
            NitroOtel_AttrBool(&attrs[1], "game.nuzlocke.blocked", sNuzAreaBlocked ? 1 : 0);
            NitroOtel_AttrBool(&attrs[2], "game.nuzlocke.shiny_override", shiny_override ? 1 : 0);
            NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_DEBUG, "game.nuzlocke", attrs, 3u,
                                    "nuzlocke area encounter %s (zone=%u shiny_override=%u)",
                                    sNuzAreaBlocked ? "blocked" : "allowed",
                                    (unsigned)setup->fieldSituation.env.zoneId,
                                    shiny_override ? 1u : 0u);
        }
#endif
        return;
    }

    if (bb2_nuzlocke_clause(1u) && gd != NULL && foe_party != NULL &&
        PokemonParty_GetPkmCount(foe_party) > 0u) {
        PokemonDexSave *dex = GameData_GetPokedex(gd);
        PartyPkm *foe0 = PokemonParty_GetPkm(foe_party, 0);
        if (dex != NULL && foe0 != NULL) {
            uint16_t sp0 = (uint16_t)PokemonParty_GetParam(foe0, PKM_PARAM_SPECIES, NULL);
            uint16_t root = dupes_family_root(sp0);
            for (uint16_t s = 1u; s <= AL6_NUZ_DUPES_MAX_SP; s++) {
                if (dupes_family_root(s) == root && PokemonDex_IsCaught(dex, s)) {
                    /* Dupes clause: area remains unused, cannot catch this dupe (unless shiny clause) */
                    sNuzAreaBlocked = !shiny_override;
                    return;
                }
            }
        }
    }

    EventWork_FlagSet(ew, flag_id);
}

void bb2_nuzlocke_on_gift_pkm(void *game_data)
{
    GameData *gd = (GameData *)game_data;
    if (gd == NULL || !bb2_nuzlocke_clause(3u)) {
        return;
    }
    PlayerState *ps = GameData_GetPlayerState(gd);
    EventWork *ew = GameData_GetEventWork(gd);
    if (ps == NULL || ew == NULL) {
        return;
    }
    uint16_t place_id = (uint16_t)ZoneData_GetPlaceNameID(PlayerState_GetZoneID(ps));
    int32_t idx = find_area_flag_idx(place_id);
    if (idx >= 0) {
        EventWork_FlagSet(ew, (u16)(BB2_NUZ_AREA_FLAG_BASE + (uint32_t)idx));
    }
}

bool bb2_nuzlocke_check_ball_blocked(void *main_module, bool stock_blocked)
{
    BattleMainModule *mm = (BattleMainModule *)main_module;
    if (stock_blocked) {
        sNuzBallRefused = false;
        return true;
    }
    if (sNuzAreaBlocked && mm != NULL && BattleSetup_GetBattleType(mm) == BTL_TYPE_WILD) {
        sNuzBallRefused = true;
        return true;
    }
    sNuzBallRefused = false;
    return false;
}

const uint16_t *bb2_nuzlocke_get_ball_refused_msg(void)
{
    if (!sNuzBallRefused) {
        return NULL;
    }
    return (const uint16_t *)bb2_al6_ptr(nuz_addr(AL6_NUZ_STR_BALL_REFUSE), 2u);
}

/* ============================================================================
 * Post-Battle Fainted -> Dead Mark & Revive Blocks
 * ============================================================================ */

void bb2_nuzlocke_on_battle_return(void *party_ptr)
{
    PokemonParty *party = (PokemonParty *)party_ptr;
    sNuzAreaBlocked = false;
    sNuzBallRefused = false;

    if (party == NULL || !bb2_nuzlocke_clause(0u)) {
        return;
    }
    u32 count = PokemonParty_GetPkmCount(party);
    for (u32 i = 0u; i < count; i++) {
        PartyPkm *pkm = PokemonParty_GetPkm(party, i);
        if (pkm == NULL) {
            continue;
        }
        if (PokemonParty_GetParam(pkm, PKM_PARAM_SPECIES_VALID, NULL) != 0u &&
            PokemonParty_GetParam(pkm, PKM_PARAM_EGG_OR_BAD_EGG, NULL) == 0u &&
            PokemonParty_GetParam(pkm, PKM_PARAM_HP, NULL) == 0u) {
            u32 w = PokemonParty_GetParam(pkm, PKM_PARAM_SPARE_WORD, NULL);
            if ((w & 1u) == 0u) {
                PokemonParty_SetParam(pkm, PKM_PARAM_SPARE_WORD, w | 1u);
#ifdef __3DS__
                {
                    NitroOtelAttr attrs[3];
                    uint16_t sp = LiveSyncExt_NormalizeSpecies(
                        (uint16_t)PokemonParty_GetParam(pkm, PKM_PARAM_SPECIES, NULL));
                    uint8_t lv = (uint8_t)PokemonParty_GetParam(pkm, PKM_PARAM_LEVEL, NULL);
                    NitroOtel_AttrInt(&attrs[0], "game.party.slot", (int64_t)i);
                    NitroOtel_AttrInt(&attrs[1], "game.pokemon.species", (int64_t)sp);
                    NitroOtel_AttrInt(&attrs[2], "game.pokemon.level", (int64_t)lv);
                    NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_WARN, "game.nuzlocke", attrs, 3u,
                                            "nuzlocke pokemon died slot=%u species=%u lv=%u",
                                            (unsigned)i, (unsigned)sp, (unsigned)lv);
                }
#endif
            }
        }
    }
}

bool bb2_nuzlocke_blocks_field_revive(const void *party_pkm, uint16_t item_id, int heap_id)
{
    if (!bb2_nuzlocke_is_pkm_dead(party_pkm)) {
        return false;
    }
    if (GetItemParam(item_id, ITEM_PARAM_REVIVE, (HeapID)heap_id) != 0u ||
        GetItemParam(item_id, ITEM_PARAM_REVIVE_ALL, (HeapID)heap_id) != 0u) {
        return true;
    }
    return false;
}

bool bb2_nuzlocke_blocks_battle_revive(void *main_module, void *target_mon)
{
    BattleMainModule *mm = (BattleMainModule *)main_module;
    BattleMon *mon = (BattleMon *)target_mon;
    if (mm == NULL || mon == NULL || !bb2_nuzlocke_clause(0u)) {
        return false;
    }
    return MonIDToClientID(GetMonID(mon)) == GetPlayerClientID(mm);
}

/* ============================================================================
 * Party Screen Grayscale & Release-Only Menu
 * ============================================================================ */

void bb2_nuzlocke_grayscale_palette(uint16_t *pal16)
{
    if (pal16 == NULL || !bb2_nuzlocke_clause(0u)) {
        return;
    }
    for (int i = 1; i < 16; i++) {
        uint16_t c = pal16[i];
        uint32_t r = c & 31u;
        uint32_t g = (c >> 5) & 31u;
        uint32_t b = (c >> 10) & 31u;
        uint32_t lum = (77u * r + 150u * g + 29u * b) >> 8;
        pal16[i] = (uint16_t)(lum * 0x0421u);
    }
}

void bb2_nuzlocke_set_dead_menu(bool active)
{
    sNuzDeadMenu = active;
}

bool bb2_nuzlocke_is_dead_menu(void)
{
    return sNuzDeadMenu;
}

/* ============================================================================
 * Whiteout Game-Over Screen (ov295)
 * ============================================================================ */

const uint16_t *bb2_nuzlocke_get_gameover_msg(void)
{
    if (!bb2_nuzlocke_clause(0u)) {
        sNuzGameOver = false;
        return NULL;
    }
    const uint16_t *msg = (const uint16_t *)bb2_al6_ptr(nuz_addr(AL6_NUZ_STR_GAMEOVER), 2u);
    sNuzGameOver = (msg != NULL);
    return msg;
}

uint32_t bb2_nuzlocke_filter_gameover_keys(uint32_t keys)
{
    if (!sNuzGameOver) {
        return keys;
    }
    if (keys & PAD_BUTTON_START) {
        GFL_HIDDoSoftReset(0);
    }
    keys &= PAD_BUTTON_A;
    if (keys & PAD_BUTTON_A) {
        sNuzGameOver = false;
        EventWork *ew = get_active_event_work();
        if (ew != NULL) {
            EventWork_FlagReset(ew, BB2_NUZ_FLAG_ACTIVE);
        }
    }
    return keys;
}
