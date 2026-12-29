#!/usr/bin/env python3
"""Act III after the siege: the Dance Theater, Ho-Oh, the road to Kanto and the way back from it.

Everything here is keyed on the story chapter in `UNWRITTEN_WORK_ACT3_CHAPTER`. The new zones
reuse Unova interiors with their own scripts, text, actors and place names, in the ID range that stays
free between Johto's last zone and Act I's first one.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct
from typing import Callable, Iterable, NamedTuple

from tools.story.cinematic_director import (
    BGM_ANCIENT,
    BGM_BELLCHIME,
    BGM_BELL_TOWER,
    BGM_COLD_STORAGE,
    BGM_EPILOGUE,
    BGM_GIOVANNI,
    BGM_HG_GYM,
    BGM_HG_RADIO_TAKEOVER,
    BGM_HG_SILVER_ALLY,
    BGM_JOHTO_GYM,
    BGM_KIMONO_DANCE,
    BGM_LEADERS_UNITE,
    BGM_N,
    BGM_ROCKET,
    BGM_SHADOW_TRIAD,
    BGM_SNOW,
    BGM_TROUBLE,
    MOV_MUSIC_NOTE,
    OP_FADE_IN_WHITE_Q,
    OP_FADE_OUT_WHITE_Q,
    OP_FADE_WAIT,
    SHOT_STANDARD,
    SHOT_WIDE,
    SPECIES_CELEBI,
    face_cmd,
    hop_in_place_cmd,
    recoil_cmd,
    walk_cmd,
)
from tools.unwritten.story_act3_expansion import (
    GIANT_CHASM_ENT,
    GIANT_CHASM_SCR,
    GIANT_CHASM_TXT,
    ZONE_GIANT_CHASM_CAVE,
    _emit_heal_sequence,
)
from tools.unwritten.story_dialogue import load_all_scene_strings
from tools.unwritten.story_johto_siege import (
    ACTOR_UID_PLAYER,
    OBJ_GIOVANNI,
    OBJ_PROTON,
    OBJ_ROCKET_GRUNT,
    OBJ_SHADOW_TRIAD,
    OBJ_SILVER,
    SE_BALLS_OFF,
    SiegeScriptBuilder,
    PatrolExit,
    _build_street_rocket_battle,
    runs_along,
    append_script_entry,
    wrap_script_entry,
)
from tools.unwritten.story_scripts import (
    ACTION_ESCAPE_BEGIN,
    ACTION_ESCAPE_JOIN,
    ACTION_STEP_ASHORE,
    ACTION_WALK_THROUGH,
    CHAPTER_ESCAPE,
    CHAPTER_HO_OH,
    CHAPTER_JOINED,
    CHAPTER_KANTO,
    CHAPTER_KIDNAPPED,
    CHAPTER_SAFFRON,
    CHAPTER_SILPH_DONE,
    CMP_EQ,
    CMP_GE,
    CMP_LT,
    CMP_NE,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
    MOV_ELLIPSIS,
    MOV_EXMARK,
    MOV_WAIT_8F,
    MOV_WAIT_16F,
    MSGFILE_SCRIPT,
    OBJ_CELEBI,
    OBJ_COLRESS,
    OBJ_HILBERT,
    OBJ_N,
    OBJ_WEAVILE,
    OP_ACTOR_MSG,
    OP_CALL,
    SPECIES_HO_OH,
    STAGE_ACT3_HILBERT_FOUND,
    STAGE_ACT3_JOHTO,
    STAGE_TRUE_ENDING,
    UNWRITTEN_WORK_ACT3_CHAPTER,
    UNWRITTEN_WORK_CAMPAIGN_STAGE,
    UNWRITTEN_WORK_STORY_ACTION,
    _align4,
    _append_texts,
    _validate_gen5_line_budget,
    append_npc_to_entity_table,
    append_trigger_to_entity_table,
    build_entity_table,
    make_npc_record,
    make_trigger_record,
    parse_entity_table,
)

ZONE_STRUCT = struct.Struct("<BBHHHHH4HHHHHHHHHiii")
ZONE_ENABLE_ESCAPE_ROPE = 1 << 12  # header field 16; Dig reads it too
Body = Callable[[SiegeScriptBuilder], None]

# --- New zones: 1268..1279, entities 881.., scripts 1819.., text 941.. are free in Vol. II ---
ZONE_SHELTER = 1268
ZONE_CELLS = 1269
ZONE_PLANT = 1270
ZONE_SILPH = 1271
ZONE_SILPH_PAST = 1272
ZONE_ROUTE_10 = 1716
ZONE_ROUTE_22 = 1725
ZONE_VIRIDIAN = 1729
ZONE_SAFFRON_CITY = 1737
ZONE_SAFFRON_STATION = 1781
FLAG_KANTO_MAP = 0x3ECA
FIRST_NEW_ZONE = ZONE_SHELTER
FIRST_NEW_ENTITY = 881
FIRST_NEW_SCRIPT = 1819
FIRST_NEW_TEXT = 941
# --- Johto zones this chapter stages scenes in: (scripts, text, entities) ---
ZONE_THEATER, THEATER = 1100, (1483, 773, 713)
ZONE_ROOF, ROOF = 1216, (1715, 889, 829)
ZONE_ROUTE_45 = 1168
ZONE_ROUTE_29 = 1027
ZONE_NEW_BARK, NEW_BARK = 1028, (1339, 701, 641)
ZONE_ELM_LAB, ELM_LAB = 1185, (1653, 858, 798)
ZONE_TOHJO, TOHJO = 1218, (1719, 891, 831)
ZONE_GATE, GATE = 1206, (1695, 879, 819)
ZONE_STATION, STATION = 1144, (1571, 817, 757)
ZONE_ECRUTEAK = 1044
MISTRALTON = (214, 112, 107)  # Act I's files, from Pokémon Black
CHARGESTONE_SCR, CHARGESTONE_TXT, CHARGESTONE_DELIVERED_OFF = 390, 203, 0x025E
MISTRALTON_COLRESS_UID = 40

# --- Story flags (0x3E64..0x3E7F were unused) ---
FLAG_CHASE_RT45_DONE = 0x3E64
FLAG_CHASE_RT29_DONE = 0x3E65
FLAG_NEW_BARK_DONE = 0x3E66
FLAG_TOHJO_DONE = 0x3E67
FLAG_SHELTER_INTRO = 0x3E68
FLAG_ESCAPE_WOKE = 0x3E69
FLAG_ESCAPE_GUARD_DONE = 0x3E6A
FLAG_JOIN_SEEN = 0x3E6B
FLAG_SILPH_GRUNT_DONE = 0x3E6C
FLAG_SILPH_DOOR_OPEN = 0x3E6D
FLAG_TRAIN_SEEN = 0x3E6E
FLAG_ROOF_GRUNT_DONE = 0x3E6F
FLAG_THEATER_GIRLS = (0x3E70, 0x3E71, 0x3E72, 0x3E73, 0x3E74)
FLAG_WING_GIVEN = 0x3E75
FLAG_THEATER_INTRO = 0x3E76
# Save order follows KANTO_GYMS, with Blue last.
FLAG_LEADER_MATCHES = tuple(range(0x3E77, 0x3E7F))
FLAG_LEAVING_WITH_SILVER = 0x3E7F  # only set between Elm's lab and the town outside

# --- Trainers (data/unwritten/johto_option_a_trainers.json) ---
TRAINER_KIMONO = (1214, 1215, 1216, 1217, 1218)
TRAINER_ROOF_GRUNT = 1219
TRAINER_RT45_GRUNT = 1168
TRAINER_RT29_GRUNT = 1169
TRAINER_NEW_BARK_TRIAD = 1170
TRAINER_TOHJO_GRUNT = 1171
TRAINER_GATE_GRUNT = 1172
TRAINER_PLANT_GUARD = 1173
TRAINER_CELL_GUARD = 1174
TRAINER_CELL_TRIAD = 1175
TRAINER_PLANT_PROTON = 1176
TRAINER_SILPH_GRUNT = 1177
TRAINER_GIOVANNI_TODAY = 1178
TRAINER_GIOVANNI_PAST = 1179

HO_OH_LEVEL = 60
ITEM_RAINBOW_WING = 483
FLAG_HIDE_STATIC_HO_OH = 0x3FD9
WORK_BELL_TOWER_EVENT = 0x517D
WORK_HO_OH_RESULT = 0x5181
WORK_FOLLOWER = 0x5004
WORK_PLAYING_HILBERT = 0x51F3

# Zone-local events, cleared by the engine on every zone change
WORK_LOCAL_SCENE = 0x4010
LOCAL_FLAG = 80  # 80..95 are unused by every zone patched here

OBJ_NURSE = 65
OBJ_BROCK = 252
OBJ_MISTY = 253
OBJ_SURGE = 254
OBJ_ERIKA = 255
OBJ_SABRINA = 256
OBJ_BLAINE = 257
OBJ_JANINE = 267
OBJ_KIMONO_GIRL = 8325
OBJ_BLUE = 8379
OBJ_ELM = 8404
OBJ_MORTY = 8675
OBJ_ROSA = 10895


class Gym(NamedTuple):
    leader: str
    trainer: int
    obj: int
    zone: int
    source: int
    place: str
    x: int
    z: int


# The first seven use the remaining zone slots before Act I. Keep the save flag order stable.
KANTO_GYMS = (
    Gym("BROCK", 1109, OBJ_BROCK, 1273, 1201, "Pewter Gym", 16, 18),
    Gym("MISTY", 1110, OBJ_MISTY, 1274, 473, "Cerulean Gym", 16, 5),
    Gym("SURGE", 1111, OBJ_SURGE, 1275, 1076, "Vermilion Gym", 14, 13),
    Gym("ERIKA", 1112, OBJ_ERIKA, 1276, 1126, "Celadon Gym", 9, 5),
    Gym("JANINE", 1146, OBJ_JANINE, 1277, 1200, "Fuchsia Gym", 16, 19),
    Gym("SABRINA", 1147, OBJ_SABRINA, 1278, 1199, "Saffron Gym", 16, 14),
    Gym("BLAINE", 1181, OBJ_BLAINE, 1279, 1172, "Seafoam Gym", 12, 3),
    Gym("BLUE", 1182, OBJ_BLUE, ZONE_SHELTER, 98, "Viridian Gym", 7, 6),
)

# new zone: (interior it reuses, music, place name)
NEW_ZONES: dict[int, tuple[int, int, str]] = {
    ZONE_CELLS: (575, BGM_COLD_STORAGE, "Power Plant"),
    ZONE_PLANT: (556, BGM_COLD_STORAGE, "Power Plant"),
    ZONE_SILPH: (55, BGM_GIOVANNI, "Silph Co."),
    ZONE_SILPH_PAST: (55, BGM_ANCIENT, "Silph Co."),
}
NEW_ZONES.update({gym.zone: (gym.source, BGM_JOHTO_GYM, gym.place) for gym in KANTO_GYMS})
NEW_ZONES = dict(sorted(NEW_ZONES.items()))


OP_PARTY_COUNT = 0x0103
OP_BOX_COUNT = 0x0121
OP_WILD_BATTLE = 0x0174
OP_WILD_BATTLE_END = 0x0175
OP_WILD_LOSE = 0x0176
OP_WILD_IS_VICTORY = 0x0177
OP_WILD_RESULT = 0x0178
OP_CALL_PC = 0x014F
OP_PROP_FIND = 0x0127
OP_PROP_RELEASE = 0x0128
OP_PROP_ANIM = 0x0129
OP_PROP_ANIM_WAIT = 0x012A
PROP_DOOR = 1
OP_CALL_SURF = 0x00C5
OP_NPC_INIT_POS = 0x01D9
OP_CALL_GLOBAL = 0x001C
COUNT_BATTLE_READY = 2
COUNT_EMPTY_SLOTS = 5
BOX_COUNT_EMPTY_SLOTS = 5
BOX_MODE_MOVE_POKEMON = 2
NO_BLACKOUT = 1
MOV_JUMP_2_DOWN = 0x39
WILD_RESULT_CAUGHT = 0
WILD_RESULT_FAINTED = 2
SE_CRASH = 0x0568
SE_CLACK = 0x056B
SE_POWER_DOWN = 0x055D
SE_BALLS_ON = 0x056F
SE_PC_ON = 0x055B
OP_ME_PLAY = 0x00A9
OP_ME_WAIT = 0x00AA
ME_JOINED = 0x0517

SPECIES_SNORLAX = 143
SPECIES_WEAVILE = 461
SPECIES_PIDGEOT = 18

STRINGS = load_all_scene_strings()

# PWT cameo sheets ship with black "X" placeholders for UP and walking DOWN.
PWT_CAMEO_SHEETS = (230, 231, 232, 233, 234, 235, 245)


def patch_pwt_cameo_sheet(sheet: bytes) -> bytes:
    """Put the standing frame where a PWT cameo sheet only has placeholders."""
    if sheet[:4] != b"BTX0" or len(sheet) not in (3948, 6648):
        raise ValueError(f"Unexpected cameo sheet: {sheet[:4]!r}, {len(sheet)} bytes")
    out = bytearray(sheet)
    tex0 = struct.unpack_from("<I", out, 16)[0]
    base = tex0 + struct.unpack_from("<I", out, tex0 + 20)[0]
    standing, placeholders = (2, (0, 1, 3)) if len(sheet) == 3948 else (3, (0, 1, 2, 4, 5))
    frame = out[base + standing * 512 : base + (standing + 1) * 512]
    for index in placeholders:
        out[base + index * 512 : base + (index + 1) * 512] = frame
    return bytes(out)


class KantoScript(SiegeScriptBuilder):
    """Scene helpers shared by the chapter's zones. `msg` maps story text keys to the zone's bank."""

    def __init__(self, msg: dict[str, int]) -> None:
        super().__init__()
        self.msg = msg
        self._seq = 0

    def _label(self, stem: str) -> str:
        self._seq += 1
        return f"__{stem}_{self._seq}"

    def line(self, key: str, uid: int) -> None:
        self.say(self.msg[key], uid)

    def note(self, key: str) -> None:
        self.narrate(self.msg[key])

    def ask(self, key: str, no_label: str) -> None:
        self.system_msg(self.msg[key])
        self.yes_no(0x8020)
        self.system_msg_close()
        self.work_cmp_const(0x8020, 0)
        self.jump_if(CMP_NE, no_label)

    def op(self, *words: int) -> None:
        self.emit(struct.pack(f"<{len(words)}H", *words))

    def white_out(self) -> None:
        self.op(OP_FADE_OUT_WHITE_Q, OP_FADE_WAIT)

    def white_in(self) -> None:
        self.op(OP_FADE_IN_WHITE_Q, OP_FADE_WAIT)

    def moves(self, uid: int, *steps: tuple[int, int]) -> None:
        self.actor_move(uid, steps)
        self.actor_move_wait()

    def if_chapter(self, cond: int, chapter: int, label: str) -> None:
        self.work_cmp_const(UNWRITTEN_WORK_ACT3_CHAPTER, chapter)
        self.jump_if(cond, label)

    def if_flag(self, flag: int, label: str, *, is_set: bool = True) -> None:
        self.flag_get(flag, 0x8010)
        self.work_cmp_const(0x8010, 1)
        self.jump_if(CMP_EQ if is_set else CMP_NE, label)

    def need_battlers(self, count: int, label: str) -> None:
        self.op(OP_PARTY_COUNT, 0x8010, COUNT_BATTLE_READY)
        self.work_cmp_const(0x8010, count)
        self.jump_if(CMP_LT, label)

    def battle_or(self, lose_label: str, trainer: int, partner: int = 0) -> None:
        """A battle that hands control back on a loss instead of whiting out to a Johto Center."""
        self.trainer_battle(trainer, partner, NO_BLACKOUT)
        self.trainer_battle_end()
        self.battle_is_victory(0x8010)
        self.work_cmp_const(0x8010, 1)
        self.jump_if(CMP_NE, lose_label)

    def open_pc(self) -> None:
        self.se_play(SE_PC_ON)
        self.op(OP_CALL_PC, 0x8010, BOX_MODE_MOVE_POKEMON)

    def begin(self) -> None:
        self.actors_pause()
        self.follower_recall()

    def end(self) -> None:
        self.follower_release()
        self.finish_all()
        self.actors_unpause()
        self.halt()

    def talk(self) -> None:
        self.actors_pause()
        self.se_play()
        self.face_player()

    def finish(self) -> None:
        self.finish_all()
        self.actors_unpause()
        self.halt()

    def npc_starts_at(self, index: int, x: int, z: int, direction: int) -> None:
        """For `on_enter` only: moves a map NPC before the zone's actors are made.

        `index` is its place in the zone's NPC list, not its actor id. The new zones number theirs from 1 in order.
        """
        self.op(OP_NPC_INIT_POS, index, direction, x, 0, z)

    def through_door(self, uid: int, x: int, z: int) -> None:
        """An actor standing below the door at (x, z) opens it and goes in."""
        handle = 0x8012
        self.op(OP_PROP_FIND, handle, PROP_DOOR, x, z)
        self.op(OP_PROP_ANIM, handle, 0)
        self.op(OP_PROP_ANIM_WAIT, handle)
        self.moves(uid, walk_cmd(DIR_UP, 1))
        self.actor_delete(uid)
        self.op(OP_PROP_ANIM, handle, 1)
        self.op(OP_PROP_ANIM_WAIT, handle)
        self.op(OP_PROP_RELEASE, handle)

    def walk_through(self) -> None:
        """The player uses the map's own entrance, which they stand on or face."""
        self.work_set_const(UNWRITTEN_WORK_STORY_ACTION, ACTION_WALK_THROUGH)
        self.finish()

    def if_player(self, axis: str, cond: int, value: int, label: str) -> None:
        self.player_get_pos(0x8010, 0x8011)
        self.work_cmp_const(0x8010 if axis == "x" else 0x8011, value)
        self.jump_if(cond, label)

    def warp(self, zone: int, x: int, z: int, direction: int) -> None:
        self.map_change_warp(zone, x, z, direction)
        self.finish()


