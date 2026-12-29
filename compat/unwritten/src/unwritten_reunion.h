#ifndef UNWRITTEN_REUNION_H
#define UNWRITTEN_REUNION_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "unwritten_save_timeskip.h"

#if !defined(BB2_HOST_TEST)
#include "types.h"
#include "struct_decls.h"
#endif

#ifdef __cplusplus
extern "C" {
#endif

/*
 * Act III splits the two Trainers once more: Hilbert breaks out of the Kanto Power Plant with his own
 * party, boxes, Bag and money while Rosa's are parked in save.sav, and both sets are joined when they meet.
 *
 * Rosa's parked set lives in whichever UWPC vault slot is NOT holding Hilbert's Act I vault. A slot's first
 * 0x30000 bytes are free then (slot A's Pokédex and Bag snapshots sit above that).
 */
#define UNWRITTEN_PARK_HEADER_SIZE     64u
#define UNWRITTEN_PARK_PAYLOAD_LIMIT   0x02C000u
#define UNWRITTEN_SURPLUS_BAG_OFFSET   0x02C000u /* Items that did not fit in the joined Bag, claimed at a PC */
#define UNWRITTEN_SURPLUS_BAG_LIMIT    0x001000u

#define UNWRITTEN_REUNION_TRAYS        40u
#define UNWRITTEN_REUNION_SLOTS        30u
#define UNWRITTEN_REUNION_TRAY_BYTES   (UNWRITTEN_REUNION_SLOTS * UNWRITTEN_BOX_MON_RAW_BYTES)
#define UNWRITTEN_REUNION_NO_TRAY      0xFFu
#define UNWRITTEN_REUNION_CASH_MAX     9999999u

enum UnwrittenReunionLayout {
    UNWRITTEN_REUNION_FULL,     /* Both collections together are over 1200: nothing was moved */
    UNWRITTEN_REUNION_SEPARATE, /* Rosa's boxes as they were, then Hilbert's six, then his boxes as they were */
    UNWRITTEN_REUNION_COMPACT,  /* Rosa's boxes as they were, then all of Hilbert's without gaps */
    UNWRITTEN_REUNION_PACKED    /* Neither layout fits: both without gaps */
};

typedef struct {
    /* In: Hilbert's boxes. Out: the joined boxes. */
    uint8_t *trays[UNWRITTEN_REUNION_TRAYS];
    const uint8_t (*party)[UNWRITTEN_BOX_MON_RAW_BYTES];
    uint8_t party_count;
    const uint8_t (*parked)[UNWRITTEN_REUNION_TRAY_BYTES]; /* Rosa's 40 boxes */
    bool (*occupied)(const uint8_t *mon);
    void (*clear)(uint8_t *mon);
    /* Out: Hilbert's boxes, or UNWRITTEN_REUNION_NO_TRAY when he has none of his own */
    uint8_t hilbert_first_tray;
    uint8_t hilbert_tray_count;
} UnwrittenReunionBoxes;

uint8_t unwritten_reunion_merge_boxes(UnwrittenReunionBoxes *boxes);
/* How many of a stack fit; unique items (Key Items, TMs, Mega Stones) are kept once and never wait. */
uint16_t unwritten_reunion_stack_room(uint16_t held, uint16_t incoming, bool unique);
bool unwritten_reunion_item_is_unique(uint16_t item);
bool unwritten_reunion_item_is_dropped(uint16_t item);
uint32_t unwritten_reunion_join_cash(uint32_t rosa, uint32_t hilbert);

/* Streams a payload with a digest, and only commits the header once everything is on flash. */
typedef struct {
    const void *data;
    uint32_t size;
} UnwrittenParkPart;
bool unwritten_park_write(const UnwrittenParkPart *parts, size_t count);
bool unwritten_park_verify(uint32_t payload_size);
bool unwritten_park_read(uint32_t offset, void *dst, uint32_t size);
bool unwritten_surplus_bag_save(const void *bag, uint32_t size);
bool unwritten_surplus_bag_load(void *bag, uint32_t size);

/* A flag of the cell block's map, which its script reads when joining fails. */
#define UNWRITTEN_FLAG_JOIN_UNREADABLE 1u

#if !defined(BB2_HOST_TEST)
bool unwritten_keep_vault_mon(BoxPkm *mon);
bool unwritten_finish_collection(GameData *gd, uint8_t ending);
bool unwritten_reunion_begin_escape(GameData *gameData);
/* False, with nothing changed, when the joined boxes would not hold everyone, or when save.sav could not be
 * read or written (`unreadable`). */
bool unwritten_reunion_join(GameData *gameData, bool *unreadable);
void unwritten_reunion_open_boxes(BoxSaveAccessor *boxes, u32 needed);
/* Adds one Trainer's snapshot Bag to the live Bag; a set bit in `claimed` marks a slot already handled.
 * True once nothing is left waiting. */
bool unwritten_reunion_claim_bag(BagSave *bag, const BagSave *from, uint8_t *claimed);
void unwritten_reunion_on_pc_open(GameData *gameData);
void unwritten_reunion_archive_extras(SaveControl *save);
void unwritten_reunion_name_boxes(GameData *gameData, bool hilbert, uint32_t first_tray, uint32_t count);
#endif

#ifdef __cplusplus
}
#endif

#endif /* UNWRITTEN_REUNION_H */
