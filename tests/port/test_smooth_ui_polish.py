"""Smooth UI polish contracts: speech bubble, 60fps ribbon glide, filter_2d, and wide Dual-3D capture."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch
PORT = ROOT / '3ds_port'
PREPARE = ROOT / 'tools/port/prepare_project.py'


class SmoothUiPolishTests(unittest.TestCase):
    def test_prepare_registers_smooth_ui_and_wide_capture_patches(self):
        for rel in (
            'patches/port/0009-resident-pica200-compositor-and-3d.patch',
            'patches/pokebw2/0005-wide-field-menus-dialogue-and-banners.patch',
            'patches/pokebw2/0002-game-core-runtime-save-and-qol.patch',
            'patches/pokebw2/0003-wide-layout-header-and-options-menu.patch',
            'patches/port/0009-resident-pica200-compositor-and-3d.patch',
            'patches/port/0009-resident-pica200-compositor-and-3d.patch',
            'patches/port/0009-resident-pica200-compositor-and-3d.patch',
            'patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch',
        ):
            self.assertIn(rel, PATCHES)
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_port_wide_and_options_contracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            for rel in (
                'nitro/include/nitro_port_wide.h',
                'nitro/include/nitro_port_options.h',
                'nitro/include/nitro_port_gx3d.h',
                'nitro/include/nitro_port_render2d.h',
                'nitro/include/nitro_port_xbrz.h',
                'nitro/src/port_wide.c',
                'nitro/src/port_options.c',
                'nitro/src/port_xbrz.c',
            ):
                dst = tree / 'port' / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes((PORT / rel).read_bytes())

            for patch in PATCHES:
                if not patch.startswith('patches/port/'):
                    continue
                text = (ROOT / patch).read_text()
                targets = (
                    'port/nitro/include/nitro_port_wide.h',
                    'port/nitro/include/nitro_port_options.h',
                    'port/nitro/include/nitro_port_xbrz.h',
                    'port/nitro/src/port_wide.c',
                    'port/nitro/src/port_options.c',
                    'port/nitro/src/port_xbrz.c',
                )
                for target in targets:
                    if f'b/{target}' in text:
                        apply_patch(tree, ROOT / patch, include=target)

            driver = tree / 'driver.c'
            driver.write_text(r'''
#include <assert.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "nitro_port_options.h"
#include "nitro_port_wide.h"
#include "nitro_port_xbrz.h"

void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
int NitroPort_OverlayLoadedNamed(const char *name) { (void)name; return 0; }
int NitroPort_FieldOverlayLoaded(void) { return 0; }
int NitroPort_BattleOverlayLoaded(void) { return 0; }
uint32_t NitroPort_OverlaySerial(void) { return 1; }
uint32_t NitroPort_Gx3dSwapsMade(void) { return 0; }
uint32_t NitroPort_Gx3dStamp(void) { return 0; }
int NitroPort_Gx3dWideView(void) { return 320; }
int NitroPort_EngineAOnTop(void) { return 1; }
void NitroPort_Gx3dRequestWideView(int w) { (void)w; }

int main(void) {
    /* 1. filter_2d (5 values, default 4 xbrz), filter_3d (5 values, default 4 xbrz-smooth), sprite_style (2 values, default 0 smooth). */
    assert(NitroPort_OptionValues(NITRO_OPT_FILTER_2D) == 5);
    assert(NitroPort_Option(NITRO_OPT_FILTER_2D) == 4);
    assert(NitroPort_OptionValues(NITRO_OPT_FILTER_3D) == 5);
    assert(NitroPort_Option(NITRO_OPT_FILTER_3D) == 4);
    assert(NitroPort_OptionValues(NITRO_OPT_SPRITE_STYLE) == 2);
    assert(NitroPort_Option(NITRO_OPT_SPRITE_STYLE) == 0);
    NitroPort_OptionSet(NITRO_OPT_FILTER_2D, 2);
    assert(NitroPort_Option(NITRO_OPT_FILTER_2D) == 2);
    NitroPort_OptionSet(NITRO_OPT_FILTER_3D, 0);
    assert(NitroPort_Option(NITRO_OPT_FILTER_3D) == 0);

    /* 2. Smooth speech bubble lifecycle + DISPCNT gating. */
    int dummyWin = 0;
    NitroSpeechBubbleState sb;
    assert(NitroPort_SpeechBubbleGet(0, 0, &sb) == 0);
    NitroPort_SpeechBubbleSet(&dummyWin, 2, 1, 19, 30, 4, 1, 152, 168);
    assert(NitroPort_SpeechBubbleGet(0, 0x00010400u, &sb) == 1); /* BG2 enabled */
    assert(sb.tailSide == 1 && sb.notchX0 == 152 && sb.notchX1 == 168);
    assert(NitroPort_SpeechBubbleGet(0, 0x00010100u, &sb) == 0); /* BG2 disabled */
    assert(NitroPort_SpeechBubbleGet(1, 0x00010400u, &sb) == 0); /* wrong engine */
    NitroPort_SpeechBubbleClear(&dummyWin);
    assert(NitroPort_SpeechBubbleGet(0, 0x00010400u, &sb) == 0);

    /* 2b. Unified tail tip + opening animation + spiky/bumpy style & shake offset tracking. */
    NitroPort_SpeechBubbleUpdateTailEx(&dummyWin, 2, 1, 19, 30, 4, 1, 208, 224, 218, 66, 2, 8, 1, -8);
    assert(NitroPort_SpeechBubbleGet(0, 0x00010400u, &sb) == 1);
    assert(sb.hasTip == 1 && sb.tipX == 218 && sb.tipY == 66 && sb.openNum == 2 && sb.openDen == 8);
    assert(sb.style == 1 && sb.yOff == -8);
    NitroPort_SpeechBubbleUpdateTail(&dummyWin, 2, 1, 19, 30, 4, 1, 208, 224, 218, 66, 5, 8);
    assert(NitroPort_SpeechBubbleGet(0, 0x00010400u, &sb) == 1);
    assert(sb.prevOpenNum == 2 && sb.openNum == 5 && sb.style == 0 && sb.yOff == 0);
    NitroPort_SpeechBubbleSetStyle(&dummyWin, 2, 1, 1, 30, 4, 2, 152, 168, 2);
    assert(NitroPort_SpeechBubbleGet(0, 0x00010400u, &sb) == 1);
    assert(sb.style == 2 && sb.tailSide == 2);
    NitroPort_SpeechBubbleClear(&dummyWin);

    /* 3. Route ribbon 60fps previous/current offset tracking. */
    uint16_t dummyTex[NITRO_PLACE_RIBBON_TEX_W * NITRO_PLACE_RIBBON_TEX_H];
    memset(dummyTex, 0xFF, sizeof(dummyTex));
    NitroPort_PlaceRibbonSetActive(1);
    NitroPort_PlaceRibbonPublishTex(dummyTex, 0x12345678u);
    NitroPort_PlaceRibbonSetTop(1, -24);
    assert(NitroPort_PlaceRibbonMoving() == 0); /* first frame has no prev */
    NitroPort_PlaceRibbonSetTop(-1, -18);
    assert(NitroPort_PlaceRibbonMoving() == 1);
    NitroPlaceRibbonState snap;
    int changed = 0;
    assert(NitroPort_PlaceRibbonSnapshot(&snap, 0, &changed) == 1);
    assert(snap.topHasPrev == 1 && snap.prevTopOffY == -24 && snap.topOffY == -18);
    NitroPort_PlaceRibbonSetTop(-1, -18);
    assert(NitroPort_PlaceRibbonMoving() == 0); /* settled */
    NitroPort_PlaceRibbonSetActive(0);

    /* 4. Dual-3D top capture bank state + opening FMV cinema crop state. */
    assert(NitroPort_Dual3DTopBank() == -1);
    NitroPort_SetDual3DTopBank(3);
    assert(NitroPort_Dual3DTopBank() == 3);
    NitroPort_SetDual3DTopBank(-1);
    assert(NitroPort_Dual3DTopBank() == -1);
    {
        int cTop = -1, cBot = -1;
        assert(NitroPort_WideCinemaCrop(&cTop, &cBot) == 0);
        NitroPort_SetWideCinemaCrop(16, 176);
        assert(NitroPort_WideCinemaCrop(&cTop, &cBot) == 1);
        assert(cTop == 16 && cBot == 176);
        NitroPort_SetWideCinemaCrop(0, 0);
        assert(NitroPort_WideCinemaCrop(&cTop, &cBot) == 0);
    }

    /* 5. Hybrid Catmull-Rom + xBRZ + Stroke-Safe FXAA:
     *    - Smooths dark low-contrast curves (e.g. C-Gear rings) without 2x2 nearest blocks.
     *    - Preserves crisp 1px high-contrast text ridges & transparent alpha=0 boundaries. */
    {
        enum { TW = 32, TH = 32 };
        uint32_t src[TW * TH];
        uint8_t info[TW * TH];
        uint32_t mid[(TW * 2) * (TH * 2)];
        uint32_t dst[(TW * 2) * (TH * 2)];
        int x, y;
        /* 5a. Dark shallow 4:1 ring curve (adjacent contrast ~18 < xBRZ's 30 tolerance) */
        for (y = 0; y < TH; y++) {
            for (x = 0; x < TW; x++) {
                int cx = 14 + (y / 4);
                int d = x - cx;
                int v = (d == 0) ? 56 : (d == -1 || d == 1) ? 34 : 16;
                src[y * TW + x] = ((uint32_t)v << 24) | ((uint32_t)v << 16) | ((uint32_t)(v + 6) << 8) | 0xFFu;
            }
        }
        memset(info, 0, sizeof(info));
        NitroPort_Xbrz2xCorners(src, TW, TH, NITRO_XBRZ_CLAMP, NITRO_XBRZ_CLAMP, 0, info, 0, TH);
        NitroPort_Xbrz2xHybridBlend(src, TW, TH, NITRO_XBRZ_CLAMP, NITRO_XBRZ_CLAMP, info, mid, 0, TH);
        NitroPort_Xbrz2xFxaaRows(mid, dst, TW * 2, TH * 2, 0, TH * 2);
        /* Verify 2x subpixels at a step transition are smoothly interpolated, not raw identical 2x2 blocks */
        {
            int nonIdentical = 0;
            for (y = 4; y < TH - 4; y++) {
                int cx = 14 + (y / 4);
                uint32_t p00 = dst[(2 * y) * (TW * 2) + (2 * cx)];
                uint32_t p01 = dst[(2 * y) * (TW * 2) + (2 * cx + 1)];
                uint32_t p10 = dst[(2 * y + 1) * (TW * 2) + (2 * cx)];
                uint32_t p11 = dst[(2 * y + 1) * (TW * 2) + (2 * cx + 1)];
                if (p00 != p01 || p00 != p10 || p00 != p11) nonIdentical++;
            }
            assert(nonIdentical >= (TH - 8) / 2);
        }
        /* 5b. High-contrast 1px text ridge + transparent alpha=0 guard */
        for (y = 0; y < TH; y++) {
            for (x = 0; x < TW; x++) {
                if (y >= 20) {
                    src[y * TW + x] = (x == 16) ? 0xFFFFFFFFu : 0x00000000u; /* transparent cutout */
                } else {
                    src[y * TW + x] = (x == 16) ? 0xFFFFFFFFu : 0x101010FFu; /* 1px white vertical glyph stroke */
                }
            }
        }
        memset(info, 0, sizeof(info));
        NitroPort_Xbrz2xCorners(src, TW, TH, NITRO_XBRZ_CLAMP, NITRO_XBRZ_CLAMP, 0, info, 0, TH);
        NitroPort_Xbrz2xHybridBlend(src, TW, TH, NITRO_XBRZ_CLAMP, NITRO_XBRZ_CLAMP, info, mid, 0, TH);
        NitroPort_Xbrz2xFxaaRows(mid, dst, TW * 2, TH * 2, 0, TH * 2);
        /* Crisp 1px white stroke remains pure white */
        assert((dst[(2 * 10) * (TW * 2) + (2 * 16)] >> 24) >= 240u);
        /* Transparent pixels remain alpha == 0 (no bicubic/FXAA halo bleed) */
        assert((dst[(2 * 25) * (TW * 2) + (2 * 14)] & 0xFFu) == 0u);
    }

    printf("smooth_ui_polish_ok\n");
    return 0;
}
''')
            binary = tree / 'test_smooth_ui'
            subprocess.run([
                'cc', '-std=c99', '-Wall', '-Wextra', '-Werror', '-O2',
                '-I' + str(tree / 'port/nitro/include'),
                str(tree / 'port/nitro/src/port_wide.c'),
                str(tree / 'port/nitro/src/port_options.c'),
                str(tree / 'port/nitro/src/port_xbrz.c'),
                str(driver),
                '-lm',
                '-o', str(binary),
            ], check=True)
            out = subprocess.run([str(binary)], check=True, capture_output=True, text=True).stdout
            self.assertIn('smooth_ui_polish_ok', out)


if __name__ == '__main__':
    unittest.main()
