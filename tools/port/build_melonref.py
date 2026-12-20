#!/usr/bin/env python3
"""Build the pinned DS reference core with a host-only input-call observer."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
COMMIT = '8818c4fe2c48790c94bf84d49e91bbd82efe5ebc'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def apply_observers(source, patches):
    """Compare against complete/prefix patch states before changing any existing file.

    Checking each patch in reverse against the final tree fails when a later
    patch changes its context. Reconstruct the ordered stack from HEAD instead.
    """
    paths = sorted({match for patch in patches
                    for match in re.findall(r'^--- a/(.+)$', patch.read_text(), re.M)})
    if not paths or any(Path(path).is_absolute() or '..' in Path(path).parts for path in paths):
        raise ValueError('invalid observer patch paths')
    with tempfile.TemporaryDirectory(prefix='melonref-observers-') as temporary:
        staged = Path(temporary)
        allowed = {path: set() for path in paths}
        for path in paths:
            data = subprocess.check_output(['git', '-C', str(source), 'show', 'HEAD:' + path])
            target = staged / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            allowed[path].add(data)
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(staged.parent))
        for patch in patches:
            subprocess.run(['git', 'apply', '--whitespace=error', str(patch.resolve())],
                           cwd=staged, env=env, check=True, capture_output=True)
            for path in paths:
                allowed[path].add((staged / path).read_bytes())
        for path in paths:
            target = source / path
            if target.is_symlink() or target.read_bytes() not in allowed[path]:
                raise ValueError(f'observer stack does not match {path}; existing edits left untouched')
        for path in paths:
            target = source / path
            data = (staged / path).read_bytes()
            if target.read_bytes() != data:
                target.write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'build/refs/melonds')
    parser.add_argument('--jobs', type=int, default=min(32, max(1, os.cpu_count() or 8)))
    args = parser.parse_args()
    source = args.source.resolve()
    if args.jobs < 1 or args.jobs > 32:
        parser.error('--jobs must be in 1..32')
    commit = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    if commit != COMMIT:
        parser.error(f'reference source must be pinned to {COMMIT}; existing checkout left untouched')
    patches = [ROOT / 'tools/port/melonref' / name for name in
               ('input-observer.patch', 'display-observer.patch', 'video-observer.patch')]
    try:
        apply_observers(source, patches)
    except ValueError as error:
        parser.error(str(error))
    output = ROOT / 'build/melonref'
    output.mkdir(parents=True, exist_ok=True)
    core = source / 'build-core'
    with (output / 'build.log').open('w') as log:
        subprocess.run(['cmake', '-S', str(source), '-B', str(core), '-G', 'Ninja',
                        '-DBUILD_QT_SDL=OFF', '-DENABLE_JIT=OFF', '-DENABLE_GDBSTUB=OFF',
                        '-DENABLE_OGLRENDERER=OFF', '-DENABLE_LTO=OFF', '-DCMAKE_BUILD_TYPE=Release'],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
        subprocess.run(['cmake', '--build', str(core), '--target', 'core', '-j', str(args.jobs)],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
        with tempfile.TemporaryDirectory(prefix='melonref-link-', dir=output) as temporary:
            binary = Path(temporary) / 'melonref'
            subprocess.run(['c++', '-std=c++17', '-O2', '-I' + str(source / 'src'),
                            '-I' + str(core / 'src'), '-I' + str(source / 'src/teakra/include'),
                            str(ROOT / 'tools/port/melonref/melonref.cpp'), str(core / 'src/libcore.a'),
                            str(core / 'src/teakra/src/libteakra.a'), '-o', str(binary)],
                           stdout=log, stderr=subprocess.STDOUT, check=True)
            shutil.copy2(binary, output / 'melonref')
    report = {'reference_commit': COMMIT, 'observer_patch_sha256': digest(patches[0]),
              'display_observer_patch_sha256': digest(patches[1]),
              'video_observer_patch_sha256': digest(patches[2]),
              'nds_cpp_sha256': digest(source / 'src/NDS.cpp'),
              'arm_cpp_sha256': digest(source / 'src/ARM.cpp'),
              'driver_sha256': digest(ROOT / 'tools/port/melonref/melonref.cpp'),
              'binary_sha256': digest(output / 'melonref'), 'input_clock': 'GFL_HIDUpdate entry observer',
              'guest_code_modified': False, 'guest_cycle_accounting_modified': False}
    (output / 'build-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'Reference built: {output / "melonref"}; input calls observed without guest patches')


if __name__ == '__main__':
    main()
