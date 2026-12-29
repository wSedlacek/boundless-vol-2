#ifndef UNWRITTEN_BW1_OFFSETS_H
#define UNWRITTEN_BW1_OFFSETS_H

#include <stdint.h>

/*
 * Single-source C mirror of tools/unwritten/unwritten_layout.py.
 * Deterministic base indices strictly above Vol. 2 (Boundless B2) maxima.
 */
#define UNWRITTEN_COMPAT_VERSION_STAMP   "unwritten 3.0.0-alpha1"

#define UNWRITTEN_BW1_ZONE_BASE          1280u
#define UNWRITTEN_BW1_ZONE_COUNT         427u
#define UNWRITTEN_BW1_AREA_BASE          912u
#define UNWRITTEN_BW1_MATRIX_BASE        688u
#define UNWRITTEN_BW1_MAP_BASE           2208u
#define UNWRITTEN_BW1_TEX_BASE           912u
#define UNWRITTEN_BW1_EXT_PROP_BASE      104u
#define UNWRITTEN_BW1_INT_PROP_BASE      128u
#define UNWRITTEN_BW1_OW_GFX_BASE        4000u
#define UNWRITTEN_BW1_OBJ_CODE_BASE      10000u
#define UNWRITTEN_BW1_ACTOR_TABLE_BASE   1664u
#define UNWRITTEN_BW1_ACTOR_COUNT_MAX    896u
#define UNWRITTEN_BW1_ENTITY_BASE        896u
#define UNWRITTEN_BW1_SCRIPT_FILE_BASE   1856u
#define UNWRITTEN_BW1_TEXT_BANK_BASE     960u
#define UNWRITTEN_GYM_PARTNER_BASE       1332u
#define UNWRITTEN_BW1_FRONT_SPRITE_BASE 317u
#define UNWRITTEN_BW1_TRAINER_BASE       1344u
#define UNWRITTEN_BW1_TRAINER_COUNT      616u
#define UNWRITTEN_SINNOH_STORY_WORK      0x51DAu
#define UNWRITTEN_SINNOH_SURF_STAGE      77u
#define UNWRITTEN_SINNOH_STRENGTH_STAGE  81u
#define UNWRITTEN_SINNOH_PORTAL_STAGE    115u
#define UNWRITTEN_SINNOH_WATERFALL_STAGE 124u
#define UNWRITTEN_SINNOH_CHAMPION_STAGE  137u
static inline uint8_t unwritten_sinnoh_badges(uint16_t progress)
{
    /* The award precedes the TM. A full Bag leaves the reward pending. */
    static const uint8_t awards[] = {28, 42, 52, 57, 63, UNWRITTEN_SINNOH_STRENGTH_STAGE, 90, 122};
    uint8_t count = 0;
    while (count < sizeof(awards) && progress >= awards[count]) ++count;
    return count;
}

#define UNWRITTEN_KANTO_ZONE_BASE        (UNWRITTEN_BW1_ZONE_BASE + UNWRITTEN_BW1_ZONE_COUNT)
#define UNWRITTEN_KANTO_ZONE_COUNT       204u
#define UNWRITTEN_IS_KANTO_ZONE(z)       ((uint32_t)(z) - UNWRITTEN_KANTO_ZONE_BASE < UNWRITTEN_KANTO_ZONE_COUNT)
#define UNWRITTEN_SINNOH_ZONE_BASE       (UNWRITTEN_KANTO_ZONE_BASE + UNWRITTEN_KANTO_ZONE_COUNT)
#define UNWRITTEN_SINNOH_ZONE_COUNT      627u
#define UNWRITTEN_IS_SINNOH_ZONE(z) ((uint32_t)(z) - UNWRITTEN_SINNOH_ZONE_BASE < UNWRITTEN_SINNOH_ZONE_COUNT)
#define UNWRITTEN_SINNOH_MARSH_FIRST (UNWRITTEN_SINNOH_ZONE_BASE + 504u)
#define UNWRITTEN_IS_MARSH_ZONE(z) ((uint32_t)(z) - UNWRITTEN_SINNOH_MARSH_FIRST < 6u)
#define UNWRITTEN_MARSH_POOL_OFFSET 276u
#define UNWRITTEN_MARSH_POOL_SIZE (64u * sizeof(uint16_t))

/* Unwritten has no Platinum daily seed. Keep daily encounters stable across reloads. */
static inline uint32_t unwritten_sinnoh_daily_seed(uint32_t trainer, uint32_t day)
{
    return (trainer + day) * 0x41c64e6du + 0x6073u;
}

