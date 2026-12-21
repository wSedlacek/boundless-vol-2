# Feature and Acceptance Status

Authoritative snapshot of the project's current state against [ARCHITECTURE.md](ARCHITECTURE.md) and
[ENGINE_FEATURES.md](ENGINE_FEATURES.md).

## Build & Verification Snapshot

- **Upstream pins (`upstream.lock`):**
  - `pokebw2`: `0d9be105b563c48dbff260a1e8d2e127f91ae35b`
  - `ezequiel` (hardware/nitro/pak/builder): `1e285ca10a81d74bcd520bf4caa7ab6b0eb7c3c7` (`v0.7.0`; cheats & lower replacement menu excluded)
  - `platinum` (resident PICA200 pipeline): `ff08704cd8846757711245c0378b173c72373b41`
- **Ordered patch stack (`tools/port/prepare_project.py`):** **25 feature patches** (`15` in `patches/pokebw2/`,
  `10` in `patches/port/`), plus **9 isolated zero-overlap feature patches**, **54 C source/header files** in
  `compat/boundless-b2/src/` (53 `bb2_*.{c,h}` modules + `ow_temperament.h`), and **3 shared AI policy sources** in
  `shared/` (`battle_ai_policy.{c,h}`, `battle_ai_strategy.h`) compiled into both NDS and 3DS builds for Pokémon
  Boundless Black 2 v1.1.0 Vol. I + Vol. II & Collection r30.1.
- **Automated checks passing:**
  - `make import-check`: **1,652/1,652** unchanged upstream files verified byte-for-byte.
  - `make test-3ds-host`: **298** host unit/contract tests passing (`tests/port/` + `tools/port/test_pack.py` + `tools/port/build_cia.py --validate-only`).
  - `python3 tools/port/check_wide_layout.py build/workspaces/black2-boundless-b2/resident`: **108/108** production widescreen layout tables verified.
  - Headless melonDS (`build/melonref/melonref`) cartridge save parity verified (`layout: cartridge`, `bad_blocks: []`,
    boots 3DS-written Black 2 save natively into Route 19).
  - Clean resident release builds pass for **Black 2** (`build/project/black2/resident/black2-resident.3dsx`),
    **White 2** (`build/project/white2/resident/white2-resident.3dsx`), and **Boundless Black 2**
    (`build/project/black2-boundless-b2/resident/black2-resident.3dsx`) with zero unresolved required symbols.
  - Standalone animated 3D-banner CIAs build and install cleanly in Azahar:
    - Black 2: `build/cia/pokebw2.cia` (`TitleId=000400000B2D5100`, Black Kyurem 3D banner, `sdmc:/3ds/pokebw-3ds/black2-dev`)
    - White 2: `build/cia-white2/pokew2.cia` (`TitleId=000400000B2D5200`, White Kyurem 3D banner, `sdmc:/3ds/pokebw-3ds/white2-dev`)
    - Boundless Black 2: `build/cia-variants/boundless-b2/boundless-b2.cia`
      (`TitleId=000400000B2D6100`, `CTR-H-BB2C`, Black Kyurem 3D banner, `sdmc:/3ds/pokebw-3ds/boundless-b2`, 1 MiB save)

## Active Default Configuration (`settings.bin` + `save.sav`)

3DS-only settings are persisted natively in a CRC32-verified binary TLV file (`settings.bin`, written only when changed; legacy `options.txt` files are migrated once and removed). Save-portable options (including Boundless `COLOR THEME` in `Config::padding2` bits `6..9`) live in `save.sav`.

