#!/usr/bin/env python3
"""Import pinned hardware sources without rewriting them, or verify their provenance.

Default: inventory only. --apply preflights all collisions before writing; --check verifies bytes,
executable bits and manifest. Git blobs are read directly, ignoring checkout edits and export filters.
This is the P0 source import, not a build/bootstrap command.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def git(repo, *args, data=None):
    return subprocess.run(['git', '-C', str(repo), *args], input=data,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout


def inventory(root, repo, component=None, project='ezequiel'):
    spec = json.loads((root / 'upstream.lock').read_text())['sources'][project]
    if component is not None:
        spec = {**spec, **spec['components'][component]}
    pin = spec['commit']
    if not re.fullmatch('[0-9a-f]{40}', pin):
        raise ValueError('The source commit must be a complete immutable SHA.')
    if git(repo, 'cat-file', '-t', pin).strip() != b'commit':
        raise ValueError('The pin is not a commit.')
    entries = []
    excluded_found = set()
    for mapping in spec['imports']:
        prefix = PurePosixPath(mapping['source'])
        base = PurePosixPath(mapping['destination'])
        for name in (prefix, base):
            if name.is_absolute() or '..' in name.parts:
                raise ValueError('Unsafe import mapping.')
        raw = git(repo, 'ls-tree', '-r', '-z', pin, '--', str(prefix))
        for item in filter(None, raw.split(b'\0')):
            metadata, path = item.split(b'\t', 1)
            mode, kind, oid = metadata.decode().split()
            source = path.decode('utf-8')
            if source in spec['excluded']:
                excluded_found.add(source)
                continue
            if kind != 'blob' or mode not in ('100644', '100755'):
                raise ValueError(f'Unsupported import object: {source}')
            relative = PurePosixPath(source).relative_to(prefix)
            destination = base / relative
            if '..' in destination.parts:
                raise ValueError('Unsafe source path.')
            entries.append({'source': source, 'destination': str(destination), 'blob': oid, 'mode': mode})
    if excluded_found != set(spec['excluded']):
        raise ValueError('An exclusion is absent from the pinned source; review the lock.')
    if not entries or len({e['destination'] for e in entries}) != len(entries):
        raise ValueError('Empty or overlapping imports.')
    payload = git(repo, 'cat-file', '--batch', data=('\n'.join(e['blob'] for e in entries) + '\n').encode())
    stream = io.BytesIO(payload)
    files = {}
    for entry in entries:
        oid, kind, size = stream.readline().decode().split()
        size = int(size)
        if oid != entry['blob'] or kind != 'blob' or size > 16 * 1024 * 1024:
            raise ValueError('Unexpected blob response.')
        content = stream.read(size)
        if len(content) != size or stream.read(1) != b'\n':
            raise ValueError('Truncated blob response.')
        entry['sha256'] = hashlib.sha256(content).hexdigest()
        entry['bytes'] = size
        files[entry['destination']] = content
    manifest = {'schema': 1, 'repository': spec['url'], 'commit': pin,
                'license': spec['license'], 'excluded': spec['excluded'], 'files': entries}
    return spec, manifest, files


def same_manifest(a, b):
    # A manifest records the same imports whatever order its files are listed in.
    def normal(raw):
        data = json.loads(raw)
        data['files'] = sorted(data.get('files', []), key=lambda e: e['destination'])
        return data
    try:
        return normal(a) == normal(b)
    except (ValueError, KeyError, TypeError):
        return False


def execute(root, repo, mode, component=None, project='ezequiel'):
    spec, manifest, files = inventory(root, repo, component, project)
    serialized = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
    manifest_path = root / spec['manifest']
    # Reject symlinked parents as well as symlinked files before any writes.
    for relative, content in {**files, spec['manifest']: serialized}.items():
        target = root / relative
        if root.resolve() not in target.resolve().parents:
            raise ValueError(f'Unsafe destination: {relative}')
        current = root
        for part in Path(relative).parts:
            current = current / part
            if current.is_symlink():
                raise ValueError(f'Unsafe destination: {relative}')
        if target.exists() and (not target.is_file() or target.read_bytes() != content) and not (
                relative == spec['manifest'] and target.is_file() and same_manifest(target.read_bytes(), content)):
            raise ValueError(f'Existing file differs; left unchanged: {relative}')
        if mode == 'check' and not target.is_file():
            raise ValueError(f'Missing imported file: {relative}')
    if mode == 'apply':
        for entry in manifest['files']:
            path = root / entry['destination']
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(files[entry['destination']])
            path.chmod(0o755 if entry['mode'] == '100755' else 0o644)
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_bytes(serialized)
    if mode in ('apply', 'check'):
        for entry in manifest['files']:
            path = root / entry['destination']
            if bool(path.stat().st_mode & 0o111) != (entry['mode'] == '100755'):
                raise ValueError(f'Executable mode differs: {entry["destination"]}')
    return len(files), sum(map(len, files.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'build/refs/ez-b2')
    parser.add_argument('--component', help='Optional component name in upstream.lock, or all')
    parser.add_argument('--project', default='ezequiel', help='Source project in upstream.lock')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--apply', action='store_true')
    modes.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if not args.source.exists():
        try:
            import sys as _sys
            _root = str(Path(__file__).resolve().parents[2])
            if _root not in _sys.path:
                _sys.path.insert(0, _root)
            from tools.workspace import resolve_upstream_dir
            shared = resolve_upstream_dir(args.project)
            if shared.exists():
                args.source = shared
        except ImportError:
            pass
    mode = 'apply' if args.apply else 'check' if args.check else 'inventory'
    try:
        components = [args.component]
        if args.component == 'all':
            components = [None, *json.loads((ROOT / 'upstream.lock').read_text())['sources'][args.project].get('components', {})]
        if mode == 'apply':
            for component in components:
                execute(ROOT, args.source, 'inventory', component, args.project)
        count = size = 0
        for component in components:
            n, total = execute(ROOT, args.source, mode, component, args.project)
            count += n
            size += total
    except (ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'{error}\n')
    print(f'{mode}: {count} unchanged source files, {size} bytes')


if __name__ == '__main__':
    main()