# ---------------------------------------------------------------------------
# Zone init tables: 6-byte rows (type, value, 0); row type 1 points at (work, value, entry) scene rows
# ---------------------------------------------------------------------------


def parse_init(blob: bytes) -> tuple[list[tuple[int, int]], list[tuple[int, int, int]]]:
    rows: list[tuple[int, int]] = []
    scenes: list[tuple[int, int, int]] = []
    pos = 0
    while pos + 2 <= len(blob) and (kind := struct.unpack_from("<H", blob, pos)[0]):
        value = struct.unpack_from("<I", blob, pos + 2)[0]
        pos += 6
        if kind != 1:
            rows.append((kind, value & 0xFFFF))
        elif value:
            at = pos + value
            while struct.unpack_from("<H", blob, at)[0]:
                scenes.append(struct.unpack_from("<HHH", blob, at))
                at += 6
    return rows, scenes


def build_init(rows: list[tuple[int, int]], scenes: list[tuple[int, int, int]]) -> bytes:
    out = bytearray()
    if scenes:
        out += struct.pack("<HI", 1, len(rows) * 6 + 2)
    for kind, entry in rows:
        out += struct.pack("<HHH", kind, entry, 0)
    out += b"\0\0"
    for scene in scenes:
        out += struct.pack("<HHH", *scene)
    out += b"\0\0"
    out += b"\0" * (-len(out) % 4)
    return bytes(out)


class ZonePatch:
    """One zone's script, text and entity files, new or already in the ROM."""

    def __init__(self, scripts, texts, entities, ids: tuple[int, int, int], keys: Iterable[str]) -> None:
        self.scripts, self.texts, self.entities = scripts, texts, entities
        self.scr, self.txt, self.ent = ids
        keys = tuple(dict.fromkeys(keys))
        for key in keys:
            _validate_gen5_line_budget(STRINGS[key], key)
        texts[self.txt], msgs = _append_texts(texts[self.txt], tuple(STRINGS[k] for k in keys))
        self.msg = dict(zip(keys, msgs, strict=True))

    def _builder(self) -> KantoScript:
        return KantoScript(self.msg)

    def add(self, body: Callable[[KantoScript], None]) -> int:
        self.scripts[self.scr], entry, _ = append_script_entry(self.scripts[self.scr], body, self._builder)
        return entry

    def wrap(self, entry: int, body: Callable[[KantoScript, int], None]) -> None:
        self.scripts[self.scr], _ = wrap_script_entry(self.scripts[self.scr], entry, body, self._builder)

    def npc(self, uid: int, obj: int, x: int, z: int, direction: int = DIR_DOWN, *, scr: int = 0, flag: int = 0,
            y: int = 0) -> None:
        self.entities[self.ent] = append_npc_to_entity_table(self.entities[self.ent], make_npc_record(
            uid=uid, obj_id=obj, scr_id=scr, x=x, z=z, flag=flag, direction=direction, y_fx=y << 16))

    def trigger(self, entry: int, x: int, z: int, w: int = 1, h: int = 1, *, chapter: int | None = None,
                work: int = UNWRITTEN_WORK_ACT3_CHAPTER, value: int = 0, y_px: int = 0) -> None:
        self.entities[self.ent] = append_trigger_to_entity_table(self.entities[self.ent], make_trigger_record(
            scr_id=entry, expected_val=value if chapter is None else chapter, work_id=work,
            x=x, z=z, width=w, height=h, y_px=y_px))

    def inspect(self, entry: int, x: int, z: int) -> None:
        table = parse_entity_table(self.entities[self.ent])
        table["bgs"].append(struct.pack("<HHHHIIi", entry, 0, 0, 0, x, z, 0))
        self.entities[self.ent] = build_entity_table(table)

    def _add_init(self, kind: int, entry: int, scene: int | None = None) -> None:
        table = parse_entity_table(self.entities[self.ent])
        rows, scenes = parse_init(table["trailer"])
        rows.append((kind, entry))
        if scene is not None:
            scenes.append((WORK_LOCAL_SCENE, 1, scene))
        table["trailer"] = build_init(rows, scenes)
        self.entities[self.ent] = build_entity_table(table)

    def on_enter(self, body: Callable[[KantoScript], None], scene: int | None = None) -> None:
        """Run `body` whenever the zone loads. `scene` then starts if it left WORK_LOCAL_SCENE at 1."""
        self._add_init(2, self.add(body), scene)


def _arm_scene(sb: KantoScript, chapter: int, *, unless: int | None = None) -> None:
    skip = sb._label("arm")
    sb.if_chapter(CMP_NE, chapter, skip)
    if unless is not None:
        sb.if_flag(unless, skip)
    sb.work_set_const(WORK_LOCAL_SCENE, 1)
    sb.label(skip)


def _show_when(sb: KantoScript, flag: int, first: int, last: int) -> None:
    """Hide the actors behind local `flag` outside chapters first..last."""
    skip = sb._label("show")
    sb.flag_set(flag)
    sb.if_chapter(CMP_LT, first, skip)
    sb.if_chapter(CMP_GE, last + 1, skip)
    sb.flag_reset(flag)
    sb.label(skip)


def _if_postgame(sb: KantoScript, label: str) -> None:
    sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_TRUE_ENDING)
    sb.jump_if(CMP_GE, label)


def _show_in_postgame(sb: KantoScript, *flags: int) -> None:
    """Show the actors behind local `flags` once the true ending is done, without hiding them before it."""
    skip = sb._label("postgame")
    sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_TRUE_ENDING)
    sb.jump_if(CMP_LT, skip)
    for flag in flags:
        sb.flag_reset(flag)
    sb.label(skip)


def _scene_start(sb: KantoScript) -> None:
    sb.work_set_const(WORK_LOCAL_SCENE, 0)
    sb.begin()


# ---------------------------------------------------------------------------
# Chapter 2: the Ecruteak Dance Theater
# ---------------------------------------------------------------------------

MORTY_UID = 40
KIMONO_UIDS = (41, 42, 43, 44, 45)
KIMONO_X = (12, 14, 16, 18, 20)
KIMONO_NAMES = ("ZUKI", "NAOKO", "MIKI", "SAYO", "KUNI")
THEATER_KEYS = tuple(k for k in STRINGS if k.startswith("THEATER_"))


def patch_theater(scripts, texts, entities) -> dict:
    zone = ZonePatch(scripts, texts, entities, THEATER, THEATER_KEYS)

    def init(sb: KantoScript) -> None:
        sb.flag_set(LOCAL_FLAG)
        sb.if_chapter(CMP_NE, CHAPTER_KIDNAPPED, "done")
        for flag in range(1, 9):
            sb.flag_set(flag)
        sb.flag_reset(LOCAL_FLAG)
        sb.label("done")
        sb.halt()

    zone.on_enter(init)

    # The theater's own walk-on events wait until this chapter is over.
    for entry in (11, 12, 13, 17):
        def quiet(sb: KantoScript, old: int) -> None:
            sb.if_chapter(CMP_EQ, CHAPTER_KIDNAPPED, "skip")
            sb.jump_abs(old)
            sb.label("skip")
            sb.halt()
        zone.wrap(entry, quiet)

    def gather(sb: KantoScript) -> None:
        """The player stops in front of the stage at (16, 17) and Morty beside them, from wherever they talked."""
        sb.follower_recall()
        below, across, placed = (sb._label(s) for s in ("below", "across", "placed"))
        sb.if_player("z", CMP_GE, 16, below)
        sb.stage_player(11, 17, DIR_RIGHT)  # off the stage by its left steps
        sb.label(below)
        sb.if_player("x", CMP_NE, 17, across)
        sb.moves(MORTY_UID, walk_cmd(DIR_UP, 1), walk_cmd(DIR_RIGHT, 2))
        sb.jump(placed)
        sb.label(across)
        sb.moves(MORTY_UID, walk_cmd(DIR_RIGHT, 2), walk_cmd(DIR_UP, 1))
        sb.label(placed)
        sb.stage_player(16, 17, DIR_UP)

    def return_to_line(sb: KantoScript, uid: int) -> None:
        # The native 0x71 recoil adds to Z, taking her over the stage edge.
        sb.moves(uid, walk_cmd(DIR_UP, 1), face_cmd(DIR_DOWN))

    def morty_back(sb: KantoScript) -> None:
        sb.moves(MORTY_UID, walk_cmd(DIR_DOWN, 1), walk_cmd(DIR_LEFT, 2), face_cmd(DIR_UP))
        sb.moves(ACTOR_UID_PLAYER, face_cmd(DIR_DOWN))

    def climb(sb: KantoScript) -> None:
        """Turn past the lectern at z=19, then follow the center aisle between the cushions."""
        sb.choreograph({
            MORTY_UID: (walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 2), walk_cmd(DIR_LEFT, 2), walk_cmd(DIR_DOWN, 7)),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 2), walk_cmd(DIR_DOWN, 2), walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 6)),
        })
        sb.actor_delete(MORTY_UID)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_DOWN, 1))
        sb.warp(ZONE_ROOF, 23, 30, DIR_UP)

    def morty(sb: KantoScript) -> None:
        sb.talk()
        sb.if_flag(FLAG_WING_GIVEN, "again")
        sb.if_flag(FLAG_THEATER_INTRO, "offer")
        sb.line("THEATER_MORTY_INTRO_TEXT", MORTY_UID)
        sb.flag_set(FLAG_THEATER_INTRO)
        sb.label("offer")
        sb.need_battlers(1, "nobody")
        sb.ask("THEATER_MORTY_READY_TEXT", "wait")
        gather(sb)
        sb.bgm(BGM_KIMONO_DANCE)
        for i, (uid, name, trainer, flag) in enumerate(
            zip(KIMONO_UIDS, KIMONO_NAMES, TRAINER_KIMONO, FLAG_THEATER_GIRLS)
        ):
            sb.if_flag(flag, f"beaten_{i}")
            sb.need_battlers(1, "nobody_left")
            sb.moves(uid, walk_cmd(DIR_DOWN, 1), face_cmd(DIR_DOWN, step_in_place=True))
            sb.line(f"THEATER_{name}_PRE_TEXT", uid)
            sb.battle_or(f"lost_{i}", trainer)
            sb.line(f"THEATER_{name}_POST_TEXT", uid)
            return_to_line(sb, uid)
            sb.flag_set(flag)
            if i < len(KIMONO_UIDS) - 1:
                _emit_heal_sequence(sb)
                sb.note("THEATER_REST_TEXT")
            sb.label(f"beaten_{i}")
        sb.party_heal()
        sb.line("THEATER_WING_TEXT", KIMONO_UIDS[0])
        sb.work_set_const(0x8000, ITEM_RAINBOW_WING)
        sb.work_set_const(0x8001, 1)
        sb.op(OP_CALL_GLOBAL, 0x0AF5)
        sb.flag_set(FLAG_WING_GIVEN)
        sb.moves(MORTY_UID, face_cmd(DIR_LEFT))
        sb.moves(ACTOR_UID_PLAYER, face_cmd(DIR_RIGHT))
        sb.line("THEATER_MORTY_CLIMB_TEXT", MORTY_UID)
        climb(sb)

        sb.label("again")
        sb.system_msg_close()
        sb.line("THEATER_MORTY_AGAIN_TEXT", MORTY_UID)
        sb.yes_no(0x8020)
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "leave")
        gather(sb)
        climb(sb)

        sb.label("nobody_left")
        sb.bgm_end()
        morty_back(sb)
        sb.follower_release()
        sb.label("nobody")
        sb.note("THEATER_NO_POKEMON_TEXT")
        sb.label("leave")
        sb.finish()

        sb.label("wait")
        sb.line("THEATER_MORTY_WAIT_TEXT", MORTY_UID)
        sb.finish()

        for i, uid in enumerate(KIMONO_UIDS):
            sb.label(f"lost_{i}")
            return_to_line(sb, uid)
            sb.jump("lost")
        sb.label("lost")
        sb.bgm_end()
        sb.party_heal()
        morty_back(sb)
        sb.line("THEATER_LOSS_TEXT", MORTY_UID)
        sb.end()

    morty_scr = zone.add(morty)
    zone.npc(MORTY_UID, OBJ_MORTY, 16, 18, DIR_DOWN, scr=morty_scr, flag=LOCAL_FLAG)
    for uid, x in zip(KIMONO_UIDS, KIMONO_X):
        zone.npc(uid, OBJ_KIMONO_GIRL, x, 14, DIR_DOWN, scr=morty_scr, flag=LOCAL_FLAG, y=1)
    return {"zone": ZONE_THEATER, "script": morty_scr}


