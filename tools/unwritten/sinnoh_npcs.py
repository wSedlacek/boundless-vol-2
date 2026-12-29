"""Field services and rewards that need native menus or persistent receipts."""

import struct
from dataclasses import dataclass

from tools.unwritten import sinnoh_game_corner as corner
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.kanto import LOCAL_FLAG, build_init, parse_init
from tools.unwritten.sinnoh_twinleaf import OPENING
from tools.unwritten.sinnoh_hq import INFILTRATE, FREE
from tools.unwritten.sinnoh_distortion import ROWAN
from tools.unwritten.sinnoh_sunyshore import BADGE
from tools.unwritten.sinnoh_veilstone import TAG
from tools.unwritten.sinnoh_league import CHAMP
from tools.unwritten.field_events import entry_offset
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.sinnoh_ribbons import ask
from tools.unwritten.sinnoh_scripts import dialogue, LOCAL_DIALOGUE
from tools.unwritten.story_scripts import (
    CMP_EQ,
    CMP_GE,
    CMP_LT,
    CMP_NE,
    UNWRITTEN_WORK_STORY_ACTION as ACTION,
)

RESULT, MEMBER, ITEM, COUNT = range(0x8010, 0x8014)
WORD = "\uf000\u0100\u0001\u0000"
# Receipt IDs remain stable across saves. The final 32 reset at midnight.
MET_PORYGON, PORYGON, HIDDEN_POWER, FRIENDSHIP, CELESTIC = range(5)
SCARF_BASE = 5
FOUND_KEY, WHITE_FLUTE, BYRON, PLATE, BALLOON, MET_BARRY, MET_ROWAN = range(10, 17)
MASSAGE, PASTORIA_BERRY, MARSH_SHARD = range(128, 131)


@dataclass
class Talk:
    sb: object
    uid: int
    items: list[str]
    bank: bytes
    line: object
    append: object

    def msg(self, source):
        return self.line(source) if isinstance(source, int) else self.append(source)

    def menu(self, prompt, choices, cancel):
        sb = self.sb
        sb.actor_msg(self.msg(prompt), self.uid)
        sb.list_menu_top_right(cancellable=1, y=8)
        for index, (line, _) in enumerate(choices):
            sb.list_menu_add(self.msg(line), index)
        sb.list_menu_show()
        sb.actor_msg_close()
        for index, (_, target) in enumerate(choices):
            self.branch(0x8020, index, target)
        sb.jump(cancel)

    def say(self, source):
        self.sb.say(self.msg(source), self.uid)

    def ask(self, source, no):
        ask(self.sb, self.uid, self.msg(source), no)

    def token(self, source, kind):
        words = message_words(self.bank, source)
        pos = words.index(0xFFFE)
        if words[pos : pos + 5] != [0xFFFE, kind, 2, 0, 0]:
            raise ValueError(f"Unexpected placeholder in NPC line {source}")
        words[pos + 1] = 0x103
        return dialogue(words, names=(WORD,))

    def branch(self, var, value, target, comparison=CMP_EQ):
        self.sb.work_cmp_const(var, value)
        self.sb.jump_if(comparison, target)

    def claimed(self, bit, target):
        self.sb.work_set_const(ACTION, 0x400 + bit)
        self.branch(ACTION, 1, target)

    def mark(self, bit):
        self.sb.work_set_const(ACTION, 0x4C0 + bit)

    def choose(self, cancel, egg):
        self.sb.emit(struct.pack("<5H", 0x107, 0, RESULT, MEMBER, 0))
        self.branch(RESULT, 0, cancel)
        self.sb.emit(struct.pack("<3H", 0x102, RESULT, MEMBER))
        self.branch(RESULT, 0, egg, CMP_NE)

    def lead(self):
        sb = self.sb
        sb.emit(struct.pack("<3H", 0x103, COUNT, 0))
        sb.work_set_const(MEMBER, 0)
        sb.label("lead")
        sb.emit(struct.pack("<3H", 0x1A, MEMBER, COUNT))
        sb.jump_if(CMP_GE, "done")
        sb.emit(struct.pack("<3H", 0x102, RESULT, MEMBER))
        self.branch(RESULT, 0, "member")
        sb.emit(struct.pack("<3H", 0x26, MEMBER, 1))
        sb.jump("lead")
        sb.label("member")

    def word(self, command, value, slot=0):
        self.sb.emit(struct.pack("<HBH", command, slot, value))

    def prize(self, item, bit, failure="full"):
        sb = self.sb
        sb.emit(struct.pack("<4H", 0xB5, item, 1, RESULT))
        self.branch(RESULT, 0, failure)
        if bit is not None:
            self.mark(bit)
        self.word(0x4F, item)
        sb.narrate(self.append(f"[HILBERT] received {WORD}!"))

    def random_item(self, first, size, bit):
        self.sb.emit(struct.pack("<6H", 0xCB, ITEM, size, 0x26, ITEM, first))
        self.prize(ITEM, bit)

    def replies(self, *branches):
        for label, reply in branches:
            self.sb.jump("done")
            self.sb.label(label)
            self.say(reply)


