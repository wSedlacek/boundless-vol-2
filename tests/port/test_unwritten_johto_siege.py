"""Unit and real-ROM composition tests for Act III Johto Siege, Boat & Epilogue patches."""
from __future__ import annotations

import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from research.scripts.ingest_nds_roms import decode_gen5_text  # noqa: E402
from tools.unwritten.base_lib import patch_gen5_dialogue_table  # noqa: E402
from tools.unwritten import story_scripts  # noqa: E402
from tools.unwritten.field_events import entry_offset, script_entries  # noqa: E402
from tools.unwritten.story_johto_siege import (  # noqa: E402
    ALL_SIEGE_DIALOGUE_STRINGS,
    ALL_SIEGE_FLAGS,
    AZALEA_TOWN_SCR,
    AZALEA_TOWN_TXT,
    BLACKTHORN_CITY_ENT,
    BLACKTHORN_CITY_SCR,
    BLACKTHORN_CITY_TXT,
    BLACKTHORN_PATROL_UID,
    BLACKTHORN_PROTON_UID,
    CIANWOOD_BOAT_UID,
    CIANWOOD_CITY_ENT,
    CIANWOOD_CITY_SCR,
    CIANWOOD_CITY_TXT,
    CIANWOOD_LANDING,
    FLAG_BLACKTHORN_DEN_GRUNT,
    FLAG_HIDE_SPROUT_SILVER,
    GIOVANNI_OW_TEX_ID,
    ILEX_GIOVANNI_UID,
    ILEX_SENTRY1_UID,
    ILEX_SENTRY2_UID,
    ILEX_SIEGE_HILBERT_UID,
    ILEX_CELEBI_UID,
    ILEX_SIEGE_COLRESS_UID,
    ILEX_SIEGE_N_UID,
    ILEX_SILVER_SCOUT_UID,
    ILEX_SILVER_SIEGE_UID,
    ILEX_WEAVILE_UID,
    OBJ_CELEBI,
    OBJ_WEAVILE,
    KURT_HOUSE_SCR,
    KURT_HOUSE_TXT,
    MAHOGANY_TOWN_ENT,
    MAHOGANY_TOWN_SCR,
    MAHOGANY_TOWN_TXT,
    OBJ_GIOVANNI,
    OBJ_PROTON,
    OBJ_ROCKET_GRUNT,
    OBJ_SAILOR,
    OBJ_SILVER,
    OLIVINE_CITY_BOAT_UID,
    OLIVINE_CITY_ENT,
    OLIVINE_CITY_LANDING,
    OLIVINE_CITY_SCR,
    OLIVINE_CITY_TXT,
    OLIVINE_HARBOR_BOAT_UID,
    OLIVINE_HARBOR_ENT,
    OP_BATTLE_IS_VICTORY,
    OP_CALL_TRAINER_LOSE,
    OP_MAP_CHANGE_CORE,
    OP_MAP_CHANGE_WARP,
    OP_TRAINER_BATTLE,
    OP_TRAINER_BATTLE_END,
    SILVER_SPROUT_POST_TEXT,
    SILVER_SPROUT_PRE_TEXT,
    SPROUT_TOWER_3F_SCR,
    SPROUT_TOWER_3F_TXT,
    TRAINER_BLACKTHORN_GRUNT,
    TRAINER_GIOVANNI_ILEX,
    TRAINER_ILEX_SENTRY_1,
    TRAINER_ILEX_SENTRY_2,
    TRAINER_MAHOGANY_GRUNT_1,
    TRAINER_MAHOGANY_GRUNT_2,
    TRAINER_PROTON,
    TRAINER_SILVER_1,
    TRAINER_SILVER_2,
    TRAINER_SILVER_ILEX,
    UNWRITTEN_FLAG_BLACKTHORN_PATROL_DONE,
    UNWRITTEN_FLAG_BLACKTHORN_PROTON_DONE,
    UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS,
    UNWRITTEN_FLAG_HIDE_ILEX_SIEGE,
    UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS,
    UNWRITTEN_FLAG_ILEX_CELEBI_SEEN,
    UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED,
    UNWRITTEN_FLAG_KURT_LORE_HEARD,
    UNWRITTEN_FLAG_MAHOGANY_GRUNT1_DONE,
    UNWRITTEN_FLAG_MAHOGANY_GRUNT2_DONE,
    UNWRITTEN_FLAG_SILVER_SPROUT_DONE,
    WORK_SPROUT_SILVER_SCENE,
    ZONE_CIANWOOD_CITY,
    ZONE_OLIVINE_CITY,
    apply_johto_siege_and_epilogue_patches,
    patch_giovanni_ow_sprite,
    validate_all_siege_dialogue,
)
from tools.unwritten.story_scripts import (  # noqa: E402
    ILEX_FOREST_ENT,
    ILEX_FOREST_SCR,
    ILEX_FOREST_TXT,
    UNWRITTEN_FLAG_HIDE_ILEX_HILBERT,
    UNWRITTEN_FLAG_HIDE_ILEX_N,
    MOV_END,
    OLIVINE_HARBOR_SCR,
    OLIVINE_HARBOR_TXT,
    OP_ACTOR_ADD,
    OP_ACTOR_CMD_EXEC,
    OP_ACTOR_CMD_WAIT,
    OP_ACTOR_DELETE,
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
    OP_NOP,
    OP_PARENT_ACTOR_MSG,
    OP_PLAYER_GET_DIR,
    OP_RETURN,
    OP_SE_PLAY,
    OP_SYSTEM_MSG,
    OP_SYSTEM_MSG_CLOSE,
    OP_WORK_CMP_CONST,
    OP_WORK_SET_CONST,
    OP_YES_NO,
    STAGE_ACT2,
    STAGE_ACT3_HILBERT_FOUND,
    STAGE_ACT3_JOHTO,
    STAGE_TRUE_ENDING,
    UNWRITTEN_WORK_CAMPAIGN_STAGE,
    apply_unwritten_story_scripts,
    build_entity_table,
    parse_entity_table,
)
from tools.workspace import search_roots  # noqa: E402