| Option | Default | Behavior |
| --- | --- | --- |
| 60 FPS presentation | Always on (New 3DS) | Interpolated 60 fps field/presentation on New 3DS with automatic step-down under load (off on Old 3DS; debug `remaster.txt` override for canonical replays). |
| `smooth3d` | `2` | 2×2 supersampled (`480×800`) PICA200 upper screen resolved cleanly to `400×240`. |
| `filter_2d` | `4` | Dirty-strip cached `2×` Hybrid Catmull-Rom Bicubic + xBRZ + stroke-safe directional FXAA + Smooth/Crisp OAM (`0`=sharp, `1`=nearest, `2`=Scale2x, `4`=HD hybrid; fuzzy `3` guarded off). |
| `filter_3d` | `4` | `xbrz-smooth` Hybrid Bicubic + xBRZ + incremental FXAA/dilation/tiling + `GPU_LINEAR`, `RGBA8` for `<= 128×128` sprites, UV-tiling-aware seam clamp, `1.5 MB` linear-heap reserve (`0..4`; fuzzy `1` guarded off). |
| `sprite_style` | `0` (`Smooth`) | In-game Options toggle: `0` = **Smooth** (HD sprites), `1` = **Crisp** (sharp pixel-art 3D & OAM sprites while keeping smooth 3D SSAA, 480×800 bubbles/banners, and smooth non-fuzzy UI). Switches live and saves to `settings.bin`. |
| `fps_counter` | `0` | Optional PICA200 top-right FPS badge positioned cleanly left of `WmIcon` (toggleable live in Options). |
| `ui_theme` | ROM version | Runtime **Black 2** / **White 2** UI color theme toggle in Options; synced directly to `save.sav` (`Config[0]` bit `11`) in Boundless and persisted to `settings.bin` on vanilla B2/W2. |
| `accent_theme` | `0` (gender) | Runtime **Color Theme** selector (`Blue`..`Black`) in Options; synced directly to `save.sav` (`Config::padding2` bits `6..9`) in Boundless and persisted to `settings.bin` on vanilla B2/W2. |
| `livesync_autostart` | `0` | LiveSync toggle (`L:SYNC` top bar in Options / Title `Game Sync Settings`), persisted to `settings.bin`. |
| `pixel_field` | `0` | Optional 1:1 DS-pixel overworld mode (`400×240`). |
| `screen_800px` | `0` | Optional native 800×240 slider-down upper-screen mode (hardware-only scanout). |

## Subsystem & Visual Status (Verified in Azahar)

