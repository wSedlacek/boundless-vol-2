#ifndef BB2_OW_ENCOUNTERS_H
#define BB2_OW_ENCOUNTERS_H

#include "types.h"
#include "struct_decls.h"
#include "field/actor/actor.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef GameEvent *(*Bb2VanillaRandomEncFn)(void *work_ctx, GameSystem *gsys, Field *field);

/* ov012: actor.c GetNPCMdlInfoForOBJCODE hook for 0xE000..0xEFFF Pokémon objCodes */
BOOL bb2_ow_enc_patch_npc_config(const MMSystem *actorSystem, u16 objCode, FieldActorConfig *config);

/* ov036: map.c FieldRoutine_MapUnload hook (cleans up actors, preserves slots) */
void bb2_ow_enc_on_map_unload(EncounterSystem *encSys);

/* ov036: map.c FieldRoutine_MapLoad hook (respawns the actors of preserved slots) */
void bb2_ow_enc_on_map_load(EncounterSystem *encSys);

/* ov036: encounter.c EventWildBattleCall_CreateRandom hook */
GameEvent *bb2_ow_enc_intercept_random_battle(GameSystem *gsys, Field *field, BattleSetup *setup,
                                              u8 callerReturns, u32 mode, u8 nIndex);

/* ov036: map_event.c FieldEventProvider_Grid_CheckForEvent hook */
GameEvent *bb2_ow_enc_check_for_event(void *work_ctx, GameSystem *gsys, Field *field,
                                      BOOL aPressed, Bb2VanillaRandomEncFn vanillaFn);

/* Tiny non-static wrappers exported by M2 patched game files */
BOOL bb2_actor_has_free_slot(MMSystem *system);
BOOL bb2_phenomenon_pos_occupied(EncounterSystem *system, s16 x, s16 y, s16 z, BOOL skipPlayer);
int bb2_decide_encounter_type_by_terrain(u32 tileType, u32 mode);
BOOL bb2_encounter_is_active_checked(EncounterSystem *system, u32 unused);

/* Overworld wild reaction bubbles (effect_emotion_bubble.c, PR #106) */
void bb2_ow_emotion_set(u32 slot, Field *field, FieldActor *actor, u32 kind);
void bb2_ow_emotion_combat_start(Field *field, FieldActor *markActor, u32 kind);

#ifdef __cplusplus
}
#endif

#endif /* BB2_OW_ENCOUNTERS_H */
