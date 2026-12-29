"""ROM-free unit tests for Unwritten clean-room pre-postgame story, ferry, Ilex Shrine, and Johto script patches."""
from __future__ import annotations

import re
import sqlite3
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from research.scripts.ingest_nds_roms import decode_gen5_text  # noqa: E402
from tools.unwritten.base_lib import patch_gen5_dialogue_table  # noqa: E402
from tools.unwritten.field_events import entry_offset, script_entries  # noqa: E402
from tools.unwritten.story_dialogue import (  # noqa: E402
    ACCUMULA_CHOICE_IDEALS,
    ACCUMULA_CHOICE_TRUTH,
    ACCUMULA_RETURN2_OPT_IDEALS,
    ACCUMULA_RETURN2_REASK,
    ACCUMULA_RETURN2_CONFUSED,
    ACCUMULA_RETURN2_OPT_TRUTH,
    ALL_DIALOGUE_STRINGS,
    BIANCA_STARTER_FENNEKIN,
    BIANCA_STARTER_GROOKEY,
    BIANCA_STARTER_POPPLIO,
    ILEX_SHRINE_CELEBI_TEXT,
    ILEX_SHRINE_INSCRIPTION_TEXT,
    JOHTO_CATALOG_DIALOGUE_REFS,
    JOHTO_WORLD_DIALOGUE_TEXTS,
    CatalogDialogueRef,
)
from tools.unwritten.story_scripts import (  # noqa: E402
    ACT3_STARTER_LEVEL,
    ACTION_ACT3_OPENING_DONE,
    ACTION_CELEBI_RETURN1_WARP,
    ACTION_CELEBI_RETURN2_WARP,
    CHAPTER_JOINED,
    CHAPTER_KIDNAPPED,
    CHAPTER_SHRINE_LIT,
    CHAPTER_SIEGE,
    CHAPTER_SILPH_DONE,
    ILEX_RETURN_PENDING,
    ACTION_RETURN2_TRUE_ENDING,
    ASPERTIA_CITY_SCR,
    ASPERTIA_CITY_TXT,
    ASPERTIA_HOUSE_ENT,
    ASPERTIA_HOUSE_SCR,
    ASPERTIA_HOUSE_TXT,
    BELL_TOWER_SUMMIT_ENT,
    BELL_TOWER_SUMMIT_SCR,
    BURNED_TOWER_1F_SCR,
    BURNED_TOWER_1F_TXT,
    BURNED_TOWER_N_UID,
    BW1_ACCUMULA_BATTLE_OFF,
    BW1_ACCUMULA_INIT_SCR,
    BW1_ACCUMULA_N_ACTOR,
    BW1_ACCUMULA_POST_MSG_OFF,
    BW1_ACCUMULA_SCR,
    BW1_ACCUMULA_TXT,
    BW1_MISTRALTON_TXT,
    BW1_NIMBASA_FERRIS_TXT,
    BW2_ASPERTIA_GYM_TXT,
    BW2_ROUTE4_TXT,
    BW2_ROUTE4_W2_TXT,
    CASTELIA_PIER_SCR,
    DRAGONS_DEN_ENT,
    DRAGONS_DEN_HILBERT_UID,
    DRAGONS_DEN_N_UID,
    DRAGONS_DEN_SCR,
    DRAGONS_DEN_TXT,
    ECRUTEAK_CITY_SCR,
    ECRUTEAK_CITY_TXT,
    EVENT_FLAG_GAME_CLEARED,
    FLAG_HIDE_ASPERTIA_BIANCA,
    FLAG_HIDE_CASTELIA_ATTENDANT,
    FLAG_HIDE_CASTELIA_N,
    FLAG_HIDE_OLIVINE_N,
    UNWRITTEN_FLAG_N_SEEN_BT,
    UNWRITTEN_FLAG_HILBERT_MOM_SEEN,
    UNWRITTEN_FLAG_N_SEEN_OLIVINE,
    UNWRITTEN_FLAG_N_SEEN_RADIO,
    UNWRITTEN_FLAG_HIDE_ACT3_BIANCA,
    UNWRITTEN_FLAG_HIDE_BT_N,
    UNWRITTEN_FLAG_HIDE_DD_HILBERT,
    UNWRITTEN_FLAG_HIDE_DD_N,
    UNWRITTEN_FLAG_HIDE_ILEX_COLRESS,
    UNWRITTEN_FLAG_HIDE_ILEX_HILBERT,
    UNWRITTEN_FLAG_HIDE_ILEX_N,
    UNWRITTEN_FLAG_HIDE_RADIO_N,
    IDEOLOGY_IDEALS,
    IDEOLOGY_NEGATED,
    IDEOLOGY_TRUTH,
    ILEX_COLRESS_UID,
    ILEX_FOREST_ENT,
    ILEX_FOREST_SCR,
    ILEX_FOREST_TXT,
    ILEX_HILBERT_UID,
    ILEX_N_UID,
    ILEX_REMOVED_NPC_UIDS,
    ILEX_REMOVED_TRIGGER_INDICES,
    JOHTO_CLEANUP_SPECS,
    JOHTO_REWORDED_LINES,
    _text_entry_count,
    JOHTO_WORLD_BUILDING_SPECS,
    MOV_END,
    MSGFILE_SCRIPT,
    NPC_SIZE,
    OBJ_COLRESS,
    OBJ_HILBERT,
    OBJ_N,
    OLIVINE_HARBOR_SCR,
    OLIVINE_HARBOR_TXT,
    OP_ACTOR_ADD,
    OP_ACTOR_CMD_EXEC,
    OP_ACTOR_CMD_WAIT,
    OP_ACTOR_DELETE,
    OP_ACTOR_SET_GPOS,
    OP_ACTOR_MSG,
    OP_ACTOR_MSG_CLOSE,
    OP_ACTOR_NEW,
    OP_ACTORS_PAUSE,
    OP_ACTORS_UNPAUSE,
    OP_CALL,
    OP_FACE_PLAYER,
    OP_FINISH_ALL_EVENTS,
    OP_FLAG_GET,
    OP_FLAG_RESET,
    OP_FLAG_SET,
    OP_HALT,
    OP_JUMP,
    OP_JUMP_IF,
    OP_LAST_KEY_WAIT,
    OP_LIST_MENU_ADD,
    OP_LIST_MENU_SHOW,
    OP_LIST_MENU_TOP_RIGHT,
    OP_NOP,
    OP_PARENT_ACTOR_MSG,
    OP_PLAYER_GET_DIR,
    OP_POKEMON_BOX_ADD,
    OP_POKEMON_PARTY_ADD,
    OP_RETURN,
    OP_SE_PLAY,
    OP_STACK_PUSH_FLAG,
    OP_SYSTEM_MSG,
    OP_SYSTEM_MSG_CLOSE,
    OP_WORK_CMP_CONST,
    OP_WORK_SET_CONST,
    OP_YES_NO,
    RADIO_TOWER_6F_ENT,
    RADIO_TOWER_6F_SCR,
    RADIO_TOWER_6F_TXT,
    RADIO_TOWER_COLRESS_UID,
    RADIO_TOWER_N_UID,
    SPECIES_FENNEKIN,
    SPECIES_GROOKEY,
    SPECIES_POPPLIO,
    STAGE_ACT1,
    STAGE_ACT2,
    STAGE_ACT3_HILBERT_FOUND,
    STAGE_ACT3_JOHTO,
    STAGE_ACT3_RETURN1_CLEARED,
    STAGE_TRUE_ENDING,
    TRIGGER_SIZE,
    UNWRITTEN_BW1_WORK_IDEOLOGY,
    UNWRITTEN_FLAG_ACT3_OPENING_DONE,
    UNWRITTEN_FLAG_CLUE_ECRUTEAK,
    UNWRITTEN_FLAG_CLUE_OLIVINE,
    UNWRITTEN_FLAG_CLUE_RADIO,
    UNWRITTEN_FLAG_HILBERT_REUNITED,
    UNWRITTEN_WORK_ACT3_CHAPTER,
    UNWRITTEN_WORK_CAMPAIGN_STAGE,
    UNWRITTEN_WORK_BW1_IDEOLOGY,
    UNWRITTEN_WORK_PLAYING_HILBERT,
    UNWRITTEN_WORK_IDEOLOGY_CHOICE,
    UNWRITTEN_WORK_STORY_ACTION,
    ScriptBuilder,
    apply_unwritten_story_scripts,
    build_entity_table,
    filter_entity_table,
    format_gen4_for_gen5,
    halt_script_entries,
    parse_entity_table,
    patch_accumula_ideology_choice,
    patch_accumula_return2_init,
    patch_accumula_return2_entity_trailer,
    patch_aspertia_act3_city,
    patch_aspertia_act3_house,
    patch_castelia_ferry_gate,
    patch_dragons_den_hilbert_reunion,
    patch_ecruteak_and_burned_tower_clue,
    patch_ilex_forest_shrine,
    patch_johto_world_building,
    patch_olivine_harbor_clue,
    patch_radio_tower_signal_clue,
    resolve_catalog_dialogue,
)


def _make_text_bank(strings: list[str]) -> bytes:
    """Build a valid single-section Gen 5 text bank (a/0/0/3) from plain strings."""
    n = len(strings)
    sec_sz = 4 + n * 8 + n * 2
    hdr = struct.pack("<HHIII", 1, n, sec_sz, 0, 16) + struct.pack("<I", sec_sz)
    tbl = bytearray()
    data = bytearray()
    cur = 4 + n * 8
    for i in range(n):
        tbl.extend(struct.pack("<IHH", cur, 1, 0))
        key = ((i + 3) * 0x2983) & 0xFFFF
        data.extend(struct.pack("<H", 0xFFFF ^ key))
        cur += 2
    raw = hdr + bytes(tbl) + bytes(data)
    return patch_gen5_dialogue_table(raw, dict(enumerate(strings)))


def _make_script(total_len: int, entry_offsets: list[int], patches: dict[int, bytes] | None = None) -> bytes:
    """Build a synthetic Gen 5 field script file with pointer header, 0xFD13 sentinel, and placed chunks."""
    buf = bytearray(total_len)
    for idx, target in enumerate(entry_offsets):
        pos = idx * 4
        struct.pack_into("<I", buf, pos, target - (pos + 4))
    struct.pack_into("<H", buf, len(entry_offsets) * 4, 0xFD13)
    for off, blob in (patches or {}).items():
        buf[off : off + len(blob)] = blob
    return bytes(buf)


def _make_entity(
    npc_uids: list[int],
    trigger_count: int = 0,
    bg_count: int = 1,
    warp_count: int = 1,
    trailer: bytes = b"\x02\x00\x01\x00\x00\x00\x00\x00",
) -> bytes:
    """Build a synthetic Gen 5 a/1/2/6 entity table with distinct NPC UIDs and valid `body_sz`."""
    bgs = [struct.pack("<HHHH12s", i + 1, 0, 0, 0, b"\x00" * 12) for i in range(bg_count)]
    npcs = [struct.pack("<12HI8s", uid, 100 + uid, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, b"\x00" * 8) for uid in npc_uids]
    warps = [struct.pack("<HHBBH12s", 1024 + i, i, 0, 0, 0, b"\x00" * 12) for i in range(warp_count)]
    triggers = [struct.pack("<5H10sH", i + 1, 0, 0x4000, 0, 0, b"\x00" * 10, 0) for i in range(trigger_count)]
    return build_entity_table({
        "bgs": bgs,
        "npcs": npcs,
        "warps": warps,
        "triggers": triggers,
        "trailer": trailer,
    })


def _cmp_result(left: int, right: int) -> int:
    return 0 if left < right else (1 if left == right else 2)


