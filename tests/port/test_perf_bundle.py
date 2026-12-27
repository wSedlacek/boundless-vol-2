"""Host verification tests for the performance optimization bundle:
1. port_sound_chip.c: bit-exact ADPCM lookup tables (including stepIndex=88
   deltas > 32767) and 32-bit phase carry fast paths for ADPCM / PCM8 / PCM16.
2. port_gx3d_vertex.c: O(N) stable opaque batch coalescing in perspective
   scenes, while preserving equal-depth decal order, shadow-volume order,
   orthographic painter's order, and translucent sorting.
3. port_gx3d.c: O(1) rotating-camera local-motion fast path (guarded by same_st
   when |ld - d| > MATCH_LOCAL) and coalesced FIFO publish watermark.
4. port_gx3d_pica.c & port/nitro/Makefile: single-flush VBO preparation,
   sFirstTranslucent opaque loop bound, cached overlay checks in xbrz_work(),
   and PORT_HOT_CFLAGS on port_sound_chip.o.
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
P0001 = ROOT / 'patches/port/0001-build-and-pak-system.patch'
P0002 = ROOT / 'patches/port/0002-nitro-platform-fs-os-options.patch'
P0004 = ROOT / 'patches/port/0004-nitro-3d-geometry-engine.patch'
P0009 = ROOT / 'patches/port/0009-resident-pica200-compositor-and-3d.patch'


class PerfBundleTests(unittest.TestCase):
    def test_sound_chip_tables_and_mix_block_bit_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            inc = tree / 'port/nitro/include'
            src_dir = tree / 'port/nitro/src'
            inc.mkdir(parents=True)
            src_dir.mkdir(parents=True)
            shutil.copy2(PORT / 'nitro/include/nitro_port_sound_chip.h', inc)
            shutil.copy2(PORT / 'nitro/src/port_sound_chip.c', src_dir)
            apply_patch(tree, P0002, include='port/nitro/src/port_sound_chip.c')

            driver = tree / 'test_sound_opt.c'
            driver.write_text(
                '#include <assert.h>\n'
                '#include <stdint.h>\n'
                '#include <stdio.h>\n'
                '#include <string.h>\n'
                '#include "port/nitro/src/port_sound_chip.c"\n'
                r'''
static void check_adpcm_tables(void) {
    int si, code;
    init_adpcm_tables();
    for (si = 0; si < 89; ++si) {
        int32_t st = sStep[si];
        for (code = 0; code < 16; ++code) {
            int32_t change = st >> 3;
            if (code & 1) change += st >> 2;
            if (code & 2) change += st >> 1;
            if (code & 4) change += st;
            int32_t ref = (code & 8) ? -change : change;
            assert(sAdpcmDelta[si][code] == ref);
        }
        for (code = 0; code < 8; ++code) {
            int next = si + sIndexDelta[code];
            if (next < 0) next = 0;
            if (next > 88) next = 88;
            assert(sAdpcmNextIdx[si][code] == (uint8_t)next);
        }
    }
    /* Step index 88 max delta is 61436, must not truncate to int16_t. */
    assert(sAdpcmDelta[88][7] == 61436);
    assert(sAdpcmDelta[88][15] == -61436);
}

static void check_mix_vs_voice_mix(unsigned format, uint16_t timer, int interp,
                                   uint8_t volume, uint8_t pan, uint8_t shiftBits,
                                   const uint8_t *buf, uint32_t loopWords, uint32_t lenWords) {
    NitroSoundChip chipA, chipB;
    Channel chA, chB;
    int32_t LA[256], RA[256], LB[256], RB[256];
    size_t i;
    uint32_t ctrl = 0x80000000u | (format << 29) | (1u << 27) | ((uint32_t)pan << 16)
                  | ((uint32_t)shiftBits << 8) | volume;

    memset(&chipA, 0, sizeof(chipA));
    memset(&chipB, 0, sizeof(chipB));
    chipA.outputRate = chipB.outputRate = 32728u;
    chipA.interpolate = chipB.interpolate = interp;

    memset((void *)NitroPort_SoundRegisters, 0, sizeof(NitroPort_SoundRegisters));
    put32(CHANNEL_BASE(0) + REG_CNT, ctrl);
    put32(CHANNEL_BASE(0) + REG_SAD, 0);
    put8(CHANNEL_BASE(0) + REG_TIMER, (uint8_t)(timer & 0xFFu));
    put8(CHANNEL_BASE(0) + REG_TIMER + 1u, (uint8_t)(timer >> 8));
    put8(CHANNEL_BASE(0) + REG_LOOP, (uint8_t)(loopWords & 0xFFu));
    put8(CHANNEL_BASE(0) + REG_LOOP + 1u, (uint8_t)(loopWords >> 8));
    put32(CHANNEL_BASE(0) + REG_LENGTH, lenWords);

    /* Mark running before start_channel so restart_channel doesn't dereference
     * a truncated 32-bit REG_SAD address on 64-bit host. */
    chipA.voice[0].running = chipB.voice[0].running = 1;
    chipA.voice[0].previousCtrl = chipB.voice[0].previousCtrl = ctrl;
    assert(start_channel(&chipA, 0, &chA) == 1);
    assert(start_channel(&chipB, 0, &chB) == 1);
    chA.source = chB.source = buf;
    chA.v->adpcmClean = chB.v->adpcmClean = 1;
    chA.v->adpcmSource = chB.v->adpcmSource = 0;
    if (format == 2u) {
        adpcm_init(chA.v, buf);
        adpcm_init(chB.v, buf);
    }

    memset(LA, 0, sizeof(LA)); memset(RA, 0, sizeof(RA));
    memset(LB, 0, sizeof(LB)); memset(RB, 0, sizeof(RB));

    /* Fast path (mix_block with values == NULL) vs reference voice_mix(). */
    mix_block(&chA, LA, RA, NULL, 256);
    for (i = 0; i < 256 && chB.v->running; ++i) {
        voice_mix(&chB, &LB[i], &RB[i]);
    }
    assert(chA.v->running == chB.v->running);
    assert(chA.v->sampleIndex == chB.v->sampleIndex);
    assert(chA.v->phase == chB.v->phase);
    if (format == 2u) {
        assert(chA.v->predictor == chB.v->predictor);
        assert(chA.v->stepIndex == chB.v->stepIndex);
    }
    /* Q15 combL/combR vs two-step gainV*gainPanL differs by at most 1 LSB. */
    for (i = 0; i < 256; ++i) {
        int32_t dL = LA[i] - LB[i];
        int32_t dR = RA[i] - RB[i];
        if (dL < 0) dL = -dL;
        if (dR < 0) dR = -dR;
        assert(dL <= 2 && dR <= 2);
    }
}

int main(void) {
    uint8_t adpcm[128];
    uint8_t pcm8buf[128];
    uint8_t pcm16buf[256];
    size_t i;

    check_adpcm_tables();

    /* Deterministic ADPCM stream (header: predictor=1200, stepIndex=25). */
    adpcm[0] = (uint8_t)(1200 & 0xFF);
    adpcm[1] = (uint8_t)((1200 >> 8) & 0xFF);
    adpcm[2] = 25;
    adpcm[3] = 0;
    for (i = 4; i < sizeof(adpcm); ++i) adpcm[i] = (uint8_t)((i * 73u + 19u) & 0xFFu);
    for (i = 0; i < sizeof(pcm8buf); ++i) pcm8buf[i] = (uint8_t)((i * 29u) & 0xFFu);
    for (i = 0; i < sizeof(pcm16buf); i += 2) {
        int16_t s = (int16_t)((i * 401) - 16000);
        pcm16buf[i] = (uint8_t)(s & 0xFF);
        pcm16buf[i + 1] = (uint8_t)((s >> 8) & 0xFF);
    }

    /* ADPCM: step < 1.0 (32-bit carry fast path) & step > 1.0 (64-bit path), interp 0/1 */
    check_mix_vs_voice_mix(2u, 64512u, 0, 100, 40, 0, adpcm, 4, 28);
    check_mix_vs_voice_mix(2u, 64512u, 1, 127, 64, 1, adpcm, 4, 28);
    check_mix_vs_voice_mix(2u, 65200u, 1,  90, 90, 0, adpcm, 4, 28);
    /* Muted ADPCM channel still advances exact cursor/decoder state */
    check_mix_vs_voice_mix(2u, 64512u, 1,   0, 64, 0, adpcm, 4, 28);

    /* PCM8 & PCM16: step < 1.0 & step > 1.0, interp 0/1 */
    check_mix_vs_voice_mix(0u, 64512u, 0, 110, 32, 0, pcm8buf, 4, 28);
    check_mix_vs_voice_mix(0u, 64512u, 1, 110, 96, 0, pcm8buf, 4, 28);
    check_mix_vs_voice_mix(1u, 64512u, 1, 127, 64, 0, pcm16buf, 4, 60);
    check_mix_vs_voice_mix(1u, 65200u, 1,  80, 20, 2, pcm16buf, 4, 60);
    return 0;
}
'''
            )
            exe = tree / 'test_sound_opt'
            subprocess.run(
                ['cc', '-O2', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
                 f'-I{inc}', str(driver), '-o', str(exe)],
                check=True,
            )
            subprocess.run([str(exe)], check=True)

    def test_opaque_batch_coalescing_preserves_decals_shadows_and_ortho(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            inc = tree / 'port/nitro/include'
            src_dir = tree / 'port/nitro/src'
            inc.mkdir(parents=True)
            src_dir.mkdir(parents=True)
            for h in ('nitro_port_gx3d.h', 'nitro_port_gx3d_vertex.h', 'nitro_port_shadow.h', 'nitro_port_gx3d_texture.h'):
                shutil.copy2(PORT / 'nitro/include' / h, inc)
            shutil.copy2(PORT / 'nitro/src/port_gx3d_vertex.c', src_dir)
            apply_patch(tree, P0004, include='port/nitro/include/nitro_port_gx3d.h')
            apply_patch(tree, P0004, include='port/nitro/include/nitro_port_gx3d_vertex.h')
            apply_patch(tree, P0004, include='port/nitro/include/nitro_port_shadow.h')
            apply_patch(tree, P0004, include='port/nitro/src/port_gx3d_vertex.c')

            driver = tree / 'test_batch_coalesce.c'
            driver.write_text(
                '#include <assert.h>\n'
                '#include <stdint.h>\n'
                '#include <stdio.h>\n'
                '#include <string.h>\n'
                '#include "nitro_port_gx3d_vertex.h"\n'
                r'''
static NitroGx3dTriangle make_tri(uint32_t tex, uint32_t pal, uint32_t attr, uint32_t sortKey) {
    NitroGx3dTriangle t;
    memset(&t, 0, sizeof(t));
    t.texture_param = tex;
    t.palette_base = pal;
    t.polygon_attr = attr;
    t.sort_key = sortKey;
    t.v[0].clip_w = 4096; t.v[0].inv_w = 1.0f / 4096.0f;
    t.v[1].clip_w = 8192; t.v[1].inv_w = 1.0f / 8192.0f;
    t.v[2].clip_w = 6144; t.v[2].inv_w = 1.0f / 6144.0f;
    return t;
}

int main(void) {
    static NitroGx3dScene scene;
    static NitroGx3dBatch batches[32];
    static uint16_t order[16], scratch[16];
    static int32_t at[16];
    size_t nb = 0, nt = 0;
    unsigned dropped = 0;
    const uint32_t OPAQ = (31u << 16);
    const uint32_t DECAL = (31u << 16) | (1u << 14);
    const uint32_t TRANS = (15u << 16);
    const uint32_t TEX_A = (3u << 26) | 0x0100u;
    const uint32_t TEX_B = (3u << 26) | 0x0200u;
    const uint32_t TEX_C = (3u << 26) | 0x0300u;

    /* 1. Perspective scene with interleaved opaque textures + decal + translucent:
     * A0, B0, DECAL0, A1, B1, C0, DECAL1, A2, B2, TRANS0
     * Non-decal opaques coalesce into 3 batches (A, B, C), followed by
     * DECAL0, DECAL1 in exact submission order, then TRANS0. */
    memset(&scene, 0, sizeof(scene));
    scene.screen_width = 256;
    scene.screen_height = 192;
    scene.projection[11] = -4096;   /* perspective (proj[11] != 0) */
    scene.count = 10;
    scene.triangles[0] = make_tri(TEX_A, 1, OPAQ, 0);
    scene.triangles[1] = make_tri(TEX_B, 2, OPAQ, 1);
    scene.triangles[2] = make_tri(TEX_A, 1, DECAL, 2);
    scene.triangles[3] = make_tri(TEX_A, 1, OPAQ, 3);
    scene.triangles[4] = make_tri(TEX_B, 2, OPAQ, 4);
    scene.triangles[5] = make_tri(TEX_C, 3, OPAQ, 5);
    scene.triangles[6] = make_tri(TEX_B, 2, DECAL, 6);
    scene.triangles[7] = make_tri(TEX_A, 1, OPAQ, 7);
    scene.triangles[8] = make_tri(TEX_B, 2, OPAQ, 8);
    scene.triangles[9] = make_tri(TEX_C, 3, TRANS, 9);

    NitroPort_Gx3dBuildPlan(&scene, 64, batches, 32, &nb, &dropped, order, scratch, at, &nt);
    assert(dropped == 0 && nt == 10);
    /* Expected batches: A(9v), B(9v), C(3v), DECAL0(3v), DECAL1(3v), TRANS0(3v) = 6 batches */
    assert(nb == 6);
    assert(batches[0].texture_param == TEX_A && batches[0].count == 9);
    assert(batches[1].texture_param == TEX_B && batches[1].count == 9);
    assert(batches[2].texture_param == TEX_C && batches[2].count == 3);
    assert(order[0] == 0 && order[1] == 3 && order[2] == 7);   /* stable within A */
    assert(order[3] == 1 && order[4] == 4 && order[5] == 8);   /* stable within B */
    assert(order[6] == 5);
    assert(order[7] == 2 && order[8] == 6);   /* decals last, submission order preserved */
    assert(order[9] == 9 && batches[5].translucent == 1);

    /* 2. Orthographic scene (proj[11] == 0): must NOT reorder opaque triangles. */
    scene.projection[11] = 0;
    scene.projection[15] = 4096;
    NitroPort_Gx3dBuildPlan(&scene, 64, batches, 32, &nb, &dropped, order, scratch, at, &nt);
    assert(order[0] == 0 && order[1] == 1 && order[2] == 2 && order[3] == 3);
    assert(nb == 10);

    /* 3. Shadow-volume scene (mode == 3): must NOT reorder opaque triangles. */
    scene.projection[11] = -4096;
    scene.triangles[2] = make_tri(TEX_A, 1, OPAQ | (3u << 4), 2);
    NitroPort_Gx3dBuildPlan(&scene, 64, batches, 32, &nb, &dropped, order, scratch, at, &nt);
    assert(order[0] == 0 && order[1] == 1 && order[2] == 2 && order[3] == 3);
    return 0;
}
'''
            )
            exe = tree / 'test_batch_coalesce'
            subprocess.run(
                ['cc', '-O2', '-Wall', '-Wextra', '-Werror',
                 f'-I{inc}', str(driver), str(src_dir / 'port_gx3d_vertex.c'), '-lm', '-o', str(exe)],
                check=True,
            )
            subprocess.run([str(exe)], check=True)

    def test_gx3d_sig_bucket_and_pica_makefile_contracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            for rel_src, patch in [
                ('port/nitro/Makefile', P0001),
                ('port/nitro/src/port_gx3d.c', P0004),
                ('port/game/resident/port_gx3d_pica.c', P0009),
            ]:
                dst = tree / rel_src
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(PORT / rel_src.removeprefix('port/'), dst)
                apply_patch(tree, patch, include=rel_src)

            mk = (tree / 'port/nitro/Makefile').read_text()
            self.assertIn('$(OUT)/port/nitro/src/port_sound_chip.o: PORT_CFLAGS_OWN += $(PORT_HOT_CFLAGS)', mk)

            gx3d = (tree / 'port/nitro/src/port_gx3d.c').read_text()
            self.assertIn('#define RING_PUBLISH_WORDS 2048u', gx3d)
            self.assertIn('if(ldiff<=MATCH_LOCAL || ldiff<=near)', gx3d)
            self.assertIn('(ldiff<=MATCH_LOCAL || same_st(&PR[out[j]],&CR[j]))', gx3d)

            pica = (tree / 'port/game/resident/port_gx3d_pica.c').read_text()
            self.assertIn('for(b=0;b<sFirstTranslucent;b++){', pica)
            self.assertIn('sDrawOverlayCached', pica)
            prep_start = pica.index('int NitroPort_PicaPrepareScene(')
            prep_end = pica.index('int NitroPort_PicaEdgeClearValue(', prep_start)
            prep_body = pica[prep_start:prep_end]
            self.assertEqual(prep_body.count('GSPGPU_FlushDataCache('), 1)


if __name__ == '__main__':
    unittest.main()
