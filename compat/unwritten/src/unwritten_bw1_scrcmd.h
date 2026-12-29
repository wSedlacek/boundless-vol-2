#ifndef UNWRITTEN_BW1_SCRCMD_H
#define UNWRITTEN_BW1_SCRCMD_H

#include "types.h"
#include "system/game/game_vm.h"

#ifdef __cplusplus
extern "C" {
#endif

#define UNWRITTEN_BW1_EVCMD_MAX 609u

/* Returns the initialized 609-entry BW1 FieldScript VM command table. */
const VMCommand *unwritten_bw1_get_command_table(void);

/*
 * Whether a script runs as a BW1 script (BW1 command table and ID resolution): anything in a BW1
 * zone or the BW1 era, except Boundless's own global scripts, which stay Black 2 scripts.
 */
BOOL unwritten_bw1_runs_script(u32 zoneId, u16 scriptId);

/*
 * Resolves a BW1 script ID inside a relocated BW1 zone (zoneId >= UNWRITTEN_BW1_ZONE_BASE).
 * Handles both zone-local scripts (1..1999) and BW1's 46 global script ranges
 * (2000..10524), returning the script index offset within *fileId.
 */
u32 unwritten_bw1_resolve_scrid(u32 zoneId, u16 scriptId, u16 *fileId,
                           u16 *messageArcId, u16 *messageFileNumber);

#ifdef __cplusplus
}
#endif

#endif /* UNWRITTEN_BW1_SCRCMD_H */
