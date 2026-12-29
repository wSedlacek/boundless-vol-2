#!/usr/bin/env python3
"""Clean-room Unwritten pre-postgame story, ferry gate, Ilex Shrine, and Johto script patcher.

Patches five NARC file lists in memory (called from `build_unwritten_pak.py`):
  1. Act I Accumula Town Truth/Ideals choice (`BW1 z=397`, `scr=794`, `txt=436`)
     writing `1` (Truth) or `2` (Ideals) to `UNWRITTEN_BW1_WORK_IDEOLOGY` (`0x41F0`),
     plus Return #2 (`scr=12`, `scr=11`, `init=795`) ending the game on any answer (action 5).
  2. Act I & Act II surgical foreshadowing beats (`F02/F03/F05/F06`) in BW1
     Nimbasa (`txt=69[7]`), BW1 Mistralton (`txt=112[27]`), BW2 Aspertia Gym
     (`txt=171[11]`), and BW2 Route 4 (`txt=525[9]`).
  3. Act III Aspertia Wake-Up & Bianca Pokédex Authentication (`BW2 z=428`
     `scr=856/txt=173` + `BW2 z=427` `scr=854/txt=169`), offering a Lv 5
     fresh-start partner (`Grookey`, `Fennekin`, or `Popplio`) via `GivePokemon`
     (`0x010C`), setting `UNWRITTEN_FLAG_ACT3_OPENING_DONE` (`0x3E20`), and writing
     `UNWRITTEN_WORK_STORY_ACTION = 1`.
  4. Castelia Pier -> Olivine City ferry gate (`BW2 z=36`, `scr=72`) unlocked via
     `EVENT_FLAG_GAME_CLEARED` (`0x0960`).
  5. Johto Team Flare / Lysandre / duplicate-clone cleanup across 17 zones,
     followed by the 5-stage Johto Investigation & Dragon's Den Hilbert Reunion
     (`z=1025` Olivine Harbor, `z=1044` Ecruteak, `z=1092` Burned Tower 1F,
     `z=1194` Radio Tower 6F Colress trace, `z=1182` Dragon's Den Hilbert
     writing `UNWRITTEN_WORK_STORY_ACTION = 2`).
  6. Ilex Forest Celebi Shrine (`BW2 z=1120`, `scr=1523`, `txt=793`, `ent=733`)
     stripping Prof. Sada & Calem/Serena/Xerneas and running a stage-aware
     Return #1 (`0x51F2 = 3`) / Return #2 (`0x51F2 = 4`) / True Ending state machine.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
import struct
import sys
import textwrap
from typing import Callable, Iterable, Sequence

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.unwritten.base_lib import patch_gen5_dialogue_table  # noqa: E402
from tools.unwritten.unwritten_layout import (  # noqa: E402
    UNWRITTEN_SINNOH_HIDDEN_FLAG, UNWRITTEN_SINNOH_HIDDEN_COUNT,
)
from tools.unwritten.field_events import entry_offset, script_entries  # noqa: E402
from tools.unwritten.story_dialogue import (  # noqa: E402
    ACCUMULA_CHOICE_IDEALS,
    ACCUMULA_CHOICE_TRUTH,
    ACCUMULA_QUESTION_TEXT,
    ACCUMULA_REPLY_IDEALS,
    ACCUMULA_REPLY_TRUTH,
    ACCUMULA_RETURN2_ARRIVAL_TEXT,
    ACCUMULA_RETURN2_CHALLENGE_TEXT,
    ACCUMULA_RETURN2_OPT_IDEALS,
    ACCUMULA_RETURN2_REASK,
    ACCUMULA_RETURN2_CONFUSED,
    ACCUMULA_RETURN2_OPT_TRUTH,
    ASPERTIA_MOM_WAKEUP_TEXT,
    ASPERTIA_POKEDEX_GLITCH_TEXT,
    ASPERTIA_ROUTE19_GUARD_TEXT,
    BIANCA_ACT3_AUTH_TEXT,
    BIANCA_ACT3_REMINDER_TEXT,
    BIANCA_ACT3_SENDOFF_TEXT,
    BIANCA_GOT_FENNEKIN_TEXT,
    BIANCA_GOT_GROOKEY_TEXT,
    BIANCA_GOT_POPPLIO_TEXT,
    BIANCA_STARTER_FENNEKIN,
    BIANCA_STARTER_GROOKEY,
    BIANCA_STARTER_POPPLIO,
    BURNED_TOWER_CLUE_TEXT,
    BURNED_TOWER_N_TEXT,
    BW1_MISTRALTON_N_FORESHADOW,
    BW1_NIMBASA_N_FORESHADOW,
    BW2_ASPERTIA_CHEREN_FORESHADOW,
    BW2_ASPERTIA_CHEREN_PARADOX_TEXT,
    BW2_ROUTE4_COLRESS_FORESHADOW,
    CASTELIA_PIER_N_TEXT,
    DRAGONS_DEN_HILBERT_POST_TEXT,
    DRAGONS_DEN_HILBERT_WAIT_R1_TEXT,
    DRAGONS_DEN_HILBERT_WAIT_R2_TEXT,
    DRAGONS_DEN_N_ARRIVE_TEXT,
    DRAGONS_DEN_N_PLAN_TEXT,
    DRAGONS_DEN_ROSA_POST_TEXT,
    DRAGONS_DEN_ROSA_WAIT_R1_TEXT,
    DRAGONS_DEN_ROSA_WAIT_R2_TEXT,
    ECRUTEAK_CLUE_TEXT,
    ILEX_SHRINE_CELEBI_TEXT,
    ILEX_SHRINE_INSCRIPTION_TEXT,
    ILEX_SHRINE_RETURN1_CONFIRM_HILBERT_TEXT,
    ILEX_SHRINE_RETURN1_CONFIRM_TEXT,
    ILEX_SHRINE_RETURN1_DEPART_HILBERT_TEXT,
    ILEX_SHRINE_RETURN1_DEPART_TEXT,
    ILEX_SHRINE_RETURN1_NARRATE_HILBERT_TEXT,
    ILEX_SHRINE_RETURN1_NARRATE_TEXT,
    ILEX_SHRINE_RETURN1_PROMPT_HILBERT_TEXT,
    ILEX_SHRINE_RETURN1_PROMPT_TEXT,
    ILEX_SHRINE_RETURN2_URGENT_HILBERT_TEXT,
    ILEX_SHRINE_RETURN2_URGENT_TEXT,
    ILEX_SHRINE_RETURN2_DEPART_HILBERT_TEXT,
    ILEX_SHRINE_RETURN2_DEPART_TEXT,
    ILEX_SHRINE_RETURN2_N_FAREWELL_HILBERT_TEXT,
    ILEX_SHRINE_RETURN2_N_FAREWELL_TEXT,
    ILEX_SHRINE_RETURN2_PARADOX_TEXT,
    ILEX_SHRINE_RETURN2_PROMPT_HILBERT_TEXT,
    ILEX_SHRINE_RETURN2_PROMPT_TEXT,
    ILEX_SHRINE_RETURN2_PUZZLED_HILBERT_TEXT,
    ILEX_SHRINE_RETURN2_PUZZLED_TEXT,
    ILEX_SHRINE_TRUE_ENDING_TEXT,
    ILEX_SHRINE_WAIT_TEXT,
    JOHTO_CATALOG_DIALOGUE_REFS,
    JOHTO_WORLD_DIALOGUE_TEXTS,
    OLIVINE_HARBOR_CLUE_TEXT,
    OLIVINE_HARBOR_N_TEXT,
    RADIO_TOWER_COLRESS_CLUE_TEXT,
    RADIO_TOWER_COLRESS_EARLY_TEXT,
    RADIO_TOWER_N_TEXT,
    CatalogDialogueRef,
    load_all_scene_strings,
)

_SCENE_STRINGS = load_all_scene_strings()
ILEX_SHRINE_N_TALK_TEXT: str = _SCENE_STRINGS["ILEX_SHRINE_N_TALK_TEXT"]
ILEX_SHRINE_COLRESS_TALK_TEXT: str = _SCENE_STRINGS["ILEX_SHRINE_COLRESS_TALK_TEXT"]
ILEX_SHRINE_COMPANION_TALK_TEXT: str = _SCENE_STRINGS["ILEX_SHRINE_COMPANION_TALK_TEXT"]
ILEX_SHRINE_RELIGHT_TEXT: str = _SCENE_STRINGS["ILEX_SHRINE_RELIGHT_TEXT"]
ILEX_SHRINE_DARK_TEXT: str = _SCENE_STRINGS["ILEX_SHRINE_DARK_TEXT"]
ILEX_COLRESS_DARK_TALK_TEXT: str = _SCENE_STRINGS["ILEX_COLRESS_DARK_TALK_TEXT"]
ILEX_COLRESS_KANTO_TALK_TEXT: str = _SCENE_STRINGS["ILEX_COLRESS_KANTO_TALK_TEXT"]
ILEX_SHRINE_RETURN2_COLRESS_ASK_TEXT: str = _SCENE_STRINGS["ILEX_SHRINE_RETURN2_COLRESS_ASK_TEXT"]
ILEX_SHRINE_RETURN2_N_ANSWER_TEXT: str = _SCENE_STRINGS["ILEX_SHRINE_RETURN2_N_ANSWER_TEXT"]
DRAGONS_DEN_BOXES_TEXT: str = _SCENE_STRINGS["DRAGONS_DEN_BOXES_TEXT"]
DRAGONS_DEN_POKEDEX_TEXT: str = _SCENE_STRINGS["DRAGONS_DEN_POKEDEX_TEXT"]
DRAGONS_DEN_SNOW_TEXT: str = _SCENE_STRINGS["DRAGONS_DEN_SNOW_TEXT"]
DRAGONS_DEN_N_HEARD_TEXT: str = _SCENE_STRINGS["DRAGONS_DEN_N_HEARD_TEXT"]
DRAGONS_DEN_N_CELEBI_TEXT: str = _SCENE_STRINGS["DRAGONS_DEN_N_CELEBI_TEXT"]
DRAGONS_DEN_LEAVE_TEXT: str = _SCENE_STRINGS["DRAGONS_DEN_LEAVE_TEXT"]

# ---------------------------------------------------------------------------
# Authoritative Unwritten Story Work, Flag, Species, Script, Text & Entity IDs
# ---------------------------------------------------------------------------

# Virtual works shared with Stage 3C C engine (`compat/unwritten/`)
UNWRITTEN_WORK_CAMPAIGN_STAGE = 0x51F0
UNWRITTEN_WORK_IDEOLOGY_CHOICE = 0x51F1
UNWRITTEN_WORK_STORY_ACTION = 0x51F2
UNWRITTEN_WORK_PLAYING_HILBERT = 0x51F3
UNWRITTEN_WORK_DRAGON_PARADOX = 0x51F4
UNWRITTEN_WORK_BW1_IDEOLOGY = 0x51F5
UNWRITTEN_WORK_ACT3_CHAPTER = 0x51F6

STAGE_ACT1 = 0
STAGE_ACT2 = 1
STAGE_ACT2_FRACTURED = 2
STAGE_ACT3_JOHTO = 3
STAGE_ACT3_HILBERT_FOUND = 4
STAGE_ACT3_RETURN1_CLEARED = 5
STAGE_TRUE_ENDING = 6

ACTION_ACT3_OPENING_DONE = 1
ACTION_CELEBI_RETURN1_WARP = 3
ACTION_CELEBI_RETURN2_WARP = 4
ACTION_RETURN2_TRUE_ENDING = 5
ACTION_CELEBI_LIGHT = 8
ACTION_ESCAPE_BEGIN = 9
ACTION_ESCAPE_JOIN = 10
ACTION_GAG_ENDING = 11
ACTION_WALK_THROUGH = 12
ACTION_STEP_ASHORE = 13

# Mirrors `enum UnwrittenAct3Chapter` in unwritten_save_timeskip.h
CHAPTER_START = 0
CHAPTER_SIEGE = 1
CHAPTER_KIDNAPPED = 2
CHAPTER_HO_OH = 3
CHAPTER_KANTO = 4
CHAPTER_ESCAPE = 5
CHAPTER_JOINED = 6
CHAPTER_SAFFRON = 7
CHAPTER_SILPH_DONE = 8
CHAPTER_SHRINE_LIT = 9

UNWRITTEN_BW1_WORK_IDEOLOGY = 0x41F0  # Verified unused across all 899 BW1 scripts
IDEOLOGY_TRUTH = 1
IDEOLOGY_IDEALS = 2
IDEOLOGY_NEGATED = 3

# Verified unused BW2 flags in 0x3E00..0x3EFF (zero refs in BB2 ROM, C, or NDS)
UNWRITTEN_FLAG_ACT3_OPENING_DONE = 0x3E20
UNWRITTEN_FLAG_CLUE_OLIVINE = 0x3E21
UNWRITTEN_FLAG_CLUE_ECRUTEAK = 0x3E22
UNWRITTEN_FLAG_CLUE_RADIO = 0x3E23
UNWRITTEN_FLAG_HILBERT_REUNITED = 0x3E24
UNWRITTEN_FLAG_HIDE_ACT3_BIANCA = 0x3E25
UNWRITTEN_FLAG_HIDE_ILEX_N = 0x3E26
UNWRITTEN_FLAG_HIDE_ILEX_COLRESS = 0x3E27
UNWRITTEN_FLAG_HIDE_ILEX_HILBERT = 0x3E28
UNWRITTEN_FLAG_HIDE_BT_N = 0x3E29
UNWRITTEN_FLAG_HIDE_RADIO_N = 0x3E2A
UNWRITTEN_FLAG_HIDE_DD_N = 0x3E2B
UNWRITTEN_FLAG_N_SEEN_OLIVINE = 0x3E2C
UNWRITTEN_FLAG_N_SEEN_BT = 0x3E2D
UNWRITTEN_FLAG_N_SEEN_RADIO = 0x3E2E
UNWRITTEN_FLAG_HIDE_DD_HILBERT = 0x3E3E
UNWRITTEN_FLAG_HIDE_DD_ROSA = 0x3E3F
UNWRITTEN_FLAG_HIDE_ILEX_ROSA = 0x3E40
UNWRITTEN_FLAG_MOM_WAKEUP_SEEN = 0x3E43
UNWRITTEN_FLAG_HILBERT_MOM_SEEN = 0x3E47
UNWRITTEN_FLAG_PINWHEEL_PLASMA_DONE = 0x3E48
UNWRITTEN_FLAG_HIDE_PINWHEEL_PLASMA = 0x3E49
UNWRITTEN_FLAG_CIANWOOD_COLRESS_SEEN = 0x3E4A
UNWRITTEN_FLAG_HIDE_CIANWOOD_COLRESS = 0x3E4B
UNWRITTEN_FLAG_OLIVINE_PLAZA_N_SEEN = 0x3E4C
UNWRITTEN_FLAG_HIDE_OLIVINE_PLAZA_N = 0x3E4D
UNWRITTEN_FLAG_VIOLET_N_SEEN = 0x3E4E
UNWRITTEN_FLAG_HIDE_VIOLET_N = 0x3E4F
UNWRITTEN_FLAG_AZALEA_HANDOFF_DONE = 0x3E50
UNWRITTEN_FLAG_HIDE_AZALEA_HANDOFF = 0x3E51
UNWRITTEN_FLAG_LAKE_OF_RAGE_SEEN = 0x3E52
UNWRITTEN_FLAG_HIDE_LAKE_OF_RAGE_SCENE = 0x3E53
UNWRITTEN_FLAG_ICE_PATH_AMBUSH_DONE = 0x3E54
UNWRITTEN_FLAG_HIDE_ICE_PATH_SCENE = 0x3E55
UNWRITTEN_FLAG_HIDE_DEN_ELDER = 0x3E56
UNWRITTEN_FLAG_HIDE_RADIO_COLRESS = 0x3E63

# Vanilla BW2 flags referenced by Unwritten scripts
EVENT_FLAG_GAME_CLEARED = 0x0960  # Intercepted by StoryFlag() at Castelia Pier (z=36..40)
FLAG_HIDE_HOUSE_BIANCA = 0x02E3  # Bianca (`uid=1`) in Aspertia Player's House (`z=428`)
FLAG_HIDE_ASPERTIA_BIANCA = 0x02E6  # Vanilla Overlook Bianca (`uid=2`, `obj=249`) in Aspertia City (`z=427`)
FLAG_HIDE_CASTELIA_N = 0x3159  # Castelia Pier N (`uid=3`, `obj=103`, `scr=6`) + attendant (`uid=4`)
FLAG_HIDE_CASTELIA_ATTENDANT = 0x315A  # Castelia Pier default ferry attendant (`uid=1`)
FLAG_HIDE_OLIVINE_N = 0x3F60  # Olivine Harbor N (`uid=1`, `obj=103`, `scr=4`)

# Verified BB2 internal species IDs (`a/0/0/2[90]` in unwritten_base.nds & boundless_black2.nds)
SPECIES_GROOKEY = 985
SPECIES_FENNEKIN = 812
SPECIES_POPPLIO = 982
SPECIES_HO_OH = 250
SPECIES_RESHIRAM = 643
SPECIES_ZEKROM = 644
ACT3_STARTER_LEVEL = 5

# Verified BB2 Overworld actor model IDs (`a/0/4/7` -> `a/0/4/8`)
OBJ_HILBERT = 1   # a/0/4/8[7]: BW1 Hilbert walk/run sprite
OBJ_N = 103       # a/0/4/8[109]: N sprite (BW1 & BW2)
OBJ_BIANCA = 249  # a/0/4/8[227]: BW2 Bianca sprite
OBJ_COLRESS = 250 # a/0/4/8[228]: BW2 Colress sprite
OBJ_SNEASEL = 10892 # Custom overworld Sneasel sprite (a/0/4/8[1565])
OBJ_WEAVILE = 10893 # Custom overworld Weavile sprite (a/0/4/8[2083])
OBJ_CELEBI = 10894  # Custom overworld Celebi sprite (a/0/4/8[1641])
OBJ_ROSA_COMPANION = 10895 # Unremapped Rosa companion sprite (a/0/4/8[3999])

# Script / Text / Entity File IDs
BW1_ACCUMULA_SCR = 794
BW1_ACCUMULA_INIT_SCR = 795
BW1_ACCUMULA_TXT = 436
BW1_ACCUMULA_ENT = 397
BW1_ACCUMULA_CHEREN_ACTOR = 10
BW1_ACCUMULA_N_ACTOR = 11
BW1_ACCUMULA_BATTLE_OFF = 0x0CE4
BW1_ACCUMULA_POST_MSG_OFF = 0x0D0F

BW1_NIMBASA_FERRIS_TXT = 69
BW1_MISTRALTON_TXT = 112
BW2_ASPERTIA_GYM_SCR = 978
BW2_ASPERTIA_GYM_TXT = 171
BW2_ASPERTIA_GYM_MSG11_OFF = 0x02F7
BW2_ROUTE4_TXT = 525
BW2_ROUTE4_W2_TXT = 540

ASPERTIA_HOUSE_SCR = 856
ASPERTIA_HOUSE_TXT = 173
ASPERTIA_HOUSE_ENT = 167
ASPERTIA_CITY_SCR = 854
ASPERTIA_CITY_TXT = 169
ASPERTIA_CITY_ENT = 163
ASPERTIA_ACT3_BIANCA_UID = 15

CASTELIA_PIER_SCR = 72
CASTELIA_PIER_INIT_SCR = 73
CASTELIA_PIER_TXT = 43

OLIVINE_HARBOR_SCR = 1333
OLIVINE_HARBOR_TXT = 698

ECRUTEAK_CITY_SCR = 1371
ECRUTEAK_CITY_TXT = 717
BURNED_TOWER_1F_SCR = 1467
BURNED_TOWER_1F_TXT = 765
BURNED_TOWER_1F_ENT = 705
BURNED_TOWER_N_UID = 9

RADIO_TOWER_5F_SCR = 1671  # z=1194 Observation Deck (legacy constant name kept for callers)
RADIO_TOWER_5F_ENT = 807
RADIO_TOWER_6F_SCR = 1671
RADIO_TOWER_6F_TXT = 867
RADIO_TOWER_6F_ENT = 807
RADIO_TOWER_COLRESS_UID = 9
RADIO_TOWER_N_UID = 10

DRAGONS_DEN_SCR = 1647
DRAGONS_DEN_TXT = 855
DRAGONS_DEN_ENT = 795
DRAGONS_DEN_HILBERT_UID = 10
DRAGONS_DEN_N_UID = 11
DRAGONS_DEN_ROSA_UID = 12

ILEX_RETURN_PENDING = 0x4005
ILEX_FOREST_SCR = 1523
ILEX_FOREST_TXT = 793
ILEX_FOREST_ENT = 733
ILEX_N_UID = 26
ILEX_COLRESS_UID = 27
ILEX_HILBERT_UID = 28
ILEX_ROSA_UID = 36
ILEX_CELEBI_UID = 245  # Runtime Celebi actor spawned during shrine chimes

ACCUMULA_RETURN2_N_UID = 200
ACCUMULA_RETURN2_HILBERT_UID = 201

BELL_TOWER_SUMMIT_SCR = 1715
BELL_TOWER_SUMMIT_ENT = 829

# Gen 5 Entity table record sizes (`a/1/2/6`)
BG_SIZE = 20
NPC_SIZE = 36
WARP_SIZE = 20
TRIGGER_SIZE = 22

# Gen 5 Field Script opcodes (verified against pokebw2 `script_command_vm.c`)
OP_NOP = 0x0000
OP_HALT = 0x0002
OP_CALL = 0x0004
OP_RETURN = 0x0005
OP_STACK_PUSH_FLAG = 0x0010
OP_WORK_CMP_CONST = 0x0019
OP_JUMP = 0x001E
OP_JUMP_IF = 0x001F
OP_FLAG_SET = 0x0023
OP_FLAG_RESET = 0x0024
OP_FLAG_GET = 0x0025
OP_WORK_SET_CONST = 0x0028
OP_ACTORS_PAUSE = 0x002E
OP_ACTORS_UNPAUSE = 0x002F
OP_FINISH_ALL_EVENTS = 0x0030
OP_LAST_KEY_WAIT = 0x0032
OP_SYSTEM_MSG = 0x0034
OP_SYSTEM_MSG_CLOSE = 0x0036
OP_ACTOR_MSG = 0x003C
OP_PARENT_ACTOR_MSG = 0x003D
OP_ACTOR_MSG_CLOSE = 0x003E
OP_YES_NO = 0x0047
OP_ACTOR_CMD_EXEC = 0x0064
OP_ACTOR_CMD_WAIT = 0x0065
OP_ACTOR_NEW = 0x0069
OP_ACTOR_ADD = 0x006B
OP_ACTOR_DELETE = 0x006C
OP_ACTOR_SET_GPOS = 0x006D
OP_PLAYER_GET_DIR = 0x006E
OP_FACE_PLAYER = 0x0074
OP_SE_PLAY = 0x00A6
OP_SE_STOP = 0x00A7
OP_LIST_MENU_ADD = 0x00AF
OP_LIST_MENU_SHOW = 0x00B0
OP_LIST_MENU_TOP_RIGHT = 0x00B2
OP_POKEMON_PARTY_ADD = 0x010C
OP_POKEMON_BOX_ADD = 0x0122

# Special FieldActor script UIDs (`pokebw2` `actor.c`)
ACTOR_UID_PLAYER = 0x00FF

# Verified Gen 5 `ACTOR_ACTION_COMMAND_TABLES` indices (`pokebw2/src/field/actor/actor_move_data.c`)
MOV_FACE_UP = 0x00
MOV_FACE_DOWN = 0x01
MOV_FACE_LEFT = 0x02
MOV_FACE_RIGHT = 0x03
MOV_WALK_UP_16F = 0x08
MOV_WALK_DOWN_16F = 0x09
MOV_WALK_LEFT_16F = 0x0A
MOV_WALK_RIGHT_16F = 0x0B
MOV_WALK_UP_8F = 0x0C
MOV_WALK_DOWN_8F = 0x0D
MOV_WALK_LEFT_8F = 0x0E
MOV_WALK_RIGHT_8F = 0x0F
MOV_WALK_UP_4F = 0x10
MOV_WALK_DOWN_4F = 0x11
MOV_WALK_LEFT_4F = 0x12
MOV_WALK_RIGHT_4F = 0x13
MOV_STAY_WALK_UP_8F = 0x20
MOV_STAY_WALK_DOWN_8F = 0x21
MOV_STAY_WALK_LEFT_8F = 0x22
MOV_STAY_WALK_RIGHT_8F = 0x23
MOV_WAIT_4F = 0x3E
MOV_WAIT_8F = 0x3F
MOV_WAIT_16F = 0x41
MOV_EXMARK = 0x4B     # "!" emotion bubble + chime
MOV_QMARK = 0x9F      # "?" emotion bubble
MOV_ELLIPSIS = 0xA1   # "..." emotion bubble
MOV_END = 0xFE

DIR_UP = 0
DIR_DOWN = 1
DIR_LEFT = 2
DIR_RIGHT = 3

CMP_LT = 0
CMP_EQ = 1
CMP_GT = 2
CMP_LE = 3
CMP_GE = 4
CMP_NE = 5

MSGFILE_SCRIPT = 0x0400
SE_TALK_CLICK = 0x0547
SE_POKEDEX_STATIC = 0x0717


# ---------------------------------------------------------------------------
# Mini Symbolic Assembler for Gen 5 Field Scripts
# ---------------------------------------------------------------------------


class ScriptBuilder:
    """Assemble position-exact Gen 5 script subroutines with symbolic labels."""

    def __init__(self) -> None:
        self.buf = bytearray()
        self.labels: dict[str, int] = {}
        # (offset_of_i32_rel, target_label_or_abs_int)
        self._fixups: list[tuple[int, str | int]] = []
        self._move_blocks: list[tuple[str, tuple[tuple[int, int], ...]]] = []
        self._move_labels: dict[tuple[tuple[int, int], ...], str] = {}

    def emit(self, raw: bytes) -> None:
        self.buf.extend(raw)

    def label(self, name: str) -> None:
        if name in self.labels:
            raise ValueError(f"Duplicate script label: {name}")
        self.labels[name] = len(self.buf)

    def nop(self) -> None:
        self.emit(struct.pack("<H", OP_NOP))

    def halt(self) -> None:
        self.emit(struct.pack("<H", OP_HALT))

    def ret(self) -> None:
        self.emit(struct.pack("<H", OP_RETURN))

    def actors_pause(self) -> None:
        self.emit(struct.pack("<H", OP_ACTORS_PAUSE))

    def actors_unpause(self) -> None:
        self.emit(struct.pack("<H", OP_ACTORS_UNPAUSE))

    def finish_all(self) -> None:
        self.emit(struct.pack("<H", OP_FINISH_ALL_EVENTS))

    def last_key_wait(self) -> None:
        self.emit(struct.pack("<H", OP_LAST_KEY_WAIT))

    def face_player(self) -> None:
        self.emit(struct.pack("<H", OP_FACE_PLAYER))

    def se_play(self, se_id: int = SE_TALK_CLICK) -> None:
        self.emit(struct.pack("<HH", OP_SE_PLAY, se_id))

    def se_stop(self) -> None:
        """Ends every sound effect this script started. Some repeat for half a minute otherwise."""
        self.emit(struct.pack("<H", OP_SE_STOP))

    def _flag_operand(self, flag_id: int) -> int:
        # ScriptReadAny dereferences 0x4000..0x7fff as work IDs. Pass RgnV
        # flag numbers through a local so the VM resolves them exactly once.
        if (
            0x4400 <= flag_id <= 0x45FF
            or 0 <= flag_id - UNWRITTEN_SINNOH_HIDDEN_FLAG < UNWRITTEN_SINNOH_HIDDEN_COUNT
        ):
            self.work_set_const(0x801E, flag_id)
            return 0x801E
        return flag_id

    def flag_set(self, flag_id: int) -> None:
        self.emit(struct.pack("<HH", OP_FLAG_SET, self._flag_operand(flag_id)))

    def flag_reset(self, flag_id: int) -> None:
        self.emit(struct.pack("<HH", OP_FLAG_RESET, self._flag_operand(flag_id)))

    def flag_get(self, flag_id: int, dst_var: int = 0x8010) -> None:
        self.emit(struct.pack("<HHH", OP_FLAG_GET, self._flag_operand(flag_id), dst_var))

    def work_cmp_const(self, work_id: int, value: int) -> None:
        self.emit(struct.pack("<HHH", OP_WORK_CMP_CONST, work_id, value))

    def work_set_const(self, work_id: int, value: int) -> None:
        self.emit(struct.pack("<HHH", OP_WORK_SET_CONST, work_id, value))

    def system_msg(self, msg_id: int, pos: int = 2) -> None:
        self.emit(struct.pack("<HHH", OP_SYSTEM_MSG, msg_id, pos))

    def system_msg_close(self) -> None:
        self.emit(struct.pack("<H", OP_SYSTEM_MSG_CLOSE))

    def actor_msg(self, msg_id: int, actor_uid: int, pos: int = 0, frame: int = 0) -> None:
        self.emit(struct.pack("<6H", OP_ACTOR_MSG, MSGFILE_SCRIPT, msg_id, actor_uid, pos, frame))

    def parent_actor_msg(self, msg_id: int, pos: int = 0, frame: int = 0) -> None:
        self.emit(struct.pack("<6H", OP_PARENT_ACTOR_MSG, MSGFILE_SCRIPT, msg_id, 0, pos, frame))

    def actor_msg_close(self) -> None:
        self.emit(struct.pack("<H", OP_ACTOR_MSG_CLOSE))

    def yes_no(self, res_var: int = 0x8020) -> None:
        self.emit(struct.pack("<HH", OP_YES_NO, res_var))

    def actor_new(
        self,
        x: int,
        z: int,
        direction: int,
        actor_uid: int,
        obj_id: int,
        move_code: int = 0,
    ) -> None:
        self.emit(
            struct.pack(
                "<7H",
                OP_ACTOR_NEW,
                x,
                z,
                direction,
                actor_uid,
                obj_id,
                move_code,
            )
        )

    def actor_add(self, actor_uid: int) -> None:
        self.emit(struct.pack("<HH", OP_ACTOR_ADD, actor_uid))

    def actor_delete(self, actor_uid: int) -> None:
        self.emit(struct.pack("<HH", OP_ACTOR_DELETE, actor_uid))

    def actor_set_gpos(self, actor_uid: int, x: int, y: int, z: int, direction: int) -> None:
        self.emit(struct.pack("<HHHHHH", OP_ACTOR_SET_GPOS, actor_uid, x, y, z, direction))

    def player_get_dir(self, dst_var: int = 0x8010) -> None:
        self.emit(struct.pack("<HH", OP_PLAYER_GET_DIR, dst_var))

    def actor_move(self, actor_uid: int, steps: Sequence[tuple[int, int]]) -> None:
        """Queue `OP_ACTOR_CMD_EXEC` (`0x0064`) with 4-byte-aligned movement table."""
        if not steps:
            raise ValueError("Movement sequence must not be empty")
        key = tuple((int(cmd), int(cnt)) for cmd, cnt in steps)
        label = self._move_labels.get(key)
        if label is None:
            label = f"__mov_{len(self._move_blocks)}"
            self._move_labels[key] = label
            self._move_blocks.append((label, key))
        self.emit(struct.pack("<HH", OP_ACTOR_CMD_EXEC, actor_uid))
        self._fixups.append((len(self.buf), label))
        self.emit(struct.pack("<i", 0))

    def actor_move_wait(self) -> None:
        self.emit(struct.pack("<H", OP_ACTOR_CMD_WAIT))

    def list_menu_top_right(
        self,
        res_var: int = 0x8020,
        *,
        x: int = 31,
        y: int = 9,
        cursor: int = 0,
        cancellable: int = 0,
    ) -> None:
        self.emit(struct.pack("<HBBHBH", OP_LIST_MENU_TOP_RIGHT, x, y, cursor, cancellable, res_var))

    def list_menu_add(self, msg_id: int, value: int, desc: int = 0xFFFF) -> None:
        self.emit(struct.pack("<HHHH", OP_LIST_MENU_ADD, msg_id, desc, value))

    def list_menu_show(self) -> None:
        self.emit(struct.pack("<H", OP_LIST_MENU_SHOW))

    def pokemon_party_add(
        self,
        species: int,
        level: int = ACT3_STARTER_LEVEL,
        *,
        form: int = 0,
        res_var: int = 0x8010,
    ) -> None:
        self.emit(struct.pack("<HHHHH", OP_POKEMON_PARTY_ADD, res_var, species, form, level))

    def jump(self, target: str) -> None:
        self.emit(struct.pack("<H", OP_JUMP))
        self._fixups.append((len(self.buf), target))
        self.emit(struct.pack("<i", 0))

    def jump_abs(self, target_off: int) -> None:
        self.emit(struct.pack("<H", OP_JUMP))
        self._fixups.append((len(self.buf), target_off))
        self.emit(struct.pack("<i", 0))

    def jump_if(self, cond: int, target: str) -> None:
        self.emit(struct.pack("<HB", OP_JUMP_IF, cond))
        self._fixups.append((len(self.buf), target))
        self.emit(struct.pack("<i", 0))

    def jump_if_abs(self, cond: int, target_off: int) -> None:
        self.emit(struct.pack("<HB", OP_JUMP_IF, cond))
        self._fixups.append((len(self.buf), target_off))
        self.emit(struct.pack("<i", 0))

    def call(self, target: str) -> None:
        self.emit(struct.pack("<H", OP_CALL))
        self._fixups.append((len(self.buf), target))
        self.emit(struct.pack("<i", 0))

    def finalize(self, base_off: int) -> bytes:
        out = bytearray(self.buf)
        if self._move_blocks:
            if (base_off + len(out)) % 4:
                out.extend(b"\x00" * (4 - ((base_off + len(out)) % 4)))
            for label, steps in self._move_blocks:
                self.labels[label] = len(out)
                for cmd, cnt in steps:
                    out.extend(struct.pack("<HH", cmd, cnt))
                out.extend(struct.pack("<HH", MOV_END, 0))
        for rel_pos, target in self._fixups:
            if isinstance(target, str):
                if target not in self.labels:
                    raise ValueError(f"Undefined script label: {target}")
                target_abs = base_off + self.labels[target]
            else:
                target_abs = target
            rel = target_abs - (base_off + rel_pos + 4)
            struct.pack_into("<i", out, rel_pos, rel)
        if len(out) % 4:
            out.extend(b"\x00" * (4 - (len(out) % 4)))
        return bytes(out)


# ---------------------------------------------------------------------------
# Low-level Gen 5 Script & Entity Helpers
# ---------------------------------------------------------------------------


def parse_entity_table(blob: bytes) -> dict:
    """Parse a Gen 5 `a/1/2/6` zone entity table and verify its `body_sz` invariant."""
    if len(blob) < 8:
        raise ValueError(f"Entity blob too short ({len(blob)} bytes)")
    body_sz, bg_cnt, ow_cnt, wp_cnt, tr_cnt = struct.unpack_from("<IBBBB", blob, 0)
    expected_body = 4 + bg_cnt * BG_SIZE + ow_cnt * NPC_SIZE + wp_cnt * WARP_SIZE + tr_cnt * TRIGGER_SIZE
    if body_sz != expected_body:
        raise ValueError(
            f"Entity body_sz mismatch: header={body_sz}, calculated={expected_body} "
            f"(bg={bg_cnt}, ow={ow_cnt}, wp={wp_cnt}, tr={tr_cnt})"
        )
    if 4 + body_sz > len(blob):
        raise ValueError(f"Entity blob truncated: len={len(blob)} < 4 + body_sz={4 + body_sz}")

    off = 8
    bgs = [blob[off + i * BG_SIZE : off + (i + 1) * BG_SIZE] for i in range(bg_cnt)]
    off += bg_cnt * BG_SIZE
    npcs = [blob[off + i * NPC_SIZE : off + (i + 1) * NPC_SIZE] for i in range(ow_cnt)]
    off += ow_cnt * NPC_SIZE
    warps = [blob[off + i * WARP_SIZE : off + (i + 1) * WARP_SIZE] for i in range(wp_cnt)]
    off += wp_cnt * WARP_SIZE
    triggers = [blob[off + i * TRIGGER_SIZE : off + (i + 1) * TRIGGER_SIZE] for i in range(tr_cnt)]
    off += tr_cnt * TRIGGER_SIZE
    trailer = blob[off:]
    return {
        "bgs": bgs,
        "npcs": npcs,
        "warps": warps,
        "triggers": triggers,
        "trailer": trailer,
    }


def build_entity_table(parsed: dict) -> bytes:
    """Serialize a parsed Gen 5 `a/1/2/6` entity table with an exact `body_sz` header."""
    bgs: list[bytes] = parsed["bgs"]
    npcs: list[bytes] = parsed["npcs"]
    warps: list[bytes] = parsed["warps"]
    triggers: list[bytes] = parsed["triggers"]
    trailer: bytes = parsed["trailer"]
    body_sz = (
        4
        + len(bgs) * BG_SIZE
        + len(npcs) * NPC_SIZE
        + len(warps) * WARP_SIZE
        + len(triggers) * TRIGGER_SIZE
    )
    hdr = struct.pack("<IBBBB", body_sz, len(bgs), len(npcs), len(warps), len(triggers))
    return hdr + b"".join(bgs) + b"".join(npcs) + b"".join(warps) + b"".join(triggers) + trailer


def make_npc_record(
    *,
    uid: int,
    obj_id: int,
    scr_id: int,
    x: int,
    z: int,
    flag: int = 0,
    direction: int = 1,
    y_fx: int = 0,
    move_code: int = 0,
    area_w: int = 0,
    area_h: int = 0,
) -> bytes:
    """Build a 36-byte Gen 5 NPC entity record matching `a/1/2/6`."""
    rec = struct.pack(
        "<12HIHHi",
        uid,
        obj_id,
        move_code,  # 0=NONE, 5=WALK_RANDOM_LEFT_RIGHT, etc.
        0,          # event_type = NORMAL
        flag,
        scr_id,
        direction,
        0, 0, 0,    # userParam0..2
        area_w, area_h,
        0,          # isRail = FALSE
        x,
        z,
        y_fx,
    )
    assert len(rec) == NPC_SIZE
    return rec


def append_npc_to_entity_table(blob: bytes, npc_rec: bytes) -> bytes:
    """Append a new NPC record to an entity table, failing closed on duplicate UID."""
    if len(npc_rec) != NPC_SIZE:
        raise ValueError(f"NPC record must be {NPC_SIZE} bytes, got {len(npc_rec)}")
    parsed = parse_entity_table(blob)
    new_uid = struct.unpack_from("<H", npc_rec, 0)[0]
    present = {struct.unpack_from("<H", rec, 0)[0] for rec in parsed["npcs"]}
    if new_uid in present:
        raise ValueError(f"NPC UID {new_uid} already exists in entity table")
    parsed["npcs"].append(npc_rec)
    return build_entity_table(parsed)


def make_trigger_record(
    *,
    scr_id: int,
    expected_val: int,
    work_id: int,
    x: int,
    z: int,
    width: int = 1,
    height: int = 1,
    y_px: int = 0,
) -> bytes:
    """Build a 22-byte Gen 5 `a/1/2/6` `ZoneTrigger` record."""
    rec = struct.pack(
        "<11H",
        scr_id,
        expected_val,
        work_id,
        0,
        0,
        x,
        z,
        width,
        height,
        y_px,
        0,
    )
    assert len(rec) == TRIGGER_SIZE
    return rec


def append_trigger_to_entity_table(blob: bytes, trg_rec: bytes) -> bytes:
    """Append a 22-byte trigger record to an entity table, preserving all other sections."""
    if len(trg_rec) != TRIGGER_SIZE:
        raise ValueError(f"Trigger record must be {TRIGGER_SIZE} bytes, got {len(trg_rec)}")
    parsed = parse_entity_table(blob)
    parsed["triggers"].append(trg_rec)
    return build_entity_table(parsed)


def _append_script_entry_with_builder(
    script_blob: bytes,
    build_body: Callable[[ScriptBuilder], None],
    *,
    builder_cls: type[ScriptBuilder] = ScriptBuilder,
) -> tuple[bytes, int, int]:
    """Append a new 1-based script entry, translating existing body +4 bytes."""
    existing = script_entries(script_blob)
    n = len(existing)
    hdr_end = n * 4
    if hdr_end + 2 > len(script_blob) or struct.unpack_from("<H", script_blob, hdr_end)[0] != 0xFD13:
        raise ValueError(f"Expected 0xFD13 sentinel at 0x{hdr_end:04X} after {n} script entries")
    new_hdr = bytearray()
    for idx in range(n):
        old_rel = struct.unpack_from("<I", script_blob, idx * 4)[0]
        new_hdr.extend(struct.pack("<I", old_rel + 4))
    new_slot_pos = len(new_hdr)
    new_hdr.extend(struct.pack("<I", 0))
    buf = bytearray(new_hdr)
    buf.extend(script_blob[hdr_end:])
    routine_off = _align4(buf)
    sb = builder_cls()
    build_body(sb)
    buf.extend(sb.finalize(routine_off))
    struct.pack_into("<I", buf, new_slot_pos, routine_off - (new_slot_pos + 4))
    return bytes(buf), n + 1, routine_off


def filter_entity_table(
    blob: bytes,
    *,
    remove_npc_uids: Iterable[int] = (),
    remove_trigger_indices: Iterable[int] = (),
    strict: bool = True,
) -> tuple[bytes, int, int]:
    """Remove NPCs by `uid` and triggers by 0-based index while keeping warps/BG/trailer intact."""
    parsed = parse_entity_table(blob)
    rm_uids = set(remove_npc_uids)
    rm_trgs = set(remove_trigger_indices)

    present_uids = {struct.unpack_from("<H", rec, 0)[0] for rec in parsed["npcs"]}
    if strict:
        missing_uids = rm_uids - present_uids
        if missing_uids:
            raise ValueError(f"Expected NPC UIDs not present in entity table: {sorted(missing_uids)}")
        bad_trgs = [idx for idx in rm_trgs if not (0 <= idx < len(parsed["triggers"]))]
        if bad_trgs:
            raise ValueError(f"Trigger index out of bounds ({len(parsed['triggers'])} triggers): {bad_trgs}")

    kept_npcs = [rec for rec in parsed["npcs"] if struct.unpack_from("<H", rec, 0)[0] not in rm_uids]
    kept_trgs = [rec for idx, rec in enumerate(parsed["triggers"]) if idx not in rm_trgs]
    removed_npcs = len(parsed["npcs"]) - len(kept_npcs)
    removed_trgs = len(parsed["triggers"]) - len(kept_trgs)

    parsed["npcs"] = kept_npcs
    parsed["triggers"] = kept_trgs
    return build_entity_table(parsed), removed_npcs, removed_trgs


def halt_script_entries(script: bytes, entry_numbers_1based: Iterable[int]) -> bytes:
    """Replace the first 2 bytes of each 1-based script entry with `VMHalt` (`0x0002`)."""
    data = bytearray(script)
    for num in entry_numbers_1based:
        if num < 1:
            raise ValueError(f"Script entry numbers are 1-based, got {num}")
        off = entry_offset(data, num - 1)
        struct.pack_into("<H", data, off, OP_HALT)
    return bytes(data)


def _set_entry_offset(buf: bytearray, entry_1based: int, target_off: int) -> None:
    """Redirect a 1-based script entry header slot to `target_off` without shifting other entries."""
    idx = entry_1based - 1
    header_off = idx * 4
    struct.pack_into("<i", buf, header_off, target_off - (header_off + 4))


def _expect_bytes(buf: bytes | bytearray, off: int, expected: bytes, label: str) -> None:
    actual = bytes(buf[off : off + len(expected)])
    if actual != expected:
        raise ValueError(
            f"{label} @0x{off:04X}: expected {expected.hex()}, got {actual.hex()}"
        )


def _patch_jump(buf: bytearray, at: int, expected: bytes, target: int, label: str) -> None:
    _expect_bytes(buf, at, expected, label)
    if not (0 <= target < len(buf)):
        raise ValueError(f"{label}: jump target 0x{target:04X} outside script len 0x{len(buf):04X}")
    struct.pack_into("<Hi", buf, at, OP_JUMP, target - (at + 6))


def _text_entry_count(raw_text_bank: bytes) -> int:
    sec_cnt, str_cnt, _, _, sec_off = struct.unpack_from("<HHIII", raw_text_bank, 0)
    if sec_cnt != 1 or sec_off != 16:
        raise ValueError(f"Unexpected Gen 5 text header: sec_cnt={sec_cnt}, sec_off={sec_off}")
    return str_cnt


def _append_texts(raw_text_bank: bytes, texts: Sequence[str]) -> tuple[bytes, list[int]]:
    base = _text_entry_count(raw_text_bank)
    ids = [base + i for i in range(len(texts))]
    patched = patch_gen5_dialogue_table(raw_text_bank, dict(zip(ids, texts, strict=True)))
    return patched, ids


def _align4(buf: bytearray) -> int:
    if len(buf) % 4:
        buf.extend(b"\x00" * (4 - (len(buf) % 4)))
    return len(buf)


def _install_entry_trampoline(
    buf: bytearray,
    entry_num_1based: int,
    expected_prefix: bytes,
    build_body: Callable[[ScriptBuilder, str], None],
    label: str,
    *,
    builder_cls: type[ScriptBuilder] = ScriptBuilder,
) -> int:
    """Hook the start of a 1-based script entry with a zero-shift `VMJump` trampoline.

    Verifies `expected_prefix` (length >= 6, even), appends the assembled routine plus
    a `fallback` label that replays `expected_prefix` and jumps back to `entry_off + len`,
    and patches `entry_off` in place without shifting any existing offsets or headers.
    """
    if len(expected_prefix) < 6 or (len(expected_prefix) % 2) != 0:
        raise ValueError(f"{label}: expected_prefix must be >= 6 and even, got {len(expected_prefix)}")
    entry_off = entry_offset(buf, entry_num_1based - 1)
    _expect_bytes(buf, entry_off, expected_prefix, label)

    routine_off = _align4(buf)
    sb = builder_cls()
    build_body(sb, "fallback")
    sb.label("fallback")
    sb.emit(expected_prefix)
    sb.jump_abs(entry_off + len(expected_prefix))
    buf.extend(sb.finalize(routine_off))

    struct.pack_into("<Hi", buf, entry_off, OP_JUMP, routine_off - (entry_off + 6))
    for pad_off in range(entry_off + 6, entry_off + len(expected_prefix), 2):
        struct.pack_into("<H", buf, pad_off, OP_NOP)
    return routine_off


# ---------------------------------------------------------------------------
# Patch 1: Accumula Town Act I Truth/Ideals + Return #2 final answer
#          (BW1 z=397, scr=794, init=795, txt=436)
# ---------------------------------------------------------------------------



def _append_script_entry(script_blob: bytes, build_body) -> tuple[bytes, int, int]:
    """Append a new 1-based entry to a Gen 5 script file, translating existing header offsets by +4."""
    existing = script_entries(script_blob)
    n = len(existing)
    hdr_end = n * 4
    if hdr_end + 2 > len(script_blob) or struct.unpack_from("<H", script_blob, hdr_end)[0] != 0xFD13:
        raise ValueError(f"Expected 0xFD13 sentinel at 0x{hdr_end:04X} after {n} script entries")
    new_hdr = bytearray()
    for idx in range(n):
        old_rel = struct.unpack_from("<I", script_blob, idx * 4)[0]
        new_hdr.extend(struct.pack("<I", old_rel + 4))
    new_slot_pos = len(new_hdr)
    new_hdr.extend(struct.pack("<I", 0))
    buf = bytearray(new_hdr)
    buf.extend(script_blob[hdr_end:])
    routine_off = _align4(buf)
    sb = ScriptBuilder()
    build_body(sb)
    buf.extend(sb.finalize(routine_off))
    struct.pack_into("<I", buf, new_slot_pos, routine_off - (new_slot_pos + 4))
    return bytes(buf), n + 1, routine_off


CELEBI_GIFT_MESSAGES = (
    "Celebi joined your party!",
    "Celebi was sent to your PC!",
    "Your party and PC are full.\nMake room, then visit the shrine\nin Ilex Forest for Celebi.",
)


def _give_celebi(sb, messages: list[int], already_claimed: str) -> None:
    from tools.unwritten import placements

    party, pc, full = messages
    gift = placements.load()['ending_gift']
    flag = int(gift['flag'], 16)
    sid = placements.species(gift['species'])
    sb.flag_get(flag)
    sb.work_cmp_const(0x8010, 0)
    sb.jump_if(CMP_NE, already_claimed)
    sb.pokemon_party_add(sid, gift['level'])
    sb.work_cmp_const(0x8010, 0)
    sb.jump_if(CMP_NE, "celebi_party")
    sb.emit(struct.pack("<5H", OP_POKEMON_BOX_ADD, 0x8010, sid, 0, gift['level']))
    sb.work_cmp_const(0x8010, 0)
    sb.jump_if(CMP_NE, "celebi_pc")
    sb.system_msg(full)
    sb.jump("celebi_close")
    for label, msg in (("celebi_party", party), ("celebi_pc", pc)):
        sb.label(label)
        sb.flag_set(flag)
        sb.pokemon_cry(sid, wait=True)
        sb.system_msg(msg)
        sb.jump("celebi_close")
    sb.label("celebi_close")
    sb.last_key_wait()
    sb.system_msg_close()


def patch_accumula_ideology_choice(scr_794: bytes, txt_436: bytes) -> tuple[bytes, bytes, dict]:
    """Patch BW1 Accumula Town (`scr=794`, `txt=436`) for both Act I and Return #2.

    1. Act I (`@0x0D0F`): hooks N's post-battle `ActorMessage(1024, 29, 11, 0, 0)` with
       a fixed-size `VMCall` + 3× `VMNop` appending the Truth/Ideals choice writing
       `1` or `2` into `UNWRITTEN_BW1_WORK_IDEOLOGY` (`0x41F0`).
    2. Return #2 (`scr=12 @0x0553` auto-triggered by `init=795` + `scr=11 @0x053F`
       plaza sign fallback): when `UNWRITTEN_WORK_CAMPAIGN_STAGE (0x51F0) == 5`, plays N's
       Return #2 confrontation. Preserve the original dragon choice. The answer
       goes to 0x51F1 and immediately starts the ending.
    """
    expected_battle = struct.pack("<HHHH", 0x0085, 64, 0, 0)
    expected_post_msg = struct.pack("<6H", OP_ACTOR_MSG, MSGFILE_SCRIPT, 29, BW1_ACCUMULA_N_ACTOR, 0, 0)
    expected_close = struct.pack("<H", OP_ACTOR_MSG_CLOSE)

    _expect_bytes(scr_794, BW1_ACCUMULA_BATTLE_OFF, expected_battle, "BW1 scr=794 N battle")
    _expect_bytes(scr_794, BW1_ACCUMULA_POST_MSG_OFF, expected_post_msg, "BW1 scr=794 post-battle msg")
    _expect_bytes(scr_794, BW1_ACCUMULA_POST_MSG_OFF + 12, expected_close, "BW1 scr=794 post-battle close")

    new_txt, appended = _append_texts(
        txt_436,
        (
            ACCUMULA_QUESTION_TEXT,
            ACCUMULA_CHOICE_TRUTH,
            ACCUMULA_CHOICE_IDEALS,
            ACCUMULA_REPLY_TRUTH,
            ACCUMULA_REPLY_IDEALS,
            ACCUMULA_RETURN2_ARRIVAL_TEXT,
            ACCUMULA_RETURN2_CHALLENGE_TEXT,
            ACCUMULA_RETURN2_OPT_TRUTH,
            ACCUMULA_RETURN2_OPT_IDEALS,
            ACCUMULA_RETURN2_REASK,
            ACCUMULA_RETURN2_CONFUSED,
        ),
    )
    (
        msg_question,
        msg_truth,
        msg_ideals,
        msg_reply_truth,
        msg_reply_ideals,
        msg_r2_arrival,
        msg_r2_challenge,
        msg_r2_truth,
        msg_r2_ideals,
        msg_r2_reask,
        msg_r2_confused,
    ) = appended

    data = bytearray(scr_794)
    routine_off = _align4(data)

    # --- Act I Truth / Ideals subroutine (called from 0x0D0F) ---
    sb_act1 = ScriptBuilder()
    sb_act1.emit(expected_post_msg)
    sb_act1.actor_msg_close()
    sb_act1.actor_move(BW1_ACCUMULA_N_ACTOR, ((MOV_WAIT_16F, 1), (MOV_ELLIPSIS, 1)))
    sb_act1.actor_move_wait()
    sb_act1.actor_msg(msg_question, BW1_ACCUMULA_N_ACTOR)
    sb_act1.list_menu_top_right(0x8020)
    sb_act1.list_menu_add(msg_truth, IDEOLOGY_TRUTH)
    sb_act1.list_menu_add(msg_ideals, IDEOLOGY_IDEALS)
    sb_act1.list_menu_show()
    # Keep N's speech balloon open into his reply (matches vanilla BW1 scr=128
    # txt[4] -> YesNo -> txt[5]/txt[6] with no intermediate ActorMsgClose).
    sb_act1.work_cmp_const(0x8020, IDEOLOGY_IDEALS)
    sb_act1.jump_if(CMP_EQ, "ideals")
    sb_act1.work_set_const(UNWRITTEN_BW1_WORK_IDEOLOGY, IDEOLOGY_TRUTH)
    sb_act1.actor_msg(msg_reply_truth, BW1_ACCUMULA_N_ACTOR)
    sb_act1.jump("act1_ret")
    sb_act1.label("ideals")
    sb_act1.work_set_const(UNWRITTEN_BW1_WORK_IDEOLOGY, IDEOLOGY_IDEALS)
    sb_act1.actor_msg(msg_reply_ideals, BW1_ACCUMULA_N_ACTOR)
    sb_act1.label("act1_ret")
    sb_act1.last_key_wait()
    sb_act1.ret()
    sub_act1 = sb_act1.finalize(routine_off)
    data.extend(sub_act1)

    call_rel = routine_off - (BW1_ACCUMULA_POST_MSG_OFF + 6)
    struct.pack_into("<HiHHH", data, BW1_ACCUMULA_POST_MSG_OFF, OP_CALL, call_rel, OP_NOP, OP_NOP, OP_NOP)

    # --- Return #2 final answer routine (wired to scr=12 & scr=11 when stage==5) ---
    r2_off = None
    entries = script_entries(bytes(data))
    if len(entries) >= 12:
        scr12_off = entry_offset(data, 11)
        expected_scr12 = bytes.fromhex("2e0030002f000200")
        _expect_bytes(data, scr12_off, expected_scr12, "BW1 scr=794 entry 12 Return #2 slot")

        r2_off = _align4(data)
        from tools.story.cinematic_director import (
            CinematicScriptBuilder,
            face_cmd,
        )

        sb_r2 = CinematicScriptBuilder()
        sb_r2.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_RETURN1_CLEARED)
        sb_r2.jump_if(CMP_NE, "r2_exit")
        sb_r2.actors_pause()
        # The spectators have dispersed before N asks his question.
        for rally_flag in (0x0208, 0x0209, 0x020A, 0x020B, 0x020D, 0x027D):
            sb_r2.flag_set(rally_flag)
        # Exact Act I S1-02 Accumula Plaza framing & positions (no custom camera zoom):
        # Hilbert at (786, 658) facing UP, Cheren (uid=10) at (785, 658) facing UP,
        # and N (uid=11) at (786, 657) facing DOWN (also placed pre-fade by Type 3/4 init).
        sb_r2.actor_set_gpos(BW1_ACCUMULA_N_ACTOR, 786, 0, 657, DIR_DOWN)
        sb_r2.actor_set_gpos(BW1_ACCUMULA_CHEREN_ACTOR, 785, 0, 658, DIR_UP)
        sb_r2.choreograph({
            BW1_ACCUMULA_N_ACTOR: (face_cmd(DIR_DOWN),),
            BW1_ACCUMULA_CHEREN_ACTOR: (face_cmd(DIR_UP),),
            ACTOR_UID_PLAYER: (face_cmd(DIR_UP),),
        })
        sb_r2.actor_msg(msg_r2_arrival, BW1_ACCUMULA_N_ACTOR)
        sb_r2.last_key_wait()
        for prompt in (msg_r2_challenge, msg_r2_reask, msg_r2_confused):
            sb_r2.actor_msg(prompt, BW1_ACCUMULA_N_ACTOR)
            sb_r2.list_menu_top_right(0x8020, y=8, cancellable=1)
            sb_r2.list_menu_add(msg_r2_truth, IDEOLOGY_TRUTH)
            sb_r2.list_menu_add(msg_r2_ideals, IDEOLOGY_IDEALS)
            sb_r2.list_menu_show()
            sb_r2.actor_msg_close()
            for answer in (IDEOLOGY_TRUTH, IDEOLOGY_IDEALS):
                sb_r2.work_cmp_const(0x8020, answer)
                sb_r2.jump_if(CMP_EQ, f"answer_{answer}")
            # Only cancelling the menu reaches the next prompt.
        for answer in (IDEOLOGY_NEGATED, IDEOLOGY_TRUTH, IDEOLOGY_IDEALS):
            sb_r2.label(f"answer_{answer}")
            sb_r2.work_set_const(UNWRITTEN_WORK_IDEOLOGY_CHOICE, answer)
            sb_r2.jump("end_game")
        sb_r2.label("end_game")
        for flag in (0x020C, 0x0210):
            sb_r2.flag_set(flag)
        sb_r2.work_set_const(UNWRITTEN_WORK_STORY_ACTION, ACTION_RETURN2_TRUE_ENDING)
        sb_r2.label("r2_exit")
        sb_r2.finish_all()
        sb_r2.actors_unpause()
        sb_r2.halt()
        data.extend(sb_r2.finalize(r2_off))

        struct.pack_into("<HiH", data, scr12_off, OP_JUMP, r2_off - (scr12_off + 6), OP_NOP)

        # Also hook Plaza Sign (`scr=11 @0x053F`) as an interactive fallback during stage 5.
        def _plaza_sign_body(sb: ScriptBuilder, fallback: str) -> None:
            sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_RETURN1_CLEARED)
            sb.jump_if(CMP_NE, fallback)
            sb.jump_abs(r2_off)

        _install_entry_trampoline(
            data,
            11,
            bytes.fromhex("2e00a6004705"),
            _plaza_sign_body,
            "BW1 scr=794 entry 11 plaza sign Return #2 fallback",
        )

    pos_scr_id = None
    if r2_off is not None:
        # Append pre-fade Type 3/4 init script so N (786, 657 DOWN) and Cheren (785, 658 UP)
        # are already standing in exact Act I S1-02 positions on frame 1 before fade-in.
        def _r2_pos_init(sb_pos: ScriptBuilder) -> None:
            sb_pos.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_RETURN1_CLEARED)
            sb_pos.jump_if(CMP_NE, "pos_done")
            sb_pos.actor_set_gpos(BW1_ACCUMULA_N_ACTOR, 786, 0, 657, DIR_DOWN)
            sb_pos.actor_set_gpos(BW1_ACCUMULA_CHEREN_ACTOR, 785, 0, 658, DIR_UP)
            sb_pos.label("pos_done")
            sb_pos.halt()

        patched_bytes, pos_scr_id, _pos_off = _append_script_entry(bytes(data), _r2_pos_init)
        data = bytearray(patched_bytes)

    entries = script_entries(bytes(data))
    shift = 4 if pos_scr_id is not None else 0
    return bytes(data), new_txt, {
        "script_id": BW1_ACCUMULA_SCR,
        "text_bank": BW1_ACCUMULA_TXT,
        "work_ideology": f"0x{UNWRITTEN_BW1_WORK_IDEOLOGY:04X}",
        "hook_offset": f"0x{BW1_ACCUMULA_POST_MSG_OFF + shift:04X}",
        "routine_offset": f"0x{routine_off + shift:04X}",
        "routine_bytes": len(sub_act1),
        "return2_offset": f"0x{r2_off + shift:04X}" if r2_off is not None else None,
        "return2_pos_script": pos_scr_id,
        "appended_msgs": appended[:5],
        "return2_msgs": appended[5:],
        "entries": len(entries),
    }


def patch_accumula_return2_init(init_795: bytes, *, pos_scr_id: int | None = None) -> tuple[bytes, dict]:
    """Add `work 0x51F0 == 5 -> scr=12` (and optional pre-fade Type 3/4 actor positioning) to `init=795`."""
    expected = bytes.fromhex("01000200000000007a4001000d000000")
    if init_795 != expected:
        raise ValueError(f"Unexpected BW1 Accumula init=795 bytes: {init_795.hex()}")
    scene_table = (
        expected[8:-2]
        + struct.pack("<HHH", UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_RETURN1_CLEARED, 12)
        + struct.pack("<H", 0)
    )
    if pos_scr_id is not None:
        header = (
            struct.pack("<HI", 1, 14)               # Type 1 scene-change table starts at byte 6 + 14 = 20
            + struct.pack("<HHH", 3, pos_scr_id, 0) # Type 3 new zone load (pre-fade)
            + struct.pack("<HHH", 4, pos_scr_id, 0) # Type 4 zone reload (pre-fade)
            + struct.pack("<H", 0)
        )
    else:
        header = expected[:8]
    patched = header + scene_table
    return patched, {
        "init_script_id": BW1_ACCUMULA_INIT_SCR,
        "trigger_work": f"0x{UNWRITTEN_WORK_CAMPAIGN_STAGE:04X}",
        "trigger_val": STAGE_ACT3_RETURN1_CLEARED,
        "trigger_script": 12,
        "pos_script": pos_scr_id,
    }


def patch_accumula_return2_entity_trailer(ent_397: bytes, *, pos_scr_id: int | None = None) -> tuple[bytes, dict]:
    """Patch BW1 Accumula's embedded init-script trailer inside `a/1/2/6[1293]` (`ent=397`).

    `FieldScript_CheckSceneChangeEvent` reads `GetZoneInitScriptPointer(eventData)` from
    the zone entity trailer after `4 + body_sz`, NOT `a/0/5/6[2651]`, so both must match.
    """
    if len(ent_397) < 8:
        raise ValueError("Truncated BW1 Accumula entity table")
    body_sz = struct.unpack_from("<I", ent_397, 0)[0]
    trailer_off = 4 + body_sz
    trailer = ent_397[trailer_off:]
    patched_trailer, info = patch_accumula_return2_init(trailer, pos_scr_id=pos_scr_id)
    info["entity_id"] = BW1_ACCUMULA_ENT
    info["trailer_offset"] = trailer_off
    return ent_397[:trailer_off] + patched_trailer, info


# ---------------------------------------------------------------------------
# Patch 2: Act I & Act II Surgical Foreshadowing (F02, F03, F05, F06)
# ---------------------------------------------------------------------------


def patch_foreshadowing_dialogue(
    vol2_texts: list[bytes],
    bw1_texts: list[bytes],
    vol2_scripts: list[bytes] | None = None,
) -> dict:
    """Apply surgical foreshadowing beats across Act I and Act II, including Order 2 Cheren paradox."""
    patches = [
        ("F03_Nimbasa_N", "bw1", BW1_NIMBASA_FERRIS_TXT, 7, BW1_NIMBASA_N_FORESHADOW),
        ("F02_Mistralton_N", "bw1", BW1_MISTRALTON_TXT, 27, BW1_MISTRALTON_N_FORESHADOW),
        ("F05_Aspertia_Cheren", "bw2", BW2_ASPERTIA_GYM_TXT, 11, BW2_ASPERTIA_CHEREN_FORESHADOW),
        ("F06_Route4_Colress", "bw2", BW2_ROUTE4_TXT, 9, BW2_ROUTE4_COLRESS_FORESHADOW),
        ("F06_Route4_W2_Colress", "bw2", BW2_ROUTE4_W2_TXT, 9, BW2_ROUTE4_COLRESS_FORESHADOW),
    ]
    applied = []
    for beat, era, bank_id, msg_id, text in patches:
        banks = bw1_texts if era == "bw1" else vol2_texts
        if bank_id >= len(banks) or not banks[bank_id]:
            raise ValueError(f"Foreshadowing target missing: {beat} ({era} txt={bank_id})")
        if msg_id >= _text_entry_count(banks[bank_id]):
            raise ValueError(f"Foreshadowing msg_id {msg_id} out of bounds for {era} txt={bank_id}")
        banks[bank_id] = patch_gen5_dialogue_table(banks[bank_id], {msg_id: text})
        applied.append({"beat": beat, "era": era, "text_bank": bank_id, "msg_id": msg_id})

    # Append Order 2 Dragon Paradox variant for Cheren in Aspertia Gym (`txt=171`, `scr=978 @0x02F7`).
    vol2_texts[BW2_ASPERTIA_GYM_TXT], (msg_paradox,) = _append_texts(
        vol2_texts[BW2_ASPERTIA_GYM_TXT],
        (BW2_ASPERTIA_CHEREN_PARADOX_TEXT,),
    )
    paradox_routine_off = None
    if (
        vol2_scripts is not None
        and BW2_ASPERTIA_GYM_SCR < len(vol2_scripts)
        and vol2_scripts[BW2_ASPERTIA_GYM_SCR]
    ):
        scr_data = bytearray(vol2_scripts[BW2_ASPERTIA_GYM_SCR])
        expected_msg11 = struct.pack("<6H", OP_ACTOR_MSG, MSGFILE_SCRIPT, 11, 0, 0, 0)
        _expect_bytes(
            scr_data,
            BW2_ASPERTIA_GYM_MSG11_OFF,
            expected_msg11,
            "Aspertia Gym scr=978 Cheren txt[11] ActorMsg",
        )
        paradox_routine_off = _align4(scr_data)
        sb_px = ScriptBuilder()
        sb_px.work_cmp_const(UNWRITTEN_WORK_DRAGON_PARADOX, 1)
        sb_px.jump_if(CMP_EQ, "cheren_paradox")
        sb_px.actor_msg(11, 0)
        sb_px.ret()
        sb_px.label("cheren_paradox")
        sb_px.actor_msg(msg_paradox, 0)
        sb_px.ret()
        scr_data.extend(sb_px.finalize(paradox_routine_off))
        call_rel = paradox_routine_off - (BW2_ASPERTIA_GYM_MSG11_OFF + 6)
        struct.pack_into(
            "<HiHHH",
            scr_data,
            BW2_ASPERTIA_GYM_MSG11_OFF,
            OP_CALL,
            call_rel,
            OP_NOP,
            OP_NOP,
            OP_NOP,
        )
        vol2_scripts[BW2_ASPERTIA_GYM_SCR] = bytes(scr_data)

    return {
        "beats_patched": len(applied),
        "beats": applied,
        "aspertia_paradox_msg_id": msg_paradox,
        "aspertia_paradox_routine_offset": f"0x{paradox_routine_off:04X}" if paradox_routine_off is not None else None,
    }


# ---------------------------------------------------------------------------
# Patch 3: Act III Aspertia Wake-Up & Bianca Pokédex Authentication
#          (BW2 z=428 scr=856/txt=173 + BW2 z=427 scr=854/txt=169)
# ---------------------------------------------------------------------------


def patch_aspertia_act3_house(
    scr_856: bytes,
    txt_173: bytes,
    ent_167: bytes | None = None,
) -> tuple[bytes, bytes, dict]:
    """Hook Mom (`scr=4`) in Aspertia Player's House (`z=428`) for Act III wake-up."""
    new_txt, (msg_mom_wakeup, msg_dex_glitch) = _append_texts(
        txt_173,
        (ASPERTIA_MOM_WAKEUP_TEXT, ASPERTIA_POKEDEX_GLITCH_TEXT),
    )

    data = bytearray(scr_856)

    from tools.story.cinematic_director import (
        SHOT_CLOSEUP,
        CinematicScriptBuilder,
        face_cmd,
    )

    def _emit_mom_scene(sb: CinematicScriptBuilder) -> None:
        sb.actors_pause()
        sb.se_play()
        sb.stage_player(4, 6, DIR_UP, speed=8, axis=0)
        sb.camera_take_control()
        sb.camera_pan(4.5, 5.5, frames=18, distance=SHOT_CLOSEUP)
        sb.actor_move(0, (face_cmd(DIR_DOWN, step_in_place=True), (MOV_EXMARK, 1)))
        sb.actor_move_wait()
        sb.sleep(8)
        sb.actor_msg(msg_mom_wakeup, 0)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(ACTOR_UID_PLAYER, (face_cmd(DIR_DOWN), (MOV_ELLIPSIS, 1)))
        sb.actor_move_wait()
        sb.sleep(10)
        sb.system_msg(msg_dex_glitch)
        sb.last_key_wait()
        sb.system_msg_close()
        sb.camera_release(18)
        sb.flag_set(UNWRITTEN_FLAG_MOM_WAKEUP_SEEN)
        sb.flag_set(FLAG_HIDE_ASPERTIA_BIANCA)
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_ACT3_BIANCA)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    def _mom_body(sb: CinematicScriptBuilder, fallback: str) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, fallback)
        sb.flag_get(UNWRITTEN_FLAG_ACT3_OPENING_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, fallback)
        _emit_mom_scene(sb)

    routine_off = _install_entry_trampoline(
        data,
        4,
        bytes.fromhex("2e0010006009"),
        _mom_body,
        "Aspertia House scr=856 Mom entry 4",
        builder_cls=CinematicScriptBuilder,
    )
    patched_scr = bytes(data)
    info: dict = {
        "script_id": ASPERTIA_HOUSE_SCR,
        "text_bank": ASPERTIA_HOUSE_TXT,
        "flag_done": f"0x{UNWRITTEN_FLAG_ACT3_OPENING_DONE:04X}",
        "routine_offset": f"0x{routine_off:04X}",
        "appended_msgs": [msg_mom_wakeup, msg_dex_glitch],
    }
    # Bianca waits at the overlook in Act III, however Act II's flags were left.
    def _hide_house_bianca(sb: ScriptBuilder) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "bianca_done")
        sb.flag_set(FLAG_HIDE_HOUSE_BIANCA)
        sb.label("bianca_done")

    patched_scr = _prepend_to_entry(patched_scr, 1, _hide_house_bianca)
    if ent_167 is not None:
        def _doorway_body(sb: CinematicScriptBuilder) -> None:
            sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
            sb.jump_if(CMP_NE, "door_done")
            sb.flag_get(UNWRITTEN_FLAG_MOM_WAKEUP_SEEN, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_EQ, "door_done")
            sb.flag_get(UNWRITTEN_FLAG_ACT3_OPENING_DONE, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_EQ, "door_done")
            _emit_mom_scene(sb)
            sb.label("door_done")
            sb.halt()

        patched_scr, door_scr_id, door_off = _append_script_entry_with_builder(
            patched_scr,
            _doorway_body,
            builder_cls=CinematicScriptBuilder,
        )
        # Front door WARP[0] is at (4, 10) 3x1; auto-trigger at (4, 9) 3x1 intercepts before exit.
        info["patched_entity"] = append_trigger_to_entity_table(
            ent_167,
            make_trigger_record(
                scr_id=door_scr_id,
                expected_val=STAGE_ACT3_JOHTO,
                work_id=UNWRITTEN_WORK_CAMPAIGN_STAGE,
                x=4,
                z=9,
                width=3,
                height=1,
            ),
        )
        info["doorway_scr_id"] = door_scr_id
        info["doorway_offset"] = f"0x{door_off:04X}"
    info["entries"] = len(script_entries(patched_scr))
    return patched_scr, new_txt, info


