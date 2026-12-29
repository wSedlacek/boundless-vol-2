#ifndef UNWRITTEN_BATTLE_BACKGROUNDS_H
#define UNWRITTEN_BATTLE_BACKGROUNDS_H

#include "unwritten_bw1_offsets.h"

enum UnwrittenLandscape {
    UNWRITTEN_BG_KEEP_BACKGROUND, UNWRITTEN_BG_MEADOW, UNWRITTEN_BG_COUNTRY,
    UNWRITTEN_BG_WOODS, UNWRITTEN_BG_CAVERN, UNWRITTEN_BG_POND,
    UNWRITTEN_BG_COAST, UNWRITTEN_BG_COAST_ROAD, UNWRITTEN_BG_MARSH
};

static inline enum UnwrittenLandscape unwritten_landscape(uint16_t zone)
{
    // Kanto uses the stable save order in kanto_region.ZONE, not Heartfelt map IDs.
    if (zone >= UNWRITTEN_KANTO_ZONE_BASE) {
        switch (zone - UNWRITTEN_KANTO_ZONE_BASE) {
        case 0: case 1: case 4: case 5: case 6: case 7:
        case 18: case 19: case 20: case 35:
            return UNWRITTEN_BG_MEADOW;
        case 2: case 3: case 8: case 9: case 10: case 12: case 13: case 14: case 34:
            return UNWRITTEN_BG_COUNTRY;
        case 31: case 32: case 33: case 202: case 203:
            return UNWRITTEN_BG_COAST;
        case 37: case 38: case 39: case 104: case 108:
            return UNWRITTEN_BG_CAVERN;
        case 42:
            return UNWRITTEN_BG_WOODS;
        default:
            return UNWRITTEN_BG_KEEP_BACKGROUND;
        }
    }

    // Unova shares many raw map numbers, but the two Victory Roads differ.
    if (UNWRITTEN_IS_BW1_ZONE(zone)) {
        zone -= UNWRITTEN_BW1_ZONE_BASE;
        switch (zone) {
        case 215: case 216: case 217: case 352: case 353: case 354:
            return UNWRITTEN_BG_CAVERN;
        case 355: case 358:
            return UNWRITTEN_BG_COUNTRY;
        }
    } else {
        switch (zone) {
        case 427: case 1034: case 1044: case 1053: case 1055:
            return UNWRITTEN_BG_POND;
        case 437: case 444: case 445: case 446:
        case 1027: case 1032: case 1033: case 1036: case 1039: case 1041:
        case 1042: case 1043: case 1045: case 1046: case 1179:
            return UNWRITTEN_BG_MEADOW;
        case 474: case 475: case 622: case 623: case 1037: case 1048:
        case 1050: case 1052: case 1054: case 1168: case 1246:
            return UNWRITTEN_BG_COUNTRY;
        case 1178: case 1234:
            return UNWRITTEN_BG_COAST_ROAD;
        case 463: case 465: case 1024: case 1061: case 1079: case 1080: case 1228:
            return UNWRITTEN_BG_COAST;
        case 614: case 1120:
            return UNWRITTEN_BG_WOODS;
        case 228: case 515: case 516: case 587: case 590: case 591: case 593:
        case 594: case 596: case 1113: case 1114: case 1115: case 1123: case 1124:
        case 1219: case 1220: case 1221: case 1222: case 1223: case 1224:
        case 1225: case 1227: case 1247:
            return UNWRITTEN_BG_CAVERN;
        }
    }
    switch (zone) {
    case 6:
        return UNWRITTEN_BG_POND;
    case 154: case 317: case 319: case 321: case 368:
        return UNWRITTEN_BG_MEADOW;
    case 329: case 331: case 337: case 365: case 374: case 378: case 383:
        return UNWRITTEN_BG_COUNTRY;
    case 155: case 385:
        return UNWRITTEN_BG_WOODS;
    case 324: case 325: case 333: case 334:
        return UNWRITTEN_BG_CAVERN;
    case 240: case 370: case 387: case 412: case 423:
        return UNWRITTEN_BG_COAST;
    case 113: case 345: case 346:
        return UNWRITTEN_BG_MARSH;
    default:
        return UNWRITTEN_BG_KEEP_BACKGROUND;
    }
}

/* Map indoor gyms, villain HQs, towers, volcanoes, ice temples, ruins, and
 * Indigo Plateau halls across Unova (BW1/BW2), Johto, and Kanto onto matching
 * Platinum Reforged battle scenes (scenes 27..157). */
