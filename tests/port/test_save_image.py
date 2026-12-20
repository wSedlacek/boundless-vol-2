import binascii
import importlib.util
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('save_image', ROOT / 'tools/port/save_image.py')
save = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(save)


def legacy_image():
    random_bytes = random.Random(12345)
    image = bytearray(b'\xa5' * (512 * 1024))
    for base in (0, 0x26000):
        for index, (offset, canonical_size) in enumerate(save.BLOCKS):
            size = save.LEGACY_BLOCKS.get(index, (canonical_size,))[0]
            data = random_bytes.randbytes(size)
            image[base + offset:base + offset + size] = data
            checksum = binascii.crc_hqx(data, 0xFFFF)
            struct.pack_into('<HH', image, base + offset + size, index + 10, checksum)
            struct.pack_into('<H', image, base + 0x25F00 + index * 2, checksum)
        table = image[base + 0x25F00:base + 0x25F94]
        struct.pack_into('<IIIHH', image, base + 0x25F94, 7, 0x25FA4, 0x31053527,
                         0, binascii.crc_hqx(table, 0xFFFF))
    return bytes(image)


class SaveImageTests(unittest.TestCase):
    def test_migrates_fields_and_preserves_unrelated_data(self):
        image = legacy_image()
        self.assertEqual([x['layout'] for x in save.inspect(image)], ['legacy-native'] * 2)
        converted = save.convert(image)
        self.assertEqual([x['layout'] for x in save.inspect(converted)], ['cartridge'] * 2)
        # Independent expected offsets for the six affected blocks' 64-bit fields.
        for index, old, new in ((33, 0x628, 0x624), (37, 0x38, 0x34),
                                (50, 0x1D0, 0x1CC), (52, 0x58, 0x54),
                                (53, 0x1B0, 0x1AC), (59, 0xA8, 0xA4)):
            for base in (0, 0x26000):
                at = base + save.BLOCKS[index][0]
                self.assertEqual(converted[at + new:at + new + 8], image[at + old:at + old + 8])
                old_size = save.LEGACY_BLOCKS[index][0]
                new_size = save.BLOCKS[index][1]
                self.assertEqual(struct.unpack_from('<H', converted, at + new_size)[0],
                                 struct.unpack_from('<H', image, at + old_size)[0])
        # Adventure has both nested and enclosing alignment gaps.
        at = save.BLOCKS[37][0]
        self.assertEqual(converted[at + 0x48:at + 0x5C], image[at + 0x50:at + 0x64])
        for base in (0, 0x26000):
            for index, (offset, size) in enumerate(save.BLOCKS):
                if index not in save.LEGACY_BLOCKS:
                    self.assertEqual(converted[base + offset:base + offset + size + 4],
                                     image[base + offset:base + offset + size + 4])
        self.assertEqual(converted[0x4C000:], image[0x4C000:])
        self.assertEqual(save.convert(converted), converted)

    def test_valid_backup_survives_a_damaged_main_copy(self):
        image = bytearray(legacy_image())
        image[0] ^= 1
        converted = save.convert(image)
        self.assertEqual(converted[:0x26000], image[:0x26000])
        self.assertEqual([x['layout'] for x in save.inspect(converted)], ['invalid', 'cartridge'])

    def test_refuses_unknown_or_truncated_images(self):
        for image in (b'\xff' * (512 * 1024), b'\0' * 100):
            with self.assertRaises(ValueError):
                save.convert(image)

    def test_failed_export_leaves_no_partial_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / 'new.sav'
            with mock.patch.object(save.os, 'fsync', side_effect=OSError('write failed')):
                with self.assertRaises(OSError):
                    save.write_export(output, legacy_image())
            self.assertFalse(output.exists())

    def test_cli_preserves_input_and_existing_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / 'old.sav'
            output = Path(temporary) / 'new.sav'
            original = legacy_image()
            source.write_bytes(original)
            command = [sys.executable, str(ROOT / 'tools/port/save_image.py'), str(source), '--output', str(output)]
            subprocess.run(command, check=True, capture_output=True)
            exported = output.read_bytes()
            self.assertEqual(source.read_bytes(), original)
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(output.read_bytes(), exported)
            same_input = [*command[:-1], str(source)]
            self.assertNotEqual(subprocess.run(same_input, capture_output=True).returncode, 0)
            self.assertEqual(source.read_bytes(), original)
