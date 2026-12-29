"""Review combinations in authored trainer parties without building a ROM."""
import argparse
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

from research.scripts.synergy_and_story_study import HAZARD_MOVES, PIVOT_MOVES, SCREEN_MOVES, SETUP_MOVES
from tools.unwritten.base_lib import ability_item_issue, challenge_team, item_issue, norm_key
from tools.unwritten.base_preparation import ALLY_ONLY, TAG_PARTNERS, TRICK_ROOM_SPEED_CEILING

DATA = Path(__file__).resolve().parents[2] / "data"


TAG_TRAINERS = set(TAG_PARTNERS) | set(TAG_PARTNERS.values())
# A form with no published Speed cannot establish a Trick Room payoff here.
SLOW = {(p['species'], p.get('form', 0))
        for p in json.loads((DATA / 'unwritten/base/balance_species.json').read_text())['species']
        if 'spe' in p and p['spe'] <= TRICK_ROOM_SPEED_CEILING}


def set_issues(trainer):
    species = [mon['species'] for mon in trainer['pokemon']]
    if len(set(species)) != len(species):
        yield f"duplicate species in {species}"
    for mon in trainer['pokemon']:
        moves = set(mon['moves'])
        item = mon.get('item') or ''
        ability = mon.get('ability') or ''
        reason = (ability_item_issue(ability, item, moves)
                  or item_issue(norm_key(item), set(map(norm_key, moves))))
        if reason:
            yield f"{mon['species']} holding {item} – {reason}"
        if trainer['battle_format'] == 'Single' and trainer['id'] not in TAG_TRAINERS:
            for move in sorted(moves & ALLY_ONLY):
                yield f"{mon['species']} needs a partner for {move}"


# Opposing Trainers the scripts send out together (field commands 0x85 and 0x86).
OPPOSING_PAIRS = (
    (342, 356), (374, 375), (376, 377), (494, 495), (494, 496), (495, 496), (704, 705), (732, 733), (347, 797),
    (798, 799), (835, 836), (844, 845), (846, 847), (1114, 1115), (1116, 1117), (1121, 1122), (1181, 1182),
    (1245, 1246), (1247, 1248), (1249, 1250),
)


def odd_double(trainer, partner=None):
    """One side of a Double Battle needs an even total. A pair of Trainers shares that total."""
    size = len(trainer['pokemon']) + (len(partner['pokemon']) if partner else 0)
    double = partner is not None or str(trainer.get('battle_format', 'Single')).lower() == 'double'
    return double and size % 2 == 1


def odd_doubles(trainers):
    """Every Double Battle whose opposing side ends with one Pokémon on its own."""
    solo = [(t,) for t in trainers.values()]
    pairs = [(trainers[a], trainers[b]) for a, b in OPPOSING_PAIRS if a in trainers and b in trainers]
    issues = []
    for side in solo + pairs:
        if odd_double(*side):
            names = ' and '.join(f"tr_{t['id']} {t['name']}" for t in side)
            issues.append(f"{names}: {sum(len(t['pokemon']) for t in side)} Pokémon in a Double Battle")
    return issues


def combinations_for(trainer):
    """Return possible plays in party order. Never assume the AI takes a particular turn."""
    party = trainer['pokemon']
    moves = [set(p['moves']) for p in party]
    plays = set()
    for mon, kit in zip(party, moves):
        if mon.get('ability') == 'Sniper' and mon.get('item') == 'Scope Lens' and 'Focus Energy' in kit:
            plays.add('Sniper with Focus Energy and Scope Lens')
        if mon.get('ability') == 'Cloud Nine' and 'Haze' in kit:
            plays.add('Cloud Nine with Haze')
        if mon.get('ability') == 'Zero to Hero' and 'Flip Turn' in kit and len(party) > 1:
            plays.add('Zero to Hero with Flip Turn')
    if trainer['battle_format'] == 'Double' and len(party) >= 2:
        for i, j in ((0, 1), (1, 0)):
            if 'Helping Hand' in moves[i] and moves[j] & {'Sludge Bomb', 'Venoshock'}:
                plays.add('Helping Hand beside Sludge Bomb or Venoshock')
            if 'Helping Hand' in moves[i] and moves[j] & {'Rock Slide', 'Stone Edge'}:
                plays.add('Helping Hand beside Rock Slide or Stone Edge')
            if 'Wide Guard' in moves[i] and party[j].get('ability') == 'Drizzle':
                plays.add('Wide Guard beside Drizzle')
            if 'Wide Guard' in moves[i] and moves[j] & {'Hyper Voice', 'Dazzling Gleam'}:
                plays.add('Wide Guard beside Hyper Voice or Dazzling Gleam')
        return plays
    if trainer['battle_format'] != 'Single' or trainer.get('id') in TAG_TRAINERS:
        return plays
    for i, j in combinations(range(len(party)), 2):
        lead, follow = moves[i], moves[j]
        if lead & HAZARD_MOVES and follow & {'Whirlwind', 'Roar', 'Dragon Tail', 'Circle Throw'}:
            plays.add('hazards before forced switching')
        if 'Trick Room' in lead and (party[j]['species'], party[j].get('form', 0)) in SLOW:
            plays.add('Trick Room before a slow teammate')
        if lead & SCREEN_MOVES and follow & SETUP_MOVES:
            plays.add('screen before setup')
        if lead & PIVOT_MOVES and follow & SETUP_MOVES:
            plays.add('pivot before setup')
        if lead & PIVOT_MOVES and party[i].get('ability') == 'Intimidate' and party[j].get('ability') == 'Moxie':
            plays.add('Intimidate pivot into Moxie')
        if party[i].get('ability') == 'Drizzle' and 'Hurricane' in follow:
            plays.add('rain before Hurricane')
        if party[i].get('ability') == 'Snow Warning' and party[j].get('ability') == 'Slush Rush':
            plays.add('snow before Slush Rush')
        if lead & {'Thunder Wave', 'Will-O-Wisp', 'Toxic', 'Nuzzle'} and 'Hex' in follow:
            plays.add('status before Hex')
    return plays


