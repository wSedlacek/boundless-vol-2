from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]


class GameplayAuditGuardsTests(unittest.TestCase):
    def test_release_profiler_capture_pacing_mid_burst_and_animated_textures(self):
        p0008 = (ROOT / "patches/port/0008-resident-3ds-runtime-and-threading.patch").read_text()
        p0009 = (ROOT / "patches/port/0009-resident-pica200-compositor-and-3d.patch").read_text()

        # 1. 3x prepare benchmark must stay debug-only so release never stalls 97 ms / drops to 20 FPS
        self.assertIn("+#if PORT_DEBUG\n                 if (sProfilePrepares < 3", p0009)
        self.assertIn("+#if PORT_DEBUG\n+            /* (a heavy scene coming late:", p0009)

        # 2. Pending captures must bypass ComposeWaits() and not wait 2 V-blanks on skipped swaps
        self.assertIn("bool capPending=CapturePendingPicture();", p0008)
        self.assertIn("if(ComposeWaits() && !capPending)continue;", p0008)
        self.assertIn("if ((int32_t)(swapsDone - sCap.swaps) < 0)", p0008)

        # 3. Same-V-blank mid+main burst guard & monotonic target clamping for untimed upper 2D redraws
        self.assertIn("midDrawnVBlank=wokenAt;", p0008)
        self.assertIn("(force || wokenAt!=midDrawnVBlank)", p0008)
        self.assertIn("else if (!timed && !fastFwd && scr->npending > 0)", p0009)
        self.assertIn("target = lastTgt + 1u;", p0009)

        # 4. Evolution demo (ov285) and dynamic >=128x64 animated sheets skip synchronous 2x filtering
        self.assertIn('NitroPort_OverlayLoadedNamed("ov285")', p0009)
        self.assertIn("int dynamicAnim=(replacing && width>=128u && height>=64u && (int32_t)(sFrame-e->lastFrame)<=30);", p0009)

        self.assertIn("if(sTexMode>=3){", p0009)

        # 5. Fast transparent XBRZ_WAITING burst placeholder uses GPU_NEAREST and restores GPU_LINEAR on upgrade
        self.assertIn("int fastBurst=(sFrameTexConvCount>=2u || sFrameTexTicks>=(u64)(SYSCLOCK_ARM11/333u));", p0009)
        self.assertIn("if(e->filtered)C3D_TexSetFilter(&e->tex,GPU_LINEAR,GPU_LINEAR);", p0009)


if __name__ == "__main__":
    unittest.main()
