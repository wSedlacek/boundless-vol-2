from pathlib import Path
import json
import os
import struct
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
import build_cia
from build_artifact import sha256, verify_resident_build
from builder.pack import write_pak
from cia_inputs import inspect_pack, ROM_SHA1
from deploy_resident import commit_install
from prepare_project import PATCHES, PROJECT_FILES


class ReleaseSafetyTests(unittest.TestCase):
    def test_rejects_stale_debug_and_tampered_builds(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            elf = bytearray(52)
            elf[:6] = b'\x7fELF\x01\x01'
            struct.pack_into('<H', elf, 18, 40)
            (root / 'black2-resident.elf').write_bytes(elf)
            (root / 'black2-resident.3dsx').write_bytes(b'3DSXfixture')
            report = {'game': 'black2', 'build': 'pass', 'exit_code': 0, 'debug': False,
                      'undefined_symbols': [], 'platform_overrides': {'NitroPort_HeapFree': 'T'},
                      'lock_sha256': sha256(ROOT / 'upstream.lock'),
                      'builder_sha256': sha256(ROOT / 'tools/port/build_sdk.py'),
                      'patch_sha256': {p: sha256(ROOT / p) for p in PATCHES},
                      'project_files_sha256': {p: sha256(ROOT / p) for p in PROJECT_FILES},
                      'elf_sha256': sha256(root / 'black2-resident.elf'),
                      '3dsx_sha256': sha256(root / 'black2-resident.3dsx')}
            path = root / 'report.json'
            path.write_text(json.dumps(report))
            verify_resident_build(path)
            for key, value in [('debug', True), ('lock_sha256', 'old'), ('elf_sha256', 'bad')]:
                path.write_text(json.dumps(dict(report, **{key: value})))
                with self.assertRaises(ValueError):
                    verify_resident_build(path)

    def test_manifest_pack_agreement_and_canonical_romfs_name(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pack, manifest = root / 'custom.pak', root / 'manifest.json'
            with pack.open('wb') as output:
                write_pak(output, [(7, b'hello')], build_id='black2-nitrofs-1', rom_sha1=ROM_SHA1['black2'])
            data = {'rom_sha1': ROM_SHA1['black2'], 'files': [{'id': 7, 'size': 5, 'path': 'a/0/1'}]}
            manifest.write_text(json.dumps(data))
            self.assertEqual(inspect_pack(pack, manifest)['files'], 1)
            with mock.patch.object(build_cia, 'ROMFS', root / 'romfs'):
                staged = build_cia.stage_romfs(pack, manifest)
                self.assertEqual((staged / 'black2-nitrofs-1.pak').read_bytes(), pack.read_bytes())
                self.assertFalse((staged / 'custom.pak').exists())
            data['files'][0]['size'] = 6
            manifest.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                inspect_pack(pack, manifest)
            data['files'][0].update(size=5, path='../escape')
            manifest.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                inspect_pack(pack, manifest)

    def test_verifies_full_embedded_bytes_across_scan_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            asset, container = root / 'asset', root / 'cia'
            data = bytes(range(256)) * 400
            asset.write_bytes(data)
            offset = 1024 * 1024 - 40
            container.write_bytes(b'\0' * offset + data + b'end')
            self.assertEqual(build_cia.verify_embedded_file(container, asset), offset)
            container.write_bytes(b'\0' * offset + data[:80] + b'corrupt')
            with self.assertRaises(ValueError):
                build_cia.verify_embedded_file(container, asset)

    def test_install_rollback_restores_binary_and_absent_save(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary, save, backup = root / 'game.3dsx', root / 'save.sav', root / 'backup'
            backup.mkdir()
            binary.write_bytes(b'old build')
            calls = 0
            def fail_second(source, destination):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError('simulated install failure')
                os.replace(source, destination)
            with self.assertRaisesRegex(OSError, 'simulated'):
                commit_install({binary: b'new build', save: b'new save'}, backup, replace=fail_second)
            self.assertEqual(binary.read_bytes(), b'old build')
            self.assertFalse(save.exists())
            self.assertEqual(json.loads((backup / 'journal.json').read_text())['state'], 'rolled_back')
            self.assertEqual(list(root.glob('.*')), [])

    def test_package_publication_failure_restores_previous_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            staged, destination = root / 'stage', root / 'output'
            staged.mkdir()
            destination.mkdir()
            (destination / 'old.cia').write_bytes(b'old package')
            rename = Path.rename
            def fail_stage(path, target):
                if path == staged:
                    raise OSError('publication failed')
                return rename(path, target)
            with mock.patch.object(build_cia, 'ROOT', root), mock.patch.object(Path, 'rename', fail_stage):
                with self.assertRaises(OSError):
                    build_cia.publish_directory(staged, destination)
            self.assertEqual((destination / 'old.cia').read_bytes(), b'old package')

    def test_install_refuses_a_save_changed_after_conversion(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            save, backup = root / 'save.sav', root / 'backup'
            backup.mkdir()
            save.write_bytes(b'old save')
            expected = {save: sha256(save)}
            save.write_bytes(b'new player progress')
            with self.assertRaisesRegex(ValueError, 'changed since'):
                commit_install({save: b'converted old save'}, backup, expected=expected)
            self.assertEqual(save.read_bytes(), b'new player progress')
