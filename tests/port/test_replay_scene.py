"""Synthetic fixtures must preserve gameplay blocks and valid cartridge CRCs."""
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from tools.workspace import resolve_upstream_dir
import make_replay_scene as scene
import save_image as save


def cartridge_image():
    image = bytearray(b'\xa5' * save.IMAGE_BYTES)
    for base in (0, save.COPY_BYTES):
        for index, (offset, size) in enumerate(save.BLOCKS):
            image[base + offset:base + offset + size] = bytes([index]) * size
            checksum = save.crc(image[base + offset:base + offset + size])
            struct.pack_into('<HH', image, base + offset + size, 4, checksum)
            struct.pack_into('<H', image, base + save.CRC_OFFSET + index * 2, checksum)
        table = image[base + save.CRC_OFFSET:base + save.CRC_OFFSET + save.CRC_BYTES]
        struct.pack_into('<IIIHH', image, base + save.SAVE_BYTES - 16,
                         7, save.SAVE_BYTES, save.MAGIC, 0, save.crc(table))
    return bytes(image)


class ReplaySceneTests(unittest.TestCase):
    def test_enum_comments_do_not_shift_zone_ids(self):
        self.assertEqual(scene.zone_names('# heading\n ZONE_A = 0\nZONE_B # note\nZONE_C=0x10\nZONE_D\n'),
                         {'ZONE_A': 0, 'ZONE_B': 1, 'ZONE_C': 16, 'ZONE_D': 17})
        with self.assertRaises(ValueError):
            scene.zone_names('ZONE_A=0\nZONE_B=0')

    def test_location_gimmick_and_crcs_change_without_touching_gameplay_blocks(self):
        original = cartridge_image()
        result = scene.derive_scene(original, 490, 33, '20.5', '49.5')
        self.assertEqual([copy['layout'] for copy in save.inspect(result)], ['cartridge'] * 2)
        for base in (0, save.COPY_BYTES):
            player = base + save.BLOCKS[28][0]
            self.assertEqual(struct.unpack_from('<H', result, player + 0x80)[0], 490)
            self.assertEqual(struct.unpack_from('<iii', result, player + 0x84),
                             (1343488, 0, 3244032))
            gimmick = base + save.BLOCKS[48][0]
            self.assertEqual(struct.unpack_from('<i', result, gimmick)[0], 33)
            self.assertEqual(result[gimmick + 4:gimmick + 0x84], bytes(0x80))
            self.assertEqual(result[gimmick + 0x84:gimmick + 0x94],
                             original[gimmick + 0x84:gimmick + 0x94])
            for index, (offset, size) in enumerate(save.BLOCKS):
                if index not in (28, 48):
                    self.assertEqual(result[base + offset:base + offset + size + 4],
                                     original[base + offset:base + offset + size + 4])
            for index in (28, 48):
                offset, size = save.BLOCKS[index]
                self.assertEqual(result[base + offset + size:base + offset + size + 2],
                                 original[base + offset + size:base + offset + size + 2])
        self.assertEqual(result[save.COPY_BYTES * 2:], original[save.COPY_BYTES * 2:])
        self.assertEqual([copy['count'] for copy in save.inspect(result)], [7, 7])

    def test_invalid_copy_or_coordinate_is_rejected(self):
        image = cartridge_image()
        broken = bytearray(image)
        broken[0] ^= 1
        with self.assertRaises(ValueError):
            scene.derive_scene(broken, 490, 33, '20.5', '49.5')
        for value in ('NaN', 'Infinity', '-1', '32768', '0.0000001'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                scene.derive_scene(image, 490, 33, value, '1')

    @unittest.skipUnless((resolve_upstream_dir('pokebw2') / '.git').exists(), 'bootstrap pinned game')
    def test_pinned_zone_selects_matching_gimmick(self):
        _, names, gimmicks = scene.pinned_metadata()
        self.assertEqual(names['ZONE_JOIN_AVENUE'], 490)
        self.assertEqual(gimmicks['ZONE_JOIN_AVENUE'], 33)
        self.assertEqual(names['ZONE_JOIN_AVENUE_2'], 491)
        self.assertEqual(gimmicks['ZONE_JOIN_AVENUE_2'], 34)
