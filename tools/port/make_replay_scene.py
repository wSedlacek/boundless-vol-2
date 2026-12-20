#!/usr/bin/env python3
"""Make an isolated, synthetic flat-ground BW2 scene fixture under build/.

This changes saved location and the matching map-gimmick initialization only.
It does not establish story progression, travel correctness, or scene suitability.
The caller must inspect the resulting runtime state before accepting a UI gate.
"""

import argparse
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import struct
import subprocess

from save_image import BLOCKS, COPY_BYTES, CRC_OFFSET, CRC_BYTES, SAVE_BYTES, crc, inspect
import sys as _sys; _root = str(Path(__file__).resolve().parents[2]); (_root in _sys.path or _sys.path.insert(0, _root))
from tools.workspace import resolve_upstream_dir

ROOT = Path(__file__).resolve().parents[2]


def zone_names(text):
    """Parse the pinned enum list, including comments and explicit values."""
    names = {}
    value = -1
    for line in text.splitlines():
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        fields = line.split('=', 1)
        value = int(fields[1].strip(), 0) if len(fields) == 2 else value + 1
        name = fields[0].strip()
        if name in names or value in names.values():
            raise ValueError('duplicate zone name or value')
        names[name] = value
    return names


def coordinate(text):
    try:
        value = Decimal(str(text)) * 65536
        if not value.is_finite() or value != value.to_integral_value() or not 0 <= value <= 0x7fffffff:
            raise ValueError()
        return int(value)
    except (InvalidOperation, ValueError):
        raise ValueError('tile coordinate must be a nonnegative, exactly representable signed fx32 value') from None


def derive_scene(image, zone, gimmick, tile_x, tile_z):
    copies = inspect(image)
    if any(copy['layout'] != 'cartridge' or copy['bad_blocks'] for copy in copies):
        raise ValueError('both source copies must have valid cartridge layouts and CRCs')
    if not 0 <= zone <= 0xffff or not -1 <= gimmick <= 0x7fffffff:
        raise ValueError('invalid zone or gimmick ID')
    x, z = coordinate(tile_x), coordinate(tile_z)
    output = bytearray(image)
    for base in (0, COPY_BYTES):
        # PlayerSave.location has independently audited retail offsets.
        location = base + BLOCKS[28][0] + 0x80
        struct.pack_into('<H', output, location, zone)
        struct.pack_into('<iii', output, location + 4, x, 0, z)
        output[location + 16:location + 28] = bytes(12)  # rail, rotation, isRail, exState
        # Match GimmickState_SetID: reset work, preserve the two flag areas.
        state = base + BLOCKS[48][0]
        struct.pack_into('<i', output, state, gimmick)
        output[state + 4:state + 0x84] = bytes(0x80)
        for index in (28, 48):
            offset, size = BLOCKS[index]
            start = base + offset
            checksum = crc(output[start:start + size])
            struct.pack_into('<H', output, start + size + 2, checksum)
            struct.pack_into('<H', output, base + CRC_OFFSET + index * 2, checksum)
        table = output[base + CRC_OFFSET:base + CRC_OFFSET + CRC_BYTES]
        struct.pack_into('<H', output, base + SAVE_BYTES - 2, crc(table))
    if any(copy['layout'] != 'cartridge' or copy['bad_blocks'] for copy in inspect(output)):
        raise ValueError('derived fixture failed CRC validation')
    return bytes(output)


def pinned_metadata():
    lock = json.loads((ROOT / 'upstream.lock').read_text())
    commit = lock['sources']['pokebw2']['commit']
    def read(path):
        return subprocess.check_output(['git', '-C', str(resolve_upstream_dir('pokebw2')),
                                        'show', f'{commit}:{path}'], text=True)
    names = zone_names(read('generated/zones.txt'))
    table = json.loads(read('res/field/zone_gimmicks/zone_gimmicks.json'))
    # The schema's sole list contains rows of named zones and numeric gimmicks.
    rows = next(value for value in table.values() if isinstance(value, list))
    gimmicks = {row['zone']: row['gimmick'] for row in rows}
    return commit, names, gimmicks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', type=Path, required=True)
    parser.add_argument('--zone', required=True, help='pinned ZONE_ enum name')
    parser.add_argument('--tile-x', required=True)
    parser.add_argument('--tile-z', required=True)
    parser.add_argument('--output', type=Path, required=True, help='new .sav beneath build/')
    args = parser.parse_args()
    output = args.output.resolve()
    if output.suffix != '.sav' or not output.is_relative_to((ROOT / 'build').resolve()):
        parser.error('--output must be a new .sav beneath build/')
    metadata = output.with_suffix('.json')
    if output.exists() or metadata.exists():
        parser.error('output or metadata already exists; choose a new fixture name')
    commit, names, gimmicks = pinned_metadata()
    if args.zone not in names:
        parser.error('unknown pinned zone name')
    source = args.save.read_bytes()
    gimmick = gimmicks.get(args.zone, -1)
    result = derive_scene(source, names[args.zone], gimmick, args.tile_x, args.tile_z)
    sha = lambda data: hashlib.sha256(data).hexdigest()
    report = {
        'scope': 'Synthetic flat-ground UI scene; not story/travel acceptance. Runtime inspection required.',
        'source': str(args.save.resolve()), 'source_sha256': sha(source),
        'source_commit': commit, 'derived_sha256': sha(result),
        'zone': args.zone, 'zone_id': names[args.zone], 'gimmick_id': gimmick,
        'tile': [args.tile_x, args.tile_z], 'world_y': 0,
        'modified_blocks': [28, 48], 'gimmick_flags_preserved': True,
        'progression_party_items_unchanged': True, 'copies': inspect(result),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('xb') as stream:
        stream.write(result)
    with metadata.open('x') as stream:
        stream.write(json.dumps(report, indent=2) + '\n')
    print(f'{output}\nSHA-256 {sha(result)}')


if __name__ == '__main__':
    main()
