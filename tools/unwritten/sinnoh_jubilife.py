"""Jubilife's first visit and the Parcel exchange at the Trainers' School."""

import struct

from tools.story.cinematic_director import walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.kanto import LOCAL_FLAG, NO_BLACKOUT
from tools.unwritten.sinnoh_actors import ACTOR_BASE, BARRY
from tools.unwritten.sinnoh_route201 import PARTNER
from tools.unwritten.sinnoh_trainers import (
    CHOICES,
    AIDE_TEAMS,
    GALACTIC_TEAMS,
    ROUTE_203_TEAMS,
    SCHOOL_TEAMS,
)
from tools.unwritten.sinnoh_sandgem import assistant
from tools.unwritten.sinnoh_scripts import dialogue, gift
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group, show_during
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_EQ,
    CMP_NE,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
    make_npc_record,
)

JUBILIFE = 3
SCHOOL = 29
ROUTE_203 = 344


def tag_battle(sb, trainers, partners, opponents):
    for (species, _), team in zip(CHOICES, partners, strict=True):
        sb.work_cmp_const(PARTNER, species)
        sb.jump_if(CMP_NE, f"skip{team}")
        sb.emit(
            struct.pack(
                "<5H",
                0x86,
                trainers[team + 2999],
                *(trainers[t + 2999] for t in opponents),
                NO_BLACKOUT,
            )
        )
        sb.jump("result")
        sb.label(f"skip{team}")
    sb.jump("retry")
    sb.label("result")
    sb.trainer_battle_end()
    sb.battle_is_victory()
    sb.work_cmp_const(0x8010, 1)
    sb.jump_if(CMP_NE, "retry")


