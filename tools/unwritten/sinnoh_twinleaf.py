"""Translate the Twinleaf home opening from the pinned Reforged script bank."""

import struct

from tools.story.cinematic_director import (
    BGM_EMOTION, MOV_WAIT_32F, OP_VM_SLEEP, OP_FADE_IN_BLACK, OP_FADE_WAIT, face_cmd, walk_cmd,
)
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_STORY_WORK as OPENING
from tools.unwritten.field_events import entry_offset
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.kanto import LOCAL_FLAG, build_init
from tools.unwritten.sinnoh_scripts import dialogue, gift
from tools.unwritten.sinnoh_actors import ACTOR_BASE, BARRY, SCENE_ACTOR_BASE
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    DIR_RIGHT,
    DIR_LEFT,
    DIR_DOWN,
    DIR_UP,
    CMP_EQ,
    CMP_NE,
    MSGFILE_SCRIPT,
    CMP_GE,
    CMP_LT,
    make_npc_record,
    MOV_EXMARK,
    MOV_WAIT_4F,
    MOV_WAIT_8F,
    MOV_WAIT_16F,
    make_trigger_record,
)

TWINLEAF = 411
RIVAL_HOME = 412
RIVAL_ROOM = 413
DOWNSTAIRS = 414
BEDROOM = 415

# Platinum object 0 is the sole active speaker on each floor.
SPEAKER = 1


def show_during(body, table, first, stop=None, *, scenes=(), on_enter=None):
    """Recompute local actor visibility on every entry, including reloads."""

    def init(sb):
        if on_enter:
            on_enter(sb)
        sb.flag_set(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, first)
        sb.jump_if(CMP_LT, "done")
        if stop is not None:
            sb.work_cmp_const(OPENING, stop)
            sb.jump_if(CMP_GE, "done")
        sb.flag_reset(LOCAL_FLAG)
        sb.label("done")
        sb.halt()

    body, script, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, script)], list(scenes))
    return body


def movement(raw, at, source=0, uid=SPEAKER):
    opcode, actor, rel = struct.unpack_from("<HHi", raw, at)
    if opcode != 94 or actor not in (source, 255):
        raise ValueError("Unexpected Twinleaf movement command")
    pos = at + 8 + rel
    steps = []
    while 0 <= pos <= len(raw) - 4:
        action, count = struct.unpack_from("<HH", raw, pos)
        pos += 4
        if action == 254:
            return uid if actor == source else ACTOR_UID_PLAYER, steps
        if action in (69, 70, 71, 72):
            # Native scripts handle visibility with actor_new/actor_delete
            # and allow scripted movement through occupied tiles.
            continue
        if action < 4:
            steps.append(face_cmd(action))
        elif 8 <= action <= 11:
            steps.append(walk_cmd(action - 8, count, speed="slow"))
        elif 12 <= action <= 15:
            steps.append(walk_cmd(action - 12, count))
        elif 16 <= action <= 19:
            steps.append(walk_cmd(action - 16, count, speed="jog"))
        elif 20 <= action <= 23:
            steps.append(walk_cmd(action - 20, count, speed="dash"))
        elif 32 <= action <= 39:
            steps.append(face_cmd((action - 32) % 4, step_in_place=action >= 36))
        elif action in (60, 61, 62, 63, 65, 66, 75):
            steps.append(
                (
                    {
                        60: MOV_WAIT_4F,
                        61: MOV_WAIT_4F,
                        62: MOV_WAIT_8F,
                        63: MOV_WAIT_16F,
                        65: MOV_WAIT_16F,
                        66: MOV_WAIT_32F,
                        75: MOV_EXMARK,
                    }[action],
                    count,
                )
            )
        else:
            raise ValueError(f"Unexpected Twinleaf movement {action}")
    raise ValueError("Unterminated Twinleaf movement")


