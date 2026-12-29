#include "unwritten_dragon_branch.h"

#include <stddef.h>

#ifndef NULL
#define NULL ((void *)0)
#endif

uint8_t unwritten_dragon_get_act1_ideology(void)
{
    const UnwrittenSaveState *st = unwritten_save_get_state();
    if (st == NULL) {
        return UNWRITTEN_IDEOLOGY_TRUTH;
    }
    /* Prefer raw 0x41F0 work, which stays intact even after Return #2 negates 0x51F1 / bw1_ideology_choice. */
    uint16_t raw = st->bw1_works[UNWRITTEN_BW1_WORK_IDEOLOGY - 0x4000u];
    if (raw == UNWRITTEN_IDEOLOGY_TRUTH || raw == UNWRITTEN_IDEOLOGY_IDEALS) {
        return (uint8_t)raw;
    }
    if (st->bw1_ideology_choice == UNWRITTEN_IDEOLOGY_TRUTH ||
        st->bw1_ideology_choice == UNWRITTEN_IDEOLOGY_IDEALS) {
        return st->bw1_ideology_choice;
    }
    return UNWRITTEN_IDEOLOGY_TRUTH;
}

bool unwritten_dragon_is_act1_white(void)
{
    return unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_IDEALS;
}

uint16_t unwritten_dragon_get_act1_player_species(void)
{
    return (unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_IDEALS)
               ? UNWRITTEN_SPECIES_ZEKROM
               : UNWRITTEN_SPECIES_RESHIRAM;
}

uint16_t unwritten_dragon_get_act1_n_species(void)
{
    return (unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_IDEALS)
               ? UNWRITTEN_SPECIES_RESHIRAM
               : UNWRITTEN_SPECIES_ZEKROM;
}

uint16_t unwritten_dragon_get_act1_stone_item(void)
{
    return (unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_IDEALS)
               ? UNWRITTEN_ITEM_DARK_STONE
               : UNWRITTEN_ITEM_LIGHT_STONE;
}

uint16_t unwritten_dragon_get_act1_n_trainer_id(void)
{
    return (unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_IDEALS)
               ? (uint16_t)UNWRITTEN_BW1_TRAINER_N_WHITE
               : (uint16_t)UNWRITTEN_BW1_TRAINER_N_BLACK;
}

bool unwritten_dragon_is_act2_white2(void)
{
    return unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_WHITE2;
}

uint8_t unwritten_dragon_get_act2_kyurem_form(void)
{
    return (unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_WHITE2)
               ? (uint8_t)UNWRITTEN_KYUREM_FORM_WHITE
               : (uint8_t)UNWRITTEN_KYUREM_FORM_BLACK;
}

uint16_t unwritten_dragon_get_act2_n_species(void)
{
    return (unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_WHITE2)
               ? UNWRITTEN_SPECIES_RESHIRAM
               : UNWRITTEN_SPECIES_ZEKROM;
}

uint16_t unwritten_dragon_get_act2_n_trainer_id(void)
{
    return (unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_WHITE2)
               ? UNWRITTEN_BW2_TRAINER_N_WHITE2
               : UNWRITTEN_BW2_TRAINER_N_BLACK2;
}

uint16_t unwritten_dragon_get_act2_stone_item(void)
{
    return (unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_WHITE2)
               ? UNWRITTEN_ITEM_LIGHT_STONE
               : UNWRITTEN_ITEM_DARK_STONE;
}

bool unwritten_dragon_is_active_white(bool is_bw1_era)
{
    return is_bw1_era ? unwritten_dragon_is_act1_white() : unwritten_dragon_is_act2_white2();
}

uint8_t unwritten_dragon_get_active_version(bool is_bw1_era)
{
    if (is_bw1_era) {
        return unwritten_dragon_is_act1_white() ? (uint8_t)UNWRITTEN_VERSION_WHITE : (uint8_t)UNWRITTEN_VERSION_BLACK;
    }
    return unwritten_dragon_is_act2_white2() ? (uint8_t)UNWRITTEN_VERSION_WHITE2 : (uint8_t)UNWRITTEN_VERSION_BLACK2;
}

uint16_t unwritten_dragon_get_version_dragon_species(bool is_bw1_era)
{
    return is_bw1_era ? unwritten_dragon_get_act1_player_species()
                      : unwritten_dragon_get_act2_n_species();
}

