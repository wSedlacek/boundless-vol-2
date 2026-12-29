#ifndef UNWRITTEN_FACTORY_H
#define UNWRITTEN_FACTORY_H

#include "types.h"
#include "struct_decls.h"
#include "unwritten_save_timeskip.h"

u16 unwritten_factory_level(GameData *game, PokemonParty *party);
u16 unwritten_factory_action(GameSystem *gsys, u16 action, bool *chained);
bool unwritten_factory_suspend(TrialHouseWork *work, UnwrittenFrontierRest *rest);
bool unwritten_factory_resume(TrialHouseWork *work, const UnwrittenFrontierRest *rest);

#endif
