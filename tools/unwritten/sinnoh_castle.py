"""Reforged Battle Castle clerk and Gen 5 Castle Point menus."""

import struct

from tools.unwritten.sinnoh_castle_art import artwork as artwork

CASTLE = 564
SILVER, GOLD = 1 << 9, 1 << 10


def tables(game):
    overlays = game.loadArm9Overlays({104, 107})
    frontier, rentals = overlays[104].data, overlays[107].data
    data = bytes(
        frontier[0x127B8:0x127F8]
        + frontier[0x12070:0x12079]
        + b"\0"
        + rentals[0x8326:0x8338]
        + rentals[0x8366:0x8378]
        + rentals[0x84A4:0x8510]
        + rentals[0x854C:0x85CC]
    )
    validate_tables(data)
    return data


def validate_tables(data):
    if len(data) != 346 or any(
        not 0 <= lo < hi < 300 for lo, hi in struct.iter_unpack("<HH", data[:64])
    ):
        raise ValueError("Invalid Castle trainer ranges")
    if not all(0 < bp <= 20 for bp in data[65:73]):
        raise ValueError("Invalid Castle battle point rewards")
    counts = struct.unpack_from("<9H", data, 74)
    if counts[:3] != (12, 12, 27) or counts[6:] != (8, 8, 32):
        raise ValueError("Invalid Castle rental ranks")
    for offset, count in ((110, 27), (218, 32)):
        ids = struct.unpack_from(f"<{count}H", data, offset)
        prices = struct.unpack_from(f"<{count}H", data, offset + 2 * count)
        if (
            len(set(ids)) != count
            or not all(0 < i <= 327 for i in ids)
            or not all(0 < price <= 100 for price in prices)
        ):
            raise ValueError("Invalid Castle rental inventory")


