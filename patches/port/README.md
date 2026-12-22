# patches/port

**10 zero-overlap feature patches** applied to the imported 3DS hardware layer and resident PICA200 compositor
(`3ds_port/`) inside disposable build trees under `build/`. The imported source files under `3ds_port/` remain
byte-identical to their pinned upstream commits for `make import-check`. Every `port/` file modified from upstream
belongs to exactly one feature patch.

## Feature Patches

1. **`0001-build-and-pak-system.patch`** (`port/common.mk`, `port/game/Makefile`, `port/nitro/Makefile`,
   `port/tools/gen_headers.py`, `port/tools/render2d_replay/`, `port/pak/`) — 3DS Makefiles wiring the resident PICA200
   pipeline and HD FMV player, batched message-ID header generation, bounded RomFS `.pak` reader with `pak_allow_rom_sha1`,
   and replay stubs. The 3DS target compiles with `-Werror` and links with `--fatal-warnings`.
2. **`0002-nitro-platform-fs-os-options.patch`** (`port/nitro/src/platform/`, `port/nitro/src/port_{card,dma,fs,memory,os,overlay,options}.c`, `port/nitro/arm7/src/snd_seq.c`,
   `port/nitro/include/nitro_port_{fs,options}.h`) — Blocking libctru `LightLock` wrappers (`NitroPortPlatform_Lock`/`Unlock`),
   `PakKeep` RAM stream/FMV caching and resident set (including `a/0/2/5` item icons), safe save-file creation, atomic
   `NitroPort_TexVramGen` invalidation, VBlank/main-phase sync, overlay aliases, and 3DS options persistence.
3. **`0003-nitro-2d-renderer-and-upscaling.patch`** (`port/nitro/src/port_{render2d,upscale,xbrz}.c`,
   `port/nitro/include/nitro_port_{render2d,upscale,xbrz}.h`) — DS-exact 2D renderer with bijective `HashWords()` map/tile
   dirty tracking, map-epoch tracking, widescreen BG mosaic, `allowWide` OAM clipping, exact `11×9` `KeyCursor` clip,
   and fixed-point Hybrid Catmull-Rom Bicubic + xBRZ + stroke-safe FXAA + fast `Double2x` upscaling.
4. **`0004-nitro-3d-geometry-engine.patch`** (`port/nitro/src/port_gx3d*.c`, `port/nitro/include/nitro_port_gx3d*.h`) —
   Core 3 Stage A + inline `stageb_pipe()` geometry engine, DS-accurate 64-bit integer zero-dot face culling for
   degenerate quads, fast `expand_fixed()` lighting, native 60 Hz overlay allowlist (`ov168`, `ov162`, `ov207`, `ov186`,
   `ov302`/`ov298`, Mode 2 capture), and `NitroPort_TexLoadBegin/End` saved-`VRAMCNT` guards with a blocking
   metadata lock so an upload cannot start between reading its active mask and snapshotting texture/palette banks.
5. **`0005-widescreen-layout-and-wideart.patch`** (`port/nitro/src/port_{wide,wideart}.c`,
   `port/nitro/include/nitro_port_{wide,wideart}.h`) — Widescreen `320×192` upper/lower canvas, dialogue/banner/window
   geometry and lifecycle tracking, periodic BG extension, touch coordinate mapping, and zero-ROM-pixel built-in Unova
   habitat map wideart.
6. **`0006-single-edition-app-start.patch`** (`port/game/app/start.c`) — Opens only the pack of the edition the program was
   built for. The resident program links `start`, `port_osd` and `port_rompick` from `port/game/app/`; the rest of that
   directory is an unbuilt upstream import.
7. **`0007-resident-capture-and-lifecycle.patch`** (`port/game/resident/{capture_arith,capture_contract,vram_owner,soft_reset_shutdown}.[ch]`,
   `resident_bw2.h`, `nitro_port_lowermenu.h`, `gx3d_passthrough.v.pica`) — GPU display capture arithmetic & ownership
   contracts, VRAM owner tracker, 7-subsystem soft-reset shutdown contract, BW2 bridge header, and PICA200 vertex shader.
8. **`0008-resident-3ds-runtime-and-threading.patch`** (`port/game/resident/main_3ds.c`) — Balanced 4-core New 3DS
   runtime (`VBlankMain`, `SoundMain`, `Watch`, `GameThread`, `DrawerMain`, `GpuMain`, `ResidentPakMain`), RomFS/SD pack
   and variant `save_dir.txt`/`rom_sha1.txt` resolution, split LIFO HOME Menu suspend/resume, `PakKeep` prefetch/reply
   pumping, and debug replay/pacing telemetry.
9. **`0009-resident-pica200-compositor-and-3d.patch`** (`port/game/resident/{port_pica.h,port_pica_abi.c,port_compose_pica.c,port_gx3d_pica.c}`) —
   PICA200 GPU compositor, GPU-backed display capture (`CAP_TEX_H=512`), 480×800 GPU route banners, speech bubbles, and
   wipes, 4 px dirty-strip 2D xBRZ (`overStripMask` + churn settle), bounded 3D texture cache with 1-pass opaque battle
   sprite decode and in-flight retirement, Early-Z, exact `-1/W` depth & DS 24-bit W fog, top-right FPS badge, stereo 3D,
   and `screen_800px`.
10. **`0010-wm-internet-tunnel.patch`** (`port/nitro/src/port_wm.c`) — DS Local Wireless (`WM`) internet tunnel over active
    `unova-link` LinkRoom WebSockets (`wm_beacon`, `wm_connect`, `wm_connect_ack`, `wm_mp`, `wm_disconnect`), unlocking
    native Union Room, Entralink, Multi Battle Subway, and local Join Avenue wireless over the internet.
