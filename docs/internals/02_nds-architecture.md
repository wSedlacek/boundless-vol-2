# NDS architecture

`nds/` builds the Nintendo DS ROM in two modular layers on top of `roms/boundless_black2.nds` (`BB2 v1.1.0`):

1. **Vol. I (`make rom` → `build/nds/bb2_vol1.nds`):** Compiles ARM5TE Thumb C payloads (`nds/payload/*.c`, `nds/overlays/*.c`, `shared/*.c`) via Clang/LLD (`nds/Makefile`) and injects hooks/binaries with `tools/nds/build_patch.py` and `tools/nds/patch_features.py`. Includes the opt-in Nuzlocke Challenge directly in Vol. I.
2. **Unwritten base (`make unwritten-base` → `build/nds/unwritten_base.nds`):** Compiles `data/unwritten/base/*.json` into 30 NitroFS NARCs + Unwritten-only ability code via `tools/unwritten/build_unwritten_base.py`.

Unwritten has no standalone NDS release; its New 3DS pak consumes `unwritten_base.nds`, so run `make nds unwritten-base verify-unwritten-base` before `make 3ds-unwritten-pak`.

## Hard constraints & traps

- **4 MB DS mode only.** Never assume DSi/TWL extended RAM; every NDS test runs in 4 MB DS mode with FreeBIOS.
- **35 KB Vol. I payload budget (`AL[7]`).** Vol. I payload code shares a fixed memory region right before the Unwritten ability overlay slot. Exceeding it fails linking with a payload overflow into that overlay slot. Keep hot/large Unwritten-only logic in the ability overlay, put enemy AI in the OV 170 `.ai_vm` section (see [`AI.md`](../nds/AI.md#memory-and-lifetime)), and never inflate Vol. I with local-only assets or dead code.
- **Always run `make verify` / `make verify-unwritten-base` after payload or hook edits.** `tools/nds/verify_rom.py` validates branch targets, symbol offsets, overlay headers, NitroFS counts, and Pokédex invariants.
- **Local extensions (`patches/local/`).** `tools/nds/local_extensions.py` loads untracked local hooks only when `BOUNDLESS_LOCAL_EXTENSION` is set, refusing any tracked file or path outside `patches/local/`.
- **NDS changes must stay in sync with 3DS.** Every engine/gameplay edit here needs its matching update in `compat/boundless-b2/` (or `shared/`). See [01_nds-3ds-parity.md](./01_nds-3ds-parity.md).

## Deep references

- Full ARM9 memory map & overlay table: [`docs/nds/ARCHITECTURE.md`](../nds/ARCHITECTURE.md)
- Feature inventory: [`docs/nds/FEATURE_CATALOG.md`](../nds/FEATURE_CATALOG.md)
- Battle AI design: [`docs/nds/AI.md`](../nds/AI.md)
- Upstream BB2 update procedure: [`docs/nds/UPDATING.md`](../nds/UPDATING.md)
