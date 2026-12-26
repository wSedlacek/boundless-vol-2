from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch


class WideItemDescriptionTests(unittest.TestCase):
    def test_wide_surface_lifecycle_and_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative, original in [
                ('port/nitro/src/port_wide.c', '3ds_port/nitro/src/port_wide.c'),
                ('port/nitro/include/nitro_port_wide.h', '3ds_port/nitro/include/nitro_port_wide.h'),
            ]:
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / original).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'--- a/{relative}\n' in patch.read_text():
                        apply_patch(root, patch, include=relative)

            source = (root / 'port/nitro/src/port_wide.c').read_text()
            source = source[:source.index('static int sForcePictures')]
            source = source.replace('#include <nitro_port_render2d.h>', 'extern unsigned NitroPort_OverlaySerial(void);')
            source = source.replace('#include <nitro_port_gx3d.h>', '')
            source += r'''
#include <assert.h>
#include <stddef.h>
static unsigned overlays;
unsigned NitroPort_OverlaySerial(void) { return overlays; }

int main(void) {
    int bagDesc = 0;
    int shopDesc = 0;
    int shopMsg = 0;
    NitroWideWindow out[24];
    static NitroWideDialogue dlg[NITRO_WIDE_DIALOGUE_COUNT];
    static NitroWideSurface surf[NITRO_WIDE_SURFACE_COUNT];
    static unsigned char pixels[NITRO_WIDE_SURFACE_MAX_BYTES];

    /* Bag descWindow: BG 6 (engine 1, bg 2), x=2, y=12, w=29, h=7 */
    NitroPort_WindowAdded(&bagDesc, 6, 2, 12, 29, 7);
    sWideExtra = 0;
    assert(!NitroPort_WideSurfaceEnabled(&bagDesc, 288, 56));
    sWideExtra = 32;
    assert(NitroPort_WideSurfaceEnabled(&bagDesc, 288, 56));
    assert(!NitroPort_WideSurfaceEnabled(&bagDesc, 289, 56));
    assert(!NitroPort_WideSurfaceEnabled(&bagDesc, 312, 56));
    assert(!NitroPort_WideSurfaceEnabled(&bagDesc, 288, 64));

    pixels[0] = 0xEF;
    pixels[288 * 56 / 2 - 1] = 0xAB;
    uint32_t before = sSerial;
    NitroPort_PublishWideSurface(&bagDesc, pixels, 16, 288, 56, 0, 0);
    assert(sSerial != before);

    /* Legacy snapshot skips unframed surfaces; extended snapshot returns them. */
    assert(NitroPort_WideWindowsSnapshot(1, 2, out, 24, dlg) == 0);
    assert(NitroPort_WideWindowsSnapshotEx(1, 2, out, 24, dlg, surf) == 1);
    assert(out[0].surface == 1 && out[0].top == 12 && out[0].height == 7 && out[0].widen == 0 && out[0].anchor == 0);
    assert(surf[0].x0 == 16 && surf[0].width == 288 && surf[0].height == 56);
    assert(surf[0].pixels[0] == 0xEF && surf[0].pixels[288 * 56 / 2 - 1] == 0xAB);

    /* Clearing hides the surface without dropping the tracked window. */
    NitroPort_ClearWideSurface(&bagDesc);
    assert(NitroPort_WideWindowsSnapshotEx(1, 2, out, 24, dlg, surf) == 0);
    assert(NitroPort_WideSurfaceEnabled(&bagDesc, 288, 56));

    /* Shop overlapping description (unframed) + confirmation dialogue (framed). */
    NitroPort_WindowAdded(&shopDesc, 1, 5, 18, 27, 6);
    NitroPort_WindowAdded(&shopMsg, 1, 1, 19, 30, 4);
    NitroPort_PublishWideSurface(&shopDesc, pixels, 40, 272, 48, 11, 0);
    assert(NitroPort_WideWindowsSnapshotEx(0, 1, out, 24, dlg, surf) == 1);
    assert(out[0].surface == 1 && surf[0].x0 == 40 && surf[0].width == 272 && surf[0].height == 48);

    NitroPort_WindowFrameDefault(&shopMsg);
    assert(NitroPort_WideWindowsSnapshotEx(0, 1, out, 24, dlg, surf) == 2);

    /* BG reset releases surface slots for that BG only. */
    NitroPort_WideBgReset(1);
    assert(surface_slot(&shopDesc) == -1);
    NitroPort_WindowRemoved(&shopDesc);
    NitroPort_WindowRemoved(&shopMsg);
    NitroPort_WindowRemoved(&bagDesc);
    assert(sCount == 0);
    return 0;
}
'''
            test = root / 'fixture.c'
            test.write_text(source)
            binary = root / 'fixture'
            subprocess.run(
                ['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                 '-I' + str(root / 'port/nitro/include'),
                 '-I' + str(ROOT / '3ds_port/nitro/include'), str(test), '-o', str(binary)],
                check=True,
            )
            subprocess.run([str(binary)], check=True, timeout=5)

    def test_wide_surface_segment_priority_and_pixel_sampling(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative, original in [
                ('port/nitro/src/port_render2d.c', '3ds_port/nitro/src/port_render2d.c'),
                ('port/nitro/include/nitro_port_wide.h', '3ds_port/nitro/include/nitro_port_wide.h'),
            ]:
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / original).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'--- a/{relative}\n' in patch.read_text():
                        apply_patch(root, patch, include=relative)

            contents = (root / 'port/nitro/src/port_render2d.c').read_text()
            idx_start = contents.index('static inline u8 WideSurfaceIndex(')
            idx_end = contents.index('static inline u8 WideDialogueIndex(', idx_start)
            part_start = contents.index('    if ((e->partBgs >> bg) & 1) {')
            part_end = contents.index('    if (e->split[bg] && !ownOnly) {', part_start)
            seg_def = next(line for line in contents.splitlines() if line.startswith('#define SEG_SURFACE '))

            fixture = f'''
#include <assert.h>
#include <stdint.h>
#include <stddef.h>
#include "nitro_port_wide.h"
typedef uint8_t u8;
typedef uint16_t u16;
typedef struct {{ short x0, x1, off, fixed; u16 color; }} Segment;
#define SEG_CLEAR (-5)
{seg_def}
typedef struct {{ NitroWideSurface surface[NITRO_WIDE_SURFACE_COUNT]; }} Taken;
typedef struct {{ unsigned partBgs; int anchorWindows; const Taken *taken; }} Engine;
static NitroWideWindow sWins[4];
static int sNwins;
static int sPartCalled;
static int EngineWindows(const Engine *e, int bg, NitroWideWindow *out) {{
    (void)e; (void)bg;
    for (int i = 0; i < sNwins; i++) out[i] = sWins[i];
    return sNwins;
}}
static int PartSegments(const Engine *e, int bg, int ty, int hofs, int mapW, Segment *segs) {{
    (void)e; (void)bg; (void)ty; (void)hofs; (void)mapW; (void)segs;
    sPartCalled = 1;
    return 1;
}}
{contents[idx_start:idx_end]}
static int run_part_branch(const Engine *e, int bg, u16 bgcnt, int ty, int hofs, int mapW,
                           int width, int ownOnly, Segment *segs) {{
    int n = 0, i, nwins = 0;
    NitroWideWindow wins[NITRO_WIDE_MAX_WINDOWS];
    sPartCalled = 0;
{contents[part_start:part_end]}
    return -1; /* fell through to widened framed dialogue */
}}
int main(void) {{
    Taken taken = {{0}};
    taken.surface[0].width = 288;
    taken.surface[0].height = 56;
    taken.surface[0].x0 = 16;
    taken.surface[0].background = 0;
    /* Tile (35, 6), pixel (7, 7) -> x=287, y=55 */
    int tile = 6 * (288 / 8) + 35;
    taken.surface[0].pixels[tile * 32 + 7 * 4 + 3] = 0xE5;
    assert(WideSurfaceIndex(&taken.surface[0], 286, 55) == 5);
    assert(WideSurfaceIndex(&taken.surface[0], 287, 55) == 14);
    assert(WideSurfaceIndex(&taken.surface[0], 288, 55) == 0);
    assert(WideSurfaceIndex(&taken.surface[0], -1, 0) == 0);

    Engine e = {{ .partBgs = 1u << 2, .anchorWindows = 1, .taken = &taken }};
    Segment segs[8];

    /* Bag description rows 96..151 render SEG_SURFACE at x=16..304. */
    sNwins = 1;
    sWins[0] = (NitroWideWindow){{ .top = 12, .height = 7, .surface = 1 }};
    int n = run_part_branch(&e, 2, 0, 100, 0, 256, 320, 0, segs);
    assert(n == 3 && !sPartCalled);
    assert(segs[0].fixed == SEG_CLEAR && segs[0].x0 == 0 && segs[0].x1 == 16);
    assert(segs[1].fixed == SEG_SURFACE && segs[1].x0 == 16 && segs[1].x1 == 304 && segs[1].color == 4);
    assert(segs[2].fixed == SEG_CLEAR && segs[2].x0 == 304 && segs[2].x1 == 320);

    /* Non-widescreen (256px) or ownOnly falls back to canonical PartSegments. */
    assert(run_part_branch(&e, 2, 0, 100, 0, 256, 256, 0, segs) == 1 && sPartCalled);
    assert(run_part_branch(&e, 2, 0, 100, 0, 256, 320, 1, segs) == 1 && sPartCalled);

    /* Rows outside the description window (e.g. header y=40, TM bar y=160) use PartSegments. */
    assert(run_part_branch(&e, 2, 0, 40, 0, 256, 320, 0, segs) == 1 && sPartCalled);
    assert(run_part_branch(&e, 2, 0, 160, 0, 256, 320, 0, segs) == 1 && sPartCalled);

    /* Framed widen dialogue overrides overlapping unframed surface (Shop confirm). */
    sNwins = 2;
    sWins[0] = (NitroWideWindow){{ .top = 18, .height = 6, .surface = 1 }};
    sWins[1] = (NitroWideWindow){{ .top = 18, .height = 6, .widen = 1 }};
    assert(run_part_branch(&e, 2, 0, 150, 0, 256, 320, 0, segs) == -1 && !sPartCalled);
    return 0;
}}
'''
            src = root / 'seg_test.c'
            src.write_text(fixture)
            binary = root / 'seg_test'
            subprocess.run(
                ['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                 '-I' + str(root / 'port/nitro/include'), str(src), '-o', str(binary)],
                check=True,
            )
            subprocess.run([str(binary)], check=True, timeout=5)

    def test_wrap_wide_text_reflows_item_descriptions(self):
        patch0002 = (ROOT / 'patches/pokebw2/0002-game-core-runtime-save-and-qol.patch').read_text()
        marker = '+StringBuf *PrintSystem_WrapWideText(const StringBuf *src, Font *font, u32 maxWidth, HeapID heapId) {'
        start = patch0002.index(marker)
        end = patch0002.index('\n+#endif', start)
        fn_lines = [line[1:] for line in patch0002[start:end].splitlines() if line.startswith('+')]
        fn_code = '\n'.join(fn_lines)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture = f'''
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef uint16_t u16;
typedef uint32_t u32;
typedef int32_t s32;
typedef int HeapID;
typedef struct {{ u16 buf[512]; }} StringBuf;
typedef struct {{ int dummy; }} Font;
#define CHAR_NEWLINE 0xFFFEu
static const u16 *GFL_StringBufGetStringPtr(const StringBuf *s) {{ return s->buf; }}
static u16 GFL_StringBufGetTerminator(void) {{ return 0xFFFFu; }}
static u16 GFL_StringCommandGetIdentChar(void) {{ return 0xF000u; }}
static u32 GFL_FontGetCharWidth(Font *font, u16 c) {{ (void)font; return c == ' ' ? 4u : 6u; }}
static StringBuf *GFL_StringBufCreate(u32 cap, HeapID heap) {{ (void)cap; (void)heap; return calloc(1, sizeof(StringBuf)); }}
static void GFL_StringBufLoadString(StringBuf *dst, const u16 *src) {{
    size_t i = 0;
    while (src[i] != 0xFFFFu) {{ dst->buf[i] = src[i]; i++; }}
    dst->buf[i] = 0xFFFFu;
}}
{fn_code}
static StringBuf make_str(const char *s) {{
    StringBuf b = {{0}};
    size_t i = 0;
    while (*s) {{
        b.buf[i++] = (*s == '\\n') ? (u16)CHAR_NEWLINE : (u16)(unsigned char)*s;
        s++;
    }}
    b.buf[i] = 0xFFFFu;
    return b;
}}
static void to_cstr(const StringBuf *b, char *out) {{
    size_t i = 0;
    while (b->buf[i] != 0xFFFFu) {{
        out[i] = (b->buf[i] == CHAR_NEWLINE) ? '\\n' : (char)b->buf[i];
        i++;
    }}
    out[i] = '\\0';
}}
int main(void) {{
    Font f = {{0}};
    char out[512];

    /* Premier Ball 3-line DS string reflows into 2 full-width lines at 286px. */
    StringBuf s1 = make_str(
        "A somewhat rare Poke Ball that has\\n"
        "been specially made to commemorate\\n"
        "an event of some sort.");
    StringBuf *r1 = PrintSystem_WrapWideText(&s1, &f, 286, 0);
    to_cstr(r1, out);
    assert(strcmp(out,
        "A somewhat rare Poke Ball that has been specially\\n"
        "made to commemorate an event of some sort.") == 0);
    free(r1);

    /* Hyphenated line break rejoins without inserting an extra space. */
    StringBuf s2 = make_str("A spray-\\ntype medicine.");
    StringBuf *r2 = PrintSystem_WrapWideText(&s2, &f, 286, 0);
    to_cstr(r2, out);
    assert(strcmp(out, "A spray-type medicine.") == 0);
    free(r2);

    /* Explicit blank-line paragraph break is preserved. */
    StringBuf s3 = make_str("First paragraph.\\n\\nSecond paragraph.");
    StringBuf *r3 = PrintSystem_WrapWideText(&s3, &f, 286, 0);
    to_cstr(r3, out);
    assert(strcmp(out, "First paragraph.\\n\\nSecond paragraph.") == 0);
    free(r3);
    return 0;
}}
'''
            src = root / 'wrap_test.c'
            src.write_text(fixture)
            binary = root / 'wrap_test'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', str(src), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True, timeout=5)

    def test_bag_and_shop_patches_wire_wide_item_descriptions(self):
        bag = (ROOT / 'patches/pokebw2/0008-wide-party-bag-summary-and-box.patch').read_text()
        self.assertIn('BmpWindow_StartWideSurface(work->descWindow.window, 16, 288, 56, 0)', bag)
        self.assertIn('PrintSystem_WrapWideText(work->stringBuffer, work->font, 286, work->heapId)', bag)
        self.assertIn('BmpWindow_ClearWideSurface(work->descWindow.window)', bag)

        shop = (ROOT / 'patches/pokebw2/0005-wide-field-menus-dialogue-and-banners.patch').read_text()
        self.assertIn('ShopUI_PrintWideDescription(work, stringBuffer)', shop)
        self.assertIn('BmpWindow_StartWideSurface(work->windows[5], wideX, wideW, 48, 0)', shop)

        ja = (ROOT / 'patches/pokebw2/0011-wide-facilities-demos-and-tournaments.patch').read_text()
        self.assertIn('JoinAvenueShop_PrintDescriptionEx(work, work->entries[value].description, TRUE)', ja)
        self.assertIn('BmpWindow_StartWideSurface(work->windows[JOIN_AVENUE_SHOP_WINDOW_DESCRIPTION], 40, 272, 48, 0)', ja)
