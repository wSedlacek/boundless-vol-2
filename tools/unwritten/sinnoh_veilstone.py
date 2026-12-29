"""Veilstone warehouse guards, Crasher Wake and Maylene."""

from tools.unwritten import sinnoh_hq as hq
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.kanto import LOCAL_FLAG, build_init
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE, DAWN
from tools.unwritten.sinnoh_jubilife import tag_battle
from tools.unwritten.sinnoh_trainers import WAREHOUSE_TEAMS, VEILSTONE_GRUNTS
from tools.unwritten.sinnoh_oreburgh import actor, scene_data, gym_battle, MAYLENE
from tools.unwritten.sinnoh_sandgem import assistant
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_NE,
    CMP_GE,
    DIR_DOWN,
    DIR_UP,
    DIR_LEFT,
    DIR_RIGHT,
    CMP_EQ,
    CMP_LT,
    make_npc_record,
)

CITY, GYM, GAME_CORNER, WAREHOUSE = 132, 133, 136, 143
STORAGE_OPEN = 0x4557
ARRIVAL, CHALLENGE, COBBLE, REWARD, TAG, INSIDE = range(55, 61)


def city(archive, zone, events, body, text, table, *, trainers, zone_base):
    raw, messages = scene_data(
        archive,
        zone,
        (0, 2, *range(4, 9), *range(11, 24), 29, 30, 32, 33, *range(35, 42)),
    )
    aide, wake = SCENE_ACTOR_BASE, SCENE_ACTOR_BASE + 1
    start = entry_offset(raw, 14)
    actors = {6: aide, 25: wake, 255: ACTOR_UID_PLAYER}

    def meet(sb):
        def move(offset):
            movement_group(sb, raw, start + offset, actors)

        def by_lane(offset, stride):
            sb.player_get_pos()
            for lane in range(4):
                sb.work_cmp_const(0x8010, 681 + lane)
                sb.jump_if(CMP_NE, f"next{offset}_{lane}")
                move(offset + stride * lane)
                sb.jump(f"done{offset}")
                sb.label(f"next{offset}_{lane}")
            sb.label(f"done{offset}")

        sb.actors_pause()
        assistant(sb, aide, 682, 614, DIR_DOWN)
        sb.actor_set_gpos(aide, 682, 2, 614, DIR_DOWN)
        move(2)
        by_lane(491, 12)
        sb.say(2, aide)
        sb.actor_new(684, 611, DIR_DOWN, wake, ACTOR_BASE + 128)
        sb.actor_set_gpos(wake, 684, 2, 611, DIR_DOWN)
        move(135)
        move(154)
        sb.say(4, wake)
        move(169)
        by_lane(539, 28)
        sb.say(5, wake)
        sb.say(6, wake)
        by_lane(651, 28)
        sb.actor_delete(wake)
        sb.say(7, aide)
        move(447)
        sb.say(8, aide)
        by_lane(763, 20)
        sb.actor_delete(aide)
        sb.work_set_const(OPENING, CHALLENGE)
        end(sb)

    body, script, _ = append_script_entry(body, meet)
    on_step(table, events, 15, ARRIVAL, script, y=32)
    first = len(table["npcs"]) + 1
    for i, obj in enumerate((7, 20)):

        def guard(sb):
            sb.actors_pause()
            sb.face_player()
            sb.work_cmp_const(OPENING, COBBLE)
            sb.jump_if(CMP_GE, "after")
            sb.say(12 + i, first + i)
            sb.jump("done")
            sb.label("after")
            sb.say(14 + i, first + i)
            sb.label("done")
            end(sb)

        body, script, _ = append_script_entry(body, guard)
        actor(table, events, obj, script, 16, LOCAL_FLAG)

    def intercept(sb):
        sb.actors_pause()
        start = entry_offset(raw, 9)
        group = {7: first, 255: ACTOR_UID_PLAYER}
        movement_group(sb, raw, start + 2, group)
        sb.say(11, first)
        movement_group(sb, raw, start + 35, group)
        end(sb)

    body, script, _ = append_script_entry(body, intercept)
    for stage in range(ARRIVAL, COBBLE):
        on_step(table, events, 10, stage, script)
    partner = len(table["npcs"]) + 1
    looker = SCENE_ACTOR_BASE + 2

    def init(sb):
        sb.flag_set(LOCAL_FLAG + 3)
        sb.flag_set(LOCAL_FLAG + 4)
        sb.work_cmp_const(OPENING, hq.HEADQUARTERS)
        sb.jump_if(CMP_NE, "retry_key")
        sb.flag_reset(LOCAL_FLAG + 3)
        sb.label("retry_key")
        sb.work_cmp_const(OPENING, hq.KEY)
        sb.jump_if(CMP_NE, "original")
        sb.flag_reset(LOCAL_FLAG + 4)
        sb.label("original")
        for flag in range(LOCAL_FLAG, LOCAL_FLAG + 3):
            sb.flag_set(flag)
        sb.work_cmp_const(OPENING, ARRIVAL)
        sb.jump_if(CMP_LT, "done")
        sb.work_cmp_const(OPENING, INSIDE)
        sb.jump_if(CMP_GE, "done")
        sb.flag_reset(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, TAG)
        sb.jump_if(CMP_NE, "done")
        sb.flag_reset(LOCAL_FLAG + 1)
        sb.label("done")
        sb.halt()

    def help_request(sb):
        start = entry_offset(raw, 28)
        sb.actors_pause()
        assistant(sb, aide, 682, 614, DIR_DOWN)
        sb.actor_set_gpos(aide, 682, 2, 614, DIR_DOWN)
        movement_group(sb, raw, start + 2, {6: aide})
        sb.say(0, aide)
        movement_group(sb, raw, start + 44, {6: aide})
        sb.actor_delete(aide)
        sb.flag_reset(LOCAL_FLAG + 1)
        sb.actor_add(partner)
        sb.work_set_const(OPENING, TAG)
        end(sb)

    def team(sb):
        uid = partner
        start = entry_offset(raw, 15)
        group = {255: ACTOR_UID_PLAYER, 6: uid, 7: first, 20: first + 1, 26: looker}

        def move(offset):
            movement_group(sb, raw, start + offset, group)

        def lane(north, south):
            sb.player_get_pos()
            sb.work_cmp_const(0x8011, 595)
            sb.jump_if(CMP_NE, f"south{south}")
            move(north)
            sb.jump(f"moved{north}")
            sb.label(f"south{south}")
            move(south)
            sb.label(f"moved{north}")

        sb.actors_pause()
        sb.face_player()
        sb.confirm(19, "decline")
        sb.say(20, uid)
        sb.player_get_dir()
        sb.work_cmp_const(0x8010, DIR_RIGHT)
        sb.jump_if(CMP_EQ, "west")
        sb.work_cmp_const(0x8010, DIR_DOWN)
        sb.jump_if(CMP_EQ, "north")
        move(1019)
        sb.jump("battle")
        sb.label("west")
        move(979)
        sb.jump("battle")
        sb.label("north")
        move(999)
        sb.label("battle")
        tag_battle(sb, trainers, WAREHOUSE_TEAMS, VEILSTONE_GRUNTS)
        sb.say(16, first)
        lane(1039, 1051)
        sb.say(17, first)
        move(1063)
        sb.actor_delete(first)
        sb.say(18, first + 1)
        move(1087)
        sb.actor_delete(first + 1)
        sb.say(22, uid)
        lane(1151, 1171)
        sb.say(23, uid)
        sb.actor_new(692, 606, DIR_UP, looker, ACTOR_BASE + 213)
        sb.actor_set_gpos(looker, 692, 1, 606, DIR_UP)
        move(468)
        sb.say(29, looker)
        move(483)
        sb.say(30, uid)
        sb.say(32, looker)
        sb.say(33, uid)
        move(566)
        sb.actor_delete(uid)
        lane(622, 648)
        sb.say(35, looker)
        lane(733, 759)
        sb.actor_delete(looker)
        sb.work_set_const(OPENING, INSIDE)
        sb.map_change_warp(zone_base + WAREHOUSE, 8, 11, DIR_UP)
        sb.jump("done")
        sb.label("retry")
        sb.party_heal()
        sb.actor_set_gpos(uid, 696, 1, 596, DIR_LEFT)
        sb.jump("done")
        sb.label("decline")
        sb.say(21, uid)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, team)
    table["npcs"].append(
        make_npc_record(
            uid=partner,
            obj_id=DAWN,
            scr_id=script,
            x=696,
            z=596,
            y_fx=16 * 4096,
            direction=DIR_LEFT,
            flag=LOCAL_FLAG + 1,
        )
    )
    body = hq.street(body, table, events, messages)
    body, enter, _ = append_script_entry(body, init)
    body, request, _ = append_script_entry(body, help_request)
    table["trailer"] = build_init([(2, enter)], [(OPENING, REWARD, request)])
    return body, patch_gen5_dialogue_table(text, messages)


