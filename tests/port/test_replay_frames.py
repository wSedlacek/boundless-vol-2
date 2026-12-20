from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class ReplayFramesTests(unittest.TestCase):
    def test_field_resets_do_not_drop_every_other_input_update(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'test.c'
            source.write_text('''
#include <assert.h>
#include "replay_frames.h"
int main(void) {
    int last = 0, total = 0, i;
    const int field[] = {1, 0, 1, 0, 1, 0};
    for (i = 0; i < 6; i++) {
        total += ReplayFrames_Advanced(last, field[i]);
        last = field[i];
    }
    assert(total == 6);
    assert(ReplayFrames_Advanced(255, 0) == 1);
    assert(ReplayFrames_Advanced(254, 0) == 2);
    assert(ReplayFrames_Advanced(87, 87) == 0);
    assert(ReplayFrames_Advanced(87, 0) == 1);
    assert(ReplayFrames_Advanced(-1, 0) == 0);
    assert(ReplayFrames_Advanced(-1, 1) == 1);
    return 0;
}
''')
            binary = source.with_suffix('')
            subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                            '-I' + str(ROOT / 'tools' / 'port'), str(source), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)
