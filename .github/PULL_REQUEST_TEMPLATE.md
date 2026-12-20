## Summary
<!-- What changed and why? -->

## Area
- [ ] NDS Layer 1: Base Enhanced incl. Nuzlocke (`nds/`, `shared/`, `tools/nds/`, `patches/nds/`)
- [ ] NDS Layer 2: Redux (`data/redux/`, `tools/redux/`, `docs/redux/`)
- [ ] Native New 3DS Port (`3ds_port/`, `compat/boundless-b2/`, `builder/`, `patches/{pokebw2,port}/`, `tools/port/`)
- [ ] Strategy Guide Web PWA (`web/`, `data/guide/`, `tools/guide/`)
- [ ] Tooling / Repo Housekeeping

## Local Verification
<!-- CI covers ROM-free NDS, 3DS, and Web checks. Mark any additional checks you ran locally. -->
- [ ] `make ci-nds && make ci-3ds`
- [ ] `make payload && make rom && make verify`
- [ ] `make validate-redux && make redux && make verify-redux && make verify-docs`
- [ ] `make import-check && make test-3ds-host && make test-banner`
- [ ] `make boundless` / `make boundless-cia`
- [ ] `make test-web` / `make guide-pages`
- [ ] `make test-nds` / `make test-3ds` / `make test-parity` / `make test-battles`
