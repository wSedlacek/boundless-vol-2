"""Act III Eastern Unova Prologue, 6 Johto Landmark Story Scenes, and Sequence-Break Gates.

Wires all new Act III pacing & progression scenes on top of `story_scripts.py` and
`story_johto_siege.py` without touching Vol. II (`bb2_vol2`) or Act I/II gameplay:

  Eastern Unova Prologue (Lv. 5 -> Lv. 18):
    - `z=252` Castelia Skyarrow Gate: clears blocker flag `0x0329` during Act III.
    - `S3-02A` (`z=154` Pinwheel Forest Outer): Neo Plasma Stragglers ambush (`tid=1220`, Lv. 12).
    - `S3-02B` (`z=390` Hilbert's House 1F): Hilbert's Mom reveals Olivine ferry clue, heals team,
      sets `UNWRITTEN_FLAG_HILBERT_MOM_SEEN` (`0x3E47`), and offers optional lift to Castelia Gate.
    - `z=397` BW2 Accumula Plaza: subtle Act III townsfolk callback to Hilbert & N two years ago.

  6 New Johto Landmark Story Scenes:
    - `S3-05A` (`z=1079` Cianwood Beach): Colress scanning the seaward surge & Plasma-Rocket trade.
    - `S3-05B` (`z=1024` Olivine City Plaza): N crossing north after Jasmine (Mineral Badge `0x3F67`).
    - `S3-05C` (`z=1034` Violet City): N outside Sprout Tower warning of Silver heading upstairs.
    - `S3-05E` (`z=1038` Azalea Town): Neo Plasma Defector x Rocket Scout handoff (`tid=1222`, Lv. 42).
    - `S3-06B` (`z=1053` Lake of Rage): N & Silver face-to-face clash over Team Rocket & fathers.
    - `S3-06C` (`z=1238` Ice Path 1F): Colress + Neo Plasma Veteran ambush (`tid=1224`, Lv. 55).

  Sequence-Break Gates:
    - `z=1055` Blackthorn City Dragon's Den entrance (`uid=6` Rocket Grunt until Proton beaten,
      then `uid=12` Blackthorn Dragon Elder until all 8 Johto Badges + Ilex Celebi + Radio 6F).
"""
from __future__ import annotations

import struct

from tools.story.cinematic_director import (
    BGM_COLRESS,
    BGM_GHETSIS,
    BGM_N,
    BGM_PLASMA,
    BGM_SILVER,
    BGM_TROUBLE,
    SHOT_CLOSEUP,
    SHOT_STANDARD,
    SHOT_WIDE,
    face_cmd,
    walk_cmd,
)
from tools.unwritten.story_dialogue import SCENES_DIR, load_all_scene_strings, load_story_json
from tools.unwritten.story_johto_siege import (
    BLACKTHORN_DEN_ELDER_UID,
    OBJ_ROCKET_GRUNT,
    OBJ_SILVER,
    OP_FADE_SET,
    SiegeScriptBuilder,
    UNWRITTEN_FLAG_BLACKTHORN_PROTON_DONE,
    UNWRITTEN_FLAG_ILEX_CELEBI_SEEN,
    UNWRITTEN_FLAG_KURT_LORE_HEARD,
    UNWRITTEN_FLAG_SILVER_SPROUT_DONE,
    append_script_entry,
    append_trigger_to_entity_table,
    make_trigger_record,
    wrap_script_entry,
)
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_EQ,
    CMP_GE,
    CMP_LT,
    CMP_NE,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
    MOV_EXMARK,
    MOV_WAIT_8F,
    OBJ_COLRESS,
    OBJ_N,
    STAGE_ACT3_HILBERT_FOUND,
    STAGE_ACT3_JOHTO,
    STAGE_ACT3_RETURN1_CLEARED,
    STAGE_TRUE_ENDING,
    UNWRITTEN_FLAG_AZALEA_HANDOFF_DONE,
    UNWRITTEN_FLAG_CIANWOOD_COLRESS_SEEN,
    UNWRITTEN_FLAG_HIDE_AZALEA_HANDOFF,
    UNWRITTEN_FLAG_HIDE_CIANWOOD_COLRESS,
    UNWRITTEN_FLAG_HIDE_DEN_ELDER,
    UNWRITTEN_FLAG_HIDE_ICE_PATH_SCENE,
    UNWRITTEN_FLAG_HIDE_LAKE_OF_RAGE_SCENE,
    UNWRITTEN_FLAG_HIDE_OLIVINE_PLAZA_N,
    UNWRITTEN_FLAG_HIDE_PINWHEEL_PLASMA,
    UNWRITTEN_FLAG_HIDE_VIOLET_N,
    UNWRITTEN_FLAG_HILBERT_MOM_SEEN,
    UNWRITTEN_FLAG_ICE_PATH_AMBUSH_DONE,
    UNWRITTEN_FLAG_LAKE_OF_RAGE_SEEN,
    UNWRITTEN_FLAG_ACT3_OPENING_DONE,
    UNWRITTEN_FLAG_N_SEEN_BT,
    UNWRITTEN_FLAG_N_SEEN_OLIVINE,
    UNWRITTEN_FLAG_N_SEEN_RADIO,
    UNWRITTEN_FLAG_OLIVINE_PLAZA_N_SEEN,
    UNWRITTEN_FLAG_PINWHEEL_PLASMA_DONE,
    UNWRITTEN_FLAG_VIOLET_N_SEEN,
    UNWRITTEN_WORK_CAMPAIGN_STAGE,
    _append_texts,
    _validate_gen5_line_budget,
    append_npc_to_entity_table,
    make_npc_record,
)

# ---------------------------------------------------------------------------
# Constants: Zones, Archives, Objects, Trainers, Flags, Opcodes
# ---------------------------------------------------------------------------

ZONE_SKYARROW_GATE_W = 252
SKYARROW_GATE_SCR = 504
SKYARROW_GATE_INIT = 505
SKYARROW_GATE_ENT = 398
FLAG_SKYARROW_GATE_OPEN = 0x0329

ZONE_UNION_CAVE_1F = 1113
UNION_CAVE_1F_SCR = 1509
UNION_CAVE_1F_TXT = 786
UNION_CAVE_1F_ENT = 726

ZONE_PINWHEEL_OUTER = 154
PINWHEEL_OUTER_SCR = 308
PINWHEEL_OUTER_TXT = 212
PINWHEEL_OUTER_ENT = 203
PINWHEEL_INIT_ENTRY = 5

ZONE_HILBERT_HOUSE_1F = 390
HILBERT_HOUSE_SCR = 780
HILBERT_HOUSE_TXT = 619
HILBERT_HOUSE_ENT = 567
HILBERT_HOUSE_INIT_ENTRY = 5

ZONE_BW2_ACCUMULA = 397
BW2_ACCUMULA_SCR = 794
BW2_ACCUMULA_TXT = 626

ZONE_CIANWOOD_CITY = 1079
CIANWOOD_SCR = 1441
CIANWOOD_TXT = 752
CIANWOOD_ENT = 692
CIANWOOD_INIT_ENTRY = 25

ZONE_OLIVINE_CITY = 1024
OLIVINE_SCR = 1331
OLIVINE_TXT = 697
OLIVINE_ENT = 637
OLIVINE_INIT_ENTRY = 21

ZONE_VIOLET_CITY = 1034
VIOLET_SCR = 1351
VIOLET_TXT = 707
VIOLET_ENT = 647
VIOLET_INIT_ENTRY = 16

ZONE_AZALEA_TOWN = 1038
AZALEA_SCR = 1359
AZALEA_TXT = 711
AZALEA_ENT = 651
AZALEA_INIT_ENTRY = 15

ZONE_LAKE_OF_RAGE = 1053
LAKE_OF_RAGE_SCR = 1389
LAKE_OF_RAGE_TXT = 726
LAKE_OF_RAGE_ENT = 666
LAKE_OF_RAGE_INIT_ENTRY = 9

ZONE_ICE_PATH_1F = 1238
ICE_PATH_SCR = 1759
ICE_PATH_TXT = 911
ICE_PATH_ENT = 851
ICE_PATH_INIT_ENTRY = 1

ZONE_BLACKTHORN_CITY = 1055
BLACKTHORN_SCR = 1393
BLACKTHORN_TXT = 728
BLACKTHORN_ENT = 668
BLACKTHORN_INIT_ENTRY = 9
FLAG_BLACKTHORN_DEN_ROCKET = 0x3FB6

# Verified Johto Badge Flags (Zephyr..Rising)
JOHTO_BADGE_FLAGS = (
    0x3F62,  # Zephyr (Falkner)
    0x3F63,  # Hive (Bugsy)
    0x3F64,  # Plain (Whitney)
    0x3F65,  # Fog (Morty)
    0x3F66,  # Storm (Chuck)
    0x3F67,  # Mineral (Jasmine)
    0x3F68,  # Glacier (Pryce)
    0x3F69,  # Rising (Clair)
)
FLAG_BADGE_ZEPHYR = 0x3F62
FLAG_BADGE_HIVE = 0x3F63
FLAG_BADGE_PLAIN = 0x3F64
FLAG_BADGE_FOG = 0x3F65
FLAG_BADGE_STORM = 0x3F66
FLAG_BADGE_MINERAL = 0x3F67
FLAG_BADGE_GLACIER = 0x3F68
FLAG_BADGE_RISING = 0x3F69

# Sequence-break area gate zones & scripts
ZONE_ROUTE_39 = 1046
ROUTE_39_SCR = 1375
ROUTE_39_TXT = 719
ROUTE_39_INIT_ENTRY = 10
FLAG_ROUTE39_MILTANK_CLEAR = 0x3F61

ZONE_VIOLET_WEST_GATE = 1101
VIOLET_WEST_GATE_SCR = 1485
VIOLET_WEST_GATE_TXT = 774
VIOLET_WEST_GATE_ENT = 714
ZONE_RUINS_EAST_GATE = 1058  # Ruins of Alph -> Route 32, the other way into Violet from Route 36
RUINS_EAST_GATE_SCR = 1399
RUINS_EAST_GATE_TXT = 731
RUINS_EAST_GATE_ENT = 671

ZONE_ROUTE_35_GATE = 1047
ROUTE_35_GATE_SCR = 1377
ROUTE_35_GATE_TXT = 720
ROUTE_35_GATE_ENT = 660

ZONE_ROUTE_32 = 1036
ROUTE_32_SCR = 1355
ROUTE_32_TXT = 709
ROUTE_32_ENT = 649

ZONE_ILEX_GATE_S = 1121
ILEX_GATE_S_SCR = 1525
ILEX_GATE_S_TXT = 794
ILEX_GATE_S_ENT = 734

ZONE_ROUTE_42_GATE = 1057
ROUTE_42_GATE_SCR = 1397
ROUTE_42_GATE_TXT = 730
ROUTE_42_GATE_ENT = 670

ZONE_MAHOGANY_TOWN = 1051
MAHOGANY_SCR = 1385
MAHOGANY_TXT = 724
MAHOGANY_ENT = 664

ZONE_NEW_BARK_TOWN = 1028
NEW_BARK_SCR = 1339
NEW_BARK_TXT = 701
NEW_BARK_ENT = 641

# Verified BW2 Overworld Models
OBJ_NEO_PLASMA_M = 293
OBJ_NEO_PLASMA_F = 294
OBJ_BLACKTHORN_ELDER = 8669

# Story Trainers in retired slots below 1280: higher IDs load Battle Institute headers
TRAINER_PINWHEEL_PLASMA = 1220
TRAINER_AZALEA_DEFECTOR = 1222
TRAINER_ICE_PATH_VETERAN = 1224

# Actor UIDs (strictly after existing + story_johto_siege NPCs)
PINWHEEL_PLASMA_M_UID = 15
PINWHEEL_PLASMA_F_UID = 16
CIANWOOD_COLRESS_UID = 9
OLIVINE_PLAZA_N_UID = 12
VIOLET_N_UID = 9
AZALEA_DEFECTOR_UID = 17
AZALEA_ROCKET_UID = 18
LAKE_OF_RAGE_N_UID = 12
LAKE_OF_RAGE_SILVER_UID = 13
ICE_PATH_COLRESS_UID = 4
ICE_PATH_VETERAN_UID = 5

# Verified BW2 Heal + Fanfare Opcodes (from z=390 Hilbert Mom scr=1)
OP_POKE_HEAL_ALL = 0x0104
OP_ME_PLAY = 0x00A9
OP_ME_WAIT = 0x00AA
ME_HEAL_JINGLE = 0x0514
OP_FADE_WAIT = 0x00B4


