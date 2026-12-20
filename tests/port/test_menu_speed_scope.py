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
