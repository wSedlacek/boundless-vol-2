# Resident PICA200 Display Pipeline

Black 2 and White 2 run on Platinum3DS's resident GPU-composed display pipeline (`3ds_port/game/resident/`, patched via
`patches/port/` and `patches/pokebw2/`) as the default 3DS build (`make game` / `make resident`, or `make boundless` for Boundless Black 2). The older classic
composition path remains buildable via `make classic` (`--stage app`) for comparison only.

## Architecture

- **Game & Audio (Core 0, 0% OS holds):** Runs `VBlankMain` (`-3`), `SoundMain` (`-2`), `Watch` (`-1`), and
  `GameThread` (`0`), emitting 3D geometry commands into the lock-free GX FIFO and signaling `NitroPort_VBlankWorkDone`
  (`pokebw2/0002`) once V-blank register/VRAM updates complete so 2D drawers snapshot consistent frames. Core 1 stays
  untouched on New 3DS for the OS and Rosalina.
- **2D worker drawers (`ENGINE_A` on Core 2 at `0`, `ENGINE_B` on Core 0 at `+1`):** Rasterize DS-exact
  2D `under`/`over` layers (including widescreen-aware BG mosaic, OBJ mosaic, windows, `allowWide` wide-placed OAMs, and
  GPU-extracted OAM sprites) using bijective `HashWords()` + active-group `MapChangesSinceDrawA` dirty tracking and
  publish into ring slots via 4 px dirty-strip `publish_xbrz` (`filter_2d 4`, with `overNonZeroMask` O(1) empty-strip
  skip, sibling-set reuse, fused 1-pass `RGBA8` tiling, contiguous-run cache flushes, and 15-frame static settle gate)
  or fast `Double2x` sharp tiling.
- **3D Geometry (`GeoMain`, Core 3, `-1`):** Performs matrix transforms, vertex lighting, and inline `stageb_pipe()`
  clipping, viewport projection, early face culling, exact `-1/W` W-buffer depth evaluation, and in-between 60 fps scene
  interpolation (`fps60 1`) on Core 3 (bypassed on native 60 Hz overlays `ov168`, `ov162`, `ov207`, `ov186`,
  `ov302`/`ov298`, and Display Mode 2 capture), where the 3-slot scene queue absorbs Core 3's occasional `~5 ms` OS holds
  invisibly.
- **GPU compositor & presenter (`port_compose_pica.c` + `port_gx3d_pica.c`, Core 2, `-1`):**
  - Sole owner of `citro3d`/PICA200 on app-owned Core 2 (immune to Core 3 OS holds). Pairs every 3D scene with its
    matching 2D stamp (`pick_set` / `paired_2d_ready`) and presents via `VBlankMain` at adaptive lag (`0..4` V-blanks).
  - Draws 3D directly into PICA200 render targets (`480×800` when `smooth3d 2` is active in overworld, capped to
    `DRAWN_PLAIN` `240×400` on native 60 Hz overlays — battle, title, summary, trainer card, Pokédex — for locked 60 fps,
    or per-eye when stereoscopic 3D is active), using unified `[DEPTH_NEAR, 0.999]` `-1/W` depth, cached fragment/TEV
    state, and single-flight upper/lower coalescing.
  - Composites 2D layers, GPU OAM sprites, 480×800 GPU route ribbons, rounded/spiky/bumpy speech bubbles, master
    brightness, column/iris wipes, and the top-right FPS badge (`fps_counter`) in hardware.
  - Manages a bounded 3D texture cache (`TEX_CACHE_BYTES`, keeping `1.5 MB` `LINEAR_HEAP_RESERVE` free) with atomic
    `NitroPort_TexVramGen` invalidation, `NitroPort_TexLoadBegin/End` saved-`VRAMCNT` guards (`pokebw2/0001`, `port/0004`) preventing
    1-frame texture flashes during VRAM uploads, in-flight texture retirement (zero `settle()` GPU pipeline stalls), crisp
    1× `GPU_NEAREST` (`RGBA5551`) with 1-pass opaque decode for dynamic `>=128×128` battle sprites, and incremental
    `xbrz_work` (skipped during battle, Summary, Title, Trainer Card, Pokédex, and field transitions) for static/overworld
    sprites and world textures.
  - Handles HOME Menu suspend/restore cleanly via split LIFO `OnAptResume`/`OnAptSuspend` hooks and
    `NitroPort_ComposeResume()` (resetting both `GX_Queue` rings and compositor state after `citro3d` dirties its cache).
- **GPU-backed Display Capture (`port/0007–0009`, `pokebw2/0006`):**
  - Executes eligible `DISPCAPCNT` captures (guarded by `(VRAMCNT & 0x87) == 0x80` LCDC ownership and
    `NitroPort_OnVramClear` invalidation) directly on PICA200 into per-bank `256×512` (`capW = 256` or `320`) RGBA8
    surfaces (`sGpuCapBanks[0..3]`), tracked by `NitroCaptureContract` and `FgVramOwner`.
  - Display Mode 2 and A+B feedback (Title screen, 3D motion-blur demos, Dual-3D cutscenes) stay 100% GPU-resident with
    zero CPU readback.
  - One-shot Mode 0 captures (wild encounter 3D shatter transitions, door transitions, screen textures) drain any prior
    flight, run `GX_DisplayTransfer` into `sGpuCapReadback`, and complete CPU VRAM Bank unpack synchronously (~0.2 ms)
    before unblocking the game thread.

## Reference Verification Workflow (melonDS)

To compare the resident pipeline frame-by-frame against a clean melonDS reference:

1. **Build the debug replay binary and reference emulator:**
   ```sh
   PYTHONPATH=.:tools/port python3 tools/port/build_sdk.py --game black2 --stage resident --debug
   PYTHONPATH=.:tools/port python3 tools/port/build_melonref.py
   ```
2. **Capture a canonical DS replay** (uses isolated `replay/` directory beneath the game's SD folder, controlled clock,
   nearest filtering, `wide off`, `smooth3d off`, `fps60 off`, `lag 0`):
   ```sh
   PYTHONPATH=.:tools/port python3 tools/port/run_resident_replay.py \
     --save <isolated.sav> \
     --script <tests/replays/script.txt> \
     --output build/<new-run> \
     --clock 2026-12-03-12-00 \
     --canonical \
     --capture-from <frame> --capture-count <1..300>
   ```
3. **Compare against `melonref`:**
   - Fixed-offset comparison: `python3 tools/port/melonref/compare.py <port.raw> <ref.raw> --offset N --screens lower --check --diagnose`
   - Observed input-clock epoch comparison: `python3 tools/port/melonref/compare_epochs.py <port.raw> <ref.raw> --trace <port.raw.trace.tsv> --reference-log <ref.log> --screen lower --count N`

### Current Reference Parity & Open Pipeline Work

- **Startup fade & menu-close gates:** Observed-clock startup (120 frames) and menu-close (279/280 frames) gates pass
  with zero skipped distinct images; fixed-offset menu-close (`--offset 161`) retains a 2/280-frame loading-cadence
  residual covered by `tests/port/test_melonref_compare.py`.
- **Open Hardware Work:**
  - Complete physical New 3DS XL p50/p95/p99 mono & stereo timing and HOME Menu suspend/resume checks across target routes.
