#ifndef UNWRITTEN_DRAGON_BRANCH_H
#define UNWRITTEN_DRAGON_BRANCH_H

#include <stdbool.h>
#include <stdint.h>

#include "unwritten_save_timeskip.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Verified species, form, item, trainer, and 3D demo IDs for dynamic dragon branching. */
#define UNWRITTEN_SPECIES_RESHIRAM         643u
#define UNWRITTEN_SPECIES_ZEKROM           644u
#define UNWRITTEN_SPECIES_KYUREM           646u

#define UNWRITTEN_KYUREM_FORM_NORMAL       0u
#define UNWRITTEN_KYUREM_FORM_WHITE        1u /* White Kyurem (White 2 / Act I Ideals) */
#define UNWRITTEN_KYUREM_FORM_BLACK        2u /* Black Kyurem (Black 2 / Act I Truth)  */

#define UNWRITTEN_ITEM_LIGHT_STONE         616u
#define UNWRITTEN_ITEM_DARK_STONE          617u

#define UNWRITTEN_BW1_RAW_TRAINER_N_BLACK  586u
#define UNWRITTEN_BW1_RAW_TRAINER_N_WHITE  587u
#define UNWRITTEN_BW1_TRAINER_GHETSIS      (UNWRITTEN_BW1_TRAINER_BASE + 232u) /* N's Castle */
#define UNWRITTEN_BW1_TRAINER_N_BLACK      (UNWRITTEN_BW1_TRAINER_BASE + UNWRITTEN_BW1_RAW_TRAINER_N_BLACK) /* 1930: Zekrom */
#define UNWRITTEN_BW1_TRAINER_N_WHITE      (UNWRITTEN_BW1_TRAINER_BASE + UNWRITTEN_BW1_RAW_TRAINER_N_WHITE) /* 1931: Reshiram */

#define UNWRITTEN_BW2_TRAINER_N_BLACK2     5u /* BW2 N's Castle N with Zekrom   */
#define UNWRITTEN_BW2_TRAINER_N_WHITE2     6u /* BW2 N's Castle N with Reshiram */

/* Game version constants matching constants/version.h (usable from host tests without SDK headers). */
#define UNWRITTEN_VERSION_WHITE            20u
#define UNWRITTEN_VERSION_BLACK            21u
#define UNWRITTEN_VERSION_WHITE2           22u
#define UNWRITTEN_VERSION_BLACK2           23u

#define UNWRITTEN_DEMO3D_EPILOGUE_B        6u  /* N departing on Zekrom (Black / Black 2)   */
#define UNWRITTEN_DEMO3D_EPILOGUE_W        7u  /* N departing on Reshiram (White / White 2) */
#define UNWRITTEN_DEMO3D_BW1_RESHIRAM      8u  /* BW2 retained BW1 Legend Born B (Reshiram) */
#define UNWRITTEN_DEMO3D_BW1_ZEKROM        9u  /* BW2 retained BW1 Legend Born W (Zekrom)   */
#define UNWRITTEN_DEMO3D_BW2_OPELUCID_B2   14u /* Opelucid City freeze (Black 2 futuristic) */
#define UNWRITTEN_DEMO3D_BW2_OPELUCID_W2   15u /* Opelucid City freeze (White 2 tradition)  */
#define UNWRITTEN_DEMO3D_BW2_N_ZEKROM      17u /* Giant Chasm N arrives on Zekrom           */
#define UNWRITTEN_DEMO3D_BW2_FUSE_BLACK1   18u /* Giant Chasm Kyurem absorbs Zekrom part 1  */
#define UNWRITTEN_DEMO3D_BW2_FUSE_BLACK2   19u /* Giant Chasm Black Kyurem fusion complete  */
#define UNWRITTEN_DEMO3D_BW2_N_RESHIRAM    20u /* Giant Chasm N arrives on Reshiram         */
#define UNWRITTEN_DEMO3D_BW2_FUSE_WHITE1   21u /* Giant Chasm Kyurem absorbs Reshiram pt 1  */
#define UNWRITTEN_DEMO3D_BW2_FUSE_WHITE2   22u /* Giant Chasm White Kyurem fusion complete  */

