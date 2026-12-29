#include "unwritten_bw1_scrcmd.h"
#include "unwritten_bw1_offsets.h"
#include "unwritten_bw1_gyms.h"
#include "unwritten_save_timeskip.h"

#include "communication/xtransceiver/xtransceiver.h"
#include "constants/arc.h"
#include "constants/sound.h"
#include "field/beacon/beacon_game_beacon_set.h"
#include "field/script/script.h"
#include "field/gimmick/gimmick_gym_driftveil_lift.h"
#include "field/script/script_command_proc.h"
#include "gfl/heap/heap.h"
#include "system/game/game_field_event.h"
#include "system/game/game_event.h"
#include "system/game/game_system.h"
#include "system/sound/sound_system.h"
#include "system/zone/zone_data.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef SDK_PORT_3DS
extern void NitroPort_Log(const char *fmt, ...);
#else
static void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
#endif

extern const FieldScriptCommand EVCMD_TABLE[];
extern const u32 EVCMD_MAX;

typedef struct {
    u16 start;
    u16 end;
    u16 fileId;
    u16 messageArcId;
    u16 messageFileNumber;
} UnwrittenGlobalScriptEntry;

/*
 * Exact 46-entry BW1 GLOBAL_SCRIPT_TABLE (ov010 @ 0x021701A8), relocated to
 * UNWRITTEN_BW1_SCRIPT_FILE_BASE (1856) and UNWRITTEN_BW1_TEXT_BANK_BASE (960).
 */
static const UnwrittenGlobalScriptEntry kBw1GlobalScripts[46] = {
    { 10520u, 10524u, 2754u,  3u, 1422u },
    { 10510u, 10519u, 2753u,  3u, 1118u },
    { 10500u, 10509u, 2752u,  3u, 1429u },
    { 10480u, 10499u, 2751u,  3u, 1387u },
    { 10470u, 10479u, 2750u,  3u,  960u },
    { 10460u, 10469u, 2749u,  3u, 1382u },
    { 10440u, 10459u, 2748u,  3u, 1246u },
    { 10435u, 10439u, 2747u,  3u, 1276u },
    { 10430u, 10434u, 2746u,  3u, 1421u },
    { 10425u, 10429u, 2745u,  3u, 1224u },
    { 10405u, 10424u, 2744u,  3u, 1221u },
    { 10400u, 10404u, 2743u,  3u, 1424u },
    { 10395u, 10399u, 2742u,  3u, 1308u },
    { 10390u, 10394u, 2741u,  3u, 1275u },
    { 10380u, 10389u, 2740u,  3u, 1241u },
    { 10350u, 10379u, 2739u,  3u, 1119u },
    { 10330u, 10349u, 2738u,  3u,  969u },
    { 10325u, 10329u, 2737u,  3u, 1242u },
    { 10315u, 10324u, 2736u,  3u, 1381u },
    { 10310u, 10314u, 2735u,  3u, 1244u },
    { 10290u, 10309u, 2734u,  3u, 1273u },
    { 10280u, 10289u, 2733u,  3u, 1245u },
    { 10270u, 10279u, 2732u,  3u, 1217u },
    { 10260u, 10269u, 2731u,  3u,  970u },
    { 10250u, 10259u, 2730u,  3u, 1118u },
    { 10200u, 10249u, 2729u,  3u, 1115u },
    { 10130u, 10149u, 2728u,  3u, 1223u },
    { 10110u, 10119u, 2727u,  3u, 1384u },
    { 10105u, 10109u, 2726u,  3u, 1431u },
    { 10100u, 10104u, 2725u,  3u, 1430u },
    { 10090u, 10099u, 2724u,  3u, 1274u },
    { 10000u, 10089u, 2723u,  3u, 1240u },
    {  9600u,  9699u, 2722u,  3u, 1118u },
    {  8000u,  8799u, 2721u,  3u, 1118u },
    {  7000u,  7799u, 2720u,  3u, 1243u },
    {  5000u,  6999u, 2719u,  3u, 1118u },
    {  3000u,  4999u, 2719u,  3u, 1118u },
    {  2800u,  2819u, 2718u,  3u, 1243u },
    {  2500u,  2799u, 2717u,  3u,  968u },
    {  2280u,  2299u, 2716u,  3u, 1385u },
    {  2260u,  2279u, 2715u,  3u, 1307u },
    {  2250u,  2259u, 2714u,  3u, 1220u },
    {  2225u,  2249u, 2713u,  3u, 1262u },
    {  2200u,  2224u, 2712u,  3u, 1386u },
    {  2100u,  2199u, 2711u,  3u, 1306u },
    {  2000u,  2099u, 2710u,  3u, 1118u },
};

