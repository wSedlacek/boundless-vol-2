# Contributing

Bug reports, documentation fixes, and pull requests are welcome. See
[docs/operations/00_development.md](docs/operations/00_development.md) for local
setup and [docs/internals/01_nds-3ds-parity.md](docs/internals/01_nds-3ds-parity.md)
for NDS and New 3DS parity expectations.

## Reporting problems

When opening an issue, include:

- the affected surface (NDS Vol. I/II, New 3DS Vol. I/II or Unwritten, or Strategy Guide / Patcher);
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
2. Run `git diff --check` and focused tests for your changes. For documentation
   alone, check the edited text and links.
3. Verify affected gameplay, ROM builds and releases locally with your own legally
   obtained game copies. Include replay evidence for visible gameplay changes.
4. Review `git status` and `git diff --stat` for accidental additions.

Wait for the required PR checks before merging. CI runs the ROM-free suites,
full web verification and applicable 3DS builds. Use `make check`, `make test-web`
or a release ELF locally to reproduce failures or when working offline.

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