FULL = ("full", "There is no room in the Bag.")


def hotel(t):
    t.say(0)
    t.sb.dim(0, 16)
    t.sb.party_heal()
    t.sb.dim(16, 0)
    t.say(1)


def porygon(t):
    sb = t.sb
    t.claimed(PORYGON, "again")
    t.claimed(MET_PORYGON, "repeat")
    t.mark(MET_PORYGON)
    t.ask(0, "no")
    sb.jump("give")
    sb.label("repeat")
    t.ask(1, "no")
    sb.label("give")
    sb.emit(struct.pack("<3H", 0x103, MEMBER, 0))
    t.branch(MEMBER, 6, "party", CMP_GE)
    sb.pokemon_party_add(137, 25)
    t.branch(RESULT, 1, "party", CMP_NE)
    t.mark(PORYGON)
    t.say(2)
    sb.narrate(t.line(3))
    t.ask(4, "done")
    sb.emit(struct.pack("<4H", 0x105, RESULT, MEMBER, 1))
    t.replies(("no", 6), ("party", 5), ("again", 7))


def hidden_power(t):
    sb = t.sb
    t.claimed(HIDDEN_POWER, "again")
    t.mark(HIDDEN_POWER)
    t.ask(8, "cancel")
    sb.jump("party")
    sb.label("again")
    t.ask(9, "cancel")
    sb.label("party")
    t.choose("cancel", "egg")
    sb.emit(struct.pack("<3H", 0x223, RESULT, MEMBER))
    t.branch(RESULT, 0xFFFF, "incompatible")
    t.word(0x56, RESULT)
    for i in range(4):
        sb.emit(struct.pack("<4H", 0x10A, RESULT, MEMBER, i))
        t.branch(RESULT, 237, "known")
    t.say(t.token(10, 0x10F))
    t.replies(
        ("known", t.token(11, 0x10F)), ("cancel", 12), ("egg", 13), ("incompatible", 14)
    )


def massage(t):
    sb = t.sb
    t.claimed(MASSAGE, "again")
    t.ask(0, "no")
    t.say(1)
    t.choose("no", "egg")
    t.say(3)
    sb.dim(0, 16)
    sb.emit(struct.pack("<4H", 0xFD, MEMBER, 3, 1))
    t.mark(MASSAGE)
    sb.dim(16, 0)
    t.word(0x54, MEMBER)
    t.say(t.token(4, 0x100))
    t.say(7)
    t.random_item(149, 10, None)
    t.replies(("again", 5), ("egg", 6), ("no", 2), FULL)


def nature(t):
    t.lead()
    t.sb.emit(struct.pack("<4H", 0x110, RESULT, MEMBER, 0x70))
    t.word(0x29A, RESULT)
    t.say(t.token(0, 0x107))


def friendship(t):
    t.lead()
    t.claimed(FRIENDSHIP, "judge")
    t.say("Let your Pokémon hold this Bell.\nIt helps you grow closer!")
    t.prize(218, FRIENDSHIP)
    t.say(5)
    t.sb.jump("done")
    t.sb.label("judge")
    t.word(0x54, MEMBER)
    t.say(t.token(6, 0x100))
    t.sb.emit(struct.pack("<3H", 0xFC, RESULT, MEMBER))
    t.branch(RESULT, 120, "close", CMP_GE)
    t.branch(RESULT, 70, "warming", CMP_GE)
    t.say(9)
    t.replies(("warming", 8), ("close", 7), FULL)


