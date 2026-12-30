/*
 * Boundless Black 2 debug-only Testbed GameThread RPC & Mock Battle Engine.
 *
 * Strictly compiled ONLY when PORT_DEBUG == 1 (`resident-debug`).
 * In production builds (`PORT_DEBUG == 0`), this translation unit compiles to
 * zero symbols and zero bytes.
 */

#include "bb2_testbed.h"
#include "bb2_species_ids.h"

#if defined(PORT_DEBUG) && PORT_DEBUG

#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <nitro_port_testbed.h>

#include "battle/battle_event.h"
#include "battle/battle_field.h"
#include "battle/battle_main.h"
#include "battle/battle_pokemon_param.h"
#include "battle/battle_result.h"
#include "battle/handler/handler_item_handlers.h"
#include "battle/server/server.h"
#include "battle/server/server_calculation.h"
#include "constants/battle.h"
#include "constants/pokemon.h"
#include "field/encounter/encounter.h"
#include "field/event/event_battle.h"
#include "field/event/event_map_change.h"
#include "field/field_internal.h"
#include "field/player/player_state.h"
#include "field/script/script.h"
#include "gfl/gfl_gf_standard.h"
#include "gfl/gfl_random.h"
#include "gfl/heap/heap.h"
#include "pml/pml_pokemon_party.h"
#include "system/battle/battle_setup.h"
#include "system/game/game_data.h"
#include "system/game/game_event_work.h"
#include "system/game/game_field_event.h"
#include "system/game/game_playtime.h"
#include "system/game/game_system.h"
#include "system/player/player_my_status.h"
#include "system/save_data/save_data_bag.h"
#include "system/save_data/save_data_save_control.h"
#include "system/save_data/save_data_trainer_game_info.h"
#include "system/ui/ui_key_info.h"

#include "bb2_ext_save.h"
#include "bb2_nuzlocke.h"
#include "bb2_pml.h"

extern GameSystem *GSYS_GetActive(void);
extern uint8_t LiveSyncExt_GetJohtoBadgeMask(void);
extern uint8_t LiveSyncExt_GetJohtoLeague(void);
extern void NitroPort_CardFlush(void);
extern u32 FieldWeather_GetWeatherId(FieldWeather *weather);
extern void GameData_SetSeason(GameData *gameData, u8 season);
extern GameEvent *EventScriptCall_Create(GameSystem *gsys, u16 scriptId, FieldActor *actor, HeapID heapId);
extern int snprintf(char *s, size_t n, const char *fmt, ...);
#ifndef ENCOUNTER_MODE_NORMAL
#define ENCOUNTER_MODE_NORMAL 0
#endif

static int tb_atoi(const char *s)
{
    int sign = 1, val = 0;
    if (s == NULL) return 0;
    while (*s == ' ' || *s == '\t') s++;
    if (*s == '-') { sign = -1; s++; }
    else if (*s == '+') s++;
    while (*s >= '0' && *s <= '9') {
        val = val * 10 + (*s - '0');
        s++;
    }
    return sign * val;
}

/* ==========================================================================
 * JSON Builder (bounded, zero heap allocs)
 * ========================================================================== */

typedef struct JsonBuf {
    char *buf;
    size_t len;
    size_t cap;
} JsonBuf;

static void jb_init(JsonBuf *jb, char *buf, size_t cap)
{
    jb->buf = buf;
    jb->len = 0;
    jb->cap = cap;
    if (cap > 0) buf[0] = '\0';
}

static void jb_raw(JsonBuf *jb, const char *s)
{
    while (*s && jb->len + 1 < jb->cap) {
        jb->buf[jb->len++] = *s++;
    }
    if (jb->cap > 0) jb->buf[jb->len] = '\0';
}

/* Use newlib snprintf directly via macro to avoid MSL's incompatible vsnprintf ABI. */
#define jb_printf(jb, ...)                                                                        \
    do {                                                                                          \
        JsonBuf *_jb = (jb);                                                                      \
        if (_jb->len + 1 < _jb->cap) {                                                            \
            int _jb_n = snprintf(_jb->buf + _jb->len, _jb->cap - _jb->len, __VA_ARGS__);          \
            if (_jb_n > 0) {                                                                      \
                size_t _jb_add = (size_t)_jb_n;                                                   \
                _jb->len = (_jb->len + _jb_add >= _jb->cap) ? (_jb->cap - 1) : (_jb->len + _jb_add); \
                _jb->buf[_jb->len] = '\0';                                                        \
            }                                                                                     \
        }                                                                                         \
    } while (0)

static void jb_str(JsonBuf *jb, const char *s)
{
    jb_raw(jb, "\"");
    if (s != NULL) {
        while (*s && jb->len + 2 < jb->cap) {
            unsigned char c = (unsigned char)*s++;
            if (c == '"' || c == '\\') {
                jb_printf(jb, "\\%c", (char)c);
            } else if (c == '\n') {
                jb_raw(jb, "\\n");
            } else if (c == '\r') {
                jb_raw(jb, "\\r");
            } else if (c == '\t') {
                jb_raw(jb, "\\t");
            } else if (c >= 0x20u) {
                jb->buf[jb->len++] = (char)c;
                jb->buf[jb->len] = '\0';
            }
        }
    }
    jb_raw(jb, "\"");
}

static void tb_u16_to_utf8(const u16 *src, size_t maxUnits, char *dst, size_t dstSize)
{
    size_t i = 0, o = 0;
    if (dstSize == 0) return;
    if (src == NULL) { dst[0] = '\0'; return; }
    while (i < maxUnits) {
        u16 ch = src[i++];
        if (ch == 0xFFFFu || ch == 0x0000u) break;
        if (ch < 0x80u) {
            if (o + 1 >= dstSize) break;
            dst[o++] = (char)ch;
        } else if (ch < 0x800u) {
            if (o + 2 >= dstSize) break;
            dst[o++] = (char)(0xC0u | (ch >> 6));
            dst[o++] = (char)(0x80u | (ch & 0x3Fu));
        } else {
            if (o + 3 >= dstSize) break;
            dst[o++] = (char)(0xE0u | (ch >> 12));
            dst[o++] = (char)(0x80u | ((ch >> 6) & 0x3Fu));
            dst[o++] = (char)(0x80u | (ch & 0x3Fu));
        }
    }
    dst[o] = '\0';
}

/* ==========================================================================
 * Live Runtime Tracking State
 * ========================================================================== */

static BattleMainModule *sActiveBattle;
static u16 sBattleTurn;
static u16 sLastMoveId;
static u16 sLastEffectId;
static s32 sActiveOverlayId = -1;
static int sLastWaitingForCmd = -1;
static int sHandlerInstalled;

/* Pending field action (consumed cleanly inside FieldEventProvider_*_CheckForEvent) */
enum {
    TB_FIELD_ACT_NONE = 0,
    TB_FIELD_ACT_WARP,
    TB_FIELD_ACT_SCRIPT,
    TB_FIELD_ACT_BATTLE_TRAINER,
    TB_FIELD_ACT_BATTLE_WILD,
    TB_FIELD_ACT_BATTLE_CUSTOM,
};

typedef struct TbMonSpec {
    u16 species;      /* romSpecies */
    u8 level;
    u8 form;
    int ability;      /* -1 = default */
    int item;         /* -1 = none/default */
    int nature;       /* -1 = default */
    int shiny;        /* -1 = random, 0 = never, 1 = forced */
    int gender;       /* -1 = default, 0 = male, 1 = female */
    int hp;           /* -1 = full */
    int status;       /* -1 = none, 0..6 */
    int hiddenAbility;
    int hasMoves;
    u16 moves[4];
    int hasIvs;
    u8 ivs[6];        /* HP, Atk, Def, SpA, SpD, Spe */
    int hasEvs;
    u8 evs[6];
} TbMonSpec;

typedef struct TbPendingFieldAction {
    int kind;
    /* Warp */
    u16 warpZone;
    s32 warpX;
    s32 warpY;
    s32 warpZ;
    u16 warpDir;
    /* Script */
    u16 scriptId;
    /* Battle */
    u32 battleStyle;
    u32 trainerId;
    u32 trainerId2;
    u32 partnerId;
    int noBlackout;
    int asTrainer;
    int hasAiFlags;
    u32 aiFlags;
    int hasBgType;
    u32 bgType;
    int hasTerrain;
    u32 terrain;
    int hasWeather;
    u8 weather;
    int hasBgm;
    u16 bgm;
    int hasRngSeed;
    u32 rngSeed;
    int foeCount;
    TbMonSpec foes[6];
    int hasPlayerOverride;
    int playerCount;
    TbMonSpec players[6];
} TbPendingFieldAction;

static TbPendingFieldAction sPendingField;

/* ==========================================================================
 * Helpers: Species, Status, Style, Pokemon Builder
 * ========================================================================== */

static u16 tb_resolve_rom_species(int number, int isRomSpecies)
{
    if (number <= 0) return 1;
    if (isRomSpecies) return (u16)number;
    return bb2_national_dex_to_rom_species((u16)number);
}

static u32 tb_parse_style(const char *s)
{
    if (s == NULL) return BTL_STYLE_SINGLE;
    if (strcmp(s, "double") == 0 || strcmp(s, "1") == 0) return BTL_STYLE_DOUBLE;
    if (strcmp(s, "triple") == 0 || strcmp(s, "2") == 0) return BTL_STYLE_TRIPLE;
    if (strcmp(s, "rotation") == 0 || strcmp(s, "3") == 0) return BTL_STYLE_ROTATION;
    return BTL_STYLE_SINGLE;
}

static const char *tb_style_name(u32 style)
{
    switch (style) {
    case BTL_STYLE_DOUBLE: return "double";
    case BTL_STYLE_TRIPLE: return "triple";
    case BTL_STYLE_ROTATION: return "rotation";
    default: return "single";
    }
}

static int tb_parse_status_str(const char *s)
{
    if (s == NULL || s[0] == '\0' || strcmp(s, "none") == 0) return 0;
    if (strcmp(s, "par") == 0) return 1;
    if (strcmp(s, "slp") == 0) return 2;
    if (strcmp(s, "frz") == 0) return 3;
    if (strcmp(s, "brn") == 0) return 4;
    if (strcmp(s, "psn") == 0) return 5;
    if (strcmp(s, "tox") == 0) return 6;
    return 0;
}

static const char *tb_status_name(int st)
{
    switch (st) {
    case 1: return "par";
    case 2: return "slp";
    case 3: return "frz";
    case 4: return "brn";
    case 5: return "psn";
    case 6: return "tox";
    default: return "none";
    }
}

