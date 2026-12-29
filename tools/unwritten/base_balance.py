"""Research-derived checks on the validator's patched, in-memory Vol. II tables."""
from __future__ import annotations

import math
import re
import struct
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations

from tools.unwritten.base_matchups import check_battle_facts, check_campaign, check_variants, check_matchups
from tools.unwritten.base_preparation import TRICK_ROOM_SPEED_CEILING, league_party, ACT_II, capture_moves, JOHTO_CORE, INDIGO, branch_orders, ALLY_ONLY, SEASONS, access, area_counts, battles, campaign_wallet, ceilings, feasible_party, recovery_budget, training_ledger
from research.scripts.ingest_nds_roms import ENC_SLOTS
from research.scripts.synergy_and_story_study import (
    DOUBLES_SUPPORT, HAZARD_MOVES, PIVOT_MOVES, SCREEN_MOVES, SETUP_MOVES,
    STATUS_MOVES, WEATHER_ABILS, WEATHER_MOVES,
)
from tools.guide.guide_content import SCRIPTED_ENCOUNTERS
from tools.unwritten.base_lib import (
    CHARGE, TYPES, UNOVA_BADGE_CAPS, W2_ONLY_ENC_IDS, canonical_species_name,
    personal_index_for, norm_key, read_levelup_moves, read_personal,
)

LAWS = (
    '4',
    '9d', '9e', '10a', '10e', '10f',
    '12d', '12e', '13d', '13e', '13f',
    '15b-ii', '15d', '15e', '15f', '18a', '18b', '18c', '19a', '19b',
    '20a', '20b', '21', '22', '23b',
)
DROP = set('shellsmash closecombat overheat dracometeor leafstorm superpower vcreate '
           'hammerarm icehammer makeitrain headlongrush armorCannon psychoboost spinout'.lower().split())


def first_encounter_odds(pools, free_capsules):
    """One ordinary grass roll per named area. Assume equally likely normal slots."""
    result = {}
    for key in ('species', 'exact', 'functional'):
        best = Counter()
        for (area, _), odds in pools.items():
            best[area] = max(best[area], odds[key])
        result[key] = round(1 - math.prod(1 - pct / 100 for pct in best.values()), 4)
    # A single free switch is sufficient for one eligible catch, never a whole team.
    result['with_free_capsule'] = result['species'] if free_capsules else result['exact']
    return result


def reward_kind(text):
    # Guide event rewards include progression flags and repeatable services.
    for kind, pattern in (
        ('machine', r'\b(?:TM|HM)\d+\b'),
        ('access', r'^🔓|Points Trail|Summons Ho-Oh'),
        ('training', r'\bEXP\b|Multi-Battle Practice|High-Level Johto Warm-Up|Held Berry lesson'),
        ('collectible', r'Costume|Lumiose Galette'),
        ('equipment', r'Exp\. Share|Gardevoirite|Charizardite G|Crabominite'),
        ('gift', r'Gift Tyrogue'),
    ):
        if re.search(pattern, text):
            return kind
    return None


def search_cost(pct):
    """Independent rolls within this specific method, not overworld steps."""
    p = pct / 100
    return {'mean_rolls': round(1 / p, 2),
            'p90_rolls': 1 if p == 1 else math.ceil(math.log(.1) / math.log1p(-p))}


def independent_count(answers, supply):
    """One slot per family. Consumables compete, reusable TMs do not."""
    for size in range(len(answers), 0, -1):
        for group in combinations(answers, size):
            if len({a['family'] for a in group}) != size:
                continue
            need = Counter(i for a in group for i in a['limited'])
            if all(n <= supply.get(i, 0) for i, n in need.items()):
                return size
    return 0


@dataclass(frozen=True)
class Catch:
    eid: int
    season: str
    method: str
    split: int
    rom_species: int
    form: int
    idx: int
    pct: int
    low: int
    high: int