def patch_aspertia_act3_city(
    scr_854: bytes,
    txt_169: bytes,
    ent_163: bytes | None = None,
) -> tuple[bytes, bytes, dict]:
    """Hook Aspertia City (`z=427`) init (`scr=34`) & Bianca (`scr=9`) for Act III opening.

    - Init `scr=34`: hides vanilla Mom `NPC[1]` (`0x02E7`) and shows dedicated Act III
      Bianca (`uid=15`, `obj=249`, `0x3E25`) while `stage == 3` and `0x3E20` is unset;
      otherwise keeps `0x3E25` set so Act II stays completely untouched.
    - Bianca `scr=9`: authenticates Hilbert's Pokédex, offers a Lv 5 fresh-start
      partner (`Grookey` 985, `Fennekin` 812, or `Popplio` 982) via `PokemonPartyAdd`
      (`0x010C`), writes `UNWRITTEN_WORK_STORY_ACTION = 1`, sets `0x3E20`, and directs
      Rosa across Skyarrow Bridge to Nuvema Town to ask Hilbert's Mom where he went.
    """
    new_txt, appended = _append_texts(
        txt_169,
        (
            BIANCA_ACT3_AUTH_TEXT,
            BIANCA_STARTER_GROOKEY,
            BIANCA_STARTER_FENNEKIN,
            BIANCA_STARTER_POPPLIO,
            BIANCA_GOT_GROOKEY_TEXT,
            BIANCA_GOT_FENNEKIN_TEXT,
            BIANCA_GOT_POPPLIO_TEXT,
            BIANCA_ACT3_SENDOFF_TEXT,
            BIANCA_ACT3_REMINDER_TEXT,
            ASPERTIA_ROUTE19_GUARD_TEXT,
        ),
    )
    (
        msg_auth,
        msg_opt_grookey,
        msg_opt_fennekin,
        msg_opt_popplio,
        msg_got_grookey,
        msg_got_fennekin,
        msg_got_popplio,
        msg_sendoff,
        msg_reminder,
        msg_route19_guard,
    ) = appended

    data = bytearray(scr_854)

    def _init_unhide_bianca(sb: ScriptBuilder, fallback: str) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "hide_act3_bianca")
        sb.flag_get(UNWRITTEN_FLAG_ACT3_OPENING_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "hide_act3_bianca")
        sb.flag_set(FLAG_HIDE_ASPERTIA_BIANCA)
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_ACT3_BIANCA)
        sb.jump(fallback)
        sb.label("hide_act3_bianca")
        sb.flag_set(UNWRITTEN_FLAG_HIDE_ACT3_BIANCA)

    init_off = _install_entry_trampoline(
        data,
        34,
        bytes.fromhex("1000600908000100"),
        _init_unhide_bianca,
        "Aspertia City scr=854 init entry 34",
    )

    from tools.story.cinematic_director import (
        BGM_BIANCA,
        MOV_MUSIC_NOTE,
        CinematicScriptBuilder,
        face_cmd,
    )

    def _bianca_body(sb: CinematicScriptBuilder, fallback: str) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, fallback)
        sb.actors_pause()
        sb.se_play()
        sb.flag_get(UNWRITTEN_FLAG_ACT3_OPENING_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "bianca_done")

        sb.bgm(BGM_BIANCA)
        sb.stage_player(36, 710, DIR_UP, speed=8, axis=0)
        sb.actor_move(
            ASPERTIA_ACT3_BIANCA_UID,
            (face_cmd(DIR_DOWN, step_in_place=True), (MOV_EXMARK, 1)),
        )
        sb.actor_move_wait()
        sb.sleep(8)
        sb.parent_actor_msg(msg_auth)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Use the exact same BW2 3-Poke-Ball Gift Box UI as Act II (0x0153 -> 0=Grookey, 1=Fennekin, 2=Popplio)
        sb.emit(struct.pack("<H", 0x01A4))  # FadeOutBlackQ
        sb.emit(struct.pack("<H", 0x01A7))  # FadeWait
        sb.emit(struct.pack("<H", 0x014B))  # FieldClose
        sb.emit(struct.pack("<HH", 0x0153, 0x8020))  # callPokemon3Select(0x8020)
        sb.emit(struct.pack("<H", 0x014A))  # FieldOpen
        sb.emit(struct.pack("<H", 0x01A5))  # FadeInWhiteQ
        sb.emit(struct.pack("<H", 0x01A7))  # FadeWait

        sb.work_cmp_const(0x8020, 1)
        sb.jump_if(CMP_EQ, "give_fennekin")
        sb.work_cmp_const(0x8020, 2)
        sb.jump_if(CMP_EQ, "give_popplio")

        sb.pokemon_party_add(SPECIES_GROOKEY, ACT3_STARTER_LEVEL)
        sb.pokemon_cry(SPECIES_GROOKEY, wait=True)
        sb.system_msg(msg_got_grookey)
        sb.jump("after_give")

        sb.label("give_fennekin")
        sb.pokemon_party_add(SPECIES_FENNEKIN, ACT3_STARTER_LEVEL)
        sb.pokemon_cry(SPECIES_FENNEKIN, wait=True)
        sb.system_msg(msg_got_fennekin)
        sb.jump("after_give")

        sb.label("give_popplio")
        sb.pokemon_party_add(SPECIES_POPPLIO, ACT3_STARTER_LEVEL)
        sb.pokemon_cry(SPECIES_POPPLIO, wait=True)
        sb.system_msg(msg_got_popplio)

        sb.label("after_give")
        sb.last_key_wait()
        sb.system_msg_close()
        sb.actor_move(ASPERTIA_ACT3_BIANCA_UID, ((MOV_MUSIC_NOTE, 1),))
        sb.actor_move_wait()
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, ACTION_ACT3_OPENING_DONE)
        sb.flag_set(UNWRITTEN_FLAG_ACT3_OPENING_DONE)
        sb.parent_actor_msg(msg_sendoff)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.bgm_end()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

        sb.label("bianca_done")
        sb.face_player()
        sb.parent_actor_msg(msg_reminder)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    bianca_off = _install_entry_trampoline(
        data,
        9,
        bytes.fromhex("2e0009003040"),
        _bianca_body,
        "Aspertia City scr=854 Bianca entry 9",
        builder_cls=CinematicScriptBuilder,
    )

    info: dict = {
        "script_id": ASPERTIA_CITY_SCR,
        "text_bank": ASPERTIA_CITY_TXT,
        "flag_done": f"0x{UNWRITTEN_FLAG_ACT3_OPENING_DONE:04X}",
        "flag_hide_bianca": f"0x{UNWRITTEN_FLAG_HIDE_ACT3_BIANCA:04X}",
        "starters": {
            "Grookey": SPECIES_GROOKEY,
            "Fennekin": SPECIES_FENNEKIN,
            "Popplio": SPECIES_POPPLIO,
        },
        "init_routine_offset": f"0x{init_off:04X}",
        "bianca_routine_offset": f"0x{bianca_off:04X}",
        "appended_msgs": appended,
        "entries": len(script_entries(bytes(data))),
    }
    patched_scr = bytes(data)
    if ent_163 is not None:
        from tools.story.cinematic_director import walk_cmd

        def _route19_guard_body(sb: CinematicScriptBuilder) -> None:
            sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
            sb.jump_if(CMP_NE, "r19_done")
            sb.flag_get(UNWRITTEN_FLAG_ACT3_OPENING_DONE, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_EQ, "r19_done")
            sb.actors_pause()
            sb.system_msg(msg_route19_guard)
            sb.last_key_wait()
            sb.system_msg_close()
            sb.actor_move(ACTOR_UID_PLAYER, (walk_cmd(DIR_DOWN, 1, speed="walk"),))
            sb.actor_move_wait()
            sb.finish_all()
            sb.actors_unpause()
            sb.label("r19_done")
            sb.halt()

        patched_scr, r19_scr_id, r19_off = _append_script_entry_with_builder(
            patched_scr,
            _route19_guard_body,
            builder_cls=CinematicScriptBuilder,
        )
        bianca_npc = make_npc_record(
            uid=ASPERTIA_ACT3_BIANCA_UID,
            obj_id=OBJ_BIANCA,
            scr_id=9,
            x=36,
            z=709,
            y_fx=589824,  # Aspertia City Overlook balcony (144 * 4096), echoing BW2's opening
            flag=UNWRITTEN_FLAG_HIDE_ACT3_BIANCA,
            direction=DIR_UP,
        )
        patched_ent = append_npc_to_entity_table(ent_163, bianca_npc)
        # Route 19 WARP[0] is at (52, 710) 3x1; block 0-Pokemon exit at (52, 711) 3x1 y_px=16.
        patched_ent = append_trigger_to_entity_table(
            patched_ent,
            make_trigger_record(
                scr_id=r19_scr_id,
                expected_val=STAGE_ACT3_JOHTO,
                work_id=UNWRITTEN_WORK_CAMPAIGN_STAGE,
                x=52,
                z=711,
                width=3,
                height=1,
                y_px=16,
            ),
        )
        info["patched_entity"] = patched_ent
        info["bianca_uid"] = ASPERTIA_ACT3_BIANCA_UID
        info["bianca_obj"] = OBJ_BIANCA
        info["route19_guard_scr_id"] = r19_scr_id
        info["route19_guard_offset"] = f"0x{r19_off:04X}"
        info["entries"] = len(script_entries(patched_scr))
    return patched_scr, new_txt, info


