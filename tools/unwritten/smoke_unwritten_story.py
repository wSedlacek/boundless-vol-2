#!/usr/bin/env python3
"""Headless Azahar live verification smoke-test for Pokémon Unwritten story beats.

Synthesizes isolated, cryptographically sealed 2 MiB Unwritten saves under
`build/replays/story_smoke/saves/` and runs hidden, zero-keyboard Azahar replays
against the staged `unwritten-debug` build to visually and programmatically
verify:
  0. act1_colress, act2_mother, act2_sister: Mistralton and both floors of Hugh’s house
  1. beat1a_aspertia_mom:    Act III Aspertia House (z=428) Mom wake-up & Dex glitch
  2. beat1b_aspertia_bianca: Act III Aspertia City (z=427) Bianca auth & 3-starter menu
     beat1c_olivine_n_split: N leaves the pier
  3. beat2a..beat2g:         The Act III chapters in order: Dragon's Den, the Ilex siege, the Kimono
                             Girls, Ho-Oh, New Bark Town, Hilbert's escape, and Silph Co. today and
                             three years ago. The join needs a person: Hilbert's own team has to beat
                             the Shadow Triad first
  4. beat3a_ilex_return1:    Relit Ilex Forest Shrine (z=1120, stage=4) -> Giant Chasm (z=604) warp
  5. beat3b_ilex_return2:    Ilex Forest Shrine (z=1120, stage=5) -> BW1 Accumula (z=1677) warp
  6. beat4_accumula_direct:  Direct boot into BW1 Accumula (z=1677, active_era=1, stage=5)
                             verifying plaza Return #2 confrontation & True Ending

Never mutates catalog saves or `~/Library/Application Support/Azahar/`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
PORT_TOOLS_DIR = ROOT / "tools" / "port"
for _p in (str(ROOT), str(ROOT / "tools"), str(PORT_TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import otel_tool  # noqa: E402
import replay_harness as rh  # noqa: E402
import save_factory as sf  # noqa: E402

OUT_ROOT = ROOT / "build" / "replays" / "story_smoke"
SAVES_DIR = OUT_ROOT / "saves"
RUNS_DIR = OUT_ROOT / "runs"

# Unwritten 2 MiB save geometry (mirrors compat/unwritten/src/unwritten_save_timeskip.h)
UNWRITTEN_SAVE_TOTAL_BYTES = 0x200000
UNWRITTEN_SAVE_FORMAT_VERSION = 3
UNWRITTEN_HDR_FLAG_KANTO_BEFORE_SINNOH = 1 << 6
UNWRITTEN_STATE_SIZE = 2984
UNWRITTEN_SHA256_OFFSET = 2948
UNWRITTEN_REUNION_OFFSET = 2812
UNWRITTEN_FLASH_SLOT_A_OFFSET = 0x0FC000
UNWRITTEN_FLASH_SLOT_B_OFFSET = 0x0FE000
UNWRITTEN_FLASH_COMMIT_OFFSET = 0x001FF0

UNWRITTEN_ERA_BW2 = 0
UNWRITTEN_ERA_BW1 = 1

STAGE_ACT3_JOHTO = 3
STAGE_ACT3_HILBERT_FOUND = 4
STAGE_RETURN1_CLEARED = 5
CHAPTER_START = 0
CHAPTER_SIEGE = 1
CHAPTER_KIDNAPPED = 2
CHAPTER_HO_OH = 3
CHAPTER_KANTO = 4
CHAPTER_ESCAPE = 5
CHAPTER_SAFFRON = 7
CHAPTER_SILPH_DONE = 8
CHAPTER_SHRINE_LIT = 9

# Eight Johto Badges, N at the Radio Tower and Celebi at Ilex: Dragon's Den stays shut without them.
DEN_FLAGS = {**{f: 1 for f in range(0x3F62, 0x3F6A)}, 0x3E2E: 1, 0x3E32: 1}
KIMONO_FLAGS = {f: 1 for f in range(0x3E70, 0x3E77)}
# Strong enough to win the story battles with Ice Beam alone, which few of their teams resist.
STORY_PARTY = {
    "all": {
        "level": 100,
        "max_hp": 999,
        "hp": 999,
        "item": 234,
        "moves": [58, 58, 58, 58],
        "stats": dict.fromkeys(("atk", "def", "spe", "spa", "spd"), 999),
    }
}

# Heals between siege fights recalculate Garchomp's stats. Give the fixture Huge Power,
# Choice Band and Crunch so it can still finish with one button after a heal.
PHYSICAL_PARTY = {"all": {**STORY_PARTY["all"], "exp": 1250000, "ability": 37, "item": 220, "moves": [242] * 4}}

DEFAULT_BASE_SAVE = "boundless-route19-starter"

# Retail BW2 EventWork IDs that instruct EventFieldContinue to rebuild zone NPCs fresh from a/1/2/6
EVENT_FLAG_CONTINUE_SCRIPT = 0x0965
EVENT_WORK_CONTINUE_SCRIPT = 0x4041

# Fast-forward boot through FMV -> Title -> Continue -> Overworld (exactly 5 A taps so zero
# stray A presses leak into the overworld after loading the save).
BOOT_STEPS: list[dict] = [
    {"wait": 300, "zl": True},
    {"tap": "A", "frames": 8, "gap": 150, "repeat": 5, "zl": True},
    {"wait": 180, "zl": True},
    {"wait": 90, "zl": False},
]


def _encode_gen5_name(name: str, max_chars: int = 16) -> bytes:
    chars = [ord(c) for c in name[: max_chars - 1]] + [0xFFFF]
    chars += [0xFFFF] * (max_chars - len(chars))
    return struct.pack(f"<{max_chars}H", *chars)


def _build_unwritten_state_bytes(
    *,
    active_era: int = UNWRITTEN_ERA_BW2,
    campaign_stage: int = STAGE_ACT3_JOHTO,
    ideology_choice: int = 1,
    bw1_started: int = 1,
    bw1_completed: int = 1,
    bw2_intro_pending: int = 0,
    bw1_badges: int = 0xFF,
    bw1_player_name: str = "Hilbert",
    act2_fracture_vault_active: int = 0,
    dex_snapshot_flags: int = 0,
    generation: int = 1,
    bw1_flags: dict[int, int] | None = None,
    bw1_works: dict[int, int] | None = None,
    header_flags: int = 0,
    partner_info: bytes | None = None,
    chapter: int | None = None,
) -> bytes:
    """Serialize a SHA-256-sealed 2984-byte `UnwrittenSaveState` struct."""
    st = bytearray(UNWRITTEN_STATE_SIZE)
    st[0:4] = b"UNWR"
    header_flags |= UNWRITTEN_HDR_FLAG_KANTO_BEFORE_SINNOH
    struct.pack_into("<HHQ", st, 4, UNWRITTEN_SAVE_FORMAT_VERSION, header_flags & 0xFFFF, generation)
    st[16] = active_era & 0xFF
    st[17] = bw1_started & 0xFF
    st[18] = bw1_completed & 0xFF
    st[19] = bw2_intro_pending & 0xFF
    st[20] = bw1_badges & 0xFF
    st[21] = 0  # bw1_starter
    st[22] = 0  # bw1_gender (Hilbert)
    st[23] = 0  # bw1_mega_ring_claimed
    st[24:56] = _encode_gen5_name(bw1_player_name, 16)
    struct.pack_into("<I", st, 56, 0)  # memory_link_flags
    st[60] = campaign_stage & 0xFF
    st[61] = ideology_choice & 0xFF
    st[62] = act2_fracture_vault_active & 0xFF
    st[63] = dex_snapshot_flags & 0xFF
    # bw1_flags[0x0965] = 1 when starting directly in BW1 so EventFieldContinue spawns BW1 NPCs
    if active_era == UNWRITTEN_ERA_BW1:
        st[120 + (EVENT_FLAG_CONTINUE_SCRIPT >> 3)] |= 1 << (EVENT_FLAG_CONTINUE_SCRIPT & 7)
        if bw1_flags:
            for fl, val in bw1_flags.items():
                if 0 <= fl < 3072:
                    if val:
                        st[120 + (fl >> 3)] |= 1 << (fl & 7)
                    else:
                        st[120 + (fl >> 3)] &= ~(1 << (fl & 7))
    # bw1_works[0x41F0 - 0x4000] = ideology_choice (offset 504 + 0x1F0 * 2 = 1496)
    struct.pack_into("<H", st, 504 + 0x1F0 * 2, ideology_choice & 0xFFFF)
    if active_era == UNWRITTEN_ERA_BW1 and bw1_works:
        for wid, val in bw1_works.items():
            idx = wid - 0x4000 if wid >= 0x4000 else wid
            if 0 <= idx < 512:
                struct.pack_into("<H", st, 504 + idx * 2, val & 0xFFFF)

    if partner_info is not None:
        partner_off = UNWRITTEN_SHA256_OFFSET - 6 * 236  # 1532
        st[partner_off : partner_off + len(partner_info)] = partner_info[:32]
    if chapter is not None:
        phase = 0 if chapter < CHAPTER_ESCAPE else 1 if chapter == CHAPTER_ESCAPE else 2
        struct.pack_into("<4sBB", st, UNWRITTEN_REUNION_OFFSET, b"V3RE", phase, chapter)
    digest = hashlib.sha256(bytes(st[:UNWRITTEN_SHA256_OFFSET])).digest()
    st[UNWRITTEN_SHA256_OFFSET : UNWRITTEN_SHA256_OFFSET + 32] = digest
    return bytes(st)


def build_unwritten_story_save(
    out_path: Path,
    *,
    zone_id: int,
    tile_x: float,
    tile_z: float,
    campaign_stage: int,
    active_era: int = UNWRITTEN_ERA_BW2,
    world_y: int = 0,
    rotation: int = 0,
    flags: dict[int, int] | None = None,
    rgnf_flags: dict[int, int] | None = None,
    evars: dict[int, int] | None = None,
    base_save: str = DEFAULT_BASE_SAVE,
    instant_ui: bool = True,
    text_speed: str = "fast",
    player_gender: int | None = None,
    player_name: str | None = None,
    playing_hilbert: bool = False,
    bw1_badges: int = 0xFF,
    party_slots: dict | None = None,
    rgnv_vars: dict[int, int] | None = None,
    rgnv_flags: dict[int, int] | None = None,
    chapter: int | None = None,
) -> Path:
    """Create a cryptographically sealed 2 MiB Unwritten save in `out_path`."""
    base_path, _ = rh.resolve_save(base_save)
    raw_1m = base_path.read_bytes()

    merged_flags = {EVENT_FLAG_CONTINUE_SCRIPT: 1}
    if flags:
        merged_flags.update(flags)
    merged_vars = {EVENT_WORK_CONTINUE_SCRIPT: 0}
    if evars and active_era != UNWRITTEN_ERA_BW1:
        merged_vars.update(evars)

    cond: dict = {
        "zone": zone_id,
        "tile": (tile_x, tile_z),
        "text_speed": text_speed,
        "cgear": False,
        "instant_ui": bool(instant_ui),
        "ow_encounters": False,
        "full_heal": True,
        "flags": {hex(k): int(v) for k, v in merged_flags.items()},
        "vars": {hex(k): int(v) for k, v in merged_vars.items()},
    }

    if party_slots:
        cond["party_slots"] = party_slots
    patched_1m, _summary = sf.apply_conditions(raw_1m, cond)
    buf = bytearray(patched_1m)

    # Populate PlayerSave.nowSpawn (+0x00), nextSpawn (+0x38), placeNameZoneId (+0x76),
    # and optional world_y / rotation in location (+0x80) so EventFieldContinue
    # (triggered by EVENT_FLAG_CONTINUE_SCRIPT=1) spawns cleanly at the exact zone/tile
    # with ALL overworld NPCs freshly rebuilt from a/1/2/6!
    x_fx = sf._coordinate_fx32(tile_x)
    z_fx = sf._coordinate_fx32(tile_z)
    spawn_info = struct.pack(
        "<IhhhHIiii",
        1,              # ZONE_SPAWN_CHANGE_TYPE_POSITION
        zone_id,        # s16 zoneId
        -1,             # s16 warpId (-1 for position spawn)
        rotation,       # s16 warpDirection (0=UP, 1=DOWN, 2=LEFT, 3=RIGHT)
        0,              # u16 positionWeightBits
        0,              # BOOL isRail = FALSE
        x_fx,           # VecFx32.x
        int(world_y),   # VecFx32.y
        z_fx,           # VecFx32.z
    )
    # Default Act II/III story captures to Rosa (gender=1); Act I or playing_hilbert=True to Hilbert (gender=0).
    eff_gender = (0 if (active_era == UNWRITTEN_ERA_BW1 or playing_hilbert) else 1) if player_gender is None else int(player_gender)
    eff_name = ("Rosa" if eff_gender == 1 else "Hilbert") if player_name is None else player_name
    encoded_name = _encode_gen5_name(eff_name, 8)
    partner_info_bytes: bytes | None = None
    for bank_base in (sf.BB2_MAIN_OFFSET, sf.BB2_BACKUP_OFFSET):
        _, tsz, mag = struct.unpack_from("<III", buf, bank_base + sf.BB2_FOOTER_OFFSET)
        if tsz != sf.BB2_TOTAL_SIZE or mag != sf.BB2_MAGIC:
            continue
        trainer_off = bank_base + sf.BB2_BLOCKS[sf.BLK_TRAINER][0]
        # Keep each protagonist's public ID stable when a replay starts on the other trainer.
        if playing_hilbert or (chapter is None and active_era == UNWRITTEN_ERA_BW1):
            buf[trainer_off + 0x14] ^= 1
        if (playing_hilbert or chapter is not None) and partner_info_bytes is None:
            # Snapshot the other Trainer (`PlayerInfo` is 0x20 bytes at trainer_off+4..trainer_off+0x24)
            p_buf = bytearray(buf[trainer_off + 0x04 : trainer_off + 0x24])
            p_buf[0x00:0x10] = _encode_gen5_name("Rosa" if playing_hilbert else "Hilbert", 8)
            p_buf[0x10] ^= 1
            p_buf[0x1C] = 8 if playing_hilbert else 0
            p_buf[0x1D] = 1 if playing_hilbert else 0
            partner_info_bytes = bytes(p_buf)
        buf[trainer_off + 0x04 : trainer_off + 0x14] = encoded_name
        buf[trainer_off + 0x20] = 8 if eff_gender == 1 else 0  # unionView
        buf[trainer_off + 0x21] = eff_gender & 1               # gender (1=Rosa, 0=Nate/Hilbert)
        player_off = bank_base + sf.BB2_BLOCKS[sf.BLK_PLAYER][0]
        buf[player_off + 0x00 : player_off + 0x1C] = spawn_info  # nowSpawn
        buf[player_off + 0x38 : player_off + 0x54] = spawn_info  # nextSpawn
        struct.pack_into("<H", buf, player_off + 0x76, zone_id & 0xFFFF)  # placeNameZoneId
        loc_off = player_off + 0x80
        struct.pack_into("<i", buf, loc_off + 8, int(world_y))
        struct.pack_into("<h", buf, loc_off + 20, int(rotation))

    # Optional extended region flags (0x3400..0x3FFF) stored in B2DEXEXT RGNF TLV
    if rgnf_flags:
        tlv_order = (b"ITEM", b"EVNT", b"FUSN", b"TMHM", b"RGNF", b"RGNV", b"HVAR")
        for slot_base in sf.BB2_DEXEXT_SLOTS:
            if buf[slot_base : slot_base + 8] != sf.BB2_DEXEXT_MAGIC:
                continue
            p_start = slot_base + sf.BB2_DEXEXT_HEADER_SIZE
            psz = struct.unpack_from("<I", buf, slot_base + 0x0C)[0]
            payload = bytearray(buf[p_start : p_start + psz])
            form_cnt = struct.unpack_from("<I", payload, 0x44DC)[0]
            pos = 0x44E0 + form_cnt * 20
            rgnf_off: int | None = None
            ins_pos = psz
            while pos + 8 <= len(payload):
                tag = bytes(payload[pos : pos + 4])
                bsz = struct.unpack_from("<H", payload, pos + 6)[0]
                if tag == b"RGNF":
                    rgnf_off = pos + 8
                    break
                if tag in tlv_order and tlv_order.index(tag) > tlv_order.index(b"RGNF"):
                    ins_pos = pos
                    break
                pos += 8 + bsz
            if rgnf_off is None:
                chunk = b"RGNF" + struct.pack("<HH", 1, 0x180) + bytes(0x180)
                payload[ins_pos:ins_pos] = chunk
                rgnf_off = ins_pos + 8
            for fid, fval in rgnf_flags.items():
                if not 0x3400 <= fid <= 0x3FFF:
                    raise ValueError(f"rgnf_flag 0x{fid:04X} out of 0x3400..0x3FFF range")
                byte_idx = rgnf_off + ((fid - 0x3400) >> 3)
                bit = 1 << (fid & 7)
                if fval:
                    payload[byte_idx] |= bit
                else:
                    payload[byte_idx] &= ~bit
            new_psz = len(payload)
            buf[p_start : p_start + new_psz] = payload
            buf[p_start + new_psz : slot_base + sf.BB2_DEXEXT_COMMIT_OFFSET] = (
                b"\xff" * (slot_base + sf.BB2_DEXEXT_COMMIT_OFFSET - (p_start + new_psz))
            )
            struct.pack_into("<I", buf, slot_base + 0x0C, new_psz)

    # Region flags and variables use the existing RGNV and HVAR blocks.
    if rgnv_vars or rgnv_flags:
        tlv_order = (b"ITEM", b"EVNT", b"FUSN", b"TMHM", b"RGNF", b"RGNV", b"HVAR")
        for slot_base in sf.BB2_DEXEXT_SLOTS:
            if buf[slot_base : slot_base + 8] != sf.BB2_DEXEXT_MAGIC:
                continue
            p_start = slot_base + sf.BB2_DEXEXT_HEADER_SIZE
            psz = struct.unpack_from("<I", buf, slot_base + 0x0C)[0]
            payload = bytearray(buf[p_start : p_start + psz])
            form_cnt = struct.unpack_from("<I", payload, 0x44DC)[0]
            pos = 0x44E0 + form_cnt * 20
            rgnv_off: int | None = None
            ins_pos = psz
            while pos + 8 <= len(payload):
                tag = bytes(payload[pos : pos + 4])
                bsz = struct.unpack_from("<H", payload, pos + 6)[0]
                if tag == b"RGNV":
                    rgnv_off = pos + 8
                    break
                if tag in tlv_order and tlv_order.index(tag) > tlv_order.index(b"RGNV"):
                    ins_pos = pos
                    break
                pos += 8 + bsz
            if rgnv_off is None:
                chunk = b"RGNV" + struct.pack("<HH", 1, 0x240) + bytes(0x240)
                payload[ins_pos:ins_pos] = chunk
                rgnv_off = ins_pos + 8
            for fid, fval in (rgnv_flags or {}).items():
                if not 0x4400 <= fid <= 0x45FF:
                    raise ValueError(f"rgnv_flag 0x{fid:04X} out of 0x4400..0x45FF range")
                byte_idx = rgnv_off + 0x200 + ((fid - 0x4400) >> 3)
                bit = 1 << (fid & 7)
                if fval:
                    payload[byte_idx] |= bit
                else:
                    payload[byte_idx] &= ~bit
            for vid, vval in (rgnv_vars or {}).items():
                if 0x5080 <= vid <= 0x50BF:
                    pos = rgnv_off + 0x240
                    if payload[pos : pos + 4] != b"HVAR":
                        payload[pos:pos] = b"HVAR" + struct.pack("<HH", 1, 0x80) + bytes(0x80)
                    elif payload[pos + 4 : pos + 8] != struct.pack("<HH", 1, 0x80):
                        raise ValueError("Invalid HVAR block")
                    offset = pos + 8 + (vid - 0x5080) * 2
                elif 0x5100 <= vid <= 0x51FF:
                    offset = rgnv_off + (vid - 0x5100) * 2
                else:
                    raise ValueError(f"Work 0x{vid:04X} outside HVAR and RGNV")
                struct.pack_into("<H", payload, offset, vval & 0xFFFF)
            new_psz = len(payload)
            if p_start + new_psz > slot_base + sf.BB2_DEXEXT_COMMIT_OFFSET:
                raise ValueError("Extended save payload exceeds slot capacity")
            buf[p_start : p_start + new_psz] = payload
            buf[p_start + new_psz : slot_base + sf.BB2_DEXEXT_COMMIT_OFFSET] = (
                bytes([0xFF]) * (slot_base + sf.BB2_DEXEXT_COMMIT_OFFSET - (p_start + new_psz))
            )
            struct.pack_into("<I", buf, slot_base + 0x0C, new_psz)

    sf._reseal_boundless_1m(buf)

    # Pad to 2 MiB with 0xFF flash erase fill
    if len(buf) < UNWRITTEN_SAVE_TOTAL_BYTES:
        buf.extend(b"\xff" * (UNWRITTEN_SAVE_TOTAL_BYTES - len(buf)))

    # Write UnwrittenSaveState into Slot A (bound to B2DEXEXT slot 0) and Slot B (bound to slot 1)
    v3_hdr_flags = ((1 << 8) | (1 << 9)) if playing_hilbert else (1 << 8) if chapter is not None else 0
    v3_state = _build_unwritten_state_bytes(
        active_era=active_era,
        campaign_stage=campaign_stage,
        bw1_badges=bw1_badges,
        bw1_flags=flags if active_era == UNWRITTEN_ERA_BW1 else None,
        bw1_works=evars if active_era == UNWRITTEN_ERA_BW1 else None,
        header_flags=v3_hdr_flags,
        partner_info=partner_info_bytes,
        chapter=chapter,
    )
    v3_digest = v3_state[UNWRITTEN_SHA256_OFFSET : UNWRITTEN_SHA256_OFFSET + 32]

    for dexext_base, v3_slot_off in (
        (sf.BB2_DEXEXT_SLOTS[0], UNWRITTEN_FLASH_SLOT_A_OFFSET),
        (sf.BB2_DEXEXT_SLOTS[1], UNWRITTEN_FLASH_SLOT_B_OFFSET),
    ):
        slot_sha = bytes(buf[dexext_base + 0x54 : dexext_base + 0x74])
        commit = hashlib.sha256(slot_sha + v3_digest).digest()[:16]
        buf[v3_slot_off : v3_slot_off + len(v3_state)] = v3_state
        buf[v3_slot_off + UNWRITTEN_FLASH_COMMIT_OFFSET : v3_slot_off + UNWRITTEN_FLASH_COMMIT_OFFSET + 16] = commit

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(bytes(buf))
    return out_path


def _tap_and_shot(label: str, btn: str = "A", *, hold: int = 6, wait: int = 45) -> list[dict]:
    return [
        {"tap": btn, "frames": hold, "gap": wait},
        {"shot": label},
    ]


def _mash(prefix: str, count: int, every: int, *, gap: int = 50, fast: bool = False) -> list[dict]:
    """Press A `count` times with a shot every `every` presses; `fast` holds ZL to speed battles up."""
    steps: list[dict] = []
    for i in range(1, count + 1):
        steps.append({"tap": "A", "frames": 4, "gap": gap, **({"zl": True} if fast else {})})
        if i % every == 0:
            steps.append({"shot": f"{prefix}_{i // every:02d}"})
    return steps


def _walk(*moves: tuple[str, int]) -> list[dict]:
    return [{"tap": key, "frames": frames, "gap": 25} for key, frames in moves]


def _chapter_beat(
    description: str,
    zone: int,
    x: int,
    z: int,
    chapter: int,
    steps: list[dict],
    *,
    stage: int = STAGE_ACT3_JOHTO,
    world_y: int = 0,
    physical: bool = False,
    flags: dict[int, int] | None = None,
    must_contain: tuple[str, ...] = (),
    timeout: int = 900,
) -> dict:
    return {
        "description": description,
        "save_cfg": {
            "zone_id": zone,
            "tile_x": x + 0.5,
            "tile_z": z + 0.5,
            "campaign_stage": stage,
            "world_y": world_y,
            "chapter": chapter,
            "rgnf_flags": flags,
            "party_slots": PHYSICAL_PARTY if physical else STORY_PARTY,
            "base_save": "milestone-postgame-champion",
        },
        "steps": BOOT_STEPS + [{"shot": "00_start"}] + steps + [{"shot_done": True}],
        "must_contain": list(must_contain),
        "timeout": timeout,
    }


def _conversation(zone: int, x: int, z: int, facing: str, script: int, *, gap: int = 38, **save) -> dict:
    return {
        "save_cfg": {"zone_id": zone, "tile_x": x + 0.5, "tile_z": z + 0.5, **save},
        "steps": (
            BOOT_STEPS + [{"shot": "start"}] + _walk((facing, 3))
            + _mash("line", 7, 1, gap=gap) + [{"shot_done": True}]
        ),
        "must_contain": [f"field script started zone={zone} script={script}"],
    }


def build_beats() -> dict[str, dict]:
    """Return all live Unwritten story smoke-test beat definitions."""
    return {
        "act1_colress": {
            "description": "Mistralton City: Colress asks about N",
            **_conversation(1387, 102, 307, "LEFT", 15, gap=40, campaign_stage=0, active_era=UNWRITTEN_ERA_BW1, bw1_badges=31),
        },
        "act2_mother": {
            "description": "Hugh's mother downstairs in Aspertia",
            **_conversation(429, 6, 5, "UP", 1, campaign_stage=1),
        },
        "act2_sister": {
            "description": "Hugh's sister upstairs in Aspertia",
            **_conversation(430, 4, 11, "DOWN", 2, campaign_stage=1, flags={0x0323: 0, 0x03C5: 0}),
        },
        "beat1a_aspertia_mom": {
            "description": "Act III Aspertia House (z=428): Mom wake-up dialogue & Pokédex glitch",
            "save_cfg": {
                "zone_id": 428,
                "tile_x": 4.5,
                "tile_z": 6.5,
                "campaign_stage": STAGE_ACT3_JOHTO,
                "active_era": UNWRITTEN_ERA_BW2,
                "flags": {0x02E4: 0},
                "instant_ui": False,
            },
            "steps": (
                BOOT_STEPS + [{"shot": "start"}] + _walk(("UP", 3))
                + _mash("wake", 16, 1, gap=54) + [{"shot_done": True}]
            ),
            "must_contain": ["field script started zone=428 script=4"],
            "timeout": 180,
        },
        "beat1b_aspertia_bianca": {
            "description": "Act III Aspertia Overlook (z=427): Bianca Pokédex auth + Grookey/Fennekin/Popplio menu",
            "save_cfg": {
                "zone_id": 427,
                "tile_x": 36.5,
                "tile_z": 710.5,
                "world_y": 589824,
                "campaign_stage": STAGE_ACT3_JOHTO,
                "active_era": UNWRITTEN_ERA_BW2,
                "flags": {0x02E7: 1},
            },
            "steps": (
                BOOT_STEPS
                + [{"shot": "01_aspertia_overworld"}]
                + [{"tap": "UP", "frames": 3, "gap": 12}]
                + _mash("bianca", 8, 1, gap=50)
                + [{"wait": 440}, {"shot": "juniper_offer"}]
                + _mash("choose", 16, 2, gap=52)
                + _mash("sendoff", 5, 1, gap=54)
                + [{"shot_done": True}]
            ),
            "must_contain": ["Story Action 1"],
            "timeout": 180,
        },
        "beat1c_olivine_n_split": {
            "description": "Olivine Harbor (z=1025, stage=3): N splits up and walks away off the pier",
            "save_cfg": {
                "zone_id": 1025,
                "tile_x": 60.5,
                "tile_z": 55.5,
                "world_y": 65536,
                "campaign_stage": STAGE_ACT3_JOHTO,
                "active_era": UNWRITTEN_ERA_BW2,
            },
            "steps": (
                BOOT_STEPS
                + [{"shot": "01_olivine_harbor_n"}]
                + [{"tap": "UP", "frames": 3, "gap": 12}]
                + _mash("pier", 16, 1)
                + [{"wait": 160}, {"shot": "departed"}]
                + [{"shot_done": True}]
            ),
            "must_contain": ["field script started zone=1025 script=4"],
            "timeout": 180,
        },
        "beat2a_dragons_den": _chapter_beat(
            "Dragon's Den (z=1182): Rosa finds Hilbert, N arrives, and both leave for Ilex without her",
            1182, 30, 42, CHAPTER_START, _walk(("UP", 3)) + _mash("den", 50, 2), flags=DEN_FLAGS,
            must_contain=("field script started zone=1182 script=7",),
        ),
        "beat2b_ilex_siege": _chapter_beat(
            "Ilex Forest (z=1120): the siege, four battles, and N and Hilbert taken to Kanto",
            1120, 48, 91, CHAPTER_SIEGE,
            _walk(("UP", 18)) + _mash("talk", 12, 2) + _mash("battle", 376, 8, fast=True),
            physical=True,
            must_contain=("trainer=1247,", "trainer=1248,", "trainer=1244,", "trainer=1249,"),
        ),
        "beat2c_theater": _chapter_beat(
            "Ecruteak Dance Theater (z=1100): the last Kimono Girl, the wing, and the climb up Bell Tower",
            1100, 16, 20, CHAPTER_KIDNAPPED,
            _walk(("UP", 12)) + _mash("last", 144, 4, fast=True),
            flags={f: 1 for f in (0x3E70, 0x3E71, 0x3E72, 0x3E73, 0x3E76)},
            physical=True,
            must_contain=("item gained id=483 delta=+1", "field script started zone=1216"),
        ),
        "beat2d_ho_oh": _chapter_beat(
            "Bell Tower roof (z=1216): knocking out Ho-Oh leads to the ash ending",
            1216, 23, 26, CHAPTER_KIDNAPPED,
            _walk(("UP", 3)) + _mash("challenge", 5, 1) + _mash("hooh", 34, 2, fast=True)
            + [{"wait": 540, "zl": True}, {"shot": "ash_ending"}],
            world_y=262144, flags={**KIMONO_FLAGS, 0x3E6F: 1},
            must_contain=("gag ending: not saved", "ending: THE END"),
        ),
        "beat2e_new_bark": _chapter_beat(
            "Professor Elm's lab (z=1185): Elm, the Shadow Triad and Silver's boat to Tohjo Falls",
            1185, 12, 19, CHAPTER_HO_OH, _mash("newbark", 124, 4, fast=True),
            physical=True, must_contain=("field script started zone=1218",),
        ),
        "beat2f_escape": _chapter_beat(
            "Power Plant (z=1270): the blackout, then Hilbert's escape (z=1269) up to the Shadow Triad",
            1270, 12, 18, CHAPTER_KANTO,
            _mash("blackout", 85, 17, fast=True) + _mash("wake", 16, 4) + _walk(("UP", 4), ("RIGHT", 200))
            + _mash("guard", 75, 15, fast=True) + _mash("n", 12, 3) + _walk(("DOWN", 20), ("RIGHT", 60))
            + _mash("triad", 6, 1),
            flags={0x3E68: 1},
            must_contain=("escape begins", "field script started zone=1269 script=5"),
        ),
        "beat2g_silph": _chapter_beat(
            "Silph Co. (z=1271): Giovanni goes through the opening and the player follows",
            1271, 9, 13, CHAPTER_SAFFRON,
            _walk(("UP", 40)) + _mash("grunt", 60, 10, fast=True) + _walk(("UP", 60), ("RIGHT", 40), ("UP", 60))
            + _mash("giovanni", 20, 2) + _walk(("UP", 60)) + _mash("past", 170, 10, fast=True),
            stage=STAGE_ACT3_HILBERT_FOUND,
            must_contain=("field script started zone=1272", "trainer=1178,"),
        ),
        "beat3a_ilex_return1": {
            "description": "Ilex Forest Shrine (z=1120, stage=4, chapter 8): Ho-Oh relights the shrine -> Giant Chasm warp",
            "save_cfg": {
                "zone_id": 1120,
                "tile_x": 48.5,
                "tile_z": 88.5,
                "campaign_stage": STAGE_ACT3_HILBERT_FOUND,
                "chapter": CHAPTER_SILPH_DONE,
                "active_era": UNWRITTEN_ERA_BW2,
            },
            "steps": (
                BOOT_STEPS
                + [{"shot": "01_ilex_shrine"}]
                + [{"tap": "UP", "frames": 3, "gap": 12}]
                # Ho-Oh relights the shrine, then the prompt, YES, and the warp
                + _mash("r1", 30, 2, gap=60)
                + [{"wait": 180, "zl": True}]
                + [{"shot": "09_giant_chasm_arrived"}]
                + [{"shot_done": True}]
            ),
            "must_contain": ["Story Action 3", "field script started zone=604"],
            "timeout": 180,
        },
        "beat3b_ilex_return2": {
            "description": "Ilex Shrine after Giant Chasm: automatic farewell and return to Accumula",
            "save_cfg": {
                "zone_id": 1120,
                "tile_x": 48.5,
                "tile_z": 88.5,
                "campaign_stage": STAGE_RETURN1_CLEARED,
                "chapter": CHAPTER_SHRINE_LIT,
                "active_era": UNWRITTEN_ERA_BW2,
            },
            "steps": (
                BOOT_STEPS
                + [{"shot": "01_ilex_shrine_r2"}]
                + _mash("r2", 72, 4, gap=64, fast=True)
                + [{"shot_done": True}]
            ),
            "must_contain": ["Story Action 4", "field script started zone=1677 script=12"],
            "timeout": 200,
        },
        "beat4_accumula_direct": {
            "description": "One answer in Accumula cuts straight to the credits",
            "save_cfg": {
                "zone_id": 1677,
                "tile_x": 786.5,
                "tile_z": 658.5,
                "campaign_stage": STAGE_RETURN1_CLEARED,
                "active_era": UNWRITTEN_ERA_BW1,
                "chapter": 9,
                "playing_hilbert": True,
                "flags": {0x208: 1, 0x209: 1, 0x20A: 1, 0x20B: 1, 0x20C: 0, 0x20D: 1, 0x210: 0, 0x27D: 1},
            },
            "steps": (
                BOOT_STEPS
                + _mash("question", 3, 1, gap=64)
                + _tap_and_shot("reask", "B", wait=115)
                + _tap_and_shot("confused", "B", wait=115)
                + _tap_and_shot("refused", "B", wait=120)
                # Stop on THE END. Dismissing it restarts the game and resets the replay clock.
                + [{"wait": 720, "zl": True}, {"shot": "credits"}]
                + _tap_and_shot("the_end", "START", wait=300)
                + [{"shot_done": True}]
            ),
            "must_contain": ["Story Action 5", "ending: credits", "ending: THE END"],
            "timeout": 300,
        },
    }


def run_beat(name: str, spec: dict, *, base_save: str = DEFAULT_BASE_SAVE) -> dict:
    save_path = SAVES_DIR / f"{name}.sav"
    build_unwritten_story_save(save_path, **{"base_save": base_save, **spec["save_cfg"]})

    out_dir = RUNS_DIR / name
    out_dir.mkdir(parents=True, exist_ok=True)

    scenario = {
        "save": str(save_path),
        "target": "unwritten-debug",
        "steps": spec["steps"],
        "crop": "both",
        "sheet": True,
        "cols": 4,
        "timeout": spec.get("timeout", 180),
        "assert": {
            "no_fatal": True,
            "min_shots": sum("shot" in step or bool(step.get("shot_done")) for step in spec["steps"]),
            "must_contain": spec.get("must_contain", []),
        },
    }
    rep = rh.run_script_scenario(
        name,
        scenario,
        save_override=str(save_path),
        target_override="unwritten-debug",
        out_dir=out_dir,
        window_mode="hidden",
    )

    # Extract readable log.txt from telemetry.otel.bin (or legacy .otel.jsonl) for easy inspection
    otel_bin = out_dir / "telemetry.otel.bin"
    otel_jsonl = out_dir / "telemetry.otel.jsonl"
    if otel_bin.is_file():
        readable = otel_tool.extract_searchable_log_text(otel_bin.read_bytes())
        (out_dir / "log.txt").write_text(readable, encoding="utf-8")
    elif otel_jsonl.is_file():
        readable = otel_tool.extract_searchable_log_text(otel_jsonl.read_text(errors="ignore"))
        (out_dir / "log.txt").write_text(readable, encoding="utf-8")

    return rep


def main(argv: list[str] | None = None) -> int:
    beats = build_beats()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--beat",
        default="all",
        help=f"Beat name or 'all' (choices: {', '.join(beats)})",
    )
    parser.add_argument("--base-save", default=DEFAULT_BASE_SAVE, help="Base 1 MiB catalog save slug")
    parser.add_argument("--list", action="store_true", help="List available story beats and exit")
    args = parser.parse_args(argv)

    if args.list:
        for k, v in beats.items():
            print(f"  {k:24s} — {v['description']}")
        return 0

    selected = list(beats.keys()) if args.beat == "all" else [b.strip() for b in args.beat.split(",") if b.strip()]
    for b in selected:
        if b not in beats:
            parser.error(f"Unknown beat {b!r}; choices: {', '.join(beats)}")

    results: list[dict] = []
    any_failed = False
    for name in selected:
        print(f"\n=== Running {name}: {beats[name]['description']} ===", flush=True)
        rep = run_beat(name, beats[name], base_save=args.base_save)
        rh.print_report_summary(rep)
        results.append(
            {
                "beat": name,
                "result": rep["result"],
                "shots": len(rep.get("shots", [])),
                "sheet": rep.get("sheet"),
                "out_dir": rep.get("out_dir"),
                "failures": rep.get("failures", []),
            }
        )
        if rep["result"] != "pass":
            any_failed = True

    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    summary_path = OUT_ROOT / "summary.json"
    summary_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"\nSummary written to {summary_path}")
    return 1 if any_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
