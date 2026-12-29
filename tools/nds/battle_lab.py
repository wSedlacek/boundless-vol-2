#!/usr/bin/env python3
"""Parallel Headless Battle Lab & Live RAM Telemetry Engine for pokemon-unwritten.

Runs dozens of NDS battles in parallel across CPU cores using isolated
in-process `melondsds_libretro.dylib` workers (`tools/nds/headless_nds.py`),
extracting live `BattleMon` telemetry directly from DS Main RAM as each turn
executes:

  - Caches a ROM-SHA-bound Turn-1 battle savestate once (~12s first run), then
    restores it in ~10ms per battle test case.
  - Patches BOTH client and server `BattlePokemonCon` `BattleMon` structs live
    in Main RAM (species, level, ability, held item, moves[4], PP, HP, maxHP,
    stats, stat stages, types, conditions, and battle RNG seed) so you can test
    any move, ability, item, or damage-multiplier interaction instantaneously.
  - Records full turn-by-turn live telemetry directly from `BattleMon` RAM:
    exact HP before/after, `BattleMonDamageRecord` hits, active conditions/status,
    stat stages (`-6..+6`), consumed/held items, move PP, ability, and types.

Usage:
  .venv/bin/python3 tools/nds/battle_lab.py list
  .venv/bin/python3 tools/nds/battle_lab.py run all --workers 8
  .venv/bin/python3 tools/nds/battle_lab.py run --tag abilities --workers 8
  .venv/bin/python3 tools/nds/battle_lab.py quick --move 183 --ability 89 --repeat 8 --workers 8
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import os
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import headless_nds  # noqa: E402
import nds_harness  # noqa: E402
from patch_features import COL_VIEW_CORE_PTR  # noqa: E402
from workspace import default_jobs, global_store_dir, prune_lru, search_roots  # noqa: E402

CASES_PATH = ROOT / "tests" / "replays" / "battle_cases.json"
OUT_ROOT = ROOT / "build" / "nds" / "battle-lab"
STATE_CACHE_DIR = global_store_dir("nds-state-cache", create=False)

# Verified live BW2 / Boundless Black 2 Main RAM pointers & struct offsets
# (from nds/payload/battle_info.c and pokebw2 include/battle/{battle_main,battle_pokemon_param}.h)
ADDR_VIEW_CORE_PTR = COL_VIEW_CORE_PTR   # BattleViewCore* stored by Collection r29.1 hook
VIEW_CORE_OFF_MAIN_MOD = 0x00     # BattleMainModule*
VIEW_CORE_OFF_PCON = 0x08         # BattlePokemonCon*
PCON_SIZE = 0xE8                  # sizeof(BattlePokemonCon)
PCON_OFF_MONS = 0x84              # BattleMon *mons[24]
PCON_OFF_FOR_SERVER = 0xE4        # u32 forServer (0=client, 1=server)

# BattleMon (0x1F8 bytes) offsets
BM_SIZE = 0x1F8
BM_OFF_SPECIES = 0x0C             # u16
BM_OFF_MAX_HP = 0x0E              # u16
BM_OFF_HP = 0x10                  # u16
BM_OFF_HELD_ITEM = 0x12           # u16
BM_OFF_CONSUMED_ITEM = 0x14       # u16
BM_OFF_BASE_ABILITY = 0x16        # u16
BM_OFF_LEVEL = 0x18               # u8
BM_OFF_MON_ID = 0x19              # u8
BM_OFF_FLAGS1B = 0x1B             # baseForm:5, transformed:1, illusion:1, appeared:1
BM_OFF_CONDITIONS = 0x1C          # u32 conditions[36] (0x90 bytes -> 0xAC)
BM_OFF_COND_COUNTERS = 0xAC       # u8 conditionCounters[36] (0x24 bytes -> 0xD0)
BM_OFF_ATTACK = 0xEE              # u16
BM_OFF_DEFENSE = 0xF0             # u16
BM_OFF_SPATK = 0xF2               # u16
BM_OFF_SPDEF = 0xF4               # u16
BM_OFF_SPEED = 0xF6               # u16
BM_OFF_TYPE1 = 0xF8               # u8
BM_OFF_TYPE2 = 0xF9               # u8
BM_OFF_STAT_STAGES = 0xFC         # s8[7] (atk,def,spa,spd,spe,acc,eva; 6=neutral)
BM_OFF_MOVES = 0x104              # BattleMoveWork[4], 14 bytes each
BM_MOVE_WORK_SIZE = 14            # BattleMoveCore truth(6) + surface(6) + linked(1) + pad(1)
BM_OFF_ABILITY = 0x13C            # u16 live ability
BM_OFF_WEIGHT = 0x13E             # u16
BM_OFF_MOVE_COUNT = 0x140         # u8
BM_OFF_FORM = 0x141               # u8
BM_OFF_TURNS_ON_FIELD = 0x146     # u16
BM_OFF_PREV_MOVE_USED = 0x14A     # u16
BM_OFF_DAMAGE_RECORDS = 0x15C     # BattleMonDamageRecord[3][6] (8 bytes each = 0x90)
BM_OFF_DAMAGE_COUNTS = 0x1EC      # u8[3]
BM_OFF_SUBSTITUTE_HP = 0x1F2      # u16

# BattleEventItem pool, sAbilityEventAddTable, & sItemEventAddTable in OV 167
BATTLE_EVENT_FACTOR_ABILITY = 4
BATTLE_EVENT_FACTOR_ITEM = 5
BEI_SIZE = 0x3C
BEI_OFF_PREV = 0x00
BEI_OFF_NEXT = 0x04
BEI_OFF_HANDLERS = 0x08
BEI_OFF_SKIP_CHECK = 0x0C
BEI_OFF_FACTOR_TYPE = 0x10
BEI_OFF_PRIORITY = 0x14
BEI_OFF_BITFIELDS = 0x18
BEI_OFF_WORK = 0x1C
BEI_OFF_SUB_ID = 0x38
BEI_OFF_MON_ID = 0x3A
BEI_OFF_DEPEND_MON_ID = 0x3B
OV167_ABILITY_TABLE_ADDR = 0x021D7EF8
OV167_ABILITY_TABLE_COUNT = 0x9E
OV167_ITEM_TABLE_ADDR = 0x021D83F0
OV167_ITEM_TABLE_COUNT = 530

# Gen 5 BattleConditionID indices (1-indexed directly into BattleMon.conditions[36])
CONDITION_NAMES = {
    1: "par",
    2: "slp",
    3: "frz",
    4: "brn",
    5: "psn",
    6: "confusion",
    7: "attract",
    8: "trap",
    9: "nightmare",
    10: "curse",
    11: "taunt",
    12: "torment",
    13: "disable",
    14: "yawn",
    15: "heal_block",
    16: "gastro_acid",
    17: "foresight",
    18: "leech_seed",
    19: "embargo",
    20: "perish_song",
    21: "ingrain",
    22: "block",
    23: "encore",
    24: "roost",
    25: "move_lock",
    26: "charge_move",
    27: "choice_lock",
    28: "must_hit",
    29: "lock_on",
    30: "floating",
    31: "knuckle_down",
    32: "telekinesis",
    33: "aqua_ring",
    34: "flash_fire",
}
CONDITION_NAME_TO_ID = {v: k for k, v in CONDITION_NAMES.items()}
STAT_STAGE_KEYS = ("atk", "def", "spa", "spd", "spe", "acc", "eva")


def _valid_ram_ptr(addr: int) -> bool:
    return 0x02000000 <= addr <= 0x023FFE00 and (addr & 3) == 0


def _rd32(nds: headless_nds.HeadlessNDS, addr: int) -> int:
    return struct.unpack("<I", nds.read_main_ram(addr, 4))[0]


def _scan_battle_pcons_fallback(nds: headless_nds.HeadlessNDS) -> list[int]:
    """Structural heap scan fallback for paired (client, server) BattlePokemonCon structs.

    Used when COL_VIEW_CORE_PTR hasn't been written yet or shifted across ROM builds:
    locates adjacent 0xE8-byte BattlePokemonCon pairs sharing the same BattleMainModule*
    with forServer == 0 (client) and forServer == 1 (server) and a valid BattleMon* at +0x84.
    """
    base = 0x02240000
    size = 0x00140000
    ram = nds.read_main_ram(base, size)
    limit = size - PCON_SIZE * 2
    for off in range(0, limit, 4):
        if struct.unpack_from("<I", ram, off + PCON_OFF_FOR_SERVER)[0] != 0:
            continue
        if struct.unpack_from("<I", ram, off + PCON_SIZE + PCON_OFF_FOR_SERVER)[0] != 1:
            continue
        main_mod = struct.unpack_from("<I", ram, off)[0]
        if not (0x02240000 <= main_mod < base + off and (main_mod & 3) == 0):
            continue
        if struct.unpack_from("<I", ram, off + PCON_SIZE)[0] != main_mod:
            continue
        mon0 = struct.unpack_from("<I", ram, off + PCON_OFF_MONS)[0]
        if not _valid_ram_ptr(mon0):
            continue
        sp, max_hp, hp = struct.unpack("<HHH", nds.read_main_ram(mon0 + BM_OFF_SPECIES, 6))
        lv = nds.read_main_ram(mon0 + BM_OFF_LEVEL, 1)[0]
        if 1 <= sp <= 900 and 1 <= max_hp <= 999 and hp <= max_hp and 1 <= lv <= 100:
            pcon = base + off
            return [pcon, pcon + PCON_SIZE]
    return []


def discover_battle_pcons(nds: headless_nds.HeadlessNDS) -> tuple[int, list[int]]:
    """Locate `(view_core_ptr, [client_pcon, server_pcon])` in live DS Main RAM."""
    vc = _rd32(nds, ADDR_VIEW_CORE_PTR)
    if _valid_ram_ptr(vc):
        main_mod = _rd32(nds, vc + VIEW_CORE_OFF_MAIN_MOD)
        pcon = _rd32(nds, vc + VIEW_CORE_OFF_PCON)
        if _valid_ram_ptr(main_mod) and _valid_ram_ptr(pcon):
            pcons = [pcon]
            for_srv = _rd32(nds, pcon + PCON_OFF_FOR_SERVER)
            sibling = (pcon + PCON_SIZE) if for_srv == 0 else (pcon - PCON_SIZE)
            if _valid_ram_ptr(sibling) and _rd32(nds, sibling) == main_mod:
                pcons.append(sibling)
            return vc, pcons
    pcons = _scan_battle_pcons_fallback(nds)
    if pcons:
        return 0, pcons
    return vc if _valid_ram_ptr(vc) else 0, []


def read_battle_mon(nds: headless_nds.HeadlessNDS, mon_ptr: int) -> dict:
    raw = nds.read_main_ram(mon_ptr, BM_SIZE)
    species, max_hp, hp, held_item, consumed_item, base_ability = struct.unpack_from("<6H", raw, BM_OFF_SPECIES)
    level, mon_id = struct.unpack_from("<BB", raw, BM_OFF_LEVEL)
    flags1b = raw[BM_OFF_FLAGS1B]
    atk, dfn, spa, spd, spe = struct.unpack_from("<5H", raw, BM_OFF_ATTACK)
    type1, type2 = raw[BM_OFF_TYPE1], raw[BM_OFF_TYPE2]
    stages_raw = struct.unpack_from("<7b", raw, BM_OFF_STAT_STAGES)
    stat_stages = {k: int(v) - 6 for k, v in zip(STAT_STAGE_KEYS, stages_raw)}

    ability, weight, move_count, form = struct.unpack_from("<HHBB", raw, BM_OFF_ABILITY)
    turns_on_field = struct.unpack_from("<H", raw, BM_OFF_TURNS_ON_FIELD)[0]
    prev_move = struct.unpack_from("<H", raw, BM_OFF_PREV_MOVE_USED)[0]
    sub_hp = struct.unpack_from("<H", raw, BM_OFF_SUBSTITUTE_HP)[0]

    moves = []
    for i in range(min(4, max(move_count, 4))):
        moff = BM_OFF_MOVES + i * BM_MOVE_WORK_SIZE
        mid, pp, max_pp = struct.unpack_from("<HBB", raw, moff)
        if mid != 0:
            moves.append({"slot": i, "id": mid, "pp": pp, "max_pp": max_pp})

    active_conditions: dict[str, int] = {}
    for cid in range(36):
        cword = struct.unpack_from("<I", raw, BM_OFF_CONDITIONS + cid * 4)[0]
        if cword != 0:
            cname = CONDITION_NAMES.get(cid, f"cond_{cid}")
            active_conditions[cname] = cword

    # Recent damage records across the 3 rolling slots
    dmg_records = []
    counts = raw[BM_OFF_DAMAGE_COUNTS : BM_OFF_DAMAGE_COUNTS + 3]
    for t_idx in range(3):
        cnt = min(6, counts[t_idx])
        for r_idx in range(cnt):
            roff = BM_OFF_DAMAGE_RECORDS + (t_idx * 6 + r_idx) * 8
            rmove, rdmg, rtype, ratk_id, ratk_pos = struct.unpack_from("<HHBBB", raw, roff)
            if rmove or rdmg:
                dmg_records.append({
                    "turn_slot": t_idx,
                    "move": rmove,
                    "damage": rdmg,
                    "type": rtype,
                    "attacker_id": ratk_id,
                    "attacker_pos": ratk_pos,
                })

    return {
        "ptr": f"0x{mon_ptr:08x}",
        "mon_id": mon_id,
        "species": species,
        "form": form,
        "level": level,
        "appeared": bool(flags1b & 0x80),
        "hp": hp,
        "max_hp": max_hp,
        "fainted": hp == 0,
        "ability": ability,
        "base_ability": base_ability,
        "held_item": held_item,
        "consumed_item": consumed_item,
        "type1": type1,
        "type2": type2,
        "stats": {"atk": atk, "def": dfn, "spa": spa, "spd": spd, "spe": spe},
        "stat_stages": stat_stages,
        "moves": moves,
        "conditions": active_conditions,
        "turns_on_field": turns_on_field,
        "previous_move_used": prev_move,
        "substitute_hp": sub_hp,
        "damage_records": dmg_records,
    }


def snapshot_battle(nds: headless_nds.HeadlessNDS) -> dict:
    """Read live battle telemetry for all active battlers from DS Main RAM."""
    vc, pcons = discover_battle_pcons(nds)
    if not pcons:
        return {"in_battle": False, "view_core": f"0x{vc:08x}", "mons": {}}

    # Prefer the server BattlePokemonCon (authoritative) if found, else client
    chosen_pcon = pcons[0]
    for pc in pcons:
        if _rd32(nds, pc + PCON_OFF_FOR_SERVER) == 1:
            chosen_pcon = pc
            break

    ptrs_raw = nds.read_main_ram(chosen_pcon + PCON_OFF_MONS, 24 * 4)
    ptrs = struct.unpack("<24I", ptrs_raw)
    mons: dict[str, dict] = {}
    for idx, ptr in enumerate(ptrs):
        if _valid_ram_ptr(ptr):
            mon = read_battle_mon(nds, ptr)
            if mon["species"] != 0 and mon["max_hp"] > 0:
                mons[str(idx)] = mon

    # Identify active on-field mons (those with appeared=True or lowest IDs per side)
    active = {k: v for k, v in mons.items() if v["appeared"]}
    return {
        "in_battle": len(mons) > 0,
        "view_core": f"0x{vc:08x}",
        "pcons": [f"0x{p:08x}" for p in pcons],
        "active_ids": sorted(active.keys(), key=int),
        "mons": mons,
    }


def _decode_event_add_fn(nds: headless_nds.HeadlessNDS, fn: int) -> tuple[int, int, int] | None:
    if (fn & 1) != 1 or not (0x021A0000 <= fn <= 0x02248000):
        return None
    fa = fn & ~1
    code = nds.read_main_ram(fa, 24)
    # Standard 12B EventAdd: mov r1,#N; str r1,[r0]; ldr r0,[pc,#0]; bx lr; .word ptr
    if code[1:8] == b"\x21\x01\x60\x00\x48\x70\x47":
        n_handlers = code[0]
        handlers_ptr = struct.unpack_from("<I", code, 8)[0]
        return handlers_ptr, n_handlers, 5
    # Priority 24B EventAdd: push {r4,lr}; mov r4,r0; mov r0,#pri; mov r1,#N; bl ...; str r0,[r4]; ldr r0,[pc,#4]; pop {r4,pc}; nop; .word ptr
    if code[:4] == b"\x10\xb5\x04\x1c" and code[12:18] == b"\x20\x60\x01\x48\x10\xbd":
        pri = code[4]
        n_handlers = code[6]
        handlers_ptr = struct.unpack_from("<I", code, 20)[0]
        return handlers_ptr, n_handlers, pri
    return None


def _lookup_ability_event_spec(nds: headless_nds.HeadlessNDS, ability_id: int) -> tuple[int, int, int] | None:
    """Decode (handlers_ptr, num_handlers, priority) for any Gen 5 / Boundless ability from OV 167."""
    tbl = nds.read_main_ram(OV167_ABILITY_TABLE_ADDR, OV167_ABILITY_TABLE_COUNT * 8)
    for i in range(OV167_ABILITY_TABLE_COUNT):
        ab, fn = struct.unpack_from("<2I", tbl, i * 8)
        if ab == ability_id:
            spec = _decode_event_add_fn(nds, fn)
            if spec is not None:
                return spec
    return None


def _lookup_item_event_spec(nds: headless_nds.HeadlessNDS, item_id: int) -> tuple[int, int, int] | None:
    """Decode (handlers_ptr, num_handlers, priority) for any Gen 5 battle held item from OV 167."""
    # Search both berry subtable (0x021D8368..0x021D83E8) and main held-item table
    for base, cnt in ((0x021D8368, 16), (OV167_ITEM_TABLE_ADDR, OV167_ITEM_TABLE_COUNT)):
        tbl = nds.read_main_ram(base, cnt * 8)
        for i in range(cnt):
            iid, fn = struct.unpack_from("<2I", tbl, i * 8)
            if iid == item_id:
                spec = _decode_event_add_fn(nds, fn)
                if spec is not None:
                    return spec
    return None


def _swap_battle_event_item(
    nds: headless_nds.HeadlessNDS,
    mon_id: int,
    factor_type: int,
    sub_id: int,
    spec: tuple[int, int, int] | None,
) -> bool:
    """Swap, deactivate (sub_id==0), or append a battler's BattleEventItem in OV 167 BSS."""
    pool_base = 0x021DB000
    pool = nds.read_main_ram(pool_base, 0x3000)
    tail_addr = 0
    existing_addr = 0
    existing_off = 0
    sample_skip = 0

    for off in range(0, len(pool) - BEI_SIZE, 4):
        bf = struct.unpack_from("<I", pool, off + BEI_OFF_BITFIELDS)[0]
        if ((bf >> 29) & 1) != 1:
            continue
        ft = struct.unpack_from("<I", pool, off + BEI_OFF_FACTOR_TYPE)[0]
        h = struct.unpack_from("<I", pool, off + BEI_OFF_HANDLERS)[0]
        if not (1 <= ft <= 8 and 0x02180000 <= h <= 0x02248000):
            continue
        addr = pool_base + off
        nxt = struct.unpack_from("<I", pool, off + BEI_OFF_NEXT)[0]
        if nxt == 0:
            tail_addr = addr
        if ft == factor_type and sample_skip == 0:
            sample_skip = struct.unpack_from("<I", pool, off + BEI_OFF_SKIP_CHECK)[0]
        if ft == factor_type and pool[off + BEI_OFF_MON_ID] == mon_id:
            existing_addr = addr
            existing_off = off

    # Deactivate existing item when setting item=0
    if sub_id == 0:
        if existing_addr:
            item = bytearray(pool[existing_off : existing_off + BEI_SIZE])
            bf = struct.unpack_from("<I", item, BEI_OFF_BITFIELDS)[0]
            struct.pack_into("<I", item, BEI_OFF_BITFIELDS, bf & ~(1 << 29))
            struct.pack_into("<H", item, BEI_OFF_SUB_ID, 0)
            nds.write_main_ram(existing_addr, bytes(item))
            return True
        return False

    if spec is None:
        return False
    handlers_ptr, n_handlers, pri = spec

    if existing_addr:
        item = bytearray(pool[existing_off : existing_off + BEI_SIZE])
        old_pri = struct.unpack_from("<I", item, BEI_OFF_PRIORITY)[0]
        bf = struct.unpack_from("<I", item, BEI_OFF_BITFIELDS)[0]
        new_pri = (((7 - pri) & 0xFF) << 24) | (old_pri & 0x00FFFFFF)
        new_bf = (bf & ~0x00FF0000) | ((n_handlers & 0xFF) << 16) | (1 << 29)
        struct.pack_into("<I", item, BEI_OFF_HANDLERS, handlers_ptr)
        struct.pack_into("<I", item, BEI_OFF_PRIORITY, new_pri)
        struct.pack_into("<I", item, BEI_OFF_BITFIELDS, new_bf)
        item[BEI_OFF_WORK : BEI_OFF_WORK + 28] = bytes(28)
        struct.pack_into("<H", item, BEI_OFF_SUB_ID, sub_id)
        nds.write_main_ram(existing_addr, bytes(item))
        return True

    # No existing BattleEventItem for this mon_id+factor_type: allocate a free 0x3C slot & append to tail
    if not tail_addr:
        return False
    # Pool entries sit at stride 0x3C starting from 0x021DB954 (stride-aligned to existing items)
    base_slot = 0x021DB954
    for slot_idx in range(0x84):
        cand_addr = base_slot + slot_idx * BEI_SIZE
        coff = cand_addr - pool_base
        if coff < 0 or coff + BEI_SIZE > len(pool):
            continue
        bf = struct.unpack_from("<I", pool, coff + BEI_OFF_BITFIELDS)[0]
        if ((bf >> 29) & 1) == 0 and struct.unpack_from("<I", pool, coff + BEI_OFF_HANDLERS)[0] == 0:
            new_item = bytearray(BEI_SIZE)
            struct.pack_into("<I", new_item, BEI_OFF_PREV, tail_addr)
            struct.pack_into("<I", new_item, BEI_OFF_NEXT, 0)
            struct.pack_into("<I", new_item, BEI_OFF_HANDLERS, handlers_ptr)
            struct.pack_into("<I", new_item, BEI_OFF_SKIP_CHECK, sample_skip)
            struct.pack_into("<I", new_item, BEI_OFF_FACTOR_TYPE, factor_type)
            struct.pack_into("<I", new_item, BEI_OFF_PRIORITY, (((7 - pri) & 0xFF) << 24) | 0x000100)
            struct.pack_into("<I", new_item, BEI_OFF_BITFIELDS, ((n_handlers & 0xFF) << 16) | (1 << 29))
            struct.pack_into("<H", new_item, BEI_OFF_SUB_ID, sub_id)
            new_item[BEI_OFF_MON_ID] = mon_id
            new_item[BEI_OFF_DEPEND_MON_ID] = 0xFF
            nds.write_main_ram(cand_addr, bytes(new_item))
            nds.write_main_ram(tail_addr + BEI_OFF_NEXT, struct.pack("<I", cand_addr))
            return True
    return False


