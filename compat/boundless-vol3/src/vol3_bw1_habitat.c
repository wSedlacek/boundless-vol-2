#include "vol3_bw1_habitat.h"
#include "vol3_bw1_offsets.h"
#include "vol3_campaign.h"
#include "vol3_save_timeskip.h"

#include "app/pokedex/pokedex_habitat.h"
#include "app/town_map/town_map_util.h"
#include "constants/arc.h"
#include "field/player/player_state.h"
#include "field/script/script_command_leaves.h"
#include "gfl/archive/archive_arc_util.h"
#include "gfl/graphics/graphics_bg_system.h"
#include "nitro/gx.h"
#include "gfl/archive/archive_arc_tool.h"
#include "system/game/game_event_work.h"
#include "system/zone/zone_data.h"

#define VOL3_HABITAT_MAX_PLACES 64
#define VOL3_HABITAT_MAX_ZONES  256
#define VOL3_HABITAT_NO_FILE    0xFFu
#define VOL3_ZONE_BELL_TOWER_ROOF 1216u

_Static_assert(VOL3_BW1_HABITAT_FLAG + VOL3_HABITAT_MAX_PLACES <= VOL3_BW1_NUZLOCKE_FLAG &&
                   VOL3_BW1_NUZLOCKE_FLAG + VOL3_HABITAT_MAX_PLACES <= VOL3_BW1_FLAG_COUNT,
               "Act I habitat and Nuzlocke flags must fit past BW1's own flags");

/* Matches BW1_HABITAT_ENTRY in tools/vol3/build_vol3_pak.py. */
typedef struct {
    u16 zone;
    u8 file;
    u8 visitIndex;
    u8 slot;
    u8 padding[3];
} Vol3HabitatRecord;

static struct {
    bool loaded;
    bool johto;
    bool sinnoh;
    u16 placeCount;
    u16 zoneCount;
    PokedexHabitatTableEntry entries[VOL3_HABITAT_MAX_PLACES];
    u8 slot[VOL3_HABITAT_MAX_PLACES];
    u16 zones[VOL3_HABITAT_MAX_ZONES][2]; /* zone, the place's listed zone */
} sHabitat;

static bool sJohto;
static bool sSinnoh;

bool vol3_habitat_sinnoh(void)
{
    return sSinnoh;
}

static void vol3_habitat_load(bool johto)
{
    u16 table = sSinnoh ? VOL3_SINNOH_HABITAT_TABLE_FILE : VOL3_BW1_HABITAT_TABLE_FILE + johto;
    sHabitat.placeCount = sHabitat.zoneCount = 0;
    sHabitat.johto = johto;
    sHabitat.sinnoh = sSinnoh;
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
        places > (sSinnoh ? VOL3_HABITAT_MAX_PLACES : 54) || zones > VOL3_HABITAT_MAX_ZONES ||
        size < sizeof(header) + recordsSize + zones * 4u) {
        return;
    }
    for (u16 i = 0; i < places; i++) {
        Vol3HabitatRecord rec;
        GFL_ArcSystemReadRange(&rec, ARCID_POKEDEX_HABITAT, table,
                               sizeof(header) + i * sizeof(rec), sizeof(rec));
        // Extra Act I pages use spare stamps but share their dungeon's original visit and Nuzlocke flags.
        u16 visit = sSinnoh || johto ? i : rec.visitIndex;
        if (visit > i || (!sSinnoh && !johto && visit >= 50)) return;
        u16 stamp = sSinnoh ? 178 + i : johto ? 121 + i : i < 51 ? 70 + i : 175 + i - 51;
        if (rec.slot != stamp) return;
        sHabitat.entries[i].flag = sSinnoh ? VOL3_SINNOH_HABITAT_FLAG + i
            : (u16)(VOL3_BW1_FLAG_BASE + (johto ? 0 : VOL3_BW1_HABITAT_FLAG) + visit);
        sHabitat.entries[i].zone = rec.zone;
        sHabitat.entries[i].file = rec.file;
        sHabitat.slot[i] = rec.slot;
    }
    GFL_ArcSystemReadRange(sHabitat.zones, ARCID_POKEDEX_HABITAT, table,
                           sizeof(header) + recordsSize, zones * 4u);
    sHabitat.placeCount = places;
    sHabitat.zoneCount = zones;
}

