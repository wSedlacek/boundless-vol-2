#ifndef UNWRITTEN_BW1_HIDDEN_ITEMS_H
#define UNWRITTEN_BW1_HIDDEN_ITEMS_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "types.h"
#include "field/event/event_hidden_item.h"

/*
 * Act I's hidden items. Black 2's HIDDEN_ITEMS table only knows Black 2 zones, so in BW1 zones the
 * pickup check, the Dowsing MCHN and the daily respawn read BW1's own table, which main_3ds.c loads
 * from romfs:/unwritten_bw1_hidden_items.bin (build_unwritten_pak.py). Each record's index already names the saved
 * BW1 flag its script sets, so index + HIDDEN_ITEM_FLAG_START is the flag to read.
 */
bool unwritten_bw1_hidden_items_load(const uint8_t *buf, size_t len);
/* NULL with *count 0 until the table loads. */
const HiddenItem *unwritten_bw1_hidden_items(u16 *count);
/* Flat Sinnoh hidden item table loaded lazily from a/2/9/6[UNWRITTEN_SINNOH_HIDDEN_TABLE_FILE]. */
const HiddenItem *unwritten_sinnoh_hidden_items(u16 *count);
/* TRUE in a BW1 zone, where `scriptId` is a BW1 hidden item; *outFlag is its saved BW1 flag. */
bool unwritten_bw1_hidden_item_flag(u32 zoneId, u16 scriptId, u16 *outFlag);

#endif
