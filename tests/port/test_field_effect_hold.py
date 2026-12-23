"""Run the production cut-in hold protocol with asynchronous scene/layer arrival."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class FieldEffectHoldTests(unittest.TestCase):
    def test_hold_waits_for_scene_and_capture_background(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            rel = Path('port/nitro/src/port_wide.c')
            target = tree / rel
            target.parent.mkdir(parents=True)
            shutil.copy2(ROOT / '3ds_port/nitro/src/port_wide.c', target)
            subprocess.run(['git', 'apply', '--include=' + str(rel),
                            str(ROOT / 'patches/port/0005-widescreen-layout-and-wideart.patch')],
                           cwd=tree, check=True, capture_output=True)
            source = target.read_text()
            start = source.index('void NitroPort_SetFieldEffect(int on)')
            end = source.index('\nvoid NitroPort_SetCaptureWide(', start)
            states = next(line for line in source.splitlines() if line.startswith('enum { FIELD_HOLD_ACTIVE'))
            driver = tree / 'hold.c'
            driver.write_text('''#include <assert.h>
#include <stdint.h>
static volatile int sFieldEffectHold, sFieldEffectHoldPending;
static volatile uint32_t sFieldEffectHoldSeq;
static uint32_t swaps, stamp, clears;
static volatile uint32_t sFieldRestoreStamp;
static volatile int sFieldEffect, sFieldEffectDim, sCaptureWide;
''' + states + '''
static uint32_t NitroPort_Gx3dStamp(void) { return stamp; }
static void NitroPort_PicaCaptureClearHold(void) { clears++; }
static void NitroPort_Gx3dRequestWideView(int width) { (void)width; }
int NitroPort_FieldEffectHold(void);
static uint32_t NitroPort_Gx3dSwapsMade(void) { return swaps; }
''' + source[start:end] + '''
int main(void) {
    swaps = 731;
    NitroPort_SetFieldEffectHold(1);
    assert(NitroPort_FieldEffectHold());
    assert(NitroPort_FieldEffectHoldShown(1, 732, 1, 0));
    NitroPort_SetFieldEffectHold(0);
    assert(!NitroPort_FieldEffectHold());
    /* Recorded repro: scene 732 arrived with old layers and cap bank -1. */
    assert(NitroPort_FieldEffectHoldShown(1, 732, 0, 0));
    assert(NitroPort_FieldEffectHoldShown(1, 736, 0, 0));
    /* Neither a missing scene nor an old scene can release a ready BG2. */
    assert(NitroPort_FieldEffectHoldShown(0, 0, 1, 0));
    assert(NitroPort_FieldEffectHoldShown(1, 731, 1, 0));
    assert(NitroPort_FieldEffectHoldShown(1, 730, 1, 0));
    assert(!NitroPort_FieldEffectHoldShown(1, 736, 1, 0));
    /* Release is latched: subsequent frames cannot re-arm the hold. */
    assert(!NitroPort_FieldEffectHoldShown(0, 0, 0, 0));
    /* A second hold (FREE/restore or the next cut-in) starts independently. */
    NitroPort_SetFieldEffectHold(1);
    assert(NitroPort_FieldEffectHoldShown(0, 0, 0, 0));
    swaps = UINT32_MAX;
    NitroPort_SetFieldEffectHold(0);
    assert(NitroPort_FieldEffectHoldShown(1, 0, 0, 0));
    assert(!NitroPort_FieldEffectHoldShown(1, 0, 1, 0));
    /* The game restored BG2, but the LCD can still be drawing the cut-in. */
    NitroPort_SetFieldEffect(2);
    NitroPort_SetFieldEffectHold(1);
    swaps = 810;
    NitroPort_SetFieldEffect(0);
    assert(!NitroPort_FieldEffect() && NitroPort_FieldEffectHold() && !clears);
    assert(NitroPort_FieldEffectHoldShown(1, 810, 0, 1));
    assert(NitroPort_FieldEffectHoldShown(0, 811, 0, 0));
    assert(NitroPort_FieldEffectHoldShown(1, 811, 1, 0));
    assert(!NitroPort_FieldEffectHoldShown(1, 812, 0, 1));
    assert(clears == 1 && !NitroPort_FieldEffectHold());
    /* A transition away from the field must not pin the capture forever. */
    stamp = UINT32_MAX - 3;
    NitroPort_SetFieldEffect(2);
    NitroPort_SetFieldEffectHold(1);
    NitroPort_SetFieldEffect(0);
    stamp = 8;
    assert(!NitroPort_FieldEffectHoldShown(0, 0, 0, 0));
    assert(clears == 2);
    /* Building entry switches to a BG2-only zoom after the door is detached. */
    NitroPort_SetFieldEffect(2);
    sCaptureWide = 0;
    stamp = 100;
    NitroPort_HoldBuildingCapture();
    assert(NitroPort_FieldEffectHold() && NitroPort_FieldEffectDoorHold());
    assert(NitroPort_FieldEffectHoldShown(1, 813, 0, 1));
    assert(NitroPort_FieldEffectHoldShown(0, 0, 0, 0));
    assert(!NitroPort_FieldEffectHoldShown(0, 0, 1, 0));
    assert(!NitroPort_FieldEffectDoorHold());
    assert(!NitroPort_FieldEffectHoldShown(1, 814, 0, 1));
    /* Bounded age prevents a cancelled transition from stranding door hold. */
    stamp = UINT32_MAX - 3;
    NitroPort_HoldBuildingCapture();
    assert(NitroPort_FieldEffectDoorHold());
    stamp = 8;
    assert(!NitroPort_FieldEffectHoldShown(1, 815, 0, 1));
    assert(!NitroPort_FieldEffectDoorHold());
    NitroPort_HoldBuildingCapture();
    NitroPort_SetFieldEffect(0);
    assert(!NitroPort_FieldEffectHoldShown(0, 0, 0, 0));
    return 0;
}
''')
            exe = tree / 'hold'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                            str(driver), '-o', str(exe)], check=True, capture_output=True)
            subprocess.run([str(exe)], check=True)
