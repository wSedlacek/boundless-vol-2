# Updating Upstream Patches & Save Compatibility

> **Player Save Compatibility Notice:**
> - **Layer 1 Vol. I:** Existing Layer 1 Base saves remain forward-compatible across Base updates.
> - **Layer 2 Optional Vol. II (New Save Required):** Start a **new save file** when adopting Layer 2 Vol. II. Because Gen 5 saves store each caught Pokémon's raw ability ID (rather than slot index), continuing a mid-playthrough vanilla or Layer 1 Base save on Vol. II leaves existing Pokémon with pre-Vol. II abilities and mismatched retyped movesets.

This repository tracks every upstream NDS patch in `patches/nds/upstream/` and pins versions, commits, and SHA-256 hashes in [`patches/nds/manifest.json`](../../patches/nds/manifest.json).

Run `make check-patches` at any time to verify all local patch hashes and see whether any GitHub submodule or upstream release has new commits.

---

## 1. Updating Boundless Black 2 Extra Collection (Git Submodule)

Upstream: `https://github.com/mymicrowaveisdry-web/boundless-black2-patch-collection`

1. Pull the latest submodule commit:
   ```bash
   make update-upstream
   ```
2. Check the printed list of available `BoundlessCollection-v*-all-in-one.xdelta` files. If the revision bumped (e.g. `r29.1` → `r30`):
   - Update `COL_XDELTA_PATH` in `tools/nds/build_patch.py`.
   - If Collection's `AL[6]` size, `ArenaLo`, or wild-battle hook moved, `tools/nds/build_patch.py` will fail fast with an assertion printing the new values:
     - Update the Collection memory-map constants and `AL[6]` hook addresses in `tools/nds/patch_features.py` (and `B2_COL_*` in `nds/include/bw2_addrs.h` if `s_view_core` / `s_overlay` shifted).
     - If `COL_AL6_ADDR + COL_AL6_SIZE + COL_AL6_BSS_SIZE` grew past `PAYLOAD_ADDR` (`0x02236780`), shift `PAYLOAD_ADDR` (in `nds/payload/linker.ld` and `tools/nds/patch_features.py`), `OW_NEW_AL6_BASE`, `OW_NEW_AL7_BASE`, `OW_NEW_BSS_BASE`, and `DEF_MOVES_BASE` upward accordingly (keeping `ArenaLo + 0x6000 + NDS_HEAP1_NEW_SIZE <= 0x023DE000`).
3. Rebuild & verify:
   ```bash
   make dev
   make test-nds
   ```
4. Refresh `patches/nds/manifest.json` and commit:
   ```bash
   PYTHONPATH=. .venv/bin/python3 tools/nds/update_patches.py --update-manifest
   git add patches/nds/upstream/bb2-patch-collection patches/nds/manifest.json tools/nds/patch_features.py tools/nds/build_patch.py nds/payload/linker.ld nds/include/bw2_addrs.h
   git commit -m "chore: update Boundless Collection to rXX"
   ```

---

## 2. Updating the Complete OST Patch (Git Submodule)

Upstream: `https://github.com/teezgo/Boundless-Black-2-OST-Patch-Trainers-Legendary`

1. Pull the latest submodule commit:
   ```bash
   make update-upstream
   ```
2. Rebuild & verify:
   ```bash
   make dev
   ```
3. What `tools/nds/build_patch.py` automatically checks for you:
   - SHA-256 of OST's `v11` ARM9, `OV 36`, `a/2/4/7`, and compacted `swan_sound_data.sdat`.
   - Zero-conflict byte merge onto Collection's `AL[4]` and `OV 36`.
   - `AL[4]` length & end address (`0x02222164` in `V25`; Overworld Encounters now live in `AL[7]` at `0x0223F780`, so OST `AL[4]` tail growth no longer collides with OW).
   - Whether the compacted SDAT pushed packed NTR past `TWL_NEW_BASE` (`0x1F800000`).