_CMP_LUT = (
    (1, 0, 0),  # 0: <
    (0, 1, 0),  # 1: ==
    (0, 0, 1),  # 2: >
    (1, 1, 0),  # 3: <=
    (0, 1, 1),  # 4: >=
    (1, 0, 1),  # 5: !=
)


def _run_mini_vm(
    script: bytes,
    start_pc: int,
    *,
    works: dict[int, int] | None = None,
    flags: dict[int, int] | None = None,
    menu_choice: int | list[int] = 1,
    yes_no_choice: int = 0,
    stop_pcs: set[int] | None = None,
    max_steps: int = 300,
    full_party: bool = False,
    full_pc: bool = False,
) -> dict:
    """Execute the subset of Gen 5 VM opcodes emitted by `story_scripts.py`."""
    pc = start_pc
    works = dict(works or {})
    flags = dict(flags or {})
    stop_pcs = set(stop_pcs or ())
    choices = list(menu_choice) if isinstance(menu_choice, list) else [menu_choice]
    choice_idx = 0
    call_stack: list[int] = []
    vm_stack: list[int] = []
    cmp_res = 1
    shown_msgs: list[int] = []
    menu_items: list[tuple[int, int]] = []
    menus = []
    menu_res_var: int | None = None
    added_pokemon: list[tuple[int, int, int]] = []
    shown_events: list[tuple[str, int, int | None]] = []
    spawned_actors: list[tuple[int, int, int, int, int, int]] = []
    added_actors: list[int] = []
    deleted_actors: list[int] = []
    movements: list[tuple[int, list[tuple[int, int]]]] = []
    cries = []

    for _ in range(max_steps):
        if pc in stop_pcs:
            break
        op = struct.unpack_from("<H", script, pc)[0]
        pc += 2
        if op in (
            OP_NOP,
            OP_ACTORS_PAUSE,
            OP_ACTORS_UNPAUSE,
            OP_FINISH_ALL_EVENTS,
            OP_LAST_KEY_WAIT,
            OP_SYSTEM_MSG_CLOSE,
            OP_ACTOR_MSG_CLOSE,
            OP_FACE_PLAYER,
            OP_ACTOR_CMD_WAIT,
            0x014A,  # FieldOpen
            0x014B,  # FieldClose
            0x01A4,  # FadeOutBlackQ
            0x01A5,  # FadeInWhiteQ
            0x01A7,  # FadeWait
        ):
            continue
        if op == 0x0153:  # callPokemon3Select(result_var)
            res_var = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            val = choices[min(choice_idx, len(choices) - 1)]
            choice_idx += 1
            works[res_var] = val
            menu_items.append((0x0153, val))
            continue
        if op == OP_HALT:
            break
        if op == OP_CALL:
            rel = struct.unpack_from("<i", script, pc)[0]
            pc += 4
            call_stack.append(pc)
            pc += rel
        elif op == OP_RETURN:
            pc = call_stack.pop()
        elif op == OP_JUMP:
            rel = struct.unpack_from("<i", script, pc)[0]
            pc += 4 + rel
        elif op == OP_JUMP_IF:
            cond, rel = struct.unpack_from("<Bi", script, pc)
            pc += 5
            if cond == 0xFF:
                if vm_stack.pop() != 1:
                    pc += rel
            elif _CMP_LUT[cond][cmp_res]:
                pc += rel
        elif op == 0x0008:  # VMStackPushConst
            val = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            vm_stack.append(val)
        elif op == 0x0009:  # VMStackPush (work)
            var = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            vm_stack.append(works.get(var, 0))
        elif op == OP_STACK_PUSH_FLAG:
            fl = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            vm_stack.append(1 if flags.get(fl, 0) else 0)
        elif op == OP_FLAG_SET:
            fl = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            flags[fl] = 1
        elif op == OP_FLAG_RESET:
            fl = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            flags[fl] = 0
        elif op == OP_FLAG_GET:
            fl, dst = struct.unpack_from("<HH", script, pc)
            pc += 4
            works[dst] = 1 if flags.get(fl, 0) else 0
        elif op == OP_WORK_CMP_CONST:
            var, val = struct.unpack_from("<HH", script, pc)
            pc += 4
            cmp_res = _cmp_result(works.get(var, 0), val)
        elif op == OP_WORK_SET_CONST:
            var, val = struct.unpack_from("<HH", script, pc)
            pc += 4
            works[var] = val
        elif op == OP_SYSTEM_MSG:
            msg, _pos = struct.unpack_from("<HH", script, pc)
            pc += 4
            shown_msgs.append(msg)
            shown_events.append(("system", msg, None))
        elif op == OP_ACTOR_MSG:
            _file, msg, act, _pos, _fr = struct.unpack_from("<5H", script, pc)
            pc += 10
            shown_msgs.append(msg)
            shown_events.append(("actor", msg, act))
        elif op == OP_PARENT_ACTOR_MSG:
            _file, msg, _act, _pos, _fr = struct.unpack_from("<5H", script, pc)
            pc += 10
            shown_msgs.append(msg)
            shown_events.append(("parent_actor", msg, None))
        elif op == OP_ACTOR_CMD_EXEC:
            auid, rel = struct.unpack_from("<Hi", script, pc)
            pc += 6
            mov_off = pc + rel
            assert mov_off % 4 == 0, f"Movement table at 0x{mov_off:04X} not 4-byte aligned!"
            steps: list[tuple[int, int]] = []
            cur = mov_off
            while cur + 4 <= len(script):
                cmd, cnt = struct.unpack_from("<HH", script, cur)
                cur += 4
                if cmd == MOV_END:
                    break
                steps.append((cmd, cnt))
            else:
                raise AssertionError(f"Unterminated movement table at 0x{mov_off:04X}")
            movements.append((auid, steps))
        elif op == OP_PLAYER_GET_DIR:
            dst = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            works[dst] = 0  # DIR_UP default
        elif op == OP_ACTOR_NEW:
            ax, az, adir, auid, aobj, amove = struct.unpack_from("<6H", script, pc)
            pc += 12
            spawned_actors.append((ax, az, adir, auid, aobj, amove))
        elif op == OP_ACTOR_ADD:
            auid = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            added_actors.append(auid)
        elif op == OP_ACTOR_DELETE:
            auid = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            deleted_actors.append(auid)
        elif op == OP_ACTOR_SET_GPOS:
            pc += 10
        elif op == 0x01B6:
            pass  # BW1 FadeOutBlack (0 args)
        elif op == OP_YES_NO:
            dst = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            works[dst] = yes_no_choice
        elif op == OP_SE_PLAY:
            pc += 2
        elif op == 0x0276:  # BG sign camera/setup prologue (4 operand bytes)
            pc += 4
        elif op == 0x00AB:
            species, form = struct.unpack_from("<HH", script, pc)
            pc += 4
            cries.append((works.get(species, species), works.get(form, form)))
        elif op == OP_LIST_MENU_TOP_RIGHT:
            _x, _y, _cur, _fl, menu_res_var = struct.unpack_from("<BBHBH", script, pc)
            pc += 7
            menu_items.clear()
        elif op == OP_LIST_MENU_ADD:
            msg, _desc, val = struct.unpack_from("<HHH", script, pc)
            pc += 6
            menu_items.append((msg, val))
        elif op == OP_LIST_MENU_SHOW:
            assert menu_res_var is not None
            menus.append((_fl, menu_items.copy()))
            pick = choices[min(choice_idx, len(choices) - 1)]
            choice_idx += 1
            works[menu_res_var] = pick
        elif op in (OP_POKEMON_PARTY_ADD, OP_POKEMON_BOX_ADD):
            dst, sp, form, lv = struct.unpack_from("<HHHH", script, pc)
            pc += 8
            works[dst] = int(not (full_party if op == OP_POKEMON_PARTY_ADD else full_pc))
            if works[dst]:
                added_pokemon.append((sp, form, lv))
        else:
            from tools.story.cinematic_director import _OP_SIZES as _CIN_OP_SIZES

            if op in _CIN_OP_SIZES:
                pc += _CIN_OP_SIZES[op] - 2
            else:
                raise AssertionError(f"Unsupported opcode 0x{op:04X} at 0x{pc - 2:04X}")

    return {
        "pc": pc,
        "works": works,
        "flags": flags,
        "shown_msgs": shown_msgs,
        "shown_events": shown_events,
        "spawned_actors": spawned_actors,
        "added_actors": added_actors,
        "deleted_actors": deleted_actors,
        "movements": movements,
        "cries": cries,
        "menu_items": menu_items,
        "menus": menus,
        "added_pokemon": added_pokemon,
        "call_stack": call_stack,
    }


def _make_synthetic_accumula() -> tuple[bytes, bytes, bytes]:
    entries = [0x0040 + i * 0x20 for i in range(15)]
    entries[10] = 0x053F  # scr=11 Plaza Sign
    entries[11] = 0x0553  # scr=12 Unused Return #2 slot
    scr = _make_script(
        0x10FC,
        entries,
        {
            0x053F: bytes.fromhex("2e00a6004705") + struct.pack("<H", OP_HALT),
            0x0553: bytes.fromhex("2e0030002f000200"),
            BW1_ACCUMULA_BATTLE_OFF: struct.pack("<HHHH", 0x0085, 64, 0, 0),
            BW1_ACCUMULA_POST_MSG_OFF: (
                struct.pack("<6H", OP_ACTOR_MSG, MSGFILE_SCRIPT, 29, BW1_ACCUMULA_N_ACTOR, 0, 0)
                + struct.pack("<HH", OP_ACTOR_MSG_CLOSE, OP_HALT)
            ),
        },
    )
    init = bytes.fromhex("01000200000000007a4001000d000000")
    txt = _make_text_bank([f"Line {i}" for i in range(38)])
    return scr, init, txt


def _make_synthetic_aspertia_house() -> tuple[bytes, bytes]:
    entries = [0x0060 + i * 0x20 for i in range(18)]
    entries[3] = 0x054F  # Mom scr=4
    scr = _make_script(
        0x0700,
        entries,
        {
            0x054F: bytes.fromhex("2e0010006009") + struct.pack("<H", OP_HALT),
        },
    )
    txt = _make_text_bank([f"House {i}" for i in range(40)])
    return scr, txt


def _make_synthetic_aspertia_city() -> tuple[bytes, bytes]:
    entries = [0x0100 + i * 0x20 for i in range(36)]
    entries[8] = 0x07DE   # Bianca scr=9
    entries[33] = 0x0900  # Init scr=34
    scr = _make_script(
        0x0A00,
        entries,
        {
            0x07DE: bytes.fromhex("2e0009003040") + struct.pack("<H", OP_HALT),
            0x0900: bytes.fromhex("1000600908000100") + struct.pack("<H", OP_HALT),
        },
    )
    txt = _make_text_bank([f"City {i}" for i in range(60)])
    return scr, txt


def _make_synthetic_castelia() -> bytes:
    return _make_script(
        0x05F8,
        [0x0036, 0x0052, 0x006E, 0x001E, 0x0468, 0x053E, 0x0489],
        {
            0x0076: bytes.fromhex("190039500500"),
            0x0093: bytes.fromhex("1900395006001f0004a4010000"),
            0x00A0: struct.pack("<H", OP_HALT),
            0x0244: struct.pack("<H", OP_HALT),
            0x02E6: bytes.fromhex("1900395006001f000008000000") + struct.pack("<HHHH", OP_LIST_MENU_ADD, 18, 0xFFFF, 3),
            0x02FB: struct.pack("<H", OP_HALT),
            0x0470: bytes.fromhex("190039500500"),
        },
    )


