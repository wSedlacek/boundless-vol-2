#ifndef VOL3_BW1_GYMS_H
#define VOL3_BW1_GYMS_H

#include "types.h"
#include "struct_decls.h"

#ifdef __cplusplus
extern "C" {
#endif

void vol3_gym_init(Field *field);
void vol3_gym_end(Field *field);
BOOL vol3_gym_blocked(Field *field, s16 x, s16 z, u16 dir);
void vol3_striaton_restore(u16 mask);
void vol3_striaton_open(u16 row);
void vol3_striaton_switch(u16 button, BOOL pressed);
void vol3_gym_books(BOOL reveal);
u16 vol3_gym_plates(void);
void vol3_gym_press(u16 button);
GameEvent *vol3_gym_lift(u16 index);
GameEvent *vol3_gym_freight(BOOL leaving);
void vol3_gym_prepare_freight(void);
void vol3_gym_restore_dragon(u16 index);
void vol3_gym_jump(u16 dir);
void vol3_gym_dragon(u16 index, u16 side, BOOL head);
void vol3_bw1_gyms_tick(Field *field);

#ifdef __cplusplus
}
#endif

#endif /* VOL3_BW1_GYMS_H */
