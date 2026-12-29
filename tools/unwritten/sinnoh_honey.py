"""Reforged Honey Trees in source trainer-ID order."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten import hgss_to_bw2_map as maps
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.kanto import OP_WILD_BATTLE, OP_WILD_BATTLE_END, OP_WILD_IS_VICTORY
from tools.unwritten.sinnoh_scripts import dialogue
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import CMP_EQ, CMP_NE, UNWRITTEN_WORK_STORY_ACTION as ACTION

HONEY = 94
RESULT, SPECIES = 0x8010, 0x8011


def locations(archive, data):
    zones = data["honey_trees"]
    tree = data["prop_models"].index(619)
    found = {}
    for matrix in {data["zones"][i]["matrix"] for i in zones}:
        raw = archive.read(f"matrix/{matrix}.bin")
        owners, _, w, h = struct.unpack_from("<4H", raw)
        for cell, (chunk,) in enumerate(
            struct.iter_unpack("<I", raw[8 : 8 + 4 * w * h])
        ):
            if chunk == 0xFFFFFFFF:
                continue
            zone = (
                struct.unpack_from("<I", raw, 8 + 4 * (w * h + cell))[0]
                if owners
                else 256
            )
            if zone not in zones:
                continue
            props = maps.unpack_bw2_wb_chunk(archive.read(f"land/{chunk}.wb"))[2]
            for prop in maps.unpack_bw2_props(props):
                if prop["resource_id"] != tree:
                    continue
                if zone in found:
                    raise ValueError(f"Duplicate Honey Tree in map {zone}")
                x = cell % w * 32 + 16 + prop["x"] // 65536
                z = cell // w * 32 + 16 - prop["z"] // 65536
                found[zone] = zones.index(zone), x, z, prop["y"] // 4096
    if set(found) != set(zones):
        raise ValueError("Missing Reforged Honey Tree model")
    return found


def tree_resource(index):
    return maps.BW2_PROP_MAX_RESOURCE_ID - index


def animated_bundle(archive, data, area, raw):
    # The field shares an animation player per resource. Trees in the same
    # area need distinct resources because their timers run independently.
    indices = [
        i
        for i, zone in enumerate(data["honey_trees"])
        if data["zones"][zone]["area"] == area
    ]
    if not indices:
        return raw
    bundle = maps.parse_bw2_prop_bundle(raw)
    source = bundle["resource_ids"].index(data["prop_models"].index(619))
    infos = bundle["info_blobs"]
    models = bundle["model_blobs"]
    model = models.pop(source)
    infos.pop(source)
    clips = [archive.read(f"wild/tree{i}.nsbca") for i in (1, 2, 3)]
    for index in indices:
        rid = tree_resource(index)
        if rid <= len(data["prop_models"]):
            raise ValueError("Honey Tree ID overlaps a Sinnoh model")
        info = bytearray(maps.build_static_prop_resource_info(rid))
        info[16:18] = bytes((4, index))
        for i, clip in enumerate(clips):
            struct.pack_into("<I", info, 20 + 4 * i, len(info) - 16)
            info.extend(clip)
        infos.append(bytes(info))
        models.append(model)
    return maps.pack_bw2_prop_bundle(infos, models, bundle["reserved_byte"])


def install(archive, tree, table, body, text):
    index, x, z, height = tree
    bank = archive.read("messages/213.bin")
    first = struct.unpack_from("<H", text, 2)[0]
    messages = {first + i: dialogue(message_words(bank, 46 + i)) for i in range(6)}
    slots = struct.unpack("<18I", archive.read("wild/honey.bin"))

    def interact(sb):
        sb.actors_pause()
        sb.work_set_const(ACTION, 0x100 + index)
        sb.work_cmp_const(ACTION, 0)
        sb.jump_if(CMP_EQ, "empty")
        sb.work_cmp_const(ACTION, 1)
        sb.jump_if(CMP_EQ, "waiting")
        for slot, species in enumerate(slots):
            sb.work_set_const(SPECIES, species)
            sb.work_cmp_const(ACTION, 2 + slot)
            sb.jump_if(CMP_EQ, "battle")
        sb.jump("done")
        sb.label("battle")
        sb.work_set_const(ACTION, 0x140 + index)
        sb.emit(struct.pack("<4H", OP_WILD_BATTLE, SPECIES, ACTION, 0))
        sb.emit(struct.pack("<2H", OP_WILD_IS_VICTORY, RESULT))
        sb.work_cmp_const(RESULT, 0)
        sb.jump_if(CMP_NE, "won")
        sb.party_heal()
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        sb.jump("done")
        sb.label("won")
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        sb.jump("check")
        for label, offset in (("empty", 0), ("waiting", 2)):
            sb.label(label)
            sb.emit(struct.pack("<4H", 0xB8, HONEY, 1, RESULT))
            sb.work_cmp_const(RESULT, 0)
            sb.jump_if(CMP_NE, label + "Offer")
            sb.narrate(first + offset)
            sb.jump("done")
            sb.label(label + "Offer")
            sb.narrate(first + offset + 1)
            sb.jump("offer")
        sb.label("check")
        sb.emit(struct.pack("<4H", 0xB8, HONEY, 1, RESULT))
        sb.work_cmp_const(RESULT, 0)
        sb.jump_if(CMP_EQ, "done")
        sb.label("offer")
        sb.confirm(first + 4, "done")
        sb.emit(struct.pack("<4H", 0xB6, HONEY, 1, RESULT))
        sb.work_cmp_const(RESULT, 0)
        sb.jump_if(CMP_EQ, "done")
        sb.work_set_const(ACTION, 0x120 + index)
        sb.narrate(first + 5)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, interact)
    for u in (x - 1, x):
        for v in (z - 1, z):
            table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, u, v, height))
    return body, patch_gen5_dialogue_table(text, messages)
