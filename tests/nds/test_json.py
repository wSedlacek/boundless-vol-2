"""Check tracked JSON without unpacking assets or loading a ROM."""
import json
from pathlib import Path
import subprocess
import unittest


class TrackedJsonTests(unittest.TestCase):
    def test_tracked_json(self):
        root = Path(__file__).resolve().parents[2]
        files = subprocess.check_output(['git', 'ls-files', '-z', '*.json'], cwd=root)
        for name in files.decode().split('\0'):
            if name:
                with self.subTest(path=name):
                    json.loads((root / name).read_bytes())
