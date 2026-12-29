"""Single source of truth for Boundless Vol. 3 BW1 relocation offsets.

Every constant here mirrors `compat/boundless-vol3/src/vol3_bw1_offsets.h` so
the 3DS resident C ELF compiles ROM-free while `build_vol3_pak.py` validates
and pads Vol. 2 NARCs to these exact deterministic base indices before
appending BW1 content.
"""
from __future__ import annotations

# Canonical No-Intro SHA-1 of Pokemon Black (USA, Europe) (IRBO)
BW1_BLACK_US_SHA1 = "26ad0b9967aa279c4a266ee69f52b9b2332399a5"

# Distinct 3DS CIA / PAK identity so Vol. 3 installs cleanly alongside Vol. 2
VOL3_COMPAT_ID = "boundless-vol3"
VOL3_COMPAT_VERSION = "3.0.0-alpha1"
VOL3_PAK_BUILD_ID = "black2-nitrofs-1"
VOL3_CIA_TITLE_ID = "000400000F930000"
VOL3_CIA_PRODUCT_CODE = "CTR-P-BBV3"

# Deterministic NARC base indices (strictly above Vol. 2 Boundless B2 maxima)
VOL3_BW1_ZONE_BASE = 1280          # BB2 has 1268 zones; BW1 adds 427 -> 1280..1706
VOL3_BW1_AREA_BASE = 912           # BB2 has 894 areas; BW1 adds 282 -> 912..1193
VOL3_BW1_MATRIX_BASE = 688         # BB2 has 677 matrices; BW1 adds 255 -> 688..942
VOL3_BW1_MAP_BASE = 2208           # BB2 has 2176 map chunks; BW1 adds 649 -> 2208..2856
VOL3_BW1_TEX_BASE = 912            # BB2 has 895 texture sets; BW1 adds 282 -> 912..1193
VOL3_BW1_EXT_PROP_BASE = 104       # BB2 has 96 ext prop bundles; BW1 adds 52 -> 104..155
VOL3_BW1_INT_PROP_BASE = 128       # BB2 has 116 int prop bundles; BW1 adds 64 -> 128..191
VOL3_BW1_OW_GFX_BASE = 4000        # BB2 has 3966 OW gfx; BW1 adds 764 -> 4000..4763
VOL3_BW1_OBJ_CODE_BASE = 10000     # Strictly above BB2 max obj_code (~8845), dense 10000 + bw1_idx
VOL3_BW1_ACTOR_TABLE_BASE = 1664   # BB2 has 1651 FieldActorConfig entries; BW1 adds 799 -> 1664..2462
VOL3_BW1_ACTOR_COUNT_MAX = 896     # Upper bound for dense BW1 objCode range (10000..10895)
# Unremapped Rosa companion sprite slot (outside a/0/4/8 209..226 so bb2_bw1_remap_file never swaps Rosa -> Hilda)
ROSA_COMPANION_OW_TEX_ID = 3999
CELEBI_OW_TEX_ID = 1641   # 0x0669: Celebi (species 251) follower OW texture in a/0/4/8
WEAVILE_OW_TEX_ID = 2083  # 0x0823: Weavile (species 461) follower OW texture in a/0/4/8
SNEASEL_OW_TEX_ID = 1565  # 0x061D: Sneasel (species 215) follower OW texture in a/0/4/8
VOL3_SNEASEL_OBJ_CODE = VOL3_BW1_OBJ_CODE_BASE + VOL3_BW1_ACTOR_COUNT_MAX - 4         # 10892
VOL3_WEAVILE_OBJ_CODE = VOL3_BW1_OBJ_CODE_BASE + VOL3_BW1_ACTOR_COUNT_MAX - 3         # 10893
VOL3_CELEBI_OBJ_CODE = VOL3_BW1_OBJ_CODE_BASE + VOL3_BW1_ACTOR_COUNT_MAX - 2          # 10894
VOL3_ROSA_COMPANION_OBJ_CODE = VOL3_BW1_OBJ_CODE_BASE + VOL3_BW1_ACTOR_COUNT_MAX - 1  # 10895
VOL3_BW1_ENTITY_BASE = 896         # BB2 has 881 entity files; BW1 adds 428 -> 896..1323
VOL3_BW1_SCRIPT_FILE_BASE = 1856   # BB2 has 1819 script files; BW1 adds 899 -> 1856..2754
VOL3_BW1_TEXT_BANK_BASE = 960      # BB2 has 941 text banks; BW1 adds 472 -> 960..1431
VOL3_BW1_FRONT_SPRITE_BASE = 317  # First aligned eight-file slot after 2534 front sprite files
VOL3_KANTO_TRAINER_BASE = 1960
VOL3_KANTO_TRAINER_COUNT = 40
VOL3_JOHTO_EXTRA_COUNT = 69
VOL3_BW1_TRAINER_BASE = 1344       # BB2 max trpoke=1330; BW1 adds 616 -> 1344..1959 (<2000 so 3000+tr < 5000!)
VOL3_SINNOH_CHAMPION_STAGE = 137
VOL3_SINNOH_ZONE_COUNT = 627
VOL3_SINNOH_STORY_WORK = 0x51DA
VOL3_SINNOH_SURF_STAGE = 77
VOL3_SINNOH_STRENGTH_STAGE = 81
VOL3_SINNOH_BADGE_STAGES = (28, 42, 52, 57, 63, VOL3_SINNOH_STRENGTH_STAGE, 90, 122)
VOL3_SINNOH_PORTAL_STAGE = 115
VOL3_SINNOH_WATERFALL_STAGE = 124
VOL3_SINNOH_TRAINER_BASE = 2072    # After Johto (2068), through 2999 inclusive
VOL3_SINNOH_TRAINER_COUNT = 928
VOL3_SINNOH_PLOT_TAG = 0x6D60
VOL3_SINNOH_BERRY_COUNT = 118
VOL3_SINNOH_HIDDEN_FLAG = 0x6C00
VOL3_SINNOH_HIDDEN_COUNT = 284
VOL3_SINNOH_NUZLOCKE_FLAG = 0x6DE0
VOL3_SINNOH_NUZLOCKE_WORK = 0x5120
VOL3_SINNOH_BADGE_DATE_WORK = 0x5124
VOL3_SINNOH_REGIELEKI_WORK = 0x512C
VOL3_SINNOH_REGIDRAGO_WORK = 0x512D
VOL3_SINNOH_DIANCIE_WORK = 0x512E
VOL3_SINNOH_ENAMORUS_WORK = 0x512F
VOL3_SINNOH_BADGE_TEXT_BANK = 505
VOL3_SINNOH_HABITAT_TABLE_FILE = 177
VOL3_SINNOH_NEWS_FILE = 242
VOL3_SINNOH_HIDDEN_TABLE_FILE = 243
# Act I's temporary works below 4020 have no persistent mirror.
VOL3_CRESSELIA_STATE = 0x6000
VOL3_MOLTRES_STATE = 0x6005
VOL3_ZAPDOS_STATE = 0x600A
VOL3_ARTICUNO_STATE = 0x600F
VOL3_LUNAR_QUEST = 0x51E5
VOL3_MESPRIT_STATE = 0x5094
VOL3_MESPRIT_ZONE = 0x5095
VOL3_MESPRIT_SEED = 0x5096
VOL3_MESPRIT_HP = 0x5097
VOL3_MESPRIT_STATUS = 0x5098
VOL3_SINNOH_HIDDEN_WORK = 0x509E
VOL3_SINNOH_GARDEN_CURRENT = 0x50B4
VOL3_SINNOH_GARDEN_PREVIOUS = 0x50B5
VOL3_SINNOH_GARDEN_TODAY = 0x50B6
VOL3_SINNOH_WIN_WORK = 0x51A0
VOL3_BW1_ENCOUNTER_BASE = 224      # BB2 has 219 enc tables; BW1 adds 112 -> 224..335

