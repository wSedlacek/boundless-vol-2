"""Compile all three acts from edition-specific party data."""
import json
import struct
from pathlib import Path

import ndspy.narc

from tools.vol3.trainer_profiles import build_tr3d_trainer_block, personal_stats
from tools.vol2.vol2_lib import (
    BB2Lookup, TR3D_FILE_IDX, TR3D_MAGIC, TR3D_STRIDE, TR3D_TRAINER_COUNT, encode_trainer, sync_boss_trainer_overrides,
)

DATA = Path(__file__).resolve().parents[2] / 'data'


def act_one_teams():
    data = json.loads((DATA / 'vol3/act_one_trainers.json').read_text())
    aces = {}
    for area in data['routes']:
        for tid, level in area['aces'].items():
            if int(tid) in aces or not 1 <= level <= 100:
                raise ValueError(f"Invalid Act I route level in {area['area']} for trainer {tid}")
            aces[int(tid)] = level
    return aces, {int(tid): party for tid, party in data['guests'].items()}


def encode_guests(rom, guests, headers):
    lookup = BB2Lookup(rom)
    personal = ndspy.narc.NARC(rom.getFileByName('a/0/1/6'))
    _, parties = act_one_teams()
    return {
        tid: encode_trainer(headers[guest.source], {
            'id': tid, 'pokemon': parties[tid], 'money': headers[guest.source][17],
        }, lookup, personal)
        for tid, guest in guests.items()
    }


def reunion_bosses():
    overlay = json.loads((DATA / 'vol3/johto_trilogy_overlay.json').read_text())
    return {boss['tid']: boss['level_delta'] for boss in overlay['boss_escalations']}


def campaign_trainers():
    """Keep map identities, rewards and branch IDs stable across editions."""
    source = json.loads((DATA / 'vol3/trainer_teams.json').read_text())
    result = {}
    reunion = reunion_bosses()
    for region in ('unova', 'johto', 'routes'):
        table = json.loads((DATA / f'vol2/trainers_{region}.json').read_text())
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
                trainer['challenge'] = {**plan, 'sets': entry['challenge']}
            if tid in reunion:
                for member in party:
                    member['level'] += reunion[tid]
            result[tid] = trainer
    if source:
        raise ValueError(f'Unknown trilogy trainers: {list(source)}')
    return result


def verify_vol2_parties(files):
    header = struct.pack('<4sHHII', TR3D_MAGIC, 1, TR3D_TRAINER_COUNT, TR3D_STRIDE, 0)
    if (len(files) != TR3D_FILE_IDX + 1 or files[-1][:16] != header
            or len(files[-1]) != 16 + TR3D_TRAINER_COUNT * TR3D_STRIDE):
        raise ValueError('Expected a compiled Vol. II trainer archive with a complete TR3D table')


def compile_teams(rom):
    """Rebuild both NARCs, including alternate parties and slot-specific EVs."""
    def archive(path):
        return ndspy.narc.NARC(rom.getFileByName(path))

    headers, parties = archive('a/0/9/1'), archive('a/0/9/2')
    verify_vol2_parties(parties.files)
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
    stats = personal_stats(personal.files)
    footer = bytearray(parties.files[-1])
    for tid in reunion:
        party = [(lookup.rom_species(m['species']), m['level']) for m in trainers[tid]['pokemon']]
        def trained(team):
            categories = [{moves.files[lookup.move_id(move)][2] for move in mon['moves']} for mon in team]
            return build_tr3d_trainer_block(stats, party, is_boss=True, is_johto_boss=True, categories=categories)

        block = bytearray(trained(trainers[tid]['pokemon']))
        offset = 16 + tid * 288
        # The native loader reads the alternate party ID from Challenge slot zero.
        source = struct.unpack_from('<H', footer, offset + 206)[0]
        if source:
            alternate = trained(trainers[tid]['challenge']['sets'])
            footer[16 + source * 288:16 + (source + 1) * 288] = alternate
            block[192:] = alternate[192:]
            struct.pack_into('<H', block, 206, source)
        footer[offset:offset + 288] = block
    parties.files[-1] = bytes(footer)
    return headers, parties
