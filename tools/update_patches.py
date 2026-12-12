#!/usr/bin/env python3
"""
Verify tracked upstream patches against patches/manifest.json and pull updates
from git submodules (Boundless Collection & OST Patch).

Usage:
  python3 tools/update_patches.py --check          # Verify hashes & check remote commits
  python3 tools/update_patches.py --pull           # Pull latest upstream submodules & report diffs
  python3 tools/update_patches.py --update-manifest # Refresh manifest.json hashes/commits from disk
"""
import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

MANIFEST_PATH = 'patches/manifest.json'


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def git_rev_parse(repo_dir: str, ref: str = 'HEAD') -> str:
    return subprocess.check_output(
        ['git', '-C', repo_dir, 'rev-parse', ref],
        text=True,
    ).strip()


def git_remote_head(url: str, branch: str = 'HEAD') -> str | None:
    try:
        out = subprocess.check_output(['git', 'ls-remote', url, branch], text=True, stderr=subprocess.DEVNULL)
        for line in out.splitlines():
            parts = line.split()
            if parts:
                return parts[0]
    except subprocess.CalledProcessError:
        return None
    return None


def inspect_collection_patches(sub_dir: str) -> list[str]:
    pattern = os.path.join(sub_dir, 'patches', 'v*', 'BoundlessCollection-*-all-in-one.xdelta')
    return sorted(glob.glob(pattern))


def inspect_ost_version(html_path: str) -> str | None:
    if not os.path.exists(html_path):
        return None
    with open(html_path, 'r', encoding='utf-8', errors='ignore') as f:
        head = f.read(16384)
    m = re.search(r'<title>([^<]+)</title>', head)
    return m.group(1).strip() if m else None


def cmd_check(manifest: dict, check_remote: bool = True) -> int:
    ok = True
    print('=== Checking Tracked Upstream Patches ===')
    for entry in manifest['patches']:
        pid = entry['id']
        path = entry['path']
        expected = entry['sha256']
        print(f"\n[{pid}] {entry['name']} (v{entry['version']})")

        if entry['tracking'] == 'submodule':
            sub = entry['submodule_path']
            if not os.path.isdir(sub) or not os.listdir(sub):
                print(f'  [MISS] Submodule {sub} is not initialized! Run: git submodule update --init --recursive')
                ok = False
                continue
            cur_commit = git_rev_parse(sub)
            pinned = entry['pinned_commit']
            commit_tag = 'OK' if cur_commit == pinned else 'CHANGED'
            print(f'  [{commit_tag}] Submodule {sub} @ {cur_commit[:10]} (manifest: {pinned[:10]})')
            if check_remote:
                remote_sha = git_remote_head(entry['upstream_url'])
                if remote_sha is None:
                    print('  [WARN] Could not query remote (offline?)')
                elif remote_sha != cur_commit:
                    print(f'  [UPDATE AVAILABLE] Upstream HEAD is {remote_sha[:10]} (run `make update-upstream` to pull)')
                else:
                    print('  [UP TO DATE] Matches upstream HEAD')

        if not os.path.exists(path):
            print(f'  [MISS] File not found: {path}')
            ok = False
        else:
            actual = sha256_file(path)
            if actual == expected:
                print(f'  [PASS] {path} ({os.path.getsize(path):,} B, SHA-256 verified)')
            else:
                print(f'  [DIFF] {path} SHA-256 mismatch!\n         expected: {expected}\n         actual:   {actual}')
                ok = False

        for blob_key, blob_info in entry.get('extracted_blobs', {}).items():
            bp = blob_info['path']
            if not os.path.exists(bp):
                print(f'  [MISS] Extracted blob {bp} not found')
                ok = False
            else:
                ba = sha256_file(bp)
                if ba == blob_info['sha256']:
                    print(f'  [PASS] {bp} ({os.path.getsize(bp):,} B, SHA-256 verified)')
                else:
                    print(f'  [DIFF] {bp} SHA-256 mismatch!')
                    ok = False

        if pid == 'bb2_patch_collection' and os.path.isdir(entry['submodule_path']):
            avail = inspect_collection_patches(entry['submodule_path'])
            if avail:
                print(f'  Available Collection all-in-one patches: {[os.path.basename(p) for p in avail]}')
        if pid == 'bb2_ost_patch' and os.path.exists(path):
            title = inspect_ost_version(path)
            if title:
                print(f'  OST Patch Title: {title}')

    print('\n=== Checking Local Base ROMs (optional, untracked) ===')
    for entry in manifest['patches']:
        out_rom = entry.get('expected_output_rom')
        if not out_rom:
            continue
        if not os.path.exists(out_rom):
            print(f'  [INFO] {out_rom} not built yet (run `make base-roms`)')
        else:
            actual = sha256_file(out_rom)
            if actual == entry['expected_output_sha256']:
                print(f'  [PASS] {out_rom} SHA-256 matches manifest')
            else:
                print(f'  [DIFF] {out_rom} SHA-256 differs from manifest ({actual[:16]}...)')

    return 0 if ok else 1


