"""Judge every Act I and Act III wild table by the wild laws of the doctrine. Needs no ROM.

Vol. II keys its limits to its own splits. Each act here has a different badge order and level curve, so a
table takes the limits of the Vol. II split whose level cap it has reached. See docs/unwritten/DOCTRINE.md.
"""
import json
import zipfile
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from tools.unwritten.base_lib import (
    ALLOWED_AQUATIC_NON_WATER, ENC_TO_LOGICAL_AREA, FISHING_BIRD_BAN, LAW8Y_BASE_STAGE_EXEMPT,
    LAW8Y_MAX_AREAS_PER_SPECIES, LAW8Y_MULTI_AREA_EXEMPT_FAMILIES, LAW8Y_REQUIRED_REGIONAL_BASES,
    SPLIT_WILD_BST_CEILINGS, STRICT_AQUATIC_LAND_BAN, UNOVA_BADGE_CAPS, W2_ONLY_ENC_IDS, canonical_species_name,
    climate_requirement, norm_key,
)

WINTER = 3
ROOT = Path(__file__).resolve().parents[2]
LAND = ('grass_slots', 'dark_grass_slots', 'rustling_slots')
SURF = ('surf_slots', 'rippling_surf_slots')
RODS = ('super_rod_slots', 'rippling_rod_slots')
WEIGHTS = {**dict.fromkeys(LAND, (20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1)),
           **dict.fromkeys(SURF, (60, 30, 5, 4, 1)), **dict.fromkeys(RODS, (40, 40, 15, 4, 1))}
WATER, FLYING, ICE = 10, 2, 14
MAX_SPECIES = 15
MAX_SPREAD = 11
METHODS = {
    'grass': 'grass_slots', 'dark_grass': 'dark_grass_slots', 'shimmering_grass': 'rustling_slots',
    'surf': 'surf_slots', 'rippling_surf': 'rippling_surf_slots',
    'super_rod': 'super_rod_slots', 'rippling_rod': 'rippling_rod_slots',
}
HOT = ('desert', 'relic castle', 'burned tower')
# Morty's badge opens Surf. The Super Rod carries over from Act II.
JOHTO_UNLOCKS = {'surf': 2, 'rod': 0}
# Gym split, lowest level and highest level of every Act III wild table.
JOHTO_BANDS = {
    # (split_num, min_lv, max_lv)
    # 1. Morty (Route 39, Route 38, Ecruteak / Burned Tower / Route 37, Cap 24)
    157: (1, 16, 22), 158: (1, 16, 22), 159: (1, 16, 22), 160: (1, 16, 22),
    171: (1, 16, 22), 172: (1, 16, 22),
    # 2. Chuck (Olivine Harbor, Route 40/41 Sea, Cianwood Beach, Route 47 [212] / Route 48 [206], Cliff Cave/Gate, Cap 29)
    147: (2, 22, 27), 168: (2, 22, 27), 169: (2, 22, 27), 170: (2, 22, 27),
    186: (2, 22, 27), 206: (2, 22, 27), 212: (2, 22, 27), 213: (2, 22, 27),
    # 3. Jasmine (Whirl Islands 1F/Main/B1F/Deep, Cap 34)
    214: (3, 26, 30), 215: (3, 26, 30), 216: (3, 26, 30), 217: (3, 26, 30),
    # 4. Falkner (Violet / Route 36, 31, 30, 29, 46 / Sprout Tower / Ruins of Alph, Cap 39)
    148: (4, 31, 36), 149: (4, 31, 36), 150: (4, 31, 36), 151: (4, 31, 36),
    156: (4, 31, 36), 161: (4, 31, 36), 162: (4, 31, 36), 173: (4, 31, 36),
    174: (4, 31, 36), 218: (4, 31, 36),
    # 5. Bugsy (Azalea / Route 32, 33 / Union Cave / Slowpoke Well, Cap 44)
    152: (5, 37, 42), 153: (5, 37, 42), 175: (5, 37, 42), 176: (5, 37, 42),
    177: (5, 37, 42), 179: (5, 37, 42), 180: (5, 37, 42),
    # 6. Whitney (Goldenrod / Ilex Forest / Route 34, 35 / National Park, Cap 49)
    154: (6, 42, 47), 155: (6, 42, 47), 178: (6, 42, 47), 181: (6, 42, 47),
    # 7. Pryce (Mahogany / Route 42, 43 / Mt. Mortar Main/1F/2F[187]/B1F / Lake of Rage, Cap 54)
    163: (7, 47, 52), 164: (7, 47, 52), 165: (7, 47, 52),
    187: (7, 47, 52), 201: (7, 47, 52), 202: (7, 47, 52), 203: (7, 47, 52),
    # 8. Clair (Blackthorn / Route 44, 45 / Ice Path / Dark Cave / Dragon's Den, Cap 59)
    166: (8, 51, 56), 167: (8, 51, 56), 182: (8, 51, 56), 185: (8, 51, 56),
    204: (8, 51, 56), 205: (8, 51, 56), 208: (8, 51, 56), 209: (8, 51, 56),
    210: (8, 51, 56), 211: (8, 51, 56),
    # 9. True Post-Game Johto (Route 27 [183], Route 26 [184], Tohjo Falls [197], Victory Road 1F-3F [198-200], Route 28 [207])
    183: (9, 74, 86), 184: (9, 74, 86), 197: (9, 74, 86),
    198: (9, 74, 86), 199: (9, 74, 86), 200: (9, 74, 86), 207: (9, 74, 86),
}


