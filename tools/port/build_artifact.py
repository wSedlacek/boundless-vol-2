"""Validate local resident build provenance before packaging or deploying it."""

import hashlib
import json
from pathlib import Path
import struct

from prepare_project import PATCHES, PROJECT_FILES, ROOT, load_compat_manifest, resolve_local_3d_bgs

FORBIDDEN_RELEASE_SYMBOL_PREFIXES = (
    'NitroPort_Testbed',
    'NitroTestbed_',
    'BB2_Testbed',
)

FORBIDDEN_RELEASE_STRINGS = (
    b'/ws/debug',
    b'/api/v1/debug',
    b'testbed_ready.json',
    b'battle.trigger',
    b'battle.patch_mon',
    b'battle.force_end',
    b'clock_override',
    b'rng_control',
    b'state_mutate',
    b'world_control',
    b'mock_battle',
    b'frame_control',
    b'anim_capture',
)


def scan_forbidden_release_elf(elf_path, defined_symbols=()):
    """Return (forbidden_symbols, forbidden_strings) found in a release ELF."""
    bad_syms = sorted(
        sym for sym in defined_symbols
        if any(sym.startswith(pfx) for pfx in FORBIDDEN_RELEASE_SYMBOL_PREFIXES)
    )
    raw = Path(elf_path).read_bytes()
    bad_strs = [s.decode('ascii') for s in FORBIDDEN_RELEASE_STRINGS if s in raw]
    return bad_syms, bad_strs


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
        local_3d_src = resolve_local_3d_bgs(compat, local_3d_bgs=bool(report.get('local_3d_bgs')))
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
                local_3d_src
                if (local_3d_src is not None and dest == 'port/game/src/bb2_battle_ext.c')
                else (ROOT / p)
            )
            if recorded_files[p] != sha256(src_path):
                raise ValueError('compat build inputs changed: compat_files_sha256; rebuild resident')
    if report.get('forbidden_debug_symbols') or report.get('forbidden_debug_strings'):
        raise ValueError(
            'release resident build contains debug-only testbed symbols/strings: '
            f"symbols={report.get('forbidden_debug_symbols')}, strings={report.get('forbidden_debug_strings')}"
        )
    for suffix in ('elf', '3dsx'):
        path = report_path.parent / f'{game}-resident.{suffix}'
        if not path.is_file() or report.get(suffix + '_sha256') != sha256(path):
            raise ValueError(f'{suffix} does not match the verified build report')
    elf_path = report_path.parent / f'{game}-resident.elf'
    with elf_path.open('rb') as stream:
        header = stream.read(52)
    if len(header) < 52 or header[:6] != b'\x7fELF\x01\x01' or struct.unpack_from('<H', header, 18)[0] != 40:
        raise ValueError('resident executable must be a little-endian ARM32 ELF')
    _, bad_strs = scan_forbidden_release_elf(elf_path)
    if bad_strs:
        raise ValueError(f'release resident ELF contains forbidden testbed strings: {bad_strs}')
    with (report_path.parent / f'{game}-resident.3dsx').open('rb') as stream:
        if stream.read(4) != b'3DSX':
            raise ValueError('invalid 3DSX header')
    return report
