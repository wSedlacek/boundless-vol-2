#ifndef BB2_SPECIES_IDS_H
#define BB2_SPECIES_IDS_H

#include "species_ids.h"

/* IDs outside 1..1025 / 1..1085 come back unchanged. */
uint16_t bb2_rom_species_to_national_dex(uint16_t romSpecies);
uint16_t bb2_national_dex_to_rom_species(uint16_t nationalDex);

#endif