# ---------------------------------------------------------------------------
# Chapter 2: Ho-Oh on the Bell Tower roof
# ---------------------------------------------------------------------------

ROOF_GRUNT_UID = 40
ROOF_MORTY_UID = 41
ROOF_MORTY_CLIMB_UID = 42
ROOF_HO_OH_UID = 3
ROOF_KEYS = tuple(k for k in STRINGS if k.startswith("ROOF_"))


def patch_roof(scripts, texts, entities) -> dict:
    zone = ZonePatch(scripts, texts, entities, ROOF, ROOF_KEYS)
    deck = 4

    def init(sb: KantoScript) -> None:
        sb.flag_set(LOCAL_FLAG)
        sb.flag_set(LOCAL_FLAG + 1)
        sb.if_chapter(CMP_NE, CHAPTER_KIDNAPPED, "done")
        sb.if_flag(FLAG_ROOF_GRUNT_DONE, "waiting")
        sb.flag_reset(LOCAL_FLAG)
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.halt()
        sb.label("waiting")
        sb.flag_reset(LOCAL_FLAG + 1)
        sb.flag_reset(FLAG_HIDE_STATIC_HO_OH)
        sb.label("done")
        sb.halt()

    def ambush(sb: KantoScript) -> None:
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.actors_pause()
        sb.work_set_const(WORK_FOLLOWER, 3)
        sb.actor_new(23, 31, DIR_UP, ROOF_MORTY_CLIMB_UID, OBJ_MORTY, 0)
        sb.choreograph({
            ACTOR_UID_PLAYER: (walk_cmd(DIR_UP, 2),),
            ROOF_MORTY_CLIMB_UID: ((MOV_WAIT_16F, 1), walk_cmd(DIR_UP, 2)),
        })
        sb.moves(ROOF_GRUNT_UID, (MOV_EXMARK, 1))
        sb.bgm(BGM_ROCKET)
        sb.line("ROOF_GRUNT_PRE_TEXT", ROOF_GRUNT_UID)
        sb.bgm_silence()
        for _ in range(3):
            sb.se_play(SE_BALLS_OFF)
            sb.sleep(14)
        sb.note("ROOF_BALLS_DARK_TEXT")
        sb.line("ROOF_GRUNT_TAUNT_TEXT", ROOF_GRUNT_UID)
        sb.white_out()
        sb.se_play(SE_BALLS_ON)
        sb.flag_reset(FLAG_HIDE_STATIC_HO_OH)
        sb.actor_add(ROOF_HO_OH_UID)
        sb.bgm(BGM_BELLCHIME)
        sb.white_in()
        sb.note("ROOF_FIRE_TEXT")
        sb.pokemon_cry(SPECIES_HO_OH)
        sb.moves(ROOF_GRUNT_UID, (MOV_EXMARK, 1), face_cmd(DIR_UP), (MOV_WAIT_16F, 1), hop_in_place_cmd(DIR_DOWN))
        sb.line("ROOF_GRUNT_PANIC_TEXT", ROOF_GRUNT_UID)
        sb.trainer_battle(TRAINER_ROOF_GRUNT)
        sb.battle_is_victory(0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "lost")
        sb.trainer_battle_end()
        sb.line("ROOF_GRUNT_POST_TEXT", ROOF_GRUNT_UID)
        # The stairs are the only way off the roof, so he backs away until they have both come up.
        sb.choreograph({
            ROOF_GRUNT_UID: (recoil_cmd(DIR_LEFT, hop=False), recoil_cmd(DIR_LEFT, hop=False)),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), walk_cmd(DIR_UP, 2), walk_cmd(DIR_RIGHT, 1), face_cmd(DIR_LEFT)),
            ROOF_MORTY_CLIMB_UID: (
                (MOV_WAIT_16F, 2), walk_cmd(DIR_UP, 3), walk_cmd(DIR_RIGHT, 2), face_cmd(DIR_LEFT)),
        })
        sb.choreograph({
            ROOF_GRUNT_UID: (walk_cmd(DIR_RIGHT, 2, speed="jog"), walk_cmd(DIR_DOWN, 6, speed="jog")),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_DOWN)),
            ROOF_MORTY_CLIMB_UID: ((MOV_WAIT_16F, 1), face_cmd(DIR_DOWN)),
        })
        sb.actor_delete(ROOF_GRUNT_UID)
        sb.flag_set(FLAG_ROOF_GRUNT_DONE)
        sb.party_heal()
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_LEFT, 2), face_cmd(DIR_RIGHT))
        sb.moves(ROOF_MORTY_CLIMB_UID, walk_cmd(DIR_LEFT, 1), face_cmd(DIR_LEFT))
        sb.actor_delete(ROOF_MORTY_CLIMB_UID)
        sb.flag_reset(LOCAL_FLAG + 1)
        sb.actor_add(ROOF_MORTY_UID)
        sb.line("ROOF_MORTY_TEXT", ROOF_MORTY_UID)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_RIGHT, 1), face_cmd(DIR_UP))
        sb.bgm_end()
        sb.finish()
        sb.label("lost")
        sb.call_trainer_lose()
        sb.halt()

    zone.on_enter(init, scene=zone.add(ambush))

    def ho_oh(sb: KantoScript, old: int) -> None:
        sb.if_chapter(CMP_EQ, CHAPTER_KIDNAPPED, "story")
        sb.jump_abs(old)
        sb.label("story")
        sb.talk()
        sb.pokemon_cry(SPECIES_HO_OH)
        sb.op(OP_PARTY_COUNT, 0x8010, COUNT_EMPTY_SLOTS)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "room")
        sb.op(OP_BOX_COUNT, 0x8010, BOX_COUNT_EMPTY_SLOTS)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "room")
        sb.line("ROOF_NO_ROOM_TEXT", ROOF_MORTY_UID)
        sb.finish()
        sb.label("room")
        sb.ask("ROOF_CHALLENGE_TEXT", "wait")
        sb.op(OP_WILD_BATTLE, SPECIES_HO_OH, HO_OH_LEVEL, 1)
        sb.op(OP_WILD_IS_VICTORY, 0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "lost")
        sb.op(OP_WILD_RESULT, 0x8010)
        sb.work_cmp_const(0x8010, WILD_RESULT_CAUGHT)
        sb.jump_if(CMP_EQ, "caught")
        sb.work_cmp_const(0x8010, WILD_RESULT_FAINTED)
        sb.jump_if(CMP_EQ, "fainted")
        sb.op(OP_WILD_BATTLE_END)
        sb.pokemon_cry(SPECIES_HO_OH)
        sb.note("ROOF_WAIT_TEXT")
        sb.finish()

        sb.label("fainted")
        sb.actor_delete(ROOF_HO_OH_UID)
        sb.op(OP_WILD_BATTLE_END)
        sb.note("ROOF_ASH_TEXT")
        sb.line("ROOF_ASH_MORTY_TEXT", ROOF_MORTY_UID)
        sb.sleep(90)
        sb.line("ROOF_ASH_WAIT_TEXT", ROOF_MORTY_UID)
        sb.sleep(60)
        sb.gag_ending(sb.msg["ROOF_ASH_END_TEXT"])

        sb.label("caught")
        # Leave 0x517E alone: 5 starts the Nuvema homecoming party while Hilbert is a prisoner.
        sb.flag_set(FLAG_HIDE_STATIC_HO_OH)
        sb.actor_delete(ROOF_HO_OH_UID)
        sb.op(OP_WILD_BATTLE_END)
        sb.work_set_const(WORK_HO_OH_RESULT, 2)
        sb.work_set_const(WORK_BELL_TOWER_EVENT, 10)
        sb.work_set_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_HO_OH)
        sb.party_heal()
        sb.line("ROOF_CAUGHT_TEXT", ROOF_MORTY_UID)
        sb.line("ROOF_MORTY_DOWN_TEXT", ROOF_MORTY_UID)
        sb.stage_player(23, 26, DIR_DOWN)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_DOWN, 5))
        sb.warp(ZONE_ECRUTEAK, 77, 78, DIR_DOWN)

        sb.label("lost")
        sb.op(OP_WILD_LOSE)
        sb.halt()
        sb.label("wait")
        sb.note("ROOF_WAIT_TEXT")
        sb.finish()

    zone.wrap(7, ho_oh)

    def leave(sb: KantoScript) -> None:
        sb.actors_pause()
        sb.ask("ROOF_LEAVE_TEXT", "stay")
        sb.warp(ZONE_ECRUTEAK, 77, 78, DIR_DOWN)
        sb.label("stay")
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_UP, 1))
        sb.finish()

    zone.trigger(zone.add(leave), 23, 31, chapter=CHAPTER_KIDNAPPED, y_px=28)

    def morty(sb: KantoScript) -> None:
        sb.talk()
        sb.line("ROOF_MORTY_TEXT", ROOF_MORTY_UID)
        sb.finish()

    zone.npc(ROOF_GRUNT_UID, OBJ_ROCKET_GRUNT, 23, 26, DIR_DOWN, flag=LOCAL_FLAG, y=deck)
    zone.npc(ROOF_MORTY_UID, OBJ_MORTY, 24, 26, DIR_LEFT, scr=zone.add(morty), flag=LOCAL_FLAG + 1, y=deck)
    return {"zone": ZONE_ROOF}



# ---------------------------------------------------------------------------
# Chapter 3: Rocket's patrols, New Bark Town, Tohjo Falls and the gate to Kanto
# ---------------------------------------------------------------------------

PATROL_UID = 40


def _patch_patrol(scripts, texts, entities, zones, zone_id: int, name: str, trainer: int, flag: int,
                  x: int, z: int, direction: int, leaves: PatrolExit) -> None:
    header = zones[zone_id]
    keys = tuple(f"CHASE_{name}_{part}_TEXT" for part in ("PRE", "POST"))
    zone = ZonePatch(scripts, texts, entities, (header[4], header[6], header[12]), keys)
    pre, post = (zone.msg[k] for k in keys)
    talk = zone.add(lambda sb: _build_street_rocket_battle(
        sb, flag_done=flag, trainer_id=trainer, msg_pre=pre, msg_post=post, leaves=leaves, actor_uid=PATROL_UID))
    zone.npc(PATROL_UID, OBJ_ROCKET_GRUNT, x, z, direction, scr=talk, flag=LOCAL_FLAG)

    def init(sb: KantoScript) -> None:
        _show_when(sb, LOCAL_FLAG, CHAPTER_HO_OH, CHAPTER_HO_OH)
        sb.if_flag(flag, "beaten", is_set=False)
        sb.flag_set(LOCAL_FLAG)
        sb.label("beaten")
        sb.halt()

    zone.on_enter(init)


NEW_BARK_ELM_UID = 40
NEW_BARK_SILVER_UID = 41
LAB_DOOR = (204, 233)
LAB_ELM_UID = 0
LAB_TRIAD_UID = 40
LAB_SILVER_UID = 41


