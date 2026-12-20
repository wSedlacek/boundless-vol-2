from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from run_resident_replay import FILES, preserve_controls, validate_presentation_trace


class ResidentReplayRunnerTests(unittest.TestCase):
    def test_restores_controls_and_removes_new_files_after_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            replay, backup = root / 'replay', root / 'backup'
            replay.mkdir()
            backup.mkdir()
            original = {name: ('original-' + name).encode() for name in FILES[::2]}
            for name, contents in original.items():
                (replay / name).write_bytes(contents)
            with self.assertRaisesRegex(RuntimeError, 'interrupted'):
                with preserve_controls(replay, backup):
                    for name in FILES:
                        (replay / name).write_bytes(b'test run')
                    raise RuntimeError('interrupted')
            self.assertEqual({p.name: p.read_bytes() for p in replay.iterdir()}, original)
            self.assertEqual({p.name: p.read_bytes() for p in backup.iterdir()}, original)

    def test_refuses_a_save_symlink_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            replay, backup = root / 'replay', root / 'backup'
            replay.mkdir()
            backup.mkdir()
            original = root / 'regular-save.sav'
            original.write_bytes(b'player save')
            (replay / 'save.sav').symlink_to(original)
            with self.assertRaisesRegex(ValueError, 'regular file'):
                with preserve_controls(replay, backup):
                    self.fail('must refuse before entering the run')
            self.assertEqual(original.read_bytes(), b'player save')
            self.assertEqual(list(backup.iterdir()), [])

    def test_rejects_overflowed_or_incomplete_presentation_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            trace = Path(directory) / 'capture.raw.trace.tsv'
            columns = 'tick\tvblank\tkind\tscreen\tstamp\tseq\ttarget\tserial\tbright\thash_or_done\n'
            row = '1\t2\t3\t1\t4\t5\t6\t7\t0\t8\n'
            trace.write_text('# first_vblank=2 records=1 capacity=4096; schema\n' + columns + row)
            self.assertEqual(validate_presentation_trace(trace)['records'], 1)
            trace.write_text('# first_vblank=2 records=4097 capacity=4096; schema\n' + columns + row)
            with self.assertRaisesRegex(ValueError, 'overflowed'):
                validate_presentation_trace(trace)
            trace.write_text('# first_vblank=2 records=2 capacity=4096; schema\n' + columns + row)
            with self.assertRaisesRegex(ValueError, 'incomplete'):
                validate_presentation_trace(trace)
