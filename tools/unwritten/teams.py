"""Compile all three acts from edition-specific party data."""
import hashlib
import json
import struct
from pathlib import Path

import ndspy.narc

from tools.unwritten.unwritten_layout import UNWRITTEN_JOHTO_EXTRA_COUNT, UNWRITTEN_KANTO_TRAINER_BASE, UNWRITTEN_KANTO_TRAINER_COUNT
from tools.unwritten.base_lib import (
    BB2Lookup, TR3D_FILE_IDX, TR3D_MAGIC, TR3D_STRIDE, TR3D_TRAINER_COUNT, encode_trainer, sync_boss_trainer_overrides,
)

DATA = Path(__file__).resolve().parents[2] / 'data'


def gym_partners():
    rows = json.loads((DATA / 'unwritten/gym_partners.json').read_text())
    if [t['id'] for t in rows] != list(range(1332, 1341)):
        raise ValueError('Gym partners must fit between the base trainer bank and Act I guests')
    return rows


def trainer_source_digest():
    """Bind the packed encounter sample to its team, placement and script sources."""
    root = DATA.parent
    paths = [*DATA.glob('unwritten/base/trainers_*.json'), *DATA.glob('unwritten/*trainers*.json'),
             *DATA.glob('unwritten/story/**/*.json'), *Path(__file__).parent.glob('story*.py')]
    paths.extend(DATA / 'unwritten' / name for name in (
        'gym_partners.json', 'trainer_teams.json', 'johto_trilogy_overlay.json', 'field_events.json'))
    paths.extend(Path(__file__).with_name(name) for name in (
        'teams.py', 'base_lib.py', 'team_design.py', 'build_unwritten_pak.py', 'johto_trainers.py',
        'trainer_profiles.py', 'apply_heartfelt_maps.py', 'field_events.py', 'unwritten_layout.py'))
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def kanto_trainers():
    rows = json.loads((DATA / 'unwritten/kanto_trainers.json').read_text())
    end = UNWRITTEN_KANTO_TRAINER_BASE + UNWRITTEN_KANTO_TRAINER_COUNT
    if end > 2000 or [t['id'] for t in rows] != list(range(UNWRITTEN_KANTO_TRAINER_BASE, end)):
        raise ValueError('Kanto trainers must follow Act I and stay below script ID 5000')
    teams = {tuple(sorted(m['species'] for m in t['pokemon'])) for t in rows}
    if len(teams) != len(rows) or len({t['name'] for t in rows}) != len(rows):
        raise ValueError('Duplicate Kanto trainer name or lineup')
    return rows


JOHTO_LOCATIONS = {
    1036: 'Route 32', 1039: 'Route 34', 1041: 'Route 35', 1045: 'Route 38', 1046: 'Route 39',
    1061: 'Route 40', 1080: 'Route 41', 1050: 'Route 42', 1052: 'Route 43', 1054: 'Route 44',
    1168: 'Route 45', 1238: 'Ice Path 1F', 1239: 'Ice Path B1F', 1219: 'Victory Road 1F', 1222: 'Mt. Mortar 1F Back',
}


def johto_extra_trainers():
    rows = json.loads((DATA / 'unwritten/johto_extra_trainers.json').read_text())
    start = UNWRITTEN_KANTO_TRAINER_BASE + UNWRITTEN_KANTO_TRAINER_COUNT
    if [t['id'] for t in rows] != list(range(start, start + UNWRITTEN_JOHTO_EXTRA_COUNT)):
        raise ValueError('Johto challengers must follow Kanto in the trainer bank')
    if {t['zone'] for t in rows} != JOHTO_LOCATIONS.keys():
        raise ValueError('Missing or unknown Johto trainer location')
    teams = {tuple(sorted(m['species'] for m in t['pokemon'])) for t in rows}
    if len(teams) != len(rows) or len({t['name'] for t in rows}) != len(rows):
        raise ValueError('Duplicate Johto trainer name or lineup')
    return rows


def encode_regional_trainer(trainer, lookup, personal):
    # Bit 1 of the flags byte carries the ninth trainer class bit.
    cls = trainer['trainer_class']
    spec = {**trainer, 'trainer_class': cls & 255, 'money': 12}
    header, party = encode_trainer(bytes(20), spec, lookup, personal)
    return header[:16] + bytes([(cls >> 8) << 1]) + header[17:], party


