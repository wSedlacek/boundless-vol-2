from pathlib import Path
import subprocess
import tempfile
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch
RENDERER = Path('port/nitro/src/port_render2d.c')
HEADER = Path('port/nitro/include/nitro_port_wide.h')


class WideDialogueTests(unittest.TestCase):
    def test_wide_text_and_continue_arrow_use_separate_regions(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)
            for file in (RENDERER, HEADER):
                target = source / file
                target.parent.mkdir(parents=True)
                target.write_bytes((ROOT / '3ds_port' / file.relative_to('port')).read_bytes())
            for name in PATCHES:
                patch = ROOT / name
                for relative in (RENDERER, HEADER):
                    if f'--- a/{relative}\n' in patch.read_text():
                        apply_patch(source, patch, include=str(relative))
            renderer = source / RENDERER
            contents = renderer.read_text()
            start = contents.index('        if (wins[i].widen) {')
            end = contents.index('        /* Where it is on the DS', start)
            fixture = source / 'wide_dialogue.inc'
            fixture.write_text(contents[start:end])
            start = contents.index('static inline u8 WideDialogueIndex(')
            end = contents.index('/* A text BG\'s line', start)
            defines = [line for line in contents.splitlines()
                       if line.startswith(('#define SEG_DIALOGUE ', '#define MAX_SEGMENTS '))]
            (source / 'wide_dialogue_pixels.inc').write_text('\n'.join([*defines, contents[start:end]]))
            binary = source / 'wide_dialogue'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                            '-I' + str(source), '-I' + str(source / HEADER.parent),
                            str(ROOT / 'tests/port/wide_dialogue_fixture.c'),
                            '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True, timeout=5)