def jubilife(archive, zone, events, body, text, table, *, trainers):
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    messages = {
        100: "[HILBERT] received the Vs. Recorder!",
        101: "There is no room in the Bag.",
    }
    for i in [
        *range(4),
        8,
        9,
        12,
        13,
        14,
        *range(16, 26),
        32,
        34,
        36,
        37,
        38,
        91,
        *range(39, 43),
        *range(45, 63),
    ]:
        words = message_words(bank, i)
        if i == 1:
            n = words.index(0xFFFE)
            words[n + 1] = 0x103
            for count in range(4, 7):
                messages[110 + i * 3 + count] = dialogue(words, names=(str(count),))
        else:
            names = ("Dawn", "[HILBERT]") if i == 0 else ("[HILBERT]", "Barry")
            messages[i] = dialogue(words, names=names)
    messages.update(
        {
            39: "Hey, Trainer! Know your way around a battle?",
            40: "Find the three clowns in Jubilife City.[PAGE]Answer their questions and bring me\nall three Coupons for an Eviolite!",
            41: "Each clown has a Coupon. You'll need all three!",
            42: "One, two, three! A perfect score!",
            43: "[HILBERT] received an Eviolite!",
            101: "There is no room in the Bag.",
        }
    )
    for line in (45, 51, 57):
        messages[line] = (
            "Here's my question![PAGE]" + messages[line].split("[PAGE]", 1)[1]
        )
        messages[line + 4] = "Here you go! Your Coupon!"
    for number in range(1, 4):
        messages[102 + number] = f"[HILBERT] obtained Coupon {number}!"
    body = campaign(body, table, events, raw)
    aide = len(table["npcs"]) + 1
    looker = aide + 1
    actors = {255: ACTOR_UID_PLAYER, 7: aide, 31: looker}
    model = ACTOR_BASE + next(obj[1] for obj in events["objects"] if obj[0] == 31)

    def arrival(sb):
        start = entry_offset(raw, 1)

        def move(offset):
            movement_group(sb, raw, start + offset, actors)

        sb.actors_pause()
        sb.player_get_pos()
        assistant(sb, aide, 0x8010, 788, DIR_DOWN)
        move(109)
        move(119)
        sb.say(0, aide)
        sb.emit(struct.pack("<3H", 0x103, 0x8010, 0))
        for count in range(4, 7):
            sb.work_cmp_const(0x8010, count)
            sb.jump_if(CMP_NE, f"count{count}")
            sb.say(113 + count, aide)
            sb.jump("escort")
            sb.label(f"count{count}")
        sb.say(2, aide)
        sb.label("escort")
        sb.say(3, aide)
        sb.player_get_pos()
        for x, offset in [(173, 548), (174, 568), (175, 588)]:
            sb.work_cmp_const(0x8010, x)
            sb.jump_if(CMP_NE, f"lane{x}")
            move(offset)
            sb.jump("meet")
            sb.label(f"lane{x}")
        for actor in (aide, ACTOR_UID_PLAYER):
            sb.actor_move(actor, [walk_cmd(DIR_LEFT, 2), walk_cmd(DIR_UP, 18)])
        sb.actor_move_wait()
        sb.label("meet")
        sb.actor_new(177, 774, DIR_DOWN, looker, model)
        sb.say(8, aide)
        move(608)
        move(618)
        sb.say(9, aide)
        move(646)
        sb.say(12, looker)
        sb.say(13, looker)
        move(668)
        sb.say(14, aide)
        sb.say(16, looker)
        sb.actor_msg(17, looker)
        sb.yes_no()
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "no")
        sb.say(18, looker)
        sb.jump("recorder")
        sb.label("no")
        sb.say(19, looker)
        sb.label("recorder")
        sb.say(20, looker)
        gift(sb, 465, 100, alternate=(messages, 51, "a PP Up"))
        sb.say(21, looker)
        move(752)
        sb.say(22, looker)
        move(767)
        sb.actor_delete(looker)
        sb.say(23, aide)
        move(819)
        sb.say(24, aide)
        move(839)
        sb.say(25, aide)
        move(467)
        sb.actor_delete(aide)
        sb.work_set_const(OPENING, 19)
        end(sb)

    def block_east(sb):
        start = entry_offset(raw, 2)
        sb.actors_pause()
        sb.actor_new(186, 756, DIR_DOWN, looker, model)
        sb.player_get_pos()
        for lane in range(4):
            sb.work_cmp_const(0x8011, 757 + lane)
            sb.jump_if(CMP_NE, f"lane{lane}")
            movement_group(sb, raw, start + 62 + 26 * lane, actors)
            sb.jump("stop")
            sb.label(f"lane{lane}")
        sb.label("stop")
        sb.work_cmp_const(OPENING, 19)
        sb.jump_if(CMP_NE, "watch")
        sb.say(32, looker)
        sb.jump("return")
        sb.label("watch")
        sb.say(34, looker)
        sb.label("return")
        movement_group(sb, raw, start + 174, actors)
        sb.actor_delete(looker)
        end(sb)

    def terminal(sb):
        start = entry_offset(raw, 18)
        (greeter,) = [
            struct.unpack_from("<H", record)[0]
            for record in table["npcs"]
            if struct.unpack_from("<2H", record, 28) == (154, 778)
        ]
        speakers = {26: greeter, 255: ACTOR_UID_PLAYER}
        sb.actors_pause()
        sb.player_get_pos()
        for lane in range(3):
            sb.work_cmp_const(0x8011, 779 + lane)
            sb.jump_if(CMP_NE, f"skip{lane}")
            movement_group(sb, raw, start + 49 + 61 * lane, speakers)
            sb.say(91, greeter)
            movement_group(sb, raw, start + 74 + 61 * lane, speakers)
            sb.jump("done")
            sb.label(f"skip{lane}")
        sb.label("done")
        end(sb)

    def return_visit(sb):
        start = entry_offset(raw, 27)
        sb.actors_pause()
        sb.player_get_pos()
        sb.actor_new(179, 0x8011, DIR_RIGHT, looker, model)
        movement_group(sb, raw, start + 36, actors)
        movement_group(sb, raw, start + 50, actors)
        sb.emit(struct.pack("<4H", 0xB8, 437, 1, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "pad")
        sb.say(36, looker)
        sb.jump("leave")
        sb.label("pad")
        sb.say(37, looker)
        sb.label("leave")
        call = start + 74 + struct.unpack_from("<i", raw, start + 70)[0]
        movement_group(sb, raw, call + 26, actors)
        sb.say(38, looker)
        movement_group(sb, raw, start + 76, actors)
        sb.actor_delete(looker)
        sb.work_set_const(OPENING, 31)
        end(sb)

    body, script, _ = append_script_entry(body, return_visit)
    on_step(table, events, 28, 30, script, y=32)

    def galactic(sb):
        start = entry_offset(raw, 3)
        rowan, first, second = aide + 1, aide + 2, aide + 3
        group = {255: ACTOR_UID_PLAYER, 7: aide, 16: rowan, 17: first, 18: second}

        def move(offset):
            movement_group(sb, raw, start + offset, group)

        sb.actors_pause()
        assistant(sb, aide, 175, 739, DIR_LEFT)
        for src in (16, 17, 18):
            (obj,) = [o for o in events["objects"] if o[0] == src]
            sb.actor_new(*obj[12:14], obj[6], group[src], ACTOR_BASE + obj[1])
        move(2)
        sb.say(64, second)
        sb.player_get_pos()
        for x, offset in enumerate((64, 90, 116), 173):
            sb.work_cmp_const(0x8010, x)
            sb.jump_if(CMP_NE, f"lane{x}")
            move(offset)
            sb.jump("interrupt")
            sb.label(f"lane{x}")
        sb.label("interrupt")
        sb.say(65, rowan)
        for offset, line, speaker in (
            (151, 66, second),
            (164, 67, rowan),
            (177, 68, rowan),
            (190, 69, second),
        ):
            move(offset)
            sb.say(line, speaker)
        sb.say(70, rowan)
        move(214)
        sb.say(71, aide)
        move(292)
        move(302)
        tag_battle(sb, trainers, AIDE_TEAMS, GALACTIC_TEAMS)
        move(351)
        sb.say(73, first)
        move(366)
        sb.actor_delete(first)
        sb.actor_delete(second)
        move(396)
        sb.say(74, rowan)
        move(420)
        sb.say(75, aide)
        sb.say(77, rowan)
        move(644)
        sb.actor_delete(rowan)
        sb.actor_delete(aide)
        visitor = group[30] = second + 1
        promoter = next(o for o in events["objects"] if o[0] == 30)
        sb.actor_new(174, 750, DIR_UP, visitor, ACTOR_BASE + promoter[1])
        move(809)
        sb.say(78, visitor)
        gift(sb, 435, 106, failure="leave", alternate=(messages, 253, "a Shell Bell"))
        sb.say(79, visitor)
        sb.label("leave")
        move(839)
        sb.actor_delete(visitor)
        sb.work_set_const(OPENING, 32)
        sb.jump("done")
        sb.label("retry")
        for actor in (aide, rowan, first, second):
            sb.actor_delete(actor)
        sb.party_heal()
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_DOWN, 3)])
        sb.actor_move_wait()
        sb.label("done")
        end(sb)

    messages[106] = "[HILBERT] obtained the Fashion Case!"
    for i in (*range(64, 72), 73, 74, 75, 77, 78, 79):
        names = ("Dawn", "[HILBERT]") if i in (71, 75) else ("[HILBERT]", "Barry")
        messages[i] = dialogue(message_words(bank, i), names=names)
    body, script, _ = append_script_entry(body, galactic)
    for stage in (30, 31):
        on_step(table, events, 4, stage, script, y=32)
    body, script, _ = append_script_entry(body, terminal)
    for stage in range(18, 28):
        on_step(table, events, 19, stage, script, y=32)
    body, script, _ = append_script_entry(body, arrival)
    on_step(table, events, 2, 18, script, y=32)
    body, script, _ = append_script_entry(body, block_east)
    for stage in (19, 20, 21):
        on_step(table, events, 3, stage, script, y=32)
    return body, patch_gen5_dialogue_table(text, messages)


