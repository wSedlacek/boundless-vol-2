#ifndef UNWRITTEN_GROTTO_H
#define UNWRITTEN_GROTTO_H

#include "types.h"
#include "struct_decls.h"

void unwritten_grotto_refill(GameData *game);
BOOL unwritten_grotto_prepare(GameData *game, u16 *species, u16 *female, u16 *visibleItem);
BOOL unwritten_grotto_clear(GameData *game);

#endif
