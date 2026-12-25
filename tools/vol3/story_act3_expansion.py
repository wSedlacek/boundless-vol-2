"""Act III Eastern Unova Prologue, 6 Johto Landmark Story Scenes, and Sequence-Break Gates.

Wires all new Act III pacing & progression scenes on top of `story_scripts.py` and
`story_johto_siege.py` without touching Vol. II (`bb2_vol2`) or Act I/II gameplay:

  Eastern Unova Prologue (Lv. 5 -> Lv. 18):
    - `z=252` Castelia Skyarrow Gate: clears blocker flag `0x0329` during Act III.
    - `S3-02A` (`z=154` Pinwheel Forest Outer): Neo Plasma Stragglers ambush (`tid=1272`, Lv. 12).
    - `S3-02B` (`z=390` Hilbert's House 1F): Hilbert's Mom reveals Olivine ferry clue, heals team,
      sets `VOL3_FLAG_HILBERT_MOM_SEEN` (`0x3E47`), and offers optional lift to Castelia Gate.
    - `z=397` BW2 Accumula Plaza: subtle Act III townsfolk callback to Hilbert & N two years ago.

  6 New Johto Landmark Story Scenes:
    - `S3-04A` (`z=1079` Cianwood Beach): Colress scanning the seaward surge & Plasma-Rocket trade.
    - `S3-04B` (`z=1024` Olivine City Plaza): N crossing north after Chuck (Storm Badge `0x3F66`).
    - `S3-05B` (`z=1034` Violet City): N outside Sprout Tower warning of Silver heading upstairs.
    - `S3-05C` (`z=1038` Azalea Town): Neo Plasma Defector x Rocket Scout handoff (`tid=1273`, Lv. 42).
    - `S3-06B` (`z=1053` Lake of Rage): N & Silver face-to-face clash over Team Rocket & fathers.
    - `S3-06C` (`z=1238` Ice Path 1F): Colress + Neo Plasma Veteran ambush (`tid=1274`, Lv. 55).

  Sequence-Break Gates:
    - `z=1055` Blackthorn City Dragon's Den entrance (`uid=6` Rocket Grunt until Proton beaten,
      then `uid=12` Blackthorn Dragon Elder until all 8 Johto Badges + Ilex Celebi + Radio 6F).
"""
from __future__ import annotations

import struct
from typing import Callable

