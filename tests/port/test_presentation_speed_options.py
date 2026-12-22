from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
OPT = ROOT / 'patches/port/0002-nitro-platform-fs-os-options.patch'
RUNTIME = ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch'
DOOR = ROOT / 'patches/pokebw2/0006-wide-encounters-transitions-and-cutins.patch'
RENDER2D = ROOT / 'patches/port/0003-nitro-2d-renderer-and-upscaling.patch'
TITLE = ROOT / 'patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch'
DEMOS = ROOT / 'patches/pokebw2/0011-wide-facilities-demos-and-tournaments.patch'


class PresentationSpeedOptionsTests(unittest.TestCase):
    def test_zl_fast_forward_and_removed_legacy_options(self):
        opt_lines = '\n'.join(
            line for line in OPT.read_text().splitlines() if not line.startswith('-')
        )
        rt = RUNTIME.read_text()
        for removed in (
            'NITRO_OPT_SPEED',
            'NITRO_OPT_FPS60',
            'NITRO_OPT_QUICK_MENU',
            'NITRO_OPT_CHEAT_QUICK_SAVE',
            'NITRO_OPT_LOWER_MENU',
            'NITRO_OPT_SUN_SHADOWS',
            'NITRO_OPT_WFC_PORT_SHIFT',
            'NITRO_OPT_LIVESYNC_PORT',
        ):
            self.assertNotIn(removed, opt_lines)
        for build_macro in (
            'NITRO_PORT_WFC_DNS',
            'NITRO_PORT_WFC_PORT_SHIFT',
            'NITRO_PORT_LIVESYNC_PORT',
            'NITRO_PORT_LIVESYNC_GUIDE_URL',
            'NITRO_PORT_LINK_RELAY_URL',
        ):
            self.assertIn(build_macro, opt_lines)
        self.assertIn('sZlFastForward', rt)
        self.assertIn('NitroPort_SpeedHeld()', rt)
        self.assertIn('int NitroPort_SpeedHeld(void)', opt_lines)
        # ZL must keep submitting cut-in 3D or the white G3D clear flashes through.
        self.assertIn(
            'bool cutin = NitroPort_FieldEffect() != 0 || NitroPort_FieldEffectHold() != 0;',
            rt,
        )
        self.assertIn('leaveOut = (!capNow && !sSpeedNeedScene && !cutin) ? 1 : -1;', rt)
        # After the cut-in, DS paints a white G3D clear for FadeInWhiteTop; 3DS
        # skips that fade, so FREE must hold the capture instead of flashing.
        door = DOOR.read_text()
        free_note = door.index(
            'Hold the field capture until WAIT_RESTORE clears FieldEffect.'
        )
        free_region = door[free_note : free_note + 280]
        self.assertIn('NitroPort_SetFieldEffectHold(TRUE);', free_region)
        self.assertIn('G3X_SetClearColor(0, 0x1f, 0x7fff, 0, 0);', free_region)
        self.assertLess(
            free_region.index('NitroPort_SetFieldEffectHold(TRUE);'),
            free_region.index('G3X_SetClearColor(0, 0x1f, 0x7fff, 0, 0);'),
        )
        self.assertNotIn('instant_victory', opt_lines)
        self.assertNotIn('infinite_money', opt_lines)

    def test_building_enter_field_effect(self):
        p = DOOR.read_text()
        self.assertIn('NitroPort_SetFieldEffect(TRUE)', p)
        self.assertIn('NitroPort_SetFieldEffect(FALSE)', p)

    def test_fieldeffect_bitmap_edge_fill(self):
        p = RENDER2D.read_text()
        self.assertIn('NitroPort_FieldEffect()', p)
        self.assertIn('!e->squeeze && !e->pictures', p)
        self.assertIn('out[i] = c;', p)

    def test_native_settings_bin_used_in_runtime(self):
        opt = OPT.read_text()
        rt = RUNTIME.read_text()
        self.assertIn('SETTINGS_BIN_MAGIC', opt)
        self.assertIn('settings.bin', rt)
        self.assertIn('NitroPort_OptionsLoad(sOptionsPath)', rt)

    def test_title_wide_all_bgs(self):
        self.assertIn('WIDE_BG(0) | WIDE_BG(1) | WIDE_BG(2) | WIDE_BG(3)', TITLE.read_text())

    def test_title_and_opening_fmv_hold_normal_speed(self):
        title_patch = TITLE.read_text()
        demos_patch = DEMOS.read_text()
        # Both title.c and title_start_menu.c hold/release bit 4 so neither ZL nor Options SPEED runs on title.
        self.assertEqual(title_patch.count('NitroPort_SpeedHold(4u, 1);'), 2)
        self.assertEqual(title_patch.count('NitroPort_SpeedHold(4u, 0);'), 2)
        # Opening / GF logo scripted demo holds/releases bit 4 and disables unused Mode 5 BG2/BG3 during HD FMV.
        self.assertIn('NitroPort_SpeedHold(4u, 1);', demos_patch)
        self.assertIn('NitroPort_SpeedHold(4u, 0);', demos_patch)
        self.assertIn('GFL_BGSystemSetBGEnabledA(GX_PLANEMASK_BG2 | GX_PLANEMASK_BG3, FALSE);', demos_patch)

    def test_worktree_fmv_cache_and_tool_fallback(self):
        sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
        import remaster_intro_video as riv

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            wt_cache = base / 'wt' / 'build' / 'fmv-cache'
            wt_tools = base / 'wt' / 'build' / 'fmv-tools'
            main_root = base / 'main'
            main_cache = main_root / 'build' / 'fmv-cache'
            main_tool = main_root / 'build' / 'fmv-tools' / 'rife' / 'rife-ncnn-vulkan'
            main_cache.mkdir(parents=True)
            main_tool.parent.mkdir(parents=True)
            main_tool.write_text('#!/bin/sh\n')
            main_tool.chmod(0o755)

            narc_bytes = b'dummy-narc-payload'
            import hashlib
            spec = riv.MOVIES['opening']
            narc_sha = hashlib.sha256(narc_bytes).hexdigest()
            cache_key = hashlib.sha256(
                f"{riv.PIPELINE_VERSION}:opening:{narc_sha}:mode={spec['mode']}:esrgan=True:model=rife-v4.6:q={spec['qscale']}".encode()
            ).hexdigest()[:16]
            cached_m1v = main_cache / f'opening-{cache_key}.m1v'
            cached_m1v.write_bytes(b'FAKE_MPEG1_STREAM')
            out_m1v = base / 'out' / 'opening.m1v'

            with mock.patch.object(riv, 'CACHE_DIR', wt_cache), \
                 mock.patch.object(riv, 'TOOLS_DIR', wt_tools), \
                 mock.patch('tools.workspace.main_repo_root', return_value=main_root):
                self.assertEqual(riv.find_tool('rife-ncnn-vulkan', 'rife'), main_tool)
                result = riv.remaster_movie('opening', narc_bytes, out_m1v)
                self.assertEqual(result, out_m1v)
                self.assertEqual(out_m1v.read_bytes(), b'FAKE_MPEG1_STREAM')