# ---------------------------------------------------------------------------
# Patch 4: Castelia Pier -> Olivine Ferry Gate (BW2 z=36, scr=72/73)
# ---------------------------------------------------------------------------


def patch_castelia_ferry_gate(
    scr_72: bytes,
    txt_43: bytes | None = None,
) -> tuple[bytes, dict]:
    """Unlock Olivine ferry on `0x0960` and wire N's Castelia Pier Johto departure (`uid=3`, `scr=6`)."""
    _expect_bytes(scr_72, 0x0076, bytes.fromhex("1900 3950 0500"), "Castelia Pier 0x5039==5 Sailor check")
    _expect_bytes(
        scr_72,
        0x0093,
        bytes.fromhex("1900 3950 0600 1f00 04 a4010000"),
        "Castelia Pier 0x5039>=6 menu gate",
    )
    _expect_bytes(
        scr_72,
        0x02E6,
        bytes.fromhex("1900 3950 0600 1f00 00 08000000"),
        "Castelia Pier 0x5039>=6 Olivine menu item",
    )
    _expect_bytes(scr_72, 0x0470, bytes.fromhex("1900 3950 0500"), "Castelia Pier init 0x5039==5 N-escort")

    data = bytearray(scr_72)
    helper_off = _align4(data)

    sb_help = ScriptBuilder()
    sb_help.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
    sb_help.jump_if(CMP_NE, "check_cleared")
    sb_help.flag_get(UNWRITTEN_FLAG_HILBERT_MOM_SEEN, 0x8010)
    sb_help.work_cmp_const(0x8010, 1)
    sb_help.jump_if(CMP_NE, "help_ret")
    sb_help.label("check_cleared")
    sb_help.flag_get(EVENT_FLAG_GAME_CLEARED, 0x8010)
    sb_help.work_cmp_const(0x8010, 1)
    sb_help.label("help_ret")
    sb_help.ret()
    data.extend(sb_help.finalize(helper_off))

    struct.pack_into("<H", data, 0x007A, 0xFFFF)

    call_rel = helper_off - (0x0093 + 6)
    jump_rel = 0x0244 - (0x0099 + 7)
    struct.pack_into("<HiHBi", data, 0x0093, OP_CALL, call_rel, OP_JUMP_IF, 1, jump_rel)

    skip_rel = 0x02FB - (0x02EA + 7)
    assert skip_rel == 10
    struct.pack_into(
        "<HHHBi",
        data,
        0x02E6,
        OP_STACK_PUSH_FLAG,
        EVENT_FLAG_GAME_CLEARED,
        OP_JUMP_IF,
        0xFF,
        skip_rel,
    )
    struct.pack_into("<H", data, 0x02F1, OP_NOP)

    info: dict = {
        "script_id": CASTELIA_PIER_SCR,
        "flag_gate": f"0x{EVENT_FLAG_GAME_CLEARED:04X}",
        "helper_offset": f"0x{helper_off:04X}",
    }

    if txt_43 is not None:
        new_txt, (msg_n_pier,) = _append_texts(txt_43, (CASTELIA_PIER_N_TEXT,))
        # Show Castelia Pier N (`uid=3`, `flag=0x3159`) + attendant (`uid=4`) during Act III before Olivine.
        n_init_off = _align4(data)
        sb_init = ScriptBuilder()
        # Always restore default pier state first so attendant uid=1 never stays vanished across stages.
        sb_init.flag_set(FLAG_HIDE_CASTELIA_N)
        sb_init.flag_reset(FLAG_HIDE_CASTELIA_ATTENDANT)
        sb_init.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb_init.jump_if(CMP_NE, "init_done")
        sb_init.flag_get(UNWRITTEN_FLAG_HILBERT_MOM_SEEN, 0x8010)
        sb_init.work_cmp_const(0x8010, 1)
        sb_init.jump_if(CMP_NE, "init_done")
        sb_init.flag_get(UNWRITTEN_FLAG_N_SEEN_OLIVINE, 0x8010)
        sb_init.work_cmp_const(0x8010, 1)
        sb_init.jump_if(CMP_EQ, "init_done")
        sb_init.flag_reset(FLAG_HIDE_CASTELIA_N)
        sb_init.flag_set(FLAG_HIDE_CASTELIA_ATTENDANT)
        sb_init.label("init_done")
        sb_init.halt()
        data.extend(sb_init.finalize(n_init_off))
        struct.pack_into("<Hi", data, 0x0470, OP_JUMP, n_init_off - (0x0470 + 6))

        # Wire N's talk script (`scr=6`, entry 6 @0x053E) for white-balloon Johto departure dialogue.
        from tools.story.cinematic_director import BGM_N, CinematicScriptBuilder

        scr6_off = entry_offset(data, 5)
        _expect_bytes(data, scr6_off, bytes.fromhex("2e0064000300"), "Castelia Pier scr=72 entry 6 N talk")
        n_talk_off = _align4(data)
        sb_n = CinematicScriptBuilder()
        sb_n.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb_n.jump_if(CMP_NE, "n_exit")
        sb_n.actors_pause()
        sb_n.se_play()
        sb_n.bgm(BGM_N)
        sb_n.face_player()
        sb_n.actor_move(3, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1)))
        sb_n.actor_move_wait()
        sb_n.parent_actor_msg(msg_n_pier)
        sb_n.last_key_wait()
        sb_n.actor_msg_close()
        sb_n.bgm_end()
        sb_n.finish_all()
        sb_n.actors_unpause()
        sb_n.label("n_exit")
        sb_n.halt()
        data.extend(sb_n.finalize(n_talk_off))
        struct.pack_into("<Hi", data, scr6_off, OP_JUMP, n_talk_off - (scr6_off + 6))

        info["patched_text"] = new_txt
        info["n_init_offset"] = f"0x{n_init_off:04X}"
        info["n_talk_offset"] = f"0x{n_talk_off:04X}"
        info["appended_msgs"] = [msg_n_pier]
    else:
        struct.pack_into("<H", data, 0x0470, OP_HALT)

    info["entries"] = len(script_entries(bytes(data)))
    return bytes(data), info