static void tb_init_mon_spec(TbMonSpec *m)
{
    memset(m, 0, sizeof(*m));
    m->species = 25; /* Pikachu fallback */
    m->level = 50;
    m->ability = -1;
    m->item = -1;
    m->nature = -1;
    m->shiny = -1;
    m->gender = -1;
    m->hp = -1;
    m->status = -1;
}

static int tb_parse_mon_spec(const char *json, TbMonSpec *m)
{
    int iv = 0;
    int isRomSpecies = 0;
    char sbuf[32] = "";
    char arr[256] = "";

    tb_init_mon_spec(m);
    if (json == NULL) return 0;
    NitroTestbed_JsonGetBool(json, "internal_species", &isRomSpecies);
    if (NitroTestbed_JsonGetInt(json, "species", &iv)) {
        m->species = tb_resolve_rom_species(iv, isRomSpecies);
    }
    if (NitroTestbed_JsonGetInt(json, "level", &iv)) {
        if (iv < 1) iv = 1;
        if (iv > 100) iv = 100;
        m->level = (u8)iv;
    }
    if (NitroTestbed_JsonGetInt(json, "form", &iv)) {
        if (iv < 0) iv = 0;
        if (iv > 31) iv = 31;
        m->form = (u8)iv;
    }
    if (NitroTestbed_JsonGetInt(json, "ability", &iv)) m->ability = iv;
    if (NitroTestbed_JsonGetInt(json, "item", &iv) ||
        NitroTestbed_JsonGetInt(json, "held_item", &iv)) m->item = iv;
    if (NitroTestbed_JsonGetInt(json, "nature", &iv)) m->nature = iv;
    if (NitroTestbed_JsonGetBool(json, "shiny", &iv)) m->shiny = iv ? 1 : 0;
    if (NitroTestbed_JsonGetBool(json, "hidden_ability", &iv)) m->hiddenAbility = iv ? 1 : 0;
    if (NitroTestbed_JsonGetInt(json, "gender", &iv)) m->gender = iv;
    if (NitroTestbed_JsonGetInt(json, "hp", &iv)) m->hp = iv;
    if (NitroTestbed_JsonGetStr(json, "status", sbuf, sizeof(sbuf))) {
        m->status = tb_parse_status_str(sbuf);
    } else if (NitroTestbed_JsonGetInt(json, "status", &iv)) {
        m->status = iv;
    }

    if (NitroTestbed_JsonGetSub(json, "moves", arr, sizeof(arr)) && arr[0] == '[') {
        char elem[32];
        int i;
        m->hasMoves = 1;
        for (i = 0; i < 4; i++) {
            m->moves[i] = 0;
            if (NitroTestbed_JsonArrayAt(arr, i, elem, sizeof(elem))) {
                m->moves[i] = (u16)tb_atoi(elem);
            }
        }
    }
    if (NitroTestbed_JsonGetSub(json, "ivs", arr, sizeof(arr))) {
        if (arr[0] == '[') {
            char elem[16];
            int i;
            m->hasIvs = 1;
            for (i = 0; i < 6; i++) {
                m->ivs[i] = 31;
                if (NitroTestbed_JsonArrayAt(arr, i, elem, sizeof(elem))) {
                    int v = tb_atoi(elem);
                    m->ivs[i] = (u8)(v < 0 ? 0 : (v > 31 ? 31 : v));
                }
            }
        } else {
            int v = tb_atoi(arr);
            int i;
            m->hasIvs = 1;
            if (v < 0) v = 0;
            if (v > 31) v = 31;
            for (i = 0; i < 6; i++) m->ivs[i] = (u8)v;
        }
    }
    if (NitroTestbed_JsonGetSub(json, "evs", arr, sizeof(arr)) && arr[0] == '[') {
        char elem[16];
        int i;
        m->hasEvs = 1;
        for (i = 0; i < 6; i++) {
            m->evs[i] = 0;
            if (NitroTestbed_JsonArrayAt(arr, i, elem, sizeof(elem))) {
                int v = tb_atoi(elem);
                m->evs[i] = (u8)(v < 0 ? 0 : (v > 252 ? 252 : v));
            }
        }
    }
    return 1;
}

static void tb_build_party_pkm(PartyPkm *pkm, const TbMonSpec *m, u32 trainerId)
{
    u32 pid;
    u32 rareMode = (m->shiny == 1) ? PID_RARE_ALWAYS : (m->shiny == 0 ? PID_RARE_NEVER : PID_RARE_RANDOM);
    u32 sex = (m->gender >= 0 && m->gender <= 1) ? (u32)m->gender : 0u;
    u32 abSlot = m->hiddenAbility ? 2u : 0u;
    BOOL wasEnc;

    memset(pkm, 0, sizeof(*pkm));
    pid = PML_GenPID(trainerId, m->species, m->form, sex, abSlot, rareMode);
    PokemonParty_CreatePkm(pkm, m->species, m->level, (u64)trainerId, PKM_IVS_RANDOM, (u64)pid);

    wasEnc = PokemonParty_DecryptPkm(pkm);
    if (m->form > 0) {
        PokemonParty_SetParam(pkm, PKM_PARAM_FORM, m->form);
    }
    if (m->nature >= 0 && m->nature < 25) {
        PokemonParty_SetParam(pkm, PKM_PARAM_NATURE, (u32)m->nature);
    }
    if (m->hiddenAbility) {
        PokemonParty_SetHiddenAbil(pkm, m->species, m->form);
    }
    if (m->ability >= 0) {
        PokemonParty_SetParam(pkm, PKM_PARAM_ABILITY, (u32)m->ability);
    }
    if (m->item >= 0) {
        PokemonParty_SetParam(pkm, PKM_PARAM_ITEM, (u32)m->item);
    }
    if (m->hasIvs) {
        PokemonParty_SetParam(pkm, PKM_PARAM_IV_HP, m->ivs[0]);
        PokemonParty_SetParam(pkm, PKM_PARAM_IV_ATTACK, m->ivs[1]);
        PokemonParty_SetParam(pkm, PKM_PARAM_IV_DEFENSE, m->ivs[2]);
        PokemonParty_SetParam(pkm, PKM_PARAM_IV_SP_ATTACK, m->ivs[3]);
        PokemonParty_SetParam(pkm, PKM_PARAM_IV_SP_DEFENSE, m->ivs[4]);
        PokemonParty_SetParam(pkm, PKM_PARAM_IV_SPEED, m->ivs[5]);
    }
    if (m->hasEvs) {
        PokemonParty_SetParam(pkm, PKM_PARAM_EV_HP, m->evs[0]);
        PokemonParty_SetParam(pkm, PKM_PARAM_EV_ATTACK, m->evs[1]);
        PokemonParty_SetParam(pkm, PKM_PARAM_EV_DEFENSE, m->evs[2]);
        PokemonParty_SetParam(pkm, PKM_PARAM_EV_SP_ATTACK, m->evs[3]);
        PokemonParty_SetParam(pkm, PKM_PARAM_EV_SP_DEFENSE, m->evs[4]);
        PokemonParty_SetParam(pkm, PKM_PARAM_EV_SPEED, m->evs[5]);
    }
    if (m->hasMoves) {
        int i;
        for (i = 0; i < 4; i++) {
            PokemonParty_SetMove(pkm, m->moves[i], (u8)i);
        }
    } else {
        PokemonParty_SetDefaultMoves(pkm);
    }
    PokemonParty_EncryptPkm(pkm, wasEnc);

    PokemonParty_RecalcStats(pkm);
    PokemonParty_Recover(pkm);
    if (m->hp >= 0) {
        u32 maxHp = PokemonParty_GetParam(pkm, PKM_PARAM_MAX_HP, NULL);
        u32 hp = (u32)m->hp;
        if (hp > maxHp) hp = maxHp;
        PokemonParty_SetParam(pkm, PKM_PARAM_HP, hp);
    }
    if (m->status > 0 && m->status <= 6) {
        /* Party status encoding: 1=par,2=slp,3=frz,4=brn,5=psn */
        u32 pstatus = (m->status == 6) ? 5u : (u32)m->status;
        PokemonParty_SetStatusCond(pkm, pstatus);
    }
}

/* ==========================================================================
 * Live Inspection JSON Serialization
 * ========================================================================== */

static const char *tb_battle_phase_name(BattleMainModule *mm)
{
    BattleServer *srv;
    if (mm == NULL || mm->server == NULL) return "init";
    srv = mm->server;
    if (srv->proc == BattleServer_ProcStart) return "intro";
    if (srv->proc == BattleServer_ProcSelectAction) return "select_action";
    if (srv->proc == BattleServer_ProcChangePokemonEndTurn) return "switch_end_turn";
    if (srv->proc == BattleServer_ProcChangePokemonMidTurn) return "switch_mid_turn";
    if (srv->proc == BattleServer_ProcAskEscape) return "ask_escape";
    if (srv->proc == BattleServer_ProcBattleEnd || srv->proc == BattleServer_ProcWaitExit ||
        srv->proc == BattleServer_ProcTrainerEnd || srv->proc == BattleServer_ProcWildWindow ||
        srv->proc == BattleServer_ProcWildLose) {
        return "ending";
    }
    return "executing";
}

extern BOOL BB2_TestbedCommandReady(BattleViewCore *core);

static int tb_battle_waiting_for_cmd(BattleMainModule *mm)
{
    if (mm == NULL || mm->server == NULL) return 0;
    /* The server can already be selecting while the client still animates the previous turn. */
    if (mm->server->proc == BattleServer_ProcSelectAction)
        return BB2_TestbedCommandReady(mm->viewCore);
    return (mm->server->proc == BattleServer_ProcChangePokemonEndTurn ||
            mm->server->proc == BattleServer_ProcChangePokemonMidTurn ||
            mm->server->proc == BattleServer_ProcAskEscape) ? 1 : 0;
}