def school(archive, zone, events, body, text, table, *, trainers):
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    start = entry_offset(raw, 0)
    messages = {
        i: dialogue(message_words(bank, i), names=("[HILBERT]", "Barry"))
        for i in range(4)
    }
    for line in range(9, 20):
        messages[line] = dialogue(message_words(bank, line))
    messages[103] = "[HILBERT] received a Potion!"
    messages[2] = "Barry: A Town Map! And something for you, too!"
    messages[100] = "[HILBERT] obtained a Town Map!"
    messages[101] = "There is no room in the Bag."
    messages[102] = "Barry: Did you forget something back in Twinleaf?"
    uid = len(table["npcs"]) + 1

    def trade(sb):
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.emit(struct.pack("<4H", 0xB8, 459, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "missing")
        sb.say(0, uid)
        sb.narrate(1)
        sb.say(2, uid)
        gift(sb, 442, 100, failure="done", alternate=(messages, 217, "a Quick Claw"))
        sb.emit(struct.pack("<4H", 0xB6, 459, 1, 0x8010))
        sb.say(3, uid)
        sb.player_get_dir()
        sb.work_cmp_const(0x8010, DIR_UP)
        sb.jump_if(CMP_NE, "side")
        actors = {1: uid, 255: ACTOR_UID_PLAYER}
        movement_group(sb, raw, start + 114, actors)
        sb.jump("leave")
        sb.label("side")
        movement_group(sb, raw, start + 140, actors)
        sb.label("leave")
        sb.actor_delete(uid)
        sb.work_set_const(OPENING, 20)
        sb.jump("done")
        sb.label("missing")
        sb.say(102, uid)
        sb.label("done")
        end(sb)

    def student(sb, index, speaker):
        trainer = trainers[SCHOOL_TEAMS[index] + 2999]
        other = trainers[SCHOOL_TEAMS[1 - index] + 2999]
        reward_flag = 0x4550
        line = 9 + 6 * index
        sb.actors_pause()
        sb.face_player()
        sb.emit(struct.pack("<3H", 0x97, trainer, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "won")
        sb.actor_msg(line, speaker)
        sb.yes_no()
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "declined")
        sb.say(line + 1, speaker)
        sb.trainer_battle(trainer, 0, NO_BLACKOUT)
        sb.trainer_battle_end()
        sb.battle_is_victory()
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "lost")
        sb.emit(struct.pack("<2H", 0x95, trainer))
        sb.label("won")
        sb.emit(struct.pack("<3H", 0x97, other, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "alone")
        if index:
            sb.say(19, speaker)
        else:
            sb.flag_get(reward_flag)
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_NE, "explain")
            sb.say(13, speaker)
            sb.emit(struct.pack("<4H", 0xB5, 17, 1, 0x8010))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, "full")
            sb.flag_set(reward_flag)
            sb.narrate(103)
            sb.label("explain")
            sb.say(14, speaker)
            sb.jump("done")
            sb.label("full")
            sb.narrate(101)
        sb.jump("done")
        sb.label("alone")
        sb.say(line + 3, speaker)
        sb.jump("done")
        sb.label("declined")
        sb.say(line + 2, speaker)
        sb.jump("done")
        sb.label("lost")
        sb.party_heal()
        sb.label("done")
        end(sb)

    body = show_during(body, table, 19, 20)
    body, script, _ = append_script_entry(body, trade)
    table["npcs"].append(
        make_npc_record(
            uid=uid,
            obj_id=BARRY,
            scr_id=script,
            x=6,
            z=3,
            direction=DIR_UP,
            flag=LOCAL_FLAG,
        )
    )
    for index in range(2):
        (obj,) = [o for o in events["objects"] if o[5] == 9 + index]
        speaker = len(table["npcs"]) + 1
        body, script, _ = append_script_entry(
            body, lambda sb: student(sb, index, speaker)
        )
        table["npcs"].append(
            make_npc_record(
                uid=speaker,
                obj_id=ACTOR_BASE + obj[1],
                scr_id=script,
                x=obj[12],
                z=obj[13],
                direction=obj[6],
            )
        )
    return body, patch_gen5_dialogue_table(text, messages)


