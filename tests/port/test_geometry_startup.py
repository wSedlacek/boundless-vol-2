from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import apply_patch


def body(source, name):
    match = re.search(r'^static void ' + name + r'\([^\n]*\)\s*\{', source, re.M)
    if match is None:
        raise ValueError(name)
    position, depth = match.end(), 1
    while depth:
        depth += (source[position] == '{') - (source[position] == '}')
        position += 1
    return source[match.start():position]


class GeometryStartupTests(unittest.TestCase):
    def test_eager_worker_and_failed_thread_creation(self):
        output = ROOT / 'build/tests'
        output.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output, prefix='geometry-start-') as temporary:
            source = Path(temporary)
            relative = Path('port/game/app/main_3ds.c')
            target = source / relative
            target.parent.mkdir(parents=True)
            target.write_bytes((ROOT / '3ds_port/game/app/main_3ds.c').read_bytes())
            apply_patch(source, ROOT / 'patches/port/0006-classic-app-pipeline.patch',
                        include='port/game/app/main_3ds.c')
            text = target.read_text()
            functions = '\n\n'.join(body(text, name) for name in
                                    ('GxStageBWait', 'GxStageBWake', 'GxStageBMain', 'StartGeometryStageB'))
            (source / 'geometry_startup.inc').write_text(functions)
            binary = source / 'test_startup'
            subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror', '-pthread',
                            '-DPORT_DEBUG=0', '-I' + str(source),
                            str(ROOT / 'tests/port/geometry_startup_fixture.c'), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True, timeout=5)
