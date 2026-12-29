#include "unwritten_reunion.h"

#include "bb2_sha256.h"

#include <stdlib.h>
#include <string.h>

typedef struct {
    uint8_t  magic[4];
    uint16_t version;
    uint16_t reserved_u16;
    uint32_t payload_size;
    uint32_t reserved_u32;
    uint8_t  sha256[32];
    uint8_t  pad[16];
} UnwrittenParkHeader;

_Static_assert(sizeof(UnwrittenParkHeader) == UNWRITTEN_PARK_HEADER_SIZE, "UnwrittenParkHeader must be exactly 64 bytes");
_Static_assert(UNWRITTEN_PARK_PAYLOAD_LIMIT <= UNWRITTEN_SURPLUS_BAG_OFFSET &&
               UNWRITTEN_VAULT_SLOT_A_OFFSET + UNWRITTEN_SURPLUS_BAG_OFFSET + UNWRITTEN_SURPLUS_BAG_LIMIT <= UNWRITTEN_DEX_SLOT_ACT1_OFFSET,
               "Rosa's parked data must stay below Vault Slot A's Pokédex snapshots");

static bool unwritten_blob_verify(uint32_t base, const char magic[4], uint32_t limit, uint32_t payload_size)
{
    UnwrittenFlashReadFn rd = unwritten_save_get_flash_read();
    UnwrittenParkHeader hdr;
    if (rd == NULL || payload_size == 0u || payload_size > limit - UNWRITTEN_PARK_HEADER_SIZE ||
        !rd(base, &hdr, (uint32_t)sizeof(hdr)) || memcmp(hdr.magic, magic, 4u) != 0 || hdr.version != 1u ||
        hdr.payload_size != payload_size) {
        return false;
    }
    Bb2Sha256Ctx sha;
    uint8_t chunk[512], digest[32];
    bb2_sha256_init(&sha);
    for (uint32_t pos = 0u; pos < payload_size;) {
        uint32_t n = payload_size - pos < sizeof(chunk) ? payload_size - pos : (uint32_t)sizeof(chunk);
        if (!rd(base + UNWRITTEN_PARK_HEADER_SIZE + pos, chunk, n)) {
            return false;
        }
        bb2_sha256_update(&sha, chunk, n);
        pos += n;
    }
    bb2_sha256_final(&sha, digest);
    return memcmp(digest, hdr.sha256, sizeof(digest)) == 0;
}

static bool unwritten_blob_write(uint32_t base, const char magic[4], uint32_t limit, const UnwrittenParkPart *parts, size_t count)
{
    UnwrittenFlashWriteFn wr = unwritten_save_get_flash_write();
    uint32_t total = 0u;
    for (size_t i = 0u; i < count; ++i) {
        if (parts[i].data == NULL || parts[i].size > limit - UNWRITTEN_PARK_HEADER_SIZE - total) {
            return false;
        }
        total += parts[i].size;
    }
    UnwrittenParkHeader hdr;
    memset(&hdr, 0xFF, sizeof(hdr));
    if (wr == NULL || total == 0u || !wr(base, &hdr, (uint32_t)sizeof(hdr))) {
        return false;
    }
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    uint32_t pos = base + UNWRITTEN_PARK_HEADER_SIZE;
    for (size_t i = 0u; i < count; ++i) {
        if (!wr(pos, parts[i].data, parts[i].size)) {
            return false;
        }
        bb2_sha256_update(&sha, parts[i].data, parts[i].size);
        pos += parts[i].size;
    }
    memset(&hdr, 0, sizeof(hdr));
    memcpy(hdr.magic, magic, 4u);
    hdr.version = 1u;
    hdr.payload_size = total;
    bb2_sha256_final(&sha, hdr.sha256);
    return wr(base, &hdr, (uint32_t)sizeof(hdr)) && unwritten_blob_verify(base, magic, limit, total);
}

bool unwritten_park_write(const UnwrittenParkPart *parts, size_t count)
{
    return unwritten_blob_write(unwritten_save_park_base(), "UWPK", UNWRITTEN_PARK_PAYLOAD_LIMIT, parts, count);
}

bool unwritten_park_verify(uint32_t payload_size)
{
    return unwritten_blob_verify(unwritten_save_park_base(), "UWPK", UNWRITTEN_PARK_PAYLOAD_LIMIT, payload_size);
}

bool unwritten_park_read(uint32_t offset, void *dst, uint32_t size)
{
    UnwrittenFlashReadFn rd = unwritten_save_get_flash_read();
    const uint32_t capacity = UNWRITTEN_PARK_PAYLOAD_LIMIT - UNWRITTEN_PARK_HEADER_SIZE;
    return rd != NULL && offset <= capacity && size <= capacity - offset &&
           rd(unwritten_save_park_base() + UNWRITTEN_PARK_HEADER_SIZE + offset, dst, size);
}

bool unwritten_surplus_bag_save(const void *bag, uint32_t size)
{
    const UnwrittenParkPart part = { bag, size };
    return unwritten_blob_write(unwritten_save_park_base() + UNWRITTEN_SURPLUS_BAG_OFFSET, "V3SB", UNWRITTEN_SURPLUS_BAG_LIMIT, &part, 1u);
}

bool unwritten_surplus_bag_load(void *bag, uint32_t size)
{
    const uint32_t base = unwritten_save_park_base() + UNWRITTEN_SURPLUS_BAG_OFFSET;
    return unwritten_blob_verify(base, "V3SB", UNWRITTEN_SURPLUS_BAG_LIMIT, size) &&
           unwritten_save_get_flash_read()(base + UNWRITTEN_PARK_HEADER_SIZE, bag, size);
}

static uint8_t *slot_ptr(const UnwrittenReunionBoxes *boxes, uint32_t slot)
{
    return boxes->trays[slot / UNWRITTEN_REUNION_SLOTS] + (slot % UNWRITTEN_REUNION_SLOTS) * UNWRITTEN_BOX_MON_RAW_BYTES;
}

