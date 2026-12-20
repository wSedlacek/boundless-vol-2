/*
 * Boundless Black 2 — Online Services extension bridge.
 *
 * Overrides weak OnlineExt_* hooks from src/system/online_game.c so Boundless
 * Black 2 Mystery Gift Wonder Cards, Dream Radar, GTS, Wonder Trade, and Direct
 * Trades resolve National Dex Gen 6-9 IDs (650..1025) to Boundless internal
 * species IDs (710..1085) and allow expanded items/Mega Stones (1..1178) and moves.
 */

#include <stdint.h>
#include "bb2_ext_save.h"

extern uint16_t bb2_natdex_to_internal_species(uint16_t natdex);

uint16_t OnlineExt_MaxSpecies(void)
{
    return BB2_EXT_SPECIES_LAST; /* 1085 */
}

uint16_t OnlineExt_ResolveSpecies(uint16_t species)
{
    return bb2_natdex_to_internal_species(species);
}

uint16_t OnlineExt_MaxItem(void)
{
    return 1178u;
}

uint16_t OnlineExt_MaxMove(void)
{
    return 950u;
}