def act_one_teams():
    data = json.loads((DATA / 'unwritten/act_one_trainers.json').read_text())
    aces = {}
    for area in data['routes']:
        for tid, level in area['aces'].items():
            if int(tid) in aces or not 1 <= level <= 100:
                raise ValueError(f"Invalid Act I route level in {area['area']} for trainer {tid}")
            aces[int(tid)] = level
    guests = {int(tid): party for tid, party in data['guests'].items()}
    return aces, guests, {int(tid): lineup for tid, lineup in data['lineups'].items()}


def encode_guests(rom, guests, headers):
    lookup = BB2Lookup(rom)
    personal = ndspy.narc.NARC(rom.getFileByName('a/0/1/6'))
    _, parties, _ = act_one_teams()
    return {
        tid: encode_trainer(headers[guest.source], {
            'id': tid, 'pokemon': parties[tid], 'money': headers[guest.source][17],
        }, lookup, personal)
        for tid, guest in guests.items()
    }


def reunion_bosses():
    overlay = json.loads((DATA / 'unwritten/johto_trilogy_overlay.json').read_text())
    return {boss['tid']: boss['level_delta'] for boss in overlay['boss_escalations']}


def campaign_trainers():
    """Keep map identities, rewards and branch IDs stable across editions."""
    source = json.loads((DATA / 'unwritten/trainer_teams.json').read_text())
    notes = json.loads((DATA / 'unwritten/route_tactics.json').read_text())
    tactics, lessons = notes['plans'], notes['lessons']
    result = {}
    reunion = reunion_bosses()
    for region in ('unova', 'johto', 'routes'):
        table = json.loads((DATA / f'unwritten/base/trainers_{region}.json').read_text())
        for base in table['trainers']:
            if base['role'] == 'unused_placeholder':
                continue
            tid = base['id']
            entry = source.pop(str(tid))
            party = entry['pokemon']
            if len(party) != len(base['pokemon']) or party == base['pokemon']:
                raise ValueError(f'Invalid or unchanged trilogy party {tid}')
            trainer = {**base, 'pokemon': party, 'format_flag': 3}
            if plan := base.get('challenge'):
                trainer['challenge'] = {**plan, **tactics.pop(str(tid)), 'sets': entry['challenge']}
            if lesson := lessons.pop(str(tid), None):
                trainer['lesson'] = lesson
            if tid in reunion:
                for member in party:
                    member['level'] += reunion[tid]
            result[tid] = trainer
    if source or tactics or lessons:
        raise ValueError(f'Unknown trilogy trainers: {[*source, *tactics, *lessons]}')
    return result


def verify_base_parties(files):
    header = struct.pack('<4sHHII', TR3D_MAGIC, 1, TR3D_TRAINER_COUNT, TR3D_STRIDE, 0)
    if (len(files) != TR3D_FILE_IDX + 1 or files[-1][:16] != header
            or len(files[-1]) != 16 + TR3D_TRAINER_COUNT * TR3D_STRIDE):
        raise ValueError('Expected a compiled Vol. II trainer archive with a complete TR3D table')


def compile_teams(rom):
    """Rebuild both NARCs, including alternate parties and slot-specific EVs."""
    def archive(path):
        return ndspy.narc.NARC(rom.getFileByName(path))

    headers, parties = archive('a/0/9/1'), archive('a/0/9/2')
    verify_base_parties(parties.files)
    personal = archive('a/0/1/6')
    lookup = BB2Lookup(rom)
    trainers = campaign_trainers()
    reunion = reunion_bosses()
    for tid, trainer in trainers.items():
        old = headers.files[tid]
        # The base ROM already applied prize amounts, AI, class and rewards.
        hdr, party = encode_trainer(old, {**trainer, 'money': old[17]}, lookup, personal)
        header = bytearray(old)
        header[0], header[3] = hdr[0], hdr[3]
        if tid in reunion:
            header[12] |= 7
        headers.files[tid] = bytes(header)
        parties.files[tid] = party
        if plan := trainer.get('challenge'):
            dst = plan['party_id']
            previous = struct.unpack_from('<H', parties.files[-1], 16 + tid * 288 + 206)[0]
            if previous != dst:
                raise ValueError(f'Unexpected challenge party for {tid}: {previous} != {dst}')
            headers.files[dst] = parties.files[dst] = b''

    moves = archive('a/0/2/1')
    sync_boss_trainer_overrides(parties, bytes(rom.arm9), trainers, lookup, personal,
                               moves, headers, archive('a/0/1/2'))
    return headers, parties