# ---------------------------------------------------------------------------
# Patch 5: Ilex Forest Celebi Shrine State Machine
#          (BW2 z=1120, scr=1523, txt=793, ent=733)
# ---------------------------------------------------------------------------

ILEX_REMOVED_NPC_UIDS = (
    17,  # Prof. Sada (obj=8409, flag=0x318D)
    18,  # Calem (obj=8363, flag=0x3FC8, scr=37)
    19,  # Xerneas (obj=8741, flag=0x3FC9, scr=38)
    20,  # Serena (obj=8364, flag=0x3FCA)
    22,  # Walking Wake (obj=8627, flag=0x3190)
    23,  # Gouging Fire (obj=8629, flag=0x3193)
    24,  # Iron Leaves (obj=8836, flag=0x318F)
)
ILEX_REMOVED_TRIGGER_INDICES = (
    8,   # Sada Paradox rift trigger (scr=34, var=0x4004 == 1)
    10,  # Calem/Serena + Xerneas trigger (scr=36, var=0x5178 == 9)
)


def patch_ilex_forest_shrine(
    scr_1523: bytes,
    txt_793: bytes,
    ent_733: bytes,
) -> tuple[bytes, bytes, bytes, dict]:
    """Strip Sada/Calem from Ilex Forest (`z=1120`) and wire the stage-aware Celebi Shrine.

    Shrine `scr=32` reads `UNWRITTEN_WORK_CAMPAIGN_STAGE` (`0x51F0`):
      - `< 4`: quiet inscription (`txt[28]`) & Celebi resonance (`txt[29]`).
      - `== 4` (`ACT3_HILBERT_FOUND`): Yes/No prompt to anchor Return #1 to Giant Chasm
        -> writes `UNWRITTEN_WORK_STORY_ACTION = 3`.
      - `== 5` (`ACT3_RETURN1_CLEARED`): The farewell starts on arrival and sends
        Hilbert back to Accumula Town -> writes `UNWRITTEN_WORK_STORY_ACTION = 4`.
      - `>= 6` (`TRUE_ENDING`): calm reflection beneath the cedar shrine.
    """

    data = bytearray(scr_1523)

    # 1. Decouple fallback `scr=32` from Sada's `work 0x5077 != 0` gate.
    _patch_jump(
        data,
        0x13AE,
        bytes.fromhex("1900 7750 0000 1f00 01 1b000000"),
        0x13BB,
        "Ilex Shrine scr=32 Sada 0x5077 gate",
    )

    # 2. Disarm Sada Paradox trigger arming in `scr=35` (@0x14EC).
    _expect_bytes(data, 0x14EC, bytes.fromhex("1900 7750 0000"), "Ilex scr=35 Sada 0x5077 check")
    struct.pack_into("<H", data, 0x14EC, OP_RETURN)

    # 3. Keep Calem/Serena/Xerneas permanently hidden in init helper (@0x1870).
    _expect_bytes(data, 0x1870, bytes.fromhex("1900 7851 0900"), "Ilex init Calem/Xerneas 0x5178 check")
    struct.pack_into("<H", data, 0x1870, OP_RETURN)

    # 4. Update base shrine text (`txt[28..29]`) and append stage-aware prompts.
    base_txt = patch_gen5_dialogue_table(
        txt_793,
        {
            28: ILEX_SHRINE_INSCRIPTION_TEXT,
            29: ILEX_SHRINE_CELEBI_TEXT,
        },
    )
    patched_txt, appended_msgs = _append_texts(
        base_txt,
        (
            ILEX_SHRINE_RETURN1_NARRATE_TEXT,
            ILEX_SHRINE_RETURN1_PROMPT_TEXT,
            ILEX_SHRINE_RETURN1_DEPART_TEXT,
            ILEX_SHRINE_RETURN2_PROMPT_TEXT,
            ILEX_SHRINE_RETURN2_DEPART_TEXT,
            ILEX_SHRINE_WAIT_TEXT,
            ILEX_SHRINE_TRUE_ENDING_TEXT,
            ILEX_SHRINE_RETURN1_NARRATE_HILBERT_TEXT,
            ILEX_SHRINE_RETURN1_PROMPT_HILBERT_TEXT,
            ILEX_SHRINE_RETURN1_DEPART_HILBERT_TEXT,
            ILEX_SHRINE_RETURN2_PROMPT_HILBERT_TEXT,
            ILEX_SHRINE_RETURN2_DEPART_HILBERT_TEXT,
            ILEX_SHRINE_RETURN2_PUZZLED_TEXT,
            ILEX_SHRINE_RETURN2_N_FAREWELL_TEXT,
            ILEX_SHRINE_RETURN2_N_FAREWELL_HILBERT_TEXT,
            ILEX_SHRINE_RETURN1_CONFIRM_TEXT,
            ILEX_SHRINE_RETURN1_CONFIRM_HILBERT_TEXT,
            ILEX_SHRINE_RETURN2_URGENT_TEXT,
            ILEX_SHRINE_RETURN2_URGENT_HILBERT_TEXT,
            ILEX_SHRINE_RETURN2_PARADOX_TEXT,
            ILEX_SHRINE_RETURN2_PUZZLED_HILBERT_TEXT,
            ILEX_SHRINE_N_TALK_TEXT,
            ILEX_SHRINE_COLRESS_TALK_TEXT,
            ILEX_SHRINE_COMPANION_TALK_TEXT,
            ILEX_SHRINE_RELIGHT_TEXT,
            ILEX_SHRINE_DARK_TEXT,
            ILEX_COLRESS_DARK_TALK_TEXT,
            ILEX_COLRESS_KANTO_TALK_TEXT,
            ILEX_SHRINE_RETURN2_COLRESS_ASK_TEXT,
            ILEX_SHRINE_RETURN2_N_ANSWER_TEXT,
            _SCENE_STRINGS["ILEX_SHRINE_RETURN2_SLEEVE_TEXT"],
            _SCENE_STRINGS["ILEX_SHRINE_RETURN2_LAST_TEXT"],
            _SCENE_STRINGS["SHRINE_THAW"],
            _SCENE_STRINGS["SHRINE_REWIND"],
            _SCENE_STRINGS["SHRINE_LET_GO"],
            _SCENE_STRINGS["SHRINE_SPLIT"],
            _SCENE_STRINGS["SHRINE_REMEMBER"],
            _SCENE_STRINGS["SHRINE_THANKS"],
            *CELEBI_GIFT_MESSAGES,
        ),
    )
    (
        msg_r1_narrate,
        msg_r1_prompt,
        msg_r1_depart,
        msg_r2_prompt,
        msg_r2_depart,
        msg_wait,
        msg_true_ending,
        msg_r1_narrate_h,
        msg_r1_prompt_h,
        msg_r1_depart_h,
        msg_r2_prompt_h,
        msg_r2_depart_h,
        msg_r2_puzzled,
        msg_r2_n_farewell,
        msg_r2_n_farewell_h,
        msg_r1_confirm,
        msg_r1_confirm_h,
        msg_r2_urgent,
        msg_r2_urgent_h,
        msg_r2_paradox,
        msg_r2_puzzled_h,
        msg_n_talk,
        msg_colress_talk,
        msg_companion_talk,
        msg_relight,
        msg_dark,
        msg_colress_dark,
        msg_colress_kanto,
        msg_r2_colress_ask,
        msg_r2_n_answer,
        msg_r2_sleeve,
        msg_r2_last,
        thaw, rewind, let_go, split, remember, thanks,
        *gift_messages,
    ) = appended_msgs


    # 4b. Hook zone-change init `scr=28` (@0x0248: `2300 7d3f 2300 8d31`) to show
    # stage-gated shrine actors BEFORE MapObject spawn:
    #   - chapters 2..6: Colress (`uid=27`) alone with the dark shrine
    #   - stage == 4, chapter >= 8: N (`uid=26`), Colress + silent Hilbert (`uid=28`)
    #   - stage == 5: Present N (`uid=26`) + Colress (`uid=27`) + silent Hilbert (`uid=28`)
    #   - all other stages: all three hidden
    init28_hook_off = 0x0248
    init28_expected = bytes.fromhex("23007d3f23008d31")
    _expect_bytes(data, init28_hook_off, init28_expected, "Ilex scr=28 zone-change init flag block")
    init28_routine_off = _align4(data)
    sb_init28 = ScriptBuilder()
    sb_init28.emit(init28_expected)
    sb_init28.work_set_const(ILEX_RETURN_PENDING, 0)
    sb_init28.flag_set(UNWRITTEN_FLAG_HIDE_ILEX_N)
    sb_init28.flag_set(UNWRITTEN_FLAG_HIDE_ILEX_COLRESS)
    sb_init28.flag_set(UNWRITTEN_FLAG_HIDE_ILEX_HILBERT)
    sb_init28.flag_set(UNWRITTEN_FLAG_HIDE_ILEX_ROSA)
    sb_init28.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
    sb_init28.jump_if(CMP_LT, "chk_r1_init")
    sb_init28.flag_set(0x3F7C)
    sb_init28.label("chk_r1_init")
    # Kidnapped to Joined: only Colress keeps watch over the dark shrine.
    sb_init28.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_KIDNAPPED)
    sb_init28.jump_if(CMP_LT, "init28_ret")
    sb_init28.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SAFFRON)
    sb_init28.jump_if(CMP_EQ, "init28_ret")
    sb_init28.jump_if(CMP_GT, "chk_r1")
    sb_init28.flag_reset(UNWRITTEN_FLAG_HIDE_ILEX_COLRESS)
    sb_init28.jump("init28_ret")
    sb_init28.label("chk_r1")
    sb_init28.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_HILBERT_FOUND)
    sb_init28.jump_if(CMP_NE, "chk_r2")
    sb_init28.flag_reset(UNWRITTEN_FLAG_HIDE_ILEX_N)
    sb_init28.flag_reset(UNWRITTEN_FLAG_HIDE_ILEX_COLRESS)
    sb_init28.jump("show_companion")
    sb_init28.label("chk_r2")
    sb_init28.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_RETURN1_CLEARED)
    sb_init28.jump_if(CMP_NE, "init28_ret")
    sb_init28.flag_reset(UNWRITTEN_FLAG_HIDE_ILEX_N)
    sb_init28.work_set_const(ILEX_RETURN_PENDING, 1)
    sb_init28.flag_reset(UNWRITTEN_FLAG_HIDE_ILEX_COLRESS)
    sb_init28.label("show_companion")
    sb_init28.work_cmp_const(UNWRITTEN_WORK_PLAYING_HILBERT, 1)
    sb_init28.jump_if(CMP_EQ, "show_rosa")
    sb_init28.flag_reset(UNWRITTEN_FLAG_HIDE_ILEX_HILBERT)
    sb_init28.jump("init28_ret")
    sb_init28.label("show_rosa")
    sb_init28.flag_reset(UNWRITTEN_FLAG_HIDE_ILEX_ROSA)
    sb_init28.label("init28_ret")
    sb_init28.jump_abs(init28_hook_off + len(init28_expected))
    data.extend(sb_init28.finalize(init28_routine_off))
    struct.pack_into(
        "<HiH",
        data,
        init28_hook_off,
        OP_JUMP,
        init28_routine_off - (init28_hook_off + 6),
        OP_NOP,
    )

    # 5. Install stage-aware trampoline on `scr=32` (`@0x13A4`, prefix `2e00 3400 1c00 0200`).
    from tools.story.cinematic_director import (
        BGM_N_AND_HILBERT,
        BGM_SINJOH_RUINS,
        BGM_SNOW,
        OP_FADE_OUT_WHITE_Q,
        OP_FADE_WAIT,
        SHOT_CLOSEUP,
        SHOT_WIDE,
        SPECIES_CELEBI,
        CinematicScriptBuilder as _ShrineBuilder,
        face_cmd,
        hop_in_place_cmd,
        walk_cmd,
    )

    def _shrine_body(sb: _ShrineBuilder, fallback: str) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_KIDNAPPED)
        sb.jump_if(CMP_LT, fallback)
        sb.actors_pause()
        sb.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SILPH_DONE)
        sb.jump_if(CMP_LT, "shrine_dark")
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_HILBERT_FOUND)
        sb.jump_if(CMP_EQ, "stage_r1")
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_RETURN1_CLEARED)
        sb.jump_if(CMP_EQ, "stage_r2")

        # Recover a deferred gift or an older save that already cleared the ending.
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_TRUE_ENDING)
        sb.jump_if(CMP_LT, "shrine_reflection")
        sb.work_cmp_const(UNWRITTEN_WORK_IDEOLOGY_CHOICE, IDEOLOGY_NEGATED)
        sb.jump_if(CMP_NE, "shrine_reflection")
        _give_celebi(sb, gift_messages, "shrine_reflection")
        sb.jump("shrine_end")
        sb.label("shrine_reflection")
        sb.system_msg(msg_true_ending)
        sb.last_key_wait()
        sb.system_msg_close()
        sb.jump("shrine_end")

        sb.label("shrine_dark")
        sb.system_msg(msg_dark)
        sb.last_key_wait()
        sb.system_msg_close()
        sb.jump("shrine_end")

        def _emit_stage_r1(
            companion_uid: int,
            narr_id: int,
            prompt_id: int,
            confirm_id: int,
            depart_id: int,
            suffix: str,
        ) -> None:
            sb.stage_player(48, 88, DIR_UP, speed=8, axis=0)
            sb.follower_recall()
            sb.camera_take_control()
            sb.camera_pan(48, 87.5, frames=20, distance=SHOT_CLOSEUP)
            sb.choreograph({
                companion_uid: (walk_cmd(DIR_UP, 1, speed="walk"), face_cmd(DIR_RIGHT, step_in_place=True)),
                ILEX_N_UID: (face_cmd(DIR_LEFT, step_in_place=True), (MOV_ELLIPSIS, 1)),
            })
            sb.sleep(8)
            sb.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SHRINE_LIT)
            sb.jump_if(CMP_GE, f"shrine_lit_{suffix}")
            sb.bgm(BGM_SINJOH_RUINS)
            sb.pokemon_cry(SPECIES_HO_OH, wait=True)
            sb.flash_white(hold_frames=8)
            sb.system_msg(msg_relight)
            sb.last_key_wait()
            sb.system_msg_close()
            sb.pokemon_cry(SPECIES_CELEBI, wait=True)
            sb.work_set_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SHRINE_LIT)
            sb.label(f"shrine_lit_{suffix}")
            sb.bgm(BGM_SNOW, 40)
            sb.system_msg(narr_id)
            sb.last_key_wait()
            sb.system_msg_close()
            sb.actor_move(ACTOR_UID_PLAYER, (face_cmd(DIR_RIGHT, step_in_place=True),))
            sb.actor_move_wait()
            sb.actor_msg(prompt_id, ILEX_N_UID)
            sb.last_key_wait()
            sb.actor_msg_close()
            # Separate system box for YES/NO confirmation (never inside N's speech balloon).
            sb.system_msg(confirm_id)
            sb.yes_no(0x8020)
            sb.system_msg_close()
            sb.work_cmp_const(0x8020, 0)
            sb.jump_if(CMP_NE, f"declined_r1_{suffix}")
            sb.choreograph({
                ACTOR_UID_PLAYER: (walk_cmd(DIR_DOWN, 1, speed="slow"), face_cmd(DIR_UP, step_in_place=True)),
                companion_uid: (face_cmd(DIR_UP, step_in_place=True),),
                ILEX_N_UID: (face_cmd(DIR_UP, step_in_place=True),),
            })
            sb.flash_white(hold_frames=4)
            sb.actor_new(48, 88, DIR_DOWN, ILEX_CELEBI_UID, OBJ_CELEBI, 0)
            sb.camera_shake(amp_y=4, period=2, steps=6, decay_y=1, decay_start=2, decay_interval=1)
            sb.pokemon_cry(SPECIES_CELEBI, wait=True)
            sb.actor_move(ILEX_CELEBI_UID, (hop_in_place_cmd(DIR_DOWN),))
            sb.actor_move_wait()
            sb.system_msg(depart_id)
            sb.last_key_wait()
            sb.system_msg_close()
            sb.emit(struct.pack("<H", OP_FADE_OUT_WHITE_Q))
            sb.emit(struct.pack("<H", OP_FADE_WAIT))
            sb.actor_delete(ILEX_CELEBI_UID)
            sb.camera_release(1)
            sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, ACTION_CELEBI_RETURN1_WARP)
            sb.jump("shrine_end")

            sb.label(f"declined_r1_{suffix}")
            sb.choreograph({
                companion_uid: (walk_cmd(DIR_DOWN, 1, speed="walk"), face_cmd(DIR_UP, step_in_place=True)),
                ILEX_N_UID: (face_cmd(DIR_UP, step_in_place=True),),
                ACTOR_UID_PLAYER: (face_cmd(DIR_UP, step_in_place=True),),
            })
            sb.jump("declined")

        def _emit_stage_r2(
            companion_uid: int,
            prompt_id: int,
            urgent_id: int,
            depart_id: int,
            suffix: str,
            player_is_hilbert: bool,
        ) -> None:
            puzzled_id = msg_r2_puzzled_h if player_is_hilbert else msg_r2_puzzled
            farewell_id = msg_r2_n_farewell_h if player_is_hilbert else msg_r2_n_farewell
            sb.stage_player(48, 88, DIR_UP, speed=8, axis=0)
            sb.follower_recall()
            sb.camera_take_control()
            sb.camera_pan(48, 87.5, frames=20, distance=SHOT_CLOSEUP)

            def weather(effect: int) -> None:
                sb.emit(struct.pack("<3H", 0x0136, effect, 1))
                sb.sleep(32)

            def quake(strength: int) -> None:
                sb.se_play(0x0568)
                sb.camera_shake(amp_x=strength, amp_y=strength, period=3)
                sb.camera_shake(amp_x=-strength, amp_y=strength // 2, period=2)

            sb.choreograph({
                ILEX_N_UID: (face_cmd(DIR_LEFT, step_in_place=True), (MOV_ELLIPSIS, 1)),
                ACTOR_UID_PLAYER: (face_cmd(DIR_RIGHT, step_in_place=True),),
                companion_uid: (walk_cmd(DIR_UP, 1, speed="walk"), face_cmd(DIR_RIGHT, step_in_place=True)),
            })
            sb.sleep(8)
            sb.actor_msg(puzzled_id, ILEX_N_UID)
            sb.last_key_wait()
            sb.actor_msg_close()
            sb.system_msg(thaw)
            sb.last_key_wait()
            sb.system_msg_close()
            sb.sleep(48)
            sb.bgm_silence(12)
            quake(5)
            sb.sleep(24)
            sb.actor_move(ILEX_COLRESS_UID, (walk_cmd(DIR_UP, 1, speed="walk"), face_cmd(DIR_LEFT, step_in_place=True), (MOV_EXMARK, 1)))
            sb.actor_move_wait()
            sb.actor_msg(prompt_id, ILEX_COLRESS_UID)
            sb.last_key_wait()
            sb.actor_msg_close()
            # Optional Dragon Paradox payoff when Act II first coin-flip contradicted Act I's dragon.
            sb.work_cmp_const(UNWRITTEN_WORK_DRAGON_PARADOX, 1)
            sb.jump_if(CMP_NE, f"r2_no_paradox_{suffix}")
            sb.actor_msg(msg_r2_paradox, ILEX_COLRESS_UID)
            sb.last_key_wait()
            sb.actor_msg_close()
            sb.label(f"r2_no_paradox_{suffix}")
            # Step Colress back from (49,88) to (49,89) so N (50,88) and the player (48,88) have a clear eyeline.
            sb.actor_move(
                ILEX_COLRESS_UID,
                (walk_cmd(DIR_DOWN, 1, speed="walk"), face_cmd(DIR_UP, step_in_place=True)),
            )
            sb.actor_move_wait()
            sb.system_msg(rewind)
            sb.last_key_wait()
            sb.system_msg_close()
            # Replay Colress's approach and the same speech before N reacts.
            sb.flash_white(hold_frames=2)
            sb.actor_move(ILEX_COLRESS_UID, (walk_cmd(DIR_UP, 1), face_cmd(DIR_LEFT), (MOV_EXMARK, 1)))
            sb.actor_move_wait()
            sb.actor_msg(prompt_id, ILEX_COLRESS_UID)
            sb.last_key_wait()
            sb.actor_msg_close()
            sb.actor_move(ILEX_COLRESS_UID, (walk_cmd(DIR_DOWN, 1), face_cmd(DIR_UP)))
            sb.actor_move_wait()
            sb.actor_move(ILEX_N_UID, ((MOV_ELLIPSIS, 1), face_cmd(DIR_LEFT, step_in_place=True)))
            sb.actor_move_wait()
            sb.actor_msg(farewell_id, ILEX_N_UID)
            sb.last_key_wait()
            sb.actor_msg_close()
            sb.actor_move(
                ILEX_COLRESS_UID,
                ((MOV_EXMARK, 1), walk_cmd(DIR_UP, 1, speed="walk"), face_cmd(DIR_RIGHT, step_in_place=True)),
            )
            sb.actor_move_wait()
            sb.flash_white(hold_frames=2)
            sb.camera_pan(48, 87.5, frames=20, distance=SHOT_WIDE)
            quake(9)
            weather(1)
            sb.sleep(30)
            sb.flash_white(hold_frames=2)
            weather(2)
            sb.sleep(30)
            sb.flash_white(hold_frames=3)
            weather(0xFFFF)
            sb.actor_msg(msg_r2_colress_ask, ILEX_COLRESS_UID)
            sb.last_key_wait()
            sb.actor_msg_close()
            sb.actor_msg(msg_r2_n_answer, ILEX_N_UID)
            sb.last_key_wait()
            sb.actor_msg_close()
            sb.actor_move(
                ILEX_COLRESS_UID,
                (walk_cmd(DIR_DOWN, 1, speed="walk"), face_cmd(DIR_UP, step_in_place=True)),
            )
            sb.actor_move_wait()
            rosa = companion_uid if player_is_hilbert else ACTOR_UID_PLAYER
            hilbert = ACTOR_UID_PLAYER if player_is_hilbert else companion_uid
            sb.choreograph({companion_uid: (walk_cmd(DIR_RIGHT, 1, speed="slow"),)})
            sb.choreograph({
                rosa: (face_cmd(DIR_RIGHT if player_is_hilbert else DIR_LEFT, step_in_place=True),),
                hilbert: (face_cmd(DIR_LEFT if player_is_hilbert else DIR_RIGHT, step_in_place=True),),
            })
            sb.camera_pan(48, 87.5, frames=24, distance=SHOT_CLOSEUP)
            sb.system_msg(msg_r2_sleeve)
            sb.last_key_wait()
            sb.system_msg_close()
            sb.choreograph({
                hilbert: (face_cmd(DIR_RIGHT),),
                rosa: (face_cmd(DIR_RIGHT),),
                ILEX_COLRESS_UID: (face_cmd(DIR_LEFT),),
            })
            for line in (split, urgent_id):
                sb.actor_msg(line, ILEX_COLRESS_UID)
                sb.last_key_wait()
                sb.actor_msg_close()
            sb.bgm(BGM_N_AND_HILBERT, 40)
            sb.sleep(48)
            for line in (msg_r2_last, remember):
                sb.actor_msg(line, ILEX_N_UID)
                sb.last_key_wait()
                sb.actor_msg_close()
            if not player_is_hilbert:
                sb.choreograph({rosa: (walk_cmd(DIR_DOWN, 1), face_cmd(DIR_UP))})
            sb.choreograph({hilbert: (walk_cmd(DIR_RIGHT, 1, speed="slow"),)})
            sb.sleep(32)
            sb.actor_msg(thanks, ILEX_N_UID)
            sb.last_key_wait()
            sb.actor_msg_close()
            sb.choreograph({hilbert: (walk_cmd(DIR_LEFT, 1), face_cmd(DIR_LEFT if player_is_hilbert else DIR_RIGHT)),})
            if not player_is_hilbert:
                sb.choreograph({rosa: (walk_cmd(DIR_UP, 1), face_cmd(DIR_LEFT))})
            sb.system_msg(let_go)
            sb.last_key_wait()
            sb.system_msg_close()
            sb.sleep(40)
            sb.bgm_silence(12)
            quake(13)
            sb.choreograph({
                companion_uid: (face_cmd(DIR_UP, step_in_place=True),) if player_is_hilbert else (face_cmd(DIR_UP, step_in_place=True), (MOV_ELLIPSIS, 1)),
                ACTOR_UID_PLAYER: (walk_cmd(DIR_DOWN, 1, speed="slow"), face_cmd(DIR_UP, step_in_place=True), (MOV_ELLIPSIS, 1)) if player_is_hilbert else (walk_cmd(DIR_DOWN, 1, speed="slow"), face_cmd(DIR_UP, step_in_place=True)),
                ILEX_N_UID: (face_cmd(DIR_UP, step_in_place=True),),
                ILEX_COLRESS_UID: (face_cmd(DIR_UP, step_in_place=True),),
            })
            sb.flash_white(hold_frames=4)
            sb.actor_new(48, 88, DIR_DOWN, ILEX_CELEBI_UID, OBJ_CELEBI, 0)
            sb.camera_shake(amp_y=4, period=2, steps=6, decay_y=1, decay_start=2, decay_interval=1)
            sb.pokemon_cry(SPECIES_CELEBI, wait=True)
            sb.actor_move(ILEX_CELEBI_UID, (hop_in_place_cmd(DIR_DOWN),))
            sb.actor_move_wait()
            sb.choreograph({ILEX_N_UID: (face_cmd(DIR_LEFT),), hilbert: (face_cmd(DIR_RIGHT),)})
            sb.actor_msg(depart_id, ILEX_N_UID)
            sb.last_key_wait()
            sb.actor_msg_close()
            sb.se_play(0x0568)
            sb.emit(struct.pack("<H", OP_FADE_OUT_WHITE_Q))
            sb.emit(struct.pack("<H", OP_FADE_WAIT))
            sb.actor_delete(ILEX_CELEBI_UID)
            sb.camera_release(1)
            sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, ACTION_CELEBI_RETURN2_WARP)
            sb.jump("shrine_end")

        # Stage == 4: Return #1 -> Giant Chasm (`0x51F2 = 3`), supporting BOTH Rosa POV & Hilbert POV!
        sb.label("stage_r1")
        sb.work_cmp_const(UNWRITTEN_WORK_PLAYING_HILBERT, 1)
        sb.jump_if(CMP_EQ, "stage_r1_hilbert")
        _emit_stage_r1(ILEX_HILBERT_UID, msg_r1_narrate, msg_r1_prompt, msg_r1_confirm, msg_r1_depart, "r")
        sb.label("stage_r1_hilbert")
        _emit_stage_r1(ILEX_ROSA_UID, msg_r1_narrate_h, msg_r1_prompt_h, msg_r1_confirm_h, msg_r1_depart_h, "h")

        # Stage == 5: Twist #2 + Return #2 -> Accumula Town (`0x51F2 = 4`), supporting BOTH POVs!
        sb.label("stage_r2")
        sb.work_set_const(ILEX_RETURN_PENDING, 0)
        sb.work_cmp_const(UNWRITTEN_WORK_PLAYING_HILBERT, 1)
        sb.jump_if(CMP_EQ, "stage_r2_hilbert")
        _emit_stage_r2(ILEX_HILBERT_UID, msg_r2_prompt, msg_r2_urgent, msg_r2_depart, "r", False)
        sb.label("stage_r2_hilbert")
        _emit_stage_r2(ILEX_ROSA_UID, msg_r2_prompt_h, msg_r2_urgent_h, msg_r2_depart_h, "h", True)

        sb.label("declined")
        sb.system_msg(msg_wait)
        sb.last_key_wait()
        sb.system_msg_close()
        sb.bgm_end()
        sb.camera_release(18)
        sb.follower_release()

        sb.label("shrine_end")
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    shrine_off = _install_entry_trampoline(
        data,
        32,
        bytes.fromhex("2e0034001c000200"),
        _shrine_body,
        "Ilex Shrine scr=32 stage-aware state machine",
        builder_cls=_ShrineBuilder,
    )

    # 6. Defense-in-depth: halt Sada (`scr=33, 34`) and Calem/Xerneas (`scr=36, 37, 38`) entries.
    patched_scr = halt_script_entries(bytes(data), (33, 34, 36, 37, 38))

    # 6b. Append non-triggering companion talk scripts so talking to N, Colress, or Hilbert/Rosa
    #     never runs scr=32's stage_player walk through companion tiles; only Shrine BG (48,87) triggers scr=32.
    def _make_companion_talk(msg_id: int, *, is_narration: bool) -> Callable[[ScriptBuilder], None]:
        def _body(sb: ScriptBuilder) -> None:
            sb.actors_pause()
            sb.se_play()
            sb.face_player()
            if is_narration:
                sb.system_msg(msg_id)
                sb.last_key_wait()
                sb.system_msg_close()
            else:
                sb.parent_actor_msg(msg_id)
                sb.last_key_wait()
                sb.actor_msg_close()
            sb.finish_all()
            sb.actors_unpause()
            sb.halt()
        return _body

    patched_scr, n_talk_scr, _ = _append_script_entry(
        patched_scr, _make_companion_talk(msg_n_talk, is_narration=False)
    )

    def _colress_talk(sb: ScriptBuilder) -> None:
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SILPH_DONE)
        sb.jump_if(CMP_GE, "lit")
        sb.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_HO_OH)
        sb.jump_if(CMP_GE, "kanto")
        sb.parent_actor_msg(msg_colress_dark)
        sb.jump("close")
        sb.label("kanto")
        sb.parent_actor_msg(msg_colress_kanto)
        sb.jump("close")
        sb.label("lit")
        sb.parent_actor_msg(msg_colress_talk)
        sb.label("close")
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    patched_scr, colress_talk_scr, _ = _append_script_entry(patched_scr, _colress_talk)
    patched_scr, companion_talk_scr, _ = _append_script_entry(
        patched_scr, _make_companion_talk(msg_companion_talk, is_narration=True)
    )
    shrine_off += 12

    # 7. Remove Sada, Paradox beasts, Calem/Serena/Xerneas NPCs and triggers from `ent=733`,
    #    then append stage-gated N (`uid=26`), Colress (`uid=27`), and silent Hilbert/Rosa (`uid=28/29`)
    #    with non-triggering talk scripts so only the Shrine BG (48,87) runs scr=32.
    patched_ent, rm_npcs, rm_trgs = filter_entity_table(
        ent_733,
        remove_npc_uids=ILEX_REMOVED_NPC_UIDS,
        remove_trigger_indices=ILEX_REMOVED_TRIGGER_INDICES,
    )
    for npc_rec in (
        make_npc_record(
            uid=ILEX_N_UID,
            obj_id=OBJ_N,
            scr_id=n_talk_scr,
            x=50,
            z=88,
            flag=UNWRITTEN_FLAG_HIDE_ILEX_N,
            direction=DIR_UP,
        ),
        make_npc_record(
            uid=ILEX_COLRESS_UID,
            obj_id=OBJ_COLRESS,
            scr_id=colress_talk_scr,
            x=49,
            z=89,
            flag=UNWRITTEN_FLAG_HIDE_ILEX_COLRESS,
            direction=DIR_UP,
        ),
        make_npc_record(
            uid=ILEX_HILBERT_UID,
            obj_id=OBJ_HILBERT,
            scr_id=companion_talk_scr,
            x=46,
            z=89,
            flag=UNWRITTEN_FLAG_HIDE_ILEX_HILBERT,
            direction=DIR_UP,
        ),
        make_npc_record(
            uid=ILEX_ROSA_UID,
            obj_id=OBJ_ROSA_COMPANION,
            scr_id=companion_talk_scr,
            x=46,
            z=89,
            flag=UNWRITTEN_FLAG_HIDE_ILEX_ROSA,
            direction=DIR_UP,
        ),
    ):
        patched_ent = append_npc_to_entity_table(patched_ent, npc_rec)

    entities = parse_entity_table(patched_ent)
    init = entities["trailer"]
    if len(init) % 6 != 2 or init[-2:] != b"\0\0" or any(
        struct.unpack_from("<H", init, i)[0] == 1 for i in range(0, len(init) - 2, 6)
    ):
        raise ValueError("Unexpected Ilex scene table")
    entities["trailer"] = struct.pack("<HI", 1, len(init)) + init + struct.pack("<4H", ILEX_RETURN_PENDING, 1, 32, 0)
    patched_ent = build_entity_table(entities)
    return patched_scr, patched_txt, patched_ent, {
        "script_id": ILEX_FOREST_SCR,
        "text_bank": ILEX_FOREST_TXT,
        "entity_id": ILEX_FOREST_ENT,
        "shrine_routine_offset": f"0x{shrine_off:04X}",
        "companion_talk_entries": {
            "n": n_talk_scr,
            "colress": colress_talk_scr,
            "companion": companion_talk_scr,
        },
        "appended_msgs": appended_msgs,
        "removed_npcs": rm_npcs,
        "removed_triggers": rm_trgs,
        "halted_entries": [33, 34, 36, 37, 38],
        "entries": len(script_entries(patched_scr)),
    }


