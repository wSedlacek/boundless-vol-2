#include "bw2_addrs.h"
#include "ow_temperament.h"
#include "ow_interact.h"

// ============================================================================
// Feature: Overworld QoL & Overworld Encounters Integration
//   1. Overworld Encounters Runtime Toggle Gates (OV 36)
//   2. Overworld Transient Actor (0xE000..0xEFFF) Save/Load Exclusion (ARM9)
//   3. SELECT Quick Menu (Portable PC, Change Season, Day Cycle, Auto Run, Wii Infinite Repel) (OV 36)
//   4. Persistent Season Override (ARM9 RTC_GetCurrentSeason, EventWork 0x5014)
//   5. Fake RTC 1h Full Day Cycle (ARM9 GFL_RTCGetTime/Seconds, EventWork 0x5015)
// ============================================================================

extern void*    B2_OV12_EvScriptCall_FN(void*, uint32_t, void*, uint32_t);
extern void*    B2_OV33_FieldEvCheckArea_FN(void*, void*, void*);
extern void     B2_ActorSave_Init_FN(void*);
extern uint32_t B2_ActorSave_IterSave_FN(void*, void**, uint32_t*);
extern void     B2_ActorSave_SaveOne_FN(void*, void*);
extern void*    B2_ActorSave_IterLoad_FN(void*);
extern void     B2_ActorSave_LoadOne_FN(void*, void*, void*);
extern void*    B2_OW_GameSys_GetData_FN(void*);
extern uint32_t B2_OW_PokePara_GetParam_FN(void*, uint32_t, uint32_t);
extern uint32_t B2_OW_PokeParty_Count_FN(void*);
extern void*    B2_OW_PokeParty_GetPkm_FN(void*, uint32_t);
extern uint16_t* B2_OW_EventWork_GetPtr_FN(void*, uint32_t);
extern uint32_t B2_OW_HID_Pressed_FN(void);
extern uint32_t B2_OW_Field_CanMenu_FN(void);
extern void     B2_OW_RTC_GetDate_FN(void*);
extern void*    B2_OW_SaveData_GetConfig_FN(void*);

#define B2_OV12_EventScriptCall_Create  B2_OV12_EvScriptCall_FN
#define B2_OV33_FieldEventCheckArea     B2_OV33_FieldEvCheckArea_FN
#undef  B2_GameSys_GetGameData
#define B2_GameSys_GetGameData          B2_OW_GameSys_GetData_FN
#undef  B2_PokePara_GetParam
#define B2_PokePara_GetParam            B2_OW_PokePara_GetParam_FN
#undef  B2_PokeParty_GetPkmCount
#define B2_PokeParty_GetPkmCount        B2_OW_PokeParty_Count_FN
#undef  B2_PokeParty_GetPkm
#define B2_PokeParty_GetPkm             B2_OW_PokeParty_GetPkm_FN
#undef  B2_EventWork_GetWorkPtr
#define B2_EventWork_GetWorkPtr         B2_OW_EventWork_GetPtr_FN
#undef  B2_GCTX_HIDGetPressedKeys
#define B2_GCTX_HIDGetPressedKeys       B2_OW_HID_Pressed_FN
#undef  B2_Field_CanOpenMenu
#define B2_Field_CanOpenMenu            B2_OW_Field_CanMenu_FN
#undef  B2_RTC_GetDate
#define B2_RTC_GetDate                  B2_OW_RTC_GetDate_FN
#undef  B2_SaveData_GetConfig
#define B2_SaveData_GetConfig           B2_OW_SaveData_GetConfig_FN

