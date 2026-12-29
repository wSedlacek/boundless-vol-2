"""Sinnoh ribbon services and the Resort Area membership desk."""

import struct
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.kanto import build_init, WORK_LOCAL_SCENE
from tools.unwritten.sinnoh_oreburgh import actor
from tools.unwritten.sinnoh_scripts import dialogue, CARRYOVER_RECEIPTS
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_EQ,
    CMP_NE,
    DIR_DOWN,
    UNWRITTEN_WORK_STORY_ACTION as ACTION,
)

MARKET, JULIA, FOOTSTEP, CLUB, SPA = 157, 158, 375, 461, 462
MEMBER = 0x2000
MON = "\uf000\u0100\u0001\u0000"
AWARDS = ("Smile", "Alert", "Shock", "Downcast", "Careless", "Relax", "Snooze")


def messages(archive, zone, indices):
    bank = archive.read(f"messages/{zone['text']}.bin")
    lines = {}
    for line in indices:
        words = message_words(bank, line)
        names = [None] * 4
        for k, c in enumerate(words):
            if c != 0xFFFE:
                continue
            kind, size, slot, arg = words[k + 1 : k + 5]
            if kind not in (0x100, 0x101, 0x103) or size != 2 or arg:
                raise ValueError(f"Unexpected ribbon text {zone['text']}/{line}")
            names[slot] = "[HILBERT]" if kind == 0x103 else MON
            words[k + 1] = 0x103
        lines[line] = dialogue(words, names=names)
    return lines


def branch(sb, value, target):
    sb.work_cmp_const(ACTION, value)
    sb.jump_if(CMP_EQ, target)


def lead(sb):
    sb.work_set_const(ACTION, 0x221)
    branch(sb, 6, "done")
    sb.emit(struct.pack("<HBH", 0x54, 0, ACTION))


def ask(sb, uid, line, target):
    sb.actor_msg(line, uid)
    sb.yes_no()
    sb.actor_msg_close()
    sb.work_cmp_const(0x8020, 0)
    sb.jump_if(CMP_NE, target)


def club(archive, zone, events, body, text, table, *, base):
    lines = messages(archive, zone, range(15))
    raw = archive.read(f"scripts/{zone['script']}.bin")
    for tier, price in enumerate((10000, 100000, 999999)):
        if (
            struct.pack("<HHI", 0x71, 0x800C, price) not in raw
            or struct.pack("<3H", 0x231, 0x8000, 66 + tier) not in raw
        ):
            raise ValueError("Unexpected Ribbon Syndicate sale")
    guard = len(table["npcs"]) + 1
    uid = guard + 1

    def init(sb):
        sb.emit(
            struct.pack(
                "<6H",
                0x29,
                WORK_LOCAL_SCENE,
                CARRYOVER_RECEIPTS,
                0x12,
                WORK_LOCAL_SCENE,
                MEMBER,
            )
        )
        sb.halt()

    def admit(sb):
        sb.actors_pause()
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.work_set_const(ACTION, 0x217)
        branch(sb, 0, "outside")
        sb.say(1, guard)
        sb.jump("done")
        sb.label("outside")
        sb.say(0, guard)
        sb.map_change_core(base + 457, 824, 1, 454, DIR_DOWN)
        sb.label("done")
        end(sb)

    def welcome(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(2, guard)
        end(sb)

    def sell(sb):
        sb.actors_pause()
        sb.face_player()
        lead(sb)
        sb.work_set_const(ACTION, 0x218)
        for tier in range(3):
            branch(sb, tier + 1, f"offer{tier}")
        sb.say(6, uid)
        sb.jump("done")
        for tier in range(3):
            sb.label(f"offer{tier}")
            # X is the right edge of the nine-tile balance. Keep it left of Yes/No and below dialogue.
            sb.emit(struct.pack("<3H", 0x40, 10, 10))
            ask(sb, uid, 3 + tier, "cancel")
            sb.work_set_const(ACTION, 0x219 + tier)
            branch(sb, 0, "poor")
            sb.emit(struct.pack("<H", 0x42))
            sb.narrate(7 + tier * 2)
            sb.narrate(8 + tier * 2)
            sb.jump("close")
        for label, line in (("cancel", 14), ("poor", 13)):
            sb.label(label)
            sb.say(line, uid)
            sb.jump("close")
        sb.label("close")
        sb.emit(struct.pack("<H", 0x41))
        sb.label("done")
        end(sb)

    body, load, _ = append_script_entry(body, init)
    body, scene, _ = append_script_entry(body, admit)
    table["trailer"] = build_init([(2, load)], [(WORK_LOCAL_SCENE, 0, scene)])
    body, entry, _ = append_script_entry(body, welcome)
    actor(table, events, 0, entry, 0)
    row = bytearray(table["npcs"][-1])
    struct.pack_into("<H", row, 28, 16)
    table["npcs"][-1] = bytes(row)
    body, entry, _ = append_script_entry(body, sell)
    actor(table, events, 1, entry, 0)
    table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, 15, 5, 0))
    return body, patch_gen5_dialogue_table(text, lines)


