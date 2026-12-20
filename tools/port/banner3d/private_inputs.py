"""Where the banner's private, ROM-derived inputs live (`build/banner3d/`).

They are never committed, so a linked git worktree has none of its own: there each is taken from the main
checkout's `build/banner3d/`, where the importers write them. Without this a banner built in a new worktree
silently fell back to the stock motion and backdrop (2026-12-18).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
_TOOLS = str(ROOT / "tools")
if _TOOLS not in sys.path:
    sys.path.append(_TOOLS)

from tools.workspace import common_repo_root  # noqa: E402


def shared_dir() -> Path:
    """The `build/banner3d/` the importers write to: the main checkout's when in a worktree."""
    common = common_repo_root(ROOT)
    return (common or ROOT) / "build" / "banner3d"


def path(name: str) -> Path:
    """`build/banner3d/<name>` of this checkout if it has it, else the main checkout's."""
    local = ROOT / "build" / "banner3d" / name
    if local.is_file():
        return local
    shared = shared_dir() / name
    return shared if shared.is_file() else local