VOICELESS_ACK_RE = re.compile(
    r"\b("
    r"silent|silence|quiet|quietly|mute|wordless|speechless|"
    r"without a word|without speaking|doesn't talk|doesn't speak|"
    r"never talks|never speaks|says nothing|said nothing|"
    r"not much of a talker|cat got your tongue|won't say a word"
    r")\b",
    re.IGNORECASE,
)


def _make_text_bank(strings: list[str]) -> bytes:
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


_CMP_LUT = (
    (1, 0, 0),  # 0: <
    (0, 1, 0),  # 1: ==
    (0, 0, 1),  # 2: >
    (1, 1, 0),  # 3: <=
    (0, 1, 1),  # 4: >=
    (1, 0, 1),  # 5: !=
)


SIEGE_WORKS = {
    UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO,
    story_scripts.UNWRITTEN_WORK_ACT3_CHAPTER: story_scripts.CHAPTER_SIEGE,
}
RETURN1_WORKS = {
    UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_HILBERT_FOUND,
    story_scripts.UNWRITTEN_WORK_ACT3_CHAPTER: story_scripts.CHAPTER_SHRINE_LIT,
}


def _run_siege_vm(
    script: bytes,
    start_pc: int,
    *,
    works: dict[int, int] | None = None,
    flags: dict[int, int] | None = None,
    yes_no_choice: int = 0,
    battle_outcomes: list[int] | None = None,
    stop_pcs: set[int] | None = None,
    max_steps: int = 500,
) -> dict:
    """Execute Gen 5 field-script VM bytecode including trainer battles & map changes."""
    pc = start_pc
    works = dict(works or {})
    flags = dict(flags or {})
    stop_pcs = set(stop_pcs or ())
    outcomes = list(battle_outcomes) if battle_outcomes is not None else []
    outcome_idx = 0
    last_battle_win = 1
    call_stack: list[int] = []
    cmp_res = 1
    shown_events: list[tuple[str, int, int | None]] = []
    battles: list[int] = []
    battle_ends = 0
    lost_called = False
    map_changes: list[tuple[int, int, int, int, int]] = []
    spawned_actors: list[tuple[int, int, int, int, int, int]] = []
    deleted_actors: list[int] = []
    movements: list[tuple[int, list[tuple[int, int]]]] = []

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
        ):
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
            if _CMP_LUT[cond][cmp_res]:
                pc += rel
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
            lhs = works.get(var, 0)
            cmp_res = 0 if lhs < val else (1 if lhs == val else 2)
        elif op == OP_WORK_SET_CONST:
            var, val = struct.unpack_from("<HH", script, pc)
            pc += 4
            works[var] = val
        elif op == OP_SYSTEM_MSG:
            msg, _pos = struct.unpack_from("<HH", script, pc)
            pc += 4
            shown_events.append(("system", msg, None))
        elif op == OP_ACTOR_MSG:
            _file, msg, act, _pos, _fr = struct.unpack_from("<5H", script, pc)
            pc += 10
            shown_events.append(("actor", msg, act))
        elif op == OP_PARENT_ACTOR_MSG:
            _file, msg, _act, _pos, _fr = struct.unpack_from("<5H", script, pc)
            pc += 10
            shown_events.append(("parent_actor", msg, None))
        elif op == OP_YES_NO:
            dst = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            works[dst] = yes_no_choice
        elif op == OP_SE_PLAY:
            pc += 2
        elif op == OP_PLAYER_GET_DIR:
            dst = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            works[dst] = 0
        elif op == OP_ACTOR_NEW:
            ax, az, adir, auid, aobj, amove = struct.unpack_from("<6H", script, pc)
            pc += 12
            spawned_actors.append((ax, az, adir, auid, aobj, amove))
        elif op == OP_ACTOR_ADD:
            pc += 2
        elif op == OP_ACTOR_DELETE:
            auid = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            deleted_actors.append(auid)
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
        elif op == OP_TRAINER_BATTLE:
            tr1, _tr2, _fl = struct.unpack_from("<HHH", script, pc)
            pc += 6
            battles.append(tr1)
            if outcome_idx < len(outcomes):
                last_battle_win = outcomes[outcome_idx]
                outcome_idx += 1
            else:
                last_battle_win = 1
        elif op == OP_BATTLE_IS_VICTORY:
            dst = struct.unpack_from("<H", script, pc)[0]
            pc += 2
            works[dst] = last_battle_win
        elif op == OP_TRAINER_BATTLE_END:
            battle_ends += 1
        elif op == OP_CALL_TRAINER_LOSE:
            lost_called = True
            break
        elif op == OP_MAP_CHANGE_CORE:
            zid, mx, my, mz, mdir = struct.unpack_from("<5H", script, pc)
            pc += 10
            map_changes.append((zid, mx, my, mz, mdir))
        elif op == OP_MAP_CHANGE_WARP:
            zid, mx, mz, mdir = struct.unpack_from("<4H", script, pc)
            pc += 8
            map_changes.append((zid, mx, 0, mz, mdir))
        else:
            from tools.story.cinematic_director import _OP_SIZES as _CIN_OP_SIZES

            if op in _CIN_OP_SIZES:
                pc += _CIN_OP_SIZES[op] - 2
            else:
                raise AssertionError(f"Unhandled VM opcode 0x{op:04X} at pc=0x{pc - 2:04X}")
    else:
        raise AssertionError("Mini-VM exceeded max_steps without halting")

    return {
        "pc": pc,
        "works": works,
        "flags": flags,
        "shown_events": shown_events,
        "battles": battles,
        "battle_ends": battle_ends,
        "lost_called": lost_called,
        "map_changes": map_changes,
        "spawned_actors": spawned_actors,
        "deleted_actors": deleted_actors,
        "movements": movements,
    }


