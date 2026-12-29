"""Export the field event index from the player's Black cartridge. No script or dialogue bytes."""
from __future__ import annotations

import sys
from pathlib import Path
import json
import re
import struct

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.unwritten.build_unwritten_pak import (
    BW1_BLACK_US_SHA1, ZONE_STRUCT, extract_bw1_global_script_table,
    find_bw1_rom, ndspy, sha1_file,
)
from tools.unwritten.field_events import map_events, resolve, script_entries
from research.scripts.ingest_nds_roms import decode_gen5_text


def chapter(zone: int) -> int:
    # The map matrix also contains gates and interiors with no independent fly point.
    for number, ranges in enumerate((
        [(6, 15), (152, 152), (317, 320), (389, 405)],
        [(16, 27), (154, 154), (321, 325)],
        [(28, 61), (155, 155), (235, 237), (249, 251), (326, 328)],
        [(62, 95), (157, 161), (189, 190), (279, 289), (383, 386)],
        [(96, 106), (191, 193), (252, 253), (290, 290), (296, 296), (301, 301), (304, 305), (329, 332)],
        [(107, 112), (194, 197), (291, 291), (297, 297), (306, 306), (336, 344)],
        [(113, 119), (156, 156), (162, 165), (184, 188), (198, 213), (254, 254), (292, 292),
         (298, 299), (302, 302), (307, 307), (333, 335), (345, 347), (349, 349)],
        [(120, 146), (214, 228), (264, 278), (293, 293), (308, 308), (348, 348), (350, 351), (355, 364)],
    ), 1):
        if any(lo <= zone <= hi for lo, hi in ranges):
            return number
    return 9


def export(rom):
    def files(path):
        return ndspy.narc.NARC(rom.getFileByName(path)).files

    zones = files('a/0/1/2')[0]
    scripts, entities = files('a/0/5/7'), files('a/1/2/5')
    system, dialogue = files('a/0/0/2'), files('a/0/0/3')
    places, items, trainers, classes = (decode_gen5_text(system[k]) for k in (89, 54, 190, 191))
    trainer_data = files('a/0/9/2')
    globals_ = extract_bw1_global_script_table(rom)
    banks = {zone[4] for zone in ZONE_STRUCT.iter_unpack(zones)}
    banks.update(row['raw_file_id'] for row in globals_)
    offsets = {file: script_entries(scripts[file]) for file in banks}
    rooms = {
        7: "Gym", 17: "Museum", 18: "Library", 19: "Gym basement", 29: "Gym",
        36: "Liberty Pier", 97: "Gym", 108: "Gym", 121: "Gym", 123: "Drayden’s house",
        390: "Home", 391: "Bedroom", 392: "Bianca’s house", 396: "Laboratory", 398: "Pokémon Center",
    }
    result = []
    for i, zone in enumerate(ZONE_STRUCT.iter_unpack(zones)):
        blob = scripts[zone[4]]
        starts = sorted(set(offsets[zone[4]]))
        messages = decode_gen5_text(dialogue[zone[6]])
        records = []
        for event in map_events(entities[zone[12]], scripts[zone[5]]):
            sid = event.script
            file, index = resolve(sid, zone, globals_)
            start = offsets[file][index]
            kind, label = event.kind, ''
            if file == 863 and index < len(trainer_data):
                kind = 'battle'
                title = classes[trainer_data[index][1]].replace('\u2486\u2487', 'Pokémon').replace('\u246c\u246d', 'Pokémon').replace('⑭', '♂').replace('⑮', '♀')
                label = f'{title} {trainers[index]}'.strip()
            elif file in (864, 865):
                kind = 'item' if file == 864 else 'hidden'
                item, qty = struct.unpack_from('<H4xH', scripts[file], start + 6)
                if item < len(items):
                    label = items[item] + (f' ×{qty}' if qty > 1 else '')
            elif file == zone[4]:
                # Use only explicit local actor-message operands, never the dialogue itself.
                stop = next((pos for pos in starts if pos > start), len(blob))
                speakers = []
                for match in re.finditer(rb'[<=]\x00\x00\x04(..)', blob[start:stop], re.S):
                    key = int.from_bytes(match[1], 'little')
                    if key < len(messages):
                        speaker = re.match(r"^([A-Z][\w .’'-]{0,24}):", messages[key])
                        if speaker and speaker[1] not in speakers:
                            speakers.append(speaker[1])
                label = ' · '.join(speakers[:3])
            records.append(dict(kind=kind, script=sid, x=event.x, z=event.z, label=label, actor=event.actor))
        if records:
            place = places[zone[14] & 255].strip()
            if i in rooms:
                place += ' · ' + rooms[i]
            result.append(dict(zone=i, place=place, chapter=chapter(i), entries=records))
    return result


def main():
    path = find_bw1_rom()
    if sha1_file(path) != BW1_BLACK_US_SHA1:
        raise ValueError('Expected the supported Pokémon Black cartridge')
    result = export(ndspy.rom.NintendoDSRom.fromFile(str(path)))
    target = ROOT / 'data/unwritten/field_events.json'
    target.write_text('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in result) + '\n]\n')
    print(len(result), 'maps,', sum(len(r['entries']) for r in result), 'field events')


if __name__ == '__main__':
    main()
