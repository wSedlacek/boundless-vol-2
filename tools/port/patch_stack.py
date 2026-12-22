#!/usr/bin/env python3
"""Edit the native 3DS patch stacks as git commits, one commit per tracked patch.

  checkout  build a scratch repository under build/ holding the whole ordered stack
  export    write every patch commit back to its tracked file
  check     fail when a tracked patch differs from its canonical export

Fold an edit into the patch that owns it with `git commit --fixup=<sha>` followed by
`GIT_SEQUENCE_EDITOR=true git rebase -i --autosquash base`, then run `export`.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from prepare_project import (ROOT, PATCHES, PROJECT_FILES, apply_patch, load_compat_manifest,
                             prepare_upstream)

DEFAULT_COMPAT = 'boundless-vol3'
DEFAULT_TREE = ROOT / 'build/patch-stack'
TRAILER = 'Patch: '
DIFF = ('diff-tree', '-p', '--no-commit-id', '--no-renames', '--no-color', '--no-ext-diff',
        '--no-textconv', '--diff-algorithm=myers', '--unified=3', '--abbrev=10',
        '--src-prefix=a/', '--dst-prefix=b/')


def git(tree: Path, *args: str) -> bytes:
    identity = {f'GIT_{role}_{key}': value
                for role in ('AUTHOR', 'COMMITTER')
                for key, value in (('NAME', 'patch-stack'), ('EMAIL', 'patch-stack@localhost'))}
    return subprocess.run(['git', '-c', 'core.autocrlf=false', '-c', 'commit.gpgsign=false', *args],
                          cwd=tree, env={**os.environ, **identity}, check=True,
                          stdout=subprocess.PIPE).stdout


def commit(tree: Path, subject: str, patch: str | None = None) -> None:
    git(tree, 'add', '-A', '-f')
    body = f'{subject}\n\n{TRAILER}{patch}' if patch else subject
    git(tree, 'commit', '-q', '--no-verify', '--allow-empty', '-m', body)


def copy_files(tree: Path, files: dict[str, str]) -> None:
    for source, destination in files.items():
        target = tree / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / source, target)


def checkout(tree: Path, compat: str = DEFAULT_COMPAT) -> None:
    """Materialize upstream, overlays and patches in the order `prepare` applies them."""
    spec = load_compat_manifest(compat)
    prepare_upstream(tree, include_res=False)
    git(tree, 'init', '-q', '-b', 'stack')
    commit(tree, 'Pinned upstream sources')
    git(tree, 'tag', 'base')

    def apply(patches):
        for patch in patches:
            apply_patch(tree, ROOT / patch)
            commit(tree, Path(patch).stem, patch)

    apply(PATCHES)
    copy_files(tree, PROJECT_FILES)
    commit(tree, 'Project files')
    apply(spec['patches'])
    copy_files(tree, spec['files'])
    commit(tree, 'Compatibility sources')
    apply(spec['post_patches'])


def exported(tree: Path):
    """Yield `(tracked path, canonical bytes)` for every patch commit in order."""
    for sha in git(tree, 'rev-list', '--reverse', 'base..HEAD').decode().split():
        message = git(tree, 'show', '-s', '--format=%B', sha).decode()
        for line in message.splitlines():
            if line.startswith(TRAILER):
                yield line[len(TRAILER):], git(tree, *DIFF, sha)


def export(tree: Path) -> list[str]:
    changed = []
    for patch, data in exported(tree):
        target = (ROOT / patch).resolve()
        if not target.is_relative_to(ROOT) or target.suffix != '.patch':
            raise ValueError(f'Refusing to export outside the patch stacks: {patch}')
        if not data:
            raise ValueError(f'{patch} is empty; remove it from its stack instead')
        if not target.is_file() or target.read_bytes() != data:
            target.write_bytes(data)
            changed.append(patch)
    return changed


def check(compat: str = DEFAULT_COMPAT) -> list[str]:
    (ROOT / 'build').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='patch-stack-', dir=ROOT / 'build') as scratch:
        tree = Path(scratch) / 'tree'
        checkout(tree, compat)
        return [patch for patch, data in exported(tree) if (ROOT / patch).read_bytes() != data]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('checkout', 'export', 'check'))
    parser.add_argument('--compat', default=DEFAULT_COMPAT)
    parser.add_argument('--tree', type=Path, default=DEFAULT_TREE)
    args = parser.parse_args()
    if args.command == 'checkout':
        if args.tree.exists():
            parser.exit(1, f'{args.tree} exists: export or delete it first\n')
        checkout(args.tree, args.compat)
        print(args.tree)
    elif args.command == 'export':
        for patch in export(args.tree):
            print(patch)
    else:
        stale = check(args.compat)
        if stale:
            raise SystemExit('Not in canonical form (run patch_stack.py checkout, then export):\n  '
                             + '\n  '.join(stale))
        print('patch stacks are canonical')


if __name__ == '__main__':
    main()
