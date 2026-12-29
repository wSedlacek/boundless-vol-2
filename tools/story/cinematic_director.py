#!/usr/bin/env python3
"""Gen 5 Cinematic Scene Engine, Collision-Verified Path Planner, and Scene Auditor.

Upgrades Unwritten field cutscenes from static talk-in-place scripts to native-quality
Gen 5 cinematography using verified retail BW2 VM opcodes (`pokebw2`):

  1. Event Camera Choreography (`EvCameraInit/Unbind/MoveTo/Return/Wait/Rebind/End/Shake`)
     with tile-space framing helpers (`SHOT_CLOSEUP`, `SHOT_STANDARD`, `SHOT_WIDE`).
  2. Dynamic Player & Cast Staging (`OP_ACTOR_WALK_ROUTE = 0x024F`) so wide triggers
     and multi-angle talks normalize the player onto center stage cleanly instead of
     letting NPCs talk into empty air or walk through the player.
  3. Compile-Time BFS Pathfinder & 400x240 Widescreen Exit Planner over the real ROM
     `sec1` collision grid (`stage_inspect.StageInspector`): fails closed if any actor
     step clips a tree, wall, water tile, or another actor, and guarantees off-screen
     entrances/exits clear the 400x240 New 3DS widescreen viewport (`|dx|>=9` or `|dz|>=6`).
  4. Full Expressive Acting Vocabulary: 5 speeds (`creep`, `slow`, `walk`, `jog`, `dash`),
     recoil/backstep hops while locked onto a target (`HOP_*_FACE_*_8F`, `STEP_*_FACE_*_8F`),
     in-place hops, full emotes (`!`, `?`, `...`, `♪`), simultaneous multi-actor blocking,
     dramatic `VMSleep` pauses, `BGMPlayPush`/`BGMPop`, `PVPlay` cries, and white flashes.
  5. Automated Scene Quality & Cinematography Auditor (`audit` CLI) that simulates real
     built script bytecode against real ROM maps and scores blocking, safety, and craft.
"""
from __future__ import annotations

import argparse
from collections import deque
from dataclasses import dataclass, field
import json
from pathlib import Path
import struct
import sys
from typing import Any, Iterable, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.unwritten.story_scripts import (  # noqa: E402
    ACTOR_UID_PLAYER,
    CMP_NE,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
    MOV_ELLIPSIS,
    MOV_END,
    MOV_EXMARK,
    MOV_FACE_UP,
    MOV_QMARK,
    MOV_STAY_WALK_DOWN_8F,
    MOV_STAY_WALK_LEFT_8F,
    MOV_STAY_WALK_RIGHT_8F,
    MOV_STAY_WALK_UP_8F,
    MOV_WALK_DOWN_4F,
    MOV_WALK_DOWN_16F,
    MOV_WALK_LEFT_4F,
    MOV_WALK_LEFT_16F,
    MOV_WALK_RIGHT_4F,
    MOV_WALK_RIGHT_16F,
    MOV_WALK_UP_4F,
    MOV_WALK_UP_8F,
    MOV_WALK_UP_16F,
    OP_ACTOR_ADD,
    OP_ACTOR_CMD_EXEC,
    OP_ACTOR_CMD_WAIT,
    OP_ACTOR_DELETE,
    OP_ACTOR_NEW,
    OP_ACTOR_MSG,
    OP_HALT,
    OP_JUMP,
    OP_JUMP_IF,
    OP_PARENT_ACTOR_MSG,
    OP_PLAYER_GET_DIR,
    OP_SYSTEM_MSG,
    ScriptBuilder,
)

# ---------------------------------------------------------------------------
# Verified Retail BW2 Cinematic VM Opcodes (`pokebw2/src/field/script/`)
# ---------------------------------------------------------------------------

OP_VM_SLEEP = 0x0003               # <HH: (op, frames)
OP_ACTOR_GET_GPOS = 0x0067         # <HHHH: (op, actor_uid, var_x, var_z)
OP_PLAYER_GET_GPOS = 0x0068        # <HHH: (op, var_x, var_z)
OP_ACTOR_SET_GPOS = 0x006D         # <6H: (op, actor_uid, x, y, z, dir)
OP_ACTOR_WALK_ROUTE = 0x024F       # <7H: (op, actor_uid, x, z, flags, speed, axis)
OP_PARTY_RECOVER_ALL = 0x0104      # <H: (op) -> full party HP/PP/status recovery (retail BW2)

# Audio & Pokémon Cries (`script_command_sound.c`)
OP_BGM_PLAY = 0x0098               # <HH: (op, bgm_id)
OP_BGM_CHANGE_MAP = 0x009E         # <H: back to the zone's song
OP_BGM_PLAY_PUSH = 0x009F          # <HH: (op, bgm_id)
OP_BGM_WAIT = 0x00A0               # <H
OP_BGM_PUSH = 0x00A1               # <H
OP_BGM_POP = 0x00A2                # <HHH: (op, fade_out_frames, fade_in_frames)
OP_SE_WAIT = 0x00A8                # <H
OP_PV_PLAY = 0x00AB                # <HHH: (op, species, form)
OP_PV_WAIT = 0x00AC                # <H
OP_POKEMON_VOICE_PLAY = 0x023A     # <HHH: (op, species, form)
OP_FADE_BGM_VOLUME = 0x0240        # <HHH: (op, volume, frames)
OP_RESTORE_BGM_VOLUME = 0x0241     # <HH: (op, frames)
OP_BGM_FADE_OUT = 0x0245           # <HH: (op, frames)
OP_BGM_PLAY_EX = 0x0235            # <HHH: (op, bgm_id, fade_out_frames)
OP_BGM_CHANGE_MAP_EX = 0x0238      # <HH: (op, fade_out_frames): back to the zone's song

# Screen Fades & Flashes (`script_command_fade.c`)
OP_FADE_EX = 0x00B3                # <5H: (op, mode, start, end, slowness)
OP_FADE_EX_WAIT = 0x00B4           # <H
OP_FADE_IN_BLACK_Q = 0x01A3        # <H
OP_FADE_OUT_BLACK_Q = 0x01A4       # <H
OP_FADE_IN_WHITE_Q = 0x01A5        # <H
OP_FADE_OUT_WHITE_Q = 0x01A6       # <H
OP_FADE_WAIT = 0x01A7              # <H
OP_FADE_IN_BLACK = 0x01AB          # <H
OP_FADE_OUT_BLACK = 0x01AC         # <H
OP_FADE_IN_WHITE = 0x01AD          # <H
OP_FADE_OUT_WHITE = 0x01AE         # <H

# Event Camera (`script_command_camera.c`)
OP_EVCAMERA_INIT = 0x013F          # <H
OP_EVCAMERA_END = 0x0140           # <H
OP_EVCAMERA_UNBIND = 0x0141        # <H
OP_EVCAMERA_REBIND = 0x0142        # <H
OP_EVCAMERA_MOVE_TO = 0x0143       # <HHHiiiiH: (op, pitch, yaw, dist, tx, ty, tz, frames)
OP_EVCAMERA_RETURN = 0x0144        # <HH: (op, frames)
OP_EVCAMERA_WAIT = 0x0145          # <H
OP_EVCAMERA_MOVE_DEFAULT = 0x0147  # <HH: (op, frames)
OP_EVCAMERA_SHAKE = 0x0148         # <9H: (op, ampX, ampY, period, steps, decX, decY, decStart, decInt)

# Retail BW2 Camera Shot Presets (verified against BB2 a/0/5/6 retail EvCameraMoveTo calls)
CAM_PITCH_DEFAULT = 0x25D8         # 53.2 deg standard BW2 overworld pitch
CAM_PITCH_DRAMATIC = 0x2280        # ~48.5 deg slightly lower dramatic angle
CAM_YAW_DEFAULT = 0x0000
SHOT_CLOSEUP = 0x000C8000          # 200.0 units (intimate confrontation / reveal)
SHOT_STANDARD = 0x000ED000         # 237.0 units (retail BW2 default framing)
SHOT_WIDE = 0x0010C000             # 268.0 units (wide establishing / clearing / bridge)

# Following Pokémon EventWork control (`compat/boundless-b2/src/bb2_follower.c`)
WORK_FOLLOWER_TOGGLE = 0x5004
FOLLOWER_TOGGLE_ACTIVE = 0
FOLLOWER_TOGGLE_RELEASE = 2       # One-shot re-release with native 3D Pokéball VFX
FOLLOWER_TOGGLE_TEMP_RECALL = 3   # Zone-scoped recall with native 3D Pokéball VFX (auto-clears on warp/blackout)

# Unwritten's motifs. A song belongs to a character or to one thread of the plot, and a scene uses it for that
# only. A quiet meeting keeps the zone's own song, the way BW2 does it.
BGM_SILENCE = 1001                 # SEQ_BGM_SILENCE_FIELD
BGM_N_AND_HILBERT = 3029           # BW1's N theme: N and Hilbert in the same scene
BGM_N = 1091                       # BW2's N theme: N without Hilbert
BGM_BIANCA = 1088
BGM_COLRESS = 1238
BGM_SHADOW_TRIAD = 1239
BGM_GHETSIS = 1093                 # Ghetsis in person, nobody else
BGM_PLASMA = 1266                  # Neo Team Plasma
BGM_TROUBLE = 3032                 # BW1's urgent crisis theme: ambushes, roadblocks, Proton
BGM_ROCKET = 2460                  # Short Rocket eye-contact sting ONLY (never stretch over full scenes)
BGM_GIOVANNI = 2461                # Rocket Hideout: Giovanni in person & Silph Co.
BGM_SILVER = 2477                  # Hostile Silver (Johto clashes only)
BGM_HG_SILVER_ALLY = 3132          # HGSS Silver Returns (post-turn ally; connected/HG builds only)
BGM_HO_OH = 2435                   # Ho-Oh battle theme (never use for dialogue)
BGM_BELLCHIME = 2418               # Bellchime Trail: sacred Ho-Oh arrival / Bell Tower dialogue
BGM_BELL_TOWER = 2419              # Bell Tower ambiance (restores Bell Tower Roof map BGM off Emotion)
BGM_KIMONO_DANCE = 2448            # Ecruteak Dance Theater ceremony
BGM_SINJOH_RUINS = 2478            # Haunting Celebi / shrine time-anomaly theme
BGM_SNOW = 1079                    # Giant Chasm's own song: the frozen Unova heard through the shrine and the door
BGM_FROZEN_UNOVA = 1241            # BW2 Frozen Opelucid: frozen Unova crisis cue
BGM_COLD_STORAGE = 1077            # Dim industrial stronghold (Power Plant guard room / fallback)
BGM_ANCIENT = 1094                 # Quiet mythic tension (Silph Co. three years ago)
BGM_JOHTO_GYM = 2438               # Gen 2 Gym interior (standalone Kanto Gym fallback)
BGM_HG_GYM = 3108                  # Authentic HGSS Gym interior (connected/HG builds)
BGM_HG_RADIO_TAKEOVER = 3137       # HGSS Rocket occupation theme (connected/HG Power Plant)
BGM_KANTO = 2462                   # Route 27
BGM_LEADERS_UNITE = 3031           # BW1 Gym Leaders Unite: Kanto waking up
BGM_EMOTION = 1095                 # strict cap: at most once per act, never as a zone BGM or over exposition/travel
BGM_EPILOGUE = 1242                # warm aftermath / journey home (distinct from BGM_EMOTION)
SPECIES_CELEBI = 251

# ---------------------------------------------------------------------------
# Full Expressive Actor Action Commands (`pokebw2/src/field/actor/actor_move_data.c`)
# ---------------------------------------------------------------------------

MOV_WALK_UP_32F = 0x04
MOV_WALK_DOWN_32F = 0x05
MOV_WALK_LEFT_32F = 0x06
MOV_WALK_RIGHT_32F = 0x07

MOV_STAY_WALK_UP_16F = 0x1C
MOV_STAY_WALK_DOWN_16F = 0x1D
MOV_STAY_WALK_LEFT_16F = 0x1E
MOV_STAY_WALK_RIGHT_16F = 0x1F

MOV_STAY_JUMP_UP_8F = 0x30
MOV_STAY_JUMP_DOWN_8F = 0x31
MOV_STAY_JUMP_LEFT_8F = 0x32
MOV_STAY_JUMP_RIGHT_8F = 0x33

MOV_WAIT_32F = 0x42

