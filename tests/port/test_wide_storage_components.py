"""Keep upper storage cards, text and decorative gutters separate."""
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
class WideStorageComponentTests(unittest.TestCase):
    def test_storage_text_and_cards_keep_their_complete_width(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            commit = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
            files = ['src/app/box/box_main.c', 'include/port_wide_layout.h',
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
            for name in ['sBoxWideSub']:
                tables.append(re.search(r'static const short '+name+r'\[\]\[8\] = \{.*?\n};', system, re.S)[0])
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
static int source_at(const Engine *e, int bg, int y, int x) {
    PartRun runs[PART_RUNS_MAX]; int n=PartRuns(e,bg,y,0,runs),source=-1,found=0;
    for(int i=0;i<n;i++) if(x>=runs[i].c0 && x<runs[i].c1) {
        found++; source=runs[i].col<0?x-e->origin-runs[i].shift:runs[i].col;
    }
    assert(found<=1); return source;
}
int main(void) {
    Engine e=engine(sBoxWideSub,NELEMS(sBoxWideSub));
    // Entire 240px title bitmap, including long mode labels, stays in one piece.
    for(int x=8;x<248;x++) assert(source_at(&e,0,12,x)==x);
    for(int y=32;y<192;y++) {
        // Species/nickname/level/nature/ability/item data stays with its left card.
        for(int x=8;x<136;x++) assert(source_at(&e,0,y,x)==x);
        // Moves label and four move names stay inside the complete right card.
        for(int x=152;x<240;x++) assert(source_at(&e,0,y,x+64)==x);
    }
    // The cyan title and upper white card aren't copied as background strips.
    for(int x=0;x<152;x++) assert(source_at(&e,1,8,x)==x);
    for(int x=0;x<144;x++) assert(source_at(&e,1,48,x)==x);
    // The full moves-card left border and right corner are retained.
    for(int x=144;x<256;x++) assert(source_at(&e,1,152,x+64)==x);
    // The real left card's two vertical border columns may appear only once.
    for(int source=136;source<138;source++) {
        int found=0;
        for(int x=0;x<320;x++) found+=source_at(&e,1,152,x)==source;
        assert(found==1);
    }
    // Added space uses only verified 6px patterned gutters for each row family.
    for(int x=160;x<224;x++) assert(source_at(&e,1,8,x)==160+(x-160)%6);
    for(int x=152;x<216;x++) assert(source_at(&e,1,48,x)==152+(x-152)%6);
    for(int x=144;x<208;x++) assert(source_at(&e,1,152,x)==138+(x-144)%6);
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
