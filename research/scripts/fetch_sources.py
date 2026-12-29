"""Prepare missing supplementary research data and verify existing local caches."""
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from research.scripts.ingest_dynamic_calc import load_backup

LOCK = Path(__file__).with_name("source_caches.lock.json")
CACHE = Path("research/sources")


def checkout(path, source):
    if not path.exists():
        with TemporaryDirectory(dir=path.parent) as tmp:
            for args in (
                ["init", "-q"],
                ["remote", "add", "origin", source["source_url"]],
                ["fetch", "--depth=1", "--filter=blob:none", "origin", source["revision"]],
                ["sparse-checkout", "set", "--no-cone", *source["paths"]],
                ["checkout", "-q", "--detach", "FETCH_HEAD"],
            ):
                subprocess.run(["git", *args], cwd=tmp, check=True)
            Path(tmp).rename(path)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=path, text=True).strip()
    if revision != source["revision"] or subprocess.check_output(["git", "status", "--porcelain"], cwd=path):
        raise SystemExit(f"Modified or unexpected checkout at {path}. Review before rebuilding.")


def main():
    lock = json.loads(LOCK.read_text())
    for name, expected in lock["dynamic_calc_json_sha256"].items():
        path = CACHE / "dynamic_calc" / f"{name}.json"
        if not path.exists():
            load_backup(name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"Dynamic-Calc cache changed for {name}. Review before rebuilding.")
    for source in lock["caches"]:
        path = CACHE / source["source_path"]
        path.parent.mkdir(exist_ok=True, parents=True)
        if source["sha256"] == "git-tree":
            checkout(path, source)
            continue
        if path.exists():
            data = path.read_bytes()
        else:
            with urlopen(source["source_url"], timeout=60) as response:
                data = response.read()
        if hashlib.sha256(data).hexdigest() != source["sha256"]:
            raise SystemExit(f"Source changed for {path}. Review the data before updating {LOCK}.")
        if not path.exists():
            path.write_bytes(data)


if __name__ == "__main__":
    main()