from tools.story.cinematic_director import (
    BGM_BW1_EMOTION,
    BGM_BW1_N_EVENT,
    BGM_BW2_GHETSIS,
    BGM_BW2_PLASMA,
    BGM_BW2_RIVAL_HUGH,
    SHOT_CLOSEUP,
    SHOT_STANDARD,
    SHOT_WIDE,
    face_cmd,
    hop_in_place_cmd,
    walk_cmd,
)
from tools.vol3.story_johto_siege import (
    OBJ_ROCKET_GRUNT,
    OBJ_SILVER,
    SiegeScriptBuilder,
    VOL3_FLAG_BLACKTHORN_PATROL_DONE,
    VOL3_FLAG_ILEX_CELEBI_SEEN,
    VOL3_FLAG_KURT_LORE_HEARD,
    VOL3_FLAG_SILVER_SPROUT_DONE,
    append_script_entry,
    append_trigger_to_entity_table,
    make_trigger_record,
    wrap_script_entry,
)
from tools.vol3.story_scripts import (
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
    STAGE_TRUE_ENDING,
    VOL3_FLAG_AZALEA_HANDOFF_DONE,
    VOL3_FLAG_CIANWOOD_COLRESS_SEEN,
    VOL3_FLAG_HIDE_AZALEA_HANDOFF,
    VOL3_FLAG_HIDE_CIANWOOD_COLRESS,
    VOL3_FLAG_HIDE_DEN_ELDER,
    VOL3_FLAG_HIDE_ICE_PATH_SCENE,
    VOL3_FLAG_HIDE_LAKE_OF_RAGE_SCENE,
    VOL3_FLAG_HIDE_OLIVINE_PLAZA_N,
    VOL3_FLAG_HIDE_PINWHEEL_PLASMA,
    VOL3_FLAG_HIDE_VIOLET_N,
    VOL3_FLAG_HILBERT_MOM_SEEN,
    VOL3_FLAG_ICE_PATH_AMBUSH_DONE,
    VOL3_FLAG_LAKE_OF_RAGE_SEEN,
    VOL3_FLAG_ACT3_OPENING_DONE,
    VOL3_FLAG_N_SEEN_BT,
    VOL3_FLAG_N_SEEN_OLIVINE,
    VOL3_FLAG_N_SEEN_RADIO,
    VOL3_FLAG_OLIVINE_PLAZA_N_SEEN,
    VOL3_FLAG_PINWHEEL_PLASMA_DONE,
    VOL3_FLAG_VIOLET_N_SEEN,
    VOL3_WORK_CAMPAIGN_STAGE,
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
FLAG_SKYARROW_GATE_OPEN = 0x0329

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

# Verified BW2 Overworld Models
OBJ_NEO_PLASMA_M = 293
OBJ_NEO_PLASMA_F = 294
OBJ_BLACKTHORN_ELDER = 8669

# New Curated Story Trainers (johto_option_a_trainers.json)
TRAINER_PINWHEEL_PLASMA = 1272
TRAINER_AZALEA_DEFECTOR = 1273
TRAINER_ICE_PATH_VETERAN = 1274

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
BLACKTHORN_DEN_ELDER_UID = 12

# Verified BW2 Heal + Fanfare Opcodes (from z=390 Hilbert Mom scr=1)
OP_POKE_HEAL_ALL = 0x0104
OP_ME_PLAY = 0x00A9
OP_ME_WAIT = 0x00AA
ME_HEAL_JINGLE = 0x0514
OP_FADE_SET = 0x00B3
OP_FADE_WAIT = 0x00B4


def _emit_heal_sequence(sb: SiegeScriptBuilder) -> None:
    """Fade out, heal party (`0x0104`), play recovery jingle, and fade back in."""
    sb.emit(struct.pack("<HHHHH", OP_FADE_SET, 3, 0, 16, 2))
    sb.emit(struct.pack("<H", OP_FADE_WAIT))
    sb.emit(struct.pack("<H", OP_POKE_HEAL_ALL))
    sb.emit(struct.pack("<HH", OP_ME_PLAY, ME_HEAL_JINGLE))
    sb.emit(struct.pack("<H", OP_ME_WAIT))
    sb.emit(struct.pack("<HHHHH", OP_FADE_SET, 3, 16, 0, 2))
    sb.emit(struct.pack("<H", OP_FADE_WAIT))


# ---------------------------------------------------------------------------
# In-Universe Dialogue (<= 34 chars/line, ZERO dashes, in-character voices)
# ---------------------------------------------------------------------------

# S3-02A: Pinwheel Forest Outer (z=154)
PINWHEEL_PLASMA_INTRO_TEXT = (
    "Plasma Grunt: Hold it! Nobody\n"
    "crosses toward Nacrene while[SCROLL]"
    "we're clearing our dead drop.[PAGE]"
    "Colress took his wave rig and\n"
    "sailed off to Johto without us,[SCROLL]"
    "saying our work here was finished.[PAGE]"
    "Fine by me. Buyers in black coats\n"
    "across the sea are paying well for[SCROLL]"
    "Ghetsis's old frequency charts.[PAGE]"
    "You heard too much, kid. Hand over\n"
    "that Pok\u00e9dex and stay quiet!"
)

PINWHEEL_PLASMA_POST_TEXT = (
    "Plasma Grunt: Tch! Lost to a kid\n"
    "with a freshly hatched team?[PAGE]"
    "Forget this crate! Grab the backup\n"
    "drives! The Johto contact won't[SCROLL]"
    "wait around forever!"
)

# S3-02B: Hilbert's House 1F (z=390)
HILBERT_MOM_ACT3_INTRO_TEXT = (
    "[HILBERT]'s Mom: Welcome home,\n"
    "sweetheart! You finally came back![PAGE]"
    "Oh... oh my! I'm so sorry! For a\n"
    "second I thought you were [HILBERT]![SCROLL]"
    "Wait. That Pok\u00e9dex in your hand.[SCROLL]"
    "That tiny nick on the corner...[PAGE]"
    "Bianca sent you all the way out to\n"
    "Nuvema to ask where he went?[SCROLL]"
    "Come inside and catch your breath,[SCROLL]"
    "dear. You're actually in luck.[PAGE]"
    "After everything at that castle\n"
    "two years ago, the house stayed[SCROLL]"
    "quiet for such a long time.[PAGE]"
    "Then just last week, [HILBERT]\n"
    "walked right through that door![SCROLL]"
    "He only stayed one evening. He[SCROLL]"
    "packed his heavy coat from his old[SCROLL]"
    "bedroom and checked his supplies.[PAGE]"
    "He told me he found a trail older\n"
    "than Unova's legends, and he just[SCROLL]"
    "left for Johto last week![PAGE]"
    "He booked a boat out of Castelia\n"
    "Pier straight for Olivine City.[SCROLL]"
    "He promised to write once he found[SCROLL]"
    "what he was searching for.[PAGE]"
    "If you hurry back to Castelia Pier\n"
    "and charter a boat across the sea,[SCROLL]"
    "you can still catch up to him![PAGE]"
    "Look at your poor partner, coming\n"
    "all the way past Pinwheel Forest.[SCROLL]"
    "Let me rest your team first."
)

HILBERT_MOM_ACT3_LIFT_TEXT = (
    "[HILBERT]'s Mom: There. Much\n"
    "better! If you find [HILBERT] out[SCROLL]"
    "in Johto, tell him dinner's ready.[PAGE]"
    "A neighbor's delivery truck is\n"
    "heading right back across Skyarrow[SCROLL]"
    "Bridge to Castelia City.[PAGE]"
    "Would you like a ride straight\n"
    "back to Castelia's pier gate?"
)

HILBERT_MOM_ACT3_LIFT_YES_TEXT = (
    "[HILBERT]'s Mom: Wonderful! Hop in\n"
    "the cab and travel safe, [ROSA]."
)

HILBERT_MOM_ACT3_LIFT_NO_TEXT = (
    "[HILBERT]'s Mom: Take all the time\n"
    "you need around Nuvema Town.[PAGE]"
    "Come talk to me whenever you want\n"
    "a rest or a lift back to Castelia!"
)

HILBERT_MOM_ACT3_REPEAT_TEXT = (
    "[HILBERT]'s Mom: Back already,\n"
    "[ROSA]? Let your Pok\u00e9mon rest a[SCROLL]"
    "moment first."
)

HILBERT_MOM_ACT3_REPEAT_LIFT_TEXT = (
    "[HILBERT]'s Mom: Would you like a\n"
    "lift back to Castelia City's pier?"
)

# BW2 Accumula Plaza ambient callback (z=397, scr=3)
ACCUMULA_ACT3_CALLBACK_TEXT = (
    "Two years ago, a boy from Nuvema\n"
    "stood right on this plaza arguing[SCROLL]"
    "with a tall man in a green cap.[PAGE]"
    "People still talk about how quiet\n"
    "the crowd went when those two[SCROLL]"
    "stared each other down."
)

# S3-04A: Cianwood Beach (z=1079)
CIANWOOD_COLRESS_TEXT = (
    "Colress: Fascinating! Even across\n"
    "the Whirl Islands, my handheld rig[SCROLL]"
    "still catches Unova's resonance.[PAGE]"
    "Ah, [ROSA]. Still carrying that\n"
    "locked Pok\u00e9dex, I see.[PAGE]"
    "My telemetry followed [HILBERT]'s\n"
    "older trace past Olivine Harbor[SCROLL]"
    "and straight east toward Ecruteak.[PAGE]"
    "One caution, however. Former Team\n"
    "Plasma deserters have been trading[SCROLL]"
    "Unova schematics along this coast.[PAGE]"
    "Their buyers wear black uniforms\n"
    "marked with a crimson R. I dislike[SCROLL]"
    "seeing my theories misused.[PAGE]"
    "Build your new partner's strength\n"
    "here in Cianwood. We will cross[SCROLL]"
    "paths once I narrow the trace."
)

# S3-04B: Olivine City Plaza (z=1024, post-Chuck Storm Badge)
OLIVINE_PLAZA_N_TEXT = (
    "N: [ROSA]. You made it back from\n"
    "Cianwood with the Storm Badge.[PAGE]"
    "While you were across the strait,\n"
    "I checked the lighthouse and the[SCROLL]"
    "docks. Jasmine is tending Amphy.[PAGE]"
    "No one at the harbor saw [HILBERT]\n"
    "linger here, but a sailor saw a[SCROLL]"
    "red-haired boy on the north road.[PAGE]"
    "He was arguing with black-suited\n"
    "men about an ancient dragon hiding[SCROLL]"
    "somewhere near Ecruteak.[PAGE]"
    "I'm heading north through Route 38\n"
    "ahead of you. Challenge Jasmine[SCROLL]"
    "when you're ready, then meet me."
)

# S3-05B: Violet City Sprout Approach (z=1034)
VIOLET_N_TEXT = (
    "N: [ROSA], wait a moment. I just\n"
    "watched that red-haired Trainer[SCROLL]"
    "storm straight into Sprout Tower.[PAGE]"
    "He told the elders that gentleness\n"
    "makes Pok\u00e9mon weak, and climbed[SCROLL]"
    "to the top floor alone.[PAGE]"
    "Something about the way he spoke\n"
    "bothered me. He sounded desperate[SCROLL]"
    "to prove himself to someone.[PAGE]"
    "Go up and check on the elders.\n"
    "I heard rumors of black uniforms[SCROLL]"
    "south near Azalea Town.[PAGE]"
    "An old Pok\u00e9 Ball craftsman named\n"
    "Kurt lives there. I'll warn him."
)

# S3-05C: Azalea Town Slowpoke Well Road (z=1038)
AZALEA_SCOUT_LINE1_TEXT = (
    "Rocket Scout: Is this the Unova\n"
    "frequency module? Boss Giovanni[SCROLL]"
    "has no patience for junk."
)

AZALEA_DEFECTOR_LINE1_TEXT = (
    "Plasma Defector: Tuned straight\n"
    "from Colress's Giant Chasm logs.[SCROLL]"
    "Point it at Ilex Forest's shrine."
)

AZALEA_SCOUT_LINE2_TEXT = (
    "Rocket Scout: Good. Once the Boss\n"
    "locks that shrine down, Johto's[SCROLL]"
    "time spirit is ours... Wait![PAGE]"
    "Someone's watching! Hold her off\n"
    "while I run this back to Mahogany!"
)

AZALEA_DEFECTOR_BATTLE_TEXT = (
    "Plasma Defector: You again? Always\n"
    "meddling in business you barely[SCROLL]"
    "understand. I'll buy him time!"
)

AZALEA_DEFECTOR_POST_TEXT = (
    "Plasma Defector: Too late, kid.\n"
    "The scanner's already on its way[SCROLL]"
    "to Team Rocket's boss.[PAGE]"
    "Go cry to the old man in Azalea\n"
    "all you want. I'm out of here!"
)

# S3-06B: Lake of Rage South Shore (z=1053)
LAKE_OF_RAGE_SILVER1_TEXT = (
    "Silver: Stay out of my way, green\n"
    "hair! Team Rocket is running radio[SCROLL]"
    "gear out of Mahogany right now."
)

LAKE_OF_RAGE_N1_TEXT = (
    "N: You're shaking with anger, yet\n"
    "you keep chasing them alone.[PAGE]"
    "Why do you care so much about\n"
    "proving you're stronger than them?"
)

LAKE_OF_RAGE_SILVER2_TEXT = (
    "Silver: Shut up! You don't know\n"
    "anything about me, or who runs[SCROLL]"
    "Team Rocket!"
)

LAKE_OF_RAGE_N2_TEXT = (
    "N: Maybe I don't know his name.\n"
    "I know the voice of a boy trying[SCROLL]"
    "to outgrow a father's shadow.[PAGE]"
    "Someone taught you that ruthless\n"
    "strength is all that matters."
)

LAKE_OF_RAGE_SILVER3_TEXT = (
    "Silver: ...! Don't talk to me like\n"
    "you know my life! And [ROSA],[SCROLL]"
    "don't follow me!"
)

LAKE_OF_RAGE_N_AFTER_TEXT = (
    "N: He flinched the instant I said\n"
    "the word father.[PAGE]"
    "I grew up inside a castle built to\n"
    "twist every word I heard. When I[SCROLL]"
    "see someone locked in that cage,[SCROLL]"
    "it's hard to look away.[PAGE]"
    "Team Rocket is tightening its grip\n"
    "on Mahogany and Blackthorn. I'll[SCROLL]"
    "keep tracking [HILBERT] south."
)

# S3-06C: Ice Path 1F Entrance (z=1238)
ICE_PATH_COLRESS1_TEXT = (
    "Colress: Ah, right on schedule,\n"
    "[ROSA]! Look at this frost scan.[PAGE]"
    "My sensors finally triangulated\n"
    "[HILBERT]'s signature. He is just[SCROLL]"
    "beyond Ice Path, in Dragon's Den."
)

ICE_PATH_VETERAN1_TEXT = (
    "Plasma Veteran: Step away from the\n"
    "scanner, Colress! Team Rocket paid[SCROLL]"
    "well for that exact coordinate!"
)

ICE_PATH_COLRESS2_TEXT = (
    "Colress: How tedious. [ROSA],\n"
    "show him why mercenaries make[SCROLL]"
    "poor scientists."
)

ICE_PATH_POST_TEXT = (
    "Plasma Veteran: Curse you both!\n"
    "Executive Proton already sealed[SCROLL]"
    "Blackthorn City ahead of you!"
)

ICE_PATH_COLRESS_OUTRO_TEXT = (
    "Colress: There you have it. Team\n"
    "Rocket's Executive Proton holds[SCROLL]"
    "Blackthorn City past this cavern.[PAGE]"
    "Drive him out, finish Johto's\n"
    "trials, and reach [HILBERT] inside[SCROLL]"
    "Dragon's Den.[PAGE]"
    "I'll take the lower cavern ahead\n"
    "and trace the wave back to Ilex.[SCROLL]"
    "Until then, keep growing stronger."
)

# Step 5: Blackthorn Dragon's Den Elder Gate (z=1055)
DEN_ELDER_NEED_CLAIR_TEXT = (
    "Elder: Dragon's Den opens only to\n"
    "Trainers who have earned Clair's[SCROLL]"
    "Rising Badge and all eight Johto[SCROLL]"
    "Gym Badges.[PAGE]"
    "The quiet visitor waiting inside\n"
    "the shrine asked that you prove[SCROLL]"
    "your new team across Johto first."
)

DEN_ELDER_NEED_RADIO_TEXT = (
    "Elder: You hold all eight Badges,\n"
    "yet word came from Goldenrod City.[PAGE]"
    "Strange signals still echo from\n"
    "the top of Goldenrod Radio Tower.[SCROLL]"
    "Investigate that tower first."
)

DEN_ELDER_NEED_ILEX_TEXT = (
    "Elder: One duty remains before you\n"
    "enter Dragon's Den, young Trainer.[PAGE]"
    "Visit the small wooden shrine deep\n"
    "inside Ilex Forest near Azalea.[SCROLL]"
    "Then return to the shrine here."
)

DEN_ELDER_OPEN_TEXT = (
    "Elder: You have earned every Johto\n"
    "Badge and followed every trail.[PAGE]"
    "The visitor from Unova awaits you\n"
    "inside Dragon's Den. Go on ahead."
)


# Sequence-Break Area Gate Dialogue (<= 34 chars/line, 100% in-universe)
GATE_ROUTE39_BLOCK_TEXT = (
    "Farmer: Whoa there! My Miltank\n"
    "won't budge while Olivine's[SCROLL]"
    "lighthouse stays dark.[PAGE]"
    "Sail across to Cianwood for Chuck,\n"
    "then earn Jasmine's Mineral Badge[SCROLL]"
    "before heading north to Ecruteak!"
)

GATE_VIOLET_WEST_BLOCK_TEXT = (
    "Officer: Hold up! Strange reports\n"
    "were reported back at Burned Tower[SCROLL]"
    "in Ecruteak City.[PAGE]"
    "See Burned Tower and earn Morty's\n"
    "Fog Badge before heading east to[SCROLL]"
    "Violet City."
)

GATE_ROUTE35_BACKDOOR_TEXT = (
    "Officer: The south gate into\n"
    "Goldenrod City is closed while[SCROLL]"
    "rangers check Ilex Forest.[PAGE]"
    "Travel south through Violet City\n"
    "and Azalea Town to visit Ilex[SCROLL]"
    "Forest's shrine first."
)

GATE_ROUTE32_BLOCK_TEXT = (
    "Ranger: Hold up! A red-haired\n"
    "Trainer just stormed up Sprout[SCROLL]"
    "Tower back in Violet City.[PAGE]"
    "Check Sprout Tower and earn\n"
    "Falkner's Zephyr Badge before[SCROLL]"
    "heading south down Route 32!"
)

GATE_ILEX_SOUTH_BLOCK_TEXT = (
    "Officer: Thick saplings block the\n"
    "western trail, and strange men in[SCROLL]"
    "black were just seen in Azalea.[PAGE]"
    "Speak with Kurt and earn Bugsy's\n"
    "Hive Badge for Cut clearance[SCROLL]"
    "before entering Ilex Forest."
)

GATE_ROUTE42_BLOCK_TEXT = (
    "Officer: Route 42 east toward\n"
    "Mahogany Town is sealed off while[SCROLL]"
    "we trace odd radio signals.[PAGE]"
    "Investigate Goldenrod's Radio\n"
    "Tower first. Once that signal is[SCROLL]"
    "tracked, we'll open the east road."
)

GATE_MAHOGANY_EAST_BLOCK_TEXT = (
    "Wait up! Something's stirring up\n"
    "Lake of Rage north of town, and[SCROLL]"
    "the road to Ice Path is iced over.[PAGE]"
    "See Lake of Rage and earn Pryce's\n"
    "Glacier Badge before heading east[SCROLL]"
    "onto Route 44!"
)

# S2-06B: Giant Chasm Cave (z=604) Post-Battle Defeat Cutscene (<= 34 chars/line, ZERO protagonist actions)
CHASM_DEFEAT_GHETSIS_1_TEXT = (
    "Ghetsis: Look at your belt. Six\n"
    "cold Pok\u00e9 Balls, and not a single[SCROLL]"
    "one answers to your name.[PAGE]"
    "Professor Juniper handed you\n"
    "another Trainer's Pok\u00e9dex, and[SCROLL]"
    "Kyurem's surge just sealed it."
)

CHASM_DEFEAT_N_REACT_TEXT = (
    "N: Ghetsis! What did you do to her\n"
    "Pok\u00e9 Balls?! I can't hear a single[SCROLL]"
    "one of her Pok\u00e9mon inside!"
)

CHASM_DEFEAT_TRIAD_TEXT = (
    "Shadow Triad: Every capsule on her\n"
    "belt is sealed, Lord Ghetsis.[SCROLL]"
    "Her PC storage link is locked out[SCROLL]"
    "under the same name as well."
)

CHASM_DEFEAT_GHETSIS_2_TEXT = (
    "Ghetsis: Then we have already won.\n"
    "Leave them both with nothing and[SCROLL]"
    "signal the Plasma Frigate.[PAGE]"
    "Unova's last hope just lost every\n"
    "Pok\u00e9mon she ever raised.[SCROLL]"
    "Stand there in the cold and watch[SCROLL]"
    "Unova fall to Team Plasma."
)

CHASM_DEFEAT_N_AFTER_TEXT = (
    "N: ...That Pok\u00e9dex. The name\n"
    "locked into it belonged to the[SCROLL]"
    "Trainer I met two years ago.[PAGE]"
    "Head back to Aspertia, Rosa. I'll\n"
    "find a way to break this lock.[SCROLL]"
    "I promise you that."
)

ALL_EXPANSION_DIALOGUE: tuple[tuple[str, str], ...] = (
    ("CHASM_DEFEAT_GHETSIS_1_TEXT", CHASM_DEFEAT_GHETSIS_1_TEXT),
    ("CHASM_DEFEAT_N_REACT_TEXT", CHASM_DEFEAT_N_REACT_TEXT),
    ("CHASM_DEFEAT_TRIAD_TEXT", CHASM_DEFEAT_TRIAD_TEXT),
    ("CHASM_DEFEAT_GHETSIS_2_TEXT", CHASM_DEFEAT_GHETSIS_2_TEXT),
    ("CHASM_DEFEAT_N_AFTER_TEXT", CHASM_DEFEAT_N_AFTER_TEXT),
    ("PINWHEEL_PLASMA_INTRO_TEXT", PINWHEEL_PLASMA_INTRO_TEXT),
    ("PINWHEEL_PLASMA_POST_TEXT", PINWHEEL_PLASMA_POST_TEXT),
    ("HILBERT_MOM_ACT3_INTRO_TEXT", HILBERT_MOM_ACT3_INTRO_TEXT),
    ("HILBERT_MOM_ACT3_LIFT_TEXT", HILBERT_MOM_ACT3_LIFT_TEXT),
    ("HILBERT_MOM_ACT3_LIFT_YES_TEXT", HILBERT_MOM_ACT3_LIFT_YES_TEXT),
    ("HILBERT_MOM_ACT3_LIFT_NO_TEXT", HILBERT_MOM_ACT3_LIFT_NO_TEXT),
    ("HILBERT_MOM_ACT3_REPEAT_TEXT", HILBERT_MOM_ACT3_REPEAT_TEXT),
    ("HILBERT_MOM_ACT3_REPEAT_LIFT_TEXT", HILBERT_MOM_ACT3_REPEAT_LIFT_TEXT),
    ("ACCUMULA_ACT3_CALLBACK_TEXT", ACCUMULA_ACT3_CALLBACK_TEXT),
    ("CIANWOOD_COLRESS_TEXT", CIANWOOD_COLRESS_TEXT),
    ("OLIVINE_PLAZA_N_TEXT", OLIVINE_PLAZA_N_TEXT),
    ("VIOLET_N_TEXT", VIOLET_N_TEXT),
    ("AZALEA_SCOUT_LINE1_TEXT", AZALEA_SCOUT_LINE1_TEXT),
    ("AZALEA_DEFECTOR_LINE1_TEXT", AZALEA_DEFECTOR_LINE1_TEXT),
    ("AZALEA_SCOUT_LINE2_TEXT", AZALEA_SCOUT_LINE2_TEXT),
    ("AZALEA_DEFECTOR_BATTLE_TEXT", AZALEA_DEFECTOR_BATTLE_TEXT),
    ("AZALEA_DEFECTOR_POST_TEXT", AZALEA_DEFECTOR_POST_TEXT),
    ("LAKE_OF_RAGE_SILVER1_TEXT", LAKE_OF_RAGE_SILVER1_TEXT),
    ("LAKE_OF_RAGE_N1_TEXT", LAKE_OF_RAGE_N1_TEXT),
    ("LAKE_OF_RAGE_SILVER2_TEXT", LAKE_OF_RAGE_SILVER2_TEXT),
    ("LAKE_OF_RAGE_N2_TEXT", LAKE_OF_RAGE_N2_TEXT),
    ("LAKE_OF_RAGE_SILVER3_TEXT", LAKE_OF_RAGE_SILVER3_TEXT),
    ("LAKE_OF_RAGE_N_AFTER_TEXT", LAKE_OF_RAGE_N_AFTER_TEXT),
    ("ICE_PATH_COLRESS1_TEXT", ICE_PATH_COLRESS1_TEXT),
    ("ICE_PATH_VETERAN1_TEXT", ICE_PATH_VETERAN1_TEXT),
    ("ICE_PATH_COLRESS2_TEXT", ICE_PATH_COLRESS2_TEXT),
    ("ICE_PATH_POST_TEXT", ICE_PATH_POST_TEXT),
    ("ICE_PATH_COLRESS_OUTRO_TEXT", ICE_PATH_COLRESS_OUTRO_TEXT),
    ("DEN_ELDER_NEED_CLAIR_TEXT", DEN_ELDER_NEED_CLAIR_TEXT),
    ("DEN_ELDER_NEED_RADIO_TEXT", DEN_ELDER_NEED_RADIO_TEXT),
    ("DEN_ELDER_NEED_ILEX_TEXT", DEN_ELDER_NEED_ILEX_TEXT),
    ("DEN_ELDER_OPEN_TEXT", DEN_ELDER_OPEN_TEXT),
    ("GATE_ROUTE39_BLOCK_TEXT", GATE_ROUTE39_BLOCK_TEXT),
    ("GATE_VIOLET_WEST_BLOCK_TEXT", GATE_VIOLET_WEST_BLOCK_TEXT),
    ("GATE_ROUTE35_BACKDOOR_TEXT", GATE_ROUTE35_BACKDOOR_TEXT),
    ("GATE_ROUTE32_BLOCK_TEXT", GATE_ROUTE32_BLOCK_TEXT),
    ("GATE_ILEX_SOUTH_BLOCK_TEXT", GATE_ILEX_SOUTH_BLOCK_TEXT),
    ("GATE_ROUTE42_BLOCK_TEXT", GATE_ROUTE42_BLOCK_TEXT),
    ("GATE_MAHOGANY_EAST_BLOCK_TEXT", GATE_MAHOGANY_EAST_BLOCK_TEXT),
)


# ---------------------------------------------------------------------------
# Patch Builders
# ---------------------------------------------------------------------------


def patch_skyarrow_gate_unlock(vol2_scripts: list[bytes]) -> dict:
    """Ensure Castelia Skyarrow Gate (`z=252`) clears blocker `0x0329` during Act III."""
    def _init_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "done")
        sb.flag_set(FLAG_SKYARROW_GATE_OPEN)
        sb.label("done")
        sb.halt()

    vol2_scripts[SKYARROW_GATE_SCR], init_entry, init_off = append_script_entry(
        vol2_scripts[SKYARROW_GATE_SCR],
        _init_body,
    )
    # Type 2 zone-load init table: (type=2, script_entry), terminated by (0, 0).
    vol2_scripts[SKYARROW_GATE_INIT] = struct.pack("<HHHH", 2, init_entry, 0, 0)
    return {"zone": ZONE_SKYARROW_GATE_W, "init_entry": init_entry, "offset": f"0x{init_off:04X}"}


