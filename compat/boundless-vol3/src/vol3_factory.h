#ifndef VOL3_FACTORY_H
#define VOL3_FACTORY_H

#include "types.h"
#include "struct_decls.h"
#include "vol3_save_timeskip.h"

u16 vol3_factory_level(GameData *game, PokemonParty *party);
u16 vol3_factory_action(GameSystem *gsys, u16 action, bool *chained);
bool vol3_factory_suspend(TrialHouseWork *work, Vol3FrontierRest *rest);
bool vol3_factory_resume(TrialHouseWork *work, const Vol3FrontierRest *rest);

#endif