def _make_synthetic_ilex() -> tuple[bytes, bytes, bytes]:
    entries = [0x0100 + i * 0x10 for i in range(40)]
    entries[27] = 0x023C  # scr=28 (zone-change init)
    entries[31] = 0x13A4  # scr=32 (Ilex Shrine)
    entries[32] = 0x1614  # scr=33 (Sada aftermath)
    entries[33] = 0x13DE  # scr=34 (Sada trigger)
    entries[34] = 0x14DE  # scr=35 (init)
    entries[35] = 0x1894  # scr=36 (Calem/Xerneas trigger)
    entries[36] = 0x1BCC  # scr=37 (Calem talk)
    entries[37] = 0x1C11  # scr=38 (Xerneas)
    scr = _make_script(
        0x1F80,
        entries,
        {
            0x023C: struct.pack("<HHHHHH", OP_NOP, OP_NOP, OP_NOP, OP_NOP, OP_NOP, OP_NOP),
            0x0248: bytes.fromhex("23007d3f23008d31") + struct.pack("<H", OP_HALT),
            0x13A4: bytes.fromhex("2e0034001c0002003200") + bytes.fromhex("1900775000001f00011b000000"),
            0x13BB: struct.pack("<HHH", OP_SYSTEM_MSG, 29, 2) + struct.pack("<H", OP_HALT),
            0x14EC: bytes.fromhex("190077500000"),
            0x1870: bytes.fromhex("190078510900"),
        },
    )
    txt = _make_text_bank([f"Ilex {i}" for i in range(52)])
    ent = _make_entity(npc_uids=list(range(26)), trigger_count=11, bg_count=11, warp_count=2)
    return scr, txt, ent


def _make_synthetic_olivine() -> tuple[bytes, bytes]:
    entries = [0x0040 + i * 0x20 for i in range(8)]
    scr = _make_script(
        0x0200,
        entries,
        {
            entries[2]: bytes.fromhex("2300603f0200"),
            entries[3]: struct.pack("<H", OP_HALT),
            entries[4]: bytes.fromhex("2e00a6004705") + struct.pack("<H", OP_HALT),
        },
    )
    txt = _make_text_bank([f"Olivine {i}" for i in range(10)])
    return scr, txt


def _make_synthetic_ecruteak_and_bt() -> tuple[bytes, bytes, bytes, bytes]:
    ec_entries = [0x0100 + i * 0x20 for i in range(20)]
    ec_scr = _make_script(
        0x0400,
        ec_entries,
        {
            ec_entries[14]: bytes.fromhex("2e00a60047057400") + struct.pack("<H", OP_HALT),
        },
    )
    ec_txt = _make_text_bank([f"Ecruteak {i}" for i in range(30)])

    bt_entries = [0x0040 + i * 0x20 for i in range(9)]
    bt_scr = _make_script(
        0x01A0,
        bt_entries,
        {
            bt_entries[0]: bytes.fromhex("2e00a60047057400") + struct.pack("<H", OP_HALT),
            bt_entries[3]: bytes.fromhex("2400c7352400cc35") + struct.pack("<H", OP_HALT),
            bt_entries[4]: struct.pack("<H", OP_HALT),
        },
    )
    bt_txt = _make_text_bank([f"Burned {i}" for i in range(6)])
    return ec_scr, ec_txt, bt_scr, bt_txt


def _make_synthetic_radio_6f() -> tuple[bytes, bytes, bytes]:
    entries = [0x0040 + i * 0x20 for i in range(11)]
    scr = _make_script(0x0220, entries, {entries[i]: struct.pack("<H", OP_HALT) for i in range(2, 11)})
    txt = _make_text_bank([f"Radio {i}" for i in range(12)])
    ent = _make_entity(npc_uids=[], trigger_count=0, bg_count=2, warp_count=0)
    return scr, txt, ent


def _make_synthetic_dragons_den() -> tuple[bytes, bytes, bytes]:
    entries = [0x0050 + i * 0x20 for i in range(12)]
    scr = _make_script(
        0x0280,
        entries,
        {
            entries[6]: bytes.fromhex("2e00760211000000") + struct.pack("<H", OP_HALT),
            entries[9]: bytes.fromhex("2300e03f190088510000") + struct.pack("<H", OP_HALT),
        },
    )
    txt = _make_text_bank([f"Den {i}" for i in range(6)])
    ent = _make_entity(npc_uids=list(range(10)), trigger_count=1, bg_count=4, warp_count=3)
    return scr, txt, ent


def _make_synthetic_world_building_banks() -> tuple[list[bytes], list[bytes]]:
    """Build synthetic scripts & text banks matching all Stage 4B Johto world-building hooks."""
    vol2_scripts = [b""] * 1800
    vol2_texts = [b""] * 950
    by_scr: dict[int, list] = {}
    txt_ids: set[int] = set()
    for spec in JOHTO_WORLD_BUILDING_SPECS:
        by_scr.setdefault(spec.scr_id, []).append(spec)
        txt_ids.add(spec.txt_id)
    for scr_id, specs in by_scr.items():
        max_entry = max(s.entry_num for s in specs)
        base = max_entry * 4 + 16
        entries = [base + i * 16 for i in range(max_entry)]
        patches = {
            entries[s.entry_num - 1]: bytes.fromhex(s.expected_prefix_hex) + struct.pack("<H", OP_HALT)
            for s in specs
        }
        vol2_scripts[scr_id] = _make_script(base + max_entry * 16 + 16, entries, patches)
    for txt_id in txt_ids:
        vol2_texts[txt_id] = _make_text_bank([f"Ambient {txt_id}-{i}" for i in range(8)])
    return vol2_scripts, vol2_texts


class TestEntityAndScriptHelpers(unittest.TestCase):
    def test_entity_filter_updates_header_and_preserves_warps_and_trailer(self):
        trailer = b"\x02\x00\x09\x00\x00\x00\x00\x00"
        raw = _make_entity(npc_uids=[0, 2, 5, 9], trigger_count=3, bg_count=2, warp_count=2, trailer=trailer)
        orig = parse_entity_table(raw)

        filtered, rm_npcs, rm_trgs = filter_entity_table(raw, remove_npc_uids=(2, 9), remove_trigger_indices=(1,))
        self.assertEqual((rm_npcs, rm_trgs), (2, 1))
        self.assertEqual(len(filtered), len(raw) - 2 * NPC_SIZE - TRIGGER_SIZE)

        parsed = parse_entity_table(filtered)
        self.assertEqual([struct.unpack_from("<H", n, 0)[0] for n in parsed["npcs"]], [0, 5])
        self.assertEqual(len(parsed["triggers"]), 2)
        self.assertEqual(parsed["bgs"], orig["bgs"])
        self.assertEqual(parsed["warps"], orig["warps"])
        self.assertEqual(parsed["trailer"], trailer)

    def test_entity_filter_fails_closed_on_missing_uid_or_corrupt_header(self):
        raw = _make_entity(npc_uids=[0, 1], trigger_count=1)
        with self.assertRaises(ValueError):
            filter_entity_table(raw, remove_npc_uids=(99,))
        with self.assertRaises(ValueError):
            filter_entity_table(raw, remove_trigger_indices=(5,))
        bad = bytearray(raw)
        struct.pack_into("<I", bad, 0, 9999)
        with self.assertRaises(ValueError):
            parse_entity_table(bytes(bad))

    def test_halt_script_entries_preserves_header_offsets(self):
        scr = _make_script(0x80, [0x20, 0x40, 0x60], {0x20: b"\x2e\x00", 0x40: b"\x2e\x00", 0x60: b"\x2e\x00"})
        patched = halt_script_entries(scr, (2,))
        self.assertEqual(script_entries(patched), [0x20, 0x40, 0x60])
        self.assertEqual(struct.unpack_from("<H", patched, 0x20)[0], 0x002E)
        self.assertEqual(struct.unpack_from("<H", patched, 0x40)[0], OP_HALT)
        self.assertEqual(struct.unpack_from("<H", patched, 0x60)[0], 0x002E)
        with self.assertRaises(ValueError):
            halt_script_entries(scr, (0,))

    def test_script_builder_fails_closed_on_bad_labels(self):
        sb = ScriptBuilder()
        sb.label("dup")
        with self.assertRaises(ValueError):
            sb.label("dup")
        sb2 = ScriptBuilder()
        sb2.jump("missing")
        with self.assertRaises(ValueError):
            sb2.finalize(0)


class TestDialogueQualityAndLineBudget(unittest.TestCase):
    def test_all_dialogue_fits_gen5_34_char_line_budget(self):
        self.assertGreaterEqual(len(ALL_DIALOGUE_STRINGS), 40)
        for name, blob in ALL_DIALOGUE_STRINGS:
            for page in blob.replace("[SCROLL]", "\n").split("[PAGE]"):
                for line in page.split("\n"):
                    self.assertLessEqual(
                        len(line),
                        34,
                        f"{name} line exceeds 34-char Gen 5 balloon width ({len(line)}): {line!r}",
                    )

    def test_all_dialogue_free_of_ai_tells(self):
        banned = (
            "delve", "underscore", "showcase", "pivotal", "intricate", "meticulous",
            "realm", "tapestry", "testament", "boast", "garnered", "notably",
            "comprehensive", "multifaceted", "nuanced", "seamless", "leverage",
            "foster", "elevate", "embark", "navigate", "landscape", "palpable",
            "vibrant", "robust", "holistic", "poised", "resonate", "crucial",
            "harness", "the way",
        )
        for name, blob in ALL_DIALOGUE_STRINGS:
            lower = blob.lower()
            for word in banned:
                self.assertIsNone(
                    re.search(rf"\b{re.escape(word)}\b", lower),
                    f"AI tell {word!r} found in {name}",
                )

    def test_no_double_or_em_dashes_in_unwritten_dialogue(self):
        from tools.unwritten import story_act2_and_gyms, story_johto_siege

        sources: list[tuple[str, str]] = list(ALL_DIALOGUE_STRINGS)
        for mod_name, mod in (
            ("story_johto_siege", story_johto_siege),
            ("story_act2_and_gyms", story_act2_and_gyms),
        ):
            for attr, val in vars(mod).items():
                if attr.endswith("_TEXT") and isinstance(val, str):
                    sources.append((f"{mod_name}.{attr}", val))
        self.assertGreaterEqual(len(sources), 100)
        for name, blob in sources:
            for bad in ("--", "\u2014", "\u2013"):
                self.assertNotIn(bad, blob, f"Forbidden dash {bad!r} in {name}: {blob!r}")


    def test_both_protagonists_are_completely_voiceless(self):
        for name, blob in ALL_DIALOGUE_STRINGS:
            self.assertNotIn("Hilbert:", blob, f"Protagonist Hilbert speaks in {name}")
            self.assertNotIn("Rosa:", blob, f"Protagonist Rosa speaks in {name}")
            self.assertNotIn("before you spoke", blob.lower(), f"Protagonist speech implied in {name}")
            self.assertNotIn("barely said a word", blob.lower(), f"Protagonist speech implied in {name}")

    def test_black_system_boxes_are_strictly_narration_only(self):
        speaker_re = re.compile(r"(?:^|\[PAGE\])(?:Mom|Bianca|N|Colress|Cheren|Sailor|Sage|Eusine|Hilbert|Rosa|Slowpoke):")
        narration_keys = (
            "ASPERTIA_POKEDEX_GLITCH_TEXT",
            "BIANCA_GOT_GROOKEY_TEXT",
            "BIANCA_GOT_FENNEKIN_TEXT",
            "BIANCA_GOT_POPPLIO_TEXT",
            "DRAGONS_DEN_BOXES_TEXT",
            "DRAGONS_DEN_POKEDEX_TEXT",
            "DRAGONS_DEN_SNOW_TEXT",
            "DRAGONS_DEN_LEAVE_TEXT",
            "DRAGONS_DEN_HILBERT_WAIT_R1_TEXT",
            "DRAGONS_DEN_HILBERT_WAIT_R2_TEXT",
            "DRAGONS_DEN_HILBERT_POST_TEXT",
            "ILEX_SHRINE_INSCRIPTION_TEXT",
            "ILEX_SHRINE_CELEBI_TEXT",
            "ILEX_SHRINE_RETURN1_NARRATE_TEXT",
            "ILEX_SHRINE_RETURN1_DEPART_TEXT",
            "ILEX_SHRINE_WAIT_TEXT",
            "ILEX_SHRINE_TRUE_ENDING_TEXT",
            "ROOM_EMPTY",
            "SHRINE_THAW",
            "JOHTO_LAKE_OF_RAGE_SIGN_TEXT",
        )
        by_name = dict(ALL_DIALOGUE_STRINGS)
        for key in narration_keys:
            self.assertIn(key, by_name)
            self.assertIsNone(
                speaker_re.search(by_name[key]),
                f"Character speech prefix found inside black narration box {key}: {by_name[key]!r}",
            )


