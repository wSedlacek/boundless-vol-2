#ifndef VOL3_BW1_OFFSETS_H
#define VOL3_BW1_OFFSETS_H

#include <stdint.h>

/*
 * Single-source C mirror of tools/vol3/vol3_layout.py.
 * Deterministic base indices strictly above Vol. 2 (Boundless B2) maxima.
 */
#define VOL3_COMPAT_VERSION_STAMP   "boundless-vol3 3.0.0-alpha1"

#define VOL3_BW1_ZONE_BASE          1280u
#define VOL3_BW1_ZONE_COUNT         427u
#define VOL3_BW1_AREA_BASE          912u
#define VOL3_BW1_MATRIX_BASE        688u
#define VOL3_BW1_MAP_BASE           2208u
#define VOL3_BW1_TEX_BASE           912u
#define VOL3_BW1_EXT_PROP_BASE      104u
#define VOL3_BW1_INT_PROP_BASE      128u
#define VOL3_BW1_OW_GFX_BASE        4000u
#define VOL3_BW1_OBJ_CODE_BASE      10000u
#define VOL3_BW1_ACTOR_TABLE_BASE   1664u
#define VOL3_BW1_ACTOR_COUNT_MAX    896u
#define VOL3_BW1_ENTITY_BASE        896u
#define VOL3_BW1_SCRIPT_FILE_BASE   1856u
#define VOL3_BW1_TEXT_BANK_BASE     960u
#define VOL3_GUEST_TRAINER_BASE     1340u
#define VOL3_BW1_FRONT_SPRITE_BASE 317u
#define VOL3_BW1_TRAINER_BASE       1344u
#define VOL3_BW1_TRAINER_COUNT      616u
#define VOL3_BW1_ENCOUNTER_BASE     224u

#define VOL3_IS_BW1_TRAINER(t) \
    (((uint32_t)(t)) >= VOL3_BW1_TRAINER_BASE && \
     ((uint32_t)(t)) < (VOL3_BW1_TRAINER_BASE + VOL3_BW1_TRAINER_COUNT))

#define VOL3_KANTO_TRAINER_BASE     (VOL3_BW1_TRAINER_BASE + VOL3_BW1_TRAINER_COUNT)
#define VOL3_KANTO_TRAINER_COUNT    40u
#define VOL3_JOHTO_EXTRA_COUNT      69u

/* Guests, relocated trainers and regional challengers overlap Institute IDs. Only
 * relocated trainers subtract the BW1 base for scripts and flags. */
static inline int vol3_uses_extended_trainer_data(uint32_t id)
{
    return id >= VOL3_GUEST_TRAINER_BASE && id < VOL3_KANTO_TRAINER_BASE + VOL3_KANTO_TRAINER_COUNT + VOL3_JOHTO_EXTRA_COUNT;
}

/* The actor keeps its relocated trainer ID for battle and flag lookups.
 * Both trainer ranges share the original 617-entry script bank. */
static inline uint16_t vol3_bw1_global_entry(uint16_t start, uint16_t scriptId)
{
    uint16_t entry = (uint16_t)(scriptId - start);
    if (start == 3000u || start == 5000u) {
        if (VOL3_IS_BW1_TRAINER(entry)) {
            return (uint16_t)(entry - VOL3_BW1_TRAINER_BASE);
        }
        if (entry > VOL3_BW1_TRAINER_COUNT) {
            return 0u; /* Additional guests use the common trainer interaction. */
        }
    }
    return entry;
}

/* Isolated BW1 flag/work ranges backed by Vol3SaveState (V3BW). */
#define VOL3_BW1_FLAG_BASE          0x6000u
#define VOL3_BW1_FLAG_COUNT         3072u
#define VOL3_BW1_HABITAT_FLAG       0x0B60u
#define VOL3_BW1_NUZLOCKE_FLAG      0x0BB0u
#define VOL3_BW1_HABITAT_TABLE_FILE 62u
#define VOL3_BW1_HIDDEN_ITEM_SCRIPT_START 8000u
#define VOL3_BW1_HIDDEN_ITEM_COUNT  177u
#define VOL3_BW1_XTRANS_SCRIPT_BASE 10u
#define VOL3_BW1_XTRANS_TEXT_BASE   496u
#define VOL3_BW1_XTRANS_GFX_BASE    215u
#define VOL3_BW1_XTRANS_PERSON_BASE 14u
#define VOL3_BW1_XTRANS_CALL_COUNT  6u
#define VOL3_BW1_XTRANS_BACKGROUND  7u  /* after BW2's 7 Xtransceiver backgrounds: forest, desert */
#define VOL3_BW1_WORK_BASE          0x6000u
#define VOL3_BW1_WORK_COUNT         512u
#define VOL3_BW1_BADGE_TEXT_BANK    502u
#define VOL3_BW1_BADGE_CASE_BASE    112u
#define VOL3_BW1_TOWNMAP_TEXT_BANK  503u
#define VOL3_BW1_TOWNMAP_GRA_BASE   25u
#define VOL3_BW1_TOWNMAP_GRA_COUNT  21u
#define VOL3_BW1_TOWNMAP_DATA_FILE  2u
#define VOL3_BW1_TOWNMAP_PLACE_COUNT 61u
#define VOL3_HABITAT_MAP_BASE 46u
#define VOL3_JOHTO_PLACES 3u
#define VOL3_BW1_AREA_FILE_BASE     1247u
#define VOL3_BW1_WORK_BADGE_DATE    0x41E8u /* 8 works: packed (year << 9 | month << 5 | day) per Act I badge */
#define VOL3_BW1_WORK_CHARGESTONE   0x409Bu /* 1 once the Shadow Triad's Chargestone Cave scene is over */
#define VOL3_BW1_WORK_IDEOLOGY      0x41F0u /* Act I Truth(1)/Ideals(2)/Negated(3) choice */

