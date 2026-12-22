/*
 * Boundless Black 2 — Online Services extension bridge.
 *
 * Overrides weak OnlineExt_* hooks from src/system/online_game.c so Boundless
 * Black 2 Mystery Gift Wonder Cards, Dream Radar, GTS, Wonder Trade, and Direct
 * Trades convert National Dex numbers to Boundless ROM species IDs and allow expanded items/Mega Stones (1..1178) and moves.
 */

#include <stdint.h>
#include "bb2_species_ids.h"

uint16_t OnlineExt_MaxSpecies(void)
{
    return ROM_SPECIES_EXT_LAST;
}

uint16_t OnlineExt_NationalDexToRomSpecies(uint16_t nationalDex)
{
    return bb2_national_dex_to_rom_species(nationalDex);
}

uint16_t OnlineExt_MaxItem(void)
{
    return 1178u;
}

uint16_t OnlineExt_MaxMove(void)
{
    return 950u;
}