def celestic(t):
    t.claimed(CELESTIC, "again")
    t.lead()
    t.say(2)
    t.sb.emit(struct.pack("<3H", 0xFC, RESULT, MEMBER))
    t.branch(RESULT, 50, "low", CMP_LT)
    t.branch(RESULT, 150, "medium", CMP_LT)
    t.say(3)
    t.prize(3, CELESTIC)
    t.replies(("low", 6), ("medium", 5), ("again", 4), FULL)


def daily(t, first, count, bit):
    t.claimed(bit, "again")
    t.say(0)
    t.random_item(first, count, bit)
    t.replies(("again", 1), FULL)


def scarves(t):
    sb = t.sb
    t.lead()
    for i in range(5):
        sb.work_set_const(ACTION, 0x400 + SCARF_BASE + i)
        t.branch(ACTION, 0, "judge")
    t.say(10)
    sb.jump("done")
    sb.label("judge")
    t.say(0)
    t.say(1)
    for i in range(5):
        t.claimed(SCARF_BASE + i, f"next{i}")
        sb.work_set_const(ACTION, 0x580 + i)
        t.branch(ACTION, 200, f"scarf{i}", CMP_GE)
        sb.label(f"next{i}")
    t.say(2)
    for i in range(5):
        sb.jump("done")
        sb.label(f"scarf{i}")
        t.word(0x54, MEMBER)
        t.word(0x4D, 260 + i, 1)
        t.say(
            f"Your {WORD} is looking good![PAGE]I’ll give you this \uf000\u0100\u0001\u0001!"
        )
        t.prize(260 + i, SCARF_BASE + i)
        t.say(dialogue(message_words(t.bank, 5 + i)).split("[PAGE]", 1)[0])
    t.replies(("full", 3))


def hyper_training(t):
    # Native IV queries use HP, Attack, Defense, Speed, Sp. Atk, Sp. Def.
    # Platinum lists Speed last and hides stats that are already perfect.
    sb = t.sb
    cap, gold = 811, 812
    t.say(21)
    for item, var in ((cap, 0x8014), (gold, 0x8015)):
        sb.emit(struct.pack("<4H", 0xB8, item, 1, var))
    t.branch(0x8014, 1, "regular")
    t.branch(0x8015, 0, "empty")
    t.ask(23, "cancel")
    sb.jump("gold")
    sb.label("regular")
    t.ask(23, "cancel")
    t.branch(0x8015, 0, "cap")
    t.menu(24, ((25, "cap"), (26, "gold"), (27, "cancel")), "cancel")
    sb.label("gold")
    sb.work_set_const(ITEM, gold)
    sb.jump("party")
    sb.label("cap")
    sb.work_set_const(ITEM, cap)
    sb.label("party")
    t.say(28)
    t.choose("cancel", "egg")
    t.word(0x54, MEMBER)
    sb.emit(struct.pack("<4H", 0x110, RESULT, MEMBER, 0x9E))
    t.branch(RESULT, 50, "low", CMP_LT)
    sb.emit(struct.pack("<4H", 0x224, MEMBER, 0, RESULT))
    t.branch(RESULT, 186, "perfect")
    t.branch(ITEM, gold, "pay")
    sb.actor_msg(t.line(32), t.uid)
    sb.list_menu_top_right(cancellable=1, y=8)
    for line, stat in enumerate((0, 1, 2, 4, 5, 3), 33):
        sb.emit(struct.pack("<4H", 0x224, MEMBER, 2 + stat, RESULT))
        t.branch(RESULT, 31, f"max{stat}")
        sb.list_menu_add(t.line(line), stat)
        sb.label(f"max{stat}")
    sb.list_menu_add(t.line(27), 6)
    sb.list_menu_show()
    sb.actor_msg_close()
    t.branch(0x8020, 6, "cancel", CMP_GE)
    sb.label("pay")
    sb.emit(struct.pack("<4H", 0xB6, ITEM, 1, RESULT))
    t.branch(RESULT, 0, "empty")
    t.word(0x4D, ITEM)
    t.say(f"[HILBERT] handed over the {WORD}![PAGE]All right! Hyper Training, go!")
    sb.dim(0, 16)
    for i in range(6):
        t.branch(ITEM, gold, f"raise{i}")
        t.branch(0x8020, i, f"skip{i}", CMP_NE)
        sb.label(f"raise{i}")
        sb.emit(struct.pack("<4H", 0x111, MEMBER, 0x46 + i, 31))
        sb.label(f"skip{i}")
    sb.dim(16, 0)
    t.word(0x54, MEMBER)
    t.branch(ITEM, gold, "trained")
    t.say(f"That stat of {WORD}’s is now\nas strong as can be!")
    t.replies(
        ("trained", t.token(41, 0x101)),
        ("empty", 22),
        ("cancel", 42),
        ("egg", 29),
        ("low", t.token(30, 0x101)),
        ("perfect", t.token(31, 0x101)),
    )


