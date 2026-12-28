#ifndef VOL3_HALL_H
#define VOL3_HALL_H

#include "types.h"
#include "struct_decls.h"
#include "vol3_save_timeskip.h"

u16 vol3_hall_enemy_level(GameData *game, PokemonParty *party);
u16 vol3_hall_action(GameSystem *gsys, u16 action, bool *chained);
bool vol3_hall_suspend(TrialHouseWork *work, Vol3FrontierRest *rest);
bool vol3_hall_resume(TrialHouseWork *work, const Vol3FrontierRest *rest);

#endif