static void clear_slots(const UnwrittenReunionBoxes *boxes, uint32_t from, uint32_t to)
{
    for (uint32_t slot = from; slot < to; ++slot) {
        boxes->clear(slot_ptr(boxes, slot));
    }
}

uint8_t unwritten_reunion_merge_boxes(UnwrittenReunionBoxes *boxes)
{
    const uint32_t total_slots = UNWRITTEN_REUNION_TRAYS * UNWRITTEN_REUNION_SLOTS;
    uint32_t rosa_trays = 0u, rosa_count = 0u, his_trays = 0u, his_count = 0u;

    boxes->hilbert_first_tray = UNWRITTEN_REUNION_NO_TRAY;
    boxes->hilbert_tray_count = 0u;
    for (uint32_t tray = 0u; tray < UNWRITTEN_REUNION_TRAYS; ++tray) {
        for (uint32_t slot = 0u; slot < UNWRITTEN_REUNION_SLOTS; ++slot) {
            if (boxes->occupied(boxes->parked[tray] + slot * UNWRITTEN_BOX_MON_RAW_BYTES)) {
                rosa_trays = tray + 1u;
                rosa_count++;
            }
            if (boxes->occupied(boxes->trays[tray] + slot * UNWRITTEN_BOX_MON_RAW_BYTES)) {
                his_trays = tray + 1u;
                his_count++;
            }
        }
    }
    const uint32_t team_trays = boxes->party_count != 0u ? 1u : 0u;
    const uint32_t his_total = his_count + boxes->party_count;
    if (rosa_count + his_total > total_slots) {
        return UNWRITTEN_REUNION_FULL;
    }

    uint8_t layout;
    uint32_t first_slot = rosa_trays * UNWRITTEN_REUNION_SLOTS;
    uint32_t end_slot;
    if (rosa_trays + team_trays + his_trays <= UNWRITTEN_REUNION_TRAYS) {
        layout = UNWRITTEN_REUNION_SEPARATE;
        const uint32_t shift = rosa_trays + team_trays;
        for (uint32_t tray = his_trays; shift != 0u && tray-- != 0u;) {
            memcpy(boxes->trays[tray + shift], boxes->trays[tray], UNWRITTEN_REUNION_TRAY_BYTES);
        }
        end_slot = (shift + his_trays) * UNWRITTEN_REUNION_SLOTS;
        if (team_trays != 0u) {
            clear_slots(boxes, first_slot, first_slot + UNWRITTEN_REUNION_SLOTS);
        }
    } else {
        /* Close the gaps toward slot 0 first, so that moving everyone up never overwrites an unread slot. */
        uint32_t packed = 0u;
        for (uint32_t slot = 0u; slot < total_slots; ++slot) {
            if (boxes->occupied(slot_ptr(boxes, slot))) {
                if (slot != packed) {
                    memcpy(slot_ptr(boxes, packed), slot_ptr(boxes, slot), UNWRITTEN_BOX_MON_RAW_BYTES);
                }
                packed++;
            }
        }
        layout = UNWRITTEN_REUNION_COMPACT;
        if (first_slot + his_total > total_slots) {
            layout = UNWRITTEN_REUNION_PACKED;
            first_slot = total_slots - his_total;
        }
        for (uint32_t i = packed; i-- != 0u;) {
            memmove(slot_ptr(boxes, first_slot + boxes->party_count + i), slot_ptr(boxes, i), UNWRITTEN_BOX_MON_RAW_BYTES);
        }
        end_slot = first_slot + his_total;
    }
    for (uint32_t i = 0u; i < boxes->party_count; ++i) {
        memcpy(slot_ptr(boxes, first_slot + i), boxes->party[i], UNWRITTEN_BOX_MON_RAW_BYTES);
    }
    clear_slots(boxes, 0u, first_slot);
    clear_slots(boxes, end_slot, total_slots);

    uint32_t next = 0u;
    for (uint32_t tray = 0u; tray < rosa_trays; ++tray) {
        if (layout != UNWRITTEN_REUNION_PACKED) {
            memcpy(boxes->trays[tray], boxes->parked[tray], UNWRITTEN_REUNION_TRAY_BYTES);
            continue;
        }
        for (uint32_t slot = 0u; slot < UNWRITTEN_REUNION_SLOTS; ++slot) {
            const uint8_t *mon = boxes->parked[tray] + slot * UNWRITTEN_BOX_MON_RAW_BYTES;
            if (boxes->occupied(mon)) {
                memcpy(slot_ptr(boxes, next++), mon, UNWRITTEN_BOX_MON_RAW_BYTES);
            }
        }
    }
    if (layout != UNWRITTEN_REUNION_PACKED && his_total != 0u) {
        boxes->hilbert_first_tray = (uint8_t)rosa_trays;
        boxes->hilbert_tray_count = (uint8_t)((end_slot + UNWRITTEN_REUNION_SLOTS - 1u) / UNWRITTEN_REUNION_SLOTS - rosa_trays);
    }
    return layout;
}

bool unwritten_reunion_item_is_unique(uint16_t item)
{
    return (item >= 639u && item <= 743u) || item == 880u || item == 1001u; /* Mega Stones and the Key Stone */
}

bool unwritten_reunion_item_is_dropped(uint16_t item)
{
    switch (item) {
    case 420u: case 421u: case 422u: case 423u: case 424u: case 425u: /* HM01..HM06 follow Johto's Badges */
    case 616u: case 617u: /* Light Stone, Dark Stone */
    case 621u: case 626u: /* Xtransceivers */
    case 628u: case 629u: /* DNA Splicers */
        return true;
    default:
        return false;
    }
}

