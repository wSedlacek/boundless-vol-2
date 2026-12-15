#!/usr/bin/env python3
"""
Builds a Boundless Black 2 v1.0.10 ROM enhanced with seven feature suites:
  1. Boundless Black 2 Extra Collection r26 (Speed 2x/3x/5x, Shiny Sparkle, DexNav touch/ORAS/cap/hunt,
     Battle Info type icons & catch rate, Level Cap toggle, HM Relearner, Shiny Escape, Nuzlocke)
  2. Boundless Black 2 Definitive Edition — Moves Only (142 added moves + battle handlers in OV 167/AL4/AL5/AL9,
     move animations, 1,193 updated level-up learnsets, 729 egg move lists, and TM120-TM125; excludes 3D backdrops,
     stylist, EV/IV editor, and overworld catching)
  3. Complete Trainers & Legendary OST Patch (V24)
  4. Battle Scan (hold L1/R1 when opening Pokémon/Summary in battle to inspect enemy teams)
  5. 3D Animated Battle Backgrounds (all Unova locations up through Clay split)
  6. Enemy Battle AI Overhaul (A2_AIChanges.dll + remapped a/1/6/9 Battle AI scripts)
  7. Overworld Encounters (ported & relocated cleanly from BB2 v1.0.9 Overworld Encounters BPS,
     chained cleanly with Boundless Collection's wild-battle hook @ 0x02234194)
"""
import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import ndspy.rom
import ndspy.narc

OST_HTML_PATH = 'patches/upstream/bb2-ost-patch/index.html'
COL_XDELTA_PATH = 'patches/upstream/bb2-patch-collection/patches/v1.1.0/BoundlessCollection-v1.1.0-r27-all-in-one.xdelta'
COL_BASE_ROM_PATH = 'build/bb2_v110_collection.nds'
NUZ_XDELTA_PATH = 'patches/upstream/bb2-patch-collection/patches/v1.1.0/BoundlessCollection-v1.1.0-r27-only-nuzlocke.xdelta'
NUZ_BASE_ROM_PATH = 'build/bb2_v110_nuzlocke.nds'
DEF_BPS_PATH = 'patches/upstream/bb2-definitive-edition/assets/definitive-v1.1.0.5.bps'
DEF_BASE_ROM_PATH = 'build/bb2_v110_definitive.nds'
DEF_EXPECTED_ROM_SHA256 = '2c3eb84b9dac6bbf91be703f2055f5b234d55f6cdbef7b9535363255370c6a71'

COL_AL6_ADDR = 0x02232080
COL_AL6_SIZE = 0x00004180
COL_ARENALO_ORIG = 0x02236480
COL_WILD_BATTLE_HOOK = 0x02234184  # Collection r27's OV 36 @ 0x021A18CA wild-battle/Nuzlocke hook -> 0x02168645
CLEAN_WILD_BATTLE_FN = 0x02168644  # Clean BB2 OV 36 @ 0x021A18CA wild-battle target (no Nuzlocke)

# Nuzlocke isolation constants (stripped in Layer 1 Base; kept in Layer 2b Optional Nuzlocke)
NUZ_ARM9_STATIC_REVERTS = (
    (0x0201DD9C, 4),  # nuzlocke-recalc-hp
    (0x02020EC8, 8),  # nuzlocke-recover
)
NUZ_AL4_REVERT_ADDR = 0x02216370  # 1 B: 0x0F -> 0x06
NUZ_STRIP_OVS = (12, 162, 165, 166, 167, 207, 286, 294, 295, 297)
NUZ_AL6_DEAD_CODE_LO   = 0x02233A30
NUZ_AL6_DEAD_CODE_HI   = 0x02234420
NUZ_AL6_DEAD_RODATA_LO = 0x02235044
NUZ_AL6_DEAD_RODATA_HI = 0x02236014

PAYLOAD_ADDR = 0x02236480          # Autoload[7] right above Collection's AL[6] + BSS (0x02232080..0x02236480)
ARENALO_ARM9_ADDR = 0x0207B3F0
NDS_HEAP1_SIZE_ADDR = 0x0208EE70
NDS_HEAP1_COL_SIZE  = 0x001A1E00   # Collection's Heap 1 size (-8 KB from vanilla 0x1A3E00)
NDS_HEAP1_BASE_SIZE = 0x00196A00   # Layer 1 Base (-53 KB from vanilla; ArenaLo 0x02241400 + 0x6000 + Heap1 = 0x023DDE00 <= 0x023DE000)
NDS_HEAP1_NUZ_SIZE  = 0x00196A00   # Layer 1 Base + Layer 2b Nuzlocke (-53 KB from vanilla; safely below 0x023E0000)
NDS_HEAP1_NEW_SIZE  = NDS_HEAP1_BASE_SIZE
OV166_HEAP52_MOV_ADDR = 0x0219CE82 # movs r2, #1 (0x1000) -> movs r2, #2 (0x2000) for expanded a/1/5/1[0] (0xE70 B)
OV170_OPCODE_TABLE_ADDR = 0x02181CB4

# Relocated Overworld Encounters layout (all inside Autoload[7] above payload.bin, zero conflict with BB2 v1.1.0 + OST AL[4]!):
# - payload.bin: 0x02236480..0x0223DC00 (30,592 B max)
# - OW AL6 (0x0DB4 B): 0x0223DC00..0x0223E9B4
# - OW AL7 (0x0640 B): 0x0223EA00..0x0223F040
# - OW BSS (0x0D40 B): 0x0223F040..0x0223FD80 via Autoload[7].bss!
OW_OLD_AL6_BASE = 0x0221F414
OW_AL6_SIZE     = 0x00000DB4
OW_OLD_AL7_BASE = 0x02221040
OW_AL7_SIZE     = 0x00000640
OW_OLD_BSS_BASE = 0x02220300
OW_BSS_SIZE     = 0x00000D40

OW_NEW_AL6_BASE = 0x0223DC00  # appended inside Autoload[7] after payload.bin (0x02236480..0x0223DC00 = 30,592 B)
OW_NEW_AL7_BASE = 0x0223EA00  # right after OW AL6 (0x0223DC00 + 0x0DB4, aligned to 0x20)
OW_NEW_BSS_BASE = 0x0223F040  # right after OW AL7 (0x0223EA00 + 0x0640), zeroed by do_autoload via Autoload[7].bss!

# Relocated Definitive Edition v1.1.0.5 Moves + TM96-TM199 Table layout (0x11F0 B, 6 self-contained blobs in Autoload[8]):
DEF_MOVES_BASE_IN_AL6 = 0x0223FE00
DEF_MOVES_BASE_AL9    = 0x0223FE00
DEF_MOVES_TOTAL_SIZE  = 0x000011F0
DEF_MOVES_BSS_SIZE    = 0x00000340  # DEF_AL13_TMTBL trailing BSS (0x02240BE8..0x02240F28)
DEF_MOVES_BASE        = DEF_MOVES_BASE_AL9
# (name, def_seg_idx, src_off_in_seg, old_base, size, rel_off, code_start_rel, code_end_rel, exp_bls, exp_ptrs)
DEF_MOVE_BLOBS = (
    ('DEF_AL4_TAIL',   12, 0x00000, 0x02235340, 0x007C, 0x0000, 0x0000, 0x007C,  0, 0),
    ('DEF_AL9_ALL',     9, 0x00000, 0x022353C4, 0x0324, 0x0080, 0x0210, 0x0324,  0, 0),
    ('DEF_AL10_MOVES', 10, 0x001F0, 0x022358F4, 0x0210, 0x03B0, 0x0000, 0x0210,  2, 0),
    ('DEF_AL7_MOVES',   7, 0x006E0, 0x02236224, 0x0558, 0x05C0, 0x0000, 0x0480, 44, 0),
    ('DEF_AL8_MOVES',   8, 0x01380, 0x02233400, 0x0380, 0x0B20, 0x0000, 0x0340, 28, 1),
    ('DEF_AL13_TMTBL', 13, 0x00000, 0x02236B80, 0x0348, 0x0EA0, 0x0000, 0x0000,  0, 0),
)
DEF_MOVES_END = DEF_MOVES_BASE_AL9 + DEF_MOVES_TOTAL_SIZE  # 0x02240BF0
DEF_CUSTOM_RAM_LO = 0x02232080
DEF_CUSTOM_RAM_HI = 0x02237210
DEF_002_MOVE_INDICES = (17, 19, 63, 64, 402, 403)
DEF_024_TM_INDICES = (1123, 1124, 1125, 1126, 1127)

# Relocated TWL/DSi region offset (shifted cleanly past our packed NTR data, still < 512 MB!)
TWL_ORIG_ARM9I_OFF = 0x1DB83000
TWL_ORIG_TOTAL_END = 0x1DBEC400
TWL_NEW_BASE       = 0x1F800000  # 504 MB (multiple of 0x80000); TWL end = 0x1F86C400 = 504.42 MB < 512 MB
TWL_SHIFT_DELTA    = TWL_NEW_BASE - 0x1DB80000  # +0x01C80000

# Verified BB2 v1.0.9 -> v1.1.0 Autoload[4] + ITCM symbol relocations + Collection r27 wild-battle chain
OW_AL4_V9_TO_V10 = {
    0x01FFFC34: 0x01FFFE5C,  # v1.0.9 -> v1.1.0 ITCM FieldTick trampoline called by OW_FieldTick
    0x0220D384: 0x0220E044,  # BL target inside AL6 (+0xCC0)
    0x0220E918: 0x0220F62C,  # literal pool fn ptr (+0xD14)
    0x0220EA94: 0x0220F7A8,  # literal pool data table (+0xD14)
    0x02215EBC: 0x022174F4,  # literal pool fn ptr (+0x1638)
    0x01FFFC34: 0x01FFFE5C,  # ITCM original FieldTick fn (+0x228 in BB2 v1.1.0)
    0x02168644: COL_WILD_BATTLE_HOOK,  # Chain OW StartWildBattle -> Collection wild-battle hook -> 0x02168645!
}
OW_AL4_HOOK_ADDR = 0x0220E48A       # v1.1.0 equivalent of v1.0.9 0x0220D776
OW_AL4_HOOK_ORIG = 0x0220F62C       # original BL target at 0x0220E48A in v1.1.0

# 4-byte Thumb BL hook sites (Battle Scan + 3D Animated Backgrounds + Overworld Encounters + OV 140 Options)
HOOK_SITES = [
    # (overlay_id, ram_addr, symbol_name, expected_orig_target)
    (167, 0x021CF240, 'Hook_BattleScan_GetClientID',       0x021B9174),
    (287, 0x021F9D10, 'Hook_BattleScan_InitSlot',          0x021F9AE0),
    (287, 0x021F9D4E, 'Hook_BattleScan_InitSlot',          0x021F9AE0),
    (287, 0x021F9D76, 'Hook_BattleScan_InitSlot',          0x021F9AE0),
    (287, 0x021F6CF8, 'Hook_BattleScan_CheckCanSwitch',    0x021FA0E0),
    (287, 0x021FA170, 'Hook_BattleScan_CheckCanSwitch',    0x021FA0E0),
    (287, 0x021F8C32, 'Hook_BattleScan_FormatSwitchError', 0x021FA158),
    (36,  0x021A1B08, 'Hook_3DBG_SaveBtlFieldStatus',      0x020173AC),
    (36,  0x021A1DF6, 'Hook_3DBG_SetTrainerLocal',         0x020307FC),
    # Overworld Encounters (3 OV 36 hooks; FieldTick & WildEncounter gated by Options -> OVERWORLD ENC. toggle!)
    (36,  0x0218022C, 'Hook_OW_FieldInit',                 0x021A1690),
    (36,  0x021815E6, 'Hook_OW_FieldTick_Gate',            0x01FFFE5C),
    (36,  0x021A18CA, 'Hook_OW_WildEncounter_Gate',        COL_WILD_BATTLE_HOOK),
    # OV 140 Options Menu: Add OVERWORLD ENC. row (18 rows Easy/Normal, 17 rows Challenge with Battle Style hidden)
    (140, 0x0219D4CA, 'Hook_OV140_AllocWork',              0x0203AAEC),
    (140, 0x0219DB72, 'Hook_OV140_AfterLoad',              0x02016AD8),
    (140, 0x0219D2E6, 'Hook_OV140_GetExtString',           0x022320C8),
    (140, 0x0219D7AC, 'Hook_OV140_GetExtString',           0x022320C8),
    (140, 0x0219D7E2, 'Hook_OV140_CreateWin',              0x020480C0),
    (140, 0x0219DA06, 'Hook_OV140_AfterCreateSprites',     0x0204C378),
    (140, 0x0219DD04, 'Hook_OV140_Scroll',                 0x0219CEEE),
    (140, 0x0219E4B0, 'Hook_OV140_Scroll',                 0x0219CEEE),
    (140, 0x0219E764, 'Hook_OV140_Scroll',                 0x0219CEEE),
    (140, 0x0219D0D6, 'Hook_OV140_SetBtnSpriteAnm',        0x0204C4B8),
    (140, 0x0219EAF0, 'Hook_OV140_TickSprites',            0x0204B794),
    (140, 0x0219E03E, 'Hook_OV140_FreeSprites',            0x0204BF98),
    (140, 0x0219E06A, 'Hook_OV140_FreeWins',               0x0203A24C),
    (140, 0x0219E6E4, 'Hook_OV140_Step',                   0x0219DE44),
    # Portable PC on SELECT button (OV 36 FieldEventProvider_Grid_CheckForEvent tail)
    (36,  0x02181840, 'Hook_PortablePC_CheckSelect',       0x02176EC4),
    # Deterministic Ability Modernization BL hooks (OV 167: Run Away anti-trap, Harvest herbs)
    (167, 0x021B4B06, 'Hook_CheckCanSwitch_RunAway',       0x01FFFAF0),
    (167, 0x021C2382, 'Hook_HarvestIsBerryOrHerb',         0x02026BF4),
    # Challenge Mode: disable Battle Bag items in Trainer battles (Easy/Normal allow items; Wild allows Poké Balls)
    (167, 0x021B17C6, 'Hook_Challenge_NoBattleItems',      0x021B91B0),
    # Battle Info HUD Redesign (OV 167/168: Caught Wild Foe [Ball][Type] Name, Move Name clamp, Target-Select pills)
    (168, 0x021F0F82, 'Hook_BattleInfo_GaugeDrawName',     0x02021CFC),
    (168, 0x021EDAB6, 'Hook_BattleInfo_PrintMoveName',     0x02021CFC),
    (167, 0x021CEF72, 'Hook_BattleInfo_StartTargetSelect', 0x021CEF94),
    (168, 0x021EAE44, 'Hook_BattleInfo_DrawTargetPanels',  0x021EDC58),
    (168, 0x021EDD70, 'Hook_BattleInfo_PrintTargetName',   0x02021CFC),
    # Backported Stability Fixes (OV 287 Battle Party Summary word-wrap, OV 36 NULL-frame & SCRIPT_ACTOR_SELF)
    (287, 0x021F6308, 'Hook_OV287_LoadWrapAbilityDesc',    0x0204898C),
    (287, 0x021F6688, 'Hook_OV287_LoadWrapMoveDesc',       0x0204898C),
    (36,  0x02183AE8, 'Hook_G3DActorSetAnimFrame_Zero',    0x020499E4),
    (36,  0x021A98E0, 'Hook_FindScriptActor_Self',         0x02155184),
    # Backported Field QoL: Quick Save (OV 12) + Persistent Touch-Only Quick Field Menu (OV 35, OV 36)
    (12,  0x0215C54E, 'Hook_EventSave_Update',             0x02163B38),
    (35,  0x0217E85E, 'Hook_QuickMenu_LoadZoneSetSubscreen', 0x020173E0),
    (36,  0x021817F0, 'Hook_QuickMenu_OnX_Grid',           0x0215A7A4),
    (36,  0x02181C52, 'Hook_QuickMenu_OnX_NoGrid',         0x0215A7A4),
    (36,  0x0218180C, 'Hook_QuickMenu_CheckSubscreen',     0x02198378),
    (36,  0x02181C78, 'Hook_QuickMenu_CheckSubscreen',     0x02198378),
    (36,  0x0219FB3C, 'Hook_QuickMenu_MenuCreated',        0x02042BA8),
    (36,  0x0219882A, 'Hook_QuickMenu_MenuFree',           0x0219FB68),
    (36,  0x0219883C, 'Hook_QuickMenu_MenuUpdate',         0x0219FC60),
    (36,  0x0219FC9C, 'Hook_QuickMenu_LoadBackdrop',       0x02198884),
    (36,  0x0219FD0C, 'Hook_QuickMenu_LoadBackdrop',       0x02198884),
    (36,  0x0219FD14, 'Hook_QuickMenu_UpdateKeys',         0x021A05B8),
    (36,  0x0219FD1A, 'Hook_QuickMenu_UpdateTouch',        0x021A06C8),
    # Backported Visual Customization: UI Theme (Black 2 / White 2) & 8-Color Accent Theme
    (36,  0x021B4F46, 'Hook_UiTheme_IsWhite2',             0x021B4EB4),
    (36,  0x021B6B22, 'Hook_UiTheme_GetGameVersion',       0x02015878),
    (36,  0x021A037C, 'Hook_Accent_IsPink',                0x02008BF0),
    (36,  0x021C6D78, 'Hook_Accent_IsPink',                0x02008BF0),
    (79,  0x021EC6C8, 'Hook_CGear_InitBaseGender',         0x02008BF0),
    (142, 0x0219D82C, 'Hook_Accent_IsPink',                0x02008BF0),
    (145, 0x0219D430, 'Hook_MedalBox_GetRankPalette',      0x0219D4CC),
    (145, 0x0219D64E, 'Hook_MedalBox_GetRankPalette',      0x0219D4CC),
    (162, 0x0219E6F8, 'Hook_StartMenu_LoadBG_Tail',        0x0204B0B8),
    (162, 0x0219E934, 'Hook_StartMenu_PrintPlayerName',    0x02021C7C),
    (186, 0x021A776E, 'Hook_TC_InitRank',                  0x021A9C80),
    (186, 0x021A7ED0, 'Hook_TC_LoadCardPalette',           0x021A7CDC),
    (186, 0x021A7F64, 'Hook_TC_GetFrontChar_r5',           0x021A7EA0),
    (186, 0x021A7F84, 'Hook_TC_GetFrontScreen_r5',         0x021A7EB0),
    (186, 0x021A813A, 'Hook_TC_GetFrontScreen_r4',         0x021A7EB0),
    (186, 0x021A8160, 'Hook_TC_LoadBackScreen',            0x021A80D8),
    (186, 0x021A8D92, 'Hook_TC_LoadBackScreen',            0x021A80D8),
    (187, 0x021E957C, 'Hook_UiTheme_GetGameVersion',       0x02015878),
    (294, 0x021A393C, 'Hook_IntroG3d_NewScene',            0x02049E00),
    # In-Game Strategy Guide Pokédex Integration (OV 302 Habitat default + OV 298 Unified 5-Tab Bar & Dual-Screen MOVES)
    (302, 0x021ACF1C, 'Hook_Dex_DefaultHabitat',           0x021AD624),
    (298, 0x021A04AC, 'Hook_DexDetail_StartTab',           0x021A061C),
    (298, 0x021A0562, 'Hook_DexDetail_StartTab',           0x021A061C),
    (298, 0x021A058E, 'Hook_DexDetail_OnButton',           0x0219FC70),
    (298, 0x021A1434, 'Hook_DexNav_KeyInput',              0x021A19C4),
    (298, 0x021A1886, 'Hook_DexNav_CreateButtons',         0x021A0AE0),
    (298, 0x021A1930, 'Hook_DexNav_TabToBtn',              0x021A1D10),
    (298, 0x021A1952, 'Hook_DexNav_StartPulse',            0x021A1B80),
    (298, 0x021A199A, 'Hook_DexNav_StopPulse',             0x021A1BCC),
    (298, 0x021A26DA, 'Hook_DexNav_InfoInit',              0x021A1454),
    (298, 0x021A26EC, 'Hook_DexNav_InfoSetTab',            0x021A155C),
    (298, 0x021A36D6, 'Hook_DexNav_SetTab',                0x021A155C),
    (298, 0x021A6752, 'Hook_DexNav_SetTab',                0x021A155C),
    (298, 0x021A7E02, 'Hook_DexNav_SetTab',                0x021A155C),
    (298, 0x021A2856, 'Hook_DexInfo_Init',                 0x021A3128),
    (298, 0x021A2A28, 'Hook_DexInfo_OnMonChange',          0x021A2CD8),
    (298, 0x021A28E4, 'Hook_DexInfo_Touch',                0x021A2AA8),
    (298, 0x021A28F2, 'Hook_DexInfo_Keys',                 0x021A2B90),
    (298, 0x021A2588, 'Hook_DexInfo_End',                  0x021A3124),
    (298, 0x021A303A, 'Hook_Dex_GetDisplayInfo',           0x0200D3C8),
    (298, 0x021A5898, 'Hook_Dex_GetDisplayInfo',           0x0200D3C8),
    (298, 0x021A6D16, 'Hook_Dex_GetDisplayInfo',           0x0200D3C8),
    (298, 0x021A7402, 'Hook_Dex_GetDisplayInfo',           0x0200D3C8),
    (298, 0x021A92EE, 'Hook_Dex_GetDisplayInfo',           0x0200D3C8),
]

