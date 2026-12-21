from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch


class DisplayPhaseTests(unittest.TestCase):
    def test_main_register_writes_keep_the_previous_vblank_memory_epoch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = 'port/game/resident/main_3ds.c'
            target = root / relative
            target.parent.mkdir(parents=True)
            target.write_bytes((ROOT / '3ds_port/game/resident/main_3ds.c').read_bytes())
            for name in PATCHES:
                patch = ROOT / name
                if f'--- a/{relative}\n' in patch.read_text():
                    apply_patch(root, patch, include=relative)
            source = target.read_text()
            functions = []
            for name in ('MainPhaseEngines', 'NitroPort_VBlankWorkDone', 'NitroPort_GameFrameMainDone'):
                match = re.search(r'^(?:void|static unsigned) ' + name + r'\(void\)\n\{.*?^\}', source, re.M | re.S)
                self.assertIsNotNone(match)
                functions.append(match[0])
            fixture = r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#define ENGINE_A 1u
#define ENGINE_B 2u
typedef uint32_t CapWord;
static uint8_t NitroPort_IoReg[0x100];
typedef struct { int screens; } Drawer;
static Drawer sDrawers[2] = {{ENGINE_A}, {ENGINE_B}};
static int sDrawerCount = 2;
static unsigned sHaltsSinceVBlankWork;
static uint64_t sVBlankDoneTick, sMainDoneTick, ticks;
static uint64_t svcGetSystemTick(void) { return ++ticks; }
static bool sRemaster = true, sShowLog, sScreensDirty, sDrawPending = true;
static void *sGeoThread;
static unsigned liveControl = 0x11f10, liveOam = 1, drawnControl, drawnOam, draws, begins, traces;
static bool available = true;
static unsigned aDraws, aControl, liveAControl = 1;
static void NitroPort_SpeedFrameBegins(bool threaded) { (void)threaded; begins++; }
static void LeaveOutUnwantedScene(void) {}
#if PORT_DEBUG
static void TraceGameFrameMainDone(void) { traces++; }
#endif
static bool DrawFrameForEngines(bool only3d, unsigned engines) {
    assert(!only3d);
    if (!available) return false;
    if (engines & ENGINE_A) { aDraws++; aControl = liveAControl; }
    if (engines & ENGINE_B) { drawnControl = liveControl; drawnOam = liveOam; draws++; }
    return true;
}
'''
            fixture += '\n'.join(functions)
            fixture += r'''
int main(void) {
    NitroPort_VBlankWorkDone();
    assert(begins == 1 && draws == 0 && sDrawPending && aDraws == 1 && aControl == 1);
    // Main updates DISPCNT before a later V-blank replaces OAM.
    liveControl = 0x11e10; liveAControl = 2;
    NitroPort_GameFrameMainDone();
    assert(sVBlankDoneTick == 1 && sMainDoneTick == 2);
    assert(draws == 1 && drawnControl == 0x11e10 && drawnOam == 1 && !sDrawPending);
    assert(aDraws == 1 && aControl == 1); // lower handoff cannot shift engine A
    NitroPort_GameFrameMainDone();
    assert(draws == 1); // no duplicate delivery without a new frame
    // Simulate OnFrame + V-blank. A busy drawer retains the pending epoch.
    sDrawPending = true; liveOam = 2; available = false;
    NitroPort_VBlankWorkDone();
    NitroPort_GameFrameMainDone();
    assert(sDrawPending && draws == 1);
    available = true;
    NitroPort_GameFrameMainDone();
    assert(draws == 2 && drawnOam == 2 && !sDrawPending);
    sDrawPending = true; sScreensDirty = true;
    NitroPort_GameFrameMainDone();
    assert(sDrawPending && draws == 2);
    sScreensDirty = false; sShowLog = true;
    NitroPort_GameFrameMainDone();
    assert(sDrawPending && draws == 2);
#if PORT_DEBUG
    assert(traces == 6);
#else
    assert(traces == 0);
#endif
    sShowLog = false;
    sDrawerCount = 1; sDrawers[0].screens = ENGINE_A | ENGINE_B;
    assert(MainPhaseEngines() == 0);
    NitroPort_VBlankWorkDone();
    assert(draws == 3 && !sDrawPending); // fallback drawer preserves the original phase
    NitroPort_GameFrameMainDone();
    assert(draws == 3);
    return 0;
}
'''
            test = root / 'fixture.c'
            test.write_text(fixture)
            for debug in (0, 1):
                binary = root / f'fixture-{debug}'
                subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror', f'-DPORT_DEBUG={debug}',
                                str(test), '-o', str(binary)], check=True)
                subprocess.run([str(binary)], check=True)