class TestAccumulaAct1AndReturn2Patch(unittest.TestCase):
    def test_act1_truth_and_ideals_write_work_0x41F0_and_return_cleanly(self):
        scr, _init, txt = _make_synthetic_accumula()
        orig_entries = script_entries(scr)
        patched_scr, patched_txt, info = patch_accumula_ideology_choice(scr, txt)

        self.assertEqual(len(script_entries(patched_scr)), len(orig_entries) + 1)
        self.assertEqual([o - 4 for o in script_entries(patched_scr)[:-1]], orig_entries)
        self.assertEqual(info["work_ideology"], f"0x{UNWRITTEN_BW1_WORK_IDEOLOGY:04X}")
        self.assertEqual(info["appended_msgs"], [38, 39, 40, 41, 42])
        hook_off = int(info["hook_offset"], 16)

        res_truth = _run_mini_vm(patched_scr, hook_off, menu_choice=IDEOLOGY_TRUTH)
        self.assertEqual(res_truth["works"][UNWRITTEN_BW1_WORK_IDEOLOGY], IDEOLOGY_TRUTH)
        self.assertEqual(res_truth["shown_msgs"], [29, 38, 41])
        self.assertEqual(res_truth["menu_items"], [(39, IDEOLOGY_TRUTH), (40, IDEOLOGY_IDEALS)])
        self.assertEqual(res_truth["call_stack"], [])

        res_ideals = _run_mini_vm(patched_scr, hook_off, menu_choice=IDEOLOGY_IDEALS)
        self.assertEqual(res_ideals["works"][UNWRITTEN_BW1_WORK_IDEOLOGY], IDEOLOGY_IDEALS)
        self.assertEqual(res_ideals["shown_msgs"], [29, 38, 42])
        self.assertEqual(res_ideals["call_stack"], [])

        decoded = decode_gen5_text(patched_txt)
        self.assertEqual(decoded[:38], [f"Line {i}" for i in range(38)])
        self.assertEqual(decoded[39], ACCUMULA_CHOICE_TRUTH)
        self.assertEqual(decoded[40], ACCUMULA_CHOICE_IDEALS)

    def test_return2_ends_on_an_answer_or_three_cancels_without_a_reply(self):
        scr, init, txt = _make_synthetic_accumula()
        patched_scr, patched_txt, info = patch_accumula_ideology_choice(scr, txt)
        patched_init, init_info = patch_accumula_return2_init(init)
        self.assertEqual(init_info["trigger_script"], 12)
        self.assertIn(struct.pack("<HHH", UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_RETURN1_CLEARED, 12), patched_init)
        synthetic_ent = struct.pack("<IBBBB", 4, 0, 0, 0, 0) + init
        patched_ent, ent_info = patch_accumula_return2_entity_trailer(synthetic_ent)
        self.assertEqual(ent_info["trailer_offset"], 8)
        self.assertEqual(patched_ent[8:], patched_init)

        # Stage != 5 exits immediately without setting action 5
        noop = _run_mini_vm(patched_scr, entry_offset(patched_scr, 11), works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT1})
        self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, noop["works"])
        self.assertEqual(noop["shown_msgs"], [])

        plaza = patched_scr[entry_offset(patched_scr, 11):]
        first_line = plaza.index(struct.pack("<4H", OP_ACTOR_MSG, MSGFILE_SCRIPT, 43, BW1_ACCUMULA_N_ACTOR))
        for hide_flag in (0x020D, 0x027D):
            self.assertIn(struct.pack("<HH", OP_FLAG_SET, hide_flag), plaza[:first_line])

        cancel = 0xFFFE
        paths = [([cancel] * n + [answer], answer) for n in range(3)
                 for answer in (IDEOLOGY_TRUTH, IDEOLOGY_IDEALS)]
        paths.append(([cancel] * 3, IDEOLOGY_NEGATED))
        for first in (IDEOLOGY_TRUTH, IDEOLOGY_IDEALS):
            for inputs, answer in paths:
                with self.subTest(first=first, inputs=inputs):
                    works = {
                        UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_RETURN1_CLEARED,
                        UNWRITTEN_BW1_WORK_IDEOLOGY: first,
                        UNWRITTEN_WORK_BW1_IDEOLOGY: first,
                    }
                    result = _run_mini_vm(patched_scr, entry_offset(patched_scr, 11),
                                          works=works, menu_choice=inputs)
                    self.assertEqual(result["works"][UNWRITTEN_BW1_WORK_IDEOLOGY], first)
                    self.assertEqual(result["works"][UNWRITTEN_WORK_IDEOLOGY_CHOICE], answer)
                    self.assertEqual(result["works"][UNWRITTEN_WORK_STORY_ACTION], ACTION_RETURN2_TRUE_ENDING)
                    self.assertEqual(result["shown_msgs"], [43, 44, 47, 48][:len(inputs) + 1])
                    self.assertEqual(result["menus"], [(1, [(45, 1), (46, 2)])] * len(inputs))
                    self.assertEqual(result["deleted_actors"], [])
                    self.assertEqual(result["added_pokemon"], [])

        # Plaza sign (scr=11) also routes to Return #2 during stage 5, falls back otherwise
        sign_r2 = _run_mini_vm(
            patched_scr,
            entry_offset(patched_scr, 10),
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_RETURN1_CLEARED},
            menu_choice=[cancel] * 3,
        )
        self.assertEqual(sign_r2["works"][UNWRITTEN_WORK_STORY_ACTION], ACTION_RETURN2_TRUE_ENDING)
        sign_act1 = _run_mini_vm(
            patched_scr,
            entry_offset(patched_scr, 10),
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT1},
        )
        self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, sign_act1["works"])

        decoded = decode_gen5_text(patched_txt)
        self.assertEqual(decoded[45], ACCUMULA_RETURN2_OPT_TRUTH)
        self.assertEqual(decoded[46], ACCUMULA_RETURN2_OPT_IDEALS)
        self.assertEqual(decoded[47], ACCUMULA_RETURN2_REASK.replace("\n", " "))
        self.assertEqual(decoded[48], ACCUMULA_RETURN2_CONFUSED.replace("\n", " "))
        self.assertEqual(len(info["return2_msgs"]), 6)

    def test_accumula_fails_closed_on_mismatched_signature(self):
        scr, _init, txt = _make_synthetic_accumula()
        bad = bytearray(scr)
        bad[BW1_ACCUMULA_POST_MSG_OFF] ^= 0xFF
        with self.assertRaises(ValueError):
            patch_accumula_ideology_choice(bytes(bad), txt)


class TestAspertiaAct3OpeningPatch(unittest.TestCase):
    def test_mom_wakeup_unhides_bianca_and_falls_back_after_opening(self):
        scr, txt = _make_synthetic_aspertia_house()
        p_scr, _p_txt, info = patch_aspertia_act3_house(scr, txt)
        mom_pc = entry_offset(p_scr, 3)

        # Act III opening (stage 3, flag 0x3E20 unset): Mom speaks, Pokédex glitches, hides vanilla Mom (0x02E7=1) and shows real Bianca (0x3E25=0)
        res = _run_mini_vm(
            p_scr,
            mom_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={FLAG_HIDE_ASPERTIA_BIANCA: 0, UNWRITTEN_FLAG_HIDE_ACT3_BIANCA: 1, UNWRITTEN_FLAG_ACT3_OPENING_DONE: 0},
        )
        self.assertEqual(res["shown_msgs"], info["appended_msgs"])
        self.assertEqual(res["flags"][FLAG_HIDE_ASPERTIA_BIANCA], 1)
        self.assertEqual(res["flags"][UNWRITTEN_FLAG_HIDE_ACT3_BIANCA], 0)

        # Once opening done (0x3E20=1), falls back to vanilla Mom heal without touching messages
        res_done = _run_mini_vm(
            p_scr,
            mom_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={UNWRITTEN_FLAG_HIDE_ACT3_BIANCA: 1, UNWRITTEN_FLAG_ACT3_OPENING_DONE: 1},
        )
        self.assertEqual(res_done["shown_msgs"], [])
        self.assertEqual(res_done["flags"][UNWRITTEN_FLAG_HIDE_ACT3_BIANCA], 1)

    def test_bianca_authenticates_dex_grants_all_three_lv5_starters_and_writes_action_1(self):
        scr, txt = _make_synthetic_aspertia_city()
        p_scr, p_txt, info = patch_aspertia_act3_city(scr, txt)
        init_pc = entry_offset(p_scr, 33)
        bianca_pc = entry_offset(p_scr, 8)

        # Zone-load init scr=34 hides vanilla Mom (0x02E7=1) and shows real Bianca (0x3E25=0) when stage==3 & opening unset
        init_res = _run_mini_vm(
            p_scr,
            init_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={FLAG_HIDE_ASPERTIA_BIANCA: 0, UNWRITTEN_FLAG_HIDE_ACT3_BIANCA: 1, UNWRITTEN_FLAG_ACT3_OPENING_DONE: 0},
        )
        self.assertEqual(init_res["flags"][FLAG_HIDE_ASPERTIA_BIANCA], 1)
        self.assertEqual(init_res["flags"][UNWRITTEN_FLAG_HIDE_ACT3_BIANCA], 0)

        # In Act II (stage 1), init hides Act III Bianca (0x3E25=1) and leaves Act II untouched
        init_act2 = _run_mini_vm(
            p_scr,
            init_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT2},
            flags={UNWRITTEN_FLAG_HIDE_ACT3_BIANCA: 0},
        )
        self.assertEqual(init_act2["flags"][UNWRITTEN_FLAG_HIDE_ACT3_BIANCA], 1)

        # Vanilla Act II (stage 1) falls back untouched
        act2 = _run_mini_vm(p_scr, bianca_pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT2})
        self.assertEqual(act2["added_pokemon"], [])
        self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, act2["works"])

        # Test all three Act III starters via the 3-Poke-Ball Gift Box (0=Grookey, 1=Fennekin, 2=Popplio)
        for ball_slot, sp, expected_got_idx in (
            (0, SPECIES_GROOKEY, 4),
            (1, SPECIES_FENNEKIN, 5),
            (2, SPECIES_POPPLIO, 6),
        ):
            res = _run_mini_vm(
                p_scr,
                bianca_pc,
                works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
                flags={UNWRITTEN_FLAG_ACT3_OPENING_DONE: 0},
                menu_choice=ball_slot,
            )
            self.assertEqual(res["added_pokemon"], [(sp, 0, ACT3_STARTER_LEVEL)])
            self.assertEqual(res["works"][UNWRITTEN_WORK_STORY_ACTION], ACTION_ACT3_OPENING_DONE)
            self.assertEqual(res["flags"][UNWRITTEN_FLAG_ACT3_OPENING_DONE], 1)
            self.assertEqual(res["menu_items"], [(0x0153, ball_slot)])
            self.assertEqual(
                res["shown_msgs"],
                [info["appended_msgs"][0], info["appended_msgs"][expected_got_idx], info["appended_msgs"][7]],
            )

        # Talking again after opening done shows Castelia Pier reminder and does NOT grant another starter
        again = _run_mini_vm(
            p_scr,
            bianca_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={UNWRITTEN_FLAG_ACT3_OPENING_DONE: 1},
        )
        self.assertEqual(again["added_pokemon"], [])
        self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, again["works"])
        self.assertEqual(again["shown_msgs"], [info["appended_msgs"][8]])

        decoded = decode_gen5_text(p_txt)
        self.assertEqual(decoded[info["appended_msgs"][1]], BIANCA_STARTER_GROOKEY)
        self.assertEqual(decoded[info["appended_msgs"][2]], BIANCA_STARTER_FENNEKIN)
        self.assertEqual(decoded[info["appended_msgs"][3]], BIANCA_STARTER_POPPLIO)