def snapshot(stem):
    with zipfile.ZipFile(ROOT / 'data/guide/guide_assets.zip') as archive:
        name = next(n for n in archive.namelist() if Path(n).name.startswith(f'{stem}.') and n.endswith('.json'))
        return json.loads(archive.read(name))


@lru_cache(1)
def guide_data():
    """Compiled species facts and evolution edges from the packed Strategy Guide snapshot."""
    rows, core = snapshot('dex'), snapshot('core')
    gendered = {29: 'nidoranf', 32: 'nidoranm'}
    species = {(gendered.get(r['i']) or norm_key(canonical_species_name(r['rx'])), r['f']): r
               for r in rows if not r['m']}
    core['MEGA_FORMS'] = {(r['d'], r['f']) for r in rows if r['m']}
    base = {r['d']: r['n'] for r in rows if not r['f']}
    core['BASE_NAMES'] = {r['i']: base.get(r['d'], r['n']) for r in rows}
    return species, core


def mega_forms():
    return guide_data()[1]['MEGA_FORMS']


def species_key(name):
    """Normalize a species name. Normalizing alone would merge the two Nidoran."""
    if name.startswith('Nidoran'):
        return 'nidoranf' if name[-1] in 'F\u2640\u246e' else 'nidoranm'
    return norm_key(canonical_species_name(name))


def facts(slot):
    species, _ = guide_data()
    key = species_key(slot['name'])
    return species.get((key, int(slot.get('form', 0)))) or species[key, 0]


@lru_cache(1)
def evolution_levels():
    """Lowest level at which each species can exist through a level-up evolution."""
    species, core = guide_data()
    levels = {}
    for edges in core['EVO_EDGES'].values():
        for target, how, *_ in edges:
            if how.startswith('Lv ') and how[3:].isdigit():
                levels[target] = min(levels.get(target, 101), int(how[3:]))
    return levels


@lru_cache(1)
def parents():
    species, core = guide_data()
    bases = {row['i'] for (_, form), row in species.items() if not form}
    found = {}
    for source, edges in core['EVO_EDGES'].items():
        if int(source) in bases:
            for target, *_ in edges:
                found.setdefault(target, int(source))
    return found


def family_root(index):
    seen = set()
    while index in parents() and index not in seen:
        seen.add(index)
        index = parents()[index]
    return index


@lru_cache(1)
def names():
    return {row['i']: canonical_species_name(row['rx']) for (_, form), row in guide_data()[0].items() if not form}


def name_of(index):
    return names().get(index, str(index))