def movement_group(sb, raw, offset, actors):
    while raw[offset : offset + 2] == b"\x5e\0":
        source = struct.unpack_from("<H", raw, offset + 2)[0]
        sb.actor_move(*movement(raw, offset, source, actors[source]))
        offset += 8
    if raw[offset : offset + 2] != b"\x5f\0":
        raise ValueError("Missing Platinum movement wait")
    sb.actor_move_wait()


def home_scene(sb, raw, entry, obj):
    # Each trigger sets a constant in VAR_TEMP_0. Resolve its conditional
    # calls at import time so no Platinum scratch variable escapes this scene.
    pos = entry_offset(raw, entry - 1)
    branch = None
    ret = None
    seen = set()
    while 0 <= pos <= len(raw) - 2 and pos not in seen:
        seen.add(pos)
        op = struct.unpack_from("<H", raw, pos)[0]
        pos += 2
        if op == 40:
            work, value = struct.unpack_from("<HH", raw, pos)
            pos += 4
            if work == 0x4000 and value < 4:
                branch = value
            elif (work, value) == (0x40A5, 1):
                sb.work_set_const(OPENING, 2)
            elif work == 0x40A4 and value in (1, 2):
                sb.work_set_const(OPENING, 2 + value)
            else:
                raise ValueError("Unexpected Twinleaf variable")
        elif op == 22:
            pos += 4 + struct.unpack_from("<i", raw, pos)[0]
        elif op == 17:
            work, value, call, cond, rel = struct.unpack_from("<HHHBi", raw, pos)
            if (
                (work, call, cond) != (0x4000, 29, 1)
                or branch is None
                or ret is not None
            ):
                raise ValueError("Unexpected Twinleaf branch")
            pos += 11
            if branch == value:
                ret = pos
                pos += rel
        elif op == 27 and ret is not None:
            pos, ret = ret, None
        elif op == 96:
            sb.actors_pause()
        elif op == 100 and raw[pos : pos + 2] == bytes(2):
            sb.actor_new(*obj[12:14], DIR_LEFT, SPEAKER, BARRY)
            pos += 2
        elif op == 101 and raw[pos : pos + 2] == bytes(2):
            sb.actor_delete(SPEAKER)
            pos += 2
        elif op == 94:
            sb.actor_move(*movement(raw, pos - 2))
            pos += 6
        elif op == 95:
            sb.actor_move_wait()
        elif op == 3 and raw[pos + 2 : pos + 4] == b"\x0c\x80":
            frames = struct.unpack_from("<H", raw, pos)[0]
            sb.emit(struct.pack("<HH", OP_VM_SLEEP, frames))
            pos += 4
        elif op == 205 and raw[pos] in (0, 1):
            sb.emit(struct.pack("<HB", 0x4C, 6))
            pos += 1
        elif op == 206 and raw[pos] in (0, 1):
            pos += 1  # Rival name is resolved in the message bank.
        elif op == 44:
            sb.actor_msg(raw[pos], SPEAKER)
            sb.last_key_wait()
            pos += 1
            if raw[pos : pos + 2] == b"\x31\x00":
                pos += 2
        elif op == 52:
            sb.actor_msg_close()
        elif op == 97:
            sb.finish_all()
            sb.actors_unpause()
        elif op == 2 and ret is None:
            sb.halt()
            return
        elif (op, struct.unpack_from("<H", raw, pos)[0]) in (
            (30, 135),  # Initial greeting is consumed by OPENING.
            (31, 371),
            (30, 371),
            (20, 2042),
            (20, 2043),
            (73, 1539),
            (75, 1539),
        ):
            # Transient actor, staircase animation and sound are local to Platinum.
            pos += 2
        else:
            raise ValueError(f"Unexpected Twinleaf command {op} at {pos - 2}")
    raise ValueError("Invalid Twinleaf control flow")


