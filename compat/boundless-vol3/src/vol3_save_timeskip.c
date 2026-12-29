#include "vol3_save_timeskip.h"
#include "bb2_sha256.h"
#ifdef SDK_PORT_3DS
#include "system/save_data/save_data_box.h"
_Static_assert(sizeof(DayCareSave) == VOL3_DAYCARE_BYTES, "Solaceon slot size");
#endif

#include <stddef.h>
#include <string.h>

#ifndef NULL
#define NULL ((void *)0)
#endif

_Static_assert(sizeof(Vol3SaveState) <= VOL3_FLASH_COMMIT_OFFSET,
               "Vol3SaveState must fit inside 8 KiB native Vol. 3 flash slot");
_Static_assert(offsetof(Vol3SaveState, sha256) == 2948u,
               "Vol3SaveState sha256 offset must stay 2948 for save_factory.py and vol3-binding.ts");
_Static_assert(offsetof(Vol3SaveState, reunion) == 2812u &&
               sizeof(((Vol3SaveState *)0)->reunion) <= 2948u - 2812u,
               "Vol3ReunionState must stay inside the old showcase party's bytes");
_Static_assert(sizeof(Vol3VaultHeader) == VOL3_VAULT_HEADER_SIZE,
               "Vol3VaultHeader must be exactly 64 bytes");
_Static_assert((VOL3_VAULT_HEADER_SIZE + (VOL3_VAULT_MAX_MONS * VOL3_BOX_MON_RAW_BYTES)) <= VOL3_VAULT_COMMIT_OFFSET,
               "Full 40-box + 6-party vault must fit inside 256 KiB V3PC flash slot");
_Static_assert(sizeof(Vol3DexSnapshotHeader) == VOL3_DEX_HEADER_SIZE,
               "Vol3DexSnapshotHeader must be exactly 64 bytes");
_Static_assert((VOL3_VAULT_SLOT_A_OFFSET + VOL3_VAULT_HEADER_SIZE +
                (VOL3_VAULT_MAX_MONS * VOL3_BOX_MON_RAW_BYTES)) <= VOL3_DEX_SLOT_ACT1_OFFSET,
               "Act I Pokédex snapshot must not overlap V3PC Vault Slot A payload");
_Static_assert((VOL3_DEX_SLOT_ACT1_OFFSET + VOL3_DEX_SNAPSHOT_SLOT_SIZE) <= VOL3_DEX_SLOT_ACT2_OFFSET,
               "Act I and Act II Pokédex snapshots must not overlap");
_Static_assert((VOL3_DEX_SLOT_ACT2_OFFSET + VOL3_DEX_SNAPSHOT_SLOT_SIZE) <= VOL3_BAG_SNAPSHOT_ACT1_OFFSET,
               "Act II Pokédex snapshot and Act I Bag snapshot must not overlap");
_Static_assert((VOL3_BAG_SNAPSHOT_ACT1_OFFSET + VOL3_BAG_SNAPSHOT_SLOT_SIZE) <=
               (VOL3_VAULT_SLOT_A_OFFSET + VOL3_VAULT_COMMIT_OFFSET),
               "Act I Bag snapshot must stay below V3PC Vault Slot A commit marker");

static const uint8_t kVol3CommitMarker[VOL3_FLASH_COMMIT_SIZE] = {
    'V', 'O', 'L', '3', '-', 'C', 'O', 'M', 'M', 'I', 'T', '-', 'v', '3', '!', '!'
};

static const uint8_t kVol3VaultCommitMarker[VOL3_FLASH_COMMIT_SIZE] = {
    'V', '3', 'P', 'C', '-', 'C', 'O', 'M', 'M', 'I', 'T', '-', 'v', '1', '!', '!'
};

/* Cross-era linked static encounter flags (exact parity with data/vol3/statics.json). */
typedef struct {
    uint8_t  bit;
    uint16_t species_id;
    uint16_t bw1_flag;
    uint16_t bw2_flag;
    uint8_t  bw1_min_badges;
    uint8_t  bw1_requires_clear;
    uint8_t  require_static; /* 1 for non-legendaries (Volcarona, Musharna) that also appear wild */
} Vol3LinkedStatic;