def _emit_heal_sequence(sb: SiegeScriptBuilder) -> None:
    """Recall follower into its ball, fade out, heal party (`0x0104`), play recovery jingle, and fade back in."""
    sb.emit(struct.pack("<HH", 0x0009, 0x5004))            # VMStackPush(0x5004)
    sb.emit(struct.pack("<HHH", 0x0019, 0x5004, 0))        # WorkCmpConst(0x5004, 0)
    sb.emit(struct.pack("<HBi", 0x001F, 5, 10))            # VMJumpIf(CMP_NE, +10)
    sb.emit(struct.pack("<HHH", 0x0028, 0x5004, 1))        # WorkSetConst(0x5004, 1)
    sb.emit(struct.pack("<HH", 0x0003, 8))                 # VMSleep(8)
    sb.emit(struct.pack("<HHHHH", OP_FADE_SET, 3, 0, 16, 2))
    sb.emit(struct.pack("<H", OP_FADE_WAIT))
    sb.emit(struct.pack("<H", OP_POKE_HEAL_ALL))
    sb.emit(struct.pack("<HH", OP_ME_PLAY, ME_HEAL_JINGLE))
    sb.emit(struct.pack("<H", OP_ME_WAIT))
    sb.emit(struct.pack("<HHHHH", OP_FADE_SET, 3, 16, 0, 2))
    sb.emit(struct.pack("<H", OP_FADE_WAIT))
    sb.emit(struct.pack("<HH", 0x000A, 0x5004))            # VMStackPop(0x5004)


# ---------------------------------------------------------------------------
# In-Universe Dialogue & Static Scales loaded from data/unwritten/story/scenes/*.json & world_building.json
# ---------------------------------------------------------------------------

ACT3_EXPANSION_SCENES_DIR = SCENES_DIR
_WORLD_DOC = load_story_json("world_building.json")
_EXP_STRINGS: dict[str, str] = load_all_scene_strings()
CHASM_DEFEAT_GHETSIS_1_TEXT: str = _EXP_STRINGS['CHASM_DEFEAT_GHETSIS_1_TEXT']
CHASM_DEFEAT_N_REACT_TEXT: str = _EXP_STRINGS['CHASM_DEFEAT_N_REACT_TEXT']
CHASM_DEFEAT_TRIAD_TEXT: str = _EXP_STRINGS['CHASM_DEFEAT_TRIAD_TEXT']
CHASM_DEFEAT_GHETSIS_2_TEXT: str = _EXP_STRINGS['CHASM_DEFEAT_GHETSIS_2_TEXT']
CHASM_DEFEAT_N_AFTER_TEXT: str = _EXP_STRINGS['CHASM_DEFEAT_N_AFTER_TEXT']
PINWHEEL_PLASMA_INTRO_TEXT: str = _EXP_STRINGS['PINWHEEL_PLASMA_INTRO_TEXT']
PINWHEEL_PLASMA_POST_TEXT: str = _EXP_STRINGS['PINWHEEL_PLASMA_POST_TEXT']
HILBERT_MOM_ACT3_INTRO_TEXT: str = _EXP_STRINGS['HILBERT_MOM_ACT3_INTRO_TEXT']
HILBERT_MOM_ACT3_LIFT_TEXT: str = _EXP_STRINGS['HILBERT_MOM_ACT3_LIFT_TEXT']
HILBERT_MOM_ACT3_LIFT_YES_TEXT: str = _EXP_STRINGS['HILBERT_MOM_ACT3_LIFT_YES_TEXT']
HILBERT_MOM_ACT3_LIFT_NO_TEXT: str = _EXP_STRINGS['HILBERT_MOM_ACT3_LIFT_NO_TEXT']
HILBERT_MOM_ACT3_REPEAT_TEXT: str = _EXP_STRINGS['HILBERT_MOM_ACT3_REPEAT_TEXT']
HILBERT_MOM_ACT3_REPEAT_LIFT_TEXT: str = _EXP_STRINGS['HILBERT_MOM_ACT3_REPEAT_LIFT_TEXT']
ACCUMULA_ACT3_CALLBACK_TEXT: str = _EXP_STRINGS['ACCUMULA_ACT3_CALLBACK_TEXT']
CIANWOOD_COLRESS_TEXT: str = _EXP_STRINGS['CIANWOOD_COLRESS_TEXT']
OLIVINE_PLAZA_N_TEXT: str = _EXP_STRINGS['OLIVINE_PLAZA_N_TEXT']
VIOLET_N_TEXT: str = _EXP_STRINGS['VIOLET_N_TEXT']
AZALEA_SCOUT_LINE1_TEXT: str = _EXP_STRINGS['AZALEA_SCOUT_LINE1_TEXT']
AZALEA_DEFECTOR_LINE1_TEXT: str = _EXP_STRINGS['AZALEA_DEFECTOR_LINE1_TEXT']
AZALEA_SCOUT_LINE2_TEXT: str = _EXP_STRINGS['AZALEA_SCOUT_LINE2_TEXT']
AZALEA_DEFECTOR_BATTLE_TEXT: str = _EXP_STRINGS['AZALEA_DEFECTOR_BATTLE_TEXT']
AZALEA_DEFECTOR_POST_TEXT: str = _EXP_STRINGS['AZALEA_DEFECTOR_POST_TEXT']
LAKE_OF_RAGE_SILVER1_TEXT: str = _EXP_STRINGS['LAKE_OF_RAGE_SILVER1_TEXT']
LAKE_OF_RAGE_N1_TEXT: str = _EXP_STRINGS['LAKE_OF_RAGE_N1_TEXT']
LAKE_OF_RAGE_SILVER2_TEXT: str = _EXP_STRINGS['LAKE_OF_RAGE_SILVER2_TEXT']
LAKE_OF_RAGE_N2_TEXT: str = _EXP_STRINGS['LAKE_OF_RAGE_N2_TEXT']
LAKE_OF_RAGE_SILVER3_TEXT: str = _EXP_STRINGS['LAKE_OF_RAGE_SILVER3_TEXT']
LAKE_OF_RAGE_N_AFTER_TEXT: str = _EXP_STRINGS['LAKE_OF_RAGE_N_AFTER_TEXT']
ICE_PATH_COLRESS1_TEXT: str = _EXP_STRINGS['ICE_PATH_COLRESS1_TEXT']
ICE_PATH_VETERAN1_TEXT: str = _EXP_STRINGS['ICE_PATH_VETERAN1_TEXT']
ICE_PATH_COLRESS2_TEXT: str = _EXP_STRINGS['ICE_PATH_COLRESS2_TEXT']
ICE_PATH_POST_TEXT: str = _EXP_STRINGS['ICE_PATH_POST_TEXT']
ICE_PATH_COLRESS_OUTRO_TEXT: str = _EXP_STRINGS['ICE_PATH_COLRESS_OUTRO_TEXT']
DEN_ELDER_NEED_CLAIR_TEXT: str = _EXP_STRINGS['DEN_ELDER_NEED_CLAIR_TEXT']
DEN_ELDER_NEED_RADIO_TEXT: str = _EXP_STRINGS['DEN_ELDER_NEED_RADIO_TEXT']
DEN_ELDER_NEED_ILEX_TEXT: str = _EXP_STRINGS['DEN_ELDER_NEED_ILEX_TEXT']
DEN_ELDER_OPEN_TEXT: str = _EXP_STRINGS['DEN_ELDER_OPEN_TEXT']
GATE_ROUTE39_BLOCK_TEXT: str = _EXP_STRINGS['GATE_ROUTE39_BLOCK_TEXT']
GATE_VIOLET_WEST_BLOCK_TEXT: str = _EXP_STRINGS['GATE_VIOLET_WEST_BLOCK_TEXT']
GATE_ROUTE35_BACKDOOR_TEXT: str = _EXP_STRINGS['GATE_ROUTE35_BACKDOOR_TEXT']
GATE_ROUTE32_BLOCK_TEXT: str = _EXP_STRINGS['GATE_ROUTE32_BLOCK_TEXT']
GATE_ILEX_SOUTH_BLOCK_TEXT: str = _EXP_STRINGS['GATE_ILEX_SOUTH_BLOCK_TEXT']
GATE_ROUTE42_BLOCK_TEXT: str = _EXP_STRINGS['GATE_ROUTE42_BLOCK_TEXT']
GATE_MAHOGANY_EAST_BLOCK_TEXT: str = _EXP_STRINGS['GATE_MAHOGANY_EAST_BLOCK_TEXT']
GATE_NEW_BARK_EAST_BLOCK_TEXT: str = _EXP_STRINGS['GATE_NEW_BARK_EAST_BLOCK_TEXT']

ALL_EXPANSION_DIALOGUE: tuple[tuple[str, str], ...] = tuple(
    (k, _EXP_STRINGS[k])
    for k in (
        "CHASM_DEFEAT_GHETSIS_1_TEXT", "CHASM_DEFEAT_N_REACT_TEXT", "CHASM_DEFEAT_TRIAD_TEXT",
        "CHASM_DEFEAT_GHETSIS_2_TEXT", "CHASM_DEFEAT_N_AFTER_TEXT", "PINWHEEL_PLASMA_INTRO_TEXT",
        "PINWHEEL_PLASMA_POST_TEXT", "HILBERT_MOM_ACT3_INTRO_TEXT", "HILBERT_MOM_ACT3_LIFT_TEXT",
        "HILBERT_MOM_ACT3_LIFT_YES_TEXT", "HILBERT_MOM_ACT3_LIFT_NO_TEXT",
        "HILBERT_MOM_ACT3_REPEAT_TEXT", "HILBERT_MOM_ACT3_REPEAT_LIFT_TEXT",
        "ACCUMULA_ACT3_CALLBACK_TEXT", "CIANWOOD_COLRESS_TEXT", "OLIVINE_PLAZA_N_TEXT",
        "VIOLET_N_TEXT", "AZALEA_SCOUT_LINE1_TEXT", "AZALEA_DEFECTOR_LINE1_TEXT",
        "AZALEA_SCOUT_LINE2_TEXT", "AZALEA_DEFECTOR_BATTLE_TEXT", "AZALEA_DEFECTOR_POST_TEXT",
        "LAKE_OF_RAGE_SILVER1_TEXT", "LAKE_OF_RAGE_N1_TEXT", "LAKE_OF_RAGE_SILVER2_TEXT",
        "LAKE_OF_RAGE_N2_TEXT", "LAKE_OF_RAGE_SILVER3_TEXT", "LAKE_OF_RAGE_N_AFTER_TEXT",
        "ICE_PATH_COLRESS1_TEXT", "ICE_PATH_VETERAN1_TEXT", "ICE_PATH_COLRESS2_TEXT",
        "ICE_PATH_POST_TEXT", "ICE_PATH_COLRESS_OUTRO_TEXT", "DEN_ELDER_NEED_CLAIR_TEXT",
        "DEN_ELDER_NEED_RADIO_TEXT", "DEN_ELDER_NEED_ILEX_TEXT", "DEN_ELDER_OPEN_TEXT",
        "GATE_ROUTE39_BLOCK_TEXT", "GATE_VIOLET_WEST_BLOCK_TEXT", "GATE_ROUTE35_BACKDOOR_TEXT",
        "GATE_ROUTE32_BLOCK_TEXT", "GATE_ILEX_SOUTH_BLOCK_TEXT", "GATE_ROUTE42_BLOCK_TEXT",
        "GATE_MAHOGANY_EAST_BLOCK_TEXT", "GATE_NEW_BARK_EAST_BLOCK_TEXT",
    )
)
JOHTO_STATIC_SCALES: tuple[tuple[int, int, int, int, int], ...] = tuple(
    (int(e["script_id"]), int(e["offset"]), int(e["species_id"]), int(e["old_level"]), int(e["new_level"]))
    for e in _WORLD_DOC["johto_static_scales"]
)


# ---------------------------------------------------------------------------
# Patch Builders
# ---------------------------------------------------------------------------


def _append_type2_init_trailer(existing: bytes, init_entry: int, label: str) -> bytes:
    """Append a Type 2 `(2, init_entry)` entry to a BW2 zone-init trailer without clobbering existing entries."""
    if not existing or existing in (b"\x00\x00", b"\x00\x00\x00\x00"):
        return struct.pack("<HHHH", 2, init_entry, 0, 0)
    entries: list[tuple[int, int]] = []
    pos = 0
    found_term = False
    while pos + 2 <= len(existing):
        kind = struct.unpack_from("<H", existing, pos)[0]
        if kind == 0:
            found_term = True
            break
        if kind not in (2, 3, 4) or pos + 4 > len(existing):
            raise ValueError(f"{label}: unsupported or malformed existing init trailer {existing.hex()}")
        scr = struct.unpack_from("<H", existing, pos + 2)[0]
        entries.append((kind, scr))
        pos += 4
    if not found_term:
        raise ValueError(f"{label}: unterminated existing init trailer {existing.hex()}")
    entries.append((2, init_entry))
    out = bytearray()
    for kind, scr in entries:
        out.extend(struct.pack("<HH", kind, scr))
    out.extend(struct.pack("<HH", 0, 0))
    return bytes(out)