def patch_new_bark(scripts, texts, entities, connected=False) -> dict:
    town = ZonePatch(scripts, texts, entities, NEW_BARK,
                     ("NEW_BARK_ELM_HIDE_TEXT", "NEW_BARK_SILVER_GO_TEXT", "NEW_BARK_TO_VIRIDIAN_TEXT"))
    triggers = parse_entity_table(entities[town.ent])["triggers"]
    gates = {struct.unpack_from("<H", t)[0] for t in triggers if struct.unpack_from("<H", t, 10)[0] == 220}
    if len(gates) != 1:
        raise ValueError(f"Expected one New Bark bridge gate, got {sorted(gates)}")

    def bridge(sb: KantoScript, old: int) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "old")
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_TRUE_ENDING)
        sb.jump_if(CMP_GE, "old")
        sb.if_chapter(CMP_LT, CHAPTER_HO_OH, "old")
        sb.actors_pause()
        sb.if_chapter(CMP_GE, CHAPTER_KANTO, "boat")
        sb.if_flag(FLAG_NEW_BARK_DONE, "silver")
        sb.follower_recall()
        sb.stage_player(220, 240, DIR_LEFT)
        sb.actor_new(212, 240, DIR_RIGHT, NEW_BARK_ELM_UID, OBJ_ELM, 0)
        sb.moves(NEW_BARK_ELM_UID, (MOV_EXMARK, 1), walk_cmd(DIR_RIGHT, 6, speed="jog"))
        sb.line("NEW_BARK_ELM_HIDE_TEXT", NEW_BARK_ELM_UID)
        sb.choreograph({
            NEW_BARK_ELM_UID: (
                walk_cmd(DIR_LEFT, 11, speed="jog"),
                walk_cmd(DIR_UP, 5, speed="jog"),
                walk_cmd(DIR_LEFT, 3, speed="jog"),
                walk_cmd(DIR_UP, 1, speed="jog"),
            ),
            ACTOR_UID_PLAYER: (
                (MOV_WAIT_8F, 1),
                walk_cmd(DIR_LEFT, 13, speed="jog"),
                walk_cmd(DIR_UP, 5, speed="jog"),
                walk_cmd(DIR_LEFT, 2, speed="jog"),
            ),
        })
        sb.through_door(NEW_BARK_ELM_UID, *LAB_DOOR)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_UP, 1))
        sb.walk_through()

        sb.label("silver")
        sb.ask("NEW_BARK_SILVER_GO_TEXT", "back")
        sb.follower_recall()
        sb.stage_player(220, 240, DIR_LEFT)
        sb.actor_new(212, 240, DIR_RIGHT, NEW_BARK_SILVER_UID, OBJ_SILVER, 0)
        sb.moves(NEW_BARK_SILVER_UID, walk_cmd(DIR_RIGHT, 7, speed="jog"))
        sb.moves(ACTOR_UID_PLAYER, face_cmd(DIR_RIGHT), (MOV_WAIT_16F, 1))
        _to_kanto(sb)
        sb.label("boat")
        sb.if_chapter(CMP_EQ, CHAPTER_ESCAPE, "back")
        sb.ask("NEW_BARK_TO_VIRIDIAN_TEXT", "back")
        if connected:
            sb.warp(ZONE_GATE, 19, 30, DIR_UP)
        else:
            sb.warp(ZONE_SHELTER, *SHELTER_DOOR, DIR_UP)
        sb.label("back")
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_LEFT, 1))
        sb.finish()
        sb.label("old")
        sb.jump_abs(old)

    town.wrap(gates.pop(), bridge)

    def outside(sb: KantoScript) -> None:
        sb.flag_set(LOCAL_FLAG)
        sb.if_flag(FLAG_LEAVING_WITH_SILVER, "done", is_set=False)
        sb.flag_reset(LOCAL_FLAG)
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.label("done")
        sb.halt()

    def to_the_boat(sb: KantoScript) -> None:
        _scene_start(sb)
        sb.flag_reset(FLAG_LEAVING_WITH_SILVER)
        sb.stage_player(204, 235, DIR_RIGHT)
        sb.choreograph({
            NEW_BARK_SILVER_UID: (
                walk_cmd(DIR_RIGHT, 6, speed="jog"),
                walk_cmd(DIR_DOWN, 5, speed="jog"),
                walk_cmd(DIR_RIGHT, 7, speed="jog"),
            ),
            ACTOR_UID_PLAYER: (
                walk_cmd(DIR_RIGHT, 8, speed="jog"),
                walk_cmd(DIR_DOWN, 5, speed="jog"),
                walk_cmd(DIR_RIGHT, 6, speed="jog"),
            ),
        })
        _to_kanto(sb)

    town.on_enter(outside, scene=town.add(to_the_boat))
    town.npc(NEW_BARK_SILVER_UID, OBJ_SILVER, 206, 235, DIR_LEFT, flag=LOCAL_FLAG)

    lab = ZonePatch(scripts, texts, entities, ELM_LAB, (
        "NEW_BARK_ELM_LAB_TEXT", "NEW_BARK_TRIAD_PRE_TEXT", "NEW_BARK_TRIAD_POST_TEXT", "NEW_BARK_ELM_AFTER_TEXT",
        "NEW_BARK_SILVER_TEXT", "NEW_BARK_SILVER_GO_TEXT", "NEW_BARK_SILVER_WAIT_TEXT",
    ))

    def init(sb: KantoScript) -> None:
        sb.flag_set(LOCAL_FLAG)
        sb.if_chapter(CMP_NE, CHAPTER_HO_OH, "done")
        sb.if_flag(FLAG_NEW_BARK_DONE, "silver")
        sb.npc_starts_at(LAB_ELM_UID, 12, 19, DIR_UP)  # he came in just ahead of the player
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.halt()
        sb.label("silver")
        sb.flag_reset(LOCAL_FLAG)
        sb.label("done")
        sb.halt()

    def silver_offer(sb: KantoScript) -> None:
        sb.ask("NEW_BARK_SILVER_GO_TEXT", "wait")
        sb.follower_recall()
        sb.if_player("z", CMP_GE, 18, "around")
        sb.moves(LAB_SILVER_UID, walk_cmd(DIR_DOWN, 6))
        sb.jump("follow")
        sb.label("around")
        sb.moves(LAB_SILVER_UID, walk_cmd(DIR_RIGHT, 1), walk_cmd(DIR_DOWN, 6))
        sb.label("follow")
        sb.actor_delete(LAB_SILVER_UID)
        sb.stage_player(12, 22, DIR_DOWN)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_DOWN, 1))
        sb.flag_set(FLAG_LEAVING_WITH_SILVER)
        sb.walk_through()
        sb.label("wait")
        sb.line("NEW_BARK_SILVER_WAIT_TEXT", LAB_SILVER_UID)
        if connected:
            sb.bgm_end()
        sb.end()

    def scene(sb: KantoScript) -> None:
        _scene_start(sb)
        sb.actor_move(LAB_ELM_UID, (walk_cmd(DIR_UP, 5), walk_cmd(DIR_RIGHT, 1), face_cmd(DIR_LEFT)))
        sb.sleep(8)
        sb.stage_player(12, 14, DIR_RIGHT)
        _emit_heal_sequence(sb)
        sb.line("NEW_BARK_ELM_LAB_TEXT", LAB_ELM_UID)
        sb.white_out()
        sb.actor_new(12, 16, DIR_UP, LAB_TRIAD_UID, OBJ_SHADOW_TRIAD, 0)
        sb.bgm(BGM_SHADOW_TRIAD)
        sb.white_in()
        sb.choreograph({
            ACTOR_UID_PLAYER: ((MOV_WAIT_8F, 1), face_cmd(DIR_DOWN)),
            LAB_ELM_UID: ((MOV_EXMARK, 1), recoil_cmd(DIR_RIGHT)),
        })
        sb.line("NEW_BARK_TRIAD_PRE_TEXT", LAB_TRIAD_UID)
        sb.run_trainer_battle(TRAINER_NEW_BARK_TRIAD, "lost")
        sb.line("NEW_BARK_TRIAD_POST_TEXT", LAB_TRIAD_UID)
        sb.white_out()
        sb.actor_delete(LAB_TRIAD_UID)
        sb.party_heal()
        sb.bgm_end()
        sb.white_in()
        sb.moves(LAB_ELM_UID, walk_cmd(DIR_LEFT, 1), hop_in_place_cmd(DIR_LEFT))
        sb.moves(ACTOR_UID_PLAYER, face_cmd(DIR_RIGHT))
        sb.line("NEW_BARK_ELM_AFTER_TEXT", LAB_ELM_UID)
        if connected:
            sb.bgm(BGM_HG_SILVER_ALLY, 30)
        sb.actor_new(12, 21, DIR_UP, LAB_SILVER_UID, OBJ_SILVER, 0)
        sb.moves(LAB_SILVER_UID, walk_cmd(DIR_UP, 4))
        sb.choreograph({
            ACTOR_UID_PLAYER: (face_cmd(DIR_DOWN),),
            LAB_ELM_UID: ((MOV_EXMARK, 1),),
        })
        sb.line("NEW_BARK_SILVER_TEXT", LAB_SILVER_UID)
        sb.flag_set(FLAG_NEW_BARK_DONE)
        silver_offer(sb)
        sb.label("lost")
        sb.call_trainer_lose()
        sb.halt()

    def silver_talk(sb: KantoScript) -> None:
        sb.talk()
        silver_offer(sb)

    lab.on_enter(init, scene=lab.add(scene))
    lab.npc(LAB_SILVER_UID, OBJ_SILVER, 12, 17, DIR_UP, scr=lab.add(silver_talk), flag=LOCAL_FLAG)
    return {"zone": ZONE_NEW_BARK}


def _to_kanto(sb: KantoScript) -> None:
    sb.if_flag(FLAG_TOHJO_DONE, "past_falls")
    sb.warp(ZONE_TOHJO, 30, 22, DIR_UP)
    sb.label("past_falls")
    sb.warp(ZONE_GATE, 19, 30, DIR_UP)


TOHJO_SILVER_UID = 40
TOHJO_WEAVILE_UID = 41
TOHJO_GRUNT_UID = 42


def patch_tohjo(scripts, texts, entities) -> dict:
    zone = ZonePatch(scripts, texts, entities, TOHJO, (k for k in STRINGS if k.startswith("TOHJO_")))

    def init(sb: KantoScript) -> None:
        _show_when(sb, LOCAL_FLAG, CHAPTER_HO_OH, CHAPTER_HO_OH)
        _arm_scene(sb, CHAPTER_HO_OH)
        sb.halt()

    def scene(sb: KantoScript) -> None:
        _scene_start(sb)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_UP, 1), face_cmd(DIR_RIGHT))
        sb.moves(TOHJO_SILVER_UID, face_cmd(DIR_UP), (MOV_WAIT_16F, 1), face_cmd(DIR_LEFT))
        sb.line("TOHJO_SILVER1_TEXT", TOHJO_SILVER_UID)
        sb.choreograph({
            TOHJO_GRUNT_UID: ((MOV_EXMARK, 1), face_cmd(DIR_RIGHT)),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_LEFT)),
        })
        sb.line("TOHJO_GRUNT_PRE_TEXT", TOHJO_GRUNT_UID)
        sb.run_trainer_battle(TRAINER_TOHJO_GRUNT, "lost")
        sb.line("TOHJO_GRUNT_POST_TEXT", TOHJO_GRUNT_UID)
        # He runs out of the cave to fetch the others, past Weavile.
        sb.pokemon_cry(SPECIES_WEAVILE)
        sb.choreograph({
            TOHJO_GRUNT_UID: (
                walk_cmd(DIR_DOWN, 1, speed="jog"), walk_cmd(DIR_RIGHT, 2, speed="jog"),
                walk_cmd(DIR_DOWN, 1, speed="jog")),
            TOHJO_WEAVILE_UID: ((MOV_WAIT_16F, 1), hop_in_place_cmd(DIR_LEFT)),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_DOWN)),
        })
        sb.actor_delete(TOHJO_GRUNT_UID)
        sb.moves(ACTOR_UID_PLAYER, face_cmd(DIR_RIGHT))
        sb.line("TOHJO_SILVER2_TEXT", TOHJO_SILVER_UID)
        sb.flag_set(FLAG_TOHJO_DONE)
        sb.party_heal()
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_LEFT, 2), face_cmd(DIR_UP))
        sb.op(OP_CALL_SURF)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_UP, 4))
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, ACTION_STEP_ASHORE)
        sb.warp(ZONE_GATE, 19, 30, DIR_UP)
        sb.label("lost")
        sb.call_trainer_lose()
        sb.halt()

    zone.on_enter(init, scene=zone.add(scene))
    zone.npc(TOHJO_SILVER_UID, OBJ_SILVER, 31, 21, DIR_LEFT, flag=LOCAL_FLAG)
    zone.npc(TOHJO_WEAVILE_UID, OBJ_WEAVILE, 32, 22, DIR_LEFT, flag=LOCAL_FLAG)
    zone.npc(TOHJO_GRUNT_UID, OBJ_ROCKET_GRUNT, 28, 21, DIR_UP, flag=LOCAL_FLAG)
    return {"zone": ZONE_TOHJO}


SHELTER_DOOR = (7, 13)

GATE_GRUNT_UID = 40
GATE_BLUE_UID = 41
GATE_GUIDE_UID = 42
GATE_HOST_FLAG = LOCAL_FLAG + 1
OBJ_GYM_GUIDE = 187


def patch_gate(scripts, texts, entities, connected=False) -> dict:
    zone = ZonePatch(scripts, texts, entities, GATE, (k for k in STRINGS if k.startswith("GATE_G") or
                                                      k.startswith("GATE_BLUE") or k == "GATE_BALLS_FLICKER_TEXT"))

    def init(sb: KantoScript) -> None:
        _show_when(sb, LOCAL_FLAG, CHAPTER_HO_OH, CHAPTER_HO_OH)
        sb.flag_set(GATE_HOST_FLAG)
        _show_in_postgame(sb, GATE_HOST_FLAG)
        if connected:
            sb.if_chapter(CMP_LT, CHAPTER_KANTO, "early")
            sb.flag_reset(GATE_HOST_FLAG)
            sb.label("early")
        _arm_scene(sb, CHAPTER_HO_OH)
        sb.halt()

    def host(sb: KantoScript) -> None:
        sb.talk()
        if connected:
            sb.narrate(zone.msg["directions"])
            sb.finish()
            return
        sb.note("GATE_GYM_TEXT")
        sb.list_menu_top_right(0x8020, y=1, cancellable=1)
        for gym in KANTO_GYMS:
            sb.list_menu_add(sb.msg[f"GATE_GYM_{gym.leader}"], gym.zone)
        sb.list_menu_show()
        for gym in KANTO_GYMS:
            sb.work_cmp_const(0x8020, gym.zone)
            sb.jump_if(CMP_EQ, gym.leader)
        sb.finish()
        for gym in KANTO_GYMS:
            sb.label(gym.leader)
            x, z = SHELTER_DOOR if gym.zone == ZONE_SHELTER else (gym.x, gym.z + 3)
            sb.warp(gym.zone, x, z, DIR_UP)

    def scene(sb: KantoScript) -> None:
        _scene_start(sb)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_UP, 1))
        sb.moves(GATE_GRUNT_UID, (MOV_EXMARK, 1), walk_cmd(DIR_DOWN, 1))
        sb.bgm(BGM_TROUBLE)
        sb.line("GATE_GRUNT_PRE_TEXT", GATE_GRUNT_UID)
        sb.se_play(SE_BALLS_OFF)
        sb.sleep(16)
        sb.se_play(SE_BALLS_ON)
        sb.note("GATE_BALLS_FLICKER_TEXT")
        sb.moves(GATE_GRUNT_UID, (MOV_ELLIPSIS, 1))
        sb.line("GATE_GRUNT_HUH_TEXT", GATE_GRUNT_UID)
        sb.run_trainer_battle(TRAINER_GATE_GRUNT, "lost")
        sb.bgm_end(1)
        sb.se_play(SE_CRASH)
        sb.camera_shake(amp_y=4, period=2, steps=6)
        sb.moves(GATE_GRUNT_UID, (MOV_EXMARK, 1), face_cmd(DIR_UP))
        sb.line("GATE_GRUNT_POST_TEXT", GATE_GRUNT_UID)
        sb.actor_new(19, 23, DIR_DOWN, GATE_BLUE_UID, OBJ_BLUE, 0)
        sb.moves(GATE_BLUE_UID, walk_cmd(DIR_DOWN, 3))
        sb.line("GATE_BLUE_TRUCK_TEXT", GATE_BLUE_UID)
        # Blue has the way to Kanto, so he runs around the player and out to Johto.
        sb.choreograph({
            GATE_GRUNT_UID: (
                (MOV_EXMARK, 1), walk_cmd(DIR_LEFT, 1, speed="jog"), walk_cmd(DIR_DOWN, 3, speed="jog"),
                walk_cmd(DIR_RIGHT, 1, speed="jog"), walk_cmd(DIR_DOWN, 2, speed="jog")),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 3), face_cmd(DIR_LEFT), (MOV_WAIT_16F, 1), face_cmd(DIR_DOWN)),
        })
        sb.actor_delete(GATE_GRUNT_UID)
        sb.choreograph({
            GATE_BLUE_UID: (walk_cmd(DIR_DOWN, 2),),
            ACTOR_UID_PLAYER: (face_cmd(DIR_UP),),
        })
        sb.line("GATE_BLUE1_TEXT", GATE_BLUE_UID)
        sb.pokemon_cry(SPECIES_HO_OH)
        sb.line("GATE_BLUE2_TEXT", GATE_BLUE_UID)
        sb.party_heal()
        sb.work_set_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_KANTO)
        if connected:
            sb.choreograph({
                GATE_BLUE_UID: (walk_cmd(DIR_UP, 9), walk_cmd(DIR_RIGHT, 9)),
                ACTOR_UID_PLAYER: ((MOV_WAIT_8F, 1), walk_cmd(DIR_UP, 10), walk_cmd(DIR_RIGHT, 7)),
            })
            sb.actor_delete(GATE_BLUE_UID)
            sb.note("east")
            sb.end()
        else:
            sb.choreograph({
                GATE_BLUE_UID: (walk_cmd(DIR_UP, 6),),
                ACTOR_UID_PLAYER: ((MOV_WAIT_8F, 1), walk_cmd(DIR_UP, 6)),
            })
            sb.warp(ZONE_SHELTER, *SHELTER_DOOR, DIR_UP)
        sb.label("lost")
        sb.call_trainer_lose()
        sb.halt()

    if connected:
        directions = ("Route 22 leads east to Viridian.[PAGE]"
                      "Press L on the Town Map to\nswitch between Kanto and Johto.")
        texts[zone.txt], (zone.msg["east"], zone.msg["directions"], blocked) = _append_texts(texts[zone.txt], (
            "Take Route 22 east to Viridian.\nMeet Blue at the Gym.", directions, "Team Rocket has blocked the road\nto Viridian City.",
        ))
        # The original east guard turns everyone back, even after Blue clears the road.
        table = parse_entity_table(entities[zone.ent])
        table["triggers"] = [t for t in table["triggers"] if struct.unpack_from("<H", t, 10)[0] != 22]
        entities[zone.ent] = build_entity_table(table)

    zone.on_enter(init, scene=zone.add(scene))
    zone.npc(GATE_GRUNT_UID, OBJ_ROCKET_GRUNT, 19, 26, DIR_DOWN, flag=LOCAL_FLAG)
    if connected:
        def east(sb):
            _if_postgame(sb, "open")
            sb.if_chapter(CMP_GE, CHAPTER_KANTO, "open")
            sb.actors_pause()
            sb.narrate(blocked)
            sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_LEFT, 1))
            sb.finish()
            sb.label("open")
            sb.actors_pause()
            sb.flag_set(FLAG_KANTO_MAP)
            sb.warp(ZONE_ROUTE_22, 937, 266, DIR_RIGHT)
        zone.trigger(zone.add(east), 28, 16, 1, 4, work=0)
    zone.npc(GATE_GUIDE_UID, OBJ_GYM_GUIDE, 21, 29, DIR_LEFT, scr=zone.add(host), flag=GATE_HOST_FLAG)
    return {"zone": ZONE_GATE}


