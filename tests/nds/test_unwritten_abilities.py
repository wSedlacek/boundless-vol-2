"""Run the production ability policies against a controlled battle-engine interface."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class Vol2AbilityPolicyTests(unittest.TestCase):
    def test_native_policy_contracts(self):
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / 'ability-policy-tests'
            subprocess.run([
                'clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-Inds/overlays', '-Inds/include',
                'nds/overlays/unwritten_abilities.c', 'tests/native/unwritten_abilities_test.c',
                '-o', str(binary),
            ], cwd=ROOT, check=True, capture_output=True, text=True)
            result = subprocess.run([str(binary)], check=True, capture_output=True, text=True)
            self.assertIn('PASS: Vol. II ability policy contracts', result.stdout)


if __name__ == '__main__':
    unittest.main()
