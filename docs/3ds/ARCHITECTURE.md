# Pokémon Black 2 / White 2 on New Nintendo 3DS — Architecture

Technical architecture of record for the New Nintendo 3DS port of Pokémon Black 2 and White 2, which also runs Boundless
Black 2 Vol. I, II and Unwritten. Current implementation
status, defaults, and remaining hardware checks are tracked in [FEATURE_STATUS.md](FEATURE_STATUS.md).

---

## 1. Summary

This project runs Pokémon Black 2 and White 2 natively on New Nintendo 3DS / New 2DS XL by combining the
`pokebw2` decompilation, EzequielLuppino's NitroSDK hardware layer, and Platinum3DS's resident PICA200 display pipeline
under strict correctness, save-ABI, GPU-capture, and engine-only presentation contracts.

| Layer | Source | Role |
| --- | --- | --- |
| Game + Nintendo SDK libraries | `fuddlesworth/pokebw2` (`0d9be105b`), patched via `patches/pokebw2/` | 100% decompiled C source (`lib/` NitroSDK, TwlSDK, NitroSystem, SPL, DWC, MSL). Portability, save-ABI alignment, and widescreen/UI presentation hooks stay behind `SDK_PORT_3DS` without altering game rules or saves (§4.12). |
| DS hardware layer (OS, memory map, IRQs/timers/DMA, ARM7 services, saves, FS, overlays) | EzequielLuppino's Platinum-derived hardware layer (`port/nitro` @ `1e285ca10`, `v0.7.0`), byte-checked in `3ds_port/nitro` | Hardware/HAL foundation under pokebw2's SDK. Replacement bottom-screen menus and gameplay cheats are excluded. |
| Sound | NitroSDK ARM7 sound driver (built as `N7_*`) on Platinum's software sound chip | Runs Black 2's ARM9/ARM7 sound protocol on 3DS NDSP. |
| Renderer, threads, presentation | Platinum3DS's resident PICA200 pipeline (`ff08704cd`) in `3ds_port/game/resident/`, patched via `patches/port/` | Deadline-aligned 4-core New 3DS layout, HD 2D/3D scaling, wide UI/mosaic, exact `-1/W` depth & DS fog, stereoscopic 3D, and 60 fps presentation. |
| Display capture + VRAM coherence | GPU-backed per-bank PICA200 capture surfaces (`256×512`, `capW = 256|320`) with `NitroCaptureContract` and `FgVramOwner` (§4.6) | Executes Title feedback, 3D demos, door transitions, and wild encounter shatter captures on the GPU with synchronous Mode 0 CPU writeback when required. |
| Verification | Host unit/contract tests (`tests/port/`), `tools/port/check_wide_layout.py`, controlled Azahar runs, and `melonref` comparisons | Deterministic frozen-input renderer checks plus observed input-clock comparisons (§4.2.1, §6). |
| Repository layout, build, packaging | Makefiles, pack builder (`builder/`), isolated compat packages (`compat/`), and standalone animated 3D-banner CIA pipeline (`tools/port/build_cia.py`, `tools/port/banner3d/`) | Produces `.3dsx` development apps and standalone HOME Menu `.cia` packages locally from the player's own ROM. |

### Core Design Principles

1. **Cartridge-exact saves:** 64-bit fields are 4-byte aligned to match DS layout, enforced by `_Static_assert`s and
   melonDS cartridge save round-trip checks (§4.9).
2. **Cartridge-faithful game behavior:** DS Protect runs the game's normal callbacks (`port_dsprot.c`), Black 2's
   original overlay metadata is preserved, and base game logic/data are never modified (§4.12).
3. **GPU display capture with an explicit contract:** Capture jobs carry frame epochs, run ahead of presentation, and
   are never dropped (§4.6).
4. **Game core isolated from rendering:** Core 0 runs only simulation, audio, V-blank dispatch, and idle background I/O;
   2D drawing, 3D geometry, and PICA200 composition run on Cores 2 and 3 (§4.2–§4.3).
