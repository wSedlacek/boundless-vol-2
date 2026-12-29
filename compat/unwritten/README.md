# Pokémon Unwritten compatibility package

Unwritten builds on `boundless-b2`. See [docs/unwritten](../../docs/unwritten/README.md) for the campaign, builds and saves. `manifest.json` lists the patches in the order they apply:

1. The pinned upstream sources with `patches/pokebw2/` and `patches/port/`.
2. The `boundless-b2` patches, then `0001-unwritten-core-hooks.patch` (`patches`).
3. The native sources of both packages, copied from their `src/` folders.
4. The remaining patches (`post_patches`). They apply after the copy because several of them edit `bb2_*.c`.

Put new behavior in `src/unwritten_*.c` and keep a patch to the hook that calls it. To change a patch, use `tools/port/patch_stack.py` (see the `patch-authoring` skill).

| Patches | Area |
| --- | --- |
| `0001`, `0002` | Hooks the rest of Unwritten builds on: maps, scripts, trainers, menus, battle |
| `0003` to `0005`, `0015` | Story: Aspertia's start, protagonist journeys, act endings with the credits and THE END, reunion |
| `0006`, `0008`, `0010`, `0014` | Act I presentation: capture demo, Xtransceiver calls, backdrops and beacons, route gates |
| `0007`, `0013`, `0017` | Pokédex and Town Map: habitats, areas, regional habitats |
| `0009`, `0011`, `0012`, `0016` | Act I systems: followers, hidden items and Nuzlocke areas, badge case, Celebi protection |
| `0018` | Engine hooks for the Act I gym puzzles in `src/unwritten_bw1_gyms.c` |
| `0019` | Giant Chasm Ghetsis Mid-Battle Fracture, Vault #2, Act III story actions and Act I ideology work sync in `src/unwritten_fracture.c`; Hilbert's escape and the shared party, boxes, Bag and money in `src/unwritten_reunion.c` |
| `0020` | Dragon branching (Act I Truth/Ideals and Act II Black 2/White 2 route) in `src/unwritten_dragon_branch.c` |
| `0021` | Unwritten title scenes for the four Unova routes, Gold, Platinum and the combined ending |
| `0022` | Act III HM lockdown and progressive Johto Badge HM restoration |
| `0023` | Dynamic Black 2 / White 2 version-exclusive world, gimmick, and ending features |
| `0024` | Battle Factory rental levels |
| `0025` | Veilstone slot machine bonus rounds and prize eligibility |
| `0026` | Style Case Bag, field rewards, player graphics and challenge battles |


### Local title assets

Rebuild the Unwritten pack after changing title scenes. Gold and Platinum import their original model and animation from local US cartridges. Set `BW2_ROM_DIR` to your NDS library directory to find the original White, HeartGold and Platinum titles together. You can also set `HEARTGOLD_ROM` and `PLATINUM_ROM` individually. The standalone ending and HOME Menu banner use Celebi from the decrypted Pokémon Y Legacy image in `~/ROMs` or `Y_LEGACY_ROM`.

CIA packaging also needs Rust and Cargo to play the [HOME Menu music](../../tools/port/banner3d/README.md) from Black. For an offline build, run `cargo fetch --locked --manifest-path tools/unwritten/banner-audio/Cargo.toml` while connected.

The first Y Legacy conversion uses Mono (`csc`, `mcs`, `mono`) and fetches a pinned SPICA checkout into the ignored build directory. For offline builds, set `SPICA_SOURCE` to a clean checkout at the revision in [celebi.py](../../tools/unwritten/celebi.py). The importer verifies the source members and caches the converted idle locally. Keep extracted assets out of source control.