void unwritten_dragon_resolve_wild_encounter(uint16_t *species, uint8_t *form, bool is_bw1_era)
{
    if (species == NULL) {
        return;
    }
    uint16_t sp = *species;
    if (is_bw1_era) {
        if (sp == UNWRITTEN_SPECIES_RESHIRAM || sp == UNWRITTEN_SPECIES_ZEKROM) {
            *species = unwritten_dragon_get_act1_player_species();
        }
        return;
    }
    if (sp == UNWRITTEN_SPECIES_RESHIRAM || sp == UNWRITTEN_SPECIES_ZEKROM) {
        *species = unwritten_dragon_get_act2_n_species();
        return;
    }
    if (sp == UNWRITTEN_SPECIES_KYUREM && form != NULL &&
        (*form == UNWRITTEN_KYUREM_FORM_WHITE || *form == UNWRITTEN_KYUREM_FORM_BLACK)) {
        *form = unwritten_dragon_get_act2_kyurem_form();
    }
}

uint16_t unwritten_dragon_resolve_trainer_id(uint16_t trainer_id, bool is_bw1_era)
{
    if (is_bw1_era) {
        if (trainer_id == UNWRITTEN_BW1_TRAINER_N_BLACK || trainer_id == UNWRITTEN_BW1_TRAINER_N_WHITE) {
            return unwritten_dragon_get_act1_n_trainer_id();
        }
        if (trainer_id == UNWRITTEN_BW1_RAW_TRAINER_N_BLACK || trainer_id == UNWRITTEN_BW1_RAW_TRAINER_N_WHITE) {
            return (unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_IDEALS)
                       ? UNWRITTEN_BW1_RAW_TRAINER_N_WHITE
                       : UNWRITTEN_BW1_RAW_TRAINER_N_BLACK;
        }
        return trainer_id;
    }
    if (trainer_id == UNWRITTEN_BW2_TRAINER_N_BLACK2 || trainer_id == UNWRITTEN_BW2_TRAINER_N_WHITE2) {
        return unwritten_dragon_get_act2_n_trainer_id();
    }
    return trainer_id;
}

uint16_t unwritten_dragon_resolve_trainer_party_species(uint16_t trainer_id, uint16_t species, bool is_bw1_era)
{
    if (species != UNWRITTEN_SPECIES_RESHIRAM && species != UNWRITTEN_SPECIES_ZEKROM) {
        return species;
    }
    if (is_bw1_era) {
        if (trainer_id == UNWRITTEN_BW1_TRAINER_N_BLACK || trainer_id == UNWRITTEN_BW1_TRAINER_N_WHITE ||
            trainer_id == UNWRITTEN_BW1_RAW_TRAINER_N_BLACK || trainer_id == UNWRITTEN_BW1_RAW_TRAINER_N_WHITE) {
            return unwritten_dragon_get_act1_n_species();
        }
        return species;
    }
    if (trainer_id == UNWRITTEN_BW2_TRAINER_N_BLACK2 || trainer_id == UNWRITTEN_BW2_TRAINER_N_WHITE2) {
        return unwritten_dragon_get_act2_n_species();
    }
    return species;
}

uint16_t unwritten_dragon_resolve_item_id(uint16_t item_id, bool is_bw1_era)
{
    if (item_id != UNWRITTEN_ITEM_LIGHT_STONE && item_id != UNWRITTEN_ITEM_DARK_STONE) {
        return item_id;
    }
    return is_bw1_era ? unwritten_dragon_get_act1_stone_item()
                      : unwritten_dragon_get_act2_stone_item();
}