5. **60 fps presentation without altering game speed:** The game always runs at DS speed (`59.83 Hz` ticks); field and
   battles present at 60 fps while other scenes present at their native DS cadence.
6. **Release parity:** Diagnostics and debug switches exist only in debug builds; no SD trigger file alters release
   behavior.

---

## 2. Goals, Budgets, and Policies

### 2.1 Goals

1. **Pokémon Black 2 (US) and White 2 (US) natively playable on New 3DS / New 2DS XL** from start to postgame, with
   cartridge-compatible 512 KiB saves, full audio, both screens, and exact touch mapping.
2. **Self-contained ROM-hack CIA conversion:** Clean base ROM + ordered patches + versioned compatibility package under
   `compat/<hack>/` → standalone HOME Menu CIA with its own title ID, icon/banner, and isolated save directory (§4.10).
3. **3DS-native visual presentation:** `1.25×` uniform scaling, `400×240` widescreen upper presentation, HD 2D/3D
   scaling, stereoscopic 3D, and engine-level options only (§2.4). The lower screen remains the game's own UI.

### 2.2 Performance Budgets (Physical New 3DS XL)

| Measure | Budget |
| --- | --- |
| Game speed | `59.83` game ticks/s at all times; late rendering drops a presented frame, never a game tick. |
| Field | 60 presented fps (30 simulated 3D scenes + 30 interpolated); p95 ≤ `16.7 ms`, p99 ≤ `18.5 ms`. |
| Battles, menus, title, cutscenes | Presented at target rate (60 or 30 fps); p95 within frame interval. |
| Game thread (Core 0) | ≤ `12 ms` average per `16.7 ms` tick. |
| Map entry / streaming | ≤ 1 dropped presented frame on SD reads with warm pack cache. |
| Memory | Fits New 3DS application region with ≥ `8 MiB` linear/heap headroom (§4.11). |

### 2.3 Accuracy Policy

- **3D (GPU-native):** PICA200 renders polygons directly at native 3DS resolution using unified `-1/W` depth and DS
  24-bit W fog tables. Minor rasterization differences from DS hardware are accepted.
- **2D (DS-exact):** Backgrounds, sprites, windows, mosaic, and 2D blending are rasterized by a DS-exact CPU drawer on
  worker Core 2 so menus and text stay pixel-faithful.
- **Display capture & color math (DS-exact):** Capture blends use the verified DS integer color kernel.

### 2.4 Enhancement Policy

Base-game enhancements are strictly engine-level options that change **how the game is run or shown**, never game
logic, rules, data, or saves:

- **Allowed:** Speed-up (`1×–4×`, held at `1×` in menus/Title/battles), 60 fps interpolation, widescreen `400×240`
  presentation, `1.25×` screen fill, `PIXEL PERFECT` field mode, stereoscopic 3D, `800×240` slider-down mode, HD 2D/3D
  filtering, Smooth/Crisp sprite toggle, Quick Menu, Quick Save, FPS counter, and standalone HOME Menu CIA packaging.
  See [ENGINE_FEATURES.md](ENGINE_FEATURES.md) and [WIDESCREEN_UI.md](WIDESCREEN_UI.md).
- **Excluded from base game:** Gameplay/data modifications (Exp. Share edits, run indoors, cheats, replacement
  bottom-screen menus). `patches/pokebw2/` contains only portability, save-ABI, and presentation hooks.
- **ROM hacks (§4.10):** Supported ROM hacks live in isolated `compat/<hack>/` packages and never alter stock Black 2
  or White 2 builds.

### 2.5 Out of Scope

Nintendo Wi-Fi/GTS online services, infrared hardware, DSi camera features, and Old 3DS performance optimization.

---

## 3. Upstream Pins & Toolchain

Exact upstream commits and devkitPro package versions are locked in `upstream.lock` and listed in `NOTICE.md`:

| Component | Pin | License | Role |
| --- | --- | --- | --- |
| `pokebw2` | `fuddlesworth/pokebw2` @ `0d9be105b` | GPL-3.0 | Full game + Nintendo SDK C sources, compiled whole. |
| Hardware layer / Nitro / Pak / Builder | `EzequielLuppino/Black-And-White-2-3DS` @ `1e285ca10` (`v0.7.0`) | GPL-3.0 | Byte-checked imports in `3ds_port/nitro`, `3ds_port/pak`, `builder/` (cheats & replacement lower menu excluded). |
| Resident PICA200 display pipeline | `GabeSud0/pokeplatinum-3ds` @ `ff08704cd` | GPL-3.0 | Resident compositor, PICA200 3D backend, 2D drawers, and banner/CIA layout in `3ds_port/game/resident/`. |
| Reference emulator | `melonDS` (`build/melonref`) | GPL-3.0 | Headless DS oracle for save round-trips and frame-by-frame reference comparisons. |
| Toolchain | devkitARM GCC, `libctru`, `citro3d` | — | Single GCC toolchain for game, HAL, and native 3DS layers with decomp-safe flags (`-O2 -fno-strict-aliasing -fwrapv -fno-short-enums -fsigned-char -fno-aggressive-loop-optimizations -fno-delete-null-pointer-checks -fgnu89-inline -march=armv6k -mtune=mpcore -mfpu=vfp -mfloat-abi=hard -mtp=soft`). |

---

## 4. Technical Architecture

### 4.1 Layers

```mermaid
flowchart TB
    subgraph GAME["pokebw2 — game + SDK C sources (pinned + patches/pokebw2)"]
        G1["src/: field, battle, menus, scripts, demos"]
        G2["lib/: NitroSDK, TwlSDK, NitroSystem, SPL, MSL, DWC"]
    end
    subgraph HAL["3ds_port/nitro — DS hardware layer"]
        H1["OS: SDK scheduler on 3DS threads, IRQ/VBlank/HBlank, timers, DMA"]
        H2["Memory map: DS address windows (SDK_PORT_3DS)"]
        H3["ARM7 services: N7_* sound driver + software sound chip, touch, RTC, power, PXI"]
        H4["Card: ROM reads + 512 KiB/1 MiB backup save"]
        H5["FS + static overlay loader (with overlay .data/.bss reset)"]
        H6["Video state: IO regs, VRAM banks, palettes, OAM, GX command ring"]
    end
    subgraph RENDER["3ds_port/nitro + 3ds_port/game/resident — Resident PICA200 pipeline"]
        R1["Frame snapshots @ V-blank / main-update"]
        R2["2D drawers (DS-exact CPU + HD 2x scaling)"]
        R3["3D Geometry Stage A/B + 60 fps interpolation"]
        R4["PICA200 3D + HD texture cache"]
        R5["GPU capture surfaces + VRAM ownership tracker"]
        R6["PICA200 GPU compositor + overlays"]
    end
    subgraph PLAT["3ds_port/game/resident + 3ds_port/pak — Platform & I/O"]
        P1["Presenter: LCD ring buffers + VBlankMain"]
        P2["Audio out: NDSP stereo stream"]
        P3["Input: buttons + 1.25x touch"]
        P4["Storage: RomFS/SD .pak reader + 16 MiB LRU cache, saves, log"]
    end
    GAME -->|"registers, VRAM, GX FIFO"| HAL
    HAL -->|"per-frame snapshots + GX stream"| RENDER
    RENDER --> P1
    H3 --> P2
    P3 --> H3
    P4 --> H4
    P4 --> H5
    P1 --> CTR["libctru / citro3d / PICA200 / LCDs"]
    P2 --> CTR
```

Boundaries:

- **Game units** (`pokebw2` + `3ds_port/nitro`) compile against decomp headers with `SDK_PORT_3DS` and never include
  `<3ds.h>`.
