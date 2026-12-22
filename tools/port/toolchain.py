"""The pinned devkitARM toolchain and checks on what it links."""
import os
from pathlib import Path
import subprocess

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
    # An outer make's overrides (CI passes SHELL=) must not reach the game's Makefiles.
    env = {key: value for key, value in os.environ.items() if key not in ('MAKEFLAGS', 'MFLAGS', 'MAKEOVERRIDES')}
    return dict(env, DEVKITPRO=str(devkitpro), DEVKITARM=str(devkitarm)), packages