# ---------------------------------------------------------------------------
# Patch 6: Johto Villain (Team Flare / Lysandre) & Duplicate Hilbert/Hilda Cleanup
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ZoneCleanupSpec:
    zone_id: int
    name: str
    ent_id: int | None
    scr_id: int
    remove_npc_uids: tuple[int, ...] = ()
    remove_trigger_indices: tuple[int, ...] = ()
    halt_entries: tuple[int, ...] = ()
    # (offset, expected_hex, target_offset) for in-place VMJump bypasses
    jump_patches: tuple[tuple[int, str, int], ...] = ()
    # (offset, expected_hex) for in-place VMHalt
    halt_offsets: tuple[tuple[int, str], ...] = ()
    # (offset, expected_hex, builder, resume_offset) for in-place code replaced by a new routine
    detours: tuple[tuple[int, str, Callable[["ScriptBuilder"], None], int], ...] = ()
    # (uid, x, z) for characters who stand where Unwritten needs a clear path
    move_npcs: tuple[tuple[int, int, int], ...] = ()
    # (entry, builder) routines that run before an entry's original code
    entry_preludes: tuple[tuple[int, Callable[["ScriptBuilder"], None]], ...] = ()


WORK_LAKE_RADIO = 0x5169  # 1 = red Gyarados beaten, 4 = souvenir shop stairs open
WORK_HQ_CLEARED = 0x5167
WORK_HQ_GENERATOR = 0x516F  # 9 = the three Electrode can be fought
WORK_DRAGON_SHRINE = 0x5175  # 1 = the Master's quiz is available


def _open_souvenir_shop_stairs(sb: "ScriptBuilder") -> None:
    sb.work_cmp_const(WORK_LAKE_RADIO, 1)
    sb.jump_if(CMP_LT, "stairs_done")
    sb.work_cmp_const(WORK_LAKE_RADIO, 4)
    sb.jump_if(CMP_GE, "stairs_done")
    sb.work_set_const(WORK_LAKE_RADIO, 4)
    sb.label("stairs_done")


def _arm_hq_generator(sb: "ScriptBuilder") -> None:
    sb.work_cmp_const(WORK_HQ_CLEARED, 1)
    sb.jump_if(CMP_GE, "generator_done")
    sb.work_set_const(WORK_HQ_GENERATOR, 9)
    sb.label("generator_done")


def _report_dead_transmitter(sb: "ScriptBuilder") -> None:
    sb.system_msg(5)
    sb.last_key_wait()
    sb.system_msg_close()


def _open_dragon_shrine_quiz(sb: "ScriptBuilder") -> None:
    sb.work_cmp_const(WORK_DRAGON_SHRINE, 0)
    sb.jump_if(CMP_NE, "quiz_done")
    sb.work_set_const(WORK_DRAGON_SHRINE, 1)
    sb.label("quiz_done")


JOHTO_CLEANUP_SPECS: tuple[ZoneCleanupSpec, ...] = (
    ZoneCleanupSpec(
        zone_id=390,
        name="Hilbert's House",
        ent_id=None,
        scr_id=780,
        # Mom's talk used to send N to Nuvema Town; he is in Johto with Rosa.
        jump_patches=((0x02E8, "0900144108000300", 0x0311),),
    ),
    ZoneCleanupSpec(
        zone_id=1024,
        name="Olivine City",
        ent_id=637,
        scr_id=1331,
        remove_npc_uids=(8,),
        remove_trigger_indices=(5,),
        halt_entries=(19,),
    ),
    ZoneCleanupSpec(
        zone_id=1044,
        name="Ecruteak City",
        ent_id=657,
        scr_id=1371,
        remove_npc_uids=(3, 4),
        remove_trigger_indices=(3,),
        halt_entries=(11,),
        # The south road opens with Morty's Badge instead of N's old Bell Tower tour.
        jump_patches=((0x0287, "1900075106001f000006000000", 0x0294),),
    ),
    ZoneCleanupSpec(
        zone_id=1094,
        name="Ecruteak Pagoda Path",
        ent_id=707,
        scr_id=1471,
        remove_npc_uids=(3,),
    ),
    ZoneCleanupSpec(
        zone_id=1096,
        name="Bell Tower Woods",
        ent_id=709,
        scr_id=1475,
        remove_npc_uids=(0,),
        remove_trigger_indices=(0,),
        halt_entries=(1,),
    ),
    ZoneCleanupSpec(
        zone_id=1099,
        name="Bell Tower Barrier Station",
        ent_id=712,
        scr_id=1481,
        remove_npc_uids=(1,),
        remove_trigger_indices=(2, 3),
        halt_entries=(5,),
    ),
    ZoneCleanupSpec(
        zone_id=1211,
        name="Bell Tower Lower Floor",
        ent_id=824,
        scr_id=1705,
        remove_npc_uids=(2, 3, 4, 5),
        remove_trigger_indices=(0,),
        halt_entries=(4,),
    ),
    ZoneCleanupSpec(
        zone_id=1215,
        name="Bell Tower Upper Floor",
        ent_id=828,
        scr_id=1713,
        remove_npc_uids=(0, 1, 2),
        remove_trigger_indices=(0,),
        halt_entries=(2,),
    ),
    ZoneCleanupSpec(
        zone_id=1050,
        name="Route 42",
        ent_id=663,
        scr_id=1383,
        remove_npc_uids=(5, 6),
        remove_trigger_indices=(0,),
        halt_entries=(8,),
    ),
    ZoneCleanupSpec(
        zone_id=1051,
        name="Mahogany Town",
        ent_id=664,
        scr_id=1385,
        # The RageCandyBar toll is the Hideout's old road block; Unwritten gates this road itself.
        remove_trigger_indices=(0,),
        halt_entries=(5,),
        move_npcs=((2, 141, 57),),
    ),
    ZoneCleanupSpec(
        zone_id=1053,
        name="Lake of Rage",
        ent_id=666,
        scr_id=1389,
        remove_npc_uids=(7, 8),
        halt_entries=(7, 8),
        jump_patches=((0x0158, "2400e4356b0007006b000800", 0x0164),),
    ),
    ZoneCleanupSpec(
        zone_id=1153,
        name="Mahogany Souvenir Shop",
        ent_id=766,
        scr_id=1589,
        remove_npc_uids=(6, 7),
        halt_entries=(3,),
        entry_preludes=((4, _open_souvenir_shop_stairs),),
    ),
    ZoneCleanupSpec(
        zone_id=1055,
        name="Blackthorn City",
        ent_id=668,
        scr_id=1393,
        # uid 3 guards the Gym door until Clair comes back from the Den, which needs her Badge here.
        remove_npc_uids=(3,),
        jump_patches=(
            # No Radio Tower takeover call after the eighth Badge.
            (0x0133, "2500693f10801900108001001f0005", 0x0159),
            # `_blackthorn_init_wrapper` owns the townspeople flags.
            (0x0188, "24000036230001362300b73f", 0x0190),
        ),
    ),
    ZoneCleanupSpec(
        zone_id=1172,
        name="Blackthorn Gym",
        ent_id=None,
        scr_id=1627,
        jump_patches=((0x01E2, "280078510100", 0x01E8),),
    ),
    ZoneCleanupSpec(
        zone_id=1182,
        name="Dragon's Den",
        ent_id=795,
        scr_id=1647,
        remove_npc_uids=(7,),
        remove_trigger_indices=(0,),
    ),
    ZoneCleanupSpec(
        zone_id=1183,
        name="Dragon Shrine",
        ent_id=796,
        scr_id=1649,
        remove_npc_uids=(3, 4, 5, 6),
        remove_trigger_indices=(0,),
        halt_entries=(4,),
        entry_preludes=((5, _open_dragon_shrine_quiz),),
    ),
    ZoneCleanupSpec(
        zone_id=1038,
        name="Azalea Town",
        ent_id=651,
        scr_id=1359,
        remove_npc_uids=(8, 9, 10, 12, 13, 16),
        remove_trigger_indices=(0, 1, 2),
        halt_entries=(13, 14, 16, 17, 18, 19),
    ),
    ZoneCleanupSpec(
        zone_id=1123,
        name="Slowpoke Well B1F",
        ent_id=736,
        scr_id=1529,
        remove_npc_uids=(2, 3, 4, 5, 8, 9, 13),
        halt_entries=(4, 6),
    ),
    ZoneCleanupSpec(
        zone_id=1040,
        name="Goldenrod City",
        ent_id=653,
        scr_id=1363,
        remove_npc_uids=(7, 8, 9, 10, 11, 12, 13, 14, 22, 23),
        remove_trigger_indices=(0, 1),
        halt_entries=(20, 22, 30, 38, 39, 40),
    ),
    ZoneCleanupSpec(
        zone_id=1145,
        name="Goldenrod Radio Tower 1F",
        ent_id=758,
        scr_id=1573,
        remove_npc_uids=(3, 4, 5, 6),
        remove_trigger_indices=(0, 1, 2, 3),
        halt_entries=(5, 6, 7, 8, 9, 11),
        jump_patches=((0x01E7, "1900785114001f000474000000", 0x0268),),
    ),
    ZoneCleanupSpec(
        zone_id=1146,
        name="Goldenrod Gym",
        ent_id=None,
        scr_id=1575,
        halt_offsets=((0x03DB, "190065510200"),),
    ),
    ZoneCleanupSpec(
        zone_id=1148,
        name="Goldenrod Underground Path",
        ent_id=761,
        scr_id=1579,
        remove_npc_uids=(8, 9, 10, 11, 12),
        remove_trigger_indices=(0,),
        halt_entries=(8,),
    ),
    ZoneCleanupSpec(
        zone_id=1159,
        name="Mahogany HQ B1F",
        ent_id=772,
        scr_id=1601,
        remove_npc_uids=(5, 6, 7, 8),
        remove_trigger_indices=(1, 2, 3, 4, 5),
        halt_entries=(2, 3, 4, 5, 6),
    ),
    ZoneCleanupSpec(
        zone_id=1160,
        name="Mahogany HQ B2F",
        ent_id=773,
        scr_id=1603,
        remove_npc_uids=(0, 1, 2, 4, 5, 6, 7, 8, 15, 16, 17, 18),
        remove_trigger_indices=(0, 1, 2, 3, 4, 5, 6),
        halt_entries=(2, 3, 4, 6, 11, 13, 16, 17),
        halt_offsets=((0x0796, "19006f510800"),),
        # Calem used to walk in and announce that the transmitter had stopped.
        detours=((0x04D3, "6400ff0041040000", _report_dead_transmitter, 0x05A6),),
        entry_preludes=((1, _arm_hq_generator),),
    ),
    ZoneCleanupSpec(
        zone_id=1161,
        name="Mahogany HQ B3F",
        ent_id=774,
        scr_id=1605,
        remove_npc_uids=(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 15, 16),
        remove_trigger_indices=(0, 1),
        halt_entries=(2, 3, 4, 5, 6, 7, 8, 14),
    ),
    ZoneCleanupSpec(
        zone_id=1190,
        name="Radio Tower 2F",
        ent_id=803,
        scr_id=1663,
        remove_npc_uids=(6, 7, 8, 9),
        jump_patches=((0x01F0, "1900785114001f00041b000000", 0x0218),),
    ),
    ZoneCleanupSpec(
        zone_id=1191,
        name="Radio Tower 3F",
        ent_id=804,
        scr_id=1665,
        remove_npc_uids=(2, 3, 4, 5, 6, 7),
        halt_entries=(6,),
        jump_patches=((0x0194, "1900785114001f000430000000", 0x01D1),),
    ),
    ZoneCleanupSpec(
        zone_id=1192,
        name="Radio Tower 4F",
        ent_id=805,
        scr_id=1667,
        remove_npc_uids=(5, 6),
        halt_entries=(9,),
        jump_patches=((0x01B7, "1900785114001f00041b000000", 0x01DF),),
    ),
    ZoneCleanupSpec(
        zone_id=1193,
        name="Radio Tower 5F",
        ent_id=806,
        scr_id=1669,
        remove_npc_uids=(1, 2, 3, 4),
        remove_trigger_indices=(0,),
        halt_entries=(6, 9, 10, 11),
        jump_patches=(
            (0x007E, "1900785109001f00001d000000", 0x00A8),
            (0x03E0, "190078510c001f000508000000", 0x042E),
        ),
    ),
    ZoneCleanupSpec(
        zone_id=1194,
        name="Radio Tower 6F Observation Deck",
        ent_id=807,
        scr_id=1671,
        remove_npc_uids=(0, 1, 2, 3, 4, 5, 6, 7, 8),
        halt_entries=(3, 4, 5, 6, 7, 8, 9, 10, 11),
    ),
    ZoneCleanupSpec(
        zone_id=1195,
        name="Goldenrod Underground Warehouse",
        ent_id=808,
        scr_id=1673,
        remove_npc_uids=(24, 25, 26, 27, 28, 29),
        jump_patches=((0x05D8, "1900785114001f000413000000", 0x05F8),),
    ),
    ZoneCleanupSpec(
        zone_id=1196,
        name="Radio Tower Basement",
        ent_id=809,
        scr_id=1675,
        remove_npc_uids=(3, 4, 5),
        jump_patches=((0x0101, "1900785114001f000428000000", 0x0136),),
    ),
    ZoneCleanupSpec(
        zone_id=1216,
        name="Bell Tower Summit",
        ent_id=829,
        scr_id=1715,
        remove_npc_uids=(0, 1, 2),
        remove_trigger_indices=(0,),
        halt_entries=(1, 2, 3, 4),
        jump_patches=(
            (0x0945, "19007d5106001f000042000000", 0x0994),
            (0x0998, "19007e5105001f000011000000", 0x09A5),
        ),
    ),
)


def _prepend_to_entry(script: bytes, entry_1based: int, build_prelude: Callable[[ScriptBuilder], None]) -> bytes:
    data = bytearray(script)
    old_off = entry_offset(data, entry_1based - 1)
    new_off = _align4(data)
    sb = ScriptBuilder()
    build_prelude(sb)
    sb.jump_abs(old_off)
    data.extend(sb.finalize(new_off))
    _set_entry_offset(data, entry_1based, new_off)
    return bytes(data)


def _detour(
    script: bytes,
    at: int,
    expected: bytes,
    build_detour: Callable[[ScriptBuilder], None],
    resume: int,
    label: str,
) -> bytes:
    data = bytearray(script)
    new_off = _align4(data)
    sb = ScriptBuilder()
    build_detour(sb)
    sb.jump_abs(resume)
    data.extend(sb.finalize(new_off))
    _patch_jump(data, at, expected, new_off, label)
    return bytes(data)


def move_entity_npcs(blob: bytes, moves: Iterable[tuple[int, int, int]]) -> bytes:
    """Reposition NPCs by `uid`, keeping every other field."""
    parsed = parse_entity_table(blob)
    targets = {uid: (x, z) for uid, x, z in moves}
    npcs = []
    for rec in parsed["npcs"]:
        rec = bytearray(rec)
        target = targets.pop(struct.unpack_from("<H", rec, 0)[0], None)
        if target is not None:
            struct.pack_into("<2H", rec, 28, *target)
        npcs.append(bytes(rec))
    if targets:
        raise ValueError(f"Expected NPC UIDs not present in entity table: {sorted(targets)}")
    parsed["npcs"] = npcs
    return build_entity_table(parsed)


