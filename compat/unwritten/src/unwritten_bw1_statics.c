#include "unwritten_bw1_statics.h"
#include "unwritten_bw1_offsets.h"
#include "unwritten_save_timeskip.h"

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
} UnwrittenBw1StaticShrine;

/* Exact parity with data/unwritten/statics.json (bit 12) & build_unwritten_pak.py injected OW NPCs.
 * Act I keeps authentic Unova legends only; Keldeo appears in Moor of Icirrus once all three
 * Swords of Justice are caught. Non-Unova / Kanto shrines are suppressed cleanly in Unwritten. */
static const UnwrittenBw1StaticShrine kBw1Shrines[] = {
    { 1626u,  26,  40,   98304,  647u, 46u, 0u, 0x0B0Cu }, /* Keldeo (Moor of Icirrus, +1.5) */
};

typedef struct {
    GameSystem *gsys;
    Field *field;
    const UnwrittenBw1StaticShrine *shrine;
} UnwrittenStaticBattleWork;

static GameEventReturnCode unwritten_bw1_static_battle_cb(GameEvent *event, u32 *state, void *data)
{
    UnwrittenStaticBattleWork *w = (UnwrittenStaticBattleWork *)data;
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
            /* Permanently mark caught in UnwrittenSaveState.caught_statics (suppresses BW1 + BW2 duplicate). */
            unwritten_static_on_flag_set(w->shrine->bw1Flag, true);
            if (gd != NULL) {
                EventWork *ew = GameData_GetEventWork(gd);
                if (ew != NULL) {
                    EventWork_FlagSet(ew, (u16)(UNWRITTEN_BW1_FLAG_BASE + w->shrine->bw1Flag));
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

void unwritten_bw1_statics_tick(Field *field)
{
    if (field == NULL || !unwritten_is_bw1_era()) {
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
        const UnwrittenBw1StaticShrine *s = &kBw1Shrines[i];
        if (s->zoneId != zoneId || s->x != fx || s->z != fz) {
            continue;
        }
        if (unwritten_static_is_flag_suppressed(s->bw1Flag, true)) {
            continue;
        }
        GFL_SoundSEPlay(SEQ_SE_DECIDE1);
        GameEvent *ev = GameEvent_Create(gsys, NULL, unwritten_bw1_static_battle_cb, sizeof(UnwrittenStaticBattleWork));
        if (ev != NULL) {
            UnwrittenStaticBattleWork *w = (UnwrittenStaticBattleWork *)GameEvent_GetData(ev);
            MI_CpuFill8(w, 0, sizeof(UnwrittenStaticBattleWork));
            w->gsys = gsys;
            w->field = field;
            w->shrine = s;
            GSYS_SetNowEvent(gsys, ev);
        }
        return;
    }
}