def services(archive, zone, events, body, text, table, *, room):
    uid = len(table["npcs"]) + 1
    indices = {
        MARKET: range(6),
        JULIA: (2, 4, 7, 9, 10, 12, 14, 16, 18, 20),
        FOOTSTEP: (0, 2, 5, 8, 9, *range(10, 15)),
        SPA: range(12),
    }
    lines = messages(archive, zone, indices[room])

    def effort(sb):
        sb.work_set_const(ACTION, 0x21D)
        branch(sb, 2, "owned")
        sb.say(0, uid)
        branch(sb, 0, "short")
        sb.say(1, uid)
        sb.narrate(2)
        sb.narrate(3)
        sb.jump("done")
        sb.label("short")
        sb.say(4, uid)
        sb.jump("done")
        sb.label("owned")
        sb.say(5, uid)

    def footprint(sb):
        sb.say(0, uid)
        sb.work_set_const(ACTION, 0x222)
        for tier in range(5):
            sb.work_cmp_const(ACTION, tier)
            sb.jump_if(CMP_NE, f"skip{tier}")
            sb.narrate(10 + tier)
            sb.label(f"skip{tier}")
        sb.work_set_const(ACTION, 0x21E)
        branch(sb, 1, "give")
        sb.say(2, uid)
        sb.jump("done")
        sb.label("give")
        sb.say(5, uid)
        sb.narrate(8)
        sb.narrate(9)

    def julia(sb):
        sb.work_set_const(ACTION, 0x223)
        branch(sb, 1, "tomorrow")
        sb.emit(struct.pack("<2H", 0xCF, 0x8010))
        for day, line in enumerate((20, 2, 10, 12, 14, 16, 18)):
            sb.work_cmp_const(0x8010, day)
            sb.jump_if(CMP_NE, f"skip{day}")
            ask(sb, uid, line, "decline")
            sb.work_set_const(ACTION, 0x21F)
            branch(sb, 2, "owned")
            sb.say(4, uid)
            sb.narrate(30 + day)
            sb.jump("tomorrow")
            sb.label(f"skip{day}")
        sb.label("decline")
        sb.say(9, uid)
        sb.jump("done")
        sb.label("owned")
        sb.say(37, uid)
        sb.jump("done")
        sb.label("tomorrow")
        sb.say(7, uid)

    def spa(sb):
        sb.work_set_const(ACTION, 0x223)
        branch(sb, 9, "tomorrow")
        ask(sb, uid, 0, "no")
        sb.say(2, uid)
        sb.dim(0, 16)
        sb.dim(16, 0)
        sb.say(3, uid)
        for n in range(4, 8):
            sb.work_cmp_const(ACTION, n)
            sb.jump_if(CMP_NE, f"skip{n}")
            sb.say(n, uid)
            sb.label(f"skip{n}")
        sb.work_set_const(ACTION, 0x21C)
        for n in (8, 10, 11):
            branch(sb, n, f"line{n}")
        sb.label("tomorrow")
        sb.say(9, uid)
        sb.jump("done")
        sb.label("no")
        sb.say(1, uid)
        sb.jump("done")
        for n in (8, 10, 11):
            sb.label(f"line{n}")
            sb.say(n, uid)
            sb.jump("done")

    if room == JULIA:
        lines.update(
            {
                30 + i: f"{MON} received the {name} Ribbon!"
                for i, name in enumerate(AWARDS)
            }
        )
        lines[37] = f"Julia: Oh, I already gave {MON}\nthat Ribbon. Come back tomorrow!"

    def talk(sb):
        sb.actors_pause()
        sb.face_player()
        lead(sb)
        {MARKET: effort, FOOTSTEP: footprint, JULIA: julia, SPA: spa}[room](sb)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, talk)
    actor(table, events, 2 if room == SPA else 0, entry, 0)
    return body, patch_gen5_dialogue_table(text, lines)