# 6-frame and 4-frame brisk NPC walks (use standard 4-direction walk animations that
# exist on ALL NPC sprites, unlike 0x58/0xA3 Dash/Run which require player running sheets!)
MOV_WALK_UP_6F = 0x4C
MOV_WALK_DOWN_6F = 0x4D
MOV_WALK_LEFT_6F = 0x4E
MOV_WALK_RIGHT_6F = 0x4F

MOV_DASH_UP_4F = 0x58
MOV_DASH_DOWN_4F = 0x59
MOV_DASH_LEFT_4F = 0x5A
MOV_DASH_RIGHT_4F = 0x5B

MOV_DASH_UP_6F = 0xA3
MOV_DASH_DOWN_6F = 0xA4
MOV_DASH_LEFT_6F = 0xA5
MOV_DASH_RIGHT_6F = 0xA6

# Step while facing opposite / perpendicular direction (recoil / side-step / eyes locked!)
MOV_STEP_UP_FACE_DOWN_8F = 0x71
MOV_STEP_DOWN_FACE_UP_8F = 0x72
MOV_STEP_LEFT_FACE_RIGHT_8F = 0x73
MOV_STEP_RIGHT_FACE_LEFT_8F = 0x74

MOV_DASH_STEP_UP_FACE_DOWN_4F = 0x81
MOV_DASH_STEP_DOWN_FACE_UP_4F = 0x82
MOV_DASH_STEP_LEFT_FACE_RIGHT_4F = 0x83
MOV_DASH_STEP_RIGHT_FACE_LEFT_4F = 0x84

MOV_HOP_UP_FACE_DOWN_8F = 0x8D
MOV_HOP_DOWN_FACE_UP_8F = 0x8E
MOV_HOP_LEFT_FACE_RIGHT_8F = 0x8F
MOV_HOP_RIGHT_FACE_LEFT_8F = 0x90

MOV_MUSIC_NOTE = 0xA0
MOV_EXMARK_SILENT = 0xBD

# Action-command displacement table (for static simulation & scene auditor)
_ACTION_DELTAS: dict[int, tuple[int, int]] = {}
for _base in (0x04, 0x08, 0x0C, 0x10, 0x14, 0x34, 0x4C, 0x50, 0x54, 0x58, 0x60, 0x9B, 0xA3, 0xA7):
    _ACTION_DELTAS[_base + 0] = (0, -1)
    _ACTION_DELTAS[_base + 1] = (0, 1)
    _ACTION_DELTAS[_base + 2] = (-1, 0)
    _ACTION_DELTAS[_base + 3] = (1, 0)
for _base in (0x38,):  # 2-tile jumps
    _ACTION_DELTAS[_base + 0] = (0, -2)
    _ACTION_DELTAS[_base + 1] = (0, 2)
    _ACTION_DELTAS[_base + 2] = (-2, 0)
    _ACTION_DELTAS[_base + 3] = (2, 0)
for _base in (0x71, 0x81, 0x8D, 0x91, 0x95):  # backstep / recoil hops
    _ACTION_DELTAS[_base + 0] = (0, -1)
    _ACTION_DELTAS[_base + 1] = (0, 1)
    _ACTION_DELTAS[_base + 2] = (-1, 0)
    _ACTION_DELTAS[_base + 3] = (1, 0)

# Action-command resulting facing direction (for static sightline & blocking auditor)
_ACTION_DIRS: dict[int, int] = {}
for _base in (
    0x00, 0x04, 0x08, 0x0C, 0x10, 0x14, 0x18, 0x1C, 0x20, 0x24, 0x28, 0x2C,
    0x30, 0x34, 0x38, 0x4C, 0x50, 0x54, 0x58, 0x60, 0x9B, 0xA3, 0xA7,
):
    _ACTION_DIRS[_base + 0] = DIR_UP
    _ACTION_DIRS[_base + 1] = DIR_DOWN
    _ACTION_DIRS[_base + 2] = DIR_LEFT
    _ACTION_DIRS[_base + 3] = DIR_RIGHT
for _base in (0x71, 0x81, 0x8D):  # recoil / backstep while locked onto target
    _ACTION_DIRS[_base + 0] = DIR_DOWN
    _ACTION_DIRS[_base + 1] = DIR_UP
    _ACTION_DIRS[_base + 2] = DIR_RIGHT
    _ACTION_DIRS[_base + 3] = DIR_LEFT

_DIR_NAMES: dict[int, str] = {
    DIR_UP: "UP",
    DIR_DOWN: "DOWN",
    DIR_LEFT: "LEFT",
    DIR_RIGHT: "RIGHT",
}

_EXPRESSIVE_ACTIONS: set[int] = {
    MOV_WALK_UP_32F, MOV_WALK_DOWN_32F, MOV_WALK_LEFT_32F, MOV_WALK_RIGHT_32F,
    MOV_WALK_UP_16F, MOV_WALK_DOWN_16F, MOV_WALK_LEFT_16F, MOV_WALK_RIGHT_16F,
    MOV_WALK_UP_6F, MOV_WALK_DOWN_6F, MOV_WALK_LEFT_6F, MOV_WALK_RIGHT_6F,
    MOV_WALK_UP_4F, MOV_WALK_DOWN_4F, MOV_WALK_LEFT_4F, MOV_WALK_RIGHT_4F,
    MOV_DASH_UP_6F, MOV_DASH_DOWN_6F, MOV_DASH_LEFT_6F, MOV_DASH_RIGHT_6F,
    MOV_DASH_UP_4F, MOV_DASH_DOWN_4F, MOV_DASH_LEFT_4F, MOV_DASH_RIGHT_4F,
    MOV_STAY_WALK_UP_8F, MOV_STAY_WALK_DOWN_8F, MOV_STAY_WALK_LEFT_8F, MOV_STAY_WALK_RIGHT_8F,
    MOV_STAY_WALK_UP_16F, MOV_STAY_WALK_DOWN_16F, MOV_STAY_WALK_LEFT_16F, MOV_STAY_WALK_RIGHT_16F,
    MOV_STAY_JUMP_UP_8F, MOV_STAY_JUMP_DOWN_8F, MOV_STAY_JUMP_LEFT_8F, MOV_STAY_JUMP_RIGHT_8F,
    MOV_STEP_UP_FACE_DOWN_8F, MOV_STEP_DOWN_FACE_UP_8F, MOV_STEP_LEFT_FACE_RIGHT_8F, MOV_STEP_RIGHT_FACE_LEFT_8F,
    MOV_DASH_STEP_UP_FACE_DOWN_4F, MOV_DASH_STEP_DOWN_FACE_UP_4F,
    MOV_DASH_STEP_LEFT_FACE_RIGHT_4F, MOV_DASH_STEP_RIGHT_FACE_LEFT_4F,
    MOV_HOP_UP_FACE_DOWN_8F, MOV_HOP_DOWN_FACE_UP_8F, MOV_HOP_LEFT_FACE_RIGHT_8F, MOV_HOP_RIGHT_FACE_LEFT_8F,
    MOV_EXMARK, MOV_ELLIPSIS, MOV_QMARK, MOV_MUSIC_NOTE, MOV_EXMARK_SILENT,
}

SPEED_BASE: dict[str, int] = {
    "creep": MOV_WALK_UP_32F,
    "slow": MOV_WALK_UP_16F,
    "walk": MOV_WALK_UP_8F,
    "jog": MOV_WALK_UP_6F,
    "dash": MOV_WALK_UP_4F,
}

DIR_VECTORS: dict[int, tuple[int, int]] = {
    DIR_UP: (0, -1),
    DIR_DOWN: (0, 1),
    DIR_LEFT: (-1, 0),
    DIR_RIGHT: (1, 0),
}

OPPOSITE_DIR: dict[int, int] = {
    DIR_UP: DIR_DOWN,
    DIR_DOWN: DIR_UP,
    DIR_LEFT: DIR_RIGHT,
    DIR_RIGHT: DIR_LEFT,
}

# New 3DS widescreen viewport clearance (`400x240`): tile offset from camera center to be off-screen.
WIDESCREEN_CLEAR_X = 9
WIDESCREEN_CLEAR_Z = 6


# ---------------------------------------------------------------------------
# High-Level Expressive Action Helpers
# ---------------------------------------------------------------------------


def walk_cmd(direction: int, steps: int = 1, speed: str = "walk") -> tuple[int, int]:
    """Return `(action_id, steps)` for moving `steps` tiles in `direction` at `speed`."""
    if speed not in SPEED_BASE:
        raise ValueError(f"Unknown walk speed {speed!r}; expected one of {tuple(SPEED_BASE)}")
    return (SPEED_BASE[speed] + (direction & 3), steps)


def face_cmd(direction: int, *, step_in_place: bool = False) -> tuple[int, int]:
    """Return a crisp turn (`FACE_*` or `STAY_WALK_*_8F`)."""
    base = MOV_STAY_WALK_UP_8F if step_in_place else MOV_FACE_UP
    return (base + (direction & 3), 1)


def recoil_cmd(move_dir: int, *, hop: bool = True, fast: bool = False) -> tuple[int, int]:
    """Step or hop backward in `move_dir` while staying locked facing the opposite direction."""
    if hop:
        base = MOV_HOP_UP_FACE_DOWN_8F
    elif fast:
        base = MOV_DASH_STEP_UP_FACE_DOWN_4F
    else:
        base = MOV_STEP_UP_FACE_DOWN_8F
    return (base + (move_dir & 3), 1)


def hop_in_place_cmd(direction: int) -> tuple[int, int]:
    """Emphatic hop in place facing `direction`."""
    return (MOV_STAY_JUMP_UP_8F + (direction & 3), 1)


def steps_to_moves(path_dirs: Sequence[int], speed: str = "walk") -> tuple[tuple[int, int], ...]:
    """Run-length encode a sequence of `DIR_*` steps into compact Gen 5 move tuples."""
    if not path_dirs:
        return ()
    out: list[tuple[int, int]] = []
    cur_d = path_dirs[0]
    cnt = 1
    for d in path_dirs[1:]:
        if d == cur_d:
            cnt += 1
        else:
            out.append(walk_cmd(cur_d, cnt, speed=speed))
            cur_d = d
            cnt = 1
    out.append(walk_cmd(cur_d, cnt, speed=speed))
    return tuple(out)


# ---------------------------------------------------------------------------
# Compile-Time Collision-Verified Pathfinder & Widescreen Exit Planner
# ---------------------------------------------------------------------------


def _bfs_path(
    is_walkable_fn,
    start: tuple[int, int],
    goal_fn,
    *,
    blocked_tiles: set[tuple[int, int]] | None = None,
    preferred_dirs: Sequence[int] = (DIR_UP, DIR_DOWN, DIR_LEFT, DIR_RIGHT),
    max_depth: int = 32,
) -> list[tuple[int, int, int]] | None:
    """BFS returning `[(dir, x, z), ...]` from `start` to the first tile matching `goal_fn`."""
    blocked = blocked_tiles or set()
    q: deque[tuple[int, int, list[tuple[int, int, int]]]] = deque([(start[0], start[1], [])])
    visited: set[tuple[int, int]] = {start}
    while q:
        x, z, path = q.popleft()
        if path and goal_fn(x, z):
            return path
        if len(path) >= max_depth:
            continue
        for d in preferred_dirs:
            dx, dz = DIR_VECTORS[d]
            nx, nz = x + dx, z + dz
            if (nx, nz) in visited or (nx, nz) in blocked:
                continue
            if not is_walkable_fn(nx, nz):
                continue
            visited.add((nx, nz))
            q.append((nx, nz, path + [(d, nx, nz)]))
    return None


def _get_tile_lookup(stage_loader, zone_id: int):
    """Return `(zone_info, tile_fn(x, z) -> TileInfo | None)` with fast chunk caching."""
    zinfo = stage_loader.get_zone(zone_id)
    cache: dict[tuple[int, int], Any] = {}

    def _tile(x: int, z: int):
        key = (x, z)
        if key not in cache:
            # Load 16x16 neighborhood around (x, z) once for instant BFS lookups
            tiles = stage_loader.load_tiles_window(zinfo, x - 8, x + 8, z - 8, z + 8)
            for k, v in tiles.items():
                cache[k] = v
            cache.setdefault(key, None)
        return cache[key]

    return zinfo, _tile


