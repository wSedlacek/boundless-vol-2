#!/usr/bin/env python3
"""
Verify tracked upstream patches against patches/nds/manifest.json and pull updates
from upstream GitHub repositories (git submodules + direct release files).

Usage:
  python3 tools/nds/update_patches.py --check          # Verify hashes & check remote commits
  python3 tools/nds/update_patches.py --pull           # Pull latest upstream submodules & GitHub patch files
  python3 tools/nds/update_patches.py --update-manifest # Refresh manifest.json hashes/commits from disk
"""
import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from tools.workspace import search_roots, sha256_file

MANIFEST_PATH = 'patches/nds/manifest.json'
HTTP_HEADERS = {
    'User-Agent': 'pokemon-unwritten/update_patches',
    'Accept': 'application/vnd.github+json',
}


def git_blob_sha(path: str) -> str:
    size = os.path.getsize(path)
    h = hashlib.sha1()
    h.update(f'blob {size}\0'.encode('ascii'))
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


def github_list_dir(repo: str, subdir: str) -> list[dict] | None:
    url = f'https://api.github.com/repos/{repo}/contents/{subdir}'
    req = urllib.request.Request(url, headers=HTTP_HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            return data if isinstance(data, list) else None
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def _natural_key(name: str) -> list[tuple[int, int | str]]:
    return [(0, int(p)) if p.isdigit() else (1, p.lower()) for p in re.split(r'(\d+)', name)]


def find_remote_patch_files(entry: dict) -> list[dict] | None:
    repo = entry.get('upstream_repo')
    subdir = entry.get('upstream_download_dir')
    if not repo or not subdir:
        return None
    items = github_list_dir(repo, subdir)
    if items is None:
        return None
    ext = '.' + entry.get('format', 'xdelta').lstrip('.')
    return sorted(
        (x for x in items if x.get('type') == 'file' and x.get('name', '').endswith(ext)),
        key=lambda x: _natural_key(x['name']),
    )


def download_file(url: str, dst_path: str) -> tuple[str, str]:
    tmp_path = dst_path + '.tmp'
    req = urllib.request.Request(url, headers={'User-Agent': HTTP_HEADERS['User-Agent']})
    h256 = hashlib.sha256()
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp, open(tmp_path, 'wb') as out:
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                out.write(chunk)
                h256.update(chunk)
        os.replace(tmp_path, dst_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise
    return h256.hexdigest(), git_blob_sha(dst_path)


def inspect_collection_patches(sub_dir: str) -> list[str]:
    pattern = os.path.join(sub_dir, 'patches', 'v*', 'BoundlessCollection-*-all-in-one.xdelta')
    return sorted(glob.glob(pattern))


def inspect_definitive_patches(sub_dir: str) -> list[str]:
    pattern = os.path.join(sub_dir, 'assets', 'definitive-*.bps')
    return sorted(glob.glob(pattern), key=lambda p: _natural_key(os.path.basename(p)))


def inspect_ost_version(html_path: str) -> str | None:
    if not os.path.exists(html_path):
        return None
    with open(html_path, 'r', encoding='utf-8', errors='ignore') as f:
        head = f.read(16384)
    m = re.search(r'<title>([^<]+)</title>', head)
    return m.group(1).strip() if m else None


def resolve_local_path(rel_path: str) -> str | None:
    if os.path.exists(rel_path):
        return rel_path
    for base in search_roots():
        cand = base / rel_path
        if cand.exists():
            return str(cand)
    return None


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
                print(f'  [MISS] Submodule {sub} is not initialized! Run: git submodule update --init --jobs 3 --depth 1 --filter=blob:none')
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
        elif entry.get('upstream_url') and check_remote:
            pinned = entry.get('pinned_commit', '')
            remote_sha = git_remote_head(entry['upstream_url'])
            if remote_sha is None:
                print(f"  [WARN] Could not query {entry['upstream_url']} (offline?)")
            elif remote_sha == pinned:
                print(f"  [UP TO DATE] Upstream repo matches pinned commit ({remote_sha[:10]})")
            else:
                remote_files = find_remote_patch_files(entry)
                if remote_files is None:
                    print(f"  [UPDATE AVAILABLE] Upstream HEAD is {remote_sha[:10]} (pinned: {pinned[:10]}; could not list download dir)")
                else:
                    cur_name = os.path.basename(path)
                    cur_blob = entry.get('upstream_blob_sha')
                    latest = remote_files[-1] if remote_files else None
                    if latest and (latest['name'] != cur_name or (cur_blob and latest['sha'] != cur_blob)):
                        print(
                            f"  [PATCH UPDATE AVAILABLE] Upstream {entry['upstream_download_dir']}/{latest['name']} "
                            f"({latest['size']:,} B, blob {latest['sha'][:10]}) differs from {cur_name} "
                            f"(run `make update-upstream` to download)"
                        )
                    else:
                        print(
                            f"  [UP TO DATE (SITE COMMITS ONLY)] Upstream HEAD is {remote_sha[:10]} "
                            f"(pinned: {pinned[:10]}), but {cur_name} is unchanged"
                        )

        if entry.get('source_repo_url') and check_remote:
            src_pinned = entry.get('source_pinned_commit', '')
            src_remote = git_remote_head(entry['source_repo_url'])
            if src_remote is None:
                print(f"  [WARN] Could not query code-injection source repo {entry['source_repo_url']} (offline?)")
            elif src_remote == src_pinned:
                print(f"  [UP TO DATE] Code-injection source repo matches pinned commit ({src_remote[:10]})")
            else:
                print(
                    f"  [SOURCE UPDATE AVAILABLE] Code-injection source repo HEAD is {src_remote[:10]} "
                    f"(pinned: {src_pinned[:10]}) — check Discord/Drive for a newer compiled .{entry.get('format', 'xdelta')}"
                )
        elif entry.get('distribution_note') and entry['tracking'] != 'submodule' and not entry.get('upstream_url'):
            print(f"  [INFO] {entry['distribution_note']}")

        if entry['tracking'] == 'local':
            resolved = resolve_local_path(path)
            if resolved is None:
                print(f'  [LOCAL] Optional untracked patch not present: {path} (place locally in patches/local/ to run `make base-roms`)')
            else:
                actual = sha256_file(resolved)
                if actual == expected:
                    print(f'  [PASS] {resolved} ({os.path.getsize(resolved):,} B, SHA-256 verified, untracked local)')
                else:
                    print(f'  [DIFF] {resolved} SHA-256 mismatch!\n         expected: {expected}\n         actual:   {actual}')
                    ok = False
        elif not os.path.exists(path):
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
        if pid == 'bb2_definitive_edition' and os.path.isdir(entry['submodule_path']):
            avail = inspect_definitive_patches(entry['submodule_path'])
            if avail:
                print(f'  Available Definitive BPS patches: {[os.path.basename(p) for p in avail]}')
        if pid == 'bb2_ost_patch' and os.path.exists(path):
            title = inspect_ost_version(path)
            if title:
                print(f'  OST Patch Title: {title}')
        if pid == 'bb2_transitions_patch' and os.path.exists(path):
            title = inspect_ost_version(path)
            if title:
                print(f'  Transitions Patch Title: {title}')

    print('\n=== Checking Local Base ROMs (optional, untracked) ===')
    for entry in manifest['patches']:
        out_rom = entry.get('expected_output_rom')
        if not out_rom:
            continue
        resolved_rom = resolve_local_path(out_rom)
        if resolved_rom is None:
            print(f'  [INFO] {out_rom} not built yet (run `make base-roms`)')
        else:
            actual = sha256_file(resolved_rom)
            if actual == entry['expected_output_sha256']:
                print(f'  [PASS] {resolved_rom} SHA-256 matches manifest')
            else:
                print(f'  [DIFF] {resolved_rom} SHA-256 differs from manifest ({actual[:16]}...)')

    return 0 if ok else 1


def cmd_pull(manifest: dict) -> int:
    print('=== Updating Upstream Git Submodules ===')
    # A shallow pin and a newer branch tip can lack a local merge base.
    subprocess.run(
        ['git', 'submodule', 'foreach',
         'if test "$(git rev-parse --is-shallow-repository)" = true; then git fetch --unshallow; fi'],
        check=True,
    )
    subprocess.run(
        ['git', 'submodule', 'update', '--init', '--no-recommend-shallow', '--jobs', '3', '--remote', '--merge'],
        check=True,
    )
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
            if entry['id'] == 'bb2_definitive_edition':
                avail = inspect_definitive_patches(sub)
                print('  Available Definitive BPS patches:')
                for p in avail:
                    print(f'    - {p}')
            if entry['id'] == 'bb2_ost_patch':
                print(f"  OST Patch Title: {inspect_ost_version(entry['path'])}")
            if entry['id'] == 'bb2_transitions_patch':
                print(f"  Transitions Patch Title: {inspect_ost_version(entry['path'])}")
        else:
            print(f"[UNCHANGED] {entry['id']} @ {cur[:10]}")

    print('\n=== Checking GitHub-Hosted Patch Files & Reference Source Repos ===')
    for entry in manifest['patches']:
        if entry['tracking'] == 'file' and entry.get('upstream_url'):
            pinned = entry.get('pinned_commit', '')
            remote = git_remote_head(entry['upstream_url'])
            if remote is None:
                print(f"[WARN] {entry['id']}: could not query {entry['upstream_url']}")
            elif remote == pinned:
                print(f"[UNCHANGED] {entry['id']} @ {pinned[:10]}")
            else:
                remote_files = find_remote_patch_files(entry)
                if not remote_files:
                    print(f"[WARN] {entry['id']}: upstream HEAD {remote[:10]} changed, but could not list {entry.get('upstream_download_dir')}")
                    continue
                latest = remote_files[-1]
                cur_name = os.path.basename(entry['path'])
                cur_blob = entry.get('upstream_blob_sha')
                if latest['name'] == cur_name and cur_blob and latest['sha'] == cur_blob:
                    print(f"[UNCHANGED PATCH] {entry['id']}: upstream HEAD {remote[:10]} has site/docs commits only; {cur_name} is identical")
                else:
                    dst = os.path.join(os.path.dirname(entry['path']), latest['name'])
                    print(f"\n[DOWNLOADING] {entry['id']}: {latest['name']} ({latest['size']:,} B) -> {dst}")
                    sha256, blob = download_file(latest['download_url'], dst)
                    assert blob == latest['sha'], f"Downloaded blob SHA mismatch: got {blob}, expected {latest['sha']}"
                    changed = True
                    print(f"  [SAVED] {dst} (SHA-256: {sha256}, blob: {blob[:10]})")
                    if latest['name'] != cur_name:
                        print(f"  Note: filename changed ({cur_name} -> {latest['name']}); update BB2_PATCH in Makefile & path/version in patches/nds/manifest.json, then run `make base-roms`.")

        if entry.get('source_repo_url'):
            src_pinned = entry.get('source_pinned_commit', '')
            src_remote = git_remote_head(entry['source_repo_url'])
            if src_remote is None:
                print(f"[WARN] {entry['id']} source repo: could not query {entry['source_repo_url']}")
            elif src_remote == src_pinned:
                print(f"[UNCHANGED] {entry['id']} code-injection source @ {src_pinned[:10]}")
            else:
                print(f"[SOURCE UPDATE AVAILABLE] {entry['id']} code-injection source: {src_pinned[:10]} -> {src_remote[:10]} ({entry['source_repo_url']})")

    if changed:
        print('\nNext steps:')
        print('  1. If a newer Collection rXX xdelta or BB2 v1.0.XX xdelta appeared, update paths in tools/nds/build_patch.py / Makefile (and run `make base-roms` for BB2).')
        print('  2. Run `make all` to rebuild and verify 0 conflicts across all 6 feature suites.')
        print('  3. Run `python3 tools/nds/update_patches.py --update-manifest` and commit the updated pointers/hashes.')
    else:
        print('\nAll tracked upstream patches are already up to date.')
    return 0


def cmd_update_manifest(manifest: dict) -> int:
    for entry in manifest['patches']:
        if entry['tracking'] == 'submodule':
            sub = entry['submodule_path']
            entry['pinned_commit'] = git_rev_parse(sub)
        resolved = resolve_local_path(entry['path']) if entry['tracking'] == 'local' else (
            entry['path'] if os.path.exists(entry['path']) else None
        )
        if resolved:
            entry['sha256'] = sha256_file(resolved)
            if 'upstream_blob_sha' in entry:
                local_blob = git_blob_sha(resolved)
                entry['upstream_blob_sha'] = local_blob
                if entry.get('upstream_url'):
                    remote_sha = git_remote_head(entry['upstream_url'])
                    remote_files = find_remote_patch_files(entry)
                    if remote_sha and remote_files and any(
                        x['name'] == os.path.basename(entry['path']) and x['sha'] == local_blob
                        for x in remote_files
                    ):
                        entry['pinned_commit'] = remote_sha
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
    group.add_argument('--update-manifest', action='store_true', help='Refresh patches/nds/manifest.json from disk')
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