def bedroom(archive, zone, events, body, text, table):
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    # [HILBERT] is the Gen 5 encoder's slot 6, filled with the current player.
    messages = {
        i: dialogue(
            message_words(bank, i),
            names=("[HILBERT]",) if i == 5 else ("Barry", "[HILBERT]"),
        )
        for i in range(11)
    }

    messages[11] = "The sheets are warm.\nThere’s snow in your hair."
    messages[12] = "Mom: [HILBERT]? You’re shaking!\nWas it that mountain again?"
    messages[13] = "Mom: Here. I warmed your socks\non the radiator, just how you like them."
    messages[14] = "Mom: Barry’s been by twice already.\nI told him to give you five minutes."
    messages[15] = "There’s a photo of you and Barry\nby the TV. You both look about six.[PAGE]You’ve never seen this boy before."

    def system(sb, msg):
        sb.actors_pause()
        sb.emit(struct.pack("<HB", 0x4C, 6))
        sb.narrate(msg)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    def wake(sb):
        mom = SCENE_ACTOR_BASE
        sb.actors_pause()
        sb.follower_recall()
        sb.emit(struct.pack("<2H", OP_FADE_IN_BLACK, OP_FADE_WAIT))
        sb.bgm(BGM_EMOTION)
        sb.sleep(30)
        sb.actor_move(ACTOR_UID_PLAYER, [face_cmd(DIR_LEFT), (MOV_WAIT_16F, 1), face_cmd(DIR_UP)])
        sb.actor_move_wait()
        sb.narrate(11)
        sb.actor_new(8, 4, DIR_DOWN, mom, ACTOR_BASE + 140)
        sb.actor_move(mom, [walk_cmd(DIR_DOWN, 4), face_cmd(DIR_RIGHT)])
        sb.actor_move_wait()
        sb.actor_move(ACTOR_UID_PLAYER, [face_cmd(DIR_LEFT)])
        sb.actor_move_wait()
        sb.emit(struct.pack("<HB", 0x4C, 6))
        sb.say(12, mom)
        sb.say(13, mom)
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_LEFT), face_cmd(DIR_UP)])
        sb.actor_move(mom, [face_cmd(DIR_DOWN)])
        sb.actor_move_wait()
        sb.say(14, mom)
        sb.actor_move(mom, [walk_cmd(DIR_UP, 4)])
        sb.actor_move_wait()
        sb.actor_delete(mom)
        sb.bgm_end(30)
        sb.sleep(18)
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_LEFT, 4), walk_cmd(DIR_UP, 3)])
        sb.actor_move_wait()
        sb.narrate(15)
        for msg in (0, 1):
            sb.emit(struct.pack("<HB", 0x4C, 6))
            sb.narrate(msg)
        sb.work_set_const(OPENING, 1)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    body, tv, _ = append_script_entry(body, wake)
    table["trailer"] = build_init([], [(OPENING, 0, tv)])
    for entry, _, x, _, z, *_ in events["background"]:
        msg = {1: 4, 2: 5, 4: 3, 6: 2}[entry]
        body, script, _ = append_script_entry(body, lambda sb: system(sb, msg))
        table["bgs"].append(struct.pack("<4H3i", script, 0, 0, 0, x, z, 0))

    for entry, x, z, w, h, y, expected, work in events["triggers"]:
        if work != 0x40A5 or expected or not 7 <= entry <= 10:
            raise ValueError("Unexpected Twinleaf trigger")
        body, script, _ = append_script_entry(
            body, lambda sb: home_scene(sb, raw, entry, events["objects"][0])
        )
        table["triggers"].append(
            make_trigger_record(
                scr_id=script,
                expected_val=1,
                work_id=OPENING,
                x=x,
                z=z,
                width=w,
                height=h,
                y_px=y,
            )
        )
    return body, patch_gen5_dialogue_table(text, messages)