def get_hook_sites(with_nuzlocke: bool) -> list[tuple[int, int, str, int]]:
    """Return full overlay BL hook list including mode-dependent Challenge Battle Style hooks."""
    style_sym  = 'Hook_Challenge_GetBattleStyle_Nuz' if with_nuzlocke else 'Hook_Challenge_GetBattleStyle'
    style_orig = 0x02233AA0 if with_nuzlocke else 0x02008A68
    return HOOK_SITES + [
        (167, 0x02199AD0, style_sym, style_orig),
        (167, 0x0219BDCE, style_sym, style_orig),
    ]

# 16-byte register-preserving Thumb-1 function entry hooks (Enemy Battle AI + OV 140 Options)
ENTRY_HOOK_SITES = [
    # (overlay_id, ram_addr, symbol_name, expected_first_4_bytes_hex)
    (167, 0x0219D604, 'Hook_AI_InitIllusionDisguise',      'f8b582b0'),
    (167, 0x021AB954, 'Hook_AI_CalcDamage',                'f0b58db0'),
    (167, 0x021B51AC, 'Hook_AI_ShouldSwitchIfChoiced',     'f8b584b0'),
    (167, 0x021B5C4C, 'Hook_AI_PickBestMonToSwitchInto',   'f8b58ab0'),
    (170, 0x02181920, 'Hook_AI_GuessAbility',              'f8b584b0'),
    (140, 0x0219CEC0, 'Hook_OV140_CommitVanilla',          '10b50400'),
    (140, 0x0219E10C, 'Hook_OV140_SaveOptions',            'f0b5bb23'),
    # Deterministic Ability Modernization entry hook (Overgrow/Blaze/Torrent/Swarm 1.15x/1.5x)
    (167, 0x021BE4D4, 'Hook_CommonLowHPBoostAbility',      'f8b5061c'),
]

# 4-byte OV 167 AbilityEventAddTable pointer swaps (Heatproof, Rivalry, Truant, Heavy/Light Metal, Pickup)
OV167_ABILITY_PTR_HOOKS = [
    # (ram_addr, symbol_name, expected_orig_ptr)
    (0x021D8134, 'Hook_EventAddHeatproof',  0x021C00C5),
    (0x021D7FAC, 'Hook_EventAddRivalry',    0x021BE905),
    (0x021D81FC, 'Hook_EventAddTruant',     0x021C0621),
    (0x021D82CC, 'Hook_EventAddHeavyMetal', 0x021C2405),
    (0x021D82D4, 'Hook_EventAddLightMetal', 0x021C242D),
    (0x021D8274, 'Hook_EventAddPickup',     0x021C13F5),
]

# 2-byte OV 167 constant/instruction patches (Iron Fist 1.2x->1.3x, Regenerator 1/3->1/4 HP)
OV167_ABILITY_BYTE_PATCHES = [
    # (ram_addr, expected_orig_bytes, new_bytes, desc)
    (0x021BE96C, b'\x33\x13', b'\xcd\x14', 'Iron Fist 1.2x -> 1.3x'),
    (0x021C1DD2, b'\x03\x21', b'\x04\x21', 'Regenerator 1/3 -> 1/4 HP'),
]

# ARM9 static 16-byte entry hooks (Season Override + Overworld 0xE000 Transient Actor Save/Load Exclusion)
ARM9_ENTRY_HOOK_SITES = [
    # (ram_addr, symbol_name, expected_first_4_bytes_hex)
    (0x02034F6C, 'Hook_Season_GetRTC',  '08b584b0'),  # RTC_GetCurrentSeason (persistent EventWork 0x5014 override)
    (0x0200FB70, 'Hook_ActorSave_Save', 'f8b582b0'),  # ActorSave_Save (exclude 0xE000..0xEFFF transient OW actors)
    (0x0200FBB8, 'Hook_ActorSave_Load', 'f8b5061c'),  # ActorSave_Load (exclude 0xE000..0xEFFF transient OW actors)
    (0x0204B37C, 'Hook_ReadNCLR_Arc',   '70b5151c'),  # GFL_G2DIOReadNCLRArc (UI Theme + Accent Color recolor)
]

# ARM9 static 4-byte Thumb BL hook sites
ARM9_BL_HOOK_SITES = [
    # (ram_addr, symbol_name, expected_orig_target)
    (0x0204AA48, 'Hook_Arc_TrackCreate',       0x02215A50),  # GFL_ArcSystemCreateFileHandle: track ArcTool* -> arcId
    (0x0204AB16, 'Hook_Arc_TrackFree',         0x0203A24C),  # GFL_ArcToolFree: untrack ArcTool*
    (0x0204B10A, 'Hook_NCLR_ReadById',         0x0204B4E4),  # GFL_G2DIOLoadNCLR: UI Theme + Accent Color
    (0x0204B13E, 'Hook_NCLR_ReadByArc',        0x0204B600),  # GFL_G2DIOLoadArcNCLR: UI Theme + Accent Color
    (0x0204B35C, 'Hook_ReadNCLR_ById',         0x0204B4E4),  # GFL_G2DIOReadNCLR: UI Theme
    (0x0204BC0C, 'Hook_Clact_LoadPlttData',    0x02215AB4),  # CellActorSystem_LoadPlttRange: Accent Color
    (0x0204BC2C, 'Hook_Clact_SetupPlttRange',  0x0204D9F4),  # CellActorSystem_LoadPlttRange: recolor before VRAM upload
]

# ARM9 static 4-byte BLX->Thumb-BL hook sites (replace ARM BLX with Thumb BL)
ARM9_BLX_TO_BL_SITES = [
    # (ram_addr, symbol_name, expected_orig_4bytes)
    (0x0204B1BA, 'Hook_NCLR_RecolorAndFlush', b'\x2f\xf0\x78\xef'),  # GFL_BGSystemLoadNCLR: recolor + DC_FlushRange
]

# General 4-byte overlay pointer swaps (Thumb LSB=1 written automatically)
OVERLAY_PTR_HOOKS = [
    # (overlay_id, ram_addr, symbol_name, expected_orig_ptr)
    (12, 0x0215A838, 'Hook_EventFieldMenu_Callback', 0x0215A875),  # Quick Menu EventFieldMenu_Callback wrapper
]

# ARM9 static 4-byte Thumb pointer swaps (Thumb LSB=1 written automatically)
ARM9_PTR_HOOK_SITES = [
    # (ram_addr, symbol_name, expected_orig_ptr)
    (0x020074A8, 'Hook_SaveControl_InitNewGame', 0x0203AD95),  # Reset B2DEXEXT & B2DEXNAV RAM on New Game
    (0x020074B0, 'Hook_SaveControl_Erase',       0x022043F9),  # Reset B2DEXEXT & B2DEXNAV RAM after Save Erase
]

# ARM9 static in-place bugfix byte patches
ARM9_BYTE_PATCHES = [
    # (ram_addr, expected_orig_bytes, new_bytes, desc)
    (0x020304C2, b'\x00\x28\x00\xda', b'\x41\x04\x00\xd5', 'WalkingPokemon GetFieldPokemonActorLUTIndex: clamp unsigned 0xFFFF -> 0'),
    (0x02041DB0, b'\x04\xd0',         b'\x10\xd0',         'NetState_End: return early when _pNetState == NULL'),
]

# Collection AL[6] in-place byte patches (GetOptionFlags now handled via AL6_ENTRY_HOOK_SITES Hook_Collection_GetOptionFlags)
AL6_BYTE_PATCHES = []

# BB2 v1.1.0 native DexNav UI (a/2/9/6[58], loaded @ 0x021998C0): allow searching area species without catching/seeing first
DEXNAV_UI_BYTE_PATCHES = [
    (0x0FCE, b'\x2e\xd0', b'\xc0\x46', 'DexNav A-search gate (0x0219A88E): NOP unseen beq'),
    (0x1040, b'\x1a\xd0', b'\xc0\x46', 'DexNav confirm-SE gate (0x0219A900): NOP unseen beq'),
]


DEXNAV_APP_BIN_PATH   = 'build/dexnav_app.bin'
DEXNAV_PANEL_BIN_PATH = 'build/dexnav_panel.bin'
DEXNAV_APP_BASE       = 0x021998C0
DEXNAV_APP_MAX_SIZE   = 0x0004BF20
DEXNAV_PANEL_BASE     = 0x021EA860
DEXNAV_PANEL_MAX_SIZE = 0x00004420


def load_dexnav_binaries() -> tuple[bytes, bytes]:
    """Load compiled native-BW2 DexNav App (DXNV) & Overworld Radar Panel (DXNP) binaries."""
    with open(DEXNAV_APP_BIN_PATH, 'rb') as f:
        dxnv = f.read()
    with open(DEXNAV_PANEL_BIN_PATH, 'rb') as f:
        dxnp = f.read()
    assert dxnv[:4] == b'DXNV', f'Bad DXNV magic: {dxnv[:4]!r}'
    assert len(dxnv) <= DEXNAV_APP_MAX_SIZE, f'DXNV size {len(dxnv):#x} exceeds {DEXNAV_APP_MAX_SIZE:#x}'
    for i, ptr in enumerate(struct.unpack_from('<3I', dxnv, 4)):
        assert (ptr & 1) == 1 and DEXNAV_APP_BASE <= (ptr & ~1) < DEXNAV_APP_BASE + len(dxnv), (
            f'Invalid DXNV entry[{i}] pointer: {ptr:#010x}'
        )
    assert dxnp[:4] == b'DXNP', f'Bad DXNP magic: {dxnp[:4]!r}'
    assert len(dxnp) <= DEXNAV_PANEL_MAX_SIZE, f'DXNP size {len(dxnp):#x} exceeds {DEXNAV_PANEL_MAX_SIZE:#x}'
    for i, ptr in enumerate(struct.unpack_from('<3I', dxnp, 4)):
        assert (ptr & 1) == 1 and DEXNAV_PANEL_BASE <= (ptr & ~1) < DEXNAV_PANEL_BASE + len(dxnp), (
            f'Invalid DXNP entry[{i}] pointer: {ptr:#010x}'
        )
    return dxnv, dxnp


def patch_dexnav_ui_search_uncaught(raw_58: bytes) -> bytes:
    """Allow searching any listed species in BB2's native DexNav UI (a/2/9/6[58]) without catching/seeing it first."""
    buf = bytearray(raw_58)
    for off, exp_b, new_b, desc in DEXNAV_UI_BYTE_PATCHES:
        assert bytes(buf[off : off + len(exp_b)]) == exp_b, (
            f'a/2/9/6[58] @ {off:#x} ({desc}): expected {exp_b.hex()}, got {bytes(buf[off:off+len(exp_b)]).hex()}'
        )
        buf[off : off + len(new_b)] = new_b
    return bytes(buf)


# General overlay bugfix byte patches (backported from 3DS port)
OVERLAY_BYTE_PATCHES = [
    # (overlay_id, ram_addr, expected_orig_bytes, new_bytes, desc)
    (142, 0x0219D932, b'\x36\x20', b'\x3c\x20', 'Field Bag CellActorUnit_Create capacity 54 -> 60 (Fairy icon overflow fix)'),
    (144, 0x0219F5E0, b'\x80\x20', b'\xc0\x20', 'Town Map CellActorUnit_Create capacity 128 -> 192'),
    (36,  0x0217F622, b'\x0f\x21', b'\x16\x21', 'FieldHeap 0x15 DS-mode budget: R0 - 0x16000 instead of 0xF000 (-28 KB, fixes 4 MB Heap 1 OOM on SubScreen 0x70)'),
    (36,  0x02188EB4, b'\x06\x60', b'\xc0\x46', 'MessageBGPrinter_DeleteAllSubMessageWindow: NOP premature NULL clear'),
    (296, 0x0219FAF8, bytes.fromhex('02111c07'), bytes.fromhex('01111e07'),
     'Widen Pokédex INFO description BmpWin[3] x=2,w=28 (224px) -> x=1,w=30 (240px, symmetric 10px margins)'),
    (36,  0x021A98E4, b'\x03\xe0', b'\x02\xe0', 'FindScriptActor(SCRIPT_ACTOR_SELF): store returned actor in r6'),
    (197, 0x021BCC24, b'\xc9\x68', b'\xc0\x46', 'MysteryAlbum_LoadIcon: pass NNSG2dPaletteData* instead of pRawData'),
    # OV 298 Pokédex Unified 5-Tab Bottom Bar (INFO | AREA | MOVES | CRY | FORMS; repurposes shortcut square btn[2])
    (298, 0x021A15B4, b'\x08\xb5', b'\x70\x47', 'NavBar_SetShortcutIcon: bx lr (btn[2] is now MOVES tab)'),
    (298, 0x021A192A, b'\xff\xf7\xf1\xf9', b'\xc0\x46\xc0\x46', 'NavBar_HideArea: keep btn[2] (MOVES) visible in Habitat mode'),
    (298, 0x021A2A46, b'\x36\x00', b'\x1a\x00', 'InfoTab OnButton case 5 (MOVES): trigger clean tab switch'),
    (298, 0x021A3A6C, b'\x8c\x00', b'\x36\x00', 'AreaTab OnButton case 5 (MOVES): trigger clean tab switch'),
    (298, 0x021A69BE, b'\x3a\x00', b'\x1c\x00', 'CryTab OnButton case 5 (MOVES): trigger clean tab switch'),
    (298, 0x021A84DC, b'\x80\x00', b'\x48\x00', 'FormsTab OnButton case 5 (MOVES): trigger clean tab switch'),
    # Expand OV 298 GFL_CLGRP resource table (32/32/16 -> 64/48/32 CGR/PLTT/CELLANIM) for native BW2 Type & Category icons + double-buffered card swaps
    (298, 0x021ABFEC,
     bytes.fromhex('200020002000200010001000'),
     bytes.fromhex('400040003000300020002000'),
     'OV 298 CLGRP limits: CGR 32->64, PLTT 32->48, CELLANIM 16->32'),
    # Button table 0x021AC334..0x021AC370: btn[2]=MOVES (id=11, x=112, y=168, w=32), btn[3]=FORMS (x=176), btn[4]=CRY (x=144)
    (298, 0x021AC334,
     bytes.fromhex('06000000b800ac0018000000050000000e000000'
                   '0a0000009000a800200000000900000012000000'
                   '090000007000a800200000000800000011000000'),
     bytes.fromhex('0b0000007000a80020000000050000000e000000'
                   '0a000000b000a800200000000900000012000000'
                   '090000009000a800200000000800000011000000'),
     'OV 298 NavBar 5-tab geometry: INFO(48) AREA(80) MOVES(112) CRY(144) FORMS(176)'),
    # Alt1 (0x021AC224 = AREA hidden / Habitat mode, loaded @ 0x021A18F2): centered INFO(64) MOVES(96) CRY(128) FORMS(160)
    (298, 0x021AC224,
     bytes.fromhex('e800a800d000a800b800ac008800a8006000a8006000a8003800a8001800a8000000a800'),
     bytes.fromhex('e800a800d000a8006000a800a000a8008000a8006000a8004000a8001800a8000000a800'),
     'OV 298 NavBar alt1 (AREA hidden / Habitat): INFO(64) MOVES(96) CRY(128) FORMS(160)'),
    # Alt2 (0x021AC248 = FORMS hidden, loaded @ 0x021A18BC): centered INFO(64) AREA(96) MOVES(128) CRY(160)
    (298, 0x021AC248,
     bytes.fromhex('e800a800d000a800b800ac00a800a8008800a8006000a8003800a8001800a8000000a800'),
     bytes.fromhex('e800a800d000a8008000a800a000a800a000a8006000a8004000a8001800a8000000a800'),
     'OV 298 NavBar alt2 (FORMS hidden): INFO(64) AREA(96) MOVES(128) CRY(160)'),
    # Drop Unova Dex completely & always default to Habitat Dex (only HABITAT + NATIONAL remain!)
    (302, 0x021AD11A, b'\x31\x1c', b'\x01\x21', 'OV 302 state3 entry: fallback dexMode 2 -> 1 (National), never 0 (Unova)'),
    (302, 0x021AD28E, b'\x00\x21', b'\x01\x21', 'OV 302 search result: fallback dexMode 2 -> 1 (National), never 0 (Unova)'),
    (302, 0x021AD2B4, b'\x00\x21', b'\x01\x21', 'OV 302 search cancel: fallback dexMode 2 -> 1 (National), never 0 (Unova)'),
    (302, 0x021AD3C2, b'\x00\x21', b'\x01\x21', 'OV 302 list return: fallback dexMode 2 -> 1 (National), never 0 (Unova)'),
    (302, 0x021AD606, b'\x00\x21', b'\x01\x21', 'OV 302 habitat exit code 4: redirect to mode 1 (National), never 0 (Unova)'),
    (299, 0x021A1168, b'\x6c\xf6\x20\xf8', b'\x00\x20\xc0\x46', 'OV 299 National List: use 2-button layout (hide UNOVA text)'),
    (299, 0x021A11EE, b'\x0a\x22',         b'\x09\x22',         'OV 299 National List: label slot 4 NATIONAL instead of UNOVA'),
    (299, 0x021A189E, b'\x6b\xf6\x85\xfc', b'\x00\x20\xc0\x46', 'OV 299 National List: hide top UNOVA sprite 3 & highlight slot 4 NATIONAL'),
    (299, 0x021A2434, b'\x6a\xf6\xba\xfe', b'\x00\x20\xc0\x46', 'OV 299 National List: disable top UNOVA button touch hitbox'),
    (299, 0x021A247A, b'\x6a\xf6\x97\xfe', b'\x00\x20\xc0\x46', 'OV 299 National List: disable slot 4 touch when already in NATIONAL'),
    (304, 0x021A0630, b'\x6c\xf6\xbc\xfd', b'\x00\x20\xc0\x46', 'OV 304 Habitat List: use 2-button layout (hide top UNOVA sprite 85 & hitbox)'),
    (304, 0x021A05DC, b'\x35\x21',         b'\x36\x21',         'OV 304 Habitat List: label slot 86 NATIONAL (msg 54) instead of UNOVA (msg 53)'),
    (304, 0x021A0312, b'\x04\x21',         b'\x03\x21',         'OV 304 Habitat List: tapping NATIONAL slot 86 exits with code 3 (National)'),
    (304, 0x021A0252, b'\x04\x21',         b'\x03\x21',         'OV 304 Habitat List: touching SELECT exits with code 3 (National)'),
    (304, 0x021A037A, b'\x29\x1c',         b'\x03\x21',         'OV 304 Habitat List: pressing SELECT exits with code 3 (National)'),
]

def encode_thumb_r3_veneer(target_addr: int) -> bytes:
    """Encode 12-byte 4-byte-aligned Thumb leaf veneer: ldr r3,[pc,#0]; bx r3; .word target|1; nop; nop."""
    return b'\x00\x4b\x18\x47' + struct.pack('<I', target_addr | 1) + b'\xc0\x46\xc0\x46'


