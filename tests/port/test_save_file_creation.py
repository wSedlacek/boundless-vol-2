from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
CARD = Path('port/nitro/src/port_card.c')


class SaveFileCreationTests(unittest.TestCase):
    def test_failed_open_and_initialization_preserve_save(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)
            card = source / CARD
            card.parent.mkdir(parents=True)
            card.write_bytes((ROOT / '3ds_port/nitro/src/port_card.c').read_bytes())
            subprocess.run(['git', 'apply', '--include=port/nitro/src/port_card.c',
                            str(ROOT / 'patches/port/0002-nitro-platform-fs-os-options.patch')],
                           cwd=source, check=True)
            contents = card.read_text()
            start = contents.index('static void close_save(void)')
            end = contents.index('static BOOL range_ok', start)
            (source / 'save_file_creation.inc').write_text(contents[start:end])
            binary = source / 'save_file_creation'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', '-I' + str(source),
                            str(ROOT / 'tests/port/save_file_creation_fixture.c'), '-o', str(binary)], check=True)
            subprocess.run([str(binary), str(source / 'save.sav')], check=True, timeout=5)