static void tb_write_party_mon_json(JsonBuf *jb, PartyPkm *pkm, int slot)
{
    BoxPkm *bp = PokemonParty_GetBoxPkm(pkm);
    BOOL wasEnc = PML_PkmDecrypt(bp);
    u16 romSpecies = (u16)PML_PkmGetParam(bp, PKM_PARAM_SPECIES, NULL);
    u16 nationalDex = bb2_rom_species_to_national_dex(romSpecies);
    u16 nameRaw[16];
    char nick[32];

    memset(nameRaw, 0, sizeof(nameRaw));
    PML_PkmGetParam(bp, PKM_PARAM_NICKNAME_RAW, nameRaw);
    tb_u16_to_utf8(nameRaw, 12, nick, sizeof(nick));

    jb_printf(jb, "{\"slot\":%d,\"species\":%u,\"internal_species\":%u,\"form\":%u,"
                  "\"level\":%u,\"hp\":%u,\"max_hp\":%u,\"status\":%u,"
                  "\"ability\":%u,\"held_item\":%u,\"nature\":%u,\"shiny\":%s,\"egg\":%s,"
                  "\"gender\":%u,\"exp\":%lu,\"friendship\":%u,\"nickname\":",
              slot, (unsigned)nationalDex, (unsigned)romSpecies,
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_FORM, NULL),
              (unsigned)PokemonParty_GetParam(pkm, PKM_PARAM_LEVEL, NULL),
              (unsigned)PokemonParty_GetParam(pkm, PKM_PARAM_HP, NULL),
              (unsigned)PokemonParty_GetParam(pkm, PKM_PARAM_MAX_HP, NULL),
              (unsigned)PokemonParty_GetParam(pkm, PKM_PARAM_STATUS, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_ABILITY, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_ITEM, NULL),
              (unsigned)PML_PkmGetNature(bp),
              PML_PkmIsRare(bp) ? "true" : "false",
              PML_PkmGetParam(bp, PKM_PARAM_IS_EGG, NULL) ? "true" : "false",
              (unsigned)PML_PkmGetSex(bp),
              (unsigned long)PML_PkmGetParam(bp, PKM_PARAM_EXP, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_HAPPINESS, NULL));
    jb_str(jb, nick);
    jb_printf(jb, ",\"stats\":{\"atk\":%u,\"def\":%u,\"spa\":%u,\"spd\":%u,\"spe\":%u},"
                  "\"ivs\":[%u,%u,%u,%u,%u,%u],"
                  "\"evs\":[%u,%u,%u,%u,%u,%u],"
                  "\"moves\":[%u,%u,%u,%u],\"pp\":[%u,%u,%u,%u]}",
              (unsigned)PokemonParty_GetParam(pkm, PKM_PARAM_ATTACK, NULL),
              (unsigned)PokemonParty_GetParam(pkm, PKM_PARAM_DEFENSE, NULL),
              (unsigned)PokemonParty_GetParam(pkm, PKM_PARAM_SP_ATTACK, NULL),
              (unsigned)PokemonParty_GetParam(pkm, PKM_PARAM_SP_DEFENSE, NULL),
              (unsigned)PokemonParty_GetParam(pkm, PKM_PARAM_SPEED, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_IV_HP, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_IV_ATTACK, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_IV_DEFENSE, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_IV_SP_ATTACK, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_IV_SP_DEFENSE, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_IV_SPEED, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_EV_HP, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_EV_ATTACK, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_EV_DEFENSE, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_EV_SP_ATTACK, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_EV_SP_DEFENSE, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_EV_SPEED, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_MOVE1, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_MOVE2, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_MOVE3, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_MOVE4, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_MOVE1_PP, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_MOVE2_PP, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_MOVE3_PP, NULL),
              (unsigned)PML_PkmGetParam(bp, PKM_PARAM_MOVE4_PP, NULL));
    PML_PkmReEncrypt(bp, wasEnc);
}

static void tb_write_bag_pocket_json(JsonBuf *jb, const BagItem *items, u32 maxSlots)
{
    u32 i;
    int first = 1;
    jb_raw(jb, "[");
    for (i = 0; i < maxSlots; i++) {
        if (items[i].item != 0 && items[i].count != 0) {
            if (!first) jb_raw(jb, ",");
            first = 0;
            jb_printf(jb, "{\"id\":%u,\"count\":%u}", (unsigned)items[i].item, (unsigned)items[i].count);
        }
    }
    jb_raw(jb, "]");
}

static int tb_bmon_status_code(const BattleMon *bm)
{
    if (bm == NULL) return 0;
    if (CheckCondition(bm, CONDITION_PARALYSIS)) return 1;
    if (CheckCondition(bm, CONDITION_SLEEP)) return 2;
    if (CheckCondition(bm, CONDITION_FREEZE)) return 3;
    if (CheckCondition(bm, CONDITION_BURN)) return 4;
    if (CheckCondition(bm, CONDITION_POISON)) {
        return Condition_IsBadlyPoisoned(bm->core.conditions[CONDITION_POISON]) ? 6 : 5;
    }
    return 0;
}

static void tb_write_battle_mon_json(JsonBuf *jb, const BattleMon *bm)
{
    int i, firstCond = 1, firstMove = 1, firstDmg = 1;
    u16 nationalDex = bb2_rom_species_to_national_dex(bm->core.species);
    int st = tb_bmon_status_code(bm);

    jb_printf(jb, "{\"mon_id\":%u,\"species\":%u,\"internal_species\":%u,\"form\":%u,"
                  "\"level\":%u,\"appeared\":%s,\"hp\":%u,\"max_hp\":%u,\"fainted\":%s,"
                  "\"status\":\"%s\",\"ability\":%u,\"base_ability\":%u,"
                  "\"held_item\":%u,\"consumed_item\":%u,\"type1\":%u,\"type2\":%u,"
                  "\"turns_on_field\":%u,\"previous_move_used\":%u,\"substitute_hp\":%u,"
                  "\"stats\":{\"atk\":%u,\"def\":%u,\"spa\":%u,\"spd\":%u,\"spe\":%u},"
                  "\"stat_stages\":{\"atk\":%d,\"def\":%d,\"spa\":%d,\"spd\":%d,\"spe\":%d,\"acc\":%d,\"eva\":%d},",
              (unsigned)bm->core.monId, (unsigned)nationalDex, (unsigned)bm->core.species,
              (unsigned)bm->form, (unsigned)bm->core.level,
              bm->core.appeared ? "true" : "false",
              (unsigned)bm->core.hp, (unsigned)bm->core.maxHP,
              bm->core.hp == 0 ? "true" : "false",
              tb_status_name(st),
              (unsigned)bm->ability, (unsigned)bm->core.baseAbility,
              (unsigned)bm->core.heldItem, (unsigned)bm->core.consumedItem,
              (unsigned)bm->type1, (unsigned)bm->type2,
              (unsigned)bm->turnsOnField, (unsigned)bm->previousMoveUsed,
              (unsigned)bm->substituteHP,
              (unsigned)bm->attack, (unsigned)bm->defense,
              (unsigned)bm->specialAttack, (unsigned)bm->specialDefense, (unsigned)bm->speed,
              (int)bm->statStages.attack - 6, (int)bm->statStages.defense - 6,
              (int)bm->statStages.specialAttack - 6, (int)bm->statStages.specialDefense - 6,
              (int)bm->statStages.speed - 6, (int)bm->statStages.accuracy - 6,
              (int)bm->statStages.evasion - 6);

    jb_raw(jb, "\"moves\":[");
    for (i = 0; i < 4; i++) {
        u16 mid = bm->moves[i].surface.id ? bm->moves[i].surface.id : bm->moves[i].truth.id;
        if (mid != 0) {
            if (!firstMove) jb_raw(jb, ",");
            firstMove = 0;
            jb_printf(jb, "{\"slot\":%d,\"id\":%u,\"pp\":%u,\"max_pp\":%u}",
                      i, (unsigned)mid, (unsigned)bm->moves[i].surface.pp,
                      (unsigned)bm->moves[i].surface.maxPP);
        }
    }
    jb_raw(jb, "],\"conditions\":{");
    for (i = 1; i < CONDITION_ID_COUNT; i++) {
        if (bm->core.conditions[i].raw != 0) {
            if (!firstCond) jb_raw(jb, ",");
            firstCond = 0;
            jb_printf(jb, "\"%d\":%lu", i, (unsigned long)bm->core.conditions[i].raw);
        }
    }
    jb_raw(jb, "},\"damage_records\":[");
    for (i = 0; i < 3; i++) {
        u8 cnt = bm->damageRecordCounts[i];
        u8 r;
        if (cnt > 6) cnt = 6;
        for (r = 0; r < cnt; r++) {
            const BattleMonDamageRecord *dr = &bm->damageRecords[i][r];
            if (dr->move || dr->damage) {
                if (!firstDmg) jb_raw(jb, ",");
                firstDmg = 0;
                jb_printf(jb, "{\"turn_slot\":%d,\"move\":%u,\"damage\":%u,\"type\":%u,\"attacker_id\":%u,\"attacker_pos\":%u}",
                          i, (unsigned)dr->move, (unsigned)dr->damage, (unsigned)dr->type,
                          (unsigned)dr->attackerId, (unsigned)dr->attackerPosition);
            }
        }
    }
    jb_raw(jb, "]}");
}

static void tb_write_battle_json(JsonBuf *jb)
{
    BattleMainModule *mm = sActiveBattle;
    BattlePokemonCon *pcon;
    int i, first = 1;

    if (mm == NULL || mm->setup == NULL) {
        jb_raw(jb, "{\"in_battle\":false}");
        return;
    }

    pcon = (mm->pokemonCons[1].mainModule == mm) ? &mm->pokemonCons[1] : &mm->pokemonCons[0];
    jb_printf(jb, "{\"in_battle\":true,\"phase\":\"%s\",\"waiting_for_command\":%s,"
                  "\"kind\":\"%s\",\"style\":\"%s\",\"turn\":%u,"
                  "\"trainers\":[%u,%u],\"weather\":%u,\"weather_turns\":%lu,"
                  "\"trick_room\":%s,\"gravity\":%s,\"wonder_room\":%s,\"magic_room\":%s,"
                  "\"last_move\":%u,\"last_effect\":%u,\"rng_seed\":%lu,\"calculation_rng\":%lu,\"ai_draws\":%lu,\"mons\":{",
              tb_battle_phase_name(mm),
              tb_battle_waiting_for_cmd(mm) ? "true" : "false",
              (mm->setup->battleType == 0) ? "wild" : "trainer",
              tb_style_name(mm->setup->battleStyle),
              (unsigned)sBattleTurn,
              (unsigned)(mm->setup->trainers[1] ? mm->setup->trainers[1]->trainerId : 0),
              (unsigned)(mm->setup->trainers[3] ? mm->setup->trainers[3]->trainerId : 0),
              (unsigned)GetFieldWeather(),
              (unsigned long)FieldStatusGetWeatherTurns(),
              IsFieldEffectActive(FIELD_CONDITION_TRICK_ROOM) ? "true" : "false",
              IsFieldEffectActive(FIELD_CONDITION_GRAVITY) ? "true" : "false",
              IsFieldEffectActive(FIELD_CONDITION_WONDER_ROOM) ? "true" : "false",
              IsFieldEffectActive(FIELD_CONDITION_MAGIC_ROOM) ? "true" : "false",
              (unsigned)sLastMoveId, (unsigned)sLastEffectId,
              (unsigned long)mm->rand.x, (unsigned long)BB2_TestbedCalculationState(),
              (unsigned long)BB2_TestbedAIDraws());

    for (i = 0; i < 24; i++) {
        BattleMon *bm = pcon->mons[i];
        if (bm != NULL && bm->core.species != 0 && bm->core.maxHP > 0) {
            if (!first) jb_raw(jb, ",");
            first = 0;
            jb_printf(jb, "\"%d\":", i);
            tb_write_battle_mon_json(jb, bm);
        }
    }
    jb_raw(jb, "}}");
}