def gym(archive, zone, events, body, text, table, *, trainers):
    return gym_battle(
        archive,
        zone,
        events,
        body,
        text,
        table,
        trainers,
        leader_id=MAYLENE,
        members=(309, 310, 311, 312),
        stage=CHALLENGE,
        leader_obj=0,
        height=16,
        advice_line=6,
        reward_line=4,
        item=1039,
        names=("TM111", "Drain Punch"),
    )


def game_corner(archive, zone, events, body, text, table, *, arrest):
    _, messages = scene_data(archive, zone, (24,))
    messages.update(
        {
            12: (
                "Use the +Control Pad to bet one,\ntwo, or three Coins."
                "[PAGE]Press A to spin. Press A again to\nstop each reel from left to right."
                "[PAGE]A win may bring out Clefairy!\nThen aim for three Balls or sevens."
                "[PAGE]Each bonus round lasts 15 spins\nat one Coin per spin."
                "[PAGE]Follow the lights to win 15 Coins!\nTap the buttons or use Y, B, and A."
                "[PAGE]Y stops the left reel, B the middle,\nand A the right."
                "[PAGE]B between spins quits the game.\nQuit early and this run won’t count!"
            ),
            19: (
                "Ten bonus rounds in a row!\nThat’s how you earn TM64."
                "[PAGE]Keep playing until Clefairy leaves\non her own. Then talk to the teller!"
            ),
            20: (
                "One Coin plays the middle row.\nTwo Coins play all three rows."
                "[PAGE]Bet three Coins and the diagonals\ncount, too!"
            ),
            23: (
                "Looker: Ah, it is you, yes."
                "[PAGE]I am here to investigate the\nmovements of Team Galactic!"
                "[PAGE]Where the masses gather, so too\ndoes information."
                "[PAGE]...Ack! I missed the last seven!"
            ),
        }
    )
    uid = len(table["npcs"]) + 1

    def init(sb):
        sb.flag_set(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, arrest)
        sb.jump_if(CMP_GE, "show")
        sb.work_cmp_const(OPENING, COBBLE)
        sb.jump_if(CMP_GE, "done")
        sb.label("show")
        sb.flag_reset(LOCAL_FLAG)
        sb.label("done")
        sb.halt()

    def looker(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, arrest)
        sb.jump_if(CMP_GE, "peace")
        sb.say(23, uid)
        sb.jump("done")
        sb.label("peace")
        sb.say(24, uid)
        sb.label("done")
        end(sb)

    body, setup, _ = append_script_entry(body, init)
    body, script, _ = append_script_entry(body, looker)
    actor(table, events, 8, script, 0, LOCAL_FLAG)
    table["trailer"] = build_init([(2, setup)], [])
    return body, patch_gen5_dialogue_table(text, messages)


