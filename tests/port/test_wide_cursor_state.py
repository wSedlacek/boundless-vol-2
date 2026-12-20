"""A waiting key cursor must not invalidate its layout twice every frame."""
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
class WideCursorStateTests(unittest.TestCase):
    def test_waiting_cursor_only_invalidates_when_visibility_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rel = 'src/system/ui/ui_app_key_cursor.c'
            path = root / rel
            path.parent.mkdir(parents=True)
            commit = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
            path.write_bytes(subprocess.check_output(['git', '-C', str(resolve_upstream_dir('pokebw2')),
                                                     'show', commit + ':' + rel]))
            for name in PATCHES:
                patch = ROOT / name
                if f'--- a/{rel}\n' in patch.read_text():
                    apply_patch(root, patch, include=rel)
            source = path.read_text()
            functions = [re.search(r'^(?:void|BOOL) ' + name + r'\([^\n]*\) \{.*?^}', source, re.M | re.S)[0]
                         for name in ('KeyCursor_Update', 'KeyCursor_UpdateWait')]
            fixture = r'''
#include <assert.h>
#define SDK_PORT_3DS 1
#define TRUE 1
#define FALSE 0
#define PAD_BUTTON_A 1
#define PAD_BUTTON_B 2
#define NITRO_WIDE_INDICATOR_KEY_CURSOR 3
typedef int BOOL;
enum { PRINT_STREAM_DONE, PRINT_STREAM_PAUSED, PRINT_STREAM_RUNNING };
typedef struct { int state; } PrintStream;
typedef struct { int erased, showWhenDone, keys, touch, bgColor; } KeyCursor;
typedef struct { int kind, changes, draws, erases, flushes; } BmpWindow;
static int pressed, touched;
static BmpWindow *active;
static int PrintStream_GetState(PrintStream *s) { return s->state; }
static int GCTX_HIDGetPressedKeys(void) { return pressed; }
static int GFL_HIDIsTouchPressed(void) { return touched; }
static void *BmpWindow_GetBitmap(BmpWindow *w) { return w; }
static void BmpWindow_FlushChar(BmpWindow *w) { w->flushes++; }
static void NitroPort_WindowIndicatorKind(BmpWindow *w, int kind) {
    if (w->kind != kind) { w->changes++; w->kind = kind; }
}
static void KeyCursor_Draw(KeyCursor *c, void *b, int color) {
    (void)c; (void)b; (void)color; active->draws++;
}
static void KeyCursor_Erase(KeyCursor *c, void *b, int color) {
    (void)c; (void)b; (void)color; active->erases++;
}
'''
            fixture += '\n'.join(functions)
            fixture += r'''
int main(void) {
    BmpWindow w = {0}; active = &w;
    KeyCursor c = {.keys=1, .touch=1}; PrintStream s = {PRINT_STREAM_PAUSED};
    for (int i=0; i<100; i++) KeyCursor_Update(&c, &s, &w);
    assert(w.kind == 3 && w.changes == 1 && w.draws == 100 && w.flushes == 100);
    pressed = PAD_BUTTON_A; KeyCursor_Update(&c, &s, &w);
    assert(w.kind == 0 && w.changes == 2 && w.erases == 1 && c.erased);
    pressed = 0; s.state = PRINT_STREAM_RUNNING; KeyCursor_Update(&c, &s, &w);
    assert(w.changes == 2 && !c.erased);
    s.state = PRINT_STREAM_DONE; KeyCursor_Update(&c, &s, &w);
    assert(w.kind == 0 && w.changes == 2);
    c.showWhenDone = 1; KeyCursor_Update(&c, &s, &w);
    assert(w.kind == 3 && w.changes == 3);
    for (int i=0; i<100; i++) assert(!KeyCursor_UpdateWait(&c, &w));
    assert(w.changes == 3);
    touched = 1; assert(KeyCursor_UpdateWait(&c, &w));
    assert(w.kind == 0 && w.changes == 4);
    return 0;
}
'''
            path = root / 'fixture.c'
            path.write_text(fixture)
            binary = root / 'fixture'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', str(path), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)
