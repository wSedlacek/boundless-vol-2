---
name: upstream-sync
description: >-
  Check for and pull upstream updates across BOTH tracks of the pokemon-unwritten
  monorepo: (1) Native 3DS port repositories pinned in upstream.lock (ezequiel,
  pokebw2, platinum), re-importing upstream files and rebasing patches/port/ and
  patches/pokebw2/; and (2) NDS ROM-hack patch upstreams tracked in
  patches/nds/manifest.json and .gitmodules (Boundless Black 2 base, Collection,
  OST Patch, Definitive Edition moves, Overworld Encounters), updating memory
  maps/parsers, syncing NDS changes to 3DS, and verifying both builds. Use
  whenever asked to check for, review, or pull upstream updates (3DS, NDS, or
  both).
---

# Syncing Upstream Updates (3DS Port + NDS ROM-Hack)

This monorepo tracks two independent sets of upstreams. **Always check both tracks** when asked to check for upstream updates unless the user explicitly scopes to 3DS-only or NDS-only:

| Track | Lock / Manifest | Sources |
| :--- | :--- | :--- |
| **3DS Native Port** | `upstream.lock` (clones in ignored `build/upstream/`, shared across worktrees via `tools/workspace.py`) | `ezequiel` (`Black-And-White-2-3DS`), `pokebw2` (decomp), `platinum` (`pokeplatinum-3ds` resident PICA200 pipeline) |
| **NDS ROM-Hack** | `patches/nds/manifest.json` + `.gitmodules` (`patches/nds/upstream/`) | `boundless_black2` (GitHub `.xdelta`), `bb2_patch_collection` (submodule), `bb2_ost_patch` (submodule), `bb2_definitive_edition` (submodule), `overworld_encounters` (manual `.bps`) |

---

## 1. Check Both Tracks for Updates

Run the unified checker script (fast ~2s `git ls-remote` check; add `--fetch` to pull commit logs for already-cloned 3DS repos and NDS submodules):

```sh
python3 .agents/skills/upstream-sync/scripts/check_upstreams.py --fetch
# Optional flags: --scope 3ds | --scope nds | --offline
```

To inspect overlapping local patches before pulling `ezequiel`:
```sh
git -C build/upstream/ezequiel diff --stat HEAD..origin/main -- port/
```

---

## 2. Pull NDS ROM-Hack Updates (`patches/nds/manifest.json`)

### 2.1 Pull submodules & GitHub-hosted `.xdelta`

```sh
make update-upstream   # runs PYTHONPATH=. python3 tools/nds/update_patches.py --pull
```

This updates all three NDS submodules (`bb2-patch-collection`, `bb2-ost-patch`, `bb2-definitive-edition`) and downloads a newer `boundless-black-2-v*.xdelta` if `magickappy/boundless-black-2`'s `download/` blob changed (ignoring docs/site-only commits).

### 2.2 Per-Upstream Integration Playbooks

#### A. Boundless Black 2 Extra Collection (`bb2-patch-collection` submodule)
1. Check `patches/nds/upstream/bb2-patch-collection/CHANGELOG.md` and `patches/v*/PACKAGES-r*.md` for new features or memory layout changes.
2. If the filename bumped (e.g. `r29.1` -> `r30`):
   - Update `COL_XDELTA_PATH` in `tools/nds/patch_features.py` (and `path` / `version` in `patches/nds/manifest.json`).
3. If Collection's `AL[6]` size, `ArenaLo`, Heap 1 size, or hooks shifted, `tools/nds/build_patch.py` fails fast with an assertion printing the new values:
   - Update `COL_AL6_*`, `COL_ARENALO_ORIG`, `COL_VIEW_CORE_PTR`, `COL_WILD_BATTLE_HOOK`, `NUZ_*`, and `NDS_HEAP1_COL_SIZE` in `tools/nds/patch_features.py` (and `B2_COL_*` in `nds/include/bw2_addrs.h` if `s_view_core` / `s_overlay` moved).
   - If `COL_AL6_ADDR + COL_AL6_SIZE + COL_AL6_BSS_SIZE` grew past `PAYLOAD_ADDR`, shift `PAYLOAD_ADDR` (and `.bss` / `.text` assertions) in `nds/payload/linker.ld`, `nds/overlays/unwritten_abilities.ld`, and `tools/nds/patch_features.py`, plus `OW_NEW_AL6_BASE`, `OW_NEW_AL7_BASE`, `OW_NEW_BSS_BASE`, and `DEF_MOVES_BASE`, keeping `ArenaLo + 0x6000 + NDS_HEAP1_NEW_SIZE <= 0x023DE000`.
   - Check for new features that overlap or interact with Vol. I hooks in `tools/nds/patch_features.py` and `tools/nds/verify_rom.py`.