#define UNWRITTEN_SINNOH_FLOWER_PARADISE (UNWRITTEN_SINNOH_ZONE_BASE + 274u)
#define UNWRITTEN_SINNOH_DEFOG_ITEM      1177u
#define UNWRITTEN_SINNOH_UNDERGROUND    (UNWRITTEN_SINNOH_ZONE_BASE + 2u)
#define UNWRITTEN_SINNOH_SURFACE_WORK   0x50B0u /* zone, tile x/z and signed world height */
#define UNWRITTEN_SINNOH_GARDEN_CURRENT  0x50B4u
#define UNWRITTEN_SINNOH_GARDEN_PREVIOUS 0x50B5u
#define UNWRITTEN_SINNOH_GARDEN_TODAY    0x50B6u
/* Reuse the retired surface X word after migration. 0xffff means idle.
 * Active saves hold a tag, nine bits of remaining steps and five bits of balls. */
#define UNWRITTEN_MARSH_SESSION 0x50B1u
#define UNWRITTEN_MARSH_ACTIVE(v) (((v) & 0xc000u) == 0x8000u)
#define UNWRITTEN_MARSH_BALLS(v) ((v) & 31u)
#define UNWRITTEN_MARSH_STEPS(v) (((v) >> 5) & 511u)
#define UNWRITTEN_MARSH_END_SCRIPT 1996u
#define UNWRITTEN_SINNOH_POFFIN_SCRIPT  1997u
#define UNWRITTEN_SINNOH_DEFOG_SCRIPT    1998u
#define UNWRITTEN_SINNOH_DAWN_CLASS      96u
#define UNWRITTEN_SINNOH_ROUTE_202       (UNWRITTEN_SINNOH_ZONE_BASE + 343u)
#define UNWRITTEN_SINNOH_PARTNER_WORK    0x51DBu
#define UNWRITTEN_SINNOH_TRAINER_BASE    2072u
#define UNWRITTEN_SINNOH_TRAINER_COUNT   928u
/* One bit per source trainer in the existing RGNV works 0x51A0..0x51D9. */
#define UNWRITTEN_SINNOH_WIN_WORK        0x51A0u

static inline int unwritten_is_sinnoh_trainer(uint32_t id)
{
    return id - UNWRITTEN_SINNOH_TRAINER_BASE < UNWRITTEN_SINNOH_TRAINER_COUNT;
}

static inline uint16_t unwritten_sinnoh_win_work(uint16_t id)
{
    return (uint16_t)(UNWRITTEN_SINNOH_WIN_WORK + (id - UNWRITTEN_SINNOH_TRAINER_BASE) / 16u);
}

static inline uint16_t unwritten_sinnoh_win_mask(uint16_t id)
{
    return (uint16_t)(1u << ((id - UNWRITTEN_SINNOH_TRAINER_BASE) % 16u));
}
#define UNWRITTEN_BW1_ENCOUNTER_BASE     224u

#define UNWRITTEN_IS_BW1_TRAINER(t) \
    (((uint32_t)(t)) >= UNWRITTEN_BW1_TRAINER_BASE && \
     ((uint32_t)(t)) < (UNWRITTEN_BW1_TRAINER_BASE + UNWRITTEN_BW1_TRAINER_COUNT))

#define UNWRITTEN_KANTO_TRAINER_BASE     (UNWRITTEN_BW1_TRAINER_BASE + UNWRITTEN_BW1_TRAINER_COUNT)
#define UNWRITTEN_KANTO_TRAINER_COUNT    40u
#define UNWRITTEN_JOHTO_EXTRA_COUNT      69u

/* Gym partners, guests, relocated trainers and regional challengers overlap Institute IDs. Only
 * relocated trainers subtract the BW1 base for scripts and flags. */
static inline int unwritten_uses_extended_trainer_data(uint32_t id)
{
    return id >= UNWRITTEN_GYM_PARTNER_BASE && id < UNWRITTEN_KANTO_TRAINER_BASE + UNWRITTEN_KANTO_TRAINER_COUNT + UNWRITTEN_JOHTO_EXTRA_COUNT;
}

/* The actor keeps its relocated trainer ID for battle and flag lookups.
 * Both trainer ranges share the original 617-entry script bank. */
static inline uint16_t unwritten_bw1_global_entry(uint16_t start, uint16_t scriptId)
{
    uint16_t entry = (uint16_t)(scriptId - start);
    if (start == 3000u || start == 5000u) {
        if (UNWRITTEN_IS_BW1_TRAINER(entry)) {
            return (uint16_t)(entry - UNWRITTEN_BW1_TRAINER_BASE);
        }
        if (entry > UNWRITTEN_BW1_TRAINER_COUNT) {
            return 0u; /* Additional guests use the common trainer interaction. */
        }
    }
    return entry;
}