static int tb_cmd_state(const char *paramsJson, char *outJson, size_t outCap)
{
    GameSystem *gsys = GSYS_GetActive();
    GameData *gd = gsys ? GSYS_GetGameData(gsys) : NULL;
    Field *field = gsys ? GSYS_GetField(gsys) : NULL;
    SaveControl *save = gd ? GameData_GetSaveControl(gd) : NULL;
    PlayerInfo *pinfo = gd ? GetGameDataPlayerInfo(gd) : NULL;
    PlayerState *ps = gd ? GameData_GetPlayerState(gd) : NULL;
    int includeBag = 1, includeParty = 1, includeBattle = 1;
    JsonBuf jb;

    NitroTestbed_JsonGetBool(paramsJson, "include_bag", &includeBag);
    NitroTestbed_JsonGetBool(paramsJson, "include_party", &includeParty);
    NitroTestbed_JsonGetBool(paramsJson, "include_battle", &includeBattle);

    jb_init(&jb, outJson, outCap);
    jb_printf(&jb, "{\"platform\":\"3ds\",\"frame\":%lu,\"paused\":%s,\"fast_forward\":%d,"
                   "\"active_overlay\":%ld,\"in_game\":%s,\"in_overworld\":%s,"
                   "\"in_battle\":%s,\"has_active_event\":%s",
              (unsigned long)NitroPort_TestbedGetGameFrame(),
              NitroPort_TestbedIsPaused() ? "true" : "false",
              NitroPort_TestbedGetSpeedOverride(),
              (long)sActiveOverlayId,
              (gd != NULL && pinfo != NULL && !PlayerInfo_IsNameEmpty(pinfo)) ? "true" : "false",
              (field != NULL && sActiveBattle == NULL && !GSYS_CheckNowEvent(gsys)) ? "true" : "false",
              sActiveBattle != NULL ? "true" : "false",
              (gsys != NULL && GSYS_CheckNowEvent(gsys)) ? "true" : "false");

    if (ps != NULL) {
        VecFx32 *pos = PlayerState_GetWPosition(ps);
        u16 zoneId = PlayerState_GetZoneID(ps);
        u16 dir = PlayerState_CalculationDirection(ps);
        int gx = pos ? (int)(pos->x >> 16) : 0;
        int gy = pos ? (int)(pos->y >> 16) : 0;
        int gz = pos ? (int)(pos->z >> 16) : 0;
        u32 fldWeather = (field != NULL && field->weatherSystem != NULL)
                             ? FieldWeather_GetWeatherId(field->weatherSystem) : 0u;
        jb_printf(&jb, ",\"location\":{\"zone_id\":%u,\"grid_x\":%d,\"grid_y\":%d,\"grid_z\":%d,"
                       "\"x\":%ld,\"y\":%ld,\"z\":%ld,\"facing\":%u,\"ex_state\":%lu,"
                       "\"is_rail\":%s,\"weather\":%lu}",
                  (unsigned)zoneId, gx, gy, gz,
                  pos ? (long)pos->x : 0L, pos ? (long)pos->y : 0L, pos ? (long)pos->z : 0L,
                  (unsigned)dir, (unsigned long)FieldPlayerState_GetExState(ps),
                  PlayerState_IsRail(ps) ? "true" : "false", (unsigned long)fldWeather);
    }

    if (gd != NULL && save != NULL && pinfo != NULL && !PlayerInfo_IsNameEmpty(pinfo)) {
        char name[24];
        u32 fullId = getIDAsUInt(pinfo);
        TrainerGameInfoSave *tgi = getTrainerGameInfoAddress(save);
        KeyInfoSave *ki = getKeyInfoSaveBlk(save);
        PlayTime *pt = SaveControl_GetPlayTime(save);
        u8 unovaBadges = tgi ? (u8)(tgi->badges & 0xFFu) : 0u;
        u8 johtoBadges = LiveSyncExt_GetJohtoBadgeMask();
        u32 playSec = pt ? ((u32)PlayTime_GetHours(pt) * 3600u +
                            (u32)PlayTime_GetMinutes(pt) * 60u +
                            (u32)PlayTime_GetSeconds(pt)) : 0u;
        tb_u16_to_utf8(GetPlayerName(pinfo), 8, name, sizeof(name));
        jb_raw(&jb, ",\"trainer\":{\"name\":");
        jb_str(&jb, name);
        jb_printf(&jb, ",\"tid\":%u,\"sid\":%u,\"gender\":%u,\"money\":%lu,"
                       "\"unova_badges\":%u,\"johto_badges\":%u,\"johto_league\":%u,"
                       "\"difficulty\":%u,\"level_cap\":%lu,\"season\":%u,"
                       "\"time_of_day\":%u,\"play_seconds\":%lu,\"nuzlocke\":%s}",
                  (unsigned)(fullId & 0xFFFFu), (unsigned)(fullId >> 16),
                  (unsigned)getTrainerGender(pinfo),
                  (unsigned long)(tgi ? tgi->cash : 0u),
                  (unsigned)unovaBadges, (unsigned)johtoBadges,
                  (unsigned)LiveSyncExt_GetJohtoLeague(),
                  (unsigned)(ki ? GetGameDifficulty(ki) : GAME_DIFFICULTY_NORMAL),
                  (unsigned long)bb2_get_level_cap(unovaBadges),
                  (unsigned)GameData_GetSeason(gd),
                  (unsigned)GameData_GetDayPeriod(gd),
                  (unsigned long)playSec,
                  bb2_nuzlocke_clause(0) ? "true" : "false");

        if (includeParty) {
            PokemonParty *party = GameData_GetParty(gd);
            jb_raw(&jb, ",\"party\":[");
            if (party != NULL) {
                int cnt = PokemonParty_GetPkmCount(party);
                int i;
                if (cnt > 6) cnt = 6;
                for (i = 0; i < cnt; i++) {
                    if (i > 0) jb_raw(&jb, ",");
                    tb_write_party_mon_json(&jb, PokemonParty_GetPkm(party, (u32)i), i);
                }
            }
            jb_raw(&jb, "]");
        }

        if (includeBag) {
            BagSave *bag = GameData_GetBag(gd);
            jb_raw(&jb, ",\"bag\":{");
            if (bag != NULL) {
                jb_raw(&jb, "\"items\":");
                tb_write_bag_pocket_json(&jb, bag->items, BAG_ITEMS_MAX);
                jb_raw(&jb, ",\"key_items\":");
                tb_write_bag_pocket_json(&jb, bag->keyItems, BAG_KEY_ITEMS_MAX);
                jb_raw(&jb, ",\"tms\":");
                tb_write_bag_pocket_json(&jb, bag->tmsHms, BAG_TMS_HMS_MAX);
                jb_raw(&jb, ",\"medicine\":");
                tb_write_bag_pocket_json(&jb, bag->medicine, BAG_MEDICINE_MAX);
                jb_raw(&jb, ",\"berries\":");
                tb_write_bag_pocket_json(&jb, bag->berries, BAG_BERRIES_MAX);
            }
            jb_raw(&jb, "}");
        }
    }

    if (includeBattle) {
        jb_raw(&jb, ",\"battle\":");
        tb_write_battle_json(&jb);
    }

    jb_raw(&jb, "}");
    return 0;
}

/* ==========================================================================
 * Mutation & Battle Control Commands
 * ========================================================================== */

static int tb_cmd_party_set(const char *paramsJson, char *outJson, size_t outCap)
{
    GameSystem *gsys = GSYS_GetActive();
    GameData *gd = gsys ? GSYS_GetGameData(gsys) : NULL;
    PokemonParty *party = gd ? GameData_GetParty(gd) : NULL;
    PlayerInfo *pinfo = gd ? GetGameDataPlayerInfo(gd) : NULL;
    TbMonSpec spec;
    PartyPkm pkm;
    int slot = 0;
    u32 tid;

    if (party == NULL || pinfo == NULL) {
        snprintf(outJson, outCap, "not in game");
        return -1;
    }
    NitroTestbed_JsonGetInt(paramsJson, "slot", &slot);
    if (slot < 0 || slot >= 6) {
        snprintf(outJson, outCap, "slot out of range 0..5");
        return -1;
    }
    tb_parse_mon_spec(paramsJson, &spec);
    tid = getIDAsUInt(pinfo);
    tb_build_party_pkm(&pkm, &spec, tid);

    if (slot < (int)PokemonParty_GetPkmCount(party)) {
        PartyPkm *dst = PokemonParty_GetPkm(party, (u32)slot);
        memcpy(dst, &pkm, sizeof(PartyPkm));
    } else {
        PokemonParty_AddPkm(party, &pkm);
        slot = (int)PokemonParty_GetPkmCount(party) - 1;
    }
    snprintf(outJson, outCap, "{\"slot\":%d,\"species\":%u,\"level\":%u,\"party_count\":%lu}",
             slot, (unsigned)bb2_rom_species_to_national_dex(spec.species),
             (unsigned)spec.level, (unsigned long)PokemonParty_GetPkmCount(party));
    return 0;
}