def _build_mock_narcs() -> tuple[list[bytes], list[bytes], list[bytes]]:
    """Create minimal synthetic Vol. II NARC lists covering every zone touched by Johto siege patches."""
    max_scr = max(
        OLIVINE_HARBOR_SCR,
        OLIVINE_CITY_SCR,
        CIANWOOD_CITY_SCR,
        SPROUT_TOWER_3F_SCR,
        KURT_HOUSE_SCR,
        AZALEA_TOWN_SCR,
        MAHOGANY_TOWN_SCR,
        BLACKTHORN_CITY_SCR,
        ILEX_FOREST_SCR,
    ) + 1
    max_txt = max(
        OLIVINE_HARBOR_TXT,
        OLIVINE_CITY_TXT,
        CIANWOOD_CITY_TXT,
        SPROUT_TOWER_3F_TXT,
        KURT_HOUSE_TXT,
        AZALEA_TOWN_TXT,
        MAHOGANY_TOWN_TXT,
        BLACKTHORN_CITY_TXT,
        ILEX_FOREST_TXT,
    ) + 1
    max_ent = max(
        OLIVINE_HARBOR_ENT,
        OLIVINE_CITY_ENT,
        CIANWOOD_CITY_ENT,
        MAHOGANY_TOWN_ENT,
        BLACKTHORN_CITY_ENT,
        ILEX_FOREST_ENT,
    ) + 1

    scripts = [b""] * max_scr
    texts = [b""] * max_txt
    entities = [b""] * max_ent

    def make_stub_script(n_entries: int) -> bytes:
        base = n_entries * 4 + 4
        offs = [base + i * 4 for i in range(n_entries)]
        patches = {off: struct.pack("<HH", OP_NOP, OP_HALT) for off in offs}
        return _make_script(base + n_entries * 4 + 4, offs, patches)

    for sid, cnt in (
        (OLIVINE_HARBOR_SCR, 8),
        (OLIVINE_CITY_SCR, 23),
        (CIANWOOD_CITY_SCR, 29),
        (SPROUT_TOWER_3F_SCR, 6),
        (KURT_HOUSE_SCR, 5),
        (AZALEA_TOWN_SCR, 19),
        (MAHOGANY_TOWN_SCR, 9),
        (BLACKTHORN_CITY_SCR, 18),
        (ILEX_FOREST_SCR, 40),
    ):
        scripts[sid] = make_stub_script(cnt)

    for tid in (
        OLIVINE_HARBOR_TXT,
        OLIVINE_CITY_TXT,
        CIANWOOD_CITY_TXT,
        SPROUT_TOWER_3F_TXT,
        KURT_HOUSE_TXT,
        AZALEA_TOWN_TXT,
        MAHOGANY_TOWN_TXT,
        BLACKTHORN_CITY_TXT,
        ILEX_FOREST_TXT,
    ):
        texts[tid] = _make_text_bank([f"vanilla_{i}" for i in range(30)])

    entities[OLIVINE_HARBOR_ENT] = _make_entity([0, 1, 2, 3])
    entities[OLIVINE_CITY_ENT] = _make_entity(list(range(11)))
    entities[CIANWOOD_CITY_ENT] = _make_entity(list(range(8)))
    entities[MAHOGANY_TOWN_ENT] = _make_entity([0, 1, 2, 3], trigger_count=1)
    entities[BLACKTHORN_CITY_ENT] = _make_entity(list(range(10)))
    entities[ILEX_FOREST_ENT] = _make_entity([0, 1, 2, 3, 26, 27, 28], trigger_count=9)
    return scripts, texts, entities


def _locate_real_roms() -> tuple[Path, Path] | None:
    vol2 = None
    bw1 = None
    for root in search_roots(ROOT):
        if vol2 is None:
            for rel in ("build/nds/unwritten_base.nds", "roms/boundless_black2.nds", "roms/boundless_black2_enhanced.nds"):
                p = root / rel
                if p.is_file():
                    vol2 = p
                    break
        if bw1 is None:
            for rel in ("roms/Pokémon Black (USA, Europe).nds", "roms/Pokemon Black (USA, Europe).nds", "roms/black.nds"):
                p = root / rel
                if p.is_file():
                    bw1 = p
                    break
    if vol2 is not None and bw1 is not None:
        return vol2, bw1
    return None


