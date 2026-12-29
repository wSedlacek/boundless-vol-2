#!/usr/bin/env python3
"""Permanent adversarial mutation regression suite for Boundless Black 2 Vol. II.

Proves that both tools/unwritten/validate_base.py and tools/nds/verify_rom.py --with-unwritten-base
actively reject every critical/high/medium failure mode (zero false passes).
Run via: `make test-vol2` or `python3 tools/run_tests.py tests.nds.test_unwritten_gates`
"""
from __future__ import annotations

import copy
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import ndspy.narc
import ndspy.rom

import tools.unwritten.base_lib as rl
import tools.unwritten.validate_base as vr
from tools.unwritten.verify_docs import verify_docs

ROOT = Path(__file__).resolve().parents[2]
BASE_ROM = ROOT / 'build' / 'nds' / 'bb2_vol1.nds'
UNWRITTEN_BASE_ROM = ROOT / 'build' / 'nds' / 'unwritten_base.nds'
DATA_DIR = ROOT / 'data' / 'unwritten' / 'base'


def _mutate_rom_narc_in_place(src_rom: Path, dst_rom: Path, narc_path: str, mut_fn) -> None:
    """Mutate a NARC inside a built ROM in-place (preserving exact length, header & TWL)."""
    raw = bytearray(src_rom.read_bytes())
    r = ndspy.rom.NintendoDSRom.fromFile(str(src_rom))
    orig_bytes = r.getFileByName(narc_path)
    narc = ndspy.narc.NARC(orig_bytes)
    mut_fn(narc)
    mut_bytes = narc.save()
    assert len(mut_bytes) == len(orig_bytes), f'{narc_path} size changed {len(orig_bytes)} -> {len(mut_bytes)}'
    pos = raw.index(orig_bytes)
    raw[pos : pos + len(orig_bytes)] = mut_bytes
    dst_rom.write_bytes(raw)


_ORIG_LOAD_JSON = vr.load_json


