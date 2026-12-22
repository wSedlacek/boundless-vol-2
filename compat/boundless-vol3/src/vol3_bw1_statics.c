#include "vol3_bw1_statics.h"
#include "vol3_bw1_offsets.h"
#include "vol3_save_timeskip.h"

#include "bb2_capture_swap.h"
#include "battle/battle_result.h"
#include "constants/battle.h"
#include "constants/sound.h"
#include "field/actor/actor.h"
#include "field/event/event_battle.h"
#include "field/event/event_battle_lose.h"
#include "field/map/map.h"
#include "field/player/player.h"
#include "gfl/input/input_key.h"
#include "nitro/gx.h"
#include "nitro/mi.h"
#include "system/game/game_data.h"
#include "system/game/game_event.h"
#include "system/game/game_field_event.h"
#include "system/game/game_system.h"
#include "system/game/game_event_work.h"
#include "system/sound/sound_system.h"

typedef struct {
    u16 zoneId;
    s16 x;
    s16 z;
    s32 yFx32;
    u16 species;
    u8  level;
    u8  form;
    u16 bw1Flag;
} Vol3Bw1StaticShrine;

/* Exact parity with data/redux/vol3/statics.json (bits 8..31) & build_vol3_pak.py injected OW NPCs.
 * Every (x, z, yFx32) is ROM-verified flat walkable ground with >=2 same-height walkable neighbors. */
static const Vol3Bw1StaticShrine kBw1Shrines[] = {
    /* Main-Story Act I Shrines (Badges 4..8) */
    { 1665u,  15,  32,       0,  961u, 35u, 0u, 0x0B08u }, /* Tapu Lele  (Lostlorn Forest) */
    { 1473u,   3,  14,       0,  144u, 40u, 0u, 0x0B09u }, /* Articuno   (Cold Storage Freezer) */
    { 1477u,   8,   7,       0,  145u, 44u, 0u, 0x0B0Au }, /* Zapdos     (Chargestone Cave B2F) */
    { 1618u,  15,  22,       0,  959u, 45u, 0u, 0x0B0Bu }, /* Spectrier  (Celestial Tower 1F) */
    { 1626u,  26,  40,   98304,  647u, 46u, 0u, 0x0B0Cu }, /* Keldeo     (Moor of Icirrus, +1.5) */
    { 1635u, 435, 118,       0, 1051u, 48u, 0u, 0x0B0Du }, /* Ogerpon    (Route 10) */
    /* Postgame Act I Shrines (Cap 75, unlocked after BW1 HoF clear) */
    { 1440u,  19,   8,       0, 1012u, 68u, 0u, 0x0B0Eu }, /* Tapu Koko  (Relic Castle 1F) */
    { 1438u,  79,  77,       0, 1015u, 68u, 0u, 0x0B0Fu }, /* Ting-Lu    (Desert Resort Inner) */
    { 1435u,  76,  43,       0,  251u, 68u, 0u, 0x0B10u }, /* Celebi     (Pinwheel Forest Inner) */
    { 1605u,  18,   4,  131072, 1032u, 68u, 0u, 0x0B11u }, /* Zeraora    (Wellspring Cave B1F, +2.0) */
    { 1476u,  39,  53,       0, 1070u, 68u, 0u, 0x0B12u }, /* Regieleki  (Chargestone Cave B1F) */
    { 1483u,  18,  10,  -65536,  972u, 68u, 0u, 0x0B13u }, /* Glastrier  (Twist Mountain Lowest, -1.0) */
    { 1626u,  30,  45,       0, 1014u, 68u, 0u, 0x0B14u }, /* Wo-Chien   (Moor of Icirrus) */
    { 1488u,  14,  17,  196608, 1071u, 70u, 0u, 0x0B15u }, /* Regidrago  (Dragonspiral Tower 3F, +3.0) */
    { 1622u,  16,  16,  458752,  385u, 70u, 0u, 0x0B16u }, /* Jirachi    (Celestial Tower Roof, +7.0) */
    { 1535u,  79,  50,       0,  648u, 70u, 0u, 0x0B17u }, /* Meloetta   (Village Bridge) */
    { 1632u,  12,  22,       0,  967u, 70u, 0u, 0x0B18u }, /* Diancie    (Challenger's Cave 1F) */
    { 1633u,  11,  24,       0,  971u, 70u, 0u, 0x0B19u }, /* Marshadow  (Challenger's Cave B1F) */
    { 1519u,   5,   5,       0,  649u, 70u, 0u, 0x0B1Au }, /* Genesect   (P2 Laboratory) */
    { 1617u, 117, 250,       0,  641u, 70u, 0u, 0x0B1Bu }, /* Tornadus   (Route 7) */
    { 1625u, 238, 178,       0,  642u, 70u, 0u, 0x0B1Cu }, /* Thundurus  (Route 8) */
    { 1656u,  30,  17,  327680,  969u, 70u, 0u, 0x0B1Du }, /* Tapu Bulu  (Abundant Shrine, +5.0) */
    { 1654u, 687, 364,       0, 1030u, 72u, 0u, 0x0B1Eu }, /* Enamorus   (Route 14) */
    { 1525u,  80,  75,  196608,  966u, 70u, 0u, 0x0B1Fu }, /* Tapu Fini  (Abyssal Ruins 1F, +3.0) */
};

