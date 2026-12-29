#!/usr/bin/env python3
"""Clean-room Act III Johto Siege, Boat & Epilogue script patcher for Pokémon Unwritten.

Composes cleanly AFTER `tools/unwritten/story_scripts.py::apply_unwritten_story_scripts()` on the
Vol. II NARC file lists (`vol2_scripts`, `vol2_texts`, `vol2_entities`), implementing:
  1. Olivine <-> Cianwood Lv. 5 Dock Boat (`z=1025` Olivine Harbor, `z=1024` Olivine City,
     `z=1079` Cianwood City) so Act III players can sail directly to Cianwood for
     Gym #1 (Chuck, Cap 24) without Surf and return anytime.
  2. `S3-05D` and `S3-05F` Mid-Act Escalation:
     - Violet / Sprout Tower 3F (`z=1109`): solo Silver Clash #1 (`tr=1083`, Cap 39) as
       Giovanni's groomed enforcer (N is NOT present here).
     - Azalea Town (`z=1038`) & Kurt's House (`z=1118`): injured/thankful Kurt sharing
       Ilex Forest's Voice of the Forest lore + Azalea patrol reaction.
     - Ilex Forest (`z=1120`): unavoidable path beat past Ilex Shrine where Hilbert's
       scratched Pokédex hums, startling Celebi out in a burst of green light; Silver
       sees it, battles for the Pokédex (`tr=1225`, Cap 44) and runs to tell Giovanni (Phase 3 trigger).
  3. Phase 3 Occupied Mahogany (`S3-06A`, `z=1051`) & Blackthorn (`S3-06D`, `z=1055`):
     - Marching mid-city Team Rocket Grunts challenging Rosa (`tr=1245`, `tr=1246`,
       `tr=1205`), adapted town NPCs reacting to occupation vs. liberation, and retreating
       Rocket Grunts + Executive Proton (`tr=1205`/`1206`/`1207`) near Blackthorn /
       Dragon's Den whispering that a red-capped Unova Champion just wiped out their squad.
  4. `S3-08A` Ilex Forest Siege Gate (`z=1120`, gating Celebi's Return #1 Shrine):
     - Active while `UNWRITTEN_WORK_ACT3_CHAPTER == CHAPTER_SIEGE`: N and Hilbert are already there.
     - Rocket sentries (`tr=1247`/`1248`) -> Groomed Silver Clash #2 (`tr=1244`, Cap 59) ->
       Giovanni boss fight (`TRAINER_GIOVANNI_ILEX = 1249`), with Present N calling out
       Giovanni's father-son leash face-to-face before Silver breaks free and Celebi opens
       `S3-09` Return #1.
     - Route 34 South Gate (`z=1127`) turns back northern approaches during Stage 4 until
       the siege clears so players enter through the Azalea southern clearing trigger.
  5. Retired epilogue shim: Accumula Return #2 (`S3-11`) is the true finale.
"""
from __future__ import annotations

from pathlib import Path
import sqlite3
import struct
import sys
from typing import Callable, NamedTuple

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.story.cinematic_director import (  # noqa: E402
    BGM_EMOTION,
    BGM_GIOVANNI,
    BGM_SHADOW_TRIAD,
    BGM_SILVER,
    BGM_TROUBLE,
    OP_FADE_IN_WHITE_Q,
    OP_FADE_OUT_WHITE_Q,
    OP_FADE_WAIT,
    SHOT_CLOSEUP,
    SHOT_STANDARD,
    SPECIES_CELEBI,
    CinematicScriptBuilder,
    face_cmd,
    hop_in_place_cmd,
    recoil_cmd,
    walk_cmd,
)
from tools.unwritten.field_events import entry_offset, script_entries  # noqa: E402
from tools.unwritten.story_dialogue import (  # noqa: E402
    SCENES_DIR,
    CatalogDialogueRef,
    load_all_scene_strings,
    load_story_json,
)
from tools.unwritten.story_scripts import (  # noqa: E402
    ACTION_GAG_ENDING,
    ACTOR_UID_PLAYER,
    CMP_EQ,
    CMP_GE,
    CMP_LT,
    CMP_NE,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
    ILEX_FOREST_ENT,
    ILEX_FOREST_SCR,
    ILEX_FOREST_TXT,
    ILEX_CELEBI_UID,
    ILEX_COLRESS_UID,
    OBJ_CELEBI,
    OBJ_COLRESS,
    OBJ_HILBERT,
    OBJ_N,
    OBJ_WEAVILE,
    UNWRITTEN_FLAG_HIDE_DEN_ELDER,
    UNWRITTEN_FLAG_HIDE_ILEX_COLRESS,
    MOV_ELLIPSIS,
    MOV_EXMARK,
    MOV_WAIT_8F,
    MOV_WAIT_16F,
    OLIVINE_HARBOR_SCR,
    OLIVINE_HARBOR_TXT,
    CHAPTER_KIDNAPPED,
    CHAPTER_SIEGE,
    UNWRITTEN_WORK_ACT3_CHAPTER,
    STAGE_ACT3_JOHTO,
    STAGE_TRUE_ENDING,
    UNWRITTEN_WORK_CAMPAIGN_STAGE,
    UNWRITTEN_WORK_STORY_ACTION,
    _align4,
    _append_texts,
    _set_entry_offset,
    _validate_gen5_line_budget,
    append_npc_to_entity_table,
    append_trigger_to_entity_table,
    locate_johto_catalog_db,
    make_npc_record,
    make_trigger_record,
    resolve_catalog_dialogue,
)

# ---------------------------------------------------------------------------
# Verified Gen 5 VM Opcodes (pokebw2 `script_command_trainer.c` / `map_change.c`)
# ---------------------------------------------------------------------------

OP_TRAINER_BATTLE = 0x0085     # <HHHH: (op, trainer1, trainer2, flags)
OP_CALL_TRAINER_LOSE = 0x008C  # <H: (op) -> EventBattleLose + VM_Halt
OP_BATTLE_IS_VICTORY = 0x008D  # <HH: (op, dst_var) -> 1 win / 0 defeat
OP_TRAINER_BATTLE_END = 0x008E # <H: (op) -> fade back into field after win
OP_FADE_SET = 0x00B3           # <5H: (op, screens, start, end, frames per step)
OP_FADE_SET_WAIT = 0x00B4
OP_MAP_CHANGE_WARP = 0x00C2    # <5H: (op, zone_id, x, z, dir) (y=0)
OP_MAP_CHANGE_CORE = 0x00C4    # <6H: (op, zone_id, x, y, z, dir)
SCRIPT_LANDINGS: set[tuple[int, int, int]] = set()  # every (zone, x, z) a script warps to; the pak build checks them

# ---------------------------------------------------------------------------
# Collision-Free Unwritten Johto Siege & Epilogue Flags (0x3E30..0x3E3D)
# Verified zero refs across entire BB2 ROM, C runtime, and story_scripts.py (0x3E20..0x3E2E).
# ---------------------------------------------------------------------------

UNWRITTEN_FLAG_SILVER_SPROUT_DONE = 0x3E30
UNWRITTEN_FLAG_KURT_LORE_HEARD = 0x3E31
UNWRITTEN_FLAG_ILEX_CELEBI_SEEN = 0x3E32
UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS = 0x3E34
UNWRITTEN_FLAG_MAHOGANY_GRUNT1_DONE = 0x3E35
UNWRITTEN_FLAG_MAHOGANY_GRUNT2_DONE = 0x3E36
UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS = 0x3E37
UNWRITTEN_FLAG_BLACKTHORN_PATROL_DONE = 0x3E38
UNWRITTEN_FLAG_HIDE_ILEX_SIEGE = 0x3E39
UNWRITTEN_FLAG_ILEX_SENTRY1_DONE = 0x3E3A
UNWRITTEN_FLAG_ILEX_SENTRY2_DONE = 0x3E3B
UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED = 0x3E3C
UNWRITTEN_FLAG_EPILOGUE_SEEN = 0x3E3D
UNWRITTEN_FLAG_HIDE_GOLDENROD_ROCKETS = 0x3E44
UNWRITTEN_FLAG_GOLDENROD_PATROL1_DONE = 0x3E45
UNWRITTEN_FLAG_GOLDENROD_PATROL2_DONE = 0x3E46
UNWRITTEN_FLAG_BLACKTHORN_PROTON_DONE = 0x3E33

ALL_SIEGE_FLAGS: dict[str, int] = {
    "UNWRITTEN_FLAG_SILVER_SPROUT_DONE": UNWRITTEN_FLAG_SILVER_SPROUT_DONE,
    "UNWRITTEN_FLAG_KURT_LORE_HEARD": UNWRITTEN_FLAG_KURT_LORE_HEARD,
    "UNWRITTEN_FLAG_ILEX_CELEBI_SEEN": UNWRITTEN_FLAG_ILEX_CELEBI_SEEN,
    "UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS": UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS,
    "UNWRITTEN_FLAG_MAHOGANY_GRUNT1_DONE": UNWRITTEN_FLAG_MAHOGANY_GRUNT1_DONE,
    "UNWRITTEN_FLAG_MAHOGANY_GRUNT2_DONE": UNWRITTEN_FLAG_MAHOGANY_GRUNT2_DONE,
    "UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS": UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS,
    "UNWRITTEN_FLAG_BLACKTHORN_PATROL_DONE": UNWRITTEN_FLAG_BLACKTHORN_PATROL_DONE,
    "UNWRITTEN_FLAG_BLACKTHORN_PROTON_DONE": UNWRITTEN_FLAG_BLACKTHORN_PROTON_DONE,
    "UNWRITTEN_FLAG_HIDE_ILEX_SIEGE": UNWRITTEN_FLAG_HIDE_ILEX_SIEGE,
    "UNWRITTEN_FLAG_ILEX_SENTRY1_DONE": UNWRITTEN_FLAG_ILEX_SENTRY1_DONE,
    "UNWRITTEN_FLAG_ILEX_SENTRY2_DONE": UNWRITTEN_FLAG_ILEX_SENTRY2_DONE,
    "UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED": UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED,
    "UNWRITTEN_FLAG_EPILOGUE_SEEN": UNWRITTEN_FLAG_EPILOGUE_SEEN,
    "UNWRITTEN_FLAG_HIDE_GOLDENROD_ROCKETS": UNWRITTEN_FLAG_HIDE_GOLDENROD_ROCKETS,
    "UNWRITTEN_FLAG_GOLDENROD_PATROL1_DONE": UNWRITTEN_FLAG_GOLDENROD_PATROL1_DONE,
    "UNWRITTEN_FLAG_GOLDENROD_PATROL2_DONE": UNWRITTEN_FLAG_GOLDENROD_PATROL2_DONE,
}

# Vanilla BB2 flags/works touched for clean Sprout Tower / Blackthorn handoff
FLAG_HIDE_SPROUT_SILVER = 0x35A3
WORK_SPROUT_SILVER_SCENE = 0x510B
FLAG_BLACKTHORN_DEN_GRUNT = 0x3FB6
FLAG_BLACKTHORN_DEN_GRUNT_AFTER = 0x3FB7
BLACKTHORN_DEN_GRUNT_UID = 6
BLACKTHORN_DEN_GRUNT_AFTER_UID = 7
BLACKTHORN_DEN_ELDER_UID = 12

# ---------------------------------------------------------------------------
# Verified Zone / Script / Text / Entity / OW Model / Trainer IDs
# ---------------------------------------------------------------------------

ZONE_OLIVINE_CITY = 1024
ZONE_OLIVINE_HARBOR = 1025
ZONE_AZALEA_TOWN = 1038
ZONE_GOLDENROD_CITY = 1040
ZONE_MAHOGANY_TOWN = 1051
ZONE_BLACKTHORN_CITY = 1055
ZONE_CIANWOOD_CITY = 1079
ZONE_SPROUT_TOWER_3F = 1109
ZONE_KURT_HOUSE = 1118
ZONE_ILEX_FOREST = 1120

OLIVINE_HARBOR_ENT = 638
OLIVINE_CITY_SCR = 1331
OLIVINE_CITY_TXT = 697
OLIVINE_CITY_ENT = 637
CIANWOOD_CITY_SCR = 1441
CIANWOOD_CITY_TXT = 752
CIANWOOD_CITY_ENT = 692

SPROUT_TOWER_3F_SCR = 1501
SPROUT_TOWER_3F_TXT = 782
SPROUT_TOWER_SILVER_UID = 6

AZALEA_TOWN_SCR = 1359
AZALEA_TOWN_TXT = 711
KURT_HOUSE_SCR = 1519
KURT_HOUSE_TXT = 791

GOLDENROD_CITY_SCR = 1363
GOLDENROD_CITY_TXT = 713
GOLDENROD_CITY_ENT = 653

MAHOGANY_TOWN_SCR = 1385
MAHOGANY_TOWN_TXT = 724
MAHOGANY_TOWN_ENT = 664

BLACKTHORN_CITY_SCR = 1393
BLACKTHORN_CITY_TXT = 728
BLACKTHORN_CITY_ENT = 668

# Verified BB2 Overworld Actor Model IDs (`a/0/4/7` & `a/2/4/7`)
OBJ_GIOVANNI = 258     # Official BW2 PWT Giovanni OW sprite (`a/0/4/8[236]`, completed to 12 frames at build time)
GIOVANNI_OW_TEX_ID = 236

