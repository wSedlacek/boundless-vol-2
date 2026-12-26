"""Tie hidden and background Azahar replays to a T3 thread in one checkout."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def replay_owner(root: Path, thread: str) -> str:
    return hashlib.sha256(os.fsencode(root.resolve()) + b"\0" + thread.encode()).hexdigest()


def settle_azahar(root: Path, dry_run: bool) -> None:
    worktree = os.environ.get("T3CODE_WORKTREE_PATH")
    if sys.platform != "darwin" or (not worktree and not dry_run):
        return
    if worktree and Path(worktree).resolve() != root:
        return
    if subprocess.run(["/usr/bin/pgrep", "-x", "azahar"], stdout=subprocess.DEVNULL).returncode == 1:
        return

    # Settle terminals receive the worktree path but may lack a thread ID.
    # Shared worktrees can have several owners. Never infer settlement from cwd.
    cli = os.environ.get("T3CODE_CLI_PATH") or shutil.which("t3") or Path.home() / ".t3/bin/t3"
    thread = os.environ.get("T3CODE_THREAD_ID")
    result = subprocess.check_output(
        [cli, "thread", "list", "--project", str(root), "--json"], timeout=15,
    )
    threads = json.loads(result)
    if not isinstance(threads, list) or not all(
        isinstance(row, dict) and isinstance(row.get("threadId"), str) for row in threads
    ):
        raise ValueError("unexpected T3 thread list")
    owners = [
        replay_owner(root, row["threadId"]) for row in threads
        if row["settled"] is True and row["threadId"] and (not thread or row["threadId"] == thread)
    ]
    if owners:
        script = Path(__file__).parent / "port/settle_azahar.swift"
        subprocess.run(
            ["/usr/bin/xcrun", "--toolchain", "default", "swift", script, *(["--dry-run"] if dry_run else [])],
            input="\n".join(owners), text=True, check=True, timeout=30,
        )