def patch_skyarrow_gate_unlock(
    vol2_scripts: list[bytes],
    vol2_entities: list[bytes] | None = None,
) -> dict:
    """Ensure Castelia Skyarrow Gate (`z=252`) clears blocker `0x0329` during Act III."""
    def _init_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "done")
        sb.flag_set(FLAG_SKYARROW_GATE_OPEN)
        sb.label("done")
        sb.halt()

    vol2_scripts[SKYARROW_GATE_SCR], init_entry, init_off = append_script_entry(
        vol2_scripts[SKYARROW_GATE_SCR],
        _init_body,
    )
    # Type 2 zone-load init table: preserve any existing entries and append (2, init_entry).
    # Write both a/0/5/6[505] AND the embedded entity init trailer in a/1/2/6[398]
    # (the engine reads GetZoneInitScriptPointer from the entity trailer).
    vol2_scripts[SKYARROW_GATE_INIT] = _append_type2_init_trailer(
        vol2_scripts[SKYARROW_GATE_INIT], init_entry, "Skyarrow Gate init a/0/5/6[505]"
    )
    if vol2_entities is not None and SKYARROW_GATE_ENT < len(vol2_entities):
        eb = vol2_entities[SKYARROW_GATE_ENT]
        body_sz = struct.unpack_from("<I", eb, 0)[0]
        existing_trailer = eb[4 + body_sz :]
        new_trailer = _append_type2_init_trailer(
            existing_trailer, init_entry, "Skyarrow Gate entity trailer a/1/2/6[398]"
        )
        vol2_entities[SKYARROW_GATE_ENT] = eb[: 4 + body_sz] + new_trailer
    return {"zone": ZONE_SKYARROW_GATE_W, "init_entry": init_entry, "offset": f"0x{init_off:04X}"}


def patch_pinwheel_plasma_ambush(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """S3-02A: Pinwheel Forest Outer (`z=154`) Neo Plasma Stragglers ambush (`tid=1220`, Lv. 12)."""
    vol2_texts[PINWHEEL_OUTER_TXT], (m_intro, m_post) = _append_texts(
        vol2_texts[PINWHEEL_OUTER_TXT],
        (PINWHEEL_PLASMA_INTRO_TEXT, PINWHEEL_PLASMA_POST_TEXT),
    )

    def _init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(UNWRITTEN_FLAG_HIDE_PINWHEEL_PLASMA)
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_ACT3_OPENING_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_PINWHEEL_PLASMA_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_PINWHEEL_PLASMA)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[PINWHEEL_OUTER_SCR], init_off = wrap_script_entry(
        vol2_scripts[PINWHEEL_OUTER_SCR],
        PINWHEEL_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_ACT3_OPENING_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_PINWHEEL_PLASMA_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.bgm(BGM_PLASMA)
        sb.stage_player(591, 609, DIR_DOWN, speed=8, axis=0)
        sb.camera_take_control()
        sb.camera_pan(591.5, 610.2, y_fx=0, frames=18, distance=SHOT_CLOSEUP)
        sb.actor_move(PINWHEEL_PLASMA_M_UID, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1), walk_cmd(DIR_UP, 1), face_cmd(DIR_UP)))
        sb.actor_move(PINWHEEL_PLASMA_F_UID, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1), face_cmd(DIR_UP)))
        sb.actor_move_wait()
        sb.actor_msg(m_intro, PINWHEEL_PLASMA_M_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.run_trainer_battle(TRAINER_PINWHEEL_PLASMA, "lose")
        sb.camera_pan(591.5, 610.2, y_fx=0, frames=12, distance=SHOT_STANDARD)
        sb.actor_move(PINWHEEL_PLASMA_M_UID, ((MOV_EXMARK, 1), face_cmd(DIR_UP)))
        sb.actor_move_wait()
        sb.actor_msg(m_post, PINWHEEL_PLASMA_M_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Both stragglers bolt south down the secluded Pinwheel road toward Nacrene out of widescreen frame
        sb.actor_move(PINWHEEL_PLASMA_M_UID, (walk_cmd(DIR_DOWN, 5), walk_cmd(DIR_RIGHT, 5), walk_cmd(DIR_DOWN, 7)))
        sb.actor_move(PINWHEEL_PLASMA_F_UID, (walk_cmd(DIR_DOWN, 4), walk_cmd(DIR_RIGHT, 6), walk_cmd(DIR_DOWN, 6)))
        sb.actor_move_wait()
        sb.actor_delete(PINWHEEL_PLASMA_M_UID)
        sb.actor_delete(PINWHEEL_PLASMA_F_UID)
        sb.flag_set(UNWRITTEN_FLAG_PINWHEEL_PLASMA_DONE)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_PINWHEEL_PLASMA)
        sb.camera_release(16)
        sb.bgm_end()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("lose")
        sb.camera_release(8)
        sb.finish_all()
        sb.actors_unpause()
        sb.call_trainer_lose()
        sb.label("exit")
        sb.halt()

    vol2_scripts[PINWHEEL_OUTER_SCR], scene_entry, scene_off = append_script_entry(
        vol2_scripts[PINWHEEL_OUTER_SCR],
        _scene_body,
    )

    ent = vol2_entities[PINWHEEL_OUTER_ENT]
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=PINWHEEL_PLASMA_M_UID,
            obj_id=OBJ_NEO_PLASMA_M,
            flag=UNWRITTEN_FLAG_HIDE_PINWHEEL_PLASMA,
            scr_id=0,
            direction=DIR_UP,
            x=591,
            z=611,
            y_fx=0,
        ),
    )
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=PINWHEEL_PLASMA_F_UID,
            obj_id=OBJ_NEO_PLASMA_F,
            flag=UNWRITTEN_FLAG_HIDE_PINWHEEL_PLASMA,
            scr_id=0,
            direction=DIR_UP,
            x=592,
            z=611,
            y_fx=0,
        ),
    )
    ent = append_trigger_to_entity_table(
        ent,
        make_trigger_record(
            scr_id=scene_entry,
            expected_val=STAGE_ACT3_JOHTO,
            work_id=UNWRITTEN_WORK_CAMPAIGN_STAGE,
            x=590,
            z=609,
            width=4,
            height=1,
        ),
    )
    vol2_entities[PINWHEEL_OUTER_ENT] = ent
    return {
        "zone": ZONE_PINWHEEL_OUTER,
        "scene_entry": scene_entry,
        "scene_offset": f"0x{scene_off:04X}",
        "init_offset": f"0x{init_off:04X}",
        "trainer_id": TRAINER_PINWHEEL_PLASMA,
    }


def _leave_for_castelia(sb: SiegeScriptBuilder) -> None:
    """Out of the front door to the truck, then Castelia's Skyarrow Gatehouse, four steps from the pier."""
    sb.follower_recall()
    sb.stage_player(5, 9, DIR_DOWN)
    sb.actor_move(ACTOR_UID_PLAYER, (walk_cmd(DIR_DOWN, 1),))
    sb.actor_move_wait()
    sb.map_change_warp(ZONE_SKYARROW_GATE_W, 5, 4, DIR_LEFT)


def patch_hilbert_mom_prologue(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """S3-02B: Hilbert's House 1F (`z=390`) mandatory Act III prologue climax + optional Castelia lift."""
    vol2_texts[HILBERT_HOUSE_TXT], (
        m_intro,
        m_lift,
        m_yes,
        m_no,
        m_repeat,
        m_repeat_lift,
    ) = _append_texts(
        vol2_texts[HILBERT_HOUSE_TXT],
        (
            HILBERT_MOM_ACT3_INTRO_TEXT,
            HILBERT_MOM_ACT3_LIFT_TEXT,
            HILBERT_MOM_ACT3_LIFT_YES_TEXT,
            HILBERT_MOM_ACT3_LIFT_NO_TEXT,
            HILBERT_MOM_ACT3_REPEAT_TEXT,
            HILBERT_MOM_ACT3_REPEAT_LIFT_TEXT,
        ),
    )

    def _mom_scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_HILBERT_MOM_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.work_set_const(0x407D, 1)
        sb.stage_player(5, 8, DIR_UP, speed=8, axis=0)
        sb.camera_take_control()
        sb.camera_pan(5.5, 6.8, y_fx=0, frames=18, distance=SHOT_CLOSEUP)
        sb.actor_move(0, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1), walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 2), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.actor_msg(m_intro, 0)
        sb.last_key_wait()
        sb.actor_msg_close()
        _emit_heal_sequence(sb)
        sb.flag_set(UNWRITTEN_FLAG_HILBERT_MOM_SEEN)
        sb.actor_msg(m_lift, 0)
        sb.yes_no(0x8010)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "take_lift")
        sb.actor_msg(m_no, 0)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(0, (walk_cmd(DIR_UP, 2), walk_cmd(DIR_RIGHT, 1), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.camera_release(16)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("take_lift")
        sb.actor_msg(m_yes, 0)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.camera_release(0)
        _leave_for_castelia(sb)
        sb.finish_all()
        sb.actors_unpause()
        sb.label("exit")
        sb.halt()

    vol2_scripts[HILBERT_HOUSE_SCR], trg_entry, trg_off = append_script_entry(
        vol2_scripts[HILBERT_HOUSE_SCR],
        _mom_scene_body,
    )

    def _mom_talk_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "vanilla")
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.flag_get(UNWRITTEN_FLAG_HILBERT_MOM_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "repeat_visit")
        sb.parent_actor_msg(m_intro)
        sb.last_key_wait()
        sb.actor_msg_close()
        _emit_heal_sequence(sb)
        sb.flag_set(UNWRITTEN_FLAG_HILBERT_MOM_SEEN)
        sb.parent_actor_msg(m_lift)
        sb.jump("ask_lift")
        sb.label("repeat_visit")
        sb.parent_actor_msg(m_repeat)
        sb.last_key_wait()
        sb.actor_msg_close()
        _emit_heal_sequence(sb)
        sb.parent_actor_msg(m_repeat_lift)
        sb.label("ask_lift")
        sb.yes_no(0x8010)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "talk_lift")
        sb.parent_actor_msg(m_no)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("talk_lift")
        sb.parent_actor_msg(m_yes)
        sb.last_key_wait()
        sb.actor_msg_close()
        _leave_for_castelia(sb)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("vanilla")
        sb.jump_abs(old_off)

    vol2_scripts[HILBERT_HOUSE_SCR], talk_off = wrap_script_entry(
        vol2_scripts[HILBERT_HOUSE_SCR],
        1,
        _mom_talk_wrap,
    )

    def _mom_entry_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "vanilla_entry")
        sb.flag_get(UNWRITTEN_FLAG_HILBERT_MOM_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "vanilla_entry")
        sb.jump_abs(trg_off)
        sb.label("vanilla_entry")
        sb.jump_abs(old_off)

    vol2_scripts[HILBERT_HOUSE_SCR], entry_off = wrap_script_entry(
        vol2_scripts[HILBERT_HOUSE_SCR],
        4,
        _mom_entry_wrap,
    )

    vol2_entities[HILBERT_HOUSE_ENT] = append_trigger_to_entity_table(
        vol2_entities[HILBERT_HOUSE_ENT],
        make_trigger_record(
            scr_id=trg_entry,
            expected_val=STAGE_ACT3_JOHTO,
            work_id=UNWRITTEN_WORK_CAMPAIGN_STAGE,
            x=5,
            z=9,
            width=3,
            height=1,
        ),
    )
    return {
        "zone": ZONE_HILBERT_HOUSE_1F,
        "trigger_entry": trg_entry,
        "trigger_offset": f"0x{trg_off:04X}",
        "talk_offset": f"0x{talk_off:04X}",
        "entry_offset": f"0x{entry_off:04X}",
    }


def patch_accumula_act3_callback(vol2_scripts: list[bytes], vol2_texts: list[bytes]) -> dict:
    """Subtle Act III Accumula Plaza (`z=397`, `uid=1`, `scr=3`) memory callback."""
    vol2_texts[BW2_ACCUMULA_TXT], (m_cb,) = _append_texts(
        vol2_texts[BW2_ACCUMULA_TXT],
        (ACCUMULA_ACT3_CALLBACK_TEXT,),
    )

    def _wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "vanilla")
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.parent_actor_msg(m_cb)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("vanilla")
        sb.jump_abs(old_off)

    vol2_scripts[BW2_ACCUMULA_SCR], off = wrap_script_entry(vol2_scripts[BW2_ACCUMULA_SCR], 3, _wrap)
    return {"zone": ZONE_BW2_ACCUMULA, "offset": f"0x{off:04X}", "msg_id": m_cb}


