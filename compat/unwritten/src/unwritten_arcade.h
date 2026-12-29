#ifndef UNWRITTEN_ARCADE_H
#define UNWRITTEN_ARCADE_H

#include "types.h"
#include "struct_decls.h"
#include "unwritten_save_timeskip.h"
#include <stdbool.h>

u16 unwritten_arcade_action(GameSystem *gsys, u16 action, bool *chained);
void unwritten_arcade_setup(GameData *game, PokemonParty *party, BattleSetup *setup);
void unwritten_arcade_field(BattleServerFlow *flow);
bool unwritten_arcade_suspend(TrialHouseWork *work, UnwrittenFrontierRest *rest);
bool unwritten_arcade_resume(TrialHouseWork *work, const UnwrittenFrontierRest *rest);

#endif