static int tb_cmd_battle_trigger(const char *paramsJson, char *outJson, size_t outCap)
{
    GameSystem *gsys = GSYS_GetActive();
    Field *field = gsys ? GSYS_GetField(gsys) : NULL;
    char mode[24] = "wild";
    char styleStr[24] = "single";
    char arrBuf[8192];
    char elemBuf[1024];
    int iv = 0;
    uint32_t uv = 0;

    if (gsys == NULL || field == NULL) {
        snprintf(outJson, outCap, "must be in overworld field to trigger battle");
        return -1;
    }
    if (sActiveBattle != NULL) {
        snprintf(outJson, outCap, "already in battle");
        return -1;
    }

    memset(&sPendingField, 0, sizeof(sPendingField));
    sPendingField.noBlackout = 1;
    NitroTestbed_JsonGetStr(paramsJson, "mode", mode, sizeof(mode));
    if (NitroTestbed_JsonGetStr(paramsJson, "style", styleStr, sizeof(styleStr))) {
        sPendingField.battleStyle = tb_parse_style(styleStr);
    } else if (NitroTestbed_JsonGetInt(paramsJson, "style", &iv)) {
        sPendingField.battleStyle = (u32)iv;
    }
    NitroTestbed_JsonGetBool(paramsJson, "no_blackout", &sPendingField.noBlackout);
    if (NitroTestbed_JsonGetInt(paramsJson, "bg_type", &iv)) { sPendingField.hasBgType = 1; sPendingField.bgType = (u32)iv; }
    if (NitroTestbed_JsonGetInt(paramsJson, "terrain", &iv)) { sPendingField.hasTerrain = 1; sPendingField.terrain = (u32)iv; }
    if (NitroTestbed_JsonGetInt(paramsJson, "weather", &iv)) { sPendingField.hasWeather = 1; sPendingField.weather = (u8)iv; }
    if (NitroTestbed_JsonGetInt(paramsJson, "bgm", &iv)) { sPendingField.hasBgm = 1; sPendingField.bgm = (u16)iv; }
    if (NitroTestbed_JsonGetU32(paramsJson, "rng_seed", &uv)) { sPendingField.hasRngSeed = 1; sPendingField.rngSeed = uv; }
    if (NitroTestbed_JsonGetU32(paramsJson, "ai_flags", &uv)) { sPendingField.hasAiFlags = 1; sPendingField.aiFlags = uv; }

    /* Optional player party override for any battle mode */
    if (NitroTestbed_JsonGetSub(paramsJson, "player_party", arrBuf, sizeof(arrBuf)) && arrBuf[0] == '[') {
        int i = 0;
        while (i < 6 && NitroTestbed_JsonArrayAt(arrBuf, i, elemBuf, sizeof(elemBuf))) {
            tb_parse_mon_spec(elemBuf, &sPendingField.players[i]);
            i++;
        }
        if (i > 0) {
            sPendingField.hasPlayerOverride = 1;
            sPendingField.playerCount = i;
        }
    }

    if (strcmp(mode, "trainer") == 0) {
        if (!NitroTestbed_JsonGetU32(paramsJson, "trainer_id", &uv) || uv == 0) {
            snprintf(outJson, outCap, "trainer mode requires trainer_id > 0");
            return -1;
        }
        sPendingField.trainerId = uv;
        if (NitroTestbed_JsonGetU32(paramsJson, "trainer_id2", &uv)) sPendingField.trainerId2 = uv;
        if (NitroTestbed_JsonGetU32(paramsJson, "partner_id", &uv)) sPendingField.partnerId = uv;
        sPendingField.kind = TB_FIELD_ACT_BATTLE_TRAINER;
        snprintf(outJson, outCap, "{\"queued\":true,\"mode\":\"trainer\",\"trainer_id\":%lu,\"style\":\"%s\"}",
                 (unsigned long)sPendingField.trainerId, tb_style_name(sPendingField.battleStyle));
        return 0;
    }

    if (strcmp(mode, "custom") == 0) {
        int asTrainer = 1;
        if (NitroTestbed_JsonGetSub(paramsJson, "foe_party", arrBuf, sizeof(arrBuf)) && arrBuf[0] == '[') {
            int i = 0;
            while (i < 6 && NitroTestbed_JsonArrayAt(arrBuf, i, elemBuf, sizeof(elemBuf))) {
                tb_parse_mon_spec(elemBuf, &sPendingField.foes[i]);
                i++;
            }
            sPendingField.foeCount = i;
        }
        if (sPendingField.foeCount <= 0) {
            snprintf(outJson, outCap, "custom mode requires non-empty foe_party");
            return -1;
        }
        NitroTestbed_JsonGetBool(paramsJson, "as_trainer", &asTrainer);
        sPendingField.asTrainer = asTrainer ? 1 : 0;
        sPendingField.trainerId = 1;
        if (NitroTestbed_JsonGetU32(paramsJson, "trainer_id", &uv) && uv > 0) sPendingField.trainerId = uv;
        sPendingField.kind = TB_FIELD_ACT_BATTLE_CUSTOM;
        snprintf(outJson, outCap, "{\"queued\":true,\"mode\":\"custom\",\"as_trainer\":%s,\"foe_count\":%d,\"style\":\"%s\"}",
                 sPendingField.asTrainer ? "true" : "false", sPendingField.foeCount,
                 tb_style_name(sPendingField.battleStyle));
        return 0;
    }

    /* Default: wild battle (single or double via foe_party or top-level species/level) */
    if (NitroTestbed_JsonGetSub(paramsJson, "foe_party", arrBuf, sizeof(arrBuf)) && arrBuf[0] == '[') {
        int i = 0;
        while (i < 2 && NitroTestbed_JsonArrayAt(arrBuf, i, elemBuf, sizeof(elemBuf))) {
            tb_parse_mon_spec(elemBuf, &sPendingField.foes[i]);
            i++;
        }
        sPendingField.foeCount = i;
    } else {
        tb_parse_mon_spec(paramsJson, &sPendingField.foes[0]);
        sPendingField.foeCount = 1;
        if (NitroTestbed_JsonGetInt(paramsJson, "species2", &iv) && iv > 0) {
            int lv2 = sPendingField.foes[0].level;
            int fm2 = 0;
            tb_init_mon_spec(&sPendingField.foes[1]);
            sPendingField.foes[1].species = tb_resolve_rom_species(iv, 0);
            if (NitroTestbed_JsonGetInt(paramsJson, "level2", &lv2)) sPendingField.foes[1].level = (u8)lv2;
            if (NitroTestbed_JsonGetInt(paramsJson, "form2", &fm2)) sPendingField.foes[1].form = (u8)fm2;
            sPendingField.foeCount = 2;
            sPendingField.battleStyle = BTL_STYLE_DOUBLE;
        }
    }
    sPendingField.kind = TB_FIELD_ACT_BATTLE_WILD;
    snprintf(outJson, outCap, "{\"queued\":true,\"mode\":\"wild\",\"species\":%u,\"level\":%u,\"foe_count\":%d}",
             (unsigned)bb2_rom_species_to_national_dex(sPendingField.foes[0].species),
             (unsigned)sPendingField.foes[0].level, sPendingField.foeCount);
    return 0;
}

static void tb_apply_battle_mon_patch(BattleMon *bm, const char *paramsJson, int isServer)
{
    int iv = 0;
    char sbuf[32] = "";
    char sub[256] = "";

    if (NitroTestbed_JsonGetInt(paramsJson, "max_hp", &iv) && iv > 0) bm->core.maxHP = (u16)iv;
    if (NitroTestbed_JsonGetInt(paramsJson, "hp", &iv) && iv >= 0) {
        bm->core.hp = (u16)((u16)iv > bm->core.maxHP ? bm->core.maxHP : (u16)iv);
    }
    if (NitroTestbed_JsonGetInt(paramsJson, "level", &iv) && iv >= 1 && iv <= 100) bm->core.level = (u8)iv;
    if (NitroTestbed_JsonGetInt(paramsJson, "type1", &iv) && iv >= 0 && iv < 18) bm->type1 = (u8)iv;
    if (NitroTestbed_JsonGetInt(paramsJson, "type2", &iv) && iv >= 0 && iv < 18) bm->type2 = (u8)iv;
    if (NitroTestbed_JsonGetInt(paramsJson, "substitute_hp", &iv) && iv >= 0) bm->substituteHP = (u16)iv;

    if (NitroTestbed_JsonGetSub(paramsJson, "stats", sub, sizeof(sub)) && sub[0] == '{') {
        if (NitroTestbed_JsonGetInt(sub, "atk", &iv)) bm->attack = (u16)iv;
        if (NitroTestbed_JsonGetInt(sub, "def", &iv)) bm->defense = (u16)iv;
        if (NitroTestbed_JsonGetInt(sub, "spa", &iv)) bm->specialAttack = (u16)iv;
        if (NitroTestbed_JsonGetInt(sub, "spd", &iv)) bm->specialDefense = (u16)iv;
        if (NitroTestbed_JsonGetInt(sub, "spe", &iv)) bm->speed = (u16)iv;
    }
    if (NitroTestbed_JsonGetSub(paramsJson, "stages", sub, sizeof(sub)) && sub[0] == '{') {
        if (NitroTestbed_JsonGetInt(sub, "atk", &iv)) bm->statStages.attack = (s8)(iv + 6);
        if (NitroTestbed_JsonGetInt(sub, "def", &iv)) bm->statStages.defense = (s8)(iv + 6);
        if (NitroTestbed_JsonGetInt(sub, "spa", &iv)) bm->statStages.specialAttack = (s8)(iv + 6);
        if (NitroTestbed_JsonGetInt(sub, "spd", &iv)) bm->statStages.specialDefense = (s8)(iv + 6);
        if (NitroTestbed_JsonGetInt(sub, "spe", &iv)) bm->statStages.speed = (s8)(iv + 6);
        if (NitroTestbed_JsonGetInt(sub, "acc", &iv)) bm->statStages.accuracy = (s8)(iv + 6);
        if (NitroTestbed_JsonGetInt(sub, "eva", &iv)) bm->statStages.evasion = (s8)(iv + 6);
    }
    if (NitroTestbed_JsonGetSub(paramsJson, "moves", sub, sizeof(sub)) && sub[0] == '[') {
        char elem[16];
        int i, cnt = 0;
        for (i = 0; i < 4; i++) {
            u16 mid = 0;
            if (NitroTestbed_JsonArrayAt(sub, i, elem, sizeof(elem))) mid = (u16)tb_atoi(elem);
            bm->moves[i].truth.id = mid;
            bm->moves[i].surface.id = mid;
            bm->moves[i].truth.pp = mid ? 35 : 0;
            bm->moves[i].truth.maxPP = mid ? 35 : 0;
            bm->moves[i].surface.pp = mid ? 35 : 0;
            bm->moves[i].surface.maxPP = mid ? 35 : 0;
            bm->moves[i].linked = 1;
            if (mid) cnt++;
        }
        bm->moveCount = (u8)cnt;
    }
    if (NitroTestbed_JsonGetStr(paramsJson, "status", sbuf, sizeof(sbuf))) {
        int st = tb_parse_status_str(sbuf);
        bm->core.conditions[CONDITION_PARALYSIS].raw = 0;
        bm->core.conditions[CONDITION_SLEEP].raw = 0;
        bm->core.conditions[CONDITION_FREEZE].raw = 0;
        bm->core.conditions[CONDITION_BURN].raw = 0;
        bm->core.conditions[CONDITION_POISON].raw = 0;
        if (st == 1) bm->core.conditions[CONDITION_PARALYSIS] = MakeConditionPermanent();
        else if (st == 2) bm->core.conditions[CONDITION_SLEEP] = SetConditionTurns(3);
        else if (st == 3) bm->core.conditions[CONDITION_FREEZE] = MakeConditionPermanent();
        else if (st == 4) bm->core.conditions[CONDITION_BURN] = MakeConditionPermanent();
        else if (st == 5) bm->core.conditions[CONDITION_POISON] = MakeConditionPermanent();
        else if (st == 6) bm->core.conditions[CONDITION_POISON] = MakeConditionBadlyPoisoned();
    }
    if (NitroTestbed_JsonGetInt(paramsJson, "ability", &iv) && iv >= 0) {
        bm->ability = (u16)iv;
        bm->core.baseAbility = (u16)iv;
        if (isServer) {
            BattleEventItem *old = BattleEvent_SeekItem(BATTLE_EVENT_FACTOR_ABILITY, bm->core.monId);
            if (old != NULL) BattleEventItem_Remove(old);
            if (iv > 0) AbilityEvent_AddItem(bm);
        }
    }
    if (NitroTestbed_JsonGetInt(paramsJson, "item", &iv) ||
        NitroTestbed_JsonGetInt(paramsJson, "held_item", &iv)) {
        if (iv >= 0) {
            bm->core.heldItem = (u16)iv;
            bm->core.consumedItem = 0;
            if (isServer) {
                BattleEventItem *old = BattleEvent_SeekItem(BATTLE_EVENT_FACTOR_ITEM, bm->core.monId);
                if (old != NULL) BattleEventItem_Remove(old);
                if (iv > 0) ItemEvent_AddItem(bm);
            }
        }
    }
}

