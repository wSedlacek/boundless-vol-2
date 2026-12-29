"""Unwritten encounter sources. Keep capture flags stable when moving a species."""
import json
import re
import struct
from pathlib import Path

from tools.unwritten import wild_laws

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data/unwritten'
RESERVED = 0x3EFF
KANTO_FLAGS = range(0x3EC0, 0x3ECE)


def load():
    return json.loads((DATA / 'placements.json').read_text())


def species(name):
    return wild_laws.facts({'name': name})['i']


def reservations(plan):
    return {name for group in plan['sinnoh'].values() for name in group}


def reachable(seeds):
    """Follow forward evolution edges only, including branches and multi-stage lines."""
    rows, core = wild_laws.guide_data()
    edges = core['EVO_EDGES']
    available = {key for key, item in core['ITEMS_DB'].items() if len(item) > 4 and item[4]}
    permanent = {row['i'] for row in rows.values()}
    result = set(seeds)
    pending = list(result)
    while pending:
        for target, _, item, *_ in edges.get(str(pending.pop()), ()):
            if target in permanent and target not in result and (not item or item in available):
                result.add(target)
                pending.append(target)
    return result


def all_postgame_sites(plan):
    return [*plan['postgame'], *plan.get('kanto_postgame', ())]


def available_dex(plan, statics, wild):
    seeds = set(wild)
    seeds.update(r['species_id'] for r in statics['linked_statics'] if r['stage'] != 'suppressed_unwritten')
    seeds.update(species(n) for n in plan['inherited'])
    seeds.update(species(n) for g in all_postgame_sites(plan) for n in g['captures'])
    seeds.add(species(plan['ending_gift']['species']))
    obtained = reachable(seeds)
    return {row['d'] for row in wild_laws.guide_data()[0].values() if row['i'] in obtained}


def audit(plan, manifest, statics, wild):
    errors = []
    reserved = reservations(plan)
    rows = statics['linked_statics']
    linked = {r['species'] for r in rows if r['stage'] != 'suppressed_unwritten'}
    sites = all_postgame_sites(plan)
    names = [n for g in sites for n in g['captures']]
    flags = [int(f, 16) for g in sites for f in g['captures'].values()]
    gift = plan['ending_gift']
    flags.append(int(gift['flag'], 16))
    if (gift['species'] != 'Celebi' or gift['level'] != 5 or int(gift['flag'], 16) != 0x3EB1
            or 'Celebi' in set(names) | linked | set(plan['inherited'])):
        errors.append('Celebi must be the one-time true ending gift')
    actors = [(g['zone'], g.get('uid')) for g in plan['postgame']]
    actors.extend((zone, uid) for group in plan['reserved_actors'].values() for zone, uid, _ in group)
    kanto_pos = [(g['map'], g['x'], g['z']) for g in plan.get('kanto_postgame', ())]
    patches = json.loads((ROOT / 'data/unwritten/base/trades_gifts.json').read_text())
    inherited = {(r['species'], r['scr_id']) for key, opcode in [('static_patches', 372), ('gift_patches', 268)]
                 for r in patches[key] if r['opcode'] == opcode}
    for name, script in plan['inherited'].items():
        if (name, script) not in inherited or name in linked:
            errors.append(f'Invalid inherited encounter for {name}')
    if len(flags) != len(set(flags)) or any(not 0x3E80 <= f < RESERVED or f in KANTO_FLAGS for f in flags):
        errors.append('Duplicate or out-of-range postgame capture flag')
    if (len(actors) != len(set(actors)) or len(kanto_pos) != len(set(kanto_pos))
            or any(not g['captures'] or not g['location'] or not 1 <= g['level'] <= 95 for g in sites)):
        errors.append('Invalid or duplicate postgame encounter site')
    if len(set(names)) != len(names) or set(names) & (linked | set(plan['inherited'])):
        errors.append('Duplicate static encounter across acts')
    if (len(reserved) != sum(map(len, plan['sinnoh'].values())) or set(plan['reserved_actors']) != reserved
            or not reserved <= set(manifest['legendary_and_mythical_acts']) | set(manifest['gen6_to_9_legendary_shrines'])):
        errors.append('Sinnoh reservations and retired actors disagree')
    native = (ROOT / 'compat/unwritten/src/unwritten_save_timeskip.c').read_text()
    table = native.split('kUnwrittenSuppressedBw2Flags[] = {')[1].split('};')[0]
    suppressed = {int(f, 16) for f in re.findall(r'0x[\da-fA-F]+', table)}
    for row in rows:
        if row['stage'] == 'bw2_postgame' and int(row['bw2_flag'], 16) in suppressed:
            errors.append(f"{row['species']} has a suppressed Act II encounter")
    if suppressed.intersection(flags):
        errors.append('A postgame capture flag is permanently suppressed')
    for item in statics['era_exclusive_statics']['bw2_exclusive']:
        if item['species'] not in linked or int(item['bw2_flag'], 16) in suppressed:
            errors.append(f"Inactive Act II exclusive: {item['species']}")
    acts = manifest['legendary_and_mythical_acts']
    for name, act in acts.items():
        if (act == 'Continue after true ending') != (name == gift['species']):
            errors.append(f'Wrong ending gift assignment for {name}')
        if (act == 'Sinnoh (reserved)') != (name in reserved) or (act == 'Postgame') != (name in names):
            errors.append(f'Wrong placement for {name}: {act}')
    catalog = list(acts) + manifest['gen6_to_9_legendary_shrines']
    for key in ('non_legendary_families', 'gen6_to_9_non_legendary_families'):
        catalog.extend(n for family in manifest[key] for n in family)
    if {wild_laws.facts({'name': n})['d'] for n in catalog} != set(range(1, 1026)):
        errors.append('Manifest does not cover National Dex IDs 1 to 1025')
    obtained = available_dex(plan, statics, wild)
    for name in catalog:
        if (wild_laws.facts({'name': name})['d'] in obtained) == (name in reserved):
            errors.append(f'{name}: reserved but available' if name in reserved else f'{name}: no acquisition path')
    return errors