class TestCasteliaFerryPatch(unittest.TestCase):
    def test_olivine_ferry_tracks_event_flag_game_cleared_0x0960(self):
        scr = _make_synthetic_castelia()
        orig_entries = script_entries(scr)
        patched, info = patch_castelia_ferry_gate(scr)

        self.assertEqual(script_entries(patched), orig_entries)
        self.assertEqual(info["flag_gate"], f"0x{EVENT_FLAG_GAME_CLEARED:04X}")

        on_gate = _run_mini_vm(patched, 0x0093, flags={EVENT_FLAG_GAME_CLEARED: 1}, stop_pcs={0x0244, 0x00A0})
        self.assertEqual(on_gate["pc"], 0x0244)
        off_gate = _run_mini_vm(patched, 0x0093, flags={EVENT_FLAG_GAME_CLEARED: 0}, stop_pcs={0x0244, 0x00A0})
        self.assertEqual(off_gate["pc"], 0x00A0)

        on_menu = _run_mini_vm(patched, 0x02E6, flags={EVENT_FLAG_GAME_CLEARED: 1}, stop_pcs={0x02FB})
        self.assertEqual(on_menu["menu_items"], [(18, 3)])
        off_menu = _run_mini_vm(patched, 0x02E6, flags={EVENT_FLAG_GAME_CLEARED: 0}, stop_pcs={0x02FB})
        self.assertEqual(off_menu["menu_items"], [])

        self.assertEqual(struct.unpack_from("<H", patched, 0x0470)[0], OP_HALT)
        self.assertEqual(struct.unpack_from("<H", patched, 0x007A)[0], 0xFFFF)

        # With Castelia Pier text bank, N (`uid=3`, `scr=6`) appears during Act III before Olivine
        scr_with_n = _make_script(
            0x05F8,
            [0x0036, 0x0052, 0x006E, 0x001E, 0x0468, 0x053E, 0x0489],
            {
                0x0076: bytes.fromhex("190039500500"),
                0x0093: bytes.fromhex("1900395006001f0004a4010000"),
                0x00A0: struct.pack("<H", OP_HALT),
                0x0244: struct.pack("<H", OP_HALT),
                0x02E6: bytes.fromhex("1900395006001f000008000000") + struct.pack("<HHHH", OP_LIST_MENU_ADD, 18, 0xFFFF, 3),
                0x02FB: struct.pack("<H", OP_HALT),
                0x0468: bytes.fromhex("2300593124005a31190039500500"),
                0x053E: bytes.fromhex("2e0064000300") + struct.pack("<H", OP_HALT),
            },
        )
        cas_txt = _make_text_bank([f"Pier {i}" for i in range(20)])
        p_cas, cas_info = patch_castelia_ferry_gate(scr_with_n, cas_txt)
        # Before meeting Hilbert's Mom in Nuvema Town, Castelia Pier N stays hidden!
        c_locked = _run_mini_vm(
            p_cas,
            entry_offset(p_cas, 4),
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={UNWRITTEN_FLAG_HILBERT_MOM_SEEN: 0, UNWRITTEN_FLAG_N_SEEN_OLIVINE: 0},
        )
        self.assertEqual(c_locked["flags"][FLAG_HIDE_CASTELIA_N], 1)
        # After meeting Hilbert's Mom, Castelia Pier N appears to escort Rosa to Olivine!
        c_init = _run_mini_vm(
            p_cas,
            entry_offset(p_cas, 4),
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={UNWRITTEN_FLAG_HILBERT_MOM_SEEN: 1, UNWRITTEN_FLAG_N_SEEN_OLIVINE: 0},
        )
        self.assertEqual(c_init["flags"][FLAG_HIDE_CASTELIA_N], 0)
        self.assertEqual(c_init["flags"][FLAG_HIDE_CASTELIA_ATTENDANT], 1)
        c_talk = _run_mini_vm(p_cas, entry_offset(p_cas, 5), works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(c_talk["shown_events"], [("parent_actor", cas_info["appended_msgs"][0], None)])


class TestJohtoInvestigationAndHilbertReunion(unittest.TestCase):
    def test_olivine_ecruteak_radio_clues_set_flags_in_act3(self):
        ol_scr, ol_txt = _make_synthetic_olivine()
        p_ol_scr, _p_ol_txt, ol_info = patch_olivine_harbor_clue(ol_scr, ol_txt)
        # Talking to the sailor sets UNWRITTEN_FLAG_CLUE_OLIVINE without despawning N
        ol_init = _run_mini_vm(
            p_ol_scr,
            entry_offset(p_ol_scr, 2),
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={UNWRITTEN_FLAG_CLUE_OLIVINE: 1, UNWRITTEN_FLAG_N_SEEN_OLIVINE: 0},
        )
        self.assertEqual(ol_init["flags"][FLAG_HIDE_OLIVINE_N], 0)
        ol_n = _run_mini_vm(p_ol_scr, entry_offset(p_ol_scr, 3), works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(ol_n["flags"][UNWRITTEN_FLAG_CLUE_OLIVINE], 1)
        self.assertEqual(ol_n["flags"][UNWRITTEN_FLAG_N_SEEN_OLIVINE], 1)
        self.assertEqual(ol_n["flags"][FLAG_HIDE_OLIVINE_N], 1)
        self.assertEqual(ol_n["deleted_actors"], [1])
        self.assertTrue(ol_n["movements"])
        self.assertEqual(ol_n["shown_events"], [("actor", ol_info["appended_msgs"][1], 1)])
        ol_res = _run_mini_vm(p_ol_scr, entry_offset(p_ol_scr, 4), works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(ol_res["flags"][UNWRITTEN_FLAG_CLUE_OLIVINE], 1)
        self.assertEqual(ol_res["shown_msgs"], [ol_info["appended_msgs"][0]])

        ec_scr, ec_txt, bt_scr, bt_txt = _make_synthetic_ecruteak_and_bt()
        bt_ent = _make_entity(npc_uids=list(range(9)), trigger_count=1, bg_count=2, warp_count=2)
        p_ec, _t_ec, p_bt, _t_bt, ec_info = patch_ecruteak_and_burned_tower_clue(ec_scr, ec_txt, bt_scr, bt_txt, bt_ent)
        ec_res = _run_mini_vm(p_ec, entry_offset(p_ec, 14), works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(ec_res["flags"][UNWRITTEN_FLAG_CLUE_ECRUTEAK], 1)
        self.assertEqual(ec_res["shown_msgs"], [ec_info["appended_msgs"][0]])
        bt_res = _run_mini_vm(p_bt, entry_offset(p_bt, 0), works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(bt_res["flags"][UNWRITTEN_FLAG_CLUE_ECRUTEAK], 1)
        self.assertEqual(bt_res["shown_msgs"], [ec_info["appended_msgs"][1]])
        bt_init = _run_mini_vm(
            p_bt,
            entry_offset(p_bt, 3),
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={UNWRITTEN_FLAG_CLUE_ECRUTEAK: 1, UNWRITTEN_FLAG_N_SEEN_BT: 0},
        )
        self.assertEqual(bt_init["flags"][UNWRITTEN_FLAG_HIDE_BT_N], 0)
        bt_n = _run_mini_vm(p_bt, entry_offset(p_bt, 4), works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(bt_n["flags"][UNWRITTEN_FLAG_CLUE_ECRUTEAK], 1)
        self.assertEqual(bt_n["flags"][UNWRITTEN_FLAG_N_SEEN_BT], 1)
        self.assertEqual(bt_n["flags"][UNWRITTEN_FLAG_HIDE_BT_N], 1)
        self.assertEqual(bt_n["deleted_actors"], [BURNED_TOWER_N_UID])
        self.assertTrue(bt_n["movements"])
        self.assertEqual(bt_n["shown_events"], [("actor", ec_info["appended_msgs"][2], BURNED_TOWER_N_UID)])
        bt_npc_map = {
            struct.unpack_from("<H", n, 0)[0]: struct.unpack_from("<H", n, 2)[0]
            for n in parse_entity_table(ec_info["patched_bt_entity"])["npcs"]
        }
        self.assertEqual(bt_npc_map[BURNED_TOWER_N_UID], OBJ_N)

        rt_scr, rt_txt, rt_ent = _make_synthetic_radio_6f()
        p_rt_scr, _t_rt, p_rt_ent, rt_info = patch_radio_tower_signal_clue(rt_scr, rt_txt, rt_ent)
        rt_parsed = parse_entity_table(p_rt_ent)
        self.assertEqual(len(rt_parsed["npcs"]), 2)
        rt_npc_map = {struct.unpack_from("<H", n, 0)[0]: struct.unpack_from("<H", n, 2)[0] for n in rt_parsed["npcs"]}
        self.assertEqual(rt_npc_map[RADIO_TOWER_COLRESS_UID], OBJ_COLRESS)
        self.assertEqual(rt_npc_map[RADIO_TOWER_N_UID], OBJ_N)

        rt_init = _run_mini_vm(
            p_rt_scr,
            entry_offset(p_rt_scr, 7),
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={UNWRITTEN_FLAG_CLUE_RADIO: 1, UNWRITTEN_FLAG_N_SEEN_RADIO: 0},
        )
        self.assertEqual(rt_init["flags"][UNWRITTEN_FLAG_HIDE_RADIO_N], 0)
        rt_n = _run_mini_vm(p_rt_scr, entry_offset(p_rt_scr, 3), works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(rt_n["flags"][UNWRITTEN_FLAG_CLUE_RADIO], 1)
        self.assertEqual(rt_n["flags"][UNWRITTEN_FLAG_N_SEEN_RADIO], 1)
        self.assertEqual(rt_n["flags"][UNWRITTEN_FLAG_HIDE_RADIO_N], 1)
        self.assertEqual(rt_n["deleted_actors"], [RADIO_TOWER_N_UID])
        self.assertTrue(rt_n["movements"])
        self.assertEqual(rt_n["shown_events"], [("actor", rt_info["appended_msgs"][2], RADIO_TOWER_N_UID)])

        rt_act3 = _run_mini_vm(p_rt_scr, entry_offset(p_rt_scr, 2), works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(rt_act3["flags"][UNWRITTEN_FLAG_CLUE_RADIO], 1)
        self.assertEqual(rt_act3["shown_msgs"], [rt_info["appended_msgs"][0]])

        rt_early = _run_mini_vm(p_rt_scr, entry_offset(p_rt_scr, 2), works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT2})
        self.assertNotIn(UNWRITTEN_FLAG_CLUE_RADIO, rt_early["flags"])
        self.assertEqual(rt_early["shown_msgs"], [rt_info["appended_msgs"][1]])

    def test_dragons_den_sends_hilbert_and_n_ahead_to_ilex(self):
        scr, txt, ent = _make_synthetic_dragons_den()
        p_scr, _p_txt, p_ent, info = patch_dragons_den_hilbert_reunion(scr, txt, ent)
        parsed = parse_entity_table(p_ent)
        npc_map = {struct.unpack_from("<H", n, 0)[0]: struct.unpack_from("<H", n, 2)[0] for n in parsed["npcs"]}
        self.assertEqual(npc_map[DRAGONS_DEN_HILBERT_UID], OBJ_HILBERT)
        self.assertEqual(npc_map[DRAGONS_DEN_N_UID], OBJ_N)

        # Zone-change init scr=10 hides N before reunion so N arrives right on cue
        init_res = _run_mini_vm(p_scr, entry_offset(p_scr, 9), works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(init_res["flags"][UNWRITTEN_FLAG_HIDE_DD_N], 1)

        pc = entry_offset(p_scr, 6)
        # Defense-in-depth sequence-break lock: without 8 Johto Badges + Radio + Ilex, reunion stays locked!
        r3_locked = _run_mini_vm(p_scr, pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, r3_locked["works"])
        # Stage 3 with all 8 Johto Badges + Radio 6F + Ilex Celebi -> full reunion & Action 2
        dd_prereq_flags = {f: 1 for f in range(0x3F62, 0x3F6A)}
        dd_prereq_flags[UNWRITTEN_FLAG_N_SEEN_RADIO] = 1
        dd_prereq_flags[0x3E32] = 1
        r3 = _run_mini_vm(p_scr, pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO}, flags=dd_prereq_flags)
        # Hilbert leaves with N: no party join, so no story action and no stage change.
        self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, r3["works"])
        self.assertEqual(r3["works"][UNWRITTEN_WORK_CAMPAIGN_STAGE], STAGE_ACT3_JOHTO)
        self.assertEqual(r3["works"][UNWRITTEN_WORK_ACT3_CHAPTER], CHAPTER_SIEGE)
        self.assertEqual(r3["flags"][UNWRITTEN_FLAG_HILBERT_REUNITED], 1)
        self.assertEqual(r3["added_actors"], [DRAGONS_DEN_N_UID])
        self.assertEqual(r3["deleted_actors"], [DRAGONS_DEN_N_UID, DRAGONS_DEN_HILBERT_UID])
        msgs = info["appended_msgs"]
        self.assertEqual(r3["shown_msgs"], msgs[:8])
        self.assertEqual(
            [m for kind, m, _uid in r3["shown_events"] if kind == "system"],
            [msgs[2], msgs[3], msgs[4], msgs[7]],
        )

        # Coming back to the den afterwards finds neither of them.
        gone = _run_mini_vm(
            p_scr,
            entry_offset(p_scr, 9),
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO, UNWRITTEN_WORK_ACT3_CHAPTER: CHAPTER_SIEGE},
        )
        self.assertEqual(gone["flags"][UNWRITTEN_FLAG_HIDE_DD_HILBERT], 1)
        self.assertEqual(gone["flags"][UNWRITTEN_FLAG_HIDE_DD_N], 1)

        # Stage 4 -> Wait Return #1 reminder (no action write)
        r4 = _run_mini_vm(p_scr, pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_HILBERT_FOUND})
        self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, r4["works"])
        self.assertEqual(r4["shown_msgs"], [info["appended_msgs"][8]])

        # Stage 5 -> Wait Return #2 reminder
        r5 = _run_mini_vm(p_scr, pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_RETURN1_CLEARED})
        self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, r5["works"])
        self.assertEqual(r5["shown_msgs"], [info["appended_msgs"][9]])

        # Stage 6 -> Post-ending calm line
        r6 = _run_mini_vm(p_scr, pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_TRUE_ENDING})
        self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, r6["works"])
        self.assertEqual(r6["shown_msgs"], [info["appended_msgs"][10]])


