"""One-shot homecomings on Continue after Accumula."""

from __future__ import annotations

import struct

from tools.story.cinematic_director import OP_BGM_CHANGE_MAP, face_cmd, hop_in_place_cmd, walk_cmd
from tools.unwritten import story_scripts as story
from tools.unwritten.story_dialogue import load_all_scene_strings
from tools.unwritten.story_johto_siege import SiegeScriptBuilder, append_script_entry

# The two EventWork arrays have different upper bounds. Native Continue writes
# these values after choosing an era in unwritten_prepare_true_ending_continue_spawn.
EPILOGUE_PENDING = 0x41F1
ASPERTIA_EPILOGUE_PENDING = 0x41AD
HILBERT, BOTH, ROSA = 2, 3, 4

NUVEMA_HOME_SCR = 780
NUVEMA_HOME_INIT = 781
NUVEMA_HOME_ENT = 390
NUVEMA_HOME_TXT = 429
ASPERTIA_HOME_INIT = 857

HOME_PROGRESS = 0x4085
LOOKER_VISIT, LOOKER_DEFERRED = 2, 99
MOM = 0
BEDROOM_SCR, BEDROOM_INIT, BEDROOM_ENT, BEDROOM_TXT = 782, 783, 391, 430
CELEBI_UID = 245


def _replace_init(scripts, entities, init_id, entity_id, expected, updated):
    if scripts[init_id] != expected:
        raise ValueError(f"Unexpected home scene table {init_id}")
    scripts[init_id] = updated
    if entities is not None:
        # The field reads the copy at the end of the zone entity file.
        room = entities[entity_id]
        offset = 4 + struct.unpack_from("<I", room)[0]
        if room[offset:] != expected:
            raise ValueError(f"Home entity {entity_id} and scene table disagree")
        entities[entity_id] = room[:offset] + updated


def _finish(sb: SiegeScriptBuilder):
    sb.finish_all()
    sb.actors_unpause()
    sb.label("done")
    sb.halt()


