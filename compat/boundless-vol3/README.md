# Boundless Vol. III compatibility package

Vol. III builds on `boundless-b2`. See [docs/vol3](../../docs/vol3/README.md) for the campaign, builds and saves. `manifest.json` lists the patches in the order they apply:

1. The pinned upstream sources with `patches/pokebw2/` and `patches/port/`.
2. The `boundless-b2` patches, then `0001-vol3-core-hooks.patch` (`patches`).
3. The native sources of both packages, copied from their `src/` folders.
4. The remaining patches (`post_patches`). They apply after the copy because several of them edit `bb2_*.c`.

Put new behavior in `src/vol3_*.c` and keep a patch to the hook that calls it. To change a patch, use `tools/port/patch_stack.py` (see the `patch-authoring` skill).

| Patches | Area |
| --- | --- |
| `0001`, `0002` | Hooks the rest of Vol. III builds on: maps, scripts, trainers, menus, battle |
| `0003`–`0005`, `0015` | Story: Aspertia's start, protagonist journeys, act endings, reunion |
| `0006`, `0008`, `0010`, `0014` | Act I presentation: capture demo, Xtransceiver calls, backdrops and beacons, route gates |
| `0007`, `0013`, `0017` | Pokédex and Town Map: habitats, areas, regional habitats |
| `0009`, `0011`, `0012`, `0016` | Act I systems: followers, hidden items and Nuzlocke areas, badge case, Celebi protection |
| `0018` | Engine hooks for the Act I gym puzzles in `src/vol3_bw1_gyms.c` |
| `0019` | Giant Chasm Ghetsis Mid-Battle Fracture, Vault #2, and Act I ideology work sync in `src/vol3_fracture.c` |
