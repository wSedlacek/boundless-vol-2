# 3ds_port/nitro

The DS hardware layer for pokebw2's SDK: Platinum3DS's hardware layer under pokebw2's SDK, imported from Ezequiel's Black 2 port, plus the DS-side renderer parts (2D drawer, geometry engine). See [docs/3ds/ARCHITECTURE.md](../../docs/3ds/ARCHITECTURE.md) §4.1, §4.4, §4.5.

The source import is present. `UPSTREAM.json` records every imported file's original path, Git blob,
SHA-256 and executable mode at the pinned Ezequiel commit. All imported files are byte-identical; replacement
bottom-menu files and their Town Map panel are excluded. Preserve embedded notices. Verify with `make import-check`
after bootstrap. The build preparer reconstructs the original `port/` layout in a disposable directory and applies
our explicit port patches there; `make sdk` and `build_sdk.py --stage core` compile against the selected pokebw2 pin.