#### B. Complete OST Patch (`bb2-ost-patch` submodule)
1. Inspect `index.html` diffs for changes to the embedded JSON payload (`const C=...`), compression (`deflate` / `sharedAudio()`), or post-patch steps (e.g. added trainer/legendary SSEQs or removed STRMs).
2. Update `load_ost_patch_data()` and `build_ost_sdat()` (and any `AL[4]` / `OV 36` / PWT NARC merge logic) in `tools/nds/build_patch.py` if the `index.html` format changed.
3. Verify `make nds` confirms zero-conflict merges onto Collection's `AL[4]` and `OV 36`, exact SDAT SHA-256, and packed NTR staying below `TWL_NEW_BASE` (`0x1F800000`).
4. Update `version` in `patches/nds/manifest.json`.

#### C. Definitive Edition — Moves Only (`bb2-definitive-edition` submodule)
1. If a newer `assets/definitive-v*.bps` appeared, update `DEF_BPS_PATH` and `DEF_EXPECTED_ROM_SHA256` in `tools/nds/patch_features.py` (and `path` / `version` / `expected_output_sha256` in `patches/nds/manifest.json`).
2. `tools/nds/build_patch.py` extracts only move/TM handlers (`OV 167`, `AL[4]`, `AL[5]`, and the 6 blobs in `AL[8]`) and move/TM NARCs, asserting zero byte conflicts and zero references into non-move Definitive features. Update `DEF_MOVE_BLOBS`, `DEF_MOVES_TOTAL_SIZE` / `DEF_MOVES_BSS_SIZE`, and relocation counts in `tools/nds/patch_features.py` / `tools/nds/build_patch.py` if move blobs grew or shifted.

#### D. Boundless Black 2 Base (`boundless_black2` file)
1. Remove the old `patches/nds/upstream/boundless-black-2-v*.xdelta`, update `BB2_PATCH` / `OUT_*_XDELTA` in `Makefile`, constants in `tools/workspace.py`, and `path` / `version` / `expected_output_sha256` in `patches/nds/manifest.json`.
2. Regenerate the base ROM:
   ```sh
   make base-roms
   ```
3. Wait for matching Collection, Definitive, and OST releases for the new BB2 version, then verify `OW_AL4_V9_TO_V10` / `AL[4]` / `AL[5]` relocations in `tools/nds/patch_features.py` and `compat/boundless-b2/` compatibility on the 3DS port.

#### E. Overworld Encounters (`.bps`, manual community file)
1. Replace `patches/nds/upstream/BoundlessBlack2-v*-OverworldEncounters.bps`, apply it to its target BB2 ROM, extract raw `AL[6]` and `AL[7]` segments into `patches/nds/ow_encounters_al6.bin` and `patches/nds/ow_encounters_al7.bin`, and update `OW_OLD_*` / `OW_AL*_SIZE` / hook offsets in `tools/nds/patch_features.py` and `tools/nds/build_patch.py`.

### 2.3 Refresh Manifest & Propagate NDS Changes to 3DS

```sh
PYTHONPATH=. python3 tools/nds/update_patches.py --update-manifest
make check-patches
make nds             # builds & verifies Vol. I + Unwritten base ROM + emits build/handoff.json
make ci-nds          # C syntax checks + NDS unit tests
make test-nds        # headless melonDS verification (see headless-nds-testing skill)
make 3ds-cia  # syncs refreshed NDS ROM into 3DS CIA/RomFS (or make 3ds)
```

---

## 3. Pull 3DS Port Updates (`upstream.lock`)

Ensure upstream clones exist under `build/upstream/`:
```sh
make bootstrap   # runs tools/port/bootstrap.py
```

### 3.1 Pull `ezequiel` Cleanly

1. Checkout the target commit in `build/upstream/ezequiel` and update `sources.ezequiel.commit` in `upstream.lock`.
2. **Gotcha:** `tools/port/import_ezequiel.py --apply` refuses to overwrite modified files. Delete all files listed in the 5 `ezequiel` manifests plus the manifests themselves (do **not** touch `3ds_port/game/resident/`, which comes from `platinum`):
   ```python
   import json, pathlib
   manifests = [
       "3ds_port/nitro/UPSTREAM.json",
       "3ds_port/UPSTREAM_pipeline.json",
       "3ds_port/UPSTREAM_pak.json",
       "3ds_port/UPSTREAM_builder.json",
       "3ds_port/UPSTREAM_support.json",
   ]
   for m in manifests:
       mp = pathlib.Path(m)
       if mp.exists():
           for entry in json.loads(mp.read_text()).get("files", []):
               pathlib.Path(entry["destination"]).unlink(missing_ok=True)
           mp.unlink()
   ```
