#ifndef BB2_HM_FIELD_H
#define BB2_HM_FIELD_H

#include "types.h"
#include "struct_decls.h"
#include "gfl/heap/heap.h"
#include "hm_field_policy.h"

#ifdef __cplusplus
extern "C" {
#endif

/*
 * Return the first party slot (0..PARTY_SIZE-1) that can use `move` outside of battle
 * (already knows it, or Bag owns the HM + a non-egg team member can learn it), or PARTY_SIZE.
 */
u32 bb2_hm_find_party_user(GameData *gameData, u16 move, HeapID heapId);

/* Whether Town Map may open in Fly mode (requires a party member that knows or can learn Fly with HM02). */
BOOL bb2_hm_can_fly_from_town_map(GameData *gameData, HeapID heapId);

/* Collect virtual Party Menu item IDs (HM_FIELD_PARTY_MENU_BASE + HM_EVENT_*) for untaught HMs
 * that `pkm` can use right here outside of battle, capped at `maxOut`. */
u32 bb2_hm_collect_party_menu_items(const PokemonListWork *work, PartyPkm *pkm, u32 maxOut, u16 *outMenuItems);

/* Decode a virtual Party Menu untaught HM item ID to its move ID or PARTY_LIST_RESULT_* (0 if not one). */
u16 bb2_hm_party_menu_move_id(u32 menuItem);
u32 bb2_hm_party_menu_result(u32 menuItem);

#ifdef __cplusplus
}
#endif

#endif /* BB2_HM_FIELD_H */
