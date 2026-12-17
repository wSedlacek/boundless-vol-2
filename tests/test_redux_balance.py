"""Small boundary tests for the research audit, independent of the ROM."""
import json
import struct
import unittest
from types import SimpleNamespace
from collections import Counter
from itertools import permutations

from tools.guide.mart_directory import validate_shop_directory
from tools.guide.redux_facts import validate_battle_advice
from tools.redux_matchups import blocked_by, check_battle_facts, check_campaign, multiplier
from tools.redux_preparation import training_ledger, recovery_budget, ACT_II, overworld_routes, battles, campaign_wallet, ceilings, feasible_party
from pathlib import Path

from tools.redux_balance import Audit, activation_path, first_encounter_odds, priority_defense, independent_count, item_issue, search_cost, team_plan
from tools.redux_lib import REDUX_DATA_DIR
from tools.redux_items import audit_items, special_rewards


class BalanceTests(unittest.TestCase):
    def test_double_quota_and_opening_abilities(self):
        def rows(name, field):
            return json.loads((Path(REDUX_DATA_DIR) / (name + '.json')).read_text())[field]
        trainers = {t['id']: t for f in ('unova', 'johto', 'routes')
                    for t in rows('trainers_' + f, 'trainers')}
        ms = rows('curriculum', 'milestones')
        headers = SimpleNamespace(files={t: bytes([0, 0, 1] + [0]*9 + [135]) for t in trainers})
        self.assertEqual(len(check_campaign(ms, trainers, headers)), 7)
        trainers[161]['pokemon'][0]['ability'] = 'Intimidate'
        with self.assertRaisesRegex(ValueError, 'Opening duel'):
            check_campaign(ms, trainers, headers)
        trainers[161]['pokemon'][0]['ability'] = 'Rock Head'
        trainers[858]['battle_format'] = 'Single'
        next(m for m in ms if m['trainer_ids']['Normal'] == 858).pop('pair_plan')
        with self.assertRaisesRegex(ValueError, 'multi milestones'):
            check_campaign(ms, trainers, headers)

    def test_recovery_is_cumulative(self):
        a = dict(tier=1, unverified=[], available_seasons=['spring'], capture_scenario=200,
                 candy_scenario=0, consumables={}, machine_costs={}, levels=[9, 10], species='Test')
        windows = [dict(split=9, verification_level=10, answers=[a], trainer=t, boss=str(t))
                   for t in (1141, 1238, 834)]
        with self.assertRaisesRegex(ValueError, 'cumulative'):
            recovery_budget(windows, {'spring': [{'remaining': 4199}]}, 1200)
        stress = recovery_budget(windows, {'spring': [{'remaining': 4200}]}, 1200)
        self.assertEqual(stress['spring']['consecutive'][-1]['remaining'], 0)

    def test_advice_uses_actual_mega_and_tm_bits(self):
        self.assertEqual(multiplier('Water', ['Ground', 'Rock']), 4)
        names = ['Gardevoir', 'Metagross', 'Togekiss', 'Jellicent']
        lut = SimpleNamespace(species_names=names, species_id=names.index, item_id=lambda _: 7)
        trainers = {41: dict(pokemon=[dict(species='Gardevoir', item='Gardevoirite'), dict(species='Metagross')])}
        spec = dict(key='test', normal_tid=41, gimmick='', strategies=[])
        def verify(signature):
            validate_battle_advice(spec, dict(signature=signature), trainers, lut, {(0, 7): 1},
                                   {61: dict(mid=261, move='Will-O-Wisp')}, lambda sid, mid: sid == 3)
        verify('Mega Gardevoir')
        with self.assertRaisesRegex(ValueError, 'unavailable Megas'):
            verify('Tough Claws Mega Metagross')
        spec['strategies'] = [('Burn', 'Togekiss (Route 14) or Jellicent with TM61 Will-O-Wisp.', '')]
        with self.assertRaisesRegex(ValueError, 'Togekiss cannot learn'):
            verify('Mega Gardevoir')

    def test_priority_tracks_type_and_grounding(self):
        self.assertIsNone(priority_defense('Fighting', True, {'flying', 'steel'}))
        self.assertIsNone(priority_defense('Ice', False, {'flying', 'psychicterrain', 'stamina'}))
        self.assertEqual(priority_defense('Normal', True, {'ghost'}), 'immune')
        self.assertEqual(priority_defense('Water', False, {'grass'}), 'resist')

    def test_map_references_share_one_location(self):
        zones = bytearray(96)
        struct.pack_into('<H', zones, 48 + 22, 1)
        def npc(script):
            return bytes(5) + bytes([1, 0, 0]) + struct.pack('<12HI8s', *([0]*5 + [script] + [0]*7), b'')
        self.assertEqual(overworld_routes(zones, [npc(3007), npc(5007)], ['Route 6']), {'Route 6': {7}})

    def test_item_sources_and_exceptions(self):
        names = ['None', 'Tool', 'Tool', '???', 'Berry']
        policy = {'exceptions': [{'reason': 'Alternate state', 'items': {'2': 'Tool'}}]}
        report, errors = audit_items(names, {1: {'mart 1'}}, policy)
        self.assertIn('#4 Berry', errors[0])
        self.assertEqual(report['unused'], [0, 3])
        self.assertEqual(report['exceptions'][0]['id'], 2)
        self.assertEqual(report['open_findings'], [{'id': 4, 'name': 'Berry'}])
        self.assertEqual(audit_items(names, {1: {'mart'}, 4: {'gift'}}, policy)[1], [])
        self.assertIn('#1 Tool', audit_items(names, {}, policy)[1][0])
        self.assertIn('#3 New', audit_items(names[:3] + ['New', 'Berry'], {}, policy)[1][1])
        self.assertIn('stale', audit_items(names, {1: {'gift'}, 2: {'mart'}, 4: {'mart'}}, policy)[1][0])
        with self.assertRaises(ValueError):
            audit_items(['None', 'Tool', 'Repurposed', '???', 'Berry'], {}, policy)
        policy['exceptions'][0]['reason'] = ' '
        with self.assertRaises(ValueError):
            audit_items(names, {}, policy)

    def test_prize_assignment_requires_grant(self):
        import struct
        scripts = [b''] * 1570
        scripts[1569] = blob = bytearray(1264)
        struct.pack_into('<3H', blob, 851, 40, 0x8015, 1040)
        self.assertEqual(list(special_rewards(scripts)), [])
        struct.pack_into('<8H', blob, 1248, 42, 0x8000, 0x8015, 40, 0x8001, 1, 28, 2805)
        self.assertEqual([i for i, _ in special_rewards(scripts)], [1040])

    def test_conditional_rolls(self):
        self.assertEqual(search_cost(100), {'mean_rolls': 1, 'p90_rolls': 1})
        self.assertEqual(search_cost(5), {'mean_rolls': 20, 'p90_rolls': 45})
        self.assertEqual(search_cost(1)['p90_rolls'], 230)

    def test_scarcity_and_branching(self):
        answers = [{'family': f, 'limited': ['Ice Stone']} for f in ('Vulpix', 'Sandshrew')]
        self.assertEqual(independent_count(answers, {}), 0)
        self.assertEqual(independent_count(answers, {'Ice Stone': 1}), 1)
        self.assertEqual(independent_count(answers, {'Ice Stone': 2}), 2)
        answers.append({'family': 'Vulpix', 'limited': []})
        self.assertEqual(independent_count(answers, {'Ice Stone': 1}), 2)
        self.assertEqual(independent_count(answers, {'Ice Stone': 2}), 2)

    def test_terminal_facility_sets_and_souvenirs(self):
        from types import SimpleNamespace
        from tools.redux_lib import facility_progress, souvenir_descriptions, SOUVENIRS
        names = ['None', 'Toxic', 'Heal Pulse', 'Follow Me', 'Tackle', 'Nature Power']
        lut = SimpleNamespace(move_names=names, item_id=SOUVENIRS.index)
        table = SimpleNamespace(files=[bytes([0, 0, int(i == 4)]) for i in range(len(names))])
        self.assertFalse(facility_progress([0, 2, 3], lut, table))
        for move in (1, 4, 5):
            self.assertTrue(facility_progress([move, 2, 3], lut, table))
        for move in ('First Impression', 'Dream Eater', 'Explosion', 'Fake Out'):
            names[4] = move
            self.assertFalse(facility_progress([4, 2, 3], lut, table))
        descriptions = souvenir_descriptions(lut)
        self.assertEqual(len(descriptions), 12)
        self.assertTrue(all('collectible' in text for text in descriptions.values()))
        self.assertIn('do not need', descriptions[lut.item_id('Mt. Silver Pass')])

    def test_item_purpose(self):
        self.assertTrue(item_issue('powerherb', {'skydrop'}))
        self.assertIsNone(item_issue('powerherb', {'meteorbeam'}))
        self.assertTrue(item_issue('lightclay', {'recover'}))
        self.assertIsNone(item_issue('lightclay', {'reflect'}))

    def test_tactical_advice_rejects_stale_claims(self):
        trainers = {t['id']: t['pokemon'] for f in ('unova', 'johto', 'routes')
                    for t in json.loads((Path(REDUX_DATA_DIR) / f'trainers_{f}.json').read_text())['trainers']}
        for tid, claim in [(766, 'Rock Tomb OHKOs Ribombee'),
                           (844, 'Ariados has a Focus Sash. Masquerain takes 4x Rock damage.'),
                           (1260, 'Weavile has a Focus Sash. Machamp OHKOs Weavile.'),
                           (1243, 'Stealth Rock breaks Multiscale on Dragonite.'),
                           (341, 'Stealth Rock chips Dragonite.'),
                           (5, 'Trigger Defeatist'), (1061, 'Pop Magnezone and Tinkaton’s Air Balloons'),
                           (822, 'Ground types wall Voltorb. Grass Knot and Brick Break.'),
                           (157, 'Magnemite is immune to Poison even with Corrosion.'),
                           (768, 'Sand Rush Mega Excadrill')]:
            with self.subTest(tid=tid), self.assertRaises(ValueError):
                check_battle_facts(tid, trainers[tid], claim, {'Excadrill': 'Piercing Drill'})
        for tid, name, key, value in [(5, 'Archeops', 'ability', 'Defeatist'),
                                       (1061, 'Tinkaton', 'item', 'Air Balloon'),
                                       (834, 'Venusaur', 'moves', ['Weather Ball']),
                                       (765, 'Salandit', 'ability', 'Blaze')]:
            next(p for p in trainers[tid] if p['species'] == name)[key] = value
            with self.subTest(tid=tid), self.assertRaises(ValueError):
                check_battle_facts(tid, trainers[tid], 'Corrosion', {'Charizard': 'Drought'})
        self.assertIsNone(blocked_by('Ground', 614, '', '', 'Air Balloon'))
        self.assertEqual(blocked_by('Ground', 89, 'Mold Breaker', '', 'Air Balloon'), 'Air Balloon')

    def test_one_roll_per_area_and_ability_correction(self):
        pools = {('yard', 1): dict(species=40, functional=40, exact=20),
                 ('yard', 2): dict(species=30, functional=30, exact=30)}
        self.assertEqual(first_encounter_odds(pools, 0)['with_free_capsule'], .3)
        self.assertEqual(first_encounter_odds(pools, 1)['with_free_capsule'], .4)

    def test_team_plan(self):
        self.assertEqual(activation_path('setup', [{'setup'}, {'physical'}]), 'order dependent')
        sun = [set(), {'chlorophyll'}, {'drought'}]
        self.assertEqual(activation_path('sun', sun), 'order dependent')
        sun[1].add('sunnyday')
        self.assertEqual(activation_path('sun', sun), 'self setup')
        self.assertEqual(activation_path('sun', sun, [sun[2]]), 'entry')
        self.assertEqual(team_plan('rain', [{'drizzle'}, {'swiftswim'}]), [])
        self.assertIn('missing enabler', team_plan('rain', [{'swiftswim'}]))
        self.assertIn('missing payoff', team_plan('rain', [{'drizzle'}]))
        self.assertIn('no distinct teammate payoff', team_plan('rain', [{'drizzle', 'thunder'}]))
        self.assertIn('competing weather setters', team_plan('rain', [{'drizzle'}, {'drought'}]))

    def test_recruitment_needs_the_same_form_season_and_progress(self):
        policy = json.loads((Path(REDUX_DATA_DIR) / 'balance_policy.json').read_text())
        base = dict(source='enc_107/winter/grass', species='Vulpix:1', pct=1,
                    split=4, catch_rate=60, levels=[25, 27], cap=35)
        alt = dict(base, source='enc_108/winter/grass', pct=10, p90_rolls=22)
        for delta in ({}, {'species': 'Vulpix'}, {'split': 5}, {'levels': [36, 40]},
                      {'source': 'enc_108/summer/grass'}):
            with self.subTest(delta=delta):
                audit = Audit(policy, None, None, None, None)
                audit.rows['8ac'] = [base, {**alt, **delta}]
                audit.recruitment()
                self.assertEqual(len(audit.report['warnings']), int(bool(delta)))
                self.assertEqual(len(audit.report['resolutions']), int(not delta))

    def test_evolution_hints_match_stock_and_pickups(self):
        from tools.guide.export_guide_extras import evolution_item_hints

        root = Path(__file__).resolve().parents[1]
        published = json.loads((root / 'web/public/extras/wild_held.json').read_text())['evoItems']
        expected = {k: list(v) for k, v in evolution_item_hints().items()}
        self.assertEqual(published, expected)
        self.assertIn('Driftveil City Mart (shop, split 4)', published['whippeddream'][1])
        self.assertIn('Chargestone Cave (pickup, split 5)', published['electirizer'][1])

    def test_invalid_threshold(self):
        policy = json.loads((Path(REDUX_DATA_DIR) / 'balance_policy.json').read_text())
        for key, value in [('setup_band_pct', [35, 30]), ('common_pct', 101), ('replacement_gap', -1)]:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                Audit({**policy, key: value}, None, None, None, None)

    def test_opponent_groups_and_progression(self):
        rows = json.loads((Path(REDUX_DATA_DIR) / 'curriculum.json').read_text())['milestones']
        by_id = {m['trainer_ids']['Normal']: m for m in rows}
        self.assertEqual(dict(battles(by_id[342]))['Normal'], [342, 356])
        for tid, key in ((342, 'opponent_partner'), (378, 'starter_variants')):
            changed = by_id[tid].copy()
            del changed[key]
            with self.assertRaises(ValueError):
                list(battles(changed))
        for order in permutations(ACT_II):
            for index, tid in enumerate(order):
                limits = ceilings(by_id[tid])
                self.assertIsNone(limits['Easy'])
                self.assertEqual(limits['Normal'][index], 72 + 2 * index)
                self.assertEqual(limits['Challenge'][index], 76 + 2 * index)
        for tid, level in [(376, 41), (497, 57), (348, 57), (344, 57), (345, 57), (38, 62), (1083, 70), (1235, 80), (1260, 87), (1243, 90), (834, 95)]:
            self.assertEqual(ceilings(by_id[tid])['Normal'], [level])

        for tid, level in [(376, 44), (497, 61), (348, 61)]:
            self.assertEqual(ceilings(by_id[tid])['Challenge'], [level])

    def test_clerk_contracts(self):
        shops = json.loads((Path(REDUX_DATA_DIR) / 'economy_marts.json').read_text())['marts']
        validate_shop_directory(shops)
        for change in [dict(mart_id=24), dict(split=9), dict(location='Accumula'), dict(replace_items=[])]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_shop_directory([{**m, **change} if m['mart_id'] == 27 else m for m in shops])

    def test_simultaneous_scarcity_and_reusable_machines(self):
        group = [dict(family=i, species=i, source=i, recruit=i, machine_costs={'TM39': 1200},
                      consumables={'Stone': None}, available_seasons=['winter'], unverified=[],
                      capture_scenario=200, free_balls=300) for i in range(3)]
        def plan(qty, budget=1500, season='winter'):
            return feasible_party(group, Counter(Stone=qty), budget, season, 3)
        self.assertEqual(plan(3)['cost'], 1500)
        self.assertIsNone(plan(2))
        self.assertIsNone(plan(3, 1499))
        self.assertIsNone(plan(3, season='summer'))
        group[1]['family'] = 0
        self.assertIsNone(plan(3))

    def test_absorption_and_held_item_precedence(self):
        self.assertIsNone(blocked_by('Grass', 438, 'Mold Breaker', 'Sap Sipper', None))
        self.assertEqual(blocked_by('Ground', 89, 'Mold Breaker', 'Levitate', 'Air Balloon'), 'Air Balloon')
        self.assertEqual(blocked_by('Electric', 85, None, 'Volt Absorb', None), 'Volt Absorb')
        self.assertEqual(blocked_by('Grass', 412, None, 'Bulletproof', None), 'Bulletproof')

    def test_training_cash_carries_levels_and_protects_future_purchases(self):
        a = dict(species='A', source=1, recruit='A', levels=[10, 12], ready_level=15, consumables={})
        rows = [dict(boss=str(i), trainer=i, split=i, candy_available=True,
                     answers=[dict(a, ready_level=level)]) for i, level in enumerate((15, 18, 16))]
        wallet = [dict(boss=str(i), remaining=cash, roster=[('A', 1, 'A', None, ())])
                  for i, cash in enumerate((6000, 3600, 6000))]
        ledger = training_ledger(rows, wallet, 1200, reserve=1200)
        self.assertEqual([w['gaps']['A'] for w in ledger], [5, 3, 0])
        self.assertEqual([w['bought'] for w in ledger], [3, 0, 0])
        self.assertEqual(ledger[-1]['cumulative_earned_required'], 5)
        self.assertEqual(ledger[-1]['remaining_after_training'], 2400)

    def test_wallet_carries_purchases_and_depletes_pickups(self):
        group = [dict(family=i, species=i, tier=1, source=i, recruit=i, ready_level=18, levels=[12, 14], machine_costs={'TM39': 1200},
                      consumables={'Stone': 3000}, available_seasons=['winter'], unverified=[],
                      capture_scenario=200, free_balls=0) for i in range(3)]
        first = dict(boss='First', split=1, supply={'Stone': 3}, answers=group, modeled_budget=1800)
        second = dict(first, boss='Second', split=2, modeled_budget=5000)
        ledger = campaign_wallet([second, first], 3, 'winter')
        self.assertEqual(ledger[-1]['spent'], 1800)
        second['answers'] = group[:2] + [dict(group[2], species=4, family=4)]
        ledger = campaign_wallet([first, second], 3, 'winter')
        self.assertEqual(ledger[-1]['remaining'], 0)
        self.assertEqual(ledger[-1]['purchases'], [])
        second['modeled_budget'] -= 1
        with self.assertRaisesRegex(ValueError, 'Second'):
            campaign_wallet([first, second], 3, 'winter')