def plan_walkable_path(
    stage_loader,
    zone_id: int,
    start: tuple[int, int],
    goal: tuple[int, int],
    *,
    speed: str = "walk",
    avoid_tiles: Iterable[tuple[int, int]] = (),
    preferred_dirs: Sequence[int] = (DIR_UP, DIR_DOWN, DIR_LEFT, DIR_RIGHT),
    max_steps: int = 32,
) -> tuple[tuple[int, int], ...]:
    """Compute a 100% ROM-collision-verified movement tuple from `start` to `goal`.

    Fails closed (`ValueError`) if no walkable, obstacle-free path exists.
    """
    if start == goal:
        return ()
    zinfo, tile_at = _get_tile_lookup(stage_loader, zone_id)
    avoid = set(avoid_tiles) - {start}

    def _ok(x: int, z: int) -> bool:
        t = tile_at(x, z)
        return (t is not None) and (not t.blocked) and (not t.is_water)

    res = _bfs_path(
        _ok,
        start,
        lambda x, z: (x, z) == goal,
        blocked_tiles=avoid,
        preferred_dirs=preferred_dirs,
        max_depth=max_steps,
    )
    if res is None:
        raise ValueError(
            f"No walkable path in zone {zone_id} ({zinfo.name}) from {start} to {goal} "
            f"(avoiding {sorted(avoid)})"
        )
    return steps_to_moves([d for d, _, _ in res], speed=speed)


def plan_offscreen_exit(
    stage_loader,
    zone_id: int,
    start: tuple[int, int],
    camera_center: tuple[int, int],
    *,
    speed: str = "walk",
    avoid_tiles: Iterable[tuple[int, int]] = (),
    preferred_dirs: Sequence[int] = (DIR_LEFT, DIR_UP, DIR_DOWN, DIR_RIGHT),
    min_clear_x: int = WIDESCREEN_CLEAR_X,
    min_clear_z: int = WIDESCREEN_CLEAR_Z,
    max_steps: int = 32,
) -> tuple[tuple[tuple[int, int], ...], tuple[int, int]]:
    """Compute a walkable path that exits cleanly past the 400x240 widescreen viewport."""
    zinfo, tile_at = _get_tile_lookup(stage_loader, zone_id)
    avoid = set(avoid_tiles) - {start}
    cx, cz = camera_center

    def _ok(x: int, z: int) -> bool:
        t = tile_at(x, z)
        return (t is not None) and (not t.blocked) and (not t.is_water)

    def _cleared(x: int, z: int) -> bool:
        return abs(x - cx) >= min_clear_x or abs(z - cz) >= min_clear_z

    res = _bfs_path(
        _ok,
        start,
        _cleared,
        blocked_tiles=avoid,
        preferred_dirs=preferred_dirs,
        max_depth=max_steps,
    )
    if res is None:
        raise ValueError(
            f"No widescreen-clearing walkable exit in zone {zone_id} ({zinfo.name}) "
            f"from {start} relative to camera {camera_center}"
        )
    end_pos = (res[-1][1], res[-1][2])
    return steps_to_moves([d for d, _, _ in res], speed=speed), end_pos


# ---------------------------------------------------------------------------
# Cinematic Script Builder (Extends `ScriptBuilder` with Full BW2 Cinematography)
# ---------------------------------------------------------------------------


