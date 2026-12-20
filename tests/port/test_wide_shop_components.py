"""Keep complete shop list and quantity components intact in their respective states."""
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
class WideShopComponentTests(unittest.TestCase):
    def test_list_and_quantity_use_their_own_component_boundaries(self):
        self.check_components('src/field/script/script_command_shop.c', 'sShopWideMain', 'sShopWideAmount')

    def test_join_avenue_keeps_list_and_confirmation_components_intact(self):
        self.check_components('src/field/script_facility/script_facility_script_command_join_avenue_shop.c',
                              'sJoinAvenueShopWideMain', 'sJoinAvenueShopWideConfirm')

    def check_components(self, game_file, list_table, confirm_table):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            commit = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
            files = [game_file, 'include/port_wide_layout.h',
                     'port/nitro/include/nitro_port_wide.h', 'port/nitro/src/port_render2d.c']
            for rel in files:
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                if rel.startswith('src/'):
                    path.write_bytes(subprocess.check_output(['git', '-C', str(resolve_upstream_dir('pokebw2')),
                                                             'show', commit + ':' + rel]))
                elif rel.startswith('port/'):
                    path.write_bytes((ROOT / '3ds_port' / Path(rel).relative_to('port')).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'+++ b/{rel}\n' in patch.read_text():
                        apply_patch(root, patch, include=rel)
            renderer = (root / files[-1]).read_text()
            code = renderer[renderer.index('typedef struct PartRun {'):renderer.index('static int PartSegments(')]
            system = (root / files[0]).read_text()
            tables = []
            for name in [list_table, confirm_table]:
                tables.append(re.search(r'static const short '+name+r'\[\]\[8\] = \{.*?\n};', system, re.S)[0].replace(name, ['sShopWideMain', 'sShopWideAmount'][len(tables)]))
            fixture = '''#include <assert.h>
#include <string.h>
#include "port_wide_layout.h"
#define W 256
#define NELEMS(a) (sizeof(a)/sizeof((a)[0]))
typedef struct { int origin, width, nParts; NitroWidePart parts[64]; } Engine;
''' + code + '\n'.join(tables) + r'''
static Engine engine(const short (*table)[8], int count) {
    Engine e = {.origin=32, .width=320, .nParts=count};
    for (int i=0;i<count;i++) {
        const short *r=table[i];
        e.parts[i]=(NitroWidePart){.kind=r[0],.bgs=r[1],.top=r[2],.bottom=r[3],.x0=r[4],.x1=r[5],.dx=r[6],.col=r[7]};
    }
    return e;
}
static int source_bg(const Engine *e, int bg, int y, int x) {
    PartRun runs[PART_RUNS_MAX]; int n=PartRuns(e,bg,y,0,runs),source=-1,found=0;
    for(int i=0;i<n;i++) if(x>=runs[i].c0 && x<runs[i].c1) {
        found++; source=runs[i].col<0?x-e->origin-runs[i].shift:runs[i].col;
    }
    assert(found<=1); return source;
}
static int source_at(const Engine *e,int y,int x) { return source_bg(e,1,y,x); }
int main(void) {
    Engine list=engine(sShopWideMain,NELEMS(sShopWideMain));
    Engine amount=engine(sShopWideAmount,NELEMS(sShopWideAmount));
    // Each list row keeps its entire name, TM/move label and price together.
    // In particular, row 120 must not inherit the quantity mode's split.
    for(int y=8;y<136;y++) for(int x=96;x<248;x++)
        assert(source_at(&list,y,x+64)==x);
    // Currency and its complete header stay docked left in both modes.
    for(int x=0;x<80;x++) {
        assert(source_at(&list,24,x)==x);
        assert(source_at(&amount,24,x)==x);
    }
    // Bag count and amount/total have separate intact frames in quantity mode.
    for(int y=112;y<144;y++) {
        for(int x=0;x<136;x++) assert(source_at(&amount,y,x)==x);
        for(int x=136;x<256;x++) assert(source_at(&amount,y,x+64)==x);
    }
    // The blue vertical edge belongs to the right list, not the currency column.
    // Moving it left leaves a spurious line through the view of the field.
    for(int y=0;y<144;y++) {
        for(int x=80;x<256;x++) assert(source_bg(&list,2,y,x+64)==x);
        for(int x=80;x<144;x++) assert(source_bg(&list,2,y,x)==0);
    }
    // Returning to browse restores the list instead of retaining quantity rows.
    for(int x=96;x<248;x++) assert(source_at(&list,128,x+64)==x);
    return 0;
}
'''
            path = root / 'fixture.c'
            path.write_text(fixture)
            binary = root / 'fixture'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', '-DSDK_PORT_3DS',
                            '-I'+str(root/'include'), '-I'+str(root/'port/nitro/include'),
                            str(path), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)