static inline uint8_t unwritten_landmark_scene(uint16_t zone)
{
    /* Kanto overworld Gyms (kanto_region.ZONE offsets) */
    if (zone >= UNWRITTEN_KANTO_ZONE_BASE) {
        switch (zone - UNWRITTEN_KANTO_ZONE_BASE) {
        case 120: return 152; /* Pewter Gym (Brock - Rock) -> Oreburgh Gym */
        case 90:  return 56;  /* Cerulean Gym (Misty - Water) -> Pastoria Gym */
        case 50:  return 59;  /* Vermilion Gym (Lt. Surge - Electric) -> Sunyshore Gym */
        case 69:  return 153; /* Celadon Gym (Erika - Grass) -> Eterna Gym */
        case 127: return 155; /* Fuchsia Gym (Janine - Poison) -> Hearthome Shadow Gym */
        case 79:  return 64;  /* Saffron Gym (Sabrina - Psychic) -> Lucian Psychic Hall */
        case 113: return 63;  /* Seafoam Gym (Blaine - Fire) -> Flint Fire Hall */
        case 136: return 67;  /* Viridian Gym (Blue) -> Battleground */
        default:  return 0;
        }
    }

    /* Act I BW1 Unova Gyms & Landmarks share raw IDs + UNWRITTEN_BW1_ZONE_BASE */
    uint16_t z = UNWRITTEN_IS_BW1_ZONE(zone) ? (uint16_t)(zone - UNWRITTEN_BW1_ZONE_BASE) : zone;

    /* Unova Gyms (both BW1 Act I and BW2 Act II) */
    switch (z) {
    case 489: return 27;  /* Aspertia Gym (Cheren) -> Trainers' School */
    case 7:   return 43;  /* Striaton Gym -> Restaurant */
    case 18:  return 42;  /* Nacrene Gym -> Mansion / Museum */
    case 29:
    case 488: return 153; /* Castelia Gym (Burgh) -> Eterna Forest Gym */
    case 97:  return 152; /* Driftveil Gym (Clay) -> Oreburgh Mine Gym */
    case 108: return 28;  /* Mistralton Gym (Skyla) -> Valley Windworks */
    case 114: return 58;  /* Icirrus Gym (Brycen) -> Snowpoint Ice Gym */
    case 121: return 65;  /* Opelucid Gym (Drayden) -> Grand Champion Hall */
    case 466: return 56;  /* Humilau Gym (Marlon) -> Pastoria Water Gym */
    default: break;
    }

    /* Unova Dungeons, Towers, Villain Bases & Facilities */
    if (z >= 531u && z <= 542u) return 150; /* Reversal Mountain Interior -> Stark Mountain Volcano */
    if (z == 461u) return 144;              /* Reversal Mountain Exterior -> Stark Mountain Exterior */
    if ((z >= 200u && z <= 204u) || z == 509u) return 151; /* Twist Mountain Caverns -> Snowpoint Ice Temple */
    if (z == 198u || z == 199u || z == 298u) return 114;   /* Twist Mountain Exterior -> Mt. Coronet Snow */
    if (z == 462u || (z >= 510u && z <= 514u) || (z >= 569u && z <= 572u)) return 35; /* Strange House -> Old Chateau */
    if ((z >= 338u && z <= 342u) || (z >= 207u && z <= 212u)) return 40; /* Celestial & Dragonspiral Towers -> Lost Tower */
    if (z == 239u) return 45;               /* P2 Laboratory -> Galactic Lab */
    if (z >= 264u && z <= 276u) return 48;  /* N's Castle -> Galactic Command Hall */
    if (z == 456u || z == 457u || (z >= 506u && z <= 508u)) return 44; /* Virbank Complex & Clay Tunnel -> Fuego Ironworks */
    if ((z >= 160u && z <= 177u) || (z >= 503u && z <= 505u) || (z >= 495u && z <= 499u)) return 80; /* Relic Castle/Passage & Sewers -> Ruins Cavern */
    if (z == 75u || z == 76u) return 68;    /* Battle Subway -> Battle Tower */
    if (z == 192u || z == 193u || (z >= 479u && z <= 486u) || z == 493u) return 67; /* PWT & Black Tower -> Battleground */
    if (z == 376u || z == 584u) return 111; /* Abundant Shrine & Nature Preserve -> Flower Meadow */

    if (UNWRITTEN_IS_BW1_ZONE(zone)) {
        return 0;
    }

    /* Johto Gyms, Indigo Plateau, Villain Bases & Towers */
    switch (zone) {
    case 1110: case 1111: return 28;  /* Violet Gym (Falkner) -> Valley Windworks */
    case 1125: case 1126: return 153; /* Azalea Gym (Bugsy) -> Eterna Forest Gym */
    case 1146:            return 41;  /* Goldenrod Gym (Whitney) -> Boutique Café Hall */
    case 1098:            return 154; /* Ecruteak Gym (Morty) -> Hearthome Ghost Gym */
    case 1087:            return 157; /* Cianwood Gym (Chuck) -> Veilstone Fighting Gym */
    case 1076:            return 57;  /* Olivine Gym (Jasmine) -> Canalave Steel Gym */
    case 1162: case 1163: case 1164: return 58; /* Mahogany Gym (Pryce) -> Snowpoint Ice Gym */
    case 1172:            return 65;  /* Blackthorn Gym (Clair) -> Grand Dragon Hall */
    case 1198:            return 64;  /* Indigo Plateau (Will - Psychic) */
    case 1199:            return 61;  /* Indigo Plateau (Koga - Poison/Bug) */
    case 1200:            return 62;  /* Indigo Plateau (Bruno - Rock/Ground) */
    case 1201:            return 63;  /* Indigo Plateau (Karen - Dark/Fire) */
    case 1202: case 1203: return 65;  /* Indigo Plateau (Champion Lance) */
    case 1159: case 1160: case 1161: return 46; /* Team Rocket HQ (Mahogany) -> Galactic HQ */
    case 1217:            return 47;  /* Goldenrod Radio Tower -> Galactic Tower */
    case 1092: case 1093: return 35;  /* Burned Tower -> Old Chateau */
    case 1100:            return 42;  /* Ecruteak Dance Theater -> Grand Mansion */
    case 1129:            return 111; /* National Park -> Flower Meadow */
    /* Kanto Story Gyms & Silph Co. (zones 1268..1279) */
    case 1271: case 1272: return 47;  /* Silph Co. (Present & Past) -> Galactic Tower */
    case 1273:            return 152; /* Pewter Gym (Brock) */
    case 1274:            return 56;  /* Cerulean Gym (Misty) */
    case 1275:            return 59;  /* Vermilion Gym (Lt. Surge) */
    case 1276:            return 153; /* Celadon Gym (Erika) */
    case 1277:            return 155; /* Fuchsia Gym (Janine) */
    case 1278:            return 64;  /* Saffron Gym (Sabrina) */
    case 1279:            return 63;  /* Seafoam Gym (Blaine) */
    case 1268:            return 67;  /* Viridian Gym (Blue) */
    default: break;
    }

    if ((zone >= 1107u && zone <= 1109u) || zone == 1099u || (zone >= 1207u && zone <= 1215u) ||
        (zone >= 1062u && zone <= 1068u) || zone == 1248u) {
        return 40; /* Sprout Tower, Bell Tower, Olivine Lighthouse, Embedded Tower -> Lost Tower */
    }
    if ((zone >= 1181u && zone <= 1183u) || (zone >= 1249u && zone <= 1253u) ||
        zone == 1235u || (zone >= 1254u && zone <= 1264u)) {
        return 80; /* Dragon's Den, Whirl Islands, Ruins of Alph -> Ruins Cavern */
    }
    return 0;
}

