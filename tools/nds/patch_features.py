#!/usr/bin/env python3
"""
Declarative Feature Registry for Layer 1 Vol. I (Boundless Black 2 v1.1.0 + Collection r31).

Every custom Layer 1 feature declares its exact ARM9, Autoload, and Overlay hooks in one
self-contained FeaturePatch entry. Both `tools/nds/build_patch.py` (patching) and
`tools/nds/verify_rom.py` (byte-exact verification) consume this single registry, and
`validate_feature_registry()` enforces zero byte-level overlap across all features.
"""
from __future__ import annotations

from dataclasses import dataclass
import struct

# ============================================================================
# Upstream Base Paths & Memory Map Constants (BB2 v1.1.0 + Collection r31)
# ============================================================================

OST_HTML_PATH = 'patches/nds/upstream/bb2-ost-patch/index.html'
TRANSITIONS_HTML_PATH = 'patches/nds/upstream/bb2-transitions-patch/index.html'
COL_XDELTA_PATH = 'patches/nds/upstream/bb2-patch-collection/patches/v1.1.0/BoundlessCollection-v1.1.0-r31-all-in-one.xdelta'
COL_BASE_ROM_PATH = 'build/nds/bb2_v110_collection.nds'
DEF_BPS_PATH = 'patches/nds/upstream/bb2-definitive-edition/assets/definitive-v1.1.0.5.bps'
DEF_BASE_ROM_PATH = 'build/nds/bb2_v110_definitive.nds'
DEF_EXPECTED_ROM_SHA256 = '2c3eb84b9dac6bbf91be703f2055f5b234d55f6cdbef7b9535363255370c6a71'

# Boundless Collection r31 AL[6] + ArenaLo + Heap 1 anchors
COL_AL6_ADDR = 0x02232080
COL_AL6_SIZE = 0x000048E0
COL_AL6_BSS_SIZE = 0x00000320          # Hardware-zeroed payload .bss @ 0x02236960..0x02236C80
COL_ARENALO_ORIG = 0x02238500
COL_VIEW_CORE_PTR = 0x022367A4         # BattleViewCore* stored by Collection r31 battle info hook
COL_WILD_BATTLE_HOOK = 0x022343F4      # Collection r31 OV 36 @ 0x021A18CA wild-battle/Nuzlocke hook -> 0x02168645
CLEAN_WILD_BATTLE_FN = 0x02168644      # Clean BB2 OV 36 @ 0x021A18CA wild-battle target

# Built-in Layer 1 Nuzlocke Challenge verification anchors (Collection r31; opt-in at New Game)
NUZ_ARM9_STATIC_HOOKS = (
    (0x0201DD9C, 4),  # nuzlocke-recalc-hp
    (0x02020EC8, 8),  # nuzlocke-recover
)
NUZ_AL4_FLAG_ADDR = 0x02216370         # 1 B: 0x0F (Nuzlocke intro script table hook)
NUZ_BATTLE_STYLE_ADDR = 0x02233DEC     # B2_Nuzlocke_GetBattleStyle in Collection r31 AL[6]

# Autoload[7] payload + Overworld Encounters layout:
# - payload.bin:  0x02236C80..0x0223FC80 (36,864 B max slot; 0x0223F880..0x0223FC80 Vol. II abilities)
# - OW AL6:       0x0223FC80..0x02240A34 (0x0DB4 B)
# - OW AL7:       0x02240A40..0x02241080 (0x0640 B)
# - OW BSS:       0x02241080..0x02241DC0 (0x0D40 B via Autoload[7].bss)
PAYLOAD_ADDR = 0x02236C80
ARENALO_ARM9_ADDR = 0x0207B3F0
NDS_HEAP1_SIZE_ADDR = 0x0208EE70
NDS_HEAP1_COL_SIZE = 0x0019FD00        # Collection r31 Heap 1 size
NDS_HEAP1_NEW_SIZE = 0x00194600        # Layer 1 Base (ArenaLo 0x02243A00 + 0x6000 + Heap1 = 0x023DE000)

OV170_OPCODE_TABLE_ADDR = 0x02181CB4

OW_OLD_AL6_BASE = 0x0221F414
OW_AL6_SIZE     = 0x00000DB4
OW_OLD_AL7_BASE = 0x02221040
OW_AL7_SIZE     = 0x00000640
OW_OLD_BSS_BASE = 0x02220300
OW_BSS_SIZE     = 0x00000D40

OW_NEW_AL6_BASE = 0x0223FC80
OW_NEW_AL7_BASE = 0x02240A40
OW_NEW_BSS_BASE = 0x02241080

# Verified BB2 v1.0.9 -> v1.1.0 Autoload[4] + ITCM symbol relocations + Collection r31 wild-battle chain
OW_AL4_V9_TO_V10 = {
    0x01FFFC34: 0x01FFFE5C,            # ITCM original FieldTick fn (+0x228 in BB2 v1.1.0)
    0x0220D384: 0x0220E044,            # BL target inside AL6 (+0xCC0)
    0x0220E918: 0x0220F62C,            # literal pool fn ptr (+0xD14)
    0x0220EA94: 0x0220F7A8,            # literal pool data table (+0xD14)
    0x02215EBC: 0x022174F4,            # literal pool fn ptr (+0x1638)
    0x02168644: COL_WILD_BATTLE_HOOK,  # Chain OW StartWildBattle -> Collection r31 wild-battle/Nuzlocke hook
}
OW_AL4_HOOK_ADDR = 0x0220E48A
OW_AL4_HOOK_ORIG = 0x0220F62C

# Relocated Definitive Edition v1.1.0.5 Moves + TM96-TM199 Table layout (6 self-contained blobs in Autoload[8])
DEF_MOVES_BASE       = 0x02241DC0
DEF_MOVES_TOTAL_SIZE = 0x000011F0      # 0x02241DC0..0x02242FB0
DEF_MOVES_BSS_SIZE   = 0x00000340      # DEF_AL13_TMTBL trailing BSS (0x02242FB0..0x022432F0)

# Always-resident In-Game Jukebox Engine (Autoload[9] right after AL[8], protected below ArenaLo)
JUKEBOX_ADDR         = 0x02243300
JUKEBOX_MAX_SIZE     = 0x00000700      # 0x02243300..0x02243A00 (1.75 KB slot: Jukebox + JIT/GX hooks)
DEF_MOVE_BLOBS = (
    # (name, def_seg_idx, src_off_in_seg, old_base, size, rel_off, code_start_rel, code_end_rel, exp_bls, exp_ptrs)
    ('DEF_AL4_TAIL',   12, 0x00000, 0x02235340, 0x007C, 0x0000, 0x0000, 0x007C,  0, 0),
    ('DEF_AL9_ALL',     9, 0x00000, 0x022353C4, 0x0324, 0x0080, 0x0210, 0x0324,  0, 0),
    ('DEF_AL10_MOVES', 10, 0x001F0, 0x022358F4, 0x0210, 0x03B0, 0x0000, 0x0210,  2, 0),
    ('DEF_AL7_MOVES',   7, 0x006E0, 0x02236224, 0x0558, 0x05C0, 0x0000, 0x0480, 44, 0),
    ('DEF_AL8_MOVES',   8, 0x01380, 0x02233400, 0x0380, 0x0B20, 0x0000, 0x0340, 28, 1),
    ('DEF_AL13_TMTBL', 13, 0x00000, 0x02236B80, 0x0348, 0x0EA0, 0x0000, 0x0000,  0, 0),
)
DEF_MOVES_END = DEF_MOVES_BASE + DEF_MOVES_TOTAL_SIZE  # 0x02241EB0
DEF_CUSTOM_RAM_LO = 0x02232080
DEF_CUSTOM_RAM_HI = 0x02237210
DEF_002_MOVE_INDICES = (17, 19, 63, 64, 402, 403)
DEF_024_TM_INDICES = (1123, 1124, 1125, 1126, 1127)

# Relocated TWL/DSi region offset (shifted cleanly past packed NTR data, < 512 MB cartridge limit)
TWL_ORIG_ARM9I_OFF = 0x1DB83000
TWL_ORIG_TOTAL_END = 0x1DBEC400
TWL_NEW_BASE       = 0x1F800000
TWL_SHIFT_DELTA    = TWL_NEW_BASE - 0x1DB80000  # +0x01C80000


# ============================================================================
# Declarative Feature Descriptor
# ============================================================================

