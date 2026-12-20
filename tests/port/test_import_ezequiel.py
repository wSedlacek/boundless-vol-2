import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[2] / 'tools/port/import_ezequiel.py'
spec = importlib.util.spec_from_file_location('import_ezequiel', MODULE)
importer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(importer)


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.source = self.base / 'source'
        self.root = self.base / 'destination'
        self.root.mkdir()
        self.env = dict(os.environ, GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
        self.git('init', '-q', str(self.source), cwd=self.base)
        for name, data in {'src/a.c': 'int a;\n', 'src/b.c': 'int b;\n', 'src/excluded.c': 'int excluded;\n'}.items():
            path = self.source / 'port/nitro' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(data)
        self.git('add', '.')
        self.git('-c', 'user.name=Import Fixture', '-c', 'user.email=fixture@example.invalid',
                 '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null', 'commit', '-qm', 'fixture')
        self.pin = self.git('rev-parse', 'HEAD').decode().strip()
        lock = {'sources': {'ezequiel': {
            'url': 'fixture', 'commit': self.pin, 'license': 'fixture',
            'imports': [{'source': 'port/nitro', 'destination': '3ds_port/nitro'}],
            'excluded': {'port/nitro/src/excluded.c': 'intentional exclusion'},
            'manifest': '3ds_port/nitro/UPSTREAM.json'}}}
        (self.root / 'upstream.lock').write_text(json.dumps(lock))

    def git(self, *args, cwd=None):
        return subprocess.check_output(['git', *args], cwd=cwd or self.source, env=self.env)

    def test_pin_ignores_dirty_checkout_and_is_idempotent(self):
        (self.source / 'port/nitro/src/a.c').write_text('dirty checkout\n')
        self.assertEqual(importer.execute(self.root, self.source, 'apply')[0], 2)
        self.assertEqual((self.root / '3ds_port/nitro/src/a.c').read_text(), 'int a;\n')
        self.assertFalse((self.root / '3ds_port/nitro/src/excluded.c').exists())
        importer.execute(self.root, self.source, 'check')
        importer.execute(self.root, self.source, 'apply')

    def test_collision_is_detected_before_any_write(self):
        target = self.root / '3ds_port/nitro/src/b.c'
        target.parent.mkdir(parents=True)
        target.write_text('local work\n')
        with self.assertRaisesRegex(ValueError, 'Existing file differs'):
            importer.execute(self.root, self.source, 'apply')
        self.assertFalse((target.parent / 'a.c').exists())
        self.assertEqual(target.read_text(), 'local work\n')

    def test_check_rejects_content_or_manifest_drift(self):
        importer.execute(self.root, self.source, 'apply')
        path = self.root / '3ds_port/nitro/src/a.c'
        path.write_text('changed\n')
        with self.assertRaises(ValueError):
            importer.execute(self.root, self.source, 'check')
        path.write_text('int a;\n')
        (self.root / '3ds_port/nitro/UPSTREAM.json').unlink()
        with self.assertRaisesRegex(ValueError, 'Missing imported file'):
            importer.execute(self.root, self.source, 'check')

    def test_symlink_cannot_escape_destination(self):
        target = self.root / '3ds_port'
        outside = self.base / 'outside'
        outside.mkdir()
        target.symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'Unsafe destination'):
            importer.execute(self.root, self.source, 'apply')
        self.assertEqual(list(outside.iterdir()), [])

    def test_branch_name_is_not_an_immutable_pin(self):
        path = self.root / 'upstream.lock'
        lock = json.loads(path.read_text())
        lock['sources']['ezequiel']['commit'] = 'main'
        path.write_text(json.dumps(lock))
        with self.assertRaisesRegex(ValueError, 'immutable SHA'):
            importer.execute(self.root, self.source, 'apply')

    def test_component_uses_its_own_manifest_and_supports_file_mapping(self):
        path = self.root / 'upstream.lock'
        lock = json.loads(path.read_text())
        lock['sources']['ezequiel']['components'] = {'single': {
            'imports': [{'source': 'port/nitro/src/a.c', 'destination': 'tools/vendor.c'}],
            'excluded': {}, 'manifest': 'tools/UPSTREAM.json'}}
        path.write_text(json.dumps(lock))
        self.assertEqual(importer.execute(self.root, self.source, 'apply', 'single')[0], 1)
        self.assertEqual((self.root / 'tools/vendor.c').read_text(), 'int a;\n')
        importer.execute(self.root, self.source, 'check', 'single')
        self.assertFalse((self.root / '3ds_port/nitro/UPSTREAM.json').exists())


if __name__ == '__main__':
    unittest.main()
