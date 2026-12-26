from pathlib import Path
import hashlib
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
from build_artifact import sha256_file, verify_resident_build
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
                      'lock_sha256': sha256_file(ROOT / 'upstream.lock'),
                      'builder_sha256': sha256_file(ROOT / 'tools/port/build_sdk.py'),
                      'patch_sha256': {p: sha256_file(ROOT / p) for p in PATCHES},
                      'project_files_sha256': {p: sha256_file(ROOT / p) for p in PROJECT_FILES},
                      'elf_sha256': sha256_file(root / 'black2-resident.elf'),
                      '3dsx_sha256': sha256_file(root / 'black2-resident.3dsx')}
            path = root / 'report.json'
            path.write_text(json.dumps(report))
            verify_resident_build(path)
            for key, value in [('debug', True), ('lock_sha256', 'old'), ('elf_sha256', 'bad')]:
                path.write_text(json.dumps(dict(report, **{key: value})))
                with self.assertRaises(ValueError):
                    verify_resident_build(path)

            # Release verification must fail closed if any test-only symbol or string leaks into the ELF.
            path.write_text(json.dumps(dict(report, forbidden_debug_symbols=['NitroPort_TestbedInit'])))
            with self.assertRaisesRegex(ValueError, 'debug-only testbed'):
                verify_resident_build(path)

            tainted_elf = bytes(elf) + b'\0/ws/debug\0battle.trigger\0'
            (root / 'black2-resident.elf').write_bytes(tainted_elf)
            path.write_text(json.dumps(dict(report, elf_sha256=sha256_file(root / 'black2-resident.elf'))))
            with self.assertRaisesRegex(ValueError, 'forbidden testbed strings'):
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

            # Successful repeated publications prune older cia-backups beyond max_backups=1.
            with mock.patch.object(build_cia, 'ROOT', root):
                for idx in range(3):
                    nxt = root / f'stage-{idx}'
                    nxt.mkdir()
                    (nxt / 'new.cia').write_bytes(f'pkg-{idx}'.encode())
                    build_cia.publish_directory(nxt, destination)
                backups = list((root / 'build/cia-backups').glob('cia.*'))
                self.assertEqual(len(backups), 1)
                self.assertEqual((destination / 'new.cia').read_bytes(), b'pkg-2')

    def test_install_refuses_a_save_changed_after_conversion(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            save, backup = root / 'save.sav', root / 'backup'
            backup.mkdir()
            save.write_bytes(b'old save')
            expected = {save: sha256_file(save)}
            save.write_bytes(b'new player progress')
            with self.assertRaisesRegex(ValueError, 'changed since'):
                commit_install({save: b'converted old save'}, backup, expected=expected)
            self.assertEqual(save.read_bytes(), b'new player progress')

    def test_pages_requires_matching_source_manifest_and_complete_chunks(self):
        from tools import pages_release as pages

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipt = root / "receipt.json"
            patcher = root / "patcher"
            standard = patcher / "standard"
            standard.mkdir(parents=True)
            manifest = {"schemaVersion": 1, "baseUrl": "", "updatedAt": "now", "releases": []}
            for volume in (1, 2):
                for platform in ("nds-rom", "3ds-cia"):
                    data = f"{volume}-{platform}".encode()
                    digest = hashlib.sha256(data).hexdigest()
                    name = digest + ".bin"
                    (root / name).write_bytes(data)
                    url = f"./patcher/releases/test/{name}"
                    manifest["releases"].append({
                        "volume": volume, "platform": platform, "has3dBackgrounds": True, "builtAt": "now",
                        "patchSha256": digest, "patchSize": len(data),
                        "parts": [{"url": url, "size": len(data), "sha256": digest}],
                    })
            with mock.patch.multiple(pages, PATCHER=patcher, RECEIPT=receipt), \
                    mock.patch.object(pages, "clean_source", return_value="source"), \
                    mock.patch.object(pages, "source_hash", return_value="source") as source:
                pages.stage(manifest, root, "source", "a" * 64)
                pages.verify_release(patcher)
                private = standard / ("a" * 64 + ".bin")
                private.write_bytes(b"unpublished")
                with self.assertRaisesRegex(ValueError, "Unexpected"):
                    pages.verify_release(patcher)
                private.unlink()
                release = manifest["releases"][0]
                release["builtAt"] = "previous"
                with self.assertRaisesRegex(ValueError, "Stale Pages patch"):
                    pages.verify_bundle(patcher, manifest)
                release["builtAt"] = "now"
                release["volume"] = 3
                with self.assertRaisesRegex(ValueError, "Invalid Pages release"):
                    pages.verify_bundle(patcher, manifest)
                release["volume"] = 1
                source.return_value = "new guide"
                with self.assertRaisesRegex(ValueError, "Stale"):
                    pages.verify_release(patcher)
                source.return_value = "source"
                (standard / name).write_bytes(b"corrupt")
                with self.assertRaisesRegex(ValueError, "Corrupt"):
                    pages.verify_release(patcher)
                manifest["releases"].pop()
                pages.write_json(patcher / "manifest.json", manifest)
                with self.assertRaisesRegex(ValueError, "Stale"):
                    pages.verify_release(patcher)
                with self.assertRaisesRegex(ValueError, "Missing"):
                    pages.verify_bundle(patcher, manifest)

    def test_pages_source_hash_covers_everything_but_known_non_inputs(self):
        from tools import pages_release as pages

        def hashed(*paths):
            tree = b"".join(b"100644 blob " + digest + b"\t" + path + b"\0" for path, digest in paths)
            with mock.patch.object(pages.subprocess, "check_output", return_value=tree):
                return pages.source_hash()

        base = hashed((b"nds/a.c", b"1"), (b"web/src/a.ts", b"1"))
        self.assertEqual(base, hashed((b"nds/a.c", b"1"), (b"web/src/a.ts", b"2"), (b"docs/new.md", b"1")))
        for path in (b"nds/a.c", b"tools/release_cia.py", b"data/guide/x.bin", b"NOTICE.md", b"brand_new/x",
                     b"web/src/lib/vol3-parties.json"):
            self.assertNotEqual(hashed((path, b"1")), hashed((path, b"2")), path)

    def test_web_release_refuses_and_strips_local_build_settings(self):
        import tools.release_cia as release_cia

        release_cia.assert_no_local_build_env({'LOCAL_3D_BGS': '0'})
        for bad_env in (
            {'LOCAL_3D_BGS': '1'},
            {'BOUNDLESS_LOCAL_3D_BGS': '1'},
            {'BOUNDLESS_LOCAL_EXTENSION': 'patches/local/battle_bg_3d_ext.py'},
            {'LOCAL_FEATURES_MK': 'patches/local/battle_bg_3d_local.mk'},
        ):
            with self.assertRaisesRegex(RuntimeError, 'NEVER use local build settings'):
                release_cia.assert_no_local_build_env(bad_env)

        clean = release_cia.sanitized_public_env({
            'PATH': '/usr/bin',
            'LOCAL_3D_BGS': '1',
            'BOUNDLESS_LOCAL_EXTENSION': 'patches/local/battle_bg_3d_ext.py',
            'BOUNDLESS_LOCAL_3D_BGS': '1',
            'LOCAL_FEATURES_MK': 'patches/local/foo.mk',
        })
        self.assertEqual(clean['LOCAL_3D_BGS'], '0')
        self.assertEqual(clean['PUBLIC_RELEASE'], '1')
        self.assertNotIn('BOUNDLESS_LOCAL_EXTENSION', clean)
        self.assertNotIn('BOUNDLESS_LOCAL_3D_BGS', clean)
        self.assertNotIn('LOCAL_FEATURES_MK', clean)

    def test_web_release_rejects_local_3d_bg_elf_and_narcs(self):
        import tools.release_cia as release_cia

        def make_narc(member_sizes: list[int]) -> bytes:
            btaf = bytearray(struct.pack('<4sII', b'BTAF', 12 + 8 * len(member_sizes), len(member_sizes)))
            off = 0
            for sz in member_sizes:
                btaf.extend(struct.pack('<II', off, off + sz))
                off += sz
            hdr = struct.pack('<4sHHIHH', b'NARC', 0xFFFE, 0x0100, 16 + len(btaf), 16, 1)
            return hdr + bytes(btaf)

        native_bg = make_narc([4] * 593)
        native_tbl = make_narc([release_cia.NATIVE_BATTLE_BG_TABLE_MEMBER0_BYTES, 16])
        with self.assertRaisesRegex(RuntimeError, 'a/0/1/1 has 593 files'):
            release_cia._assert_standard_battle_bg_narcs(native_bg, native_tbl, 'native.nds')

        local_3d_bg = make_narc([4] * 890)
        with self.assertRaisesRegex(RuntimeError, 'a/0/1/1 has 890 files'):
            release_cia._assert_standard_battle_bg_narcs(local_3d_bg, native_tbl, 'local3d.nds')

        definitive_bg = make_narc([8] * 2221)
        local_3d_tbl = make_narc([84 * 44, 16, 16, 7108, 970])
        with self.assertRaisesRegex(RuntimeError, 'a/1/5/1\\[0\\] is 3696 bytes'):
            release_cia._assert_standard_battle_bg_narcs(definitive_bg, local_3d_tbl, 'local3d.nds')

        # Public Definitive Edition 3D backgrounds (2221 files, 5-file a/1/5/1, 968-byte [0]) are allowed.
        definitive_tbl = make_narc([22 * 44, 16, 16, 7108, 970])
        release_cia._assert_standard_battle_bg_narcs(definitive_bg, definitive_tbl, 'definitive.nds')

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rep_path = root / 'report.json'
            rep_path.write_text(json.dumps({
                'game': 'black2',
                'build': 'pass',
                'exit_code': 0,
                'debug': False,
                'local_3d_bgs': True,
            }))
            with self.assertRaisesRegex(RuntimeError, 'local 3D backgrounds'):
                release_cia.verify_clean_elf_report(rep_path)

            ls_rep_path = root / 'livesync_local_report.json'
            ls_rep_path.write_text(json.dumps({
                'game': 'black2',
                'build': 'pass',
                'exit_code': 0,
                'debug': False,
                'local_3d_bgs': False,
                'livesync_autostart_default': True,
            }))
            with self.assertRaisesRegex(RuntimeError, 'LiveSync autostart enabled by default'):
                release_cia.verify_clean_elf_report(ls_rep_path)

            # Verify staged CIA pak inspection catches 3D BGs in RomFS even if report looks clean.
            stage = root / 'stage'
            romfs = stage / 'romfs'
            romfs.mkdir(parents=True)
            pak = romfs / 'black2-nitrofs-1.pak'
            with pak.open('wb') as f:
                write_pak(f, [(10, local_3d_bg), (11, native_tbl)], build_id='black2-nitrofs-1', rom_sha1=ROM_SHA1['black2'])
            (romfs / 'manifest.json').write_text(json.dumps({
                'rom_sha1': ROM_SHA1['black2'],
                'files': [
                    {'id': 10, 'size': len(local_3d_bg), 'path': 'a/0/1/1'},
                    {'id': 11, 'size': len(native_tbl), 'path': 'a/1/5/1'},
                ],
            }))
            clean_elf_rep = root / 'clean_elf_report.json'
            clean_elf_rep.write_text(json.dumps({
                'game': 'black2',
                'build': 'pass',
                'exit_code': 0,
                'debug': False,
                'local_3d_bgs': False,
                'elf_sha256': 'abc123',
            }))
            (stage / 'report.json').write_text(json.dumps({
                'build_report_sha256': sha256_file(clean_elf_rep),
                'elf_sha256': 'abc123',
                'recipe': {'final_rom_sha256': 'nds-sha-ok'},
            }))
            with mock.patch.object(release_cia, 'verify_clean_elf_report', return_value={'elf_sha256': 'abc123'}):
                with self.assertRaisesRegex(RuntimeError, 'a/0/1/1 has 890 files'):
                    release_cia.verify_clean_cia_stage(
                        stage,
                        expected_nds_sha256='nds-sha-ok',
                        expected_elf_report_path=clean_elf_rep,
                    )
                # Replace with standard 3D pak -> passes!
                with pak.open('wb') as f:
                    write_pak(f, [(10, definitive_bg), (11, definitive_tbl)], build_id='black2-nitrofs-1', rom_sha1=ROM_SHA1['black2'])
                (romfs / 'manifest.json').write_text(json.dumps({
                    'rom_sha1': ROM_SHA1['black2'],
                    'files': [
                        {'id': 10, 'size': len(definitive_bg), 'path': 'a/0/1/1'},
                        {'id': 11, 'size': len(definitive_tbl), 'path': 'a/1/5/1'},
                    ],
                }))
                release_cia.verify_clean_cia_stage(
                    stage,
                    expected_nds_sha256='nds-sha-ok',
                    expected_elf_report_path=clean_elf_rep,
                )
