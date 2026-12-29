"""Bind locally verified browser patches to the source tree deployed by Pages."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATCHER = ROOT / "web/public/patcher"
RELEASE = ROOT / "build/release"
RECEIPT = RELEASE / "pages-release.json"
ARCHIVE = RELEASE / "patcher.zip"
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
    required = {(1, p) for p in ("nds-rom", "3ds-cia")}
    if manifest["schemaVersion"] != 1 or manifest["baseUrl"] != "":
        raise ValueError("Pages requires the bundled patch manifest")
    names = set()
    for release in manifest["releases"]:
        key = (release["volume"], release["platform"])
        if key not in required or not release["parts"]:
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


def public_files() -> list[Path]:
    return [
        RELEASE / "licenses.txt",
        RELEASE / "boundless-black-2-v1.1.0-vol1.xdelta",
        RELEASE / "boundless-black-2-v1.1.0-vol1-from-black2.xdelta",
    ]


def public_hashes() -> dict[str, str]:
    hashes = {}
    for path in public_files():
        if path.is_symlink() or not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing public asset {path.name}")
        with path.open("rb") as handle:
            hashes[path.name] = hashlib.file_digest(handle, "sha256").hexdigest()
    return hashes


def stage(manifest: dict, chunks: Path, source: str, unwritten_digest: str) -> None:
    if clean_source() != source:
        raise ValueError("Source changed during the release build")
    if (PATCHER / "releases").exists():
        shutil.rmtree(PATCHER / "releases")
    standard = PATCHER / "standard"
    standard.mkdir(parents=True, exist_ok=True)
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
        "revision": revision(),
        "desktopSha256": public_hashes(),
        "sourceSha256": source,
        "manifestSha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "localUnwrittenPatchSha256": unwritten_digest,
    })


def revision() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def verify_release(patcher: Path) -> None:
    receipt = json.loads(RECEIPT.read_bytes())
    raw = (patcher / "manifest.json").read_bytes()
    if not re.fullmatch(r"[a-f0-9]{64}", receipt.get("localUnwrittenPatchSha256", "")):
        raise ValueError("Missing local Unwritten patch digest")
    if receipt.get("revision") != revision():
        raise ValueError("Pages release belongs to another commit")
    if receipt.get("sourceSha256") != source_hash() or receipt.get("manifestSha256") != hashlib.sha256(raw).hexdigest():
        raise ValueError("Stale Pages release. Rebuild with make release-pages on the merged source")
    names = verify_bundle(patcher, json.loads(raw))
    if {p.name for p in patcher.iterdir()} != {"manifest.json", "standard"} or {
        p.name for p in (patcher / "standard").iterdir()
    } != names:
        raise ValueError("Unexpected files in Pages patch bundle")


def package() -> None:
    verify_release(PATCHER)
    with zipfile.ZipFile(ARCHIVE, "w") as bundle:
        bundle.write(RECEIPT, RECEIPT.name)
        bundle.write(PATCHER / "manifest.json", "manifest.json")
        for chunk in sorted((PATCHER / "standard").iterdir()):
            bundle.write(chunk, f"standard/{chunk.name}")


def restore() -> None:
    with zipfile.ZipFile(ARCHIVE) as bundle:
        names = bundle.namelist()
        if len(names) != len(set(names)) or not {"manifest.json", RECEIPT.name} <= set(names):
            raise ValueError("Duplicate or missing release metadata")
        for entry in bundle.infolist():
            if entry.filename not in ("manifest.json", RECEIPT.name) and not re.fullmatch(
                r"standard/[a-f0-9]{64}\.bin", entry.filename
            ):
                raise ValueError(f"Unexpected release asset {entry.filename}")
            if entry.compress_type != zipfile.ZIP_STORED:
                raise ValueError("Expected uncompressed release archive")
        for name in names:
            bundle.extract(name, RELEASE if name == RECEIPT.name else PATCHER)
    verify_release(PATCHER)


def publish(tag: str) -> None:
    if not re.fullmatch(r"v[A-Za-z0-9][A-Za-z0-9._-]*", tag):
        raise ValueError("Set TAG to a new release tag starting with v")
    clean_source()
    head = revision()
    refs = subprocess.check_output(
        ["git", "ls-remote", "origin", "refs/heads/main", f"refs/tags/{tag}"], cwd=ROOT, text=True
    )
    if refs.strip() != f"{head}\trefs/heads/main":
        raise ValueError("Publish from current origin/main with an unused tag")
    verify_release(ROOT / "web/dist/patcher")
    package()
    if public_hashes() != json.loads(RECEIPT.read_bytes())["desktopSha256"]:
        raise ValueError("Desktop assets changed. Run make release-pages")
    origin = subprocess.check_output(["git", "remote", "get-url", "origin"], cwd=ROOT, text=True).strip()
    repo = subprocess.check_output(
        ["gh", "repo", "view", origin, "--json", "nameWithOwner", "--jq", ".nameWithOwner"], cwd=ROOT, text=True
    ).strip()
    subprocess.run(
        ["gh", "release", "create", tag, "--repo", repo, "--target", head, "--generate-notes", ARCHIVE, *public_files()],
        cwd=ROOT, check=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["restore", "verify", "publish"], nargs="?", default="verify")
    parser.add_argument("tag", nargs="?")
    args = parser.parse_args()
    if args.command == "publish":
        publish(args.tag or "")
    elif args.command == "restore":
        restore()
    else:
        verify_release(ROOT / "web/dist/patcher")
