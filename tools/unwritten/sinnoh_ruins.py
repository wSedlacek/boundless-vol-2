"""Party-dependent ruins entrances and animated floor switches."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import LOCAL_FLAG, build_init
from tools.unwritten.sinnoh_events import encounter
from tools.unwritten.sinnoh_oreburgh import scene_data, actor
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import CMP_EQ, CMP_NE, make_trigger_record

CHAMBERS = {588: (379, 0x51E9), 590: (378, 0x51EA), 592: (377, 0x51EB)}
TEMPLE = 283
REGIGIGAS = 0x4585
STAT = 0x8010


def check_event_regigigas(sb, found):
    for slot in range(6):
        sb.emit(struct.pack("<3H", 0xFE, STAT, slot))
        sb.work_cmp_const(STAT, 486)
        sb.jump_if(CMP_NE, f"next{slot}")
        sb.emit(struct.pack("<4H", 0x110, STAT, slot, 0x6D))
        sb.work_cmp_const(STAT, 1)
        sb.jump_if(CMP_EQ, found)
        sb.label(f"next{slot}")


def entrance(body, table, warps):
    pair = [i for i, w in enumerate(warps) if w[2] in CHAMBERS]
    if not pair:
        return body
    [inner] = pair
    outer = inner - 1
    if (
        outer < 0
        or warps[outer][:2] != warps[inner][:2]
        or warps[outer][2] + 1 != warps[inner][2]
        or table["trailer"] != bytes(4)
    ):
        raise ValueError("Unexpected ruins entrance layout or competing startup")

    def check(sb):
        _, state = CHAMBERS[warps[inner][2]]
        sb.work_cmp_const(state, 2)
        sb.jump_if(CMP_NE, "party")
        sb.work_set_const(state, 0)
        sb.label("party")
        check_event_regigigas(sb, "event")
        sb.emit(struct.pack("<5H", 0x1D8, inner, 2047, 0, 2047))
        sb.halt()
        sb.label("event")
        sb.emit(struct.pack("<5H", 0x1D8, outer, 2047, 0, 2047))
        sb.halt()

    body, entry, _ = append_script_entry(body, check)
    table["trailer"] = build_init([(2, entry)], [])
    return body


def chamber(archive, zone, events, body, text, table, *, room):
    from tools.unwritten.sinnoh_twinleaf import OPENING
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_CHAMPION_STAGE
    from tools.unwritten.story_scripts import CMP_LT

    _, messages = scene_data(archive, zone, range(7))
    species, caught = CHAMBERS[room]
    dots = sorted(events["triggers"])
    if [d[0] for d in dots] != list(range(3, 10)):
        raise ValueError(f"Bad dot layout in chamber {room}")
    flags = range(LOCAL_FLAG, LOCAL_FLAG + 7)

    def reset(sb):
        for flag in flags:
            sb.flag_reset(flag)
        sb.halt()

    body, entry, _ = append_script_entry(body, reset)
    table["trailer"] = build_init([(2, entry)], [])

    def all_lit(sb, label):
        for flag in flags:
            sb.flag_get(flag)
            sb.work_cmp_const(STAT, 1)
            sb.jump_if(CMP_NE, label)

    def step(sb):
        sb.flag_get(active)
        sb.work_cmp_const(STAT, 1)
        sb.jump_if(CMP_EQ, "silent")
        sb.flag_set(active)
        all_lit(sb, "silent")
        sb.work_cmp_const(OPENING, UNWRITTEN_SINNOH_CHAMPION_STAGE)
        sb.jump_if(CMP_LT, "silent")
        check_event_regigigas(sb, "activate")
        sb.jump("silent")
        sb.label("activate")
        sb.actors_pause()
        sb.narrate(1)
        end(sb)
        sb.label("silent")
        sb.halt()

    for active, (_, x, z, *_) in zip(flags, dots, strict=True):
        body, entry, _ = append_script_entry(body, step)
        table["triggers"].append(
            make_trigger_record(
                scr_id=entry, expected_val=0, work_id=caught, x=x, z=z, y_px=16
            )
        )

    def statue(sb):
        sb.actors_pause()
        sb.work_cmp_const(caught, 0)
        sb.jump_if(CMP_NE, "caught")
        sb.work_cmp_const(OPENING, UNWRITTEN_SINNOH_CHAMPION_STAGE)
        sb.jump_if(CMP_LT, "early")
        check_event_regigigas(sb, "eligible")
        sb.narrate(5)
        end(sb)
        sb.label("eligible")
        all_lit(sb, "quiet")
        sb.narrate(2)
        encounter(sb, species, 30, caught, missed_message=3)
        sb.label("quiet")
        sb.narrate(0)
        end(sb)
        sb.label("early")
        sb.narrate(4 if room == 592 else 6)
        end(sb)
        sb.label("caught")
        sb.narrate(3)
        end(sb)

    body, entry, _ = append_script_entry(body, statue)
    for obj in events["background"]:
        if obj[0] == 2:
            table["bgs"].append(
                struct.pack("<4H3i", entry, 0, 0, 0, obj[2], obj[4], 16)
            )
    return body, patch_gen5_dialogue_table(text, messages)


def temple(archive, zone, events, body, text, table):
    from tools.unwritten.sinnoh_actors import ACTOR_BASE
    from tools.unwritten.sinnoh_twinleaf import OPENING
    from tools.unwritten.story_scripts import CMP_LT, DIR_DOWN, make_npc_record
    from tools.unwritten.unwritten_layout import (
        UNWRITTEN_SINNOH_CHAMPION_STAGE,
        UNWRITTEN_SINNOH_REGIDRAGO_WORK,
        UNWRITTEN_SINNOH_REGIELEKI_WORK,
    )

    _, messages = scene_data(archive, zone, range(4))
    uid = len(table["npcs"]) + 1

    def awaken(sb):
        sb.actors_pause()
        for species in (377, 378, 379):
            sb.emit(struct.pack("<4H", 0x118, species, STAT, 0x8011))
            sb.work_cmp_const(STAT, 1)
            sb.jump_if(CMP_NE, "sleep")
        sb.say(2, uid)
        encounter(sb, 486, 1, None, uid, caught_flag=REGIGIGAS)
        sb.label("sleep")
        sb.narrate(0)
        end(sb)

    body, entry, _ = append_script_entry(body, awaken)
    actor(table, events, 0, entry, 16, REGIGIGAS)

    first = max(10, struct.unpack_from("<H", text, 2)[0])
    shrines = (
        (8, 12, 1070, "Regieleki", UNWRITTEN_SINNOH_REGIELEKI_WORK, LOCAL_FLAG, first),
        (14, 12, 1071, "Regidrago", UNWRITTEN_SINNOH_REGIDRAGO_WORK, LOCAL_FLAG + 1, first + 2),
    )
    locked_msg = first + 4
    messages[locked_msg] = "An ancient seal hums quietly.\nReturn as Sinnoh Champion."
    for x, z, species, name, work, flag, msg_base in shrines:
        messages[msg_base] = f"An ancient orb resonates with\n{name}'s power. Challenge {name}?"
        messages[msg_base + 1] = f"{name} appeared!"
        shrine_uid = len(table["npcs"]) + 1

        def challenge_shrine(sb, sp=species, wk=work, suid=shrine_uid, mb=msg_base, lmsg=locked_msg):
            sb.actors_pause()
            sb.work_cmp_const(OPENING, UNWRITTEN_SINNOH_CHAMPION_STAGE)
            sb.jump_if(CMP_LT, "locked")
            sb.confirm(mb, "cancel")
            sb.narrate(mb + 1)
            encounter(sb, sp, 70, wk, suid)
            sb.label("locked")
            sb.narrate(lmsg)
            sb.label("cancel")
            end(sb)

        body, scr, _ = append_script_entry(body, challenge_shrine)
        table["npcs"].append(
            make_npc_record(
                uid=shrine_uid,
                obj_id=ACTOR_BASE + 87,
                scr_id=scr,
                x=x,
                z=z,
                direction=DIR_DOWN,
                y_fx=16 * 4096,
                flag=flag,
            )
        )

    def init(sb):
        for _, _, _, _, work, flag, _ in shrines:
            sb.flag_reset(flag)
            sb.work_cmp_const(work, 1)
            sb.jump_if(CMP_NE, f"keep{work}")
            sb.flag_set(flag)
            sb.label(f"keep{work}")
        sb.halt()

    body, init_entry, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, init_entry)], [])
    return body, patch_gen5_dialogue_table(text, messages)


IRON_CHAMBER = 294


def diancie(archive, zone, events, body, text, table):
    from tools.unwritten.sinnoh_actors import ACTOR_BASE
    from tools.unwritten.sinnoh_twinleaf import OPENING
    from tools.unwritten.story_scripts import CMP_LT, DIR_DOWN, make_npc_record
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_CHAMPION_STAGE, UNWRITTEN_SINNOH_DIANCIE_WORK

    uid = len(table["npcs"]) + 1
    first = max(10, struct.unpack_from("<H", text, 2)[0])
    messages = {
        first: "A pink crystal gleams in the stone.\nChallenge Diancie?",
        first + 1: "Diancie appeared in a burst of light!",
        first + 2: "A pink crystal slumbers here.\nReturn as Sinnoh Champion.",
    }

    def challenge(sb):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, UNWRITTEN_SINNOH_CHAMPION_STAGE)
        sb.jump_if(CMP_LT, "locked")
        sb.confirm(first, "cancel")
        sb.narrate(first + 1)
        encounter(sb, 967, 70, UNWRITTEN_SINNOH_DIANCIE_WORK, uid)
        sb.label("locked")
        sb.narrate(first + 2)
        sb.label("cancel")
        end(sb)

    def init(sb):
        sb.flag_reset(LOCAL_FLAG)
        sb.work_cmp_const(UNWRITTEN_SINNOH_DIANCIE_WORK, 1)
        sb.jump_if(CMP_NE, "keep")
        sb.flag_set(LOCAL_FLAG)
        sb.label("keep")
        sb.halt()

    body, scr, _ = append_script_entry(body, challenge)
    table["npcs"].append(
        make_npc_record(
            uid=uid,
            obj_id=ACTOR_BASE + 87,
            scr_id=scr,
            x=9,
            z=8,
            direction=DIR_DOWN,
            y_fx=144 * 4096,
            flag=LOCAL_FLAG,
        )
    )
    body, init_entry, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, init_entry)], [])
    return body, patch_gen5_dialogue_table(text, messages)


def _floor_model(source, texture, palette):
    from tools.unwritten import hgss_to_bw2_map as maps

    # Reuse the chamber's one-material statue container for a tile-sized floor quad.
    raw = bytearray(
        maps.rename_bmd0_material_bindings(
            source, {"kingSta": texture}, {"kingSta_pl": palette}
        )
    )
    block = struct.unpack_from("<I", raw, 16)[0]
    start = block + struct.unpack_from("<I", raw, block + 28)[0]
    materials, shapes = struct.unpack_from("<II", raw, start + 8)
    mat = start + materials + 128
    shape = start + shapes + 40
    if struct.unpack_from("<HH", raw, mat) != (0, 44) or raw[shape + 8] != 16:
        raise ValueError("Unexpected ruins prop layout")
    raw[mat + 12] |= 0xC0
    struct.pack_into("<HH", raw, mat + 32, 16, 16)
    # The model has a 16x position scale. A width of 4096 spans one tile.
    dl = bytearray(struct.pack("<3I", 0x23222040, 1, 0x7FFF))
    for i, (u, v) in enumerate(((0, 0), (256, 0), (256, 256), (0, 256))):
        if i == 1:
            dl.extend(struct.pack("<I", 0x23222322))
        if i == 3:
            dl.extend(struct.pack("<I", 0x00412322))
        dl.extend(struct.pack("<HHhhhxx", u, v, (u - 128) * 16, 0, (v - 128) * 16))
    raw[shape + 16 :] = dl
    struct.pack_into("<I", raw, shape + 12, len(dl))
    for offset, base in (
        (8, 0),
        (block + 4, block),
        (start, start),
        (start + 16, start),
    ):
        struct.pack_into("<I", raw, offset, len(raw) - base)
    struct.pack_into("<4H", raw, start + 36, 4, 1, 0, 1)
    return bytes(raw)


def install_floors(archive, data, lands, locations, first):
    from tools.unwritten import hgss_to_bw2_map as maps

    result = {}
    ids = data["prop_models"]
    for room in CHAMBERS:
        zone = data["zones"][room]
        area = zone["area"]
        source = archive.read(f"areas/{area}.ab")
        bundle = maps.parse_bw2_prop_bundle(source)
        statue = bundle["model_blobs"][bundle["resource_ids"].index(ids.index(470))]
        bank = data["areas"][area]["prop_bank"]
        target = maps.read_nitro_tex_set(archive.read(f"props/{bank}.nsbtx"))
        frames = maps.read_nitro_tex_set(archive.read(f"ruins/{room}.nsbtx"))
        palette = frames.palettes[0][0]
        if any(params >> 16 != 0x490 for _, params, _ in frames.textures):
            raise ValueError("Expected 16x16 A3I5 ruins frames")
        # The unlit tile is already on the ground. Leave its surrounding stone visible.
        frames.texels = bytes(
            value if value != frames.texels[i % 256] else 0
            for i, value in enumerate(frames.texels)
        )
        names = [v[0] for v in frames.textures[-4:]]
        maps.merge_nitro_tex_set(target, frames, req_textures=names, allow_rename=False)
        models = [
            (len(ids) + phase, _floor_model(statue, name, palette))
            for phase, name in enumerate(names)
        ]
        result[area] = (
            maps.append_models_to_prop_bundle(source, models),
            maps.write_nitro_tex_set(target),
        )
        _, _, _, (index,) = locations[zone["matrix"]]
        model, grid, raw = maps.unpack_bw2_wb_chunk(lands[index - first])
        props = maps.unpack_bw2_props(raw)
        for entry, x, z, *_ in data["events"][zone["events"]]["triggers"]:
            for phase in range(4):
                props.append(
                    dict(
                        resource_id=len(ids) + phase,
                        x=(16 * x - 248) * 4096,
                        y=16 * 4096 + 1024,
                        z=(248 - 16 * z) * 4096,
                        rotation_y=0x5D00 + phase * 8 + entry - 3,
                    )
                )
        lands[index - first] = maps.pack_bw2_wb_chunk(
            model, grid, maps.pack_bw2_props(props), strip_embedded_tex=False
        )
    return result
