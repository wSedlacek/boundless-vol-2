---
name: upstream-sync
description: >-
  Check for and pull upstream updates from the pinned repositories in
  upstream.lock (ezequiel, pokebw2, platinum), re-import upstream files cleanly,
  rebase patches/port/*.patch and patches/pokebw2/*.patch, and verify resident
  and classic builds. Use when checking for upstream updates or updating the
  pinned base commits.
---

# Syncing Upstream Updates (`upstream.lock`)

`bw2-3ds` pins three upstream git repositories in `upstream.lock` (cloned into ignored `build/upstream/`, shared automatically across linked git worktrees via `tools/workspace_paths.py`):
- `ezequiel` (`EzequielLuppino/Black-And-White-2-3DS`) — imported into `3ds_port/` and `tools/upstream/` via `tools/port/import_ezequiel.py`, verified by 5 manifests (`3ds_port/nitro/UPSTREAM.json`, `3ds_port/UPSTREAM_{pipeline,pak,builder,support}.json`).
- `pokebw2` — game decomp source exported during `prepare_project.py`.
- `platinum` — resident PICA200 pipeline base (`3ds_port/game/resident/`).

## 1. Check for New Upstream Commits

```sh
python3 tools/port/bootstrap.py  # ensures clones exist under build/upstream/
for repo in ezequiel pokebw2 platinum; do
  echo "=== $repo ==="
  git -C build/upstream/$repo fetch --tags origin
  git -C build/upstream/$repo log --oneline HEAD..origin/main
done
```

## 2. Pull `ezequiel` Updates Cleanly

1. Checkout the target commit in `build/upstream/ezequiel` and update `ezequiel.commit` in `upstream.lock`.
2. **Important gotcha:** `tools/port/import_ezequiel.py --apply` refuses to overwrite existing files whose contents changed. Before applying, delete all files listed in the 5 `UPSTREAM*.json` manifests plus the 5 manifests themselves (do **not** touch `3ds_port/game/resident/`, which comes from `platinum`):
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
   python3 tools/port/import_ezequiel.py --source build/upstream/ezequiel --component all --apply
   make import-check
   ```
4. Check if `tools/upstream/banner3d/` changed vs local `tools/port/banner3d/` (`diff -rq tools/upstream/banner3d/ tools/port/banner3d/`). Sync relevant code updates (like `scene.py`) surgically without overwriting `bw2-3ds`-specific documentation in `tools/port/banner3d/README.md`.

## 3. Rebase `patches/port/*.patch` via 3-Way Git Rebase

1. Create a temp git repo seeded with `git -C build/upstream/ezequiel archive <old_sha> port` plus `3ds_port/game/resident` → `port/game/resident`.
2. Create branch `upstream_new` populated with `git -C build/upstream/ezequiel archive <new_sha> port` plus `3ds_port/game/resident`.
3. On branch `patched`, apply `patches/port/0001..0009` (one commit per patch).
4. Run `git rebase upstream_new`, resolve conflicts carefully (preserving all local optimizations and features alongside new upstream additions), and export updated `git diff` **only** for the patches that actually changed — avoid unnecessary re-diffing of untouched patches like `0009`.

## 4. Audit Cross-Component Signature & Struct Compatibility

Even when a patch applies with zero merge conflicts, check for ABI/signature drift between `ezequiel`'s `port/nitro/` and our `platinum`-derived `3ds_port/game/resident/` or local optimizations:
- Check every modified/added function signature in `3ds_port/nitro/include/*.h` against all callers in `3ds_port/game/resident/`, `patches/port/0007..0009`, `compat/`, and `tests/` (for example, `NitroPort_Gx3dProfileBatches` array size `t[7]`, or `NitroGx3dVertex.clip_w` vs `clip[4]`).
- Check every modified/added symbol for stub requirements in `port/tools/render2d_replay/` and `tests/`.

## 5. Full Verification Gate

1. `make import-check` (must report 0 diffs).
2. `make test` (all unit tests + C `pak` tests + CIA validation).
3. Build **all three** 3DS targets so both resident (`0007..0009`) and classic app (`0006`) are compile-verified:
   ```sh
   python3 tools/port/build_sdk.py --game black2 --stage resident --compat boundless-b2 --debug
   python3 tools/port/build_sdk.py --game black2 --stage resident --compat boundless-b2
   python3 tools/port/build_sdk.py --game black2 --stage app
   ```
4. Run hidden overworld & battle replays via the `headless-replays` skill and inspect `sheet.png`.
5. Repackage the release CIA (see `install-to-3ds` skill) if applicable, commit, and push.