class TestUnwrittenGates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.unwritten.base_definitive_moves import load_vol2_base_rom
        cls.rom = load_vol2_base_rom(str(BASE_ROM))
        cls.lut = rl.BB2Lookup(cls.rom)

    def _validate_with_override(self, json_name: str, mut_fn, report=None) -> list[str]:
        obj = json.loads((DATA_DIR / json_name).read_text(encoding='utf-8'))
        mut_fn(obj)

        def fake_load(name, default=None):
            return copy.deepcopy(obj) if name == json_name else _ORIG_LOAD_JSON(name, default)

        vr.load_json = fake_load
        try:
            errs, _ = vr.validate_all(self.rom, balance_report=report)
        finally:
            vr.load_json = _ORIG_LOAD_JSON
        return errs

    def test_sturdy_focus_sash_in_both_modes(self):
        def mutate(routes):
            leo = next(t for t in routes['trainers'] if t['id'] == 506)
            leo['pokemon'][1]['item'] = 'Focus Sash'
            leo['challenge']['sets'][1]['item'] = 'Focus Sash'

        errors = self._validate_with_override('trainers_routes.json', mutate)
        for mode in ('Normal', 'Challenge'):
            self.assertIn(f'[Law 15b Ability/Item] tr_506 {mode} Garganacl Sturdy + Focus Sash', str(errors))

    def test_challenge_copy_and_missing_tactic(self):
        molly = next(t for t in _ORIG_LOAD_JSON('trainers_routes.json', {})['trainers'] if t['id'] == 181)
        proposal = dict(id=181, mode='Challenge', pokemon=molly['pokemon'])
        errors, _ = vr.validate_all(self.rom, route_proposal=proposal)
        self.assertIn('Law 4', str(errors))

        def remove_protect(cfg):
            team = next(t for t in cfg['trainers'] if t['id'] == 181)
            moves = team['challenge']['sets'][0]['moves']
            moves.remove('Protect')
        self.assertIn('tr_181 lost Protect', str(self._validate_with_override('trainers_routes.json', remove_protect)))

        daya = next(t for t in _ORIG_LOAD_JSON('trainers_routes.json', {})['trainers'] if t['id'] == 738)
        team = [{**m, **edit} for m, edit in zip(daya['pokemon'], daya['challenge']['sets'], strict=True)]
        for m in team:
            if not m['item']:
                del m['item']
        team[1]['moves'].remove('Light Screen')
        errors, _ = vr.validate_all(self.rom, route_proposal=dict(id=738, mode='Challenge', pokemon=team))
        self.assertIn('tr_738 lost Light Screen', str(errors))

    def test_duplicate_personal_alias_and_story_ceiling(self):
        def duplicate(cfg):
            cfg['species'].append(dict(species='Fletchindr', hp=66))
        errors = self._validate_with_override('balance_species.json', duplicate)
        self.assertIn('Duplicate personal entry', str(errors))

        def overlevel(cfg):
            road = next(row for row in cfg['locations'] if row['enc_id'] == 131)
            road['methods']['grass'][0]['max'] = 57
        errors = self._validate_with_override('encounters.json', overlevel)
        self.assertIn('exceeds Lore Cap Lv 56', str(errors))

    @unittest.skipUnless(UNWRITTEN_BASE_ROM.exists(), 'Requires built Vol. II encounters')
    def test_compiled_late_wild_curve(self):
        from research.scripts.ingest_nds_roms import ENC_SLOTS
        rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        tables = ndspy.narc.NARC(rom.getFileByName('a/1/2/7')).files

        def levels(eid, season=0, fishing=False):
            table = tables[eid]
            base = season * 232
            return [struct.unpack_from('<BB', table, base + offset + 4 * slot + 2)
                    for index, (method, offset, count, _) in enumerate(ENC_SLOTS)
                    if table[base + index] and method.endswith('_rod') == fishing
                    for slot in range(count)]

        # A ceiling alone missed the old autumn/winter/summer drop to 46–50.
        for eid, band in [(198, (77, 81)), (199, (78, 82)), (200, (80, 84))]:
            for season in range(4 if eid == 200 else 1):
                slots = levels(eid, season)
                self.assertEqual((min(lo for lo, _ in slots), max(hi for _, hi in slots)), band)
        for fishing, peak in [(False, 62), (True, 65)]:
            self.assertEqual(max(hi for eid in [31, *range(71, 81)]
                                 for _, hi in levels(eid, fishing=fishing)), peak)
        self.assertEqual(max(hi for eid in range(137, 145) for _, hi in levels(eid)), 90)

    def test_regional_wild_limits(self):
        def overlevel(cfg):
            rows = {l['enc_id']: l for l in cfg['locations']}
            rows[71]['methods']['grass'][0]['max'] = 63
            rows[71]['methods']['rippling_rod'][0]['max'] = 66
            rows[200]['season_methods']['3']['grass'][0]['max'] = 85
            rows[138]['methods']['shimmering_grass'][0]['max'] = 91
            rows[212]['methods']['grass'][0]['max'] = 85
        errors = self._validate_with_override('encounters.json', overlevel)
        for eid, limit in [(71, 62), (71, 65), (200, 84), (138, 90), (212, 84)]:
            self.assertTrue(any(f'enc_{eid} ' in e and f'exceeds Lore Cap Lv {limit}' in e
                                for e in errors), errors)

    def test_missing_johto_utility_and_league_continuity(self):
        def remove_move(cfg):
            morty = next(row for row in cfg['milestones'] if row['trainer_ids']['Normal'] == 1070)
            next(a for a in morty['intended_solutions'] if a['species'] == 'Obstagoon')['moves'].remove('Taunt')
        errors = self._validate_with_override('curriculum.json', remove_move)
        self.assertIn('listed status move', str(errors))

        def remove_team(cfg):
            next(row for row in cfg['milestones'] if 'league_team' in row)['league_team'].pop()
        errors = self._validate_with_override('curriculum.json', remove_team)
        self.assertIn('reusable six-member team', str(errors))

    def test_variant_and_league_regressions(self):
        def wrong_rival(rows):
            rows[378]['intended_solutions'][-1].update(
                role='Use ThunderPunch against Simipour.', matchups={'Simipour': 'ThunderPunch'})

        def wrong_phase(rows):
            rows[348]['intended_solutions'][1]['applies_to'] = ['Normal']

        def no_role(rows):
            rows[156]['intended_solutions'][0].pop('matchups')

        def incompatible(rows):
            # A legal move set in isolation, but different from the same party member at Shauntal.
            rows[341]['intended_solutions'][0]['moves'].remove('Ice Shard')

        for mutate, expected in [(wrong_rival, 'Normal-379'), (wrong_phase, 'unsupported matchup'),
                                 (no_role, 'missing distinct matchup'), (incompatible, 'consistent League set')]:
            def apply(cfg):
                mutate({m['trainer_ids']['Normal']: m for m in cfg['milestones']})
            with self.subTest(mutation=mutate):
                self.assertIn(expected, str(self._validate_with_override('curriculum.json', apply)))

    def test_opening_friendship_bypass(self):
        def restore(spec):
            spec['evolutions'] = [e for e in spec['evolutions'] if e['species'] != 'Riolu']
        errors = self._validate_with_override('balance_species.json', restore)
        self.assertIn('Lucario early friendship', str(errors))

    def test_01_clean_baseline_and_docs_pass(self):
        report = {}
        inventory = {}
        errs, stats = vr.validate_all(self.rom, balance_report=report, item_report=inventory)
        self.assertEqual(errs, [], f'Baseline validation failed: {errs[:5]}')
        self.assertEqual(stats['rippling_distinct'], 'Surf 76/76, Rod 76/76, Dark 48/48, Shim 124/124')
        self.assertEqual(stats['boss_overrides_synced'], f'{rl.AL4_BOSS_TR_NUM}/{rl.AL4_BOSS_TR_NUM}')
        self.assertEqual(stats['curriculum_milestones'], 62)
        self.assertTrue(stats['max_wild_level'].startswith('Lv 90 '), stats['max_wild_level'])
        # A seasonal override must not undo the climb on the final floor.
        rows = {l['enc_id']: l for l in json.loads((DATA_DIR / 'encounters.json').read_text())['locations']}
        for eid, band in [(198, (77, 81)), (199, (78, 82)), (200, (80, 84))]:
            for methods in [rows[eid]['methods'], *rows[eid].get('season_methods', {}).values()]:
                self.assertEqual(
                    (min(a['min'] for a in methods['grass']), max(a['max'] for a in methods['grass'])),
                    band,
                )
        self.assertEqual(max(a['max'] for a in rows[71]['methods']['rippling_rod']), 65)
        self.assertEqual(report['warnings'], [])
        self.assertEqual(sum(map(len, report['battle_answers'].values())), 82)
        for name, slots in [('Unova', 56), ('Indigo', 30)]:
            plan = report['league_parties'][name]
            self.assertEqual(len(plan['moves']), 6)
            targets = [row for party in plan['coverage'].values() for row in party]
            self.assertEqual(len(targets), slots)
            self.assertTrue(all(row['answers'] for row in targets))
            self.assertEqual(len(plan['budgets']), 4)
            for budget in plan['budgets'].values():
                self.assertEqual(set(budget['replacement_costs']), set(plan['moves']))
                self.assertGreaterEqual(budget['remaining'], 0)
                self.assertLessEqual(budget['earned_levels'], 82 if name == 'Unova' else 95)
        by_id = {r['id']: r['sources'] for r in inventory['covered']}
        self.assertEqual(inventory['open_findings'], [])
        self.assertIn('trainer 142 victory reward', by_id[663])
        self.assertIn('trainer 857 victory reward', by_id[271])
        self.assertIn('mart 10', by_id[414])
        self.assertIn('BP exchange (64 BP)', by_id[666])
        self.assertTrue(any('script 880' in src for src in by_id[748]))
        self.assertIn(1002, by_id)
        self.assertIn(452, {r['id'] for r in inventory['exceptions']})
        self.assertEqual(sum(map(len, inventory.values())), len(self.lut.item_names))
        resolutions = {(r['law'], r['where']): r['evidence'] for r in report['resolutions']}
        self.assertEqual(resolutions['13e', 'Garchompite']['activation'], 7)
        self.assertEqual(resolutions['13e', 'Garchomp']['move'], 'Dragon Claw')
        self.assertIn(('12e', 'Lt. Surge'), resolutions)
        laws = report['laws']
        development = {r['species']: r for r in laws['13e'] if 'species' in r}
        for child, parent in [('Lucario', 'Riolu'), ('Frosmoth', 'Snom')]:
            self.assertIn((parent, 0, 4, 28), development[child]['parents'])
            self.assertEqual(development[child]['payoff'], 3)
        self.assertEqual(development['Eevee']['payoff'], 3)
        for form in ('Toxtricity', 'Toxtricity:1'):
            self.assertEqual(development[form]['payoff'], 3)
        plans = {r['trainer']: r for r in laws['15d']}
        self.assertEqual(plans[834]['activation'], 'self setup')
        self.assertEqual(plans[158]['pre_mega_only'], [5])
        self.assertEqual(plans[158]['beneficiaries'], [2, 5])
        self.assertEqual(plans[768]['pre_mega_only'], plans[768]['beneficiaries'])
        cheren, roxie = [r['ability_rolls']['winter'] for r in laws['13f'][:2]]
        self.assertEqual((cheren['exact'], cheren['functional'], cheren['free_capsules']), (.3656, .5875, 0))
        self.assertEqual((roxie['exact'], roxie['functional'], roxie['with_free_capsule']), (.5444, .7, .79))
        self.assertEqual(roxie['free_capsules'], 1)
        self.assertTrue(any(r.get('reserve', {}).get('ability') == 'Cloud Nine'
                            for r in laws['15f'] if r.get('reserve')))
        self.assertEqual(set(laws), set('4 9d 9e 10a 10e 10f 12d 12e 13d 13e 13f 15b-ii 15d 15e 15f 18a 18b 18c 19a 19b 20a 20b 21 22 23b'.split()))
        self.assertTrue(all(laws.values()))
        self.assertEqual(len(laws['20b']), 62 * 4)
        self.assertTrue(all(row['remaining_after_loss'] >= 1 for row in laws['20b']))
        self.assertEqual(report['school']['endings'], [817, 818, 819])
        self.assertEqual(len({row['sources'][2] for row in laws['4']}), 60)
        tiers = report['route_balance']
        self.assertEqual(len(tiers['specialists']), 70)
        self.assertEqual(sum(tiers['minibosses'].values()), 22)
        self.assertEqual(len(tiers['trials']), 60)
        self.assertEqual(set(tiers['access']), set(tiers['trials']))
        self.assertEqual(sum(len(plan['actors']) for plan in tiers['access'].values()), 70)
        self.assertGreater(tiers['trials'][252]['helping_hand_wipes'], tiers['trials'][252]['wipes'][1])
        self.assertEqual(sum(len(x['lead_answers']) for x in tiers['trials'].values()), 88)
        self.assertEqual({(r['first'], r['second']) for r in tiers['recovery']},
                         {(252, 293), (293, 252), (1265, 1266), (1266, 1265)})
        for tid, sample in tiers['trials'].items():
            self.assertEqual(sample['samples'], 96, tid)
            base, challenge = sample['wipes']
            self.assertLessEqual(challenge, 64, tid)
            self.assertLessEqual(abs(challenge - base), 12, tid)
            self.assertGreaterEqual(sample['losses'][1], 5, tid)
            self.assertLessEqual(sample['losses'][0] - sample['losses'][1], 48, tid)
            self.assertLessEqual(sample.get('helping_hand_wipes', 0), 64, tid)
            for answers in sample['lead_answers'].values():
                self.assertGreaterEqual(len({area for area, _ in answers}), 2, tid)
        for pair in tiers['recovery']:
            self.assertLessEqual(pair['heal_survivors'], 64, pair)
            if 252 in (pair['first'], pair['second']):
                self.assertLessEqual(pair['boosted_heal_survivors'], 64)
                self.assertGreater(pair['boosted_no_heal'], pair['no_heal'])
        self.assertEqual({row['format'] for row in laws['19b']}, {'Double', 'Triple', 'Rotation'})
        self.assertEqual(len(laws['22']), 6)
        for run in laws['22']:
            self.assertEqual(run['trials'], 1000)
            self.assertEqual(run['reached'][181], 1000)
            ending = {'Snivy': 817, 'Tepig': 818, 'Oshawott': 819}[run['starter']]
            self.assertEqual(set(run['reached']) & {817, 818, 819}, {ending})
            self.assertEqual(run['reached'][ending], 1000)
            self.assertLessEqual(run['wiped'] + run['deathless'], 1000)
        for run in report['opening_matched_endings']:
            self.assertEqual([run['reached'][i] for i in (817, 818, 819)], [334, 333, 333])
        for mode in ('Normal', 'Challenge'):
            wipes = [r['wiped'] for r in laws['22'] if r['mode'] == mode]
            self.assertEqual(report['opening_starter_gap_pct'][mode], (max(wipes) - min(wipes)) / 10)
        self.assertEqual([len(row['areas']) for row in laws['20a']], [4, 5, 8] * 4)
        self.assertEqual([r['gym'] for r in laws['21']], [156, 157, 154] * 4)
        for row in laws['21']:
            self.assertLessEqual(row['all_gyms'], row['coverage'])
            if row['gym'] == 157:
                self.assertEqual(row['after_loss']['Virbank Complex'], .4 if row['season'] == 'winter' else .3625)
            if row['gym'] == 154:
                self.assertEqual(row['coverage'], .628075)
                self.assertEqual(row['after_loss']['Relic Passage'], .487)
                self.assertEqual(min(row['after_loss'].values()), .487)
                self.assertEqual(row['all_gyms'], .283511 if row['season'] == 'winter' else .27603)
        self.assertEqual(len(laws['13d']), 62)
        by_trainer = {row['trainer']: row['answers'] for row in laws['13d']}
        for answers in by_trainer.values():
            for answer in answers:
                self.assertEqual(answer['relearn_cost'], 0)
                self.assertNotIn('Heart Scale', answer['consumables'])
        # SELECT is free even on direct evolved catches (Snover's Blizzard).
        # A newly caught Riolu cannot use Lucario's recall pool until it evolves.
        riolu = next(a for a in by_trainer[40] if a['species'] == 'Lucario')
        self.assertEqual(riolu['recruit'], 'Riolu')
        self.assertNotIn('Aura Sphere', riolu['free_select_moves'])
        for tid, name, moves in [(1086, 'Abomasnow', []),
                                 (1141, 'Lucario', ['Aura Sphere', 'ExtremeSpeed']),
                                 (1059, 'Drifblim', ['Hurricane', 'Ominous Wind'])]:
            answer = next(a for a in by_trainer[tid] if a['species'] == name)
            self.assertEqual(answer['free_select_moves'], moves)
            self.assertFalse(set(moves).intersection(answer['known_at_low_roll']))
        self.assertEqual(sum(len(r['answers']) for r in laws['13d']), 216)
        self.assertEqual({x['species'] for x in report['arrival_exceptions']}, {'Ditto', 'Smeargle'})
        self.assertTrue(all(t['counters'] or t['move_options'] for t in laws['15f']))
        self.assertTrue(all(a['within_budget'] for w in laws['13d'] for a in w['answers']))
        route = report['overworld_pacing']['Route 6']
        self.assertEqual((route['battles'], route['opponents'], route['held_items']), (8, 16, 0))
        for window, plans in zip(laws['13d'], laws['13f']):
            if window['boss'].startswith(('Dawn', 'Colress (Route')):
                self.assertEqual(window['verification_level'], 18 if window['boss'].startswith('Dawn') else 24)
                self.assertTrue(all(a['training']['additional_candies'] == 0 for a in window['answers']))
            if window['split'] == 9:
                self.assertEqual(len(plans['fresh_no_exp']), 4)
                for party in plans['fresh_no_exp'].values():
                    self.assertGreaterEqual(len(party['team']), 3)
                    self.assertLessEqual(party['cost'], window['modeled_budget'])
            self.assertEqual(window['boss'], plans['boss'])
            self.assertEqual(len(plans['seasonal_parties']), 4)
            for party in plans['seasonal_parties'].values():
                self.assertGreaterEqual(len(party['team']), 3)
                self.assertLessEqual(party['cost'], window['modeled_budget'])
        self.assertEqual(len(laws['15d']), len(laws['15e']))
        self.assertEqual(len(laws['15d']), 82)
        self.assertTrue({498, 499, 1236} <= {r['trainer'] for r in laws['15d']})
        self.assertEqual(laws['12d'][1]['prior_route_pool'], 4964)
        self.assertEqual(laws['12d'][1]['modeled_budget'], 1617)
        self.assertTrue(any(r['boss'].startswith('Legend Trainer Red') and r['threat'] == 'sun'
                            for r in laws['15f']))
        hazards = [r for r in laws['15f'] if r['threat'] == 'hazards' and r['reserves']]
        self.assertTrue(hazards)
        self.assertTrue(all(len(set(r['counters'])) >= 2 for r in hazards))
        for row in hazards:
            if row['boss'].startswith(('Ghetsis', 'Jasmine', 'AZ ', 'Former Champion Alder')):
                self.assertNotIn('Rapid Spin', [a['move'] for a in row['reserves']])
        self.assertTrue(all('training' in a for w in laws['13d'] if w['split'] == 9 for a in w['answers']))
        moves = {r['move']: r['mitigation'] for r in laws['15f']
                 if r['boss'].startswith('Cheren') and 'move' in r}
        self.assertEqual(moves['Mach Punch']['Rookidee'], 'resist')
        self.assertNotEqual(moves['Quick Attack']['Rookidee'], 'resist')
        self.assertIn('Fake Out', moves)
        self.assertEqual(sum(len(w['participants']) == 2 for w in laws['15d']), 3)
        self.assertEqual(set(report['multi_battles']), {342, 732, 376, 833, 858, 1254, 1255})
        self.assertEqual(len(report['recovery']), 4)
        for stress in report['recovery'].values():
            self.assertEqual(len(stress['single']), 26)
            self.assertEqual([s['recruit'] for s in stress['consecutive']], ['Annihilape', 'Claydol', 'Kommo-o'])
            self.assertGreaterEqual(stress['consecutive'][-1]['remaining'], 0)
        self.assertEqual(len(report['wallets']), 4)
        for ledger in report['wallets'].values():
            self.assertEqual(len(ledger), 62)
            self.assertTrue(all(w['remaining'] >= 0 for w in ledger))
        self.assertEqual(laws['13f'][1]['areas'], {'Virbank Complex': 4, 'Floccesy Ranch': 1, 'Route 20': 1})
        self.assertEqual(laws['13f'][1]['first_roll']['winter'], 0.79)
        for season, ledger in report['readiness'].items():
            self.assertEqual(len(ledger), 62)
            red = next(row for row in ledger if row['trainer'] == 834)
            self.assertEqual(red['gaps'], {'Lanturn': 15, 'Bastiodon': 21, 'Annihilape': 19})
            routes = report['campaign_routes'][season]
            self.assertEqual(len(routes), 20)
            self.assertEqual(len({tuple(route['branch']) for route in routes}), 10)
            for route in routes:
                order = route['order']
                self.assertEqual(844 in order, route['include_optional'])
                self.assertLessEqual(max(route['levels']), 155)
                self.assertLessEqual(route['levels'][order.index(1237)], 110)
                self.assertLessEqual(route['levels'][order.index(834)], 60)
                for earlier, later in [(1061, 1083), (1083, 1070), (1086, 1108), (1108, 1141),
                                       (1153, 1213), (1141, 1235), (1213, 1235), (1235, 1262),
                                       (1262, 1260), (1260, 1237), (1243, 834)]:
                    self.assertLess(order.index(earlier), order.index(later))
            self.assertLessEqual(ledger[-1]['cumulative_earned_required'], 62 * 3 * 20)
            self.assertGreater(ledger[-1]['cash_only_shortfall'], 0)
            reserve = sum(row['cost'] for row in report['recovery'][season]['consecutive'])
            self.assertGreaterEqual(ledger[-1]['remaining_after_training'], reserve)
        grass = [w for w in laws['10e'] if 'aligned_pct' in w and not w['source'].startswith('enc_218/')]
        self.assertEqual(len(grass), 270)
        self.assertTrue(all(w['unknown_pct'] == 0 and w['aligned_pct'] >= 60 and w['families'] >= 3 for w in grass))
        parties = [e for (law, _), e in resolutions.items() if law == '9e' and 'team_cost' in e]
        self.assertTrue(parties)
        self.assertTrue(all(len(e['recruits']) >= 3 and e['team_cost'] <= e['budget'] for e in parties))
        self.assertEqual(set(report['gym_setup_pct']), {'Normal', 'Challenge'})
        self.assertEqual(laws['12d'][0]['prior_core'], 360)  # lowest payout across Alder pupil pairs
        self.assertTrue(any(r.get('event') for r in laws['12e']))
        self.assertTrue(any(r.get('mega') for r in laws['13e']))
        route = {(r['source'], r['species']): r['pct'] for r in laws['9d']
                 if r['source'].startswith('enc_107/') and r['species'] in ('Vulpix:1', 'Sandshrew:1')}
        for species in ('Vulpix:1', 'Sandshrew:1'):
            self.assertEqual(route['enc_107/winter/grass', species], 5)
        self.assertTrue(all('/winter/' in source for source, _ in route))
        self.assertEqual(verify_docs(), [])

    def test_reject_unusable_counters_and_repeated_setup(self):
        def incorrect(rows, tid, species, foe, move):
            a = next(a for a in rows[tid]['intended_solutions'] if a['species'] == species)
            a.update(role=f'Use {move} against {foe}.', matchups={foe: move})

        def speed(rows):
            rows[834]['intended_solutions'][1]['role'] = 'Use Thunderbolt on Blastoise before Shell Smash.'

        def hurricane(rows):
            for a in rows[1059]['intended_solutions']:
                incorrect(rows, 1059, a['species'], 'Medicham', 'Hurricane')

        def one_target(rows):
            incorrect(rows, 869, 'Lilligant', 'Hakamo-o', 'Alluring Voice')

        def one_area(rows):
            answers = rows[157]['intended_solutions']
            answers[:] = [a for a in answers if a['source_enc_id'] == 46]

        for change, expected in [
                (lambda rows: incorrect(rows, 684, 'Breloom', 'Bouffalant', 'Power Whip'), 'Sap Sipper blocks'),
                (lambda rows: incorrect(rows, 1061, 'Zebstrika', 'Magnezone', 'High Horsepower'), 'Air Balloon blocks'),
                (speed, 'unsupported turn order'), (hurricane, 'missing distinct matchup'),
                (one_target, 'missing distinct matchup'), (one_area, 'independent encounter areas')]:
            with self.subTest(expected=expected):
                def mutate(cfg):
                    change({m['trainer_ids']['Normal']: m for m in cfg['milestones']})
                errors = self._validate_with_override('curriculum.json', mutate)
                self.assertTrue(any(expected in e for e in errors), errors)

        def repeated(cfg):
            iris = next(t for t in cfg['trainers'] if t['id'] == 776)
            for mon in iris['pokemon']:
                if mon['species'] in ('Kommo-o', 'Dragonite'):
                    mon['moves'][-1] = 'Dragon Dance'
        errors = self._validate_with_override('trainers_unova.json', repeated)
        self.assertTrue(any('repeats Dragon Dance' in e for e in errors), errors)

    def test_tactical_regressions(self):
        def bad_move(rows):
            rows[1238]['intended_solutions'][0]['moves'][0] = 'Synchronoise'

        def dangerous(rows):
            a = rows[834]['intended_solutions'][0]
            a.update(species='Rhyperior', ability='Solid Rock', tm='TM26',
                     source='Clay Tunnel (enc_84)', source_enc_id=84, moves=['Earthquake', 'Hammer Arm'],
                     role='Use Earthquake against Blastoise.', matchups={'Blastoise': 'Earthquake'})

        def duplicated(rows):
            rows[1141]['intended_solutions'][0]['matchups'].pop('Clefable')

        def wrong_item(rows):
            rows[1141]['prep'] = 'Strip Leftovers off Bewear and Miltank.'

        def distant(rows):
            rows[1238]['foreshadowing_trainers'] = [158]

        for change, expected in [(bad_move, 'no shared-type target'), (dangerous, 'risks 4x'),
                                 (duplicated, 'missing distinct matchup'), (distant, 'within 15 levels'),
                                 (wrong_item, 'incorrect equipment for Bewear')]:
            def mutate(cfg):
                change({m['trainer_ids']['Normal']: m for m in cfg['milestones']})
            with self.subTest(change=change.__name__):
                errors = self._validate_with_override('curriculum.json', mutate)
                self.assertTrue(any(expected in e for e in errors), errors)

    def test_first_contact_and_roster_regressions(self):
        def desert_before_colress(cfg):
            milestones = {m['trainer_ids']['Normal']: m for m in cfg['milestones']}
            hippo = milestones[833]['intended_solutions'][0]
            milestones[358]['intended_solutions'][0] = hippo
            milestones[358]['prep'] = 'Try Hippopotas.'
            hippo['role'] = 'Ground answer'
            hippo.pop('matchups', None)

        def stale_briefing(cfg):
            hilda = next(m for m in cfg['milestones'] if m['trainer_ids']['Normal'] == 1254)
            hilda['prep'] = 'Check Dragapult before Reshiram.'

        def wrong_item(cfg):
            next(m for m in cfg['milestones'] if m['trainer_ids']['Normal'] == 346)['gimmick'] = 'Light Clay Bronzor'

        def missing_preview(cfg):
            cfg['milestones'][0]['preview_move'] = 'Meteor Beam'

        def late_preview(cfg):
            cfg['milestones'][0]['foreshadowing_trainers'] = [1254]

        for mutation, expected in [(desert_before_colress, 'first-contact'), (stale_briefing, 'outside roster'),
                                   (wrong_item, 'incorrect equipment'), (missing_preview, 'Law 13 Lesson'),
                                   (late_preview, 'cites unavailable')]:
            with self.subTest(mutation=mutation):
                errors = self._validate_with_override('curriculum.json', mutation)
                self.assertTrue(any(expected in msg for msg in errors), errors)

    def test_01a_last_item_source_is_required(self):
        def remove_tm(cfg):
            next(m for m in cfg['marts'] if m['mart_id'] == 10)['add_items'].remove('TM87')

        errors = self._validate_with_override('economy_marts.json', remove_tm)
        self.assertTrue(any('[Law 12a]' in e and '#414 TM87' in e for e in errors), errors)

    def test_01b_item_purpose_is_enforced(self):
        def mutate(cfg):
            leader = next(t for t in cfg['trainers'] if t['id'] == 156)
            leader['pokemon'][0]['item'] = 'Power Herb'

        errors = self._validate_with_override('trainers_unova.json', mutate)
        self.assertTrue(any('[Law 15b-ii Item Purpose]' in e for e in errors), errors[:5])

    def test_development_deadline_requires_a_real_evolution_and_attack(self):
        def mutate(cfg):
            cfg['paths']['Garchomp'][3] = 6  # cap 47, needs 48
            cfg['paths']['Roserade'][1] = 'Splash'

        report = {}
        self.assertEqual(self._validate_with_override('development_windows.json', mutate, report), [])
        flagged = {r['where'] for r in report['warnings'] if r['law'] == '13e'}
        self.assertTrue({'Garchomp', 'Garchompite', 'Roserade'} <= flagged)

    def test_02_zero_positive_priority_trims_offset_6(self):
        n016 = ndspy.narc.NARC(self.rom.getFileByName('a/0/1/6'))
        n018 = ndspy.narc.NARC(self.rom.getFileByName('a/0/1/8'))
        n021 = ndspy.narc.NARC(self.rom.getFileByName('a/0/2/1'))
        ls_cfg = json.loads((DATA_DIR / 'balance_learnsets.json').read_text(encoding='utf-8'))
        for ls in ls_cfg['learnsets']:
            rom_species = self.lut.rom_species(ls['species'])
            lidx = rl.personal_index_for(n016, rom_species, int(ls.get('form', 0)))
            pr = n016.files[lidx]
            _, trimmed = rl.patch_learnset_detailed(
                bytes(n018.files[lidx]), ls['add_moves'], self.lut, n021=n021, mon_types=(pr[6], pr[7]),
            )
            for _lv, tmid in trimmed:
                prio = struct.unpack_from('<b', n021.files[tmid], 6)[0]
                self.assertLessEqual(prio, 0, f'{ls["species"]} trimmed +priority move {self.lut.move_names[tmid]}')

    def test_03_reject_curriculum_empty_and_all_tier3(self):
        e_empty = self._validate_with_override('curriculum.json', lambda c: c['milestones'].clear())
        self.assertTrue(any('[Law 13' in e for e in e_empty))

        def set_tier3(c):
            for s in c['milestones'][0]['intended_solutions']:
                s['tier'] = 3

        e_t3 = self._validate_with_override('curriculum.json', set_tier3)
        self.assertTrue(any('[Law 13 Tier<=2]' in e for e in e_t3))

    def test_04_reject_curriculum_dup_move_and_fictional_source(self):
        def mut(c):
            s0 = c['milestones'][0]['intended_solutions'][0]
            s0['moves'] = [s0['moves'][0], s0['moves'][0]]
            s0['source'] = 'Mars Crater (fictional)'

        errs = self._validate_with_override('curriculum.json', mut)
        self.assertTrue(any('[Law 13 Moves]' in e for e in errs))
        self.assertTrue(any('[Law 13 Source]' in e for e in errs))

    def test_05_reject_expensive_tm_sneaked_under_moves(self):
        def mut(c):
            for ms in c['milestones']:
                if ms['split'] >= 7:
                    ms['intended_solutions'].append({
                        'species': 'Tyranitar', 'tier': 1, 'source': 'Route 15',
                        'source_enc_id': 123, 'moves': ['Crunch', 'Blizzard'],
                    })
                    break

        errs = self._validate_with_override('curriculum.json', mut)
        self.assertTrue(any('[Law 13 Move TM Price]' in e for e in errs))

    def test_reject_wild_mega(self):
        def mut(e):
            loc = next(x for x in e['locations'] if x['enc_id'] == 102)
            next(s for s in loc['methods']['rippling_surf'] if s['species'] == 'Dragonite')['form'] = 1
        errs = self._validate_with_override('encounters.json', mut)
        self.assertTrue(any('[Law 8c Wild Mega] enc_102 has Dragonite form 1' in e for e in errs), errs)

    def test_06_reject_swapped_pokedex_habitats(self):
        orig_55, orig_56 = vr.HABITAT_ENC_MAP[55], vr.HABITAT_ENC_MAP[56]
        try:
            vr.HABITAT_ENC_MAP[55] = (orig_55[0], orig_55[1], orig_56[2])
            vr.HABITAT_ENC_MAP[56] = (orig_56[0], orig_56[1], orig_55[2])
            errs, _ = vr.validate_all(self.rom)
        finally:
            vr.HABITAT_ENC_MAP[55], vr.HABITAT_ENC_MAP[56] = orig_55, orig_56
        self.assertEqual(len([e for e in errs if '[Law 10d Habitat Zone Map]' in e]), 2)

    def test_07_reject_anatomy_violations_including_tail_shell_tml1(self):
        def mut(ls):
            ls['learnsets'][0]['add_moves'].append({'level': 10, 'move': 'Mach Punch'})
            ls['learnsets'].append({'species': 'Corphish', 'add_moves': [{'level': 20, 'move': 'Iron Tail'}]})
            ls['learnsets'].append({'species': 'Feraligatr', 'add_moves': [{'level': 20, 'move': 'Razor Shell'}]})
            ls['ext_tm_additions'].append({'species': 'Blastoise', 'add_tms': ['Steel Wing']})

        errs = self._validate_with_override('balance_learnsets.json', mut)
        self.assertTrue(any('Corphish' in e and '[Law 5d Anatomy]' in e for e in errs))
        self.assertTrue(any('Feraligatr' in e and '[Law 5d Anatomy]' in e for e in errs))
        self.assertTrue(any('Blastoise' in e and '[Law 5d Anatomy]' in e for e in errs))

    def test_08_reject_identical_rippling_surf(self):
        def mut(enc):
            for loc in enc['locations']:
                if 'surf' in loc.get('methods', {}) and 'rippling_surf' in loc.get('methods', {}):
                    loc['methods']['rippling_surf'] = copy.deepcopy(loc['methods']['surf'])
                    break

        errs = self._validate_with_override('encounters.json', mut)
        self.assertTrue(any('[Law 10b Rippling]' in e for e in errs))

    def test_09_reject_ai_antisynergy_and_difficulty_collapse(self):
        def mut_unova(u):
            by_id = {t['id']: t for t in u['trainers']}
            # Make Skyla Challenge identical to Normal
            by_id[769]['pokemon'] = copy.deepcopy(by_id[155]['pokemon'])
            # Inject Acrobatics + Life Orb anti-synergy
            by_id[155]['pokemon'][0]['item'] = 'Life Orb'
            by_id[155]['pokemon'][0]['moves'][0] = 'Acrobatics'

        errs = self._validate_with_override('trainers_unova.json', mut_unova)
        self.assertTrue(any('[Law 3e Difficulty]' in e for e in errs))
        self.assertTrue(any('[Law 15b AI Synergy]' in e for e in errs))

    def test_10_reject_law11_route_bloat(self):
        def mut_routes(r):
            # Inflate first route trainer to 6 mons
            t0 = r['trainers'][0]
            while len(t0['pokemon']) < 6:
                t0['pokemon'].append(copy.deepcopy(t0['pokemon'][0]))

        errs = self._validate_with_override('trainers_routes.json', mut_routes)
        self.assertTrue(any('[Law 17 Route Pacing' in e for e in errs))

    def test_11_verify_rom_rejects_evo_zero_target_tml1_and_boss_ev_overflow(self):
        self.assertTrue(UNWRITTEN_BASE_ROM.exists(), 'Build build/nds/unwritten_base.nds first')
        with tempfile.TemporaryDirectory() as td:
            # a) a/0/1/9 active evo with target=0
            p1 = Path(td) / 'mut_evo0.nds'
            def mut_evo(n):
                b = bytearray(n.files[1])
                struct.pack_into('<HHH', b, 0, 4, 16, 0)
                n.files[1] = bytes(b)
            _mutate_rom_narc_in_place(UNWRITTEN_BASE_ROM, p1, 'a/0/1/9', mut_evo)
            res1 = subprocess.run([sys.executable, str(ROOT / 'tools/nds/verify_rom.py'), '--rom', str(p1), '--with-unwritten-base'], capture_output=True, text=True)
            self.assertNotEqual(res1.returncode, 0)
            self.assertIn('zero target species', res1.stdout + res1.stderr)

            # b) a/0/2/5[TML1_FILE_IDX] corrupt TML1 header
            p2 = Path(td) / 'mut_tml1.nds'
            def mut_tml(n):
                b = bytearray(n.files[rl.TML1_FILE_IDX])
                b[0:4] = b'BAD!'
                n.files[rl.TML1_FILE_IDX] = bytes(b)
            _mutate_rom_narc_in_place(UNWRITTEN_BASE_ROM, p2, 'a/0/2/5', mut_tml)
            res2 = subprocess.run([sys.executable, str(ROOT / 'tools/nds/verify_rom.py'), '--rom', str(p2), '--with-unwritten-base'], capture_output=True, text=True)
            self.assertNotEqual(res2.returncode, 0)
            self.assertIn('TML1 corrupt header', res2.stdout + res2.stderr)

            # c) a/0/9/2[1296] boss EV sum > 510
            p3 = Path(td) / 'mut_bossev.nds'
            def mut_boss(n):
                b = bytearray(n.files[1296])
                b[8:14] = bytes([252, 252, 252, 0, 0, 0])  # sum = 756 > 510!
                n.files[1296] = bytes(b)
            _mutate_rom_narc_in_place(UNWRITTEN_BASE_ROM, p3, 'a/0/9/2', mut_boss)
            res3 = subprocess.run([sys.executable, str(ROOT / 'tools/nds/verify_rom.py'), '--rom', str(p3), '--with-unwritten-base'], capture_output=True, text=True)
            self.assertNotEqual(res3.returncode, 0)
            self.assertIn('invalid EVs', res3.stdout + res3.stderr)

    def test_12_reject_sol_curriculum_bypasses(self):
        # a) Deleting Red milestone
        e_red = self._validate_with_override(
            'curriculum.json',
            lambda c: c['milestones'].__setitem__(slice(None), [m for m in c['milestones'] if 'Red' not in m['name']]),
        )
        self.assertTrue(any('[Law 13 Curriculum]' in e and 'Red' in e for e in e_red))

        # b) tier: 0, spoofed source prefix, duplicate move in 3-move list
        def mut_bypasses(c):
            s0 = c['milestones'][0]['intended_solutions'][0]
            s0['tier'] = 0
            s0['source'] = f"Mars ({s0['source']})"
            s0['moves'] = [s0['moves'][0], s0['moves'][1], s0['moves'][0]]

        errs = self._validate_with_override('curriculum.json', mut_bypasses)
        self.assertTrue(any('[Law 13 Tier]' in e for e in errs))
        self.assertTrue(any('[Law 13 Source]' in e for e in errs))
        self.assertTrue(any('[Law 13 Moves]' in e for e in errs))

    def test_13_reject_sol_anatomy_alias_ai_and_johto_bloat(self):
        # a) Ledyba + Sky Uppercut
        e_ledyba = self._validate_with_override(
            'balance_learnsets.json',
            lambda ls: ls['learnsets'].append({'species': 'Ledyba', 'add_moves': [{'level': 20, 'move': 'Sky Uppercut'}]}),
        )
        self.assertTrue(any('Ledyba' in e and '[Law 5d Anatomy]' in e for e in e_ledyba))

        # b) Spelling-alias identical rippling_rod ('Barrskewda' vs 'Barraskewda')
        def mut_alias(enc):
            for loc in enc['locations']:
                if loc['enc_id'] == 99:
                    loc['methods']['rippling_rod'] = copy.deepcopy(loc['methods']['super_rod'])
                    for sl in loc['methods']['rippling_rod']:
                        if sl['species'] == 'Barraskewda':
                            sl['species'] = 'Barrskewda'
                    break

        e_alias = self._validate_with_override('encounters.json', mut_alias)
        self.assertTrue(any('[Law 10b Rippling]' in e for e in e_alias))

        # c) Default Slot-1 Iron Fist, Choice Specs + Unburden, Skill Link + fixed 2-hit Double Hit
        def mut_ai(r):
            t0 = r['trainers'][0]
            t0['pokemon'] = [
                {'species': 'Elekid', 'level': 20, 'moves': ['Shock Wave', 'Quick Attack', 'Swift', 'Light Screen']},  # default Slot 1 Iron Fist, 0 punches!
                {'species': 'Accelgor', 'level': 40, 'ability': 'Unburden', 'item': 'Choice Specs', 'moves': ['Bug Buzz', 'Energy Ball', 'Focus Blast', 'Giga Drain']},
                {'species': 'Ambipom', 'level': 40, 'ability': 'Skill Link', 'moves': ['Double Hit', 'Fake Out', 'U-turn', 'Knock Off']},
            ]

        e_ai = self._validate_with_override('trainers_routes.json', mut_ai)
        self.assertTrue(any('Elekid' in e and 'Iron Fist' in e for e in e_ai))
        self.assertTrue(any('Accelgor' in e and 'Unburden' in e for e in e_ai))
        self.assertTrue(any('Ambipom' in e and 'Skill Link' in e for e in e_ai))

        # d) Johto-only route item bloat (>15% Johto while aggregate stays <15%)
        def mut_johto_items(r):
            for t in r['trainers']:
                if t.get('region') == 'Johto':
                    for m in t['pokemon']:
                        m['item'] = 'Sitrus Berry'

        e_jp = self._validate_with_override('trainers_routes.json', mut_johto_items)
        self.assertTrue(any('[Law 17 Route Pacing (Johto)]' in e for e in e_jp))

    def test_14_verify_rom_rejects_cleared_tml1_bit_and_wrong_boss_nature(self):
        self.assertTrue(UNWRITTEN_BASE_ROM.exists(), 'Build build/nds/unwritten_base.nds first')
        boss_tbl = rl.read_boss_override_table(bytes(self.rom.arm9))
        burgh_chal_n092 = next(1272 + i for i, (tid, _) in enumerate(boss_tbl) if tid == 766)
        with tempfile.TemporaryDirectory() as td:
            # a) Clear Blastoise's extended-TM bit inside a/0/2/5[TML1_FILE_IDX] with intact TML1 header
            p1 = Path(td) / 'mut_tml1_bit.nds'
            def mut_bit(n):
                b = bytearray(n.files[rl.TML1_FILE_IDX])
                _, _entries, stride = struct.unpack_from('<4sHH', b, 0)
                # Flip bit for Blastoise (species 9) in TML1
                row_off = 8 + 9 * stride
                b[row_off] ^= 0xFF
                n.files[rl.TML1_FILE_IDX] = bytes(b)
            _mutate_rom_narc_in_place(UNWRITTEN_BASE_ROM, p1, 'a/0/2/5', mut_bit)
            res1 = subprocess.run([sys.executable, str(ROOT / 'tools/nds/verify_rom.py'), '--rom', str(p1), '--with-unwritten-base'], capture_output=True, text=True)
            self.assertNotEqual(res1.returncode, 0)
            self.assertIn('TML1 compiled bitfield does not match', res1.stdout + res1.stderr)

            # b) Change Challenge Burgh slot 0 (Ribombee) to legal Adamant + 252 HP / 252 Atk (<=510 EVs!)
            p2 = Path(td) / 'mut_burgh_nature.nds'
            def mut_nat(n):
                b = bytearray(n.files[burgh_chal_n092])
                b[1] = 3  # Adamant instead of Timid
                b[8:14] = bytes([252, 252, 0, 0, 0, 4])
                n.files[burgh_chal_n092] = bytes(b)
            _mutate_rom_narc_in_place(UNWRITTEN_BASE_ROM, p2, 'a/0/9/2', mut_nat)
            res2 = subprocess.run([sys.executable, str(ROOT / 'tools/nds/verify_rom.py'), '--rom', str(p2), '--with-unwritten-base'], capture_output=True, text=True)
            self.assertNotEqual(res2.returncode, 0)
            self.assertIn('does not match expected Nature/IV/EV spread', res2.stdout + res2.stderr)

    def test_15_verify_docs_rejects_single_appended_line_in_generated_guide(self):
        orig_read_bytes = Path.read_bytes
        target = (ROOT / 'docs' / 'unwritten' / 'reference' / 'ITEMS_AND_MARTS.md').resolve()

        def fake_read_bytes(self_p: Path):
            data = orig_read_bytes(self_p)
            if self_p.resolve() == target:
                return data + b'\nFabricated extra line.\n'
            return data

        Path.read_bytes = fake_read_bytes
        try:
            errs = verify_docs()
        finally:
            Path.read_bytes = orig_read_bytes
        self.assertTrue(any('ITEMS_AND_MARTS.md' in e and 'byte-for-byte drift' in e for e in errs))

    def test_16_reject_mega_loop_drift_grotto_junk_and_johto_dag_inversion(self):
        # a) Law 8a Mega-Boss -> Mega-Stone Reward Loop drift (strip Normal Burgh's Scizorite)
        def mut_burgh(u):
            for t in u['trainers']:
                if t['id'] == 154:
                    for p in t['pokemon']:
                        if p['species'] == 'Scizor':
                            p['item'] = 'Sitrus Berry'
        e_mega = self._validate_with_override('trainers_unova.json', mut_burgh)
        self.assertTrue(any('[Law 8a Mega Reward Loop]' in e and 'tr_154' in e for e in e_mega))

        # b) Law 10c Junk item in Hidden Grotto
        def mut_grotto(g):
            g['grottos'][0]['visible_items'][0] = 'Potion'
        e_gr = self._validate_with_override('hidden_grottos.json', mut_grotto)
        self.assertTrue(any('[Law 10c Grotto Loot]' in e for e in e_gr))

        # c) Law 2a Johto Olivine-first DAG inversion (make Chuck > Jasmine)
        def mut_johto(j):
            for t in j['trainers']:
                if t['id'] == 1059:
                    for p in t['pokemon']:
                        p['level'] = 90
        e_jh = self._validate_with_override('trainers_johto.json', mut_johto)
        self.assertTrue(any('[Law 2a Johto Inversion]' in e for e in e_jh))

    def test_17_verify_rom_rejects_species_65535_ai0_type255_power0_script_and_dialogue_drift(self):
        self.assertTrue(UNWRITTEN_BASE_ROM.exists(), 'Build build/nds/unwritten_base.nds first')
        with tempfile.TemporaryDirectory() as td:
            cases = [
                # a) tr_207 species ID = 65535
                ('a/0/9/2', lambda n: n.files.__setitem__(207, bytes(bytearray(n.files[207])[:4] + b'\xff\xff' + bytearray(n.files[207])[6:])), 'invalid species ID'),
                # b) Challenge Burgh (tr_766) AI flags = 0
                ('a/0/9/1', lambda n: n.files.__setitem__(766, bytes(bytearray(n.files[766])[:12] + b'\x00\x00\x00\x00' + bytearray(n.files[766])[16:])), 'trainer header a/0/9/1[766] mismatch'),
                # c) Blastoise (species 9) type byte = 255
                ('a/0/1/6', lambda n: n.files.__setitem__(9, bytes(bytearray(n.files[9])[:6] + b'\xff' + bytearray(n.files[9])[7:])), 'invalid personal types'),
                # d) Parabolic Charge (move 570) power = 0
                ('a/0/2/1', lambda n: n.files.__setitem__(570, bytes(bytearray(n.files[570])[:3] + b'\x00' + bytearray(n.files[570])[4:])), 'move record mismatch'),
                # e) Burgh Scizorite reward script (a/0/5/6[976]@650) swapped to Beedrillite (651)
                ('a/0/5/6', lambda n: n.files.__setitem__(976, bytes(bytearray(n.files[976])[:650] + struct.pack('<H', 651) + bytearray(n.files[976])[652:])), 'overworld/reward script mismatch'),
                # f) Altered Gym Guide text in a/0/0/3[35]
                ('a/0/0/3', lambda n: n.files.__setitem__(35, bytes(bytearray(n.files[35])[:-2] + bytes([n.files[35][-2] ^ 1, n.files[35][-1]]))), 'dialogue mismatch'),
            ]
            for idx, (narc_path, mut_fn, expected_msg) in enumerate(cases):
                out_p = Path(td) / f'mut_{idx}.nds'
                _mutate_rom_narc_in_place(UNWRITTEN_BASE_ROM, out_p, narc_path, mut_fn)
                res = subprocess.run([sys.executable, str(ROOT / 'tools/nds/verify_rom.py'), '--rom', str(out_p), '--with-unwritten-base'], capture_output=True, text=True)
                self.assertNotEqual(res.returncode, 0, f'Case {idx} ({narc_path}) unexpectedly exited 0!')
                self.assertIn(expected_msg, res.stdout + res.stderr, f'Case {idx} missing {expected_msg!r}')

    def test_18_reject_validator_bypasses_grotto_ability_mask_cap_johto_region_and_guide(self):
        # a) Duplicate Grotto ID + out-of-range form 31 + reversed level bounds
        def mut_grotto_bad(g):
            g['grottos'][1]['grotto_id'] = 0
            g['grottos'][0]['pokemon_tiers'][0][0]['form'] = 31
            g['grottos'][0]['pokemon_tiers'][0][0]['min_level'] = 60
            g['grottos'][0]['pokemon_tiers'][0][0]['max_level'] = 40
        e_g = self._validate_with_override('hidden_grottos.json', mut_grotto_bad)
        self.assertTrue(any('Duplicate grotto_id' in e for e in e_g))
        self.assertTrue(any('out-of-range form' in e for e in e_g))
        self.assertTrue(any('invalid levels' in e for e in e_g))

        # b) Law 15b ability_slot masking (ability string disagrees with compiled ability_slot!)
        def mut_mask(u):
            u['trainers'][0]['pokemon'][0]['ability_slot'] = 1
            u['trainers'][0]['pokemon'][0]['ability'] = 'Levitate'
        e_m = self._validate_with_override('trainers_unova.json', mut_mask)
        self.assertTrue(any('[Law 15b Ability Mask]' in e for e in e_m))

        # c) Law 13 Cheren cap inflated to 100
        def mut_cap(c):
            c['milestones'][0]['cap'] = 100
        e_c = self._validate_with_override('curriculum.json', mut_cap)
        self.assertTrue(any('[Law 13 Cap Binding]' in e for e in e_c))

        # d) Law 17 Renamed Chuck at Lv 100 (bound by trainer ID 1059, not name!)
        def mut_chuck(j):
            for t in j['trainers']:
                if t['id'] == 1059:
                    t['name'] = 'RenamedChuck'
                    for p in t['pokemon']:
                        p['level'] = 100
        e_j = self._validate_with_override('trainers_johto.json', mut_chuck)
        self.assertTrue(any('[Law 2a Johto Inversion]' in e for e in e_j))

        # e) Law 17 Route trainer with empty region tag
        def mut_reg(r):
            r['trainers'][0]['region'] = ''
        e_r = self._validate_with_override('trainers_routes.json', mut_reg)
        self.assertTrue(any('[Law 17 Route Region]' in e for e in e_r))

        # f) Law 13a Deleting Burgh's Gym Guide (bank 35)
        def mut_del_burgh(d):
            d['hints'] = [h for h in d['hints'] if int(h['bank_id']) != 35]
        e_d = self._validate_with_override('dialogue_hints.json', mut_del_burgh)
        self.assertTrue(any('[Law 13a Missing Briefing]' in e and '35' in e for e in e_d))

    def test_19_law_8n_ecology_and_option1_starter_pacing(self):
        # a) Strict fish on land -> rejected
        def mut_fish_land(e):
            e['locations'][1]['methods']['grass'][0]['species'] = 'Seaking'
        e1 = self._validate_with_override('encounters.json', mut_fish_land)
        self.assertTrue(any('[Law 10a Ecology] Land table' in x for x in e1))

        # b) Grounded terrestrial Fire mon in Surf -> rejected
        def mut_land_surf(e):
            for loc in e['locations']:
                if 'surf' in loc['methods']:
                    loc['methods']['surf'][0]['species'] = 'Magby'
                    break
        e2 = self._validate_with_override('encounters.json', mut_land_surf)
        self.assertTrue(any('[Law 10a Ecology] Surf table' in x for x in e2))

        # c) Bird on Fishing Rod -> rejected
        def mut_bird_rod(e):
            for loc in e['locations']:
                if 'super_rod' in loc['methods']:
                    loc['methods']['super_rod'][0]['species'] = 'Pelipper'
                    break
        e3 = self._validate_with_override('encounters.json', mut_bird_rod)
        self.assertTrue(any('[Law 10a Ecology] Fishing table' in x for x in e3))

        # d) Early wild starter in Split 0 -> rejected
        def mut_early_starter(e):
            for loc in e['locations']:
                if loc.get('split') == 0 and 'grass' in loc['methods']:
                    loc['methods']['grass'][0]['species'] = 'Snivy'
                    break
        e4 = self._validate_with_override('encounters.json', mut_early_starter)
        self.assertTrue(any('[Law 10c Starter Pacing]' in x for x in e4))

    def test_19b_climate_tracks_forms_and_active_seasons(self):
        for species in ('ponyta', 'vulpix', 'sandshrew', 'minun', 'goldeen'):
            self.assertIsNone(vr.climate_requirement(species, 0, 107, 0))
        for species in ('vulpix', 'sandshrew'):
            self.assertIsNone(vr.climate_requirement(species, 1, 107, 3))
            self.assertIsNone(vr.climate_requirement(species, 1, 33, 0))
        self.assertIsNone(vr.climate_requirement('slugma', 0, 49, 0))
        self.assertIsNotNone(vr.climate_requirement('cryogonal', 0, 205, 3))

        def misplaced(enc):
            by_id = {loc['enc_id']: loc for loc in enc['locations']}
            route = by_id[107]
            for k, name in enumerate(('Vulpix', 'Sandshrew')):
                route['methods']['grass'][k].update(species=name, form=1)
            route['season_methods']['3']['grass'][0].update(species='Slugma', form=0)
            by_id[40]['methods']['grass'][0]['species'] = 'Snorunt'
            # Removing the only winter Cubchoo must invalidate the boss citation.
            for slot in by_id[111]['season_methods']['3']['shimmering_grass']:
                if slot['species'] == 'Cubchoo':
                    slot['species'] = 'Snover'

        errors = self._validate_with_override('encounters.json', misplaced)
        climate = [e for e in errors if '[Law 10a Climate]' in e]
        for detail in ('enc_107, Spring) grass Vulpix form 1', 'enc_107, Spring) grass Sandshrew form 1',
                       'enc_107, Winter) grass Slugma', 'enc_40, All year) grass Snorunt'):
            self.assertTrue(any(detail in e for e in climate), climate)
        self.assertTrue(any('[Law 13 Source]' in e and 'Beartic' in e and 'enc_111' in e for e in errors))

    def test_20_verify_docs_rejects_stale_difficulty_claims_in_hand_maintained_doctrine(self):
        orig_read_text = Path.read_text
        target = (ROOT / 'docs' / 'unwritten' / 'reference' / 'DESIGN_PHILOSOPHY.md').resolve()

        def fake_read_text(self_p: Path, *args, **kwargs):
            txt = orig_read_text(self_p, *args, **kwargs)
            if self_p.resolve() == target:
                return txt + '\nChallenge bosses carry 510 EVs and higher AI flags.\n'
            return txt

        Path.read_text = fake_read_text
        try:
            errs = verify_docs()
        finally:
            Path.read_text = orig_read_text
        self.assertTrue(any('DESIGN_PHILOSOPHY.md' in e and '510 EVs' in e for e in errs))

    def test_21_seasonal_overrides_cannot_bypass_ecology_or_starter_pacing(self):
        # Summer-only Magikarp in Twist Mountain grass (enc_23) -> rejected by Law 10a
        def mut_summer_fish(e):
            for loc in e['locations']:
                if loc['enc_id'] == 23:
                    loc['season_methods']['1']['grass'][0]['species'] = 'Magikarp'
                    break
        e1 = self._validate_with_override('encounters.json', mut_summer_fish)
        self.assertTrue(any('[Law 10a Ecology]' in x and 'Magikarp' in x for x in e1))

        # Summer-only Snivy in Split 0 Route 20 grass (enc_129) -> rejected by Law 10c
        def mut_summer_starter(e):
            for loc in e['locations']:
                if loc['enc_id'] == 129:
                    loc['season_methods']['1']['grass'][0]['species'] = 'Snivy'
                    break
        e2 = self._validate_with_override('encounters.json', mut_summer_starter)
        self.assertTrue(any('[Law 10c Starter Pacing]' in x and 'Snivy' in x for x in e2))

    def test_22_canonical_milestone_id_and_briefing_anchors_resist_tampering(self):
        # Rebinding Cheren to Red tr_834 at cap 100 -> rejected by Law 13 canonical ID check
        def mut_rebind_cheren(c):
            for ms in c['milestones']:
                if 'Cheren' in ms['name']:
                    ms['trainer_ids']['Normal'] = 834
                    ms['cap'] = 100
                    break
        e1 = self._validate_with_override('curriculum.json', mut_rebind_cheren)
        self.assertTrue(any('[Law 13 Trainer Binding]' in x for x in e1))

        # Relocating Burgh briefing from bank 35 line 6 to line 0 -> rejected by Law 13a
        def mut_reloc_burgh(d):
            for h in d['hints']:
                if h.get('bank_id') == 35 and h.get('line_id') == 6:
                    h['line_id'] = 0
                    break
        e2 = self._validate_with_override('dialogue_hints.json', mut_reloc_burgh)
        self.assertTrue(any('[Law 13a' in x and '35][6]' in x for x in e2))

        # Replacing Plaza Statue with unrelated prose -> rejected by Law 13a
        def mut_statue_prose(d):
            for h in d['hints']:
                if h.get('bank_id') == 156 and h.get('line_id') == 0:
                    h['text'] = 'Welcome to the Unova Pokemon League plaza!'
                    break
        e3 = self._validate_with_override('dialogue_hints.json', mut_statue_prose)
        self.assertTrue(any('[Law 13a' in x and '156][0]' in x for x in e3))

        # Mentioning phantom Pursuit on Plaza Statue (not on Grimsley) -> rejected by Law 13a
        def mut_statue_pursuit(d):
            for h in d['hints']:
                if h.get('bank_id') == 156 and h.get('line_id') == 0:
                    h['text'] = h['text'].replace('Knock Off', 'Pursuit')
                    break
        e4 = self._validate_with_override('dialogue_hints.json', mut_statue_pursuit)
        self.assertTrue(any('[Law 13a' in x and 'Pursuit' in x for x in e4))

    def test_23_rom_verifier_checks_item_prices_and_docs_verifier_checks_facts(self):
        # 1. Mutate a/0/2/4 Poké Ball price in compiled Vol. II ROM -> verify_rom rejects
        self.assertTrue(UNWRITTEN_BASE_ROM.exists(), 'Build build/nds/unwritten_base.nds first')
        with tempfile.TemporaryDirectory() as td:
            tmp_rom = Path(td) / 'mut_price.nds'
            _mutate_rom_narc_in_place(
                UNWRITTEN_BASE_ROM,
                tmp_rom,
                'a/0/2/4',
                lambda n: n.files.__setitem__(4, struct.pack('<H', 20) + bytes(n.files[4][2:])),
            )
            r = subprocess.run(
                [sys.executable, str(ROOT / 'tools' / 'nds' / 'verify_rom.py'), '--rom', str(tmp_rom), '--with-unwritten-base'],
                capture_output=True, text=True, cwd=str(ROOT),
            )
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('a/0/2/4', r.stdout + r.stderr)

        # 2. Inject factual cap/price error directly into ITEMS_AND_MARTS.md -> verify_docs rejects
        orig_read_text = Path.read_text
        target = (ROOT / 'docs' / 'unwritten' / 'reference' / 'ITEMS_AND_MARTS.md').resolve()

        def fake_read_text(self_p: Path, *args, **kwargs):
            txt = orig_read_text(self_p, *args, **kwargs)
            if self_p.resolve() == target:
                return txt.replace('Before Roxie (Split 1, Cap Lv 18)', 'Before Roxie (Split 1, Cap Lv 15)')
            return txt

        Path.read_text = fake_read_text
        try:
            errs = verify_docs()
        finally:
            Path.read_text = orig_read_text
        self.assertTrue(any('ITEMS_AND_MARTS.md' in e and 'Cap Lv 15' in e for e in errs))

    def test_24_reject_sol_ea59541_validator_bypasses_statue_split_eviolite_and_seasonal_starters(self):
        # 1. Statue "Grimsley uses Sacred Fire" (outside old 15-move allowlist) -> rejected!
        def mut_sacred_fire(d):
            for h in d['hints']:
                if h.get('bank_id') == 156 and h.get('line_id') == 0:
                    h['text'] = h['text'].replace('Knock Off, Dark pivots', 'Sacred Fire, Knock Off, Dark pivots')
                    break
        e1 = self._validate_with_override('dialogue_hints.json', mut_sacred_fire)
        self.assertTrue(any('[Law 13a Briefing Move]' in x and 'Sacred Fire' in x for x in e1))

        # 2. Statue "Grimsley uses Calm Mind" (belongs to Caitlin, NOT Grimsley!) -> rejected!
        def mut_calm_mind(d):
            for h in d['hints']:
                if h.get('bank_id') == 156 and h.get('line_id') == 0:
                    h['text'] = h['text'].replace('Knock Off, Dark pivots', 'Calm Mind, Knock Off, Dark pivots')
                    break
        e2 = self._validate_with_override('dialogue_hints.json', mut_calm_mind)
        self.assertTrue(any('[Law 13a Briefing Move]' in x and 'Calm Mind' in x and 'Grimsley' in x for x in e2))

        # 3. Changing Cheren's split from 0 -> 9 -> rejected by Law 13 Split Binding!
        def mut_cheren_split(c):
            for ms in c['milestones']:
                if 'Cheren' in ms['name']:
                    ms['split'] = 9
                    break
        e3 = self._validate_with_override('curriculum.json', mut_cheren_split)
        self.assertTrue(any('[Law 13 Split Binding]' in x for x in e3))

        # 4. Eviolite on fully-evolved Gigalith (tr_580) -> rejected by Law 15b Item Coherence!
        def mut_eviolite_fe(r):
            for t in r['trainers']:
                if t['id'] == 580:
                    t['pokemon'][1]['item'] = 'Eviolite'
                    break
        e4 = self._validate_with_override('trainers_routes.json', mut_eviolite_fe)
        self.assertTrue(any('[Law 15b AI Synergy]' in x and 'Eviolite' in x for x in e4))

        # 5. Removing Popplio from Twist Mountain Winter grass (season 3) -> rejected by Law 10c 4-season starter gate!
        def mut_spring_only_starter(e):
            for loc in e['locations']:
                if loc['enc_id'] == 23:
                    for sl in loc['season_methods']['3']['grass']:
                        if sl['species'] == 'Popplio':
                            sl['species'] = 'Beartic'
                    break
        e5 = self._validate_with_override('encounters.json', mut_spring_only_starter)
        self.assertTrue(any('[Law 10c Seasonal Starters]' in x and 'Popplio' in x for x in e5))

    def test_25_verify_rom_rejects_narc_container_header_corruption_and_readme_pool_drift(self):
        # 1. Corrupt declared NARC file_size byte in a/0/2/4 container header in-place via FAT offset (zero RAM spike!)
        self.assertTrue(UNWRITTEN_BASE_ROM.exists(), 'Build build/nds/unwritten_base.nds first')
        with tempfile.TemporaryDirectory() as td:
            tmp_rom = Path(td) / 'mut_narc_hdr.nds'
            shutil.copyfile(UNWRITTEN_BASE_ROM, tmp_rom)
            fid = self.rom.filenames.idOf('a/0/2/4')
            with open(tmp_rom, 'r+b') as f:
                f.seek(0x48)
                fat_off = struct.unpack('<I', f.read(4))[0]
                f.seek(fat_off + fid * 8)
                start_off, _end_off = struct.unpack('<II', f.read(8))
                f.seek(start_off + 8)
                old_sz = struct.unpack('<I', f.read(4))[0]
                f.seek(start_off + 8)
                f.write(struct.pack('<I', old_sz ^ 0x10))
            r = subprocess.run(
                [sys.executable, str(ROOT / 'tools' / 'nds' / 'verify_rom.py'), '--rom', str(tmp_rom), '--with-unwritten-base'],
                capture_output=True, text=True, cwd=str(ROOT),
            )
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('NARC container file_size mismatch', r.stdout + r.stderr)

        # 2. Downgrading Base BB2 Triple battle tr_384 to Single -> rejected by Law 15b!
        def mut_downgrade_fmt(u):
            for t in u['trainers']:
                if t['id'] == 384:
                    t['battle_format'] = 'single'
                    break
        ef = self._validate_with_override('trainers_unova.json', mut_downgrade_fmt)
        self.assertTrue(any('[Law 15b Battle Format]' in x and '384' in x for x in ef))

        # 3. Mutate 881 -> 999 in README.md -> verify_docs rejects!
        orig_read_text = Path.read_text
        readme_p = (ROOT / 'README.md').resolve()

        def fake_read_text(self_p: Path, *args, **kwargs):
            txt = orig_read_text(self_p, *args, **kwargs)
            if self_p.resolve() == readme_p:
                return txt.replace('881` active seasonal pools', '999` active seasonal pools')
            return txt

        Path.read_text = fake_read_text
        try:
            errs = verify_docs()
        finally:
            Path.read_text = orig_read_text
        self.assertTrue(any('README.md' in e and '881' in e for e in errs))

    def test_26_reject_opus_efd91ab_findings_party_size_format_swap_ai80_statue_mode_and_muk_rod(self):
        # 1. Trimming Triple trainer tr_269 to 2 mons -> rejected by Law 15b Party Size!
        def mut_triple_2mon(r):
            for t in r['trainers']:
                if t['id'] == 269:
                    t['pokemon'] = t['pokemon'][:2]
                    break
        e1 = self._validate_with_override('trainers_routes.json', mut_triple_2mon)
        self.assertTrue(any('[Law 15b Party Size]' in x and '269' in x for x in e1))

        # 2. Swapping Rotation tr_385 -> Double -> rejected by Law 15b Battle Format!
        def mut_rot_to_dbl(u):
            for t in u['trainers']:
                if t['id'] == 385:
                    t['battle_format'] = 'double'
                    break
        e2 = self._validate_with_override('trainers_unova.json', mut_rot_to_dbl)
        self.assertTrue(any('[Law 15b Battle Format]' in x and '385' in x for x in e2))

        # 3. Dropping 0x80 multi-battle AI flag on Triple tr_384 or Single-format multi-battle partner tr_589 -> rejected by Law 15b Multi-Battle AI!
        def mut_drop_ai80(u):
            for t in u['trainers']:
                if t['id'] == 384:
                    t['ai_flags'] = 7
                    break
        e3 = self._validate_with_override('trainers_unova.json', mut_drop_ai80)
        self.assertTrue(any('[Law 15b Multi-Battle AI]' in x and '384' in x for x in e3))

        def mut_drop_partner_ai80(u):
            for t in u['trainers']:
                if t['id'] == 589:
                    t['ai_flags'] = 7
                    break
        e3b = self._validate_with_override('trainers_unova.json', mut_drop_partner_ai80)
        self.assertTrue(any('[Law 15b Multi-Battle AI]' in x and '589' in x for x in e3b))

        # 4. Removing '(on Challenge)' qualifier from Grimsley's Sucker Punch on Plaza Statue -> rejected by Law 13a Briefing Mode!
        def mut_statue_mode(d):
            for h in d['hints']:
                if h.get('bank_id') == 156 and h.get('line_id') == 0:
                    h['text'] = h['text'].replace('Knock Off, Dark pivots', 'Knock Off, Sucker Punch, Dark pivots')
                    break
        e4 = self._validate_with_override('dialogue_hints.json', mut_statue_mode)
        self.assertTrue(any('[Law 13a Briefing Mode]' in x and 'Sucker Punch' in x for x in e4))

        # 5. Putting Muk on Castelia Sewers Fishing Rod -> rejected by Law 10a Ecology!
        def mut_muk_rod(e):
            for loc in e['locations']:
                if loc['enc_id'] == 37:
                    loc['methods']['super_rod'][0]['species'] = 'Muk'
                    break
        e5 = self._validate_with_override('encounters.json', mut_muk_rod)
        self.assertTrue(any('[Law 10a Ecology]' in x and 'Muk' in x for x in e5))

        # 6. Stale separate Layer 2b Nuzlocke patch reference in FEATURE_CATALOG.md -> rejected by verify_docs!
        orig_read_text = Path.read_text
        fc_p = (ROOT / 'docs' / 'nds' / 'FEATURE_CATALOG.md').resolve()

        def fake_read_text(self_p: Path, *args, **kwargs):
            txt = orig_read_text(self_p, *args, **kwargs)
            if self_p.resolve() == fc_p:
                return txt.replace('Built-in Nuzlocke Challenge (Vol. I)', 'Layer 2b: Optional Nuzlocke (`boundless-black2-nuzlocke.xdelta`)')
            return txt

        Path.read_text = fake_read_text
        try:
            e6 = verify_docs()
        finally:
            Path.read_text = orig_read_text
        self.assertTrue(any('FEATURE_CATALOG.md' in x for x in e6))

    def test_27_reject_law4d_dups_ability_synergy_law8o_preevo_law8p_wild_cap_rom_fmt_and_contradicting_docs(self):
        # 1. Duplicate move & missing Rock move on Rocky Payload Bombirdier -> rejected by Law 15b!
        def mut_dup_and_rock(r):
            for t in r['trainers']:
                if t['id'] == 1224:
                    t['pokemon'][1]['moves'] = ['Dual Wingbeat', 'Foul Play', 'Drill Run', 'Dual Wingbeat']
                    break
        e1 = self._validate_with_override('trainers_routes.json', mut_dup_and_rock)
        self.assertTrue(any('[Law 15b Duplicate Move]' in x and '1224' in x for x in e1))
        self.assertTrue(any('[Law 15b AI Synergy]' in x and 'Rocky Payload' in x for x in e1))

        # 2. Removing Aipom from Normal-mode route trainer tr_565 AND wild encounters (leaving it only on Challenge Cheren tr_764) -> rejected by per-mode Law 11c!
        tr_obj = json.loads((DATA_DIR / 'trainers_routes.json').read_text(encoding='utf-8'))
        for t in tr_obj['trainers']:
            if t['id'] == 565:
                t['pokemon'] = [p for p in t['pokemon'] if p['species'] != 'Aipom']
        enc_obj = json.loads((DATA_DIR / 'encounters.json').read_text(encoding='utf-8'))
        for loc in enc_obj['locations']:
            for sls in loc.get('methods', {}).values():
                for sl in sls:
                    if sl.get('species') == 'Aipom':
                        sl['species'] = 'Ambipom'
            for sm in loc.get('season_methods', {}).values():
                for sls in sm.values():
                    for sl in sls:
                        if sl.get('species') == 'Aipom':
                            sl['species'] = 'Ambipom'

        def fake_load_aipom(name, default=None):
            if name == 'trainers_routes.json':
                return copy.deepcopy(tr_obj)
            if name == 'encounters.json':
                return copy.deepcopy(enc_obj)
            return _ORIG_LOAD_JSON(name, default)

        vr.load_json = fake_load_aipom
        try:
            e2, _ = vr.validate_all(self.rom)
        finally:
            vr.load_json = _ORIG_LOAD_JSON
        self.assertTrue(any('[Law 11c Pre-Evo Visibility (Easy/Normal)]' in x and 'Aipom' in x for x in e2))

        # 3. Setting a wild encounter slot to Lv 90 -> rejected by Law 9c Wild Level Cap (Mt. Silver <=70)!
        def mut_lv90_wild(e):
            loc = next(x for x in e['locations'] if x['enc_id'] == 138)
            loc['methods']['grass'][0]['min'] = 90
            loc['methods']['grass'][0]['max'] = 92
        e3 = self._validate_with_override('encounters.json', mut_lv90_wild)
        self.assertTrue(any('[Law 9c Wild Level Cap]' in x and 'enc_138' in x for x in e3))

        # 4. Mutating Base Rotation trainer tr_385 -> Double directly in ROM a/0/9/1 bytes -> rejected by verify_rom!
        self.assertTrue(UNWRITTEN_BASE_ROM.exists(), 'Build build/nds/unwritten_base.nds first')
        with tempfile.TemporaryDirectory() as td:
            tmp_rom = Path(td) / 'mut_fmt385.nds'
            _mutate_rom_narc_in_place(
                UNWRITTEN_BASE_ROM,
                tmp_rom,
                'a/0/9/1',
                lambda n: n.files.__setitem__(385, bytes(n.files[385][:2]) + bytes([1]) + bytes(n.files[385][3:])),
            )
            r = subprocess.run(
                [sys.executable, str(ROOT / 'tools' / 'nds' / 'verify_rom.py'), '--rom', str(tmp_rom), '--with-unwritten-base'],
                capture_output=True, text=True, cwd=str(ROOT),
            )
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('altered Base BB2 battle format 3 -> 1', r.stdout + r.stderr)

        # 5. Appending a contradicting wrong-order patch sentence to FEATURE_CATALOG.md -> rejected by verify_docs!
        orig_read_text = Path.read_text
        fc_p = (ROOT / 'docs' / 'nds' / 'FEATURE_CATALOG.md').resolve()

        def fake_read_text(self_p: Path, *args, **kwargs):
            txt = orig_read_text(self_p, *args, **kwargs)
            if self_p.resolve() == fc_p:
                return txt + '\nNote: You can also apply Vol. II -> Nuzlocke directly.\n'
            return txt

        Path.read_text = fake_read_text
        try:
            e5 = verify_docs()
        finally:
            Path.read_text = orig_read_text
        self.assertTrue(any('FEATURE_CATALOG.md' in x and 'Vol. II -> Nuzlocke' in x for x in e5))

        # 6. Verify Infinite Repel cheat is removed from Xtransceiver a/0/5/6[1286] in compiled Vol. II ROM
        #    (preserving Var 0x5011 when unlocked via the Aspertia Home Wii + SELECT Quick Menu)
        rx_rom_ir = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        n056_ir = ndspy.narc.NARC(rx_rom_ir.getFileByName('a/0/5/6'))
        s1286 = bytes(n056_ir.files[1286])
        self.assertEqual(len(s1286), 949)
        self.assertEqual(s1286[0x0304:0x0310], bytes.fromhex('1E 00 1D 00 00 00 00 00 00 00 00 00'))
        self.assertEqual(s1286[0x0391:0x0397], bytes.fromhex('28 00 11 50 00 00'))

    def test_28_reject_sol_opus_3c42cfb_findings_cap_fingerprint_grottos_starter_johto_story_cap_and_prose_order(self):
        # 1. Mutating Cut power 65 -> 70 BP -> rejected by HM Balance Parity guard!
        def mut_cut70(m):
            for entry in m['moves']:
                if entry.get('move') == 'Cut':
                    entry['power'] = 70
        e1 = self._validate_with_override('balance_moves.json', mut_cut70)
        self.assertTrue(any('[HM Balance Parity]' in x and 'Cut=70' in x for x in e1))

        # 2. Raising Hidden Grotto 11 to Lv 73 -> rejected by Law 9c Grotto Level Cap!
        def mut_grotto73(g):
            g11 = next(x for x in g['grottos'] if x['grotto_id'] == 11)
            g11['pokemon_tiers'][0][0]['max_level'] = 73
        e2 = self._validate_with_override('hidden_grottos.json', mut_grotto73)
        self.assertTrue(any('[Law 9c Grotto Level Cap]' in x and 'Grotto 11' in x for x in e2))

        # 3. Creating a >=12-level intra-table evo-clamp outlier OR exceeding Johto Act II ceiling Lv 74 -> rejected by Law 9c!
        def mut_johto_wild(e):
            e148 = next(x for x in e['locations'] if x['enc_id'] == 148)
            e148['methods']['grass'][0]['min'] = 20
            e148['methods']['grass'][0]['max'] = 23
            e149 = next(x for x in e['locations'] if x['enc_id'] == 149)
            e149['methods']['grass'][0]['min'] = 73
            e149['methods']['grass'][0]['max'] = 76
        e3 = self._validate_with_override('encounters.json', mut_johto_wild)
        self.assertTrue(any('[Law 9c-iii Wild Spread]' in x and 'enc_148' in x for x in e3))
        self.assertTrue(any('[Law 9c Wild Level Cap]' in x and 'enc_149' in x for x in e3))

        # 4. Raising Split 4 story rival Hugh (tr_368) to Lv 36 (> cap 35) -> rejected by Law 15a Story Cap!
        def mut_hugh36(u):
            t368 = next(x for x in u['trainers'] if x['id'] == 368)
            t368['pokemon'][-1]['level'] = 36
        e4 = self._validate_with_override('trainers_unova.json', mut_hugh36)
        self.assertTrue(any('[Law 15a Story Cap]' in x and 'tr_368' in x for x in e4))

        # 5. All 7 Sol + Opus prose patch-order paraphrases -> rejected by verify_docs!
        bad_sentences = [
            'Apply the Nuzlocke patch on top of Base + Vol. II.',
            'For the sequential stack, apply the Nuzlocke patch after installing Vol. II.',
            'Apply the Vol. II patch first, then the Nuzlocke patch.',
            'Patch Base, then Vol. II, then Nuzlocke.',
            'Apply nuzlocke.xdelta onto your Vol. II ROM.',
            'Apply vol2-on-nuzlocke.xdelta to the Layer 1 Vol. I ROM.',
            'Install Vol. II, then Nuzlocke.',
        ]
        orig_read_text = Path.read_text
        fc_p = (ROOT / 'docs' / 'nds' / 'FEATURE_CATALOG.md').resolve()
        for sent in bad_sentences:
            def fake_rt(self_p: Path, *args, _s=sent, **kwargs):
                txt = orig_read_text(self_p, *args, **kwargs)
                if self_p.resolve() == fc_p:
                    return txt + f'\n{_s}\n'
                return txt
            Path.read_text = fake_rt
            try:
                errs_p = verify_docs()
            finally:
                Path.read_text = orig_read_text
            self.assertTrue(
                any('FEATURE_CATALOG.md' in x and 'contradicting' in x for x in errs_p),
                f'verify_docs missed prose paraphrase: {sent!r} (got {errs_p})',
            )

        # 6. Enhanced installs AI hooks in overlay 170. Vol. II must preserve
        # that exact overlay and the original Collection battle scripts.
        from tools.nds.patch_features import COL_BASE_ROM_PATH
        rx_rom_ai = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        base_rom_ai = ndspy.rom.NintendoDSRom.fromFile(COL_BASE_ROM_PATH)
        self.assertEqual(rx_rom_ai.loadArm9Overlays([170])[170].data,
                         self.rom.loadArm9Overlays([170])[170].data)
        self.assertEqual(rx_rom_ai.getFileByName('a/1/6/9'),
                         base_rom_ai.getFileByName('a/1/6/9'))

    def test_29_select_quick_menu_and_season_override(self):
        """Verify SELECT Quick Menu (script 10091 in a/0/5/6[1244], text 42..58 in a/0/0/3[479])
        and persistent Season override hook (ARM9 @ 0x02034F6C -> Hook_Season_GetRTC)."""
        from tools.nds.build_patch import SELECT_MENU_TEXT_ENTRIES, WII_MENU_TEXT_ENTRIES, load_payload_symbols
        from tools.unwritten.base_lib import decode_gen5_text

        rx_rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        syms = load_payload_symbols()

        # 1. ARM9 @ 0x02034F6C -> Hook_Season_GetRTC (uncompressed ARM9 in Enhanced builds)
        raw_a9 = bytes(rx_rom.arm9)
        season_off = 0x02034F6C - rx_rom.arm9RamAddress
        stub = raw_a9[season_off : season_off + 16]
        dst = struct.unpack_from('<I', stub, 12)[0]
        self.assertEqual(dst, syms['Hook_Season_GetRTC'] | 1)

        # 2. Text bank a/0/0/3[479], a/0/0/2[375], and Law 13 briefings decrypt cleanly with BW2's exact
        #    forward engine key ((messageId + 3) * 0x2983) & 0xFFFF (preventing ???????? corruption in-game)
        from tools.nds.build_patch import ABILITY_DESC_UPDATES
        from tools.unwritten.unwritten_abilities import ABILITY_DESCRIPTIONS
        def _bw2_forward_decode(raw_tbl: bytes, msg_id: int) -> str:
            _sc, _cnt, _, _, _soff = struct.unpack_from('<HHIII', raw_tbl, 0)
            _off, _ln, _ = struct.unpack_from('<IHH', raw_tbl, _soff + 4 + msg_id * 8)
            _words = struct.unpack_from(f'<{_ln}H', raw_tbl, _soff + _off)
            _k = ((msg_id + 3) * 0x2983) & 0xFFFF
            _dec = []
            for _w in _words:
                _dec.append(_w ^ _k)
                _k = ((_k << 3) | (_k >> 13)) & 0xFFFF
            self.assertEqual(_dec[-1], 0xFFFF, f'msg {msg_id} failed BW2 forward key ((id+3)*0x2983)')
            return ''.join('\n' if c == 0xFFFE else (chr(c) if 0x20 <= c < 0xF000 else '') for c in _dec[:-1])

        n003 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/0/3'))
        raw_479 = bytes(n003.files[479])
        lines = decode_gen5_text(raw_479)
        self.assertEqual(len(lines), max(SELECT_MENU_TEXT_ENTRIES) + 1)
        self.assertIn('booted up the PC', _bw2_forward_decode(raw_479, 0))
        for idx, expected_txt in SELECT_MENU_TEXT_ENTRIES.items():
            self.assertEqual(lines[idx], expected_txt)
            self.assertEqual(_bw2_forward_decode(raw_479, idx), expected_txt)
            self.assertTrue(all(0x20 <= ord(ch) <= 0x7E for ch in expected_txt), f'Non-ASCII char in line {idx}')
        raw_173 = bytes(n003.files[173])
        lines_173 = decode_gen5_text(raw_173)
        self.assertEqual(len(lines_173), max(WII_MENU_TEXT_ENTRIES) + 1)
        for idx, expected_txt in WII_MENU_TEXT_ENTRIES.items():
            self.assertEqual(lines_173[idx], expected_txt)
            self.assertEqual(_bw2_forward_decode(raw_173, idx), expected_txt)
        n002 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/0/2'))
        raw_375 = bytes(n002.files[375])
        for ab_id, expected_desc in ABILITY_DESC_UPDATES.items():
            self.assertEqual(_bw2_forward_decode(raw_375, ab_id), expected_desc)
        for ab_id, expected_desc in ABILITY_DESCRIPTIONS.items():
            self.assertEqual(_bw2_forward_decode(raw_375, ab_id), expected_desc)
        dlg_cfg = json.loads((DATA_DIR / 'dialogue_hints.json').read_text())
        for h in dlg_cfg['hints']:
            _bw2_forward_decode(bytes(n003.files[int(h['bank_id'])]), int(h['line_id']))

        # 3. Script a/0/5/6[1244] contains 10090 (PC) & 10091 (SELECT Quick Menu)
        n056 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/5/6'))
        sc = bytes(n056.files[1244])
        rel0, rel1, sentinel = struct.unpack_from('<IIH', sc, 0)
        self.assertEqual(sentinel, 0xFD13)
        self.assertEqual(4 + rel0, 0x0022)
        self.assertEqual(sc[0x0022:0x0024], b'\x2e\x00')  # LockAll of script 10090
        s10091_off = 8 + rel1
        self.assertEqual(s10091_off, 1636)
        self.assertEqual(sc[s10091_off : s10091_off + 2], b'\x2e\x00')  # LockAll of script 10091
        tail = sc[s10091_off:]
        # All 5 Season override setters (0x5014, 0..4), Day Cycle (0x5015), Auto Run (0x500F),
        # Wii-gated Infinite Repel (0x5017 gate + 0x5011 toggle), party-count Portable PC gate (0x8027),
        # and Running Shoes Auto Run gate (flag 0x0963 -> 0x8028)
        self.assertIn(struct.pack('<HHH', 0x0103, 0x8027, 0), tail)
        self.assertIn(struct.pack('<HHH', 0x0019, 0x8027, 0), tail)
        self.assertIn(struct.pack('<HHH', 0x0025, 0x0963, 0x8028), tail)
        self.assertIn(struct.pack('<HHH', 0x0019, 0x8028, 0), tail)
        for sv in range(5):
            self.assertIn(struct.pack('<HHH', 0x0028, 0x5014, sv), tail)
        self.assertIn(struct.pack('<HHH', 0x0028, 0x5015, 0), tail)
        self.assertIn(struct.pack('<HHH', 0x0028, 0x5015, 1), tail)
        self.assertIn(struct.pack('<HHH', 0x0028, 0x500F, 0), tail)
        self.assertIn(struct.pack('<HHH', 0x0028, 0x500F, 1), tail)
        self.assertIn(struct.pack('<HHH', 0x0019, 0x5017, 0), tail)
        self.assertIn(struct.pack('<HHH', 0x0028, 0x5011, 0), tail)
        self.assertIn(struct.pack('<HHH', 0x0028, 0x5011, 1), tail)
        # 4. Home Wii script a/0/5/6[856] toggles 0x5017 and clears 0x5011 when turned OFF
        sc_wii = bytes(n056.files[856])
        self.assertGreater(len(sc_wii), 3784)
        wii_tail = sc_wii[3784:]
        self.assertIn(struct.pack('<HHH', 0x0028, 0x5017, 1), wii_tail)
        self.assertIn(struct.pack('<HHH', 0x0028, 0x5017, 0), wii_tail)
        self.assertIn(struct.pack('<HHH', 0x0028, 0x5011, 0), wii_tail)
        # Verify JumpIf EQ to PC entry (0x0024) right after LockAll
        pc_jump_found = False
        for i in range(len(tail) - 7):
            if tail[i : i + 3] == b'\x1f\x00\x01':
                rel = struct.unpack_from('<i', tail, i + 3)[0]
                if (s10091_off + i + 7 + rel) == 0x0024:
                    pc_jump_found = True
                    break
        self.assertTrue(pc_jump_found, 'Script 10091 missing jump to PC System entry (0x0024)')
        # 5. Fast Pokémon Center: Nurse script a/0/5/6[1231] skips greeting/Yes-No straight to healing
        sc_pc = bytes(n056.files[1231])
        self.assertEqual(len(sc_pc), 4328)
        def _rel_target(at: int, op: int) -> int:
            got_op, rel = struct.unpack_from('<Hi', sc_pc, at)
            self.assertEqual(got_op, op, f'a/0/5/6[1231]@{at:#06x} opcode {got_op:#x} != {op:#x}')
            return at + 6 + rel
        self.assertEqual(_rel_target(0x034A, 0x001E), 0x03F1)  # skip greeting & Yes/No
        self.assertEqual(_rel_target(0x0414, 0x001E), 0x043A)  # skip Poké Ball hand-off
        self.assertEqual(_rel_target(0x043A, 0x0004), 0x0635)  # healing machine sequence kept
        self.assertEqual(sc_pc[0x0440:0x0442], b'\x04\x01')  # PokePartyRecoverAll kept
        self.assertEqual(_rel_target(0x0448, 0x001E), 0x045C)  # -> Pokérus check
        self.assertEqual(_rel_target(0x049B, 0x0004), 0x0590)  # single farewell line
        self.assertEqual(_rel_target(0x04A1, 0x001E), 0x04AB)
        # 6. Follower returns to its Poké Ball on blackout (1230) and overworld healers (Mom 856, Doctors/Nurses 1239)
        for heal_idx in (856, 1230, 1239):
            sc_h = bytes(n056.files[heal_idx])
            self.assertIn(struct.pack('<HH', 0x0009, 0x5004), sc_h, f'a/0/5/6[{heal_idx}] missing v5004 push')
            self.assertIn(struct.pack('<HHH', 0x0028, 0x5004, 1), sc_h, f'a/0/5/6[{heal_idx}] missing v5004 recall')
            self.assertIn(struct.pack('<HH', 0x000A, 0x5004), sc_h, f'a/0/5/6[{heal_idx}] missing v5004 pop')

    def test_30_3ds_backport_parity(self):
        """Verify 3DS-backported Battle Info upgrades, DexNav uncaught search, and OW 0xE000 actor save exclusion."""
        from tools.nds.build_patch import (
            decode_thumb_bl, extract_autoloads, load_dexnav_binaries, load_payload_symbols,
        )
        from tools.nds.patch_features import COL_AL6_ADDR, LAYER1_FEATURES, collect_hooks

        rx_rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        syms = load_payload_symbols()
        hooks = collect_hooks(LAYER1_FEATURES)
        raw_a9 = bytes(rx_rom.arm9)

        # 1. AL[6] byte patches (e.g. Nuzlocke Set-style skip) intact
        _, _, segs = extract_autoloads(raw_a9)
        al6_addr, al6_data, _, _ = segs[6]
        self.assertEqual(al6_addr, COL_AL6_ADDR)
        for patch_addr, _, new_b, _ in hooks['al6_bytes']:
            rel = patch_addr - al6_addr
            self.assertEqual(bytes(al6_data[rel : rel + len(new_b)]), new_b)

        # 2. Target-Select effectiveness pills hooks in OV 167 & OV 168
        ov167 = rx_rom.loadArm9Overlays([167])[167]
        ov168 = rx_rom.loadArm9Overlays([168])[168]
        for ov, addr, sym in (
            (ov167, 0x021CEF72, 'Hook_BattleInfo_StartTargetSelect'),
            (ov168, 0x021EAE44, 'Hook_BattleInfo_DrawTargetPanels'),
            (ov168, 0x021EDD70, 'Hook_BattleInfo_PrintTargetName'),
        ):
            rel = addr - ov.ramAddress
            self.assertEqual(decode_thumb_bl(addr, bytes(ov.data[rel : rel + 4])), syms[sym])

        # 3. Always-On Battle Type Icons + VRAM palette rows 13..15 (0x1A0) inside compiled payload
        al7_addr, al7_data, _, _ = segs[7]
        gauge_off = syms['c_hook_battle_info_gauge_update'] - al7_addr
        gauge_code = bytes(al7_data[gauge_off : gauge_off + 0x460])
        # Old move/target-select-only state pointer 0x021CEED9 must NOT be checked
        self.assertNotIn(struct.pack('<I', 0x021CEED9), gauge_code)
        # VRAM palette offset 0x1A0 (rows 13..15) is passed instead of colliding 0x140 (rows 10..12):
        # Clang encodes 0x1A0 as (0x100 + 0xA0) via `adds r3, #0xA0` (0x33A0) or literal 0x1A0
        has_1a0 = (
            struct.pack('<I', 0x1A0) in gauge_code
            or b'\xa0\x33' in gauge_code
            or any(gauge_code[i : i + 2] in (b'\xd0\x20', b'\xd0\x21', b'\xd0\x22', b'\xd0\x23')
                   for i in range(0, len(gauge_code), 2))
        )
        self.assertTrue(has_1a0, 'c_hook_battle_info_gauge_update missing 0x1A0 VRAM palette offset')
        self.assertNotIn(b'\x40\x33', gauge_code[:0x100])  # old 0x100 + 0x40 = 0x140 gone

        # 4. Native-BW2 DexNav App (DXNV) & Radar Panel (DXNP) installed in a/2/9/6[58..59] (and preserved across Vol. II habitat rebuild)
        n296 = ndspy.narc.NARC(rx_rom.getFileByName('a/2/9/6'))
        exp_dxnv, exp_dxnp = load_dexnav_binaries()
        self.assertEqual(bytes(n296.files[58]), exp_dxnv)
        self.assertEqual(bytes(n296.files[59]), exp_dxnp)

        # 5. Overworld 0xE000 transient actor save/load exclusion hooks in ARM9
        for addr, sym in (
            (0x0200FB70, 'Hook_ActorSave_Save'),
            (0x0200FBB8, 'Hook_ActorSave_Load'),
        ):
            off = addr - rx_rom.arm9RamAddress
            stub = raw_a9[off : off + 16]
            self.assertEqual(struct.unpack_from('<I', stub, 12)[0], syms[sym] | 1)

        # 6. Shiny Sparkle (bit 8) + DexNav Shiny (bit 9) + Shiny Odds (bit 10) hard-locked ON;
        #    Battle Info (bit 12) + Fast Battles (bits 0 & 5) + 3D Backdrops (bit 11 cleared -> 0x1721) default ON
        opt_off = syms['c_hook_collection_get_option_flags'] - al7_addr
        opt_code = bytes(al7_data[opt_off : opt_off + 0x80])
        default_off = syms['BB2_DEFAULT_OPT_FLAGS'] - al7_addr
        self.assertEqual(struct.unpack_from('<I', al7_data, default_off)[0], 0x1721)
        self.assertIn(struct.pack('<I', syms['BB2_DEFAULT_OPT_FLAGS']), opt_code)
        has_0700 = (
            struct.pack('<I', 0x0700) in opt_code
            or any(opt_code[i : i + 2] in (b'\x07\x20', b'\x07\x21', b'\x07\x22', b'\x07\x23', b'\x07\x24', b'\x07\x25')
                   for i in range(0, len(opt_code), 2))
        )
        self.assertTrue(has_0700, 'c_hook_collection_get_option_flags must OR 0x0700 (bits 8, 9, 10) on initialized saves')
        ov140_src = (Path(__file__).resolve().parents[2] / 'nds/overlays/ov140_options.c').read_text(encoding='utf-8')
        self.assertNotIn('src_rows[num_rows++] = 11u', ov140_src, 'SPEED LEVEL row (11) must not appear in Options menu')
        self.assertNotIn('src_rows[num_rows++] = 12u', ov140_src, 'SHINY SPARKLE row (12) must not appear in Options menu')
        self.assertIn('FAST BATTLES', ov140_src)
        self.assertNotIn('flags |= 0x30u', ov140_src, 'FAST BATTLES must not set overworld speed bit 4')
        rules_src = (Path(__file__).resolve().parents[2] / 'nds/payload/difficulty_rules.c').read_text(encoding='utf-8')
        self.assertIn('(1u << 4)', rules_src, 'GetOptionFlags must mask Collection fast-overworld bit 4')

    def test_opening_move_and_evolution_timing(self):
        """The compiled sets must be usable by the intended level in both capped modes."""
        from tools.unwritten.base_preparation import capture_moves

        rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        sets = ndspy.narc.NARC(rom.getFileByName('a/0/1/8'))
        for species, move, level, ready in (
            ('Wooloo', 'Double Kick', 13, (13, 14)),
            ('Purrloin', 'Snarl', 11, (13, 14)),
            ('Liepard', 'Snarl', 11, (11,)),
            ('Litleo', 'Flame Burst', 24, (24, 26)),
            ('Wooper', 'Mud Bomb', 18, (18, 19)),
            ('Quagsire', 'Mud Bomb', 18, (18,)),
            ('Klink', 'Discharge', 39, (41, 44)),
            ('Klang', 'Discharge', 41, (41, 44)),
            ('Klinklang', 'Discharge', 41, (44,)),
        ):
            with self.subTest(species=species):
                raw = sets.files[self.lut.rom_species(species)]
                mid = self.lut.move_id(move)
                self.assertNotIn(mid, rl.read_levelup_moves(raw, level - 1))
                self.assertIn(mid, rl.read_levelup_moves(raw, level))
                for cap in ready:
                    self.assertIn(mid, capture_moves(raw, cap))
        evolutions = ndspy.narc.NARC(rom.getFileByName('a/0/1/9'))
        for source, target, level in [('Klink', 'Klang', 30), ('Klang', 'Klinklang', 44)]:
            record = evolutions.files[self.lut.rom_species(source)]
            self.assertIn((4, level, self.lut.rom_species(target)), struct.iter_unpack('<HHH', record))

    def test_31_mega_evolution_parity(self):
        """Verify Law 5f: all 128 Mega forms synced across a/0/6/5[1017], a/0/1/6, a/0/1/8, and TML1."""
        from tools.unwritten.base_lib import (
            BB2Lookup, personal_index_for, parse_mega_table, read_personal,
            build_ext_tm_bit_map, read_tml1_compat,
        )
        from research.scripts.ingest_nds_roms import TYPES

        rx_rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        bs_rom = ndspy.rom.NintendoDSRom.fromFile(str(BASE_ROM))
        lut = BB2Lookup(rx_rom)
        n065 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/6/5'))
        n016_rx = ndspy.narc.NARC(rx_rom.getFileByName('a/0/1/6'))
        n016_bs = ndspy.narc.NARC(bs_rom.getFileByName('a/0/1/6'))
        n018_rx = ndspy.narc.NARC(rx_rom.getFileByName('a/0/1/8'))
        tml_rx = bytes(ndspy.narc.NARC(rx_rom.getFileByName('a/0/2/5')).files[rl.TML1_FILE_IDX])
        ext_map = build_ext_tm_bit_map(rx_rom)

        recs = parse_mega_table(bytes(n065.files[rl.MEGA_TABLE_FILE_IDX]), lut)
        by_key = {}
        for r in recs:
            by_key.setdefault((r['rom_species'], r['form']), r)
        self.assertEqual(len(by_key), 128)

        # Spot-check iconic & upgraded Mega abilities, types, and stats in compiled ROM
        # 1. Mega Blastoise: Mega Launcher, Water/Steel, HP preserved (79), BST 640
        bl_id = lut.rom_species('Blastoise')
        bl_p0 = personal_index_for(n016_rx, bl_id, 0)
        bl_pf = personal_index_for(n016_rx, bl_id, 1)
        bl_m = read_personal(bytes(n016_rx.files[bl_pf]))
        self.assertEqual(lut.ability_names[by_key[(bl_id, 1)]['ability_id']], 'Mega Launcher')
        self.assertEqual(lut.ability_names[bl_m['ability1']], 'Mega Launcher')
        self.assertEqual(lut.ability_names[bl_m['ability_hidden']], 'Mega Launcher')
        self.assertEqual((TYPES[bl_m['type1']], TYPES[bl_m['type2']]), ('Water', 'Steel'))
        self.assertEqual(bl_m['hp'], read_personal(bytes(n016_rx.files[bl_p0]))['hp'])

        # 2. Upgraded Mega abilities in both a/0/6/5[1017] and a/0/1/6
        for sp_nm, fm, exp_ab in (
            ('Gallade', 1, 'Sharpness'),
            ('Audino', 1, 'Regenerator'),
            ('Butterfree', 1, 'Compoundeyes'),
            ('Charizard', 1, 'Tough Claws'),
            ('Charizard', 2, 'Drought'),
            ('Eelektross', 1, 'Eelevate'),
        ):
            rom_species = lut.rom_species(sp_nm)
            self.assertEqual(lut.ability_names[by_key[(rom_species, fm)]['ability_id']], exp_ab)
            pf = personal_index_for(n016_rx, rom_species, fm)
            pr = read_personal(bytes(n016_rx.files[pf]))
            self.assertEqual(lut.ability_names[pr['ability1']], exp_ab)
            self.assertEqual(lut.ability_names[pr['ability_hidden']], exp_ab)

        # 3. Exhaustive parity across all 128 Megas (HP delta, abilities, learnset, TM01-95, TML1 against true base_form u0)
        for (sp, fm), r in by_key.items():
            p0 = personal_index_for(n016_rx, sp, int(r.get('u0', 0)))
            pf = personal_index_for(n016_rx, sp, fm)
            b0_r = read_personal(bytes(n016_rx.files[p0]))
            mf_r = read_personal(bytes(n016_rx.files[pf]))
            b0_v = read_personal(bytes(n016_bs.files[p0]))
            mf_v = read_personal(bytes(n016_bs.files[pf]))
            self.assertEqual(mf_r['hp'], max(1, min(255, b0_r['hp'] + (mf_v['hp'] - b0_v['hp']))))
            self.assertEqual((mf_r['ability1'], mf_r['ability2'], mf_r['ability_hidden']), (r['ability_id'],) * 3)
            self.assertEqual(bytes(n018_rx.files[pf]), bytes(n018_rx.files[p0]))
            self.assertEqual(bytes(n016_rx.files[pf])[0x28:0x35], bytes(n016_rx.files[p0])[0x28:0x35])
            self.assertEqual(read_tml1_compat(tml_rx, pf, ext_map), read_tml1_compat(tml_rx, p0, ext_map))

        # 4. Mega-ability move synergies compiled (Pixilate Hyper Voice on Gardevoir & Altaria, etc.)
        for sp_nm, mv_nm in (('Gardevoir', 'Hyper Voice'), ('Altaria', 'Hyper Voice'), ('Pinsir', 'Quick Attack')):
            rom_species = lut.rom_species(sp_nm)
            mid = lut.move_id(mv_nm)
            raw = bytes(n018_rx.files[rom_species])
            mids = {struct.unpack_from('<HH', raw, o)[0] for o in range(0, len(raw) - 3, 4)}
            self.assertIn(mid, mids, f'{sp_nm} missing {mv_nm} in compiled a/0/1/8')

    def test_32_trade_and_gift_parity(self):
        """Verify Law 12b: all 35 in-game trades (a/1/6/3) and 9 scripted gift patches (a/0/5/6) compiled cleanly."""
        from tools.unwritten.base_lib import BB2Lookup, TRADE_NATURE_NAMES

        rx_rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        lut = BB2Lookup(rx_rom)
        n163 = ndspy.narc.NARC(rx_rom.getFileByName('a/1/6/3'))
        n056 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/5/6'))
        self.assertEqual(len(n163.files), 35)

        # Every trade has non-neutral nature, >=2x31 IVs, and a worthwhile held item
        for idx, rec in enumerate(n163.files):
            self.assertEqual(len(rec), 108)
            u = struct.unpack('<27I', rec)
            self.assertEqual(u[0], idx)
            self.assertNotIn(u[11], (0, 6, 12, 18, 24, 255), f'Trade #{idx} neutral/random nature')
            self.assertGreaterEqual(sum(1 for v in u[4:10] if v == 31), 2, f'Trade #{idx} weak IVs {u[4:10]}')
            self.assertNotEqual(u[19], 0, f'Trade #{idx} missing held item')

        # Spot-check milestone-helping overworld trades
        def check_trade(idx, exp_sp, exp_lv, exp_nat, exp_item):
            u = struct.unpack('<27I', n163.files[idx])
            self.assertEqual(lut.species_names[u[1]], exp_sp)
            self.assertEqual(u[3], exp_lv)
            self.assertEqual(TRADE_NATURE_NAMES[u[11]], exp_nat)
            self.assertEqual(lut.item_names[u[19]], exp_item)

        check_trade(24, 'Petilil', 24, 'Timid', 'Sun Stone')
        check_trade(26, 'Gigalith', 38, 'Adamant', 'Hard Stone')
        check_trade(27, 'Tangrowth', 48, 'Bold', 'Rocky Helmet')
        check_trade(30, 'Alakazam', 62, 'Timid', 'Life Orb')
        check_trade(31, 'Electrode', 65, 'Timid', 'Expert Belt')
        check_trade(32, 'Onix', 70, 'Impish', 'Metal Coat')
        check_trade(33, 'Machoke', 70, 'Adamant', 'Flame Orb')
        check_trade(34, 'Dodrio', 70, 'Jolly', 'Choice Band')

        # Spot-check scripted gift patches in a/0/5/6
        # Castelia Amanita HA Eevee (Postgame HoF return gift): Lv 64 + Soothe Bell
        self.assertEqual(struct.unpack_from('<H', n056.files[988], 894 + 8)[0], 64)
        self.assertEqual(lut.item_names[struct.unpack_from('<H', n056.files[988], 894 + 16)[0]], 'Soothe Bell')
        # Pokestar Pikachu: Lv 20
        self.assertEqual(struct.unpack_from('<H', n056.files[1136], 202 + 8)[0], 20)
        # Mt. Mortar Kiyo's Tyrogue: Lv 19 (1 level below Lv 20 Hitmon evolution)
        self.assertEqual(struct.unpack_from('<H', n056.files[1731], 360 + 8)[0], 19)
        # Dragon's Den Dratini: Lv 29 (1 level below Lv 30 Dragonair evolution)
        self.assertEqual(struct.unpack_from('<H', n056.files[1649], 1680 + 8)[0], 29)

        # Negative mutation: Law 12b Gift Evo Level gate rejects any gift at or above a level-up evolution threshold
        def mut_gift_breaks_evo(cfg):
            gp = next(x for x in cfg['gift_patches'] if x.get('scr_id') == 1731)
            gp['new_level'] = 20
        e_gevo = self._validate_with_override('trades_gifts.json', mut_gift_breaks_evo)
        self.assertTrue(any('[Law 12b Gift Evo Level]' in x and 'Tyrogue' in x for x in e_gevo), e_gevo)

        def mut_dratini_breaks_evo(cfg):
            gp = next(x for x in cfg['gift_patches'] if x.get('scr_id') == 1649)
            gp['new_level'] = 30
        e_devo = self._validate_with_override('trades_gifts.json', mut_dratini_breaks_evo)
        self.assertTrue(any('[Law 12b Gift Evo Level]' in x and 'Dratini' in x for x in e_devo), e_devo)

        # Guide script-scanner regression: scr_478 temp var 0x8024=1 (Genesect battle flag) must not bleed phantom Bulbasaur gift
        from tools.guide.build_full_guide import extract_scripted_encounters
        n016 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/1/6'))
        scr_evs = extract_scripted_encounters(rx_rom, lut, n016)
        self.assertFalse(
            any(e['kind'] == 'gift' and e['scr_id'] == 478 and e['rom_species'] == 1 for e in scr_evs),
            'Phantom Bulbasaur gift leaked from scr_478 temp var 0x8024!',
        )
        self.assertEqual(
            sorted((e['rom_species'], e['level']) for e in scr_evs if e['kind'] == 'gift' and e['scr_id'] == 478),
            [(1001, 66), (1002, 66)],
        )

    def test_33_hm_item_reachability_and_split_gate(self):
        """Verify Law 12c: compiled-ROM HM & zone-split item reachability + solo-overworld stone gate."""
        from tools.unwritten.base_lib import ZoneHMAnalyzer, ENTRALINK_FUNFEST_ZIDS

        rx_rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        ana = ZoneHMAnalyzer(rx_rom)
        locs = ana.locate_script_items()

        # 1. Compiled Route 19 reachability: only scr=7323 is walkable on Split 0; 7001/7002/8192 need Surf (Split 5)
        self.assertEqual(ana.required_hm(*locs[7323]), ('NONE', 0))
        for surf_scr in (7001, 7002, 8192):
            hm, sp = ana.required_hm(*locs[surf_scr])
            self.assertEqual((hm, sp), ('Surf', 5), f'Route 19 scr={surf_scr} expected Surf (S5), got {(hm, sp)}')

        # 2. Moved early scarce items are truly walkable on foot & outside Entralink Funfest zones
        for walk_scr in (8211, 8085, 7033, 8002, 8184, 8147, 8005, 8006, 8204, 8170):
            zid, gx, gz = locs[walk_scr]
            self.assertNotIn(zid, ENTRALINK_FUNFEST_ZIDS, f'scr={walk_scr} still in Entralink z{zid}')
            self.assertEqual(ana.required_hm(zid, gx, gz), ('NONE', 0), f'scr={walk_scr} not walkable on foot')

        # 3. Negative mutations: Law 12c actively rejects HM-gated early splits, premature zone splits, & Entralink stones
        def mut_strength_early(cfg):
            it = next(x for x in cfg['items'] if x.get('script_id') == 7020)
            it['split'] = 1
        e_str = self._validate_with_override('economy_items.json', mut_strength_early)
        self.assertTrue(any('[Law 12c HM Gate]' in x and '7020' in x and 'Strength' in x for x in e_str), e_str)

        def mut_surf_early(cfg):
            it = next(x for x in cfg['items'] if x.get('script_id') == 7035)
            it['split'] = 2
        e_surf = self._validate_with_override('economy_items.json', mut_surf_early)
        self.assertTrue(any('[Law 12c HM Gate]' in x and '7035' in x and 'Surf' in x for x in e_surf), e_surf)

        def mut_r19_surf_s0(cfg):
            cfg['items'].append({
                'kind': 'overworld_ball', 'script_file': 1240, 'script_id': 7001, 'entry_idx': 1,
                'zone': 'Route 19', 'split': 0, 'expected_old': 'Super Potion',
                'new_item': 'Expert Belt', 'new_qty': 1,
            })
        e_r19 = self._validate_with_override('economy_items.json', mut_r19_surf_s0)
        self.assertTrue(any('[Law 12c HM Gate]' in x and '7001' in x and 'Surf' in x for x in e_r19), e_r19)

        def mut_zone_split(cfg):
            it = next(x for x in cfg['items'] if x.get('script_id') == 8012)
            it['split'] = 4
        e_zn = self._validate_with_override('economy_items.json', mut_zone_split)
        self.assertTrue(any('[Law 12c Zone Split]' in x and '8012' in x for x in e_zn), e_zn)

        def mut_entralink_stone(cfg):
            it = next(x for x in cfg['items'] if x.get('script_id') == 8013)
            it['new_item'] = 'Fire Stone'
        e_ent = self._validate_with_override('economy_items.json', mut_entralink_stone)
        self.assertTrue(any('[Law 12c Entralink]' in x and '8013' in x for x in e_ent), e_ent)

    def test_33a_curated_pinnacle_boss_shiny_aces(self):
        self.assertTrue(UNWRITTEN_BASE_ROM.exists(), 'Build build/nds/unwritten_base.nds first')
        from tools.unwritten.base_lib import read_boss_override_table
        rx_rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        n092 = ndspy.narc.NARC(rx_rom.files[rx_rom.filenames.idOf('a/0/9/2')])
        boss_tbl = read_boss_override_table(bytes(rx_rom.arm9))
        expected_shiny = {
            536: {5},   # Champion Iris (Rematch Normal) -> Shiny Haxorus Ace
            781: {5},   # Champion Iris (Rematch Challenge) -> Shiny Haxorus Ace
            834: {5},   # Red (Mt. Silver Final Boss) -> Shiny Charizard
            456: {0},   # Cynthia (Undella) -> Shiny Spiritomb
            1261: {0},  # Cynthia (Johto Rematch) -> Shiny Spiritomb
            202: {2},   # Benga (Black Tower / Treehollow Apex) -> Shiny Haxorus
            1254: {5},  # Hilda (Lv 95 Superboss) -> Shiny Emboar
            1255: {0},  # Hilbert (Lv 95 Superboss) -> Shiny Genesect
        }
        seen_tids = set()
        for idx, (tid, _cnt) in enumerate(boss_tbl):
            raw = bytes(n092.files[1272 + idx])
            got = {k for k in range(len(raw) // 16) if raw[k * 16] & 0x08}
            want = expected_shiny.get(tid, set())
            self.assertEqual(got, want, f'AL[4] TID {tid} shiny slots mismatch: got {got}, expected {want}')
            if want:
                seen_tids.add(tid)
        self.assertEqual(seen_tids, set(expected_shiny.keys()))

    def test_33b_law_6d_mega_stone_pre_obtainability(self):
        # Negative mutation: removing Electrike from Split <=3 must fail Law 8b for Manectite!
        def mut_drop_electrike(cfg):
            for loc in cfg['locations']:
                if loc.get('split') is not None and int(loc['split']) <= 3:
                    for md in [loc.get('methods') or {}] + list((loc.get('season_methods') or {}).values()):
                        for slots in md.values():
                            for sl in slots:
                                if sl.get('species') in ('Electrike', 'Manectric'):
                                    sl['species'] = 'Blitzle'
        errs = self._validate_with_override('encounters.json', mut_drop_electrike)
        self.assertTrue(any('[Law 8b Mega Stone Pre-Obtainability]' in e and 'Manectite' in e for e in errs), errs)

    def test_33c_law_2_expanded_important_trainers_coverage(self):
        # Negative mutations: dropping any Rival, Cameo, Villain Admin, individual Johto Gym, Superboss,
        # or emptying a milestone's tactical gimmick MUST fail Law 13 validation!
        for target_nm in (
            'Rival Hugh #4 (Undella Town)',
            'Nessa (Humilau Boardwalk Cameo)',
            'Sage Zinzolin (Opelucid Siege)',
            'Jasmine (Olivine Gym)',
            'Sinnoh Champion Cynthia (Undella Villa)',
            'Unova Legend Hilbert (Mt. Silver Summit)',
        ):
            errs = self._validate_with_override(
                'curriculum.json',
                lambda c, _n=target_nm: c.__setitem__('milestones', [m for m in c['milestones'] if m['name'] != _n]),
            )
            self.assertTrue(any('[Law 13 Curriculum]' in e and target_nm in e for e in errs), f'Missing {target_nm} not caught: {errs}')

        def mut_empty_gimmick(cfg):
            cfg['milestones'][0]['gimmick'] = ''
        errs_g = self._validate_with_override('curriculum.json', mut_empty_gimmick)
        self.assertTrue(any('[Law 13 Strategy]' in e for e in errs_g), errs_g)

    def test_33d_law12_three_tier_difficulty_iv_ev_nature_doctrine(self):
        # Verify compiled TR3D table in Vol. II ROM enforces Law 3 across Easy < Normal < Challenge:
        #   - Easy ('Classic Rules') uses light organic IVs/EVs (<=20 IV, <=240 EV, Neutral except Pinnacle Aces)
        #     strictly below Normal on every trainer and slot
        #   - Bianca (4, 706..708) stays modest/incompetent in Easy & Normal
        #   - Dawn (867, Lv 21) stays low-IV / low-EV in Easy < Normal < Challenge
        #   - Red (834, Lv 95) has 0 perfect in Easy (Ace gets 15-20 IV / 240 EV + signature Nature),
        #     AT MOST 1 perfect mon (Ace only!) in Normal, and 6 in Challenge
        self.assertTrue(UNWRITTEN_BASE_ROM.exists(), 'Build build/nds/unwritten_base.nds first')
        rx_rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        n092 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/9/2'))
        self.assertEqual(len(n092.files), rl.TR3D_FILE_IDX + 1)
        tr3d = rl.parse_tr3d_table(bytes(n092.files[rl.TR3D_FILE_IDX]))
        self.assertEqual(len(tr3d), 1272)

        # 1. Red (tr_834): 0-EV Story Mode in Easy (gentle IVs 1..12, Neutral Nature, 0 EVs),
        #    EXACTLY 1 perfect (last-slot Ace) in Normal, 6 in Challenge
        e_red, n_red, c_red = tr3d[834]
        for k in range(6):
            self.assertGreater(sum(e_red[k]['ivs']), 0, f'Easy Red slot {k} must have gentle IVs (>0)')
            self.assertEqual(sum(e_red[k]['evs']), 0, f'Easy Red slot {k} must have 0 EVs in Story Mode')
            self.assertLessEqual(max(e_red[k]['ivs']), 12)
            self.assertEqual(e_red[k]['nature'], 0, f'Easy Red slot {k} must stay Neutral Nature')
            self.assertLess(sum(e_red[k]['ivs']), sum(n_red[k]['ivs']))
            self.assertLess(sum(e_red[k]['evs']), sum(n_red[k]['evs']))
            self.assertEqual(sum(c_red[k]['evs']), 508)
            self.assertEqual(min(c_red[k]['ivs']), 31)
        for k in range(5):
            self.assertLess(sum(n_red[k]['evs']), 500, f'Red non-ace slot {k} must not have perfect EVs in Normal')
            self.assertLess(min(n_red[k]['ivs']), 31, f'Red non-ace slot {k} must not have all-31 IVs in Normal')
        self.assertEqual(sum(n_red[5]['evs']), 508)
        self.assertEqual(min(n_red[5]['ivs']), 31)

        # 2. Dawn (tr_867, Lv 21) & Bianca (tr_706, Lv 68): strict Easy < Normal < Challenge + lore caps
        e_dn, n_dn, c_dn = tr3d[867]
        self.assertGreater(sum(e_dn[0]['ivs']), 0)
        self.assertLessEqual(max(e_dn[0]['ivs']), 9)
        self.assertEqual(e_dn[0]['nature'], 0)
        self.assertLess(sum(e_dn[0]['ivs']), sum(n_dn[0]['ivs']))
        self.assertLess(sum(e_dn[0]['evs']), sum(n_dn[0]['evs']))
        self.assertLessEqual(max(n_dn[0]['ivs']), 22)
        self.assertLessEqual(sum(n_dn[0]['evs']), 184)
        self.assertNotEqual(n_dn[0]['nature'] % 6, 0)
        self.assertGreater(sum(c_dn[0]['evs']), sum(n_dn[0]['evs']))

        e_bi, n_bi, c_bi = tr3d[706]
        self.assertGreater(sum(e_bi[0]['ivs']), 0)
        self.assertLessEqual(max(e_bi[0]['ivs']), 6)
        self.assertLessEqual(sum(e_bi[0]['evs']), 16)
        self.assertEqual(e_bi[0]['nature'], 0)
        self.assertLess(sum(e_bi[0]['ivs']), sum(n_bi[0]['ivs']))
        self.assertLess(sum(e_bi[0]['evs']), sum(n_bi[0]['evs']))
        self.assertLessEqual(max(n_bi[0]['ivs']), 12)
        self.assertLessEqual(sum(n_bi[0]['evs']), 40)
        self.assertEqual(n_bi[0]['nature'], 0)
        self.assertGreater(sum(c_bi[0]['evs']), sum(n_bi[0]['evs']))

        # 3. Verify ARM9 @ 0x020308C4 hooks TrainerData_MakeParty to Hook_TrainerParty_Difficulty (not 0x02215BDD)
        from tools.nds.build_patch import blz_decompress
        a9 = blz_decompress(bytes(rx_rom.arm9))
        ptr = struct.unpack_from('<I', a9, 0x020308C4 - 0x02004000)[0]
        self.assertNotEqual(ptr, 0x02215BDD, 'ARM9 0x020308C4 still points to legacy AL[4] hook!')
        from tools.nds.patch_features import PAYLOAD_ADDR
        self.assertGreaterEqual(ptr, PAYLOAD_ADDR)

    def test_34_law_8u_signature_move_exclusivity_timing_and_viability(self):
        """Verify Law 7a: signature move exclusivity (learnsets + trainers), owner timing, and >=90% accuracy floor."""
        # 1. Negative mutation: leaking a Tier-1 Sacred signature (Aeroblast) onto Pidgeot must fail Law 7a-i
        def mut_leak_sacred(cfg):
            cfg['learnsets'].append({
                'species': 'Pidgeot',
                'add_moves': [{'level': 35, 'move': 'Aeroblast'}],
            })
        errs_sac = self._validate_with_override('balance_learnsets.json', mut_leak_sacred)
        self.assertTrue(any('[Law 7a-i Exclusivity]' in e and 'Aeroblast' in e for e in errs_sac), errs_sac)

        # 2. Negative mutation: leaking a Tier-2 Canonical signature (Clanging Scales) onto Kingdra must fail Law 7a-i
        def mut_leak_canon(cfg):
            cfg['learnsets'].append({
                'species': 'Kingdra',
                'add_moves': [{'level': 45, 'move': 'Clanging Scales'}],
            })
        errs_can = self._validate_with_override('balance_learnsets.json', mut_leak_canon)
        self.assertTrue(any('[Law 7a-i Exclusivity]' in e and 'Clanging Scales' in e for e in errs_can), errs_can)

        # 3. Negative mutation: delaying Sirfetch'd Meteor Assault past Tier-2 cap (Lv 52 -> Lv 70) must fail Law 7a-ii
        def mut_late_sig(cfg):
            for entry in cfg['learnsets']:
                if entry.get('species') == "Sirfetch'd" and int(entry.get('form', 0)) == 0:
                    entry['add_moves'] = [
                        {'level': 70, 'move': m['move']} if m.get('move') == 'Meteor Assault' else m
                        for m in entry.get('add_moves', [])
                    ]
                    return
        errs_late = self._validate_with_override('balance_learnsets.json', mut_late_sig)
        self.assertTrue(any('[Law 7a-ii Timing]' in e and 'Meteor Assault' in e for e in errs_late), errs_late)

        # 4. Negative mutation: dropping damaging Tier-1 signature Bolt Strike below 90% acc must fail Law 7a-iii
        def mut_low_acc(cfg):
            for m in cfg['moves']:
                if m.get('move') == 'Bolt Strike':
                    m['accuracy'] = 85
                    return
            cfg['moves'].append({'move': 'Bolt Strike', 'accuracy': 85})
        errs_acc = self._validate_with_override('balance_moves.json', mut_low_acc)
        self.assertTrue(any('[Law 7a-iii Viability]' in e and 'Bolt Strike' in e for e in errs_acc), errs_acc)

        # 5. Negative mutation: putting a leaked signature (Aeroblast) on a non-owner trainer mon must fail Law 7a-i Trainer
        def mut_trainer_leak(cfg):
            cfg['trainers'][0]['pokemon'][0]['moves'] = ['Aeroblast', 'Tackle']
        errs_tr = self._validate_with_override('trainers_unova.json', mut_trainer_leak)
        self.assertTrue(any('[Law 7a-i Trainer]' in e and 'Aeroblast' in e for e in errs_tr), errs_tr)

    def test_35_law_8v_signature_ability_exclusivity(self):
        """Verify Law 7b: signature ability exclusivity across a/0/1/6 personal, a/0/6/5 Megas, and curated trainers."""
        # 1. Negative mutation: leaking a Tier-1 Sacred ability (Transistor) onto Jolteon must fail Law 7b-i
        def mut_sacred_ab(cfg):
            for s in cfg['species']:
                if s.get('species') == 'Jolteon' and int(s.get('form', 0)) == 0:
                    s['ability2'] = 'Transistor'
                    return
        errs_sac = self._validate_with_override('balance_species.json', mut_sacred_ab)
        self.assertTrue(any('[Law 7b-i Exclusivity]' in e and 'Transistor' in e for e in errs_sac), errs_sac)

        # 2. Negative mutation: leaking a Tier-2 Canonical ability (Thermal Exchange) onto Kyurem must fail Law 7b-i
        def mut_canon_ab(cfg):
            for s in cfg['species']:
                if s.get('species') == 'Kyurem' and int(s.get('form', 0)) == 0:
                    s['ability1'] = 'Thermal Exchange'
                    return
        errs_can = self._validate_with_override('balance_species.json', mut_canon_ab)
        self.assertTrue(any('[Law 7b-i Exclusivity]' in e and 'Thermal Exchange' in e for e in errs_can), errs_can)

        # 3. Negative mutation: leaking a Tier-1 Sacred ability via Mega table (Fairy Aura on Audino f=1) must fail Law 7b-ii
        def mut_mega_ab(cfg):
            for m in cfg['mega_overrides']:
                if m.get('species') == 'Audino' and int(m.get('form', 0)) == 1:
                    m['ability'] = 'Fairy Aura'
                    return
        errs_mega = self._validate_with_override('balance_species.json', mut_mega_ab)
        self.assertTrue(any('[Law 7b-ii Mega]' in e and 'Fairy Aura' in e for e in errs_mega), errs_mega)

        # 4. Negative mutation: putting a leaked signature ability (Bad Dreams) on a non-owner trainer mon must fail Law 7b-iii
        def mut_tr_ab(cfg):
            cfg['trainers'][0]['pokemon'][0]['ability'] = 'Bad Dreams'
        errs_tr = self._validate_with_override('trainers_unova.json', mut_tr_ab)
        self.assertTrue(any('[Law 7b-iii Trainer]' in e and 'Bad Dreams' in e for e in errs_tr), errs_tr)

    def test_36_law_8w_zero_dead_ability_pair(self):
        """Verify Law 6a: no non-gimmick FE species <540 BST carries >=2 filler/RNG-banned abilities."""
        def mut_dead_pair(cfg):
            for s in cfg['species']:
                if s.get('species') == 'Pyroar' and int(s.get('form', 0)) == 0:
                    s['ability2'] = 'Keen Eye'
                    s['ability_hidden'] = 'Unnerve'
                    return
        errs = self._validate_with_override('balance_species.json', mut_dead_pair)
        self.assertTrue(any('[Law 6a Dead-Ability Pair]' in e and 'Pyroar' in e for e in errs), errs)

    def test_37_law_8x_universal_kit_viability_floor(self):
        """Verify Law 6b: zero broken kits (STAB>=75BP, >=3 cov types, >=12 moves, eff BST>=470, no <600BST negative lock)."""
        # 1. Stripping Wobbuffet's expanded learnset & TMs must fail Law 6b-i, 8x-ii, and 8x-v!
        def mut_strip_wobbuffet(cfg):
            cfg['learnsets'] = [e for e in cfg['learnsets'] if e.get('species') != 'Wobbuffet']
            cfg['tm_additions'] = [e for e in cfg.get('tm_additions', []) if e.get('species') != 'Wobbuffet']
            cfg['ext_tm_additions'] = [e for e in cfg.get('ext_tm_additions', []) if e.get('species') != 'Wobbuffet']
        errs_w = self._validate_with_override('balance_learnsets.json', mut_strip_wobbuffet)
        self.assertTrue(any('[Law 6b-i STAB]' in e and 'Wobbuffet' in e for e in errs_w), errs_w)
        self.assertTrue(any('[Law 6b-ii Coverage]' in e and 'Wobbuffet' in e for e in errs_w), errs_w)
        self.assertTrue(any('[Law 6b-v Movepool]' in e and 'Wobbuffet' in e for e in errs_w), errs_w)

        # 2. Locking Archeops solely to Defeatist must fail Law 6b-iii!
        def mut_defeatist(cfg):
            for s in cfg['species']:
                if s.get('species') == 'Archeops' and int(s.get('form', 0)) == 0:
                    s['ability1'] = 'Defeatist'
                    s['ability2'] = 'Defeatist'
                    s['ability_hidden'] = 'Defeatist'
                    return
        errs_a = self._validate_with_override('balance_species.json', mut_defeatist)
        self.assertTrue(any('[Law 6b-iii Ability]' in e and 'Archeops' in e for e in errs_a), errs_a)

        # 3. Dropping Delibird below 435 effective BST must fail Law 6b-iv!
        def mut_weak_delibird(cfg):
            for s in cfg['species']:
                if s.get('species') == 'Delibird' and int(s.get('form', 0)) == 0:
                    s['hp'] = 45
                    s['atk'] = 55
                    s['spa'] = 65
                    return
        errs_d = self._validate_with_override('balance_species.json', mut_weak_delibird)
        self.assertTrue(any('[Law 6b-iv Stat Floor]' in e and 'Delibird' in e for e in errs_d), errs_d)

    def test_38a_law_8z_levelup_move_purpose(self):
        """Verify Law 6c: compiled level-up moves need a remaining job, with availability and conditional secondaries respected."""
        # 1. Early Bubble on Squirtle / Water Pulse on Oshawott stay legal; a later Water Gun does not.
        errs_ok_early, _ = vr.validate_all(self.rom)
        self.assertFalse(any('[Law 6c Level-Up Purpose]' in e and 'Oshawott' in e for e in errs_ok_early), errs_ok_early)

        def mut_oshawott_late_water_gun(cfg):
            entry = next((e for e in cfg['learnsets'] if e.get('species') == 'Oshawott' and int(e.get('form', 0)) == 0), None)
            if entry is None:
                entry = {'species': 'Oshawott', 'add_moves': []}
                cfg['learnsets'].append(entry)
            entry.setdefault('add_moves', []).append({'level': 20, 'move': 'Water Gun', 'replace_level': True})
        errs_o = self._validate_with_override('balance_learnsets.json', mut_oshawott_late_water_gun)
        self.assertTrue(any('[Law 6c Level-Up Purpose]' in e and 'Oshawott' in e and 'Water Gun' in e for e in errs_o), errs_o)

        # 2. Tepig must not learn Temper Flare beside Flame Wheel: the fail-double is a TM/tutor option.
        errs_ok, _ = vr.validate_all(self.rom)
        self.assertFalse(any('[Law 6c Level-Up Purpose]' in e and 'Tepig' in e for e in errs_ok), errs_ok)

        def mut_tepig_temper_flare(cfg):
            entry = next((e for e in cfg['learnsets'] if e.get('species') == 'Tepig' and int(e.get('form', 0)) == 0), None)
            if entry is None:
                entry = {'species': 'Tepig', 'add_moves': []}
                cfg['learnsets'].append(entry)
            entry.setdefault('add_moves', []).append({'level': 13, 'move': 'Temper Flare'})
        errs_tf = self._validate_with_override('balance_learnsets.json', mut_tepig_temper_flare)
        self.assertTrue(any('[Law 6c Level-Up Purpose]' in e and 'Tepig' in e and 'Temper Flare' in e for e in errs_tf), errs_tf)

        # 3. A later plain Scratch after Headbutt is already available must fail. Tepig still has room under the 25-move cap.
        def mut_tepig_late_scratch(cfg):
            entry = next((e for e in cfg['learnsets'] if e.get('species') == 'Tepig' and int(e.get('form', 0)) == 0), None)
            if entry is None:
                entry = {'species': 'Tepig', 'add_moves': []}
                cfg['learnsets'].append(entry)
            entry.setdefault('add_moves', []).append({'level': 20, 'move': 'Scratch'})
        errs_t = self._validate_with_override('balance_learnsets.json', mut_tepig_late_scratch)
        self.assertTrue(any('[Law 6c Level-Up Purpose]' in e and 'Tepig' in e and 'Scratch' in e for e in errs_t), errs_t)

        # 4. Similar-move secondaries and their trigger conditions.
        n021 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/2/1')])
        for spec in _ORIG_LOAD_JSON('balance_moves.json', {'moves': []}).get('moves', []):
            mid = self.lut.move_id(spec['move'])
            n021.files[mid] = rl.write_move(bytes(n021.files[mid]), spec, self.lut)

        def desc(name):
            mid = self.lut.move_id(name)
            return rl.describe_levelup_move(bytes(n021.files[mid]), mid, self.lut.move_names[mid])

        self.assertTrue(rl.move_b_dominates_a(desc('Tackle'), desc('Quick Attack')))
        self.assertFalse(rl.move_b_dominates_a(desc('Quick Attack'), desc('Tackle')))
        self.assertFalse(rl.move_b_dominates_a(desc('Tackle'), desc('Fake Out')))
        self.assertFalse(rl.move_b_dominates_a(desc('Tackle'), desc('Sucker Punch')))
        self.assertFalse(rl.move_b_dominates_a(desc('Flame Wheel'), desc('Temper Flare')))
        self.assertFalse(rl.move_b_dominates_a(desc('Temper Flare'), desc('Flame Wheel')))
        self.assertEqual(desc('Flame Charge')['features'] & {('stat', 5, 1, 100, 'self')}, {('stat', 5, 1, 100, 'self')})
        self.assertEqual(desc('Power-Up Punch')['features'] & {('stat', 1, 1, 100, 'self')}, {('stat', 1, 1, 100, 'self')})
        scale = desc('Scale Shot')
        self.assertIn((2, -1, 100), scale['self_drop_stats'])
        self.assertIn('self_drop', scale['drawbacks'])
        self.assertIn(('stat', 5, 1, 100, 'self'), scale['features'])
        # Numeric tier dominance & drawback separation:
        self.assertTrue(rl.move_b_dominates_a(desc('Quick Attack'), {**desc('ExtremeSpeed'), 'pp': 15}))
        self.assertTrue(rl.move_b_dominates_a(desc('Double-Edge'), desc('Head Charge')))
        self.assertTrue(rl.move_b_dominates_a(desc('Take Down'), desc('Crush Claw')))
        # 5-PP nukes do not erase >=10-PP workhorses:
        self.assertFalse(rl.move_b_dominates_a(desc('Quick Attack'), desc('ExtremeSpeed')))
        self.assertFalse(rl.move_b_dominates_a(desc('Psychic'), desc('Luster Purge')))
        self.assertFalse(rl.move_b_dominates_a(desc('Wild Charge'), desc('Fusion Bolt')))
        self.assertFalse(rl.move_b_dominates_a(desc('Low Sweep'), desc('Hammer Arm')))
        self.assertFalse(rl.move_b_dominates_a(desc('Hammer Arm'), desc('Low Sweep')))
        self.assertFalse(rl.move_b_dominates_a(desc('Wing Attack'), desc('Pluck')))
        self.assertFalse(rl.move_b_dominates_a(desc('Peck'), desc('Pluck')))
        self.assertFalse(rl.move_b_dominates_a(desc('Tackle'), desc('Rapid Spin')))
        self.assertTrue(rl.move_b_dominates_a(desc('Water Gun'), desc('Water Pulse')))
        self.assertTrue(rl.move_b_dominates_a(desc('Tackle'), desc('Headbutt')))
        self.assertFalse(rl.move_b_dominates_a(desc('Feint'), desc('Extreme Speed')))
        self.assertFalse(rl.move_b_dominates_a(desc('High Horsepower'), desc('Headlong Rush')))

        # 5. Early learn levels matter more: Emboar must keep Ember until a Fire replacement is learned.
        n016 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/1/6')])
        n018 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/1/8')])
        ls_cfg = _ORIG_LOAD_JSON('balance_learnsets.json', {'learnsets': []})
        sp_cfg = json.loads((DATA_DIR / 'balance_species.json').read_text(encoding='utf-8'))
        for spec in sp_cfg.get('species', []):
            personal_index = rl.personal_index_for(n016, self.lut.rom_species(spec['species']), int(spec.get('form', 0)))
            n016.files[personal_index] = rl.write_personal(bytes(n016.files[personal_index]), spec, self.lut)
        for species, need_move, need_lv in (
            ('Tepig', 'Tackle', 1), ('Tepig', 'Flame Wheel', 12), ('Emboar', 'Ember', 1), ('Emboar', 'Tackle', 1),
            ('Blitzle', 'Temper Flare', 1),
            ('Geodude', 'Tackle', 1), ('Piplup', 'Peck', 15), ('Rowlet', 'Peck', 9),
            ('Squirtle', 'Bubble', 7), ('Oshawott', 'Water Pulse', 7), ('Eevee', 'Tackle', 1),
        ):
            entry = next(e for e in ls_cfg['learnsets'] if e.get('species') == species and int(e.get('form', 0)) == 0)
            lidx = rl.personal_index_for(n016, self.lut.rom_species(species), 0)
            pr = n016.files[lidx]
            patched, _ = rl.patch_learnset_detailed(
                bytes(n018.files[lidx]), entry.get('add_moves', []), self.lut,
                n021=n021, mon_types=(pr[6], pr[7]), remove_moves=entry.get('remove_moves'),
            )
            learned = {(lv, self.lut.move_names[mid]) for lv, mid in rl.parse_levelup_learnset(patched)}
            self.assertIn((need_lv, need_move), learned, f'{species} lost early {need_move} at Lv {need_lv}: {sorted(learned)}')

        tepig_entry = next(e for e in ls_cfg['learnsets'] if e.get('species') == 'Tepig' and int(e.get('form', 0)) == 0)
        tepig_idx = rl.personal_index_for(n016, self.lut.rom_species('Tepig'), 0)
        tepig_pr = n016.files[tepig_idx]
        tepig_kit = rl.law8z_kit_from_personal(rl.read_personal(bytes(tepig_pr)), self.lut)
        tepig_patched, _ = rl.patch_learnset_detailed(
            bytes(n018.files[tepig_idx]), tepig_entry.get('add_moves', []), self.lut,
            n021=n021, mon_types=(tepig_pr[6], tepig_pr[7]), remove_moves=tepig_entry.get('remove_moves'),
            mon_kit=tepig_kit,
        )
        tepig_moves = {self.lut.move_names[mid] for _lv, mid in rl.parse_levelup_learnset(tepig_patched)}
        self.assertNotIn('Temper Flare', tepig_moves)
        self.assertIn('Flame Wheel', tepig_moves)
        self.assertIn('Defense Curl', tepig_moves)
        self.assertIn('Rollout', tepig_moves)
        blitzle_idx = rl.personal_index_for(n016, self.lut.rom_species('Blitzle'), 0)
        blitzle_pr = n016.files[blitzle_idx]
        blitzle_kit = rl.law8z_kit_from_personal(rl.read_personal(bytes(blitzle_pr)), self.lut)
        blitzle_entry = next(e for e in ls_cfg['learnsets'] if e.get('species') == 'Blitzle' and int(e.get('form', 0)) == 0)
        blitzle_patched, _ = rl.patch_learnset_detailed(
            bytes(n018.files[blitzle_idx]), blitzle_entry.get('add_moves', []), self.lut,
            n021=n021, mon_types=(blitzle_pr[6], blitzle_pr[7]), remove_moves=blitzle_entry.get('remove_moves'),
            mon_kit=blitzle_kit,
        )
        blitzle_hits = rl.find_redundant_levelup_moves(blitzle_patched, n021, self.lut, kit=blitzle_kit)
        self.assertFalse(any(h['move'] in {'Charge', 'Temper Flare'} for h in blitzle_hits), blitzle_hits)
        tech_tackle = rl.apply_law8z_kit(desc('Tackle'), {'types': (0, 0), 'abilities': {'technician'}, 'learnset_keys': {'tackle', 'headbutt'}})
        plain_headbutt = rl.apply_law8z_kit(desc('Headbutt'), {'types': (0, 0), 'abilities': {'technician'}, 'learnset_keys': {'tackle', 'headbutt'}})
        self.assertFalse(rl.move_b_dominates_a(tech_tackle, plain_headbutt))

        # 6. Bite-flagged Aqua Fang keeps a Strong Jaw job beside Aqua Tail,
        #    while non-Strong-Jaw Basculin does not keep Aqua Fang beside Aqua Tail.
        aqua_fang = desc('Aqua Fang')
        self.assertTrue(aqua_fang['bite'])
        jaw_kit = {'types': (10, 16), 'abilities': {'strongjaw'}, 'learnset_keys': {'aquafang', 'aquatail'}}
        self.assertFalse(rl.move_b_dominates_a(
            rl.apply_law8z_kit(aqua_fang, jaw_kit),
            rl.apply_law8z_kit(desc('Aqua Tail'), jaw_kit),
        ))
        adapt_kit = {'types': (10, 10), 'abilities': {'adaptability'}, 'learnset_keys': {'aquafang', 'aquatail'}}
        self.assertTrue(rl.move_b_dominates_a(
            rl.apply_law8z_kit(aqua_fang, adapt_kit),
            rl.apply_law8z_kit(desc('Aqua Tail'), adapt_kit),
        ))
        n065 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/6/5')])
        mega_ovrs = json.loads((DATA_DIR / 'balance_species.json').read_text(encoding='utf-8')).get('mega_overrides', [])
        n016_base = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/1/6')])
        battle_ctx = rl.law8z_mega_battle_context(n016, n065, self.lut, mega_ovrs, n016_base=n016_base)
        for species, form, need_move, need_lv in (
            ('Feraligatr', 0, 'Aqua Fang', 45),
            ('Feraligatr', 0, 'Flail', 24),
            ('Sharpedo', 0, 'Aqua Fang', 75),
            ('Huntail', 0, 'Aqua Fang', 50),
            ('Drednaw', 0, 'Aqua Fang', 72),
            ('Bruxish', 0, 'Aqua Fang', 48),
        ):
            entry = next((e for e in ls_cfg['learnsets'] if e.get('species') == species and int(e.get('form', 0)) == form), {'add_moves': []})
            lidx = rl.personal_index_for(n016, self.lut.rom_species(species), form)
            pr = n016.files[lidx]
            kit = rl.law8z_kit_for_learnset(n016, self.lut, lidx, n065=n065, mega_overrides=mega_ovrs, battle_ctx=battle_ctx)
            patched, _ = rl.patch_learnset_detailed(
                bytes(n018.files[lidx]), entry.get('add_moves', []), self.lut,
                n021=n021, mon_types=(pr[6], pr[7]), remove_moves=entry.get('remove_moves'),
                mon_kit=kit,
            )
            learned = {(lv, self.lut.move_names[mid]) for lv, mid in rl.parse_levelup_learnset(patched)}
            self.assertIn((need_lv, need_move), learned, f'{species} f{form} lost {need_move} at Lv {need_lv}: {sorted(learned)}')
            hits = rl.find_redundant_levelup_moves(patched, n021, self.lut, kit=kit)
            self.assertFalse(any(h['move'] == need_move for h in hits), hits)

        # 7. Mega Evolution battle forms count: Dragonize converts Body Slam, and Mega Drednaw keeps Strong Jaw.
        body_slam = desc('Body Slam')
        dragonize_slam = rl.apply_law8z_kit(body_slam, {'types': (10, 15), 'abilities': {'dragonize'}, 'learnset_keys': {'bodyslam'}})
        self.assertEqual(dragonize_slam['eff_type'], 15)
        dred_idx = rl.personal_index_for(n016, self.lut.rom_species('Drednaw'), 0)
        dred_kit = rl.law8z_kit_for_learnset(n016, self.lut, dred_idx, n065=n065, mega_overrides=mega_ovrs, battle_ctx=battle_ctx)
        self.assertIn('strongjaw', dred_kit['abilities'])
        self.assertTrue(any('strongjaw' in (alt.get('abilities') or set()) for alt in dred_kit.get('alt_kits') or []))
        fer_mega_idx = rl.personal_index_for(n016, self.lut.rom_species('Feraligatr'), 1)
        fer_mega_kit = rl.law8z_kit_for_learnset(n016, self.lut, fer_mega_idx, n065=n065, mega_overrides=mega_ovrs, battle_ctx=battle_ctx)
        self.assertIn('dragonize', fer_mega_kit['abilities'])
        self.assertTrue(any('strongjaw' in (alt.get('abilities') or set()) for alt in fer_mega_kit.get('alt_kits') or []))
        stun_kit = {'types': (12, 3), 'abilities': {'stunshock'}, 'learnset_keys': {'overdrive', 'discharge'}}
        fist_kit = {'types': (12, 12), 'abilities': {'thunderfist'}, 'learnset_keys': {'thunderpunch', 'spark'}}
        sol_kit = {'types': (11, 17), 'abilities': {'megasol'}, 'learnset_keys': {'solarbeam', 'gigadrain'}}
        grow_kit = {'types': (11, 3), 'abilities': {'overgrow'}, 'learnset_keys': {'vinewhip', 'razorleaf'}}
        reach_kit = {'types': (11, 7), 'abilities': {'longreach'}, 'learnset_keys': {'tackle', 'leafblade'}}
        pierce_kit = {'types': (4, 8), 'abilities': {'piercingdrill'}, 'learnset_keys': {'ironhead', 'metalclaw'}}
        self.assertIn(('ability', 'stunshock_sound'), rl.apply_law8z_kit(desc('Overdrive'), stun_kit)['features'])
        self.assertIn(('ability', 'stunshock_contact'), rl.apply_law8z_kit(desc('Tackle'), stun_kit)['features'])
        self.assertIn(('ability', 'thunderfist'), rl.apply_law8z_kit(desc('ThunderPunch'), fist_kit)['features'])
        solar = rl.apply_law8z_kit(desc('SolarBeam'), sol_kit)
        self.assertIn(('ability', 'megasol'), solar['features'])
        self.assertIn(('weather', 'sun'), solar['features'])
        self.assertIn(('ability', 'overgrow'), rl.apply_law8z_kit(desc('Vine Whip'), grow_kit)['features'])
        reach_tackle = rl.apply_law8z_kit(desc('Tackle'), reach_kit)
        self.assertIn(('ability', 'longreach'), reach_tackle['features'])
        self.assertNotIn('contact', reach_tackle['drawbacks'])
        self.assertIn(('ability', 'piercingdrill'), rl.apply_law8z_kit(desc('Iron Head'), pierce_kit)['features'])
        tox_mega_idx = rl.personal_index_for(n016, self.lut.rom_species('Toxtricity'), 2)
        tox_mega_kit = rl.law8z_kit_for_learnset(n016, self.lut, tox_mega_idx, n065=n065, mega_overrides=mega_ovrs, battle_ctx=battle_ctx)
        self.assertIn('stunshock', tox_mega_kit['abilities'])
        self.assertTrue(any('punkrock' in (alt.get('abilities') or set()) for alt in tox_mega_kit.get('alt_kits') or []))
        zera_mega_idx = rl.personal_index_for(n016, self.lut.rom_species('Zeraora'), 1)
        zera_mega_kit = rl.law8z_kit_for_learnset(n016, self.lut, zera_mega_idx, n065=n065, mega_overrides=mega_ovrs, battle_ctx=battle_ctx)
        self.assertIn('thunderfist', zera_mega_kit['abilities'])
        self.assertTrue(any('ironfist' in (alt.get('abilities') or set()) for alt in zera_mega_kit.get('alt_kits') or []))
        meg_mega_idx = rl.personal_index_for(n016, self.lut.rom_species('Meganium'), 1)
        meg_mega_kit = rl.law8z_kit_for_learnset(n016, self.lut, meg_mega_idx, n065=n065, mega_overrides=mega_ovrs, battle_ctx=battle_ctx)
        self.assertIn('megasol', meg_mega_kit['abilities'])
        used_abilities = set()
        for personal_index in range(len(n016.files)):
            if len(n016.files[personal_index]) < 27:
                continue
            kit = rl.law8z_kit_for_learnset(n016, self.lut, personal_index, n065=n065, mega_overrides=mega_ovrs, battle_ctx=battle_ctx)
            if not kit:
                continue
            used_abilities |= set(kit.get('abilities') or ())
            for alt in kit.get('alt_kits') or []:
                used_abilities |= set(alt.get('abilities') or ())
        unclassified = sorted(ab for ab in used_abilities if rl.law8z_ability_account_kind(ab) is None)
        self.assertEqual(unclassified, [], unclassified)
        cast_idx = rl.personal_index_for(n016, self.lut.rom_species('Castform'), 0)
        cast_kit = rl.law8z_kit_for_learnset(n016, self.lut, cast_idx, n065=n065, mega_overrides=mega_ovrs, battle_ctx=battle_ctx)
        self.assertTrue(any(alt.get('types') == (9, 9) for alt in cast_kit.get('alt_kits') or []))
        ember = rl.apply_law8z_kit(desc('Ember'), cast_kit)
        self.assertIn(('stab',), ember['features'])
        ice_idx = rl.personal_index_for(n016, self.lut.rom_species('Calyrex'), 1)
        ice_kit = rl.law8z_kit_for_learnset(n016, self.lut, ice_idx, n065=n065, mega_overrides=mega_ovrs, battle_ctx=battle_ctx)
        self.assertIn(266, ice_kit.get('ability_ids') or set())
        self.assertIn(('ability', 'chillingneigh'), rl.apply_law8z_kit(desc('Icicle Crash'), ice_kit)['features'])
        self.assertEqual(rl.law8z_ability_account_kind('klutz'), 'nonmove')
        self.assertEqual(rl.law8z_ability_account_kind('harvest'), 'move')
        self.assertEqual(rl.law8z_ability_account_kind('soulheart'), 'move')
        self.assertEqual(rl.law8z_ability_account_kind('endlessnightmare'), 'move')
        # Per-ability-slot expansion prevents impossible multi-ability hybrids (e.g. Primarina).
        prim_idx = rl.personal_index_for(n016, self.lut.rom_species('Primarina'), 0)
        prim_kit = rl.law8z_kit_for_learnset(n016, self.lut, prim_idx, n065=n065, mega_overrides=mega_ovrs, battle_ctx=battle_ctx)
        prim_scens = rl.law8z_scenario_kits(prim_kit)
        self.assertGreaterEqual(len(prim_scens), 3)
        self.assertTrue(all(len(sc['abilities']) == 1 for sc in prim_scens))
        hv_types = {rl.apply_law8z_kit(desc('Hyper Voice'), sc)['eff_type'] for sc in prim_scens}
        self.assertTrue({10, 17} <= hv_types, hv_types)
        # Accurate ability rules vs nds/overlays/unwritten_abilities.c:
        sf_kit = {'types': (11, 11), 'abilities': {'sheerforce'}, 'learnset_keys': {'gigadrain', 'closecombat', 'crunch'}}
        self.assertNotIn(('ability', 'sheerforce'), rl.apply_law8z_kit(desc('Giga Drain'), sf_kit)['features'])
        self.assertNotIn(('ability', 'sheerforce'), rl.apply_law8z_kit(desc('Close Combat'), sf_kit)['features'])
        self.assertIn(('ability', 'sheerforce'), rl.apply_law8z_kit(desc('Crunch'), sf_kit)['features'])
        hm_kit = {'types': (8, 8), 'abilities': {'heavymetal'}, 'learnset_keys': {'heavyslam', 'grassknot'}}
        self.assertIn(('ability', 'heavymetal'), rl.apply_law8z_kit(desc('Heavy Slam'), hm_kit)['features'])
        self.assertNotIn(('ability', 'heavymetal'), rl.apply_law8z_kit(desc('Grass Knot'), hm_kit)['features'])
        se_kit = {'types': (8, 17), 'abilities': {'soulengine'}, 'learnset_keys': {'fleurcannon'}}
        se_fc = rl.apply_law8z_kit(desc('Fleur Cannon'), se_kit)
        self.assertNotIn('self_drop', se_fc['drawbacks'])
        self.assertIn(('ability', 'soulengine_nodrop'), se_fc['features'])
        hv_kit = {'types': (11, 11), 'abilities': {'harvest'}, 'learnset_keys': {'solarbeam', 'leafstorm'}}
        self.assertIn(('ability', 'harvest'), rl.apply_law8z_kit(desc('SolarBeam'), hv_kit)['features'])
        tr_kit = {'types': (0, 0), 'abilities': {'truant'}, 'learnset_keys': {'slackoff', 'bodyslam'}}
        self.assertIn(('ability', 'truant_free_turn'), rl.apply_law8z_kit(desc('Slack Off'), tr_kit)['features'])
        self.assertNotIn(('ability', 'truant_free_turn'), rl.apply_law8z_kit(desc('Body Slam'), tr_kit)['features'])
        sand_kit = {'types': (4, 4), 'abilities': {'sandforce'}, 'learnset_keys': {'earthquake'}}
        self.assertIn(('ability', 'sandforce'), rl.apply_law8z_kit(desc('Earthquake'), sand_kit)['features'])
        slash_idx = rl.personal_index_for(n016, self.lut.rom_species('Aegislash'), 0)
        slash_kit = rl.law8z_kit_for_learnset(n016, self.lut, slash_idx, n065=n065, mega_overrides=mega_ovrs, battle_ctx=battle_ctx)
        self.assertTrue(slash_kit.get('alt_kits'))
        self.assertIn('stancechange', slash_kit['abilities'])
        for species, form, need_move in (
            ('Feraligatr', 0, 'Scratch'),
            ('Feraligatr', 0, 'Aqua Fang'),
            ('Feraligatr', 0, 'Body Slam'),
            ('Feraligatr', 0, 'Bite'),
            ('Feraligatr', 0, 'Crunch'),
            ('Glalie', 0, 'Headbutt'),
            ('Pinsir', 0, 'Double Hit'),
            ('Electivire', 0, 'Power-Up Punch'),
            ('Electivire', 0, 'Fire Punch'),
            ('Samurott', 0, 'Scald'),
            ('Emboar', 0, 'Fire Punch'),
            ('Emboar', 0, 'Tackle'),
            ('Eelektross', 0, 'Poison Fang'),
            ('Eelektross', 0, 'Thunder Fang'),
            ('Sharpedo', 0, 'Aqua Fang'),
            ('Drednaw', 0, 'Aqua Fang'),
            ('Bruxish', 0, 'Aqua Fang'),
            ('Wartortle', 0, 'Water Pulse'),
            ('Blastoise', 0, 'Bite'),
        ):
            entry = next((e for e in ls_cfg['learnsets'] if e.get('species') == species and int(e.get('form', 0)) == form), {'add_moves': []})
            lidx = rl.personal_index_for(n016, self.lut.rom_species(species), form)
            pr = n016.files[lidx]
            kit = rl.law8z_kit_for_learnset(n016, self.lut, lidx, n065=n065, mega_overrides=mega_ovrs, battle_ctx=battle_ctx)
            patched, trimmed = rl.patch_learnset_detailed(
                bytes(n018.files[lidx]), entry.get('add_moves', []), self.lut,
                n021=n021, mon_types=(pr[6], pr[7]), remove_moves=entry.get('remove_moves'),
                mon_kit=kit,
            )
            learned = {self.lut.move_names[mid] for _lv, mid in rl.parse_levelup_learnset(patched)}
            self.assertIn(need_move, learned, f'{species} f{form} cap-trimmed {need_move}: trimmed={trimmed} learned={sorted(learned)}')

    def test_38b_law_8ae_zero_unaccounted_unused_abilities_and_moves(self):
        """Verify move coverage gate (every non-placeholder move is learnable or explicitly exempt; abilities stay unforced)."""
        def mut_drop_behemoth_blade(cfg):
            cfg['learnsets'] = [
                e for e in cfg['learnsets']
                if not (e.get('species') == 'Zacian' and int(e.get('form', 0)) == 1)
            ]
        errs_mv = self._validate_with_override('balance_learnsets.json', mut_drop_behemoth_blade)
        self.assertTrue(any('[Law 6d Unused Move]' in e and 'Behemoth Blade' in e for e in errs_mv), errs_mv)

    def test_38_law_8y_distribution_catchability_and_antimonoculture(self):
        """Verify Law 11b: 100% base stages wild (8y-i), >=2 logical areas/governed family (8y-ii), <=8 areas/species (8y-iii)."""
        # 1. Replacing all wild Pichu with Pikachu must fail Law 11b-i (Base Catchability)!
        def mut_remove_pichu(cfg):
            for loc in cfg['locations']:
                for mn, sls in loc.get('methods', {}).items():
                    for sl in sls:
                        if sl.get('species') == 'Pichu':
                            sl['species'] = 'Pikachu'
                for sm in loc.get('season_methods', {}).values():
                    for mn, sls in sm.items():
                        for sl in sls:
                            if sl.get('species') == 'Pichu':
                                sl['species'] = 'Pikachu'
        errs_b = self._validate_with_override('encounters.json', mut_remove_pichu)
        self.assertTrue(any('[Law 11b-i Base Catchability]' in e and 'Pichu' in e for e in errs_b), errs_b)

        # 2. Removing Tropius from all logical areas except Route 18 must fail Law 11b-ii (Multi-Route Floor)!
        def mut_single_area_tropius(cfg):
            for loc in cfg['locations']:
                if int(loc['enc_id']) == 127:  # Route 18
                    continue
                for mn, sls in loc.get('methods', {}).items():
                    for sl in sls:
                        if sl.get('species') == 'Tropius':
                            sl['species'] = 'Bellossom'
                for sm in loc.get('season_methods', {}).values():
                    for mn, sls in sm.items():
                        for sl in sls:
                            if sl.get('species') == 'Tropius':
                                sl['species'] = 'Bellossom'
        errs_m = self._validate_with_override('encounters.json', mut_single_area_tropius)
        self.assertTrue(any('[Law 11b-ii Multi-Route Floor]' in e and 'Tropius' in e for e in errs_m), errs_m)

        # 3. Flooding 9 distinct logical areas with Gyarados must fail Law 11b-iii (Anti-Monoculture)!
        def mut_monoculture_gyarados(cfg):
            seen_areas = set()
            for loc in cfg['locations']:
                eid = int(loc['enc_id'])
                if eid in rl.W2_ONLY_ENC_IDS:
                    continue
                ar = rl.ENC_TO_LOGICAL_AREA[eid]
                if ar in seen_areas:
                    continue
                if 'surf' in loc.get('methods', {}) and len(loc['methods']['surf']) == 5:
                    loc['methods']['surf'][0]['species'] = 'Gyarados'
                    seen_areas.add(ar)
                    if len(seen_areas) >= 10:
                        break
        errs_c = self._validate_with_override('encounters.json', mut_monoculture_gyarados)
        self.assertTrue(any('[Law 11b-iii Anti-Monoculture]' in e and 'Gyarados' in e for e in errs_c), errs_c)

    def test_39_law_8c_1pct_ultra_rare_only_and_zero_2_to_4pct(self):
        """Verify Law 9b: 1% is restricted strictly to the 16 curated ultra-rares and 2%-4% is forbidden."""
        # 1. Putting a non-rare species (Rattata, absent from Route 19) in a 1% slot must fail Law 9b Ultra-Rare Only!
        def mut_nonrare_1pct(cfg):
            loc = next(x for x in cfg['locations'] if int(x['enc_id']) == 128)
            loc['methods']['grass'][11]['species'] = 'Rattata'
            loc['methods']['grass'][9]['species'] = loc['methods']['grass'][0]['species']
        errs_1 = self._validate_with_override('encounters.json', mut_nonrare_1pct)
        self.assertTrue(any('[Law 9b Ultra-Rare Only]' in e and 'Rattata' in e for e in errs_1), errs_1)

        # 2. Putting a species (Bidoof, absent from Route 19) at 4% (disallowed 2%-4% twilight band) must fail Law 9b!
        def mut_4pct_band(cfg):
            loc = next(x for x in cfg['locations'] if int(x['enc_id']) == 128)
            loc['methods']['grass'][9]['species'] = 'Bidoof'
            loc['methods']['grass'][11]['species'] = loc['methods']['grass'][0]['species']
        errs_4 = self._validate_with_override('encounters.json', mut_4pct_band)
        self.assertTrue(any('[Law 9b Disallowed Rate 2%-4%]' in e and 'Bidoof' in e for e in errs_4), errs_4)

    def test_40_legacy_upgrades_facilities_lean_marts_and_engine_hooks(self):
        """Verify Battle Facility Law 14 sanitization, Law 12a lean standard marts, and Hidden Grotto 100% respawn hook."""
        # 1. Negative mutation: bloating Standard PokéMart mart_2 past 12 added items must fail Law 12a Lean Standard Mart!
        def mut_bloat_mart2(cfg):
            m2 = next(m for m in cfg['marts'] if m['mart_id'] == 2)
            m2['add_items'] = list(m2['add_items']) + [
                'TM01', 'TM02', 'TM03', 'TM04', 'TM06', 'TM07', 'TM08',
            ]
        errs_m = self._validate_with_override('economy_marts.json', mut_bloat_mart2)
        self.assertTrue(any('[Law 12a Lean Standard Mart]' in e and 'mart_2' in e for e in errs_m), errs_m)

        # 2. Verify all 6 compiled Battle Subway & PWT NARCs in Vol. II ROM have 0 Law 14 banned items/moves & 0 dup moves!
        self.assertTrue(UNWRITTEN_BASE_ROM.exists(), 'Build build/nds/unwritten_base.nds first')
        rx_rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        lut = rl.BB2Lookup(rx_rom)
        banned_i = {lut.item_id(x) for x in vr.BANNED_ITEMS}
        banned_m = {lut.move_id(x) for x in vr.BANNED_MOVES}
        personal = ndspy.narc.NARC(rx_rom.getFileByName('a/0/1/6'))
        total_sets = 0
        for fp in rl.BATTLE_FACILITY_NARCS:
            n_fac = ndspy.narc.NARC(rx_rom.getFileByName(fp))
            for idx, raw in enumerate(n_fac.files):
                if len(raw) != 16:
                    continue
                total_sets += 1
                sp, m1, m2, m3, m4, ev, nat, it, fm = struct.unpack('<HHHHHBBHH', raw)
                self.assertNotIn(it, banned_i, f'{fp}[{idx}] still holds banned RNG item {it}')
                moves = [lut.move_names[m] for m in (m1, m2, m3, m4) if m]
                conflict = rl.facility_ability_item_issue(personal, lut, sp, fm, it, moves)
                self.assertIsNone(conflict, f'{fp}[{idx}] {conflict}')
                for mv in (m1, m2, m3, m4):
                    self.assertNotIn(mv, banned_m, f'{fp}[{idx}] still knows banned RNG move {mv}')
                non0 = [m for m in (m1, m2, m3, m4) if m > 0]
                self.assertEqual(len(non0), len(set(non0)), f'{fp}[{idx}] has duplicate moves {non0}')
        self.assertEqual(total_sets, 7136)

        # 3. Verify Layer 1 Hidden Grotto 100% Respawn BL hook at OV 36 @ 0x0218251C -> Hook_HiddenGrotto_RespawnChance
        from tools.nds.build_patch import decode_thumb_bl
        ov36 = rx_rom.loadArm9Overlays([36])[36]
        off_hg = 0x0218251C - ov36.ramAddress
        target = decode_thumb_bl(0x0218251C, bytes(ov36.data[off_hg : off_hg + 4]))
        from tools.nds.patch_features import PAYLOAD_ADDR
        self.assertGreaterEqual(target, PAYLOAD_ADDR, 'OV 36 @ 0x0218251C does not branch to Hook_HiddenGrotto_RespawnChance!')
        self.assertNotEqual(target, 0x0221AD90)

        # 4. Vol. II-only ability rules: payload present, Iron Fist 1.3x, Regenerator /4, Trapping BL retargeted
        from tools.unwritten.unwritten_abilities import (
            ABILITY_PAYLOAD_ADDR, ABILITY_PAYLOAD_LIMIT, load_ability_symbols, ability_payload,
        )
        from tools.nds.build_patch import extract_autoloads
        syms_ab = load_ability_symbols()
        _, _, segs = extract_autoloads(bytes(rx_rom.arm9), rx_rom.arm9RamAddress)
        payload_seg = next(data for addr, data, _, _ in segs if addr == PAYLOAD_ADDR)
        slot = bytes(payload_seg[ABILITY_PAYLOAD_ADDR - PAYLOAD_ADDR : ABILITY_PAYLOAD_LIMIT - PAYLOAD_ADDR])
        raw_ab = ability_payload()
        self.assertEqual(slot[:len(raw_ab)], raw_ab)
        ov167 = rx_rom.loadArm9Overlays([167])[167]
        iron = 0x021BE96C - ov167.ramAddress
        regen = 0x021C1DD2 - ov167.ramAddress
        trap = 0x021B4B06 - ov167.ramAddress
        self.assertEqual(bytes(ov167.data[iron:iron + 2]), bytes.fromhex('cd14'))
        self.assertEqual(bytes(ov167.data[regen:regen + 2]), bytes.fromhex('0421'))
        self.assertEqual(decode_thumb_bl(0x021B4B06, bytes(ov167.data[trap:trap + 4])),
                         syms_ab['Vol2Ability_Trapping'])

    def test_41_cameo_held_mega_stones_ether_and_c_payload_sync(self):
        """Verify Law 8a-ii held Mega Stones on all 6 restored Cameo bosses, League Ether stock, Beldum catch rate 45, and C-vs-JSON sync."""
        self.assertTrue(UNWRITTEN_BASE_ROM.exists(), 'Build build/nds/unwritten_base.nds first')
        rx_rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        lut = rl.BB2Lookup(rx_rom)
        n091 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/9/1'))
        n092 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/9/2'))

        expected_cameo_megas = {
            823: 'Mawilite',
            833: 'Manectite',
            856: 'Gyaradosite',
            857: 'Gardevoirite',
            858: 'Blastoisinite G',
            859: 'Charizardite G',
        }
        for tid, stone_nm in expected_cameo_megas.items():
            hdr = bytes(n091.files[tid])
            fmt = hdr[0]
            self.assertEqual(fmt, 3, f'Cameo Mega boss tr_{tid} must use format_flag=3 (items+moves), got {fmt}')
            n_mons = hdr[3]
            party = bytes(n092.files[tid])
            held_items = [struct.unpack_from('<H', party, k * 18 + 8)[0] for k in range(n_mons)]
            self.assertIn(lut.item_id(stone_nm), held_items, f'tr_{tid} missing held {stone_nm} in compiled a/0/9/2!')

        # Negative mutation: stripping Mawilite from Valerie (823) must trigger Law 8a-ii!
        def mut_strip_mawilite(cfg):
            for t in cfg['trainers']:
                if int(t['id']) == 823:
                    for m in t['pokemon']:
                        if m.get('item') == 'Mawilite':
                            m['item'] = None
        errs_m = self._validate_with_override('trainers_routes.json', mut_strip_mawilite)
        self.assertTrue(any('[Law 8a-ii Held Mega Stone]' in e and 'Mawilite' in e for e in errs_m), errs_m)

        # Verify League Mart 5 stocks Ether (out-of-battle E4 PP refill) & Beldum catch rate == 45
        n282 = ndspy.narc.NARC(rx_rom.getFileByName('a/2/8/2'))
        m5_items = [struct.unpack_from('<H', n282.files[5], j)[0] for j in range(0, len(n282.files[5]), 2)]
        self.assertIn(lut.item_id('Ether'), m5_items, 'League mart_5 must stock Ether for between-room E4 PP refills')
        n016 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/1/6'))
        self.assertEqual(n016.files[lut.rom_species('Beldum')][8], 45, 'Beldum catch_rate must be 45')

    def test_42_retyped_egg_moves_and_zero_unova_challenge_plus5_leaks(self):
        """Verify compiled a/1/2/4 retyped egg moves and zero Unova postgame +5 Challenge zone offset leaks in a/0/1/2."""
        self.assertTrue(UNWRITTEN_BASE_ROM.exists(), 'Build build/nds/unwritten_base.nds first')
        rx_rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        lut = rl.BB2Lookup(rx_rom)
        n124 = ndspy.narc.NARC(rx_rom.getFileByName('a/1/2/4'))
        ls_cfg = json.loads((ROOT / 'data' / 'unwritten' / 'base' / 'balance_learnsets.json').read_text(encoding='utf-8'))
        egg_adds = ls_cfg.get('egg_move_additions', [])
        self.assertGreaterEqual(len(egg_adds), 150)
        for entry in egg_adds[:20]:
            rom_species = lut.rom_species(entry['species'])
            raw = bytes(n124.files[rom_species])
            cnt = struct.unpack_from('<H', raw, 0)[0]
            mids = {struct.unpack_from('<H', raw, 2 + 2 * i)[0] for i in range(cnt)}
            for mv in entry['add_moves']:
                self.assertIn(lut.move_id(mv), mids, f"{entry['species']} missing egg move {mv} in compiled a/1/2/4!")

        # Zero non-placeholder Unova zones may retain +5 Challenge offset in a/0/1/2!
        n012 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/1/2'))
        zd = bytes(n012.files[0])
        for z in range(len(zd) // 48):
            off_ch = zd[z * 48 + 35] >> 5
            pname = struct.unpack_from('<H', zd, z * 48 + 26)[0]
            if z < 640 or pname != 1074:
                self.assertLessEqual(off_ch, 4, f'Zone {z} (place {pname}) has Challenge offset +{off_ch} > +4!')

    def test_43_distinct_dungeon_land_pools_and_johto_stage_reachability(self):
        """Verify Law 10a-ii rejects identical multi-floor land pools and Law 13b rejects out-of-order Johto curriculum citations."""
        def mut_dup_sewers(cfg):
            e38 = next(x for x in cfg['locations'] if int(x['enc_id']) == 38)
            e39 = next(x for x in cfg['locations'] if int(x['enc_id']) == 39)
            e39['methods']['grass'] = copy.deepcopy(e38['methods']['grass'])
        errs_s = self._validate_with_override('encounters.json', mut_dup_sewers)
        self.assertTrue(any('[Law 10a-ii Identical Dungeon Land Floor]' in e for e in errs_s), errs_s)

        def mut_oob_johto(cfg):
            falk = next(m for m in cfg['milestones'] if 'falkner' in m['name'].lower())
            falk['intended_solutions'][0]['source'] = 'Mt. Silver (Summit)'
            falk['intended_solutions'][0]['source_enc_id'] = 137
        errs_j = self._validate_with_override('curriculum.json', mut_oob_johto)
        self.assertTrue(any('[Law 13b Johto Order]' in e for e in errs_j), errs_j)

    def test_44_mart_prices_catch_rates_hygiene_and_belly_drum_hp(self):
        """Verify compiled mart prices (Law 12a), wild catch rates (Law 5f), Belly Drum even-HP parity, 0 facility Metronome, and Law 15b negative gates."""
        from tools.unwritten.base_lib import BB2Lookup, read_personal
        rx_rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        lut = BB2Lookup(rx_rom)
        n024 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/2/4'))
        for item_nm, expected in (
            ('Booster Energy', 10000), ('Choice Band', 15000), ('Choice Specs', 15000),
            ('Choice Scarf', 15000), ('Rocky Helmet', 10000), ('Lum Berry', 600), ('Sitrus Berry', 400),
        ):
            iid = lut.item_id(item_nm)
            price = struct.unpack_from('<H', n024.files[iid], 0)[0] * 10
            self.assertEqual(price, expected, f'{item_nm} compiled price {price} != {expected}')

        n016 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/1/6'))
        for sp_nm, exp_cr in (('Meltan', 45), ('Metang', 45), ('Metagross', 30), ('Type: Null', 45)):
            self.assertEqual(n016.files[lut.rom_species(sp_nm)][8], exp_cr, f'{sp_nm} catch_rate mismatch')
        for sp_nm in ('Lunatone', 'Vikavolt'):
            pr = read_personal(bytes(n016.files[lut.rom_species(sp_nm)]))
            self.assertNotEqual(pr['ability1'], pr['ability2'], f'{sp_nm} must have 2 distinct abilities')

        # Belly Drum + Sitrus Berry even max HP on BOTH Normal and Challenge (+4 live battle level) TR3D!
        n092 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/9/2'))
        tr3d = bytes(n092.files[1329])
        for diff_idx, lv_off in ((1, 0), (2, 4)):
            for tid, sp_nm, slot_idx in ((1059, 'Poliwrath', 5), (497, 'Cetitan', 3)):
                base = 16 + (tid * 3 + diff_idx) * 96
                src = struct.unpack_from('<H', tr3d, base + 14)[0]
                party_tid = src if (diff_idx == 2 and 871 <= src <= 999) else tid
                party = bytes(n092.files[party_tid])
                base_lv = struct.unpack_from('<H', party, slot_idx * 18 + 2)[0]
                lv = base_lv + lv_off
                rec = tr3d[base + slot_idx * 16 : base + (slot_idx + 1) * 16]
                hp_iv, hp_ev = rec[2], rec[8]
                base_hp = read_personal(bytes(n016.files[lut.rom_species(sp_nm)]))['hp']
                max_hp = ((2 * base_hp + hp_iv + (hp_ev >> 2)) * lv) // 100 + lv + 10
                self.assertEqual(max_hp % 2, 0, f'diff={diff_idx} tr_{tid} (party {party_tid}) {sp_nm} Lv{lv} max_hp={max_hp} must be even for Belly Drum + Sitrus Berry!')

        # Negative mutation test: Law 15b rejects No Guard + DynamicPunch
        def mut_ngdp(cfg):
            sh = next(t for t in cfg['trainers'] if t['id'] == 38)
            g = next(p for p in sh['pokemon'] if p['species'] == 'Golurk')
            g['moves'][2] = 'DynamicPunch'
        errs_ng = self._validate_with_override('trainers_unova.json', mut_ngdp)
        self.assertTrue(any('[Law 15b Guaranteed Confusion]' in e for e in errs_ng), errs_ng)

    def test_45_hint_boxes_never_scroll_after_their_first_line(self):
        # [SCROLL] scrolls a two-line box up a line: after a box's first line it pushes that line out
        # before the second is shown, so a box's first two lines are joined by a plain newline.
        def mut_scroll_first(d):
            for h in d['hints']:
                if h.get('bank_id') == 171 and h.get('line_id') == 22:
                    h['text'] = 'Cheren uses Work Up to hit harder.[SCROLL]\nDon\'t give him a quiet turn!'
                    break
        errs = self._validate_with_override('dialogue_hints.json', mut_scroll_first)
        self.assertTrue(any("scrolls after a box's first line" in e and '171:22' in e.replace(' ', '') for e in errs), errs)

    def test_46_victory_item_trainers_have_reward_and_postbattle_dialogue(self):
        """Every overworld trainer with a victory_item (a/0/9/1[18..19] != 0) must have contiguous
        mt=15 (with trailing [PAGE]) and mt=16 (no trailing [PAGE]) entries in a/0/8/9, a/0/9/0 & a/0/0/2[381]
        so BW2's shared trainer script (a/0/5/6[1239]) never opens a blank text box after battle."""
        from tools.unwritten.base_lib import _decrypt_gen5_entry_codes, decode_gen5_text
        rx_rom = ndspy.rom.NintendoDSRom.fromFile(str(UNWRITTEN_BASE_ROM))
        n089 = bytes(ndspy.narc.NARC(rx_rom.getFileByName('a/0/8/9')).files[0])
        n090 = bytes(ndspy.narc.NARC(rx_rom.getFileByName('a/0/9/0')).files[0])
        n091 = ndspy.narc.NARC(rx_rom.getFileByName('a/0/9/1'))
        n126 = ndspy.narc.NARC(rx_rom.getFileByName('a/1/2/6'))
        raw_381 = bytes(ndspy.narc.NARC(rx_rom.getFileByName('a/0/0/2')).files[381])
        lines_381 = decode_gen5_text(raw_381)

        self.assertEqual(len(lines_381), len(n089) // 4)
        self.assertLessEqual(len(n089), 0xFFFC)

        ow_tids = set()
        for ev in n126.files:
            if len(ev) < 8:
                continue
            _, fc, nc, _, _ = struct.unpack_from('<IBBBB', ev, 0)
            off = 8 + fc * 20
            if off + nc * 36 > len(ev):
                continue
            for i in range(nc):
                scr = struct.unpack_from('<H', ev, off + i * 36 + 10)[0]
                if 3000 <= scr < 7000:
                    ow_tids.add((scr - 3000) % 2000)

        def trainer_mts(tid: int) -> dict[int, int]:
            pos = struct.unpack_from('<H', n090, tid * 2)[0]
            out: dict[int, int] = {}
            while pos + 4 <= len(n089):
                et, em = struct.unpack_from('<HH', n089, pos)
                if et != tid:
                    break
                out[em] = pos // 4
                pos += 4
            return out

        checked = 0
        for tid in sorted(ow_tids):
            hdr = n091.files[tid]
            if len(hdr) < 20 or (hdr[16] & 1):
                continue
            rew = struct.unpack_from('<H', hdr, 18)[0]
            if not rew:
                continue
            checked += 1
            mts = trainer_mts(tid)
            self.assertIn(15, mts, f'Overworld reward trainer tr_{tid} missing mt=15!')
            self.assertIn(16, mts, f'Overworld reward trainer tr_{tid} missing mt=16!')
            self.assertTrue(lines_381[mts[15]].strip(), f'tr_{tid} mt=15 is blank!')
            self.assertTrue(lines_381[mts[16]].strip(), f'tr_{tid} mt=16 is blank!')
            c15 = _decrypt_gen5_entry_codes(raw_381, 16, mts[15])
            c16 = _decrypt_gen5_entry_codes(raw_381, 16, mts[16])
            self.assertEqual(c15[-4:], [0xF000, 0xBE01, 0x0000, 0xFFFF], f'tr_{tid} mt=15 missing trailing [PAGE]!')
            self.assertNotEqual(c16[-4:], [0xF000, 0xBE01, 0x0000, 0xFFFF], f'tr_{tid} mt=16 must not end with [PAGE]!')

        self.assertGreaterEqual(checked, 68)

        # Regression checks: Lass Daya (Virbank Complex), Triple/Rotation trainers (269, 270), and double trainers
        daya = trainer_mts(738)
        self.assertEqual(set(daya), {0, 1, 15, 16})
        self.assertIn('Cheri Berry', lines_381[daya[15]])
        self.assertEqual(lines_381[daya[16]], 'This is one of my favorite places!')
        for tid_rot in (269, 270):
            self.assertIn(24, trainer_mts(tid_rot), f'tr_{tid_rot} lost mt=24 party-count warning!')
        for tid_dbl in (291, 1074, 1107, 1265, 1266):
            dbl = trainer_mts(tid_dbl)
            self.assertTrue({3, 1, 5, 6, 7, 9, 10, 15, 16} <= set(dbl), f'Double tr_{tid_dbl} incomplete: {sorted(dbl)}')
            self.assertNotRegex(lines_381[dbl[16]], r'^[A-Z][a-z]+: ', f'Double tr_{tid_dbl} mt=16 has partner prefix!')

    def test_47_post_badge_openers_cannot_drop_below_the_curve(self):
        def lower_albert(routes):
            albert = next(t for t in routes['trainers'] if t['id'] == 173)
            for mon in albert['pokemon']:
                mon['level'] = 11
        errs = self._validate_with_override('trainers_routes.json', lower_albert)
        self.assertTrue(any('[Law 2' in e and 'tr_173' in e for e in errs), errs)

        def cliff_albert(routes):
            albert = next(t for t in routes['trainers'] if t['id'] == 173)
            for mon in albert['pokemon']:
                mon['level'] = 18
        errs = self._validate_with_override('trainers_routes.json', cliff_albert)
        self.assertTrue(any('[Law 2 Cliff]' in e and 'tr_173' in e for e in errs), errs)

        # Gym trainers must sit strictly below their Gym Leader (no inverted boss hierarchy).
        def invert_gym_trainer(unova):
            nicky = next(t for t in unova['trainers'] if t['id'] == 178)
            for mon in nicky['pokemon']:
                mon['level'] = 18
        errs = self._validate_with_override('trainers_unova.json', invert_gym_trainer)
        self.assertTrue(any('[Law 2 Boss Hierarchy]' in e and 'tr_178' in e for e in errs), errs)

        # Trainer JSON split must match access_splits honestly (no hidden split loopholes).
        def fudge_route4_split(routes):
            dell = next(t for t in routes['trainers'] if t['id'] == 214)
            dell['split'] = 2
        errs = self._validate_with_override('trainers_routes.json', fudge_route4_split)
        self.assertTrue(any('[Law 2 Access]' in e and 'tr_214' in e for e in errs), errs)

        # All 10 campaign windows (including Split 8a cap 57 & Split 8b cap 62) must separate Weak < On-Par <= Strong.
        import tools.unwritten.base_level_curve as lc
        policy = lc.load_curve_policy()
        trainers = lc.load_normal_trainers()
        enc = json.loads((DATA_DIR / 'encounters.json').read_text(encoding='utf-8'))['locations']
        profiles = lc.simulate_profiles(trainers, enc, policy, lc.ExpModel(self.rom))
        self.assertEqual([r['window'] for r in profiles['weak']], ['0', '1', '2', '3', '4', '5', '6', '7', '8a', '8b'])
        for w, o, s in zip(profiles['weak'], profiles['onpar'], profiles['strong']):
            self.assertLess(w['incoming'], o['incoming'], f'window {w["window"]} weak did not trail on-par')
            self.assertGreater(s['share_surplus_exp'], o['share_surplus_exp'], f'window {w["window"]} strong added no surplus EXP')


if __name__ == '__main__':
    unittest.main()