def expert(t):
    t.say(3)
    t.sb.label("items")
    t.menu(4, [(14 + i, f"item{i}") for i in range(8)] + [(22, "exit")], "exit")
    for i in range(8):
        t.sb.label(f"item{i}")
        t.say(6 + i)
        t.sb.jump("items")
    t.sb.label("exit")
    t.say(5)


def lost_key(t):
    sb = t.sb
    sb.emit(struct.pack("<4H", 0xB8, 451, 1, RESULT))
    t.branch(RESULT, 0, "lost")
    t.say(19)
    sb.emit(struct.pack("<4H", 0xB6, 451, 1, RESULT))
    t.branch(RESULT, 0, "done")
    t.mark(FOUND_KEY)
    sb.actor_delete(t.uid)
    sb.flag_set(LOCAL_FLAG + 15)
    t.replies(("lost", LOCAL_DIALOGUE[336][18]))


def suite(t):
    t.claimed(WHITE_FLUTE, "again")
    t.say(0)
    t.prize(69, WHITE_FLUTE)
    t.replies(("again", 1), FULL)


def byron(t):
    t.say(0)
    t.prize(233, BYRON)
    t.say(1)
    t.sb.actor_delete(t.uid)
    t.sb.flag_set(LOCAL_FLAG + 15)
    t.replies(FULL)


def philosopher(t):
    t.say(2)
    t.prize(298, PLATE)
    t.say(5)
    t.sb.actor_delete(t.uid)
    t.sb.flag_set(LOCAL_FLAG + 15)
    t.replies(("full", 3))


def balloon(t):
    t.branch(OPENING, 38, "cleared", CMP_GE)
    t.say(10)
    t.sb.jump("gift")
    t.sb.label("cleared")
    t.say(13)
    t.sb.label("gift")
    t.claimed(BALLOON, "done")
    t.say(16)
    t.prize(541, BALLOON)
    t.say(17)
    t.replies(FULL)


def lucian(t):
    t.say(7)
    t.sb.emit(struct.pack("<3H", 0xCB, RESULT, 5))
    for k in range(5):
        t.branch(RESULT, k, f"skip{k}", CMP_NE)
        t.say(9 + k)
        t.sb.jump("bye")
        t.sb.label(f"skip{k}")
    t.sb.label("bye")
    t.say(8)


def rowan(t):
    t.claimed(MET_ROWAN, "again")
    t.mark(MET_ROWAN)
    t.say(0)
    t.say(1)
    t.replies(("again", 2))


def barry(t):
    t.claimed(MET_BARRY, "again")
    t.mark(MET_BARRY)
    t.say(0)
    t.replies(("again", 1))


def aide(t, base):
    t.branch(OPENING, CHAMP + 1, "national", CMP_GE)
    t.say(base)
    t.replies(("national", base + 28))


def buneary(t):
    t.sb.pokemon_cry(427)
    t.say(3)


@dataclass(frozen=True)
class Presence:
    # Source flags are metadata only. The Gen 5 engine uses local flags on map entry.
    original: int
    first: int = 0
    stop: int = 0
    received: int | None = None
    missing: int | None = None


