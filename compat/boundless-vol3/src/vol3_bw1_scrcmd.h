#ifndef VOL3_BW1_SCRCMD_H
#define VOL3_BW1_SCRCMD_H

#include "types.h"
#include "system/game/game_vm.h"

#ifdef __cplusplus
extern "C" {
#endif

#define VOL3_BW1_EVCMD_MAX 609u

/* Returns the initialized 609-entry BW1 FieldScript VM command table. */
const VMCommand *vol3_bw1_get_command_table(void);

/*
 * Resolves a BW1 script ID inside a relocated BW1 zone (zoneId >= VOL3_BW1_ZONE_BASE).
 * Handles both zone-local scripts (1..1999) and BW1's 46 global script ranges
 * (2000..10524), returning the script index offset within *fileId.
 */
u32 vol3_bw1_resolve_scrid(u32 zoneId, u16 scriptId, u16 *fileId,
                           u16 *messageArcId, u16 *messageFileNumber);

#ifdef __cplusplus
}
#endif

#endif /* VOL3_BW1_SCRCMD_H */