# Completed 32x32 4bpp frames for vanilla BW2 PWT Giovanni (`a/0/4/8[236]`), whose unused
# UP (f0..f2) and DOWN-walk (f4..f5) slots ship with Game Freak black 'X' placeholders.
# Uses only Giovanni's existing 16-color BTX0 palette (f3 / f6..f11 preserved byte-for-byte).
_GIOVANNI_PATCH_FRAMES: dict[int, tuple[str, ...]] = {
    0: (  # UP idle
        "................................",
        "................................",
        "............666...66............",
        "...........f67766677f...........",
        "...........f67766777f...........",
        "..........f6667777766f..........",
        ".........ff6667777766ff.........",
        "........f6ff66677766ff6f........",
        ".......f66ff66666666ff66f.......",
        ".......f666ff666666ff666f.......",
        ".......f766ffffffffff667f.......",
        "........f77666666666677f........",
        ".........ff7766666677ff.........",
        ".........f6ffffffffff6f.........",
        ".........f666666666666f.........",
        ".........f966666666669f.........",
        "..........f6666666666f..........",
        "..........ff66666666ff..........",
        "..........67ffffffff76..........",
        "..........676776677676..........",
        ".........f776777677677f.........",
        ".........67677776777676.........",
        "........f77677766777677f........",
        ".......fa7f.f776677f.f7af.......",
        ".......fbbff76766767ffbbf.......",
        "........ff.f77766777f.ff........",
        "..........f6767ff7676f..........",
        "..........f6677ff7766f..........",
        "...........f666ff666f...........",
        "...........f6ff..ff6f...........",
        "...........fff....fff...........",
        "................................",
    ),
    1: (  # UP walk left
        "................................",
        "................................",
        "................................",
        "............666...66............",
        "...........f67766677f...........",
        "...........f67766777f...........",
        "..........f6667777766f..........",
        ".........ff6667777766ff.........",
        "........f6ff66677766ff6f........",
        ".......f66ff66666666ff66f.......",
        ".......f666ff666666ff666f.......",
        ".......f766ffffffffff667f.......",
        "........f77666666666677f........",
        ".........ff7766666677ff.........",
        ".........f6ffffffffff6f.........",
        ".........f666666666666f.........",
        ".........f966666666669f.........",
        "..........f6666666666f..........",
        "..........ff66666666ff..........",
        "..........67ffffffff76..........",
        ".........f776776677676..........",
        "........f7767776677677f.........",
        "........676777766777676.........",
        ".......fa7f777766777677f........",
        ".......fbbff76766767f7af........",
        "........ff.f77766777ffbbf.......",
        "..........f6767ff7676fff........",
        "..........f6677ff7766f..........",
        "...........f66fff666f...........",
        "...........fff...f6ff...........",
        ".................fff............",
        "................................",
    ),
    4: (  # DOWN walk left (pocket square locked on x=18..19 matching f3)
        "................................",
        "................................",
        "................................",
        "............666...66............",
        "...........f67766677f...........",
        "...........f67766777f...........",
        "..........f6667777766f..........",
        ".........ff6667777766ff.........",
        "........f6ff66677766ff6f........",
        ".......f66ff66666666ff66f.......",
        ".......f666ff666666ff666f.......",
        ".......f766ffffffffff667f.......",
        "........f7766ffffff6677f........",
        "........61f7766666677f16........",
        "........f96f67777776f69f........",
        ".........f195ffffff591f.........",
        "..........6a5faaaaf5a6..........",
        "..........fabbbbbbbbaf..........",
        "...........faccccccaf...........",
        "..........67f9caac9f76..........",
        ".........f776ff11ff676..........",
        "........f77676ee676776..........",
        "........67676764666367f.........",
        ".......fa7ff76ff663367f.........",
        ".......fbbff776f77f.f7af........",
        "........ff.f76776767ffbbf.......",
        "..........f677776777f.ff........",
        "..........f667677676f...........",
        "...........f6677f666f...........",
        "...........fff..f6ff............",
        "................fff.............",
        "................................",
    ),
    5: (  # DOWN walk right (pocket square locked on x=18..19 matching f3)
        "................................",
        "................................",
        "................................",
        "............666...66............",
        "...........f67766677f...........",
        "...........f67766777f...........",
        "..........f6667777766f..........",
        ".........ff6667777766ff.........",
        "........f6ff66677766ff6f........",
        ".......f66ff66666666ff66f.......",
        ".......f666ff666666ff666f.......",
        ".......f766ffffffffff667f.......",
        "........f7766ffffff6677f........",
        "........61f7766666677f16........",
        "........f96f67777776f69f........",
        ".........f195ffffff591f.........",
        "..........6a5faaaaf5a6..........",
        "..........fabbbbbbbbaf..........",
        "...........faccccccaf...........",
        "..........67f9caac9f76..........",
        "..........676ff11ff677f.........",
        "..........67676ee67677f.........",
        ".........f7767646663676.........",
        ".........f776f76ff3367af........",
        "........fa7f.f776f77ffbbf.......",
        ".......fbbff76776767f.ff........",
        "........ff.f77776776f...........",
        "...........f67677666f...........",
        "...........f666f7766f...........",
        "............ff6f..fff...........",
        ".............fff................",
        "................................",
    ),
}
_GIOVANNI_PATCH_FRAMES[2] = tuple(row[::-1] for row in _GIOVANNI_PATCH_FRAMES[1])