static int tb_cmd_battle_patch_mon(const char *paramsJson, char *outJson, size_t outCap)
{
    BattleMainModule *mm = sActiveBattle;
    int monId = 0, patched = 0, c;

    if (mm == NULL) {
        snprintf(outJson, outCap, "not in battle");
        return -1;
    }
    if (!NitroTestbed_JsonGetInt(paramsJson, "mon_id", &monId) || monId < 0 || monId >= 24) {
        snprintf(outJson, outCap, "mon_id must be 0..23");
        return -1;
    }
    for (c = 0; c < 2; c++) {
        BattlePokemonCon *pcon = &mm->pokemonCons[c];
        if (pcon->mainModule == mm && pcon->mons[monId] != NULL) {
            tb_apply_battle_mon_patch(pcon->mons[monId], paramsJson, pcon->forServer != 0);
            patched++;
        }
    }
    if (!patched) {
        snprintf(outJson, outCap, "mon_id %d not present", monId);
        return -1;
    }
    snprintf(outJson, outCap, "{\"patched\":true,\"mon_id\":%d,\"copies\":%d}", monId, patched);
    return 0;
}

static int tb_cmd_battle_set_field(const char *paramsJson, char *outJson, size_t outCap)
{
    int iv = 0, turns = 5, bv = 0;
    if (sActiveBattle == NULL) {
        snprintf(outJson, outCap, "not in battle");
        return -1;
    }
    if (NitroTestbed_JsonGetInt(paramsJson, "weather", &iv)) {
        NitroTestbed_JsonGetInt(paramsJson, "weather_turns", &turns);
        if (turns < 0) turns = 0;
        if (turns > 255) turns = 255;
        FieldStatusSetWeather((u8)iv, (u8)turns);
    }
    if (NitroTestbed_JsonGetBool(paramsJson, "trick_room", &bv)) {
        if (bv) FieldStatusAddEffect(FIELD_CONDITION_TRICK_ROOM, SetConditionTurns(5));
        else FieldStatusRemoveEffect(FIELD_CONDITION_TRICK_ROOM);
    }
    if (NitroTestbed_JsonGetBool(paramsJson, "gravity", &bv)) {
        if (bv) FieldStatusAddEffect(FIELD_CONDITION_GRAVITY, SetConditionTurns(5));
        else FieldStatusRemoveEffect(FIELD_CONDITION_GRAVITY);
    }
    if (NitroTestbed_JsonGetBool(paramsJson, "wonder_room", &bv)) {
        if (bv) FieldStatusAddEffect(FIELD_CONDITION_WONDER_ROOM, SetConditionTurns(5));
        else FieldStatusRemoveEffect(FIELD_CONDITION_WONDER_ROOM);
    }
    if (NitroTestbed_JsonGetBool(paramsJson, "magic_room", &bv)) {
        if (bv) FieldStatusAddEffect(FIELD_CONDITION_MAGIC_ROOM, SetConditionTurns(5));
        else FieldStatusRemoveEffect(FIELD_CONDITION_MAGIC_ROOM);
    }
    snprintf(outJson, outCap, "{\"weather\":%u,\"weather_turns\":%lu,\"trick_room\":%s,\"gravity\":%s}",
             (unsigned)GetFieldWeather(), (unsigned long)FieldStatusGetWeatherTurns(),
             IsFieldEffectActive(FIELD_CONDITION_TRICK_ROOM) ? "true" : "false",
             IsFieldEffectActive(FIELD_CONDITION_GRAVITY) ? "true" : "false");
    return 0;
}

static int tb_cmd_battle_force_end(const char *paramsJson, char *outJson, size_t outCap)
{
    char resStr[24] = "win";
    u32 res = BATTLE_RESULT_VICTORY;
    if (sActiveBattle == NULL || sActiveBattle->server == NULL) {
        snprintf(outJson, outCap, "not in battle");
        return -1;
    }
    NitroTestbed_JsonGetStr(paramsJson, "result", resStr, sizeof(resStr));
    if (strcmp(resStr, "lose") == 0 || strcmp(resStr, "defeat") == 0) res = BATTLE_RESULT_DEFEAT;
    else if (strcmp(resStr, "flee") == 0) res = BATTLE_RESULT_FLEE;
    else if (strcmp(resStr, "draw") == 0) res = BATTLE_RESULT_DRAW;
    else if (strcmp(resStr, "capture") == 0) res = BATTLE_RESULT_CAPTURE;
    SetBattleResult(sActiveBattle, res);
    BattleServer_SetProc(sActiveBattle->server, BattleServer_ProcBattleEnd);
    snprintf(outJson, outCap, "{\"ending\":true,\"result\":\"%s\"}", resStr);
    return 0;
}

/* ==========================================================================
 * Central RPC Router (runs on GameThread)
 * ========================================================================== */