class TestUnwrittenJohtoSiegeDialogueAndFlags(unittest.TestCase):
    def test_all_dialogue_lines_fit_34_char_budget_and_scroll_format(self) -> None:
        validate_all_siege_dialogue()
        for name, text in ALL_SIEGE_DIALOGUE_STRINGS:
            for page_idx, page in enumerate(text.split("[PAGE]")):
                self.assertLessEqual(
                    page.count("\n"),
                    1,
                    f"{name} page {page_idx} has >1 newline (use [SCROLL] for line 3+): {page!r}",
                )
                for line in page.replace("[SCROLL]", "\n").split("\n"):
                    self.assertLessEqual(
                        len(line),
                        34,
                        f"{name} line exceeds 34 chars ({len(line)}): {line!r}",
                    )

    def test_zero_voiceless_acknowledgment_or_forbidden_tropes(self) -> None:
        for name, text in ALL_SIEGE_DIALOGUE_STRINGS:
            m = VOICELESS_ACK_RE.search(text)
            self.assertIsNone(m, f"{name} contains forbidden voiceless acknowledgment {(m.group(0) if m else '')!r}")
            low = text.lower()
            self.assertNotIn("neo plasma", low, f"{name} must not put Neo Plasma in Johto")
            self.assertNotIn("dead", low, f"{name} must keep earnest non-grimdark tone")
        # N must NOT appear in Sprout Tower Silver Clash #1
        for text in (SILVER_SPROUT_PRE_TEXT, SILVER_SPROUT_POST_TEXT):
            self.assertNotIn("N:", text)
            self.assertNotIn("leash", text.lower())

    def test_zero_flag_collisions_with_story_scripts(self) -> None:
        # All siege flags must be unique and inside 0x3E30..0x3E3F
        vals = list(ALL_SIEGE_FLAGS.values())
        self.assertEqual(len(vals), len(set(vals)), "Duplicate flag value inside ALL_SIEGE_FLAGS")
        for name, val in ALL_SIEGE_FLAGS.items():
            self.assertTrue(0x3E30 <= val <= 0x3E4F, f"{name}=0x{val:04X} outside reserved 0x3E30..0x3E4F")

        # Collect every flag constant defined in story_scripts.py
        ss_flags: dict[str, int] = {}
        for attr in dir(story_scripts):
            if "FLAG" in attr and isinstance(getattr(story_scripts, attr), int):
                ss_flags[attr] = getattr(story_scripts, attr)
        overlap = set(vals) & set(ss_flags.values())
        self.assertFalse(overlap, f"Flag collision with story_scripts.py: {[hex(x) for x in sorted(overlap)]}")


