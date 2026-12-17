## Summary
<!-- What changed and why? -->

## Area
- [ ] Layer 1: Base Enhanced incl. Nuzlocke (`src/`, `tools/build_patch.py`, `patches/`)
- [ ] Layer 2: Redux (`data/redux/`, `tools/build_redux.py`, `docs/redux/`)
- [ ] Strategy Guide Web PWA (`web/`, `tools/guide/`)
- [ ] Tooling / Repo Housekeeping

## Local Verification
<!-- CI covers ROM-free checks. Mark any additional checks you ran locally. -->
- [ ] `make payload && make rom && make verify`
- [ ] `make validate-redux && make redux && make verify-redux && make verify-docs`
- [ ] `make test-redux` (`.venv/bin/pytest tests/test_redux_gates.py`)
- [ ] `make guide-pages` (or `cd web && bun run check && bun run build && bun test`)
- [ ] `make test-nds` / `make test-battles` (if UI/overworld/battle changed)