def patch_giovanni_ow_sprite(btx_bytes: bytes) -> bytes:
    """Replace vanilla BW2 PWT Giovanni's 5 black 'X' placeholder frames (f0..f2, f4..f5) in `a/0/4/8[236]`."""
    if len(btx_bytes) < 6648 or btx_bytes[:4] != b"BTX0":
        raise ValueError(f"Unexpected Giovanni BTX0 size/magic: len={len(btx_bytes)}, magic={btx_bytes[:4]!r}")
    out = bytearray(btx_bytes)
    tex0_off = struct.unpack_from("<I", out, 16)[0]
    tex_data_off = tex0_off + struct.unpack_from("<I", out, tex0_off + 20)[0]
    for frame_idx, rows in _GIOVANNI_PATCH_FRAMES.items():
        if len(rows) != 32 or any(len(r) != 32 for r in rows):
            raise ValueError(f"Invalid 32x32 pixel grid for Giovanni frame {frame_idx}")
        tile = bytearray(512)
        for y, row in enumerate(rows):
            for x in range(0, 32, 2):
                lo = 0 if row[x] == "." else int(row[x], 16)
                hi = 0 if row[x + 1] == "." else int(row[x + 1], 16)
                tile[(y * 32 + x) // 2] = lo | (hi << 4)
        off = tex_data_off + frame_idx * 512
        out[off : off + 512] = tile
    return bytes(out)
OBJ_SILVER = 8382      # Verified in Sprout Tower 3F (`z=1109`) & Olivine City (`z=1024`)
OBJ_SAILOR = 8643      # Verified in Olivine Harbor (`z=1025`) & Olivine City (`z=1024`)
OBJ_ROCKET_GRUNT = 8682  # Verified in Blackthorn (`z=1055`), Dragon's Den (`z=1182`), Ilex (`z=1120`)
OBJ_KURT = 8696        # Verified in Kurt's House (`z=1118`)
OBJ_PROTON = 8733      # Verified in Dragon Shrine (`z=1183`)

# Verified Option A Johto Trainer IDs (`data/unwritten/johto_option_a_trainers.json`)
TRAINER_SILVER_1 = 1083          # Sprout Tower 3F Clash #1 (Cap 39)
TRAINER_BLACKTHORN_GRUNT = 1205  # Blackthorn Street Rocket Grunt (Cap 59)
TRAINER_DRAGONSDEN_GRUNT = 1206  # Dragon's Den Rocket Grunt (Cap 59)
TRAINER_PROTON = 1207            # Executive Proton (Cap 59)
TRAINER_SILVER_ILEX = 1225       # Ilex Forest, for the Pokédex (Cap 44)
TRAINER_SILVER_2 = 1244          # Ilex Shrine Groomed Silver Clash #2 (Cap 59)
TRAINER_MAHOGANY_GRUNT_1 = 1245  # Mahogany Street Rocket Patrol #1 (Cap 54)
TRAINER_MAHOGANY_GRUNT_2 = 1246  # Mahogany Street Rocket Patrol #2 (Cap 54)
TRAINER_ILEX_SENTRY_1 = 1247     # Ilex Siege Rocket Sentry #1 (Cap 59)
TRAINER_ILEX_SENTRY_2 = 1248     # Ilex Siege Rocket Sentry #2 (Cap 59)
# Option A Cap-59 Rocket Boss slot; points at a single constant for Giovanni's `a/0/9/1` record.
TRAINER_GIOVANNI_ILEX = 1249

# Route 34 South Gate (Ilex Forest North Gate, z=1127)
ZONE_ILEX_GATE_N = 1127
ILEX_GATE_N_SCR = 1537
ILEX_GATE_N_TXT = 800
ILEX_GATE_N_ENT = 740

# New NPC UIDs (verified zero collisions with vanilla BB2 & `story_scripts.py`)
OLIVINE_HARBOR_BOAT_UID = 10
OLIVINE_CITY_BOAT_UID = 20
CIANWOOD_BOAT_UID = 20
MAHOGANY_GRUNT1_UID = 10
MAHOGANY_GRUNT2_UID = 11
BLACKTHORN_PATROL_UID = 20
PATROL_LOCAL_FLAGS = (80, 81)  # map-local and unused in these three cities
BLACKTHORN_PROTON_UID = 21
ILEX_SILVER_SCOUT_UID = 29
ILEX_SENTRY1_UID = 30
ILEX_SENTRY2_UID = 31
ILEX_SILVER_SIEGE_UID = 32
ILEX_GIOVANNI_UID = 33
ILEX_SIEGE_N_UID = 34
ILEX_SIEGE_HILBERT_UID = 35
ILEX_SIEGE_COLRESS_UID = 37
ILEX_WEAVILE_UID = 38
ILEX_TRIAD1_UID = 39
ILEX_TRIAD2_UID = 40
OBJ_SHADOW_TRIAD = 182
SE_BALLS_OFF = 0x055D
GOLDENROD_PATROL1_UID = 30
GOLDENROD_PATROL2_UID = 31

# Verified walkable dock / beach landing coordinates
OLIVINE_HARBOR_BOAT_POS = (55, 54, 65536)       # y=1 pier deck, blocked=False
OLIVINE_CITY_BOAT_POS = (149, 147, 65536)       # y=1 harbor front, blocked=False
OLIVINE_CITY_LANDING = (150, 1, 147, DIR_UP)    # (x, y_grid, z, dir)
CIANWOOD_BOAT_POS = (62, 243, 0)                # y=0 east beach, blocked=False
CIANWOOD_LANDING = (61, 0, 243, DIR_LEFT)       # (x, y_grid, z, dir)

# ---------------------------------------------------------------------------
# Gen 5 Dialogue Copy loaded from data/unwritten/story/scenes/*.json (SSOT)
# ---------------------------------------------------------------------------

JOHTO_SIEGE_SCENES_DIR = SCENES_DIR
_WORLD_DOC = load_story_json("world_building.json")
_SIEGE_STRINGS: dict[str, str] = load_all_scene_strings()
BOAT_OLIVINE_PROMPT_TEXT: str = _SIEGE_STRINGS['BOAT_OLIVINE_PROMPT_TEXT']
BOAT_OLIVINE_DEPART_TEXT: str = _SIEGE_STRINGS['BOAT_OLIVINE_DEPART_TEXT']
BOAT_OLIVINE_STAY_TEXT: str = _SIEGE_STRINGS['BOAT_OLIVINE_STAY_TEXT']
BOAT_CIANWOOD_PROMPT_TEXT: str = _SIEGE_STRINGS['BOAT_CIANWOOD_PROMPT_TEXT']
BOAT_CIANWOOD_DEPART_TEXT: str = _SIEGE_STRINGS['BOAT_CIANWOOD_DEPART_TEXT']
BOAT_CIANWOOD_STAY_TEXT: str = _SIEGE_STRINGS['BOAT_CIANWOOD_STAY_TEXT']
SILVER_SPROUT_PRE_TEXT: str = _SIEGE_STRINGS['SILVER_SPROUT_PRE_TEXT']
SILVER_SPROUT_POST_TEXT: str = _SIEGE_STRINGS['SILVER_SPROUT_POST_TEXT']
KURT_ACT3_LORE_TEXT: str = _SIEGE_STRINGS['KURT_ACT3_LORE_TEXT']
KURT_ACT3_REPEAT_TEXT: str = _SIEGE_STRINGS['KURT_ACT3_REPEAT_TEXT']
AZALEA_PATROL_NPC_TEXT: str = _SIEGE_STRINGS['AZALEA_PATROL_NPC_TEXT']
ILEX_SPOTTED_CELEBI_NARRATE_TEXT: str = _SIEGE_STRINGS['ILEX_SPOTTED_CELEBI_NARRATE_TEXT']
ILEX_SPOTTED_SILVER_SPOT_TEXT: str = _SIEGE_STRINGS['ILEX_SPOTTED_SILVER_SPOT_TEXT']
ILEX_SPOTTED_SILVER_POST_TEXT: str = _SIEGE_STRINGS['ILEX_SPOTTED_SILVER_POST_TEXT']
MAHOGANY_GRUNT1_PRE_TEXT: str = _SIEGE_STRINGS['MAHOGANY_GRUNT1_PRE_TEXT']
MAHOGANY_GRUNT1_POST_TEXT: str = _SIEGE_STRINGS['MAHOGANY_GRUNT1_POST_TEXT']
MAHOGANY_GRUNT2_PRE_TEXT: str = _SIEGE_STRINGS['MAHOGANY_GRUNT2_PRE_TEXT']
MAHOGANY_GRUNT2_POST_TEXT: str = _SIEGE_STRINGS['MAHOGANY_GRUNT2_POST_TEXT']
MAHOGANY_TOWN_OCCUPIED_TEXT: str = _SIEGE_STRINGS['MAHOGANY_TOWN_OCCUPIED_TEXT']
MAHOGANY_TOWN_LIBERATED_TEXT: str = _SIEGE_STRINGS['MAHOGANY_TOWN_LIBERATED_TEXT']
BLACKTHORN_PATROL_PRE_TEXT: str = _SIEGE_STRINGS['BLACKTHORN_PATROL_PRE_TEXT']
BLACKTHORN_PATROL_POST_TEXT: str = _SIEGE_STRINGS['BLACKTHORN_PATROL_POST_TEXT']
BLACKTHORN_PROTON_PRE_TEXT: str = _SIEGE_STRINGS['BLACKTHORN_PROTON_PRE_TEXT']
BLACKTHORN_PROTON_POST_TEXT: str = _SIEGE_STRINGS['BLACKTHORN_PROTON_POST_TEXT']
BLACKTHORN_PROTON_DONE_TEXT: str = _SIEGE_STRINGS['BLACKTHORN_PROTON_DONE_TEXT']
BLACKTHORN_DEN_GRUNT1_TEXT: str = _SIEGE_STRINGS['BLACKTHORN_DEN_GRUNT1_TEXT']
BLACKTHORN_DEN_GRUNT2_TEXT: str = _SIEGE_STRINGS['BLACKTHORN_DEN_GRUNT2_TEXT']
BLACKTHORN_TOWN_OCCUPIED_TEXT: str = _SIEGE_STRINGS['BLACKTHORN_TOWN_OCCUPIED_TEXT']
BLACKTHORN_TOWN_LIBERATED_TEXT: str = _SIEGE_STRINGS['BLACKTHORN_TOWN_LIBERATED_TEXT']
ILEX_SIEGE_TEXT_KEYS: tuple[str, ...] = (
    "ILEX_SENTRY1_PRE_TEXT",
    "ILEX_SENTRY1_POST_TEXT",
    "ILEX_SENTRY1_DONE_TEXT",
    "ILEX_SENTRY2_PRE_TEXT",
    "ILEX_SENTRY2_POST_TEXT",
    "ILEX_SENTRY2_DONE_TEXT",
    "ILEX_SIEGE_N_STANDOFF_TEXT",
    "ILEX_SIEGE_INTRO_GIOVANNI_TEXT",
    "ILEX_SIEGE_N_CALLOUT_TEXT",
    "ILEX_SIEGE_GIOVANNI_ORDER_TEXT",
    "ILEX_SIEGE_N_HOLD_LINE_TEXT",
    "ILEX_SIEGE_SILVER_PRE_TEXT",
    "ILEX_SIEGE_SILVER_BREAK_TEXT",
    "ILEX_SIEGE_GIOVANNI_DISCARD_TEXT",
    "ILEX_SIEGE_GIOVANNI_DEFEAT_TEXT",
    "ILEX_SIEGE_GRUNT_SCANNER_TEXT",
    "ILEX_SIEGE_GIOVANNI_JAMMER_TEXT",
    "ILEX_SIEGE_JAMMER_TEXT",
    "ILEX_SIEGE_N_SILENCED_TEXT",
    "ILEX_SIEGE_TRIAD_TEXT",
    "ILEX_SIEGE_GIOVANNI_RECORDING_TEXT",
    "ILEX_SIEGE_N_TAKEN_TEXT",
    "ILEX_SIEGE_SHRINE_DARK_TEXT",
    "ILEX_SIEGE_SILVER_FREE_TEXT",
    "ILEX_SIEGE_COLRESS_READING_TEXT",
    "ILEX_SIEGE_COLRESS_HO_OH_TEXT",
)
GOLDENROD_PATROL1_PRE_TEXT: str = _SIEGE_STRINGS['GOLDENROD_PATROL1_PRE_TEXT']
GOLDENROD_PATROL1_POST_TEXT: str = _SIEGE_STRINGS['GOLDENROD_PATROL1_POST_TEXT']
GOLDENROD_PATROL2_PRE_TEXT: str = _SIEGE_STRINGS['GOLDENROD_PATROL2_PRE_TEXT']
GOLDENROD_PATROL2_POST_TEXT: str = _SIEGE_STRINGS['GOLDENROD_PATROL2_POST_TEXT']

JOHTO_SIEGE_CATALOG_REFS: dict[str, CatalogDialogueRef] = {
    entry["key"]: CatalogDialogueRef(
        key=entry["key"],
        source_slug=entry["source_slug"],
        bank_id=int(entry["bank_id"]),
        entry_id=int(entry["entry_id"]),
        fallback_text=_SIEGE_STRINGS[entry["fallback_key"]],
    )
    for entry in _WORLD_DOC["siege_catalog_refs"]
}

ALL_SIEGE_DIALOGUE_STRINGS: tuple[tuple[str, str], ...] = tuple(
    (k, _SIEGE_STRINGS[k])
    for k in (
        "BOAT_OLIVINE_PROMPT_TEXT", "BOAT_OLIVINE_DEPART_TEXT", "BOAT_OLIVINE_STAY_TEXT",
        "BOAT_CIANWOOD_PROMPT_TEXT", "BOAT_CIANWOOD_DEPART_TEXT", "BOAT_CIANWOOD_STAY_TEXT",
        "SILVER_SPROUT_PRE_TEXT", "SILVER_SPROUT_POST_TEXT", "KURT_ACT3_LORE_TEXT",
        "KURT_ACT3_REPEAT_TEXT", "AZALEA_PATROL_NPC_TEXT", "ILEX_SPOTTED_CELEBI_NARRATE_TEXT",
        "ILEX_SPOTTED_SILVER_SPOT_TEXT", "ILEX_SPOTTED_SILVER_POST_TEXT", "MAHOGANY_GRUNT1_PRE_TEXT", "MAHOGANY_GRUNT1_POST_TEXT",
        "MAHOGANY_GRUNT2_PRE_TEXT", "MAHOGANY_GRUNT2_POST_TEXT",
        "MAHOGANY_TOWN_OCCUPIED_TEXT", "MAHOGANY_TOWN_LIBERATED_TEXT",
        "BLACKTHORN_PATROL_PRE_TEXT", "BLACKTHORN_PATROL_POST_TEXT",
        "BLACKTHORN_PROTON_PRE_TEXT", "BLACKTHORN_PROTON_POST_TEXT", "BLACKTHORN_PROTON_DONE_TEXT",
        "BLACKTHORN_DEN_GRUNT1_TEXT", "BLACKTHORN_DEN_GRUNT2_TEXT", "BLACKTHORN_TOWN_OCCUPIED_TEXT",
        "BLACKTHORN_TOWN_LIBERATED_TEXT",
        *ILEX_SIEGE_TEXT_KEYS,
        "GOLDENROD_PATROL1_PRE_TEXT", "GOLDENROD_PATROL1_POST_TEXT",
        "GOLDENROD_PATROL2_PRE_TEXT", "GOLDENROD_PATROL2_POST_TEXT",
        "GATE_ILEX_NORTH_SIEGE_BLOCK_TEXT",
    )
)

# ---------------------------------------------------------------------------
# Extended Gen 5 Script Builder & Translation-Invariant Patch Helpers
# ---------------------------------------------------------------------------


class SiegeScriptBuilder(CinematicScriptBuilder):
    """`CinematicScriptBuilder` extended with verified Gen 5 trainer-battle & map-change opcodes."""

    def trainer_battle(self, trainer_id: int, trainer2: int = 0, flags: int = 0) -> None:
        self.emit(struct.pack("<HHHH", OP_TRAINER_BATTLE, trainer_id, trainer2, flags))

    def say(self, msg_id: int, actor_uid: int) -> None:
        self.actor_msg(msg_id, actor_uid)
        self.last_key_wait()
        self.actor_msg_close()

    def narrate(self, msg_id: int) -> None:
        self.system_msg(msg_id)
        self.last_key_wait()
        self.system_msg_close()

    def confirm(self, msg_id: int, no_label: str) -> None:
        self.system_msg(msg_id)
        self.yes_no(0x8020)
        self.system_msg_close()
        self.work_cmp_const(0x8020, 0)
        self.jump_if(CMP_NE, no_label)

    def dim(self, start: int, end: int) -> None:
        self.emit(struct.pack("<5H", OP_FADE_SET, 3, start, end, 3))
        self.emit(struct.pack("<H", OP_FADE_SET_WAIT))

    def gag_ending(self, msg_id: int) -> None:
        """Credits, THE END and a reset without saving."""
        self.dim(0, 8)
        self.narrate(msg_id)
        self.dim(8, 16)
        self.work_set_const(UNWRITTEN_WORK_STORY_ACTION, ACTION_GAG_ENDING)
        self.finish_all()
        self.actors_unpause()
        self.halt()

    def call_trainer_lose(self) -> None:
        self.emit(struct.pack("<H", OP_CALL_TRAINER_LOSE))

    def battle_is_victory(self, dst_var: int = 0x8010) -> None:
        self.emit(struct.pack("<HH", OP_BATTLE_IS_VICTORY, dst_var))

    def trainer_battle_end(self) -> None:
        self.emit(struct.pack("<H", OP_TRAINER_BATTLE_END))

    def map_change_warp(self, zone_id: int, x: int, z: int, direction: int) -> None:
        SCRIPT_LANDINGS.add((zone_id, x, z))
        self.emit(struct.pack("<5H", OP_MAP_CHANGE_WARP, zone_id, x, z, direction))

    def map_change_core(self, zone_id: int, x: int, y: int, z: int, direction: int) -> None:
        SCRIPT_LANDINGS.add((zone_id, x, z))
        self.emit(struct.pack("<6H", OP_MAP_CHANGE_CORE, zone_id, x, y, z, direction))

    def run_trainer_battle(self, trainer_id: int, lose_label: str) -> None:
        self.trainer_battle(trainer_id)
        self.battle_is_victory(0x8010)
        self.work_cmp_const(0x8010, 1)
        self.jump_if(CMP_NE, lose_label)
        self.trainer_battle_end()


def append_script_entry(
    script_blob: bytes,
    build_body: Callable[..., None],
    builder: Callable[[], SiegeScriptBuilder] = SiegeScriptBuilder,
) -> tuple[bytes, int, int]:
    """Append a new 1-based entry to a Gen 5 field script file without breaking existing entries.

    Inserting 4 bytes before the `0xFD13` header sentinel translates the script body by +4
    bytes, preserving every PC-relative branch/call/movement-table offset and 4-byte alignment
    while incrementing each existing header pointer by +4.
    """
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
    new_hdr.extend(struct.pack("<I", 0))  # placeholder for entry n+1

    buf = bytearray(new_hdr)
    buf.extend(script_blob[hdr_end:])  # starts with 0xFD13 sentinel
    routine_off = _align4(buf)
    sb = builder()
    build_body(sb)
    buf.extend(sb.finalize(routine_off))

    struct.pack_into("<I", buf, new_slot_pos, routine_off - (new_slot_pos + 4))
    return bytes(buf), n + 1, routine_off


def wrap_script_entry(
    script_blob: bytes,
    entry_num_1based: int,
    build_wrapper: Callable[..., None],
    builder: Callable[[], SiegeScriptBuilder] = SiegeScriptBuilder,
) -> tuple[bytes, int]:
    """Wrap an existing 1-based script entry by repointing its header slot to a new routine.

    Unlike byte-prefix copying, repointing the header slot never copies PC-relative
    instructions, so it composes cleanly on top of entries already hooked by `story_scripts.py`.
    The wrapper receives `old_off` and falls through via `sb.jump_abs(old_off)`.
    """
    if entry_num_1based < 1:
        raise ValueError(f"Script entry numbers are 1-based, got {entry_num_1based}")
    data = bytearray(script_blob)
    old_off = entry_offset(data, entry_num_1based - 1)
    new_off = _align4(data)
    sb = builder()
    build_wrapper(sb, old_off)
    data.extend(sb.finalize(new_off))
    _set_entry_offset(data, entry_num_1based, new_off)
    return bytes(data), new_off


# ---------------------------------------------------------------------------
# Feature 1: Olivine <-> Cianwood Lv. 5 Dock Boat (`z=1025`, `z=1024`, `z=1079`)
# ---------------------------------------------------------------------------


def _build_boat_sailor_routine(
    sb: SiegeScriptBuilder,
    *,
    msg_prompt: int,
    msg_depart: int,
    msg_stay: int,
    dest_zone: int,
    dest_x: int,
    dest_y: int,
    dest_z: int,
    dest_dir: int,
) -> None:
    sb.actors_pause()
    sb.se_play()
    sb.face_player()
    sb.parent_actor_msg(msg_prompt)
    sb.yes_no(0x8020)
    sb.actor_msg_close()
    sb.work_cmp_const(0x8020, 0)
    sb.jump_if(CMP_NE, "stay")
    sb.parent_actor_msg(msg_depart)
    sb.last_key_wait()
    sb.actor_msg_close()
    sb.map_change_core(dest_zone, dest_x, dest_y, dest_z, dest_dir)
    sb.jump("done")
    sb.label("stay")
    sb.parent_actor_msg(msg_stay)
    sb.last_key_wait()
    sb.actor_msg_close()
    sb.label("done")
    sb.finish_all()
    sb.actors_unpause()
    sb.halt()


def patch_olivine_cianwood_boat(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Wire Lv. 5 Olivine Harbor / Olivine City <-> Cianwood City dock boat sailors."""
    # 1. Olivine Harbor (`z=1025`): boat sailor at walkable pier (55, 54, y=65536) -> Cianwood
    vol2_texts[OLIVINE_HARBOR_TXT], (h_prompt, h_depart, h_stay) = _append_texts(
        vol2_texts[OLIVINE_HARBOR_TXT],
        (BOAT_OLIVINE_PROMPT_TEXT, BOAT_OLIVINE_DEPART_TEXT, BOAT_OLIVINE_STAY_TEXT),
    )
    vol2_scripts[OLIVINE_HARBOR_SCR], harbor_scr_num, harbor_off = append_script_entry(
        vol2_scripts[OLIVINE_HARBOR_SCR],
        lambda sb: _build_boat_sailor_routine(
            sb,
            msg_prompt=h_prompt,
            msg_depart=h_depart,
            msg_stay=h_stay,
            dest_zone=ZONE_CIANWOOD_CITY,
            dest_x=CIANWOOD_LANDING[0],
            dest_y=CIANWOOD_LANDING[1],
            dest_z=CIANWOOD_LANDING[2],
            dest_dir=CIANWOOD_LANDING[3],
        ),
    )
    vol2_entities[OLIVINE_HARBOR_ENT] = append_npc_to_entity_table(
        vol2_entities[OLIVINE_HARBOR_ENT],
        make_npc_record(
            uid=OLIVINE_HARBOR_BOAT_UID,
            obj_id=OBJ_SAILOR,
            scr_id=harbor_scr_num,
            x=OLIVINE_HARBOR_BOAT_POS[0],
            z=OLIVINE_HARBOR_BOAT_POS[1],
            y_fx=OLIVINE_HARBOR_BOAT_POS[2],
            flag=0,
            direction=DIR_DOWN,
        ),
    )

    # 2. Olivine City (`z=1024`): matching harbor-front sailor at (149, 147, y=65536) -> Cianwood
    vol2_texts[OLIVINE_CITY_TXT], (o_prompt, o_depart, o_stay) = _append_texts(
        vol2_texts[OLIVINE_CITY_TXT],
        (BOAT_OLIVINE_PROMPT_TEXT, BOAT_OLIVINE_DEPART_TEXT, BOAT_OLIVINE_STAY_TEXT),
    )
    vol2_scripts[OLIVINE_CITY_SCR], olivine_scr_num, olivine_off = append_script_entry(
        vol2_scripts[OLIVINE_CITY_SCR],
        lambda sb: _build_boat_sailor_routine(
            sb,
            msg_prompt=o_prompt,
            msg_depart=o_depart,
            msg_stay=o_stay,
            dest_zone=ZONE_CIANWOOD_CITY,
            dest_x=CIANWOOD_LANDING[0],
            dest_y=CIANWOOD_LANDING[1],
            dest_z=CIANWOOD_LANDING[2],
            dest_dir=CIANWOOD_LANDING[3],
        ),
    )
    vol2_entities[OLIVINE_CITY_ENT] = append_npc_to_entity_table(
        vol2_entities[OLIVINE_CITY_ENT],
        make_npc_record(
            uid=OLIVINE_CITY_BOAT_UID,
            obj_id=OBJ_SAILOR,
            scr_id=olivine_scr_num,
            x=OLIVINE_CITY_BOAT_POS[0],
            z=OLIVINE_CITY_BOAT_POS[1],
            y_fx=OLIVINE_CITY_BOAT_POS[2],
            flag=0,
            direction=DIR_RIGHT,
        ),
    )

    # 3. Cianwood City (`z=1079`): return boat sailor on east shore (62, 243, y=0) -> Olivine City
    vol2_texts[CIANWOOD_CITY_TXT], (c_prompt, c_depart, c_stay) = _append_texts(
        vol2_texts[CIANWOOD_CITY_TXT],
        (BOAT_CIANWOOD_PROMPT_TEXT, BOAT_CIANWOOD_DEPART_TEXT, BOAT_CIANWOOD_STAY_TEXT),
    )
    vol2_scripts[CIANWOOD_CITY_SCR], cianwood_scr_num, cianwood_off = append_script_entry(
        vol2_scripts[CIANWOOD_CITY_SCR],
        lambda sb: _build_boat_sailor_routine(
            sb,
            msg_prompt=c_prompt,
            msg_depart=c_depart,
            msg_stay=c_stay,
            dest_zone=ZONE_OLIVINE_CITY,
            dest_x=OLIVINE_CITY_LANDING[0],
            dest_y=OLIVINE_CITY_LANDING[1],
            dest_z=OLIVINE_CITY_LANDING[2],
            dest_dir=OLIVINE_CITY_LANDING[3],
        ),
    )
    vol2_entities[CIANWOOD_CITY_ENT] = append_npc_to_entity_table(
        vol2_entities[CIANWOOD_CITY_ENT],
        make_npc_record(
            uid=CIANWOOD_BOAT_UID,
            obj_id=OBJ_SAILOR,
            scr_id=cianwood_scr_num,
            x=CIANWOOD_BOAT_POS[0],
            z=CIANWOOD_BOAT_POS[1],
            y_fx=CIANWOOD_BOAT_POS[2],
            flag=0,
            direction=DIR_LEFT,
        ),
    )

    return {
        "olivine_harbor": {
            "zone_id": ZONE_OLIVINE_HARBOR,
            "script_id": OLIVINE_HARBOR_SCR,
            "entry_num": harbor_scr_num,
            "routine_offset": f"0x{harbor_off:04X}",
            "uid": OLIVINE_HARBOR_BOAT_UID,
            "pos": OLIVINE_HARBOR_BOAT_POS,
            "appended_msgs": [h_prompt, h_depart, h_stay],
        },
        "olivine_city": {
            "zone_id": ZONE_OLIVINE_CITY,
            "script_id": OLIVINE_CITY_SCR,
            "entry_num": olivine_scr_num,
            "routine_offset": f"0x{olivine_off:04X}",
            "uid": OLIVINE_CITY_BOAT_UID,
            "pos": OLIVINE_CITY_BOAT_POS,
            "appended_msgs": [o_prompt, o_depart, o_stay],
        },
        "cianwood_city": {
            "zone_id": ZONE_CIANWOOD_CITY,
            "script_id": CIANWOOD_CITY_SCR,
            "entry_num": cianwood_scr_num,
            "routine_offset": f"0x{cianwood_off:04X}",
            "uid": CIANWOOD_BOAT_UID,
            "pos": CIANWOOD_BOAT_POS,
            "appended_msgs": [c_prompt, c_depart, c_stay],
        },
    }


# ---------------------------------------------------------------------------
# Feature 2: S3-05D and S3-05F — Violet / Azalea / Ilex Forest Mid-Act Escalation
# ---------------------------------------------------------------------------


def patch_silver_and_celebi(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Wire Sprout Tower Silver Clash #1 (S3-05D), then Azalea/Kurt lore and the Ilex Celebi path beat (S3-05F)."""
    # 1. Sprout Tower 3F (`z=1109`, `scr=1501` entry 4): Solo Groomed Silver Clash #1 (NO N!)
    vol2_texts[SPROUT_TOWER_3F_TXT], (msg_silver_pre, msg_silver_post) = _append_texts(
        vol2_texts[SPROUT_TOWER_3F_TXT],
        (SILVER_SPROUT_PRE_TEXT, SILVER_SPROUT_POST_TEXT),
    )

    def _sprout_silver_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "vanilla")
        sb.flag_get(UNWRITTEN_FLAG_SILVER_SPROUT_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "already_done")

        sb.actors_pause()
        # Normalize Rosa from any tile on the 9-tile trigger (x=19..27, z=23) straight to
        # (20, 23) [^] directly aligned with Silver at (20, 20), then recall follower cleanly.
        sb.stage_player(20, 23, DIR_UP, speed=8, axis=0)
        sb.follower_recall()
        sb.camera_take_control()
        sb.camera_pan(20, 21.5, frames=20, distance=SHOT_CLOSEUP)
        sb.bgm(BGM_SILVER)
        sb.actor_move(
            SPROUT_TOWER_SILVER_UID,
            (face_cmd(DIR_DOWN, step_in_place=True), (MOV_EXMARK, 1), walk_cmd(DIR_DOWN, 2, speed="jog")),
        )
        sb.actor_move_wait()
        sb.sleep(8)
        sb.actor_msg(msg_silver_pre, SPROUT_TOWER_SILVER_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.run_trainer_battle(TRAINER_SILVER_1, "silver_lost")
        sb.actor_move(SPROUT_TOWER_SILVER_UID, ((MOV_ELLIPSIS, 1),))
        sb.actor_move_wait()
        sb.actor_msg(msg_silver_post, SPROUT_TOWER_SILVER_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Silver storms cleanly east 1 tile onto open corridor x=21 then 7 tiles south to (21, 29)
        # (dz = +7.5 clears widescreen without touching walls or Sage n1 at (21, 30)) while Rosa watches!
        sb.choreograph({
            SPROUT_TOWER_SILVER_UID: (walk_cmd(DIR_RIGHT, 1, speed="jog"), walk_cmd(DIR_DOWN, 7, speed="jog")),
            ACTOR_UID_PLAYER: ((MOV_WAIT_8F, 1), face_cmd(DIR_DOWN)),
        })
        sb.actor_delete(SPROUT_TOWER_SILVER_UID)
        sb.flag_set(FLAG_HIDE_SPROUT_SILVER)
        sb.flag_set(UNWRITTEN_FLAG_SILVER_SPROUT_DONE)
        sb.work_set_const(WORK_SPROUT_SILVER_SCENE, 1)
        sb.bgm_end()
        sb.camera_release(20)
        sb.follower_release()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

        sb.label("silver_lost")
        sb.camera_release(1)
        sb.follower_release()
        sb.finish_all()
        sb.actors_unpause()
        sb.call_trainer_lose()
        sb.halt()

        sb.label("already_done")
        sb.halt()

        sb.label("vanilla")
        sb.jump_abs(old_off)

    vol2_scripts[SPROUT_TOWER_3F_SCR], sprout_off = wrap_script_entry(
        vol2_scripts[SPROUT_TOWER_3F_SCR],
        4,
        _sprout_silver_wrapper,
    )

    # 2. Kurt's House (`z=1118`, `scr=1519` entry 1) & Azalea Town (`z=1038`, `scr=1359` entry 8)
    vol2_texts[KURT_HOUSE_TXT], (msg_kurt_lore, msg_kurt_repeat) = _append_texts(
        vol2_texts[KURT_HOUSE_TXT],
        (KURT_ACT3_LORE_TEXT, KURT_ACT3_REPEAT_TEXT),
    )

    def _kurt_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "vanilla")
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_TRUE_ENDING)
        sb.jump_if(CMP_GE, "vanilla")
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.flag_get(UNWRITTEN_FLAG_KURT_LORE_HEARD, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "kurt_repeat")
        sb.parent_actor_msg(msg_kurt_lore)
        sb.flag_set(UNWRITTEN_FLAG_KURT_LORE_HEARD)
        sb.jump("kurt_done")
        sb.label("kurt_repeat")
        sb.parent_actor_msg(msg_kurt_repeat)
        sb.label("kurt_done")
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("vanilla")
        sb.jump_abs(old_off)

    vol2_scripts[KURT_HOUSE_SCR], kurt_off = wrap_script_entry(
        vol2_scripts[KURT_HOUSE_SCR],
        1,
        _kurt_wrapper,
    )

    vol2_texts[AZALEA_TOWN_TXT], (msg_azalea_patrol,) = _append_texts(
        vol2_texts[AZALEA_TOWN_TXT],
        (AZALEA_PATROL_NPC_TEXT,),
    )

    def _azalea_npc_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "vanilla")
        sb.flag_get(UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "vanilla")
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.parent_actor_msg(msg_azalea_patrol)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("vanilla")
        sb.jump_abs(old_off)

    vol2_scripts[AZALEA_TOWN_SCR], azalea_off = wrap_script_entry(
        vol2_scripts[AZALEA_TOWN_SCR],
        8,
        _azalea_npc_wrapper,
    )

    # 3. Ilex Forest (`z=1120`): Unavoidable Shrine Path Beat (Celebi startled, Silver battles for the Pokédex)
    vol2_texts[ILEX_FOREST_TXT], (msg_celebi_flash, msg_silver_spot, msg_silver_lost) = _append_texts(
        vol2_texts[ILEX_FOREST_TXT],
        (ILEX_SPOTTED_CELEBI_NARRATE_TEXT, ILEX_SPOTTED_SILVER_SPOT_TEXT, ILEX_SPOTTED_SILVER_POST_TEXT),
    )

    def _ilex_spotted_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "spotted_exit")
        sb.flag_get(UNWRITTEN_FLAG_ILEX_CELEBI_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "spotted_exit")

        sb.actors_pause()
        # 1. Normalize player from any of the 9 trigger tiles onto center clearing (48, 91),
        #    recall follower cleanly so Rosa's backward recoil hop never overlaps her partner,
        #    then pan up to frame the mossy Ilex Shrine (48, 87).
        sb.stage_player(48, 91, DIR_UP, speed=8, axis=0)
        sb.follower_recall()
        sb.camera_take_control()
        sb.camera_pan(48, 88, frames=24, distance=SHOT_CLOSEUP)

        # 2. Pokédex hums -> white flash + real Celebi sprite at (48, 88) right in front of shrine!
        sb.actor_move(ACTOR_UID_PLAYER, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1)))
        sb.actor_move_wait()
        sb.flash_white(hold_frames=4)
        sb.actor_new(48, 88, DIR_DOWN, ILEX_CELEBI_UID, OBJ_CELEBI, 0)
        sb.camera_shake(amp_y=5, period=2, steps=8, decay_y=1, decay_start=3, decay_interval=1)
        sb.pokemon_cry(SPECIES_CELEBI, wait=True)
        sb.choreograph({
            ILEX_CELEBI_UID: (hop_in_place_cmd(DIR_DOWN), (MOV_EXMARK, 1)),
            ACTOR_UID_PLAYER: (recoil_cmd(DIR_DOWN, hop=True), (MOV_WAIT_8F, 1)),
        })
        sb.actor_move(
            ILEX_CELEBI_UID,
            (walk_cmd(DIR_LEFT, 2, speed="dash"), walk_cmd(DIR_UP, 4, speed="dash")),
        )
        sb.actor_move_wait()
        sb.flash_white(hold_frames=2)
        sb.actor_delete(ILEX_CELEBI_UID)
        sb.system_msg(msg_celebi_flash)
        sb.last_key_wait()
        sb.system_msg_close()

        # 3. Silver jogs straight up the open southern forest path (48, 98 -> 48, 93) with zero
        #    pine-canopy occlusion, demands the Pokédex, and runs to tell Giovanni once he has lost.
        sb.camera_pan(48, 92.5, frames=18, distance=SHOT_STANDARD)
        sb.bgm(BGM_SILVER)
        sb.actor_new(48, 98, DIR_UP, ILEX_SILVER_SCOUT_UID, OBJ_SILVER, 0)
        sb.choreograph({
            ILEX_SILVER_SCOUT_UID: (
                walk_cmd(DIR_UP, 5, speed="jog"),
                face_cmd(DIR_UP, step_in_place=True),
                (MOV_EXMARK, 1),
            ),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_DOWN)),
        })
        sb.sleep(8)
        sb.say(msg_silver_spot, ILEX_SILVER_SCOUT_UID)
        sb.run_trainer_battle(TRAINER_SILVER_ILEX, "silver_lost")
        sb.actor_move(ILEX_SILVER_SCOUT_UID, (recoil_cmd(DIR_DOWN, hop=True),))
        sb.actor_move_wait()
        sb.say(msg_silver_lost, ILEX_SILVER_SCOUT_UID)
        sb.actor_move(
            ILEX_SILVER_SCOUT_UID,
            (walk_cmd(DIR_DOWN, 4, speed="dash"),),
        )
        sb.actor_move_wait()
        sb.actor_delete(ILEX_SILVER_SCOUT_UID)
        sb.bgm_end()
        sb.camera_release(22)
        sb.follower_release()
        sb.flag_set(UNWRITTEN_FLAG_ILEX_CELEBI_SEEN)
        sb.finish_all()
        sb.actors_unpause()
        sb.label("spotted_exit")
        sb.halt()

        sb.label("silver_lost")
        sb.camera_release(1)
        sb.follower_release()
        sb.finish_all()
        sb.actors_unpause()
        sb.call_trainer_lose()
        sb.halt()

    vol2_scripts[ILEX_FOREST_SCR], ilex_spotted_scr, ilex_spotted_off = append_script_entry(
        vol2_scripts[ILEX_FOREST_SCR],
        _ilex_spotted_body,
    )
    # 9-tile-wide unavoidable horizontal trigger at z=92 (x=42..50) right south of the shrine
    vol2_entities[ILEX_FOREST_ENT] = append_trigger_to_entity_table(
        vol2_entities[ILEX_FOREST_ENT],
        make_trigger_record(
            scr_id=ilex_spotted_scr,
            expected_val=STAGE_ACT3_JOHTO,
            work_id=UNWRITTEN_WORK_CAMPAIGN_STAGE,
            x=42,
            z=92,
            width=9,
            height=1,
            y_px=0,
        ),
    )

    return {
        "sprout_tower_silver": {
            "zone_id": ZONE_SPROUT_TOWER_3F,
            "script_id": SPROUT_TOWER_3F_SCR,
            "text_bank": SPROUT_TOWER_3F_TXT,
            "trainer_id": TRAINER_SILVER_1,
            "flag_done": f"0x{UNWRITTEN_FLAG_SILVER_SPROUT_DONE:04X}",
            "routine_offset": f"0x{sprout_off:04X}",
            "appended_msgs": [msg_silver_pre, msg_silver_post],
        },
        "kurt_house": {
            "zone_id": ZONE_KURT_HOUSE,
            "script_id": KURT_HOUSE_SCR,
            "text_bank": KURT_HOUSE_TXT,
            "flag_lore": f"0x{UNWRITTEN_FLAG_KURT_LORE_HEARD:04X}",
            "routine_offset": f"0x{kurt_off:04X}",
            "appended_msgs": [msg_kurt_lore, msg_kurt_repeat],
        },
        "azalea_town": {
            "zone_id": ZONE_AZALEA_TOWN,
            "script_id": AZALEA_TOWN_SCR,
            "text_bank": AZALEA_TOWN_TXT,
            "routine_offset": f"0x{azalea_off:04X}",
            "appended_msgs": [msg_azalea_patrol],
        },
        "ilex_shrine_path_beat": {
            "zone_id": ZONE_ILEX_FOREST,
            "script_id": ILEX_FOREST_SCR,
            "entry_num": ilex_spotted_scr,
            "text_bank": ILEX_FOREST_TXT,
            "trainer_id": TRAINER_SILVER_ILEX,
            "flag_seen": f"0x{UNWRITTEN_FLAG_ILEX_CELEBI_SEEN:04X}",
            "routine_offset": f"0x{ilex_spotted_off:04X}",
            "trigger_rect": [42, 92, 9, 1],
            "appended_msgs": [msg_celebi_flash, msg_silver_spot, msg_silver_lost],
        },
    }