def downstairs(archive, zone, events, body, text, table):
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    slots = {0: ("[HILBERT]", "Barry"), 1: ("Barry",), 4: ("[HILBERT]",), 5: ("Barry",)}
    messages = {
        i: dialogue(message_words(bank, i), names=names) for i, names in slots.items()
    }

    for i, names in (
        (6, ("Barry", "[HILBERT]")),
        (7, ("[HILBERT]",)),
        (9, ()),
        (12, ("[HILBERT]",)),
    ):
        messages[i] = dialogue(message_words(bank, i), names=names)
    shoes = message_words(bank, 8)
    if shoes[25:29] != [0xFFFE, 0xFF00, 1, 1] or shoes[-6:-2] != [0xFFFE, 0xFF00, 1, 0]:
        raise ValueError("Unexpected Running Shoes formatting")
    messages[8] = dialogue(shoes[:25] + shoes[29:-6] + shoes[-2:], names=("[HILBERT]",))

    for i in range(15, 28):
        messages[i] = dialogue(message_words(bank, i), names=("[HILBERT]", "Barry"))
    messages.update(
        {
            100: "[HILBERT] obtained the Journal!",
            101: "There is no room in the Bag.",
            102: "[HILBERT] received the Parcel!",
        }
    )

    def parcel(sb):
        start = entry_offset(raw, 3)
        visitor = events["objects"][1]
        actors = {0: SPEAKER, 1: 2, 255: ACTOR_UID_PLAYER}

        def move(offset):
            movement_group(sb, raw, start + offset, actors)

        def facing(offsets):
            for direction, offset in enumerate(offsets):
                sb.work_cmp_const(0x8013, direction)
                sb.jump_if(CMP_NE, f"skip{offset}")
                move(offset)
                sb.jump(f"moved{offsets[0]}")
                sb.label(f"skip{offset}")
            sb.label(f"moved{offsets[0]}")

        sb.player_get_dir(0x8013)
        sb.say(15, SPEAKER)
        gift(sb, 433, 100, failure="done", alternate=(messages, 93, "a Heart Scale"))
        for i in (16, 17, 18):
            sb.say(i, SPEAKER)
        sb.actor_new(*visitor[12:14], DIR_UP, 2, ACTOR_BASE + visitor[1])
        move(467)
        move(485)
        sb.say(19, 2)
        move(514)
        sb.say(20, SPEAKER)
        sb.say(21, 2)
        sb.say(22, SPEAKER)
        facing((605, 631, 657, 683))
        sb.say(23, SPEAKER)
        facing((768, 794, 820, 846))
        sb.say(24, 2)
        gift(sb, 459, 102, failure="parcel_failed")
        sb.say(27, SPEAKER)
        sb.say(26, 2)
        facing((1010, 1036, 1070, 1096))
        sb.work_set_const(OPENING, 17)
        sb.label("parcel_failed")
        sb.actor_delete(2)
        sb.jump("done")

    def shoes_scene(sb):
        sb.actors_pause()
        sb.actor_move(SPEAKER, [face_cmd(DIR_DOWN)])
        sb.actor_move(ACTOR_UID_PLAYER, [face_cmd(DIR_UP)])
        sb.actor_move_wait()
        sb.say(6, SPEAKER)
        sb.say(7, SPEAKER)
        sb.emit(struct.pack("<H", 0xE3))  # GiveRunningShoes
        sb.narrate(8)
        sb.say(9, SPEAKER)
        sb.work_set_const(OPENING, 10)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    def talk(sb):
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.work_cmp_const(OPENING, 16)
        sb.jump_if(CMP_EQ, "parcel")
        sb.work_cmp_const(OPENING, 10)
        sb.jump_if(CMP_LT, "before")
        sb.say(12, SPEAKER)
        sb.party_heal()
        sb.jump("done")
        sb.label("parcel")
        parcel(sb)
        sb.label("before")
        sb.work_cmp_const(OPENING, 4)
        sb.jump_if(CMP_GE, "waiting")
        sb.say(1, SPEAKER)
        sb.jump("done")
        sb.label("waiting")
        sb.say(5, SPEAKER)
        sb.label("done")
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    obj = events["objects"][0]
    (trigger,) = events["triggers"]
    entry, x, z, w, h, y, expected, work = trigger
    if (
        obj[0] != 0
        or obj[5] != 4
        or table["npcs"]
        or (entry, expected, work) != (5, 1, 0x40A4)
    ):
        raise ValueError("Unexpected Twinleaf downstairs events")
    body, arrival, _ = append_script_entry(body, lambda sb: home_scene(sb, raw, 2, obj))
    body, interact, _ = append_script_entry(body, talk)
    body, door, _ = append_script_entry(
        body, lambda sb: home_scene(sb, raw, entry, obj)
    )
    body, after_battle, _ = append_script_entry(body, shoes_scene)
    table["trailer"] = build_init(
        [], [(OPENING, 2, arrival), (OPENING, 9, after_battle)]
    )
    table["npcs"].append(
        make_npc_record(
            uid=SPEAKER,
            obj_id=ACTOR_BASE + obj[1],
            scr_id=interact,
            x=obj[12],
            z=obj[13],
            direction=obj[6],
        )
    )
    table["triggers"].append(
        make_trigger_record(
            scr_id=door,
            expected_val=3,
            work_id=OPENING,
            x=x,
            z=z,
            width=w,
            height=h,
            y_px=y,
        )
    )
    return body, patch_gen5_dialogue_table(text, messages)


