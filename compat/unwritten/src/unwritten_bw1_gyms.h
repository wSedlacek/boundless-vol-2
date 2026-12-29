#ifndef UNWRITTEN_BW1_GYMS_H
#define UNWRITTEN_BW1_GYMS_H

#include "types.h"
#include "struct_decls.h"

#ifdef __cplusplus
extern "C" {
#endif

void unwritten_gym_init(Field *field);
void unwritten_gym_end(Field *field);
BOOL unwritten_gym_blocked(Field *field, s16 x, s16 z, u16 dir);
void unwritten_striaton_restore(u16 mask);
void unwritten_striaton_open(u16 row);
void unwritten_striaton_switch(u16 button, BOOL pressed);
void unwritten_gym_books(BOOL reveal);
u16 unwritten_gym_plates(void);
void unwritten_gym_press(u16 button);
GameEvent *unwritten_gym_lift(u16 index);
GameEvent *unwritten_gym_freight(BOOL leaving);
void unwritten_gym_prepare_freight(void);
void unwritten_gym_restore_dragon(u16 index);
void unwritten_gym_jump(u16 dir);
void unwritten_gym_dragon(u16 index, u16 side, BOOL head);
void unwritten_bw1_gyms_tick(Field *field);

#ifdef __cplusplus
}
#endif

#endif /* UNWRITTEN_BW1_GYMS_H */