| Area | Current State | Remaining Open Items |
| --- | --- | --- |
| **Core engine & saves** | 4-byte aligned 64-bit save ABI (`pokebw2/0001–0002`); all 73 executable save-size getters match clean ROM; legacy save migration & backup/rollback deployment (`tools/port/deploy_resident.py`, `tools/port/save_image.py`); headless melonDS boots 3DS-written saves natively into Route 19 with zero bad blocks. DS Protect runs normal callbacks (`port_dsprot.c`). | Final physical New 3DS XL hardware check (after base + hack builds complete). |
| **Resident PICA200 pipeline & 4-core threading** | Active default (`make game`). 3-way parallel 4-core New 3DS layout (`port/0001–0009`, `pokebw2/0001–0002`): **Core 0** = `VBlankMain` (`-3`), `SoundMain` (`-2`), `Watch` (`-1`), `GameThread` (`0`), `DrawerMain(ENGINE_B)` (`+1`, zero `WaitForReading` stalls), idle I/O (`ResidentPakMain` with `PakKeep` RAM stream caching, 32 KB prefetch, and resident fill including `a/0/2/5` item icons); **Core 1** = untouched for 3DS OS / Rosalina; **Core 2** = VBlank-critical PICA200 `GpuMain` (`-1`, with single-flight upper/lower coalescing, 512-bucket chained 3D texture hash + per-scene `sBatchTex[]` cache, cached TEV/depth/stencil/alpha fragment state, and disabled opaque stencil when edge copying is off) + `DrawerMain(ENGINE_A)` (`0` draw / `+1` idle xBRZ, strictly below `GpuMain`, with fused 1-pass `RGBA8` strip tiling, sibling-set reuse, and contiguous-run cache flushes); **Core 3** = 3D Geometry (`GeoMain` at `-1` with L1I-trimmed `work_packets`/`execute`/`stage_triangle`, direct `mul_4x3`/`mul_3x3`, CLZ `clip_front`, constant-divisor `ensure_clip`, fast specular skip, stationary mid-scene fast-copy, and zero `record_polygon` / `make_mid_scene` overhead on native 60 Hz overlays `ov168`, `ov162`, `ov207`, `ov186`, `ov302`/`ov298`, and Display Mode 2 capture). All cross-core locks use blocking libctru `LightLock` (`NitroPortPlatform_Lock`/`Unlock`). O(1) `port_overlay.c` lookups, active-group `MapChangesSinceDrawA` + single-pass OBJ VRAM hashing, `NitroPort_TexLoadBegin/End` saved-`VRAMCNT` atomic guard (`pokebw2/0001`, `port/0004`), per-engine `sWidePre[2]` wide pre-pass caching, `overStripMask` band-split 2D over-3D publishing/compositing, PICA200 Early-Z on solid opaque batches, true `prev_stamp` `native60` `auto_fps60()` tracking (capped to `DRAWN_PLAIN` on native 60 Hz overlays), and Core 3 LUT Morton-tiled 60 FPS HD intro FMVs (`port_fmv.c`). Split LIFO `OnAptResume`/`OnAptSuspend` + `NitroPort_ComposeResume()` handle HOME Menu suspend/restore cleanly. `16 MB` bounded pack cache. | Final physical New 3DS XL hardware check. |
| **GPU-backed display capture** | Wide `320×192` GPU capture surfaces (`CAP_TEX_H=512`, `port/0007–0009`, `pokebw2/0006`, LCDC-guarded and cleared via `NitroPort_OnVramClear`) handle Title Mode 2 feedback, Dual-3D cutscenes, synchronous Mode 0 wild encounter 3D transitions (`0` pillar frames across 242 60 fps frames), smooth 60 fps full-width `400×240` building/door enter zoom & crossfade, and wide Boss/Gym Leader/Trainer/HM 3D cut-in backdrops with zero blue pillar bars or 256 px clipping. | Final physical New 3DS XL hardware check. |
| **Overworld & Battle rendering** | Locked `59.8 fps` (`p50=16.71 ms / max=16.88–18.11 ms`, `0.0 ms` draw wait) across overworld, Summary, X/Y menus, and 4-Pokémon Double Battles (`DRAWN_PLAIN` `240×400` in battle, dynamic `>=128×128` battle sprites at crisp 1× `GPU_NEAREST` `RGBA5551` with 1-pass opaque decode and multi-frame cache cap 8, in-flight texture retirement with zero `settle()` stalls, atomic `NitroPort_TexVramGen` bypass, `NitroPort_TexLoadBegin/End` VRAM guard eliminating 1-frame overworld texture flashes, and 2-VBlank `MultiCellSprite` battle load with round-robin slot allocation & `GX_TEXFMT_NONE` fallback). Exact `-1/W` depth + DS 24-bit W `FOG_TABLE` conversion on fogged W-buffer scenes and DS-accurate 64-bit integer zero-dot face culling for degenerate quads (`port/0004`) eliminate floor-through-stairs, Castelia Sewers walkway holes, and shadow-through-floor bleed. Alpha-checked transparent battle text banner (`port/0009`), solid opaque white battle text over translucent boxes (`NitroPort_OverScaled`), exact `/100` xBRZ round-corner blending (`port/0003`), and zero grass-ring/sprite seams. | Final physical New 3DS XL hardware check. |
| **HD 2D UI, Menus, Speech Bubbles & Prerenders** | Authentic ROM glyphs via `filter_2d 4` (4 px dirty strips, `overNonZeroMask` O(1) skip, 15-frame static settle gate, `<0.6 ms` `Double2x` fast path), widescreen-synced BG mosaic (`DrawTextBg` mosaic for faithful Summary page transitions), `MOSAIC`-aware `BgDirtyLines` + behind-3D `recordSecond` + Summary (`ov207`) `1x` MCSS sprites & `plttOnly` throttle + 1-frame Engine B stagger, eased 60 Hz 10-frame open / 8-frame close X and Y Menus (`pokebw2/0005`), 4-bank rotating Summary sprite slots (`pokebw2/0008`), exact `11×9` `KeyCursor` clip (`port/0003`), top-right `WmIcon` (`allowWide`) beside the PICA200 FPS counter badge, smooth C-Gear concentric rings, 480×800 anti-aliased GPU route banners, border-behind-white 480×800 rounded/spiky/bumpy speech bubbles with seamless tails, 60 fps GPU circular/column wipes (`FillRange` + `draw_circle_mask` fixes), uniform 1:1 `400×240` Opening FMV cinema crop (`port/0009`, `pokebw2/0011`), always-on Quick Save (`pokebw2/0010`), and scrollable in-game **Options** screen (`SPRITES: SMOOTH / CRISP`, `FPS COUNTER`, `UI THEME`, `COLOR THEME`). | Final physical New 3DS XL hardware check. |
| **Widescreen UI coverage** | 108 production layout tables validated (`tools/port/check_wide_layout.py`); 26-screen live Azahar visual sweep (Black 2 + White 2) verified across Title, Opening FMV, Start Menu, Overworld/Banners, X-Menu/Y-Menu, Bag, Party, Summary (all tabs), PC Storage, Poké Mart Shop, Pokédex (Cover/List/Detail/Habitat/Diplomas), Trainer Card, Town Map, Options, Xtransceiver, Name Input, Gender Select, Hall of Fame, Battle (Single & Double), Battle Subway Map, Link Battle Intro, C-Gear, and Beacon Details. | Final physical New 3DS XL hardware check. |
| **Packaging & ROM-hack pipeline** | Standalone Black 2, White 2, data-only ROM hacks, and native compat-package code hacks build cleanly as animated 3D-banner CIAs with full SHA-256 provenance, auto-packed patched NitroFS, read-only `romfs:/save_dir.txt` + `romfs:/rom_sha1.txt` pinning (`port/0008`), and 512 MiB+ banner support (`tools/port/home_menu_art.py`). **Isolated native compatibility package `compat/boundless-b2/`** (`9` zero-overlap feature patches + `54` modular C sources/headers under `compat/boundless-b2/src/`, zero impact on stock Black 2/White 2) supports **Pokémon Boundless Black 2 v1.1.0 Vol. I + Vol. II & Collection r30.1** end-to-end (`TitleId=000400000B2D6100`, 1 MiB SHA-256 save with `ext_save`, 1,547 species / 40 boxes / extended bag & dex, relocated `AL[8]` TM96–TM199 + HM07, 60-slot Bag `CellActorUnit`, wild overworld encounters with transient `0xE000` actor save exclusion, same-frame synced following Pokémon, Gen 6–9 + Fairy battle mechanics, 11 deterministic ability modernizations, native Boundless battle backgrounds, Boundless AI overhaul with hazard survivability & variable-BP checks, `TR3D` 3-tier trainer overrides + Act II Johto dynamic scaling + Black Tower boss cap clamp, OST V26 music & In-Game Jukebox, Battle Info rounded 9×9 slash type icons & move effectiveness pills, Post-Capture Full-Party Swap, Bag Auto-Sort, Quick Save, Hidden Grotto 100% 256-step respawn, Static Re-roll, C-Gear Encounter Counter with `+10` button, Fly to 15 Landmarks, Poké Ball Changer, Mega/Primal/Ultra/G-Max Pokédex entries & 240px description box, White 2 Intro Trainer Skin Picker, opt-in Nuzlocke Challenge auto-resolved across r27/r29.1/r30.1 `AL[6]`, Party Move Relearner, and native SCN1 Module 4 Summary screen). Unrecognized code-injection hacks still fail closed cleanly under `--analyze-only` with full executable-diff JSON reports. | Final physical New 3DS XL hardware check. |

