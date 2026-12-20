from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch


def _extract_patched_port(root: Path, relatives: tuple[str, ...]) -> None:
    for relative in relatives:
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / '3ds_port' / Path(relative).relative_to('port')).read_bytes())
        for name in PATCHES:
            patch = ROOT / name
            if f'--- a/{relative}\n' in patch.read_text():
                apply_patch(root, patch, include=relative)


class WideBattleMoveBgTests(unittest.TestCase):
    def test_wide_show_and_seg_fit_dispatch(self):
        """WIDE_SHOW(col=0) emits a normal full-canvas run; WIDE_SHOW(col=1) emits SEG_FIT."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _extract_patched_port(
                root,
                ('port/nitro/src/port_render2d.c', 'port/nitro/include/nitro_port_wide.h'),
            )
            text = (root / 'port/nitro/src/port_render2d.c').read_text()
            seg_def_start = text.index('typedef struct Segment {')
            seg_def_end = text.index('#define SEG_CLEAR (-5)')
            seg_def_end = text.index('\n', seg_def_end) + 1
            part_start = text.index('typedef struct PartRun {')
            text_bg_pos = text.index('static int TextBgSegments(', part_start)
            part_end = text.rindex('\n}\n', part_start, text_bg_pos) + 3

            fixture = (
                '#include <assert.h>\n'
                '#include <stdint.h>\n'
                '#include <string.h>\n'
                '#include "nitro_port_wide.h"\n'
                'typedef uint16_t u16;\n'
                'typedef uint32_t u32;\n'
                '#define W 256\n'
                '#define MAX_SEGMENTS 32\n'
                'static u32 sPartCacheGen[2] = {1, 1};\n'
                + text[seg_def_start:seg_def_end]
                + 'typedef struct { int isA, origin, width, nParts; NitroWidePart parts[64]; } Engine;\n'
                + text[part_start:part_end]
                + r'''
int main(void) {
    Engine e = {.isA = 1, .origin = 32, .width = 320, .nParts = 2, .parts = {
        {.kind = NITRO_WIDE_MOVE, .bgs = (1 << 2), .top = 0, .bottom = 256, .x0 = 0, .x1 = 256, .dx = -32, .col = 0},
        {.kind = NITRO_WIDE_SHOW, .bgs = (1 << 3), .top = 0, .bottom = 512, .x0 = 0, .x1 = 256, .dx = 0, .col = 0},
    }};
    Segment segs[MAX_SEGMENTS];

    /* Native 512px / wrapped / solid-edge move BG: WIDE_SHOW(col=0) */
    int n = PartSegments(&e, 3, 40, 12, 512, segs);
    assert(n == 1);
    assert(segs[0].x0 == 0 && segs[0].x1 == 320);
    assert(segs[0].fixed == -1);
    assert(segs[0].off == 12 - 32);

    /* Centered radial / vortex / perspective-grid move BG: WIDE_SHOW(col=1) -> SEG_FIT */
    sPartCacheGen[0]++;
    e.parts[1].col = 1;
    n = PartSegments(&e, 3, 40, 12, 512, segs);
    assert(n == 1);
    assert(segs[0].x0 == 0 && segs[0].x1 == 320);
    assert(segs[0].fixed == SEG_FIT);
    assert(segs[0].off == 12);

    /* Per-scanline HBlank wave changes hofs -> PartSegments cache misses and preserves SEG_FIT */
    n = PartSegments(&e, 3, 41, 20, 512, segs);
    assert(n == 1);
    assert(segs[0].fixed == SEG_FIT);
    assert(segs[0].off == 20);

    /* BG2 (player ability popup) still docks left unaffected */
    n = PartSegments(&e, 2, 40, 0, 512, segs);
    assert(n == 1);
    assert(segs[0].x0 == 0 && segs[0].x1 == 256);
    assert(segs[0].fixed == -1);
    assert(segs[0].off == 0);
    return 0;
}
'''
            )
            source = root / 'fixture.c'
            source.write_text(fixture)
            binary = root / 'fixture'
            subprocess.run(
                [
                    'cc',
                    '-std=c99',
                    '-O2',
                    '-Wall',
                    '-Wextra',
                    '-Werror',
                    '-I' + str(root / 'port/nitro/include'),
                    str(source),
                    '-o',
                    str(binary),
                ],
                check=True,
            )
            subprocess.run([str(binary)], check=True)

    def test_speech_bubble_set_yoff_tracks_spiky_shout_shake(self):
        """NitroPort_SpeechBubbleSetYOff updates active window yOff, clamps [-32, 32], ignores other windows."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _extract_patched_port(
                root,
                ('port/nitro/src/port_wide.c', 'port/nitro/include/nitro_port_wide.h'),
            )
            fixture = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "nitro_port_wide.h"

