# patches/pokebw2

**18 ordered patches** applied to the pinned `pokebw2` commit (`0d9be105b563c48dbff260a1e8d2e127f91ae35b`)
inside disposable build trees under `build/`. Every patch is registered in `tools/port/prepare_project.py` and obeys the
engine-only policy in [docs/3ds/ARCHITECTURE.md](../../docs/3ds/ARCHITECTURE.md) §2.4 (original game rules, data, and
cartridge-compatible saves remain intact).

## Patches

1. **`0001-sdk-native-3ds-port.patch`** (`lib/`, `include/types.h`) — Native 3DS SDK shims across NITRO, TWL, NNSYS,
   DWC, NitroWiFi, MSL, and DS Protect; 4-byte aligned `u64`/`s64` for cartridge save ABI parity; atomic
   `NitroPort_TexLoadBegin/End` saved-`VRAMCNT` guard in `gx_load3d.c`; drop GX VRAM loads whose destination is
   address 0 (unmapped on 3DS; DS ITCM no-op) — BG2/BG3 char/screen NULL pointers, unmapped tex/texpltt/clear-image
   banks, and `GXi_DmaCopy*` — fixing the town-map-close data abort; and stream-read log spam removal.
2. **`0002-game-core-runtime-save-and-qol.patch`** (`include/gfl/`, `include/system/`, `include/app/name_input/`,
   `src/gfl/`, `src/system/`, `src/pml/`, `src/app/name_input/`) — Core ARM9 runtime hooks
   (`NitroPort_VBlankWorkDone`, `NitroPort_GameFrameMainDone`), save-block `_Static_assert` ABI checks,
   `GFL_ArcToolKeepInMemory()` PakKeep pinning, `MultiCellSprite` atomic 1-VBlank/2-VBlank loading & round-robin VRAM
   slot allocation, live wide Dual-3D (no capture), top-right wide `WmIcon`, default QWERTY Name Input keyboard (keeping
   Game Sync ID on `KEYBOARD_TYPE_UPPERCASE`), and upstream QoL/WFC bugfixes.
3. **`0003-wide-layout-header-and-options-menu.patch`** (`include/port_wide_layout.h`, `src/app/config/`) — Shared
   widescreen layout macro header (`WIDE_LAYOUT`, `WIDE_SHOW`, `WIDE_MOVE`, `WIDE_FILL`, `WIDE_COPY`, `WIDE_OBJS`,
   `WIDE_SHIFT3D`) and native scrollable 3DS Options menu (`SPRITES: SMOOTH / CRISP`, `FPS COUNTER`, `UI THEME`,
   `COLOR THEME`).
4. **`0004-wide-title-intro-and-hd-fmv.patch`** (`src/demo/title/`, `src/demo/intro/`) — Widescreen Title screen, Start
   Menu (with 1× speed guard), Professor Juniper Intro layouts and message window lifecycle, cinema crop, and HD 60 fps
   intro FMV playback hooks.
5. **`0005-wide-field-menus-dialogue-and-banners.patch`** (`include/field/menu/`, `src/field/menu/`, `src/field/beacon/`,
   `src/field/map/`, `src/field/effect/`, `src/field/gimmick/`, `src/field/weather/`, `src/field/event/`, `src/field/script/`) — Widescreen field talk boxes, smooth GPU speech bubbles &
   tails, route/season banners, eased 60 Hz X/Y menus, quick field menu, Poké Mart shops, wide lookout skybox/backdrop, Nuvema lighting, exit lens flares, 3D weather billboards, and script overlay aliases.
6. **`0006-wide-encounters-transitions-and-cutins.patch`** (`src/field/effect/`, `src/field/encounter/`) — Widescreen
   wild/trainer encounter transitions, 1:1 GPU display capture edge-fill, 60 fps building/door entries, and dimmed wide
   3D Boss/Gym/Trainer/HM cut-ins.
7. **`0007-wide-battle-hud-and-messages.patch`** (`src/battle/`) — GCC Trainer-AI evaluation-order fix, widescreen
   battle health gauges, command/move UI, battle message lifecycle, and ability/level-up panels.
8. **`0008-wide-party-bag-summary-and-box.patch`** (`include/app/pokemon_status/`, `src/app/party_list/`, `src/app/bag/`,
   `src/app/pokemon_status/`, `src/app/box/`, `src/app/pokemon_select/`, `src/app/move_tutor/`) — Widescreen Party list,
   Bag detail panels, Pokémon Summary (panels, component profiles, mosaic, 4-bank rotating sprite slots, moves/ribbons),
   PC Storage Box, and Move Tutor.
9. **`0009-wide-pokedex.patch`** (`src/app/pokedex/`) — Widescreen Pokédex across Cover/Open, List, Detail, Habitat,
   Area List, Search, Registration, and Regional/National Diplomas.
