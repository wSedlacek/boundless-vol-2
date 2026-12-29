"""Small boundary tests for the research audit, independent of the ROM."""
import json
import struct
import unittest
from types import SimpleNamespace
from collections import Counter
from itertools import permutations

from tools.guide.mart_directory import validate_shop_directory
from tools.guide.campaign_facts import validate_battle_advice, validate_strategy_card_caps
from tools.unwritten.base_matchups import blocked_by, check_battle_facts, check_campaign, multiplier
from tools.unwritten.base_preparation import training_ledger, recovery_budget, ACT_II, overworld_routes, battles, campaign_wallet, ceilings, feasible_party
from pathlib import Path

from tools.unwritten.team_design import combinations_for, review
from tools.unwritten.base_balance import Audit, activation_path, first_encounter_odds, priority_defense, independent_count, search_cost, team_plan
from tools.unwritten.base_lib import VOL2_DATA_DIR, ability_item_issue, item_issue, bb2_dex_habitat_file_id, personal_index_for, challenge_team
from tools.unwritten.base_checkpoints import area_roll, campaign, check_lesson, check_routes, coverage, route_access
from tools.unwritten.validate_base import apply_route_proposal
from tools.unwritten.base_journey import check_partners, route_density, damage_model, hit_count, check_tactic, PLAYS
from tools.unwritten.base_items import audit_items, special_rewards


