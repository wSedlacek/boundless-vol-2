"""Compile supported Platinum field conversations to Unwritten script entries."""

from collections import Counter
import struct

from tools.story.cinematic_director import (
    CinematicScriptBuilder,
    OP_PV_WAIT,
    OP_SE_WAIT,
)
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten import sinnoh_party, sinnoh_shops, sinnoh_trades
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.kanto import (
    _empty_text_bank,
    OP_PARTY_COUNT,
    COUNT_BATTLE_READY,
)
from tools.unwritten.sinnoh_actors import ACTOR_BASE, FIELD_ICONS
from tools.unwritten.story_johto_siege import CMP_NE, append_script_entry
from tools.unwritten.story_scripts import CMP_EQ
from tools.unwritten.story_scripts import (
    CMP_LT,
    CMP_GE,
    make_npc_record,
)


CHARACTERS = dict(
    enumerate("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz", 0x121)
)
CHARACTERS.update(dict(enumerate("!?,.…·/‘’“”„《》()♂♀+-*#=&~:;", 0x1AB)))
CHARACTERS.update(
    {
        0x105: "♫",
        0x17F: "à",
        0x187: "è",
        0x188: "é",
        0x1DE: " ",
        0x1A8: "$",
        0x1D1: "♪",
        0x1D2: "%",
        0x1C8: "♥",
        0xE000: "\n",
        0x25BC: "[SCROLL]",
        0x25BD: "[PAGE]",
    }
)


class Unsupported(ValueError):
    pass


def dialogue(words, *, names=(), item_name=None, species_name=None, place_name=None):
    if not words or words[-1] != 0xFFFF:
        raise ValueError("Missing Platinum message terminator")
    pieces = []
    i = 0
    while i < len(words) - 1:
        c = words[i]
        if c == 0xFFFE and names and words[i + 1 : i + 3] == [0x103, 2]:
            if i + 5 >= len(words) or words[i + 4] or words[i + 3] >= len(names):
                raise Unsupported("invalid name slot")
            pieces.append(names[words[i + 3]])
            i += 5
        elif (
            species_name
            and words[i : i + 3] == [0xFFFE, 0x100, 2]
            and words[i + 3 : i + 5] in ([0, 0], [1, 0], [2, 0])
        ):
            pieces.append(species_name)
            i += 5
        elif place_name and words[i : i + 5] == [0xFFFE, 0x104, 2, 1, 0]:
            pieces.append(place_name)
            i += 5
        elif item_name and words[i : i + 5] == [0xFFFE, 0x108, 2, 0, 0]:
            pieces.append(item_name)
            i += 5
        elif (
            c == 0xFFFE
            and words[i + 1 : i + 3] == [0xFF01, 1]
            and words[i + 3] in (100, 200)
        ):
            # Fantina emphasizes her greeting with a temporary font size.
            i += 4
        elif c in CHARACTERS:
            pieces.append(CHARACTERS[c])
            i += 1
        else:
            raise Unsupported(f"text {c:04x}")
    text = "".join(pieces)

    # BW2 scrolls the bottom line up. Scrolling a single line leaves a
    # blank row and pushes the next sentence out of the two-line window.
    pages = []
    for paragraph in text.replace("[SCROLL]", "[PAGE]").split("[PAGE]"):
        lines = paragraph.splitlines()
        pages.extend("\n".join(lines[i : i + 2]) for i in range(0, len(lines), 2))
    return "[PAGE]".join(pages)


# The third legacy tunnel work is free once a save returns to the surface.
CARRYOVER_RECEIPTS = 0x50B2
REPEATABLE_DONORS = (445, 446, 447, 393, 1035, 443, 433)


