#ifndef UNWRITTEN_HALL_H
#define UNWRITTEN_HALL_H

#include "types.h"
#include "struct_decls.h"
#include "unwritten_save_timeskip.h"

u16 unwritten_hall_enemy_level(GameData *game, PokemonParty *party);
u16 unwritten_hall_action(GameSystem *gsys, u16 action, bool *chained);
bool unwritten_hall_suspend(TrialHouseWork *work, UnwrittenFrontierRest *rest);
bool unwritten_hall_resume(TrialHouseWork *work, const UnwrittenFrontierRest *rest);

#endif
