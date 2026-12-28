#ifndef VOL3_CASTLE_H
#define VOL3_CASTLE_H

#include <stdbool.h>
#include "types.h"
#include "struct_decls.h"
#include "vol3_save_timeskip.h"

bool vol3_castle_suspend(TrialHouseWork *work, Vol3FrontierRest *rest);
bool vol3_castle_resume(TrialHouseWork *work, const Vol3FrontierRest *rest);
u16 vol3_castle_action(GameSystem *gsys, u16 action, bool *chained);
void vol3_castle_prepare(GameData *game, PokemonParty *party, BattleSetup *setup);
bool vol3_castle_carries_party(const BattleSetup *setup);
void vol3_castle_finish(PokemonParty *party, BattleSetup *setup);

#endif