bool vol3_habitat_active(void)
{
    bool johto = vol3_habitat_johto();
    if (!vol3_is_bw1_era() && !johto && !sSinnoh) {
        return false;
    }
    if (!sHabitat.loaded || sHabitat.johto != johto || sHabitat.sinnoh != sSinnoh) {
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
    if (sHabitat.johto || sHabitat.sinnoh) return vol3_habitat_index_for_zone(placeZone);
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

bool vol3_habitat_sinnoh_reward(GameData *gameData)
{
    if (!gameData || !sSinnoh || !vol3_habitat_active()) return false;
    u16 zone = PlayerState_GetZoneID(GameData_GetPlayerState(gameData));
    u8 category;
    switch (zone - VOL3_SINNOH_ZONE_BASE) {
    case 288: case 346: case 354: category = 0; break;
    case 373: category = 1; break;
    default: return false;
    }
    int index = vol3_habitat_index_for_zone(zone);
    if (index < 0) return false;
    // The native script command only searches Unova's fixed 57-entry directory.
    u8 file = sHabitat.entries[index].file;
    u32 size = GFL_ArcSystemGetDataLength(ARCID_POKEDEX_HABITAT, file);
    HabitatList list;
    if (size < 10 || size > sizeof(list)) return false;
    GFL_ArcSystemRead(&list, ARCID_POKEDEX_HABITAT, file);
    if (!list.unk00[3 + category] || !list.count || size != 10 + list.count * sizeof(HabitatListEntry))
        return false;
    return CheckHabitatList(&list, GameData_GetPokedex(gameData), category, FALSE);
}

void vol3_habitat_on_zone_enter(GameData *gameData, u16 zone)
{
    sSinnoh = VOL3_IS_SINNOH_ZONE(zone);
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
    /* The story can't continue without Ho-Oh, so it doesn't use up the Bell Tower's encounter. */
    if (zone == VOL3_ZONE_BELL_TOWER_ROOF && vol3_save_get_act3_chapter() == VOL3_ACT3_CH_KIDNAPPED) {
        *outFlag = 0u;
        return true;
    }
    if (VOL3_IS_SINNOH_ZONE(zone)) {
        bool prev = sSinnoh;
        sSinnoh = true;
        int index = vol3_habitat_active() ? vol3_habitat_index_for_zone(zone) : -1;
        sSinnoh = prev;
        *outFlag = (index >= 0 && index < VOL3_HABITAT_MAX_PLACES)
                       ? (u16)(VOL3_SINNOH_NUZLOCKE_FLAG + (u16)index)
                       : 0u;
        return true;
    }
    if (!VOL3_IS_BW1_ZONE(zone)) {
        return false;
    }
    int index = vol3_habitat_active() ? vol3_habitat_index_for_zone(zone) : -1;
    *outFlag = index < 0 ? 0u : (u16)(sHabitat.entries[index].flag - VOL3_BW1_HABITAT_FLAG + VOL3_BW1_NUZLOCKE_FLAG);
    return true;
}

bool vol3_habitat_johto(void)
{
    return !vol3_is_bw1_era() && sJohto;
}

u16 vol3_habitat_map_zone(GameData *gameData, u16 zone)
{
    if (sSinnoh) {
        if (zone == VOL3_SINNOH_ZONE_BASE + 271) return VOL3_SINNOH_ZONE_BASE + 267;
        if (zone == VOL3_SINNOH_ZONE_BASE + 513) return VOL3_SINNOH_ZONE_BASE + 286;
        int index = vol3_habitat_index_for_zone(zone);
        return index < 0 ? zone : sHabitat.entries[index].zone;
    }
    if (vol3_habitat_johto()) {
        int index = vol3_habitat_index_for_zone(zone);
        if (index >= 0) zone = sHabitat.entries[index].zone;
        switch (zone) {
        case 1108: return 1107; /* Sprout Tower */
        case 1113: case 1115: return 1113; /* Union Cave */
        case 1123: return 1122; /* Slowpoke Well */
        case 1182: return 1238; /* Dragon's Den */
        case 1207: case 1214: return 1099; /* Bell Tower */
        }
    }
    return TownMap_GetMapZone(gameData, zone);
}

static void load_map_tiles(ArcTool *arc, u32 file, u8 bg)
{
    u32 size = GFL_ArcToolGetDataLength(arc, file);
    void *tiles = GFL_ArcToolReadHeapNew(arc, file, HEAPID_POKEDEX_HABITAT);
    GFL_BGSystemLoadChar(bg, tiles, size, 0);
    GFL_HeapFree(tiles);
}

void vol3_habitat_load_map(ArcTool *arc)
{
    const u32 base = VOL3_HABITAT_MAP_BASE;
    if (vol3_habitat_johto()) {
        u32 palette[128];
        GFL_ArcToolReadRange(arc, base + 5, 0, sizeof(palette), palette);
        GXS_BeginLoadBGExtPltt();
        GXS_LoadBGExtPltt(palette, 0x4000, sizeof(palette));
        GXS_EndLoadBGExtPltt();
        GFL_G2DIOLoadArcNCLRDefault(arc, 21, PALTYPE_SUB_BG_EX, 0x6000, 0, HEAPID_POKEDEX_HABITAT);
        load_map_tiles(arc, base + 2, 6);
        load_map_tiles(arc, base + 4, 7);
        GFL_ArcToolReadRange(arc, base + 1, 0, 0x1000, GFL_BGSystemIsScriptHeapExists(6));
        GFL_ArcToolReadRange(arc, base + 3, 0, 0x800, GFL_BGSystemIsScriptHeapExists(7));
    } else {
        GFL_ArcToolReadRange(arc, base, 0, 0x1000, GFL_BGSystemIsScriptHeapExists(6));
    }
}