static const Vol3LinkedStatic kLinkedStatics[] = {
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

static Vol3SaveState sVol3Save;
typedef struct {
    Vol3WatchData watch;
    Vol3PoffinCase poffins;
    Vol3BerryPlot plots[VOL3_SINNOH_BERRY_COUNT];
#ifdef SDK_PORT_3DS
    DayCareSave daycare;
#else
    uint32_t daycare[VOL3_DAYCARE_BYTES / 4];
#endif
    Vol3HallRecord hall[2];
    Vol3FrontierRest rest;
} SinnohData;

static SinnohData sSinnoh;
_Static_assert(offsetof(SinnohData, plots) == 772 && offsetof(SinnohData, daycare) == 2188 &&
               offsetof(SinnohData, hall) == 2656 && offsetof(SinnohData, rest) == 5072 &&
               sizeof(Vol3FrontierRest) == 96 && sizeof(SinnohData) == 5168, "Sinnoh save binding size");
_Static_assert(sizeof(Vol3WatchData) == 168 && sizeof(Vol3SaveState) <= VOL3_FRONTIER_DATA_OFFSET &&
               VOL3_FRONTIER_DATA_OFFSET + sizeof(SinnohData) == VOL3_FLASH_COMMIT_OFFSET &&
               sizeof(Vol3SaveState) + sizeof(SinnohData) + 32 <= VOL3_FLASH_SLOT_SIZE &&
               offsetof(Vol3SaveState, bw1_works) + 31 * sizeof(uint16_t) == 566,
               "Poketch slot must agree with save_factory.py and vol3-binding.ts");

#define WATCH_FORMAT 0x5057u
#define POFFIN_FORMAT 0x5058u
#define GARDEN_FORMAT 0x5059u
#define DAYCARE_FORMAT 0x505Au
#define HALL_FORMAT 0x505Bu
#define FRONTIER_FORMAT 0x505Cu

/* Only the extended format uses the gap before 0xC00. Legacy banks keep
 * their original offsets until a challenge is saved in that bank. */
static size_t sinnoh_offset(const Vol3SaveState *st)
{
    return st->bw1_works[31] == FRONTIER_FORMAT ? VOL3_FRONTIER_DATA_OFFSET : VOL3_POKETCH_OFFSET;
}

static size_t sinnoh_size(const Vol3SaveState *st)
{
    switch (st->bw1_works[31]) {
    case WATCH_FORMAT: return sizeof(Vol3WatchData);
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
_Static_assert(4 + (VOL3_SINNOH_BERRY_COUNT + 7) / 8 <= TOWER_OFFSET &&
               TOWER_OFFSET + 4 + sizeof(Vol3TowerRecords) <= sizeof(sSinnoh.watch.pixels),
               "Tower records must fit the unused part of the drawing pad");

Vol3TowerRecords vol3_tower_records(void)
{
    Vol3TowerRecords records = {0};
    const uint8_t *src = sSinnoh.watch.pixels + TOWER_OFFSET;
    if (sinnoh_size(&sVol3Save) && !memcmp(src, "TWR1", 4))
        memcpy(&records, src + 4, sizeof(records));
    return records;
}

void vol3_tower_store(const Vol3TowerRecords *records)
{
    if (!sinnoh_size(&sVol3Save)) sVol3Save.bw1_works[31] = WATCH_FORMAT;
    uint8_t *dst = sSinnoh.watch.pixels + TOWER_OFFSET;
    memcpy(dst, "TWR1", 4);
    memcpy(dst + 4, records, sizeof(*records));
}

#define FACTORY_OFFSET (TOWER_OFFSET + 4 + sizeof(Vol3TowerRecords))
_Static_assert(FACTORY_OFFSET + 4 + 4 * sizeof(Vol3FactoryRecord) <= sizeof(sSinnoh.watch.pixels),
               "Factory records must fit after Tower records");

Vol3FactoryRecord vol3_factory_record(unsigned mode)
{
    Vol3FactoryRecord record = {0};
    const uint8_t *src = sSinnoh.watch.pixels + FACTORY_OFFSET;
    if (mode < 4 && sinnoh_size(&sVol3Save) && !memcmp(src, "FAC1", 4))
        memcpy(&record, src + 4 + mode * sizeof(record), sizeof(record));
    return record;
}

void vol3_factory_store(unsigned mode, Vol3FactoryRecord record)
{
    if (mode >= 4) return;
    if (!sinnoh_size(&sVol3Save)) sVol3Save.bw1_works[31] = WATCH_FORMAT;
    uint8_t *dst = sSinnoh.watch.pixels + FACTORY_OFFSET;
    if (memcmp(dst, "FAC1", 4)) {
        memcpy(dst, "FAC1", 4);
        memset(dst + 4, 0, 4 * sizeof(record));
    }
    memcpy(dst + 4 + mode * sizeof(record), &record, sizeof(record));
}

#define FRONTIER_OFFSET (FACTORY_OFFSET + 4 + 4 * sizeof(Vol3FactoryRecord))
typedef struct {
    Vol3CastleRecord castle[2];
    Vol3ArcadeRecord arcade[2];
} FrontierRecords;
_Static_assert(sizeof(FrontierRecords) == 28 &&
               FRONTIER_OFFSET + 4 + sizeof(FrontierRecords) <= sizeof(sSinnoh.watch.pixels),
               "Castle and Arcade records must fit after Factory records");

static FrontierRecords frontier_records(void)
{
    FrontierRecords records = {0};
    const uint8_t *src = sSinnoh.watch.pixels + FRONTIER_OFFSET;
    if (sinnoh_size(&sVol3Save) && !memcmp(src, "FRT1", 4))
        memcpy(&records, src + 4, sizeof(records));
    return records;
}

static void store_frontier(const FrontierRecords *records)
{
    if (!sinnoh_size(&sVol3Save)) sVol3Save.bw1_works[31] = WATCH_FORMAT;
    uint8_t *dst = sSinnoh.watch.pixels + FRONTIER_OFFSET;
    memcpy(dst, "FRT1", 4);
    memcpy(dst + 4, records, sizeof(*records));
}

Vol3CastleRecord vol3_castle_record(unsigned mode)
{
    return mode < 2 ? frontier_records().castle[mode] : (Vol3CastleRecord){0};
}

void vol3_castle_store(unsigned mode, Vol3CastleRecord record)
{
    if (mode >= 2) return;
    FrontierRecords records = frontier_records();
    records.castle[mode] = record;
    store_frontier(&records);
}

Vol3ArcadeRecord vol3_arcade_record(unsigned mode)
{
    return mode < 2 ? frontier_records().arcade[mode] : (Vol3ArcadeRecord){0};
}

void vol3_arcade_store(unsigned mode, Vol3ArcadeRecord record)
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

bool vol3_sinnoh_npc_get(unsigned bit)
{
    const uint8_t *src = sSinnoh.watch.pixels + NPC_OFFSET;
    return bit < 160 && sinnoh_size(&sVol3Save) && !memcmp(src, "NPC1", 4) &&
           (src[4 + bit / 8] & (1u << (bit % 8)));
}

bool vol3_sinnoh_npc_set(unsigned bit)
{
    if (bit >= 160) return false;
    uint8_t *dst = sSinnoh.watch.pixels + NPC_OFFSET;
    if (!sinnoh_size(&sVol3Save) || memcmp(dst, "NPC1", 4)) {
        if (!sinnoh_size(&sVol3Save)) sVol3Save.bw1_works[31] = WATCH_FORMAT;
        memcpy(dst, "NPC1", 4);
        memset(dst + 4, 0, 20);
    }
    dst[4 + bit / 8] |= 1u << (bit % 8);
    return true;
}

void vol3_sinnoh_store_team(const uint16_t positions[6])
{
    vol3_sinnoh_npc_set(VOL3_SINNOH_TRIP);
    memcpy(sSinnoh.watch.pixels + NPC_OFFSET + 8, positions, 12);
}

uint16_t vol3_sinnoh_team_position(unsigned member)
{
    uint16_t position = 0;
    if (member < 6 && vol3_sinnoh_npc_get(VOL3_SINNOH_TRIP))
        memcpy(&position, sSinnoh.watch.pixels + NPC_OFFSET + 8 + member * 2, 2);
    return position;
}

void vol3_sinnoh_npc_new_day(void)
{
    uint8_t *dst = sSinnoh.watch.pixels + NPC_OFFSET;
    if (sinnoh_size(&sVol3Save) && !memcmp(dst, "NPC1", 4)) memset(dst + 4 + 16, 0, 4);
}

/* Retired watch markers share the existing checksummed slot. Keep the
 * pixels intact for the old berry harvest bitmap migration. */
#define TABLET_TAG 0x314B4854u
_Static_assert(sizeof(sSinnoh.watch.marks) >= 8 + VOL3_THANKS_LENGTH * 2, "tablet space");

void vol3_tablet_write(const uint16_t *name, unsigned length)
{
    if (!name || !length || length > VOL3_THANKS_LENGTH) return;
    if (!sinnoh_size(&sVol3Save)) sVol3Save.bw1_works[31] = WATCH_FORMAT;
    uint32_t *marks = sSinnoh.watch.marks;
    memset(marks, 0, sizeof(sSinnoh.watch.marks));
    marks[0] = TABLET_TAG;
    marks[1] = length;
    memcpy(marks + 2, name, length * sizeof(*name));
}

bool vol3_tablet_read(uint16_t *name)
{
    const uint32_t *marks = sSinnoh.watch.marks;
    if (!name || marks[0] != TABLET_TAG || !marks[1] || marks[1] > VOL3_THANKS_LENGTH) return false;
    memcpy(name, marks + 2, marks[1] * sizeof(*name));
    name[marks[1]] = 0xffff;
    return true;
}

Vol3PoffinCase *vol3_poffin_case(void)
{
    if (sinnoh_size(&sVol3Save) < offsetof(SinnohData, plots)) sVol3Save.bw1_works[31] = POFFIN_FORMAT;
    return &sSinnoh.poffins;
}

/* Keep existing saves in hours. Growth and Damp use quarter hours until fruiting,
 * then whole hours (four stages). The top three growth bits store the mulch. */
uint8_t vol3_berry_duration(uint16_t growth, bool ripe)
{
    unsigned hours = growth & 31u;
    switch (growth >> 13) {
    case VOL3_MULCH_GROWTH: return 3 * hours;
    case VOL3_MULCH_DAMP: return 6 * hours;
    case VOL3_MULCH_STABLE: return ripe ? 6 * hours : hours;
    default: return ripe ? 4 * hours : hours;
    }
}

static void ensure_garden(void)
{
    if (sinnoh_size(&sVol3Save) < offsetof(SinnohData, daycare)) {
        const uint8_t *pad = sSinnoh.watch.pixels;
        if (!memcmp(pad, "BRY1", 4)) {
            for (unsigned i = 0; i < VOL3_SINNOH_BERRY_COUNT; i++)
                if (pad[4 + i / 8] & (1u << (i % 8))) sSinnoh.plots[i].stage = 6;
        }
        sVol3Save.bw1_works[31] = GARDEN_FORMAT;
    }
}

void *vol3_solaceon_daycare(void)
{
    if (sinnoh_size(&sVol3Save) < offsetof(SinnohData, hall)) {
        ensure_garden();
#ifdef SDK_PORT_3DS
        setEggArea(&sSinnoh.daycare);
#endif
        sVol3Save.bw1_works[31] = DAYCARE_FORMAT;
    }
    return &sSinnoh.daycare;
}

Vol3HallRecord *vol3_hall_record(unsigned mode)
{
    if (mode >= 2) return NULL;
    if (sinnoh_size(&sVol3Save) < offsetof(SinnohData, rest)) {
        vol3_solaceon_daycare();
        memset(sSinnoh.hall, 0, sizeof(sSinnoh.hall));
        sVol3Save.bw1_works[31] = HALL_FORMAT;
    }
    return &sSinnoh.hall[mode];
}

/* The mandatory save before resuming must not leave a second playable
 * checkpoint. Only a cold load of that save ends the interrupted run. */
enum { REST_RESUMED = 1 };

void vol3_frontier_mark_resumed(void)
{
    if (vol3_frontier_rest()) sSinnoh.rest.flags = REST_RESUMED;
}

const Vol3FrontierRest *vol3_frontier_rest(void)
{
    return sinnoh_size(&sVol3Save) == sizeof(SinnohData) && sSinnoh.rest.facility &&
           sSinnoh.rest.flags != REST_RESUMED ? &sSinnoh.rest : NULL;
}

void vol3_frontier_store(const Vol3FrontierRest *rest)
{
    if (!rest) {
        memset(&sSinnoh.rest, 0, sizeof(sSinnoh.rest));
        return;
    }
    vol3_hall_record(0);
    sSinnoh.rest = *rest;
    sVol3Save.bw1_works[31] = FRONTIER_FORMAT;
}

void vol3_frontier_retire(void)
{
    unsigned facility = sSinnoh.rest.facility;
    unsigned mode = sSinnoh.rest.mode;
    vol3_frontier_store(NULL);
    if (mode >= (facility == REST_FACTORY ? 4u : 2u)) return;
    if (facility == REST_TOWER) {
        Vol3TowerRecords records = vol3_tower_records();
        records.rooms[mode] = 0;
        vol3_tower_store(&records);
    } else if (facility == REST_FACTORY) {
        Vol3FactoryRecord record = vol3_factory_record(mode);
        record.rooms = record.trades = 0;
        vol3_factory_store(mode, record);
    } else if (facility == REST_HALL) {
        Vol3HallRecord *record = vol3_hall_record(mode);
        record->wins = 0;
        memset(record->ranks, 0, sizeof(record->ranks));
    } else if (facility == REST_CASTLE) {
        Vol3CastleRecord record = vol3_castle_record(mode);
        record.rooms = record.points = record.upgrades = 0;
        vol3_castle_store(mode, record);
    } else if (facility == REST_ARCADE) {
        Vol3ArcadeRecord record = vol3_arcade_record(mode);
        record.rooms = record.board = 0;
        vol3_arcade_store(mode, record);
    }
}

uint16_t vol3_hall_best(const Vol3HallRecord *record, unsigned species)
{
    if (!species || species >= sizeof(record->best)) return 0;
    if (record->best[species] == 255) {
        for (unsigned i = 0; i < 40; i++)
            if (record->extended[i][0] == species) return record->extended[i][1];
    }
    return record->best[species];
}

/* The 8 KiB slot fits a byte per species plus the top 40 longer streaks per format. */
void vol3_hall_note_win(Vol3HallRecord *record)
{
    unsigned species = record->species;
    if (!species || species >= sizeof(record->best)) return;
    if (record->wins < 9999) record->wins++;
    if (record->wins <= vol3_hall_best(record, species)) return;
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
Vol3BerryPlot *vol3_berry_plot(unsigned index, uint32_t minute)
{
    if (index >= VOL3_SINNOH_BERRY_COUNT) return NULL;
    ensure_garden();
    Vol3BerryPlot *p = &sSinnoh.plots[index];
    if (!p->stage || p->stage == 6) return p;
    unsigned hours = p->growth & 31u, drain = (p->growth >> 5) & 63u;
    if (p->stage > 5 || p->item < 149 || p->item > 212 || !hours || !drain || !p->remaining) {
        *p = (Vol3BerryPlot){.stage = 6};
        return p;
    }
    unsigned mulch = p->growth >> 13;
    bool fractional = mulch == VOL3_MULCH_GROWTH || mulch == VOL3_MULCH_DAMP;
    if (mulch == VOL3_MULCH_GROWTH) drain += drain / 2;
    if (mulch == VOL3_MULCH_DAMP) drain /= 2;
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
            if ((p->cycles & 15) + 1 >= (mulch == VOL3_MULCH_GOOEY ? 15 : 10)) {
                *p = (Vol3BerryPlot){.stage = 6};
                break;
            }
            p->cycles++;
            p->stage = 2;
            p->rating = 5;
        } else {
            p->stage++;
        }
        p->remaining = vol3_berry_duration(p->growth, p->stage == 5);
    }
    return p;
}

static bool sReunion;
static bool sVol3SaveReady = false;
static uint16_t sVol3VirtualWorkStage = 0u;
static uint16_t sVol3VirtualWorkIdeology = 0u;
static uint16_t sVol3VirtualWorkActionResult = 0u;
static uint16_t sVol3VirtualWorkPlayingHilbert = 0u;
static uint16_t sVol3VirtualWorkDragonParadox = 0u;
static uint16_t sVol3VirtualWorkBw1Ideology = 0u;
static uint16_t sVol3VirtualWorkAct3Chapter = 0u;
static Vol3FlashReadFn sFlashRead = NULL;
static Vol3FlashWriteFn sFlashWrite = NULL;

/* Streaming vault write/read state (no big RAM buffers). */
static uint32_t sVaultWriteSlotBase = 0u;
static uint16_t sVaultWriteCount = 0u;
static uint64_t sVaultWriteGen = 0u;
static Bb2Sha256Ctx sVaultWriteSha;
static bool sVaultWriteActive = false;

static uint32_t sVaultReadSlotBase = 0u;
static uint16_t sVaultReadCount = 0u;

static void vol3_compute_sha256(const Vol3SaveState *st, uint8_t out[32])
{
    Bb2Sha256Ctx ctx;
    bb2_sha256_init(&ctx);
    bb2_sha256_update(&ctx, st, offsetof(Vol3SaveState, sha256));
    bb2_sha256_final(&ctx, out);
}

static bool vol3_validate_state(const Vol3SaveState *st)
{
    if (st == NULL) {
        return false;
    }
    if (st->magic[0] != 'V' || st->magic[1] != '3' ||
        st->magic[2] != 'B' || st->magic[3] != 'W' ||
        st->version != VOL3_SAVE_FORMAT_VERSION) {
        return false;
    }
    uint8_t digest[32];
    vol3_compute_sha256(st, digest);
    return memcmp(digest, st->sha256, 32u) == 0;
}

void vol3_save_reset_all(void)
{
    memset(&sSinnoh, 0, sizeof(sSinnoh));
    sReunion = false;
    sVol3VirtualWorkStage = 0u;
    sVol3VirtualWorkIdeology = 0u;
    sVol3VirtualWorkActionResult = 0u;
    sVol3VirtualWorkPlayingHilbert = 0u;
    sVol3VirtualWorkDragonParadox = 0u;
    sVol3VirtualWorkBw1Ideology = 0u;
    memset(&sVol3Save, 0, sizeof(sVol3Save));
    sVol3Save.magic[0] = 'V';
    sVol3Save.magic[1] = '3';
    sVol3Save.magic[2] = 'B';
    sVol3Save.magic[3] = 'W';
    sVol3Save.version = VOL3_SAVE_FORMAT_VERSION;
    sVol3Save.active_era = VOL3_ERA_BW2;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
    sVol3SaveReady = true;
#if defined(SDK_PORT_3DS)
    extern void vol3_act3_reset_hm_sync_cache(void);
    vol3_act3_reset_hm_sync_cache();
#endif
}

void vol3_save_start_campaign(void)
{
    /* The previous slots stay valid until the first successful save. */
    uint64_t generation = sVol3Save.generation;
    uint64_t vault_generation = sVol3Save.vault_generation;
    vol3_save_reset_all();
    sVol3Save.generation = generation;
    sVol3Save.vault_generation = vault_generation;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

void vol3_save_init(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
}

void vol3_save_set_flash_io(Vol3FlashReadFn rd, Vol3FlashWriteFn wr)
{
    sFlashRead = rd;
    sFlashWrite = wr;
}

Vol3FlashReadFn vol3_save_get_flash_read(void)
{
    return sFlashRead;
}

Vol3FlashWriteFn vol3_save_get_flash_write(void)
{
    return sFlashWrite;
}

bool vol3_save_deserialize(const uint8_t *buf, size_t len)
{
    if (buf == NULL || len < sizeof(Vol3SaveState)) {
        return false;
    }
    Vol3SaveState tmp;
    memcpy(&tmp, buf, sizeof(tmp));
    if (!vol3_validate_state(&tmp)) {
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
        if (extra >= offsetof(SinnohData, plots) && buf[sizeof(tmp) + sizeof(Vol3WatchData)] > VOL3_POFFIN_CAPACITY) return false;
        memset(&sSinnoh, 0, sizeof(sSinnoh));
        memcpy(&sSinnoh, buf + sizeof(tmp), extra);
    } else {
        if (len != sizeof(tmp)) return false;
        memset(&sSinnoh, 0, sizeof(sSinnoh));
    }
    sVol3Save = tmp;
    sVol3SaveReady = true;
#if defined(SDK_PORT_3DS)
    extern void vol3_act3_reset_hm_sync_cache(void);
    vol3_act3_reset_hm_sync_cache();
#endif
    return true;
}

size_t vol3_save_serialize(uint8_t *out_buf, size_t max_len)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    size_t extra = sinnoh_size(&sVol3Save);
    size_t size = sizeof(sVol3Save) + (extra ? extra + 32 : 0);
    if (out_buf == NULL || max_len < size) {
        return 0u;
    }
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
    memcpy(out_buf, &sVol3Save, sizeof(Vol3SaveState));
    if (extra) {
        Bb2Sha256Ctx ctx;
        memcpy(out_buf + sizeof(sVol3Save), &sSinnoh, extra);
        bb2_sha256_init(&ctx);
        bb2_sha256_update(&ctx, out_buf, size - 32);
        bb2_sha256_final(&ctx, out_buf + size - 32);
    }
    return size;
}

/* B2DEXEXT's slot digest covers its generation, the main save and extension.
 * Bind the existing 16-byte commit field without moving any v3 save fields. */
static void campaign_commit(const Vol3SaveState *st, const SinnohData *data,
                            const uint8_t binding[32], uint8_t *out)
{
    Bb2Sha256Ctx ctx;
    uint8_t digest[32];
    bb2_sha256_init(&ctx);
    bb2_sha256_update(&ctx, binding, 32);
    bb2_sha256_update(&ctx, st->sha256, 32);
    if (sinnoh_size(st)) bb2_sha256_update(&ctx, data, sinnoh_size(st));
    bb2_sha256_final(&ctx, digest);
    memcpy(out, digest, VOL3_FLASH_COMMIT_SIZE);
}

static bool vol3_read_flash_slot(Vol3FlashReadFn read, uint32_t base, Vol3SaveState *st,
                                 SinnohData *data, const uint8_t binding[32], uint64_t legacy_generation)
{
    uint8_t commit[VOL3_FLASH_COMMIT_SIZE], expected[VOL3_FLASH_COMMIT_SIZE];
    if (!read(base + VOL3_FLASH_COMMIT_OFFSET, commit, sizeof(commit)) ||
        !read(base, st, sizeof(*st)) || !vol3_validate_state(st)) return false;
    memset(data, 0, sizeof(*data));
    if (sinnoh_size(st) && !read(base + sinnoh_offset(st), data, sinnoh_size(st))) return false;
    if (data->poffins.count > VOL3_POFFIN_CAPACITY) return false;
    campaign_commit(st, data, binding, expected);
    if (memcmp(commit, expected, sizeof(commit)) == 0) return true;
    return !sinnoh_size(st) && legacy_generation != 0 && st->generation == legacy_generation &&
           memcmp(commit, kVol3CommitMarker, sizeof(commit)) == 0;
}

bool vol3_save_load_from_flash(Vol3FlashReadFn read, const uint8_t binding[32], uint64_t generation)
{
    if (!read || !binding) return false;
    Vol3SaveState a, b;
    static SinnohData wa, wb;
    bool okA = vol3_read_flash_slot(read, VOL3_FLASH_SLOT_A_OFFSET, &a, &wa, binding, generation);
    bool okB = vol3_read_flash_slot(read, VOL3_FLASH_SLOT_B_OFFSET, &b, &wb, binding, generation);
    if (!okA && !okB) return false;
    bool newerB = okB && (!okA || b.generation > a.generation);
    sVol3Save = newerB ? b : a;
    sSinnoh = newerB ? wb : wa;
    if (sSinnoh.rest.flags == REST_RESUMED) vol3_frontier_retire();
    sVol3SaveReady = true;
#if defined(SDK_PORT_3DS)
    extern void vol3_act3_reset_hm_sync_cache(void);
    vol3_act3_reset_hm_sync_cache();
#endif
    return true;
}

void vol3_save_relocate_sinnoh(uint16_t story, uint16_t *const zones[], size_t count)
{
    // Unmerged builds put Sinnoh at 1707. Kanto saves share those IDs but
    // never ran Twinleaf's automatic opening, so their story work is zero.
    if (!story || sVol3Save.campaign_stage != VOL3_STAGE_TRUE_ENDING ||
        (sVol3Save.header_flags & VOL3_HDR_FLAG_KANTO_BEFORE_SINNOH)) return;
    for (size_t i = 0; i < count; ++i) {
        unsigned local = *zones[i] - 1707u;
        if (local < 627u) *zones[i] = VOL3_SINNOH_ZONE_BASE + local;
    }
    sVol3Save.header_flags |= VOL3_HDR_FLAG_KANTO_BEFORE_SINNOH;
}

bool vol3_save_write_to_flash(Vol3FlashWriteFn write, const uint8_t binding[32])
{
    if (!write || !sFlashRead || !binding || !sVol3SaveReady || sVol3Save.generation == UINT64_MAX)
        return false;
    if (sVol3Save.campaign_stage < VOL3_STAGE_RETURN1_CLEARED &&
        sVol3Save.bw1_ideology_choice != VOL3_IDEOLOGY_NEGATED) {
        uint16_t w = sVol3Save.bw1_works[VOL3_BW1_WORK_IDEOLOGY - 0x4000u];
        if (w >= VOL3_IDEOLOGY_TRUTH && w <= VOL3_IDEOLOGY_NEGATED) {
            sVol3Save.bw1_ideology_choice = (uint8_t)w;
        }
    }
    Vol3SaveState next = sVol3Save;
    if (next.campaign_stage == VOL3_STAGE_TRUE_ENDING)
        next.header_flags |= VOL3_HDR_FLAG_KANTO_BEFORE_SINNOH;
    next.generation++;
    vol3_compute_sha256(&next, next.sha256);
    uint32_t base = (next.generation & 1u) ? VOL3_FLASH_SLOT_B_OFFSET : VOL3_FLASH_SLOT_A_OFFSET;
    uint8_t marker[VOL3_FLASH_COMMIT_SIZE];
    memset(marker, 0xFF, sizeof(marker));
    if (!write(base + VOL3_FLASH_COMMIT_OFFSET, marker, sizeof(marker)) ||
        !write(base, &next, sizeof(next))) return false;
    if (sinnoh_size(&next) && !write(base + sinnoh_offset(&next), &sSinnoh, sinnoh_size(&next))) return false;
    campaign_commit(&next, &sSinnoh, binding, marker);
    if (!write(base + VOL3_FLASH_COMMIT_OFFSET, marker, sizeof(marker))) return false;
    Vol3SaveState check;
    static SinnohData savedData;
    if (!vol3_read_flash_slot(sFlashRead, base, &check, &savedData, binding, 0) ||
        memcmp(&check, &next, sizeof(next))) return false;
    sVol3Save = next;
    if (sSinnoh.rest.flags == REST_RESUMED) vol3_frontier_store(NULL);
    return true;
}

bool vol3_save_erase_from_flash(Vol3FlashWriteFn flash_write)
{
    vol3_save_reset_all();
    if (flash_write == NULL) {
        return false;
    }
    uint8_t ff[256];
    memset(ff, 0xFF, sizeof(ff));
    for (uint32_t off = 0u; off < (VOL3_FLASH_SLOT_SIZE * 2u); off += (uint32_t)sizeof(ff)) {
        if (!flash_write(VOL3_FLASH_SLOT_A_OFFSET + off, ff, (uint32_t)sizeof(ff))) {
            return false;
        }
    }
    if (!flash_write(VOL3_SAVE_TOTAL_BYTES - 32u, ff, 32u)) return false;
    /* Invalidate both V3PC Full PC Vault slots (headers & commit markers). */
    (void)flash_write(VOL3_VAULT_SLOT_A_OFFSET, ff, VOL3_VAULT_HEADER_SIZE);
    (void)flash_write(VOL3_VAULT_SLOT_A_OFFSET + VOL3_VAULT_COMMIT_OFFSET, ff, VOL3_FLASH_COMMIT_SIZE);
    (void)flash_write(VOL3_VAULT_SLOT_B_OFFSET, ff, VOL3_VAULT_HEADER_SIZE);
    (void)flash_write(VOL3_VAULT_SLOT_B_OFFSET + VOL3_VAULT_COMMIT_OFFSET, ff, VOL3_FLASH_COMMIT_SIZE);
    /* Invalidate both Act I & Act II Pokédex snapshots and the Act I Bag snapshot header. */
    (void)flash_write(VOL3_DEX_SLOT_ACT1_OFFSET, ff, VOL3_DEX_HEADER_SIZE);
    (void)flash_write(VOL3_DEX_SLOT_ACT2_OFFSET, ff, VOL3_DEX_HEADER_SIZE);
    (void)flash_write(VOL3_BAG_SNAPSHOT_ACT1_OFFSET, ff, VOL3_DEX_HEADER_SIZE);
    return true;
}

/* ============================================================================
 * Native Dual-Bank Full BW1 PC + Party Vault (0x100000..0x17FFFF)
 * ============================================================================ */

bool vol3_vault_write_begin(Vol3FlashWriteFn flash_write)
{
    if (flash_write == NULL) {
        return false;
    }
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVaultWriteGen = sVol3Save.vault_generation + 1u;
    sVaultWriteSlotBase = ((sVaultWriteGen & 1u) != 0u)
                              ? VOL3_VAULT_SLOT_B_OFFSET
                              : VOL3_VAULT_SLOT_A_OFFSET;
    sVaultWriteCount = 0u;
    bb2_sha256_init(&sVaultWriteSha);

    uint8_t blank[VOL3_FLASH_COMMIT_SIZE];
    memset(blank, 0xFF, sizeof(blank));
    if (!flash_write(sVaultWriteSlotBase + VOL3_VAULT_COMMIT_OFFSET, blank, VOL3_FLASH_COMMIT_SIZE)) {
        sVaultWriteActive = false;
        return false;
    }
    sVaultWriteActive = true;
    return true;
}

bool vol3_vault_write_mon(Vol3FlashWriteFn flash_write, const uint8_t box_mon_136[VOL3_BOX_MON_RAW_BYTES])
{
    if (!sVaultWriteActive || flash_write == NULL || box_mon_136 == NULL) {
        return false;
    }
    if (sVaultWriteCount >= VOL3_VAULT_MAX_MONS) {
        return false;
    }
    uint32_t addr = sVaultWriteSlotBase + VOL3_VAULT_HEADER_SIZE +
                    ((uint32_t)sVaultWriteCount * VOL3_BOX_MON_RAW_BYTES);
    if (!flash_write(addr, box_mon_136, VOL3_BOX_MON_RAW_BYTES)) {
        sVaultWriteActive = false;
        return false;
    }
    bb2_sha256_update(&sVaultWriteSha, box_mon_136, VOL3_BOX_MON_RAW_BYTES);
    sVaultWriteCount++;
    return true;
}

bool vol3_vault_write_commit(Vol3FlashWriteFn flash_write)
{
    if (!sVaultWriteActive || flash_write == NULL) {
        return false;
    }
    sVaultWriteActive = false;

    Vol3VaultHeader hdr;
    memset(&hdr, 0, sizeof(hdr));
    hdr.magic[0] = 'V';
    hdr.magic[1] = '3';
    hdr.magic[2] = 'P';
    hdr.magic[3] = 'C';
    hdr.version = 1u;
    hdr.mon_count = sVaultWriteCount;
    hdr.mon_size = VOL3_BOX_MON_RAW_BYTES;
    hdr.generation = sVaultWriteGen;
    bb2_sha256_final(&sVaultWriteSha, hdr.sha256);

    if (!flash_write(sVaultWriteSlotBase, &hdr, (uint32_t)sizeof(hdr))) {
        return false;
    }
    if (!flash_write(sVaultWriteSlotBase + VOL3_VAULT_COMMIT_OFFSET,
                     kVol3VaultCommitMarker, VOL3_FLASH_COMMIT_SIZE)) {
        return false;
    }
    sVol3Save.vault_generation = sVaultWriteGen;
    sVol3Save.vault_mon_count = sVaultWriteCount;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
    return true;
}

static bool vol3_validate_vault_slot(Vol3FlashReadFn flash_read, uint32_t base, Vol3VaultHeader *out_hdr)
{
    uint8_t commit[VOL3_FLASH_COMMIT_SIZE];
    if (!flash_read(base + VOL3_VAULT_COMMIT_OFFSET, commit, VOL3_FLASH_COMMIT_SIZE)) {
        return false;
    }
    if (memcmp(commit, kVol3VaultCommitMarker, VOL3_FLASH_COMMIT_SIZE) != 0) {
        return false;
    }
    if (!flash_read(base, out_hdr, (uint32_t)sizeof(Vol3VaultHeader))) {
        return false;
    }
    if (out_hdr->magic[0] != 'V' || out_hdr->magic[1] != '3' ||
        out_hdr->magic[2] != 'P' || out_hdr->magic[3] != 'C' ||
        out_hdr->version != 1u || out_hdr->mon_size != VOL3_BOX_MON_RAW_BYTES ||
        out_hdr->mon_count > VOL3_VAULT_MAX_MONS) {
        return false;
    }
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    uint8_t tmp[VOL3_BOX_MON_RAW_BYTES];
    for (uint16_t i = 0u; i < out_hdr->mon_count; i++) {
        uint32_t addr = base + VOL3_VAULT_HEADER_SIZE + ((uint32_t)i * VOL3_BOX_MON_RAW_BYTES);
        if (!flash_read(addr, tmp, VOL3_BOX_MON_RAW_BYTES)) {
            return false;
        }
        bb2_sha256_update(&sha, tmp, VOL3_BOX_MON_RAW_BYTES);
    }
    uint8_t digest[32];
    bb2_sha256_final(&sha, digest);
    return memcmp(digest, out_hdr->sha256, 32u) == 0;
}

uint16_t vol3_vault_read_begin(Vol3FlashReadFn flash_read)
{
    sVaultReadSlotBase = 0u;
    sVaultReadCount = 0u;
    if (flash_read == NULL) {
        return 0u;
    }
    if (!sVol3SaveReady || !sVol3Save.vault_generation) return 0u;
    uint32_t base = (sVol3Save.vault_generation & 1u) ? VOL3_VAULT_SLOT_B_OFFSET : VOL3_VAULT_SLOT_A_OFFSET;
    Vol3VaultHeader hdr;
    if (!vol3_validate_vault_slot(flash_read, base, &hdr) ||
        hdr.generation != sVol3Save.vault_generation || hdr.mon_count != sVol3Save.vault_mon_count)
        return 0u;
    sVaultReadSlotBase = base;
    sVaultReadCount = hdr.mon_count;
    return sVaultReadCount;
}

bool vol3_vault_read_mon(Vol3FlashReadFn flash_read, uint16_t index, uint8_t out_box_mon_136[VOL3_BOX_MON_RAW_BYTES])
{
    if (flash_read == NULL || out_box_mon_136 == NULL ||
        sVaultReadSlotBase == 0u || index >= sVaultReadCount) {
        return false;
    }
    uint32_t addr = sVaultReadSlotBase + VOL3_VAULT_HEADER_SIZE +
                    ((uint32_t)index * VOL3_BOX_MON_RAW_BYTES);
    return flash_read(addr, out_box_mon_136, VOL3_BOX_MON_RAW_BYTES);
}

/* ============================================================================
 * Era, Timeskip, Statics & Mega Ring State
 * ============================================================================ */

uint8_t vol3_get_active_era(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    return sVol3Save.active_era;
}

void vol3_set_active_era(uint8_t era)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.active_era = (era == VOL3_ERA_BW1) ? VOL3_ERA_BW1 : VOL3_ERA_BW2;
    if (sVol3Save.active_era == VOL3_ERA_BW1) {
        sVol3Save.bw1_started = 1u;
    }
}

bool vol3_is_bw1_era(void)
{
    return vol3_get_active_era() == VOL3_ERA_BW1;
}

uint8_t vol3_save_get_campaign_stage(void)
{
    if (!sVol3SaveReady) {
        return VOL3_STAGE_ACT1;
    }
    return sVol3Save.campaign_stage;
}

void vol3_save_set_campaign_stage(uint8_t stage)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (stage > VOL3_STAGE_TRUE_ENDING) {
        return;
    }
    sVol3Save.campaign_stage = stage;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

uint8_t vol3_save_get_ideology_choice(void)
{
    if (!sVol3SaveReady) {
        return VOL3_IDEOLOGY_UNSET;
    }
    if (sVol3Save.campaign_stage < VOL3_STAGE_RETURN1_CLEARED &&
        sVol3Save.bw1_ideology_choice != VOL3_IDEOLOGY_NEGATED) {
        uint16_t w = sVol3Save.bw1_works[VOL3_BW1_WORK_IDEOLOGY - 0x4000u];
        if (w >= VOL3_IDEOLOGY_TRUTH && w <= VOL3_IDEOLOGY_NEGATED &&
            sVol3Save.bw1_ideology_choice != (uint8_t)w) {
            sVol3Save.bw1_ideology_choice = (uint8_t)w;
            vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
        }
    }
    return sVol3Save.bw1_ideology_choice;
}

void vol3_save_set_ideology_choice(uint8_t choice)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (choice > VOL3_IDEOLOGY_NEGATED || vol3_save_is_true_ending()) {
        return;
    }
    sVol3Save.bw1_ideology_choice = choice;
    /* From Return #2 onward the header holds the new answer. The plaza work always holds Act I. */
    if (sVol3Save.campaign_stage < VOL3_STAGE_RETURN1_CLEARED && choice != VOL3_IDEOLOGY_NEGATED) {
        sVol3Save.bw1_works[VOL3_BW1_WORK_IDEOLOGY - 0x4000u] = (uint16_t)choice;
    }
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

void vol3_sync_bw1_ideology_from_work(uint16_t val)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (sVol3Save.campaign_stage >= VOL3_STAGE_RETURN1_CLEARED) return;
    sVol3Save.bw1_works[VOL3_BW1_WORK_IDEOLOGY - 0x4000u] = val;
    if (sVol3Save.bw1_ideology_choice != VOL3_IDEOLOGY_NEGATED &&
        val >= VOL3_IDEOLOGY_TRUTH && val <= VOL3_IDEOLOGY_NEGATED) {
        sVol3Save.bw1_ideology_choice = (uint8_t)val;
    }
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

bool vol3_save_is_act2_fracture_vault_active(void)
{
    return sVol3SaveReady && sVol3Save.act2_fracture_vault_active != 0u;
}

void vol3_save_set_act2_fracture_vault_active(bool active)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.act2_fracture_vault_active = active ? 1u : 0u;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

uint8_t vol3_save_get_dex_snapshot_flags(void)
{
    return sVol3SaveReady ? sVol3Save.dex_snapshot_flags : 0u;
}

void vol3_save_set_hilbert_dex_active(bool active)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (active) {
        sVol3Save.dex_snapshot_flags |= VOL3_DEX_FLAG_HILBERT_ACTIVE;
    } else {
        sVol3Save.dex_snapshot_flags &= (uint8_t)~VOL3_DEX_FLAG_HILBERT_ACTIVE;
    }
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

uint8_t vol3_save_get_act2_dragon_version(void)
{
    if (!sVol3SaveReady) {
        return VOL3_ACT2_DRAGON_BLACK2;
    }
    uint8_t locked = (uint8_t)((sVol3Save.header_flags & VOL3_HDR_ACT2_DRAGON_MASK) >> VOL3_HDR_ACT2_DRAGON_SHIFT);
    if (locked == VOL3_ACT2_DRAGON_BLACK2 || locked == VOL3_ACT2_DRAGON_WHITE2) {
        return locked;
    }
    /* Order 1 (or unset legacy save): derive from Act I's 0x41F0 pick (Truth -> Black 2, Ideals -> White 2). */
    uint16_t raw = sVol3Save.bw1_works[VOL3_BW1_WORK_IDEOLOGY - 0x4000u];
    uint8_t pick = (raw == VOL3_IDEOLOGY_TRUTH || raw == VOL3_IDEOLOGY_IDEALS)
                       ? (uint8_t)raw
                       : sVol3Save.bw1_ideology_choice;
    return (pick == VOL3_IDEOLOGY_IDEALS) ? VOL3_ACT2_DRAGON_WHITE2 : VOL3_ACT2_DRAGON_BLACK2;
}

void vol3_save_set_act2_dragon_version(uint8_t version)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (version > VOL3_ACT2_DRAGON_WHITE2) {
        return;
    }
    sVol3Save.header_flags = (uint16_t)((sVol3Save.header_flags & (uint16_t)~VOL3_HDR_ACT2_DRAGON_MASK) |
                                        ((uint16_t)version << VOL3_HDR_ACT2_DRAGON_SHIFT));
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

uint8_t vol3_save_roll_act2_dragon_coinflip(uint32_t entropy)
{
    uint32_t mixed = entropy;
    mixed ^= mixed >> 16;
    mixed *= 0x7feb352du;
    mixed ^= mixed >> 15;
    mixed *= 0x846ca68bu;
    mixed ^= mixed >> 16;
    uint8_t rolled = ((mixed & 1u) != 0u) ? VOL3_ACT2_DRAGON_WHITE2 : VOL3_ACT2_DRAGON_BLACK2;
    vol3_save_set_act2_dragon_version(rolled);
    return rolled;
}

bool vol3_save_has_dragon_paradox(void)
{
    if (!sVol3SaveReady) {
        return false;
    }
    uint8_t locked = (uint8_t)((sVol3Save.header_flags & VOL3_HDR_ACT2_DRAGON_MASK) >> VOL3_HDR_ACT2_DRAGON_SHIFT);
    if (locked != VOL3_ACT2_DRAGON_BLACK2 && locked != VOL3_ACT2_DRAGON_WHITE2) {
        return false;
    }
    uint16_t raw = sVol3Save.bw1_works[VOL3_BW1_WORK_IDEOLOGY - 0x4000u];
    uint8_t pick = (raw == VOL3_IDEOLOGY_TRUTH || raw == VOL3_IDEOLOGY_IDEALS)
                       ? (uint8_t)raw
                       : sVol3Save.bw1_ideology_choice;
    if (pick == VOL3_IDEOLOGY_TRUTH) {
        return locked == VOL3_ACT2_DRAGON_WHITE2;
    }
    if (pick == VOL3_IDEOLOGY_IDEALS) {
        return locked == VOL3_ACT2_DRAGON_BLACK2;
    }
    return false;
}

void vol3_save_set_pending_scene(uint8_t scene)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (scene > VOL3_SCENE_ACT3_WAKE) {
        return;
    }
    sVol3Save.bw2_intro_pending = scene;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

bool vol3_save_is_act3_fresh_johto(void)
{
    uint8_t stage = vol3_save_get_campaign_stage();
    return stage == VOL3_STAGE_ACT3_JOHTO || stage == VOL3_STAGE_ACT3_HILBERT_FOUND;
}

bool vol3_save_is_true_ending(void)
{
    return vol3_save_get_campaign_stage() >= VOL3_STAGE_TRUE_ENDING;
}

uint16_t vol3_save_get_story_action_result(void)
{
    return sVol3VirtualWorkActionResult;
}

void vol3_save_set_story_action_result(uint16_t result)
{
    sVol3VirtualWorkActionResult = result;
}

bool vol3_can_cross_era_to_zone(uint16_t zone)
{
    bool target_bw1 = VOL3_IS_BW1_ZONE(zone);
    if (vol3_is_bw1_era() == target_bw1) {
        return false;
    }
    if (vol3_reunited()) {
        return true;
    }
    if (vol3_save_get_campaign_stage() == VOL3_STAGE_RETURN1_CLEARED) {
        return !target_bw1 || zone == VOL3_BW1_ACCUMULA_ZONE;
    }
    return false;
}

uint16_t vol3_story_work_id_from_ptr(const uint16_t *ptr)
{
    if (ptr == NULL) {
        return 0u;
    }
    if (ptr == &sVol3VirtualWorkStage) {
        return VOL3_WORK_CAMPAIGN_STAGE;
    }
    if (ptr == &sVol3VirtualWorkIdeology) {
        return VOL3_WORK_IDEOLOGY_CHOICE;
    }
    if (ptr == &sVol3VirtualWorkActionResult) {
        return VOL3_WORK_STORY_ACTION;
    }
    if (ptr == &sVol3VirtualWorkPlayingHilbert) {
        return VOL3_WORK_PLAYING_HILBERT;
    }
    if (ptr == &sVol3VirtualWorkBw1Ideology) return VOL3_WORK_BW1_IDEOLOGY;
    if (ptr == &sVol3VirtualWorkAct3Chapter) {
        return VOL3_WORK_ACT3_CHAPTER;
    }
    if (sVol3SaveReady && ptr == &sVol3Save.bw1_works[VOL3_BW1_WORK_IDEOLOGY - 0x4000u]) {
        return VOL3_BW1_WORK_IDEOLOGY;
    }
    return 0u;
}

uint32_t vol3_compute_act3_level_cap(uint8_t campaign_stage, uint8_t johto_badges,
                                     bool johto_vr_done, bool johto_hof_done, bool red_defeated)
{
    /* Option A Mainland-First Johto Gym caps:
     * Morty(24), Chuck(29), Jasmine(34), Falkner(39), Bugsy(44), Whitney(49), Pryce(54), Clair(59). */
    static const uint8_t kOptionAJohtoCaps[8] = {
        24u, 29u, 34u, 39u, 44u, 49u, 54u, 59u
    };
    if (campaign_stage == VOL3_STAGE_ACT3_JOHTO || campaign_stage == VOL3_STAGE_ACT3_HILBERT_FOUND) {
        if (johto_badges < 8u) {
            return kOptionAJohtoCaps[johto_badges];
        }
        return 62u;
    }
    if (campaign_stage == VOL3_STAGE_RETURN1_CLEARED) {
        return 67u;
    }
    if (campaign_stage >= VOL3_STAGE_TRUE_ENDING) {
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

static uint32_t vol3_dex_slot_base(uint8_t slot_id)
{
    return (slot_id == VOL3_DEX_SLOT_ACT1) ? VOL3_DEX_SLOT_ACT1_OFFSET : VOL3_DEX_SLOT_ACT2_OFFSET;
}

static bool vol3_validate_dex_slot(Vol3FlashReadFn flash_read, uint8_t slot_id, Vol3DexSnapshotHeader *out_hdr)
{
    if (flash_read == NULL || out_hdr == NULL || slot_id >= VOL3_DEX_SLOT_COUNT) {
        return false;
    }
    uint32_t base = vol3_dex_slot_base(slot_id);
    if (!flash_read(base, out_hdr, (uint32_t)sizeof(*out_hdr))) {
        return false;
    }
    if (out_hdr->magic[0] != 'V' || out_hdr->magic[1] != '3' ||
        out_hdr->magic[2] != 'D' || out_hdr->magic[3] != 'X' ||
        out_hdr->version != 1u || out_hdr->slot_id != slot_id ||
        out_hdr->payload_size == 0u || out_hdr->payload_size > VOL3_DEX_MAX_PAYLOAD_SIZE) {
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
        if (!flash_read(base + VOL3_DEX_HEADER_SIZE + pos, chunk, n)) {
            return false;
        }
        bb2_sha256_update(&sha, chunk, n);
        pos += n;
    }
    uint8_t digest[32];
    bb2_sha256_final(&sha, digest);
    return memcmp(digest, out_hdr->sha256, 32u) == 0;
}

bool vol3_dex_snapshot_save(uint8_t slot_id, const void *dex_buf, uint32_t dex_size)
{
    if (slot_id >= VOL3_DEX_SLOT_COUNT || dex_buf == NULL ||
        dex_size == 0u || dex_size > VOL3_DEX_MAX_PAYLOAD_SIZE || sFlashWrite == NULL) {
        return false;
    }
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    uint32_t base = vol3_dex_slot_base(slot_id);
    uint8_t blank[VOL3_DEX_HEADER_SIZE];
    memset(blank, 0xFF, sizeof(blank));
    if (!sFlashWrite(base, blank, (uint32_t)sizeof(blank))) {
        return false;
    }
    if (!sFlashWrite(base + VOL3_DEX_HEADER_SIZE, dex_buf, dex_size)) {
        return false;
    }
    Vol3DexSnapshotHeader hdr;
    memset(&hdr, 0, sizeof(hdr));
    hdr.magic[0] = 'V';
    hdr.magic[1] = '3';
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
        Vol3DexSnapshotHeader check;
        if (!vol3_validate_dex_slot(sFlashRead, slot_id, &check) ||
            check.payload_size != dex_size ||
            memcmp(check.sha256, hdr.sha256, 32u) != 0) {
            return false;
        }
    }
    sVol3Save.dex_snapshot_flags |= (slot_id == VOL3_DEX_SLOT_ACT1)
                                        ? VOL3_DEX_FLAG_ACT1_SAVED
                                        : VOL3_DEX_FLAG_ACT2_SAVED;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
    return true;
}

bool vol3_dex_snapshot_load(uint8_t slot_id, void *dex_buf, uint32_t dex_size)
{
    if (slot_id >= VOL3_DEX_SLOT_COUNT || dex_buf == NULL ||
        dex_size == 0u || dex_size > VOL3_DEX_MAX_PAYLOAD_SIZE || sFlashRead == NULL) {
        return false;
    }
    Vol3DexSnapshotHeader hdr;
    if (!vol3_validate_dex_slot(sFlashRead, slot_id, &hdr) || hdr.payload_size != dex_size) {
        return false;
    }
    return sFlashRead(vol3_dex_slot_base(slot_id) + VOL3_DEX_HEADER_SIZE, dex_buf, dex_size);
}

bool vol3_dex_snapshot_exists(uint8_t slot_id)
{
    Vol3DexSnapshotHeader hdr;
    return vol3_validate_dex_slot(sFlashRead, slot_id, &hdr);
}

static bool vol3_validate_bag_slot(Vol3FlashReadFn flash_read, Vol3DexSnapshotHeader *out_hdr)
{
    if (flash_read == NULL || out_hdr == NULL) {
        return false;
    }
    if (!flash_read(VOL3_BAG_SNAPSHOT_ACT1_OFFSET, out_hdr, (uint32_t)sizeof(*out_hdr))) {
        return false;
    }
    if (out_hdr->magic[0] != 'V' || out_hdr->magic[1] != '3' ||
        out_hdr->magic[2] != 'B' || out_hdr->magic[3] != 'G' ||
        out_hdr->version != 1u || out_hdr->slot_id != 0u ||
        out_hdr->payload_size == 0u || out_hdr->payload_size > VOL3_BAG_MAX_PAYLOAD_SIZE) {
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
        if (!flash_read(VOL3_BAG_SNAPSHOT_ACT1_OFFSET + VOL3_DEX_HEADER_SIZE + pos, chunk, n)) {
            return false;
        }
        bb2_sha256_update(&sha, chunk, n);
        pos += n;
    }
    uint8_t digest[32];
    bb2_sha256_final(&sha, digest);
    return memcmp(digest, out_hdr->sha256, 32u) == 0;
}

bool vol3_bag_snapshot_save(const void *bag_buf, uint32_t bag_size)
{
    if (bag_buf == NULL || bag_size == 0u || bag_size > VOL3_BAG_MAX_PAYLOAD_SIZE || sFlashWrite == NULL) {
        return false;
    }
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    uint8_t blank[VOL3_DEX_HEADER_SIZE];
    memset(blank, 0xFF, sizeof(blank));
    if (!sFlashWrite(VOL3_BAG_SNAPSHOT_ACT1_OFFSET, blank, (uint32_t)sizeof(blank))) {
        return false;
    }
    if (!sFlashWrite(VOL3_BAG_SNAPSHOT_ACT1_OFFSET + VOL3_DEX_HEADER_SIZE, bag_buf, bag_size)) {
        return false;
    }
    Vol3DexSnapshotHeader hdr;
    memset(&hdr, 0, sizeof(hdr));
    hdr.magic[0] = 'V';
    hdr.magic[1] = '3';
    hdr.magic[2] = 'B';
    hdr.magic[3] = 'G';
    hdr.version = 1u;
    hdr.slot_id = 0u;
    hdr.payload_size = bag_size;
    Bb2Sha256Ctx sha;
    bb2_sha256_init(&sha);
    bb2_sha256_update(&sha, bag_buf, bag_size);
    bb2_sha256_final(&sha, hdr.sha256);

    if (!sFlashWrite(VOL3_BAG_SNAPSHOT_ACT1_OFFSET, &hdr, (uint32_t)sizeof(hdr))) {
        return false;
    }
    if (sFlashRead != NULL) {
        Vol3DexSnapshotHeader check;
        if (!vol3_validate_bag_slot(sFlashRead, &check) ||
            check.payload_size != bag_size ||
            memcmp(check.sha256, hdr.sha256, 32u) != 0) {
            return false;
        }
    }
    sVol3Save.dex_snapshot_flags |= VOL3_DEX_FLAG_ACT1_BAG_SAVED;
    sVol3Save.dex_snapshot_flags &= (uint8_t)~VOL3_DEX_FLAG_ACT1_BAG_CLAIMED;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
    return true;
}

bool vol3_bag_snapshot_load(void *bag_buf, uint32_t bag_size)
{
    if (bag_buf == NULL || bag_size == 0u || bag_size > VOL3_BAG_MAX_PAYLOAD_SIZE || sFlashRead == NULL) {
        return false;
    }
    Vol3DexSnapshotHeader hdr;
    if (!vol3_validate_bag_slot(sFlashRead, &hdr) || hdr.payload_size != bag_size) {
        return false;
    }
    return sFlashRead(VOL3_BAG_SNAPSHOT_ACT1_OFFSET + VOL3_DEX_HEADER_SIZE, bag_buf, bag_size);
}

bool vol3_bag_snapshot_has_unclaimed(void)
{
    if (!sVol3SaveReady) {
        return false;
    }
    return ((sVol3Save.dex_snapshot_flags & VOL3_DEX_FLAG_ACT1_BAG_SAVED) != 0u) &&
           ((sVol3Save.dex_snapshot_flags & VOL3_DEX_FLAG_ACT1_BAG_CLAIMED) == 0u);
}

void vol3_bag_snapshot_mark_claimed(void)
{
    if (!sVol3SaveReady) {
        return;
    }
    sVol3Save.dex_snapshot_flags |= VOL3_DEX_FLAG_ACT1_BAG_CLAIMED;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

bool vol3_dex_merge_into(void *dst_dex_buf, const void *src_dex_buf, uint32_t dex_size)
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
    if (dst_dex_buf == NULL || src_dex_buf == NULL || dex_size != VOL3_STOCK_DEX_BYTES) {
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

void vol3_save_after_iris(void)
{
    if (vol3_is_bw1_era() || (sVol3Save.header_flags & VOL3_HDR_FLAG_IRIS_CLEARED)) {
        return;
    }
    sVol3Save.header_flags |= VOL3_HDR_FLAG_IRIS_CLEARED;
    if (sVol3Save.campaign_stage == VOL3_STAGE_ACT1) {
        sVol3Save.bw2_intro_pending = sVol3Save.bw1_completed ? VOL3_SCENE_MEETING : VOL3_SCENE_MEMORIES;
    }
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

/* Keep the original Rosa digest address for existing saves. Verify
 * the entire checkpoint before replacing any live blocks. */
#define ROSA_BASE (VOL3_VAULT_SLOT_B_OFFSET + VOL3_VAULT_SLOT_SIZE)
#define ROSA_END VOL3_SAVE_TOTAL_BYTES

bool vol3_rosa_checkpoint(void *data, uint32_t size, void *extra, uint32_t extra_size, bool restore)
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

bool vol3_rosa_checkpoint_verify(uint32_t size, uint32_t extra_size)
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

bool vol3_rosa_checkpoint_read_slice(uint32_t offset, void *dst, uint32_t len)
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

bool vol3_save_is_bw2_intro_pending(void)
{
    if (!sVol3SaveReady) {
        return false;
    }
    return sVol3Save.bw2_intro_pending != 0u;
}

uint8_t vol3_ending_for_answer(uint8_t answer)
{
    if (answer == VOL3_IDEOLOGY_NEGATED) return VOL3_ENDING_BOTH;
    uint16_t first = sVol3Save.bw1_works[VOL3_BW1_WORK_IDEOLOGY - 0x4000u];
    if ((first != VOL3_IDEOLOGY_TRUTH && first != VOL3_IDEOLOGY_IDEALS) ||
        (answer != VOL3_IDEOLOGY_TRUTH && answer != VOL3_IDEOLOGY_IDEALS)) return VOL3_ENDING_NONE;
    return first == answer ? VOL3_ENDING_HILBERT : VOL3_ENDING_ROSA;
}

uint8_t vol3_ending(void)
{
    return vol3_save_is_true_ending() ? vol3_ending_for_answer(sVol3Save.bw1_ideology_choice) : VOL3_ENDING_NONE;
}

bool vol3_reunited(void)
{
    if (!sVol3SaveReady || sVol3Save.bw2_intro_pending != 0u) {
        return false;
    }
    if (sVol3Save.campaign_stage >= VOL3_STAGE_TRUE_ENDING) {
        return vol3_ending() == VOL3_ENDING_BOTH || vol3_ending() == VOL3_ENDING_NONE;
    }
    if (sVol3Save.campaign_stage == VOL3_STAGE_ACT1) {
        return sReunion ||
               (sVol3Save.bw1_completed != 0u &&
                (sVol3Save.header_flags & VOL3_HDR_FLAG_IRIS_CLEARED) != 0u);
    }
    return false;
}

bool vol3_vault1_is_claimable(void)
{
    if (!sVol3SaveReady || sVol3Save.bw2_intro_pending != 0u) {
        return false;
    }
    return vol3_reunited() ||
           (sVol3Save.bw1_completed != 0u &&
            sVol3Save.campaign_stage >= VOL3_STAGE_ACT3_HILBERT_FOUND);
}

bool vol3_partner_unlocked(void)
{
    if (!sVol3SaveReady || sVol3Save.bw2_intro_pending != 0u) {
        return false;
    }
    if (vol3_reunited()) {
        return true;
    }
    /* Unlocked in the present era once Hilbert joins in the Power Plant (stage >= 4).
     * During constrained BW1 Return #2 (stage < TRUE_ENDING in BW1 era), control stays locked to Hilbert. */
    return sVol3Save.campaign_stage >= VOL3_STAGE_ACT3_HILBERT_FOUND &&
           sVol3Save.campaign_stage < VOL3_STAGE_TRUE_ENDING && !vol3_is_bw1_era();
}

bool vol3_can_switch_trainer_in_zone(uint16_t zone_id)
{
    if (!vol3_partner_unlocked()) {
        return false;
    }
    /* Block manual SELECT switching inside pre-ending climax zones where the other protagonist
     * stands on-stage as a cutscene NPC (Ilex Forest z=1120) or only one protagonist is present
     * (Return #1 Giant Chasm z=604, Return #2 Accumula Plaza z=1677). */
    if (sVol3Save.campaign_stage < VOL3_STAGE_TRUE_ENDING &&
        (zone_id == 1120u || zone_id == 604u || zone_id == 1677u)) {
        return false;
    }
    return true;
}

bool vol3_can_switch_trainer(void)
{
    uint16_t zone_id = 0u;
#if defined(SDK_PORT_3DS)
    extern uint16_t vol3_fracture_get_active_zone_id(void);
    zone_id = vol3_fracture_get_active_zone_id();
#endif
    return vol3_can_switch_trainer_in_zone(zone_id);
}

static bool vol3_reunion_state_valid(void)
{
    return sVol3SaveReady && memcmp(sVol3Save.reunion.magic, "V3RE", 4u) == 0;
}

void vol3_save_reset_reunion(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    memset(&sVol3Save.reunion, 0, sizeof(sVol3Save.reunion));
    memcpy(sVol3Save.reunion.magic, "V3RE", 4u);
}

Vol3ReunionState *vol3_save_reunion(void)
{
    if (!vol3_reunion_state_valid()) {
        /* Saves where Hilbert already joined at Dragon's Den keep him and go on from the lit shrine. */
        bool joined = sVol3SaveReady && sVol3Save.campaign_stage >= VOL3_STAGE_ACT3_HILBERT_FOUND;
        vol3_save_reset_reunion();
        if (joined) {
            sVol3Save.reunion.escape_phase = VOL3_ESCAPE_JOINED;
            sVol3Save.reunion.chapter = VOL3_ACT3_CH_SHRINE_LIT;
        }
    }
    return &sVol3Save.reunion;
}

bool vol3_escape_active(void)
{
    return vol3_reunion_state_valid() && sVol3Save.reunion.escape_phase == VOL3_ESCAPE_ACTIVE;
}

uint8_t vol3_save_get_act3_chapter(void)
{
    return vol3_save_get_campaign_stage() >= VOL3_STAGE_ACT3_JOHTO ? vol3_save_reunion()->chapter
                                                                   : (uint8_t)VOL3_ACT3_CH_START;
}

void vol3_save_set_act3_chapter(uint8_t chapter)
{
    if (chapter <= VOL3_ACT3_CH_SHRINE_LIT) {
        vol3_save_reunion()->chapter = chapter;
    }
}

uint32_t vol3_save_park_base(void)
{
    return (sVol3Save.vault_generation & 1u) ? VOL3_VAULT_SLOT_A_OFFSET : VOL3_VAULT_SLOT_B_OFFSET;
}

bool vol3_playing_hilbert(void)
{
    if (vol3_escape_active() || vol3_partner_unlocked()) {
        return (sVol3Save.header_flags & VOL3_HDR_FLAG_HILBERT) != 0u;
    }
    return vol3_is_bw1_era();
}

bool vol3_same_trainer_name(const uint16_t *a, const uint16_t *b)
{
    for (unsigned i = 0; i < 8; ++i) {
        bool end_a = !a[i] || a[i] == 0xffffu;
        bool end_b = !b[i] || b[i] == 0xffffu;
        if (end_a || end_b) return end_a && end_b;
        if (a[i] != b[i]) return false;
    }
    return true;
}

uint32_t vol3_distinct_trainer_id(uint32_t id, uint32_t other)
{
    /* The trainer card and Pokémon summary show only the low half. */
    return (uint16_t)id == (uint16_t)other ? id ^ 1u : id;
}

void vol3_set_partner(const void *info, uint8_t accent)
{
    memcpy(sVol3Save.partner, info, sizeof(sVol3Save.partner));
    sVol3Save.header_flags = (uint16_t)((sVol3Save.header_flags & ~VOL3_HDR_PARTNER_ACCENT_MASK) |
                                        VOL3_HDR_FLAG_PARTNER | ((uint32_t)accent << VOL3_HDR_PARTNER_ACCENT_SHIFT));
}

uint8_t vol3_swap_partner(void *info, uint8_t accent)
{
    uint8_t old[sizeof(sVol3Save.partner)];
    memcpy(old, info, sizeof(old));
    memcpy(info, sVol3Save.partner, sizeof(old));
    uint8_t incoming = (uint8_t)(sVol3Save.header_flags >> VOL3_HDR_PARTNER_ACCENT_SHIFT);
    vol3_set_partner(old, accent);
    sVol3Save.header_flags ^= VOL3_HDR_FLAG_HILBERT;
    return incoming;
}

void vol3_store_events(const void *events)
{
    memcpy(sVol3Save.other_events, events, sizeof(sVol3Save.other_events));
}

/* Fly rebuilds actors and zone state. Keep the inactive script block in
 * V3BW so that only a normal save commits either side of a crossing. */
void vol3_cross_time(void *events, uint8_t cap)
{
    bool past = vol3_is_bw1_era();
    if (!past) sVol3Save.return_cap = cap;
    uint8_t *live = events;
    for (size_t i = 0; i < sizeof(sVol3Save.other_events); ++i) {
        uint8_t old = live[i];
        live[i] = sVol3Save.other_events[i];
        sVol3Save.other_events[i] = old;
    }
    vol3_set_active_era(past ? VOL3_ERA_BW2 : VOL3_ERA_BW1);
}

void vol3_save_reset_parked_daily(size_t flags, uint16_t first, uint16_t last, size_t respawn)
{
    for (uint16_t flag = first; flag <= last; ++flag)
        sVol3Save.other_events[flags + flag / 8u] &= (uint8_t)~(1u << (flag & 7u));
    sVol3Save.other_events[respawn] = 1u;
}

bool vol3_save_take_reunion(void)
{
    bool pending = sReunion;
    sReunion = false;
    return pending;
}

void vol3_save_clear_bw2_intro_pending(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    bool allow_legacy_reunion = (sVol3Save.campaign_stage == VOL3_STAGE_ACT1) ||
                                (sVol3Save.campaign_stage >= VOL3_STAGE_TRUE_ENDING);
    sReunion = allow_legacy_reunion &&
               (sVol3Save.bw2_intro_pending == VOL3_SCENE_RETURN ||
                sVol3Save.bw2_intro_pending == VOL3_SCENE_MEETING);
    if (sVol3Save.bw2_intro_pending == VOL3_SCENE_MEMORIES) {
        sVol3Save.header_flags |= VOL3_HDR_FLAG_HILBERT;
    } else if (sVol3Save.bw2_intro_pending != VOL3_SCENE_NONE) {
        sVol3Save.header_flags &= (uint16_t)~VOL3_HDR_FLAG_HILBERT;
    }
    sVol3Save.bw2_intro_pending = 0u;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

void vol3_static_on_flag_set(uint16_t flag, bool is_bw1_era)
{
    if (!sVol3SaveReady || !is_bw1_era) {
        return;
    }
    /* Only Vol. 3's dedicated BW1 shrine flags (0x0B08..0x0B1F, set strictly on BATTLE_RESULT_CAPTURE
     * in vol3_bw1_statics.c) may mark caught_statics via FlagSet. Vanilla NPC hide flags (bits 0..7, 32)
     * are initialized on Frame 1 by PlayerInitSetup and also toggled on KO/flee, so they are tracked
     * strictly on real capture via vol3_static_on_species_captured(). */
    uint16_t norm = flag;
    if (norm >= VOL3_BW1_FLAG_BASE && norm < (VOL3_BW1_FLAG_BASE + VOL3_BW1_FLAG_COUNT)) {
        norm = (uint16_t)(norm - VOL3_BW1_FLAG_BASE);
    }
    if (norm < 0x0B08u || norm > 0x0B1Fu) {
        return;
    }
    for (size_t i = 0u; i < (sizeof(kLinkedStatics) / sizeof(kLinkedStatics[0])); i++) {
        if (kLinkedStatics[i].bw1_flag == norm) {
            sVol3Save.caught_statics |= (1ull << kLinkedStatics[i].bit);
            return;
        }
    }
}

void vol3_static_on_species_captured(uint16_t species_id, uint8_t form, bool is_static_battle)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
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
            sVol3Save.caught_statics |= (1ull << kLinkedStatics[i].bit);
            return;
        }
    }
}

/* Vol. III curated overworld static suppression: retires the original quest actors,
 * suppresses the duplicate Celebi encounter, and clears Gen 6-9/Paradox/Ultra Beast/Tapu clutter
 * without modifying Vol. II data. */
static const uint16_t kVol3SuppressedBw2Flags[] = {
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
    /* Out-of-lore cameos removed in Vol. III (Leon, Diantha, Johto Team Flare, Kalos AZ, Alola/Ultra Space, Galactic/Distortion World) */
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
static const uint16_t kVol3PostgameOnlyBw2Flags[] = {
    0x3FD2u, /* Raikou */
    0x3FDFu, /* Entei */
    0x36A1u, /* Suicune */
    0x3FD9u, /* Ho-Oh */
    0x3643u, /* Lugia */
    0x3FE4u, 0x36DCu, 0x3FE9u, /* Sinjoh Ruins Arceus */
};

static bool vol3_u16_in_list(uint16_t val, const uint16_t *arr, size_t count)
{
    for (size_t i = 0u; i < count; ++i) {
        if (arr[i] == val) {
            return true;
        }
    }
    return false;
}

bool vol3_static_is_flag_suppressed(uint16_t flag, bool is_bw1_era)
{
    if (!sVol3SaveReady) {
        return false;
    }
    uint16_t norm = flag;
    if (is_bw1_era && norm >= VOL3_BW1_FLAG_BASE && norm < (VOL3_BW1_FLAG_BASE + VOL3_BW1_FLAG_COUNT)) {
        norm = (uint16_t)(norm - VOL3_BW1_FLAG_BASE);
    }
    if (!is_bw1_era) {
        /* Kanto town visits, the map switch and Vermilion locks are live during the story. */
        if (norm >= 0x3EC0u && norm <= 0x3ECBu) {
            return false;
        }
        /* Vol. III field actors use independent capture flags after the true ending. */
        if (norm >= 0x3E80u && norm <= 0x3EFFu) {
            return norm == 0x3EFFu || sVol3Save.campaign_stage < VOL3_STAGE_TRUE_ENDING;
        }
        if (vol3_u16_in_list(norm, kVol3SuppressedBw2Flags, sizeof(kVol3SuppressedBw2Flags) / sizeof(kVol3SuppressedBw2Flags[0]))) {
            return true;
        }
        /* Ho-Oh is caught during Act III, on the Bell Tower's roof. */
        if (norm == 0x3FD9u && vol3_save_get_act3_chapter() == VOL3_ACT3_CH_KIDNAPPED) {
            return false;
        }
        if (sVol3Save.campaign_stage < VOL3_STAGE_TRUE_ENDING &&
            vol3_u16_in_list(norm, kVol3PostgameOnlyBw2Flags, sizeof(kVol3PostgameOnlyBw2Flags) / sizeof(kVol3PostgameOnlyBw2Flags[0]))) {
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
            if ((sVol3Save.caught_statics & (1ull << kLinkedStatics[i].bit)) != 0ull) {
                return true;
            }
            if (is_bw1_era) {
                if (kLinkedStatics[i].bw1_requires_clear != 0u) {
                    return true;
                }
                if (kLinkedStatics[i].bw1_min_badges != 0u && vol3_bw1_badge_count() < kLinkedStatics[i].bw1_min_badges) {
                    return true;
                }
                /* Keldeo (bit 12, Moor of Icirrus) requires all three Swords of Justice (bits 0..2). */
                if (kLinkedStatics[i].bit == 12u && (sVol3Save.caught_statics & 0x7ull) != 0x7ull) {
                    return true;
                }
            }
            return false;
        }
    }
    return false;
}

bool vol3_static_is_bit_caught(uint8_t bit)
{
    if (!sVol3SaveReady || bit >= 64u) {
        return false;
    }
    return (sVol3Save.caught_statics & (1ull << bit)) != 0ull;
}

uint64_t vol3_static_get_mask(void)
{
    if (!sVol3SaveReady) {
        return 0ull;
    }
    return sVol3Save.caught_statics;
}

bool vol3_save_is_bw1_mega_ring_claimed(void)
{
    if (!sVol3SaveReady) {
        return false;
    }
    return sVol3Save.bw1_mega_ring_claimed != 0u;
}

void vol3_save_mark_bw1_mega_ring_claimed(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.bw1_mega_ring_claimed = 1u;
}

bool vol3_save_is_bw1_liberty_pass_claimed(void)
{
    return sVol3SaveReady && ((sVol3Save.header_flags & VOL3_HDR_FLAG_BW1_LIBERTY_PASS) != 0u);
}

void vol3_save_mark_bw1_liberty_pass_claimed(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.header_flags |= VOL3_HDR_FLAG_BW1_LIBERTY_PASS;
}

bool vol3_save_is_bw1_e4_cleared(void)
{
    return sVol3SaveReady && ((sVol3Save.header_flags & VOL3_HDR_FLAG_BW1_E4_CLEARED) != 0u);
}

void vol3_save_mark_bw1_e4_member_defeated(uint16_t e4_bit)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.header_flags |= e4_bit;
    if ((sVol3Save.header_flags & VOL3_HDR_FLAG_E4_ALL_MASK) == VOL3_HDR_FLAG_E4_ALL_MASK) {
        sVol3Save.header_flags |= VOL3_HDR_FLAG_BW1_E4_CLEARED;
    }
}

void vol3_save_mark_bw1_completed(uint8_t gender, uint8_t starter, const uint16_t *player_name_u16)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    bool returning_to_rosa = (sVol3Save.header_flags & VOL3_HDR_FLAG_IRIS_CLEARED) != 0u ||
                             sVol3Save.act2_fracture_vault_active != 0u ||
                             sVol3Save.campaign_stage == VOL3_STAGE_ACT2_FRACTURED;
    sVol3Save.bw1_completed = 1u;
    sVol3Save.bw2_intro_pending = returning_to_rosa
        ? VOL3_SCENE_RETURN : VOL3_SCENE_TWO_YEARS_LATER;
    sVol3Save.bw1_gender = gender;
    sVol3Save.bw1_starter = starter;
    sVol3Save.memory_link_flags = 0xFFFFFFFFu;
    if (player_name_u16 != NULL) {
        memset(sVol3Save.bw1_player_name, 0, sizeof(sVol3Save.bw1_player_name));
        for (size_t i = 0u; i < VOL3_PLAYER_NAME_MAX - 1u; i++) {
            sVol3Save.bw1_player_name[i] = player_name_u16[i];
            if (player_name_u16[i] == 0xFFFFu || player_name_u16[i] == 0u) {
                break;
            }
        }
    }
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

uint16_t vol3_save_get_vault_claimed_count(void)
{
    return sVol3SaveReady ? sVol3Save.vault_claimed_count : 0u;
}

void vol3_save_set_vault_claimed_count(uint16_t count)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.vault_claimed_count = count;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

void vol3_save_record_bw1_mega_stone(uint16_t item_id)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (item_id == 0u) {
        return;
    }
    for (uint8_t i = 0u; i < sVol3Save.bw1_mega_stone_count && i < VOL3_BW1_MEGA_STONE_MAX; i++) {
        if (sVol3Save.bw1_mega_stones[i] == item_id) {
            return;
        }
    }
    if (sVol3Save.bw1_mega_stone_count < VOL3_BW1_MEGA_STONE_MAX) {
        sVol3Save.bw1_mega_stones[sVol3Save.bw1_mega_stone_count++] = item_id;
    }
}

uint8_t vol3_save_get_bw1_mega_stone_count(void)
{
    if (!sVol3SaveReady) {
        return 0u;
    }
    return sVol3Save.bw1_mega_stone_count;
}

uint16_t vol3_save_get_bw1_mega_stone(uint8_t idx)
{
    if (!sVol3SaveReady || idx >= sVol3Save.bw1_mega_stone_count || idx >= VOL3_BW1_MEGA_STONE_MAX) {
        return 0u;
    }
    return sVol3Save.bw1_mega_stones[idx];
}

uint8_t *vol3_event_work_get_flag_byte(uint16_t flag, uint8_t *out_bit_shift)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (flag >= VOL3_BW1_FLAG_BASE && flag < (VOL3_BW1_FLAG_BASE + VOL3_BW1_FLAG_COUNT)) {
        uint16_t idx = (uint16_t)(flag - VOL3_BW1_FLAG_BASE);
        if (out_bit_shift != NULL) {
            *out_bit_shift = (uint8_t)(idx & 7u);
        }
        return &sVol3Save.bw1_flags[idx >> 3];
    }
    if (sVol3Save.active_era == VOL3_ERA_BW1 && flag >= 0x0064u && flag < VOL3_BW1_FLAG_COUNT) {
        if (out_bit_shift != NULL) {
            *out_bit_shift = (uint8_t)(flag & 7u);
        }
        return &sVol3Save.bw1_flags[flag >> 3];
    }
    return NULL;
}

uint16_t *vol3_event_work_get_work_ptr(uint16_t work)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (work == VOL3_WORK_CAMPAIGN_STAGE) {
        sVol3VirtualWorkStage = (uint16_t)vol3_save_get_campaign_stage();
        return &sVol3VirtualWorkStage;
    }
    if (work == VOL3_WORK_IDEOLOGY_CHOICE) {
        sVol3VirtualWorkIdeology = (uint16_t)vol3_save_get_ideology_choice();
        return &sVol3VirtualWorkIdeology;
    }
    if (work == VOL3_WORK_STORY_ACTION) {
        return &sVol3VirtualWorkActionResult;
    }
    if (work == VOL3_WORK_PLAYING_HILBERT) {
        sVol3VirtualWorkPlayingHilbert = vol3_playing_hilbert() ? 1u : 0u;
        return &sVol3VirtualWorkPlayingHilbert;
    }
    if (work == VOL3_WORK_DRAGON_PARADOX) {
        sVol3VirtualWorkDragonParadox = vol3_save_has_dragon_paradox() ? 1u : 0u;
        return &sVol3VirtualWorkDragonParadox;
    }
    if (work == VOL3_WORK_BW1_IDEOLOGY) {
        uint16_t raw = sVol3Save.bw1_works[VOL3_BW1_WORK_IDEOLOGY - 0x4000u];
        if (raw != VOL3_IDEOLOGY_TRUTH && raw != VOL3_IDEOLOGY_IDEALS) {
            uint8_t cur = vol3_save_get_ideology_choice();
            raw = (cur == VOL3_IDEOLOGY_TRUTH || cur == VOL3_IDEOLOGY_IDEALS) ? (uint16_t)cur : 0u;
        }
        sVol3VirtualWorkBw1Ideology = raw;
        return &sVol3VirtualWorkBw1Ideology;
    }
    if (work == VOL3_WORK_ACT3_CHAPTER) {
        sVol3VirtualWorkAct3Chapter = (uint16_t)vol3_save_get_act3_chapter();
        return &sVol3VirtualWorkAct3Chapter;
    }
    if (work >= VOL3_BW1_WORK_BASE && work < (VOL3_BW1_WORK_BASE + VOL3_BW1_WORK_COUNT)) {
        return &sVol3Save.bw1_works[work - VOL3_BW1_WORK_BASE];
    }
    if (sVol3Save.active_era == VOL3_ERA_BW1 && work >= 0x4020u && work < (0x4000u + VOL3_BW1_WORK_COUNT)) {
        return &sVol3Save.bw1_works[work - 0x4000u];
    }
    return NULL;
}

