"""Portable capture previews preserve evidence and remove display metadata."""
from io import BytesIO
from pathlib import Path
import sys
import tempfile
import unittest
from PIL import Image, ImageCms

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/port'))
from run_azahar_test import normalize_capture


class CaptureTests(unittest.TestCase):
    def test_srgb_pixels_alpha_and_original_are_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'screen.native.png'
            target = Path(folder) / 'screen.png'
            original = Image.new('RGBA', (3, 1))
            original.putdata([(230, 231, 230, 255), (0, 100, 200, 128), (1, 2, 3, 0)])
            profile = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
            original.save(source, icc_profile=profile, exif=b'Exif\0\0')
            native = source.read_bytes()
            normalize_capture(source, target)
            self.assertEqual(source.read_bytes(), native)
            with Image.open(target) as preview:
                self.assertEqual(list(preview.get_flattened_data()), list(original.get_flattened_data()))
                self.assertNotIn('exif', preview.info)
                self.assertNotIn('xmp', preview.info)
                self.assertIn('sRGB', ImageCms.getProfileDescription(
                    ImageCms.ImageCmsProfile(BytesIO(preview.info['icc_profile']))))

    def test_unprofiled_capture_gets_a_portable_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = [Path(folder) / n for n in ('source.png', 'preview.png')]
            Image.new('RGB', (2, 2), (10, 20, 30)).save(source)
            normalize_capture(source, target)
            with Image.open(target) as preview:
                self.assertEqual(preview.getpixel((0, 0)), (10, 20, 30, 255))
                self.assertIn('icc_profile', preview.info)
