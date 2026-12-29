"""Host unit tests for Boundless Black 2 Vol. I + Vol. II base ROM integration."""
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "compat/boundless-b2/tools"))
import stage_romfs


def _make_fake_rom_with_ov36(ov36_bytes: bytes) -> bytes:
    # Minimal NDS header with 1 overlay (ID 36, uncompressed) in y9 + FAT
    header = bytearray(0x200)
    y9_off = 0x200
    fat_off = 0x240
    data_off = 0x300
    struct.pack_into("<II", header, 0x48, fat_off, 8)
    struct.pack_into("<II", header, 0x50, y9_off, 32)
    y9 = struct.pack("<IIIIIIII", 36, 0x0217F600, len(ov36_bytes), 0, 0, 0, 0, 0)
    fat = struct.pack("<II", data_off, data_off + len(ov36_bytes))
    rom = bytearray(data_off)
    rom[0:0x200] = header
    rom[y9_off : y9_off + 32] = y9
    rom[fat_off : fat_off + 8] = fat
    rom.extend(ov36_bytes)
    return bytes(rom)


class BoundlessVol1Vol2Tests(unittest.TestCase):
    def test_stage_romfs_extracts_both_ost_v24_and_v35_wild_bgm(self):
        # 1. OST V24 flat 4-byte format
        ov_v24 = bytearray(stage_romfs.OV36_OST_TBL_END + 16)
        ov_v24[stage_romfs.OV36_OST_SIG_OFF : stage_romfs.OV36_OST_SIG_OFF + 4] = stage_romfs.OV36_OST_SIG_BYTES
        struct.pack_into("<HH", ov_v24, stage_romfs.OV36_OST_TBL_OFF, 150, 0x0AF4)
        struct.pack_into("<HH", ov_v24, stage_romfs.OV36_OST_TBL_OFF + 4, 249, 0x0504)
        res_v24 = stage_romfs._extract_ost_wild_bgm(_make_fake_rom_with_ov36(bytes(ov_v24)))
        self.assertIsNotNone(res_v24)
        self.assertEqual(res_v24[0], 2)
        self.assertEqual(struct.unpack_from("<HH", res_v24[1], 0), (150, 0x0AF4))
        self.assertEqual(struct.unpack_from("<HH", res_v24[1], 4), (249, 0x0504))

        # 2. OST V35+ compacted 2-byte + LUT format
        ov_v35 = bytearray(stage_romfs.OV36_OST_TBL_END + 16)
        sig = stage_romfs.OV36_OST_V35_SIG_BYTES
        ov_v35[stage_romfs.OV36_OST_V35_SIG_OFF : stage_romfs.OV36_OST_V35_SIG_OFF + len(sig)] = sig
        struct.pack_into("<H", ov_v35, stage_romfs.OV36_OST_V35_TBL_OFF, 150 | (10 << 11))
        struct.pack_into("<H", ov_v35, stage_romfs.OV36_OST_V35_TBL_OFF + 2, 1083 | (5 << 11))
        struct.pack_into("<H", ov_v35, stage_romfs.OV36_OST_V35_LUT_OFF + 10 * 2, 0x0AF4)
        struct.pack_into("<H", ov_v35, stage_romfs.OV36_OST_V35_LUT_OFF + 5 * 2, 0x0478)
        res_v35 = stage_romfs._extract_ost_wild_bgm(_make_fake_rom_with_ov36(bytes(ov_v35)))
        self.assertIsNotNone(res_v35)
        self.assertEqual(res_v35[0], 2)
        self.assertEqual(struct.unpack_from("<HH", res_v35[1], 0), (150, 0x0AF4))
        self.assertEqual(struct.unpack_from("<HH", res_v35[1], 4), (1083, 0x0478))

        # 3. OST V25 (BB2 v1.1.0) AL[4] 106-entry flat table
        al4_v25 = bytearray(0x250E4)
        hook_off = stage_romfs.AL4_OST_V25_HOOK_ADDR - stage_romfs.AL4_EXPECTED_ADDR
        tbl_off = stage_romfs.AL4_OST_V25_TBL_ADDR - stage_romfs.AL4_EXPECTED_ADDR
        al4_v25[hook_off : hook_off + len(stage_romfs.AL4_OST_V25_HOOK_BYTES)] = stage_romfs.AL4_OST_V25_HOOK_BYTES
        struct.pack_into("<HH", al4_v25, tbl_off, 144, 0x0B95)
        struct.pack_into("<HH", al4_v25, tbl_off + 4, 249, 0x0504)
        res_v25 = stage_romfs._extract_ost_wild_bgm_al4(stage_romfs.AL4_EXPECTED_ADDR, bytes(al4_v25))
        self.assertIsNotNone(res_v25)
        self.assertEqual(res_v25[0], 2)
        self.assertEqual(struct.unpack_from("<HH", res_v25[1], 0), (144, 0x0B95))
        self.assertEqual(struct.unpack_from("<HH", res_v25[1], 4), (249, 0x0504))

    def test_compat_recipe_and_native_hooks_match_vol1_vol2(self):
        example = json.loads((ROOT / "compat/boundless-b2/recipe.example.json").read_text())
        self.assertEqual(example["content_version"], "1.1.0-vol1")
        self.assertEqual(len(example["patches"]), 2)
        self.assertEqual(example["patches"][0]["output_sha256"], example["patches"][1]["input_sha256"])
        self.assertEqual(example["patches"][1]["output_sha256"], example["expected_final_sha256"])

        nuz = (ROOT / "compat/boundless-b2/src/bb2_nuzlocke.c").read_text()
        self.assertIn("bb2_al6_find(kBallNeedle, sizeof(kBallNeedle))", nuz)

        ext_h = (ROOT / "compat/boundless-b2/src/bb2_ext_save.h").read_text()
        self.assertIn("BB2_TMHM_POCKET_CAP      224u", ext_h)

        ext_c = (ROOT / "compat/boundless-b2/src/bb2_ext_save.c").read_text()
        self.assertIn("al8_base + 0x0EA0u", ext_c)
        self.assertIn("AL4_EXTRA_TMHM_TABLE_V11 0x0221417Au", ext_c)

        pml_c = (ROOT / "compat/boundless-b2/src/bb2_pml.c").read_text()
        self.assertIn("bb2_tr3d_count(hdr)", pml_c)
        self.assertIn("bb2_tr3d_count(hdr)", (ROOT / "nds/payload/difficulty_rules.c").read_text())
        self.assertIn("AL4_BOSS_TR_NUM         57u", pml_c)

        p0004 = (ROOT / "compat/boundless-b2/patches/0004-arm9-pml-species-sprites-evo.patch").read_text()
        self.assertIn("hdr[0] == 0x44335254u", p0004)
        self.assertIn("int mapTrainerId = trainerId;", p0004)
        self.assertIn("slots[14] | ((u32)slots[15] << 8)", p0004)
        redirect = "if (diff == 2u && source >= 871u && source <= 999u) trainerId = source;"
        self.assertLess(p0004.index(redirect), p0004.index("TrainerData_ReadParty(trainerId, pokes);"))
        self.assertIn("bb2_battle_apply_tr3d_scaling((u32)mapTrainerId, party, true);", p0004)
        self.assertIn("GFL_ArcSystemGetDataMax(ARCID_ITEMGRA)", p0004)

        p0005 = (ROOT / "compat/boundless-b2/patches/0005-arm9-trainers-and-system-core.patch").read_text()
        self.assertIn("bb2_event_work_get_work_ptr(0x5014u)", p0005)

        p0006 = (ROOT / "compat/boundless-b2/patches/0006-field-scripts-map-encounters-and-followers.patch").read_text()
        self.assertIn("EventScriptCall_Create(gsys, 10091, NULL, work.heapId)", p0006)
        self.assertNotIn("PokemonParty_GetPkmCount(GameData_GetParty(work.gameData)) > 0", p0006)
        self.assertIn("BB2_SELECT_OPT_AUTO_FAST_FORWARD", p0006)
        self.assertIn("GameEvent_HoldNormalSpeed(selectEvent)", p0006)
        self.assertIn("bb2_capswap_create_event(gsys, gameData)", p0006)
        self.assertIn("bb2_static_reroll_wrap_event(", p0006)
        self.assertIn("100% Hidden Grotto respawn every 256 steps", p0006)

        p0007 = (ROOT / "compat/boundless-b2/patches/0007-battle-engine-ai-and-battle-info.patch").read_text()
        self.assertIn("bb2_ai_op63_move_param_or_flag", p0007)
        self.assertIn("bb2_ai_op81_if_target_is_ally", p0007)
        self.assertIn("bb2_ai_op104_grounded_terrain", p0007)
        self.assertIn("bb2_client_is_unselectable_move", p0007)
        self.assertIn("AIConditionalJump(vm, op, GetBattleMonStat(mon, BATTLEMON_ATTACK),", p0007)
        for stale in (
            "bb2_ai_op46_opp_outspeeds_and_kos",
            "bb2_ai_op66_target_weak_dmg",
            "bb2_ai_op68_sleep_turns_remain",
            "bb2_ai_op89_all_opps_faster_or_tied",
            "bb2_ai_op96_move_kos_check",
            "bb2_ai_op100_no_opp_deals_third_hp",
            "bb2_ai_op105_opp_kos_or_2hkos",
        ):
            self.assertNotIn(stale, p0007)
        self.assertIn("HandlerPickupSwitchOut", p0007)
        self.assertIn("HandlerHeavyMetalDef", p0007)
        self.assertIn("ABILITY_RUN_AWAY", p0007)
        self.assertIn("bb2_bag_autosort_battle_bag(work->param->bag, work->param->heapId);", p0007)
        self.assertIn("bb2_capswap_stash_caught(work->pkm, work->dex.mode == 0)", p0007)

        p0008 = (ROOT / "compat/boundless-b2/patches/0008-ui-party-summary-box-pokedex.patch").read_text()
        self.assertIn("bb2_mega_dex_form_msg_id(", p0008)
        self.assertIn("{ 1, 17, 30, 7 }", p0008)
        self.assertIn("bb2_capswap_format_prompt(", p0008)
        self.assertIn("bb2_capswap_is_in_pokelist()", p0008)

        p0009 = (ROOT / "compat/boundless-b2/patches/0009-ui-bag-menus-intro-and-facilities.patch").read_text()
        self.assertIn('"INSTANT UI"', p0009)
        self.assertIn('"3D BACKDROPS"', p0009)
        self.assertIn('"BATTLE INFO"', p0009)
        self.assertIn('"OVERWORLD ENC."', p0009)
        self.assertIn('"BAG AUTO-SORT"', p0009)
        self.assertIn("ConfigPanel_IsBattleStyleLocked()", p0009)
        # Nuzlocke intro Yes/No: arg2 selects cursor row (0→No), not cancelability alone.
        self.assertIn(
            "IntroMessage_OpenMenu(cmd->msg, items, 2, TRUE, (u16)((args[2] != 0) ? 0 : 1));",
            p0009,
        )
        self.assertIn(
            "{ INTRO_COMMAND_YES_NUMBER, { GameStart_Text_Yes, GameStart_Text_No, FALSE } }",
            p0009,
        )
        self.assertIn("BmpMenuList_Create(&header, 0, cursorRow, heapId);", p0009)
        self.assertNotIn("src/app/report/report_event.c", p0009)
        self.assertIn("bb2_bag_autosort_field_bag(work->bag, work->heapId);", p0009)
        self.assertIn("sMaleAppearanceResourcesWhite2", p0009)
        self.assertIn("sFemaleAppearanceResourcesWhite2", p0009)
        # Removed/consolidated rows must not reappear in Options menu
        for removed in ('"INSTANT TEXT"', '"INSTANT HP"', '"INSTANT EXP"',
                        '"SHINY SPARKLE"', '"DEXNAV SHINY"', '"SHINY ODDS"'):
            self.assertNotIn(removed, p0009)

        col_h = (ROOT / "compat/boundless-b2/src/bb2_collection.h").read_text()
        self.assertIn("#define BB2_CFG0_UI_THEME_WHITE2_BIT  (1u << 11)", col_h)
        self.assertIn("#define BB2_CFG0_QUICK_SAVE_BIT       (1u << 13)", col_h)
        self.assertIn("#define BB2_CFG0_BAG_AUTOSORT_OFF_BIT (1u << 14)", col_h)
        self.assertIn("#define BB2_CFG0_OW_ENC_OFF_BIT       (1u << 15)", col_h)

        col_c = (ROOT / "compat/boundless-b2/src/bb2_collection.c").read_text()
        self.assertIn("BB2_COL_OPT_HARDLOCKED_MASK", col_c)
        self.assertIn("BB2_CFG0_OW_ENC_OFF_BIT", col_c)
        self.assertIn("BB2_CFG0_UI_THEME_WHITE2_BIT", col_c)
        self.assertIn("bb2_col_is_battle_style_locked", col_c)
        self.assertIn("bb2_col_get_ui_theme_from_cfg", col_c)
        self.assertIn("bb2_col_set_ui_theme_to_cfg", col_c)
        self.assertIn("bb2_col_get_color_theme_from_cfg", col_c)
        self.assertIn("bb2_col_set_color_theme_to_cfg", col_c)
        self.assertIn("bb2_col_sync_themes_from_cfg", col_c)
        self.assertNotIn("bb2_col_is_quick_save_enabled", col_c)
        self.assertIn("bb2_col_is_bag_autosort_enabled_from_cfg", col_c)
        self.assertIn("bb2_col_get_ui_theme_from_cfg(config)", p0009)
        self.assertIn("bb2_col_set_ui_theme_to_cfg(options->config, uiTheme)", p0009)
        self.assertIn("bb2_col_get_color_theme_from_cfg(config)", p0009)
        self.assertIn("bb2_col_set_color_theme_to_cfg(options->config, accentTheme)", p0009)
        for removed_3ds in ('"SPEED UP"', '"60 FPS"', '"QUICK MENU"', '"QUICK SAVE"'):
            self.assertNotIn(removed_3ds, p0009)

        ow_c = (ROOT / "compat/boundless-b2/src/bb2_ow_encounters.c").read_text()
        self.assertIn("!bb2_col_is_ow_encounters_enabled()", ow_c)

        btl_c = (ROOT / "compat/boundless-b2/src/bb2_battle.c").read_text()
        self.assertIn("bb2_battle_get_post_unova_cap", btl_c)
        self.assertIn("kJohtoBaseCaps", btl_c)
        self.assertNotIn("kJohtoBaseCaps", btl_c)
        self.assertIn("if (!is_unwritten_base) {\n        return 0u;", btl_c)
        self.assertIn("if (is_unwritten_base ? (lvl > cap) : (lvl >= cap))", btl_c)

        p0004 = (ROOT / "compat/boundless-b2/patches/0004-arm9-pml-species-sprites-evo.patch").read_text()
        self.assertIn("bb2_is_unwritten_base()", p0004)

    def test_intro_reload_appearance_scene_binds_open_anims_not_gender(self):
        """Regression guard: IntroG3d_ReloadAppearanceScene must bind OPEN_* and unbind GENDER_*
        (matching IntroG3d_Create) because sScriptAppearance immediately runs IntroG3d_Open, which
        binds GENDER_* when the open animation finishes; pre-binding GENDER_* causes
        NNS_G3dRenderObjAddAnmObj to create a self-looping linked list and hang the game thread."""
        p0009 = (ROOT / "compat/boundless-b2/patches/0009-ui-bag-menus-intro-and-facilities.patch").read_text()
        start = p0009.index("+void IntroG3d_ReloadAppearanceScene(IntroG3d *g3d, u32 gender) {")
        end = p0009.index("\n+}", start) + 3
        fn = p0009[start:end]
        self.assertIn("GFL_G3DActorBindAnim(actor, INTRO_G3D_ANIM_OPEN_JOINT);", fn)
        self.assertIn("GFL_G3DActorBindAnim(actor, INTRO_G3D_ANIM_OPEN_MATERIAL);", fn)
        self.assertIn("GFL_G3DActorUnbindAnim(actor, INTRO_G3D_ANIM_GENDER_JOINT);", fn)
        self.assertIn("GFL_G3DActorUnbindAnim(actor, INTRO_G3D_ANIM_GENDER_MATERIAL);", fn)
        self.assertIn("GFL_G3DActorUnbindAnim(actor, INTRO_G3D_ANIM_GENDER_TEXTURE_PATTERN);", fn)
        self.assertNotIn("GFL_G3DActorBindAnim(actor, INTRO_G3D_ANIM_GENDER_JOINT);", fn)
        self.assertNotIn("GFL_G3DActorBindAnim(actor, INTRO_G3D_ANIM_GENDER_MATERIAL);", fn)
        self.assertNotIn("GFL_G3DActorBindAnim(actor, INTRO_G3D_ANIM_GENDER_TEXTURE_PATTERN);", fn)

    def test_battle_party_summary_wraps_ability_and_move_descriptions(self):
        """Regression guard: Boundless ability/move descriptions exceed the 144px bottom-screen
        battle summary window width and must word-wrap cleanly instead of clipping into SP. ATK."""
        p0007 = (ROOT / "compat/boundless-b2/patches/0007-battle-engine-ai-and-battle-info.patch").read_text()
        self.assertIn("BattlePartyListBmp_WrapString(", p0007)
        self.assertIn("GFL_FontGetCharWidth(", p0007)
        self.assertGreaterEqual(p0007.count("BattlePartyListBmp_WrapString(str, work->param->font,"), 2)

    def test_new_game_clears_loaded_b2dexext_and_dexnav_ram(self):
        """Regression guard: starting New Game over an existing save must clear loaded B2DEXEXT
        (extended Pokédex species/forms, displayed forms, TLVs) and B2DEXNAV state in RAM."""
        import subprocess
        import tempfile

        p0003 = (ROOT / "compat/boundless-b2/patches/0003-arm9-save-box-bag-dex-eventwork.patch").read_text()
        self.assertIn("+    bb2_on_new_game();", p0003)
        self.assertIn("Vol. II #75: always allow New Game to overwrite an existing save", p0003)
        self.assertIn("+    (void)save;", p0003)
        self.assertIn(
            "-    if (SaveControl_GetStatus(save) == TRUE && SaveControl_IsDataAlreadyPresent(save) == TRUE) {",
            p0003,
        )

        fixture = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "bb2_ext_save.h"

