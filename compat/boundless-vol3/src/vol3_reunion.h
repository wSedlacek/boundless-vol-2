#ifndef VOL3_REUNION_H
#define VOL3_REUNION_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "vol3_save_timeskip.h"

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
 * Rosa's parked set lives in whichever V3PC vault slot is NOT holding Hilbert's Act I vault. A slot's first
 * 0x30000 bytes are free then (slot A's Pokédex and Bag snapshots sit above that).
 */
#define VOL3_PARK_HEADER_SIZE     64u
#define VOL3_PARK_PAYLOAD_LIMIT   0x02C000u
#define VOL3_SURPLUS_BAG_OFFSET   0x02C000u /* Items that did not fit in the joined Bag, claimed at a PC */
#define VOL3_SURPLUS_BAG_LIMIT    0x001000u

#define VOL3_REUNION_TRAYS        40u
#define VOL3_REUNION_SLOTS        30u
#define VOL3_REUNION_TRAY_BYTES   (VOL3_REUNION_SLOTS * VOL3_BOX_MON_RAW_BYTES)
#define VOL3_REUNION_NO_TRAY      0xFFu
#define VOL3_REUNION_CASH_MAX     9999999u

enum Vol3ReunionLayout {
    VOL3_REUNION_FULL,     /* Both collections together are over 1200: nothing was moved */
    VOL3_REUNION_SEPARATE, /* Rosa's boxes as they were, then Hilbert's six, then his boxes as they were */
    VOL3_REUNION_COMPACT,  /* Rosa's boxes as they were, then all of Hilbert's without gaps */
    VOL3_REUNION_PACKED    /* Neither layout fits: both without gaps */
};

typedef struct {
    /* In: Hilbert's boxes. Out: the joined boxes. */
    uint8_t *trays[VOL3_REUNION_TRAYS];
    const uint8_t (*party)[VOL3_BOX_MON_RAW_BYTES];
    uint8_t party_count;
    const uint8_t (*parked)[VOL3_REUNION_TRAY_BYTES]; /* Rosa's 40 boxes */
    bool (*occupied)(const uint8_t *mon);
    void (*clear)(uint8_t *mon);
    /* Out: Hilbert's boxes, or VOL3_REUNION_NO_TRAY when he has none of his own */
    uint8_t hilbert_first_tray;
    uint8_t hilbert_tray_count;
} Vol3ReunionBoxes;

uint8_t vol3_reunion_merge_boxes(Vol3ReunionBoxes *boxes);
/* How many of a stack fit; unique items (Key Items, TMs, Mega Stones) are kept once and never wait. */
uint16_t vol3_reunion_stack_room(uint16_t held, uint16_t incoming, bool unique);
bool vol3_reunion_item_is_unique(uint16_t item);
bool vol3_reunion_item_is_dropped(uint16_t item);
uint32_t vol3_reunion_join_cash(uint32_t rosa, uint32_t hilbert);

/* Streams a payload with a digest, and only commits the header once everything is on flash. */
typedef struct {
    const void *data;
    uint32_t size;
} Vol3ParkPart;
bool vol3_park_write(const Vol3ParkPart *parts, size_t count);
bool vol3_park_verify(uint32_t payload_size);
bool vol3_park_read(uint32_t offset, void *dst, uint32_t size);
bool vol3_surplus_bag_save(const void *bag, uint32_t size);
bool vol3_surplus_bag_load(void *bag, uint32_t size);

/* A flag of the cell block's map, which its script reads when joining fails. */
#define VOL3_FLAG_JOIN_UNREADABLE 1u

#if !defined(BB2_HOST_TEST)
void vol3_tag_collection(BoxPkm *mon, uint8_t owner);
bool vol3_finish_collection(GameData *gd, uint8_t ending);
bool vol3_reunion_begin_escape(GameData *gameData);
/* False, with nothing changed, when the joined boxes would not hold everyone, or when save.sav could not be
 * read or written (`unreadable`). */
bool vol3_reunion_join(GameData *gameData, bool *unreadable);
void vol3_reunion_open_boxes(BoxSaveAccessor *boxes, u32 needed);
/* Adds one Trainer's snapshot Bag to the live Bag; a set bit in `claimed` marks a slot already handled.
 * True once nothing is left waiting. */
bool vol3_reunion_claim_bag(BagSave *bag, const BagSave *from, uint8_t *claimed);
void vol3_reunion_on_pc_open(GameData *gameData);
void vol3_reunion_archive_extras(SaveControl *save);
void vol3_reunion_name_boxes(GameData *gameData, bool hilbert, uint32_t first_tray, uint32_t count);
#endif

#ifdef __cplusplus
}
#endif

#endif /* VOL3_REUNION_H */
