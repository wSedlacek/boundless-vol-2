#!/usr/bin/env python3
"""Fetch immutable source pins into ignored build/upstream; never reset a checkout."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:  # `tools.*` and `builder.*` for every script that imports this module
    sys.path.insert(0, str(ROOT))


def checkout(name, source, shallow=False):
    pin = source['commit']
    if not re.fullmatch(r'[0-9a-f]{40}', pin):
        raise ValueError(f'{name}: expected a full immutable commit SHA')
    target = ROOT / 'build/upstream' / name
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        if shallow:
            subprocess.run(['git', 'init', '--quiet', str(target)], check=True)
            subprocess.run(['git', '-C', str(target), 'remote', 'add', 'origin', source['url']], check=True)
        else:
            subprocess.run(['git', 'clone', source['url'], str(target)], check=True)
    if subprocess.check_output(['git', '-C', str(target), 'remote', 'get-url', 'origin'], text=True).strip() != source['url']:
        raise ValueError(f'{name}: unexpected origin; checkout left unchanged')
    if subprocess.check_output(['git', '-C', str(target), 'status', '--porcelain', '--untracked-files=all']):
        raise ValueError(f'{name}: checkout has local changes; left unchanged')
    found = subprocess.run(['git', '-C', str(target), 'cat-file', '-e', pin + '^{commit}'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if found.returncode:
        subprocess.run(['git', '-C', str(target), 'fetch', *(['--depth=1'] if shallow else []), 'origin', pin], check=True)
    subprocess.run(['git', '-C', str(target), 'checkout', '--detach', pin], check=True)
    print(f'{name}: {pin}', flush=True)
    return target


def main():
    lock = json.loads((ROOT / 'upstream.lock').read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', choices=list(lock['sources']), action='append')
    parser.add_argument('--shallow', action='store_true', help='fetch only the pinned commits (CI)')
    args = parser.parse_args()
    for name in args.source or lock['sources']:
        if not args.source and lock['sources'][name].get('optional'):
            continue
        checkout(name, lock['sources'][name], args.shallow)


if __name__ == '__main__':
    main()
