#!/usr/bin/env python3
"""Clean-room Act III Johto Siege, Boat & Epilogue script patcher for Boundless Vol. III.

Composes cleanly AFTER `tools/vol3/story_scripts.py::apply_vol3_story_scripts()` on the
Vol. II NARC file lists (`vol2_scripts`, `vol2_texts`, `vol2_entities`), implementing:
  1. Olivine <-> Cianwood Lv. 5 Dock Boat (`z=1025` Olivine Harbor, `z=1024` Olivine City,
     `z=1079` Cianwood City) so Act III Lv. 5 players can sail directly to Cianwood for
     Gym #1 (Chuck, Cap 15) without Surf and return anytime.
  2. `S3-05A` Mid-Act Escalation:
     - Violet / Sprout Tower 3F (`z=1109`): solo Silver Clash #1 (`tr=1083`, Cap 31) as
       Giovanni's groomed enforcer (N is NOT present here).
     - Azalea Town (`z=1038`) & Kurt's House (`z=1118`): injured/thankful Kurt sharing
       Ilex Forest's Voice of the Forest lore + Azalea patrol reaction.
     - Ilex Forest (`z=1120`): unavoidable path beat past Ilex Shrine where Hilbert's
       scratched Pokédex hums, startling Celebi out in a burst of green light; Silver
       witnesses it from the trees and bolts off to report to Giovanni (Phase 3 trigger).
  3. `S3-06A` Phase 3 Occupied Mahogany (`z=1051`) & Blackthorn (`z=1055`):
     - Marching mid-city Team Rocket Grunts challenging Rosa (`tr=1245`, `tr=1246`,
       `tr=1205`), adapted town NPCs reacting to occupation vs. liberation, and retreating
       Rocket Grunts + Executive Proton (`tr=1205`/`1206`/`1207`) near Blackthorn /
       Dragon's Den whispering that a red-capped Unova Champion just wiped out their squad.
  4. `S3-08A` Ilex Forest Siege Gate (`z=1120`, gating Celebi's Return #1 Shrine):
     - Active while `VOL3_WORK_CAMPAIGN_STAGE == STAGE_ACT3_HILBERT_FOUND (4)` and until
       `VOL3_FLAG_ILEX_SIEGE_CLEARED (0x3E3C)` is set.
     - Rocket sentries (`tr=1247`/`1248`) -> Groomed Silver Clash #2 (`tr=1244`, Cap 55) ->
       Giovanni boss fight (`TRAINER_GIOVANNI_ILEX = 1249`), with Present N calling out
       Giovanni's father-son leash face-to-face before Silver breaks free and Celebi opens
       `S3-08` Return #1.
  5. `S3-11` True Ending Epilogue ("Rebuilding Unova"):
     - Warm epilogue beat wired to Ilex Forest Shrine (`z=1120`) on `STAGE_TRUE_ENDING (6)`
       closing Champion Iris, Drayden, Rood, Hugh, and N's arcs cleanly once before postgame.
"""
from __future__ import annotations

from pathlib import Path
import sqlite3
import struct
import sys
from typing import Callable

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.story.cinematic_director import (  # noqa: E402
    BGM_BW1_EMOTION,
    BGM_BW2_GHETSIS,
    BGM_BW2_RIVAL_HUGH,
    SHOT_CLOSEUP,
    SHOT_STANDARD,
    SPECIES_CELEBI,
    CinematicScriptBuilder,
    face_cmd,
    hop_in_place_cmd,
    recoil_cmd,
    walk_cmd,
)
from tools.vol3.field_events import entry_offset, script_entries  # noqa: E402
from tools.vol3.story_dialogue import CatalogDialogueRef  # noqa: E402
from tools.vol3.story_scripts import (  # noqa: E402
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
    ILEX_HILBERT_UID,
    ILEX_N_UID,
    ILEX_CELEBI_UID,
    ILEX_COLRESS_UID,
    ILEX_ROSA_UID,
    OBJ_CELEBI,
    OBJ_COLRESS,
    OBJ_HILBERT,
    OBJ_N,
    OBJ_ROSA_COMPANION,
    OBJ_WEAVILE,
    VOL3_FLAG_HIDE_ILEX_COLRESS,
    VOL3_FLAG_HIDE_ILEX_HILBERT,
    VOL3_FLAG_HIDE_ILEX_N,
    VOL3_FLAG_HIDE_ILEX_ROSA,
    VOL3_WORK_PLAYING_HILBERT,
    MOV_ELLIPSIS,
    MOV_EXMARK,
    MOV_FACE_DOWN,
    MOV_FACE_LEFT,
    MOV_FACE_RIGHT,
    MOV_FACE_UP,
    MOV_STAY_WALK_DOWN_8F,
    MOV_STAY_WALK_LEFT_8F,
    MOV_STAY_WALK_RIGHT_8F,
    MOV_STAY_WALK_UP_8F,
    MOV_WAIT_8F,
    MOV_WAIT_16F,
    MOV_WALK_DOWN_8F,
    MOV_WALK_LEFT_8F,
    MOV_WALK_RIGHT_8F,
    MOV_WALK_UP_8F,
    OLIVINE_HARBOR_SCR,
    OLIVINE_HARBOR_TXT,
    OP_JUMP,
    STAGE_ACT3_HILBERT_FOUND,
    STAGE_ACT3_JOHTO,
    STAGE_TRUE_ENDING,
    TRIGGER_SIZE,
    VOL3_WORK_CAMPAIGN_STAGE,
    ScriptBuilder,
    _align4,
    _append_texts,
    _set_entry_offset,
    _validate_gen5_line_budget,
    append_npc_to_entity_table,
    build_entity_table,
    locate_johto_catalog_db,
    make_npc_record,
    parse_entity_table,
    resolve_catalog_dialogue,
)

# ---------------------------------------------------------------------------
# Verified Gen 5 VM Opcodes (pokebw2 `script_command_trainer.c` / `map_change.c`)
# ---------------------------------------------------------------------------

OP_TRAINER_BATTLE = 0x0085     # <HHHH: (op, trainer1, trainer2, flags)
OP_CALL_TRAINER_LOSE = 0x008C  # <H: (op) -> EventBattleLose + VM_Halt
OP_BATTLE_IS_VICTORY = 0x008D  # <HH: (op, dst_var) -> 1 win / 0 defeat
OP_TRAINER_BATTLE_END = 0x008E # <H: (op) -> fade back into field after win
OP_MAP_CHANGE_WARP = 0x00C2    # <5H: (op, zone_id, x, z, dir) (y=0)
OP_MAP_CHANGE_CORE = 0x00C4    # <6H: (op, zone_id, x, y, z, dir)

# ---------------------------------------------------------------------------
# Collision-Free Vol. III Johto Siege & Epilogue Flags (0x3E30..0x3E3D)
# Verified zero refs across entire BB2 ROM, C runtime, and story_scripts.py (0x3E20..0x3E2E).
# ---------------------------------------------------------------------------

VOL3_FLAG_SILVER_SPROUT_DONE = 0x3E30
VOL3_FLAG_KURT_LORE_HEARD = 0x3E31
VOL3_FLAG_ILEX_CELEBI_SEEN = 0x3E32
VOL3_FLAG_HIDE_MAHOGANY_ROCKETS = 0x3E34
VOL3_FLAG_MAHOGANY_GRUNT1_DONE = 0x3E35
VOL3_FLAG_MAHOGANY_GRUNT2_DONE = 0x3E36
VOL3_FLAG_HIDE_BLACKTHORN_ROCKETS = 0x3E37
VOL3_FLAG_BLACKTHORN_PATROL_DONE = 0x3E38
VOL3_FLAG_HIDE_ILEX_SIEGE = 0x3E39
VOL3_FLAG_ILEX_SENTRY1_DONE = 0x3E3A
VOL3_FLAG_ILEX_SENTRY2_DONE = 0x3E3B
VOL3_FLAG_ILEX_SIEGE_CLEARED = 0x3E3C
VOL3_FLAG_EPILOGUE_SEEN = 0x3E3D
VOL3_FLAG_HIDE_GOLDENROD_ROCKETS = 0x3E44
VOL3_FLAG_GOLDENROD_PATROL1_DONE = 0x3E45
VOL3_FLAG_GOLDENROD_PATROL2_DONE = 0x3E46

ALL_SIEGE_FLAGS: dict[str, int] = {
    "VOL3_FLAG_SILVER_SPROUT_DONE": VOL3_FLAG_SILVER_SPROUT_DONE,
    "VOL3_FLAG_KURT_LORE_HEARD": VOL3_FLAG_KURT_LORE_HEARD,
    "VOL3_FLAG_ILEX_CELEBI_SEEN": VOL3_FLAG_ILEX_CELEBI_SEEN,
    "VOL3_FLAG_HIDE_MAHOGANY_ROCKETS": VOL3_FLAG_HIDE_MAHOGANY_ROCKETS,
    "VOL3_FLAG_MAHOGANY_GRUNT1_DONE": VOL3_FLAG_MAHOGANY_GRUNT1_DONE,
    "VOL3_FLAG_MAHOGANY_GRUNT2_DONE": VOL3_FLAG_MAHOGANY_GRUNT2_DONE,
    "VOL3_FLAG_HIDE_BLACKTHORN_ROCKETS": VOL3_FLAG_HIDE_BLACKTHORN_ROCKETS,
    "VOL3_FLAG_BLACKTHORN_PATROL_DONE": VOL3_FLAG_BLACKTHORN_PATROL_DONE,
    "VOL3_FLAG_HIDE_ILEX_SIEGE": VOL3_FLAG_HIDE_ILEX_SIEGE,
    "VOL3_FLAG_ILEX_SENTRY1_DONE": VOL3_FLAG_ILEX_SENTRY1_DONE,
    "VOL3_FLAG_ILEX_SENTRY2_DONE": VOL3_FLAG_ILEX_SENTRY2_DONE,
    "VOL3_FLAG_ILEX_SIEGE_CLEARED": VOL3_FLAG_ILEX_SIEGE_CLEARED,
    "VOL3_FLAG_EPILOGUE_SEEN": VOL3_FLAG_EPILOGUE_SEEN,
    "VOL3_FLAG_HIDE_GOLDENROD_ROCKETS": VOL3_FLAG_HIDE_GOLDENROD_ROCKETS,
    "VOL3_FLAG_GOLDENROD_PATROL1_DONE": VOL3_FLAG_GOLDENROD_PATROL1_DONE,
    "VOL3_FLAG_GOLDENROD_PATROL2_DONE": VOL3_FLAG_GOLDENROD_PATROL2_DONE,
}

# Vanilla BB2 flags/works touched for clean Sprout Tower / Blackthorn handoff
FLAG_HIDE_SPROUT_SILVER = 0x35A3
WORK_SPROUT_SILVER_SCENE = 0x510B
FLAG_BLACKTHORN_DEN_GRUNT = 0x3FB6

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