# ---------------------------------------------------------------------------
# Feature 3: Phase 3 Occupied Mahogany (S3-06A, `z=1051`) & Blackthorn (S3-06D, `z=1055`)
# ---------------------------------------------------------------------------


class PatrolExit(NamedTuple):
    """How a beaten patrol leaves, and how he leaves with the player just below him."""

    steps: tuple[tuple[int, int], ...]
    steps_if_below: tuple[tuple[int, int], ...]


def runs_along(direction: int, tiles: int, speed: str = "jog") -> PatrolExit:
    """Down a tile, clear of anyone beside him, then along the street."""
    def go(where: int, n: int) -> tuple[int, int]:
        return walk_cmd(where, n, speed=speed)

    return PatrolExit(
        (go(DIR_DOWN, 1), go(direction, tiles)),
        (go(direction, 1), go(DIR_DOWN, 1), go(direction, tiles - 1)),
    )


def show_patrol(sb: SiegeScriptBuilder, local_flag: int, hide_flag: int, done_flag: int) -> None:
    """On entering the map: hide a patrol whose city is clear, or who has already been beaten."""
    sb.flag_set(local_flag)
    for flag in (hide_flag, done_flag):
        sb.flag_get(flag, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, f"patrol_gone_{local_flag}")
    sb.flag_reset(local_flag)
    sb.label(f"patrol_gone_{local_flag}")


