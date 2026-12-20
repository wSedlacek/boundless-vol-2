# Widescreen UI routes

These input scripts require the private Route 19 save whose SHA-256 appears in `fixtures.json` and the supported
Black 2 USA ROM. They contain no game assets or save data. A different starting save is a different route.

Use a current clean resident-debug build and `PYTHONPATH=.:tools/port python3 tools/port/run_resident_replay.py --save <private-save> --script
<route.txt> --output <new-directory> --clock 2026-12-03-12-00 --screenshot`. Leave speed at 1×, and use remaster
mode rather than `--canonical`. The runner preserves the user's profile and closes its Azahar process on exit.
The scripts count actual game input calls. Final images must be inspected: a completed script can still end on
an intermediate screen if earlier input did not reach its intended UI.

Acceptance checks: upper frame corners reach the new edges; glyphs and icons keep their original size; controls
stay with their labels; decorative patterns continue rather than smearing a column; lower touch geometry stays
4:3 at uniform 1.25×. Test the original/canonical view separately. The catching-demo route is an automatic battle,
not acceptance of interactive fight/target selection, double/triple battles or level-up windows.

`route-banner.txt` captures the Route 19 sign after Continue; `route-banner-exit.txt` waits for it to leave.
`aspertia-checkpoint.txt` walks through the gate and saves a private checkpoint using the normal save UI.
Some later routes declare a per-route `save_sha256`; use that exact private checkpoint, not the top-level
Route 19 source save. The save payloads are intentionally excluded from the repository. A route finishing
beside a clerk is not a shop acceptance result: inspect its final image before marking the gate passed.


Progressed scene fixtures can be made with `tools/port/make_replay_scene.py`. It reads zone IDs and matching gimmick
IDs from the pinned upstream commit, updates saved location and the corresponding freshly initialized map
work, preserves progression/party/items and gimmick flags, and verifies both cartridge CRC copies. It writes
only new `.sav` files beneath `build/` plus a hash/recipe report. Location alone is insufficient: Continue
restores the previous map's gimmick state, which can leave dynamic shopkeepers uninitialized.

Example with the privately downloaded, commit-pinned external collection save (provenance remains under
`build/external-save-fixtures/rocs-black2/`):

```sh
PYTHONPATH=.:tools/port python3 tools/port/make_replay_scene.py \
  --save build/external-save-fixtures/rocs-black2/source.sav \
  --zone ZONE_JOIN_AVENUE --tile-x 20.5 --tile-z 49.5 \
  --output build/replay-scenes/join-florist.sav
```

These are **synthetic flat-ground UI setups**, not evidence of story or travel correctness. Maps requiring
specific height, rail state or other progression may need a genuine in-game checkpoint instead. Inspect each
runtime state before accepting a gate. The `join-florist-browse` route is under investigation; reaching its
storefront or its outer Buy menu is not acceptance of the inner merchandise/confirmation screens.
