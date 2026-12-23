#ifndef SPECIES_IDS_H
#define SPECIES_IDS_H

#include <stdbool.h>
#include <stdint.h>

/* Three numbers identify a Pokémon. Name every variable after the one it holds.
 *   nationalDex    National Dex number, 1..1025. For display, LiveSync and online trades.
 *   romSpecies     Species ID in the ROM and in saves: 1..649, then 710..1085 for Gen 6-9.
 *   personalIndex  Row of the personal table (a/0/1/6), one per species and form.
 * Gen 6-9 romSpecies are not in National Dex order (710 is Froakie, #656), so
 * `nationalDex + 60` is always wrong. Convert with a table. */
#define NATIONAL_DEX_LAST        1025u
#define NATIONAL_DEX_EXT_FIRST   650u
#define ROM_SPECIES_EXT_FIRST    710u
#define ROM_SPECIES_EXT_LAST     1085u
#define ROM_SPECIES_EXT_COUNT    376u

/* AL[4] halfwords for romSpecies 710..1085: nationalDex in bits 0-13, icon palette in 14-15. */
#define AL4_EXT_SPECIES_META         0x02206922u
#define EXT_SPECIES_META_DEX_MASK    0x3FFFu
#define EXT_SPECIES_META_PAL_SHIFT   14u

static inline bool rom_species_is_extended(uint16_t romSpecies)
{
    return romSpecies >= ROM_SPECIES_EXT_FIRST && romSpecies <= ROM_SPECIES_EXT_LAST;
}

/* The nth species the ROM defines, for n = 1..1025. Only for visiting every species:
 * n is not a National Dex number above 649. */
static inline uint16_t rom_species_at(uint16_t n)
{
    return n >= NATIONAL_DEX_EXT_FIRST ? (uint16_t)(n - NATIONAL_DEX_EXT_FIRST + ROM_SPECIES_EXT_FIRST) : n;
}

#endif