# Verified Option A Johto Trainer IDs (`data/vol3/johto_option_a_trainers.json`)
TRAINER_SILVER_1 = 1083          # Sprout Tower 3F Clash #1 (Cap 31)
TRAINER_BLACKTHORN_GRUNT = 1205  # Blackthorn Street Rocket Grunt (Cap 55)
TRAINER_DRAGONSDEN_GRUNT = 1206  # Dragon's Den Rocket Grunt (Cap 55)
TRAINER_PROTON = 1207            # Executive Proton (Cap 55)
TRAINER_SILVER_2 = 1244          # Ilex Shrine Groomed Silver Clash #2 (Cap 55)
TRAINER_MAHOGANY_GRUNT_1 = 1245  # Mahogany Street Rocket Patrol #1 (Cap 55)
TRAINER_MAHOGANY_GRUNT_2 = 1246  # Mahogany Street Rocket Patrol #2 (Cap 55)
TRAINER_ILEX_SENTRY_1 = 1247     # Ilex Siege Rocket Sentry #1 (Cap 55)
TRAINER_ILEX_SENTRY_2 = 1248     # Ilex Siege Rocket Sentry #2 (Cap 55)
# Option A Cap-55 Rocket Boss slot (Banette/Electivire/Hydreigon); points at a single
# constant so a dedicated Giovanni `a/0/9/1` record can swap in with a 1-line edit.
TRAINER_GIOVANNI_ILEX = 1249

# New NPC UIDs (verified zero collisions with vanilla BB2 & `story_scripts.py`)
OLIVINE_HARBOR_BOAT_UID = 10
OLIVINE_CITY_BOAT_UID = 20
CIANWOOD_BOAT_UID = 20
MAHOGANY_GRUNT1_UID = 10
MAHOGANY_GRUNT2_UID = 11
BLACKTHORN_PATROL_UID = 20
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
GOLDENROD_PATROL1_UID = 30
GOLDENROD_PATROL2_UID = 31

# Verified walkable dock / beach landing coordinates
OLIVINE_HARBOR_BOAT_POS = (55, 54, 65536)       # y=1 pier deck, blocked=False
OLIVINE_CITY_BOAT_POS = (149, 147, 65536)       # y=1 harbor front, blocked=False
OLIVINE_CITY_LANDING = (150, 1, 147, DIR_UP)    # (x, y_grid, z, dir)
CIANWOOD_BOAT_POS = (62, 243, 0)                # y=0 east beach, blocked=False
CIANWOOD_LANDING = (61, 0, 243, DIR_LEFT)       # (x, y_grid, z, dir)

# ---------------------------------------------------------------------------
# Hand-Crafted Gen 5 Dialogue Copy (strictly <= 34 chars/line, voiceless-safe)
# ---------------------------------------------------------------------------

# 1. Olivine <-> Cianwood Dock Boat
BOAT_OLIVINE_PROMPT_TEXT = (
    "Sailor: Choppy water today, but my\n"
    "cutter still crosses to Cianwood.[SCROLL]"
    "Need to fetch Amphy's medicine[SCROLL]"
    "from the pharmacy across the bay?[PAGE]"
    "Hop aboard and I'll run you over\n"
    "to Cianwood City right now!"
)
BOAT_OLIVINE_DEPART_TEXT = (
    "Sailor: Cast off! Hang tight,\n"
    "Cianwood's shore is just ahead!"
)
BOAT_OLIVINE_STAY_TEXT = (
    "Sailor: My boat stays moored right\n"
    "here whenever you want to sail."
)
BOAT_CIANWOOD_PROMPT_TEXT = (
    "Sailor: Heading back across the\n"
    "strait to Olivine City?[PAGE]"
    "My cutter's fueled and ready to\n"
    "sail whenever you say the word!"
)
BOAT_CIANWOOD_DEPART_TEXT = (
    "Sailor: All aboard! Setting course\n"
    "straight back for Olivine's dock!"
)
BOAT_CIANWOOD_STAY_TEXT = (
    "Sailor: Take your time in town.\n"
    "I'll be waiting right on the sand."
)

# 2. S3-05A: Violet / Sprout Tower Silver Clash #1 (N is NOT present here)
SILVER_SPROUT_PRE_TEXT = (
    "Silver: So you're the Trainer\n"
    "from Unova who beat Falkner.[SCROLL]"
    "These sages waste their breath on[SCROLL]"
    "trust and gentleness. Weak.[PAGE]"
    "My father taught me one rule:\n"
    "only raw strength lasts.[SCROLL]"
    "Let's see how fast your soft[SCROLL]"
    "little team breaks."
)
SILVER_SPROUT_POST_TEXT = (
    "Silver: ...Tch. Lucky break.\n"
    "Don't let one win go to your head.[PAGE]"
    "Father has bigger plans for Johto\n"
    "than this wooden tower. Stay out[SCROLL]"
    "of my way next time."
)

# 2b. S3-05A: Azalea Town & Kurt's House — Injured/Thankful Kurt + Voice of the Forest Lore
KURT_ACT3_LORE_TEXT = (
    "Kurt: Oof... Easy on my back.\n"
    "Those black-suited Rockets came[SCROLL]"
    "prowling around Slowpoke Well.[PAGE]"
    "I tried chasing them off alone and\n"
    "took a spill. Thank you for[SCROLL]"
    "keeping the well safe for us![PAGE]"
    "Wait, you're heading west through\n"
    "Ilex Forest next, aren't you?[PAGE]"
    "Keep an eye on the old shrine\n"
    "along the main path. It honors the[SCROLL]"
    "Voice of the Forest.[PAGE]"
    "Old Azalea lore says it watches\n"
    "over the paths of time itself,[SCROLL]"
    "and lately it's been humming."
)
KURT_ACT3_REPEAT_TEXT = (
    "Kurt: My back's on the mend.\n"
    "Watch out for Rocket scouts west[SCROLL]"
    "of town, and check Ilex's shrine."
)
AZALEA_PATROL_NPC_TEXT = (
    "Team Rocket Grunts have been\n"
    "sniffing around Slowpoke Well and[SCROLL]"
    "the gate into Ilex Forest.[PAGE]"
    "Poor Kurt threw out his back\n"
    "trying to run them off alone.[SCROLL]"
    "Check on him at his house!"
)

# 2c. S3-05A: Ilex Forest Shrine Unavoidable Path Beat (Celebi startled, Silver reports to Giovanni)
ILEX_S305A_CELEBI_NARRATE_TEXT = (
    "The scratched Pokédex in your bag\n"
    "hums sharply by the timber shrine![PAGE]"
    "Green light bursts from the eaves\n"
    "as a tiny winged Pokémon darts[SCROLL]"
    "into the trees and vanishes!"
)
ILEX_S305A_SILVER_SPOT_TEXT = (
    "Silver: ...! That green light...\n"
    "It came straight out of the shrine[SCROLL]"
    "when your Dex hummed.[PAGE]"
    "So the old man in Azalea wasn't\n"
    "talking nonsense about the forest.[PAGE]"
    "Father needs to know about this\n"
    "now. Enjoy your head start while[SCROLL]"
    "you still have one."
)

# 3. S3-06A: Phase 3 Occupied Mahogany & Blackthorn
MAHOGANY_GRUNT1_PRE_TEXT = (
    "Grunt: Hold it right there, kid!\n"
    "Mahogany Town is under Team Rocket[SCROLL]"
    "lockdown on the Boss's orders![PAGE]"
    "No hotshot Trainers leave town\n"
    "while our crew moves on Ilex!"
)
MAHOGANY_GRUNT1_POST_TEXT = (
    "Grunt: Ugh... You're tougher than\n"
    "you look! Don't think Pryce's Gym[SCROLL]"
    "is gonna save this town!"
)
MAHOGANY_GRUNT1_DONE_TEXT = (
    "Grunt: Keep walking, kid. I'm not\n"
    "getting flattened a second time."
)

MAHOGANY_GRUNT2_PRE_TEXT = (
    "Grunt: Hey! Where do you think\n"
    "you're heading, east to Ice Path?[PAGE]"
    "Orders came right from Giovanni:\n"
    "pin down every Trainer in eastern[SCROLL]"
    "Johto! Battle me right now!"
)
MAHOGANY_GRUNT2_POST_TEXT = (
    "Grunt: Gah! Another Unova kid\n"
    "wrecking our perimeter... Proton's[SCROLL]"
    "gonna have a fit!"
)
MAHOGANY_GRUNT2_DONE_TEXT = (
    "Grunt: Go freeze in Ice Path for\n"
    "all I care. I'm staying put."
)

MAHOGANY_TOWN_OCCUPIED_TEXT = (
    "Black-suited Rockets rolled into\n"
    "town overnight and set up street[SCROLL]"
    "checkpoints everywhere.[PAGE]"
    "Pryce hasn't budged an inch inside\n"
    "his Gym, though. Winter elders[SCROLL]"
    "don't rattle easily."
)
MAHOGANY_TOWN_LIBERATED_TEXT = (
    "The Rocket checkpoints packed up\n"
    "and cleared out of Mahogany![PAGE]"
    "Just like Pryce said, every bitter\n"
    "storm passes eventually."
)

BLACKTHORN_PATROL_PRE_TEXT = (
    "Grunt: Stop! Team Rocket's got\n"
    "Blackthorn sealed tight![PAGE]"
    "Clair's busy guarding her Gym, and\n"
    "you aren't stepping one foot near[SCROLL]"
    "Dragon's Den!"
)
BLACKTHORN_PATROL_POST_TEXT = (
    "Grunt: No way! First that Unova\n"
    "Trainer up at the den, and now[SCROLL]"
    "you?!"
)
BLACKTHORN_PATROL_DONE_TEXT = (
    "Grunt: Forget this... I'm waiting\n"
    "for the pull-out signal."
)

BLACKTHORN_PROTON_PRE_TEXT = (
    "Proton: Tch... Don't stare at me!\n"
    "I'm Proton, cruelest Executive in[SCROLL]"
    "Team Rocket![PAGE]"
    "We had Dragon's Den locked down\n"
    "until some Unova kid tore right[SCROLL]"
    "through my whole squad inside the[SCROLL]"
    "cavern![PAGE]"
    "Now another Unova kid walks right\n"
    "onto our turf? You're paying for[SCROLL]"
    "my bad mood right here!"
)
BLACKTHORN_PROTON_POST_TEXT = (
    "Proton: Grr... Two Unova monsters\n"
    "in two days?! Unbelievable![PAGE]"
    "Laugh while you can! The Boss and\n"
    "his kid already sealed off Ilex[SCROLL]"
    "Forest's shrine. Pull back, men!"
)
BLACKTHORN_PROTON_DONE_TEXT = (
    "Proton: We're pulling out to Ilex.\n"
    "Let Giovanni deal with you kids."
)

BLACKTHORN_DEN_GRUNT1_TEXT = (
    "Grunt: Keep your voice down... Did\n"
    "you see that Trainer from Unova[SCROLL]"
    "head into Dragon's Den?[PAGE]"
    "He wiped out Proton's entire squad\n"
    "single-handed! If you're going in[SCROLL]"
    "after him, I'm not stopping you!"
)
BLACKTHORN_DEN_GRUNT2_TEXT = (
    "Grunt: Proton's furious, and half\n"
    "our crew is limping back down the[SCROLL]"
    "hill from Dragon's Den.[PAGE]"
    "They say that Trainer is still\n"
    "waiting down by the Dragon Shrine."
)

