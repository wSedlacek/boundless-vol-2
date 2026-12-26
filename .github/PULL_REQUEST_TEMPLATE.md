## Summary
<!-- What changed and why? -->

## Area
- [ ] NDS Layer 1: Vol. I incl. Nuzlocke (`nds/`, `shared/`, `tools/nds/`, `patches/nds/`)
- [ ] NDS Layer 2: Vol. II (`data/vol2/`, `tools/vol2/`, `docs/vol2/`)
- [ ] Vol. III, New 3DS only (`compat/boundless-vol3/`, `data/vol3/`, `tools/vol3/`, `docs/vol3/`)
- [ ] Native New 3DS Port (`3ds_port/`, `compat/boundless-b2/`, `builder/`, `patches/{pokebw2,port}/`, `tools/port/`)
- [ ] Strategy Guide Web PWA (`web/`, `data/guide/`, `tools/guide/`)
- [ ] Tooling / Repo Housekeeping

## Surfaces
<!-- One line each. See docs/internals/01_nds-3ds-parity.md#the-surfaces-section -->
- **NDS:**
- **3DS (and Vol. III):**
- **Shared C (`shared/`):**
- **Save ABI:**
- **Web / Strategy Guide:**

## Local Verification
<!-- CI covers ROM-free NDS, 3DS, and Web checks. Mark any additional checks you ran locally. -->
- [ ] `make check`
- [ ] `make payload && make rom && make verify`
- [ ] `make validate-vol2 && make vol2 && make verify-vol2 && make verify-docs`
- [ ] `make test-3ds-host && make test-banner`
- [ ] `make 3ds-elf` / `make 3ds-cia`
- [ ] `make validate-vol3 && make 3ds-vol3-elf` / `make 3ds-vol3-cia`
- [ ] `make test-web` / `make guide-pages`
- [ ] `make test-nds` / `make test-3ds` / `make test-parity` / `make test-battles`

## Content Safety & Rights
- [ ] No ROMs, CIAs, saves, extracted game binaries, secrets, or `patches/local/` files are included
- [ ] I have the right to share this contribution under [LICENSE](../LICENSE) and [NOTICE.md](../NOTICE.md) (and any third-party material is tracked in [PERMISSIONS.md](../PERMISSIONS.md))
