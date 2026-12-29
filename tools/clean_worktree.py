"""Remove disposable Boundless build products from a linked Git worktree."""
from __future__ import annotations

import argparse
import os
import stat
import time
import subprocess
import sys
from pathlib import Path

# build/ also holds local scripts, shared inputs, saves and replay evidence.
# Keep the list explicit, even when a parent directory is entirely ignored.
OUTPUTS = {
    "build": (
        "nds", "cia-variants", "cia-backups", "workspaces", "project", "host", "clip_roms",
        "nds-state-cache", "texcache-cache", "unwritten", "release", "preview",
        "headless_tmp", "guide_assets", "parity", "replays/apps",
        "handoff.json", ".handoff-cache.json",
    ),
    "web": ("dist", "dist-lib", "storybook-static", ".vite", "node_modules"),
    "relay": ("target", "build"),
}


def contains_local_data(path: Path) -> bool:
    def fail(error: OSError) -> None:
        raise error

    for _, directories, files in os.walk(path, onerror=fail):
        if ".git" in directories or ".git" in files:
            return True
        if any(name.lower().endswith((".sav", ".dsv", ".srm")) for name in files):
            return True
    return False


def remove_tree(path: Path) -> None:
    # Pace large directories as well as deep trees. Keep all child operations
    # relative to an open directory so a replaced link cannot redirect deletion.
    count = 0
    for _, directories, files, fd in os.fwalk(path, topdown=False, follow_symlinks=False):
        for name in files + directories:
            if stat.S_ISDIR(os.stat(name, dir_fd=fd, follow_symlinks=False).st_mode):
                os.rmdir(name, dir_fd=fd)
            else:
                os.unlink(name, dir_fd=fd)
            count += 1
            if count % 256 == 0:
                time.sleep(0.025)
    path.rmdir()


def clean(root: Path, dry_run: bool) -> None:
    def git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    # A separate Git directory or submodule can also have a .git file.
    top = Path(git("rev-parse", "--show-toplevel")).resolve()
    git_dir = git("rev-parse", "--absolute-git-dir")
    common = git("rev-parse", "--path-format=absolute", "--git-common-dir")
    if top != root or git_dir == common:
        raise SystemExit("Cleanup requires a linked Git worktree.")

    from azahar_owner import settle_azahar

    try:
        settle_azahar(root, dry_run)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as error:
        print(f"Skipping Azahar cleanup: {error}", file=sys.stderr)

    for parent, names in OUTPUTS.items():
        directory = root / parent
        if directory.is_symlink() or not directory.is_dir():
            continue
        for name in names:
            path = directory / name
            if path.resolve() != path or not path.exists():
                continue
            relative = path.relative_to(root).as_posix()
            if git("ls-files", "--cached", "--others", "--exclude-standard", "--", relative):
                print("Keeping path with tracked or non-ignored files", relative)
                continue
            if path.is_dir() and contains_local_data(path):
                print("Keeping directory with saves or a nested repository", relative)
                continue
            print("Would remove" if dry_run else "Removing", relative, flush=True)
            if not dry_run:
                if path.is_dir():
                    remove_tree(path)
                else:
                    path.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="List paths without removing them")
    args = parser.parse_args()
    clean(Path.cwd().resolve(), args.dry_run)
