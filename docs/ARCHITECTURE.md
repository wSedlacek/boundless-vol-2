# Architecture & Memory Map

This document details how all seven feature suites coexist inside **Boundless Black 2 `v1.0.10`** with zero byte conflicts across ARM9, overlays, NitroFS, and NDS RAM.

---

## 1. ARM9 9-Segment Autoload Layout (Layer 1 Base)

`tools/build_patch.py` starts from Boundless Black 2 `v1.0.10` patched with **Boundless Collection `r26`** (with Nuzlocke hooks stripped into optional Layer 2b `boundless-black2-nuzlocke.xdelta`), decompresses ARM9 (`comp_end = 0`), merges **OST `V24+`**, **Definitive Edition moves/TMs**, and **Overworld Encounters** into `AL[4]` / `AL[5]`, places relocated Definitive move handlers inside Nuzlocke's freed `AL[6]` hole (`0x02235080..0x02235F20`), and appends two autoload segments (`AL[7]`, `AL[8]`):

| Segment | RAM Start | RAM End | Code/Data Size | BSS Size | Owner / Contents |
|---|---|---|---|---|---|
| `AL[0]` | `0x01FF8000` | `0x01FF93A0` | `0x0013A0` | `0x0000` | Vanilla / BB2 ITCM (`sinit=0x01FF8000`) |
| `AL[1]` | `0x02FE0000` | `0x02FE00C0` | `0x0000A0` | `0x0020` | Vanilla / BB2 DTCM (`sinit=0x02FE0000`) |
| `AL[2]` | `0x02400000` | `0x02400020` | `0x000020` | `0x0000` | Vanilla / BB2 (`sinit=0x02400000`) |
| `AL[3]` | `0x06898000` | `0x06898020` | `0x000020` | `0x0000` | Vanilla / BB2 (`sinit=0x06898000`) |
| `AL[4]` | `0x021FD080` | `0x02220B48` | `0x023AC8` | `0x0000` | BB2 `v1.0.10` + **Collection `r26`** (6 sites) + **OST `V24`** (68 in-place bytes + `+0x30C` tail `0x0222083C..0x02220B48`) + **Definitive moves/TM120–125** (239 in-place bytes, 6 remapped ptrs) + **OW sprite hook** (`0x0220DD76`) |
| `AL[5]` | `0x01FF93A0` | `0x01FFFDA0` | `0x006A00` | `0x0000` | Vanilla / BB2 ITCM extension + **Definitive moves** (43 bytes, 6 remapped ptrs, 3 remapped BLs) |
| `AL[6]` | `0x02232080` | `0x02236220` | `0x0041A0` | `0x0000` | **Boundless Collection `r26`** (Nuzlocke stripped into Layer 2b; `Hook_Collection_GetOptionFlags` at `0x02232088` defaults uninitialized saves to `0x1700` Battle Info ON + Shiny Sparkle + ORAS DexNav Shiny, masks off `COLOR THEME` bits 6..9, and hard-locks bits 8/9/10 ON; Battle Info entry hooks redirected to `src/battle_info.c`, freed Battle Info BSS `0x02236064..0x02236200` reused by `Bb2TypeIconOverlay`, Battle Bag Catch `%` at `0x02233674` preserved) + relocated **Definitive moves/TM120–125** in freed hole (`0x02235080..0x02235F20`) + **`3D BACKDROPS`** Options strings |
| `AL[7]` | `0x02236480` | `0x0223F880` | `0x0086C0` | `0x0D40` | Compiled `build/payload.bin` (`28,984 B` / `32,896 B` slot: Battle Scan, 3D BGs + toggle, `SELECT` Quick Menu + persistent Season override `Hook_Season_GetRTC`, OW `0xE000` transient actor save/load exclusion, New Game/Save Erase `B2DEXEXT`/`B2DEXNAV` RAM reset, OV 287 Battle Party Summary word-wrapping, vanilla BW2 stability hooks, Edge EXP + Difficulty Caps, 11 deterministic ability hooks, Battle Info HUD Redesign + Target-Select pills, Enemy AI, `src/qol_themes.c` Quick Menu / Quick Save / UI Theme / 8-Color Accent Theme) + Relocated **OW `AL7`** (`0x0223E500`, `0x640 B`) + **OW `BSS`** (`0x0223EB40`, `0xD40 B`) |
| `AL[8]` | `0x02220B50` | `0x02221910` | `0x000DC0` | `0x0000` | Relocated **OW `AL6`** (`0xDB4 B`, padded to `0xDC0 B`) tucked into the unused gap between OST `AL[4]` end (`0x02220B48`) and BB2's `0x02221C80` buffer |