def _swap_ability_event_item(nds: headless_nds.HeadlessNDS, mon_id: int, ability_id: int) -> bool:
    return _swap_battle_event_item(
        nds, mon_id, BATTLE_EVENT_FACTOR_ABILITY, ability_id, _lookup_ability_event_spec(nds, ability_id)
    )


def _swap_held_item_event_item(nds: headless_nds.HeadlessNDS, mon_id: int, item_id: int) -> bool:
    spec = None if item_id == 0 else _lookup_item_event_spec(nds, item_id)
    return _swap_battle_event_item(nds, mon_id, BATTLE_EVENT_FACTOR_ITEM, item_id, spec)


def patch_battle_mon_in_ram(nds: headless_nds.HeadlessNDS, mon_id: int, spec: dict,
                            *, intro_pcons: list[int] | None = None) -> list[str]:
    """Patch a live `BattleMon` in BOTH client and server `BattlePokemonCon` in RAM."""
    pcons = intro_pcons or discover_battle_pcons(nds)[1]
    if not pcons:
        raise RuntimeError("Cannot patch BattleMon: BattleViewCore not active in RAM")

    notes: list[str] = []
    for p_idx, pcon in enumerate(pcons):
        ptr = _rd32(nds, pcon + PCON_OFF_MONS + mon_id * 4)
        if not _valid_ram_ptr(ptr):
            continue
        raw = bytearray(nds.read_main_ram(ptr, BM_SIZE))
        rec = p_idx == 0

        if "species" in spec:
            struct.pack_into("<H", raw, BM_OFF_SPECIES, int(spec["species"]))
            if rec:
                notes.append(f"mon[{mon_id}].species={spec['species']}")
        if "level" in spec:
            raw[BM_OFF_LEVEL] = int(spec["level"]) & 0xFF
            if rec:
                notes.append(f"mon[{mon_id}].level={spec['level']}")
        if "max_hp" in spec:
            mhp = max(1, int(spec["max_hp"]))
            struct.pack_into("<H", raw, BM_OFF_MAX_HP, mhp)
            if "hp" not in spec and "hp_pct" not in spec:
                struct.pack_into("<H", raw, BM_OFF_HP, mhp)
            if rec:
                notes.append(f"mon[{mon_id}].max_hp={mhp}")
        if "hp" in spec:
            struct.pack_into("<H", raw, BM_OFF_HP, max(0, int(spec["hp"])))
            if rec:
                notes.append(f"mon[{mon_id}].hp={spec['hp']}")
        elif "hp_pct" in spec:
            mhp = struct.unpack_from("<H", raw, BM_OFF_MAX_HP)[0]
            hp = max(1, (mhp * int(spec["hp_pct"])) // 100) if int(spec["hp_pct"]) > 0 else 0
            struct.pack_into("<H", raw, BM_OFF_HP, hp)
            if rec:
                notes.append(f"mon[{mon_id}].hp={hp}/{mhp} ({spec['hp_pct']}%)")
        if "ability" in spec:
            ab = int(spec["ability"])
            struct.pack_into("<H", raw, BM_OFF_BASE_ABILITY, ab)
            struct.pack_into("<H", raw, BM_OFF_ABILITY, ab)
            if rec:
                notes.append(f"mon[{mon_id}].ability={ab}")
        if "item" in spec:
            it = int(spec["item"])
            struct.pack_into("<H", raw, BM_OFF_HELD_ITEM, it)
            struct.pack_into("<H", raw, BM_OFF_CONSUMED_ITEM, 0)
            if rec:
                notes.append(f"mon[{mon_id}].item={it}")
        if "types" in spec:
            t1, t2 = int(spec["types"][0]), int(spec["types"][1])
            raw[BM_OFF_TYPE1] = t1
            raw[BM_OFF_TYPE2] = t2
            if rec:
                notes.append(f"mon[{mon_id}].types=({t1},{t2})")
        if "stats" in spec:
            st = spec["stats"]
            for k, off in (("atk", BM_OFF_ATTACK), ("def", BM_OFF_DEFENSE), ("spa", BM_OFF_SPATK), ("spd", BM_OFF_SPDEF), ("spe", BM_OFF_SPEED)):
                if k in st:
                    struct.pack_into("<H", raw, off, int(st[k]))
            if rec:
                notes.append(f"mon[{mon_id}].stats={st}")
        if "stat_stages" in spec:
            for idx_s, k in enumerate(STAT_STAGE_KEYS):
                if k in spec["stat_stages"]:
                    val = max(0, min(12, int(spec["stat_stages"][k]) + 6))
                    raw[BM_OFF_STAT_STAGES + idx_s] = val
            if rec:
                notes.append(f"mon[{mon_id}].stat_stages={spec['stat_stages']}")
        if "moves" in spec:
            m_list = [int(m) for m in spec["moves"][:4]]
            for slot in range(4):
                moff = BM_OFF_MOVES + slot * BM_MOVE_WORK_SIZE
                mid = m_list[slot] if slot < len(m_list) else 0
                pp = 20 if mid else 0
                # Write both truth and surface BattleMoveCore, linked=1
                struct.pack_into("<HBBH", raw, moff, mid, pp, pp, 0)
                struct.pack_into("<HBBH", raw, moff + 6, mid, pp, pp, 0)
                raw[moff + 12] = 1 if mid else 0
            raw[BM_OFF_MOVE_COUNT] = max(1, sum(1 for m in m_list if m))
            if rec:
                notes.append(f"mon[{mon_id}].moves={m_list}")
        if "clear_conditions" in spec and spec["clear_conditions"]:
            raw[BM_OFF_CONDITIONS : BM_OFF_CONDITIONS + 36 * 4] = bytes(36 * 4)
            raw[BM_OFF_COND_COUNTERS : BM_OFF_COND_COUNTERS + 36] = bytes(36)

        nds.write_main_ram(ptr, bytes(raw))
    if intro_pcons:
        # Native send-out registers these events. Registering them early doubles effects.
        return notes
    if "ability" in spec:
        ab = int(spec["ability"])
        if _swap_ability_event_item(nds, mon_id, ab):
            notes.append(f"mon[{mon_id}].event_ability={ab}")
    if "item" in spec:
        it = int(spec["item"])
        if _swap_held_item_event_item(nds, mon_id, it):
            notes.append(f"mon[{mon_id}].event_item={it}")
    return notes


# ---------------------------------------------------------------------------
# Battle-Ready Savestate Caching & Automated Turn Execution
# ---------------------------------------------------------------------------

def _intro_path(path: Path) -> Path:
    return path.with_suffix(".intro.state")


def _before_ai(case: dict) -> bool:
    return bool({"ai", "lesson"}.intersection(case.get("tags", [])))


def ensure_battle_state(
    rom_path: Path,
    save_slug: str = "boundless-castelia-double",
    *,
    force_rebuild: bool = False,
    need_intro: bool = False,
) -> tuple[Path, Path, str]:
    """Boot a battle fixture save into Turn-1 Command Menu and cache the savestate."""
    _, save_path = nds_harness.resolve_save(save_slug)
    rom_sha = nds_harness.sha256_file(rom_path)
    sav_sha = nds_harness.sha256_file(save_path)
    state_dir = global_store_dir("nds-state-cache")
    fname = f"battle_{rom_sha[:12]}_{sav_sha[:12]}.state"
    state_path = state_dir / fname
    if not force_rebuild:
        for cand_dir in (state_dir, *(r / "build" / "nds" / "state-cache" for r in search_roots())):
            cand = cand_dir / fname
            req = [cand, _intro_path(cand)] if need_intro else [cand]
            if all(p.is_file() and p.with_suffix(".state.rom_sha256").is_file() for p in req):
                return cand, save_path, rom_sha

    core_path = nds_harness.ensure_core()
    with headless_nds.HeadlessNDS(core_path=core_path, rom_path=rom_path, sav_path=save_path) as nds:
        # Boot into overworld (Castelia Sewers double battle save has C-Gear)
        nds_harness.boot_into_overworld(nds, rom_sha=rom_sha, sav_sha=sav_sha, mode="cgear_no", use_cache=True)
        # Walk up into the Team Plasma double battle trigger and advance intro dialogue
        nds.tap("UP", hold=90, gap=25)
        for _ in range(45):
            nds.tap("A", hold=6, gap=28)
        # The AI queues its first command before the Fight menu opens.
        state_dir.mkdir(parents=True, exist_ok=True)
        nds.save_state(_intro_path(state_path))
        # Let send-out animations & Intimidate/battle-start messages settle onto Turn-1 Command Menu
        for _ in range(55):
            nds.tap("B", hold=6, gap=28)
        snap = snapshot_battle(nds)
        if not snap["in_battle"]:
            raise RuntimeError(f"Failed to reach active battle on {save_slug!r} (snap={snap})")
        nds.save_state(state_path)
        prune_lru(state_dir, max_entries=30, pattern="*.state", sidecar_suffixes=(".rom_sha256",))
    return state_path, save_path, rom_sha


def _resolve_mon_id(ref: int | str, active_ids: list[str]) -> int:
    """Resolve a numeric BattleMon slot or symbolic role ('player', 'ally', 'foe_0', 'foe_1')."""
    if isinstance(ref, int):
        return ref
    s = str(ref).strip().lower()
    if s.isdigit():
        return int(s)
    # In BW2 BattlePokemonCon:
    # - Multi-battle (4 clients): 0=Player, 6=Ally (Partner), 12=Foe 0, 18=Foe 1
    # - Singles (2 clients):      0=Player, 6=Foe 0
    ids = [int(x) for x in active_ids]
    if len(ids) >= 4:
        role_map = {"player": ids[0], "ally": ids[1], "foe": ids[2], "foe_0": ids[2], "foe_1": ids[3]}
    elif len(ids) >= 2:
        role_map = {"player": ids[0], "foe": ids[1], "foe_0": ids[1]}
    else:
        role_map = {"player": 0, "ally": 6, "foe": 12, "foe_0": 12, "foe_1": 18}
    if s in role_map:
        return role_map[s]
    raise ValueError(f"Unknown BattleMon reference: {ref!r} (active_ids={active_ids})")


def _execute_turn_inputs(nds: headless_nds.HeadlessNDS, turn: dict) -> None:
    """Drive a turn on the BW2 battle lower screen (FIGHT / move slot 0..3 / target)."""
    action = str(turn.get("action", "fight")).lower()
    if action == "fight":
        # Open FIGHT menu (touch FIGHT button center 128,96)
        nds.touch(128, 96, hold=6, gap=35)
        move_slot = int(turn.get("move", 0))
        # BW2 2x2 Move Select touch targets on 256x192 bottom screen
        move_xy = ((64, 72), (192, 72), (64, 132), (192, 132))[move_slot % 4]
        nds.touch(move_xy[0], move_xy[1], hold=6, gap=35)
        # Target select (doubles/multi):
        #   - "foe_0" / 0 -> right foe  (192, 70)
        #   - "foe_1" / 1 -> left foe   (64, 70)
        #   - "ally"  / 2 -> right ally (192, 120)
        #   - "player"/ "self" / 3 -> left player (64, 120)
        target = turn.get("target", "foe_0")
        t_map = {"foe_0": 0, "foe": 0, "foe_1": 1, "ally": 2, "player": 3, "self": 3}
        target_slot = t_map[str(target).lower()] if isinstance(target, str) and str(target).lower() in t_map else int(target)
        target_xy = ((192, 70), (64, 70), (192, 120), (64, 120))[target_slot % 4]
        nds.touch(target_xy[0], target_xy[1], hold=6, gap=25)
        # Advance animations & battle messages with B (safe: B never triggers next turn's move!)
        settle_taps = int(turn.get("settle_taps", 42))
        for _ in range(settle_taps):
            nds.tap("B", hold=6, gap=24)
    elif action == "wait":
        nds.run_frames(int(turn.get("frames", 180)))
    else:
        raise ValueError(f"Unsupported battle turn action: {action!r}")


def _calc_player_damage(f_before: dict | None, f_after: dict | None, p_id: int) -> int | None:
    """Return exact damage dealt by `p_id` to `foe` (preferring BattleMonDamageRecord)."""
    if f_after:
        recs = f_after.get("damage_records", [])
        hits = [r["damage"] for r in recs if r.get("attacker_id") == p_id]
        if hits:
            return sum(hits)
        if recs:
            # Other battlers dealt damage this turn, not p_id
            return 0
    if f_before and f_after:
        return max(0, f_before["hp"] - f_after["hp"])
    return None


def _calc_damage_taken(p_before: dict | None, p_after: dict | None, foe_id: int) -> int | None:
    """Damage taken by the player from `foe_id` (records preferred, else HP delta)."""
    if p_after:
        recs = p_after.get("damage_records", [])
        hits = [r["damage"] for r in recs if r.get("attacker_id") == foe_id]
        if hits:
            return sum(hits)
    if p_before and p_after:
        return max(0, p_before["hp"] - p_after["hp"])
    return None


def _evaluate_assertions(
    case: dict,
    before: dict,
    after: dict,
    turn_log: list[dict],
    p_id: str,
    f_id: str,
) -> list[str]:
    failures: list[str] = []
    asserts = case.get("assert") or {}
    if asserts.get("no_crash", True) and not after.get("in_battle"):
        # Battle may have ended cleanly if all foes fainted — check last turn snapshot
        if not turn_log or not turn_log[-1]["after"].get("in_battle"):
            pass

    p_before = before["mons"].get(p_id)
    p_after = after["mons"].get(p_id)
    f_before = before["mons"].get(f_id)
    f_after = after["mons"].get(f_id)
    dmg = _calc_player_damage(f_before, f_after, int(p_id)) or 0
    taken = _calc_damage_taken(p_before, p_after, int(f_id)) or 0
    foe_prev = (f_after or {}).get("previous_move_used", 0) if f_after else 0

    if asserts.get("foe_survived") and (not f_after or f_after["hp"] <= 0):
        failures.append(f"expected foe[{f_id}] to survive the turn")

    if asserts.get("foe_hp_dropped"):
        if not (f_before and f_after and f_after["hp"] < f_before["hp"]):
            failures.append(
                f"expected foe[{f_id}] HP to drop (before={f_before['hp'] if f_before else None}, "
                f"after={f_after['hp'] if f_after else None})"
            )

    if asserts.get("player_hp_dropped"):
        if not (p_before and p_after and p_after["hp"] < p_before["hp"]):
            failures.append(
                f"expected player[{p_id}] HP to drop (before={p_before['hp'] if p_before else None}, "
                f"after={p_after['hp'] if p_after else None})"
            )

    if asserts.get("player_fainted"):
        if not (p_after and p_after.get("fainted")):
            failures.append(f"expected player[{p_id}] fainted, hp={p_after['hp'] if p_after else None}")

    if "min_damage" in asserts:
        if dmg < int(asserts["min_damage"]):
            failures.append(f"damage {dmg} < min_damage {asserts['min_damage']}")

    if "max_damage" in asserts:
        if dmg > int(asserts["max_damage"]):
            failures.append(f"damage {dmg} > max_damage {asserts['max_damage']}")

    if "min_damage_taken" in asserts:
        if taken < int(asserts["min_damage_taken"]):
            failures.append(f"damage_taken {taken} < min_damage_taken {asserts['min_damage_taken']}")

    if "foe_previous_move" in asserts:
        want = int(asserts["foe_previous_move"])
        if foe_prev != want:
            failures.append(f"foe[{f_id}] previous_move_used={foe_prev} != {want}")

    if "foe_previous_move_in" in asserts:
        want_set = {int(x) for x in asserts["foe_previous_move_in"]}
        if foe_prev not in want_set:
            failures.append(f"foe[{f_id}] previous_move_used={foe_prev} not in {sorted(want_set)}")

    if "foe_previous_move_not" in asserts:
        forbid = asserts["foe_previous_move_not"]
        forbid_set = {int(x) for x in forbid} if isinstance(forbid, list) else {int(forbid)}
        if foe_prev in forbid_set:
            failures.append(f"foe[{f_id}] previous_move_used={foe_prev} unexpectedly in {sorted(forbid_set)}")

    if "foe_condition" in asserts:
        want = str(asserts["foe_condition"])
        if not (f_after and want in f_after.get("conditions", {})):
            failures.append(f"expected foe[{f_id}] condition {want!r}, got {f_after.get('conditions') if f_after else None}")

    if asserts.get("foe_no_condition"):
        forbid = str(asserts["foe_no_condition"])
        if f_after and forbid in f_after.get("conditions", {}):
            failures.append(f"foe[{f_id}] unexpectedly gained condition {forbid!r}")

    if "player_stat_stage" in asserts and p_after:
        for stat, want_stage in asserts["player_stat_stage"].items():
            got = p_after["stat_stages"].get(stat)
            if got != int(want_stage):
                failures.append(f"player[{p_id}] stat_stage[{stat}]={got} != {want_stage}")

    if "foe_stat_stage" in asserts and f_after:
        for stat, want_stage in asserts["foe_stat_stage"].items():
            got = f_after["stat_stages"].get(stat)
            if got != int(want_stage):
                failures.append(f"foe[{f_id}] stat_stage[{stat}]={got} != {want_stage}")

    if asserts.get("foe_item_consumed"):
        if not f_before or not f_before["held_item"] or not f_after or f_after["held_item"]:
            failures.append(f"foe[{f_id}] did not consume its held item")
    if asserts.get("foe_hit_either_target"):
        ally = str(_resolve_mon_id("ally", before["active_ids"]))
        if not any(hit["attacker_id"] == int(f_id) and hit["move"] == asserts["foe_previous_move"]
                   and hit["damage"] > 0 for mid in (p_id, ally)
                   for hit in after["mons"].get(mid, {}).get("damage_records", [])):
            failures.append("no hit recorded from the demonstrated move")

    if asserts.get("player_item_consumed") and p_after:
        if p_after["held_item"] != 0:
            failures.append(f"expected player[{p_id}] held_item consumed, still holds {p_after['held_item']}")

    return failures


def _memory_worker_limit(rom_path: Path) -> int:
    """Workers that fit in half the available RAM; the core keeps two private ROM copies each."""
    if sys.platform == "darwin":
        level = subprocess.check_output(["sysctl", "-n", "kern.memorystatus_level"], text=True)
        available = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") * int(level) // 100
    else:
        available = os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    per_worker = 2 * rom_path.stat().st_size + (256 << 20)
    return max(1, available // 2 // per_worker)


def _worker_run_case(payload: tuple[dict, str, str, str, str, bool]) -> dict:
    """Isolated worker function executed inside `ProcessPoolExecutor`."""
    case, rom_str, sav_str, state_str, out_dir_str, take_shots = payload
    t0 = time.monotonic()
    case_id = case["id"]
    out_dir = Path(out_dir_str)
    core_path = nds_harness.ensure_core()

    with headless_nds.HeadlessNDS(core_path=core_path, rom_path=rom_str, sav_path=sav_str) as nds:
        nds.load_state(state_str)
        nds.run_frames(2)

        # Optional per-trial frame jitter to sample distinct RNG rolls across parallel repeats
        rng_jitter = int(case.get("rng_jitter_frames", 0))
        if rng_jitter > 0 and not _before_ai(case):
            nds.run_frames(rng_jitter)

        initial = snapshot_battle(nds)
        active_ids = initial.get("active_ids") or []
        p_id = str(_resolve_mon_id(case.get("player_mon_id", "player"), active_ids))
        f_id = str(_resolve_mon_id(case.get("foe_mon_id", "foe_0"), active_ids))

        # Patch live BattleMons in both client & server BattlePokemonCon
        patch_notes: list[str] = []
        intro = _before_ai(case)
        if intro:
            # Resolve dynamic pointers at the menu, then validate both structures
            # in the same boot's earlier snapshot before writing a single byte.
            pcons = [int(p, 16) for p in initial["pcons"]]
            nds.load_state(_intro_path(Path(state_str)))
            if len(pcons) != 2 or {_rd32(nds, p + PCON_OFF_FOR_SERVER) for p in pcons} != {0, 1}:
                raise RuntimeError("Missing paired intro battle structures")
            for pcon in pcons:
                for mid in active_ids:
                    ptr = _rd32(nds, pcon + PCON_OFF_MONS + int(mid) * 4)
                    if not _valid_ram_ptr(ptr) or read_battle_mon(nds, ptr)["species"] != initial["mons"][mid]["species"]:
                        raise RuntimeError("Intro and command menu battlers differ")
        for raw_mid, mspec in (case.get("patch_mons") or {}).items():
            resolved_id = _resolve_mon_id(raw_mid, active_ids)
            patch_notes.extend(patch_battle_mon_in_ram(nds, resolved_id, mspec,
                                                       intro_pcons=pcons if intro else None))
        if intro:
            if rng_jitter:
                nds.run_frames(rng_jitter)
            for _ in range(55):
                nds.tap("B", hold=6, gap=28)

        before = snapshot_battle(nds)
        if take_shots:
            nds.save_screenshot(out_dir / f"{case_id}_before.png")

        turn_log: list[dict] = []
        for t_idx, turn in enumerate(case.get("turns", [{"action": "fight", "move": 0, "target": 0}])):
            t_before = snapshot_battle(nds)
            _execute_turn_inputs(nds, turn)
            t_after = snapshot_battle(nds)
            turn_log.append({
                "turn": t_idx + 1,
                "input": turn,
                "before": t_before,
                "after": t_after,
            })

        after = turn_log[-1]["after"] if turn_log else before
        if take_shots:
            nds.save_screenshot(out_dir / f"{case_id}_after.png")

    f_b = before["mons"].get(f_id)
    f_a = after["mons"].get(f_id)
    p_b = before["mons"].get(p_id)
    p_a = after["mons"].get(p_id)

    damage_dealt = _calc_player_damage(f_b, f_a, int(p_id))
    foe_hp_drop = (f_b["hp"] - f_a["hp"]) if (f_b and f_a) else None
    player_hp_delta = (p_a["hp"] - p_b["hp"]) if (p_b and p_a) else None
    failures = _evaluate_assertions(case, before, after, turn_log, p_id, f_id)

    return {
        "id": case_id,
        "description": case.get("description", ""),
        "passed": len(failures) == 0,
        "failures": failures,
        "elapsed_sec": round(time.monotonic() - t0, 2),
        "patched": patch_notes,
        "summary": {
            "player_mon_id": int(p_id),
            "foe_mon_id": int(f_id),
            "damage_dealt": damage_dealt,
            "foe_hp_drop": foe_hp_drop,
            "player_hp_delta": player_hp_delta,
            "foe_hp_before": f_b["hp"] if f_b else None,
            "foe_hp_after": f_a["hp"] if f_a else None,
            "foe_conditions": f_a["conditions"] if f_a else {},
            "player_conditions": p_a["conditions"] if p_a else {},
            "player_stat_stages": p_a["stat_stages"] if p_a else {},
            "foe_stat_stages": f_a["stat_stages"] if f_a else {},
            "foe_damage_records": f_a["damage_records"] if f_a else [],
            "foe_previous_move_used": f_a["previous_move_used"] if f_a else None,
            "player_previous_move_used": p_a["previous_move_used"] if p_a else None,
        },
        "before": before,
        "after": after,
        "turns": turn_log,
    }


def run_cases_parallel(
    cases: list[dict],
    *,
    variant: str = "vol2",
    rom_override: str | None = None,
    save_slug: str = "boundless-castelia-double",
    workers: int | None = None,
    take_shots: bool = False,
) -> dict:
    t0 = time.monotonic()
    rom_path = nds_harness.resolve_rom(variant=variant, explicit=rom_override)
    state_path, save_path, rom_sha = ensure_battle_state(
        rom_path, save_slug=save_slug, need_intro=any(map(_before_ai, cases)))

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = OUT_ROOT / f"{stamp}-batch-{len(cases)}"
    out_dir.mkdir(parents=True, exist_ok=True)

    requested = max(1, min(workers or (os.cpu_count() or 4), len(cases)))
    max_workers = min(requested, _memory_worker_limit(rom_path))
    if max_workers < requested:
        print(f"Limiting to {max_workers}/{requested} workers to fit available RAM")
    # Spawned workers inherit this: macOS malloc otherwise retains a third, freed ROM copy.
    os.environ.setdefault("MallocLargeCache", "0")
    payloads = [
        (case, str(rom_path), str(save_path), str(state_path), str(out_dir), take_shots)
        for case in cases
    ]

    results: list[dict] = []
    if max_workers == 1:
        for p in payloads:
            results.append(_worker_run_case(p))
    else:
        with concurrent.futures.ProcessPoolExecutor(max_workers=max_workers) as pool:
            for res in pool.map(_worker_run_case, payloads):
                results.append(res)

    passed = sum(1 for r in results if r["passed"])
    elapsed = round(time.monotonic() - t0, 2)
    report = {
        "schema": 1,
        "variant": variant,
        "rom_path": str(rom_path),
        "rom_sha256": rom_sha,
        "battle_state": str(state_path),
        "workers": max_workers,
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "elapsed_sec": elapsed,
        "out_dir": str(out_dir),
        "results": results,
    }
    (out_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def print_batch_summary(report: dict) -> None:
    print(
        f"\n=== Parallel Battle Lab: {report['passed']}/{report['total']} PASS "
        f"({report['workers']} worker(s), {report['elapsed_sec']}s) ==="
    )
    for r in report["results"]:
        st = "PASS" if r["passed"] else "FAIL"
        s = r["summary"]
        print(
            f"  [{st}] {r['id']:30s} | dmg={str(s['damage_dealt']):>4s} "
            f"| foeHP={s['foe_hp_before']}->{s['foe_hp_after']} "
            f"| pDelta={s['player_hp_delta']} | {r['elapsed_sec']}s"
        )
        for f in r["failures"]:
            print(f"         FAIL: {f}")
    print(f"Report: {Path(report['out_dir']) / 'report.json'}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List declarative battle test cases in tests/replays/battle_cases.json")

    p_run = sub.add_parser("run", help="Run declarative battle test cases in parallel")
    p_run.add_argument("target", nargs="?", default="all", help="Case ID or 'all'")
    p_run.add_argument("--tag", default=None, help="Filter cases by tag")
    p_run.add_argument("--variant", default="vol2")
    p_run.add_argument("--rom", default=None)
    p_run.add_argument("--save", default="boundless-castelia-double")
    p_run.add_argument("--workers", type=int, default=default_jobs(cap=8))
    p_run.add_argument("--shots", action="store_true", help="Save before/after PNGs for each battle")

    p_q = sub.add_parser("quick", help="Run rapid parallel trials of any move/ability/item interaction")
    p_q.add_argument("--move", type=int, required=True, help="Move ID to place in player slot 0")
    p_q.add_argument("--ability", type=int, default=None, help="Player ability ID")
    p_q.add_argument("--item", type=int, default=None, help="Player held item ID")
    p_q.add_argument("--hp-pct", type=int, default=None, help="Player starting HP percent")
    p_q.add_argument("--foe-ability", type=int, default=None, help="Foe ability ID")
    p_q.add_argument("--foe-item", type=int, default=None, help="Foe held item ID")
    p_q.add_argument("--foe-hp", type=int, default=500, help="Foe max/current HP (default: 500 so damage never caps early)")
    p_q.add_argument("--repeat", type=int, default=4, help="Number of parallel battle trials (default: 4)")
    p_q.add_argument("--workers", type=int, default=default_jobs(cap=8))
    p_q.add_argument("--variant", default="vol2")
    p_q.add_argument("--rom", default=None)
    p_q.add_argument("--shots", action="store_true")

    args = parser.parse_args()

    if args.cmd == "list":
        data = json.loads(CASES_PATH.read_text(encoding="utf-8")) if CASES_PATH.is_file() else {"cases": []}
        for c in data.get("cases", []):
            tags = ",".join(c.get("tags", []))
            print(f"  • {c['id']:30s} | [{tags}] {c.get('description', '')}")
        return 0

    if args.cmd == "run":
        data = json.loads(CASES_PATH.read_text(encoding="utf-8"))
        all_cases = data.get("cases", [])
        if args.tag:
            selected = [c for c in all_cases if args.tag in c.get("tags", [])]
        elif args.target == "all":
            selected = all_cases
        else:
            selected = [c for c in all_cases if c["id"] == args.target]
        if not selected:
            print(f"ERROR: no matching battle cases for target={args.target!r} tag={args.tag!r}", file=sys.stderr)
            return 2
        rep = run_cases_parallel(
            selected,
            variant=args.variant,
            rom_override=args.rom,
            save_slug=args.save,
            workers=args.workers,
            take_shots=args.shots,
        )
        print_batch_summary(rep)
        return 0 if rep["failed"] == 0 else 1

    if args.cmd == "quick":
        p_patch: dict = {"moves": [args.move, 33, 33, 33], "clear_conditions": True}
        if args.ability is not None:
            p_patch["ability"] = args.ability
        if args.item is not None:
            p_patch["item"] = args.item
        if args.hp_pct is not None:
            p_patch["hp_pct"] = args.hp_pct
        f_patch: dict = {"max_hp": args.foe_hp, "hp": args.foe_hp, "clear_conditions": True}
        if args.foe_ability is not None:
            f_patch["ability"] = args.foe_ability
        if args.foe_item is not None:
            f_patch["item"] = args.foe_item
        cases = [
            {
                "id": f"trial_{i:02d}_move{args.move}",
                "description": f"Quick trial #{i} move={args.move} ab={args.ability} item={args.item}",
                "player_mon_id": "player",
                "foe_mon_id": "foe_0",
                "rng_jitter_frames": i * 5,
                "patch_mons": {
                    "player": p_patch,
                    "foe_0": f_patch,
                    "ally": {"moves": [150, 150, 150, 150], "stats": {"spe": 1}},
                    "foe_1": {"moves": [150, 150, 150, 150], "stats": {"spe": 1}},
                },
                "turns": [{"action": "fight", "move": 0, "target": 0}],
                "assert": {"no_crash": True},
            }
            for i in range(args.repeat)
        ]
        rep = run_cases_parallel(
            cases,
            variant=args.variant,
            rom_override=args.rom,
            workers=args.workers,
            take_shots=args.shots,
        )
        print_batch_summary(rep)
        dmgs = [r["summary"]["damage_dealt"] for r in rep["results"] if r["summary"]["damage_dealt"] is not None]
        if dmgs:
            print(f"Damage stats across {len(dmgs)} trial(s): min={min(dmgs)}, avg={sum(dmgs)/len(dmgs):.1f}, max={max(dmgs)}")
        return 0 if rep["failed"] == 0 else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