@dataclass(frozen=True)
class FeaturePatch:
    id: str
    name: str
    source: str
    arm9_entry_hooks: tuple[tuple[int, str, str], ...] = ()          # (addr, sym, exp_first4_hex)
    arm9_bl_hooks: tuple[tuple[int, str, int], ...] = ()             # (addr, sym, exp_orig_target)
    arm9_blx_to_bl_hooks: tuple[tuple[int, str, bytes], ...] = ()    # (addr, sym, exp_orig_4bytes)
    arm9_ptr_hooks: tuple[tuple[int, str, int], ...] = ()            # (addr, sym, exp_orig_ptr) [Thumb |1]
    arm9_byte_patches: tuple[tuple[int, bytes, bytes, str], ...] = ()
    al4_entry_hooks: tuple[tuple[int, str, str], ...] = ()           # (addr, sym, exp_first4_hex)
    al4_bl_hooks: tuple[tuple[int, str, int], ...] = ()              # (addr, sym, exp_orig_target)
    al4_blx_to_bl_hooks: tuple[tuple[int, str, bytes], ...] = ()     # (addr, sym, exp_orig_4bytes)
    al4_ptr_hooks: tuple[tuple[int, int, str], ...] = ()             # (addr, exp_orig_ptr, sym) [Thumb |1]
    al4_byte_patches: tuple[tuple[int, bytes, bytes, str], ...] = ()
    al6_entry_hooks: tuple[tuple[int, str, str], ...] = ()           # (addr, sym, exp_first4_hex)
    al6_data_ptr_patches: tuple[tuple[int, int, str], ...] = ()      # (addr, exp_orig_ptr, sym) [raw addr]
    al6_byte_patches: tuple[tuple[int, bytes, bytes, str], ...] = ()
    ov_bl_hooks: tuple[tuple[int, int, str, int], ...] = ()          # (ov_id, addr, sym, exp_orig_target)
    ov_entry_hooks: tuple[tuple[int, int, str, str], ...] = ()       # (ov_id, addr, sym, exp_first4_hex)
    ov_ptr_hooks: tuple[tuple[int, int, str, int], ...] = ()         # (ov_id, addr, sym, exp_orig_ptr) [Thumb |1]
    ov_data_ptr_patches: tuple[tuple[int, int, str, int], ...] = ()  # (ov_id, addr, sym, exp_orig_ptr) [raw addr]
    ov_byte_patches: tuple[tuple[int, int, bytes, bytes, str], ...] = ()
    ov_veneers: tuple[tuple[int, int, str, bytes], ...] = ()         # (ov_id, addr, sym, exp_orig_12bytes)


# ============================================================================
# Flattened Layer 1 Custom Feature Registry (19 Independent, Disjoint Features)
# ============================================================================