static inline uint8_t unwritten_regional_scene(uint16_t zone, unsigned terrain, unsigned season)
{
    uint8_t landmark = unwritten_landmark_scene(zone);
    if (landmark != 0u) {
        return landmark;
    }
    enum UnwrittenLandscape area = unwritten_landscape(zone);
    switch (terrain) {
    case 0: case 5: // short or tall grass
        if (area == UNWRITTEN_BG_WOODS) return 84;
        if (area == UNWRITTEN_BG_MEADOW) return 74;
        if (area == UNWRITTEN_BG_COUNTRY || area == UNWRITTEN_BG_COAST_ROAD) return 71;
        break;
    case 6:
        if (area == UNWRITTEN_BG_CAVERN) return 80;
        if (area == UNWRITTEN_BG_COAST || area == UNWRITTEN_BG_COAST_ROAD) return 105;
        if (area == UNWRITTEN_BG_COUNTRY) return 87;
        if (area == UNWRITTEN_BG_POND || area == UNWRITTEN_BG_MEADOW || area == UNWRITTEN_BG_WOODS) return 90;
        break;
    case 8:
        if (area == UNWRITTEN_BG_COAST || area == UNWRITTEN_BG_COAST_ROAD) return 108;
        break;
    case 3: case 9:
        if (area == UNWRITTEN_BG_MARSH && season != 3) return 147;
        break;
    case 10:
        if (area == UNWRITTEN_BG_CAVERN) return 80;
        break;
    }
    return 0;
}

// Trainers can challenge from the path beside the encounter tiles. Only the
// scenery borrows nearby terrain, never the battle rules or the pedestal.
static inline uint8_t unwritten_trainer_scene(uint16_t zone, unsigned terrain, unsigned season)
{
    enum UnwrittenLandscape area = unwritten_landscape(zone);
    switch (terrain) {
    case 0: case 1: case 2: case 4: case 5: case 17: // grass, paths, puddles and fallen leaves
        if (zone == 1053) terrain = 6; // Lake of Rage shoreline
        else if (area == UNWRITTEN_BG_CAVERN) terrain = 10;
        else if (area == UNWRITTEN_BG_MARSH) terrain = 9;
        else if (area == UNWRITTEN_BG_COAST && terrain != 4) terrain = 8;
        else terrain = 0;
        break;
    case 8: // sandy banks on inland routes
        if (area == UNWRITTEN_BG_COUNTRY || area == UNWRITTEN_BG_MEADOW) terrain = 0;
        break;
    case 11: // rippling water
        terrain = 6;
        break;
    case 12: // shallows along the beach
        terrain = area == UNWRITTEN_BG_COAST || area == UNWRITTEN_BG_COAST_ROAD ? 8 : 6;
        break;
    case 14:
        if (area == UNWRITTEN_BG_CAVERN) terrain = 10;
        break;
    }
    return unwritten_regional_scene(zone, terrain, season);
}

#endif
