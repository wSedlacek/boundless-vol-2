"""Host tests for shared/gym_field_rules.h and C-vs-JSON parity across Vol. II & Unwritten."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.unwritten.gym_fields import (
    FIELD_BY_SLUG,
    GFR_MSG_BASE,
    GYM_FIELDS,
    battle_start_message_overrides,
    parse_c_gym_field_tables,
)

ROOT = Path(__file__).resolve().parents[2]
NATIVE_SRC = ROOT / 'tests' / 'native' / 'gym_field_rules.c'


class TestGymFieldRules(unittest.TestCase):
    def _run_native(self, extra_flags: list[str]) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / 'gym_field_rules'
            cmd = [
                'cc', '-std=c11', '-Wall', '-Wextra', '-Werror',
                f'-I{ROOT / "shared"}', *extra_flags,
                str(NATIVE_SRC), '-o', str(exe),
            ]
            subprocess.run(cmd, check=True)
            res = subprocess.run([str(exe)], check=True, capture_output=True, text=True)
            self.assertIn('OK', res.stdout)

    def test_native_rules_vol2_mode(self) -> None:
        self._run_native([])

    def test_native_rules_unwritten_mode(self) -> None:
        self._run_native(['-DGFR_INCLUDE_UNWRITTEN=1'])

    def test_distinct_gym_rules(self) -> None:
        base, campaign = parse_c_gym_field_tables()
        fields = {**base, **campaign}
        # Count each location once across versions, badge orders and difficulties.
        gyms = [
            *range(153, 161), 1059, 1061, 1070, 1086, 1108, 1141, 1153, 1213,
            1109, 1110, 1111, 1112, 1146, 1147, 1181, 1182, 1355, 1365, 1475,
            2317, 2321, *range(2386, 2392),
        ]
        self.assertEqual(len({fields[tid] for tid in gyms}), len(gyms))
        for rematch, leader in enumerate((2390, 2388, 2391, 2321, 2386, 2317, 2387, 2389), 2924):
            self.assertEqual(fields[rematch], fields[leader])

    def test_c_tables_match_vol2_and_unwritten_json(self) -> None:
        v2_c, v3_c = parse_c_gym_field_tables()

        v2_json: dict[int, str] = {}
        for fn in ('trainers_unova.json', 'trainers_johto.json'):
            data = json.loads((ROOT / 'data' / 'unwritten' / 'base' / fn).read_text(encoding='utf-8'))
            for tr in data['trainers']:
                if 'field_effect' in tr:
                    self.assertIn(tr['field_effect'], FIELD_BY_SLUG)
                    v2_json[int(tr['id'])] = tr['field_effect']
        self.assertEqual(v2_c, v2_json)

        v3_json: dict[int, str] = {}
        j_opt = json.loads((ROOT / 'data' / 'unwritten' / 'johto_option_a_trainers.json').read_text(encoding='utf-8'))
        for b in j_opt['story_bosses']:
            if 'field_effect' in b:
                self.assertIn(b['field_effect'], FIELD_BY_SLUG)
                v3_json[int(b['id'])] = b['field_effect']
        bw1 = json.loads((ROOT / 'data' / 'unwritten' / 'bw1_trainers.json').read_text(encoding='utf-8'))
        for b in bw1['boss_overrides']:
            if 'field_effect' in b:
                self.assertIn(b['field_effect'], FIELD_BY_SLUG)
                v3_json[1344 + int(b['bw1_trainer_id'])] = b['field_effect']
        sinnoh = json.loads((ROOT / 'data/unwritten/sinnoh_trainers.json').read_text())
        slugs = {field.enum_name: field.slug for field in GYM_FIELDS}
        for group in ('gym_leaders', 'league', 'rematches', 'team_galactic'):
            for trainer in sinnoh[group]:
                if trainer.get('field_rule'):
                    v3_json[trainer['id']] = slugs[trainer['field_rule']]
        self.assertEqual(v3_c, v3_json)

    def test_gym_teams_can_trigger_their_field(self) -> None:
        data = ROOT / 'data/unwritten'
        base = json.loads((data / 'base/trainers_unova.json').read_text())
        campaign = json.loads((data / 'trainer_teams.json').read_text())
        for teams in ({int(t['id']): t for t in base['trainers']}, {int(k): v for k, v in campaign.items()}):
            for ids, triggers in (
                ((171, 172, 156, 764), {'Work Up', 'Charge', 'Defense Curl'}),
                ((178, 179, 157, 765), {'Round', 'Echoed Voice', 'Hyper Voice', 'Snarl', 'Uproar'}),
                ((735, 736, 737, 154, 766), {'Sticky Web', 'Pounce', 'String Shot', 'Rock Tomb', 'Electroweb'}),
                ((207, 208, 148, 153, 767), {'Volt Switch', 'U-turn', 'Flip Turn'}),
            ):
                for tid in ids:
                    moves = {move for mon in teams[tid]['pokemon'] for move in mon['moves']}
                    self.assertTrue(moves & triggers, f'tr_{tid} cannot demonstrate its field')

    def test_battle_start_messages_fit_ds_box(self) -> None:
        msgs = battle_start_message_overrides()
        self.assertEqual(len(msgs), 40)
        self.assertEqual(min(msgs), GFR_MSG_BASE)
        self.assertEqual(max(msgs), GFR_MSG_BASE + 39)
        for mid, text in msgs.items():
            for line in text.split('\n'):
                self.assertLessEqual(len(line), 40, f'msg {mid} line too long: {line!r}')
        self.assertEqual(len(GYM_FIELDS), 44)


if __name__ == '__main__':
    unittest.main()