def patch_pinwheel_plasma_ambush(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """S3-02A: Pinwheel Forest Outer (`z=154`) Neo Plasma Stragglers ambush (`tid=1272`, Lv. 12)."""
    vol2_texts[PINWHEEL_OUTER_TXT], (m_intro, m_post) = _append_texts(
        vol2_texts[PINWHEEL_OUTER_TXT],
        (PINWHEEL_PLASMA_INTRO_TEXT, PINWHEEL_PLASMA_POST_TEXT),
    )

    def _init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(VOL3_FLAG_HIDE_PINWHEEL_PLASMA)
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_ACT3_OPENING_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_PINWHEEL_PLASMA_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(VOL3_FLAG_HIDE_PINWHEEL_PLASMA)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[PINWHEEL_OUTER_SCR], init_off = wrap_script_entry(
        vol2_scripts[PINWHEEL_OUTER_SCR],
        PINWHEEL_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(VOL3_FLAG_PINWHEEL_PLASMA_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.bgm_push(BGM_BW2_PLASMA)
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
        sb.flag_set(VOL3_FLAG_PINWHEEL_PLASMA_DONE)
        sb.flag_set(VOL3_FLAG_HIDE_PINWHEEL_PLASMA)
        sb.camera_release(16)
        sb.bgm_pop(20, 20)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("lose")
        sb.camera_release(8)
        sb.bgm_pop(12, 12)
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
            flag=VOL3_FLAG_HIDE_PINWHEEL_PLASMA,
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
            flag=VOL3_FLAG_HIDE_PINWHEEL_PLASMA,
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
            work_id=VOL3_WORK_CAMPAIGN_STAGE,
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
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(VOL3_FLAG_HILBERT_MOM_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.work_set_const(0x407D, 1)
        sb.bgm_push(BGM_BW1_EMOTION)
        sb.stage_player(5, 8, DIR_UP, speed=8, axis=0)
        sb.camera_take_control()
        sb.camera_pan(5.5, 6.8, y_fx=0, frames=18, distance=SHOT_CLOSEUP)
        sb.actor_move(0, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1), walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 2), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.actor_msg(m_intro, 0)
        sb.last_key_wait()
        sb.actor_msg_close()
        _emit_heal_sequence(sb)
        sb.flag_set(VOL3_FLAG_HILBERT_MOM_SEEN)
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
        sb.bgm_pop(20, 20)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("take_lift")
        sb.actor_msg(m_yes, 0)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.bgm_pop(12, 12)
        # Drop cleanly inside Castelia's Skyarrow Gatehouse (flat grid, 4 steps from Castelia Pier)
        sb.map_change_warp(ZONE_SKYARROW_GATE_W, 6, 9, DIR_LEFT)
        sb.finish_all()
        sb.actors_unpause()
        sb.label("exit")
        sb.halt()

    vol2_scripts[HILBERT_HOUSE_SCR], trg_entry, trg_off = append_script_entry(
        vol2_scripts[HILBERT_HOUSE_SCR],
        _mom_scene_body,
    )

    def _mom_talk_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "vanilla")
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.flag_get(VOL3_FLAG_HILBERT_MOM_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "repeat_visit")
        sb.parent_actor_msg(m_intro)
        sb.last_key_wait()
        sb.actor_msg_close()
        _emit_heal_sequence(sb)
        sb.flag_set(VOL3_FLAG_HILBERT_MOM_SEEN)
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
        sb.map_change_warp(ZONE_SKYARROW_GATE_W, 6, 9, DIR_LEFT)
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
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "vanilla_entry")
        sb.flag_get(VOL3_FLAG_HILBERT_MOM_SEEN, 0x8010)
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
            work_id=VOL3_WORK_CAMPAIGN_STAGE,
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
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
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
    """S3-04A: Cianwood Beach (`z=1079`) Colress sea-surge telemetry & Plasma-Rocket warning."""
    vol2_texts[CIANWOOD_TXT], (m_col,) = _append_texts(vol2_texts[CIANWOOD_TXT], (CIANWOOD_COLRESS_TEXT,))

    def _init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(VOL3_FLAG_HIDE_CIANWOOD_COLRESS)
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_N_SEEN_OLIVINE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_CIANWOOD_COLRESS_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(VOL3_FLAG_HIDE_CIANWOOD_COLRESS)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[CIANWOOD_SCR], init_off = wrap_script_entry(
        vol2_scripts[CIANWOOD_SCR],
        CIANWOOD_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(VOL3_FLAG_CIANWOOD_COLRESS_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.bgm_push(BGM_BW2_PLASMA)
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
        sb.flag_set(VOL3_FLAG_CIANWOOD_COLRESS_SEEN)
        sb.flag_set(VOL3_FLAG_HIDE_CIANWOOD_COLRESS)
        sb.camera_release(16)
        sb.bgm_pop(20, 20)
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
            flag=VOL3_FLAG_HIDE_CIANWOOD_COLRESS,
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
            work_id=VOL3_WORK_CAMPAIGN_STAGE,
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
    """S3-04B: Olivine City Plaza (`z=1024`) N check-in after Chuck (Storm Badge `0x3F66`)."""
    vol2_texts[OLIVINE_TXT], (m_n,) = _append_texts(vol2_texts[OLIVINE_TXT], (OLIVINE_PLAZA_N_TEXT,))

    def _init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(VOL3_FLAG_HIDE_OLIVINE_PLAZA_N)
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_N_SEEN_OLIVINE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(FLAG_BADGE_STORM, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_OLIVINE_PLAZA_N_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(VOL3_FLAG_HIDE_OLIVINE_PLAZA_N)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[OLIVINE_SCR], init_off = wrap_script_entry(
        vol2_scripts[OLIVINE_SCR],
        OLIVINE_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(FLAG_BADGE_STORM, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(VOL3_FLAG_N_SEEN_OLIVINE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(VOL3_FLAG_OLIVINE_PLAZA_N_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.bgm_push(BGM_BW1_N_EVENT)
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
        sb.flag_set(VOL3_FLAG_OLIVINE_PLAZA_N_SEEN)
        sb.flag_set(VOL3_FLAG_HIDE_OLIVINE_PLAZA_N)
        sb.camera_release(16)
        sb.bgm_pop(20, 20)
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
            flag=VOL3_FLAG_HIDE_OLIVINE_PLAZA_N,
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
            work_id=VOL3_WORK_CAMPAIGN_STAGE,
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
    """S3-05B: Violet City (`z=1034`) N warning outside Sprout Tower."""
    vol2_texts[VIOLET_TXT], (m_n,) = _append_texts(vol2_texts[VIOLET_TXT], (VIOLET_N_TEXT,))

    def _init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.flag_set(VOL3_FLAG_HIDE_VIOLET_N)
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_N_SEEN_BT, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(FLAG_BADGE_FOG, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_VIOLET_N_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(VOL3_FLAG_HIDE_VIOLET_N)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[VIOLET_SCR], init_off = wrap_script_entry(
        vol2_scripts[VIOLET_SCR],
        VIOLET_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(VOL3_FLAG_VIOLET_N_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.bgm_push(BGM_BW1_N_EVENT)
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
        sb.flag_set(VOL3_FLAG_VIOLET_N_SEEN)
        sb.flag_set(VOL3_FLAG_HIDE_VIOLET_N)
        sb.camera_release(16)
        sb.bgm_pop(20, 20)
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
            flag=VOL3_FLAG_HIDE_VIOLET_N,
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
            work_id=VOL3_WORK_CAMPAIGN_STAGE,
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
    """S3-05C: Azalea Town (`z=1038`) Neo Plasma Defector x Rocket Scout handoff (`tid=1273`, Lv. 42)."""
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
        sb.flag_set(VOL3_FLAG_HIDE_AZALEA_HANDOFF)
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_SILVER_SPROUT_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(FLAG_BADGE_ZEPHYR, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_AZALEA_HANDOFF_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(VOL3_FLAG_HIDE_AZALEA_HANDOFF)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[AZALEA_SCR], init_off = wrap_script_entry(
        vol2_scripts[AZALEA_SCR],
        AZALEA_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(VOL3_FLAG_AZALEA_HANDOFF_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.bgm_push(BGM_BW2_PLASMA)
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
        sb.flag_set(VOL3_FLAG_AZALEA_HANDOFF_DONE)
        sb.flag_set(VOL3_FLAG_HIDE_AZALEA_HANDOFF)
        sb.camera_release(16)
        sb.bgm_pop(20, 20)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("lose")
        sb.camera_release(8)
        sb.bgm_pop(12, 12)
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
            flag=VOL3_FLAG_HIDE_AZALEA_HANDOFF,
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
            flag=VOL3_FLAG_HIDE_AZALEA_HANDOFF,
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
            work_id=VOL3_WORK_CAMPAIGN_STAGE,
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
        sb.flag_set(VOL3_FLAG_HIDE_LAKE_OF_RAGE_SCENE)
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_N_SEEN_RADIO, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_LAKE_OF_RAGE_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(VOL3_FLAG_HIDE_LAKE_OF_RAGE_SCENE)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[LAKE_OF_RAGE_SCR], init_off = wrap_script_entry(
        vol2_scripts[LAKE_OF_RAGE_SCR],
        LAKE_OF_RAGE_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(VOL3_FLAG_LAKE_OF_RAGE_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.bgm_push(BGM_BW2_RIVAL_HUGH)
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
        sb.bgm_pop(12, 12)
        sb.bgm_push(BGM_BW1_N_EVENT)
        sb.actor_move(LAKE_OF_RAGE_N_UID, (face_cmd(DIR_DOWN), walk_cmd(DIR_RIGHT, 1), walk_cmd(DIR_DOWN, 1), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.actor_msg(m_after, LAKE_OF_RAGE_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(LAKE_OF_RAGE_N_UID, (walk_cmd(DIR_LEFT, 2), walk_cmd(DIR_DOWN, 10)))
        sb.actor_move_wait()
        sb.actor_delete(LAKE_OF_RAGE_N_UID)
        sb.flag_set(VOL3_FLAG_LAKE_OF_RAGE_SEEN)
        sb.flag_set(VOL3_FLAG_HIDE_LAKE_OF_RAGE_SCENE)
        sb.camera_release(16)
        sb.bgm_pop(20, 20)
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
            flag=VOL3_FLAG_HIDE_LAKE_OF_RAGE_SCENE,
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
            flag=VOL3_FLAG_HIDE_LAKE_OF_RAGE_SCENE,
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
            work_id=VOL3_WORK_CAMPAIGN_STAGE,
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
    """S3-06C: Ice Path 1F (`z=1238`) Colress + Neo Plasma Veteran ambush (`tid=1274`, Lv. 55)."""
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
        sb.flag_set(VOL3_FLAG_HIDE_ICE_PATH_SCENE)
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_LAKE_OF_RAGE_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(FLAG_BADGE_GLACIER, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(VOL3_FLAG_ICE_PATH_AMBUSH_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "orig")
        sb.flag_reset(VOL3_FLAG_HIDE_ICE_PATH_SCENE)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[ICE_PATH_SCR], init_off = wrap_script_entry(
        vol2_scripts[ICE_PATH_SCR],
        ICE_PATH_INIT_ENTRY,
        _init_wrap,
    )

    def _scene_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "exit")
        sb.flag_get(VOL3_FLAG_ICE_PATH_AMBUSH_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "exit")
        sb.actors_pause()
        sb.bgm_push(BGM_BW2_PLASMA)
        sb.stage_player(11, 56, DIR_UP, speed=8, axis=0)
        sb.camera_take_control()
        sb.camera_pan(11.5, 55.2, y_fx=0, frames=18, distance=SHOT_CLOSEUP)
        sb.actor_move(ICE_PATH_COLRESS_UID, (face_cmd(DIR_DOWN),))
        sb.actor_move(ICE_PATH_VETERAN_UID, ((MOV_EXMARK, 1), (MOV_WAIT_8F, 1), face_cmd(DIR_DOWN)))
        sb.actor_move_wait()
        sb.actor_msg(m_c1, ICE_PATH_COLRESS_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_move(ICE_PATH_VETERAN_UID, (face_cmd(DIR_DOWN, step_in_place=True),))
        sb.actor_move_wait()
        sb.actor_msg(m_v1, ICE_PATH_VETERAN_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.actor_msg(m_c2, ICE_PATH_COLRESS_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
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
        sb.flag_set(VOL3_FLAG_ICE_PATH_AMBUSH_DONE)
        sb.flag_set(VOL3_FLAG_HIDE_ICE_PATH_SCENE)
        sb.camera_release(16)
        sb.bgm_pop(20, 20)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("lose")
        sb.camera_release(8)
        sb.bgm_pop(12, 12)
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
            flag=VOL3_FLAG_HIDE_ICE_PATH_SCENE,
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
            flag=VOL3_FLAG_HIDE_ICE_PATH_SCENE,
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
            work_id=VOL3_WORK_CAMPAIGN_STAGE,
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

    - While Proton has not been defeated (`0x3E38 == 0`), existing Rocket Grunt `uid=6`
      (`flag=0x3FB6`) blocks `(96, 37)`.
    - After Proton is defeated (`0x3E38 == 1`), `uid=6` disappears (`0x3FB6 = 1`) and
      Blackthorn Dragon Elder `uid=12` (`flag=VOL3_FLAG_HIDE_DEN_ELDER`) guards `(96, 37)`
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
        sb.flag_get(VOL3_FLAG_N_SEEN_RADIO, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "need_radio")
        sb.flag_get(VOL3_FLAG_ILEX_CELEBI_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "need_ilex")
        sb.parent_actor_msg(m_open)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.flag_set(VOL3_FLAG_HIDE_DEN_ELDER)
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
        sb.flag_set(VOL3_FLAG_HIDE_DEN_ELDER)
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        # Before Proton is beaten, keep Rocket Grunt uid=6 (`0x3FB6 = 0`) blocking the cave
        sb.flag_get(VOL3_FLAG_BLACKTHORN_PATROL_DONE, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "keep_rocket_block")
        # Proton beaten: clear Rocket Grunt, check if all 8 Badges + Radio + Ilex are complete
        sb.flag_set(FLAG_BLACKTHORN_DEN_ROCKET)
        for bf in JOHTO_BADGE_FLAGS:
            sb.flag_get(bf, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "show_elder")
        sb.flag_get(VOL3_FLAG_N_SEEN_RADIO, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "show_elder")
        sb.flag_get(VOL3_FLAG_ILEX_CELEBI_SEEN, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "show_elder")
        sb.jump("orig")
        sb.label("keep_rocket_block")
        sb.flag_reset(FLAG_BLACKTHORN_DEN_ROCKET)
        sb.jump("orig")
        sb.label("show_elder")
        sb.flag_reset(VOL3_FLAG_HIDE_DEN_ELDER)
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
            flag=VOL3_FLAG_HIDE_DEN_ELDER,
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
) -> dict:
    """Install a clean Act III-only sequence-break turnback trigger (100% dormant in Act II & Stage 4+)."""
    vol2_texts[txt_id], (msg_id,) = _append_texts(vol2_texts[txt_id], (msg_text,))

    def _gate_body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "allow")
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
    vol2_entities[ent_id] = append_trigger_to_entity_table(
        vol2_entities[ent_id],
        make_trigger_record(
            scr_id=gate_entry,
            expected_val=STAGE_ACT3_JOHTO,
            work_id=VOL3_WORK_CAMPAIGN_STAGE,
            x=trg_x,
            z=trg_z,
            width=trg_w,
            height=trg_h,
            y_px=y_px,
        ),
    )
    return {"zone": zone_id, "entry": gate_entry, "offset": f"0x{gate_off:04X}", "required_flags": [hex(f) for f in required_flags]}


def patch_johto_area_gates(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Seal all 6 Johto walking sequence-break chokepoints during Act III (`stage == 3` only)."""
    # 1. Route 39 -> Route 38 (`z=1046`): keep existing Miltank/Farmer blocker (`0x3F61`) until Chuck + Jasmine!
    vol2_texts[ROUTE_39_TXT], (m_r39,) = _append_texts(vol2_texts[ROUTE_39_TXT], (GATE_ROUTE39_BLOCK_TEXT,))

    def _r39_init_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_NE, "orig")
        sb.flag_get(FLAG_BADGE_STORM, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "keep_block")
        sb.flag_get(FLAG_BADGE_MINERAL, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "keep_block")
        sb.flag_set(FLAG_ROUTE39_MILTANK_CLEAR)
        sb.jump("orig")
        sb.label("keep_block")
        sb.flag_reset(FLAG_ROUTE39_MILTANK_CLEAR)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[ROUTE_39_SCR], r39_init_off = wrap_script_entry(
        vol2_scripts[ROUTE_39_SCR],
        ROUTE_39_INIT_ENTRY,
        _r39_init_wrap,
    )

    def _r39_talk_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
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
            required_flags=(VOL3_FLAG_N_SEEN_BT, FLAG_BADGE_FOG),
            trg_x=13, trg_z=4, trg_w=1, trg_h=3, push_dir=DIR_LEFT, speaker_uid=0,
        ),
        "route35_gate_backdoor_to_goldenrod": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_ROUTE_35_GATE, scr_id=ROUTE_35_GATE_SCR, txt_id=ROUTE_35_GATE_TXT, ent_id=ROUTE_35_GATE_ENT,
            msg_text=GATE_ROUTE35_BACKDOOR_TEXT,
            required_flags=(VOL3_FLAG_ILEX_CELEBI_SEEN,),
            trg_x=4, trg_z=12, trg_w=3, trg_h=1, push_dir=DIR_UP, speaker_uid=0,
        ),
        "route32_violet_to_azalea": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_ROUTE_32, scr_id=ROUTE_32_SCR, txt_id=ROUTE_32_TXT, ent_id=ROUTE_32_ENT,
            msg_text=GATE_ROUTE32_BLOCK_TEXT,
            required_flags=(VOL3_FLAG_SILVER_SPROUT_DONE, FLAG_BADGE_ZEPHYR),
            trg_x=59, trg_z=113, trg_w=2, trg_h=1, push_dir=DIR_UP, speaker_uid=9, y_px=32,
        ),
        "ilex_south_gate_azalea_to_ilex": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_ILEX_GATE_S, scr_id=ILEX_GATE_S_SCR, txt_id=ILEX_GATE_S_TXT, ent_id=ILEX_GATE_S_ENT,
            msg_text=GATE_ILEX_SOUTH_BLOCK_TEXT,
            required_flags=(VOL3_FLAG_AZALEA_HANDOFF_DONE, VOL3_FLAG_KURT_LORE_HEARD, FLAG_BADGE_HIVE),
            trg_x=2, trg_z=4, trg_w=1, trg_h=3, push_dir=DIR_RIGHT, speaker_uid=0,
        ),
        "route42_gate_ecruteak_to_mahogany": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_ROUTE_42_GATE, scr_id=ROUTE_42_GATE_SCR, txt_id=ROUTE_42_GATE_TXT, ent_id=ROUTE_42_GATE_ENT,
            msg_text=GATE_ROUTE42_BLOCK_TEXT,
            required_flags=(VOL3_FLAG_N_SEEN_RADIO,),
            trg_x=13, trg_z=4, trg_w=1, trg_h=3, push_dir=DIR_LEFT, speaker_uid=0,
        ),
        "mahogany_east_to_route44_icepath": _install_pushback_gate(
            vol2_scripts, vol2_texts, vol2_entities,
            zone_id=ZONE_MAHOGANY_TOWN, scr_id=MAHOGANY_SCR, txt_id=MAHOGANY_TXT, ent_id=MAHOGANY_ENT,
            msg_text=GATE_MAHOGANY_EAST_BLOCK_TEXT,
            required_flags=(VOL3_FLAG_LAKE_OF_RAGE_SEEN, FLAG_BADGE_GLACIER),
            trg_x=156, trg_z=48, trg_w=1, trg_h=2, push_dir=DIR_LEFT, speaker_uid=0, y_px=48,
        ),
    }


def patch_vol3_cameo_and_static_curation(
    vol2_scripts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """Vol. III-only cameo postgame gates (Diantha, Lyra) and Act III Johto static level scaling.

    Leaves data/vol2/ untouched:
      - Village Bridge Diantha (z=350, ent=519, uid=18) receives hide flag 0x3E55 (Postgame-only).
      - Ilex Forest Lyra (scr=1523 entry 31) and Route 34 Lyra (scr=1483 entry 17) gate on stage >= 6.
      - Grounded Act III Johto world statics scale to fit Act III's Lv 24..59 Johto curve:
        Sudowoodo Lv 34, Union Cave Lapras Lv 44, Rocket HQ Electrodes/Traps Lv 48, Red Gyarados Lv 52.
    """
    # 1. Assign permanently suppressed hide flag 0x3E60 to Village Bridge Diantha (z=350, ent=519, uid=18)
    diantha_ent_idx = 519
    eb = bytearray(vol2_entities[diantha_ent_idx])
    _sz, furn, npc_cnt, _warp, _trig = struct.unpack_from("<IBBBB", eb, 0)
    npc_base = 8 + furn * 20
    diantha_patched = False
    for i in range(npc_cnt):
        off = npc_base + i * 36
        uid, obj_id = struct.unpack_from("<HH", eb, off)
        if uid == 18 and obj_id == 8601:
            struct.pack_into("<H", eb, off + 8, 0x3E60)
            diantha_patched = True
            break
    if not diantha_patched:
        raise ValueError("Village Bridge Diantha NPC (ent=519, uid=18, obj=8601) not found")
    vol2_entities[diantha_ent_idx] = bytes(eb)

    # 2. Gate native Johto local Lyra (Ilex Forest scr=1523:31, Route 34 scr=1483:17) to Postgame (stage >= 6)
    def _postgame_only_wrap(sb: SiegeScriptBuilder, old_off: int) -> None:
        sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_TRUE_ENDING)
        sb.jump_if(CMP_LT, "hide_until_postgame")
        sb.jump_abs(old_off)
        sb.label("hide_until_postgame")
        sb.halt()

    vol2_scripts[1523], lyra_ilex_off = wrap_script_entry(vol2_scripts[1523], 31, _postgame_only_wrap)
    vol2_scripts[1483], lyra_r34_off = wrap_script_entry(vol2_scripts[1483], 17, _postgame_only_wrap)

    # 2b. Permanently disable out-of-lore cameo events in Vol. III:
    #   - Bell Tower Hilbert/Hilda clones (z=1216, scr=1715 entry 4; conflicts with co-protagonist Hilbert!)
    #   - Johto Team Flare / Lysandre (z=1194, scr=1671 entries 3 & 10)
    #   - P2 Lab Solgaleo gift (z=239, scr=478 entry 12; P2 Lab belongs to Genesect!)
    def _disable_event_wrap(sb: SiegeScriptBuilder, _old_off: int) -> None:
        sb.halt()

    vol2_scripts[1715], _ = wrap_script_entry(vol2_scripts[1715], 4, _disable_event_wrap)
    vol2_scripts[1671], _ = wrap_script_entry(vol2_scripts[1671], 3, _disable_event_wrap)
    vol2_scripts[1671], _ = wrap_script_entry(vol2_scripts[1671], 10, _disable_event_wrap)
    vol2_scripts[478], _ = wrap_script_entry(vol2_scripts[478], 12, _disable_event_wrap)

    # 3. Scale Act III grounded Johto world statics (verified byte-exact opcode 372 <op, species, level>)
    johto_static_scales: tuple[tuple[int, int, int, int, int], ...] = (
        (1367, 238, 185, 70, 34),   # Route 36 Sudowoodo -> Lv 34
        (1513, 154, 131, 70, 44),   # Union Cave Lapras -> Lv 44
        (1603, 785, 101, 70, 48),   # Rocket HQ Electrode #1 -> Lv 48
        (1603, 908, 101, 70, 48),   # Rocket HQ Electrode #2 -> Lv 48
        (1603, 1031, 101, 70, 48),  # Rocket HQ Electrode #3 -> Lv 48
        (1389, 293, 130, 74, 52),   # Lake of Rage Red Gyarados -> Lv 52
        # Rocket HQ B1F Trap Floor (16 traps -> Lv 48)
        (1601, 3864, 110, 70, 48),
        (1601, 3954, 101, 70, 48),
        (1601, 4044, 76, 70, 48),
        (1601, 4134, 101, 70, 48),
        (1601, 4224, 76, 70, 48),
        (1601, 4314, 101, 70, 48),
        (1601, 4404, 101, 70, 48),
        (1601, 4494, 110, 70, 48),
        (1601, 4584, 110, 70, 48),
        (1601, 4674, 76, 70, 48),
        (1601, 4764, 76, 70, 48),
        (1601, 4854, 110, 70, 48),
        (1601, 4944, 101, 70, 48),
        (1601, 5034, 101, 70, 48),
        (1601, 5124, 110, 70, 48),
        (1601, 5214, 76, 70, 48),
    )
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

    return {
        "diantha_suppressed_flag": "0x3E60",
        "lyra_ilex_offset": f"0x{lyra_ilex_off:04X}",
        "lyra_route34_offset": f"0x{lyra_r34_off:04X}",
        "johto_statics_scaled": scaled_count,
    }


ZONE_GIANT_CHASM_CAVE = 604
GIANT_CHASM_SCR = 1208
GIANT_CHASM_TXT = 294
GIANT_CHASM_ENT = 285
GIANT_CHASM_INIT_ENTRY = 1
VOL3_FLAG_HIDE_CHASM_DEFEAT_CAST = 0x3E61
VOL3_FLAG_CHASM_DEFEAT_ACTIVE = 0x3E62
CHASM_VANILLA_GHETSIS_UID = 0
CHASM_VANILLA_N_UID = 4
CHASM_DEFEAT_TRIAD_L_UID = 12
CHASM_DEFEAT_TRIAD_R_UID = 13
OBJ_SHADOW_TRIAD = 182   # 0xB6 Shadow Triad (Opelucid / Plasma Frigate)


def patch_giant_chasm_defeat_scene(
    vol2_scripts: list[bytes],
    vol2_texts: list[bytes],
    vol2_entities: list[bytes],
) -> dict:
    """S2-06B: Giant Chasm Cave (`z=604`) post-battle defeat cutscene after Ghetsis's mid-battle lockout.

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
        sb.flag_set(VOL3_FLAG_HIDE_CHASM_DEFEAT_CAST)
        sb.label("orig")
        sb.jump_abs(old_off)

    vol2_scripts[GIANT_CHASM_SCR], init_off = wrap_script_entry(
        vol2_scripts[GIANT_CHASM_SCR],
        GIANT_CHASM_INIT_ENTRY,
        _init_wrap,
    )

    def _defeat_scene_body(sb: SiegeScriptBuilder) -> None:
        sb.actors_pause()
        sb.bgm_push(BGM_BW2_GHETSIS)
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
        sb.flag_reset(VOL3_FLAG_HIDE_CHASM_DEFEAT_CAST)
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
        sb.flag_set(VOL3_FLAG_HIDE_CHASM_DEFEAT_CAST)
        # Beat 6: Music fades out; N steps from (16, 17) straight UP 1 to (16, 16) facing LEFT at Rosa (15, 16)
        sb.bgm_pop(25, 25)
        sb.actor_move(CHASM_VANILLA_N_UID, (walk_cmd(DIR_UP, 1), face_cmd(DIR_LEFT)))
        sb.actor_move_wait()
        sb.actor_msg(m_n2, CHASM_VANILLA_N_UID)
        sb.last_key_wait()
        sb.actor_msg_close()
        # Linger in quiet chill; keep camera locked (zero snap!) while C vol3_fracture_exit_callback fades to black
        sb.sleep(30)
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
            flag=VOL3_FLAG_HIDE_CHASM_DEFEAT_CAST,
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
            flag=VOL3_FLAG_HIDE_CHASM_DEFEAT_CAST,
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


def apply_vol3_act3_expansion(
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
        "cameo_and_static_curation": patch_vol3_cameo_and_static_curation(vol2_scripts, vol2_entities),
        "s2_06b_giant_chasm_defeat": patch_giant_chasm_defeat_scene(vol2_scripts, vol2_texts, vol2_entities),
        "skyarrow_gate": patch_skyarrow_gate_unlock(vol2_scripts),
        "s3_02a_pinwheel_plasma": patch_pinwheel_plasma_ambush(vol2_scripts, vol2_texts, vol2_entities),
        "s3_02b_hilbert_mom": patch_hilbert_mom_prologue(vol2_scripts, vol2_texts, vol2_entities),
        "accumula_callback": patch_accumula_act3_callback(vol2_scripts, vol2_texts),
        "s3_04a_cianwood_colress": patch_cianwood_colress_scene(vol2_scripts, vol2_texts, vol2_entities),
        "s3_04b_olivine_plaza_n": patch_olivine_plaza_n_scene(vol2_scripts, vol2_texts, vol2_entities),
        "s3_05b_violet_n": patch_violet_n_scene(vol2_scripts, vol2_texts, vol2_entities),
        "s3_05c_azalea_handoff": patch_azalea_plasma_rocket_handoff(vol2_scripts, vol2_texts, vol2_entities),
        "s3_06b_lake_of_rage": patch_lake_of_rage_n_silver_scene(vol2_scripts, vol2_texts, vol2_entities),
        "s3_06c_ice_path_colress": patch_ice_path_colress_ambush(vol2_scripts, vol2_texts, vol2_entities),
        "blackthorn_den_gate": patch_blackthorn_dragons_den_gate(vol2_scripts, vol2_texts, vol2_entities),
        "johto_area_gates": patch_johto_area_gates(vol2_scripts, vol2_texts, vol2_entities),
    }
