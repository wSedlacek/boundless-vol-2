"""Optional partner trips use their own progress, independent of the badge route."""

import struct
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import LOCAL_FLAG, NO_BLACKOUT
from tools.unwritten.sinnoh_forest import escort
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_trainers import RILEY, MARLEY, MIRA
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_verity import FOLLOWER, end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import CMP_NE, DIR_DOWN, DIR_RIGHT, make_npc_record

WAYWARD, IRON, VICTORY = 284, 293, 247
PARTNERS = {
    WAYWARD: (MIRA, 4, 0x51DD),
    IRON: (RILEY, 4, 0x51DE),
    VICTORY: (MARLEY, 28, 0x51DF),
}
WAITING, ACTIVE, FINISHED, EGG = range(4)


def install(archive, zone, events, body, text, table, *, room, trainers):
    partner, obj, work = PARTNERS[room]
    source = next(o for o in events["objects"] if o[0] == obj)
    uid = SCENE_ACTOR_BASE
    model = ACTOR_BASE + source[1]
    trainer = trainers[2999 + partner]
    _, messages = scene_data(archive, zone, range(16 if room == IRON else 6))
    visible = {WAYWARD: WAITING, IRON: EGG}.get(room)
    body, pair = escort(
        body, table, uid, model, trainer, ACTIVE, work=work, visible=visible
    )
    static = len(table["npcs"]) + 1

    def join(sb):
        sb.actors_pause()
        if room == WAYWARD:
            sb.actor_delete(static)
        sb.actor_new(*source[12:14], DIR_DOWN, uid, model)
        sb.say(0, uid)
        sb.narrate(1)
        sb.say(2, uid)
        sb.party_heal()
        pair(sb)
        sb.work_set_const(work, ACTIVE)
        end(sb)

    def leave(sb, forward):
        sb.actors_pause()
        sb.emit(struct.pack("<3H", 0x251, 0, 0))
        sb.say(5 if forward else 4, FOLLOWER)
        sb.actor_delete(FOLLOWER)
        sb.work_set_const(work, FINISHED if forward else WAITING)
        end(sb)

    body, script, _ = append_script_entry(body, join)
    if room == WAYWARD:
        actor(table, events, obj, script, 16, LOCAL_FLAG)
        exits = [(4, 16, True)]
    elif room == IRON:
        on_step(table, events, 3, WAITING, script, y=128, work=work)
        exits = [(4, 128, False)]
    else:
        on_step(table, events, 1, WAITING, script, y=112, work=work)
        exits = [(2, 112, False), (3, 32, True)]
    for entry, y, forward in exits:
        body, script, _ = append_script_entry(body, lambda sb: leave(sb, forward))
        on_step(table, events, entry, ACTIVE, script, y=y, work=work)

    if room == IRON:
        messages[100] = "[HILBERT] received a Pokémon Egg!"
        messages[101] = "Take the Egg from Riley?"

        def offer(sb):
            sb.confirm(101, "decline")
            sb.emit(struct.pack("<4H", 0x10F, 0x8010, 447, 0))
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "full")
            sb.narrate(100)
            sb.say(12, static)
            sb.work_set_const(work, FINISHED)
            sb.actor_delete(static)
            end(sb)
            sb.label("full")
            sb.say(13, static)
            end(sb)
            sb.label("decline")
            sb.say(14, static)
            end(sb)

        def retry(sb):
            sb.actors_pause()
            sb.face_player()
            sb.say(11, static)
            offer(sb)

        def grunts(sb):
            sb.actors_pause()
            for i in range(2):
                sb.actor_new(19, 40 + i, DIR_RIGHT, uid + 1 + i, ACTOR_BASE + 124)
            sb.say(5, FOLLOWER)
            sb.say(6, uid + 1)
            sb.say(7, uid + 2)
            sb.say(8, FOLLOWER)
            sb.emit(
                struct.pack(
                    "<5H",
                    0x86,
                    trainer,
                    trainers[2999 + 835],
                    trainers[2999 + 836],
                    NO_BLACKOUT,
                )
            )
            sb.trainer_battle_end()
            sb.battle_is_victory()
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "lost")
            sb.say(9, uid + 1)
            sb.say(10, uid + 2)
            sb.actor_delete(uid + 1)
            sb.actor_delete(uid + 2)
            sb.emit(struct.pack("<3H", 0x251, 0, 0))
            sb.actor_delete(FOLLOWER)
            sb.work_set_const(work, EGG)
            sb.flag_reset(LOCAL_FLAG)
            sb.actor_add(static)
            sb.say(11, static)
            offer(sb)
            sb.label("lost")
            sb.actor_delete(uid + 1)
            sb.actor_delete(uid + 2)
            sb.party_heal()
            end(sb)

        body, script, _ = append_script_entry(body, retry)
        table["npcs"].append(
            make_npc_record(
                uid=static,
                obj_id=model,
                scr_id=script,
                x=20,
                z=41,
                y_fx=144 * 4096,
                direction=DIR_RIGHT,
                flag=LOCAL_FLAG,
            )
        )
        body, script, _ = append_script_entry(body, grunts)
        on_step(table, events, 9, ACTIVE, script, y=144, work=work)
    return body, patch_gen5_dialogue_table(text, messages)