class TestUnwrittenJohtoSiegeMockVM(unittest.TestCase):
    def setUp(self) -> None:
        self.scripts, self.texts, self.entities = _build_mock_narcs()
        self.report = apply_johto_siege_and_epilogue_patches(self.scripts, self.texts, self.entities)

    def test_olivine_cianwood_boat_round_trip(self) -> None:
        boat = self.report["olivine_cianwood_boat"]

        # Olivine Harbor sailor -> Cianwood
        h_scr = self.scripts[OLIVINE_HARBOR_SCR]
        h_off = entry_offset(h_scr, boat["olivine_harbor"]["entry_num"] - 1)
        res_yes = _run_siege_vm(h_scr, h_off, yes_no_choice=0)
        self.assertEqual(res_yes["map_changes"], [(ZONE_CIANWOOD_CITY, *CIANWOOD_LANDING)])
        res_no = _run_siege_vm(h_scr, h_off, yes_no_choice=1)
        self.assertEqual(res_no["map_changes"], [])

        # Olivine City sailor -> Cianwood
        o_scr = self.scripts[OLIVINE_CITY_SCR]
        o_off = entry_offset(o_scr, boat["olivine_city"]["entry_num"] - 1)
        res_o = _run_siege_vm(o_scr, o_off, yes_no_choice=0)
        self.assertEqual(res_o["map_changes"], [(ZONE_CIANWOOD_CITY, *CIANWOOD_LANDING)])

        # Cianwood City sailor -> Olivine City
        c_scr = self.scripts[CIANWOOD_CITY_SCR]
        c_off = entry_offset(c_scr, boat["cianwood_city"]["entry_num"] - 1)
        res_c = _run_siege_vm(c_scr, c_off, yes_no_choice=0)
        self.assertEqual(res_c["map_changes"], [(ZONE_OLIVINE_CITY, *OLIVINE_CITY_LANDING)])

        # Verify Sailor NPCs present with OBJ_SAILOR and valid entity tables
        for ent_id, uid in (
            (OLIVINE_HARBOR_ENT, OLIVINE_HARBOR_BOAT_UID),
            (OLIVINE_CITY_ENT, OLIVINE_CITY_BOAT_UID),
            (CIANWOOD_CITY_ENT, CIANWOOD_BOAT_UID),
        ):
            parsed = parse_entity_table(self.entities[ent_id])
            by_uid = {struct.unpack_from("<H", r, 0)[0]: struct.unpack_from("<H", r, 2)[0] for r in parsed["npcs"]}
            self.assertEqual(by_uid[uid], OBJ_SAILOR)

    def test_sprout_silver_kurt_and_ilex_celebi_path(self) -> None:
        # 1. Sprout Tower 3F Silver Clash #1 (Stage 3)
        sp_scr = self.scripts[SPROUT_TOWER_3F_SCR]
        sp_off = entry_offset(sp_scr, 3)  # entry 4
        res_win = _run_siege_vm(sp_scr, sp_off, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(res_win["battles"], [TRAINER_SILVER_1])
        self.assertEqual(res_win["flags"].get(UNWRITTEN_FLAG_SILVER_SPROUT_DONE), 1)
        self.assertEqual(res_win["flags"].get(FLAG_HIDE_SPROUT_SILVER), 1)
        self.assertEqual(res_win["works"].get(WORK_SPROUT_SILVER_SCENE), 1)

        # Losing calls trainer lose without setting done flag
        res_lose = _run_siege_vm(
            sp_scr,
            sp_off,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            battle_outcomes=[0],
        )
        self.assertTrue(res_lose["lost_called"])
        self.assertNotIn(UNWRITTEN_FLAG_SILVER_SPROUT_DONE, res_lose["flags"])

        # 2. Kurt's House Voice of the Forest lore
        k_scr = self.scripts[KURT_HOUSE_SCR]
        k_off = entry_offset(k_scr, 0)  # entry 1
        res_k1 = _run_siege_vm(k_scr, k_off, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(res_k1["flags"].get(UNWRITTEN_FLAG_KURT_LORE_HEARD), 1)
        msgs_k = self.report["silver_and_celebi"]["kurt_house"]["appended_msgs"]
        self.assertEqual(res_k1["shown_events"], [("parent_actor", msgs_k[0], None)])

        res_k2 = _run_siege_vm(
            k_scr,
            k_off,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={UNWRITTEN_FLAG_KURT_LORE_HEARD: 1},
        )
        self.assertEqual(res_k2["shown_events"], [("parent_actor", msgs_k[1], None)])

        # 3. Ilex Forest unavoidable shrine path beat (Celebi flash + Silver after the Pokédex)
        ilex_scr = self.scripts[ILEX_FOREST_SCR]
        beat_entry = self.report["silver_and_celebi"]["ilex_shrine_path_beat"]["entry_num"]
        beat_off = entry_offset(ilex_scr, beat_entry - 1)
        res_b1 = _run_siege_vm(ilex_scr, beat_off, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(res_b1["flags"].get(UNWRITTEN_FLAG_ILEX_CELEBI_SEEN), 1)
        self.assertEqual([a[3] for a in res_b1["spawned_actors"]], [ILEX_CELEBI_UID, ILEX_SILVER_SCOUT_UID])
        self.assertEqual([a[4] for a in res_b1["spawned_actors"]], [OBJ_CELEBI, OBJ_SILVER])
        self.assertIn(ILEX_CELEBI_UID, res_b1["deleted_actors"])
        self.assertIn(ILEX_SILVER_SCOUT_UID, res_b1["deleted_actors"])
        # Narration in black box, Silver speech in white actor balloon
        self.assertEqual(res_b1["shown_events"][0][0], "system")
        self.assertEqual(res_b1["shown_events"][1][0], "actor")
        self.assertEqual(res_b1["shown_events"][1][2], ILEX_SILVER_SCOUT_UID)
        self.assertEqual(res_b1["battles"], [TRAINER_SILVER_ILEX])

        # Losing leaves Silver there for the next try
        res_lose = _run_siege_vm(
            ilex_scr, beat_off, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO}, battle_outcomes=[0]
        )
        self.assertTrue(res_lose["lost_called"])
        self.assertNotIn(UNWRITTEN_FLAG_ILEX_CELEBI_SEEN, res_lose["flags"])

        # Second crossing halts immediately with zero messages
        res_b2 = _run_siege_vm(
            ilex_scr,
            beat_off,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={UNWRITTEN_FLAG_ILEX_CELEBI_SEEN: 1},
        )
        self.assertEqual(res_b2["shown_events"], [])

    def test_occupied_mahogany_and_blackthorn(self) -> None:
        s6 = self.report["occupied_cities"]

        # Mahogany init hides Rockets before Ilex Celebi reveal (no spoilers!) and shows them after
        mah_scr = self.scripts[MAHOGANY_TOWN_SCR]
        mah_init_off = entry_offset(mah_scr, 8)  # entry 9
        r_pre = _run_siege_vm(mah_scr, mah_init_off, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT2})
        self.assertEqual(r_pre["flags"].get(UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS), 1)
        r_no_celebi = _run_siege_vm(mah_scr, mah_init_off, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(r_no_celebi["flags"].get(UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS), 1)
        r_occ = _run_siege_vm(
            mah_scr,
            mah_init_off,
            works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
            flags={UNWRITTEN_FLAG_ILEX_CELEBI_SEEN: 1},
        )
        self.assertEqual(r_occ["flags"].get(UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS), 0)
        r_lib = _run_siege_vm(
            mah_scr,
            mah_init_off,
            works=RETURN1_WORKS,
            flags={UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED: 1},
        )
        self.assertEqual(r_lib["flags"].get(UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS), 1)

        # Mahogany Grunts #1 & #2 battles
        g1_off = entry_offset(mah_scr, s6["mahogany_town"]["grunt_scripts"][0] - 1)
        g2_off = entry_offset(mah_scr, s6["mahogany_town"]["grunt_scripts"][1] - 1)
        rg1 = _run_siege_vm(mah_scr, g1_off, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(rg1["battles"], [TRAINER_MAHOGANY_GRUNT_1])
        self.assertEqual(rg1["flags"].get(UNWRITTEN_FLAG_MAHOGANY_GRUNT1_DONE), 1)
        rg2 = _run_siege_vm(mah_scr, g2_off, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(rg2["battles"], [TRAINER_MAHOGANY_GRUNT_2])
        self.assertEqual(rg2["flags"].get(UNWRITTEN_FLAG_MAHOGANY_GRUNT2_DONE), 1)

        # Blackthorn init + patrol Grunt + Proton
        bt_scr = self.scripts[BLACKTHORN_CITY_SCR]
        bt_init_off = entry_offset(bt_scr, 8)  # entry 9
        self.assertEqual(
            _run_siege_vm(bt_scr, bt_init_off, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})["flags"].get(
                UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS
            ),
            1,
        )
        self.assertEqual(
            _run_siege_vm(
                bt_scr,
                bt_init_off,
                works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
                flags={UNWRITTEN_FLAG_ILEX_CELEBI_SEEN: 1},
            )["flags"].get(UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS),
            0,
        )
        self.assertEqual(
            _run_siege_vm(
                bt_scr,
                bt_init_off,
                works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_HILBERT_FOUND},
                flags={UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED: 1},
            )["flags"].get(UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS),
            1,
        )
        pat_off = entry_offset(bt_scr, s6["blackthorn_city"]["new_scripts"][0] - 1)
        pro_off = entry_offset(bt_scr, s6["blackthorn_city"]["new_scripts"][1] - 1)
        r_pat = _run_siege_vm(bt_scr, pat_off, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(r_pat["battles"], [TRAINER_BLACKTHORN_GRUNT])
        self.assertEqual(r_pat["flags"].get(UNWRITTEN_FLAG_BLACKTHORN_PATROL_DONE), 1)
        # Beating only the street patrol grunt must NOT despawn Executive Proton!
        self.assertEqual(
            _run_siege_vm(
                bt_scr,
                bt_init_off,
                works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
                flags={UNWRITTEN_FLAG_ILEX_CELEBI_SEEN: 1, UNWRITTEN_FLAG_BLACKTHORN_PATROL_DONE: 1},
            )["flags"].get(UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS),
            0,
        )
        r_pro = _run_siege_vm(bt_scr, pro_off, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(r_pro["battles"], [TRAINER_PROTON])
        self.assertEqual(r_pro["flags"].get(UNWRITTEN_FLAG_BLACKTHORN_PROTON_DONE), 1)
        self.assertEqual(r_pro["flags"].get(FLAG_BLACKTHORN_DEN_GRUNT), 1)
        self.assertEqual(
            _run_siege_vm(
                bt_scr,
                bt_init_off,
                works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO},
                flags={UNWRITTEN_FLAG_ILEX_CELEBI_SEEN: 1, UNWRITTEN_FLAG_BLACKTHORN_PROTON_DONE: 1},
            )["flags"].get(UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS),
            1,
        )

        # Verify Proton and Grunt sprites in Blackthorn entity table
        bt_ent = parse_entity_table(self.entities[BLACKTHORN_CITY_ENT])
        bt_objs = {struct.unpack_from("<H", r, 0)[0]: struct.unpack_from("<H", r, 2)[0] for r in bt_ent["npcs"]}
        self.assertEqual(bt_objs[BLACKTHORN_PATROL_UID], OBJ_ROCKET_GRUNT)
        self.assertEqual(bt_objs[BLACKTHORN_PROTON_UID], OBJ_PROTON)

    def test_s3_08a_ilex_siege_gate_and_return1_unlock(self) -> None:
        ilex_scr = self.scripts[ILEX_FOREST_SCR]
        init28_off = entry_offset(ilex_scr, 27)  # entry 28
        shrine32_off = entry_offset(ilex_scr, 31)  # entry 32

        # Rocket, N and Hilbert are at the shrine only in the siege chapter. The real-ROM test below
        # covers the shrine's own N and Hilbert, which story_scripts.py hides.
        r_pre = _run_siege_vm(ilex_scr, init28_off, works={UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_ACT3_JOHTO})
        self.assertEqual(r_pre["flags"].get(UNWRITTEN_FLAG_HIDE_ILEX_SIEGE), 1)

        r_siege_init = _run_siege_vm(ilex_scr, init28_off, works=SIEGE_WORKS)
        self.assertEqual(r_siege_init["flags"].get(UNWRITTEN_FLAG_HIDE_ILEX_SIEGE), 0)

        r_post_init = _run_siege_vm(
            ilex_scr,
            init28_off,
            works=RETURN1_WORKS,
            flags={UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED: 1},
        )
        self.assertEqual(r_post_init["flags"].get(UNWRITTEN_FLAG_HIDE_ILEX_SIEGE), 1)
        self.assertFalse(r_post_init["flags"].get(UNWRITTEN_FLAG_HIDE_ILEX_N))
        self.assertFalse(r_post_init["flags"].get(UNWRITTEN_FLAG_HIDE_ILEX_HILBERT))

        # Talking to Shrine `scr=32` while siege uncleared forces full Siege Gate gauntlet!
        res = _run_siege_vm(ilex_scr, shrine32_off, works=SIEGE_WORKS)
        self.assertEqual(
            res["battles"],
            [TRAINER_ILEX_SENTRY_1, TRAINER_ILEX_SENTRY_2, TRAINER_SILVER_2, TRAINER_GIOVANNI_ILEX],
        )
        self.assertEqual(res["battle_ends"], 4)
        self.assertEqual(res["flags"].get(UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED), 1)
        self.assertEqual(res["flags"].get(UNWRITTEN_FLAG_HIDE_ILEX_SIEGE), 1)
        self.assertEqual(res["flags"].get(UNWRITTEN_FLAG_HIDE_MAHOGANY_ROCKETS), 1)
        self.assertEqual(res["flags"].get(UNWRITTEN_FLAG_HIDE_BLACKTHORN_ROCKETS), 1)
        self.assertEqual(res["flags"].get(story_scripts.UNWRITTEN_FLAG_HIDE_ILEX_COLRESS), 0)
        # N and Hilbert are taken: the stage stays put, Hilbert doesn't join, and the chapter moves on.
        self.assertEqual(res["works"][story_scripts.UNWRITTEN_WORK_ACT3_CHAPTER], story_scripts.CHAPTER_KIDNAPPED)
        self.assertEqual(res["works"][UNWRITTEN_WORK_CAMPAIGN_STAGE], STAGE_ACT3_JOHTO)
        self.assertNotIn(story_scripts.UNWRITTEN_WORK_STORY_ACTION, res["works"])
        # All siege rockets, Weavile, Celebi, and temporary siege allies despawn cleanly on victory
        for uid in (
            ILEX_SENTRY1_UID,
            ILEX_SENTRY2_UID,
            ILEX_SILVER_SIEGE_UID,
            ILEX_GIOVANNI_UID,
            ILEX_WEAVILE_UID,
            ILEX_SIEGE_N_UID,
            ILEX_SIEGE_HILBERT_UID,
            ILEX_SIEGE_COLRESS_UID,
        ):
            self.assertIn(uid, res["deleted_actors"])

        # Losing to Giovanni aborts cleanly without clearing siege flag
        res_lose = _run_siege_vm(
            ilex_scr,
            shrine32_off,
            works=SIEGE_WORKS,
            battle_outcomes=[1, 1, 1, 0],
        )
        self.assertTrue(res_lose["lost_called"])
        self.assertNotIn(UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED, res_lose["flags"])

        # Verify Giovanni sprite ID = 258 in Ilex entity table
        ilex_ent = parse_entity_table(self.entities[ILEX_FOREST_ENT])
        ilex_objs = {struct.unpack_from("<H", r, 0)[0]: struct.unpack_from("<H", r, 2)[0] for r in ilex_ent["npcs"]}
        self.assertEqual(ilex_objs[ILEX_GIOVANNI_UID], OBJ_GIOVANNI)
        self.assertEqual(ilex_objs[ILEX_SILVER_SIEGE_UID], OBJ_SILVER)
        self.assertEqual(ilex_objs[ILEX_WEAVILE_UID], OBJ_WEAVILE)

    def test_retired_epilogue_cleanly_retired(self) -> None:
        s11 = self.report["retired_epilogue"]
        self.assertTrue(s11["retired"])
        self.assertIsNone(s11["epilogue_script_entry"])
        self.assertEqual(s11["appended_msgs"], [])


class TestUnwrittenJohtoSiegeRealRomComposition(unittest.TestCase):
    def test_composes_cleanly_after_story_scripts_on_real_roms(self) -> None:
        roms = _locate_real_roms()
        if roms is None:
            self.skipTest("Local Vol. II + BW1 ROMs not present in workspace")

        import ndspy.narc
        import ndspy.rom

        vol2_path, bw1_path = roms
        v2 = ndspy.rom.NintendoDSRom.fromFile(str(vol2_path))
        b1 = ndspy.rom.NintendoDSRom.fromFile(str(bw1_path))

        v2_scr = list(ndspy.narc.NARC(v2.getFileByName("a/0/5/6")).files)
        v2_txt = list(ndspy.narc.NARC(v2.getFileByName("a/0/0/3")).files)
        v2_ent = list(ndspy.narc.NARC(v2.getFileByName("a/1/2/6")).files)
        b1_scr = list(ndspy.narc.NARC(b1.getFileByName("a/0/5/7")).files)
        b1_txt = list(ndspy.narc.NARC(b1.getFileByName("a/0/0/3")).files)
        b1_ent = list(ndspy.narc.NARC(b1.getFileByName("a/1/2/5")).files)

        # Step 1: Run story_scripts.py first
        story_report = apply_unwritten_story_scripts(v2_scr, v2_txt, v2_ent, b1_scr, b1_txt, b1_ent)
        self.assertIn("ilex_shrine", story_report)

        # Step 2: Compose story_johto_siege.py directly on top!
        siege_report = apply_johto_siege_and_epilogue_patches(v2_scr, v2_txt, v2_ent)

        # Verify every modified script file has valid entry pointer table & every entity table parses cleanly
        for sid in (
            OLIVINE_HARBOR_SCR,
            OLIVINE_CITY_SCR,
            CIANWOOD_CITY_SCR,
            SPROUT_TOWER_3F_SCR,
            KURT_HOUSE_SCR,
            AZALEA_TOWN_SCR,
            MAHOGANY_TOWN_SCR,
            BLACKTHORN_CITY_SCR,
            ILEX_FOREST_SCR,
        ):
            entries = script_entries(v2_scr[sid])
            self.assertGreater(len(entries), 0, f"Empty script entries in scr={sid}")

        for eid in (
            OLIVINE_HARBOR_ENT,
            OLIVINE_CITY_ENT,
            CIANWOOD_CITY_ENT,
            MAHOGANY_TOWN_ENT,
            BLACKTHORN_CITY_ENT,
            ILEX_FOREST_ENT,
        ):
            parsed = parse_entity_table(v2_ent[eid])
            uids = [struct.unpack_from("<H", r, 0)[0] for r in parsed["npcs"]]
            self.assertEqual(len(uids), len(set(uids)), f"Duplicate NPC UIDs in ent={eid}")
            # Entity trailer preserved intact
            self.assertGreaterEqual(len(parsed["trailer"]), 4)

        # Verify Ilex Shrine (`scr=1523` entry 28 & 32) composes cleanly on REAL ROM:
        # 0. Init28 hides N & Hilbert while siege is uncleared, and unhides them once cleared!
        ilex_scr = v2_scr[ILEX_FOREST_SCR]
        init28_off = entry_offset(ilex_scr, 27)
        r_real_siege_init = _run_siege_vm(ilex_scr, init28_off, works=SIEGE_WORKS)
        self.assertEqual(r_real_siege_init["flags"].get(UNWRITTEN_FLAG_HIDE_ILEX_SIEGE), 0)
        self.assertEqual(r_real_siege_init["flags"].get(UNWRITTEN_FLAG_HIDE_ILEX_N), 1)
        self.assertEqual(r_real_siege_init["flags"].get(UNWRITTEN_FLAG_HIDE_ILEX_HILBERT), 1)
        r_real_post_init = _run_siege_vm(
            ilex_scr,
            init28_off,
            works=RETURN1_WORKS,
            flags={UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED: 1},
        )
        self.assertEqual(r_real_post_init["flags"].get(UNWRITTEN_FLAG_HIDE_ILEX_SIEGE), 1)
        self.assertEqual(r_real_post_init["flags"].get(UNWRITTEN_FLAG_HIDE_ILEX_N), 0)
        self.assertEqual(r_real_post_init["flags"].get(UNWRITTEN_FLAG_HIDE_ILEX_HILBERT), 0)

        # 1. Stage 4 before siege clear -> runs full S3-08A siege gauntlet
        shrine32_off = entry_offset(ilex_scr, 31)
        res_siege = _run_siege_vm(ilex_scr, shrine32_off, works=SIEGE_WORKS)
        self.assertEqual(
            res_siege["battles"],
            [TRAINER_ILEX_SENTRY_1, TRAINER_ILEX_SENTRY_2, TRAINER_SILVER_2, TRAINER_GIOVANNI_ILEX],
        )
        self.assertEqual(res_siege["flags"].get(UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED), 1)

        # 2. Stage 4 AFTER siege clear -> falls straight through to story_scripts.py's S3-09 Return #1!
        res_r1 = _run_siege_vm(
            ilex_scr,
            shrine32_off,
            works=RETURN1_WORKS,
            flags={UNWRITTEN_FLAG_ILEX_SIEGE_CLEARED: 1},
            yes_no_choice=0,
        )
        self.assertEqual(res_r1["works"].get(story_scripts.UNWRITTEN_WORK_STORY_ACTION), story_scripts.ACTION_CELEBI_RETURN1_WARP)

        # 3. Stage 6 (True Ending) -> falls straight through to story_scripts.py's calm shrine reflection
        res_ep = _run_siege_vm(
            ilex_scr, shrine32_off, works={**RETURN1_WORKS, UNWRITTEN_WORK_CAMPAIGN_STAGE: STAGE_TRUE_ENDING},
            flags={0x3EB1: 1},  # Celebi joined on Continue.
        )
        shown_sys = [m for kind, m, _ in res_ep["shown_events"] if kind == "system"]
        self.assertEqual(len(shown_sys), 1)

        # 4. Verify all appended text banks decode cleanly via decode_gen5_text
        ilex_decoded = decode_gen5_text(v2_txt[ILEX_FOREST_TXT])
        siege_msgs = siege_report["s3_08a_ilex_siege_gate"]["appended_msgs"]
        self.assertIn("Dance Theater", ilex_decoded[siege_msgs[-1]])
        if siege_report["catalog_refs_verified"]:
            self.assertTrue(all(siege_report["catalog_refs_verified"].values()))

        # 5. Verify Giovanni's PWT BTX0 sprite (a/0/4/8[236]) patches out all 5 monochrome 'X'
        #    placeholder frames (f0..f2, f4..f5) while preserving f3 & f6..f11 byte-for-byte!
        ow_236 = ndspy.narc.NARC(v2.getFileByName("a/0/4/8")).files[GIOVANNI_OW_TEX_ID]
        patched_236 = patch_giovanni_ow_sprite(ow_236)
        self.assertEqual(len(patched_236), len(ow_236))
        tex0_off = struct.unpack_from("<I", patched_236, 16)[0]
        tex_data_off = tex0_off + struct.unpack_from("<I", patched_236, tex0_off + 20)[0]
        for idx in range(12):
            raw_orig = ow_236[tex_data_off + idx * 512 : tex_data_off + (idx + 1) * 512]
            raw_new = patched_236[tex_data_off + idx * 512 : tex_data_off + (idx + 1) * 512]
            colors = {b & 0xF for b in raw_new} | {b >> 4 for b in raw_new}
            colors.discard(0)
            self.assertGreater(len(colors), 3, f"Giovanni frame f{idx} still looks like a placeholder!")
            if idx in (3, 6, 7, 8, 9, 10, 11):
                self.assertEqual(raw_new, raw_orig, f"Giovanni existing frame f{idx} should be preserved!")


if __name__ == "__main__":
    unittest.main()
