#include "unwritten_save_timeskip.h"
#include "bb2_sha256.h"
#ifdef SDK_PORT_3DS
#include "system/save_data/save_data_box.h"
_Static_assert(sizeof(DayCareSave) == UNWRITTEN_DAYCARE_BYTES, "Solaceon slot size");
#endif

#include <stddef.h>
#include <string.h>

#ifndef NULL
#define NULL ((void *)0)
#endif

_Static_assert(sizeof(UnwrittenSaveState) <= UNWRITTEN_FLASH_COMMIT_OFFSET,
               "UnwrittenSaveState must fit inside 8 KiB native Unwritten flash slot");
_Static_assert(offsetof(UnwrittenSaveState, sha256) == 2948u,
               "UnwrittenSaveState sha256 offset must stay 2948 for save_factory.py and unwritten-binding.ts");
_Static_assert(offsetof(UnwrittenSaveState, reunion) == 2812u &&
               sizeof(((UnwrittenSaveState *)0)->reunion) <= 2948u - 2812u,
               "UnwrittenReunionState must stay inside the old showcase party's bytes");
_Static_assert(sizeof(UnwrittenVaultHeader) == UNWRITTEN_VAULT_HEADER_SIZE,
               "UnwrittenVaultHeader must be exactly 64 bytes");
_Static_assert((UNWRITTEN_VAULT_HEADER_SIZE + (UNWRITTEN_VAULT_MAX_MONS * UNWRITTEN_BOX_MON_RAW_BYTES)) <= UNWRITTEN_VAULT_COMMIT_OFFSET,
               "Full 40-box + 6-party vault must fit inside 256 KiB UWPC flash slot");
_Static_assert(sizeof(UnwrittenDexSnapshotHeader) == UNWRITTEN_DEX_HEADER_SIZE,
               "UnwrittenDexSnapshotHeader must be exactly 64 bytes");
_Static_assert((UNWRITTEN_VAULT_SLOT_A_OFFSET + UNWRITTEN_VAULT_HEADER_SIZE +
                (UNWRITTEN_VAULT_MAX_MONS * UNWRITTEN_BOX_MON_RAW_BYTES)) <= UNWRITTEN_DEX_SLOT_ACT1_OFFSET,
               "Act I Pokédex snapshot must not overlap UWPC Vault Slot A payload");
_Static_assert((UNWRITTEN_DEX_SLOT_ACT1_OFFSET + UNWRITTEN_DEX_SNAPSHOT_SLOT_SIZE) <= UNWRITTEN_DEX_SLOT_ACT2_OFFSET,
               "Act I and Act II Pokédex snapshots must not overlap");
_Static_assert((UNWRITTEN_DEX_SLOT_ACT2_OFFSET + UNWRITTEN_DEX_SNAPSHOT_SLOT_SIZE) <= UNWRITTEN_BAG_SNAPSHOT_ACT1_OFFSET,
               "Act II Pokédex snapshot and Act I Bag snapshot must not overlap");
_Static_assert((UNWRITTEN_BAG_SNAPSHOT_ACT1_OFFSET + UNWRITTEN_BAG_SNAPSHOT_SLOT_SIZE) <=
               (UNWRITTEN_VAULT_SLOT_A_OFFSET + UNWRITTEN_VAULT_COMMIT_OFFSET),
               "Act I Bag snapshot must stay below UWPC Vault Slot A commit marker");

static const uint8_t kUnwrittenCommitMarker[UNWRITTEN_FLASH_COMMIT_SIZE] = {
    'U', 'N', 'W', 'R', '-', 'C', 'O', 'M', 'M', 'I', 'T', '-', 'v', '1', '!', '!'
};

static const uint8_t kUnwrittenVaultCommitMarker[UNWRITTEN_FLASH_COMMIT_SIZE] = {
    'U', 'W', 'P', 'C', '-', 'C', 'O', 'M', 'M', 'I', 'T', '-', 'v', '1', '!', '!'
};

/* Cross-era linked static encounter flags (exact parity with data/unwritten/statics.json). */
typedef struct {
    uint8_t  bit;
    uint16_t species_id;
    uint16_t bw1_flag;
    uint16_t bw2_flag;
    uint8_t  bw1_min_badges;
    uint8_t  bw1_requires_clear;
    uint8_t  require_static; /* 1 for non-legendaries (Volcarona, Musharna) that also appear wild */
} UnwrittenLinkedStatic;

static const UnwrittenLinkedStatic kLinkedStatics[] = {
    /* Vanilla BW1 native static events (bits 0..7) */
    {  0u,  638u, 0x0289u, 0x0322u, 0u, 0u, 0u }, /* Cobalion   (BW1 Mistralton Cave <-> BW2 Route 13) */
    {  1u,  639u, 0x028Au, 0x032Au, 0u, 0u, 0u }, /* Terrakion  (BW1 Trial Chamber   <-> BW2 Route 22) */
    {  2u,  640u, 0x028Bu, 0x0321u, 0u, 0u, 0u }, /* Virizion   (BW1 Rumination Fld  <-> BW2 Route 11) */
    {  3u,  637u, 0x032Au, 0x03A0u, 0u, 0u, 1u }, /* Volcarona  (BW1 Relic Castle    <-> BW2 Relic Castle) */
    {  4u,  494u, 0x030Bu, 0x30DAu, 0u, 0u, 0u }, /* Victini    (BW1 Liberty Garden  <-> BW2 Liberty Garden) */
    {  5u,  646u, 0x0321u, 0x03ECu, 0u, 0u, 0u }, /* Kyurem     (BW1 Giant Chasm     <-> BW2 Giant Chasm postgame uid=8) */
    {  6u,  518u, 0x02ECu, 0x313Eu, 0u, 0u, 1u }, /* Musharna   (BW1 Dreamyard B1F   <-> BW2 Dreamyard B1F) */
    {  7u,  645u, 0x02EEu, 0x30E0u, 0u, 0u, 0u }, /* Landorus   (BW1 Abundant Shrine <-> BW2 Abundant Shrine) */
    /* Act I BW1 Main-Story spread static shrines (bits 8..13, unlocked by BW1 badge count) */
    {  8u,  961u, 0x0B08u, 0x317Du, 4u, 0u, 0u }, /* Tapu Lele  (BW1 Lostlorn Forest <-> BW2 Lostlorn) */
    {  9u,  144u, 0x0B09u, 0x3109u, 5u, 0u, 0u }, /* Articuno   (BW1 Cold Storage    <-> BW2 Giant Chasm) */
    { 10u,  145u, 0x0B0Au, 0x30E3u, 6u, 0u, 0u }, /* Zapdos     (BW1 Chargestone B2F <-> BW2 Chargestone) */
    { 11u,  959u, 0x0B0Bu, 0x3181u, 6u, 0u, 0u }, /* Spectrier  (BW1 Celestial 1F    <-> BW2 Celestial) */
    { 12u,  647u, 0x0B0Cu, 0x30DBu, 7u, 0u, 0u }, /* Keldeo     (BW1 Moor of Icirrus <-> BW2 Pledge Grove) */
    { 13u, 1051u, 0x0B0Du, 0x3173u, 8u, 0u, 0u }, /* Ogerpon    (BW1 Route 10        <-> BW2 Victory Road) */
    /* Act I BW1 Postgame spread static shrines (bits 14..31, unlocked after BW1 HoF clear) */
    { 14u, 1012u, 0x0B0Eu, 0x317Eu, 8u, 1u, 0u }, /* Tapu Koko  (BW1 Relic Castle 1F <-> BW2 Relic Castle) */
    { 15u, 1015u, 0x0B0Fu, 0x3185u, 8u, 1u, 0u }, /* Ting-Lu    (BW1 Desert Resort   <-> BW2 Desert Resort) */
    { 16u,  251u, 0x0B10u, 0x3150u, 8u, 1u, 0u }, /* Celebi     (BW1 Pinwheel Inner  <-> BW2 Pinwheel) */
    { 17u, 1032u, 0x0B11u, 0x319Au, 8u, 1u, 0u }, /* Zeraora    (BW1 Wellspring B1F  <-> BW2 Pinwheel) */
    { 18u, 1070u, 0x0B12u, 0x317Fu, 8u, 1u, 0u }, /* Regieleki  (BW1 Chargestone B1F <-> BW2 Chargestone B2F) */
    { 19u,  972u, 0x0B13u, 0x3180u, 8u, 1u, 0u }, /* Glastrier  (BW1 Twist Mtn Low   <-> BW2 Twist Mtn) */
    { 20u, 1014u, 0x0B14u, 0x3184u, 8u, 1u, 0u }, /* Wo-Chien   (BW1 Moor of Icirrus <-> BW2 Moor of Icirrus) */
    { 21u, 1071u, 0x0B15u, 0x3158u, 8u, 1u, 0u }, /* Regidrago  (BW1 Dragonspiral 3F <-> BW2 Dragonspiral 3F) */
    { 22u,  385u, 0x0B16u, 0x3177u, 8u, 1u, 0u }, /* Jirachi    (BW1 Celestial Roof  <-> BW2 Celestial Roof) */
    { 23u,  648u, 0x0B17u, 0x317Au, 8u, 1u, 0u }, /* Meloetta   (BW1 Village Bridge  <-> BW2 Nacrene City) */
    { 24u,  967u, 0x0B18u, 0x31A0u, 8u, 1u, 0u }, /* Diancie    (BW1 Challengers 1F  <-> BW2 Victory Road) */
    { 25u,  971u, 0x0B19u, 0x3183u, 8u, 1u, 0u }, /* Marshadow  (BW1 Challengers B1F <-> BW2 Village Bridge) */
    { 26u,  649u, 0x0B1Au, 0x30EEu, 8u, 1u, 0u }, /* Genesect   (BW1 P2 Laboratory   <-> BW2 P2 Laboratory) */
    { 27u,  641u, 0x0B1Bu, 0x30DEu, 8u, 1u, 0u }, /* Tornadus   (BW1 Route 7         <-> BW2 Twist Mtn) */
    { 28u,  642u, 0x0B1Cu, 0x30DFu, 8u, 1u, 0u }, /* Thundurus  (BW1 Route 8         <-> BW2 Route 8) */
    { 29u,  969u, 0x0B1Du, 0x317Bu, 8u, 1u, 0u }, /* Tapu Bulu  (BW1 Abundant Shrine <-> BW2 Abundant Shrine) */
    { 30u, 1030u, 0x0B1Eu, 0x318Bu, 8u, 1u, 0u }, /* Enamorus   (BW1 Route 14        <-> BW2 Route 14) */
    { 31u,  966u, 0x0B1Fu, 0x317Cu, 8u, 1u, 0u }, /* Tapu Fini  (BW1 Abyssal 1F      <-> BW2 Abyssal 3F) */
    /* Act I Climax Tao Dragon guarded against BW2 Dragonspiral Lv 100 Light Stone respawn (post-0x01E0) */
    { 32u,  643u, 0x0294u, 0x0000u, 0u, 0u, 0u }, /* Reshiram   (BW1 N's Castle      <-> BW2 Dragonspiral Lv 100) */
};

static UnwrittenSaveState sUnwrittenSave;
typedef struct {
    UnwrittenWatchData watch;
    UnwrittenPoffinCase poffins;
    UnwrittenBerryPlot plots[UNWRITTEN_SINNOH_BERRY_COUNT];
#ifdef SDK_PORT_3DS
    DayCareSave daycare;
#else
    uint32_t daycare[UNWRITTEN_DAYCARE_BYTES / 4];
#endif
    UnwrittenHallRecord hall[2];
    UnwrittenFrontierRest rest;
} SinnohData;

static SinnohData sSinnoh;
_Static_assert(offsetof(SinnohData, plots) == 772 && offsetof(SinnohData, daycare) == 2188 &&
               offsetof(SinnohData, hall) == 2656 && offsetof(SinnohData, rest) == 5072 &&
               sizeof(UnwrittenFrontierRest) == 96 && sizeof(SinnohData) == 5168, "Sinnoh save binding size");
_Static_assert(sizeof(UnwrittenWatchData) == 168 && sizeof(UnwrittenSaveState) <= UNWRITTEN_FRONTIER_DATA_OFFSET &&
               UNWRITTEN_FRONTIER_DATA_OFFSET + sizeof(SinnohData) == UNWRITTEN_FLASH_COMMIT_OFFSET &&
               sizeof(UnwrittenSaveState) + sizeof(SinnohData) + 32 <= UNWRITTEN_FLASH_SLOT_SIZE &&
               offsetof(UnwrittenSaveState, bw1_works) + 31 * sizeof(uint16_t) == 566,
               "Poketch slot must agree with save_factory.py and unwritten-binding.ts");

#define WATCH_FORMAT 0x5057u
#define POFFIN_FORMAT 0x5058u
#define GARDEN_FORMAT 0x5059u
#define DAYCARE_FORMAT 0x505Au
#define HALL_FORMAT 0x505Bu
#define FRONTIER_FORMAT 0x505Cu

/* Only the extended format uses the gap before 0xC00. Legacy banks keep
 * their original offsets until a challenge is saved in that bank. */
static size_t sinnoh_offset(const UnwrittenSaveState *st)
{
    return st->bw1_works[31] == FRONTIER_FORMAT ? UNWRITTEN_FRONTIER_DATA_OFFSET : UNWRITTEN_POKETCH_OFFSET;
}

static size_t sinnoh_size(const UnwrittenSaveState *st)
{
    switch (st->bw1_works[31]) {
    case WATCH_FORMAT: return sizeof(UnwrittenWatchData);
    case POFFIN_FORMAT: return offsetof(SinnohData, plots);
    case GARDEN_FORMAT: return offsetof(SinnohData, daycare);
    case DAYCARE_FORMAT: return offsetof(SinnohData, hall);
    case HALL_FORMAT: return offsetof(SinnohData, rest);
    case FRONTIER_FORMAT: return sizeof(SinnohData);
    default: return 0;
    }
}

/* The retired drawing pad starts with the BRY1 harvest bitmap. Keep the
 * Tower after it, separate from the tablet and the format marker at work 31. */
#define TOWER_OFFSET 24u
_Static_assert(4 + (UNWRITTEN_SINNOH_BERRY_COUNT + 7) / 8 <= TOWER_OFFSET &&
               TOWER_OFFSET + 4 + sizeof(UnwrittenTowerRecords) <= sizeof(sSinnoh.watch.pixels),
               "Tower records must fit the unused part of the drawing pad");

