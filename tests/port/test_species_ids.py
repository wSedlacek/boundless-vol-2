import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class SpeciesIdsTests(unittest.TestCase):
    def test_native_table_matches_pokedex_entries(self):
        source = (ROOT / 'compat/boundless-b2/src/bb2_species_ids.c').read_text()
        table = re.search(r'kExtNationalDex\[ROM_SPECIES_EXT_COUNT\]\s*=\s*\{([^}]+)\}', source)
        self.assertIsNotNone(table)
        native = {
            710 + row: int(value)
            for row, value in enumerate(re.findall(r'\d+', table.group(1)))
        }

        entries = json.loads((ROOT / 'data/unwritten/base/pokedex_entries.json').read_text())['species']
        expected = {
            entry['rom_sid']: int(national_dex)
            for national_dex, entry in entries.items()
            if entry['rom_sid'] >= 710
        }
        self.assertEqual(native, expected)
        self.assertEqual(sorted(native.values()), list(range(650, 1026)))


if __name__ == '__main__':
    unittest.main()