# ---------------------------------------------------------------------------
# Chapters 4..8: Viridian Gym
# ---------------------------------------------------------------------------

SHELTER_BLUE, SHELTER_BROCK, SHELTER_ERIKA, SHELTER_JANINE, SHELTER_MISTY, SHELTER_SABRINA, SHELTER_NURSE = range(1, 8)
SHELTER_N = 10


def _emit_rest_and_warp(sb: KantoScript, note: str, zone: int, x: int, z: int, direction: int) -> None:
    """After a loss with no whiteout: rest, say what happened, and go back to safety."""
    sb.party_heal()
    sb.note(note)
    sb.warp(zone, x, z, direction)


KANTO_MEGA_REWARDS = {
    int(r["trainer_id"]): int(r["item_id"])
    for r in json.loads(
        (Path(__file__).resolve().parents[2] / "data/unwritten/mega_stones.json").read_text(encoding="utf-8")
    ).get("kanto_boss_mega_rewards", ())
}


def leader_match(zone: ZonePatch, uid: int, gym: Gym, before: Body | None = None) -> int:
    """A Leader's battle after the true ending. Until then, talking to them runs `before`."""
    index = KANTO_GYMS.index(gym)
    name = gym.leader
    key = f"SHELTER_{name}_MATCH"
    mega_stone = KANTO_MEGA_REWARDS.get(gym.trainer, 0)

    def talk(sb: KantoScript, story: int | None = None) -> None:
        if story is not None:
            _if_postgame(sb, "match")
            sb.jump_abs(story)
            sb.label("match")
        sb.talk()
        if name == "BLUE":
            for flag in FLAG_LEADER_MATCHES[:-1]:
                sb.if_flag(flag, "wait", is_set=False)
        sb.if_flag(FLAG_LEADER_MATCHES[index], "again")
        sb.line(f"{key}_TEXT", uid)
        sb.jump("ask")
        sb.label("again")
        sb.line(f"{key}_WON_TEXT", uid)
        sb.label("ask")
        sb.need_battlers(1, "no")
        sb.ask(f"{key}_ASK_TEXT", "no")
        sb.battle_or("lost", gym.trainer)
        sb.if_flag(FLAG_LEADER_MATCHES[index], "won")
        sb.line(f"{key}_WON_TEXT", uid)
        if mega_stone:
            sb.work_set_const(0x8000, mega_stone)
            sb.work_set_const(0x8001, 1)
            sb.op(OP_CALL_GLOBAL, 0x0AF5)
        sb.flag_set(FLAG_LEADER_MATCHES[index])
        sb.label("won")
        sb.party_heal()
        sb.label("no")
        sb.finish()
        if name == "BLUE":
            sb.label("wait")
            sb.line("SHELTER_BLUE_MATCH_WAIT_TEXT", uid)
            sb.finish()
        sb.label("lost")
        sb.party_heal()
        sb.note("SHELTER_REST_TEXT")
        sb.finish()

    if before is None:
        return zone.add(talk)
    entry = zone.add(before)
    zone.wrap(entry, talk)
    return entry


def _return_to_gate(sb: KantoScript) -> None:
    sb.ask("SHELTER_EXIT_GATE_TEXT", "stay")
    sb.warp(ZONE_GATE, 19, 30, DIR_DOWN)
    sb.label("stay")
    sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_UP, 1))
    sb.finish()


def build_gym(zone: ZonePatch, gym: Gym) -> None:
    def leave(sb: KantoScript) -> None:
        sb.actors_pause()
        _return_to_gate(sb)

    zone.npc(1, gym.obj, gym.x, gym.z, scr=leader_match(zone, 1, gym))
    zone.trigger(zone.add(leave), 0, gym.z + 4, 32, 1, work=WORK_LOCAL_SCENE)


def build_shelter(zone: ZonePatch, connected: bool = False) -> None:
    def init(sb: KantoScript) -> None:
        _show_when(sb, 1, CHAPTER_KANTO, CHAPTER_KANTO)          # Misty leads the way to the plant
        _show_when(sb, 2, CHAPTER_KANTO, CHAPTER_SAFFRON)        # Sabrina stays at Silph Co. afterwards
        _show_when(sb, 4, CHAPTER_SAFFRON, CHAPTER_SAFFRON)      # N, back from the plant
        sb.flag_reset(3)
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_TRUE_ENDING)
        sb.jump_if(CMP_LT, "story")
        for flag in (1, 2, 3, 4):
            sb.flag_set(flag)
        sb.halt()
        sb.label("story")
        _arm_scene(sb, CHAPTER_KANTO, unless=FLAG_SHELTER_INTRO)
        sb.if_chapter(CMP_NE, CHAPTER_KANTO, "placed")
        sb.if_flag(FLAG_SHELTER_INTRO, "placed")
        sb.npc_starts_at(SHELTER_BLUE - 1, 7, 11, DIR_UP)  # he came in just ahead of the player
        sb.label("placed")
        sb.halt()

    def arrival(sb: KantoScript) -> None:
        _scene_start(sb)
        sb.actor_move(SHELTER_BLUE, (walk_cmd(DIR_UP, 5),))
        sb.sleep(8)
        sb.stage_player(7, 8, DIR_UP)
        sb.moves(SHELTER_BLUE, face_cmd(DIR_LEFT), (MOV_WAIT_16F, 1), face_cmd(DIR_DOWN))
        sb.line("SHELTER_BLUE_ARRIVE_TEXT", SHELTER_BLUE)
        sb.moves(SHELTER_BLUE, (MOV_EXMARK, 1))
        sb.line("SHELTER_BLUE_POKEDEX_TEXT", SHELTER_BLUE)
        sb.flag_set(FLAG_SHELTER_INTRO)
        sb.end()

    def by_chapter(uid: int, *steps: tuple[int, str]) -> Body:
        """The line of the last step whose chapter has been reached."""
        def talk(sb: KantoScript) -> None:
            sb.talk()
            for i, (first, key) in enumerate(reversed(steps)):
                sb.if_chapter(CMP_LT, first, f"next_{i}")
                sb.line(key, uid)
                sb.finish()
                sb.label(f"next_{i}")
            sb.finish()
        return talk

    def misty(sb: KantoScript) -> None:
        sb.talk()
        sb.need_battlers(1, "nobody")
        sb.line("SHELTER_MISTY_TEXT", SHELTER_MISTY)
        sb.ask("SHELTER_MISTY_GO_TEXT", "wait")
        sb.follower_recall()
        sb.if_player("x", CMP_EQ, 8, "around")
        sb.moves(SHELTER_MISTY, walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 6))
        sb.jump("follow")
        sb.label("around")
        sb.moves(SHELTER_MISTY, walk_cmd(DIR_DOWN, 1), walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 5))
        sb.label("follow")
        sb.actor_delete(SHELTER_MISTY)
        sb.stage_player(8, 14, DIR_DOWN)
        sb.warp(ZONE_PLANT, 12, 20, DIR_UP)
        sb.label("wait")
        sb.line("SHELTER_MISTY_WAIT_TEXT", SHELTER_MISTY)
        sb.finish()
        sb.label("nobody")
        sb.line("SHELTER_NO_POKEMON_TEXT", SHELTER_MISTY)
        sb.finish()

    def sabrina(sb: KantoScript) -> None:
        sb.talk()
        sb.if_chapter(CMP_GE, CHAPTER_SAFFRON, "ready")
        sb.note("SHELTER_SABRINA_EYES_TEXT")
        sb.finish()
        sb.label("ready")
        sb.line("SHELTER_SABRINA_TEXT", SHELTER_SABRINA)
        sb.ask("SHELTER_SABRINA_GO_TEXT", "wait")
        sb.follower_recall()
        # She leads and N follows her out, whichever side of her the player is on.
        n_out = (MOV_WAIT_16F, 3), walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 10)
        sb.if_player("x", CMP_EQ, 11, "around")
        sb.choreograph({
            SHELTER_SABRINA: (
                walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 3), walk_cmd(DIR_LEFT, 3), walk_cmd(DIR_DOWN, 6)),
            SHELTER_N: n_out,
        })
        sb.jump("follow")
        sb.label("around")
        sb.choreograph({
            SHELTER_SABRINA: (
                walk_cmd(DIR_DOWN, 1), walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 2), walk_cmd(DIR_LEFT, 3),
                walk_cmd(DIR_DOWN, 6)),
            SHELTER_N: n_out,
        })
        sb.label("follow")
        sb.actor_delete(SHELTER_SABRINA)
        sb.actor_delete(SHELTER_N)
        sb.if_player("z", CMP_NE, 7, "clear")
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_UP, 1))  # around the table
        sb.label("clear")
        sb.stage_player(8, 14, DIR_DOWN)
        sb.warp(ZONE_SILPH, 9, 13, DIR_UP)
        sb.label("wait")
        sb.line("SHELTER_SABRINA_WAIT_TEXT", SHELTER_SABRINA)
        sb.finish()

    def nurse(sb: KantoScript) -> None:
        sb.talk()
        _emit_heal_sequence(sb)
        sb.line("SHELTER_NURSE_TEXT", SHELTER_NURSE)
        sb.ask("SHELTER_PC_TEXT", "no_pc")
        sb.open_pc()
        sb.label("no_pc")
        sb.finish()

    def leave(sb: KantoScript) -> None:
        sb.actors_pause()
        if connected:
            sb.flag_set(FLAG_KANTO_MAP)
            sb.warp(ZONE_VIRIDIAN, 1045, 240, DIR_DOWN)
            return
        _if_postgame(sb, "gate")
        sb.ask("SHELTER_EXIT_TEXT", "stay")
        sb.warp(ZONE_NEW_BARK, 218, 240, DIR_LEFT)
        sb.label("gate")
        _return_to_gate(sb)

    zone.on_enter(init, scene=zone.add(arrival))
    blue = KANTO_GYMS[-1]
    zone.npc(SHELTER_BLUE, blue.obj, blue.x, blue.z, scr=leader_match(zone, SHELTER_BLUE, blue, by_chapter(
        SHELTER_BLUE, (0, "SHELTER_BLUE_PLANT_TEXT"), (CHAPTER_SAFFRON, "SHELTER_BLUE_SILPH_TEXT"),
        (CHAPTER_SILPH_DONE, "SHELTER_BLUE_AFTER_TEXT"))))
    zone.npc(SHELTER_BROCK, OBJ_BROCK, 3, 10, flag=3, scr=zone.add(by_chapter(
        SHELTER_BROCK, (0, "SHELTER_BROCK_TEXT"), (CHAPTER_SAFFRON, "SHELTER_BROCK_AWAKE_TEXT"))))
    zone.npc(SHELTER_ERIKA, OBJ_ERIKA, 12, 8, flag=3, scr=zone.add(by_chapter(SHELTER_ERIKA, (0, "SHELTER_ERIKA_TEXT"))))
    zone.npc(SHELTER_JANINE, OBJ_JANINE, 2, 7, flag=3, scr=zone.add(by_chapter(SHELTER_JANINE, (0, "SHELTER_JANINE_TEXT"))))
    zone.npc(SHELTER_MISTY, OBJ_MISTY, 9, 9, scr=zone.add(misty), flag=1)
    zone.npc(SHELTER_SABRINA, OBJ_SABRINA, 12, 6, scr=zone.add(sabrina), flag=2)
    zone.npc(SHELTER_NURSE, OBJ_NURSE, 5, 10, scr=zone.add(nurse))
    zone.npc(SHELTER_N, OBJ_N, 9, 5, scr=zone.add(by_chapter(SHELTER_N, (0, "SHELTER_N_TEXT"))), flag=4)
    zone.trigger(zone.add(leave), 6, 14, 3, 1, work=WORK_LOCAL_SCENE)


# ---------------------------------------------------------------------------
# Chapter 5: Hilbert's side of the wall
# ---------------------------------------------------------------------------

CELL_GUARD_UID, CELL_N_UID, CELL_TRIAD_UID = 1, 2, 3
FLAG_JOIN_UNREADABLE = 1  # unwritten_reunion.h; a flag of this map only
FLAG_HIDE_CELL_GUARD = 2  # also of this map only
CELL_START = (3, 5)  # UNWRITTEN_ESCAPE_START_X/Z in unwritten_fracture.h
CELL_BEDS = tuple((x, z) for x in (4, 5, 7, 8) for z in (4, 6))


