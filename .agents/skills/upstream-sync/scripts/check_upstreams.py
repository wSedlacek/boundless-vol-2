#!/usr/bin/env python3
"""Unified upstream update checker for pokemon-unwritten (both 3DS port and NDS ROM-hack layers).

Checks:
  1. 3DS Native Port upstreams pinned in upstream.lock (ezequiel, pokebw2, platinum)
  2. NDS ROM-Hack upstreams pinned in patches/nds/manifest.json + .gitmodules

Usage:
  python3 .agents/skills/upstream-sync/scripts/check_upstreams.py [--scope all|3ds|nds] [--fetch] [--offline]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from tools.workspace import resolve_upstream_dir
except ImportError:
    def resolve_upstream_dir(name: str, repo: Path = ROOT) -> Path:  # type: ignore[misc]
        return repo / "build" / "upstream" / name


def _run(cmd: list[str], *, cwd: Path | None = None) -> tuple[int, str, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def _remote_head(url: str) -> str | None:
    rc, out, _ = _run(["git", "ls-remote", url, "HEAD"])
    if rc != 0 or not out:
        return None
    parts = out.splitlines()[0].split()
    return parts[0] if parts else None


def _default_remote_ref(repo_dir: Path) -> str:
    rc, out, _ = _run(["git", "-C", str(repo_dir), "symbolic-ref", "--short", "refs/remotes/origin/HEAD"])
    if rc == 0 and out:
        return out
    for candidate in ("origin/main", "origin/master"):
        rc2, _, _ = _run(["git", "-C", str(repo_dir), "rev-parse", "--verify", candidate])
        if rc2 == 0:
            return candidate
    return "FETCH_HEAD"


def _repo_is_clean(repo_dir: Path) -> bool:
    rc, out, _ = _run(["git", "-C", str(repo_dir), "status", "--porcelain", "--untracked-files=all"])
    return rc == 0 and not out


def check_3ds(*, fetch: bool, offline: bool) -> tuple[int, list[str]]:
    lock_path = ROOT / "upstream.lock"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    sources = lock.get("sources", {})
    updates: list[str] = []
    errors = 0

    print("=== 3DS Native Port Upstreams (upstream.lock) ===")
    for name, spec in sources.items():
        pin = spec["commit"]
        url = spec["url"]
        local_dir = resolve_upstream_dir(name, ROOT)
        cloned = (local_dir / ".git").exists()
        print(f"\n[{name}] {url}")
        print(f"  pinned: {pin[:10]} ({'cloned: ' + str(local_dir) if cloned else 'not cloned locally'})")

        if offline:
            if cloned:
                rc, head, _ = _run(["git", "-C", str(local_dir), "rev-parse", "HEAD"])
                if rc == 0 and head != pin:
                    print(f"  [WARN] Local checkout HEAD is {head[:10]} (lock pins {pin[:10]})")
            continue

        remote = _remote_head(url)
        if remote is None:
            print("  [WARN] Could not query remote HEAD (offline?)")
            errors += 1
            continue

        if remote == pin:
            print(f"  [UP TO DATE] origin HEAD matches pinned commit ({pin[:10]})")
            continue

        updates.append(f"3DS/{name}: {pin[:10]} -> {remote[:10]}")
        print(f"  [UPDATE AVAILABLE] origin HEAD is {remote[:10]} (pinned: {pin[:10]})")

        if fetch and cloned:
            if not _repo_is_clean(local_dir):
                print(f"  [SKIP FETCH] {local_dir} has uncommitted changes; skipping fetch")
                continue
            rc, _, err = _run(["git", "-C", str(local_dir), "fetch", "--tags", "origin"])
            if rc != 0:
                print(f"  [WARN] git fetch failed: {err}")
                continue
            ref = _default_remote_ref(local_dir)
            rc, log, _ = _run(
                ["git", "-C", str(local_dir), "log", "--oneline", "--decorate", f"{pin}..{ref}"]
            )
            if rc == 0 and log:
                lines = log.splitlines()
                print(f"  commits ahead ({len(lines)}):")
                for line in lines[:25]:
                    print(f"    {line}")
                if len(lines) > 25:
                    print(f"    ... ({len(lines) - 25} more)")
            elif rc != 0:
                print(f"  [INFO] Could not diff {pin[:10]}..{ref} locally (run `make bootstrap` to ensure pin exists)")
        elif fetch and not cloned:
            print("  [INFO] Not cloned yet — run `make bootstrap` before pulling to inspect commit log")

    return errors, updates


def check_nds(*, fetch: bool, offline: bool) -> tuple[int, list[str]]:
    print("\n=== NDS ROM-Hack Upstreams (patches/nds/manifest.json) ===")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    flag = "--offline-check" if offline else "--check"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "nds" / "update_patches.py"), flag],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    print(proc.stdout.rstrip())
    errors = 0 if proc.returncode == 0 else 1
    updates: list[str] = []

    if offline:
        return errors, updates

    manifest = json.loads((ROOT / "patches" / "nds" / "manifest.json").read_text(encoding="utf-8"))
    for entry in manifest.get("patches", []):
        pid = entry["id"]
        if entry.get("tracking") == "submodule":
            sub_dir = ROOT / entry["submodule_path"]
            pinned = entry["pinned_commit"]
            remote = _remote_head(entry["upstream_url"])
            if remote and remote != pinned:
                updates.append(f"NDS/{pid}: {pinned[:10]} -> {remote[:10]}")
                if fetch and sub_dir.is_dir() and any(sub_dir.iterdir()):
                    rc, _, err = _run(["git", "-C", str(sub_dir), "fetch", "--tags", "origin"])
                    if rc != 0:
                        print(f"\n[{pid}] [WARN] git fetch failed: {err}")
                        continue
                    ref = _default_remote_ref(sub_dir)
                    rc, log, _ = _run(
                        ["git", "-C", str(sub_dir), "log", "--oneline", "--decorate", f"{pinned}..{ref}"]
                    )
                    if rc == 0 and log:
                        lines = log.splitlines()
                        print(f"\n[{pid}] commits ahead ({len(lines)}):")
                        for line in lines[:20]:
                            print(f"  {line}")
                        if len(lines) > 20:
                            print(f"  ... ({len(lines) - 20} more)")
        elif entry.get("tracking") == "file" and entry.get("upstream_url"):
            pinned = entry.get("pinned_commit", "")
            remote = _remote_head(entry["upstream_url"])
            if remote and remote != pinned:
                # Only report as update if update_patches.py flagged PATCH UPDATE AVAILABLE
                if f"[{pid}]" in proc.stdout and "[PATCH UPDATE AVAILABLE]" in proc.stdout:
                    updates.append(f"NDS/{pid}: {pinned[:10]} -> {remote[:10]}")

    return errors, updates


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scope",
        choices=("all", "3ds", "nds"),
        default="all",
        help="Which upstream layer(s) to check (default: all)",
    )
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Fetch existing clones/submodules to display commit logs ahead",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Skip remote network queries; verify local pins and SHA-256 hashes only",
    )
    args = parser.parse_args()

    total_errors = 0
    all_updates: list[str] = []

    if args.scope in ("all", "3ds"):
        err, upd = check_3ds(fetch=args.fetch, offline=args.offline)
        total_errors += err
        all_updates.extend(upd)

    if args.scope in ("all", "nds"):
        err, upd = check_nds(fetch=args.fetch, offline=args.offline)
        total_errors += err
        all_updates.extend(upd)

    print("\n=== Summary ===")
    if all_updates:
        print(f"{len(all_updates)} upstream update(s) available:")
        for item in all_updates:
            print(f"  - {item}")
    else:
        print("All checked upstreams are up to date." if not args.offline else "Offline pin/hash check complete.")

    return 1 if total_errors else 0


if __name__ == "__main__":
    sys.exit(main())
