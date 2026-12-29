"""Bind locally verified browser patches to the source tree deployed by Pages."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATCHER = ROOT / "web/public/patcher"
RECEIPT = ROOT / ".github/pages-release.json"
# Paths that never reach a patch, so changing them keeps a finished release valid. CI still tests the
# guide it deploys. Anything not listed here counts as a build input.
NOT_PATCH_INPUTS = (b".agents/", b".github/", b"docs/", b"relay/", b"tests/", b"web/", b"AGENTS.md", b"README.md")


def is_patch_input(path: bytes) -> bool:
    # Unwritten packs its trainer parties from the guide's JSON.
    return not path.startswith(NOT_PATCH_INPUTS) or path.startswith(b"web/src/lib/") and path.endswith(b".json")


def source_hash() -> str:
    # Tree entries survive squash merges and include submodules and sparse checkout omissions.
    tree = subprocess.check_output(["git", "ls-tree", "-rz", "HEAD"], cwd=ROOT)
    digest = hashlib.sha256()
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        path = entry.split(b"\t", 1)[1]
        if is_patch_input(path):
            digest.update(entry + b"\0")
    return digest.hexdigest()


def clean_source() -> str:
    if subprocess.check_output(["git", "status", "--porcelain", "--ignore-submodules=untracked"], cwd=ROOT):
        raise ValueError("Commit source changes and start make release-pages from a clean checkout")
    return source_hash()


def verify_bundle(patcher: Path, manifest: dict) -> set[str]:
    required = {(v, p) for v in (1, 2) for p in ("nds-rom", "3ds-cia")}
    if manifest["schemaVersion"] != 1 or manifest["baseUrl"] != "":
        raise ValueError("Pages requires the bundled patch manifest")
    names = set()
    for release in manifest["releases"]:
        key = (release["volume"], release["platform"])
        if key not in required or release["has3dBackgrounds"] is not False or not release["parts"]:
            raise ValueError(f"Invalid Pages release {key}")
        if not manifest["updatedAt"] or release["builtAt"] != manifest["updatedAt"]:
            raise ValueError(f"Stale Pages patch for {key}")
        required.remove(key)
        digest = hashlib.sha256()
        size = 0
        for part in release["parts"]:
            name = part["sha256"] + ".bin"
            if not re.fullmatch(r"[a-f0-9]{64}\.bin", name) or part["url"] != f"/patcher/standard/{name}":
                raise ValueError(f"Invalid Pages chunk URL for {key}")
            data = (patcher / "standard" / name).read_bytes()
            if len(data) != part["size"] or hashlib.sha256(data).hexdigest() != part["sha256"]:
                raise ValueError(f"Corrupt Pages chunk {name}")
            digest.update(data)
            size += len(data)
            names.add(name)
        if digest.hexdigest() != release["patchSha256"] or size != release["patchSize"]:
            raise ValueError(f"Corrupt assembled patch for {key}")
    if required:
        raise ValueError(f"Missing Pages releases {required}")
    return names


def write_json(path: Path, value: dict) -> None:
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def stage(manifest: dict, chunks: Path, source: str, unwritten_digest: str) -> None:
    if clean_source() != source:
        raise ValueError("Source changed during the release build")
    standard = PATCHER / "standard"
    for release in manifest["releases"]:
        for part in release["parts"]:
            name = part["sha256"] + ".bin"
            temporary = standard / (name + ".tmp")
            shutil.copyfile(chunks / Path(part["url"]).name, temporary)
            temporary.replace(standard / name)
            part["url"] = f"/patcher/standard/{name}"
    names = verify_bundle(PATCHER, manifest)
    path = PATCHER / "manifest.json"
    write_json(path, manifest)
    for chunk in standard.glob("*.bin"):
        if chunk.name not in names and re.fullmatch(r"[a-f0-9]{64}\.bin", chunk.name):
            chunk.unlink()
    write_json(RECEIPT, {
        "sourceSha256": source,
        "manifestSha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "localUnwrittenPatchSha256": unwritten_digest,
    })


def verify_release(patcher: Path) -> None:
    receipt = json.loads(RECEIPT.read_bytes())
    raw = (patcher / "manifest.json").read_bytes()
    if not re.fullmatch(r"[a-f0-9]{64}", receipt.get("localUnwrittenPatchSha256", "")):
        raise ValueError("Missing local Unwritten patch digest")
    if receipt.get("sourceSha256") != source_hash() or receipt.get("manifestSha256") != hashlib.sha256(raw).hexdigest():
        raise ValueError("Stale Pages release. Rebuild with make release-pages on the merged source")
    names = verify_bundle(patcher, json.loads(raw))
    if {p.name for p in patcher.iterdir()} != {"manifest.json", "standard"} or {
        p.name for p in (patcher / "standard").iterdir()
    } != names:
        raise ValueError("Unexpected files in Pages patch bundle")


if __name__ == "__main__":
    verify_release(ROOT / "web/dist/patcher")