def encounter(sb, site):
    from tools.unwritten import kanto as k

    sb.work_cmp_const(k.UNWRITTEN_WORK_CAMPAIGN_STAGE, k.STAGE_TRUE_ENDING)
    sb.jump_if(k.CMP_LT, 'original')
    for name, raw in site['captures'].items():
        flag = int(raw, 16)
        sb.if_flag(flag, f'next{flag}')
        sb.actors_pause()
        sb.ask(name, 'done')
        sb.pokemon_cry(species(name))
        sb.op(k.OP_WILD_BATTLE, species(name), site['level'], 1)
        sb.op(k.OP_WILD_IS_VICTORY, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(k.CMP_NE, 'lost')
        sb.op(k.OP_WILD_RESULT, 0x8010)
        sb.work_cmp_const(0x8010, k.WILD_RESULT_CAUGHT)
        sb.jump_if(k.CMP_NE, 'retry')
        sb.flag_set(flag)
        if name == next(reversed(site['captures'])):
            sb.actor_delete(site['uid'])
        sb.jump('retry')
        sb.label(f'next{flag}')
    sb.label('original')
    sb.halt()
    sb.label('retry')
    sb.op(k.OP_WILD_BATTLE_END)
    sb.label('done')
    sb.finish()
    sb.label('lost')
    sb.op(k.OP_WILD_LOSE)
    sb.halt()


def install(scripts, texts, entities, zones):
    """Rebind existing map positions after story edits, independent of removed quest flags."""
    from tools.unwritten import kanto as k
    from tools.unwritten.story_scripts import _append_texts, build_entity_table, parse_entity_table

    plan = load()
    for name, script in plan['inherited'].items():
        sid = species(name)
        if name == 'Kubfu':
            expected = struct.pack('<HHH', 268, 0x8010, sid)
        else:
            expected = struct.pack('<HH', 372, sid)
        if expected not in scripts[script] or not any(z[4] == script for z in zones):
            raise ValueError(f'Missing inherited source for {name} in script {script}')

    def edit(zone, uid, flag, entry=None, expected=None, shared=False):
        eid = zones[zone][12]
        data = parse_entity_table(entities[eid])
        index, = [i for i, npc in enumerate(data['npcs']) if struct.unpack_from('<H', npc)[0] == uid]
        npc = bytearray(data['npcs'][index])
        if expected is not None and struct.unpack_from('<H', npc, 8)[0] != expected:
            raise ValueError(f'Wrong encounter actor in zone {zone}, uid {uid}')
        struct.pack_into('<HH', npc, 8, flag, entry or 0)
        if shared:
            struct.pack_into('<H', npc, 2, 110)  # A field Poké Ball marks a sequence of encounters.
        data['npcs'][index] = bytes(npc)
        entities[eid] = build_entity_table(data)

    for actors in plan['reserved_actors'].values():
        for zone, uid, flag in actors:
            edit(zone, uid, RESERVED, expected=int(flag, 16))
    for site in plan['postgame']:
        zone = site['zone']
        scr, _, txt = zones[zone][4:7]
        captures = site['captures']
        messages = [f"Challenge {n}?" for n in captures]
        texts[txt], ids = _append_texts(texts[txt], messages)
        msg = dict(zip(captures, ids, strict=True))

        def builder(msg=msg):
            return k.KantoScript(msg)

        def battle(sb, site=site):
            encounter(sb, site)

        scripts[scr], entry, _ = k.append_script_entry(scripts[scr], battle, builder)
        edit(zone, site['uid'], int(next(reversed(captures.values())), 16),
             entry, int(site['original_flag'], 16), len(captures) > 1)
    return sum(len(g['captures']) for g in plan['postgame'])


def guide_index(plan):
    return {
        'endingGift': {'id': species(plan['ending_gift']['species']), 'level': plan['ending_gift']['level']},
        'excludedTables': sorted(wild_laws.W2_ONLY_ENC_IDS),
        'reserved': sorted(map(species, reservations(plan))),
        'sites': [
            *[{'location': g['location'], 'level': g['level'], 'ids': list(map(species, g['captures'])),
               'region': 'johto' if g['zone'] >= 1024 else 'unova'} for g in plan['postgame']],
            *[{'location': g['location'], 'level': g['level'], 'ids': list(map(species, g['captures'])),
               'region': 'kanto'} for g in plan.get('kanto_postgame', ())],
        ],
        'sinnohSites': [{'location': loc, 'ids': list(map(species, names))}
                        for loc, names in plan['sinnoh'].items()],
    }


def check_gifts(scripts, present, entities, zone_data, zone_struct):
    from tools.unwritten.field_events import script_entries
    script = scripts[zone_struct.unpack_from(zone_data, 152 * zone_struct.size)[4]]
    start, end = script_entries(script)[:2]
    for sid in (511, 513, 515):
        if struct.pack('<5H', 268, 0x8010, sid, 0, 10) not in script[start:end]:
            raise ValueError(f'Missing Dreamyard gift branch for {sid}')

    check_celebi_continue(scripts, present, entities)


def check_celebi_continue(scripts, present, entities):
    from tools.unwritten import story_finale as finale
    from tools.unwritten import story_scripts as story
    from tools.unwritten.field_events import script_entries

    for bank, scr, init, work, values in (
        (scripts, finale.NUVEMA_HOME_SCR, finale.NUVEMA_HOME_INIT, finale.EPILOGUE_PENDING, (finale.HILBERT,)),
        (scripts, finale.BEDROOM_SCR, finale.BEDROOM_INIT, finale.EPILOGUE_PENDING, (finale.BOTH,)),
        (present, story.ASPERTIA_HOUSE_SCR, finale.ASPERTIA_HOME_INIT, finale.ASPERTIA_EPILOGUE_PENDING, (finale.ROSA,)),
    ):
        entries = script_entries(bank[scr])
        kind, offset = struct.unpack_from('<HI', bank[init])
        triggers = b''.join(struct.pack('<3H', work, value, len(entries)) for value in values)
        if kind != 1 or not bank[init][6 + offset:].startswith(triggers):
            raise ValueError(f'Missing Continue trigger in home scene {init}')
        if not bank[scr][entries[-1]:].startswith(struct.pack('<3H', story.OP_WORK_SET_CONST, work, 0)):
            raise ValueError(f'Home scene {scr} must clear its trigger on first use')
    room = entities[finale.NUVEMA_HOME_ENT]
    if room[4 + struct.unpack_from('<I', room)[0]:] != scripts[finale.NUVEMA_HOME_INIT]:
        raise ValueError('Missing Continue trigger in Nuvema home entities')

    gift = load()['ending_gift']
    sid, level, flag = species(gift['species']), gift['level'], int(gift['flag'], 16)
    give = struct.pack('<5H', story.OP_POKEMON_PARTY_ADD, 0x8010, sid, 0, level)
    if any(give in script for script in (scripts[story.BW1_ACCUMULA_SCR], scripts[finale.NUVEMA_HOME_SCR],
                                          present[story.ASPERTIA_HOUSE_SCR])):
        raise ValueError('Only the bedroom scene can give Celebi on Continue')
    if scripts[finale.BEDROOM_SCR].count(give) != 1:
        raise ValueError('Missing bedroom Celebi gift')
    # Existing clears can still recover an unclaimed gift, but only for Neither.
    shrine = present[story.ILEX_FOREST_SCR]
    offset = 0
    for command in (struct.pack('<4HB', story.OP_WORK_CMP_CONST, story.UNWRITTEN_WORK_IDEOLOGY_CHOICE,
                                 story.IDEOLOGY_NEGATED, story.OP_JUMP_IF, story.CMP_NE),
                    struct.pack('<3H', story.OP_FLAG_GET, flag, 0x8010), give,
                    struct.pack('<5H', story.OP_POKEMON_BOX_ADD, 0x8010, sid, 0, level),
                    struct.pack('<2H', story.OP_FLAG_SET, flag)):
        pos = shrine.find(command, offset)
        if pos < 0:
            raise ValueError('Missing guarded Celebi recovery at the Ilex shrine')
        offset = pos + len(command)


def check_packed_wild(wild):
    from tools.unwritten.build_dex_manifest import load as read
    issues = audit(load(), read('unwritten/trilogy_dex_manifest.json'), read('unwritten/statics.json'), wild)
    if issues:
        raise ValueError('Packed encounters: ' + ', '.join(issues))
