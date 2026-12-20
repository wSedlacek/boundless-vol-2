"""Host verification for the lightweight PICA200 fast-forward visual effect."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import apply_patch

PORT = ROOT / '3ds_port'
P0009 = ROOT / 'patches/port/0009-resident-pica200-compositor-and-3d.patch'


def _extract_func(src: str, signature_prefix: str) -> str:
    idx = src.index(signature_prefix)
    brace = src.index('{', idx)
    depth = 0
    for pos in range(brace, len(src)):
        ch = src[pos]
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return src[idx:pos + 1]
    raise AssertionError(f'Unclosed function: {signature_prefix}')


class SpeedupVisualTests(unittest.TestCase):
    def test_compositor_contracts_and_envelope_behavior(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            dst = tree / 'port/game/resident/port_compose_pica.c'
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(PORT / 'game/resident/port_compose_pica.c', dst)
            apply_patch(tree, P0009, include='port/game/resident/port_compose_pica.c')
            src = dst.read_text()

            # Ordering contract: peripheral aura/streaks fade with master_brightness_of;
            # no separate fast-forward badge (the screen effect alone shows it).
            self.assertNotIn('draw_speed_effect_badge', src)
            self.assertIn(
                'draw_speed_effect_aura(scr, stereo);\n'
                '    /* 6. The master brightness (with the 3D: engine A\'s, by frame). */\n'
                '    master_brightness_of(scr, info, has3d && scr == &sScreens[0] ? scene : NULL);\n'
                '    draw_fps_counter(scr, eye);',
                src,
            )
            # Top-buffer reuse must be gated off while fast-forward visuals are visible.
            self.assertIn('(!stereoNow || sWide800Contig) && speedFxAlpha == 0 &&', src)
            # The top screen is redrawn while the effect is visible (streaks never freeze
            # on a still screen) and once more after it fades out (to clear it).
            self.assertIn('(s == 0 && (speedFxAlpha != 0 || sSpeedFxShownAlpha != 0)) ||', src)
            self.assertIn('sSpeedFxShownAlpha = speedFxAlpha;', src)
            # Clean init reset on soft-reset / re-init.
            self.assertIn('sSpeedFxAlpha = 0;\n    sSpeedFxShownAlpha = 0;\n    sSpeedFxHasLastVBlank = 0;\n'
                          '    sSpeedFxKick = 0;\n    sSpeedFxDepthPx = 0.0f;', src)
            # Stereo pop-out only on the stereo top screen, reset every frame.
            self.assertIn('sSpeedFxDepthPx = 0.0f;   /* (set again below for a stereo top screen) */', src)
            self.assertIn('sSpeedFxDepthPx = 3.0f * clampedSlider;\n'
                          '            draw_screen(scr, 0, sets[s], sc, -shift, limit, edges, underCleared[s]);', src)

            # Extract & compile pure C envelope/color helpers on host with -Wall -Wextra -Werror.
            fn_rgba = _extract_func(src, 'static u32 speed_fx_rgba(')
            fn_step = _extract_func(src, 'static int speed_fx_step(')
            m_pal = re.search(
                r'typedef struct \{\s*uint8_t r, g, b;\s*uint8_t hr, hg, hb;\s*\} SpeedFxPalette;'
                r'.*?static const SpeedFxPalette sSpeedFxPalettes\[NITRO_ACCENT_COUNT\] = \{.*?\};',
                src,
                re.S,
            )
            self.assertIsNotNone(m_pal, 'SpeedFxPalette table not found')

            driver = tree / 'speed_fx_host.c'
            driver.write_text(
                '#include <assert.h>\n'
                '#include <stdint.h>\n'
                'typedef uint32_t u32;\n'
                '#define NITRO_ACCENT_COUNT 9\n'
                'static int sSpeedFxAlpha;\n'
                'static u32 sSpeedFxLastVBlank;\n'
                'static int sSpeedFxHasLastVBlank;\n'
                'static u32 sSpeedFxPhaseVBlank;\n'
                'static int sSpeedFxKick;\n'
                + m_pal.group(0) + '\n'
                + fn_rgba + '\n'
                + fn_step + '\n'
                + r'''
int main(void) {
    /* 1. Idle at 1x stays strictly at 0 alpha (zero GPU/redraw overhead). */
    for (u32 vb = 100; vb < 120; vb++) {
        assert(speed_fx_step(0, vb) == 0);
    }

    /* 2. Engaging ZL fast-forward immediately starts fading in, even on same VBlank. */
    int a0 = speed_fx_step(1, 119);
    assert(a0 == 48);
    assert(sSpeedFxPhaseVBlank == 119);
    /* ...with the engage punch at full strength. */
    assert(sSpeedFxKick == 255);

    /* 3. Smooth fade-in reaches full opacity within ~6 VBlanks (3 composed 30Hz frames). */
    int a1 = speed_fx_step(1, 121); /* dv=2 -> +96 = 144 */
    int a2 = speed_fx_step(1, 123); /* dv=2 -> +96 = 240 */
    int a3 = speed_fx_step(1, 125); /* dv=2 -> clamped 255 */
    assert(a1 == 144 && a2 == 240 && a3 == 255);
    assert(speed_fx_step(1, 127) == 255);
    /* The punch decays steadily and is gone within 12 V-blanks of ZL down. */
    assert(sSpeedFxKick > 0 && sSpeedFxKick < 255);
    for (u32 vb = 128; vb <= 131; vb++) {
        speed_fx_step(1, vb);
    }
    assert(sSpeedFxKick == 0);

    /* 4. Releasing ZL fades cleanly back to 0 within ~7 VBlanks without underflow. */
    int prev = 255;
    for (u32 vb = 132; vb <= 139; vb++) {
        int cur = speed_fx_step(0, vb);
        assert(cur <= prev);
        prev = cur;
    }
    assert(prev == 0);
    assert(speed_fx_step(0, 200) == 0);

    /* 4b. Re-pressing ZL mid fade-out continues the fade-in without a second punch. */
    speed_fx_step(1, 300);
    for (u32 vb = 301; vb <= 316; vb++) {
        speed_fx_step(1, vb);
    }
    assert(sSpeedFxKick == 0 && sSpeedFxAlpha == 255);
    assert(speed_fx_step(0, 317) == 215);
    assert(speed_fx_step(1, 318) == 255 && sSpeedFxKick == 0);

    /* 5. RGBA packing & clamping check. */
    assert(speed_fx_rgba(0x30, 0xB8, 0xFF, -5) == 0x30B8FF00u);
    assert(speed_fx_rgba(0x30, 0xB8, 0xFF, 300) == 0x30B8FFFFu);
    assert(speed_fx_rgba(0x30, 0xB8, 0xFF, 0x80) == 0x30B8FF80u);

    /* 6. Every accent theme palette entry has non-zero luminance. */
    for (int i = 0; i < NITRO_ACCENT_COUNT; i++) {
        const SpeedFxPalette *p = &sSpeedFxPalettes[i];
        assert((int)p->r + (int)p->g + (int)p->b > 0);
        assert((int)p->hr + (int)p->hg + (int)p->hb >= (int)p->r + (int)p->g + (int)p->b);
    }
    return 0;
}
'''
            )
            exe = tree / 'speed_fx_host'
            subprocess.run(
                ['cc', '-Wall', '-Wextra', '-Werror', '-o', str(exe), str(driver)],
                check=True,
            )
            subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    unittest.main()
