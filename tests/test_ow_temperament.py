"""Overworld temperament audit (data/ow_temperament.json -> src/ow_temperament.h) and the
chase rule in src/overworld_qol.c. ROM-free."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import ow_temperament as ot  # noqa: E402

DOC = json.loads((ROOT / 'data' / 'ow_temperament.json').read_text(encoding='utf-8'))
BY_DEX = {row['dex']: row for row in DOC['species']}


class TemperamentDataTests(unittest.TestCase):
    def test_header_matches_json(self):
        header = (ROOT / 'src' / 'ow_temperament.h').read_text(encoding='utf-8')
        self.assertEqual(header, ot.render_header(ot.tiers_from_json()),
                         'src/ow_temperament.h is stale; run tools/ow_temperament.py')

    def test_every_species_once(self):
        self.assertEqual(sorted(BY_DEX), list(range(1, 1026)))
        self.assertEqual(len({row['sid'] for row in DOC['species']}), 1025)

    def test_legendaries_never_chase(self):
        for dex in ot.SPECIAL:
            self.assertEqual(BY_DEX[dex]['tier'], 'calm', BY_DEX[dex]['name'])

    def test_every_wild_species_was_reviewed(self):
        unreviewed = [row['name'] for row in DOC['species'] if row['wild'] and row['source'] == 'evidence']
        self.assertEqual(unreviewed, [])

    def test_known_temperaments(self):
        expect = {130: 'ferocious', 445: 'ferocious', 25: 'calm', 143: 'calm', 113: 'calm',
                  509: 'territorial', 510: 'aggressive', 610: 'territorial', 611: 'aggressive',
                  612: 'ferocious', 447: 'territorial', 448: 'aggressive', 355: 'aggressive'}
        for dex, tier in expect.items():
            self.assertEqual(BY_DEX[dex]['tier'], tier, BY_DEX[dex]['name'])


class ChaseRuleTests(unittest.TestCase):
    def test_lookup_and_level_rule_in_c(self):
        source = (ROOT / 'src' / 'overworld_qol.c').read_text(encoding='utf-8')
        rule = source[source.index('static const uint8_t s_ow_tier_sight'):source.index('// Level of the first party')]
        rule += source[source.index('static uint32_t ow_slot_sight'):source.index('// Can the encounter')]
        cases = []
        for dex, level, lead, sight in [
            (130, 20, 35, 5), (130, 20, 36, 0),     # ferocious: margin 15, sight 5
            (510, 20, 27, 4), (510, 20, 28, 0),     # aggressive: margin 7, sight 4
            (509, 20, 23, 3), (509, 20, 24, 0),     # territorial: margin 3, sight 3
            (25, 50, 1, 0),                         # calm never chases
        ]:
            cases.append(f'    check({BY_DEX[dex]["sid"]}u, {level}u, {lead}u, {sight}u);')
        program = ('#include <stdint.h>\n#include <stdio.h>\n#include <stdlib.h>\n'
                   f'#include "{ROOT / "src" / "ow_temperament.h"}"\n' + rule + r'''
static void check(uint32_t species, uint32_t level, uint32_t lead, uint32_t want) {
    uint8_t slot[0x18] = {0};
    slot[0x10] = (uint8_t)species; slot[0x11] = (uint8_t)(species >> 8);
    slot[0x14] = (uint8_t)level;
    uint32_t got = ow_slot_sight(slot, lead);
    if (got != want) { printf("species %u L%u vs lead L%u: sight %u, want %u\n", species, level, lead, got, want); exit(1); }
}
int main(void) {
''' + '\n'.join(cases) + '\n    return 0;\n}\n')
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / 'rule'
            subprocess.run(['cc', '-std=c11', '-x', 'c', '-', '-o', exe], input=program, text=True, check=True)
            subprocess.run([exe], check=True)


if __name__ == '__main__':
    unittest.main()