UnwrittenTowerRecords unwritten_tower_records(void)
{
    UnwrittenTowerRecords records = {0};
    const uint8_t *src = sSinnoh.watch.pixels + TOWER_OFFSET;
    if (sinnoh_size(&sUnwrittenSave) && !memcmp(src, "TWR1", 4))
        memcpy(&records, src + 4, sizeof(records));
    return records;
}

void unwritten_tower_store(const UnwrittenTowerRecords *records)
{
    if (!sinnoh_size(&sUnwrittenSave)) sUnwrittenSave.bw1_works[31] = WATCH_FORMAT;
    uint8_t *dst = sSinnoh.watch.pixels + TOWER_OFFSET;
    memcpy(dst, "TWR1", 4);
    memcpy(dst + 4, records, sizeof(*records));
}

#define FACTORY_OFFSET (TOWER_OFFSET + 4 + sizeof(UnwrittenTowerRecords))
_Static_assert(FACTORY_OFFSET + 4 + 4 * sizeof(UnwrittenFactoryRecord) <= sizeof(sSinnoh.watch.pixels),
               "Factory records must fit after Tower records");

UnwrittenFactoryRecord unwritten_factory_record(unsigned mode)
{
    UnwrittenFactoryRecord record = {0};
    const uint8_t *src = sSinnoh.watch.pixels + FACTORY_OFFSET;
    if (mode < 4 && sinnoh_size(&sUnwrittenSave) && !memcmp(src, "FAC1", 4))
        memcpy(&record, src + 4 + mode * sizeof(record), sizeof(record));
    return record;
}

void unwritten_factory_store(unsigned mode, UnwrittenFactoryRecord record)
{
    if (mode >= 4) return;
    if (!sinnoh_size(&sUnwrittenSave)) sUnwrittenSave.bw1_works[31] = WATCH_FORMAT;
    uint8_t *dst = sSinnoh.watch.pixels + FACTORY_OFFSET;
    if (memcmp(dst, "FAC1", 4)) {
        memcpy(dst, "FAC1", 4);
        memset(dst + 4, 0, 4 * sizeof(record));
    }
    memcpy(dst + 4 + mode * sizeof(record), &record, sizeof(record));
}

#define FRONTIER_OFFSET (FACTORY_OFFSET + 4 + 4 * sizeof(UnwrittenFactoryRecord))
typedef struct {
    UnwrittenCastleRecord castle[2];
    UnwrittenArcadeRecord arcade[2];
} FrontierRecords;
_Static_assert(sizeof(FrontierRecords) == 28 &&
               FRONTIER_OFFSET + 4 + sizeof(FrontierRecords) <= sizeof(sSinnoh.watch.pixels),
               "Castle and Arcade records must fit after Factory records");

static FrontierRecords frontier_records(void)
{
    FrontierRecords records = {0};
    const uint8_t *src = sSinnoh.watch.pixels + FRONTIER_OFFSET;
    if (sinnoh_size(&sUnwrittenSave) && !memcmp(src, "FRT1", 4))
        memcpy(&records, src + 4, sizeof(records));
    return records;
}

static void store_frontier(const FrontierRecords *records)
{
    if (!sinnoh_size(&sUnwrittenSave)) sUnwrittenSave.bw1_works[31] = WATCH_FORMAT;
    uint8_t *dst = sSinnoh.watch.pixels + FRONTIER_OFFSET;
    memcpy(dst, "FRT1", 4);
    memcpy(dst + 4, records, sizeof(*records));
}

UnwrittenCastleRecord unwritten_castle_record(unsigned mode)
{
    return mode < 2 ? frontier_records().castle[mode] : (UnwrittenCastleRecord){0};
}

void unwritten_castle_store(unsigned mode, UnwrittenCastleRecord record)
{
    if (mode >= 2) return;
    FrontierRecords records = frontier_records();
    records.castle[mode] = record;
    store_frontier(&records);
}

UnwrittenArcadeRecord unwritten_arcade_record(unsigned mode)
{
    return mode < 2 ? frontier_records().arcade[mode] : (UnwrittenArcadeRecord){0};
}

void unwritten_arcade_store(unsigned mode, UnwrittenArcadeRecord record)
{
    if (mode >= 2) return;
    FrontierRecords records = frontier_records();
    records.arcade[mode] = record;
    store_frontier(&records);
}

/* The unused end of the retired drawing pad holds 128 permanent receipts
 * followed by 32 daily receipts. Old drawings have no NPC1 marker. */
#define NPC_OFFSET (FRONTIER_OFFSET + 4 + sizeof(FrontierRecords))
_Static_assert(NPC_OFFSET + 4 + 20 == sizeof(sSinnoh.watch.pixels), "Sinnoh NPC receipts");

bool unwritten_sinnoh_npc_get(unsigned bit)
{
    const uint8_t *src = sSinnoh.watch.pixels + NPC_OFFSET;
    return bit < 160 && sinnoh_size(&sUnwrittenSave) && !memcmp(src, "NPC1", 4) &&
           (src[4 + bit / 8] & (1u << (bit % 8)));
}

bool unwritten_sinnoh_npc_set(unsigned bit)
{
    if (bit >= 160) return false;
    uint8_t *dst = sSinnoh.watch.pixels + NPC_OFFSET;
    if (!sinnoh_size(&sUnwrittenSave) || memcmp(dst, "NPC1", 4)) {
        if (!sinnoh_size(&sUnwrittenSave)) sUnwrittenSave.bw1_works[31] = WATCH_FORMAT;
        memcpy(dst, "NPC1", 4);
        memset(dst + 4, 0, 20);
    }
    dst[4 + bit / 8] |= 1u << (bit % 8);
    return true;
}

void unwritten_sinnoh_store_team(const uint16_t positions[6])
{
    unwritten_sinnoh_npc_set(UNWRITTEN_SINNOH_TRIP);
    memcpy(sSinnoh.watch.pixels + NPC_OFFSET + 8, positions, 12);
}

uint16_t unwritten_sinnoh_team_position(unsigned member)
{
    uint16_t position = 0;
    if (member < 6 && unwritten_sinnoh_npc_get(UNWRITTEN_SINNOH_TRIP))
        memcpy(&position, sSinnoh.watch.pixels + NPC_OFFSET + 8 + member * 2, 2);
    return position;
}

void unwritten_sinnoh_npc_new_day(void)
{
    uint8_t *dst = sSinnoh.watch.pixels + NPC_OFFSET;
    if (sinnoh_size(&sUnwrittenSave) && !memcmp(dst, "NPC1", 4)) memset(dst + 4 + 16, 0, 4);
}

/* Retired watch markers share the existing checksummed slot. Keep the
 * pixels intact for the old berry harvest bitmap migration. */
#define TABLET_TAG 0x314B4854u
_Static_assert(sizeof(sSinnoh.watch.marks) >= 8 + UNWRITTEN_THANKS_LENGTH * 2, "tablet space");

void unwritten_tablet_write(const uint16_t *name, unsigned length)
{
    if (!name || !length || length > UNWRITTEN_THANKS_LENGTH) return;
    if (!sinnoh_size(&sUnwrittenSave)) sUnwrittenSave.bw1_works[31] = WATCH_FORMAT;
    uint32_t *marks = sSinnoh.watch.marks;
    memset(marks, 0, sizeof(sSinnoh.watch.marks));
    marks[0] = TABLET_TAG;
    marks[1] = length;
    memcpy(marks + 2, name, length * sizeof(*name));
}

bool unwritten_tablet_read(uint16_t *name)
{
    const uint32_t *marks = sSinnoh.watch.marks;
    if (!name || marks[0] != TABLET_TAG || !marks[1] || marks[1] > UNWRITTEN_THANKS_LENGTH) return false;
    memcpy(name, marks + 2, marks[1] * sizeof(*name));
    name[marks[1]] = 0xffff;
    return true;
}

UnwrittenPoffinCase *unwritten_poffin_case(void)
{
    if (sinnoh_size(&sUnwrittenSave) < offsetof(SinnohData, plots)) sUnwrittenSave.bw1_works[31] = POFFIN_FORMAT;
    return &sSinnoh.poffins;
}

/* Keep existing saves in hours. Growth and Damp use quarter hours until fruiting,
 * then whole hours (four stages). The top three growth bits store the mulch. */
uint8_t unwritten_berry_duration(uint16_t growth, bool ripe)
{
    unsigned hours = growth & 31u;
    switch (growth >> 13) {
    case UNWRITTEN_MULCH_GROWTH: return 3 * hours;
    case UNWRITTEN_MULCH_DAMP: return 6 * hours;
    case UNWRITTEN_MULCH_STABLE: return ripe ? 6 * hours : hours;
    default: return ripe ? 4 * hours : hours;
    }
}

static void ensure_garden(void)
{
    if (sinnoh_size(&sUnwrittenSave) < offsetof(SinnohData, daycare)) {
        const uint8_t *pad = sSinnoh.watch.pixels;
        if (!memcmp(pad, "BRY1", 4)) {
            for (unsigned i = 0; i < UNWRITTEN_SINNOH_BERRY_COUNT; i++)
                if (pad[4 + i / 8] & (1u << (i % 8))) sSinnoh.plots[i].stage = 6;
        }
        sUnwrittenSave.bw1_works[31] = GARDEN_FORMAT;
    }
}

void *unwritten_solaceon_daycare(void)
{
    if (sinnoh_size(&sUnwrittenSave) < offsetof(SinnohData, hall)) {
        ensure_garden();
#ifdef SDK_PORT_3DS
        setEggArea(&sSinnoh.daycare);
#endif
        sUnwrittenSave.bw1_works[31] = DAYCARE_FORMAT;
    }
    return &sSinnoh.daycare;
}

UnwrittenHallRecord *unwritten_hall_record(unsigned mode)
{
    if (mode >= 2) return NULL;
    if (sinnoh_size(&sUnwrittenSave) < offsetof(SinnohData, rest)) {
        unwritten_solaceon_daycare();
        memset(sSinnoh.hall, 0, sizeof(sSinnoh.hall));
        sUnwrittenSave.bw1_works[31] = HALL_FORMAT;
    }
    return &sSinnoh.hall[mode];
}

/* The mandatory save before resuming must not leave a second playable
 * checkpoint. Only a cold load of that save ends the interrupted run. */
enum { REST_RESUMED = 1 };

void unwritten_frontier_mark_resumed(void)
{
    if (unwritten_frontier_rest()) sSinnoh.rest.flags = REST_RESUMED;
}

const UnwrittenFrontierRest *unwritten_frontier_rest(void)
{
    return sinnoh_size(&sUnwrittenSave) == sizeof(SinnohData) && sSinnoh.rest.facility &&
           sSinnoh.rest.flags != REST_RESUMED ? &sSinnoh.rest : NULL;
}

void unwritten_frontier_store(const UnwrittenFrontierRest *rest)
{
    if (!rest) {
        memset(&sSinnoh.rest, 0, sizeof(sSinnoh.rest));
        return;
    }
    unwritten_hall_record(0);
    sSinnoh.rest = *rest;
    sUnwrittenSave.bw1_works[31] = FRONTIER_FORMAT;
}

void unwritten_frontier_retire(void)
{
    unsigned facility = sSinnoh.rest.facility;
    unsigned mode = sSinnoh.rest.mode;
    unwritten_frontier_store(NULL);
    if (mode >= (facility == REST_FACTORY ? 4u : 2u)) return;
    if (facility == REST_TOWER) {
        UnwrittenTowerRecords records = unwritten_tower_records();
        records.rooms[mode] = 0;
        unwritten_tower_store(&records);
    } else if (facility == REST_FACTORY) {
        UnwrittenFactoryRecord record = unwritten_factory_record(mode);
        record.rooms = record.trades = 0;
        unwritten_factory_store(mode, record);
    } else if (facility == REST_HALL) {
        UnwrittenHallRecord *record = unwritten_hall_record(mode);
        record->wins = 0;
        memset(record->ranks, 0, sizeof(record->ranks));
    } else if (facility == REST_CASTLE) {
        UnwrittenCastleRecord record = unwritten_castle_record(mode);
        record.rooms = record.points = record.upgrades = 0;
        unwritten_castle_store(mode, record);
    } else if (facility == REST_ARCADE) {
        UnwrittenArcadeRecord record = unwritten_arcade_record(mode);
        record.rooms = record.board = 0;
        unwritten_arcade_store(mode, record);
    }
}

uint16_t unwritten_hall_best(const UnwrittenHallRecord *record, unsigned species)
{
    if (!species || species >= sizeof(record->best)) return 0;
    if (record->best[species] == 255) {
        for (unsigned i = 0; i < 40; i++)
            if (record->extended[i][0] == species) return record->extended[i][1];
    }
    return record->best[species];
}

/* The 8 KiB slot fits a byte per species plus the top 40 longer streaks per format. */
void unwritten_hall_note_win(UnwrittenHallRecord *record)
{
    unsigned species = record->species;
    if (!species || species >= sizeof(record->best)) return;
    if (record->wins < 9999) record->wins++;
    if (record->wins <= unwritten_hall_best(record, species)) return;
    record->best[species] = record->wins > 255 ? 255 : record->wins;
    if (record->wins <= 255) return;
    unsigned slot = 0;
    for (unsigned i = 0; i < 40; i++) {
        if (record->extended[i][0] == species) {
            slot = i;
            break;
        }
        if (record->extended[i][1] < record->extended[slot][1]) slot = i;
    }
    if (record->wins > record->extended[slot][1]) {
        record->extended[slot][0] = species;
        record->extended[slot][1] = record->wins;
    }
}

/* Stage 0 is the original ripe plant, 1..5 are planted through ripe, 6 is soil. */
UnwrittenBerryPlot *unwritten_berry_plot(unsigned index, uint32_t minute)
{
    if (index >= UNWRITTEN_SINNOH_BERRY_COUNT) return NULL;
    ensure_garden();
    UnwrittenBerryPlot *p = &sSinnoh.plots[index];
    if (!p->stage || p->stage == 6) return p;
    unsigned hours = p->growth & 31u, drain = (p->growth >> 5) & 63u;
    if (p->stage > 5 || p->item < 149 || p->item > 212 || !hours || !drain || !p->remaining) {
        *p = (UnwrittenBerryPlot){.stage = 6};
        return p;
    }
    unsigned mulch = p->growth >> 13;
    bool fractional = mulch == UNWRITTEN_MULCH_GROWTH || mulch == UNWRITTEN_MULCH_DAMP;
    if (mulch == UNWRITTEN_MULCH_GROWTH) drain += drain / 2;
    if (mulch == UNWRITTEN_MULCH_DAMP) drain /= 2;
    while (minute > p->minute) {
        unsigned tick = fractional && p->stage < 5 ? 15 : 60;
        if (minute - p->minute < tick) break;
        p->minute += tick;
        /* Carry partial drying hours across stage and harvest boundaries.
         * The low nibble holds up to 15 cycles, the high one counts quarters. */
        if (tick == 15) p->cycles += 16;
        if (p->stage < 5 && (tick == 60 || p->cycles >= 64)) {
            p->cycles &= 15;
            if (!p->moisture && p->rating) p->rating--;
            p->moisture = p->moisture > drain ? p->moisture - drain : 0;
        }
        if (--p->remaining) continue;
        if (p->stage == 5) {
            if ((p->cycles & 15) + 1 >= (mulch == UNWRITTEN_MULCH_GOOEY ? 15 : 10)) {
                *p = (UnwrittenBerryPlot){.stage = 6};
                break;
            }
            p->cycles++;
            p->stage = 2;
            p->rating = 5;
        } else {
            p->stage++;
        }
        p->remaining = unwritten_berry_duration(p->growth, p->stage == 5);
    }
    return p;
}

