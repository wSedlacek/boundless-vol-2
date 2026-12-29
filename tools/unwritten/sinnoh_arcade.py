"""Battle Arcade reception and the native roulette event."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten import sinnoh_rest
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import CMP_EQ, CMP_NE, UNWRITTEN_WORK_STORY_ACTION as ACTION

ARCADE = 565
CHOICE = 0x8020

# Team events follow the Reforged table. Dense fog uses a separate Gen 5 battle handler.
PANELS = (
    "The whole team loses some HP!",
    "Poison spreads across the team!",
    "Paralysis hits the team!",
    "The team is burned!",
    "One Pokémon falls asleep!",
    "One Pokémon freezes!",
    "The team gets Berries!",
    "The team gets held items!",
    "The team gains three levels!",
)
EVENTS = tuple(
    f"{side}\n{line}" for side in ("Your side", "Opponent’s side") for line in PANELS
) + (
    "The sunlight turned harsh!",
    "It started to rain!",
    "A sandstorm kicked up!",
    "It started to hail!",
    "Trick Room reverses the turn order!",
    "The board will move faster!",
    "The board will slow down!",
    "The next cursor will jump around!",
    "The teams trade places for this battle!",
    "You earned a bonus BP!",
    "Free pass! You win this round!",
    "Nothing happens this time.",
    "Dense fog lowers accuracy!\nDefog can clear the air.",
)


def arcade(archive, zone, events, body, text, table):
    _, lines = scene_data(archive, zone, (1, 2, 6, 7, 35, 36, 37))
    lines[2] = lines[2].split("[PAGE]If you want to interrupt")[0]
    uid = len(table["npcs"]) + 1
    current = "\uf000\u0100\u0001\u0000"
    best = "\uf000\u0100\u0001\u0001"
    lines.update(
        {
            60: "Single Battle",
            61: "Double Battle",
            62: "Rules",
            63: "Records",
            64: "Quit",
            65: "Pick three different species for either\nformat. Eggs may not enter.[PAGE]Your team battles at Lv. 50 and\nrecovers between battles.[PAGE]Press A to stop the game board.\nRetiring ends your streak.",
            66: "That Pokémon can’t enter.\nChoose a different species.",
            67: "Choose your second Pokémon.",
            68: "Choose your third Pokémon.",
            69: "Enter with these three Pokémon?",
            70: f"Battle {current} of 7\nPress A to stop the board.",
            71: "Your next opponent is the\nArcade Star, Dahlia!",
            72: "Would you like to continue?",
            73: "Retiring ends your streak.\nAre you sure?",
            74: "Your streak has ended.\nPlease challenge us again!",
            75: f"You earned {current} BP!",
            76: "You earned 20 BP!",
            77: f"Single Battle streak: {current}\nPersonal best: {best}",
            78: f"Double Battle streak: {current}\nPersonal best: {best}",
            79: "Arcade Star: No Print",
            80: "Arcade Star: Silver Print",
            81: "Arcade Star: Gold Print",
            82: "The board couldn’t be prepared.",
            83: "Congratulations! You’ve cleared\nall seven battles!",
            **{90 + i: line for i, line in enumerate(EVENTS)},
        }
    )

    def message(line):
        if isinstance(line, int):
            return line
        index = max(lines) + 1
        lines[index] = line
        return index

    def challenge(sb):
        def action(value):
            sb.work_set_const(ACTION, value)

        def branch(value, target, work=ACTION):
            sb.work_cmp_const(work, value)
            sb.jump_if(CMP_EQ, target)

        def number(slot):
            sb.emit(struct.pack("<HBHH", 0x5C, slot, ACTION, 4))

        def ask(line, no):
            sb.actor_msg(line, uid)
            sb.yes_no()
            sb.actor_msg_close()
            sb.work_cmp_const(CHOICE, 0)
            sb.jump_if(CMP_NE, no)

        sb.actors_pause()
        sb.face_player()
        sinnoh_rest.entry(sb, 5, uid, message, "next", "cleanup", "bye")
        sb.label("desk")
        sb.actor_msg(1, uid)
        sb.list_menu_top_right(cancellable=1, y=8)
        for i in range(5):
            sb.list_menu_add(60 + i, i)
        sb.list_menu_show()
        sb.actor_msg_close()
        for i in range(4):
            branch(i, f"option{i}", CHOICE)
        sb.jump("bye")
        sb.label("option2")
        sb.say(2, uid)
        sb.say(65, uid)
        sb.jump("desk")
        sb.label("option3")
        for i in range(2):
            action(0x380 + i)
            number(0)
            action(0x382 + i)
            number(1)
            sb.narrate(77 + i)
        action(0x384)
        branch(0, "none")
        branch(1, "silver")
        sb.narrate(81)
        sb.jump("desk")
        sb.label("silver")
        sb.narrate(80)
        sb.jump("desk")
        sb.label("none")
        sb.narrate(79)
        sb.jump("desk")
        for mode in range(2):
            sb.label(f"option{mode}")
            sb.emit(struct.pack("<H", 0x1E6))
            action(0x385 + mode)
            branch(0, "error")
            sb.jump("enter")
        sb.label("enter")
        sb.say(7, uid)
        sb.label("pick")
        sb.emit(struct.pack("<5H", 0x107, 0, 0x8010, 0x8011, 0))
        branch(0, "cleanup", 0x8010)
        for i in range(6):
            branch(i, f"member{i}", 0x8011)
        sb.jump("cleanup")
        for i in range(6):
            sb.label(f"member{i}")
            action(0x387 + i)
            sb.jump("selected")
        sb.label("selected")
        branch(3, "confirm")
        for i in range(3):
            branch(i, f"again{i}")
        sb.jump("error")
        for i in range(3):
            sb.label(f"again{i}")
            sb.say(66 + i, uid)
            sb.jump("pick")
        sb.label("confirm")
        ask(69, "cleanup")
        sb.label("next")
        action(0x392)
        branch(0, "round")
        sb.say(71, uid)
        sb.label("round")
        action(0x38D)
        number(0)
        sb.narrate(70)
        action(0x38E)
        branch(0, "error")
        action(0x38F)
        for i in range(len(EVENTS)):
            branch(i, f"event{i}")
        sb.jump("error")
        for i in range(len(EVENTS)):
            sb.label(f"event{i}")
            sb.narrate(90 + i)
            sb.jump("result" if i == 28 else "battle")
        sb.label("battle")
        sb.emit(struct.pack("<4H", 0x1EB, 0, uid, 0x1EC))
        sb.label("result")
        action(0x390)
        branch(0, "lost")
        branch(1, "continue")
        branch(21, "wins21")
        branch(49, "wins49")
        number(0)
        sb.narrate(75)
        sb.say(83, uid)
        sb.jump("cleanup")
        for wins, line in ((21, 37), (49, 36)):
            sb.label(f"wins{wins}")
            sb.say(35, uid)
            sb.narrate(line)
            sb.narrate(76)
            sb.jump("cleanup")
        sb.label("continue")
        ask(72, "retire")
        sinnoh_rest.offer(sb, uid, message, "next", "cleanup")
        sb.label("retire")
        ask(73, "continue")
        action(0x391)
        sb.label("lost")
        sb.say(74, uid)
        sb.jump("cleanup")
        sb.label("error")
        sb.say(82, uid)
        sb.label("cleanup")
        sb.emit(struct.pack("<H", 0x1E7))
        sb.label("bye")
        sb.say(6, uid)
        end(sb)

    body, script, _ = append_script_entry(body, challenge)
    actor(table, events, 0, script, 64)
    return body, patch_gen5_dialogue_table(text, lines)


def backdrop(game):
    """Flatten the three-on-three board to a native Gen 5 tiled bitmap."""
    from ndspy import lz10
    from ndspy.narc import NARC

    files = NARC(
        game.getFileByName("resource/eng/frontier_graphic/frontier_bg.narc")
    ).files
    chars, screen = (lz10.decompress(files[n]) for n in (120, 117))
    palette = files[167]
    if (
        chars[:4] != b"RGCN"
        or screen[:4] != b"RCSN"
        or palette[:4] != b"RLCN"
        or len(screen) != 36 + 768 * 2
    ):
        raise ValueError("Unexpected Arcade board graphics")
    out = bytearray(palette[40:72])
    for (entry,) in struct.iter_unpack("<H", screen[36:]):
        pos = 48 + (entry & 1023) * 32
        tile = chars[pos : pos + 32]
        if entry >> 12 or len(tile) != 32:
            raise ValueError("Invalid Arcade board tile")
        for y in range(8):
            row = (7 - y if entry & 0x800 else y) * 4
            pixels = tile[row : row + 4]
            if entry & 0x400:
                pixels = bytes((b >> 4) | ((b & 15) << 4) for b in pixels[::-1])
            out.extend(pixels)
    return bytes(out)
