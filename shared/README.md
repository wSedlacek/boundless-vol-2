# Shared Cross-Platform C Sources (`shared/`)

Pure, freestanding C modules compiled into **both** the NDS ARM9 payload (`nds/Makefile`) and the native New 3DS `compat/boundless-b2/` build (`compat/boundless-b2/manifest.json`):

- `battle_ai_policy.c` / `battle_ai_policy.h` — Deterministic Boundless Enemy AI policy contracts (status immunities, side effects, conditional move power, ability/item blocks).
- `battle_ai_strategy.h` — Setup move masks, stage scaling, and defensive delta helpers.
- `species_ids.h` — ROM species ranges for Generation 6–9 and the size of the National number table. Terms: [glossary](../docs/internals/00_glossary.md#species-numbers).
- `ow_interact.h` — Overworld encounter interaction rules.
- `jukebox_catalog.h` — In-Game Jukebox tracks and categories.

Unwritten compiles the same files through `compat/boundless-b2/`.

Keep NDS-only `.ai_vm` section attributes guarded with `#if defined(__arm__) && !defined(SDK_PORT_3DS)` so 3DS `devkitARM` builds place functions in standard `.text`.
