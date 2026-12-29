# builder

PC-side data pack builder imported from EzequielLuppino's port (byte-checked via `3ds_port/UPSTREAM_builder.json`).
Verifies stock Black 2 / White 2 ROM dumps, extracts NitroFS assets locally under `build/`, and produces the `.pak`
files consumed by `.3dsx` builds and embedded into standalone `.cia` RomFS images by `tools/port/build_cia.py`. Synthetic
writer/reader cross-checks run with `make test`. Nothing game-derived is committed.