class TestIlexShrineStateMachinePatch(unittest.TestCase):
    def test_return1_automatically_starts_the_goodbye(self):
        script, _, ent, _ = patch_ilex_forest_shrine(*_make_synthetic_ilex())
        trailer = parse_entity_table(ent)["trailer"]
        kind, offset = struct.unpack_from("<HI", trailer)
        self.assertEqual(kind, 1)
        self.assertEqual(struct.unpack_from("<4H", trailer, 6 + offset), (ILEX_RETURN_PENDING, 1, 32, 0))
        state = {
            UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_RETURN1_CLEARED,
            UNWRITTEN_WORK_ACT3_CHAPTER: CHAPTER_SHRINE_LIT,
            UNWRITTEN_WORK_IDEOLOGY_CHOICE: IDEOLOGY_NEGATED,
        }
        init = _run_mini_vm(script, entry_offset(script, 27), works=state)
        self.assertEqual(init["works"][ILEX_RETURN_PENDING], 1)
        result = _run_mini_vm(script, entry_offset(script, 31), works=init["works"], max_steps=600)
        self.assertEqual(result["works"][ILEX_RETURN_PENDING], 0)
        self.assertEqual(result["works"][UNWRITTEN_WORK_STORY_ACTION], ACTION_CELEBI_RETURN2_WARP)
        for stage in (STAGE_ACT3_HILBERT_FOUND, STAGE_TRUE_ENDING):
            state[UNWRITTEN_WORK_CAMPAIGN_STAGE] = stage
            self.assertEqual(_run_mini_vm(script, entry_offset(script, 27), works=state)["works"][ILEX_RETURN_PENDING], 0)

    def test_strips_sada_calem_and_runs_stage_aware_return1_return2_true_ending(self):
        scr, txt, ent = _make_synthetic_ilex()
        p_scr, p_txt, p_ent, info = patch_ilex_forest_shrine(scr, txt, ent)

        self.assertEqual(info["removed_npcs"], len(ILEX_REMOVED_NPC_UIDS))
        self.assertEqual(info["removed_triggers"], len(ILEX_REMOVED_TRIGGER_INDICES))
        shrine_pc = entry_offset(p_scr, 31)

        # Zone-change init scr=28 hides N/Colress/Hilbert at stage 3, shows N+Hilbert at stage 4, Colress+Hilbert at stage 5
        init_pc = entry_offset(p_scr, 27)
        i3 = _run_mini_vm(p_scr, init_pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(
            (i3["flags"][UNWRITTEN_FLAG_HIDE_ILEX_N], i3["flags"][UNWRITTEN_FLAG_HIDE_ILEX_COLRESS], i3["flags"][UNWRITTEN_FLAG_HIDE_ILEX_HILBERT]),
            (1, 1, 1),
        )
        i4 = _run_mini_vm(p_scr, init_pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_HILBERT_FOUND, UNWRITTEN_WORK_ACT3_CHAPTER: CHAPTER_SHRINE_LIT})
        self.assertEqual(
            (i4["flags"][UNWRITTEN_FLAG_HIDE_ILEX_N], i4["flags"][UNWRITTEN_FLAG_HIDE_ILEX_COLRESS], i4["flags"][UNWRITTEN_FLAG_HIDE_ILEX_HILBERT]),
            (0, 0, 0),
        )
        i5 = _run_mini_vm(p_scr, init_pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_RETURN1_CLEARED, UNWRITTEN_WORK_ACT3_CHAPTER: CHAPTER_SHRINE_LIT})
        self.assertEqual(
            (i5["flags"][UNWRITTEN_FLAG_HIDE_ILEX_N], i5["flags"][UNWRITTEN_FLAG_HIDE_ILEX_COLRESS], i5["flags"][UNWRITTEN_FLAG_HIDE_ILEX_HILBERT]),
            (0, 0, 0),
        )

        # Stage 3 (< 4): quiet inscription (28) & Celebi beat (29)
        s3 = _run_mini_vm(p_scr, shrine_pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(s3["shown_msgs"], [28, 29])
        self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, s3["works"])

        # After the kidnapping only Colress is there, and the shrine doesn't answer.
        for stage, chapter in ((STAGE_ACT3_JOHTO, CHAPTER_KIDNAPPED), (STAGE_ACT3_HILBERT_FOUND, CHAPTER_JOINED)):
            works = {UNWRITTEN_WORK_CAMPAIGN_STAGE: stage, UNWRITTEN_WORK_ACT3_CHAPTER: chapter}
            dark_init = _run_mini_vm(p_scr, init_pc, works=dict(works))
            self.assertEqual(
                [dark_init["flags"][f] for f in (UNWRITTEN_FLAG_HIDE_ILEX_N, UNWRITTEN_FLAG_HIDE_ILEX_COLRESS, UNWRITTEN_FLAG_HIDE_ILEX_HILBERT)],
                [1, 0, 1],
            )
            dark = _run_mini_vm(p_scr, shrine_pc, works=dict(works))
            self.assertEqual(dark["shown_msgs"], [info["appended_msgs"][25]])
            self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, dark["works"])

        # Back from Silph Co., Ho-Oh relights the shrine once, before the usual Return #1 lines.
        relit = _run_mini_vm(
            p_scr,
            shrine_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_HILBERT_FOUND, UNWRITTEN_WORK_ACT3_CHAPTER: CHAPTER_SILPH_DONE},
            yes_no_choice=0,
        )
        self.assertEqual(relit["shown_msgs"][0], info["appended_msgs"][24])
        self.assertEqual(relit["works"][UNWRITTEN_WORK_ACT3_CHAPTER], CHAPTER_SHRINE_LIT)
        self.assertEqual(relit["works"][UNWRITTEN_WORK_STORY_ACTION], ACTION_CELEBI_RETURN1_WARP)

        # Stage 4 + YES (0) -> Narration(0, system) + N Prompt(1, actor) + Confirm(15, system) + Depart(2, system) -> Action 3
        s4_yes = _run_mini_vm(p_scr, shrine_pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_HILBERT_FOUND, UNWRITTEN_WORK_ACT3_CHAPTER: CHAPTER_SHRINE_LIT}, yes_no_choice=0)
        self.assertEqual(s4_yes["works"][UNWRITTEN_WORK_STORY_ACTION], ACTION_CELEBI_RETURN1_WARP)
        self.assertEqual(
            s4_yes["shown_msgs"],
            [info["appended_msgs"][0], info["appended_msgs"][1], info["appended_msgs"][15], info["appended_msgs"][2]],
        )
        self.assertEqual(
            s4_yes["shown_events"],
            [
                ("system", info["appended_msgs"][0], None),
                ("actor", info["appended_msgs"][1], ILEX_N_UID),
                ("system", info["appended_msgs"][15], None),
                ("system", info["appended_msgs"][2], None),
            ],
        )

        # Stage 4 + NO (1) -> Narration(0) + N Prompt(1) + Confirm(15) + Wait(5), no warp
        s4_no = _run_mini_vm(p_scr, shrine_pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_HILBERT_FOUND, UNWRITTEN_WORK_ACT3_CHAPTER: CHAPTER_SHRINE_LIT}, yes_no_choice=1)
        self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, s4_no["works"])
        self.assertEqual(
            s4_no["shown_msgs"],
            [info["appended_msgs"][0], info["appended_msgs"][1], info["appended_msgs"][15], info["appended_msgs"][5]],
        )

        # Stage 5 repeats the same reading, then goes straight to Accumula.
        s5_yes = _run_mini_vm(p_scr, shrine_pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_RETURN1_CLEARED, UNWRITTEN_WORK_ACT3_CHAPTER: CHAPTER_SHRINE_LIT}, yes_no_choice=0)
        self.assertEqual(s5_yes["works"][UNWRITTEN_WORK_STORY_ACTION], ACTION_CELEBI_RETURN2_WARP)
        self.assertEqual(s5_yes["shown_msgs"], [info["appended_msgs"][i] for i in
                         (12, 32, 3, 33, 3, 13, 28, 29, 30, 35, 17, 31, 36, 37, 34, 4)])
        self.assertEqual(s5_yes["shown_events"][-1], ("actor", info["appended_msgs"][4], ILEX_N_UID))

        # Stage 5 + Dragon Paradox (0x51F4 == 1) -> Colress adds Paradox line (19) before N Farewell!
        s5_paradox = _run_mini_vm(
            p_scr,
            shrine_pc,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_RETURN1_CLEARED, UNWRITTEN_WORK_ACT3_CHAPTER: CHAPTER_SHRINE_LIT, 0x51F4: 1},
            yes_no_choice=0,
        )
        self.assertEqual(s5_paradox["works"][UNWRITTEN_WORK_STORY_ACTION], ACTION_CELEBI_RETURN2_WARP)
        self.assertIn(info["appended_msgs"][19], s5_paradox["shown_msgs"])

        hilbert = _run_mini_vm(p_scr, shrine_pc, works={
            UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_RETURN1_CLEARED,
            UNWRITTEN_WORK_ACT3_CHAPTER: CHAPTER_SHRINE_LIT,
            UNWRITTEN_WORK_PLAYING_HILBERT: 1,
        }, yes_no_choice=1, max_steps=600)
        self.assertEqual(hilbert["works"][UNWRITTEN_WORK_STORY_ACTION], ACTION_CELEBI_RETURN2_WARP)

        # Stage 6 -> True Ending calm reflection (6, system)
        ending = {UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_TRUE_ENDING, UNWRITTEN_WORK_ACT3_CHAPTER: CHAPTER_SHRINE_LIT}
        for answer in (IDEOLOGY_TRUTH, IDEOLOGY_IDEALS):
            ending[UNWRITTEN_WORK_IDEOLOGY_CHOICE] = answer
            locked = _run_mini_vm(p_scr, shrine_pc, works=ending)
            self.assertEqual(locked["added_pokemon"], [])
        ending[UNWRITTEN_WORK_IDEOLOGY_CHOICE] = IDEOLOGY_NEGATED
        recovered = _run_mini_vm(p_scr, shrine_pc, works=ending)
        self.assertEqual(recovered["added_pokemon"], [(251, 0, 5)])
        boxed = _run_mini_vm(p_scr, shrine_pc, works=ending, full_party=True)
        self.assertEqual(boxed["added_pokemon"], [(251, 0, 5)])
        deferred = _run_mini_vm(p_scr, shrine_pc, works=ending, full_party=True, full_pc=True)
        self.assertEqual(deferred["added_pokemon"], [])
        self.assertFalse(deferred["flags"].get(0x3EB1))
        s6 = _run_mini_vm(p_scr, shrine_pc, works=ending, flags=recovered["flags"])
        self.assertEqual(s6["added_pokemon"], [])
        self.assertNotIn(UNWRITTEN_WORK_STORY_ACTION, s6["works"])
        self.assertEqual(s6["shown_msgs"], [info["appended_msgs"][6]])
        self.assertEqual(s6["shown_events"], [("system", info["appended_msgs"][6], None)])

        # Sada arming & Calem init return immediately (shifted +12 by 3 appended companion talk entries), halted entries intact
        self.assertEqual(struct.unpack_from("<H", p_scr, 0x14EC + 12)[0], OP_RETURN)
        self.assertEqual(struct.unpack_from("<H", p_scr, 0x1870 + 12)[0], OP_RETURN)
        for h in (33, 34, 36, 37, 38):
            self.assertEqual(struct.unpack_from("<H", p_scr, entry_offset(p_scr, h - 1))[0], OP_HALT)

        decoded = decode_gen5_text(p_txt)
        self.assertEqual(decoded[27], "Ilex 27")
        self.assertEqual(decoded[28], ILEX_SHRINE_INSCRIPTION_TEXT.replace("[PAGE]", "").replace("[SCROLL]", "").replace("\n", " "))
        self.assertEqual(decoded[29], ILEX_SHRINE_CELEBI_TEXT.replace("[PAGE]", "").replace("[SCROLL]", "").replace("\n", " "))
        self.assertEqual(decoded[30], "Ilex 30")

        parsed = parse_entity_table(p_ent)
        npc_map = {struct.unpack_from("<H", n, 0)[0]: struct.unpack_from("<H", n, 2)[0] for n in parsed["npcs"]}
        self.assertFalse(set(npc_map) & set(ILEX_REMOVED_NPC_UIDS))
        self.assertEqual(npc_map[ILEX_N_UID], OBJ_N)
        self.assertEqual(npc_map[ILEX_COLRESS_UID], OBJ_COLRESS)
        self.assertEqual(npc_map[ILEX_HILBERT_UID], OBJ_HILBERT)
        self.assertEqual(len(parsed["triggers"]), 9)