- **Native 3DS units** (`3ds_port/game/resident`, `3ds_port/pak`) include `libctru`/`citro3d` and interact with the HAL
  strictly through plain-C headers (`3ds_port/nitro/include/port_*.h`).
- **Game-agnostic renderer:** The 2D drawers, 3D geometry engine, and PICA200 compositor operate strictly on DS hardware
  state, keeping Black 2, White 2, and ROM hacks cleanly supported without game-struct coupling.

### 4.2 Threading & 4-Core Layout (New 3DS)

```mermaid
flowchart LR
    subgraph C0["Core 0 — Simulation & Audio (0% OS holds)"]
        T0["VBlankMain (-3): 60 Hz hardware V-blank wakeup"]
        T1["SoundMain (-2): 32.768 kHz NDSP stereo mixer"]
        T2["Watch (-1): APT HOME suspend/resume"]
        T3["GameThread (0): pokebw2 ARM9 main loop + GX FIFO"]
        T4["DrawerMain ENGINE_B (+1), ResidentPakMain (+5), LogMain (0x3F)"]
    end
    subgraph C1["Core 1 — 3DS OS / Rosalina"]
        T5["Untouched on New 3DS (zero APT CPU-limit contention)"]
    end
    subgraph C2["Core 2 — Presentation & 2D (0% OS holds)"]
        T6["DrawerMain ENGINE_A: 0 draw -> +1 idle xBRZ (strictly below GpuMain)"]
        T7["GpuMain (-1): sole PICA200 / citro3d owner, coalesced 60 Hz frame submit"]
        T9["MapMain (+4): background lower map tiles"]
    end
    subgraph C3["Core 3 — 3D Geometry (~5 ms OS holds absorbed)"]
        T10["GeoMain (-1): 3D Geometry Stage A + inline stageb_pipe() -> 3-slot scene queue"]
    end
```

Priorities are relative to `GameThread` (`priority = 0x30`; lower number = higher priority):

- **Core 0** handles simulation, audio mixing, V-blank wakeup, `ENGINE_B` 2D drawing (`+1`, running in `GameThread`'s
  idle slack with zero `WaitForReading` stalls), and idle I/O (`PakKeep` RAM stream/FMV caching and resident pack fill,
  including `a/0/2/5` item icons).
- **Core 1** stays untouched on New 3DS for the 3DS OS, APT, and Rosalina.
- **Core 2** owns VBlank-critical PICA200 submission (`GpuMain` at `-1`) and `ENGINE_A` 2D drawing (`0`, idle xBRZ at
  `+1`). Because Core 2 is app-owned with zero OS preemptions and no `ENGINE_B` contention, frame pacing stays locked at
  60 Hz.
- **Core 3** runs 3D Geometry (`GeoMain`, `-1`, including inline `stageb_pipe()` clipping/projection/culling) behind
  the 3-slot scene queue, which absorbs Core 3's occasional `~5 ms` OS holds without dropping frames. *(Old 3DS fallback
  shares Cores 0 and 1.)*
- **HOME Menu suspend/resume:** Split LIFO `aptHook` callbacks park `GpuMain`/drawers before suspend and call
  `NitroPort_ComposeResume()` after `citro3d` dirties its state on resume, cleanly resetting both `GX_Queue` rings.
- Every thread is cleanly joined on exit and `L+R+START+SELECT` soft reset.

### 4.2.1 Timing Model & Verification Boundary

Timers and alarms run on real hardware clocks (`port/nitro`). Fixed RTC values, recorded inputs, and seeded RNG do not
make thread scheduling bit-deterministic across runs. Verification therefore separates two classes of checks:

- **Frozen renderer inputs:** Captured register, VRAM, OAM, and geometry packets replay deterministically for a given
  renderer configuration.
- **Live game routes:** Controlled RTC/input runs verify exact save bytes, semantic checkpoints, and observed
  input-clock LCD epochs (`tools/port/melonref/compare_epochs.py`) without inserting artificial CPU slowdowns.