BLACKTHORN_TOWN_OCCUPIED_TEXT = (
    "Team Rocket marched right up our\n"
    "mountain roads! Clair locked her[SCROLL]"
    "jaw and held the Gym anyway.[PAGE]"
    "Earn her Rising Badge and push\n"
    "past them into Dragon's Den!"
)
BLACKTHORN_TOWN_LIBERATED_TEXT = (
    "Not a Rocket uniform left in\n"
    "Blackthorn! Even Clair cracked a[SCROLL]"
    "proud smile when they fled."
)

# 4. S3-08A: Ilex Forest Siege Gate (Sentries -> Groomed Silver Clash #2 -> Giovanni + Present N)
ILEX_SENTRY1_PRE_TEXT = (
    "Grunt: Halt! Nobody enters Ilex\n"
    "Shrine while Boss Giovanni is[SCROLL]"
    "calling out the forest guardian!"
)
ILEX_SENTRY1_POST_TEXT = (
    "Grunt: Argh! Boss! They broke\n"
    "straight through the west line!"
)
ILEX_SENTRY1_DONE_TEXT = (
    "Grunt: Step past if you dare...\n"
    "Silver and the Boss are waiting."
)

ILEX_SENTRY2_PRE_TEXT = (
    "Grunt: Not another step! This\n"
    "clearing belongs to Team Rocket[SCROLL]"
    "tonight!"
)
ILEX_SENTRY2_POST_TEXT = (
    "Grunt: Tough luck for me... Good\n"
    "luck getting past the Boss!"
)
ILEX_SENTRY2_DONE_TEXT = (
    "Grunt: I'm done. Take it up with\n"
    "Giovanni yourself."
)

ILEX_SIEGE_INTRO_GIOVANNI_TEXT = (
    "Giovanni: So you are the Trainer\n"
    "whose Pokédex woke this shrine.[PAGE]"
    "The inscription is plain enough:\n"
    "the forest guardian carries you[SCROLL]"
    "back to moments you lived.[PAGE]"
    "Three years ago in Kanto, a child\n"
    "cost me everything I built.[PAGE]"
    "Once that creature carries me\n"
    "back to Viridian, Team Rocket will[SCROLL]"
    "never fall at all."
)
ILEX_SIEGE_N_CALLOUT_TEXT = (
    "N: ...Stop. Look at the Weavile\n"
    "standing right beside him.[PAGE]"
    "You call him your son, and his own\n"
    "partner still flinches every time[SCROLL]"
    "you say his name.[PAGE]"
    "I know that leash, Giovanni. My\n"
    "foster father raised me on one[SCROLL]"
    "just like it, calling a son a tool[SCROLL]"
    "until the moment he broke.[PAGE]"
    "Forcing Celebi won't rewrite who\n"
    "you are. It only drags everyone[SCROLL]"
    "under your shadow!"
)
ILEX_SIEGE_N_HOLD_LINE_TEXT = (
    "N: [HILBERT] and I will hold off\n"
    "the Grunts along the treeline![SCROLL]"
    "Take Silver on, head to head!"
)
ILEX_SIEGE_N_HOLD_LINE_HILBERT_TEXT = (
    "N: [ROSA] and I will hold off the\n"
    "Grunts along the treeline![SCROLL]"
    "Take Silver on, head to head!"
)
ILEX_SIEGE_GIOVANNI_ORDER_TEXT = (
    "Giovanni: Spare me the sermon.\n"
    "Silver, clear these children away[SCROLL]"
    "from the shrine. Now."
)
ILEX_SIEGE_SILVER_PRE_TEXT = (
    "Silver: Stay out of this! Father\n"
    "made me stronger than anyone in[SCROLL]"
    "Johto![PAGE]"
    "I'll crush your team right here\n"
    "and prove strength is all that[SCROLL]"
    "counts!"
)
ILEX_SIEGE_SILVER_BREAK_TEXT = (
    "Silver: ...No. How did I lose\n"
    "again?! Look at your Pokémon...[SCROLL]"
    "...Mine obey me. Yours want to."
)
ILEX_SIEGE_SILVER_BREAK_HILBERT_TEXT = (
    "Silver: ...No. Even at full power,\n"
    "I still fell short?[PAGE]"
    "Look at your Pokémon... Mine obey\n"
    "me. Yours fight by choice."
)
ILEX_SIEGE_GIOVANNI_DISCARD_TEXT = (
    "Giovanni: Useless. Just like three\n"
    "years ago.[PAGE]"
    "Step aside, boy. If I want this\n"
    "shrine opened, I will take it[SCROLL]"
    "myself!"
)
ILEX_SIEGE_GIOVANNI_DEFEAT_TEXT = (
    "Giovanni: ...Hmph. Bested by a\n"
    "child's stubborn trust yet again.[SCROLL]"
    "Very well. There is no profit in[SCROLL]"
    "wasting resources on a lost field.[PAGE]"
    "All units, fall back from Johto.\n"
    "We are finished here."
)
ILEX_SIEGE_SILVER_FREE_TEXT = (
    "Silver: ...He really didn't even\n"
    "look back.[PAGE]"
    "Fine. I'm done chasing his shadow.\n"
    "I'm starting over with my Pokémon,[SCROLL]"
    "for real this time.[PAGE]"
    "Take care of whatever you came to\n"
    "this shrine for. Next time we[SCROLL]"
    "battle, it'll be on my own terms."
)
ILEX_SIEGE_CELEBI_CLEAR_TEXT = (
    "Team Rocket's grip lifts across\n"
    "Johto as Giovanni's crew flees.[PAGE]"
    "Celebi chimes once before the\n"
    "shrine, washing the air in light."
)
ILEX_SIEGE_COLRESS_READING_TEXT = (
    "Colress: Fascinating! My sensors\n"
    "tracked that burst straight here![PAGE]"
    "The shrine's resonance matches the\n"
    "exact harmonic from Giant Chasm.[PAGE]"
    "If [ROSA] steps back and breaks\n"
    "Ghetsis's overload before Kyurem[SCROLL]"
    "fires, her team will be freed.[PAGE]"
    "Touch the shrine whenever you are\n"
    "ready to make the jump."
)
ILEX_SIEGE_COLRESS_READING_HILBERT_TEXT = (
    "Colress: Fascinating! My sensors\n"
    "tracked that burst straight here![PAGE]"
    "The shrine's resonance matches the\n"
    "exact harmonic from Giant Chasm.[PAGE]"
    "If [ROSA] steps back and breaks\n"
    "Ghetsis's overload before Kyurem[SCROLL]"
    "fires, her team will be freed.[PAGE]"
    "Touch the shrine whenever you and\n"
    "[ROSA] are ready for the jump."
)
GOLDENROD_PATROL1_PRE_TEXT = (
    "Grunt: Hey! Radio Tower's under\n"
    "Rocket watch on Boss's orders![PAGE]"
    "Think you can waltz down Goldenrod\n"
    "Avenue? Battle me first!"
)
GOLDENROD_PATROL1_POST_TEXT = (
    "Grunt: Ugh, Whitney's bad enough,\n"
    "now Unova Trainers too?!"
)
GOLDENROD_PATROL1_DONE_TEXT = (
    "Grunt: Move along, kid. I'm just\n"
    "holding this corner till sunset."
)
GOLDENROD_PATROL2_PRE_TEXT = (
    "Grunt: Hold it! Nobody crosses\n"
    "past Radio Tower without a check![PAGE]"
    "The Boss wants this whole strip\n"
    "clear. Show me what you've got!"
)
GOLDENROD_PATROL2_POST_TEXT = (
    "Grunt: Tsk... Strong team. Fine,\n"
    "take the street! I'm done!"
)
GOLDENROD_PATROL2_DONE_TEXT = (
    "Grunt: Go bother Proton up east\n"
    "if you want another fight."
)

# 5. S3-11: Post-Finale Calm Ilex Shrine Reflection (Accumula Return #2 is the true finale)
EPILOGUE_NARRATION_OPEN_TEXT = (
    "A cool breeze stirs the tall\n"
    "cedars above Ilex Forest."
)
EPILOGUE_IRIS_DRAYDEN_TEXT = (
    "The mossy shrine stands calm and\n"
    "unbroken beneath the green canopy."
)
EPILOGUE_HUGH_N_TEXT = (
    "Somewhere high in the branches,\n"
    "Celebi chimes once, soft and free."
)
EPILOGUE_CLOSING_NARRATE_TEXT = (
    "Truth and ideals stand side by\n"
    "side, neither erased, both earned[SCROLL]"
    "by the bonds that carried you on.[PAGE]"
    "Unova and Johto lie open before\n"
    "you under one clear sky."
)

# Clean-room HGSS catalog reference pointers (optional enrichment when SQLite exists)
JOHTO_SIEGE_CATALOG_REFS: dict[str, CatalogDialogueRef] = {
    "proton_hgss_boast": CatalogDialogueRef(
        key="proton_hgss_boast",
        source_slug="base_heartgold",
        bank_id=91,
        entry_id=1,
        fallback_text=BLACKTHORN_PROTON_PRE_TEXT,
    ),
    "ilex_hgss_shrine": CatalogDialogueRef(
        key="ilex_hgss_shrine",
        source_slug="base_heartgold",
        bank_id=115,
        entry_id=28,
        fallback_text=ILEX_S305A_CELEBI_NARRATE_TEXT,
    ),
    "azalea_hgss_kurt": CatalogDialogueRef(
        key="azalea_hgss_kurt",
        source_slug="base_heartgold",
        bank_id=564,
        entry_id=7,
        fallback_text=KURT_ACT3_LORE_TEXT,
    ),
}

