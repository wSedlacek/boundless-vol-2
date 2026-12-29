#ifndef UNWRITTEN_CASTLE_H
#define UNWRITTEN_CASTLE_H

#include <stdbool.h>
#include "types.h"
#include "struct_decls.h"
#include "unwritten_save_timeskip.h"

bool unwritten_castle_suspend(TrialHouseWork *work, UnwrittenFrontierRest *rest);
bool unwritten_castle_resume(TrialHouseWork *work, const UnwrittenFrontierRest *rest);
u16 unwritten_castle_action(GameSystem *gsys, u16 action, bool *chained);
void unwritten_castle_prepare(GameData *game, PokemonParty *party, BattleSetup *setup);
bool unwritten_castle_carries_party(const BattleSetup *setup);
void unwritten_castle_finish(PokemonParty *party, BattleSetup *setup);

#endif
