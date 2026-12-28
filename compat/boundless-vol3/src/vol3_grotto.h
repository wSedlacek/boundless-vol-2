#ifndef VOL3_GROTTO_H
#define VOL3_GROTTO_H

#include "types.h"
#include "struct_decls.h"

void vol3_grotto_refill(GameData *game);
BOOL vol3_grotto_prepare(GameData *game, u16 *species, u16 *female, u16 *visibleItem);
BOOL vol3_grotto_clear(GameData *game);

#endif