extern uint32_t BB2_OW_FIELD_TICK_SYM(uint32_t, uint32_t, uint32_t);
extern void     BB2_OW_DESPAWN_SLOT_SYM(void*, const void*, uint32_t);
extern uint32_t BB2_OW_WILD_ENCOUNTER_SYM(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
#define BB2_OW_FIELD_TICK_FN            BB2_OW_FIELD_TICK_SYM
#define BB2_OW_DESPAWN_SLOT_FN          BB2_OW_DESPAWN_SLOT_SYM
#define BB2_OW_WILD_ENCOUNTER_FN        BB2_OW_WILD_ENCOUNTER_SYM
extern uint32_t BB2_OW_ORIG_FIELD_TICK_SYM(uint32_t, uint32_t, uint32_t);
extern uint32_t B2_OW_RepelInactive_SYM(void*);
#define BB2_OW_ORIG_WILD_FN_PTR         ((const uint32_t*)(BB2_OW_AL6_BASE + 0x0AE0u))
#define BB2_OW_ORIG_FIELD_TICK_FN       BB2_OW_ORIG_FIELD_TICK_SYM

static inline uint32_t is_ow_encounters_enabled(void) {
    uint16_t* cfg = bb2_get_config_ptr();
    if (!cfg) return 1u;
    return ((*cfg & BB2_CFG0_OW_ENC_OFF_BIT) == 0u) ? 1u : 0u;
}

// --- 1a. Aggressive Overworld Encounters (chase + pounce) ---
//
// Overworld Encounters v1.0.9 keeps 12 spawn slots at BSS+0x18 (stride 0xF8):
//   +0x00 actor (MMDL*), +0x04 encounter zone, +0x08 x, +0x0A layer, +0x0C z,
//   +0x0E sprite id (0 = free), +0x10 species, +0x16 spawn tile behavior, +0x1C PokePara.
// Each slot has a 0x14-byte movement record at BSS+0xBC0:
//   +0x00 despawn frame, +0x04 next wander frame, +0x08/+0x0A wander home x/z,
//   +0x0C/+0x0E step target x/z, +0x11 stepping flag.
// BSS+0xBB8 counts field ticks (one per 2 vsync). Directions: 0 up, 1 down, 2 left, 3 right.
//
// Bold enough spawns (see ow_slot_reaction) notice a nearby player standing on their
// terrain, chase them while staying on that terrain, and start the battle once they stand
// next to the player or the player's follower. Chase speed and pursuit tenacity scale with
// species Base Speed and temperament (normal mons are outrunnable at 5..9 field ticks/tile;
// elite fast/ferocious mons sprint at 2..3 ticks/tile, faster than player running at 4).
// The original bump check (patched to call c_hook_ow_bump_check) accepts these pounces.

#define OW_SLOT_COUNT            12u
#define OW_SLOT_BASE             (BB2_OW_BSS_BASE + 0x18u)
#define OW_SLOT_STRIDE           0xF8u
#define OW_MOVE_BASE             (BB2_OW_BSS_BASE + 0xBC0u)
#define OW_MOVE_STRIDE           0x14u
#define OW_FRAME_PTR             ((volatile uint32_t*)(BB2_OW_BSS_BASE + 0xBB8u))

#define OW_SPAWN_GRACE_TICKS     12u    // grace after spawning before reacting (~0.40s = 3 run tiles)
#define OW_AGGRO_COOLDOWN        180u   // field ticks after a pounce before another

#define OW_AGGRO_IDLE            0u
#define OW_AGGRO_NOTICE          1u
#define OW_AGGRO_CHASING         2u
#define OW_AGGRO_SEARCHING       3u
#define OW_AGGRO_SPOOKED         4u
#define OW_AGGRO_FLEEING         5u
#define OW_AGGRO_GRACE           6u     // newly spawned; cannot aggro, pounce, or spook yet

#define OW_MARK_EXCLAIM          0u     // FLDEFF_GYOE type 0: '!' (player attacked wild mon)
#define OW_MARK_QUESTION         1u     // FLDEFF_GYOE type 1: '?' (searching)
#define OW_MARK_ELLIPSIS         3u     // FLDEFF_GYOE type 3: '...' (thinking: notice / spooked)
#define OW_MARK_ANGRY            5u     // FLDEFF_GYOE ext +0x38: a/0/7/4[163] angry face (chasing)
#define OW_MARK_ENGAGE           6u     // FLDEFF_GYOE ext +0x3C: a/0/7/4[175] bold '!' (combat start)
#define OW_MARK_SCARED           7u     // FLDEFF_GYOE ext +0x40: a/0/7/4[179] scared face (fleeing)
#define OW_MARK_CLEAR            0xFFu

#define OW_GYOE_AUTO_UPDATE_FN   0x021B4035u

extern void*    B2_GFL_HeapAlloc_FN(uint32_t, uint32_t, uint32_t, const void*, uint32_t);
extern void*    B2_G3D_ResLoad_FN(void*, uint32_t);
extern void     B2_G3D_ResFree_FN(void*);
extern void     B2_G3D_ResSetup_FN(void*);
extern void*    B2_G3D_MdlCreate_FN(void*, uint32_t, void*);
extern void     B2_G3D_MdlFree_FN(void*);
extern void*    B2_G3D_MdlGetData_FN(void*);
extern void*    B2_G3D_ObjCreate_FN(void*, uint32_t, uint32_t);
extern void     B2_G3D_ObjFree_FN(void*);
extern void     B2_G3D_SetMaterialAlpha_FN(void*, uint32_t);
extern void*    B2_FLDEFF_GetArc_FN(void*);
extern void     B2_GYOE_LoadVanillaModels_FN(void*);
extern void     B2_GYOE_DelOrig_FN(void*, void*);
extern void     B2_GYOE_CalcPosOrig_FN(void*, void*);
extern void*    B2_Player_GetMMDL_FN(void*);
extern uint32_t B2_MMDLSYS_SearchGridPos_FN(void*, uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t B2_Map_GetAttr_FN(void*, void*);
extern uint32_t B2_MapAttr_GetBehavior_FN(uint32_t, uint32_t);
extern uint32_t B2_FLDEFF_CheckRegist_FN(void*, uint32_t);
extern void     B2_FLDEFF_TaskDelete_FN(void*);
extern void*    B2_FLDEFF_GyoeCreateAuto_FN(void*, void*, uint32_t, uint32_t);
extern uint32_t B2_Field_GetEncountZone_FN(void*, void*, void*);
extern uint32_t B2_MMDL_CanSetAcmd_FN(void*);
extern void     B2_MMDL_SetAcmd_FN(void*, uint32_t);
extern void     B2_MMDL_SetWPosAll_FN(void*, const void*, uint32_t);
extern uint32_t B2_Acmd_WalkCode_FN(uint32_t, uint32_t);
extern uint32_t B2_PML_PersonalGetParam_FN(uint32_t, uint32_t, uint32_t);
extern void*    B2_GameData_GetSaveData_FN(void*);
extern void*    B2_SaveData_GetEncountSave_FN(void*);
extern void     B2_OV36_EncCtx_Init_FN(void*, void*, uint32_t, uint32_t, uint32_t);
extern void*    OW_GameData_GetParty_FN(void*);
extern uint32_t BB2_OW_GET_SLOT_ACTOR_SYM(void*, void*, uint32_t);
extern void     BB2_OW_MAP_CTX_INIT_SYM(void*, void*, void*);
extern uint32_t BB2_OW_SPACING_SYM(uint32_t, uint32_t, uint32_t, void*);

#define B2_GFL_HeapAlloc                B2_GFL_HeapAlloc_FN
#define B2_G3D_ResLoad                  B2_G3D_ResLoad_FN
#define B2_G3D_ResFree                  B2_G3D_ResFree_FN
#define B2_G3D_ResSetup                 B2_G3D_ResSetup_FN
#define B2_G3D_MdlCreate                B2_G3D_MdlCreate_FN
#define B2_G3D_MdlFree                  B2_G3D_MdlFree_FN
#define B2_G3D_MdlGetData               B2_G3D_MdlGetData_FN
#define B2_G3D_ObjCreate                B2_G3D_ObjCreate_FN
#define B2_G3D_ObjFree                  B2_G3D_ObjFree_FN
#define B2_G3D_SetMaterialAlpha         B2_G3D_SetMaterialAlpha_FN
#define B2_FLDEFF_GetArc                B2_FLDEFF_GetArc_FN
#define B2_GYOE_LoadVanillaModels       B2_GYOE_LoadVanillaModels_FN
#define B2_GYOE_DelOrig                 B2_GYOE_DelOrig_FN
#define B2_GYOE_CalcPosOrig             B2_GYOE_CalcPosOrig_FN

#define B2_OV36_GetPlayer(fm)           (*(void* const*)((const uint8_t*)(fm) + 0x94u))
#define B2_OV36_GetMMDLSys(fm)          (*(void* const*)((const uint8_t*)(fm) + 0x98u))
#define B2_OV36_GetFldEff(fm)           (*(void* const*)((const uint8_t*)(fm) + 0x9Cu))
#define B2_Player_GetMMDL               B2_Player_GetMMDL_FN
#define B2_MMDLSYS_SearchGridPos        B2_MMDLSYS_SearchGridPos_FN
#define B2_Map_GetAttr                  B2_Map_GetAttr_FN
#define B2_MapAttr_GetBehavior          B2_MapAttr_GetBehavior_FN
#define B2_FLDEFF_CheckRegist           B2_FLDEFF_CheckRegist_FN
#define B2_FLDEFF_TaskDelete            B2_FLDEFF_TaskDelete_FN
#define B2_FLDEFF_GyoeCreateAuto        B2_FLDEFF_GyoeCreateAuto_FN
#define B2_Field_GetEncountZone         B2_Field_GetEncountZone_FN
#define B2_MMDL_CanSetAcmd              B2_MMDL_CanSetAcmd_FN
#define B2_MMDL_SetAcmd                 B2_MMDL_SetAcmd_FN
#define B2_MMDL_SetWPosAll              B2_MMDL_SetWPosAll_FN
#define B2_Acmd_WalkCode                B2_Acmd_WalkCode_FN
#define B2_PML_PersonalGetParam         B2_PML_PersonalGetParam_FN
#define B2_GameData_GetSaveData         B2_GameData_GetSaveData_FN
#define B2_SaveData_GetEncountSave      B2_SaveData_GetEncountSave_FN
// ITCM Repel check (returns 0 if normal Repel steps > 0 OR Wii Infinite Repel 0x5011 == 1).
#define B2_EncountSave_IsRepelInactive  B2_OW_RepelInactive_SYM
#define B2_OV36_EncCtx_Init             B2_OV36_EncCtx_Init_FN
// GameData party getter (stub at 0x0201735C jumps to the Collection's handler); same as capture_swap.c.
#define OW_GameData_GetParty            OW_GameData_GetParty_FN

#define BB2_OW_GET_SLOT_ACTOR_FN        BB2_OW_GET_SLOT_ACTOR_SYM
#define BB2_OW_MAP_CTX_INIT_FN          BB2_OW_MAP_CTX_INIT_SYM
#define BB2_OW_SPACING_FN               BB2_OW_SPACING_SYM

#define OW_AFLAG_READY           0x80u
#define OW_AFLAG_WANT_HOLD       0x40u
#define OW_AFLAG_DIR_SHIFT       4u
#define OW_AFLAG_HOLD_MASK       0x0Fu

static struct {
    uint32_t field;
    uint16_t cooldown;
    uint8_t  aBuf;                   // +0x06: buffered A-press ticks across step/turn
    uint8_t  aFlags;                 // +0x07: b7=aReady, b6=wantHold, b5..4=aimDir, b3..0=holdSlot
    uint8_t  state[OW_SLOT_COUNT];   // +0x08: [7:3] 5-bit PID spawn tag (0=empty), [2:0] OW_AGGRO_*
    uint8_t  wait[OW_SLOT_COUNT];    // +0x14: ticks remaining in grace / notice / step / search
    void*    mark[OW_SLOT_COUNT];    // +0x20: live GYOE_AUTO FLDEFF_TASK* per slot
    uint8_t  baseSpe[OW_SLOT_COUNT]; // +0x50: cached Personal Base Speed per slot (0 = uncached)
} s_ow_aggro;

static inline int32_t ow_abs(int32_t v) { return v < 0 ? -v : v; }

static inline uint8_t* ow_slot(uint32_t i) { return (uint8_t*)(OW_SLOT_BASE + i * OW_SLOT_STRIDE); }
static inline uint8_t* ow_move(uint32_t i) { return (uint8_t*)(OW_MOVE_BASE + i * OW_MOVE_STRIDE); }

// Temperament (tools/ow_temperament.py -> src/ow_temperament.h) decides whether a spawn
// chases or flees, scaled by how its level compares with the player's lead plus a stable
// per-individual PID bias (-3..+3 levels, triangular) and sight variance (-1..+1):
//   tier              sight   chases (effWild >= lead - m)   flees (lead >= effWild + f)
//   0 timid (-3)      5       never                          -5
//   1 shy (-2)        4       never                          +1
//   2 wary (-1)       3       never                          +5
//   3 calm (0)        0       never                          never (flees at sight 3 under Repel)
//   4 territorial     3       -3                             +12
//   5 aggressive      4       -7  (+ decaying base aggro)    +20
//   6 ferocious       5       -15 (+ decaying base aggro)    never (unless Repel)
static const uint8_t s_ow_tier_sight[7]      = { 5u, 4u, 3u, 0u, 3u, 4u, 5u };
static const int8_t  s_ow_tier_chase_diff[7] = { 127, 127, 127, 127, -3, -7, -15 };
static const int8_t  s_ow_tier_flee_diff[7]  = { -5, 1, 5, 127, 12, 20, 127 };
// Residual aggression past the normal chase window for the higher tiers (aggressive, ferocious).
// Probability out of 256 decays smoothly (half-life 16 levels) toward a small nonzero floor so
// even at max level gap some bold individuals still pick a fight, while getting fewer and fewer
// as the player's lead outlevels them (overridden by Repel for lower-level spawns).
static const uint8_t s_ow_tier_base_floor[7] = { 0u, 0u, 0u, 0u, 0u, 8u, 20u };
static const uint8_t s_ow_tier_base_span[7]  = { 0u, 0u, 0u, 0u, 0u, 112u, 160u };
// Pursuit tenacity & effort scaled by temperament (territorial -> aggressive -> ferocious):
//   give_up:    extra tiles beyond sight before dropping chase/flee
//   notice_min: base '...' thinking ticks before moving (+0..7 PID jitter)
//   search_min: base '?' searching ticks after losing sight (+0..49 PID jitter)
//   spe_bias:   effective Base Speed bonus from temperament effort/panic
static const uint8_t s_ow_tier_give_up[7]    = { 2u, 2u, 1u, 1u, 1u, 3u, 5u };
static const uint8_t s_ow_tier_notice_min[7] = { 5u, 8u, 10u, 14u, 18u, 13u, 9u };
static const uint8_t s_ow_tier_search_min[7] = { 0u, 0u, 0u, 0u, 64u, 96u, 144u };
static const int8_t  s_ow_tier_spe_bias[7]   = { 8, 0, -8, 0, -10, 0, 12 };

static inline uint32_t ow_base_aggro_chance(uint32_t tier, uint32_t excess) {
    uint32_t fl = s_ow_tier_base_floor[tier];
    uint32_t sp = s_ow_tier_base_span[tier];
    if (fl == 0u && sp == 0u) return 0u;
    uint32_t q = excess >> 4;
    uint32_t r = excess & 15u;
    uint32_t hi = (q < 8u) ? (sp >> q) : 0u;
    uint32_t lo = (q + 1u < 8u) ? (sp >> (q + 1u)) : 0u;
    return fl + hi - (((hi - lo) * r) >> 4);
}

// Compute movement stride (`*outWalkKind`: 12=8-tick walk, 16=4-tick run, 20=2-tick bike blitz)
// and minimum field ticks between step starts (player walk=8, player run=4, bike=2).
// Normal chasers move at 5..9 ticks/tile (outrunnable); fast/ferocious mons hit 2..2.5 ticks/tile
// (strictly faster than player running so they cannot be outrun in a straight line).
__attribute__((noinline))
static uint8_t ow_move_pace(uint32_t tier, uint32_t baseSpe, uint32_t h, uint32_t frame,
                            uint32_t chasing, uint32_t* outWalkKind) {
    static const uint8_t kChase[6][3] = {
        { 135u, 20u, 2u }, { 118u, 20u, 0u }, { 104u, 16u, 5u },
        {  82u, 16u, 6u }, {  58u, 16u, 7u }, {  38u, 12u, 8u },
    };
    static const uint8_t kFlee[3][3] = {
        { 105u, 16u, 5u }, { 75u, 16u, 6u }, { 45u, 16u, 7u },
    };
    int32_t eff = (int32_t)baseSpe + (int32_t)s_ow_tier_spe_bias[tier] + ((int32_t)((h >> 12) & 7u) - 3);
    const uint8_t (*tbl)[3] = chasing ? kChase : kFlee;
    uint32_t n = chasing ? 6u : 3u;
    uint8_t wk = 12u, wait = 9u;
    for (uint32_t k = 0u; k < n; ++k) {
        if (eff >= (int32_t)tbl[k][0]) {
            wk = tbl[k][1];
            wait = tbl[k][2] ? tbl[k][2] : (uint8_t)(2u + (frame & 1u));
            break;
        }
    }
    *outWalkKind = wk;
    if (!chasing && ((frame ^ h) & 3u) == 0u) wait++;
    return wait;
}

static inline uint32_t ow_pid_hash(const uint8_t* slot) {
    uint32_t h = *(const uint32_t*)(slot + 0x1Cu);
    h ^= h >> 16;
    h *= 0x45D9F3Bu;
    h ^= h >> 16;
    return h;
}

// Level of the first party member that can battle (not an Egg, not fainted); 0 if none.
static uint32_t ow_lead_level(void* gameSys) {
    void* gd = B2_GameSys_GetGameData(gameSys);
    void* party = gd ? OW_GameData_GetParty(gd) : (void*)0;
    if (!party) return 0u;
    uint32_t n = B2_PokeParty_GetPkmCount(party);
    for (uint32_t k = 0u; k < n; ++k) {
        void* mon = B2_PokeParty_GetPkm(party, k);
        if (!mon || B2_PokePara_GetParam(mon, 0x4Cu, 0u) != 0u) continue;   // Egg
        if (B2_PokePara_GetParam(mon, 0xA0u, 0u) == 0u) continue;          // fainted
        return B2_PokePara_GetParam(mon, 0x9Eu, 0u);
    }
    return 0u;
}

// Returns 1 if any Repel (regular Repel/Super/Max Repel or Wii Infinite Repel) is active.
static uint32_t ow_is_repel_active(void* gameSys) {
    void* gd = gameSys ? B2_GameSys_GetGameData(gameSys) : (void*)0;
    void* sd = gd ? B2_GameData_GetSaveData(gd) : B2_SAVEDATA_GLOBAL_PTR;
    if (!sd) return 0u;
    void* encSave = B2_SaveData_GetEncountSave(sd);
    if (!encSave) return 0u;
    return B2_EncountSave_IsRepelInactive(encSave) == 0u ? 1u : 0u;
}

// Initialize EncCtx for ambient Overworld Encounter spawning, clearing the Repel active bit
// (bit 2 of encCtx->flags @ +0x28) so Repels never suppress overworld spawns; instead,
// ow_slot_reaction makes lower-level wild Pokémon flee and refuse to attack.
__attribute__((used))
void c_hook_ow_spawn_enc_init(uint8_t* encCtx, void* gameData, uint32_t encType,
                              uint32_t mode, uint32_t weather) {
    B2_OV36_EncCtx_Init(encCtx, gameData, encType, mode, weather);
    *(uint32_t*)(encCtx + 0x28u) &= ~4u;
}

// Signed reaction: +sight (Chebyshev tiles) to chase, -sight to flee, 0 if unbothered.
// Uses the spawned PokePara's PID (+0x1C) for stable per-individual courage/sight noise.
// Under Repel, any spawn strictly lower-level than the lead refuses to chase and flees instead.
__attribute__((noinline))
static int32_t ow_slot_reaction(const uint8_t* slot, uint32_t leadLevel, uint32_t repelActive) {
    uint32_t tier = ow_species_temperament(*(const uint16_t*)(slot + 0x10u));
    if (tier >= 7u) return 0;

    uint32_t wildLevel = *(const uint16_t*)(slot + 0x14u);
    uint32_t repelled = (repelActive != 0u && wildLevel < leadLevel) ? 1u : 0u;
    if (tier == OW_TEMP_CALM && !repelled) return 0;

    uint32_t h = ow_pid_hash(slot);
    int32_t sight = (int32_t)(tier == OW_TEMP_CALM ? 3u : s_ow_tier_sight[tier]);
    uint32_t sv = (h >> 4) & 3u;
    if (sv == 0u) sight -= 1;
    else if (sv == 3u) sight += 1;
    if (sight < 2) sight = 2;

    if (repelled) return -sight;

    int32_t bias = (int32_t)((h & 3u) + ((h >> 2) & 3u)) - 3;
    int32_t effDiff = (int32_t)wildLevel + bias - (int32_t)leadLevel;
    int32_t chaseDiff = (int32_t)s_ow_tier_chase_diff[tier];

    if (effDiff >= chaseDiff) return sight;
    if (s_ow_tier_base_floor[tier] != 0u) {
        uint32_t excess = (uint32_t)(chaseDiff - effDiff);
        if (((h >> 24) & 0xFFu) < ow_base_aggro_chance(tier, excess)) return sight;
    }
    if (-effDiff >= (int32_t)s_ow_tier_flee_diff[tier]) return -sight;
    return 0;
}

// Can the encounter in `slot` stand on grid tile (x, z)? Mirrors the wander checks in the
// original tick so chasers stay on their own terrain and encounter zone.
static uint32_t ow_tile_ok(uint8_t* slot, const uint8_t* actor, void* mmdlSys, const uint32_t* ctx,
                           void* playerMmdl, int32_t x, int32_t z) {
    int32_t layer = *(const int16_t*)(slot + 0x0Au);
    if (BB2_OW_SPACING_FN((uint32_t)x, (uint32_t)layer, (uint32_t)z, slot) < 1u) return 0u;
    if (B2_MMDLSYS_SearchGridPos(mmdlSys, (uint32_t)x, (uint32_t)layer, (uint32_t)z, 1u) != 0u) return 0u;

    uint32_t vec[3];
    vec[0] = *(const uint32_t*)(actor + 0x44u) + ((uint32_t)(x - *(const int16_t*)(actor + 0x3Cu)) << 16);
    vec[1] = *(const uint32_t*)(actor + 0x48u);
    vec[2] = *(const uint32_t*)(actor + 0x4Cu) + ((uint32_t)(z - *(const int16_t*)(actor + 0x40u)) << 16);
    uint32_t attr = B2_Map_GetAttr((void*)ctx[0], vec);
    if ((attr & 0x00010000u) != 0u) return 0u;
    if (B2_MapAttr_GetBehavior(attr, 0u) != *(const uint16_t*)(slot + 0x16u)) return 0u;

    uint32_t zone[16];
    if (B2_Field_GetEncountZone(playerMmdl, vec, zone) == 0u) return 0u;
    return zone[0] == *(const uint32_t*)(slot + 0x04u) ? 1u : 0u;
}

// Lazily cache Personal Base Speed (param 3) once per spawn so chasing/fleeing never hits NitroFS.
__attribute__((noinline))
static uint32_t ow_slot_base_spe(uint32_t i, uint8_t* slot) {
    uint32_t spe = s_ow_aggro.baseSpe[i];
    if (spe != 0u) return spe;
    uint32_t sp = *(const uint16_t*)(slot + 0x10u);
    void* pp = slot + 0x1Cu;
    uint32_t form = (B2_PokePara_GetParam(pp, 5u, 0u) == sp) ? B2_PokePara_GetParam(pp, 0x6Fu, 0u) : 0u;
    spe = B2_PML_PersonalGetParam(sp, form, 3u) & 0xFFu;
    if (spe == 0u) spe = 50u;
    s_ow_aggro.baseSpe[i] = (uint8_t)spe;
    return spe;
}

static const int8_t s_ow_dx[4] = { 0, 0, -1, 1 };
static const int8_t s_ow_dz[4] = { -1, 1, 0, 0 };

__attribute__((noinline))
static void ow_keep_alive(uint8_t* mv, uint32_t frame) {
    if ((int32_t)(*(uint32_t*)(mv + 0x00u) - frame) < 120) *(uint32_t*)(mv + 0x00u) = frame + 120u;
    *(uint32_t*)(mv + 0x04u) = frame + 60u;
}

__attribute__((noinline))
static void ow_try_set_acmd(void* actor, uint32_t acmd) {
    if (B2_MMDL_CanSetAcmd(actor) != 0u) B2_MMDL_SetAcmd(actor, acmd);
}

__attribute__((noinline))
static void ow_step_actor(uint8_t* mv, void* actor, int32_t mx, int32_t mz, uint32_t dir, uint32_t walkKind) {
    int32_t nx = mx + s_ow_dx[dir & 3u];
    int32_t nz = mz + s_ow_dz[dir & 3u];
    mv[0x11u] = 1u;
    *(int16_t*)(mv + 0x08u) = (int16_t)nx;   // drag the wander home along
    *(int16_t*)(mv + 0x0Au) = (int16_t)nz;
    *(int16_t*)(mv + 0x0Cu) = (int16_t)nx;
    *(int16_t*)(mv + 0x0Eu) = (int16_t)nz;
    B2_MMDL_SetAcmd(actor, B2_Acmd_WalkCode(dir, walkKind));
}

// The Following Pokémon (or a story partner) is the MMDL allocated right after the player
// (MMDL stride 0x100) with status bit 15 set, standing on a tile next to the player.
// Chasers treat touching it as touching the player, so the follower is never a shield.
static const uint8_t* ow_follower(const uint8_t* pm) {
    const uint8_t* f = pm + 0x100u;
    if ((*(const uint32_t*)f & 0x8000u) == 0u) return (const uint8_t*)0;
    if (*(const uint16_t*)(f + 0x3Eu) != *(const uint16_t*)(pm + 0x3Eu)) return (const uint8_t*)0;
    int32_t d = ow_abs((int32_t)*(const int16_t*)(f + 0x3Cu) - *(const int16_t*)(pm + 0x3Cu)) +
                ow_abs((int32_t)*(const int16_t*)(f + 0x40u) - *(const int16_t*)(pm + 0x40u));
    return d == 1 ? f : (const uint8_t*)0;
}

// Manhattan distance from grid (x, z) to an MMDL's grid tile.
static inline int32_t ow_grid_dist(int32_t x, int32_t z, const uint8_t* m) {
    return ow_abs(x - *(const int16_t*)(m + 0x3Cu)) + ow_abs(z - *(const int16_t*)(m + 0x40u));
}

// Cardinal direction (0 up, 1 down, 2 left, 3 right) from `actor` toward `tgt`.
__attribute__((noinline))
static uint32_t ow_dir_toward(const uint8_t* actor, const uint8_t* tgt) {
    int32_t dx = (int32_t)*(const int16_t*)(tgt + 0x3Cu) - *(const int16_t*)(actor + 0x3Cu);
    int32_t dz = (int32_t)*(const int16_t*)(tgt + 0x40u) - *(const int16_t*)(actor + 0x40u);
    return (ow_abs(dx) > ow_abs(dz)) ? (dx < 0 ? 2u : 3u) : (dz < 0 ? 0u : 1u);
}

// Return `pm` or `follower` when `(x, z)` is orthogonally adjacent to either, else NULL.
__attribute__((noinline))
static const uint8_t* ow_adj_target(int32_t x, int32_t z, const uint8_t* pm, const uint8_t* follower) {
    if (ow_grid_dist(x, z, pm) == 1) return pm;
    if (follower && ow_grid_dist(x, z, follower) == 1) return follower;
    return (const uint8_t*)0;
}

// Breadth-first search over the chaser's terrain (a 15x15 window centred on it) for the
// shortest route to any tile next to the player or their follower. Returns the first
// direction to step (0 up, 1 down, 2 left, 3 right) or 0xFF when no route exists.
#define OW_PATH_R    7
#define OW_PATH_W    (2 * OW_PATH_R + 1)
#define OW_PATH_N    (OW_PATH_W * 16)          // rows use a 16-wide stride (no divide)

__attribute__((noinline))
static uint32_t ow_path_dir(uint8_t* slot, const uint8_t* actor, void* mmdlSys, const uint32_t* ctx,
                            const uint8_t* pm, const uint8_t* follower) {
    volatile uint8_t seen[OW_PATH_N];    // volatile: keep clang from emitting memset
    uint8_t first[OW_PATH_N];
    uint8_t queue[OW_PATH_N];
    for (uint32_t k = 0u; k < OW_PATH_N; ++k) seen[k] = 0u;

    int32_t ox = *(const int16_t*)(actor + 0x3Cu) - OW_PATH_R;
    int32_t oz = *(const int16_t*)(actor + 0x40u) - OW_PATH_R;
    uint32_t start = (OW_PATH_R << 4) | OW_PATH_R;
    uint32_t head = 0u, tail = 0u;
    seen[start] = 1u;
    queue[tail++] = (uint8_t)start;

    while (head < tail) {
        uint32_t cur = queue[head++];
        int32_t cx = (int32_t)(cur & 15u), cz = (int32_t)(cur >> 4);
        for (uint32_t d = 0u; d < 4u; ++d) {
            int32_t nx = cx + s_ow_dx[d], nz = cz + s_ow_dz[d];
            if (nx < 0 || nz < 0 || nx >= OW_PATH_W || nz >= OW_PATH_W) continue;
            uint32_t idx = ((uint32_t)nz << 4) | (uint32_t)nx;
            if (seen[idx]) continue;
            seen[idx] = 1u;
            int32_t gx = ox + nx, gz = oz + nz;
            if (!ow_tile_ok(slot, actor, mmdlSys, ctx, (void*)pm, gx, gz)) continue;
            first[idx] = (cur == start) ? (uint8_t)d : first[cur];
            if (ow_adj_target(gx, gz, pm, follower)) return first[idx];
            queue[tail++] = (uint8_t)idx;
        }
    }
    return 0xFFu;
}

// Pick a legal neighbor tile on the spawn's terrain that strictly increases squared
// distance from the player (avoiding the follower), using `seed` to break ties naturally.
__attribute__((noinline))
static uint32_t ow_flee_dir(uint8_t* slot, const uint8_t* actor, void* mmdlSys, const uint32_t* ctx,
                            const uint8_t* pm, const uint8_t* follower, uint32_t seed) {
    int32_t mx = *(const int16_t*)(actor + 0x3Cu);
    int32_t mz = *(const int16_t*)(actor + 0x40u);
    int32_t px = *(const int16_t*)(pm + 0x3Cu);
    int32_t pz = *(const int16_t*)(pm + 0x40u);
    int32_t bestSq = (mx - px) * (mx - px) + (mz - pz) * (mz - pz);
    uint32_t bestDir = 0xFFu;

    for (uint32_t k = 0u; k < 4u; ++k) {
        uint32_t d = (k + seed) & 3u;
        int32_t nx = mx + s_ow_dx[d];
        int32_t nz = mz + s_ow_dz[d];
        int32_t nSq = (nx - px) * (nx - px) + (nz - pz) * (nz - pz);
        if (nSq <= bestSq) continue;
        if (follower && ow_grid_dist(nx, nz, follower) == 0) continue;
        if (!ow_tile_ok(slot, actor, mmdlSys, ctx, (void*)pm, nx, nz)) continue;
        bestSq = nSq;
        bestDir = d;
    }
    return bestDir;
}

// Terrain behavior under the player's current grid tile (the tile it is stepping onto).
static uint32_t ow_player_behavior(const uint32_t* ctx, const uint8_t* pm) {
    uint32_t vec[3];
    vec[0] = ((uint32_t)(int32_t)*(const int16_t*)(pm + 0x3Cu) << 16) + 0x8000u;
    vec[1] = *(const uint32_t*)(pm + 0x48u);
    vec[2] = ((uint32_t)(int32_t)*(const int16_t*)(pm + 0x40u) << 16) + 0x8000u;
    return B2_MapAttr_GetBehavior(B2_Map_GetAttr((void*)ctx[0], vec), 0u);
}

// Reset per-slot aggro state and cached mark pointers (called on map change or pounce).
__attribute__((noinline))
static void ow_aggro_reset(void) {
    volatile uint32_t* p = (volatile uint32_t*)s_ow_aggro.state;
    for (uint32_t k = 0u; k < (sizeof(s_ow_aggro) - 8u) >> 2; ++k) p[k] = 0u;
}

// Extend FLDEFF_GYOE module work (0x38 -> 0x5C bytes) to preload existing in-game bubbles
// a/0/7/4[163, 175, 179] at +0x38/+0x3C/+0x40 (= +0x24 + {5,6,7}*4, drawn natively by GYOE_Draw).
static const uint8_t kOwGyoeExtArcIds[3] = { 163u, 175u, 179u };

__attribute__((used))
void* c_hook_ow_gyoe_init(void* fldeff, uint32_t heapId) {
    uint32_t* w = (uint32_t*)B2_GFL_HeapAlloc(heapId, 0x5Cu, 1u, "", 0x6Fu);
    if (!w) return (void*)0;
    w[0] = (uint32_t)fldeff;
    B2_GYOE_LoadVanillaModels(w);
    for (uint32_t k = 0u; k < 4u; ++k) {
        uint32_t* md = (uint32_t*)B2_G3D_MdlGetData((void*)w[5u + k]);
        B2_G3D_SetMaterialAlpha((void*)md[1], 0u);
    }
    void* arc = B2_FLDEFF_GetArc(fldeff);
    for (uint32_t k = 0u; k < 3u; ++k) {
        void* res = B2_G3D_ResLoad(arc, (uint32_t)kOwGyoeExtArcIds[k]);
        B2_G3D_ResSetup(res);
        void* mdl = B2_G3D_MdlCreate(res, 0u, res);
        void* obj = B2_G3D_ObjCreate(mdl, 0u, 0u);
        uint32_t* md = (uint32_t*)B2_G3D_MdlGetData(mdl);
        B2_G3D_SetMaterialAlpha((void*)md[1], 0u);
        w[(0x38u >> 2) + k] = (uint32_t)obj;
        w[(0x44u >> 2) + k] = (uint32_t)mdl;
        w[(0x50u >> 2) + k] = (uint32_t)res;
    }
    return w;
}

__attribute__((used))
void c_hook_ow_gyoe_del(void* fldeff, void* work) {
    if (work) {
        uint32_t* p = (uint32_t*)work + (0x38u >> 2);
        for (uint32_t k = 0u; k < 3u; ++k, ++p) {
            if (p[0]) B2_G3D_ObjFree((void*)p[0]);
            if (p[3]) B2_G3D_MdlFree((void*)p[3]);
            if (p[6]) B2_G3D_ResFree((void*)p[6]);
        }
    }
    B2_GYOE_DelOrig(fldeff, work);
}

// Lower FLDEFF_GYOE bubbles over shorter Overworld Encounter wild Pokémon (modelId 0xE000..0xEFFF)
// along the camera-up axis and halve the pop-bounce arc so each mark sits right above its owner,
// while keeping vanilla Trainer/Player bubble height untouched.
__attribute__((used))
void c_hook_ow_gyoe_pos(uint32_t* w, int32_t* vec) {
    B2_GYOE_CalcPosOrig(w, vec);
    const uint8_t* actor = (const uint8_t*)w[0x0Cu >> 2];
    if (actor && (*(const uint16_t*)(actor + 0x0Cu) & 0xF000u) == 0xE000u) {
        int32_t drop = 0x9000 + (int32_t)(w[0x28u >> 2] >> 1);
        vec[1] -= drop;
        vec[2] += (drop >> 1);
    }
}

__attribute__((noinline))
static void* ow_gyoe_spawn(uint32_t fieldMap, void* actor, uint32_t type) {
    void* fldeff = B2_OV36_GetFldEff((void*)fieldMap);
    if (fldeff && B2_FLDEFF_CheckRegist(fldeff, 4u) != 0u) {
        return B2_FLDEFF_GyoeCreateAuto(fldeff, actor, type, 0u);
    }
    return (void*)0;
}

// Keep Black 2's built-in silent FLDEFF_GYOE mark (1='?', 3='...', 5=angry, 6=engage '!',
// 7=scared, 8+=clear) above `actor`, validating the cached FLDEFF_TASK* so a recycled task
// slot is never touched. Switching types updates the preloaded model in place with a pop bounce.
__attribute__((noinline))
static void ow_aggro_mark(uint32_t i, uint32_t fieldMap, void* actor, uint32_t type) {
    uint32_t* t = (uint32_t*)s_ow_aggro.mark[i];
    if (t && t[0] != 0u && t[0xC4u >> 2] == OW_GYOE_AUTO_UPDATE_FN) {
        uint32_t* w = t + (0x18u >> 2);
        if (w[0x0Cu >> 2] == (uint32_t)actor && w[0x18u >> 2] == fieldMap) {
            if (type >= 8u) {
                w[0x24u >> 2] = 1u;
                s_ow_aggro.mark[i] = (void*)0;
                return;
            }
            if (w[0] != type) {
                w[0] = type;
                w[0x1Cu >> 2] = 0u;
                w[0x28u >> 2] = 0u;
                w[0x2Cu >> 2] = 0x6000u;
            }
            w[0x20u >> 2] = 0u;
            return;
        }
    }
    s_ow_aggro.mark[i] = (void*)0;
    if (type >= 8u) return;
    s_ow_aggro.mark[i] = ow_gyoe_spawn(fieldMap, actor, type);
}

// `gameSys` is the GameSystem; `fieldMap` is the FIELDMAP the OW tick's 0x0218xxxx getters take.
__attribute__((noinline))
static void ow_aggro_tick(uint32_t gameSys, uint32_t fieldMap) {
    if (s_ow_aggro.cooldown != 0u) s_ow_aggro.cooldown--;
    if (*(volatile uint32_t*)BB2_OW_BSS_BASE != fieldMap) return;
    if (s_ow_aggro.field != fieldMap) {
        s_ow_aggro.field = fieldMap;
        s_ow_aggro.aBuf = 0u;
        s_ow_aggro.aFlags = 0u;
        ow_aggro_reset();
    }

    void* actorSys = *(void* const*)((const uint8_t*)fieldMap + 0x40u);
    void* player = B2_OV36_GetPlayer((void*)fieldMap);
    if (!actorSys || !player) return;
    uint8_t* pm = (uint8_t*)B2_Player_GetMMDL(player);
    if (!pm) return;
    void* mmdlSys = B2_OV36_GetMMDLSys((void*)fieldMap);
    int32_t px = *(const int16_t*)(pm + 0x3Cu);
    uint16_t py = *(const uint16_t*)(pm + 0x3Eu);
    int32_t pz = *(const int16_t*)(pm + 0x40u);
    uint32_t frame = *OW_FRAME_PTR;

    // Reactions only apply while the player stands on the spawn's own terrain (grass, water...).
    uint32_t ctx[5];
    BB2_OW_MAP_CTX_INIT_FN(ctx, (void*)fieldMap, pm);
    if (ctx[0] == 0u) return;
    uint32_t playerBehavior = ow_player_behavior(ctx, pm);
    uint32_t leadLevel = ow_lead_level((void*)gameSys);
    uint32_t repelActive = ow_is_repel_active((void*)gameSys);
    const uint8_t* follower = ow_follower(pm);

    for (uint32_t i = 0u; i < OW_SLOT_COUNT; ++i) {
        if ((s_ow_aggro.aFlags & OW_AFLAG_HOLD_MASK) == i + 1u) continue;
        uint8_t* slot = ow_slot(i);
        uint8_t* mv = ow_move(i);
        if (s_ow_aggro.wait[i] != 0u) s_ow_aggro.wait[i]--;

        int32_t react = *(const uint16_t*)(slot + 0x0Eu) != 0u ? ow_slot_reaction(slot, leadLevel, repelActive) : 0;
        uint32_t sight = (uint32_t)(react < 0 ? -react : react);
        void* actor = (sight != 0u) ? (void*)BB2_OW_GET_SLOT_ACTOR_FN(actorSys, slot, i) : (void*)0;
        if (!actor) {
            s_ow_aggro.state[i] = 0u;
            s_ow_aggro.mark[i] = (void*)0;
            s_ow_aggro.baseSpe[i] = 0u;
            continue;
        }

        uint32_t tier = ow_species_temperament(*(const uint16_t*)(slot + 0x10u));
        if (tier >= 7u) tier = OW_TEMP_CALM;
        uint32_t h = ow_pid_hash(slot);
        uint32_t tag = (h >> 16) & 0x1Fu;
        if (tag == 0u) tag = 1u;
        uint32_t tagBits = tag << 3;
        uint32_t rawSt = s_ow_aggro.state[i];
        uint32_t st = rawSt & 7u;
        if ((rawSt & ~7u) != tagBits) {
            // Fresh spawn in this slot: grant a brief grace period before it can react or attack.
            s_ow_aggro.state[i] = (uint8_t)(tagBits | OW_AGGRO_GRACE);
            s_ow_aggro.wait[i] = (uint8_t)OW_SPAWN_GRACE_TICKS;
            s_ow_aggro.mark[i] = (void*)0;
            s_ow_aggro.baseSpe[i] = 0u;
            continue;
        }
        if (st == OW_AGGRO_GRACE) {
            if (s_ow_aggro.wait[i] != 0u) continue;
            st = OW_AGGRO_IDLE;
            s_ow_aggro.state[i] = (uint8_t)(tagBits | OW_AGGRO_IDLE);
        }

        int32_t mx = *(const int16_t*)((const uint8_t*)actor + 0x3Cu);
        int32_t mz = *(const int16_t*)((const uint8_t*)actor + 0x40u);
        int32_t dx = px - mx;
        int32_t dz = pz - mz;
        int32_t adx = ow_abs(dx), adz = ow_abs(dz);
        uint32_t active = (st != OW_AGGRO_IDLE && st != OW_AGGRO_SEARCHING) ? 1u : 0u;
        int32_t range = (int32_t)sight + (active ? (int32_t)s_ow_tier_give_up[tier] : 0);
        uint32_t sees = (*(const uint16_t*)((const uint8_t*)actor + 0x3Eu) == py &&
                         adx <= range && adz <= range &&
                         playerBehavior == *(const uint16_t*)(slot + 0x16u)) ? 1u : 0u;

        if (!sees && st == OW_AGGRO_IDLE) continue;

        // Keep searching/active chasers and fleers from despawning or wandering off.
        ow_keep_alive(mv, frame);

        if (!sees) {
            // Fleeing Pokémon relax back to idle once the player leaves their terrain/sight.
            if (st == OW_AGGRO_SPOOKED || st == OW_AGGRO_FLEEING) {
                s_ow_aggro.state[i] = (uint8_t)(tagBits | OW_AGGRO_IDLE);
                ow_aggro_mark(i, fieldMap, actor, OW_MARK_CLEAR);
                continue;
            }
            if (st != OW_AGGRO_SEARCHING) {
                s_ow_aggro.state[i] = (uint8_t)(tagBits | OW_AGGRO_SEARCHING);
                s_ow_aggro.wait[i] = (uint8_t)(s_ow_tier_search_min[tier] + (((h >> 9) & 7u) * 7u));
            } else if (s_ow_aggro.wait[i] == 0u) {
                s_ow_aggro.state[i] = (uint8_t)(tagBits | OW_AGGRO_IDLE);
                ow_aggro_mark(i, fieldMap, actor, OW_MARK_CLEAR);
                continue;
            }
            ow_aggro_mark(i, fieldMap, actor, OW_MARK_QUESTION);
            if ((s_ow_aggro.wait[i] & 31u) == 0u) {
                ow_try_set_acmd(actor, ((s_ow_aggro.wait[i] >> 5) + h) & 3u);
            }
            continue;
        }

        if (react < 0) {
            // Afraid: show '...' while startled/thinking, then scared face (#179) while fleeing.
            if (st != OW_AGGRO_SPOOKED && st != OW_AGGRO_FLEEING) {
                uint32_t noticeMin = s_ow_tier_notice_min[tier];
                if (repelActive && noticeMin > 8u) noticeMin = 8u;
                s_ow_aggro.state[i] = (uint8_t)(tagBits | OW_AGGRO_SPOOKED);
                s_ow_aggro.wait[i] = (uint8_t)(noticeMin + ((h >> 6) & 7u));
                ow_try_set_acmd(actor, ow_dir_toward((const uint8_t*)actor, pm));
                ow_aggro_mark(i, fieldMap, actor, OW_MARK_ELLIPSIS);
                continue;
            }
            if (st == OW_AGGRO_SPOOKED) {
                if (s_ow_aggro.wait[i] != 0u) {
                    ow_aggro_mark(i, fieldMap, actor, OW_MARK_ELLIPSIS);
                    continue;
                }
                s_ow_aggro.state[i] = (uint8_t)(tagBits | OW_AGGRO_FLEEING);
            }
            ow_aggro_mark(i, fieldMap, actor, OW_MARK_SCARED);
        } else {
            // Aggressive: show '...' while sizing up/thinking, then angry face (#163) while chasing.
            if (st == OW_AGGRO_IDLE || st == OW_AGGRO_SPOOKED || st == OW_AGGRO_FLEEING) {
                s_ow_aggro.state[i] = (uint8_t)(tagBits | OW_AGGRO_NOTICE);
                s_ow_aggro.wait[i] = (uint8_t)(s_ow_tier_notice_min[tier] + ((h >> 6) & 7u));
                ow_try_set_acmd(actor, ow_dir_toward((const uint8_t*)actor, pm));
                ow_aggro_mark(i, fieldMap, actor, OW_MARK_ELLIPSIS);
                continue;
            }
            if (st == OW_AGGRO_NOTICE) {
                if (s_ow_aggro.wait[i] != 0u) {
                    ow_aggro_mark(i, fieldMap, actor, OW_MARK_ELLIPSIS);
                    continue;
                }
                s_ow_aggro.state[i] = (uint8_t)(tagBits | OW_AGGRO_CHASING);
            } else if (st == OW_AGGRO_SEARCHING) {
                // Re-entered grass/sight while searching: resume chasing immediately without delay.
                s_ow_aggro.state[i] = (uint8_t)(tagBits | OW_AGGRO_CHASING);
                s_ow_aggro.wait[i] = 0u;
            }
            ow_aggro_mark(i, fieldMap, actor, OW_MARK_ANGRY);

            // Next to the player or their follower: must turn to face them before pouncing.
            const uint8_t* adj = ow_adj_target(mx, mz, pm, follower);
            if (adj || adx + adz == 0) {
                if (adj && B2_MMDL_CanSetAcmd(actor) != 0u) {
                    uint32_t needDir = ow_dir_toward((const uint8_t*)actor, adj);
                    if (*(const uint16_t*)((const uint8_t*)actor + 0x18u) != needDir) {
                        B2_MMDL_SetAcmd(actor, needDir);
                        s_ow_aggro.wait[i] = 2u;   // let the turn sprite frame settle before pounce
                    }
                }
                continue;
            }
        }
        if (s_ow_aggro.wait[i] != 0u || B2_MMDL_CanSetAcmd(actor) == 0u) continue;
        if (ctx[3] == 0u || ctx[4] == 0u) return;

        uint32_t chasing = (react >= 0) ? 1u : 0u;
        uint32_t walkKind = 16u;
        uint8_t stepWait = ow_move_pace(tier, ow_slot_base_spe(i, slot), h, frame, chasing, &walkKind);
        uint32_t dir = chasing
            ? ow_path_dir(slot, (const uint8_t*)actor, mmdlSys, ctx, pm, follower)
            : ow_flee_dir(slot, (const uint8_t*)actor, mmdlSys, ctx, pm, follower, h >> 12);
        if (dir != 0xFFu) ow_step_actor(mv, actor, mx, mz, dir, walkKind);
        s_ow_aggro.wait[i] = stepWait;
    }
}

// Cancel any active walk/turn action command on an overworld encounter actor,
// snap it onto grid tile tgt[0..2] preserving world height, stop its walk anim,
// and turn it to face `faceDir` so it stays planted on the interacted tile.
__attribute__((noinline))
static void ow_halt_slot_on_tile(uint8_t* slot, uint8_t* mv, const int16_t tgt[3], uint16_t faceDir) {
    uint8_t* actor = *(uint8_t* const*)slot;
    int16_t tx = tgt[0], ty = tgt[1], tz = tgt[2];
    int32_t pos[3];
    pos[0] = ow_interact_tile_center_fx32(tx);
    pos[1] = *(const int32_t*)(actor + 0x48u);
    pos[2] = ow_interact_tile_center_fx32(tz);
    B2_MMDL_SetWPosAll(actor, pos, faceDir);
    *(uint16_t*)(actor + 0x1Au) = faceDir;
    *(uint16_t*)(actor + 0x2Au) = 0u;
    *(int16_t*)(slot + 0x08u) = tx;
    *(int16_t*)(slot + 0x0Au) = ty;
    *(int16_t*)(slot + 0x0Cu) = tz;
    uint32_t xz = ((uint32_t)(uint16_t)tz << 16) | (uint16_t)tx;
    *(uint32_t*)(mv + 0x08u) = xz;
    *(uint32_t*)(mv + 0x0Cu) = xz;
    mv[0x10u] = (uint8_t)(faceDir & 3u);
    mv[0x11u] = 0u;
}

// Highlight combat start: immediately delete all slots' overhead marks (FLDEFF_Update pauses
// during the battle intro), then pop '!' (#50) over the player when the player initiated the
// bump-attack, or bold '!' (#175) over the wild Pokémon when it pounced on the player/follower.
__attribute__((noinline))
static void ow_combat_start_mark(uint8_t* slot, const uint8_t* frame, uint32_t playerAttack) {
    uint32_t fieldMap = *(const uint32_t*)(frame + 0x58u);
    void* actor = *(void* const*)slot;
    void* pm = *(void* const*)(frame + 0x54u);

    for (uint32_t k = 0u; k < OW_SLOT_COUNT; ++k) {
        uint32_t* t = (uint32_t*)s_ow_aggro.mark[k];
        if (t && t[0] != 0u && t[0xC4u >> 2] == OW_GYOE_AUTO_UPDATE_FN) {
            uint32_t* w = t + (0x18u >> 2);
            if (w[0x18u >> 2] == fieldMap) B2_FLDEFF_TaskDelete(t);
        }
    }
    s_ow_aggro.cooldown = (uint16_t)OW_AGGRO_COOLDOWN;
    s_ow_aggro.aBuf = 0u;
    s_ow_aggro.aFlags = 0u;
    ow_aggro_reset();

    void* markActor = (playerAttack && pm) ? pm : actor;
    if (!markActor) return;
    ow_gyoe_spawn(fieldMap, markActor, playerAttack ? OW_MARK_EXCLAIM : OW_MARK_ENGAGE);
}

__attribute__((noinline))
static uint32_t ow_pounce_check(uint8_t* slot, const uint8_t* frame, uint32_t i) {
    if (s_ow_aggro.cooldown != 0u) return 0u;
    if (i >= OW_SLOT_COUNT) return 0u;
    if ((s_ow_aggro.state[i] & 7u) != OW_AGGRO_CHASING || s_ow_aggro.wait[i] != 0u) return 0u;
    if (ow_move(i)[0x11u] != 0u) return 0u;
    void* gameSys = *(void* const*)(frame + 0x50u);
    if (ow_is_repel_active(gameSys) && *(const uint16_t*)(slot + 0x14u) < ow_lead_level(gameSys)) return 0u;

    const uint8_t* pm = *(const uint8_t* const*)(frame + 0x54u);
    void* actor = *(void* const*)slot;
    if (!pm || !actor || B2_MMDL_CanSetAcmd(actor) == 0u) return 0u;
    if (*(const uint16_t*)(slot + 0x0Au) != *(const uint16_t*)(pm + 0x3Eu)) return 0u;
    int32_t sx = *(const int16_t*)(slot + 0x08u), sz = *(const int16_t*)(slot + 0x0Cu);
    const uint8_t* tgt = ow_adj_target(sx, sz, pm, ow_follower(pm));
    if (!tgt) return 0u;
    // Wild Pokémon must visibly face the player (or follower) before starting combat.
    if (*(const uint16_t*)((const uint8_t*)actor + 0x18u) != ow_dir_toward((const uint8_t*)actor, tgt)) return 0u;

    // The player may have just stepped out of the grass since the last chase update.
    uint32_t ctx[5];
    BB2_OW_MAP_CTX_INIT_FN(ctx, *(void* const*)(frame + 0x58u), (void*)pm);
    if (ctx[0] == 0u || ow_player_behavior(ctx, pm) != *(const uint16_t*)(slot + 0x16u)) return 0u;

    ow_combat_start_mark(slot, frame, 0u);
    return 1u;
}

// Replaces the original "player bumped into this encounter" test inside the OW tick.
// `frame` is the tick's stack frame: +0x54 player MMDL, +0x58 FIELDMAP, +0x60 bump flag,
// +0x68/+0x6C/+0x70 player front tile z/layer/x.
__attribute__((used))
uint32_t c_hook_ow_bump_check(uint8_t* slot, const uint8_t* frame) {
    if (*(const uint32_t*)(frame + 0x4Cu) != 0u) return 0u;
    uint32_t i = 0u;
    while (i < OW_SLOT_COUNT && ow_slot(i) != slot) ++i;

    uint32_t flags = s_ow_aggro.aFlags;
    uint32_t immediate = ((flags & OW_AFLAG_READY) != 0u) ? 1u : 0u;
    uint32_t wantHold  = (!immediate && (flags & OW_AFLAG_WANT_HOLD) != 0u &&
                          (flags & OW_AFLAG_HOLD_MASK) == 0u) ? 1u : 0u;
    if (immediate || wantHold) {
        uint8_t* act = *(uint8_t* const*)slot;
        const uint8_t* pm = *(const uint8_t* const*)(frame + 0x54u);
        if (act && pm && i < OW_SLOT_COUNT) {
            int16_t tgt[3];
            uint16_t aimDir;
            if (immediate) {
                tgt[0] = *(const int16_t*)(frame + 0x70u);
                tgt[1] = *(const int16_t*)(frame + 0x6Cu);
                tgt[2] = *(const int16_t*)(frame + 0x68u);
                aimDir = *(const uint16_t*)(pm + 0x18u);
            } else {
                aimDir = (uint16_t)((flags >> OW_AFLAG_DIR_SHIFT) & 3u);
                ow_interact_front_tile(*(const int16_t*)(pm + 0x3Cu),
                                       *(const int16_t*)(pm + 0x3Eu),
                                       *(const int16_t*)(pm + 0x40u),
                                       aimDir, &tgt[0], &tgt[1], &tgt[2]);
            }
            uint8_t* mv = ow_move(i);
            uint32_t isMoving = (mv[0x11u] != 0u) ? 1u : 0u;
            if (ow_interact_tile_rank(tgt[0], tgt[1], tgt[2],
                                      *(const int16_t*)(slot + 0x08u),
                                      *(const int16_t*)(slot + 0x0Au),
                                      *(const int16_t*)(slot + 0x0Cu),
                                      isMoving,
                                      *(const int16_t*)(act + 0x36u),
                                      *(const int16_t*)(act + 0x38u),
                                      *(const int16_t*)(act + 0x3Au)) != 0u) {
                ow_halt_slot_on_tile(slot, mv, tgt, ow_opposite_dir(aimDir));
                if (immediate) {
                    ow_combat_start_mark(slot, frame, 1u);
                    return 1u;
                }
                ow_keep_alive(mv, *OW_FRAME_PTR);
                s_ow_aggro.aFlags = (uint8_t)((flags & ~OW_AFLAG_HOLD_MASK) | (i + 1u));
                return 0u;
            }
        }
    }
    return ow_pounce_check(slot, frame, i);
}

// --- 1b. Overworld Encounters Settings Toggle Runtime Gates (OV 36) ---

__attribute__((used))
uint32_t c_hook_ow_field_tick(uint32_t a0, uint32_t a1, uint32_t a2) {
    if (is_ow_encounters_enabled()) {
        const uint8_t* work = (const uint8_t*)a0;
        uint32_t observeStatus = *(const uint32_t*)(work + 0x1Cu);
        uint32_t moveStatus = *(const uint32_t*)(work + 0x20u);
        uint16_t faceDir = *(const uint16_t*)(work + 0x24u);
        uint32_t rawA = (*(const uint32_t*)(work + 0x28u) & 1u);
        uint16_t moveDir = *(const uint16_t*)(work + 0x30u);
        uint32_t vanillaA = (*(const uint32_t*)(work + 0x3Cu) & 1u);
        uint32_t pendingTurn = (moveDir <= 3u && moveDir != (faceDir & 3u)) ? 1u : 0u;
        uint32_t aReady = ow_interact_a_step(rawA, vanillaA, moveStatus, observeStatus,
                                             pendingTurn, &s_ow_aggro.aBuf);
        uint32_t hold = (s_ow_aggro.aBuf != 0u) ? (s_ow_aggro.aFlags & OW_AFLAG_HOLD_MASK) : 0u;
        if (aReady != 0u) {
            s_ow_aggro.aFlags = (uint8_t)(OW_AFLAG_READY | hold);
        } else if (rawA != 0u && s_ow_aggro.aBuf != 0u) {
            uint16_t aimDir = ow_interact_target_dir(faceDir, moveDir, pendingTurn);
            s_ow_aggro.aFlags = (uint8_t)(OW_AFLAG_WANT_HOLD | (aimDir << OW_AFLAG_DIR_SHIFT));
        } else {
            s_ow_aggro.aFlags = (uint8_t)hold;
        }
        uint32_t ev = BB2_OW_FIELD_TICK_FN(a0, a1, a2);
        s_ow_aggro.aFlags &= (uint8_t)(s_ow_aggro.aBuf != 0u ? OW_AFLAG_HOLD_MASK : 0u);
        if (ev == 0u) ow_aggro_tick(a1, a2);
        return ev;
    }
    s_ow_aggro.aBuf = 0u;
    s_ow_aggro.aFlags = 0u;
    volatile uint32_t* bss_field = (volatile uint32_t*)BB2_OW_BSS_BASE;
    if (*bss_field != 0u) {
        if (*bss_field == a2) {
            void* actorSys = *(void* const*)((const uint8_t*)a2 + 0x40u);
            for (uint32_t i = 0u; i < OW_SLOT_COUNT; ++i) {
                uint8_t* slot = ow_slot(i);
                if (*(uint16_t*)(slot + 0x0Eu) != 0u) {
                    BB2_OW_DESPAWN_SLOT_FN(actorSys, slot, i);
                }
            }
        }
        uint32_t* p = (uint32_t*)BB2_OW_BSS_BASE;
        for (uint32_t i = 0u; i < (BB2_OW_BSS_SIZE >> 2); ++i) {
            p[i] = 0u;
        }
    }
    return BB2_OW_ORIG_FIELD_TICK_FN(a0, a1, a2);
}

__attribute__((used))
uint32_t c_hook_ow_wild_encounter(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, uint32_t a4, uint32_t a5) {
    if (is_ow_encounters_enabled()) {
        return BB2_OW_WILD_ENCOUNTER_FN(a0, a1, a2, a3, a4, a5);
    }
    // Relocated wild-battle target in OW AL6 literal pool -> Collection wild-battle/Nuzlocke hook -> StartWildBattle
    fn_u32_6u32 orig_wild = (fn_u32_6u32)(*BB2_OW_ORIG_WILD_FN_PTR);
    return orig_wild(a0, a1, a2, a3, a4, a5);
}

// --- 2. Overworld Encounter Transient Actor (0xE000..0xEFFF) Save/Load Exclusion ---

__attribute__((used))
void c_hook_actor_save_save(void* system, void* save) {
    // ARM9 0x0200FC06 copies zone +0x0A to +0x10 and model +0x0C to +0x12.
    B2_ActorSave_Init_FN(save);
    uint32_t index = 0u;
    void* actor = (void*)0;
    uint8_t* entry = (uint8_t*)save;
    while (B2_ActorSave_IterSave_FN(system, &actor, &index) == 1u) {
        uint32_t moveFlags = *(const uint32_t*)((const uint8_t*)actor + 4u);
        uint16_t modelId   = *(const uint16_t*)((const uint8_t*)actor + 0x0Cu);
        if ((moveFlags & 0x00100000u) == 0u && (modelId & 0xF000u) != 0xE000u) {
            B2_ActorSave_SaveOne_FN(actor, entry);
            entry += 0x50u;
        }
    }
}

__attribute__((used))
void c_hook_actor_save_load(void* system, void* save) {
    uint8_t* entry = (uint8_t*)save;
    for (uint32_t i = 0u; i < 64u; i++, entry += 0x50u) {
        uint32_t flags   = *(const uint32_t*)(entry + 0u);
        uint16_t modelId = *(const uint16_t*)(entry + 0x12u);
        if ((flags & 1u) != 0u && (modelId & 0xF000u) != 0xE000u) {
            void* actor = B2_ActorSave_IterLoad_FN(system);
            B2_ActorSave_LoadOne_FN(actor, entry, system);
        }
    }
    *(uint16_t*)((uint8_t*)system + 6u) = 64u;
}

// --- 3. SELECT Quick Menu (Portable PC, Change Season, Auto Run, Close) ---

__attribute__((used))
void* c_hook_portable_pc_check_select(void* field, void* gameSys, void* arg2, uint32_t moveState) {
    if ((B2_GCTX_HIDGetPressedKeys() & 0x0004u) != 0u &&
        (moveState == 0u || moveState == 3u) &&
        B2_Field_CanOpenMenu() != 0u) {
        uint32_t* subscreen = *(uint32_t**)((uint8_t*)field + 0x24u);
        if (subscreen == (void*)0 || *subscreen != 6u) {
            uint32_t heapID = *(uint16_t*)field;
            return B2_OV12_EventScriptCall_Create(gameSys, 10091u, (void*)0, heapID);
        }
    }
    return B2_OV33_FieldEventCheckArea(field, gameSys, arg2);
}

// --- 4. Persistent Season Override (ARM9 @ 0x02034F6C, RTC_GetCurrentSeason) ---

__attribute__((used))
uint32_t c_hook_rtc_get_season(void) {
    uint16_t* p = B2_EventWork_GetWorkPtr((void*)0, BB2_WORK_SEASON_OVERRIDE);
    if (p != (void*)0) {
        uint16_t v = *p;
        if (v >= 1u && v <= 4u) {
            return (uint32_t)(v - 1u);
        }
    }
    uint32_t date[4];
    B2_RTC_GetDate(date);
    return (date[1] - 1u) & 3u;
}

// --- 5. Fake RTC (1 real hour = full 24h in-game day cycle, EventWork 0x5015) ---

static void bb2_get_effective_time(uint32_t* outH, uint32_t* outM, uint32_t* outS) {
    const volatile uint32_t* hw = (const volatile uint32_t*)0x021418E4u;
    uint32_t h = hw[0];
    uint32_t m = hw[1];
    uint32_t s = hw[2];
    if (h >= 24u) h = 0u;
    if (m >= 60u) m = 0u;
    if (s >= 60u) s = 0u;

    uint16_t* mode = B2_EventWork_GetWorkPtr((void*)0, BB2_WORK_DAY_CYCLE);
    if (mode != (void*)0 && *mode == 1u) {
        *outH = h;
        *outM = m;
        *outS = s;
        return;
    }

    // 1 real hour (3600 s) -> 24 in-game hours (86400 s): 150 real s = 1 in-game hour.
    // Exact division-free reciprocals over realSec in [0..3599]:
    //   fh = floor(realSec / 150)  via (realSec * 437) >> 16
    //   fm = floor(remSec / 60)    via (remSec * 34953) >> 21
    uint32_t realSec = m * 60u + s;
    uint32_t fh = (realSec * 437u) >> 16;
    if (fh >= 24u) fh = 23u;
    uint32_t remSec = (realSec - fh * 150u) * 24u;
    uint32_t fm = (remSec * 34953u) >> 21;
    if (fm >= 60u) fm = 59u;
    uint32_t fs = remSec - fm * 60u;
    *outH = fh;
    *outM = fm;
    *outS = fs;
}

__attribute__((used))
void c_hook_rtc_get_time(uint32_t* outTime) {
    if (!outTime) return;
    bb2_get_effective_time(&outTime[0], &outTime[1], &outTime[2]);
}

__attribute__((used))
uint32_t c_hook_rtc_get_time_seconds(void) {
    uint32_t h, m, s;
    bb2_get_effective_time(&h, &m, &s);
    return h * 3600u + m * 60u + s;
}