ALL_SIEGE_DIALOGUE_STRINGS: tuple[tuple[str, str], ...] = (
    ("BOAT_OLIVINE_PROMPT_TEXT", BOAT_OLIVINE_PROMPT_TEXT),
    ("BOAT_OLIVINE_DEPART_TEXT", BOAT_OLIVINE_DEPART_TEXT),
    ("BOAT_OLIVINE_STAY_TEXT", BOAT_OLIVINE_STAY_TEXT),
    ("BOAT_CIANWOOD_PROMPT_TEXT", BOAT_CIANWOOD_PROMPT_TEXT),
    ("BOAT_CIANWOOD_DEPART_TEXT", BOAT_CIANWOOD_DEPART_TEXT),
    ("BOAT_CIANWOOD_STAY_TEXT", BOAT_CIANWOOD_STAY_TEXT),
    ("SILVER_SPROUT_PRE_TEXT", SILVER_SPROUT_PRE_TEXT),
    ("SILVER_SPROUT_POST_TEXT", SILVER_SPROUT_POST_TEXT),
    ("KURT_ACT3_LORE_TEXT", KURT_ACT3_LORE_TEXT),
    ("KURT_ACT3_REPEAT_TEXT", KURT_ACT3_REPEAT_TEXT),
    ("AZALEA_PATROL_NPC_TEXT", AZALEA_PATROL_NPC_TEXT),
    ("ILEX_S305A_CELEBI_NARRATE_TEXT", ILEX_S305A_CELEBI_NARRATE_TEXT),
    ("ILEX_S305A_SILVER_SPOT_TEXT", ILEX_S305A_SILVER_SPOT_TEXT),
    ("MAHOGANY_GRUNT1_PRE_TEXT", MAHOGANY_GRUNT1_PRE_TEXT),
    ("MAHOGANY_GRUNT1_POST_TEXT", MAHOGANY_GRUNT1_POST_TEXT),
    ("MAHOGANY_GRUNT1_DONE_TEXT", MAHOGANY_GRUNT1_DONE_TEXT),
    ("MAHOGANY_GRUNT2_PRE_TEXT", MAHOGANY_GRUNT2_PRE_TEXT),
    ("MAHOGANY_GRUNT2_POST_TEXT", MAHOGANY_GRUNT2_POST_TEXT),
    ("MAHOGANY_GRUNT2_DONE_TEXT", MAHOGANY_GRUNT2_DONE_TEXT),
    ("MAHOGANY_TOWN_OCCUPIED_TEXT", MAHOGANY_TOWN_OCCUPIED_TEXT),
    ("MAHOGANY_TOWN_LIBERATED_TEXT", MAHOGANY_TOWN_LIBERATED_TEXT),
    ("BLACKTHORN_PATROL_PRE_TEXT", BLACKTHORN_PATROL_PRE_TEXT),
    ("BLACKTHORN_PATROL_POST_TEXT", BLACKTHORN_PATROL_POST_TEXT),
    ("BLACKTHORN_PATROL_DONE_TEXT", BLACKTHORN_PATROL_DONE_TEXT),
    ("BLACKTHORN_PROTON_PRE_TEXT", BLACKTHORN_PROTON_PRE_TEXT),
    ("BLACKTHORN_PROTON_POST_TEXT", BLACKTHORN_PROTON_POST_TEXT),
    ("BLACKTHORN_PROTON_DONE_TEXT", BLACKTHORN_PROTON_DONE_TEXT),
    ("BLACKTHORN_DEN_GRUNT1_TEXT", BLACKTHORN_DEN_GRUNT1_TEXT),
    ("BLACKTHORN_DEN_GRUNT2_TEXT", BLACKTHORN_DEN_GRUNT2_TEXT),
    ("BLACKTHORN_TOWN_OCCUPIED_TEXT", BLACKTHORN_TOWN_OCCUPIED_TEXT),
    ("BLACKTHORN_TOWN_LIBERATED_TEXT", BLACKTHORN_TOWN_LIBERATED_TEXT),
    ("ILEX_SENTRY1_PRE_TEXT", ILEX_SENTRY1_PRE_TEXT),
    ("ILEX_SENTRY1_POST_TEXT", ILEX_SENTRY1_POST_TEXT),
    ("ILEX_SENTRY1_DONE_TEXT", ILEX_SENTRY1_DONE_TEXT),
    ("ILEX_SENTRY2_PRE_TEXT", ILEX_SENTRY2_PRE_TEXT),
    ("ILEX_SENTRY2_POST_TEXT", ILEX_SENTRY2_POST_TEXT),
    ("ILEX_SENTRY2_DONE_TEXT", ILEX_SENTRY2_DONE_TEXT),
    ("ILEX_SIEGE_INTRO_GIOVANNI_TEXT", ILEX_SIEGE_INTRO_GIOVANNI_TEXT),
    ("ILEX_SIEGE_N_CALLOUT_TEXT", ILEX_SIEGE_N_CALLOUT_TEXT),
    ("ILEX_SIEGE_N_HOLD_LINE_TEXT", ILEX_SIEGE_N_HOLD_LINE_TEXT),
    ("ILEX_SIEGE_N_HOLD_LINE_HILBERT_TEXT", ILEX_SIEGE_N_HOLD_LINE_HILBERT_TEXT),
    ("ILEX_SIEGE_GIOVANNI_ORDER_TEXT", ILEX_SIEGE_GIOVANNI_ORDER_TEXT),
    ("ILEX_SIEGE_SILVER_PRE_TEXT", ILEX_SIEGE_SILVER_PRE_TEXT),
    ("ILEX_SIEGE_SILVER_BREAK_TEXT", ILEX_SIEGE_SILVER_BREAK_TEXT),
    ("ILEX_SIEGE_SILVER_BREAK_HILBERT_TEXT", ILEX_SIEGE_SILVER_BREAK_HILBERT_TEXT),
    ("ILEX_SIEGE_GIOVANNI_DISCARD_TEXT", ILEX_SIEGE_GIOVANNI_DISCARD_TEXT),
    ("ILEX_SIEGE_GIOVANNI_DEFEAT_TEXT", ILEX_SIEGE_GIOVANNI_DEFEAT_TEXT),
    ("ILEX_SIEGE_SILVER_FREE_TEXT", ILEX_SIEGE_SILVER_FREE_TEXT),
    ("ILEX_SIEGE_CELEBI_CLEAR_TEXT", ILEX_SIEGE_CELEBI_CLEAR_TEXT),
    ("ILEX_SIEGE_COLRESS_READING_TEXT", ILEX_SIEGE_COLRESS_READING_TEXT),
    ("ILEX_SIEGE_COLRESS_READING_HILBERT_TEXT", ILEX_SIEGE_COLRESS_READING_HILBERT_TEXT),
    ("GOLDENROD_PATROL1_PRE_TEXT", GOLDENROD_PATROL1_PRE_TEXT),
    ("GOLDENROD_PATROL1_POST_TEXT", GOLDENROD_PATROL1_POST_TEXT),
    ("GOLDENROD_PATROL1_DONE_TEXT", GOLDENROD_PATROL1_DONE_TEXT),
    ("GOLDENROD_PATROL2_PRE_TEXT", GOLDENROD_PATROL2_PRE_TEXT),
    ("GOLDENROD_PATROL2_POST_TEXT", GOLDENROD_PATROL2_POST_TEXT),
    ("GOLDENROD_PATROL2_DONE_TEXT", GOLDENROD_PATROL2_DONE_TEXT),
)

# ---------------------------------------------------------------------------
# Extended Gen 5 Script Builder & Translation-Invariant Patch Helpers
# ---------------------------------------------------------------------------


class SiegeScriptBuilder(CinematicScriptBuilder):
    """`CinematicScriptBuilder` extended with verified Gen 5 trainer-battle & map-change opcodes."""

    def trainer_battle(self, trainer_id: int, trainer2: int = 0, flags: int = 0) -> None:
        self.emit(struct.pack("<HHHH", OP_TRAINER_BATTLE, trainer_id, trainer2, flags))

    def call_trainer_lose(self) -> None:
        self.emit(struct.pack("<H", OP_CALL_TRAINER_LOSE))

    def battle_is_victory(self, dst_var: int = 0x8010) -> None:
        self.emit(struct.pack("<HH", OP_BATTLE_IS_VICTORY, dst_var))

    def trainer_battle_end(self) -> None:
        self.emit(struct.pack("<H", OP_TRAINER_BATTLE_END))

    def map_change_warp(self, zone_id: int, x: int, z: int, direction: int) -> None:
        self.emit(struct.pack("<5H", OP_MAP_CHANGE_WARP, zone_id, x, z, direction))

    def map_change_core(self, zone_id: int, x: int, y: int, z: int, direction: int) -> None:
        self.emit(struct.pack("<6H", OP_MAP_CHANGE_CORE, zone_id, x, y, z, direction))

    def run_trainer_battle(self, trainer_id: int, lose_label: str) -> None:
        self.trainer_battle(trainer_id)
        self.battle_is_victory(0x8010)
        self.work_cmp_const(0x8010, 1)
        self.jump_if(CMP_NE, lose_label)
        self.trainer_battle_end()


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
        0,       # type = normal
        0,       # is_rail = FALSE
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