def route203(archive, zone, events, body, text, table, *, trainers):
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    start = entry_offset(raw, 5)
    messages = {
        i: dialogue(message_words(bank, i), names=("Barry", "[HILBERT]"))
        for i in (0, 1)
    }
    uid = len(table["npcs"]) + 1
    actors = {5: uid}

    def encounter(sb):
        sb.actors_pause()
        sb.actor_new(201, 757, DIR_LEFT, uid, BARRY)
        movement_group(sb, raw, start + 2, actors)
        sb.player_get_pos()
        for lane in range(4):
            sb.work_cmp_const(0x8011, 757 + lane)
            sb.jump_if(CMP_NE, f"next{lane}")
            movement_group(sb, raw, start + 76 + lane * 16, actors)
            sb.jump("challenge")
            sb.label(f"next{lane}")
        sb.label("challenge")
        sb.say(0, uid)
        for (species, _), team in zip(CHOICES, ROUTE_203_TEAMS, strict=True):
            sb.work_cmp_const(PARTNER, species)
            sb.jump_if(CMP_NE, f"skip{team}")
            sb.trainer_battle(trainers[team + 2999], 0, NO_BLACKOUT)
            sb.jump("result")
            sb.label(f"skip{team}")
        sb.label("result")
        sb.trainer_battle_end()
        sb.battle_is_victory()
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "lost")
        sb.say(1, uid)
        movement_group(sb, raw, start + 308, actors)
        sb.work_set_const(OPENING, 23)
        sb.jump("leave")
        sb.label("lost")
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_LEFT, 1)])
        sb.actor_move_wait()
        sb.party_heal()
        sb.label("leave")
        sb.actor_delete(uid)
        end(sb)

    body, script, _ = append_script_entry(body, encounter)
    on_step(table, events, 6, 22, script)
    return body, patch_gen5_dialogue_table(text, messages)


