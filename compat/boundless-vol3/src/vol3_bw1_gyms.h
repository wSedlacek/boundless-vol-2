#ifndef VOL3_BW1_GYMS_H
#define VOL3_BW1_GYMS_H

#include "types.h"
#include "struct_decls.h"

#ifdef __cplusplus
extern "C" {
#endif

void vol3_striaton_init(Field *field);
void vol3_striaton_end(Field *field);
BOOL vol3_striaton_blocked(Field *field, s16 x, s16 z, u16 dir);
void vol3_striaton_restore(u16 mask);
void vol3_striaton_open(u16 row);
void vol3_striaton_switch(u16 button, BOOL pressed);
void vol3_bw1_gyms_tick(Field *field);

#ifdef __cplusplus
}
#endif

#endif /* VOL3_BW1_GYMS_H */
