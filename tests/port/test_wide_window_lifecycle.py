from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch


class WideWindowLifecycleTests(unittest.TestCase):
    def test_real_tracker_preserves_policy_across_moves_and_releases_freed_windows(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative, original in [('port/nitro/src/port_wide.c', '3ds_port/nitro/src/port_wide.c'),
                                       ('port/nitro/include/nitro_port_wide.h', '3ds_port/nitro/include/nitro_port_wide.h')]:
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
typedef struct {
    unsigned short magic;
    unsigned char bg, x, y, sizeX, sizeY, width, height;
} Window;
static void init(Window *w, int x, int width) {
    *w = (Window){0x7fb2, 1, x, 4, width, 4, width, 4};
    assert(offsetof(Window, bg) == 2 && offsetof(Window, width) == 7);
    NitroPort_WindowAdded(w, w->bg, w->x, w->y, w->width, w->height);
}
int main(void) {
    Window w;
    NitroWideWindow out[24];
    init(&w, 25, 5);
    NitroPort_WindowFrameDefault(&w);
    assert(NitroPort_WideWindows(0, 1, out, 24) == 1 && out[0].anchor == 1);
    // Moving the real window must update its tracked rectangle without discarding its frame.
    w.x = 1;
    NitroPort_WindowGeometry(&w, w.x, w.y, w.width, w.height);
    assert(NitroPort_WideWindows(0, 1, out, 24) == 1 && out[0].anchor == -1);
    NitroPort_WindowAnchor(&w, 1, 4);
    w.height = 3;
    NitroPort_WindowGeometry(&w, w.x, w.y, w.width, w.height);
    assert(NitroPort_WideWindows(0, 1, out, 24) == 1 && out[0].anchor == 1 && out[0].width == 4);
    NitroPort_WindowRemoved(&w);
    memset(&w, 0xdd, sizeof(w));
    assert(sCount == 0 && NitroPort_WideWindows(0, 1, out, 24) == 0);
    // Ordinary frame creation cannot replace an explicit wide-dialogue contract.
    init(&w, 1, 30);
    NitroPort_WindowFramed(&w, 3);
    NitroPort_WindowFrameDefault(&w);
    assert(NitroPort_WideWindows(0, 1, out, 24) == 1 && out[0].widen);
    NitroPort_WindowRemoved(&w);
    init(&w, 1, 30);
    NitroPort_WindowFrameDefault(&w);
    assert(NitroPort_WideWindows(0, 1, out, 24) == 1 && out[0].widen);
    NitroPort_WindowIndicatorKind(&w, NITRO_WIDE_INDICATOR_KEY_CURSOR);
    assert(NitroPort_WideWindows(0, 1, out, 24) == 1 && out[0].indicator == NITRO_WIDE_INDICATOR_KEY_CURSOR);
    w.height = 0;
    NitroPort_WindowGeometry(&w, w.x, w.y, w.width, 0);
    assert(NitroPort_WideWindows(0, 1, out, 24) == 1 && out[0].height == 2);
    NitroPort_WindowRemoved(&w);
    init(&w, 1, 30);
    w.bg = 5;
    NitroPort_WindowAdded(&w, 5, 1, 4, 30, 4);
    NitroPort_WindowFrameDefault(&w);
    sWideExtra = 32;
    assert(NitroPort_WideDialogueEnabled(&w));
    static NitroWideDialogue data[NITRO_WIDE_DIALOGUE_COUNT];
    static unsigned char pixels[NITRO_WIDE_DIALOGUE_BYTES];
    pixels[0] = 0x12;
    NitroPort_PublishWideDialogue(&w, pixels, 3, 0);
    assert(NitroPort_WideWindowsSnapshot(1, 1, out, 24, data) == 1 && out[0].dialogue == 1);
    assert(data[0].pixels[0] == 0x12 && data[0].palette == 3);
    // Replacing the battle BG must retire its old message without clearing the lower screen.
    Window battle;
    init(&battle, 1, 30);
    NitroPort_WindowFrameDefault(&battle);
    NitroPort_PublishWideDialogue(&battle, pixels, 3, 0);
    assert(NitroPort_WideWindowsSnapshot(0, 1, out, 24, data) == 1 && out[0].dialogue);
    unsigned beforeReset = sSerial;
    NitroPort_WideBgReset(1);
    assert(sSerial != beforeReset);
    assert(NitroPort_WideWindowsSnapshot(0, 1, out, 24, data) == 1 && !out[0].dialogue);
    assert(NitroPort_WideWindowsSnapshot(1, 1, out, 24, data) == 1 && out[0].dialogue);
    NitroPort_WindowRemoved(&battle);
    // Erasing a frame releases its published surface, even while the game reuses the window.
    NitroPort_WindowFramed(&w, 0);
    assert(dialogue_slot(&w) == -1 && NitroPort_WideWindowsSnapshot(1, 1, out, 24, data) == 0);
    NitroPort_WindowFrameDefault(&w);
    assert(NitroPort_WideWindowsSnapshot(1, 1, out, 24, data) == 1 && !out[0].dialogue);
    pixels[0] = 0x34;
    NitroPort_PublishWideDialogue(&w, pixels, 3, 0);
    assert(NitroPort_WideWindowsSnapshot(1, 1, out, 24, data) == 1 && out[0].dialogue);
    assert(data[0].pixels[0] == 0x34);
    NitroPort_WindowRemoved(&w);
    for (int i = 0; i < 200; i++) {
        init(&w, 25, 5);
        NitroPort_WindowFrameDefault(&w);
        NitroPort_WindowRemoved(&w);
    }
    assert(sCount == 0); // app/menu transitions cannot fill the registry with dead pointers
    // Battle level-up uses a right-edge window at row 37 in a 512px BG.
    NitroPort_WindowAdded(&w, 3, 21, 37, 10, 12);
    NitroPort_WindowFrameDefault(&w);
    assert(NitroPort_WideWindows(0, 3, out, 24) == 1);
    assert(out[0].anchor == 1 && out[0].top == 36 && out[0].height == 14);
    NitroPort_WindowRemoved(&w);
    // The public API accepts opaque identities: snapshots cannot dereference them.
    const void *identity = (const void *)(uintptr_t)1;
    NitroPort_WindowAdded(identity, 1, 25, 4, 5, 4);
    NitroPort_WindowFrameDefault(identity);
    assert(NitroPort_WideWindows(0, 1, out, 24) == 1 && out[0].anchor == 1);
    NitroPort_WindowRemoved(identity);
    return 0;
}
'''
            test = root / 'fixture.c'
            test.write_text(source)
            binary = root / 'fixture'
            subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                            '-I' + str(root / 'port/nitro/include'),
                            '-I' + str(ROOT / '3ds_port/nitro/include'), str(test), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)
