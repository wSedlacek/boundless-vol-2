#ifndef VOL3_BW1_GYMS_H
#define VOL3_BW1_GYMS_H

#include "struct_decls.h"

#ifdef __cplusplus
extern "C" {
#endif

/*
 * Native BW1 traversal handlers for BW1 gyms whose gimmicks were redesigned
 * in BW2 (Mistralton Cannon Gym zone 1388 & Opelucid Twin-Dragon Gym zone 1401).
 * Called once per frame from Field_UpdateGimmick() when active_era == VOL3_ERA_BW1.
 */
void vol3_bw1_gyms_tick(Field *field);

#ifdef __cplusplus
}
#endif

#endif /* VOL3_BW1_GYMS_H */