uint16_t unwritten_dragon_resolve_demo3d_id(uint16_t demo_id, bool is_bw1_era)
{
    if (is_bw1_era) {
        /* BW1 N's Castle (scr=556) calls demo 8 (remapped to 6) for both versions; branch epilogue dragon here.
         * Dragonspiral (scr=426) and N's Castle (scr=556) already branch 8 vs 9 via GameGetVersion. */
        if (demo_id == UNWRITTEN_DEMO3D_EPILOGUE_B || demo_id == UNWRITTEN_DEMO3D_EPILOGUE_W) {
            return unwritten_dragon_is_act1_white() ? UNWRITTEN_DEMO3D_EPILOGUE_W : UNWRITTEN_DEMO3D_EPILOGUE_B;
        }
        return demo_id;
    }
    bool white2 = unwritten_dragon_is_act2_white2();
    switch (demo_id) {
    case UNWRITTEN_DEMO3D_EPILOGUE_B:
    case UNWRITTEN_DEMO3D_EPILOGUE_W:
        return white2 ? UNWRITTEN_DEMO3D_EPILOGUE_W : UNWRITTEN_DEMO3D_EPILOGUE_B;
    case UNWRITTEN_DEMO3D_BW1_RESHIRAM:
    case UNWRITTEN_DEMO3D_BW1_ZEKROM:
        /* BW2 Dragonspiral Tower summit: White 2 awakens Reshiram (8), Black 2 awakens Zekrom (9). */
        return white2 ? UNWRITTEN_DEMO3D_BW1_RESHIRAM : UNWRITTEN_DEMO3D_BW1_ZEKROM;
    case UNWRITTEN_DEMO3D_BW2_OPELUCID_B2:
    case UNWRITTEN_DEMO3D_BW2_OPELUCID_W2:
        return white2 ? UNWRITTEN_DEMO3D_BW2_OPELUCID_W2 : UNWRITTEN_DEMO3D_BW2_OPELUCID_B2;
    case UNWRITTEN_DEMO3D_BW2_N_ZEKROM:
    case UNWRITTEN_DEMO3D_BW2_N_RESHIRAM:
        return white2 ? UNWRITTEN_DEMO3D_BW2_N_RESHIRAM : UNWRITTEN_DEMO3D_BW2_N_ZEKROM;
    case UNWRITTEN_DEMO3D_BW2_FUSE_BLACK1:
    case UNWRITTEN_DEMO3D_BW2_FUSE_WHITE1:
        return white2 ? UNWRITTEN_DEMO3D_BW2_FUSE_WHITE1 : UNWRITTEN_DEMO3D_BW2_FUSE_BLACK1;
    case UNWRITTEN_DEMO3D_BW2_FUSE_BLACK2:
    case UNWRITTEN_DEMO3D_BW2_FUSE_WHITE2:
        return white2 ? UNWRITTEN_DEMO3D_BW2_FUSE_WHITE2 : UNWRITTEN_DEMO3D_BW2_FUSE_BLACK2;
    default:
        return demo_id;
    }
}

uint8_t unwritten_dragon_get_title_screen(void)
{
    const UnwrittenSaveState *st = unwritten_save_get_state();
    if (st == NULL) {
        return UNWRITTEN_TITLE_BLACK2;
    }

    bool target_bw1 = unwritten_is_bw1_era();
    switch (st->bw2_intro_pending) {
    case UNWRITTEN_SCENE_MEMORIES:
        /* Order 2 Giant Chasm Fracture -> returning to Title Screen to begin Mandatory Act I. */
        target_bw1 = true;
        break;
    case UNWRITTEN_SCENE_TWO_YEARS_LATER:
    case UNWRITTEN_SCENE_RETURN:
    case UNWRITTEN_SCENE_MEETING:
    case UNWRITTEN_SCENE_ACT3_WAKE:
        /* Transitioning to Act II, Act III, or Postgame BW2. */
        target_bw1 = false;
        break;
    default:
        break;
    }

    if (target_bw1) {
        return (unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_IDEALS)
                   ? (uint8_t)UNWRITTEN_TITLE_WHITE1
                   : (uint8_t)UNWRITTEN_TITLE_BLACK1;
    }
    return (unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_WHITE2)
               ? (uint8_t)UNWRITTEN_TITLE_WHITE2
               : (uint8_t)UNWRITTEN_TITLE_BLACK2;
}

