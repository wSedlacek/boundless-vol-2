#!/usr/bin/env python3
"""BW2 Battle Action Sequencer & Shared-AI Fast-Forward Driver for boundless-vol-2.

Provides:
  1. Exact BW2 battle bottom-screen touch & button sequence generators
     (`fight_move`, `switch_mon`, `use_bag_item`, `quick_throw_ball`,
     `run_from_battle`, `advance_dialogue`) emitting both `--keys` strings
     compatible with `tools/testbed.py` / `tools/nds/nds_harness.py` and
     declarative step lists.
  2. Live RAM battle-state hooks reusing `tools/nds/battle_lab.py`
     (`discover_battle_pcons`, `snapshot_battle`) to inspect player/foe HP,
     types, stats, stages, abilities, items, conditions, moves, and PP.
  3. The same enemy AI policy compiled from `shared/battle_ai_policy.c`
     (loaded as a cached host shared library via `ctypes`, with an exact
     pure-Python fallback if no compiler is available) so automated test
     orchestration can win or throw battles cleanly in fast-forward.

Examples:
  # Emit a --keys sequence for a scripted 2-turn fight with Mega Evolution
  .venv/bin/python3 tools/nds/battle_driver.py seq "fight:0+mega,fight:1"

  # Auto-drive a live battle from a savestate using the shared foe AI policy
  .venv/bin/python3 tools/nds/battle_driver.py run \\
      --rom build/nds/bb2_vol2.nds --state path/to/battle.savestate --strategy ai
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "nds")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

SHARED_DIR = ROOT / "shared"
HOST_AI_LIB = ROOT / "build" / "nds" / (
    "libbattle_ai_policy.dylib" if sys.platform == "darwin" else "libbattle_ai_policy.so"
)

# ---------------------------------------------------------------------------
# Verified BW2 OV 168 Battle Bottom-Screen Touch Coordinates (256x192 DS)
# ---------------------------------------------------------------------------
TOUCH_FIGHT = (128, 92)
TOUCH_BAG = (46, 168)
TOUCH_POKEMON = (128, 168)
TOUCH_RUN = (210, 168)
TOUCH_MEGA = (40, 168)          # Boundless bottom-left 80x44 Gen 5 Mega hex button
TOUCH_QUICK_THROW = (212, 168)  # Quick Throw Poké Ball slot in wild battles

TOUCH_MOVE_SLOTS: tuple[tuple[int, int], ...] = (
    (64, 68),   # Move 0 (top-left)
    (192, 68),  # Move 1 (top-right)
    (64, 126),  # Move 2 (bottom-left)
    (192, 126), # Move 3 (bottom-right)
)

TOUCH_DOUBLE_TARGETS: dict[str, tuple[int, int]] = {
    "foe_left": (88, 60),
    "foe_right": (168, 60),
    "ally_left": (88, 126),
    "ally_right": (168, 126),
}

TOUCH_PARTY_SLOTS: tuple[tuple[int, int], ...] = (
    (64, 34),   # Slot 0
    (192, 46),  # Slot 1
    (64, 84),   # Slot 2
    (192, 96),  # Slot 3
    (64, 134),  # Slot 4
    (192, 146), # Slot 5
)
TOUCH_PARTY_SWITCH = (128, 100)  # "SHIFT" / "SEND OUT" popup confirm
TOUCH_YES = (128, 74)
TOUCH_NO = (128, 124)

TOUCH_BAG_POCKETS: dict[str, tuple[int, int]] = {
    "hp": (68, 56),
    "medicine": (68, 56),
    "status": (188, 56),
    "balls": (68, 114),
    "pokeballs": (68, 114),
    "battle": (188, 114),
}

# 18-type chart (Gen 6+ with Fairy = 17, matching BW2/Boundless type IDs)
# 0:Normal 1:Fight 2:Flying 3:Poison 4:Ground 5:Rock 6:Bug 7:Ghost 8:Steel
# 9:Fire 10:Water 11:Grass 12:Electric 13:Psychic 14:Ice 15:Dragon 16:Dark 17:Fairy
TYPE_NAMES: tuple[str, ...] = (
    "Normal", "Fighting", "Flying", "Poison", "Ground", "Rock",
    "Bug", "Ghost", "Steel", "Fire", "Water", "Grass",
    "Electric", "Psychic", "Ice", "Dragon", "Dark", "Fairy",
)
TYPE_NAME_TO_ID: dict[str, int] = {name.lower(): idx for idx, name in enumerate(TYPE_NAMES)}

_EFF_SUPER: dict[int, set[int]] = {
    1: {0, 5, 8, 14, 16},
    2: {1, 6, 11},
    3: {11, 17},
    4: {3, 5, 8, 9, 12},
    5: {2, 6, 9, 14},
    6: {11, 13, 16},
    7: {7, 13},
    8: {5, 14, 17},
    9: {6, 8, 11, 14},
    10: {4, 5, 9},
    11: {4, 5, 10},
    12: {2, 10},
    13: {1, 3},
    14: {2, 4, 11, 15},
    15: {15},
    16: {7, 13},
    17: {1, 15, 16},
}
_EFF_RESIST: dict[int, set[int]] = {
    0: {5, 8},
    1: {2, 3, 6, 13, 17},
    2: {5, 8, 12},
    3: {3, 4, 5, 7},
    4: {6, 11},
    5: {1, 4, 8},
    6: {1, 2, 3, 7, 8, 9, 17},
    7: {16},
    8: {8, 9, 10, 12},
    9: {5, 9, 10, 15},
    10: {10, 11, 15},
    11: {2, 3, 6, 8, 9, 11, 15},
    12: {11, 12, 15},
    13: {8, 13},
    14: {8, 9, 10, 14},
    15: {8},
    16: {1, 16, 17},
    17: {3, 8, 9},
}
_EFF_IMMUNE: dict[int, set[int]] = {
    0: {7},
    1: {7},
    3: {8},
    4: {2},
    7: {0},
    12: {4},
    13: {16},
    15: {17},
}


def type_effectiveness(move_type: int, def_type1: int, def_type2: int) -> float:
    """Return Gen 6+ type multiplier (0.0, 0.25, 0.5, 1.0, 2.0, 4.0)."""
    mult = 1.0
    seen = {def_type1}
    types = [def_type1]
    if def_type2 != def_type1 and 0 <= def_type2 < 18:
        types.append(def_type2)
        seen.add(def_type2)
    for dt in types:
        if dt in _EFF_IMMUNE.get(move_type, ()):
            return 0.0
        if dt in _EFF_SUPER.get(move_type, ()):
            mult *= 2.0
        elif dt in _EFF_RESIST.get(move_type, ()):
            mult *= 0.5
    return mult


def type_eff_code(mult: float) -> int:
    """Map multiplier to BW2 AI effectiveness code (0=immune, 1=0.25x, 2=0.5x, 3=1x, 4=2x, 5=4x)."""
    if mult <= 0.0:
        return 0
    if mult <= 0.25:
        return 1
    if mult <= 0.5:
        return 2
    if mult < 2.0:
        return 3
    if mult < 4.0:
        return 4
    return 5


# ---------------------------------------------------------------------------
# Battle Action Sequencer (emits both --keys strings and step dicts)
# ---------------------------------------------------------------------------

def _touch_step(xy: tuple[int, int], gap: int = 24, *, zl: bool = False) -> dict:
    return {"touch": [xy[0], xy[1]], "frames": 6, "gap": gap, "zl": zl}


def steps_to_keys(steps: list[dict]) -> str:
    """Format declarative step dicts into a `tools/testbed.py`-compatible `--keys` string."""
    tokens: list[str] = []
    for st in steps:
        suf = "+" if st.get("zl") else ""
        if "touch" in st:
            x, y = st["touch"]
            gap = int(st.get("gap", 24))
            tokens.append(f"touch:{x}:{y}:{gap}{suf}")
        elif "wait" in st:
            tokens.append(f"wait:{int(st['wait'])}{suf}")
        elif "shot" in st:
            tokens.append(f"shot:{st['shot']}")
        elif "tap" in st:
            btn = str(st["tap"]).upper()
            rep = int(st.get("repeat", 1))
            if rep > 1:
                tokens.append(f"{btn}*{rep}{suf}")
            else:
                frames = int(st.get("frames", 6))
                gap = int(st.get("gap", 20))
                tokens.append(f"{btn}:{frames}:{gap}{suf}")
        elif "hold" in st:
            btn = str(st["hold"]).upper()
            frames = int(st.get("frames", 16))
            tokens.append(f"{btn}:{frames}{suf}")
    return ",".join(tokens)


def fight_move(
    slot: int,
    *,
    mega: bool = False,
    target: str | None = None,
    double_battle: bool = False,
    gap: int = 24,
    zl: bool = False,
) -> list[dict]:
    """Generate steps to select FIGHT -> [optional Mega] -> move slot 0..3 -> [optional double target]."""
    if not (0 <= slot <= 3):
        raise ValueError(f"Move slot must be 0..3, got {slot}")
    steps = [_touch_step(TOUCH_FIGHT, gap=gap, zl=zl)]
    if mega:
        steps.append(_touch_step(TOUCH_MEGA, gap=14, zl=zl))
    steps.append(_touch_step(TOUCH_MOVE_SLOTS[slot], gap=gap, zl=zl))
    if double_battle or target is not None:
        tgt_key = (target or "foe_left").lower()
        if tgt_key not in TOUCH_DOUBLE_TARGETS:
            raise ValueError(f"Unknown double target {tgt_key!r}; expected {sorted(TOUCH_DOUBLE_TARGETS)}")
        steps.append(_touch_step(TOUCH_DOUBLE_TARGETS[tgt_key], gap=gap, zl=zl))
    return steps


def switch_mon(party_slot: int, *, forced: bool = False, gap: int = 24, zl: bool = False) -> list[dict]:
    """Generate steps to switch to `party_slot` (0..5)."""
    if not (0 <= party_slot <= 5):
        raise ValueError(f"Party slot must be 0..5, got {party_slot}")
    steps: list[dict] = []
    if not forced:
        steps.append(_touch_step(TOUCH_POKEMON, gap=gap, zl=zl))
    steps.append(_touch_step(TOUCH_PARTY_SLOTS[party_slot], gap=gap, zl=zl))
    steps.append(_touch_step(TOUCH_PARTY_SWITCH, gap=gap, zl=zl))
    return steps


def use_bag_item(pocket: str = "balls", slot: int = 0, *, gap: int = 24, zl: bool = False) -> list[dict]:
    """Generate steps to open BAG -> choose pocket -> choose item slot 0..5 -> USE."""
    pkey = pocket.lower()
    if pkey not in TOUCH_BAG_POCKETS:
        raise ValueError(f"Unknown battle bag pocket {pocket!r}; expected {sorted(TOUCH_BAG_POCKETS)}")
    if not (0 <= slot <= 5):
        raise ValueError(f"Bag slot must be 0..5, got {slot}")
    item_xy = TOUCH_PARTY_SLOTS[slot]
    return [
        _touch_step(TOUCH_BAG, gap=gap, zl=zl),
        _touch_step(TOUCH_BAG_POCKETS[pkey], gap=gap, zl=zl),
        _touch_step(item_xy, gap=gap, zl=zl),
        {"tap": "A", "frames": 6, "gap": gap, "zl": zl},
    ]


def quick_throw_ball(*, gap: int = 24, zl: bool = False) -> list[dict]:
    """Generate steps to tap the Boundless Quick Throw Poké Ball button."""
    return [_touch_step(TOUCH_QUICK_THROW, gap=gap, zl=zl)]


def run_from_battle(*, gap: int = 24, zl: bool = False) -> list[dict]:
    """Generate steps to tap RUN in a wild battle."""
    return [_touch_step(TOUCH_RUN, gap=gap, zl=zl)]


def advance_dialogue(taps: int = 6, *, gap: int = 18, zl: bool = False) -> list[dict]:
    return [{"tap": "A", "frames": 6, "gap": gap, "repeat": max(1, taps), "zl": zl}]


def confirm_yes(*, gap: int = 24, zl: bool = False) -> list[dict]:
    return [_touch_step(TOUCH_YES, gap=gap, zl=zl)]


def decline_no(*, gap: int = 24, zl: bool = False) -> list[dict]:
    return [_touch_step(TOUCH_NO, gap=gap, zl=zl)]


def parse_action_script(script: str, *, double_battle: bool = False, zl: bool = False) -> list[dict]:
    """Parse a concise comma-separated battle action spec into harness steps.

    Tokens:
      - `fight:0`, `fight:2+mega`, `fight:1@foe_right`
      - `switch:2`, `switch:1+forced`
      - `bag:balls:0`, `quick_throw`, `run`, `advance:8`, `yes`, `no`, `wait:60`
    """
    steps: list[dict] = []
    for raw in script.split(","):
        tok = raw.strip()
        if not tok:
            continue
        low = tok.lower()
        if low.startswith("fight:"):
            spec = low.split(":", 1)[1]
            target = None
            if "@" in spec:
                spec, target = spec.split("@", 1)
            mega = "+mega" in spec
            slot = int(spec.replace("+mega", ""))
            steps.extend(fight_move(slot, mega=mega, target=target, double_battle=double_battle, zl=zl))
        elif low.startswith("switch:"):
            spec = low.split(":", 1)[1]
            forced = "+forced" in spec
            slot = int(spec.replace("+forced", ""))
            steps.extend(switch_mon(slot, forced=forced, zl=zl))
        elif low.startswith("bag:"):
            parts = low.split(":")
            pocket = parts[1] if len(parts) > 1 else "balls"
            slot = int(parts[2]) if len(parts) > 2 else 0
            steps.extend(use_bag_item(pocket, slot, zl=zl))
        elif low in ("quick_throw", "quickthrow", "ball"):
            steps.extend(quick_throw_ball(zl=zl))
        elif low == "run":
            steps.extend(run_from_battle(zl=zl))
        elif low.startswith("advance:"):
            steps.extend(advance_dialogue(int(low.split(":", 1)[1]), zl=zl))
        elif low == "advance":
            steps.extend(advance_dialogue(6, zl=zl))
        elif low == "yes":
            steps.extend(confirm_yes(zl=zl))
        elif low == "no":
            steps.extend(decline_no(zl=zl))
        elif low.startswith("wait:"):
            steps.append({"wait": int(low.split(":", 1)[1]), "zl": zl})
        else:
            raise ValueError(f"Unknown battle action token {tok!r}")
    return steps


# ---------------------------------------------------------------------------
# Shared C Enemy AI Policy Bridge (`shared/battle_ai_policy.c`)
# ---------------------------------------------------------------------------

class SharedBattleAI:
    """Thin bridge into the exact `shared/battle_ai_policy.c` C policy used by enemy trainers."""

    def __init__(self, *, compile_native: bool = True):
        self._lib = self._load_native() if compile_native else None

    @property
    def native_loaded(self) -> bool:
        return self._lib is not None

    @staticmethod
    def _load_native():
        src = SHARED_DIR / "battle_ai_policy.c"
        hdr = SHARED_DIR / "battle_ai_policy.h"
        strat = SHARED_DIR / "battle_ai_strategy.h"
        if not src.is_file():
            return None
        cc = shutil.which("clang") or shutil.which("cc") or shutil.which("gcc")
        if not cc:
            return None
        HOST_AI_LIB.parent.mkdir(parents=True, exist_ok=True)
        need_build = not HOST_AI_LIB.is_file()
        if not need_build:
            lib_mtime = HOST_AI_LIB.stat().st_mtime
            for dep in (src, hdr, strat):
                if dep.is_file() and dep.stat().st_mtime > lib_mtime:
                    need_build = True
                    break
        if need_build:
            cmd = [cc, "-shared", "-fPIC", "-O2", "-I", str(SHARED_DIR), str(src), "-o", str(HOST_AI_LIB)]
            try:
                subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            except (OSError, subprocess.CalledProcessError):
                return None
        try:
            lib = ctypes.CDLL(str(HOST_AI_LIB))
        except OSError:
            return None

        lib.bai_status_or_damage_blocked.argtypes = [
            ctypes.c_uint32, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            ctypes.c_uint32, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ]
        lib.bai_status_or_damage_blocked.restype = ctypes.c_int
        lib.bai_status_fails.argtypes = [
            ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
            ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32, ctypes.c_uint32,
        ]
        lib.bai_status_fails.restype = ctypes.c_int
        lib.bai_move_kos_defender.argtypes = [ctypes.c_int32, ctypes.c_int32]
        lib.bai_move_kos_defender.restype = ctypes.c_int
        lib.bai_moves_first.argtypes = [ctypes.c_int, ctypes.c_int32, ctypes.c_int32, ctypes.c_int]
        lib.bai_moves_first.restype = ctypes.c_int
        lib.bai_priority_blocked.argtypes = [ctypes.c_int, ctypes.c_uint32]
        lib.bai_priority_blocked.restype = ctypes.c_int
        lib.bai_apply_immunity_score_penalty.argtypes = [ctypes.c_int32, ctypes.c_int]
        lib.bai_apply_immunity_score_penalty.restype = ctypes.c_int32
        lib.bai_walled_switch_tier.argtypes = [ctypes.c_uint32, ctypes.c_int32]
        lib.bai_walled_switch_tier.restype = ctypes.c_int
        lib.bai_hazard_damage.argtypes = [ctypes.c_int32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_int, ctypes.c_int]
        lib.bai_hazard_damage.restype = ctypes.c_int32
        lib.bai_rank_after_hazards.argtypes = [
            ctypes.c_uint16, ctypes.c_int32, ctypes.c_int32, ctypes.c_int32, ctypes.c_uint32,
        ]
        lib.bai_rank_after_hazards.restype = ctypes.c_uint16
        lib.bai_setup_speed_boost_kind.argtypes = [ctypes.c_uint32]
        lib.bai_setup_speed_boost_kind.restype = ctypes.c_int
        return lib

    @staticmethod
    def _sound_or_bulletproof_blocked(move_id: int, def_ability: int) -> int:
        # Soundproof (43) & Bulletproof (171) move IDs matching shared/battle_ai_policy.h
        if def_ability == 43 and move_id in (
            45, 46, 47, 48, 103, 173, 195, 215, 253, 304, 319, 320, 336,
            405, 448, 496, 497, 547, 548, 555, 574, 586, 595, 668, 705, 786,
        ):
            return 1
        if def_ability == 171 and move_id in (
            140, 188, 192, 199, 247, 299, 311, 331, 350, 360, 396, 402,
            411, 412, 430, 443, 451, 464, 482, 486, 545, 581, 667, 676, 745,
        ):
            return 1
        return 0

    def is_blocked(
        self,
        *,
        move_id: int,
        move_type: int,
        damaging: bool,
        powder: bool = False,
        priority: int = 0,
        def_ability: int = 0,
        def_types: tuple[int, int] = (0, 0),
        def_item: int = 0,
        mold_breaker: bool = False,
        gastro_acid: bool = False,
    ) -> bool:
        if move_type == 4 and move_id != 614 and def_item == 541:  # Air Balloon
            return True
        grass_or_goggles = (11 in def_types) or (def_item == 650)
        sbw = self._sound_or_bulletproof_blocked(move_id, def_ability)
        if self._lib is not None:
            return bool(
                self._lib.bai_status_or_damage_blocked(
                    move_type,
                    int(damaging),
                    int(powder),
                    int(priority),
                    def_ability,
                    int(grass_or_goggles),
                    int(mold_breaker),
                    int(gastro_acid),
                    sbw,
                )
            )
        if sbw and not (mold_breaker or gastro_acid):
            return True
        if powder and grass_or_goggles:
            return True
        if mold_breaker or gastro_acid:
            return False
        if move_type == 11 and def_ability == 157:
            return True
        if move_type == 12 and def_ability in (10, 31, 78, 410):
            return True
        if move_type == 10 and def_ability in (11, 114, 87, 411):
            return True
        if move_type == 9 and def_ability in (18, 273):
            return True
        if move_type == 4 and (def_ability == 297 or (damaging and def_ability in (26, 312))):
            return True
        if priority > 0 and def_ability in (214, 219, 299):
            return True
        return False

    def move_kos(self, forecast_dmg: int, def_hp: int) -> bool:
        if self._lib is not None:
            return bool(self._lib.bai_move_kos_defender(int(forecast_dmg), int(def_hp)))
        return def_hp > 0 and forecast_dmg >= def_hp

    def moves_first(self, priority: int, my_spe: int, foe_spe: int, trick_room: bool = False) -> bool:
        if self._lib is not None:
            return bool(self._lib.bai_moves_first(int(priority), int(my_spe), int(foe_spe), int(trick_room)))
        if priority != 0:
            return priority > 0
        return (my_spe < foe_spe) if trick_room else (my_spe >= foe_spe)

    def walled_tier(self, max_dmg: int, foe_max_hp: int) -> int:
        if self._lib is not None:
            return int(self._lib.bai_walled_switch_tier(int(max(0, max_dmg)), int(max(1, foe_max_hp))))
        if foe_max_hp <= 0:
            return 0
        if max_dmg * 10 < foe_max_hp:
            return 1
        if max_dmg * 6 < foe_max_hp:
            return 2
        if max_dmg * 4 < foe_max_hp:
            return 3
        return 0

    def apply_immunity_penalty(self, score: int, blocked: bool) -> int:
        if self._lib is not None:
            return int(self._lib.bai_apply_immunity_score_penalty(int(score), int(blocked)))
        return min(score - 20, 80) if blocked else score

    def setup_speed_kind(self, move_id: int) -> int:
        if self._lib is not None:
            return int(self._lib.bai_setup_speed_boost_kind(int(move_id)))
        return 0


# ---------------------------------------------------------------------------
# Move Data Table & Decision Engine
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MoveInfo:
    id: int
    name: str
    move_type: int
    category: int  # 0=Status, 1=Physical, 2=Special
    power: int
    accuracy: int = 100
    priority: int = 0
    powder: bool = False


_DEFAULT_MOVES: dict[int, MoveInfo] = {
    1: MoveInfo(1, "Pound", 0, 1, 40),
    10: MoveInfo(10, "Scratch", 0, 1, 40),
    33: MoveInfo(33, "Tackle", 0, 1, 40),
    39: MoveInfo(39, "Tail Whip", 0, 0, 0),
    43: MoveInfo(43, "Leer", 0, 0, 0),
    45: MoveInfo(45, "Growl", 0, 0, 0),
    52: MoveInfo(52, "Ember", 9, 2, 40),
    55: MoveInfo(55, "Water Gun", 10, 2, 40),
    57: MoveInfo(57, "Surf", 10, 2, 90),
    58: MoveInfo(58, "Ice Beam", 14, 2, 90),
    85: MoveInfo(85, "Thunderbolt", 12, 2, 90),
    86: MoveInfo(86, "Thunder Wave", 12, 0, 0, 90),
    89: MoveInfo(89, "Earthquake", 4, 1, 100),
    94: MoveInfo(94, "Psychic", 13, 2, 90),
    98: MoveInfo(98, "Quick Attack", 0, 1, 40, 100, 1),
    147: MoveInfo(147, "Spore", 11, 0, 0, 100, 0, True),
    202: MoveInfo(202, "Giga Drain", 11, 2, 75),
    247: MoveInfo(247, "Shadow Ball", 7, 2, 80),
    252: MoveInfo(252, "Fake Out", 0, 1, 40, 100, 3),
    349: MoveInfo(349, "Dragon Dance", 15, 0, 0),
    370: MoveInfo(370, "Close Combat", 1, 1, 120),
    400: MoveInfo(400, "Night Slash", 16, 1, 70),
    435: MoveInfo(435, "Discharge", 12, 2, 80),
    437: MoveInfo(437, "Leaf Storm", 11, 2, 130, 90),
    442: MoveInfo(442, "Iron Head", 8, 1, 80),
    536: MoveInfo(536, "Leaf Tornado", 11, 2, 65, 90),
    585: MoveInfo(585, "Moonblast", 17, 2, 95),
}


def load_move_table(rom_path: Path | None = None) -> dict[int, MoveInfo]:
    """Load move stats from a ROM's `a/0/2/1` if available, else return built-in fallback table."""
    moves = dict(_DEFAULT_MOVES)
    if rom_path is None or not rom_path.is_file():
        return moves
    try:
        import struct
        import ndspy.narc
        import ndspy.rom

        rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
        n021 = ndspy.narc.NARC(rom.getFileByName("a/0/2/1"))
        for mid, raw in enumerate(n021.files):
            if len(raw) < 12 or mid == 0:
                continue
            mtype = raw[0]
            cat = raw[2]
            power = raw[3]
            acc = raw[4] or 100
            prio = struct.unpack_from("<b", raw, 6)[0]
            name = moves[mid].name if mid in moves else f"Move#{mid}"
            powder = mid in (77, 78, 79, 147, 476, 600)
            moves[mid] = MoveInfo(mid, name, mtype, cat, power, acc, prio, powder)
    except Exception:
        pass
    return moves