# Protect the interaction, leaving species, coverage and unrelated slots open to changes.
BOTH = {
    261: 'hazards before forced switching',
    291: 'Helping Hand beside Sludge Bomb or Venoshock',
    355: 'Cloud Nine with Haze',
    497: 'snow before Slush Rush',
    1039: 'rain before Hurricane',
    1055: 'pivot before setup',
    1060: 'screen before setup',
    1065: 'Zero to Hero with Flip Turn',
    1074: 'Helping Hand beside Rock Slide or Stone Edge',
    1263: 'hazards before forced switching',
    1265: 'Wide Guard beside Hyper Voice or Dazzling Gleam',
}
VOLUME_II = {
    329: 'screen before setup',
    350: 'Sniper with Focus Energy and Scope Lens',
    671: 'Trick Room before a slow teammate',
    1012: 'Trick Room before a slow teammate',
    858: 'Wide Guard beside Drizzle',
    1027: 'status before Hex',
}
UNWRITTEN = {
    154: 'Intimidate pivot into Moxie',
    1112: 'screen before setup',
}


def review(trainers, required, additions=None):
    counts = Counter()
    errors = []
    for tid in sorted(required.keys() - trainers.keys()):
        errors.append(f'tr_{tid} is missing')
    for tid, trainer in trainers.items():
        teams = [trainer]
        if trainer.get('challenge'):
            teams.append(challenge_team(trainer))
        if additions and tid in additions:
            teams.append(dict(trainer, mode='Challenge', pokemon=additions[tid]))
        for team in teams:
            name = f"tr_{tid} {team['name']} ({team['mode']})"
            errors.extend(f'{name} – {issue}' for issue in set_issues(team))
            plays = combinations_for(team)
            counts.update(plays)
            if tid in required and required[tid] not in plays:
                errors.append(f'{name} needs {required[tid]}')
    return counts, errors


def challenge_roster(boss):
    """Act I's Challenge party. The extra member goes in before the ace, and replaces one on a full team."""
    extra = boss['challenge_addition']
    roster = [m for m in boss['roster'] if m['species_name'] != extra.get('replaces')]
    return [*roster[:-1], extra, roster[-1]]


def opening_teams():
    """Act I uses BW1 IDs."""
    def member(mon):
        return dict(species=mon['species_name'], item=mon['item_name'], moves=mon['move_names'])

    normal, additions = {}, {}
    for boss in json.loads((DATA / 'unwritten/bw1_trainers.json').read_text())['boss_overrides']:
        tid = boss['bw1_trainer_id']
        normal[tid] = dict(id=f'bw1_{tid}', name=boss['name'], battle_format='Single',
                           mode='Normal', pokemon=[member(m) for m in boss['roster']])
        if boss.get('challenge_addition'):
            additions[tid] = [member(m) for m in challenge_roster(boss)]
    return normal, additions


def audit(volume=None):
    failures = []

    def check(label, trainers, plans):
        counts, errors = review(trainers, BOTH | plans)
        print(f'{label} · {len(trainers)} trainers plus Challenge variants')
        for play, count in sorted(counts.items()):
            print(f'  {count:4}  {play}')
        failures.extend(f'{label} {error}' for error in errors)

    if volume in (None, 'vol2'):
        base = {t['id']: t for region in ('unova', 'johto', 'routes')
                for t in json.loads((DATA / 'unwritten' / 'base' / f'trainers_{region}.json').read_text())['trainers']
                if t['role'] != 'unused_placeholder'}
        check('Unwritten base', base, VOLUME_II)
    if volume in (None, 'unwritten'):
        from tools.unwritten.teams import campaign_trainers

        check('Unwritten', campaign_trainers(), UNWRITTEN)
        normal, additions = opening_teams()
        opening_plans = {23: 'status before Hex', 566: 'screen before setup'}
        print(f'Unwritten Act I · {len(normal)} handcrafted teams plus {len(additions)} Challenge variants')
        _, errors = review(normal, opening_plans, additions)
        failures.extend(f'Unwritten Act I {error}' for error in errors)
    if failures:
        raise ValueError('\n'.join(failures))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--volume', choices=('vol2', 'unwritten'))
    audit(parser.parse_args().volume)