def patch_cianwood_colress_scene(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """S3-05A: Cianwood Beach (`z=1079`) Colress sea-surge telemetry & Plasma-Rocket warning."""
    vol2_texts[CIANWOOD_TXT], (m_col,) = _append_texts(vol2_texts[CIANWOOD_TXT], (CIANWOOD_COLRESS_TEXT,))

    def _init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(UNWRITTEN_FLAG_HIDE_CIANWOOD_COLRESS)
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_CIANWOOD_COLRESS_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_CIANWOOD_COLRESS)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[CIANWOOD_SCR], init_off = wrap_script_entry(
        vol2_scripts[CIANWOOD_SCR],
        CIANWOOD_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_CIANWOOD_COLRESS_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.bgm(BGM_COLRESS)
        sb.stage_player(58, 244, DIR_LEFT, speed=8, axis=1)
        sb.camera_take_control()
        sb.camera_pan(57.0, 244.0, y_fx=0, frames=18, distance=SHOT_CLOSEUP)
        sb.actor_move(CIANWOOD_COLRESS_UID, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1), walk_cmd(DIR_RIGHT, 1), face_cmd(DIR_RIGHT)))
        sb.actor_move_wait()
        sb.actor_msg(m_col, CIANWOOD_COLRESS_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Step back to open x=56 beach lane and walk straight north out of widescreen frame
        sb.actor_move(CIANWOOD_COLRESS_UID, (walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_UP, 10)))
        sb.actor_move_wait()
        sb.actor_delete(CIANWOOD_COLRESS_UID)
        sb.flag_set(UNWRITTEN_FLAG_CIANWOOD_COLRESS_SEEN)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_CIANWOOD_COLRESS)
        sb.camera_release(16)
        sb.bgm_end()
        sb.finish_all()
        sb.actors_unpause()
        sb.label("exit")
        sb.halt()

    vol2_scripts[CIANWOOD_SCR], scene_entry, scene_off = append_script_entry(
        vol2_scripts[CIANWOOD_SCR],
        _scene_body,
    )
    ent = vol2_entities[CIANWOOD_ENT]
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=CIANWOOD_COLRESS_UID,
            obj_id=OBJ_COLRESS,
            flag=UNWRITTEN_FLAG_HIDE_CIANWOOD_COLRESS,
            scr_id=0,
            direction=DIR_RIGHT,
            x=56,
            z=244,
            y_fx=0,
        ),
    )
    ent = append_trigger_to_entity_table(
        ent,
        make_trigger_record(
            scr_id=scene_entry,
            expected_val=STAGE_ACT3_JOHTO,
            work_id=UNWRITTEN_WORK_CAMPAIGN_STAGE,
            x=59,
            z=242,
            width=1,
            height=5,
        ),
    )
    vol2_entities[CIANWOOD_ENT] = ent
    return {"zone": ZONE_CIANWOOD_CITY, "scene_entry": scene_entry, "scene_offset": f"0x{scene_off:04X}", "init_offset": f"0x{init_off:04X}"}


def patch_olivine_plaza_n_scene(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """S3-05B: Olivine City Plaza (`z=1024`) N check-in after Jasmine (Mineral Badge `0x3F67`)."""
    vol2_texts[OLIVINE_TXT], (m_n,) = _append_texts(vol2_texts[OLIVINE_TXT], (OLIVINE_PLAZA_N_TEXT,))

    def _init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(UNWRITTEN_FLAG_HIDE_OLIVINE_PLAZA_N)
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_N_SEEN_OLIVINE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(FLAG_BADGE_MINERAL, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_OLIVINE_PLAZA_N_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_OLIVINE_PLAZA_N)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[OLIVINE_SCR], init_off = wrap_script_entry(
        vol2_scripts[OLIVINE_SCR],
        OLIVINE_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(FLAG_BADGE_MINERAL, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_N_SEEN_OLIVINE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_OLIVINE_PLAZA_N_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.stage_player(151, 141, DIR_UP, speed=8, axis=0)
        sb.camera_take_control()
        sb.camera_pan(151.0, 140.0, y_fx=0, frames=18, distance=SHOT_CLOSEUP)
        sb.actor_move(OLIVINE_PLAZA_N_UID, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1), walk_cmd(DIR_DOWN, 1), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.actor_msg(m_n, OLIVINE_PLAZA_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(OLIVINE_PLAZA_N_UID, (walk_cmd(DIR_UP, 9),))
        sb.actor_move_wait()
        sb.actor_delete(OLIVINE_PLAZA_N_UID)
        sb.flag_set(UNWRITTEN_FLAG_OLIVINE_PLAZA_N_SEEN)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_OLIVINE_PLAZA_N)
        sb.camera_release(16)
        sb.finish_all()
        sb.actors_unpause()
        sb.label("exit")
        sb.halt()

    vol2_scripts[OLIVINE_SCR], scene_entry, scene_off = append_script_entry(
        vol2_scripts[OLIVINE_SCR],
        _scene_body,
    )
    ent = vol2_entities[OLIVINE_ENT]
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=OLIVINE_PLAZA_N_UID,
            obj_id=OBJ_N,
            flag=UNWRITTEN_FLAG_HIDE_OLIVINE_PLAZA_N,
            scr_id=0,
            direction=DIR_DOWN,
            x=151,
            z=139,
            y_fx=8192,
        ),
    )
    ent = append_trigger_to_entity_table(
        ent,
        make_trigger_record(
            scr_id=scene_entry,
            expected_val=STAGE_ACT3_JOHTO,
            work_id=UNWRITTEN_WORK_CAMPAIGN_STAGE,
            x=149,
            z=141,
            width=5,
            height=1,
            y_px=2,
        ),
    )
    vol2_entities[OLIVINE_ENT] = ent
    return {"zone": ZONE_OLIVINE_CITY, "scene_entry": scene_entry, "scene_offset": f"0x{scene_off:04X}", "init_offset": f"0x{init_off:04X}"}


def patch_violet_n_scene(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """S3-05C: Violet City (`z=1034`) N warning outside Sprout Tower."""
    vol2_texts[VIOLET_TXT], (m_n,) = _append_texts(vol2_texts[VIOLET_TXT], (VIOLET_N_TEXT,))

    def _init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(UNWRITTEN_FLAG_HIDE_VIOLET_N)
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_N_SEEN_BT, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(FLAG_BADGE_FOG, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_VIOLET_N_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_VIOLET_N)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[VIOLET_SCR], init_off = wrap_script_entry(
        vol2_scripts[VIOLET_SCR],
        VIOLET_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_N_SEEN_BT, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(FLAG_BADGE_FOG, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_VIOLET_N_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.stage_player(56, 67, DIR_RIGHT, speed=8, axis=1)
        sb.camera_take_control()
        sb.camera_pan(57.0, 67.0, y_fx=131072, frames=18, distance=SHOT_CLOSEUP)
        sb.actor_move(VIOLET_N_UID, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1), walk_cmd(DIR_LEFT, 1), face_cmd(DIR_LEFT)))
        sb.actor_move_wait()
        sb.actor_msg(m_n, VIOLET_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(VIOLET_N_UID, (walk_cmd(DIR_RIGHT, 12),))
        sb.actor_move_wait()
        sb.actor_delete(VIOLET_N_UID)
        sb.flag_set(UNWRITTEN_FLAG_VIOLET_N_SEEN)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_VIOLET_N)
        sb.camera_release(16)
        sb.finish_all()
        sb.actors_unpause()
        sb.label("exit")
        sb.halt()

    vol2_scripts[VIOLET_SCR], scene_entry, scene_off = append_script_entry(
        vol2_scripts[VIOLET_SCR],
        _scene_body,
    )
    ent = vol2_entities[VIOLET_ENT]
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=VIOLET_N_UID,
            obj_id=OBJ_N,
            flag=UNWRITTEN_FLAG_HIDE_VIOLET_N,
            scr_id=0,
            direction=DIR_LEFT,
            x=59,
            z=67,
            y_fx=131072,
        ),
    )
    ent = append_trigger_to_entity_table(
        ent,
        make_trigger_record(
            scr_id=scene_entry,
            expected_val=STAGE_ACT3_JOHTO,
            work_id=UNWRITTEN_WORK_CAMPAIGN_STAGE,
            x=56,
            z=66,
            width=1,
            height=4,
            y_px=32,
        ),
    )
    vol2_entities[VIOLET_ENT] = ent
    return {"zone": ZONE_VIOLET_CITY, "scene_entry": scene_entry, "scene_offset": f"0x{scene_off:04X}", "init_offset": f"0x{init_off:04X}"}