3. Re-import and verify:
   ```sh
   PYTHONPATH=.:tools/port python3 tools/port/import_ezequiel.py --source build/upstream/ezequiel --component all --apply
   make import-check
   ```
4. Compare `tools/upstream/banner3d/` vs `tools/port/banner3d/` (`diff -rq tools/upstream/banner3d/ tools/port/banner3d/`). Sync relevant code fixes surgically without overwriting local customizations or `tools/port/banner3d/README.md`.

### 3.2 Pull `platinum` (Resident PICA200 Pipeline)

1. Update `sources.platinum.commit` in `upstream.lock`.
2. Delete files listed in `3ds_port/UPSTREAM_resident_backend.json` plus the manifest itself, then re-import and verify:
   ```sh
   PYTHONPATH=.:tools/port python3 tools/port/import_ezequiel.py --project platinum --source build/upstream/platinum --apply
   PYTHONPATH=.:tools/port python3 tools/port/import_ezequiel.py --project platinum --source build/upstream/platinum --check
   ```
3. Rebase `patches/port/0007..0009` against the updated `3ds_port/game/resident/` files.

### 3.3 Pull `pokebw2` (Game Decomp)

1. Update `sources.pokebw2.commit` in `upstream.lock` and run `make bootstrap`.
2. Rebase `patches/pokebw2/0001..0018` (and audit `compat/boundless-b2/patches/` against any shifted game source files) using a 3-way git rebase of the `tools/port/patch_stack.py` stack (see the `patch-authoring` skill).

### 3.4 Rebase `patches/port/0001..0010` via 3-Way Git Rebase

1. Create a temp git repo seeded with `git -C build/upstream/ezequiel archive <old_sha> port` plus `3ds_port/game/resident` -> `port/game/resident`.
2. Create branch `upstream_new` populated with `git -C build/upstream/ezequiel archive <new_sha> port` plus the (old or updated) `3ds_port/game/resident`.
3. On branch `patched`, apply `patches/port/0001..0010` (one commit per patch).
4. Run `git rebase upstream_new`, resolve conflicts carefully (preserving all local optimizations and features alongside new upstream additions), and give each rebased commit its `Patch: <path>` trailer, and write the patches with `tools/port/patch_stack.py export --tree <repo>`, which rewrites **only** the patches that changed.

### 3.5 Audit Cross-Component Signature & Struct Compatibility

Even when every patch applies cleanly, audit ABI/signature drift between `ezequiel`'s `port/nitro/` and our `platinum`-derived `3ds_port/game/resident/` or local patches:
- Check every modified/added declaration in `3ds_port/nitro/include/*.h` against all callers in `3ds_port/game/resident/`, `patches/port/0007..0010`, `compat/`, and `tests/`.
- Check every modified/added symbol for stub requirements in `port/tools/render2d_replay/stubs*.c` and host unit tests.
- Note that changes in `ezequiel`'s `port/game/app/main_3ds.c` are not built; if an upstream feature (e.g. `port_sound_dsp` or threading improvements) is wanted in our resident build, wire it into `patches/port/0007..0009` intentionally.

---

## 4. Unified Verification Gate

Run all gates matching what you updated (run **all** of them when pulling both tracks):

1. **Manifests & provenance:**
   ```sh
   make check-patches   # NDS manifest + submodule hashes (0 diffs)
   make import-check    # 3DS ezequiel provenance (0 diffs)
   make check-port-patches  # 3DS patch stacks apply and are canonical
   ```
2. **Host test suites (NDS + 3DS):**
   ```sh
   make test            # ci-nds + test-3ds-host (unit tests + C pak tests + CIA validation)
   ```
3. **NDS ROM build & verification (if NDS touched):**
   ```sh
   make nds             # Vol. I + Unwritten base + verify-unwritten-base + handoff.json
   ```
4. **3DS builds (if 3DS touched):** Build the debug target needed for the replay. Confirm the full ELF matrix passes in CI.
5. **Emulator & parity verification:**
   - NDS-only changes: run `headless-nds-testing` (`make test-nds`).
   - 3DS-only changes: run hidden overworld & battle replays via `headless-replays` and inspect `sheet.png`.
   - Combined or NDS-propagated changes: sync into 3DS (`make 3ds-cia`) and run `cross-platform-testing` (`make test-parity`).
6. **Package & commit:** Repackage the release CIA (`install-to-3ds` skill) if applicable, confirm `git status` contains no untracked ROMs/saves/build outputs, commit, and push.