const uint8_t *bb2_al4_ptr(uint32_t addr, size_t len) { (void)addr; (void)len; return NULL; }
const uint8_t *bb2_al8_ptr(uint32_t addr, size_t len) { (void)addr; (void)len; return NULL; }
uint32_t bb2_al8_base(void) { return 0u; }

int main(void) {
    uint8_t *nav;
    uint8_t *fusn;
    uint16_t *wk;
    uint32_t gen0, gen1;

    /* Start in active loaded state, then populate extended Pokédex species, extended form
     * (Galarian Zigzagoon), DexNav, fusion, and EventWork as if an existing save was loaded. */
    bb2_on_new_game();
    bb2_dex_ext_set_bit(721, 0, true);
    bb2_dex_ext_set_bit(721, 1, true);
    bb2_dex_ext_set_bit(1045, 0, true);
    bb2_dex_ext_set_bit(1045, 2, true);
    bb2_dex_ext_mark_form_seen(263, 2, 1, false);
    nav = bb2_get_dexnav_buf();
    nav[0] = 42;
    nav[0xA00] = 9;
    fusn = bb2_get_fusion_slot(0);
    fusn[0] = 1;
    wk = bb2_event_work_get_work_ptr(0x5001);
    assert(wk != NULL);
    *wk = 35;

    assert(bb2_dex_ext_get_bit(721, 0) == true);
    assert(bb2_dex_ext_get_bit(1045, 0) == true);
    assert(bb2_dex_ext_has_seen_form(263, 1, false) == true);
    assert(bb2_dex_ext_get_displayed_form(263) == 1);
    gen0 = bb2_get_load_generation();

    /* New Game reset must wipe every piece of extended save RAM cleanly */
    bb2_on_new_game();
    gen1 = bb2_get_load_generation();
    assert(gen1 == gen0 + 1u);

    assert(bb2_dex_ext_get_bit(721, 0) == false);
    assert(bb2_dex_ext_get_bit(721, 1) == false);
    assert(bb2_dex_ext_get_bit(1045, 0) == false);
    assert(bb2_dex_ext_get_bit(1045, 2) == false);
    assert(bb2_dex_ext_has_seen_form(263, 1, false) == false);
    assert(bb2_dex_ext_get_displayed_form(263) == 0xFFFFu);
    assert(bb2_dex_ext_get_displayed_form(721) == 0xFFFFu);
    assert(nav[0] == 0 && nav[0xA00] == 0);
    assert(fusn[0] == 0);
    assert(*wk == 0);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "fixture.c"
            exe = root / "fixture"
            src.write_text(fixture)
            subprocess.run(
                [
                    "cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                    "-DBB2_HOST_TEST",
                    "-I" + str(ROOT / "compat/boundless-b2/src"),
                    "-I" + str(ROOT / "shared"),
                    str(ROOT / "compat/boundless-b2/src/bb2_ext_save.c"),
                    str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"),
                    str(src),
                    "-o", str(exe),
                ],
                check=True,
            )
            subprocess.run([str(exe)], check=True)

    def test_battle_hang_and_watchdog_guards(self):
        """Regression guards for Core-0 stall diagnostics, atomic stall-pump frame stamp,
        PXI FIFO serialization, and battle AI/context fixes."""
        p0002 = (ROOT / "patches/port/0002-nitro-platform-fs-os-options.patch").read_text()
        self.assertIn("static volatile uint32_t sLastFrameGen;", p0002)
        self.assertIn("NitroPortPlatform_Lock(&sRecvLock);", p0002)

        p0008 = (ROOT / "patches/port/0008-resident-3ds-runtime-and-threading.patch").read_text()
        self.assertIn("NitroPort_Gx3dStateDump();", p0008)
        self.assertIn("NitroPort_ThreadDump();", p0008)
        self.assertIn("LogWritePending();", p0008)

        btl_c = (ROOT / "compat/boundless-b2/src/bb2_battle.c").read_text()
        self.assertIn("s_dmgMoveDepth--;", btl_c)
        self.assertIn("{ BATTLE_EVENT_CALCULATION_DAMAGE, bb2_handler_fluffy },", btl_c)

        ai_c = (ROOT / "compat/boundless-b2/src/bb2_battle_ai.c").read_text()
        self.assertIn("bb2_ai_calc_damage(sf, GetMonID(atk), GetMonID(def), m, 1, 0)", ai_c)
        self.assertIn("if (sf == NULL || selfMon == NULL || enemyMon == NULL) return FALSE;", ai_c)
        self.assertIn("if (mainMod == NULL || mainMod->server == NULL)", ai_c)

        p0007 = (ROOT / "compat/boundless-b2/patches/0007-battle-engine-ai-and-battle-info.patch").read_text()
        self.assertIn("if (!VM_Run(vm) && !(work->status & TRAI_STATUS_MOVE_DONE))", p0007)
        self.assertIn("while (value != TRAI_LIST_END && i < 2048);", p0007)
        self.assertIn("if (type >= NELEMS(MOVE_TYPE_TILE_PALETTES))", p0007)

    def test_bb2_compat_verify_romfs_rejects_stale_and_mismatched_romfs(self):
        """Host C test: bb2_compat_verify_romfs rejects pre-v1.1.0 AL4 (146120B),
        missing AL6, and mismatched compat_version.txt, while accepting v1.1.0 RomFS."""
        import subprocess
        import tempfile

        fixture = r'''
#include "bb2_compat.h"
#include <assert.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>

void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
extern void bb2_compat_reset_for_test(void);

static uint8_t *make_bin(const char magic[8], uint32_t base, uint32_t payload_sz, size_t *out_sz) {
    size_t total = 20u + payload_sz;
    uint8_t *buf = (uint8_t *)calloc(1u, total);
    assert(buf != NULL);
    memcpy(buf, magic, 8u);
    buf[8]  = (uint8_t)(base & 0xFFu);
    buf[9]  = (uint8_t)((base >> 8) & 0xFFu);
    buf[10] = (uint8_t)((base >> 16) & 0xFFu);
    buf[11] = (uint8_t)((base >> 24) & 0xFFu);
    buf[12] = (uint8_t)(payload_sz & 0xFFu);
    buf[13] = (uint8_t)((payload_sz >> 8) & 0xFFu);
    buf[14] = (uint8_t)((payload_sz >> 16) & 0xFFu);
    buf[15] = (uint8_t)((payload_sz >> 24) & 0xFFu);
    *out_sz = total;
    return buf;
}

int main(void) {
    char err[256];
    size_t sz4_old = 0, sz4_v11 = 0, sz6 = 0;
    uint8_t *al4_old = make_bin("BB2AL4\0\0", BB2_AL4_BASE, 146120u, &sz4_old);
    uint8_t *al4_v11 = make_bin("BB2AL4\0\0", BB2_AL4_BASE, 151780u, &sz4_v11);
    uint8_t *al6     = make_bin("BB2AL6\0\0", BB2_AL6_BASE, 16768u, &sz6);

    /* 1. Missing AL4 -> rejected */
    bb2_compat_reset_for_test();
    assert(!bb2_compat_verify_romfs(NULL, err, sizeof(err)));
    assert(strstr(err, "boundless_al4.bin") != NULL);

    /* 2. Stale pre-v1.1.0 AL4 (146120 bytes) -> rejected */
    bb2_compat_reset_for_test();
    assert(bb2_compat_init_buf(al4_old, sz4_old));
    assert(bb2_compat_init_al6_buf(al6, sz6));
    assert(!bb2_compat_verify_romfs(NULL, err, sizeof(err)));
    assert(strstr(err, "pre-v1.1.0") != NULL);

    /* 3. v1.1.0 AL4 without AL6 -> rejected */
    bb2_compat_reset_for_test();
    assert(bb2_compat_init_buf(al4_v11, sz4_v11));
    assert(!bb2_compat_verify_romfs(NULL, err, sizeof(err)));
    assert(strstr(err, "boundless_al6.bin") != NULL);

    /* 4. v1.1.0 AL4 + AL6 with mismatched compat_version.txt -> rejected */
    assert(bb2_compat_init_al6_buf(al6, sz6));
    assert(!bb2_compat_verify_romfs("boundless-b2 1.0.10-vol2\n", err, sizeof(err)));
    assert(strstr(err, "mismatch") != NULL);

    /* 5. v1.1.0 AL4 + AL6 with matching compat_version.txt -> accepted */
    assert(bb2_compat_verify_romfs("boundless-b2 1.1.0-vol1\n", err, sizeof(err)));

    /* 6. v1.1.0 AL4 + AL6 with NULL compat_version.txt (pre-stamp v1.1.0 RomFS) -> accepted */
    assert(bb2_compat_verify_romfs(NULL, err, sizeof(err)));

    free(al4_old);
    free(al4_v11);
    free(al6);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "fixture.c"
            exe = root / "fixture"
            src.write_text(fixture)
            subprocess.run(
                [
                    "cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                    "-DBB2_HOST_TEST",
                    "-I" + str(ROOT / "compat/boundless-b2/src"),
                    "-I" + str(ROOT / "shared"),
                    str(ROOT / "compat/boundless-b2/src/bb2_compat.c"),
                    str(src),
                    "-o", str(exe),
                ],
                check=True,
            )
            subprocess.run([str(exe)], check=True)

    def test_vol1_strategy_pokedex_hooks_and_budget(self):
        manifest = json.loads((ROOT / "compat/boundless-b2/manifest.json").read_text())
        file_srcs = {entry["src"] for entry in manifest["files"]}
        self.assertIn("src/bb2_pokedex_strategy.c", file_srcs)
        self.assertIn("src/bb2_pokedex_strategy.h", file_srcs)

        strat_h = (ROOT / "compat/boundless-b2/src/bb2_pokedex_strategy.h").read_text()
        strat_c = (ROOT / "compat/boundless-b2/src/bb2_pokedex_strategy.c").read_text()
        for sym in (
            "bb2_dex_on_open",
            "bb2_dex_set_promote_cb",
            "bb2_dex_info_init",
            "bb2_dex_info_keys",
            "bb2_dex_info_touch",
            "bb2_dex_info_end",
            "bb2_dex_get_display_info",
            "bb2_dex_is_moves_tab",
            "bb2_dex_is_nav_locked",
        ):
            self.assertIn(sym, strat_h)
            self.assertIn(sym, strat_c)
        # Seen-only gating, unseen hiding, skipped mid-stage bridging, real caught details, full jump promotion
        self.assertIn("EVO_FLAG_SEEN", strat_c)
        self.assertIn("EVO_FLAG_SKIP_STAGE", strat_c)
        self.assertIn("has_seen_mega_for(", strat_c)
        self.assertIn("is_species_form_seen(", strat_c)
        self.assertIn("commit_displayed_form(", strat_c)
        self.assertIn("PokedexInfo_SetPokemon(info_main, sp, form, (u16)sex, (u16)rare, pid, is_caught);", strat_c)
        self.assertNotIn("s_evo_jump_sp", strat_c)
        self.assertNotIn("PokedexInfo_SetCaughtLabel", strat_c)
        # Fade only the list palettes for tab changes and all OBJ on close.
        self.assertNotIn("btm_icons_defer", strat_c)
        self.assertNotIn("set_btm_icons_visible(", strat_c)
        sync = strat_c.split("void bb2_dex_info_sync_icons(", 1)[1].split("void bb2_dex_info_end(", 1)[0]
        self.assertIn("16 - ev", sync)
        self.assertIn("blend_main->plane1 & GX_BLEND_PLANEMASK_OBJ", sync)
        self.assertIn("CellActorSystem_GetPlttVramAddr(s_dex.pltt_main, FALSE)", sync)
        self.assertIn("blend_main->plane1 |= GX_BLEND_PLANEMASK_OBJ", strat_c)
        self.assertIn("release_all_icon_resources();", strat_c.split("void bb2_dex_info_end(", 1)[1])
        # Widescreen column-128 guard for MOVES headbar species title
        self.assertIn("sb_fit_width(&sb, 80u)", strat_c)

        ext_h = (ROOT / "compat/boundless-b2/src/bb2_ext_save.h").read_text()
        ext_c = (ROOT / "compat/boundless-b2/src/bb2_ext_save.c").read_text()
        self.assertIn("bb2_extra_tmhm_table(", ext_h)
        self.assertIn("bb2_extra_tmhm_table(", ext_c)

        p0008 = (ROOT / "compat/boundless-b2/patches/0008-ui-party-summary-box-pokedex.patch").read_text()
        self.assertIn("0xE0000", p0008)
        self.assertIn("64, 64, 48, 48, 32, 32", p0008)
        self.assertIn("ICON_MOVES", p0008)
        self.assertIn("movesNormalAnim = 31;", p0008)
        self.assertIn("movesPushedAnim = 32;", p0008)
        self.assertIn("PokedexDetailTouchbar_RecenterTabs", p0008)
        self.assertIn("PokedexDetailTouchbar_EnableNationalMode", p0008)
        self.assertIn("PokedexDetailHeadbar_SetMovesTitle", p0008)
        self.assertIn("if (x < 132) x = 132;", p0008)
        self.assertNotIn("PokedexInfo_SetCaughtLabel", p0008)
        self.assertIn("bb2_pokedex_promote_to_national", p0008)
        self.assertIn("bb2_dex_info_change_pokemon_cb", p0008)
        self.assertIn("bb2_dex_on_open(", p0008)
        self.assertIn("bb2_dex_info_start_out(work->blendMain, work->exit == INFO_EXIT_SCREEN)", p0008)
        self.assertIn("PokedexDetailBlend_Update(work->blendMain, work->blendSub);\n+    bb2_dex_info_sync_icons(work->blendMain);", p0008)
        self.assertIn("bb2_dex_info_init(", p0008)
        self.assertIn("bb2_dex_get_display_info(", p0008)

    def test_full_party_capture_uses_live_event_heap(self):
        # The field map is closed before battle and reopens after the swap.
        src = (ROOT / "compat/boundless-b2/src/bb2_capture_swap.c").read_text()
        swap = src[src.index("static void launch_ov297("):src.index("void *bb2_capswap_create_event(")]
        self.assertNotIn("HEAPID_FIELD_MAP", swap)
        self.assertIn("load_box_transfer_msg(HEAPID_GAME_EVENT,", swap)
        self.assertIn("PokemonListParam_Create(gd, PARTY_LIST_MODE_DAY_CARE, party, HEAPID_GAME_EVENT)", swap)
        self.assertIn("GFL_HeapAllocate(HEAPID_GAME_EVENT, sizeof(PokemonStatusParam)", swap)

    def test_full_party_capture_preserves_victory_music_parity(self):
        # 3DS: EventBattleReturn must not fade out SEQ_BGM_WIN1 unless a leveled-up mon actually evolves,
        # and bb2_capture_swap must resume victory BGM after a real evolution when Jukebox is off.
        p0007 = (ROOT / "compat/boundless-b2/patches/0007-battle-engine-ai-and-battle-info.patch").read_text()
        self.assertIn("bb2_capswap_note_win_bgm((u16)GFL_SoundBGMGetID());", p0007)
        self.assertIn("if (!hasEvo) {", p0007)

        cs_3ds = (ROOT / "compat/boundless-b2/src/bb2_capture_swap.c").read_text()
        self.assertIn("bb2_jukebox_get_track() == 0u && !GFL_SoundBGMIsPlaying()", cs_3ds)
        self.assertIn("GFL_SoundBGMPlay(bgm, SND_CHANNEL_MASK_ALL);", cs_3ds)

        # NDS: matching OV 166 fade-out hook + capture_swap.c resume fallback.
        pf = (ROOT / "tools/nds/patch_features.py").read_text()
        self.assertIn("(166, 0x0219D200, 'Hook_CapSwap_OV166_FadeOutBgm',   0x02005EA0)", pf)
        cs_nds = (ROOT / "nds/payload/capture_swap.c").read_text()
        self.assertIn("c_hook_capswap_ov166_fadeout_bgm(", cs_nds)
        self.assertIn("CS_CheckEvolveSpecies(", cs_nds)
        self.assertIn("!CS_GFL_SoundBGMIsPlaying()", cs_nds)
        self.assertIn("CS_GFL_SoundBGMPlay((uint32_t)bgm, 0xFFFFu);", cs_nds)

    def test_battle_bag_catch_pct_and_quick_throw(self):
        bi_h = (ROOT / "compat/boundless-b2/src/bb2_battle_info.h").read_text()
        bi_c = (ROOT / "compat/boundless-b2/src/bb2_battle_info.c").read_text()
        for sym in (
            "bb2_battle_info_draw_ball_catch_pct",
            "bb2_quick_throw_save_last_ball",
            "bb2_quick_throw_on_root_start",
            "bb2_quick_throw_poll",
            "bb2_quick_throw_clear",
        ):
            self.assertIn(sym, bi_h)
            self.assertIn(sym, bi_c)
        self.assertIn("0x5016", bi_c)

        p0005 = (ROOT / "compat/boundless-b2/patches/0005-arm9-trainers-and-system-core.patch").read_text()
        self.assertIn("InfoWindow_SetQuickThrowStrip", p0005)
        self.assertIn("InfoWindow_ClearQuickThrowStrip", p0005)

        p0007 = (ROOT / "compat/boundless-b2/patches/0007-battle-engine-ai-and-battle-info.patch").read_text()
        self.assertIn("bb2_battle_info_draw_ball_catch_pct", p0007)
        self.assertIn("bb2_quick_throw_on_root_start", p0007)
        self.assertIn("bb2_quick_throw_poll", p0007)
        self.assertIn("bb2_quick_throw_save_last_ball", p0007)

    def test_bw1_protagonists_and_parity_features(self):
        pml_c = (ROOT / "compat/boundless-b2/src/bb2_pml.c").read_text()
        self.assertIn("bb2_bw1_remap_file", pml_c)
        self.assertIn("GFL_ArcSystemGetDataMax", pml_c)

        p0009 = (ROOT / "compat/boundless-b2/patches/0009-ui-bag-menus-intro-and-facilities.patch").read_text()
        self.assertIn("INTRO_SCRIPT_STYLE", p0009)
        self.assertIn("IntroG3d_ReloadStyleScene", p0009)
        self.assertIn('"FAST BATTLES"', p0009)
        self.assertIn("OPTION_COL_INSTANT_UI", p0009)
        self.assertIn("OPTION_COL_FAST_SPEED", p0009)

        col_h = (ROOT / "compat/boundless-b2/src/bb2_collection.h").read_text()
        self.assertIn("BB2_COL_OPT_FAST_SPEED_MASK BB2_COL_OPT_FAST_ANIMATIONS", col_h)
        self.assertIn("BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_FAST_ANIMATIONS", col_h)

        ow_h = (ROOT / "compat/boundless-b2/src/bb2_overworld.h").read_text()
        ow_c = (ROOT / "compat/boundless-b2/src/bb2_overworld.c").read_text()
        p0005 = (ROOT / "compat/boundless-b2/patches/0005-arm9-trainers-and-system-core.patch").read_text()
        self.assertIn("bb2_apply_fake_rtc_time", ow_h)
        self.assertIn("bb2_apply_fake_rtc_time", ow_c)
        self.assertIn("bb2_apply_fake_rtc_time", p0005)

        owe_c = (ROOT / "compat/boundless-b2/src/bb2_ow_encounters.c").read_text()
        self.assertIn("bb2_is_infinite_repel_active", owe_c)

        ai_c = (ROOT / "compat/boundless-b2/src/bb2_battle_ai.c").read_text()
        self.assertIn("bai_reveal_observe(ai_reveal_state()", ai_c)

    def test_3d_backdrops_mega_gen69_moves_and_minigames(self):
        manifest = json.loads((ROOT / "compat/boundless-b2/manifest.json").read_text())
        file_srcs = {entry["src"] for entry in manifest["files"]}
        for f in (
            "src/bb2_mega.h",
            "src/bb2_mega.c",
            "src/bb2_battle_moves.h",
            "src/bb2_battle_moves.c",
            "src/bb2_minigames.h",
            "src/bb2_minigames.c",
        ):
            self.assertIn(f, file_srcs)

        # Keep the Options row visible even when only base backgrounds are installed.
        col_c = (ROOT / "compat/boundless-b2/src/bb2_collection.c").read_text()
        self.assertIn("bb2_battle_bg_table_id", col_c)
        self.assertIn("bb2_battle_resolve_def_3d_bg", col_c)
        self.assertIn("bb2_col_default_options", col_c)
        col_h = (ROOT / "compat/boundless-b2/src/bb2_collection.h").read_text()
        self.assertIn("BB2_3D_BACKDROPS_DEFAULT_ON", col_h)
        self.assertIn("BB2_COL_OPT_3D_BACKDROPS_OFF", col_h)
        p0009 = (ROOT / "compat/boundless-b2/patches/0009-ui-bag-menus-intro-and-facilities.patch").read_text()
        self.assertIn("ConfigPanel_IsOptionHidden", p0009)
        self.assertNotIn("OPTION_COL_3D_BACKDROPS && !", p0009)

        # Native Mega / Primal / Ultra Burst / Crowned Form engine
        mega_c = (ROOT / "compat/boundless-b2/src/bb2_mega.c").read_text()
        for tok in (
            "BB2_MEGA_TBL_FILE",
            "BB2_ITEM_KEY_STONE",
            "0x04BAu",
            "0x04BDu",
            "bb2_mega_on_move_select_start",
            "bb2_mega_process_turn_evolutions",
            "bb2_mega_on_member_in",
            "bb2_mega_on_write_to_src_revert",
        ):
            self.assertIn(tok, mega_c)

        # Gen 6-9 Custom Moves, Abilities & Terrain engine
        mv_c = (ROOT / "compat/boundless-b2/src/bb2_battle_moves.c").read_text()
        for tok in (
            "bb2_move_add_extra_item",
            "bb2_ability_add_extra_item_gen69",
            "bb2_terrain_set",
            "bb2_terrain_apply_damage_mods",
            "bb2_moves_on_turn_end",
            "bb2_moves_on_member_in",
        ):
            self.assertIn(tok, mv_c)

        p0007 = (ROOT / "compat/boundless-b2/patches/0007-battle-engine-ai-and-battle-info.patch").read_text()
        self.assertIn("bb2_mega_on_move_select_start", p0007)
        self.assertIn("bb2_mega_process_turn_evolutions", p0007)
        self.assertIn("bb2_move_add_extra_item", p0007)
        self.assertIn("bb2_terrain_apply_damage_mods", p0007)

        # Native Voltorb Flip (0x16b) & Game Corner Slots (0x171) mini-apps
        mg_c = (ROOT / "compat/boundless-b2/src/bb2_minigames.c").read_text()
        self.assertIn("bb2_minigame_launch_voltorb_flip", mg_c)
        self.assertIn("bb2_minigame_launch_slots", mg_c)
        self.assertIn("0x5012u", mg_c)
        p0006 = (ROOT / "compat/boundless-b2/patches/0006-field-scripts-map-encounters-and-followers.patch").read_text()
        self.assertIn("bb2_minigame_launch_voltorb_flip(env)", p0006)
        self.assertIn("bb2_minigame_launch_slots(env)", p0006)

    def test_gen69_items_full_abilities_moves_and_mega_hp_badge(self):
        """Regression guard for ROM-verified Gen 6-9 battle item IDs (803/813/814/815/742/776..778/819..822/824),
        complete Gen 6-9 + G-Max 400..413 ability & move coverage, Gen 6-8 Rapid Spin/Defog/Knock Off updates,
        and the Mega Evolution HP-bar DNA badge."""
        btl_c = (ROOT / "compat/boundless-b2/src/bb2_battle.c").read_text()
        self.assertIn("case 813u: /* Assault Vest */", btl_c)
        self.assertIn("GetBattleMonHeldItem(m) == 814u /* Heavy-Duty Boots */", btl_c)
        self.assertIn("return bb2_item_add_extra_item_gen69(mon, itemId, monId, pri, subPri);", btl_c)
        self.assertNotIn("case 803u: /* Assault Vest */", btl_c)
        self.assertNotIn("case 815u: /* Protective Pads */", btl_c)

        mv_c = (ROOT / "compat/boundless-b2/src/bb2_battle_moves.c").read_text()
        for tok in (
            "#define ITEM_BOOSTER_ENERGY         742u",
            "#define ITEM_TERRAIN_EXTENDER       803u",
            "#define ITEM_HEAVY_DUTY_BOOTS       814u",
            "#define ITEM_WEAKNESS_POLICY        815u",
            "#define ITEM_ELECTRIC_SEED          819u",
            "#define ITEM_MIRROR_HERB            824u",
            "bb2_item_add_extra_item_gen69",
            "bb2_sticky_web_clear",
            "bb2_aurora_veil_clear",
            "case 813u: /* Triple Axel */",
            "case 860u: /* Population Bomb */",
            "case 601u: /* Geomancy */",
            "case 905u: /* Electro Shot */",
            "case 903u: /* Syrup Bomb */",
            "case 917u: /* Psychic Noise */",
            "case 281u: /* Protosynthesis */",
            "case 282u: /* Quark Drive */",
            "case 176u: /* Stance Change */",
            "case 241u: /* Gulp Missile */",
            "case 258u: /* Hunger Switch */",
            "case 278u: /* Zero to Hero */",
            "case 279u: /* Commander */",
            "case 303u: /* Embody Aspect */",
            "case 783u: /* Aura Wheel */",
            "case 904u: /* Ivy Cudgel */",
            "case 400u: /* Canopy */",
            "case 412u: /* Nihil Core */",
            "case 413u: /* Endless Nightmare",
        ):
            self.assertIn(tok, mv_c)

        mg_c = (ROOT / "compat/boundless-b2/src/bb2_minigames.c").read_text()
        self.assertIn("GFL_FontCreate(ARCID_FONT, 0,", mg_c)
        self.assertIn("GFL_TextRendererDrawToBitmapEx(", mg_c)
        self.assertIn("ARCID_POKEICON", mg_c)
        self.assertIn("PML_ItemGetIconArcID()", mg_c)
        self.assertIn("AppMenuCommon_LoadBarScreen(", mg_c)
        self.assertIn("TOUCHBAR_SEQUENCE_RETURN", mg_c)
        self.assertIn("mg_gen5_headbar", mg_c)
        self.assertIn("mg_arcade_dome_btn", mg_c)
        self.assertIn("mg_led_number", mg_c)
        self.assertIn("vf_draw_clue_tile", mg_c)

        p0007 = (ROOT / "compat/boundless-b2/patches/0007-battle-engine-ai-and-battle-info.patch").read_text()
        self.assertIn("HandlerKnockOffPower", p0007)
        self.assertIn("bb2_sticky_web_clear(flow, side);", p0007)
        self.assertIn("bb2_aurora_veil_clear(flow, GetSideFromMonID(targetId));", p0007)
        self.assertIn("bb2_terrain_clear(flow);", p0007)

        mega_h = (ROOT / "compat/boundless-b2/src/bb2_mega.h").read_text()
        mega_c = (ROOT / "compat/boundless-b2/src/bb2_mega.c").read_text()
        bi_c = (ROOT / "compat/boundless-b2/src/bb2_battle_info.c").read_text()
        self.assertIn("BOOL bb2_mega_is_mon_mega(u8 monId);", mega_h)
        self.assertIn("BOOL bb2_mega_is_mon_mega(u8 monId)", mega_c)
        self.assertIn("draw_mega_dna_badge", bi_c)
        self.assertIn("bb2_mega_is_mon_mega(GetMonID(mon))", bi_c)

        # pokemon-unwritten PR #37: bottom-left Gen 5 hex twin Mega Evolve button + Rotation medallion
        for tok in (
            "sMegaPalOff",
            "sMegaPalOn",
            "bb2_mega_draw_wide_button",
            "bb2_mega_draw_rotation_medallion",
            "PaletteFade_LoadData(pf, cur, PALFADE_BUFFER_SUB_BG, 14 * 16, sizeof(cur))",
            "BmpWindow_CreateDynamic(6, 0, 18, 10, 6, 14, TRUE)",
            "BmpWindow_CreateDynamic(6, 18, 18, 4, 4, 14, TRUE)",
        ):
            self.assertIn(tok, mega_c)
        self.assertIn("bb2_mega_on_move_select_poll(BattleViewCore_IsScreenIdle(client->viewCore))", p0007)

    def test_no_forbidden_third_party_name_in_game_or_patch_files(self):
        needle = "cas" + "cade"
        roots = (
            ROOT / "compat",
            ROOT / "patches",
            ROOT / "nds",
            ROOT / "shared",
            ROOT / "tools" / "port",
            ROOT / "tools" / "nds",
            ROOT / "tools" / "release_cia.py",
        )
        binary_suffixes = {".png", ".xdelta", ".bps", ".bin", ".wav", ".pyc", ".o", ".a"}
        hits: list[str] = []
        for base in roots:
            paths = [base] if base.is_file() else sorted(base.rglob("*"))
            for p in paths:
                rel = p.relative_to(ROOT).as_posix()
                if rel.startswith("patches/local/") or "/__pycache__/" in rel:
                    continue
                if needle in rel.lower():
                    hits.append(f"path: {rel}")
                if not p.is_file() or p.suffix.lower() in binary_suffixes:
                    continue
                try:
                    text = p.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                if needle in text.lower():
                    hits.append(f"content: {rel}")
        self.assertEqual(hits, [], f"unexpected references in game/patch files: {hits}")

    def test_3ds_ai_custom_opcodes_63_and_104(self) -> None:
        """Op 63 and op 104 must consume their u32 VM operand, and 3DS AI parity fixes stay intact."""
        ai_c = (ROOT / "compat/boundless-b2/src/bb2_battle_ai.c").read_text()
        self.assertNotIn("819", ai_c, "3DS AI must check Heavy-Duty Boots (814), not Electric Seed (819)")
        self.assertIn("if (moveId == MOVE_DREAM_EATER) return CheckCondition(def, CONDITION_SLEEP) ? 0x1000u : 0u;", ai_c)
        self.assertIn("bai_balloon_blocks(moveParam.type, moveId,", ai_c)
        self.assertIn("bai_multihit_scale_vs_disguise(", ai_c)
        self.assertIn("bb2_client_is_unselectable_move(", ai_c)
        op63_start = ai_c.index("BOOL bb2_ai_op63_move_param_or_flag(")
        op63_src = ai_c[op63_start:ai_c.index("\n}", op63_start) + 2]
        op104_start = ai_c.index("BOOL bb2_ai_op104_grounded_terrain(")
        op104_src = ai_c[op104_start:ai_c.index("\n}", op104_start) + 2]
        harness = f'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int32_t s32;
typedef int BOOL;
#define TRUE 1
#define FALSE 0
typedef enum {{
    BB2_TERRAIN_NONE = 0,
    BB2_TERRAIN_ELECTRIC = 1,
    BB2_TERRAIN_GRASSY = 2,
    BB2_TERRAIN_MISTY = 3,
    BB2_TERRAIN_PSYCHIC = 4,
}} Bb2TerrainKind;
typedef struct {{ const u8 *pc; }} VM;
typedef struct {{ int grounded; }} BattleMon;
typedef struct {{ int dummy; }} BattleServerFlow;
typedef struct {{
    u16 moveId;
    s32 result;
    BattleServerFlow *serverFlow;
    BattleMon *attacker;
    BattleMon *defender;
    BOOL commandReturn;
}} TrainerAIContext;

static Bb2TerrainKind cur_terrain = BB2_TERRAIN_NONE;
static u32 VM_Read32(VM *vm) {{
    u32 v;
    memcpy(&v, vm->pc, 4);
    vm->pc += 4;
    return v;
}}
static s32 PML_MoveGetParam(u16 move, u32 param) {{
    if (move == 116u && param == 27u) return 7;
    if (move == 98u && param == 6u) return 1;
    return -1;
}}
static BOOL getMoveFlag(u16 move, u32 flag) {{
    return (move == 304u && flag == 8u) ? TRUE : FALSE;
}}
static Bb2TerrainKind bb2_terrain_get(void) {{ return cur_terrain; }}
static unsigned active_item(BattleServerFlow *sf, BattleMon *mon) {{ (void)sf; (void)mon; return 0u; }}
static int grounded_mon(BattleMon *mon, unsigned item) {{ (void)item; return mon->grounded; }}

{op63_src}
{op104_src}

int main(void) {{
    u32 args[4] = {{ 27u, 108u, 1u, 0u }};
    VM vm = {{ (const u8 *)args }};
    BattleServerFlow sf = {{ 0 }};
    BattleMon atk = {{ 1 }}, def = {{ 0 }};
    TrainerAIContext ai = {{ 116u, -1, &sf, &atk, &def, TRUE }};

    /* op 63 with param < 100 reads PML_MoveGetParam and advances pc by 4 bytes. */
    assert(bb2_ai_op63_move_param_or_flag(&vm, &ai) == TRUE);
    assert(vm.pc == (const u8 *)&args[1]);
    assert(ai.result == 7);

    /* op 63 with param >= 100 reads getMoveFlag(move, param - 100) and advances pc by 4 bytes. */
    ai.moveId = 304u;
    assert(bb2_ai_op63_move_param_or_flag(&vm, &ai) == TRUE);
    assert(vm.pc == (const u8 *)&args[2]);
    assert(ai.result == 1);

    /* op 104 returns terrain when queried battler is grounded, 0 when airborne, advancing pc by 4 bytes. */
    cur_terrain = BB2_TERRAIN_PSYCHIC;
    assert(bb2_ai_op104_grounded_terrain(&vm, &ai) == TRUE);
    assert(vm.pc == (const u8 *)&args[3]);
    assert(ai.result == BB2_TERRAIN_PSYCHIC);

    assert(bb2_ai_op104_grounded_terrain(&vm, &ai) == TRUE);
    assert(vm.pc == (const u8 *)&args[4]);
    assert(ai.result == BB2_TERRAIN_NONE);
    return 0;
}}
'''
        with tempfile.TemporaryDirectory() as d:
            bin_path = Path(d) / "op63_op104"
            subprocess.run(
                ["clang", "-std=c11", "-Wall", "-Wextra", "-Werror", "-x", "c", "-", "-o", str(bin_path)],
                input=harness, text=True, check=True,
            )
            subprocess.run([str(bin_path)], check=True)

    def test_zero_filled_al8_falls_back_to_base_al4_tm_table(self):
        """Vol. I reserves a zero-filled AL[8] slot and keeps Base v1.1.0 TM96-TM194 + HM07 (100 entries)
        with zero Definitive move/TM edits; Vol. II populates AL[8] with 105 entries (TM96-TM199 + HM07)."""
        import subprocess
        import tempfile

        nds_dex = (ROOT / "nds/overlays/pokedex_strategy.c").read_text()
        self.assertIn("#define AL4_EXT_TM_TBL                ((const ExtTmEntry*)0x0221417Au)", nds_dex)
        self.assertIn("ext = AL4_EXT_TM_TBL;", nds_dex)

        fixture = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "bb2_ext_save.h"

static uint8_t sAl4Tbl[100 * 8];
static uint8_t sAl8Tbl[105 * 8];

static void write_u16(uint8_t *p, uint16_t v) {
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)(v >> 8);
}