HQ = Presence(567, INFILTRATE, FREE)
CONDITIONS = {
    38: {2: Presence(390, CHAMP)},
    69: {2: Presence(510, 37)},
    86: {21: Presence(544, 52)},
    132: {24: Presence(447, 55, TAG)},
    198: {3: Presence(712, CHAMP + 1, missing=PLATE)},
    201: {5: Presence(505, 37)},
    307: {0: HQ},
    309: {0: HQ},
    310: {0: HQ, 1: HQ},
    317: {0: Presence(659, ROWAN, BADGE)},
    336: {8: Presence(605, missing=FOUND_KEY)},
    338: {0: Presence(606, received=FOUND_KEY)},
    347: {31: Presence(383, 37)},
    497: {0: HQ, 1: HQ},
    514: {0: Presence(589, CHAMP + 1, missing=BYRON)},
    566: {9: Presence(389, CHAMP + 1)},
}


def visibility(room, table, script):
    conditions = CONDITIONS.get(room, {})
    if not conditions:
        return script, {}
    rows, scenes = parse_init(table["trailer"])
    flags = {obj: LOCAL_FLAG + 15 - i for i, obj in enumerate(conditions)}
    if any(
        struct.unpack_from("<H", row, 8)[0] in flags.values() for row in table["npcs"]
    ):
        raise ValueError(f"Local NPC flag in use on map {room}")

    previous = [entry for kind, entry in rows if kind == 2]
    if len(previous) > 1:
        raise ValueError(f"Multiple actor initializers on map {room}")

    def init(sb):
        for obj, cond in conditions.items():
            flag = flags[obj]
            end = f"hidden{obj}"
            sb.flag_set(flag)
            if cond.first:
                sb.work_cmp_const(OPENING, cond.first)
                sb.jump_if(CMP_LT, end)
            if cond.stop:
                sb.work_cmp_const(OPENING, cond.stop)
                sb.jump_if(CMP_GE, end)
            for bit, hide in ((cond.received, 0), (cond.missing, 1)):
                if bit is not None:
                    sb.work_set_const(ACTION, 0x400 + bit)
                    sb.work_cmp_const(ACTION, hide)
                    sb.jump_if(CMP_EQ, end)
            sb.flag_reset(flag)
            sb.label(end)
        if previous:
            # append_script_entry shifts every existing routine by four bytes.
            sb.jump_abs(entry_offset(script, previous[0] - 1) + 4)
        else:
            sb.halt()

    script, entry, _ = append_script_entry(script, init)
    if previous:
        rows = [(kind, entry if kind == 2 else old) for kind, old in rows]
    else:
        rows.append((2, entry))
    table["trailer"] = build_init(rows, scenes)
    return script, flags


# Source map -> (object ID, source entry, conversion).
SERVICES = {
    38: ((2, 5, lucian),),
    86: ((21, 4, lambda t: t.say(23)),),
    132: ((24, 14, lambda t: t.say(42)),),
    198: ((3, 4, philosopher),),
    201: ((5, 6, balloon),),
    307: ((0, 1, lambda t: t.say(0)),),
    309: ((0, 1, lambda t: t.say(0)),),
    310: ((0, 1, lambda t: t.say(0)), (1, 2, lambda t: t.say(1))),
    317: ((0, 1, barry),),
    336: ((8, 5, lost_key),),
    338: ((0, 1, suite),),
    347: ((31, 3, lambda t: t.say(6)),),
    422: ((1, 5, lambda t: aide(t, 21)), (2, 6, lambda t: aide(t, 22))),
    497: ((0, 1, lambda t: t.say(0)), (1, 2, lambda t: t.say(1))),
    514: ((0, 2, byron),),
    566: ((9, 7, rowan),),
    69: ((4, 5, friendship), (2, 4, buneary)),
    127: ((0, 1, lambda t: daily(t, 184, 17, PASTORIA_BERRY)),),
    131: ((0, 1, scarves),),
    136: (
        (0, 13, corner.teller),
        (2, 15, lambda t: corner.patron(t, 13, 20, 17)),
        (3, 16, lambda t: corner.patron(t, 16, 50, 18)),
    ),
    144: ((1, 2, hidden_power), (0, 1, corner.exchange)),
    145: ((0, 1, corner.clown),),
    147: ((0, 1, porygon),),
    148: ((0, 1, massage),),
    165: ((12, 13, hyper_training),),
    195: ((3, 4, expert),),
    376: ((1, 2, hotel),),
    438: ((0, 1, nature),),
    443: ((3, 4, celestic),),
    509: ((2, 1, lambda t: daily(t, 72, 4, MARSH_SHARD)),),
}
