from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch


class WidePatternCopyTests(unittest.TestCase):
    def test_pattern_strips_keep_pixels_unscaled_and_do_not_erase_the_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in ('port/nitro/src/port_render2d.c', 'port/nitro/include/nitro_port_wide.h'):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / '3ds_port' / Path(relative).relative_to('port')).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'--- a/{relative}\n' in patch.read_text():
                        apply_patch(root, patch, include=relative)
            text = (root / 'port/nitro/src/port_render2d.c').read_text()
            start = text.index('typedef struct PartRun {')
            code = text[start:text.index('static int PartSegments(', start)]
            fixture = '''#include <assert.h>
#include <string.h>
#include "nitro_port_wide.h"
#define W 256
#define NELEMS(a) (sizeof(a)/sizeof((a)[0]))
typedef struct { int origin, width, nParts; NitroWidePart parts[64]; } Engine;
''' + code + r'''
static int source_at(const Engine *e, int x) {
    PartRun runs[PART_RUNS_MAX];
    int n = PartRuns(e, 1, 80, 0, runs), found = 0, source = -1;
    for (int i = 0; i < n; i++) if (x >= runs[i].c0 && x < runs[i].c1) {
        found++;
        source = runs[i].col >= 0 ? runs[i].col : x - e->origin - runs[i].shift;
    }
    assert(found == 1);
    return source;
}
int main(void) {
    Engine e = {.origin=32, .width=320, .nParts=5, .parts={
        {.kind=NITRO_WIDE_MOVE,.bgs=2,.top=0,.bottom=256,.x0=0,.x1=24,.dx=-32},
        {.kind=NITRO_WIDE_MOVE,.bgs=2,.top=0,.bottom=256,.x0=24,.x1=232,.dx=0},
        {.kind=NITRO_WIDE_MOVE,.bgs=2,.top=0,.bottom=256,.x0=232,.x1=256,.dx=32},
        {.kind=NITRO_WIDE_COPY,.bgs=2,.top=0,.bottom=256,.x0=24,.x1=56,.dx=-32},
        {.kind=NITRO_WIDE_COPY,.bgs=2,.top=0,.bottom=256,.x0=200,.x1=232,.dx=32}}};
    for (int x=0;x<320;x++) {
        int expected=x<24?x:x<56?x:x<264?x-32:x<296?x-64:x-64;
        assert(source_at(&e,x)==expected);
    }
    // Inner item socket 104..151 stays centered and has its original width.
    for (int x=136;x<184;x++) assert(source_at(&e,x)==x-32);
    // A COPY alone leaves its source intact; it only paints the destination.
    e.nParts=1;
    e.parts[0]=(NitroWidePart){.kind=NITRO_WIDE_COPY,.bgs=2,.top=0,.bottom=192,.x0=16,.x1=24,.dx=64};
    assert(source_at(&e,48)==16 && source_at(&e,112)==16);
    return 0;
}
'''
            source = root / 'fixture.c'
            source.write_text(fixture)
            binary = root / 'fixture'
            subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                            '-I' + str(root / 'port/nitro/include'), str(source), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)