static void fill_table(uint8_t *buf, uint32_t count) {
    memset(buf, 0, count * 8u);
    for (uint32_t i = 0; i < count; i++) {
        uint16_t item = (uint16_t)(1024u + i);
        uint16_t move = (i == 0u) ? 581u : (uint16_t)(600u + i);
        uint16_t num  = (i == count - 1u) ? 0u : (uint16_t)(96u + i);
        uint16_t tml  = (i == count - 1u) ? 254u : (uint16_t)(101u + i);
        write_u16(buf + i * 8u + 0u, item);
        write_u16(buf + i * 8u + 2u, move);
        write_u16(buf + i * 8u + 4u, num);
        write_u16(buf + i * 8u + 6u, tml);
    }
}

const uint8_t *bb2_al4_ptr(uint32_t addr, size_t len) {
    const uint32_t base = 0x0221417Au;
    if (addr < base || (addr - base) + len > sizeof(sAl4Tbl)) return NULL;
    return sAl4Tbl + (addr - base);
}

uint32_t bb2_al8_base(void) { return 0x02241AC0u; }

const uint8_t *bb2_al8_ptr(uint32_t addr, size_t len) {
    const uint32_t base = 0x02241AC0u + 0x0EA0u;
    if (addr < base || (addr - base) + len > sizeof(sAl8Tbl)) return NULL;
    return sAl8Tbl + (addr - base);
}