def apply_zone_cleanup(
    spec: ZoneCleanupSpec,
    vol2_scripts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Apply one `ZoneCleanupSpec` to `vol2_scripts` and `vol2_entities` in place."""
    scr_buf = bytearray(vol2_scripts[spec.scr_id])
    for at, expected_hex, target in spec.jump_patches:
        _patch_jump(scr_buf, at, bytes.fromhex(expected_hex), target, f"{spec.name} scr={spec.scr_id}")
    for at, expected_hex in spec.halt_offsets:
        _expect_bytes(scr_buf, at, bytes.fromhex(expected_hex), f"{spec.name} scr={spec.scr_id}")
        struct.pack_into("<H", scr_buf, at, OP_HALT)
    patched_scr = halt_script_entries(bytes(scr_buf), spec.halt_entries) if spec.halt_entries else bytes(scr_buf)
    for at, expected_hex, build_detour, resume in spec.detours:
        patched_scr = _detour(patched_scr, at, bytes.fromhex(expected_hex), build_detour, resume, spec.name)
    for entry, build_prelude in spec.entry_preludes:
        patched_scr = _prepend_to_entry(patched_scr, entry, build_prelude)
    vol2_scripts[spec.scr_id] = patched_scr

    rm_npcs = 0
    rm_trgs = 0
    if spec.ent_id is not None and (spec.remove_npc_uids or spec.remove_trigger_indices):
        patched_ent, rm_npcs, rm_trgs = filter_entity_table(
            vol2_entities[spec.ent_id],
            remove_npc_uids=spec.remove_npc_uids,
            remove_trigger_indices=spec.remove_trigger_indices,
        )
        vol2_entities[spec.ent_id] = patched_ent
    if spec.ent_id is not None and spec.move_npcs:
        vol2_entities[spec.ent_id] = move_entity_npcs(vol2_entities[spec.ent_id], spec.move_npcs)

    return {
        "zone_id": spec.zone_id,
        "name": spec.name,
        "script_id": spec.scr_id,
        "entity_id": spec.ent_id,
        "removed_npcs": rm_npcs,
        "removed_triggers": rm_trgs,
        "halted_entries": list(spec.halt_entries),
        "entries": len(script_entries(patched_scr)),
    }


# Base BB2 lines that name characters or events Unwritten does not have: (text bank, message) -> string key.
JOHTO_REWORDED_LINES: dict[int, dict[int, str]] = {
    713: {12: "JOHTO_GOLDENROD_WHITE_COAT_TEXT"},
    717: {57: "JOHTO_ECRUTEAK_AZ_TEXT"},
    724: {9: "JOHTO_MAHOGANY_LAKE_RADIO_TEXT"},
    727: {4: "JOHTO_ROUTE44_AZ_WAVES_TEXT", 5: "JOHTO_ROUTE44_AZ_POWER_TEXT"},
    773: {
        7: "JOHTO_THEATER_GRUNT_ERRAND_TEXT",
        77: "JOHTO_THEATER_CLEAR_BELL_TEXT",
        78: "JOHTO_THEATER_CLEAR_BELL_TEXT",
    },
    826: {5: "JOHTO_MAHOGANY_SHOP_GRUNT_TEXT"},
    827: {0: "JOHTO_ROUTE43_GATE_GUARD_TEXT"},
    856: {16: "JOHTO_DRAGON_SHRINE_MASTER_TEXT"},
}


def patch_johto_cleanup(
    vol2_scripts: list[bytes],
    vol2_entities: list[bytes],
    vol2_texts: list[bytes],
) -> dict:
    """Remove Base BB2's other Johto campaign wherever it contradicts Unwritten or blocks its route."""
    zones = [apply_zone_cleanup(spec, vol2_scripts, vol2_entities) for spec in JOHTO_CLEANUP_SPECS]
    for bank, lines in JOHTO_REWORDED_LINES.items():
        if (last := max(lines)) >= _text_entry_count(vol2_texts[bank]):
            raise ValueError(f"Text bank {bank} has no message {last}")
        vol2_texts[bank] = patch_gen5_dialogue_table(vol2_texts[bank], {i: _SCENE_STRINGS[k] for i, k in lines.items()})
    return {
        "zones_patched": len(zones),
        "total_removed_npcs": sum(z["removed_npcs"] for z in zones),
        "total_removed_triggers": sum(z["removed_triggers"] for z in zones),
        "zones": zones,
    }


# ---------------------------------------------------------------------------
# Patch 7: 5-Stage Johto Investigation & Dragon's Den Hilbert Reunion
# ---------------------------------------------------------------------------


def patch_olivine_harbor_clue(scr_1333: bytes, txt_698: bytes) -> tuple[bytes, bytes, dict]:
    """Clue #1 (`z=1025`, `scr=1333`): Olivine Harbor N split-up (`scr=3/4`, `uid=1`) + Sailor witness (`scr=5`)."""
    new_txt, (msg_clue, msg_n_olivine) = _append_texts(
        txt_698,
        (OLIVINE_HARBOR_CLUE_TEXT, OLIVINE_HARBOR_N_TEXT),
    )
    data = bytearray(scr_1333)

    def _clue_body(sb: ScriptBuilder, fallback: str) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, fallback)
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.parent_actor_msg(msg_clue)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.flag_set(UNWRITTEN_FLAG_CLUE_OLIVINE)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    routine_off = _install_entry_trampoline(
        data,
        5,
        bytes.fromhex("2e00a6004705"),
        _clue_body,
        "Olivine Harbor scr=1333 entry 5 clue",
    )

    # Wire Olivine Harbor N (`uid=1`, `obj=103`, `flag=0x3F60`, `scr=4`) via `scr=3` init (fail closed).
    scr3_off = entry_offset(data, 2)
    scr4_off = entry_offset(data, 3)
    _expect_bytes(data, scr3_off, bytes.fromhex("2300603f0200"), "Olivine Harbor scr=1333 entry 3 N init")
    _expect_bytes(data, scr4_off, struct.pack("<H", OP_HALT), "Olivine Harbor scr=1333 entry 4 N talk")
    n_init_off = _align4(data)
    sb_init = ScriptBuilder()
    sb_init.flag_set(FLAG_HIDE_OLIVINE_N)
    sb_init.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
    sb_init.jump_if(CMP_NE, "ol_init_end")
    sb_init.flag_get(UNWRITTEN_FLAG_N_SEEN_OLIVINE, 0x8010)
    sb_init.work_cmp_const(0x8010, 1)
    sb_init.jump_if(CMP_EQ, "ol_init_end")
    sb_init.flag_reset(FLAG_HIDE_OLIVINE_N)
    sb_init.label("ol_init_end")
    sb_init.halt()
    data.extend(sb_init.finalize(n_init_off))
    struct.pack_into("<Hi", data, scr3_off, OP_JUMP, n_init_off - (scr3_off + 6))

    from tools.story.cinematic_director import (
        SHOT_CLOSEUP,
        SHOT_WIDE,
        CinematicScriptBuilder,
        face_cmd,
        walk_cmd,
    )

    n_talk_off = _align4(data)
    sb_n = CinematicScriptBuilder()
    sb_n.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
    sb_n.jump_if(CMP_NE, "ol_n_exit")
    sb_n.actors_pause()
    sb_n.se_play()
    sb_n.stage_player(60, 55, DIR_UP, speed=8, axis=0)
    sb_n.camera_take_control()
    sb_n.camera_pan(60, 52.5, y_fx=65536, frames=22, distance=SHOT_WIDE)
    sb_n.sleep(8)
    sb_n.camera_pan(60, 54.5, y_fx=65536, frames=18, distance=SHOT_CLOSEUP)
    sb_n.actor_move(1, (face_cmd(DIR_DOWN, step_in_place=True), (MOV_EXMARK, 1)))
    sb_n.actor_move_wait()
    sb_n.actor_msg(msg_n_olivine, 1)
    sb_n.last_key_wait()
    sb_n.actor_msg_close()
    # N steps south onto the open pier lane (z=56), clearing both Rosa (60,55) and the
    # Cianwood Ferry Sailor (55,54), then jogs west to x=48 and north into Olivine City's harbor gate (48,47).
    sb_n.choreograph({
        1: (
            walk_cmd(DIR_LEFT, 2, speed="jog"),
            walk_cmd(DIR_DOWN, 2, speed="jog"),
            walk_cmd(DIR_LEFT, 10, speed="jog"),
            walk_cmd(DIR_UP, 8, speed="jog"),
        ),
        ACTOR_UID_PLAYER: ((MOV_WAIT_8F, 1), face_cmd(DIR_LEFT)),
    })
    sb_n.actor_delete(1)
    sb_n.flag_set(FLAG_HIDE_OLIVINE_N)
    sb_n.flag_set(UNWRITTEN_FLAG_N_SEEN_OLIVINE)
    sb_n.flag_set(UNWRITTEN_FLAG_CLUE_OLIVINE)
    sb_n.camera_release(20)
    sb_n.finish_all()
    sb_n.actors_unpause()
    sb_n.label("ol_n_exit")
    sb_n.halt()
    data.extend(sb_n.finalize(n_talk_off))
    _set_entry_offset(data, 4, n_talk_off)

    return bytes(data), new_txt, {
        "zone_id": 1025,
        "script_id": OLIVINE_HARBOR_SCR,
        "text_bank": OLIVINE_HARBOR_TXT,
        "flag_clue": f"0x{UNWRITTEN_FLAG_CLUE_OLIVINE:04X}",
        "routine_offset": f"0x{routine_off:04X}",
        "n_init_offset": f"0x{n_init_off:04X}" if n_init_off is not None else None,
        "n_talk_offset": f"0x{n_talk_off:04X}" if n_talk_off is not None else None,
        "appended_msgs": [msg_clue, msg_n_olivine],
        "entries": len(script_entries(bytes(data))),
    }


def patch_ecruteak_and_burned_tower_clue(
    scr_1371: bytes,
    txt_717: bytes,
    scr_1467: bytes,
    txt_765: bytes,
    ent_705: bytes | None = None,
) -> tuple[bytes, bytes, bytes, bytes, dict]:
    """Clue #2 (`z=1044` Ecruteak Sage + `z=1092` Burned Tower 1F Eusine + N rendezvous #1)."""
    new_txt_ec, (msg_ec,) = _append_texts(txt_717, (ECRUTEAK_CLUE_TEXT,))
    ec_data = bytearray(scr_1371)

    def _ec_body(sb: ScriptBuilder, fallback: str) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, fallback)
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.parent_actor_msg(msg_ec)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.flag_set(UNWRITTEN_FLAG_CLUE_ECRUTEAK)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    ec_off = _install_entry_trampoline(
        ec_data,
        15,
        bytes.fromhex("2e00a60047057400"),
        _ec_body,
        "Ecruteak City scr=1371 Sage entry 15 clue",
    )

    new_txt_bt, (msg_bt, msg_bt_n) = _append_texts(txt_765, (BURNED_TOWER_CLUE_TEXT, BURNED_TOWER_N_TEXT))
    bt_data = bytearray(scr_1467)

    def _bt_body(sb: ScriptBuilder, fallback: str) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, fallback)
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.parent_actor_msg(msg_bt)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.flag_set(UNWRITTEN_FLAG_CLUE_ECRUTEAK)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    bt_off = _install_entry_trampoline(
        bt_data,
        1,
        bytes.fromhex("2e00a60047057400"),
        _bt_body,
        "Burned Tower 1F scr=1467 entry 1 clue",
    )

    info: dict = {
        "ecruteak_zone": 1044,
        "ecruteak_script": ECRUTEAK_CITY_SCR,
        "ecruteak_text": ECRUTEAK_CITY_TXT,
        "ecruteak_offset": f"0x{ec_off:04X}",
        "burned_tower_zone": 1092,
        "burned_tower_script": BURNED_TOWER_1F_SCR,
        "burned_tower_text": BURNED_TOWER_1F_TXT,
        "burned_tower_offset": f"0x{bt_off:04X}",
        "flag_clue": f"0x{UNWRITTEN_FLAG_CLUE_ECRUTEAK:04X}",
        "appended_msgs": [msg_ec, msg_bt, msg_bt_n],
    }

    # Place N (`uid=9`, `obj=103`, `flag=0x3E29`, `scr=5`) inside Burned Tower 1F during Act III.
    if len(script_entries(bytes(bt_data))) >= 5:
        init4_off = entry_offset(bt_data, 3)
        scr5_off = entry_offset(bt_data, 4)
        if bt_data[init4_off : init4_off + 8] == bytes.fromhex("2400c7352400cc35") and bt_data[scr5_off : scr5_off + 2] == struct.pack("<H", OP_HALT):
            bt_init_off = _align4(bt_data)
            sb_init = ScriptBuilder()
            sb_init.emit(bytes.fromhex("2400c7352400cc35"))
            sb_init.flag_set(UNWRITTEN_FLAG_HIDE_BT_N)
            sb_init.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
            sb_init.jump_if(CMP_NE, "bt_init_ret")
            sb_init.flag_get(UNWRITTEN_FLAG_N_SEEN_BT, 0x8010)
            sb_init.work_cmp_const(0x8010, 1)
            sb_init.jump_if(CMP_EQ, "bt_init_ret")
            sb_init.flag_reset(UNWRITTEN_FLAG_HIDE_BT_N)
            sb_init.label("bt_init_ret")
            sb_init.jump_abs(init4_off + 8)
            bt_data.extend(sb_init.finalize(bt_init_off))
            struct.pack_into("<HiH", bt_data, init4_off, OP_JUMP, bt_init_off - (init4_off + 6), OP_NOP)

            from tools.story.cinematic_director import (
                SHOT_CLOSEUP,
                SHOT_WIDE,
                CinematicScriptBuilder,
                face_cmd,
                walk_cmd,
            )

            bt_n_off = _align4(bt_data)
            sb_n = CinematicScriptBuilder()
            sb_n.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
            sb_n.jump_if(CMP_NE, "bt_n_exit")
            sb_n.actors_pause()
            sb_n.se_play()
            # Stage player shoulder-to-shoulder at (24, 31) facing LEFT so N's exit lane
            # south to WARP[0] (23, 34) is 100% clear with zero overlap!
            sb_n.stage_player(24, 31, DIR_LEFT, speed=8, axis=0)
            sb_n.camera_take_control()
            sb_n.camera_pan(23, 28, frames=22, distance=SHOT_WIDE)
            sb_n.sleep(8)
            sb_n.camera_pan(23.5, 31, frames=18, distance=SHOT_CLOSEUP)
            sb_n.actor_move(BURNED_TOWER_N_UID, (face_cmd(DIR_RIGHT, step_in_place=True), (MOV_EXMARK, 1)))
            sb_n.actor_move_wait()
            sb_n.actor_msg(msg_bt_n, BURNED_TOWER_N_UID)
            sb_n.last_key_wait()
            sb_n.actor_msg_close()
            # N turns south and walks straight out Burned Tower's front doorway WARP[0] (23, 34)
            # while Rosa turns DOWN watching him leave.
            sb_n.choreograph({
                BURNED_TOWER_N_UID: (walk_cmd(DIR_DOWN, 3, speed="jog"),),
                ACTOR_UID_PLAYER: ((MOV_WAIT_8F, 1), face_cmd(DIR_DOWN)),
            })
            sb_n.actor_delete(BURNED_TOWER_N_UID)
            sb_n.flag_set(UNWRITTEN_FLAG_HIDE_BT_N)
            sb_n.flag_set(UNWRITTEN_FLAG_N_SEEN_BT)
            sb_n.flag_set(UNWRITTEN_FLAG_CLUE_ECRUTEAK)
            sb_n.camera_release(20)
            sb_n.finish_all()
            sb_n.actors_unpause()
            sb_n.label("bt_n_exit")
            sb_n.halt()
            bt_data.extend(sb_n.finalize(bt_n_off))
            _set_entry_offset(bt_data, 5, bt_n_off)

            info["burned_tower_n_init_offset"] = f"0x{bt_init_off:04X}"
            info["burned_tower_n_talk_offset"] = f"0x{bt_n_off:04X}"

    if ent_705 is not None:
        bt_n_npc = make_npc_record(
            uid=BURNED_TOWER_N_UID,
            obj_id=OBJ_N,
            scr_id=5,
            x=23,
            z=31,
            flag=UNWRITTEN_FLAG_HIDE_BT_N,
            direction=DIR_UP,  # Facing north straight down into the charred central pit
        )
        info["patched_bt_entity"] = append_npc_to_entity_table(ent_705, bt_n_npc)
        info["burned_tower_n_uid"] = BURNED_TOWER_N_UID

    return bytes(ec_data), new_txt_ec, bytes(bt_data), new_txt_bt, info


def patch_radio_tower_signal_clue(
    scr_1671: bytes,
    txt_867: bytes,
    ent_807: bytes,
) -> tuple[bytes, bytes, bytes, dict]:
    """Clue #3 (`z=1194` Radio Tower 6F): Colress (`uid=9`, `scr=3`) + N rendezvous #2 (`uid=10`, `scr=4`).

    Runs AFTER Stage 2C `patch_johto_cleanup` removes all 9 Lysandre/Flare actors (`0..8`)
    and halts entries `3..11`. Reuses halted entry `3` for Colress, entry `4` for N,
    and entry `8` (Type 2 zone-change init) to show N during Act III.
    """
    new_txt, (msg_clue, msg_early, msg_radio_n) = _append_texts(
        txt_867,
        (RADIO_TOWER_COLRESS_CLUE_TEXT, RADIO_TOWER_COLRESS_EARLY_TEXT, RADIO_TOWER_N_TEXT),
    )

    data = bytearray(scr_1671)
    scr3_off = entry_offset(data, 2)
    _expect_bytes(data, scr3_off, struct.pack("<H", OP_HALT), "Radio Tower 6F scr=1671 halted entry 3")

    from tools.story.cinematic_director import (
        SHOT_CLOSEUP,
        SHOT_STANDARD,
        CinematicScriptBuilder,
        face_cmd,
        walk_cmd,
    )

    routine_off = _align4(data)
    sb = CinematicScriptBuilder()
    sb.actors_pause()
    sb.se_play()
    sb.stage_player(24, 12, DIR_UP, speed=8, axis=0)
    sb.camera_take_control()
    sb.camera_pan(24, 11.5, frames=16, distance=SHOT_CLOSEUP)
    sb.actor_move(RADIO_TOWER_COLRESS_UID, (face_cmd(DIR_DOWN, step_in_place=True), (MOV_EXMARK, 1)))
    sb.actor_move_wait()
    sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
    sb.jump_if(CMP_NE, "early")
    sb.actor_msg(msg_clue, RADIO_TOWER_COLRESS_UID)
    sb.flag_set(UNWRITTEN_FLAG_CLUE_RADIO)
    sb.jump("done")
    sb.label("early")
    sb.actor_msg(msg_early, RADIO_TOWER_COLRESS_UID)
    sb.label("done")
    sb.last_key_wait()
    sb.actor_msg_close()
    sb.camera_release(16)
    sb.finish_all()
    sb.actors_unpause()
    sb.halt()
    data.extend(sb.finalize(routine_off))

    struct.pack_into("<Hi", data, scr3_off, OP_JUMP, routine_off - (scr3_off + 6))

    # Reuse halted entry 4 (N talk) and entry 8 (Type 2 zone-change init) for N rendezvous #2.
    scr4_off = entry_offset(data, 3)
    scr8_off = entry_offset(data, 7)
    _expect_bytes(data, scr4_off, struct.pack("<H", OP_HALT), "Radio Tower 6F scr=1671 halted entry 4")
    _expect_bytes(data, scr8_off, struct.pack("<H", OP_HALT), "Radio Tower 6F scr=1671 halted entry 8")

    n_talk_off = _align4(data)
    sb_n = CinematicScriptBuilder()
    sb_n.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
    sb_n.jump_if(CMP_NE, "rt_n_exit")
    sb_n.actors_pause()
    sb_n.se_play()
    # Stage player at (26, 13) facing RIGHT eye-to-eye with N (27, 13) [<], keeping the entire
    # East Walkway (x=27, z=13..21) clear for N's departure while framing Colress (24, 11) too!
    sb_n.stage_player(26, 13, DIR_RIGHT, speed=8, axis=0)
    sb_n.follower_recall()
    sb_n.camera_take_control()
    sb_n.camera_pan(25.5, 12.2, frames=20, distance=SHOT_STANDARD)
    sb_n.choreograph({
        RADIO_TOWER_N_UID: (face_cmd(DIR_LEFT, step_in_place=True), (MOV_EXMARK, 1), (MOV_ELLIPSIS, 1)),
        RADIO_TOWER_COLRESS_UID: ((MOV_WAIT_8F, 1), face_cmd(DIR_DOWN)),
    })
    sb_n.sleep(8)
    sb_n.actor_msg(msg_radio_n, RADIO_TOWER_N_UID)
    sb_n.last_key_wait()
    sb_n.actor_msg_close()
    # N jogs straight south down East Walkway (x=27, z=13..21, dz=+8 clears 400x240 widescreen)
    # while Rosa & Colress turn DOWN watching him head out for Blackthorn.
    sb_n.choreograph({
        RADIO_TOWER_N_UID: (walk_cmd(DIR_DOWN, 8, speed="jog"),),
        ACTOR_UID_PLAYER: ((MOV_WAIT_8F, 1), face_cmd(DIR_DOWN)),
        RADIO_TOWER_COLRESS_UID: ((MOV_WAIT_8F, 1), face_cmd(DIR_DOWN)),
    })
    sb_n.actor_delete(RADIO_TOWER_N_UID)
    sb_n.actor_move(RADIO_TOWER_COLRESS_UID, (face_cmd(DIR_UP),))
    sb_n.actor_move_wait()
    sb_n.flag_set(UNWRITTEN_FLAG_HIDE_RADIO_N)
    sb_n.flag_set(UNWRITTEN_FLAG_N_SEEN_RADIO)
    sb_n.flag_set(UNWRITTEN_FLAG_CLUE_RADIO)
    sb_n.camera_release(20)
    sb_n.follower_release()
    sb_n.finish_all()
    sb_n.actors_unpause()
    sb_n.label("rt_n_exit")
    sb_n.halt()
    data.extend(sb_n.finalize(n_talk_off))
    struct.pack_into("<Hi", data, scr4_off, OP_JUMP, n_talk_off - (scr4_off + 6))

    n_init_off = _align4(data)
    sb_init = ScriptBuilder()
    sb_init.flag_set(UNWRITTEN_FLAG_HIDE_RADIO_N)
    sb_init.flag_reset(UNWRITTEN_FLAG_HIDE_RADIO_COLRESS)
    sb_init.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_HILBERT_FOUND)
    sb_init.jump_if(CMP_GE, "rt_hide_colress")
    sb_init.flag_get(UNWRITTEN_FLAG_ICE_PATH_AMBUSH_DONE, 0x8010)
    sb_init.work_cmp_const(0x8010, 1)
    sb_init.jump_if(CMP_EQ, "rt_hide_colress")
    sb_init.jump("rt_check_n")
    sb_init.label("rt_hide_colress")
    sb_init.flag_set(UNWRITTEN_FLAG_HIDE_RADIO_COLRESS)
    sb_init.label("rt_check_n")
    sb_init.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
    sb_init.jump_if(CMP_NE, "rt_init_end")
    sb_init.flag_get(UNWRITTEN_FLAG_N_SEEN_RADIO, 0x8010)
    sb_init.work_cmp_const(0x8010, 1)
    sb_init.jump_if(CMP_EQ, "rt_init_end")
    sb_init.flag_reset(UNWRITTEN_FLAG_HIDE_RADIO_N)
    sb_init.label("rt_init_end")
    sb_init.halt()
    data.extend(sb_init.finalize(n_init_off))
    struct.pack_into("<Hi", data, scr8_off, OP_JUMP, n_init_off - (scr8_off + 6))

    colress_npc = make_npc_record(
        uid=RADIO_TOWER_COLRESS_UID,
        obj_id=OBJ_COLRESS,
        scr_id=3,
        x=24,
        z=11,
        flag=UNWRITTEN_FLAG_HIDE_RADIO_COLRESS,
        direction=DIR_UP,  # Centered on the North Balcony Overlook studying the transmitter
    )
    radio_n_npc = make_npc_record(
        uid=RADIO_TOWER_N_UID,
        obj_id=OBJ_N,
        scr_id=4,
        x=27,
        z=13,
        flag=UNWRITTEN_FLAG_HIDE_RADIO_N,
        direction=DIR_LEFT,  # Upper Promenade diagonal facing toward Colress & the overlook
    )
    new_ent = append_npc_to_entity_table(ent_807, colress_npc)
    new_ent = append_npc_to_entity_table(new_ent, radio_n_npc)

    return bytes(data), new_txt, new_ent, {
        "zone_id": 1194,
        "script_id": RADIO_TOWER_6F_SCR,
        "text_bank": RADIO_TOWER_6F_TXT,
        "entity_id": RADIO_TOWER_6F_ENT,
        "colress_uid": RADIO_TOWER_COLRESS_UID,
        "n_uid": RADIO_TOWER_N_UID,
        "flag_clue": f"0x{UNWRITTEN_FLAG_CLUE_RADIO:04X}",
        "routine_offset": f"0x{routine_off:04X}",
        "n_talk_offset": f"0x{n_talk_off:04X}",
        "n_init_offset": f"0x{n_init_off:04X}",
        "appended_msgs": [msg_clue, msg_early, msg_radio_n],
        "entries": len(script_entries(bytes(data))),
    }


