#!/usr/bin/env python3
"""Build the unchanged pinned reference, in separate version-specific source exports.

This establishes P0 reference binaries, not the integrated project's release engine.
Logs, exported sources, binaries and the machine-readable result stay under build/.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import time

from bootstrap import ROOT, checkout


VERSIONS = {'black2': 'b2_us', 'white2': 'w2_us'}


def undefined_symbols(output):
    required, weak = [], []
    for line in output.splitlines():
        fields = line.split()
        if not fields:
            continue
        if len(fields) != 2 or fields[0] not in ('U', 'w', 'v'):
            raise ValueError(f'Unexpected nm output: {line}')
        (required if fields[0] == 'U' else weak).append(fields[1])
    return required, weak


def toolchain(lock):
    devkitpro = Path(os.environ.get('DEVKITPRO', '/opt/devkitpro')).resolve()
    devkitarm = Path(os.environ.get('DEVKITARM', devkitpro / 'devkitARM')).resolve()
    pacman = devkitpro / 'pacman/bin/pacman'
    packages = dict(line.split(maxsplit=1) for line in subprocess.check_output(
        [str(pacman), '-Q', *lock['toolchain']['packages']], text=True).splitlines())
    if packages != lock['toolchain']['packages']:
        raise ValueError(f'Toolchain differs from upstream.lock: {packages}')
    gcc = subprocess.check_output([str(devkitarm / 'bin/arm-none-eabi-gcc'), '-dumpfullversion'], text=True).strip()
    if gcc != lock['toolchain']['gcc_version']:
        raise ValueError(f'GCC version differs: {gcc}')
    return dict(os.environ, DEVKITPRO=str(devkitpro), DEVKITARM=str(devkitarm)), packages


def build(version, repo, lock, jobs, env, packages):
    pin = lock['sources']['ezequiel']['commit']
    output = ROOT / 'build/baselines' / pin[:12] / version
    output.mkdir(parents=True, exist_ok=True)
    result = {'schema': 1, 'game': version, 'game_version': VERSIONS[version], 'source_commit': pin,
              'toolchain_packages': packages, 'scope': 'unchanged reference; not project integration',
              'build': 'running', 'runtime_tested': False, 'physical_hardware_tested': False}
    report = output / 'report.json'
    # Replace any previous success before starting; failed/interrupted attempts cannot look green.
    report.write_text(json.dumps(result, indent=2) + '\n')
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='source-', dir=output) as temporary:
        source = Path(temporary)
        with tempfile.TemporaryFile() as archive:
            subprocess.run(['git', '-C', str(repo), 'archive', pin], stdout=archive, check=True)
            archive.seek(0)
            with tarfile.open(fileobj=archive, mode='r:') as tree:
                tree.extractall(source, filter='data')
        command = ['make', '-C', str(source / 'port'), 'TARGET=3ds',
                   f'GAME_VERSION={VERSIONS[version]}', f'-j{jobs}']
        log = output / 'build.log'
        print(f'{version}: compiling; log: {log}', flush=True)
        with log.open('w') as stream:
            process = subprocess.run(command, env=env, stdout=stream, stderr=subprocess.STDOUT)
        text = log.read_text(errors='replace')
        result.update(build='pass' if process.returncode == 0 else 'fail', exit_code=process.returncode,
                      elapsed_seconds=round(time.monotonic() - started, 2),
                      warning_lines=sum('warning:' in line for line in text.splitlines()))
        if process.returncode == 0:
            for suffix in ['3dsx', 'elf', 'smdh']:
                binary = source / f'port/build/3ds/game/Black-And-White-2-3DS.{suffix}'
                if binary.exists():
                    destination = output / f'{version}-reference.{suffix}'
                    destination.write_bytes(binary.read_bytes())
                    result[suffix + '_sha256'] = hashlib.sha256(destination.read_bytes()).hexdigest()
            nm = Path(env['DEVKITARM']) / 'bin/arm-none-eabi-nm'
            elf = output / f'{version}-reference.elf'
            undefined = subprocess.check_output([str(nm), '--undefined-only', str(elf)], text=True).strip()
            required, weak = undefined_symbols(undefined)
            result['undefined_symbols'] = required
            result['undefined_weak_symbols'] = weak
            if required:
                result['build'] = 'fail'
        report.write_text(json.dumps(result, indent=2) + '\n')
        print(f'{version}: {result["build"]}; {result["warning_lines"]} warning lines; {report}', flush=True)
        return result['build'] == 'pass'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', choices=[*VERSIONS, 'both'], default='both')
    parser.add_argument('--jobs', type=int, default=max(1, os.cpu_count() or 8))
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    lock = json.loads((ROOT / 'upstream.lock').read_text())
    env, packages = toolchain(lock)
    repo = checkout('ezequiel', lock['sources']['ezequiel'])
    games = VERSIONS if args.game == 'both' else [args.game]
    results = [build(game, repo, lock, args.jobs, env, packages) for game in games]
    raise SystemExit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