### 4.3 Frame Lifecycle & Snapshot Contract

```mermaid
sequenceDiagram
    participant G as Game (Core 0)
    participant S as Snapshot epochs
    participant D as 2D drawers (Core 2)
    participant E as Geometry (Core 3)
    participant P as GpuMain (Core 2)
    participant V as VBlankMain (Core 0)
    G->>G: tick N: game logic writes regs, VRAM, OAM, GX commands
    G->>S: V-blank IRQ + NitroPort_VBlankWorkDone
    S->>D: geometry-aligned Engine A state (memory epoch N)
    S->>E: GX command ring up to SWAP_BUFFERS (matrices shadowed on Core 0)
    G->>G: tick N+1 writes immediate display controls
    G->>S: main-update end, before next V-blank wait
    S->>D: Engine B: memory epoch N + current display controls
    E->>P: immutable 3D scene, timestamp N
    D->>P: layer textures (behind 3D / in front of 3D), timestamp N
    P->>P: compose screens + GPU capture if enabled
    P->>V: LCD buffer for V-blank N+lag
    V->>V: flip at V-blank; drop presented frame if late, never block G
```

- **Per-line state:** Mid-frame register changes (HBlank scroll, affine, window, brightness) are recorded and replayed
  per scanline by the 2D drawers.
- **Snapshot isolation:** Drawers read immutable per-frame snapshots of registers, palettes, OAM, and VRAM so the game
  thread immediately proceeds to the next tick without tearing or stalling.
- **Pairing:** Each presented frame pairs the 3D scene with the matching-timestamp 2D picture (`pick_set` /
  `paired_2d_ready`).

### 4.4 2D Rasterization & HD Scaling

`port_render2d.c` implements a DS-exact CPU 2D renderer (text, affine, extended, and bitmap BGs, all OBJ modes,
windows, color blending, brightness, per-line effects, and widescreen-aware BG/OBJ mosaic). Output textures split into
behind-3D (`under`) and in-front-of-3D (`over`) layers uploaded via `C3D_SyncTextureCopy` from linear RAM.

Default `filter_2d 4` applies 4 px dirty-strip cached `2×` Hybrid Catmull-Rom Bicubic + xBRZ + stroke-safe directional
FXAA with `overNonZeroMask` O(1) empty-strip skipping, `<0.6 ms` `Double2x` fast path during motion, and a 15-frame
static settle gate (paused in battle). Authentic BW2 ROM glyphs render directly through this path.

### 4.5 3D Geometry & PICA200 Rendering

- **Geometry:** Core 0 decodes GX FIFO commands and maintains a shadow matrix stack for instant game readbacks
  (`GXSTAT`, `POS_TEST`, `BOX_TEST`, `VEC_TEST`). Stage A (Core 3) transforms and lights vertices; Stage B (Core 2, or
  pipelined on Core 0 in battle via `stageb_pipe()`) clips, projects, evaluates exact `-1/W` W-buffer depth and DS-accurate
  64-bit integer face culling, and generates interpolated 60 fps in-between scenes.
- **Rasterization (`port_gx3d_pica.c`):** Renders directly into PICA200 targets (`480×800` 2×2 SSAA in overworld and battle
  when `smooth3d 2`, stepping down to 2×1 or `240×400` to hold 60 fps, and on its own steps at 4× speed; or per-eye stereo). Uses unified `[DEPTH_NEAR, 0.999]`
  `-1/W` depth, DS 24-bit W `FOG_TABLE` conversion on fogged W-buffer scenes, atomic `NitroPort_TexVramGen` texture
  cache invalidation with in-flight retirement (zero `settle()` stalls), crisp `1× GPU_NEAREST RGBA5551` for dynamic
  `>=128×128` battle sprites and Summary (`ov207`) MCSS sprites, and `filter_3d 4` (`xbrz-smooth` + incremental FXAA)
  for static overworld/world textures.
