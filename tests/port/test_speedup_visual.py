"""Host verification for the fast-forward indicator and rendering quality."""
from pathlib import Path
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

            self.assertIn('draw_speed_indicator(scr, stereo);', src)
            self.assertNotIn('speed_fx_push_tracking_band', src)
            self.assertIn('int spriteCrisp = __atomic_load_n(&sSpriteCrisp, __ATOMIC_ACQUIRE);', src)
            self.assertIn('edges = edgesBase;', src)
            self.assertIn('fps60_drawn(stereoNow, native60Now)', src)
            for func in ('int NitroPort_ComposeXbrzReady(', 'int NitroPort_ComposeXbrzStep('):
                self.assertNotIn('SpeedComposeEvery', _extract_func(src, func))
            self.assertIn('speed_fx_push_osd_ff(', src)
            self.assertIn('speed_fx_push_tri(', src)
            # Top-right VCR OSD clears both the 24 px Wi-Fi icon lane and the FPS badge.
            self.assertIn('scr->width - FPS_BADGE_W - 24 - 6', src)
            # No full-screen CRT scanline pass during fast-forward.
            self.assertNotIn('cScan', src)
            # Top-buffer reuse must be gated off while fast-forward visuals are visible.
            self.assertIn('(!stereoNow || sWide800Contig) && speedFxAlpha == 0 &&', src)
            # The top screen is redrawn while the effect is visible (arrows never freeze
            # on a still screen) and once more after it fades out (to clear it).
            self.assertIn('(s == 0 && (speedFxAlpha != 0 || sSpeedFxShownAlpha != 0)) ||', src)
            self.assertIn('sSpeedFxShownAlpha = speedFxAlpha;', src)
            # Clean init reset on soft-reset / re-init.
            self.assertIn('sSpeedFxAlpha = 0;\n    sSpeedFxShownAlpha = 0;\n    sSpeedFxHasLastVBlank = 0;\n'
                          '    sSpeedFxHoldVBlanks = 0;\n    sSpeedFxDepthPx = 0.0f;', src)
            # Stereo pop-out only on the stereo top screen, reset every frame.
            self.assertIn('sSpeedFxDepthPx = 0.0f;   /* (set again below for a stereo top screen) */', src)
            self.assertIn('sSpeedFxDepthPx = 3.0f * clampedSlider;\n'
                          '            draw_screen(scr, 0, sets[s], sc, -shift, limit, edges, underCleared[s]);', src)

            # Extract & compile pure C envelope/color helpers on host with -Wall -Wextra -Werror.
            fn_rgba = _extract_func(src, 'static u32 speed_fx_rgba(')
            fn_step = _extract_func(src, 'static int speed_fx_step(')

            driver = tree / 'speed_fx_host.c'
            driver.write_text(
                '#include <assert.h>\n'
                '#include <stdint.h>\n'
                'typedef uint32_t u32;\n'
                'static int sSpeedFxAlpha;\n'
                'static u32 sSpeedFxLastVBlank;\n'
                'static int sSpeedFxHasLastVBlank;\n'
                'static u32 sSpeedFxPhaseVBlank;\n'
                'static u32 sSpeedFxHoldVBlanks;\n'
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

    /* 3. Smooth fade-in reaches full opacity within ~6 VBlanks (3 composed 30Hz frames). */
    int a1 = speed_fx_step(1, 121); /* dv=2 -> +96 = 144 */
    int a2 = speed_fx_step(1, 123); /* dv=2 -> +96 = 240 */
    int a3 = speed_fx_step(1, 125); /* dv=2 -> clamped 255 */
    assert(a1 == 144 && a2 == 240 && a3 == 255);
    assert(speed_fx_step(1, 127) == 255);
    for (u32 vb = 128; vb <= 131; vb++) {
        speed_fx_step(1, vb);
    }
    /* Hold timer advances across sustained fast-forward for OSD auto-dim, caps at 255. */
    assert(sSpeedFxHoldVBlanks > 0 && sSpeedFxHoldVBlanks < 255);
    for (u32 vb = 132; vb <= 400; vb += 2) {
        speed_fx_step(1, vb);
    }
    assert(sSpeedFxHoldVBlanks == 255);

    /* 4. Releasing ZL fades cleanly back to 0 within ~7 VBlanks without underflow. */
    int prev = 255;
    for (u32 vb = 402; vb <= 410; vb++) {
        int cur = speed_fx_step(0, vb);
        assert(cur <= prev);
        prev = cur;
    }
    assert(prev == 0);
    assert(sSpeedFxHoldVBlanks == 0);
    assert(speed_fx_step(0, 500) == 0);

    /* 4b. Re-pressing ZL mid fade-out continues the fade-in. */
    speed_fx_step(1, 300);
    for (u32 vb = 301; vb <= 316; vb++) {
        speed_fx_step(1, vb);
    }
    assert(sSpeedFxAlpha == 255);
    assert(speed_fx_step(0, 317) == 215);
    assert(speed_fx_step(1, 318) == 255);

    /* 5. RGBA packing & clamping check. */
    assert(speed_fx_rgba(0x30, 0xB8, 0xFF, -5) == 0x30B8FF00u);
    assert(speed_fx_rgba(0x30, 0xB8, 0xFF, 300) == 0x30B8FFFFu);
    assert(speed_fx_rgba(0x30, 0xB8, 0xFF, 0x80) == 0x30B8FF80u);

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