def warehouse(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, range(8))
    looker = len(table["npcs"]) + 1

    def visit(sb):
        sb.actors_pause()
        sb.actor_set_gpos(looker, 7, 0, 10, DIR_UP)
        start = entry_offset(raw, 1)
        for line, offset in enumerate((2, 17, 43)):
            movement_group(sb, raw, start + offset, {255: ACTOR_UID_PLAYER, 4: looker})
            sb.say(line, looker)
        sb.work_set_const(OPENING, INSIDE + 1)
        end(sb)

    def talk(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(3, looker)
        end(sb)

    def locked(sb):
        sb.actors_pause()
        sb.narrate(7)
        end(sb)

    body, script, _ = append_script_entry(body, talk)
    actor(table, events, 4, script, 0, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, locked)
    for obj in (2, 3):
        actor(table, events, obj, script, 0, STORAGE_OPEN)
    body, script, _ = append_script_entry(body, visit)
    body = hq.warehouse(body, table, events, raw, looker, STORAGE_OPEN)

    def init(sb):
        sb.flag_set(LOCAL_FLAG)
        for stage in (INSIDE, INSIDE + 1, hq.MEET):
            sb.work_cmp_const(OPENING, stage)
            sb.jump_if(CMP_EQ, "show")
        sb.halt()
        sb.label("show")
        sb.flag_reset(LOCAL_FLAG)
        sb.halt()

    body, setup, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, setup)], [(OPENING, INSIDE, script)])
    return body, patch_gen5_dialogue_table(text, messages)