static int tb_rpc_handler(const char *method, const char *paramsJson, char *outJson, size_t outCap)
{
    GameSystem *gsys = GSYS_GetActive();
    GameData *gd = gsys ? GSYS_GetGameData(gsys) : NULL;
    SaveControl *save = gd ? GameData_GetSaveControl(gd) : NULL;

    if (strcmp(method, "state") == 0) {
        return tb_cmd_state(paramsJson, outJson, outCap);
    }
    if (strcmp(method, "battle.state") == 0) {
        JsonBuf jb;
        jb_init(&jb, outJson, outCap);
        tb_write_battle_json(&jb);
        return 0;
    }
    if (strcmp(method, "party.set") == 0) {
        return tb_cmd_party_set(paramsJson, outJson, outCap);
    }
    if (strcmp(method, "party.heal") == 0) {
        PokemonParty *party = gd ? GameData_GetParty(gd) : NULL;
        if (party == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        PokemonParty_RecoverAll(party);
        snprintf(outJson, outCap, "{\"healed\":true,\"party_count\":%lu}",
                 (unsigned long)PokemonParty_GetPkmCount(party));
        return 0;
    }
    if (strcmp(method, "party.clear") == 0) {
        PokemonParty *party = gd ? GameData_GetParty(gd) : NULL;
        int keepFirst = 1;
        if (party == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        NitroTestbed_JsonGetBool(paramsJson, "keep_first", &keepFirst);
        {
            u32 minCnt = keepFirst ? 1u : 0u;
            while (PokemonParty_GetPkmCount(party) > minCnt) {
                PokemonParty_RemovePkm(party, PokemonParty_GetPkmCount(party) - 1u);
            }
        }
        snprintf(outJson, outCap, "{\"party_count\":%lu}", (unsigned long)PokemonParty_GetPkmCount(party));
        return 0;
    }
    if (strcmp(method, "bag.give") == 0) {
        BagSave *bag = gd ? GameData_GetBag(gd) : NULL;
        int itemId = 0, count = 1;
        if (bag == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        if (!NitroTestbed_JsonGetInt(paramsJson, "item_id", &itemId) || itemId <= 0) {
            snprintf(outJson, outCap, "invalid item_id");
            return -1;
        }
        NitroTestbed_JsonGetInt(paramsJson, "count", &count);
        if (count < 1) count = 1;
        if (count > 999) count = 999;
        BagSave_AddItem(bag, (u16)itemId, (u16)count, 4);
        snprintf(outJson, outCap, "{\"item_id\":%d,\"count\":%u}",
                 itemId, (unsigned)BagSave_GetItemCountByID(bag, (u16)itemId, 4));
        return 0;
    }
    if (strcmp(method, "bag.take") == 0) {
        BagSave *bag = gd ? GameData_GetBag(gd) : NULL;
        int itemId = 0, count = 1;
        if (bag == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        if (!NitroTestbed_JsonGetInt(paramsJson, "item_id", &itemId) || itemId <= 0) {
            snprintf(outJson, outCap, "invalid item_id");
            return -1;
        }
        NitroTestbed_JsonGetInt(paramsJson, "count", &count);
        if (count < 1) count = 1;
        BagSave_SubItem(bag, (u16)itemId, (u16)count, 4);
        snprintf(outJson, outCap, "{\"item_id\":%d,\"count\":%u}",
                 itemId, (unsigned)BagSave_GetItemCountByID(bag, (u16)itemId, 4));
        return 0;
    }
    if (strcmp(method, "bag.clear") == 0) {
        BagSave *bag = gd ? GameData_GetBag(gd) : NULL;
        if (bag == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        BagSave_Init(bag);
        snprintf(outJson, outCap, "{\"cleared\":true}");
        return 0;
    }
    if (strcmp(method, "flag.get") == 0) {
        EventWork *ew = gd ? GameData_GetEventWork(gd) : NULL;
        int fid = 0;
        if (ew == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        if (!NitroTestbed_JsonGetInt(paramsJson, "flag_id", &fid) || fid < 0) {
            snprintf(outJson, outCap, "invalid flag_id");
            return -1;
        }
        snprintf(outJson, outCap, "{\"flag_id\":%d,\"value\":%s}",
                 fid, EventWork_FlagGet(ew, (u16)fid) ? "true" : "false");
        return 0;
    }
    if (strcmp(method, "flag.set") == 0) {
        EventWork *ew = gd ? GameData_GetEventWork(gd) : NULL;
        int fid = 0, val = 1;
        if (ew == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        if (!NitroTestbed_JsonGetInt(paramsJson, "flag_id", &fid) || fid < 0) {
            snprintf(outJson, outCap, "invalid flag_id");
            return -1;
        }
        NitroTestbed_JsonGetBool(paramsJson, "value", &val);
        if (val) EventWork_FlagSet(ew, (u16)fid);
        else EventWork_FlagReset(ew, (u16)fid);
        snprintf(outJson, outCap, "{\"flag_id\":%d,\"value\":%s}",
                 fid, EventWork_FlagGet(ew, (u16)fid) ? "true" : "false");
        return 0;
    }
    if (strcmp(method, "work.get") == 0) {
        EventWork *ew = gd ? GameData_GetEventWork(gd) : NULL;
        int wid = 0;
        u16 *ptr;
        if (ew == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        if (!NitroTestbed_JsonGetInt(paramsJson, "work_id", &wid) || wid < 0) {
            snprintf(outJson, outCap, "invalid work_id");
            return -1;
        }
        ptr = EventWork_GetWorkPtr(ew, (u16)wid);
        if (ptr == NULL) { snprintf(outJson, outCap, "work_id out of range"); return -1; }
        snprintf(outJson, outCap, "{\"work_id\":%d,\"value\":%u}", wid, (unsigned)*ptr);
        return 0;
    }
    if (strcmp(method, "work.set") == 0) {
        EventWork *ew = gd ? GameData_GetEventWork(gd) : NULL;
        int wid = 0, val = 0;
        u16 *ptr;
        if (ew == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        if (!NitroTestbed_JsonGetInt(paramsJson, "work_id", &wid) || wid < 0) {
            snprintf(outJson, outCap, "invalid work_id");
            return -1;
        }
        NitroTestbed_JsonGetInt(paramsJson, "value", &val);
        ptr = EventWork_GetWorkPtr(ew, (u16)wid);
        if (ptr == NULL) { snprintf(outJson, outCap, "work_id out of range"); return -1; }
        *ptr = (u16)val;
        snprintf(outJson, outCap, "{\"work_id\":%d,\"value\":%u}", wid, (unsigned)*ptr);
        return 0;
    }
    if (strcmp(method, "money.set") == 0) {
        TrainerGameInfoSave *tgi = save ? getTrainerGameInfoAddress(save) : NULL;
        uint32_t amount = 0;
        if (tgi == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        NitroTestbed_JsonGetU32(paramsJson, "amount", &amount);
        if (amount > TRAINER_GAME_INFO_CASH_MAX) amount = TRAINER_GAME_INFO_CASH_MAX;
        tgi->cash = (u32)amount;
        snprintf(outJson, outCap, "{\"money\":%lu}", (unsigned long)tgi->cash);
        return 0;
    }
    if (strcmp(method, "badges.set") == 0) {
        TrainerGameInfoSave *tgi = save ? getTrainerGameInfoAddress(save) : NULL;
        int unova = -1;
        if (tgi == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        if (NitroTestbed_JsonGetInt(paramsJson, "unova_mask", &unova)) {
            tgi->badges = (tgi->badges & ~0xFFu) | ((u32)unova & 0xFFu);
        } else if (NitroTestbed_JsonGetInt(paramsJson, "count", &unova)) {
            u32 mask = (unova <= 0) ? 0u : (unova >= 8 ? 0xFFu : ((1u << unova) - 1u));
            tgi->badges = (tgi->badges & ~0xFFu) | mask;
        }
        snprintf(outJson, outCap, "{\"unova_badges\":%u}", (unsigned)(tgi->badges & 0xFFu));
        return 0;
    }
    if (strcmp(method, "difficulty.set") == 0) {
        KeyInfoSave *ki = save ? getKeyInfoSaveBlk(save) : NULL;
        int diff = 1;
        char dstr[16] = "";
        if (ki == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        if (NitroTestbed_JsonGetStr(paramsJson, "difficulty", dstr, sizeof(dstr))) {
            if (strcmp(dstr, "easy") == 0) diff = GAME_DIFFICULTY_EASY;
            else if (strcmp(dstr, "challenge") == 0) diff = GAME_DIFFICULTY_CHALLENGE;
            else diff = GAME_DIFFICULTY_NORMAL;
        } else {
            NitroTestbed_JsonGetInt(paramsJson, "difficulty", &diff);
        }
        if (diff < 0) diff = 0;
        if (diff > 2) diff = 2;
        SetGameDifficulty(ki, (u32)diff);
        snprintf(outJson, outCap, "{\"difficulty\":%u}", (unsigned)GetGameDifficulty(ki));
        return 0;
    }
    if (strcmp(method, "season.set") == 0) {
        int season = 0;
        if (gd == NULL) { snprintf(outJson, outCap, "not in game"); return -1; }
        NitroTestbed_JsonGetInt(paramsJson, "season", &season);
        GameData_SetSeason(gd, (u8)(season & 3));
        snprintf(outJson, outCap, "{\"season\":%u}", (unsigned)GameData_GetSeason(gd));
        return 0;
    }
    if (strcmp(method, "rng.seed") == 0) {
        uint32_t seed = 0x12345678u;
        NitroTestbed_JsonGetU32(paramsJson, "seed", &seed);
        GFL_RandomUpdateMT((u32)seed);
        BB2_TestbedSeedAI(seed);
        if (sActiveBattle != NULL) {
            sActiveBattle->rand.x = (u32)seed;
            BattleCalculation_ResetRand(&sActiveBattle->rand);
            if (sActiveBattle->server != NULL) {
                sActiveBattle->server->rand.x = (u32)seed;
            }
        }
        snprintf(outJson, outCap, "{\"seed\":%lu}", (unsigned long)seed);
        return 0;
    }
    if (strcmp(method, "warp") == 0) {
        int zone = 0, x = 0, y = 0, z = 0, dir = 1;
        if (gsys == NULL || GSYS_GetField(gsys) == NULL) {
            snprintf(outJson, outCap, "must be in overworld field to warp");
            return -1;
        }
        if (!NitroTestbed_JsonGetInt(paramsJson, "zone_id", &zone) || zone < 0) {
            snprintf(outJson, outCap, "invalid zone_id");
            return -1;
        }
        NitroTestbed_JsonGetInt(paramsJson, "x", &x);
        NitroTestbed_JsonGetInt(paramsJson, "y", &y);
        NitroTestbed_JsonGetInt(paramsJson, "z", &z);
        NitroTestbed_JsonGetInt(paramsJson, "dir", &dir);
        memset(&sPendingField, 0, sizeof(sPendingField));
        sPendingField.kind = TB_FIELD_ACT_WARP;
        sPendingField.warpZone = (u16)zone;
        sPendingField.warpX = x;
        sPendingField.warpY = y;
        sPendingField.warpZ = z;
        sPendingField.warpDir = (u16)(dir & 3);
        snprintf(outJson, outCap, "{\"queued\":true,\"zone_id\":%d,\"x\":%d,\"y\":%d,\"z\":%d,\"dir\":%d}",
                 zone, x, y, z, dir & 3);
        return 0;
    }
    if (strcmp(method, "script.call") == 0) {
        int sid = 0;
        if (gsys == NULL || GSYS_GetField(gsys) == NULL) {
            snprintf(outJson, outCap, "must be in overworld field to call script");
            return -1;
        }
        if (!NitroTestbed_JsonGetInt(paramsJson, "script_id", &sid) || sid <= 0) {
            snprintf(outJson, outCap, "invalid script_id");
            return -1;
        }
        memset(&sPendingField, 0, sizeof(sPendingField));
        sPendingField.kind = TB_FIELD_ACT_SCRIPT;
        sPendingField.scriptId = (u16)sid;
        snprintf(outJson, outCap, "{\"queued\":true,\"script_id\":%d}", sid);
        return 0;
    }
    if (strcmp(method, "battle.trigger") == 0) {
        return tb_cmd_battle_trigger(paramsJson, outJson, outCap);
    }
    if (strcmp(method, "battle.patch_mon") == 0) {
        return tb_cmd_battle_patch_mon(paramsJson, outJson, outCap);
    }
    if (strcmp(method, "battle.set_field") == 0) {
        return tb_cmd_battle_set_field(paramsJson, outJson, outCap);
    }
    if (strcmp(method, "battle.force_end") == 0) {
        return tb_cmd_battle_force_end(paramsJson, outJson, outCap);
    }
    if (strcmp(method, "save.flush") == 0) {
        NitroPort_CardFlush();
        snprintf(outJson, outCap, "{\"flushed\":true}");
        return 0;
    }

    snprintf(outJson, outCap, "unknown method: %s", method);
    return -1;
}

/* ==========================================================================
 * Field Event Consumer (executes queued warp / script / mock battle safely)
 * ========================================================================== */

static void tb_apply_player_party_override(GameData *gd, const TbPendingFieldAction *act)
{
    PokemonParty *party;
    PlayerInfo *pinfo;
    u32 tid;
    int i;

    if (!act->hasPlayerOverride || act->playerCount <= 0) return;
    party = GameData_GetParty(gd);
    pinfo = GetGameDataPlayerInfo(gd);
    if (party == NULL || pinfo == NULL) return;
    tid = getIDAsUInt(pinfo);

    while (PokemonParty_GetPkmCount(party) > 0) {
        PokemonParty_RemovePkm(party, PokemonParty_GetPkmCount(party) - 1u);
    }
    for (i = 0; i < act->playerCount && i < 6; i++) {
        PartyPkm pkm;
        tb_build_party_pkm(&pkm, &act->players[i], tid);
        PokemonParty_AddPkm(party, &pkm);
    }
}

static void tb_apply_env_and_rng_overrides(BattleSetup *setup, const TbPendingFieldAction *act)
{
    if (setup == NULL) return;
    if (act->hasBgType) setup->fieldSituation.env.bgType = act->bgType;
    if (act->hasTerrain) setup->fieldSituation.env.terrain = act->terrain;
    if (act->hasWeather) setup->fieldSituation.env.weather = act->weather;
    if (act->hasBgm) setup->fieldSituation.bgm = act->bgm;
    if (act->hasRngSeed) {
        setup->rand.x = act->rngSeed;
        GFL_RandomUpdateMT(act->rngSeed);
        BB2_TestbedSeedAI(act->rngSeed);
    }
    if (act->noBlackout) {
        BattleSetup_SetFlag(setup, BATTLE_SETUP_FLAG_NO_BLACKOUT);
    }
}

GameEvent *BB2_TestbedConsumeFieldEvent(GameSystem *gsys, Field *field)
{
    TbPendingFieldAction act;
    GameData *gd;

    if (sPendingField.kind == TB_FIELD_ACT_NONE || gsys == NULL || field == NULL) {
        return NULL;
    }
    act = sPendingField;
    sPendingField.kind = TB_FIELD_ACT_NONE;
    gd = GSYS_GetGameData(gsys);
    if (gd == NULL) return NULL;

    if (act.kind == TB_FIELD_ACT_WARP) {
        VecFx32 pos;
        pos.x = (act.warpX << 16) + 0x8000;
        pos.y = act.warpY << 16;
        pos.z = (act.warpZ << 16) + 0x8000;
        return EventMapChange_CreateGridDefault(gsys, field, act.warpZone, &pos, act.warpDir);
    }

    if (act.kind == TB_FIELD_ACT_SCRIPT) {
        return EventScriptCall_Create(gsys, act.scriptId, NULL, 4);
    }

    if (act.kind == TB_FIELD_ACT_BATTLE_TRAINER) {
        GameEvent *ev;
        u32 flags = act.noBlackout ? 1u : 0u;
        tb_apply_player_party_override(gd, &act);
        ev = EventTrainerBattleCall_Create(gsys, field, act.battleStyle, act.partnerId,
                                           act.trainerId, act.trainerId2, flags);
        if (ev != NULL) {
            /* EventBattleCallWork starts with { GameSystem*, GameData*, BattleSetup* } */
            void **workWords = (void **)GameEvent_GetData(ev);
            BattleSetup *setup = workWords ? (BattleSetup *)workWords[2] : NULL;
            if (setup != NULL) {
                tb_apply_env_and_rng_overrides(setup, &act);
                if (act.hasAiFlags && setup->trainers[1] != NULL) {
                    setup->trainers[1]->aiFlags = act.aiFlags;
                }
            }
        }
        return ev;
    }

    if (act.kind == TB_FIELD_ACT_BATTLE_WILD ||
        (act.kind == TB_FIELD_ACT_BATTLE_CUSTOM && !act.asTrainer)) {
        BattleSetup *setup;
        PokemonParty *foeParty;
        BattleFieldStatus fstatus;
        int i;
        BOOL isDouble = (act.battleStyle == BTL_STYLE_DOUBLE || act.foeCount >= 2) ? TRUE : FALSE;

        tb_apply_player_party_override(gd, &act);
        SaveBattleFieldStatus(&fstatus, gd, field);
        if (act.hasBgType) fstatus.bgId = act.bgType;
        if (act.hasTerrain) fstatus.terrain = act.terrain;
        if (act.hasWeather) fstatus.weather = act.weather;

        foeParty = PokemonParty_Create(HEAPID_TAIL(4));
        for (i = 0; i < act.foeCount && i < 6; i++) {
            PartyPkm pkm;
            tb_build_party_pkm(&pkm, &act.foes[i], 0x13572468u + (u32)i);
            PokemonParty_AddPkm(foeParty, &pkm);
        }
        setup = BattleSetup_Create(4);
        BattleSetup_SetWildNormal(setup, gd, foeParty, &fstatus, isDouble, 4);
        GFL_HeapFree(foeParty);
        tb_apply_env_and_rng_overrides(setup, &act);
        return EventWildBattleCall_Create(gsys, field, setup, act.noBlackout ? 1 : 0, ENCOUNTER_MODE_NORMAL);
    }

    if (act.kind == TB_FIELD_ACT_BATTLE_CUSTOM && act.asTrainer) {
        GameEvent *ev;
        PokemonParty *foeParty;
        int i;

        tb_apply_player_party_override(gd, &act);
        ev = EventTrainerBattleCall_Create(gsys, field, act.battleStyle, 0,
                                           act.trainerId, 0, act.noBlackout ? 1u : 0u);
        if (ev != NULL) {
            void **workWords = (void **)GameEvent_GetData(ev);
            BattleSetup *setup = workWords ? (BattleSetup *)workWords[2] : NULL;
            if (setup != NULL) {
                foeParty = PokemonParty_Create(HEAPID_TAIL(4));
                for (i = 0; i < act.foeCount && i < 6; i++) {
                    PartyPkm pkm;
                    tb_build_party_pkm(&pkm, &act.foes[i], 0x24681357u + (u32)i);
                    PokemonParty_AddPkm(foeParty, &pkm);
                }
                BattleSetup_SetParty(setup, foeParty, 1);
                GFL_HeapFree(foeParty);
                if (act.hasAiFlags && setup->trainers[1] != NULL) {
                    setup->trainers[1]->aiFlags = act.aiFlags;
                }
                tb_apply_env_and_rng_overrides(setup, &act);
            }
        }
        return ev;
    }

    return NULL;
}

/* ==========================================================================
 * Engine Event Hooks (forwarded from livesync_game.c under #if PORT_DEBUG)
 * ========================================================================== */

void BB2_TestbedOnGameInit(GameSystem *gsys)
{
    (void)gsys;
    if (!sHandlerInstalled) {
        NitroPort_TestbedSetHandler(tb_rpc_handler);
        sHandlerInstalled = 1;
    }
}

void BB2_TestbedOnFrame(GameSystem *gsys)
{
    (void)gsys;
    if (!sHandlerInstalled) {
        NitroPort_TestbedSetHandler(tb_rpc_handler);
        sHandlerInstalled = 1;
    }
    NitroPort_TestbedPollGame();
}

void BB2_TestbedOnZoneChanged(u16 zoneId)
{
    char data[64];
    snprintf(data, sizeof(data), "{\"zone_id\":%u}", (unsigned)zoneId);
    NitroPort_TestbedEmitEvent("zone_changed", data);
}

void BB2_TestbedOnBattleStart(const BattleSetup *setup)
{
    char data[160];
    sBattleTurn = 0;
    sLastMoveId = 0;
    sLastEffectId = 0;
    sLastWaitingForCmd = -1;
    if (setup != NULL) {
        snprintf(data, sizeof(data), "{\"kind\":\"%s\",\"style\":\"%s\",\"trainer_id\":%u}",
                 setup->battleType == 0 ? "wild" : "trainer",
                 tb_style_name(setup->battleStyle),
                 (unsigned)(setup->trainers[1] ? setup->trainers[1]->trainerId : 0));
    } else {
        strcpy(data, "{}");
    }
    NitroPort_TestbedEmitEvent("battle_start", data);
}

void BB2_TestbedOnBattleReady(BattleMainModule *mainModule)
{
    sActiveBattle = mainModule;
    NitroPort_TestbedEmitEvent("battle_ready", "{}");
}

void BB2_TestbedOnBattleTick(BattleMainModule *mainModule)
{
    int waiting;
    sActiveBattle = mainModule;
    NitroPort_TestbedPollGame();
    waiting = tb_battle_waiting_for_cmd(mainModule);
    if (waiting != sLastWaitingForCmd) {
        char data[96];
        sLastWaitingForCmd = waiting;
        snprintf(data, sizeof(data), "{\"waiting\":%s,\"phase\":\"%s\",\"turn\":%u}",
                 waiting ? "true" : "false", tb_battle_phase_name(mainModule),
                 (unsigned)sBattleTurn);
        NitroPort_TestbedEmitEvent(waiting ? "battle_prompt" : "battle_phase", data);
    }
}

void BB2_TestbedOnBattleEnd(const BattleSetup *setup)
{
    char data[96];
    u32 res = setup ? setup->result : BATTLE_RESULT_NOT_SET;
    BB2_TestbedClearAI();
    sActiveBattle = NULL;
    sLastWaitingForCmd = -1;
    snprintf(data, sizeof(data), "{\"result\":%lu,\"turns\":%u}",
             (unsigned long)res, (unsigned)sBattleTurn);
    NitroPort_TestbedEmitEvent("battle_end", data);
}

void BB2_TestbedOnBattleTurnStart(void)
{
    char data[48];
    sBattleTurn++;
    snprintf(data, sizeof(data), "{\"turn\":%u}", (unsigned)sBattleTurn);
    NitroPort_TestbedEmitEvent("battle_turn_start", data);
}

void BB2_TestbedOnBattleCommand(u16 cmd, const u32 *args, u16 monSpecies, u16 monHp, u16 monMaxHp, u8 monLevel)
{
    char data[192];
    if (!NitroPort_TestbedIsActive()) return;
    snprintf(data, sizeof(data),
             "{\"cmd\":%u,\"arg0\":%lu,\"arg1\":%lu,\"arg2\":%lu,\"species\":%u,\"hp\":%u,\"max_hp\":%u,\"level\":%u}",
             (unsigned)cmd,
             (unsigned long)(args ? args[0] : 0u),
             (unsigned long)(args ? args[1] : 0u),
             (unsigned long)(args ? args[2] : 0u),
             (unsigned)bb2_rom_species_to_national_dex(monSpecies),
             (unsigned)monHp, (unsigned)monMaxHp, (unsigned)monLevel);
    NitroPort_TestbedEmitEvent("battle_command", data);
}

void BB2_TestbedOnBattleMoveStart(u16 moveId, u8 attackerPos, u8 targetPos, u8 variant)
{
    sLastMoveId = moveId;
    NitroPort_TestbedOnBattleMoveStart(moveId, attackerPos, targetPos, variant);
}

void BB2_TestbedOnBattleMoveEnd(void)
{
    NitroPort_TestbedOnBattleMoveEnd();
}

void BB2_TestbedOnBattleEffectStart(u16 effectId)
{
    char data[48];
    sLastEffectId = effectId;
    snprintf(data, sizeof(data), "{\"effect_id\":%u}", (unsigned)effectId);
    NitroPort_TestbedEmitEvent("battle_effect_start", data);
}

void BB2_TestbedOnBattleEffectEnd(void)
{
    NitroPort_TestbedEmitEvent("battle_effect_end", "{}");
}

void BB2_TestbedOnProcChange(s32 overlayId, BOOL starting)
{
    char data[64];
    if (starting) sActiveOverlayId = overlayId;
    snprintf(data, sizeof(data), "{\"overlay_id\":%ld,\"starting\":%s}",
             (long)overlayId, starting ? "true" : "false");
    NitroPort_TestbedEmitEvent("proc_changed", data);
}

void BB2_TestbedOnScriptStarted(u16 zoneId, u16 scriptId)
{
    char data[64];
    snprintf(data, sizeof(data), "{\"zone_id\":%u,\"script_id\":%u}",
             (unsigned)zoneId, (unsigned)scriptId);
    NitroPort_TestbedEmitEvent("script_started", data);
}

void BB2_TestbedOnFlagChanged(u16 flagId, BOOL value)
{
    char data[64];
    snprintf(data, sizeof(data), "{\"flag_id\":%u,\"value\":%s}",
             (unsigned)flagId, value ? "true" : "false");
    NitroPort_TestbedEmitEvent("flag_changed", data);
}

#endif /* PORT_DEBUG */