int NitroPort_OverlayLoadedNamed(const char *name) { (void)name; return 0; }
int NitroPort_FieldOverlayLoaded(void) { return 1; }
int NitroPort_BattleOverlayLoaded(void) { return 0; }
uint32_t NitroPort_OverlaySerial(void) { return 1; }
uint32_t NitroPort_Gx3dSwapsMade(void) { return 0; }
uint32_t NitroPort_Gx3dStamp(void) { return 0; }
int NitroPort_EngineAOnTop(void) { return 1; }
void NitroPort_Gx3dRequestWideView(int wide) { (void)wide; }

int main(void) {
    int winA = 1, winB = 2;
    NitroSpeechBubbleState st;

    NitroPort_SetWideScreen(32);
    NitroPort_SpeechBubbleSetStyle(&winA, 2, 1, 17, 30, 4, 0, 0, 0, 1);
    assert(NitroPort_SpeechBubbleGet(0, 0x10400u, &st) == 1);
    assert(st.style == 1 && st.yOff == 0);

    NitroPort_SpeechBubbleSetYOff(&winA, -8);
    assert(NitroPort_SpeechBubbleGet(0, 0x10400u, &st) == 1);
    assert(st.yOff == -8);

    /* Unrelated window must not touch winA's shake offset */
    NitroPort_SpeechBubbleSetYOff(&winB, 6);
    assert(NitroPort_SpeechBubbleGet(0, 0x10400u, &st) == 1);
    assert(st.yOff == -8);

    /* Clamping and reset */
    NitroPort_SpeechBubbleSetYOff(&winA, 99);
    assert(NitroPort_SpeechBubbleGet(0, 0x10400u, &st) == 1);
    assert(st.yOff == 32);

    NitroPort_SpeechBubbleSetYOff(&winA, 0);
    assert(NitroPort_SpeechBubbleGet(0, 0x10400u, &st) == 1);
    assert(st.yOff == 0);

    NitroPort_SpeechBubbleClear(&winA);
    assert(NitroPort_SpeechBubbleGet(0, 0x10400u, &st) == 0);
    return 0;
}
'''
            source = root / 'fixture.c'
            source.write_text(fixture)
            binary = root / 'fixture'
            subprocess.run(
                [
                    'cc',
                    '-std=c99',
                    '-O2',
                    '-Wall',
                    '-Wextra',
                    '-Werror',
                    '-I' + str(root / 'port/nitro/include'),
                    '-I' + str(ROOT / '3ds_port/nitro/include'),
                    str(root / 'port/nitro/src/port_wide.c'),
                    str(source),
                    '-o',
                    str(binary),
                ],
                check=True,
            )
            subprocess.run([str(binary)], check=True)

    def test_prepare_move_bg_wide_classification_and_diagonal_fill(self):
        """Host-compile BattleViewEffectVM_PrepareMoveBgWide from patch 0007 and verify Aerial Ace & similar move BGs."""
        patch_text = (ROOT / 'patches/pokebw2/0007-wide-battle-hud-and-messages.patch').read_text()
        start_marker = '+#if defined(SDK_PORT_3DS)\n+static BOOL BattleViewEffectVM_IsMoveBgTiling(u32 fileId) {'
        end_marker = '+static BOOL BattleViewEffectVM_CommandLoadBg'
        start = patch_text.index(start_marker)
        end = patch_text.index('+#endif\n', start)
        c_lines = [line[1:] for line in patch_text[start:end].splitlines() if line.startswith('+')]
        # Strip the leading #if defined(SDK_PORT_3DS)
        assert c_lines[0] == '#if defined(SDK_PORT_3DS)'
        c_body = '\n'.join(c_lines[1:])

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture = (
                '#include <assert.h>\n'
                '#include <stdint.h>\n'
                '#include <string.h>\n'
                'typedef uint16_t u16;\n'
                'typedef uint32_t u32;\n'
                'typedef int BOOL;\n'
                '#define TRUE 1\n'
                '#define FALSE 0\n'
                'static u16 sScr[4096];\n'
                'static int sLastMode = -1;\n'
                'static int sLoadCount = 0;\n'
                'static void *GFL_BGSystemIsScriptHeapExists(int bg) { (void)bg; return sScr; }\n'
                'static void GFL_BGSystemLoadScript(int bg) { (void)bg; sLoadCount++; }\n'
                'static void BattleViewUpperScreen_SetMoveBgWide(int mode) { sLastMode = mode; }\n'
                'static void MI_CpuCopy16(const void *src, void *dst, size_t n) { memcpy(dst, src, n); }\n'
                + c_body
                + r'''
static void reset_scr_256(int with_sb2) {
    int r, c;
    memset(sScr, 0, sizeof(sScr));
    for (r = 0; r < 24; r++) {
        for (c = 0; c < 32; c++) {
            sScr[r * 32 + c] = (u16)(0x40 + r * 32 + c);
        }
    }
    if (with_sb2) {
        for (r = 0; r < 24; r++) {
            for (c = 0; c < 32; c++) {
                sScr[2048 + r * 32 + c] = (u16)(0x100 + r * 32 + c);
            }
        }
    }
    sLastMode = -1;
    sLoadCount = 0;
}