LAYER1_FEATURES: tuple[FeaturePatch, ...] = (
    FeaturePatch(
        id='reusable_held_items',
        name='Reusable Battle Held Items (Sash/Gems/Berries/Booster Energy)',
        source='nds/payload/item_restore.c',
        ov_bl_hooks=(
            (167, 0x021A5DA2, 'Hook_ConsumeItemToUsed',     0x021BBF30),
            (167, 0x021B8E3A, 'Hook_ConsumeItemToUsed',     0x021BBF30),
            (167, 0x0219DCEC, 'Hook_BattleEnd_SetHeldItem', 0x0201CD1C),
        ),
    ),
    FeaturePatch(
        id='gym_fields',
        name='Symmetric Gym & Elite Four Field Effects',
        source='nds/payload/gym_fields.c + shared/gym_field_rules.h',
        ov_bl_hooks=(
            (167, 0x0219F59A, 'Hook_GymField_GetFieldEffect', 0x0219BF60),
            (167, 0x0219F648, 'Hook_GymField_AfterSwitchIn',  0x021A14A8),
            (167, 0x021A5ABA, 'Hook_GymField_CalcDamage',     0x021BC900),
            (167, 0x021A6B82, 'Hook_GymField_Stat', 0x021AB374),
            (167, 0x021A042C, 'Hook_GymField_Event', 0x021BC900),
            (167, 0x021A1650, 'Hook_GymField_Event', 0x021BC900),
            (167, 0x021A18E0, 'Hook_GymField_Event', 0x021BC900),
            (167, 0x021A2430, 'Hook_GymField_Event', 0x021BC900),
            (167, 0x021A24AC, 'Hook_GymField_Event', 0x021BC900),
            (167, 0x021A7DA2, 'Hook_GymField_Event', 0x021BC900),
            (167, 0x021A83DC, 'Hook_GymField_Event', 0x021BC900),
            (167, 0x021A8CB0, 'Hook_GymField_Event', 0x021BC900),
            (167, 0x021AB316, 'Hook_GymField_Event', 0x021BC900),
        ),
    ),
    FeaturePatch(
        id='battle_scan',
        name='Battle Scan',
        source='nds/payload/battle_scan.c',
        ov_bl_hooks=(
            (167, 0x021CF240, 'Hook_BattleScan_GetClientID',       0x021B9174),
            (287, 0x021F9D10, 'Hook_BattleScan_InitSlot',          0x021F9AE0),
            (287, 0x021F9D4E, 'Hook_BattleScan_InitSlot',          0x021F9AE0),
            (287, 0x021F9D76, 'Hook_BattleScan_InitSlot',          0x021F9AE0),
            (287, 0x021F6CF8, 'Hook_BattleScan_CheckCanSwitch',    0x021FA0E0),
            (287, 0x021FA170, 'Hook_BattleScan_CheckCanSwitch',    0x021FA0E0),
            (287, 0x021F8C32, 'Hook_BattleScan_FormatSwitchError', 0x021FA158),
        ),
    ),
    FeaturePatch(
        id='battle_ai',
        name='Boundless Enemy AI Policy',
        source='nds/payload/battle_ai.c + shared/battle_ai_policy.c',
        ov_bl_hooks=(
            (170, 0x0217F836, 'Hook_AI_RecordChoice', 0x020159DC),
        ),
        ov_entry_hooks=(
            (167, 0x0219D604, 'Hook_AI_InitIllusionDisguise',    'f8b582b0'),
            (167, 0x021AB954, 'Hook_AI_CalcDamage',              'f0b58db0'),
            (167, 0x021B51AC, 'Hook_AI_ShouldSwitchIfChoiced',   'f8b584b0'),
            (167, 0x021B5C4C, 'Hook_AI_PickBestMonToSwitchInto', 'f8b58ab0'),
            (170, 0x02181920, 'Hook_AI_GuessAbility',            'f8b584b0'),
        ),
        ov_ptr_hooks=(
            (170, OV170_OPCODE_TABLE_ADDR + 44 * 4,  'Hook_AI_Op44_IfTypeEff',         0x02180659),
            (170, OV170_OPCODE_TABLE_ADDR + 81 * 4,  'Hook_AI_Op81_IfTargetIsAlly',    0x02180D69),
            (170, OV170_OPCODE_TABLE_ADDR + 94 * 4,  'Hook_AI_Op94_TargetAttackerCat', 0x02181145),
            (170, OV170_OPCODE_TABLE_ADDR + 117 * 4, 'Hook_AI_Op117_AtkLtSpA',         0x02181775),
            (170, OV170_OPCODE_TABLE_ADDR + 118 * 4, 'Hook_AI_Op118_AtkGtSpA',         0x02181785),
            (170, OV170_OPCODE_TABLE_ADDR + 119 * 4, 'Hook_AI_Op119_AtkEqSpA',         0x02181795),
        ),
    ),
    FeaturePatch(
        id='overworld_encounters',
        name='Overworld Encounters + Toggle + Transient Actor Save Hygiene',
        source='nds/payload/overworld_qol.c + patches/nds/ow_encounters_al{6,7}.bin',
        arm9_entry_hooks=(
            (0x0200FB70, 'Hook_ActorSave_Save', 'f8b582b0'),
            (0x0200FBB8, 'Hook_ActorSave_Load', 'f8b5061c'),
        ),
        al4_bl_hooks=(
            (OW_AL4_HOOK_ADDR, 'Hook_OW_SpriteHook', OW_AL4_HOOK_ORIG),
        ),
        ov_bl_hooks=(
            (36, 0x0217FD3C, 'Hook_OW_MapLoad',            0x021A1640),
            (36, 0x0218022C, 'Hook_OW_FieldInit',          0x021A1690),
            (36, 0x021815E6, 'Hook_OW_FieldTick_Gate',     0x01FFFE5C),
            (36, 0x021A18CA, 'Hook_OW_WildEncounter_Gate', COL_WILD_BATTLE_HOOK),
            (36, 0x021B4066, 'Hook_OW_GyoePos',            0x021B41F4),
        ),
        ov_ptr_hooks=(
            (36, 0x021D0420, 'Hook_OW_GyoeInit', 0x021B3E51),
            (36, 0x021D0424, 'Hook_OW_GyoeDel',  0x021B3E95),
        ),
    ),
    FeaturePatch(
        id='nuzlocke_default_no',
        name='Nuzlocke Intro Defaults to No',
        source='Collection r31 intro script 15',
        al6_byte_patches=(
            (
                # Cmd 0x03 arg2: 1 selects row 0 (Yes), 0 selects row 1 (No).
                # OV294 0x021A3482 maps this argument to the menu cursor.
                0x02235E78,
                struct.pack('<I', 1),
                struct.pack('<I', 0),
                'Nuzlocke intro prompt: default cursor to No',
            ),
        ),
    ),
    FeaturePatch(
        id='difficulty_rules',
        name='Difficulty-Driven Edge EXP Caps, Forced Set, No Items & TR3D Overrides',
        source='nds/payload/difficulty_rules.c',
        arm9_ptr_hooks=(
            (0x020308C4, 'Hook_TrainerParty_Difficulty', 0x02216AB9),
        ),
        arm9_byte_patches=(
            # Config_Init @ 0x020089C0: vanilla clears config bit 6 (Shift). OR it on instead
            # so New Game / wiped config defaults to Set; Easy Mode can still pick Shift.
            (0x020089E6, b'\x8a\x43', b'\x0a\x43',
             'Config_Init: default Battle Style to Set (bit 6) instead of Shift'),
        ),
        # The old AL[4] buffer at 0x02216DCB overlaps the OST routine at
        # 0x02216DE0. Keep the six 16-byte boss records above the original
        # locals, as in the native TrainerUtil_LoadParty stack buffer.
        al4_byte_patches=(
            (0x02216ABA, bytes.fromhex('87b0'), bytes.fromhex('9fb0'), 'Trainer party: reserve 96 extra stack bytes'),
            (0x02216AE8, bytes.fromhex('654c'), bytes.fromhex('07ac'), 'Trainer party: use sp + 0x1c for boss records'),
            (0x02216BE6, bytes.fromhex('07b0'), bytes.fromhex('1fb0'), 'Trainer party: restore full stack frame'),
        ),
        al4_entry_hooks=(
            (0x02215754, 'Hook_EdgeEXP_ClampBattleExp',  '70b50e4b'),
            (0x022157B8, 'Hook_EdgeEXP_ClampExpAtLevel', 'f7b50b4d'),
        ),
        al6_entry_hooks=(
            (0x02232088, 'Hook_Collection_GetOptionFlags', '064b10b5'),
            (0x022334DC, 'Hook_Difficulty_GetLevelCap',    '10b5fef7'),
            (0x022334F0, 'Hook_DexNav_ClampLevel',         '10b50400'),
        ),
        al6_byte_patches=(
            (
                0x02235DAC,
                struct.pack('<12I', 0x1E, 0x2F, 0, 1, 0, 0, 0x03, 0x13, 0x14, 1, 0, 0),
                struct.pack('<12I', 0x1E, 0x30, 0, 1, 0, 0, 0x01, 0x06, 0x00, 0, 0, 0),
                'Nuzlocke intro script: skip Set battle style question (governed by Difficulty Mode)',
            ),
        ),
        ov_bl_hooks=(
            (167, 0x02199AD0, 'Hook_Challenge_GetBattleStyle', NUZ_BATTLE_STYLE_ADDR),
            (167, 0x0219BDCE, 'Hook_Challenge_GetBattleStyle', NUZ_BATTLE_STYLE_ADDR),
            (167, 0x021B17C6, 'Hook_Challenge_NoBattleItems',  0x021B91B0),
        ),
    ),
    FeaturePatch(
        id='battle_info_hud',
        name='Battle Info HUD Redesign, Native Capture % Pills & Quick Throw Poké Ball',
        source='nds/payload/battle_info.c',
        arm9_bl_hooks=(
            (0x0202AAEE, 'Hook_Infowin_DrawComm', 0x020454D4),
        ),
        al6_entry_hooks=(
            (0x022335E0, 'Hook_BattleInfo_GaugeUpdate',   'f0b5adb0'),
            (0x02233838, 'Hook_BattleInfo_GaugeExit',     '074b10b5'),
            (0x02233870, 'Hook_BattleInfo_DrawMoveTiles', 'ac23f0b5'),
        ),
        ov_bl_hooks=(
            (167, 0x021CEF72, 'Hook_BattleInfo_StartTargetSelect', 0x021CEF94),
            (168, 0x021F0F82, 'Hook_BattleInfo_GaugeDrawName',     0x02021CFC),
            (168, 0x021EDAB6, 'Hook_BattleInfo_PrintMoveName',     0x02021CFC),
            (168, 0x021EAE44, 'Hook_BattleInfo_DrawTargetPanels',  0x021EDC58),
            (168, 0x021EDD70, 'Hook_BattleInfo_PrintTargetName',   0x02021CFC),
            # Native Gen 5 Battle Bag Capture % Pills (OV 286 list cards + detail screen)
            (286, 0x021F4830, 'Hook_BattleBag_DrawQty',            0x02233A08),
            (286, 0x021F4BF0, 'Hook_BattleBag_DrawQty',            0x021F470C),
            # Quick Throw Last Used Poké Ball (OV 167 commit/root-menu + OV 168 Root Menu Infowin HUD)
            (167, 0x021B4100, 'Hook_QuickThrow_OnCommitBagItem',   0x021CF914),
            (167, 0x021B371C, 'Hook_QuickThrow_StartRootMenu',     0x02233860),
            (167, 0x021B3736, 'Hook_QuickThrow_CheckRootMenu',     0x021CF030),
            (168, 0x021EBABE, 'Hook_QuickThrow_DrawRootHud',       0x02048244),
            (168, 0x021EBED0, 'Hook_QuickThrow_DrawRootHud',       0x02048244),
        ),
        ov_byte_patches=(
            (286, 0x021F6DDB, b'\x05', b'\x06', 'OV 286 win[6] qty width 5 -> 6 tiles (48px) for Capture % pill'),
            (286, 0x021F6DE7, b'\x05', b'\x06', 'OV 286 win[8] qty width 5 -> 6 tiles (48px) for Capture % pill'),
            (286, 0x021F6DF3, b'\x05', b'\x06', 'OV 286 win[10] qty width 5 -> 6 tiles (48px) for Capture % pill'),
            (286, 0x021F6DFF, b'\x05', b'\x06', 'OV 286 win[12] qty width 5 -> 6 tiles (48px) for Capture % pill'),
            (286, 0x021F6E0B, b'\x05', b'\x06', 'OV 286 win[14] qty width 5 -> 6 tiles (48px) for Capture % pill'),
            (286, 0x021F6E17, b'\x05', b'\x06', 'OV 286 win[16] qty width 5 -> 6 tiles (48px) for Capture % pill'),
            (286, 0x021F6E23, b'\x05', b'\x06', 'OV 286 win[18] qty width 5 -> 6 tiles (48px) for Capture % pill'),
            (286, 0x021F6E2F, b'\x05', b'\x06', 'OV 286 win[20] qty width 5 -> 6 tiles (48px) for Capture % pill'),
            (286, 0x021F6E3B, b'\x05', b'\x06', 'OV 286 win[22] qty width 5 -> 6 tiles (48px) for Capture % pill'),
            (286, 0x021F6E47, b'\x05', b'\x06', 'OV 286 win[24] qty width 5 -> 6 tiles (48px) for Capture % pill'),
            (286, 0x021F6E53, b'\x05', b'\x06', 'OV 286 win[26] qty width 5 -> 6 tiles (48px) for Capture % pill'),
            (286, 0x021F6E5F, b'\x05', b'\x06', 'OV 286 win[28] qty width 5 -> 6 tiles (48px) for Capture % pill'),
            (286, 0x021F6E77, b'\x05', b'\x0a', 'OV 286 win[32] detail qty width 5 -> 10 tiles (80px) for Capture % pill'),
        ),
    ),
    FeaturePatch(
        id='select_quick_menu',
        name='SELECT Quick Menu (Portable PC, Season, Fake RTC 1h Day Cycle, Auto Run & Wii Infinite Repel)',
        source='nds/payload/overworld_qol.c',
        arm9_entry_hooks=(
            (0x02034F6C, 'Hook_Season_GetRTC',         '08b584b0'),
            (0x02044238, 'Hook_FakeRTC_GetTime',       '034a031c'),
            (0x02044260, 'Hook_FakeRTC_GetTimeSeconds','18b4074c'),
        ),
        ov_bl_hooks=(
            (36, 0x02181840, 'Hook_PortablePC_CheckSelect', 0x02176EC4),
        ),
        ov_byte_patches=(
            (36, 0x02181728, b'\x7e\xf6\xb2\xfb', b'\x01\xf0\xd4\xfa',
             'OV 36 SELECT: bypass BB2 Auto Run-only ITCM hook so SELECT opens full Quick Menu (10091)'),
        ),
    ),
    FeaturePatch(
        id='hidden_grotto_respawn',
        name='Hidden Grotto 100% 256-Step Respawn',
        source='nds/payload/trampolines.s',
        ov_bl_hooks=(
            (36, 0x0218251C, 'Hook_HiddenGrotto_RespawnChance', 0x0221AD90),
        ),
    ),
    FeaturePatch(
        id='stability_fixes',
        name='Stability Fixes, Overflow Learnsets, VBlank-Safe GX DMA & melonDS JIT Free Touch',
        source='nds/payload/stability_fixes.c + nds/payload/trampolines.s',
        arm9_bl_hooks=(
            (0x02075E16, 'Hook_GX_BeginLoadBGExtPltt',  0x02076C60),
            (0x02075F0A, 'Hook_GX_EndLoadBGExtPltt',    0x02076758),
            (0x02075F32, 'Hook_GXS_BeginLoadBGExtPltt', 0x02076C80),
            (0x02075FE2, 'Hook_GXS_EndLoadBGExtPltt',   0x020767F4),
            (0x0207613A, 'Hook_GX_BeginLoadTex',        0x02076CA0),
            (0x0207629A, 'Hook_GX_EndLoadTex',          0x02076860),
            (0x020762B6, 'Hook_GX_BeginLoadTexPltt',    0x02076CB0),
            (0x02076356, 'Hook_GX_EndLoadTexPltt',      0x0207695C),
        ),
        arm9_blx_to_bl_hooks=(
            (0x02076172, 'Hook_GX_LoadTex',          b'\x83\xb0\x0b\x1c'),
        ),
        arm9_ptr_hooks=(
            (0x020074A8, 'Hook_SaveControl_InitNewGame', 0x0203AD95),
            (0x020074B0, 'Hook_SaveControl_Erase',       0x022043F9),
        ),
        arm9_byte_patches=(
            (0x020304C2, b'\x00\x28\x00\xda', b'\x41\x04\x00\xd5',
             'WalkingPokemon GetFieldPokemonActorLUTIndex: clamp unsigned 0xFFFF -> 0'),
            (0x02041DB0, b'\x04\xd0', b'\x10\xd0',
             'NetState_End: return early when _pNetState == NULL'),
        ),
        al4_ptr_hooks=(
            (0x02211AF4, 0x0203A24D, 'Hook_GFL_HeapFree_JitTouch'),
        ),
        ov_bl_hooks=(
            (166, 0x0219CF94, 'Hook_BattleEnd_BurmyTerrain',    0x0219D58C),
            (287, 0x021F6308, 'Hook_OV287_LoadWrapAbilityDesc', 0x0204898C),
            (287, 0x021F6688, 'Hook_OV287_LoadWrapMoveDesc',    0x0204898C),
            (36,  0x02183AE8, 'Hook_G3DActorSetAnimFrame_Zero', 0x020499E4),
            (36,  0x021A98E0, 'Hook_FindScriptActor_Self',      0x02155184),
        ),
        ov_byte_patches=(
            # OV167 creates heaps 18, 20, then 19 in Heap 1. Match the
            # 0xBD00 ArenaLo growth or the Castelia multi battle hangs on entry.
            (167, 0x02199BF4, b'\x00\xbd\x10\x00', b'\x00\x00\x10\x00',
             'Battle heap 19: reserve 1 MiB within the 4 MiB DS memory budget'),
            (142, 0x0219D932, b'\x36\x20', b'\x3c\x20',
             'Field Bag CellActorUnit_Create capacity 54 -> 60 (Fairy icon overflow fix)'),
            (144, 0x0219F5E0, b'\x80\x20', b'\xc0\x20',
             'Town Map CellActorUnit_Create capacity 128 -> 192'),
            (36,  0x0217F622, b'\x0f\x21', b'\x16\x21',
             'FieldHeap 0x15 DS-mode budget: R0 - 0x16000 instead of 0xF000 (-28 KB, fixes 4 MB Heap 1 OOM on SubScreen 0x70)'),
            (36,  0x02188EB4, b'\x06\x60', b'\xc0\x46',
             'MessageBGPrinter_DeleteAllSubMessageWindow: NOP premature NULL clear'),
            (36,  0x021A98E4, b'\x03\xe0', b'\x02\xe0',
             'FindScriptActor(SCRIPT_ACTOR_SELF): store returned actor in r6'),
            (197, 0x021BCC24, b'\xc9\x68', b'\xc0\x46',
             'MysteryAlbum_LoadIcon: pass NNSG2dPaletteData* instead of pRawData'),
            # Move Relearner (OV 258) opens Summary (OV 207, 0xFC000) while still alive on Heap 1 (0x195200).
            # OV 258 actually uses ~0x16500 of its 0x3F800 (0x7F<<11) child heap, leaving Heap 1 ~37 KB short
            # of 0xFC000 on 4-move Pokémon. Trimming OV 258 to 0x28000 (0x50<<11) gives +71 KB inside OV 258
            # and +57 KB free on Heap 1 above Summary's 0xFC000 child heap.
            (258, 0x021998C4, b'\x7f\x22', b'\x50\x22',
             'MoveTutorProc_Init: trim HEAPID_MOVE_TUTOR 0x3F800 -> 0x28000 so 4-move Summary fits in Heap 1'),
        ),
    ),
    FeaturePatch(
        id='default_qwerty_keyboard',
        name='Default Name Input Keyboard to QWERTY (Backported from 3DS)',
        source='tools/nds/patch_features.py',
        arm9_byte_patches=(
            # TrainerGameInfo_ClearKeyboardTypes @ 0x0200C858: fill keyboardTypes[12] with 3 (QWERTY)
            (0x0200C858, b'\x00\x21', b'\x03\x21',
             'TrainerGameInfo_ClearKeyboardTypes: initialize saved keyboard slots to KEYBOARD_TYPE_QWERTY (3)'),
        ),
        ov_byte_patches=(
            # NameEntry_ProcInit @ 0x021D96F8: after NAME_ENTRY_GAME_SYNC_ID (12) branches out on UPPERCASE (0),
            # force every other keyboard entry to open on QWERTY (3): movs r0,#3; str r0,[sp,#0x18]; b 0x021D972A
            (280, 0x021D96F8, b'\xa8\x6a\x00\x28\x15\xd0', b'\x03\x20\x06\x90\x15\xe0',
             'NameEntry_ProcInit: open all non-Game-Sync keyboards on KEYBOARD_TYPE_QWERTY (3)'),
        ),
    ),
    FeaturePatch(
        id='quick_save',
        name='Quick Save',
        source='nds/payload/quick_save.c',
        ov_bl_hooks=(
            (12, 0x0215C54E, 'Hook_EventSave_Update', 0x02163B38),
        ),
    ),
    FeaturePatch(
        id='overwrite_existing_save',
        name='Allow New Game to Overwrite Existing Save',
        source='tools/nds/build_patch.py',
        arm9_byte_patches=(
            # SaveControl_IsNewGameOverSave @ 0x0200746C: always return FALSE so a New Game
            # started while a save exists can write over that file (vanilla Gen V refuses).
            (0x0200746C, b'\x10\xb5\x04\x1c', b'\x00\x20\x70\x47',
             'SaveControl_IsNewGameOverSave: always allow overwrite (movs r0,#0; bx lr)'),
        ),
    ),
    FeaturePatch(
        id='memory_link_and_new_game_difficulty',
        name='Always-On Memory Link, Key System Removal & Save-Tied New Game Difficulty Picker',
        source='nds/payload/difficulty_rules.c',
        arm9_byte_patches=(
            # MemoryLinkSave_IsMemoryFlagSet @ 0x02010B90: always return TRUE (all Memory Link events active).
            (0x02010B90, b'\x30\xb4\xcd\x0f', b'\x01\x20\x70\x47',
             'MemoryLinkSave_IsMemoryFlagSet: always on (movs r0,#1; bx lr)'),
            # MemoryLinkSave_IsPlayerLinked @ 0x02010BCC: always return TRUE.
            (0x02010BCC, b'\x18\x22\x4a\x43', b'\x01\x20\x70\x47',
             'MemoryLinkSave_IsPlayerLinked: always linked (movs r0,#1; bx lr)'),
        ),
        ov_byte_patches=(
            # OV 12 EventGameClear GAME_CLEAR_STATE_UNOVA_LINK @ 0x0215A2BA: never launch Key System unlock after HoF.
            (12, 0x0215A2BA, b'\x04\x98', b'\x0d\xe0',
             'EventGameClear: skip GAME_CLEAR_STATE_UNOVA_LINK'),
            # OV 12 ScriptCommand_Keysystem_CallUnovaLinkKeyUnlock @ 0x0216A8D4: consume 1 script arg (ScriptReadAny) & return FALSE.
            (12, 0x0216A8D4, bytes.fromhex('f0b585b00f1c061c381c'), bytes.fromhex('08b5eaf71bf8002008bd'),
             'ScriptCommand_Keysystem_CallUnovaLinkKeyUnlock: no-op (never open Key System)'),
            # OV 162 StartMenu_WaitPrint @ 0x0219DD1E: suppress STATE_KEY_NOTICE popup.
            (162, 0x0219DD1E, b'\x10\xd1', b'\x10\xe0',
             'StartMenu_WaitPrint: skip STATE_KEY_NOTICE'),
            # OV 162 StartMenu_InitItems @ 0x0219F2B0: drop ITEM_UNOVA_LINK (8) and advance n by +2 instead of +3.
            # TODO: Explore how to handle Black City / White Forest switching without Key System.
            (162, 0x0219F2B0, bytes.fromhex('0823b21c8354a868e41c'), bytes.fromhex('c046c046c046a868a41c'),
             'StartMenu_InitItems: remove ITEM_UNOVA_LINK from Start Menu'),
            # OV 162 StartMenu_ShowSavedGame @ 0x0219F63E: hide Key System Settings panel & key icons (always load screen 8).
            (162, 0x0219F63E, b'\x68\x69', b'\x49\xe0',
             'StartMenu_ShowSavedGame: hide Key System Settings box'),
            # OV 162 NewGame_ImportOutsideData @ 0x021A051E: never import external SaveOutside Unova Link keys into New Game.
            (162, 0x021A051E, b'\x20\x1c', b'\x07\xe0',
             'NewGame_ImportOutsideData: skip SaveOutside_CopyKeysToSave'),
        ),
        ov_ptr_hooks=(
            (162, 0x021A1718, 'Hook_StartMenu_NewGame', 0x0219E0E9),
        ),
        ov_bl_hooks=(
            (12,  0x0216AA68, 'Hook_MemoryLink_GetPlayerGender', 0x02010BD8),
            (12,  0x0216AA72, 'Hook_MemoryLink_GetPlayerName',   0x02010BE4),
            # Collection r31 chains OV 162 @ 0x021A0332 -> 0x02233D94 (Nuzlocke intro commit -> NewGame_ImportOutsideData).
            (162, 0x021A0332, 'Hook_NewGame_ApplyDifficulty',    0x02233D94),
        ),
    ),
    FeaturePatch(
        id='ui_themes',
        name='Runtime UI Theme (Black 2 / White 2), Intro Skin Picker & 8-Color Accent Theme',
        source='nds/payload/ui_themes.c',
        arm9_entry_hooks=(
            (0x0204B37C, 'Hook_ReadNCLR_Arc', '70b5151c'),
        ),
        arm9_bl_hooks=(
            (0x0204AA48, 'Hook_Arc_TrackCreate',      0x02215A50),
            (0x0204AB16, 'Hook_Arc_TrackFree',        0x0203A24C),
            (0x0204B10A, 'Hook_NCLR_ReadById',        0x0204B4E4),
            (0x0204B13E, 'Hook_NCLR_ReadByArc',       0x0204B600),
            (0x0204B35C, 'Hook_ReadNCLR_ById',        0x0204B4E4),
            (0x0204BC0C, 'Hook_Clact_LoadPlttData',   0x02215AB4),
            (0x0204BC2C, 'Hook_Clact_SetupPlttRange', 0x0204D9F4),
        ),
        arm9_blx_to_bl_hooks=(
            (0x0204B1BA, 'Hook_NCLR_RecolorAndFlush', b'\x2f\xf0\x78\xef'),
        ),
        al4_ptr_hooks=(
            (0x02215884, 0x02049E01, 'Hook_IntroG3d_NewScene'),
        ),
        ov_bl_hooks=(
            (36,  0x021B4F46, 'Hook_UiTheme_IsWhite2',          0x021B4EB4),
            (36,  0x021B6B22, 'Hook_UiTheme_GetGameVersion',    0x02015878),
            (36,  0x021A037C, 'Hook_Accent_IsPink',             0x02008BF0),
            (36,  0x021C6D78, 'Hook_Accent_IsPink',             0x02008BF0),
            (79,  0x021EC6C8, 'Hook_CGear_InitBaseGender',      0x02008BF0),
            (142, 0x0219D82C, 'Hook_Accent_IsPink',             0x02008BF0),
            (145, 0x0219D430, 'Hook_MedalBox_GetRankPalette',   0x0219D4CC),
            (145, 0x0219D64E, 'Hook_MedalBox_GetRankPalette',   0x0219D4CC),
            (162, 0x0219E6F8, 'Hook_StartMenu_LoadBG_Tail',     0x0204B0B8),
            (162, 0x0219E934, 'Hook_StartMenu_PrintPlayerName', 0x02021C7C),
            (186, 0x021A776E, 'Hook_TC_InitRank',               0x021A9C80),
            (186, 0x021A7ED0, 'Hook_TC_LoadCardPalette',        0x021A7CDC),
            (186, 0x021A7F64, 'Hook_TC_GetFrontChar_r5',        0x021A7EA0),
            (186, 0x021A7F84, 'Hook_TC_GetFrontScreen_r5',      0x021A7EB0),
            (186, 0x021A813A, 'Hook_TC_GetFrontScreen_r4',      0x021A7EB0),
            (186, 0x021A8160, 'Hook_TC_LoadBackScreen',         0x021A80D8),
            (186, 0x021A8D92, 'Hook_TC_LoadBackScreen',         0x021A80D8),
            (187, 0x021E957C, 'Hook_UiTheme_GetGameVersion',    0x02015878),
            (294, 0x021A393C, 'Hook_IntroG3d_NewScene',         0x02049E00),
        ),
    ),
    FeaturePatch(
        id='bag_autosort',
        name='Bag Auto-Sort (Field Bag & Battle Bag)',
        source='nds/payload/bag_autosort.c',
        ov_bl_hooks=(
            (142, 0x0219C4BA, 'Hook_Bag_InitAutoSort',   0x020086C0),
            (142, 0x0219CDEA, 'Hook_Bag_MenuSort',       0x0219BCD8),
            (142, 0x0219CE06, 'Hook_Bag_MenuSort',       0x0219BCD8),
            (286, 0x021F4D5E, 'Hook_BattleBag_AutoSort', 0x0204A934),
        ),
    ),
    FeaturePatch(
        id='party_rename',
        name='Party Rename',
        source='nds/payload/party_rename.c',
        ov_bl_hooks=(
            (207, 0x021B4004, 'Hook_Rename_Touch', 0x021B41E0),
            (12, 0x0215B69C, 'Hook_Rename_Open', 0x02016A98),
            (12, 0x0215B6A8, 'Hook_Rename_Wait', 0x02016AD4),
        ),
    ),
    FeaturePatch(
        id='capture_swap',
        name='Post-Capture Full-Party Swap',
        source='nds/payload/capture_swap.c',
        ov_bl_hooks=(
            (12,  0x02168C68, 'Hook_CapSwap_OV12_AfterBattle',   0x02016E38),
            (166, 0x0219D040, 'Hook_CapSwap_OV166_LoadBoxMsg',   0x0204898C),
            (166, 0x0219D1C4, 'Hook_CapSwap_OV166_AddMon',       0x0201FD6C),
            (166, 0x0219D200, 'Hook_CapSwap_OV166_FadeOutBgm',   0x02005EA0),
            (297, 0x021F4932, 'Hook_CapSwap_OV297_FormatPrompt', 0x02024920),
            (297, 0x021F4C40, 'Hook_CapSwap_OV297_YesNoTick',    0x021F4D28),
            (165, 0x0219BA16, 'Hook_CapSwap_OV165_IsEgg',        0x0219F4B8),
        ),
    ),
    FeaturePatch(
        id='options_menu_ov140',
        name='Consolidated Options Menu Extension (OV 140 @ 0x0219F314)',
        source='nds/overlays/ov140_options.c + nds/overlays/ov140_trampolines.s',
        ov_bl_hooks=(
            (140, 0x0219D4CA, 'Hook_OV140_AllocWork',        0x0203AAEC),
            (140, 0x0219DB72, 'Hook_OV140_AfterLoad',        0x02016AD8),
            (140, 0x0219D2E6, 'Hook_OV140_GetExtString',     0x022320C0),
            (140, 0x0219D7AC, 'Hook_OV140_GetExtString',     0x022320C0),
            (140, 0x0219D7E2, 'Hook_OV140_CreateWin',        0x020480C0),
            (140, 0x0219DD04, 'Hook_OV140_Scroll',           0x0219CEEE),
            (140, 0x0219E4B0, 'Hook_OV140_Scroll',           0x0219CEEE),
            (140, 0x0219E764, 'Hook_OV140_Scroll',           0x0219CEEE),
            (140, 0x0219D0D6, 'Hook_OV140_SetBtnSpriteAnm',  0x0204C4B8),
            (140, 0x0219E06A, 'Hook_OV140_FreeWins',         0x0203A24C),
            (140, 0x0219E514, 'Hook_OV140_FrameTick',        0x0219D1C0),
            (140, 0x0219E6E4, 'Hook_OV140_Step',             0x0219DE44),
        ),
        ov_entry_hooks=(
            (140, 0x0219CEC0, 'Hook_OV140_CommitVanilla', '10b50400'),
            (140, 0x0219E10C, 'Hook_OV140_SaveOptions',   'f0b5bb23'),
        ),
    ),
    FeaturePatch(
        id='jukebox_engine',
        name='In-Game Jukebox BGM Override Engine (AL[9] @ 0x02243300)',
        source='nds/jukebox/jukebox_engine.c + nds/jukebox/jukebox_trampolines.s + shared/jukebox_catalog.h',
        arm9_bl_hooks=(
            (0x02005AD6, 'JB_Hook_BGMPopReload',   0x0206D2AC),
            (0x02005E02, 'JB_Hook_BGMPlayCore',    0x02005D98),
            (0x02005E7A, 'JB_Hook_BGMFadeIn',      0x0200602C),
            (0x02005F00, 'JB_Hook_BGMPush',        0x02005A5C),
            (0x0202EC90, 'JB_Hook_FieldSoundSend', 0x0202F090),
        ),
        arm9_blx_to_bl_hooks=(
            (0x0203C0A8, 'JB_Hook_SaveStreamCooldown', bytes.fromhex('19490120')),
        ),
        arm9_ptr_hooks=(
            (0x020300BC, 'JB_Hook_DecideZoneBGM', 0x02018969),
        ),
        al4_blx_to_bl_hooks=(
            (0x022191EE, 'JB_Hook_AL4_StrmVolume', bytes.fromhex('2b68002b')),
        ),
        al4_ptr_hooks=(
            (0x02219228, 0x02005C19, 'JB_Hook_AL4_FrameTick'),
            (0x0221922C, 0x0200592D, 'JB_Hook_AL4_GetPlayingSeq'),
            (0x0221924C, 0x0206DCE5, 'JB_Hook_AL4_StrmStart'),
        ),
        al4_byte_patches=(
            (0x022191F2, bytes.fromhex('0fdb'), bytes.fromhex('70bd'), 'Jukebox OST stream volume tail pop {r4-r6,pc}'),
        ),
    ),
    FeaturePatch(
        id='pokedex_strategy',
        name='In-Game Strategy Guide Pokédex (OV 302/298/299/304/296)',
        source='nds/overlays/pokedex_strategy.c + nds/overlays/pokedex_trampolines.s',
        ov_bl_hooks=(
            (302, 0x021ACF1C, 'Hook_Dex_DefaultHabitat',   0x021AD624),
            (298, 0x021A04AC, 'Hook_DexDetail_StartTab',   0x021A061C),
            (298, 0x021A0562, 'Hook_DexDetail_StartTab',   0x021A061C),
            (298, 0x021A058E, 'Hook_DexDetail_OnButton',   0x0219FC70),
            (298, 0x021A1434, 'Hook_DexNav_KeyInput',      0x021A19C4),
            (298, 0x021A1886, 'Hook_DexNav_CreateButtons', 0x021A0AE0),
            (298, 0x021A1930, 'Hook_DexNav_TabToBtn',      0x021A1D10),
            (298, 0x021A1952, 'Hook_DexNav_StartPulse',    0x021A1B80),
            (298, 0x021A199A, 'Hook_DexNav_StopPulse',     0x021A1BCC),
            (298, 0x021A26DA, 'Hook_DexNav_InfoInit',      0x021A1454),
            (298, 0x021A26EC, 'Hook_DexNav_InfoSetTab',    0x021A155C),
            (298, 0x021A36D6, 'Hook_DexNav_SetTab',        0x021A155C),
            (298, 0x021A6752, 'Hook_DexNav_SetTab',        0x021A155C),
            (298, 0x021A7E02, 'Hook_DexNav_SetTab',        0x021A155C),
            (298, 0x021A2856, 'Hook_DexInfo_Init',         0x021A3128),
            (298, 0x021A2A28, 'Hook_DexInfo_OnMonChange',  0x021A2CD8),
            (298, 0x021A28E4, 'Hook_DexInfo_Touch',        0x021A2AA8),
            (298, 0x021A28F2, 'Hook_DexInfo_Keys',         0x021A2B90),
            (298, 0x021A28AE, 'Hook_DexInfo_StartOut',     0x0219FE64),
            (298, 0x021A296C, 'Hook_DexInfo_BlendUpdate',  0x0219FDEC),
            (298, 0x021A2588, 'Hook_DexInfo_End',          0x021A3124),
            (298, 0x021A303A, 'Hook_Dex_GetDisplayInfo',   0x0200D3C8),
            (298, 0x021A5898, 'Hook_Dex_GetDisplayInfo',   0x0200D3C8),
            (298, 0x021A6D16, 'Hook_Dex_GetDisplayInfo',   0x0200D3C8),
            (298, 0x021A7402, 'Hook_Dex_GetDisplayInfo',   0x0200D3C8),
            (298, 0x021A92EE, 'Hook_Dex_GetDisplayInfo',   0x0200D3C8),
        ),
        ov_veneers=(
            (298, 0x0219FD40, 'Hook_Dex_ParamGetSpecies', bytes.fromhex('8169006a00884000085a7047')),
        ),
        ov_byte_patches=(
            (296, 0x0219FAF8, bytes.fromhex('02111c07'), bytes.fromhex('01111e07'),
             'Widen Pokédex INFO description BmpWin[3] x=2,w=28 (224px) -> x=1,w=30 (240px, symmetric 10px margins)'),
            # OV 298 Unified 5-Tab Bottom Bar (INFO | AREA | MOVES | CRY | FORMS)
            (298, 0x021A15B4, b'\x08\xb5', b'\x70\x47',
             'NavBar_SetShortcutIcon: bx lr (btn[2] is now MOVES tab)'),
            (298, 0x021A192A, b'\xff\xf7\xf1\xf9', b'\xc0\x46\xc0\x46',
             'NavBar_HideArea: keep btn[2] (MOVES) visible in Habitat mode'),
            (298, 0x021A2A46, b'\x36\x00', b'\x1a\x00',
             'InfoTab OnButton case 5 (MOVES): trigger clean tab switch'),
            (298, 0x021A3A6C, b'\x8c\x00', b'\x36\x00',
             'AreaTab OnButton case 5 (MOVES): trigger clean tab switch'),
            (298, 0x021A69BE, b'\x3a\x00', b'\x1c\x00',
             'CryTab OnButton case 5 (MOVES): trigger clean tab switch'),
            (298, 0x021A84DC, b'\x80\x00', b'\x48\x00',
             'FormsTab OnButton case 5 (MOVES): trigger clean tab switch'),
            (298, 0x021ABFEC,
             bytes.fromhex('200020002000200010001000'),
             bytes.fromhex('400040003000300020002000'),
             'OV 298 CLGRP limits: CGR 32->64, PLTT 32->48, CELLANIM 16->32'),
            (298, 0x021AC334,
             bytes.fromhex('06000000b800ac0018000000050000000e000000'
                           '0a0000009000a800200000000900000012000000'
                           '090000007000a800200000000800000011000000'),
             bytes.fromhex('0b0000007000a80020000000050000000e000000'
                           '0a000000b000a800200000000900000012000000'
                           '090000009000a800200000000800000011000000'),
             'OV 298 NavBar 5-tab geometry: INFO(48) AREA(80) MOVES(112) CRY(144) FORMS(176)'),
            (298, 0x021AC224,
             bytes.fromhex('e800a800d000a800b800ac008800a8006000a8006000a8003800a8001800a8000000a800'),
             bytes.fromhex('e800a800d000a8006000a800a000a8008000a8006000a8004000a8001800a8000000a800'),
             'OV 298 NavBar alt1 (AREA hidden / Habitat): INFO(64) MOVES(96) CRY(128) FORMS(160)'),
            (298, 0x021AC248,
             bytes.fromhex('e800a800d000a800b800ac00a800a8008800a8006000a8003800a8001800a8000000a800'),
             bytes.fromhex('e800a800d000a8008000a800a000a800a000a8006000a8004000a8001800a8000000a800'),
             'OV 298 NavBar alt2 (FORMS hidden): INFO(64) AREA(96) MOVES(128) CRY(160)'),
            # Drop Unova Dex completely & always default to Habitat Dex (only HABITAT + NATIONAL remain)
            (302, 0x021AD11A, b'\x31\x1c', b'\x01\x21', 'OV 302 state3 entry: fallback dexMode 2 -> 1 (National)'),
            (302, 0x021AD28E, b'\x00\x21', b'\x01\x21', 'OV 302 search result: fallback dexMode 2 -> 1 (National)'),
            (302, 0x021AD2B4, b'\x00\x21', b'\x01\x21', 'OV 302 search cancel: fallback dexMode 2 -> 1 (National)'),
            (302, 0x021AD3C2, b'\x00\x21', b'\x01\x21', 'OV 302 list return: fallback dexMode 2 -> 1 (National)'),
            (302, 0x021AD606, b'\x00\x21', b'\x01\x21', 'OV 302 habitat exit code 4: redirect to mode 1 (National)'),
            (299, 0x021A1168, b'\x6c\xf6\x20\xf8', b'\x00\x20\xc0\x46', 'OV 299 National List: 2-button layout (hide UNOVA text)'),
            (299, 0x021A11EE, b'\x0a\x22',         b'\x09\x22',         'OV 299 National List: label slot 4 NATIONAL'),
            (299, 0x021A189E, b'\x6b\xf6\x85\xfc', b'\x00\x20\xc0\x46', 'OV 299 National List: hide top UNOVA sprite 3'),
            (299, 0x021A2434, b'\x6a\xf6\xba\xfe', b'\x00\x20\xc0\x46', 'OV 299 National List: disable top UNOVA touch hitbox'),
            (299, 0x021A247A, b'\x6a\xf6\x97\xfe', b'\x00\x20\xc0\x46', 'OV 299 National List: disable slot 4 touch in NATIONAL'),
            (304, 0x021A0630, b'\x6c\xf6\xbc\xfd', b'\x00\x20\xc0\x46', 'OV 304 Habitat List: 2-button layout (hide UNOVA sprite 85)'),
            (304, 0x021A05DC, b'\x35\x21',         b'\x36\x21',         'OV 304 Habitat List: label slot 86 NATIONAL (msg 54)'),
            (304, 0x021A0312, b'\x04\x21',         b'\x03\x21',         'OV 304 Habitat List: NATIONAL slot 86 exits with code 3'),
            (304, 0x021A0252, b'\x04\x21',         b'\x03\x21',         'OV 304 Habitat List: touching SELECT exits with code 3'),
            (304, 0x021A037A, b'\x29\x1c',         b'\x03\x21',         'OV 304 Habitat List: pressing SELECT exits with code 3'),
        ),
    ),
    FeaturePatch(
        id='mega_pokedex',
        name='In-Game Mega / Primal / Ultra / Gigantamax Pokédex Hooks',
        source='nds/payload/mega_pokedex.c',
        al4_entry_hooks=(
            (0x021FD250, 'Hook_Dex_GetFormCount', '002310b5'),
        ),
        al4_bl_hooks=(
            (0x021FD76E, 'Hook_Dex_RegisterForm', 0x021FD274),
            (0x021FD7AE, 'Hook_Dex_RegisterForm', 0x021FD274),
            (0x021FF26A, 'Hook_Dex_FormMsgId',    0x021FE1CC),
            (0x021FF3DE, 'Hook_Dex_FormMsgId',    0x021FE1CC),
        ),
    ),
    FeaturePatch(
        id='bw1_trainers',
        name='Original Black & White Protagonists (Hilbert & Hilda)',
        source='nds/payload/bw1_trainers.c',
        al4_entry_hooks=(
            (0x02215800, 'Hook_Intro_InitSkin',   'f8b51b4b'),
            (0x02215894, 'Hook_Intro_PickSkin',   'f8b50c68'),
            (0x02215A00, 'Hook_Skin_Remap32',     '02000800'),
            (0x02215A7C, 'Hook_Skin_Remap8_Read', '70b51e00'),
        ),
        ov_data_ptr_patches=(
            (294, 0x021A3064, 'Hook_Intro_ScriptTable', 0x02235698),
        ),
    ),
    FeaturePatch(
        id='remove_cgear_counter',
        name='Remove Collection C-Gear Encounter Counter',
        source='tools/nds/build_patch.py',  # merge_narcs also restores the counter's a/2/8/7 sprites
        # Nothing else references these ranges; the neighbouring Static Re-roll code and state stay.
        al6_byte_patches=(
            (0x02232CB4, bytes.fromhex(
                '10b50024054ba200e15c0433d058013419f61efc042cf5d110bdc0468c662302f0b51e4b89b0c25c0590002a31d10125'
                '65261b4b06a911cb11c111238021029205986d3201950095b8f79afe290019f60ffa144f002351220293310005980195'
                '0095b8f78dfe0400002119f6fffb0221200019f68dfa200006a919f69ffa0c360121200019f6f4f910c7952ee2d1fff7'
                'b7ff0598b9f76efd09b0f0bd0b030000b45123029066230213b50400b8f778fd244be35c002b03d0234b1b78002b3bd0'
                '224be35c002b37d1fc34e4689c4233d1684601a90af69efea0422dd0009bbf2b0bd9019b252b27d8194b1c60c520c000'
                'd3f556fafff784ff1ee01a00403a7f2a1ad801990a00283a772a15d8683b04222f2b05d8623913328a42924152420332'
                '13000b48013b195c092903d00131c154002103e0002bf5d113bdc15401339a42fbd8d3e70e030000886623020b030000'
                '8c662302'
            ), bytes(0x154), 'C-Gear counter code: cleared'),
            (0x022351B4, bytes.fromhex('0020000000200000'), bytes(8), 'C-Gear counter position: cleared'),
        ),
        ov_byte_patches=(
            (79, 0x021EBC92, b'\x47\xf0\x1f\xf8', b'\x00\xf0\xc9\xfd', 'C-Gear actors: call original 0x021EC828'),
            (79, 0x021EC940, b'\x46\xf0\x0c\xfa', b'\xfe\xf7\x88\xff', 'C-Gear touch: call original 0x021EB854'),
        ),
    ),
    FeaturePatch(
        id='hm_field_use',
        name='Field HMs Without Teaching (HM + Ability + Compatible Party Mon)',
        source='nds/payload/hm_field.c + shared/hm_field_policy.h',
        arm9_byte_patches=(
            (0x0203600C, b'\x70\xb5\x00\x24', b'\x01\x20\x70\x47',
             'doesPkmHaveTmMove: allow trading Pokemon with HM moves'),
        ),
        al4_entry_hooks=(
            (0x02219458, 'Hook_HM_FindPartyUser', '70b50e4b'),
        ),
        ov_entry_hooks=(
            (12, 0x02156860, 'Hook_HM_ScriptPartyHasMoveAny', 'f8b50d1c'),
            (165, 0x0219D9B8, 'Hook_HM_PartyGetHMResult', '08b53631'),
        ),
        ov_bl_hooks=(
            (12, 0x0215BFDE, 'Hook_HM_TownMapFly',        0x0221939C),
            (165, 0x0219FB5C, 'Hook_HM_PartyMenuSetItems', 0x02212884),
            (165, 0x0219CEE4, 'Hook_HM_PartyDoMenuItem',   0x02234198),
            (207, 0x021B97D2, 'Hook_HM_SummarySkillKeys',  0x021B9804),
        ),
    ),
    FeaturePatch(
        id='trainer_rematch_mega_roar',
        name='Talk-to-Rematch Beaten Trainers, Mega Roar & PC-Port 3D Battle Stages',
        source='nds/payload/trainer_rematch.c + shared/trainer_rematch.h + shared/pc_battle_bgs.h',
        ov_bl_hooks=(
            (36, 0x021A1B08, 'Hook_PcBattleSceneZone',    0x020173AC),
            (36, 0x021A1DF6, 'Hook_PcBattleSceneTrainer', 0x020307FC),
        ),
        ov_ptr_hooks=(
            (12,  0x0216B794, 'Hook_ScriptCmd_TrainerFlagGet',  0x02155FF1),
            (167, 0x021D740C, 'Hook_BattleClient_ScChangeForm', 0x022216E1),
        ),
    ),
)