def castle(archive, zone, events, body, text, table):
    from tools.unwritten.base_lib import patch_gen5_dialogue_table
    from tools.unwritten import sinnoh_rest
    from tools.unwritten.import_sinnoh_maps import message_words
    from tools.unwritten.sinnoh_frontier import PRINTS
    from tools.unwritten.sinnoh_oreburgh import actor, scene_data
    from tools.unwritten.sinnoh_scripts import dialogue
    from tools.unwritten.sinnoh_verity import end
    from tools.unwritten.story_johto_siege import append_script_entry
    from tools.unwritten.story_scripts import (
        CMP_EQ,
        CMP_NE,
        UNWRITTEN_WORK_STORY_ACTION as ACTION,
    )

    _, lines = scene_data(archive, zone, (1, 6, 7))
    uid = len(table["npcs"]) + 1
    data = archive.read("frontier/castle.bin")
    validate_tables(data)
    names = archive.read("messages/392.bin")
    a, b, c, d, e, f = [f"\uf000\u0100\u0001{chr(i)}" for i in range(6)]
    first = max(max(lines) + 1, struct.unpack_from("<H", text, 2)[0])
    generated = {}

    def message(line):
        if isinstance(line, int):
            return line
        if line not in generated:
            generated[line] = first + len(generated)
        return generated[line]

    def challenge(sb):
        def action(n):
            sb.work_set_const(ACTION, n)

        def branch(value, target, work=ACTION):
            sb.work_cmp_const(work, value)
            sb.jump_if(CMP_EQ, target)

        def word(slot, code, command=0x5C):
            if code is not None:
                action(code)
            if command == 0x5C:
                sb.emit(struct.pack("<HBHH", command, slot, ACTION, 4))
            else:
                sb.emit(struct.pack("<HBH", command, slot, ACTION))

        def say(line):
            sb.say(message(line), uid)

        def menu(prompt, choices, cancel):
            sb.actor_msg(message(prompt), uid)
            sb.list_menu_top_right(cancellable=1, y=8)
            for i, (line, _) in enumerate(choices):
                sb.list_menu_add(message(line), i)
            sb.list_menu_show()
            sb.actor_msg_close()
            for i, (_, target) in enumerate(choices):
                branch(i, target, 0x8020)
            sb.jump(cancel)

        def ask(line, no):
            sb.actor_msg(message(line), uid)
            sb.yes_no()
            sb.actor_msg_close()
            sb.work_cmp_const(0x8020, 0)
            sb.jump_if(CMP_NE, no)

        def board(page, choices, cancel):
            # If the overlay cannot be allocated, use the field list immediately below.
            fallback = f"list{page}"
            action(0x37B + page)
            branch(0, fallback)
            action(0x319)
            branch(0, fallback)
            for i, label in enumerate(choices, 1):
                branch(i, label)
            sb.jump(cancel)
            sb.label(fallback)

        def purchase(code):
            action(code)
            for n, label in ((0, "poor"), (2, "locked"), (3, "full"), (4, "maxed")):
                branch(n, label)

        sb.actors_pause()
        sb.face_player()
        sinnoh_rest.entry(sb, 4, uid, message, "next", "cleanup", "bye")
        sb.label("desk")
        menu(
            1,
            [
                ("Single Battle", "single"),
                ("Double Battle", "double"),
                ("Rules", "rules"),
                ("Records", "records"),
                ("Quit", "bye"),
            ],
            "bye",
        )
        sb.label("rules")
        say(
            "Choose three Pokémon for seven battles.\nLevels above 50 drop to 50.[PAGE]Your held items stay here. Rent items\nwith Castle Points, or CP.[PAGE]You get 10 CP on entry. Earn more\nby conserving HP and PP.[PAGE]Between battles, fainted Pokémon\nrevive with 1 HP. Status clears.[PAGE]Spend CP to heal, scout opponents,\nor change their levels.[PAGE]From round four, 50 CP lets you skip\na battle, except against Darach.[PAGE]Retiring ends your streak and clears\nyour CP and service ranks."
        )
        sb.jump("desk")
        sb.label("records")
        for mode, title in enumerate(("Single", "Double")):
            word(0, 0x300 + mode)
            word(1, 0x302 + mode)
            sb.narrate(message(f"{title} Battle streak: {a}\nPersonal best: {b}"))
        for bit, name in ((GOLD, "Gold"), (SILVER, "Silver")):
            sb.emit(struct.pack("<6H", 0x29, 0x8010, PRINTS, 0x12, 0x8010, bit))
            branch(0, f"missing{bit}", 0x8010)
            sb.narrate(message(f"Castle Valet: {name} Print"))
            sb.jump("desk")
            sb.label(f"missing{bit}")
        sb.narrate(message("Castle Valet: No Print"))
        sb.jump("desk")
        for mode, label in enumerate(("single", "double")):
            sb.label(label)
            say(7)
            # Both formats use three entries, including doubles.
            sb.emit(struct.pack("<7H", 0x1E6, 0x1E8, 0, 0x1E9, 20, 0, 0x8010))
            branch(0, "cleanup", 0x8010)
            action(0x304 + mode)
            branch(0, "error")
            sb.jump("next")
        sb.label("rest")
        sinnoh_rest.offer(sb, uid, message, "next", "cleanup")
        sb.label("next")
        action(0x306)
        branch(0, "error")
        word(0, None)
        action(0x30D)
        branch(0, "prep")
        say("Your opponent is the Castle Valet,\nDarach!")
        sb.label("prep")
        board(0, ("fight", "team", "opponent", "pass", "upgrade", "retire"), "retire")
        word(1, 0x30A)
        menu(
            f"Battle {a} of 7     CP: {b}\nHow may I serve you?",
            [
                ("Fight", "fight"),
                ("Team", "team"),
                ("Opponent", "opponent"),
                ("Pass", "pass"),
                ("Retire", "retire"),
            ],
            "retire",
        )
        sb.label("retire")
        ask("Retiring ends your streak.\nAre you sure?", "refresh")
        action(0x309)
        sb.jump("lost")
        sb.label("pass")
        action(0x30E)
        branch(0, "unavailable")
        ask("Spend 50 CP to pass this battle?", "refresh")
        action(0x30C)
        branch(0, "poor")
        sb.jump("result")
        sb.label("unavailable")
        say("You may pass from round four,\nexcept against Darach.")
        sb.jump("refresh")
        sb.label("fight")
        action(0x307)
        branch(0, "error")
        sb.emit(struct.pack("<4H", 0x1EB, 0, uid, 0x1EC))
        word(0, 0x30B)
        action(0x308)
        branch(0, "lost")
        sb.narrate(message(f"You earned {a} CP!"))
        sb.label("result")
        branch(1, "rest")
        branch(21, "silver")
        branch(49, "gold")
        word(0, None)
        sb.narrate(message(f"Seven battles cleared!\nYou earned {a} BP!"))
        sb.jump("cleanup")
        for label, bit, name in (("silver", SILVER, "Silver"), ("gold", GOLD, "Gold")):
            sb.label(label)
            sb.emit(struct.pack("<6H", 0x29, 0x8010, PRINTS, 0x12, 0x8010, bit))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_NE, "darach")
            sb.emit(struct.pack("<3H", 0x13, PRINTS, bit))
            sb.narrate(message(f"You earned the Castle Valet’s\n{name} Print!"))
            sb.jump("darach")
        sb.label("darach")
        sb.narrate(message("You earned 20 BP!"))
        sb.jump("cleanup")
        sb.label("team")
        board(
            1, ("slot0", "slot1", "slot2", "upgrade", "opponent", "refresh"), "refresh"
        )
        for i in range(3):
            word(i, 0x316 + i, 0x57)
        menu(
            "Which Pokémon?",
            [(word_, f"slot{i}") for i, word_ in enumerate((a, b, c))]
            + [("Rank up", "upgrade")],
            "refresh",
        )
        for i in range(3):
            sb.label(f"slot{i}")
            action(0x310 + i)
            sb.jump("member")
        sb.label("member")
        board(3, ("check", "heal", "berries", "items", "upgrade", "team"), "team")
        word(0, 0x31C)
        word(1, 0x31D)
        word(2, 0x30A)
        menu(
            f"HP: {a}/{b}     CP: {c}\nWhat would you like to do?",
            [
                ("Check", "check"),
                ("Restore", "heal"),
                ("Rent Berry", "berries"),
                ("Rent item", "items"),
                ("Rank up", "upgrade"),
            ],
            "team",
        )
        sb.label("check")
        for i in range(4):
            word(i, 0x33B + i)
        action(0x31E)
        branch(0, "noitem")
        word(4, None, 0x4D)
        say(f"PP: {a} / {b} / {c} / {d}\nHolding: {e}")
        sb.jump("member")
        sb.label("noitem")
        say(f"PP: {a} / {b} / {c} / {d}\nNo held item.")
        sb.jump("member")
        sb.label("heal")
        word(0, 0x335)
        costs = struct.unpack_from("<3H", data, 80)
        menu(
            f"Recovery rank: {a}",
            [
                (f"{name}  {costs[i]} CP", f"heal{i}")
                for i, name in enumerate(("HP", "PP", "Both"))
            ],
            "member",
        )
        for i in range(3):
            sb.label(f"heal{i}")
            ask(f"Spend {costs[i]} CP on recovery?", "member")
            purchase(0x320 + i)
            sb.jump("member")
        sb.label("upgrade")
        for i in range(3):
            word(i, 0x335 + i)
        menu(
            "Choose a service to upgrade.",
            [
                (f"Healing  {a}", "rank0"),
                (f"Rentals  {b}", "rank1"),
                (f"Scouting  {c}", "rank2"),
            ],
            "refresh",
        )
        for i in range(3):
            sb.label(f"rank{i}")
            word(0, 0x338 + i)
            branch(0, "maxed")
            ask(f"Spend {a} CP to rank up?", "upgrade")
            purchase(0x323 + i)
            sb.jump("upgrade")
        for label, offset, count, limited, base in (
            ("berries", 218, 32, 8, 0),
            ("items", 110, 27, 12, 32),
        ):
            sb.label(label)
            action(0x336)
            if label == "items":
                branch(1, "locked")
            ids = struct.unpack_from(f"<{count}H", data, offset)
            costs = struct.unpack_from(f"<{count}H", data, offset + 2 * count)
            for start in range(0, count, 4):
                sb.label(f"{label}{start}")
                word(0, 0x30A)
                choices = [
                    (
                        f"{dialogue(message_words(names, ids[i]))}  {costs[i]} CP",
                        f"rent{base + i}",
                    )
                    for i in range(start, min(start + 4, count))
                ]
                target = f"{label}{start + 4}" if start + 4 < count else label
                menu(
                    f"Rental counter     CP: {a}",
                    choices
                    + [
                        (
                            "Next page",
                            f"{label}more" if start + 4 == limited else target,
                        )
                    ],
                    "member",
                )
                if start + 4 == limited:
                    sb.label(f"{label}more")
                    action(0x336)
                    branch(3, target)
                    sb.jump(label)
            for i, item in enumerate(ids):
                sb.label(f"rent{base + i}")
                ask(
                    f"Rent {dialogue(message_words(names, item))} for {costs[i]} CP?\nThis replaces any held item.",
                    f"{label}{i // 4 * 4}",
                )
                action(0x340 + base + i)
                branch(0, "poor")
                branch(2, "locked")
                sb.jump("member")
        sb.label("opponent")
        board(2, ("foe0", "foe1", "foe2", "upgrade", "team", "refresh"), "refresh")
        menu(
            "Which opposing Pokémon?",
            [(f"Pokémon {i + 1}", f"foe{i}") for i in range(3)]
            + [("Rank up", "upgrade")],
            "refresh",
        )
        for i in range(3):
            sb.label(f"foe{i}")
            action(0x313 + i)
            sb.jump("inspect")
        sb.label("inspect")
        board(
            4, ("identity", "stats", "moves", "raise", "lower", "opponent"), "opponent"
        )
        word(0, 0x31F)
        word(1, 0x30A)
        menu(
            f"Lv. {a}     CP: {b}\nChoose a service.",
            [
                ("Identify  1 CP", "identity"),
                ("Stats  2 CP", "stats"),
                ("Moves  5 CP", "moves"),
                ("Lv. +5  1 CP", "raise"),
                ("Lv. -5  15 CP", "lower"),
            ],
            "opponent",
        )
        sb.label("identity")
        purchase(0x326)
        word(0, 0x33F, 0x57)
        say(f"This Pokémon is {a}.")
        sb.jump("inspect")
        sb.label("stats")
        purchase(0x327)
        for i in range(6):
            word(i, 0x32B + i)
        say(f"HP {a}   Attack {b}   Defense {c}\nSpeed {d}   Sp. Atk {e}   Sp. Def {f}")
        sb.jump("inspect")
        sb.label("moves")
        purchase(0x328)
        for i in range(4):
            word(i, 0x331 + i, 0x51)
        say(f"{a} / {b}\n{c} / {d}")
        sb.jump("inspect")
        for label, code in (("raise", 0x329), ("lower", 0x32A)):
            sb.label(label)
            purchase(code)
            sb.jump("inspect")
        for label, line in (
            ("poor", "You don’t have enough CP."),
            ("locked", "Please rank up this service first."),
            ("maxed", "This service is at its highest rank."),
            ("full", "That would have no effect."),
        ):
            sb.label(label)
            say(line)
            sb.jump("refresh")
        sb.label("refresh")
        word(0, 0x30F)
        sb.jump("prep")
        sb.label("lost")
        say("Your winning streak has ended.\nPlease challenge us again!")
        sb.jump("cleanup")
        sb.label("error")
        say("The challenge couldn’t be prepared.")
        sb.label("cleanup")
        sb.emit(struct.pack("<H", 0x1E7))
        sb.label("bye")
        say(6)
        end(sb)

    body, script, _ = append_script_entry(body, challenge)
    actor(table, events, 0, script, 0)
    lines.update({i: line for line, i in generated.items()})
    return body, patch_gen5_dialogue_table(text, lines)