uint16_t unwritten_reunion_stack_room(uint16_t held, uint16_t incoming, bool unique)
{
    if (unique) {
        return (uint16_t)(held == 0u && incoming != 0u ? 1u : 0u);
    }
    if (held >= 999u) {
        return 0u;
    }
    return (uint16_t)(incoming < 999u - held ? incoming : 999u - held);
}

uint32_t unwritten_reunion_join_cash(uint32_t rosa, uint32_t hilbert)
{
    if (rosa > UNWRITTEN_REUNION_CASH_MAX) {
        rosa = UNWRITTEN_REUNION_CASH_MAX;
    }
    return hilbert > UNWRITTEN_REUNION_CASH_MAX - rosa ? UNWRITTEN_REUNION_CASH_MAX : rosa + hilbert;
}

#if !defined(BB2_HOST_TEST)

#include "bb2_ext_save.h"
#include "constants/items.h"
#include "constants/pokemon.h"
#include "constants/vars.h"
#include "constants/sound.h"
#include "gfl/heap/heap.h"
#include "gfl/text/text_string_buffer.h"
#include "pml/pml_pokemon_party.h"
#include "system/game/game_data.h"
#include "system/player/player_my_status.h"
#include "system/save_data/save_data_bag.h"
#include "system/save_data/save_data_box.h"
#include "system/save_data/save_data_pokedex.h"
#include "system/save_data/save_data_save_control.h"
#include "system/save_data/save_data_trainer_game_info.h"
#include "unwritten_campaign.h"
#include "unwritten_fracture.h"
#include "unwritten_ui_events.h"

#ifdef SDK_PORT_3DS
extern void NitroPort_Log(const char *fmt, ...);
#else
static void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
#endif

_Static_assert(sizeof(BoxTraySave) == UNWRITTEN_REUNION_TRAY_BYTES, "Box tray layout");
_Static_assert(BB2_BOX_MAX_TRAY == UNWRITTEN_REUNION_TRAYS && BOX_MAX_POSITION == UNWRITTEN_REUNION_SLOTS, "Box counts");
_Static_assert(BAG_FREE_SPACE_MAX == UNWRITTEN_BAG_SLOT_COUNT, "Bag slot count");
_Static_assert(ITEM_HM01 == 420 && ITEM_HM06 == 425 && ITEM_LIGHT_STONE == 616 && ITEM_DARK_STONE == 617 &&
               ITEM_XTRANSCEIVER_MALE == 621 && ITEM_XTRANSCEIVER_FEMALE == 626 && ITEM_DNA_SPLICERS_FUSE == 628 &&
               ITEM_DNA_SPLICERS_SEPARATE == 629, "Item IDs unwritten_reunion_item_is_dropped lists");

typedef struct {
    u32 party, boxMain, boxExtra, bag, extTms, cash, trays, size;
} ParkLayout;

#define PARK_TMS_BYTES (BB2_TMHM_POCKET_CAP * (u32)sizeof(Bb2BagItem))

static ParkLayout park_layout(void)
{
    ParkLayout at;
    at.party = 0u;
    at.boxMain = at.party + (u32)sizeof(PokemonParty);
    at.boxExtra = at.boxMain + BoxMainSave_GetBlockSize();
    at.bag = at.boxExtra + bb2_box_extra_main_get_size();
    at.extTms = at.bag + (u32)sizeof(BagSave);
    at.cash = at.extTms + PARK_TMS_BYTES;
    at.trays = at.cash + (u32)sizeof(u32);
    at.size = at.trays + UNWRITTEN_REUNION_TRAYS * UNWRITTEN_REUNION_TRAY_BYTES;
    return at;
}

static TrainerGameInfoSave *game_info(SaveControl *save)
{
    return (TrainerGameInfoSave *)SaveControl_GetBlockPtr(save, SAVE_BLOCK_TRAINER_GAME_INFO);
}

static Bb2BagItem *live_tms(BagSave *bag)
{
    Bb2BagItem *items = NULL;
    uint32_t cap = 0u;
    return bb2_bag_get_tmhm_virtual_pocket(bag, &items, &cap) && cap == BB2_TMHM_POCKET_CAP ? items : NULL;
}

static bool mon_occupied(const uint8_t *mon)
{
    BoxPkm copy;
    memcpy(&copy, mon, sizeof(copy));
    return PML_PkmGetParam(&copy, PKM_PARAM_SPECIES, NULL) != 0u;
}

static void mon_clear(uint8_t *mon)
{
    PML_PkmInit((BoxPkm *)mon);
}


void unwritten_reunion_open_boxes(BoxSaveAccessor *boxes, u32 needed)
{
    while (BoxSaveAccessor_GetAvailableBoxCount(boxes) < needed) {
        u8 before = BoxSaveAccessor_GetAvailableBoxCount(boxes);
        if (BoxSaveAccessor_UnlockMoreBoxes(boxes) == before) {
            return;
        }
    }
}

void unwritten_reunion_name_boxes(GameData *gameData, bool hilbert, uint32_t first_tray, uint32_t count)
{
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(gameData);
    StringBuf *name = GFL_StringBufCreate(BOX_NAME_LENGTH, HEAPID_USER);
    u16 owner[8];
    if (boxes == NULL || name == NULL) {
        return;
    }
    unwritten_campaign_get_protagonist_name_u16(hilbert, owner);
    for (u32 i = 0u; i < count && first_tray + i < BB2_BOX_MAX_TRAY; ++i) {
        u32 number = i + 1u;
        GFL_StringBufClear(name);
        for (u32 c = 0u; c < 7u && owner[c] != 0u && owner[c] != 0xFFFFu; ++c) {
            GFL_StringBufAppend(name, owner[c]);
        }
        GFL_StringBufAppend(name, (u16)' ');
        if (number >= 10u) {
            GFL_StringBufAppend(name, (u16)('0' + number / 10u));
        }
        GFL_StringBufAppend(name, (u16)('0' + number % 10u));
        getBoxNameFromStringBuffer(boxes, first_tray + i, name);
    }
    GFL_StringBufFree(name);
}

