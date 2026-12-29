"""Reforged Battle Factory desk with native rental and swap selection."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten import sinnoh_rest
from tools.unwritten.sinnoh_frontier import PRINTS
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import CMP_EQ, CMP_NE, UNWRITTEN_WORK_STORY_ACTION as ACTION

FACTORY = 562
SILVER, GOLD = 1 << 7, 1 << 8
CHOICE = 0x8020


def artwork(game):
    from tools.unwritten.sinnoh_factory_art import artwork as extract

    return extract(game)


def factory(archive, zone, events, body, text, table):
    _, lines = scene_data(archive, zone, (1, 2, 6, 7, 10, 13, 14, 15))
    lines[2] = lines[2].split("[PAGE]If you want to interrupt")[0]
    uid = len(table["npcs"]) + 1
    words = [f"\uf000\u0100\u0001{chr(i)}" for i in range(6)]
    a, b, c, d, e, f = words
    lines.update(
        {
            40: "Single Battle",
            41: "Double Battle",
            42: "Rules",
            43: "Records",
            44: "Quit",
            45: "Level 50",
            46: "Open Level",
            47: "Back",
            48: "Choose your first rental Pokémon.",
            49: "Choose your second rental Pokémon.\nPress B to undo your last choice.",
            50: "Choose your third rental Pokémon.\nPress B to undo your last choice.",
            51: f"{a} holds {b}.[PAGE]{c} / {d}\n{e} / {f}",
            52: f"Rent {a}?",
            53: "You already chose that Pokémon.",
            54: f"{a}, {b}, and {c}.[PAGE]Enter with this team?",
            55: f"Current win streak: {a}",
            56: f"Battle {a} of 7",
            57: "Would you like to continue?",
            58: "Retiring ends your streak.\nAre you sure?",
            59: "Your winning streak has ended.\nPlease challenge us again!",
            60: "Swap for one of your opponent’s\nPokémon?",
            61: "Which Pokémon would you like?",
            62: "Which Pokémon will you return?",
            63: "The swap is complete!",
            64: "Congratulations! You’ve beaten\nall seven Trainers!",
            65: f"You earned {a} BP!",
            66: "You earned 20 BP!",
            67: "Your next opponent is the\nFactory Head, Thorton!",
            68: f"Single Battle records\nLevel 50: {a}   Open Level: {b}",
            69: f"Double Battle records\nLevel 50: {a}   Open Level: {b}",
            70: "Factory Head: No Print",
            71: "Factory Head: Silver Print",
            72: "Factory Head: Gold Print",
            73: "Sorry, we couldn’t prepare the rental\nPokémon. Please try again.",
            74: f"Swap for {a}?",
            75: "Leave without renting a team?",
            76: "Choose three rentals for either format.\nOpen Level battles are at Lv. 100.[PAGE]Your rentals recover after each battle.\nRetiring ends your streak.[PAGE]After choosing whether to swap, you\ncan take a break between battles.",
            **{80 + i: word for i, word in enumerate(words)},
        }
    )

    def message(text):
        index = max(lines) + 1
        lines[index] = text
        return index

    def challenge(sb):
        def action(n):
            sb.work_set_const(ACTION, n)

        def branch(value, label, work=ACTION):
            sb.work_cmp_const(work, value)
            sb.jump_if(CMP_EQ, label)

        def word(slot, command, value):
            action(value)
            if command == 0x5C:
                sb.emit(struct.pack("<HBHH", command, slot, ACTION, 4))
            else:
                sb.emit(struct.pack("<HBH", command, slot, ACTION))

        def menu(prompt, start, count, target, cancel, screen=None):
            if screen is not None:
                fallback = f"list{prompt}_{target}"
                action(screen)
                branch(0, fallback)
                action(0x249)
                # The board already shows the item and all four moves.
                selected = f"confirm{target}" if target in ("rent", "take") else target
                for i in range(count):
                    branch(i, f"{selected}{i}")
                branch(6, cancel)
                # Use the Gen 5 list if the full-screen window cannot be allocated.
                sb.label(fallback)
            sb.actor_msg(prompt, uid)
            sb.list_menu_top_right(cancellable=1, y=8)
            for i in range(count):
                sb.list_menu_add(start + i, i)
            sb.list_menu_show()
            sb.actor_msg_close()
            for i in range(count):
                branch(i, f"{target}{i}", CHOICE)
            sb.jump(cancel)

        def ask(prompt, no):
            sb.actor_msg(prompt, uid)
            sb.yes_no()
            sb.actor_msg_close()
            sb.work_cmp_const(CHOICE, 0)
            sb.jump_if(CMP_NE, no)

        def names(first, count):
            for i in range(count):
                word(i, 0x57, 0x250 + first + i)

        def preview(index, confirm):
            word(0, 0x57, 0x250 + index)
            word(1, 0x4D, 0x260)
            for i in range(4):
                word(i + 2, 0x51, 0x261 + i)
            sb.say(51, uid)
            sb.label(confirm)
            word(0, 0x57, 0x250 + index)

        sb.actors_pause()
        sb.face_player()
        sinnoh_rest.entry(sb, 2, uid, message, "battle", "cleanup", "bye")
        sb.label("menu")
        menu(1, 40, 5, "option", "bye")
        sb.label("option4")
        sb.jump("bye")
        sb.label("option2")
        sb.say(2, uid)
        sb.say(76, uid)
        sb.jump("menu")
        sb.label("option3")
        for mode in range(2):
            word(0, 0x5C, 0x23C + mode)
            word(1, 0x5C, 0x23E + mode)
            sb.narrate(68 + mode)
        for bit, line in ((GOLD, 72), (SILVER, 71)):
            sb.emit(struct.pack("<6H", 0x29, 0x8010, PRINTS, 0x12, 0x8010, bit))
            branch(0, f"missing{bit}", 0x8010)
            sb.narrate(line)
            sb.jump("menu")
            sb.label(f"missing{bit}")
        sb.narrate(70)
        sb.jump("menu")
        for mode in range(2):
            sb.label(f"option{mode}")
            menu(7, 45, 2, f"level{mode}", "menu")
            for level in range(2):
                sb.label(f"level{mode}{level}")
                sb.emit(struct.pack("<H", 0x1E6))
                action(0x230 + mode + level * 2)
                branch(0, "error")
                sb.jump("choose")
        sb.label("choose")
        names(0, 6)
        action(0x237)
        for i in range(3):
            branch(i, f"pick{i}")
        names(6, 3)
        ask(54, "undo")
        action(0x239)
        word(0, 0x5C, 0x23A)
        sb.narrate(55)
        sb.jump("battle")
        for i in range(3):
            sb.label(f"pick{i}")
            menu(48 + i, 80, 6, "rent", "undo" if i else "cancel", 0x246)
        sb.label("undo")
        action(0x238)
        sb.jump("choose")
        sb.label("cancel")
        ask(75, "choose")
        action(0x236)
        sb.jump("cleanup")
        for i in range(6):
            sb.label(f"rent{i}")
            preview(i, f"confirmrent{i}")
            ask(52, "choose")
            action(0x240 + i)
            branch(0, "duplicate")
            sb.jump("choose")
        sb.label("duplicate")
        sb.say(53, uid)
        sb.jump("choose")
        sb.label("battle")
        action(0x23B)
        branch(0, "round")
        sb.say(67, uid)
        sb.label("round")
        word(0, 0x5C, 0x234)
        branch(0, "error")
        sb.narrate(56)
        sb.emit(struct.pack("<4H", 0x1EB, 0, uid, 0x1EC))
        action(0x235)
        for value, label in (
            (0, "lost"),
            (1, "continue"),
            (21, "silver"),
            (49, "gold"),
        ):
            branch(value, label)
        sb.emit(struct.pack("<HBHH", 0x5C, 0, ACTION, 2))
        sb.say(64, uid)
        sb.narrate(65)
        sb.jump("cleanup")
        for label, bit, line in (("silver", SILVER, 15), ("gold", GOLD, 14)):
            sb.label(label)
            sb.emit(struct.pack("<6H", 0x29, 0x8010, PRINTS, 0x12, 0x8010, bit))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_NE, "boss")
            sb.emit(struct.pack("<3H", 0x13, PRINTS, bit))
            sb.say(13, uid)
            sb.narrate(line)
            sb.jump("boss")
        sb.label("boss")
        sb.narrate(66)
        sb.jump("cleanup")
        sb.label("continue")
        ask(57, "retire")
        ask(60, "keep")
        sb.label("offer")
        names(9, 3)
        menu(61, 80, 3, "take", "keep", 0x247)
        for i in range(3):
            sb.label(f"take{i}")
            preview(9 + i, f"confirmtake{i}")
            ask(74, "offer")
            names(6, 3)
            menu(62, 80, 3, f"swap{i}", "offer", 0x248)
            for j in range(3):
                sb.label(f"swap{i}{j}")
                action(0x270 + 3 * i + j)
                sb.jump("swapped")
        sb.label("swapped")
        sb.say(63, uid)
        sb.jump("rest")
        sb.label("keep")
        action(0x239)
        sb.label("rest")
        sinnoh_rest.offer(sb, uid, message, "battle", "cleanup")
        sb.label("retire")
        ask(58, "continue")
        action(0x236)
        sb.label("lost")
        sb.say(59, uid)
        sb.jump("cleanup")
        sb.label("error")
        action(0x236)
        sb.say(73, uid)
        sb.label("cleanup")
        sb.emit(struct.pack("<H", 0x1E7))
        sb.label("bye")
        sb.say(6, uid)
        end(sb)

    body, script, _ = append_script_entry(body, challenge)
    actor(table, events, 0, script, 0)
    return body, patch_gen5_dialogue_table(text, lines)