def _build_street_rocket_battle(
    sb: SiegeScriptBuilder,
    *,
    flag_done: int,
    trainer_id: int,
    msg_pre: int,
    msg_post: int,
    actor_uid: int,
    msg_done: int | None = None,
    leaves: PatrolExit | None = None,
) -> None:
    """A Rocket who is fought by talking to him. He `leaves` when beaten, or has a line for later (`msg_done`)."""
    if (msg_done is None) == (leaves is None):
        raise ValueError("A beaten Rocket either leaves or has something left to say")
    sb.actors_pause()
    sb.se_play()
    sb.face_player()
    if msg_done is not None:
        sb.flag_get(flag_done, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "already_beaten")
    sb.actor_move(actor_uid, ((MOV_EXMARK, 1),))
    sb.actor_move_wait()
    sb.parent_actor_msg(msg_pre)
    sb.last_key_wait()
    sb.actor_msg_close()
    sb.run_trainer_battle(trainer_id, "lost")
    sb.parent_actor_msg(msg_post)
    sb.last_key_wait()
    sb.actor_msg_close()
    sb.flag_set(flag_done)
    if leaves is not None:
        sb.follower_recall()
        sb.player_get_dir(0x8010)
        sb.work_cmp_const(0x8010, DIR_UP)
        sb.jump_if(CMP_EQ, "player_below")
        sb.actor_move(actor_uid, leaves.steps)
        sb.jump("leaving")
        sb.label("player_below")
        sb.actor_move(actor_uid, leaves.steps_if_below)
        sb.label("leaving")
        sb.actor_move_wait()
        sb.actor_delete(actor_uid)
        sb.follower_release()
    if msg_done is not None:
        sb.jump("end")
        sb.label("already_beaten")
        sb.parent_actor_msg(msg_done)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.label("end")
    sb.finish_all()
    sb.actors_unpause()
    sb.halt()
    sb.label("lost")
    sb.call_trainer_lose()
    sb.halt()