def build_dex_preevo_table(rom: ndspy.rom.NintendoDSRom, cap: int = 1600) -> bytes:
    """Build exact reverse pre-evolution table (entry_idx -> (pre_form << 11) | pre_species) from live a/0/1/6 & a/0/1/9."""
    pers_narc = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    evo_narc  = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/9')])

    # Pass 1: identify all alternate-form entry indices referenced by form_base
    is_alt_form: set[int] = set()
    for sp in range(1, len(pers_narc.files)):
        if 650 <= sp <= 699:
            continue
        rec = pers_narc.files[sp]
        if len(rec) < 0x24:
            continue
        fb = struct.unpack_from('<H', rec, 0x1C)[0]
        fc = rec[0x20]
        if fb > 0 and fc > 1:
            for f in range(1, fc):
                idx = fb + (f - 1)
                if idx < len(pers_narc.files):
                    is_alt_form.add(idx)

    # Pass 2: exact 1-to-1 entry <-> (species, form) map
    entry_to_sf: dict[int, tuple[int, int]] = {}
    sf_to_entry: dict[tuple[int, int], int] = {}
    for sp in range(1, len(pers_narc.files)):
        if sp in is_alt_form or (650 <= sp <= 699):
            continue
        rec = pers_narc.files[sp]
        if len(rec) < 0x24:
            continue
        entry_to_sf[sp] = (sp, 0)
        sf_to_entry[(sp, 0)] = sp
        fb = struct.unpack_from('<H', rec, 0x1C)[0]
        fc = rec[0x20]
        if fb > 0 and fc > 1:
            for f in range(1, fc):
                idx = fb + (f - 1)
                if idx < len(pers_narc.files):
                    entry_to_sf[idx] = (sp, f)
                    sf_to_entry[(sp, f)] = idx

    # Pass 3: direct reverse evolution edges from live a/0/1/9
    tbl = [0] * cap
    for src_entry, (src_sp, src_form) in sorted(entry_to_sf.items()):
        if src_entry >= len(evo_narc.files):
            continue
        raw = evo_narc.files[src_entry]
        for off in range(0, len(raw) - 5, 6):
            method, _, raw_t = struct.unpack_from('<HHH', raw, off)
            if method == 0:
                continue
            tgt_sp = raw_t & 0x7FF
            if tgt_sp == 0:
                continue
            ef = (raw_t >> 11) & 0x1F
            if ef > 0:
                tgt_form = ef - 1
            elif src_form > 0 and (tgt_sp, src_form) in sf_to_entry:
                tgt_form = src_form
            else:
                tgt_form = 0
            tgt_entry = sf_to_entry.get((tgt_sp, tgt_form), tgt_sp)
            if 0 < tgt_entry < cap and tbl[tgt_entry] == 0:
                tbl[tgt_entry] = ((src_form & 0x1F) << 11) | (src_sp & 0x7FF)

    # Boundless Black 2 engine injects Eevee's 8th evolution (Water Stone -> Vaporeon) outside a/0/1/9[133]
    if 134 < cap and tbl[134] == 0:
        tbl[134] = 133

    # Pass 4: fallback for regional evolved forms (e.g. Alolan Raichu, Galarian Weezing) whose pre-evo is base form's pre-evo
    for idx, (sp, fm) in entry_to_sf.items():
        if fm > 0 and 0 < idx < cap and tbl[idx] == 0 and sp < cap and tbl[sp] != 0:
            tbl[idx] = tbl[sp]

    return struct.pack(f'<{cap}H', *tbl)