def ceiling(cap):
    """The Law 9a base stat ceiling at a level cap."""
    split = next((i for i, limit in enumerate(UNOVA_BADGE_CAPS) if cap <= limit), None)
    return SPLIT_WILD_BST_CEILINGS.get(split)


def tables(routes, id_key, split_of, caps, unlock):
    """Yield (id, name, method, slots, split, cap) with the split in which a player can first use the method."""
    for route in routes:
        for method in WEIGHTS:
            if slots := route.get(method):
                gate = unlock['surf'] if method in SURF else unlock['rod'] if method in RODS else 0
                split = max(split_of(route), gate)
                yield route[id_key], route['name'], method, slots, split, caps[split]


def check_act(act, rows, mega_partners=()):
    """`mega_partners` holds the (split, species) pairs a Mega Stone needs before that split's reward."""
    errors = []
    land, everything, pools, places = defaultdict(list), defaultdict(list), defaultdict(dict), {}
    for eid, name, method, slots, split, cap in rows:
        where = f'{act} {eid} {name} {method}'
        limit = ceiling(cap)
        if limit and method in SURF:
            limit = max(limit, SPLIT_WILD_BST_CEILINGS[6])
        pools[eid][method] = {(s['name'], int(s.get('form', 0))) for s in slots}
        places[eid] = name
        for slot, weight in zip(slots, WEIGHTS[method]):
            row = facts(slot)
            if (row['d'], slot.get('form', 0)) in mega_forms():
                errors.append(f"[Law 8 Wild Mega] {where}: {slot['name']} form {slot['form']} is a Mega Evolution")
            key, bst = species_key(slot['name']), row['st'][6]
            if limit and bst > limit and (split, key) not in mega_partners:
                errors.append(f"[Law 9a Wild BST] {where}: {slot['name']} {bst} > {limit} at Lv cap {cap}")
            if slot['max_lv'] > cap:
                errors.append(f"[Law 9c Level] {where}: {slot['name']} Lv {slot['max_lv']} > cap {cap}")
            if slot['max_lv'] < evolution_levels().get(row['i'], 0) - 5:
                errors.append(f"[Law 9c-ii Evolution] {where}: {slot['name']} Lv {slot['max_lv']} "
                              f"evolves at {evolution_levels()[row['i']]}")
            floats = FLYING in row['t'] or 'Levitate' in row['ab']
            aquatic = WATER in row['t'] or key in ALLOWED_AQUATIC_NON_WATER
            if (method in LAND and key in STRICT_AQUATIC_LAND_BAN or method in SURF and not (aquatic or floats)
                    or method in RODS and (key in FISHING_BIRD_BAN or not aquatic)):
                errors.append(f"[Law 10a Ecology] {where}: {slot['name']} does not live there")
            if ICE in row['t'] and any(word in name.lower() for word in HOT):
                errors.append(f"[Law 10a Biome] {where}: {slot['name']} in a hot habitat")
            everything[split].append((bst, weight))
            if method in LAND:
                land[split].append((bst, weight))
        spread = max(s['max_lv'] for s in slots) - min(s['min_lv'] for s in slots)
        if spread > MAX_SPREAD:
            errors.append(f'[Law 9c-iii Spread] {where}: {spread} levels')
    for eid, pool in pools.items():
        if (count := len(set().union(*pool.values()))) > MAX_SPECIES:
            errors.append(f'[Law 9a Density] {act} {eid} {places[eid]}: {count} species > {MAX_SPECIES}')
        for special, base in (('dark_grass_slots', 'grass_slots'), ('rustling_slots', 'grass_slots'),
                              ('rippling_surf_slots', 'surf_slots'), ('rippling_rod_slots', 'super_rod_slots')):
            if special in pool and base in pool and (
                    pool[special] <= pool[base] if base == 'grass_slots' else pool[special] == pool[base]):
                errors.append(f'[Law 10b Methods] {act} {eid} {places[eid]}: {special} adds nothing to {base}')
    for label, curve in (('land', land), ('all', everything)):
        means = {k: sum(b * w for b, w in v) / sum(w for _, w in v) for k, v in curve.items()}
        order = sorted(means)
        for before, after in zip(order, order[1:]):
            if means[after] <= means[before]:
                errors.append(f'[Law 10b Curve] {act} {label}: split {after} mean BST {means[after]:.1f} '
                              f'<= split {before} {means[before]:.1f}')
    return errors


