"""Galactic lake raids and the three guardian encounters."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import (
    LOCAL_FLAG,
    build_init,
    OP_WILD_BATTLE,
    OP_WILD_RESULT,
    OP_WILD_BATTLE_END,
    OP_WILD_IS_VICTORY,
    WILD_RESULT_CAUGHT,
)
from tools.story.cinematic_director import walk_cmd
from tools.unwritten.sinnoh_actors import DAWN, ROWAN, SCENE_ACTOR_BASE
from tools.unwritten.unwritten_layout import UNWRITTEN_MESPRIT_STATE, UNWRITTEN_CRESSELIA_STATE
from tools.unwritten.sinnoh_roamers import BIRDS, start_roamer
from tools.unwritten.sinnoh_canalave import VALOR
from tools.unwritten.sinnoh_celestic import challenge
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_trainers import SATURN, VERITY_MARS
from tools.unwritten.sinnoh_twinleaf import OPENING, show_during
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_EQ,
    CMP_GE,
    CMP_LT,
    CMP_NE,
    DIR_DOWN,
    DIR_UP,
    make_npc_record,
)

DRAINED, CAVERN, RAID = 314, 316, 312
RESCUE, MARS, ACUITY, ICICLE, REWARD, HEADQUARTERS = range(VALOR + 1, VALOR + 7)


def entrances(body, table, events):
    # Preserve the four arrival indices. Move only the inactive pair off-map.
    def select(sb):
        sb.work_cmp_const(OPENING, RESCUE)
        sb.jump_if(CMP_LT, "quiet")
        for i, door in enumerate(events["warps"]):
            if door[2] == 311:
                sb.emit(struct.pack("<5H", 0x1D8, i, 2047, 0, 2047))
        sb.jump("done")
        sb.label("quiet")
        for i, door in enumerate(events["warps"]):
            if door[2] == RAID:
                sb.emit(struct.pack("<5H", 0x1D8, i, 2047, 0, 2047))
        sb.label("done")
        sb.halt()

    body, script, _ = append_script_entry(body, select)
    table["trailer"] = build_init([(2, script)], [])
    return body


def drained(archive, zone, events, body, text, table, *, floor):
    _, messages = scene_data(archive, zone, range(4))

    def flop(sb):
        sb.narrate(3)
        end(sb)

    body, fish, _ = append_script_entry(body, flop)
    for obj in events["objects"]:
        if obj[1] == 195:
            actor(table, events, obj[0], fish, round(floor(*obj[12:14]) or 0))
        elif obj[0] in (0, 1, 2):
            uid = len(table["npcs"]) + 1

            def speak(sb):
                sb.actors_pause()
                sb.face_player()
                sb.say(obj[0], uid)
                end(sb)

            body, script, _ = append_script_entry(body, speak)
            actor(table, events, obj[0], script, round(floor(*obj[12:14])), LOCAL_FLAG)
    body = show_during(body, table, VALOR, RESCUE)
    return body, patch_gen5_dialogue_table(text, messages)


ACUITY_CAVERN = 319
GUARDIAN_CAUGHT = 0x457D
AZELF_GONE = 0x457F
# The next flag (4580) belongs to the Griseous Orb.
UXIE_GONE = 0x454D
VERITY_CAVERN = 313


def reset_guardians(sb):
    sb.flag_reset(AZELF_GONE)
    sb.flag_reset(UXIE_GONE)
    for work, route in (
        (UNWRITTEN_MESPRIT_STATE, None),
        (UNWRITTEN_CRESSELIA_STATE, 388),
        *BIRDS,
    ):
        sb.work_cmp_const(work, 2)
        sb.jump_if(CMP_NE, f"keep{work}")
        if route is None:
            sb.work_set_const(work, 0)
        else:
            start_roamer(sb, work, route)
        sb.label(f"keep{work}")


def release(archive, zone, events, body, text, table, *, restored):
    _, messages = scene_data(archive, zone, (0, 1, 2, 3, 5))
    # Unwritten has no Marking Map app. Give the first location instead.
    messages[3] = (
        messages[3].split("[PAGE]If you were")[0]
        + "[PAGE]Try Route 201 first.\nWatch the tall grass!"
    )
    uid = len(table["npcs"]) + 1
    rowan = SCENE_ACTOR_BASE

    def meet(sb):
        sb.actors_pause()
        sb.say(0, uid)
        sb.actor_delete(uid)
        sb.narrate(1)
        start_roamer(sb, UNWRITTEN_MESPRIT_STATE, 342)
        sb.actor_new(12, 22, DIR_UP, rowan, ROWAN)
        sb.actor_move(rowan, [walk_cmd(DIR_UP, 7)])
        sb.actor_move_wait()
        for line in (2, 3, 5):
            sb.say(line, rowan)
        sb.actor_move(rowan, [walk_cmd(DIR_DOWN, 7)])
        sb.actor_move_wait()
        sb.actor_delete(rowan)
        end(sb)

    def init(sb):
        sb.flag_set(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, restored)
        sb.jump_if(CMP_LT, "done")
        sb.work_cmp_const(UNWRITTEN_MESPRIT_STATE, 0)
        sb.jump_if(CMP_NE, "done")
        sb.flag_reset(LOCAL_FLAG)
        sb.label("done")
        sb.halt()

    body, entry, _ = append_script_entry(body, meet)
    actor(table, events, 0, entry, 16, LOCAL_FLAG)
    body, entry, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, entry)], [])
    return body, patch_gen5_dialogue_table(text, messages)


def cavern(archive, zone, events, body, text, table, *, restored, trainers=None):
    valor = trainers is not None
    species, slot, line = (482, 0, 3) if valor else (480, 1, 0)
    _, messages = scene_data(archive, zone, range(line + 2))
    uid = len(table["npcs"]) + 1

    def saturn(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(0, uid)
        sb.say(1, uid)
        challenge(sb, trainers[SATURN + 2999])
        sb.say(2, uid)
        sb.work_set_const(OPENING, RESCUE)
        sb.actor_delete(uid)
        sb.jump("done")
        sb.label("lost")
        sb.party_heal()
        sb.label("done")
        end(sb)

    if valor:
        body, script, _ = append_script_entry(body, saturn)
        actor(table, events, 1, script, 16, LOCAL_FLAG)
    guardian = len(table["npcs"]) + 1

    def encounter(sb):
        sb.actors_pause()
        sb.say(line, guardian)
        sb.emit(struct.pack("<4H", OP_WILD_BATTLE, species, 50, 1))
        sb.emit(struct.pack("<2H", OP_WILD_IS_VICTORY, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "lost")
        sb.emit(struct.pack("<2H", OP_WILD_RESULT, 0x8010))
        sb.actor_delete(guardian)
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        sb.work_cmp_const(0x8010, WILD_RESULT_CAUGHT)
        sb.jump_if(CMP_EQ, "caught")
        sb.flag_set(AZELF_GONE if valor else UXIE_GONE)
        sb.narrate(line + 1)
        sb.jump("done")
        sb.label("caught")
        sb.flag_set(GUARDIAN_CAUGHT + slot)
        sb.jump("done")
        sb.label("lost")
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        sb.party_heal()
        sb.label("done")
        end(sb)

    def init(sb):
        sb.flag_set(LOCAL_FLAG + 1)
        if valor:
            sb.flag_set(LOCAL_FLAG)
            sb.work_cmp_const(OPENING, restored)
            sb.jump_if(CMP_LT, "drained")
            sb.emit(struct.pack("<5H", 0x1D8, 0, 2047, 0, 2047))
            sb.jump("check")
            sb.label("drained")
            sb.emit(struct.pack("<5H", 0x1D8, 1, 2047, 0, 2047))
            sb.work_cmp_const(OPENING, VALOR)
            sb.jump_if(CMP_NE, "done")
            sb.flag_reset(LOCAL_FLAG)
            sb.jump("done")
            sb.label("check")
        else:
            sb.work_cmp_const(OPENING, restored)
            sb.jump_if(CMP_LT, "done")
        sb.flag_get(GUARDIAN_CAUGHT + slot)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "done")
        sb.flag_get(AZELF_GONE if valor else UXIE_GONE)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "done")
        sb.flag_reset(LOCAL_FLAG + 1)
        sb.label("done")
        sb.halt()

    body, script, _ = append_script_entry(body, encounter)
    actor(table, events, 0, script, 16, LOCAL_FLAG + 1)
    body, script, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, script)], [])
    return body, patch_gen5_dialogue_table(text, messages)


def verity(archive, zone, events, body, text, table, *, trainers=None):
    raid = trainers is not None
    _, messages = scene_data(
        archive,
        zone,
        (0, 2, 3, 6, 7, *range(9, 16)) if raid else (8, 10),
        names=("[HILBERT]", "Barry"),
    )
    if raid:
        _, rival = scene_data(archive, zone, (13,), names=("Barry",))
        messages.update(rival)
    rowan = len(table["npcs"]) + 1
    dawn, mars, grunt = range(rowan + 1, rowan + 4)

    def professor(sb):
        sb.actors_pause()
        sb.face_player()
        if raid:
            sb.work_cmp_const(OPENING, ACUITY)
            sb.jump_if(CMP_LT, "help")
            sb.say(14, rowan)
            sb.jump("done")
            sb.label("help")
            sb.say(2, rowan)
            sb.say(3, rowan)
            sb.label("done")
        else:
            sb.say(8, rowan)
        end(sb)

    body, script, _ = append_script_entry(body, professor)
    actor(table, events, 5 if raid else 0, script, 16, LOCAL_FLAG + 1)
    obj = next(o for o in events["objects"] if o[0] == (6 if raid else 1))
    line = 7 if raid else 10

    def assist(sb):
        sb.actors_pause()
        sb.face_player()
        if raid:
            sb.work_cmp_const(OPENING, ACUITY)
            sb.jump_if(CMP_LT, "help")
            sb.say(line + 8, dawn)
            sb.jump("done")
            sb.label("help")
        sb.say(line, dawn)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, assist)
    table["npcs"].append(
        make_npc_record(
            uid=dawn,
            obj_id=DAWN,
            scr_id=script,
            x=obj[12],
            z=obj[13],
            direction=obj[6],
            flag=LOCAL_FLAG + 2,
            y_fx=16 * 4096,
        )
    )

    def init(sb):
        for i in range(3):
            sb.flag_set(LOCAL_FLAG + i)
        sb.work_cmp_const(OPENING, RESCUE if raid else VALOR)
        sb.jump_if(CMP_LT, "done")
        if raid:
            sb.work_cmp_const(OPENING, HEADQUARTERS)
            sb.jump_if(CMP_GE, "done")
        sb.work_cmp_const(OPENING, ACUITY if raid else RESCUE)
        sb.jump_if(CMP_LT, "active")
        if not raid:
            sb.jump("done")
        sb.jump("team")
        sb.label("active")
        sb.flag_reset(LOCAL_FLAG)
        sb.label("team")
        sb.flag_reset(LOCAL_FLAG + 1)
        sb.flag_reset(LOCAL_FLAG + 2)
        sb.label("done")
        sb.halt()

    body, setup, _ = append_script_entry(body, init)
    if raid:

        def alert(sb):
            sb.actors_pause()
            sb.say(0, rowan)
            sb.work_set_const(OPENING, MARS)
            end(sb)

        def fight(sb):
            sb.actors_pause()
            sb.face_player()
            sb.say(9, mars)
            challenge(sb, trainers[VERITY_MARS + 2999])
            for line in (10, 11, 12):
                sb.say(line, mars)
            for uid in (mars, grunt, *range(1, rowan)):
                sb.actor_delete(uid)
            sb.flag_set(LOCAL_FLAG)
            sb.say(13, rowan)
            sb.say(14, rowan)
            sb.work_set_const(OPENING, ACUITY)
            sb.jump("done")
            sb.label("lost")
            sb.party_heal()
            sb.label("done")
            end(sb)

        def complaint(sb):
            sb.actors_pause()
            sb.face_player()
            sb.say(6, grunt)
            end(sb)

        body, script, _ = append_script_entry(body, fight)
        actor(table, events, 7, script, 16, LOCAL_FLAG)
        body, script, _ = append_script_entry(body, complaint)
        actor(table, events, 8, script, 16, LOCAL_FLAG)
        body, scene, _ = append_script_entry(body, alert)
        scenes = [(OPENING, RESCUE, scene)]
    else:
        from tools.unwritten.sinnoh_verity import lake_verity

        body, text = lake_verity(archive, zone, events, body, text, table, setup=setup)
    if raid:
        table["trailer"] = build_init([(2, setup)], scenes)
    return body, patch_gen5_dialogue_table(text, messages)
