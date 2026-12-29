"""Run campaign invariants in CI using only tracked data and the guide archive."""
import json
import math
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]


def read(name):
    return json.loads((ROOT / name).read_bytes())


class CampaignSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = read('data/unwritten/base/progression_policy.json')
        cls.snapshot = read('research/snapshots/campaign_snapshot.json')

    def test_every_season_and_lost_area(self):
        floors = self.policy['grass_floors']
        gyms = self.snapshot['gyms']
        self.assertEqual(len(gyms), 16)
        self.assertCountEqual([str(g['id']) for g in gyms], floors)
        seasons = ['spring', 'summer', 'autumn', 'winter']
        for gym in gyms:
            for season, rolls in zip(seasons, gym['seasons'], strict=True):
                with self.subTest(gym=gym['name'], season=season):
                    self.assertTrue(all(0 < p <= 1 for p in rolls.values()))
                    strongest = max(rolls, key=rolls.get)
                    for lost, minimum in enumerate(floors[str(gym['id'])][season]):
                        odds = 1 - math.prod(1 - p for area, p in rolls.items() if not lost or area != strongest)
                        self.assertGreaterEqual(round(odds, 6), minimum)

    def test_declared_prizes(self):
        routes = read('data/unwritten/base/trainers_routes.json')['trainers']
        by_id = {t['id']: t for t in routes}
        prizes = self.snapshot['prizes']
        self.assertCountEqual([r['id'] for r in prizes if r['location']],
                              [t['id'] for t in routes if t.get('victory_item')])
        for prize in prizes:
            t = by_id[prize['id']]
            self.assertEqual((prize['name'], prize['split']), (t['name'], t['split']))
            if prize['location']:
                self.assertEqual((prize['prize'], prize['location']), (t['victory_item'], t['victory_location']))

    def test_guide_progression(self):
        with zipfile.ZipFile(ROOT / 'data/guide/guide_assets.zip') as archive:
            def table(stem):
                name, = [n for n in archive.namelist() if n.startswith('public/data/' + stem + '.')]
                return json.loads(archive.read(name))
            dex, core, parties = table('dex'), table('core'), table('tr_mons')
            self.assertCountEqual([m['i'] for m in dex], [m['i'] for m in table('dex_idx')])
        base = {m['n']: m for m in dex if m['f'] == 0}
        moves = core['MOVES']
        for _, name, move, level in self.policy['moves']:
            self.assertIn((level, move), [(lv, moves[str(mid)][0]) for lv, mid, *_ in base[name]['ls']], name)
        for _, _, name, child, level in self.policy['evolutions']:
            self.assertIn((base[child]['i'], f'Lv {level}'),
                          [(i, condition) for i, condition, *_ in core['EVO_EDGES'][str(base[name]['i'])]])
        for tid, move, minimum in self.policy['setters']:
            setters = [m for m in parties.values() if m['tid'] == tid
                       and any(moves[str(mid)][0] == move for mid in m['mvs'])]
            self.assertGreaterEqual(len(setters), minimum)