int main(void) {
    int r, c;

    /* Aerial Ace (135): exact 45-degree diagonal continuation into sb1 at 1:1 (mode 1) */
    reset_scr_256(0);
    BattleViewEffectVM_PrepareMoveBgWide(135);
    assert(sLastMode == 1);
    assert(sLoadCount == 1);
    /* Right 32px wide margin (sb1 cols 0..3): matches (min(23, r + c + 1), 31) */
    for (r = 0; r < 24; r++) {
        for (c = 0; c < 4; c++) {
            int sr = r + c + 1;
            if (sr > 23) sr = 23;
            assert(sScr[1024 + r * 32 + c] == sScr[sr * 32 + 31]);
        }
        /* Left 32px wide margin (sb1 cols 28..31): matches (max(0, r + c - 32), 0) */
        for (c = 28; c < 32; c++) {
            int sr = r + c - 32;
            if (sr < 0) sr = 0;
            assert(sScr[1024 + r * 32 + c] == sScr[sr * 32 + 0]);
        }
    }

    /* Non-tiling / textured 256px move BGs must use symmetric SEG_FIT (mode 2) */
    {
        static const u32 fitIds[] = { 36, 42, 48, 66, 69, 72, 114, 123, 126, 192, 201, 222 };
        size_t i;
        for (i = 0; i < sizeof(fitIds) / sizeof(fitIds[0]); i++) {
            reset_scr_256(0);
            BattleViewEffectVM_PrepareMoveBgWide(fitIds[i]);
            assert(sLastMode == 2);
            assert(sLoadCount == 1);
        }
    }

    /* Truly seamless horizontal tiling BGs stay mode 1 with sb1 == sb0 */
    {
        static const u32 tileIds[] = { 45, 63, 138, 189 };
        size_t i;
        for (i = 0; i < sizeof(tileIds) / sizeof(tileIds[0]); i++) {
            reset_scr_256(1);
            BattleViewEffectVM_PrepareMoveBgWide(tileIds[i]);
            assert(sLastMode == 1);
            assert(memcmp(&sScr[0], &sScr[1024], 1024 * sizeof(u16)) == 0);
            assert(memcmp(&sScr[2048], &sScr[3072], 1024 * sizeof(u16)) == 0);
        }
    }

    /* Truly solid-edge centered BGs stay mode 1 with edge-filled sb1 */
    {
        static const u32 solidIds[] = { 0, 12, 108, 120, 129, 132, 162, 186, 225 };
        size_t i;
        for (i = 0; i < sizeof(solidIds) / sizeof(solidIds[0]); i++) {
            reset_scr_256(0);
            BattleViewEffectVM_PrepareMoveBgWide(solidIds[i]);
            assert(sLastMode == 1);
            assert(sScr[1024 + 0] == sScr[31]);
            assert(sScr[1024 + 31] == sScr[0]);
        }
    }

    /* Native 512px move BG (non-zero middle of sb1) stays mode 1 untouched */
    reset_scr_256(0);
    sScr[1024 + 5 * 32 + 10] = 0x123;
    BattleViewEffectVM_PrepareMoveBgWide(159);
    assert(sLastMode == 1);
    assert(sLoadCount == 0);
    return 0;
}
'''
            )
            source = root / 'prepare_fixture.c'
            source.write_text(fixture)
            binary = root / 'prepare_fixture'
            subprocess.run(
                ['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror', str(source), '-o', str(binary)],
                check=True,
            )
            subprocess.run([str(binary)], check=True)

    def test_battle_move_bg_patch_contracts(self):
        patch_text = (ROOT / 'patches/pokebw2/0007-wide-battle-hud-and-messages.patch').read_text()
        self.assertIn('sBattleUpperMoveBgWideMain', patch_text)
        self.assertIn('sBattleUpperMoveBgFitWideMain', patch_text)
        self.assertIn('BattleViewUpperScreen_SetMoveBgWide(0);', patch_text)
        self.assertIn('BattleViewEffectVM_PrepareMoveBgWide(fileId);', patch_text)
        self.assertIn('BattleViewEffectVM_FillDiagonalScreenBlock', patch_text)
        self.assertIn('GFL_BGSystemClearScript(3);', patch_text)

        msg_patch = (ROOT / 'patches/pokebw2/0005-wide-field-menus-dialogue-and-banners.patch').read_text()
        self.assertIn('NitroPort_SpeechBubbleSetYOff(win->window, -win->shake);', msg_patch)
        self.assertIn('NitroPort_SpeechBubbleSetYOff(win->window, 0);', msg_patch)


if __name__ == '__main__':
    unittest.main()
