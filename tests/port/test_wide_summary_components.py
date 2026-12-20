"""Keep whole Summary components out of decorative repeat strips."""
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
class WideSummaryComponentTests(unittest.TestCase):
    def test_ability_card_is_not_duplicated_and_stars_and_corner_are_not_repeat_strips(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            commit = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
            files = ['src/app/pokemon_status/pokemon_status_system.c', 'include/port_wide_layout.h',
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
            for name in ['sStatusWideUpper', 'sStatusWideStatsUpper']:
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
static int source_at(const Engine *e, int y, int x) {
    PartRun runs[PART_RUNS_MAX]; int n=PartRuns(e,2,y,0,runs),source=-1,found=0;
    for(int i=0;i<n;i++) if(x>=runs[i].c0 && x<runs[i].c1) {
        found++; source=runs[i].col<0?x-e->origin-runs[i].shift:runs[i].col;
    }
    assert(found<=1); return source;
}
int main(void) {
    Engine memo=engine(sStatusWideUpper,NELEMS(sStatusWideUpper));
    Engine stats=engine(sStatusWideStatsUpper,NELEMS(sStatusWideStatsUpper));
    /* The ability badge/card remains one complete component at its original width. */
    for(int x=0;x<320;x++) assert(source_at(&stats,152,x)==(x>=32 && x<288?x-32:-1));
    /* The label stars at source x=60 must appear once, not be copied into the margin. */
    for(int k=0;k<2;k++) {
        const Engine *e=k?&stats:&memo; int stars=0;
        for(int x=0;x<320;x++) stars+=source_at(e,80,x)==60;
        assert(stars==1);
        /* Keep the entire angled corner, including Ribbon's first pixels near x=148. */
        for(int x=144;x<256;x++) assert(source_at(e,32,x+64)==x);
    }
    /* Returning to memo restores the full-width footer, not the stats card profile. */
    for(int x=0;x<32;x++) assert(source_at(&memo,184,x)==x);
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