int main(void) {
    uint32_t cnt = 0;
    fill_table(sAl4Tbl, 100u);
    memset(sAl8Tbl, 0, sizeof(sAl8Tbl));

    /* Vol. I: zero-filled AL[8] falls back cleanly to Base AL[4] (100 entries, TM96..194 + HM07) */
    const uint8_t *t1 = bb2_extra_tmhm_table(&cnt);
    assert(t1 == sAl4Tbl && cnt == 100u);
    assert(bb2_extra_tmhm_find_index(1024u) == 0);
    assert(bb2_extra_tmhm_move_id(1024u) == 581u);
    assert(bb2_extra_tmhm_find_index(1124u) == -1);
    assert(bb2_extra_tmhm_move_id(1124u) == 0u);

    /* Vol. II: populated AL[8] exposes all 105 entries (TM96..199 + HM07) */
    fill_table(sAl8Tbl, 105u);
    const uint8_t *t2 = bb2_extra_tmhm_table(&cnt);
    assert(t2 == sAl8Tbl && cnt == 105u);
    assert(bb2_extra_tmhm_find_index(1124u) == 100);
    assert(bb2_extra_tmhm_move_id(1124u) == 700u);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "fixture_al8.c"
            exe = root / "fixture_al8"
            src.write_text(fixture)
            subprocess.run(
                [
                    "cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                    "-DBB2_HOST_TEST",
                    "-I" + str(ROOT / "compat/boundless-b2/src"),
                    "-I" + str(ROOT / "shared"),
                    str(ROOT / "compat/boundless-b2/src/bb2_ext_save.c"),
                    str(ROOT / "compat/boundless-b2/src/bb2_sha256.c"),
                    str(src), "-o", str(exe),
                ],
                check=True,
            )
            subprocess.run([str(exe)], check=True)

    def test_transitions_v32_native_parity_logic(self):
        fixture = r'''
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include "bb2_transitions.h"
#include "transitions.h"

int main(void) {
    unsigned int eff = 0x20u;
    uint16_t bgm = 0x0500u;
    uint16_t models[2], anim1[4], anim2[4], kl;
    uint16_t se = 0u;
    bool apply = false;
    int bright = 0;

    /* 1. Hoenn Trio: Kyogre (382) -> slot 1, model 310, anim 311/312, keyList 0x24, vanilla SE, NO 3/4 cadence */
    bb2_transition_on_decide_wild_begin(382, 0);
    bb2_transition_on_decide_wild_end(&eff, &bgm, true);
    assert(eff == 0x21u && bgm == 0x0500u);
    assert(bb2_transition_override_cutin_id(10u) == BB2_TR_CUTIN_DRAGON);
    assert(!bb2_transition_use_live_field());
    assert(!bb2_transition_is_regi());
    assert(bb2_transition_is_active());
    assert(bb2_transition_widescreen_mode(BB2_TR_CUTIN_DRAGON) == BB2_TR_WIDE_NATIVE_1TO1);
    assert(bb2_transition_widescreen_mode(14u) == BB2_TR_WIDE_NONE);
    assert(bb2_tr_wide_ortho_half_w(0) == 0x40000);
    assert(bb2_tr_wide_ortho_half_w(32) == 0x50000);
    assert(bb2_tr_wide_cover_scale_x(0) == 0x1000);
    assert(bb2_tr_wide_cover_scale_x(32) == 0x1400);
    models[0] = 163u; models[1] = 0xFFFFu;
    anim1[0] = 164u; anim1[1] = 165u; anim1[2] = 0xFFFFu; anim1[3] = 0xFFFFu;
    anim2[0] = 0xFFFFu; anim2[1] = 0xFFFFu; anim2[2] = 0xFFFFu; anim2[3] = 0xFFFFu;
    kl = 19u;
    bb2_transition_patch_scene_file(models, anim1, anim2, &kl);
    assert(models[0] == 310u && anim1[0] == 311u && anim1[1] == 312u && kl == 0x24u);
    {
        uint8_t fake_mdl[0x240];
        memset(fake_mdl, 0, sizeof(fake_mdl));
        fake_mdl[0] = 0x64u; fake_mdl[1] = 0x19u;
        fake_mdl[0x233] = 1u;
        bb2_transition_pre_draw_actor(fake_mdl, 0u);
        assert(fake_mdl[0x232] == 0u && fake_mdl[0x230] == 0x00u);
        bb2_transition_pre_draw_actor(fake_mdl, 5u);
        assert(fake_mdl[0x232] == 10u && fake_mdl[0x230] == 0xC0u);
        bb2_transition_pre_draw_actor(fake_mdl, 20u);
        assert(fake_mdl[0x232] == 31u && fake_mdl[0x230] == 0xC0u);
    }
    /* V32.3: Kyogre runs at 1x; ONLY Rayquaza (slot 3) runs at 3/4 cadence */
    assert(!bb2_transition_should_skip_update_frame());
    assert(!bb2_transition_update_sound(9u, &se)); /* active_slot < 4 -> vanilla UpdateSound */
    assert(bb2_transition_update_fade(50u, 0x24u, false, &apply, &bright) && !apply);

    bb2_transition_on_decide_wild_begin(384, 0); /* Rayquaza -> slot 3 */
    assert(!bb2_transition_should_skip_update_frame());
    assert(!bb2_transition_should_skip_update_frame());
    assert(!bb2_transition_should_skip_update_frame());
    assert(bb2_transition_should_skip_update_frame());
    bb2_transition_reset();
    assert(!bb2_transition_is_active());
    assert(!bb2_transition_should_skip_update_frame());

    /* 2. Palkia (484) -> slot 5, reworked COVER_X, 112-frame white fade, SE profile 5 (frames 10 & 38) */
    bb2_transition_on_decide_wild_begin(484, 0);
    models[0] = 163u; kl = 19u;
    bb2_transition_patch_scene_file(models, anim1, anim2, &kl);
    assert(models[0] == 326u && kl == 0x25u);
    assert(bb2_transition_widescreen_mode(BB2_TR_CUTIN_DRAGON) == BB2_TR_WIDE_COVER_X);
    assert(bb2_transition_update_sound(10u, &se) && se == BB2_TR_SE_V32_A);
    assert(bb2_transition_update_sound(38u, &se) && se == BB2_TR_SE_V32_B);
    assert(bb2_transition_update_sound(20u, &se) && se == 0u);
    assert(bb2_transition_update_fade(111u, 0x25u, false, &apply, &bright) && apply && bright == 0);
    assert(bb2_transition_update_fade(114u, 0x25u, false, &apply, &bright) && apply && bright == 4);

    /* 3. Regieleki (BB2 internal 1070) -> slot 13, live field, Regi black open/close + 7 beeps (9..57 step 8) */
    eff = 0x20u; bgm = 0x0510u;
    bb2_transition_on_decide_wild_begin(1070, 0);
    bb2_transition_on_decide_wild_end(&eff, &bgm, true);
    assert(eff == 0x21u && bb2_transition_use_live_field() && bb2_transition_is_regi());
    assert(bb2_transition_widescreen_mode(BB2_TR_CUTIN_DRAGON) == BB2_TR_WIDE_REGI_BLACK);
    models[0] = 163u; kl = 19u;
    bb2_transition_patch_scene_file(models, anim1, anim2, &kl);
    assert(models[0] == 310u + 12u * 4u && anim1[0] == 359u && anim1[1] == 360u && kl == 0x26u);
    assert(bb2_transition_update_sound(9u, &se) && se == 0x056Bu);
    assert(bb2_transition_update_sound(10u, &se) && se == 0u);
    assert(bb2_transition_update_sound(57u, &se) && se == 0x056Bu);
    assert(bb2_transition_update_sound(65u, &se) && se == 0u);
    assert(bb2_transition_update_fade(0u, 0x26u, false, &apply, &bright) && apply && bright == -16);
    assert(bb2_transition_update_fade(8u, 0x26u, false, &apply, &bright) && apply && bright == 0);
    assert(bb2_transition_update_fade(86u, 0x26u, false, &apply, &bright) && apply && bright == -8);
    assert(bb2_transition_update_fade(95u, 0x26u, true, &apply, &bright) && apply && bright == -16);

    /* 4. Heatran (485) -> slot 27, cut-in 34, clears models[1]/anim1[2..3]/anim2[0..3], black fade @ 112 */
    bb2_transition_on_decide_wild_begin(485, 0);
    assert(bb2_transition_override_cutin_id(38u) == BB2_TR_CUTIN_HEATRAN);
    assert(bb2_transition_widescreen_mode(BB2_TR_CUTIN_HEATRAN) == BB2_TR_WIDE_COVER_X);
    models[0] = 77u; models[1] = 88u;
    anim1[2] = 11u; anim1[3] = 12u;
    anim2[0] = 1u; anim2[1] = 2u; anim2[2] = 3u; anim2[3] = 4u;
    kl = 19u;
    bb2_transition_patch_scene_file(models, anim1, anim2, &kl);
    assert(models[0] == 414u && models[1] == 0xFFFFu);
    assert(anim1[0] == 415u && anim1[1] == 416u && anim1[2] == 0xFFFFu && anim1[3] == 0xFFFFu);
    assert(anim2[0] == 0xFFFFu && anim2[1] == 0xFFFFu && anim2[2] == 0xFFFFu && anim2[3] == 0xFFFFu);
    assert(kl == 0x26u);
    assert(bb2_transition_update_fade(114u, 0x26u, false, &apply, &bright) && apply && bright == -6);

    /* 5. New V32.3 encounters: Xerneas (1000) -> slot 36, active=6 (fade @ 50), black; Zacian (1003) -> SE profile 1; Pecharunt (1085) -> slot 81 */
    bb2_transition_on_decide_wild_begin(1000, 0);
    models[0] = 163u; kl = 19u;
    bb2_transition_patch_scene_file(models, anim1, anim2, &kl);
    assert(models[0] == 450u && kl == 0x26u);
    assert(bb2_transition_widescreen_mode(BB2_TR_CUTIN_DRAGON) == BB2_TR_WIDE_COVER_X);
    assert(bb2_transition_update_fade(52u, 0x26u, false, &apply, &bright) && apply && bright == -6);

    bb2_transition_on_decide_wild_begin(1003, 0); /* Zacian: slot 64, SE profile 1 (3, 39) */
    models[0] = 163u; kl = 19u;
    bb2_transition_patch_scene_file(models, anim1, anim2, &kl);
    assert(models[0] == 562u && kl == 0x25u);
    assert(bb2_transition_update_sound(3u, &se) && se == BB2_TR_SE_V32_A);
    assert(bb2_transition_update_sound(39u, &se) && se == BB2_TR_SE_V32_B);

    bb2_transition_on_decide_wild_begin(1006, 0); /* Koraidon: slot 74, SE profile 4 (0, 41) */
    models[0] = 163u; kl = 19u;
    bb2_transition_patch_scene_file(models, anim1, anim2, &kl);
    assert(models[0] == 602u && kl == 0x25u);
    assert(bb2_transition_update_sound(0u, &se) && se == 0u);
    assert(bb2_transition_update_sound(41u, &se) && se == BB2_TR_SE_V32_B);

    bb2_transition_on_decide_wild_begin(1085, 0); /* Pecharunt: slot 81, a/1/1/6[630..633] */
    models[0] = 163u; kl = 19u;
    bb2_transition_patch_scene_file(models, anim1, anim2, &kl);
    assert(models[0] == 630u && anim1[0] == 631u && anim1[1] == 632u && kl == 0x25u);
    assert(BB2_TR_A116_BW1_FLY == 634u);

    /* 6. Ho-Oh (250) -> slot 7 -> NATIVE_1TO1; Giratina (487) -> slot 6 -> COVER_X */
    bb2_transition_on_decide_wild_begin(250, 0);
    assert(bb2_transition_widescreen_mode(BB2_TR_CUTIN_DRAGON) == BB2_TR_WIDE_NATIVE_1TO1);
    bb2_transition_on_decide_wild_begin(487, 0);
    assert(bb2_transition_widescreen_mode(BB2_TR_CUTIN_DRAGON) == BB2_TR_WIDE_COVER_X);

    /* 7. Kanto (form==0 only): Mewtwo (150) -> effect 0x22, model 433, NATIVE_1TO1; Galarian Zapdos (form==1) ignored */
    eff = 0x20u; bgm = 0x0468u;
    bb2_transition_on_decide_wild_begin(150, 0);
    bb2_transition_on_decide_wild_end(&eff, &bgm, false);
    assert(eff == 0x22u && bgm == 0x0469u);
    assert(bb2_transition_override_cutin_id(10u) == BB2_TR_CUTIN_FORCES);
    assert(bb2_transition_widescreen_mode(BB2_TR_CUTIN_FORCES) == BB2_TR_WIDE_NATIVE_1TO1);
    assert(bb2_transition_widescreen_mode(BB2_TR_CUTIN_DRAGON) == BB2_TR_WIDE_NONE);
    models[0] = 153u; anim1[0] = 154u; anim1[1] = 0xFFFFu; kl = 17u;
    bb2_transition_patch_scene_file(models, anim1, anim2, &kl);
    assert(models[0] == 433u && anim1[0] == 154u && kl == 17u);
    assert(!bb2_transition_update_sound(2u, &se));
    assert(!bb2_transition_update_fade(2u, 17u, false, &apply, &bright));

    eff = 0x20u; bgm = 0x0520u;
    bb2_transition_on_decide_wild_begin(145, 1); /* Galarian Zapdos */
    bb2_transition_on_decide_wild_end(&eff, &bgm, true);
    assert(eff == 0x20u && !bb2_transition_should_skip_update_frame());
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "fixture_tr32.c"
            exe = root / "fixture_tr32"
            src.write_text(fixture)
            subprocess.run(
                [
                    "cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                    "-I" + str(ROOT / "compat/boundless-b2/src"),
                    "-I" + str(ROOT / "shared"),
                    str(ROOT / "compat/boundless-b2/src/bb2_transitions.c"),
                    str(src), "-o", str(exe),
                ],
                check=True,
            )
            subprocess.run([str(exe)], check=True)

    def test_trainer_rematch_shared_rules(self):
        """Shared trainer_rematch.h enables talk-to-rematch for beaten generic field trainers
        while keeping story/custom scripts, healers, and prize-item givers untouched."""
        import subprocess
        import tempfile

        fixture = r'''
#include <assert.h>
#include <stdint.h>
#include "trainer_rematch.h"

int main(void) {
    assert(bb2_trainer_rematch_eligible(3042u, 42u, 0u, 0u) == 1);
    assert(bb2_trainer_rematch_eligible(5042u, 42u, 0u, 0u) == 1);
    assert(bb2_trainer_rematch_eligible(3042u, 42u, 1u, 0u) == 0); /* Doctor/Nurse healer */
    assert(bb2_trainer_rematch_eligible(3042u, 42u, 0u, 17u) == 0); /* Prize item giver */
    assert(bb2_trainer_rematch_eligible(3042u, 99u, 0u, 0u) == 0); /* Mismatched trainerId */
    assert(bb2_trainer_rematch_eligible(100u, 42u, 0u, 0u) == 0);  /* Story / custom script */
    assert(bb2_trainer_rematch_eligible(3000u, 0u, 0u, 0u) == 0);  /* trainerId 0 */
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "fixture_rematch.c"
            exe = root / "fixture_rematch"
            src.write_text(fixture)
            subprocess.run(
                [
                    "cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                    "-I" + str(ROOT / "shared"),
                    str(src), "-o", str(exe),
                ],
                check=True,
            )
            subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    unittest.main()
