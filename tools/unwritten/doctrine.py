#!/usr/bin/env python3
"""Run Vol. II's doctrine validator over Unwritten's three acts.

Unwritten shares Vol. II's Pokémon, moves, items and maps, so the same code judges both volumes. Two passes cover
what Unwritten changes. The first replaces Vol. II's teams and wild tables with Act II's. The second borrows route
slots to hold every authored Act I and Act III team, and keeps only the laws that judge one team at a time.
`validate_unwritten_trilogy.py` owns the laws whose meaning changes across three acts. See docs/unwritten/DOCTRINE.md.
"""
import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.unwritten import validate_base  # noqa: E402
from tools.unwritten.team_design import challenge_roster  # noqa: E402
from tools.unwritten import validate_unwritten_trilogy as trilogy  # noqa: E402

DATA = ROOT / 'data/unwritten'

METHODS = {
    'grass': 'grass_slots', 'dark_grass': 'dark_grass_slots', 'shimmering_grass': 'rustling_slots',
    'surf': 'surf_slots', 'rippling_surf': 'rippling_surf_slots',
    'super_rod': 'super_rod_slots', 'rippling_rod': 'rippling_rod_slots',
}

# Judged across the trilogy instead, where a species or a lesson may belong to another act.
CONVERTED = (
    'Law 11', 'Law 10c Zero-Grind Grotto', 'Law 10c Wild Starters', 'Law 10c Seasonal Starters',
    'Law 13', 'Law 17 Route Pacing',
)
# Laws that judge one team, wherever and whenever the player meets it.
TEAM_LAWS = ('trainers', 'Law 7a-i Trainer', 'Law 7b-iii Trainer', 'Law 14', 'ROM-Wide Law 14', 'ROM-Wide Law 15', 'Law 15')


def load(name):
    return json.loads((DATA / f'{name}.json').read_text(encoding='utf-8'))


def tag(error):
    return re.match(r'\[([^]]*)', error)[1] if error.startswith('[') else ''


def wild_slots(route):
    return {method: [
        {'species': slot['name'], 'min': slot['min_lv'], 'max': slot['max_lv'], 'form': int(slot.get('form', 0))}
        for slot in route[key]
    ] for method, key in METHODS.items() if route.get(key)}


def act_two_data():
    from tools.unwritten.teams import campaign_trainers

    teams = campaign_trainers()
    # Act III rebuilds these for a fresh start. Leave Vol. II's versions here and judge the new ones as teams.
    act_three = load('johto_option_a_trainers')
    rebuilt = {t['id'] for key in ('gym_leaders', 'rivals', 'story_bosses') for t in act_three[key]}
    rebuilt |= {tid for zone in act_three['route_and_gym_zones'] for tid in zone['trainer_ids']}
    overlay = {r['bw2_encounter_id']: wild_slots(r) for r in load('bw2_trilogy_overlay')['routes']
               if 'Act III' not in r['name']}

    def load_json(name, default):
        data = validate_base.load_json(name, default)
        if name.startswith('trainers_'):
            data = {**data, 'trainers': [
                teams[t['id']] if t['id'] in teams and t['id'] not in rebuilt else t for t in data['trainers']]}
        elif name == 'encounters.json':
            data = copy.deepcopy(data)
            for location in data['locations']:
                slots = overlay.get(location['enc_id'], {})
                # The pack writes the same slots into all four seasons.
                location['methods'].update(slots)
                for season in location.get('season_methods', {}).values():
                    for method in slots:
                        season.pop(method, None)
        return data
    return load_json


def authored_teams():
    """Every hand-built Act I and Act III party in the validator's own trainer format."""
    _, abilities = trilogy._load_romfree_battle_metadata()

    def act_one(mon):
        item = mon['item_name']
        return {'species': mon['species_name'], 'level': mon['level'], 'form': mon.get('form', 0),
                'ability_slot': mon['ability_slot'],
                'ability': trilogy._resolve_mon_ability(mon['species_name'], None, mon['ability_slot'], abilities),
                'item': None if item == 'None' else item,
                'moves': [m for m in mon['move_names'] if m]}

    trainers = load('bw1_trainers')
    caps = trainers['bw1_level_caps']
    for boss in trainers['boss_overrides']:
        party = [act_one(m) for m in boss['roster']]
        ace = max(m['level'] for m in party)
        split = next((i for i, cap in enumerate(caps) if ace <= cap + 1), len(caps) - 1)
        yield f"Act I {boss['name']}", 'Normal', split, party
        if boss.get('challenge_addition'):
            yield f"Act I {boss['name']}", 'Challenge', split, [act_one(m) for m in challenge_roster(boss)]
    act_three = load('johto_option_a_trainers')
    for key in ('gym_leaders', 'rivals', 'story_bosses'):
        for entry in act_three[key]:
            split = 0 if entry['cap'] <= 18 else 3
            yield f"Act III {entry['name']}", 'Normal', split, entry['pokemon']
            if entry.get('challenge_pokemon'):
                yield f"Act III {entry['name']}", 'Challenge', split, entry['challenge_pokemon']
    sinnoh_path = DATA / 'sinnoh_trainers.json'
    if sinnoh_path.is_file():
        sinnoh = load('sinnoh_trainers')
        for key in ('gym_leaders', 'team_galactic', 'league', 'rematches'):
            for entry in sinnoh.get(key, ()):
                split = 0 if entry['cap'] <= 18 else 3
                yield f"Sinnoh {entry['name']}", 'Normal', split, entry['pokemon']
                if entry.get('challenge_pokemon'):
                    yield f"Sinnoh {entry['name']}", 'Challenge', split, entry['challenge_pokemon']


def authored_data():
    teams = list(authored_teams())

    def load_json(name, default):
        data = validate_base.load_json(name, default)
        if name == 'trainers_routes.json':
            hosts = iter(t for t in data['trainers'] if t['battle_format'] == 'Single' and not t.get('challenge'))
            guests = {}
            for label, mode, split, party in teams:
                host = next(hosts)
                guests[host['id']] = {**host, 'name': label, 'mode': mode, 'split': split, 'role': 'postgame_boss',
                                      'format_flag': 3, 'pokemon': party}
            data = {**data, 'trainers': [guests.get(t['id'], t) for t in data['trainers']]}
            load_json.guests = guests
        return data
    return load_json


def validate():
    errors, _ = validate_base.validate_all(load_json=act_two_data(), preparation=False)
    from tools.unwritten.export_unwritten_guide_data import _sync_act3_parties_from_rom

    found = trilogy.validate_all()
    _sync_act3_parties_from_rom(check=True)
    found += [f'Act II {e}' for e in errors if not tag(e).startswith(CONVERTED)]
    hosted = authored_data()
    errors, _ = validate_base.validate_all(load_json=hosted, preparation=False)
    for error in errors:
        tid = re.search(r'tr_(\d+)', error)
        guest = hosted.guests.get(int(tid[1])) if tid else None
        # The borrowed slots upset Vol. II's own pacing and reviews. Only the guests are on trial here.
        # Unwritten's own caps replace Vol. II's, and the trilogy validator checks them.
        if guest and tag(error).startswith(TEAM_LAWS) and tag(error) != 'Law 15a Story Cap':
            found.append(f"{guest['name']} ({guest['mode']}) {error}")
    return found


def main():
    errors = validate()
    for error in errors:
        print(f'[FAIL] {error}')
    if errors:
        print(f'{len(errors)} Unwritten doctrine violation(s)')
        return 1
    print(f'[PASS] Vol. II doctrine holds for Act II, the postgame and {len(list(authored_teams()))} authored teams')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
