#!/usr/bin/env python3
"""Validate in-repo Agent Skills for Codex, Claude, Grok, Antigravity, and shared roots."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / ".agents" / "skills"

HARNESS_ROOTS = {
    "agents (canonical)": CANONICAL,
    "claude": ROOT / ".claude" / "skills",
    "codex": ROOT / ".codex" / "skills",
    "grok": ROOT / ".grok" / "skills",
}


def parse_frontmatter(text: str) -> dict[str, str] | None:
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end < 0:
        return None
    data: dict[str, str] = {}
    key: str | None = None
    for line in text[3:end].splitlines():
        if not line.strip():
            continue
        if line.startswith(" ") and key:
            data[key] = f"{data.get(key, '')} {line.strip()}".strip()
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip().strip('"').strip("'")
    return data


def main() -> int:
    errors: list[str] = []
    skills = sorted(
        p for p in CANONICAL.iterdir() if p.is_dir() and not p.name.startswith(".")
    )
    if not skills:
        errors.append("no skills in .agents/skills")

    names: list[str] = []
    for skill_dir in skills:
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{skill_dir.name}: missing SKILL.md")
            continue
        text = skill_md.read_text(encoding="utf-8")
        meta = parse_frontmatter(text)
        if not meta:
            errors.append(f"{skill_dir.name}: missing YAML frontmatter")
            continue
        name = meta.get("name", "")
        desc = meta.get("description", "")
        if not name:
            errors.append(f"{skill_dir.name}: frontmatter missing name")
        elif name != skill_dir.name:
            errors.append(
                f"{skill_dir.name}: name={name!r} does not match directory"
            )
        if not desc:
            errors.append(f"{skill_dir.name}: frontmatter missing description")
        elif len(desc) > 1024:
            errors.append(
                f"{skill_dir.name}: description > 1024 chars ({len(desc)})"
            )
        names.append(skill_dir.name)
        for match in re.finditer(r"`(references/[^`]+)`", text):
            rel = match.group(1)
            if not (skill_dir / rel).exists():
                errors.append(f"{skill_dir.name}: missing referenced {rel}")
        for child in skill_dir.iterdir():
            if child.is_dir() and (child / "SKILL.md").exists():
                errors.append(
                    f"{skill_dir.name}: nested skill package {child.name}/ "
                    "(Antigravity scans one level deep)"
                )

    print("Skills:", ", ".join(names) if names else "(none)")
    print()
    for label, path in HARNESS_ROOTS.items():
        ok = path.exists() and path.resolve() == CANONICAL.resolve()
        listing = (
            sorted(p.name for p in path.iterdir() if p.is_dir())
            if path.exists()
            else []
        )
        missing = sorted(set(names) - set(listing))
        status = "OK" if ok and not missing else "FAIL"
        resolved = path.resolve() if path.exists() else "MISSING"
        print(f"{status:4} {label:22} -> {path} (resolve={resolved})")
        if not ok:
            errors.append(f"{label}: must symlink/resolve to {CANONICAL}")
        if missing:
            errors.append(f"{label}: missing skills {missing}")
        for skill_name in names:
            target = path / skill_name / "SKILL.md"
            if not target.is_file():
                errors.append(f"{label}: {skill_name}/SKILL.md not readable")

    print()
    if errors:
        print("ERRORS:")
        for err in errors:
            print(" -", err)
        return 1
    print("All harness paths OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
