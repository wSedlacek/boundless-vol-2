#ifndef VOL3_BATTLE_BACKGROUNDS_H
#define VOL3_BATTLE_BACKGROUNDS_H

#include "vol3_bw1_offsets.h"

enum Vol3Landscape {
    VOL3_BG_KEEP_BACKGROUND, VOL3_BG_MEADOW, VOL3_BG_COUNTRY,
    VOL3_BG_WOODS, VOL3_BG_CAVERN, VOL3_BG_POND,
    VOL3_BG_COAST, VOL3_BG_COAST_ROAD, VOL3_BG_MARSH
};

static inline enum Vol3Landscape vol3_landscape(uint16_t zone)
{
    // Kanto uses the stable save order in kanto_region.ZONE, not Heartfelt map IDs.
    if (zone >= VOL3_KANTO_ZONE_BASE) {
        switch (zone - VOL3_KANTO_ZONE_BASE) {
        case 0: case 1: case 4: case 5: case 6: case 7:
        case 18: case 19: case 20: case 35:
            return VOL3_BG_MEADOW;
        case 2: case 3: case 8: case 9: case 10: case 12: case 13: case 14: case 34:
            return VOL3_BG_COUNTRY;
        case 31: case 32: case 33: case 202: case 203:
            return VOL3_BG_COAST;
        case 37: case 38: case 39: case 104: case 108:
            return VOL3_BG_CAVERN;
        case 42:
            return VOL3_BG_WOODS;
        default:
            return VOL3_BG_KEEP_BACKGROUND;
        }
    }

    // Unova shares many raw map numbers, but the two Victory Roads differ.
    if (VOL3_IS_BW1_ZONE(zone)) {
        zone -= VOL3_BW1_ZONE_BASE;
        switch (zone) {
        case 215: case 216: case 217: case 352: case 353: case 354:
            return VOL3_BG_CAVERN;
        case 355: case 358:
            return VOL3_BG_COUNTRY;
        }
    } else {
        switch (zone) {
        case 427: case 1034: case 1044: case 1053: case 1055:
            return VOL3_BG_POND;
        case 437: case 444: case 445: case 446:
        case 1027: case 1032: case 1033: case 1036: case 1039: case 1041:
        case 1042: case 1043: case 1045: case 1046: case 1179:
            return VOL3_BG_MEADOW;
        case 474: case 475: case 622: case 623: case 1037: case 1048:
        case 1050: case 1052: case 1054: case 1168: case 1246:
            return VOL3_BG_COUNTRY;
        case 1178: case 1234:
            return VOL3_BG_COAST_ROAD;
        case 463: case 465: case 1024: case 1061: case 1079: case 1080: case 1228:
            return VOL3_BG_COAST;
        case 614: case 1120:
            return VOL3_BG_WOODS;
        case 228: case 515: case 516: case 587: case 590: case 591: case 593:
        case 594: case 596: case 1113: case 1114: case 1115: case 1123: case 1124:
        case 1219: case 1220: case 1221: case 1222: case 1223: case 1224:
        case 1225: case 1227: case 1247:
            return VOL3_BG_CAVERN;
        }
    }
    switch (zone) {
    case 6:
        return VOL3_BG_POND;
    case 154: case 317: case 319: case 321: case 368:
        return VOL3_BG_MEADOW;
    case 329: case 331: case 337: case 365: case 374: case 378: case 383:
        return VOL3_BG_COUNTRY;
    case 155: case 385:
        return VOL3_BG_WOODS;
    case 324: case 325: case 333: case 334:
        return VOL3_BG_CAVERN;
    case 240: case 370: case 387: case 412: case 423:
        return VOL3_BG_COAST;
    case 113: case 345: case 346:
        return VOL3_BG_MARSH;
    default:
        return VOL3_BG_KEEP_BACKGROUND;
    }
}

static inline uint8_t vol3_regional_scene(uint16_t zone, unsigned terrain, unsigned season)
{
    enum Vol3Landscape area = vol3_landscape(zone);
    switch (terrain) {
    case 0: case 5: // short or tall grass
        if (area == VOL3_BG_WOODS) return 84;
        if (area == VOL3_BG_MEADOW) return 74;
        if (area == VOL3_BG_COUNTRY || area == VOL3_BG_COAST_ROAD) return 71;
        break;
    case 6:
        if (area == VOL3_BG_CAVERN) return 80;
        if (area == VOL3_BG_COAST || area == VOL3_BG_COAST_ROAD) return 105;
        if (area == VOL3_BG_COUNTRY) return 87;
        if (area == VOL3_BG_POND || area == VOL3_BG_MEADOW || area == VOL3_BG_WOODS) return 90;
        break;
    case 8:
        if (area == VOL3_BG_COAST || area == VOL3_BG_COAST_ROAD) return 108;
        break;
    case 3: case 9:
        if (area == VOL3_BG_MARSH && season != 3) return 147;
        break;
    case 10:
        if (area == VOL3_BG_CAVERN) return 80;
        break;
    }
    return 0;
}

#endif
