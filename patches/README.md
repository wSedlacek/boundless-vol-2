# Patch Queues (`patches/`)

All patch queues are strictly isolated by target:

- **[`patches/nds/`](nds/):** NDS Layer 1 upstream manifest (`manifest.json`), Overworld Encounters binaries (`ow_encounters_al{6,7}.bin`), vendored `.xdelta`/`.bps`, and 3 pinned upstream git submodules under `patches/nds/upstream/`.
- **[`patches/pokebw2/`](pokebw2/):** 15 ordered native 3DS game/SDK port patches (`0001`–`0015`).
- **[`patches/port/`](port/):** 10 ordered native 3DS resident PICA200/compositor/HAL patches (`0001`–`0010`).

Boundless-specific native 3DS patches live separately in [`compat/boundless-b2/patches/`](../compat/boundless-b2/patches/).