def patch_dragons_den_hilbert_reunion(
    scr_1647: bytes,
    txt_855: bytes,
    ent_795: bytes,
) -> tuple[bytes, bytes, bytes, dict]:
    """Stage 4 (`z=1182` Dragon's Den Cavern): Voiceless Hilbert Reunion driven by N arriving on cue.

    Places voiceless Hilbert (`uid=10`, `obj=1`, `x=30, z=41`, `y_fx=131072`) beside the Dragon
    Shrine tablet and N (`uid=11`, `obj=103`, `x=29, z=41`, `y_fx=131072`, `flag=0x3E2B`) hidden
    until footsteps echo across the bridge, when `OP_ACTOR_ADD` spawns N onto the deck so N
    delivers the exposition in white actor speech balloons while both protagonists remain silent.
    """
    new_txt, appended = _append_texts(
        txt_855,
        (
            DRAGONS_DEN_N_ARRIVE_TEXT,
            DRAGONS_DEN_N_PLAN_TEXT,
            DRAGONS_DEN_BOXES_TEXT,
            DRAGONS_DEN_POKEDEX_TEXT,
            DRAGONS_DEN_SNOW_TEXT,
            DRAGONS_DEN_N_HEARD_TEXT,
            DRAGONS_DEN_N_CELEBI_TEXT,
            DRAGONS_DEN_LEAVE_TEXT,
            DRAGONS_DEN_HILBERT_WAIT_R1_TEXT,
            DRAGONS_DEN_HILBERT_WAIT_R2_TEXT,
            DRAGONS_DEN_HILBERT_POST_TEXT,
            DRAGONS_DEN_ROSA_WAIT_R1_TEXT,
            DRAGONS_DEN_ROSA_WAIT_R2_TEXT,
            DRAGONS_DEN_ROSA_POST_TEXT,
        ),
    )
    (
        msg_n_arrive,
        msg_n_plan,
        msg_boxes,
        msg_pokedex,
        msg_snow,
        msg_n_heard,
        msg_n_celebi,
        msg_leave,
        msg_wait_r1,
        msg_wait_r2,
        msg_post,
        msg_rosa_wait_r1,
        msg_rosa_wait_r2,
        msg_rosa_post,
    ) = appended

    data = bytearray(scr_1647)

    # Always hide Dragon's Den N (`0x3E2B = 1`) on zone entry (`scr=10` Type 2 init) so N
    # arrives dramatically via `OP_ACTOR_ADD` right as you meet Hilbert.
    if len(script_entries(bytes(data))) >= 10:
        init10_off = entry_offset(data, 9)
        init10_expected = bytes.fromhex("2300e03f190088510000")
        if data[init10_off : init10_off + 10] == init10_expected:
            dd_init_off = _align4(data)
            sb_init = ScriptBuilder()
            sb_init.flag_set(UNWRITTEN_FLAG_HIDE_DD_N)
            sb_init.flag_reset(UNWRITTEN_FLAG_HIDE_DD_HILBERT)
            sb_init.flag_set(UNWRITTEN_FLAG_HIDE_DD_ROSA)
            sb_init.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
            sb_init.jump_if(CMP_LT, "dd_init_orig")
            sb_init.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_START)
            sb_init.jump_if(CMP_EQ, "dd_init_orig")
            # N and Hilbert have left for Ilex Forest.
            sb_init.flag_set(UNWRITTEN_FLAG_HIDE_DD_HILBERT)
            sb_init.flag_set(UNWRITTEN_FLAG_HIDE_DD_ROSA)
            sb_init.label("dd_init_orig")
            sb_init.emit(init10_expected)
            sb_init.jump_abs(init10_off + 10)
            data.extend(sb_init.finalize(dd_init_off))
            struct.pack_into(
                "<HiHH",
                data,
                init10_off,
                OP_JUMP,
                dd_init_off - (init10_off + 6),
                OP_NOP,
                OP_NOP,
            )

    from tools.story.cinematic_director import (
        BGM_FROZEN_UNOVA,
        BGM_N_AND_HILBERT,
        SHOT_CLOSEUP,
        SHOT_STANDARD,
        SPECIES_CELEBI,
        CinematicScriptBuilder,
        face_cmd,
        walk_cmd,
    )

    def _hilbert_body(sb: CinematicScriptBuilder, fallback: str) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, fallback)
        sb.actors_pause()
        sb.se_play()
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_EQ, "reunion")
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_HILBERT_FOUND)
        sb.jump_if(CMP_EQ, "wait_r1")
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_RETURN1_CLEARED)
        sb.jump_if(CMP_EQ, "wait_r2")

        sb.work_cmp_const(UNWRITTEN_WORK_PLAYING_HILBERT, 1)
        sb.jump_if(CMP_EQ, "post_rosa")
        sb.system_msg(msg_post)
        sb.jump("hilbert_end")
        sb.label("post_rosa")
        sb.system_msg(msg_rosa_post)
        sb.jump("hilbert_end")

        sb.label("reunion")
        # Defense-in-depth sequence-break lock: require all 8 Johto Badges + Radio 6F + Ilex Celebi
        # before finding Hilbert, who does not join here (Blackthorn Elder also locks the cave).
        for _bf in range(0x3F62, 0x3F6A):
            sb.flag_get(_bf, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "reunion_locked")
        sb.flag_get(UNWRITTEN_FLAG_N_SEEN_RADIO, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "reunion_locked")
        sb.flag_get(0x3E32, 0x8010)  # UNWRITTEN_FLAG_ILEX_CELEBI_SEEN
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "reunion_locked")
        # 0. Normalize player onto (30, 42) facing UP regardless of approach angle, recall follower
        #    onto belt so the tight 3x3 Shrine deck stays visually clean, then frame the deck.
        sb.stage_player(30, 42, DIR_UP, speed=8, axis=1)
        sb.follower_recall()
        sb.camera_take_control()
        sb.camera_pan(29.5, 40.5, y_fx=131072, frames=20, distance=SHOT_CLOSEUP)

        # 1. Zero puppeted Hilbert/Rosa actions: Hilbert faces Rosa cleanly, and N arrives around
        #    the shrine wall to carry the entire two-year emotional payoff.
        sb.actor_move(DRAGONS_DEN_HILBERT_UID, (face_cmd(DIR_DOWN),))
        sb.actor_move_wait()

        # 2. N spawns off-screen south on the western stone walkway at (25, 48) (`dz=+7, dx=-5`),
        #    jogs north around the Dragon Shrine wall to (25, 41) and east to (28, 41) facing RIGHT.
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_DD_N)
        sb.actor_add(DRAGONS_DEN_N_UID)
        sb.bgm(BGM_N_AND_HILBERT)
        sb.choreograph({
            DRAGONS_DEN_HILBERT_UID: (face_cmd(DIR_LEFT),),
            ACTOR_UID_PLAYER: (face_cmd(DIR_LEFT),),
        })
        sb.camera_pan(28.5, 41.0, y_fx=131072, frames=24, distance=SHOT_STANDARD, wait=False)
        sb.actor_move(
            DRAGONS_DEN_N_UID,
            (
                walk_cmd(DIR_UP, 7, speed="jog"),
                walk_cmd(DIR_RIGHT, 2, speed="jog"),
                face_cmd(DIR_RIGHT, step_in_place=True),
                (MOV_EXMARK, 1),
                (MOV_WAIT_8F, 1),
                (MOV_ELLIPSIS, 1),
                walk_cmd(DIR_RIGHT, 1, speed="slow"),
            ),
        )
        sb.actor_move_wait()
        sb.camera_wait()
        sb.sleep(14)
        sb.actor_msg(msg_n_arrive, DRAGONS_DEN_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()

        # 3. N asks Hilbert to try his old Pokédex.
        sb.actor_move(
            DRAGONS_DEN_N_UID,
            ((MOV_ELLIPSIS, 1), face_cmd(DIR_DOWN), (MOV_WAIT_8F, 1), face_cmd(DIR_RIGHT)),
        )
        sb.actor_move_wait()
        sb.actor_msg(msg_n_plan, DRAGONS_DEN_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.choreograph({
            DRAGONS_DEN_HILBERT_UID: (face_cmd(DIR_DOWN), (MOV_ELLIPSIS, 1)),
            ACTOR_UID_PLAYER: (face_cmd(DIR_UP),),
        })
        for msg_id in (msg_boxes, msg_pokedex):
            sb.system_msg(msg_id)
            sb.last_key_wait()
            sb.system_msg_close()
        sb.bgm_silence()
        sb.se_play(SE_POKEDEX_STATIC)
        sb.camera_shake(amp_y=3, period=2, steps=8, decay_y=1, decay_start=4, decay_interval=1)
        sb.flash_white(hold_frames=24)
        sb.se_stop()
        sb.bgm(BGM_FROZEN_UNOVA)
        sb.system_msg(msg_snow)
        sb.last_key_wait()
        sb.system_msg_close()
        sb.choreograph({
            DRAGONS_DEN_N_UID: ((MOV_EXMARK, 1), face_cmd(DIR_RIGHT, step_in_place=True)),
            ACTOR_UID_PLAYER: (face_cmd(DIR_LEFT),),
            DRAGONS_DEN_HILBERT_UID: (face_cmd(DIR_LEFT),),
        })
        sb.actor_msg(msg_n_heard, DRAGONS_DEN_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()

        # 4. Celebi cries out from Ilex Forest. N's dragon can only carry two.
        sb.pokemon_cry(SPECIES_CELEBI, wait=True)
        sb.actor_move(DRAGONS_DEN_N_UID, ((MOV_EXMARK, 1), face_cmd(DIR_DOWN), (MOV_WAIT_16F, 1), face_cmd(DIR_RIGHT)))
        sb.actor_move_wait()
        sb.actor_msg(msg_n_celebi, DRAGONS_DEN_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.system_msg(msg_leave)
        sb.last_key_wait()
        sb.system_msg_close()

        # 5. Both leave the way N came, around the shrine wall.
        sb.camera_pan(28.0, 42.0, y_fx=131072, frames=16, distance=SHOT_STANDARD, wait=False)
        sb.choreograph({
            DRAGONS_DEN_N_UID: (walk_cmd(DIR_LEFT, 3, speed="jog"), walk_cmd(DIR_DOWN, 7, speed="jog")),
            DRAGONS_DEN_HILBERT_UID: (
                (MOV_WAIT_16F, 1),
                walk_cmd(DIR_LEFT, 5, speed="jog"),
                walk_cmd(DIR_DOWN, 7, speed="jog"),
            ),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_LEFT)),
        })
        sb.camera_wait()
        sb.actor_delete(DRAGONS_DEN_N_UID)
        sb.actor_delete(DRAGONS_DEN_HILBERT_UID)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_DD_N)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_DD_HILBERT)
        sb.work_cmp_const(UNWRITTEN_WORK_BW1_IDEOLOGY, IDEOLOGY_TRUTH)
        sb.jump_if(CMP_EQ, "den_zekrom")
        sb.pokemon_cry(SPECIES_RESHIRAM, wait=True)
        sb.jump("den_flown")
        sb.label("den_zekrom")
        sb.pokemon_cry(SPECIES_ZEKROM, wait=True)
        sb.label("den_flown")
        sb.bgm_end()
        sb.camera_release(18)
        sb.follower_release()
        sb.flag_set(UNWRITTEN_FLAG_HILBERT_REUNITED)
        sb.work_set_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SIEGE)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

        sb.label("wait_r1")
        sb.work_cmp_const(UNWRITTEN_WORK_PLAYING_HILBERT, 1)
        sb.jump_if(CMP_EQ, "wait_r1_rosa")
        sb.system_msg(msg_wait_r1)
        sb.jump("hilbert_end")
        sb.label("wait_r1_rosa")
        sb.system_msg(msg_rosa_wait_r1)
        sb.jump("hilbert_end")

        sb.label("wait_r2")
        sb.work_cmp_const(UNWRITTEN_WORK_PLAYING_HILBERT, 1)
        sb.jump_if(CMP_EQ, "wait_r2_rosa")
        sb.system_msg(msg_wait_r2)
        sb.jump("hilbert_end")
        sb.label("wait_r2_rosa")
        sb.system_msg(msg_rosa_wait_r2)
        sb.jump("hilbert_end")

        sb.label("reunion_locked")
        sb.system_msg(msg_wait_r1)
        sb.label("hilbert_end")
        sb.last_key_wait()
        sb.system_msg_close()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    routine_off = _install_entry_trampoline(
        data,
        7,
        bytes.fromhex("2e00760211000000"),
        _hilbert_body,
        "Dragon's Den scr=1647 Hilbert Reunion entry 7",
        builder_cls=CinematicScriptBuilder,
    )

    hilbert_npc = make_npc_record(
        uid=DRAGONS_DEN_HILBERT_UID,
        obj_id=OBJ_HILBERT,
        scr_id=7,
        x=30,
        z=41,
        y_fx=131072,  # Matches Dragon Shrine deck height (32 * 4096)
        flag=UNWRITTEN_FLAG_HIDE_DD_HILBERT,
        direction=DIR_DOWN,
    )
    rosa_npc = make_npc_record(
        uid=DRAGONS_DEN_ROSA_UID,
        obj_id=OBJ_ROSA_COMPANION,
        scr_id=7,
        x=30,
        z=41,
        y_fx=131072,  # Companion Rosa when player switched to Hilbert via Select
        flag=UNWRITTEN_FLAG_HIDE_DD_ROSA,
        direction=DIR_DOWN,
    )
    n_npc = make_npc_record(
        uid=DRAGONS_DEN_N_UID,
        obj_id=OBJ_N,
        scr_id=7,
        x=25,
        z=48,
        y_fx=131072,  # Off-screen south on western stone shrine walkway (dz=+7, continuous lane)
        flag=UNWRITTEN_FLAG_HIDE_DD_N,
        direction=DIR_UP,
    )
    new_ent = append_npc_to_entity_table(ent_795, hilbert_npc)
    new_ent = append_npc_to_entity_table(new_ent, rosa_npc)
    new_ent = append_npc_to_entity_table(new_ent, n_npc)

    return bytes(data), new_txt, new_ent, {
        "zone_id": 1182,
        "script_id": DRAGONS_DEN_SCR,
        "text_bank": DRAGONS_DEN_TXT,
        "entity_id": DRAGONS_DEN_ENT,
        "hilbert_uid": DRAGONS_DEN_HILBERT_UID,
        "n_uid": DRAGONS_DEN_N_UID,
        "flag_found": f"0x{UNWRITTEN_FLAG_HILBERT_REUNITED:04X}",
        "routine_offset": f"0x{routine_off:04X}",
        "appended_msgs": appended,
        "entries": len(script_entries(bytes(data))),
    }


# ---------------------------------------------------------------------------
# Patch 8: Stage 4B Act III Johto World-Building (Concurrent HGSS Timeline)
# ---------------------------------------------------------------------------

GEN5_MAX_LINE_WIDTH = 34

_GEN4_PUNCT_TRANSLATION = str.maketrans({
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": ", ",
    "\u2014": ", ",
    "\u2026": "...",
    "\u00a0": " ",
})
_UNRESOLVED_VAR_RE = re.compile(r"\{VAR:[^}]+\}")
_FORBIDDEN_DASHES = ("--", "\u2014", "\u2013")
_FORBIDDEN_META_RE = re.compile(
    r"\b(postgame|open-era|open era|open eras|act\s+[123i]+|campaign|open the menu|only the mind|never sends bodies|mind snaps|mind folds|mind returns|sends a mind|sends my mind|in the mind|owner lock|lv\.\s*\d+|registry|legacy\s+vault|vault\s+[12]|\bid\b)\b",
    re.I,
)


def _validate_gen5_line_budget(text: str, label: str, max_width: int = GEN5_MAX_LINE_WIDTH) -> None:
    for bad in _FORBIDDEN_DASHES:
        if bad in text:
            raise ValueError(f"{label}: forbidden double/em/en dash {bad!r} in dialogue: {text!r}")
    m = _FORBIDDEN_META_RE.search(text)
    if m:
        raise ValueError(f"{label}: forbidden out-of-universe / meta term {m.group(0)!r} in dialogue: {text!r}")
    expanded = text.replace("[HILBERT]", "Hilbert").replace("[ROSA]", "Hilbert")
    for page in expanded.replace("[SCROLL]", "\n").split("[PAGE]"):
        for line in page.split("\n"):
            if len(line) > max_width:
                raise ValueError(
                    f"{label}: line exceeds {max_width}-char Gen 5 budget ({len(line)}): {line!r}"
                )


def format_gen4_for_gen5(raw: str, *, max_width: int = GEN5_MAX_LINE_WIDTH) -> str:
    """Normalize literal Gen 4 HGSS dialogue text into Gen 5 <= 34-char pages."""
    cleaned = raw.replace("\r\n", "\n").replace("\r", "\n").translate(_GEN4_PUNCT_TRANSLATION).replace("--", ", ")
    if _UNRESOLVED_VAR_RE.search(cleaned):
        raise ValueError(f"Unresolved Gen 4 template token in catalog dialogue: {cleaned!r}")

    raw_paragraphs = [p.strip() for p in re.split(r"\f|\n\s*\n", cleaned) if p.strip()]
    pages: list[str] = []
    for para in raw_paragraphs:
        collapsed = " ".join(part.strip() for part in para.split("\n") if part.strip())
        wrapped = textwrap.wrap(
            collapsed,
            width=max_width,
            break_long_words=False,
            break_on_hyphens=False,
        )
        idx = 0
        while idx < len(wrapped):
            rem = len(wrapped) - idx
            if rem == 3:
                pages.append(f"{wrapped[idx]}\n{wrapped[idx + 1]}[SCROLL]{wrapped[idx + 2]}")
                break
            chunk = wrapped[idx : idx + 2]
            pages.append("\n".join(chunk))
            idx += 2

    out = "[PAGE]".join(pages)
    _validate_gen5_line_budget(out, "format_gen4_for_gen5", max_width=max_width)
    return out


def locate_johto_catalog_db(explicit: Path | None = None) -> Path | None:
    """Locate `build/johto_reference/johto_catalog.sqlite` across workspace roots."""
    if explicit is not None:
        return explicit if explicit.is_file() else None
    from tools.workspace import search_roots

    for root in search_roots(ROOT):
        cand = root / "build/johto_reference/johto_catalog.sqlite"
        if cand.is_file():
            return cand
    return None


def resolve_catalog_dialogue(
    ref: CatalogDialogueRef,
    *,
    catalog_db_path: Path | None = None,
    _conn: sqlite3.Connection | None = None,
) -> tuple[str, bool]:
    """Load literal HGSS dialogue from `johto_catalog.sqlite`, falling back if DB is absent."""
    conn = _conn
    close_conn = False
    if conn is None:
        db_path = locate_johto_catalog_db(catalog_db_path)
        if db_path is None:
            _validate_gen5_line_budget(ref.fallback_text, f"fallback:{ref.key}")
            return ref.fallback_text, False
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        close_conn = True

    try:
        row = conn.execute(
            """
            SELECT d.text
            FROM dialogue d
            JOIN sources s ON s.id = d.source_id
            WHERE s.slug = ? AND d.bank_id = ? AND d.entry_id = ?
            LIMIT 1
            """,
            (ref.source_slug, ref.bank_id, ref.entry_id),
        ).fetchone()
    finally:
        if close_conn:
            conn.close()

    if row is None:
        raise ValueError(
            f"Catalog dialogue pointer missing: {ref.key} "
            f"({ref.source_slug} bank={ref.bank_id} entry={ref.entry_id})"
        )
    return format_gen4_for_gen5(row[0]), True


@dataclass(frozen=True)
class JohtoAmbientHookSpec:
    """Verified stage-guarded (`0x51F0 >= 3`) ambient NPC or sign enrichment in Act III Johto."""

    key: str
    zone_id: int
    zone_name: str
    scr_id: int
    entry_num: int
    txt_id: int
    expected_prefix_hex: str
    dialogue_key: str
    is_system_msg: bool = False
    max_stage: int = STAGE_TRUE_ENDING


_AMBIENT_NPC_PREFIX_HEX = "2e00a60047057400"
_AMBIENT_SIGN_PREFIX_HEX = "2e00760211000000"

JOHTO_WORLD_BUILDING_SPECS: tuple[JohtoAmbientHookSpec, ...] = (
    # 1. Olivine City (z=1024) & Cianwood City (z=1079) — Early Act III landing
    JohtoAmbientHookSpec(
        key="olivine_ss_aqua",
        zone_id=1024,
        zone_name="Olivine City",
        scr_id=1331,
        entry_num=1,
        txt_id=697,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="olivine_ss_aqua",
    ),
    JohtoAmbientHookSpec(
        key="olivine_ferry_sailor",
        zone_id=1024,
        zone_name="Olivine City",
        scr_id=1331,
        entry_num=16,
        txt_id=697,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="olivine_ferry_sailor",
    ),
    JohtoAmbientHookSpec(
        key="olivine_redcap_sailor",
        zone_id=1024,
        zone_name="Olivine City",
        scr_id=1331,
        entry_num=17,
        txt_id=697,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="olivine_redcap_sailor",
        max_stage=STAGE_ACT3_JOHTO,
    ),
    JohtoAmbientHookSpec(
        key="cianwood_coast",
        zone_id=1079,
        zone_name="Cianwood City",
        scr_id=1441,
        entry_num=11,
        txt_id=752,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="cianwood_coast",
    ),
    # 2. Azalea Town (z=1038) & Slowpoke Well B1F (z=1123) — Post-cleanup calm
    JohtoAmbientHookSpec(
        key="azalea_kurt_balls",
        zone_id=1038,
        zone_name="Azalea Town",
        scr_id=1359,
        entry_num=7,
        txt_id=711,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="azalea_kurt_balls",
    ),
    JohtoAmbientHookSpec(
        key="azalea_slowpoke_back",
        zone_id=1038,
        zone_name="Azalea Town",
        scr_id=1359,
        entry_num=11,
        txt_id=711,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="azalea_slowpoke_back",
    ),
    JohtoAmbientHookSpec(
        key="azalea_shrine_hum",
        zone_id=1038,
        zone_name="Azalea Town",
        scr_id=1359,
        entry_num=12,
        txt_id=711,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="azalea_shrine_hum",
        max_stage=STAGE_ACT3_JOHTO,
    ),
    JohtoAmbientHookSpec(
        key="slowpoke_well_calm",
        zone_id=1123,
        zone_name="Slowpoke Well B1F",
        scr_id=1529,
        entry_num=7,
        txt_id=796,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="slowpoke_well_calm",
    ),
    # 3. Goldenrod City (z=1040) & Radio Tower 1F/2F (z=1145, z=1190) — Radio signal atmosphere
    JohtoAmbientHookSpec(
        key="goldenrod_whitney_radio",
        zone_id=1040,
        zone_name="Goldenrod City",
        scr_id=1363,
        entry_num=14,
        txt_id=713,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="goldenrod_whitney_radio",
    ),
    JohtoAmbientHookSpec(
        key="goldenrod_static_local",
        zone_id=1040,
        zone_name="Goldenrod City",
        scr_id=1363,
        entry_num=18,
        txt_id=713,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="goldenrod_static_local",
        max_stage=STAGE_ACT3_JOHTO,
    ),
    JohtoAmbientHookSpec(
        key="radio_1f_reception",
        zone_id=1145,
        zone_name="Radio Tower 1F",
        scr_id=1573,
        entry_num=1,
        txt_id=818,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="radio_1f_reception",
        max_stage=STAGE_ACT3_JOHTO,
    ),
    JohtoAmbientHookSpec(
        key="radio_2f_lullaby",
        zone_id=1190,
        zone_name="Radio Tower 2F",
        scr_id=1663,
        entry_num=2,
        txt_id=863,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="radio_2f_lullaby",
    ),
    JohtoAmbientHookSpec(
        key="radio_2f_staff",
        zone_id=1190,
        zone_name="Radio Tower 2F",
        scr_id=1663,
        entry_num=4,
        txt_id=863,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="radio_2f_staff",
        max_stage=STAGE_ACT3_JOHTO,
    ),
    # 4. Mahogany Town (z=1051) & Lake of Rage (z=1053, z=1155) — Late-Act III unease
    JohtoAmbientHookSpec(
        key="mahogany_shore_unease",
        zone_id=1051,
        zone_name="Mahogany Town",
        scr_id=1385,
        entry_num=6,
        txt_id=724,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="mahogany_shore_unease",
        max_stage=STAGE_ACT3_JOHTO,
    ),
    JohtoAmbientHookSpec(
        key="mahogany_redcap_local",
        zone_id=1051,
        zone_name="Mahogany Town",
        scr_id=1385,
        entry_num=7,
        txt_id=724,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="mahogany_redcap_local",
        max_stage=STAGE_ACT3_JOHTO,
    ),
    JohtoAmbientHookSpec(
        key="lake_of_rage_sign",
        zone_id=1053,
        zone_name="Lake of Rage",
        scr_id=1389,
        entry_num=4,
        txt_id=726,
        expected_prefix_hex=_AMBIENT_SIGN_PREFIX_HEX,
        dialogue_key="lake_of_rage_sign",
        is_system_msg=True,
    ),
    JohtoAmbientHookSpec(
        key="lake_of_rage_gyarados",
        zone_id=1155,
        zone_name="Lake of Rage Fishing Guru House",
        scr_id=1593,
        entry_num=1,
        txt_id=828,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="lake_of_rage_gyarados",
    ),
    # 5. Blackthorn City (z=1055) — Approach to Dragon's Den Reunion
    JohtoAmbientHookSpec(
        key="blackthorn_dragon_clan",
        zone_id=1055,
        zone_name="Blackthorn City",
        scr_id=1393,
        entry_num=2,
        txt_id=728,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="blackthorn_dragon_clan",
    ),
    JohtoAmbientHookSpec(
        key="blackthorn_icepath",
        zone_id=1055,
        zone_name="Blackthorn City",
        scr_id=1393,
        entry_num=3,
        txt_id=728,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="blackthorn_icepath",
        max_stage=STAGE_ACT3_JOHTO,
    ),
    JohtoAmbientHookSpec(
        key="blackthorn_elder",
        zone_id=1055,
        zone_name="Blackthorn City",
        scr_id=1393,
        entry_num=13,
        txt_id=728,
        expected_prefix_hex=_AMBIENT_NPC_PREFIX_HEX,
        dialogue_key="blackthorn_elder",
        max_stage=STAGE_ACT3_JOHTO,
    ),
)


def patch_johto_world_building(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    *,
    catalog_db_path: Path | None = None,
) -> dict:
    """Enrich Act III Johto townsfolk & landmarks with concurrent HGSS + Unwritten ambient hooks.

    Every hook is gated on `UNWRITTEN_WORK_CAMPAIGN_STAGE (0x51F0) >= STAGE_ACT3_JOHTO (3)` so
    pre-Act III scripts fall through unchanged, and appends new strings rather than mutating
    vanilla text indices. Literal HGSS townsfolk lines are loaded at build time from
    `build/johto_reference/johto_catalog.sqlite` when available, with concise clean-room
    fallbacks for ROM-free CI.
    """
    db_path = locate_johto_catalog_db(catalog_db_path)
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) if db_path is not None else None
    catalog_loaded = 0
    fallback_used = 0
    original_used = 0
    hooks_report: list[dict] = []

    try:
        for spec in JOHTO_WORLD_BUILDING_SPECS:
            if spec.dialogue_key in JOHTO_CATALOG_DIALOGUE_REFS:
                ref = JOHTO_CATALOG_DIALOGUE_REFS[spec.dialogue_key]
                text, from_catalog = resolve_catalog_dialogue(
                    ref,
                    catalog_db_path=catalog_db_path,
                    _conn=conn,
                )
                if from_catalog:
                    catalog_loaded += 1
                    source_kind = f"catalog:{ref.source_slug}({ref.bank_id},{ref.entry_id})"
                else:
                    fallback_used += 1
                    source_kind = "catalog_fallback"
            elif spec.dialogue_key in JOHTO_WORLD_DIALOGUE_TEXTS:
                text = JOHTO_WORLD_DIALOGUE_TEXTS[spec.dialogue_key]
                _validate_gen5_line_budget(text, f"world:{spec.key}")
                original_used += 1
                source_kind = "original_act3"
            else:
                raise KeyError(f"Unknown Johto world-building dialogue key: {spec.dialogue_key}")

            vol2_texts[spec.txt_id], (msg_id,) = _append_texts(vol2_texts[spec.txt_id], (text,))
            data = bytearray(vol2_scripts[spec.scr_id])

            def _ambient_body(
                sb: ScriptBuilder,
                fallback: str,
                *,
                _msg_id: int = msg_id,
                _is_system: bool = spec.is_system_msg,
                _max_stage: int = spec.max_stage,
            ) -> None:
                sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
                sb.jump_if(CMP_LT, fallback)
                if _max_stage < STAGE_TRUE_ENDING:
                    sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, _max_stage)
                    sb.jump_if(CMP_GT, fallback)
                sb.actors_pause()
                sb.se_play()
                if _is_system:
                    sb.system_msg(_msg_id)
                    sb.last_key_wait()
                    sb.system_msg_close()
                else:
                    sb.face_player()
                    sb.parent_actor_msg(_msg_id)
                    sb.last_key_wait()
                    sb.actor_msg_close()
                sb.finish_all()
                sb.actors_unpause()
                sb.halt()

            routine_off = _install_entry_trampoline(
                data,
                spec.entry_num,
                bytes.fromhex(spec.expected_prefix_hex),
                _ambient_body,
                f"Johto world-building {spec.zone_name} scr={spec.scr_id} entry {spec.entry_num}",
            )
            vol2_scripts[spec.scr_id] = bytes(data)
            hooks_report.append({
                "key": spec.key,
                "zone_id": spec.zone_id,
                "zone_name": spec.zone_name,
                "script_id": spec.scr_id,
                "entry_num": spec.entry_num,
                "text_bank": spec.txt_id,
                "msg_id": msg_id,
                "routine_offset": f"0x{routine_off:04X}",
                "source": source_kind,
                "resolved_text": text,
            })
    finally:
        if conn is not None:
            conn.close()

    zones_enriched = sorted({spec.zone_id for spec in JOHTO_WORLD_BUILDING_SPECS})
    return {
        "hooks_patched": len(hooks_report),
        "zones_enriched": zones_enriched,
        "catalog_db_used": str(db_path) if db_path is not None else None,
        "catalog_loaded": catalog_loaded,
        "fallback_used": fallback_used,
        "original_used": original_used,
        "hooks": hooks_report,
    }