# ============================================================================
# Registry Conflict Detection & Aggregated Accessors
# ============================================================================

# Private extensions participate in the same overlap and symbol validation.
from tools.nds.local_extensions import load_local_extension
_local_extension = load_local_extension()
if _local_extension is not None:
    LAYER1_FEATURES += tuple(_local_extension.FEATURES)


def validate_feature_registry(
    features: tuple[FeaturePatch, ...] = LAYER1_FEATURES,
    syms: dict[str, int] | None = None,
) -> dict[str, int]:
    """Assert zero byte-range overlap across all features and verify every referenced symbol exists."""
    seen_ids: set[str] = set()
    claimed: dict[tuple[str, int], str] = {}
    counts: dict[str, int] = {}

    def claim(region: str, addr: int, size: int, owner: str) -> None:
        for b in range(addr, addr + size):
            key = (region, b)
            if key in claimed:
                raise AssertionError(
                    f'Patch collision in {region} @ {b:#010x}: {claimed[key]} vs {owner}!'
                )
            claimed[key] = owner

    def check_sym(sym: str, owner: str) -> None:
        if syms is not None and sym not in syms:
            raise AssertionError(f'Missing compiled symbol {sym!r} required by {owner}!')

    for feat in features:
        assert feat.id not in seen_ids, f'Duplicate feature id: {feat.id}'
        seen_ids.add(feat.id)
        n_sites = 0

        for addr, sym, _ in feat.arm9_entry_hooks:
            claim('ARM9', addr, 16, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for addr, sym, _ in feat.arm9_bl_hooks:
            claim('ARM9', addr, 4, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for addr, sym, exp_b in feat.arm9_blx_to_bl_hooks:
            claim('ARM9', addr, len(exp_b), f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for addr, sym, _ in feat.arm9_ptr_hooks:
            claim('ARM9', addr, 4, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for addr, exp_b, new_b, desc in feat.arm9_byte_patches:
            assert len(exp_b) == len(new_b), f'{feat.id} ARM9 patch len mismatch: {desc}'
            claim('ARM9', addr, len(new_b), f'{feat.id}:{desc}')
            n_sites += 1

        for addr, sym, _ in feat.al4_entry_hooks:
            claim('AL4', addr, 16, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for addr, sym, _ in feat.al4_bl_hooks:
            claim('AL4', addr, 4, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for addr, sym, exp_b in feat.al4_blx_to_bl_hooks:
            assert len(exp_b) == 4
            claim('AL4', addr, 4, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for addr, _, sym in feat.al4_ptr_hooks:
            claim('AL4', addr, 4, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for addr, exp_b, new_b, desc in feat.al4_byte_patches:
            assert len(exp_b) == len(new_b), f'{feat.id} AL4 patch len mismatch: {desc}'
            claim('AL4', addr, len(new_b), f'{feat.id}:{desc}')
            n_sites += 1

        for addr, sym, _ in feat.al6_entry_hooks:
            claim('AL6', addr, 16, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for addr, _, sym in feat.al6_data_ptr_patches:
            claim('AL6', addr, 4, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for addr, exp_b, new_b, desc in feat.al6_byte_patches:
            assert len(exp_b) == len(new_b), f'{feat.id} AL6 patch len mismatch: {desc}'
            claim('AL6', addr, len(new_b), f'{feat.id}:{desc}')
            n_sites += 1

        for oid, addr, sym, _ in feat.ov_bl_hooks:
            claim(f'OV{oid}', addr, 4, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for oid, addr, sym, _ in feat.ov_entry_hooks:
            claim(f'OV{oid}', addr, 16, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for oid, addr, sym, _ in feat.ov_ptr_hooks:
            claim(f'OV{oid}', addr, 4, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for oid, addr, sym, _ in feat.ov_data_ptr_patches:
            claim(f'OV{oid}', addr, 4, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1
        for oid, addr, exp_b, new_b, desc in feat.ov_byte_patches:
            assert len(exp_b) == len(new_b), f'{feat.id} OV{oid} patch len mismatch: {desc}'
            claim(f'OV{oid}', addr, len(new_b), f'{feat.id}:{desc}')
            n_sites += 1
        for oid, addr, sym, exp_b in feat.ov_veneers:
            assert len(exp_b) == 12
            claim(f'OV{oid}', addr, 12, f'{feat.id}:{sym}')
            check_sym(sym, feat.id)
            n_sites += 1

        counts[feat.id] = n_sites

    return counts


def collect_hooks(features: tuple[FeaturePatch, ...] = LAYER1_FEATURES) -> dict[str, list]:
    """Flatten all FeaturePatch entries into region-grouped lists (in feature order)."""
    out: dict[str, list] = {
        'arm9_entry': [],
        'arm9_bl': [],
        'arm9_blx_to_bl': [],
        'arm9_ptr': [],
        'arm9_bytes': [],
        'al4_entry': [],
        'al4_bl': [],
        'al4_blx_to_bl': [],
        'al4_ptr': [],
        'al4_bytes': [],
        'al6_entry': [],
        'al6_data_ptr': [],
        'al6_bytes': [],
        'ov_bl': [],
        'ov_entry': [],
        'ov_ptr': [],
        'ov_data_ptr': [],
        'ov_bytes': [],
        'ov_veneers': [],
    }
    for feat in features:
        out['arm9_entry'].extend(feat.arm9_entry_hooks)
        out['arm9_bl'].extend(feat.arm9_bl_hooks)
        out['arm9_blx_to_bl'].extend(feat.arm9_blx_to_bl_hooks)
        out['arm9_ptr'].extend(feat.arm9_ptr_hooks)
        out['arm9_bytes'].extend(feat.arm9_byte_patches)
        out['al4_entry'].extend(feat.al4_entry_hooks)
        out['al4_bl'].extend(feat.al4_bl_hooks)
        out['al4_blx_to_bl'].extend(feat.al4_blx_to_bl_hooks)
        out['al4_ptr'].extend(feat.al4_ptr_hooks)
        out['al4_bytes'].extend(feat.al4_byte_patches)
        out['al6_entry'].extend(feat.al6_entry_hooks)
        out['al6_data_ptr'].extend(feat.al6_data_ptr_patches)
        out['al6_bytes'].extend(feat.al6_byte_patches)
        out['ov_bl'].extend(feat.ov_bl_hooks)
        out['ov_entry'].extend(feat.ov_entry_hooks)
        out['ov_ptr'].extend(feat.ov_ptr_hooks)
        out['ov_data_ptr'].extend(feat.ov_data_ptr_patches)
        out['ov_bytes'].extend(feat.ov_byte_patches)
        out['ov_veneers'].extend(feat.ov_veneers)
    return out