10. **`0010-wide-trainer-card-map-and-offline-apps.patch`** (remaining `src/app/`) — Widescreen Trainer Card, Town Map,
    Medal Box, C-Gear, Name Input, Mail, Hall of Fame PC, Battle Recorder, always-on 3DS Quick Save (`report_event.c`),
    and remaining app UIs.
11. **`0011-wide-facilities-demos-and-tournaments.patch`** (`src/field/script_facility/`, remaining `src/demo/`,
    `src/musical/`, `src/pokestar/`, `src/tournament/`) — Widescreen Join Avenue, Evolution/Egg/Ending/Hall of
    Fame/Scripted Demos (including opening movie cinema crop and `PakKeep`), Pokémon Musical, Pokéstar Studios, Battle
    Subway, and Pokémon World Tournament.
12. **`0012-wide-comm-and-wifi-uis.patch`** (`src/communication/`, `src/wifi/`) — Widescreen Xtransceiver, IR, Trade,
    GTS, Wi-Fi, Game Sync, and Pal Pad UIs.
13. **`0013-ui-themes-b2w2-and-accent.patch`** (`include/gfl/`, `src/gfl/`, `src/field/`, `src/battle/`, `src/app/`,
    `src/demo/`, `src/communication/`, `src/tournament/`) — Runtime Black 2 / White 2 UI color theme selector
    (`NITRO_OPT_UI_THEME` / `NitroPort_UiThemeIsWhite2()`) plus 8-color gender-accent theme (`NITRO_OPT_ACCENT_THEME`:
    Blue, Pink, Red, Green, Purple, Gold, Teal, Black; selective BGR555 palette recoloring across Bag, C-Gear, Pokédex
    cover, X-menu, Xtransceiver, overworld save ring, and Start Menu name tint) without altering game version or saves.
14. **`0014-livesync-and-linkroom.patch`** (`include/system/{livesync_game,linkroom_game}.h`, `include/wifi/game_sync/`,
    `src/system/{livesync_game,linkroom_game}.c`, `src/system/`, `src/field/`, `src/battle/`, `src/pml/`, `src/demo/`,
    `src/app/{box,c_gear,config}/`, `src/wifi/game_sync/`) — LiveSync companion snapshot exporter & gameplay event hooks,
    decoupled early-access lifecycle (`livesync_autostart`, Options `L:SYNC` top-bar toggle, unconditional Title Start
    Menu `GAME SYNC SETTINGS`), and Internet Room Relay Shared Overworld remote player & follower actors + Host/Join
    Room 4-character code UI.
15. **`0015-native-mystery-gift-and-gts.patch`** (`include/app/mystery_gift/mystery_gift_data.h`,
    `include/system/online_game.h`, `lib/dwc/src/enc/dwc_encsession.c`, `lib/irc/src/irc_spi.c`,
    `lib/poke_net/src/poke_net.c`, `src/app/battle_recorder/`, `src/app/mystery_gift/mystery_gift_mystery.c`,
    `src/app/unova_link/unova_link_cygnus_flow.c`, `src/communication/world_trade/`,
    `src/system/battle/battle_video_proc.c`, `src/system/online_game.c`,
    `src/tournament/battle_subway/battle_subway_wifi_battle_subway.c`, `src/wifi/device/device_dwc_wrapper.c`,
    `src/wifi/device/device_nhttp_wrapper.c`, `src/wifi/game_sync/game_sync_download.c`, `src/wifi/login/`,
    `src/wifi/net/net_common_download.c`) — Full native built-in Gen 5 online suite routed to `unova-link`: Title Screen
    Mystery Gift, Pokémon Center Global Terminal GTS & Battle Videos / Musical Photos, Wi-Fi Battle Subway, PWT Download
    Tournaments, Join Avenue daily visitor sync, Unova Link Dream Radar & Memory Link, Pokémon Global Link / Game Sync,
    Infrared tunnel over LinkRoom WebSockets, and Real-Time DWC Matchmaking & Wi-Fi Club.
16. **`0016-sdk-compiler-diagnostics.patch`** (`lib/`) — Explicit casts, initial values and `const` parameters that let
    the SDK libraries compile without a warning. The generated behavior is the DS's.
17. **`0017-original-memory-safety-fixes.patch`** (`lib/`, `src/`) — Turns on the decompilation's `BUGFIX` branches for
    `SDK_PORT_3DS` where the original reads or writes outside its data, uses a freed or `NULL` pointer, or uses a value it
    never set. The DS survives these; ARM11 can abort on them. `BUGFIX` branches that change game rules, text or
    visuals stay off, so the port plays like the cartridge.
18. **`0018-game-compiler-diagnostics.patch`** (`include/`, `src/`) — The same as `0016` for the game's own sources,
    plus the missing return values and out-of-range indexes the warnings pointed at.

`0016`–`0018` hold fixes for lines that come from upstream (`name_input.c` is the exception: only `0002` edits it). A warning in a line that another patch adds is fixed in that
patch.
