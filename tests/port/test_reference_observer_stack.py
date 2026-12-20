from pathlib import Path
import difflib
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from build_melonref import apply_observers


class ObserverStackTests(unittest.TestCase):
    def test_overlapping_observers_upgrade_and_rebuild_without_erasing_edits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source'
            source.mkdir()
            subprocess.run(['git', 'init', '-q', str(source)], check=True)
            target = source / 'core.cpp'
            states = ['line1\nline2\n', 'line1\nobserver1\nline2\n', 'line1\nobserver1\nobserver2\nline2\n']
            target.write_text(states[0])
            subprocess.run(['git', '-C', str(source), 'add', 'core.cpp'], check=True)
            subprocess.run(['git', '-C', str(source), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                            'commit', '-qm', 'fixture'], check=True)
            patches = []
            for i in range(2):
                patch = root / f'observer{i}.patch'
                patch.write_text(''.join(difflib.unified_diff(states[i].splitlines(True), states[i + 1].splitlines(True),
                                                              fromfile='a/core.cpp', tofile='b/core.cpp')))
                patches.append(patch)
            apply_observers(source, patches[:1])
            self.assertEqual(target.read_text(), states[1])
            apply_observers(source, patches)
            self.assertEqual(target.read_text(), states[2])
            apply_observers(source, patches)
            self.assertEqual(target.read_text(), states[2])
            target.write_text(states[2] + 'unrelated work\n')
            with self.assertRaisesRegex(ValueError, 'existing edits left untouched'):
                apply_observers(source, patches)
            self.assertEqual(target.read_text(), states[2] + 'unrelated work\n')

    def test_conflicting_second_file_does_not_partially_modify_first(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source'
            source.mkdir()
            subprocess.run(['git', 'init', '-q', str(source)], check=True)
            for name in ('a.cpp', 'b.cpp'):
                (source / name).write_text('original\n')
            subprocess.run(['git', '-C', str(source), 'add', '.'], check=True)
            subprocess.run(['git', '-C', str(source), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                            'commit', '-qm', 'fixture'], check=True)
            patch = root / 'observer.patch'
            patch.write_text(''.join(''.join(difflib.unified_diff(['original\n'], ['observed\n'],
                                                               fromfile='a/' + name, tofile='b/' + name))
                                     for name in ('a.cpp', 'b.cpp')))
            (source / 'b.cpp').write_text('unrelated work\n')
            with self.assertRaises(ValueError):
                apply_observers(source, [patch])
            self.assertEqual((source / 'a.cpp').read_text(), 'original\n')
            self.assertEqual((source / 'b.cpp').read_text(), 'unrelated work\n')
