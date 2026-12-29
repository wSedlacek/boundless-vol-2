#ifndef BB2_PC_BATTLE_BGS_H
#define BB2_PC_BATTLE_BGS_H

#include <stdint.h>

/* 6 handmade 3D battle stages appended onto Base BB2's 22 native bgIDs (0..21)
 * -> bgIDs 22..27, a/0/1/1[593..607] (608 total), modelSets 48..53, pedestalSets 36..40. */
#define BB2_PC_BG_BASE_COUNT   22u
#define BB2_PC_BG_TOTAL_COUNT  28u

#define BB2_PC_BG_ASPERTIA_LOOKOUT  22u
#define BB2_PC_BG_PLASMA_FRIGATE    23u
#define BB2_PC_BG_ROLLER_COASTER    24u
#define BB2_PC_BG_GHETSIS_CAVE      25u
#define BB2_PC_BG_MT_SILVER         26u
#define BB2_PC_BG_ROXIE_STAGE       27u

static inline int bb2_pc_zone_battle_bg(uint16_t zone_id) {
    /* All 22 Plasma Frigate decks, corridors, engine rooms, and control chambers */
    if ((zone_id >= 552u && zone_id <= 564u) || (zone_id >= 575u && zone_id <= 583u)) {
        return (int)BB2_PC_BG_PLASMA_FRIGATE;
    }
    /* Johto Ice Path caverns (icy crystal cavern) */
    if (zone_id >= 1238u && zone_id <= 1241u) {
        return (int)BB2_PC_BG_GHETSIS_CAVE;
    }
    switch (zone_id) {
    case 427u: /* Aspertia City */
    case 436u: /* Aspertia Lookout (Trevor / Tierno / Bianca) */
        return (int)BB2_PC_BG_ASPERTIA_LOOKOUT;
    case 63u:  /* Nimbasa City Gym */
    case 585u: /* Old Nimbasa Gym Roller Coaster */
        return (int)BB2_PC_BG_ROLLER_COASTER;
    case 604u: /* Giant Chasm Inner Cave (Ghetsis / Kyurem) */
    case 612u: /* Iceberg Chamber (Regice) */
        return (int)BB2_PC_BG_GHETSIS_CAVE;
    case 617u: /* Mt. Silver Exterior */
    case 618u: /* Mt. Silver Summit (Red) */
    case 620u: /* Mt. Silver Slopes */
        return (int)BB2_PC_BG_MT_SILVER;
    case 502u: /* Virbank City Gym Underground Stage */
        return (int)BB2_PC_BG_ROXIE_STAGE;
    default:
        return -1;
    }
}

static inline int bb2_pc_trainer_battle_bg(uint32_t trainer_id) {
    if (trainer_id == 157u || trainer_id == 765u) {
        return (int)BB2_PC_BG_ROXIE_STAGE;
    }
    return -1;
}

#endif
