"""Single source of truth for symmetric Gym & Elite Four field effects (Vol. II & Unwritten).

Mirrors `shared/gym_field_rules.h` for:
  - ROM battle-start messages appended to `a/0/0/2[19]` (sequential IDs starting at 265)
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
    battle_msg: str | None = None  # Appended to a/0/0/2[19] in rule order, skipping weather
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
        'Major status wears off after two active turns.',
        'Haunted Floor!\nStatus fades after two active turns!',
    ),
    GymFieldSpec(
        'lighthouse_forge', 'GFR_LIGHTHOUSE_FORGE', 12, 'Lighthouse Forge',
        'Once per Pokémon, surviving a super-effective hit raises Defense.',
        'Lighthouse Forge!\nSurvive a weakness hit for +1 Def!',
    ),
    GymFieldSpec(
        'dragons_den', 'GFR_DRAGONS_DEN', 13, "Dragon's Den",
        'Below half HP, opposing stat drops fail.',
        "Dragon's Den!\nBelow half HP, resist stat drops!",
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
        'Water hits clear hazards from your side.',
        'Cerulean Pool!\nWater hits clear your hazards!',
    ),
    GymFieldSpec(
        'electric_terrain', 'GFR_ELECTRIC_TERRAIN', 19, 'Electric Terrain',
        'Battle opens on Electric Terrain.',
        'Electric Terrain!\nElectric Terrain covers the floor!',
    ),
    GymFieldSpec(
        'hidden_walls', 'GFR_HIDDEN_WALLS', 20, 'Hidden Walls',
        'Increased-priority moves deal 30% more damage for both sides.',
        'Hidden Walls! Priority moves\nstrike 30% harder from the shadows!',
    ),
    GymFieldSpec(
        'museum_guard', 'GFR_MUSEUM_GUARD', 21, 'Museum Guard',
        'After an ally faints, its replacement takes half damage from the first hit.',
        'Museum Guard!\nReplacements halve the first hit!',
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
    GymFieldSpec(
        'table_service', 'GFR_TABLE_SERVICE', 26, 'Table Service',
        'The first super-effective hit per side heals the attacker by 1/8 max HP.',
        'Table Service!\nFirst weakness hit heals its user!',
    ),
    GymFieldSpec(
        'first_lesson', 'GFR_FIRST_LESSON', 27, 'First Lesson',
        'Each Pokémon heals 1/8 max HP on its first stat boost.',
        'First Lesson!\nYour first stat boost restores HP!',
    ),
    GymFieldSpec(
        'high_altitude', 'GFR_HIGH_ALTITUDE', 28, 'High Altitude',
        'Airborne Pokémon gain 20% Speed.',
        'High Altitude!\nAirborne Pokémon gain 20% Speed!',
    ),
    GymFieldSpec(
        'rolling_momentum', 'GFR_ROLLING_MOMENTUM', 29, 'Rolling Momentum',
        'Repeat successful hits for 10% more damage per turn, up to 40%.',
        'Rolling Momentum!\nRepeat hits gain 10%, up to 40%!',
    ),
    GymFieldSpec(
        'grassy_terrain', 'GFR_GRASSY_TERRAIN', 30, 'Grassy Terrain',
        'Battle opens on Grassy Terrain.',
        'Grassy Terrain!\nGrassy Terrain covers the floor!',
    ),
    GymFieldSpec(
        'psychic_terrain', 'GFR_PSYCHIC_TERRAIN', 31, 'Psychic Terrain',
        'Battle opens on Psychic Terrain.',
        'Psychic Terrain!\nPsychic Terrain covers the floor!',
    ),
    GymFieldSpec(
        'champions_arena', 'GFR_CHAMPIONS_ARENA', 32, "Champion's Arena",
        'Each Pokémon raises its highest stat on first entry.',
        "Champion's Arena!\nFirst entry raises your best stat!",
    ),
    GymFieldSpec(
        'fault_line', 'GFR_FAULT_LINE', 33, 'Fault Line',
        'The first Rock hit per side sets Stealth Rock.',
        'Fault Line!\nFirst Rock hit sets Stealth Rock!',
    ),
    GymFieldSpec(
        'phantom_stage', 'GFR_PHANTOM_STAGE', 34, 'Phantom Stage',
        'A knockout move is disabled for the next turn.',
        'Phantom Stage!\nKO moves must rest for one turn!',
    ),
    GymFieldSpec(
        'fighting_spirit', 'GFR_FIGHTING_SPIRIT', 35, 'Fighting Spirit',
        'Surviving contact raises Attack once per turn.',
        'Fighting Spirit!\nTake contact for +1 Atk each turn!',
    ),
    GymFieldSpec(
        'steelworks', 'GFR_STEELWORKS', 36, 'Steelworks',
        'Each Pokémon halves its first physical hit.',
        'Steelworks!\nFirst physical hit deals half damage!',
    ),
    GymFieldSpec(
        'thin_ice', 'GFR_THIN_ICE', 37, 'Thin Ice',
        'Switch-ins lose a third of their Speed for one turn.',
        'Thin Ice!\nSwitch-ins slow for one turn!',
    ),
    GymFieldSpec(
        'power_grid', 'GFR_POWER_GRID', 38, 'Power Grid',
        'An Electric hit powers up the next non-Electric hit by 30%.',
        'Power Grid!\nElectric hits charge other moves!',
    ),
    GymFieldSpec(
        'swarm_relay', 'GFR_SWARM_RELAY', 39, 'Swarm Relay',
        'A replacement after a knockout grants its side two turns of double Speed.',
        'Swarm Relay!\nAfter a KO, allies speed up!',
    ),
    GymFieldSpec(
        'second_wind', 'GFR_SECOND_WIND', 40, 'Second Wind',
        'The first contact hit each turn restores 1/16 max HP to the attacker.',
        'Second Wind!\nContact heals once per turn!',
    ),
    GymFieldSpec(
        'ice_breaker', 'GFR_ICE_BREAKER', 41, 'Ice Breaker',
        'At half HP or less, Speed rises by 50%.',
        'Ice Breaker!\nHalf HP or less grants 50% Speed!',
    ),
    GymFieldSpec(
        'bedrock', 'GFR_BEDROCK', 42, 'Bedrock',
        'At full HP, super-effective hits deal 25% less damage.',
        'Bedrock!\nFull HP softens weakness hits!',
    ),
    GymFieldSpec(
        'overgrowth', 'GFR_OVERGROWTH', 43, 'Overgrowth',
        'The first major status on each Pokémon is cured at the end of the turn.',
        'Overgrowth!\nFirst status clears at turn end!',
    ),
    GymFieldSpec(
        'riptide', 'GFR_RIPTIDE', 44, 'Riptide',
        'Each Pokémon heals 1/8 max HP the first time it switches in hurt.',
        'Riptide!\nSwitch in hurt to heal once!',
    ),
)

FIELD_BY_SLUG: dict[str, GymFieldSpec] = {f.slug: f for f in GYM_FIELDS}
FIELD_BY_ENUM: dict[str, GymFieldSpec] = {f.enum_name: f for f in GYM_FIELDS}


def battle_start_message_overrides() -> dict[int, str]:
    """Return {msg_id: text} for a/0/0/2[19] starting at GFR_MSG_BASE."""
    out: dict[int, str] = {}
    for spec in GYM_FIELDS:
        if spec.battle_msg is not None:
            out[GFR_MSG_BASE + len(out)] = spec.battle_msg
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