/* Isolated BW1 flag/work ranges backed by UnwrittenSaveState (UNWR). */
#define UNWRITTEN_BW1_FLAG_BASE          0x6000u
#define UNWRITTEN_BW1_FLAG_COUNT         3072u
#define UNWRITTEN_BW1_HABITAT_FLAG       0x0B60u
#define UNWRITTEN_BW1_NUZLOCKE_FLAG      0x0BB0u
#define UNWRITTEN_SINNOH_PLOT_TAG 0x6D60u
#define UNWRITTEN_SINNOH_BERRY_COUNT 118u
#define UNWRITTEN_SINNOH_HABITAT_FLAG 0x6D20u
#define UNWRITTEN_SINNOH_NUZLOCKE_FLAG 0x6DE0u
#define UNWRITTEN_SINNOH_NUZLOCKE_WORK 0x5120u /* 4 words (64 Sinnoh area flags) */
#define UNWRITTEN_KANTO_HABITAT_FLAG 0x6E20u
#define UNWRITTEN_KANTO_NUZLOCKE_FLAG 0x6E60u
#define UNWRITTEN_KANTO_HABITAT_WORK 0x5130u /* 4 visit words, then 18 stamp words through 5145 */
#define UNWRITTEN_KANTO_NUZLOCKE_WORK 0x5146u /* 4 words (64 Kanto area flags) */
#define UNWRITTEN_KANTO_HABITAT_TABLE_FILE 244u
#define UNWRITTEN_SINNOH_BADGE_DATE_WORK 0x5124u /* 8 words: packed Y/M/D per Sinnoh badge */
#define UNWRITTEN_SINNOH_REGIELEKI_WORK 0x512Cu
#define UNWRITTEN_SINNOH_REGIDRAGO_WORK 0x512Du
#define UNWRITTEN_SINNOH_DIANCIE_WORK 0x512Eu
#define UNWRITTEN_SINNOH_ENAMORUS_WORK 0x512Fu
#define UNWRITTEN_SINNOH_BADGE_TEXT_BANK 505u
#define UNWRITTEN_SINNOH_HABITAT_TABLE_FILE 177u
#define UNWRITTEN_SINNOH_NEWS_FILE 242u
#define UNWRITTEN_SINNOH_HIDDEN_TABLE_FILE 243u
#define UNWRITTEN_SINNOH_BATTLEGROUND_WORK 0x5183u
#define UNWRITTEN_SINNOH_HABITAT_WORK 0x5184u /* four visit words, then 24 stamp words through 519F */
#define UNWRITTEN_BW1_HABITAT_TABLE_FILE 62u
/* BW1 redirects only 4020..41FF. Its local 4000..401F have no persistent mirror.
 * Use the first 20 spare words for four records matching Mesprit's layout. */
#define UNWRITTEN_CRESSELIA_STATE 0x6000u
#define UNWRITTEN_MOLTRES_STATE   0x6005u
#define UNWRITTEN_ZAPDOS_STATE    0x600Au
#define UNWRITTEN_ARTICUNO_STATE  0x600Fu

#define UNWRITTEN_LUNAR_QUEST     0x51E5u
#define UNWRITTEN_AMITY_ZONE (UNWRITTEN_SINNOH_ZONE_BASE + 253u)
#define UNWRITTEN_AMITY_WALK 0x50B3u /* bits 0..1 Quick Tram, 2..9 steps, 10..12 party slot + 1 */
#define UNWRITTEN_AMITY_TALK 8u
#define UNWRITTEN_VILLA_OWNED 0x515Au /* two ten-bit furniture sets */
#define UNWRITTEN_VILLA_VISITOR 0x515Cu
#define UNWRITTEN_VILLA_NO_GUEST 99u /* 1..15 are pending purchase visits */
#define UNWRITTEN_VILLA_PLANTINGS 0x515Eu
#define UNWRITTEN_VILLA_EGGS 0x515Fu
#define UNWRITTEN_MAID_TURNS 0x508Bu
#define UNWRITTEN_MAID_TARGET 0x508Cu
#define UNWRITTEN_RESTAURANT_FIRST 0x508Du
#define UNWRITTEN_RESTAURANT_LAST 0x508Eu
#define UNWRITTEN_NEWS_WORK 0x508Fu
#define UNWRITTEN_NEWS_MISSED 2000u
#define UNWRITTEN_NEWS_READY 2001u
#define UNWRITTEN_NEWS_PAID 2002u
#define UNWRITTEN_NEWS_HELD 2100u
#define UNWRITTEN_NEWS_OVERDUE 2200u