def _stage_mult(stage: int) -> float:
    stage = max(-6, min(6, int(stage)))
    return (2.0 + stage) / 2.0 if stage >= 0 else 2.0 / (2.0 - stage)


def estimate_damage(
    attacker: dict,
    defender: dict,
    move: MoveInfo,
    ai: SharedBattleAI,
) -> int:
    """Compute Gen 5 expected damage using live `BattleMon` stats, stages, STAB, effectiveness, and shared AI immunity rules."""
    if move.category == 0 or move.power <= 0:
        return 0
    def_types = (int(defender.get("type1", 0)), int(defender.get("type2", 0)))
    eff = type_effectiveness(move.move_type, def_types[0], def_types[1])
    if eff <= 0.0:
        return 0
    if ai.is_blocked(
        move_id=move.id,
        move_type=move.move_type,
        damaging=True,
        powder=move.powder,
        priority=move.priority,
        def_ability=int(defender.get("ability", 0)),
        def_types=def_types,
        def_item=int(defender.get("held_item", 0)),
        mold_breaker=int(attacker.get("ability", 0)) in (104, 163, 164),
    ):
        return 0

    lvl = max(1, int(attacker.get("level", 50)))
    a_stats = attacker.get("stats", {})
    d_stats = defender.get("stats", {})
    a_stages = attacker.get("stat_stages", {})
    d_stages = defender.get("stat_stages", {})

    if move.category == 1:
        atk = max(1.0, float(a_stats.get("atk", 50)) * _stage_mult(a_stages.get("atk", 0)))
        dfn = max(1.0, float(d_stats.get("def", 50)) * _stage_mult(d_stages.get("def", 0)))
        if "brn" in attacker.get("conditions", {}):
            atk *= 0.5
    else:
        atk = max(1.0, float(a_stats.get("spa", 50)) * _stage_mult(a_stages.get("spa", 0)))
        dfn = max(1.0, float(d_stats.get("spd", 50)) * _stage_mult(d_stages.get("spd", 0)))

    base = (((2 * lvl / 5) + 2) * move.power * (atk / dfn)) / 50 + 2
    atk_types = (int(attacker.get("type1", 0)), int(attacker.get("type2", 0)))
    stab = 1.5 if move.move_type in atk_types else 1.0
    dmg = int(base * stab * eff * 0.925)
    return max(1, dmg)