# ---------------------------------------------------------------------------
# Unified Build Entry Point
# ---------------------------------------------------------------------------


def apply_unwritten_story_scripts(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
    bw1_scripts: list[bytes],
    bw1_texts: list[bytes],
    bw1_entities: list[bytes] | None = None,
) -> dict:
    """Apply all Stage 2C + Stage 3D + Stage 4B Unwritten pre-postgame story, ferry, and Johto patches.

    Updates the NARC file lists in place and returns a structured audit summary.
    """
    from tools.unwritten.story_finale import install_epilogues

    # 1. Accumula Town Act I Truth/Ideals + Return #2 final answer
    bw1_scripts[BW1_ACCUMULA_SCR], bw1_texts[BW1_ACCUMULA_TXT], accumula = patch_accumula_ideology_choice(
        bw1_scripts[BW1_ACCUMULA_SCR],
        bw1_texts[BW1_ACCUMULA_TXT],
    )
    accumula_init = None
    r2_pos_scr = accumula.get("return2_pos_script")
    if BW1_ACCUMULA_INIT_SCR < len(bw1_scripts) and bw1_scripts[BW1_ACCUMULA_INIT_SCR]:
        bw1_scripts[BW1_ACCUMULA_INIT_SCR], accumula_init = patch_accumula_return2_init(
            bw1_scripts[BW1_ACCUMULA_INIT_SCR],
            pos_scr_id=r2_pos_scr,
        )
    accumula_ent_trailer = None
    if bw1_entities is not None and BW1_ACCUMULA_ENT < len(bw1_entities) and bw1_entities[BW1_ACCUMULA_ENT]:
        bw1_entities[BW1_ACCUMULA_ENT], accumula_ent_trailer = patch_accumula_return2_entity_trailer(
            bw1_entities[BW1_ACCUMULA_ENT],
            pos_scr_id=r2_pos_scr,
        )

    # 2. Act I & Act II surgical foreshadowing beats (F02/F03/F05/F06) + Order 2 Cheren paradox
    foreshadowing = patch_foreshadowing_dialogue(vol2_texts, bw1_texts, vol2_scripts=vol2_scripts)

    # 3. Act III Aspertia Wake-Up & Bianca Pokédex Authentication + Lv 5 Starters
    aspertia_house_ent_in = (
        vol2_entities[ASPERTIA_HOUSE_ENT]
        if ASPERTIA_HOUSE_ENT < len(vol2_entities) and vol2_entities[ASPERTIA_HOUSE_ENT]
        else None
    )
    vol2_scripts[ASPERTIA_HOUSE_SCR], vol2_texts[ASPERTIA_HOUSE_TXT], aspertia_house = patch_aspertia_act3_house(
        vol2_scripts[ASPERTIA_HOUSE_SCR],
        vol2_texts[ASPERTIA_HOUSE_TXT],
        aspertia_house_ent_in,
    )
    if "patched_entity" in aspertia_house:
        vol2_entities[ASPERTIA_HOUSE_ENT] = aspertia_house.pop("patched_entity")
    install_epilogues(bw1_scripts, bw1_texts, bw1_entities, vol2_scripts, vol2_texts, vol2_entities)
    aspertia_ent_in = (
        vol2_entities[ASPERTIA_CITY_ENT]
        if ASPERTIA_CITY_ENT < len(vol2_entities) and vol2_entities[ASPERTIA_CITY_ENT]
        else None
    )
    vol2_scripts[ASPERTIA_CITY_SCR], vol2_texts[ASPERTIA_CITY_TXT], aspertia_city = patch_aspertia_act3_city(
        vol2_scripts[ASPERTIA_CITY_SCR],
        vol2_texts[ASPERTIA_CITY_TXT],
        aspertia_ent_in,
    )
    if "patched_entity" in aspertia_city:
        vol2_entities[ASPERTIA_CITY_ENT] = aspertia_city.pop("patched_entity")

    # 4. Castelia Pier -> Olivine Ferry Gate + N Johto departure
    castelia_txt_in = (
        vol2_texts[CASTELIA_PIER_TXT]
        if CASTELIA_PIER_TXT < len(vol2_texts) and vol2_texts[CASTELIA_PIER_TXT]
        else None
    )
    vol2_scripts[CASTELIA_PIER_SCR], castelia = patch_castelia_ferry_gate(
        vol2_scripts[CASTELIA_PIER_SCR],
        castelia_txt_in,
    )
    if "patched_text" in castelia:
        vol2_texts[CASTELIA_PIER_TXT] = castelia.pop("patched_text")

    # 5. Ilex Forest Celebi Shrine (Stage-Aware Return #1 / Return #2 / True Ending)
    (
        vol2_scripts[ILEX_FOREST_SCR],
        vol2_texts[ILEX_FOREST_TXT],
        vol2_entities[ILEX_FOREST_ENT],
        ilex,
    ) = patch_ilex_forest_shrine(
        vol2_scripts[ILEX_FOREST_SCR],
        vol2_texts[ILEX_FOREST_TXT],
        vol2_entities[ILEX_FOREST_ENT],
    )


    vol2_scripts[ILEX_FOREST_SCR + 1] = parse_entity_table(vol2_entities[ILEX_FOREST_ENT])["trailer"]

    # 6. Johto Team Flare / Lysandre / duplicate-clone cleanup
    johto = patch_johto_cleanup(vol2_scripts, vol2_entities, vol2_texts)

    # 7. 5-Stage Johto Investigation (with N Partner Arc) & Dragon's Den Hilbert Reunion
    vol2_scripts[OLIVINE_HARBOR_SCR], vol2_texts[OLIVINE_HARBOR_TXT], clue_olivine = patch_olivine_harbor_clue(
        vol2_scripts[OLIVINE_HARBOR_SCR],
        vol2_texts[OLIVINE_HARBOR_TXT],
    )
    bt_ent_in = (
        vol2_entities[BURNED_TOWER_1F_ENT]
        if BURNED_TOWER_1F_ENT < len(vol2_entities) and vol2_entities[BURNED_TOWER_1F_ENT]
        else None
    )
    (
        vol2_scripts[ECRUTEAK_CITY_SCR],
        vol2_texts[ECRUTEAK_CITY_TXT],
        vol2_scripts[BURNED_TOWER_1F_SCR],
        vol2_texts[BURNED_TOWER_1F_TXT],
        clue_ecruteak,
    ) = patch_ecruteak_and_burned_tower_clue(
        vol2_scripts[ECRUTEAK_CITY_SCR],
        vol2_texts[ECRUTEAK_CITY_TXT],
        vol2_scripts[BURNED_TOWER_1F_SCR],
        vol2_texts[BURNED_TOWER_1F_TXT],
        bt_ent_in,
    )
    if "patched_bt_entity" in clue_ecruteak:
        vol2_entities[BURNED_TOWER_1F_ENT] = clue_ecruteak.pop("patched_bt_entity")
    (
        vol2_scripts[RADIO_TOWER_6F_SCR],
        vol2_texts[RADIO_TOWER_6F_TXT],
        vol2_entities[RADIO_TOWER_6F_ENT],
        clue_radio,
    ) = patch_radio_tower_signal_clue(
        vol2_scripts[RADIO_TOWER_6F_SCR],
        vol2_texts[RADIO_TOWER_6F_TXT],
        vol2_entities[RADIO_TOWER_6F_ENT],
    )
    (
        vol2_scripts[DRAGONS_DEN_SCR],
        vol2_texts[DRAGONS_DEN_TXT],
        vol2_entities[DRAGONS_DEN_ENT],
        hilbert_reunion,
    ) = patch_dragons_den_hilbert_reunion(
        vol2_scripts[DRAGONS_DEN_SCR],
        vol2_texts[DRAGONS_DEN_TXT],
        vol2_entities[DRAGONS_DEN_ENT],
    )

    # 8. Stage 4B Act III Johto World-Building (Concurrent HGSS + Original Ambient Hooks)
    johto_world = patch_johto_world_building(vol2_scripts, vol2_texts)

    return {
        "accumula_ideology": accumula,
        "accumula_return2_init": accumula_init,
        "accumula_return2_entity_trailer": accumula_ent_trailer,
        "foreshadowing": foreshadowing,
        "aspertia_house": aspertia_house,
        "aspertia_city": aspertia_city,
        "castelia_ferry": castelia,
        "ilex_shrine": ilex,
        "johto_cleanup": johto,
        "johto_clues": {
            "olivine_harbor": clue_olivine,
            "ecruteak_burned_tower": clue_ecruteak,
            "radio_tower_6f": clue_radio,
            "dragons_den_hilbert": hilbert_reunion,
        },
        "johto_world_building": johto_world,
    }


# ---------------------------------------------------------------------------
# CLI Dry-Run Verifier against Local ROMs
# ---------------------------------------------------------------------------


def _locate_rom(candidates: Sequence[str], explicit: Path | None) -> Path:
    if explicit is not None:
        if not explicit.is_file():
            raise FileNotFoundError(f"ROM not found: {explicit}")
        return explicit
    from tools.workspace import search_roots

    for root in search_roots(ROOT):
        for rel in candidates:
            p = root / rel
            if p.is_file():
                return p
    raise FileNotFoundError(f"Could not locate any of {candidates} in workspace roots")


def _plain(text: str) -> str:
    return (
        text.replace("[PAGE]", "")
        .replace("[SCROLL]", "")
        .replace("[HILBERT]", "")
        .replace("[ROSA]", "")
        .replace("\n", " ")
    )


def verify_dry_run(unwritten_base_rom_path: Path, bw1_rom_path: Path) -> dict:
    """Run all patches in memory against real ROMs and verify every binary invariant."""
    import ndspy.narc
    import ndspy.rom
    from tools.unwritten.base_lib import decode_gen5_text

    v2 = ndspy.rom.NintendoDSRom.fromFile(str(unwritten_base_rom_path))
    b1 = ndspy.rom.NintendoDSRom.fromFile(str(bw1_rom_path))

    vol2_scripts = list(ndspy.narc.NARC(v2.getFileByName("a/0/5/6")).files)
    vol2_texts = list(ndspy.narc.NARC(v2.getFileByName("a/0/0/3")).files)
    vol2_entities = list(ndspy.narc.NARC(v2.getFileByName("a/1/2/6")).files)
    bw1_scripts = list(ndspy.narc.NARC(b1.getFileByName("a/0/5/7")).files)
    bw1_texts = list(ndspy.narc.NARC(b1.getFileByName("a/0/0/3")).files)

    bw1_entities = list(ndspy.narc.NARC(b1.getFileByName("a/1/2/5")).files)
    orig_accumula_txt = decode_gen5_text(bw1_texts[BW1_ACCUMULA_TXT])
    orig_ilex_txt = decode_gen5_text(vol2_texts[ILEX_FOREST_TXT])
    orig_entries = {
        "bw1_accumula": script_entries(bw1_scripts[BW1_ACCUMULA_SCR]),
        "aspertia_house": script_entries(vol2_scripts[ASPERTIA_HOUSE_SCR]),
        "aspertia_city": script_entries(vol2_scripts[ASPERTIA_CITY_SCR]),
        "castelia": script_entries(vol2_scripts[CASTELIA_PIER_SCR]),
        "ilex": script_entries(vol2_scripts[ILEX_FOREST_SCR]),
        "olivine": script_entries(vol2_scripts[OLIVINE_HARBOR_SCR]),
        "ecruteak": script_entries(vol2_scripts[ECRUTEAK_CITY_SCR]),
        "burned_tower": script_entries(vol2_scripts[BURNED_TOWER_1F_SCR]),
        "radio_6f": script_entries(vol2_scripts[RADIO_TOWER_6F_SCR]),
        "dragons_den": script_entries(vol2_scripts[DRAGONS_DEN_SCR]),
    }
    orig_world_entries = {
        scr_id: script_entries(vol2_scripts[scr_id])
        for scr_id in sorted({spec.scr_id for spec in JOHTO_WORLD_BUILDING_SPECS})
    }
    orig_bell_warps = parse_entity_table(vol2_entities[BELL_TOWER_SUMMIT_ENT])["warps"]

    report = apply_unwritten_story_scripts(vol2_scripts, vol2_texts, vol2_entities, bw1_scripts, bw1_texts, bw1_entities)
    from tools.unwritten.placements import check_celebi_continue
    check_celebi_continue(bw1_scripts, vol2_scripts, bw1_entities)

    # 1. Verify all script entry pointer tables stay intact (accounting for appended entries).
    assert len(script_entries(bw1_scripts[BW1_ACCUMULA_SCR])) == len(orig_entries["bw1_accumula"]) + 1
    assert len(script_entries(vol2_scripts[ASPERTIA_HOUSE_SCR])) == len(orig_entries["aspertia_house"]) + 2
    assert len(script_entries(vol2_scripts[ASPERTIA_CITY_SCR])) == len(orig_entries["aspertia_city"]) + 1
    assert script_entries(vol2_scripts[CASTELIA_PIER_SCR]) == orig_entries["castelia"]
    assert len(script_entries(vol2_scripts[ILEX_FOREST_SCR])) == len(orig_entries["ilex"]) + 3
    assert len(script_entries(vol2_scripts[OLIVINE_HARBOR_SCR])) == len(orig_entries["olivine"])
    assert script_entries(vol2_scripts[ECRUTEAK_CITY_SCR]) == orig_entries["ecruteak"]
    assert len(script_entries(vol2_scripts[BURNED_TOWER_1F_SCR])) == len(orig_entries["burned_tower"])
    assert script_entries(vol2_scripts[RADIO_TOWER_6F_SCR]) == orig_entries["radio_6f"]
    assert script_entries(vol2_scripts[DRAGONS_DEN_SCR]) == orig_entries["dragons_den"]

    # 2. Verify Accumula Act I & Return #2 + init=795 scene trigger.
    acc_scr = bw1_scripts[BW1_ACCUMULA_SCR]
    acc_hook_off = BW1_ACCUMULA_POST_MSG_OFF + 4
    op, rel = struct.unpack_from("<Hi", acc_scr, acc_hook_off)
    assert op == OP_CALL
    routine_off = acc_hook_off + 6 + rel
    assert routine_off == int(report["accumula_ideology"]["routine_offset"], 16)
    assert struct.pack("<HHH", OP_WORK_SET_CONST, UNWRITTEN_BW1_WORK_IDEOLOGY, IDEOLOGY_TRUTH) in acc_scr[routine_off:]
    assert struct.pack("<HHH", OP_WORK_SET_CONST, UNWRITTEN_BW1_WORK_IDEOLOGY, IDEOLOGY_IDEALS) in acc_scr[routine_off:]
    assert struct.pack("<HHH", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, ACTION_RETURN2_TRUE_ENDING) in acc_scr
    assert struct.pack("<HHH", UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_RETURN1_CLEARED, 12) in bw1_scripts[BW1_ACCUMULA_INIT_SCR]

    acc_txt = decode_gen5_text(bw1_texts[BW1_ACCUMULA_TXT])
    assert acc_txt[: len(orig_accumula_txt)] == orig_accumula_txt
    assert acc_txt[len(orig_accumula_txt)] == _plain(ACCUMULA_QUESTION_TEXT)
    assert acc_txt[len(orig_accumula_txt) + 1] == ACCUMULA_CHOICE_TRUTH
    assert acc_txt[len(orig_accumula_txt) + 2] == ACCUMULA_CHOICE_IDEALS
    assert acc_txt[len(orig_accumula_txt) + 9] == _plain(ACCUMULA_RETURN2_REASK)
    assert acc_txt[len(orig_accumula_txt) + 10] == _plain(ACCUMULA_RETURN2_CONFUSED)

    # 3. Verify Foreshadowing text round-trip (including Order 2 Cheren paradox branch).
    assert decode_gen5_text(bw1_texts[BW1_NIMBASA_FERRIS_TXT])[7] == _plain(BW1_NIMBASA_N_FORESHADOW)
    assert decode_gen5_text(bw1_texts[BW1_MISTRALTON_TXT])[27] == _plain(BW1_MISTRALTON_N_FORESHADOW)
    asp_gym_txt = decode_gen5_text(vol2_texts[BW2_ASPERTIA_GYM_TXT])
    assert asp_gym_txt[11] == _plain(BW2_ASPERTIA_CHEREN_FORESHADOW)
    assert asp_gym_txt[report["foreshadowing"]["aspertia_paradox_msg_id"]] == _plain(BW2_ASPERTIA_CHEREN_PARADOX_TEXT)
    assert decode_gen5_text(vol2_texts[BW2_ROUTE4_TXT])[9] == _plain(BW2_ROUTE4_COLRESS_FORESHADOW)
    assert decode_gen5_text(vol2_texts[BW2_ROUTE4_W2_TXT])[9] == _plain(BW2_ROUTE4_COLRESS_FORESHADOW)

    # 4. Verify Aspertia Act III Lv 5 starters (Grookey 985, Fennekin 812, Popplio 982) & action=1.
    asp_scr = vol2_scripts[ASPERTIA_CITY_SCR]
    for sp in (SPECIES_GROOKEY, SPECIES_FENNEKIN, SPECIES_POPPLIO):
        assert struct.pack("<HHHHH", OP_POKEMON_PARTY_ADD, 0x8010, sp, 0, ACT3_STARTER_LEVEL) in asp_scr
    assert struct.pack("<HHH", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, ACTION_ACT3_OPENING_DONE) in asp_scr

    # 5. Verify Castelia Pier Ferry.
    cas_scr = vol2_scripts[CASTELIA_PIER_SCR]
    op_call, rel_call, op_jif, cond_jif, rel_jif = struct.unpack_from("<HiHBi", cas_scr, 0x0093)
    assert op_call == OP_CALL and op_jif == OP_JUMP_IF and cond_jif == 1
    assert 0x0093 + 6 + rel_call == int(report["castelia_ferry"]["helper_offset"], 16)
    assert 0x0099 + 7 + rel_jif == 0x0244
    op_pf, fl_pf, op_jif2, cond_jif2, rel_jif2 = struct.unpack_from("<HHHBi", cas_scr, 0x02E6)
    assert (op_pf, fl_pf, op_jif2, cond_jif2) == (OP_STACK_PUSH_FLAG, EVENT_FLAG_GAME_CLEARED, OP_JUMP_IF, 0xFF)
    assert 0x02EA + 7 + rel_jif2 == 0x02FB

    # 6. Verify Ilex Forest Shrine state machine, text round-trip, and entity cleanup.
    ilex_scr = vol2_scripts[ILEX_FOREST_SCR]
    assert struct.pack("<HHH", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, ACTION_CELEBI_RETURN1_WARP) in ilex_scr
    assert struct.pack("<HHH", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, ACTION_CELEBI_RETURN2_WARP) in ilex_scr
    ilex_txt = decode_gen5_text(vol2_texts[ILEX_FOREST_TXT])
    assert len(ilex_txt) == len(orig_ilex_txt) + len(report["ilex_shrine"]["appended_msgs"])
    assert ilex_txt[28] == _plain(ILEX_SHRINE_INSCRIPTION_TEXT)
    assert ilex_txt[29] == _plain(ILEX_SHRINE_CELEBI_TEXT)
    ilex_ent = parse_entity_table(vol2_entities[ILEX_FOREST_ENT])
    ilex_uids = {struct.unpack_from("<H", n, 0)[0] for n in ilex_ent["npcs"]}
    assert not (ilex_uids & set(ILEX_REMOVED_NPC_UIDS))

    # 7. Verify all Johto cleanup zones, Radio Tower 6F Colress, Dragon's Den Hilbert, and Bell Tower Ho-Oh.
    for spec in JOHTO_CLEANUP_SPECS:
        entries = script_entries(vol2_scripts[spec.scr_id])
        assert entries, f"Empty script entry table for {spec.name} scr={spec.scr_id}"
        for h in spec.halt_entries:
            if spec.scr_id == RADIO_TOWER_6F_SCR and h in (3, 4, 8):
                continue  # Entries 3/4/8 repurposed for Colress + N rendezvous #2 after Flare cleanup
            off = entry_offset(vol2_scripts[spec.scr_id], h - 1)
            assert struct.unpack_from("<H", vol2_scripts[spec.scr_id], off)[0] == OP_HALT
        if spec.ent_id is not None:
            parsed = parse_entity_table(vol2_entities[spec.ent_id])
            uids = {struct.unpack_from("<H", n, 0)[0] for n in parsed["npcs"]}
            assert not (uids & set(spec.remove_npc_uids)), f"Remaining removed UIDs in {spec.name}"

    rt6_ent = parse_entity_table(vol2_entities[RADIO_TOWER_6F_ENT])
    assert {struct.unpack_from("<H", n, 0)[0] for n in rt6_ent["npcs"]} == {RADIO_TOWER_COLRESS_UID, RADIO_TOWER_N_UID}

    dd_ent = parse_entity_table(vol2_entities[DRAGONS_DEN_ENT])
    dd_uids = {struct.unpack_from("<H", n, 0)[0] for n in dd_ent["npcs"]}
    assert DRAGONS_DEN_HILBERT_UID in dd_uids and DRAGONS_DEN_N_UID in dd_uids
    assert struct.pack("<HHH", OP_WORK_SET_CONST, UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SIEGE) in vol2_scripts[DRAGONS_DEN_SCR]

    bell_ent = parse_entity_table(vol2_entities[BELL_TOWER_SUMMIT_ENT])
    assert bell_ent["warps"] == orig_bell_warps
    assert {struct.unpack_from("<H", n, 0)[0] for n in bell_ent["npcs"]} == {3}
    assert len(bell_ent["triggers"]) == 0

    # 8. Verify Stage 4B Johto World-Building pointer tables, 34-char budgets & text round-trip.
    wb = report["johto_world_building"]
    assert wb["hooks_patched"] == len(JOHTO_WORLD_BUILDING_SPECS)
    for scr_id, orig_tbl in orig_world_entries.items():
        assert script_entries(vol2_scripts[scr_id]) == orig_tbl
    decoded_cache: dict[int, list[str]] = {}
    for hook in wb["hooks"]:
        _validate_gen5_line_budget(hook["resolved_text"], f"dryrun:{hook['key']}")
        tb = hook["text_bank"]
        if tb not in decoded_cache:
            decoded_cache[tb] = decode_gen5_text(vol2_texts[tb])
        assert decoded_cache[tb][hook["msg_id"]] == _plain(hook["resolved_text"])

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Verify all patches against local ROMs in memory")
    parser.add_argument("--vol2-rom", type=Path, default=None, help="Path to Boundless Black 2 ROM")
    parser.add_argument("--bw1-rom", type=Path, default=None, help="Path to clean Pokémon Black (US/EU) ROM")
    args = parser.parse_args()

    if not args.dry_run:
        parser.error("Pass --dry-run to verify patches against local ROMs (normal builds import apply_unwritten_story_scripts).")

    vol2_path = _locate_rom(
        ("build/nds/unwritten_base.nds", "roms/boundless_black2.nds", "roms/boundless_black2_enhanced.nds"),
        args.unwritten_base_rom,
    )
    bw1_path = _locate_rom(
        ("roms/Pokémon Black (USA, Europe).nds", "roms/Pokemon Black (USA, Europe).nds", "roms/black.nds"),
        args.bw1_rom,
    )
    report = verify_dry_run(vol2_path, bw1_path)
    acc = report["accumula_ideology"]
    fsh = report["foreshadowing"]
    ah = report["aspertia_house"]
    ac = report["aspertia_city"]
    cas = report["castelia_ferry"]
    ilx = report["ilex_shrine"]
    joh = report["johto_cleanup"]
    clues = report["johto_clues"]
    wb = report["johto_world_building"]
    print(f"[story-scripts] DRY-RUN PASS ({vol2_path.name} + {bw1_path.name})")
    print(
        f"  1. Accumula Act I + R2:   BW1 scr={acc['script_id']} init={BW1_ACCUMULA_INIT_SCR} txt={acc['text_bank']} "
        f"work={acc['work_ideology']} act1={acc['routine_offset']} r2={acc['return2_offset']}"
    )
    print(f"  2. Foreshadowing Beats:   {fsh['beats_patched']} surgical beats ({[b['beat'] for b in fsh['beats']]})")
    print(
        f"  3. Act III Aspertia:      House scr={ah['script_id']}/txt={ah['text_bank']} + "
        f"City scr={ac['script_id']}/txt={ac['text_bank']} flag={ac['flag_done']} starters={ac['starters']}"
    )
    print(
        f"  4. Castelia Pier Ferry:   BW2 scr={cas['script_id']} flag={cas['flag_gate']} "
        f"helper={cas['helper_offset']} (entries={cas['entries']})"
    )
    print(
        f"  5. Ilex Forest Shrine:    BW2 scr={ilx['script_id']} txt={ilx['text_bank']} ent={ilx['entity_id']} "
        f"shrine={ilx['shrine_routine_offset']} (-{ilx['removed_npcs']} NPCs, -{ilx['removed_triggers']} triggers)"
    )
    print(
        f"  6. Johto Cleanup:         {joh['zones_patched']} zones patched "
        f"(-{joh['total_removed_npcs']} NPCs, -{joh['total_removed_triggers']} triggers)"
    )
    print(
        f"  7. Johto Clues & Hilbert: Olivine={clues['olivine_harbor']['routine_offset']}, "
        f"Ecruteak={clues['ecruteak_burned_tower']['ecruteak_offset']}/BT={clues['ecruteak_burned_tower']['burned_tower_offset']}, "
        f"Radio6F(Colress)={clues['radio_tower_6f']['routine_offset']}, "
        f"DragonsDen(Hilbert)={clues['dragons_den_hilbert']['routine_offset']}"
    )
    print(
        f"  8. Johto World-Building:  {wb['hooks_patched']} hooks across {len(wb['zones_enriched'])} zones "
        f"(catalog={wb['catalog_loaded']}, fallback={wb['fallback_used']}, original={wb['original_used']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