def starter_pacing(routes, starters):
    """Hilbert picks one starter. The wilds hold the rest back for two badges, then add at most two lines a split."""
    met, errors = {}, []
    for route in sorted(routes, key=lambda r: r['split']):
        if 'Postgame' in route['name']:
            continue
        for slot in (s for m in WEIGHTS for s in route.get(m) or ()):
            if (root := family_root(facts(slot)['i'])) in starters:
                met.setdefault(root, route['split'])
    for split in sorted(set(met.values())):
        lines = [name_of(root) for root, first in met.items() if first == split]
        if split < 2 or len(lines) > 2:
            errors.append(f'[Law 10c Starter Pacing] Act I split {split} opens starter lines {sorted(lines)}')
    return errors


def act_one(routes, caps, postgame_cap, mega_partners=()):
    """Surf arrives with the sixth badge and the Super Rod after the League."""
    def split(route):
        after_league = any(s['min_lv'] > caps[-1] for m in WEIGHTS if m not in RODS for s in route.get(m) or ())
        return len(caps) if 'Postgame' in route['name'] or after_league else route['split']
    return check_act('Act I', list(tables(routes, 'bw1_encounter_id', split, [*caps, postgame_cap],
                                          {'surf': 6, 'rod': 9})), mega_partners)


def act_three(routes, bands, caps, postgame_cap, mega_partners=()):
    errors = []
    for route in routes:
        for slot in (s for m in WEIGHTS for s in route.get(m) or ()):
            # The pack repeats one table in every season, so a road that snows in winter counts as cold all year.
            key = species_key(slot['name'])
            if need := climate_requirement(key, int(slot.get('form', 0)), route['enc_id'], WINTER):
                errors.append(f"[Law 10a Climate] Act III {route['enc_id']} {route['name']}: {slot['name']} needs {need}")
    return errors + check_act('Act III', list(tables(routes, 'enc_id', lambda r: bands[r['enc_id']][0],
                                            [None, *caps[:8], postgame_cap], JOHTO_UNLOCKS)), mega_partners)


def sinnoh(routes, caps, postgame_cap, mega_partners=()):
    """Sinnoh fresh start: Surf unlocks at split 5 (Celestic Cyrus), Super Rod at split 0."""
    return check_act(
        'Sinnoh',
        list(tables(routes, 'name', lambda r: int(r['split']), [*caps, postgame_cap], {'surf': 5, 'rod': 0})),
        mega_partners,
    )


def kanto(routes):
    """Kanto connected postgame & Act III corridors (no BST ceiling above Cap 62; ecology & density enforced)."""
    rows = []
    for route in routes:
        cap = 62 if int(route.get('max_lv', 75)) <= 60 else 75
        for method in WEIGHTS:
            if slots := route.get(method):
                rows.append((route['map_id'], route['name'], method, slots, 0 if cap == 62 else 1, cap))
    # Skip monotonic curve check for Kanto's 2-tier open-world postgame (story corridor vs open postgame)
    errors = check_act('Kanto', rows)
    return [e for e in errors if not e.startswith('[Law 10b Curve] Kanto')]


