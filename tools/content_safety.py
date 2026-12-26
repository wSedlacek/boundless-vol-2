"""Reject prohibited ROMs, packages, extracted binaries, oversized blobs, and secrets."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

MAX_TRACKED_BYTES = 100_000_000

PROHIBITED_EXTENSIONS = (
    ".nds",
    ".srl",
    ".dsi",
    ".3ds",
    ".cia",
    ".cci",
    ".cxi",
    ".3dsx",
    ".sav",
    ".dsv",
    ".pak",
    ".narc",
    ".sdat",
    ".bnr",
    ".exe",
    ".dll",
    ".com",
    ".msi",
    ".bat",
    ".cmd",
    ".ps1",
    ".jar",
)

SAVESTATE_RE = re.compile(r"\.ml\d+$")

PROHIBITED_PREFIXES = (
    "roms/",
    "patches/local/",
    "extracted/",
    "data_pack/",
    "build/",
)

PROHIBITED_BASENAMES = frozenset({
    "arm7.bin",
    "arm9.bin",
    "banner.bin",
    "header.bin",
    "y7.bin",
    "y9.bin",
})

SECRET_PATTERNS = (
    (
        "private key",
        re.compile(
            r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----"
            r"(?:\\r?\\n|\r?\n)[A-Za-z0-9+/=\s-]{24,}"
        ),
    ),
    (
        "GitHub token",
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    ),
)

TEXT_SCAN_MAX_BYTES = 2_000_000


def _git_tree_sizes(repo_root: Path) -> dict[str, int]:
    """Return committed blob sizes from HEAD without requiring blobs on disk."""
    result = subprocess.run(
        ["git", "ls-tree", "-r", "-z", "-l", "HEAD"],
        cwd=repo_root,
        capture_output=True,
    )
    if result.returncode != 0:
        return {}
    sizes: dict[str, int] = {}
    for entry in result.stdout.split(b"\0"):
        if not entry:
            continue
        meta, _, path_bytes = entry.partition(b"\t")
        parts = meta.decode("ascii", errors="replace").split()
        if len(parts) < 4 or parts[1] != "blob" or parts[3] == "-":
            continue
        sizes[path_bytes.decode("utf-8", errors="surrogateescape")] = int(parts[3])
    return sizes


def _tracked_files(repo_root: Path) -> dict[str, int]:
    """Return tracked repository paths mapped to their byte sizes."""
    tree_sizes = _git_tree_sizes(repo_root)
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=repo_root,
        check=True,
        capture_output=True,
    )
    files: dict[str, int] = {}
    for raw in result.stdout.split(b"\0"):
        if not raw:
            continue
        rel = raw.decode("utf-8", errors="surrogateescape")
        disk = repo_root / rel
        if disk.is_file() and not disk.is_symlink():
            files[rel] = disk.stat().st_size
        elif rel in tree_sizes:
            files[rel] = tree_sizes[rel]
        else:
            files[rel] = 0
    for rel, size in tree_sizes.items():
        files.setdefault(rel, size)
    return files


def scan_repository(repo_root: Path = ROOT, *, max_bytes: int = MAX_TRACKED_BYTES) -> list[str]:
    """Scan tracked files in repo_root and return human-readable violation messages."""
    violations: list[str] = []
    tracked = _tracked_files(repo_root)

    for rel in sorted(tracked):
        size = tracked[rel]
        lower = rel.lower()
        base = lower.rsplit("/", 1)[-1]

        if lower.endswith(PROHIBITED_EXTENSIONS) or SAVESTATE_RE.search(lower):
            violations.append(f"Prohibited file type: {rel}")

        if (
            lower.startswith(PROHIBITED_PREFIXES)
            or "/dspre/" in f"/{lower}/"
            or "cascadewhite" in lower
        ):
            violations.append(f"Prohibited path or private asset: {rel}")

        if base in PROHIBITED_BASENAMES:
            violations.append(f"Prohibited extracted-ROM binary: {rel}")

        if size >= max_bytes:
            violations.append(
                f"File meets or exceeds safety limit ({max_bytes:,} bytes): {rel} ({size:,} bytes)"
            )

        disk = repo_root / rel
        if size <= TEXT_SCAN_MAX_BYTES and disk.is_file() and not disk.is_symlink():
            raw = disk.read_bytes()
            if b"\x00" in raw:
                continue
            text = raw.decode("utf-8", errors="replace")
            for label, pattern in SECRET_PATTERNS:
                if pattern.search(text):
                    violations.append(f"Possible {label} detected: {rel}")

    return violations


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root to scan")
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=MAX_TRACKED_BYTES,
        help=f"Maximum allowed tracked file size in bytes (default: {MAX_TRACKED_BYTES})",
    )
    args = parser.parse_args(argv)

    violations = scan_repository(args.root, max_bytes=args.max_bytes)
    if violations:
        for line in violations:
            print(f"::error::{line}" if sys.stderr.isatty() is False else line, file=sys.stderr)
        return 1
    print("Content safety check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
