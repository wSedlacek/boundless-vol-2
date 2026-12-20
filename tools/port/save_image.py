#!/usr/bin/env python3
"""Inspect a raw BW2 save or export a cartridge-compatible copy of an older native save."""

import argparse
import binascii
import json
import os
from pathlib import Path
import struct

IMAGE_BYTES = 512 * 1024
COPY_BYTES = 0x26000
MAGIC = 0x31053527

# Save-block sizes measured by executing every getter in the clean Black 2 USA
# ROM and the current ARM executable. Box blocks 1..24 share one layout.
DS_SIZES = (
    992, *((4080,) * 24), 2540, 1332, 176, 168, 4920, 1988, 3412, 146,
    1624, 2708, 428, 1004, 92, 480, 168, 1120, 5120, 676, 224, 844, 1246,
    248, 764, 148, 860, 468, 480, 240, 436, 1244, 52, 60, 428, 2960, 172,
    2128, 644, 16, 168, 364, 128, 252, 5800, 1174, 96, 252, 996, 240,
)

# (old size, spans of old offset, DS offset, length). The old executable's
# DWARF confirms the field offsets. Removed bytes are compiler alignment gaps.
LEGACY_BLOCKS = {
    33: (0x660, ((0, 0, 0x624), (0x628, 0x624, 0x34))),
    37: (0x68, ((0, 0, 0x34), (0x38, 0x34, 0x14), (0x50, 0x48, 0x14))),
    50: (0x1D8, ((0, 0, 0x1CC), (0x1D0, 0x1CC, 8))),
    52: (0xF8, ((0, 0, 0x54), (0x58, 0x54, 0x9C))),
    53: (0x1B8, ((0, 0, 0x1AC), (0x1B0, 0x1AC, 8))),
    59: (0xB0, ((0, 0, 0xA4), (0xA8, 0xA4, 8))),
}


def align(value, boundary):
    return (value + boundary - 1) & -boundary


def block_layout():
    blocks = []
    offset = 0
    for size in DS_SIZES:
        size = align(size, 4)
        blocks.append((offset, size))
        offset = align(offset + size + 4, 256)
    return blocks, offset


BLOCKS, CRC_OFFSET = block_layout()
CRC_BYTES = align(len(BLOCKS) * 2, 4)
SAVE_BYTES = CRC_OFFSET + CRC_BYTES + 16


def crc(data):
    return binascii.crc_hqx(data, 0xFFFF)


def inspect_copy(image, base):
    count, size, magic, _, checksum = struct.unpack_from('<IIIHH', image, base + SAVE_BYTES - 16)
    table = image[base + CRC_OFFSET:base + CRC_OFFSET + CRC_BYTES]
    result = {'offset': base, 'count': count, 'layout': 'invalid', 'bad_blocks': []}
    if size != SAVE_BYTES or magic != MAGIC or checksum != crc(table):
        result['error'] = 'invalid save footer or CRC table'
        return result
    compatible = {'cartridge', 'legacy-native'}
    for index, (offset, ds_size) in enumerate(BLOCKS):
        expected = struct.unpack_from('<H', table, index * 2)[0]
        sizes = {'cartridge': ds_size,
                 'legacy-native': LEGACY_BLOCKS.get(index, (ds_size,))[0]}
        valid = set()
        for layout, block_size in sizes.items():
            stored = struct.unpack_from('<H', image, base + offset + block_size + 2)[0]
            if stored == expected == crc(image[base + offset:base + offset + block_size]):
                valid.add(layout)
        compatible &= valid
        if not valid:
            result['bad_blocks'].append(index)
    if 'cartridge' in compatible:
        result['layout'] = 'cartridge'
    elif 'legacy-native' in compatible:
        result['layout'] = 'legacy-native'
    else:
        result['error'] = 'block CRCs do not establish one supported layout'
    return result


def inspect(image):
    if len(image) != IMAGE_BYTES:
        raise ValueError('expected a raw 512 KiB save image')
    return [inspect_copy(image, 0), inspect_copy(image, COPY_BYTES)]


def convert(image):
    copies = inspect(image)
    if not any(copy['layout'] != 'invalid' for copy in copies):
        raise ValueError('no complete valid cartridge or supported legacy save copy')
    output = bytearray(image)
    for copy in copies:
        if copy['layout'] != 'legacy-native':
            continue
        base = copy['offset']
        for index, (old_size, spans) in LEGACY_BLOCKS.items():
            offset, ds_size = BLOCKS[index]
            old = image[base + offset:base + offset + old_size]
            data = bytearray(ds_size)
            for source, destination, length in spans:
                data[destination:destination + length] = old[source:source + length]
            checksum = crc(data)
            block_count = struct.unpack_from('<H', image, base + offset + old_size)[0]
            output[base + offset:base + offset + ds_size] = data
            struct.pack_into('<HH', output, base + offset + ds_size, block_count, checksum)
            struct.pack_into('<H', output, base + CRC_OFFSET + index * 2, checksum)
        checksum = crc(output[base + CRC_OFFSET:base + CRC_OFFSET + CRC_BYTES])
        struct.pack_into('<H', output, base + SAVE_BYTES - 2, checksum)
    after = inspect(output)
    for before, current in zip(copies, after):
        if before['layout'] != 'invalid' and current['layout'] != 'cartridge':
            raise ValueError('converted copy failed cartridge CRC verification')
    return bytes(output)


def write_export(path, image):
    stream = path.open('xb')
    try:
        with stream:
            stream.write(image)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path, help='create a separate converted file, exclusively')
    args = parser.parse_args()
    try:
        image = args.input.read_bytes()
        before = inspect(image)
        report = {'input': str(args.input), 'copies': before}
        if args.output:
            if args.output.resolve() == args.input.resolve():
                raise ValueError('output must be a separate file')
            output = convert(image)
            # Exclusive creation also prevents overwriting a symlink or a concurrent export.
            write_export(args.output, output)
            report['output'] = str(args.output)
            report['converted_copies'] = inspect(output)
        print(json.dumps(report, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