bool vol3_bw1_badge_get(uint8_t idx)
{
    if (!sVol3SaveReady || idx >= 8u) {
        return false;
    }
    return (sVol3Save.bw1_badges & (uint8_t)(1u << idx)) != 0u;
}

void vol3_bw1_badge_set(uint8_t idx)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (idx < 8u) {
        sVol3Save.bw1_badges |= (uint8_t)(1u << idx);
    }
}

uint8_t vol3_bw1_badge_count(void)
{
    if (!sVol3SaveReady) {
        return 0u;
    }
    uint8_t n = 0u;
    for (uint8_t i = 0u; i < 8u; i++) {
        if (sVol3Save.bw1_badges & (uint8_t)(1u << i)) {
            n++;
        }
    }
    return n;
}

const Vol3SaveState *vol3_save_get_state(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    return &sVol3Save;
}

void vol3_timeskip_archive_bw1_team(const uint8_t *raw_mons, uint8_t count,
                                    uint8_t gender, uint8_t starter,
                                    const uint16_t *player_name_u16)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    if (count > VOL3_LEGACY_BOX_MAX_MONS) {
        count = VOL3_LEGACY_BOX_MAX_MONS;
    }
    sVol3Save.legacy_box_count = count;
    if (raw_mons != NULL && count > 0u) {
        memcpy(sVol3Save.legacy_box_mons, raw_mons, (size_t)count * VOL3_PARTY_MON_RAW_BYTES);
    }
    sVol3Save.bw1_gender = gender;
    sVol3Save.bw1_starter = starter;
    memset(sVol3Save.bw1_player_name, 0, sizeof(sVol3Save.bw1_player_name));
    if (player_name_u16 != NULL) {
        for (size_t i = 0u; i < 8u; i++) {
            sVol3Save.bw1_player_name[i] = player_name_u16[i];
        }
    }
    bool returning_to_rosa = (sVol3Save.header_flags & VOL3_HDR_FLAG_IRIS_CLEARED) != 0u ||
                             sVol3Save.act2_fracture_vault_active != 0u ||
                             sVol3Save.campaign_stage == VOL3_STAGE_ACT2_FRACTURED;
    sVol3Save.bw1_completed = 1u;
    sVol3Save.bw2_intro_pending = returning_to_rosa
        ? VOL3_SCENE_RETURN : VOL3_SCENE_TWO_YEARS_LATER;
    sVol3Save.memory_link_flags = 0xFFFFFFFFu;
    sVol3Save.active_era = VOL3_ERA_BW2;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}

bool vol3_legacy_box_has_unclaimed_team(void)
{
    if (!sVol3SaveReady) {
        return false;
    }
    return sVol3Save.bw1_completed != 0u &&
           sVol3Save.vault_unlocked == 0u &&
           (sVol3Save.vault_mon_count > 0u || sVol3Save.legacy_box_count > 0u);
}

void vol3_legacy_box_mark_claimed(void)
{
    if (!sVol3SaveReady) {
        vol3_save_reset_all();
    }
    sVol3Save.vault_unlocked = 1u;
    sVol3Save.legacy_box_unlocked = 1u;
    vol3_compute_sha256(&sVol3Save, sVol3Save.sha256);
}
