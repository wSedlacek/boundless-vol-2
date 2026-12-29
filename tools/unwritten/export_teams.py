"""Export the same trilogy sets used by the game into the guide's trainer slots."""
import json

from tools.guide.campaign_facts import specialist_note
from tools.unwritten.base_lib import challenge_team, personal_index_for
from tools.unwritten.teams import DATA, campaign_trainers


def export_teams(lookup, personal, mega_forms, mega_abilities, spread, gender):
    teams = campaign_trainers()
    tips = json.loads((DATA / 'unwritten/route_tactics.json').read_text())['tips']
    for trainer in list(teams.values()):
        if plan := trainer.get('challenge'):
            teams[plan['party_id']] = challenge_team(trainer)

    lib = DATA.parent / 'web/src/lib'
    # Share the battle's name, zone offset and format, never its moves or stats.
    labels = json.loads(next((DATA.parent / 'web/public/data').glob('tr_mons.*.json')).read_text())
    records = {}
    for tid, trainer in teams.items():
        for slot, mon in enumerate(trainer['pokemon']):
            rom_species = lookup.rom_species(mon['species'])
            form = mon.get('form', 0)
            item = mon.get('item') or ''
            pair = rom_species, lookup.item_id(item) if item else 0
            idx = personal_index_for(personal, rom_species, mega_forms.get(pair, form))
            stats = spread(tid, slot, mon, rom_species, form, item)
            row = dict(i=idx, lv=mon['level'], g=gender(tid, slot, idx),
                       ab=mega_abilities.get(pair, mon.get('ability', '')), it=item,
                       mvs=[lookup.move_id(m) for m in mon['moves']], bs=stats['bases'],
                       st=stats['stats'], tr3=stats['tr3'], mg=int(stats['is_mega']),
                       nat=stats['nature'], pi=stats['plus_i'], mi=stats['minus_i'],
                       iv=stats['ivs'], ev=stats['evs'], sh=int(stats['is_shiny']))
            if stats['is_mega']:
                row['preMegaSpe'] = personal.files[personal_index_for(personal, rom_species, form)][3]
            if trainer.get('challenge') and tid == trainer['id']:
                alt = trainer['challenge']['sets'][slot]
                row['challenge'] = dict(it=alt['item'] or '', mvs=[lookup.move_id(m) for m in alt['moves']])
            if not slot and tid == trainer['id']:
                # These replace the advice written for Vol. II's team in the same trainer slot.
                if plan := trainer.get('challenge'):
                    row['tough'] = {k: plan[k] for k in ('title', 'plan', 'responses')}
                    if tip := tips.get(str(tid)):
                        row['tough']['tip'] = tip
                if lesson := trainer.get('lesson'):
                    row['lesson'] = specialist_note(trainer['pokemon'][lesson['slot']]['species'], lesson['mechanic'])
            key = f'{tid}:{slot}'
            row.update(tid=tid, tr=trainer['name'], md=trainer['mode'], f=trainer['battle_format'].upper())
            row.update({k: v for k, v in labels.get(key, {}).items() if k in ('tr', 'md', 'dd', 'f')})
            records[key] = row
    if missing := labels.keys() - records.keys():
        raise ValueError(f'Unmapped trainer slots: {sorted(missing)}')

    (lib / 'unwritten-parties.json').write_text(json.dumps(records, separators=(',', ':')) + '\n')
    print(f'Exported {len(records)} trilogy trainer slots')
