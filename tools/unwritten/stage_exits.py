"""Check that everyone in a Unwritten scene leaves on cue.

Each scene JSON lists its exits and the characters who stay on:

    "exits": [{"after": LINE, "how": "..."}]    the speaker of LINE leaves before the next line
        "who": LINE       the speaker of this line leaves instead, when someone else has the last word
        "through": "..."  the doorway they use, when it is closer than MIN_WALK tiles
    "stays": [{"line": LINE, "why": "..."}]     the speaker of LINE remains on the map

This follows the compiled scripts from each cue. An exit holds when every way through the script walks the character off,
or takes them in a flash, before anyone speaks again. A question on the way out counts as answered with a yes. Nobody
may speak without being listed.
"""
from __future__ import annotations

from collections import defaultdict
import json
import struct
from typing import NamedTuple

from tools.story.cinematic_director import _ACTION_DELTAS, _OP_SIZES, _read_move_block
from tools.unwritten.base_lib import _decrypt_gen5_entry_codes, encode_gen5_dialogue_codes
from tools.unwritten.field_events import script_entries
from tools.unwritten.story_dialogue import SCENES_DIR
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    MSGFILE_SCRIPT,
    OP_ACTOR_CMD_EXEC,
    OP_ACTOR_DELETE,
    OP_ACTOR_MSG,
    OP_CALL,
    OP_HALT,
    OP_JUMP,
    OP_JUMP_IF,
    OP_PARENT_ACTOR_MSG,
    OP_RETURN,
    OP_SYSTEM_MSG,
    OP_WORK_SET_CONST,
    UNWRITTEN_WORK_STORY_ACTION,
    parse_entity_table,
)

# Commands the cinematic auditor never meets
OP_SIZES = _OP_SIZES | {
    0x0009: 4, 0x000A: 4,
    0x001C: 4, 0x003F: 2, 0x00A9: 4, 0x00AA: 2, 0x00C5: 2, 0x0103: 6, 0x0121: 6, 0x0127: 10, 0x0128: 4, 0x0129: 6,
    0x012A: 4, 0x014F: 6, 0x0174: 8, 0x0175: 2, 0x0176: 2, 0x0177: 4, 0x0178: 4, 0x01D9: 12,
}
OP_CALL_TRAINER_LOSE = 0x008C
OP_WILD_LOSE = 0x0176
OP_MAP_CHANGE_WARP = 0x00C2
OP_MAP_CHANGE_CORE = 0x00C4
OP_YES_NO = 0x0047
OP_WORK_CMP_CONST = 0x0019
CMP_EQ, CMP_NE = 1, 5
YES = 0
# Story actions that act on the stage; every other one leaves the map
STAGE_ACTIONS = {7, 8, 13}
FADES_OUT = {0x00B3, 0x01A4, 0x01A6, 0x01AC, 0x01AE, 0x01B0}
MIN_WALK = 3


class Line(NamedTuple):
    script: int
    entry: int
    offset: int
    key: str
    uid: int | None  # None: narration