# Isolated EventFlag / EventWork virtual address ranges backed by V3BW TLV in B2DEXEXT
VOL3_BW1_FLAG_BASE = 0x6000        # 3072 saved BW1 flags: 0x6000..0x6BFF (covers 0x0064..0x0B5F)
VOL3_BW1_FLAG_COUNT = 3072
VOL3_BW1_HABITAT_FLAG = 0x0B60     # BW1 habitat visited flags: one per save slot (70), past BW1's own flags
VOL3_BW1_NUZLOCKE_FLAG = 0x0BB0    # Act I Nuzlocke area flags: one per Act I habitat area (64), after the habitat flags
VOL3_BW1_HABITAT_TABLE_FILE = 62   # a/2/9/6: after BW2's habitats [0..57] and DXNV/DXNP/VFLP/PLST [58..61]
VOL3_BW1_XTRANS_SCRIPT_BASE = 10  # a/2/3/4: BW1 call k (1..6) is Xtransceiver script 10+k, after BW2's 10
VOL3_BW1_XTRANS_TEXT_BASE = 496    # a/0/0/2: BW1 call k talks from bank 495+k (BW1 banks 192..197)
VOL3_BW1_XTRANS_GFX_BASE = 215     # a/1/3/2: BW1 a/1/3/1 (faces + backgrounds) appended after BW2's 215 files
VOL3_BW1_XTRANS_PERSON_BASE = 14   # Xtransceiver person 14+k is BW1 person k (player, Cheren, Bianca, Juniper, Mom, Hilda)
VOL3_BW1_WORK_BASE = 0x6000        # 512 saved BW1 u16 works: 0x6000..0x61FF (covers 0x4020..0x41FF)
VOL3_BW1_WORK_COUNT = 512
VOL3_BW1_XTRANS_CALL_COUNT = 6     # BW1 a/1/3/1 [63..68]
VOL3_BW1_BADGE_TEXT_BANK = 502     # a/0/0/2: BW1's trainer card bank 187, after the Xtransceiver banks
VOL3_BW1_BADGE_CASE_BASE = 112     # a/0/3/9: Act I's badge case (tools/vol3/bw1_badge_case.py), after Black 2's 112
VOL3_SINNOH_BADGE_CASE_BASE = 126  # a/0/3/9: Sinnoh's 6 badge case files (tools/vol3/sinnoh_badge_case.py), after Act I's 14
VOL3_BW1_TOWNMAP_TEXT_BANK = 503   # a/0/0/2: BW1's town map bank 185 (descriptions and landmarks)
VOL3_BW1_TOWNMAP_GRA_BASE = 25     # a/0/8/4: BW1 a/0/8/5 (21 files) after Black 2's 25
VOL3_BW1_TOWNMAP_GRA_COUNT = 21
VOL3_BW1_TOWNMAP_DATA_FILE = 2     # a/0/8/5: BW1 a/0/8/6[0], padded to Black 2's 85 places
VOL3_BW1_TOWNMAP_PLACE_COUNT = 61
VOL3_HABITAT_MAP_BASE = 46
VOL3_JOHTO_PLACES = 3
VOL3_BW1_AREA_FILE_BASE = 1247     # a/1/7/6: Act I's Pokédex area maps, in Black 2's file order, after Black 2's 1247
VOL3_BW1_WORK_BADGE_DATE = 0x41E8  # BW1 works 0x41E8..0x41EF: packed (year << 9 | month << 5 | day) per Act I badge