def _move_group(sb, raw, at, source, uid):
    while raw[at : at + 2] == b"\x5e\x00":
        sb.actor_move(*movement(raw, at, source, uid))
        at += 8
    if raw[at : at + 2] != b"\x5f\x00":
        raise ValueError("Missing Twinleaf movement wait")
    sb.actor_move_wait()


def _end(sb):
    sb.finish_all()
    sb.actors_unpause()
    sb.halt()


def town(archive, zone, events, body, text, table):
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    road, door = events["triggers"]
    barry, neighbor = events["objects"][2:4]
    if (road[0], road[3], door[0], barry[0], neighbor[0]) != (4, 8, 2, 2, 3):
        raise ValueError("Unexpected Twinleaf street events")
    uid = len(table["npcs"]) + 1
    rival = SCENE_ACTOR_BASE
    messages = {
        i: dialogue(
            message_words(bank, i),
            names=("Barry", "[HILBERT]") if i in (1, 2) else ("[HILBERT]", "Barry"),
        )
        for i in range(1, 6)
    }
    # Drop the double-size and normal-size controls surrounding the impact.
    impact = message_words(bank, 0)
    if impact[:4] != [0xFFFE, 0xFF01, 1, 200] or impact[-6:-2] != [
        0xFFFE,
        0xFF01,
        1,
        100,
    ]:
        raise ValueError("Unexpected Twinleaf impact message")
    messages[0] = dialogue(impact[4:-6] + [0xFFFF])

    def collision(sb):
        start = entry_offset(raw, door[0] - 1)
        sb.actors_pause()
        sb.actor_new(*barry[12:14], DIR_DOWN, rival, BARRY)
        _move_group(sb, raw, start + 27, 2, rival)
        sb.actor_move(rival, [face_cmd(DIR_DOWN)])
        sb.actor_move(ACTOR_UID_PLAYER, [face_cmd(DIR_UP)])
        sb.actor_move_wait()
        sb.narrate(0)
        _move_group(sb, raw, start + 62, 2, rival)
        sb.emit(struct.pack("<HB", 0x4C, 6))
        sb.say(1, rival)
        _move_group(sb, raw, start + 83, 2, rival)
        sb.emit(struct.pack("<HH", OP_VM_SLEEP, 15))
        sb.say(2, rival)
        _move_group(sb, raw, start + 115, 2, rival)
        sb.actor_delete(rival)
        sb.work_set_const(OPENING, 5)
        _end(sb)

    def redirect(sb, lane):
        start = entry_offset(raw, road[0] - 1)
        sb.actors_pause()
        _move_group(sb, raw, start + 2, 3, uid)
        _move_group(sb, raw, start + 115 + 24 * lane, 3, uid)
        sb.emit(struct.pack("<HB", 0x4C, 6))
        sb.say(3, uid)
        _move_group(sb, raw, start + 415 + 16 * lane, 3, uid)
        _end(sb)

    def advice(sb):
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.emit(struct.pack("<HB", 0x4C, 6))
        sb.work_cmp_const(OPENING, 6)
        sb.jump_if(CMP_GE, "left")
        sb.say(4, uid)
        sb.jump("done")
        sb.label("left")
        sb.say(5, uid)
        sb.label("done")
        _end(sb)

    body, bump, _ = append_script_entry(body, collision)
    table["triggers"].append(
        make_trigger_record(
            scr_id=bump, expected_val=4, work_id=OPENING, x=door[1], z=door[2], y_px=16
        )
    )
    body, talk, _ = append_script_entry(body, advice)
    table["npcs"].append(
        make_npc_record(
            uid=uid,
            obj_id=ACTOR_BASE + neighbor[1],
            scr_id=talk,
            x=neighbor[12],
            z=neighbor[13],
            direction=neighbor[6],
            y_fx=16 * 4096,
        )
    )
    for lane in range(road[3]):
        body, stop, _ = append_script_entry(body, lambda sb: redirect(sb, lane))
        for stage in (4, 5):
            table["triggers"].append(
                make_trigger_record(
                    scr_id=stop,
                    expected_val=stage,
                    work_id=OPENING,
                    x=road[1] + lane,
                    z=road[2],
                    y_px=16,
                )
            )
    return body, patch_gen5_dialogue_table(text, messages)


