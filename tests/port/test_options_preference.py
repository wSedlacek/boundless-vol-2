from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch


class OptionsPreferenceTests(unittest.TestCase):
    def test_native_binary_settings_roundtrip_crc_and_migration(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in ('port/nitro/src/port_options.c', 'port/nitro/include/nitro_port_options.h'):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / '3ds_port' / Path(relative).relative_to('port')).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'--- a/{relative}\n' in patch.read_text():
                        apply_patch(root, patch, include=relative)
            target = root / 'port/nitro/src/port_options.c'
            binary = root / 'options-test'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                            '-I' + str(root / 'port/nitro/include'), str(target),
                            str(ROOT / 'tests/port/options_preference_fixture.c'), '-o', str(binary)], check=True)

            settings = root / 'settings.bin'
            subprocess.run([str(binary), 'roundtrip', str(settings)], check=True)
            raw = settings.read_bytes()
            self.assertEqual(raw[:4], b'PBWS')
            subprocess.run([str(binary), 'verify', str(settings)], check=True)

            # Flip a payload byte -> CRC mismatch must fall back safely to defaults.
            corrupt = root / 'corrupt.bin'
            bad = bytearray(raw)
            bad[-1] ^= 0x55
            corrupt.write_bytes(bytes(bad))
            subprocess.run([str(binary), 'corrupt', str(corrupt)], check=True)

            # One-time migration from legacy options.txt -> settings.bin (deletes txt).
            migrated = root / 'migrated.bin'
            legacy = root / 'migrated.bin.legacy.txt'
            legacy.write_text('sprite_style 1\nfps_counter 1\nui_theme 1\nwfc_dns 1.2.3.4\nspeed 4\nfps60 0\n')
            subprocess.run([str(binary), 'migrate', str(migrated)], check=True)
            self.assertFalse(legacy.exists())
            self.assertTrue(migrated.is_file())
            self.assertEqual(migrated.read_bytes()[:4], b'PBWS')

            # Read-only text overlay (debug replays) must not modify the text file.
            overlay = root / 'replay_options.txt'
            overlay_text = 'smooth3d 0\nfps_counter 1\n'
            overlay.write_text(overlay_text)
            subprocess.run([str(binary), 'overlay', str(overlay)], check=True)
            self.assertEqual(overlay.read_text(), overlay_text)

    def test_sprite_style_option_and_in_game_menu_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in ('port/nitro/src/port_options.c', 'port/nitro/include/nitro_port_options.h'):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / '3ds_port' / Path(relative).relative_to('port')).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'--- a/{relative}\n' in patch.read_text():
                        apply_patch(root, patch, include=relative)
            fixture = root / 'sprite_style_fixture.c'
            fixture.write_text(
                '#include <assert.h>\n'
                '#include "nitro_port_options.h"\n'
                'void NitroPort_Log(const char *format, ...) { (void)format; }\n'
                'static int g_last_id = -1, g_last_val = -1, g_calls = 0;\n'
                'static void listener(int id, int val) { g_last_id = id; g_last_val = val; g_calls++; }\n'
                'int main(int argc, char **argv) {\n'
                '    assert(argc == 2);\n'
                '    assert(NitroPort_OptionValues(NITRO_OPT_SPRITE_STYLE) == 2);\n'
                '    assert(NitroPort_Option(NITRO_OPT_SPRITE_STYLE) == 0);\n'
                '    NitroPort_OptionsSetListener(listener);\n'
                '    NitroPort_OptionsLoad(argv[1]);\n'
                '    NitroPort_OptionSet(NITRO_OPT_SPRITE_STYLE, 5);\n'
                '    assert(NitroPort_Option(NITRO_OPT_SPRITE_STYLE) == 1);\n'
                '    assert(g_last_id == NITRO_OPT_SPRITE_STYLE && g_last_val == 1 && g_calls == 1);\n'
                '    assert(NitroPort_OptionsSave());\n'
                '    NitroPort_OptionSet(NITRO_OPT_SPRITE_STYLE, -3);\n'
                '    assert(NitroPort_Option(NITRO_OPT_SPRITE_STYLE) == 0);\n'
                '    assert(g_last_id == NITRO_OPT_SPRITE_STYLE && g_last_val == 0 && g_calls == 2);\n'
                '    return 0;\n'
                '}\n'
            )
            binary = root / 'sprite-style-test'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                            '-I' + str(root / 'port/nitro/include'),
                            str(root / 'port/nitro/src/port_options.c'),
                            str(fixture), '-o', str(binary)], check=True)
            settings = root / 'settings.bin'
            subprocess.run([str(binary), str(settings)], check=True)
            self.assertEqual(settings.read_bytes()[:4], b'PBWS')

        menu_patch = (ROOT / 'patches/pokebw2/0003-wide-layout-header-and-options-menu.patch').read_text()
        for label in ('"SPRITES"', '"SMOOTH"', '"CRISP"', '"FPS COUNTER"', '"UI THEME"', '"COLOR THEME"'):
            self.assertIn(label, menu_patch)
        for removed in ('"SPEED UP"', '"60 FPS"', '"QUICK MENU"', '"QUICK SAVE"'):
            self.assertNotIn(removed, menu_patch)
        self.assertIn('NitroPort_OptionsSave()', menu_patch)
        self.assertNotIn('FUZZY', menu_patch.upper())
        self.assertNotIn('FOLLOWER', menu_patch.upper())

        apps_patch = (ROOT / 'patches/pokebw2/0010-wide-trainer-card-map-and-offline-apps.patch').read_text()
        self.assertIn('+++ b/src/app/report/report_event.c\n', apps_patch)
        self.assertIn('REPORT_STATE_QUICK_SAVING', apps_patch)
        self.assertIn('REPORT_STATE_QUICK_PRINT', apps_patch)
        self.assertNotIn('NITRO_OPT_CHEAT_QUICK_SAVE', apps_patch)
        self.assertNotIn('NitroPort_Option(', apps_patch)

    def test_ui_theme_option_defaults_persistence_and_patch_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in ('port/nitro/src/port_options.c', 'port/nitro/include/nitro_port_options.h'):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / '3ds_port' / Path(relative).relative_to('port')).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'--- a/{relative}\n' in patch.read_text():
                        apply_patch(root, patch, include=relative)
            fixture = root / 'ui_theme_fixture.c'
            fixture.write_text(
                '#include <assert.h>\n'
                '#include <stdlib.h>\n'
                '#include "nitro_port_options.h"\n'
                'void NitroPort_Log(const char *format, ...) { (void)format; }\n'
                'int main(int argc, char **argv) {\n'
                '    int expected_default = atoi(argv[2]);\n'
                '    int toggled = expected_default ? 0 : 1;\n'
                '    assert(argc == 3);\n'
                '    assert(NitroPort_OptionValues(NITRO_OPT_UI_THEME) == 2);\n'
                '    assert(NitroPort_Option(NITRO_OPT_UI_THEME) == expected_default);\n'
                '    assert(NitroPort_UiThemeIsWhite2() == expected_default);\n'
                '    NitroPort_OptionsLoad(argv[1]);\n'
                '    assert(NitroPort_Option(NITRO_OPT_UI_THEME) == expected_default);\n'
                '    NitroPort_OptionSet(NITRO_OPT_UI_THEME, toggled);\n'
                '    assert(NitroPort_Option(NITRO_OPT_UI_THEME) == toggled);\n'
                '    assert(NitroPort_UiThemeIsWhite2() == toggled);\n'
                '    assert(NitroPort_OptionsSave());\n'
                '    /* Clamping bounds */\n'
                '    NitroPort_OptionSet(NITRO_OPT_UI_THEME, 9);\n'
                '    assert(NitroPort_Option(NITRO_OPT_UI_THEME) == 1);\n'
                '    NitroPort_OptionSet(NITRO_OPT_UI_THEME, -4);\n'
                '    assert(NitroPort_Option(NITRO_OPT_UI_THEME) == 0);\n'
                '    return 0;\n'
                '}\n'
            )
            for macro, expected_def in (('-DBLACK2', 0), ('-DWHITE2', 1)):
                binary = root / f'ui-theme-test-{expected_def}'
                subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', macro,
                                '-I' + str(root / 'port/nitro/include'),
                                str(root / 'port/nitro/src/port_options.c'),
                                str(fixture), '-o', str(binary)], check=True)
                settings = root / f'settings-{expected_def}.bin'
                subprocess.run([str(binary), str(settings), str(expected_def)], check=True)
                self.assertEqual(settings.read_bytes()[:4], b'PBWS')

        menu_patch = (ROOT / 'patches/pokebw2/0003-wide-layout-header-and-options-menu.patch').read_text()
        for token in ('OPTION_3DS_UI_THEME', '"UI THEME"', '"BLACK 2"', '"WHITE 2"', 'NITRO_OPT_UI_THEME'):
            self.assertIn(token, menu_patch)
        self.assertIn('patches/pokebw2/0013-ui-themes-b2w2-and-accent.patch', PATCHES)
        theme_patch = (ROOT / 'patches/pokebw2/0013-ui-themes-b2w2-and-accent.patch').read_text()
        for rel in (
            'src/field/menu/menu.c',
            'src/field/menu/menu_place_name.c',
            'src/field/menu/menu_place_name_letter.c',
            'src/battle/view/view_input.c',
            'src/battle/view/view_gauge.c',
            'src/battle/select/select_bag_main.c',
            'src/battle/select/select_party_list_main.c',
            'src/battle/select/select_vs_multi_list.c',
            'src/app/pokemon_status/pokemon_status_system.c',
            'src/app/report/report.c',
            'src/demo/title/title_start_menu.c',
            'src/app/trainer_card/trainer_card.c',
        ):
            self.assertIn(f'+++ b/{rel}\n', theme_patch)
        self.assertIn('!work->data->isOtherCard', theme_patch)
        self.assertNotIn('src/system/game/game_version.c', theme_patch)
        self.assertNotIn('src/system/player/player_my_status.c', theme_patch)

    def test_accent_theme_option_recoloring_and_patch_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in ('port/nitro/src/port_options.c', 'port/nitro/include/nitro_port_options.h'):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / '3ds_port' / Path(relative).relative_to('port')).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'--- a/{relative}\n' in patch.read_text():
                        apply_patch(root, patch, include=relative)
            fixture = root / 'accent_theme_fixture.c'
            fixture.write_text(
                '#include <assert.h>\n'
                '#include <string.h>\n'
                '#include "nitro_port_options.h"\n'
                'void NitroPort_Log(const char *format, ...) { (void)format; }\n'
                'static unsigned short rgb555(int r, int g, int b) {\n'
                '    return (unsigned short)(r | (g << 5) | (b << 10));\n'
                '}\n'
                'int main(int argc, char **argv) {\n'
                '    unsigned short blue = rgb555(6, 18, 30);\n'
                '    unsigned short pink = rgb555(30, 8, 20);\n'
                '    unsigned short gray = rgb555(16, 16, 16);\n'
                '    unsigned short yellow = rgb555(30, 28, 4);\n'
                '    unsigned short c;\n'
                '    assert(argc == 2);\n'
                '    assert(NitroPort_OptionValues(NITRO_OPT_ACCENT_THEME) == NITRO_ACCENT_COUNT);\n'
                '    assert(NitroPort_AccentTheme() == NITRO_ACCENT_DEFAULT);\n'
                '    /* Default resolves to trainer gender: boy=Blue, girl=Pink */\n'
                '    assert(NitroPort_AccentThemeResolved(0) == NITRO_ACCENT_BLUE);\n'
                '    assert(NitroPort_AccentThemeResolved(1) == NITRO_ACCENT_PINK);\n'
                '    assert(NitroPort_AccentThemeBaseGender(0) == 0);\n'
                '    assert(NitroPort_AccentThemeBaseGender(1) == 1);\n'
                '    /* Native no-op paths are bit-exact */\n'
                '    assert(NitroPort_AccentRecolorBgr555(blue, NITRO_ACCENT_BASE_BLUE, NITRO_ACCENT_BLUE) == blue);\n'
                '    assert(NitroPort_AccentRecolorBgr555(pink, NITRO_ACCENT_BASE_PINK, NITRO_ACCENT_PINK) == pink);\n'
                '    /* Neutral grays and off-hue accents (yellow) stay untouched */\n'
                '    assert(NitroPort_AccentRecolorBgr555(gray, NITRO_ACCENT_BASE_BLUE, NITRO_ACCENT_GREEN) == gray);\n'
                '    assert(NitroPort_AccentRecolorBgr555(yellow, NITRO_ACCENT_BASE_BLUE, NITRO_ACCENT_GREEN) == yellow);\n'
                '    assert(NitroPort_AccentRecolorBgr555(yellow, NITRO_ACCENT_BASE_PINK, NITRO_ACCENT_BLUE) == yellow);\n'
                '    /* Blue -> Green shifts dominant channel to G */\n'
                '    c = NitroPort_AccentRecolorBgr555(blue, NITRO_ACCENT_BASE_BLUE, NITRO_ACCENT_GREEN);\n'
                '    assert(((c >> 5) & 31) > (c & 31) && ((c >> 5) & 31) > ((c >> 10) & 31));\n'
                '    /* Blue -> Red shifts dominant channel to R */\n'
                '    c = NitroPort_AccentRecolorBgr555(blue, NITRO_ACCENT_BASE_BLUE, NITRO_ACCENT_RED);\n'
                '    assert((c & 31) > ((c >> 5) & 31) && (c & 31) > ((c >> 10) & 31));\n'
                '    /* Blue -> Black desaturates and darkens highlights cleanly */\n'
                '    c = NitroPort_AccentRecolorBgr555(blue, NITRO_ACCENT_BASE_BLUE, NITRO_ACCENT_BLACK);\n'
                '    { int r = c & 31, g = (c >> 5) & 31, b = (c >> 10) & 31;\n'
                '      int mx = r > g ? (r > b ? r : b) : (g > b ? g : b);\n'
                '      int mn = r < g ? (r < b ? r : b) : (g < b ? g : b);\n'
                '      assert(mx - mn <= 3); assert(mx <= 16); }\n'
                '    c = NitroPort_AccentRecolorBgr555(rgb555(31, 25, 26), NITRO_ACCENT_BASE_PINK, NITRO_ACCENT_BLACK);\n'
                '    assert((c & 31) <= 15 && ((c >> 5) & 31) <= 15);\n'
                '    /* Girl Pink -> Blue shifts dominant channel to B */\n'
                '    c = NitroPort_AccentRecolorBgr555(pink, NITRO_ACCENT_BASE_PINK, NITRO_ACCENT_BLUE);\n'
                '    assert(((c >> 10) & 31) > (c & 31));\n'
                '    /* Persistence and clamping */\n'
                '    NitroPort_OptionsLoad(argv[1]);\n'
                '    NitroPort_OptionSet(NITRO_OPT_ACCENT_THEME, NITRO_ACCENT_PURPLE);\n'
                '    assert(NitroPort_AccentThemeResolved(0) == NITRO_ACCENT_PURPLE);\n'
                '    assert(NitroPort_AccentThemeResolved(1) == NITRO_ACCENT_PURPLE);\n'
                '    assert(NitroPort_AccentThemeBaseGender(1) == 0);\n'
                '    assert(NitroPort_OptionsSave());\n'
                '    assert(strcmp(NitroPort_AccentThemeName(NITRO_ACCENT_PURPLE), "PURPLE") == 0);\n'
                '    assert(strcmp(NitroPort_AccentThemeName(NITRO_ACCENT_BLACK), "BLACK") == 0);\n'
                '    NitroPort_OptionSet(NITRO_OPT_ACCENT_THEME, 99);\n'
                '    assert(NitroPort_AccentTheme() == NITRO_ACCENT_BLACK);\n'
                '    NitroPort_OptionSet(NITRO_OPT_ACCENT_THEME, -5);\n'
                '    assert(NitroPort_AccentTheme() == NITRO_ACCENT_DEFAULT);\n'
                '    return 0;\n'
                '}\n'
            )
            binary = root / 'accent-theme-test'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                            '-I' + str(root / 'port/nitro/include'),
                            str(root / 'port/nitro/src/port_options.c'),
                            str(fixture), '-o', str(binary)], check=True)
            settings = root / 'settings.bin'
            subprocess.run([str(binary), str(settings)], check=True)
            self.assertEqual(settings.read_bytes()[:4], b'PBWS')

        menu_patch = (ROOT / 'patches/pokebw2/0003-wide-layout-header-and-options-menu.patch').read_text()
        for token in ('OPTION_3DS_ACCENT', '"COLOR THEME"', 'NITRO_OPT_ACCENT_THEME', 'NitroPort_AccentThemeName'):
            self.assertIn(token, menu_patch)
        self.assertIn('patches/pokebw2/0013-ui-themes-b2w2-and-accent.patch', PATCHES)
        accent_patch = (ROOT / 'patches/pokebw2/0013-ui-themes-b2w2-and-accent.patch').read_text()
        for rel in (
            'src/gfl/archive/archive_arc_util.c',
            'src/gfl/graphics/graphics_cell_actor.c',
            'src/app/bag/bag_item_menu_display.c',
            'src/app/c_gear/c_gear.c',
            'src/app/c_gear/c_gear_no_c_gear.c',
            'src/app/c_gear/c_gear_power_on_off.c',
            'src/app/c_gear/c_gear_help.c',
            'src/app/pokedex/pokedex_open.c',
            'src/field/menu/menu.c',
            'src/communication/xtransceiver/local/local_util.c',
            'src/communication/xtransceiver/comm/comm_system.c',
            'src/field/effect/effect_save_anim.c',
            'src/demo/title/title_start_menu.c',
        ):
            self.assertIn(f'+++ b/{rel}\n', accent_patch)
        self.assertNotIn('src/system/player/player_my_status.c', accent_patch)

    def test_auto_fast_forward_option_persistence_and_select_menu_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in ('port/nitro/src/port_options.c', 'port/nitro/include/nitro_port_options.h'):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / '3ds_port' / Path(relative).relative_to('port')).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'--- a/{relative}\n' in patch.read_text():
                        apply_patch(root, patch, include=relative)
            fixture = root / 'auto_ff_fixture.c'
            fixture.write_text(
                '#include <assert.h>\n'
                '#include "nitro_port_options.h"\n'
                'void NitroPort_Log(const char *format, ...) { (void)format; }\n'
                'int main(int argc, char **argv) {\n'
                '    assert(argc == 3);\n'
                '    assert(NitroPort_OptionValues(NITRO_OPT_AUTO_FAST_FORWARD) == 2);\n'
                '    assert(NitroPort_Option(NITRO_OPT_AUTO_FAST_FORWARD) == 0);\n'
                '    NitroPort_OptionsLoad(argv[1]);\n'
                '    NitroPort_OptionSet(NITRO_OPT_AUTO_FAST_FORWARD, 7);\n'
                '    assert(NitroPort_Option(NITRO_OPT_AUTO_FAST_FORWARD) == 1);\n'
                '    assert(NitroPort_OptionsSave());\n'
                '    NitroPort_OptionSet(NITRO_OPT_AUTO_FAST_FORWARD, -2);\n'
                '    assert(NitroPort_Option(NITRO_OPT_AUTO_FAST_FORWARD) == 0);\n'
                '    assert(NitroPort_OptionsLoadTextOverlay(argv[2]) == 1);\n'
                '    assert(NitroPort_Option(NITRO_OPT_AUTO_FAST_FORWARD) == 1);\n'
                '    return 0;\n'
                '}\n'
            )
            binary = root / 'auto-ff-test'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                            '-I' + str(root / 'port/nitro/include'),
                            str(root / 'port/nitro/src/port_options.c'),
                            str(fixture), '-o', str(binary)], check=True)
            settings = root / 'settings.bin'
            overlay = root / 'overlay.txt'
            overlay.write_text('auto_fast_forward 1\n')
            subprocess.run([str(binary), str(settings), str(overlay)], check=True)
            self.assertEqual(settings.read_bytes()[:4], b'PBWS')

        p0008 = (ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch').read_text()
        self.assertIn('NitroPort_Option(NITRO_OPT_AUTO_FAST_FORWARD) != 0', p0008)
        self.assertIn('(sZlFastForward != autoFastFwd) && (held & ~2) == 0', p0008)

        bb2_0006 = (ROOT / 'compat/boundless-b2/patches/0006-field-scripts-map-encounters-and-followers.patch').read_text()
        for token in (
            'BB2_SELECT_OPT_AUTO_FAST_FORWARD',
            '"Auto FF: ON"',
            '"Auto FF: OFF"',
            'MessageBGPrinter_RewriteMenuFunction(menu->ui);',
            'GameEvent_HoldNormalSpeed(selectEvent);',
        ):
            self.assertIn(token, bb2_0006)

    def test_livesync_autostart_default_local_vs_release(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in ('port/nitro/src/port_options.c', 'port/nitro/include/nitro_port_options.h'):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / '3ds_port' / Path(relative).relative_to('port')).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'--- a/{relative}\n' in patch.read_text():
                        apply_patch(root, patch, include=relative)
            fixture = root / 'livesync_default_fixture.c'
            fixture.write_text(
                '#include <assert.h>\n'
                '#include "nitro_port_options.h"\n'
                'void NitroPort_Log(const char *format, ...) { (void)format; }\n'
                'int main(int argc, char **argv) {\n'
                '    assert(argc == 3);\n'
                '    int expected = argv[1][0] - \'0\';\n'
                '    assert(NitroPort_Option(NITRO_OPT_LIVESYNC_AUTOSTART) == expected);\n'
                '    NitroPort_OptionsLoad(argv[2]);\n'
                '    assert(NitroPort_Option(NITRO_OPT_LIVESYNC_AUTOSTART) == expected);\n'
                '    NitroPort_OptionSet(NITRO_OPT_LIVESYNC_AUTOSTART, expected ? 0 : 1);\n'
                '    assert(NitroPort_OptionsSave());\n'
                '    NitroPort_OptionsLoad(argv[2]);\n'
                '    assert(NitroPort_Option(NITRO_OPT_LIVESYNC_AUTOSTART) == (expected ? 0 : 1));\n'
                '    return 0;\n'
                '}\n'
            )
            for flag, expected in (('-DPORT_LIVESYNC_DEFAULT=0', '0'), ('-DPORT_LIVESYNC_DEFAULT=1', '1')):
                binary = root / f'ls-test-{expected}'
                subprocess.run(
                    ['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', flag,
                     '-I' + str(root / 'port/nitro/include'),
                     str(root / 'port/nitro/src/port_options.c'),
                     str(fixture), '-o', str(binary)],
                    check=True,
                )
                subprocess.run([str(binary), expected, str(root / f'settings_{expected}.bin')], check=True)
