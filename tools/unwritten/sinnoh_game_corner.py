"""Veilstone's Coin Case, Game Corner and prize exchange."""

import struct

from tools.unwritten.field_events import entry_offset
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import CMP_EQ, CMP_GT, CMP_LT

CASE = 444
TM64, PP_MAX = 391, 53
# Permanent NPC1 receipts. The Veilstone cabinet sets the first on a qualifying run.
STREAK_EARNED, STREAK_CLAIMED = 19, 20
COINS = 0x5012  # Shared with the native Game Corner's slots and Voltorb Flip.
LIMIT = 50000
RESULT, PRICE, ITEM = 0x8010, 0x8011, 0x8012
CHOICE = 0x8020
# Reforged ARM9 0xF1004. The last fifteen TMs teach the same moves in Boundless.
PRIZES = (
    (251, 1000),
    (265, 1000),
    (276, 1000),
    (277, 1000),
    (417, 2000),
    (385, 2000),
    (402, 4000),
    (359, 4000),
    (371, 6000),
    (416, 6000),
    (337, 6000),
    (354, 8000),
    (348, 8000),
    (362, 10000),
    (351, 10000),
    (340, 10000),
    (356, 10000),
    (401, 15000),
    (395, 20000),
)
WORD = "\uf000\u0100\u0001\u0000"
MOVE = "\uf000\u0100\u0001\u0001"


def clown(t):
    sb = t.sb
    sb.emit(struct.pack("<4H", 0xB8, CASE, 1, RESULT))
    t.branch(RESULT, 1, "already")
    t.say(0)
    t.say(1)
    t.menu(2, (("Left", "left"), ("Right", "right")), "miss")
    for n, label in enumerate(("left", "right")):
        sb.label(label)
        sb.emit(struct.pack("<3H", 0xCB, RESULT, 2))
        t.branch(RESULT, n, "win")
        sb.jump("miss")
    sb.label("win")
    t.say(4)
    t.prize(CASE, None)
    t.replies(("already", 5), ("miss", 3), ("full", "There is no room in the Bag."))


def patron(t, first, amount, receipt):
    sb = t.sb
    sb.emit(struct.pack("<4H", 0xB8, CASE, 1, RESULT))
    t.branch(RESULT, 0, "missing")
    t.claimed(receipt, "advice")
    t.branch(COINS, LIMIT - amount, "advice", CMP_GT)
    sb.emit(struct.pack("<3H", 0x26, COINS, amount))
    t.mark(receipt)
    t.say(first + 1)
    advice = {
        13: (
            "When Clefairy shows up, the reels\nhelp you line up Balls or sevens."
            "[PAGE]Get three of a kind and you’re\nin the bonus round!"
        ),
        16: (
            "Woohoo! Clefairy! Watch the moon!"
            "[PAGE]Red moon? Stop the reels out of\norder so she won’t tire herself out."
            "[PAGE]White moon? Follow the lights and\nyou’re sure to get another round!"
        ),
    }
    t.replies(("missing", first), ("advice", advice[first]))


def teller(t):
    sb = t.sb
    t.say(0)
    sb.emit(struct.pack("<4H", 0xB8, CASE, 1, RESULT))
    t.branch(RESULT, 0, "missing")
    t.claimed(STREAK_CLAIMED, "sales")
    t.claimed(STREAK_EARNED, "reward")
    sb.label("sales")
    sb.emit(struct.pack("<3H", 0x16C, 1, 9))
    sb.label("buy")
    t.menu(
        2, (("50 Coins", "small"), ("500 Coins", "large"), ("Cancel", "exit")), "exit"
    )
    for label, count in (("small", 50), ("large", 500)):
        sb.label(label)
        t.branch(COINS, LIMIT - count, "full", CMP_GT)
        sb.emit(struct.pack("<3H", 0xFB, RESULT, count * 20))
        t.branch(RESULT, 0, "short")
        sb.emit(struct.pack("<6H", 0xFA, count * 20, 0x26, COINS, count, 0x16D))
        t.say(3)
        sb.jump("buy")
    for label, reply in (("short", 4), ("full", 5), ("exit", 6)):
        sb.label(label)
        sb.emit(struct.pack("<H", 0x16F))
        t.say(reply)
        sb.jump("done")
    sb.label("missing")
    t.say(1)
    sb.jump("done")

    sb.label("reward")
    sb.emit(struct.pack("<4H", 0xB8, TM64, 1, RESULT))
    t.branch(RESULT, 0, "original")
    t.say(
        "What a streak! You’ve earned TM64!"
        "[PAGE]Oh, you already have Explosion?\nThen please take this PP Max!"
    )
    t.prize(PP_MAX, STREAK_CLAIMED, failure="hold")
    sb.jump("thanks")
    sb.label("original")
    t.say(7)
    t.prize(TM64, STREAK_CLAIMED, failure="hold")
    sb.label("thanks")
    t.say(8)
    sb.jump("done")
    sb.label("hold")
    t.say("Your Bag is full. We’ll hold your\nprize until you have room.")
    sb.jump("sales")