def patch_pokedex_navbar_sprites(ncgr_b: bytes, ncer_b: bytes, nanr_b: bytes) -> tuple[bytes, bytes, bytes]:
    """Append native 32x24 MOVES bottom-bar button (tiles 216..227, cells 41/42, anims 31/32) to a/1/5/7."""
    # 1. NCGR (file 13): clone FORMS 32x24 chamfered hex bezel (tiles 36..47), draw crisp MOVES glyphs, append 12 tiles
    rahc_off = ncgr_b.find(b'RAHC')
    rahc_sz, h_t, w_t, fmt, map_m, tiled, data_sz, data_off = struct.unpack_from('<IHHIIIII', ncgr_b, rahc_off + 4)
    t_start = rahc_off + 8 + data_off
    tiles = bytearray(ncgr_b[t_start : t_start + data_sz])
    assert len(tiles) == 216 * 32, f'Unexpected a/1/5/7[13] tile count: {len(tiles) // 32}'

    grid = [[0] * 32 for _ in range(24)]
    def read_block(t0: int, y0: int, w_tiles: int, h_tiles: int):
        t = t0
        for ty in range(h_tiles):
            for tx in range(w_tiles):
                off = t * 32
                for py in range(8):
                    for px in range(0, 8, 2):
                        b = tiles[off + py * 4 + px // 2]
                        grid[y0 + ty * 8 + py][tx * 8 + px]     = b & 0xF
                        grid[y0 + ty * 8 + py][tx * 8 + px + 1] = (b >> 4) & 0xF
                t += 1
    read_block(36, 0, 4, 2)
    read_block(44, 16, 4, 1)

    for y in range(9, 15):
        for x in range(5, 27):
            grid[y][x] = 1

    # Exact 6px-tall pixel-art glyphs matching FORMS/AREA anti-aliasing (indices 6,7,8 on interior 1)
    # Width: M(4) + 1 + O(3) + 1 + V(3) + 1 + E(3) + 1 + S(3) = 20px at x=6..25
    moves_rows = (
        '61161767161616661866',  # y=9
        '67861616161616111611',  # y=10
        '66661616161616671868',  # y=11
        '68161616161616111116',  # y=12
        '61161616176716111116',  # y=13
        '61161767116116661668',  # y=14 (crisp pointed V!)
    )
    for dy, row_s in enumerate(moves_rows):
        for dx, ch in enumerate(row_s):
            grid[9 + dy][6 + dx] = int(ch)

    new_tiles = bytearray()
    def write_block(y0: int, w_tiles: int, h_tiles: int):
        for ty in range(h_tiles):
            for tx in range(w_tiles):
                for py in range(8):
                    for px in range(0, 8, 2):
                        lo = grid[y0 + ty * 8 + py][tx * 8 + px] & 0xF
                        hi = grid[y0 + ty * 8 + py][tx * 8 + px + 1] & 0xF
                        new_tiles.append(lo | (hi << 4))
    write_block(0, 4, 2)
    write_block(16, 4, 1)
    assert len(new_tiles) == 12 * 32

    ncgr_out = bytearray(ncgr_b[:t_start + data_sz]) + new_tiles + bytearray(ncgr_b[t_start + data_sz:])
    struct.pack_into('<I', ncgr_out, 8, len(ncgr_out))
    struct.pack_into('<I', ncgr_out, rahc_off + 4, rahc_sz + len(new_tiles))
    struct.pack_into('<I', ncgr_out, rahc_off + 24, data_sz + len(new_tiles))

    # 2. NCER (file 28): append cell 41 (MOVES normal, pal 0) & cell 42 (MOVES blink, pal 1)
    kbec_off = ncer_b.find(b'KBEC')
    kbec_sz, n_cells, bank_attr, cell_ofs, map_mode_c = struct.unpack_from('<IHHII', ncer_b, kbec_off + 4)
    assert n_cells == 41 and bank_attr == 1 and map_mode_c == 2
    stride = 16
    cell_tbl_off = kbec_off + 8 + cell_ofs
    oam_pool_off = cell_tbl_off + n_cells * stride
    kbec_end = kbec_off + kbec_sz
    orig_oam_pool = bytearray(ncer_b[oam_pool_off : kbec_end])
    c1_hdr = bytearray(ncer_b[cell_tbl_off + 1 * stride : cell_tbl_off + 2 * stride])
    c2_hdr = bytearray(ncer_b[cell_tbl_off + 2 * stride : cell_tbl_off + 3 * stride])
    c1_oam_ofs = struct.unpack_from('<I', c1_hdr, 4)[0]
    c2_oam_ofs = struct.unpack_from('<I', c2_hdr, 4)[0]
    c1_oams = bytearray(orig_oam_pool[c1_oam_ofs : c1_oam_ofs + 12])
    c2_oams = bytearray(orig_oam_pool[c2_oam_ofs : c2_oam_ofs + 12])
    for oams, pal in ((c1_oams, 0), (c2_oams, 1)):
        for oi, tile_u in ((0, 54), (1, 56)):
            a2 = struct.unpack_from('<H', oams, oi * 6 + 4)[0]
            a2 = (a2 & ~0xF3FF) | (pal << 12) | tile_u
            struct.pack_into('<H', oams, oi * 6 + 4, a2)

    new_c41_ofs = len(orig_oam_pool); orig_oam_pool += c1_oams
    new_c42_ofs = len(orig_oam_pool); orig_oam_pool += c2_oams
    while (len(orig_oam_pool) % 4) != 0:
        orig_oam_pool.append(0)
    struct.pack_into('<I', c1_hdr, 4, new_c41_ofs)
    struct.pack_into('<I', c2_hdr, 4, new_c42_ofs)

    new_kbec_body = bytearray(ncer_b[kbec_off + 8 : oam_pool_off]) + c1_hdr + c2_hdr + orig_oam_pool
    struct.pack_into('<H', new_kbec_body, 0, n_cells + 2)
    new_kbec = b'KBEC' + struct.pack('<I', 8 + len(new_kbec_body)) + new_kbec_body
    ncer_out = bytearray(ncer_b[:kbec_off]) + new_kbec + bytearray(ncer_b[kbec_end:])
    struct.pack_into('<I', ncer_out, 8, len(ncer_out))

    # 3. NANR (file 45): append anim 31 (normal: cell 41) & anim 32 (blink: 42, 41, 42, 41)
    knba_off = nanr_b.find(b'KNBA')
    knba_sz, n_anims, n_frames_tot, bank_ofs, frame_ofs, fd_ofs = struct.unpack_from('<IHHIII', nanr_b, knba_off + 4)
    assert n_anims == 31
    knba_end = knba_off + knba_sz
    knba_base = knba_off + 8
    banks  = bytearray(nanr_b[knba_base + bank_ofs : knba_base + frame_ofs])
    frames = bytearray(nanr_b[knba_base + frame_ofs : knba_base + fd_ofs])
    fdata  = bytearray(nanr_b[knba_base + fd_ofs : knba_end])
    b0 = banks[0:16]
    b4 = banks[4 * 16 : 5 * 16]
    d41_ofs = len(fdata); fdata += struct.pack('<HH', 41, 0)
    d42_ofs = len(fdata); fdata += struct.pack('<HH', 42, 0)
    a31_fofs = len(frames); frames += struct.pack('<IHH', d41_ofs, 4, 0)
    a32_fofs = len(frames)
    for do in (d42_ofs, d41_ofs, d42_ofs, d41_ofs):
        frames += struct.pack('<IHH', do, 4, 0)
    b31 = bytearray(b0); struct.pack_into('<I', b31, 12, a31_fofs)
    b32 = bytearray(b4); struct.pack_into('<I', b32, 12, a32_fofs)
    banks += b31 + b32
    while (len(fdata) % 4) != 0:
        fdata.append(0)
    new_frame_ofs = bank_ofs + len(banks)
    new_fd_ofs = new_frame_ofs + len(frames)
    knba_hdr = bytearray(nanr_b[knba_base : knba_base + bank_ofs])
    struct.pack_into('<HHIII', knba_hdr, 0, n_anims + 2, n_frames_tot + 5, bank_ofs, new_frame_ofs, new_fd_ofs)
    new_knba_body = knba_hdr + banks + frames + fdata
    new_knba = b'KNBA' + struct.pack('<I', 8 + len(new_knba_body)) + new_knba_body
    nanr_out = bytearray(nanr_b[:knba_off]) + new_knba + bytearray(nanr_b[knba_end:])
    struct.pack_into('<I', nanr_out, 8, len(nanr_out))
    return bytes(ncgr_out), bytes(ncer_out), bytes(nanr_out)

# Updated in-game ability descriptions in a/0/0/2[375] matching modernized OV 167 hooks
ABILITY_DESC_UPDATES = {
    50:  'Cannot be trapped; sure wild getaway.',
    53:  'May pick up items; recovers own used item on switch.',
    54:  "Can't use damaging moves on consecutive turns.",
    65:  'Powers up Grass moves; boosted further in a pinch.',
    66:  'Powers up Fire moves; boosted further in a pinch.',
    67:  'Powers up Water moves; boosted further in a pinch.',
    68:  'Powers up Bug moves; boosted further in a pinch.',
    79:  'Powers up moves against foes sharing a type.',
    85:  'Weakens Fire-type moves and prevents burns.',
    89:  'Greatly boosts the power of punching moves.',
    134: 'Boosts Defense and weight, but lowers Speed.',
    135: 'Boosts Speed and lowers weight and Defense.',
    139: 'May recycle a used Berry or Herb each turn.',
    144: 'Restores 1/4 max HP when withdrawn from battle.',
}


def patch_gen5_text_table(raw: bytes, replacements: dict[int, str]) -> bytes:
    """Replace or append specific strings in a single-section Gen 5 text container, preserving all other entries verbatim."""
    sec_cnt, str_cnt, _, unk, sec_off = struct.unpack_from('<HHIII', raw, 0)
    assert sec_cnt == 1 and sec_off == 16
    new_cnt = max(str_cnt, max(replacements) + 1) if replacements else str_cnt
    entries: list[tuple[bytes, int, int]] = []
    for i in range(new_cnt):
        if i in replacements:
            text = replacements[i]
            codes = [0xFFFE if ch == '\n' else ord(ch) for ch in text] + [0xFFFF]
            n = len(codes)
            key = (0x2983 * (i + 3)) & 0xFFFF
            enc = []
            for c in codes:
                enc.append(c ^ key)
                key = ((key << 3) | (key >> 13)) & 0xFFFF
            blob = struct.pack(f'<{n}H', *enc)
            entries.append((blob, n, 0))
        elif i < str_cnt:
            off, length, flags = struct.unpack_from('<IHH', raw, sec_off + 4 + i * 8)
            pos = sec_off + off
            entries.append((raw[pos : pos + length * 2], length, flags))
        else:
            key = (0x2983 * (i + 3)) & 0xFFFF
            entries.append((struct.pack('<H', 0xFFFF ^ key), 1, 0))

    header_table_sz = 4 + new_cnt * 8
    cur_off = header_table_sz
    table_buf = bytearray()
    str_buf = bytearray()
    for blob, length, flags in entries:
        table_buf.extend(struct.pack('<IHH', cur_off, length, flags))
        str_buf.extend(blob)
        cur_off += len(blob)
    sec_sz = header_table_sz + len(str_buf)
    out = bytearray(struct.pack('<HHIII', sec_cnt, new_cnt, sec_sz, unk, sec_off))
    out.extend(struct.pack('<I', sec_sz))
    out.extend(table_buf)
    out.extend(str_buf)
    return bytes(out)


# SELECT Quick Menu (script 10091 in a/0/5/6[1244], text entries 42..58 in a/0/0/3[479])
SELECT_MENU_TEXT_ENTRIES = {
    42: 'Quick Menu: What would you like to use?',
    43: 'Portable PC',
    44: 'Season: Auto',
    45: 'Season: Spring',
    46: 'Season: Summer',
    47: 'Season: Autumn',
    48: 'Season: Winter',
    49: 'Auto Run: OFF',
    50: 'Auto Run: ON',
    51: 'Close',
    52: 'Choose a season (applies on next area change).',
    53: 'Auto (DS Clock)',
    54: 'Spring',
    55: 'Summer',
    56: 'Autumn',
    57: 'Winter',
    58: 'Back',
}


def build_select_quick_menu_script(orig_1244: bytes) -> bytes:
    """Append common script 10091 (SELECT Quick Menu: Portable PC, Season, Auto Run, Close)
    to a/0/5/6[1244] (PC System script 10090), preserving script 10090 verbatim.

    Persistent EventWork variables used:
      - 0x5014: Season Override (0=Auto/DS Clock, 1=Spring, 2=Summer, 3=Autumn, 4=Winter)
      - 0x500F: Auto Run toggle (0=OFF, 1=ON)
    """
    assert len(orig_1244) == 1632, f'Unexpected a/0/5/6[1244] len {len(orig_1244)}'
    assert orig_1244[:6] == b'\x1a\x00\x00\x00\x13\xfd', f'Unexpected 1244 header: {orig_1244[:6].hex()}'
    assert orig_1244[0x001E:0x0026] == b'\x2e\x00\x28\x00\x24\x80\x00\x00', (
        f'Unexpected 1244 PC entry @ 0x001E: {orig_1244[0x001E:0x0026].hex()}'
    )

    # New header adds 4 bytes (rel1) right before 0xFD13, shifting original body by +4:
    #   0x0000: rel0 = 0x001E  (4 + 0x1E = 0x22 -> LockAll of script 10090)
    #   0x0004: rel1 = len(orig_1244) + 4 - 8  (8 + rel1 = 1636 -> entry of script 10091)
    #   0x0008: 13 fd
    #   0x000A..0x0663: orig_1244[6:] verbatim
    #   0x0664..: script 10091 bytecode
    s10091_base = len(orig_1244) + 4
    pc_after_lockall_abs = 0x0020 + 4  # 0x0024: SetVar 8024=0 right after 10090's LockAll

    buf = bytearray()
    labels: dict[str, int] = {'pc_after_lockall': pc_after_lockall_abs}
    fixups: list[tuple[int, str]] = []  # (patch_pos_in_buf, target_label)

    def cur_abs() -> int:
        return s10091_base + len(buf)

    def label(name: str) -> None:
        assert name not in labels
        labels[name] = cur_abs()

    def emit(b: bytes) -> None:
        buf.extend(b)

    def set_var(var_id: int, val: int) -> None:
        emit(struct.pack('<HHH', 0x0028, var_id, val))

    def cmp_var(var_id: int, val: int) -> None:
        emit(struct.pack('<HHH', 0x0019, var_id, val))

    def msg(msg_id: int) -> None:
        emit(struct.pack('<HHH', 0x0034, msg_id, 2))

    def list_create(cursor_var: int, result_var: int) -> None:
        emit(struct.pack('<HBBHBH', 0x00B2, 31, 1, cursor_var, 1, result_var))

    def list_add(msg_id: int, ret_val: int) -> None:
        emit(struct.pack('<HHHH', 0x00AF, msg_id, 0xFFFF, ret_val))

    def jump(target: str) -> None:
        emit(struct.pack('<H', 0x001E))
        fixups.append((len(buf), target))
        emit(b'\x00\x00\x00\x00')

    def jump_eq(target: str) -> None:
        emit(struct.pack('<HB', 0x001F, 0x01))
        fixups.append((len(buf), target))
        emit(b'\x00\x00\x00\x00')

    # Entry of script 10091
    emit(struct.pack('<H', 0x002E))  # LockAll
    set_var(0x8026, 0)               # main menu initial cursor = 0

    label('main_loop')
    msg(42)                          # "Quick Menu — What would you like to use?"
    set_var(0x8025, 0)               # result var
    list_create(0x8026, 0x8025)
    list_add(43, 0)                  # 0: Portable PC

    # Dynamic Season label from EventWork 0x5014 (0=Auto, 1=Spring, 2=Summer, 3=Autumn, 4=Winter)
    cmp_var(0x5014, 1); jump_eq('s_lbl_1')
    cmp_var(0x5014, 2); jump_eq('s_lbl_2')
    cmp_var(0x5014, 3); jump_eq('s_lbl_3')
    cmp_var(0x5014, 4); jump_eq('s_lbl_4')
    list_add(44, 1); jump('s_lbl_done')
    label('s_lbl_1'); list_add(45, 1); jump('s_lbl_done')
    label('s_lbl_2'); list_add(46, 1); jump('s_lbl_done')
    label('s_lbl_3'); list_add(47, 1); jump('s_lbl_done')
    label('s_lbl_4'); list_add(48, 1)
    label('s_lbl_done')

    # Dynamic Auto Run label from EventWork 0x500F (0=OFF, 1=ON)
    cmp_var(0x500F, 1); jump_eq('ar_lbl_on')
    list_add(49, 2); jump('ar_lbl_done')
    label('ar_lbl_on'); list_add(50, 2)
    label('ar_lbl_done')

    list_add(51, 3)                  # 3: Close
    emit(struct.pack('<H', 0x00B0))  # ListMenuShow
    emit(struct.pack('<H', 0x003F))  # CloseMessage

    cmp_var(0x8025, 0); jump_eq('pc_after_lockall')
    cmp_var(0x8025, 1); jump_eq('season_menu')
    cmp_var(0x8025, 2); jump_eq('toggle_autorun')
    jump('do_close')                 # Close (3) or B-cancel (0xFFFE)

    label('toggle_autorun')
    set_var(0x8026, 2)
    cmp_var(0x500F, 1); jump_eq('ar_turn_off')
    set_var(0x500F, 1); jump('main_loop')
    label('ar_turn_off')
    set_var(0x500F, 0); jump('main_loop')

    label('season_menu')
    set_var(0x8026, 1)
    set_var(0x8024, 0)
    msg(52)                          # "Choose a season (applies on next area change)."
    set_var(0x8025, 0)
    list_create(0x8024, 0x8025)
    list_add(53, 0)                  # Auto (DS Clock)
    list_add(54, 1)                  # Spring
    list_add(55, 2)                  # Summer
    list_add(56, 3)                  # Autumn
    list_add(57, 4)                  # Winter
    list_add(58, 5)                  # Back
    emit(struct.pack('<H', 0x00B0))  # ListMenuShow
    emit(struct.pack('<H', 0x003F))  # CloseMessage

    cmp_var(0x8025, 0); jump_eq('set_s0')
    cmp_var(0x8025, 1); jump_eq('set_s1')
    cmp_var(0x8025, 2); jump_eq('set_s2')
    cmp_var(0x8025, 3); jump_eq('set_s3')
    cmp_var(0x8025, 4); jump_eq('set_s4')
    jump('main_loop')                # Back (5) or B-cancel (0xFFFE)

    for sv in range(5):
        label(f'set_s{sv}')
        set_var(0x5014, sv)
        jump('main_loop')

    label('do_close')
    set_var(0x8026, 0)
    emit(struct.pack('<HHH', 0x0030, 0x002F, 0x0002))  # CloseWait, UnlockAll, End

    # Resolve all relative 32-bit jump offsets
    for patch_pos, target_lbl in fixups:
        next_ip = s10091_base + patch_pos + 4
        rel = labels[target_lbl] - next_ip
        struct.pack_into('<i', buf, patch_pos, rel)

    out = bytearray()
    out.extend(struct.pack('<IIH', 0x001E, s10091_base - 8, 0xFD13))
    out.extend(orig_1244[6:])
    assert len(out) == s10091_base
    out.extend(buf)
    return bytes(out)

# 16-byte Thumb-1 function entry hooks inside ARM9 Autoloads (Edge EXP + Difficulty Level Caps)
AL4_ENTRY_HOOK_SITES = [
    # (ram_addr, symbol_name, expected_first_4_bytes_hex)
    (0x02215754, 'Hook_EdgeEXP_ClampBattleExp',            '70b50e4b'),
    (0x022157B8, 'Hook_EdgeEXP_ClampExpAtLevel',           'f7b50b4d'),
    # In-Game Mega / Primal / Ultra / Gigantamax Pokédex Form Count (self-gated on bank 442 str_cnt >= 1401)
    (0x021FD250, 'Hook_Dex_GetFormCount',                  '002310b5'),
]
AL4_BL_HOOK_SITES = [
    # (ram_addr, symbol_name, expected_orig_target)
    (0x021FD76E, 'Hook_Dex_RegisterForm',                  0x021FD274),
    (0x021FD7AE, 'Hook_Dex_RegisterForm',                  0x021FD274),
    (0x021FF26A, 'Hook_Dex_FormMsgId',                     0x021FE1CC),
    (0x021FF3DE, 'Hook_Dex_FormMsgId',                     0x021FE1CC),
]
AL4_PTR_HOOK_SITES = [
    # (ptr_ram_addr, expected_orig_fn_ptr, target_sym_name) — Thumb bit | 1 applied
    # Boundless Black 2 intro trainer skin picker (AL[4] @ 0x02215800):
    # literal pool ptr to GFL_G3DManagerNewScene (0x02049E01 -> Hook_IntroG3d_NewScene | 1)
    (0x02215884, 0x02049E01, 'Hook_IntroG3d_NewScene'),
]
AL6_ENTRY_HOOK_SITES = [
    (0x02232088, 'Hook_Collection_GetOptionFlags',         '064b10b5'),
    (0x0223308C, 'Hook_Difficulty_GetLevelCap',            '10b5fef7'),
    (0x022330A4, 'Hook_DexNav_ClampLevel',                 '10b50400'),
    # Battle Info HUD Redesign (replaces Collection r27 type icons + move effectiveness pills)
    (0x022331AC, 'Hook_BattleInfo_GaugeUpdate',            'f0b58b4b'),
    (0x02233464, 'Hook_BattleInfo_GaugeExit',              '074b10b5'),
    (0x022334A4, 'Hook_BattleInfo_DrawMoveTiles',          'ac23f0b5'),
]
# Repurpose Collection Options row 15 (bit 11: LEVEL CAP -> 3D BACKDROPS) in AL[6] string pointer table
AL6_OPTION_PTR_PATCHES = [
    # (ptr_ram_addr, expected_orig_ptr, target_sym_name)
    (0x02234F04, 0x02234D54, 'OPT_STR_3D_TITLE'),
    (0x02234F08, 0x02234D6A, 'OPT_STR_3D_DESC'),
]

# 4-byte OV 170 opcode table function pointer hooks (Enemy Battle AI VM)
OV170_OPCODE_HOOKS = [
    # (opcode_idx, symbol_name, expected_orig_fn_addr_without_thumb_bit)
    (44,  'Hook_AI_Op44_IfTypeEff',          0x02180658),
    (46,  'Hook_AI_Op46_OppOutspeedsAndKOs', 0x021806BC),
    (66,  'Hook_AI_Op66_TargetWeakDmg',      0x02180B34),
    (68,  'Hook_AI_Op68_SleepTurnsRemain',   0x02180B8C),
    (81,  'Hook_AI_Op81_IfTargetIsAlly',     0x02180D68),
    (89,  'Hook_AI_Op89_AllOppsFasterOrTied',0x02180F9C),
    (94,  'Hook_AI_Op94_TargetAttackerCat',  0x02181144),
    (96,  'Hook_AI_Op96_MoveKOsCheck',       0x0218119C),
    (100, 'Hook_AI_Op100_NoOppDealsThirdHP', 0x0218138C),
    (105, 'Hook_AI_Op105_OppKOsOr2HKOs',     0x02181448),
]

# Cascade White -> Boundless Black 2 ID remapping for a/1/6/9[0, 1, 2, 3, 7]
CW_TO_BB2_MOVE_MAP = {
    21:  693,     # Brutal Swing
    25:  667,     # High Horsepower
    49:  0xFFFF,  # Scorching Swarm (CW custom)
    102: 917,     # Psychic Noise (BB2 v1.1.0 + Def v1.1.0.5)
    180: 591,     # Diamond Storm
    186: 577,     # Draining Kiss
    271: 0xFFFF,  # Weather Crash (CW custom)
    272: 839,     # Barb Barrage (BB2 v1.1.0 + Def v1.1.0.5)
    289: 837,     # Victory Dance (BB2 v1.1.0 + Def v1.1.0.5)
    295: 605,     # Dazzling Gleam
    301: 586,     # Boomburst
    316: 598,     # Eerie Impulse
    364: 590,     # Confide
    379: 572,     # Petal Blizzard
    384: 875,     # Psyblade (BB2 v1.1.0 + Def v1.1.0.5)
    385: 691,     # Clanging Scales (BB2 v1.1.0 + Def v1.1.0.5)
    485: 815,     # Scorching Sands
    493: 707,     # Stomping Tantrum
}

CW_TO_BB2_ABIL_MAP = {
    6:   171,     # Bulletproof
    12:  206,     # Galvanize
    15:  0xFFFF,  # Thunder Armor (CW custom)
    21:  273,     # Well-Baked Body
    51:  274,     # Wind Rider
    77:  202,     # Slush Rush
    102: 169,     # Fur Coat
    105: 0xFFFF,  # Moisturize (CW custom)
    140: 0xFFFF,  # Permafrost (CW custom)
}

CW_TO_BB2_ITEM_MAP = {
    160: 0xFFFF,  # Maranga Berry (not in BB2)
    162: 0xFFFF,  # Kee Berry (not in BB2)
    206: 0xFFFF,  # Roseli Berry (not in BB2)
    223: 0xFFFF,  # Ability Drill (CW custom)
    291: 815,     # Weakness Policy
    293: 816,     # Safety Goggles
    305: 0xFFFF,  # Tera W-Policy (CW custom)
    310: 0xFFFF,  # Tera Drill (CW custom)
}

CW_AI_OPCODE_INFO = {
    0:(2,True),  1:(2,True),  2:(2,True),  3:(2,True),  4:(1,False), 5:(3,True),
    6:(3,True),  7:(3,True),  8:(3,True),  9:(2,True),  10:(2,True), 11:(3,True),
    12:(3,True), 13:(2,True), 14:(2,True), 15:(3,True), 16:(3,True), 17:(3,True),
    18:(3,True), 19:(2,True), 20:(2,True), 21:(2,True), 22:(2,True), 23:(2,True),
    24:(2,True), 25:(2,True), 26:(2,True), 27:(2,True), 28:(2,True), 29:(1,True),
    30:(1,True), 31:(0,False),32:(1,False),33:(0,False),34:(1,False),35:(1,False),
    36:(2,True), 37:(2,True), 38:(2,True), 39:(1,False),40:(0,False),41:(0,False),
    42:(1,False),43:(0,False),44:(2,True), 45:(2,True), 46:(2,True), 47:(0,False),
    48:(2,True), 49:(2,True), 50:(4,True), 51:(4,True), 52:(4,True), 53:(4,True),
    54:(2,True), 55:(2,True), 56:(3,True), 57:(3,True), 58:(3,True), 59:(3,True),
    60:(0,False),61:(0,False),62:(0,False),63:(0,False),64:(1,False),65:(1,False),
    66:(1,True), 67:(1,False),68:(1,True), 69:(0,False),70:(0,False),71:(1,False),
    72:(0,False),73:(0,False),74:(0,False),75:(1,False),76:(1,True), 77:(0,False),
    78:(2,True), 79:(1,True), 80:(1,True), 81:(1,True), 82:(2,False),83:(2,False),
    84:(2,True), 85:(3,True), 86:(2,True), 87:(2,False),88:(2,True), 89:(1,True),
    90:(1,False),91:(0,False),92:(2,True), 93:(0,False),94:(0,False),95:(1,False),
    96:(1,True), 97:(2,True), 98:(1,True), 99:(3,True), 100:(1,True),101:(2,False),
    102:(0,False),103:(0,False),104:(0,False),105:(1,True),106:(2,True),107:(2,True),
    108:(1,False),109:(2,True),110:(1,False),111:(2,True),112:(2,True),113:(2,True),
    114:(2,True),115:(3,True),116:(2,True),117:(2,True),118:(2,True),119:(2,True),
}

AI_RESULT_SETTERS = {
    35: 'MOVE', 40: 'MOVE',
    41: 'EFFECT',
    42: 'ABILITY',
    64: 'ITEM',
    65: 'ITEM_EFF', 90: 'ITEM_EFF',
    32: 'TYPE', 33: 'TYPE',
    31: 'OTHER', 34: 'OTHER', 39: 'OTHER', 47: 'OTHER', 67: 'OTHER',
    69: 'OTHER', 70: 'OTHER', 71: 'OTHER', 73: 'OTHER', 74: 'OTHER',
    75: 'OTHER', 82: 'OTHER', 83: 'OTHER', 87: 'OTHER', 91: 'OTHER',
    93: 'OTHER', 94: 'OTHER', 95: 'OTHER', 101: 'OTHER', 108: 'OTHER', 110: 'OTHER',
}


def blz_decompress(raw: bytes) -> bytes:
    """Standard NDS MIi_UncompressBackward (handles non-0xFF padding bytes)."""
    size_and_top, extra = struct.unpack_from('<II', raw, len(raw) - 8)
    top = size_and_top >> 24
    bottom = size_and_top & 0xFFFFFF
    out_len = len(raw) + extra
    out = bytearray(out_len)
    pe = len(raw) - bottom
    out[:pe] = raw[:pe]
    src, dst = len(raw) - top, out_len
    while src > pe:
        src -= 1
        fl = raw[src]
        for _ in range(8):
            if src <= pe:
                break
            if fl & 0x80:
                src -= 2
                b1, b2 = raw[src + 1], raw[src]
                ln = (b1 >> 4) + 3
                dp = (((b1 & 0xF) << 8) | b2) + 3
                for _ in range(ln):
                    dst -= 1
                    out[dst] = out[dst + dp]
            else:
                src -= 1
                dst -= 1
                out[dst] = raw[src]
            fl <<= 1
    return bytes(out)


def encode_thumb_bl(src_addr: int, dst_addr: int) -> bytes:
    """Encode a 32-bit Thumb-1 BL instruction from src_addr to dst_addr."""
    disp = dst_addr - (src_addr + 4)
    assert -(1 << 22) <= disp < (1 << 22), f'BL out of range: {src_addr:#x} -> {dst_addr:#x} (disp={disp:#x})'
    assert (disp & 1) == 0, f'BL unaligned disp {disp:#x}'
    hi = 0xF000 | ((disp >> 12) & 0x7FF)
    lo = 0xF800 | ((disp >> 1) & 0x7FF)
    return struct.pack('<HH', hi, lo)


def decode_thumb_bl(src_addr: int, raw4: bytes) -> int:
    h1, h2 = struct.unpack('<HH', raw4)
    assert (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800, f'Not a Thumb BL at {src_addr:#x}: {raw4.hex()}'
    imm_hi = h1 & 0x7FF
    if imm_hi & 0x400:
        imm_hi -= 0x800
    imm_lo = h2 & 0x7FF
    return src_addr + 4 + ((imm_hi << 12) | (imm_lo << 1))


def encode_thumb_safe_jump(entry_addr: int, dst_addr: int) -> bytes:
    """Encode a 16-byte register/stack-preserving Thumb-1 jump for a 4-byte-aligned function entry."""
    assert (entry_addr & 3) == 0, f'Entry hook must be 4-byte aligned: {entry_addr:#x}'
    return struct.pack('<6HI', 0xB401, 0x4802, 0x4684, 0xBC01, 0x4760, 0x46C0, dst_addr | 1)


def remap_ow_target(addr: int, with_nuzlocke: bool = False) -> int:
    """Relocate a BB2 v1.0.9 Overworld Encounters code/data/BSS address to its BB2 v1.0.10 location."""
    if OW_OLD_AL6_BASE <= addr < OW_OLD_AL6_BASE + OW_AL6_SIZE:
        return (addr - OW_OLD_AL6_BASE) + OW_NEW_AL6_BASE
    if OW_OLD_AL7_BASE <= addr < OW_OLD_AL7_BASE + OW_AL7_SIZE:
        return (addr - OW_OLD_AL7_BASE) + OW_NEW_AL7_BASE
    if OW_OLD_BSS_BASE <= addr < OW_OLD_BSS_BASE + OW_BSS_SIZE:
        return (addr - OW_OLD_BSS_BASE) + OW_NEW_BSS_BASE
    if addr == CLEAN_WILD_BATTLE_FN:
        return COL_WILD_BATTLE_HOOK if with_nuzlocke else CLEAN_WILD_BATTLE_FN
    if addr in OW_AL4_V9_TO_V10:
        return OW_AL4_V9_TO_V10[addr]
    # Ensure no unmapped v1.0.9 Autoload[4] reference slips through!
    assert not (0x021FD080 <= addr < 0x02221680), f'Unmapped v1.0.9 AL4/OW address {addr:#010x}!'
    return addr


def relocate_ow_segment(raw: bytes, old_base: int, new_base: int, with_nuzlocke: bool = False) -> tuple[bytes, int, int]:
    """Relocate all Thumb BL instructions and PC-relative literal pool pointers in an OW segment."""
    buf = bytearray(raw)
    sz = len(buf)
    assert (old_base & 3) == 0 and (new_base & 3) == 0

    # 1. Identify all literal pool word addresses referenced by ldr rN, [pc, #imm]
    lit_words = set()
    for off in range(0, sz - 1, 2):
        h = struct.unpack_from('<H', buf, off)[0]
        if (h & 0xF800) == 0x4800:
            t = ((old_base + off + 4) & ~3) + ((h & 0xFF) << 2)
            if old_base <= t <= old_base + sz - 4:
                lit_words.add(t - old_base)

    # 2. Relocate all Thumb BL instructions outside literal pools
    bl_count = 0
    for off in range(0, sz - 3, 2):
        if off in lit_words or (off - 2) in lit_words:
            continue
        h1, h2 = struct.unpack_from('<HH', buf, off)
        if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
            old_t = decode_thumb_bl(old_base + off, bytes(buf[off:off + 4]))
            new_t = remap_ow_target(old_t, with_nuzlocke=with_nuzlocke)
            buf[off:off + 4] = encode_thumb_bl(new_base + off, new_t)
            assert decode_thumb_bl(new_base + off, bytes(buf[off:off + 4])) == new_t
            bl_count += 1

    # 3. Relocate all 32-bit addresses inside literal pools
    ptr_relocs = 0
    for off in sorted(lit_words):
        v = struct.unpack_from('<I', buf, off)[0]
        thumb = v & 1
        a = v & ~1
        if 0x01FF8000 <= a < 0x02400000:
            new_a = remap_ow_target(a, with_nuzlocke=with_nuzlocke)
            if new_a != a:
                struct.pack_into('<I', buf, off, new_a | thumb)
                ptr_relocs += 1

    return bytes(buf), bl_count, ptr_relocs


def apply_bps_patch(src_path: str, bps_path: str, dst_path: str, expected_sha256: str | None = None) -> None:
    """Apply a BPS1 binary patch (pure Python, no external flips required) with SHA-256 cache check."""
    if os.path.exists(dst_path) and expected_sha256:
        h = hashlib.sha256()
        with open(dst_path, 'rb') as f:
            for chunk in iter(lambda: f.read(1 << 20), b''):
                h.update(chunk)
        if h.hexdigest() == expected_sha256:
            print(f'  Reusing cached {dst_path} (SHA-256 verified)')
            return

    with open(src_path, 'rb') as f:
        src = f.read()
    with open(bps_path, 'rb') as f:
        patch = f.read()
    assert patch[:4] == b'BPS1', f'Invalid BPS header in {bps_path}'

    pos = 4
    def read_num() -> int:
        nonlocal pos
        data = 0
        shift = 1
        while True:
            x = patch[pos]
            pos += 1
            data += (x & 0x7F) * shift
            if x & 0x80:
                return data
            shift <<= 7
            data += shift

    src_sz = read_num()
    dst_sz = read_num()
    meta_sz = read_num()
    pos += meta_sz
    assert src_sz == len(src), f'BPS source size mismatch: {src_sz} != {len(src)}'

    end_pos = len(patch) - 12
    dst = bytearray(dst_sz)
    out_off = 0
    src_rel = 0
    dst_rel = 0
    while pos < end_pos:
        cmd = read_num()
        action = cmd & 3
        length = (cmd >> 2) + 1
        if action == 0:  # SourceRead
            dst[out_off:out_off + length] = src[out_off:out_off + length]
            out_off += length
        elif action == 1:  # TargetRead
            dst[out_off:out_off + length] = patch[pos:pos + length]
            pos += length
            out_off += length
        elif action == 2:  # SourceCopy
            d = read_num()
            src_rel += -(d >> 1) if (d & 1) else (d >> 1)
            dst[out_off:out_off + length] = src[src_rel:src_rel + length]
            src_rel += length
            out_off += length
        else:  # TargetCopy
            d = read_num()
            dst_rel += -(d >> 1) if (d & 1) else (d >> 1)
            for _ in range(length):
                dst[out_off] = dst[dst_rel]
                out_off += 1
                dst_rel += 1

    assert out_off == dst_sz, f'BPS output size mismatch: {out_off} != {dst_sz}'
    actual_sha = hashlib.sha256(dst).hexdigest()
    if expected_sha256:
        assert actual_sha == expected_sha256, (
            f'BPS output SHA-256 mismatch: {actual_sha} != {expected_sha256}'
        )
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with open(dst_path, 'wb') as f:
        f.write(dst)
    print(f'  Applied {bps_path} -> {dst_path} ({len(dst):,} B, SHA-256 verified)')


def get_def_moves_base(with_nuzlocke: bool = False) -> int:
    return DEF_MOVES_BASE_AL9 if with_nuzlocke else DEF_MOVES_BASE_IN_AL6


def remap_def_move_addr(addr: int, def_moves_base: int = DEF_MOVES_BASE_AL9) -> int:
    """Relocate a Definitive Edition move-handler/table address to def_moves_base."""
    for name, _, _, old_base, sz, rel_off, _, _, _, _ in DEF_MOVE_BLOBS:
        if old_base <= addr < old_base + sz:
            return (addr - old_base) + (def_moves_base + rel_off)
        if name == 'DEF_AL13_TMTBL' and addr == old_base + sz:
            return (def_moves_base + rel_off) + sz
    assert not (DEF_CUSTOM_RAM_LO <= addr < DEF_CUSTOM_RAM_HI), (
        f'Unmapped Definitive custom RAM address {addr:#010x} (belongs to non-move feature)!'
    )
    return addr


def relocate_def_move_blob(raw: bytes, old_base: int, new_base: int,
                           code_start: int, code_end: int,
                           def_moves_base: int = DEF_MOVES_BASE_IN_AL6) -> tuple[bytes, int, int]:
    """Relocate Thumb BL instructions and literal pool pointers inside a Definitive move blob."""
    buf = bytearray(raw)
    sz = len(buf)
    assert (old_base & 3) == 0 and (new_base & 3) == 0

    lit_words = set()
    for off in range(code_start, code_end - 1, 2):
        h = struct.unpack_from('<H', buf, off)[0]
        if (h & 0xF800) == 0x4800:
            t = ((old_base + off + 4) & ~3) + ((h & 0xFF) << 2)
            if old_base <= t <= old_base + sz - 4:
                lit_words.add(t - old_base)

    bl_count = 0
    for off in range(code_start, code_end - 3, 2):
        if off in lit_words or (off - 2) in lit_words:
            continue
        h1, h2 = struct.unpack_from('<HH', buf, off)
        if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
            old_t = decode_thumb_bl(old_base + off, bytes(buf[off:off + 4]))
            new_t = remap_def_move_addr(old_t, def_moves_base=def_moves_base)
            buf[off:off + 4] = encode_thumb_bl(new_base + off, new_t)
            assert decode_thumb_bl(new_base + off, bytes(buf[off:off + 4])) == new_t
            bl_count += 1

    ptr_relocs = 0
    for off in sorted(lit_words):
        v = struct.unpack_from('<I', buf, off)[0]
        thumb = v & 1
        a = v & ~1
        if 0x01FF8000 <= a < 0x02400000:
            new_a = remap_def_move_addr(a, def_moves_base=def_moves_base)
            if new_a != a:
                struct.pack_into('<I', buf, off, new_a | thumb)
                ptr_relocs += 1

    return bytes(buf), bl_count, ptr_relocs


def build_definitive_moves_al9(segs_def: list, def_moves_base: int = DEF_MOVES_BASE_IN_AL6) -> bytearray:
    """Extract and relocate the 5 self-contained Definitive Edition move/TM blobs to def_moves_base."""
    al9_image = bytearray(DEF_MOVES_TOTAL_SIZE)
    for name, seg_idx, src_off, old_base, sz, rel_off, c_start, c_end, exp_bls, exp_ptrs in DEF_MOVE_BLOBS:
        new_base = def_moves_base + rel_off
        seg_addr, seg_data, _, _ = segs_def[seg_idx]
        assert seg_addr + src_off == old_base, f'{name}: expected {old_base:#x}, got {seg_addr + src_off:#x}'
        raw = bytes(seg_data[src_off : src_off + sz])
        assert len(raw) == sz, f'{name}: truncated blob {len(raw):#x} < {sz:#x}'
        rel, bl_cnt, ptr_cnt = relocate_def_move_blob(raw, old_base, new_base, c_start, c_end, def_moves_base=def_moves_base)
        assert bl_cnt == exp_bls and ptr_cnt == exp_ptrs, (
            f'{name}: unexpected relocs (bls={bl_cnt} vs {exp_bls}, ptrs={ptr_cnt} vs {exp_ptrs})'
        )
        al9_image[rel_off : rel_off + sz] = rel
        print(f'  Relocated {name:14s}: {old_base:#010x} -> {new_base:#010x} ({sz:#05x} B, {bl_cnt} BLs, {ptr_cnt} ptrs)')
    return al9_image


def load_ost_patch_data() -> dict:
    """Parse the embedded JSON data payload C from patches/ost_patch_page.html."""
    with open(OST_HTML_PATH, 'r', encoding='utf-8') as f:
        html = f.read()
    m = re.search(r'const C=(\{[\s\S]*?\});\s*const \$=', html)
    assert m, f'Could not parse OST patch JSON from {OST_HTML_PATH}'
    return json.loads(m.group(1))


def build_ost_sdat(old_sdat: bytes, ost_c: dict) -> bytes:
    """Rebuild and deduplicate swan_sound_data.sdat for BB2 v1.1.0 using OST patch's v11 manifest."""
    v11_s = ost_c['v11']['sound']
    sh = hashlib.sha256(old_sdat).hexdigest()
    assert sh == v11_s['oldHash'], f'Unrecognized v1.1.0 source SDAT SHA-256: {sh}'
    meta = base64.b64decode(v11_s['meta'])
    tail = base64.b64decode(ost_c['tail'])
    assert hashlib.sha256(meta).hexdigest() == v11_s['metaHash']
    assert hashlib.sha256(tail).hexdigest() == ost_c['tailHash']

    out = bytearray(v11_s['size'])
    out[:len(meta)] = meta
    cursor = len(meta)
    for source, off, length, dst in v11_s['manifest']:
        assert dst >= cursor and length > 0 and source in (0, 1)
        chunk = old_sdat[off : off + length] if source == 0 else tail[off : off + length]
        assert len(chunk) == length
        out[dst : dst + length] = chunk
        cursor = dst + length
    assert cursor <= v11_s['size']
    out_sdat = bytes(out)
    out_hash = hashlib.sha256(out_sdat).hexdigest()
    assert out_hash == v11_s['hash'], f'Compacted v1.1.0 SDAT mismatch: sha256={out_hash}'
    print(f'  Rebuilt swan_sound_data.sdat (v1.1.0): {len(old_sdat):,} -> {len(out_sdat):,} B ({len(v11_s["manifest"])} chunks, SHA-256 verified)')
    return out_sdat


def build_ow_encounters_blobs(with_nuzlocke: bool = False) -> tuple[bytes, bytes]:
    """Build the relocated Overworld Encounters AL6 (for Autoload[8]) and AL7 (for Autoload[7])."""
    with open('patches/ow_encounters_al6.bin', 'rb') as f:
        raw6 = f.read()
    with open('patches/ow_encounters_al7.bin', 'rb') as f:
        raw7 = f.read()
    assert len(raw6) == OW_AL6_SIZE and len(raw7) == OW_AL7_SIZE

    rel6, bl6, ptr6 = relocate_ow_segment(raw6, OW_OLD_AL6_BASE, OW_NEW_AL6_BASE, with_nuzlocke=with_nuzlocke)
    rel7, bl7, ptr7 = relocate_ow_segment(raw7, OW_OLD_AL7_BASE, OW_NEW_AL7_BASE, with_nuzlocke=with_nuzlocke)
    assert bl6 == 29 and bl7 == 14, f'Unexpected OW BL counts: {bl6}, {bl7}'
    print(f'  Relocated Overworld Encounters AL6 -> {OW_NEW_AL6_BASE:#010x} ({bl6} BLs, {ptr6} ptrs)')
    print(f'  Relocated Overworld Encounters AL7 -> {OW_NEW_AL7_BASE:#010x} ({bl7} BLs, {ptr7} ptrs)')
    print(f'  Allocated Overworld Encounters BSS -> {OW_NEW_BSS_BASE:#010x} ({OW_BSS_SIZE:#x} bytes via AL[7].bss)')
    return rel6, rel7


def _find_llvm_nm() -> str:
    candidates = [
        os.environ.get('LLVM_NM'),
        shutil.which('llvm-nm'),
        os.path.expanduser('~/.swiftly/bin/llvm-nm'),
        '/opt/homebrew/opt/llvm/bin/llvm-nm',
        '/usr/local/opt/llvm/bin/llvm-nm',
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    raise FileNotFoundError('llvm-nm not found; set LLVM_NM or add LLVM binutils to PATH')


def load_payload_symbols() -> dict[str, int]:
    syms = {}
    for elf_path in ('build/payload.elf', 'build/pokedex_ext.elf'):
        out = subprocess.check_output([_find_llvm_nm(), '-n', elf_path], text=True)
        for line in out.splitlines():
            parts = line.split()
            if len(parts) == 3:
                syms[parts[2]] = int(parts[0], 16)
    # Add relocated Overworld Encounters entry points
    syms['Hook_OW_SpriteHook']    = OW_NEW_AL6_BASE + (0x0221F414 - OW_OLD_AL6_BASE)
    syms['Hook_OW_FieldTick']     = OW_NEW_AL6_BASE + (0x0221F470 - OW_OLD_AL6_BASE)
    syms['Hook_OW_FieldInit']     = OW_NEW_AL6_BASE + (0x0221FD1C - OW_OLD_AL6_BASE)
    syms['Hook_OW_WildEncounter'] = OW_NEW_AL6_BASE + (0x0221FDA4 - OW_OLD_AL6_BASE)
    return syms


def remap_ai_script(raw: bytes, script_idx: int) -> tuple[bytes, int]:
    """CFG-traverse a Cascade White Battle AI script and remap CW-repurposed IDs to BB2 IDs in-place."""
    buf = bytearray(raw)
    visited = set()
    work = [(0, 'NONE')]
    patches: dict[int, tuple[str, int, int]] = {}

    def record(off: int, kind: str, old_val: int):
        mp = {'MOVE': CW_TO_BB2_MOVE_MAP, 'ABILITY': CW_TO_BB2_ABIL_MAP, 'ITEM': CW_TO_BB2_ITEM_MAP}[kind]
        if old_val in mp:
            new_val = mp[old_val]
            if off in patches:
                assert patches[off] == (kind, old_val, new_val)
            else:
                patches[off] = (kind, old_val, new_val)

    while work:
        pc, rk = work.pop()
        while (pc, rk) not in visited:
            assert 0 <= pc and pc + 2 <= len(buf)
            visited.add((pc, rk))
            op = struct.unpack_from('<H', buf, pc)[0]
            assert op in CW_AI_OPCODE_INFO
            n, jumps = CW_AI_OPCODE_INFO[op]
            assert pc + 2 + 4 * n <= len(buf)
            args = [struct.unpack_from('<i', buf, pc + 2 + 4 * i)[0] for i in range(n)]
            next_pc = pc + 2 + 4 * n

            if op in AI_RESULT_SETTERS:
                rk = AI_RESULT_SETTERS[op]

            if op in (56, 57):
                record(pc + 6, 'MOVE', args[1])
            elif op == 83:
                record(pc + 6, 'ABILITY', args[1])
            elif op == 85:
                record(pc + 6, 'ITEM', args[1])
            elif op in (19, 20, 21, 22, 23, 24, 36, 37):
                if rk in ('MOVE', 'ABILITY', 'ITEM'):
                    record(pc + 2, rk, args[0])
            elif op in (27, 28):
                taddr = (pc + 6) + args[0]
                tp = taddr
                while tp + 4 <= len(buf):
                    v = struct.unpack_from('<I', buf, tp)[0]
                    if v == 0xFFFFFFFF:
                        break
                    if rk in ('MOVE', 'ABILITY', 'ITEM'):
                        record(tp, rk, v)
                    tp += 4
                work.append((next_pc + args[1], rk))
                pc = next_pc
                continue

            if op == 115:
                taddr = next_pc + args[2]
                count = args[1]
                for k in range(count + 1):
                    if taddr + 4 * k + 4 <= len(buf):
                        rel = struct.unpack_from('<i', buf, taddr + 4 * k)[0]
                        work.append((taddr + rel, rk))
                break
            elif op == 76:
                pc = next_pc + args[0]
            elif op == 77:
                break
            else:
                if jumps and n > 0:
                    work.append((next_pc + args[-1], rk))
                pc = next_pc

    for off, (kind, old_v, new_v) in sorted(patches.items()):
        cur = struct.unpack_from('<I', buf, off)[0]
        assert cur == old_v
        struct.pack_into('<I', buf, off, new_v)

    # Fix upstream Cascade White dead-AND bug in Basic AI a/1/6/9[0] @ 0x0246..0x0259:
    # `GetAbility(0); IfNotEqual(157, +122); IfNotEqual(142, +112)` could never be true
    # (no mon has both Sap Sipper 157 and Overcoat 142 simultaneously), rendering the entire
    # Sap Sipper powder-move penalty block unreachable. Overcoat is already handled at 0x016A.
    if script_idx == 0 and len(buf) >= 0x025A:
        op1, ab1 = struct.unpack_from('<HI', buf, 0x0246)
        op2, ab2 = struct.unpack_from('<HI', buf, 0x0250)
        if op1 == 22 and ab1 == 157 and op2 == 22 and ab2 == 142:
            struct.pack_into('<I', buf, 0x0252, 157)

    return bytes(buf), len(patches)


def extract_autoloads(a9: bytes, base_ram: int = 0x02004000):
    """Parse ARM9 moduleParams and return (mp_off, mp_fields, list of [addr, data, sinit, bss])."""
    mp_magic_off = a9.find(b'\x21\x06\xc0\xde\xde\xc0\x06\x21')
    assert mp_magic_off >= 0x1C
    mp_off = mp_magic_off - 0x1C
    mp_fields = struct.unpack_from('<7I', a9, mp_off)
    al_list_start, al_list_end, al_data_start = mp_fields[:3]
    al_tbl = a9[al_list_start - base_ram : al_list_end - base_ram]
    cur = al_data_start - base_ram
    segs = []
    for i in range(0, len(al_tbl), 16):
        addr, sz, sinit, bss = struct.unpack_from('<4I', al_tbl, i)
        segs.append([addr, bytearray(a9[cur : cur + sz]), sinit, bss])
        cur += sz
    assert cur == al_list_start - base_ram
    return mp_off, mp_fields, segs


def patch_arm9(rom_col: ndspy.rom.NintendoDSRom, rom_clean: ndspy.rom.NintendoDSRom,
               rom_def: ndspy.rom.NintendoDSRom, payload_bytes: bytes,
               ow_al6: bytes, ow_al7: bytes, ost_c: dict, syms: dict[str, int],
               with_nuzlocke: bool = False) -> int:
    """
    Start from Boundless Collection r26 ARM9 (AL[0..6]), optionally strip Nuzlocke
    hooks/code/rodata in Layer 1 Base (reclaiming +4 KB Main RAM by placing Definitive
    moves directly inside AL[6] @ 0x02235080..0x02235F20), merge OST AL[4] + Definitive
    moves AL[4]/AL[5] + OW Encounters + Payload, and update ArenaLo & NDS Heap 1.
    """
    base_ram = rom_col.arm9RamAddress
    assert base_ram == 0x02004000
    def_moves_base = get_def_moves_base(with_nuzlocke)

    # Parse clean BB2 v1.1.0, OST v1.1.0, Definitive v1.1.0.5, and Collection r27 ARM9 autoloads
    a9_clean = blz_decompress(bytes(rom_clean.arm9))
    ost_v11 = ost_c['v11']
    ost_arm_comp = base64.b64decode(ost_v11['arm'])
    assert hashlib.sha256(ost_arm_comp).hexdigest() == ost_v11['newArmHash']
    a9_ost = blz_decompress(ost_arm_comp)
    raw_def_a9 = bytes(rom_def.arm9)
    def_mp_off = raw_def_a9.find(b'\x21\x06\xc0\xde\xde\xc0\x06\x21') - 0x1C
    def_comp_end = struct.unpack_from('<I', raw_def_a9, def_mp_off + 20)[0]
    a9_def = blz_decompress(raw_def_a9) if def_comp_end else raw_def_a9
    a9_col = bytearray(bytes(rom_col.arm9))

    _, _, segs_clean = extract_autoloads(a9_clean, base_ram)
    _, _, segs_ost   = extract_autoloads(a9_ost, base_ram)
    _, _, segs_def   = extract_autoloads(a9_def, base_ram)
    mp_off, mp_fields, segs_col = extract_autoloads(bytes(a9_col), base_ram)
    al_list_start, al_list_end, al_data_start, bss_s, bss_e, comp_end, sdk_ver = mp_fields
    assert comp_end == 0 and len(segs_col) == 7 and len(segs_def) == 14
    assert segs_col[6][0] == COL_AL6_ADDR and len(segs_col[6][1]) == COL_AL6_SIZE
    print(f'ARM9 (Collection r27) before: len={len(a9_col):#x}, al_list=[{al_list_start:#x}..{al_list_end:#x}], 7 autoloads (with_nuzlocke={with_nuzlocke})')

    if not with_nuzlocke:
        # Revert Nuzlocke's 2 ARM9 static hooks (nuzlocke-recalc-hp, nuzlocke-recover)
        for addr, sz in NUZ_ARM9_STATIC_REVERTS:
            off = addr - base_ram
            a9_col[off : off + sz] = a9_clean[off : off + sz]
        # Revert Nuzlocke's 1-byte AL[4] edit @ 0x022154BC (0x0F -> 0x06)
        al4_nuz_off = NUZ_AL4_REVERT_ADDR - segs_col[4][0]
        assert segs_col[4][1][al4_nuz_off] == 0x0F and segs_clean[4][1][al4_nuz_off] == 0x06
        segs_col[4][1][al4_nuz_off] = segs_clean[4][1][al4_nuz_off]
        print('  Stripped Nuzlocke ARM9 hooks (0x0201dd9c, 0x02020ec8) + AL[4] @ 0x022154bc')

    # Patch ARM9 static entry hooks (Season Override + Overworld 0xE000 Transient Actor Save/Load Exclusion)
    for arm9_addr, sym_name, exp_hex in ARM9_ENTRY_HOOK_SITES:
        arm9_off = arm9_addr - base_ram
        assert bytes(a9_col[arm9_off : arm9_off + 4]).hex() == exp_hex, (
            f'ARM9 @ {arm9_addr:#x}: expected {exp_hex}, got {bytes(a9_col[arm9_off:arm9_off+4]).hex()}'
        )
        a9_col[arm9_off : arm9_off + 16] = encode_thumb_safe_jump(arm9_addr, syms[sym_name])
        print(f'  Patched ARM9 @ {arm9_addr:#010x}: ENTRY_JUMP -> {syms[sym_name]:#010x} ({sym_name})')

    for arm9_addr, sym_name, exp_tgt in ARM9_BL_HOOK_SITES:
        arm9_off = arm9_addr - base_ram
        orig_tgt = decode_thumb_bl(arm9_addr, bytes(a9_col[arm9_off : arm9_off + 4]))
        assert orig_tgt == exp_tgt, f'ARM9 @ {arm9_addr:#x}: expected BL {exp_tgt:#x}, got {orig_tgt:#x}'
        new_tgt = syms[sym_name]
        a9_col[arm9_off : arm9_off + 4] = encode_thumb_bl(arm9_addr, new_tgt)
        assert decode_thumb_bl(arm9_addr, bytes(a9_col[arm9_off : arm9_off + 4])) == new_tgt
        print(f'  Patched ARM9 @ {arm9_addr:#010x}: BL {orig_tgt:#010x} -> {new_tgt:#010x} ({sym_name})')

    for arm9_addr, sym_name, exp_bytes in ARM9_BLX_TO_BL_SITES:
        arm9_off = arm9_addr - base_ram
        assert bytes(a9_col[arm9_off : arm9_off + 4]) == exp_bytes, (
            f'ARM9 BLX @ {arm9_addr:#x}: expected {exp_bytes.hex()}, got {bytes(a9_col[arm9_off:arm9_off+4]).hex()}'
        )
        new_tgt = syms[sym_name]
        a9_col[arm9_off : arm9_off + 4] = encode_thumb_bl(arm9_addr, new_tgt)
        assert decode_thumb_bl(arm9_addr, bytes(a9_col[arm9_off : arm9_off + 4])) == new_tgt
        print(f'  Patched ARM9 @ {arm9_addr:#010x}: BLX -> BL {new_tgt:#010x} ({sym_name})')

    for arm9_addr, sym_name, exp_ptr in ARM9_PTR_HOOK_SITES:
        arm9_off = arm9_addr - base_ram
        orig_ptr = struct.unpack_from('<I', a9_col, arm9_off)[0]
        assert orig_ptr == exp_ptr, f'ARM9 ptr @ {arm9_addr:#x}: expected {exp_ptr:#x}, got {orig_ptr:#x}'
        new_ptr = syms[sym_name] | 1
        struct.pack_into('<I', a9_col, arm9_off, new_ptr)
        print(f'  Patched ARM9 ptr @ {arm9_addr:#010x}: {orig_ptr:#010x} -> {new_ptr:#010x} ({sym_name})')

    for arm9_addr, exp_b, new_b, desc in ARM9_BYTE_PATCHES:
        arm9_off = arm9_addr - base_ram
        assert bytes(a9_col[arm9_off : arm9_off + len(exp_b)]) == exp_b, (
            f'ARM9 @ {arm9_addr:#x} ({desc}): expected {exp_b.hex()}, got {bytes(a9_col[arm9_off:arm9_off+len(exp_b)]).hex()}'
        )
        a9_col[arm9_off : arm9_off + len(new_b)] = new_b
        print(f'  Patched ARM9 @ {arm9_addr:#010x}: {desc}')

    # Merge OST's AL[4] diff (in-place bytes + 0x670 appended bytes) onto Collection's AL[4] with 0-conflict check!
    al4_addr = segs_col[4][0]
    assert al4_addr == 0x021FD080 == segs_clean[4][0] == segs_ost[4][0] == segs_def[4][0]
    al4_clean = segs_clean[4][1]
    al4_ost   = segs_ost[4][1]
    al4_def   = segs_def[4][1]
    al4_col   = segs_col[4][1]
    assert len(al4_clean) == len(al4_col) == 0x24A74 and len(al4_ost) == 0x250E4
    ost_in_place = 0
    for i in range(len(al4_clean)):
        if al4_ost[i] != al4_clean[i]:
            assert al4_col[i] == al4_clean[i], f'AL[4] conflict between Collection and OST at {al4_addr + i:#010x}!'
            al4_col[i] = al4_ost[i]
            ost_in_place += 1
    al4_col.extend(al4_ost[len(al4_clean):])
    assert len(al4_col) == 0x250E4 and al4_addr + len(al4_col) == 0x02222164
    print(f'  Merged OST into AL[4]: {ost_in_place} in-place bytes + {len(al4_ost)-len(al4_clean):#x} B tail -> end 0x02222164 (0 conflicts)')

    # Merge Definitive Edition v1.1.0.5's moves/TM96-199 in-place AL[4] diff (skipping OW sprite hook @ 0x0220E48A..0x0220E48E)
    ow_skip_lo = OW_AL4_HOOK_ADDR - al4_addr
    ow_skip_hi = ow_skip_lo + 4
    def_al4_bytes = 0
    def_al4_touched_words = set()
    for i in range(len(al4_clean)):
        if ow_skip_lo <= i < ow_skip_hi:
            continue
        if al4_def[i] != al4_clean[i]:
            assert al4_col[i] == al4_clean[i], f'AL[4] conflict between Collection/OST and Definitive at {al4_addr + i:#010x}!'
            al4_col[i] = al4_def[i]
            def_al4_bytes += 1
            def_al4_touched_words.add(i & ~3)
    def_al4_ptrs = 0
    for woff in sorted(def_al4_touched_words):
        if woff + 4 <= len(al4_clean):
            v = struct.unpack_from('<I', al4_col, woff)[0]
            a = v & ~1
            if DEF_CUSTOM_RAM_LO <= a < DEF_CUSTOM_RAM_HI:
                struct.pack_into('<I', al4_col, woff, remap_def_move_addr(a, def_moves_base=def_moves_base) | (v & 1))
                def_al4_ptrs += 1
    assert def_al4_ptrs == 14, f'Expected 14 remapped AL[4] pointers for Definitive moves/TMs, got {def_al4_ptrs}'
    print(f'  Merged Definitive moves/TMs into AL[4]: {def_al4_bytes} bytes, {def_al4_ptrs} remapped ptrs (0 conflicts)')

    # Merge Definitive Edition's moves in-place AL[5] (ITCM) diff
    al5_addr = segs_col[5][0]
    assert al5_addr == 0x01FF93A0 == segs_clean[5][0] == segs_def[5][0]
    al5_clean = segs_clean[5][1]
    al5_def   = segs_def[5][1]
    al5_col   = segs_col[5][1]
    assert len(al5_clean) == len(al5_col) == len(al5_def) == 0x6C28
    def_al5_bytes = 0
    def_al5_touched = set()
    for i in range(len(al5_clean)):
        if al5_def[i] != al5_clean[i]:
            assert al5_col[i] == al5_clean[i], f'AL[5] conflict between Collection and Definitive at {al5_addr + i:#010x}!'
            al5_col[i] = al5_def[i]
            def_al5_bytes += 1
            def_al5_touched.add(i)
    def_al5_ptrs = 0
    for woff in sorted({i & ~3 for i in def_al5_touched}):
        if woff + 4 <= len(al5_clean):
            v = struct.unpack_from('<I', al5_col, woff)[0]
            a = v & ~1
            if DEF_CUSTOM_RAM_LO <= a < DEF_CUSTOM_RAM_HI:
                struct.pack_into('<I', al5_col, woff, remap_def_move_addr(a, def_moves_base=def_moves_base) | (v & 1))
                def_al5_ptrs += 1
    def_al5_bls = 0
    for hoff in sorted({i & ~1 for i in def_al5_touched}):
        if hoff + 4 <= len(al5_clean):
            h1, h2 = struct.unpack_from('<HH', al5_def, hoff)
            if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
                old_t = decode_thumb_bl(al5_addr + hoff, bytes(al5_def[hoff:hoff + 4]))
                if DEF_CUSTOM_RAM_LO <= old_t < DEF_CUSTOM_RAM_HI:
                    new_t = remap_def_move_addr(old_t, def_moves_base=def_moves_base)
                    al5_col[hoff:hoff + 4] = encode_thumb_bl(al5_addr + hoff, new_t)
                    assert decode_thumb_bl(al5_addr + hoff, bytes(al5_col[hoff:hoff + 4])) == new_t
                    def_al5_bls += 1
    assert def_al5_ptrs == 5 and def_al5_bls == 2, (
        f'Expected 5 ptrs & 2 BLs in AL[5], got ptrs={def_al5_ptrs}, bls={def_al5_bls}'
    )
    print(f'  Merged Definitive moves into AL[5] (ITCM): {def_al5_bytes} bytes, {def_al5_ptrs} ptrs, {def_al5_bls} BLs (0 conflicts)')

    # Patch Overworld Encounters sprite hook inside merged AL[4] @ 0x0220DD76
    hook_rel = OW_AL4_HOOK_ADDR - al4_addr
    orig_tgt = decode_thumb_bl(OW_AL4_HOOK_ADDR, bytes(al4_col[hook_rel:hook_rel + 4]))
    assert orig_tgt == OW_AL4_HOOK_ORIG, f'AL4 @ {OW_AL4_HOOK_ADDR:#x}: expected BL {OW_AL4_HOOK_ORIG:#x}, got {orig_tgt:#x}'
    new_tgt = syms['Hook_OW_SpriteHook']
    al4_col[hook_rel:hook_rel + 4] = encode_thumb_bl(OW_AL4_HOOK_ADDR, new_tgt)
    assert decode_thumb_bl(OW_AL4_HOOK_ADDR, bytes(al4_col[hook_rel:hook_rel + 4])) == new_tgt
    print(f'  Patched AL[4] @ {OW_AL4_HOOK_ADDR:#010x}: BL {orig_tgt:#010x} -> {new_tgt:#010x} (Hook_OW_SpriteHook)')

    # Patch Edge EXP + Mega Pokédex hooks inside AL[4]
    for addr, sym_name, expected_hex in AL4_ENTRY_HOOK_SITES:
        rel = addr - al4_addr
        assert bytes(al4_col[rel:rel + 4]).hex() == expected_hex, (
            f'AL[4] @ {addr:#x}: expected {expected_hex}, got {bytes(al4_col[rel:rel + 4]).hex()}'
        )
        al4_col[rel:rel + 16] = encode_thumb_safe_jump(addr, syms[sym_name])
        print(f'  Patched AL[4] @ {addr:#010x}: ENTRY_JUMP -> {syms[sym_name]:#010x} ({sym_name})')
    for addr, sym_name, exp_orig in AL4_BL_HOOK_SITES:
        rel = addr - al4_addr
        orig_t = decode_thumb_bl(addr, bytes(al4_col[rel:rel + 4]))
        assert orig_t == exp_orig, f'AL[4] @ {addr:#x}: expected BL {exp_orig:#x}, got {orig_t:#x}'
        new_t = syms[sym_name]
        al4_col[rel:rel + 4] = encode_thumb_bl(addr, new_t)
        assert decode_thumb_bl(addr, bytes(al4_col[rel:rel + 4])) == new_t
        print(f'  Patched AL[4] @ {addr:#010x}: BL {orig_t:#010x} -> {new_t:#010x} ({sym_name})')

    # Patch AL[4] function pointer hooks (e.g. intro trainer skin picker G3DManagerNewScene literal pool)
    for ptr_addr, exp_orig, sym_name in AL4_PTR_HOOK_SITES:
        rel = ptr_addr - al4_addr
        orig_ptr = struct.unpack_from('<I', al4_col, rel)[0]
        assert orig_ptr == exp_orig, f'AL[4] ptr @ {ptr_addr:#x}: expected {exp_orig:#x}, got {orig_ptr:#x}'
        new_ptr = syms[sym_name] | 1
        struct.pack_into('<I', al4_col, rel, new_ptr)
        print(f'  Patched AL[4] ptr @ {ptr_addr:#010x}: {orig_ptr:#010x} -> {new_ptr:#010x} ({sym_name})')

    # Patch Difficulty Level Cap + DexNav Cap + 3D Backdrops Options strings inside AL[6]
    al6_buf = segs_col[6][1]
    for addr, sym_name, expected_hex in AL6_ENTRY_HOOK_SITES:
        rel = addr - COL_AL6_ADDR
        assert bytes(al6_buf[rel:rel + 4]).hex() == expected_hex, (
            f'AL[6] @ {addr:#x}: expected {expected_hex}, got {bytes(al6_buf[rel:rel + 4]).hex()}'
        )
        al6_buf[rel:rel + 16] = encode_thumb_safe_jump(addr, syms[sym_name])
        print(f'  Patched AL[6] @ {addr:#010x}: ENTRY_JUMP -> {syms[sym_name]:#010x} ({sym_name})')
    for ptr_addr, exp_orig, sym_name in AL6_OPTION_PTR_PATCHES:
        rel = ptr_addr - COL_AL6_ADDR
        orig_ptr = struct.unpack_from('<I', al6_buf, rel)[0]
        assert orig_ptr == exp_orig, f'AL[6] ptr @ {ptr_addr:#x}: expected {exp_orig:#x}, got {orig_ptr:#x}'
        struct.pack_into('<I', al6_buf, rel, syms[sym_name])
        print(f'  Patched AL[6] ptr @ {ptr_addr:#010x}: {orig_ptr:#010x} -> {syms[sym_name]:#010x} ({sym_name})')
    for patch_addr, exp_b, new_b, desc in AL6_BYTE_PATCHES:
        rel = patch_addr - COL_AL6_ADDR
        assert bytes(al6_buf[rel : rel + len(exp_b)]) == exp_b, (
            f'AL[6] @ {patch_addr:#x} ({desc}): expected {exp_b.hex()}, got {bytes(al6_buf[rel:rel+len(exp_b)]).hex()}'
        )
        al6_buf[rel : rel + len(new_b)] = new_b
        print(f'  Patched AL[6] @ {patch_addr:#010x}: {desc}')

    # Build Autoload[7]: payload.bin [PAYLOAD_ADDR..OW_NEW_AL6_BASE] + OW AL6 [OW_NEW_AL6_BASE..OW_NEW_AL7_BASE] + OW AL7 [OW_NEW_AL7_BASE..OW_NEW_BSS_BASE] + .bss = OW_BSS
    al7_payload_slot = OW_NEW_AL6_BASE - PAYLOAD_ADDR
    assert len(payload_bytes) <= al7_payload_slot, (
        f'Payload len {len(payload_bytes):#x} exceeds slot {al7_payload_slot:#x}!'
    )
    al7_ow6_off = OW_NEW_AL6_BASE - PAYLOAD_ADDR
    al7_ow7_off = OW_NEW_AL7_BASE - PAYLOAD_ADDR
    assert al7_ow6_off + len(ow_al6) <= al7_ow7_off
    al7_image = bytearray(OW_NEW_BSS_BASE - PAYLOAD_ADDR)
    al7_image[0 : len(payload_bytes)] = payload_bytes
    al7_image[al7_ow6_off : al7_ow6_off + len(ow_al6)] = ow_al6
    al7_image[al7_ow7_off : al7_ow7_off + len(ow_al7)] = ow_al7
    assert len(al7_image) == OW_NEW_BSS_BASE - PAYLOAD_ADDR

    # Build Definitive Edition v1.1.0.5 moves + TM96-199 image in Autoload[8] @ DEF_MOVES_BASE_AL9 (0x0223FA00..0x02240BF0)
    def_moves_image = build_definitive_moves_al9(segs_def, def_moves_base=def_moves_base)
    if not with_nuzlocke:
        al6_buf = segs_col[6][1]
        c_lo = NUZ_AL6_DEAD_CODE_LO - COL_AL6_ADDR
        c_hi = NUZ_AL6_DEAD_CODE_HI - COL_AL6_ADDR
        r_lo = NUZ_AL6_DEAD_RODATA_LO - COL_AL6_ADDR
        r_hi = NUZ_AL6_DEAD_RODATA_HI - COL_AL6_ADDR
        al6_buf[c_lo:c_hi] = b'\x00' * (c_hi - c_lo)
        al6_buf[r_lo:r_hi] = b'\x00' * (r_hi - r_lo)
    assert OW_NEW_BSS_BASE + OW_BSS_SIZE <= DEF_MOVES_BASE_AL9
    new_arena_lo = (DEF_MOVES_BASE_AL9 + len(def_moves_image) + DEF_MOVES_BSS_SIZE + 0xFF) & ~0xFF  # 0x02241000
    heap1_target = NDS_HEAP1_NUZ_SIZE if with_nuzlocke else NDS_HEAP1_BASE_SIZE
    segs_final = segs_col + [
        [PAYLOAD_ADDR, al7_image, 0, OW_BSS_SIZE],
        [DEF_MOVES_BASE_AL9, def_moves_image, 0, DEF_MOVES_BSS_SIZE],
    ]

    # Patch ARM9 TrainerData_MakeParty hook pointer @ 0x020308C4 (0x02216AB9 -> Hook_TrainerParty_Difficulty)
    tr_hook_off = 0x020308C4 - base_ram
    orig_tr_ptr = struct.unpack_from('<I', a9_col, tr_hook_off)[0]
    assert orig_tr_ptr == 0x02216AB9, f'ARM9 @ 0x020308C4: expected 0x02216AB9, got {orig_tr_ptr:#x}'
    new_tr_ptr = syms['Hook_TrainerParty_Difficulty'] | 1
    struct.pack_into('<I', a9_col, tr_hook_off, new_tr_ptr)
    print(f'  Patched ARM9 @ 0x020308c4: {orig_tr_ptr:#010x} -> {new_tr_ptr:#010x} (Hook_TrainerParty_Difficulty)')

    # Update ArenaLo @ 0x0207B3F0 and NDS Heap 1 @ 0x0208EE70 in static section
    arena_off = ARENALO_ARM9_ADDR - base_ram
    old_arena = struct.unpack_from('<I', a9_col, arena_off)[0]
    assert old_arena == COL_ARENALO_ORIG, f'Unexpected Collection ArenaLo: {old_arena:#x}'
    struct.pack_into('<I', a9_col, arena_off, new_arena_lo)
    print(f'  Updated ArenaLo @ {ARENALO_ARM9_ADDR:#x}: {old_arena:#x} -> {new_arena_lo:#x} (+{new_arena_lo - old_arena:#x} bytes)')

    h1_off = NDS_HEAP1_SIZE_ADDR - base_ram
    old_h1 = struct.unpack_from('<I', a9_col, h1_off)[0]
    assert old_h1 == NDS_HEAP1_COL_SIZE, f'Unexpected Collection Heap 1 size: {old_h1:#x}'
    struct.pack_into('<I', a9_col, h1_off, heap1_target)
    print(f'  Adjusted NDS Heap 1 @ {NDS_HEAP1_SIZE_ADDR:#x}: {old_h1:#x} -> {heap1_target:#x} (-{old_h1 - heap1_target:#x} bytes)')

    new_a9 = bytearray(a9_col[:al_data_start - base_ram])
    new_al_table = bytearray()
    for idx, (addr, data, sinit, bss) in enumerate(segs_final):
        new_a9.extend(data)
        new_al_table.extend(struct.pack('<4I', addr, len(data), sinit, bss))
        print(f'  Autoload[{idx}]: ram={addr:#010x} size={len(data):#07x} init={sinit:#x} bss={bss:#x}')
    new_al_list_start = base_ram + len(new_a9)
    new_a9.extend(new_al_table)
    new_al_list_end = base_ram + len(new_a9)

    struct.pack_into('<7I', new_a9, mp_off,
                     new_al_list_start, new_al_list_end, al_data_start,
                     bss_s, bss_e, 0, sdk_ver)
    assert al_data_start + sum(len(s[1]) for s in segs_final) == new_al_list_start
    assert new_al_list_end < bss_e, f'ARM9 end {new_al_list_end:#x} collides with BSS end {bss_e:#x}'

    rom_col.arm9 = new_a9
    print(f'ARM9 after:  len={len(new_a9):#x}, al_list=[{new_al_list_start:#x}..{new_al_list_end:#x}], comp_end=0x0')
    return new_arena_lo


def patch_overlays(rom_col: ndspy.rom.NintendoDSRom, rom_clean: ndspy.rom.NintendoDSRom,
                   rom_def: ndspy.rom.NintendoDSRom, ost_c: dict, syms: dict[str, int],
                   rom_nuz: ndspy.rom.NintendoDSRom | None = None, with_nuzlocke: bool = False):
    """Decompress and patch overlays (stripping Nuzlocke hooks in Base, plus OST, Definitive moves, Battle Scan, 3D BGs, AI, OW)."""
    ost_v11 = ost_c['v11']
    ost_ov36_comp = base64.b64decode(ost_v11['overlay'])
    assert hashlib.sha256(ost_ov36_comp).hexdigest() == ost_v11['newOverlayHash']
    ost_ov36_decomp = blz_decompress(ost_ov36_comp)
    def_moves_base = get_def_moves_base(with_nuzlocke)

    tbl = bytearray(rom_col.arm9OverlayTable)
    tbl_clean = rom_clean.arm9OverlayTable
    tbl_def = rom_def.arm9OverlayTable
    tbl_nuz = rom_nuz.arm9OverlayTable if (rom_nuz is not None and not with_nuzlocke) else None
    bl_by_ov: dict[int, list] = {}
    for oid, addr, sym_name, expected_tgt in get_hook_sites(with_nuzlocke):
        bl_by_ov.setdefault(oid, []).append((addr, sym_name, expected_tgt))

    entry_by_ov: dict[int, list] = {}
    for oid, addr, sym_name, expected_hex in ENTRY_HOOK_SITES:
        entry_by_ov.setdefault(oid, []).append((addr, sym_name, expected_hex))

    byte_patches_by_ov: dict[int, list] = {}
    for oid, addr, exp_b, new_b, desc in OVERLAY_BYTE_PATCHES:
        byte_patches_by_ov.setdefault(oid, []).append((addr, exp_b, new_b, desc))

    ptr_hooks_by_ov: dict[int, list] = {}
    for oid, addr, sym_name, exp_ptr in OVERLAY_PTR_HOOKS:
        ptr_hooks_by_ov.setdefault(oid, []).append((addr, sym_name, exp_ptr))

    target_ovs = set(bl_by_ov) | set(entry_by_ov) | set(byte_patches_by_ov) | set(ptr_hooks_by_ov) | {166, 170}
    if not with_nuzlocke:
        target_ovs |= set(NUZ_STRIP_OVS)

    for off in range(0, len(tbl), 32):
        ovId, ramAddr, ramSize, bssSize, sInitS, sInitE, fileId, compFlags = struct.unpack_from('<8I', tbl, off)
        if ovId not in target_ovs:
            continue
        raw = bytes(rom_col.files[fileId])
        flags = compFlags >> 24
        data = bytearray(blz_decompress(raw) if (flags & 1) else raw)
        assert len(data) == ramSize

        if not with_nuzlocke and ovId in NUZ_STRIP_OVS:
            # Revert every byte modified by only-nuzlocke.xdelta back to clean BB2!
            _, _, _, _, _, _, fid_c, cf_c = struct.unpack_from('<8I', tbl_clean, off)
            _, _, _, _, _, _, fid_n, cf_n = struct.unpack_from('<8I', tbl_nuz, off)
            raw_c = bytes(rom_clean.files[fid_c])
            raw_n = bytes(rom_nuz.files[fid_n])
            clean_ov = blz_decompress(raw_c) if ((cf_c >> 24) & 1) else raw_c
            nuz_ov   = blz_decompress(raw_n) if ((cf_n >> 24) & 1) else raw_n
            assert len(clean_ov) == len(nuz_ov) == len(data)
            reverted = 0
            for i in range(len(clean_ov)):
                if nuz_ov[i] != clean_ov[i]:
                    data[i] = clean_ov[i]
                    reverted += 1
            print(f'  Stripped Nuzlocke from OV {ovId:3d}: reverted {reverted} bytes to clean BB2')

        if ovId == 36:
            # Merge OST's 0x196-byte OV 36 music selector diff onto Collection's OV 36 with 0-conflict assertion!
            _, _, _, _, _, _, fid_c, cf_c = struct.unpack_from('<8I', tbl_clean, off)
            raw_c = bytes(rom_clean.files[fid_c])
            assert hashlib.sha256(raw_c).hexdigest() == ost_v11['overlayHash']
            clean_ov36 = blz_decompress(raw_c)
            assert len(clean_ov36) == len(ost_ov36_decomp) == len(data)
            ost_ov36_cnt = 0
            for i in range(len(clean_ov36)):
                if ost_ov36_decomp[i] != clean_ov36[i]:
                    assert data[i] == clean_ov36[i], f'OV 36 conflict between Collection and OST at {ramAddr + i:#010x}!'
                    data[i] = ost_ov36_decomp[i]
                    ost_ov36_cnt += 1
            print(f'  Merged OST OV 36 diff onto Collection OV 36 ({ost_ov36_cnt} bytes, 0 conflicts)')

        if ovId == 167:
            # Merge Definitive Edition's battle move-handler diff onto Collection's OV 167 with 0-conflict check,
            # relocating all 33 Thumb BLs targeting Definitive custom RAM into Autoload[9]!
            _, _, _, _, _, _, fid_c, cf_c = struct.unpack_from('<8I', tbl_clean, off)
            _, _, _, _, _, _, fid_d, cf_d = struct.unpack_from('<8I', tbl_def, off)
            raw_c = bytes(rom_clean.files[fid_c])
            raw_d = bytes(rom_def.files[fid_d])
            clean_ov167 = blz_decompress(raw_c) if ((cf_c >> 24) & 1) else raw_c
            def_ov167   = blz_decompress(raw_d) if ((cf_d >> 24) & 1) else raw_d
            assert len(clean_ov167) == len(def_ov167) == len(data)
            def_ov167_bytes = 0
            touched_halfwords = set()
            touched_words = set()
            for i in range(len(clean_ov167)):
                if def_ov167[i] != clean_ov167[i]:
                    assert data[i] == clean_ov167[i], f'OV 167 conflict between Collection and Definitive at {ramAddr + i:#010x}!'
                    data[i] = def_ov167[i]
                    def_ov167_bytes += 1
                    touched_halfwords.add(i & ~1)
                    if i >= 2:
                        touched_halfwords.add((i - 2) & ~1)
                    touched_words.add(i & ~3)
            def_ov167_bls = 0
            for hoff in sorted(touched_halfwords):
                if hoff + 4 <= len(clean_ov167) and def_ov167[hoff:hoff + 4] != clean_ov167[hoff:hoff + 4]:
                    h1, h2 = struct.unpack_from('<HH', def_ov167, hoff)
                    if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
                        old_t = decode_thumb_bl(ramAddr + hoff, def_ov167[hoff:hoff + 4])
                        if DEF_CUSTOM_RAM_LO <= old_t < DEF_CUSTOM_RAM_HI:
                            new_t = remap_def_move_addr(old_t, def_moves_base=def_moves_base)
                            data[hoff:hoff + 4] = encode_thumb_bl(ramAddr + hoff, new_t)
                            assert decode_thumb_bl(ramAddr + hoff, bytes(data[hoff:hoff + 4])) == new_t
                            def_ov167_bls += 1
            for woff in sorted(touched_words):
                if woff + 4 <= len(clean_ov167) and def_ov167[woff:woff + 4] != clean_ov167[woff:woff + 4]:
                    v = struct.unpack_from('<I', data, woff)[0] & ~1
                    assert not (DEF_CUSTOM_RAM_LO <= v < DEF_CUSTOM_RAM_HI), (
                        f'Unexpected unmapped OV 167 pointer to Definitive custom RAM at {ramAddr + woff:#010x} -> {v:#010x}'
                    )
            assert def_ov167_bls == 19, f'Expected 19 remapped OV 167 BLs for Definitive moves, got {def_ov167_bls}'
            print(f'  Merged Definitive moves into OV 167: {def_ov167_bytes} bytes, {def_ov167_bls} remapped BLs (0 conflicts)')

        for addr, sym_name, expected_tgt in bl_by_ov.get(ovId, []):
            rel = addr - ramAddr
            orig_tgt = decode_thumb_bl(addr, bytes(data[rel:rel + 4]))
            assert orig_tgt == expected_tgt, (
                f'OV {ovId} @ {addr:#010x}: expected BL -> {expected_tgt:#010x}, found {orig_tgt:#010x}'
            )
            new_tgt = syms[sym_name]
            data[rel:rel + 4] = encode_thumb_bl(addr, new_tgt)
            assert decode_thumb_bl(addr, bytes(data[rel:rel + 4])) == new_tgt
            print(f'  Patched OV {ovId:3d} @ {addr:#010x}: BL {orig_tgt:#010x} -> {new_tgt:#010x} ({sym_name})')

        for addr, sym_name, expected_hex in entry_by_ov.get(ovId, []):
            rel = addr - ramAddr
            orig4 = bytes(data[rel:rel + 4]).hex()
            assert orig4 == expected_hex
            new_tgt = syms[sym_name]
            data[rel:rel + 16] = encode_thumb_safe_jump(addr, new_tgt)
            print(f'  Patched OV {ovId:3d} @ {addr:#010x}: ENTRY_JUMP -> {new_tgt:#010x} ({sym_name})')

        if ovId == 167:
            for ptr_addr, sym_name, expected_orig in OV167_ABILITY_PTR_HOOKS:
                rel = ptr_addr - ramAddr
                orig_val = struct.unpack_from('<I', data, rel)[0]
                assert orig_val == expected_orig, (
                    f'OV 167 ability ptr @ {ptr_addr:#010x}: expected {expected_orig:#010x}, got {orig_val:#010x}'
                )
                new_val = syms[sym_name] | 1
                struct.pack_into('<I', data, rel, new_val)
                print(f'  Patched OV 167 ability ptr @ {ptr_addr:#010x}: {orig_val:#010x} -> {new_val:#010x} ({sym_name})')
            for patch_addr, exp_b, new_b, desc in OV167_ABILITY_BYTE_PATCHES:
                rel = patch_addr - ramAddr
                assert bytes(data[rel:rel + len(exp_b)]) == exp_b, (
                    f'OV 167 @ {patch_addr:#010x}: expected {exp_b.hex()}, got {bytes(data[rel:rel+len(exp_b)]).hex()}'
                )
                data[rel:rel + len(new_b)] = new_b
                print(f'  Patched OV 167 @ {patch_addr:#010x}: {exp_b.hex()} -> {new_b.hex()} ({desc})')

        for patch_addr, exp_b, new_b, desc in byte_patches_by_ov.get(ovId, []):
            rel = patch_addr - ramAddr
            assert bytes(data[rel:rel + len(exp_b)]) == exp_b, (
                f'OV {ovId} @ {patch_addr:#010x}: expected {exp_b.hex()}, got {bytes(data[rel:rel+len(exp_b)]).hex()}'
            )
            data[rel:rel + len(new_b)] = new_b
            print(f'  Patched OV {ovId:3d} @ {patch_addr:#010x}: {exp_b.hex()} -> {new_b.hex()} ({desc})')

        for ptr_addr, sym_name, exp_ptr in ptr_hooks_by_ov.get(ovId, []):
            rel = ptr_addr - ramAddr
            orig_val = struct.unpack_from('<I', data, rel)[0]
            assert orig_val == exp_ptr, (
                f'OV {ovId} ptr @ {ptr_addr:#010x}: expected {exp_ptr:#010x}, got {orig_val:#010x}'
            )
            new_val = syms[sym_name] | 1
            struct.pack_into('<I', data, rel, new_val)
            print(f'  Patched OV {ovId:3d} ptr @ {ptr_addr:#010x}: {orig_val:#010x} -> {new_val:#010x} ({sym_name})')

        if ovId == 166:
            # Expand temporary post-battle Heap 0x52 from 0x1000 (4 KB) -> 0x2000 (8 KB)
            # so our 84-entry a/1/5/1[0] (3,696 B = 0xE70 B) never OOMs during battle exit!
            rel = OV166_HEAP52_MOV_ADDR - ramAddr
            assert data[rel:rel + 2] == b'\x01\x22', f'OV 166 @ {OV166_HEAP52_MOV_ADDR:#x}: unexpected {data[rel:rel+2].hex()}'
            data[rel:rel + 2] = b'\x02\x22'
            print(f'  Patched OV 166 @ {OV166_HEAP52_MOV_ADDR:#010x}: Heap 0x52 size 0x1000 -> 0x2000 (fixes post-battle OOM)')

        if ovId == 170:
            for op_idx, sym_name, expected_orig in OV170_OPCODE_HOOKS:
                ptr_addr = OV170_OPCODE_TABLE_ADDR + op_idx * 4
                rel = ptr_addr - ramAddr
                orig_val = struct.unpack_from('<I', data, rel)[0]
                assert (orig_val & ~1) == expected_orig and (orig_val & 1) == 1
                new_val = syms[sym_name] | 1
                struct.pack_into('<I', data, rel, new_val)
                print(f'  Patched OV 170 op {op_idx:3d} @ {ptr_addr:#010x}: {orig_val:#010x} -> {new_val:#010x} ({sym_name})')

        if ovId == 298:
            # 12-byte Thumb leaf veneer @ OV 298 0x0219FD40 (OV298_ParamGetSpecies) for seamless evolution-line jumping!
            rel = 0x0219FD40 - ramAddr
            exp_orig = bytes.fromhex('8169006a00884000085a7047')
            assert bytes(data[rel:rel + 12]) == exp_orig, (
                f'OV 298 @ 0x0219FD40: expected {exp_orig.hex()}, got {bytes(data[rel:rel+12]).hex()}'
            )
            data[rel:rel + 12] = encode_thumb_r3_veneer(syms['Hook_Dex_ParamGetSpecies'])
            print(f'  Patched OV 298 @ 0x0219fd40 -> {syms["Hook_Dex_ParamGetSpecies"]:#010x} (Hook_Dex_ParamGetSpecies)')

        if ovId == 302:
            # Append compiled Pokédex Strategy Guide extension @ 0x021AE5E0 (0 bytes permanent Main RAM!)
            with open('build/pokedex_ext.bin', 'rb') as pf:
                dex_ext = bytearray(pf.read())
            if len(dex_ext) % 4:
                dex_ext.extend(b'\x00' * (4 - (len(dex_ext) % 4)))
            assert ramAddr + len(data) == 0x021AE5E0, f'Unexpected OV 302 end: {ramAddr + len(data):#x}'
            # Inject exact build-time reverse pre-evolution table into kDexPreEvoTable (.rodata)
            preevo_addr = syms['kDexPreEvoTable']
            preevo_off = preevo_addr - 0x021AE5E0
            assert dex_ext[preevo_off:preevo_off + 4] == struct.pack('<HH', 0x5052, 0x4556), (
                f'kDexPreEvoTable sentinel mismatch @ {preevo_addr:#x}: {bytes(dex_ext[preevo_off:preevo_off+4]).hex()}'
            )
            preevo_bytes = build_dex_preevo_table(rom_col)
            dex_ext[preevo_off:preevo_off + len(preevo_bytes)] = preevo_bytes
            data.extend(dex_ext)
            struct.pack_into('<I', tbl, off + 8, len(data))
            # Derive OV 302 BSS size directly from linker __dex_ext_bss_start..__dex_ext_bss_end!
            bss_s = syms['__dex_ext_bss_start']
            bss_e = syms['__dex_ext_bss_end']
            assert bss_s == ramAddr + len(data), (
                f'OV 302 BSS start {bss_s:#x} != ramAddr+ramSize {ramAddr + len(data):#x}'
            )
            req_bss = ((bss_e - bss_s) + 0xFF) & ~0xFF
            new_bss = max(bssSize, req_bss)
            ov302_lo, ov302_hi = ramAddr, ramAddr + len(data) + new_bss
            for peer_id in (296, 297, 298, 299, 304, 305):
                _, p_ram, p_rsz, p_bss, _, _, _, _ = struct.unpack_from('<8I', tbl, peer_id * 32)
                p_hi = p_ram + p_rsz + p_bss
                assert ov302_hi <= p_ram or ov302_lo >= p_hi, (
                    f'OV 302 [{ov302_lo:#x}, {ov302_hi:#x}) overlaps co-resident OV {peer_id} [{p_ram:#x}, {p_hi:#x})!'
                )
            struct.pack_into('<I', tbl, off + 12, new_bss)
            print(f'  Extended OV 302 @ 0x021ae5e0: +{len(dex_ext)} B -> ramSize={len(data):#x}, bssSize={new_bss:#x} (end={ov302_hi:#x}, Pokédex Strategy Panel + Pre-Evo Table)')

        new_flags = flags & ~1
        new_comp_flags = (new_flags << 24) | (len(data) & 0xFFFFFF)
        struct.pack_into('<I', tbl, off + 28, new_comp_flags)
        rom_col.files[fileId] = bytes(data)

    rom_col.arm9OverlayTable = bytes(tbl)


def build_intro_white2_skin_bmds(n168: ndspy.narc.NARC) -> tuple[bytes, bytes]:
    """Build White 2 intro trainer skin picker BMD0s (a/1/6/8[33]=Boy, [34]=Girl).

    Boundless Black 2 cloned Black 2's intro BMD0 (a/1/6/8[22], int_bgb* textures)
    to create [31] (Boy skin picker) and [32] (Girl skin picker), replacing only the
    four 128x256 256-color trainer textures (int_swan_f/m.1/2) and their four 512 B
    palettes. White 2's intro BMD0 (a/1/6/8[23], int_bgw* textures) has identical
    trainer texture/palette layout, so splicing [31]/[32]'s trainer textures and
    palettes into [23] yields exact White 2 style skin picker models.
    """
    assert len(n168.files) == 33, f'Expected 33 files in BB2 a/1/6/8, got {len(n168.files)}'
    f22 = bytes(n168.files[22])
    f23 = bytes(n168.files[23])
    f31 = bytes(n168.files[31])
    f32 = bytes(n168.files[32])
    assert len(f22) == len(f31) == len(f32) == 137072, (
        f'Unexpected Black 2 intro BMD0 sizes: 22={len(f22)}, 31={len(f31)}, 32={len(f32)}'
    )
    assert len(f23) == 137040, f'Unexpected White 2 intro BMD0 size: {len(f23)}'

    b2_tex_off, b2_pltt_off = 3888, 135024
    w2_tex_off, w2_pltt_off = 3840, 134992
    tex_sz, pltt_sz = 131072, 2048

    assert f23[w2_tex_off : w2_tex_off + tex_sz] == f22[b2_tex_off : b2_tex_off + tex_sz], (
        'a/1/6/8[23] trainer textures do not match a/1/6/8[22]!'
    )
    assert f23[w2_pltt_off : w2_pltt_off + pltt_sz] == f22[b2_pltt_off : b2_pltt_off + pltt_sz], (
        'a/1/6/8[23] trainer palettes do not match a/1/6/8[22]!'
    )

    out = []
    for src in (f31, f32):
        w2 = bytearray(f23)
        w2[w2_tex_off : w2_tex_off + tex_sz] = src[b2_tex_off : b2_tex_off + tex_sz]
        w2[w2_pltt_off : w2_pltt_off + pltt_sz] = src[b2_pltt_off : b2_pltt_off + pltt_sz]
        out.append(bytes(w2))
    return out[0], out[1]


def merge_narcs(rom_bb: ndspy.rom.NintendoDSRom, rom_clean: ndspy.rom.NintendoDSRom,
                rom_cw: ndspy.rom.NintendoDSRom, rom_def: ndspy.rom.NintendoDSRom):
    """Merge Battle Scan message (a/0/0/2[2]), Definitive moves/learnsets/TMs, 3D Backgrounds (a/0/1/1 & a/1/5/1), and remapped AI scripts (a/1/6/9)."""
    # 1. a/0/0/2: Battle Scan [2] + Definitive battle message [17, 19], TM120-125 [63, 64], Move descs/names [402, 403]
    fid_002_bb = rom_bb.filenames.idOf('a/0/0/2')
    fid_002_cw = rom_cw.filenames.idOf('a/0/0/2')
    fid_002_def = rom_def.filenames.idOf('a/0/0/2')
    n002_bb = ndspy.narc.NARC(rom_bb.files[fid_002_bb])
    n002_cw = ndspy.narc.NARC(rom_cw.files[fid_002_cw])
    n002_def = ndspy.narc.NARC(rom_def.files[fid_002_def])
    n002_bb.files[2] = bytes(n002_cw.files[2])
    for idx in DEF_002_MOVE_INDICES:
        n002_bb.files[idx] = bytes(n002_def.files[idx])
    n002_bb.files[375] = patch_gen5_text_table(bytes(n002_bb.files[375]), ABILITY_DESC_UPDATES)
    rom_bb.files[fid_002_bb] = n002_bb.save()
    print(f'  Merged a/0/0/2: Battle Scan [2] + Definitive moves/TM text {list(DEF_002_MOVE_INDICES)} + {len(ABILITY_DESC_UPDATES)} ability descriptions [375]')

    # 1b. Definitive Edition moves, learnsets, egg moves, animations, and TM120-125 compatibility/items/mart
    # Assert a/0/1/6 ONLY modifies TM bitfield bytes 40..51 (no stat/ability/type changes!)
    fid_016 = rom_bb.filenames.idOf('a/0/1/6')
    n016_clean = ndspy.narc.NARC(rom_clean.files[fid_016])
    n016_def = ndspy.narc.NARC(rom_def.files[fid_016])
    assert len(n016_clean.files) == len(n016_def.files)
    tm_compat_changed = 0
    for i, (b_c, b_d) in enumerate(zip(n016_clean.files, n016_def.files)):
        if b_c != b_d:
            assert len(b_c) == len(b_d)
            for off in range(len(b_c)):
                if b_c[off] != b_d[off]:
                    assert 40 <= off <= 51, f'Unexpected non-TM change in Definitive a/0/1/6[{i}] @ offset {off}!'
            tm_compat_changed += 1
    rom_bb.files[fid_016] = rom_def.files[fid_016]
    print(f'  Merged Definitive a/0/1/6: {tm_compat_changed} species TM bitfields updated (bytes 40..51 only)')

    for fn, desc in (
        ('a/0/2/1', '143 added/updated move records'),
        ('a/0/1/8', '1,193 updated level-up learnsets'),
        ('a/1/2/4', '729 updated egg-move lists'),
    ):
        fid = rom_bb.filenames.idOf(fn)
        rom_bb.files[fid] = rom_def.files[fid]
        print(f'  Merged Definitive {fn}: {desc}')

    # Restore clean BB2 v1.1.0 trainer data/teams
    for fn in ('a/0/9/1', 'a/0/9/2'):
        fid = rom_bb.filenames.idOf(fn)
        rom_bb.files[fid] = rom_clean.files[fid]
    # Append empty TR3D stub as a/0/9/2[1329] (count=0) so Layer 1 Base Enhanced ROM runs untouched while Layer 2a Redux populates all 1,272 trainers x 3 tiers
    fid_092 = rom_bb.filenames.idOf('a/0/9/2')
    n092_bb = ndspy.narc.NARC(rom_bb.files[fid_092])
    assert len(n092_bb.files) == 1329, f'Expected 1329 files in clean BB2 v1.1.0 a/0/9/2, got {len(n092_bb.files)}'
    n092_bb.files.append(struct.pack('<4sHHII', b'TR3D', 1, 0, 288, 0))
    rom_bb.files[fid_092] = n092_bb.save()
    print('  Restored clean BB2 v1.1.0 a/0/9/1 & a/0/9/2 + appended TR3D stub at a/0/9/2[1329]')

    # Surgical per-entry NARC merges for TM195-199 items, extended TM compatibility, move animations, and TM marts
    fid_024 = rom_bb.filenames.idOf('a/0/2/4')
    n024_bb = ndspy.narc.NARC(rom_bb.files[fid_024])
    n024_def = ndspy.narc.NARC(rom_def.files[fid_024])
    for idx in DEF_024_TM_INDICES:
        n024_bb.files[idx] = bytes(n024_def.files[idx])
    rom_bb.files[fid_024] = n024_bb.save()

    for fn, idx, desc in (
        ('a/0/2/5', 1687, 'extended TM96-TM199 compatibility table (TML1)'),
        ('a/0/6/5', 1016, 'move animation table (SCN1 primary)'),
        ('a/0/6/5', 1018, 'move animation table (SCN1 secondary)'),
        ('a/2/8/2', 26,   'Shopping Mall Nine upstairs TM mart (TM159-160, 164-167)'),
        ('a/2/8/2', 103,  'Shopping Mall Nine TM mart (TM180, TM195-199)'),
        ('a/2/8/3', 0,    'Shopping Mall Nine mart entry counts'),
    ):
        fid = rom_bb.filenames.idOf(fn)
        n_bb = ndspy.narc.NARC(rom_bb.files[fid])
        n_def = ndspy.narc.NARC(rom_def.files[fid])
        n_bb.files[idx] = bytes(n_def.files[idx])
        rom_bb.files[fid] = n_bb.save()
        print(f'  Merged Definitive {fn}[{idx}]: {desc}')

    # 2. a/0/1/1
    fid_011_bb = rom_bb.filenames.idOf('a/0/1/1')
    fid_011_cw = rom_cw.filenames.idOf('a/0/1/1')
    n011_bb = ndspy.narc.NARC(rom_bb.files[fid_011_bb])
    n011_cw = ndspy.narc.NARC(rom_cw.files[fid_011_cw])
    assert len(n011_bb.files) == 593 and len(n011_cw.files) == 870
    assert n011_bb.files[572] == n011_cw.files[572]
    FILE_SHIFT = 20
    for i in range(573, len(n011_cw.files)):
        n011_bb.files.append(bytes(n011_cw.files[i]))
    assert len(n011_bb.files) == 890
    rom_bb.files[fid_011_bb] = n011_bb.save()
    print(f'  Merged a/0/1/1: 593 -> {len(n011_bb.files)} files (+{FILE_SHIFT} shift)')

    # 3. a/1/5/1
    fid_151_bb = rom_bb.filenames.idOf('a/1/5/1')
    fid_151_cw = rom_cw.filenames.idOf('a/1/5/1')
    n151_bb = ndspy.narc.NARC(rom_bb.files[fid_151_bb])
    n151_cw = ndspy.narc.NARC(rom_cw.files[fid_151_cw])

    f1_bb = bytearray(n151_bb.files[1])
    f1_cw = bytes(n151_cw.files[1])
    assert len(f1_bb) == 48 * 64 and len(f1_cw) == 117 * 64
    for entry_idx in range(47, 117):
        entry = bytearray(f1_cw[entry_idx * 64 : (entry_idx + 1) * 64])
        for pos in range(0, 64, 2):
            v = struct.unpack_from('<H', entry, pos)[0]
            if v != 0xFFFF and v >= 573:
                v += FILE_SHIFT
                assert v < 890
                struct.pack_into('<H', entry, pos, v)
        f1_bb.extend(entry)
    assert len(f1_bb) == 118 * 64

    f2_bb = bytearray(n151_bb.files[2])
    f2_cw = bytes(n151_cw.files[2])
    assert len(f2_bb) == 36 * 66 and len(f2_cw) == 44 * 66 + 2
    for entry_idx in range(35, 44):
        raw_e = f2_cw[entry_idx * 66 : (entry_idx + 1) * 66]
        assert struct.unpack_from('<H', raw_e, 0)[0] == 0
        entry = bytearray(raw_e)
        for pos in range(2, 66, 2):
            v = struct.unpack_from('<H', entry, pos)[0]
            if v != 0xFFFF and v >= 573:
                v += FILE_SHIFT
                assert v < 890
                struct.pack_into('<H', entry, pos, v)
        f2_bb.extend(entry)
    f2_bb.extend(b'\x00\x00')
    assert len(f2_bb) == 45 * 66 + 2

    f0_bb = bytearray(n151_bb.files[0])
    f0_cw = bytes(n151_cw.files[0])
    assert len(f0_bb) == 22 * 44 and len(f0_cw) == 83 * 44
    for vid in (8, 15, 20):
        f0_bb[vid * 44 : (vid + 1) * 44] = f0_cw[vid * 44 : (vid + 1) * 44]
    for cw_bg in range(21, 83):
        e = bytearray(f0_cw[cw_bg * 44 : (cw_bg + 1) * 44])
        for j in range(2, 22):
            if e[j] != 0xFF and e[j] >= 47:
                e[j] += 1
        for j in range(22, 42):
            if e[j] != 0xFF and e[j] >= 35:
                e[j] += 1
        f0_bb.extend(e)
    assert len(f0_bb) == 84 * 44

    n151_bb.files[0] = bytes(f0_bb)
    n151_bb.files[1] = bytes(f1_bb)
    n151_bb.files[2] = bytes(f2_bb)
    rom_bb.files[fid_151_bb] = n151_bb.save()
    print('  Merged a/1/5/1: bgIDs 22->84, modelSets 48->118, pedestalSets 36->45')

    # 4. a/1/6/9
    fid_169_bb = rom_bb.filenames.idOf('a/1/6/9')
    fid_169_cw = rom_cw.filenames.idOf('a/1/6/9')
    n169_bb = ndspy.narc.NARC(rom_bb.files[fid_169_bb])
    n169_cw = ndspy.narc.NARC(rom_cw.files[fid_169_cw])
    assert len(n169_bb.files) == 14 and len(n169_cw.files) == 14
    total_remaps = 0
    for idx in (0, 1, 2, 3, 7):
        remapped, cnt = remap_ai_script(bytes(n169_cw.files[idx]), idx)
        n169_bb.files[idx] = remapped
        total_remaps += cnt
        print(f'  Merged a/1/6/9[{idx}]: {len(remapped)} B ({cnt} CW->BB2 ID remaps applied)')
    rom_bb.files[fid_169_bb] = n169_bb.save()
    print(f'  Total Battle AI script ID remaps: {total_remaps}')

    # 5. SELECT Quick Menu: append script 10091 to a/0/5/6[1244] & menu text 42..58 to a/0/0/3[479]
    fid_003_bb = rom_bb.filenames.idOf('a/0/0/3')
    n003_bb = ndspy.narc.NARC(rom_bb.files[fid_003_bb])
    n003_bb.files[479] = patch_gen5_text_table(bytes(n003_bb.files[479]), SELECT_MENU_TEXT_ENTRIES)
    rom_bb.files[fid_003_bb] = n003_bb.save()

    fid_056_bb = rom_bb.filenames.idOf('a/0/5/6')
    n056_bb = ndspy.narc.NARC(rom_bb.files[fid_056_bb])
    n056_bb.files[1244] = build_select_quick_menu_script(bytes(n056_bb.files[1244]))
    rom_bb.files[fid_056_bb] = n056_bb.save()
    print(f'  Patched SELECT Quick Menu: a/0/5/6[1244] (+script 10091, {len(n056_bb.files[1244])} B) & a/0/0/3[479] (+{len(SELECT_MENU_TEXT_ENTRIES)} lines)')

    # 6. Native-BW2 DexNav App (a/2/9/6[58] DXNV) & Overworld Radar Panel (a/2/9/6[59] DXNP)
    dxnv_bin, dxnp_bin = load_dexnav_binaries()
    fid_296_bb = rom_bb.filenames.idOf('a/2/9/6')
    n296_bb = ndspy.narc.NARC(rom_bb.files[fid_296_bb])
    n296_bb.files[58] = dxnv_bin
    n296_bb.files[59] = dxnp_bin
    rom_bb.files[fid_296_bb] = n296_bb.save()
    print(f'  Installed native-BW2 DexNav UI: a/2/9/6[58] DXNV ({len(dxnv_bin)} B) & a/2/9/6[59] DXNP ({len(dxnp_bin)} B)')

    # 7. Native Pokédex 5-Tab Bottom Bar Sprite (a/1/5/7[13, 28, 45]): append crisp 32x24 MOVES button
    fid_157_bb = rom_bb.filenames.idOf('a/1/5/7')
    n157_bb = ndspy.narc.NARC(rom_bb.files[fid_157_bb])
    ncgr_m, ncer_m, nanr_m = patch_pokedex_navbar_sprites(
        bytes(n157_bb.files[13]), bytes(n157_bb.files[28]), bytes(n157_bb.files[45])
    )
    n157_bb.files[13] = ncgr_m
    n157_bb.files[28] = ncer_m
    n157_bb.files[45] = nanr_m
    rom_bb.files[fid_157_bb] = n157_bb.save()
    print(f'  Patched Pokédex NavBar Sprites (a/1/5/7): appended native MOVES 32x24 button (NCGR {len(ncgr_m)} B, NCER {len(ncer_m)} B, NANR {len(nanr_m)} B)')

    # 8. Intro Trainer Skin Picker White 2 3D Models (a/1/6/8[33]=Boy, [34]=Girl)
    fid_168_bb = rom_bb.filenames.idOf('a/1/6/8')
    n168_bb = ndspy.narc.NARC(rom_bb.files[fid_168_bb])
    w2_boy_bmd, w2_girl_bmd = build_intro_white2_skin_bmds(n168_bb)
    n168_bb.files.append(w2_boy_bmd)
    n168_bb.files.append(w2_girl_bmd)
    rom_bb.files[fid_168_bb] = n168_bb.save()
    print(f'  Patched Intro 3D Models (a/1/6/8): appended White 2 skin picker BMD0s [33]=Boy ({len(w2_boy_bmd)} B), [34]=Girl ({len(w2_girl_bmd)} B)')


def crc16_modbus(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc >> 1) ^ 0xA001) if (crc & 1) else (crc >> 1)
    return crc


def main():
    parser = argparse.ArgumentParser(description='Build Boundless Black 2 Enhanced ROM (Base or +Optional Nuzlocke)')
    parser.add_argument('--with-nuzlocke', action='store_true',
                        help='Include optional Layer 2b Nuzlocke Challenge (default: stripped from Layer 1 Base to save RAM)')
    parser.add_argument('--out', default=None,
                        help='Output ROM path (default: roms/boundless_black2_enhanced.nds or build/bb2_enhanced_nuzlocke.nds)')
    args = parser.parse_args()
    with_nuzlocke = args.with_nuzlocke
    out_rom = args.out or ('build/bb2_enhanced_nuzlocke.nds' if with_nuzlocke else 'roms/boundless_black2_enhanced.nds')

    print(f'=== Step 1: Load compiled payload, OST patch data & relocate Overworld Encounters (with_nuzlocke={with_nuzlocke}) ===')
    with open('build/payload.bin', 'rb') as f:
        payload_bytes = f.read()
    ost_c = load_ost_patch_data()
    ow_al6, ow_al7 = build_ow_encounters_blobs(with_nuzlocke=with_nuzlocke)
    syms = load_payload_symbols()
    print(f'Payload size: {len(payload_bytes)} B ({len(payload_bytes):#x}); OW AL6: {len(ow_al6):#x} B, OW AL7: {len(ow_al7):#x} B')
    for _, _, sn, _ in get_hook_sites(with_nuzlocke) + ENTRY_HOOK_SITES:
        assert sn in syms, f'Missing symbol {sn}'
    for _, sn, _ in OV170_OPCODE_HOOKS:
        assert sn in syms, f'Missing symbol {sn}'
    for _, sn, _ in AL4_ENTRY_HOOK_SITES + AL4_BL_HOOK_SITES + AL6_ENTRY_HOOK_SITES:
        assert sn in syms, f'Missing symbol {sn}'
    for _, _, sn in AL4_PTR_HOOK_SITES + AL6_OPTION_PTR_PATCHES:
        assert sn in syms, f'Missing symbol {sn}'

    print('\n=== Step 2: Apply Boundless Collection r26 & Definitive Edition bases & load Clean BB2 + Cascade White ===')
    subprocess.run(
        ['xdelta3', '-f', '-d', '-B', '536870912', '-s', 'roms/boundless_black2.nds', COL_XDELTA_PATH, COL_BASE_ROM_PATH],
        check=True,
    )
    if not with_nuzlocke and not os.path.exists(NUZ_BASE_ROM_PATH):
        subprocess.run(
            ['xdelta3', '-f', '-d', '-B', '536870912', '-s', 'roms/boundless_black2.nds', NUZ_XDELTA_PATH, NUZ_BASE_ROM_PATH],
            check=True,
        )
    apply_bps_patch('roms/boundless_black2.nds', DEF_BPS_PATH, DEF_BASE_ROM_PATH, DEF_EXPECTED_ROM_SHA256)
    rom_bb    = ndspy.rom.NintendoDSRom.fromFile(COL_BASE_ROM_PATH)
    rom_clean = ndspy.rom.NintendoDSRom.fromFile('roms/boundless_black2.nds')
    rom_cw    = ndspy.rom.NintendoDSRom.fromFile('roms/cascade_white.nds')
    rom_def   = ndspy.rom.NintendoDSRom.fromFile(DEF_BASE_ROM_PATH)
    rom_nuz   = ndspy.rom.NintendoDSRom.fromFile(NUZ_BASE_ROM_PATH) if not with_nuzlocke else None

    print('\n=== Step 3: Patch ARM9 (Collection + OST AL[4] + Def moves + OW + Payload + ArenaLo) ===')
    patch_arm9(rom_bb, rom_clean, rom_def, payload_bytes, ow_al6, ow_al7, ost_c, syms, with_nuzlocke=with_nuzlocke)

    print('\n=== Step 4: Patch Overlays (Nuzlocke strip/keep + OST + Def moves + Battle Scan + 3D BGs + AI + OW) ===')
    patch_overlays(rom_bb, rom_clean, rom_def, ost_c, syms, rom_nuz=rom_nuz, with_nuzlocke=with_nuzlocke)

    print('\n=== Step 5: Merge NARCs & OST Audio/PWT (Def moves/TMs, 3D BGs, AI, PWT, SDAT) ===')
    merge_narcs(rom_bb, rom_clean, rom_cw, rom_def)

    # OST PWT music table (a/2/4/7, fid 594)
    pwt_fid = ost_c['pwtFID']
    assert rom_bb.filenames.filenameOf(pwt_fid) == 'a/2/4/7'
    assert hashlib.sha256(bytes(rom_bb.files[pwt_fid])).hexdigest() == ost_c['pwtHash']
    ost_pwt = base64.b64decode(ost_c['pwt'])
    assert hashlib.sha256(ost_pwt).hexdigest() == ost_c['newPWTHash']
    rom_bb.files[pwt_fid] = ost_pwt
    print(f'  Patched a/2/4/7 (PWT music table, fid {pwt_fid}): {len(ost_pwt)} B (SHA-256 verified)')

    # OST compacted swan_sound_data.sdat (fid 346)
    sdat_fid = rom_bb.filenames.idOf('swan_sound_data.sdat')
    assert sdat_fid == 346
    rom_bb.files[sdat_fid] = build_ost_sdat(bytes(rom_bb.files[sdat_fid]), ost_c)

    print(f'\n=== Step 6: Save patched ROM to {out_rom} ===')
    rom_bb.pad200 = bytes(rom_bb.pad200[:0x3E00])
    ntr_data = bytearray(rom_bb.save(updateDeviceCapacity=True))

    with open('roms/boundless_black2.nds', 'rb') as f:
        f.seek(0x1C0)
        arm9i_off = struct.unpack('<I', f.read(4))[0]
        f.seek(0x210)
        dsi_total = struct.unpack('<I', f.read(4))[0]
        assert arm9i_off == TWL_ORIG_ARM9I_OFF and dsi_total == TWL_ORIG_TOTAL_END
        f.seek(arm9i_off)
        dsi_region = f.read(dsi_total - arm9i_off)

    new_arm9i_off = TWL_ORIG_ARM9I_OFF + TWL_SHIFT_DELTA  # 0x1F803000
    new_dsi_total = TWL_ORIG_TOTAL_END + TWL_SHIFT_DELTA  # 0x1F86C400
    assert len(ntr_data) <= TWL_NEW_BASE, f'Packed NTR {len(ntr_data):#x} exceeds TWL base {TWL_NEW_BASE:#x}!'
    assert new_dsi_total <= 0x20000000, f'Final ROM {new_dsi_total:#x} exceeds 512 MB NDS limit!'

    # Update TWL/DSi region pointers in header so NTR and TWL regions never overlap, and recompute NDS header CRC16
    twl_blk = TWL_NEW_BASE >> 19  # 0x03F0
    struct.pack_into('<HH', ntr_data, 0x90, twl_blk, twl_blk)
    for hdr_off in (0x1C0, 0x1D0, 0x1E8, 0x220):
        old_v = struct.unpack_from('<I', ntr_data, hdr_off)[0]
        struct.pack_into('<I', ntr_data, hdr_off, old_v + TWL_SHIFT_DELTA)
    struct.pack_into('<I', ntr_data, 0x210, new_dsi_total)
    struct.pack_into('<H', ntr_data, 0x15E, crc16_modbus(bytes(ntr_data[:0x15E])))

    print(f'  Packed NTR size: {len(ntr_data):#010x} ({len(ntr_data)/(1024*1024):.2f} MB), relocated arm9iOff={new_arm9i_off:#010x}')
    ntr_data.extend(b'\xFF' * (new_arm9i_off - len(ntr_data)))
    ntr_data.extend(dsi_region)
    assert len(ntr_data) == new_dsi_total
    with open(out_rom, 'wb') as f:
        f.write(ntr_data)
    sz = os.path.getsize(out_rom)
    print(f'Saved {out_rom}: {sz:,} bytes ({sz / (1024 * 1024):.2f} MB)')


if __name__ == '__main__':
    main()
