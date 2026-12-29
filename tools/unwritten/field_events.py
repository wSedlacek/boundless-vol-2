"""Index the map interactions and automatic scene hooks of a Gen V field script bank."""
from __future__ import annotations

import struct
from collections import Counter
from typing import NamedTuple

from tools.unwritten.unwritten_layout import (
    UNWRITTEN_BW1_ENTITY_BASE, UNWRITTEN_BW1_SCRIPT_FILE_BASE, UNWRITTEN_BW1_TEXT_BANK_BASE,
    UNWRITTEN_BW1_TRAINER_BASE, UNWRITTEN_BW1_ZONE_BASE,
)


class Event(NamedTuple):
    kind: str
    script: int
    x: int | None = None
    z: int | None = None
    actor: int | None = None


def map_events(blob: bytes, init: bytes):
    if len(blob) >= 8:
        bg, actors, warps, triggers = blob[4:8]
        off = 8
        for _ in range(bg):
            script, _, _, rail, x, z = struct.unpack_from('<4Hii', blob, off)
            off += 20
            if script:
                yield Event('inspect', script, None if rail else x, None if rail else z)
        for _ in range(actors):
            uid, _, _, _, _, script, rail, x, z = struct.unpack_from('<6H12xIHH', blob, off)
            off += 36
            if script:
                yield Event('talk', script, None if rail else x, None if rail else z, uid)
        off += warps * 20
        for _ in range(triggers):
            script, x, z = struct.unpack_from('<H8xHH', blob, off)
            off += 22
            if script:
                yield Event('step', script, x, z)
    off = 0
    while off + 2 <= len(init):
        mode = struct.unpack_from('<H', init, off)[0]
        if not mode:
            break
        value = struct.unpack_from('<I', init, off + 2)[0]
        off += 6
        if mode != 1:
            yield Event('enter', value & 0xffff)
        elif value:
            pos = off + value
            while struct.unpack_from('<H', init, pos)[0]:
                yield Event('scene', struct.unpack_from('<H', init, pos + 4)[0])
                pos += 6


def resolve(script, zone, globals_):
    if 0 < script < 2000:
        return zone[4], script - 1
    for row in globals_:
        if row['start'] <= script <= row['end']:
            return row['raw_file_id'], script - row['start']
    raise ValueError(f'Unknown script {script}')


def entry_offset(blob, index):
    pos = index * 4
    target = pos + 4 + struct.unpack_from('<I', blob, pos)[0]
    if target + 2 > len(blob) or target < pos + 4:
        raise ValueError(f'Invalid field script entry {index} at {target} of {len(blob)}')
    return target


def script_entries(blob):
    """Offsets are relative to the end of each pointer. The hidden-item bank has no sentinel."""
    offsets = []
    limit = len(blob)
    for pos in range(0, len(blob) - 3, 4):
        if pos >= limit or struct.unpack_from('<H', blob, pos)[0] == 0xFD13:
            break
        target = entry_offset(blob, pos // 4)
        limit = min(limit, target)
        offsets.append(target)
    return offsets


def audit_events(source, packed, globals_, zone_struct):
    scripts, text, entities, zones = source
    out_scripts, out_text, out_entities, out_zones = packed
    for label, files, merged, base in (
        ('script', scripts, out_scripts, UNWRITTEN_BW1_SCRIPT_FILE_BASE),
        ('dialogue', text, out_text, UNWRITTEN_BW1_TEXT_BANK_BASE),
    ):
        if merged[base:base + len(files)] != files:
            raise ValueError(f'Incomplete Act I {label} archive')
    banks = {zone[4] for zone in zone_struct.iter_unpack(zones)}
    banks.update(row['raw_file_id'] for row in globals_)
    entries = {file: script_entries(scripts[file]) for file in banks}
    total = 0
    for i, zone in enumerate(zone_struct.iter_unpack(zones)):
        dst = zone_struct.unpack_from(out_zones, (i + UNWRITTEN_BW1_ZONE_BASE) * zone_struct.size)
        if (dst[4], dst[5], dst[6], dst[12]) != (
            zone[4] + UNWRITTEN_BW1_SCRIPT_FILE_BASE, zone[5] + UNWRITTEN_BW1_SCRIPT_FILE_BASE,
            zone[6] + UNWRITTEN_BW1_TEXT_BANK_BASE, zone[12] + UNWRITTEN_BW1_ENTITY_BASE,
        ):
            raise ValueError(f'Incorrect field event links in zone {i}')
        actual = Counter(map_events(out_entities[dst[12]], out_scripts[dst[5]]))
        for event in map_events(entities[zone[12]], scripts[zone[5]]):
            file, index = resolve(event.script, zone, globals_)
            if index >= len(entries[file]):
                raise ValueError(f'Invalid script entry {file}.{index} in zone {i}')
            target = event
            if 3000 <= event.script < 7000:
                target = event._replace(script=event.script + UNWRITTEN_BW1_TRAINER_BASE)
            if not actual[target]:
                raise ValueError(f'Missing {event} in zone {i}')
            actual[target] -= 1
            total += 1
    return dict(scripts=len(scripts), dialogue=len(text), zones=len(zones)//zone_struct.size, events=total,
                entries=sum(map(len, entries.values())))
