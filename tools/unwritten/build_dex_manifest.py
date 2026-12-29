#!/usr/bin/env python3
"""Refresh the parts of trilogy_dex_manifest.json that follow from the wild tables. Needs no ROM.

The families, legendary lists and succession notes are written by hand and kept. Everything else is
recomputed. validate_unwritten_trilogy.py fails when the committed manifest is out of date.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.unwritten import placements, wild_laws  # noqa: E402

DATA = ROOT / 'data'
MANIFEST = DATA / 'unwritten/trilogy_dex_manifest.json'
GEN5_LAST = 649


def load(name):
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def index_of(name):
    return wild_laws.facts({'name': name})['i']


def residents(slots):
    return {index_of(slot.get('name') or slot['species']) for slot in slots}


def succession(row, past, future):
    """Compare a shared route's residents in Act I and Act II."""
    names = wild_laws.name_of
    past_roots = {wild_laws.family_root(i) for i in past}
    future_roots = {wild_laws.family_root(i) for i in future}
    anchors = []
    for name, index in sorted((names(i), i) for i in future):
        ancestor = index
        while ancestor not in past and ancestor in wild_laws.parents():
            ancestor = wild_laws.parents()[ancestor]
        if ancestor in past and ancestor != index:
            anchors.append(f'{names(ancestor)} -> {name}')
        elif wild_laws.family_root(index) in past_roots:
            anchors.append(name)
    return {
        **row,
        'bw1_species': sorted(map(names, past)),
        'bw2_species': sorted(map(names, future)),
        'familiar_anchors': anchors,
        'migrated_out': sorted(names(i) for i in past if wild_laws.family_root(i) not in future_roots),
        'newcomers': sorted(names(i) for i in future if wild_laws.family_root(i) not in past_roots),
    }


def refresh(manifest):
    """Return `manifest` with every derived field recomputed from the wild tables."""
    act_one = {r['bw1_encounter_id']: r for r in load('unwritten/bw1_encounters.json')['routes']}
    act_two = {r['bw2_encounter_id']: r for r in load('unwritten/bw2_trilogy_overlay.json')['routes']}
    johto = {r['enc_id']: r for r in load('unwritten/johto_trilogy_overlay.json')['routes']}
    inherited = {r['enc_id']: r['methods'] for r in load('unwritten/base/encounters.json')['locations']}

    dex = {True: set(), False: set()}
    seeds = set()
    for act, _, name, form in wild_laws.trilogy_slots(act_one.values(), {**act_two, **johto}):
        row = wild_laws.facts({'name': name, 'form': form})
        seeds.add(row['i'])
        dex[act == 'Act I'].add(row['d'])
    obtained = placements.available_dex(placements.load(), load('unwritten/statics.json'), seeds)
    first, later = dex[True], dex[False]

    def early(numbers):
        return sum(n <= GEN5_LAST for n in numbers)

    def summary(families, legends):
        def count(names):
            return sum(wild_laws.facts({'name': n})['d'] in obtained for n in names)

        ordinary = [n for family in manifest[families] for n in family]
        return count(ordinary), count(manifest[legends]), len(ordinary) + len(manifest[legends])

    old_wild, old_legends, old_total = summary('non_legendary_families', 'legendary_and_mythical_acts')
    new_wild, new_legends, new_total = summary('gen6_to_9_non_legendary_families', 'gen6_to_9_legendary_shrines')
    rows = []
    for row in manifest['shared_route_succession']:
        now = row['bw2_encounter_id']
        then = act_one[row['bw1_encounter_id']]
        past = then.get('grass_slots') or then['dark_grass_slots']
        future = act_two.get(now, {}).get('grass_slots') or inherited[now].get('grass', ())
        rows.append(succession(row, residents(past), residents(future))
                    | {'has_unwritten_overlay': now in act_two})
    return {
        **manifest,
        'gen1_to_5_summary': {
            'total_species': old_total, 'wild_and_evo_obtainable': old_wild,
            'legendary_and_mythical_statics': old_legends, 'total_obtainable': old_wild + old_legends,
            'bw1_direct_wild_count': early(first), 'bw2_johto_direct_wild_count': early(later),
            'trilogy_union_wild_count': early(first | later),
        },
        'gen6_to_9_summary': {
            'total_species': new_total, 'wild_and_evo_obtainable': new_wild,
            'legendary_paradox_statics': new_legends, 'total_obtainable': new_wild + new_legends,
            'bw1_direct_wild_count': len(first) - early(first),
        },
        'trilogy_total_summary': {'total_species': old_total + new_total, 'total_obtainable': old_wild + old_legends + new_wild + new_legends},
        'shared_route_succession': rows,
    }


def main():
    current = json.loads(MANIFEST.read_text(encoding='utf-8'))
    updated = refresh(current)
    if updated == current:
        print(f'{MANIFEST.relative_to(ROOT)} is up to date')
        return
    MANIFEST.write_text(json.dumps(updated, indent=2) + '\n', encoding='utf-8')
    print(f'Refreshed {MANIFEST.relative_to(ROOT)}. Reread any succession_note whose route changed.')


if __name__ == '__main__':
    main()
