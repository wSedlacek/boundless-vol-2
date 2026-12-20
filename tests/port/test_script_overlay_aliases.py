"""Retained VM tables must follow a resident overlay's retail entry aliases."""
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


@unittest.skipUnless((resolve_upstream_dir('pokebw2') / '.git').exists(), 'bootstrap pinned game')
class ScriptOverlayAliasTests(unittest.TestCase):
    def test_existing_vm_follows_shop_load_unload_and_keeps_other_commands(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rel = 'src/field/script_facility/script_facility_script_command_join_avenue_table.c'
            path = root / rel
            path.parent.mkdir(parents=True)
            commit = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
            path.write_bytes(subprocess.check_output(['git', '-C', str(resolve_upstream_dir('pokebw2')),
                                                     'show', commit + ':' + rel]))
            for name in PATCHES:
                patch = ROOT / name
                if f'+++ b/{rel}\n' in patch.read_text():
                    apply_patch(root, patch, include=rel)
            production = re.sub(r'^#include .*\n', '', path.read_text(), flags=re.M)
            handlers = set(re.findall(r'\bScriptCommand_\w+', production))
            excluded = {'ScriptCommand_JoinAvenue_TalkOrShop', 'ScriptCommand_JoinAvenue_StartTalk',
                        'ScriptCommand_JoinAvenueShop_Open'}
            stubs = '\n'.join(f'BOOL {name}(VM *v, FieldScriptEnv *e) {{(void)v;(void)e;return 0;}}'
                              for name in sorted(handlers - excluded))
            fixture = r'''
#include <assert.h>
#define SDK_PORT_3DS 1
typedef int BOOL;
typedef struct {int token;} VM;
typedef struct {int token;} FieldScriptEnv;
typedef BOOL (*FieldScriptCommand)(VM *, FieldScriptEnv *);
static int loaded, talk_calls, shop_calls;
static BOOL NitroPort_IsOverlayLoaded(unsigned id) {assert(id==60); return loaded;}
static BOOL ScriptCommand_JoinAvenue_StartTalk(VM *v, FieldScriptEnv *e) {
    assert(v->token==13 && e->token==29);talk_calls++;return 17;
}
static BOOL ScriptCommand_JoinAvenueShop_Open(VM *v, FieldScriptEnv *e) {
    assert(v->token==13 && e->token==29);shop_calls++;return 23;
}
''' + stubs + '\n' + production + r'''
int main(void) {
    VM vm={13}; FieldScriptEnv env={29};
    // Capture once, as VM_Create does before the script swaps overlays.
    const FieldScriptCommand *retained=JOIN_AVENUE_SCRIPT_COMMANDS;
    assert(retained[1]==ScriptCommand_JoinAvenue_EndTalk);
    assert(retained[10]==ScriptCommand_JoinAvenue_AddPopularity);
    assert(retained[12]==ScriptCommand_JoinAvenue_SaveShopId);
    assert(retained[0](&vm,&env)==17 && retained[11](&vm,&env)==17);
    loaded=1;
    assert(retained[0](&vm,&env)==23 && retained[11](&vm,&env)==23);
    assert(talk_calls==2 && shop_calls==2);
    assert(retained[1](&vm,&env)==0);
    loaded=0;
    assert(retained[0](&vm,&env)==17 && retained[11](&vm,&env)==17);
    loaded=1;
    assert(retained[11](&vm,&env)==23);
    assert(talk_calls==4 && shop_calls==3);
    return 0;
}
'''
            source = root / 'fixture.c'
            source.write_text(fixture)
            binary = root / 'fixture'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', str(source),
                            '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)
