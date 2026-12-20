#!/usr/bin/env python3
"""Exercise the prepared renderer's layout runs against the actual game tables."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile


def check(source):
    renderer = (source / 'port/nitro/src/port_render2d.c').read_text()
    start = renderer.index('typedef struct PartRun {')
    end = renderer.index('static int PartSegments(', start)
    # Keep the production run generator, including its coordinate math and precedence.
    run_code = renderer[start:end]
    tables = []
    for file in (source / 'src').rglob('*.c'):
        for name, body in re.findall(r'static const short (\w+)\[\]\[8\] = \{(.*?)\n\};', file.read_text(), re.S):
            if 'WIDE_MOVE(' in body or 'WIDE_SHOW(' in body:
                tables.append((name, body))
    if len(tables) < 10:
        raise ValueError('Expected prepared whole-screen layouts across the game')
    fixture = '''#include <assert.h>
#include <string.h>
#include "port_wide_layout.h"
#define W 256
#define NELEMS(a) (sizeof(a)/sizeof((a)[0]))
typedef struct { int origin, width, nParts; NitroWidePart parts[64]; } Engine;
''' + run_code
    for name, body in tables:
        fixture += f'static const short {name}[][8] = {{{body}\n}};\n'
    fixture += '''
static void check_table(const short (*table)[8], int count) {
    Engine e = {.origin = 32, .width = 320, .nParts = count};
    PartRun runs[PART_RUNS_MAX];
    for (int i = 0; i < count; i++) {
        const short *row = table[i];
        e.parts[i] = (NitroWidePart){.kind=row[0], .bgs=row[1], .top=row[2], .bottom=row[3],
                                    .x0=row[4], .x1=row[5], .dx=row[6], .col=row[7]};
    }
    const int lines[] = {0, 100, 191, 255, 256, 400, 511};
    for (unsigned line = 0; line < NELEMS(lines); line++) {
        unsigned moved = 0, copied = 0, shown = 0;
        for (int i = 0; i < count; i++) {
            if (table[i][0] == NITRO_WIDE_MOVE && lines[line] >= table[i][2] && lines[line] < table[i][3])
                moved |= table[i][1];
            if (table[i][0] == NITRO_WIDE_SHOW && lines[line] >= table[i][2] && lines[line] < table[i][3])
                shown |= table[i][1];
            if (table[i][0] == NITRO_WIDE_COPY && lines[line] >= table[i][2] && lines[line] < table[i][3])
                copied |= table[i][1];
        }
        for (int bg = 0; bg < 4; bg++) {
            if (!((moved | shown) & (1u << bg))) continue;
            int n = PartRuns(&e, bg, lines[line], 0, runs);
            assert(n > 0);
            if (shown & (1u << bg)) for (int x = 0; x < e.width; x++) {
                int covered = 0;
                for (int i = 0; i < n; i++) if (x >= runs[i].c0 && x < runs[i].c1) covered++;
                assert(covered == 1);
            }
            for (int source_x = 0; source_x < 256; source_x++) {
                int found = 0;
                for (int i = 0; i < n; i++) {
                    if (runs[i].col >= 0) continue;
                    int output_x = e.origin + source_x + runs[i].shift;
                    if (output_x >= runs[i].c0 && output_x < runs[i].c1) found++;
                }
                assert((copied & (1u << bg)) ? found >= 1 : found == 1);
            }
        }
    }
}
int main(void) {
'''
    for name, _ in tables:
        fixture += f'check_table({name}, NELEMS({name}));\n'
    fixture += 'return 0; }\n'
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary)
        (path / 'check.c').write_text(fixture)
        subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', '-DSDK_PORT_3DS',
                        '-I' + str(source / 'include'), '-I' + str(source / 'port/nitro/include'),
                        str(path / 'check.c'), '-o', str(path / 'check')], check=True)
        subprocess.run([str(path / 'check')], check=True)
    print(f'{len(tables)} production layout tables preserve canonical columns across visible/scrolling rows; duplication allowed only on declared decorative COPY layers')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='fully prepared disposable source tree')
    check(parser.parse_args().source.resolve())
