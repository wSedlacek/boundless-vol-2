#ifndef VOL3_BW1_HABITAT_H
#define VOL3_BW1_HABITAT_H

#include <stdbool.h>

#include "types.h"
#include "app/pokedex/pokedex_common.h"
#include "system/game/game_data.h"

/* Past Unova, Johto and Sinnoh load lists from the final encounter archive. */
bool vol3_habitat_active(void);
bool vol3_habitat_johto(void);
bool vol3_habitat_sinnoh(void);
bool vol3_habitat_sinnoh_reward(GameData *gameData);
void vol3_habitat_load_map(ArcTool *arc);
u16 vol3_habitat_map_zone(GameData *gameData, u16 zone);
int vol3_habitat_count(void);
const PokedexHabitatTableEntry *vol3_habitat_entry(int index);
int vol3_habitat_index_for_zone(u16 zone);
/* The Act I area of a town map place, given as its BW1 zone, or -1. */
int vol3_habitat_index_for_place(u16 placeZone);
int vol3_habitat_slot(int index);
void vol3_habitat_on_zone_enter(GameData *gameData, u16 zone);
/* TRUE in a BW1 zone. Act I's Nuzlocke areas are its habitat areas, with their own saved flags so an
 * Act I encounter never uses up the Act II area that shares its place name. *outFlag is 0 when the
 * zone has no wild area. */
bool vol3_bw1_nuzlocke_area_flag(u16 zone, u16 *outFlag);

#endif
