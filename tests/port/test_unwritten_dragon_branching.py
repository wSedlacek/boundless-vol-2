import json
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = ROOT / "compat" / "unwritten" / "manifest.json"
PATCH_PATH = ROOT / "compat" / "unwritten" / "patches" / "0020-unwritten-dragon-branching.patch"
VERSION_PATCH_PATH = ROOT / "compat" / "unwritten" / "patches" / "0023-unwritten-version-exclusive-features.patch"


class UnwrittenDragonBranchingTests(unittest.TestCase):
    def test_manifest_and_patch_registration(self):
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        file_srcs = {entry["src"]: entry["dst"] for entry in manifest["files"]}
        self.assertEqual(file_srcs.get("src/unwritten_dragon_branch.h"), "include/unwritten_dragon_branch.h")
        self.assertEqual(file_srcs.get("src/unwritten_dragon_branch.c"), "port/game/src/unwritten_dragon_branch.c")
        self.assertIn("patches/0020-unwritten-dragon-branching.patch", manifest["post_patches"])
        self.assertIn("patches/0023-unwritten-version-exclusive-features.patch", manifest["post_patches"])
        self.assertTrue(PATCH_PATH.is_file(), f"Missing tracked patch: {PATCH_PATH}")
        self.assertTrue(VERSION_PATCH_PATH.is_file(), f"Missing tracked patch: {VERSION_PATCH_PATH}")

        version_patch_text = VERSION_PATCH_PATH.read_text(encoding="utf-8")
        for expected_file in (
            "a/src/field/script/script_command_game_state.c",
            "a/src/field/script/script_command_message.c",
            "a/src/field/gimmick/gimmick_giant_chasm_6.c",
            "a/src/field/gimmick/gimmick_dragonspiral_tower_9.c",
            "a/src/field/gimmick/gimmick_plasma_frigate.c",
            "a/src/field/gimmick/gimmick_plasma_frigate_deck.c",
            "a/src/field/gimmick/gimmick_plasma_frigate_lights.c",
            "a/src/demo/demo_3d/demo_3d_command.c",
            "a/src/entralink/entralink_intrude_work.c",
            "a/src/system/zone/zone_data.c",
            "a/src/field/event/event_map_change.c",
            "a/src/field/event/event_game_clear.c",
            "a/src/demo/ending/ending_staff_roll_main.c",
            "a/src/demo/ending/ending_the_end.c",
        ):
            self.assertIn(expected_file, version_patch_text)

        patch_text = PATCH_PATH.read_text(encoding="utf-8")
        for expected_file in (
            "a/src/field/encounter/encounter.c",
            "a/src/field/script/script_command_encounter.c",
            "a/src/field/script/script_command_trainer.c",
            "a/src/pml/pml_trainer_tool.c",
            "a/src/field/script/script_command_item.c",
            "a/src/field/script/script_command_word.c",
            "a/src/field/effect/effect_wipe_3d_obj.c",
            "a/src/field/script/script_command_pokemon_field.c",
            "a/src/field/script/script_command_proc.c",
            "a/src/field/script/script_command_sound.c",
            "a/src/field/script/script_command_game_state.c",
        ):
            self.assertIn(expected_file, patch_text)

    def test_dragon_branching_c_host_unit_suite(self):
        harness = r"""
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "unwritten_dragon_branch.h"

static void assert_wild(uint16_t sp_in, uint8_t form_in, bool bw1, uint16_t sp_exp, uint8_t form_exp) {
    uint16_t sp = sp_in;
    uint8_t form = form_in;
    unwritten_dragon_resolve_wild_encounter(&sp, &form, bw1);
    assert(sp == sp_exp);
    assert(form == form_exp);
    /* Must be idempotent when called at both script command and CreateStatic layers. */
    unwritten_dragon_resolve_wild_encounter(&sp, &form, bw1);
    assert(sp == sp_exp);
    assert(form == form_exp);
}

int main(void) {
    /* 1. Default/unset state falls back to Act I Truth (Black) and Act II Black 2. */
    unwritten_save_reset_all();
    assert(unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_TRUTH);
    assert(unwritten_dragon_get_act1_player_species() == 643u);
    assert(unwritten_dragon_get_act1_n_species() == 644u);
    assert(unwritten_dragon_get_act1_stone_item() == 616u);
    assert(unwritten_dragon_get_act1_n_trainer_id() == 1930u);
    assert(unwritten_dragon_get_act2_kyurem_form() == 2u);
    assert(unwritten_dragon_get_act2_n_species() == 644u);
    assert(unwritten_dragon_get_act2_n_trainer_id() == 5u);
    assert(unwritten_dragon_get_act2_stone_item() == 617u);

    /* 2. Order 1 — Act I Truth (0x41F0 = 1) -> Act I Reshiram/Light Stone/N Zekrom, Act II Black Kyurem/Zekrom. */
    unwritten_save_reset_all();
    unwritten_sync_bw1_ideology_from_work(UNWRITTEN_IDEOLOGY_TRUTH);
    assert(!unwritten_save_has_dragon_paradox());
    assert(unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_TRUTH);
    assert(unwritten_dragon_get_act1_player_species() == UNWRITTEN_SPECIES_RESHIRAM);
    assert(unwritten_dragon_get_act1_n_species() == UNWRITTEN_SPECIES_ZEKROM);
    assert(unwritten_dragon_get_act1_stone_item() == UNWRITTEN_ITEM_LIGHT_STONE);
    assert(unwritten_dragon_get_act1_n_trainer_id() == UNWRITTEN_BW1_TRAINER_N_BLACK);
    assert(unwritten_dragon_get_version_dragon_species(true) == UNWRITTEN_SPECIES_RESHIRAM);
    assert(unwritten_dragon_get_version_dragon_species(false) == UNWRITTEN_SPECIES_ZEKROM);

    /* Act I Truth resolvers */
    assert_wild(643u, 0u, true, 643u, 0u);
    assert_wild(644u, 0u, true, 643u, 0u);
    assert(unwritten_dragon_resolve_trainer_id(1930u, true) == 1930u);
    assert(unwritten_dragon_resolve_trainer_id(1931u, true) == 1930u);
    assert(unwritten_dragon_resolve_trainer_id(586u, true) == 586u);
    assert(unwritten_dragon_resolve_trainer_id(587u, true) == 586u);
    assert(unwritten_dragon_resolve_trainer_party_species(1930u, 643u, true) == 644u);
    assert(unwritten_dragon_resolve_trainer_party_species(1931u, 644u, true) == 644u);
    assert(unwritten_dragon_resolve_item_id(616u, true) == 616u);
    assert(unwritten_dragon_resolve_item_id(617u, true) == 616u);
    assert(unwritten_dragon_get_active_version(true) == UNWRITTEN_VERSION_BLACK);
    assert(!unwritten_dragon_is_active_white(true));
    assert(unwritten_dragon_resolve_demo3d_id(6u, true) == 6u);
    assert(unwritten_dragon_resolve_demo3d_id(7u, true) == 6u);
    assert(unwritten_dragon_resolve_demo3d_id(8u, true) == 8u);
    assert(unwritten_dragon_resolve_demo3d_id(9u, true) == 9u);

    /* Order 1 Truth -> Act II Black 2 resolvers */
    assert(unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_BLACK2);
    assert(unwritten_dragon_get_active_version(false) == UNWRITTEN_VERSION_BLACK2);
    assert(!unwritten_dragon_is_active_white(false));
    assert(unwritten_dragon_get_act2_kyurem_form() == UNWRITTEN_KYUREM_FORM_BLACK);
    assert(unwritten_dragon_get_act2_n_species() == UNWRITTEN_SPECIES_ZEKROM);
    assert(unwritten_dragon_get_act2_n_trainer_id() == UNWRITTEN_BW2_TRAINER_N_BLACK2);
    assert(unwritten_dragon_get_act2_stone_item() == UNWRITTEN_ITEM_DARK_STONE);
    assert_wild(646u, 2u, false, 646u, 2u);
    assert_wild(646u, 1u, false, 646u, 2u);
    assert_wild(646u, 0u, false, 646u, 0u); /* Normal Kyurem untouched! */
    assert_wild(643u, 0u, false, 644u, 0u);
    assert_wild(644u, 0u, false, 644u, 0u);
    assert(unwritten_dragon_resolve_trainer_id(5u, false) == 5u);
    assert(unwritten_dragon_resolve_trainer_id(6u, false) == 5u);
    assert(unwritten_dragon_resolve_trainer_party_species(5u, 643u, false) == 644u);
    assert(unwritten_dragon_resolve_trainer_party_species(6u, 644u, false) == 644u);
    assert(unwritten_dragon_resolve_item_id(616u, false) == 617u);
    assert(unwritten_dragon_resolve_item_id(617u, false) == 617u);
    assert(unwritten_dragon_resolve_demo3d_id(6u, false) == 6u);
    assert(unwritten_dragon_resolve_demo3d_id(7u, false) == 6u);
    assert(unwritten_dragon_resolve_demo3d_id(8u, false) == 9u);
    assert(unwritten_dragon_resolve_demo3d_id(9u, false) == 9u);
    assert(unwritten_dragon_resolve_demo3d_id(14u, false) == 14u);
    assert(unwritten_dragon_resolve_demo3d_id(15u, false) == 14u);
    assert(unwritten_dragon_resolve_demo3d_id(17u, false) == 17u);
    assert(unwritten_dragon_resolve_demo3d_id(20u, false) == 17u);
    assert(unwritten_dragon_resolve_demo3d_id(18u, false) == 18u);
    assert(unwritten_dragon_resolve_demo3d_id(21u, false) == 18u);
    assert(unwritten_dragon_resolve_demo3d_id(19u, false) == 19u);
    assert(unwritten_dragon_resolve_demo3d_id(22u, false) == 19u);

    /* 3. Order 1 — Act I Ideals (0x41F0 = 2) -> Act I Zekrom/Dark Stone/N Reshiram, Act II White Kyurem/Reshiram. */
    unwritten_save_reset_all();
    unwritten_sync_bw1_ideology_from_work(UNWRITTEN_IDEOLOGY_IDEALS);
    assert(!unwritten_save_has_dragon_paradox());
    assert(unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_IDEALS);
    assert(unwritten_dragon_get_act1_player_species() == UNWRITTEN_SPECIES_ZEKROM);
    assert(unwritten_dragon_get_act1_n_species() == UNWRITTEN_SPECIES_RESHIRAM);
    assert(unwritten_dragon_get_act1_stone_item() == UNWRITTEN_ITEM_DARK_STONE);
    assert(unwritten_dragon_get_act1_n_trainer_id() == UNWRITTEN_BW1_TRAINER_N_WHITE);
    assert(unwritten_dragon_get_version_dragon_species(true) == UNWRITTEN_SPECIES_ZEKROM);
    assert(unwritten_dragon_get_version_dragon_species(false) == UNWRITTEN_SPECIES_RESHIRAM);

    /* Act I Ideals resolvers */
    assert_wild(643u, 0u, true, 644u, 0u);
    assert_wild(644u, 0u, true, 644u, 0u);
    assert(unwritten_dragon_resolve_trainer_id(1930u, true) == 1931u);
    assert(unwritten_dragon_resolve_trainer_id(1931u, true) == 1931u);
    assert(unwritten_dragon_resolve_trainer_id(586u, true) == 587u);
    assert(unwritten_dragon_resolve_trainer_id(587u, true) == 587u);
    assert(unwritten_dragon_resolve_trainer_party_species(1930u, 644u, true) == 643u);
    assert(unwritten_dragon_resolve_trainer_party_species(1931u, 643u, true) == 643u);
    assert(unwritten_dragon_resolve_item_id(616u, true) == 617u);
    assert(unwritten_dragon_resolve_item_id(617u, true) == 617u);
    assert(unwritten_dragon_get_active_version(true) == UNWRITTEN_VERSION_WHITE);
    assert(unwritten_dragon_is_active_white(true));
    assert(unwritten_dragon_resolve_demo3d_id(6u, true) == 7u);
    assert(unwritten_dragon_resolve_demo3d_id(7u, true) == 7u);
    /* BW1 awakening demos 8/9 already branch via GameGetVersion; no double-swap! */
    assert(unwritten_dragon_resolve_demo3d_id(8u, true) == 8u);
    assert(unwritten_dragon_resolve_demo3d_id(9u, true) == 9u);

    /* Order 1 Ideals -> Act II White 2 resolvers */
    assert(unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_WHITE2);
    assert(unwritten_dragon_get_active_version(false) == UNWRITTEN_VERSION_WHITE2);
    assert(unwritten_dragon_is_active_white(false));
    assert(unwritten_dragon_get_act2_kyurem_form() == UNWRITTEN_KYUREM_FORM_WHITE);
    assert(unwritten_dragon_get_act2_n_species() == UNWRITTEN_SPECIES_RESHIRAM);
    assert(unwritten_dragon_get_act2_n_trainer_id() == UNWRITTEN_BW2_TRAINER_N_WHITE2);
    assert(unwritten_dragon_get_act2_stone_item() == UNWRITTEN_ITEM_LIGHT_STONE);
    assert_wild(646u, 2u, false, 646u, 1u);
    assert_wild(646u, 1u, false, 646u, 1u);
    assert_wild(646u, 0u, false, 646u, 0u); /* Normal Kyurem untouched! */
    assert_wild(644u, 0u, false, 643u, 0u);
    assert_wild(643u, 0u, false, 643u, 0u);
    assert(unwritten_dragon_resolve_trainer_id(5u, false) == 6u);
    assert(unwritten_dragon_resolve_trainer_id(6u, false) == 6u);
    assert(unwritten_dragon_resolve_trainer_party_species(5u, 644u, false) == 643u);
    assert(unwritten_dragon_resolve_trainer_party_species(6u, 643u, false) == 643u);
    assert(unwritten_dragon_resolve_item_id(616u, false) == 616u);
    assert(unwritten_dragon_resolve_item_id(617u, false) == 616u);
    assert(unwritten_dragon_resolve_demo3d_id(6u, false) == 7u);
    assert(unwritten_dragon_resolve_demo3d_id(7u, false) == 7u);
    assert(unwritten_dragon_resolve_demo3d_id(8u, false) == 8u);
    assert(unwritten_dragon_resolve_demo3d_id(9u, false) == 8u);
    assert(unwritten_dragon_resolve_demo3d_id(14u, false) == 15u);
    assert(unwritten_dragon_resolve_demo3d_id(15u, false) == 15u);
    assert(unwritten_dragon_resolve_demo3d_id(17u, false) == 20u);
    assert(unwritten_dragon_resolve_demo3d_id(20u, false) == 20u);
    assert(unwritten_dragon_resolve_demo3d_id(18u, false) == 21u);
    assert(unwritten_dragon_resolve_demo3d_id(21u, false) == 21u);
    assert(unwritten_dragon_resolve_demo3d_id(19u, false) == 22u);
    assert(unwritten_dragon_resolve_demo3d_id(22u, false) == 22u);

    /* 4. Return #2 preservation: real Act I Ideals -> True Ending NEGATED (3) keeps 0x41F0 intact. */
    unwritten_save_reset_all();
    unwritten_sync_bw1_ideology_from_work(UNWRITTEN_IDEOLOGY_IDEALS);
    unwritten_save_set_ideology_choice(UNWRITTEN_IDEOLOGY_NEGATED);
    assert(unwritten_save_get_ideology_choice() == UNWRITTEN_IDEOLOGY_NEGATED);
    assert(unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_IDEALS);
    assert(unwritten_dragon_get_active_version(true) == UNWRITTEN_VERSION_WHITE);
    assert(unwritten_dragon_get_active_version(false) == UNWRITTEN_VERSION_WHITE2);
    assert(unwritten_dragon_get_act1_player_species() == UNWRITTEN_SPECIES_ZEKROM);
    assert(unwritten_dragon_get_act1_n_species() == UNWRITTEN_SPECIES_RESHIRAM);
    assert(unwritten_dragon_get_act1_stone_item() == UNWRITTEN_ITEM_DARK_STONE);
    assert(unwritten_dragon_get_act1_n_trainer_id() == UNWRITTEN_BW1_TRAINER_N_WHITE);
    assert(unwritten_dragon_get_act2_kyurem_form() == UNWRITTEN_KYUREM_FORM_WHITE);

    /* 5. Order 2 coin flip + Dragon Paradox preservation (both timelines stay distinct & intact!). */
    uint32_t seed_b2 = 0u, seed_w2 = 0u;
    bool found_b2 = false, found_w2 = false;
    for (uint32_t s = 0u; s < 1024u && (!found_b2 || !found_w2); ++s) {
        unwritten_save_reset_all();
        uint8_t r = unwritten_save_roll_act2_dragon_coinflip(s);
        if (r == UNWRITTEN_ACT2_DRAGON_BLACK2 && !found_b2) {
            seed_b2 = s;
            found_b2 = true;
        } else if (r == UNWRITTEN_ACT2_DRAGON_WHITE2 && !found_w2) {
            seed_w2 = s;
            found_w2 = true;
        }
    }
    assert(found_b2 && found_w2);

    /* Paradox A: Order 2 rolls White 2 -> Act I later picks Truth (1). */
    unwritten_save_reset_all();
    assert(unwritten_save_roll_act2_dragon_coinflip(seed_w2) == UNWRITTEN_ACT2_DRAGON_WHITE2);
    assert(!unwritten_save_has_dragon_paradox());
    unwritten_sync_bw1_ideology_from_work(UNWRITTEN_IDEOLOGY_TRUTH);
    assert(unwritten_save_has_dragon_paradox());
    /* Act I still obeys Truth (Hilbert Reshiram / Light Stone / N Zekrom 1930). */
    assert(unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_TRUTH);
    assert_wild(643u, 0u, true, 643u, 0u);
    assert(unwritten_dragon_resolve_trainer_id(1930u, true) == 1930u);
    assert(unwritten_dragon_resolve_item_id(616u, true) == 616u);
    /* Act II still obeys White 2 coin flip (White Kyurem form 1 / N Reshiram 6 / Light Stone 616). */
    assert(unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_WHITE2);
    assert_wild(646u, 2u, false, 646u, 1u);
    assert(unwritten_dragon_resolve_trainer_id(5u, false) == 6u);
    assert(unwritten_dragon_resolve_item_id(617u, false) == 616u);
    assert(unwritten_dragon_resolve_demo3d_id(18u, false) == 21u);
    /* Paradox flag untouched! */
    assert(unwritten_save_has_dragon_paradox());

    /* Paradox B: Order 2 rolls Black 2 -> Act I later picks Ideals (2). */
    unwritten_save_reset_all();
    assert(unwritten_save_roll_act2_dragon_coinflip(seed_b2) == UNWRITTEN_ACT2_DRAGON_BLACK2);
    unwritten_sync_bw1_ideology_from_work(UNWRITTEN_IDEOLOGY_IDEALS);
    assert(unwritten_save_has_dragon_paradox());
    /* Act I still obeys Ideals (Hilbert Zekrom / Dark Stone / N Reshiram 1931). */
    assert(unwritten_dragon_get_act1_ideology() == UNWRITTEN_IDEOLOGY_IDEALS);
    assert_wild(643u, 0u, true, 644u, 0u);
    assert(unwritten_dragon_resolve_trainer_id(1930u, true) == 1931u);
    assert(unwritten_dragon_resolve_item_id(616u, true) == 617u);
    /* Act II still obeys Black 2 coin flip (Black Kyurem form 2 / N Zekrom 5 / Dark Stone 617). */
    assert(unwritten_save_get_act2_dragon_version() == UNWRITTEN_ACT2_DRAGON_BLACK2);
    assert_wild(646u, 1u, false, 646u, 2u);
    assert(unwritten_dragon_resolve_trainer_id(6u, false) == 5u);
    assert(unwritten_dragon_resolve_item_id(616u, false) == 617u);
    assert(unwritten_dragon_resolve_demo3d_id(21u, false) == 18u);
    assert(unwritten_save_has_dragon_paradox());

    /* 6. Non-interference & NULL safety: unrelated species, trainers, items, demos never change. */
    unwritten_dragon_resolve_wild_encounter(NULL, NULL, true);
    unwritten_dragon_resolve_wild_encounter(NULL, NULL, false);
    uint16_t sp_only = 646u;
    unwritten_dragon_resolve_wild_encounter(&sp_only, NULL, false);
    assert(sp_only == 646u);
    assert_wild(150u, 0u, true, 150u, 0u);
    assert_wild(647u, 1u, false, 647u, 1u);
    assert(unwritten_dragon_resolve_trainer_id(345u, false) == 345u);
    assert(unwritten_dragon_resolve_trainer_id(1254u, false) == 1254u);
    assert(unwritten_dragon_resolve_trainer_id(1255u, false) == 1255u);
    assert(unwritten_dragon_resolve_trainer_id(785u, false) == 785u);
    assert(unwritten_dragon_resolve_trainer_id(1576u, true) == 1576u);
    assert(unwritten_dragon_resolve_trainer_id(5u, true) == 5u);      /* BW1 era does not remap BW2 N */
    assert(unwritten_dragon_resolve_trainer_id(1930u, false) == 1930u); /* BW2 era does not remap BW1 N */
    assert(unwritten_dragon_resolve_trainer_party_species(1255u, 643u, false) == 643u); /* Hilbert untouched */
    assert(unwritten_dragon_resolve_trainer_party_species(1254u, 644u, false) == 644u); /* Hilda untouched */
    assert(unwritten_dragon_resolve_trainer_party_species(1930u, 571u, true) == 571u);  /* Zoroark untouched */
    assert(unwritten_dragon_resolve_item_id(1u, true) == 1u);
    assert(unwritten_dragon_resolve_item_id(628u, false) == 628u);
    assert(unwritten_dragon_resolve_demo3d_id(1u, true) == 1u);
    assert(unwritten_dragon_resolve_demo3d_id(16u, false) == 16u);

    /* --- 8. Route-aware 4-way Title Screen selector (B2 / W2 / B1 / W1) --- */
    unwritten_save_reset_all();
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_BLACK2); /* Fresh boot */
    assert(!unwritten_dragon_is_white_title() && !unwritten_dragon_is_bw1_title());

    /* Act I pre-Accumula & Truth -> Black 1 (Reshiram) */
    unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_BLACK1);
    assert(!unwritten_dragon_is_white_title() && unwritten_dragon_is_bw1_title());
    unwritten_sync_bw1_ideology_from_work(UNWRITTEN_IDEOLOGY_TRUTH);
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_BLACK1);
    assert(!unwritten_dragon_is_white_title() && unwritten_dragon_is_bw1_title());

    /* Act I Ideals -> White 1 (Zekrom) */
    unwritten_sync_bw1_ideology_from_work(UNWRITTEN_IDEOLOGY_IDEALS);
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_WHITE1);
    assert(unwritten_dragon_is_white_title() && unwritten_dragon_is_bw1_title());

    /* Act I finished -> UNWRITTEN_SCENE_TWO_YEARS_LATER -> White 2 (Ideals) / Black 2 (Truth) */
    unwritten_save_set_pending_scene(UNWRITTEN_SCENE_TWO_YEARS_LATER);
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_WHITE2);
    assert(unwritten_dragon_is_white_title() && !unwritten_dragon_is_bw1_title());
    unwritten_sync_bw1_ideology_from_work(UNWRITTEN_IDEOLOGY_TRUTH);
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_BLACK2);
    assert(!unwritten_dragon_is_white_title() && !unwritten_dragon_is_bw1_title());

    /* Order 2: Act II coin-flip White 2 -> White 2 Title Screen */
    unwritten_save_reset_all();
    unwritten_set_active_era(UNWRITTEN_ERA_BW2);
    unwritten_save_set_act2_dragon_version(UNWRITTEN_ACT2_DRAGON_WHITE2);
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_WHITE2);

    /* Order 2 Fracture -> UNWRITTEN_SCENE_MEMORIES -> Black 1 (Reshiram) */
    unwritten_save_set_pending_scene(UNWRITTEN_SCENE_MEMORIES);
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_BLACK1);

    /* Order 2 Act I picked Truth (paradox!) -> UNWRITTEN_SCENE_RETURN -> still White 2! */
    unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    unwritten_sync_bw1_ideology_from_work(UNWRITTEN_IDEOLOGY_TRUTH);
    unwritten_save_set_pending_scene(UNWRITTEN_SCENE_NONE);
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_BLACK1);
    unwritten_save_set_pending_scene(UNWRITTEN_SCENE_RETURN);
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_WHITE2);

    /* Postgame Open-Era Travel: switches cleanly based on active era & original 0x41F0 pick */
    unwritten_save_set_pending_scene(UNWRITTEN_SCENE_NONE);
    unwritten_save_set_ideology_choice(UNWRITTEN_IDEOLOGY_NEGATED);
    *unwritten_event_work_get_work_ptr(UNWRITTEN_BW1_WORK_IDEOLOGY) = UNWRITTEN_IDEOLOGY_IDEALS;
    unwritten_set_active_era(UNWRITTEN_ERA_BW1);
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_WHITE1);
    unwritten_set_active_era(UNWRITTEN_ERA_BW2);
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_WHITE2);

    /* Chapter scenes override presentation without changing the saved Unova route. */
    assert(unwritten_title_logo(UNWRITTEN_TITLE_BLACK2, 0, false) == UNWRITTEN_TITLE_BLACK1);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT2_FRACTURED);
    assert(unwritten_title_logo(UNWRITTEN_TITLE_WHITE1, 1280, true) == UNWRITTEN_TITLE_WHITE1);
    unwritten_save_set_pending_scene(UNWRITTEN_SCENE_RETURN);
    unwritten_save_set_act2_fracture_vault_active(false);
    assert(unwritten_title_logo(UNWRITTEN_TITLE_WHITE2, 428, true) == UNWRITTEN_TITLE_WHITE2);
    unwritten_save_set_act2_fracture_vault_active(true);
    assert(unwritten_title_logo(UNWRITTEN_TITLE_WHITE2, 428, true) == UNWRITTEN_LOGO_GOLD);
    unwritten_save_set_act2_fracture_vault_active(false);
    unwritten_save_set_pending_scene(UNWRITTEN_SCENE_ACT3_WAKE);
    assert(unwritten_title_logo(UNWRITTEN_TITLE_WHITE2, 428, true) == UNWRITTEN_LOGO_GOLD);
    unwritten_save_set_pending_scene(UNWRITTEN_SCENE_NONE);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_ACT3_JOHTO);
    assert(unwritten_title_logo(UNWRITTEN_TITLE_WHITE2, 1024, true) == UNWRITTEN_LOGO_GOLD);
    assert(unwritten_dragon_get_title_screen() == UNWRITTEN_TITLE_WHITE2);
    unwritten_save_set_campaign_stage(UNWRITTEN_STAGE_TRUE_ENDING);
    assert(unwritten_title_logo(UNWRITTEN_TITLE_WHITE2, 428, true) == UNWRITTEN_LOGO_UNWRITTEN);
    assert(unwritten_title_logo(UNWRITTEN_TITLE_WHITE2, UNWRITTEN_SINNOH_ZONE_BASE, true) == UNWRITTEN_LOGO_PLATINUM);

    /* BW1 3D Field Effect Remap (Badges 1-8 M/F, Pokedex M/F, Xtransceiver M, shifted cut-ins) */
    assert(unwritten_resolve_bw1_field_effect_id(2, true) == 178);   /* Trio Badge M */
    assert(unwritten_resolve_bw1_field_effect_id(4, true) == 2);     /* Basic Badge M */
    assert(unwritten_resolve_bw1_field_effect_id(5, true) == 5);     /* Insect Badge M */
    assert(unwritten_resolve_bw1_field_effect_id(6, true) == 6);     /* Bolt Badge M */
    assert(unwritten_resolve_bw1_field_effect_id(7, true) == 7);     /* Quake Badge M */
    assert(unwritten_resolve_bw1_field_effect_id(8, true) == 8);     /* Jet Badge M */
    assert(unwritten_resolve_bw1_field_effect_id(9, true) == 179);   /* Freeze Badge M */
    assert(unwritten_resolve_bw1_field_effect_id(10, true) == 9);    /* Legend Badge M */
    assert(unwritten_resolve_bw1_field_effect_id(42, true) == 180);  /* Trio Badge F */
    assert(unwritten_resolve_bw1_field_effect_id(43, true) == 55);   /* Basic Badge F */
    assert(unwritten_resolve_bw1_field_effect_id(44, true) == 57);   /* Insect Badge F */
    assert(unwritten_resolve_bw1_field_effect_id(45, true) == 58);   /* Bolt Badge F */
    assert(unwritten_resolve_bw1_field_effect_id(46, true) == 59);   /* Quake Badge F */
    assert(unwritten_resolve_bw1_field_effect_id(47, true) == 60);   /* Jet Badge F */
    assert(unwritten_resolve_bw1_field_effect_id(48, true) == 181);  /* Freeze Badge F */
    assert(unwritten_resolve_bw1_field_effect_id(49, true) == 61);   /* Legend Badge F */
    assert(unwritten_resolve_bw1_field_effect_id(50, true) == 63);   /* Pokedex M */
    assert(unwritten_resolve_bw1_field_effect_id(51, true) == 64);   /* Pokedex F */
    assert(unwritten_resolve_bw1_field_effect_id(52, true) == 65);   /* Xtransceiver M */
    assert(unwritten_resolve_bw1_field_effect_id(17, true) == 30);   /* Shifted BW1 cut-in */
    /* BW2/Johto era must leave all field effect IDs untouched */
    assert(unwritten_resolve_bw1_field_effect_id(2, false) == 2);
    assert(unwritten_resolve_bw1_field_effect_id(4, false) == 4);
    assert(unwritten_resolve_bw1_field_effect_id(9, false) == 9);
    assert(unwritten_resolve_bw1_field_effect_id(42, false) == 42);
    assert(unwritten_resolve_bw1_field_effect_id(50, false) == 50);

    puts("unwritten_dragon_branching host C tests: ALL PASSED");
    return 0;
}
"""
        with tempfile.TemporaryDirectory(prefix="unwritten-dragon-test-") as tmp:
            tmp_dir = Path(tmp)
            main_c = tmp_dir / "test_unwritten_dragon.c"
            bin_path = tmp_dir / "test_unwritten_dragon"
            main_c.write_text(harness, encoding="utf-8")
            cmd = [
                "cc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-DBB2_HOST_TEST",
                f"-I{ROOT / 'compat/unwritten/src'}",
                f"-I{ROOT / 'compat/boundless-b2/src'}",
                str(main_c),
                str(ROOT / "compat/unwritten/src/unwritten_dragon_branch.c"),
                str(ROOT / "compat/unwritten/src/unwritten_save_timeskip.c"),
                str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"),
                "-o",
                str(bin_path),
            ]
            subprocess.run(cmd, check=True)
            res = subprocess.run([str(bin_path)], check=True, capture_output=True, text=True)
            self.assertIn("ALL PASSED", res.stdout)


if __name__ == "__main__":
    unittest.main()