def patch_occupied_cities(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Wire Phase 3 occupied Mahogany (S3-06A, `z=1051`) & Blackthorn (S3-06D, `z=1055`)."""
    # --- 1. Mahogany Town (`z=1051`, `scr=1385`, `txt=724`, `ent=664`) ---
    vol2_texts[MAHOGANY_TOWN_TXT], mah_msgs = _append_texts(
        vol2_texts[MAHOGANY_TOWN_TXT],
        (
            MAHOGANY_GRUNT1_PRE_TEXT,
            MAHOGANY_GRUNT1_POST_TEXT,
            MAHOGANY_GRUNT2_PRE_TEXT,
            MAHOGANY_GRUNT2_POST_TEXT,
            MAHOGANY_TOWN_OCCUPIED_TEXT,
            MAHOGANY_TOWN_LIBERATED_TEXT,
        ),
    )
    (
        m_g1_pre,
        m_g1_post,
        m_g2_pre,
        m_g2_post,
        m_occ,
        m_lib,
    ) = mah_msgs

    vol2_scripts[MAHOGANY_TOWN_SCR], mah_g1_scr, mah_g1_off = append_script_entry(
        vol2_scripts[MAHOGANY_TOWN_SCR],
        lambda sb: _build_street_rocket_battle(
            sb,
            flag_done=UNWRITTEN_FLAG_MAHOGANY_GRUNT1_DONE,
            trainer_id=TRAINER_MAHOGANY_GRUNT_1,
            msg_pre=m_g1_pre,
            msg_post=m_g1_post,
            leaves=runs_along(DIR_LEFT, 10),
            actor_uid=MAHOGANY_GRUNT1_UID,
        ),
    )
    vol2_scripts[MAHOGANY_TOWN_SCR], mah_g2_scr, mah_g2_off = append_script_entry(
        vol2_scripts[MAHOGANY_TOWN_SCR],
        lambda sb: _build_street_rocket_battle(
            sb,
            flag_done=UNWRITTEN_FLAG_MAHOGANY_GRUNT2_DONE,
            trainer_id=TRAINER_MAHOGANY_GRUNT_2,
            msg_pre=m_g2_pre,
            msg_post=m_g2_post,
            leaves=runs_along(DIR_RIGHT, 12),
            actor_uid=MAHOGANY_GRUNT2_UID,
        ),
    )

    def _mahogany_init_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS)
        sb.flag_reset(0x35E7)  # Restore RageCandyBar salesman when street is clear
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "go_old")
        sb.flag_get(UNWRITTEN_FLAG_ILEX_CELEBI_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "go_old")
        sb.flag_get(UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "go_old")
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS)
        sb.flag_set(0x35E7)  # Keep casual salesman off Main Street while Rockets occupy it
        sb.label("go_old")
        show_patrol(sb, PATROL_LOCAL_FLAGS[0], UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS, UNWRITTEN_FLAG_MAHOGANY_GRUNT1_DONE)
        show_patrol(sb, PATROL_LOCAL_FLAGS[1], UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS, UNWRITTEN_FLAG_MAHOGANY_GRUNT2_DONE)
        sb.jump_abs(old_off)

    vol2_scripts[MAHOGANY_TOWN_SCR], mah_init_off = wrap_script_entry(
        vol2_scripts[MAHOGANY_TOWN_SCR],
        9,
        _mahogany_init_wrapper,
    )

    def _mahogany_town_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "vanilla")
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.flag_get(UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "liberated")
        sb.parent_actor_msg(m_occ)
        sb.jump("done")
        sb.label("liberated")
        sb.parent_actor_msg(m_lib)
        sb.label("done")
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("vanilla")
        sb.jump_abs(old_off)

    vol2_scripts[MAHOGANY_TOWN_SCR], mah_npc_off = wrap_script_entry(
        vol2_scripts[MAHOGANY_TOWN_SCR],
        8,
        _mahogany_town_wrapper,
    )

    vol2_entities[MAHOGANY_TOWN_ENT] = append_npc_to_entity_table(
        vol2_entities[MAHOGANY_TOWN_ENT],
        make_npc_record(
            uid=MAHOGANY_GRUNT1_UID,
            obj_id=OBJ_ROCKET_GRUNT,
            scr_id=mah_g1_scr,
            x=143,
            z=48,
            flag=PATROL_LOCAL_FLAGS[0],
            direction=DIR_DOWN,
            move_code=5,  # MOVE_CODE_WALK_RANDOM_LEFT_RIGHT: active mid-city street patrol
            area_w=2,
        ),
    )
    vol2_entities[MAHOGANY_TOWN_ENT] = append_npc_to_entity_table(
        vol2_entities[MAHOGANY_TOWN_ENT],
        make_npc_record(
            uid=MAHOGANY_GRUNT2_UID,
            obj_id=OBJ_ROCKET_GRUNT,
            scr_id=mah_g2_scr,
            x=151,
            z=48,
            flag=PATROL_LOCAL_FLAGS[1],
            direction=DIR_DOWN,
            move_code=5,  # MOVE_CODE_WALK_RANDOM_LEFT_RIGHT: active east road patrol
            area_w=2,
        ),
    )

    # --- 2. Blackthorn City (`z=1055`, `scr=1393`, `txt=728`, `ent=668`) ---
    vol2_texts[BLACKTHORN_CITY_TXT], bt_msgs = _append_texts(
        vol2_texts[BLACKTHORN_CITY_TXT],
        (
            BLACKTHORN_PATROL_PRE_TEXT,
            BLACKTHORN_PATROL_POST_TEXT,
            BLACKTHORN_PROTON_PRE_TEXT,
            BLACKTHORN_PROTON_POST_TEXT,
            BLACKTHORN_PROTON_DONE_TEXT,
            BLACKTHORN_DEN_GRUNT1_TEXT,
            BLACKTHORN_DEN_GRUNT2_TEXT,
            BLACKTHORN_TOWN_OCCUPIED_TEXT,
            BLACKTHORN_TOWN_LIBERATED_TEXT,
        ),
    )
    (
        bt_pat_pre,
        bt_pat_post,
        bt_pro_pre,
        bt_pro_post,
        bt_pro_done,
        bt_den1,
        bt_den2,
        bt_occ,
        bt_lib,
    ) = bt_msgs

    vol2_scripts[BLACKTHORN_CITY_SCR], bt_patrol_scr, bt_patrol_off = append_script_entry(
        vol2_scripts[BLACKTHORN_CITY_SCR],
        lambda sb: _build_street_rocket_battle(
            sb,
            flag_done=UNWRITTEN_FLAG_BLACKTHORN_PATROL_DONE,
            trainer_id=TRAINER_BLACKTHORN_GRUNT,
            msg_pre=bt_pat_pre,
            msg_post=bt_pat_post,
            leaves=runs_along(DIR_LEFT, 12),
            actor_uid=BLACKTHORN_PATROL_UID,
        ),
    )

    def _proton_body(sb: SiegeScriptBuilder) -> None:
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.flag_get(UNWRITTEN_FLAG_BLACKTHORN_PROTON_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "proton_done")
        sb.camera_take_control()
        sb.camera_pan(96, 58.5, y_fx=393216, frames=16, distance=SHOT_CLOSEUP)
        sb.bgm(BGM_TROUBLE)
        sb.actor_move(BLACKTHORN_PROTON_UID, ((MOV_EXMARK, 1),))
        sb.actor_move_wait()
        sb.parent_actor_msg(bt_pro_pre)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.run_trainer_battle(TRAINER_PROTON, "proton_lost")
        sb.parent_actor_msg(bt_pro_post)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.flag_set(UNWRITTEN_FLAG_BLACKTHORN_PROTON_DONE)
        sb.flag_set(FLAG_BLACKTHORN_DEN_GRUNT)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS)
        # Hide flags only count when a map loads, so Rocket leaves now. Proton storms off west. His patrol and the
        # grunt at the Den, whose place the Dragon Clan's elder takes, are both too far away to be seen.
        sb.player_get_pos(0x8010, 0x8011)
        sb.work_cmp_const(0x8010, 95)
        sb.jump_if(CMP_NE, "proton_leaves")
        sb.actor_move(BLACKTHORN_PROTON_UID, (walk_cmd(DIR_DOWN, 1, speed="jog"),))
        sb.actor_move_wait()
        sb.label("proton_leaves")
        sb.actor_move(BLACKTHORN_PROTON_UID, (walk_cmd(DIR_LEFT, 10, speed="jog"),))
        sb.actor_move_wait()
        sb.actor_delete(BLACKTHORN_PROTON_UID)
        sb.actor_delete(BLACKTHORN_PATROL_UID)
        sb.actor_delete(BLACKTHORN_DEN_GRUNT_UID)
        sb.flag_reset(FLAG_BLACKTHORN_DEN_GRUNT_AFTER)
        sb.actor_add(BLACKTHORN_DEN_GRUNT_AFTER_UID)
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_DEN_ELDER)
        sb.actor_add(BLACKTHORN_DEN_ELDER_UID)
        sb.bgm_end()
        sb.camera_release(16)
        sb.jump("proton_end")
        sb.label("proton_done")
        sb.parent_actor_msg(bt_pro_done)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.label("proton_end")
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("proton_lost")
        sb.camera_release(1)
        sb.finish_all()
        sb.actors_unpause()
        sb.call_trainer_lose()
        sb.halt()

    vol2_scripts[BLACKTHORN_CITY_SCR], bt_proton_scr, bt_proton_off = append_script_entry(
        vol2_scripts[BLACKTHORN_CITY_SCR],
        _proton_body,
    )

    def _blackthorn_init_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS)
        sb.flag_reset(0x3600)  # Restore Blackthorn townspeople once Proton is gone
        sb.flag_reset(0x3601)
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "go_old")
        sb.flag_get(UNWRITTEN_FLAG_ILEX_CELEBI_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "go_old")
        sb.flag_get(UNWRITTEN_FLAG_BLACKTHORN_PROTON_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "go_old")
        sb.flag_get(UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "go_old")
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS)
        sb.flag_set(0x3600)  # Keep casual bystanders clear of Executive Proton's occupation
        sb.flag_set(0x3601)
        sb.label("go_old")
        show_patrol(sb, PATROL_LOCAL_FLAGS[0], UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS, UNWRITTEN_FLAG_BLACKTHORN_PATROL_DONE)
        sb.jump_abs(old_off)

    vol2_scripts[BLACKTHORN_CITY_SCR], bt_init_off = wrap_script_entry(
        vol2_scripts[BLACKTHORN_CITY_SCR],
        9,
        _blackthorn_init_wrapper,
    )

    # Retreating Dragon's Den gate Rocket Grunts (`scr=14`, `scr=15`) whispering about Hilbert!
    def _make_den_grunt_wrapper(msg_id: int) -> Callable[[SiegeScriptBuilder, int], None]:
        def _wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
            sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
            sb.jump_if(CMP_NE, "vanilla")
            sb.actors_pause()
            sb.se_play()
            sb.face_player()
            sb.parent_actor_msg(msg_id)
            sb.last_key_wait()
            sb.actor_msg_close()
            sb.finish_all()
            sb.actors_unpause()
            sb.halt()
            sb.label("vanilla")
            sb.jump_abs(old_off)
        return _wrap

    vol2_scripts[BLACKTHORN_CITY_SCR], bt_den1_off = wrap_script_entry(
        vol2_scripts[BLACKTHORN_CITY_SCR],
        14,
        _make_den_grunt_wrapper(bt_den1),
    )
    vol2_scripts[BLACKTHORN_CITY_SCR], bt_den2_off = wrap_script_entry(
        vol2_scripts[BLACKTHORN_CITY_SCR],
        15,
        _make_den_grunt_wrapper(bt_den2),
    )

    def _blackthorn_town_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "vanilla")
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.flag_get(UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "liberated")
        sb.parent_actor_msg(bt_occ)
        sb.jump("done")
        sb.label("liberated")
        sb.parent_actor_msg(bt_lib)
        sb.label("done")
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("vanilla")
        sb.jump_abs(old_off)

    vol2_scripts[BLACKTHORN_CITY_SCR], bt_npc_off = wrap_script_entry(
        vol2_scripts[BLACKTHORN_CITY_SCR],
        1,
        _blackthorn_town_wrapper,
    )

    vol2_entities[BLACKTHORN_CITY_ENT] = append_npc_to_entity_table(
        vol2_entities[BLACKTHORN_CITY_ENT],
        make_npc_record(
            uid=BLACKTHORN_PATROL_UID,
            obj_id=OBJ_ROCKET_GRUNT,
            scr_id=bt_patrol_scr,
            x=92,
            z=73,
            flag=PATROL_LOCAL_FLAGS[0],
            direction=DIR_DOWN,
            move_code=5,  # MOVE_CODE_WALK_RANDOM_LEFT_RIGHT: active mid-city street patrol
            area_w=3,
        ),
    )
    vol2_entities[BLACKTHORN_CITY_ENT] = append_npc_to_entity_table(
        vol2_entities[BLACKTHORN_CITY_ENT],
        make_npc_record(
            uid=BLACKTHORN_PROTON_UID,
            obj_id=OBJ_PROTON,
            scr_id=bt_proton_scr,
            x=96,
            z=58,
            flag=UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS,
            direction=DIR_DOWN,
        ),
    )

    # --- 3. Goldenrod City (`z=1040`, `scr=1363`, `txt=713`, `ent=653`) Radio Tower Rocket Patrols ---
    goldenrod_report: dict | None = None
    if (
        GOLDENROD_CITY_SCR < len(vol2_scripts)
        and vol2_scripts[GOLDENROD_CITY_SCR]
        and GOLDENROD_CITY_TXT < len(vol2_texts)
        and vol2_texts[GOLDENROD_CITY_TXT]
        and GOLDENROD_CITY_ENT < len(vol2_entities)
        and vol2_entities[GOLDENROD_CITY_ENT]
    ):
        vol2_texts[GOLDENROD_CITY_TXT], gr_msgs = _append_texts(
            vol2_texts[GOLDENROD_CITY_TXT],
            (
                GOLDENROD_PATROL1_PRE_TEXT,
                GOLDENROD_PATROL1_POST_TEXT,
                GOLDENROD_PATROL2_PRE_TEXT,
                GOLDENROD_PATROL2_POST_TEXT,
            ),
        )
        g1_pre, g1_post, g2_pre, g2_post = gr_msgs
        vol2_scripts[GOLDENROD_CITY_SCR], gr_p1_scr, gr_p1_off = append_script_entry(
            vol2_scripts[GOLDENROD_CITY_SCR],
            lambda sb: _build_street_rocket_battle(
                sb,
                flag_done=UNWRITTEN_FLAG_GOLDENROD_PATROL1_DONE,
                trainer_id=TRAINER_MAHOGANY_GRUNT_1,
                msg_pre=g1_pre,
                msg_post=g1_post,
                leaves=runs_along(DIR_LEFT, 12),
                actor_uid=GOLDENROD_PATROL1_UID,
            ),
        )
        vol2_scripts[GOLDENROD_CITY_SCR], gr_p2_scr, gr_p2_off = append_script_entry(
            vol2_scripts[GOLDENROD_CITY_SCR],
            lambda sb: _build_street_rocket_battle(
                sb,
                flag_done=UNWRITTEN_FLAG_GOLDENROD_PATROL2_DONE,
                trainer_id=TRAINER_MAHOGANY_GRUNT_2,
                msg_pre=g2_pre,
                msg_post=g2_post,
                leaves=runs_along(DIR_RIGHT, 12),
                actor_uid=GOLDENROD_PATROL2_UID,
            ),
        )

        def _goldenrod_init_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
            sb.flag_set(UNWRITTEN_FLAG_HIDE_GOLDENROD_ROCKETS)
            sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
            sb.jump_if(CMP_NE, "go_old")
            sb.flag_get(UNWRITTEN_FLAG_ILEX_CELEBI_SEEN, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "go_old")
            sb.flag_get(UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_EQ, "go_old")
            sb.flag_reset(UNWRITTEN_FLAG_HIDE_GOLDENROD_ROCKETS)
            sb.label("go_old")
            show_patrol(sb, PATROL_LOCAL_FLAGS[0], UNWRITTEN_FLAG_HIDE_GOLDENROD_ROCKETS, UNWRITTEN_FLAG_GOLDENROD_PATROL1_DONE)
            show_patrol(sb, PATROL_LOCAL_FLAGS[1], UNWRITTEN_FLAG_HIDE_GOLDENROD_ROCKETS, UNWRITTEN_FLAG_GOLDENROD_PATROL2_DONE)
            sb.jump_abs(old_off)

        vol2_scripts[GOLDENROD_CITY_SCR], gr_init_off = wrap_script_entry(
            vol2_scripts[GOLDENROD_CITY_SCR],
            21,  # Verified from init=1364 (`0200 1500 0000 0000`)
            _goldenrod_init_wrapper,
        )
        vol2_entities[GOLDENROD_CITY_ENT] = append_npc_to_entity_table(
            vol2_entities[GOLDENROD_CITY_ENT],
            make_npc_record(
                uid=GOLDENROD_PATROL1_UID,
                obj_id=OBJ_ROCKET_GRUNT,
                scr_id=gr_p1_scr,
                x=87,
                z=66,
                flag=PATROL_LOCAL_FLAGS[0],
                direction=DIR_DOWN,
                move_code=5,
                area_w=2,
            ),
        )
        vol2_entities[GOLDENROD_CITY_ENT] = append_npc_to_entity_table(
            vol2_entities[GOLDENROD_CITY_ENT],
            make_npc_record(
                uid=GOLDENROD_PATROL2_UID,
                obj_id=OBJ_ROCKET_GRUNT,
                scr_id=gr_p2_scr,
                x=91,
                z=63,
                flag=PATROL_LOCAL_FLAGS[1],
                direction=DIR_LEFT,
                move_code=5,
                area_w=2,
            ),
        )
        goldenrod_report = {
            "zone_id": ZONE_GOLDENROD_CITY,
            "script_id": GOLDENROD_CITY_SCR,
            "text_bank": GOLDENROD_CITY_TXT,
            "entity_id": GOLDENROD_CITY_ENT,
            "hide_flag": f"0x{UNWRITTEN_FLAG_HIDE_GOLDENROD_ROCKETS:04X}",
            "grunt_uids": [GOLDENROD_PATROL1_UID, GOLDENROD_PATROL2_UID],
            "grunt_scripts": [gr_p1_scr, gr_p2_scr],
            "offsets": {
                "init": f"0x{gr_init_off:04X}",
                "patrol1": f"0x{gr_p1_off:04X}",
                "patrol2": f"0x{gr_p2_off:04X}",
            },
            "appended_msgs": gr_msgs,
        }

    return {
        "goldenrod_city": goldenrod_report,
        "mahogany_town": {
            "zone_id": ZONE_MAHOGANY_TOWN,
            "script_id": MAHOGANY_TOWN_SCR,
            "text_bank": MAHOGANY_TOWN_TXT,
            "entity_id": MAHOGANY_TOWN_ENT,
            "hide_flag": f"0x{UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS:04X}",
            "grunt_uids": [MAHOGANY_GRUNT1_UID, MAHOGANY_GRUNT2_UID],
            "grunt_scripts": [mah_g1_scr, mah_g2_scr],
            "trainers": [TRAINER_MAHOGANY_GRUNT_1, TRAINER_MAHOGANY_GRUNT_2],
            "offsets": {
                "init": f"0x{mah_init_off:04X}",
                "npc": f"0x{mah_npc_off:04X}",
                "grunt1": f"0x{mah_g1_off:04X}",
                "grunt2": f"0x{mah_g2_off:04X}",
            },
            "appended_msgs": mah_msgs,
        },
        "blackthorn_city": {
            "zone_id": ZONE_BLACKTHORN_CITY,
            "script_id": BLACKTHORN_CITY_SCR,
            "text_bank": BLACKTHORN_CITY_TXT,
            "entity_id": BLACKTHORN_CITY_ENT,
            "hide_flag": f"0x{UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS:04X}",
            "new_uids": [BLACKTHORN_PATROL_UID, BLACKTHORN_PROTON_UID],
            "new_scripts": [bt_patrol_scr, bt_proton_scr],
            "trainers": [TRAINER_BLACKTHORN_GRUNT, TRAINER_PROTON],
            "offsets": {
                "init": f"0x{bt_init_off:04X}",
                "npc": f"0x{bt_npc_off:04X}",
                "patrol": f"0x{bt_patrol_off:04X}",
                "proton": f"0x{bt_proton_off:04X}",
                "den_grunt1": f"0x{bt_den1_off:04X}",
                "den_grunt2": f"0x{bt_den2_off:04X}",
            },
            "appended_msgs": bt_msgs,
        },
    }


# ---------------------------------------------------------------------------
# Feature 4: S3-08A — Ilex Forest Siege Gate (`z=1120`, gating Return #1)
# ---------------------------------------------------------------------------


def patch_s3_08a_ilex_siege_gate(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Rosa joins N and Hilbert against Team Rocket at the shrine, and both of them are taken."""
    vol2_texts[ILEX_FOREST_TXT], siege_msgs = _append_texts(
        vol2_texts[ILEX_FOREST_TXT], tuple(_SIEGE_STRINGS[k] for k in ILEX_SIEGE_TEXT_KEYS)
    )
    msg = dict(zip(ILEX_SIEGE_TEXT_KEYS, siege_msgs, strict=True))

    # 1. Sentry #1 & Sentry #2 individual talk scripts
    vol2_scripts[ILEX_FOREST_SCR], sentry1_scr, sentry1_off = append_script_entry(
        vol2_scripts[ILEX_FOREST_SCR],
        lambda sb: _build_street_rocket_battle(
            sb,
            flag_done=UNWRITTEN_FLAG_ILEX_SENTRY1_DONE,
            trainer_id=TRAINER_ILEX_SENTRY_1,
            msg_pre=msg["ILEX_SENTRY1_PRE_TEXT"],
            msg_post=msg["ILEX_SENTRY1_POST_TEXT"],
            msg_done=msg["ILEX_SENTRY1_DONE_TEXT"],
            actor_uid=ILEX_SENTRY1_UID,
        ),
    )
    vol2_scripts[ILEX_FOREST_SCR], sentry2_scr, sentry2_off = append_script_entry(
        vol2_scripts[ILEX_FOREST_SCR],
        lambda sb: _build_street_rocket_battle(
            sb,
            flag_done=UNWRITTEN_FLAG_ILEX_SENTRY2_DONE,
            trainer_id=TRAINER_ILEX_SENTRY_2,
            msg_pre=msg["ILEX_SENTRY2_PRE_TEXT"],
            msg_post=msg["ILEX_SENTRY2_POST_TEXT"],
            msg_done=msg["ILEX_SENTRY2_DONE_TEXT"],
            actor_uid=ILEX_SENTRY2_UID,
        ),
    )

    # 2. The siege. Row z=88..90 is Rocket's, row z=91 is N's (49) and Hilbert's (47) with the center
    #    lane (48) left open for Rosa, and the two sentries wait on the flanks of row z=92.
    def _fight_sentry(sb: SiegeScriptBuilder, uid: int, n: int, trainer: int, flag: int, step: int, back: int) -> None:
        sb.flag_get(flag, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, f"sentry{n}_done")
        steps = 2 if n == 1 else 1
        sb.choreograph({
            uid: (walk_cmd(step, steps, speed="jog"), face_cmd(step), (MOV_EXMARK, 1)),
            ACTOR_UID_PLAYER: ((MOV_WAIT_8F, 1), face_cmd(back)),
        })
        sb.say(msg[f"ILEX_SENTRY{n}_PRE_TEXT"], uid)
        sb.run_trainer_battle(trainer, "siege_lost")
        sb.actor_move(uid, (recoil_cmd(back, hop=True),))
        sb.actor_move_wait()
        sb.say(msg[f"ILEX_SENTRY{n}_POST_TEXT"], uid)
        if n == 1:
            sb.actor_move(uid, (walk_cmd(back, 1, speed="walk"), face_cmd(step)))
            sb.actor_move_wait()
        sb.flag_set(flag)
        sb.label(f"sentry{n}_done")

    def _siege_climax_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SIEGE)
        sb.jump_if(CMP_NE, "siege_exit")

        sb.actors_pause()
        sb.stage_player(48, 92, DIR_UP, speed=8, axis=0)
        sb.follower_recall()
        sb.camera_take_control()
        sb.camera_pan(48, 89.5, frames=24, distance=SHOT_STANDARD)
        sb.bgm(BGM_GIOVANNI)

        # The standoff N and Hilbert are already in
        sb.actor_move(ILEX_SIEGE_N_UID, ((MOV_EXMARK, 1),))
        sb.actor_move_wait()
        sb.say(msg["ILEX_SIEGE_N_STANDOFF_TEXT"], ILEX_SIEGE_N_UID)
        sb.actor_move(ILEX_GIOVANNI_UID, (walk_cmd(DIR_DOWN, 1, speed="slow"), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.say(msg["ILEX_SIEGE_INTRO_GIOVANNI_TEXT"], ILEX_GIOVANNI_UID)

        # Both sentries go for Rosa behind them
        _fight_sentry(sb, ILEX_SENTRY1_UID, 1, TRAINER_ILEX_SENTRY_1, UNWRITTEN_FLAG_ILEX_SENTRY1_DONE, DIR_RIGHT, DIR_LEFT)
        _fight_sentry(sb, ILEX_SENTRY2_UID, 2, TRAINER_ILEX_SENTRY_2, UNWRITTEN_FLAG_ILEX_SENTRY2_DONE, DIR_LEFT, DIR_RIGHT)

        sb.camera_pan(48, 89.5, frames=18, distance=SHOT_CLOSEUP, wait=False)
        sb.choreograph({
            ACTOR_UID_PLAYER: (face_cmd(DIR_UP), walk_cmd(DIR_UP, 1, speed="walk")),
            ILEX_SIEGE_N_UID: ((MOV_WAIT_8F, 1), face_cmd(DIR_LEFT)),
            ILEX_SIEGE_HILBERT_UID: ((MOV_WAIT_8F, 1), face_cmd(DIR_RIGHT)),
        })
        sb.camera_wait()
        sb.say(msg["ILEX_SIEGE_N_HOLD_LINE_TEXT"], ILEX_SIEGE_N_UID)
        sb.choreograph({
            ILEX_SIEGE_N_UID: (face_cmd(DIR_UP),),
            ILEX_SIEGE_HILBERT_UID: (face_cmd(DIR_UP),),
        })
        sb.say(msg["ILEX_SIEGE_N_CALLOUT_TEXT"], ILEX_SIEGE_N_UID)

        sb.choreograph({
            ILEX_GIOVANNI_UID: (face_cmd(DIR_LEFT, step_in_place=True), (MOV_WAIT_8F, 1)),
            ILEX_SILVER_SIEGE_UID: ((MOV_WAIT_8F, 1), face_cmd(DIR_RIGHT)),
            ILEX_WEAVILE_UID: ((MOV_WAIT_8F, 1), hop_in_place_cmd(DIR_DOWN), (MOV_EXMARK, 1)),
        })
        sb.say(msg["ILEX_SIEGE_GIOVANNI_ORDER_TEXT"], ILEX_GIOVANNI_UID)
        sb.choreograph({
            ILEX_SILVER_SIEGE_UID: (
                walk_cmd(DIR_DOWN, 1, speed="jog"),
                walk_cmd(DIR_RIGHT, 1, speed="jog"),
                face_cmd(DIR_DOWN),
                (MOV_EXMARK, 1),
            ),
            ILEX_GIOVANNI_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_DOWN)),
        })
        sb.party_heal()
        sb.say(msg["ILEX_SIEGE_SILVER_PRE_TEXT"], ILEX_SILVER_SIEGE_UID)
        sb.run_trainer_battle(TRAINER_SILVER_2, "siege_lost")
        sb.actor_move(ILEX_SILVER_SIEGE_UID, ((MOV_ELLIPSIS, 1), face_cmd(DIR_LEFT), (MOV_WAIT_8F, 1)))
        sb.actor_move_wait()
        sb.say(msg["ILEX_SIEGE_SILVER_BREAK_TEXT"], ILEX_SILVER_SIEGE_UID)

        sb.choreograph({
            ILEX_SILVER_SIEGE_UID: (
                walk_cmd(DIR_LEFT, 1, speed="walk"),
                walk_cmd(DIR_UP, 1, speed="walk"),
                face_cmd(DIR_RIGHT),
            ),
            ILEX_GIOVANNI_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_LEFT, step_in_place=True)),
        })
        sb.say(msg["ILEX_SIEGE_GIOVANNI_DISCARD_TEXT"], ILEX_GIOVANNI_UID)
        sb.actor_move(ILEX_GIOVANNI_UID, (walk_cmd(DIR_DOWN, 1, speed="slow"), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.party_heal()
        sb.run_trainer_battle(TRAINER_GIOVANNI_ILEX, "siege_lost")

        # He was playing for time.
        sb.say(msg["ILEX_SIEGE_GIOVANNI_DEFEAT_TEXT"], ILEX_GIOVANNI_UID)
        sb.actor_move(ILEX_SENTRY1_UID, ((MOV_EXMARK, 1),))
        sb.actor_move_wait()
        sb.say(msg["ILEX_SIEGE_GRUNT_SCANNER_TEXT"], ILEX_SENTRY1_UID)
        sb.say(msg["ILEX_SIEGE_GIOVANNI_JAMMER_TEXT"], ILEX_GIOVANNI_UID)
        sb.bgm_silence()
        sb.se_play(SE_BALLS_OFF)
        sb.camera_shake(amp_y=4, period=2, steps=6, decay_y=1, decay_start=2, decay_interval=1)
        sb.narrate(msg["ILEX_SIEGE_JAMMER_TEXT"])
        sb.choreograph({
            ILEX_SIEGE_N_UID: ((MOV_EXMARK, 1), face_cmd(DIR_LEFT)),
            ILEX_SIEGE_HILBERT_UID: (face_cmd(DIR_DOWN), (MOV_ELLIPSIS, 1)),
        })
        sb.say(msg["ILEX_SIEGE_N_SILENCED_TEXT"], ILEX_SIEGE_N_UID)

        sb.emit(struct.pack("<HH", OP_FADE_OUT_WHITE_Q, OP_FADE_WAIT))
        sb.actor_new(49, 92, DIR_UP, ILEX_TRIAD1_UID, OBJ_SHADOW_TRIAD, 0)
        sb.actor_new(47, 92, DIR_UP, ILEX_TRIAD2_UID, OBJ_SHADOW_TRIAD, 0)
        sb.bgm(BGM_SHADOW_TRIAD)
        sb.emit(struct.pack("<HH", OP_FADE_IN_WHITE_Q, OP_FADE_WAIT))
        sb.choreograph({
            ILEX_SIEGE_N_UID: (face_cmd(DIR_DOWN), (MOV_EXMARK, 1)),
            ILEX_SIEGE_HILBERT_UID: (face_cmd(DIR_DOWN),),
            ACTOR_UID_PLAYER: (face_cmd(DIR_RIGHT),),
        })
        sb.say(msg["ILEX_SIEGE_TRIAD_TEXT"], ILEX_TRIAD1_UID)
        sb.actor_move(ACTOR_UID_PLAYER, (face_cmd(DIR_UP),))
        sb.actor_move_wait()
        sb.say(msg["ILEX_SIEGE_GIOVANNI_RECORDING_TEXT"], ILEX_GIOVANNI_UID)
        sb.choreograph({
            ILEX_SIEGE_N_UID: (face_cmd(DIR_LEFT, step_in_place=True),),
            ACTOR_UID_PLAYER: (face_cmd(DIR_RIGHT),),
        })
        sb.say(msg["ILEX_SIEGE_N_TAKEN_TEXT"], ILEX_SIEGE_N_UID)
        sb.emit(struct.pack("<HH", OP_FADE_OUT_WHITE_Q, OP_FADE_WAIT))
        for uid in (ILEX_TRIAD1_UID, ILEX_TRIAD2_UID, ILEX_SIEGE_N_UID, ILEX_SIEGE_HILBERT_UID):
            sb.actor_delete(uid)
        sb.emit(struct.pack("<HH", OP_FADE_IN_WHITE_Q, OP_FADE_WAIT))

        # Rocket leaves west along z=90, then up the Goldenrod trail (x=43) off-screen.
        sb.camera_pan(48, 89, frames=18, distance=SHOT_STANDARD, wait=False)
        sb.choreograph({
            ILEX_GIOVANNI_UID: (walk_cmd(DIR_LEFT, 5, speed="jog"), walk_cmd(DIR_UP, 8, speed="jog")),
            ILEX_SENTRY1_UID: (
                (MOV_WAIT_16F, 1),
                walk_cmd(DIR_LEFT, 2, speed="jog"),
                walk_cmd(DIR_UP, 10, speed="jog"),
            ),
            ILEX_SENTRY2_UID: (
                (MOV_WAIT_16F, 1),
                walk_cmd(DIR_DOWN, 1, speed="jog"),
                walk_cmd(DIR_LEFT, 7, speed="jog"),
                walk_cmd(DIR_UP, 11, speed="jog"),
            ),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_LEFT)),
        })
        sb.camera_wait()
        for uid in (ILEX_GIOVANNI_UID, ILEX_SENTRY1_UID, ILEX_SENTRY2_UID):
            sb.actor_delete(uid)
        sb.bgm_silence(40)
        sb.actor_move(ACTOR_UID_PLAYER, (face_cmd(DIR_UP),))
        sb.actor_move_wait()
        sb.pokemon_cry(SPECIES_CELEBI, wait=True)
        sb.sleep(16)
        sb.narrate(msg["ILEX_SIEGE_SHRINE_DARK_TEXT"])
        sb.bgm(BGM_EMOTION)

        # Silver
        sb.choreograph({
            ILEX_SILVER_SIEGE_UID: (
                (MOV_ELLIPSIS, 1),
                walk_cmd(DIR_DOWN, 1, speed="walk"),
                walk_cmd(DIR_RIGHT, 1, speed="walk"),
                face_cmd(DIR_DOWN, step_in_place=True),
            ),
            ILEX_WEAVILE_UID: (
                (MOV_WAIT_16F, 1),
                walk_cmd(DIR_RIGHT, 1, speed="walk"),
                walk_cmd(DIR_DOWN, 1, speed="walk"),
                face_cmd(DIR_DOWN),
            ),
        })
        sb.say(msg["ILEX_SIEGE_SILVER_FREE_TEXT"], ILEX_SILVER_SIEGE_UID)
        sb.choreograph({
            ILEX_WEAVILE_UID: (walk_cmd(DIR_LEFT, 4, speed="walk"), walk_cmd(DIR_UP, 8, speed="walk")),
            ILEX_SILVER_SIEGE_UID: (
                (MOV_WAIT_8F, 1),
                walk_cmd(DIR_LEFT, 5, speed="walk"),
                walk_cmd(DIR_UP, 8, speed="walk"),
            ),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_LEFT)),
        })
        sb.actor_delete(ILEX_SILVER_SIEGE_UID)
        sb.actor_delete(ILEX_WEAVILE_UID)
        sb.bgm_end()

        # Colress runs up from Azalea and stays with the shrine.
        sb.actor_new(48, 98, DIR_UP, ILEX_SIEGE_COLRESS_UID, OBJ_COLRESS, 0)
        sb.camera_pan(48, 90.5, frames=18, distance=SHOT_STANDARD, wait=False)
        sb.choreograph({
            ILEX_SIEGE_COLRESS_UID: (
                walk_cmd(DIR_UP, 6, speed="jog"),
                face_cmd(DIR_UP, step_in_place=True),
                (MOV_EXMARK, 1),
            ),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), (MOV_WAIT_16F, 1), face_cmd(DIR_DOWN)),
        })
        sb.camera_wait()
        sb.say(msg["ILEX_SIEGE_COLRESS_READING_TEXT"], ILEX_SIEGE_COLRESS_UID)
        sb.actor_move(ILEX_SIEGE_COLRESS_UID, ((MOV_ELLIPSIS, 1), (MOV_EXMARK, 1)))
        sb.actor_move_wait()
        sb.say(msg["ILEX_SIEGE_COLRESS_HO_OH_TEXT"], ILEX_SIEGE_COLRESS_UID)
        sb.choreograph({
            ILEX_SIEGE_COLRESS_UID: (
                walk_cmd(DIR_RIGHT, 1, speed="walk"),
                walk_cmd(DIR_UP, 3, speed="walk"),
                face_cmd(DIR_UP),
            ),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_UP)),
        })
        sb.actor_delete(ILEX_SIEGE_COLRESS_UID)
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_ILEX_COLRESS)
        sb.actor_add(ILEX_COLRESS_UID)
        sb.party_heal()
        sb.camera_release(24)
        sb.follower_release()
        sb.flag_set(UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_ILEX_SIEGE)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_GOLDENROD_ROCKETS)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS)
        sb.flag_set(UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS)
        sb.work_set_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_KIDNAPPED)
        sb.finish_all()
        sb.actors_unpause()
        sb.label("siege_exit")
        sb.halt()

        sb.label("siege_lost")
        sb.camera_release(1)
        sb.follower_release()
        sb.finish_all()
        sb.actors_unpause()
        sb.call_trainer_lose()
        sb.halt()

    vol2_scripts[ILEX_FOREST_SCR], siege_scr, siege_off = append_script_entry(
        vol2_scripts[ILEX_FOREST_SCR],
        _siege_climax_body,
    )

    # 3. Everyone in the siege shares one hide flag; the shrine's own actors stay hidden until it ends.
    def _ilex_init_siege_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(UNWRITTEN_FLAG_HIDE_ILEX_SIEGE)
        sb.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SIEGE)
        sb.jump_if(CMP_NE, "to_old_init")
        sb.flag_reset(UNWRITTEN_FLAG_HIDE_ILEX_SIEGE)
        sb.label("to_old_init")
        sb.jump_abs(old_off)

    vol2_scripts[ILEX_FOREST_SCR], init28_off = wrap_script_entry(
        vol2_scripts[ILEX_FOREST_SCR],
        28,
        _ilex_init_siege_wrapper,
    )

    # 4. Reaching the shrine from any other side during the siege starts it too.
    siege_entry_abs = entry_offset(vol2_scripts[ILEX_FOREST_SCR], siege_scr - 1)

    def _shrine_siege_guard(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SIEGE)
        sb.jump_if(CMP_NE, "to_shrine")
        sb.jump_abs(siege_entry_abs)
        sb.label("to_shrine")
        sb.jump_abs(old_off)

    vol2_scripts[ILEX_FOREST_SCR], shrine_guard_off = wrap_script_entry(
        vol2_scripts[ILEX_FOREST_SCR],
        32,
        _shrine_siege_guard,
    )

    # 5. The cast, and a trigger across the clearing's south edge
    for uid, obj, scr, x, z, direction in (
        (ILEX_SENTRY1_UID, OBJ_ROCKET_GRUNT, sentry1_scr, 45, 92, DIR_RIGHT),
        (ILEX_SENTRY2_UID, OBJ_ROCKET_GRUNT, sentry2_scr, 50, 92, DIR_LEFT),
        (ILEX_SILVER_SIEGE_UID, OBJ_SILVER, siege_scr, 47, 89, DIR_DOWN),
        (ILEX_GIOVANNI_UID, OBJ_GIOVANNI, siege_scr, 48, 88, DIR_DOWN),
        (ILEX_WEAVILE_UID, OBJ_WEAVILE, siege_scr, 46, 89, DIR_DOWN),
        (ILEX_SIEGE_N_UID, OBJ_N, siege_scr, 49, 91, DIR_UP),
        (ILEX_SIEGE_HILBERT_UID, OBJ_HILBERT, siege_scr, 47, 91, DIR_UP),
    ):
        vol2_entities[ILEX_FOREST_ENT] = append_npc_to_entity_table(
            vol2_entities[ILEX_FOREST_ENT],
            make_npc_record(
                uid=uid, obj_id=obj, scr_id=scr, x=x, z=z, flag=UNWRITTEN_FLAG_HIDE_ILEX_SIEGE, direction=direction
            ),
        )
    vol2_entities[ILEX_FOREST_ENT] = append_trigger_to_entity_table(
        vol2_entities[ILEX_FOREST_ENT],
        make_trigger_record(
            scr_id=siege_scr,
            expected_val=CHAPTER_SIEGE,
            work_id=UNWRITTEN_WORK_ACT3_CHAPTER,
            x=46,
            z=93,
            width=5,
            height=1,
            y_px=0,
        ),
    )

    # 6. Gate Route 34 South Gate (Ilex North Gate, z=1127) during the siege
    #    so flying to Goldenrod and walking south never enters behind the Shrine/Rocket blockade.
    north_gate_entry = None
    north_gate_off = None
    if (
        ILEX_GATE_N_SCR < len(vol2_scripts)
        and vol2_scripts[ILEX_GATE_N_SCR]
        and ILEX_GATE_N_TXT < len(vol2_texts)
        and vol2_texts[ILEX_GATE_N_TXT]
        and ILEX_GATE_N_ENT < len(vol2_entities)
        and vol2_entities[ILEX_GATE_N_ENT]
    ):
        gate_block_text = _SIEGE_STRINGS["GATE_ILEX_NORTH_SIEGE_BLOCK_TEXT"]
        vol2_texts[ILEX_GATE_N_TXT], (msg_north_block,) = _append_texts(
            vol2_texts[ILEX_GATE_N_TXT], (gate_block_text,)
        )

        def _north_gate_body(sb: SiegeScriptBuilder) -> None:
            sb.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SIEGE)
            sb.jump_if(CMP_NE, "allow_north")
            sb.actors_pause()
            sb.se_play()
            sb.actor_msg(msg_north_block, 0)
            sb.last_key_wait()
            sb.actor_msg_close()
            sb.actor_move(ACTOR_UID_PLAYER, (walk_cmd(DIR_UP, 1),))
            sb.actor_move_wait()
            sb.finish_all()
            sb.actors_unpause()
            sb.label("allow_north")
            sb.halt()

        vol2_scripts[ILEX_GATE_N_SCR], north_gate_entry, north_gate_off = append_script_entry(
            vol2_scripts[ILEX_GATE_N_SCR],
            _north_gate_body,
        )
        vol2_entities[ILEX_GATE_N_ENT] = append_trigger_to_entity_table(
            vol2_entities[ILEX_GATE_N_ENT],
            make_trigger_record(
                scr_id=north_gate_entry,
                expected_val=CHAPTER_SIEGE,
                work_id=UNWRITTEN_WORK_ACT3_CHAPTER,
                x=4,
                z=13,
                width=3,
                height=1,
                y_px=0,
            ),
        )

    return {
        "zone_id": ZONE_ILEX_FOREST,
        "script_id": ILEX_FOREST_SCR,
        "text_bank": ILEX_FOREST_TXT,
        "entity_id": ILEX_FOREST_ENT,
        "siege_script_entry": siege_scr,
        "sentry_script_entries": [sentry1_scr, sentry2_scr],
        "north_gate_entry": north_gate_entry,
        "siege_uids": [ILEX_SENTRY1_UID, ILEX_SENTRY2_UID, ILEX_SILVER_SIEGE_UID, ILEX_GIOVANNI_UID, ILEX_WEAVILE_UID],
        "trainers": {
            "sentry1": TRAINER_ILEX_SENTRY_1,
            "sentry2": TRAINER_ILEX_SENTRY_2,
            "silver_2": TRAINER_SILVER_2,
            "giovanni": TRAINER_GIOVANNI_ILEX,
        },
        "flags": {
            "hide_siege": f"0x{UNWRITTEN_FLAG_HIDE_ILEX_SIEGE:04X}",
            "sentry1_done": f"0x{UNWRITTEN_FLAG_ILEX_SENTRY1_DONE:04X}",
            "sentry2_done": f"0x{UNWRITTEN_FLAG_ILEX_SENTRY2_DONE:04X}",
            "siege_cleared": f"0x{UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED:04X}",
        },
        "offsets": {
            "init28": f"0x{init28_off:04X}",
            "shrine_guard": f"0x{shrine_guard_off:04X}",
            "sentry1": f"0x{sentry1_off:04X}",
            "sentry2": f"0x{sentry2_off:04X}",
            "siege": f"0x{siege_off:04X}",
            "north_gate": f"0x{north_gate_off:04X}" if north_gate_off is not None else None,
        },
        "appended_msgs": siege_msgs,
    }