/* Keep yesterday's unpaid prize without consuming today's assignment. */
static inline uint16_t unwritten_news_next_day(uint16_t state)
{
    if (state && state < UNWRITTEN_NEWS_MISSED) return UNWRITTEN_NEWS_MISSED;
    if (state == UNWRITTEN_NEWS_PAID) return UNWRITTEN_NEWS_READY;
    if (state >= UNWRITTEN_NEWS_HELD && state < UNWRITTEN_NEWS_OVERDUE)
        return state + UNWRITTEN_NEWS_OVERDUE - UNWRITTEN_NEWS_HELD;
    return state;
}

#define UNWRITTEN_MESPRIT_STATE 0x5094u
#define UNWRITTEN_MESPRIT_ZONE  0x5095u
#define UNWRITTEN_MESPRIT_SEED  0x5096u
#define UNWRITTEN_MESPRIT_HP    0x5097u
#define UNWRITTEN_MESPRIT_STATUS 0x5098u
/* Sinnoh hidden BG events carry this flag in the unused direction field.
 * Map their source IDs to HVAR works 509E..50AF, below the trainer wins. */
#define UNWRITTEN_SINNOH_HIDDEN_FLAG 0x6C00u
#define UNWRITTEN_SINNOH_HIDDEN_COUNT 284u
#define UNWRITTEN_SINNOH_HIDDEN_WORK 0x509Eu
#define UNWRITTEN_IS_SINNOH_HIDDEN(flag) ((u32)(flag) - UNWRITTEN_SINNOH_HIDDEN_FLAG < UNWRITTEN_SINNOH_HIDDEN_COUNT)

#define UNWRITTEN_BW1_HIDDEN_ITEM_SCRIPT_START 8000u
#define UNWRITTEN_BW1_HIDDEN_ITEM_COUNT  177u
#define UNWRITTEN_BW1_XTRANS_SCRIPT_BASE 10u
#define UNWRITTEN_BW1_XTRANS_TEXT_BASE   496u
#define UNWRITTEN_BW1_XTRANS_GFX_BASE    215u
#define UNWRITTEN_BW1_XTRANS_PERSON_BASE 14u
#define UNWRITTEN_BW1_XTRANS_CALL_COUNT  6u
#define UNWRITTEN_BW1_XTRANS_BACKGROUND  7u  /* after BW2's 7 Xtransceiver backgrounds: forest, desert */
#define UNWRITTEN_BW1_WORK_BASE          0x6000u
#define UNWRITTEN_BW1_WORK_COUNT         512u
#define UNWRITTEN_BW1_BADGE_TEXT_BANK    502u
#define UNWRITTEN_BW1_BADGE_CASE_BASE    112u
#define UNWRITTEN_SINNOH_BADGE_CASE_BASE 126u
#define UNWRITTEN_BW1_TOWNMAP_TEXT_BANK  503u
#define UNWRITTEN_BW1_TOWNMAP_GRA_BASE   25u
#define UNWRITTEN_BW1_TOWNMAP_GRA_COUNT  21u
#define UNWRITTEN_BW1_TOWNMAP_DATA_FILE  2u
#define UNWRITTEN_BW1_TOWNMAP_PLACE_COUNT 61u
#define UNWRITTEN_HABITAT_MAP_BASE 46u
#define UNWRITTEN_JOHTO_PLACES 3u
#define UNWRITTEN_KANTO_TOWNMAP_GRA_BASE 59u
#define UNWRITTEN_JOHTO_TOWNMAP_GRA_BASE 64u
#define UNWRITTEN_KANTO_PLACES 7u
#define UNWRITTEN_JOHTO_AREA_PLACES 8u
#define UNWRITTEN_BW1_AREA_FILE_BASE     1247u
#define UNWRITTEN_BW1_WORK_BADGE_DATE    0x41E8u /* 8 works: packed (year << 9 | month << 5 | day) per Act I badge */
#define UNWRITTEN_BW1_WORK_CHARGESTONE   0x409Bu /* 1 once the Shadow Triad's Chargestone Cave scene is over */
#define UNWRITTEN_BW1_WORK_IDEOLOGY      0x41F0u /* Act I Truth(1)/Ideals(2)/Negated(3) choice */