def load_cues() -> tuple[dict[str, dict], dict[str, dict]]:
    """Exit and stay cues, each by a line of the character it moves."""
    exits: dict[str, dict] = {}
    stays: dict[str, dict] = {}
    needed = {"exits": ("after", "how"), "stays": ("line", "why")}
    for path in sorted(SCENES_DIR.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        beats = {b["key"]: bool(b.get("speaker")) for b in doc.get("beats", ()) if b.get("key")}
        for field, out in (("exits", exits), ("stays", stays)):
            for cue in doc.get(field, ()):
                key, reason = (cue.get(name, "") for name in needed[field])
                if not reason.strip():
                    raise ValueError(f"{path.name}: {field} cue on {key!r} needs {needed[field][1]!r}")
                speaker = cue.get("who", key)
                if key not in beats or not beats.get(speaker):
                    raise ValueError(f"{path.name}: {field} cue on {key!r}: nobody says {speaker!r} there")
                out[speaker] = cue
    return exits, stays


def scene_texts() -> dict[tuple[int, ...], tuple[str, bool]]:
    out = {}
    for path in sorted(SCENES_DIR.glob("*.json")):
        for beat in json.loads(path.read_text(encoding="utf-8")).get("beats", ()):
            if beat.get("key"):
                out[tuple(encode_gen5_dialogue_codes(beat["text"]))] = (beat["key"], bool(beat.get("speaker")))
    return out


def _successors(blob: bytes, pc: int) -> list[int]:
    op = struct.unpack_from("<H", blob, pc)[0]
    if op not in OP_SIZES:
        raise ValueError(f"unknown command 0x{op:04X} at 0x{pc:04X}")
    end = pc + OP_SIZES[op]
    if op in (OP_HALT, OP_RETURN, OP_CALL_TRAINER_LOSE, OP_WILD_LOSE):
        return []
    if op == OP_JUMP:
        return [end + struct.unpack_from("<i", blob, pc + 2)[0]]
    if op == OP_JUMP_IF:
        return [end, end + struct.unpack_from("<i", blob, pc + 3)[0]]
    return [end]


def _find_lines(blob: bytes, keys: dict[int, tuple[str, bool]], parents: dict[int, int], script: int) -> list[Line]:
    lines = []
    for entry, start in enumerate(script_entries(blob), 1):
        todo, seen = [start], set()
        while todo:
            pc = todo.pop()
            if pc in seen or pc + 2 > len(blob):
                continue
            seen.add(pc)
            op = struct.unpack_from("<H", blob, pc)[0]
            uid = msg = None
            if op in (OP_ACTOR_MSG, OP_PARENT_ACTOR_MSG):
                bank, msg, uid = struct.unpack_from("<3H", blob, pc + 2)
                if bank != MSGFILE_SCRIPT:
                    msg = None
                if op == OP_PARENT_ACTOR_MSG:
                    uid = parents.get(entry)
            elif op == OP_SYSTEM_MSG:
                msg = struct.unpack_from("<H", blob, pc + 2)[0]
            if msg in keys:
                lines.append(Line(script, entry, pc, keys[msg][0], uid if keys[msg][1] else None))
            if op == OP_CALL:
                todo.append(pc + 6 + struct.unpack_from("<i", blob, pc + 2)[0])
            try:
                todo.extend(_successors(blob, pc))
            except ValueError:
                pass  # the game's own code; `_exit_faults` is strict from a cue on
    return lines


def _exit_faults(blob: bytes, line: Line, uid: int, min_walk: int = MIN_WALK) -> set[str]:
    """Follow every path from the line until the actor is gone."""
    faults: set[str] = set()
    start = line.offset + OP_SIZES[struct.unpack_from("<H", blob, line.offset)[0]]
    todo, seen = [(start, 0, False, None)], set()
    while todo:
        state = pc, walked, faded, asked = todo.pop()
        if state in seen:
            continue
        seen.add(state)
        op = struct.unpack_from("<H", blob, pc)[0]
        if op == OP_ACTOR_DELETE and struct.unpack_from("<H", blob, pc + 2)[0] == uid:
            if walked < min_walk and not faded:
                faults.add(f"vanishes after {walked} tiles")
            continue
        if op in (OP_ACTOR_MSG, OP_PARENT_ACTOR_MSG, OP_SYSTEM_MSG) and not faded:
            faults.add(f"is still there when the next line starts at 0x{pc:04X}")
            continue
        changes_map = op in (OP_MAP_CHANGE_CORE, OP_MAP_CHANGE_WARP) or (
            op == OP_WORK_SET_CONST and struct.unpack_from("<H", blob, pc + 2)[0] == UNWRITTEN_WORK_STORY_ACTION
            and struct.unpack_from("<H", blob, pc + 4)[0] not in STAGE_ACTIONS)
        if changes_map:
            if walked < min_walk and not faded:
                faults.add("is left standing when the map changes")
            continue
        if op == OP_ACTOR_CMD_EXEC:
            mover, rel = struct.unpack_from("<Hi", blob, pc + 2)
            if mover == uid:
                walked += sum(n for code, n in _read_move_block(blob, pc + 8 + rel)
                              if _ACTION_DELTAS.get(code, (0, 0)) != (0, 0))
        faded = faded or op in FADES_OUT
        following = _successors(blob, pc)
        if op == OP_YES_NO:
            asked = struct.unpack_from("<H", blob, pc + 2)[0], None
        elif op == OP_WORK_CMP_CONST and asked:
            work, value = struct.unpack_from("<HH", blob, pc + 2)
            asked = (asked[0], value) if work == asked[0] else None
        elif op == OP_JUMP_IF and asked and asked[1] is not None and blob[pc + 2] in (CMP_EQ, CMP_NE):
            following = [following[(asked[1] == YES) == (blob[pc + 2] == CMP_EQ)]]
            asked = None
        if op == OP_HALT:
            faults.add("is still there when the scene ends")
        todo.extend((nxt, min(walked, min_walk), faded, asked) for nxt in following)
    return faults


def audit_stage_exits(*releases: tuple[list[bytes], list[bytes], list[bytes], list[tuple]]) -> list[str]:
    """Every fault in the scenes compiled into the given (scripts, texts, entities, zones)."""
    exits, stays = load_cues()
    by_codes = scene_texts()
    faults: set[str] = set()
    met: set[str] = set()
    for scripts, texts, entities, zones in releases:
        parents: dict[int, dict[int, int]] = defaultdict(dict)
        banks: dict[int, int] = {}
        for zone in zones:
            banks[zone[4]] = zone[6]
            try:
                npcs = parse_entity_table(entities[zone[12]])["npcs"]
            except (ValueError, struct.error):
                continue
            for npc in npcs:
                uid, scr = struct.unpack_from("<H", npc, 0)[0], struct.unpack_from("<H", npc, 10)[0]
                parents[zone[4]].setdefault(scr, uid)
        for script, bank in sorted(banks.items()):
            raw = texts[bank]
            keys = {}
            for i in range(struct.unpack_from("<H", raw, 2)[0]):
                found = by_codes.get(tuple(_decrypt_gen5_entry_codes(raw, 16, i)))
                if found:
                    keys[i] = found
            lines = _find_lines(scripts[script], keys, parents[script], script) if keys else []
            cast: dict[int, set[str]] = defaultdict(set)
            for said in lines:
                if said.uid is None or said.uid == ACTOR_UID_PLAYER:
                    continue
                cast[said.uid].add(said.key)
                if said.key in stays:
                    met.add(said.key)
                cue = exits.get(said.key)
                if cue is None:
                    continue
                for last in lines:
                    # A line said in several scenes counts in the one its speaker is part of
                    if last.key != cue["after"] or last.entry != said.entry or (last.key == said.key and last != said):
                        continue
                    met.add(said.key)
                    for fault in _exit_faults(scripts[script], last, said.uid, 1 if cue.get("through") else MIN_WALK):
                        faults.add(f"{said.key} (script {script}, actor {said.uid}): {fault}")
            for uid, said_keys in cast.items():
                if not said_keys & (exits.keys() | stays.keys()):
                    faults.add(f"script {script}, actor {uid} has no exit cue and no reason to stay: {sorted(said_keys)}")
    faults |= {f"{key}: its cue matches nothing in the game" for key in (exits.keys() | stays.keys()) - met}
    return sorted(faults)
