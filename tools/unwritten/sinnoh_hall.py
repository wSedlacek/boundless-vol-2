"""Battle Hall single and double challenges with the Reforged rank board."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten import sinnoh_rest
from tools.unwritten.sinnoh_hall_art import artwork as artwork
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import CMP_EQ, CMP_NE, UNWRITTEN_WORK_STORY_ACTION as ACTION

HALL = 563
CHOICE = 0x8020


def hall(archive, zone, events, body, text, table):
    _, lines = scene_data(archive, zone, (1, 6, 13, 14, 15))
    uid = len(table["npcs"]) + 1
    words = [f"\uf000\u0100\u0001{chr(i)}" for i in range(2)]
    lines.update(
        {
            40: "Single Battle",
            41: "Double Battle",
            42: "Rules",
            43: "Prints",
            44: "Quit",
            45: "Enter one Pokémon for Single Battles\nor two of the same species for Doubles.[PAGE]Each must be at least Lv. 30.\nChoose a type before each battle.[PAGE]Win ten battles to earn BP. Retiring\nmidway ends your streak.",
            46: "Choose a Pokémon at Lv. 30 or higher.",
            47: "Choose a second Pokémon of the\nsame species.",
            48: "That Pokémon can’t enter this challenge.",
            49: "Changing species ends your streak.\nContinue?",
            50: f"Current streak: {words[0]}\nSpecies record: {words[1]}",
            53: "You’ve cleared that type!",
            54: "Your next opponent is the\nHall Matron, Argenta!",
            55: "Retire and end your streak?",
            56: "Your streak has ended.\nPlease challenge us again!",
            57: "The challenge couldn’t be prepared.",
        }
    )

    def message(line):
        if isinstance(line, int):
            return line
        index = max(lines) + 1
        lines[index] = line
        return index

    def challenge(sb):
        def action(n):
            sb.work_set_const(ACTION, n)

        def branch(value, label, work=ACTION):
            sb.work_cmp_const(work, value)
            sb.jump_if(CMP_EQ, label)

        def number(slot, n):
            action(n)
            sb.emit(struct.pack("<HBHH", 0x5C, slot, ACTION, 4))

        def ask(line, no):
            sb.actor_msg(line, uid)
            sb.yes_no()
            sb.actor_msg_close()
            sb.work_cmp_const(CHOICE, 0)
            sb.jump_if(CMP_NE, no)

        sb.actors_pause()
        sb.face_player()
        sinnoh_rest.entry(sb, 3, uid, message, "board", "cleanup", "bye")
        sb.label("desk")
        sb.actor_msg(1, uid)
        sb.list_menu_top_right(cancellable=1, y=8)
        for i in range(5):
            sb.list_menu_add(40 + i, i)
        sb.list_menu_show()
        sb.actor_msg_close()
        for i in range(4):
            branch(i, f"option{i}", CHOICE)
        sb.jump("bye")
        sb.label("option2")
        sb.say(45, uid)
        sb.jump("desk")
        for i in (0, 1, 3):
            sb.label(f"option{i}")
            sb.emit(struct.pack("<H", 0x1E6))
            action(0x280 + (i == 1))
            branch(0, "error")
            if i == 3:
                action(0x28A)
                branch(0, "none")
                branch(1, "silver")
                sb.say(message("Hall Matron: Gold Print"), uid)
                sb.jump("cleanup")
            else:
                sb.jump("enter")
        sb.label("none")
        sb.say(message("Hall Matron: No Print"), uid)
        sb.jump("cleanup")
        sb.label("silver")
        sb.say(message("Hall Matron: Silver Print"), uid)
        sb.jump("cleanup")
        sb.label("enter")
        sb.say(46, uid)
        sb.label("pick")
        sb.emit(struct.pack("<5H", 0x107, 0, 0x8010, 0x8011, 0))
        branch(0, "cleanup", 0x8010)
        for i in range(6):
            branch(i, f"member{i}", 0x8011)
        sb.jump("cleanup")
        for i in range(6):
            sb.label(f"member{i}")
            action(0x282 + i)
            sb.jump("selected")
        sb.label("selected")
        branch(0, "invalid")
        branch(2, "second")
        branch(3, "switch")
        ask(message("Enter this challenge?"), "cleanup")
        sb.jump("start")
        sb.label("invalid")
        sb.say(48, uid)
        sb.jump("pick")
        sb.label("second")
        sb.say(47, uid)
        sb.jump("pick")
        sb.label("switch")
        ask(49, "cleanup")
        sb.label("start")
        number(0, 0x288)
        number(1, 0x289)
        sb.say(50, uid)
        sb.label("board")
        action(0x28E)
        branch(0, "error")
        action(0x28F)
        branch(0, "error")
        branch(19, "cleared")
        for i in range(17):
            branch(i + 1, f"type{i}")
        ask(55, "board")
        action(0x28B)
        sb.jump("cleanup")
        for i in range(17):
            sb.label(f"type{i}")
            action(0x2B0 + i)
            sb.jump("battle")
        sb.label("cleared")
        sb.say(53, uid)
        sb.jump("board")
        sb.label("battle")
        branch(0, "error")
        branch(1, "fight")
        sb.say(54, uid)
        sb.label("fight")
        sb.emit(struct.pack("<4H", 0x1EB, 0, uid, 0x1EC))
        action(0x28C)
        branch(0, "lost")
        branch(0xFF, "rest")
        sb.emit(struct.pack("<HBHH", 0x5C, 0, ACTION, 2))
        sb.say(message("Congratulations! You’ve cleared\nall ten battles!"), uid)
        sb.narrate(message(f"You earned {words[0]} BP!"))
        action(0x28D)
        branch(0, "cleanup")
        branch(2, "gold")
        sb.say(13, uid)
        sb.narrate(15)
        sb.jump("cleanup")
        sb.label("gold")
        sb.say(13, uid)
        sb.narrate(14)
        sb.jump("cleanup")
        sb.label("rest")
        sinnoh_rest.offer(sb, uid, message, "board", "cleanup")
        sb.label("lost")
        sb.say(56, uid)
        sb.jump("cleanup")
        sb.label("error")
        sb.say(57, uid)
        sb.label("cleanup")
        sb.emit(struct.pack("<H", 0x1E7))
        sb.label("bye")
        sb.say(6, uid)
        end(sb)

    body, script, _ = append_script_entry(body, challenge)
    actor(table, events, 0, script, 0)
    return body, patch_gen5_dialogue_table(text, lines)