def build_cells(zone: ZonePatch) -> None:
    def init(sb: KantoScript) -> None:
        sb.if_flag(FLAG_ESCAPE_GUARD_DONE, "on_duty", is_set=False)
        sb.flag_set(FLAG_HIDE_CELL_GUARD)
        sb.npc_starts_at(CELL_N_UID - 1, 9, 3, DIR_DOWN)
        sb.label("on_duty")
        _arm_scene(sb, CHAPTER_ESCAPE, unless=FLAG_ESCAPE_WOKE)
        sb.halt()

    def wake(sb: KantoScript) -> None:
        _scene_start(sb)
        sb.se_play(SE_BALLS_ON)
        sb.dim(16, 0)  # the blackout next door outlasts the zone change
        sb.note("ESCAPE_WAKE_TEXT")
        sb.moves(ACTOR_UID_PLAYER, face_cmd(DIR_DOWN), (MOV_WAIT_16F, 1))
        sb.note("ESCAPE_HINT_TEXT")
        sb.flag_set(FLAG_ESCAPE_WOKE)
        sb.end()

    def lost(sb: KantoScript) -> None:
        sb.label("lost")
        _emit_rest_and_warp(sb, "ESCAPE_LOSS_TEXT", ZONE_CELLS, *CELL_START, DIR_RIGHT)
        sb.label("nobody")
        sb.note("ESCAPE_NO_POKEMON_TEXT")
        sb.end()

    def guard(sb: KantoScript) -> None:
        sb.talk()
        sb.need_battlers(1, "nobody")
        sb.follower_recall()
        sb.moves(CELL_GUARD_UID, (MOV_EXMARK, 1))
        sb.line("ESCAPE_GUARD_PRE_TEXT", CELL_GUARD_UID)
        sb.battle_or("lost", TRAINER_CELL_GUARD)
        sb.line("ESCAPE_GUARD_POST_TEXT", CELL_GUARD_UID)
        sb.player_get_pos(0x8010, 0x8011)
        sb.work_cmp_const(0x8010, 10)
        sb.jump_if(CMP_NE, "clear")
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_DOWN, 1), face_cmd(DIR_LEFT))  # was between him and the door
        sb.label("clear")
        sb.moves(CELL_GUARD_UID, walk_cmd(DIR_RIGHT, 2))
        sb.actor_delete(CELL_GUARD_UID)
        sb.flag_set(FLAG_HIDE_CELL_GUARD)
        sb.flag_set(FLAG_ESCAPE_GUARD_DONE)
        sb.moves(CELL_N_UID, (MOV_EXMARK, 1), walk_cmd(DIR_DOWN, 3), walk_cmd(DIR_LEFT, 1))
        sb.line("ESCAPE_N1_TEXT", CELL_N_UID)
        sb.moves(CELL_N_UID, (MOV_ELLIPSIS, 1))
        sb.line("ESCAPE_N2_TEXT", CELL_N_UID)
        sb.moves(CELL_N_UID, walk_cmd(DIR_UP, 2), face_cmd(DIR_DOWN))
        sb.end()
        lost(sb)

    def n_talk(sb: KantoScript) -> None:
        sb.talk()
        sb.line("ESCAPE_N_TALK_TEXT", CELL_N_UID)
        sb.finish()

    def door(sb: KantoScript) -> None:
        sb.if_flag(FLAG_ESCAPE_GUARD_DONE, "open", is_set=True)
        sb.halt()
        sb.label("open")
        sb.actors_pause()
        sb.need_battlers(1, "nobody_door")
        sb.follower_recall()
        sb.stage_player(10, 5, DIR_RIGHT)
        sb.white_out()
        sb.actor_new(11, 5, DIR_LEFT, CELL_TRIAD_UID, OBJ_SHADOW_TRIAD, 0)
        sb.bgm(BGM_SHADOW_TRIAD)
        sb.white_in()
        sb.moves(ACTOR_UID_PLAYER, (MOV_EXMARK, 1))
        sb.line("ESCAPE_TRIAD_PRE_TEXT", CELL_TRIAD_UID)
        sb.moves(CELL_N_UID, walk_cmd(DIR_DOWN, 2), face_cmd(DIR_RIGHT))
        sb.line("ESCAPE_N3_TEXT", CELL_N_UID)
        sb.battle_or("lost", TRAINER_CELL_TRIAD)
        sb.line("ESCAPE_TRIAD_POST_TEXT", CELL_TRIAD_UID)
        sb.white_out()
        sb.actor_delete(CELL_TRIAD_UID)
        sb.bgm_end()
        sb.white_in()
        sb.party_heal()
        sb.flag_reset(FLAG_JOIN_UNREADABLE)
        sb.choreograph({
            ACTOR_UID_PLAYER: (walk_cmd(DIR_RIGHT, 2),),
            CELL_N_UID: ((MOV_WAIT_8F, 1), walk_cmd(DIR_RIGHT, 2)),
        })
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, ACTION_ESCAPE_JOIN)
        sb.if_chapter(CMP_EQ, CHAPTER_ESCAPE, "refused")
        sb.finish()
        sb.label("refused")
        sb.if_flag(FLAG_JOIN_UNREADABLE, "unreadable")
        sb.note("ESCAPE_BOXES_FULL_TEXT")
        sb.jump("back")
        sb.label("unreadable")
        sb.note("ESCAPE_UNREADABLE_TEXT")
        sb.label("back")
        sb.moves(CELL_N_UID, walk_cmd(DIR_LEFT, 2), walk_cmd(DIR_UP, 2), face_cmd(DIR_DOWN))
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_LEFT, 3))
        sb.end()
        sb.label("nobody_door")
        sb.note("ESCAPE_NO_POKEMON_TEXT")
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_LEFT, 1))
        sb.finish()
        lost(sb)

    def terminal(sb: KantoScript) -> None:
        sb.actors_pause()
        sb.ask("ESCAPE_TERMINAL_TEXT", "no")
        sb.open_pc()
        sb.label("no")
        sb.finish()

    def bed(sb: KantoScript) -> None:
        sb.actors_pause()
        sb.ask("ESCAPE_BED_TEXT", "no")
        _emit_heal_sequence(sb)
        sb.note("ESCAPE_RESTED_TEXT")
        sb.label("no")
        sb.finish()

    zone.on_enter(init, scene=zone.add(wake))
    zone.npc(CELL_GUARD_UID, OBJ_ROCKET_GRUNT, 9, 5, DIR_LEFT, scr=zone.add(guard), flag=FLAG_HIDE_CELL_GUARD)
    zone.npc(CELL_N_UID, OBJ_N, 10, 2, DIR_DOWN, scr=zone.add(n_talk))
    zone.trigger(zone.add(door), 10, 2, 1, 8, chapter=CHAPTER_ESCAPE)
    zone.inspect(zone.add(terminal), 2, 8)
    bed_scr = zone.add(bed)
    for x, z in CELL_BEDS:
        zone.inspect(bed_scr, x, z)


# ---------------------------------------------------------------------------
# Chapters 4, 6 and 7: the Power Plant's generator hall
# ---------------------------------------------------------------------------

PLANT_MISTY_UID, PLANT_SURGE_UID, PLANT_GUARD_UID, PLANT_PROTON_UID, PLANT_N_UID = 1, 2, 3, 4, 5
PLANT_JOINER_UID = 6
PLANT_ENTRY = (12, 18)  # UNWRITTEN_JOIN_X/Z in unwritten_fracture.h


def build_plant(zone: ZonePatch, connected=False) -> None:
    def init(sb: KantoScript) -> None:
        _show_when(sb, 1, CHAPTER_KANTO, CHAPTER_KANTO)      # the guard
        _show_when(sb, 2, CHAPTER_JOINED, CHAPTER_JOINED)    # Proton
        _show_when(sb, 3, CHAPTER_JOINED, CHAPTER_JOINED)    # N goes ahead to Viridian City
        _show_when(sb, 4, CHAPTER_KANTO, CHAPTER_SAFFRON)    # Misty and Lt. Surge
        _arm_scene(sb, CHAPTER_KANTO)
        _arm_scene(sb, CHAPTER_JOINED, unless=FLAG_JOIN_SEEN)
        # Whoever walks in with the player starts at the door.
        sb.if_chapter(CMP_EQ, CHAPTER_KANTO, "misty")
        sb.if_chapter(CMP_NE, CHAPTER_JOINED, "placed")
        sb.if_flag(FLAG_JOIN_SEEN, "placed")
        sb.npc_starts_at(PLANT_N_UID - 1, 13, 21, DIR_UP)
        sb.halt()
        sb.label("misty")
        sb.npc_starts_at(PLANT_MISTY_UID - 1, 12, 19, DIR_UP)
        sb.label("placed")
        sb.halt()

    def scene(sb: KantoScript) -> None:
        _scene_start(sb)
        sb.if_chapter(CMP_GE, CHAPTER_JOINED, "reunion")

        # Lights out
        sb.moves(PLANT_MISTY_UID, walk_cmd(DIR_UP, 1), walk_cmd(DIR_LEFT, 2), face_cmd(DIR_RIGHT))
        sb.stage_player(12, 18, DIR_UP)
        sb.line("PLANT_SURGE1_TEXT", PLANT_SURGE_UID)
        sb.moves(PLANT_GUARD_UID, (MOV_EXMARK, 1), face_cmd(DIR_RIGHT), (MOV_WAIT_16F, 1), face_cmd(DIR_DOWN))
        sb.line("PLANT_GUARD_PRE_TEXT", PLANT_GUARD_UID)
        sb.battle_or("lost", TRAINER_PLANT_GUARD)
        sb.line("PLANT_GUARD_POST_TEXT", PLANT_GUARD_UID)
        sb.moves(PLANT_GUARD_UID, walk_cmd(DIR_LEFT, 1, speed="jog"), walk_cmd(DIR_DOWN, 4, speed="jog"))
        sb.actor_delete(PLANT_GUARD_UID)
        sb.flag_set(1)
        sb.line("PLANT_SURGE2_TEXT", PLANT_SURGE_UID)
        sb.bgm_silence()
        sb.se_play(SE_POWER_DOWN)
        sb.dim(0, 6)
        sb.sleep(20)
        sb.note("PLANT_DARK_TEXT")
        sb.se_play(SE_BALLS_ON)
        sb.dim(6, 16)
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, ACTION_ESCAPE_BEGIN)
        sb.if_chapter(CMP_NE, CHAPTER_ESCAPE, "not_begun")
        sb.finish()
        sb.label("not_begun")  # full boxes, or save.sav could not be read or written: nothing has changed
        sb.dim(16, 0)
        sb.warp(ZONE_SHELTER, 7, 11, DIR_UP)
        sb.label("lost")
        _emit_rest_and_warp(sb, "SHELTER_LOSS_TEXT", ZONE_SHELTER, 7, 11, DIR_UP)

        # Together again. The one who isn't being played walks in with N.
        sb.label("reunion")
        sb.bgm(BGM_N)
        sb.actor_new(11, 21, DIR_UP, PLANT_JOINER_UID, OBJ_HILBERT, 0)
        sb.choreograph({
            PLANT_N_UID: (walk_cmd(DIR_UP, 4), face_cmd(DIR_LEFT)),
            PLANT_JOINER_UID: ((MOV_WAIT_16F, 1), walk_cmd(DIR_UP, 3), face_cmd(DIR_RIGHT)),
            ACTOR_UID_PLAYER: (face_cmd(DIR_DOWN), (MOV_EXMARK, 1)),
        })
        sb.moves(PLANT_N_UID, hop_in_place_cmd(DIR_DOWN))
        sb.line("JOIN_N1_TEXT", PLANT_N_UID)
        sb.moves(ACTOR_UID_PLAYER, face_cmd(DIR_LEFT))
        sb.moves(PLANT_JOINER_UID, (MOV_ELLIPSIS, 1))
        sb.moves(ACTOR_UID_PLAYER, (MOV_WAIT_16F, 1), hop_in_place_cmd(DIR_LEFT))
        sb.op(OP_ME_PLAY, ME_JOINED)
        sb.note("JOIN_NOTICE_TEXT")
        sb.op(OP_ME_WAIT)
        sb.moves(PLANT_JOINER_UID, walk_cmd(DIR_RIGHT, 1))
        sb.actor_delete(PLANT_JOINER_UID)
        sb.moves(PLANT_N_UID, face_cmd(DIR_UP), (MOV_WAIT_16F, 1), face_cmd(DIR_LEFT))
        sb.line("JOIN_N2_TEXT", PLANT_N_UID)
        sb.flag_set(FLAG_JOIN_SEEN)
        sb.bgm_end()
        sb.end()

    def talk_line(key: str, uid: int) -> Body:
        def talk(sb: KantoScript) -> None:
            sb.talk()
            sb.line(key, uid)
            sb.finish()
        return talk

    def misty(sb: KantoScript) -> None:
        sb.talk()
        _emit_heal_sequence(sb)
        sb.line("PLANT_MISTY_TEXT", PLANT_MISTY_UID)
        sb.finish()

    def surge(sb: KantoScript) -> None:
        sb.talk()
        sb.parent_actor_msg(sb.msg["PLANT_SURGE_PC_TEXT"])
        sb.yes_no(0x8020)
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "no")
        sb.open_pc()
        sb.label("no")
        sb.finish()

    def proton(sb: KantoScript) -> None:
        sb.talk()
        sb.need_battlers(1, "nobody")
        sb.follower_recall()
        sb.moves(PLANT_PROTON_UID, (MOV_EXMARK, 1), hop_in_place_cmd(DIR_DOWN))
        sb.line("PLANT_PROTON_PRE_TEXT", PLANT_PROTON_UID)
        sb.battle_or("lost", TRAINER_PLANT_PROTON)
        sb.line("PLANT_PROTON_POST_TEXT", PLANT_PROTON_UID)
        # He runs for the door on the side the player isn't on, and the player goes back around to the console.
        sb.if_player("x", CMP_GE, 13, "right_side")
        sb.moves(PLANT_PROTON_UID, walk_cmd(DIR_RIGHT, 3, speed="jog"), walk_cmd(DIR_DOWN, 6, speed="jog"))
        sb.actor_delete(PLANT_PROTON_UID)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 4), walk_cmd(DIR_RIGHT, 2), face_cmd(DIR_UP))
        sb.jump("console")
        sb.label("right_side")
        sb.moves(PLANT_PROTON_UID, walk_cmd(DIR_LEFT, 3, speed="jog"), walk_cmd(DIR_DOWN, 6, speed="jog"))
        sb.actor_delete(PLANT_PROTON_UID)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_RIGHT, 2), walk_cmd(DIR_DOWN, 4), walk_cmd(DIR_LEFT, 3), face_cmd(DIR_UP))
        sb.label("console")
        sb.party_heal()
        sb.bgm_silence()
        sb.moves(PLANT_N_UID, walk_cmd(DIR_UP, 1))
        sb.note("PLANT_NOTES_TEXT")
        sb.se_play(SE_POWER_DOWN)
        sb.camera_shake(amp_y=3, period=2, steps=6)
        sb.note("PLANT_KANTO_WAKES_TEXT")
        sb.bgm(BGM_LEADERS_UNITE)
        sb.pokemon_cry(SPECIES_PIDGEOT)
        sb.pokemon_cry(SPECIES_SNORLAX)
        sb.moves(PLANT_N_UID, hop_in_place_cmd(DIR_LEFT), (MOV_MUSIC_NOTE, 1))
        sb.moves(ACTOR_UID_PLAYER, face_cmd(DIR_RIGHT))
        sb.line("PLANT_N_WAKES_TEXT", PLANT_N_UID)
        sb.line("PLANT_SURGE_DONE_TEXT", PLANT_SURGE_UID)
        sb.choreograph({
            PLANT_N_UID: (walk_cmd(DIR_DOWN, 5),),
            ACTOR_UID_PLAYER: ((MOV_WAIT_16F, 1), face_cmd(DIR_DOWN)),
        })
        sb.actor_delete(PLANT_N_UID)
        sb.flag_set(3)
        sb.work_set_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SAFFRON)
        sb.bgm_end()
        sb.end()
        sb.label("nobody")
        sb.line("PLANT_SURGE_PC_TEXT", PLANT_SURGE_UID)
        sb.finish()
        sb.label("lost")
        _emit_rest_and_warp(sb, "SHELTER_REST_TEXT", ZONE_PLANT, *PLANT_ENTRY, DIR_UP)

    def notes(sb: KantoScript) -> None:
        sb.actors_pause()
        sb.if_chapter(CMP_LT, CHAPTER_SAFFRON, "no")
        sb.note("PLANT_NOTES_TEXT")
        sb.label("no")
        sb.finish()

    def leave(sb: KantoScript) -> None:
        sb.actors_pause()
        sb.if_chapter(CMP_GE, CHAPTER_SAFFRON, "out")
        sb.line("JOIN_N2_TEXT", PLANT_N_UID)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_UP, 1))
        sb.finish()
        sb.label("out")
        if connected:
            sb.warp(ZONE_ROUTE_10, 1423, 185, DIR_DOWN)  # Route 10, outside the plant
        else:
            sb.warp(ZONE_SHELTER, *SHELTER_DOOR, DIR_UP)

    zone.on_enter(init, scene=zone.add(scene))
    zone.npc(PLANT_MISTY_UID, OBJ_MISTY, 10, 18, DIR_RIGHT, scr=zone.add(misty), flag=4)
    zone.npc(PLANT_SURGE_UID, OBJ_SURGE, 14, 15, DIR_LEFT, scr=zone.add(surge), flag=4)
    zone.npc(PLANT_GUARD_UID, OBJ_ROCKET_GRUNT, 12, 16, DIR_DOWN, flag=1)
    zone.npc(PLANT_PROTON_UID, OBJ_PROTON, 12, 12, DIR_UP, scr=zone.add(proton), flag=2)
    zone.npc(PLANT_N_UID, OBJ_N, 13, 17, DIR_DOWN, scr=zone.add(talk_line("JOIN_N_TALK_TEXT", PLANT_N_UID)), flag=3)
    leave_scr, notes_scr = zone.add(leave), zone.add(notes)
    for chapter in range(CHAPTER_JOINED, CHAPTER_SILPH_DONE + 2):
        zone.trigger(leave_scr, 11, 20, 3, 1, chapter=chapter)
    for x in (11, 12, 13):
        zone.inspect(notes_scr, x, 15)