static bool sReunion;
static bool sUnwrittenSaveReady = false;
static uint16_t sUnwrittenVirtualWorkStage = 0u;
static uint16_t sUnwrittenVirtualWorkIdeology = 0u;
static uint16_t sUnwrittenVirtualWorkActionResult = 0u;
static uint16_t sUnwrittenVirtualWorkPlayingHilbert = 0u;
static uint16_t sUnwrittenVirtualWorkDragonParadox = 0u;
static uint16_t sUnwrittenVirtualWorkBw1Ideology = 0u;
static uint16_t sUnwrittenVirtualWorkAct3Chapter = 0u;
static UnwrittenFlashReadFn sFlashRead = NULL;
static UnwrittenFlashWriteFn sFlashWrite = NULL;

/* Streaming vault write/read state (no big RAM buffers). */
static uint32_t sVaultWriteSlotBase = 0u;
static uint16_t sVaultWriteCount = 0u;
static uint64_t sVaultWriteGen = 0u;
static Bb2Sha256Ctx sVaultWriteSha;
static bool sVaultWriteActive = false;

static uint32_t sVaultReadSlotBase = 0u;
static uint16_t sVaultReadCount = 0u;

static void unwritten_compute_sha256(const UnwrittenSaveState *st, uint8_t out[32])
{
    Bb2Sha256Ctx ctx;
    bb2_sha256_init(&ctx);
    bb2_sha256_update(&ctx, st, offsetof(UnwrittenSaveState, sha256));
    bb2_sha256_final(&ctx, out);
}

static bool unwritten_validate_state(const UnwrittenSaveState *st)
{
    if (st == NULL) {
        return false;
    }
    if (st->magic[0] != 'U' || st->magic[1] != 'N' ||
        st->magic[2] != 'W' || st->magic[3] != 'R' ||
        st->version != UNWRITTEN_SAVE_FORMAT_VERSION) {
        return false;
    }
    uint8_t digest[32];
    unwritten_compute_sha256(st, digest);
    return memcmp(digest, st->sha256, 32u) == 0;
}

void unwritten_save_reset_all(void)
{
    memset(&sSinnoh, 0, sizeof(sSinnoh));
    sReunion = false;
    sUnwrittenVirtualWorkStage = 0u;
    sUnwrittenVirtualWorkIdeology = 0u;
    sUnwrittenVirtualWorkActionResult = 0u;
    sUnwrittenVirtualWorkPlayingHilbert = 0u;
    sUnwrittenVirtualWorkDragonParadox = 0u;
    sUnwrittenVirtualWorkBw1Ideology = 0u;
    memset(&sUnwrittenSave, 0, sizeof(sUnwrittenSave));
    sUnwrittenSave.magic[0] = 'U';
    sUnwrittenSave.magic[1] = 'N';
    sUnwrittenSave.magic[2] = 'W';
    sUnwrittenSave.magic[3] = 'R';
    sUnwrittenSave.version = UNWRITTEN_SAVE_FORMAT_VERSION;
    sUnwrittenSave.active_era = UNWRITTEN_ERA_BW2;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
    sUnwrittenSaveReady = true;
#if defined(SDK_PORT_3DS)
    extern void unwritten_act3_reset_hm_sync_cache(void);
    unwritten_act3_reset_hm_sync_cache();
#endif
}

void unwritten_save_start_campaign(void)
{
    /* The previous slots stay valid until the first successful save. */
    uint64_t generation = sUnwrittenSave.generation;
    uint64_t vault_generation = sUnwrittenSave.vault_generation;
    unwritten_save_reset_all();
    sUnwrittenSave.generation = generation;
    sUnwrittenSave.vault_generation = vault_generation;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

void unwritten_save_init(void)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
}

void unwritten_save_set_flash_io(UnwrittenFlashReadFn rd, UnwrittenFlashWriteFn wr)
{
    sFlashRead = rd;
    sFlashWrite = wr;
}

UnwrittenFlashReadFn unwritten_save_get_flash_read(void)
{
    return sFlashRead;
}

UnwrittenFlashWriteFn unwritten_save_get_flash_write(void)
{
    return sFlashWrite;
}

bool unwritten_save_deserialize(const uint8_t *buf, size_t len)
{
    if (buf == NULL || len < sizeof(UnwrittenSaveState)) {
        return false;
    }
    UnwrittenSaveState tmp;
    memcpy(&tmp, buf, sizeof(tmp));
    if (!unwritten_validate_state(&tmp)) {
        return false;
    }
    size_t extra = sinnoh_size(&tmp);
    if (extra) {
        if (len != sizeof(tmp) + extra + 32) return false;
        Bb2Sha256Ctx ctx;
        uint8_t digest[32];
        bb2_sha256_init(&ctx);
        bb2_sha256_update(&ctx, buf, len - 32);
        bb2_sha256_final(&ctx, digest);
        if (memcmp(buf + len - 32, digest, 32)) return false;
        if (extra >= offsetof(SinnohData, plots) && buf[sizeof(tmp) + sizeof(UnwrittenWatchData)] > UNWRITTEN_POFFIN_CAPACITY) return false;
        memset(&sSinnoh, 0, sizeof(sSinnoh));
        memcpy(&sSinnoh, buf + sizeof(tmp), extra);
    } else {
        if (len != sizeof(tmp)) return false;
        memset(&sSinnoh, 0, sizeof(sSinnoh));
    }
    sUnwrittenSave = tmp;
    sUnwrittenSaveReady = true;
#if defined(SDK_PORT_3DS)
    extern void unwritten_act3_reset_hm_sync_cache(void);
    unwritten_act3_reset_hm_sync_cache();
#endif
    return true;
}

size_t unwritten_save_serialize(uint8_t *out_buf, size_t max_len)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    size_t extra = sinnoh_size(&sUnwrittenSave);
    size_t size = sizeof(sUnwrittenSave) + (extra ? extra + 32 : 0);
    if (out_buf == NULL || max_len < size) {
        return 0u;
    }
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
    memcpy(out_buf, &sUnwrittenSave, sizeof(UnwrittenSaveState));
    if (extra) {
        Bb2Sha256Ctx ctx;
        memcpy(out_buf + sizeof(sUnwrittenSave), &sSinnoh, extra);
        bb2_sha256_init(&ctx);
        bb2_sha256_update(&ctx, out_buf, size - 32);
        bb2_sha256_final(&ctx, out_buf + size - 32);
    }
    return size;
}

/* B2DEXEXT's slot digest covers its generation, the main save and extension.
 * Bind the existing 16-byte commit field without moving any v3 save fields. */
static void campaign_commit(const UnwrittenSaveState *st, const SinnohData *data,
                            const uint8_t binding[32], uint8_t *out)
{
    Bb2Sha256Ctx ctx;
    uint8_t digest[32];
    bb2_sha256_init(&ctx);
    bb2_sha256_update(&ctx, binding, 32);
    bb2_sha256_update(&ctx, st->sha256, 32);
    if (sinnoh_size(st)) bb2_sha256_update(&ctx, data, sinnoh_size(st));
    bb2_sha256_final(&ctx, digest);
    memcpy(out, digest, UNWRITTEN_FLASH_COMMIT_SIZE);
}

static bool unwritten_read_flash_slot(UnwrittenFlashReadFn read, uint32_t base, UnwrittenSaveState *st,
                                 SinnohData *data, const uint8_t binding[32], uint64_t legacy_generation)
{
    uint8_t commit[UNWRITTEN_FLASH_COMMIT_SIZE], expected[UNWRITTEN_FLASH_COMMIT_SIZE];
    if (!read(base + UNWRITTEN_FLASH_COMMIT_OFFSET, commit, sizeof(commit)) ||
        !read(base, st, sizeof(*st)) || !unwritten_validate_state(st)) return false;
    memset(data, 0, sizeof(*data));
    if (sinnoh_size(st) && !read(base + sinnoh_offset(st), data, sinnoh_size(st))) return false;
    if (data->poffins.count > UNWRITTEN_POFFIN_CAPACITY) return false;
    campaign_commit(st, data, binding, expected);
    if (memcmp(commit, expected, sizeof(commit)) == 0) return true;
    return !sinnoh_size(st) && legacy_generation != 0 && st->generation == legacy_generation &&
           memcmp(commit, kUnwrittenCommitMarker, sizeof(commit)) == 0;
}

bool unwritten_save_load_from_flash(UnwrittenFlashReadFn read, const uint8_t binding[32], uint64_t generation)
{
    if (!read || !binding) return false;
    UnwrittenSaveState a, b;
    static SinnohData wa, wb;
    bool okA = unwritten_read_flash_slot(read, UNWRITTEN_FLASH_SLOT_A_OFFSET, &a, &wa, binding, generation);
    bool okB = unwritten_read_flash_slot(read, UNWRITTEN_FLASH_SLOT_B_OFFSET, &b, &wb, binding, generation);
    if (!okA && !okB) return false;
    bool newerB = okB && (!okA || b.generation > a.generation);
    sUnwrittenSave = newerB ? b : a;
    sSinnoh = newerB ? wb : wa;
    if (sSinnoh.rest.flags == REST_RESUMED) unwritten_frontier_retire();
    sUnwrittenSaveReady = true;
#if defined(SDK_PORT_3DS)
    extern void unwritten_act3_reset_hm_sync_cache(void);
    unwritten_act3_reset_hm_sync_cache();
#endif
    return true;
}

void unwritten_save_relocate_sinnoh(uint16_t story, uint16_t *const zones[], size_t count)
{
    // Unmerged builds put Sinnoh at 1707. Kanto saves share those IDs but
    // never ran Twinleaf's automatic opening, so their story work is zero.
    if (!story || sUnwrittenSave.campaign_stage != UNWRITTEN_STAGE_TRUE_ENDING ||
        (sUnwrittenSave.header_flags & UNWRITTEN_HDR_FLAG_KANTO_BEFORE_SINNOH)) return;
    for (size_t i = 0; i < count; ++i) {
        unsigned local = *zones[i] - 1707u;
        if (local < 627u) *zones[i] = UNWRITTEN_SINNOH_ZONE_BASE + local;
    }
    sUnwrittenSave.header_flags |= UNWRITTEN_HDR_FLAG_KANTO_BEFORE_SINNOH;
}

bool unwritten_save_write_to_flash(UnwrittenFlashWriteFn write, const uint8_t binding[32])
{
    if (!write || !sFlashRead || !binding || !sUnwrittenSaveReady || sUnwrittenSave.generation == UINT64_MAX)
        return false;
    if (sUnwrittenSave.campaign_stage < UNWRITTEN_STAGE_RETURN1_CLEARED &&
        sUnwrittenSave.bw1_ideology_choice != UNWRITTEN_IDEOLOGY_NEGATED) {
        uint16_t w = sUnwrittenSave.bw1_works[UNWRITTEN_BW1_WORK_IDEOLOGY - 0x4000u];
        if (w >= UNWRITTEN_IDEOLOGY_TRUTH && w <= UNWRITTEN_IDEOLOGY_NEGATED) {
            sUnwrittenSave.bw1_ideology_choice = (uint8_t)w;
        }
    }
    UnwrittenSaveState next = sUnwrittenSave;
    if (next.campaign_stage == UNWRITTEN_STAGE_TRUE_ENDING)
        next.header_flags |= UNWRITTEN_HDR_FLAG_KANTO_BEFORE_SINNOH;
    next.generation++;
    unwritten_compute_sha256(&next, next.sha256);
    uint32_t base = (next.generation & 1u) ? UNWRITTEN_FLASH_SLOT_B_OFFSET : UNWRITTEN_FLASH_SLOT_A_OFFSET;
    uint8_t marker[UNWRITTEN_FLASH_COMMIT_SIZE];
    memset(marker, 0xFF, sizeof(marker));
    if (!write(base + UNWRITTEN_FLASH_COMMIT_OFFSET, marker, sizeof(marker)) ||
        !write(base, &next, sizeof(next))) return false;
    if (sinnoh_size(&next) && !write(base + sinnoh_offset(&next), &sSinnoh, sinnoh_size(&next))) return false;
    campaign_commit(&next, &sSinnoh, binding, marker);
    if (!write(base + UNWRITTEN_FLASH_COMMIT_OFFSET, marker, sizeof(marker))) return false;
    UnwrittenSaveState check;
    static SinnohData savedData;
    if (!unwritten_read_flash_slot(sFlashRead, base, &check, &savedData, binding, 0) ||
        memcmp(&check, &next, sizeof(next))) return false;
    sUnwrittenSave = next;
    if (sSinnoh.rest.flags == REST_RESUMED) unwritten_frontier_store(NULL);
    return true;
}