typedef struct {
    GameSystem *gsys;
    Field *field;
    const Vol3Bw1StaticShrine *shrine;
} Vol3StaticBattleWork;

static GameEventReturnCode vol3_bw1_static_battle_cb(GameEvent *event, u32 *state, void *data)
{
    Vol3StaticBattleWork *w = (Vol3StaticBattleWork *)data;
    if (w == NULL || w->gsys == NULL || w->field == NULL || w->shrine == NULL) {
        return GAMEEVENT_DONE;
    }

    switch (*state) {
    case 0u: {
        GameEvent *battle = (GameEvent *)bb2_static_reroll_wrap_event(
            w->gsys,
            w->field,
            w->shrine->species,
            w->shrine->level,
            w->shrine->form,
            1u); /* bit 0 = BATTLE_SETUP_FLAG_LEGENDARY */
        if (battle == NULL) {
            return GAMEEVENT_DONE;
        }
        GameEvent_ChainNext(event, battle);
        *state = 1u;
        return GAMEEVENT_CONTINUE;
    }

    case 1u: {
        GameData *gd = GSYS_GetGameData(w->gsys);
        u32 result = (gd != NULL) ? GameData_GetLastBattleResult(gd) : BATTLE_RESULT_NOT_SET;
        if (IsBattleResultDefeat(result, 0)) {
            GameEvent_Replace(event, EventBattleLose_Create(w->gsys));
            return GAMEEVENT_CONTINUE;
        }
        if (result == BATTLE_RESULT_CAPTURE) {
            /* Permanently mark caught in Vol3SaveState.caught_statics (suppresses BW1 + BW2 duplicate). */
            vol3_static_on_flag_set(w->shrine->bw1Flag, true);
            if (gd != NULL) {
                EventWork *ew = GameData_GetEventWork(gd);
                if (ew != NULL) {
                    EventWork_FlagSet(ew, (u16)(VOL3_BW1_FLAG_BASE + w->shrine->bw1Flag));
                }
            }
            MMSystem *mm = Field_GetActorSystem(w->field);
            if (mm != NULL) {
                FieldActor *npc = FindActorByGPosition(
                    mm,
                    w->shrine->x,
                    w->shrine->z,
                    w->shrine->yFx32,
                    0x40000,
                    FALSE);
                if (npc != NULL) {
                    DeleteActor(npc);
                }
            }
        }
        /* Only fade back in if screen is still dimmed (static reroll YES->B already faded back in). */
        if ((reg_GX_MASTER_BRIGHT & 0x1Fu) != 0u) {
            GameEvent_ChainNext(
                event,
                CallFieldMapEntranceInTransition(w->gsys, w->field, FIELD_TRANSITION_FADE_BLACK, 0, 1, 0, 0));
            *state = 2u;
            return GAMEEVENT_CONTINUE;
        }
        return GAMEEVENT_DONE;
    }

    default:
        return GAMEEVENT_DONE;
    }
}

void vol3_bw1_statics_tick(Field *field)
{
    if (field == NULL || !vol3_is_bw1_era()) {
        return;
    }
    if ((GCTX_HIDGetPressedKeys() & PAD_BUTTON_A) == 0u) {
        return;
    }
    extern GameSystem *GSYS_GetActive(void);
    GameSystem *gsys = GSYS_GetActive();
    if (gsys == NULL || GSYS_CheckNowEvent(gsys) != FALSE) {
        return;
    }
    FieldPlayer *player = Field_GetPlayer(field);
    FieldActor *actor = (player != NULL) ? FieldPlayer_GetActor(player) : NULL;
    if (actor == NULL || FieldPlayer_CheckMoveBusy(player)) {
        return;
    }

    u16 zoneId = Field_GetPlayerStateZoneID(field);
    GridPosition pos;
    FieldActor_GetGPosition(actor, &pos);
    u16 dir = GetActorFaceDirection(actor);
    s16 fx = pos.x;
    s16 fz = pos.z;
    if (dir == 0u) {        /* DIR_UP */
        fz = (s16)(fz - 1);
    } else if (dir == 1u) { /* DIR_DOWN */
        fz = (s16)(fz + 1);
    } else if (dir == 2u) { /* DIR_LEFT */
        fx = (s16)(fx - 1);
    } else if (dir == 3u) { /* DIR_RIGHT */
        fx = (s16)(fx + 1);
    }

    for (u32 i = 0u; i < (u32)(sizeof(kBw1Shrines) / sizeof(kBw1Shrines[0])); i++) {
        const Vol3Bw1StaticShrine *s = &kBw1Shrines[i];
        if (s->zoneId != zoneId || s->x != fx || s->z != fz) {
            continue;
        }
        if (vol3_static_is_flag_suppressed(s->bw1Flag, true)) {
            continue;
        }
        GFL_SoundSEPlay(SEQ_SE_DECIDE1);
        GameEvent *ev = GameEvent_Create(gsys, NULL, vol3_bw1_static_battle_cb, sizeof(Vol3StaticBattleWork));
        if (ev != NULL) {
            Vol3StaticBattleWork *w = (Vol3StaticBattleWork *)GameEvent_GetData(ev);
            MI_CpuFill8(w, 0, sizeof(Vol3StaticBattleWork));
            w->gsys = gsys;
            w->field = field;
            w->shrine = s;
            GSYS_SetNowEvent(gsys, ev);
        }
        return;
    }
}
