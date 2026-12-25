# Widescreen UI & HD Presentation

## Coordinate & Presentation Contract

- **Upper LCD (`400×240` physical):** Logical presentation canvas is `320×192`, uniformly scaled `1.25×` (with
  `smooth3d 2` rendering 3D and smooth GPU UI elements into `480×800` 2×2 SSAA before resolving cleanly to `400×240`).
  Canonical DS `256×192` columns sit centered at logical `x = 32..287` (`+32` logical px per side).
- **Lower LCD (`320×240` physical):** Original `256×192` UI scales uniformly `1.25×` with exact touch rectangle mapping.
- **Engine Swap Awareness:** Engine A and Engine B are not fixed to upper/lower; every layout contract checks which
  engine is currently on the upper screen.
- **Canonical Preservation:** Layouts transform presentation only. Game bitmaps, tilemaps, strings, authored line breaks,
  save files, and canonical DS `256×192` captures remain untouched. Text and icons translate as whole groups (never
  stretched). `COPY` repeats only explicitly verified decorative strips; `SHOW` continues verified tiled backgrounds.

## Active HD Rendering Stack

1. **HD 2D UI (`filter_2d 4`, default):** 4 px dirty-strip cached `2×` Hybrid Catmull-Rom Bicubic + xBRZ + stroke-safe
   directional long-edge FXAA (`port/0003`, `port/0009`) with exact `/100` round-corner blending, per-row dirty
   tracking, `overNonZeroMask` O(1) empty `OVER` strip skipping, `<0.6 ms` `Double2x` sharp tiling for actively changing
   screens (upgrading incrementally via `NitroPort_ComposeXbrzStep` after 15 static frames, paused during battle),
   widescreen-aware `DrawTextBg` mosaic (`port/0003`), `allowWide` unclipping for top-right `WmIcon`, `Scale2x` (Smooth)
   or `Double2x`+`GPU_NEAREST` (Crisp) for GPU-extracted 2D OAM sprites, and opaque white battle text over translucent
   dialogue boxes (`NitroPort_OverScaled`). Renders authentic BW2 ROM glyphs cleanly with zero overlay halos.
2. **HD 3D & Sprites (`filter_3d 4`, default):** `xbrz-smooth` Hybrid Bicubic + xBRZ + incremental `phase 2/3` FXAA,
   transparent-edge RGB dilation, and Morton tiling inside `xbrz_work` (2 ms/frame budget, skipped in battle),
   wait-free 4-slot `port_xbrz.c` distance caches, atomic `NitroPort_TexVramGen` invalidation, in-flight texture
   retirement (zero `settle()` stalls), crisp 1× `GPU_NEAREST` (`RGBA5551`) for dynamic `>=128×128` battle sprites,
   `GPU_RGBA8` for `<= 128×128` static/overworld sprites (`GPU_RGBA5551` for larger sheets, dilated before packing so
   `palette[0]` never bleeds), UV-tiling-aware `update_seam_clamp`, exact `-1/W` depth + DS 24-bit W fog lookup on
   fogged W-buffer scenes, and `1.5 MB` linear-heap headroom reserved for capture buffers.
3. **Smooth 480×800 GPU Overlays:**
   - **Route/City Entry Banners (`port/0005`, `port/0009`, `pokebw2/0005`):** Anti-aliased GPU ribbons and corner artwork with
     60 fps glide and per-BG weather-mask isolation (`port/0003`).
   - **Unified Speech Bubbles (`port/0005`, `port/0009`, `pokebw2/0005`):** Border-behind-white 480×800 rounded, spiky shout, and
     bumpy cloud bubbles using exact Euclidean inward-inset silhouettes (`1.45 LCD px` bubble / `0.88 LCD px` tail) so
     shallow-angle tails never draw border over white, with smooth monotonic 60 fps opening and flicker-free `ZL`
     fast-forward.
   - **Circular Iris & Column Wipes (`port/0009`, `pokebw2/0005–0006`):** 480×800 60 fps GPU circle/column masking with
     full-width `FillRange`, clean column-wipe end-to-black handling, and no vertical `band_ease` leakage on horizontal
     wipes.
   - **Wide `320×192` GPU Display Capture & Encounter Hold (`port/0007–0009`, `pokebw2/0002`, `pokebw2/0006`):** Wide capture surfaces (`CAP_TEX_H=512`, LCDC-guarded and invalidated on VRAM clear) for Display Mode
     2 cutscenes, dimmed Boss/Gym/HM 3D cut-ins, smooth 60 fps building/door zoom, and synchronous Mode
     0 wild encounter transitions (`0` pillar frames across 242 60 fps frames).
   - **Widescreen Opening FMV Cinema Crop (`port/0009`, `pokebw2/0004`, `pokebw2/0011`):** Uniform 1:1 crop of BW2's natively 16:10
     (`256×160`) letterboxed opening movie (`ARCID_CDEMO_OPENINGSW`) filling `400×240` edge-to-edge without stretching
     or windowboxing.
   - **Top-Right `WmIcon` & FPS Counter Badge (`pokebw2/0002`, `port/0003`, `port/0009`):** Connection strength indicator sits
     at the very top right on wide screens (`allowWide`), with the optional PICA200 FPS counter badge (`fps_counter`)
     positioned cleanly to its left.

