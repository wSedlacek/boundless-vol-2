#ifndef VOL3_ARCADE_H
#define VOL3_ARCADE_H

#include "types.h"
#include "struct_decls.h"
#include "vol3_save_timeskip.h"
#include <stdbool.h>

u16 vol3_arcade_action(GameSystem *gsys, u16 action, bool *chained);
void vol3_arcade_setup(GameData *game, PokemonParty *party, BattleSetup *setup);
void vol3_arcade_field(BattleServerFlow *flow);
bool vol3_arcade_suspend(TrialHouseWork *work, Vol3FrontierRest *rest);
bool vol3_arcade_resume(TrialHouseWork *work, const Vol3FrontierRest *rest);

#endif