def rival_home(archive, zone, events, body, text, table):
    bank = archive.read(f"messages/{zone['text']}.bin")
    messages = {
        i: dialogue(message_words(bank, i), names=("[HILBERT]", "Barry"))
        for i in range(4)
    }
    obj = events["objects"][0]
    uid = len(table["npcs"]) + 1

    def talk(sb):
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.work_cmp_const(OPENING, 6)
        sb.jump_if(CMP_EQ, "first")
        sb.jump_if(CMP_GE, "repeat")
        sb.emit(struct.pack("<HB", 0x4C, 6))
        sb.emit(struct.pack("<7H", 0x48, MSGFILE_SCRIPT, 0, 1, uid, 0, 0))
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.jump("done")
        sb.label("first")
        sb.say(2, uid)
        sb.work_set_const(OPENING, 7)
        sb.jump("done")
        sb.label("repeat")
        sb.say(3, uid)
        sb.label("done")
        _end(sb)

    body, script, _ = append_script_entry(body, talk)
    table["npcs"].append(
        make_npc_record(
            uid=uid,
            obj_id=ACTOR_BASE + obj[1],
            scr_id=script,
            x=obj[12],
            z=obj[13],
            direction=obj[6],
        )
    )
    return body, patch_gen5_dialogue_table(text, messages)


def rival_room(archive, zone, events, body, text, table):
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    messages = {
        i: dialogue(
            message_words(bank, i), names=("Barry",) if i == 0 else ("[HILBERT]",)
        )
        for i in (0, 1, 3)
    }
    obj = events["objects"][0]

    def goodbye(sb):
        start = entry_offset(raw, 0)
        sb.actors_pause()
        sb.actor_new(*obj[12:14], DIR_UP, SPEAKER, BARRY)
        sb.say(0, SPEAKER)
        _move_group(sb, raw, start + 10, 0, SPEAKER)
        sb.emit(struct.pack("<HB", 0x4C, 6))
        sb.say(1, SPEAKER)
        _move_group(sb, raw, start + 32, 0, SPEAKER)
        sb.actor_delete(SPEAKER)
        sb.work_set_const(OPENING, 6)
        _end(sb)

    def pc(sb):
        sb.actors_pause()
        sb.se_play()
        sb.emit(struct.pack("<HB", 0x4C, 6))
        sb.narrate(3)
        _end(sb)

    body, arrival, _ = append_script_entry(body, goodbye)
    table["trailer"] = build_init([], [(OPENING, 5, arrival)])
    body, inspect, _ = append_script_entry(body, pc)
    x, z = next((o[2], o[4]) for o in events["background"] if o[0] == 3)
    table["bgs"].append(struct.pack("<4H3i", inspect, 0, 0, 0, x, z, 0))
    return body, patch_gen5_dialogue_table(text, messages)
