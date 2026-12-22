#!/usr/bin/env python3
"""Move a devkitPro installation to the exact package versions pinned in upstream.lock (used by CI).

Only for the libraries: devkitARM and the host tools come with the container image.
"""
import json
import subprocess

from bootstrap import ROOT

REPOSITORY = 'https://pkg.devkitpro.org/packages'


def main():
    pinned = json.loads((ROOT / 'upstream.lock').read_text())['toolchain']['packages']
    installed = dict(line.split(maxsplit=1) for line in subprocess.check_output(['dkp-pacman', '-Q'], text=True).splitlines())
    urls = [f'{REPOSITORY}/{name}-{version}-any.pkg.tar.zst'
            for name, version in pinned.items() if installed.get(name) != version]
    if urls:
        subprocess.run(['dkp-pacman', '-U', '--noconfirm', *urls], check=True)


if __name__ == '__main__':
    main()