def pools(locations, tables, personal):
    for loc in locations:
        eid = loc['enc_id']
        if eid in W2_ONLY_ENC_IDS:
            continue
        data = tables.files[eid]
        for block in range(len(data) // 232):
            base = block * 232
            season = SEASONS[block] if len(data) == 928 else 'all'
            for rate, (method, offset, _, weights) in enumerate(ENC_SLOTS):
                if not data[base + rate]:
                    continue
                unlock = 9 if method.endswith('rod') else 5 if method.endswith('surf') else 0
                split = max(unlock, loc['split'] if loc.get('split') is not None else 9)
                slots = defaultdict(list)
                for k, weight in enumerate(weights):
                    word, lo, hi = struct.unpack_from('<HBB', data, base + offset + 4*k)
                    if word & 2047:
                        slots[word & 2047, word >> 11].append((weight, lo, hi))
                group = []
                for (rom_species, form), rows in slots.items():
                    group.append(Catch(eid, season, method, split, rom_species, form,
                                       personal_index_for(personal, rom_species, form),
                                       sum(r[0] for r in rows), min(r[1] for r in rows),
                                       max(r[2] for r in rows)))
                if group:
                    yield group


def tags_for_team(mon, ability, moves, personal):
    names = set(mon['moves'])
    keys = set(map(norm_key, names))
    tags = {norm_key(ability), norm_key(mon.get('item') or '')} | keys
    for name, group in [('setup', SETUP_MOVES), ('pivot', PIVOT_MOVES), ('hazards', HAZARD_MOVES),
                        ('status', STATUS_MOVES), ('screens', SCREEN_MOVES), ('weather', WEATHER_MOVES),
                        ('ally_support', DOUBLES_SUPPORT)]:
        if names & group:
            tags.add(name)
    if ability in WEATHER_ABILS:
        tags.add('weather')
    if any(m[2] and 0 < m[6] < 128 for m in moves):
        tags.add('priority')
    for move in moves:
        if move[2]:
            tags.add('hit_' + TYPES[move[0]].lower())
            tags.add('physical' if move[2] == 1 else 'special')
    if keys & CHARGE and 'powerherb' in tags:
        tags.add('accelerated')
    if personal['spe'] <= TRICK_ROOM_SPEED_CEILING:
        tags.add('slow')
    if keys & {'recover', 'roost', 'slackoff', 'synthesis', 'moonlight', 'rest', 'wish', 'softboiled'}:
        tags.add('recovery')
    if any(k.endswith(('terrain', 'surge')) for k in tags):
        tags.add('terrain')
    return tags


# A primary mechanism and a plausible payoff. Additional interactions are
# measured independently of the declared plan, including on Challenge teams.
PLANS = {
    'poison': ('toxicspikes toxicdebris toxic poisonpoint', 'venoshock hex'),
    'hex': ('status toxicspikes', 'hex'),
    'setup': ('setup', 'physical special bodypress'),
    'pivot': ('pivot', 'physical special'),
    'hazards': ('hazards toxicdebris stoneaxe', 'pivot roar whirlwind physical special'),
    'sand': ('sandstream sandstorm', 'sandrush sandforce sandveil'),
    'rain': ('drizzle raindance', 'swiftswim hurricane thunder hit_water dryskin raindish'),
    'sun': ('drought sunnyday charizarditey', 'hit_fire chlorophyll solarpower solarbeam'),
    'snow': ('snowwarning hail snowscape', 'auroraveil slushrush blizzard icebody'),
    'screens': ('screens', 'setup physical special'),
    'terrain': ('terrain', 'hit_electric expandingforce grassyglide'),
    'tailwind': ('tailwind', 'physical special'),
    'trickroom': ('trickroom', 'slow'),
    'disruption': ('status knockoff encore taunt poisonfang', 'physical special'),
    'defense': ('roost irondefense recovery', 'bodypress physical'),
    'mixed': ('physical', 'special'),
    'priority': ('priority', 'physical special'),
    **{t: ('hit_' + t, 'hit_' + t) for t in ('dragon', 'electric', 'fighting', 'rock', 'fairy')},
}


# Resistances, weaknesses and immunities for attacking priority types.
# Multipliers combine across both types, e.g. Flying/Steel takes neutral Fighting.
PRIORITY_TYPES = {
    'Normal': ('rock steel', '', 'ghost'),
    'Fighting': ('poison flying psychic bug fairy', 'normal rock steel ice dark', 'ghost'),
    'Bug': ('fighting flying poison ghost steel fire fairy', 'grass psychic dark', ''),
    'Dark': ('fighting dark fairy', 'psychic ghost', ''),
    'Ghost': ('dark', 'psychic ghost', 'normal'),
    'Water': ('water grass dragon', 'ground rock fire', ''),
    'Steel': ('steel fire water electric', 'rock ice fairy', ''),
    'Ice': ('steel fire water ice', 'flying ground grass dragon', ''),
}


def priority_defense(kind, physical, tools):
    resist, weak, immune = (set(s.split()) for s in PRIORITY_TYPES[kind])
    if tools & immune or (kind == 'Water' and tools & {'waterabsorb', 'stormdrain', 'dryskin'}):
        return 'immune'
    if len(tools & resist) > len(tools & weak):
        return 'resist'
    if tools & {'queenlymajesty', 'dazzling', 'armortail', 'quickguard'}:
        return 'block priority'
    if tools & {'psychicsurge', 'psychicterrain'} and not tools & {'flying', 'levitate'}:
        return 'grounded terrain protection'
    if physical and 'stamina' in tools:
        return 'Defense rises after the hit'
    if physical and 'intimidate' in tools:
        return 'reduce Attack on entry'
    if 'protect' in tools:
        return 'scout one turn'
    return None


def activation_path(plan, team, opening=None):
    """A possible opening sequence, never a prediction of the chosen move."""
    if plan in {'mixed', 'priority', 'dragon', 'electric', 'fighting', 'rock', 'fairy'}:
        return 'composition'
    enables, benefits = [set(s.split()) for s in PLANS[plan]]
    opening = team[:1] if opening is None else opening
    automatic = {'drought', 'drizzle', 'sandstream', 'snowwarning'}
    if plan == 'setup':
        return 'self setup' if any(t & enables and t & benefits for t in team) else 'order dependent'
    if any(t & enables & automatic for t in opening):
        return 'entry'
    if any(t & enables for t in opening):
        return 'lead action'
    if any(t & enables and t & benefits for t in team):
        return 'self setup'
    return 'order dependent'


def team_plan(plan, team, *, solo_phase=False):
    enable, payoff = [set(s.split()) for s in PLANS[plan]]
    starters = [i for i, tags in enumerate(team) if tags & enable]
    finishers = [i for i, tags in enumerate(team) if tags & payoff]
    issues = []
    if not starters:
        issues.append('missing enabler')
    elif not finishers:
        issues.append('missing payoff')
    elif not (solo_phase and len(team) == 1) and not any(i != j for i in starters for j in finishers):
        issues.append('no distinct teammate payoff')
    weathers = [k for k in ('rain', 'sun', 'sand', 'snow')
                if any(t & set(PLANS[k][0].split()) for t in team)]
    if len(weathers) > 1:
        issues.append('competing weather setters')
    return issues


class Audit:
    def __init__(self, policy, lut, personal, growth, family):
        low, high = policy['setup_band_pct']
        if not 0 <= low <= high <= 100:
            raise ValueError('invalid setup_band_pct')
        for group in (policy, policy['income']):
            for key, value in group.items():
                if key != 'setup_band_pct' and key.endswith('_pct') and not 0 <= value <= 100:
                    raise ValueError(f'invalid percentage for {key}')
                if isinstance(value, int) and value < 0:
                    raise ValueError(f'negative {key}')
        self.policy = policy
        self.lut = lut
        self.personal = personal
        self.growth = growth
        self.family = family
        self.report = {'policy': policy, 'warnings': [], 'laws': {k: [] for k in LAWS}}
        self.rows = self.report['laws']
        self.catches = defaultdict(list)
        self.first = {}
        self.grotto = {}
        self.discovery = {}
        self.teams = {}
        self.report['resolutions'] = []

    def resolve(self, law, where, evidence):
        self.report['resolutions'].append(dict(law=law, where=where, evidence=evidence))

    def warn(self, law, where, why):
        self.report['warnings'].append({'law': law, 'where': where, 'reason': why})

    def name(self, rom_species, form=0):
        return canonical_species_name(self.lut.species_names[rom_species]) + (f':{form}' if form else '')

    def item_name(self, iid):
        return self.lut.item_names[iid]

    def exp(self, idx, level, target):
        curve = self.growth.files[self.personal.files[idx][21]]
        def total(lv):
            return struct.unpack_from('<I', curve, 4*lv)[0]
        return max(0, total(target) - total(level))

    def ecology(self, locations, tables, habitats, profiles, snow, heat, winter_areas, stage, caps, training,
                *, candy_split, candy_price, ball_price):
        if self.policy['replacement_team_size'] < 3 or self.policy['independent_families'] < 3:
            raise ValueError('Check at least three simultaneous recruits')
        p = self.policy
        areas = defaultdict(set)
        for tag, ids in habitats['areas'].items():
            for eid in ids:
                areas[eid].add(tag)
        preference = defaultdict(set)
        for tag, names in profiles['preferred'].items():
            if tag not in habitats['areas'] and tag not in ('freshwater', 'marine'):
                raise ValueError(f'unknown habitat {tag}')
            for name in names:
                preference[name].add(tag)
        for name in snow:
            preference[name].add('frozen')
        for name in heat:
            preference[name].add('volcanic')
        for name in ('Magby', 'Magmar', 'Magmortar'):
            preference[name].add('industrial')
        neighbors = defaultdict(set)
        for left, right in habitats['neighbors']:
            if left == right or left not in areas or right not in areas:
                raise ValueError(f'invalid habitat edge {left}/{right}')
            neighbors[left].add(right)
            neighbors[right].add(left)
        ordinary = {}
        for pool in pools(locations, tables, self.personal):
            c = pool[0]
            eid, season, method = c.eid, c.season, c.method
            where = f'enc_{eid}/{season}/{method}'
            tags = areas[eid].copy()
            if not tags:
                raise ValueError(f'missing habitat for enc_{eid}')
            if season == 'winter' and eid in winter_areas:
                tags.add('frozen')
            if 'grass' not in method:
                tags.add('marine' if 'coast' in tags else 'freshwater')
            families, aligned, roles, types = Counter(), set(), set(), set()
            share = known = viable = 0
            cap = UNOVA_BADGE_CAPS[c.split] if c.split < 9 else caps.get(stage(eid), 66)
            for slot in pool:
                name = self.name(slot.rom_species, slot.form)
                root = self.family(slot.rom_species)
                self.catches[eid].append(slot)
                self.first[slot.idx] = min(self.first.get(slot.idx, 99), slot.split)
                self.discovery[root] = min(self.discovery.get(root, 99), slot.split)
                families[root] += slot.pct
                if name in preference:
                    known += slot.pct
                if preference.get(name, set()) & tags:
                    share += slot.pct
                    aligned.add(root)
                allowed = profiles['specialists'].get(name)
                if allowed and tags.isdisjoint(allowed):
                    self.warn('10a', where, f'{name} prefers {allowed}')
                raw = self.personal.files[slot.idx]
                pr = read_personal(raw)
                types.add(tuple(sorted(raw[6:8])))
                if pr['atk'] >= pr['spa']:
                    roles.add('physical')
                if pr['spa'] >= pr['atk']:
                    roles.add('special')
                if pr['hp'] + max(pr['def'], pr['spd']) >= 150:
                    roles.add('bulk')
                if pr['spe'] >= 90:
                    roles.add('speed')
                gap = cap - slot.high
                cost = self.exp(slot.idx, slot.high, cap)
                if slot.low <= cap and gap <= p['replacement_gap']:
                    viable += slot.pct
                record = dict(source=where, split=slot.split, species=name, pct=slot.pct, levels=[slot.low, slot.high],
                              catch_rate=raw[8], cap=cap, exp_from_best_roll=cost, **search_cost(slot.pct))
                self.rows['9d'].append(record)
            self.rows['10a'].append(dict(source=where, tags=sorted(tags), classified_pct=known))
            self.rows['10f'].append(dict(source=where, families=len(families), roles=sorted(roles),
                                         type_pairs=len(types), dominant_pct=max(families.values()),
                                         repeated_family_forms=len(pool)-len(families)))
            if method != 'grass':
                continue
            puzzle = eid == 218 and {self.name(x.rom_species) for x in pool} == {'Unown'}
            if puzzle:
                self.resolve('10f', where, 'Ruins of Alph preserves its dedicated Unown puzzle habitat')
                self.resolve('10e', where, 'One puzzle family is intentional here')
            elif len(roles) < 2 or len(types) < 2:
                self.warn('10f', where, f'limited role or type diversity: {sorted(roles)}, {len(types)} type pairs')
            if not puzzle and (max(families.values()) >= p['dominant_family_pct'] or len(families) < 3):
                self.warn('10f', where, f'{len(families)} families, largest share {max(families.values())}%')
            if not puzzle and (share < p['habitat_share_pct'] or len(aligned) < p['habitat_families']):
                self.warn('10e', where, f'weak habitat identity: {share}% confirmed, {len(aligned)} families')
            if known != 100:
                self.warn('10e', where, f'{100-known}% missing habitat classification')
            ordinary[eid, season] = set(families)
            self.rows['10e'].append(dict(source=where, aligned_pct=share, unknown_pct=100-known,
                                         families=len(aligned), unclassified=sorted(
                                             self.name(x.rom_species, x.form) for x in pool
                                             if self.name(x.rom_species, x.form) not in preference)))
            self.rows['9e'].append(dict(source=where, cap=cap, near_cap_pct=viable,
                                         segment_training_estimate=training.get(c.split)))
            if not viable and puzzle:
                self.resolve('9e', where, 'Unown puzzle room, excluded from party recruitment')
            elif not viable:
                # At high caps even the local Law 9c limit (20 in
                # peaceful Johto) can leave a gap. Price an actual catch-up route.
                distinct = {}
                for recruit in sorted(pool, key=lambda x: (-x.low, -x.pct)):
                    if recruit.pct >= p['common_pct']:
                        distinct.setdefault(self.family(recruit.rom_species), recruit)
                picks = list(distinct.values())[:p['replacement_team_size']]
                cost = sum(candy_price * max(0, cap - x.low) for x in picks)
                total = cost + len(picks) * ball_price * p['capture_balls']
                if (len(picks) == p['replacement_team_size'] and c.split >= candy_split
                        and candy_price > 0 and total <= self.budget[c.split]):
                    self.resolve('9e', where, dict(recruits=[self.name(x.rom_species, x.form) for x in picks],
                                 from_levels=[x.low for x in picks], target=cap, candy_cost=cost,
                                 team_cost=total, budget=self.budget[c.split]))
                else:
                    self.warn('9e', where, f'no affordable replacement party ({len(picks)} lines, ₽{total})')
        self.recruitment()
        for (eid, season), roots in ordinary.items():
            if season not in ('all', 'spring') and (eid, 'spring') in ordinary:
                base = ordinary[eid, 'spring']
                retained = round(100 * len(roots & base) / len(base), 1)
                self.rows['10e'].append(dict(area=eid, season=season, retained_pct=retained))
                if retained < p['season_retention_pct']:
                    self.warn('10e', f'enc_{eid}/{season}', f'{retained}% of spring families retained')
            shared = set()
            for other in sorted(neighbors[eid]):
                for s in (SEASONS if season == 'all' else [season]):
                    alt = ordinary.get((other, s), ordinary.get((other, 'all')))
                    if not alt:
                        continue
                    shared.update(alt)
                    if eid < other and (season != 'all' or (other, 'all') not in ordinary or s == 'spring'):
                        pct = round(100*len(roots & alt)/len(roots | alt), 1)
                        self.rows['10e'].append(dict(edge=[eid, other], season=s, overlap_pct=pct))
                        if pct >= p['neighbor_overlap_pct']:
                            self.warn('10e', f'{eid}/{other}/{s}', f'{pct}% family overlap')
            if shared and not roots - shared:
                self.warn('10e', f'enc_{eid}/{season}', 'no family distinct from surveyed neighbors')

    def recruitment(self):
        """A secondary rare slot is safe only with a concrete, timely alternative."""
        floor, low = self.policy['common_pct'], self.policy['low_catch_rate']
        by_form = defaultdict(list)
        for row in self.rows['9d']:
            by_form[row['species']].append(row)
        for name, rows in by_form.items():
            for r in rows:
                if r['pct'] > floor or (r['pct'] == floor and r['catch_rate'] > low):
                    continue
                season = r['source'].split('/')[1]
                candidates = [x for x in rows if x['split'] <= r['split']
                              and x['source'].split('/')[1] in ('all', season)
                              and x['pct'] >= (floor if r['pct'] < floor else 2 * floor)
                              and x['levels'][0] <= r['cap']]
                if candidates:
                    alt = max(candidates, key=lambda x: (x['pct'], x['levels'][1]))
                    self.resolve('9d', r['source'], dict(species=name, alternative=alt['source'],
                                 pct=alt['pct'], split=alt['split'], p90_rolls=alt['p90_rolls']))
                else:
                    self.warn('9d', r['source'], f"{name} at {r['pct']}% with catch rate {r['catch_rate']}")

    def teams_and_income(self, trainers, routes, headers, moves, abilities):
        policy = self.policy['income']
        trials = policy['opening_trials']
        pupils = {tid for pair in trials for tid in pair}
        route_ids = {tr['id'] for tr in routes if tr['role'] != 'unused_placeholder'} - pupils - set(policy['partner_ids'])
        branches = policy['alternative_groups']
        alternatives = {tid for group in branches for tid in group}
        route_ids -= alternatives
        route_exp = Counter()
        self.report['pacing'] = []
        cohorts = defaultdict(list)
        for tr in routes:
            if tr['id'] in route_ids:
                cohorts[tr['split'], tr['role']].append(tr)
        for (stage, role), group in sorted(cohorts.items()):
            mons = [mon for t in group for mon in t['pokemon']]
            self.report['pacing'].append(dict(split=stage, role=role, trainers=len(group),
                mean_size=round(len(mons)/len(group), 2),
                held_pct=round(100*sum(bool(m.get('item')) for m in mons)/len(mons), 1),
                setup_pct=round(100*sum(bool(SETUP_MOVES.intersection(m['moves'])) for m in mons)/len(mons), 1)))
        pupil_exp = Counter()
        guaranteed, optional, training = Counter(), Counter(), Counter()
        self.report['overworld_pacing'] = {}
        for area, ids in sorted(self.routes.items()):
            active = sorted(ids & route_ids)
            if not active:
                continue
            slots = [p for t in active for p in trainers[t]['pokemon']]
            self.report['overworld_pacing'][area] = dict(
                trainers=active, battles=len(active), opponents=len(slots),
                held_items=sum(bool(p.get('item')) for p in slots),
                setup_users=sum(bool(SETUP_MOVES.intersection(p['moves'])) for p in slots),
                status_users=sum(bool(STATUS_MOVES.intersection(p['moves'])) for p in slots))
        for tid, tr in trainers.items():
            header = headers.files[tid]
            split = tr['split']
            team = []
            for mon, ability in zip(tr['pokemon'], abilities[tid]):
                idx = personal_index_for(self.personal, self.lut.rom_species(mon['species']), mon.get('form', 0))
                raw = self.personal.files[idx]
                data = [moves.files[self.lut.move_id(m)] for m in mon['moves']]
                tags = tags_for_team(mon, ability, data, read_personal(raw))
                mega = self.mega.get((self.lut.rom_species(mon['species']), self.lut.item_id(mon['item']))) if mon.get('item') else None
                if mega:
                    transformed = self.lut.ability_names[mega['ability_id']]
                    if ability != transformed:
                        tags.add('base_only_' + norm_key(ability))
                    tags.update(tags_for_team(mon, transformed, data, read_personal(self.personal.files[
                        personal_index_for(self.personal, mega['rom_species'], mega['form'])])))
                team.append(tags)
                # Pedro and Serena are available before Cheren. Kimya now
                # contributes to the next badge window, after the east stairs.
                if tid in route_ids or tid in pupils or tid in alternatives or tid in (171, 172):
                    # Gen V trainer EXP reference at equal levels, one participant,
                    # before traded/held bonuses. Optional battles are scenario inputs.
                    base_exp = struct.unpack_from('<H', raw, 34)[0]
                    gain = int(base_exp * mon['level'] * 1.5 / 5) + 1
                    if tid in pupils:
                        pupil_exp[tid] += gain
                    elif tid in alternatives:
                        route_exp[tid] += gain
                    else:
                        training[split] += gain
                item = mon.get('item')
                if not item:
                    continue
                reason = None
                if item == 'White Herb' and not tags & DROP:
                    reason = 'only reactive stat restoration'
                for held, weather in [('Damp Rock', 'rain'), ('Smooth Rock', 'sand'),
                                      ('Icy Rock', 'snow'), ('Heat Rock', 'sun')]:
                    if item == held and not tags & set(PLANS[weather][0].split()):
                        reason = 'holder has no matching weather setter'
                if item == 'Terrain Extender' and 'terrain' not in tags:
                    reason = 'holder has no terrain setter'
                if reason:
                    self.warn('15b-ii', f'tr_{tid}/{mon["species"]}', reason)
                self.rows['15b-ii'].append(dict(trainer=tid, species=mon['species'], item=item,
                                               ability=ability, moves=mon['moves'], review=reason))
            self.teams[tid] = team
            cash = header[17] * tr['pokemon'][-1]['level'] * policy['payout_scale']
            if tid in policy['mandatory_normal_ids']:
                guaranteed[split] += cash
            elif tid in route_ids:
                optional[split] += cash
        for group in branches:
            stage, = {trainers[t]['split'] for t in group}
            optional[stage] += min(headers.files[t][17] * trainers[t]['pokemon'][-1]['level']
                                   * policy['payout_scale'] for t in group)
            training[stage] += min(route_exp[t] for t in group)
        # Two mandatory pupils before Cheren. The rival's starter selects a
        # mutually exclusive pair, so count only the least lucrative pair.
        training[0] += min(sum(pupil_exp[t] for t in pair) for pair in trials)
        opening = min(sum(headers.files[t][17] * trainers[t]['pokemon'][-1]['level']
                          * policy['payout_scale'] for t in pair) for pair in trials)
        self.budget = {}
        for split in range(10):
            # Only earlier splits count. Never finance a fight with its own reward.
            core = opening + sum(v for k, v in guaranteed.items() if k < split)
            extra = sum(v for k, v in optional.items() if k < split)
            reserve = split * policy['reserve_per_split']
            self.budget[split] = max(0, core + extra * policy['optional_completion_pct']//100 - reserve)
            self.rows['12d'].append(dict(split=split, prior_core=core, prior_route_pool=extra,
                                          reserve=reserve, modeled_budget=self.budget[split]))
        return {s: n * policy['training_share_pct']//100 for s, n in training.items()}

    def hazard_reserves(self, ms, learnsets, ghost, steel, capture):
        """Find independent grass alternatives. Do not assume a Move Reminder."""
        unlocked, extra = access(ms)
        options = {}
        for eid, slots in self.catches.items():
            for c in slots:
                if (c.method != 'grass' or c.season != 'all' or c.high > ms['cap']
                        or (c.split > unlocked and eid not in extra) or c.pct < self.policy['common_pct']
                        or (c.split == 9 and eid >= 137)):
                    continue
                # Use the last four levels at capture plus future level-up moves.
                entries = [(lv, self.lut.move_names[mid]) for mid, lv in struct.iter_unpack('<HH', learnsets.files[c.idx])
                           if 0 < mid < 65535 and lv <= ms['cap']]
                known = [m for lv, m in entries if lv <= c.high][-4:] + [m for lv, m in entries if lv > c.high]
                allowed = {'defog', 'courtchange'}
                if not ghost:
                    allowed.add('rapidspin')
                if not steel:
                    allowed.add('mortalspin')
                move = next((m for m in known if norm_key(m) in allowed), None)
                if move is None:
                    continue
                xp = self.exp(c.idx, c.high, ms['cap'])
                if capture is None or capture > self.budget[ms['split']]:
                    continue
                record = dict(species=self.name(c.rom_species, c.form), source=eid, move=move, pct=c.pct,
                              capture_cost=capture, exp_to_target=xp, levels=[c.low, c.high])
                key = (self.family(c.rom_species), tuple(sorted(self.zones[eid])))
                if key not in options or xp < options[key]['exp_to_target']:
                    options[key] = record
        chosen, families, areas = [], set(), set()
        for (family, area), record in sorted(options.items(), key=lambda row: (row[1]['exp_to_target'], -row[1]['pct'])):
            if family not in families and area not in areas:
                chosen.append(record)
                families.add(family)
                areas.add(area)
                if len(chosen) == 3:
                    break
        return chosen

    def strategy(self, ms, strategy, trainers, headers, answers, stock, learnsets, moves):
        normal = ms['trainer_ids'].get('Normal') or ms['trainer_ids'].get('Normal_R1')
        for mode, ids in battles(ms):
            tid = ids[0]
            plan = strategy['plans'][str(tid if mode.startswith('Phase-') else normal)]
            team = [slot for member in ids for slot in self.teams[member]]
            where = f'{ms["name"]}/{mode}'
            flags = struct.unpack_from('<I', headers.files[tid], 12)[0]
            issues = team_plan(plan, team, solo_phase=mode.startswith('Phase-'))
            if any(not struct.unpack_from('<I', headers.files[i], 12)[0] & 7 for i in ids):
                issues.append('no basic AI scoring flags')
            for issue in issues:
                self.warn('15d', where, f'{plan}: {issue}')
            leads = {'Double': 2, 'Triple': 3}.get(trainers[tid].get('battle_format'), 1)
            opening = [self.teams[i][0] for i in ids] if len(ids) > 1 else team[:leads]
            path = activation_path(plan, team, opening=opening)
            enable, payoff = [set(s.split()) for s in PLANS[plan]]
            enablers = [i + 1 for i, tags in enumerate(team) if tags & enable]
            beneficiaries = [i + 1 for i, tags in enumerate(team) if tags & payoff]
            base_only = [i for i in beneficiaries if all('base_only_' + t in team[i-1]
                                                         for t in team[i-1] & payoff)]
            if path == 'order dependent':
                raise ValueError(f'{where} review order-dependent {plan} plan')
            self.rows['15d'].append(dict(boss=where, trainer=tid, participants=ids,
                                           plan=plan, activation=path, enablers=enablers,
                                           beneficiaries=beneficiaries, pre_mega_only=base_only,
                                           ai_flags=flags, issues=issues))
            kinds = ('setup', 'hazards', 'weather', 'terrain', 'screens', 'pivot', 'status',
                     'tailwind', 'trickroom', 'accelerated', 'priority', 'recovery', 'ally_support')
            self.rows['15e'].append(dict(boss=where, mode=mode, size=len(team),
                                        format='Multi' if len(ids) > 1 else trainers[tid].get('battle_format', 'Single'),
                                        unova_gym=ms['region'] == 'Unova' and ms['category'] == 'gym',
                                        counts={k: sum(k in t for t in team) for k in kinds}))
            foes = [p for t in ids for p in trainers[t]['pokemon']]
            types = set()
            for foe in foes:
                rom_species = self.lut.rom_species(foe['species'])
                mega = self.mega.get((rom_species, self.lut.item_id(foe['item']))) if foe.get('item') else None
                for form in {foe.get('form', 0), mega['form'] if mega else foe.get('form', 0)}:
                    idx = personal_index_for(self.personal, rom_species, form)
                    types.update(TYPES[n] for n in self.personal.files[idx][6:8])
            for threat, rule in strategy['threats'].items():
                triggers = set(map(norm_key, rule['triggers']))
                if not any(t & triggers for t in team):
                    continue
                tools = set(map(norm_key, rule['answers']))
                reserves = []
                if threat == 'hazards':
                    if 'Ghost' in types:
                        tools.discard('rapidspin')
                    if 'Steel' in types:
                        tools.discard('mortalspin')
                    if any(t & {'toxicdebris', 'stoneaxe', 'ceaselessedge'} for t in team):
                        tools.discard('magicbounce')
                if threat == 'paralysis' and not any(t & {'glare', 'stunspore'} for t in team):
                    tools.add('ground')
                counters = [a['species'] for a in answers if not a['unverified'] and tools.intersection(a['tools'])]
                # A grounded Poison switch-in removes Toxic Spikes, but cannot
                # clear Stealth Rock, Sticky Web or ordinary Spikes.
                if threat == 'hazards' and not any(t & (triggers - {'toxicspikes', 'toxicdebris'}) for t in team):
                    counters.extend(a['species'] for a in answers if not a['unverified']
                                    and 'poison' in a['tools'] and 'flying' not in a['tools']
                                    and 'levitate' not in a['tools'] and a['species'] not in counters)
                if threat == 'priority':
                    for foe in foes:
                        for move in foe['moves']:
                            raw = moves.files[self.lut.move_id(move)]
                            if not raw[2] or not 0 < raw[6] < 128:
                                continue
                            kind = TYPES[raw[0]]
                            defense = {a['species']: reason for a in answers if not a['unverified']
                                       and (reason := priority_defense(kind, raw[2] == 1, set(a['tools'])))}
                            swaps = [dict(species=a['species'], **opt) for a in answers if not a['unverified']
                                     for opt in a['options'] if opt['tag'] in tools and opt['tag'] != 'sturdy']
                            reserve = None
                            if not defense and not swaps and kind == 'Normal' and ms['split'] >= 1:
                                if any(c.rom_species == self.lut.rom_species('Magnemite') and c.method == 'grass'
                                       and c.high <= ms['cap'] and c.split <= access(ms)[0]
                                       and TYPES.index('Steel') in self.personal.files[c.idx][6:8] for c in self.catches[46]):
                                    reserve = dict(species='Magnemite', source=46, type='Steel')
                                    defense['Magnemite'] = 'resist Normal only'
                            self.rows['15f'].append(dict(boss=where, threat=threat, foe=foe['species'],
                                move=move, attack_type=kind, counters=list(defense), mitigation=defense,
                                items=[i for i in rule['items'] if kind == 'Fighting' and norm_key(i) in stock],
                                move_options=swaps, reserve=reserve))
                            if not defense and not swaps:
                                self.warn('15f', where, f"no mitigation for {foe['species']} {move}")
                    continue
                # Ground immunities stop Electric Terrain's boosted Electric attacks.
                if threat == 'terrain' and any({'electricsurge', 'electerrain', 'electricterrain'} & t for t in team):
                    counters.extend(a['species'] for a in answers if 'ground' in a['tools'] and a['species'] not in counters)
                reserve = strategy.get('reserves', {}).get(str(normal), {}).get(threat)
                if threat == 'hazards' and ms['split'] >= 2:
                    reserves = self.hazard_reserves(ms, learnsets, 'Ghost' in types, 'Steel' in types,
                                                    answers[0]['capture_scenario'])
                    for candidate in reserves:
                        if candidate['species'] not in counters:
                            counters.append(candidate['species'])
                    if len({r['species'] for r in reserves}) < 2:
                        self.warn('15f', where, 'fewer than two independent hazard removal reserves')
                if reserve:
                    for c in self.catches[reserve['source']]:
                        if (self.name(c.rom_species, c.form) != reserve['species'] or c.method != 'grass'
                                or c.low > ms['cap'] or (c.split > access(ms)[0] and c.eid not in access(ms)[1]) or c.pct < self.policy['common_pct']):
                            continue
                        mon = read_personal(self.personal.files[c.idx])
                        known = read_levelup_moves(learnsets.files[c.idx], max_level=ms['cap'])
                        legal = {norm_key(self.lut.move_names[mid]) for mid in known}
                        legal.update(norm_key(self.lut.ability_names[mon[key]]) for key in ('ability1', 'ability2'))
                        legal.update(norm_key(TYPES[t]) for t in self.personal.files[c.idx][6:8])
                        if norm_key(reserve.get('move') or reserve.get('type') or reserve['ability']) in tools & legal:
                            counters.append(reserve['species'])
                            break
                    else:
                        self.warn('15f', where, f'unverified reserve for {threat}: {reserve}')
                swaps = [dict(species=a['species'], **move) for a in answers if not a['unverified']
                         for move in a['options'] if move['tag'] in tools]
                items = [i for i in rule['items'] if norm_key(i) in stock]
                self.rows['15f'].append(dict(boss=where, threat=threat, counters=counters, items=items,
                                             move_options=swaps, reserve=reserve, reserves=reserves))
                if not counters and not swaps:
                    self.warn('15f', where, f'no documented answer to {threat} among candidates or move options')

    def rewards(self, trainers, shops, prices, items, stones):
        by_name = {norm_key(self.item_name(i)): i for i in shops if i}
        by_name.update({norm_key(s): self.lut.item_id(s) for s, _, _ in stones})
        for chapter, events in SCRIPTED_ENCOUNTERS.items():
            for event in events:
                tids = [t for t in event.get('tids', []) if t in trainers]
                if not tids:
                    continue
                split = min(trainers[t]['split'] for t in tids)
                text = event.get('reward', '')
                location = event.get('loc')
                where = event['title']
                matched = [i for k, i in by_name.items() if len(k) >= 4 and re.search(re.escape(k) + (r'(?!\d)' if k.startswith('tm') else ''), norm_key(text))]
                cheap = [self.item_name(i) for i in matched if shops.get(i, 99) < split
                         and 0 < prices(i) <= self.policy['cheap_reward']]
                kind = reward_kind(text)
                if cheap and not (where == 'Lt. Surge' and cheap == ['Pecha Berry'] and '3× Pecha Berry' in text):
                    self.warn('12e', where, f'earlier cheap shop stock {cheap}')
                if not text or not location:
                    self.warn('12e', where, 'missing reward or return location')
                if cheap and where == 'Lt. Surge' and '3× Pecha Berry' in text:
                    self.resolve('12e', where, 'Three free poison cures before Roxie, usable by three holders')
                if not matched and not kind:
                    self.warn('12e', where, 'review value of non-stock or unclassified reward')
                self.rows['12e'].append(dict(event=where, chapter=chapter, location=location, split=split,
                                             reward=text, purpose=kind or ('item' if matched else None), trainers=tids, prior_cheap=cheap,
                                             peak_level=max(p['level'] for t in tids for p in trainers[t]['pokemon'])))
        for item in items:
            iid = self.lut.item_id(item['new_item'])
            if shops.get(iid, 99) < item['split'] and 0 < prices(iid) <= self.policy['cheap_reward']:
                self.warn('12e', item['zone'], f'{item["new_item"]} already inexpensive in shops')
            self.rows['12e'].append(dict(zone=item['zone'], split=item['split'], item=item['new_item'],
                                         quantity=item['new_qty'], purpose=item['reason'], shop_split=shops.get(iid)))

    def progression(self, edges, forms, level_methods, item_methods, earliest, stones, learnsets, moves, windows):
        # Earliest structural evolution by cap. Conditional methods remain visible
        # instead of assuming friendship, trades or location flags are guaranteed.
        self.paths = defaultdict(list)
        self.arrival = dict(self.first)
        for idx, split in self.grotto.items():
            self.arrival[idx] = min(self.arrival.get(idx, 99), split)
        for child, links in edges.items():
            for parent, method, param in links:
                if method in (5, 7):
                    method, param = 8, self.lut.item_id('Linking Cord')
                elif method == 45:
                    # Toxel packs the form selector above the level byte.
                    method, param = 4, param & 0xff
                self.paths[child].append((parent, method, param))
        edges = self.paths
        item_methods = item_methods | {6, 41, 44}
        changed = True
        while changed:
            changed = False
            for child, links in edges.items():
                for parent, method, param in links:
                    unlock = self.arrival.get(parent, 99)
                    if method in level_methods:
                        unlock = max(unlock, next((i for i, cap in enumerate(UNOVA_BADGE_CAPS)
                                                   if cap >= param), 9))
                    elif method in item_methods:
                        unlock = max(unlock, earliest.get(param, 99))
                    if unlock < self.arrival.get(child, 99):
                        self.arrival[child] = unlock
                        changed = True
        # Intentional delayed power must have a usable parent and a verified
        # level or item exit. Neither a matching name nor a wild final form
        # alone proves a continuous development path.
        verified = {}
        for idx, links in edges.items():
            if idx not in forms:
                continue
            name = self.name(*forms[idx])
            if name not in windows:
                continue
            parent_name, move, requirement, deadline = windows[name]
            if not 1 <= deadline < len(UNOVA_BADGE_CAPS):
                raise ValueError(f'invalid development deadline for {name}')
            mid = self.lut.move_id(move)
            for parent, method, param in links:
                if parent not in forms or self.name(*forms[parent]) != parent_name:
                    continue
                available = self.arrival.get(parent, 99)
                if isinstance(requirement, int):
                    if method not in level_methods or requirement != param:
                        continue
                    gate = next((i for i, cap in enumerate(UNOVA_BADGE_CAPS) if cap >= param), 9)
                else:
                    if method not in item_methods or self.lut.item_id(requirement) != param:
                        continue
                    gate = earliest.get(param, 99)
                if max(available, gate) > deadline:
                    continue
                # Check the intermediate attack before the payoff, or as soon as
                # the parent appears if it evolves immediately by item.
                cap = UNOVA_BADGE_CAPS[max(available, deadline - 1)]
                if (mid in read_levelup_moves(learnsets.files[parent], max_level=cap)
                        and moves.files[mid][2] and moves.files[mid][3] >= 60):
                    verified[name] = dict(parent=parent_name, move=move, at_cap=cap, requirement=requirement,
                                          parent_split=available, activation=max(available, gate))
        for name in sorted(windows.keys() - verified.keys()):
            self.warn('13e', name, 'planned parent, attack or evolution deadline no longer verified')

        for idx, split in sorted(self.arrival.items()):
            if idx not in forms:
                continue
            rom_species, form = forms[idx]
            root = self.family(rom_species)
            family_first = self.discovery.get(root, split)
            sources = self.ancestry(idx)
            found = min(self.arrival.get(i, 99) for i in sources)
            name = self.name(rom_species, form)
            development = None
            for s in range(split, 10):
                mids = read_levelup_moves(learnsets.files[idx], max_level=(UNOVA_BADGE_CAPS[s] if s < 9 else 100))
                if any(moves.files[mid][2] and moves.files[mid][3] >= 60 for mid in mids):
                    development = s
                    break
            bst = sum(self.personal.files[idx][:6])
            if split < 2 and bst >= 500 and any(
                    method in {1, 2, 3, 36, 37, 39, 42} and self.arrival.get(parent, 99) < 2
                    for parent, method, _ in edges.get(idx, ())):
                raise ValueError(f'{name} early friendship evolution bypasses the opening power curve')
            self.rows['13e'].append(dict(species=name, bst=bst, family_discovery=family_first,
                                         branch_discovery=found, direct=self.first.get(idx), grotto=self.grotto.get(idx),
                                         parents=[(self.name(*forms[i]), self.arrival.get(i), m, v)
                                                  for i, m, v in edges.get(idx, ()) if i in forms],
                                         payoff=split, first_60bp_level_move=development))
            if split - found > self.policy['development_splits']:
                if name in verified:
                    self.resolve('13e', name, verified[name])
                elif name not in windows:
                    self.warn('13e', name, f'branch split {found}, form available split {split}')
            if idx in self.first and (development is None or development - split > self.policy['development_splits']):
                # Verify the actual non-damaging kit at the incoming cap.
                role = {'Ditto': 'Transform', 'Smeargle': 'Sketch', 'Wynaut': 'Counter',
                        'Happiny': 'Softboiled', 'Magikarp': 'Flail'}.get(name)
                incoming = UNOVA_BADGE_CAPS[split] if split < 9 else 100
                if role and self.lut.move_id(role) in read_levelup_moves(learnsets.files[idx], max_level=incoming):
                    self.resolve('13e', name, dict(alternative=role, cap=incoming))
                else:
                    self.warn('13e', name, 'late or absent 60 BP level-up attack; review support role and TMs')
        parents = defaultdict(list)
        for child, links in edges.items():
            for parent, method, param in links:
                if method in item_methods and param in earliest and parent in self.arrival:
                    parents[param].append(self.arrival[parent])
                    self.rows['13e'].append(dict(item=self.item_name(param), item_split=earliest[param],
                                                 parent=self.name(*forms[parent]), parent_split=self.arrival[parent],
                                                 target=self.name(*forms[child])))
        for iid, dates in parents.items():
            if min(dates) - earliest[iid] > self.policy['development_splits']:
                self.warn('13e', self.item_name(iid), f'first compatible parent at split {min(dates)}')
        for stone, name, split in stones:
            ready = self.arrival.get(self.lut.rom_species(name))
            self.rows['13e'].append(dict(mega=stone, species=name, unlock=split, evolved=ready,
                                         activation=max(3, split, ready) if ready is not None else None))
            if ready is None or ready > split:
                if ready is not None and name in verified:
                    self.resolve('13e', stone, dict(unlock=split, holder=name, **verified[name]))
                else:
                    self.warn('13e', stone, 'check evolved holder availability, including non-wild sources')

    # A later baby, sibling or regional form is not a delayed evolution
    # of the first relative. Walk actual incoming form-specific edges.
    def ancestry(self, idx):
        seen, stack = set(), [idx]
        while stack:
            node = stack.pop()
            if node not in seen:
                seen.add(node)
                stack.extend(parent for parent, _, _ in self.paths.get(node, ()))
        return seen

    def routes_to(self, idx, cap, split, earliest, levels, items, seen=frozenset()):
        if idx in seen:
            return
        yield idx, (), (), (idx,)
        for parent, method, param in self.paths[idx]:
            if method in levels and param > cap:
                continue
            if method in items and earliest.get(param, 99) > split and method not in (6, 41, 44):
                continue
            for start, costs, conditions, path in self.routes_to(parent, cap, split, earliest, levels, items, seen | {idx}):
                if method in items:
                    costs += (param,)
                    if method in (6, 41, 44):
                        conditions += ((method, param),)
                elif method not in levels:
                    conditions += ((method, param),)
                yield start, costs, conditions, path + (idx,)

    def windows(self, milestones, strategy, trainers, headers, learnsets, moves, levels, items,
                earliest, shops, rewards, prices, tm_to_move, compatibility, training):
        p = self.policy
        if not strategy['threats']:
            raise ValueError('missing threat policies')
        for tid, trainer in trainers.items():
            team = trainer['pokemon']
            setup = Counter(move for mon in team for move in SETUP_MOVES.intersection(mon['moves']))
            for move, count in setup.items():
                if count > max(2, len(team) // 2) or (move == 'Dragon Dance' and count > 2):
                    raise ValueError(f'tr_{tid} repeats {move} on {count} members')
        self.report["multi_battles"] = check_campaign(milestones, trainers, headers)
        for ms in milestones:
            variants = {mode: [p for t in ids for p in trainers[t]['pokemon']] for mode, ids in battles(ms)}
            split, cap, where = ms['split'], ms['cap'], ms['name']
            roster = {p['species'] for _, ids in battles(ms) for tid in ids for p in trainers[tid]['pokemon']}
            allies = set(ms.get('support_species', [])) | {a['species'] for a in ms['intended_solutions']}
            prose = ' '.join([ms.get(k, '') for k in ('prep', 'strategy_plan', 'gimmick')]
                             + [a.get('role', '') for a in ms['intended_solutions']])
            outside = set(re.findall(r"[A-Z][a-zA-Z'-]+", prose)) & set(self.lut.species_names) - roster - allies
            if outside:
                raise ValueError(f'{where} species outside roster or preparation: {sorted(outside)}')
            for mode, ids in battles(ms):
                equipment = defaultdict(set)
                for tid in ids:
                    party = trainers[tid]['pokemon']
                    mega_abilities = {}
                    for mon in party:
                        if held := mon.get('item'):
                            equipment[mon['species']].add(held)
                            mega = self.mega.get((self.lut.rom_species(mon['species']), self.lut.item_id(held)))
                            if mega:
                                equipment[mon['species']].add('Mega')
                                mega_abilities[mon['species']] = self.lut.ability_names[mega['ability_id']]
                    try:
                        check_battle_facts(tid, party, ' '.join([prose, ms.get('arrival_tip', ''),
                                                                 ms.get('first_encounter_tip', '')]), mega_abilities)
                    except ValueError as exc:
                        self.warn('2d-prose', where, str(exc))
                for label in ('Mega', 'Choice Scarf', 'Choice Band', 'Choice Specs', 'Eviolite',
                              'Leftovers', 'Light Clay', 'Focus Sash', 'Life Orb', 'Assault Vest',
                              'Sitrus Berry', 'Rocky Helmet', 'Power Herb'):
                    for name in re.findall(r"\b" + label + r"(?: (?:off|on|from))? ([A-Z][a-zA-Z'-]+)", prose):
                        if any(p['species'] == name for p in variants[mode]) and label not in equipment[name]:
                            raise ValueError(f'{where} incorrect equipment for {name}: {label}')
            limits = ceilings(ms)
            unlocked, extra_areas = access(ms)
            if cap > max(limits['Normal']):
                raise ValueError(f'{where} target above runtime ceiling')
            target_level = cap
            if ms['trainer_ids']['Normal'] in ACT_II:
                cap = min(cap, min(limits['Normal']))
            if unlocked < split:
                cap = min(cap, UNOVA_BADGE_CAPS[unlocked])
            preparation_level = cap
            supply = Counter()
            for s, iid, qty in rewards:
                if s <= unlocked and s < 9:
                    supply[self.item_name(iid)] += qty
            stock = {norm_key(self.item_name(i)) for i, s in earliest.items() if s <= unlocked}
            tms = {mid: iid for iid, mid in tm_to_move.items() if earliest.get(iid, 99) <= unlocked}
            answers = []
            for sol in ms['intended_solutions']:
                cap = sol.get('ready_level', preparation_level)
                if not 1 <= cap <= preparation_level:
                    raise ValueError(f'{where} invalid readiness level for {sol["species"]}')
                rom_species = self.lut.rom_species(sol['species'])
                target = personal_index_for(self.personal, rom_species, sol.get('form', 0))
                if len(sol['moves']) > 4 or (not ms.get('opponent_partner') and
                        ALLY_ONLY.intersection(sol['moves']) and trainers[next(iter(ms['trainer_ids'].values()))]['battle_format'] == 'Single'):
                    raise ValueError(f"{where} invalid set for {sol['species']}")
                stated = re.match(r'([A-Za-z]+(?:/[A-Za-z]+)?) answer\b', sol.get('role', ''))
                if stated and set(stated[1].split('/')) != {TYPES[t] for t in self.personal.files[target][6:8]}:
                    raise ValueError(f"{where} wrong defensive type for {sol['species']}")
                options = []
                for start, costs, conditions, path in self.routes_to(target, cap, unlocked, earliest, levels, items | {6, 41, 44}):
                    for c in self.catches[sol['source_enc_id']]:
                        if c.idx != start or (c.split > unlocked and sol['source_enc_id'] not in extra_areas) or c.low > cap:
                            continue
                        needed = list(costs)
                        # SELECT on Summary is free in every split, including before PWT.
                        # It can recall earlier stages, but never future moves or a TM.
                        levels_known, machines = set(), set()
                        for idx in self.ancestry(target):
                            levels_known.update(read_levelup_moves(learnsets.files[idx], max_level=cap))
                        for idx in path:
                            machines.update(compatibility(idx))
                        unknown = []
                        for move in sol['moves']:
                            mid = self.lut.move_id(move)
                            if mid not in levels_known:
                                if mid in tms and mid in machines:
                                    needed.append(tms[mid])
                                else:
                                    unknown.append(move)
                        for key in ('tm', 'item'):
                            if sol.get(key):
                                iid = self.lut.item_id(sol[key])
                                if iid not in needed:
                                    needed.append(iid)
                        consumables = list(costs)
                        if sol.get('item'):
                            consumables.append(self.lut.item_id(sol['item']))
                        limited = [self.item_name(i) for i in consumables if shops.get(i, 99) > unlocked]
                        cash = sum(prices(i) for i in needed if shops.get(i, 99) <= unlocked and not supply[self.item_name(i)])
                        score = (len(unknown), bool(limited), c.pct < p['common_pct'], cash,
                                 len(conditions), -c.pct, -c.high, c.season)
                        options.append((score, c, conditions, limited, cash, needed, path, unknown))
                if not options:
                    raise ValueError(f'{where} no eligible first-contact path for {sol["species"]}')
                _, c, conditions, limited, cash, needed, path, unknown = min(options, key=lambda a: a[0])
                if unknown:
                    raise ValueError(f'{where} {sol["species"]} moves missing on selected path: {unknown}')
                missing = [self.item_name(i) for i in needed if earliest.get(i, 99) > unlocked]
                if missing:
                    raise ValueError(f'{where} {sol["species"]} needs unverified items {missing}')
                tools = set(map(norm_key, sol['moves']))
                if any(moves.files[self.lut.move_id(m)][2] == 0 for m in sol['moves']):
                    tools.add('support')
                tools.update(TYPES[t].lower() for t in self.personal.files[target][6:8])
                if sol.get('ability'):
                    tools.add(norm_key(sol['ability']))
                if any(moves.files[self.lut.move_id(m)][2] and 0 < moves.files[self.lut.move_id(m)][6] < 128 for m in sol['moves']):
                    tools.add('priority')
                # Offer actual move substitutions independently of the base set.
                # Only use the final form's own moves and obtainable machines.
                own = read_levelup_moves(learnsets.files[target], max_level=cap)
                teachable = compatibility(target) & tms.keys()
                choices = []
                useful = {norm_key(n) for rule in strategy['threats'].values() for n in rule['answers']}
                for mid in sorted(own | teachable):
                    name = self.lut.move_names[mid]
                    raw = moves.files[mid]
                    tag = 'priority' if raw[2] and 0 < raw[6] < 128 else norm_key(name)
                    if tag not in useful or norm_key(name) in tools:
                        continue
                    iid = None if mid in own else tms[mid]
                    extra = prices(iid) if iid and iid not in needed and not supply[self.item_name(iid)] else 0
                    if extra and cash + extra > self.budget[split]:
                        continue
                    choices.append(dict(move=name, tag=tag, source=self.item_name(iid) if iid else 'level',
                                        extra=extra))
                xp = self.exp(c.idx, min(c.high, cap), cap)
                ball = self.lut.item_id('Poké Ball')
                candy = self.lut.item_id('Rare Candy')
                capture = prices(ball) * p['capture_balls'] if shops.get(ball, 99) <= unlocked else None
                candy_cost = prices(candy) * max(0, cap - c.high) if shops.get(candy, 99) <= unlocked else None
                available = {o[1].season for o in options if o[1].idx == c.idx and not o[-1]
                             and o[4] == cash and o[5] == needed and o[2] == conditions}
                if 'all' in available:
                    available = set(SEASONS)
                if available != set(SEASONS) and (sol.get('season') not in available or
                        sol['season'] not in sol['source'].lower()):
                    raise ValueError(f"{where} missing season for {sol['species']}")
                machines_paid = {self.item_name(i): prices(i) for i in needed if i in tm_to_move
                                 and shops.get(i, 99) <= unlocked and not supply[self.item_name(i)]}
                consumable_costs = {self.item_name(i): prices(i) if shops.get(i, 99) <= unlocked else None
                                    for i in needed if i not in tm_to_move}
                personal = read_personal(self.personal.files[target])
                slots = (personal['ability1'], personal['ability2'] or personal['ability1'])
                wanted = self.lut.ability_id(sol['ability']) if sol.get('ability') else None
                if wanted and ms['trainer_ids']['Normal'] in (156, 157) and 'ability_required' not in sol:
                    raise ValueError(f'{where} classify required ability for {sol["species"]}')
                if 'ability_required' in sol and type(sol['ability_required']) is not bool:
                    raise ValueError(f'{where} ability_required must be boolean')
                if wanted and wanted not in slots:
                    raise ValueError(f'{where} {sol["species"]} lacks the requested regular ability')
                # Distinguish spawn moves from free recovery. Budget no Heart Scales:
                # those belong only to the optional NPC service, never SELECT.
                at_catch = capture_moves(learnsets.files[c.idx], c.low)
                recallable = set().union(*(read_levelup_moves(learnsets.files[idx], max_level=c.low)
                                           for idx in self.ancestry(c.idx)))
                recall = [move for move in sol['moves'] if self.lut.move_id(move) in recallable - set(at_catch)]
                # A wild final evolution bypasses the planned evolution route. Only
                # credit it independently when its own learnset supplies the build.
                direct = None
                if (not sol.get('tm') and not sol.get('item')
                        and all(self.lut.move_id(move) in own for move in sol['moves'])):
                    direct = self.name(rom_species, sol.get('form', 0))
                answers.append(dict(direct_recruit=direct, known_at_low_roll=[self.lut.move_names[mid] for mid in at_catch],
                                    free_select_moves=recall, relearn_cost=0, ability_slots=[i for i, ab in enumerate(slots) if not wanted or ab == wanted],
                                    ability_required=sol.get('ability_required', bool(wanted)),
                                    consumables=consumable_costs, free_balls=supply['Poké Ball'] * prices(ball) if split == 0 else 0, available_seasons=sorted(available), machine_costs=machines_paid, unverified=missing, options=choices, capture_scenario=capture, candy_scenario=candy_cost,
                                    within_budget=not missing and capture is not None and cash + capture <= self.budget[split],
                                    species=sol['species'], ability=sol.get('ability'), family=self.name(self.family(rom_species)),
                                    source=c.eid, recruit=self.name(c.rom_species, c.form), method=c.method,
                                    seasons=sorted({o[1].season for o in options if o[1].idx == c.idx
                                                    and o[1].method == c.method and o[1].pct == c.pct}),
                                    pct=c.pct, levels=[c.low, c.high], ready_level=cap, exp_to_cap=xp,
                                    catch_rate=self.personal.files[c.idx][8], cash=cash, limited=limited,
                                    conditions=conditions, tools=sorted(tools), tier=sol['tier'],
                                    required=[self.item_name(i) for i in needed], **search_cost(c.pct)))
                if xp > training.get(unlocked, 0) or split == 9 or unlocked < split:
                    # Carry only levels earned before each previous badge cap.
                    lv = c.high
                    for segment in range(c.split, split + 1):
                        ceiling = cap if segment == split else UNOVA_BADGE_CAPS[segment]
                        lv = max([lv] + [n for n in range(lv+1, ceiling+1)
                                         if self.exp(c.idx, lv, n) <= (training.get(segment, 0) if segment <= unlocked else 0)])
                    shortfall = max(0, cap - lv)
                    scenario = dict(recruit=sol['species'], from_split=c.split, trained_to=lv,
                                    target=cap, additional_candies=shortfall, candy_cost=prices(candy) * shortfall)
                    answers[-1]['training'] = scenario
                    if shortfall == 0 or (candy_cost is not None and cash + (capture or 0)
                                          + prices(candy) * shortfall <= self.budget[split]):
                        self.resolve('9e', where, scenario)
                    else:
                        self.warn('9e', where, f'{sol["species"]} short {shortfall} levels after split training')
            self.report.setdefault('battle_answers', {})[ms['trainer_ids']['Normal']] = check_variants(
                ms, variants, self.lut, self.personal, moves, self.mega)
            cap = preparation_level
            aces = {mode: max(mon['level'] for tid in ids for mon in trainers[tid]['pokemon'])
                    for mode, ids in battles(ms)}
            self.rows['13d'].append(dict(boss=where, trainer=ms["trainer_ids"]["Normal"], split=split, access_split=unlocked, cap=target_level, verification_level=cap, candy_available=shops.get(candy, 99) <= unlocked, answers=answers, aces=aces, ceilings=limits,
                                           tm_inventory=sorted(self.item_name(i) for i in tms.values()),
                                           field_items=sorted(supply), supply=dict(supply),
                                           available_tms=len(tms), modeled_budget=self.budget[split]))
            regular = [a for a in answers if a['tier'] <= 2]
            common = [a for a in regular if a['pct'] >= p['common_pct'] and not a['limited']]
            simple = [a for a in common if a['cash'] <= p['affordable_cost'] and not a['conditions']]
            tactical = set('support counter mirrorcoat toxic thunderwave willowisp leechseed haze taunt '
                           'encore roar protect stealthrock reflect lightscreen priority sturdy intimidate '
                           'unaware levitate stormdrain waterabsorb voltabsorb guts prankster'.split())
            alternatives = [a['species'] for a in regular if not a['unverified'] and
                            tactical.intersection(a['tools'])]
            if ms['trainer_ids']['Normal'] in JOHTO_CORE and not any(
                    move in a.get('role', '') and moves.files[self.lut.move_id(move)][2] == 0
                    for a in ms['intended_solutions'] if a['tier'] <= 2 for move in a['moves']):
                raise ValueError(f'{where} needs a listed status move explained in its role')
            areas = area_counts(regular, self.zones)
            # One grass roll per named area. Choose one floor per area and
            # sum all recommended recruits there, keeping each form distinct.
            first_roll = {}
            ability_rolls = {}
            capsule = self.lut.item_id('Ability Capsule')
            capsule_price = prices(capsule) if shops.get(capsule, 99) <= unlocked else None
            for season in SEASONS:
                available_answers = [a for a in regular if season in a['available_seasons']]
                if ms.get('category') == 'gym' and len(area_counts(available_answers, self.zones)) < 2:
                    raise ValueError(f'{where} needs two independent encounter areas in {season}')
                pools_by_area = defaultdict(Counter)
                targets = defaultdict(list)
                for answer in available_answers:
                    targets[answer['source'], answer['recruit']].append(answer)
                for (eid, recruit), group in targets.items():
                    for slot in self.catches[eid]:
                        if (slot.method != 'grass' or slot.season not in ('all', season)
                                or self.name(slot.rom_species, slot.form) != recruit):
                            continue
                        eligible = [a for a in group if slot.low <= a['ready_level']]
                        if not eligible:
                            continue
                        roll = pools_by_area[next(iter(self.zones[eid])), eid]
                        roll['species'] += slot.pct
                        exact = set().union(*(a['ability_slots'] for a in eligible))
                        usable = exact if all(a['ability_required'] for a in eligible) else {0, 1}
                        roll['exact'] += slot.pct * len(exact) / 2
                        roll['functional'] += slot.pct * len(usable) / 2
                odds = first_encounter_odds(pools_by_area, supply['Ability Capsule'])
                first_roll[season] = odds['species']
                odds['free_capsules'] = supply['Ability Capsule']
                odds['shop_price'] = capsule_price
                ability_rolls[season] = odds
            # Never rely on a purchased correction for the fallback check.
            floor = min(o['with_free_capsule'] if o['free_capsules'] else o['functional']
                        for o in ability_rolls.values())
            if (len(areas) < 3 or floor * 100 < p['first_roll_review_pct']) and not ms.get('first_encounter_tip'):
                raise ValueError(f'{where} lacks a first-encounter fallback')
            witnesses = {season: feasible_party(regular, supply, self.budget[split], season,
                                                p['independent_families']) for season in SEASONS}
            # A separate stress test for late recruits. Never reuse a whole
            # postgame EXP pool three times to fund a simultaneous team.
            fresh = {}
            if split == 9:
                for season in SEASONS:
                    candidates = [dict(a, capture_scenario=a['capture_scenario'] + a['candy_scenario'])
                                  for a in regular if a['candy_scenario'] is not None and a['capture_scenario'] is not None]
                    party = feasible_party(candidates, supply, self.budget[split], season, p['independent_families'])
                    if not party:
                        raise ValueError(f'{where} cannot fund three fresh {season} recruits with zero trainer XP')
                    fresh[season] = party
            if not all(witnesses.values()):
                self.warn('13f', where, 'missing simultaneous seasonal party within budget')
            for a in regular:
                if not a['within_budget']:
                    self.warn('12d', where, a['species'] + ' exceeds individual budget')
            count = independent_count(regular, supply)
            shared = Counter(i for a in regular for i in a['limited'])
            conflicts = {i: n for i, n in shared.items() if n > supply[i]}
            self.rows['13f'].append(dict(boss=where, independent=count, seasonal_parties=witnesses, fresh_no_exp=fresh, first_roll=first_roll, ability_rolls=ability_rolls, areas=dict(areas), common=len({a['family'] for a in common}),
                                        straightforward=len(simple), alternatives=alternatives, conflicts=conflicts))
            if conflicts or count < p['independent_families']:
                self.warn('13f', where, f'{count} independent lines, resource conflicts {conflicts}')
            if len({a['family'] for a in common}) < p['common_answers'] or not simple or not alternatives:
                self.warn('13f', where, 'review common, straightforward or non-damage options')
            if regular and not any(a['within_budget'] for a in regular):
                self.warn('12d', where, 'no candidate within modeled budget' if split else 'opening cash and gift balls unmodeled')
            self.strategy(dict(ms, cap=preparation_level), strategy, trainers, headers, answers, stock, learnsets, moves)

        # Summer is an alternate, not a year-round Jynx witness. Verify the
        # two named replacement routes against the actual seasonal grass slots.
        koga = next(ms for ms in milestones if ms['trainer_ids']['Normal'] == 1238)
        for species, source, low, high in [('Jynx', 'enc_210/summer/grass', 68, 72),
                                           ('Chimecho', 'enc_216/all/grass', 58, 62)]:
            if not any(row['source'] == source and row['species'] == species and
                       list(row['levels']) == [low, high] for row in self.rows['9d']):
                raise ValueError(f'Review Koga replacement route for {species}')
            if f'Lv {low}–{high}' not in koga['arrival_tip']:
                raise ValueError(f'Missing Koga replacement levels for {species}')
        self.report['wallets'] = {
            season: campaign_wallet(self.rows['13d'], p['independent_families'], season)
            for season in SEASONS
        }

        self.report['recovery'] = recovery_budget(
            self.rows['13d'], self.report['wallets'], prices(self.lut.item_id('Rare Candy')))

        by_id = {ms['trainer_ids']['Normal']: ms for ms in milestones}
        self.report['league_parties'] = {}
        for name, ids in [('Unova', (38, 40, 39, 41, 341)), ('Indigo', INDIGO)]:
            group = [by_id[i] for i in ids]
            sets, budgets = league_party(group, self.rows['13d'], self.report['wallets'],
                                         prices(self.lut.item_id('Rare Candy')))
            coverage = {}
            for ms in group:
                for mode, participants in battles(ms):
                    party = [mon for t in participants for mon in trainers[t]['pokemon']]
                    coverage[f"{ms['name']} / {mode}"] = check_matchups(
                        ms, party, self.lut, self.personal, moves, self.mega, league_sets=sets)
            self.report['league_parties'][name] = dict(
                moves={a['species']: a['moves'] for a in sets}, budgets=budgets, coverage=coverage)
        self.report['readiness'] = {}
        price = prices(self.lut.item_id('Rare Candy'))
        for season, wallet in self.report['wallets'].items():
            reserve = sum(row['cost'] for row in self.report['recovery'][season]['consecutive'])
            ledger = training_ledger(self.rows['13d'], wallet, price, reserve)
            red = next(row for row in ledger if row['trainer'] == 834)
            limit = p['max_red_additional_levels']
            if sum(red['gaps'].values()) > limit:
                raise ValueError(f'Red needs a reusable {season} team within {limit} additional levels')
            slots = sum(len(row['gaps']) for row in ledger)
            if ledger[-1]['cumulative_earned_required'] > slots * p['max_mean_earned_levels_per_slot']:
                raise ValueError(f'{season} campaign exceeds the training budget after reserving purchases and losses')
            self.report['readiness'][season] = ledger
            routes = self.report.setdefault('campaign_routes', {}).setdefault(season, [])
            for branch in branch_orders():
                for optional in (False, True):
                    scenario = dict(branch=branch, include_optional=optional)
                    plan = campaign_wallet(self.rows['13d'], p['independent_families'], season, **scenario)
                    replay = training_ledger(self.rows['13d'], plan, price, reserve, **scenario)
                    if optional and replay[-1]['cumulative_earned_required'] > slots * p['max_mean_earned_levels_per_slot']:
                        raise ValueError(f'{season} {branch} exceeds mean training budget')
                    for row in replay:
                        limit = p['max_red_additional_levels'] if row['trainer'] == 834 else p['max_battle_additional_levels']
                        if row['additional_levels'] > limit:
                            raise ValueError(f"{row['boss']} training spike: {row['additional_levels']} levels exceeds {limit}")
                    routes.append(dict(**scenario, order=[row['trainer'] for row in replay],
                                       levels=[row['additional_levels'] for row in replay],
                                       remaining=replay[-1]['remaining_after_training']))

    def finish(self):
        for mode in ('Normal', 'Challenge'):
            teams = [r for r in self.rows['15e'] if r['mode'] == mode and r['unova_gym']]
            if not teams:
                continue
            pct = round(100*sum(t['counts']['setup'] for t in teams)/sum(t['size'] for t in teams), 1)
            self.report.setdefault('gym_setup_pct', {})[mode] = pct
        self.report['counts'] = {k: len(v) for k, v in self.rows.items()}
        self.report['warning_counts'] = dict(Counter(x['law'] for x in self.report['warnings']))
        return self.report