def gift(sb, item, message, *, failure=None, unique=True, alternate=None):
    receipt = (
        1 << REPEATABLE_DONORS.index(item)
        if alternate and item in REPEATABLE_DONORS
        else 0
    )
    if receipt:
        sb.emit(
            struct.pack("<6H", 0x29, 0x8010, CARRYOVER_RECEIPTS, 0x12, 0x8010, receipt)
        )
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, f"gift_end{item}")
    if unique:
        sb.emit(struct.pack("<4H", 0xB8, item, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        if alternate:
            rewards, replacement, name = alternate
            line = max(150, max(rewards) + 1)
            rewards[line] = f"[HILBERT] received {name}!"
            sb.jump_if(CMP_EQ, f"original{item}")
            sb.emit(struct.pack("<4H", 0xB5, replacement, 1, 0x8010))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, f"full{item}")
            sb.narrate(line)
            sb.jump(f"claim{item}")
            sb.label(f"original{item}")
        else:
            sb.jump_if(CMP_NE, f"gift_end{item}")
    sb.emit(struct.pack("<4H", 0xB5, item, 1, 0x8010))
    sb.work_cmp_const(0x8010, 0)
    sb.jump_if(CMP_NE, f"received{item}")
    sb.label(f"full{item}")
    sb.narrate(101)
    sb.jump(failure or f"gift_end{item}")
    sb.label(f"received{item}")
    sb.narrate(message)
    sb.label(f"claim{item}")
    if receipt:
        sb.emit(struct.pack("<3H", 0x13, CARRYOVER_RECEIPTS, receipt))
    sb.label(f"gift_end{item}")


def conversation(raw, entry):
    # Accept only a complete interaction. A Message prefix may also lead to a
    # choice, battle or gift. Never terminate such a scene after its first line.
    pos = entry_offset(raw, entry - 1)
    ops = []
    seen = set()
    while pos not in seen:
        seen.add(pos)
        (code,) = struct.unpack_from("<H", raw, pos)
        pos += 2
        if code == 2:
            if not ops or ops[-1] != 97 or 96 not in ops or 52 not in ops:
                raise Unsupported("non-dialogue")
            return ops
        if code == 22:
            pos += 4 + struct.unpack_from("<i", raw, pos)[0]
            if not 0 <= pos < len(raw) - 1:
                raise ValueError("Platinum jump outside script")
            continue
        if code == 73 and raw[pos : pos + 2] == b"\xdc\x05":
            pos += 2
        elif code == 75 and raw[pos : pos + 6] == bytes.fromhex("dc0558034c00"):
            # Wait for the interaction sound, then play the field Pokémon's cry.
            species, form, message, line, wait = struct.unpack_from(
                "<HHHBH", raw, pos + 6
            )
            if form or message != 44 or wait != 77 or not 1 <= species <= 493:
                raise Unsupported("field cry")
            ops.extend(((76, species), (44, line), 77))
            pos += 15
            continue
        elif code == 44:
            ops.append((code, raw[pos]))
            pos += 1
            continue
        elif code not in (96, 97, 104, 49, 52):
            raise Unsupported(f"opcode {code:04x}")
        ops.append(code)
    raise Unsupported("cyclic dialogue")


def emit(sb: CinematicScriptBuilder, ops):
    commands = {
        73: sb.se_play,
        96: sb.actors_pause,
        104: sb.face_player,
        49: sb.last_key_wait,
        52: sb.actor_msg_close,
    }
    for op in ops:
        if op == 77:
            sb.emit(struct.pack("<H", OP_PV_WAIT))
        elif isinstance(op, tuple) and op[0] == 76:
            sb.emit(struct.pack("<H", OP_SE_WAIT))
            sb.pokemon_cry(op[1], wait=False)
        elif isinstance(op, tuple):
            sb.parent_actor_msg(op[1])
        elif op == 97:
            sb.finish_all()
            sb.actors_unpause()
        else:
            commands[op]()
    sb.halt()


VS_SEEKER = 443
TRAINER_TYPES = (1, 2, 4, 5, 6, 7)


# Platinum uses two overlapping actors per timed trainer. Keep one actor
# and switch between their local conversation and battle at the hour boundary.
def trainer_hours(flag):
    if flag % 2:
        if 609 <= flag <= 619:
            return 20, 4
        if 621 <= flag <= 629:
            return 4, 10
    return None


def timed_battle(sb, hours, resting):
    start, end = hours
    sb.emit(struct.pack("<3H", 0xD1, 0x8010, 0x8011))
    sb.work_cmp_const(0x8010, start)
    sb.jump_if(CMP_LT if start < end else CMP_GE, "rest" if start < end else "active")
    sb.work_cmp_const(0x8010, end)
    sb.jump_if(CMP_LT, "active")
    sb.label("rest")
    emit(sb, resting)
    sb.label("active")


def trainer_result(sb):
    # Native defeats leave the field closed for the blackout event. Only
    # fade back to the current map when the player won.
    sb.battle_is_victory()
    sb.work_cmp_const(0x8010, 1)
    sb.jump_if(CMP_NE, "lost")
    sb.trainer_battle_end()


def battle(sb, trainer, uid, sight=False, rematch=None, pair=None):
    def say(kind, speaker=uid):
        sb.emit(struct.pack("<4H", 0x87, trainer, kind, speaker))
        sb.last_key_wait()
        sb.actor_msg_close()

    sb.actors_pause()
    sb.emit(struct.pack("<3H", 0x97, trainer, 0x8010))
    sb.work_cmp_const(0x8010, 0)
    if rematch is None:
        sb.jump_if(CMP_NE, "defeated")
    else:
        # Only a direct conversation can request another battle. A rematch
        # never clears the trainer's win bit or rearms their sight line.
        sb.jump_if(CMP_NE, "offer")
        sb.jump("challenge")
        sb.label("offer")
        sb.face_player()
        sb.emit(struct.pack("<4H", 0xB8, VS_SEEKER, 1, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "defeated")
        sb.confirm(rematch, "defeated")
        sb.label("challenge")
    if pair is not None:
        if sight:
            sb.emit(struct.pack("<5H", 0x80, 0, 0x80, 1, 0x81))
        else:
            sb.se_play()
            sb.face_player()
            sb.emit(struct.pack("<3H", OP_PARTY_COUNT, 0x8010, COUNT_BATTLE_READY))
            sb.work_cmp_const(0x8010, 2)
            sb.jump_if(CMP_LT, "short")
        kind, partner = pair
        say(kind)
        say(10 - kind, partner)
    elif sight:
        # The native trainer eye reports a second opponent only when both
        # sight lines overlap. Direct conversations stay single battles.
        sb.emit(struct.pack("<2H", 0x83, 0x8010))
        sb.work_cmp_const(0x8010, 3)
        sb.jump_if(CMP_NE, "single")
        sb.emit(struct.pack("<5H", 0x80, 0, 0x80, 1, 0x81))
        sb.emit(struct.pack("<3H", 0x7F, 1, 0x8011))
        sb.emit(struct.pack("<3H", 0x82, 1, 0x8012))
        sb.emit(struct.pack("<2H", 0x252, 0x8013))
        say(0)
        sb.emit(struct.pack("<4H", 0x87, 0x8011, 0, 0x8012))
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.emit(struct.pack("<5H", 0x86, 0x8013, trainer, 0x8011, 0))
        trainer_result(sb)
        sb.emit(struct.pack("<2H", 0x95, 0x8011))
        sb.jump("won")
        sb.label("single")
        sb.emit(struct.pack("<3H", 0x80, 0, 0x81))
    else:
        sb.se_play()
        sb.face_player()
    if pair is None:
        say(0)
    sb.trainer_battle(trainer)
    trainer_result(sb)
    sb.label("won")
    sb.emit(struct.pack("<2H", 0x95, trainer))
    sb.label("defeated")
    sb.face_player()
    say(2 if pair is None else pair[0] + 2)
    if pair is not None and not sight:
        sb.jump("done")
        sb.label("short")
        say(pair[0] + 3)
    sb.label("done")
    sb.finish_all()
    sb.actors_unpause()
    sb.halt()
    sb.label("lost")
    sb.call_trainer_lose()


def counter_service(raw, entry, gfx):
    if gfx not in (17, 18, 24, 25, 26):
        return None
    pos = entry_offset(raw, entry - 1)
    if (
        gfx == 26
        and raw[pos : pos + 4] == struct.pack("<2H", 40, 0x8007)
        and raw[pos + 6 : pos + 12] == struct.pack("<3H", 20, 2002, 2)
    ):
        return "nurse"
    return sinnoh_shops.identify(raw, pos, gfx)


def serve(sb, service, shops):
    sb.actors_pause()
    sb.se_play()
    sb.face_player()
    if service == "nurse":
        sb.parent_actor_msg(120)
        sb.last_key_wait()
        sb.actor_msg_close()
        sb.emit(struct.pack("<2H", 0x1A4, 0x1A7))
        sb.party_heal()
        sb.sleep(25)
        sb.emit(struct.pack("<2H", 0x1A5, 0x1A7))
        sb.parent_actor_msg(121)
        sb.last_key_wait()
        sb.actor_msg_close()
    else:
        sinnoh_shops.open_shop(sb, service, shops[service])
    sb.finish_all()
    sb.actors_unpause()
    sb.halt()


def compile_zone(
    archive,
    zone,
    objects,
    floor,
    skipped: Counter,
    trainers,
    background=(),
    *,
    actor_ids,
    trainer_flags=None,
    shops=None,
):
    battles = 0
    rematch = 122 if zone.get("kind") == 2 else None
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    body = b"\x13\xfd"
    messages = {}
    actors = []
    challenges = {}
    partners = {}
    by_flag = {o[4]: o for o in objects if o[4]}
    for obj in objects:
        _, gfx, _, _, flag, entry, direction = obj[:7]
        x, z = obj[12:14]
        trainer = trainers.get(entry) if obj[3] in TRAINER_TYPES else None
        pair = None
        if trainer and entry >= 5000:
            pair = 7
        elif trainer and trainers.get(entry + 2000) == trainer:
            pair = 3
        hide = (trainer_flags or {}).get(flag, 0) if trainer else 0
        hours = trainer_hours(flag) if trainer else None
        if hours:
            other = by_flag[flag - 1]
            if other[1] != gfx or other[12:14] != obj[12:14] or other[3]:
                raise ValueError(f"Invalid scheduled trainer {entry}")
        if (flag and not hide and not hours) or not (trainer or 0 < entry < 1000):
            skipped["conditional or global"] += 1
            continue
        try:
            trade = sinnoh_trades.identify(zone, raw, entry, gfx)
            party = sinnoh_party.identify(zone, entry, gfx)
            service = None if trainer else counter_service(raw, entry, gfx)
            ops = (
                conversation(raw, other[5])
                if hours
                else []
                if trainer
                or service is not None
                or party is not None
                or trade is not None
                else conversation(raw, entry)
            )
            if gfx == 101:
                for op in ops:
                    if isinstance(op, tuple) and op[0] == 76:
                        gfx = FIELD_ICONS.get(op[1], gfx)
            if gfx not in actor_ids:
                skipped["graphics"] += 1
                continue
            lines = {
                op[1]: dialogue(message_words(bank, op[1]))
                for op in ops
                if isinstance(op, tuple) and op[0] == 44
            }
        except Unsupported as error:
            skipped[str(error)] += 1
            continue
        y = floor(x, z)
        if y is None and trainer and direction in range(4):
            # Some stationary trainers stand on solid tiles (Jenna in Eterna).
            # Use the height of the approach tile without changing collision.
            dx, dz = ((0, -1), (0, 1), (-1, 0), (1, 0))[direction]
            y = floor(x + dx, z + dz)
        if y is None:
            skipped["position"] += 1
            continue
        messages.update(lines)
        if trade is not None:
            messages.update(sinnoh_trades.messages(trade, bank))
            body, script, _ = append_script_entry(
                body, lambda sb: sinnoh_trades.serve(sb, trade)
            )
        elif party is not None:
            messages.update(sinnoh_party.messages(party, bank))
            body, script, _ = append_script_entry(
                body, lambda sb: sinnoh_party.serve(sb, party)
            )
        elif service is not None:
            if service == "nurse":
                messages[120] = "Welcome! Let me take care of\nyour Pokémon."
                messages[121] = "Your Pokémon are fully healed!"
            elif service in (4, 22, 24):
                line = {4: 0, 22: 7, 24: 8}[service]
                messages[line] = dialogue(message_words(bank, line))
            body, script, _ = append_script_entry(
                body, lambda sb: serve(sb, service, shops)
            )
        elif trainer:
            uid = len(actors) + 1
            script = 0
            challenges[uid] = trainer, hours, ops, pair
            if pair is not None:
                partners[trainer, pair] = uid
            battles += 1
        else:
            body, script, _ = append_script_entry(body, lambda sb: emit(sb, ops))
        actors.append(
            make_npc_record(
                uid=len(actors) + 1,
                obj_id=ACTOR_BASE + gfx,
                flag=hide,
                scr_id=script,
                x=x,
                z=z,
                direction=direction if direction < 4 else 1,
                y_fx=round(y) * 4096,
            )
        )
        if trainer:
            actor = bytearray(actors[-1])
            radius = obj[7]
            if hours:
                radius |= hours[0] << 6 | hours[1] << 11
            if obj[3] == 2:
                if obj[2] not in range(51, 55):
                    raise ValueError(f"Unknown concealed trainer {entry}")
                struct.pack_into("<2H", actor, 4, obj[2], 2)
            else:
                struct.pack_into("<H", actor, 6, 1)
            struct.pack_into("<2H", actor, 14, radius, trainer)
            actors[-1] = bytes(actor)
    # Partner UIDs are only known once both actors have passed placement checks.
    for uid, (trainer, hours, ops, kind) in challenges.items():
        pair = None if kind is None else (kind, partners[trainer, 10 - kind])

        def talk(sb):
            if hours:
                timed_battle(sb, hours, ops)
            battle(sb, trainer, uid, rematch=rematch, pair=pair)

        body, script, _ = append_script_entry(body, talk)
        body, sight, _ = append_script_entry(
            body, lambda sb: battle(sb, trainer, uid, sight=True, pair=pair)
        )
        actor = bytearray(actors[uid - 1])
        struct.pack_into("<H", actor, 10, script)
        struct.pack_into("<H", actor, 18, sight)
        actors[uid - 1] = bytes(actor)
    scenery = []
    entries = {}
    for entry, kind, x, x_hi, z, z_hi, y, y_hi, direction, reserved in background:
        rock = entry in (2088, 2089)
        if (
            any((kind, x_hi, z_hi, y, y_hi, reserved))
            or direction not in (0, 4)
            or not (rock or 0 < entry < 1000)
        ):
            continue
        # Gen 5 tests the player's world height, even when the furniture
        # itself occupies a blocked tile with no usable height plane.
        sides = [(0, 1)] if direction == 0 else [(0, 1), (0, -1), (1, 0), (-1, 0)]
        heights = {
            round(height)
            for dx, dz in sides
            if (height := floor(x + dx, z + dz)) is not None
        }
        if len(heights) != 1:
            continue
        if entry not in entries:
            try:
                # Moss Rock and Ice Rock use the shared Platinum script bank.
                source = archive.read("scripts/211.bin") if rock else raw
                source_bank = archive.read("messages/213.bin") if rock else bank
                ops = conversation(source, entry - 1999 if rock else entry)
                match ops:
                    case [73, 96, (44, msg), 49, 52, 97]:
                        line = dialogue(message_words(source_bank, msg))
                        if rock:
                            msg = max(messages, default=-1) + 1
                            if msg == rematch:
                                msg += 1
                    case _:
                        continue
            except Unsupported:
                continue
            messages[msg] = line

            def inspect(sb):
                sb.se_play()
                sb.actors_pause()
                sb.narrate(msg)
                sb.finish_all()
                sb.actors_unpause()
                sb.halt()

            body, entries[entry], _ = append_script_entry(body, inspect)
        scenery.append(
            struct.pack("<4H3i", entries[entry], 0, direction, 0, x, z, heights.pop())
        )
    if battles and rematch is not None:
        if rematch in messages:
            raise ValueError("Vs. Seeker prompt overlaps route dialogue")
        messages[rematch] = "Use the Vs. Seeker to challenge\nthis Trainer again?"
    if not actors and not scenery:
        body = bytes.fromhex("0200000013fd0200")
    return (
        actors,
        body,
        patch_gen5_dialogue_table(_empty_text_bank(), messages),
        battles,
        scenery,
    )


# Map and message IDs refer to the pinned Reforged banks, including signs.
LOCAL_DIALOGUE = {
    3: {
        34: "Looker: Have you tried the quiz?\nThree clowns, three questions!",
        62: "The Jubilife quiz starts soon![PAGE]Brush up at the Trainers' School.",
    },
    8: {
        15: "I write the questions for the quiz.\nMy kids test them at breakfast.",
        16: "Welcome to the Jubilife Quiz Club!\nOur family runs the show.",
        17: "Dad wanted to put our quiz on TV.\nThe clowns got stage fright!",
    },
    9: {
        0: "We watch battles for quiz ideas.",
        1: "Try saying 'quick quiz' five times!",
    },
    10: {
        0: "The clowns all picked their own\ncostumes. Can you tell?",
        2: "Every question has to make sense\nto a brand-new Trainer.",
    },
    24: {0: "Oh, hello, darlings! Did you see\nthe clowns out in the city?"},
    36: {
        1: "I got Strength on Iron Island.[PAGE]Before I can move boulders,\nI have to beat Byron."
    },
    56: {2: "Pokémon helped dig the mine, too!"},
    59: {16: "There's a Fossil collector in Eterna.\nHe trades for Star Pieces."},
    71: {5: "Check your brakes before you ride\ndown Cycling Road!"},
    84: {
        36: "A chart shows how to tell a Skull\nFossil from an Armor Fossil.",
        40: "There's a Star Piece under glass.",
    },
    86: {
        8: "You’re a Trainer, are you?[PAGE]Our Gym Leader is a Contest star,\ntoo. Have you met her?"
    },
    117: {
        5: (
            "Keira: A little Glitter Powder\nreally catches the stage lights!"
            "[PAGE]It’s my way of saying thanks for\nlooking out for my Buneary."
        ),
        7: (
            "Mom: Were you surprised to see me,\n[HILBERT]?"
            "[PAGE]I got bored, so I came out to\nHearthome for a little vacation."
            "[PAGE]I’m just as surprised to see you\nhere, my dear!"
            "[PAGE]Oh! I picked out something for you.\nEvery Trainer needs a little glamour!"
        ),
        10: (
            "Mom: I’m sure it will look good\non you. After all, I chose it."
            "[PAGE]If you’re looking for the Gym\nLeader, she’s here in the hall."
            "[PAGE]Go say hello to Fantina, honey!\nBye now!"
        ),
        11: (
            "Yes?\nI beg your pardon?"
            "[PAGE]Ah, oui! You are looking for\nthe Gym Leader?"
            "[PAGE]Incidentally, Fantina, the Gym Leader\nof Hearthome, is also a Contestant."
            "[PAGE]She is, how do you say, très\nfantastique!"
            "[PAGE]Fantina being myself, of course!"
            "[PAGE]Mmm, let me see...\nYou also seem to be très strong."
            "[PAGE]Enfin, so it shall be.\nI wait for you at the Gym!"
        ),
        12: (
            "I’d love to give you a Poffin,\nbut I don’t see a Poffin Case."
            "[PAGE]Try the Pokémon Fan Club here\nin Hearthome. Then come see me!"
        ),
        13: "Oh, you have a Poffin Case![PAGE]Let me give you this fabulously\nwonderful Poffin!",
        16: "Take it to the Poffin House!\nYou can feed your Pokémon there.",
        17: "At last! Now you can take it to\nthe Poffin House for your Pokémon.",
        20: "Oh, no. Your Poffin Case is full.\nCome back when you have room!",
    },
    159: {
        0: "A friend in Eterna collects Fossils.\nHe gave me my first one!",
        1: "Star Pieces sparkle like red gems.",
        2: "I keep a Star Piece in my Bag.\nYou never know when you'll need it.",
        4: "Take your Fossils to Oreburgh!",
        5: "I tried to clean a Fossil once.\nI broke the brush!",
        6: "The collector in Eterna is Byron's\nfather. That makes him Roark's grandpa!",
    },
    258: {0: "Just starting out in Sinnoh?[PAGE]Here, I've got something for you!"},
    336: {
        18: "I lost my Suite Key again...[PAGE]I had it when I left reception.\nCould it be on the ground nearby?"
    },
    372: {17: "My daddy collects shards. If you\nfind any, please bring them to us!"},
    385: {2: "I'm looking for things buried\nunder the snow."},
    454: {
        12: "Roark: I spent every day in the mine.\nMy team grew tough moving rocks!",
        14: "Roark: A Star Piece for a Fossil?\nGrandpa's still making that trade?",
        16: "Roark: Next time, let's race to the\nbottom of Oreburgh Mine!",
        38: "Fantina: Oh? It is you![PAGE]Shall we give them a performance?\nA battle, you and I!",
    },
    457: {4: "Did you know the Mining Museum\ncan revive ancient Pokémon?"},
    458: {42: "Ta-da! When I'm off quiz duty,\nI come here to watch the battles."},
    464: {
        53: (
            "Fantina: Ooh la la!\nI have an inspiration!"
            "[PAGE]The combination of moves for a Contest,\nit has come to me in a flash!"
            "[PAGE]I must write it down before I forget!"
        )
    },
    558: {
        0: "In the Visual round, the Judges like\nAccessories that fit the theme.",
        1: "In the Dance round, Pokémon copy\nthe lead dancer’s steps.",
        2: (
            "In the Acting round, each Pokémon\nperforms for one Judge."
            "[PAGE]If everyone picks the same Judge,\nit’s harder to stand out!"
        ),
        3: "A Cool move gets the Judges excited\nand the bonus points fly! So hot!",
    },
}