### Main RAM Heap & ArenaLo Budget

- **`ArenaLo` (`0x0207B3F0`):** `0x02236480` (Collection) → **`0x0223F900`** (Layer 1 Base) / **`0x02240800`** (+Layer 2b Nuzlocke).
- **NDS Heap 1 (`0x0208EE70`):** **`0x00197E00`** (Layer 1 Base) / **`0x00196E00`** (+Layer 2b Nuzlocke) — `>34 KB` below `0x023E0000` (`ArenaLo + 0x6000 + Heap1 <= 0x023DE000` verified).

### `AL[4]` Disjointness Verification

`tools/build_patch.py` and `tools/verify_rom.py` enforce byte-level disjointness inside `AL[4]`:
- **Collection `r26`:** 6 sites (`0x0221402A`, `0x0221405A`, `0x022148AC`, `0x022148EC`, `0x02214912`, `0x022154BC`)
- **OST `V24`:** 68 in-place bytes in `0x02215E9E..0x022182CB` + appended tail `0x0222083C..0x02220B48`
- **Overworld Encounters:** 4-byte Thumb `BL` at `0x0220DD76` (`0x0220EF18` → `Hook_OW_SpriteHook` @ `0x02220B50`)

If an upstream update ever touches the same byte in `AL[4]` or `OV 36`, the build **immediately fails with an assertion** naming the exact colliding RAM address.

---

## 2. ARM9 & Overlay Hook Table

All modified ARM9 static sites and overlays beyond Collection `r26` are verified byte-by-byte across all 344 overlays in `tools/verify_rom.py`:

| Overlay / Region | RAM Address | Hook Type | Feature Suite | Details |
|---|---|---|---|---|
| **ARM9** | `0x020074A8/4B0` | 4-byte Thumb ptr swaps (×2) | **Save RAM Hygiene** | `Hook_SaveControl_InitNewGame` / `Hook_SaveControl_Erase` zero `B2DEXEXT`, `B2DEXNAV`, and all 6 extended RAM buffers on New Game / Save Erase |
| **ARM9** | `0x020304C2`, `0x02041DB0` | Byte patches (×2) | **Vanilla BW2 Bugfixes** | Clamps `GetFieldPokemonActorLUTIndex` unsigned `0xFFFF → 0`; returns early in `NetState_End` when `_pNetState == NULL` |
| **ARM9** | `0x0204AA48/AB16`, `0x0204B10A/13E/1BA/35C/37C`, `0x0204BC0C/C2C` | `ArcTool*` tracking + NCLR / CLACT hooks | **UI Theme & Accent Color** | Central archive-ID tracking, runtime Black 2 / White 2 NCLR remapping, and integer BGR555 8-color accent palette recoloring (`src/qol_themes.c`) |
| **OV 12** | `0x0215A838`, `0x0215C54E` | Callback ptr + Thumb `BL` | **Quick Menu & Quick Save** | `Hook_EventFieldMenu_Callback` (Quick Menu suspend/restore) & `Hook_EventSave_Update` (direct fast save skipping animation) |
| **OV 35** | `0x0217E85E` | Thumb `BL` | **Quick Field Menu** | `Hook_QuickMenu_LoadZoneSetSubscreen` defaults field subscreen to persistent touch Quick Menu |
| **OV 36** | *(0x196 bytes)* | Byte diff merge | **OST `V24`** | Custom battle music selector (asserted 0 conflicts with Collection `r26`) |
| **OV 36** | `0x021817F0..0x0219FD1A` (11 sites) | Thumb `BL` | **Quick Field Menu** | Persistent touch-only field X-Menu keeping D-Pad/A/B active (`src/qol_themes.c`) |
| **OV 36** | `0x02183AE8`, `0x02188EB4`, `0x021A98E0/8E4` | Thumb `BL` + Byte patches | **Vanilla BW2 Bugfixes** | NULL `framePtr` zero-frame guard, `DeleteAllSubMessageWindow` NOP fix, `FindScriptActor(SCRIPT_ACTOR_SELF)` parent-actor fix |
| **OV 36** | `0x021B4F46`, `0x021B6B22`, `0x021A037C`, `0x021C6D78` | Thumb `BL` (×4) | **UI Theme & Accent Color** | PlaceName banner + text color, X-Menu Pokédex icon & Save Ring accent |
| **OV 36** | `0x021A1B08` | Thumb `BL` | **3D BGs** | `Hook_3DBG_SaveBtlFieldStatus` (was `0x020173AC`) |
| **OV 36** | `0x021A1DF6` | Thumb `BL` | **3D BGs** | `Hook_3DBG_SetTrainerLocal` (was `0x020307FC`) |
| **OV 36** | `0x0217F622` | 2-byte immediate | **DS-Mode Heap Fix** | `movs r1, #0x0F` → `movs r1, #0x16` (trims `FieldHeap 0x15` by 28 KB so `SubScreen 0x70` never OOMs in 4 MB DS mode) |
| **OV 36** | `0x0218022C` | Thumb `BL` | **Overworld Encounters** | `Hook_OW_FieldInit` (was `0x021A1690`) |
| **OV 36** | `0x021815E6` | Thumb `BL` | **Overworld Encounters** | `Hook_OW_FieldTick_Gate` (was `0x01FFFC34`) |
| **OV 36** | `0x021A18CA` | Chained Thumb `BL` | **OW + Collection** | `Hook_OW_WildEncounter_Gate` → `Hook_OW_WildEncounter` (`0x022214E0`) → Collection wild-battle hook (`0x02234195`) → vanilla `StartWildBattle` (`0x02168645`) |
| **OV 79** | `0x021EC6C8` | Thumb `BL` | **Accent Color** | `Hook_CGear_InitBaseGender` sets C-Gear base gender & recolors `sDarkColors` (`0x021ED7F4`) in-place |
| **OV 140** | `0x0219CEC0..0x0219EAF0` (16 sites) | Entry + Thumb `BL` | **Options Menu** | Consolidated Options menu adding `INSTANT UI`, `OVERWORLD ENC.`, `QUICK MENU`, `QUICK SAVE`, `UI THEME`, and `< COLOR >` (`COLOR THEME`) cycle button |
| **OV 142** | `0x0219D932`, `0x0219D82C` | Immediate + Thumb `BL` | **Bag Fix & Accent Color** | `CellActorUnit_Create` `54 → 60` (Fairy icon overflow fix) + Bag gender-accent hook (with `0x20`-byte slot-0 filter on file 8) |
| **OV 144** | `0x0219F5E0` | 2-byte immediate | **Town Map Fix** | `movs r0, #128` (`0x80`) → `movs r0, #192` (`0xC0`) in `CellActorUnit_Create` |
| **OV 145/162/186/187/294** | *(12 sites)* | Thumb `BL` | **UI Theme & Accent Color** | Medal Box rank palette (`OV 145`), Start Menu BGs 3&6 + player name (`OV 162`), Trainer Card display without SaveData mutation (`OV 186`), Medal Info Viewer (`OV 187`), Intro 3D cutscene (`OV 294`) |
| **OV 166** | `0x0219CE82` | 2-byte immediate | **3D BGs fix** | `movs r2, #1` (`0x1000`) → `movs r2, #2` (`0x2000`) expanding post-battle Heap `0x52` so 84-entry `a/1/5/1[0]` (`0xE70 B`) never OOMs on battle exit |
| **OV 197** | `0x021BCC24` | 2-byte `nop` | **Vanilla BW2 Bugfix** | `MysteryAlbum_LoadIcon`: passes `NNSG2dPaletteData*` instead of `pRawData` |
| **ARM9** | `0x0200FB70/BB8` | 16-byte entry jumps (×2) | **OW Save Hygiene** | `Hook_ActorSave_Save` / `Hook_ActorSave_Load` exclude transient `0xE000..0xEFFF` Overworld Encounter actors from save/load |
| **OV 167** | `0x021CEF72` | Thumb `BL` | **Battle Info HUD** | `Hook_BattleInfo_StartTargetSelect` captures selected move ID for Double/Triple target-select effectiveness pills |
| **OV 168** | `0x021F0F82` | Thumb `BL` | **Battle Info HUD** | `Hook_BattleInfo_GaugeDrawName` (caught wild foe `[Ball] [Type] Name` `xText=12` clamping + `nameLeftX[8]` tracking) |
| **OV 168** | `0x021EDAB6` | Thumb `BL` | **Battle Info HUD** | `Hook_BattleInfo_PrintMoveName` (right-clamps long move names against rounded effectiveness pills) |
| **OV 168** | `0x021EAE44` | Thumb `BL` | **Battle Info HUD** | `Hook_BattleInfo_DrawTargetPanels` draws rounded Gen 5 effectiveness pills on active Double/Triple target panels |
| **OV 168** | `0x021EDD70` | Thumb `BL` | **Battle Info HUD** | `Hook_BattleInfo_PrintTargetName` shifts ally target-panel nicknames up 4 px when a pill is drawn |
| **AL[6]** | `0x02232088` | 16-byte entry jump | **Options / Battle Info** | `Hook_Collection_GetOptionFlags`: defaults uninitialized saves to `0x1200` (`BATTLE INFO: ON`, `DEXNAV SHINY: ORAS`) and hard-locks bit 9 (`ORAS`) ON across all saves; paired with OV 140 consolidated Options menu (`INSTANT UI` combining bits 0..5, `DEXNAV SHINY` removed, `OVERWORLD ENC.` added) |
| **AL[6]** | `0x022331BC/474/4B4` | 16-byte entry jumps (×3) | **Battle Info HUD** | Replaces Collection `r26` gauge update/exit & move effectiveness with always-on 9×9 rounded dual-type badges (VRAM rows 13–15 `0x1A0..0x1FF`) + rounded Gen 5 pills (`src/battle_info.c`) |
| **`a/2/9/6[58..59]`** | `0x021998C0` / `0x021EA860` | Full `DXNV` & `DXNP` binaries | **Native-BW2 DexNav UI** | Replaces BB2's full-screen DexNav App (`src/dexnav_app.c`) & Overworld Radar Panel (`src/dexnav_panel.c`) with the game-native BW2 Pokédex Detail + Habitat List + Dowsing Machine CRT UI (backported from 3DS; searches unseen/uncaught species directly, 0 B permanent Main RAM) |
| **OV 167** | *(543 bytes, 33 BLs)* | Relocated diff merge | **Definitive Moves** | 142 added move battle handlers (33 Thumb BLs relocated to `AL[9]`, 0 conflicts with Collection / Battle Scan / Enemy AI) |
| **OV 167** | `0x021CF240` | Thumb `BL` | **Battle Scan** | `Hook_BattleScan_GetClientID` (was `0x021B9174`) |
| **OV 167** | `0x0219D604` | 16-byte entry jump | **Enemy AI** | `Hook_AI_InitIllusionDisguise` |
| **OV 167** | `0x021AB954` | 16-byte entry jump | **Enemy AI** | `Hook_AI_CalcDamage` |
| **OV 167** | `0x021B51AC` | 16-byte entry jump | **Enemy AI** | `Hook_AI_ShouldSwitchIfChoiced` |
| **OV 167** | `0x021B5C4C` | 16-byte entry jump | **Enemy AI** | `Hook_AI_PickBestMonToSwitchInto` |
| **OV 170** | `0x02181920` | 16-byte entry jump | **Enemy AI** | `Hook_AI_GuessAbility` |
| **OV 170** | `0x02181CB4 + 4*op` | 9 opcode table ptrs | **Enemy AI** | Opcodes `44, 46, 66, 68, 89, 94, 96, 100, 105` |
| **OV 287** | `0x021F6308`, `0x021F6688` | Thumb `BL` (×2) | **Battle Summary Wrap** | `Hook_OV287_LoadWrapAbilityDesc` / `Hook_OV287_LoadWrapMoveDesc` pixel-measure & word-wrap long Gen 6–9 ability/move descriptions |
| **OV 287** | `0x021F9D10/D4E/D76` | Thumb `BL` (×3) | **Battle Scan** | `Hook_BattleScan_InitSlot` (was `0x021F9AE0`) |
| **OV 287** | `0x021F6CF8/A170` | Thumb `BL` (×2) | **Battle Scan** | `Hook_BattleScan_CheckCanSwitch` (was `0x021FA0E0`) |
| **OV 287** | `0x021F8C32` | Thumb `BL` | **Battle Scan** | `Hook_BattleScan_FormatSwitchError` (was `0x021FA158`) |