4. Update the version string in `patches/nds/manifest.json`, refresh hashes, and commit:
   ```bash
   PYTHONPATH=. .venv/bin/python3 tools/nds/update_patches.py --update-manifest
   git add patches/nds/upstream/bb2-ost-patch patches/nds/manifest.json tools/nds/build_patch.py
   git commit -m "chore: update OST Patch to VXX"
   ```

---

## 3. Updating Boundless Black 2 Base (`v1.1.0` → `v1.1.1+`)

Upstream: `https://github.com/magickappy/boundless-black-2` (`download/boundless-black-2-v*.xdelta`)

1. Run `make check-patches` to detect whether `magickappy/boundless-black-2` published a new `download/*.xdelta` (website/docs-only commits are ignored automatically).
2. Run `make update-upstream` to download the new `boundless-black-2-v1.1.X.xdelta` into `patches/nds/upstream/` (or drop it in manually), remove the old `.xdelta`, and update `BB2_PATCH` / `OUT_*_XDELTA` in `Makefile` plus `path` / `version` in `patches/nds/manifest.json`.
3. Regenerate `roms/boundless_black2.nds`:
   ```bash
   make base-roms
   ```
4. Wait for matching **Boundless Collection**, **Definitive Edition**, and **OST Patch** updates for the new BB2 version, then run `make update-upstream`.
5. Verify the Overworld Encounters `AL[4]` + ITCM relocations (`OW_AL4_V9_TO_V10`, including `0x01FFFC34 → 0x01FFFE5C`, and `OW_AL4_HOOK_ADDR = 0x0220E48A`) plus the `AL[4]` hooks declared in `tools/nds/patch_features.py`:
   - If a new BB2 release shifts `AL[4]` or ITCM `AL[5]`, locate the updated addresses in decompressed `AL[4]` / `AL[5]`.
6. Run `make dev` and `make release` — `tools/nds/build_patch.py` verifies every single original `BL` target, function prologue, opcode pointer, and NARC size before writing a single byte, so any shifted symbol in `ARM9`, `AL[4]`, `AL[6]`, or any overlay will be reported immediately.

---

## 4. Updating Overworld Encounters (`.bps`)

1. Replace `patches/nds/upstream/BoundlessBlack2-v1.0.9-OverworldEncounters.bps` with the newer `.bps`.
2. Apply the `.bps` to its target BB2 ROM using `flips` (or a Python BPS applier), extract the raw `AL[6]` and `AL[7]` segments from its decompressed ARM9 autoload table into `patches/nds/ow_encounters_al6.bin` and `patches/nds/ow_encounters_al7.bin`, and update `OW_OLD_*` / `OW_AL*_SIZE` / `Hook_OW_*` offsets in `tools/nds/build_patch.py`.
3. Run `make dev`, `make test-nds`, refresh `patches/nds/manifest.json`, and commit.

---

## 5. Updating Definitive Edition — Updated Moves Only (Git Submodule)

Upstream: `https://github.com/rep0mancer/boundless-black-2-graf-keks-definitive-edition`

1. Pull the latest submodule commit:
   ```bash
   make update-upstream
   ```
2. If a newer `assets/definitive-v1.1.0.X.bps` appeared, update `DEF_BPS_PATH` and `DEF_EXPECTED_ROM_SHA256` (from Definitive Edition's `README.md`) in `tools/nds/build_patch.py`.
3. Rebuild & verify:
   ```bash
   make dev
   ```
   - `tools/nds/build_patch.py` extracts only the move/TM handlers (`OV 167` 19 remapped BLs, `AL[4]` 14 remapped ptrs, `AL[5]` 5 ptrs + 2 BLs, and the 6 blobs relocated into `AL[8]` with `DEF_MOVES_BSS_SIZE` trailing BSS) and move/TM NARCs, asserting zero byte conflicts and zero references into Definitive's non-move features (3D backdrops, stylist, EV/IV editor, overworld catching). If a new Definitive release moves or expands any move blob or adds new `OV 167` BLs, update `DEF_MOVE_BLOBS`, `DEF_MOVES_TOTAL_SIZE` / `DEF_MOVES_BSS_SIZE`, and the expected relocation counts in `tools/nds/build_patch.py`.
4. Refresh `patches/nds/manifest.json` (`--update-manifest`) and commit.
