#include "vol3_bw1_habitat.h"
#include "vol3_bw1_offsets.h"
#include "vol3_campaign.h"
#include "vol3_save_timeskip.h"

#include "constants/arc.h"
#include "gfl/archive/archive_arc_tool.h"
#include "system/game/game_event_work.h"
#include "system/zone/zone_data.h"

#define VOL3_HABITAT_MAX_PLACES 64
#define VOL3_HABITAT_MAX_ZONES  256
#define VOL3_HABITAT_NO_FILE    0xFFu

_Static_assert(VOL3_BW1_HABITAT_FLAG + VOL3_HABITAT_MAX_PLACES <= VOL3_BW1_NUZLOCKE_FLAG &&
                   VOL3_BW1_NUZLOCKE_FLAG + VOL3_HABITAT_MAX_PLACES <= VOL3_BW1_FLAG_COUNT,
               "Act I habitat and Nuzlocke flags must fit past BW1's own flags");

/* Matches BW1_HABITAT_ENTRY in tools/vol3/build_vol3_pak.py. */
typedef struct {
    u16 zone;
    u8 file;
    u8 bw2File;
    u8 slot;
    u8 padding[3];
} Vol3HabitatRecord;

static struct {
    bool loaded;
    bool johto;
    u16 placeCount;
    u16 zoneCount;
    PokedexHabitatTableEntry entries[VOL3_HABITAT_MAX_PLACES];
    u8 slot[VOL3_HABITAT_MAX_PLACES];
    u16 zones[VOL3_HABITAT_MAX_ZONES][2]; /* zone, the place's listed zone */
} sHabitat;

static bool sJohto;

static void vol3_habitat_load(bool johto)
{
    u16 table = VOL3_BW1_HABITAT_TABLE_FILE + johto;
    sHabitat.placeCount = sHabitat.zoneCount = 0;
    sHabitat.johto = johto;
    u8 header[8];
    u32 size = GFL_ArcSystemGetDataLength(ARCID_POKEDEX_HABITAT, table);

    sHabitat.loaded = true;
    if (size < sizeof(header)) {
        return;
    }
    GFL_ArcSystemReadRange(header, ARCID_POKEDEX_HABITAT, table, 0, sizeof(header));
    u16 places = (u16)(header[4] | (header[5] << 8));
    u16 zones = (u16)(header[6] | (header[7] << 8));
    u32 recordsSize = places * sizeof(Vol3HabitatRecord);
    if (header[0] != 'V' || header[1] != '3' || header[2] != 'H' || header[3] != 'B' ||
        places > (johto ? 57 : 51) || zones > VOL3_HABITAT_MAX_ZONES ||
        size < sizeof(header) + recordsSize + zones * 4u) {
        return;
    }
    for (u16 i = 0; i < places; i++) {
        Vol3HabitatRecord rec;
        GFL_ArcSystemReadRange(&rec, ARCID_POKEDEX_HABITAT, table,
                               sizeof(header) + i * sizeof(rec), sizeof(rec));
        sHabitat.entries[i].flag = (u16)(VOL3_BW1_FLAG_BASE + (johto ? 0 : VOL3_BW1_HABITAT_FLAG) + i);
        sHabitat.entries[i].zone = rec.zone;
        sHabitat.entries[i].file = rec.file;
        if (rec.slot != (johto ? 121 : 70) + i) return;
        sHabitat.slot[i] = rec.slot;
    }
    GFL_ArcSystemReadRange(sHabitat.zones, ARCID_POKEDEX_HABITAT, table,
                           sizeof(header) + recordsSize, zones * 4u);
    sHabitat.placeCount = places;
    sHabitat.zoneCount = zones;
}

bool vol3_habitat_active(void)
{
    bool johto = !vol3_is_bw1_era() && sJohto;
    if (!vol3_is_bw1_era() && !johto) {
        return false;
    }
    if (!sHabitat.loaded || sHabitat.johto != johto) {
        vol3_habitat_load(johto);
    }
    return sHabitat.placeCount != 0;
}

int vol3_habitat_count(void)
{
    return sHabitat.placeCount;
}

const PokedexHabitatTableEntry *vol3_habitat_entry(int index)
{
    return &sHabitat.entries[index];
}

int vol3_habitat_index_for_zone(u16 zone)
{
    for (u16 i = 0; i < sHabitat.zoneCount; i++) {
        if (sHabitat.zones[i][0] == zone) {
            zone = sHabitat.zones[i][1];
            break;
        }
    }
    for (u16 i = 0; i < sHabitat.placeCount; i++) {
        if (sHabitat.entries[i].zone == zone) {
            return i;
        }
    }
    return -1;
}

int vol3_habitat_index_for_place(u16 placeZone)
{
    if (sHabitat.johto) return vol3_habitat_index_for_zone(placeZone);
    u16 zone = vol3_relocate_bw1_zone_if_needed(placeZone);
    int index = vol3_habitat_index_for_zone(zone);
    if (index >= 0) {
        return index;
    }
    /* A town map place's own zone may have no wild Pokémon (a cave's entrance): match its area by name. */
    u16 name = ZoneData_GetPlaceNameID(zone);
    for (u16 i = 0; i < sHabitat.placeCount; i++) {
        if (ZoneData_GetPlaceNameID(sHabitat.entries[i].zone) == name) {
            return i;
        }
    }
    return -1;
}

int vol3_habitat_slot(int index)
{
    return sHabitat.slot[index];
}

void vol3_habitat_on_zone_enter(GameData *gameData, u16 zone)
{
    sJohto = (zone >= 1024 && zone < VOL3_BW1_ZONE_BASE) || (zone >= 617 && zone <= 625);
    if (!vol3_is_bw1_era() && !sJohto) {
        static const u16 extra[] = {584, 228, 614, 616, 635, 636};
        for (unsigned i = 0; i < sizeof(extra) / sizeof(extra[0]); ++i) {
            if (zone == extra[i]) EventWork_FlagSet(GameData_GetEventWork(gameData), VOL3_BW1_FLAG_BASE + 64 + i);
        }
    }
    if (!vol3_habitat_active()) {
        return;
    }
    int index = vol3_habitat_index_for_zone(zone);
    if (index >= 0) {
        EventWork_FlagSet(GameData_GetEventWork(gameData), sHabitat.entries[index].flag);
    }
}

bool vol3_bw1_nuzlocke_area_flag(u16 zone, u16 *outFlag)
{
    if (!VOL3_IS_BW1_ZONE(zone)) {
        return false;
    }
    int index = vol3_habitat_active() ? vol3_habitat_index_for_zone(zone) : -1;
    *outFlag = index < 0 ? 0u : (u16)(VOL3_BW1_FLAG_BASE + VOL3_BW1_NUZLOCKE_FLAG + index);
    return true;
}