class TestJohtoWorldBuildingAndCatalogLoader(unittest.TestCase):
    def test_all_world_building_dialogue_registered_in_all_dialogue_strings(self):
        all_values = {blob for _name, blob in ALL_DIALOGUE_STRINGS}
        for key, text in JOHTO_WORLD_DIALOGUE_TEXTS.items():
            self.assertIn(text, all_values, f"World dialogue {key} missing from ALL_DIALOGUE_STRINGS")
        for key, ref in JOHTO_CATALOG_DIALOGUE_REFS.items():
            self.assertIn(ref.fallback_text, all_values, f"Catalog fallback {key} missing from ALL_DIALOGUE_STRINGS")

    def test_format_gen4_for_gen5_normalizes_punctuation_wraps_and_rejects_vars(self):
        raw = "The Gym Leader, Whitney, went flying by\nsaying, \u201cI have got to\nget a Radio Card!\u201d"
        formatted = format_gen4_for_gen5(raw)
        self.assertIn('"', formatted)
        self.assertNotIn("\u201c", formatted)
        self.assertNotIn("\u201d", formatted)
        for page in formatted.replace("[SCROLL]", "\n").split("[PAGE]"):
            for line in page.split("\n"):
                self.assertLessEqual(len(line), 34, f"Wrapped line too wide: {line!r}")

        with self.assertRaises(ValueError):
            format_gen4_for_gen5("Hello {VAR:0103} from Johto!")

    def test_resolve_catalog_dialogue_loads_sqlite_and_falls_back_when_absent(self):
        ref = CatalogDialogueRef(
            key="sample_hg",
            source_slug="base_heartgold",
            bank_id=633,
            entry_id=0,
            fallback_text="Blackthorn clan fallback line.",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            missing_db = Path(tmpdir) / "missing.sqlite"
            text_fb, from_cat_fb = resolve_catalog_dialogue(ref, catalog_db_path=missing_db)
            self.assertFalse(from_cat_fb)
            self.assertEqual(text_fb, ref.fallback_text)

            db_path = Path(tmpdir) / "catalog.sqlite"
            conn = sqlite3.connect(str(db_path))
            conn.executescript(
                """
                CREATE TABLE sources (id INTEGER PRIMARY KEY, slug TEXT NOT NULL);
                CREATE TABLE dialogue (source_id INTEGER, bank_id INTEGER, entry_id INTEGER, text TEXT);
                INSERT INTO sources (id, slug) VALUES (1, 'base_heartgold');
                INSERT INTO dialogue VALUES (
                    1, 633, 0,
                    'A clan of Trainers who can freely\ncommand Dragon-type Pokémon lives\nright here in Blackthorn.'
                );
                """
            )
            conn.commit()
            conn.close()

            text_db, from_cat_db = resolve_catalog_dialogue(ref, catalog_db_path=db_path)
            self.assertTrue(from_cat_db)
            self.assertIn("Dragon-type Pokémon", text_db)
            for page in text_db.replace("[SCROLL]", "\n").split("[PAGE]"):
                for line in page.split("\n"):
                    self.assertLessEqual(len(line), 34)

            bad_ref = CatalogDialogueRef("missing_row", "base_heartgold", 999, 99, "Fallback.")
            with self.assertRaises(ValueError):
                resolve_catalog_dialogue(bad_ref, catalog_db_path=db_path)

    def test_patch_johto_world_building_gates_on_act3_and_covers_all_target_zones(self):
        vol2_scripts, vol2_texts = _make_synthetic_world_building_banks()
        orig_entries = {
            scr_id: script_entries(vol2_scripts[scr_id])
            for scr_id in {s.scr_id for s in JOHTO_WORLD_BUILDING_SPECS}
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            missing_db = Path(tmpdir) / "no_catalog.sqlite"
            report = patch_johto_world_building(vol2_scripts, vol2_texts, catalog_db_path=missing_db)

        self.assertEqual(report["hooks_patched"], len(JOHTO_WORLD_BUILDING_SPECS))
        self.assertEqual(report["catalog_loaded"], 0)
        self.assertEqual(report["fallback_used"], len(JOHTO_CATALOG_DIALOGUE_REFS))
        self.assertEqual(report["original_used"], len(JOHTO_WORLD_DIALOGUE_TEXTS))
        self.assertEqual(
            set(report["zones_enriched"]),
            {1024, 1038, 1040, 1051, 1053, 1055, 1079, 1123, 1145, 1155, 1190},
        )
        for scr_id, orig_tbl in orig_entries.items():
            self.assertEqual(script_entries(vol2_scripts[scr_id]), orig_tbl)

        for hook in report["hooks"]:
            scr = vol2_scripts[hook["script_id"]]
            pc = entry_offset(scr, hook["entry_num"] - 1)
            # Pre-Act III (stage < 3) falls back cleanly without showing Act III message
            act2 = _run_mini_vm(scr, pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT2})
            self.assertEqual(act2["shown_msgs"], [], f"{hook['key']} leaked into Act II")
            # Act III (stage >= 3) displays the appended message cleanly
            act3 = _run_mini_vm(scr, pc, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
            self.assertEqual(act3["shown_msgs"], [hook["msg_id"]], f"{hook['key']} did not fire in Act III")
            decoded = decode_gen5_text(vol2_texts[hook["text_bank"]])
            expected_plain = hook["resolved_text"].replace("[PAGE]", "").replace("[SCROLL]", "").replace("\n", " ")
            self.assertEqual(decoded[hook["msg_id"]], expected_plain)


class TestFullApplyUnwrittenStoryScripts(unittest.TestCase):
    def test_unified_entry_point_patches_all_surfaces_cleanly(self):
        vol2_scripts = [b""] * 1800
        vol2_texts = [b""] * 950
        vol2_entities = [b""] * 850
        bw1_scripts = [b""] * 900
        bw1_texts = [b""] * 500

        from tools.unwritten.story_finale import (
            BEDROOM_SCR, BEDROOM_TXT, BEDROOM_INIT,
            ASPERTIA_EPILOGUE_PENDING, EPILOGUE_PENDING, NUVEMA_HOME_INIT, NUVEMA_HOME_SCR, NUVEMA_HOME_TXT,
        )

        bw1_scripts[NUVEMA_HOME_SCR] = _make_script(16, [8], {8: struct.pack("<H", OP_HALT)})
        bw1_scripts[NUVEMA_HOME_INIT] = bytes.fromhex("01000800000004000500000000008540000001008540020004000000")
        bw1_scripts[BEDROOM_SCR] = _make_script(16, [8], {8: struct.pack("<H", OP_HALT)})
        bw1_scripts[BEDROOM_INIT] = bytes.fromhex("01000200000000008140000005000000")
        bw1_texts[BEDROOM_TXT] = _make_text_bank(["Bedroom"])
        bw1_texts[NUVEMA_HOME_TXT] = _make_text_bank(["Kitchen"])
        vol2_scripts[ASPERTIA_HOUSE_SCR + 1] = bytes.fromhex("020001000000040002000000030012000000000000000000")
        vol2_entities[ASPERTIA_HOUSE_ENT] = _make_entity([0, 1], trailer=vol2_scripts[ASPERTIA_HOUSE_SCR + 1])
        bw1_scripts[BW1_ACCUMULA_SCR], bw1_scripts[BW1_ACCUMULA_INIT_SCR], bw1_texts[BW1_ACCUMULA_TXT] = (
            _make_synthetic_accumula()
        )
        bw1_texts[BW1_NIMBASA_FERRIS_TXT] = _make_text_bank([f"Nimbasa {i}" for i in range(15)])
        bw1_texts[BW1_MISTRALTON_TXT] = _make_text_bank([f"Mistralton {i}" for i in range(30)])
        vol2_texts[BW2_ASPERTIA_GYM_TXT] = _make_text_bank([f"Gym {i}" for i in range(24)])
        vol2_texts[BW2_ROUTE4_TXT] = _make_text_bank([f"Route4 {i}" for i in range(20)])
        vol2_texts[BW2_ROUTE4_W2_TXT] = _make_text_bank([f"Route4W2 {i}" for i in range(20)])

        vol2_scripts[ASPERTIA_HOUSE_SCR], vol2_texts[ASPERTIA_HOUSE_TXT] = _make_synthetic_aspertia_house()
        vol2_scripts[ASPERTIA_CITY_SCR], vol2_texts[ASPERTIA_CITY_TXT] = _make_synthetic_aspertia_city()
        vol2_scripts[CASTELIA_PIER_SCR] = _make_synthetic_castelia()
        (
            vol2_scripts[ILEX_FOREST_SCR],
            vol2_texts[ILEX_FOREST_TXT],
            vol2_entities[ILEX_FOREST_ENT],
        ) = _make_synthetic_ilex()

        vol2_scripts[OLIVINE_HARBOR_SCR], vol2_texts[OLIVINE_HARBOR_TXT] = _make_synthetic_olivine()
        (
            vol2_scripts[ECRUTEAK_CITY_SCR],
            vol2_texts[ECRUTEAK_CITY_TXT],
            vol2_scripts[BURNED_TOWER_1F_SCR],
            vol2_texts[BURNED_TOWER_1F_TXT],
        ) = _make_synthetic_ecruteak_and_bt()
        vol2_texts[RADIO_TOWER_6F_TXT] = _make_text_bank([f"Radio {i}" for i in range(12)])
        (
            vol2_scripts[DRAGONS_DEN_SCR],
            vol2_texts[DRAGONS_DEN_TXT],
            vol2_entities[DRAGONS_DEN_ENT],
        ) = _make_synthetic_dragons_den()

        world_by_scr: dict[int, list] = {}
        for wb_spec in JOHTO_WORLD_BUILDING_SPECS:
            world_by_scr.setdefault(wb_spec.scr_id, []).append(wb_spec)
            if not vol2_texts[wb_spec.txt_id]:
                vol2_texts[wb_spec.txt_id] = _make_text_bank([f"World {wb_spec.txt_id}-{i}" for i in range(10)])

        cleanup_scr_ids = {spec.scr_id for spec in JOHTO_CLEANUP_SPECS}
        for bank, lines in JOHTO_REWORDED_LINES.items():
            count = max(_text_entry_count(vol2_texts[bank]) if vol2_texts[bank] else 0, max(lines) + 1)
            vol2_texts[bank] = _make_text_bank([f"Base BB2 {bank}-{i}" for i in range(count)])
        # Scripts that later story patches hook, so their entry bytes are fixed.
        clue_prefixes = {
            ECRUTEAK_CITY_SCR: {15: "2e00a60047057400"},
            DRAGONS_DEN_SCR: {7: "2e00760211000000", 10: "2300e03f190088510000"},
        }
        for spec in JOHTO_CLEANUP_SPECS:
            clues = clue_prefixes.get(spec.scr_id, {})
            wb_entries = [s.entry_num for s in world_by_scr.get(spec.scr_id, ())]
            max_entry = max(
                list(spec.halt_entries) + wb_entries + list(clues) + [e for e, _ in spec.entry_preludes], default=1
            )
            max_off = max(
                [0x100 + max_entry * 0x10]
                + [at + len(bytes.fromhex(hx)) + 16 for at, hx, _ in spec.jump_patches]
                + [tgt + 16 for _, _, tgt in spec.jump_patches]
                + [at + len(bytes.fromhex(hx)) + 16 for at, hx in spec.halt_offsets]
                + [max(at, resume) + 16 for at, _, _, resume in spec.detours]
            )
            base = max_off + 0x20
            entries = [base + i * 16 for i in range(max_entry)]
            patches: dict[int, bytes] = {
                entries[e - 1]: bytes.fromhex(hx) + struct.pack("<H", OP_HALT) for e, hx in clues.items()
            }
            for at, hx, _, _ in spec.detours:
                patches[at] = bytes.fromhex(hx)
            for at, hx, _ in spec.jump_patches:
                patches[at] = bytes.fromhex(hx)
            for at, hx in spec.halt_offsets:
                patches[at] = bytes.fromhex(hx)
            for wb_spec in world_by_scr.get(spec.scr_id, ()):
                patches[entries[wb_spec.entry_num - 1]] = (
                    bytes.fromhex(wb_spec.expected_prefix_hex) + struct.pack("<H", OP_HALT)
                )
            vol2_scripts[spec.scr_id] = _make_script(base + max_entry * 16 + 0x20, entries, patches)

            if spec.ent_id is not None:
                if spec.ent_id == RADIO_TOWER_6F_ENT:
                    uids = list(spec.remove_npc_uids)
                else:
                    max_uid = max(spec.remove_npc_uids, default=0)
                    keep_uid = 3 if spec.ent_id == BELL_TOWER_SUMMIT_ENT else (max_uid + 10)
                    uids = sorted(set(spec.remove_npc_uids) | {uid for uid, _, _ in spec.move_npcs} | {keep_uid})
                if spec.ent_id == DRAGONS_DEN_ENT:
                    uids = list(range(10))
                trg_cnt = (max(spec.remove_trigger_indices) + 1) if spec.remove_trigger_indices else 0
                vol2_entities[spec.ent_id] = _make_entity(uids, trigger_count=trg_cnt)

        for scr_id, wb_specs in world_by_scr.items():
            if scr_id in cleanup_scr_ids:
                continue
            max_entry = max(s.entry_num for s in wb_specs)
            base = max_entry * 4 + 16
            entries = [base + i * 16 for i in range(max_entry)]
            patches = {
                entries[s.entry_num - 1]: bytes.fromhex(s.expected_prefix_hex) + struct.pack("<H", OP_HALT)
                for s in wb_specs
            }
            vol2_scripts[scr_id] = _make_script(base + max_entry * 16 + 16, entries, patches)

        summary = apply_unwritten_story_scripts(vol2_scripts, vol2_texts, vol2_entities, bw1_scripts, bw1_texts)
        room = bw1_scripts[NUVEMA_HOME_SCR]
        entry = len(script_entries(room))
        self.assertEqual(struct.unpack_from("<HI3H", bw1_scripts[NUVEMA_HOME_INIT]), (1, 14, 2, entry - 1, 0))
        visit = _run_mini_vm(room, entry_offset(room, entry - 2), works={0x4085: 99}, flags={0x02E0: 1})
        self.assertEqual((visit["works"][0x4085], visit["flags"][0x02E0]), (2, 0))
        self.assertEqual(struct.unpack_from("<3H", bw1_scripts[NUVEMA_HOME_INIT], 20),
                         (EPILOGUE_PENDING, 2, entry))
        bedroom = bw1_scripts[BEDROOM_SCR]
        gift_entry = len(script_entries(bedroom))
        self.assertEqual(struct.unpack_from("<3H", bw1_scripts[BEDROOM_INIT], 8), (EPILOGUE_PENDING, 3, gift_entry))
        result = _run_mini_vm(bedroom, entry_offset(bedroom, gift_entry - 1),
                              works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_TRUE_ENDING})
        self.assertEqual(result["added_pokemon"], [(251, 0, 5)])
        self.assertEqual(result["flags"][0x3EB1], 1)
        self.assertEqual(result["works"][EPILOGUE_PENDING], 0)
        self.assertEqual(struct.unpack_from("<3H", room, entry_offset(room, entry - 1)),
                         (OP_WORK_SET_CONST, EPILOGUE_PENDING, 0))
        aspertia = vol2_scripts[ASPERTIA_HOUSE_SCR]
        self.assertIn(struct.pack("<4H", ASPERTIA_EPILOGUE_PENDING, 4, len(script_entries(aspertia)), 0),
                      vol2_scripts[ASPERTIA_HOUSE_SCR + 1])
        self.assertEqual(summary["foreshadowing"]["beats_patched"], 5)
        self.assertEqual(summary["johto_cleanup"]["zones_patched"], len(JOHTO_CLEANUP_SPECS))
        self.assertGreater(summary["johto_cleanup"]["total_removed_npcs"], 80)
        self.assertEqual(summary["johto_world_building"]["hooks_patched"], len(JOHTO_WORLD_BUILDING_SPECS))

        # Nobody stands on (139, 56), the only tile in front of Pryce's Gym door
        mahogany = parse_entity_table(vol2_entities[664])
        self.assertNotIn((139, 56), {struct.unpack_from("<2H", n, 28) for n in mahogany["npcs"]})

        # Radio Tower 6F: zero Flare actors 0..8, Colress uid=9 + N uid=10 added, remaining Flare entries halted
        rt6 = parse_entity_table(vol2_entities[RADIO_TOWER_6F_ENT])
        self.assertEqual(
            {struct.unpack_from("<H", n, 0)[0] for n in rt6["npcs"]},
            {RADIO_TOWER_COLRESS_UID, RADIO_TOWER_N_UID},
        )
        for h in (5, 6, 7, 9, 10, 11):
            self.assertEqual(
                struct.unpack_from("<H", vol2_scripts[RADIO_TOWER_6F_SCR], entry_offset(vol2_scripts[RADIO_TOWER_6F_SCR], h - 1))[0],
                OP_HALT,
            )

        # Dragon's Den: Hilbert uid=10 + N uid=11 added
        dd = parse_entity_table(vol2_entities[DRAGONS_DEN_ENT])
        dd_uids = {struct.unpack_from("<H", n, 0)[0] for n in dd["npcs"]}
        self.assertIn(DRAGONS_DEN_HILBERT_UID, dd_uids)
        self.assertIn(DRAGONS_DEN_N_UID, dd_uids)

        # Bell Tower Summit: Ho-Oh uid=3 preserved, duplicate Hilbert/Hilda removed
        bell = parse_entity_table(vol2_entities[BELL_TOWER_SUMMIT_ENT])
        self.assertEqual({struct.unpack_from("<H", n, 0)[0] for n in bell["npcs"]}, {3})
        self.assertEqual(len(bell["triggers"]), 0)
        res_bell = _run_mini_vm(vol2_scripts[BELL_TOWER_SUMMIT_SCR], 0x0945, stop_pcs={0x0994})
        self.assertEqual(res_bell["pc"], 0x0994)
        res_hooh = _run_mini_vm(vol2_scripts[BELL_TOWER_SUMMIT_SCR], 0x0998, stop_pcs={0x09A5})
        self.assertEqual(res_hooh["pc"], 0x09A5)


if __name__ == "__main__":
    unittest.main()
