"""Compile the patched event lifecycle, including nested menu ownership."""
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
class MenuSpeedScopeTests(unittest.TestCase):
    def test_scope_survives_children_and_releases_on_replace_or_transplant(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = 'src/system/game/game_event.c'
            target = root / relative
            target.parent.mkdir(parents=True)
            commit = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
            target.write_bytes(subprocess.check_output(['git', '-C', str(resolve_upstream_dir('pokebw2')),
                                                       'show', commit + ':' + relative]))
            for name in PATCHES:
                patch = ROOT / name
                if f'--- a/{relative}\n' in patch.read_text():
                    apply_patch(root, patch, include=relative)
            text = target.read_text()
            parts = [re.search(r'^struct GameEvent \{.*?^};', text, re.M | re.S)[0],
                     'static unsigned sNormalSpeedEvents;']
            for name in ('GameEvent_HoldNormalSpeed', 'GameEvent_ReleaseNormalSpeed',
                         'GameEvent_Create', 'GameEvent_Free', 'GameEvent_Transplant'):
                parts.append(re.search(r'^(?:static )?(?:void |GameEvent \*)' + name + r'\([^\n]*\) \{.*?^}',
                                       text, re.M | re.S)[0])
            fixture = r'''
#include <assert.h>
#include <stdlib.h>
typedef unsigned u32;
typedef int BOOL;
#define TRUE 1
#define FALSE 0
#define SDK_PORT_3DS 1
#define GFL_HeapAllocate(heap, size, ...) malloc(size)
#define GFL_HeapFree free
typedef void GameSystem;
typedef struct GameEvent GameEvent;
typedef int (*GameEventCallback)(GameEvent *, u32 *, void *);
static unsigned holds = 2u; /* An independent battle hold must survive. */
static void NitroPort_SpeedHold(unsigned bit, int on) {
    if (on) holds |= bit; else holds &= ~bit;
}
'''
            fixture += '\n'.join(parts)
            fixture += r'''
int main(void) {
    GameEvent *a = GameEvent_Create(NULL, NULL, NULL, 4);
    GameEvent *b = GameEvent_Create(NULL, a, NULL, 4);
    assert(!a->normalSpeedHeld && !b->normalSpeedHeld);
    GameEvent_HoldNormalSpeed(a);
    GameEvent_HoldNormalSpeed(a);
    GameEvent_HoldNormalSpeed(b);
    assert(sNormalSpeedEvents == 2 && holds == 3u);
    GameEvent_Free(a); /* Replacement's destructor path. */
    assert(sNormalSpeedEvents == 1 && holds == 3u);
    GameEvent_Transplant(b, NULL, 4);
    assert(sNormalSpeedEvents == 0 && holds == 2u);
    GameEvent_HoldNormalSpeed(b);
    GameEvent_Free(b);
    assert(sNormalSpeedEvents == 0 && holds == 2u);
    a = GameEvent_Create(NULL, NULL, NULL, 4);
    GameEvent_Free(a);
    assert(sNormalSpeedEvents == 0 && holds == 2u);
    return 0;
}
'''
            source = root / 'test.c'
            source.write_text(fixture)
            binary = root / 'test'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', str(source), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)

    def test_keypad_repeat_resets_when_entering_menu_speed_hold(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = 'src/gfl/input/input_key.c'
            target = root / relative
            target.parent.mkdir(parents=True)
            commit = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
            target.write_bytes(subprocess.check_output(['git', '-C', str(resolve_upstream_dir('pokebw2')),
                                                       'show', commit + ':' + relative]))
            for name in PATCHES:
                patch = ROOT / name
                if f'--- a/{relative}\n' in patch.read_text():
                    apply_patch(root, patch, include=relative)
            text = target.read_text()
            keypad_struct = re.search(r'^struct KeypadManager \{.*?^};', text, re.M | re.S)[0]
            update_fn = re.search(r'^static void GFL_HIDUpdateKeypad\(SystemUI \*ui\) \{.*?^}', text, re.M | re.S)[0]
            fixture = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
#define SDK_PORT_3DS 1
#define PAD_KEY_UP   0x0040u
#define PAD_KEY_LEFT 0x0020u
#define PAD_KEY_DOWN 0x0080u
typedef struct { u32 from; u32 to; u8 mode; } KeyRemap;
typedef struct KeypadManager KeypadManager;
typedef struct { KeypadManager *km; u32 frameCount; } SystemUI;
''' + keypad_struct + r'''
static u16 sPad;
static int sSpeedHeld;
static int PAD_DetectFold(void) { return 0; }
static u16 PAD_Read(void) { return sPad; }
static KeypadManager *GFL_HIDGetKeypadManager(SystemUI *ui) { return ui->km; }
static void keypressInterpreter(KeypadManager *km) { (void)km; }
static int NitroPort_SpeedHeld(void) { return sSpeedHeld; }
''' + update_fn + r'''
int main(void) {
    KeypadManager km;
    SystemUI ui = { &km, 0 };
    memset(&km, 0, sizeof(km));
    km.repeatWait = 8;
    km.repeatStart = 15;

    /* Hold DOWN during battle fast-forward (bit 2 only -> not a menu hold) until 1 frame before repeat. */
    sSpeedHeld = 2;
    sPad = PAD_KEY_DOWN;
    GFL_HIDUpdateKeypad(&ui);
    assert(km.typed == PAD_KEY_DOWN && km.repeatCounter == 15);
    for (int i = 0; i < 14; i++) {
        GFL_HIDUpdateKeypad(&ui);
        assert(km.typed == 0);
    }
    assert(km.repeatCounter == 1);

    /* Battle command menu opens (bit 8): repeatCounter must reset so no phantom repeat fires. */
    sSpeedHeld = 2 | 8;
    GFL_HIDUpdateKeypad(&ui);
    assert(km.typed == 0);
    assert(km.repeatCounter == 14);

    /* Deliberately continuing to hold DOWN inside the menu still repeats at 1x timing. */
    for (int i = 0; i < 13; i++) {
        GFL_HIDUpdateKeypad(&ui);
        assert(km.typed == 0);
    }
    GFL_HIDUpdateKeypad(&ui);
    assert(km.typed == PAD_KEY_DOWN && km.repeatCounter == 8);

    /* Closing menu and opening a field menu later (bit 1) resets repeat again. */
    sSpeedHeld = 0;
    for (int i = 0; i < 7; i++) {
        GFL_HIDUpdateKeypad(&ui);
    }
    assert(km.repeatCounter == 1);
    sSpeedHeld = 1;
    GFL_HIDUpdateKeypad(&ui);
    assert(km.typed == 0 && km.repeatCounter == 14);
    return 0;
}
'''
            source = root / 'test_keypad.c'
            source.write_text(fixture)
            binary = root / 'test_keypad'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', str(source), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)

    def test_battle_and_field_menu_speed_hold_contracts(self):
        p0002 = (ROOT / 'patches/pokebw2/0002-game-core-runtime-save-and-qol.patch').read_text()
        p0005 = (ROOT / 'patches/pokebw2/0005-wide-field-menus-dialogue-and-banners.patch').read_text()
        p0007 = (ROOT / 'patches/pokebw2/0007-wide-battle-hud-and-messages.patch').read_text()
        capswap = (ROOT / 'compat/boundless-b2/src/bb2_capture_swap.c').read_text()

        # Field subprocesses (PC Box, Name Entry, Town Map, DexNav, etc.) & party list hold 1x; Xtransceiver (259) stays fast-forwardable.
        self.assertIn('if (overlayId != (s32)OVERLAY_ID(259))', p0002)
        self.assertIn('GameEvent_HoldNormalSpeed(event);', p0002)
        self.assertIn('if (menuSpeedHold && !sPrevMenuSpeedHold)', p0002)

        # Y-menu popup, field app calls, move replace, script yes/no & list menus, and shops hold 1x.
        self.assertIn('diff --git a/src/field/event/event_shortcut_menu.c', p0005)
        self.assertIn('diff --git a/src/field/event/event_proc_link.c', p0005)
        self.assertIn('diff --git a/src/field/event/event_pokemon_status.c', p0005)
        self.assertIn('diff --git a/src/field/script/script_command_menu.c', p0005)
        self.assertIn('NitroPort_SpeedHold(64u, 1);', p0005)
        self.assertIn('NitroPort_SpeedHold(64u, 0);', p0005)

        # Battle menus (Command/Moves/Target/YesNo/Rotation/Capture), Battle Bag (16u), Battle Party (32u), and exit cleanup.
        self.assertIn('BattleViewInput_SetMenuSpeedHold(screen);', p0007)
        self.assertIn('NitroPort_SpeedHold(8u, hold);', p0007)
        self.assertIn('NitroPort_SpeedHold(8u, 0);', p0007)
        self.assertIn('NitroPort_SpeedHold(16u, 1);', p0007)
        self.assertIn('NitroPort_SpeedHold(16u, 0);', p0007)
        self.assertIn('NitroPort_SpeedHold(32u, 1);', p0007)
        self.assertIn('NitroPort_SpeedHold(32u, 0);', p0007)
        self.assertIn('NitroPort_SpeedHold(2u | 8u | 16u | 32u, 0);', p0007)

        # Boundless full-party capture swap and static re-roll prompt hold 1x.
        self.assertIn('GameEvent_HoldNormalSpeed(ev);', capswap)
        self.assertIn('GameEvent_HoldNormalSpeed(GSYS_GetNowEvent(w->gsys));', capswap)

        # Pre-game opening/boot/title/intro hold (bit 128u): armed at GameInit & GameSystem_End,
        # released only once the field finishes entering gameplay (EventFieldFirst / EventFieldContinue).
        self.assertEqual(p0002.count('NitroPort_SpeedHold(128u, 1);'), 2)
        self.assertGreaterEqual(p0005.count('NitroPort_SpeedHold(128u, 0);'), 3)

        # Fishing bite hook window (bit 256u): held when Fishing_ShowBite fires, released on hook/timeout/exit.
        self.assertIn('diff --git a/src/field/event/event_fishing.c', p0005)
        self.assertEqual(p0005.count('NitroPort_SpeedHold(256u, 1);'), 1)
        self.assertGreaterEqual(p0005.count('NitroPort_SpeedHold(256u, 0);'), 3)
