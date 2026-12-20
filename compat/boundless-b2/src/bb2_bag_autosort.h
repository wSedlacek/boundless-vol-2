#ifndef BB2_BAG_AUTOSORT_H
#define BB2_BAG_AUTOSORT_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Bag Auto-Sort (100% save-compatible with bw2-boundless src/bag_autosort.c):
 *   - Master toggle persisted in Config[0] bit 14 (0 = ON default, 1 = OFF).
 *   - Per-pocket preferred sort order persisted in EventWork 0x50BF (3 bits x 5 pockets).
 *   - Name sort reads live item/TM move names from a/0/0/2[64]/[403], supporting all 1,179+ items. */
enum {
    BB2_BAG_SORT_TYPE   = 0u,
    BB2_BAG_SORT_NUMBER = 1u,
    BB2_BAG_SORT_NAME   = 2u,
    BB2_BAG_SORT_MOST   = 3u,
    BB2_BAG_SORT_FEWEST = 4u,
};

void bb2_bag_sort_pocket(void *bag_save, uint32_t pocket, uint32_t sort_type, int heap_id);
void bb2_bag_autosort_field_bag(void *bag_save, int heap_id);
void bb2_bag_autosort_battle_bag(void *bag_save, int heap_id);
void bb2_bag_save_pocket_sort_pref(uint32_t pocket, uint32_t sort_type);

#ifdef __cplusplus
}
#endif

#endif /* BB2_BAG_AUTOSORT_H */
