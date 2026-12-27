#!/usr/bin/env python3
"""Headless Azahar live verification smoke-test for Boundless Vol. III story beats.

Synthesizes isolated, cryptographically sealed 2 MiB Vol. III saves under
`build/replays/story_smoke/saves/` and runs hidden, zero-keyboard Azahar replays
against the staged `boundless-vol3-debug` build to visually and programmatically
verify:
  1. beat1a_aspertia_mom:    Act III Aspertia House (z=428) Mom wake-up & Dex glitch
  2. beat1b_aspertia_bianca: Act III Aspertia City (z=427) Bianca auth & 3-starter menu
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

# Vol. III 2 MiB save geometry (mirrors compat/boundless-vol3/src/vol3_save_timeskip.h)
VOL3_SAVE_TOTAL_BYTES = 0x200000
VOL3_SAVE_FORMAT_VERSION = 3
VOL3_STATE_SIZE = 2984
VOL3_SHA256_OFFSET = 2948
VOL3_REUNION_OFFSET = 2812
VOL3_FLASH_SLOT_A_OFFSET = 0x0FC000
VOL3_FLASH_SLOT_B_OFFSET = 0x0FE000
VOL3_FLASH_COMMIT_OFFSET = 0x001FF0

VOL3_ERA_BW2 = 0
VOL3_ERA_BW1 = 1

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


def _build_vol3_state_bytes(
    *,
    active_era: int = VOL3_ERA_BW2,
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
    """Serialize a SHA-256-sealed 2984-byte `Vol3SaveState` struct."""
    st = bytearray(VOL3_STATE_SIZE)
    st[0:4] = b"V3BW"
    struct.pack_into("<HHQ", st, 4, VOL3_SAVE_FORMAT_VERSION, header_flags & 0xFFFF, generation)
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
    if active_era == VOL3_ERA_BW1:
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
    if active_era == VOL3_ERA_BW1 and bw1_works:
        for wid, val in bw1_works.items():
            idx = wid - 0x4000 if wid >= 0x4000 else wid
            if 0 <= idx < 512:
                struct.pack_into("<H", st, 504 + idx * 2, val & 0xFFFF)

    if partner_info is not None:
        partner_off = VOL3_SHA256_OFFSET - 6 * 236  # 1532
        st[partner_off : partner_off + len(partner_info)] = partner_info[:32]
    if chapter is not None:
        phase = 0 if chapter < CHAPTER_ESCAPE else 1 if chapter == CHAPTER_ESCAPE else 2
        struct.pack_into("<4sBB", st, VOL3_REUNION_OFFSET, b"V3RE", phase, chapter)
    digest = hashlib.sha256(bytes(st[:VOL3_SHA256_OFFSET])).digest()
    st[VOL3_SHA256_OFFSET : VOL3_SHA256_OFFSET + 32] = digest
    return bytes(st)


def build_vol3_story_save(
    out_path: Path,
    *,
    zone_id: int,
    tile_x: float,
    tile_z: float,
    campaign_stage: int,
    active_era: int = VOL3_ERA_BW2,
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
    chapter: int | None = None,
) -> Path:
    """Create a cryptographically sealed 2 MiB Vol. III save in `out_path`."""
    base_path, _ = rh.resolve_save(base_save)
    raw_1m = base_path.read_bytes()

    merged_flags = {EVENT_FLAG_CONTINUE_SCRIPT: 1}
    if flags:
        merged_flags.update(flags)
    merged_vars = {EVENT_WORK_CONTINUE_SCRIPT: 0}
    if evars and active_era != VOL3_ERA_BW1:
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
    eff_gender = (0 if (active_era == VOL3_ERA_BW1 or playing_hilbert) else 1) if player_gender is None else int(player_gender)
    eff_name = ("Rosa" if eff_gender == 1 else "Hilbert") if player_name is None else player_name
    encoded_name = _encode_gen5_name(eff_name, 8)
    partner_info_bytes: bytes | None = None
    for bank_base in (sf.BB2_MAIN_OFFSET, sf.BB2_BACKUP_OFFSET):
        _, tsz, mag = struct.unpack_from("<III", buf, bank_base + sf.BB2_FOOTER_OFFSET)
        if tsz != sf.BB2_TOTAL_SIZE or mag != sf.BB2_MAGIC:
            continue
        trainer_off = bank_base + sf.BB2_BLOCKS[sf.BLK_TRAINER][0]
        if (playing_hilbert or chapter is not None) and partner_info_bytes is None:
            # Snapshot the other Trainer (`PlayerInfo` is 0x20 bytes at trainer_off+4..trainer_off+0x24)
            p_buf = bytearray(buf[trainer_off + 0x04 : trainer_off + 0x24])
            p_buf[0x00:0x10] = _encode_gen5_name("Rosa" if playing_hilbert else "Hilbert", 8)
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

    # Optional extended region variables (0x5100..0x51FF) stored in B2DEXEXT RGNV TLV (0x240 bytes)
    if rgnv_vars:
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
            for vid, vval in rgnv_vars.items():
                if not 0x5100 <= vid <= 0x51FF:
                    raise ValueError(f"rgnv_var 0x{vid:04X} out of 0x5100..0x51FF range")
                struct.pack_into("<H", payload, rgnv_off + (vid - 0x5100) * 2, vval & 0xFFFF)
            new_psz = len(payload)
            buf[p_start : p_start + new_psz] = payload
            buf[p_start + new_psz : slot_base + sf.BB2_DEXEXT_COMMIT_OFFSET] = (
                bytes([0xFF]) * (slot_base + sf.BB2_DEXEXT_COMMIT_OFFSET - (p_start + new_psz))
            )
            struct.pack_into("<I", buf, slot_base + 0x0C, new_psz)

    sf._reseal_boundless_1m(buf)

    # Pad to 2 MiB with 0xFF flash erase fill
    if len(buf) < VOL3_SAVE_TOTAL_BYTES:
        buf.extend(b"\xff" * (VOL3_SAVE_TOTAL_BYTES - len(buf)))

    # Write Vol3SaveState into Slot A (bound to B2DEXEXT slot 0) and Slot B (bound to slot 1)
    v3_hdr_flags = ((1 << 8) | (1 << 9)) if playing_hilbert else (1 << 8) if chapter is not None else 0
    v3_state = _build_vol3_state_bytes(
        active_era=active_era,
        campaign_stage=campaign_stage,
        bw1_badges=bw1_badges,
        bw1_flags=flags if active_era == VOL3_ERA_BW1 else None,
        bw1_works=evars if active_era == VOL3_ERA_BW1 else None,
        header_flags=v3_hdr_flags,
        partner_info=partner_info_bytes,
        chapter=chapter,
    )
    v3_digest = v3_state[VOL3_SHA256_OFFSET : VOL3_SHA256_OFFSET + 32]

    for dexext_base, v3_slot_off in (
        (sf.BB2_DEXEXT_SLOTS[0], VOL3_FLASH_SLOT_A_OFFSET),
        (sf.BB2_DEXEXT_SLOTS[1], VOL3_FLASH_SLOT_B_OFFSET),
    ):
        slot_sha = bytes(buf[dexext_base + 0x54 : dexext_base + 0x74])
        commit = hashlib.sha256(slot_sha + v3_digest).digest()[:16]
        buf[v3_slot_off : v3_slot_off + len(v3_state)] = v3_state
        buf[v3_slot_off + VOL3_FLASH_COMMIT_OFFSET : v3_slot_off + VOL3_FLASH_COMMIT_OFFSET + 16] = commit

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
            "chapter": chapter,
            "rgnf_flags": flags,
            "party_slots": STORY_PARTY,
            "base_save": "milestone-postgame-champion",
        },
        "steps": BOOT_STEPS + [{"shot": "00_start"}] + steps + [{"shot_done": True}],
        "must_contain": list(must_contain),
        "timeout": timeout,
    }


def build_beats() -> dict[str, dict]:
    """Return all live Vol. III story smoke-test beat definitions."""
    return {
        "beat1a_aspertia_mom": {
            "description": "Act III Aspertia House (z=428): Mom wake-up dialogue & Pokédex glitch",
            "save_cfg": {
                "zone_id": 428,
                "tile_x": 4.5,
                "tile_z": 6.5,
                "campaign_stage": STAGE_ACT3_JOHTO,
                "active_era": VOL3_ERA_BW2,
                "flags": {0x02E4: 0},
            },
            "steps": (
                BOOT_STEPS
                + [{"shot": "01_house_overworld"}]
                + [{"tap": "UP", "frames": 3, "gap": 12}]
                + _tap_and_shot("02_mom_p1", "A", wait=45)
                + _tap_and_shot("03_mom_p2", "A", wait=45)
                + _tap_and_shot("04_mom_p3", "A", wait=45)
                + _tap_and_shot("05_mom_p4", "A", wait=45)
                + _tap_and_shot("06_dex_glitch_p1", "A", wait=50)
                + _tap_and_shot("07_dex_glitch_p2", "A", wait=50)
                + _tap_and_shot("08_after_mom", "A", wait=45)
                + [{"shot_done": True}]
            ),
            "must_contain": [],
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
                "active_era": VOL3_ERA_BW2,
                "flags": {0x02E7: 1},
            },
            "steps": (
                BOOT_STEPS
                + [{"shot": "01_aspertia_overworld"}]
                + [{"tap": "UP", "frames": 3, "gap": 12}]
                + _tap_and_shot("02_bianca_auth_p1", "A", wait=50)
                + _tap_and_shot("03_bianca_auth_p2", "A", wait=50)
                + _tap_and_shot("04_bianca_hilbert_dex", "A", wait=50)
                + _tap_and_shot("05_bianca_castelia_1", "A", wait=50)
                + _tap_and_shot("06_bianca_castelia_2", "A", wait=50)
                + _tap_and_shot("07_bianca_juniper_1", "A", wait=50)
                + _tap_and_shot("08_bianca_juniper_2", "A", wait=50)
                + [{"tap": "A", "frames": 6, "gap": 45, "repeat": 2}]
                + [{"shot": "09_starter_menu"}]
                # Confirm Grookey (index 0) -> triggers GivePokemon(985, 5) + got Grookey + sendoff + Story Action 1
                + _tap_and_shot("10_got_grookey", "A", wait=75)
                + _tap_and_shot("11_sendoff_p1", "A", wait=60)
                + [{"tap": "A", "frames": 6, "gap": 45, "repeat": 6}]
                + [{"shot": "12_after_sendoff"}]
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
                "active_era": VOL3_ERA_BW2,
            },
            "steps": (
                BOOT_STEPS
                + [{"shot": "01_olivine_harbor_n"}]
                + [{"tap": "UP", "frames": 3, "gap": 12}]
                + _tap_and_shot("02_n_olivine_p1", "A", wait=50)
                + _tap_and_shot("03_n_olivine_p1_scroll", "A", wait=50)
                + _tap_and_shot("04_n_olivine_p2", "A", wait=50)
                + _tap_and_shot("05_n_olivine_p3", "A", wait=50)
                + _tap_and_shot("06_n_olivine_p3_scroll", "A", wait=50)
                + _tap_and_shot("07_n_olivine_p4", "A", wait=50)
                # Dismiss balloon -> watch N walk completely off the widescreen pier left and despawn!
                + [{"tap": "A", "frames": 6, "gap": 35}]
                + [{"shot": "08_n_walking_off_pier"}]
                + [{"wait": 115}]
                + [{"shot": "09_n_departed"}]
                + [{"shot_done": True}]
            ),
            "must_contain": [],
            "timeout": 180,
        },
        "beat2a_dragons_den": _chapter_beat(
            "Dragon's Den (z=1182): Rosa finds Hilbert, N arrives, and both leave for Ilex without her",
            1182, 30, 42, CHAPTER_START, _walk(("UP", 3)) + _mash("den", 50, 2), flags=DEN_FLAGS,
        ),
        "beat2b_ilex_siege": _chapter_beat(
            "Ilex Forest (z=1120): the siege, four battles, and N and Hilbert taken to Kanto",
            1120, 48, 91, CHAPTER_SIEGE,
            _walk(("UP", 18)) + _mash("talk", 12, 2) + _mash("battle", 170, 17, fast=True) + _mash("after", 60, 2),
        ),
        "beat2c_theater": _chapter_beat(
            "Ecruteak Dance Theater (z=1100): the last Kimono Girl, the wing, and the climb up Bell Tower",
            1100, 16, 20, CHAPTER_KIDNAPPED,
            _walk(("UP", 12)) + _mash("last", 70, 3, fast=True),
            flags={f: 1 for f in (0x3E70, 0x3E71, 0x3E72, 0x3E73, 0x3E76)},
        ),
        "beat2d_ho_oh": _chapter_beat(
            "Bell Tower roof (z=1216): Ho-Oh stands up again after fainting, so it can still be caught",
            1100, 16, 20, CHAPTER_KIDNAPPED,
            _walk(("UP", 12)) + _mash("climb", 8, 4) + _walk(("UP", 120)) + _mash("hooh", 40, 2),
            flags={**KIMONO_FLAGS, 0x3E6F: 1},
        ),
        "beat2e_new_bark": _chapter_beat(
            "Professor Elm's lab (z=1185): Elm, the Shadow Triad and Silver's boat to Tohjo Falls",
            1185, 12, 19, CHAPTER_HO_OH, _mash("newbark", 90, 3, fast=True),
        ),
        "beat2f_escape": _chapter_beat(
            "Power Plant (z=1270): the blackout, then Hilbert's escape (z=1269) up to the Shadow Triad",
            1270, 12, 18, CHAPTER_KANTO,
            _mash("blackout", 85, 17, fast=True) + _mash("wake", 16, 4) + _walk(("UP", 4), ("RIGHT", 200))
            + _mash("guard", 75, 15, fast=True) + _mash("n", 12, 3) + _walk(("DOWN", 20), ("RIGHT", 60))
            + _mash("triad", 6, 1),
            flags={0x3E68: 1},
            must_contain=("escape begins",),
        ),
        "beat2g_silph": _chapter_beat(
            "Silph Co. (z=1271): Giovanni goes through the opening and the player follows",
            1271, 9, 13, CHAPTER_SAFFRON,
            _walk(("UP", 40)) + _mash("grunt", 60, 10, fast=True) + _walk(("UP", 60), ("RIGHT", 40), ("UP", 60))
            + _mash("giovanni", 20, 2) + _walk(("UP", 60)) + _mash("past", 170, 10, fast=True),
            stage=STAGE_ACT3_HILBERT_FOUND,
        ),
        "beat3a_ilex_return1": {
            "description": "Ilex Forest Shrine (z=1120, stage=4, chapter 8): Ho-Oh relights the shrine -> Giant Chasm warp",
            "save_cfg": {
                "zone_id": 1120,
                "tile_x": 48.5,
                "tile_z": 88.5,
                "campaign_stage": STAGE_ACT3_HILBERT_FOUND,
                "chapter": CHAPTER_SILPH_DONE,
                "active_era": VOL3_ERA_BW2,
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
            "must_contain": ["Story Action 3"],
            "timeout": 180,
        },
        "beat3b_ilex_return2": {
            "description": "Ilex Shrine (z=1120, stage=5): Spaced Hilbert/Colress choreography -> BW1 Accumula warp",
            "save_cfg": {
                "zone_id": 1120,
                "tile_x": 48.5,
                "tile_z": 88.5,
                "campaign_stage": STAGE_RETURN1_CLEARED,
                "chapter": CHAPTER_SHRINE_LIT,
                "active_era": VOL3_ERA_BW2,
            },
            "steps": (
                BOOT_STEPS
                + [{"shot": "01_ilex_shrine_r2"}]
                + [{"tap": "UP", "frames": 3, "gap": 12}]
                + _mash("r2", 50, 3, gap=60)
                + [{"wait": 240, "zl": True}]
                + [{"shot": "08_accumula_arrived"}]
                + [{"shot_done": True}]
            ),
            "must_contain": ["Story Action 4"],
            "timeout": 200,
        },
        "beat4_accumula_direct": {
            "description": "BW1 Accumula (z=1677, stage=5): N walk-up (2-tile gap) + sync head-shake -> True Ending",
            "save_cfg": {
                "zone_id": 1677,
                "tile_x": 796.5,
                "tile_z": 659.5,
                "campaign_stage": STAGE_RETURN1_CLEARED,
                "active_era": VOL3_ERA_BW1,
            },
            "steps": (
                BOOT_STEPS
                # scr=12 auto-fires on scene load (stage==5), spawning N south & Hilbert 2 tiles right
                + [{"wait": 45}]
                + [{"shot": "01_r2_arrival_1"}]
                + _tap_and_shot("02_r2_arrival_2", "A", wait=50)
                # Dismiss arrival -> N walks up 2 tiles to (796,661) + "!" (~105f) -> N white balloon!
                + [{"tap": "A", "frames": 6, "gap": 55}]
                + [{"shot": "03_r2_n_walkup_exmark"}]
                + [{"wait": 80}]
                + [{"shot": "04_r2_n_challenge_p1"}]
                + _tap_and_shot("05_r2_n_challenge_p2", "A", wait=50)
                + _tap_and_shot("06_r2_n_challenge_p3", "A", wait=50)
                + [{"wait": 60}, {"shot": "07_r2_choice_menu"}]
                # Select Option 3 ("Refuse the split"): DOWN, DOWN, shot, A
                + [{"tap": "DOWN", "frames": 6, "gap": 18, "repeat": 2}]
                + [{"shot": "08_r2_cursor_opt3"}]
                # Hilbert steps beside Rosa + sync head-shake + N "!" (~115f) -> refusal narration
                + _tap_and_shot("09_r2_refusal_p1", "A", wait=130)
                + _tap_and_shot("10_r2_refusal_p2", "A", wait=50)
                # N "..." (~85f) -> N white balloon realization
                + _tap_and_shot("11_r2_n_realize", "A", wait=120)
                + _tap_and_shot("12_r2_n_realize_2", "A", wait=55)
                + _tap_and_shot("13_r2_n_realize_3", "A", wait=55)
                + [{"tap": "A", "frames": 6, "gap": 45, "repeat": 2}]
                + [{"shot": "14_r2_negated_p1"}]
                + _tap_and_shot("15_r2_negated_p2", "A", wait=55)
                + [{"tap": "A", "frames": 6, "gap": 45, "repeat": 6}]
                # Dismiss final page -> N walks away (~75f) + Story Action 5 True Ending -> save + Title!
                + [{"wait": 160}]
                + [{"shot": "16_true_ending_done"}]
                # The credits (START skips them), THE END, and the title screen
                + [{"wait": 600}, {"shot": "17_credits"}, {"tap": "START", "frames": 6, "gap": 300}]
                + [{"shot": "18_the_end"}, {"tap": "A", "frames": 6, "gap": 400}, {"shot": "19_title"}]
                + [{"shot_done": True}]
            ),
            "must_contain": ["Story Action 5", "ending: credits", "ending: THE END"],
            "timeout": 300,
        },
    }


def run_beat(name: str, spec: dict, *, base_save: str = DEFAULT_BASE_SAVE) -> dict:
    save_path = SAVES_DIR / f"{name}.sav"
    build_vol3_story_save(save_path, **{"base_save": base_save, **spec["save_cfg"]})

    out_dir = RUNS_DIR / name
    out_dir.mkdir(parents=True, exist_ok=True)

    scenario = {
        "save": str(save_path),
        "target": "boundless-vol3-debug",
        "steps": spec["steps"],
        "crop": "both",
        "sheet": True,
        "cols": 4,
        "timeout": spec.get("timeout", 180),
        "assert": {
            "no_fatal": True,
            "min_shots": 1,
            "must_contain": spec.get("must_contain", []),
        },
    }
    rep = rh.run_script_scenario(
        name,
        scenario,
        save_override=str(save_path),
        target_override="boundless-vol3-debug",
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