# ---------------------------------------------------------------------------
# Feature 5: Retired True Ending Epilogue ("Rebuilding Unova")
# ---------------------------------------------------------------------------


def patch_retired_epilogue(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Retired epilogue shim: Accumula Return #2 (S3-11) is the true finale.

    Zero dead bytecode or unused text entries are injected into Ilex Forest; Stage 6
    shrine visits use `story_scripts.py`'s single calm reflection line directly.
    """
    return {
        "zone_id": ZONE_ILEX_FOREST,
        "script_id": ILEX_FOREST_SCR,
        "text_bank": ILEX_FOREST_TXT,
        "entity_id": ILEX_FOREST_ENT,
        "retired": True,
        "epilogue_script_entry": None,
        "flag_seen": f"0x{UNWRITTEN_FLAG_EPILOGUE_SEEN:04X}",
        "appended_msgs": [],
    }


# ---------------------------------------------------------------------------
# Unified Entry Point (composes cleanly AFTER `apply_unwritten_story_scripts()`)
# ---------------------------------------------------------------------------


def validate_all_siege_dialogue() -> None:
    """Fail closed if any dialogue constant exceeds the 34-char Gen 5 line budget."""
    for name, text in ALL_SIEGE_DIALOGUE_STRINGS:
        _validate_gen5_line_budget(text, name)


def apply_johto_siege_and_epilogue_patches(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
    *,
    catalog_db_path: Path | None = None,
) -> dict:
    """Apply all Act III Johto dock boat, S3-05D, S3-05F, S3-06A, S3-06D, S3-08A, and retired epilogue patches in place.

    Designed to run directly AFTER `tools/unwritten/story_scripts.py::apply_unwritten_story_scripts()`.
    Updates `vol2_scripts`, `vol2_texts`, and `vol2_entities` in place and returns a
    structured audit report.
    """
    validate_all_siege_dialogue()

    # Optional clean-room HGSS catalog reference verification (non-mutating fallback if DB absent)
    db_path = locate_johto_catalog_db(catalog_db_path)
    catalog_refs_verified: dict[str, bool] = {}
    if db_path is not None:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            for key, ref in JOHTO_SIEGE_CATALOG_REFS.items():
                _, ok = resolve_catalog_dialogue(ref, catalog_db_path=db_path, _conn=conn)
                catalog_refs_verified[key] = ok
        finally:
            conn.close()

    boat = patch_olivine_cianwood_boat(vol2_scripts, vol2_texts, vol2_entities)
    silver_and_celebi = patch_silver_and_celebi(vol2_scripts, vol2_texts, vol2_entities)
    occupied_cities = patch_occupied_cities(vol2_scripts, vol2_texts, vol2_entities)
    s3_08a = patch_s3_08a_ilex_siege_gate(vol2_scripts, vol2_texts, vol2_entities)
    retired_epilogue = patch_retired_epilogue(vol2_scripts, vol2_texts, vol2_entities)

    return {
        "olivine_cianwood_boat": boat,
        "silver_and_celebi": silver_and_celebi,
        "occupied_cities": occupied_cities,
        "s3_08a_ilex_siege_gate": s3_08a,
        "retired_epilogue": retired_epilogue,
        "flags": {k: f"0x{v:04X}" for k, v in ALL_SIEGE_FLAGS.items()},
        "catalog_refs_verified": catalog_refs_verified,
    }