- **Wide 3D view:** Widening the projection clip matrix renders the full `320×192` upper canvas natively with zero
  stretching.

### 4.6 Display Capture & VRAM Ownership

Black 2 / White 2 relies heavily on `DISPCAPCNT` capture (Title motion blur, 3D demos, map/building enter transitions,
wild encounter 3D shatter effects, Boss/Gym/HM cut-ins, and `GFL_G3DScreenTexCapture`).

- **GPU execution:** Eligible captures (guarded by `(VRAMCNT & 0x87) == 0x80` LCDC ownership and
  `NitroPort_OnVramClear`) render directly on PICA200 into per-bank `256×512` (`capW = 256` or `320`) RGBA8 surfaces
  (`sGpuCapBanks[0..3]`), tracked by `NitroCaptureContract` and `FgVramOwner`.
- **Zero-readback GPU consumers:** Display Mode 2 (Title) and A+B feedback stay 100% GPU-resident.
- **Synchronous Mode 0 readback:** One-shot Mode 0 captures (encounter transitions, screen textures) drain any prior
  flight, execute `GX_DisplayTransfer` into `sGpuCapReadback`, and unpack to CPU VRAM synchronously (`~0.2 ms`).
- **Dual-3D needs no capture:** The DS swaps engine A between the screens every frame and captures each picture for the
  other. POWCNT1 may already be the next scene's when the GPU thread draws one, so each scene carries its own LCD
  (`NitroGx3dScene.dual_screen`); that LCD alone is drawn, live and full width, and the other keeps its last scene.
- **Contract:** Capture jobs carry frame epochs, execute ahead of presentation work, and are never dropped.

### 4.7 Compositor & Presentation

Each screen composites in DS order: 2D behind 3D → 3D rear plane → 3D polygons (edge marking, fog) → 3D brightness →
2D in front of 3D → smooth 480×800 GPU overlays (route banners, speech bubbles, circular/column wipes, top-right FPS
badge) → master brightness. Each LCD owns a multi-buffer ring flipped by `VBlankMain` so `GpuMain` never stalls on
V-blank.

### 4.8 Audio

The NitroSDK ARM7 sound driver (compiled natively as `N7_*`) runs on Platinum's 16-channel software sound chip
(PCM/ADPCM/PSG/noise + capture) at the DS's `5.2095 ms` tick. `SoundMain` runs on Core 0 above `GameThread`, feeding
NDSP with queued stereo buffers and post-VBlank/`WaitForReading` reply pumping to prevent stream underruns.

### 4.9 Storage, Packs, and Save ABI

- **Data packs:** `builder/` validates the player's clean `.nds` ROM, applies any recipe patches (§4.10), and writes a
  read-ordered `.pak` + manifest embedded inside release CIA RomFS (`romfs:/save_dir.txt` + `romfs:/rom_sha1.txt`).
  `3ds_port/pak` serves reads through a `16 MiB` LRU block cache (`64 KiB` blocks, `32 KiB` prefetch, `PakKeep` RAM
  pinning for streams/FMVs).
- **Saves:** Written to `sdmc:/3ds/pokebw-3ds/<variant>/save.sav` (stock Black 2/White 2 use cartridge-exact 512 KiB
  format; compat packages declare their own schema, e.g. 1 MiB SHA-256 for Boundless Black 2 Vol. I
  and 2 MiB for Unwritten).
- **Save ABI:** Under `SDK_PORT_3DS`, 64-bit fields are 4-byte aligned to match the DS compiler (`pokebw2/0001–0002`),
  verified by `_Static_assert`s and melonDS cartridge save round-trips.

### 4.10 ROM Hacks & Standalone CIA Pipeline

Clean base ROM + ordered XDelta/BPS patches + compat package (`compat/<hack>/`) → standalone HOME Menu `.cia` containing the
native engine, embedded patched RomFS pack, unique title ID, icon/3D banner, and isolated save directory:

1. **Validate & patch in isolation:** Cryptographic base/patch/stage hash verification on temporary copies; source ROMs
   and shared trees are never modified.
2. **Compatibility analysis:** Diffs resources and decompressed ARM9/ARM7/overlay executables against the clean base.
   - **Data-only hacks** auto-pack when executables match and resource limits pass.
   - **Code hacks** resolve to a versioned compatibility package under `compat/<hack>/` (such as
     `compat/boundless-b2/` for **Boundless Black 2 v1.1.0 Vol. I + Unwritten base & Collection r31**); unrecognized
     executable edits fail closed with a JSON diff report.
   - **Extending packages:** `compat/unwritten/` extends `boundless-b2` for Unwritten. `tools/unwritten/` builds its pak from
     two games, the Unwritten base ROM and Black, so it skips this recipe path and has its own packager.
3. **Build & package:** Compiles the native ELF + compat package in a disposable directory under `build/` and packages a
   self-contained `.cia` with `makerom` and `bannertool`.

### 4.11 Memory Budget (New 3DS)

| Item | Allocation |
| --- | --- |
| DS memory blocks (main RAM, ITCM/DTCM, WRAM, palettes, OAM, VRAM) | ~10 MiB |
| HAL main arena | 8 MiB |
| Program (`.text`/`.data`/`.bss`) | ~10–14 MiB |
| Pack block cache | 16 MiB (falls back 8/4 MiB) |
| Linear heap (LCD buffers, layer/3D textures, vertex/command buffers, capture staging, `1.5 MiB` capture reserve) | ~16–24 MiB |
| GPU VRAM (6 MiB) | Render targets, depth/stencil, capture bank surfaces |
| Target headroom | ≥ 8 MiB |

### 4.12 Game Faithfulness & Overlay Entry Aliases

- **DS Protect:** Runs normal cartridge pass callbacks (`port_dsprot.c`) without altering RNG consumption; decryptor
  constructors are omitted from overlay initializers.
- **Overlay metadata & entry aliases:** Original overlay address/size tables are preserved for `task_gf_overlay.c`.
  For retail script commands whose handler address changes across swapped overlays (e.g., Join Avenue plugin 8 commands
  `1000` and `1011` across overlays 59 and 60), `pokebw2/0011` (alongside field script overlay aliases in `pokebw2/0005`)
  dispatches according to currently loaded overlay membership at call time.
- **Missing DS hardware stubs:** Camera, DSi DSP, IR, and local radio return the DS's standard "not present" responses.

---

## 5. Repository Layout & Build (3DS Port Subtree in `pokemon-unwritten`)

```
upstream.lock            Pinned upstream commits and devkitPro toolchain versions
Makefile                 make bootstrap | make resident | make 3ds-elf | make game-cia | make 3ds-cia | make test-3ds-host | make import-check | make clean
3ds_port/
  common.mk              Shared devkitARM GCC and host compiler flags
  game/
    resident/            Default resident PICA200 pipeline (main_3ds.c, port_compose_pica.c, port_gx3d_pica.c, port_fmv.c)
    app/                 Start-up, OSD and ROM picker; the rest is an unbuilt upstream import
    cia/                 Standalone CIA RSF templates, title metadata, icon/banner helpers
    forwarder/           Optional .3dsx HOME Menu forwarder
  nitro/                 Byte-checked DS hardware layer, N7_* ARM7 sound driver, DS-exact 2D drawer, 3D geometry engine
  nitrosystem/           Build rules for pokebw2's lib/ SDK libraries
  pak/                   Data pack reader + LRU block cache (include/, src/, tests/)
builder/                 ROM validation, extraction, and read-ordered pack writer (verify_rom.py, extract_rom.py, pack.py)
compat/
  boundless-b2/          Isolated native compatibility package for Boundless Black 2 v1.1.0 Vol. I + Unwritten base & Collection r31
patches/
  pokebw2/               15 ordered game/SDK portability, save-ABI, wide-UI, themes, LiveSync/LinkRoom, and online patches
  port/                  10 ordered resident compositor, PICA200, threading, HD-rendering, and WM tunnel patches
shared/                  Battle AI policy & strategy C sources shared between NDS and 3DS builds
tools/port/              Bootstrap, build_sdk.py, build_cia.py, banner3d/, wide layout validator, replay & melonref tools
wideart/                 Authored widescreen margin art sources
tests/port/              298 host unit, contract, layout, capture, and packaging tests
docs/3ds/                Architecture, feature status, engine features, widescreen UI, and display pipeline docs
```