/* Called while Act I's save is still live, before Rosa's replaces it. */
void unwritten_reunion_archive_extras(SaveControl *save)
{
    unwritten_save_reset_reunion();
    UnwrittenReunionState *st = unwritten_save_reunion();
    TrainerGameInfoSave *info = game_info(save);
    BagSave *bag = (BagSave *)SaveControl_GetBlockPtr(save, SAVE_BLOCK_BAG);
    st->act1_cash = info != NULL ? getCash(info) : 0u;
    Bb2BagItem *tms = bag != NULL ? live_tms(bag) : NULL;
    for (u32 i = 0u; tms != NULL && i < BB2_TMHM_POCKET_CAP; ++i) {
        if (tms[i].id >= 0x400u && tms[i].id < 0x500u && tms[i].count != 0u) {
            u32 bit = tms[i].id - 0x400u;
            st->act1_ext_tms[bit >> 3] |= (u8)(1u << (bit & 7u));
        }
    }
}

static void add_act1_ext_tms(BagSave *bag)
{
    const UnwrittenReunionState *st = unwritten_save_reunion();
    for (u16 bit = 0u; bit < 256u; ++bit) {
        u16 item = (u16)(0x400u + bit);
        if ((st->act1_ext_tms[bit >> 3] >> (bit & 7u) & 1u) != 0u && !bb2_extra_tmhm_is_hm(item) &&
            BagSave_GetExistingItemCount(bag, item) == 0u) {
            (void)BagSave_AddItem(bag, item, 1u, HEAPID_USER);
        }
    }
}

static const BagItem *bag_slot(const BagSave *bag, u32 slot, bool *single)
{
    *single = false;
    if (slot < BAG_ITEMS_MAX) return &bag->items[slot];
    slot -= BAG_ITEMS_MAX;
    if (slot < BAG_MEDICINE_MAX) return &bag->medicine[slot];
    slot -= BAG_MEDICINE_MAX;
    if (slot < BAG_BERRIES_MAX) return &bag->berries[slot];
    slot -= BAG_BERRIES_MAX;
    *single = true;
    if (slot < BAG_KEY_ITEMS_MAX) return &bag->keyItems[slot];
    return &bag->tmsHms[slot - BAG_KEY_ITEMS_MAX];
}

/* `surplus` keeps the part of a stack that did not fit; without it a stack moves whole or waits. */
static bool claim_bag(BagSave *bag, const BagSave *from, uint8_t *claimed, BagSave *surplus)
{
    bool done = true;
    for (u32 slot = 0u; slot < UNWRITTEN_BAG_SLOT_COUNT; ++slot) {
        bool single;
        const BagItem *src = bag_slot(from, slot, &single);
        if ((claimed[slot >> 3] >> (slot & 7u) & 1u) != 0u) {
            continue;
        }
        u16 left = src->item != 0u ? src->count : 0u;
        if (left != 0u && !unwritten_reunion_item_is_dropped(src->item)) {
            bool unique = single || unwritten_reunion_item_is_unique(src->item);
            u16 held = BagSave_GetExistingItemCount(bag, src->item);
            u16 room = unwritten_reunion_stack_room(held, left, unique);
            if (unique && held != 0u) {
                left = 0u;
            } else if (room != 0u && (unique || room == left || surplus != NULL) &&
                       BagSave_AddItem(bag, src->item, room, HEAPID_USER)) {
                left = unique ? 0u : (u16)(left - room);
            }
        } else {
            left = 0u;
        }
        if (surplus != NULL) {
            ((BagItem *)bag_slot(surplus, slot, &single))->count = left;
        }
        if (left == 0u) {
            claimed[slot >> 3] |= (uint8_t)(1u << (slot & 7u));
        } else {
            done = false;
        }
    }
    return done;
}

bool unwritten_reunion_claim_bag(BagSave *bag, const BagSave *from, uint8_t *claimed)
{
    return claim_bag(bag, from, claimed, NULL);
}

void unwritten_reunion_on_pc_open(GameData *gameData)
{
    if (gameData == NULL || unwritten_escape_active() || (!unwritten_partner_unlocked() && !unwritten_save_is_true_ending())) {
        return;
    }
    UnwrittenReunionState *st = unwritten_save_reunion();
    BagSave *bag = GameData_GetBag(gameData);
    if (st->surplus_pending == 0u || bag == NULL) {
        return;
    }
    BagSave *from = GFL_HeapAllocate(HEAPID_GAME_EVENT, sizeof(BagSave), FALSE, "unwritten_reunion.c", __LINE__);
    if (from == NULL) {
        return;
    }
    if (unwritten_surplus_bag_load(from, (uint32_t)sizeof(*from)) && claim_bag(bag, from, st->bag_claimed, NULL)) {
        st->surplus_pending = 0u;
    }
    GFL_HeapFree(from);
}

typedef struct {
    u16 species;
    u8 level;
    u8 abilitySlot;
    u16 item;
    u16 metPlace;
    u8 metLevel;
    u8 nature;
    u16 moves[4];
} JohtoMon;

/* Hilbert's three years in Johto: every line is one Unwritten's Johto encounters give, met where it lives. */
static const JohtoMon kHilbertJohtoTeam[6] = {
    { 181u, 60u, 1u, 242u, 274u, 20u, 15u, { 85u, 406u, 408u, 411u } },  /* Ampharos: Mareep, Route 39 */
    { 609u, 59u, 0u, 249u, 293u, 24u, 10u, { 247u, 53u, 412u, 261u } },  /* Chandelure: Litwick, Burned Tower */
    { 924u, 58u, 1u, 158u, 280u, 41u, 15u, { 888u, 304u, 417u, 94u } },  /* Farigiraf: Girafarig, Route 43 */
    { 448u, 59u, 0u, 270u, 311u, 44u, 11u, { 396u, 370u, 245u, 309u } }, /* Lucario, Mt. Mortar */
    { 473u, 59u, 0u, 246u, 320u, 50u, 3u, { 89u, 556u, 420u, 157u } },  /* Mamoswine: Swinub, Ice Path */
    { 149u, 60u, 0u, 157u, 309u, 54u, 3u, { 337u, 245u, 7u, 355u } },   /* Dragonite: Dratini, Dragon's Den */
};