def patch_azalea_plasma_rocket_handoff(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """S3-05E: Azalea Town (`z=1038`) Neo Plasma Defector x Rocket Scout handoff (`tid=1222`, Lv. 42)."""
    vol2_texts[AZALEA_TXT], (m_s1, m_d1, m_s2, m_battle, m_post) = _append_texts(
        vol2_texts[AZALEA_TXT],
        (
            AZALEA_SCOUT_LINE1_TEXT,
            AZALEA_DEFECTOR_LINE1_TEXT,
            AZALEA_SCOUT_LINE2_TEXT,
            AZALEA_DEFECTOR_BATTLE_TEXT,
            AZALEA_DEFECTOR_POST_TEXT,
        ),
    )

    def _init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(UNWRITTEN_FLAG_HIDE_AZALEA_HANDOFF)
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_SILVER_SPROUT_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(FLAG_BADGE_ZEPHYR, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_AZALEA_HANDOFF_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_AZALEA_HANDOFF)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[AZALEA_SCR], init_off = wrap_script_entry(
        vol2_scripts[AZALEA_SCR],
        AZALEA_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_SILVER_SPROUT_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(FLAG_BADGE_ZEPHYR, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_AZALEA_HANDOFF_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.bgm(BGM_TROUBLE)
        sb.stage_player(75, 47, DIR_LEFT, speed=8, axis=1)
        sb.camera_take_control()
        sb.camera_pan(72.5, 47.0, y_fx=0, frames=20, distance=SHOT_WIDE)
        sb.actor_msg(m_s1, AZALEA_ROCKET_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_msg(m_d1, AZALEA_DEFECTOR_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_msg(m_s2, AZALEA_ROCKET_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(AZALEA_ROCKET_UID, ((MOV_EXMARK, 1), face_cmd(DIR_RIGHT), (MOV_WAIT_8F, 1), walk_cmd(DIR_DOWN, 1), walk_cmd(DIR_LEFT, 12)))
        sb.actor_move(AZALEA_DEFECTOR_UID, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1), walk_cmd(DIR_RIGHT, 3), face_cmd(DIR_RIGHT)))
        sb.actor_move_wait()
        sb.actor_delete(AZALEA_ROCKET_UID)
        sb.bgm(BGM_PLASMA, 16)
        sb.camera_pan(74.5, 47.0, y_fx=0, frames=14, distance=SHOT_CLOSEUP)
        sb.actor_msg(m_battle, AZALEA_DEFECTOR_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.run_trainer_battle(TRAINER_AZALEA_DEFECTOR, "lose")
        sb.camera_pan(74.5, 47.0, y_fx=0, frames=12, distance=SHOT_STANDARD)
        sb.actor_msg(m_post, AZALEA_DEFECTOR_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(AZALEA_DEFECTOR_UID, (walk_cmd(DIR_DOWN, 1), walk_cmd(DIR_RIGHT, 10)))
        sb.actor_move_wait()
        sb.actor_delete(AZALEA_DEFECTOR_UID)
        sb.flag_set(UNWRITTEN_FLAG_AZALEA_HANDOFF_DONE)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_AZALEA_HANDOFF)
        sb.camera_release(16)
        sb.bgm_end()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("lose")
        sb.camera_release(8)
        sb.finish_all()
        sb.actors_unpause()
        sb.call_trainer_lose()
        sb.label("exit")
        sb.halt()

    vol2_scripts[AZALEA_SCR], scene_entry, scene_off = append_script_entry(
        vol2_scripts[AZALEA_SCR],
        _scene_body,
    )
    ent = vol2_entities[AZALEA_ENT]
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=AZALEA_DEFECTOR_UID,
            obj_id=OBJ_NEO_PLASMA_F,
            flag=UNWRITTEN_FLAG_HIDE_AZALEA_HANDOFF,
            scr_id=0,
            direction=DIR_RIGHT,
            x=71,
            z=47,
            y_fx=0,
        ),
    )
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=AZALEA_ROCKET_UID,
            obj_id=OBJ_ROCKET_GRUNT,
            flag=UNWRITTEN_FLAG_HIDE_AZALEA_HANDOFF,
            scr_id=0,
            direction=DIR_LEFT,
            x=73,
            z=47,
            y_fx=0,
        ),
    )
    ent = append_trigger_to_entity_table(
        ent,
        make_trigger_record(
            scr_id=scene_entry,
            expected_val=STAGE_ACT3_JOHTO,
            work_id=UNWRITTEN_WORK_CAMPAIGN_STAGE,
            x=75,
            z=46,
            width=1,
            height=3,
        ),
    )
    vol2_entities[AZALEA_ENT] = ent
    return {
        "zone": ZONE_AZALEA_TOWN,
        "scene_entry": scene_entry,
        "scene_offset": f"0x{scene_off:04X}",
        "init_offset": f"0x{init_off:04X}",
        "trainer_id": TRAINER_AZALEA_DEFECTOR,
    }


def patch_lake_of_rage_n_silver_scene(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """S3-06B: Lake of Rage (`z=1053`) N & Silver face-to-face clash."""
    vol2_texts[LAKE_OF_RAGE_TXT], (m_s1, m_n1, m_s2, m_n2, m_s3, m_after) = _append_texts(
        vol2_texts[LAKE_OF_RAGE_TXT],
        (
            LAKE_OF_RAGE_SILVER1_TEXT,
            LAKE_OF_RAGE_N1_TEXT,
            LAKE_OF_RAGE_SILVER2_TEXT,
            LAKE_OF_RAGE_N2_TEXT,
            LAKE_OF_RAGE_SILVER3_TEXT,
            LAKE_OF_RAGE_N_AFTER_TEXT,
        ),
    )

    def _init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(UNWRITTEN_FLAG_HIDE_LAKE_OF_RAGE_SCENE)
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_N_SEEN_RADIO, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_LAKE_OF_RAGE_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_LAKE_OF_RAGE_SCENE)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[LAKE_OF_RAGE_SCR], init_off = wrap_script_entry(
        vol2_scripts[LAKE_OF_RAGE_SCR],
        LAKE_OF_RAGE_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_N_SEEN_RADIO, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_LAKE_OF_RAGE_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.bgm(BGM_SILVER)
        sb.stage_player(84, 84, DIR_UP, speed=8, axis=0)
        sb.camera_take_control()
        sb.camera_pan(84.0, 82.8, y_fx=196608, frames=20, distance=SHOT_CLOSEUP)
        sb.actor_move(LAKE_OF_RAGE_SILVER_UID, (face_cmd(DIR_LEFT, step_in_place=True), (MOV_EXMARK, 1)))
        sb.actor_move_wait()
        sb.actor_msg(m_s1, LAKE_OF_RAGE_SILVER_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_msg(m_n1, LAKE_OF_RAGE_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(LAKE_OF_RAGE_SILVER_UID, (face_cmd(DIR_LEFT, step_in_place=True),))
        sb.actor_move_wait()
        sb.actor_msg(m_s2, LAKE_OF_RAGE_SILVER_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_msg(m_n2, LAKE_OF_RAGE_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(LAKE_OF_RAGE_SILVER_UID, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.actor_msg(m_s3, LAKE_OF_RAGE_SILVER_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Silver storms cleanly south around player (84,84) and sign (86,89)
        sb.actor_move(
            LAKE_OF_RAGE_SILVER_UID,
            (face_cmd(DIR_DOWN), (MOV_WAIT_8F, 1), walk_cmd(DIR_RIGHT, 1), walk_cmd(DIR_DOWN, 6), walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 4)),
        )
        sb.actor_move_wait()
        sb.actor_delete(LAKE_OF_RAGE_SILVER_UID)
        sb.bgm(BGM_N, 30)
        sb.actor_move(LAKE_OF_RAGE_N_UID, (face_cmd(DIR_DOWN), walk_cmd(DIR_RIGHT, 1), walk_cmd(DIR_DOWN, 1), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.actor_msg(m_after, LAKE_OF_RAGE_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(LAKE_OF_RAGE_N_UID, (walk_cmd(DIR_LEFT, 2), walk_cmd(DIR_DOWN, 10)))
        sb.actor_move_wait()
        sb.actor_delete(LAKE_OF_RAGE_N_UID)
        sb.flag_set(UNWRITTEN_FLAG_LAKE_OF_RAGE_SEEN)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_LAKE_OF_RAGE_SCENE)
        sb.camera_release(16)
        sb.bgm_end()
        sb.finish_all()
        sb.actors_unpause()
        sb.label("exit")
        sb.halt()

    vol2_scripts[LAKE_OF_RAGE_SCR], scene_entry, scene_off = append_script_entry(
        vol2_scripts[LAKE_OF_RAGE_SCR],
        _scene_body,
    )
    ent = vol2_entities[LAKE_OF_RAGE_ENT]
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=LAKE_OF_RAGE_N_UID,
            obj_id=OBJ_N,
            flag=UNWRITTEN_FLAG_HIDE_LAKE_OF_RAGE_SCENE,
            scr_id=0,
            direction=DIR_RIGHT,
            x=83,
            z=82,
            y_fx=196608,
        ),
    )
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=LAKE_OF_RAGE_SILVER_UID,
            obj_id=OBJ_SILVER,
            flag=UNWRITTEN_FLAG_HIDE_LAKE_OF_RAGE_SCENE,
            scr_id=0,
            direction=DIR_LEFT,
            x=85,
            z=82,
            y_fx=196608,
        ),
    )
    ent = append_trigger_to_entity_table(
        ent,
        make_trigger_record(
            scr_id=scene_entry,
            expected_val=STAGE_ACT3_JOHTO,
            work_id=UNWRITTEN_WORK_CAMPAIGN_STAGE,
            x=82,
            z=85,
            width=5,
            height=1,
            y_px=48,
        ),
    )
    vol2_entities[LAKE_OF_RAGE_ENT] = ent
    return {"zone": ZONE_LAKE_OF_RAGE, "scene_entry": scene_entry, "scene_offset": f"0x{scene_off:04X}", "init_offset": f"0x{init_off:04X}"}


def patch_ice_path_colress_ambush(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """S3-06C: Ice Path 1F (`z=1238`) Colress + Neo Plasma Veteran ambush (`tid=1224`, Lv. 55)."""
    vol2_texts[ICE_PATH_TXT], (m_c1, m_v1, m_c2, m_post, m_outro) = _append_texts(
        vol2_texts[ICE_PATH_TXT],
        (
            ICE_PATH_COLRESS1_TEXT,
            ICE_PATH_VETERAN1_TEXT,
            ICE_PATH_COLRESS2_TEXT,
            ICE_PATH_POST_TEXT,
            ICE_PATH_COLRESS_OUTRO_TEXT,
        ),
    )

    def _init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(UNWRITTEN_FLAG_HIDE_ICE_PATH_SCENE)
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_LAKE_OF_RAGE_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(FLAG_BADGE_GLACIER, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(UNWRITTEN_FLAG_ICE_PATH_AMBUSH_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_ICE_PATH_SCENE)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[ICE_PATH_SCR], init_off = wrap_script_entry(
        vol2_scripts[ICE_PATH_SCR],
        ICE_PATH_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_LAKE_OF_RAGE_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(FLAG_BADGE_GLACIER, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(UNWRITTEN_FLAG_ICE_PATH_AMBUSH_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.stage_player(11, 56, DIR_UP, speed=8, axis=0)
        sb.camera_take_control()
        sb.camera_pan(11.5, 55.2, y_fx=0, frames=18, distance=SHOT_CLOSEUP)
        sb.actor_move(ICE_PATH_COLRESS_UID, (face_cmd(DIR_DOWN),))
        sb.actor_move(ICE_PATH_VETERAN_UID, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.actor_msg(m_c1, ICE_PATH_COLRESS_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Veteran steps up to (11,54) facing RIGHT directly at Colress (12,54) while yelling at him.
        sb.bgm(BGM_PLASMA)
        sb.choreograph({
            ICE_PATH_VETERAN_UID: (walk_cmd(DIR_UP, 1), face_cmd(DIR_RIGHT, step_in_place=True)),
            ICE_PATH_COLRESS_UID: (face_cmd(DIR_LEFT),),
        })
        sb.actor_msg(m_v1, ICE_PATH_VETERAN_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(ICE_PATH_COLRESS_UID, (face_cmd(DIR_DOWN),))
        sb.actor_move_wait()
        sb.actor_msg(m_c2, ICE_PATH_COLRESS_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Veteran steps back down to (11,55) facing Rosa (11,56) for battle.
        sb.actor_move(ICE_PATH_VETERAN_UID, (walk_cmd(DIR_DOWN, 1), face_cmd(DIR_DOWN, step_in_place=True)))
        sb.actor_move_wait()
        sb.run_trainer_battle(TRAINER_ICE_PATH_VETERAN, "lose")
        sb.camera_pan(11.5, 55.2, y_fx=0, frames=12, distance=SHOT_STANDARD)
        sb.actor_msg(m_post, ICE_PATH_VETERAN_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Veteran retreats deeper into the open Ice Path cavern (z=54 east, x=18 north) out of frame
        sb.actor_move(
            ICE_PATH_VETERAN_UID,
            (walk_cmd(DIR_RIGHT, 6), walk_cmd(DIR_UP, 1), walk_cmd(DIR_RIGHT, 1), walk_cmd(DIR_UP, 8)),
        )
        sb.actor_move_wait()
        sb.actor_delete(ICE_PATH_VETERAN_UID)
        sb.bgm_end()
        sb.actor_move(ICE_PATH_COLRESS_UID, (walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 1), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.actor_msg(m_outro, ICE_PATH_COLRESS_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Colress continues east along the Ice Path tunnel (z=54 -> x=18 north) out of widescreen frame
        sb.actor_move(
            ICE_PATH_COLRESS_UID,
            (walk_cmd(DIR_UP, 1), walk_cmd(DIR_RIGHT, 7), walk_cmd(DIR_UP, 8)),
        )
        sb.actor_move_wait()
        sb.actor_delete(ICE_PATH_COLRESS_UID)
        sb.flag_set(UNWRITTEN_FLAG_ICE_PATH_AMBUSH_DONE)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_ICE_PATH_SCENE)
        sb.camera_release(16)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("lose")
        sb.camera_release(8)
        sb.finish_all()
        sb.actors_unpause()
        sb.call_trainer_lose()
        sb.label("exit")
        sb.halt()

    vol2_scripts[ICE_PATH_SCR], scene_entry, scene_off = append_script_entry(
        vol2_scripts[ICE_PATH_SCR],
        _scene_body,
    )
    ent = vol2_entities[ICE_PATH_ENT]
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=ICE_PATH_COLRESS_UID,
            obj_id=OBJ_COLRESS,
            flag=UNWRITTEN_FLAG_HIDE_ICE_PATH_SCENE,
            scr_id=0,
            direction=DIR_DOWN,
            x=12,
            z=54,
            y_fx=0,
        ),
    )
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=ICE_PATH_VETERAN_UID,
            obj_id=OBJ_NEO_PLASMA_M,
            flag=UNWRITTEN_FLAG_HIDE_ICE_PATH_SCENE,
            scr_id=0,
            direction=DIR_DOWN,
            x=11,
            z=55,
            y_fx=0,
        ),
    )
    ent = append_trigger_to_entity_table(
        ent,
        make_trigger_record(
            scr_id=scene_entry,
            expected_val=STAGE_ACT3_JOHTO,
            work_id=UNWRITTEN_WORK_CAMPAIGN_STAGE,
            x=10,
            z=57,
            width=3,
            height=1,
        ),
    )
    vol2_entities[ICE_PATH_ENT] = ent
    return {
        "zone": ZONE_ICE_PATH_1F,
        "scene_entry": scene_entry,
        "scene_offset": f"0x{scene_off:04X}",
        "init_offset": f"0x{init_off:04X}",
        "trainer_id": TRAINER_ICE_PATH_VETERAN,
    }


def patch_blackthorn_dragons_den_gate(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Step 5: Sequence-break lock on Blackthorn Dragon's Den entrance (`z=1055`, `(96, 37)`).

    - While Proton has not been defeated (`0x3E33 == 0`), existing Rocket Grunt `uid=6`
      (`flag=0x3FB6`) blocks `(96, 37)`.
    - After Proton is defeated (`0x3E33 == 1`), `uid=6` disappears (`0x3FB6 = 1`) and
      Blackthorn Dragon Elder `uid=12` (`flag=UNWRITTEN_FLAG_HIDE_DEN_ELDER`) guards `(96, 37)`
      until ALL 8 Johto Badges (`0x3F62..0x3F69`) + Radio Tower 6F (`0x3E2E`) +
      Ilex Forest Celebi (`0x3E32`) are completed!
    """
    vol2_texts[BLACKTHORN_TXT], (m_clair, m_radio, m_ilex, m_open) = _append_texts(
        vol2_texts[BLACKTHORN_TXT],
        (DEN_ELDER_NEED_CLAIR_TEXT, DEN_ELDER_NEED_RADIO_TEXT, DEN_ELDER_NEED_ILEX_TEXT, DEN_ELDER_OPEN_TEXT),
    )

    def _elder_talk(sb: SiegeScriptBuilder) -> None:
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        for bf in JOHTO_BADGE_FLAGS:
            sb.flag_get(bf, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "need_badges")
        sb.flag_get(UNWRITTEN_FLAG_N_SEEN_RADIO, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "need_radio")
        sb.flag_get(UNWRITTEN_FLAG_ILEX_CELEBI_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "need_ilex")
        sb.parent_actor_msg(m_open)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(BLACKTHORN_DEN_ELDER_UID, (walk_cmd(DIR_UP, 1),))
        sb.actor_move_wait()
        sb.flag_set(UNWRITTEN_FLAG_HIDE_DEN_ELDER)
        sb.actor_delete(BLACKTHORN_DEN_ELDER_UID)
        sb.jump("done")
        sb.label("need_badges")
        sb.parent_actor_msg(m_clair)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.jump("done")
        sb.label("need_radio")
        sb.parent_actor_msg(m_radio)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.jump("done")
        sb.label("need_ilex")
        sb.parent_actor_msg(m_ilex)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.label("done")
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    vol2_scripts[BLACKTHORN_SCR], elder_entry, elder_off = append_script_entry(
        vol2_scripts[BLACKTHORN_SCR],
        _elder_talk,
    )

    def _init_gate_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(UNWRITTEN_FLAG_HIDE_DEN_ELDER)
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        # Before Proton is beaten, keep Rocket Grunt uid=6 (`0x3FB6 = 0`) blocking the cave
        sb.flag_get(UNWRITTEN_FLAG_BLACKTHORN_PROTON_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "keep_rocket_block")
        # Proton beaten: clear Rocket Grunt, check if all 8 Badges + Radio + Ilex are complete
        sb.flag_set(FLAG_BLACKTHORN_DEN_ROCKET)
        for bf in JOHTO_BADGE_FLAGS:
            sb.flag_get(bf, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "show_elder")
        sb.flag_get(UNWRITTEN_FLAG_N_SEEN_RADIO, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "show_elder")
        sb.flag_get(UNWRITTEN_FLAG_ILEX_CELEBI_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "show_elder")
        sb.jump("orig")
        sb.label("keep_rocket_block")
        sb.flag_reset(FLAG_BLACKTHORN_DEN_ROCKET)
        sb.jump("orig")
        sb.label("show_elder")
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_DEN_ELDER)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[BLACKTHORN_SCR], init_off = wrap_script_entry(
        vol2_scripts[BLACKTHORN_SCR],
        BLACKTHORN_INIT_ENTRY,
        _init_gate_wrap,
    )

    vol2_entities[BLACKTHORN_ENT] = append_npc_to_entity_table(
        vol2_entities[BLACKTHORN_ENT],
        make_npc_record(
            uid=BLACKTHORN_DEN_ELDER_UID,
            obj_id=OBJ_BLACKTHORN_ELDER,
            flag=UNWRITTEN_FLAG_HIDE_DEN_ELDER,
            scr_id=elder_entry,
            direction=DIR_DOWN,
            x=96,
            z=37,
            y_fx=0,
        ),
    )
    return {
        "zone": ZONE_BLACKTHORN_CITY,
        "elder_entry": elder_entry,
        "elder_offset": f"0x{elder_off:04X}",
        "init_offset": f"0x{init_off:04X}",
    }




def _install_pushback_gate(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
    *,
    zone_id: int,
    scr_id: int,
    txt_id: int,
    ent_id: int,
    msg_text: str,
    required_flags: tuple[int, ...],
    trg_x: int,
    trg_z: int,
    trg_w: int,
    trg_h: int,
    push_dir: int,
    speaker_uid: int | None = None,
    y_px: int = 0,
    trigger_stages: tuple[int, ...] = (STAGE_ACT3_JOHTO,),
    min_open_stage: int | None = None,
) -> dict:
    """Install a clean Act III sequence-break turnback trigger (dormant once unlocked)."""
    vol2_texts[txt_id], (msg_id,) = _append_texts(vol2_texts[txt_id], (msg_text,))

    def _gate_body(sb: SiegeScriptBuilder) -> None:
        if min_open_stage is not None:
            sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
            sb.jump_if(CMP_LT, "allow")
            sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, min_open_stage)
            sb.jump_if(CMP_GE, "allow")
        else:
            sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
            sb.jump_if(CMP_NE, "allow")
        if required_flags:
            for req_f in required_flags:
                sb.flag_get(req_f, 0x8010)
                sb.work_cmp_const(0x8010, 1)
                sb.jump_if(CMP_NE, "blocked")
            sb.jump("allow")
        sb.label("blocked")
        sb.actors_pause()
        sb.se_play()
        if speaker_uid is not None:
            sb.actor_msg(msg_id, speaker_uid)
        else:
            sb.system_msg(msg_id)
        sb.last_key_wait()
        if speaker_uid is not None:
            sb.actor_msg_close()
        else:
            sb.system_msg_close()
        sb.actor_move(255, (walk_cmd(push_dir, 1),))
        sb.actor_move_wait()
        sb.finish_all()
        sb.actors_unpause()
        sb.label("allow")
        sb.halt()

    vol2_scripts[scr_id], gate_entry, gate_off = append_script_entry(vol2_scripts[scr_id], _gate_body)
    for stg in trigger_stages:
        vol2_entities[ent_id] = append_trigger_to_entity_table(
            vol2_entities[ent_id],
            make_trigger_record(
                scr_id=gate_entry,
                expected_val=stg,
                work_id=UNWRITTEN_WORK_CAMPAIGN_STAGE,
                x=trg_x,
                z=trg_z,
                width=trg_w,
                height=trg_h,
                y_px=y_px,
            ),
        )
    return {
        "zone": zone_id,
        "entry": gate_entry,
        "offset": f"0x{gate_off:04X}",
        "required_flags": [hex(f) for f in required_flags],
        "trigger_stages": list(trigger_stages),
        "min_open_stage": min_open_stage,
    }


def patch_johto_area_gates(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Seal Johto walking sequence-break chokepoints for Mainland-first Act III order."""
    # 1. Route 39 -> Route 38 (`z=1046`): clear Miltank/Farmer blocker (`0x3F61 = 1`) immediately in Act III
    #    (stage >= STAGE_ACT3_JOHTO) so the player walks north Olivine -> Route 39 -> Route 38 -> Ecruteak (#1 Morty)
    #    with 0 HMs.
    vol2_texts[ROUTE_39_TXT], (m_r39,) = _append_texts(vol2_texts[ROUTE_39_TXT], (GATE_ROUTE39_BLOCK_TEXT,))

    def _r39_init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "orig")
        sb.flag_set(FLAG_ROUTE39_MILTANK_CLEAR)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[ROUTE_39_SCR], r39_init_off = wrap_script_entry(
        vol2_scripts[ROUTE_39_SCR],
        ROUTE_39_INIT_ENTRY,
        _r39_init_wrap,
    )

    def _r39_talk_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "vanilla")
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.parent_actor_msg(m_r39)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("vanilla")
        sb.jump_abs(old_off)

    vol2_scripts[ROUTE_39_SCR], r39_talk_off = wrap_script_entry(
        vol2_scripts[ROUTE_39_SCR],
        5,
        _r39_talk_wrap,
    )

    return {
        "route39_olivine_to_ecruteak": {
            "zone": ZONE_ROUTE_39,
            "init_offset": f"0x{r39_init_off:04X}",
            "talk_offset": f"0x{r39_talk_off:04X}",
        },
        "violet_west_gate_ecruteak_to_violet": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_VIOLET_WEST_GATE, scr_id=VIOLET_WEST_GATE_SCR, txt_id=VIOLET_WEST_GATE_TXT, ent_id=VIOLET_WEST_GATE_ENT,
            msg_text=GATE_VIOLET_WEST_BLOCK_TEXT,
            required_flags=(UNWRITTEN_FLAG_N_SEEN_BT, FLAG_BADGE_FOG, FLAG_BADGE_STORM, FLAG_BADGE_MINERAL),
            trg_x=14, trg_z=4, trg_w=1, trg_h=3, push_dir=DIR_LEFT, speaker_uid=0,
        ),
        "ruins_of_alph_east_gate_to_violet": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_RUINS_EAST_GATE, scr_id=RUINS_EAST_GATE_SCR, txt_id=RUINS_EAST_GATE_TXT, ent_id=RUINS_EAST_GATE_ENT,
            msg_text=GATE_VIOLET_WEST_BLOCK_TEXT,
            required_flags=(UNWRITTEN_FLAG_N_SEEN_BT, FLAG_BADGE_FOG, FLAG_BADGE_STORM, FLAG_BADGE_MINERAL),
            trg_x=14, trg_z=4, trg_w=1, trg_h=3, push_dir=DIR_LEFT, speaker_uid=0,
        ),
        "route35_gate_backdoor_to_goldenrod": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_ROUTE_35_GATE, scr_id=ROUTE_35_GATE_SCR, txt_id=ROUTE_35_GATE_TXT, ent_id=ROUTE_35_GATE_ENT,
            msg_text=GATE_ROUTE35_BACKDOOR_TEXT,
            required_flags=(UNWRITTEN_FLAG_ILEX_CELEBI_SEEN, FLAG_BADGE_HIVE),
            trg_x=4, trg_z=13, trg_w=3, trg_h=1, push_dir=DIR_UP, speaker_uid=0,
        ),
        "route32_violet_to_azalea": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_ROUTE_32, scr_id=ROUTE_32_SCR, txt_id=ROUTE_32_TXT, ent_id=ROUTE_32_ENT,
            msg_text=GATE_ROUTE32_BLOCK_TEXT,
            required_flags=(UNWRITTEN_FLAG_SILVER_SPROUT_DONE, FLAG_BADGE_ZEPHYR),
            trg_x=59, trg_z=114, trg_w=2, trg_h=1, push_dir=DIR_UP, speaker_uid=9, y_px=32,
        ),
        "union_cave_1f_to_route33": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_UNION_CAVE_1F, scr_id=UNION_CAVE_1F_SCR, txt_id=UNION_CAVE_1F_TXT, ent_id=UNION_CAVE_1F_ENT,
            msg_text=GATE_ROUTE32_BLOCK_TEXT,
            required_flags=(UNWRITTEN_FLAG_SILVER_SPROUT_DONE, FLAG_BADGE_ZEPHYR),
            trg_x=26, trg_z=93, trg_w=3, trg_h=1, push_dir=DIR_UP, speaker_uid=None,
        ),
        "ilex_south_gate_azalea_to_ilex": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_ILEX_GATE_S, scr_id=ILEX_GATE_S_SCR, txt_id=ILEX_GATE_S_TXT, ent_id=ILEX_GATE_S_ENT,
            msg_text=GATE_ILEX_SOUTH_BLOCK_TEXT,
            required_flags=(UNWRITTEN_FLAG_AZALEA_HANDOFF_DONE, UNWRITTEN_FLAG_KURT_LORE_HEARD, FLAG_BADGE_HIVE),
            trg_x=2, trg_z=4, trg_w=1, trg_h=3, push_dir=DIR_RIGHT, speaker_uid=0,
        ),
        "route42_gate_ecruteak_to_mahogany": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_ROUTE_42_GATE, scr_id=ROUTE_42_GATE_SCR, txt_id=ROUTE_42_GATE_TXT, ent_id=ROUTE_42_GATE_ENT,
            msg_text=GATE_ROUTE42_BLOCK_TEXT,
            required_flags=(
                UNWRITTEN_FLAG_N_SEEN_RADIO,
                FLAG_BADGE_FOG,
                FLAG_BADGE_STORM,
                FLAG_BADGE_MINERAL,
                FLAG_BADGE_ZEPHYR,
                FLAG_BADGE_HIVE,
                FLAG_BADGE_PLAIN,
            ),
            trg_x=14, trg_z=4, trg_w=1, trg_h=3, push_dir=DIR_LEFT, speaker_uid=0,
        ),
        "mahogany_east_to_route44_icepath": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_MAHOGANY_TOWN, scr_id=MAHOGANY_SCR, txt_id=MAHOGANY_TXT, ent_id=MAHOGANY_ENT,
            msg_text=GATE_MAHOGANY_EAST_BLOCK_TEXT,
            required_flags=(UNWRITTEN_FLAG_LAKE_OF_RAGE_SEEN, FLAG_BADGE_GLACIER),
            trg_x=156, trg_z=48, trg_w=1, trg_h=2, push_dir=DIR_LEFT, speaker_uid=None, y_px=48,
        ),
        "new_bark_east_to_route27_postgame": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_NEW_BARK_TOWN, scr_id=NEW_BARK_SCR, txt_id=NEW_BARK_TXT, ent_id=NEW_BARK_ENT,
            msg_text=GATE_NEW_BARK_EAST_BLOCK_TEXT,
            required_flags=(),
            trg_x=220, trg_z=239, trg_w=1, trg_h=4, push_dir=DIR_LEFT, speaker_uid=None, y_px=0,
            trigger_stages=(STAGE_ACT3_JOHTO, STAGE_ACT3_HILBERT_FOUND, STAGE_ACT3_RETURN1_CLEARED),
            min_open_stage=STAGE_TRUE_ENDING,
        ),
    }


# Unwritten cameo curation: Base BB2 cameos permanently removed in Unwritten because
# they either now own their canon Kanto/Sinnoh regions, duplicate an Act I cameo,
# or come from outside Unwritten's Unova/Johto/Kanto/Sinnoh world.
# Tuple: (label, ent_idx, uid, obj_id, scr_id, halt_entry)
UNWRITTEN_SUPPRESSED_CAMEO_NPCS: tuple[tuple[str, int, int, int, int, int], ...] = (
    ("Diantha (Mall Nine)",     519, 18, 8601,  700, 18),
    ("Lt. Surge (Virbank)",     175,  1, 8777,  910,  7),
    ("Misty (Undella)",         589, 10, 8600,  824, 17),
    ("Dawn (Pokestar)",         192, 38, 8362, 1132, 39),
    ("Crasher Wake (Route 18)", 556,  2,  281,  774,  1),
    ("Prof. Oak (Aspertia)",    163, 14, 8377,  854, 35),
    ("Valerie (Act II)",         68, 14, 8323,  128, 16),
    ("Iono (Nimbasa)",           68, 16, 8781,  128, 18),
    ("Wattson (Nimbasa)",        89,  8,  270,  170,  9),
    ("Clemont (Act II)",        501, 10, 8331,  664, 15),
    ("Korrina (Mistralton)",    120, 20, 8329,  214, 23),
    ("May (Nimbasa)",            66, 20, 8360,  124, 33),
    ("Nessa (Humilau)",         183, 17, 8602,  930, 21),
    ("Leon (Opelucid)",         133, 20, 8603,  240, 36),
    ("AZ (Ecruteak)",           657, 26, 8586, 1371, 39),
    ("Trevor (Aspertia)",       164,  6, 8320,  872, 12),
    ("Tierno (Aspertia)",       164,  7, 8321,  872, 12),
    ("Shauna (Aspertia)",       164,  8, 8322,  872, 12),
)

# Cosplay Pikachu Costumes consolidated into Pokéstar Studios' Cosplay Pikachu gift
# (scr=1136) after removing Dawn, May, Clemont (Act II), and Korrina.
COSPLAY_PIKACHU_COSTUMES: tuple[int, ...] = (881, 882, 883, 884, 885)


def _append_priced_mart_items(blob: bytes, additions: tuple[tuple[int, int], ...]) -> bytes:
    """Append (item_id, price) entries to a 0xFFFF-delimited custom-price BW2 mart."""
    sentinel = blob.find(b"\xff\xff")
    if sentinel < 0 or sentinel % 2 != 0:
        raise ValueError("Custom-price mart missing 0xFFFF sentinel")
    n_items = sentinel // 2
    items = list(struct.unpack_from(f"<{n_items}H", blob, 0))
    prices_off = sentinel + 2
    if len(blob) != prices_off + n_items * 4:
        raise ValueError(f"Custom-price mart size mismatch: {len(blob)} != {prices_off + n_items * 4}")
    prices = list(struct.unpack_from(f"<{n_items}I", blob, prices_off))
    existing = set(items)
    for iid, price in additions:
        if iid not in existing:
            items.append(iid)
            prices.append(price)
            existing.add(iid)
    return struct.pack(f"<{len(items)}HH{len(prices)}I", *items, 0xFFFF, *prices)


def patch_unwritten_cameo_mart_rewards(vol2_marts: list[bytes]) -> dict:
    """Relocate unique Vol. II cameo rewards into lore-matched Unova marts (a/2/8/2).

      - mart 10 (Nimbasa City Mart — Screens & Tactical TMs): +TM96 Misty Terrain (1024) from Act II Valerie
      - mart 96 (Driftveil Market — Kalos Megas): +Floettite (706, ₽50,000) from purged Ecruteak AZ
      - mart 100 (Shopping Mall Nine 3F — G-Max Stones): +Charizardite G (854) & +Blastoisinite G (857)
        at ₽50,000 each alongside Venusaurite G (from removed Leon & Nessa)
    """
    # 1. Nimbasa City Mart (flat u16[] stock): append TM96 (1024)
    m10 = list(struct.unpack(f"<{len(vol2_marts[10]) // 2}H", vol2_marts[10]))
    if 1024 not in m10:
        m10.append(1024)
        vol2_marts[10] = struct.pack(f"<{len(m10)}H", *m10)

    # 2. Driftveil Kalos Megas (mart 96): append Floettite (706)
    vol2_marts[96] = _append_priced_mart_items(vol2_marts[96], ((706, 50000),))

    # 3. Mall Nine 3F G-Max Stones (mart 100): append Charizardite G (854) & Blastoisinite G (857)
    vol2_marts[100] = _append_priced_mart_items(vol2_marts[100], ((854, 50000), (857, 50000)))

    return {
        "nimbasa_mart_10_added": [1024],
        "driftveil_kalos_mart_96_added": [706],
        "mall_nine_gmax_mart_100_added": [854, 857],
    }


def patch_unwritten_cameo_and_static_curation(
    vol2_scripts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Unwritten-only cameo curation, reward relocation, and Act III Johto static level scaling.

    Leaves data/unwritten/base/ untouched:
      - Suppresses 18 out-of-world / duplicate / Kanto-Sinnoh-conflicting cameo NPCs via permanent
        Unwritten hide flag 0x3E60 and halts their talk/trigger scripts (while keeping canon Undella
        & Sinjoh Cynthia, Act I cameos.json Valerie/Clemont, and native Unova/Johto/Kanto locals).
      - Relocates orphaned/duplicated cameo rewards cleanly:
          * Undella Bay (scr=480 @606): duplicate Swampertite (669, Sinnoh Wake) -> Gardevoirite (640, Diantha)
          * Undella Cynthia (scr=832 @334): duplicate Garchompite Z (720, Sinnoh Cynthia) -> Garchompite (666)
          * Pokéstar Studios Cosplay Pikachu (scr=1136 @251): grants all 5 Cosplay Pikachu Costumes (881..885)
      - Ilex Forest Lyra (scr=1523 entry 31) and Dance Theater Lyra (scr=1483 entry 17) gate on stage >= 6.
      - Grounded Act III Johto world statics scale to fit Act III's Lv 24..59 Johto curve:
        Sudowoodo Lv 34, Union Cave Lapras Lv 44, Rocket HQ Electrodes/Traps Lv 48, Red Gyarados Lv 52.
    """
    def _disable_event_wrap(sb: SiegeScriptBuilder, _old_off: int) -> None:
        sb.halt()

    # 1. Assign permanently suppressed hide flag 0x3E60 to all retired Unwritten cameo NPCs & halt entries
    halted_entries: set[tuple[int, int]] = set()
    suppressed_npcs = 0
    for label, ent_idx, exp_uid, exp_obj, scr_id, halt_entry in UNWRITTEN_SUPPRESSED_CAMEO_NPCS:
        eb = bytearray(vol2_entities[ent_idx])
        _sz, furn, npc_cnt, _warp, _trig = struct.unpack_from("<IBBBB", eb, 0)
        npc_base = 8 + furn * 20
        matched = False
        for i in range(npc_cnt):
            off = npc_base + i * 36
            uid, obj_id = struct.unpack_from("<HH", eb, off)
            if uid == exp_uid and obj_id == exp_obj:
                struct.pack_into("<H", eb, off + 8, 0x3E60)
                matched = True
                break
        if not matched:
            raise ValueError(f"Cameo NPC {label} (ent={ent_idx}, uid={exp_uid}, obj={exp_obj}) not found")
        vol2_entities[ent_idx] = bytes(eb)
        suppressed_npcs += 1
        if (scr_id, halt_entry) not in halted_entries:
            vol2_scripts[scr_id], _ = wrap_script_entry(vol2_scripts[scr_id], halt_entry, _disable_event_wrap)
            halted_entries.add((scr_id, halt_entry))

    # 1b. Relocate/deduplicate script-level cameo rewards (fail-closed byte assertions):
    #   - Undella Bay (scr=480 @606): Swampertite (669, now Sinnoh Wake) -> Gardevoirite (640, Diantha)
    s480 = bytearray(vol2_scripts[480])
    if s480[600:614] != bytes.fromhex("2e0028000c809d0228000d800100"):
        raise ValueError(f"Undella Bay Swampertite signature mismatch in scr=480 @600: {s480[600:614].hex()}")
    struct.pack_into("<H", s480, 606, 640)
    vol2_scripts[480] = bytes(s480)

    #   - Undella Villa Cynthia (scr=832 @334): Garchompite Z (720, now Sinnoh Cynthia) -> Garchompite (666)
    s832 = bytearray(vol2_scripts[832])
    if s832[328:342] != bytes.fromhex("01802a000080d0022a0001800100"):
        raise ValueError(f"Undella Cynthia Garchompite Z signature mismatch in scr=832 @328: {s832[328:342].hex()}")
    struct.pack_into("<H", s832, 334, 666)
    vol2_scripts[832] = bytes(s832)

    #   - Pokéstar Studios Cosplay Pikachu (scr=1136 @251): redirect post-gift jump (0x001E +413 -> 670)
    #     to grant all 5 Cosplay Pikachu Costumes (881..885) via CallGlobal 0x0AF5 before resuming at 670.
    s1136 = bytearray(vol2_scripts[1136])
    if s1136[251:257] != bytes.fromhex("1e009d010000"):
        raise ValueError(f"Pokéstar Cosplay Pikachu jump mismatch in scr=1136 @251: {s1136[251:257].hex()}")
    tail_off = len(s1136)
    tail = bytearray()
    tail += struct.pack("<HHHH", 0x0009, 0x8000, 0x0009, 0x8001)  # push 0x8000, 0x8001
    for costume_id in COSPLAY_PIKACHU_COSTUMES:
        tail += struct.pack("<HHH", 0x002A, 0x8000, costume_id)
        tail += struct.pack("<HHH", 0x002A, 0x8001, 1)
        tail += struct.pack("<HH", 0x001C, 0x0AF5)
    tail += struct.pack("<HHHH", 0x000A, 0x8001, 0x000A, 0x8000)  # pop 0x8001, 0x8000
    ret_rel = 670 - (tail_off + len(tail) + 6)
    tail += struct.pack("<Hi", 0x001E, ret_rel)
    struct.pack_into("<Hi", s1136, 251, 0x001E, tail_off - (251 + 6))
    s1136 += tail
    vol2_scripts[1136] = bytes(s1136)

    # 2. Gate native Johto local Lyra (Ilex Forest scr=1523:31, Dance Theater scr=1483:17) to Postgame (stage >= 6)
    def _postgame_only_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_TRUE_ENDING)
        sb.jump_if(CMP_LT, "hide_until_postgame")
        sb.jump_abs(old_off)
        sb.label("hide_until_postgame")
        sb.halt()

    vol2_scripts[1523], lyra_ilex_off = wrap_script_entry(vol2_scripts[1523], 31, _postgame_only_wrap)
    vol2_scripts[1483], lyra_r34_off = wrap_script_entry(vol2_scripts[1483], 17, _postgame_only_wrap)

    # 2b. Permanently disable out-of-lore cameo events in Unwritten:
    #   - Bell Tower Hilbert/Hilda clones (z=1216, scr=1715 entry 4; conflicts with co-protagonist Hilbert!)
    #   - Johto Team Flare / Lysandre (z=1194, scr=1671 entry 10; note entry 3 is Unwritten Colress!)
    #   - P2 Lab Solgaleo gift & Alola arc walk-in triggers (z=239 scr=478:12, z=6 scr=12:20, z=152 scr=304:11)
    #   - Castelia Pier Team Galactic / Distortion World walk-in trigger (z=37 scr=74:5)
    vol2_scripts[1715], _ = wrap_script_entry(vol2_scripts[1715], 4, _disable_event_wrap)
    vol2_scripts[1671], _ = wrap_script_entry(vol2_scripts[1671], 10, _disable_event_wrap)
    vol2_scripts[478], _ = wrap_script_entry(vol2_scripts[478], 12, _disable_event_wrap)
    vol2_scripts[12], _ = wrap_script_entry(vol2_scripts[12], 20, _disable_event_wrap)
    vol2_scripts[304], _ = wrap_script_entry(vol2_scripts[304], 11, _disable_event_wrap)
    vol2_scripts[74], _ = wrap_script_entry(vol2_scripts[74], 5, _disable_event_wrap)

    # 3. Scale Act III grounded Johto world statics from data/unwritten/story/world_building.json
    #    (Must run BEFORE patch_lake_of_rage_n_silver_scene appends an entry to scr=1389.)
    johto_static_scales = JOHTO_STATIC_SCALES
    scaled_count = 0
    for scr_id, off, exp_sp, old_lv, new_lv in johto_static_scales:
        buf = bytearray(vol2_scripts[scr_id])
        op, sp, _lv = struct.unpack_from("<HHH", buf, off)
        if op != 372 or sp != exp_sp:
            raise ValueError(
                f"Johto static scale mismatch scr={scr_id} off={off}: got ({op},{sp}) expected (372,{exp_sp})"
            )
        struct.pack_into("<H", buf, off + 4, new_lv)
        vol2_scripts[scr_id] = bytes(buf)
        scaled_count += 1

    # 3b. Rescale Goldenrod City Bill's Eevee gift (scr=1551, off=190, op=268, sp=133) Lv 66 -> Lv 42 (Whitney Cap 49)
    bill_buf = bytearray(vol2_scripts[1551])
    b_op, _b_rv, b_sp, _b_it, _b_lv = struct.unpack_from("<5H", bill_buf, 190)
    if b_op != 268 or b_sp != 133:
        raise ValueError(f"Bill Eevee gift mismatch scr=1551 off=190: got op={b_op} sp={b_sp}")
    struct.pack_into("<H", bill_buf, 198, 42)
    vol2_scripts[1551] = bytes(bill_buf)

    return {
        "diantha_suppressed_flag": "0x3E60",
        "suppressed_cameo_npcs": suppressed_npcs,
        "halted_cameo_entries": len(halted_entries),
        "relocated_undella_bay_stone": "Gardevoirite (640)",
        "relocated_undella_cynthia_stone": "Garchompite (666)",
        "pokestar_cosplay_costumes": list(COSPLAY_PIKACHU_COSTUMES),
        "lyra_ilex_offset": f"0x{lyra_ilex_off:04X}",
        "lyra_route34_offset": f"0x{lyra_r34_off:04X}",
        "johto_statics_scaled": scaled_count,
        "bill_eevee_level": 42,
    }


ZONE_GIANT_CHASM_CAVE = 604
GIANT_CHASM_SCR = 1208
GIANT_CHASM_TXT = 294
GIANT_CHASM_ENT = 285
GIANT_CHASM_INIT_ENTRY = 1
UNWRITTEN_FLAG_HIDE_CHASM_DEFEAT_CAST = 0x3E61
UNWRITTEN_FLAG_CHASM_DEFEAT_ACTIVE = 0x3E62
CHASM_VANILLA_GHETSIS_UID = 0
CHASM_VANILLA_N_UID = 4
CHASM_DEFEAT_TRIAD_L_UID = 12
CHASM_DEFEAT_TRIAD_R_UID = 13
OBJ_SHADOW_TRIAD = 182   # 0xB6 Shadow Triad (Opelucid / Plasma Frigate)
UNWRITTEN_WORK_STORY_ACTION = 0x51F2
UNWRITTEN_ACT_CHASM_DRAGON_SURGE = 7
UNWRITTEN_ACT_CHASM_CELEBI_LEAF = 8


def patch_giant_chasm_defeat_scene(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """S2-04: Giant Chasm Cave (`z=604`) post-battle defeat cutscene after Ghetsis's mid-battle lockout.

    Runs directly from the exact canonical positions where everyone stood when Ghetsis's battle
    (`tid=345`) started right after Black/White Kyurem defused:
      - Lone Rosa (`0xFF`, follower recalled) at `(15, 16)` facing `RIGHT`
      - Ghetsis (`uid=0`, `obj=301`, `flag=0x0375=0`) at `(17, 16)` facing `LEFT`
      - N (`uid=4`, `obj=103`, `flag=0x0376=0`) at `(17, 19)` facing `UP`
      - Freed Zekrom/Reshiram (`uid=3`, `flag=0x0378=0`) at `(15, 22)` facing `UP`
      - Fused Kyurem (`uid=1`, `flag=0x0379=1`) gone
    Two Shadow Triad (`uid=12/13`, `obj=182`, hidden by `0x3E61`) march down from off-screen north
    `(15, 10)` and `(17, 10)` to `(15, 14)` and `(17, 14)`.
    """
    vol2_texts[GIANT_CHASM_TXT], (m_g1, m_n1, m_tr, m_g2, m_n2) = _append_texts(
        vol2_texts[GIANT_CHASM_TXT],
        (
            CHASM_DEFEAT_GHETSIS_1_TEXT,
            CHASM_DEFEAT_N_REACT_TEXT,
            CHASM_DEFEAT_TRIAD_TEXT,
            CHASM_DEFEAT_GHETSIS_2_TEXT,
            CHASM_DEFEAT_N_AFTER_TEXT,
        ),
    )

    def _init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(UNWRITTEN_FLAG_HIDE_CHASM_DEFEAT_CAST)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[GIANT_CHASM_SCR], init_off = wrap_script_entry(
        vol2_scripts[GIANT_CHASM_SCR],
        GIANT_CHASM_INIT_ENTRY,
        _init_wrap,
    )

    def _defeat_scene_body(sb: SiegeScriptBuilder) -> None:
        sb.actors_pause()
        sb.bgm(BGM_GHETSIS)
        # Keep Rosa right at her exact pre-battle tile (15, 16) facing RIGHT (zero teleport, zero follower).
        sb.camera_take_control()
        sb.camera_pan(16.0, 17.0, y_fx=0, frames=18, distance=SHOT_STANDARD)
        # Beat 1: Ghetsis (uid=0) at (17, 16) steps 1 pace LEFT to (16, 16) right in Rosa's face
        sb.actor_move(CHASM_VANILLA_GHETSIS_UID, (walk_cmd(DIR_LEFT, 1), face_cmd(DIR_LEFT)))
        sb.actor_move_wait()
        sb.actor_msg(m_g1, CHASM_VANILLA_GHETSIS_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Beat 2: N (uid=4) at (17, 19) reacts with (!), steps UP 2 to (17, 17) then LEFT 1 to (16, 17)
        # directly below Ghetsis (16, 16) facing UP at Ghetsis, while Ghetsis turns DOWN to face N squarely!
        sb.choreograph({
            CHASM_VANILLA_N_UID: (
                (MOV_EXMARK, 1),
                (MOV_WAIT_8F, 1),
                walk_cmd(DIR_UP, 2),
                walk_cmd(DIR_LEFT, 1),
                face_cmd(DIR_UP),
            ),
            CHASM_VANILLA_GHETSIS_UID: (
                (MOV_WAIT_8F, 4),
                face_cmd(DIR_DOWN),
            ),
        })
        sb.actor_msg(m_n1, CHASM_VANILLA_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Beat 3: Two Shadow Triad march down from off-screen north ((15, 10) and (17, 10)) to (15, 14) and (17, 14)
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_CHASM_DEFEAT_CAST)
        sb.actor_add(CHASM_DEFEAT_TRIAD_L_UID)
        sb.actor_add(CHASM_DEFEAT_TRIAD_R_UID)
        sb.actor_move(CHASM_DEFEAT_TRIAD_L_UID, (walk_cmd(DIR_DOWN, 4), face_cmd(DIR_DOWN)))
        sb.actor_move(CHASM_DEFEAT_TRIAD_R_UID, (walk_cmd(DIR_DOWN, 4), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.actor_msg(m_tr, CHASM_DEFEAT_TRIAD_L_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Beat 4: Ghetsis glances UP toward the Triad, then turns LEFT back to Rosa for his final triumph
        sb.actor_move(CHASM_VANILLA_GHETSIS_UID, (face_cmd(DIR_UP), (MOV_WAIT_8F, 1), face_cmd(DIR_LEFT)))
        sb.actor_move_wait()
        sb.actor_msg(m_g2, CHASM_VANILLA_GHETSIS_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Beat 4B (Panel 08): N's freed dragon roars & fires route-aware Zekrom bolt / Reshiram flare surge
        # right after Ghetsis's text box closes (zero dialogue behind the flash!), forcing Plasma north!
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_ACT_CHASM_DRAGON_SURGE)
        # Beat 5: Ghetsis walks straight UP between the two Triad (x=16), then Triad march UP behind him out of frame
        sb.actor_move(CHASM_VANILLA_GHETSIS_UID, (walk_cmd(DIR_UP, 6),))
        sb.actor_move_wait()
        sb.actor_delete(CHASM_VANILLA_GHETSIS_UID)
        sb.flag_set(0x0375)
        sb.actor_move(CHASM_DEFEAT_TRIAD_L_UID, (walk_cmd(DIR_UP, 5),))
        sb.actor_move(CHASM_DEFEAT_TRIAD_R_UID, (walk_cmd(DIR_UP, 5),))
        sb.actor_move_wait()
        sb.actor_delete(CHASM_DEFEAT_TRIAD_L_UID)
        sb.actor_delete(CHASM_DEFEAT_TRIAD_R_UID)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_CHASM_DEFEAT_CAST)
        # Beat 6 (Panel 10): Music fades out; subtle emerald Celebi leaf drifts across Giant Chasm as N steps beside Rosa
        sb.bgm_silence(40)
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, UNWRITTEN_ACT_CHASM_CELEBI_LEAF)
        sb.actor_move(CHASM_VANILLA_N_UID, (walk_cmd(DIR_UP, 1), face_cmd(DIR_LEFT)))
        sb.actor_move_wait()
        sb.actor_msg(m_n2, CHASM_VANILLA_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Linger in quiet chill; keep camera locked (zero snap!) while C unwritten_fracture_exit_callback fades to black
        sb.sleep(45)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    vol2_scripts[GIANT_CHASM_SCR], scene_entry, scene_off = append_script_entry(
        vol2_scripts[GIANT_CHASM_SCR],
        _defeat_scene_body,
    )
    if scene_entry != 12:
        raise ValueError(f"Expected Giant Chasm defeat entry 12, got {scene_entry}")

    ent = vol2_entities[GIANT_CHASM_ENT]
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=CHASM_DEFEAT_TRIAD_L_UID,
            obj_id=OBJ_SHADOW_TRIAD,
            flag=UNWRITTEN_FLAG_HIDE_CHASM_DEFEAT_CAST,
            scr_id=0,
            direction=DIR_DOWN,
            x=15,
            z=10,
            y_fx=0,
        ),
    )
    ent = append_npc_to_entity_table(
        ent,
        make_npc_record(
            uid=CHASM_DEFEAT_TRIAD_R_UID,
            obj_id=OBJ_SHADOW_TRIAD,
            flag=UNWRITTEN_FLAG_HIDE_CHASM_DEFEAT_CAST,
            scr_id=0,
            direction=DIR_DOWN,
            x=17,
            z=10,
            y_fx=0,
        ),
    )
    vol2_entities[GIANT_CHASM_ENT] = ent
    return {
        "zone": ZONE_GIANT_CHASM_CAVE,
        "scene_entry": scene_entry,
        "scene_offset": f"0x{scene_off:04X}",
        "init_offset": f"0x{init_off:04X}",
    }


def apply_unwritten_act3_expansion(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Apply all Eastern Unova Prologue, 6 Johto Landmark Scenes, and Dragon's Den Gate patches."""
    for name, text in ALL_EXPANSION_DIALOGUE:
        if "--" in text or "\u2014" in text or "\u2013" in text or "—" in text or "–" in text:
            raise ValueError(f"Prohibited dash character in {name}")
        _validate_gen5_line_budget(text, name)

    return {
        "cameo_and_static_curation": patch_unwritten_cameo_and_static_curation(vol2_scripts, vol2_entities),
        "s2_06b_giant_chasm_defeat": patch_giant_chasm_defeat_scene(vol2_scripts, vol2_texts, vol2_entities),
        "skyarrow_gate": patch_skyarrow_gate_unlock(vol2_scripts, vol2_entities),
        "s3_02a_pinwheel_plasma": patch_pinwheel_plasma_ambush(vol2_scripts, vol2_texts, vol2_entities),
        "s3_02b_hilbert_mom": patch_hilbert_mom_prologue(vol2_scripts, vol2_texts, vol2_entities),
        "accumula_callback": patch_accumula_act3_callback(vol2_scripts, vol2_texts),
        "s3_05a_cianwood_colress": patch_cianwood_colress_scene(vol2_scripts, vol2_texts, vol2_entities),
        "s3_05b_olivine_plaza_n": patch_olivine_plaza_n_scene(vol2_scripts, vol2_texts, vol2_entities),
        "s3_05c_violet_n": patch_violet_n_scene(vol2_scripts, vol2_texts, vol2_entities),
        "s3_05e_azalea_handoff": patch_azalea_plasma_rocket_handoff(vol2_scripts, vol2_texts, vol2_entities),
        "s3_06b_lake_of_rage": patch_lake_of_rage_n_silver_scene(vol2_scripts, vol2_texts, vol2_entities),
        "s3_06c_ice_path_colress": patch_ice_path_colress_ambush(vol2_scripts, vol2_texts, vol2_entities),
        "blackthorn_den_gate": patch_blackthorn_dragons_den_gate(vol2_scripts, vol2_texts, vol2_entities),
        "johto_area_gates": patch_johto_area_gates(vol2_scripts, vol2_texts, vol2_entities),
    }
