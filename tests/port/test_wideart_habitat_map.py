"""Production-C verification of built-in zero-ROM-pixel WideArt for Unova Pokédex Habitat map."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SRC_WIDEART = ROOT / '3ds_port' / 'nitro' / 'src' / 'port_wideart.c'
PORT_INC = ROOT / '3ds_port' / 'nitro' / 'include'
PATCH_RENDER2D = ROOT / 'patches' / 'port' / '0003-nitro-2d-renderer-and-upscaling.patch'
PATCH_WIDEART = ROOT / 'patches' / 'port' / '0005-widescreen-layout-and-wideart.patch'

HARNESS_C = r'''
#include <nitro_port_wideart.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
int NitroPort_EngineAOnTop(void) { return 0; }
const char *NitroPort_WidePictureName(int picture) { (void)picture; return NULL; }
int NitroPort_WideScreenExtra(void) { return 32; }
int NitroPort_WideLayout(int e, void *p, int n) { (void)e; (void)p; (void)n; return 0; }
void NitroPort_Render2DSplit(int e, void *o, void *s) { (void)e; (void)o; (void)s; }
int NitroPort_Render2DLayer(int e, int b, void *o, int w, int x, int l, void *k, int *h, int *v, int *m, int *mh) {
    (void)e;(void)b;(void)o;(void)w;(void)x;(void)l;(void)k;(void)h;(void)v;(void)m;(void)mh; return 0;
}
int NitroPort_Render2DObjGroups(int e, void *g, int n) { (void)e;(void)g;(void)n; return 0; }
int NitroPort_Render2DObjLayer(int e, uint64_t k, void *o, int w, int x) { (void)e;(void)k;(void)o;(void)w;(void)x; return 0; }
int NitroPort_Render2DPictures(int e, void *p, int n) { (void)e;(void)p;(void)n; return 0; }

int main(void) {
    int count = 0;
    const NitroWideArtFile *files = NitroPort_WideArtBuiltIn(&count);
    if (!files || count < 1) {
        fprintf(stderr, "Expected built-in wideart files, got count=%d\n", count);
        return 1;
    }
    int found = 0;
    for (int i = 0; i < count; i++) {
        if (strcmp(files[i].name, "d894373b44ce1b3d_0_232.png") == 0) {
            found = 1;
        }
    }
    if (!found) {
        fprintf(stderr, "Missing d894373b44ce1b3d_0_232.png in NitroPort_WideArtBuiltIn\n");
        return 2;
    }
    /* Must load built-ins even when SD directory does not exist (standalone CIA). */
    int loaded = NitroPort_WideArtLoad("/nonexistent/wideart/path");
    if (loaded < 1) {
        fprintf(stderr, "NitroPort_WideArtLoad returned %d\n", loaded);
        return 3;
    }
    /* Match both raw (-24 & 0x1FF) = 488 and wrapped 232 with exact-scroll maxH=1, maxV=1. */
    const uint64_t key = 0xd894373b44ce1b3dULL;
    const int scrolls[2] = { 488, 232 };
    const uint16_t *px = NULL;
    for (int s = 0; s < 2; s++) {
        int hofs = -1, vofs = -1, full = -1;
        px = NitroPort_WideArtFindNear(key, 0, scrolls[s], 256, 256, 1, 1, &hofs, &vofs, &full);
        if (!px) {
            fprintf(stderr, "NitroPort_WideArtFindNear failed for curV=%d\n", scrolls[s]);
            return 4;
        }
        if (hofs != 0 || vofs != 232 || full != 0) {
            fprintf(stderr, "Unexpected metadata h=%d v=%d full=%d\n", hofs, vofs, full);
            return 5;
        }
    }
    const uint8_t *rows = NitroPort_WideArtRows(px);
    if (!rows) {
        fprintf(stderr, "NitroPort_WideArtRows returned NULL\n");
        return 6;
    }
    int side_count = 0;
    for (int ay = 0; ay < NITRO_WIDE_ART_H; ay++) {
        if (ay < 24 && rows[ay] != 0) {
            fprintf(stderr, "Header row ay=%d should be unused\n", ay);
            return 7;
        }
        if (ay >= 24 && rows[ay] == 0) {
            fprintf(stderr, "Map row ay=%d should be used\n", ay);
            return 8;
        }
        for (int ax = 0; ax < NITRO_WIDE_ART_W; ax++) {
            uint16_t c = px[ay * NITRO_WIDE_ART_W + ax];
            int in_side = (ay >= 24) && (ax < 32 || ax >= 288);
            if (!in_side) {
                if (c != 0) {
                    fprintf(stderr, "Non-transparent pixel outside side bands at (%d,%d): 0x%04x\n", ax, ay, c);
                    return 9;
                }
                continue;
            }
            /* Zero-ROM-pixel invariant: EVERY side-band pixel must be NITRO_WIDE_ART_GAME. */
            if (!NitroPort_WideArtIsGame(c)) {
                fprintf(stderr, "ROM RGB pixel forbidden at (%d,%d): 0x%04x\n", ax, ay, c);
                return 10;
            }
            int dx = NitroPort_WideArtGameDx(c);
            int dy = NitroPort_WideArtGameDy(c);
            int sx = ax - dx;
            int sy = ay - dy;
            if (sx < 32 || sx >= 288 || sy < 24 || sy >= 192) {
                fprintf(stderr, "Out-of-map sample at (%d,%d): dx=%d dy=%d -> (%d,%d)\n",
                        ax, ay, dx, dy, sx, sy);
                return 11;
            }
            side_count++;
        }
    }
    if (side_count != 64 * 168) {
        fprintf(stderr, "Expected %d side pixels, got %d\n", 64 * 168, side_count);
        return 12;
    }
    printf("OK side_pixels=%d\n", side_count);
    return 0;
}
'''


class WideArtHabitatMapTest(unittest.TestCase):
    def test_builtin_unova_habitat_map_zero_rom_pixels_and_lookup(self):
        self.assertTrue(SRC_WIDEART.exists(), f'Missing {SRC_WIDEART}')
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            nitro_dir = td_path / 'port' / 'nitro'
            shutil.copytree(ROOT / '3ds_port' / 'nitro', nitro_dir)
            inc_dir = nitro_dir / 'include'
            wideart = nitro_dir / 'src' / 'port_wideart.c'
            subprocess.run(
                ['git', 'apply', '--include', 'port/nitro/include/nitro_port_render2d.h',
                 str(PATCH_RENDER2D)],
                check=True,
                cwd=td_path,
            )
            subprocess.run(
                ['git', 'apply', '--include', 'port/nitro/src/port_wideart.c',
                 '--include', 'port/nitro/include/nitro_port_wideart.h',
                 str(PATCH_WIDEART)],
                check=True,
                cwd=td_path,
            )
            harness = td_path / 'harness.c'
            exe = td_path / 'harness'
            harness.write_text(HARNESS_C)
            subprocess.run(
                ['cc', '-O2', '-I', str(inc_dir), str(wideart), str(harness), '-o', str(exe)],
                check=True,
            )
            res = subprocess.run([str(exe)], check=True, capture_output=True, text=True)
            self.assertIn('OK side_pixels=10752', res.stdout)

    def test_draw_engine_320_specialization_runs_wide_prepasses_and_wideart(self):
        """Regression guard: DrawEngineT(..., 320) must NOT skip LookUpArt/DecideWraps/DecideBandFills."""
        src = (ROOT / '3ds_port' / 'nitro' / 'src' / 'port_render2d.c').read_text()
        patch = PATCH_RENDER2D.read_text()
        self.assertIn('+    } else if (e->width == 320) {', patch)
        self.assertIn('+        DrawEngineT(e, out, split, 320);', patch)
        self.assertEqual(patch.count('-    if (fixedWidth == 0) {'), 1)
        self.assertEqual(patch.count('+    if (fixedWidth != W) {'), 1)
        self.assertEqual(patch.count('-        if (fixedWidth == 0) {'), 1)
        self.assertEqual(patch.count('+        if (fixedWidth != W) {'), 1)
        self.assertIn('&& !((e->movedBgs >> pbg) & 1)', patch)
        # Ensure every fixedWidth == 0 in upstream port_render2d.c is rewritten by the patch
        self.assertEqual(src.count('fixedWidth == 0'), 2)


if __name__ == '__main__':
    unittest.main()