/* Act I dynamic Tao Dragon branching (reads 0x41F0 first, preserved across Return #2). */
uint8_t  unwritten_dragon_get_act1_ideology(void);
bool     unwritten_dragon_is_act1_white(void);
uint16_t unwritten_dragon_get_act1_player_species(void);
uint16_t unwritten_dragon_get_act1_n_species(void);
uint16_t unwritten_dragon_get_act1_stone_item(void);
uint16_t unwritten_dragon_get_act1_n_trainer_id(void);

/* Act II dynamic Kyurem / N dragon branching (driven by unwritten_save_get_act2_dragon_version()). */
bool     unwritten_dragon_is_act2_white2(void);
uint8_t  unwritten_dragon_get_act2_kyurem_form(void);
uint16_t unwritten_dragon_get_act2_n_species(void);
uint16_t unwritten_dragon_get_act2_n_trainer_id(void);
uint16_t unwritten_dragon_get_act2_stone_item(void);

/* Era-aware active game version (VERSION_BLACK/WHITE in Act I; VERSION_BLACK2/WHITE2 in Act II/III). */
bool     unwritten_dragon_is_active_white(bool is_bw1_era);
uint8_t  unwritten_dragon_get_active_version(bool is_bw1_era);

/* Era-aware runtime resolvers wired into static battles, trainers, items, party swaps, cries, and 3D demos. */
uint16_t unwritten_dragon_get_version_dragon_species(bool is_bw1_era);
void     unwritten_dragon_resolve_wild_encounter(uint16_t *species, uint8_t *form, bool is_bw1_era);
uint16_t unwritten_dragon_resolve_trainer_id(uint16_t trainer_id, bool is_bw1_era);
uint16_t unwritten_dragon_resolve_trainer_party_species(uint16_t trainer_id, uint16_t species, bool is_bw1_era);
uint16_t unwritten_dragon_resolve_item_id(uint16_t item_id, bool is_bw1_era);
uint16_t unwritten_dragon_resolve_demo3d_id(uint16_t demo_id, bool is_bw1_era);

/* BW1-only 3D badge cut-in slots appended to a/1/1/8 by build_unwritten_pak.py. */
#define UNWRITTEN_CUTIN_BW1_TRIO_MALE      178u
#define UNWRITTEN_CUTIN_BW1_FREEZE_MALE    179u
#define UNWRITTEN_CUTIN_BW1_TRIO_FEMALE    180u
#define UNWRITTEN_CUTIN_BW1_FREEZE_FEMALE  181u

/* Translate BW1 PlayFieldEffect IDs (badges M/F, Pokedex M/F, Fly, items) to BW2 a/1/1/8 IDs. */
uint16_t unwritten_resolve_bw1_field_effect_id(uint16_t effect_id, bool is_bw1_era);

/* The opening movie uses the four Unova routes. The title scene adds three
 * chapter banks at the same stride, with models in a/1/5/8[616..620]. */
#define UNWRITTEN_BW1_TITLE_3D_BASE       600u
#define UNWRITTEN_TITLE_2D_BANK_STRIDE    15u

enum UnwrittenTitleScreen {
    UNWRITTEN_TITLE_BLACK2 = 0, /* Black Kyurem (Black 2 route) */
    UNWRITTEN_TITLE_WHITE2 = 1, /* White Kyurem (White 2 route)               */
    UNWRITTEN_TITLE_BLACK1 = 2, /* Reshiram     (fresh title and Truth route)      */
    UNWRITTEN_TITLE_WHITE1 = 3  /* Zekrom       (Act I Ideals route)                     */
};

enum UnwrittenTitleLogo {
    UNWRITTEN_LOGO_GOLD = 4,
    UNWRITTEN_LOGO_PLATINUM,
    UNWRITTEN_LOGO_UNWRITTEN
};

uint8_t  unwritten_dragon_get_title_screen(void);
uint8_t  unwritten_title_logo(uint8_t scene, uint16_t saved_zone, bool has_save);
bool     unwritten_dragon_is_white_title(void);
bool     unwritten_dragon_is_bw1_title(void);

#ifdef __cplusplus
}
#endif

#endif /* UNWRITTEN_DRAGON_BRANCH_H */