bool unwritten_save_erase_from_flash(UnwrittenFlashWriteFn flash_write)
{
    unwritten_save_reset_all();
    if (flash_write == NULL) {
        return false;
    }
    uint8_t ff[256];
    memset(ff, 0xFF, sizeof(ff));
    for (uint32_t off = 0u; off < (UNWRITTEN_FLASH_SLOT_SIZE * 2u); off += (uint32_t)sizeof(ff)) {
        if (!flash_write(UNWRITTEN_FLASH_SLOT_A_OFFSET + off, ff, (uint32_t)sizeof(ff))) {
            return false;
        }
    }
    if (!flash_write(UNWRITTEN_SAVE_TOTAL_BYTES - 32u, ff, 32u)) return false;
    /* Invalidate both UWPC Full PC Vault slots (headers & commit markers). */
    (void)flash_write(UNWRITTEN_VAULT_SLOT_A_OFFSET, ff, UNWRITTEN_VAULT_HEADER_SIZE);
    (void)flash_write(UNWRITTEN_VAULT_SLOT_A_OFFSET + UNWRITTEN_VAULT_COMMIT_OFFSET, ff, UNWRITTEN_FLASH_COMMIT_SIZE);
    (void)flash_write(UNWRITTEN_VAULT_SLOT_B_OFFSET, ff, UNWRITTEN_VAULT_HEADER_SIZE);
    (void)flash_write(UNWRITTEN_VAULT_SLOT_B_OFFSET + UNWRITTEN_VAULT_COMMIT_OFFSET, ff, UNWRITTEN_FLASH_COMMIT_SIZE);
    /* Invalidate both Act I & Act II Pokédex snapshots and the Act I Bag snapshot header. */
    (void)flash_write(UNWRITTEN_DEX_SLOT_ACT1_OFFSET, ff, UNWRITTEN_DEX_HEADER_SIZE);
    (void)flash_write(UNWRITTEN_DEX_SLOT_ACT2_OFFSET, ff, UNWRITTEN_DEX_HEADER_SIZE);
    (void)flash_write(UNWRITTEN_BAG_SNAPSHOT_ACT1_OFFSET, ff, UNWRITTEN_DEX_HEADER_SIZE);
    return true;
}

/* ============================================================================
 * Native Dual-Bank Full BW1 PC + Party Vault (0x100000..0x17FFFF)
 * ============================================================================ */

bool unwritten_vault_write_begin(UnwrittenFlashWriteFn flash_write)
{
    if (flash_write == NULL) {
        return false;
    }
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    sVaultWriteGen = sUnwrittenSave.vault_generation + 1u;
    sVaultWriteSlotBase = ((sVaultWriteGen & 1u) != 0u)
                              ? UNWRITTEN_VAULT_SLOT_B_OFFSET
                              : UNWRITTEN_VAULT_SLOT_A_OFFSET;
    sVaultWriteCount = 0u;
    bb2_sha256_init(&sVaultWriteSha);

    uint8_t blank[UNWRITTEN_FLASH_COMMIT_SIZE];
    memset(blank, 0xFF, sizeof(blank));
    if (!flash_write(sVaultWriteSlotBase + UNWRITTEN_VAULT_COMMIT_OFFSET, blank, UNWRITTEN_FLASH_COMMIT_SIZE)) {
        sVaultWriteActive = false;
        return false;
    }
    sVaultWriteActive = true;
    return true;
}

bool unwritten_vault_write_mon(UnwrittenFlashWriteFn flash_write, const uint8_t box_mon_136[UNWRITTEN_BOX_MON_RAW_BYTES])
{
    if (!sVaultWriteActive || flash_write == NULL || box_mon_136 == NULL) {
        return false;
    }
    if (sVaultWriteCount >= UNWRITTEN_VAULT_MAX_MONS) {
        return false;
    }
    uint32_t addr = sVaultWriteSlotBase + UNWRITTEN_VAULT_HEADER_SIZE +
                    ((uint32_t)sVaultWriteCount * UNWRITTEN_BOX_MON_RAW_BYTES);
    if (!flash_write(addr, box_mon_136, UNWRITTEN_BOX_MON_RAW_BYTES)) {
        sVaultWriteActive = false;
        return false;
    }
    bb2_sha256_update(&sVaultWriteSha, box_mon_136, UNWRITTEN_BOX_MON_RAW_BYTES);
    sVaultWriteCount++;
    return true;
}

bool unwritten_vault_write_commit(UnwrittenFlashWriteFn flash_write)
{
    if (!sVaultWriteActive || flash_write == NULL) {
        return false;
    }
    sVaultWriteActive = false;

    UnwrittenVaultHeader hdr;
    memset(&hdr, 0, sizeof(hdr));
    hdr.magic[0] = 'U';
    hdr.magic[1] = 'W';
    hdr.magic[2] = 'P';
    hdr.magic[3] = 'C';
    hdr.version = 1u;
    hdr.mon_count = sVaultWriteCount;
    hdr.mon_size = UNWRITTEN_BOX_MON_RAW_BYTES;
    hdr.generation = sVaultWriteGen;
    bb2_sha256_final(&sVaultWriteSha, hdr.sha256);

    if (!flash_write(sVaultWriteSlotBase, &hdr, (uint32_t)sizeof(hdr))) {
        return false;
    }
    if (!flash_write(sVaultWriteSlotBase + UNWRITTEN_VAULT_COMMIT_OFFSET,
                     kUnwrittenVaultCommitMarker, UNWRITTEN_FLASH_COMMIT_SIZE)) {
        return false;
    }
    sUnwrittenSave.vault_generation = sVaultWriteGen;
    sUnwrittenSave.vault_mon_count = sVaultWriteCount;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
    return true;
}

static bool unwritten_validate_vault_slot(UnwrittenFlashReadFn flash_read, uint32_t base, UnwrittenVaultHeader *out_hdr)
{
    uint8_t commit[UNWRITTEN_FLASH_COMMIT_SIZE];
    if (!flash_read(base + UNWRITTEN_VAULT_COMMIT_OFFSET, commit, UNWRITTEN_FLASH_COMMIT_SIZE)) {
        return false;
    }
    if (memcmp(commit, kUnwrittenVaultCommitMarker, UNWRITTEN_FLASH_COMMIT_SIZE) != 0) {
        return false;
    }
    if (!flash_read(base, out_hdr, (uint32_t)sizeof(UnwrittenVaultHeader))) {
        return false;
    }
    if (out_hdr->magic[0] != 'U' || out_hdr->magic[1] != 'W' ||
        out_hdr->magic[2] != 'P' || out_hdr->magic[3] != 'C' ||
        out_hdr->version != 1u || out_hdr->mon_size != UNWRITTEN_BOX_MON_RAW_BYTES ||
        out_hdr->mon_count > UNWRITTEN_VAULT_MAX_MONS) {
        return false;
    }
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    uint8_t tmp[UNWRITTEN_BOX_MON_RAW_BYTES];
    for (uint16_t i = 0u; i < out_hdr->mon_count; i++) {
        uint32_t addr = base + UNWRITTEN_VAULT_HEADER_SIZE + ((uint32_t)i * UNWRITTEN_BOX_MON_RAW_BYTES);
        if (!flash_read(addr, tmp, UNWRITTEN_BOX_MON_RAW_BYTES)) {
            return false;
        }
        bb2_sha256_update(&sha, tmp, UNWRITTEN_BOX_MON_RAW_BYTES);
    }
    uint8_t digest[32];
    bb2_sha256_final(&sha, digest);
    return memcmp(digest, out_hdr->sha256, 32u) == 0;
}

uint16_t unwritten_vault_read_begin(UnwrittenFlashReadFn flash_read)
{
    sVaultReadSlotBase = 0u;
    sVaultReadCount = 0u;
    if (flash_read == NULL) {
        return 0u;
    }
    if (!sUnwrittenSaveReady || !sUnwrittenSave.vault_generation) return 0u;
    uint32_t base = (sUnwrittenSave.vault_generation & 1u) ? UNWRITTEN_VAULT_SLOT_B_OFFSET : UNWRITTEN_VAULT_SLOT_A_OFFSET;
    UnwrittenVaultHeader hdr;
    if (!unwritten_validate_vault_slot(flash_read, base, &hdr) ||
        hdr.generation != sUnwrittenSave.vault_generation || hdr.mon_count != sUnwrittenSave.vault_mon_count)
        return 0u;
    sVaultReadSlotBase = base;
    sVaultReadCount = hdr.mon_count;
    return sVaultReadCount;
}

bool unwritten_vault_read_mon(UnwrittenFlashReadFn flash_read, uint16_t index, uint8_t out_box_mon_136[UNWRITTEN_BOX_MON_RAW_BYTES])
{
    if (flash_read == NULL || out_box_mon_136 == NULL ||
        sVaultReadSlotBase == 0u || index >= sVaultReadCount) {
        return false;
    }
    uint32_t addr = sVaultReadSlotBase + UNWRITTEN_VAULT_HEADER_SIZE +
                    ((uint32_t)index * UNWRITTEN_BOX_MON_RAW_BYTES);
    return flash_read(addr, out_box_mon_136, UNWRITTEN_BOX_MON_RAW_BYTES);
}

/* ============================================================================
 * Era, Timeskip, Statics & Mega Ring State
 * ============================================================================ */

uint8_t unwritten_get_active_era(void)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    return sUnwrittenSave.active_era;
}

void unwritten_set_active_era(uint8_t era)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    sUnwrittenSave.active_era = (era == UNWRITTEN_ERA_BW1) ? UNWRITTEN_ERA_BW1 : UNWRITTEN_ERA_BW2;
    if (sUnwrittenSave.active_era == UNWRITTEN_ERA_BW1) {
        sUnwrittenSave.bw1_started = 1u;
    }
}

bool unwritten_is_bw1_era(void)
{
    return unwritten_get_active_era() == UNWRITTEN_ERA_BW1;
}

uint8_t unwritten_save_get_campaign_stage(void)
{
    if (!sUnwrittenSaveReady) {
        return UNWRITTEN_STAGE_ACT1;
    }
    return sUnwrittenSave.campaign_stage;
}

void unwritten_save_set_campaign_stage(uint8_t stage)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    if (stage > UNWRITTEN_STAGE_TRUE_ENDING) {
        return;
    }
    sUnwrittenSave.campaign_stage = stage;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

uint8_t unwritten_save_get_ideology_choice(void)
{
    if (!sUnwrittenSaveReady) {
        return UNWRITTEN_IDEOLOGY_UNSET;
    }
    if (sUnwrittenSave.campaign_stage < UNWRITTEN_STAGE_RETURN1_CLEARED &&
        sUnwrittenSave.bw1_ideology_choice != UNWRITTEN_IDEOLOGY_NEGATED) {
        uint16_t w = sUnwrittenSave.bw1_works[UNWRITTEN_BW1_WORK_IDEOLOGY - 0x4000u];
        if (w >= UNWRITTEN_IDEOLOGY_TRUTH && w <= UNWRITTEN_IDEOLOGY_NEGATED &&
            sUnwrittenSave.bw1_ideology_choice != (uint8_t)w) {
            sUnwrittenSave.bw1_ideology_choice = (uint8_t)w;
            unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
        }
    }
    return sUnwrittenSave.bw1_ideology_choice;
}

void unwritten_save_set_ideology_choice(uint8_t choice)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    if (choice > UNWRITTEN_IDEOLOGY_NEGATED || unwritten_save_is_true_ending()) {
        return;
    }
    sUnwrittenSave.bw1_ideology_choice = choice;
    /* From Return #2 onward the header holds the new answer. The plaza work always holds Act I. */
    if (sUnwrittenSave.campaign_stage < UNWRITTEN_STAGE_RETURN1_CLEARED && choice != UNWRITTEN_IDEOLOGY_NEGATED) {
        sUnwrittenSave.bw1_works[UNWRITTEN_BW1_WORK_IDEOLOGY - 0x4000u] = (uint16_t)choice;
    }
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

void unwritten_sync_bw1_ideology_from_work(uint16_t val)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    if (sUnwrittenSave.campaign_stage >= UNWRITTEN_STAGE_RETURN1_CLEARED) return;
    sUnwrittenSave.bw1_works[UNWRITTEN_BW1_WORK_IDEOLOGY - 0x4000u] = val;
    if (sUnwrittenSave.bw1_ideology_choice != UNWRITTEN_IDEOLOGY_NEGATED &&
        val >= UNWRITTEN_IDEOLOGY_TRUTH && val <= UNWRITTEN_IDEOLOGY_NEGATED) {
        sUnwrittenSave.bw1_ideology_choice = (uint8_t)val;
    }
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

bool unwritten_save_is_act2_fracture_vault_active(void)
{
    return sUnwrittenSaveReady && sUnwrittenSave.act2_fracture_vault_active != 0u;
}

void unwritten_save_set_act2_fracture_vault_active(bool active)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    sUnwrittenSave.act2_fracture_vault_active = active ? 1u : 0u;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

uint8_t unwritten_save_get_dex_snapshot_flags(void)
{
    return sUnwrittenSaveReady ? sUnwrittenSave.dex_snapshot_flags : 0u;
}

void unwritten_save_set_hilbert_dex_active(bool active)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    if (active) {
        sUnwrittenSave.dex_snapshot_flags |= UNWRITTEN_DEX_FLAG_HILBERT_ACTIVE;
    } else {
        sUnwrittenSave.dex_snapshot_flags &= (uint8_t)~UNWRITTEN_DEX_FLAG_HILBERT_ACTIVE;
    }
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

uint8_t unwritten_save_get_act2_dragon_version(void)
{
    if (!sUnwrittenSaveReady) {
        return UNWRITTEN_ACT2_DRAGON_BLACK2;
    }
    uint8_t locked = (uint8_t)((sUnwrittenSave.header_flags & UNWRITTEN_HDR_ACT2_DRAGON_MASK) >> UNWRITTEN_HDR_ACT2_DRAGON_SHIFT);
    if (locked == UNWRITTEN_ACT2_DRAGON_BLACK2 || locked == UNWRITTEN_ACT2_DRAGON_WHITE2) {
        return locked;
    }
    /* Order 1 (or unset legacy save): derive from Act I's 0x41F0 pick (Truth -> Black 2, Ideals -> White 2). */
    uint16_t raw = sUnwrittenSave.bw1_works[UNWRITTEN_BW1_WORK_IDEOLOGY - 0x4000u];
    uint8_t pick = (raw == UNWRITTEN_IDEOLOGY_TRUTH || raw == UNWRITTEN_IDEOLOGY_IDEALS)
                       ? (uint8_t)raw
                       : sUnwrittenSave.bw1_ideology_choice;
    return (pick == UNWRITTEN_IDEOLOGY_IDEALS) ? UNWRITTEN_ACT2_DRAGON_WHITE2 : UNWRITTEN_ACT2_DRAGON_BLACK2;
}

void unwritten_save_set_act2_dragon_version(uint8_t version)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    if (version > UNWRITTEN_ACT2_DRAGON_WHITE2) {
        return;
    }
    sUnwrittenSave.header_flags = (uint16_t)((sUnwrittenSave.header_flags & (uint16_t)~UNWRITTEN_HDR_ACT2_DRAGON_MASK) |
                                        ((uint16_t)version << UNWRITTEN_HDR_ACT2_DRAGON_SHIFT));
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