static VMCommand sUnwrittenBw1CmdTable[UNWRITTEN_BW1_EVCMD_MAX];
static bool sUnwrittenBw1CmdTableInit = false;

static BOOL UnwrittenBw1_CmdStub0(VM *vm, void *env)
{
    (void)vm;
    (void)env;
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStubU16(VM *vm, void *env)
{
    (void)VM_Read16(vm);
    (void)env;
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStubU16ZeroOut(VM *vm, void *env)
{
    u16 *out = ScriptReadVar(vm, (FieldScriptEnv *)env);
    if (out != NULL) {
        *out = 0u;
    }
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStubU16x2(VM *vm, void *env)
{
    (void)VM_Read16(vm);
    (void)VM_Read16(vm);
    (void)env;
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStubU16x3(VM *vm, void *env)
{
    (void)VM_Read16(vm);
    (void)VM_Read16(vm);
    (void)VM_Read16(vm);
    (void)env;
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStubU16x6(VM *vm, void *env)
{
    for (int i = 0; i < 6; i++) {
        (void)VM_Read16(vm);
    }
    (void)env;
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStubU16x8(VM *vm, void *env)
{
    for (int i = 0; i < 8; i++) {
        (void)VM_Read16(vm);
    }
    (void)env;
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStubAnyVarZeroOut(VM *vm, void *env)
{
    (void)VM_Read16(vm);
    u16 *out = ScriptReadVar(vm, (FieldScriptEnv *)env);
    if (out != NULL) {
        *out = 0u;
    }
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStubVarAnyZeroOut(VM *vm, void *env)
{
    u16 *out = ScriptReadVar(vm, (FieldScriptEnv *)env);
    if (out != NULL) {
        *out = 0u;
    }
    (void)VM_Read16(vm);
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStubAnyVar2ZeroOut(VM *vm, void *env)
{
    (void)VM_Read16(vm);
    u16 *out1 = ScriptReadVar(vm, (FieldScriptEnv *)env);
    u16 *out2 = ScriptReadVar(vm, (FieldScriptEnv *)env);
    if (out1 != NULL) {
        *out1 = 0u;
    }
    if (out2 != NULL) {
        *out2 = 0u;
    }
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStriatonRestore(VM *vm, void *env)
{
    unwritten_striaton_restore(ScriptReadAny(vm, (FieldScriptEnv *)env));
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStriatonPress(VM *vm, void *env)
{
    unwritten_striaton_switch(ScriptReadAny(vm, (FieldScriptEnv *)env), TRUE);
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStriatonOpen(VM *vm, void *env)
{
    unwritten_striaton_open(ScriptReadAny(vm, (FieldScriptEnv *)env));
    return FALSE;
}

static BOOL UnwrittenBw1_CmdStriatonRelease(VM *vm, void *env)
{
    unwritten_striaton_switch(ScriptReadAny(vm, (FieldScriptEnv *)env), FALSE);
    return FALSE;
}

static BOOL UnwrittenBw1_CmdGymSwitchSfx(VM *vm, void *env)
{
    (void)VM_Read16(vm);
    (void)env;
    GFL_SoundSEPlay(SEQ_SE_FLD_138);
    return FALSE;
}

static BOOL UnwrittenBw1_CmdBook(VM *vm, void *env)
{
    unwritten_gym_books(ScriptReadAny(vm, env) == 0);
    return FALSE;
}

static BOOL UnwrittenBw1_CmdPlate(VM *vm, void *env)
{
    unwritten_gym_press(ScriptReadAny(vm, env));
    GFL_SoundSEPlay(SEQ_SE_FLD_138);
    return FALSE;
}

static GameEventReturnCode CasteliaTrainer(GameEvent *event, u32 *step, void *data)
{
    u16 trap = *(u16 *)data;
    if ((*step)++ == 0) {
        EventScriptCall_Start(event, 3 + trap, NULL, 0, HEAPID_TAIL(HEAPID_FIELD_MAP));
        return GAMEEVENT_CONTINUE;
    }
    EventScriptCall_Replace(event, 5 + trap, NULL, HEAPID_TAIL(HEAPID_FIELD_MAP));
    return GAMEEVENT_DONE;
}

static BOOL UnwrittenBw1_CmdCasteliaTrap(VM *vm, void *env)
{
    u16 trap = ScriptReadAny(vm, env);
    if (trap > 1) {
        return FALSE;
    }
    GameEvent *event = GameEvent_Create(FieldScriptEnv_GetGameSystem(env), NULL, CasteliaTrainer, sizeof(u16));
    if (!event) {
        return FALSE;
    }
    *(u16 *)GameEvent_GetData(event) = trap;
    ScriptWork_CallEvent(FieldScriptEnv_GetScriptWork(env), event);
    return TRUE;
}

static BOOL CallLiftEvent(FieldScriptEnv *env, GameEvent *event)
{
    if (event) {
        ScriptWork_CallEvent(FieldScriptEnv_GetScriptWork(env), event);
        return TRUE;
    }
    return FALSE;
}

static BOOL UnwrittenBw1_CmdLift(VM *vm, void *env)
{
    return CallLiftEvent(env, unwritten_gym_lift(ScriptReadAny(vm, env)));
}

static BOOL UnwrittenBw1_CmdPrepareFreight(VM *vm, void *env)
{
    unwritten_gym_prepare_freight();
    return FALSE;
}

static BOOL UnwrittenBw1_CmdFreight(VM *vm, void *env)
{
    return CallLiftEvent(env, unwritten_gym_freight(ScriptReadAny(vm, env)));
}

static BOOL UnwrittenBw1_CmdRestoreDragons(VM *vm, void *env)
{
    for (u16 i = 0; i < 3; i++) {
        unwritten_gym_restore_dragon(i);
    }
    return FALSE;
}

static BOOL UnwrittenBw1_CmdFinishDragon(VM *vm, void *env)
{
    unwritten_gym_restore_dragon(ScriptReadAny(vm, env));
    return FALSE;
}

static BOOL UnwrittenBw1_CmdLobbyLift(VM *vm, void *env)
{
    /* BW1 has no optional second rider and encodes no operand here. */
    DriftveilLift_PlaceAtBottom(FieldScriptEnv_GetGameSystem(env), FALSE);
    return FALSE;
}

static BOOL UnwrittenBw1_CmdDragonJump(VM *vm, void *env)
{
    unwritten_gym_jump(ScriptReadAny(vm, env));
    return FALSE;
}

static BOOL UnwrittenBw1_CmdDragonWing(VM *vm, void *env)
{
    u16 index = ScriptReadAny(vm, env);
    unwritten_gym_dragon(index, ScriptReadAny(vm, env), FALSE);
    return FALSE;
}

static BOOL UnwrittenBw1_CmdDragonHead(VM *vm, void *env)
{
    u16 index = ScriptReadAny(vm, env);
    unwritten_gym_dragon(index, ScriptReadAny(vm, env), TRUE);
    return FALSE;
}

static BOOL UnwrittenBw1_CmdCasteliaRead8Vars(VM *vm, void *env)
{
    for (int i = 0; i < 8; i++) {
        u16 *out = ScriptReadVar(vm, (FieldScriptEnv *)env);
        if (out != NULL) {
            *out = (unwritten_gym_plates() >> i) & 1u;
        }
    }
    return FALSE;
}

static BOOL UnwrittenBw1_CmdMysteryGiftCheck(VM *vm, void *env)
{
    FieldScriptEnv *fenv = (FieldScriptEnv *)env;
    u16 cardId = ScriptReadAny(vm, fenv);
    u16 *out = ScriptReadVar(vm, fenv);
    if (out != NULL) {
        /* BW1 Liberty Pier ferryman (a/0/5/7[72] @ 0x181) checks cardId==1 (Liberty Pass Wonder Card). */
        *out = (cardId == 1u && unwritten_save_is_bw1_liberty_pass_claimed()) ? 1u : 0u;
    }
    return FALSE;
}

/*
 * BW1 0x01F0 (BroadcastGameBeacon) takes 2 arguments (command, value), whereas BW2 0x01DD added a
 * 3rd argument (extra). Forwarding 0x01F0 straight to BW2 0x01DD consumes 2 bytes of the following
 * opcode in every BW1 HM script (Cut, Strength, Surf, Waterfall, Dive) — skipping ActorDelete on
 * Cut trees and desynchronizing the VM stream.
 */
static BOOL UnwrittenBw1_CmdBroadcastGameBeacon(VM *vm, void *env)
{
    FieldScriptEnv *fenv = (FieldScriptEnv *)env;
    u16 command = ScriptReadAny(vm, fenv);
    u16 value = ScriptReadAny(vm, fenv);

    switch (command) {
    case 0u:
        GameBeacon_BroadcastFoundItem(value);
        break;
    case 1u:
        GameBeacon_BroadcastFieldMove(value);
        break;
    case 2u:
        GameBeacon_BroadcastUnionRoomReception();
        break;
    case 3u:
        GameBeacon_BroadcastBattleInstituteChallenge();
        break;
    case 4u:
        GameBeacon_BroadcastBattleInstituteRank(value);
        break;
    case 5u:
        GameBeacon_BroadcastPokemonTransfer();
        break;
    case 6u:
        GameBeacon_BroadcastBattleSubwayChallenge();
        break;
    case 7u:
        GameBeacon_BroadcastBattleSubwayWinStreak(value);
        break;
    case 8u:
        GameBeacon_BroadcastBattleSubwayTrophy();
        break;
    default:
        break;
    }
    return FALSE;
}

static void UnwrittenBw1_FreeXTransceiverParam(void *work)
{
    GFL_HeapFree(work);
}

/*
 * BW1 0x155 takes only the call id (BW2's adds a palette swap); the calls live after BW2's own scripts.
 * BW1 scripts wrap it in FieldClose/FieldOpen and its handler runs the proc directly, so with the field
 * already closed the call must not close it again (GSYS_GetField() is NULL there).
 */
static BOOL UnwrittenBw1_CmdCallXTransceiver(VM *vm, void *env)
{
    FieldScriptEnv *fenv = (FieldScriptEnv *)env;
    GameSystem *gsys = FieldScriptEnv_GetGameSystem(fenv);
    u16 call = ScriptReadAny(vm, fenv);
    LocalXtransceiverParam *param;

    if (call == 0u || call > UNWRITTEN_BW1_XTRANS_CALL_COUNT) {
        NitroPort_Log("[unwritten] BW1 Xtransceiver call %u out of range", (unsigned)call);
        return FALSE;
    }
    param = GFL_HeapAllocate(HEAPID_GAME_EVENT, sizeof(LocalXtransceiverParam), TRUE, "unwritten_bw1_scrcmd.c", __LINE__);
    param->mode = LOCAL_XTRANSCEIVER_MODE_SCRIPT;
    param->swapPalette = 0u;
    param->scriptId = (u16)(UNWRITTEN_BW1_XTRANS_SCRIPT_BASE + call);
    param->gameData = FieldScriptEnv_GetGameData(fenv);
    param->gsys = gsys;
    if (GSYS_GetField(gsys) == NULL) {
        CreateScriptCommandOverlayProcess(vm, fenv, OVERLAY_XTRANSCEIVER, &XTRANSCEIVER_PROC_FUNCTIONS, param, NULL,
                                          NULL);
        return TRUE;
    }
    ScriptWork_CallEvent(FieldScriptEnv_GetScriptWork(fenv),
                         EventFieldSubprocessCall_CreateWithCallback(gsys, GSYS_GetField(gsys), OVERLAY_XTRANSCEIVER,
                                                                     &XTRANSCEIVER_PROC_FUNCTIONS, param,
                                                                     UnwrittenBw1_FreeXTransceiverParam, param));
    return TRUE;
}

/*
 * Verified piecewise shift bands between BW1 ov010 (0x0000..0x0260) and
 * BW2 EVCMD_TABLE (audited directly against Project-Holon/aletheia & pokebw2):
 *   Band 1: 0x0000..0x0156 -> delta  0  (Core VM, Msg, Actor, Warp, Party, Camera, Proc)
 *   Band 2: 0x015B..0x01A1 -> delta -4  (ActorAnim, Net, Musical, WildBattle, CaptureDemo,
 *                                        RollerCoaster, Driftveil, Icirrus, CGear, Fld3dCi)
 *   Band 3: 0x01AD..0x01D7 -> delta -10 (Fades, FieldBattle, Roamer, FieldTrade, Elevator,
 *                                        Pokedex Enable/National, NDemo Face-Up)
 *   Band 4: 0x01E4..0x0260 -> delta -19 (MoveTutor, MoveReminder, ObjInitPos, MysteryGift,
 *                                        PassPower, Stadium, TrialHouse, Survey, SpecialPoke,
 *                                        EntreeForest, SeasonTrainer, HiddenPower, Record,
 *                                        SwapNpc, PlaceName, BGM Fade/PlayEx, RailWarp)
 */
static void map_bw1_band(u32 first, u32 last, int delta)
{
    for (u32 op = first; op <= last && op < UNWRITTEN_BW1_EVCMD_MAX; op++) {
        int bw2_op = (int)op + delta;
        if (bw2_op >= 0 && (u32)bw2_op < EVCMD_MAX && EVCMD_TABLE[bw2_op] != NULL) {
            sUnwrittenBw1CmdTable[op] = (VMCommand)EVCMD_TABLE[bw2_op];
        }
    }
}

static void unwritten_bw1_scrcmd_init(void)
{
    if (sUnwrittenBw1CmdTableInit) {
        return;
    }

    for (u32 i = 0u; i < UNWRITTEN_BW1_EVCMD_MAX; i++) {
        sUnwrittenBw1CmdTable[i] = UnwrittenBw1_CmdStub0;
    }

    /* Apply the 4 verified BW1 -> BW2 shift bands (incl. Royal Unova 0x01AB..0x01AC & Unity Tower 0x01D8..0x01DA). */
    map_bw1_band(0x0000u, 0x0156u,   0);
    map_bw1_band(0x015Bu, 0x01A1u,  -4);
    map_bw1_band(0x01ABu, 0x01DAu, -10);
    map_bw1_band(0x01E4u, 0x0260u, -19);

    /* Suppress BW1 vanilla Roaming Tornadus spawn (BW1 0x01BC -> BW2 0x01B2 SpawnMovePokemonIfInactive)
     * so Act I Route 7 Tornadus Shrine (bit 27, 0x0B1B) is the single zero-duplicate Tornadus. */
    sUnwrittenBw1CmdTable[0x01BCu] = UnwrittenBw1_CmdStubU16;

    /* Honor Unwritten's Act I Liberty Pass Wonder Card check (BW1 0x0229) at Castelia Liberty Pier. */
    sUnwrittenBw1CmdTable[0x0229u] = UnwrittenBw1_CmdMysteryGiftCheck;

    /* Audited BW1-only gap opcodes (exact arg byte widths disassembled from BW1 ov010/ov021). */
    sUnwrittenBw1CmdTable[0x0157u] = UnwrittenBw1_CmdStubU16x8;         /* 8 args (16 bytes) */
    sUnwrittenBw1CmdTable[0x0158u] = UnwrittenBw1_CmdStubAnyVarZeroOut; /* any, var (4 bytes) */
    sUnwrittenBw1CmdTable[0x0159u] = UnwrittenBw1_CmdStub0;             /* 0 args */
    sUnwrittenBw1CmdTable[0x015Au] = UnwrittenBw1_CmdStub0;             /* 0 args */
    sUnwrittenBw1CmdTable[0x01A2u] = UnwrittenBw1_CmdStubU16;           /* 1 u16 (2 bytes) */
    sUnwrittenBw1CmdTable[0x01A3u] = UnwrittenBw1_CmdStubU16;           /* 1 u16 (2 bytes) */
    sUnwrittenBw1CmdTable[0x01A4u] = UnwrittenBw1_CmdStubU16;           /* 1 u16 (2 bytes) */
    sUnwrittenBw1CmdTable[0x01A5u] = UnwrittenBw1_CmdStub0;             /* 0 args */
    sUnwrittenBw1CmdTable[0x01A6u] = UnwrittenBw1_CmdStubU16x2;         /* 2 u16 (4 bytes) */
    sUnwrittenBw1CmdTable[0x01A7u] = UnwrittenBw1_CmdStubU16;           /* 1 u16 (2 bytes) */
    sUnwrittenBw1CmdTable[0x01A8u] = UnwrittenBw1_CmdStubU16;           /* 1 any (2 bytes) */
    sUnwrittenBw1CmdTable[0x01A9u] = UnwrittenBw1_CmdStubU16x2;         /* 2 any (4 bytes) */
    sUnwrittenBw1CmdTable[0x01AAu] = UnwrittenBw1_CmdStubU16;           /* 1 any (2 bytes) */
    sUnwrittenBw1CmdTable[0x01DBu] = UnwrittenBw1_CmdStub0;             /* 0 args */
    sUnwrittenBw1CmdTable[0x01DCu] = UnwrittenBw1_CmdStubU16;           /* 1 any (2 bytes) */
    sUnwrittenBw1CmdTable[0x01DDu] = UnwrittenBw1_CmdStubVarAnyZeroOut; /* var, any (4 bytes) */
    sUnwrittenBw1CmdTable[0x01DEu] = UnwrittenBw1_CmdStubAnyVar2ZeroOut;/* any, var, var (6 bytes) */
    sUnwrittenBw1CmdTable[0x01DFu] = UnwrittenBw1_CmdStub0;             /* 0 args */
    sUnwrittenBw1CmdTable[0x01E0u] = UnwrittenBw1_CmdStubU16ZeroOut;    /* 1 var (2 bytes) */
    sUnwrittenBw1CmdTable[0x01E1u] = UnwrittenBw1_CmdStub0;             /* 0 args */
    sUnwrittenBw1CmdTable[0x01E2u] = UnwrittenBw1_CmdStubU16x3;         /* 3 u16 (6 bytes) */
    sUnwrittenBw1CmdTable[0x01E3u] = UnwrittenBw1_CmdStub0;             /* 0 args */
    /* N's Castle farewell effect. Black 2 dropped 0x255..0x257 and reused 0x258's slot. */
    sUnwrittenBw1CmdTable[0x0255u] = UnwrittenBw1_CmdStubU16x6;         /* 6 any (12 bytes) */
    sUnwrittenBw1CmdTable[0x0256u] = UnwrittenBw1_CmdStubU16x3;         /* 3 any (6 bytes) */
    sUnwrittenBw1CmdTable[0x0257u] = UnwrittenBw1_CmdStub0;             /* 0 args */
    sUnwrittenBw1CmdTable[0x0258u] = UnwrittenBw1_CmdStub0;             /* 0 args */

    /* Isolated BW1-only deltas inside Band 1 (exact verified arg counts).
     * Note: BW1 0x00C8 (ov021 @ 0x021C46A4) is ScriptCommand_FieldMove_CallDiving (1 arg), identical to BW2. */
    sUnwrittenBw1CmdTable[0x0155u] = UnwrittenBw1_CmdCallXTransceiver; /* BW1 CallXTransceiver (1 any) */
    sUnwrittenBw1CmdTable[0x00E9u] = UnwrittenBw1_CmdStubU16ZeroOut; /* BW1 GetPlayerLocationValue (1 var) */
    sUnwrittenBw1CmdTable[0x0133u] = UnwrittenBw1_CmdStubU16;        /* BW1 C03CENTER_TurnCameraToQuarter (1 u16) */
    sUnwrittenBw1CmdTable[0x0135u] = UnwrittenBw1_CmdStubU16;        /* BW1 StartSubProcOv057 (1 u16) */
    sUnwrittenBw1CmdTable[0x01F0u] = UnwrittenBw1_CmdBroadcastGameBeacon; /* BW1 BroadcastGameBeacon (2 args, not BW2's 3) */

    /* BW1-only Gym gimmick opcodes in Band 2 (paired with unwritten_bw1_gyms.c native handlers). */
    sUnwrittenBw1CmdTable[0x0182u] = UnwrittenBw1_CmdBook;
    sUnwrittenBw1CmdTable[0x0183u] = UnwrittenBw1_CmdGymSwitchSfx;     /* FlagAnime SetFlag (1 u16) */
    sUnwrittenBw1CmdTable[0x0184u] = UnwrittenBw1_CmdStubU16ZeroOut;   /* FlagAnime GetFlag (1 var) */
    sUnwrittenBw1CmdTable[0x0185u] = UnwrittenBw1_CmdBook;
    sUnwrittenBw1CmdTable[0x0186u] = UnwrittenBw1_CmdStriatonRestore;
    sUnwrittenBw1CmdTable[0x0187u] = UnwrittenBw1_CmdStriatonPress;
    sUnwrittenBw1CmdTable[0x0188u] = UnwrittenBw1_CmdStriatonOpen;
    sUnwrittenBw1CmdTable[0x0189u] = UnwrittenBw1_CmdStriatonRelease;
    /* BW1 uses six single-argument lifts. BW2 expects a second operand. */
    sUnwrittenBw1CmdTable[0x018Au] = UnwrittenBw1_CmdPrepareFreight;
    sUnwrittenBw1CmdTable[0x018Bu] = UnwrittenBw1_CmdLobbyLift;
    sUnwrittenBw1CmdTable[0x0190u] = UnwrittenBw1_CmdLift;
    sUnwrittenBw1CmdTable[0x0191u] = UnwrittenBw1_CmdFreight;
    sUnwrittenBw1CmdTable[0x018Cu] = UnwrittenBw1_CmdPlate;
    sUnwrittenBw1CmdTable[0x018Du] = UnwrittenBw1_CmdGymSwitchSfx;     /* Castelia PlateDoors StartPlate (1 u16) */
    sUnwrittenBw1CmdTable[0x018Eu] = UnwrittenBw1_CmdCasteliaTrap;
    sUnwrittenBw1CmdTable[0x018Fu] = UnwrittenBw1_CmdCasteliaRead8Vars;/* Castelia Ov037ReadEightVars (8 vars) */
    sUnwrittenBw1CmdTable[0x0196u] = UnwrittenBw1_CmdRestoreDragons;
    sUnwrittenBw1CmdTable[0x0197u] = UnwrittenBw1_CmdDragonWing;
    sUnwrittenBw1CmdTable[0x0198u] = UnwrittenBw1_CmdDragonJump;
    sUnwrittenBw1CmdTable[0x0199u] = UnwrittenBw1_CmdFinishDragon;
    sUnwrittenBw1CmdTable[0x019Au] = UnwrittenBw1_CmdDragonHead;

    sUnwrittenBw1CmdTableInit = true;
}

/* Black 2 global scripts the native code starts on its own (BW1 never calls these ids). */
#define UNWRITTEN_BB2_SCRIPT_AUTO_FLASH     10016u
#define UNWRITTEN_BB2_SCRIPT_QUICK_MENU     10091u
#define UNWRITTEN_BB2_SCRIPT_REPEL_ANOTHER  10144u
#define UNWRITTEN_BB2_SCRIPT_DEXNAV_FLED    10201u
#define UNWRITTEN_BB2_SCRIPT_DEXNAV_NO_ROOM 10202u
#define UNWRITTEN_BB2_SCRIPT_PASS_POWER     10435u
#define UNWRITTEN_BB2_SCRIPT_PASS_POWER_END 10436u
#define UNWRITTEN_BB2_SCRIPT_FOLLOWER_TALK  10851u
/* BW1 runs its own 10435/10436 only for the survey NPC in this Nacrene City zone. */
#define UNWRITTEN_BW1_SURVEY_ZONE (UNWRITTEN_BW1_ZONE_BASE + 21u)

BOOL unwritten_bw1_runs_script(u32 zoneId, u16 scriptId)
{
    if (!UNWRITTEN_IS_BW1_ZONE(zoneId) && !unwritten_is_bw1_era()) {
        return FALSE;
    }
    switch (scriptId) {
    case UNWRITTEN_BB2_SCRIPT_AUTO_FLASH:
    case UNWRITTEN_BB2_SCRIPT_QUICK_MENU:
    case UNWRITTEN_BB2_SCRIPT_REPEL_ANOTHER:
    case UNWRITTEN_BB2_SCRIPT_DEXNAV_FLED:
    case UNWRITTEN_BB2_SCRIPT_DEXNAV_NO_ROOM:
    case UNWRITTEN_BB2_SCRIPT_FOLLOWER_TALK:
        return FALSE;
    case UNWRITTEN_BB2_SCRIPT_PASS_POWER:
    case UNWRITTEN_BB2_SCRIPT_PASS_POWER_END:
        return zoneId == UNWRITTEN_BW1_SURVEY_ZONE;
    default:
        return TRUE;
    }
}

const VMCommand *unwritten_bw1_get_command_table(void)
{
    unwritten_bw1_scrcmd_init();
    return sUnwrittenBw1CmdTable;
}

/* Engine-started scripts Black 2 renumbered: BW1's TV is 10520 (ov021's special tile table) and its
 * trainer clash is the trainer file's last entry. */
#define UNWRITTEN_BB2_SCRIPT_TV            10530u
#define UNWRITTEN_BW1_SCRIPT_TV            10520u
#define UNWRITTEN_BB2_SCRIPT_TRAINER_CLASH 3816u
#define UNWRITTEN_BW1_SCRIPT_TRAINER_CLASH (3000u + UNWRITTEN_BW1_TRAINER_COUNT)

u32 unwritten_bw1_resolve_scrid(u32 zoneId, u16 scriptId, u16 *fileId,
                           u16 *messageArcId, u16 *messageFileNumber)
{
    if (scriptId == UNWRITTEN_BB2_SCRIPT_TV) {
        scriptId = UNWRITTEN_BW1_SCRIPT_TV;
    } else if (scriptId == UNWRITTEN_BB2_SCRIPT_TRAINER_CLASH) {
        scriptId = UNWRITTEN_BW1_SCRIPT_TRAINER_CLASH;
    }
    for (u32 i = 0u; i < (u32)(sizeof(kBw1GlobalScripts) / sizeof(kBw1GlobalScripts[0])); i++) {
        if (scriptId >= kBw1GlobalScripts[i].start && scriptId <= kBw1GlobalScripts[i].end) {
            *fileId = kBw1GlobalScripts[i].fileId;
            *messageArcId = kBw1GlobalScripts[i].messageArcId;
            *messageFileNumber = kBw1GlobalScripts[i].messageFileNumber;
            return unwritten_bw1_global_entry(kBw1GlobalScripts[i].start, scriptId);
        }
    }
    if (scriptId >= 1u) {
        *fileId = ZoneData_GetScriptDataID(zoneId);
        *messageArcId = ARCID_SCRIPT_MESSAGE;
        *messageFileNumber = ZoneData_GetTextDataID(zoneId);
        return (u32)(scriptId - 1u);
    }
    /* Fallback to BW1 global common script (file 854 + base) */
    *fileId = (u16)(UNWRITTEN_BW1_SCRIPT_FILE_BASE + 854u);
    *messageArcId = ARCID_SCRIPT_MESSAGE;
    *messageFileNumber = (u16)(UNWRITTEN_BW1_TEXT_BANK_BASE + 158u);
    return 0u;
}