def append_script_entry(
    script_blob: bytes,
    build_body: Callable[[SiegeScriptBuilder], None],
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
    sb = SiegeScriptBuilder()
    build_body(sb)
    buf.extend(sb.finalize(routine_off))

    struct.pack_into("<I", buf, new_slot_pos, routine_off - (new_slot_pos + 4))
    return bytes(buf), n + 1, routine_off


def wrap_script_entry(
    script_blob: bytes,
    entry_num_1based: int,
    build_wrapper: Callable[[SiegeScriptBuilder, int], None],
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
    sb = SiegeScriptBuilder()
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
# Feature 2: S3-05A — Violet / Azalea / Ilex Forest Mid-Act Escalation
# ---------------------------------------------------------------------------


def patch_s3_05a_mid_act_escalation(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Wire S3-05A: Sprout Tower Silver Clash #1, Azalea/Kurt lore, and Ilex Celebi path beat."""
    # 1. Sprout Tower 3F (`z=1109`, `scr=1501` entry 4): Solo Groomed Silver Clash #1 (NO N!)
    vol2_texts[SPROUT_TOWER_3F_TXT], (msg_silver_pre, msg_silver_post) = _append_texts(
        vol2_texts[SPROUT_TOWER_3F_TXT],
        (SILVER_SPROUT_PRE_TEXT, SILVER_SPROUT_POST_TEXT),
    )

    def _sprout_silver_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "vanilla")
        sb.flag_get(VOL3_FLAG_SILVER_SPROUT_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "already_done")

        sb.actors_pause()
        # Normalize Rosa from any tile on the 9-tile trigger (x=19..27, z=23) straight to
        # (20, 23) [^] directly aligned with Silver at (20, 20), then recall follower cleanly.
        sb.stage_player(20, 23, DIR_UP, speed=8, axis=0)
        sb.follower_recall()
        sb.camera_take_control()
        sb.camera_pan(20, 21.5, frames=20, distance=SHOT_CLOSEUP)
        sb.bgm_push(BGM_BW2_RIVAL_HUGH)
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
        sb.flag_set(VOL3_FLAG_SILVER_SPROUT_DONE)
        sb.work_set_const(WORK_SPROUT_SILVER_SCENE, 1)
        sb.bgm_pop(20, 20)
        sb.camera_release(20)
        sb.follower_release()
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

        sb.label("silver_lost")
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
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "vanilla")
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_TRUE_ENDING)
        sb.jump_if(CMP_GE, "vanilla")
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.flag_get(VOL3_FLAG_KURT_LORE_HEARD, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "kurt_repeat")
        sb.parent_actor_msg(msg_kurt_lore)
        sb.flag_set(VOL3_FLAG_KURT_LORE_HEARD)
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
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "vanilla")
        sb.flag_get(VOL3_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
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

    # 3. Ilex Forest (`z=1120`): Unavoidable Shrine Path Beat (Celebi startled, Silver bolts to Giovanni)
    vol2_texts[ILEX_FOREST_TXT], (msg_celebi_flash, msg_silver_spot) = _append_texts(
        vol2_texts[ILEX_FOREST_TXT],
        (ILEX_S305A_CELEBI_NARRATE_TEXT, ILEX_S305A_SILVER_SPOT_TEXT),
    )

    def _ilex_s305a_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "s305a_exit")
        sb.flag_get(VOL3_FLAG_ILEX_CELEBI_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "s305a_exit")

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
        #    pine-canopy occlusion, confronts the player eye-to-eye, then dashes south to report.
        sb.camera_pan(48, 92.5, frames=18, distance=SHOT_STANDARD)
        sb.bgm_push(BGM_BW2_RIVAL_HUGH)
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
        sb.actor_msg(msg_silver_spot, ILEX_SILVER_SCOUT_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(
            ILEX_SILVER_SCOUT_UID,
            (walk_cmd(DIR_DOWN, 5, speed="dash"),),
        )
        sb.actor_move_wait()
        sb.actor_delete(ILEX_SILVER_SCOUT_UID)
        sb.bgm_pop(20, 20)
        sb.camera_release(22)
        sb.follower_release()
        sb.flag_set(VOL3_FLAG_ILEX_CELEBI_SEEN)
        sb.finish_all()
        sb.actors_unpause()
        sb.label("s305a_exit")
        sb.halt()

    vol2_scripts[ILEX_FOREST_SCR], ilex_s305a_scr, ilex_s305a_off = append_script_entry(
        vol2_scripts[ILEX_FOREST_SCR],
        _ilex_s305a_body,
    )
    # 9-tile-wide unavoidable horizontal trigger at z=92 (x=42..50) right south of the shrine
    vol2_entities[ILEX_FOREST_ENT] = append_trigger_to_entity_table(
        vol2_entities[ILEX_FOREST_ENT],
        make_trigger_record(
            scr_id=ilex_s305a_scr,
            expected_val=STAGE_ACT3_JOHTO,
            work_id=VOL3_WORK_CAMPAIGN_STAGE,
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
            "flag_done": f"0x{VOL3_FLAG_SILVER_SPROUT_DONE:04X}",
            "routine_offset": f"0x{sprout_off:04X}",
            "appended_msgs": [msg_silver_pre, msg_silver_post],
        },
        "kurt_house": {
            "zone_id": ZONE_KURT_HOUSE,
            "script_id": KURT_HOUSE_SCR,
            "text_bank": KURT_HOUSE_TXT,
            "flag_lore": f"0x{VOL3_FLAG_KURT_LORE_HEARD:04X}",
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
            "entry_num": ilex_s305a_scr,
            "text_bank": ILEX_FOREST_TXT,
            "flag_seen": f"0x{VOL3_FLAG_ILEX_CELEBI_SEEN:04X}",
            "routine_offset": f"0x{ilex_s305a_off:04X}",
            "trigger_rect": [42, 92, 9, 1],
            "appended_msgs": [msg_celebi_flash, msg_silver_spot],
        },
    }


# ---------------------------------------------------------------------------
# Feature 3: S3-06A — Phase 3 Occupied Mahogany (`z=1051`) & Blackthorn (`z=1055`)
# ---------------------------------------------------------------------------


def _build_street_rocket_battle(
    sb: SiegeScriptBuilder,
    *,
    flag_done: int,
    trainer_id: int,
    msg_pre: int,
    msg_post: int,
    msg_done: int,
    actor_uid: int | None = None,
) -> None:
    sb.actors_pause()
    sb.se_play()
    sb.face_player()
    sb.flag_get(flag_done, 0x8010)
    sb.work_cmp_const(0x8010, 1)
    sb.jump_if(CMP_EQ, "already_beaten")
    if actor_uid is not None:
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


def patch_s3_06a_occupied_cities(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Wire S3-06A: Phase 3 occupied Mahogany (`z=1051`) & Blackthorn (`z=1055`)."""
    # --- 1. Mahogany Town (`z=1051`, `scr=1385`, `txt=724`, `ent=664`) ---
    vol2_texts[MAHOGANY_TOWN_TXT], mah_msgs = _append_texts(
        vol2_texts[MAHOGANY_TOWN_TXT],
        (
            MAHOGANY_GRUNT1_PRE_TEXT,
            MAHOGANY_GRUNT1_POST_TEXT,
            MAHOGANY_GRUNT1_DONE_TEXT,
            MAHOGANY_GRUNT2_PRE_TEXT,
            MAHOGANY_GRUNT2_POST_TEXT,
            MAHOGANY_GRUNT2_DONE_TEXT,
            MAHOGANY_TOWN_OCCUPIED_TEXT,
            MAHOGANY_TOWN_LIBERATED_TEXT,
        ),
    )
    (
        m_g1_pre,
        m_g1_post,
        m_g1_done,
        m_g2_pre,
        m_g2_post,
        m_g2_done,
        m_occ,
        m_lib,
    ) = mah_msgs

    vol2_scripts[MAHOGANY_TOWN_SCR], mah_g1_scr, mah_g1_off = append_script_entry(
        vol2_scripts[MAHOGANY_TOWN_SCR],
        lambda sb: _build_street_rocket_battle(
            sb,
            flag_done=VOL3_FLAG_MAHOGANY_GRUNT1_DONE,
            trainer_id=TRAINER_MAHOGANY_GRUNT_1,
            msg_pre=m_g1_pre,
            msg_post=m_g1_post,
            msg_done=m_g1_done,
            actor_uid=MAHOGANY_GRUNT1_UID,
        ),
    )
    vol2_scripts[MAHOGANY_TOWN_SCR], mah_g2_scr, mah_g2_off = append_script_entry(
        vol2_scripts[MAHOGANY_TOWN_SCR],
        lambda sb: _build_street_rocket_battle(
            sb,
            flag_done=VOL3_FLAG_MAHOGANY_GRUNT2_DONE,
            trainer_id=TRAINER_MAHOGANY_GRUNT_2,
            msg_pre=m_g2_pre,
            msg_post=m_g2_post,
            msg_done=m_g2_done,
            actor_uid=MAHOGANY_GRUNT2_UID,
        ),
    )

    def _mahogany_init_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(VOL3_FLAG_HIDE_MAHOGANY_ROCKETS)
        sb.flag_reset(0x35E7)  # Restore RageCandyBar salesman when street is clear
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "go_old")
        sb.flag_get(VOL3_FLAG_ILEX_CELEBI_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "go_old")
        sb.flag_get(VOL3_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "go_old")
        sb.flag_reset(VOL3_FLAG_HIDE_MAHOGANY_ROCKETS)
        sb.flag_set(0x35E7)  # Keep casual salesman off Main Street while Rockets occupy it
        sb.label("go_old")
        sb.jump_abs(old_off)

    vol2_scripts[MAHOGANY_TOWN_SCR], mah_init_off = wrap_script_entry(
        vol2_scripts[MAHOGANY_TOWN_SCR],
        9,
        _mahogany_init_wrapper,
    )

    def _mahogany_town_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "vanilla")
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.flag_get(VOL3_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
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
            flag=VOL3_FLAG_HIDE_MAHOGANY_ROCKETS,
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
            flag=VOL3_FLAG_HIDE_MAHOGANY_ROCKETS,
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
            BLACKTHORN_PATROL_DONE_TEXT,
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
        bt_pat_done,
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
            flag_done=VOL3_FLAG_BLACKTHORN_PATROL_DONE,
            trainer_id=TRAINER_BLACKTHORN_GRUNT,
            msg_pre=bt_pat_pre,
            msg_post=bt_pat_post,
            msg_done=bt_pat_done,
            actor_uid=BLACKTHORN_PATROL_UID,
        ),
    )

    def _proton_body(sb: SiegeScriptBuilder) -> None:
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.flag_get(FLAG_BLACKTHORN_DEN_GRUNT, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "proton_done")
        sb.camera_take_control()
        sb.camera_pan(96, 58.5, y_fx=393216, frames=16, distance=SHOT_CLOSEUP)
        sb.bgm_push(BGM_BW2_GHETSIS)
        sb.actor_move(BLACKTHORN_PROTON_UID, ((MOV_EXMARK, 1),))
        sb.actor_move_wait()
        sb.parent_actor_msg(bt_pro_pre)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.run_trainer_battle(TRAINER_PROTON, "proton_lost")
        sb.parent_actor_msg(bt_pro_post)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.flag_set(FLAG_BLACKTHORN_DEN_GRUNT)
        sb.bgm_pop(20, 20)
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
        sb.bgm_pop(16, 16)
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
        sb.flag_set(VOL3_FLAG_HIDE_BLACKTHORN_ROCKETS)
        sb.flag_reset(0x3600)  # Restore Blackthorn townspeople once Proton is gone
        sb.flag_reset(0x3601)
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "go_old")
        sb.flag_get(VOL3_FLAG_ILEX_CELEBI_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "go_old")
        sb.flag_get(VOL3_FLAG_BLACKTHORN_PATROL_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "go_old")
        sb.flag_get(VOL3_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "go_old")
        sb.flag_reset(VOL3_FLAG_HIDE_BLACKTHORN_ROCKETS)
        sb.flag_set(0x3600)  # Keep casual bystanders clear of Executive Proton's occupation
        sb.flag_set(0x3601)
        sb.label("go_old")
        sb.jump_abs(old_off)

    vol2_scripts[BLACKTHORN_CITY_SCR], bt_init_off = wrap_script_entry(
        vol2_scripts[BLACKTHORN_CITY_SCR],
        9,
        _blackthorn_init_wrapper,
    )

    # Retreating Dragon's Den gate Rocket Grunts (`scr=14`, `scr=15`) whispering about Hilbert!
    def _make_den_grunt_wrapper(msg_id: int) -> Callable[[SiegeScriptBuilder, int], None]:
        def _wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
            sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
            sb.jump_if(CMP_LT, "vanilla")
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
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "vanilla")
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.flag_get(VOL3_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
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
            flag=VOL3_FLAG_HIDE_BLACKTHORN_ROCKETS,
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
            flag=VOL3_FLAG_HIDE_BLACKTHORN_ROCKETS,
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
                GOLDENROD_PATROL1_DONE_TEXT,
                GOLDENROD_PATROL2_PRE_TEXT,
                GOLDENROD_PATROL2_POST_TEXT,
                GOLDENROD_PATROL2_DONE_TEXT,
            ),
        )
        g1_pre, g1_post, g1_done, g2_pre, g2_post, g2_done = gr_msgs
        vol2_scripts[GOLDENROD_CITY_SCR], gr_p1_scr, gr_p1_off = append_script_entry(
            vol2_scripts[GOLDENROD_CITY_SCR],
            lambda sb: _build_street_rocket_battle(
                sb,
                flag_done=VOL3_FLAG_GOLDENROD_PATROL1_DONE,
                trainer_id=TRAINER_MAHOGANY_GRUNT_1,
                msg_pre=g1_pre,
                msg_post=g1_post,
                msg_done=g1_done,
                actor_uid=GOLDENROD_PATROL1_UID,
            ),
        )
        vol2_scripts[GOLDENROD_CITY_SCR], gr_p2_scr, gr_p2_off = append_script_entry(
            vol2_scripts[GOLDENROD_CITY_SCR],
            lambda sb: _build_street_rocket_battle(
                sb,
                flag_done=VOL3_FLAG_GOLDENROD_PATROL2_DONE,
                trainer_id=TRAINER_MAHOGANY_GRUNT_2,
                msg_pre=g2_pre,
                msg_post=g2_post,
                msg_done=g2_done,
                actor_uid=GOLDENROD_PATROL2_UID,
            ),
        )

        def _goldenrod_init_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
            sb.flag_set(VOL3_FLAG_HIDE_GOLDENROD_ROCKETS)
            sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
            sb.jump_if(CMP_NE, "go_old")
            sb.flag_get(VOL3_FLAG_ILEX_CELEBI_SEEN, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "go_old")
            sb.flag_get(VOL3_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_EQ, "go_old")
            sb.flag_reset(VOL3_FLAG_HIDE_GOLDENROD_ROCKETS)
            sb.label("go_old")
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
                flag=VOL3_FLAG_HIDE_GOLDENROD_ROCKETS,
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
                flag=VOL3_FLAG_HIDE_GOLDENROD_ROCKETS,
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
            "hide_flag": f"0x{VOL3_FLAG_HIDE_GOLDENROD_ROCKETS:04X}",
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
            "hide_flag": f"0x{VOL3_FLAG_HIDE_MAHOGANY_ROCKETS:04X}",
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
            "hide_flag": f"0x{VOL3_FLAG_HIDE_BLACKTHORN_ROCKETS:04X}",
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
    """Gate Celebi's Return #1 Shrine behind Rocket Sentries -> Silver #2 -> Giovanni + N."""
    vol2_texts[ILEX_FOREST_TXT], siege_msgs = _append_texts(
        vol2_texts[ILEX_FOREST_TXT],
        (
            ILEX_SENTRY1_PRE_TEXT,
            ILEX_SENTRY1_POST_TEXT,
            ILEX_SENTRY1_DONE_TEXT,
            ILEX_SENTRY2_PRE_TEXT,
            ILEX_SENTRY2_POST_TEXT,
            ILEX_SENTRY2_DONE_TEXT,
            ILEX_SIEGE_INTRO_GIOVANNI_TEXT,
            ILEX_SIEGE_N_CALLOUT_TEXT,
            ILEX_SIEGE_GIOVANNI_ORDER_TEXT,
            ILEX_SIEGE_SILVER_PRE_TEXT,
            ILEX_SIEGE_SILVER_BREAK_TEXT,
            ILEX_SIEGE_GIOVANNI_DISCARD_TEXT,
            ILEX_SIEGE_GIOVANNI_DEFEAT_TEXT,
            ILEX_SIEGE_SILVER_FREE_TEXT,
            ILEX_SIEGE_CELEBI_CLEAR_TEXT,
            ILEX_SIEGE_COLRESS_READING_TEXT,
            ILEX_SIEGE_N_HOLD_LINE_TEXT,
            ILEX_SIEGE_N_HOLD_LINE_HILBERT_TEXT,
            ILEX_SIEGE_SILVER_BREAK_HILBERT_TEXT,
            ILEX_SIEGE_COLRESS_READING_HILBERT_TEXT,
        ),
    )
    (
        msg_s1_pre,
        msg_s1_post,
        msg_s1_done,
        msg_s2_pre,
        msg_s2_post,
        msg_s2_done,
        msg_gio_intro,
        msg_n_callout,
        msg_gio_order,
        msg_sil_pre,
        msg_sil_break,
        msg_gio_discard,
        msg_gio_defeat,
        msg_sil_free,
        msg_celebi_clear,
        msg_colress_read,
        msg_n_hold,
        msg_n_hold_h,
        msg_sil_break_h,
        msg_colress_read_h,
    ) = siege_msgs

    # 1. Sentry #1 & Sentry #2 individual talk scripts
    vol2_scripts[ILEX_FOREST_SCR], sentry1_scr, sentry1_off = append_script_entry(
        vol2_scripts[ILEX_FOREST_SCR],
        lambda sb: _build_street_rocket_battle(
            sb,
            flag_done=VOL3_FLAG_ILEX_SENTRY1_DONE,
            trainer_id=TRAINER_ILEX_SENTRY_1,
            msg_pre=msg_s1_pre,
            msg_post=msg_s1_post,
            msg_done=msg_s1_done,
            actor_uid=ILEX_SENTRY1_UID,
        ),
    )
    vol2_scripts[ILEX_FOREST_SCR], sentry2_scr, sentry2_off = append_script_entry(
        vol2_scripts[ILEX_FOREST_SCR],
        lambda sb: _build_street_rocket_battle(
            sb,
            flag_done=VOL3_FLAG_ILEX_SENTRY2_DONE,
            trainer_id=TRAINER_ILEX_SENTRY_2,
            msg_pre=msg_s2_pre,
            msg_post=msg_s2_post,
            msg_done=msg_s2_done,
            actor_uid=ILEX_SENTRY2_UID,
        ),
    )

    # 2. Main Siege Gate Climax (Two-side standoff: Rockets hold north Shrine; N & Hilbert arrive on Rosa's flanks!)
    from tools.story.cinematic_director import (
        OP_FADE_IN_WHITE_Q,
        OP_FADE_OUT_WHITE_Q,
        OP_FADE_WAIT,
    )

    def _siege_climax_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_HILBERT_FOUND)
        sb.jump_if(CMP_NE, "siege_exit")
        sb.flag_get(VOL3_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "siege_exit")

        sb.actors_pause()
        # 0. Normalize player onto center lane (48, 91) facing UP, recall follower into its ball,
        #    then frame Team Rocket's north-side occupation cleanly (only Rockets are visible!).
        sb.stage_player(48, 91, DIR_UP, speed=8, axis=0)
        sb.follower_recall()
        sb.camera_take_control()
        sb.camera_pan(48, 89, frames=24, distance=SHOT_STANDARD)

        # 1. Rocket Sentry #1 intercepts from (46,90) -> (46,91) -> (47,91) facing RIGHT,
        #    recoils back on defeat, and withdraws to the west flank (45,90) facing DOWN.
        #    On retry after blackout, step already-defeated sentries cleanly to their flank tiles!
        sb.flag_get(VOL3_FLAG_ILEX_SENTRY1_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "fight_s1")
        sb.actor_move(ILEX_SENTRY1_UID, (walk_cmd(DIR_LEFT, 1, speed="walk"), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.jump("check_s2")
        sb.label("fight_s1")
        sb.choreograph({
            ILEX_SENTRY1_UID: (
                walk_cmd(DIR_DOWN, 1, speed="jog"),
                walk_cmd(DIR_RIGHT, 1, speed="jog"),
                face_cmd(DIR_RIGHT),
                (MOV_EXMARK, 1),
            ),
            ACTOR_UID_PLAYER: (face_cmd(DIR_LEFT),),
        })
        sb.actor_msg(msg_s1_pre, ILEX_SENTRY1_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.run_trainer_battle(TRAINER_ILEX_SENTRY_1, "siege_lost_early")
        sb.actor_move(ILEX_SENTRY1_UID, (recoil_cmd(DIR_LEFT, hop=True),))
        sb.actor_move_wait()
        sb.actor_msg(msg_s1_post, ILEX_SENTRY1_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(
            ILEX_SENTRY1_UID,
            (walk_cmd(DIR_LEFT, 1, speed="walk"), walk_cmd(DIR_UP, 1, speed="walk"), face_cmd(DIR_DOWN)),
        )
        sb.actor_move_wait()
        sb.flag_set(VOL3_FLAG_ILEX_SENTRY1_DONE)

        # 2. Rocket Sentry #2 intercepts from (50,90) -> (50,91) -> (49,91) facing LEFT,
        #    recoils back on defeat, and withdraws to the east flank (50,89) facing DOWN.
        sb.label("check_s2")
        sb.flag_get(VOL3_FLAG_ILEX_SENTRY2_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "fight_s2")
        sb.actor_move(ILEX_SENTRY2_UID, (walk_cmd(DIR_UP, 1, speed="walk"), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.jump("boss_confrontation")
        sb.label("fight_s2")
        sb.choreograph({
            ILEX_SENTRY2_UID: (
                walk_cmd(DIR_DOWN, 1, speed="jog"),
                walk_cmd(DIR_LEFT, 1, speed="jog"),
                face_cmd(DIR_LEFT),
                (MOV_EXMARK, 1),
            ),
            ACTOR_UID_PLAYER: (face_cmd(DIR_RIGHT),),
        })
        sb.actor_msg(msg_s2_pre, ILEX_SENTRY2_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.run_trainer_battle(TRAINER_ILEX_SENTRY_2, "siege_lost_early")
        sb.actor_move(ILEX_SENTRY2_UID, (recoil_cmd(DIR_RIGHT, hop=True),))
        sb.actor_move_wait()
        sb.actor_msg(msg_s2_post, ILEX_SENTRY2_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(
            ILEX_SENTRY2_UID,
            (walk_cmd(DIR_UP, 2, speed="walk"), face_cmd(DIR_DOWN)),
        )
        sb.actor_move_wait()
        sb.flag_set(VOL3_FLAG_ILEX_SENTRY2_DONE)

        # 3. Giovanni steps slowly forward (48,88)->(48,89) facing DOWN; N & companion follow behind
        #    the player up the open southern trail (48,97)/(48,98) with zero canopy clipping!
        sb.label("boss_confrontation")
        sb.bgm_push(BGM_BW2_GHETSIS)
        sb.camera_pan(48, 89.5, frames=20, distance=SHOT_STANDARD, wait=False)
        sb.choreograph({
            ACTOR_UID_PLAYER: (face_cmd(DIR_UP),),
            ILEX_GIOVANNI_UID: (walk_cmd(DIR_DOWN, 1, speed="slow"), face_cmd(DIR_DOWN)),
        })
        sb.camera_wait()
        sb.actor_msg(msg_gio_intro, ILEX_GIOVANNI_UID)
        sb.last_key_wait()
        sb.actor_msg_close()

        sb.actor_new(48, 97, DIR_UP, ILEX_SIEGE_N_UID, OBJ_N, 0)
        sb.work_cmp_const(VOL3_WORK_PLAYING_HILBERT, 1)
        sb.jump_if(CMP_EQ, "siege_spawn_rosa")
        sb.actor_new(48, 98, DIR_UP, ILEX_SIEGE_HILBERT_UID, OBJ_HILBERT, 0)
        sb.jump("siege_spawn_done")
        sb.label("siege_spawn_rosa")
        sb.actor_new(48, 98, DIR_UP, ILEX_SIEGE_HILBERT_UID, OBJ_ROSA_COMPANION, 0)
        sb.label("siege_spawn_done")
        sb.choreograph({
            ILEX_SIEGE_N_UID: (
                walk_cmd(DIR_UP, 5, speed="jog"),
                walk_cmd(DIR_RIGHT, 1, speed="jog"),
                walk_cmd(DIR_UP, 1, speed="jog"),
                face_cmd(DIR_UP, step_in_place=True),
                (MOV_EXMARK, 1),
            ),
            ILEX_SIEGE_HILBERT_UID: (
                (MOV_WAIT_8F, 1),
                walk_cmd(DIR_UP, 6, speed="jog"),
                walk_cmd(DIR_LEFT, 1, speed="jog"),
                walk_cmd(DIR_UP, 1, speed="jog"),
                face_cmd(DIR_UP, step_in_place=True),
            ),
        })
        # N steps straight into center lane (48,90) [^] directly eye-to-eye with Giovanni (48,89) [v];
        # Sentries turn inward and Silver's Weavile (46,89) reacts beside Silver!
        sb.camera_pan(48, 89.5, frames=18, distance=SHOT_CLOSEUP, wait=False)
        sb.choreograph({
            ILEX_SIEGE_N_UID: (
                walk_cmd(DIR_UP, 1, speed="walk"),
                walk_cmd(DIR_LEFT, 1, speed="walk"),
                face_cmd(DIR_UP, step_in_place=True),
            ),
            ILEX_GIOVANNI_UID: (face_cmd(DIR_DOWN),),
            ILEX_SENTRY1_UID: ((MOV_WAIT_8F, 1), face_cmd(DIR_RIGHT)),
            ILEX_SENTRY2_UID: ((MOV_WAIT_8F, 1), face_cmd(DIR_LEFT)),
        })
        sb.camera_wait()
        sb.actor_msg(msg_n_callout, ILEX_SIEGE_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()

        # Giovanni turns LEFT [<] eye-to-eye with Silver (47,89); Weavile (46,89) visibly flinches!
        sb.choreograph({
            ILEX_GIOVANNI_UID: (face_cmd(DIR_LEFT, step_in_place=True), (MOV_WAIT_8F, 1)),
            ILEX_SILVER_SIEGE_UID: ((MOV_WAIT_8F, 1), face_cmd(DIR_RIGHT)),
            ILEX_WEAVILE_UID: ((MOV_WAIT_8F, 1), hop_in_place_cmd(DIR_DOWN), (MOV_EXMARK, 1)),
        })
        sb.actor_msg(msg_gio_order, ILEX_GIOVANNI_UID)
        sb.last_key_wait()
        sb.actor_msg_close()

        # 4. N and companion take active flank positions pinning down the Rocket Sentries!
        sb.work_cmp_const(VOL3_WORK_PLAYING_HILBERT, 1)
        sb.jump_if(CMP_EQ, "hold_line_h")
        sb.actor_msg(msg_n_hold, ILEX_SIEGE_N_UID)
        sb.jump("hold_line_done")
        sb.label("hold_line_h")
        sb.actor_msg(msg_n_hold_h, ILEX_SIEGE_N_UID)
        sb.label("hold_line_done")
        sb.last_key_wait()
        sb.actor_msg_close()

        sb.choreograph({
            ILEX_SIEGE_N_UID: (
                walk_cmd(DIR_RIGHT, 2, speed="jog"),
                walk_cmd(DIR_DOWN, 1, speed="jog"),
                face_cmd(DIR_UP),
            ),
            ILEX_SIEGE_HILBERT_UID: (
                walk_cmd(DIR_LEFT, 1, speed="jog"),
                face_cmd(DIR_UP),
            ),
            ILEX_SILVER_SIEGE_UID: (
                (MOV_WAIT_16F, 1),
                walk_cmd(DIR_DOWN, 1, speed="jog"),
                walk_cmd(DIR_RIGHT, 1, speed="jog"),
                face_cmd(DIR_DOWN),
                (MOV_EXMARK, 1),
            ),
            ILEX_GIOVANNI_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_DOWN)),
            ILEX_SENTRY1_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_DOWN)),
            ILEX_SENTRY2_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_DOWN)),
        })
        sb.party_heal()
        sb.actor_msg(msg_sil_pre, ILEX_SILVER_SIEGE_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.run_trainer_battle(TRAINER_SILVER_2, "siege_lost_boss")

        # Silver pauses in disbelief at (48,90) [v]; POV-correct dialogue for Rosa vs Hilbert!
        sb.actor_move(ILEX_SILVER_SIEGE_UID, ((MOV_ELLIPSIS, 1), (MOV_WAIT_8F, 1)))
        sb.actor_move_wait()
        sb.work_cmp_const(VOL3_WORK_PLAYING_HILBERT, 1)
        sb.jump_if(CMP_EQ, "sil_break_h")
        sb.actor_msg(msg_sil_break, ILEX_SILVER_SIEGE_UID)
        sb.jump("sil_break_done")
        sb.label("sil_break_h")
        sb.actor_msg(msg_sil_break_h, ILEX_SILVER_SIEGE_UID)
        sb.label("sil_break_done")
        sb.last_key_wait()
        sb.actor_msg_close()

        # 5. Silver withdraws back beside Weavile at (47,89) [>] (never walking through Weavile at 46,89!);
        #    Giovanni turns LEFT [<] to discard Silver, then steps down to (48,90) [v] for the boss battle!
        sb.choreograph({
            ILEX_SILVER_SIEGE_UID: (
                walk_cmd(DIR_LEFT, 1, speed="walk"),
                walk_cmd(DIR_UP, 1, speed="walk"),
                face_cmd(DIR_RIGHT),
            ),
            ILEX_GIOVANNI_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_LEFT, step_in_place=True)),
        })
        sb.actor_msg(msg_gio_discard, ILEX_GIOVANNI_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(ILEX_GIOVANNI_UID, (walk_cmd(DIR_DOWN, 1, speed="slow"), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.party_heal()
        sb.run_trainer_battle(TRAINER_GIOVANNI_ILEX, "siege_lost_boss")

        sb.actor_msg(msg_gio_defeat, ILEX_GIOVANNI_UID)
        sb.last_key_wait()
        sb.actor_msg_close()

        # 6. Clean collision-verified widescreen retreat: Sentry 1, Giovanni & Sentry 2 retreat west
        #    along open z=90 -> x=43 -> north up the Goldenrod trail to (43,82) off-screen.
        sb.camera_pan(48, 89, frames=18, distance=SHOT_STANDARD, wait=False)
        sb.choreograph({
            ILEX_SENTRY1_UID: (walk_cmd(DIR_LEFT, 2, speed="jog"), walk_cmd(DIR_UP, 8, speed="jog")),
            ILEX_GIOVANNI_UID: (
                (MOV_WAIT_8F, 1),
                walk_cmd(DIR_LEFT, 5, speed="jog"),
                walk_cmd(DIR_UP, 8, speed="jog"),
            ),
            ILEX_SENTRY2_UID: (
                (MOV_WAIT_16F, 1),
                walk_cmd(DIR_DOWN, 1, speed="jog"),
                walk_cmd(DIR_LEFT, 7, speed="jog"),
                walk_cmd(DIR_UP, 8, speed="jog"),
            ),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_LEFT)),
            ILEX_SIEGE_N_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_LEFT)),
            ILEX_SIEGE_HILBERT_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_LEFT)),
        })
        sb.camera_wait()
        sb.actor_delete(ILEX_GIOVANNI_UID)
        sb.actor_delete(ILEX_SENTRY1_UID)
        sb.actor_delete(ILEX_SENTRY2_UID)
        sb.bgm_pop(24, 24)

        # 7. Quiet pause -> Silver (47,89) steps into center (48,90) [v] while Weavile (46,89)
        #    steps right and down to (47,90) beside him; Silver breaks free, turns to Weavile,
        #    and both walk out together as real partners!
        sb.sleep(16)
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
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_UP)),
            ILEX_SIEGE_N_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_UP)),
            ILEX_SIEGE_HILBERT_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_UP)),
        })
        sb.actor_msg(msg_sil_free, ILEX_SILVER_SIEGE_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.choreograph({
            ILEX_SILVER_SIEGE_UID: (face_cmd(DIR_LEFT, step_in_place=True), (MOV_WAIT_8F, 1)),
            ILEX_WEAVILE_UID: (face_cmd(DIR_RIGHT), hop_in_place_cmd(DIR_RIGHT)),
        })
        sb.choreograph({
            ILEX_WEAVILE_UID: (walk_cmd(DIR_LEFT, 4, speed="walk"), walk_cmd(DIR_UP, 8, speed="walk")),
            ILEX_SILVER_SIEGE_UID: (
                (MOV_WAIT_8F, 1),
                walk_cmd(DIR_LEFT, 5, speed="walk"),
                walk_cmd(DIR_UP, 8, speed="walk"),
            ),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_LEFT)),
            ILEX_SIEGE_N_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_LEFT)),
            ILEX_SIEGE_HILBERT_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_LEFT)),
        })
        sb.actor_delete(ILEX_SILVER_SIEGE_UID)
        sb.actor_delete(ILEX_WEAVILE_UID)

        # 8. Clearing liberated -> companion (46,91) & N (50,91) walk calmly north to their Return #1
        #    Shrine tiles (46,89 [^] and 50,88 [^]), swap into permanent Shrine entities under Celebi's
        #    white flash, and Celebi materializes briefly at (48,88) right in front of the shrine!
        sb.camera_pan(48, 87.5, frames=24, distance=SHOT_CLOSEUP, wait=False)
        sb.choreograph({
            ACTOR_UID_PLAYER: (face_cmd(DIR_UP),),
            ILEX_SIEGE_HILBERT_UID: (
                walk_cmd(DIR_UP, 2, speed="slow"),
                face_cmd(DIR_UP),
            ),
            ILEX_SIEGE_N_UID: (
                walk_cmd(DIR_UP, 3, speed="slow"),
                face_cmd(DIR_UP),
            ),
        })
        sb.camera_wait()
        sb.emit(struct.pack("<H", OP_FADE_OUT_WHITE_Q))
        sb.emit(struct.pack("<H", OP_FADE_WAIT))
        sb.actor_delete(ILEX_SIEGE_N_UID)
        sb.actor_delete(ILEX_SIEGE_HILBERT_UID)
        sb.flag_reset(VOL3_FLAG_HIDE_ILEX_N)
        sb.actor_add(ILEX_N_UID)
        sb.work_cmp_const(VOL3_WORK_PLAYING_HILBERT, 1)
        sb.jump_if(CMP_EQ, "siege_swap_rosa")
        sb.flag_reset(VOL3_FLAG_HIDE_ILEX_HILBERT)
        sb.flag_set(VOL3_FLAG_HIDE_ILEX_ROSA)
        sb.actor_add(ILEX_HILBERT_UID)
        sb.jump("siege_swap_done")
        sb.label("siege_swap_rosa")
        sb.flag_set(VOL3_FLAG_HIDE_ILEX_HILBERT)
        sb.flag_reset(VOL3_FLAG_HIDE_ILEX_ROSA)
        sb.actor_add(ILEX_ROSA_UID)
        sb.label("siege_swap_done")
        sb.actor_new(48, 88, DIR_DOWN, ILEX_CELEBI_UID, OBJ_CELEBI, 0)
        sb.sleep(4)
        sb.emit(struct.pack("<H", OP_FADE_IN_WHITE_Q))
        sb.emit(struct.pack("<H", OP_FADE_WAIT))
        sb.camera_shake(amp_y=4, period=2, steps=6, decay_y=1, decay_start=2, decay_interval=1)
        sb.pokemon_cry(SPECIES_CELEBI, wait=True)
        sb.actor_move(ILEX_CELEBI_UID, (hop_in_place_cmd(DIR_DOWN),))
        sb.actor_move_wait()
        sb.system_msg(msg_celebi_clear)
        sb.last_key_wait()
        sb.system_msg_close()
        sb.flash_white(hold_frames=2)
        sb.actor_delete(ILEX_CELEBI_UID)

        # 9. Step 3: Colress arrives from off-screen up the southern forest trail (48,97 -> 49,89),
        #    takes a reading, then hands off seamlessly to permanent interactive ILEX_COLRESS_UID!
        sb.camera_pan(48.5, 89.5, frames=18, distance=SHOT_STANDARD)
        sb.actor_new(48, 97, DIR_UP, ILEX_SIEGE_COLRESS_UID, OBJ_COLRESS, 0)
        sb.choreograph({
            ILEX_SIEGE_COLRESS_UID: (
                walk_cmd(DIR_UP, 5, speed="jog"),
                walk_cmd(DIR_RIGHT, 1, speed="jog"),
                walk_cmd(DIR_UP, 3, speed="jog"),
                face_cmd(DIR_LEFT, step_in_place=True),
                (MOV_EXMARK, 1),
            ),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_RIGHT)),
            ILEX_N_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_DOWN)),
        })
        sb.work_cmp_const(VOL3_WORK_PLAYING_HILBERT, 1)
        sb.jump_if(CMP_EQ, "colress_read_h")
        sb.actor_msg(msg_colress_read, ILEX_SIEGE_COLRESS_UID)
        sb.jump("colress_read_done")
        sb.label("colress_read_h")
        sb.actor_msg(msg_colress_read_h, ILEX_SIEGE_COLRESS_UID)
        sb.label("colress_read_done")
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_delete(ILEX_SIEGE_COLRESS_UID)
        sb.flag_reset(VOL3_FLAG_HIDE_ILEX_COLRESS)
        sb.actor_add(ILEX_COLRESS_UID)
        sb.follower_release()
        sb.camera_release(24)
        sb.flag_set(VOL3_FLAG_ILEX_SIEGE_CLEARED)
        sb.flag_set(VOL3_FLAG_HIDE_ILEX_SIEGE)
        sb.flag_set(VOL3_FLAG_HIDE_GOLDENROD_ROCKETS)
        sb.flag_set(VOL3_FLAG_HIDE_MAHOGANY_ROCKETS)
        sb.flag_set(VOL3_FLAG_HIDE_BLACKTHORN_ROCKETS)
        sb.finish_all()
        sb.actors_unpause()
        sb.label("siege_exit")
        sb.halt()

        sb.label("siege_lost_boss")
        sb.bgm_pop(16, 16)
        sb.actor_delete(ILEX_SIEGE_N_UID)
        sb.actor_delete(ILEX_SIEGE_HILBERT_UID)
        sb.label("siege_lost_early")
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

    # 3. Wrap Ilex init `scr=28` so while stage==4 and siege uncleared:
    #    - Rocket siege actors are VISIBLE (`VOL3_FLAG_HIDE_ILEX_SIEGE = 0`), AND
    #    - Post-siege Shrine N/Colress/Hilbert stay HIDDEN so allies never stand backwards inside Rocket lines!
    def _ilex_init_siege_wrapper(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(VOL3_FLAG_HIDE_ILEX_SIEGE)
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_HILBERT_FOUND)
        sb.jump_if(CMP_NE, "to_old_init")
        sb.flag_get(VOL3_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "to_old_init")
        sb.flag_reset(VOL3_FLAG_HIDE_ILEX_SIEGE)
        sb.flag_set(VOL3_FLAG_HIDE_ILEX_N)
        sb.flag_set(VOL3_FLAG_HIDE_ILEX_COLRESS)
        sb.flag_set(VOL3_FLAG_HIDE_ILEX_HILBERT)
        sb.flag_set(VOL3_FLAG_HIDE_ILEX_ROSA)
        # Preserve retail Paradox/Sada hide flags without invoking story_scripts's post-siege N/Hilbert unhide.
        sb.flag_set(0x3F7C)
        sb.flag_set(0x3F7D)
        sb.flag_set(0x318D)
        sb.halt()
        sb.label("to_old_init")
        sb.jump_abs(old_off)

    vol2_scripts[ILEX_FOREST_SCR], init28_off = wrap_script_entry(
        vol2_scripts[ILEX_FOREST_SCR],
        28,
        _ilex_init_siege_wrapper,
    )

    # 4. Wrap Ilex Shrine `scr=32` so Return #1 CANNOT fire while siege is uncleared
    siege_entry_abs = entry_offset(vol2_scripts[ILEX_FOREST_SCR], siege_scr - 1)

    def _shrine_siege_guard(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_HILBERT_FOUND)
        sb.jump_if(CMP_NE, "to_shrine")
        sb.flag_get(VOL3_FLAG_ILEX_SIEGE_CLEARED, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "to_shrine")
        sb.jump_abs(siege_entry_abs)
        sb.label("to_shrine")
        sb.jump_abs(old_off)

    vol2_scripts[ILEX_FOREST_SCR], shrine_guard_off = wrap_script_entry(
        vol2_scripts[ILEX_FOREST_SCR],
        32,
        _shrine_siege_guard,
    )

    # 5. Append siege actors (north-side Rocket blockade facing DOWN; hero row z=91 stays clear!)
    for npc_rec in (
        make_npc_record(
            uid=ILEX_SENTRY1_UID,
            obj_id=OBJ_ROCKET_GRUNT,
            scr_id=sentry1_scr,
            x=46,
            z=90,
            flag=VOL3_FLAG_HIDE_ILEX_SIEGE,
            direction=DIR_DOWN,
        ),
        make_npc_record(
            uid=ILEX_SENTRY2_UID,
            obj_id=OBJ_ROCKET_GRUNT,
            scr_id=sentry2_scr,
            x=50,
            z=90,
            flag=VOL3_FLAG_HIDE_ILEX_SIEGE,
            direction=DIR_DOWN,
        ),
        make_npc_record(
            uid=ILEX_SILVER_SIEGE_UID,
            obj_id=OBJ_SILVER,
            scr_id=siege_scr,
            x=47,
            z=89,
            flag=VOL3_FLAG_HIDE_ILEX_SIEGE,
            direction=DIR_DOWN,
        ),
        make_npc_record(
            uid=ILEX_GIOVANNI_UID,
            obj_id=OBJ_GIOVANNI,
            scr_id=siege_scr,
            x=48,
            z=88,
            flag=VOL3_FLAG_HIDE_ILEX_SIEGE,
            direction=DIR_DOWN,
        ),
        make_npc_record(
            uid=ILEX_WEAVILE_UID,
            obj_id=OBJ_WEAVILE,
            scr_id=siege_scr,
            x=46,
            z=89,
            flag=VOL3_FLAG_HIDE_ILEX_SIEGE,
            direction=DIR_DOWN,
        ),
    ):
        vol2_entities[ILEX_FOREST_ENT] = append_npc_to_entity_table(vol2_entities[ILEX_FOREST_ENT], npc_rec)

    # Trigger across clearing entrance x=46..50, z=91 when stage == 4
    vol2_entities[ILEX_FOREST_ENT] = append_trigger_to_entity_table(
        vol2_entities[ILEX_FOREST_ENT],
        make_trigger_record(
            scr_id=siege_scr,
            expected_val=STAGE_ACT3_HILBERT_FOUND,
            work_id=VOL3_WORK_CAMPAIGN_STAGE,
            x=46,
            z=91,
            width=5,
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
        "siege_uids": [ILEX_SENTRY1_UID, ILEX_SENTRY2_UID, ILEX_SILVER_SIEGE_UID, ILEX_GIOVANNI_UID, ILEX_WEAVILE_UID],
        "trainers": {
            "sentry1": TRAINER_ILEX_SENTRY_1,
            "sentry2": TRAINER_ILEX_SENTRY_2,
            "silver_2": TRAINER_SILVER_2,
            "giovanni": TRAINER_GIOVANNI_ILEX,
        },
        "flags": {
            "hide_siege": f"0x{VOL3_FLAG_HIDE_ILEX_SIEGE:04X}",
            "sentry1_done": f"0x{VOL3_FLAG_ILEX_SENTRY1_DONE:04X}",
            "sentry2_done": f"0x{VOL3_FLAG_ILEX_SENTRY2_DONE:04X}",
            "siege_cleared": f"0x{VOL3_FLAG_ILEX_SIEGE_CLEARED:04X}",
        },
        "offsets": {
            "init28": f"0x{init28_off:04X}",
            "shrine_guard": f"0x{shrine_guard_off:04X}",
            "sentry1": f"0x{sentry1_off:04X}",
            "sentry2": f"0x{sentry2_off:04X}",
            "siege": f"0x{siege_off:04X}",
        },
        "appended_msgs": siege_msgs,
    }


# ---------------------------------------------------------------------------
# Feature 5: S3-11 — True Ending Epilogue ("Rebuilding Unova")
# ---------------------------------------------------------------------------


def patch_s3_11_true_ending_epilogue(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Retired S3-11 epilogue shim: Accumula Return #2 (S3-10) is the true finale.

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
        "flag_seen": f"0x{VOL3_FLAG_EPILOGUE_SEEN:04X}",
        "appended_msgs": [],
    }


# ---------------------------------------------------------------------------
# Unified Entry Point (composes cleanly AFTER `apply_vol3_story_scripts()`)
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
    """Apply all Act III Johto dock boat, S3-05A, S3-06A, S3-08A, and S3-11 patches in place.

    Designed to run directly AFTER `tools/vol3/story_scripts.py::apply_vol3_story_scripts()`.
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
    s3_05a = patch_s3_05a_mid_act_escalation(vol2_scripts, vol2_texts, vol2_entities)
    s3_06a = patch_s3_06a_occupied_cities(vol2_scripts, vol2_texts, vol2_entities)
    s3_08a = patch_s3_08a_ilex_siege_gate(vol2_scripts, vol2_texts, vol2_entities)
    s3_11 = patch_s3_11_true_ending_epilogue(vol2_scripts, vol2_texts, vol2_entities)

    return {
        "olivine_cianwood_boat": boat,
        "s3_05a_mid_act_escalation": s3_05a,
        "s3_06a_occupied_cities": s3_06a,
        "s3_08a_ilex_siege_gate": s3_08a,
        "s3_11_true_ending_epilogue": s3_11,
        "flags": {k: f"0x{v:04X}" for k, v in ALL_SIEGE_FLAGS.items()},
        "catalog_refs_verified": catalog_refs_verified,
    }