def exchange(t):
    sb = t.sb
    t.say(0)
    sb.emit(struct.pack("<4H", 0xB8, CASE, 1, RESULT))
    t.branch(RESULT, 0, "missing")
    sb.emit(struct.pack("<3H", 0x16C, 1, 9))
    sb.label("shop")
    offers = [
        (f"{t.items[item]}  {price}", f"pick{i}")
        for i, (item, price) in enumerate(PRIZES)
    ]
    t.menu(1, offers + [("Exit", "exit")], "exit")
    for i, (item, price) in enumerate(PRIZES):
        sb.label(f"pick{i}")
        sb.work_set_const(ITEM, item)
        # 20,000 would be interpreted as a work address by WorkSub.
        sb.work_set_const(PRICE, price)
        sb.jump("confirm" if i < 4 else "machine")
    sb.label("machine")
    sb.emit(struct.pack("<4H", 0xB8, ITEM, 1, RESULT))
    t.branch(RESULT, 1, "owned")
    t.word(0x4D, ITEM)
    t.word(0x50, ITEM, 1)
    t.ask(f"So your choice is {WORD}: {MOVE}?", "shop")
    sb.jump("pay")
    sb.label("confirm")
    t.word(0x4D, ITEM)
    t.ask(f"So your choice is the {WORD}?", "shop")
    sb.label("pay")
    sb.emit(struct.pack("<3H", 0x1A, COINS, PRICE))
    sb.jump_if(CMP_LT, "short")
    sb.emit(struct.pack("<4H", 0xB5, ITEM, 1, RESULT))
    t.branch(RESULT, 0, "full")
    sb.emit(struct.pack("<4H", 0x27, COINS, PRICE, 0x16D))
    t.say(4)
    t.word(0x4F, ITEM)
    sb.narrate(t.append(f"[HILBERT] received {WORD}!"))
    sb.jump("shop")
    sb.label("owned")
    t.word(0x4D, ITEM)
    t.say(t.token(16, 0x108))
    sb.jump("shop")
    sb.label("short")
    t.say(5)
    sb.jump("shop")
    sb.label("full")
    t.word(0x4D, ITEM)
    t.say(t.token(6, 0x108))
    sb.jump("shop")
    sb.label("exit")
    sb.emit(struct.pack("<H", 0x16F))
    t.say(7)
    t.replies(("missing", "Please bring your Coin Case."))


def cabinets(script, table, events, raw, line):
    # Each source entry sets a machine index and branches to the same room script.
    stations = [obj for obj in events["background"] if 1 <= obj[0] <= 12]
    if len(stations) != 12:
        raise ValueError("Missing Veilstone slot machines")
    for obj in stations:
        source, x, z = obj[0] - 1, obj[2], obj[4]
        if not raw.startswith(
            struct.pack("<4H", 0x28, 0x8004, source, 0x16), entry_offset(raw, source)
        ):
            raise ValueError(f"Unexpected Game Corner cabinet {source}")

        def play(sb):
            sb.actors_pause()
            sb.se_play()
            sb.emit(struct.pack("<4H", 0xB8, CASE, 1, RESULT))
            sb.work_cmp_const(RESULT, 0)
            sb.jump_if(CMP_EQ, "missing")
            sb.emit(struct.pack("<2H", 0x171, source))
            sb.jump("done")
            sb.label("missing")
            sb.narrate(line(11))
            sb.label("done")
            end(sb)

        script, number, _ = append_script_entry(script, play)
        table["bgs"].append(struct.pack("<4H3i", number, 0, 4, 0, x, z, 0))
    return script
