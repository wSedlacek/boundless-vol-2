#ifndef BB2_MINIGAMES_H
#define BB2_MINIGAMES_H

#include "types.h"
#include "struct_decls.h"
#include "gfl/task/task_proc_system.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    GameData *gameData;
    u8        mode; /* 0 = Voltorb Flip, 1 = Game Corner Slots */
    u8        pad[3];
} Bb2MinigameParam;

extern const GameProcFunctions kBb2MinigameProcFunctions;

/* Field script launcher helpers called by BB2_EvCmd_CallVoltorbFlip (0x16b) & CallSlots (0x171) */
BOOL bb2_minigame_launch_voltorb_flip(FieldScriptEnv *env);
BOOL bb2_minigame_launch_slots(FieldScriptEnv *env);

#ifdef __cplusplus
}
#endif

#endif /* BB2_MINIGAMES_H */