@dataclass
class BattleDecision:
    action: str  # "fight" | "switch" | "quick_throw" | "run"
    slot: int = 0
    move_id: int = 0
    move_name: str = ""
    score: int = 0
    expected_dmg: int = 0
    reason: str = ""
    steps: list[dict] = field(default_factory=list)


def choose_battle_action(
    player_mon: dict,
    foe_mon: dict,
    *,
    bench: list[tuple[int, dict]] | None = None,
    moves_db: dict[int, MoveInfo] | None = None,
    ai: SharedBattleAI | None = None,
    strategy: str = "ai",
    is_wild: bool = False,
    double_battle: bool = False,
) -> BattleDecision:
    """Choose the next player battle action using the shared enemy AI policy or a test strategy."""
    ai = ai or SharedBattleAI()
    moves_db = moves_db or _DEFAULT_MOVES
    avail_moves = [m for m in player_mon.get("moves", []) if m.get("id", 0) != 0 and m.get("pp", 1) > 0]
    if not avail_moves:
        return BattleDecision("fight", slot=0, reason="no_pp_struggle", steps=fight_move(0, double_battle=double_battle))

    foe_hp = max(1, int(foe_mon.get("hp", 1)))
    foe_max_hp = max(1, int(foe_mon.get("max_hp", foe_hp)))
    my_spe = int(player_mon.get("stats", {}).get("spe", 50))
    foe_spe = int(foe_mon.get("stats", {}).get("spe", 50))

    # Capture mode: throw ball once foe is weakened below 35% HP
    if strategy == "capture" and is_wild and foe_hp * 100 <= foe_max_hp * 35:
        return BattleDecision("quick_throw", reason="foe_weakened_catch", steps=quick_throw_ball())

    scored: list[tuple[int, int, int, MoveInfo]] = []
    max_dmg = 0
    for idx, m in enumerate(avail_moves):
        slot = int(m.get("slot", idx))
        mid = int(m["id"])
        info = moves_db.get(mid, MoveInfo(mid, f"Move#{mid}", 0, 1, 40))
        dmg = estimate_damage(player_mon, foe_mon, info, ai)
        max_dmg = max(max_dmg, dmg)

        if strategy == "lose":
            # Prefer 0-damage status moves, otherwise lowest expected damage
            score = 200 if dmg == 0 else max(1, 100 - dmg)
        elif strategy == "capture":
            # Prefer damaging moves that weaken without KOing
            if dmg == 0:
                score = 60
            elif ai.move_kos(dmg, foe_hp):
                score = 20
            else:
                score = 100 + int((dmg * 80) / foe_max_hp)
        elif strategy == "fastest_ko":
            score = 100 + dmg + (500 if ai.move_kos(dmg, foe_hp) else 0)
        else:
            # Shared enemy AI scoring (100 baseline, immunity penalty, KO + priority bonus, setup awareness)
            score = 100
            def_types = (int(foe_mon.get("type1", 0)), int(foe_mon.get("type2", 0)))
            blocked = (info.category > 0 and dmg == 0) or ai.is_blocked(
                move_id=info.id,
                move_type=info.move_type,
                damaging=info.category > 0,
                powder=info.powder,
                priority=info.priority,
                def_ability=int(foe_mon.get("ability", 0)),
                def_types=def_types,
                def_item=int(foe_mon.get("held_item", 0)),
            )
            if blocked:
                score = ai.apply_immunity_penalty(score, True)
            elif info.category > 0:
                pct = min(100, (dmg * 100) // foe_max_hp)
                score += pct
                if ai.move_kos(dmg, foe_hp):
                    score += 80
                    if ai.moves_first(info.priority, my_spe, foe_spe):
                        score += 25
                if info.accuracy < 100:
                    score -= (100 - info.accuracy) // 5
            else:
                # Status / setup moves: only boost if healthy & foe won't KO immediately
                if ai.setup_speed_kind(info.id) != 0 and int(player_mon.get("hp", 1)) * 2 > int(player_mon.get("max_hp", 1)):
                    score += 18
                else:
                    score -= 10
        scored.append((score, dmg, slot, info))

    # Consider switching when walled in `ai` mode and a better healthy bench mon exists
    if strategy == "ai" and bench and ai.walled_tier(max_dmg, foe_max_hp) == 1:
        best_sw: tuple[int, int, str] | None = None
        for b_slot, b_mon in bench:
            if b_mon.get("fainted") or int(b_mon.get("hp", 0)) <= 0:
                continue
            b_best = 0
            for bm in b_mon.get("moves", []):
                b_info = moves_db.get(int(bm.get("id", 0)), MoveInfo(int(bm.get("id", 0)), "", 0, 1, 40))
                b_best = max(b_best, estimate_damage(b_mon, foe_mon, b_info, ai))
            if b_best > max_dmg * 2 and (best_sw is None or b_best > best_sw[0]):
                best_sw = (b_best, b_slot, f"walled_switch_dmg={b_best}")
        if best_sw is not None:
            return BattleDecision(
                action="switch",
                slot=best_sw[1],
                score=150,
                expected_dmg=best_sw[0],
                reason=best_sw[2],
                steps=switch_mon(best_sw[1]),
            )

    scored.sort(key=lambda x: (x[0], x[1], -x[2]), reverse=True)
    best_score, best_dmg, best_slot, best_info = scored[0]
    reason = f"{strategy}:{best_info.name}(dmg={best_dmg},score={best_score})"
    return BattleDecision(
        action="fight",
        slot=best_slot,
        move_id=best_info.id,
        move_name=best_info.name,
        score=best_score,
        expected_dmg=best_dmg,
        reason=reason,
        steps=fight_move(best_slot, double_battle=double_battle),
    )


# ---------------------------------------------------------------------------
# Live Fast-Forward Battle Driver (`HeadlessNDS` integration)
# ---------------------------------------------------------------------------

def _execute_steps(nds, steps: list[dict]) -> None:
    for st in steps:
        if "touch" in st:
            x, y = st["touch"]
            nds.touch(int(x), int(y), hold=int(st.get("frames", 6)), gap=int(st.get("gap", 20)))
        elif "wait" in st:
            nds.run_frames(int(st["wait"]))
        elif "tap" in st:
            for _ in range(int(st.get("repeat", 1))):
                nds.tap(str(st["tap"]), hold=int(st.get("frames", 6)), gap=int(st.get("gap", 18)))


def drive_battle(
    nds,
    *,
    rom_path: Path | None = None,
    strategy: str = "ai",
    max_turns: int = 30,
    max_idle_cycles: int = 40,
    custom_decider: Callable[[dict, dict], BattleDecision] | None = None,
) -> dict:
    """Drive a live battle on `HeadlessNDS` to completion using RAM telemetry & shared enemy AI.

    Returns `{in_battle, turns, outcome, log, keys, frames}`.
    """
    from tools.nds import battle_lab

    ai = SharedBattleAI()
    moves_db = load_move_table(rom_path)
    start_frame = nds.frame_count
    turn_log: list[dict] = []
    all_steps: list[dict] = []
    seen_battle = False
    idle_cycles = 0
    last_player_hp = 0
    last_foe_hp = 0

    for turn_idx in range(max_turns * 4):
        snap = battle_lab.snapshot_battle(nds)
        if not snap.get("in_battle"):
            if seen_battle:
                break
            nds.tap("A", hold=6, gap=20)
            all_steps.append({"tap": "A", "frames": 6, "gap": 20})
            idle_cycles += 1
            if idle_cycles >= max_idle_cycles:
                break
            continue

        seen_battle = True
        mons = snap["mons"]
        # Mon IDs 0..5 = player side, 6..11 = foe side in standard Gen 5 single/double battles
        player_side = [(int(k), v) for k, v in mons.items() if int(k) < 6]
        foe_side = [(int(k), v) for k, v in mons.items() if int(k) >= 6]
        active_p = [m for _, m in player_side if m.get("appeared") and not m.get("fainted")]
        active_f = [m for _, m in foe_side if m.get("appeared") and not m.get("fainted")]
        if not active_p or not active_f:
            nds.tap("A", hold=6, gap=20)
            all_steps.append({"tap": "A", "frames": 6, "gap": 20})
            continue

        p_mon = active_p[0]
        f_mon = active_f[0]
        last_player_hp = p_mon["hp"]
        last_foe_hp = f_mon["hp"]
        bench = [(idx, m) for idx, m in player_side if m is not p_mon and not m.get("fainted")]

        if custom_decider is not None:
            decision = custom_decider(p_mon, f_mon)
        else:
            decision = choose_battle_action(
                p_mon,
                f_mon,
                bench=bench,
                moves_db=moves_db,
                ai=ai,
                strategy=strategy,
            )

        _execute_steps(nds, decision.steps)
        all_steps.extend(decision.steps)
        # Fast-forward through turn execution & text boxes
        for _ in range(12):
            nds.tap("A", hold=6, gap=18)
            all_steps.append({"tap": "A", "frames": 6, "gap": 18})
            if not battle_lab.snapshot_battle(nds).get("in_battle"):
                break

        turn_log.append({
            "step": turn_idx,
            "player_hp": f"{p_mon['hp']}/{p_mon['max_hp']}",
            "foe_hp": f"{f_mon['hp']}/{f_mon['max_hp']}",
            "action": decision.action,
            "slot": decision.slot,
            "move": decision.move_name or decision.move_id,
            "expected_dmg": decision.expected_dmg,
            "reason": decision.reason,
        })

    final_snap = battle_lab.snapshot_battle(nds)
    if not final_snap.get("in_battle") and seen_battle:
        outcome = "win" if (last_player_hp > 0 and strategy != "lose") else ("lose" if strategy == "lose" else "ended")
    else:
        outcome = "in_progress"

    return {
        "in_battle": final_snap.get("in_battle", False),
        "outcome": outcome,
        "turns": len(turn_log),
        "frames": nds.frame_count - start_frame,
        "native_ai": ai.native_loaded,
        "log": turn_log,
        "keys": steps_to_keys(all_steps),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="BW2 Battle Action Sequencer & Shared-AI Driver")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_seq = sub.add_parser("seq", help="Generate --keys / steps from a concise battle action script")
    p_seq.add_argument("script", help="e.g. 'fight:0+mega,advance:8,switch:2,fight:1'")
    p_seq.add_argument("--double", action="store_true", help="Include double-battle target tap")
    p_seq.add_argument("--zl", action="store_true", help="Append '+' 3DS ZL fast-forward marker")
    p_seq.add_argument("--json", action="store_true", help="Print JSON steps instead of --keys string")

    p_run = sub.add_parser("run", help="Drive a live battle on HeadlessNDS using shared enemy AI")
    p_run.add_argument("--rom", type=Path, required=True, help="Path to .nds ROM")
    p_run.add_argument("--sav", type=Path, default=None, help="Optional .sav path")
    p_run.add_argument("--state", type=Path, default=None, help="Optional .savestate to load directly")
    p_run.add_argument("--strategy", choices=("ai", "fastest_ko", "lose", "capture"), default="ai")
    p_run.add_argument("--max-turns", type=int, default=30)
    p_run.add_argument("--jit", action="store_true", help="Enable melonDS JIT for faster execution")

    args = parser.parse_args(argv)

    if args.cmd == "seq":
        steps = parse_action_script(args.script, double_battle=args.double, zl=args.zl)
        if args.json:
            print(json.dumps(steps, indent=2))
        else:
            print(steps_to_keys(steps))
        return 0

    from tools.nds.headless_nds import HeadlessNDS

    class _Runner(HeadlessNDS):
        def _load_game(self):
            if args.jit:
                self._vars[b"melonds_jit_enable"] = b"enabled"
            super()._load_game()

    with _Runner(rom_path=args.rom, sav_path=args.sav, console_mode="ds") as nds:
        if args.state is not None:
            nds.load_state(args.state)
        result = drive_battle(nds, rom_path=args.rom, strategy=args.strategy, max_turns=args.max_turns)
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