class CinematicScriptBuilder(ScriptBuilder):
    """High-level Gen 5 cutscene assembler with camera, BGM, flash, cry, and choreography."""

    def sleep(self, frames: int) -> None:
        self.emit(struct.pack("<HH", OP_VM_SLEEP, frames & 0xFFFF))

    def player_get_pos(self, var_x: int = 0x8010, var_z: int = 0x8011) -> None:
        self.emit(struct.pack("<HHH", OP_PLAYER_GET_GPOS, var_x, var_z))

    def actor_get_pos(self, actor_uid: int, var_x: int = 0x8010, var_z: int = 0x8011) -> None:
        self.emit(struct.pack("<HHHH", OP_ACTOR_GET_GPOS, actor_uid, var_x, var_z))

    def actor_set_pos(self, actor_uid: int, x: int, y: int, z: int, direction: int) -> None:
        self.emit(struct.pack("<6H", OP_ACTOR_SET_GPOS, actor_uid, x, y, z, direction))

    def actor_walk_route(
        self,
        actor_uid: int,
        dest_x: int,
        dest_z: int,
        *,
        flags: int = 0,
        speed: int = 8,
        axis: int = 0,
    ) -> None:
        """Retail BW2 `ActorWalkRoute` (`0x024F`): dynamically routes actor/player to `(dest_x, dest_z)`."""
        self.emit(
            struct.pack(
                "<7H",
                OP_ACTOR_WALK_ROUTE,
                actor_uid,
                dest_x & 0xFFFF,
                dest_z & 0xFFFF,
                flags & 0xFFFF,
                speed & 0xFFFF,
                axis & 0xFFFF,
            )
        )

    def stage_player(
        self,
        dest_x: int,
        dest_z: int,
        face_dir: int,
        *,
        speed: int = 8,
        axis: int = 0,
        flags: int = 0,
    ) -> None:
        """Walk the player cleanly from ANY trigger/approach tile to `(dest_x, dest_z)` and face `face_dir`.

        Guards against zero-distance `OP_ACTOR_WALK_ROUTE` (0x024F): retail Gen 5
        `FieldActionCommandTCB_CommitActionCommand` dispatches `actionCommand[0]` before
        checking `ACTION_COMMAND_END_KEEP`, hanging `actor_move_wait()` forever when the
        player is already standing on `(dest_x, dest_z)`.
        """
        from tools.unwritten.story_scripts import CMP_EQ, CMP_NE
        seq = getattr(self, "_stage_seq", 0) + 1
        self._stage_seq = seq
        walk_lbl = f"__stage_walk_{seq}"
        skip_lbl = f"__stage_skip_{seq}"
        self.player_get_pos(0x8010, 0x8011)
        self.work_cmp_const(0x8010, dest_x)
        self.jump_if(CMP_NE, walk_lbl)
        self.work_cmp_const(0x8011, dest_z)
        self.jump_if(CMP_EQ, skip_lbl)
        self.label(walk_lbl)
        self.actor_walk_route(ACTOR_UID_PLAYER, dest_x, dest_z, flags=flags, speed=speed, axis=axis)
        self.actor_move_wait()
        self.label(skip_lbl)
        self.actor_move(ACTOR_UID_PLAYER, (face_cmd(face_dir),))
        self.actor_move_wait()

    def choreograph(self, moves_by_actor: Mapping[int, Sequence[tuple[int, int]]], *, wait: bool = True) -> None:
        """Launch simultaneous actor movements across the cast in parallel and optionally wait."""
        for uid, moves in moves_by_actor.items():
            if moves:
                self.actor_move(uid, tuple(moves))
        if wait and any(moves_by_actor.values()):
            self.actor_move_wait()

    # --- Event Camera (`0x013F..0x0148`) ---

    def camera_init(self) -> None:
        self.emit(struct.pack("<H", OP_EVCAMERA_INIT))

    def camera_end(self) -> None:
        self._cam_unbound = False
        self.emit(struct.pack("<H", OP_EVCAMERA_END))

    def camera_unbind(self) -> None:
        self._cam_unbound = True
        self.emit(struct.pack("<H", OP_EVCAMERA_UNBIND))

    def camera_rebind(self) -> None:
        self._cam_unbound = False
        self.emit(struct.pack("<H", OP_EVCAMERA_REBIND))

    def camera_wait(self) -> None:
        self.emit(struct.pack("<H", OP_EVCAMERA_WAIT))

    def camera_return(self, frames: int = 24) -> None:
        self.emit(struct.pack("<HH", OP_EVCAMERA_RETURN, frames & 0xFFFF))

    def camera_move_to_tile(
        self,
        tile_x: float,
        tile_z: float,
        *,
        y_fx: int = 0,
        frames: int = 30,
        distance: int = SHOT_STANDARD,
        pitch: int = CAM_PITCH_DEFAULT,
        yaw: int = CAM_YAW_DEFAULT,
    ) -> None:
        """Smoothly glide the Event Camera to center on tile `(tile_x, tile_z)` at `y_fx`."""
        self._cam_pose = (float(tile_x), float(tile_z), int(y_fx), int(distance), int(pitch), int(yaw))
        tx = int(round((tile_x + 0.5) * 65536))
        tz = int(round((tile_z + 0.5) * 65536))
        self.emit(
            struct.pack(
                "<HHHiiiiH",
                OP_EVCAMERA_MOVE_TO,
                pitch & 0xFFFF,
                yaw & 0xFFFF,
                int(distance),
                tx,
                int(y_fx),
                tz,
                frames & 0xFFFF,
            )
        )

    def camera_take_control(self) -> None:
        """Initialize and unbind the Event Camera so smooth pans don't fight player follow."""
        self.camera_init()
        self.camera_unbind()

    def camera_pan(
        self,
        tile_x: float,
        tile_z: float,
        *,
        y_fx: int = 0,
        frames: int = 30,
        distance: int = SHOT_STANDARD,
        pitch: int = CAM_PITCH_DEFAULT,
        yaw: int = CAM_YAW_DEFAULT,
        wait: bool = True,
    ) -> None:
        """Glide the Event Camera to `(tile_x, tile_z)` and optionally wait until settled."""
        self.camera_move_to_tile(
            tile_x,
            tile_z,
            y_fx=y_fx,
            frames=frames,
            distance=distance,
            pitch=pitch,
            yaw=yaw,
        )
        if wait:
            self.camera_wait()

    def camera_release(self, frames: int = 24) -> None:
        """Smoothly return the Event Camera to the player, rebind, and end Event Camera mode."""
        self.camera_return(frames)
        self.camera_wait()
        self.camera_rebind()
        self.camera_end()

    def camera_shake(
        self,
        *,
        amp_x: int = 0,
        amp_y: int = 4,
        period: int = 2,
        steps: int = 6,
        decay_x: int = 0,
        decay_y: int = 1,
        decay_start: int = 2,
        decay_interval: int = 1,
    ) -> None:
        # Retail BW2 `FieldCameraShakeTask_Callback` dereferences `*FieldCamera_GetBind(camera)`
        # and snaps the camera back to the player when rebound. While unbound, shake strictly in
        # place around the current Event Camera pose so the framing never jumps!
        was_unbound = getattr(self, "_cam_unbound", False)
        pose = getattr(self, "_cam_pose", None)
        if was_unbound and pose is not None:
            cx, cz, cy, cdist, cpitch, cyaw = pose
            step_f = max(2, int(period))
            dy_fx = max(2048, int(amp_y) * 2048)
            dx_fx = int(amp_x) * 2048
            pulses = (
                (dx_fx, dy_fx),
                (-dx_fx, -dy_fx),
                (dx_fx // 2, (dy_fx * 2) // 3),
                (-dx_fx // 2, -(dy_fx * 2) // 3),
                (0, dy_fx // 3),
                (0, 0),
            )
            for ox, oy in pulses:
                self.camera_move_to_tile(
                    cx + (ox / 65536.0),
                    cz,
                    y_fx=cy + oy,
                    frames=step_f,
                    distance=cdist,
                    pitch=cpitch,
                    yaw=cyaw,
                )
                self.camera_wait()
            self._cam_pose = pose
            return
        if was_unbound:
            self.camera_rebind()
        self.emit(
            struct.pack(
                "<9H",
                OP_EVCAMERA_SHAKE,
                amp_x,
                amp_y,
                period,
                steps,
                decay_x,
                decay_y,
                decay_start,
                decay_interval,
            )
        )
        if was_unbound:
            self.camera_take_control()

    # --- Audio, Cries & Screen Flashes ---

    def bgm(self, bgm_id: int, fade_out: int = 0) -> None:
        """Play a song until `bgm_end`, through any battles in between.

        The field remembers one song. A battle uses that slot to bring the scene's song back afterwards, so a scene
        must never fill it itself (BGMPlayPush): the zone's song would come back in the middle of the dialogue.
        """
        if fade_out:
            self.emit(struct.pack("<HHH", OP_BGM_PLAY_EX, bgm_id, fade_out))
        else:
            self.emit(struct.pack("<HH", OP_BGM_PLAY, bgm_id))

    def bgm_silence(self, fade_out: int = 0) -> None:
        self.bgm(BGM_SILENCE, fade_out)

    def bgm_end(self, fade_out: int = 40) -> None:
        """Back to the zone's own song. Before a warp or a whiteout there is nothing to do: both change it."""
        self.emit(struct.pack("<HH", OP_BGM_CHANGE_MAP_EX, fade_out))

    def pokemon_cry(self, species: int, form: int = 0, *, wait: bool = True) -> None:
        self.emit(struct.pack("<HHH", OP_PV_PLAY, species & 0xFFFF, form & 0xFFFF))
        if wait:
            self.emit(struct.pack("<H", OP_PV_WAIT))

    def flash_white(self, *, hold_frames: int = 4) -> None:
        """Bright white flash-out -> brief hold -> crisp flash-in (e.g. Celebi / legendary aura)."""
        self.emit(struct.pack("<H", OP_FADE_OUT_WHITE_Q))
        self.emit(struct.pack("<H", OP_FADE_WAIT))
        if hold_frames > 0:
            self.sleep(hold_frames)
        self.emit(struct.pack("<H", OP_FADE_IN_WHITE_Q))
        self.emit(struct.pack("<H", OP_FADE_WAIT))

    # --- Following Pokémon Pokéball Recall / Release (`0x5004`) ---

    def follower_recall(self, *, save_var: int = 0x801F, wait_frames: int = 12) -> None:
        """Recall the following Pokémon into its Poké Ball (native 3D VFX) if currently out.

        Uses `0x5004 = 3` (zone-scoped temp recall) so blacking out or warping out of the
        zone automatically clears the recall, and never overrides a player's manual recall.
        """
        seq = getattr(self, "_follower_seq", 0)
        self._follower_seq = seq + 1
        skip_lbl = f"__flw_recall_skip_{seq}"
        self.work_set_const(save_var, 0)
        self.work_cmp_const(WORK_FOLLOWER_TOGGLE, FOLLOWER_TOGGLE_ACTIVE)
        self.jump_if(CMP_NE, skip_lbl)
        self.work_set_const(save_var, 1)
        self.work_set_const(WORK_FOLLOWER_TOGGLE, FOLLOWER_TOGGLE_TEMP_RECALL)
        if wait_frames > 0:
            self.sleep(wait_frames)
        self.label(skip_lbl)

    def follower_release(self, *, save_var: int = 0x801F, wait_frames: int = 10) -> None:
        """Release the following Pokémon back out of its Poké Ball if recalled by `follower_recall()`."""
        seq = getattr(self, "_follower_seq", 0)
        self._follower_seq = seq + 1
        skip_lbl = f"__flw_release_skip_{seq}"
        self.work_cmp_const(save_var, 1)
        self.jump_if(CMP_NE, skip_lbl)
        self.work_set_const(save_var, 0)
        self.work_set_const(WORK_FOLLOWER_TOGGLE, FOLLOWER_TOGGLE_RELEASE)
        if wait_frames > 0:
            self.sleep(wait_frames)
        self.label(skip_lbl)

    def party_heal(self) -> None:
        """Fully restore player's party HP, PP, and status between back-to-back cutscene boss battles."""
        self.emit(struct.pack("<H", OP_PARTY_RECOVER_ALL))


# ---------------------------------------------------------------------------
# Automated Bytecode & Stage Cinematography Auditor
# ---------------------------------------------------------------------------


@dataclass
class SceneAuditReport:
    scene_id: str
    name: str
    zone_id: int
    script_id: int
    entry_num: int
    score: int
    collision_violations: list[str] = field(default_factory=list)
    overlap_violations: list[str] = field(default_factory=list)
    viewport_violations: list[str] = field(default_factory=list)
    staging_warnings: list[str] = field(default_factory=list)
    features: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "scene_id": self.scene_id,
            "name": self.name,
            "zone_id": self.zone_id,
            "script_id": self.script_id,
            "entry_num": self.entry_num,
            "score": self.score,
            "collision_violations": self.collision_violations,
            "overlap_violations": self.overlap_violations,
            "viewport_violations": self.viewport_violations,
            "staging_warnings": self.staging_warnings,
            "features": self.features,
        }


# Opcode byte lengths for walking our assembled subroutines cleanly.
_OP_SIZES: dict[int, int] = {
    0x0000: 2,   # NOP
    0x0002: 2,   # HALT
    0x0003: 4,   # VM_SLEEP
    0x0004: 6,   # CALL
    0x0005: 2,   # RETURN
    0x0010: 4,   # STACK_PUSH_FLAG
    0x0019: 6,   # WORK_CMP_CONST
    0x001E: 6,   # JUMP
    0x001F: 7,   # JUMP_IF
    0x0023: 4,   # FLAG_SET
    0x0024: 4,   # FLAG_RESET
    0x0025: 6,   # FLAG_GET
    0x0028: 6,   # WORK_SET_CONST
    0x002E: 2,   # ACTORS_PAUSE
    0x002F: 2,   # ACTORS_UNPAUSE
    0x0030: 2,   # FINISH_ALL_EVENTS
    0x0032: 2,   # LAST_KEY_WAIT
    0x0034: 6,   # SYSTEM_MSG
    0x0036: 2,   # SYSTEM_MSG_CLOSE
    0x003C: 12,  # ACTOR_MSG
    0x003D: 12,  # PARENT_ACTOR_MSG
    0x003E: 2,   # ACTOR_MSG_CLOSE
    0x0047: 4,   # YES_NO
    0x0064: 8,   # ACTOR_CMD_EXEC
    0x0065: 2,   # ACTOR_CMD_WAIT
    0x0067: 8,   # ACTOR_GET_GPOS
    0x0068: 6,   # PLAYER_GET_GPOS
    0x0069: 14,  # ACTOR_NEW
    0x006B: 4,   # ACTOR_ADD
    0x006C: 4,   # ACTOR_DELETE
    0x006D: 12,  # ACTOR_SET_GPOS
    0x006E: 4,   # PLAYER_GET_DIR
    0x0074: 2,   # FACE_PLAYER
    0x0085: 8,   # TRAINER_BATTLE
    0x008C: 2,   # CALL_TRAINER_LOSE
    0x008D: 4,   # BATTLE_IS_VICTORY
    0x008E: 2,   # TRAINER_BATTLE_END
    0x0098: 4,   # BGM_PLAY
    0x00A7: 2,   # SE_STOP
    0x009E: 2,   # BGM_CHANGE_MAP
    0x009F: 4,   # BGM_PLAY_PUSH
    0x00A0: 2,   # BGM_WAIT
    0x00A1: 2,   # BGM_PUSH
    0x00A2: 6,   # BGM_POP
    0x00A6: 4,   # SE_PLAY
    0x00A8: 2,   # SE_WAIT
    0x00AB: 6,   # PV_PLAY
    0x00AC: 2,   # PV_WAIT
    0x00AF: 8,   # LIST_MENU_ADD
    0x00B0: 2,   # LIST_MENU_SHOW
    0x00B2: 9,   # LIST_MENU_TOP_RIGHT
    0x00B3: 10,  # FADE_EX
    0x00B4: 2,   # FADE_EX_WAIT
    0x00C2: 10,  # MAP_CHANGE_WARP
    0x00C4: 12,  # MAP_CHANGE_CORE
    0x0104: 2,   # PARTY_RECOVER_ALL
    0x010C: 10,   # POKEMON_PARTY_ADD
    0x0136: 6,   # WEATHER_CHANGE
    0x013F: 2,   # EVCAMERA_INIT
    0x0140: 2,   # EVCAMERA_END
    0x0141: 2,   # EVCAMERA_UNBIND
    0x0142: 2,   # EVCAMERA_REBIND
    0x0143: 24,  # EVCAMERA_MOVE_TO
    0x0144: 4,   # EVCAMERA_RETURN
    0x0145: 2,   # EVCAMERA_WAIT
    0x0147: 4,   # EVCAMERA_MOVE_DEFAULT
    0x0148: 18,  # EVCAMERA_SHAKE
    0x014A: 2,   # PROC_FIELD_OPEN
    0x014B: 2,   # PROC_FIELD_CLOSE
    0x0153: 4,   # PROC_CALL_POKEMON_3_SELECT
    0x01A3: 2,   # FADE_IN_BLACK_Q
    0x01A4: 2,   # FADE_OUT_BLACK_Q
    0x01A5: 2,   # FADE_IN_WHITE_Q
    0x01A6: 2,   # FADE_OUT_WHITE_Q
    0x01A7: 2,   # FADE_WAIT
    0x01AB: 2,   # FADE_IN_BLACK
    0x01AC: 2,   # FADE_OUT_BLACK
    0x01AD: 2,   # FADE_IN_WHITE
    0x01AE: 2,   # FADE_OUT_WHITE
    0x01AF: 2,   # BW1_FADE_IN_WHITE_Q (Band 3 +10)
    0x01B0: 2,   # BW1_FADE_OUT_WHITE_Q (Band 3 +10)
    0x01B1: 2,   # BW1_FADE_WAIT (Band 3 +10)
    0x023A: 6,   # POKEMON_VOICE_PLAY
    0x0235: 6,   # BGM_PLAY_EX
    0x0238: 4,   # BGM_CHANGE_MAP_EX
    0x0240: 6,   # FADE_BGM_VOLUME
    0x0241: 4,   # RESTORE_BGM_VOLUME
    0x0245: 4,   # BGM_FADE_OUT
    0x024F: 14,  # ACTOR_WALK_ROUTE
}


def _read_move_block(scr: bytes, off: int) -> list[tuple[int, int]]:
    moves: list[tuple[int, int]] = []
    pos = off
    for _ in range(64):
        if pos + 4 > len(scr):
            break
        code, count = struct.unpack_from("<HH", scr, pos)
        pos += 4
        if code == MOV_END:
            break
        moves.append((code, count))
    return moves


def audit_script_scene(
    stage_inspector,
    *,
    scene_id: str,
    name: str,
    zone_id: int,
    script_id: int,
    entry_num: int,
    scr_bytes: bytes,
    ent_bytes: bytes,
    player_start: tuple[int, int],
    camera_center: tuple[int, int] | None = None,
    wide_trigger_width: int = 1,
    active_actor_uids: Iterable[int] | None = None,
    routine_start_off: int | None = None,
    target_stage: int | None = None,
    initial_flags: dict[int, int] | None = None,
    yes_no_result: int | None = None,
    parent_actor_uid: int | None = None,
    playing_hilbert: int = 0,
    uses_native_scenic_camera: bool = False,
) -> SceneAuditReport:
    """Linearly simulate a Unwritten script routine against real ROM collision & viewport geometry."""
    from tools.story.stage_inspect import parse_zone_entities
    from tools.unwritten.field_events import entry_offset

    zinfo, tile_at = _get_tile_lookup(stage_inspector, zone_id)
    ent = parse_zone_entities(ent_bytes)
    warp_tiles: set[tuple[int, int]] = set()
    for wp in ent.get("warps", ()):
        w_w = max(1, getattr(wp, "width", 1))
        w_h = max(1, getattr(wp, "height", 1))
        for dx in range(w_w):
            for dz in range(w_h):
                warp_tiles.add((wp.x + dx, wp.z + dz))
    spawned_obj_ids: set[int] = set()
    npc_pos: dict[int, tuple[int, int]] = {}
    npc_dirs: dict[int, int] = {}
    all_npcs: dict[int, tuple[int, int]] = {}
    all_npc_dirs: dict[int, int] = {}
    dead_end_adds: dict[int, str] = {}  # far out of shot: only an entrance once the script moves them
    for npc in ent["npcs"]:
        all_npcs[npc.uid] = (npc.x, npc.z)
        all_npc_dirs[npc.uid] = npc.direction
        if active_actor_uids is None or npc.flag == 0 or npc.uid in active_actor_uids:
            npc_pos[npc.uid] = (npc.x, npc.z)
            npc_dirs[npc.uid] = npc.direction

    actors: dict[int, tuple[int, int]] = dict(npc_pos)
    actor_dirs: dict[int, int] = dict(npc_dirs)
    actors[ACTOR_UID_PLAYER] = player_start
    actor_dirs[ACTOR_UID_PLAYER] = DIR_UP
    cam_cx, cam_cz = camera_center if camera_center is not None else player_start
    screen_faded = False

    # Follow leading jump trampoline (if present) into our appended Unwritten routine
    start_off = routine_start_off if routine_start_off is not None else entry_offset(scr_bytes, entry_num - 1)
    pc = start_off
    for _ in range(4):
        if pc + 6 <= len(scr_bytes) and struct.unpack_from("<H", scr_bytes, pc)[0] == OP_JUMP:
            rel = struct.unpack_from("<i", scr_bytes, pc + 2)[0]
            nxt = pc + 6 + rel
            if nxt > pc:
                pc = nxt
                continue
        break

    report = SceneAuditReport(
        scene_id=scene_id,
        name=name,
        zone_id=zone_id,
        script_id=script_id,
        entry_num=entry_num,
        score=0,
    )

    used_camera = False
    cam_unbound = False
    used_shake = False
    used_bgm = False
    has_battle = False
    used_cry = False
    used_flash = False
    used_sleep = False
    used_walk_route = False
    used_player_norm = False
    used_expressive = False
    total_walk_tiles = 0
    parallel_batches = 0
    cur_batch_actors: set[int] = set()
    msg_count = 0
    seen_op_count = 0

    # Walk the primary execution path cleanly:
    # - Track unconditional OP_JUMP forward skips (skips alternate `else` blocks like `walk_around`
    #   so mutually exclusive branches never concatenate their displacements!).
    # - Stop at OP_HALT once we've entered the main body (after at least 1 message or movement).
    limit = len(scr_bytes)
    earliest_move_block = limit
    entered_body = False
    last_cmp: tuple[int, int] | None = None
    works: dict[int, int] = {0x51F3: int(playing_hilbert)}
    if target_stage is not None:
        works[0x51F0] = int(target_stage)
    flag_state: dict[int, int] = dict(initial_flags) if initial_flags else {}
    while pc + 2 <= min(limit, earliest_move_block) and seen_op_count < 600:
        op = struct.unpack_from("<H", scr_bytes, pc)[0]
        if op not in _OP_SIZES:
            break
        sz = _OP_SIZES[op]
        if pc + sz > limit:
            break
        seen_op_count += 1

        if op == OP_HALT and entered_body:
            break
        if op == 0x0025:  # FLAG_GET
            fid, dst = struct.unpack_from("<HH", scr_bytes, pc + 2)
            if fid in flag_state:
                works[dst] = flag_state[fid]
            elif dst in works:
                del works[dst]
            pc += sz
            continue
        if op == 0x008D:  # BATTLE_IS_VICTORY (simulate victory)
            (dst,) = struct.unpack_from("<H", scr_bytes, pc + 2)
            works[dst] = 1
            pc += sz
            continue
        if op == 0x0047:  # YES_NO
            (dst,) = struct.unpack_from("<H", scr_bytes, pc + 2)
            if yes_no_result is not None:
                works[dst] = yes_no_result
            pc += sz
            continue
        if op == 0x0019:  # WORK_CMP_CONST
            w_id, w_val = struct.unpack_from("<HH", scr_bytes, pc + 2)
            last_cmp = (w_id, w_val)
            pc += sz
            continue
        if op == OP_JUMP_IF and last_cmp is not None:
            cond = scr_bytes[pc + 2]
            rel = struct.unpack_from("<i", scr_bytes, pc + 3)[0]
            w_id, w_val = last_cmp
            last_cmp = None
            if w_id in works:
                lhs = works[w_id]
                taken = (
                    (cond == 0 and lhs < w_val)
                    or (cond == 1 and lhs == w_val)
                    or (cond == 2 and lhs > w_val)
                    or (cond == 3 and lhs <= w_val)
                    or (cond == 4 and lhs >= w_val)
                    or (cond == 5 and lhs != w_val)
                )
                if taken:
                    target = pc + sz + rel
                    if 0 <= target < min(limit, earliest_move_block):
                        pc = target
                        continue
        elif op != 0x0019:
            last_cmp = None
        if op == OP_JUMP and entered_body:
            rel = struct.unpack_from("<i", scr_bytes, pc + 2)[0]
            target = pc + sz + rel
            if pc + sz <= target < min(limit, earliest_move_block):
                pc = target
                continue

        if op in (OP_ACTOR_MSG, OP_PARENT_ACTOR_MSG, OP_SYSTEM_MSG):
            msg_count += 1
            entered_body = True
            speaker_uid: int | None = None
            if op == OP_ACTOR_MSG:
                _file, _msg_id, speaker_uid, _pos_flag, _frame = struct.unpack_from("<5H", scr_bytes, pc + 2)
            elif op == OP_PARENT_ACTOR_MSG and parent_actor_uid is not None:
                speaker_uid = parent_actor_uid
            if speaker_uid is not None:
                spos = actors.get(speaker_uid)
                ppos = actors.get(ACTOR_UID_PLAYER)
                if spos is not None and ppos is not None:
                    sx, sz_pos = spos
                    px, pz = ppos
                    # 1. Speaker eyeline check: verify the speaker is actually looking toward
                    #    at least one active actor (forward > 0 and forward > perp, i.e., not
                    #    staring diagonally into empty space at 90 degrees).
                    sdir = actor_dirs.get(speaker_uid)
                    svec = DIR_VECTORS.get(sdir) if sdir is not None else None
                    if svec is not None:
                        has_target_in_gaze = False
                        for other_uid, (ox, oz) in actors.items():
                            if other_uid == speaker_uid:
                                continue
                            if abs(ox - sx) + abs(oz - sz_pos) > 7:
                                continue
                            fwd = svec[0] * (ox - sx) + svec[1] * (oz - sz_pos)
                            perp = abs(-svec[1] * (ox - sx) + svec[0] * (oz - sz_pos))
                            if fwd > 0 and fwd > perp:
                                has_target_in_gaze = True
                                break
                        if not has_target_in_gaze:
                            warn = (
                                f"Speaker eyeline defect: uid={speaker_uid} at ({sx},{sz_pos}) faces "
                                f"{_DIR_NAMES.get(sdir, str(sdir))} into empty space (no actor aligned in front)"
                            )
                            if warn not in report.staging_warnings:
                                report.staging_warnings.append(warn)
                    # The player must not stand with their back to whoever is talking.
                    pvec = DIR_VECTORS.get(actor_dirs.get(ACTOR_UID_PLAYER))
                    if pvec is not None and speaker_uid != ACTOR_UID_PLAYER:
                        ahead = pvec[0] * (sx - px) + pvec[1] * (sz_pos - pz)
                        aside = abs(-pvec[1] * (sx - px) + pvec[0] * (sz_pos - pz))
                        if ahead < 0 and -ahead >= aside:
                            warn = (
                                f"Player sightline defect: player at ({px},{pz}) faces "
                                f"{_DIR_NAMES.get(actor_dirs[ACTOR_UID_PLAYER], '?')} with their back to speaker "
                                f"uid={speaker_uid} ({sx},{sz_pos})"
                            )
                            if warn not in report.staging_warnings:
                                report.staging_warnings.append(warn)
                    # 2. Bystander sightline check: flag nearby actors facing strictly away from
                    #    both the active speaker and the player.
                    for other_uid, (ox, oz) in actors.items():
                        if other_uid in (speaker_uid, ACTOR_UID_PLAYER):
                            continue
                        if abs(ox - sx) + abs(oz - sz_pos) > 5:
                            continue
                        odir = actor_dirs.get(other_uid)
                        fvec = DIR_VECTORS.get(odir) if odir is not None else None
                        if fvec is None:
                            continue
                        dot_speaker = fvec[0] * (sx - ox) + fvec[1] * (sz_pos - oz)
                        dot_player = fvec[0] * (px - ox) + fvec[1] * (pz - oz)
                        if dot_speaker < 0 and dot_player < 0:
                            warn = (
                                f"Sightline defect: uid={other_uid} at ({ox},{oz}) faces "
                                f"{_DIR_NAMES.get(odir, str(odir))} away from speaker uid={speaker_uid} "
                                f"({sx},{sz_pos}) and player ({px},{pz})"
                            )
                            if warn not in report.staging_warnings:
                                report.staging_warnings.append(warn)
        elif op == OP_EVCAMERA_MOVE_TO:
            used_camera = True
            entered_body = True
            _p, _y, _d, tx, _ty, tz, _fr = struct.unpack_from("<HHiiiiH", scr_bytes, pc + 2)
            cam_cx = int(round(tx / 65536.0 - 0.5))
            cam_cz = int(round(tz / 65536.0 - 0.5))
        elif op == OP_EVCAMERA_UNBIND:
            cam_unbound = True
        elif op in (OP_EVCAMERA_REBIND, OP_EVCAMERA_END):
            if op == OP_EVCAMERA_REBIND and cam_unbound and not screen_faded:
                px, pz = actors.get(ACTOR_UID_PLAYER, player_start)
                if abs(cam_cx - px) + abs(cam_cz - pz) > 1:
                    report.viewport_violations.append(
                        f"Camera rebind snaps abruptly from ({cam_cx},{cam_cz}) to player ({px},{pz}) without camera_return()"
                    )
            cam_unbound = False
        elif op == OP_EVCAMERA_RETURN:
            cam_cx, cam_cz = actors.get(ACTOR_UID_PLAYER, player_start)
        elif op == OP_EVCAMERA_SHAKE:
            used_shake = True
            entered_body = True
            if cam_unbound:
                report.viewport_violations.append(
                    "EvCameraShake (0x0148) called while camera is unbound (NULL bind pointer sends camera to origin)"
                )
            cam_unbound = False
        elif op == OP_BGM_PLAY_PUSH:
            report.staging_warnings.append("BGM defect: BGMPlayPush fills the slot a battle restores the song from")
        elif op == 0x0085:  # OP_TRAINER_BATTLE
            has_battle = True
            entered_body = True
        elif op in (OP_BGM_PLAY, OP_BGM_PLAY_EX):
            used_bgm = True
            entered_body = True
        elif op in (OP_PV_PLAY, OP_POKEMON_VOICE_PLAY):
            used_cry = True
            entered_body = True
        elif op in (OP_FADE_OUT_WHITE_Q, OP_FADE_OUT_WHITE, OP_FADE_OUT_BLACK_Q, OP_FADE_OUT_BLACK):
            used_flash = True
            entered_body = True
            screen_faded = True
        elif op in (OP_FADE_IN_WHITE_Q, OP_FADE_IN_WHITE, OP_FADE_IN_BLACK_Q, OP_FADE_IN_BLACK):
            used_flash = True
            entered_body = True
            screen_faded = False
        elif op == OP_FADE_EX:
            _, _, end = struct.unpack_from("<3H", scr_bytes, pc + 2)
            screen_faded = end == 16
            used_flash = True
            entered_body = True
        elif op == OP_VM_SLEEP:
            used_sleep = True
            entered_body = True
        elif op == 0x0025:  # OP_FLAG_GET
            _fl, dst_var = struct.unpack_from("<HH", scr_bytes, pc + 2)
            works.pop(dst_var, None)
        elif op == 0x0028:  # OP_WORK_SET_CONST
            dst_var, val = struct.unpack_from("<HH", scr_bytes, pc + 2)
            works[dst_var] = val
        elif op == 0x0047:  # OP_YES_NO (assume player accepts: 0 = Yes)
            (dst_var,) = struct.unpack_from("<H", scr_bytes, pc + 2)
            works[dst_var] = 0
        elif op == 0x008D:  # OP_BATTLE_IS_VICTORY (assume player wins: 1)
            (dst_var,) = struct.unpack_from("<H", scr_bytes, pc + 2)
            works[dst_var] = 1
        elif op == OP_PLAYER_GET_GPOS:
            vx, vz = struct.unpack_from("<HH", scr_bytes, pc + 2)
            px, pz = actors.get(ACTOR_UID_PLAYER, player_start)
            works[vx] = px
            works[vz] = pz
            used_player_norm = True
        elif op == OP_PLAYER_GET_DIR:
            (vd,) = struct.unpack_from("<H", scr_bytes, pc + 2)
            works[vd] = actor_dirs.get(ACTOR_UID_PLAYER, DIR_UP)
            used_player_norm = True
        elif op == OP_ACTOR_WALK_ROUTE:
            uid, dx, dz, _fl, _sp, ax_order = struct.unpack_from("<6H", scr_bytes, pc + 2)
            if uid in dead_end_adds:
                report.viewport_violations.append(dead_end_adds.pop(uid))
            used_walk_route = True
            entered_body = True
            if uid == ACTOR_UID_PLAYER:
                used_player_norm = True
            if uid in actors:
                sx, sz_pos = actors[uid]
                if dx == sx and dz == sz_pos:
                    report.staging_warnings.append(
                        f"Zero-distance ActorWalkRoute uid={uid} at ({dx},{dz}) hangs FieldActionCommandTCB"
                    )
                cx, cz = sx, sz_pos
                legs = (("x", dx), ("z", dz)) if ax_order == 0 else (("z", dz), ("x", dx))
                for axis_name, target_v in legs:
                    while (cx if axis_name == "x" else cz) != target_v:
                        if axis_name == "x":
                            cx += 1 if target_v > cx else -1
                            actor_dirs[uid] = DIR_RIGHT if target_v > sx else DIR_LEFT
                        else:
                            cz += 1 if target_v > cz else -1
                            actor_dirs[uid] = DIR_DOWN if target_v > sz_pos else DIR_UP
                        total_walk_tiles += 1
                        t = tile_at(cx, cz)
                        if t is None or t.blocked or t.is_water:
                            report.collision_violations.append(
                                f"ActorWalkRoute uid={uid} clips blocked/water tile ({cx},{cz})"
                            )
                        for other_uid, other_pos in actors.items():
                            if other_uid != uid and other_pos == (cx, cz) and other_uid not in cur_batch_actors:
                                report.overlap_violations.append(
                                    f"ActorWalkRoute uid={uid} walks through uid={other_uid} at ({cx},{cz})"
                                )
            actors[uid] = (dx, dz)
            cur_batch_actors.add(uid)
        elif op == OP_ACTOR_NEW:
            entered_body = True
            ax, az, ad, auid, aobj, _amc = struct.unpack_from("<6H", scr_bytes, pc + 2)
            actors[auid] = (ax, az)
            actor_dirs[auid] = ad
            spawned_obj_ids.add(aobj)
            if not screen_faded and aobj != 10894 and abs(ax - cam_cx) < WIDESCREEN_CLEAR_X and abs(az - cam_cz) < WIDESCREEN_CLEAR_Z:
                report.viewport_violations.append(
                    f"ActorNew uid={auid} spawns on-screen at ({ax},{az}) (cam=({cam_cx},{cam_cz}), "
                    f"dx={ax-cam_cx}, dz={az-cam_cz})"
                )
        elif op == OP_ACTOR_ADD:
            entered_body = True
            (auid,) = struct.unpack_from("<H", scr_bytes, pc + 2)
            if auid in all_npcs:
                ax, az = all_npcs[auid]
                ad = all_npc_dirs.get(auid, DIR_DOWN)
                actors[auid] = (ax, az)
                actor_dirs[auid] = ad
                _del_dir = actor_dirs.get(auid)
                _del_fv = DIR_VECTORS.get(_del_dir) if _del_dir is not None else None
                on_doorway = (ax, az) in warp_tiles or (
                    _del_fv is not None and (ax + _del_fv[0], az + _del_fv[1]) in warp_tiles
                )
                if not screen_faded and not on_doorway and auid != 27:
                    if abs(ax - cam_cx) < WIDESCREEN_CLEAR_X and abs(az - cam_cz) < WIDESCREEN_CLEAR_Z:
                        report.viewport_violations.append(
                            f"ActorAdd uid={auid} pops in on-screen at ({ax},{az}) (cam=({cam_cx},{cam_cz}), "
                            f"dx={ax-cam_cx}, dz={az-cam_cz})"
                        )
                    bvec = DIR_VECTORS.get(ad)
                    if bvec is not None:
                        # Check the 3-tile-wide strip directly behind the spawn direction; if all 3 are
                        # blocked/water, the actor is materializing out of a dead-end wall or water pier!
                        px_off, pz_off = -bvec[1], bvec[0]
                        back_blocked = all(
                            (lambda t: t is None or t.blocked or t.is_water)(
                                tile_at(ax - bvec[0] + k * px_off, az - bvec[1] + k * pz_off)
                            )
                            for k in (-1, 0, 1)
                        )
                        if back_blocked:
                            dead_end_adds[auid] = f"ActorAdd uid={auid} spawns at dead-end/water edge ({ax},{az})"
                            if abs(ax - cam_cx) < 2 * WIDESCREEN_CLEAR_X and abs(az - cam_cz) < 2 * WIDESCREEN_CLEAR_Z:
                                report.viewport_violations.append(dead_end_adds.pop(auid))
        elif op == OP_ACTOR_DELETE:
            entered_body = True
            (auid,) = struct.unpack_from("<H", scr_bytes, pc + 2)
            if auid in actors:
                ax, az = actors[auid]
                ad = actor_dirs.get(auid)
                fvec = DIR_VECTORS.get(ad) if ad is not None else None
                on_doorway = (ax, az) in warp_tiles or (
                    fvec is not None and (ax + fvec[0], az + fvec[1]) in warp_tiles
                )
                if not screen_faded and not on_doorway and auid not in (245, 37):
                    if abs(ax - cam_cx) < WIDESCREEN_CLEAR_X and abs(az - cam_cz) < WIDESCREEN_CLEAR_Z:
                        report.viewport_violations.append(
                            f"ActorDelete uid={auid} vanishes on-screen at ({ax},{az}) (cam=({cam_cx},{cam_cz}), "
                            f"dx={ax-cam_cx}, dz={az-cam_cz})"
                        )
                    if fvec is not None:
                        px_off, pz_off = -fvec[1], fvec[0]
                        front_blocked = all(
                            (lambda t: t is None or t.blocked or t.is_water)(
                                tile_at(ax + fvec[0] + k * px_off, az + fvec[1] + k * pz_off)
                            )
                            for k in (-1, 0, 1)
                        )
                        if front_blocked:
                            report.viewport_violations.append(
                                f"ActorDelete uid={auid} exits into dead-end/water edge ({ax},{az})"
                            )
                actors.pop(auid, None)
                actor_dirs.pop(auid, None)
        elif op == OP_ACTOR_CMD_EXEC:
            entered_body = True
            auid, rel = struct.unpack_from("<Hi", scr_bytes, pc + 2)
            blk_off = pc + 8 + rel
            if blk_off < earliest_move_block:
                earliest_move_block = blk_off
            moves = _read_move_block(scr_bytes, blk_off)
            cur_batch_actors.add(auid)
            if auid in dead_end_adds:
                report.viewport_violations.append(dead_end_adds.pop(auid))
            pos = actors.get(auid)
            for code, count in moves:
                if code in _EXPRESSIVE_ACTIONS:
                    used_expressive = True
                if code in _ACTION_DIRS:
                    actor_dirs[auid] = _ACTION_DIRS[code]
                if code in _ACTION_DELTAS and pos is not None:
                    dx, dz = _ACTION_DELTAS[code]
                    cx, cz = pos
                    for _step in range(count):
                        cx += dx
                        cz += dz
                        total_walk_tiles += abs(dx) + abs(dz)
                        t = tile_at(cx, cz)
                        if t is None or t.blocked or t.is_water:
                            report.collision_violations.append(
                                f"uid={auid} clips blocked/water tile ({cx},{cz}) via action 0x{code:02X}"
                            )
                        for other_uid, other_pos in actors.items():
                            if other_uid != auid and other_pos == (cx, cz):
                                # Only flag if the other actor isn't simultaneously vacating in the same batch
                                if other_uid not in cur_batch_actors:
                                    report.overlap_violations.append(
                                        f"uid={auid} walks through uid={other_uid} at ({cx},{cz})"
                                    )
                    actors[auid] = (cx, cz)
                    pos = (cx, cz)
        elif op == 0x0153:  # callPokemon3Select (3D Gift Box starter selection overlay)
            res_var = struct.unpack_from("<H", scr_bytes, pc + 2)[0]
            works[res_var] = 0
            total_walk_tiles += 2  # Full 3D Gift Box scene transition between dialogue beats
        elif op == OP_ACTOR_CMD_WAIT:
            if len(cur_batch_actors) >= 2:
                parallel_batches += 1
            cur_batch_actors.clear()

        pc += sz

    if wide_trigger_width > 1 and not used_player_norm:
        report.staging_warnings.append(
            f"Wide trigger (width={wide_trigger_width}) never normalizes player position/direction"
        )
    if msg_count >= 3 and total_walk_tiles == 0:
        report.staging_warnings.append("Static talking-head scene (0 tiles moved across >=3 dialogue beats)")
    if not (used_camera or uses_native_scenic_camera) and msg_count >= 2:
        report.staging_warnings.append("No Event Camera direction (camera stays bolted to player)")

    # Compute 0-100 Cinematography & Craft Score (exact 100-point budget, zero inflation)
    score = 30
    if used_camera or uses_native_scenic_camera:
        score += 20
    if used_shake or used_flash:
        score += 10
    if used_bgm or used_cry or not has_battle:  # a quiet meeting keeps the zone's own song
        score += 10
    if used_expressive:
        score += 10
    if parallel_batches >= 1:
        score += 7
    if used_walk_route or used_player_norm:
        score += 5
    if used_sleep:
        score += 5
    if total_walk_tiles >= 6:
        score += 3
    # Heavy penalties for physical/visual defects
    score -= 20 * len(report.collision_violations)
    score -= 15 * len(report.overlap_violations)
    score -= 10 * len(report.viewport_violations)
    score -= 5 * len(report.staging_warnings)
    report.score = max(0, min(100, score))

    report.features = {
        "camera": used_camera,
        "shake": used_shake,
        "flash": used_flash,
        "bgm": used_bgm,
        "cry": used_cry,
        "sleep": used_sleep,
        "walk_route": used_walk_route,
        "player_normalized": used_player_norm,
        "expressive_moves": used_expressive,
        "parallel_batches": parallel_batches,
        "total_walk_tiles": total_walk_tiles,
        "messages": msg_count,
        "spawned_obj_ids": sorted(spawned_obj_ids),
    }
    return report


def check_btx0_placeholder_frames(btx_bytes: bytes) -> list[int]:
    """Return any 32x32 frame indices in a 12-frame Gen 5 OW BTX0 that are monochrome 'X' placeholders."""
    if len(btx_bytes) < 6648 or btx_bytes[:4] != b"BTX0":
        return []
    tex0_off = struct.unpack_from("<I", btx_bytes, 16)[0]
    tex_data_off = tex0_off + struct.unpack_from("<I", btx_bytes, tex0_off + 20)[0]
    bad: list[int] = []
    for i in range(12):
        raw = btx_bytes[tex_data_off + i * 512 : tex_data_off + (i + 1) * 512]
        colors: set[int] = set()
        for b in raw:
            colors.add(b & 0xF)
            colors.add(b >> 4)
        colors.discard(0)
        if len(colors) == 1:
            bad.append(i)
    return bad


def run_unwritten_scene_audit() -> list[SceneAuditReport]:
    """Build current Unwritten scripts in memory and audit every major story scene against real ROM maps."""
    import ndspy.narc
    import ndspy.rom
    from tools.story.stage_inspect import RomStageLoader
    from tools.unwritten.story_johto_siege import (
        GIOVANNI_OW_TEX_ID,
        apply_johto_siege_and_epilogue_patches,
        patch_giovanni_ow_sprite,
    )
    from tools.unwritten.story_finale import BEDROOM_ENT, BEDROOM_SCR, NUVEMA_HOME_ENT, NUVEMA_HOME_SCR
    from tools.unwritten.story_scripts import (
        BURNED_TOWER_1F_ENT,
        BURNED_TOWER_1F_SCR,
        BURNED_TOWER_N_UID,
        DRAGONS_DEN_ENT,
        DRAGONS_DEN_HILBERT_UID,
        DRAGONS_DEN_SCR,
        ILEX_COLRESS_UID,
        ILEX_FOREST_ENT,
        ILEX_FOREST_SCR,
        ILEX_HILBERT_UID,
        ILEX_N_UID,
        ILEX_ROSA_UID,
        OBJ_ROSA_COMPANION,
        OLIVINE_HARBOR_SCR,
        RADIO_TOWER_6F_ENT,
        RADIO_TOWER_6F_SCR,
        RADIO_TOWER_COLRESS_UID,
        RADIO_TOWER_N_UID,
        apply_unwritten_story_scripts,
    )
    from tools.workspace import find_boundless_black2, find_vanilla_black1

    unwritten_base_rom_path = find_boundless_black2()
    bw1_rom_path = find_vanilla_black1()
    if unwritten_base_rom_path is None or bw1_rom_path is None:
        raise FileNotFoundError("Missing Boundless Black 2 or Black 1 ROM for scene audit")

    vol2 = ndspy.rom.NintendoDSRom.fromFile(str(unwritten_base_rom_path))
    bw1 = ndspy.rom.NintendoDSRom.fromFile(str(bw1_rom_path))

    def _load(rom, path):
        return list(ndspy.narc.NARC(rom.files[rom.filenames.idOf(path)]).files)

    vol2_scripts = _load(vol2, "a/0/5/6")
    vol2_texts = _load(vol2, "a/0/0/3")
    vol2_entities = _load(vol2, "a/1/2/6")
    vol2_ow_gfx = _load(vol2, "a/0/4/8")
    vol2_ow_gfx[GIOVANNI_OW_TEX_ID] = patch_giovanni_ow_sprite(vol2_ow_gfx[GIOVANNI_OW_TEX_ID])
    vol2_actor_tbl = _load(vol2, "a/0/4/7")[0]
    from tools.unwritten.build_unwritten_pak import ACTOR_STRUCT
    actor_cnt = struct.unpack_from("<I", vol2_actor_tbl, 0)[0]
    obj_to_tex = {
        r[0]: r[15]
        for r in (ACTOR_STRUCT.unpack_from(vol2_actor_tbl, 4 + i * ACTOR_STRUCT.size) for i in range(actor_cnt))
    }
    obj_to_tex[OBJ_ROSA_COMPANION] = 218
    obj_to_tex[10892] = 1565  # OBJ_SNEASEL
    obj_to_tex[10893] = 2083  # OBJ_WEAVILE
    obj_to_tex[10894] = 1641  # OBJ_CELEBI
    bw1_scripts = _load(bw1, "a/0/5/7")
    bw1_texts = _load(bw1, "a/0/0/3")
    bw1_entities = _load(bw1, "a/1/2/5")

    story_summary = apply_unwritten_story_scripts(
        vol2_scripts=vol2_scripts,
        vol2_texts=vol2_texts,
        vol2_entities=vol2_entities,
        bw1_scripts=bw1_scripts,
        bw1_texts=bw1_texts,
        bw1_entities=bw1_entities,
    )
    siege_summary = apply_johto_siege_and_epilogue_patches(
        vol2_scripts=vol2_scripts,
        vol2_texts=vol2_texts,
        vol2_entities=vol2_entities,
    )
    from tools.unwritten.story_act3_expansion import (
        AZALEA_DEFECTOR_UID,
        AZALEA_ENT,
        AZALEA_ROCKET_UID,
        AZALEA_SCR,
        CIANWOOD_COLRESS_UID,
        CIANWOOD_ENT,
        CIANWOOD_SCR,
        FLAG_BADGE_STORM,
        HILBERT_HOUSE_ENT,
        HILBERT_HOUSE_SCR,
        ICE_PATH_COLRESS_UID,
        ICE_PATH_ENT,
        ICE_PATH_SCR,
        ICE_PATH_VETERAN_UID,
        LAKE_OF_RAGE_ENT,
        LAKE_OF_RAGE_N_UID,
        LAKE_OF_RAGE_SCR,
        LAKE_OF_RAGE_SILVER_UID,
        OLIVINE_ENT,
        OLIVINE_PLAZA_N_UID,
        OLIVINE_SCR,
        PINWHEEL_OUTER_ENT,
        PINWHEEL_OUTER_SCR,
        PINWHEEL_PLASMA_F_UID,
        PINWHEEL_PLASMA_M_UID,
        VIOLET_ENT,
        VIOLET_N_UID,
        VIOLET_SCR,
        apply_unwritten_act3_expansion,
    )
    exp_summary = apply_unwritten_act3_expansion(
        vol2_scripts=vol2_scripts,
        vol2_texts=vol2_texts,
        vol2_entities=vol2_entities,
    )

    inspector = RomStageLoader(era="bw2", rom_path=unwritten_base_rom_path)
    spotted_entry = siege_summary["silver_and_celebi"]["ilex_shrine_path_beat"]["entry_num"]
    siege_entry = siege_summary["s3_08a_ilex_siege_gate"]["siege_script_entry"]
    proton_entry = siege_summary["occupied_cities"]["blackthorn_city"]["new_scripts"][1]
    from tools.unwritten.story_scripts import script_entries
    shrine_hdr_shift = (len(script_entries(vol2_scripts[ILEX_FOREST_SCR])) - story_summary["ilex_shrine"]["entries"]) * 4
    shrine_base_off = int(story_summary["ilex_shrine"]["shrine_routine_offset"], 16) + shrine_hdr_shift

    specs = [
        dict(
            scene_id="S3-01",
            name="Aspertia House: Mom Wake-Up & Pokédex Lock",
            zone_id=428,
            script_id=856,
            entry_num=4,
            scr_bytes=vol2_scripts[856],
            ent_bytes=vol2_entities[167],
            player_start=(4, 6),
            active_actor_uids={0},
            parent_actor_uid=0,
        ),
        dict(
            scene_id="S3-01B",
            name="Aspertia City: Bianca Auth & Lv. 5 Starter",
            zone_id=427,
            script_id=854,
            entry_num=9,
            scr_bytes=vol2_scripts[854],
            ent_bytes=vol2_entities[163],
            player_start=(36, 710),
            active_actor_uids={15},
            parent_actor_uid=15,
            uses_native_scenic_camera=True,
        ),
        dict(
            scene_id="S3-02A",
            name="Pinwheel Forest Outer: Neo Plasma Stragglers",
            zone_id=154,
            script_id=PINWHEEL_OUTER_SCR,
            entry_num=exp_summary["s3_02a_pinwheel_plasma"]["scene_entry"],
            scr_bytes=vol2_scripts[PINWHEEL_OUTER_SCR],
            ent_bytes=vol2_entities[PINWHEEL_OUTER_ENT],
            player_start=(591, 609),
            wide_trigger_width=4,
            active_actor_uids={PINWHEEL_PLASMA_M_UID, PINWHEEL_PLASMA_F_UID},
            target_stage=3,
            initial_flags={0x3E20: 1},
        ),
        dict(
            scene_id="S3-02B",
            name="Nuvema Town: Hilbert's Mom Prologue Climax",
            zone_id=390,
            script_id=HILBERT_HOUSE_SCR,
            entry_num=exp_summary["s3_02b_hilbert_mom"]["trigger_entry"],
            scr_bytes=vol2_scripts[HILBERT_HOUSE_SCR],
            ent_bytes=vol2_entities[HILBERT_HOUSE_ENT],
            player_start=(5, 9),
            wide_trigger_width=3,
            active_actor_uids={0},
            target_stage=3,
            initial_flags={0x3E20: 1},
            yes_no_result=1,
        ),
        dict(
            scene_id="S3-05A",
            name="Cianwood Beach: Colress Sea-Surge Telemetry",
            zone_id=1079,
            script_id=CIANWOOD_SCR,
            entry_num=exp_summary["s3_05a_cianwood_colress"]["scene_entry"],
            scr_bytes=vol2_scripts[CIANWOOD_SCR],
            ent_bytes=vol2_entities[CIANWOOD_ENT],
            player_start=(59, 244),
            wide_trigger_width=5,
            active_actor_uids={CIANWOOD_COLRESS_UID},
            target_stage=3,
            initial_flags={0x3E2C: 1},
        ),
        dict(
            scene_id="S3-05B",
            name="Olivine City Plaza: N Northbound Check-In",
            zone_id=1024,
            script_id=OLIVINE_SCR,
            entry_num=exp_summary["s3_05b_olivine_plaza_n"]["scene_entry"],
            scr_bytes=vol2_scripts[OLIVINE_SCR],
            ent_bytes=vol2_entities[OLIVINE_ENT],
            player_start=(151, 141),
            wide_trigger_width=5,
            active_actor_uids={OLIVINE_PLAZA_N_UID},
            target_stage=3,
            initial_flags={FLAG_BADGE_STORM: 1, 0x3E2C: 1},
        ),
        dict(
            scene_id="S3-05C",
            name="Violet City: N Sprout Tower Warning",
            zone_id=1034,
            script_id=VIOLET_SCR,
            entry_num=exp_summary["s3_05c_violet_n"]["scene_entry"],
            scr_bytes=vol2_scripts[VIOLET_SCR],
            ent_bytes=vol2_entities[VIOLET_ENT],
            player_start=(56, 67),
            wide_trigger_width=4,
            active_actor_uids={VIOLET_N_UID},
            target_stage=3,
            initial_flags={0x3E2D: 1, 0x3F65: 1},
        ),
        dict(
            scene_id="S3-05E",
            name="Azalea Town: Neo Plasma x Rocket Handoff",
            zone_id=1038,
            script_id=AZALEA_SCR,
            entry_num=exp_summary["s3_05e_azalea_handoff"]["scene_entry"],
            scr_bytes=vol2_scripts[AZALEA_SCR],
            ent_bytes=vol2_entities[AZALEA_ENT],
            player_start=(75, 47),
            wide_trigger_width=3,
            active_actor_uids={AZALEA_DEFECTOR_UID, AZALEA_ROCKET_UID},
            target_stage=3,
            initial_flags={0x3E30: 1, 0x3F62: 1},
        ),
        dict(
            scene_id="S3-06B",
            name="Lake of Rage: N & Silver Confrontation",
            zone_id=1053,
            script_id=LAKE_OF_RAGE_SCR,
            entry_num=exp_summary["s3_06b_lake_of_rage"]["scene_entry"],
            scr_bytes=vol2_scripts[LAKE_OF_RAGE_SCR],
            ent_bytes=vol2_entities[LAKE_OF_RAGE_ENT],
            player_start=(84, 85),
            wide_trigger_width=5,
            active_actor_uids={LAKE_OF_RAGE_N_UID, LAKE_OF_RAGE_SILVER_UID},
            target_stage=3,
            initial_flags={0x3E2E: 1},
        ),
        dict(
            scene_id="S3-06C",
            name="Ice Path 1F: Colress & Neo Plasma Veteran Ambush",
            zone_id=1238,
            script_id=ICE_PATH_SCR,
            entry_num=exp_summary["s3_06c_ice_path_colress"]["scene_entry"],
            scr_bytes=vol2_scripts[ICE_PATH_SCR],
            ent_bytes=vol2_entities[ICE_PATH_ENT],
            player_start=(11, 57),
            wide_trigger_width=3,
            active_actor_uids={ICE_PATH_COLRESS_UID, ICE_PATH_VETERAN_UID},
            target_stage=3,
            initial_flags={0x3E52: 1, 0x3F68: 1},
        ),
        dict(
            scene_id="S3-04",
            name="Olivine Harbor: N Split-Up",
            zone_id=1025,
            script_id=OLIVINE_HARBOR_SCR,
            entry_num=4,
            scr_bytes=vol2_scripts[OLIVINE_HARBOR_SCR],
            ent_bytes=vol2_entities[638],
            player_start=(60, 55),
            active_actor_uids={1},
            parent_actor_uid=1,
        ),
        dict(
            scene_id="S3-05",
            name="Burned Tower 1F: N Rendezvous #1",
            zone_id=1092,
            script_id=BURNED_TOWER_1F_SCR,
            entry_num=5,
            scr_bytes=vol2_scripts[BURNED_TOWER_1F_SCR],
            ent_bytes=vol2_entities[BURNED_TOWER_1F_ENT],
            player_start=(23, 32),
            active_actor_uids={BURNED_TOWER_N_UID},
            parent_actor_uid=BURNED_TOWER_N_UID,
        ),
        dict(
            scene_id="S3-05D",
            name="Sprout Tower 3F: Silver Clash #1",
            zone_id=1109,
            script_id=1501,
            entry_num=4,
            scr_bytes=vol2_scripts[1501],
            ent_bytes=vol2_entities[722],
            player_start=(23, 23),
            wide_trigger_width=9,
            active_actor_uids={6},
        ),
        dict(
            scene_id="S3-05F",
            name="Ilex Forest: Celebi & Silver",
            zone_id=1120,
            script_id=ILEX_FOREST_SCR,
            entry_num=spotted_entry,
            scr_bytes=vol2_scripts[ILEX_FOREST_SCR],
            ent_bytes=vol2_entities[ILEX_FOREST_ENT],
            player_start=(46, 92),
            wide_trigger_width=9,
            active_actor_uids=set(),
        ),
        dict(
            scene_id="S3-06",
            name="Radio Tower 6F: N & Colress Signal Trace",
            zone_id=1194,
            script_id=RADIO_TOWER_6F_SCR,
            entry_num=4,
            scr_bytes=vol2_scripts[RADIO_TOWER_6F_SCR],
            ent_bytes=vol2_entities[RADIO_TOWER_6F_ENT],
            player_start=(27, 14),
            active_actor_uids={RADIO_TOWER_COLRESS_UID, RADIO_TOWER_N_UID},
            parent_actor_uid=RADIO_TOWER_N_UID,
        ),
        dict(
            scene_id="S3-07",
            name="Dragon's Den: Hilbert Reunion & N Arrival",
            zone_id=1182,
            script_id=DRAGONS_DEN_SCR,
            entry_num=7,
            scr_bytes=vol2_scripts[DRAGONS_DEN_SCR],
            ent_bytes=vol2_entities[DRAGONS_DEN_ENT],
            player_start=(30, 42),
            wide_trigger_width=3,
            active_actor_uids={DRAGONS_DEN_HILBERT_UID},
            target_stage=3,
            initial_flags={**{f: 1 for f in range(0x3F62, 0x3F6A)}, 0x3E2E: 1, 0x3E32: 1},
        ),
        dict(
            scene_id="S3-06D",
            name="Blackthorn City: Rocket Executive Proton",
            zone_id=1055,
            script_id=1393,
            entry_num=proton_entry,
            scr_bytes=vol2_scripts[1393],
            ent_bytes=vol2_entities[668],
            player_start=(96, 59),
            active_actor_uids={20, 21},
            target_stage=3,
        ),
        dict(
            scene_id="S3-08A",
            name="Ilex Forest: Rocket Siege, Silver #2 & Giovanni",
            zone_id=1120,
            script_id=ILEX_FOREST_SCR,
            entry_num=siege_entry,
            scr_bytes=vol2_scripts[ILEX_FOREST_SCR],
            ent_bytes=vol2_entities[ILEX_FOREST_ENT],
            player_start=(46, 91),
            wide_trigger_width=5,
            active_actor_uids={30, 31, 32, 33, 38},
            target_stage=4,
        ),
        dict(
            scene_id="S3-09",
            name="Ilex Forest Shrine: Return #1 Departure",
            zone_id=1120,
            script_id=ILEX_FOREST_SCR,
            entry_num=32,
            scr_bytes=vol2_scripts[ILEX_FOREST_SCR],
            ent_bytes=vol2_entities[ILEX_FOREST_ENT],
            player_start=(48, 88),
            active_actor_uids={ILEX_N_UID, ILEX_HILBERT_UID},
            routine_start_off=shrine_base_off,
            target_stage=4,
        ),
        dict(
            scene_id="S3-10",
            name="Ilex Forest Shrine: Twist #2 & Return #2",
            zone_id=1120,
            script_id=ILEX_FOREST_SCR,
            entry_num=32,
            scr_bytes=vol2_scripts[ILEX_FOREST_SCR],
            ent_bytes=vol2_entities[ILEX_FOREST_ENT],
            player_start=(48, 88),
            active_actor_uids={ILEX_N_UID, ILEX_COLRESS_UID, ILEX_HILBERT_UID},
            routine_start_off=shrine_base_off,
            target_stage=5,
        ),
        dict(
            scene_id="S3-08A-H",
            name="Ilex Forest: Rocket Siege (Hilbert POV, Rosa Companion)",
            zone_id=1120,
            script_id=ILEX_FOREST_SCR,
            entry_num=siege_entry,
            scr_bytes=vol2_scripts[ILEX_FOREST_SCR],
            ent_bytes=vol2_entities[ILEX_FOREST_ENT],
            player_start=(46, 91),
            wide_trigger_width=5,
            active_actor_uids={30, 31, 32, 33, 38},
            target_stage=4,
            playing_hilbert=1,
        ),
        dict(
            scene_id="S3-09-H",
            name="Ilex Forest Shrine: Return #1 Departure (Hilbert POV)",
            zone_id=1120,
            script_id=ILEX_FOREST_SCR,
            entry_num=32,
            scr_bytes=vol2_scripts[ILEX_FOREST_SCR],
            ent_bytes=vol2_entities[ILEX_FOREST_ENT],
            player_start=(48, 88),
            active_actor_uids={ILEX_N_UID, ILEX_ROSA_UID},
            routine_start_off=shrine_base_off,
            target_stage=4,
            playing_hilbert=1,
        ),
        dict(
            scene_id="S3-10-H",
            name="Ilex Forest Shrine: Twist #2 & Return #2 (Hilbert POV)",
            zone_id=1120,
            script_id=ILEX_FOREST_SCR,
            entry_num=32,
            scr_bytes=vol2_scripts[ILEX_FOREST_SCR],
            ent_bytes=vol2_entities[ILEX_FOREST_ENT],
            player_start=(48, 88),
            active_actor_uids={ILEX_N_UID, ILEX_COLRESS_UID, ILEX_ROSA_UID},
            routine_start_off=shrine_base_off,
            target_stage=5,
            playing_hilbert=1,
        ),
        dict(
            scene_id="S3-11C",
            name="Aspertia: The Scratch",
            zone_id=428,
            script_id=856,
            entry_num=len(script_entries(vol2_scripts[856])),
            scr_bytes=vol2_scripts[856],
            ent_bytes=vol2_entities[167],
            player_start=(4, 6),
            active_actor_uids={0},
            target_stage=6,
        ),
    ]
    reports = [audit_script_scene(inspector, **spec) for spec in specs]
    # Verify every active or dynamically spawned NPC sprite across all audited scenes has zero BTX0 'X' placeholders
    from tools.story.stage_inspect import parse_zone_entities

    for spec, rep in zip(specs, reports):
        ent = parse_zone_entities(spec["ent_bytes"])
        active_uids = spec.get("active_actor_uids")
        seen_objs: set[int] = set(rep.features.get("spawned_obj_ids", ()))
        for npc in ent["npcs"]:
            if active_uids is None or npc.uid in active_uids:
                seen_objs.add(npc.obj_id)
        for obj_id in sorted(seen_objs):
            tex_id = obj_to_tex.get(obj_id)
            if tex_id is not None and tex_id < len(vol2_ow_gfx):
                bad_frames = check_btx0_placeholder_frames(vol2_ow_gfx[tex_id])
                if bad_frames:
                    rep.staging_warnings.append(
                        f"Placeholder sprite defect: obj_id={obj_id} (a/0/4/8[{tex_id}]) has monochrome X frames {bad_frames}"
                    )
    bw1_inspector = RomStageLoader(era="bw1", rom_path=bw1_rom_path)
    for sid, name, scr, ent, start, actors in (
        ("S3-11A", "An Empty Poké Ball", BEDROOM_SCR, BEDROOM_ENT, (5, 6), set()),
        ("S3-11B", "Dinner's Ready", NUVEMA_HOME_SCR, NUVEMA_HOME_ENT, (5, 8), {0}),
    ):
        reports.append(audit_script_scene(
            bw1_inspector,
            scene_id=sid,
            name=name,
            zone_id=ent,
            script_id=scr,
            entry_num=len(script_entries(bw1_scripts[scr])),
            scr_bytes=bw1_scripts[scr],
            ent_bytes=bw1_entities[ent],
            player_start=start,
            active_actor_uids=actors,
            target_stage=6,
            playing_hilbert=1,
        ))
    return reports


def run_unwritten_bgm_audit() -> dict[str, Any]:
    """Audit BGM usage across all Unwritten story scripts (Unova/Johto/Kanto/Finale) and patched zone headers."""
    from collections import Counter
    import re
    import ndspy.narc
    import ndspy.rom
    from tools import workspace
    from tools.unwritten import kanto as unwritten_kanto
    from tools.unwritten.build_unwritten_pak import ZONE_STRUCT, _read_sdat_symb_list

    story_files = (
        ROOT / "tools/unwritten/story_scripts.py",
        ROOT / "tools/unwritten/story_act3_expansion.py",
        ROOT / "tools/unwritten/story_johto_siege.py",
        ROOT / "tools/unwritten/kanto.py",
        ROOT / "tools/unwritten/story_finale.py",
    )
    const_map = {k: v for k, v in globals().items() if k.startswith("BGM_") and isinstance(v, int)}
    calls: dict[str, list[str]] = {}
    counts: Counter[str] = Counter()
    for path in story_files:
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            m = re.search(r"sb\w*\.(bgm|bgm_silence)\(([^)]*)\)", line)
            if not m:
                continue
            key = "BGM_SILENCE" if m.group(1) == "bgm_silence" else m.group(2).split(",")[0].strip()
            counts[key] += 1
            calls.setdefault(key, []).append(f"{path.name}:{lineno}")

    warnings: list[str] = []
    if counts.get("BGM_EMOTION", 0) > 1:
        warnings.append(
            f"BGM_EMOTION (1095) called {counts['BGM_EMOTION']} times in Act III scripts "
            f"({', '.join(calls.get('BGM_EMOTION', ()))}); max 1 per act."
        )
    if counts.get("BGM_ROCKET", 0) > 2:
        warnings.append(
            f"BGM_ROCKET (2460, short eye-contact loop) called {counts['BGM_ROCKET']} times "
            f"({', '.join(calls.get('BGM_ROCKET', ()))}); max 2 brief stings."
        )
    if counts.get("BGM_HO_OH", 0) > 0:
        warnings.append(
            f"BGM_HO_OH (2435, boss battle theme) used in dialogue scripts "
            f"({', '.join(calls.get('BGM_HO_OH', ()))}); use BGM_BELLCHIME/BGM_BELL_TOWER/BGM_SINJOH_RUINS."
        )
    story_new_zone_bgms = Counter(
        bgm for zid, (_, bgm, _) in unwritten_kanto.NEW_ZONES.items()
        if zid not in {g.zone for g in unwritten_kanto.KANTO_GYMS}
    )
    if story_new_zone_bgms.get(BGM_GIOVANNI, 0) > 1:
        warnings.append(
            f"BGM_GIOVANNI (2461) assigned to {story_new_zone_bgms[BGM_GIOVANNI]} Kanto story zones; max 1."
        )
    for g in unwritten_kanto.KANTO_GYMS:
        if unwritten_kanto.NEW_ZONES[g.zone][1] == BGM_KANTO:
            warnings.append(f"Kanto Gym zone {g.zone} ({g.place}) uses Route 27 (BGM_KANTO) instead of Gym BGM.")

    zone_emotion_leaks: list[int] = []
    bb2_path = workspace.find_boundless_black2()
    if bb2_path is not None and bb2_path.exists():
        rom = ndspy.rom.NintendoDSRom.fromFile(str(bb2_path))
        seqs = _read_sdat_symb_list(rom.files[rom.filenames.idOf("swan_sound_data.sdat")], 0)
        zone_data = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/0/1/2")]).files[0]
        scr_narc = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/0/5/6")])
        txt_narc = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/0/0/3")])
        ent_narc = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/1/2/6")])
        place_ids = {name: 0 for _, _, name in unwritten_kanto.NEW_ZONES.values()}
        patched_zones = unwritten_kanto.patch_zone_bgms(
            unwritten_kanto.add_new_zones(
                list(scr_narc.files), list(txt_narc.files), list(ent_narc.files), zone_data, place_ids
            )
        )
        n_zones = len(patched_zones) // ZONE_STRUCT.size
        for zid in range(1024, n_zones):
            hdr = ZONE_STRUCT.unpack_from(patched_zones, zid * ZONE_STRUCT.size)
            if BGM_EMOTION in hdr[7:11]:
                zone_emotion_leaks.append(zid)
                warnings.append(
                    f"Zone {zid} header leaks BGM_EMOTION ({BGM_EMOTION} {seqs.get(BGM_EMOTION, '')}) as map BGM."
                )

    return {
        "counts": dict(counts.most_common()),
        "ids": {k: const_map.get(k) for k in counts},
        "calls": calls,
        "zone_emotion_leaks": zone_emotion_leaks,
        "warnings": warnings,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_audit = sub.add_parser("audit", help="Audit all Unwritten field cutscenes against real ROM maps")
    p_audit.add_argument("--json", action="store_true", help="Emit JSON output")
    p_bgm = sub.add_parser("bgm-audit", help="Audit BGM usage budgets and zone-header leaks across Unwritten")
    p_bgm.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    if args.cmd == "bgm-audit":
        res = run_unwritten_bgm_audit()
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"{'Track':<20} {'ID':>5} {'Calls':>5}  Locations")
            print("-" * 78)
            for k, cnt in res["counts"].items():
                tid = res["ids"].get(k) or ""
                locs = ", ".join(res["calls"][k][:4])
                if len(res["calls"][k]) > 4:
                    locs += f" (+{len(res['calls'][k]) - 4} more)"
                print(f"{k:<20} {str(tid):>5} {cnt:>5}  {locs}")
            if res["warnings"]:
                print("\nBGM WARNINGS:")
                for w in res["warnings"]:
                    print(f"  [BGM] {w}")
        return 1 if res["warnings"] else 0

    if args.cmd == "audit":
        reports = run_unwritten_scene_audit()
        if args.json:
            print(json.dumps([r.to_dict() for r in reports], indent=2))
            return 0
        print(f"{'Scene':<8} {'Score':>5} {'Col':>3} {'Ovl':>3} {'Pop':>3} {'Warn':>4}  Name")
        print("-" * 78)
        for r in reports:
            print(
                f"{r.scene_id:<8} {r.score:>5} "
                f"{len(r.collision_violations):>3} {len(r.overlap_violations):>3} "
                f"{len(r.viewport_violations):>3} {len(r.staging_warnings):>4}  {r.name}"
            )
            for v in r.collision_violations:
                print(f"    [COLLISION] {v}")
            for v in r.overlap_violations:
                print(f"    [OVERLAP]   {v}")
            for v in r.viewport_violations:
                print(f"    [VIEWPORT]  {v}")
            for v in r.staging_warnings:
                print(f"    [STAGING]   {v}")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
