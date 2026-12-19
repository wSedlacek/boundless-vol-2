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
        expect = {130: 'ferocious', 445: 'ferocious', 143: 'calm', 113: 'calm', 79: 'calm',
                  63: 'timid', 767: 'timid', 280: 'timid', 133: 'shy', 25: 'shy', 504: 'shy',
                  16: 'wary', 263: 'wary', 819: 'wary',
                  509: 'territorial', 510: 'aggressive', 610: 'territorial', 611: 'aggressive',
                  612: 'ferocious', 447: 'territorial', 448: 'aggressive', 355: 'aggressive'}
        for dex, tier in expect.items():
            self.assertEqual(BY_DEX[dex]['tier'], tier, BY_DEX[dex]['name'])


class ChaseRuleTests(unittest.TestCase):
    def test_lookup_and_level_rule_in_c(self):
        source = (ROOT / 'src' / 'overworld_qol.c').read_text(encoding='utf-8')
        rule = source[source.index('static const uint8_t s_ow_tier_sight'):source.index('// Level of the first party')]
        rule += source[source.index('static int32_t ow_slot_reaction'):source.index('// Can the encounter')]
        # Pick a PID whose hash gives bias == 0 and sight delta == 0 (sv in {1, 2}) for deterministic boundary tests.
        neutral_pid = None
        for pid in range(1, 10000):
            h = (pid ^ (pid >> 16)) & 0xFFFFFFFF
            h = (h * 0x45D9F3B) & 0xFFFFFFFF
            h = (h ^ (h >> 16)) & 0xFFFFFFFF
            bias = (h & 3) + ((h >> 2) & 3) - 3
            sv = (h >> 4) & 3
            if bias == 0 and sv in (1, 2):
                neutral_pid = pid
                break
        self.assertIsNotNone(neutral_pid)
        cases = []
        for dex, level, lead, want in [
            # Aggressive tiers: chase & outleveled intimidation
            (130, 20, 35, 5), (130, 20, 36, 0), (130, 20, 60, 0),   # ferocious: chases -15, never flees
            (510, 20, 27, 4), (510, 20, 28, 0), (510, 20, 40, -4),  # aggressive: chases -7, flees at +20
            (509, 20, 23, 3), (509, 20, 24, 0), (509, 20, 32, -3),  # territorial: chases -3, flees at +12
            # Calm: never chases, never flees
            (143, 50, 1, 0), (143, 1, 50, 0),
            # Fearful inverse tiers
            (819, 20, 24, 0), (819, 20, 25, -3),                    # wary: flees at +5
            (133, 20, 20, 0), (133, 20, 21, -4),                    # shy: flees at +1
            (63,  20, 15, -5), (63, 20, 14, 0),                     # timid: flees at -5 (even weaker leads)
        ]:
            cases.append(f'    check({BY_DEX[dex]["sid"]}u, {level}u, {lead}u, {neutral_pid}u, {want});')
        # Also verify PID noise produces varied individual outcomes near a boundary (e.g. shy at equal level)
        shy_sid = BY_DEX[133]['sid']
        noise_check = f'''
    int flee_cnt = 0, calm_cnt = 0;
    for (uint32_t p = 1u; p <= 256u; ++p) {{
        uint8_t slot[0x24] = {{0}};
        slot[0x10] = (uint8_t)({shy_sid}u); slot[0x11] = (uint8_t)({shy_sid}u >> 8);
        slot[0x14] = 20u;
        slot[0x1C] = (uint8_t)p; slot[0x1D] = (uint8_t)(p >> 8);
        slot[0x1E] = (uint8_t)(p >> 16); slot[0x1F] = (uint8_t)(p >> 24);
        int32_t r = ow_slot_reaction(slot, 20u);
        if (r < 0) flee_cnt++; else if (r == 0) calm_cnt++;
    }}
    if (flee_cnt == 0 || calm_cnt == 0) {{
        printf("expected PID noise mix near boundary, got flee=%d calm=%d\\n", flee_cnt, calm_cnt);
        exit(1);
    }}
    // Verify chase speed & temperament scaling (neutral PID jitter: ((h>>12)&7)==3 -> 0x3000)
    uint32_t wk = 0;
    uint8_t slow_t = ow_move_pace(5u, 20u, 0x3000u, 0u, 1u, &wk);
    if (wk != 12u || slow_t != 9u) {{ printf("slow pace %u/%u\\n", wk, slow_t); exit(1); }}
    uint8_t norm_t = ow_move_pace(5u, 75u, 0x3000u, 0u, 1u, &wk);
    if (wk != 16u || norm_t != 7u) {{ printf("norm pace %u/%u\\n", wk, norm_t); exit(1); }}
    uint8_t fast_t = ow_move_pace(5u, 125u, 0x3000u, 0u, 1u, &wk);
    if (wk != 20u || fast_t != 2u) {{ printf("fast pace %u/%u\\n", wk, fast_t); exit(1); }}
    uint8_t fer_t  = ow_move_pace(6u, 112u, 0x3000u, 0u, 1u, &wk);
    uint8_t ter_t  = ow_move_pace(4u, 112u, 0x3000u, 0u, 1u, &wk);
    if (fer_t >= ter_t) {{ printf("ferocious should chase harder than territorial: %u vs %u\\n", fer_t, ter_t); exit(1); }}
'''
        program = ('#include <stdint.h>\n#include <stdio.h>\n#include <stdlib.h>\n'
                   f'#include "{ROOT / "src" / "ow_temperament.h"}"\n' + rule + r'''
static void check(uint32_t species, uint32_t level, uint32_t lead, uint32_t pid, int32_t want) {
    uint8_t slot[0x24] = {0};
    slot[0x10] = (uint8_t)species; slot[0x11] = (uint8_t)(species >> 8);
    slot[0x14] = (uint8_t)level;
    slot[0x1C] = (uint8_t)pid; slot[0x1D] = (uint8_t)(pid >> 8);
    slot[0x1E] = (uint8_t)(pid >> 16); slot[0x1F] = (uint8_t)(pid >> 24);
    int32_t got = ow_slot_reaction(slot, lead);
    if (got != want) { printf("species %u L%u vs lead L%u: react %d, want %d\n", species, level, lead, got, want); exit(1); }
}
int main(void) {
''' + '\n'.join(cases) + noise_check + '\n    return 0;\n}\n')
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / 'rule'
            subprocess.run(['cc', '-std=c11', '-x', 'c', '-', '-o', exe], input=program, text=True, check=True)
            subprocess.run([exe], check=True)


if __name__ == '__main__':
    unittest.main()
