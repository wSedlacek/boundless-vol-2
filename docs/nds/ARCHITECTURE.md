# Architecture & Memory Map

This document details how all seven feature suites coexist inside **Boundless Black 2 `v1.1.0`** with zero byte conflicts across ARM9, overlays, NitroFS, and NDS RAM, and how the NDS build pipeline hands verified ROMs off to the native New 3DS port inside the unified `pokemon-unwritten` monorepo.

---

## 1. ARM9 9-Segment Autoload Layout (Vol. I)

`tools/nds/build_patch.py` (driven by the declarative registry in `tools/nds/patch_features.py`) starts from Boundless Black 2 `v1.1.0` patched with **Boundless Collection `r30.1`** (with its opt-in Nuzlocke Challenge, Static Re-roll, Fly to 15 Landmarks, and Poké Ball Changer built directly into Vol. I), decompresses ARM9 (`comp_end = 0`), merges **OST `V26`** and **Overworld Encounters** into `AL[4]` / `AL[7]` / `AL[9]`, and reserves a zero-filled `AL[8]` slot (`0x02241AC0`) that **Vol. II** (`tools/unwritten/base_definitive_moves.py`) populates with **Definitive Edition `v1.1.0.5` moves/TM96–TM199** + `AL[4]`/`AL[5]`/`OV 167` hooks:

| Segment | RAM Start | RAM End | Code/Data Size | BSS Size | Owner / Contents |
|---|---|---|---|---|---|
| `AL[0]` | `0x01FF8000` | `0x01FF93A0` | `0x0013A0` | `0x0000` | Vanilla / BB2 ITCM (`sinit=0x01FF8000`) |
| `AL[1]` | `0x02FE0000` | `0x02FE00C0` | `0x0000A0` | `0x0020` | Vanilla / BB2 DTCM (`sinit=0x02FE0000`) |
| `AL[2]` | `0x02400000` | `0x02400020` | `0x000020` | `0x0000` | Vanilla / BB2 (`sinit=0x02400000`) |
| `AL[3]` | `0x06898000` | `0x06898020` | `0x000020` | `0x0000` | Vanilla / BB2 (`sinit=0x06898000`) |
| `AL[4]` | `0x021FD080` | `0x02222164` | `0x0250E4` | `0x0000` | BB2 `v1.1.0` + **Collection `r30.1`** (incl. built-in Nuzlocke intro hook `0x02216370`) + **OST `V26`** (in-place bytes + tail) + **OW sprite hook** (`0x0220E48A`) + **Edge EXP**, **Mega Pokédex** & **Intro skin picker** hooks (+ **Vol. II-only** Definitive `v1.1.0.5` moves/TM96–TM199 14 remapped ptrs) |
| `AL[5]` | `0x01FF93A0` | `0x01FFFFC8` | `0x006C28` | `0x0000` | Vanilla / BB2 `v1.1.0` ITCM extension (+ **Vol. II-only** Definitive `v1.1.0.5` moves: 5 remapped ptrs, 2 remapped BLs) |
| `AL[6]` | `0x02232080` | `0x02236660` | `0x0045E0` | `0x0320` | **Boundless Collection `r30.1`** (built-in opt-in Nuzlocke Challenge, Static Re-roll, Fly to 15 Landmarks, Poké Ball Changer; skips Nuzlocke's Set battle style question; `Hook_Collection_GetOptionFlags` at `0x02232088` defaults uninitialized saves to `0x1700` Battle Info ON + Shiny Sparkle + ORAS DexNav Shiny + Shiny Odds, masks off `COLOR THEME` bits 6..9, clears fast-overworld bit 4, and hard-locks bits 8/9/10 ON; Battle Info entry hooks redirected to `nds/payload/battle_info.c`; Battle Bag Catch `%` preserved) + hardware-zeroed `0x320 B` tail `AL[6].bss` (`0x02236660..0x02236980` holding all payload `.bss`) |
| `AL[7]` | `0x02236980` | `0x02240D80` | `0x00A400` | `0x0D40` | Compiled `build/nds/payload.bin` (`0x02236980..0x0223F980`, `36,864 B` max slot from flattened per-feature C modules in `nds/payload/` & `shared/`: `battle_scan.c`, `party_rename.c`, `difficulty_rules.c`, `overworld_qol.c`, `quick_save.c`, `bag_autosort.c`, `capture_swap.c`, `ui_themes.c`, `mega_pokedex.c`, `stability_fixes.c`, `battle_info.c`, `battle_ai.c`, `bw1_trainers.c`, `item_restore.c`, and `shared/battle_ai_policy.c`; final `1,536 B` `0x0223F580..0x0223F980` reserved for Vol. II abilities) + Relocated **OW `AL6`** (`0x0223F980..0x02240534`, `0x0DB4 B`) + Relocated **OW `AL7`** (`0x02240540..0x02240D80`, `0x0640 B`) + **OW `BSS`** (`0x02240D80..0x022418C0`, `0x0D40 B` zeroed via `AL[7].bss`) |
| `AL[8]` | `0x02241AC0` | `0x02242CB0` | `0x0011F0` | `0x0340` | Reserved zero-filled slot in **Vol. I**; populated by **Vol. II** (`tools/unwritten/base_definitive_moves.py`) with relocated **Definitive Edition `v1.1.0.5` Moves + TM96–TM199 Table** (6 self-contained blobs: `DEF_AL4_TAIL`, `DEF_AL9_ALL`, `DEF_AL10_MOVES`, `DEF_AL7_MOVES`, `DEF_AL8_MOVES`, `DEF_AL13_TMTBL`) + reserved `0x0340 B` trailing BSS |

### Main RAM Heap & ArenaLo Budget

- **`ArenaLo` (`0x0207B3F0`):** `0x02238500` (Collection `r30.1`) → **`0x02243700`** (Vol. I, incl. built-in Nuzlocke Challenge, Overworld Encounters `AL[7]`, Definitive Moves `AL[8]` + reserved BSS, and In-Game Jukebox `AL[9]`).
- **NDS Heap 1 (`0x0208EE70`):** `0x0019FD00` (Collection `r30.1`) → **`0x00194900`** — safely below `0x023E0000` (`ArenaLo + 0x6000 + Heap1 = 0x023DE000 <= 0x023DE000` verified, paired with the `FieldHeap 0x15` `-28 KB` adjustment in `OV 36 @ 0x0217F622` so 4 MB DS mode never OOMs on battle entry or `SubScreen 0x70`).

### `AL[4]` Disjointness Verification

`tools/nds/patch_features.py`, `tools/nds/build_patch.py`, and `tools/nds/verify_rom.py` enforce byte-level disjointness across all 22 Vol. I features and inside `AL[4]`:
- **Collection `r30.1`:** in-place hooks across `AL[4]` (including Nuzlocke intro hook `0x02216370`).
- **OST `V26`:** in-place bytes + appended tail.
- **Definitive `v1.1.0.5`:** moves/TM96–TM199 in-place diff (14 remapped pointers into `AL[8]`).
- **Overworld Encounters:** 4-byte Thumb `BL` at `0x0220E48A` (`0x0220F62C` → `Hook_OW_SpriteHook` @ `0x0223F980`).
- **Overworld Temperaments & Repel Integration:** `tools/nds/build_patch.py:patch_ow_bump_check` rewrites the relocated OW tick's per-slot bump test (`AL6 +0x1BE..+0x1E8`) into `BL c_hook_ow_bump_check(slot, tick_sp)`, keeping the original player-bump rule while accepting pounces from adjacent aggressive chasers (blocked if Repel is active against a lower-level spawn). `patch_ow_spawn_repel` routes the ambient spawner's `EncCtx_Init` call (`AL6 +0x732..+0x73C`) through `c_hook_ow_spawn_enc_init`, clearing Repel bit 2 so overworld spawns continue under Repel while `ow_reaction` (`shared/ow_interact.h`) forces all lower-level spawns to flee. Chase/flee steps run after the OW tick in `c_hook_ow_field_tick`.

If an upstream update ever touches the same byte in `AL[4]`, `AL[5]`, `OV 36`, or `OV 167`, the build **immediately fails with an assertion** naming the exact colliding RAM address.

---

## 2. ARM9 & Overlay Hook Table

All modified ARM9 static sites, autoload hooks, and overlays beyond Collection `r30.1` are declared in `tools/nds/patch_features.py` and verified byte-by-byte across all 344 overlays in `tools/nds/verify_rom.py`:

| Overlay / Region | RAM Address | Hook Type | Feature Suite | Details |
|---|---|---|---|---|
| **ARM9** | `0x0200746C` | 4-byte Thumb stub | **Overwrite Existing Save** | `SaveControl_IsNewGameOverSave` always returns `FALSE` so New Game can save over an existing file (`a/0/0/2[371]` warning updated) |
| **ARM9** | `0x020074A8/4B0` | 4-byte Thumb ptr swaps (×2) | **Save RAM Hygiene** | `Hook_SaveControl_InitNewGame` / `Hook_SaveControl_Erase` zero `B2DEXEXT`, `B2DEXNAV`, and all 6 extended RAM buffers on New Game / Save Erase |
| **ARM9** | `0x0200C858` | 2-byte immediate | **Default QWERTY Keyboard** | `TrainerGameInfo_ClearKeyboardTypes`: initializes saved keyboard slots to `KEYBOARD_TYPE_QWERTY` (`3`) |
| **ARM9** | `0x0200FB70/BB8` | 16-byte entry jumps (×2) | **OW Save Hygiene** | `Hook_ActorSave_Save` / `Hook_ActorSave_Load` exclude transient `0xE000..0xEFFF` Overworld Encounter actors from save/load |
| **ARM9** | `0x020304C2`, `0x02041DB0` | Byte patches (×2) | **Vanilla BW2 Bugfixes** | Clamps `GetFieldPokemonActorLUTIndex` unsigned `0xFFFF → 0`; returns early in `NetState_End` when `_pNetState == NULL` |
| **ARM9** | `0x020308C4` | 4-byte Thumb ptr swap | **3-Difficulty Trainer Overrides** | `Hook_TrainerParty_Difficulty` loads `a/0/9/2[1329]` (`TR3D`) to apply Easy / Normal / Challenge Nature, IV, EV, and Shiny overrides |
| **ARM9** | `0x0202AAEE` | Thumb `BL` | **Quick Throw `Infowin` Integration** | `Hook_Infowin_DrawComm` (`Infowin_DrawTiles` for `IR`/`ONLINE`/`WIRELESS`) yields the unused status-bar center strip to Quick Throw in wild battle root menus and restores it natively on exit |
| **ARM9** | `0x02034F6C`, `0x02044238`, `0x02044260` | 16-byte entry jumps (×3) | **Season Override & Fake RTC (1h Day Cycle)** | `Hook_Season_GetRTC` overrides `RTC_GetCurrentSeason` from EventWork `0x5014`; `Hook_FakeRTC_GetTime` & `Hook_FakeRTC_GetTimeSeconds` compress a full 24h in-game day cycle into 1 real hour when EventWork `0x5015 == 0` (`SELECT` Quick Menu `Day Cycle: 1h / Real`) while leaving dates & daily events untouched |
| **ARM9** | `0x0204AA48/AB16`, `0x0204B10A/13E/1BA/35C/37C`, `0x0204BC0C/C2C` | `ArcTool*` tracking + NCLR / CLACT hooks | **UI Theme & Accent Color** | Central archive-ID tracking, runtime Black 2 / White 2 NCLR remapping, and integer BGR555 8-color accent palette recoloring (`nds/payload/ui_themes.c`) |
| **AL[4]** | `0x021FD250`, `0x021FD76E/7AE`, `0x021FF26A/3DE` | Entry + Thumb `BL` (×4) | **Mega / Regional Pokédex** | `Hook_Dex_GetFormCount`, `Hook_Dex_RegisterForm`, `Hook_Dex_FormMsgId` (self-gated on `a/0/0/2[442]` `str_cnt >= 1401`) |
| **AL[4]** | `0x02215754/7B8` | 16-byte entry jumps (×2) | **Edge EXP Level Caps** | `Hook_EdgeEXP_ClampBattleExp` / `Hook_EdgeEXP_ClampExpAtLevel` cap EXP at `GetExpForLevel(species, form, cap + 1) - 1` |
| **AL[4]** | `0x02215800/894/A00/A7C` | 16-byte entry jumps (×4) | **BW1 Protagonists (Hilbert & Hilda)** | `Hook_Intro_InitSkin`, `Hook_Intro_PickSkin`, `Hook_Skin_Remap32`, `Hook_Skin_Remap8_Read` (`nds/payload/bw1_trainers.c`) — adds New Game BW1/BW2 trainer style picker (`skin = 2` persisted at `0x0220C438`) and remaps all 10 protagonist asset archives at runtime |
| **AL[4]** | `0x02215884` | 4-byte Thumb ptr swap | **White 2 Intro Skin Picker** | Redirects intro trainer skin/style picker `GFL_G3DManagerNewScene` literal pool to `Hook_IntroG3d_NewScene` for White 2 3D UI (`a/1/6/8[33..34, 37..38]`) |
| **AL[6]** | `0x02232088` | 16-byte entry jump | **Options / Battle Info** | `Hook_Collection_GetOptionFlags`: defaults uninitialized saves to `0x1700` (`BATTLE INFO: ON`, `SHINY SPARKLE`, `DEXNAV SHINY: ORAS`, `SHINY ODDS`), masks `COLOR THEME` bits 6..9, clears fast-overworld bit 4, and hard-locks bits 8/9/10 ON |
| **AL[6]** | `0x02233348/360` | 16-byte entry jumps (×2) | **Difficulty / DexNav Caps** | `Hook_Difficulty_GetLevelCap` & `Hook_DexNav_ClampLevel` (auto-detecting Vol. II vs Base via `a/0/2/1`) |
| **AL[6]** | `0x022333EC/644/67C` | 16-byte entry jumps (×3) | **Battle Info HUD** | Replaces Collection `r30.1` gauge update/exit & move effectiveness with always-on 9×9 rounded dual-type badges (VRAM rows 13–15 `0x1A0..0x1FF`) + rounded Gen 5 pills (`nds/payload/battle_info.c`) |
| **AL[6]** | `0x02235BB4` | In-place script patch | **Built-in Nuzlocke** | Skips Nuzlocke's Set battle style intro question (leaving Set battle style governed by Difficulty Mode) |
| **OV 12** | `0x0215C54E`, `0x02168C68` | Thumb `BL` (×2) | **Always-On Quick Save & Capture Swap** | `Hook_EventSave_Update` (always-on direct fast save skipping animation; `Config[0]` bit 13 preserved for DS↔3DS parity) & `Hook_CapSwap_OV12_AfterBattle` (post-capture full-party swap event wrapper) |
| **OV 36** | *(0x196 bytes)* | Byte diff merge | **OST `V26`** | Custom battle music selector (asserted 0 conflicts with Collection `r30.1`) |
| **OV 36** | `0x0217F622` | 2-byte immediate | **DS-Mode Heap Fix** | `movs r1, #0x0f` → `#0x16` (`FieldHeap 0x15` = `R0 - 0x16000`, `-28 KB`), keeping `Heap 1` (`0x195200`) safely above `SubScreen 0x70` (`0xF000`) in 4 MB DS mode |
| **OV 36** | `0x0217FD3C`, `0x0218022C`, `0x021815E6`, `0x021A18CA` | Thumb `BL` (×4) | **Overworld Encounters** | `Hook_OW_MapLoad` (restores wild actors before the field fades in, so they are visible behind a still-open menu), `Hook_OW_FieldInit`, `Hook_OW_FieldTick_Gate` (was `0x01FFFE5C`), and chained `Hook_OW_WildEncounter_Gate` → Collection `r30.1` wild-battle/Nuzlocke hook |
| **OV 36** | `0x02181728`, `0x02181840`, `0x0218251C` | Byte patch + Thumb `BL` (×2) | **`SELECT` Quick Menu & Hidden Grottos** | `0x02181728` bypasses BB2's Auto Run-only ITCM hook so `Hook_PortablePC_CheckSelect` launches script `10091` (Portable PC, Change Season, Day Cycle `1h`/`Real`, Auto Run, optional Wii-unlocked Infinite Repel); `Hook_HiddenGrotto_RespawnChance` guarantees 100% Hidden Grotto respawn every 256 steps |
| **OV 36** | `0x02183AE8`, `0x02188EB4`, `0x021A98E0/8E4` | Thumb `BL` + Byte patches | **Vanilla BW2 Bugfixes** | NULL `framePtr` zero-frame guard, `DeleteAllSubMessageWindow` NOP fix, `FindScriptActor(SCRIPT_ACTOR_SELF)` parent-actor fix |
| **OV 36** | `0x021B4F46`, `0x021B6B22`, `0x021A037C`, `0x021C6D78` | Thumb `BL` (×4) | **UI Theme & Accent Color** | PlaceName banner + text color, X-Menu Pokédex icon & Save Ring accent |
| **OV 79** | `0x021EC6C8` | Thumb `BL` | **Accent Color** | `Hook_CGear_InitBaseGender` sets C-Gear base gender & recolors `sDarkColors` (`0x021ED7F4`) in-place |
| **OV 140** | `0x0219CEC0..0x0219EAF0` (13 sites) + ext `@ 0x0219F314` | Entry + Thumb `BL` + Overlay ext | **Options Menu** | Consolidated Options menu (`nds/overlays/ov140_options.c`, 0 B permanent Main RAM) adding `INSTANT UI`, `FAST BATTLES`, `OVERWORLD ENC.`, `BAG AUTO-SORT`, `UI THEME`, and `< COLOR >` (`COLOR THEME`) cycle button |
| **OV 142** | `0x0219D932`, `0x0219D82C`, `0x0219C4BA`, `0x0219CDEA`, `0x0219CE06` | Immediate + Thumb `BL` (×4) | **Bag Auto-Sort, Fix & Accent Color** | `CellActorUnit_Create` `54 → 60` (Fairy icon overflow fix), Bag gender-accent hook, `Hook_Bag_InitAutoSort` (auto-sorts all 5 pockets on Bag open via `Config[0]` bit 14 default ON), and `Hook_Bag_MenuSort` (remembers per-pocket sort preference in `EventWork 0x50BF` + live `a/0/0/2[64]/[403]` A–Z sort supporting all 1,179+ BB2 items) |
| **OV 144** | `0x0219F5E0` | 2-byte immediate | **Town Map Fix** | `movs r0, #128` (`0x80`) → `movs r0, #192` (`0xC0`) in `CellActorUnit_Create` |
| **OV 145/162/186/187/294** | *(12 BL + 1 data ptr)* | Thumb `BL` + data ptr | **UI Theme, Accent Color & BW1 Intro** | Medal Box rank palette (`OV 145`), Start Menu BGs 3&6 + player name (`OV 162`), Trainer Card display without SaveData mutation (`OV 186`), Medal Info Viewer (`OV 187`), Intro 3D cutscene & 18-entry `Hook_Intro_ScriptTable` (`OV 294 @ 0x021A3064`) |
| **OV 165/166/297** | `0x0219BA16`, `0x0219D040/1C4`, `0x021F4932/C40` | Thumb `BL` (×5) | **Post-Capture Party Swap** | `nds/payload/capture_swap.c` suppresses premature PC transfer message, prompts `"Your party is full! Add <Name> to your party?"` via native `OV 297`, and opens native Party Screen (`OV 165` mode 18 + `OV 207` Summary) for in-place slot swap |
| **OV 166** | `0x0219CE82` | 2-byte immediate | **3D BGs fix** | `movs r2, #1` (`0x1000`) → `movs r2, #2` (`0x2000`) expanding post-battle Heap `0x52` so 84-entry `a/1/5/1[0]` (`0xE70 B`) never OOMs on battle exit |
| **OV 167** | *(19 BLs)* | Relocated diff merge | **Definitive Moves** | 63 extra unique moves (`64` slots over Base `v1.1.0`) battle handlers (19 Thumb BLs relocated to `AL[8]`, 0 conflicts with Collection / Battle Scan / Enemy AI) |
| **OV 167** | `0x02199AD0`, `0x0219BDCE`, `0x021B17C6` | Thumb `BL` (×3) | **Difficulty Rules** | `Hook_Challenge_GetBattleStyle` (Forced Set in Normal/Challenge) & `Hook_Challenge_NoBattleItems` (native `client->noItemFlag` in Trainer battles) |
| **OV 167** | `0x021B371C/3736/4100`, `0x021CEF72`, `0x021CF240` | Thumb `BL` (×5) | **Battle Info, Quick Throw & Scan** | Quick Throw last-ball tracking (`0x5016`) + `X`/touch wild-battle throw (`0x021B371C/3736/4100`), `Hook_BattleInfo_StartTargetSelect` (Double/Triple target pills) & `Hook_BattleScan_GetClientID` |
| **OV 167 / OV 170** | CalcDamage, switch pick, Illusion, choiced-switch, GuessAbility + 10 opcode table ptrs | Thumb entry + ptr | **Boundless Enemy AI** | `nds/payload/battle_ai.c` + `shared/battle_ai_policy.c` on native `a/1/6/9` — full breakdown in [`docs/nds/AI.md`](AI.md) |
| **OV 167** *(Vol. II only)* | Pinch entry, Iron Fist/Regenerator immediates, Trapping/Harvest BLs, 6 ability event-table ptrs | Thumb entry/`BL`/ptr/byte | **Vol. II Ability Rules** | Vol. II installs rebuilt handlers from reserved ARM9 `0x0223F580..0x0223F980`; Vol. I leaves these sites at native Boundless/BW2 targets |
| **OV 168** | `0x021EAE44`, `0x021EBABE/ED0`, `0x021EDAB6`, `0x021EDD70`, `0x021F0F82` | Thumb `BL` (×6) | **Battle Info HUD & Quick Throw** | Caught wild foe `[Ball] [Type] Name` layout, move-name right-clamping, Double/Triple target-select effectiveness pills, ally nickname `-4px` shift & native `Infowin` top status bar Quick Throw render |
| **OV 197** | `0x021BCC24` | 2-byte `nop` | **Vanilla BW2 Bugfix** | `MysteryAlbum_LoadIcon`: passes `NNSG2dPaletteData*` instead of `pRawData` |
| **OV 258** | `0x021998C4` | 2-byte immediate | **Move Relearner Heap Fix** | `MoveTutorProc_Init`: trims `HEAPID_MOVE_TUTOR` from `0x3F800` to `0x28000` so opening `OV 207` Summary to forget a move on a 4-move Pokémon fits inside `Heap 1` (`0x195200`) |
| **OV 280** | `0x021D96F8` | 6-byte Thumb patch | **Default QWERTY Keyboard** | `NameEntry_ProcInit`: opens all non-Game-Sync Name Entry keyboards directly on `KEYBOARD_TYPE_QWERTY` (`3`) |
| **OV 286** | `0x021F4830/BF0`, `0x021F4D5E`, `0x021F6DDB..6E77` | Thumb `BL` (×3) + 13 byte patches | **Battle Bag Capture `%` & Auto-Sort** | `Hook_BattleBag_DrawQty` renders native 4-tier color-coded Gen 5 Capture `%` pills on widened list card (`w=6`) & detail header (`w=10`) BMPWINs; `Hook_BattleBag_AutoSort` auto-sorts Items, Medicine & Berries pockets before populating Battle Bag lists |
| **OV 287** | `0x021F6308/6688`, `0x021F6CF8/8C32/9D10/9D4E/9D76/A170` | Thumb `BL` (×8) | **Battle Summary & Scan** | Pixel-measured word-wrapping for long Gen 6–9 ability/move descriptions + Battle Scan party inspection hooks |
| **OV 296** | `0x0219FAF8` | 4-byte layout patch | **Pokédex Description Box** | Widens Pokédex INFO description `BmpWin[3]` from `x=2, w=28` (`224px`) to `x=1, w=30` (`240px`, symmetric `10px` margins) |
| **OV 298** | 23 Thumb `BL`s + `0x0219FD40` veneer + NavBar patches | Thumb `BL` + veneer + byte patches | **Pokédex 5-Tab Bar & Strategy UI** | Unified bottom bar (`INFO \| AREA \| MOVES \| CRY \| FORMS`, repurposing shortcut square `btn[2]`) + BW2 Summary Screen–styled 2-page `INFO` (`SELECT` toggle) & 4-tab dual-screen `MOVES` (`LVL \| TM \| EGG \| TUT`) + safe unseen-evolution `Hook_Dex_GetDisplayInfo` (`nds/overlays/pokedex_strategy.c`) |
| **OV 299 / OV 304** | 5 + 5 byte patches | Thumb-1 in-place patches | **Drop Unova Dex** | Removes the `[ UNOVA ]` button (text, sprite, touch hitbox, `SELECT` target) from both National List (`OV 299`) and Habitat List (`OV 304`), leaving only `HABITAT` and `NATIONAL` |
| **OV 302** | `0x021ACF1C` + 5 mode patches + `0x021AE5E0` tail | Thumb `BL` + appended code/BSS | **Habitat Default & Zero-Heap Extension** | `Hook_Dex_DefaultHabitat` always defaults Pokédex entry to Habitat Dex (`mode 2`) and redirects all `mode 0` fallbacks to National (`1`); `build/nds/pokedex_ext.bin` + linker-derived BSS live in `OV 302` (**0 B permanent Main RAM & 0 B Heap `0x95` cost**) |
| **`a/2/9/6[58..59]`** | `0x021998C0` / `0x021EA860` | Full `DXNV` & `DXNP` binaries | **Native-BW2 DexNav UI** | Replaces BB2's full-screen DexNav App (`nds/overlays/dexnav_app.c`) & Overworld Radar Panel (`nds/overlays/dexnav_panel.c`) with the game-native BW2 Pokédex Detail + Habitat List + Dowsing Machine CRT UI (backported from 3DS; searches unseen/uncaught species directly, 0 B permanent Main RAM) |

### Wild-Battle Hook Chaining (`OV 36 @ 0x021A18CA`)

Both **Boundless Collection `r30.1`** and **Overworld Encounters** hook `OV 36 @ 0x021A18CA` (`StartWildBattle` @ `0x02168645`):

```text
OV 36 @ 0x021A18CA
  └── BL Hook_OW_WildEncounter_Gate (in AL[7] payload)
        └── Hook_OW_WildEncounter (in AL[7])
              └── literal pool call (remapped from 0x02168644 -> 0x02234201)
                    └── Boundless Collection r30.1 wild-battle/Nuzlocke hook (0x02234200, in AL[6])
                          └── tail-call -> StartWildBattle (0x02168645)
```

This guarantees Overworld Encounters spawns work **and** Boundless Collection's DexNav / Shiny / built-in Nuzlocke wild-battle tracking runs on every encounter.

---

## 3. NitroFS File Ownership Matrix

All modified NitroFS files are strictly disjoint between suites:

| NitroFS Path | Owner | Purpose |
|---|---|---|
| `a/0/8/6`, `a/2/9/6` | **Boundless Collection `r30.1` + Native DexNav** | Speed, Battle Info UI, Static Re-roll, Fly to Landmarks, Poké Ball Changer, built-in Nuzlocke; `a/2/9/6[58..59]` replaced by compiled native-BW2 `DXNV` & `DXNP` binaries |
| `a/0/0/2` (entry `2`) | **Battle Scan** | Adds message `0x6C` (`"That's not your Pokémon!"`) |
| `a/0/0/2` (entries `17, 19, 63, 64, 402, 403`) | **Definitive Moves (`v1.1.0.5`)** | Battle message `[264]`, TM names/descriptions (`TM195–TM199`), 63 extra unique move names/descriptions (`64` filled slots over Base `v1.1.0`) |
| `a/0/0/3[479,173]`, `a/0/5/6[1244,856]` | **`SELECT` Quick Menu & Wii Infinite Repel Unlock** | Appends script `10091` & menu text (Portable PC, persistent Change Season, Fake RTC `Day Cycle: 1h / Real`, Auto Run, optional Infinite Repel `0x5011` gated by `0x5017`) and patches the Aspertia home Wii menu (`a/0/5/6[856]`, `a/0/0/3[173]`) with an `Infinite Repel: OFF/ON` unlock toggle (`0x5017`) |
| `a/0/5/6[1231]` | **Fast Pokémon Center** | Five in-place jump/call detours in the shared Nurse script (script 1, length unchanged): talking to the Nurse heals immediately — skips the greeting variants, Yes/No, Poké Ball hand-off animations, "Thank you for waiting" and the farewell bow; keeps the healing-machine jingle, `PokePartyRecoverAll` (Nuzlocke dead-skip intact), the one-time Pokérus notice and a single "We hope to see you again!" line |
| `a/0/1/6`, `a/0/1/8`, `a/0/2/1`, `a/1/2/4` | **Definitive Moves (`v1.1.0.5`)** | TM compatibility (bytes 40..51 only), retained learnset/egg-move expansions, 64 move records beyond Base `v1.1.0` |
| `a/0/2/4` (`1123..1127`), `a/0/2/5` (`1687`), `a/0/6/5` (`1016, 1018`), `a/2/8/2` (`26, 103`), `a/2/8/3` (`0`) | **Definitive Moves (`v1.1.0.5`)** | TM195–TM199 item data, extended TM96–TM199 table (`TML1`), move animation tables (`SCN1`), Shopping Mall Nine TM marts |
| `a/0/9/1`, `a/0/9/2` | **Clean BB2 `v1.1.0` + `TR3D` Stub** | Restored from clean BB2 `v1.1.0` + appended empty `TR3D` stub at `a/0/9/2[1329]` (populated by Vol. II for all 1,272 trainers × 3 difficulty tiers) |
| `a/1/5/1` (entries `0, 1, 2`) | **3D Backgrounds** | Expands `bgIDs` `22 -> 84`, `modelSets` `48 -> 118`, `pedestalSets` `36 -> 45` |
| `a/1/5/7` (entries `13, 28, 45`) | **Pokédex 5-Tab Bar** | Appends native `32×24` `MOVES` button (`tiles 216..227`, `cell 41/42`, `anim 31/32`) matching `INFO`/`AREA`/`CRY`/`FORMS` |
| `a/1/1/6` (`310..434`), `OV 36`, `OV 146` | **Battle Transitions `V28` (teezgo)** | 125 deduplicated 3D legendary battle intro cut-in assets (35 legendaries: 30 Dragon-slot + 5 Kanto) with `OV 36` dispatcher/timing hooks and `OV 146` pre-flash skip |
| `a/0/0/2` (`54`), `a/0/3/0` (`26..29`), `a/0/3/9` (`98..111`), `a/1/1/6` (`435..438`), `a/1/3/2` (`201..214`), `a/1/6/8` (`35..38`) | **BW1 Protagonists (Hilbert & Hilda)** | Intro BW1/BW2 trainer prompt strings (`[49, 50]`), mini walking sprites, Trainer Card RGCN + 13 rank palettes, Fly 3D BMD0s (shifted past Transitions V28), Xtransceiver portraits + eyes/mouth, and Black 2 / White 2 intro style picker BMD0s |
| `a/1/6/8` (entries `33, 34`) | **White 2 Intro Skin Picker** | Appends White 2 3D UI BMD0 models (`[33]=Boy`, `[34]=Girl`) for the intro trainer skin picker |
| `a/1/6/9` | **Native Enemy AI scripts** | Kept byte-for-byte from the Boundless Collection base; Boundless policy hooks in `nds/payload/battle_ai.c` and `shared/battle_ai_policy.c` supply damage/switch/threat/eligibility on those scripts |
| `a/2/4/7` (fid `594`) | **OST `V26`** | PWT custom music table |
| `swan_sound_data.sdat` (fid `346`) | **OST `V26`** | Rebuilt & deduplicated SDAT sound archive |
| `a/0/0/2`, `a/0/0/3`, `a/0/1/2`, `a/0/1/6`, `a/0/1/8`, `a/0/1/9`, `a/0/2/1`, `a/0/2/4`, `a/0/2/5`, `a/0/5/6`, `a/0/6/5`, `a/0/8/9`, `a/0/9/0`, `a/0/9/1`, `a/0/9/2`, `a/1/2/4`, `a/1/2/6`, `a/1/2/7`, `a/1/6/3`, `a/1/7/6`, `a/2/1/1`, `a/2/5/0`, `a/2/5/3`, `a/2/5/6`, `a/2/5/7`, `a/2/6/1`, `a/2/7/3`, `a/2/8/2`, `a/2/8/3`, `a/2/9/6` | **Vol. II (Optional — 30 NARCs)** | Data-NARC overhaul plus Vol. II-only ability rules (`nds/overlays/unwritten_abilities*.c` in reserved ARM9 `0x0223F580..0x0223F980` with `OV 167` hooks; Vol. I retains native abilities): curated Mega & Regional Pokédex entries (`a/0/0/2[442, 444, 450, 451, 471]`), Gym/League briefings, Challenge offset normalization (`a/0/1/2`), species/forms, learnsets, evolutions, moves, item prices, `TML1` TM96–TM199, ground items/gifts/Mega-Stone scripts, 128 synced Megas (`a/0/6/5[1017]`), trainers + `TR3D` (`a/0/9/2[1329]`), retyped egg moves (`a/1/2/4`), wild encounters, 35 in-game trades, Unova Pokédex Area Map, 6 sanitized Battle Subway/PWT facility NARCs (`7,136` sets), 20 Hidden Grottos, PokéMarts, and Pokédex Habitat List |

---

## 4. ROM Size & TWL Region Relocation

Because the OST SDAT and 3D background models grow the packed NTR filesystem past Boundless Black 2 `v1.1.0`'s original TWL offset (`0x1DB80000`), `tools/nds/build_patch.py` relocates the TWL/DSi region cleanly to `0x1F800000` (`504 MB`, aligned to `0x80000`):

- Relocated `arm9iOff` (`header[0x1C0]`): `0x1DB83000` → **`0x1F803000`** (`TWL_SHIFT_DELTA = +0x01C80000`)
- Final ROM size (`header[0x210]`): `0x1DBEC400` → **`0x1F86C400`** (`504.42 MB < 512 MB` NDS cartridge limit)
- NDS Header CRC16 (`header[0x15E]`): recomputed via Modbus CRC-16 and asserted by `tools/nds/verify_rom.py`.

---

## 5. In-Game Strategy Pokédex Integration (`OV 302` / `OV 298` / `OV 299` / `OV 304` / `OV 296`)

All in-game Strategy Pokédex code, read-only tables, and BSS scratch buffers live strictly inside **Overlay 302** (appended at `0x021AE5E0` with linker-derived `ramSize` and `bssSize`), consuming **0 bytes of permanent Main RAM** and verified disjoint at build & verify time from all co-resident Pokédex overlays (`OV 296`, `297`, `298`, `299`, `304`, `305`):

- **Habitat-First Navigation (`OV 302`, `OV 299`, `OV 304`)**: Removes the Unova Dex mode completely and defaults Pokédex entry to the **Habitat List** (`mode 2`), leaving only `HABITAT` and `NATIONAL` (with `SELECT` toggling cleanly between them).
- **Widened Description Box & Curated Mega/Regional Entries (`OV 296`, `AL[4]`, `a/0/0/2`)**: Widens `OV 296`'s INFO description `BmpWin[3]` (`0x0219FAF8`) from `224px` to **`240px`** (`x=1, w=30`, symmetric `10px` margins) wrapped using exact Gen 5 font glyph widths; self-gated `AL[4]` hooks (`Hook_Dex_GetFormCount`, `Hook_Dex_RegisterForm`, `Hook_Dex_FormMsgId`) surface curated Mega, Primal, Ultra, Gigantamax, and Regional Pokédex entries (`1,308` ROM entries across `a/0/0/2[442, 444, 450, 451, 471]` in Vol. II).
- **Unified Bottom NavBar (`OV 298`, `a/1/5/7`)**: Repurposes shortcut button `btn[2]` into a native `32×24` **`MOVES`** tab (`INFO | AREA | MOVES | CRY | FORMS`), dynamically centered for 3-, 4-, and 5-tab configurations (`nav_recenter_visible_tabs`) with clean tab-fade OAM icon handling. Expands `OV 298`'s `GFL_CLGRP` limits at `0x021ABFEC` (`32/32/16 -> 64/48/32` CGR/PLTT/CELLANIM) so native BW2 Type/Category sprites and double-buffered `OV 296` card updates never exhaust VRAM slots.
- **Live Data-Driven `INFO` (2 Pages via `SELECT`) & `MOVES` (4 Tabs) (`nds/overlays/pokedex_strategy.c`)**:
  - Reads live ROM NARCs (`a/0/1/6` Personal with `B2 01` 16-bit extended abilities, all 67 Special + Driftveil/Lentimas/Humilau/Nacrene Move Tutor bits at `0x38..0x4B`, EV Yield, Wild Held Items, Gender Ratio, Egg Groups, Growth Rate & Base EXP; `a/0/1/8` level-up learnsets; `a/0/1/9` evolutions + Eevee's Water Stone → Vaporeon injection; `a/0/2/1` raw move data preserving `acc == 101` always-hit moves; `a/0/2/5[1687]` `TML1` TM01–TM199 + HM01–HM07; `a/0/6/5[1017]` `SCN1` Mega/Primal/Ultra/G-Max records streamed in 540 B chunks; and `a/1/2/4` form-aware Egg moves via a 50-entry `kEggFormTable` verified against `a/2/9/6[58]`).
  - **`INFO` Page 1 / Page 2 (`SELECT` toggle)**: Page 1 shows Base Stats, Catch Rate, Abilities (`[HA]` micro-tag), Weaknesses (`4x`/`2x` with official BW2 `32×12` Type OAM sprites), and Interactive Evolution Line; Page 2 shows `0x` Immunities and all `¼x`/`½x` Resistances (up to 3 rows for 11-resistance types like Steel/Electric) plus Training & Breeding details (`EV Yield`, `Wild Item`, `Gender`, `Egg Group`, `Growth` & `Base EXP`). Pressing `START` toggles alternate/regional forms live on both pages.
  - **`MOVES` 4-Tab Master–Detail Inspector (`LVL | TM | EGG | TUT`)**: Lists Level-Up, TM/HM, Egg, and Move Tutor moves with official BW2 Category (`a/0/8/2[56..58]`) and Type (`a/0/8/2[34..51]`) OAM sprites, live move descriptions, and exact Tutor city names (`Special Tutor`, `Driftveil`, `Lentimas`, `Humilau`, `Nacrene`) in the top banner.
- **Interactive Evolution Lines, Multi-Branch Browser & Unseen-Tab Safety (`kDexPreEvoTable`, `Hook_Dex_ParamGetSpecies`, `Hook_Dex_GetDisplayInfo`)**:
  - `tools/nds/build_patch.py` builds a 1,600-entry reverse pre-evolution table (`kDexPreEvoTable`) directly from live `a/0/1/6` + `a/0/1/9` and injects it into `OV 302` `.rodata`.
  - On `INFO`, pressing **`A`** jumps directly to the next evolution, Mega/G-Max/Primal form, or pre-evolution — displaying the full native `OV 296` Pokédex entry and Footprint while redrawing the authentic **unlit red hexagon** (`DEX_OV296_DrawBall @ 0x0219EA01`) when uncaught.
  - `Hook_Dex_GetDisplayInfo` wraps all 5 `OV 298` calls to `ZukanSave_GetDisplayInfo` (`INFO`, `AREA`, `CRY` sprite/audio, `FORMS`) so switching to `CRY`, `FORMS`, or `AREA` on an unseen jumped evolution always uses valid `(sex, rare, form)` defaults with zero crashes.
  - For 2-target entries, **`Y`** toggles inline; for multi-branch lines with 3+ targets (e.g., Eevee's 8 Eeveelutions + G-Max, Tyrogue, Applin, Charizard), **`Y`** opens a native scrollable Top-Screen **`EVOLUTIONS`** browser (`D-Pad` scrolls, `A` jumps, `B`/`Y` closes while locking `OV 298` nav buttons `0/7/8`).

---

## 6. Build Contract, Native 3DS Sync & Headless Testing Infrastructure

- **Workspace & Handoff Contract (`tools/workspace.py`, `tools/nds/emit_handoff.py`):** `make nds`, `make release`, and `make handoff` emit `build/handoff.json` containing verified ROM/xdelta paths, SHA-256 hashes, and build metadata consumed directly by the native New 3DS port via `make 3ds-cia` and `make 3ds` (and end-to-end 3DS CIA + browser VCDIFF patcher builds via `make release-web` / `tools/release_cia.py`). Run `make doctor` (`tools/doctor.py`) to check toolchain, vanilla ROMs, libretro core, handoff status, and 3DS build readiness.
- **Declarative Headless NDS Harness (`tools/nds/nds_harness.py`, `tools/nds/headless_nds.py`, `tests/replays/scenarios.json`):** Runs `melondsds_libretro.dylib` strictly in-process in 4 MB DS mode with per-PID temp directories under `build/headless_tmp/`, zero GUI windows, zero host input injection, shared 1 MiB Boundless saves, ROM-SHA-cached boot savestates (~12 s fresh → ~3 s cached), Save Factory / Settings Registry conditioning, and labeled `sheet.png` contact sheets (`make test-nds`).
- **Parallel Battle Lab (`tools/nds/battle_lab.py`, `tests/replays/battle_cases.json`):** Runs parallel headless battle regressions across CPU cores (`ProcessPoolExecutor`) using ROM-SHA-cached Turn-1 battle savestates, live `BattleMon` Main RAM patching, dynamic `OV 167` `BattleEventItem` ability & held-item handler hot-swapping, and structured turn-by-turn damage/status/stage/PP telemetry (`make test-battles`).

---

## 7. Two-Layer Modularity & Mode Discipline

- **Vol. I (`build/nds/bb2_vol1.nds`)** owns all engine, QoL, visual, audio, and built-in opt-in Nuzlocke Challenge changes while preserving Base BB2 `v1.1.0` moves, TMs, learnsets, egg moves, TM compatibility, level caps (no Edge EXP), and abilities verbatim (with zero EV/IV editor, zero Pokémon Center NPCs, zero overworld catching, zero Level Cap row in Options).
- **Vol. II (`build/nds/unwritten_base.nds`)** stacks cleanly on top of Vol. I via Definitive Edition `v1.1.0.5` moves/TM195–199 (populating the reserved `AL[8]` slot + `AL[4]`/`AL[5]`/`OV 167` hooks), 30 data NARCs, and the reserved Vol. II-only ability payload slot (`0x0223F380..0x0223F980` with `OV 167` hooks), keeping all gameplay/move/balance rules cleanly decoupled from Vol. I engine hooks.
- **Unwritten** adds no NDS layer. It packs the Vol. II ROM for New 3DS ([docs/unwritten](../unwritten/README.md)), so NitroFS changes here reach it while ARM9 and overlay changes need their native port.