# Key BW1 raw zone IDs (add VOL3_BW1_ZONE_BASE for relocated Vol. 3 Zone IDs)
BW1_ZONE_STRIATON_CITY = 6
BW1_ZONE_ROUTE_1 = 317
BW1_ZONE_ROUTE_2 = 319
BW1_ZONE_NUVEMA_TOWN = 389
BW1_ZONE_PLAYER_HOUSE_1F = 390
BW1_ZONE_PLAYER_HOUSE_2F = 391     # Opening bedroom with starter gift box
BW1_ZONE_JUNIPER_LAB = 396
BW1_ZONE_ACCUMULA_TOWN = 397

VOL3_BW1_ZONE_COUNT = 427
VOL3_KANTO_ZONE_BASE = VOL3_BW1_ZONE_BASE + VOL3_BW1_ZONE_COUNT
VOL3_KANTO_ZONE_COUNT = 204
VOL3_SINNOH_ZONE_BASE = VOL3_KANTO_ZONE_BASE + VOL3_KANTO_ZONE_COUNT
VOL3_BW1_START_ZONE = VOL3_BW1_ZONE_BASE + BW1_ZONE_PLAYER_HOUSE_2F  # 1671
VOL3_BW1_NUVEMA_EXT_ZONE = VOL3_BW1_ZONE_BASE + BW1_ZONE_NUVEMA_TOWN  # 1669

# BW1 ov021 exact 3D terrain slope & height offset tables (extracted at build time -> romfs:/vol3_bw1_heights.bin)
BW1_OV021_SLOPE_TABLE_ADDR = 0x021DB9A0
BW1_OV021_OFFSET_TABLE_ADDR = 0x021DC158
VOL3_BW1_SLOPE_TABLE_COUNT = 328
VOL3_BW1_OFFSET_TABLE_COUNT = 1314

# BW1 ov010 hidden item table (HiddenItem[177]; extracted at build time -> romfs:/vol3_bw1_hidden_items.bin).
# Hidden item k is BW1 script 8000+k, and that script sets BW1 flag 0x384+k.
BW1_OV010_HIDDEN_ITEM_TABLE_ADDR = 0x02171534
VOL3_BW1_HIDDEN_ITEM_SCRIPT_START = 8000
VOL3_BW1_HIDDEN_ITEM_COUNT = 177
BW1_HIDDEN_ITEM_FLAG_START = 0x0384
