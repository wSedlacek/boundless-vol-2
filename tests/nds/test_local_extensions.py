"""Prevent private payload code from leaking across build configurations."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tools.nds.local_extensions import validate_payload_configuration


class PayloadConfigurationTests(unittest.TestCase):
    def test_configuration_must_match_compiled_payload(self):
        original = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                Path('build/nds').mkdir(parents=True)
                marker = Path('build/nds/payload-extension.txt')
                with patch.dict(os.environ, {'BOUNDLESS_LOCAL_EXTENSION': ''}):
                    with self.assertRaises(RuntimeError):
                        validate_payload_configuration()
                    marker.write_text('private/extension.py')
                    with self.assertRaises(RuntimeError):
                        validate_payload_configuration()
                    marker.write_text('')
                    validate_payload_configuration()
                with patch.dict(os.environ, {'BOUNDLESS_LOCAL_EXTENSION': 'private/extension.py'}):
                    with self.assertRaises(RuntimeError):
                        validate_payload_configuration()
                    marker.write_text('private/extension.py')
                    validate_payload_configuration()
            finally:
                os.chdir(original)


if __name__ == '__main__':
    unittest.main()
