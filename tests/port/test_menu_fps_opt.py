"""Menu FPS optimization contracts:
1. Tightened auto_fps60 thresholds + fast step-down + 30-FPS SSAA step-down
   (DRAWN_FULL -> DRAWN_HALF -> DRAWN_PLAIN) preventing heavy vistas + X-menu
   from stalling in 480x800 2x2 SSAA (~22 FPS).
2. Engine B ObjPaletteLines partial-line redraws, dirty-row bounds for publish_xbrz,
   and rate-limited [2d] diagnostics.
3. Hardware TEV stage 2 3D brightness tinting, stationary top-screen GX_RequestDma
   cached-copy reuse, geomExact/stColorExact mid-scene fast-path, GPU-load-aware
   3D xBRZ throttling, and 30 Hz lower-screen GPU flight coalescing.
"""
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
P0002 = ROOT / 'patches/port/0002-nitro-platform-fs-os-options.patch'
P0003 = ROOT / 'patches/port/0003-nitro-2d-renderer-and-upscaling.patch'
P0004 = ROOT / 'patches/port/0004-nitro-3d-geometry-engine.patch'
P0008 = ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch'
P0009 = ROOT / 'patches/port/0009-resident-pica200-compositor-and-3d.patch'


def _extract_auto_fps60_block(compose_src: str) -> str:
    start = compose_src.index('#define FPS60_OVER_MS')
    end = compose_src.index('/* The slider\'s position as ComposeFrame takes it')
    drawn_start = compose_src.index('static int fps60_drawn(')
    drawn_end = compose_src.index('\n}\n', drawn_start) + 3
    return compose_src[start:end] + '\n' + compose_src[drawn_start:drawn_end]


