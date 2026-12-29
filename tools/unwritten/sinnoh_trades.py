"""Translate Reforged's four local trades into Unwritten field offers."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten import build_unwritten_pak as pak
from tools.unwritten.field_events import entry_offset
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.story_scripts import CMP_EQ, CMP_NE

ARCHIVE = "a/1/6/3"
BASE = 48  # 35 modern offers followed by 13 Act I offers.
TRADE_STATE = 0x50B8
MEISTER_MET = 1 << 4
# (source bank, entry, graphic) -> offer, first message, original completion flag
TRADERS = {
    (60, 1, 8): (0, 0, 133),
    (84, 2, 1): (1, 9, 134),
    (180, 2, 13): (2, 2, 244),
    (1122, 2, 20): (3, 2, 245),
}
MOTHER = (180, 1, 11)


def install(rom, archive, system):
    from ndspy.narc import NARC
    from tools.unwritten.sinnoh_scripts import dialogue

    records = pak.load_narc(rom, ARCHIVE)
    source = NARC(archive.read("trades.narc")).files
    bank = archive.read("messages/370.bin")
    first = struct.unpack_from("<H", system[37], 2)[0]
    if (
        len(records) != BASE
        or len(source) != 4
        or struct.unpack_from("<H", bank)[0] != 8
    ):
        raise ValueError("Unexpected Reforged or Unwritten trade layout")
    names = {first + i: dialogue(message_words(bank, i)) for i in range(8)}
    pairs = ((63, 66), (441, 418), (93, 308), (129, 456))
    for i, row in enumerate(source):
        values = struct.unpack("<20I", row)
        species, *ivs, ability, trainer = values[:9]
        pid, item, gender, _, language, wanted = values[14:]
        if (species, wanted) != pairs[i]:
            raise ValueError(f"Unexpected Reforged trade {i}")
        # A level of zero takes the partner's level at exchange time. The
        # native Sinnoh branch reads the fixed PID from the unused word at 0x54.
        records.append(
            struct.pack(
                "<27I",
                BASE + i,
                species,
                0,
                0,
                *ivs,
                ability,
                pid % 25,
                255,
                trainer,
                *values[9:14],
                item,
                gender,
                pid,
                language,
                wanted,
                2,
                first + i,
                first + 4 + i,
            )
        )
    system[37] = patch_gen5_dialogue_table(system[37], names)
    pak.save_narc(rom, "a/0/0/2", system)
    pak.save_narc(rom, ARCHIVE, records)


def identify(zone, raw, entry, gfx):
    key = (zone["script"], entry, gfx)
    if key == MOTHER:
        return key
    if key not in TRADERS:
        return None
    i, _, flag = TRADERS[key]
    pos = entry_offset(raw, entry - 1)
    if (
        not raw.startswith(struct.pack("<2H", 32, flag), pos + 8)
        or struct.pack("<HBH", 0x226, i, 41) not in raw[pos : pos + 132]
        or struct.pack("<5H", 0x229, 0x8004, 0x22A, 30, flag)
        not in raw[pos : pos + 210]
    ):
        raise ValueError(f"Unexpected Reforged trade script {key}")
    return key


def messages(key, bank):
    from tools.unwritten.sinnoh_scripts import dialogue

    if key == MOTHER:
        lines = range(2)
    else:
        i, first, _ = TRADERS[key]
        lines = range(0 if i == 3 else first, first + 5)
    return {line: dialogue(message_words(bank, line)) for line in lines}


def serve(sb, key):
    result, member = 0x8010, 0x8011

    def test(mask, label):
        sb.emit(struct.pack("<6H", 0x29, result, TRADE_STATE, 0x12, result, mask))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, label)

    def say(line):
        sb.parent_actor_msg(line)
        sb.last_key_wait()
        sb.actor_msg_close()

    sb.actors_pause()
    sb.se_play()
    sb.face_player()
    if key == MOTHER:
        test(1 << 2, "complete")
        say(0)
        sb.jump("done")
        sb.label("complete")
        say(1)
    else:
        i, first, _ = TRADERS[key]
        test(1 << i, "complete")
        if i == 3:
            test(MEISTER_MET, "offer")
            say(0)
            # BW2 records each language automatically as the Pokémon enters the Dex.
            sb.emit(struct.pack("<3H", 0x13, TRADE_STATE, MEISTER_MET))
            say(1)
            sb.jump("done")
            sb.label("offer")
        sb.parent_actor_msg(first)
        sb.yes_no(result)
        sb.actor_msg_close()
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, "declined")
        sb.emit(struct.pack("<5H", 0x107, 0, result, member, 0))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_EQ, "declined")
        sb.emit(struct.pack("<4H", 0x1B5, result, BASE + i, member))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, "wrong")
        sb.emit(struct.pack("<3H", 0x1B4, BASE + i, member))
        sb.emit(struct.pack("<3H", 0x13, TRADE_STATE, 1 << i))
        say(first + 1)
        sb.jump("done")
        for offset, label in enumerate(("wrong", "declined", "complete"), 2):
            sb.label(label)
            say(first + offset)
            sb.jump("done")
    sb.label("done")
    sb.finish_all()
    sb.actors_unpause()
    sb.halt()