/* Virtual Unwritten story work IDs intercepted cleanly in EventWork / script_command_vm.c. */
#define UNWRITTEN_WORK_CAMPAIGN_STAGE    0x51F0u /* R/W: UnwrittenCampaignStage (0..6) */
#define UNWRITTEN_WORK_IDEOLOGY_CHOICE   0x51F1u /* R/W: UnwrittenIdeologyChoice (0..3) */
#define UNWRITTEN_WORK_STORY_ACTION      0x51F2u /* R: last result; W: dispatch UNWRITTEN_STORY_ACT_* */
#define UNWRITTEN_WORK_PLAYING_HILBERT   0x51F3u /* R: 1 when active protagonist is Hilbert, 0 for Rosa */
#define UNWRITTEN_WORK_DRAGON_PARADOX    0x51F4u /* R: 1 when Order 2 Act II dragon contradicts Act I pick */
#define UNWRITTEN_WORK_BW1_IDEOLOGY      0x51F5u /* R: Act I original dragon pick (1=Truth, 2=Ideals, 0=unset) */

#define UNWRITTEN_WORK_ACT3_CHAPTER      0x51F6u /* R/W: UnwrittenAct3Chapter (0..9) */

#define UNWRITTEN_STORY_ACT_ACT3_FOOTING        1u
#define UNWRITTEN_STORY_ACT_RETURN1_GIANT_CHASM 3u
#define UNWRITTEN_STORY_ACT_RETURN2_ACCUMULA    4u
#define UNWRITTEN_STORY_ACT_TRUE_ENDING         5u
#define UNWRITTEN_STORY_ACT_CHASM_DRAGON_SURGE  7u
#define UNWRITTEN_STORY_ACT_CHASM_CELEBI_LEAF   8u
#define UNWRITTEN_STORY_ACT_ESCAPE_BEGIN        9u
#define UNWRITTEN_STORY_ACT_ESCAPE_JOIN         10u
#define UNWRITTEN_STORY_ACT_GAG_ENDING          11u
#define UNWRITTEN_STORY_ACT_WALK_THROUGH        12u /* use the map entrance the player stands on or faces */
#define UNWRITTEN_STORY_ACT_STEP_ASHORE        13u /* on foot from the next map load, so not mid-surf indoors */

#define UNWRITTEN_BW1_HILBERT_FRONT_SPRITE_SLOT (UNWRITTEN_BW1_FRONT_SPRITE_BASE + 7u)

/* Key BW1 raw zone IDs -> relocated Unwritten Zone IDs. */
#define UNWRITTEN_BW1_RAW_STRIATON_CITY      6u
#define UNWRITTEN_BW1_RAW_ROUTE_1            317u
#define UNWRITTEN_BW1_RAW_ROUTE_2            319u
#define UNWRITTEN_BW1_RAW_NUVEMA_TOWN        389u
#define UNWRITTEN_BW1_RAW_PLAYER_HOUSE_1F    390u
#define UNWRITTEN_BW1_RAW_PLAYER_HOUSE_2F    391u
#define UNWRITTEN_BW1_RAW_JUNIPER_LAB        396u
#define UNWRITTEN_BW1_RAW_ACCUMULA_TOWN      397u

#define UNWRITTEN_BW1_START_ZONE         (UNWRITTEN_BW1_ZONE_BASE + UNWRITTEN_BW1_RAW_PLAYER_HOUSE_2F) /* 1671 */
#define UNWRITTEN_BW1_NUVEMA_EXT_ZONE    (UNWRITTEN_BW1_ZONE_BASE + UNWRITTEN_BW1_RAW_NUVEMA_TOWN)     /* 1669 */
#define UNWRITTEN_BW1_ACCUMULA_ZONE      (UNWRITTEN_BW1_ZONE_BASE + UNWRITTEN_BW1_RAW_ACCUMULA_TOWN)   /* 1677 */

#define UNWRITTEN_IS_BW1_ZONE(z) \
    (((uint32_t)(z)) >= UNWRITTEN_BW1_ZONE_BASE && \
     ((uint32_t)(z)) < (UNWRITTEN_BW1_ZONE_BASE + UNWRITTEN_BW1_ZONE_COUNT))

#define UNWRITTEN_ERA_BW2                0u
#define UNWRITTEN_ERA_BW1                1u

/* BW1 ov021 3D terrain slope/offset table sizes (loaded from romfs:/unwritten_bw1_heights.bin). */
#define UNWRITTEN_BW1_SLOPE_TABLE_COUNT  328u
#define UNWRITTEN_BW1_OFFSET_TABLE_COUNT 1314u

#endif /* UNWRITTEN_BW1_OFFSETS_H */