def trilogy_slots(act_one_routes, overlays, *, include_kanto_sinnoh=True):
    """Yield (act, area, name, form) for every wild slot a player can reach across all 5 Unwritten regions."""
    for route in act_one_routes:
        for method in WEIGHTS:
            for slot in route.get(method) or ():
                yield 'Act I', route['name'], slot['name'], int(slot.get('form', 0))
    locations = json.loads((ROOT / 'data/unwritten/base/encounters.json').read_text(encoding='utf-8'))['locations']
    for location in locations:
        eid = location['enc_id']
        if eid in W2_ONLY_ENC_IDS:
            continue
        act = 'Johto' if 137 <= eid <= 218 else 'Act II'
        overlay = overlays.get(eid, {})
        for method, key in METHODS.items():
            if overlay.get(key) and method not in location['methods']:
                raise ValueError(f"Encounter {eid} cannot enable an inactive method: {method}")
            if slots := overlay.get(key):
                found = [(s['name'], s.get('form', 0)) for s in slots]
            else:
                seasons = [location['methods'], *location.get('season_methods', {}).values()]
                found = [(s['species'], s.get('form', 0)) for season in seasons for s in season.get(method, ())]
            for name, form in found:
                yield act, ENC_TO_LOGICAL_AREA[eid], name, int(form)
    if include_kanto_sinnoh:
        kanto_path = ROOT / 'data/unwritten/kanto_encounters.json'
        if kanto_path.is_file():
            for route in json.loads(kanto_path.read_text(encoding='utf-8')).get('routes', ()):
                area = route['name'].split(' (')[0]
                for method in WEIGHTS:
                    for slot in route.get(method) or ():
                        yield 'Kanto', area, slot['name'], int(slot.get('form', 0))
        sinnoh_path = ROOT / 'data/unwritten/sinnoh_encounters.json'
        if sinnoh_path.is_file():
            sdoc = json.loads(sinnoh_path.read_text(encoding='utf-8'))
            for route in sdoc.get('routes', ()):
                area = route['name'].split(' (')[0]
                for method in WEIGHTS:
                    for slot in route.get(method) or ():
                        yield 'Sinnoh', area, slot['name'], int(slot.get('form', 0))
            for slot in sdoc.get('honey_trees', ()):
                yield 'Sinnoh', 'Honey Trees', slot['name'], int(slot.get('form', 0))
            for slot in sdoc.get('trophy_garden', ()):
                yield 'Sinnoh', 'Trophy Garden', slot['name'], int(slot.get('form', 0))
            for slot in sdoc.get('great_marsh_daily', ()):
                yield 'Sinnoh', 'Great Marsh', slot['name'], int(slot.get('form', 0))


def distribution(act_one_routes, overlays, legendary, seen_elsewhere):
    """Law 11 across the trilogy, with the anti-monoculture limit held inside each act."""
    errors, forms, family_areas, act_areas = [], set(), defaultdict(set), defaultdict(set)
    for act, area, name, form in trilogy_slots(act_one_routes, overlays):
        index = facts({'name': name})['i']
        forms.add((species_key(name), form))
        family_areas[family_root(index)].add((act, area))
        act_areas[act, index].add(area)
    wild = {index for _, index in act_areas}
    seen = wild | {facts({'name': name})['i'] for name in seen_elsewhere}
    for source, edges in guide_data()[1]['EVO_EDGES'].items():
        index = int(source)
        evolves = any(target in names() and target != index for target, *_ in edges)
        if index not in names() or not evolves or norm_key(name_of(index)) in legendary:
            continue
        if index not in parents() and index not in wild and norm_key(name_of(index)) not in LAW8Y_BASE_STAGE_EXEMPT:
            errors.append(f'[Law 11b-i Base Catch] {name_of(index)} is wild in no act')
        elif index not in seen:
            errors.append(f'[Law 11c Visibility] No act shows {name_of(index)}')
    for name, form in LAW8Y_REQUIRED_REGIONAL_BASES:
        if (norm_key(name), form) not in forms:
            errors.append(f'[Law 11b-i Base Catch] {name} form {form} is wild in no act')
    for root, areas in family_areas.items():
        if len(areas) < 2 and norm_key(name_of(root)) not in LAW8Y_MULTI_AREA_EXEMPT_FAMILIES:
            errors.append(f'[Law 11b-ii Two Areas] {name_of(root)} lives only in {next(iter(areas))}')
    for (act, index), areas in act_areas.items():
        if len(areas) > LAW8Y_MAX_AREAS_PER_SPECIES:
            errors.append(f'[Law 11b-iii Monoculture] {act} repeats {name_of(index)} in {len(areas)} areas')
    return errors
