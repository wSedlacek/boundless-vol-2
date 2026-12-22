#!/usr/bin/env python3
"""Install a verified resident build with a backed-up, compatible save image."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from build_artifact import ROOT, sha256_file, verify_resident_build
from save_image import convert, inspect


def commit_install(files, backup, replace=os.replace, expected=None):
    """Stage every file first; preserve originals and roll back ordinary failures."""
    staged, originals = {}, {}
    if any(backup.iterdir()):
        raise ValueError('deployment backup directory must be empty')
    try:
        for index, (path, contents) in enumerate(files.items()):
            path = Path(path)
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise ValueError(f'install destination must be a regular file: {path}')
            if expected is not None and path in expected and (
                    (sha256_file(path) if path.exists() else None) != expected[path]):
                raise ValueError(f'install destination changed since it was read: {path}')
            path.parent.mkdir(parents=True, exist_ok=True)
            original = backup / f'original-{index}'
            if path.exists():
                shutil.copy2(path, original)
                originals[path] = original
            else:
                originals[path] = None
            fd, temporary = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
            staged[path] = Path(temporary)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(contents)
                stream.flush()
                os.fsync(stream.fileno())
    except BaseException:
        for temporary in staged.values():
            temporary.unlink(missing_ok=True)
        raise
    journal = {'state': 'prepared', 'files': [
        {'destination': str(path), 'backup': str(original) if original else None,
         'before_sha256': sha256_file(original) if original else None,
         'after_sha256': sha256_file(staged[path])} for path, original in originals.items()]}
    (backup / 'journal.json').write_text(json.dumps(journal, indent=2) + '\n')
    installed = []
    try:
        for path, temporary in staged.items():
            original = originals[path]
            if (path.exists() != (original is not None) or
                    (original and sha256_file(path) != sha256_file(original))):
                raise ValueError(f'install destination changed during preparation: {path}')
            replace(temporary, path)
            installed.append(path)
        journal['state'] = 'committed'
    except BaseException:
        for path in reversed(installed):
            original = originals[path]
            if original is None:
                path.unlink(missing_ok=True)
            else:
                temporary = path.with_name('.' + path.name + '.rollback')
                shutil.copy2(original, temporary)
                os.replace(temporary, path)
        journal['state'] = 'rolled_back'
        raise
    finally:
        for temporary in staged.values():
            temporary.unlink(missing_ok=True)
        (backup / 'journal.json').write_text(json.dumps(journal, indent=2) + '\n')
    return journal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', choices=('black2', 'white2'), default='black2')
    parser.add_argument('--sdmc', type=Path, default=Path.home() / 'Library/Application Support/Azahar/sdmc')
    parser.add_argument('--source-save', type=Path, help='optional save to import instead of the existing profile')
    args = parser.parse_args()
    build = ROOT / 'build/project' / args.game / 'resident'
    report = verify_resident_build(build / 'report.json', args.game)
    processes = subprocess.check_output(['ps', '-axww', '-o', 'command='], text=True)
    if any(line.startswith('/Applications/Azahar.app/Contents/MacOS/azahar') for line in processes.splitlines()):
        parser.error('close Azahar before installing a build/save pair')
    root = args.sdmc.resolve() / '3ds/pokebw-3ds'
    binary = root / f'{args.game}.3dsx'
    save = root / f'{args.game}-dev/save.sav'
    source = args.source_save or save
    expected = {path: sha256_file(path) if path.exists() else None for path in (binary, save)}
    source_data = source.read_bytes() if source.exists() else None
    source_hash = hashlib.sha256(source_data).hexdigest() if source_data is not None else None
    if source.resolve() == save.resolve():
        expected[save] = source_hash
    converted = convert(source_data) if source_data is not None else None
    if args.source_save and converted is None:
        parser.error('the requested source save does not exist')
    backups = ROOT / 'build/save-backups'
    backups.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix='deploy-' + args.game + '.', dir=backups))
    deployment = {'game': args.game, 'binary': str(binary), 'save': str(save),
                  'build_report_sha256': sha256_file(build / 'report.json'),
                  'binary_sha256': report['3dsx_sha256'],
                  'source_save_sha256': source_hash,
                  'save_copies': inspect(converted) if converted else None, 'backup': str(backup)}
    files = {binary: (build / f'{args.game}-resident.3dsx').read_bytes()}
    if converted is not None:
        files[save] = converted
    files[root / f'{args.game}-deployment.json'] = (json.dumps(deployment, indent=2) + '\n').encode()
    if source_hash is not None and sha256_file(source) != source_hash:
        raise ValueError('source save changed during migration; no files installed')
    commit_install(files, backup, expected=expected)
    shutil.copy2(build / 'report.json', backup / 'build-report.json')
    print(json.dumps(deployment, indent=2))


if __name__ == '__main__':
    main()