def install_epilogues(bw1_scripts, bw1_texts, bw1_entities, vol2_scripts, vol2_texts, vol2_entities):
    lines = load_all_scene_strings()
    bw1_texts[NUVEMA_HOME_TXT], (name, welcome, alone) = story._append_texts(
        bw1_texts[NUVEMA_HOME_TXT],
        [lines[key] for key in ("HOME_HILBERT_DEX", "HOME_WELCOME", "HOME_ALONE")],
    )

    # Scene conditions are checked every field frame. Looker must wait for a
    # fresh arrival from the stairs or door, or his walk starts inside the table.
    def restore_visit(sb: SiegeScriptBuilder):
        sb.work_cmp_const(HOME_PROGRESS, LOOKER_DEFERRED)
        sb.jump_if(story.CMP_NE, "done")
        sb.work_set_const(HOME_PROGRESS, LOOKER_VISIT)
        sb.flag_reset(0x02E0)
        sb.label("done")
        sb.halt()

    def nuvema(sb: SiegeScriptBuilder):
        sb.work_set_const(EPILOGUE_PENDING, 0)
        sb.work_cmp_const(story.UNWRITTEN_WORK_CAMPAIGN_STAGE, story.STAGE_TRUE_ENDING)
        sb.jump_if(story.CMP_NE, "done")
        sb.actors_pause()
        sb.follower_recall()
        sb.narrate(name)
        sb.sleep(32)
        sb.choreograph({
            story.ACTOR_UID_PLAYER: (walk_cmd(story.DIR_UP, 3), face_cmd(story.DIR_RIGHT)),
            MOM: (face_cmd(story.DIR_LEFT),),
        })
        sb.camera_take_control()
        sb.camera_pan(5.5, 6, frames=20)
        sb.say(welcome, MOM)
        sb.say(alone, MOM)
        sb.sleep(120)
        sb.dim(0, 16)
        sb.camera_release(1)
        sb.work_cmp_const(HOME_PROGRESS, LOOKER_VISIT)
        sb.jump_if(story.CMP_NE, "resume")
        sb.work_set_const(HOME_PROGRESS, LOOKER_DEFERRED)
        sb.label("resume")
        sb.follower_release()
        sb.dim(16, 0)
        _finish(sb)

    kitchen, on_load, _ = append_script_entry(bw1_scripts[NUVEMA_HOME_SCR], restore_visit)
    bw1_scripts[NUVEMA_HOME_SCR], entry, _ = append_script_entry(kitchen, nuvema)
    init = bytes.fromhex("01000800000004000500000000008540000001008540020004000000")
    triggers = struct.pack("<3H", EPILOGUE_PENDING, HILBERT, entry)
    header = struct.pack("<HI3H", 1, 14, 2, on_load, 0) + init[6:14]
    _replace_init(bw1_scripts, bw1_entities, NUVEMA_HOME_INIT, NUVEMA_HOME_ENT,
                  init, header + triggers + init[14:])

    from tools.unwritten import placements

    gift = placements.load()["ending_gift"]
    species = placements.species(gift["species"])
    bw1_texts[BEDROOM_TXT], (empty, visitor, click, joined, names) = story._append_texts(
        bw1_texts[BEDROOM_TXT],
        [lines[key] for key in ("ROOM_EMPTY", "ROOM_VISITOR", "ROOM_CLICK", "ROOM_JOIN", "ROOM_NAMES")],
    )

    def bedroom(sb: SiegeScriptBuilder):
        sb.work_set_const(EPILOGUE_PENDING, 0)
        sb.work_cmp_const(story.UNWRITTEN_WORK_CAMPAIGN_STAGE, story.STAGE_TRUE_ENDING)
        sb.jump_if(story.CMP_NE, "done")
        sb.actors_pause()
        sb.bgm_silence()
        sb.sleep(60)
        sb.narrate(empty)
        sb.work_set_const(story.UNWRITTEN_WORK_STORY_ACTION, story.ACTION_CELEBI_LIGHT)
        sb.sleep(45)
        sb.pokemon_cry(species, wait=True)
        sb.camera_take_control()
        sb.camera_pan(6, 4.5, frames=18)
        sb.actor_new(8, 3, story.DIR_LEFT, CELEBI_UID, story.OBJ_CELEBI)
        sb.choreograph({
            CELEBI_UID: (walk_cmd(story.DIR_LEFT, 3), walk_cmd(story.DIR_DOWN, 1),
                         hop_in_place_cmd(story.DIR_DOWN)),
        })
        sb.narrate(visitor)
        sb.sleep(28)
        sb.choreograph({CELEBI_UID: (walk_cmd(story.DIR_DOWN, 1, speed="slow"),)})
        sb.sleep(32)
        sb.narrate(click)
        sb.actor_delete(CELEBI_UID)
        sb.dim(0, 6)
        sb.dim(6, 0)
        sb.se_play()
        sb.pokemon_party_add(species, gift["level"])
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(story.CMP_NE, "joined")
        sb.work_set_const(EPILOGUE_PENDING, BOTH)
        sb.jump("resume")
        sb.label("joined")
        sb.flag_set(int(gift["flag"], 16))
        sb.pokemon_cry(species, wait=True)
        sb.narrate(joined)
        sb.sleep(30)
        sb.narrate(names)
        sb.sleep(48)
        sb.label("resume")
        sb.emit(struct.pack("<H", OP_BGM_CHANGE_MAP))
        sb.camera_release(18)
        _finish(sb)

    bw1_scripts[BEDROOM_SCR], entry, _ = append_script_entry(bw1_scripts[BEDROOM_SCR], bedroom)
    init = bytes.fromhex("01000200000000008140000005000000")
    trigger = struct.pack("<3H", EPILOGUE_PENDING, BOTH, entry)
    _replace_init(bw1_scripts, bw1_entities, BEDROOM_INIT, BEDROOM_ENT,
                  init, init[:8] + trigger + init[8:])

    vol2_texts[story.ASPERTIA_HOUSE_TXT], (morning, scratch) = story._append_texts(
        vol2_texts[story.ASPERTIA_HOUSE_TXT],
        [lines["HOME_MORNING"], lines["HOME_ROSA_DEX"]],
    )

    def aspertia(sb: SiegeScriptBuilder):
        sb.work_set_const(ASPERTIA_EPILOGUE_PENDING, 0)
        sb.work_cmp_const(story.UNWRITTEN_WORK_CAMPAIGN_STAGE, story.STAGE_TRUE_ENDING)
        sb.jump_if(story.CMP_NE, "done")
        sb.actors_pause()
        sb.stage_player(4, 6, story.DIR_UP)
        sb.choreograph({MOM: (face_cmd(story.DIR_DOWN),)})
        sb.camera_take_control()
        sb.camera_pan(4.5, 5.5, frames=18)
        sb.say(morning, MOM)
        sb.choreograph({story.ACTOR_UID_PLAYER: (face_cmd(story.DIR_DOWN), (story.MOV_ELLIPSIS, 1))})
        sb.sleep(16)
        sb.narrate(scratch)
        sb.sleep(32)
        sb.camera_release(20)
        _finish(sb)

    vol2_scripts[story.ASPERTIA_HOUSE_SCR], entry, _ = append_script_entry(
        vol2_scripts[story.ASPERTIA_HOUSE_SCR], aspertia,
    )
    init = bytes.fromhex("020001000000040002000000030012000000000000000000")
    # Keep all three original load handlers. The new type 1 offset is relative
    # to the end of its own header, before the existing headers.
    scene = struct.pack("<HI", 1, len(init)) + init + struct.pack("<4H", ASPERTIA_EPILOGUE_PENDING, ROSA, entry, 0)
    _replace_init(vol2_scripts, vol2_entities, ASPERTIA_HOME_INIT, story.ASPERTIA_HOUSE_ENT, init, scene)
