"""Instant/cleared battle messages must update both presentation surfaces."""
from pathlib import Path
import json
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from tools.workspace import resolve_upstream_dir
from prepare_project import PATCHES, apply_patch


@unittest.skipUnless((resolve_upstream_dir('pokebw2') / '.git').exists(), 'bootstrap the pinned game for this production-source gate')
class WideBattleMessageTests(unittest.TestCase):
    def test_instant_messages_and_clears_replace_previous_wide_glyphs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rel = 'src/battle/view/view_upper_screen.c'
            file = root / rel
            file.parent.mkdir(parents=True)
            commit = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
            file.write_bytes(subprocess.check_output(['git', '-C', str(resolve_upstream_dir('pokebw2')),
                                                     'show', commit + ':' + rel]))
            for name in PATCHES:
                patch = ROOT / name
                if f'--- a/{rel}\n' in patch.read_text():
                    apply_patch(root, patch, include=rel)
            source = file.read_text()
            functions = []
            for name in ('BattleViewUpperScreen_FillMessageWindow', 'BattleViewUpperScreen_PrintMessageAtOnce',
                         'BattleViewUpperScreen_ClearMessageWindow'):
                functions.append(re.search(r'^(?:static )?(?:GFLBitmap \*|void )' + name + r'\([^\n]*\) \{.*?^}',
                                           source, re.M | re.S)[0])
            functions.append(re.search(
                r'^static void BattleViewUpperScreenWindowFade_StartShow\([^;{]+\) \{.*?^}',
                source, re.M | re.S)[0])
            setup = source.split('void BattleViewUpperScreen_Setup(BattleViewUpperScreen *upperScreen) {')[1].split('\n}')[0]
            self.assertLess(setup.index('NitroPort_WideBgReset(1)'), setup.index('BmpWindow_CreateDynamic(1,'))
            fixture = r'''
#include <assert.h>
#include <stddef.h>
#define SDK_PORT_3DS 1
#define TRUE 1
#define FALSE 0
typedef unsigned short u16;
typedef struct { int ink; } GFLBitmap;
typedef struct { int ink; } StringBuf;
typedef struct { GFLBitmap *wide; int flushes; GFLBitmap *canonical; } Window;
typedef int BOOL;
typedef unsigned int u32;
#define FX32_CONST(x) ((x)*4096)
enum { BATTLE_VIEW_UPPER_SCREEN_WINDOW_FADE_HIDING, BATTLE_VIEW_UPPER_SCREEN_WINDOW_FADE_HIDDEN,
       BATTLE_VIEW_UPPER_SCREEN_WINDOW_FADE_SHOW_REQUESTED };
typedef struct { Window *window; int state, ev1, ev2, ev1Step, ev2Step, frames; } BattleViewUpperScreenWindowFade;
static GFLBitmap *BmpWindow_GetBitmap(Window *w) { return w->canonical; }
typedef struct {
    GFLBitmap *messageBitmap;
    Window *messageWindow;
    void *font;
    int messageSequence, waitTimer, pageWait, endWait, printedAtOnce, messageFinished;
} BattleViewUpperScreen;
static u16 BattleViewUpperScreen_GetClearColor(BattleViewUpperScreen *s, u16 color) { (void)s; return color; }
static void GFL_BitmapFill(GFLBitmap *b, int color) { b->ink = color; }
static GFLBitmap *BmpWindow_StartWideDialogue(Window *w, int color) {
    if (w->wide) GFL_BitmapFill(w->wide, color);
    return w->wide;
}
static void GFL_TextRndUpdateColorIndexLUT(int a, int b, int c) { (void)a; (void)b; (void)c; }
static void GFL_TextRendererDrawToBitmap(GFLBitmap *b, int x, int y, const StringBuf *s, void *font) {
    (void)x; (void)y; (void)font; b->ink = s->ink;
}
static void BmpWindow_FlushChar(Window *w) { w->flushes++; }
'''
            fixture += '\n'.join(functions)
            fixture += r'''
int main(void) {
    GFLBitmap canonical = {123}, wide = {456};
    Window window = {&wide, 0, &canonical};
    BattleViewUpperScreen screen = {.messageBitmap=&canonical, .messageWindow=&window};
    StringBuf first = {789}, next = {987};
    BattleViewUpperScreen_PrintMessageAtOnce(&screen, &first);
    assert(canonical.ink == 789 && wide.ink == 789 && window.flushes == 1);
    assert(screen.printedAtOnce && !screen.messageFinished);
    BattleViewUpperScreen_ClearMessageWindow(&screen);
    assert(canonical.ink == 12 && wide.ink == 12 && window.flushes == 2);
    BattleViewUpperScreen_PrintMessageAtOnce(&screen, &next);
    assert(canonical.ink == 987 && wide.ink == 987 && window.flushes == 3);
    BattleViewUpperScreenWindowFade fade = {.window=&window, .state=BATTLE_VIEW_UPPER_SCREEN_WINDOW_FADE_HIDDEN};
    BattleViewUpperScreenWindowFade_StartShow(&fade, TRUE, 12);
    assert(canonical.ink == 987 && wide.ink == 987 && window.flushes == 3);
    fade.state = BATTLE_VIEW_UPPER_SCREEN_WINDOW_FADE_HIDING;
    BattleViewUpperScreenWindowFade_StartShow(&fade, FALSE, 12);
    assert(canonical.ink == 12 && wide.ink == 12 && window.flushes == 4);
    /* Studio playback/no wide allocation still writes the canonical message. */
    window.wide = NULL;
    BattleViewUpperScreen_PrintMessageAtOnce(&screen, &first);
    assert(canonical.ink == 789 && wide.ink == 12 && window.flushes == 5);
    return 0;
}
'''
            file = root / 'fixture.c'
            file.write_text(fixture)
            binary = root / 'fixture'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', str(file), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)