uint8_t unwritten_title_logo(uint8_t scene, uint16_t saved_zone, bool has_save)
{
    if (!has_save) return UNWRITTEN_TITLE_BLACK1;
    if (UNWRITTEN_IS_SINNOH_ZONE(saved_zone)) return UNWRITTEN_LOGO_PLATINUM;
    if (unwritten_ending() == UNWRITTEN_ENDING_BOTH) return UNWRITTEN_LOGO_UNWRITTEN;

    const UnwrittenSaveState *st = unwritten_save_get_state();
    switch (st->bw2_intro_pending) {
    case UNWRITTEN_SCENE_MEMORIES:
    case UNWRITTEN_SCENE_TWO_YEARS_LATER:
        return scene;
    case UNWRITTEN_SCENE_ACT3_WAKE:
        return UNWRITTEN_LOGO_GOLD;
    case UNWRITTEN_SCENE_RETURN:
        return st->act2_fracture_vault_active ? UNWRITTEN_LOGO_GOLD : scene;
    default:
        return st->campaign_stage >= UNWRITTEN_STAGE_ACT3_JOHTO &&
               st->campaign_stage < UNWRITTEN_STAGE_TRUE_ENDING ? UNWRITTEN_LOGO_GOLD : scene;
    }
}

bool unwritten_dragon_is_white_title(void)
{
    uint8_t title = unwritten_dragon_get_title_screen();
    return title == UNWRITTEN_TITLE_WHITE2 || title == UNWRITTEN_TITLE_WHITE1;
}

bool unwritten_dragon_is_bw1_title(void)
{
    uint8_t title = unwritten_dragon_get_title_screen();
    return title == UNWRITTEN_TITLE_BLACK1 || title == UNWRITTEN_TITLE_WHITE1;
}

uint16_t unwritten_resolve_bw1_field_effect_id(uint16_t effect_id, bool is_bw1_era)
{
    if (!is_bw1_era) {
        return effect_id;
    }
    switch (effect_id) {
    /* BW1 Male Badges (0..7 = Trio, Basic, Insect, Bolt, Quake, Jet, Freeze, Legend) */
    case 2u:  return UNWRITTEN_CUTIN_BW1_TRIO_MALE;
    case 4u:  return 2u;   /* FIELD_3D_CUTIN_BADGE_BASIC_MALE */
    case 5u:  return 5u;   /* FIELD_3D_CUTIN_BADGE_INSECT_MALE */
    case 6u:  return 6u;   /* FIELD_3D_CUTIN_BADGE_BOLT_MALE */
    case 7u:  return 7u;   /* FIELD_3D_CUTIN_BADGE_QUAKE_MALE */
    case 8u:  return 8u;   /* FIELD_3D_CUTIN_BADGE_JET_MALE */
    case 9u:  return UNWRITTEN_CUTIN_BW1_FREEZE_MALE;
    case 10u: return 9u;   /* FIELD_3D_CUTIN_BADGE_LEGEND_MALE */
    /* BW1 Female Badges (shifted +13 in BW2, plus Trio/Freeze unique to BW1) */
    case 42u: return UNWRITTEN_CUTIN_BW1_TRIO_FEMALE;
    case 43u: return 55u;  /* FIELD_3D_CUTIN_BADGE_BASIC_FEMALE */
    case 44u: return 57u;  /* FIELD_3D_CUTIN_BADGE_INSECT_FEMALE */
    case 45u: return 58u;  /* FIELD_3D_CUTIN_BADGE_BOLT_FEMALE */
    case 46u: return 59u;  /* FIELD_3D_CUTIN_BADGE_QUAKE_FEMALE */
    case 47u: return 60u;  /* FIELD_3D_CUTIN_BADGE_JET_FEMALE */
    case 48u: return UNWRITTEN_CUTIN_BW1_FREEZE_FEMALE;
    case 49u: return 61u;  /* FIELD_3D_CUTIN_BADGE_LEGEND_FEMALE */
    /* BW1 Pokedex & Xtransceiver (shifted +13 in BW2) */
    case 50u: return 63u;  /* FIELD_3D_CUTIN_POKEDEX_MALE */
    case 51u: return 64u;  /* FIELD_3D_CUTIN_POKEDEX_FEMALE */
    case 52u: return 65u;  /* FIELD_3D_CUTIN_ITEM_XTRANSCEIVER_MALE */
    default:
        /* BW1 Alder Fly, Fly F, Meloetta, Wild cutins, and key items 17..41 shifted +13 in BW2. */
        if (effect_id >= 17u && effect_id <= 41u) {
            return (uint16_t)(effect_id + 13u);
        }
        return effect_id;
    }
}
