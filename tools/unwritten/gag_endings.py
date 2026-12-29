"""Gag endings: joke answers and lost boss battles that roll the credits and reset without saving.

Each one hangs off a question or a battle the game already has. Knocking out Ho-Oh (`kanto.py`) is one more.
"""
from __future__ import annotations

import struct

from tools.unwritten.story_dialogue import load_all_scene_strings
from tools.unwritten.story_johto_siege import SiegeScriptBuilder
from tools.unwritten.story_scripts import (
    CMP_NE,
    MSGFILE_SCRIPT,
    OP_ACTOR_MSG,
    OP_JUMP,
    OP_NOP,
    OP_YES_NO,
    _align4,
    _append_texts,
    _validate_gen5_line_budget,
)

STRINGS = load_all_scene_strings()
OP_ALL_MSG_CLOSE = 0x003F
WORK_ANSWER = 0x8010
ANSWER_YES = 0

# (script file, text bank, the question asked after a first No, text key). These three used to ask forever.
REFUSALS_BW2 = (
    (856, 173, 3, "GAG_MOM_TEXT"),
    (854, 169, 28, "GAG_BIANCA_TEXT"),
)
REFUSALS_BW1 = ((792, 435, 15, "GAG_JUNIPER_TEXT"),)
ALDER = (32, 21, 51, "GAG_ALDER_TEXT")

# System bank 42 is the blackout screen. Order matches UNWRITTEN_LOSS_* in unwritten_campaign.h.
LOSS_BANK = 42
LOSS_FIRST_MSG = 4
LOSS_KEYS = (
    "GAG_LOSS_N_TEXT",
    "GAG_LOSS_GHETSIS_CASTLE_TEXT",
    "GAG_LOSS_GHETSIS_CHASM_TEXT",
    "GAG_LOSS_GIOVANNI_TEXT",
    "GAG_LOSS_GHETSIS_RETURN_TEXT",
)
LOSS_MAX_LINES = 7


def _add_text(texts: list[bytes], bank: int, key: str) -> int:
    _validate_gen5_line_budget(STRINGS[key], key)
    texts[bank], (msg,) = _append_texts(texts[bank], (STRINGS[key],))
    return msg


def _question(script: bytes, msg: int, label: str) -> int:
    """Offset of the yes/no that follows actor message `msg`."""
    ask = struct.pack("<HHH", OP_ACTOR_MSG, MSGFILE_SCRIPT, msg)
    if script.count(ask) != 1:
        raise ValueError(f"{label}: expected one use of message {msg}, found {script.count(ask)}")
    at = script.index(ask)
    yes_no = script.find(struct.pack("<H", OP_YES_NO), at + 12, at + 20)
    if yes_no < 0:
        raise ValueError(f"{label}: no question after message {msg}")
    return yes_no


def _end(sb: SiegeScriptBuilder, msg: int) -> None:
    sb.emit(struct.pack("<H", OP_ALL_MSG_CLOSE))
    sb.gag_ending(msg)


def _hook(scripts: list[bytes], file_id: int, site: int, size: int, body) -> None:
    data = bytearray(scripts[file_id])
    routine = _align4(data)
    sb = SiegeScriptBuilder()
    body(sb)
    data.extend(sb.finalize(routine))
    struct.pack_into("<Hi", data, site, OP_JUMP, routine - (site + 6))
    for pad in range(site + 6, site + size, 2):
        struct.pack_into("<H", data, pad, OP_NOP)
    scripts[file_id] = bytes(data)


def _patch_second_no(scripts: list[bytes], texts: list[bytes], spec: tuple[int, int, int, str]) -> None:
    file_id, bank, question, key = spec
    at = _question(scripts[file_id], question, key)
    answer, jump, back = struct.unpack_from("<HHi", scripts[file_id], at + 2)
    if jump != OP_JUMP or back >= 0:
        raise ValueError(f"{key}: the question does not loop")
    loop = at + 10 + back
    msg = _add_text(texts, bank, key)

    def body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(answer, ANSWER_YES)
        sb.jump_if(CMP_NE, "no")
        sb.jump_abs(loop)
        sb.label("no")
        _end(sb, msg)

    _hook(scripts, file_id, at + 4, 6, body)


def _patch_alder(scripts: list[bytes], texts: list[bytes]) -> None:
    """Yes to "So, you're just going to allow N to fulfill his plans?", after No to taking the stone."""
    file_id, bank, question, key = ALDER
    site = _question(scripts[file_id], question, key) + 4
    replay = scripts[file_id][site:site + 8]
    if replay != struct.pack("<4H", 0x0009, WORK_ANSWER, 0x0008, ANSWER_YES):
        raise ValueError(f"{key}: unexpected answer check {replay.hex()}")
    msg = _add_text(texts, bank, key)

    def body(sb: SiegeScriptBuilder) -> None:
        sb.work_cmp_const(WORK_ANSWER, ANSWER_YES)
        sb.jump_if(CMP_NE, "no")
        _end(sb, msg)
        sb.label("no")
        sb.emit(replay)
        sb.jump_abs(site + 8)

    _hook(scripts, file_id, site, len(replay), body)


def apply_gag_endings(vol2_scripts: list[bytes], vol2_texts: list[bytes],
                      bw1_scripts: list[bytes], bw1_texts: list[bytes]) -> dict:
    for spec in REFUSALS_BW2:
        _patch_second_no(vol2_scripts, vol2_texts, spec)
    for spec in REFUSALS_BW1:
        _patch_second_no(bw1_scripts, bw1_texts, spec)
    _patch_alder(bw1_scripts, bw1_texts)
    return {"answers": [spec[3] for spec in (*REFUSALS_BW2, *REFUSALS_BW1, ALDER)]}


def add_loss_messages(system_texts: list[bytes]) -> dict:
    """The blackout screen is one still page, so every break is a plain line break."""
    pages = []
    for key in LOSS_KEYS:
        _validate_gen5_line_budget(STRINGS[key], key)
        page = STRINGS[key].replace("[PAGE]", "\n\n").replace("[SCROLL]", "\n")
        if page.count("\n") >= LOSS_MAX_LINES:
            raise ValueError(f"{key}: more than {LOSS_MAX_LINES} lines")
        pages.append(page)
    system_texts[LOSS_BANK], ids = _append_texts(system_texts[LOSS_BANK], pages)
    if ids[0] != LOSS_FIRST_MSG:
        raise ValueError(f"Blackout messages start at {ids[0]}, expected {LOSS_FIRST_MSG}")
    return {"losses": list(LOSS_KEYS)}