def campaign(body, table, events, raw):
    president = len(table["npcs"]) + 1
    coupons = (460, 461, 462)

    def pitch(sb):
        sb.say(39, president)
        sb.say(40, president)
        sb.work_set_const(OPENING, 21)

    def approach(sb):
        start = entry_offset(raw, 16)
        actors = {23: president, 255: ACTOR_UID_PLAYER}
        sb.actors_pause()
        movement_group(sb, raw, start + 2, actors)
        sb.player_get_pos()
        for lane in range(5):
            sb.work_cmp_const(0x8010, 172 + lane)
            sb.jump_if(CMP_NE, f"skip{lane}")
            movement_group(sb, raw, start + 111 + lane * 12, actors)
            sb.jump("pitch")
            sb.label(f"skip{lane}")
        sb.label("pitch")
        pitch(sb)
        end(sb)

    def redeem(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, 20)
        sb.jump_if(CMP_NE, "count")
        pitch(sb)
        sb.jump("done")
        sb.label("count")
        for item in coupons:
            sb.emit(struct.pack("<4H", 0xB8, item, 1, 0x8010))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, "missing")
        sb.say(42, president)
        gift(sb, 538, 43, unique=False, failure="done")
        for item in coupons:
            sb.emit(struct.pack("<4H", 0xB6, item, 1, 0x8010))
        sb.work_set_const(OPENING, 22)
        for uid in range(president, president + 4):
            sb.actor_delete(uid)
        sb.jump("done")
        sb.label("missing")
        sb.say(41, president)
        sb.label("done")
        end(sb)

    def quiz(sb, uid, index):
        item = coupons[index]
        line = 45 + index * 6
        sb.actors_pause()
        sb.face_player()
        sb.emit(struct.pack("<4H", 0xB8, item, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "repeat")
        sb.actor_msg(line, uid)
        sb.yes_no()
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "wrong")
        for n in (1, 3, 4):
            sb.say(line + n, uid)
        gift(sb, item, 103 + index)
        sb.jump("done")
        sb.label("wrong")
        sb.say(line + 2, uid)
        sb.jump("done")
        sb.label("repeat")
        sb.say(line + 5, uid)
        sb.label("done")
        end(sb)

    body = show_during(body, table, 20, 22)
    body, intro, _ = append_script_entry(body, approach)
    on_step(table, events, 17, 20, intro, y=32)
    for i, entry in enumerate((18, 14, 15, 16)):
        (obj,) = [o for o in events["objects"] if o[5] == entry]
        uid = president + i
        body, script, _ = append_script_entry(
            body, redeem if not i else lambda sb: quiz(sb, uid, i - 1)
        )
        table["npcs"].append(
            make_npc_record(
                uid=uid,
                obj_id=ACTOR_BASE + obj[1],
                scr_id=script,
                x=obj[12],
                z=obj[13],
                y_fx=32 * 4096,
                flag=LOCAL_FLAG,
            )
        )
    return body