uint8_t unwritten_save_roll_act2_dragon_coinflip(uint32_t entropy)
{
    uint32_t mixed = entropy;
    mixed ^= mixed >> 16;
    mixed *= 0x7feb352du;
    mixed ^= mixed >> 15;
    mixed *= 0x846ca68bu;
    mixed ^= mixed >> 16;
    uint8_t rolled = ((mixed & 1u) != 0u) ? UNWRITTEN_ACT2_DRAGON_WHITE2 : UNWRITTEN_ACT2_DRAGON_BLACK2;
    unwritten_save_set_act2_dragon_version(rolled);
    return rolled;
}

bool unwritten_save_has_dragon_paradox(void)
{
    if (!sUnwrittenSaveReady) {
        return false;
    }
    uint8_t locked = (uint8_t)((sUnwrittenSave.header_flags & UNWRITTEN_HDR_ACT2_DRAGON_MASK) >> UNWRITTEN_HDR_ACT2_DRAGON_SHIFT);
    if (locked != UNWRITTEN_ACT2_DRAGON_BLACK2 && locked != UNWRITTEN_ACT2_DRAGON_WHITE2) {
        return false;
    }
    uint16_t raw = sUnwrittenSave.bw1_works[UNWRITTEN_BW1_WORK_IDEOLOGY - 0x4000u];
    uint8_t pick = (raw == UNWRITTEN_IDEOLOGY_TRUTH || raw == UNWRITTEN_IDEOLOGY_IDEALS)
                       ? (uint8_t)raw
                       : sUnwrittenSave.bw1_ideology_choice;
    if (pick == UNWRITTEN_IDEOLOGY_TRUTH) {
        return locked == UNWRITTEN_ACT2_DRAGON_WHITE2;
    }
    if (pick == UNWRITTEN_IDEOLOGY_IDEALS) {
        return locked == UNWRITTEN_ACT2_DRAGON_BLACK2;
    }
    return false;
}

void unwritten_save_set_pending_scene(uint8_t scene)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    if (scene > UNWRITTEN_SCENE_ACT3_WAKE) {
        return;
    }
    sUnwrittenSave.bw2_intro_pending = scene;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

bool unwritten_save_is_act3_fresh_johto(void)
{
    uint8_t stage = unwritten_save_get_campaign_stage();
    return stage == UNWRITTEN_STAGE_ACT3_JOHTO || stage == UNWRITTEN_STAGE_ACT3_HILBERT_FOUND;
}

bool unwritten_save_is_true_ending(void)
{
    return unwritten_save_get_campaign_stage() >= UNWRITTEN_STAGE_TRUE_ENDING;
}

uint16_t unwritten_save_get_story_action_result(void)
{
    return sUnwrittenVirtualWorkActionResult;
}

void unwritten_save_set_story_action_result(uint16_t result)
{
    sUnwrittenVirtualWorkActionResult = result;
}

bool unwritten_can_cross_era_to_zone(uint16_t zone)
{
    bool target_bw1 = UNWRITTEN_IS_BW1_ZONE(zone);
    if (unwritten_is_bw1_era() == target_bw1) {
        return false;
    }
    if (unwritten_reunited()) {
        return true;
    }
    if (unwritten_save_get_campaign_stage() == UNWRITTEN_STAGE_RETURN1_CLEARED) {
        return !target_bw1 || zone == UNWRITTEN_BW1_ACCUMULA_ZONE;
    }
    return false;
}

uint16_t unwritten_story_work_id_from_ptr(const uint16_t *ptr)
{
    if (ptr == NULL) {
        return 0u;
    }
    if (ptr == &sUnwrittenVirtualWorkStage) {
        return UNWRITTEN_WORK_CAMPAIGN_STAGE;
    }
    if (ptr == &sUnwrittenVirtualWorkIdeology) {
        return UNWRITTEN_WORK_IDEOLOGY_CHOICE;
    }
    if (ptr == &sUnwrittenVirtualWorkActionResult) {
        return UNWRITTEN_WORK_STORY_ACTION;
    }
    if (ptr == &sUnwrittenVirtualWorkPlayingHilbert) {
        return UNWRITTEN_WORK_PLAYING_HILBERT;
    }
    if (ptr == &sUnwrittenVirtualWorkBw1Ideology) return UNWRITTEN_WORK_BW1_IDEOLOGY;
    if (ptr == &sUnwrittenVirtualWorkAct3Chapter) {
        return UNWRITTEN_WORK_ACT3_CHAPTER;
    }
    if (sUnwrittenSaveReady && ptr == &sUnwrittenSave.bw1_works[UNWRITTEN_BW1_WORK_IDEOLOGY - 0x4000u]) {
        return UNWRITTEN_BW1_WORK_IDEOLOGY;
    }
    return 0u;
}

uint32_t unwritten_compute_act3_level_cap(uint8_t campaign_stage, uint8_t johto_badges,
                                     bool johto_vr_done, bool johto_hof_done, bool red_defeated)
{
    /* Option A Mainland-First Johto Gym caps:
     * Morty(24), Chuck(29), Jasmine(34), Falkner(39), Bugsy(44), Whitney(49), Pryce(54), Clair(59). */
    static const uint8_t kOptionAJohtoCaps[8] = {
        24u, 29u, 34u, 39u, 44u, 49u, 54u, 59u
    };
    if (campaign_stage == UNWRITTEN_STAGE_ACT3_JOHTO || campaign_stage == UNWRITTEN_STAGE_ACT3_HILBERT_FOUND) {
        if (johto_badges < 8u) {
            return kOptionAJohtoCaps[johto_badges];
        }
        return 62u;
    }
    if (campaign_stage == UNWRITTEN_STAGE_RETURN1_CLEARED) {
        return 67u;
    }
    if (campaign_stage >= UNWRITTEN_STAGE_TRUE_ENDING) {
        if (red_defeated) {
            return 100u;
        }
        if (johto_hof_done) {
            return 95u;
        }
        if (johto_vr_done) {
            return 86u;
        }
        return 82u;
    }
    return 0u;
}

/* ============================================================================
 * Separate Act I & Act II Pokédex Snapshots (0x130000..0x131FFF)
 * ============================================================================ */

static uint32_t unwritten_dex_slot_base(uint8_t slot_id)
{
    return (slot_id == UNWRITTEN_DEX_SLOT_ACT1) ? UNWRITTEN_DEX_SLOT_ACT1_OFFSET : UNWRITTEN_DEX_SLOT_ACT2_OFFSET;
}

static bool unwritten_validate_dex_slot(UnwrittenFlashReadFn flash_read, uint8_t slot_id, UnwrittenDexSnapshotHeader *out_hdr)
{
    if (flash_read == NULL || out_hdr == NULL || slot_id >= UNWRITTEN_DEX_SLOT_COUNT) {
        return false;
    }
    uint32_t base = unwritten_dex_slot_base(slot_id);
    if (!flash_read(base, out_hdr, (uint32_t)sizeof(*out_hdr))) {
        return false;
    }
    if (out_hdr->magic[0] != 'U' || out_hdr->magic[1] != 'W' ||
        out_hdr->magic[2] != 'D' || out_hdr->magic[3] != 'X' ||
        out_hdr->version != 1u || out_hdr->slot_id != slot_id ||
        out_hdr->payload_size == 0u || out_hdr->payload_size > UNWRITTEN_DEX_MAX_PAYLOAD_SIZE) {
        return false;
    }
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    uint8_t chunk[256];
    uint32_t pos = 0u;
    while (pos < out_hdr->payload_size) {
        uint32_t n = out_hdr->payload_size - pos;
        if (n > (uint32_t)sizeof(chunk)) {
            n = (uint32_t)sizeof(chunk);
        }
        if (!flash_read(base + UNWRITTEN_DEX_HEADER_SIZE + pos, chunk, n)) {
            return false;
        }
        bb2_sha256_update(&sha, chunk, n);
        pos += n;
    }
    uint8_t digest[32];
    bb2_sha256_final(&sha, digest);
    return memcmp(digest, out_hdr->sha256, 32u) == 0;
}

bool unwritten_dex_snapshot_save(uint8_t slot_id, const void *dex_buf, uint32_t dex_size)
{
    if (slot_id >= UNWRITTEN_DEX_SLOT_COUNT || dex_buf == NULL ||
        dex_size == 0u || dex_size > UNWRITTEN_DEX_MAX_PAYLOAD_SIZE || sFlashWrite == NULL) {
        return false;
    }
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    uint32_t base = unwritten_dex_slot_base(slot_id);
    uint8_t blank[UNWRITTEN_DEX_HEADER_SIZE];
    memset(blank, 0xFF, sizeof(blank));
    if (!sFlashWrite(base, blank, (uint32_t)sizeof(blank))) {
        return false;
    }
    if (!sFlashWrite(base + UNWRITTEN_DEX_HEADER_SIZE, dex_buf, dex_size)) {
        return false;
    }
    UnwrittenDexSnapshotHeader hdr;
    memset(&hdr, 0, sizeof(hdr));
    hdr.magic[0] = 'U';
    hdr.magic[1] = 'W';
    hdr.magic[2] = 'D';
    hdr.magic[3] = 'X';
    hdr.version = 1u;
    hdr.slot_id = slot_id;
    hdr.payload_size = dex_size;
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    bb2_sha256_update(&sha, dex_buf, dex_size);
    bb2_sha256_final(&sha, hdr.sha256);

    if (!sFlashWrite(base, &hdr, (uint32_t)sizeof(hdr))) {
        return false;
    }
    if (sFlashRead != NULL) {
        UnwrittenDexSnapshotHeader check;
        if (!unwritten_validate_dex_slot(sFlashRead, slot_id, &check) ||
            check.payload_size != dex_size ||
            memcmp(check.sha256, hdr.sha256, 32u) != 0) {
            return false;
        }
    }
    sUnwrittenSave.dex_snapshot_flags |= (slot_id == UNWRITTEN_DEX_SLOT_ACT1)
                                        ? UNWRITTEN_DEX_FLAG_ACT1_SAVED
                                        : UNWRITTEN_DEX_FLAG_ACT2_SAVED;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
    return true;
}

bool unwritten_dex_snapshot_load(uint8_t slot_id, void *dex_buf, uint32_t dex_size)
{
    if (slot_id >= UNWRITTEN_DEX_SLOT_COUNT || dex_buf == NULL ||
        dex_size == 0u || dex_size > UNWRITTEN_DEX_MAX_PAYLOAD_SIZE || sFlashRead == NULL) {
        return false;
    }
    UnwrittenDexSnapshotHeader hdr;
    if (!unwritten_validate_dex_slot(sFlashRead, slot_id, &hdr) || hdr.payload_size != dex_size) {
        return false;
    }
    return sFlashRead(unwritten_dex_slot_base(slot_id) + UNWRITTEN_DEX_HEADER_SIZE, dex_buf, dex_size);
}

bool unwritten_dex_snapshot_exists(uint8_t slot_id)
{
    UnwrittenDexSnapshotHeader hdr;
    return unwritten_validate_dex_slot(sFlashRead, slot_id, &hdr);
}

static bool unwritten_validate_bag_slot(UnwrittenFlashReadFn flash_read, UnwrittenDexSnapshotHeader *out_hdr)
{
    if (flash_read == NULL || out_hdr == NULL) {
        return false;
    }
    if (!flash_read(UNWRITTEN_BAG_SNAPSHOT_ACT1_OFFSET, out_hdr, (uint32_t)sizeof(*out_hdr))) {
        return false;
    }
    if (out_hdr->magic[0] != 'U' || out_hdr->magic[1] != 'W' ||
        out_hdr->magic[2] != 'B' || out_hdr->magic[3] != 'G' ||
        out_hdr->version != 1u || out_hdr->slot_id != 0u ||
        out_hdr->payload_size == 0u || out_hdr->payload_size > UNWRITTEN_BAG_MAX_PAYLOAD_SIZE) {
        return false;
    }
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    uint8_t chunk[256];
    uint32_t pos = 0u;
    while (pos < out_hdr->payload_size) {
        uint32_t n = out_hdr->payload_size - pos;
        if (n > (uint32_t)sizeof(chunk)) {
            n = (uint32_t)sizeof(chunk);
        }
        if (!flash_read(UNWRITTEN_BAG_SNAPSHOT_ACT1_OFFSET + UNWRITTEN_DEX_HEADER_SIZE + pos, chunk, n)) {
            return false;
        }
        bb2_sha256_update(&sha, chunk, n);
        pos += n;
    }
    uint8_t digest[32];
    bb2_sha256_final(&sha, digest);
    return memcmp(digest, out_hdr->sha256, 32u) == 0;
}

bool unwritten_bag_snapshot_save(const void *bag_buf, uint32_t bag_size)
{
    if (bag_buf == NULL || bag_size == 0u || bag_size > UNWRITTEN_BAG_MAX_PAYLOAD_SIZE || sFlashWrite == NULL) {
        return false;
    }
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    uint8_t blank[UNWRITTEN_DEX_HEADER_SIZE];
    memset(blank, 0xFF, sizeof(blank));
    if (!sFlashWrite(UNWRITTEN_BAG_SNAPSHOT_ACT1_OFFSET, blank, (uint32_t)sizeof(blank))) {
        return false;
    }
    if (!sFlashWrite(UNWRITTEN_BAG_SNAPSHOT_ACT1_OFFSET + UNWRITTEN_DEX_HEADER_SIZE, bag_buf, bag_size)) {
        return false;
    }
    UnwrittenDexSnapshotHeader hdr;
    memset(&hdr, 0, sizeof(hdr));
    hdr.magic[0] = 'U';
    hdr.magic[1] = 'W';
    hdr.magic[2] = 'B';
    hdr.magic[3] = 'G';
    hdr.version = 1u;
    hdr.slot_id = 0u;
    hdr.payload_size = bag_size;
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    bb2_sha256_update(&sha, bag_buf, bag_size);
    bb2_sha256_final(&sha, hdr.sha256);

    if (!sFlashWrite(UNWRITTEN_BAG_SNAPSHOT_ACT1_OFFSET, &hdr, (uint32_t)sizeof(hdr))) {
        return false;
    }
    if (sFlashRead != NULL) {
        UnwrittenDexSnapshotHeader check;
        if (!unwritten_validate_bag_slot(sFlashRead, &check) ||
            check.payload_size != bag_size ||
            memcmp(check.sha256, hdr.sha256, 32u) != 0) {
            return false;
        }
    }
    sUnwrittenSave.dex_snapshot_flags |= UNWRITTEN_DEX_FLAG_ACT1_BAG_SAVED;
    sUnwrittenSave.dex_snapshot_flags &= (uint8_t)~UNWRITTEN_DEX_FLAG_ACT1_BAG_CLAIMED;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
    return true;
}