# ---------------------------------------------------------------------------
# Chapters 7 and 8: Silph Co., today and three years ago
# ---------------------------------------------------------------------------

SILPH_GRUNT_UID, SILPH_GIOVANNI_UID, SILPH_COLRESS_UID, SILPH_N_UID, SILPH_SABRINA_UID = 1, 2, 3, 4, 5
SILPH_PORTAL = (11, 6)


def build_silph(zone: ZonePatch) -> None:
    def init(sb: KantoScript) -> None:
        for flag in (1, 2, 3):
            sb.flag_set(flag)
        sb.if_chapter(CMP_EQ, CHAPTER_SILPH_DONE, "after")
        sb.if_flag(FLAG_SILPH_DOOR_OPEN, "open")
        sb.npc_starts_at(SILPH_COLRESS_UID - 1, 10, 11, DIR_UP)
        sb.npc_starts_at(SILPH_N_UID - 1, 10, 13, DIR_UP)
        sb.flag_reset(2)
        sb.if_flag(FLAG_SILPH_GRUNT_DONE, "done")
        sb.flag_reset(1)
        sb.jump("done")
        sb.label("after")
        sb.npc_starts_at(SILPH_SABRINA_UID - 1, 11, 9, DIR_UP)  # in view, behind the player
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.label("open")
        sb.flag_reset(3)
        sb.label("done")
        sb.halt()

    def grunt(sb: KantoScript) -> None:
        sb.if_flag(FLAG_SILPH_GRUNT_DONE, "gone")
        sb.begin()
        sb.stage_player(10, 10, DIR_UP)
        sb.moves(SILPH_GRUNT_UID, (MOV_EXMARK, 1), walk_cmd(DIR_DOWN, 1))
        sb.line("SILPH_GRUNT_PRE_TEXT", SILPH_GRUNT_UID)
        sb.battle_or("lost", TRAINER_SILPH_GRUNT)
        sb.line("SILPH_GRUNT_POST_TEXT", SILPH_GRUNT_UID)
        sb.moves(SILPH_GRUNT_UID, walk_cmd(DIR_RIGHT, 1, speed="jog"), walk_cmd(DIR_DOWN, 5, speed="jog"))
        sb.actor_delete(SILPH_GRUNT_UID)
        sb.flag_set(1)
        sb.flag_set(FLAG_SILPH_GRUNT_DONE)
        sb.party_heal()
        sb.end()
        sb.label("gone")
        sb.halt()
        sb.label("lost")
        _emit_rest_and_warp(sb, "SHELTER_LOSS_TEXT", ZONE_SHELTER, 7, 11, DIR_UP)

    def enter_offer(sb: KantoScript) -> None:
        sb.need_battlers(2, "two")
        sb.ask("SILPH_ENTER_TEXT", "stay")
        sb.follower_recall()
        sb.stage_player(*SILPH_PORTAL, DIR_UP)
        sb.white_out()
        sb.warp(ZONE_SILPH_PAST, *SILPH_PORTAL, DIR_UP)
        sb.label("two")
        sb.note("SILPH_TWO_TEXT")
        sb.label("stay")

    def giovanni(sb: KantoScript) -> None:
        sb.if_flag(FLAG_SILPH_DOOR_OPEN, "gone")
        sb.begin()
        sb.stage_player(11, 7, DIR_UP)
        sb.moves(SILPH_GIOVANNI_UID, face_cmd(DIR_DOWN))
        sb.line("SILPH_GIOVANNI_TEXT", SILPH_GIOVANNI_UID)
        sb.white_out()
        sb.sleep(20)
        sb.bgm(BGM_SNOW, 20)
        sb.white_in()
        sb.note("SILPH_DOOR_TEXT")
        sb.moves(SILPH_GIOVANNI_UID, walk_cmd(DIR_DOWN, 1, speed="slow"))
        sb.white_out()
        sb.actor_delete(SILPH_GIOVANNI_UID)
        sb.flag_reset(3)
        sb.actor_add(SILPH_COLRESS_UID)
        sb.actor_add(SILPH_N_UID)
        sb.white_in()
        sb.choreograph({
            SILPH_COLRESS_UID: (walk_cmd(DIR_UP, 6, speed="jog"), face_cmd(DIR_RIGHT)),
            # Follow Colress past the chair at (12, 8), then cross above Rosa.
            SILPH_N_UID: (
                walk_cmd(DIR_UP, 7, speed="jog"),
                walk_cmd(DIR_RIGHT, 2, speed="jog"),
                face_cmd(DIR_LEFT),
            ),
        })
        sb.moves(SILPH_COLRESS_UID, walk_cmd(DIR_DOWN, 1), face_cmd(DIR_RIGHT))
        sb.line("SILPH_COLRESS_TEXT", SILPH_COLRESS_UID)
        sb.moves(SILPH_N_UID, face_cmd(DIR_DOWN), (MOV_WAIT_16F, 1), face_cmd(DIR_LEFT))
        sb.line("SILPH_N_TEXT", SILPH_N_UID)
        sb.flag_set(FLAG_SILPH_DOOR_OPEN)
        sb.party_heal()
        enter_offer(sb)
        sb.bgm_end()
        sb.end()
        sb.label("gone")
        sb.halt()

    def door(sb: KantoScript) -> None:
        sb.if_flag(FLAG_SILPH_DOOR_OPEN, "open")
        sb.halt()
        sb.label("open")
        sb.actors_pause()
        enter_offer(sb)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_DOWN, 1))
        sb.finish()

    def hold(sb: KantoScript) -> None:
        sb.talk()
        sb.line("SILPH_HOLD_TEXT", SILPH_COLRESS_UID)
        enter_offer(sb)
        sb.finish()

    def n_talk(sb: KantoScript) -> None:
        sb.talk()
        sb.line("SILPH_N_TEXT", SILPH_N_UID)
        sb.finish()

    def sabrina(sb: KantoScript) -> None:
        sb.talk()
        sb.ask("SILPH_EXIT_TEXT", "stay")
        sb.warp(ZONE_SHELTER, 7, 11, DIR_UP)
        sb.label("stay")
        sb.finish()

    def after(sb: KantoScript) -> None:
        _scene_start(sb)
        sb.moves(ACTOR_UID_PLAYER, walk_cmd(DIR_DOWN, 1))
        sb.moves(SILPH_SABRINA_UID, (MOV_WAIT_16F, 1))
        sb.line("AFTER_SABRINA_TEXT", SILPH_SABRINA_UID)
        sb.moves(ACTOR_UID_PLAYER, face_cmd(DIR_UP))
        sb.moves(SILPH_COLRESS_UID, face_cmd(DIR_DOWN), (MOV_ELLIPSIS, 1))
        sb.line("AFTER_COLRESS_TEXT", SILPH_COLRESS_UID)
        sb.bgm(BGM_EPILOGUE, 30)
        sb.actor_new(11, 5, DIR_RIGHT, 20, OBJ_CELEBI, 0)
        sb.pokemon_cry(SPECIES_CELEBI)
        sb.moves(SILPH_N_UID, face_cmd(DIR_LEFT))
        sb.line("AFTER_N_TEXT", SILPH_N_UID)
        # Round the partition at (8, 10) and pass west of the chair at (7, 6).
        to_elevator = (walk_cmd(DIR_LEFT, 3), walk_cmd(DIR_UP, 1), walk_cmd(DIR_LEFT, 2))
        sb.choreograph({
            SILPH_SABRINA_UID: (
                walk_cmd(DIR_DOWN, 1), *to_elevator, walk_cmd(DIR_UP, 6), walk_cmd(DIR_RIGHT, 1), walk_cmd(DIR_UP, 1),
            ),
            ACTOR_UID_PLAYER: (walk_cmd(DIR_DOWN, 3), *to_elevator, walk_cmd(DIR_UP, 7)),
            SILPH_N_UID: (
                (MOV_WAIT_8F, 1), walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 4),
                *to_elevator, walk_cmd(DIR_UP, 5), walk_cmd(DIR_RIGHT, 1), walk_cmd(DIR_UP, 1),
            ),
            20: ((MOV_WAIT_16F, 1), walk_cmd(DIR_DOWN, 5), *to_elevator, walk_cmd(DIR_UP, 6)),
        })
        sb.dim(0, 6)
        sb.note("TRAIN_RIDE1_TEXT")
        sb.note("TRAIN_RIDE2_TEXT")
        sb.dim(6, 16)
        sb.warp(ZONE_STATION, 14, 20, DIR_DOWN)

    zone.on_enter(init, scene=zone.add(after))
    zone.npc(SILPH_GRUNT_UID, OBJ_ROCKET_GRUNT, 10, 8, DIR_DOWN, flag=1)
    zone.npc(SILPH_GIOVANNI_UID, OBJ_GIOVANNI, 11, 5, DIR_DOWN, flag=2)
    zone.npc(SILPH_COLRESS_UID, OBJ_COLRESS, 10, 6, DIR_RIGHT, scr=zone.add(hold), flag=3)
    zone.npc(SILPH_N_UID, OBJ_N, 12, 6, DIR_LEFT, scr=zone.add(n_talk), flag=3)
    zone.npc(SILPH_SABRINA_UID, OBJ_SABRINA, 8, 13, DIR_RIGHT, scr=zone.add(sabrina))
    zone.trigger(zone.add(grunt), 6, 11, 7, 1, chapter=CHAPTER_SAFFRON)
    zone.trigger(zone.add(giovanni), 10, 7, 3, 1, chapter=CHAPTER_SAFFRON)
    zone.trigger(zone.add(door), *SILPH_PORTAL, chapter=CHAPTER_SAFFRON)


PAST_OLD_UID, PAST_YOUNG_UID, PAST_HILBERT_UID, PAST_ROSA_UID, PAST_CELEBI_UID = 1, 2, 3, 4, 5


def build_silph_past(zone: ZonePatch) -> None:
    def init(sb: KantoScript) -> None:
        sb.flag_set(1)
        sb.flag_set(2)
        sb.work_cmp_const(WORK_PLAYING_HILBERT, 1)
        sb.jump_if(CMP_EQ, "hilbert")
        sb.flag_reset(1)
        sb.jump("done")
        sb.label("hilbert")
        sb.flag_reset(2)
        sb.label("done")
        _arm_scene(sb, CHAPTER_SAFFRON)
        sb.halt()

    def scene(sb: KantoScript) -> None:
        _scene_start(sb)
        sb.camera_take_control()
        sb.camera_pan(11, 4.5, frames=40, distance=SHOT_STANDARD)
        sb.line("PAST_YOUNG1_TEXT", PAST_YOUNG_UID)
        sb.line("PAST_OLD1_TEXT", PAST_OLD_UID)
        sb.moves(PAST_YOUNG_UID, face_cmd(DIR_LEFT), (MOV_WAIT_16F, 2))
        sb.bgm_silence(30)
        sb.note("PAST_PAUSE_TEXT")
        sb.moves(PAST_YOUNG_UID, face_cmd(DIR_DOWN), (MOV_EXMARK, 1))
        sb.line("PAST_YOUNG2_TEXT", PAST_YOUNG_UID)
        sb.moves(PAST_OLD_UID, face_cmd(DIR_DOWN))
        sb.bgm(BGM_GIOVANNI)
        sb.line("PAST_OLD2_TEXT", PAST_OLD_UID)
        sb.moves(PAST_YOUNG_UID, walk_cmd(DIR_LEFT, 2), walk_cmd(DIR_DOWN, 3), face_cmd(DIR_DOWN))
        sb.camera_release(16)
        sb.trainer_battle(TRAINER_GIOVANNI_TODAY, TRAINER_GIOVANNI_PAST)
        sb.battle_is_victory(0x8010)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "lost")
        sb.trainer_battle_end()
        sb.party_heal()
        sb.moves(PAST_YOUNG_UID, (MOV_ELLIPSIS, 1), face_cmd(DIR_RIGHT))
        sb.moves(PAST_OLD_UID, face_cmd(DIR_LEFT))
        sb.line("PAST_YOUNG3_TEXT", PAST_YOUNG_UID)
        sb.bgm_silence(60)
        sb.moves(PAST_OLD_UID, (MOV_ELLIPSIS, 1), face_cmd(DIR_UP))
        sb.white_out()
        sb.actor_delete(PAST_OLD_UID)
        sb.white_in()
        sb.pokemon_cry(SPECIES_CELEBI)
        sb.actor_new(11, 5, DIR_DOWN, PAST_CELEBI_UID, OBJ_CELEBI, 0)
        sb.moves(PAST_CELEBI_UID, hop_in_place_cmd(DIR_DOWN))
        sb.note("PAST_CELEBI_TEXT")
        sb.moves(PAST_YOUNG_UID, (MOV_EXMARK, 1), face_cmd(DIR_DOWN))
        sb.note("PAST_STEPS_TEXT")
        sb.note("PAST_RETURN_TEXT")
        sb.work_set_const(UNWRITTEN_WORK_ACT3_CHAPTER, CHAPTER_SILPH_DONE)
        sb.white_out()
        sb.warp(ZONE_SILPH, *SILPH_PORTAL, DIR_UP)
        sb.label("lost")
        sb.call_trainer_lose()  # a gag ending: UNWRITTEN_LOSS_GIOVANNI
        sb.halt()

    zone.on_enter(init, scene=zone.add(scene))
    zone.npc(PAST_OLD_UID, OBJ_GIOVANNI, 11, 5, DIR_UP)
    zone.npc(PAST_YOUNG_UID, OBJ_GIOVANNI, 12, 2, DIR_DOWN)
    zone.npc(PAST_HILBERT_UID, OBJ_HILBERT, 10, 6, DIR_UP, flag=1)
    zone.npc(PAST_ROSA_UID, OBJ_ROSA, 10, 6, DIR_UP, flag=2)


