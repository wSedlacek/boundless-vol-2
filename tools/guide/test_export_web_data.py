"""Unit tests for export_web_data HTML transforms, Zip-Slip hardening, and JS-in-HTML escaping."""
from __future__ import annotations

import html
import json
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.guide import build_strategy_guide, export_web_data, guide_constants


class ReplaceUiEmojisTest(unittest.TestCase):
    def test_replaces_text_node_emojis_and_variation_selectors(self):
        out = export_web_data.replace_ui_emojis('<p>⚔️ Battle ⚡ Ready</p>')
        self.assertIn('<use href="#ic-swords"/>', out)
        self.assertIn('<use href="#ic-bolt"/>', out)
        self.assertNotIn('⚔', out)
        self.assertNotIn('⚡', out)

    def test_preserves_attributes_containing_greater_than_sign(self):
        # Regression: naive `<[^>]+>` split at `>` inside title="Atk > Def ⚔" and corrupted the attribute.
        src = '<span title="Atk > Def ⚔" data-note=\'SpA > SpD ⚡\'>⚔ Victory</span>'
        out = export_web_data.replace_ui_emojis(src)
        self.assertIn('title="Atk > Def ⚔"', out)
        self.assertIn("data-note='SpA > SpD ⚡'", out)
        self.assertIn('<use href="#ic-swords"/></svg> Victory</span>', out)

    def test_empty_string_returns_empty(self):
        self.assertEqual(export_web_data.replace_ui_emojis(''), '')


class UnpackSnapshotZipSlipTest(unittest.TestCase):
    def _write_minimal_pack(self) -> bytes:
        header = json.dumps({'m': {}, 't': {}, 'i': {}, 's': {}}).encode('utf-8')
        return struct.pack('<I', len(header)) + header

    def test_rejects_zip_slip_under_public_and_generated(self):
        for bad_entry in (
            'public/../../evil.txt',
            'public/data/../../../escape.json',
            'generated/../../evil.json',
        ):
            with self.subTest(entry=bad_entry), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                snap = root / 'bad.zip'
                web_dir = root / 'web'
                with zipfile.ZipFile(snap, 'w') as zf:
                    zf.writestr(bad_entry, b'pwned')
                with self.assertRaises(ValueError):
                    export_web_data.unpack_snapshot(snap, web_dir=web_dir, rom_ani_path=root / 'missing.bin')
                self.assertFalse((root / 'evil.txt').exists())
                self.assertFalse((root / 'evil.json').exists())
                self.assertFalse((root / 'escape.json').exists())

    def test_valid_snapshot_unpacks_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            snap = root / 'ok.zip'
            web_dir = root / 'web'
            pack_bytes = self._write_minimal_pack()
            meta = {
                'data': {
                    'spritesCore': 'data/sprites-core.bin',
                    'spritesShiny': 'data/sprites-shiny.bin',
                },
                'aniKeys': [],
            }
            with zipfile.ZipFile(snap, 'w') as zf:
                zf.writestr('public/data/sprites-core.bin', pack_bytes)
                zf.writestr('public/data/sprites-shiny.bin', pack_bytes)
                zf.writestr('generated/meta.json', json.dumps(meta))
            export_web_data.unpack_snapshot(snap, web_dir=web_dir, rom_ani_path=root / 'missing.bin')
            self.assertTrue((web_dir / 'src' / 'generated' / 'meta.json').is_file())
            self.assertTrue((web_dir / 'public' / 'data' / 'sprites-core.bin').is_file())

    def test_reconcile_preserves_unchanged_and_unowned_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            snap, ani, web = root / 'guide.zip', root / 'ani.bin', root / 'web'
            meta = {'data': {'spritesCore': 'data/core.bin', 'spritesShiny': 'data/shiny.bin'}}

            def snapshot(name):
                with zipfile.ZipFile(snap, 'w') as archive:
                    archive.writestr('generated/meta.json', json.dumps(meta))
                    archive.writestr('public/data/core.bin', self._write_minimal_pack())
                    archive.writestr('public/data/shiny.bin', self._write_minimal_pack())
                    archive.writestr(f'public/chunks/{name}', b'chapter')

            def unpack():
                export_web_data.unpack_snapshot(snap, web, ani)

            snapshot('old')
            unpack()
            core = web / 'public/data/core.bin'
            shiny = web / 'public/data/shiny.bin'
            old = web / 'public/chunks/old'
            local = old.with_name('local')
            local.write_bytes(b'keep')
            times = {p: p.stat().st_mtime_ns for p in web.rglob('*') if p.is_file()}
            unpack()
            self.assertEqual(times, {p: p.stat().st_mtime_ns for p in times})
            shiny.unlink()
            old.write_bytes(b'damaged')
            unpack()
            self.assertEqual(old.read_bytes(), b'chapter')
            self.assertEqual(shiny.read_bytes(), self._write_minimal_pack())
            snapshot('new')
            unpack()
            self.assertFalse(old.exists())
            self.assertEqual(old.with_name('new').read_bytes(), b'chapter')
            self.assertEqual(local.read_bytes(), b'keep')
            header = json.dumps({'a': [0, 1]}).encode()
            ani.write_bytes(struct.pack('<I', len(header)) + header + b'A')
            unpack()
            animation = web / 'public/ani/a.b2a'
            self.assertEqual(animation.read_bytes(), b'A')
            ani.unlink()
            unpack()
            self.assertFalse(animation.exists())
            self.assertEqual(core.stat().st_mtime_ns, times[core])



class JsStrAttrTest(unittest.TestCase):
    def test_escapes_quotes_html_and_control_chars_round_trip(self):
        cases = [
            "Farfetch'd",
            'Team "Plasma" & Co.',
            r'C:\Users\Red\save\n<script>alert(1)</script>',
            '+10% Attack / −10% Defense',
            "a'b\"c\\d<e>f&g\nh\u2028i",
        ]
        for raw in cases:
            with self.subTest(raw=raw):
                encoded = guide_constants.js_str_attr(raw)
                # Must never contain raw double quotes, single quotes, or angle brackets inside an HTML attribute.
                self.assertNotIn('"', encoded)
                self.assertNotIn("'", encoded)
                self.assertNotIn('<', encoded)
                self.assertNotIn('>', encoded)
                # HTML-unescaping the attribute yields a valid JSON/JS string literal with the exact original text.
                self.assertEqual(json.loads(html.unescape(encoded)), raw)

    def test_build_strategy_guide_reexports_constants(self):
        for name in (
            'CHAPTER_META',
            'MEGA_STONE_SPECIES',
            'REGIONAL_FORM_SLUGS',
            'TRAINER_SPRITES',
            'TYPE_COLORS',
            'js_str_attr',
        ):
            self.assertIs(getattr(build_strategy_guide, name), getattr(guide_constants, name))


if __name__ == '__main__':
    unittest.main()