static void give_johto_team(GameData *gameData, PokemonParty *party)
{
    PokemonParty_Init(party);
    for (u32 i = 0u; i < 6u; ++i) {
        const JohtoMon *src = &kHilbertJohtoTeam[i];
        BoxPkmCreateParams params;
        memset(&params, 0, sizeof(params));
        params.heapId = HEAPID_GAME_EVENT;
        params.species = src->species;
        params.level = src->level;
        params.item = src->item;
        params.ability = src->abilitySlot;
        params.sex = 2; /* Any */
        params.param1C = 2;
        params.ball = ITEM_ULTRA_BALL;
        PartyPkm *mon = GameData_MakeBoxPkm(gameData, &params);
        if (mon == NULL) {
            continue;
        }
        for (u8 move = 0u; move < 4u; ++move) {
            PokemonParty_SetMove(mon, src->moves[move], move);
        }
        PokemonParty_SetParam(mon, PKM_PARAM_MET_LOCATION, src->metPlace);
        PokemonParty_SetParam(mon, PKM_PARAM_MET_LEVEL, src->metLevel);
        PokemonParty_SetParam(mon, PKM_PARAM_HAPPINESS, 220u);
        PokemonParty_SetParam(mon, PKM_PARAM_NATURE, src->nature);
        for (u32 iv = PKM_PARAM_IV_HP; iv <= PKM_PARAM_IV_SP_DEFENSE; ++iv) {
            PokemonParty_SetParam(mon, (PkmField)iv, 27u);
        }
        PokemonParty_RecalcStats(mon);
        PokemonParty_Recover(mon);
        (void)PokemonParty_AddPkm(party, mon);
        GFL_HeapFree(mon);
    }
}

bool unwritten_reunion_begin_escape(GameData *gameData)
{
    SaveControl *save = gameData != NULL ? GameData_GetSaveControl(gameData) : NULL;
    BoxSaveAccessor *boxes = save != NULL ? GameData_GetBoxSaveAccessor(gameData) : NULL;
    PokemonParty *party = gameData != NULL ? GameData_GetParty(gameData) : NULL;
    BagSave *bag = gameData != NULL ? GameData_GetBag(gameData) : NULL;
    TrainerGameInfoSave *info = save != NULL ? game_info(save) : NULL;
    if (boxes == NULL || party == NULL || bag == NULL || info == NULL || unwritten_is_bw1_era() ||
        unwritten_save_get_campaign_stage() != UNWRITTEN_STAGE_ACT3_JOHTO) {
        return false;
    }
    UnwrittenReunionState *st = unwritten_save_reunion();
    Bb2BagItem *tms = live_tms(bag);
    UnwrittenFlashReadFn rd = unwritten_save_get_flash_read();
    if (st->escape_phase != UNWRITTEN_ESCAPE_BEFORE || tms == NULL || rd == NULL) {
        return false;
    }
    /* Read Hilbert's whole vault once before touching anything of Rosa's. */
    const u16 vaulted = unwritten_save_get_state()->vault_mon_count;
    if (unwritten_vault_read_begin(rd) != vaulted) {
        NitroPort_Log("[unwritten] escape refused: Act I vault unreadable\n");
        return false;
    }
    /* Everyone has to fit again when they meet, and only Hilbert's boxes can be reached until then. */
    u32 kept = 0u;
    for (u32 tray = 0u; tray < UNWRITTEN_REUNION_TRAYS; ++tray) {
        kept += BOX_MAX_POSITION - countEmptySlotsInBox(boxes, tray);
    }
    if (kept + vaulted + PARTY_SIZE > UNWRITTEN_REUNION_TRAYS * BOX_MAX_POSITION) {
        NitroPort_Log("[unwritten] escape refused: %u boxed and %u vaulted\n", (unsigned)kept, (unsigned)vaulted);
        unwritten_ui_queue_announcement(SEQ_ME_ITEM, "Your boxes are too full to go on.",
                                   "Release some Pok\xC3\xA9mon at a PC,\nthen come back.");
        return false;
    }
    BagSave *act1 = GFL_HeapAllocate(HEAPID_GAME_EVENT, sizeof(BagSave), FALSE, "unwritten_reunion.c", __LINE__);
    const bool has_act1_bag = unwritten_bag_snapshot_has_unclaimed();
    if (act1 == NULL || (has_act1_bag && !unwritten_bag_snapshot_load(act1, (uint32_t)sizeof(*act1)))) {
        NitroPort_Log("[unwritten] escape refused: Act I Bag unreadable\n");
        if (act1 != NULL) {
            GFL_HeapFree(act1);
        }
        return false;
    }

    void *boxMain = SaveControl_GetBlockPtr(save, SAVE_BLOCK_BOX_MAIN);
    void *boxExtra = SaveControl_GetBlockPtr(save, BB2_SAVE_BLOCK_BOX_EXTRA_MAIN);
    u32 cash = getCash(info);
    UnwrittenParkPart parts[6u + UNWRITTEN_REUNION_TRAYS] = {
        { party, (u32)sizeof(PokemonParty) },
        { boxMain, BoxMainSave_GetBlockSize() },
        { boxExtra, bb2_box_extra_main_get_size() },
        { bag, (u32)sizeof(BagSave) },
        { tms, PARK_TMS_BYTES },
        { &cash, (u32)sizeof(cash) },
    };
    for (u32 tray = 0u; tray < UNWRITTEN_REUNION_TRAYS; ++tray) {
        parts[6u + tray].data = BoxSaveAccessor_GetBox(boxes, tray);
        parts[6u + tray].size = UNWRITTEN_REUNION_TRAY_BYTES;
    }
    if (!unwritten_park_write(parts, sizeof(parts) / sizeof(parts[0]))) {
        NitroPort_Log("[unwritten] escape refused: could not park Rosa's team\n");
        GFL_HeapFree(act1);
        return false;
    }

    u16 placed = 0u;
    BoxMainSave_InitBlock(boxMain);
    bb2_box_extra_main_init(boxExtra);
    for (u32 tray = 0u; tray < UNWRITTEN_REUNION_TRAYS; ++tray) {
        BoxTraySave *box = BoxSaveAccessor_GetBox(boxes, tray);
        initFullBox(box);
        for (u32 slot = 0u; slot < BOX_MAX_POSITION && placed < vaulted; ++slot) {
            uint8_t raw[UNWRITTEN_BOX_MON_RAW_BYTES];
            if (!unwritten_vault_read_mon(rd, placed, raw)) {
                break;
            }
            memcpy(&box->pkm[slot], raw, sizeof(raw));
            placed++;
        }
    }
    unwritten_reunion_open_boxes(boxes, ((u32)placed + BOX_MAX_POSITION - 1u) / BOX_MAX_POSITION + 1u);
    unwritten_save_set_vault_claimed_count(placed);

    BagSave_Init(bag);
    bb2_bag_init_ext(bag);
    if (has_act1_bag) {
        memset(st->bag_claimed, 0, sizeof(st->bag_claimed));
        if (claim_bag(bag, act1, st->bag_claimed, NULL)) {
            unwritten_bag_snapshot_mark_claimed();
        }
    }
    GFL_HeapFree(act1);
    add_act1_ext_tms(bag);
    for (u8 i = 0u; i < unwritten_save_get_bw1_mega_stone_count(); ++i) {
        u16 stone = unwritten_save_get_bw1_mega_stone(i);
        if (stone != 0u && BagSave_GetExistingItemCount(bag, stone) == 0u) {
            (void)BagSave_AddItem(bag, stone, 1u, HEAPID_USER);
        }
    }
    subCashFromTotal(info, cash);
    addCashToTotal(info, st->act1_cash);

    unwritten_campaign_restore_act1_partner(gameData);
    st->escape_phase = UNWRITTEN_ESCAPE_ACTIVE;
    st->chapter = UNWRITTEN_ACT3_CH_ESCAPE;
    unwritten_campaign_swap_trainer(gameData);
    give_johto_team(gameData, party);
    NitroPort_Log("[unwritten] escape begins: %u boxed, Rosa parked\n", (unsigned)placed);
    return true;
}