bool unwritten_commit_act1_archive(const void *dex, uint32_t dex_size, const void *bag, uint32_t bag_size)
{
    if (!sVaultWriteActive || !sVaultWriteCount || !sFlashRead || !dex || !bag) {
        sVaultWriteActive = false;
        return false;
    }
    uint8_t flags = sUnwrittenSave.dex_snapshot_flags;
    if (!unwritten_dex_snapshot_save(UNWRITTEN_DEX_SLOT_ACT1, dex, dex_size) ||
        !unwritten_bag_snapshot_save(bag, bag_size) ||
        !unwritten_vault_write_commit(sFlashWrite)) {
        sVaultWriteActive = false;
        sUnwrittenSave.dex_snapshot_flags = flags;
        unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
        return false;
    }
    return true;
}

bool unwritten_bag_snapshot_load(void *bag_buf, uint32_t bag_size)
{
    if (bag_buf == NULL || bag_size == 0u || bag_size > UNWRITTEN_BAG_MAX_PAYLOAD_SIZE || sFlashRead == NULL) {
        return false;
    }
    UnwrittenDexSnapshotHeader hdr;
    if (!unwritten_validate_bag_slot(sFlashRead, &hdr) || hdr.payload_size != bag_size) {
        return false;
    }
    return sFlashRead(UNWRITTEN_BAG_SNAPSHOT_ACT1_OFFSET + UNWRITTEN_DEX_HEADER_SIZE, bag_buf, bag_size);
}

bool unwritten_bag_snapshot_has_unclaimed(void)
{
    if (!sUnwrittenSaveReady) {
        return false;
    }
    return ((sUnwrittenSave.dex_snapshot_flags & UNWRITTEN_DEX_FLAG_ACT1_BAG_SAVED) != 0u) &&
           ((sUnwrittenSave.dex_snapshot_flags & UNWRITTEN_DEX_FLAG_ACT1_BAG_CLAIMED) == 0u);
}

void unwritten_bag_snapshot_mark_claimed(void)
{
    if (!sUnwrittenSaveReady) {
        return;
    }
    sUnwrittenSave.dex_snapshot_flags |= UNWRITTEN_DEX_FLAG_ACT1_BAG_CLAIMED;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

bool unwritten_dex_merge_into(void *dst_dex_buf, const void *src_dex_buf, uint32_t dex_size)
{
    /* Matches struct PokemonDexSave (size 0x4DC) in save_data_pokedex.h. */
    enum {
        DEX_OFF_MAGIC     = 0x000u,
        DEX_OFF_FLAGS     = 0x004u,
        DEX_OFF_CAUGHT    = 0x008u,
        DEX_SPECIES_BYTES = 0x054u,
        DEX_OFF_SEEN      = 0x05Cu,
        DEX_OFF_SHOWN     = 0x1ACu,
        DEX_OFF_SEEN_FRM  = 0x2FCu,
        DEX_OFF_SHOWN_FRM = 0x312u,
        DEX_FORM_BYTES    = 0x00Bu,
        DEX_OFF_LANG      = 0x328u,
        DEX_LANG_BYTES    = 0x1B0u,
        DEX_OFF_SPINDA    = 0x4D8u
    };
    if (dst_dex_buf == NULL || src_dex_buf == NULL || dex_size != UNWRITTEN_STOCK_DEX_BYTES) {
        return false;
    }
    uint8_t *dst = (uint8_t *)dst_dex_buf;
    const uint8_t *src = (const uint8_t *)src_dex_buf;

    uint32_t dst_magic = 0u, src_magic = 0u;
    memcpy(&dst_magic, dst + DEX_OFF_MAGIC, 4u);
    memcpy(&src_magic, src + DEX_OFF_MAGIC, 4u);
    if (dst_magic == 0u && src_magic != 0u) {
        memcpy(dst + DEX_OFF_MAGIC, &src_magic, 4u);
    }

    uint32_t dst_flags = 0u, src_flags = 0u;
    memcpy(&dst_flags, dst + DEX_OFF_FLAGS, 4u);
    memcpy(&src_flags, src + DEX_OFF_FLAGS, 4u);
    /* Merge nationalObtained (bit 0) and habitatListEnabled (bit 1); fill given (bits 2..9) if unset. */
    dst_flags |= (src_flags & 0x3u);
    if ((dst_flags & (0xFFu << 2)) == 0u) {
        dst_flags |= (src_flags & (0xFFu << 2));
    }
    memcpy(dst + DEX_OFF_FLAGS, &dst_flags, 4u);

    for (uint32_t i = 0u; i < DEX_SPECIES_BYTES; i++) {
        dst[DEX_OFF_CAUGHT + i] |= src[DEX_OFF_CAUGHT + i];
    }
    for (uint32_t i = 0u; i < (4u * DEX_SPECIES_BYTES); i++) {
        dst[DEX_OFF_SEEN + i] |= src[DEX_OFF_SEEN + i];
    }
    /* Preserve dst's chosen displayed variant per species; copy src's only where dst has none. */
    for (uint32_t b = 0u; b < DEX_SPECIES_BYTES; b++) {
        uint8_t dst_has = (uint8_t)(dst[DEX_OFF_SHOWN + b] |
                                    dst[DEX_OFF_SHOWN + DEX_SPECIES_BYTES + b] |
                                    dst[DEX_OFF_SHOWN + (2u * DEX_SPECIES_BYTES) + b] |
                                    dst[DEX_OFF_SHOWN + (3u * DEX_SPECIES_BYTES) + b]);
        uint8_t fill = (uint8_t)(~dst_has);
        for (uint32_t k = 0u; k < 4u; k++) {
            uint32_t off = DEX_OFF_SHOWN + (k * DEX_SPECIES_BYTES) + b;
            dst[off] |= (uint8_t)(src[off] & fill);
        }
    }
    for (uint32_t i = 0u; i < (2u * DEX_FORM_BYTES); i++) {
        dst[DEX_OFF_SEEN_FRM + i] |= src[DEX_OFF_SEEN_FRM + i];
        dst[DEX_OFF_SHOWN_FRM + i] |= src[DEX_OFF_SHOWN_FRM + i];
    }
    for (uint32_t i = 0u; i < DEX_LANG_BYTES; i++) {
        dst[DEX_OFF_LANG + i] |= src[DEX_OFF_LANG + i];
    }
    uint32_t dst_spinda = 0u, src_spinda = 0u;
    memcpy(&dst_spinda, dst + DEX_OFF_SPINDA, 4u);
    memcpy(&src_spinda, src + DEX_OFF_SPINDA, 4u);
    if (dst_spinda == 0u && src_spinda != 0u) {
        memcpy(dst + DEX_OFF_SPINDA, &src_spinda, 4u);
    }
    return true;
}

void unwritten_save_after_iris(void)
{
    if (unwritten_is_bw1_era() || (sUnwrittenSave.header_flags & UNWRITTEN_HDR_FLAG_IRIS_CLEARED)) {
        return;
    }
    sUnwrittenSave.header_flags |= UNWRITTEN_HDR_FLAG_IRIS_CLEARED;
    if (sUnwrittenSave.campaign_stage == UNWRITTEN_STAGE_ACT1) {
        sUnwrittenSave.bw2_intro_pending = sUnwrittenSave.bw1_completed ? UNWRITTEN_SCENE_MEETING : UNWRITTEN_SCENE_MEMORIES;
    }
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

/* Keep the original Rosa digest address for existing saves. Verify
 * the entire checkpoint before replacing any live blocks. */
#define ROSA_BASE (UNWRITTEN_VAULT_SLOT_B_OFFSET + UNWRITTEN_VAULT_SLOT_SIZE)
#define ROSA_END UNWRITTEN_SAVE_TOTAL_BYTES

bool unwritten_rosa_checkpoint(void *data, uint32_t size, void *extra, uint32_t extra_size, bool restore)
{
    uint8_t digest[32], expected[32], chunk[1024];
    const uint32_t capacity = ROSA_END - ROSA_BASE - sizeof(digest);
    if (!data || !extra || !size || size > capacity || extra_size > capacity - size ||
        !sFlashRead || (!restore && !sFlashWrite)) {
        return false;
    }
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    bb2_sha256_update(&sha, &size, sizeof(size));
    if (!restore) {
        bb2_sha256_update(&sha, data, size);
        bb2_sha256_update(&sha, extra, extra_size);
        bb2_sha256_final(&sha, expected);
        if (!sFlashWrite(ROSA_BASE, data, size) || !sFlashWrite(ROSA_BASE + size, extra, extra_size) ||
            !sFlashWrite(ROSA_END - sizeof(expected), expected, sizeof(expected))) return false;
        bb2_sha256_init(&sha);
        bb2_sha256_update(&sha, &size, sizeof(size));
    }
    if (!sFlashRead(ROSA_END - sizeof(digest), digest, sizeof(digest))) return false;
    if (!restore && memcmp(expected, digest, sizeof(expected))) return false;
    memcpy(expected, digest, sizeof(expected));
    for (uint32_t pos = 0; pos < size + extra_size;) {
        uint32_t n = size + extra_size - pos;
        if (n > sizeof(chunk)) n = sizeof(chunk);
        if (!sFlashRead(ROSA_BASE + pos, chunk, n)) return false;
        bb2_sha256_update(&sha, chunk, n);
        pos += n;
    }
    bb2_sha256_final(&sha, digest);
    if (memcmp(digest, expected, sizeof(digest))) return false;
    return !restore || (sFlashRead(ROSA_BASE, data, size) && sFlashRead(ROSA_BASE + size, extra, extra_size));
}

bool unwritten_rosa_checkpoint_verify(uint32_t size, uint32_t extra_size)
{
    uint8_t digest[32], expected[32], chunk[1024];
    const uint32_t capacity = ROSA_END - ROSA_BASE - (uint32_t)sizeof(digest);
    if (!size || size > capacity || extra_size > capacity - size || !sFlashRead) {
        return false;
    }
    if (!sFlashRead(ROSA_END - (uint32_t)sizeof(expected), expected, (uint32_t)sizeof(expected))) {
        return false;
    }
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    bb2_sha256_update(&sha, &size, sizeof(size));
    for (uint32_t pos = 0u; pos < size + extra_size;) {
        uint32_t n = (size + extra_size) - pos;
        if (n > (uint32_t)sizeof(chunk)) {
            n = (uint32_t)sizeof(chunk);
        }
        if (!sFlashRead(ROSA_BASE + pos, chunk, n)) {
            return false;
        }
        bb2_sha256_update(&sha, chunk, n);
        pos += n;
    }
    bb2_sha256_final(&sha, digest);
    return memcmp(digest, expected, sizeof(digest)) == 0;
}

bool unwritten_rosa_checkpoint_read_slice(uint32_t offset, void *dst, uint32_t len)
{
    const uint32_t capacity = ROSA_END - ROSA_BASE - 32u;
    if (!dst || !sFlashRead || offset > capacity || len > capacity - offset) {
        return false;
    }
    if (len == 0u) {
        return true;
    }
    return sFlashRead(ROSA_BASE + offset, dst, len);
}

bool unwritten_save_is_bw2_intro_pending(void)
{
    if (!sUnwrittenSaveReady) {
        return false;
    }
    return sUnwrittenSave.bw2_intro_pending != 0u;
}

uint8_t unwritten_ending_for_answer(uint8_t answer)
{
    if (answer == UNWRITTEN_IDEOLOGY_NEGATED) return UNWRITTEN_ENDING_BOTH;
    uint16_t first = sUnwrittenSave.bw1_works[UNWRITTEN_BW1_WORK_IDEOLOGY - 0x4000u];
    if ((first != UNWRITTEN_IDEOLOGY_TRUTH && first != UNWRITTEN_IDEOLOGY_IDEALS) ||
        (answer != UNWRITTEN_IDEOLOGY_TRUTH && answer != UNWRITTEN_IDEOLOGY_IDEALS)) return UNWRITTEN_ENDING_NONE;
    return first == answer ? UNWRITTEN_ENDING_HILBERT : UNWRITTEN_ENDING_ROSA;
}

uint8_t unwritten_ending(void)
{
    return unwritten_save_is_true_ending() ? unwritten_ending_for_answer(sUnwrittenSave.bw1_ideology_choice) : UNWRITTEN_ENDING_NONE;
}

bool unwritten_reunited(void)
{
    if (!sUnwrittenSaveReady || sUnwrittenSave.bw2_intro_pending != 0u) {
        return false;
    }
    if (sUnwrittenSave.campaign_stage >= UNWRITTEN_STAGE_TRUE_ENDING) {
        return unwritten_ending() == UNWRITTEN_ENDING_BOTH || unwritten_ending() == UNWRITTEN_ENDING_NONE;
    }
    if (sUnwrittenSave.campaign_stage == UNWRITTEN_STAGE_ACT1) {
        return sReunion ||
               (sUnwrittenSave.bw1_completed != 0u &&
                (sUnwrittenSave.header_flags & UNWRITTEN_HDR_FLAG_IRIS_CLEARED) != 0u);
    }
    return false;
}

bool unwritten_vault1_is_claimable(void)
{
    if (!sUnwrittenSaveReady || sUnwrittenSave.bw2_intro_pending != 0u) {
        return false;
    }
    return unwritten_reunited() ||
           (sUnwrittenSave.bw1_completed != 0u &&
            sUnwrittenSave.campaign_stage >= UNWRITTEN_STAGE_ACT3_HILBERT_FOUND);
}

bool unwritten_partner_unlocked(void)
{
    if (!sUnwrittenSaveReady || sUnwrittenSave.bw2_intro_pending != 0u) {
        return false;
    }
    if (unwritten_reunited()) {
        return true;
    }
    /* Unlocked in the present era once Hilbert joins in the Power Plant (stage >= 4).
     * During constrained BW1 Return #2 (stage < TRUE_ENDING in BW1 era), control stays locked to Hilbert. */
    return sUnwrittenSave.campaign_stage >= UNWRITTEN_STAGE_ACT3_HILBERT_FOUND &&
           sUnwrittenSave.campaign_stage < UNWRITTEN_STAGE_TRUE_ENDING && !unwritten_is_bw1_era();
}

bool unwritten_can_switch_trainer_in_zone(uint16_t zone_id)
{
    if (!unwritten_partner_unlocked()) {
        return false;
    }
    /* Block manual SELECT switching inside pre-ending climax zones where the other protagonist
     * stands on-stage as a cutscene NPC (Ilex Forest z=1120) or only one protagonist is present
     * (Return #1 Giant Chasm z=604, Return #2 Accumula Plaza z=1677). */
    if (sUnwrittenSave.campaign_stage < UNWRITTEN_STAGE_TRUE_ENDING &&
        (zone_id == 1120u || zone_id == 604u || zone_id == 1677u)) {
        return false;
    }
    return true;
}

bool unwritten_can_switch_trainer(void)
{
    uint16_t zone_id = 0u;
#if defined(SDK_PORT_3DS)
    extern uint16_t unwritten_fracture_get_active_zone_id(void);
    zone_id = unwritten_fracture_get_active_zone_id();
#endif
    return unwritten_can_switch_trainer_in_zone(zone_id);
}

static bool unwritten_reunion_state_valid(void)
{
    return sUnwrittenSaveReady && memcmp(sUnwrittenSave.reunion.magic, "V3RE", 4u) == 0;
}

void unwritten_save_reset_reunion(void)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    memset(&sUnwrittenSave.reunion, 0, sizeof(sUnwrittenSave.reunion));
    memcpy(sUnwrittenSave.reunion.magic, "V3RE", 4u);
}

UnwrittenReunionState *unwritten_save_reunion(void)
{
    if (!unwritten_reunion_state_valid()) {
        /* Saves where Hilbert already joined at Dragon's Den keep him and go on from the lit shrine. */
        bool joined = sUnwrittenSaveReady && sUnwrittenSave.campaign_stage >= UNWRITTEN_STAGE_ACT3_HILBERT_FOUND;
        unwritten_save_reset_reunion();
        if (joined) {
            sUnwrittenSave.reunion.escape_phase = UNWRITTEN_ESCAPE_JOINED;
            sUnwrittenSave.reunion.chapter = UNWRITTEN_ACT3_CH_SHRINE_LIT;
        }
    }
    return &sUnwrittenSave.reunion;
}

bool unwritten_escape_active(void)
{
    return unwritten_reunion_state_valid() && sUnwrittenSave.reunion.escape_phase == UNWRITTEN_ESCAPE_ACTIVE;
}

uint8_t unwritten_save_get_act3_chapter(void)
{
    return unwritten_save_get_campaign_stage() >= UNWRITTEN_STAGE_ACT3_JOHTO ? unwritten_save_reunion()->chapter
                                                                   : (uint8_t)UNWRITTEN_ACT3_CH_START;
}

void unwritten_save_set_act3_chapter(uint8_t chapter)
{
    if (chapter <= UNWRITTEN_ACT3_CH_SHRINE_LIT) {
        unwritten_save_reunion()->chapter = chapter;
    }
}

uint32_t unwritten_save_park_base(void)
{
    return (sUnwrittenSave.vault_generation & 1u) ? UNWRITTEN_VAULT_SLOT_A_OFFSET : UNWRITTEN_VAULT_SLOT_B_OFFSET;
}

bool unwritten_playing_hilbert(void)
{
    if (unwritten_escape_active() || unwritten_partner_unlocked()) {
        return (sUnwrittenSave.header_flags & UNWRITTEN_HDR_FLAG_HILBERT) != 0u;
    }
    return unwritten_is_bw1_era();
}

bool unwritten_same_trainer_name(const uint16_t *a, const uint16_t *b)
{
    for (unsigned i = 0; i < 8; ++i) {
        bool end_a = !a[i] || a[i] == 0xffffu;
        bool end_b = !b[i] || b[i] == 0xffffu;
        if (end_a || end_b) return end_a && end_b;
        if (a[i] != b[i]) return false;
    }
    return true;
}

uint32_t unwritten_distinct_trainer_id(uint32_t id, uint32_t other)
{
    /* The trainer card and Pokémon summary show only the low half. */
    return (uint16_t)id == (uint16_t)other ? id ^ 1u : id;
}

void unwritten_set_partner(const void *info, uint8_t accent)
{
    memcpy(sUnwrittenSave.partner, info, sizeof(sUnwrittenSave.partner));
    sUnwrittenSave.header_flags = (uint16_t)((sUnwrittenSave.header_flags & ~UNWRITTEN_HDR_PARTNER_ACCENT_MASK) |
                                        UNWRITTEN_HDR_FLAG_PARTNER | ((uint32_t)accent << UNWRITTEN_HDR_PARTNER_ACCENT_SHIFT));
}

uint8_t unwritten_swap_partner(void *info, uint8_t accent)
{
    uint8_t old[sizeof(sUnwrittenSave.partner)];
    memcpy(old, info, sizeof(old));
    memcpy(info, sUnwrittenSave.partner, sizeof(old));
    uint8_t incoming = (uint8_t)(sUnwrittenSave.header_flags >> UNWRITTEN_HDR_PARTNER_ACCENT_SHIFT);
    unwritten_set_partner(old, accent);
    sUnwrittenSave.header_flags ^= UNWRITTEN_HDR_FLAG_HILBERT;
    return incoming;
}

void unwritten_store_events(const void *events)
{
    memcpy(sUnwrittenSave.other_events, events, sizeof(sUnwrittenSave.other_events));
}

/* Fly rebuilds actors and zone state. Keep the inactive script block in
 * UNWR so that only a normal save commits either side of a crossing. */
void unwritten_cross_time(void *events, uint8_t cap)
{
    bool past = unwritten_is_bw1_era();
    if (!past) sUnwrittenSave.return_cap = cap;
    uint8_t *live = events;
    for (size_t i = 0; i < sizeof(sUnwrittenSave.other_events); ++i) {
        uint8_t old = live[i];
        live[i] = sUnwrittenSave.other_events[i];
        sUnwrittenSave.other_events[i] = old;
    }
    unwritten_set_active_era(past ? UNWRITTEN_ERA_BW2 : UNWRITTEN_ERA_BW1);
}

void unwritten_save_reset_parked_daily(size_t flags, uint16_t first, uint16_t last, size_t respawn)
{
    for (uint16_t flag = first; flag <= last; ++flag)
        sUnwrittenSave.other_events[flags + flag / 8u] &= (uint8_t)~(1u << (flag & 7u));
    sUnwrittenSave.other_events[respawn] = 1u;
}

bool unwritten_save_take_reunion(void)
{
    bool pending = sReunion;
    sReunion = false;
    return pending;
}

void unwritten_save_clear_bw2_intro_pending(void)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    bool allow_legacy_reunion = (sUnwrittenSave.campaign_stage == UNWRITTEN_STAGE_ACT1) ||
                                (sUnwrittenSave.campaign_stage >= UNWRITTEN_STAGE_TRUE_ENDING);
    sReunion = allow_legacy_reunion &&
               (sUnwrittenSave.bw2_intro_pending == UNWRITTEN_SCENE_RETURN ||
                sUnwrittenSave.bw2_intro_pending == UNWRITTEN_SCENE_MEETING);
    if (sUnwrittenSave.bw2_intro_pending == UNWRITTEN_SCENE_MEMORIES) {
        sUnwrittenSave.header_flags |= UNWRITTEN_HDR_FLAG_HILBERT;
    } else if (sUnwrittenSave.bw2_intro_pending != UNWRITTEN_SCENE_NONE) {
        sUnwrittenSave.header_flags &= (uint16_t)~UNWRITTEN_HDR_FLAG_HILBERT;
    }
    sUnwrittenSave.bw2_intro_pending = 0u;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

void unwritten_static_on_flag_set(uint16_t flag, bool is_bw1_era)
{
    if (!sUnwrittenSaveReady || !is_bw1_era) {
        return;
    }
    /* Only Unwritten's dedicated BW1 shrine flags (0x0B08..0x0B1F, set strictly on BATTLE_RESULT_CAPTURE
     * in unwritten_bw1_statics.c) may mark caught_statics via FlagSet. Vanilla NPC hide flags (bits 0..7, 32)
     * are initialized on Frame 1 by PlayerInitSetup and also toggled on KO/flee, so they are tracked
     * strictly on real capture via unwritten_static_on_species_captured(). */
    uint16_t norm = flag;
    if (norm >= UNWRITTEN_BW1_FLAG_BASE && norm < (UNWRITTEN_BW1_FLAG_BASE + UNWRITTEN_BW1_FLAG_COUNT)) {
        norm = (uint16_t)(norm - UNWRITTEN_BW1_FLAG_BASE);
    }
    if (norm < 0x0B08u || norm > 0x0B1Fu) {
        return;
    }
    for (size_t i = 0u; i < (sizeof(kLinkedStatics) / sizeof(kLinkedStatics[0])); i++) {
        if (kLinkedStatics[i].bw1_flag == norm) {
            sUnwrittenSave.caught_statics |= (1ull << kLinkedStatics[i].bit);
            return;
        }
    }
}

void unwritten_static_on_species_captured(uint16_t species_id, uint8_t form, bool is_static_battle)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    /* Guard regional variants (e.g. Johto Galarian Articuno/Zapdos form=1) from suppressing Kanto form=0 statics. */
    if (species_id == 0u || form != 0u) {
        return;
    }
    for (size_t i = 0u; i < (sizeof(kLinkedStatics) / sizeof(kLinkedStatics[0])); i++) {
        if (kLinkedStatics[i].species_id == species_id) {
            if (kLinkedStatics[i].require_static != 0u && !is_static_battle) {
                return;
            }
            sUnwrittenSave.caught_statics |= (1ull << kLinkedStatics[i].bit);
            return;
        }
    }
}