## Widescreen Layout Coverage (109 Validated Tables)

All **109 production layout tables** pass `python3 tools/port/check_wide_layout.py <prepared-source>` across visible and
scrolling rows.

| Family | Upper Presentation Behavior | Verification Status |
| --- | --- | --- |
| **Overworld, Dialogue & Banners** | Native wide 3D projection, 30×4 shared wide framed messages (`288×32` presentation surface), border-behind-white GPU rounded/spiky/bumpy speech bubbles, 480×800 GPU route/city ribbons, centered seasonal overlay on extended black field, wide GPU encounter shatter capture. | Verified live in Azahar (Aspertia City, Route 19, Bianca dialogue, spiky shout opening, route banner entry/exit, wild encounter transition). |
| **Title, Intro & Start Menu** | Native wide 3D Kyurem + GPU Display Mode 2 capture, boot logos/copyright, Continue/New Game menu with 8-badge entries, `NEW!` badges, and WFC icon; full 512-row BG scroll range preserved. | Verified live in Azahar. |
| **Battle** | Wide 3D arena (2×2 SSAA, stepping down to hold 60 fps), edge-anchored HP/EXP boxes, shared wide battle messages with opaque white text and instant-clear synchronization, smooth 60 fps EXP gain, crisp seam-free Pokémon sprites & grass rings, round-robin `MultiCellSprite` slot allocation, lower 4:3 touch command menu. | Verified live in Azahar (catching demo, Route 19 wild battle, Castelia Sewers 4-Pokémon Double Battle at `59.8 fps`). |
| **Bag, Party, Summary & Options** | Full-width periodic backplates, anchored frame ends, centered sockets/icons/stats/Ability cards, intact angled corners, widescreen-synced Summary mosaic transitions, top-right `WmIcon`, 4-bank rotating Summary sprite slots, tiled lower Options/Party controls unchanged. | Verified live in Azahar (Bag, Party, Summary Info/Stats/Moves + Boundless Mode 0/1 BS/EV/IV, Options). |
| **PC Storage, Shops & Join Avenue** | Docked PC title/data + right moves card with verified background gutters; separate shop browse vs quantity contracts; Join Avenue overlay-aware plugin command dispatch (`pokebw2/0011`). | PC Deposit & Shop browse/amount verified live in Azahar; full PC box operations, BP/shard shops, and Join Avenue inner menus remain open live gates. |
| **Pokédex (List, Detail, Search, Habitat, Registration)** | Extended red-grid list, anchored Info/Area/Cry/Forms headers, wide Unova habitat map (`wideart/`, `port/0005`), full-width registration header/viewport frame/description bar with centered card & nickname glow. | Verified live in Azahar (List, Info, Area, Cry, Forms, Search, Habitat, Registration reveal/entry/slide/nickname). |
| **Trainer Card, Name Input, Hall of Fame & Unova Link** | Full-width tiled Trainer Card grid (front/badges/back), Name Input, Hall of Fame (including affine BG3 `NITRO_WIDE_SHOW` unlock), Mystery Gift, Key System, Microphone Test. | Verified live in Azahar. |
| **C-Gear, Comm, Wi-Fi, IR & Minigames** | Layout tables implemented and coordinate-validated across C-Gear, GTS, Trade, Spin Trade, Union Room, Poké Transfer, Xtransceiver, IR suite, Musical, PWT, Battle Subway, Pokéstar, Mail, Medals, Easy Chat, Move Tutor, Code Input, Battle Recorder, and Marine Tube. | C-Gear verified live in Azahar; rare late-game and live Wi-Fi/IR sub-screens remain table-validated only (live captures open). |

## Open Widescreen Work

- **Authored wide prerender artwork:** Prerendered 2D cutscenes/illustrations and encounter stills where original game
  assets lack extra side columns require authored margin art (`wideart/README.md`).
- **Rare/late-game live sweeps & White 2:** Live visual checks for late-game facilities (PWT, Battle Subway, Pokéstar,
  Musical, Evolution/Egg, wireless/IR rooms) and a dedicated White 2 visual sweep.
- **Physical New 3DS XL check:** Confirm visual crispness, stereo depth, and touch alignment on real hardware.

## Validation Commands

```sh
# Validate all 109 production layout tables on a prepared source tree
PYTHONPATH=.:tools/port python3 -c "from pathlib import Path; import prepare_project as pp; pp.prepare(Path('build/tmp-layout'))"
python3 tools/port/check_wide_layout.py build/tmp-layout
rm -rf build/tmp-layout
```