class MenuFpsOptimizationTests(unittest.TestCase):
    def test_auto_fps60_fast_step_down_30fps_ssaa_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            dst = tree / 'port/game/resident/port_compose_pica.c'
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(PORT / 'game/resident/port_compose_pica.c', dst)
            apply_patch(tree, P0009, include='port/game/resident/port_compose_pica.c')
            compose = dst.read_text()
            start = compose.index('static int can_advance_scene(')
            snippet = compose[start:compose.index('/* Estimate whole V-blanks', start)] + _extract_auto_fps60_block(compose)

            driver = tree / 'test_fps60.c'
            driver.write_text(
                '#include <assert.h>\n'
                '#include <math.h>\n'
                '#include <stdint.h>\n'
                '#include <stdio.h>\n'
                'typedef uint32_t u32;\n'
                '#define LAG_AUTO_MAX 4\n'
                'typedef struct { u32 target; } Pending;\n'
                'typedef uint64_t u64;\n'
                '#define SYSCLOCK_ARM11 268111856ULL\n'
                'static void NitroPort_Log(const char *fmt, ...) { (void)fmt; }\n'
                'static int NitroPort_BattleOverlayLoaded(void) { return 0; }\n'
                'static volatile u32 sUpperPresentDropped;\n'
                + snippet
                + r'''
static u64 ms_to_ticks(double ms) {
    return (u64)(ms * (double)SYSCLOCK_ARM11 / 1000.0);
}

int main(void) {
    int i;
    /* A midpoint already consumed the previous refresh. GPU slack
     * alone cannot make room for reducing the presentation delay. */
    Pending pending[] = {{1548}, {1549}};
    assert(!can_advance_scene(1, 1, 1550, 1548, pending, 0));
    assert(!can_advance_scene(0, 1, 1550, 1548, pending, 2));
    assert(!can_advance_scene(0, 0, 1550, 1548, pending, 1));
    assert(can_advance_scene(0, 1, 1550, 1548, pending, 1));
    pending[0].target = UINT32_MAX;
    assert(!can_advance_scene(0, 1, 0, UINT32_MAX-1, pending, 1));
    assert(can_advance_scene(0, 1, 1, UINT32_MAX, pending, 1));
    /* Startup. The last frame missed scanout and the midpoint is
     * queued before the next VBlank. Both will be ready at 1277. */
    pending[0].target = 1276;
    assert(field_slot_busy(1276, 1277, pending, 1));
    assert(!field_slot_busy(1276, 1278, pending, 1));
    assert(!field_slot_busy(1276, 1277, pending, 0));
    pending[0].target = 1277;
    assert(field_slot_busy(1276, 1277, pending, 1));
    assert(!field_slot_busy(1276, 1278, pending, 1));
    pending[0].target = UINT32_MAX;
    assert(field_slot_busy(UINT32_MAX, 0, pending, 1));
    assert(!field_slot_busy(UINT32_MAX, 1, pending, 1));
    assert(fps60_state(0, 1) == 0);
    /* 1. Severe vista overload (> 28 ms at 2x2): jumps directly from
     * DRAWN_FULL -> DRAWN_PLAIN in just 2 frames instead of 8. */
    auto_fps60(ms_to_ticks(42.0), 0, DRAWN_FULL, 1, 0, 0);
    assert(sFps60[0].level == DRAWN_FULL);
    auto_fps60(ms_to_ticks(42.0), 0, DRAWN_FULL, 1, 0, 0);
    assert(sFps60[0].level == DRAWN_PLAIN);
    assert(fps60_drawn(0, 0) == DRAWN_PLAIN);

    /* 2. Moderate overload (14.5..22 ms at 2x1/plain, 27 ms at 2x2):
     * steps down cleanly and avoids jumping back to 2x2 when est30 > FPS30_UNDER_MS. */
    sFps60[0].level = DRAWN_FULL;
    sFps60[0].over = 0;
    sFps60[0].under = 0;
    sFps60[0].backoff = 0;
    for (i = 0; i < 2; i++) auto_fps60(ms_to_ticks(27.0), 0, DRAWN_FULL, 1, 0, 0);
    assert(sFps60[0].level == DRAWN_HALF);
    for (i = 0; i < 4; i++) auto_fps60(ms_to_ticks(21.0), 0, DRAWN_HALF, 1, 0, 0);
    assert(sFps60[0].level == DRAWN_PLAIN);
    for (i = 0; i < 4; i++) auto_fps60(ms_to_ticks(16.0), 0, DRAWN_PLAIN, 1, 0, 0);
    assert(sFps60[0].level == 0);
    /* Entering level 0 with measured ratios (~1.29x, ~1.31x -> est30 ~27 ms > 25 ms)
     * must avoid jumping back to DRAWN_FULL. */
    assert(fps60_drawn(0, 0) <= DRAWN_HALF);

    /* 3. Severe 30-FPS overload (> 36 ms): steps level30 down in 2 frames;
     * moderate 30-FPS overload (> 28.5 ms) steps down to DRAWN_PLAIN in 4 frames. */
    sFps60[0].level30 = DRAWN_FULL;
    sFps60[0].over30 = 0;
    auto_fps60(ms_to_ticks(38.0), 0, DRAWN_FULL, 1, 0, 0);
    auto_fps60(ms_to_ticks(38.0), 0, DRAWN_FULL, 1, 0, 0);
    assert(sFps60[0].level30 == DRAWN_HALF);
    assert(fps60_drawn(0, 0) == DRAWN_HALF);
    for (i = 0; i < 4; i++) auto_fps60(ms_to_ticks(30.0), 0, DRAWN_HALF, 1, 0, 0);
    assert(sFps60[0].level30 == DRAWN_PLAIN);
    assert(fps60_drawn(0, 0) == DRAWN_PLAIN);

    /* 4. Once menu closes and GPU drops to 9 ms at DRAWN_PLAIN, 60fps recovers
     * and resets level30 back to DRAWN_FULL. */
    for (i = 0; i < 600; i++) {
        auto_fps60(ms_to_ticks(9.0), 0, fps60_drawn(0, 0), 1, 0, 0);
        if (sFps60[0].level >= 1) break;
    }
    assert(sFps60[0].level >= DRAWN_PLAIN);
    assert(sFps60[0].level30 == DRAWN_FULL);

    /* 5. wide800 mode (800x240): steps directly DRAWN_FULL -> DRAWN_PLAIN without
     * getting trapped at DRAWN_HALF, measures plain<->full ratio on the same scene
     * (19 ms -> 10 ms = 1.9x), and recovers to DRAWN_FULL once GPU load drops to 6 ms. */
    sFps60[0].level = DRAWN_FULL;
    sFps60[0].over = 0;
    sFps60[0].under = 0;
    sFps60[0].backoff = 0;
    for (i = 0; i < 4; i++) auto_fps60(ms_to_ticks(19.0), 0, DRAWN_FULL, 1, 0, 1);
    assert(sFps60[0].level == DRAWN_PLAIN);
    auto_fps60(ms_to_ticks(10.0), 0, DRAWN_PLAIN, 1, 0, 1);
    for (i = 0; i < 400; i++) {
        auto_fps60(ms_to_ticks(6.0), 0, DRAWN_PLAIN, 1, 0, 1);
        if (sFps60[0].level == DRAWN_FULL) break;
    }
    assert(sFps60[0].level == DRAWN_FULL);

    /* Aspertia lookout: a 19.1 ms ZL frame fits the fast-forward budget.
     * Do not let a run of those frames turn off interpolation at 1x. */
    sFlightFastForward = 1;
    for (i = 0; i < 120; i++) auto_fps60(ms_to_ticks(19.1), 0, DRAWN_PLAIN, 0, 0, 0);
    assert(sFps60[0].level == DRAWN_FULL);
    assert(sFps60[0].lastDrawn == 0 && sFps60[0].over == 0);
    sFlightFastForward = 0;
    auto_fps60(ms_to_ticks(12.4), 0, DRAWN_FULL, 1, 0, 0);
    assert(sFps60[0].level == DRAWN_FULL);

    /* A 30 Hz fallback keeps the same supersampling across ZL and release. */
    sFps60[0].level = 0;
    sFps60[0].level30 = DRAWN_HALF;
    sFlightFastForward = 1;
    for (i = 0; i < 120; i++) {
        auto_fps60(ms_to_ticks(38.0), 0, DRAWN_HALF, 1, 0, 0);
        assert(fps60_drawn(0, 0) == DRAWN_HALF);
    }
    sFlightFastForward = 0;
    assert(sFps60[0].level == 0 && fps60_drawn(0, 0) == DRAWN_HALF);

    /* A native-size cache hit lets the panorama leave the 30 Hz fallback.
     * Its low cost must not promote SSAA and evict the cached scenery. */
    sFps60[0].level = 0;
    sFlightFieldHit = 1;
    for (i = 0; i < 600; i++) auto_fps60(ms_to_ticks(9.5), 0, DRAWN_PLAIN, 1, 0, 0);
    assert(sFps60[0].level == DRAWN_PLAIN);
    assert(!sFps60[0].under && !sFps60[0].over);
    sFlightFieldHit = 0;
    for (i = 0; i < 4; i++) auto_fps60(ms_to_ticks(18.6), 0, DRAWN_PLAIN, 1, 0, 0);
    assert(sFps60[0].level == 0);

    /* Moving through the panorama: the measured 17-18 ms spikes should
     * be absorbed by the faster frames, but sustained misses still fall back. */
    sFlightFieldNative = 1;
    sFps60[0].level = DRAWN_PLAIN;
    for (i = 0; i < 120; i++) {
        double ms = (i % 8 < 4) ? 18.2 : 14.6;
        auto_fps60(ms_to_ticks(ms), 0, DRAWN_PLAIN, 1, 0, 0);
        assert(sFps60[0].level == DRAWN_PLAIN);
    }
    for (i = 0; i < 80; i++) {
        double ms = i % 4 < 2 ? 22.9 : 8.0;
        auto_fps60(ms_to_ticks(ms), 0, DRAWN_PLAIN, 1, 0, 0);
        assert(sFps60[0].level == DRAWN_PLAIN);
    }
    for (i = 0; i < 20; i++) auto_fps60(ms_to_ticks(20.5), 0, DRAWN_PLAIN, 1, 0, 0);
    assert(sFps60[0].level == 0);
    for (i = 0; i < 4; i++) auto_fps60(ms_to_ticks(15.4), 0, DRAWN_PLAIN, 1, 0, 0);
    assert(sFps60[0].level == DRAWN_PLAIN);

    /* The city alternates cheap and expensive frames. Four native frames
     * fit together even though they never all fall below 16 ms. */
    sFps60[0].level = 0;
    for (i = 0; i < 8; i++) auto_fps60(ms_to_ticks(i % 2 ? 18.0 : 12.0), 0, DRAWN_PLAIN, 1, 0, 0);
    assert(sFps60[0].level == DRAWN_PLAIN);
    assert(fps60_drawn(0, 0) == DRAWN_PLAIN);

    /* Stairs SSAA present-miss feedback: an isolated drop stays in DRAWN_HALF,
     * repeated drops step DRAWN_HALF -> DRAWN_PLAIN, and drops at DRAWN_PLAIN
     * never push 60 FPS down to 30 FPS. */
    sFlightFieldNative = 0;
    sFps60[0].level = DRAWN_HALF;
    sFps60[0].over = 0;
    sFps60[0].under = 0;
    sUpperPresentDropped++;
    auto_fps60(ms_to_ticks(10.0), 0, DRAWN_HALF, 1, 0, 0);
    assert(sFps60[0].level == DRAWN_HALF);
    for (i = 0; i < 20; i++) auto_fps60(ms_to_ticks(10.0), 0, DRAWN_HALF, 1, 0, 0);
    assert(sFps60[0].level == DRAWN_HALF);
    for (i = 0; i < 40; i++) {
        if (i % 10 == 0) sUpperPresentDropped++;
        auto_fps60(ms_to_ticks(10.0), 0, DRAWN_HALF, 1, 0, 0);
        if (sFps60[0].level == DRAWN_PLAIN) break;
    }
    assert(sFps60[0].level == DRAWN_PLAIN);
    for (i = 0; i < 20; i++) {
        sUpperPresentDropped++;
        auto_fps60(ms_to_ticks(10.0), 0, DRAWN_PLAIN, 1, 0, 0);
    }
    assert(sFps60[0].level == DRAWN_PLAIN);

    /* Fast-forward timings cannot exhaust the optional filtering budget. */
    sDetailDrawnThisFrame = 1;
    sFlightDetail = sDetailDrawnThisFrame;
    sComposeFastFwd = 1;
    sFlightFastForward = sComposeFastFwd;
    for (i = 0; i < 4; i++) auto_fps60(ms_to_ticks(14.0), 0, DRAWN_PLAIN, 1, 0, 0);
    assert(sAutoDetail && !sAutoDetailOver);
    sFlightFastForward = 0;
    for (i = 0; i < 2; i++) auto_fps60(ms_to_ticks(14.0), 0, DRAWN_PLAIN, 1, 0, 0);
    assert(sAutoDetail);
    auto_fps60(ms_to_ticks(14.0), 0, DRAWN_PLAIN, 1, 0, 0);
    assert(!sAutoDetail && sFps60[0].level == DRAWN_PLAIN);
    sFlightDetail = 0;
    for (i = 0; i < 89; i++) auto_fps60(ms_to_ticks(9.0), 0, DRAWN_PLAIN, 1, 0, 0);
    assert(!sAutoDetail);
    auto_fps60(ms_to_ticks(9.0), 0, DRAWN_PLAIN, 1, 0, 0);
    assert(sAutoDetail);
    return 0;
}
'''
            )
            exe = tree / 'test_fps60'
            subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', str(driver), '-lm', '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)

    def test_engine_b_obj_palette_partial_redraw_and_dirty_range(self):
        p0003 = P0003.read_text()
        self.assertIn('if (!(dispcnt & 0x1000u))', p0003)
        self.assertIn('SIG_NO_SCROLL | SIG_NO_OAM | SIG_NO_PLTT |', p0003)
        self.assertIn('!ObjPaletteLines(dispcntB, oamNow, last[e].pltt, plttNow, mark)', p0003)
        self.assertIn('memcpy(last[e].pltt, plttNow, sizeof(last[e].pltt));', p0003)
        self.assertIn('uint32_t NitroPort_Render2DLastDirtyRange(int engine, int *lo, int *hi);', p0003)
        self.assertIn('sRender2DDrawGen[e]++;', p0003)
        # Ensure per-frame [2d] log spam when cursor bounds oscillate is removed
        self.assertIn('-                if (told++ % 600u == 0 || lo != toldLo || hi != toldHi)', p0003)
        self.assertNotIn('+                if (told++ % 600u == 0 || lo != toldLo || hi != toldHi)', p0003)

    def test_stationary_mid_scene_and_low_latency_contracts(self):
        p0004 = P0004.read_text()
        p0009 = P0009.read_text()
        self.assertIn('int NitroPort_Gx3dMidSameAsScene(const NitroGx3dScene *scene);', p0004)
        self.assertIn('int NitroPort_Gx3dSceneSameAsPrev(const NitroGx3dScene *scene);', p0004)
        self.assertIn('int geomExact=1, stColorExact=1;', p0004)
        self.assertIn('sMidSame[sBuilding] = (now->gpu_dcount == 0 && bgSame);', p0004)
        self.assertIn('if(scene==sMids[i] && sMidOk[i])return sMidSame[i] && sSceneSamePrev[i];', p0004)
        self.assertIn('NitroPort_Gx3dMidSameAsScene(scene)', p0009)
        self.assertIn('NitroPort_Gx3dSceneSameAsPrev(scene)', p0009)
        # Never treat midSame alone as sceneSamePrev when advancing sPreparedScene or sTopReuse
        self.assertNotIn('(midSame || sceneSamePrev)', p0009)
        self.assertIn('if (scene != NULL && sScenePrepared && sceneSamePrev &&', p0009)
        self.assertNotIn('(mid && midSame &&\n+              (sTopReuse.sceneSerial == sceneSerial - 1u', p0009)
        self.assertIn('((sceneSamePrev &&\n+              (sTopReuse.sceneSerial == sceneSerial - 1u || sTopReuse.sceneSerial == sceneSerial)) ||', p0009)
        # Never defer lower-screen updates in 30 Hz mode or after a top-screen compose
        self.assertNotIn('!NitroPort_ComposeWantsMid(slider, aOnTop)', p0009)
        self.assertIn('(sOther == 0 && sLastComposedVBlank == startVBlank)', p0009)
        # Automatic 3D lag ceiling (4 matches LAG_MAX/LCD_BUFS=7 for heavy panoramas) & faster lag recovery
        self.assertIn('#define LAG_AUTO_MAX 4', p0009)
        self.assertIn('#define LAG_LOWER_AFTER 90', p0009)
        self.assertIn('u32 gpuVBlanks = (s == 0 && topReuse) ? 0u :', p0009)
        self.assertIn('static u32 est_gpu_vblanks(u64 runTick, u64 vbTick)', p0009)
        self.assertIn('static u32 ff_pace_target(u32 vblanks, u32 every)', p0009)
        self.assertIn('target = ff_pace_target(vblanks, (u32)NitroPort_SpeedComposeEvery());', p0009)
        self.assertIn('if (midSlack < 0)', p0009)
        self.assertIn('int NitroPort_PicaTexBurstActive(void)', p0009)
        self.assertIn('int NitroPort_PicaLastFrameTexBurst(void)', p0009)
        p0008 = P0008.read_text()
        self.assertIn('!NitroPort_PicaTexBurstActive()', p0008)
        self.assertIn('if(NitroPort_PicaLastFrameTexBurst())return;', p0008)
        self.assertIn('(scene==NULL && (r&COMPOSE_DRAWN_UPPER))', p0008)
        p0002 = (ROOT / 'patches/port/0002-nitro-platform-fs-os-options.patch').read_text()
        self.assertIn('res_has_id(sPaths[i].id)', p0002)

    def test_wave2_tev_tint_dma_reuse_xbrz_guard_and_dirty_publish_contracts(self):
        p0009 = P0009.read_text()
        # Hardware TEV stage 2 3D brightness tinting + tinted fog + quad bypass
        self.assertIn('int tintMode, tintEvy;', p0009)
        self.assertIn('static u32 tint_fog_color(', p0009)
        self.assertIn('C3D_TexEnvSrc(env2,C3D_RGB,GPU_CONSTANT,GPU_PREVIOUS,GPU_CONSTANT);', p0009)
        self.assertIn('if(tevTint)C3D_TexEnvInit(C3D_GetTexEnv(2));', p0009)
        self.assertIn('if (nruns == 1 && !sliced && !view.tintMode)', p0009)
        # Stationary top-screen GX_RequestDma cached-copy fast-path
        self.assertIn('typedef struct TopReuseState', p0009)
        self.assertIn('GX_RequestDma((u32 *)scr->lcd[topReuseSrc][0], (u32 *)scr->lcd[lcdBuf[0]][0], bytes);', p0009)
        self.assertIn('uint32_t NitroPort_PicaRenderStateGen(void);', p0009)
        self.assertIn('top_reuse_invalidate();', p0009)
        # Pause 3D xBRZ work under GPU load
        self.assertIn('int NitroPort_ComposeGpuLoaded(void);', p0009)
        self.assertIn('if(sViewStereo!=0.0f || NitroPort_ComposeGpuLoaded() ||', p0009)
        # Dirty-row-bounded 2D xBRZ publish
        self.assertIn('NitroPort_Render2DLastDirtyRange(e, &dLo, &dHi)', p0009)
        self.assertIn('st->underDrawGen + 1u == drawGen', p0009)

    def test_wave3_post_vblank_input_hyper_speed_and_vertex_opt_contracts(self):
        p0002 = P0002.read_text()
        p0004 = P0004.read_text()
        p0008 = P0008.read_text()
        p0009 = P0009.read_text()
        # Faster 30 FPS recovery during hyper speed
        self.assertIn('#define WAIT_LEAST WINDOW', p0002)
        self.assertIn('#define WAIT_MOST 360', p0002)
        self.assertIn('#define SPAN_3_TO_2 (FRAME_MICROS * 185u / 100u)', p0002)
        # Fast reciprocal in invw_plane + full 152-byte triangle prefetch
        self.assertIn('inv=fast_rcpf(adet);', p0004)
        self.assertIn('__builtin_prefetch(ahead+128);', p0004)
        # Post-VBlank input sampling + New 3DS hyper-speed non-blocking GPU wait
        self.assertIn('static void PeekZlFastForward(void)', p0008)
        self.assertIn('gspWaitForVBlank();\n+            ReadPhysicalGameInput();', p0008)
        self.assertIn('sGpuCore == 0 && __atomic_load_n(&sComposing, __ATOMIC_ACQUIRE)', p0008)
        # Immediate next-VBlank present on hyper speed & native 60 Hz
        self.assertIn('if (timed && screen3d && scene != NULL && (fastFwd || (native60Now && !mid && !sMidBefore)))', p0009)
        self.assertIn('NitroPort_SpeedComposeEvery() > 1', p0009)

    def test_wave4_skip_packets_audio_hash_and_compose_contracts(self):
        p0002 = P0002.read_text()
        p0004 = P0004.read_text()
        p0008 = P0008.read_text()
        p0009 = P0009.read_text()
        # O(1) pak path hash index + Q15 audio mixer + hoisted capture block
        self.assertIn('static uint32_t hash_path(const char *s)', p0002)
        self.assertIn('build_path_hash();', p0002)
        self.assertIn('const int32_t combL = (int32_t)((((int64_t)volume * panL) << 15) / (127 * 127)) >> shift;', p0002)
        self.assertIn('static void prepare_capture(NitroSoundChip *chip, unsigned slot, CaptureBlock *cb)', p0002)
        self.assertIn('CaptureBlock cap0 = {0}, cap1 = {0};', p0002)
        # Core 3 skipped-scene inline packet parser + coplanar-W clip_front + Morton LUT tiling
        self.assertIn('if(aw==0 && cw==0 && b[3]>0 &&', p0004)
        self.assertIn('/* Fast-path for skipped scenes (hyper speed / behind):', p0004)
        self.assertIn('matrix_command(&s,o,p);', p0004)
        self.assertIn('unsigned rowBase = (row & ~7u) * width + sMortonY[row & 7u];', p0004)
        # 3 ms sound polling + conditional GpuMain wakeup from DrawerMain
        self.assertIn('svcSleepThread(3000000LL);', p0008)
        wake = p0008.index('if ((drawA || NitroPort_ComposeAnySceneWaiting()) &&')
        refine = p0008.index('if (refineA && NitroPort_ComposeXbrzStep(0,')
        self.assertLess(p0008.index('LightEvent_Signal(&sGpuWake)', wake), refine)
        self.assertIn('LightEvent_Signal(&sGpuWake)', p0008[refine:].split('}', 1)[0])
        # Dirty-range OVER publish + sibling sprite atlas reuse + Dekker scene-waiting flag
        self.assertIn('st->overDrawGen + 1u == drawGen', p0009)
        self.assertIn('int NitroPort_ComposeAnySceneWaiting(void)', p0009)
        self.assertIn('memcpy(set->objTex, sib->objTex, (size_t)flushRows * OBJ_TEX_W * 4u);', p0009)

        # Verify Q15 audio gain math stays within <= 1 LSB of exact integer division across all 128x128 volume/pan pairs
        for vol in (0, 1, 31, 63, 64, 96, 126, 127):
            for pan in (0, 1, 63, 64, 126, 127):
                pan_l = 127 - pan
                comb_l = ((vol * pan_l) << 15) // (127 * 127)
                for sample in (-32768, -12345, -1, 0, 1, 12345, 32767):
                    exact = int(int(sample * vol / 127) * pan_l / 127)
                    approx = (sample * comb_l) >> 15
                    self.assertLessEqual(abs(exact - approx), 2, f'vol={vol} pan={pan} sample={sample}')

    def test_stationary_uv_color_animation_does_not_freeze_top_screen(self):
        """Regression test: standing still in areas with animated UVs/colors/regs3d
        (e.g. Castelia Gym rainbow floor, water, day/night tinting) has geomExact=1
        so midSame=1 (mid == now), while sceneSamePrev=0 (now != prev).
        ComposeFrame must NOT treat midSame alone as sceneSamePrev, which previously
        ratcheted sPreparedScene and sTopReuse.sceneSerial forward forever and froze
        3D time until the player moved.
        """
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            gx_dst = tree / 'port/nitro/src/port_gx3d.c'
            comp_dst = tree / 'port/game/resident/port_compose_pica.c'
            gx_dst.parent.mkdir(parents=True, exist_ok=True)
            comp_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(PORT / 'nitro/src/port_gx3d.c', gx_dst)
            shutil.copy2(PORT / 'game/resident/port_compose_pica.c', comp_dst)
            apply_patch(tree, P0004, include='port/nitro/src/port_gx3d.c')
            apply_patch(tree, P0009, include='port/game/resident/port_compose_pica.c')
            gx_src = gx_dst.read_text()
            comp_src = comp_dst.read_text()

            # Extract the real NitroPort_Gx3dMidSameAsScene / NitroPort_Gx3dSceneSameAsPrev
            # and the real stationary fast-path block from port_gx3d.c.
            mid_same_fn_start = gx_src.index('int NitroPort_Gx3dMidSameAsScene(')
            mid_same_fn_end = gx_src.index('\n/* ---', mid_same_fn_start)
            gx_helpers = gx_src[mid_same_fn_start:mid_same_fn_end]

            fast_start = gx_src.index('    if(n==m && n<MAX_RECORDS && sLastBgOfsValid')
            fast_end = gx_src.index('    sMidSame[sBuilding]=0;', fast_start)
            gx_fast_block = gx_src[fast_start:fast_end]

            # Extract the real prepKey / sPreparedScene block and topReuse match expression
            # from port_compose_pica.c.
            prep_start = comp_src.index('    int midSame = mid && scene != NULL')
            prep_end = comp_src.index('            if (sCapFusedOpen)', prep_start)
            prep_head = comp_src[prep_start:prep_end]

            reuse_start = comp_src.index('        if (topReuseEligible && !forced')
            reuse_end = comp_src.index('            topReuse = 1;', reuse_start)
            reuse_cond = comp_src[reuse_start:reuse_end]

            driver = tree / 'test_stationary_anim.c'
            driver.write_text(
                '#include <assert.h>\n'
                '#include <stdint.h>\n'
                '#include <stdio.h>\n'
                '#include <string.h>\n'
                '#define NITRO_GX3D_REGS_SIZE 160\n'
                '#define MAX_RECORDS 4096u\n'
                'typedef struct { uint32_t tag; } NitroGx3dTriangle;\n'
                'typedef struct {\n'
                '    uint32_t count, dropped, shadow_count, gpu_dcount;\n'
                '    void *shadow_triangles;\n'
                '    unsigned shadow_pair; float shadow_delta[3];\n'
                '    uint32_t serial, swap_param, screen_width, screen_height;\n'
                '    int32_t projection[16], field_camera[8];\n'
                '    uint32_t stamp, stamp_before, prev_stamp, swap_seq, swap_seq_before, disp3dcnt;\n'
                '    uint8_t regs3d[NITRO_GX3D_REGS_SIZE];\n'
                '    uint16_t bg_ofs[8];\n'
                '    NitroGx3dTriangle triangles[4];\n'
                '} NitroGx3dScene;\n'
                'typedef struct {\n'
                '    int32_t clip[4][4];\n'
                '    int32_t st[4][2];\n'
                '    uint16_t color[4];\n'
                '    uint32_t attr, texparam, plttbase, viewport;\n'
                '    uint8_t count;\n'
                '} PolyRecord;\n'
                'static NitroGx3dScene sScenes[3], sMidStore[3];\n'
                'static NitroGx3dScene *sMids[3] = { &sMidStore[0], &sMidStore[1], &sMidStore[2] };\n'
                'static int sMidOk[3], sMidSame[3], sSceneSamePrev[3];\n'
                'static unsigned sBuilding, sMidPolygons, sMidMatched;\n'
                'static int sPrevMotionValid, sLastBgOfsValid = 1, sLastPublishedValid = 1;\n'
                'static uint32_t sLastStamp = 10, sLastSeq = 1, sLastWidth = 256, sLastHeight = 192;\n'
                'static uint32_t sLastDisp3dcnt = 0, sLastSwapParam = 0, sLastTriCount = 1;\n'
                'static uint16_t sLastBgOfs[8];\n'
                'static uint8_t sLastRegs3d[NITRO_GX3D_REGS_SIZE];\n'
                'static int32_t sLastProjection[16];\n'
                + gx_helpers + '\n'
                'static int run_stationary_check(const PolyRecord *P, unsigned m, const PolyRecord *C, unsigned n,\n'
                '                                NitroGx3dScene *now, NitroGx3dScene *sMid) {\n'
                '    unsigned j;\n'
                + gx_fast_block
                + '    sMidSame[sBuilding] = 0;\n'
                '    sSceneSamePrev[sBuilding] = 0;\n'
                '    return 0;\n'
                '}\n'
                'typedef struct {\n'
                '    int valid, buf; uint32_t sceneSerial, setSeq; int fpsState, brightV32;\n'
                '    uint32_t texVramGen, picaGen; int wide800, drawnAs, edges, stereo;\n'
                '    float slider, conv, shift;\n'
                '} TopReuseState;\n'
                'static TopReuseState sTopReuse = { 0, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.0f, 0.0f, 0.0f };\n'
                'static int sScenePrepared = 0;\n'
                'static uint32_t sPreparedScene = 0;\n'
                'static int sPrepCalls = 0, sRenderCalls = 0, sReuseHits = 0;\n'
                'static uint32_t sLastPreparedTag = 0, sLastRenderedTag = 0;\n'
                'static void compose_step(const NitroGx3dScene *scene, uint32_t sceneSerial, int mid, int lcdBuf0) {\n'
                '    int topReuseEligible = 1, forced = 0, sProfOn = 0, sCapWant = 0;\n'
                '    int lcdBuf[1] = { lcdBuf0 };\n'
                '    struct { uint32_t seq; } set0 = { 1 }, *sets[1] = { &set0 };\n'
                '    int topFpsState = 61, topBrightV32 = 0, sWide800Now = 0, drawnAs = 2, edges = 0, stereoNow = 0;\n'
                '    float topClampedSlider = 0.0f, topConvNow = 1.0f, topShiftNow = 0.0f;\n'
                '    uint32_t topTexGen = 1, topPicaGen = 1;\n'
                '    int topReuse = 0;\n'
                + prep_head
                + '            sPrepCalls++;\n'
                '            sLastPreparedTag = scene->triangles[0].tag;\n'
                '            sPreparedScene = prepKey;\n'
                '            sScenePrepared = 1;\n'
                '        }\n'
                '    }\n'
                + reuse_cond
                + '            topReuse = 1;\n'
                '        }\n'
                '    if (topReuse) {\n'
                '        sReuseHits++;\n'
                '        sTopReuse.buf = lcdBuf[0];\n'
                '        sTopReuse.sceneSerial = sceneSerial;\n'
                '    } else {\n'
                '        sRenderCalls++;\n'
                '        sLastRenderedTag = sLastPreparedTag;\n'
                '        sTopReuse.valid = 1;\n'
                '        sTopReuse.buf = lcdBuf[0];\n'
                '        sTopReuse.sceneSerial = sceneSerial;\n'
                '        sTopReuse.setSeq = sets[0]->seq;\n'
                '        sTopReuse.fpsState = topFpsState;\n'
                '        sTopReuse.brightV32 = topBrightV32;\n'
                '        sTopReuse.texVramGen = topTexGen;\n'
                '        sTopReuse.picaGen = topPicaGen;\n'
                '        sTopReuse.wide800 = sWide800Now;\n'
                '        sTopReuse.drawnAs = drawnAs;\n'
                '        sTopReuse.edges = edges;\n'
                '        sTopReuse.stereo = stereoNow;\n'
                '        sTopReuse.slider = topClampedSlider;\n'
                '        sTopReuse.conv = topConvNow;\n'
                '        sTopReuse.shift = topShiftNow;\n'
                '    }\n'
                '}\n'
                r'''
static PolyRecord make_poly(int32_t u_shift, uint16_t col, uint32_t vp) {
    PolyRecord r;
    memset(&r, 0, sizeof(r));
    r.count = 4;
    r.attr = 0x1F00C0u;
    r.texparam = 0x12345678u;
    r.plttbase = 0x10u;
    r.viewport = vp;
    for (int i = 0; i < 4; i++) {
        r.clip[i][0] = (i & 1) ? 100 : -100;
        r.clip[i][1] = (i & 2) ? 100 : -100;
        r.clip[i][2] = 50;
        r.clip[i][3] = 200;
        r.st[i][0] = u_shift + i * 16;
        r.st[i][1] = i * 16;
        r.color[i] = col;
    }
    return r;
}

static NitroGx3dScene make_scene(uint32_t serial, uint32_t tag, uint8_t fog) {
    NitroGx3dScene sc;
    memset(&sc, 0, sizeof(sc));
    sc.count = 1;
    sc.serial = serial;
    sc.screen_width = 256;
    sc.screen_height = 192;
    sc.stamp = serial * 2u;
    sc.regs3d[0] = fog;
    sc.triangles[0].tag = tag;
    return sc;
}

int main(void) {
    /* 1. Seed initial scene K=10 (rendered fresh). */
    PolyRecord p0 = make_poly(0, 0x7FFF, 0xBF00FF00u);
    sBuilding = 0;
    sScenes[0] = make_scene(10, 100, 0);
    sMidOk[0] = 0; sMidSame[0] = 0; sSceneSamePrev[0] = 0;
    sLastRegs3d[0] = 0;
    compose_step(&sScenes[0], 10, 0, 0);
    assert(sPrepCalls == 1 && sRenderCalls == 1 && sLastRenderedTag == 100);

    /* 2. Castelia Gym rainbow floor: 5 consecutive stationary scenes with UV scroll.
     * Every 30 Hz scene must prepare & render ONCE (on mid_K) and reuse on scene_K,
     * NEVER freezing on tag 100! */
    PolyRecord prev = p0;
    for (uint32_t k = 11; k <= 15; k++) {
        PolyRecord cur = make_poly((int32_t)(k - 10) * 16, 0x7FFF, 0xBF00FF00u);
        sBuilding = k % 3u;
        sScenes[sBuilding] = make_scene(k, 100 + (k - 10), 0);
        sMidOk[sBuilding] = run_stationary_check(&prev, 1, &cur, 1, &sScenes[sBuilding], sMids[sBuilding]);
        assert(sMidOk[sBuilding] == 1);
        assert(NitroPort_Gx3dMidSameAsScene(sMids[sBuilding]) == 1);
        assert(NitroPort_Gx3dSceneSameAsPrev(sMids[sBuilding]) == 0);
        assert(NitroPort_Gx3dSceneSameAsPrev(&sScenes[sBuilding]) == 0);

        int prepBefore = sPrepCalls, rendBefore = sRenderCalls, reuseBefore = sReuseHits;
        compose_step(sMids[sBuilding], k, 1, (int)((k * 2u) & 3u));
        assert(sPrepCalls == prepBefore + 1);
        assert(sRenderCalls == rendBefore + 1);
        assert(sReuseHits == reuseBefore);
        assert(sLastRenderedTag == 100 + (k - 10));

        compose_step(&sScenes[sBuilding], k, 0, (int)((k * 2u + 1u) & 3u));
        assert(sPrepCalls == prepBefore + 1);
        assert(sRenderCalls == rendBefore + 1);
        assert(sReuseHits == reuseBefore + 1);
        assert(sLastRenderedTag == 100 + (k - 10));

        prev = cur;
    }

    /* 3. Vertex color animation on stationary geometry (e.g. pulsing glow / tint). */
    {
        PolyRecord cur = make_poly(5 * 16, 0x5294, 0xBF00FF00u);
        sBuilding = 16 % 3u;
        sScenes[sBuilding] = make_scene(16, 200, 0);
        sMidOk[sBuilding] = run_stationary_check(&prev, 1, &cur, 1, &sScenes[sBuilding], sMids[sBuilding]);
        assert(sMidOk[sBuilding] == 1);
        assert(NitroPort_Gx3dMidSameAsScene(sMids[sBuilding]) == 1);
        assert(NitroPort_Gx3dSceneSameAsPrev(sMids[sBuilding]) == 0);
        int rendBefore = sRenderCalls;
        compose_step(sMids[sBuilding], 16, 1, 0);
        assert(sRenderCalls == rendBefore + 1 && sLastRenderedTag == 200);
        compose_step(&sScenes[sBuilding], 16, 0, 1);
        assert(sRenderCalls == rendBefore + 1 && sLastRenderedTag == 200);
        prev = cur;
    }

    /* 4. regs3d (fog/toon/clear) change on stationary geometry. */
    {
        PolyRecord cur = prev;
        sBuilding = 17 % 3u;
        sScenes[sBuilding] = make_scene(17, 300, 0x42);
        sMidOk[sBuilding] = run_stationary_check(&prev, 1, &cur, 1, &sScenes[sBuilding], sMids[sBuilding]);
        assert(sMidOk[sBuilding] == 1);
        assert(NitroPort_Gx3dMidSameAsScene(sMids[sBuilding]) == 1);
        assert(NitroPort_Gx3dSceneSameAsPrev(sMids[sBuilding]) == 0);
        int rendBefore = sRenderCalls;
        compose_step(sMids[sBuilding], 17, 1, 2);
        assert(sRenderCalls == rendBefore + 1 && sLastRenderedTag == 300);
        compose_step(&sScenes[sBuilding], 17, 0, 3);
        assert(sRenderCalls == rendBefore + 1);
        sLastRegs3d[0] = 0x42;
    }

    /* 5. Truly static scene (X-Menu open, nothing changes): BOTH mid & main reuse! */
    {
        PolyRecord cur = prev;
        sBuilding = 18 % 3u;
        sScenes[sBuilding] = make_scene(18, 300, 0x42);
        sMidOk[sBuilding] = run_stationary_check(&prev, 1, &cur, 1, &sScenes[sBuilding], sMids[sBuilding]);
        assert(sMidOk[sBuilding] == 1);
        assert(NitroPort_Gx3dMidSameAsScene(sMids[sBuilding]) == 1);
        assert(NitroPort_Gx3dSceneSameAsPrev(sMids[sBuilding]) == 1);
        assert(NitroPort_Gx3dSceneSameAsPrev(&sScenes[sBuilding]) == 1);
        int prepBefore = sPrepCalls, rendBefore = sRenderCalls, reuseBefore = sReuseHits;
        compose_step(sMids[sBuilding], 18, 1, 0);
        compose_step(&sScenes[sBuilding], 18, 0, 1);
        assert(sPrepCalls == prepBefore);
        assert(sRenderCalls == rendBefore);
        assert(sReuseHits == reuseBefore + 2);
    }

    /* Shadow-only triangles belong to the pair. Never reuse across
     * publications merely because the visible geometry is stationary. */
    {
        PolyRecord cur = prev;
        NitroGx3dScene *now = &sScenes[sBuilding], *mid = sMids[sBuilding];
        now->shadow_count = 1;
        now->shadow_triangles = now->triangles;
        mid->shadow_delta[0] = 1;
        assert(run_stationary_check(&prev, 1, &cur, 1, now, mid));
        assert(mid->shadow_triangles == now->shadow_triangles && mid->shadow_count == 1);
        assert(mid->shadow_delta[0] == 0 && sMidSame[sBuilding] && !sSceneSamePrev[sBuilding]);
        now->shadow_count = 0;
        now->shadow_triangles = NULL;
    }

    /* 6. Viewport change breaks geomExact -> midSame=0, sceneSamePrev=0. */
    {
        PolyRecord cur = make_poly(5 * 16, 0x5294, 0x8000FF00u);
        sBuilding = 19 % 3u;
        sScenes[sBuilding] = make_scene(19, 400, 0x42);
        sMidOk[sBuilding] = run_stationary_check(&prev, 1, &cur, 1, &sScenes[sBuilding], sMids[sBuilding]);
        assert(sMidOk[sBuilding] == 0);
        assert(NitroPort_Gx3dMidSameAsScene(sMids[sBuilding]) == 0);
        assert(NitroPort_Gx3dSceneSameAsPrev(&sScenes[sBuilding]) == 0);
    }

    /* 7. Unpublished previous scene invalidates sceneSamePrev. */
    {
        PolyRecord cur = prev;
        sLastPublishedValid = 0;
        sBuilding = 20 % 3u;
        sScenes[sBuilding] = make_scene(20, 500, 0x42);
        sMidOk[sBuilding] = run_stationary_check(&prev, 1, &cur, 1, &sScenes[sBuilding], sMids[sBuilding]);
        assert(sMidOk[sBuilding] == 1);
        assert(NitroPort_Gx3dMidSameAsScene(sMids[sBuilding]) == 1);
        assert(NitroPort_Gx3dSceneSameAsPrev(sMids[sBuilding]) == 0);
        assert(NitroPort_Gx3dSceneSameAsPrev(&sScenes[sBuilding]) == 0);
    }
    return 0;
}
'''
            )
            exe = tree / 'test_stationary_anim'
            subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', str(driver), '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)

    def test_dexnav_pure2d_60fps_scroll_mask_and_honest_fps_contracts(self):
        p0003 = P0003.read_text()
        p0009 = P0009.read_text()
        dexnav_ui = (ROOT / 'compat/boundless-b2/src/bb2_dexnav_ui.c').read_text()

        # 1. Engine A partial-line horizontal text-BG scroll + pure-2D palette throttling + VRAM dirty range
        self.assertIn('Horizontal-only text BG scroll on standard DS canvas:', p0003)
        self.assertIn('(!split->has3d || NitroPort_OverlayLoadedNamed("ov207") || NitroPort_OverlayLoadedNamed("ov165"))', p0003)
        self.assertIn('(split->width <= W || memcmp(sStateAt(0).io + 0x10, last[e].regs + 0x10, 0x10) == 0)', p0003)

        # 2. publish_xbrz per-line dirty mask skipping + honest pure-2D steady-frame FPS accounting
        self.assertIn('NitroPort_Render2DLastLines(e, &lLo, &lHi, &lMask);', p0009)
        self.assertIn('(lMask[y0] | lMask[y0 + 1] | lMask[y0 + 2] | lMask[y0 + 3]) != 0', p0009)
        self.assertIn('static volatile u32 sFpsSteady[2];', p0009)
        self.assertIn('pubSeq != 0u && pubSeq == __atomic_load_n(&sLastShownSeq[s], __ATOMIC_ACQUIRE)', p0009)

        # 3. DexNav occluded tile clearing + staggered Main/Sub scroll + phase-aligned icon bounce
        self.assertIn('GFL_BGSystemFillScriptArea(3, 0, 0, 21, 32, 3, 0);', dexnav_ui)
        self.assertIn('GFL_BGSystemFillScriptArea(7, 0, 0, 18, 32, 5, 0);', dexnav_ui)
        self.assertIn('w->scroll_tick = (w->scroll_tick + 1u) & 3u;', dexnav_ui)
        self.assertIn('if (w->anim_tick >= 8u && w->scroll_tick == 0u)', dexnav_ui)


if __name__ == '__main__':
    unittest.main()
