"""Preserve whole registration cards and the centered cover while extending backgrounds."""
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
class WideRegistrationComponentTests(unittest.TestCase):
    def test_registration_keeps_cards_and_text_aligned(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            commit = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
            files = ['src/app/pokedex/pokedex_registration_graphic.c', 'include/port_wide_layout.h',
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
            for name in ['sPokedexRegistrationWideMain']:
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
    Engine e=engine(sPokedexRegistrationWideMain,NELEMS(sPokedexRegistrationWideMain));
    // Centered title and body/description text stay aligned across all rows.
    for(int y=0;y<192;y++) for(int x=0;x<256;x++) {
        assert(source_at(&e,3,y,x+32)==x);
    }
    // Header ends reach both edges; added space comes from its plain middle.
    for(int x=0;x<128;x++) assert(source_at(&e,2,8,x)==x);
    for(int x=128;x<192;x++) assert(source_at(&e,2,8,x)==128);
    for(int x=128;x<256;x++) assert(source_at(&e,2,8,x+64)==x);
    // Middle band: left ruler docks at canvas 0..7, flanges extend across both margins, card stays centered.
    for(int y=24;y<128;y++) {
        for(int x=0;x<8;x++) assert(source_at(&e,2,y,x)==x);
        for(int x=8;x<40;x++) assert(source_at(&e,2,y,x)==8);
        for(int x=8;x<256;x++) assert(source_at(&e,2,y,x+32)==x);
        for(int x=288;x<320;x++) assert(source_at(&e,2,y,x)==255);
    }
    // Bottom description bar reaches both edges; its left accent tab docks left while the card bottom stays centered.
    for(int y=128;y<192;y++) {
        for(int x=0;x<64;x++) assert(source_at(&e,2,y,x)==x);
        for(int x=64;x<96;x++) assert(source_at(&e,2,y,x)==64);
        for(int x=64;x<256;x++) assert(source_at(&e,2,y,x+32)==x);
        for(int x=288;x<320;x++) assert(source_at(&e,2,y,x)==255);
    }
    // Cover glow is unchanged. Only the plain teal edges extend.
    for(int x=0;x<256;x++) assert(source_at(&e,1,80,x+32)==x);
    for(int x=0;x<32;x++) assert(source_at(&e,1,80,x)==0);
    for(int x=288;x<320;x++) assert(source_at(&e,1,80,x)==255);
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