Build from a clean checkout:

```sh
make bootstrap
make import-check
make test-3ds-host
make resident
```

---

## 6. Verification

| Check | Scope | Command / Tool |
| --- | --- | --- |
| Upstream import integrity | Byte-identical check of all 1,652 imported files under `3ds_port/` | `make import-check` |
| Host unit & contract suite | Save ABI, capture contract, VRAM ownership, widescreen layout contracts, pack format, CIA recipes, release safety | `make test-3ds-host` (`298` tests + `tools/port/test_pack.py` + `tools/port/build_cia.py --validate-only`) |
| Widescreen layout validator | All 109 production widescreen layout tables | `python3 tools/port/check_wide_layout.py build/workspaces/black2-boundless-b2/resident` |
| Clean native builds | Black 2, White 2, and `boundless-b2` resident `.3dsx`/ELF/CIA with zero unresolved symbols | `make resident`, `make 3ds-elf`, `tools/port/build_sdk.py`, `tools/port/build_cia.py` |
| Reference emulator parity | Cartridge save round-trip & observed input-clock LCD epoch comparisons against `melonref` | `tools/port/run_resident_replay.py`, `tools/port/melonref/` |
| Live emulator & hardware validation | Azahar route sweeps during development; physical New 3DS XL checks (stereo, 800×240, HOME resume, real frame pacing) tracked in [FEATURE_STATUS.md](FEATURE_STATUS.md) | Azahar (`make test-3ds`) + physical New 3DS XL |

---

## 7. Architecture Decisions

| # | Area | Decision | Rationale |
| --- | --- | --- | --- |
| D1 | 2D rasterization | **DS-exact CPU drawers on Core 2**; GPU handles 3D, composition, HD overlays, brightness, and capture | Exact DS blending/window/mosaic fidelity at 60 fps while keeping Core 0 free. |
| D2 | DS hardware layer & audio | **Platinum-derived `port/nitro` HAL** under `pokebw2`'s SDK + native `N7_*` ARM7 sound driver | Proven Black 2 compatibility with clean separation from native 3DS layers. |
| D3 | Compiler toolchain | **devkitARM GCC** for game, HAL, and native code with Platinum's decomp-safe flags | Single pinned toolchain; static overlay `.data`/`.bss` resets handled via `port_overlay.c` + `game_overlays.py`. |
| D4 | Target hardware | **New Nintendo 3DS / New 2DS XL** | 804 MHz + L2 cache and app-owned Cores 2 and 3 are required for locked 60 fps presentation. |
| D5 | 60 fps field & battle | **30 Hz game simulation + interpolated in-between 3D scenes** | Smooth 60 fps visuals with unchanged DS game speed and timing. |
| D6 | Dual-version support | **Black 2 and White 2 from one source tree** | Keeps the renderer and HAL completely game-agnostic. |
| D7 | Game asset delivery | **PC-built read-ordered `.pak` embedded in release CIA RomFS** | Self-contained HOME Menu install with verified ROM inputs and fast sequential reads; external `.pak` stays available for `.3dsx` dev builds. |
| D8 | ROM-hack delivery | **Clean ROM + ordered patches + isolated `compat/<hack>/` → standalone CIA** | Stable per-variant title IDs and isolated saves without ever modifying shared stock sources; unrecognized code changes fail closed. |