## Native 3DS Parity Backlog (NDS Features Pending Port to `compat/boundless-b2/`)

The following NDS Vol. I / Vol. II additions are tracked as follow-up 3DS compat parity work (`shared/battle_ai_policy.{c,h}` and `shared/battle_ai_strategy.h` are already shared across NDS and 3DS builds):

- **Overworld temperament v2:** 4-bit 7-tier fleeing/chasing temperaments (`nds/include/ow_temperament.h`), wild reaction indicators, speed-scaled chases, and Repel integration (`compat/boundless-b2/src/ow_temperament.h` remains on the 2-bit 4-tier format until ported).
- **Multi-battle ally attack guard:** Unflagged `op81` ally-targeting guard in native 3DS battle AI.
- **Unified Normal/Challenge Edge EXP cap table:** Remove the Challenge `+4` offset in `compat/boundless-b2/src/bb2_battle.c` so Normal and Challenge share the exact same cap table as `nds/payload/difficulty_rules.c` (Johto Victory Road cap `87` is already implemented).

## Physical New 3DS XL Hardware Validation Checklist

These final checks cannot be emulated in Azahar and are ready to run on physical New 3DS / New 2DS XL:
1. Install and boot standalone CIAs from HOME Menu; verify 3D Kyurem banners, icons, isolated saves, and reinstall-over-existing save preservation.
2. Verify `screen_800px 1` native 800×240 slider-down scanout and stereoscopic 3D slider-up depth/performance.
3. Verify HOME Menu suspend/resume, sleep/wake, and Rosalina menu (`L+Down+Select`) open/close cleanly without freezing.
4. Record real hardware frame pacing and memory headroom (`>= 8 MiB`) across Title, Opening FMV, Aspertia City, Route 19, Castelia City, and battles (mono + stereo).
5. Run `L+R+Start+Select` soft-reset soak test with audio continuity.