# ---------------------------------------------------------------------------
# Chapter 8: off the Magnet Train
# ---------------------------------------------------------------------------

STATION_N_UID = 40


def train_service(zone: ZonePatch, to_saffron: bool) -> None:
    city = "Saffron" if to_saffron else "Goldenrod"
    prompt = f"Take the Magnet Train to\n{city} City?"
    zone.texts[zone.txt], (msg,) = _append_texts(zone.texts[zone.txt], (prompt,))

    def board(sb: KantoScript, original: int | None = None) -> None:
        if original is not None:
            sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_TRUE_ENDING)
            sb.jump_if_abs(CMP_LT, original)
        sb.talk()
        sb.confirm(msg, "stay")
        sb.follower_recall()
        if to_saffron:
            sb.flag_set(FLAG_KANTO_MAP)
            sb.warp(ZONE_SAFFRON_STATION, 8, 10, DIR_UP)
        else:
            sb.warp(ZONE_STATION, 14, 20, DIR_DOWN)
        sb.label("stay")
        sb.finish()

    if to_saffron:
        zone.wrap(1, board)  # Goldenrod's ticket clerk
    else:
        zone.npc(1, 8650, 5, 7, scr=zone.add(board), flag=LOCAL_FLAG)

        def init(sb: KantoScript) -> None:
            sb.flag_set(LOCAL_FLAG)
            _show_in_postgame(sb, LOCAL_FLAG)
            sb.halt()

        zone.on_enter(init)


def patch_station(scripts, texts, entities, connected=False) -> dict:
    zone = ZonePatch(scripts, texts, entities, STATION, ("TRAIN_N_TEXT",))

    def init(sb: KantoScript) -> None:
        sb.flag_set(LOCAL_FLAG)
        _if_postgame(sb, "done")
        sb.if_chapter(CMP_NE, CHAPTER_SILPH_DONE, "done")
        sb.if_flag(FLAG_TRAIN_SEEN, "done")
        sb.flag_reset(LOCAL_FLAG)
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.label("done")
        sb.halt()

    def scene(sb: KantoScript) -> None:
        _scene_start(sb)
        sb.dim(16, 0)
        sb.moves(STATION_N_UID, (MOV_WAIT_16F, 1), hop_in_place_cmd(DIR_LEFT))
        sb.moves(ACTOR_UID_PLAYER, face_cmd(DIR_RIGHT))
        sb.line("TRAIN_N_TEXT", STATION_N_UID)
        sb.flag_set(FLAG_TRAIN_SEEN)
        sb.moves(STATION_N_UID, walk_cmd(DIR_DOWN, 6))
        sb.actor_delete(STATION_N_UID)
        sb.end()

    zone.on_enter(init, scene=zone.add(scene))
    zone.npc(STATION_N_UID, OBJ_N, 15, 20, DIR_LEFT, flag=LOCAL_FLAG)
    if connected:
        train_service(zone, to_saffron=True)
    return {"zone": ZONE_STATION}


# ---------------------------------------------------------------------------
# New zones
# ---------------------------------------------------------------------------

NEW_ZONE_BUILDERS: dict[int, tuple[Callable[[ZonePatch], None], tuple[str, ...]]] = {
    ZONE_SHELTER: (build_shelter, ("SHELTER_",)),
    ZONE_CELLS: (build_cells, ("ESCAPE_",)),
    ZONE_PLANT: (build_plant, ("PLANT_", "JOIN_", "SHELTER_LOSS_TEXT", "SHELTER_REST_TEXT")),
    ZONE_SILPH: (build_silph, ("SILPH_", "AFTER_", "TRAIN_RIDE", "SHELTER_LOSS_TEXT")),
    ZONE_SILPH_PAST: (build_silph_past, ("PAST_",)),
}


def patch_mistralton_colress(scripts: list[bytes], texts: list[bytes], entities: list[bytes]) -> dict:
    """Act I: Colress, still a stranger, by the mouth of Chargestone Cave. BW1 banks, not Vol. II's."""
    zone = ZonePatch(scripts, texts, entities, MISTRALTON, ("BW1_MISTRALTON_COLRESS_TEXT",))

    def talk(sb: KantoScript) -> None:
        sb.talk()
        sb.line("BW1_MISTRALTON_COLRESS_TEXT", MISTRALTON_COLRESS_UID)
        sb.finish()

    zone.npc(MISTRALTON_COLRESS_UID, OBJ_COLRESS, 101, 307, DIR_RIGHT, scr=zone.add(talk))
    return {"zone": 107}


def patch_chargestone_pokedex(scripts: list[bytes], texts: list[bytes]) -> dict:
    """Act I: the Shadow Triad drop Hilbert in front of N, and his Pokédex gets its corner scratch.

    unwritten_fracture_ui.c draws the scratch once this scene has set BW1 work 0x409B. BW1 banks, not Vol. II's.
    """
    keys = ("BW1_CHARGESTONE_POKEDEX_TEXT",)
    _validate_gen5_line_budget(STRINGS[keys[0]], keys[0])
    texts[CHARGESTONE_TXT], msgs = _append_texts(texts[CHARGESTONE_TXT], (STRINGS[keys[0]],))
    script = bytearray(scripts[CHARGESTONE_SCR])
    delivered = struct.pack("<6H", OP_ACTOR_MSG, MSGFILE_SCRIPT, 1, 3, 3, 0)
    if script[CHARGESTONE_DELIVERED_OFF : CHARGESTONE_DELIVERED_OFF + 12] != delivered:
        raise ValueError("Chargestone Cave's Shadow Triad scene moved")
    base = _align4(script)
    sb = KantoScript(dict(zip(keys, msgs, strict=True)))
    sb.emit(delivered)
    sb.actor_msg_close()
    sb.se_play(SE_CLACK)
    sb.sleep(20)
    sb.note(keys[0])
    sb.ret()
    script += sb.finalize(base)
    struct.pack_into("<Hi3H", script, CHARGESTONE_DELIVERED_OFF, OP_CALL, base - (CHARGESTONE_DELIVERED_OFF + 6), 0, 0, 0)
    scripts[CHARGESTONE_SCR] = bytes(script)
    return {"zone": 195}


def _empty_text_bank() -> bytes:
    return struct.pack("<HHIII", 1, 0, 4, 0, 16) + struct.pack("<I", 4)


def add_new_zones(scripts: list[bytes], texts: list[bytes], entities: list[bytes], zone_data: bytes,
                  place_ids: dict[str, int], *, connected: bool = False) -> bytes:
    """Append the Kanto interiors. Returns the zone table with their headers added."""
    if len(zone_data) != FIRST_NEW_ZONE * ZONE_STRUCT.size:
        raise ValueError(f"Expected {FIRST_NEW_ZONE} zones, got {len(zone_data) // ZONE_STRUCT.size}")
    for files, first, pad in ((scripts, FIRST_NEW_SCRIPT, b"\0" * 4), (texts, FIRST_NEW_TEXT, _empty_text_bank()),
                              (entities, FIRST_NEW_ENTITY, struct.pack("<IBBBBI", 4, 0, 0, 0, 0, 0))):
        if len(files) > first:
            raise ValueError(f"Kanto's first file {first} is taken ({len(files)} files)")
        files.extend(pad for _ in range(first - len(files)))
    out = bytearray(zone_data)
    for zone_id, (source, bgm, place) in NEW_ZONES.items():
        scr, txt, ent = len(scripts), len(texts), len(entities)
        scripts += [struct.pack("<H", 0xFD13) + b"\0\0", b"\0" * 4]
        texts.append(_empty_text_bank())
        entities.append(struct.pack("<IBBBB", 4, 0, 0, 0, 0) + b"\0" * 4)
        ids = (scr, txt, ent)
        if zone_id in NEW_ZONE_BUILDERS:
            build, prefixes = NEW_ZONE_BUILDERS[zone_id]
            patch = ZonePatch(scripts, texts, entities, ids, (k for k in STRINGS if k.startswith(prefixes)))
            if zone_id in (ZONE_SHELTER, ZONE_PLANT):
                build(patch, connected)
            else:
                build(patch)
        else:
            gym = next(g for g in KANTO_GYMS if g.zone == zone_id)
            keys = (f"SHELTER_{gym.leader}_MATCH", "SHELTER_REST_TEXT", "SHELTER_EXIT_GATE_TEXT")
            build_gym(ZonePatch(scripts, texts, entities, ids, (k for k in STRINGS if k.startswith(keys))), gym)
        scripts[scr + 1] = parse_entity_table(entities[ent])["trailer"]
        header = list(ZONE_STRUCT.unpack_from(zone_data, source * ZONE_STRUCT.size))
        header[4:7] = scr, scr + 1, txt
        zone_bgm = bgm
        if connected:
            if zone_id == ZONE_PLANT:
                zone_bgm = BGM_HG_RADIO_TAKEOVER
            elif bgm == BGM_JOHTO_GYM:
                zone_bgm = BGM_HG_GYM
        header[7:11] = [zone_bgm] * 4
        header[12], header[13] = ent, zone_id
        if connected:
            header[13] = {
                ZONE_SHELTER: ZONE_VIRIDIAN,
                ZONE_CELLS: ZONE_ROUTE_10,
                ZONE_PLANT: ZONE_ROUTE_10,
                ZONE_SILPH: ZONE_SAFFRON_CITY,
                ZONE_SILPH_PAST: ZONE_SAFFRON_CITY,
            }.get(zone_id, zone_id)
        header[14] = place_ids[place]
        header[16] &= ~ZONE_ENABLE_ESCAPE_ROPE  # a rope would leave the scene for wherever this Trainer last went indoors
        out += ZONE_STRUCT.pack(*header)
    return bytes(out)


def patch_chasm_return(scripts, texts, entities) -> dict:
    zone = ZonePatch(scripts, texts, entities, (GIANT_CHASM_SCR, GIANT_CHASM_TXT, GIANT_CHASM_ENT), ())
    encounter = 10

    def init(sb: KantoScript) -> None:
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_HILBERT_FOUND)
        sb.jump_if(CMP_NE, "done")
        sb.work_cmp_const(0x4072, 3)
        sb.jump_if(CMP_NE, "done")
        sb.work_set_const(WORK_FOLLOWER, 3)
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.label("done")
        sb.halt()

    zone.on_enter(init, scene=encounter)

    def rematch(sb: KantoScript, old: int) -> None:
        # Resume the original encounter after its approach from the south, including the battle result branches.
        script = scripts[GIANT_CHASM_SCR]
        line = bytes.fromhex("4900 0004 2900 2800 0000 0500 0000")
        battle = struct.pack("<4H", 0x85, 345, 0, 0)
        start = script.index(line, old, script.index(battle, old))
        sb.work_cmp_const(WORK_LOCAL_SCENE, 1)
        sb.jump_if_abs(CMP_NE, old)
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.actors_pause()
        sb.camera_take_control()
        sb.camera_pan(16, 19, frames=18, distance=SHOT_WIDE)
        sb.sleep(45)
        sb.camera_release(18)
        sb.jump_abs(start)

    zone.wrap(encounter, rematch)
    return {"zone": ZONE_GIANT_CHASM_CAVE, "script": encounter}


def patch_zone_bgms(zone_data: bytes) -> bytes:
    """Fix inherited BB2 story-zone BGM headers that conflict with Unwritten's story scoring."""
    out = bytearray(zone_data)
    # Base BB2 sets Bell Tower Roof's map BGM to SEQ_BGM_E_EMOTION (1095) for its own Hilbert reunion;
    # Unwritten uses the roof for S3-08C (Ho-Oh), so restore Bell Tower's theme and stop leaking Emotion.
    roof_hdr = list(ZONE_STRUCT.unpack_from(out, ZONE_ROOF * ZONE_STRUCT.size))
    roof_hdr[7:11] = [BGM_BELL_TOWER] * 4
    ZONE_STRUCT.pack_into(out, ZONE_ROOF * ZONE_STRUCT.size, *roof_hdr)
    return bytes(out)


def apply_kanto(scripts: list[bytes], texts: list[bytes], entities: list[bytes], zone_data: bytes,
                place_ids: dict[str, int], *, connected: bool = False) -> tuple[bytes, dict]:
    zones = list(ZONE_STRUCT.iter_unpack(zone_data))
    for zone_id, ids in ((ZONE_THEATER, THEATER), (ZONE_ROOF, ROOF), (ZONE_NEW_BARK, NEW_BARK), (ZONE_ELM_LAB, ELM_LAB),
                         (ZONE_TOHJO, TOHJO), (ZONE_GATE, GATE), (ZONE_STATION, STATION)):
        if (zones[zone_id][4], zones[zone_id][6], zones[zone_id][12]) != ids:
            raise ValueError(f"Zone {zone_id} links other files than {ids}")
    stats = {
        "theater": patch_theater(scripts, texts, entities),
        "bell_tower_roof": patch_roof(scripts, texts, entities),
        "new_bark": patch_new_bark(scripts, texts, entities, connected),
        "tohjo_falls": patch_tohjo(scripts, texts, entities),
        "reception_gate": patch_gate(scripts, texts, entities, connected),
        "goldenrod_station": patch_station(scripts, texts, entities, connected),
        "chasm_return": patch_chasm_return(scripts, texts, entities),
    }
    over_the_ledge = walk_cmd(DIR_DOWN, 2, speed="jog"), (MOV_JUMP_2_DOWN, 1), walk_cmd(DIR_DOWN, 4, speed="jog")
    _patch_patrol(scripts, texts, entities, zones, ZONE_ROUTE_45, "RT45", TRAINER_RT45_GRUNT, FLAG_CHASE_RT45_DONE,
                  83, 238, DIR_UP, PatrolExit(over_the_ledge, (walk_cmd(DIR_RIGHT, 1, speed="jog"), *over_the_ledge)))
    _patch_patrol(scripts, texts, entities, zones, ZONE_ROUTE_29, "RT29", TRAINER_RT29_GRUNT, FLAG_CHASE_RT29_DONE,
                  178, 241, DIR_LEFT, runs_along(DIR_RIGHT, 12, speed="walk"))  # his feet hurt
    out = patch_zone_bgms(add_new_zones(scripts, texts, entities, zone_data, place_ids, connected=connected))
    stats["new_zones"] = {str(z): name for z, (_, _, name) in NEW_ZONES.items()}
    return out, stats