class BalanceTests(unittest.TestCase):
    def test_pokedex_area_archive_has_no_dummy_species(self):
        self.assertEqual(bb2_dex_habitat_file_id(1, 0), 0)
        self.assertEqual(bb2_dex_habitat_file_id(19, 0), 18)
        self.assertEqual(bb2_dex_habitat_file_id(19, 1), 1085)
        self.assertEqual(bb2_dex_habitat_file_id(1065, 1), 1246)
        self.assertEqual(bb2_dex_habitat_file_id(1065, 1, n_files=1246), 1064)

    def test_progression_rejects_late_missing_and_displaced_moves(self):
        from tools.unwritten.base_progression import check_windows, check_guide_sets
        lut = SimpleNamespace(rom_species=lambda name: 1, move_id=lambda name: 1)
        policy = dict(moves=[[156, 'Example', 'Kick', 9]], evolutions=[], setters=[])
        ms = dict(boss='Gym', verification_level=13, answers=[],
                  ceilings=dict(Easy=None, Normal=[13], Challenge=[14]))
        sets = SimpleNamespace(files=[b'', b''])
        def check(levels):
            sets.files[1] = b''.join(struct.pack('<HH', mid, at) for mid, at in levels + [(65535, 65535)])
            check_windows({156: ms}, policy, lut, sets, None, {})
        check([(1, 9)])
        with self.assertRaisesRegex(ValueError, 'Stale guide'):
            check_guide_sets([dict(i=1, n='Example', ls=[[10, 1]])], sets)
        for levels in ([], [(1, 10)], [(1, 8)], [(1, 9), (2, 10), (3, 11), (4, 12), (5, 14)]):
            with self.assertRaises(ValueError):
                check(levels)
        ms['answers'] = [dict(species='Example', ready_level=13, options=[dict(source='free tutor', move='Kick')])]
        with self.assertRaisesRegex(ValueError, 'free tutor'):
            check([(1, 9)])
        ms['verification_level'] = 14
        with self.assertRaisesRegex(ValueError, 'earliest cap'):
            check([(1, 9)])

    def test_campaign_grass_floors_cover_every_season_and_loss(self):
        from tools.unwritten.base_progression import check_resilience, WINDOWS, SEASONS
        floors = {str(tid): {s: [0.4, 0.1] for s in SEASONS} for tid, _ in WINDOWS}
        rows = [dict(gym=tid, season=s, coverage=0.4, remaining=0.1, worst='Area')
                for tid, _ in WINDOWS for s in SEASONS]
        check_resilience(rows, floors)
        with self.assertRaisesRegex(ValueError, 'every|Every'):
            check_resilience(rows[:-1], floors)
        for key in ('coverage', 'remaining'):
            with self.assertRaisesRegex(ValueError, 'winter'):
                check_resilience(rows[:-1] + [{**rows[-1], key: 0}], floors)

    def test_new_prizes_require_location_and_preserve_inherited_rewards(self):
        from tools.unwritten.base_progression import trainer_prizes
        def header(item):
            return SimpleNamespace(files=[bytes(3) + bytes([1]) + bytes(14) + struct.pack('<H', item)])
        lut = SimpleNamespace(item_id=lambda name: 1, item_names=['', 'Potion', 'Berry'])
        route = dict(id=0, role='regular', name='Trainer', split=0, victory_item='Potion')
        with self.assertRaisesRegex(ValueError, 'location'):
            list(trainer_prizes([route], header(1), header(0), lut))
        route['victory_location'] = 'Route'
        with self.assertRaisesRegex(ValueError, 'overwrites'):
            list(trainer_prizes([route], header(1), header(2), lut))
        self.assertEqual(list(trainer_prizes([route], header(1), header(0), lut))[0]['prize'], 'Potion')

    def test_challenge_must_change_actual_loadout(self):
        rows = json.loads((Path(VOL2_DATA_DIR) / 'trainers_routes.json').read_text())['trainers']
        molly = next(t for t in rows if t['id'] == 181)
        molly['challenge']['sets'] = [dict(item=m.get('item', ''), moves=list(reversed(m['moves'])))
                                      for m in molly['pokemon']]
        with self.assertRaisesRegex(ValueError, 'Law 4'):
            challenge_team(molly)

    def test_route_hit_counts_and_damage_rolls(self):
        from random import Random
        self.assertEqual(hit_count(814, 'Skill Link'), 2)
        self.assertEqual(hit_count(541, 'Skill Link'), 5)
        self.assertEqual(hit_count(541, 'Run Away'), 3)
        self.assertEqual(hit_count(33, 'Skill Link'), 1)
        _, best, duel = damage_model(SimpleNamespace(lut=None), {}, None, None, None, None)
        stats = (100, 50, 50, 50, 50, 50)
        attacker = (stats, ('Normal',), 20, (('Normal', 1, 25, 100, 0, 541),), '', 'Skill Link', False, False)
        target = (stats, ('Water',), 20, (('Water', 1, 250, 100, -1, 55),), '', 'Sturdy', False, False)
        self.assertEqual(best(attacker, target)[0], 5250)
        self.assertEqual(best((*attacker[:7], True), target)[0], 7875)
        self.assertEqual(best(attacker, (*target[:6], True, False))[0], 3937.5)
        # The second strike finishes a full-HP Sturdy target after the first leaves it at one.
        self.assertEqual(duel(attacker, ((8, *stats[1:]), *target[1:]), 100, 8, '', Random(2), None)[0][0], 100)
        self.assertLessEqual(duel(attacker, target, 1, 100, '', Random(2), None)[0][1], 60)

    def test_every_route_claim_is_required_in_its_own_slot(self):
        rows = json.loads((Path(VOL2_DATA_DIR) / 'trainers_routes.json').read_text())['trainers']
        self.assertEqual(set(PLAYS), {t['id'] for t in rows if 'challenge' in t})
        for row in rows:
            tid = row['id']
            if tid not in PLAYS:
                continue
            team = challenge_team(row)['pokemon']
            check_tactic(tid, team)
            for i, requirement in enumerate(PLAYS[tid]):
                for key, value in requirement.items():
                    for claim in value if key == 'moves' else [value]:
                        with self.subTest(tid=tid, slot=i, claim=claim):
                            edited = [dict(m) for m in team]
                            edited[i][key] = [m for m in value if m != claim] if key == 'moves' else ''
                            with self.assertRaisesRegex(ValueError, 'Law 18b'):
                                check_tactic(tid, edited)

    def test_conditional_attacks_and_entry_state(self):
        from random import Random
        _, best, duel = damage_model(SimpleNamespace(lut=None), {}, None, None, None, None)
        stats = (100, 50, 50, 50, 50, 50)
        def mon(mid, item='', kind='Bug'):
            attacks = ((kind, 1, 110, 100, 2, mid), ('Normal', 1, 20, 100, 0, 33))
            return (stats, (kind,), 20, attacks, item, '', False, False)
        ghost = mon(809, kind='Ghost')
        self.assertEqual(best(ghost, mon(33))[-1], 33)
        self.assertEqual(best(ghost, mon(33, 'Oran Berry'))[-1], 809)
        for mid in (252, 660):
            self.assertEqual(best(mon(mid), mon(33))[-1], mid)
            self.assertEqual(best(mon(mid), mon(33), False)[-1], 33)
        self.assertEqual(best(mon(682, kind='Fire'), mon(33), False, True)[-1], 33)
        # An entry KO does not renew First Impression against the next recruit.
        state = set()
        weak = (stats, ('Water',), 20, (), '', '', False, False)
        for expected in (True, False):
            (hp, _), _ = duel(weak, mon(660), 12, 100, '', Random(1), None, (set(), state))
            self.assertEqual(hp < -10, expected)
        # An Oran Berry makes the target eligible for exactly the first hit.
        # After consumption the only attack fails and the target can finish the duel.
        poltergeist = (*ghost[:3], ghost[3][:1], *ghost[4:])
        defender = (stats, ('Water',), 20, (('Water', 1, 40, 100, 0, 55),), '', '', False, False)
        held = [1]
        (hp, enemy_hp), _ = duel(defender, poltergeist, 60, 60, '', Random(2), held)
        self.assertEqual(held, [])
        self.assertGreater(hp, 0)
        self.assertLessEqual(enemy_hp, 0)
        self.assertEqual(hit_count(818, ''), 3)
        self.assertEqual(hit_count(799, 'Skill Link'), 5)

    def test_access_requires_both_actors_in_the_reviewed_zone(self):
        plans = {'252': dict(area='Route 5', zone=0, window='Clay', chapter=5, access='optional', prepare='Nimbasa')}
        trainers = {252: dict(challenge=dict(window='Clay'), battle_format='Double', victory_location='Route 5')}
        entity = bytearray(8 + 72)
        entity[5] = 2
        for pos, script in enumerate((3252, 5252)):
            struct.pack_into('<H', entity, 8 + pos * 36 + 10, script)
        def check():
            return route_access(plans, trainers, bytes(48), [entity], ['Route 5'])
        self.assertEqual(len(check()[252]['actors']), 2)
        plans['252']['window'] = 'Cheren'
        with self.assertRaisesRegex(ValueError, 'inconsistent access'):
            check()
        plans['252']['window'] = 'Clay'
        entity[5] = 1
        with self.assertRaisesRegex(ValueError, 'missing overworld actor'):
            check()

    def test_trainer_tier_pacing(self):
        rows = json.loads((Path(VOL2_DATA_DIR) / 'trainers_routes.json').read_text())['trainers']
        teams = {t['id']: t for t in rows}
        summary = route_density(teams)
        self.assertEqual(summary['windows']['Clay'], 2)
        self.assertEqual(summary['minibosses']['Clay'], 1)
        teams[293]['challenge']['tactic'] = teams[252]['challenge']['tactic']
        with self.assertRaisesRegex(ValueError, 'repeated'):
            route_density(teams)
        teams[293]['challenge']['tactic'] = 'drain'
        teams[252]['challenge']['window'] = 'Elesa'
        teams[293]['challenge']['window'] = 'Elesa'
        with self.assertRaisesRegex(ValueError, 'missing Gym'):
            route_density(teams)

    def test_team_plan_requires_a_distinct_later_payoff(self):
        setter = dict(species='Whirlipede', moves=['Spikes'])
        user = dict(species='Mightyena', moves=['Roar'])
        plan = 'hazards before forced switching'
        self.assertIn(plan, combinations_for(dict(battle_format='Single', pokemon=[setter, user])))
        self.assertNotIn(plan, combinations_for(dict(battle_format='Single', pokemon=[user, setter])))
        setter['moves'].append('Roar')
        self.assertNotIn(plan, combinations_for(dict(battle_format='Single', pokemon=[setter])))

    def test_support_must_open_next_to_its_partner_in_both_modes(self):
        rows = json.loads((Path(VOL2_DATA_DIR) / 'trainers_routes.json').read_text())['trainers']
        pair = next(t for t in rows if t['id'] == 291)
        plan = 'Helping Hand beside Sludge Bomb or Venoshock'
        self.assertEqual(review({291: pair}, {291: plan})[1], [])
        pair['challenge']['sets'][0]['moves'].remove('Helping Hand')
        _, errors = review({291: pair}, {291: plan})
        self.assertEqual(len(errors), 1)
        self.assertIn('Challenge', errors[0])
        pair['pokemon'].insert(1, dict(species='Pikachu', moves=['Quick Attack']))
        self.assertNotIn(plan, combinations_for(pair))

    def test_spread_checks_both_leads_and_reserves(self):
        team = [dict(moves=[], types=('Flying',), ability=''), dict(moves=['Earthquake'], ability=''),
                dict(moves=[], types=('Fairy', 'Dragon'), ability='', item='Air Balloon')]
        def check():
            check_partners(1265, team, lambda mon: mon['types'], lambda move: 89)
        with self.assertRaisesRegex(ValueError, 'slot 2 Earthquake hits partner 3'):
            check()
        team[2]['ability'] = 'Levitate'
        check()
        team[1]['ability'] = 'Mold Breaker'
        with self.assertRaisesRegex(ValueError, 'partner 3'):
            check()
        team[1]['moves'] = ['High Horsepower', 'Rock Slide']
        check()

    def test_cosmetic_forms_still_require_valid_number(self):
        base = bytearray(60)
        narc = SimpleNamespace(files=[None, base])
        base[32] = 2
        self.assertEqual(personal_index_for(narc, 1, 1), 1)
        for invalid in (-1, 2, 255):
            with self.assertRaises(ValueError):
                personal_index_for(narc, 1, invalid)

    def test_direct_capture_requires_verified_form_moves_and_ability(self):
        slot = SimpleNamespace(rom_species=42, form=0, high=22, pct=100)
        audit = SimpleNamespace(name=lambda rom_species, form: 'Golbat' if not form else 'Golbat:1')
        plan = dict(tier=1, unverified=[], available_seasons=['spring'], recruit='Zubat',
                    ready_level=24, ability_required=True, ability_slots=[0])
        def roll():
            return area_roll(audit, [slot], 0, 'spring', [[plan]])
        self.assertEqual(roll(), {0: 1})
        plan['direct_recruit'] = 'Golbat'
        self.assertEqual(roll(), {0: .5, 1: .5})
        slot.form = 1
        self.assertEqual(roll(), {0: 1})

    def test_route_lessons_require_correct_lead_user_and_level(self):
        routes = json.loads((Path(VOL2_DATA_DIR) / 'trainers_routes.json').read_text())['trainers']
        teams = {tr['id']: tr['pokemon'] for tr in routes}
        daya = teams[738]
        with self.assertRaisesRegex(ValueError, 'Noibat'):
            check_lesson(738, daya[::-1])
        daya[0]['moves'].append('Reflect')
        daya[1]['moves'].remove('Reflect')
        with self.assertRaisesRegex(ValueError, 'Abra'):
            check_lesson(738, daya)
        teams[226][0]['level'] = 17
        with self.assertRaisesRegex(ValueError, 'previous Gym cap'):
            check_lesson(226, teams[226])

    def test_persistent_area_rolls(self):
        # The same roll can answer either gym, but cannot become two species.
        self.assertEqual(coverage([{1: .5, 2: .5}])[3], 0)
        self.assertEqual(coverage([{1: .5, 2: .5}, {0: .5, 2: .5}])[3], .25)
        self.assertEqual(coverage([{0: .5, 3: .5}])[3], .5)

    def test_campaign_rejects_shared_floors_and_lost_counter(self):
        windows = [dict(gym=tid, grass=[1, 2], min_areas=2, min_coverage_pct=40,
                        min_after_loss_pct=10, min_campaign_pct=40) for tid in (156, 157, 154)]
        slot = SimpleNamespace(method='grass', season='all', split=0, high=6, pct=100, rom_species=1, form=0)
        answer = dict(tier=1, unverified=[], available_seasons=['spring'], recruit='Riolu',
                      ready_level=13, ability_required=True, ability_slots=[0])
        audit = SimpleNamespace(zones={1: {'Ranch'}, 2: {'Ranch'}}, catches={1: [slot], 2: [slot]},
                                name=lambda rom_species, form: 'Riolu' if rom_species == 1 else 'Patrat',
                                rows={'20a': [], '21': [], '13d': [
                                    dict(trainer=w['gym'], answers=[answer]) for w in windows]})
        with self.assertRaisesRegex(ValueError, 'Law 20a: duplicate'):
            campaign(audit, windows)
        audit.zones[2] = {'Route 19'}
        audit.catches[2] = [SimpleNamespace(**{**vars(slot), 'rom_species': 2})]
        with self.assertRaisesRegex(ValueError, 'Law 21: tr_156 spring after_loss'):
            campaign(audit, windows)

    def test_school_branch_and_prize(self):
        plan = next(p for p in json.loads((Path(VOL2_DATA_DIR) / 'checkpoints.json').read_text())['checkpoints']
                    if p['kind'] == 'school')
        routes = json.loads((Path(VOL2_DATA_DIR) / 'trainers_routes.json').read_text())['trainers']
        party = {tr['id']: tr for tr in routes if tr['id'] in plan['ids']}
        audit = SimpleNamespace(policy={'income': {'alternative_groups': [[817, 818, 819]]}},
                                lut=SimpleNamespace(item_id=lambda _: 155))
        headers = SimpleNamespace(files={tid: bytearray(20) for tid in party})
        for tid, header in headers.files.items():
            header[3] = len(party[tid]['pokemon'])
            if tid in (817, 818):
                header[18] = 155
        with self.assertRaisesRegex(ValueError, 'missing prize tr_819'):
            check_routes(audit, [plan], party, headers)
        plan['ids'].pop()
        with self.assertRaisesRegex(ValueError, 'Shauna branches'):
            check_routes(audit, [plan], party, headers)

    def test_route_proposal_keeps_format_and_encodes_items(self):
        route = dict(id=181, role='specialist_route', battle_format='Single', format_flag=1)
        mon = dict(species='Cottonee', ability='Infiltrator', level=6, moves=['Absorb'], item='Oran Berry')
        apply_route_proposal([route], dict(id=181, pokemon=[mon]))
        self.assertEqual(route['format_flag'], 3)
        with self.assertRaises(ValueError):
            apply_route_proposal([route], dict(id=181, pokemon=[mon], battle_format='Double'))
        with self.assertRaises(ValueError):
            apply_route_proposal([route], dict(id=181, pokemon=[dict(mon, moves=['Absorb'] * 2)]))
        for invalid in (dict(item=[]), dict(shiny='false'), dict(ivs=-1), dict(form=True)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                apply_route_proposal([route], dict(id=181, pokemon=[dict(mon, **invalid)]))

    def test_challenge_edit_isolated_from_normal_and_script(self):
        rows = json.loads((Path(VOL2_DATA_DIR) / 'trainers_routes.json').read_text())['trainers']
        molly = next(r for r in rows if r['id'] == 181)
        original = json.dumps(molly['pokemon'])
        proposal = dict(id=181, mode='Challenge', pokemon=challenge_team(molly)['pokemon'])
        for mon in proposal['pokemon']:
            if not mon['item']:
                del mon['item']
        proposal['pokemon'][0]['item'] = 'Cheri Berry'
        apply_route_proposal(rows, proposal)
        self.assertEqual(challenge_team(molly)['pokemon'][0]['item'], 'Cheri Berry')
        self.assertEqual(json.dumps(molly['pokemon']), original)
        proposal['pokemon'][0]['level'] += 1
        with self.assertRaisesRegex(ValueError, 'share a roster'):
            apply_route_proposal(rows, proposal)

    def test_double_quota_and_opening_abilities(self):
        def rows(name, field):
            return json.loads((Path(VOL2_DATA_DIR) / (name + '.json')).read_text())[field]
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
        lut = SimpleNamespace(species_names=names, rom_species=names.index, item_id=lambda _: 7)
        trainers = {41: dict(pokemon=[dict(species='Gardevoir', item='Gardevoirite'), dict(species='Metagross')])}
        spec = dict(key='test', normal_tid=41, gimmick='', strategies=[])
        def verify(signature):
            validate_battle_advice(spec, dict(signature=signature), trainers, lut, {(0, 7): 1},
                                   {61: dict(mid=261, move='Will-O-Wisp')}, lambda rom_species, mid: rom_species == 3)
        verify('Mega Gardevoir')
        with self.assertRaisesRegex(ValueError, 'unavailable Megas'):
            verify('Tough Claws Mega Metagross')
        spec['strategies'] = [('Burn', 'Togekiss (Route 14) or Jellicent with TM61 Will-O-Wisp.', '')]
        with self.assertRaisesRegex(ValueError, 'Togekiss cannot learn'):
            verify('Mega Gardevoir')

    def test_strategy_card_caps_rejects_over_cap_evolutions(self):
        dex = [
            {'n': 'Lillipup', 'f': 0, 'ev': ['Lv 16 → Herdier']},
            {'n': 'Herdier', 'f': 0, 'ev': ['Evolves from Lillipup', 'Lv 32 → Stoutland']},
            {'n': 'Rookidee', 'f': 0, 'ev': ['Lv 18 → Corvisquire']},
        ]
        bad_html = (
            '<div id="boss-cheren">Training target Lv 13'
            '<div class="sol-plan-card"><span class="sol-name">Herdier</span></div></div>'
        )
        with self.assertRaisesRegex(ValueError, 'boss-cheren.*Herdier.*Lv 13'):
            validate_strategy_card_caps(bad_html, dex, [])
        good_html = (
            '<div id="boss-cheren">Training target Lv 13'
            '<div class="sol-plan-card"><span class="sol-name">Rookidee</span></div></div>'
        )
        validate_strategy_card_caps(good_html, dex, [])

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
        from tools.unwritten.base_lib import facility_progress, souvenir_descriptions, SOUVENIRS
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

    def test_ability_item_conflicts(self):
        for ability, item in [('Sturdy', 'Focus Sash'), ('Levitate', 'Air Balloon'),
                              ('No Guard', 'Wide Lens'), ('Limber', 'Cheri Berry'),
                              ('Klutz', 'Leftovers'), ('Water Veil', 'Flame Orb'),
                              ('Immunity', 'Toxic Orb')]:
            with self.subTest(ability=ability, item=item):
                self.assertTrue(ability_item_issue(ability, item, []))

    def test_compatible_ability_items(self):
        for ability, item, moves in [('Sturdy', 'Leftovers', []), ('Sturdy', None, []),
                                     ('Levitate', 'Focus Sash', []), ('Limber', 'Lum Berry', []),
                                     ('Poison Heal', 'Toxic Orb', []), ('Magic Guard', 'Life Orb', []),
                                     ('Klutz', 'Choice Scarf', ['Switcheroo']),
                                     ('Water Veil', 'Flame Orb', ['Trick'])]:
            with self.subTest(ability=ability, item=item):
                self.assertIsNone(ability_item_issue(ability, item, moves))

    def test_item_purpose(self):
        self.assertTrue(item_issue('powerherb', {'skydrop'}))
        self.assertIsNone(item_issue('powerherb', {'meteorbeam'}))
        self.assertTrue(item_issue('lightclay', {'recover'}))
        self.assertIsNone(item_issue('lightclay', {'reflect'}))

    def test_tactical_advice_rejects_stale_claims(self):
        trainers = {t['id']: t['pokemon'] for f in ('unova', 'johto', 'routes')
                    for t in json.loads((Path(VOL2_DATA_DIR) / f'trainers_{f}.json').read_text())['trainers']}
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
        policy = json.loads((Path(VOL2_DATA_DIR) / 'balance_policy.json').read_text())
        base = dict(source='enc_107/winter/grass', species='Vulpix:1', pct=1,
                    split=4, catch_rate=60, levels=[25, 27], cap=35)
        alt = dict(base, source='enc_108/winter/grass', pct=10, p90_rolls=22)
        for delta in ({}, {'species': 'Vulpix'}, {'split': 5}, {'levels': [36, 40]},
                      {'source': 'enc_108/summer/grass'}):
            with self.subTest(delta=delta):
                audit = Audit(policy, None, None, None, None)
                audit.rows['9d'] = [base, {**alt, **delta}]
                audit.recruitment()
                self.assertEqual(len(audit.report['warnings']), int(bool(delta)))
                self.assertEqual(len(audit.report['resolutions']), int(not delta))

    def test_evolution_hints_match_stock_and_pickups(self):
        from tools.guide.export_guide_extras import evolution_item_hints

        root = Path(__file__).resolve().parents[2]
        published = json.loads((root / 'web/public/extras/wild_held.json').read_text())['evoItems']
        expected = {k: list(v) for k, v in evolution_item_hints().items()}
        self.assertEqual(published, expected)
        self.assertIn('Driftveil City Mart (shop, split 4)', published['whippeddream'][1])
        self.assertIn('Chargestone Cave (pickup, split 5)', published['electirizer'][1])

    def test_invalid_threshold(self):
        policy = json.loads((Path(VOL2_DATA_DIR) / 'balance_policy.json').read_text())
        for key, value in [('setup_band_pct', [35, 30]), ('common_pct', 101), ('replacement_gap', -1)]:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                Audit({**policy, key: value}, None, None, None, None)

    def test_opponent_groups_and_progression(self):
        rows = json.loads((Path(VOL2_DATA_DIR) / 'curriculum.json').read_text())['milestones']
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
                self.assertEqual(limits['Challenge'][index], 72 + 2 * index)
        for tid, level in [(376, 41), (497, 57), (348, 57), (344, 57), (345, 57), (38, 62), (1083, 70), (1235, 80), (1260, 87), (1243, 90), (834, 95)]:
            self.assertEqual(ceilings(by_id[tid])['Normal'], [level])

        for tid, level in [(376, 41), (497, 57), (348, 57)]:
            self.assertEqual(ceilings(by_id[tid])['Challenge'], [level])

    def test_clerk_contracts(self):
        shops = json.loads((Path(VOL2_DATA_DIR) / 'economy_marts.json').read_text())['marts']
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
