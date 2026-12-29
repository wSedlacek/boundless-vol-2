"""Single source of truth for symmetric Gym & Elite Four field effects (Vol. II & Unwritten).

Mirrors `shared/gym_field_rules.h` for:
  - ROM battle-start messages appended to `a/0/0/2[19]` (IDs 265..285)
  - C-vs-JSON sync validation in `validate_base.py` and `validate_unwritten_trilogy.py`
  - Player-facing docs (`docs/unwritten/reference/MILESTONES_AND_BOSSES.md`) and Strategy Guide cards
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HEADER_PATH = ROOT / 'shared' / 'gym_field_rules.h'
GFR_MSG_BASE = 265


@dataclass(frozen=True)
class GymFieldSpec:
    slug: str
    enum_name: str
    rule_id: int
    name: str
    summary: str
    battle_msg: str | None = None  # Appended to a/0/0/2[19] at GFR_MSG_BASE + rule_id - 1
    weather: str | None = None     # 'sun' | 'rain' | 'snow' | 'sand'


GYM_FIELDS: tuple[GymFieldSpec, ...] = (
    GymFieldSpec(
        'live_amplifiers', 'GFR_LIVE_AMPLIFIERS', 1, 'Live Amplifiers',
        'Damaging sound moves deal 20% more damage for both sides.',
        'Live Amplifiers! Sound moves\nring out 20% harder on stage!',
    ),
    GymFieldSpec(
        'silk_canopy', 'GFR_SILK_CANOPY', 2, 'Silk Canopy',
        'Attacks deal 20% more damage to targets with lowered Speed.',
        'Silk Canopy! Targets with lowered\nSpeed take 20% more damage!',
    ),
    GymFieldSpec(
        'catwalk_spotlight', 'GFR_CATWALK_SPOTLIGHT', 3, 'Catwalk Spotlight',
        'U-turn, Volt Switch, and Flip Turn deal 30% more damage.',
        'Catwalk Spotlight! Pivoting moves\nstrike 30% harder on the runway!',
    ),
    GymFieldSpec(
        'wind_tunnel', 'GFR_WIND_TUNNEL', 4, 'Wind Tunnel',
        'Flying-type moves deal 20% more damage for both sides.',
        'Wind Tunnel! The jet stream lifts\nFlying-type moves by 20%!',
    ),
    GymFieldSpec(
        'counterweight', 'GFR_COUNTERWEIGHT', 5, 'Counterweight',
        'Taking damage earlier in the turn boosts your attack by 20%.',
        'Counterweight! Taking a hit first\npowers up your counterattack by 20%!',
    ),
    GymFieldSpec(
        'cliffhanger', 'GFR_CLIFFHANGER', 6, 'Cliffhanger',
        'Pokémon at or below 1/3 HP deal 30% more damage.',
        'Cliffhanger! Pokémon at 1/3 HP\nor less strike 30% harder!',
    ),
    GymFieldSpec(
        'all_in', 'GFR_ALL_IN', 7, 'All In',
        'Moves with under 100% accuracy deal 20% more damage.',
        'All In! Risky moves under 100%\naccuracy hit 20% harder!',
    ),
    GymFieldSpec(
        'iron_dojo', 'GFR_IRON_DOJO', 8, 'Iron Dojo',
        'Contact moves deal 20% more damage for both sides.',
        'Iron Dojo! Direct contact moves\nland 20% harder in the ring!',
    ),
    GymFieldSpec(
        'astral_chamber', 'GFR_ASTRAL_CHAMBER', 9, 'Astral Chamber',
        'Psychic-type moves deal 20% more damage for both sides.',
        'Astral Chamber! Psychic-type moves\nresonate 20% stronger here!',
    ),
    GymFieldSpec(
        'swarm_season', 'GFR_SWARM_SEASON', 10, 'Swarm Season',
        'Bug-type moves deal 20% more damage for both sides.',
        'Swarm Season! Bug-type moves\nsurge 20% stronger in the canopy!',
    ),
    GymFieldSpec(
        'haunted_floor', 'GFR_HAUNTED_FLOOR', 11, 'Haunted Floor',
        'Ghost-type moves deal 20% more damage for both sides.',
        'Haunted Floor! Ghost-type moves\nstrike 20% harder in the mist!',
    ),
    GymFieldSpec(
        'lighthouse_forge', 'GFR_LIGHTHOUSE_FORGE', 12, 'Lighthouse Forge',
        'Steel-type moves deal 20% more damage for both sides.',
        'Lighthouse Forge! Steel-type moves\nring 20% harder in the beacon!',
    ),
    GymFieldSpec(
        'dragons_den', 'GFR_DRAGONS_DEN', 13, "Dragon's Den",
        'Dragon-type moves deal 20% more damage for both sides.',
        "Dragon's Den! Dragon-type moves\nroar 20% stronger in the shrine!",
    ),
    GymFieldSpec(
        'hall_of_mirrors', 'GFR_HALL_OF_MIRRORS', 14, 'Hall of Mirrors',
        'Attacks deal 20% more damage to targets with any raised stat.',
        'Hall of Mirrors! Boosted targets\ntake 20% more damage!',
    ),
    GymFieldSpec(
        'poison_mist', 'GFR_POISON_MIST', 15, 'Poison Mist',
        'Attacks deal 30% more damage to poisoned targets.',
        'Poison Mist! Poisoned Pokémon\ntake 30% more damage!',
    ),
    GymFieldSpec(
        'iron_ring', 'GFR_IRON_RING', 16, 'Iron Ring',
        'Punching moves deal 20% more damage for both sides.',
        'Iron Ring! Punching moves\nhit 20% harder for both sides!',
    ),
    GymFieldSpec(
        'favorites', 'GFR_FAVORITES', 17, 'Favorites',
        'Pokémon at full HP take 20% less damage from attacks.',
        'Favorites! Pokémon at full HP\ntake 20% less damage!',
    ),
    GymFieldSpec(
        'cerulean_pool', 'GFR_CERULEAN_POOL', 18, 'Cerulean Pool',
        'Water-type moves deal 20% more damage for both sides.',
        'Cerulean Pool! Water-type moves\nsurge 20% stronger here!',
    ),
    GymFieldSpec(
        'live_wire', 'GFR_LIVE_WIRE', 19, 'Live Wire',
        'Electric-type moves deal 20% more damage for both sides.',
        'Live Wire! Electric-type moves\narc 20% harder across the floor!',
    ),
    GymFieldSpec(
        'hidden_walls', 'GFR_HIDDEN_WALLS', 20, 'Hidden Walls',
        'Increased-priority moves deal 30% more damage for both sides.',
        'Hidden Walls! Priority moves\nstrike 30% harder from the shadows!',
    ),
    GymFieldSpec(
        'museum_hush', 'GFR_MUSEUM_HUSH', 21, 'Museum Hush',
        'Damaging sound moves deal half damage in the quiet library.',
        'Museum Hush! Sound moves echo\nsoftly and deal half damage!',
    ),
    GymFieldSpec(
        'weather_sand', 'GFR_WEATHER_SAND', 22, 'Mine Dust',
        'Battle opens in a Sandstorm until either side changes weather.',
        weather='sand',
    ),
    GymFieldSpec(
        'weather_rain', 'GFR_WEATHER_RAIN', 23, 'High Tide',
        'Battle opens in Rain until either side changes weather.',
        weather='rain',
    ),
    GymFieldSpec(
        'weather_snow', 'GFR_WEATHER_SNOW', 24, 'Glacier Rink',
        'Battle opens in Snow until either side changes weather.',
        weather='snow',
    ),
    GymFieldSpec(
        'weather_sun', 'GFR_WEATHER_SUN', 25, 'Sunlit Atrium',
        'Battle opens in Harsh Sunlight until either side changes weather.',
        weather='sun',
    ),
)

FIELD_BY_SLUG: dict[str, GymFieldSpec] = {f.slug: f for f in GYM_FIELDS}
FIELD_BY_ENUM: dict[str, GymFieldSpec] = {f.enum_name: f for f in GYM_FIELDS}


def battle_start_message_overrides() -> dict[int, str]:
    """Return {msg_id: text} for a/0/0/2[19] starting at GFR_MSG_BASE."""
    out: dict[int, str] = {}
    for spec in GYM_FIELDS:
        if spec.battle_msg is not None:
            out[GFR_MSG_BASE + spec.rule_id - 1] = spec.battle_msg
    return out


def parse_c_gym_field_tables(header_path: Path = HEADER_PATH) -> tuple[dict[int, str], dict[int, str]]:
    """Parse kVol2GymFields and kUnwrittenGymFields from shared/gym_field_rules.h -> ({tid: slug}, {tid: slug})."""
    txt = header_path.read_text(encoding='utf-8')

    def _parse(name: str) -> dict[int, str]:
        m = re.search(rf'{name}\[\]\s*=\s*\{{(.*?)\}};', txt, re.S)
        if not m:
            raise ValueError(f'Failed to parse {name}[] from {header_path}')
        rows = re.findall(r'\{\s*(\d+)u?\s*,\s*(GFR_[A-Z0-9_]+)\s*,\s*0u?\s*\}', m.group(1))
        out: dict[int, str] = {}
        prev = -1
        for tid_s, enum_s in rows:
            tid = int(tid_s)
            if tid <= prev:
                raise ValueError(f'{name}[] is not strictly sorted at trainer_id {tid}')
            prev = tid
            if enum_s not in FIELD_BY_ENUM:
                raise ValueError(f'Unknown GymFieldRule enum {enum_s} in {name}[]')
            out[tid] = FIELD_BY_ENUM[enum_s].slug
        return out

    return _parse('kVol2GymFields'), _parse('kUnwrittenGymFields')
