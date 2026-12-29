# Engine-level features

Engine-level 3DS features implemented beyond canonical DS presentation. Black 2, White 2, Boundless Black 2 Vol. I/II,
and Pokémon Unwritten all share them. Every feature obeys the enhancement policy in
[ARCHITECTURE.md](ARCHITECTURE.md) §2.4: it changes how the game is **run or shown**, never game logic, rules, data,
or cartridge-compatible saves. The canonical DS `256×192` path remains intact for capture and reference checks.

| # | Feature | Behavior in Black 2 / White 2 | Current State |
| --- | --- | --- | --- |
| 1 | **Both screens filled (1.25×)** | Upper screen laid out across `400×240` (`320×192` logical × 1.25); lower screen fills `320×240` uniformly with exact 1.25× touch mapping. | Implemented and default-on (`wide on`). 109 production layout tables validated; hardware check open. |
| 2 | **Sharper 3D** | 3D rendered on PICA200 at native 3DS resolution with `smooth3d 2` 2×2 supersampling (`480×800` in overworld and battle, also at 4× speed), exact `-1/W` depth & DS 24-bit W GPU fog, and optional DS edge outlines. | Implemented and default-on (`smooth3d 2`). |
| 3 | **Wider 3D view** | Widened projection/clip matrix renders full `320×192` widescreen 3D world geometry without stretching. | Implemented and default-on in field, battle, title, and wide GPU display captures. |
| 4 | **Wider view filled in** | Panel/anchor repositioning, verified periodic BG extension, widescreen BG mosaic, top-right `WmIcon`, GPU route banners, wide speech bubbles, column/iris wipes, 1:1 Opening FMV cinema crop, and wide habitat map art (`wideart/`). | Implemented across 109 layout tables (`pokebw2/0003–0012`, `port/0003–0009`). |
| 5 | **PIXEL PERFECT field** | Optional `pixel_field 1` mode rendering the overworld at 1:1 DS pixel density (`400×240`). | Implemented (`pixel_field` in `settings.bin`, default `0`); hardware check open. |
| 6 | **60 fps field & presentation** | Deadline-aligned 4-core New 3DS pipeline, in-between 3D frame interpolation, eased 60 Hz X/Y menus, and a 2×2 SSAA battle path that steps down to hold 60 fps; game simulation ticks stay unmodified. | Always on for New 3DS (off on Old 3DS; debug `remaster.txt` override for canonical replays). Holds locked `~59.8 fps` (`0.0 ms` draw wait) across overworld, Summary, X/Y menus, and Double Battles; hardware check open. |
| 7 | **Fast-forward (`ZL` hold)** | Hold `ZL` for 4× fast-forward in overworld and battles with automatic 1× hold in field menus and Title/FMV; audio remains continuous. | Implemented (`ZL` hold, `pokebw2/0004–0005`); hardware check open. |
| 8 | **Crisp / HD 2D scaling** | `filter_2d` in `settings.bin`: `0` sharp 2×, `1` nearest, `2` Scale2x, `4` 4 px dirty-strip Hybrid Catmull-Rom Bicubic + xBRZ + stroke-safe FXAA (default; fuzzy `3` guarded off). | Implemented (`port/0003`, `port/0009`); default `filter_2d 4` with `Double2x` fast path, `overNonZeroMask` O(1) skip, and 15-frame static settle gate. |
| 9 | **xBRZ 3D texture smoothing & Crisp/Smooth toggle** | `sprite_style` in-game Options toggle (`0` Smooth HD default, `1` Crisp pixel-art sprites; keeps smooth 3D SSAA, banners, bubbles, and UI). `filter_3d 4` Hybrid Bicubic + xBRZ + FXAA (fuzzy `1` guarded off); dynamic `>=128×128` battle sprites and Summary (`ov207`) MCSS sprites use crisp 1× `GPU_NEAREST`. | Implemented (`port/0003`, `port/0009`, `pokebw2/0003`); live switching, binary `settings.bin` persistence, exact `/100` corner blend, and zero `settle()` stalls. |
| 10 | **Sharp text** | Authentic BW2 ROM glyphs rendered cleanly via `filter_2d 4` Hybrid Catmull-Rom + xBRZ + stroke-safe FXAA (opaque white battle text over translucent boxes). | Complete — authentic ROM font via `filter_2d 4`. |
| 11 | **Stereoscopic 3D** | Per-eye PICA200 3D rendering controlled by the 3D slider (`2D` at screen depth), plus optional `screen_800px 1` slider-down mode. | Implemented (`port/0009`); hardware 3D-slider and 800×240 scanout verification open. |
| 12 | **Clean soft reset & HOME resume** | `L+R+START+SELECT` joins all port subsystems cleanly; split LIFO `OnAptResume`/`OnAptSuspend` + `NitroPort_ComposeResume()` cleanly restore PICA200 after HOME Menu/sleep. | Clean shutdown (`port/0007–0008`) and HOME resume (`port/0008–0009`) implemented; hardware soak open. |
| 13 | **HOME Menu install** | Standalone `.cia` containing native ELF, embedded RomFS `.pak`, ROM-derived icon, and animated 3D Kyurem banner (`Black Kyurem` / `White Kyurem`), plus isolated ROM-hack CIAs (`compat/boundless-b2/`, `compat/unwritten/`). | Implemented for Black 2 (`000400000B2D5100`), White 2 (`000400000B2D5200`), and Boundless Black 2 (`000400000B2D6100`). |
| 14 | **Built from your own cartridge (always)** | Local PC pack builder and CIA packager read the player's own ROM dump; zero copyrighted assets committed. | Implemented and enforced by unit tests (`tests/port/test_cia_recipe.py`, `tests/port/test_release_safety.py`, `tools/port/test_pack.py`). |

Gameplay modifications (cheat menus, encounter overrides, rule changes) are excluded from the base game by policy
([ARCHITECTURE.md](ARCHITECTURE.md) §2.4) and supported only via isolated ROM-hack compatibility packages under `compat/`.