### Wild-Battle Hook Chaining (`OV 36 @ 0x021A18CA`)

Both **Boundless Collection** and **Overworld Encounters** hook `OV 36 @ 0x021A18CA` (`StartWildBattle` @ `0x02168645`):

```text
OV 36 @ 0x021A18CA
  └── BL Hook_OW_WildEncounter (0x022214E0, in AL[8])
        └── literal pool call (remapped from 0x02168645 -> 0x02234195)
              └── Boundless Collection wild-battle hook (0x02234194, in AL[6])
                    └── tail-call -> StartWildBattle (0x02168645)
```

This guarantees Overworld Encounters spawns work **and** Boundless Collection's DexNav / Shiny / Nuzlocke wild-battle tracking runs on every encounter.

---

## 3. NitroFS File Ownership Matrix

All modified NitroFS files are strictly disjoint between suites:

| NitroFS Path | Owner | Purpose |
|---|---|---|
| `a/0/8/6`, `a/2/9/6` | **Boundless Collection `r26`** | Speed, Battle Info UI, DexNav, Nuzlocke |
| `a/0/0/2` (entry `2`) | **Battle Scan** | Adds message `0x6C` (`"That's not your Pokémon!"`) |
| `a/0/0/2` (entries `17, 19, 63, 64, 402, 403`) | **Definitive Moves** | Battle message `[264]`, TM120–TM125 names/descriptions, 143 move names/descriptions |
| `a/0/1/6`, `a/0/1/8`, `a/0/2/1`, `a/1/2/4` | **Definitive Moves** | TM compatibility (bytes 40..51 only), 1,193 level-up learnsets, 143 move records, 729 egg-move lists |
| `a/0/2/4` (`1048..1053`), `a/0/2/5` (`1535`), `a/0/6/5` (`844`), `a/2/8/2` (`24`), `a/2/8/3` (`0`) | **Definitive Moves** | TM120–TM125 item data, extended TM table, move animation table (`SCN1`), TM mart inventory |
| `a/0/9/1`, `a/0/9/2` | **Clean BB2 `v1.0.10`** | Restored from clean BB2 so Collection's `modern-moves` Showdown stopgap does not override trainer teams |
| `a/0/1/1` (entries `593..889`) | **3D Backgrounds** | Appends 297 Cascade White 3D background model/texture files (`+20` index shift) |
| `a/1/5/1` (entries `0, 1, 2`) | **3D Backgrounds** | Expands `bgIDs` `22 -> 84`, `modelSets` `48 -> 118`, `pedestalSets` `36 -> 45` |
| `a/1/6/9` (entries `0, 1, 2, 3, 7`) | **Enemy AI** | Cascade White Battle AI bytecode scripts with CFG-traversed move/ability/item ID remapping to BB2 |
| `a/2/4/7` (fid `594`) | **OST `V24`** | PWT custom music table |
| `a/0/0/2` (entry `375`) | **Deterministic Abilities** | Updates 14 in-game ability descriptions matching `src/ability_modernization.c` |
| `a/0/0/3`, `a/0/1/6`, `a/0/1/8`, `a/0/1/9`, `a/0/2/1`, `a/0/5/6`, `a/0/9/1`, `a/0/9/2`, `a/1/2/7`, `a/2/8/2`, `a/2/8/3` | **Layer 2a Optional Redux** | Pure data-NARC overhaul (ZERO ARM9/overlay edits): Gym Guide dialogue briefings, species/forms, learnsets, evolutions, moves, overworld ground items, trainers, wild encounters, PokéMarts |
| `swan_sound_data.sdat` (fid `346`) | **OST `V24+`** | Rebuilt & deduplicated SDAT sound archive (`n=6227`) |

---

## 4. ROM Size & TWL Region Relocation

Because the OST SDAT and 3D background models grow the packed NTR filesystem past Boundless Black 2's original TWL offset (`0x1DB00000`), `tools/build_patch.py` relocates the TWL/DSi region cleanly to `0x1F800000` (`504 MB`, aligned to `0x80000`):

- Packed NTR end (`header[0x80]`): `0x1E466068` (`484.4 MB <= 0x1F800000`, `~19.6 MB` headroom)
- Relocated `arm9iOff` (`header[0x1C0]`): `0x1F803000` (`TWL_SHIFT_DELTA = +0x01D00000`)
- Final ROM size (`header[0x210]`): `0x1F86C400` (`504.42 MB < 512 MB` NDS cartridge limit)
- NDS Header CRC16 (`header[0x15E]`): recomputed via Modbus CRC-16 and asserted by `tools/verify_rom.py`.
