# Contributing

Bug reports, documentation fixes, and pull requests are welcome. See
[docs/operations/00_development.md](docs/operations/00_development.md) for local
setup and [docs/internals/01_nds-3ds-parity.md](docs/internals/01_nds-3ds-parity.md)
for NDS and New 3DS parity expectations.

## Reporting problems

When opening an issue, include:

- the affected surface (NDS Vol. I/II, New 3DS Vol. I/II/III, or Strategy Guide / Patcher);
- the release version or commit SHA;
- a clear description of the issue and steps to reproduce it; and
- screenshots when relevant.

Do **not** attach Nintendo DS or Nintendo 3DS ROMs, CIAs, extracted ROM files,
`.pak`/`.narc` dumps, save files containing personal data, private extensions
(`patches/local/`), or copyrighted game data not already present in this
repository.

## Submitting pull requests

Keep pull requests focused and fill out the pull request template, including the
**Surfaces** and **Local Verification** sections.

Before submitting:

1. Confirm no `.nds`, `.srl`, `.dsi`, `.3ds`, `.cia`, `.cci`, `.cxi`, `.3dsx`,
   `.pak`, `.narc`, `.sdat`, `.bnr`, `.sav`, `.dsv`, executable, extracted-ROM
   binary, secret, or `patches/local/` file is staged.
2. Test gameplay or build changes locally using your own legally obtained,
   unmodified game copies.
3. Run `make check` (and `make test-web` when modifying `web/`).
4. Review `git status` and `git diff --stat` for accidental additions.

The automated content-safety workflow catches common prohibited file types,
oversized files, and exposed secrets, but it is not a substitute for reviewing
your diff.

## Rights, licensing, and attribution

Only contribute material you have the right to share.

- Original software contributed to this repository is licensed under the
  [GNU General Public License version 3](LICENSE), as described in
  [NOTICE.md](NOTICE.md).
- By submitting a pull request, you confirm that you have the authority to
  contribute your original work under GPLv3 and that it may be stored and
  publicly distributed as part of this repository.
- Do not add third-party patches, code, artwork, audio, or game assets without
  documented permission tracked in [PERMISSIONS.md](PERMISSIONS.md). No broader
  license is implied for third-party material.
