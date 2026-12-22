#ifndef BB2_FOLLOWER_H
#define BB2_FOLLOWER_H

#include "types.h"
#include "struct_decls.h"
#include "field/actor/actor.h"

#ifdef __cplusplus
extern "C" {
#endif

FieldActor *bb2_follower_get_actor(void);
BOOL bb2_follower_is_actor(const FieldActor *actor);

/* LinkRoom shared-overworld follower sync helpers */
BOOL bb2_follower_get_local_pose(s32 *outX, s32 *outY, s32 *outZ, u8 *outDir, u8 *outMoving, s32 *outJumpY);
void bb2_follower_sync_remote_actor(Field *field, FieldActor *actor, fx32 jumpY);

/* Lifecycle hooks in src/field/actor/actor.c */
void bb2_follower_on_system_free(MMSystem *system);
void bb2_follower_on_detach_field(MMSystem *system);
void bb2_follower_update(MMSystem *system);
void bb2_follower_on_delete_actor(FieldActor *actor);
void bb2_follower_on_suspend_all(MMSystem *system);
void bb2_follower_on_wakeup_all(MMSystem *system);
void bb2_follower_patch_npc_config(u16 objCode, FieldActorConfig *config);

/* Talk / Emote / Reaction hook in src/field/actor/actor_action_command.c */
BOOL bb2_follower_handle_mark_wait_excl(FieldActor *actor);

#ifdef __cplusplus
}
#endif

#endif /* BB2_FOLLOWER_H */