/* Unwritten curated overworld static suppression: retires the original quest actors,
 * suppresses the duplicate Celebi encounter, and clears Gen 6-9/Paradox/Ultra Beast/Tapu clutter
 * without modifying Vol. II data. */
static const uint16_t kUnwrittenSuppressedBw2Flags[] = {
    /* Retired Vol. II encounters and duplicate Galarian birds */
    0x3109u, 0x30E3u, 0x314Du, 0x3174u, 0x31F0u,
    0x3FDCu, 0x3FDBu, 0x3FD8u,
    /* Pinwheel Celebi duplicate (Celebi joins on Continue after the true ending) */
    0x3150u,
    /* Unova Gen 6-9 / Ultra Beast / Tapu / out-of-region clutter */
    0x312Du, 0x312Eu, 0x3132u, 0x3135u, 0x3138u, 0x313Bu,
    0x319Au, 0x314Eu, 0x3185u, 0x317Eu, 0x317Fu, 0x3180u,
    0x3158u, 0x317Cu, 0x3182u, 0x3187u, 0x3181u, 0x3184u,
    0x318Bu, 0x317Bu, 0x317Du, 0x3186u, 0x319Du, 0x3196u,
    0x3173u, 0x31A0u, 0x3189u, 0x3183u, 0x31B9u, 0x30ECu,
    0x3199u, 0x3177u, 0x30E1u, 0x3144u, 0x314Au, 0x30F4u,
    0x3154u,
    /* Johto Paradox / Gen 6-9 / out-of-region clutter */
    0x3FEFu, 0x3FEEu, 0x3FF1u, 0x3FF2u, 0x3FC9u, 0x3FECu,
    0x3FEBu, 0x3FEDu, 0x3FF0u, 0x3FA8u, 0x3FD3u, 0x3FEAu,
    0x3FDEu, 0x3FDDu, 0x3FF9u, 0x3FF7u, 0x3FE0u, 0x3FF4u,
    0x3FF3u,
    /* Out-of-lore cameos removed in Unwritten (Leon, Diantha, Johto Team Flare, Kalos AZ, Alola/Ultra Space, Galactic/Distortion World) */
    0x316Au, 0x3E60u,
    0x3FC1u, 0x3FC2u, 0x3FC3u, 0x3FC4u, 0x3FC5u, 0x3FD0u, 0x3FD1u,
    0x3F7Au, 0x3FB2u, 0x35B7u, /* Team Flare Slowpoke Well, Mahogany HQ, and Goldenrod Radio Tower grunts */
    0x3FE1u, 0x3FE2u, 0x3FE3u, /* Ecruteak City AZ & Eternal Floette */
    0x310Eu, 0x310Fu, 0x3110u, 0x3112u, 0x3114u, 0x3115u, 0x3116u, 0x3117u, 0x3118u,
    0x311Bu, 0x311Cu, 0x311Du, 0x311Eu, 0x311Fu, 0x3120u, 0x3121u, 0x3122u, 0x3123u,
    0x3124u, 0x3125u, 0x3126u, 0x3127u, 0x3128u, 0x3129u, 0x312Au, 0x312Bu, 0x312Cu, 0x3130u, /* Alola / Ultra Space arc & Cosmog/Poipole */
    0x30E6u, 0x30E7u, 0x30EBu, 0x313Fu, 0x3151u, 0x3152u, 0x3153u, 0x3155u, /* Team Galactic & Distortion World Cyrus */
};

/* High-level Johto Legends gated cleanly to Postgame (stage >= 6). */
static const uint16_t kUnwrittenPostgameOnlyBw2Flags[] = {
    0x3FD2u, /* Raikou */
    0x3FDFu, /* Entei */
    0x36A1u, /* Suicune */
    0x3FD9u, /* Ho-Oh */
    0x3643u, /* Lugia */
    0x3FE4u, 0x36DCu, 0x3FE9u, /* Sinjoh Ruins Arceus */
};

static bool unwritten_u16_in_list(uint16_t val, const uint16_t *arr, size_t count)
{
    for (size_t i = 0u; i < count; ++i) {
        if (arr[i] == val) {
            return true;
        }
    }
    return false;
}