static void set_bag(BagSave *bag, const BagSave *from, const void *tms)
{
    memcpy(bag, from, sizeof(*bag));
    bb2_bag_init_ext(bag);
    memcpy(live_tms(bag), tms, PARK_TMS_BYTES);
}

static bool keep_mon(BoxPkm *mon, PlayerInfo *departing)
{
    u16 species = PML_PkmGetParam(mon, PKM_PARAM_SPECIES, NULL);
    /* Despite its name, the native check returns true for an exact OT match. */
    return departing && species && species != SPECIES_CELEBI && !PML_UtilCheckForeignOT(mon, departing);
}

bool unwritten_keep_vault_mon(BoxPkm *mon)
{
    u8 ending = unwritten_ending();
    if (ending == UNWRITTEN_ENDING_NONE) return true;
    if (ending == UNWRITTEN_ENDING_BOTH) return false;
    /* On Continue the survivor is active and the other profile is parked. */
    PlayerInfo departing;
    memcpy(&departing, unwritten_save_get_state()->partner, sizeof(departing));
    return keep_mon(mon, &departing);
}

static bool find_partner(GameData *gd, PlayerInfo *departing, BoxPkm **first)
{
    PokemonParty *party = GameData_GetParty(gd);
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(gd);
    for (int i = 0; i < PokemonParty_GetPkmCount(party); ++i) {
        BoxPkm *mon = &PokemonParty_GetPkm(party, i)->base;
        if (keep_mon(mon, departing) && !PML_PkmGetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL)) return true;
    }
    for (u32 tray = 0; tray < BB2_BOX_MAX_TRAY; ++tray) {
        BoxTraySave *box = BoxSaveAccessor_GetBox(boxes, tray);
        for (u32 i = 0; i < BOX_MAX_POSITION; ++i) {
            BoxPkm *mon = &box->pkm[i];
            if (keep_mon(mon, departing) && !PML_PkmGetParam(mon, PKM_PARAM_EGG_OR_BAD_EGG, NULL)) {
                *first = mon;
                return true;
            }
        }
    }
    return false;
}

