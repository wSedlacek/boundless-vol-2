"""Validate local resident build provenance before packaging or deploying it."""

import hashlib
import json
from pathlib import Path
import struct

from prepare_project import PATCHES, PROJECT_FILES, ROOT, load_compat_manifest, resolve_local_3d_cascade


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def verify_resident_build(report_path, game='black2', compat=None):
    report_path = Path(report_path)
    report = json.loads(report_path.read_text())
    if (report.get('game') != game or report.get('build') != 'pass' or report.get('exit_code') != 0
            or report.get('debug') is not False or report.get('undefined_symbols') != []):
        raise ValueError('requires a successful non-debug resident build for the selected game')
    if report.get('compat') != compat:
        raise ValueError(f"resident build compat mismatch: report has {report.get('compat')!r}, expected {compat!r}")
    if report.get('platform_overrides', {}).get('NitroPort_HeapFree') != 'T':
        raise ValueError('resident build lacks platform heap accounting')
    for key, path in [('lock_sha256', ROOT / 'upstream.lock'), ('builder_sha256', ROOT / 'tools/port/build_sdk.py')]:
        if report.get(key) != sha256(path):
            raise ValueError(f'build provenance is stale or incomplete: {key}; rebuild resident')
    for key, paths in [('patch_sha256', PATCHES), ('project_files_sha256', PROJECT_FILES)]:
        recorded = report.get(key, {})
        if set(recorded) != set(paths) or any(recorded[p] != sha256(ROOT / p) for p in paths):
            raise ValueError(f'build inputs changed: {key}; rebuild resident')
    if compat is not None:
        compat_spec = load_compat_manifest(compat)
        local_cascade = resolve_local_3d_cascade(compat, local_3d_bgs=bool(report.get('local_3d_bgs')))
        if report.get('compat_manifest_sha256') != sha256(ROOT / compat_spec['manifest_path']):
            raise ValueError('compat manifest changed; rebuild resident')
        recorded_patches = report.get('compat_patch_sha256', {})
        if set(recorded_patches) != set(compat_spec['patches']) or any(
            recorded_patches[p] != sha256(ROOT / p) for p in compat_spec['patches']
        ):
            raise ValueError('compat build inputs changed: compat_patch_sha256; rebuild resident')
        recorded_files = report.get('compat_files_sha256', {})
        if set(recorded_files) != set(compat_spec['files']):
            raise ValueError('compat build inputs changed: compat_files_sha256; rebuild resident')
        for p, dest in compat_spec['files'].items():
            src_path = (
                local_cascade
                if (local_cascade is not None and dest == 'port/game/src/bb2_cascade.c')
                else (ROOT / p)
            )
            if recorded_files[p] != sha256(src_path):
                raise ValueError('compat build inputs changed: compat_files_sha256; rebuild resident')
    for suffix in ('elf', '3dsx'):
        path = report_path.parent / f'{game}-resident.{suffix}'
        if not path.is_file() or report.get(suffix + '_sha256') != sha256(path):
            raise ValueError(f'{suffix} does not match the verified build report')
    with (report_path.parent / f'{game}-resident.elf').open('rb') as stream:
        header = stream.read(52)
    if len(header) < 52 or header[:6] != b'\x7fELF\x01\x01' or struct.unpack_from('<H', header, 18)[0] != 40:
        raise ValueError('resident executable must be a little-endian ARM32 ELF')
    with (report_path.parent / f'{game}-resident.3dsx').open('rb') as stream:
        if stream.read(4) != b'3DSX':
            raise ValueError('invalid 3DSX header')
    return report