def cmd_pull(manifest: dict) -> int:
    print('=== Updating Upstream Git Submodules ===')
    subprocess.run(['git', 'submodule', 'update', '--init', '--remote', '--merge'], check=True)
    changed = False
    for entry in manifest['patches']:
        if entry['tracking'] != 'submodule':
            continue
        sub = entry['submodule_path']
        cur = git_rev_parse(sub)
        if cur != entry['pinned_commit']:
            changed = True
            print(f"\n[UPDATED] {entry['id']}: {entry['pinned_commit'][:10]} -> {cur[:10]}")
            log = subprocess.check_output(
                ['git', '-C', sub, 'log', '--oneline', '-n', '5'],
                text=True,
            ).strip()
            print(log)
            if entry['id'] == 'bb2_patch_collection':
                avail = inspect_collection_patches(sub)
                print('  Available all-in-one xdeltas:')
                for p in avail:
                    print(f'    - {p}')
            if entry['id'] == 'bb2_ost_patch':
                print(f"  OST Patch Title: {inspect_ost_version(entry['path'])}")
        else:
            print(f"[UNCHANGED] {entry['id']} @ {cur[:10]}")

    if changed:
        print('\nNext steps:')
        print('  1. If a newer Collection rXX xdelta appeared, update COL_XDELTA_PATH in tools/build_patch.py.')
        print('  2. Run `make all` to rebuild and verify 0 conflicts across all 6 feature suites.')
        print('  3. Run `python3 tools/update_patches.py --update-manifest` and commit the updated submodule pointers.')
    else:
        print('\nAll git submodules are already at upstream HEAD.')
    return 0


def cmd_update_manifest(manifest: dict) -> int:
    for entry in manifest['patches']:
        if entry['tracking'] == 'submodule':
            sub = entry['submodule_path']
            entry['pinned_commit'] = git_rev_parse(sub)
        if os.path.exists(entry['path']):
            entry['sha256'] = sha256_file(entry['path'])
        for blob_info in entry.get('extracted_blobs', {}).values():
            if os.path.exists(blob_info['path']):
                blob_info['sha256'] = sha256_file(blob_info['path'])
    with open(MANIFEST_PATH, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2)
        f.write('\n')
    print(f'Updated {MANIFEST_PATH} with current on-disk commits and SHA-256 hashes.')
    return 0


def main():
    parser = argparse.ArgumentParser(description='Check or pull upstream base patches.')
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true', help='Verify local patch hashes and check for remote updates')
    group.add_argument('--offline-check', action='store_true', help='Verify local patch hashes without network access')
    group.add_argument('--pull', action='store_true', help='Pull latest upstream git submodules')
    group.add_argument('--update-manifest', action='store_true', help='Refresh patches/manifest.json from disk')
    args = parser.parse_args()

    with open(MANIFEST_PATH, 'r', encoding='utf-8') as f:
        manifest = json.load(f)

    if args.check:
        sys.exit(cmd_check(manifest, check_remote=True))
    elif args.offline_check:
        sys.exit(cmd_check(manifest, check_remote=False))
    elif args.pull:
        sys.exit(cmd_pull(manifest))
    elif args.update_manifest:
        sys.exit(cmd_update_manifest(manifest))


if __name__ == '__main__':
    main()
