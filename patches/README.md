# Patch Queues (`patches/`)

All patch queues are strictly isolated by target:

- **[`patches/nds/`](nds/):** NDS Layer 1 upstream manifest (`manifest.json`), Overworld Encounters binaries (`ow_encounters_al{6,7}.bin`), vendored `.xdelta`/`.bps`, and 3 pinned upstream git submodules under `patches/nds/upstream/`.
- **[`patches/pokebw2/`](pokebw2/):** 18 ordered native 3DS game/SDK port patches (`0001`–`0018`).
- **[`patches/port/`](port/):** 10 ordered native 3DS resident PICA200/compositor/HAL patches (`0001`–`0010`).

Boundless-specific native 3DS patches live separately in [`compat/boundless-b2/patches/`](../compat/boundless-b2/patches/), and Vol. III's in [`compat/boundless-vol3/patches/`](../compat/boundless-vol3/README.md).

The 3DS stacks apply in this order: `pokebw2`, `port`, `boundless-b2`, `boundless-vol3`. Every 3DS patch is generated, never hand-edited: `tools/port/patch_stack.py` turns the stacks into a git repository with one commit per patch and writes the commits back in one canonical diff format. `make check-port-patches` fails when a tracked patch differs from that output.
