#!/usr/bin/env python3
"""Run the imported C pack reader against synthetic packs from the Python writer."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from bootstrap import ROOT
from import_ezequiel import execute
from prepare_project import PATCHES, apply_patch
import sys as _sys; _root = str(Path(__file__).resolve().parents[2]); (_root in _sys.path or _sys.path.insert(0, _root))
from tools.workspace import resolve_upstream_dir


def main():
    spec = json.loads((ROOT / 'upstream.lock').read_text())['sources']['ezequiel']
    ez_repo = resolve_upstream_dir('ezequiel')
    for component in ('pak', 'builder'):
        execute(ROOT, ez_repo, 'check', component)
    parent = ROOT / 'build/tests'
    parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pack-', dir=parent) as temporary:
        source = Path(temporary)
        for component in ('pak', 'builder'):
            manifest = json.loads((ROOT / spec['components'][component]['manifest']).read_text())
            for entry in manifest['files']:
                target = source / entry['source']
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / entry['destination'], target)
        subprocess.run(['make', '-C', str(source / 'port/pak'), 'TARGET=host', 'test'], check=True)
        # Keep the import baseline gate, then run the same reader tests against
        # the actual pack changes used by the integrated game build.
        for relative in PATCHES:
            patch = ROOT / relative
            if '--- a/port/pak/' in patch.read_text():
                apply_patch(source, patch, include='port/pak/*')
        subprocess.run(['make', '-C', str(source / 'port/pak'), 'TARGET=host', 'test'], check=True)


if __name__ == '__main__':
    main()
