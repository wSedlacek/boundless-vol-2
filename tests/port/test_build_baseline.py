from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from build_baseline import undefined_symbols


class LinkInspectionTests(unittest.TestCase):
    def test_required_symbols_are_not_hidden_by_optional_hooks(self):
        required, weak = undefined_symbols('         w userAppInit\n         U MissingService\n         v optionalData\n')
        self.assertEqual(required, ['MissingService'])
        self.assertEqual(weak, ['userAppInit', 'optionalData'])

    def test_fully_resolved_binary(self):
        self.assertEqual(undefined_symbols(''), ([], []))

    def test_unrecognized_tool_output_fails_closed(self):
        with self.assertRaises(ValueError):
            undefined_symbols('nm: corrupt input')