bool unwritten_finish_collection(GameData *gd, u8 ending)
{
    PokemonParty *party = GameData_GetParty(gd);
    BoxSaveAccessor *boxes = GameData_GetBoxSaveAccessor(gd);
    SaveControl *save = GameData_GetSaveControl(gd);
    DayCareSave *care = getDaycareBlockAddress(save);
    BattleBoxSave *battle = getBattleBox(save);
    if (!party || !boxes || !care || !battle || !GameData_GetPokedex(gd)) return false;

    const UnwrittenSaveState *state = unwritten_save_get_state();
    PlayerInfo rosa;
    PlayerInfo *departing = NULL;
    PokemonParty kept;
    PokemonParty_Init(&kept);
    if (ending != UNWRITTEN_ENDING_BOTH) {
        /* Return #2 always ends with Hilbert active in Accumula. */
        if (!(state->header_flags & UNWRITTEN_HDR_FLAG_PARTNER)) return false;
        memcpy(&rosa, state->partner, sizeof(rosa));
        departing = ending == UNWRITTEN_ENDING_HILBERT ? &rosa : GetGameDataPlayerInfo(gd);
        BoxPkm *first = NULL;
        if (!find_partner(gd, departing, &first)) {
            /* Even a player who released the entire surviving team must be able to leave home. */
            static const u16 starters[] = { SPECIES_SNIVY, SPECIES_TEPIG, SPECIES_OSHAWOTT };
            u16 starter = state->bw1_starter;
            if (ending == UNWRITTEN_ENDING_ROSA) {
                memcpy(&starter, state->other_events + (EVENT_WORK_STARTER - 0x4000u) * sizeof(u16), sizeof(starter));
            }
            BoxPkmCreateParams params = {0};
            params.heapId = HEAPID_GAME_EVENT;
            params.species = starters[starter < 3u ? starter : 0u];
            params.level = 5;
            params.sex = 2;
            params.param1C = 2;
            params.ball = ITEM_POKE_BALL;
            PartyPkm *gift = GameData_MakeBoxPkm(gd, &params);
            if (!gift) return false;
            if (ending == UNWRITTEN_ENDING_ROSA) {
                PokemonParty_SetParam(gift, PKM_PARAM_OT_NAME_RAW, (u32)(uintptr_t)GetPlayerName(&rosa));
                PokemonParty_SetParam(gift, PKM_PARAM_ID, getIDAsUInt(&rosa));
                PokemonParty_SetParam(gift, PKM_PARAM_OT_GENDER, GENDER_FEMALE);
            }
            PokemonParty_AddPkm(&kept, gift);
            addPkmToDex(GameData_GetPokedex(gd), gift);
            GFL_HeapFree(gift);
        }
        for (int i = 0; i < PokemonParty_GetPkmCount(party); ++i) {
            PartyPkm *mon = PokemonParty_GetPkm(party, i);
            if (!keep_mon(&mon->base, departing)) continue;
            if (!PokemonParty_AddPkm(&kept, mon)) {
                /* Six Eggs and no usable partner. Keep the sixth Egg in a vacated slot. */
                for (u32 tray = 0; tray < BB2_BOX_MAX_TRAY; ++tray) {
                    BoxTraySave *box = BoxSaveAccessor_GetBox(boxes, tray);
                    u32 slot = 0;
                    while (slot < BOX_MAX_POSITION && keep_mon(&box->pkm[slot], departing)) ++slot;
                    if (slot == BOX_MAX_POSITION) continue;
                    box->pkm[slot] = mon->base;
                    break;
                }
            }
        }
        if (first) {
            PartyPkm *lead = boxPkmRegenToPartyPkm(first, HEAPID_GAME_EVENT);
            if (!lead) return false;
            if (PokemonParty_GetPkmCount(&kept) == PARTY_SIZE) {
                *first = PokemonParty_GetPkm(&kept, PARTY_SIZE - 1)->base;
                PokemonParty_RemovePkm(&kept, PARTY_SIZE - 1);
            } else {
                PML_PkmInit(first);
            }
            PokemonParty_AddPkm(&kept, lead);
            GFL_HeapFree(lead);
        }
    }
    PokemonParty_RecoverAll(&kept);
    *party = kept;
    for (u32 tray = 0; tray < BB2_BOX_MAX_TRAY; ++tray) {
        BoxTraySave *box = BoxSaveAccessor_GetBox(boxes, tray);
        if (ending == UNWRITTEN_ENDING_BOTH) {
            initFullBox(box);
            continue;
        }
        for (u32 i = 0; i < BOX_MAX_POSITION; ++i) {
            if (!keep_mon(&box->pkm[i], departing)) PML_PkmInit(&box->pkm[i]);
        }
    }
    for (int i = 0; i < DAY_CARE_SLOTS; ++i) {
        if (care->slots[i].used && !keep_mon(&care->slots[i].pkm.base, departing)) {
            memset(&care->slots[i], 0, sizeof(care->slots[i]));
        }
    }
    if (!care->slots[0].used && care->slots[1].used) DayCareSave_SwapSlots(care, 0, 1);
    if (!care->slots[1].used) DayCareSave_ResetSeed(care);
    u32 count = 0;
    for (u32 i = 0; i < BATTLE_BOX_SLOTS; ++i) {
        BoxPkm *mon = &battle->pkm[0][i];
        if (keep_mon(mon, departing)) battle->pkm[0][count++] = *mon;
    }
    while (count < BATTLE_BOX_SLOTS) PML_PkmInit(&battle->pkm[0][count++]);
    battle->flags = 0;
    return true;
}