/* Virtual Vol. III story work IDs intercepted cleanly in EventWork / script_command_vm.c. */
#define VOL3_WORK_CAMPAIGN_STAGE    0x51F0u /* R/W: Vol3CampaignStage (0..6) */
#define VOL3_WORK_IDEOLOGY_CHOICE   0x51F1u /* R/W: Vol3IdeologyChoice (0..3) */
#define VOL3_WORK_STORY_ACTION      0x51F2u /* R: last result; W: dispatch VOL3_STORY_ACT_* */
#define VOL3_WORK_PLAYING_HILBERT   0x51F3u /* R: 1 when active protagonist is Hilbert, 0 for Rosa */
#define VOL3_WORK_DRAGON_PARADOX    0x51F4u /* R: 1 when Order 2 Act II dragon contradicts Act I pick */
#define VOL3_WORK_BW1_IDEOLOGY      0x51F5u /* R: Act I original dragon pick (1=Truth, 2=Ideals, 0=unset) */

#define VOL3_WORK_ACT3_CHAPTER      0x51F6u /* R/W: Vol3Act3Chapter (0..9) */

#define VOL3_STORY_ACT_ACT3_FOOTING        1u
#define VOL3_STORY_ACT_RETURN1_GIANT_CHASM 3u
#define VOL3_STORY_ACT_RETURN2_ACCUMULA    4u
#define VOL3_STORY_ACT_TRUE_ENDING         5u
#define VOL3_STORY_ACT_BAD_ENDING_ERASE    6u
#define VOL3_STORY_ACT_CHASM_DRAGON_SURGE  7u
#define VOL3_STORY_ACT_CHASM_CELEBI_LEAF   8u
#define VOL3_STORY_ACT_ESCAPE_BEGIN        9u
#define VOL3_STORY_ACT_ESCAPE_JOIN         10u
#define VOL3_STORY_ACT_GAG_ENDING          11u
#define VOL3_STORY_ACT_WALK_THROUGH        12u /* use the map entrance the player stands on or faces */
#define VOL3_STORY_ACT_STEP_ASHORE        13u /* on foot from the next map load, so not mid-surf indoors */

#define VOL3_BW1_HILBERT_FRONT_SPRITE_SLOT (VOL3_BW1_FRONT_SPRITE_BASE + 7u)

/* Key BW1 raw zone IDs -> relocated Vol. 3 Zone IDs. */
#define VOL3_BW1_RAW_STRIATON_CITY      6u
#define VOL3_BW1_RAW_ROUTE_1            317u
#define VOL3_BW1_RAW_ROUTE_2            319u
#define VOL3_BW1_RAW_NUVEMA_TOWN        389u
#define VOL3_BW1_RAW_PLAYER_HOUSE_1F    390u
#define VOL3_BW1_RAW_PLAYER_HOUSE_2F    391u
#define VOL3_BW1_RAW_JUNIPER_LAB        396u
#define VOL3_BW1_RAW_ACCUMULA_TOWN      397u

#define VOL3_BW1_START_ZONE         (VOL3_BW1_ZONE_BASE + VOL3_BW1_RAW_PLAYER_HOUSE_2F) /* 1671 */
#define VOL3_BW1_NUVEMA_EXT_ZONE    (VOL3_BW1_ZONE_BASE + VOL3_BW1_RAW_NUVEMA_TOWN)     /* 1669 */
#define VOL3_BW1_ACCUMULA_ZONE      (VOL3_BW1_ZONE_BASE + VOL3_BW1_RAW_ACCUMULA_TOWN)   /* 1677 */

#define VOL3_IS_BW1_ZONE(z) \
    (((uint32_t)(z)) >= VOL3_BW1_ZONE_BASE && \
     ((uint32_t)(z)) < (VOL3_BW1_ZONE_BASE + VOL3_BW1_ZONE_COUNT))

#define VOL3_ERA_BW2                0u
#define VOL3_ERA_BW1                1u

/* BW1 ov021 3D terrain slope/offset table sizes (loaded from romfs:/vol3_bw1_heights.bin). */
#define VOL3_BW1_SLOPE_TABLE_COUNT  328u
#define VOL3_BW1_OFFSET_TABLE_COUNT 1314u

#endif /* VOL3_BW1_OFFSETS_H */