bool unwritten_static_is_flag_suppressed(uint16_t flag, bool is_bw1_era)
{
    if (!sUnwrittenSaveReady) {
        return false;
    }
    uint16_t norm = flag;
    if (is_bw1_era && norm >= UNWRITTEN_BW1_FLAG_BASE && norm < (UNWRITTEN_BW1_FLAG_BASE + UNWRITTEN_BW1_FLAG_COUNT)) {
        norm = (uint16_t)(norm - UNWRITTEN_BW1_FLAG_BASE);
    }
    if (!is_bw1_era) {
        /* Kanto town visits, the map switch and Vermilion locks are live during the story. */
        if (norm >= 0x3EC0u && norm <= 0x3ECBu) {
            return false;
        }
        /* Unwritten field actors use independent capture flags after the true ending. */
        if (norm >= 0x3E80u && norm <= 0x3EFFu) {
            return norm == 0x3EFFu || sUnwrittenSave.campaign_stage < UNWRITTEN_STAGE_TRUE_ENDING;
        }
        if (unwritten_u16_in_list(norm, kUnwrittenSuppressedBw2Flags, sizeof(kUnwrittenSuppressedBw2Flags) / sizeof(kUnwrittenSuppressedBw2Flags[0]))) {
            return true;
        }
        /* Ho-Oh is caught during Act III, on the Bell Tower's roof. */
        if (norm == 0x3FD9u && unwritten_save_get_act3_chapter() == UNWRITTEN_ACT3_CH_KIDNAPPED) {
            return false;
        }
        if (sUnwrittenSave.campaign_stage < UNWRITTEN_STAGE_TRUE_ENDING &&
            unwritten_u16_in_list(norm, kUnwrittenPostgameOnlyBw2Flags, sizeof(kUnwrittenPostgameOnlyBw2Flags) / sizeof(kUnwrittenPostgameOnlyBw2Flags[0]))) {
            return true;
        }
    } else {
        /* Removed non-Unova / Kanto Act I shrine flags (bits 8, 9, 10, 11, 13). */
        if (norm == 0x0B08u || norm == 0x0B09u || norm == 0x0B0Au || norm == 0x0B0Bu || norm == 0x0B0Du) {
            return true;
        }
    }
    for (size_t i = 0u; i < (sizeof(kLinkedStatics) / sizeof(kLinkedStatics[0])); i++) {
        uint16_t target = is_bw1_era ? kLinkedStatics[i].bw1_flag : kLinkedStatics[i].bw2_flag;
        if (target != 0u && norm == target) {
            /* The automatic timeskip leaves eastern Unova shrines to Rosa. */
            if (!is_bw1_era && !kLinkedStatics[i].require_static && !kLinkedStatics[i].bw1_requires_clear) {
                return true;
            }
            if ((sUnwrittenSave.caught_statics & (1ull << kLinkedStatics[i].bit)) != 0ull) {
                return true;
            }
            if (is_bw1_era) {
                if (kLinkedStatics[i].bw1_requires_clear != 0u) {
                    return true;
                }
                if (kLinkedStatics[i].bw1_min_badges != 0u && unwritten_bw1_badge_count() < kLinkedStatics[i].bw1_min_badges) {
                    return true;
                }
                /* Keldeo (bit 12, Moor of Icirrus) requires all three Swords of Justice (bits 0..2). */
                if (kLinkedStatics[i].bit == 12u && (sUnwrittenSave.caught_statics & 0x7ull) != 0x7ull) {
                    return true;
                }
            }
            return false;
        }
    }
    return false;
}

bool unwritten_static_is_bit_caught(uint8_t bit)
{
    if (!sUnwrittenSaveReady || bit >= 64u) {
        return false;
    }
    return (sUnwrittenSave.caught_statics & (1ull << bit)) != 0ull;
}

uint64_t unwritten_static_get_mask(void)
{
    if (!sUnwrittenSaveReady) {
        return 0ull;
    }
    return sUnwrittenSave.caught_statics;
}

bool unwritten_save_is_bw1_mega_ring_claimed(void)
{
    if (!sUnwrittenSaveReady) {
        return false;
    }
    return sUnwrittenSave.bw1_mega_ring_claimed != 0u;
}

void unwritten_save_mark_bw1_mega_ring_claimed(void)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    sUnwrittenSave.bw1_mega_ring_claimed = 1u;
}

bool unwritten_save_is_bw1_liberty_pass_claimed(void)
{
    return sUnwrittenSaveReady && ((sUnwrittenSave.header_flags & UNWRITTEN_HDR_FLAG_BW1_LIBERTY_PASS) != 0u);
}

void unwritten_save_mark_bw1_liberty_pass_claimed(void)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    sUnwrittenSave.header_flags |= UNWRITTEN_HDR_FLAG_BW1_LIBERTY_PASS;
}

bool unwritten_save_is_bw1_e4_cleared(void)
{
    return sUnwrittenSaveReady && ((sUnwrittenSave.header_flags & UNWRITTEN_HDR_FLAG_BW1_E4_CLEARED) != 0u);
}

void unwritten_save_mark_bw1_e4_member_defeated(uint16_t e4_bit)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    sUnwrittenSave.header_flags |= e4_bit;
    if ((sUnwrittenSave.header_flags & UNWRITTEN_HDR_FLAG_E4_ALL_MASK) == UNWRITTEN_HDR_FLAG_E4_ALL_MASK) {
        sUnwrittenSave.header_flags |= UNWRITTEN_HDR_FLAG_BW1_E4_CLEARED;
    }
}

void unwritten_save_mark_bw1_completed(uint8_t gender, uint8_t starter, const uint16_t *player_name_u16)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    bool returning_to_rosa = (sUnwrittenSave.header_flags & UNWRITTEN_HDR_FLAG_IRIS_CLEARED) != 0u ||
                             sUnwrittenSave.act2_fracture_vault_active != 0u ||
                             sUnwrittenSave.campaign_stage == UNWRITTEN_STAGE_ACT2_FRACTURED;
    sUnwrittenSave.bw1_completed = 1u;
    sUnwrittenSave.bw2_intro_pending = returning_to_rosa
        ? UNWRITTEN_SCENE_RETURN : UNWRITTEN_SCENE_TWO_YEARS_LATER;
    sUnwrittenSave.bw1_gender = gender;
    sUnwrittenSave.bw1_starter = starter;
    sUnwrittenSave.memory_link_flags = 0xFFFFFFFFu;
    if (player_name_u16 != NULL) {
        memset(sUnwrittenSave.bw1_player_name, 0, sizeof(sUnwrittenSave.bw1_player_name));
        for (size_t i = 0u; i < UNWRITTEN_PLAYER_NAME_MAX - 1u; i++) {
            sUnwrittenSave.bw1_player_name[i] = player_name_u16[i];
            if (player_name_u16[i] == 0xFFFFu || player_name_u16[i] == 0u) {
                break;
            }
        }
    }
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

uint16_t unwritten_save_get_vault_claimed_count(void)
{
    return sUnwrittenSaveReady ? sUnwrittenSave.vault_claimed_count : 0u;
}

void unwritten_save_set_vault_claimed_count(uint16_t count)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    sUnwrittenSave.vault_claimed_count = count;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

void unwritten_save_record_bw1_mega_stone(uint16_t item_id)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    if (item_id == 0u) {
        return;
    }
    for (uint8_t i = 0u; i < sUnwrittenSave.bw1_mega_stone_count && i < UNWRITTEN_BW1_MEGA_STONE_MAX; i++) {
        if (sUnwrittenSave.bw1_mega_stones[i] == item_id) {
            return;
        }
    }
    if (sUnwrittenSave.bw1_mega_stone_count < UNWRITTEN_BW1_MEGA_STONE_MAX) {
        sUnwrittenSave.bw1_mega_stones[sUnwrittenSave.bw1_mega_stone_count++] = item_id;
    }
}

uint8_t unwritten_save_get_bw1_mega_stone_count(void)
{
    if (!sUnwrittenSaveReady) {
        return 0u;
    }
    return sUnwrittenSave.bw1_mega_stone_count;
}

uint16_t unwritten_save_get_bw1_mega_stone(uint8_t idx)
{
    if (!sUnwrittenSaveReady || idx >= sUnwrittenSave.bw1_mega_stone_count || idx >= UNWRITTEN_BW1_MEGA_STONE_MAX) {
        return 0u;
    }
    return sUnwrittenSave.bw1_mega_stones[idx];
}

uint8_t *unwritten_event_work_get_flag_byte(uint16_t flag, uint8_t *out_bit_shift)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    if (flag >= UNWRITTEN_BW1_FLAG_BASE && flag < (UNWRITTEN_BW1_FLAG_BASE + UNWRITTEN_BW1_FLAG_COUNT)) {
        uint16_t idx = (uint16_t)(flag - UNWRITTEN_BW1_FLAG_BASE);
        if (out_bit_shift != NULL) {
            *out_bit_shift = (uint8_t)(idx & 7u);
        }
        return &sUnwrittenSave.bw1_flags[idx >> 3];
    }
    if (sUnwrittenSave.active_era == UNWRITTEN_ERA_BW1 && flag >= 0x0064u && flag < UNWRITTEN_BW1_FLAG_COUNT) {
        if (out_bit_shift != NULL) {
            *out_bit_shift = (uint8_t)(flag & 7u);
        }
        return &sUnwrittenSave.bw1_flags[flag >> 3];
    }
    return NULL;
}

uint16_t *unwritten_event_work_get_work_ptr(uint16_t work)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    if (work == UNWRITTEN_WORK_CAMPAIGN_STAGE) {
        sUnwrittenVirtualWorkStage = (uint16_t)unwritten_save_get_campaign_stage();
        return &sUnwrittenVirtualWorkStage;
    }
    if (work == UNWRITTEN_WORK_IDEOLOGY_CHOICE) {
        sUnwrittenVirtualWorkIdeology = (uint16_t)unwritten_save_get_ideology_choice();
        return &sUnwrittenVirtualWorkIdeology;
    }
    if (work == UNWRITTEN_WORK_STORY_ACTION) {
        return &sUnwrittenVirtualWorkActionResult;
    }
    if (work == UNWRITTEN_WORK_PLAYING_HILBERT) {
        sUnwrittenVirtualWorkPlayingHilbert = unwritten_playing_hilbert() ? 1u : 0u;
        return &sUnwrittenVirtualWorkPlayingHilbert;
    }
    if (work == UNWRITTEN_WORK_DRAGON_PARADOX) {
        sUnwrittenVirtualWorkDragonParadox = unwritten_save_has_dragon_paradox() ? 1u : 0u;
        return &sUnwrittenVirtualWorkDragonParadox;
    }
    if (work == UNWRITTEN_WORK_BW1_IDEOLOGY) {
        uint16_t raw = sUnwrittenSave.bw1_works[UNWRITTEN_BW1_WORK_IDEOLOGY - 0x4000u];
        if (raw != UNWRITTEN_IDEOLOGY_TRUTH && raw != UNWRITTEN_IDEOLOGY_IDEALS) {
            uint8_t cur = unwritten_save_get_ideology_choice();
            raw = (cur == UNWRITTEN_IDEOLOGY_TRUTH || cur == UNWRITTEN_IDEOLOGY_IDEALS) ? (uint16_t)cur : 0u;
        }
        sUnwrittenVirtualWorkBw1Ideology = raw;
        return &sUnwrittenVirtualWorkBw1Ideology;
    }
    if (work == UNWRITTEN_WORK_ACT3_CHAPTER) {
        sUnwrittenVirtualWorkAct3Chapter = (uint16_t)unwritten_save_get_act3_chapter();
        return &sUnwrittenVirtualWorkAct3Chapter;
    }
    if (work >= UNWRITTEN_BW1_WORK_BASE && work < (UNWRITTEN_BW1_WORK_BASE + UNWRITTEN_BW1_WORK_COUNT)) {
        return &sUnwrittenSave.bw1_works[work - UNWRITTEN_BW1_WORK_BASE];
    }
    if (sUnwrittenSave.active_era == UNWRITTEN_ERA_BW1 && work >= 0x4020u && work < (0x4000u + UNWRITTEN_BW1_WORK_COUNT)) {
        return &sUnwrittenSave.bw1_works[work - 0x4000u];
    }
    return NULL;
}

bool unwritten_bw1_badge_get(uint8_t idx)
{
    if (!sUnwrittenSaveReady || idx >= 8u) {
        return false;
    }
    return (sUnwrittenSave.bw1_badges & (uint8_t)(1u << idx)) != 0u;
}

void unwritten_bw1_badge_set(uint8_t idx)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    if (idx < 8u) {
        sUnwrittenSave.bw1_badges |= (uint8_t)(1u << idx);
    }
}

uint8_t unwritten_bw1_badge_count(void)
{
    if (!sUnwrittenSaveReady) {
        return 0u;
    }
    uint8_t n = 0u;
    for (uint8_t i = 0u; i < 8u; i++) {
        if (sUnwrittenSave.bw1_badges & (uint8_t)(1u << i)) {
            n++;
        }
    }
    return n;
}

const UnwrittenSaveState *unwritten_save_get_state(void)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    return &sUnwrittenSave;
}

void unwritten_timeskip_archive_bw1_team(const uint8_t *raw_mons, uint8_t count,
                                    uint8_t gender, uint8_t starter,
                                    const uint16_t *player_name_u16)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    if (count > UNWRITTEN_LEGACY_BOX_MAX_MONS) {
        count = UNWRITTEN_LEGACY_BOX_MAX_MONS;
    }
    sUnwrittenSave.legacy_box_count = count;
    if (raw_mons != NULL && count > 0u) {
        memcpy(sUnwrittenSave.legacy_box_mons, raw_mons, (size_t)count * UNWRITTEN_PARTY_MON_RAW_BYTES);
    }
    sUnwrittenSave.bw1_gender = gender;
    sUnwrittenSave.bw1_starter = starter;
    memset(sUnwrittenSave.bw1_player_name, 0, sizeof(sUnwrittenSave.bw1_player_name));
    if (player_name_u16 != NULL) {
        for (size_t i = 0u; i < 8u; i++) {
            sUnwrittenSave.bw1_player_name[i] = player_name_u16[i];
        }
    }
    bool returning_to_rosa = (sUnwrittenSave.header_flags & UNWRITTEN_HDR_FLAG_IRIS_CLEARED) != 0u ||
                             sUnwrittenSave.act2_fracture_vault_active != 0u ||
                             sUnwrittenSave.campaign_stage == UNWRITTEN_STAGE_ACT2_FRACTURED;
    sUnwrittenSave.bw1_completed = 1u;
    sUnwrittenSave.bw2_intro_pending = returning_to_rosa
        ? UNWRITTEN_SCENE_RETURN : UNWRITTEN_SCENE_TWO_YEARS_LATER;
    sUnwrittenSave.memory_link_flags = 0xFFFFFFFFu;
    sUnwrittenSave.active_era = UNWRITTEN_ERA_BW2;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}

bool unwritten_legacy_box_has_unclaimed_team(void)
{
    if (!sUnwrittenSaveReady) {
        return false;
    }
    return sUnwrittenSave.bw1_completed != 0u &&
           sUnwrittenSave.vault_unlocked == 0u &&
           (sUnwrittenSave.vault_mon_count > 0u || sUnwrittenSave.legacy_box_count > 0u);
}

void unwritten_legacy_box_mark_claimed(void)
{
    if (!sUnwrittenSaveReady) {
        unwritten_save_reset_all();
    }
    sUnwrittenSave.vault_unlocked = 1u;
    sUnwrittenSave.legacy_box_unlocked = 1u;
    unwritten_compute_sha256(&sUnwrittenSave, sUnwrittenSave.sha256);
}
