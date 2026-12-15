## Summary
<!-- What changed and why? -->

## Area
- [ ] Layer 1: Base Enhanced (`src/`, `tools/build_patch.py`, `patches/`)
- [ ] Layer 2a: Redux (`data/redux/`, `tools/build_redux.py`, `docs/redux/`)
- [ ] Layer 2b: Nuzlocke
- [ ] Strategy Guide Web PWA (`web/`, `tools/guide/`)
- [ ] Tooling / Repo Housekeeping

## Local Verification
<!-- No cloud CI beyond GitHub Pages — check what was verified locally. -->
- [ ] `make payload && make rom && make verify`
- [ ] `make rom-nuzlocke && make verify-nuzlocke`
- [ ] `make validate-redux && make redux && make verify-redux`
- [ ] `.venv/bin/pytest tests/test_redux_gates.py`
- [ ] `make guide-pages` (or `cd web && bun run check && bun run build && bun test`)
- [ ] Headless NDS visual check (`tools/headless_nds.py`), if UI/overworld/battle changed