/* Reads all of Rosa's set, and stores what the Bag can't hold, before anything live changes for good. */
bool unwritten_reunion_join(GameData *gameData, bool *unreadable)
{
    SaveControl *save = gameData != NULL ? GameData_GetSaveControl(gameData) : NULL;
    BoxSaveAccessor *boxes = save != NULL ? GameData_GetBoxSaveAccessor(gameData) : NULL;
    PokemonParty *party = gameData != NULL ? GameData_GetParty(gameData) : NULL;
    BagSave *bag = gameData != NULL ? GameData_GetBag(gameData) : NULL;
    TrainerGameInfoSave *info = save != NULL ? game_info(save) : NULL;
    ParkLayout at = park_layout();
    Bb2BagItem *tms = bag != NULL ? live_tms(bag) : NULL;
    if (boxes == NULL || party == NULL || info == NULL || tms == NULL || !unwritten_escape_active()) {
        return false;
    }
    struct {
        UnwrittenReunionBoxes boxes;
        uint8_t party[6][UNWRITTEN_BOX_MON_RAW_BYTES];
        BagSave bag, from, surplus;
        uint8_t claimed[sizeof(((UnwrittenReunionState *)0)->bag_claimed)];
        Bb2BagItem tms[BB2_TMHM_POCKET_CAP];
    } *work = GFL_HeapAllocate(HEAPID_GAME_EVENT, sizeof(*work), TRUE, "unwritten_reunion.c", __LINE__);
    uint8_t *parked = malloc(at.size);
    if (work == NULL || parked == NULL || !unwritten_park_verify(at.size) || !unwritten_park_read(0u, parked, at.size)) {
        NitroPort_Log("[unwritten] join refused: could not read Rosa's parked set\n");
        *unreadable = true;
        goto refused;
    }
    UnwrittenReunionState *st = unwritten_save_reunion();

    PokemonParty_RecoverAll(party);
    work->boxes.party_count = (uint8_t)PokemonParty_GetPkmCount(party);
    for (u32 i = 0u; i < work->boxes.party_count; ++i) {
        memcpy(work->party[i], PokemonParty_GetPkm(party, i), UNWRITTEN_BOX_MON_RAW_BYTES);
    }
    work->boxes.party = (const uint8_t (*)[UNWRITTEN_BOX_MON_RAW_BYTES])work->party;
    for (u32 tray = 0u; tray < UNWRITTEN_REUNION_TRAYS; ++tray) {
        work->boxes.trays[tray] = (uint8_t *)BoxSaveAccessor_GetBox(boxes, tray);
    }
    work->boxes.parked = (const uint8_t (*)[UNWRITTEN_REUNION_TRAY_BYTES])(parked + at.trays);
    work->boxes.occupied = mon_occupied;
    work->boxes.clear = mon_clear;

    memcpy(&work->bag, bag, sizeof(work->bag));
    memcpy(work->tms, tms, sizeof(work->tms));
    set_bag(bag, (const BagSave *)(parked + at.bag), parked + at.extTms);
    /* TMs go through the merged pocket below; the stock slots of a live Bag are only filled in on a save. */
    memcpy(&work->from, &work->bag, sizeof(work->from));
    memset(work->from.tmsHms, 0, sizeof(work->from.tmsHms));
    memcpy(&work->surplus, &work->from, sizeof(work->surplus));
    const bool surplus = !claim_bag(bag, &work->from, work->claimed, &work->surplus);
    if (surplus && !unwritten_surplus_bag_save(&work->surplus, (u32)sizeof(work->surplus))) {
        NitroPort_Log("[unwritten] join refused: could not store the Bag's surplus\n");
        set_bag(bag, &work->bag, work->tms);
        *unreadable = true;
        goto refused;
    }
    for (u32 i = 0u; i < BB2_TMHM_POCKET_CAP; ++i) {
        u16 item = work->tms[i].id;
        if (item != 0u && !unwritten_reunion_item_is_dropped(item) && !bb2_extra_tmhm_is_hm(item) &&
            BagSave_GetExistingItemCount(bag, item) == 0u) {
            (void)BagSave_AddItem(bag, item, 1u, HEAPID_USER);
        }
    }
    uint8_t layout = unwritten_reunion_merge_boxes(&work->boxes);
    if (layout == UNWRITTEN_REUNION_FULL) {
        set_bag(bag, &work->bag, work->tms);
        goto refused;
    }

    const u32 hilbertCash = getCash(info);
    u32 rosaCash = 0u;
    memcpy(&rosaCash, parked + at.cash, sizeof(rosaCash));
    memcpy(party, parked + at.party, sizeof(PokemonParty));
    memcpy(SaveControl_GetBlockPtr(save, SAVE_BLOCK_BOX_MAIN), parked + at.boxMain, BoxMainSave_GetBlockSize());
    memcpy(SaveControl_GetBlockPtr(save, BB2_SAVE_BLOCK_BOX_EXTRA_MAIN), parked + at.boxExtra,
           bb2_box_extra_main_get_size());
    memcpy(st->bag_claimed, work->claimed, sizeof(st->bag_claimed));
    st->surplus_pending = surplus ? 1u : 0u;
    subCashFromTotal(info, hilbertCash);
    addCashToTotal(info, unwritten_reunion_join_cash(rosaCash, hilbertCash));
    PokemonParty_RecoverAll(party);

    st->escape_phase = UNWRITTEN_ESCAPE_JOINED;
    st->chapter = UNWRITTEN_ACT3_CH_JOINED;
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_HILBERT_FOUND);
    unwritten_campaign_swap_trainer(gameData);
    if (unwritten_save_get_vault_claimed_count() >= unwritten_save_get_state()->vault_mon_count) {
        unwritten_legacy_box_mark_claimed();
    }
    if (work->boxes.hilbert_first_tray != UNWRITTEN_REUNION_NO_TRAY) {
        unwritten_reunion_open_boxes(boxes, (u32)work->boxes.hilbert_first_tray + work->boxes.hilbert_tray_count);
        unwritten_reunion_name_boxes(gameData, true, work->boxes.hilbert_first_tray, work->boxes.hilbert_tray_count);
    } else {
        unwritten_reunion_open_boxes(boxes, BB2_BOX_MAX_TRAY);
    }
    unwritten_act3_reset_hm_sync_cache();
    if (st->surplus_pending != 0u) {
        unwritten_ui_queue_announcement(SEQ_ME_ITEM, "Some items couldn't fit.",
                                   "They're safe. Make room in your\nBag and check the PC again.");
    }
    NitroPort_Log("[unwritten] join: layout=%u first_tray=%u trays=%u surplus=%u\n", (unsigned)layout,
                  (unsigned)work->boxes.hilbert_first_tray, (unsigned)work->boxes.hilbert_tray_count,
                  (unsigned)st->surplus_pending);
    free(parked);
    GFL_HeapFree(work);
    return true;

refused:
    free(parked);
    if (work != NULL) {
        GFL_HeapFree(work);
    }
    return false;
}

#endif /* !BB2_HOST_TEST */
