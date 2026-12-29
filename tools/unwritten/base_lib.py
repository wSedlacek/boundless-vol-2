#!/usr/bin/env python3
"""
Binary codecs and lookups for the Unwritten base.

Selected NitroFS archives read and written by the compiler include
  - a/0/1/6 : Personal data (stats, types, 16-bit BB2 extended abilities, forms)
  - a/0/1/8 : Level-up learnsets
  - a/0/1/9 : Evolution tables (7 x 6-byte entries = 42 B)
  - a/0/2/1 : Move data (36 B)
  - a/0/9/1 : Trainer headers (20 B)
  - a/0/9/2 : Trainer Pokémon rosters (fmt 0/1/2/3: 8/16/10/18 B per mon)
  - a/1/2/7 : Wild encounter tables (232 B single-season / 928 B 4-season)
  - a/2/8/2 + a/2/8/3 : PokéMart inventories & item counts
"""
from __future__ import annotations

import json
import re
import struct
from functools import lru_cache
from pathlib import Path
import ndspy.rom
import ndspy.narc

from research.scripts.ingest_nds_roms import decode_gen5_text, TYPES, ENC_SLOTS
from tools.species_ids import POKEDEX_ENTRIES, ROM_SPECIES_EXT_FIRST, ROM_SPECIES_EXT_LAST, SpeciesIds

VANILLA_BASELINE = Path(__file__).resolve().parents[2] / 'research/snapshots/vanilla_base_baseline.json'

BASE_VOL1_ROM     = 'build/nds/bb2_vol1.nds'
BASE_ENHANCED_ROM = BASE_VOL1_ROM
UNWRITTEN_BASE_ROM_OUT      = 'build/nds/unwritten_base.nds'
VOL2_XDELTA_OUT   = 'build/release/boundless-black-2-v1.1.0-vol1.xdelta'
VOL2_DATA_DIR     = 'data/unwritten/base'

TYPE_TO_ID = {t.lower(): i for i, t in enumerate(TYPES)}
CATEGORY_TO_ID = {'status': 0, 'physical': 1, 'special': 2}
BATTLE_FORMAT_TO_ID = {'single': 0, 'double': 1, 'triple': 2, 'rotation': 3}

# Doctrine Law 14: Permanently banned RNG-robbery items & OHKO/evasion cheese moves
BANNED_ITEMS = {
    'brightpowder', 'bright powder', 'lax incense', 'quick claw', "king's rock", 'kings rock', 'razor fang',
}
BANNED_MOVES = {
    'double team', 'minimize', 'acupressure', 'sheer cold', 'fissure', 'horn drill', 'guillotine',
}

# Complete Story Mega Stone Pre-Obtainability Table (stone_name, species_name, unlock_split)
STORY_MEGA_STONES = [
    ('Scizorite',       'Scizor',      3),
    ('Manectite',       'Manectric',   3),
    ('Pyroarite',       'Pyroar',      3),
    ('Mawilite',        'Mawile',      3),
    ('Garbodorite G',   'Garbodor',    3),
    ('Butterfreeite G', 'Butterfree',  3),
    ('Beedrillite',     'Beedrill',    3),
    ('Clefablite',      'Clefable',    3),
    ('Pikachunite G',   'Pikachu',     3),
    ('Garchompite',     'Garchomp',    3),
    ('Eelektrossite',   'Eelektross',  4),
    ('Skarmorite',      'Skarmory',    4),
    ('Meowsticite',     'Meowstic',    4),
    ('Chesnaughtite',   'Chesnaught',  4),
    ('Delphoxite',      'Delphox',     4),
    ('Greninjite',      'Greninja',    4),
    ('Kangaskhanite',   'Kangaskhan',  5),
    ('Slowbronite',     'Slowbro',     5),
    ('Medichamite',     'Medicham',    5),
    ('Victreebelite',   'Victreebel',  5),
    ('Absolite',        'Absol',       5),
    ('Altarianite',     'Altaria',     6),
    ('Pinsirite',       'Pinsir',      6),
    ('Alakazite',       'Alakazam',    6),
    ('Audinite',        'Audino',      6),
    ('Gyaradosite',     'Gyarados',    6),
    ('Barbaracite',     'Barbaracle',  6),
    ('Abomasite',       'Abomasnow',   6),
    ('Glalitite',       'Glalie',      6),
    ('Froslassite',     'Froslass',    6),
    ('Kinglerite G',    'Kingler',     6),
    ('Golisopite',      'Golisopod',   6),
    ('Tatsugirinite',   'Tatsugiri',   6),
    ('Copperajite G',   'Copperajah',  6),
    ('Orbeetlite G',    'Orbeetle',    6),
    ('Grimmsnarlite G', 'Grimmsnarl',  6),
    ('Duraludonite G',  'Duraludon',   6),
    ('Falinksite',      'Falinks',     6),
    ('Cinderacite G',   'Cinderace',   6),
    ('Rillaboomite G',  'Rillaboom',   6),
    ('Inteleonite G',   'Inteleon',    6),
    ('Drampanite',      'Drampa',      7),
    ('Sharpedonite',    'Sharpedo',    7),
    ('Laprasite G',     'Lapras',      7),
    ('Dragoninite',     'Dragonite',   8),
]

# Unwritten base Unova badge level caps (synced with nds/payload/difficulty_rules.c kUnovaVol2; shared Normal & Challenge)
UNOVA_BADGE_CAPS = [13, 18, 24, 30, 35, 41, 47, 52, 62]

# Major capped bosses whose Ace sits +1 level above the player's shared Edge EXP level cap.
# Dedicated Challenge-only Unova IDs (tr_764..776) keep stored Ace == Cap so B2W2's native
# +1..+4 zone offsets lift Challenge Aces to +1..+4 above the shared cap without oppressive +5 stacking.
CAPPED_BOSS_ACE_BONUS_TIDS = frozenset({
    # Unova Gyms 1-8 (Normal; Challenge tr_764..771 get +1..+4 natively above shared cap)
    156,  # Cheren (Cap 13 -> Normal Ace 14 / Challenge 14)
    157,  # Roxie  (Cap 18 -> Normal Ace 19 / Challenge 19)
    154,  # Burgh  (Cap 24 -> Normal Ace 25 / Challenge 26)
    153,  # Elesa  (Cap 30 -> Normal Ace 31 / Challenge 32)
    158,  # Clay   (Cap 35 -> Normal Ace 36 / Challenge 38)
    155,  # Skyla  (Cap 41 -> Normal Ace 42 / Challenge 44)
    159,  # Drayden(Cap 47 -> Normal Ace 48 / Challenge 51)
    160,  # Marlon (Cap 52 -> Normal Ace 53 / Challenge 56)
    # Unova Climax & League R1 (Normal; Challenge tr_772..776 & tr_931..932 get +4 natively)
    344, 345,              # Colress Frigate & Ghetsis (Cap 57 -> Normal Ace 58 / Challenge 61)
    38, 40, 39, 41,        # Unova E4 R1 (Normal Ace 61 / Challenge 64)
    341,                   # Champion Iris R1 (Cap 62 -> Normal Ace 63 / Challenge 66)
    # Johto Gyms 9-16 (shared IDs; Challenge TR3D redirects tr_933..940 get +4 natively)
    1059, 1061, 1070, 1086, 1108, 1153, 1141, 1213,
    # Johto Victory Road, Radio Tower Climax, Indigo Plateau & Mt. Silver Red
    1235, 1236,              # Lysandre & Yveltal (Cap 80 -> Normal Ace 81 / Challenge 84)
    1260,                    # Silver #3 (Cap 87 -> Normal Ace 88 / Challenge 91)
    1237, 1238, 1239, 1242,  # Johto E4 (Normal Ace 89-90 / Challenge 92-93)
    1243,                    # Champion Lance (Cap 90 -> Normal Ace 91 / Challenge 94)
    834,                     # Trainer Red (Cap 95 -> Normal Ace 96 / Challenge 99)
})

# Law 9c is keyed by ROM encounter table, never by a mutable display name.
UNOVA_VICTORY_ROAD = frozenset({31, *range(71, 81)})
JOHTO_ACT1_WILD = frozenset({147, 158, 159, 160, 168, 169, 170, 171, 172, 214, 215, 216, 217})
JOHTO_VICTORY_ROAD = frozenset({187, 198, 199, 200, 207, 212})
MT_SILVER = frozenset(range(137, 145))
JOHTO_ALL_WILD = frozenset(e for e in range(137, 219) if e != 145)


def wild_level_ceiling(eid, split, method):
    """Regional wild level ceilings aligned with Unova (13->62) and Johto (66->95) caps."""
    fishing = method.endswith('rod')
    if eid in MT_SILVER:
        return 90
    if eid in JOHTO_VICTORY_ROAD:
        return 84
    if eid in JOHTO_ACT1_WILD:
        return 66
    if eid in JOHTO_ALL_WILD:
        return 74
    if eid in UNOVA_VICTORY_ROAD and fishing:
        return 65
    if eid in UNOVA_VICTORY_ROAD:
        return 62
    if split in (None, 9) or fishing:
        return 58
    return 56 if split == 8 else 52


# Doctrine Law 9a: Strict wild encounter BST ceilings per Unova split (0..7)
SPLIT_WILD_BST_CEILINGS = {
    0: 410,
    1: 425,
    2: 460,
    3: 490,
    4: 505,
    5: 520,
    6: 540,
    7: 555,
}

# Law 10a. Keep fish off land, land animals out of the water and birds off fishing rods.
STRICT_AQUATIC_LAND_BAN = {
    'magikarp','gyarados','goldeen','seaking','horsea','seadra','kingdra','shellder','cloyster',
    'tentacool','tentacruel','staryu','starmie','chinchou','lanturn','qwilfish','overqwil',
    'remoraid','octillery','mantine','mantyke','carvanha','sharpedo','wailmer','wailord',
    'barboach','whiscash','feebas','milotic','clamperl','huntail','gorebyss','relicanth','luvdisc',
    'finneon','lumineon','basculin','basculegion','basculgion','alomomola','frillish','jellicent',
    'skrelp','dragalge','clauncher','clawitzer','wishiwashi','mareanie','toxapex','bruxish',
    'pyukumuku','arrokuda','barraskewda','barrskewda','dracovish','arctovish','finizen','palafin',
    'veluza','dondozo','tatsugiri','lapras','seel','dewgong','spheal','sealeo','walrein',
    'phione','manaphy','kyogre','dhelmise','pincurchin','corsola','omanyte','omastar',
    'tirtouga','carracosta','binacle','barbaracle',
}
ALLOWED_AQUATIC_NON_WATER = {
    'dragalge','dhelmise','dratini','dragonair','dragonite','stunfisk','pincurchin','qwilfish','overqwil',
    'clodsire','wooper','eiscue','tynamo','eelektrik','eelektross',
    'inkay','malamar','clobbopus','grapploct','anorith','armaldo','lileep','cradily','masquerain','surskit',
    'cursola','corsola','tadbulb','bellibolt','slowbro',
}
FISHING_BIRD_BAN = {'pelipper','cramorant','wingull','swanna','ducklett','kilowattrel','wattrel','kilwattrel'}

# Law 10a. Use compiled species/form identities: ordinary Vulpix, Sandshrew,
# Ponyta and Vol. II Ice retypes have no special climate requirement.
SNOW_SPECIES = {
    'snorunt', 'glalie', 'froslass', 'snover', 'abomasnow', 'cubchoo', 'beartic',
    'vanillite', 'vanillish', 'vanilluxe', 'cryogonal', 'bergmite', 'avalugg',
    'snom', 'frosmoth', 'eiscue', 'cetoddle', 'cetitan',
}
SNOW_FORMS = {('vulpix', 1), ('ninetales', 1), ('sandshrew', 1), ('sandslash', 1),
               ('darumaka', 1), ('darmanitan', 2), ('darmanitan', 3)}
HEAT_SPECIES = {'slugma', 'magcargo', 'numel', 'camerupt', 'torkoal', 'turtonator',
                 'magby', 'magmar', 'magmortar'}
# Twist Mountain, Giant Chasm, Iceberg Chamber, Silver summit and Ice Path.
FROZEN_AREAS = {*range(23, 27), *range(32, 37), 91, 137, *range(208, 212)}
# Outdoor tables that support winter, excluding indoor seasonal rotations.
WINTER_AREAS = {2, 27, 28, 43, 107, 111, 116, 117, 129, 159, 161, 163, 164,
                 166, 178, 181, 182, 184}
# Reversal Mountain and Burned Tower. Virbank's furnaces suit the Magby line.
FIRE_AREAS = {*range(48, 61), 171, 172}


def climate_requirement(species: str, form: int, eid: int, season: int) -> str | None:
    if species in SNOW_SPECIES or (species, form) in SNOW_FORMS:
        if eid not in FROZEN_AREAS and not (season == 3 and eid in WINTER_AREAS):
            return 'winter outdoors or a frozen habitat'
    if species in HEAT_SPECIES and eid not in FIRE_AREAS:
        if species in {'magby', 'magmar', 'magmortar'} and eid in {46, 47}:
            return None
        return 'a fire habitat'
    return None


@lru_cache(None)
def norm_key(s: str) -> str:
    """Normalize names for typo-resistant lookup (ignores case, hyphens, spaces, apostrophes, periods)."""
    return re.sub(r"[^a-z0-9]+", "", s.lower().replace("é", "e"))


# Complete 1:1 map of all 27 10-char truncated Gen 6–9 ROM species names -> official English names
ROM_TRUNCATED_FULL_NAMES: dict[str, str] = {
    'fletchindr': 'Fletchinder',
    'barrskewda': 'Barraskewda',
    'corvsquire': 'Corvisquire',
    'corvknight': 'Corviknight',
    'kilwattrel': 'Kilowattrel',
    'centskorch': 'Centiskorch',
    'poltegeist': 'Polteageist',
    'crabmnable': 'Crabominable',
    'squawkbily': 'Squawkabilly',
    'basculgion': 'Basculegion',
    'meowscrada': 'Meowscarada',
    'fezandipti': 'Fezandipiti',
    'dudnsparce': 'Dudunsparce',
    'blacphalon': 'Blacephalon',
    'bramblghst': 'Brambleghast',
    'poltchgist': 'Poltchageist',
    'brutebonnt': 'Brute Bonnet',
    'fluttrmane': 'Flutter Mane',
    'slithrwing': 'Slither Wing',
    'sandshocks': 'Sandy Shocks',
    'roarngmoon': 'Roaring Moon',
    'walkngwake': 'Walking Wake',
    'gougngfire': 'Gouging Fire',
    'stonjorner': 'Stonjourner',
    'ironjuglis': 'Iron Jugulis',
    'ironvalint': 'Iron Valiant',
    'ironbouldr': 'Iron Boulder',
}


def canonical_species_name(raw_name: str) -> str:
    """Expand any 10-char truncated Gen 5 ROM species name to its full official English spelling."""
    return ROM_TRUNCATED_FULL_NAMES.get(norm_key(raw_name), raw_name)


def species_ids_from_rom(lut: BB2Lookup) -> SpeciesIds:
    """Read the rom_species order from the ROM's own species names. Use SpeciesIds.load() unless you are checking or
    regenerating data/unwritten/base/pokedex_entries.json."""
    national_dex_by_name: dict[str, int] = {}
    if VANILLA_BASELINE.is_file():
        for key, species in json.loads(VANILLA_BASELINE.read_text(encoding='utf-8')).get('species', {}).items():
            national_dex, _, form = key.partition(':')
            if national_dex.isdigit() and form == '0' and species.get('name'):
                national_dex_by_name[norm_key(species['name'])] = int(national_dex)
    if POKEDEX_ENTRIES.is_file():
        for national_dex, entry in json.loads(POKEDEX_ENTRIES.read_text(encoding='utf-8')).get('species', {}).items():
            national_dex_by_name.setdefault(norm_key(entry['species_name']), int(national_dex))

    ext_national_dex: dict[int, int] = {}
    for rom_species in range(ROM_SPECIES_EXT_FIRST, ROM_SPECIES_EXT_LAST + 1):
        name = canonical_species_name(lut.species_names[rom_species])
        if norm_key(name) not in national_dex_by_name:
            raise ValueError(f'No National Dex number for rom_species {rom_species} ({name!r})')
        ext_national_dex[rom_species] = national_dex_by_name[norm_key(name)]
    return SpeciesIds(ext_national_dex)


class BB2Lookup:
    """Name <-> ID resolver built directly from the Layer 1 Vol. I ROM."""

    def __init__(self, rom: ndspy.rom.NintendoDSRom):
        self.rom = rom
        n002 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/2')])
        self.species_names  = decode_gen5_text(bytes(n002.files[90]))
        self.move_names     = decode_gen5_text(bytes(n002.files[403]))
        self.item_names     = decode_gen5_text(bytes(n002.files[64]))
        self.ability_names  = decode_gen5_text(bytes(n002.files[374]))
        self.location_names = decode_gen5_text(bytes(n002.files[109]))

        self._species_map = self._build_map(self.species_names)
        self._move_map    = self._build_map(self.move_names)
        self._item_map    = self._build_map(self.item_names)
        self._ability_map = self._build_map(self.ability_names)

        # Common spelling aliases (e.g. BB2 truncated 10-char names in Gen 5 text)
        self._apply_aliases()

    @staticmethod
    def _build_map(names: list[str]) -> dict[str, int]:
        m: dict[str, int] = {}
        for idx, name in enumerate(names):
            if not name or name.startswith('-'):
                continue
            k = norm_key(name)
            if k and k not in m:
                m[k] = idx
        return m

    def _apply_aliases(self):
        # Species aliases for all 27 10-char truncated Gen 6–9 BB2 ROM names + punctuation variants
        sp_aliases = {
            'fletchinder': 'fletchindr',
            'barraskewda': 'barrskewda',
            'corvisquire': 'corvsquire',
            'corviknight': 'corvknight',
            'kilowattrel': 'kilwattrel',
            'centiskorch': 'centskorch',
            'polteageist': 'poltegeist',
            'crabominable': 'crabmnable',
            'squawkabilly': 'squawkbily',
            'basculegion': 'basculgion',
            'meowscarada': 'meowscrada',
            'fezandipiti': 'fezandipti',
            'dudunsparce': 'dudnsparce',
            'blacephalon': 'blacphalon',
            'brambleghast': 'bramblghst',
            'poltchageist': 'poltchgist',
            'brutebonnet': 'brutebonnt',
            'fluttermane': 'fluttrmane',
            'slitherwing': 'slithrwing',
            'sandyshocks': 'sandshocks',
            'roaringmoon': 'roarngmoon',
            'walkingwake': 'walkngwake',
            'gougingfire': 'gougngfire',
            'stonjourner': 'stonjorner',
            'ironjugulis': 'ironjuglis',
            'ironvaliant': 'ironvalint',
            'ironboulder': 'ironbouldr',
            'skeledirge': 'skeledirge',
            'farfetchd': 'farfetchd',
            'sirfetchd': 'sirfetchd',
            'mrmime': 'mrmime',
            'mrrime': 'mrrime',
            'mimejr': 'mimejr',
            'hooh': 'hooh',
            'porygonz': 'porygonz',
            'kommoo': 'kommoo',
            'jangmoo': 'jangmoo',
            'hakamoo': 'hakamoo',
            'nidoranm': 'nidoranm',
            'nidoranf': 'nidoranf',
        }
        for alias, target in sp_aliases.items():
            if alias not in self._species_map and target in self._species_map:
                self._species_map[alias] = self._species_map[target]
        # Nidoran gendered species IDs (Gen 5 uses private-use glyph codes for ♀/♂)
        self._species_map.setdefault('nidoranf', 29)
        self._species_map.setdefault('nidoranm', 32)
        # Item aliases
        item_aliases = {
            'none': 0,
            'heavydutyboots': self._item_map.get('heavydutyboots', self._item_map.get('hdboots', -1)),
            'nevermeltice': self._item_map.get('nevermeltice', -1),
            'kingsrock': self._item_map.get('kingsrock', -1),
        }
        for k, v in item_aliases.items():
            if isinstance(v, int) and v >= 0 and k not in self._item_map:
                self._item_map[k] = v
        # Ability aliases (Gen 5 12-char spellings)
        ab_aliases = {
            'lightningrod': 'lightningrod',
            'compoundeyes': 'compoundeyes',
            'wellbakedbody': 'wellbakedbdy',
            'supremeoverlord': 'supoverlord',
            'sharpness': 'sharpness',
        }
        for alias, target in ab_aliases.items():
            if alias not in self._ability_map and target in self._ability_map:
                self._ability_map[alias] = self._ability_map[target]

    def rom_species(self, name: str | int) -> int:
        if isinstance(name, int):
            return name
        if 'Nidoran' in name or 'nidoran' in name:
            if '⑭' in name or '♂' in name:
                return 32
            if '⑮' in name or '♀' in name:
                return 29
        k = norm_key(name)
        if k in self._species_map:
            return self._species_map[k]
        # Prefix fallback for 10-char truncated Gen 5 species names
        for mk, mv in self._species_map.items():
            if len(mk) >= 8 and k.startswith(mk):
                return mv
        raise KeyError(f'Unknown BB2 species name: {name!r}')

    def move_id(self, name: str | int) -> int:
        if isinstance(name, int):
            return name
        if not name:
            return 0
        k = norm_key(name)
        if k in self._move_map:
            return self._move_map[k]
        raise KeyError(f'Unknown BB2 move name: {name!r}')

    def item_id(self, name: str | int | None) -> int:
        if name is None or name == '' or (isinstance(name, str) and norm_key(name) == 'none'):
            return 0
        if isinstance(name, int):
            return name
        k = norm_key(name)
        if k in self._item_map:
            return self._item_map[k]
        raise KeyError(f'Unknown BB2 item name: {name!r}')

    def ability_id(self, name: str | int | None) -> int:
        if name is None or name == '':
            return 0
        if isinstance(name, int):
            return name
        k = norm_key(name)
        if k in self._ability_map:
            return self._ability_map[k]
        raise KeyError(f'Unknown BB2 ability name: {name!r}')

    def type_id(self, name: str | int) -> int:
        if isinstance(name, int):
            return name
        k = name.strip().lower()
        if k in TYPE_TO_ID:
            return TYPE_TO_ID[k]
        raise KeyError(f'Unknown type: {name!r}')


# ============================================================================
# Binary NARC Readers & Writers
# ============================================================================

def personal_index_for(n016: ndspy.narc.NARC, rom_species: int, form: int = 0) -> int:
    if form == 0:
        return rom_species
    base = bytes(n016.files[rom_species])
    form_base = struct.unpack_from('<H', base, 28)[0]
    form_cnt  = base[32]
    if not 0 < form < form_cnt:
        raise ValueError(f'Invalid form {form} for species {rom_species} (form_cnt={form_cnt}, form_base={form_base})')
    if form_base == 0:
        # Cosmetic forms (Sawsbuck, Deerling, Shellos, Gastrodon, Unown, Vivillon, etc.) share base personal stats
        return rom_species
    if (form_base + form - 1) < len(n016.files):
        return form_base + form - 1
    raise ValueError(f'Invalid form {form} for species {rom_species} (form_cnt={form_cnt}, form_base={form_base})')


def read_personal(raw: bytes) -> dict:
    hp, atk, df, spe, spa, spd = struct.unpack_from('<6B', raw, 0)
    t1, t2 = raw[6], raw[7]
    has_ext = len(raw) >= 60 and raw[0x39] == 0x42 and raw[0x3A] == 0x32 and raw[0x3B] == 0x01
    a1 = raw[24] | ((raw[0x35] << 8) if has_ext else 0)
    a2 = raw[25] | ((raw[0x36] << 8) if has_ext else 0)
    ah = raw[26] | ((raw[0x37] << 8) if has_ext else 0)
    return {
        'hp': hp, 'atk': atk, 'def': df, 'spe': spe, 'spa': spa, 'spd': spd,
        'bst': hp + atk + df + spe + spa + spd,
        'type1': t1, 'type2': t2,
        'ability1': a1, 'ability2': a2, 'ability_hidden': ah,
    }


def write_personal(raw: bytes, patch: dict, lut: BB2Lookup) -> bytes:
    buf = bytearray(raw)
    cur = read_personal(raw)
    stat_offsets = {'hp': 0, 'atk': 1, 'def': 2, 'spe': 3, 'spa': 4, 'spd': 5}
    for k, off in stat_offsets.items():
        if k in patch:
            v = int(patch[k])
            assert 1 <= v <= 255, f'Stat {k}={v} out of range'
            buf[off] = v
    if 'type1' in patch:
        buf[6] = lut.type_id(patch['type1'])
        if 'type2' not in patch and cur['type1'] == cur['type2']:
            buf[7] = buf[6]
    if 'type2' in patch:
        buf[7] = lut.type_id(patch['type2'])
    if 'catch_rate' in patch:
        cr = int(patch['catch_rate'])
        assert 3 <= cr <= 255, f'catch_rate={cr} out of range'
        buf[8] = cr

    # Abilities (handling BB2's 16-bit B2\x01 extended ability header at 0x35..0x3B)
    a1 = lut.ability_id(patch['ability1']) if 'ability1' in patch else cur['ability1']
    a2 = lut.ability_id(patch['ability2']) if 'ability2' in patch else cur['ability2']
    ah = lut.ability_id(patch['ability_hidden']) if 'ability_hidden' in patch else cur['ability_hidden']
    if any(k in patch for k in ('ability1', 'ability2', 'ability_hidden')):
        buf[24] = a1 & 0xFF
        buf[25] = a2 & 0xFF
        buf[26] = ah & 0xFF
        need_ext = (a1 >= 256 or a2 >= 256 or ah >= 256)
        has_ext = (buf[0x39] == 0x42 and buf[0x3A] == 0x32 and buf[0x3B] == 0x01)
        if need_ext or has_ext:
            buf[0x35] = (a1 >> 8) & 0xFF
            buf[0x36] = (a2 >> 8) & 0xFF
            buf[0x37] = (ah >> 8) & 0xFF
            buf[0x39] = 0x42  # 'B'
            buf[0x3A] = 0x32  # '2'
            buf[0x3B] = 0x01

    # EV yield coherence (bytes 10..11, 2 bits per stat: HP, Atk, Def, Spe, SpA, SpD):
    # Sync Atk <-> SpA EV yields automatically on clear offensive role reversals (e.g., physical Samurott, special Ursaluna-BM/Yanmega)
    # and honor any explicit 'ev_yield' dict override.
    if len(buf) >= 12:
        ev_word = struct.unpack_from('<H', buf, 10)[0]
        if 'ev_yield' in patch and isinstance(patch['ev_yield'], dict):
            ev_shifts = {'hp': 0, 'atk': 2, 'def': 4, 'spe': 6, 'spa': 8, 'spd': 10}
            for ek, sh in ev_shifts.items():
                if ek in patch['ev_yield']:
                    ev_val = max(0, min(3, int(patch['ev_yield'][ek])))
                    ev_word = (ev_word & ~(3 << sh)) | (ev_val << sh)
            struct.pack_into('<H', buf, 10, ev_word)
        else:
            ev_atk = (ev_word >> 2) & 3
            ev_spa = (ev_word >> 8) & 3
            new_atk = buf[1]
            new_spa = buf[4]
            if (ev_spa >= 2 and ev_atk == 0 and new_atk - new_spa >= 15) or (
                ev_atk >= 2 and ev_spa == 0 and new_spa - new_atk >= 15
            ):
                ev_word = (ev_word & ~((3 << 2) | (3 << 8))) | (ev_spa << 2) | (ev_atk << 8)
                struct.pack_into('<H', buf, 10, ev_word)
    return bytes(buf)


def read_move(raw: bytes) -> dict:
    return {
        'type': raw[0],
        'effect_cat': raw[1],
        'category': raw[2],
        'power': raw[3],
        'accuracy': raw[4],
        'pp': raw[5],
        'priority': struct.unpack_from('<b', raw, 6)[0],
        'effect_chance': raw[10],
        'flinch_chance': raw[15],
    }


def write_move(raw: bytes, patch: dict, lut: BB2Lookup) -> bytes:
    buf = bytearray(raw)
    if 'type' in patch:
        buf[0] = lut.type_id(patch['type'])
    if 'category' in patch:
        c = patch['category']
        buf[2] = c if isinstance(c, int) else CATEGORY_TO_ID[c.lower()]
    if 'power' in patch:
        buf[3] = int(patch['power'])
    if 'accuracy' in patch:
        buf[4] = int(patch['accuracy'])
    if 'pp' in patch:
        buf[5] = int(patch['pp'])
    if 'priority' in patch:
        struct.pack_into('<b', buf, 6, int(patch['priority']))
    if 'effect_chance' in patch:
        buf[10] = int(patch['effect_chance'])
    if 'flinch_chance' in patch:
        buf[15] = int(patch['flinch_chance'])
    return bytes(buf)


def decode_evo_target(target_word: int, src_form: int = 0, n016=None) -> tuple[int, int]:
    """Decode a/0/1/9 target word -> (base rom_species, target_form).

    Matches Boundless Black 2's in-game evolution engine (BB2_OnEvolve):
    - Bits 11..15 (`hi = target_word >> 11`):
      * If `hi > 0`: explicit form override packed as `(base_id & 0x7FF) | ((target_form + 1) << 11)`.
      * If `hi == 0`: preserves `src_form` from the pre-evolution (as vanilla Gen 5
        `PokePara_Evolve` does), falling back to `0` if `n016` is provided and `src_form`
        is out of range for `base_id` (e.g. Galarian Farfetch'd -> Sirfetch'd).
    """
    base_id = target_word & 0x7FF
    hi = target_word >> 11
    if hi > 0:
        return base_id, hi - 1
    if src_form > 0 and n016 is not None and 0 < base_id < len(n016.files):
        raw_t = n016.files[base_id]
        if len(raw_t) >= 33:
            fb = struct.unpack_from('<H', raw_t, 28)[0]
            fc = raw_t[32]
            if fb > 0 and src_form < fc:
                return base_id, src_form
    return base_id, 0


def patch_evolution_levels(raw: bytes, new_level: int, target_species: int | None = None, *, replace_method=None) -> bytes:
    """Update level-up evolution threshold(s) in a 42-byte a/0/1/9 evolution table."""
    buf = bytearray(raw)
    LEVEL_METHODS = {4, 9, 10, 11, 12, 13, 14, 15, 22, 23, 24, 25}
    changed = 0
    for slot in range(len(buf) // 6):
        method, param, target = struct.unpack_from('<HHH', buf, slot * 6)
        if method == 0:
            continue
        if replace_method is not None:
            if replace_method not in FRIENDSHIP_EVO_METHODS or not target_species or not 2 <= new_level <= 100:
                raise ValueError('Expected a targeted friendship-to-level conversion')
            if method == replace_method and target & 0x7FF == target_species:
                struct.pack_into('<HH', buf, slot * 6, 4, new_level)
                changed += 1
            continue
        if method in LEVEL_METHODS and (target_species is None or (target & 0x7FF) == target_species):
            struct.pack_into('<H', buf, slot * 6 + 2, int(new_level))
            changed += 1
    assert changed > 0, f'No level-up evolution found to update (target_species={target_species})'
    return bytes(buf)


FRIENDSHIP_EVO_METHODS = (1, 2, 3, 36, 37, 39)


def replace_evolution_method(raw: bytes, target_species: int, old_method: int, new_method: int,
                             new_param: int | None = None) -> bytes:
    """Swap one targeted friendship evolution for another method, keeping the param unless given."""
    if old_method not in FRIENDSHIP_EVO_METHODS + (42,) or not target_species:
        raise ValueError('Expected a targeted friendship evolution to replace')
    buf = bytearray(raw)
    changed = 0
    for slot in range(len(buf) // 6):
        method, param, target = struct.unpack_from('<HHH', buf, slot * 6)
        if method == old_method and target & 0x7FF == target_species:
            struct.pack_into('<HH', buf, slot * 6, new_method, param if new_param is None else new_param)
            changed += 1
    assert changed > 0, f'No method {old_method} evolution to species {target_species}'
    return bytes(buf)


def apply_evolution_spec(raw: bytes, spec: dict, lut: 'BB2Lookup') -> bytes:
    """Apply one balance_species.json `evolutions` entry to an a/0/1/9 table."""
    target = lut.rom_species(spec['target']) if 'target' in spec else None
    if 'new_item' in spec:
        return replace_evolution_method(raw, target, int(spec['replace_method']), 8, lut.item_id(spec['new_item']))
    if 'new_method' in spec:
        return replace_evolution_method(raw, target, int(spec['replace_method']), int(spec['new_method']))
    return patch_evolution_levels(raw, int(spec['new_level']), target, replace_method=spec.get('replace_method'))


def evolution_spec_label(spec: dict) -> str:
    if 'new_item' in spec:
        return f"Use {spec['new_item']}"
    if 'new_method' in spec:
        return {39: 'High Friendship'}.get(int(spec['new_method']), f"Method {spec['new_method']}")
    return f"Lv {spec['new_level']}"


def read_levelup_moves(raw: bytes, max_level: int = 100) -> set[int]:
    moves = set()
    for off in range(0, len(raw) - 3, 4):
        mid, lv = struct.unpack_from('<HH', raw, off)
        if mid == 0xFFFF and lv == 0xFFFF:
            break
        if lv <= max_level and mid > 0:
            moves.add(mid)
    return moves


def build_tm_bit_map(rom: ndspy.rom.NintendoDSRom) -> dict[int, int]:
    """Return {move_id: bit_index (0..100)} for BB2's a/0/1/6 TM01-TM92 + HM01-HM06 + TM93-TM95 bitfield (bytes 40..52)."""
    a9 = bytes(rom.arm9)
    sig = struct.pack('<6H', 468, 337, 473, 347, 46, 92)
    off = a9.find(sig)
    assert off >= 0, 'Could not locate BW2 TM01-TM95 move table in ARM9!'
    tm_moves = struct.unpack_from('<101H', a9, off)
    return {mid: idx for idx, mid in enumerate(tm_moves)}


def patch_tm_compat(raw: bytes, add_tms: list[str], tm_bit_by_move: dict[int, int], lut: BB2Lookup) -> bytes:
    """Enable TM01-TM95 / HM01-HM06 compatibility bits in a Gen 5 a/0/1/6 personal entry (bytes 40..52)."""
    buf = bytearray(raw)
    assert len(buf) >= 53, f'Personal record too short for TM bitfield: {len(buf)}'
    for mname in add_tms:
        mid = lut.move_id(mname)
        assert mid in tm_bit_by_move, f'Move {mname!r} (id={mid}) is not in BB2 TM01-TM95 / HM01-HM06 bitfield'
        bit = tm_bit_by_move[mid]
        buf[40 + (bit >> 3)] |= (1 << (bit & 7))
    return bytes(buf)


TML1_FILE_IDX = 1687          # BB2 v1.1.0 extended TM96-TM199 + HM07 compatibility table (a/0/2/5[1687])
MEGA_TABLE_FILE_IDX = 1017    # BB2 v1.1.0 Mega / G-Max / Ultra evolution table (a/0/6/5[1017])
SCN1_PRIMARY_FILE_IDX = 1016  # BB2 v1.1.0 SCN1 move animation table primary (a/0/6/5[1016])
SCN1_SECONDARY_FILE_IDX = 1018


def build_ext_tm_entries(rom: ndspy.rom.NintendoDSRom) -> list[tuple[int, int, int, int]]:
    """Return ordered list of (item_id, move_id, tm_num, tml_index) for BB2 v1.1.0 + Definitive v1.1.0.5
    extended TMs (TM96-TM199 + HM07, 105 entries in DEF_AL13_TMTBL or 100 in clean v1.1.0 AL[4])."""
    a9 = bytes(rom.arm9)
    ext_sig = struct.pack('<8H', 1024, 581, 96, 101, 1025, 264, 97, 102)
    ext_pos = a9.rfind(ext_sig)
    assert ext_pos != -1, 'Could not locate BB2 v1.1.0 extended TM table in ARM9'
    entries: list[tuple[int, int, int, int]] = []
    off = ext_pos
    while off + 8 <= len(a9):
        iid, mid, tm_num, tml_idx = struct.unpack_from('<HHHH', a9, off)
        if iid == 0 or mid == 0 or tml_idx < 101 or tml_idx > 254:
            break
        entries.append((iid, mid, tm_num, tml_idx))
        off += 8
    return entries


def build_ext_tm_bit_map(rom: ndspy.rom.NintendoDSRom) -> dict[int, int]:
    """Return {move_id: tml_index (101..254)} for BB2 v1.1.0 extended TM96-TM199 + HM07 (TML1 in a/0/2/5[1687])."""
    return {mid: tml_idx for _iid, mid, _tm_num, tml_idx in build_ext_tm_entries(rom)}


def read_tml1_compat(tml_raw: bytes, data_id: int, ext_tm_by_move: dict[int, int]) -> set[int]:
    """Return set of extended TM move IDs compatible with `data_id` inside a/0/2/5[1687] (TML1)."""
    if len(tml_raw) < 8 or tml_raw[:4] != b'TML1':
        return set()
    entries, stride = struct.unpack_from('<HH', tml_raw, 4)
    if data_id >= entries or stride == 0:
        return set()
    out: set[int] = set()
    for mid, tml_idx in ext_tm_by_move.items():
        off = 8 + (tml_idx - 101) * stride + (data_id >> 3)
        if off < len(tml_raw) and ((tml_raw[off] >> (data_id & 7)) & 1):
            out.add(mid)
    return out


def patch_tml1_compat(
    tml_buf: bytearray,
    data_id: int,
    add_tms: list[str],
    ext_tm_by_move: dict[int, int],
    lut: BB2Lookup,
) -> int:
    """Set extended TM96-TM125 / HM07 compatibility bits for `data_id` inside TML1 buffer in place."""
    assert len(tml_buf) >= 8 and bytes(tml_buf[:4]) == b'TML1', 'Invalid TML1 header'
    entries, stride = struct.unpack_from('<HH', tml_buf, 4)
    assert 0 <= data_id < entries, f'data_id {data_id} out of TML1 range ({entries})'
    granted = 0
    for mname in add_tms:
        mid = lut.move_id(mname)
        assert mid in ext_tm_by_move, f'Move {mname!r} (id={mid}) is not in BB2 extended TML1 table'
        tml_idx = ext_tm_by_move[mid]
        off = 8 + (tml_idx - 101) * stride + (data_id >> 3)
        assert off < len(tml_buf), f'TML1 offset {off} out of bounds ({len(tml_buf)})'
        tml_buf[off] |= (1 << (data_id & 7))
        granted += 1
    return granted


MAX_LEARNSET_MOVES = 25  # ARM9 PML_PokemonCalcLevelUpMoves/LevelUp & AL[4] Move Relearner allocate 0x68 (26 * 4 B incl. 0xFFFF terminator)

# Early attacks stay while they are still the current button. They become
# droppable only after a stronger same-type attack is already available.
_LEARNSET_EARLY_ATTACK_MOVES = {
    'tackle', 'scratch', 'pound', 'peck', 'absorb', 'ember', 'watergun',
    'vinewhip', 'gust', 'thundershock', 'powdersnow', 'confusion', 'lick',
    'astonish', 'poisonsting', 'smog', 'acid', 'mudslap', 'mudshot', 'rockthrow',
}

# Tier 0 filler moves dropped first if a learnset exceeds 25 moves.
# Early attacks are not filler by default: early levels matter more, and a later
# replacement does not erase the job those moves had before it was learned.
# Distinct combo payoffs (Rollout, Ice Ball, Spit Up) and utility moves kept by
# Law 6c (False Swipe, Rest, Endeavor, Fury Cutter, Wring Out) stay out of Tier 0.
_LEARNSET_FILLER_MOVES = {
    'growl', 'tailwhip', 'leer', 'splash', 'playnice', 'holdhands',
    'watersport', 'mudsport', 'foresight', 'odorsleuth', 'miracleeye', 'bide', 'flash',
    'sandattack', 'smokescreen', 'harden', 'withdraw', 'defensecurl', 'sharpen',
    'meditate', 'focusenergy', 'laserfocus', 'mindreader', 'lockon', 'scaryface',
    'screech', 'metalsound', 'faketears', 'tickle', 'captivate', 'sweetscent',
    'stringshot', 'cottonspore', 'spite', 'grudge', 'swagger', 'flatter', 'supersonic',
    'confuseray', 'sing', 'grasswhistle', 'attract', 'block', 'meanlook', 'spiderweb',
    'stockpile', 'swallow', 'snatch', 'imprison', 'powerswap', 'guardswap',
    'heartswap', 'psychup', 'naturalgift', 'rototiller', 'magneticflux', 'flowerguard',
    'refresh', 'luckychant', 'mist', 'bestow', 'recycle', 'disable', 'torment',
    'gastroacid', 'worryseed', 'entrainment', 'roleplay', 'skillswap',
    'gravity', 'afteryou', 'quash',
    'sleeptalk', 'substitute',
    'sonicboom', 'dragonrage',
    'wrap', 'bind', 'clamp', 'constrict', 'firespin',
    'whirlpool', 'sandtomb', 'doubleslap', 'cometpunch', 'furyattack', 'furyswipes',
    'spikecannon', 'barrage', 'armthrust', 'twineedle', 'pinmissile',
    'charm', 'featherdance', 'nobleroar',
    'poisonpowder', 'safeguard',
}

# Tier 4 protected tactical/setup/hazard/recovery/pivot/priority moves (never dropped over filler/weak moves)
_LEARNSET_PROTECTED_MOVES = {
    'swordsdance', 'nastyplot', 'dragondance', 'quiverdance', 'shellsmash', 'shiftgear',
    'victorydance', 'coil', 'bulkup', 'calmmind', 'curse', 'bellydrum', 'agility',
    'rockpolish', 'autotomize', 'irondefense', 'cottonguard', 'acidarmor', 'amnesia',
    'tailglow', 'growth', 'workup', 'honeclaws', 'geomancy', 'clangoroussoul', 'noretreat',
    'tidyup', 'filletaway', 'stealthrock', 'spikes', 'toxicspikes', 'stickyweb',
    'rapidspin', 'defog', 'mortalspin', 'courtchange', 'encore', 'taunt', 'trick',
    'switcheroo', 'roar', 'whirlwind', 'dragontail', 'circlethrow', 'haze', 'clearsmog',
    'destinybond', 'perishsong', 'healingwish', 'lunardance', 'memento', 'partingshot',
    'batonpass', 'lightscreen', 'reflect', 'auroraveil', 'trickroom', 'tailwind',
    'raindance', 'sunnyday', 'sandstorm', 'hail', 'snowscape', 'electricterrain',
    'grassyterrain', 'mistyterrain', 'psychicterrain', 'willowisp', 'thunderwave',
    'glare', 'toxic', 'spore', 'sleeppowder', 'hypnosis', 'yawn', 'darkvoid', 'lovelykiss',
    'leechseed', 'roost', 'recover', 'softboiled', 'milkdrink', 'slackoff', 'moonlight',
    'morningsun', 'synthesis', 'wish', 'shoreup', 'strengthsap', 'painsplit',
    'aromatherapy', 'healbell', 'fakeout', 'suckerpunch', 'firstimpression', 'extremespeed',
    'aquajet', 'machpunch', 'bulletpunch', 'iceshard', 'shadowsneak', 'vacuumwave',
    'accelerock', 'jetpunch', 'grassyglide', 'pursuit', 'uturn', 'voltswitch', 'flipturn',
    'knockoff', 'superfang', 'seismictoss', 'drainingkiss', 'gyroball', 'bodypress',
    'foulplay', 'mirrorcoat', 'counter', 'crushgrip', 'simplebeam', 'barrier', 'quickattack',
}


def patch_learnset_detailed(
    raw: bytes,
    add_moves: list[dict],
    lut: BB2Lookup,
    n021: ndspy.narc.NARC | None = None,
    mon_types: tuple[int, int] | None = None,
    remove_moves: list[str] | None = None,
    mon_kit: dict | None = None,
) -> tuple[bytes, list[tuple[int, int]]]:
    """Merge (level, move) additions into a Gen 5 a/0/1/8 learnset, keeping sorted order,
    <= 25 moves (104 B cap), & 0xFFFF terminator. Returns (patched_bytes, trimmed_pairs).
    """
    # Deduplicate any duplicate move IDs already present in base a/0/1/8 (keep earliest level)
    by_mid: dict[int, int] = {}
    for off in range(0, len(raw) - 3, 4):
        mid, lv = struct.unpack_from('<HH', raw, off)
        if mid == 0xFFFF and lv == 0xFFFF:
            break
        if mid > 0:
            if mid not in by_mid or lv < by_mid[mid]:
                by_mid[mid] = lv

    if remove_moves:
        for mname in remove_moves:
            by_mid.pop(lut.move_id(mname), None)

    added_mids: set[int] = set()
    for entry in add_moves:
        lv = int(entry['level'])
        mid = lut.move_id(entry['move'])
        assert 0 <= lv <= 100
        added_mids.add(mid)
        if entry.get('replace_level') or mid not in by_mid or lv < by_mid[mid]:
            by_mid[mid] = lv

    pairs: list[tuple[int, int]] = [(lv, mid) for mid, lv in by_mid.items()]
    trimmed: list[tuple[int, int]] = []

    if len(pairs) > MAX_LEARNSET_MOVES:
        def _move_stats(move_id: int) -> tuple[int, int, int, int]:
            if n021 is None or not (0 <= move_id < len(n021.files)) or len(n021.files[move_id]) < 7:
                return (-1, 0, 0, 0)
            raw_mv = n021.files[move_id]
            return (raw_mv[0], raw_mv[2], raw_mv[3], struct.unpack_from('<b', raw_mv, 6)[0])

        def _stronger_same_type_already(lv: int, mid: int, m_type: int, bp: int) -> bool:
            if n021 is None or m_type < 0 or bp <= 0:
                return False
            for olv, omid in pairs:
                if omid == mid or olv > lv:
                    continue
                ot, oc, obp, _op = _move_stats(omid)
                if oc != 0 and ot == m_type and obp >= bp + 15:
                    return True
            return False

        def _other_stab_damage_already(lv: int, mid: int) -> bool:
            if mon_types is None or n021 is None:
                return False
            for olv, omid in pairs:
                if omid == mid or olv > lv:
                    continue
                ot, oc, obp, _op = _move_stats(omid)
                if oc != 0 and obp > 0 and ot in mon_types:
                    return True
            return False

        preview = bytearray()
        for lv, mid in sorted(pairs):
            preview.extend(struct.pack('<HH', mid, lv))
        preview.extend(struct.pack('<HH', 0xFFFF, 0xFFFF))
        redundant_mids = set()
        if n021 is not None:
            redundant_mids = {
                lut.move_id(hit['move'])
                for hit in find_redundant_levelup_moves(bytes(preview), n021, lut, kit=mon_kit)
            }
        learnset_keys = {
            norm_key(lut.move_names[mid])
            for _lv, mid in pairs
            if 0 <= mid < len(lut.move_names) and lut.move_names[mid]
        }
        kit_for_rank = None
        if mon_kit:
            kit_for_rank = dict(mon_kit)
            kit_for_rank['learnset_keys'] = set(mon_kit.get('learnset_keys') or ()) | learnset_keys
            if kit_for_rank.get('alt_kits'):
                kit_for_rank['alt_kits'] = [
                    {**alt, 'learnset_keys': set(alt.get('learnset_keys') or ()) | learnset_keys}
                    for alt in mon_kit.get('alt_kits') or []
                ]

        # Hidden-partner payoffs stay paired with their enablers only when the payoff itself survives trim.
        kept_combo_payoffs = {
            norm_key(lut.move_names[mid])
            for lv, mid in pairs
            if 0 <= mid < len(lut.move_names) and lut.move_names[mid]
            and norm_key(lut.move_names[mid]) in ('rollout', 'iceball', 'spitup', 'swallow')
            and (
                mid in added_mids
                or lv <= 15
                or (mon_types is not None and _move_stats(mid)[0] in mon_types)
            )
        }

        def _drop_rank(item: tuple[int, int]) -> tuple[int, int, int, int]:
            lv, mid = item
            # Later levels drop before earlier ones: early levels matter more.
            later_first = -lv
            if mid in added_mids:
                return (7, 1, 999, later_first)
            mname = lut.move_names[mid] if 0 <= mid < len(lut.move_names) else ''
            nk = norm_key(mname)
            m_type, cat, bp, prio = _move_stats(mid)
            is_stab = 1 if (mon_types is not None and m_type in mon_types) else 0
            desc = None
            if n021 is not None and kit_for_rank is not None and 0 <= mid < len(n021.files):
                desc = describe_levelup_move(bytes(n021.files[mid]), mid, mname)
                if any(
                    ('stab',) in rl_applied['features']
                    for rl_applied in (
                        apply_law8z_kit(desc, scen_kit) for scen_kit in law8z_scenario_kits(kit_for_rank)
                    )
                ):
                    is_stab = 1
            replaced = _stronger_same_type_already(lv, mid, m_type, bp)
            damaging = cat != 0 and bp > 0
            synergy = (
                desc is not None
                and mid not in redundant_mids
                and law8z_move_has_synergy_or_mega_job(desc, kit_for_rank)
            )
            if is_stab and damaging and nk not in _LAW8Z_OHKO_MOVES and not _other_stab_damage_already(lv, mid):
                return (6, 1, bp, later_first)
            if nk in _LEARNSET_PROTECTED_MOVES or prio > 0:
                return (5, is_stab, bp if bp else 100, lv)
            if mid in redundant_mids or (lv > 15 and nk in _LEARNSET_EARLY_ATTACK_MOVES and replaced):
                return (0, is_stab, bp, later_first)
            # Keep active hidden-partner combos when the payoff survives; otherwise rank right beside Rollout/Ice Ball (above tier-0 filler).
            if nk == 'defensecurl':
                if {'rollout', 'iceball'} & kept_combo_payoffs:
                    return (5, is_stab, 100, lv)
                if {'rollout', 'iceball'} & learnset_keys:
                    return (1, is_stab, 35, later_first)
                return (0, is_stab, bp, later_first)
            if nk in ('stockpile', 'swallow') and ({'spitup', 'swallow'} & kept_combo_payoffs):
                return (5, is_stab, 100, lv)
            if nk in _LEARNSET_FILLER_MOVES:
                return (0, is_stab, bp, later_first)
            if nk == 'falseswipe':
                return (1, is_stab, 40, later_first)
            if nk in _LAW8Z_OHKO_MOVES:
                return (1, is_stab, bp if bp else 1, later_first)
            if (
                nk in _LAW8Z_UNIQUE_JOBS or nk in _LAW8Z_DISTINCT_JOBS
                or nk in _LAW8Z_RESTRICTED_FUNCTION or nk in _LAW8Z_VARIABLE_BP
                or nk in _LAW8Z_SELF_DROP or nk in _LAW8Z_FIELD_MOVES
            ):
                return (5, is_stab, bp if bp else 100, lv)
            # Early moves, strong STAB, and ability/Mega synergy jobs stay ahead of generic coverage,
            # ordered by effective BP (1.5x STAB * 1.5x ability/Mega synergy).
            if (lv <= 15 and mid not in redundant_mids) or synergy or (is_stab and damaging and bp >= 70):
                eff_bp = ((bp if bp else 80) * (3 if is_stab else 2) * (3 if synergy else 2)) // 4
                return (4, 1 if (synergy and (is_stab or lv <= 15)) else 0, eff_bp, lv)
            if bp > 0 and bp <= 60 and not is_stab:
                return (1, 0, bp, later_first)
            if bp > 0 and bp <= 55 and is_stab and replaced:
                return (2, 1, bp, lv)
            # Keep stronger later upgrades; drop weaker generic moves first.
            return (3, is_stab, bp, lv)

        def _must_keep(item: tuple[int, int]) -> bool:
            lv, mid = item
            if mid in added_mids:
                return True
            mname = lut.move_names[mid] if 0 <= mid < len(lut.move_names) else ''
            nk = norm_key(mname)
            _m_type, cat, bp, prio = _move_stats(mid)
            if nk in _LEARNSET_PROTECTED_MOVES or prio > 0:
                return True
            if nk == 'defensecurl':
                return bool({'rollout', 'iceball'} & kept_combo_payoffs)
            if nk in _LEARNSET_FILLER_MOVES or nk in _LAW8Z_OHKO_MOVES or nk == 'falseswipe':
                return False
            if mid in redundant_mids:
                return False
            if lv <= 15:
                return True
            if n021 is None or kit_for_rank is None or not (0 <= mid < len(n021.files)):
                return False
            desc = describe_levelup_move(bytes(n021.files[mid]), mid, mname)
            if cat != 0 and bp > 0 and law8z_move_has_synergy_or_mega_job(desc, kit_for_rank):
                return True
            applied = [
                apply_law8z_kit(desc, scen_kit) for scen_kit in law8z_scenario_kits(kit_for_rank)
            ]
            if cat != 0 and bp > 0 and any(('stab',) in row['features'] for row in applied):
                return True
            return False

        drop_order = sorted(range(len(pairs)), key=lambda idx: _drop_rank(pairs[idx]))
        to_drop = set(drop_order[: len(pairs) - MAX_LEARNSET_MOVES])
        # If cap-trim hit a Strong Jaw, Mega, or early job, swap in a generic keep.
        changed = True
        while changed:
            changed = False
            victims = [idx for idx in to_drop if _must_keep(pairs[idx])]
            if not victims:
                break
            victims.sort(key=lambda idx: _drop_rank(pairs[idx]), reverse=True)
            donors = [
                idx for idx in range(len(pairs))
                if idx not in to_drop and pairs[idx][1] not in added_mids and not _must_keep(pairs[idx])
            ]
            if not donors:
                break
            donors.sort(key=lambda idx: _drop_rank(pairs[idx]))
            to_drop.remove(victims[0])
            to_drop.add(donors[0])
            changed = True
        trimmed = [p for idx, p in enumerate(pairs) if idx in to_drop]
        pairs = [p for idx, p in enumerate(pairs) if idx not in to_drop]

    pairs.sort(key=lambda x: (x[0], x[1]))
    out = bytearray()
    for lv, mid in pairs:
        out.extend(struct.pack('<HH', mid, lv))
    out.extend(struct.pack('<HH', 0xFFFF, 0xFFFF))
    assert len(out) <= (MAX_LEARNSET_MOVES + 1) * 4, f'Learnset overflow: {len(out)} B > 104 B!'
    return bytes(out), trimmed


def patch_learnset(
    raw: bytes,
    add_moves: list[dict],
    lut: BB2Lookup,
    n021: ndspy.narc.NARC | None = None,
    mon_types: tuple[int, int] | None = None,
    remove_moves: list[str] | None = None,
    mon_kit: dict | None = None,
) -> bytes:
    """Merge (level, move) additions into a Gen 5 a/0/1/8 learnset, keeping sorted order, <= 25 moves (104 B cap), & 0xFFFF terminator."""
    out, _ = patch_learnset_detailed(
        raw, add_moves, lut, n021=n021, mon_types=mon_types, remove_moves=remove_moves, mon_kit=mon_kit
    )
    return out


def dedupe_learnset_bytes(raw: bytes, lut: BB2Lookup) -> bytes:
    """Remove duplicate move IDs from a compiled a/0/1/8 learnset (keep earliest level; Sketch exempt)
    and compress dead Lv 76-100 endgame moves into Lv 73-75 so every move is reachable before Red."""
    sketch_id = lut.move_id('Sketch')
    seen: set[int] = set()
    kept: list[tuple[int, int]] = []
    changed = False
    for off in range(0, len(raw) - 3, 4):
        mid, lv = struct.unpack_from('<HH', raw, off)
        if mid == 0xFFFF and lv == 0xFFFF:
            break
        if mid <= 0:
            changed = True
            continue
        if mid != sketch_id and mid in seen:
            changed = True
            continue
        if lv > 75:
            lv = 73 + ((lv - 76) * 2) // 24
            changed = True
        seen.add(mid)
        kept.append((lv, mid))
    if not changed:
        return raw
    kept.sort(key=lambda x: (x[0], x[1]))
    out = bytearray()
    for lv, mid in kept[:MAX_LEARNSET_MOVES]:
        out.extend(struct.pack('<HH', mid, lv))
    out.extend(struct.pack('<HH', 0xFFFF, 0xFFFF))
    return bytes(out)


# Law 6c: compiled a/0/1/8 level-up purpose. TM/egg/tutor pools are out of scope.
_LAW8Z_FIELD_MOVES = {
    'cut', 'fly', 'surf', 'strength', 'rocksmash', 'waterfall', 'dive', 'rockclimb',
}
# Status jobs that look identical in the 36-byte table still differ by type,
# sound/powder immunities, or named weather/terrain/protect variants.
_LAW8Z_STATUS_CLONE_GROUPS = (
    frozenset({'leer', 'tailwhip'}),
    frozenset({'acidarmor', 'barrier', 'shelter'}),
    frozenset({'protect', 'detect'}),
    frozenset({'lockon', 'mindreader'}),
    frozenset({'laserfocus', 'focusenergy'}),
    frozenset({'morningsun', 'moonlight', 'synthesis'}),
    frozenset({'recover', 'slackoff', 'softboiled', 'milkdrink', 'healorder'}),
    frozenset({'harden', 'withdraw', 'defensecurl'}),
)
# Strict status upgrades: (weaker_key, stronger_keys) where the stronger move strictly
# dominates the weaker move when already available (same role, better accuracy/effect/safety).
_LAW8Z_STRICT_STATUS_UPGRADES = {
    'sing': frozenset({'lovelykiss', 'sleeppowder', 'spore', 'darkvoid'}),
    'grasswhistle': frozenset({'sleeppowder', 'spore', 'lovelykiss', 'darkvoid'}),
    'rockpolish': frozenset({'autotomize'}),
    'synthesis': frozenset({'recover', 'slackoff', 'softboiled', 'milkdrink', 'healorder'}),
    'moonlight': frozenset({'recover', 'slackoff', 'softboiled', 'milkdrink', 'healorder'}),
    'morningsun': frozenset({'recover', 'slackoff', 'softboiled', 'milkdrink', 'healorder'}),
}
# Named mechanics whose job is not "same attack, bigger number".
_LAW8Z_DISTINCT_JOBS = {
    'rapidspin', 'mortalspin', 'fellstinger', 'pollenpuff', 'icespinner',
    'sparklyswirl', 'grassyglide', 'risingvoltage', 'expandingforce',
    'mistyterrain', 'grassyterrain', 'electerrain', 'psychicterrain',
    'hail', 'snowscape', 'sandstorm', 'raindance', 'sunnyday',
    'protect', 'detect', 'kingsshield', 'spikyshield', 'banefulbunker',
    'obstruct', 'silktrap', 'burningbulwark',
    'recover', 'lifedew', 'softboiled', 'milkdrink', 'slackoff',
    'roost', 'synthesis', 'moonlight', 'morningsun', 'shoreup', 'strengthsap',
    'healorder', 'rest',
    'reflect', 'lightscreen', 'auroraveil',
    'clangoroussoul', 'bellydrum', 'filletaway', 'noretreat',
    'memento', 'partingshot', 'uturn', 'voltswitch', 'flipturn', 'chillyreception',
    'batonpass', 'teleport',
    'grasswhistle', 'sleeppowder', 'spore', 'sing', 'lovelykiss', 'hypnosis',
    'yawn', 'darkvoid',
    'psyshock', 'psystrike', 'secretsword', 'sacredsword', 'chipaway',
    'darkestlariat', 'brickbreak', 'psychicfangs', 'feint',
    'circlethrow', 'dragontail', 'multiattack',
    'rage', 'furycutter', 'rollout', 'iceball', 'echoedvoice',
    'storedpower', 'powertrip', 'punishment', 'trumpcard', 'wringout',
    'crushgrip',
    'payday', 'covet', 'thief', 'pluck', 'bugbite', 'incinerate',
    'barbbarrage', 'gust', 'twister', 'skyuppercut', 'smackdown', 'thousandarrows',
    'flameburst', 'sparklingaria',
    'freezedry', 'flyingpress', 'synchronoise',
}
# Hard-to-setup or kit-untriggered conditional bonus attacks.
# When the kit cannot set up the bonus (or it is fail-gated), a comparable
# always-on attack makes the conditional bonus a TM/tutor option rather than a
# main-learnset overlap.
_LAW8Z_CONDITIONAL_BONUS_RULES = {
    'temperflare': 'fail',
    'stompingtantrum': 'fail',
    'wakeupslap': 'sleep',
    'dreameater': 'sleep',
    'venoshock': 'poison',
    'barbbarrage': 'poison',
    'steelroller': 'terrain',
}
_LAW8Z_HARD_SETUP_BONUS = frozenset(_LAW8Z_CONDITIONAL_BONUS_RULES)
_LAW8Z_SELF_BOOST_SCRIPTS = {20, 39, 138, 139, 140}
LAW8Z_PUNCH_MOVES = frozenset({
    'firepunch', 'icepunch', 'thunderpunch', 'drainpunch', 'machpunch', 'bulletpunch',
    'shadowpunch', 'focuspunch', 'dynamicpunch', 'poweruppunch', 'hammerarm', 'icehammer',
    'skyuppercut', 'dizzypunch', 'megapunch', 'cometpunch', 'plasmafists', 'wickedblow',
    'surgingstrikes', 'jetpunch', 'ragefist', 'headlongrush', 'doubleironbash', 'meteormash',
})
LAW8Z_BITE_MOVES = frozenset({
    'bite', 'crunch', 'firefang', 'icefang', 'thunderfang', 'poisonfang', 'psychicfangs',
    'hyperfang', 'jawlock', 'fishiousrend', 'aquafang',
})
LAW8Z_SLICE_MOVES = frozenset({
    'aircutter', 'airslash', 'aquacutter', 'behemothblade', 'bitterblade', 'ceaselessedge',
    'crosspoison', 'cut', 'furycutter', 'kowtowcleave', 'leafblade', 'nightslash',
    'populationbomb', 'psychocut', 'razorshell', 'razorleaf', 'sacredsword', 'secretsword',
    'slash', 'solarblade', 'stoneaxe', 'xscissor',
})
LAW8Z_PULSE_MOVES = frozenset({
    'aurasphere', 'darkpulse', 'dragonpulse', 'healpulse', 'originpulse', 'terrainpulse',
    'waterpulse',
})
_LAW8Z_PUNCH_MOVES = LAW8Z_PUNCH_MOVES
_LAW8Z_BITE_MOVES = LAW8Z_BITE_MOVES
_LAW8Z_SLICE_MOVES = LAW8Z_SLICE_MOVES
_LAW8Z_PULSE_MOVES = LAW8Z_PULSE_MOVES
_LAW8Z_ATE_ABILITIES = {
    'pixilate': 17, 'aerilate': 2, 'refrigerate': 14, 'galvanize': 12, 'dragonize': 15,
}
# Type-wide boosts. Both similar same-type moves usually share the tag; the job
# still marks the kit so cap-trim can keep boosted STAB while coverage drops.
_LAW8Z_TYPE_BOOST_ABILITIES = {
    'overgrow': (11,), 'blaze': (9,), 'flashfire': (9,), 'firemane': (9,),
    'moltencore': (9, 4), 'torrent': (10,), 'swarm': (6,), 'steelyspirit': (8,),
    'darkaura': (16,), 'fairyaura': (17,), 'waterbubble': (10,), 'steelworker': (8,),
    'transistor': (12,), 'dragonsmaw': (15,), 'rockypayload': (5,),
}
_LAW8Z_DANCE_MOVES = {
    'swordsdance', 'dragondance', 'quiverdance', 'featherdance', 'petaldance',
    'teeterdance', 'fierydance', 'revelationdance', 'lunardance', 'clangoroussoul',
    'victorydance', 'aquastep',
}
_LAW8Z_SLEEP_MOVES = {'snore', 'sleeptalk', 'facade', 'rest', 'dreameater'}
_LAW8Z_SLEEP_INDUCERS = {
    'spore', 'sleeppowder', 'hypnosis', 'lovelykiss', 'sing', 'grasswhistle', 'yawn', 'darkvoid',
}
_LAW8Z_POISON_INDUCING_STATUS = {'toxic', 'poisonpowder', 'poisongas'}
_LAW8Z_CONTACT_PIERCE_ABILITIES = {
    'unseenfist', 'piercingdrill', 'oneblow', 'rapidflow',
}
_LAW8Z_CONTACT_SYNERGY_ABILITIES = _LAW8Z_CONTACT_PIERCE_ABILITIES | {
    'toughclaws', 'poisontouch', 'stunshock',
}
_LAW8Z_WIND_MOVES = {
    'gust', 'twister', 'heatwave', 'hurricane', 'aircutter', 'airslash', 'icywind',
    'tailwind', 'bleakwindstorm', 'sandsearstorm', 'wildboltstorm', 'springtidestorm',
    'petalblizzard', 'fairywind', 'silverwind', 'ominouswind', 'whirlwind', 'razorwind',
    'aeroblast',
}
_LAW8Z_BLANKET_MOVE_ABILITIES = {
    'quickdraw', 'download', 'supremeoverlord', 'protosynthesis', 'quarkdrive',
    'flowergift', 'trace',
}
_LAW8Z_UNIQUE_JOBS = {
    'temperflare', 'stompingtantrum', 'highhorsepower', 'throatchop', 'glaiverush',
    'sparklingaria', 'multiattack', 'firstimpression', 'upperhand', 'fakeout',
    'falseswipe', 'rapidspin', 'mortalspin', 'bodypress', 'foulplay',
    'seismictoss', 'nightshade', 'superfang', 'endeavor', 'counter', 'mirrorcoat',
    'metalburst', 'comeuppance', 'bide', 'payback', 'assurance', 'avalanche', 'revenge',
    'retaliate', 'facade', 'acrobatics', 'hex', 'venoshock', 'brine', 'wakeupslap',
    'knockoff', 'poltergeist', 'pursuit', 'uturn', 'voltswitch', 'flipturn',
    'partingshot', 'chillyreception', 'batonpass', 'teleport',
    'waterspout', 'eruption', 'dragonenergy', 'flail', 'reversal', 'lowkick',
    'grassknot', 'heatcrash', 'heavyslam', 'gyroball', 'electroball', 'punishment',
    'crushgrip', 'wringout', 'trumpcard', 'return', 'frustration', 'hiddenpower',
    'weatherball', 'terrainpulse', 'aurorabeam', 'freezedry', 'flyingpress',
    'thousandarrows', 'thousandwaves', 'landswrath', 'originpulse', 'precipiceblades',
    'photongeyser', 'sunsteelstrike', 'moongeistbeam',
    'clangingscales', 'spectralthief',
    'boltbeak', 'fishiousrend', 'boltstrike', 'blueflare', 'freezeshock', 'iceburn',
    'fusionbolt', 'fusionflare', 'vcreate', 'dragonascent', 'secretsword',
    'relicsong', 'technoblast', 'judgment', 'seedflare', 'darkvoid', 'spacialrend',
    'roaroftime', 'shadowforce', 'hyperspacefury', 'hyperspacehole', 'lightofruin',
    'oblivionwing', 'diamondstorm', 'steameruption', 'mindblown', 'chloroblast',
    'burnup', 'doubleshock', 'gigatonhammer', 'bloodmoon', 'lastrespects', 'ragefist',
    'collisioncourse', 'electrodrift', 'flowertrick', 'snipeshot', 'surgingstrikes',
    'wickedblow', 'thunderclap', 'saltcure', 'psyblade', 'hydrosteam',
    'hyperdrill', 'mightycleave', 'syrupbomb', 'terastarstorm', 'ficklebeam',
    'psychicnoise', 'alluringvoice', 'matchagotcha', 'torchsong', 'aquastep',
    'tripledive', 'populationbomb', 'kowtowcleave', 'ruination',
    'tachyoncutter', 'hardpress',
}
# Fail-gated, first-turn, self-KO, charge/recharge, lock-in, or crash moves cannot
# obsolete a similar always-usable attack.
_LAW8Z_RESTRICTED_FUNCTION = {
    'fakeout', 'firstimpression', 'suckerpunch', 'thunderclap', 'upperhand',
    'lastresort', 'falseswipe', 'selfdestruct', 'explosion',
    'finalgambit', 'memento', 'healingwish', 'lunardance',
    'focuspunch', 'shelltrap', 'beakblast', 'belch', 'dreameater',
    'synchronoise', 'steelroller', 'endeavor', 'counter', 'mirrorcoat',
    'metalburst', 'comeuppance', 'bide', 'spitup', 'present', 'fling',
    'naturalgift', 'beatup', 'pursuit', 'futuresight', 'doomdesire',
    'skullbash', 'solarbeam', 'solarblade', 'skyattack', 'fly', 'dig', 'dive',
    'bounce', 'phantomforce', 'shadowforce', 'freezeshock', 'iceburn',
    'geomancy', 'meteorbeam', 'electroshot', 'razorwind', 'skydrop',
    'hyperbeam', 'gigaimpact', 'rockwrecker', 'blastburn', 'hydrocannon',
    'frenzyplant', 'prismaticlaser', 'eternabeam', 'roaroftime', 'outrage',
    'petaldance', 'thrash', 'ragingfury', 'uproar', 'jumpkick', 'hijumpkick',
    'axekick', 'supercellslam', 'glaiverush', 'gigatonhammer', 'bloodmoon',
    'burnup', 'doubleshock',
}
_LAW8Z_CHARGE_MOVES = {
    'solarbeam', 'solarblade', 'skyattack', 'skullbash', 'razorwind', 'meteorbeam',
    'electroshot', 'geomancy', 'freezeshock', 'iceburn', 'fly', 'dig', 'dive',
    'bounce', 'phantomforce', 'shadowforce', 'skydrop',
}
_LAW8Z_RECHARGE_OR_TWOTURN = _LAW8Z_CHARGE_MOVES | {
    'hyperbeam', 'gigaimpact', 'rockwrecker', 'blastburn', 'hydrocannon',
    'frenzyplant', 'prismaticlaser', 'eternabeam', 'roaroftime',
}
_LAW8Z_CRASH = {'jumpkick', 'hijumpkick', 'axekick', 'supercellslam'}
_LAW8Z_SELF_DROP = {
    'hammerarm', 'icehammer', 'spinout', 'closecombat', 'superpower',
    'dragonascent', 'vcreate', 'overheat', 'dracometeor', 'leafstorm',
    'psychoboost', 'fleurcannon', 'clangingscales',
    'hyperspacefury', 'armorcannon', 'makeitrain', 'headlongrush',
}
# BB2 encodes these self-drops with a foe target byte; the script is the tell.
_LAW8Z_SELF_DROP_SCRIPTS = {78, 182, 204, 218, 229}
_LAW8Z_VARIABLE_BP = {
    'lowkick', 'grassknot', 'heatcrash', 'heavyslam', 'gyroball', 'electroball',
    'flail', 'reversal', 'waterspout', 'eruption', 'dragonenergy', 'wringout',
    'crushgrip', 'punishment', 'trumpcard', 'return', 'frustration', 'hiddenpower',
    'magnitude', 'present', 'beatup', 'spitup', 'naturalgift', 'fling', 'endeavor',
    'seismictoss', 'nightshade', 'superfang', 'psywave', 'counter', 'mirrorcoat',
    'metalburst', 'bide', 'finalgambit',
}


def _law8z_acc_rank(acc: int) -> int:
    return 101 if acc >= 101 else int(acc)


def parse_levelup_learnset(raw: bytes) -> list[tuple[int, int]]:
    pairs: list[tuple[int, int]] = []
    for off in range(0, len(raw) - 3, 4):
        mid, lv = struct.unpack_from('<HH', raw, off)
        if mid == 0xFFFF and lv == 0xFFFF:
            break
        if mid:
            pairs.append((lv, mid))
    return pairs


def describe_levelup_move(raw: bytes, mid: int, name: str) -> dict:
    drain = struct.unpack_from('<b', raw, 18)[0] if len(raw) > 18 else 0
    stats = []
    if len(raw) >= 28:
        st_chance = raw[27]
        for i in range(3):
            stat_id = raw[21 + i]
            stg = struct.unpack_from('<b', raw, 24 + i)[0]
            if stat_id and stg:
                stats.append((stat_id, stg, st_chance))
    key = norm_key(name)
    acc = raw[4] if len(raw) > 4 else 0
    bp = raw[3] if len(raw) > 3 else 0
    cat = raw[2] if len(raw) > 2 else 0
    pri = struct.unpack_from('<b', raw, 6)[0] if len(raw) >= 7 else 0
    hits = raw[7] if len(raw) > 7 else 0
    effect = struct.unpack_from('<H', raw, 8)[0] if len(raw) >= 10 else 0
    chance = raw[10] if len(raw) > 10 else 0
    crit = raw[14] if len(raw) > 14 else 0
    flinch = raw[15] if len(raw) > 15 else 0
    script = raw[16] if len(raw) > 16 else 0
    target = raw[20] if len(raw) > 20 else 0
    # Scale Shot's Defense drop and Speed boost live in the battle script, not the 36-byte stat slots.
    if key == 'scaleshot' and not stats:
        stats = [(2, -1, 100), (5, 1, 100)]
    features: set[tuple] = set()
    if pri:
        features.add(('pri', pri))
    if flinch:
        features.add(('flinch', flinch))
    if drain > 0:
        features.add(('drain', drain))
    if effect and (chance or cat != 0):
        features.add(('status', effect, chance))
    elif effect and cat == 0:
        features.add(('status_job', effect))
    if crit:
        features.add(('crit', crit))
    if acc >= 101:
        features.add(('nevermiss',))
    if target in (4, 5, 8, 12):
        features.add(('spread', target))
    if hits not in (0, 1):
        features.add(('multi', hits))
    flags = struct.unpack_from('<I', raw, 32)[0] if len(raw) >= 36 else 0
    sound = bool(flags & (1 << 8))
    contact = bool(flags & 0x01)
    punch = bool(flags & 0x80) or key in LAW8Z_PUNCH_MOVES
    pulse = key in LAW8Z_PULSE_MOVES
    bite = key in LAW8Z_BITE_MOVES
    slicing = key in LAW8Z_SLICE_MOVES
    powder = key in {'sleeppowder', 'stunspore', 'poisonpowder', 'spore', 'cottonspore', 'ragepowder', 'magicpowder'}
    self_drop = (
        key in _LAW8Z_SELF_DROP
        or script in _LAW8Z_SELF_DROP_SCRIPTS
        or (target == 7 and any(stg < 0 and stat_id in (1, 2, 3, 4, 5) for stat_id, stg, _ch in stats))
        or (key == 'scaleshot')
    )
    self_boost = (
        key == 'scaleshot'
        or (
            cat != 0
            and script in _LAW8Z_SELF_BOOST_SCRIPTS
            and any(stg > 0 for _stat_id, stg, _ch in stats)
        )
    )
    # Positive stat effects go into features; self-inflicted drops are tracked as drawbacks.
    self_drop_stats: list[tuple[int, int, int]] = []
    self_boost_stats: list[tuple[int, int, int]] = []
    foe_stat_changes: list[tuple[int, int, int]] = []
    for stat_id, stg, ch in stats:
        if key == 'scaleshot' or (self_drop and stg < 0) or (self_boost and stg > 0) or target == 7:
            who = 'self'
        else:
            who = 'foe'
        if who == 'self' and stg < 0:
            self_drop_stats.append((stat_id, stg, ch))
        else:
            features.add(('stat', stat_id, stg, ch, who))
            if who == 'self' and stg > 0:
                self_boost_stats.append((stat_id, stg, ch))
            elif who == 'foe':
                foe_stat_changes.append((stat_id, stg, ch))
    if sound:
        features.add(('sound',))
    if powder:
        features.add(('powder',))
    if key in _LAW8Z_FIELD_MOVES:
        features.add(('field', key))
    if key in _LAW8Z_UNIQUE_JOBS or key in _LAW8Z_DISTINCT_JOBS:
        features.add(('unique', key))
    if cat == 0 and script not in (0,):
        features.add(('status_script', script, target, tuple(stats)))
    drawbacks: set[str] = set()
    if drain < 0:
        drawbacks.add('recoil')
    if contact and cat != 0:
        drawbacks.add('contact')
    if _law8z_acc_rank(acc) < 100:
        drawbacks.add('inaccurate')
    if pri < 0:
        drawbacks.add('neg_priority')
    if self_drop:
        drawbacks.add('self_drop')
    if key in _LAW8Z_RECHARGE_OR_TWOTURN:
        drawbacks.add('recharge_or_charge')
    if key in _LAW8Z_CRASH:
        drawbacks.add('crash')
    if key in _LAW8Z_RESTRICTED_FUNCTION:
        drawbacks.add('restricted')
    variable = key in _LAW8Z_VARIABLE_BP or (cat in (1, 2) and bp <= 1)
    can_poison = (effect == 5 and (chance > 0 or cat == 0)) or key in _LAW8Z_POISON_INDUCING_STATUS
    can_sleep = (effect in (2, 14) and (chance > 0 or cat == 0)) or key in _LAW8Z_SLEEP_INDUCERS
    return {
        'mid': mid,
        'name': name,
        'key': key,
        'type': raw[0] if raw else 0,
        'cat': cat,
        'bp': bp,
        'acc': acc,
        'pri': pri,
        'hits': hits,
        'target': target,
        'script': script,
        'drain': drain,
        'recoil_pct': -drain if drain < 0 else 0,
        'status_effect': effect,
        'status_chance': chance,
        'flinch': flinch,
        'crit': crit,
        'stats': tuple(stats),
        'self_drop_stats': tuple(self_drop_stats),
        'self_boost_stats': tuple(self_boost_stats),
        'foe_stat_changes': tuple(foe_stat_changes),
        'can_poison': can_poison,
        'can_sleep': can_sleep,
        'features': features,
        'drawbacks': drawbacks,
        'status': cat == 0,
        'variable': variable,
        'restricted': key in _LAW8Z_RESTRICTED_FUNCTION,
        'unique': key in _LAW8Z_UNIQUE_JOBS or key in _LAW8Z_DISTINCT_JOBS,
        'distinct': key in _LAW8Z_DISTINCT_JOBS,
        'field': key in _LAW8Z_FIELD_MOVES,
        'sound': sound,
        'powder': powder,
        'contact': contact,
        'punch': punch,
        'pulse': pulse,
        'bite': bite,
        'slice': slicing,
        'pp': raw[5] if len(raw) > 5 else 0,
        'eff_type': raw[0] if raw else 0,
        'flags': flags,
    }


def law8z_kit_from_personal(pr: dict, lut: BB2Lookup, learnset_keys: set[str] | None = None) -> dict:
    """Species context for Law 6c: types, individual ability slots, and the compiled learnset."""
    abilities: set[str] = set()
    ability_ids: set[int] = set()
    ability_slots: list[tuple[int, str]] = []
    seen_slots: set[tuple[int, str]] = set()
    for aid in (pr.get('ability1'), pr.get('ability2'), pr.get('ability_hidden')):
        if aid and 0 <= int(aid) < len(lut.ability_names) and lut.ability_names[int(aid)]:
            iaid = int(aid)
            akey = norm_key(lut.ability_names[iaid])
            ability_ids.add(iaid)
            abilities.add(akey)
            slot = (iaid, akey)
            if slot not in seen_slots:
                seen_slots.add(slot)
                ability_slots.append(slot)
    return {
        'types': (int(pr.get('type1', 0)), int(pr.get('type2', 0))),
        'abilities': abilities,
        'ability_ids': ability_ids,
        'ability_slots': ability_slots,
        'learnset_keys': set(learnset_keys or ()),
        'atk': int(pr.get('atk', 0)),
        'spa': int(pr.get('spa', 0)),
    }


def law8z_mega_battle_context(
    n016: ndspy.narc.NARC,
    n065: ndspy.narc.NARC,
    lut: BB2Lookup,
    mega_overrides: list[dict] | None = None,
    n016_base: ndspy.narc.NARC | None = None,
) -> tuple[dict[int, list[int]], dict[int, dict]]:
    """Map shared Mega/G-Max/Ultra and in-battle form learnsets to partner kits."""
    recs = parse_mega_table(bytes(n065.files[MEGA_TABLE_FILE_IDX]), lut)
    ovr_by_key = {
        (lut.rom_species(o['species']), int(o['form'])): o
        for o in (mega_overrides or [])
    }
    groups: dict[int, set[int]] = {}
    meta: dict[int, dict] = {}
    seen: set[tuple[int, int]] = set()
    for rec in recs:
        key = (rec['rom_species'], rec['form'])
        if key in seen:
            continue
        seen.add(key)
        try:
            p0 = personal_index_for(n016, rec['rom_species'], 0)
            pf = personal_index_for(n016, rec['rom_species'], rec['form'])
        except Exception:
            continue
        bucket = groups.setdefault(p0, {p0})
        bucket.add(pf)
        groups[pf] = bucket
        ability_id = int(rec['ability_id'] or 0)
        types = None
        ovr = ovr_by_key.get(key, {})
        if 'ability' in ovr:
            ability_id = lut.ability_id(ovr['ability'])
        if 'type1' in ovr:
            types = (lut.type_id(ovr['type1']), lut.type_id(ovr.get('type2', ovr['type1'])))
        elif n016_base is not None:
            # Match sync_mega_forms: propagate a Vol. II Form 0 retype when vanilla
            # Mega kept the base type pair; otherwise keep the Mega's own typing.
            b0_van = read_personal(bytes(n016_base.files[p0]))
            mf_van = read_personal(bytes(n016_base.files[pf]))
            b0_rx = read_personal(bytes(n016.files[p0]))
            if (b0_van['type1'], b0_van['type2']) == (mf_van['type1'], mf_van['type2']):
                types = (int(b0_rx['type1']), int(b0_rx['type2']))
            else:
                types = (int(mf_van['type1']), int(mf_van['type2']))
        meta[pf] = {'ability_id': ability_id, 'types': types}
    _law8z_add_ingame_battle_forms(n016, lut, groups)
    return {k: sorted(v) for k, v in groups.items()}, meta


# Mid-battle forms share the compiled learnset. A move stays if any of those
# kits still gives it a job, matching the Mega/G-Max union.
_LAW8Z_BATTLE_FORM_GROUPS = {
    'Castform': ((0, 1, 2, 3),),
    'Darmanitan': ((0, 1), (2, 3)),
    'Meloetta': ((0, 1),),
    'Aegislash': ((0, 1),),
    'Wishiwashi': ((0, 1),),
    'Minior': (tuple(range(8)),),
    'Mimikyu': ((0, 1),),
    'Morpeko': ((0, 1),),
    'Eiscue': ((0, 1),),
    'Palafin': ((0, 1),),
    'Cramorant': ((0, 1, 2),),
    'Zygarde': ((1, 4), (2, 4)),
    'Terapagos': ((0, 1, 2),),
    'Greninja': ((2, 3),),
}


def _law8z_union_learnset_group(groups: dict[int, set[int]], personal_indexes: list[int]) -> None:
    bucket: set[int] = set()
    for personal_index in personal_indexes:
        bucket |= set(groups.get(personal_index) or {personal_index})
    bucket.update(personal_indexes)
    for personal_index in bucket:
        groups[personal_index] = bucket


def _law8z_add_ingame_battle_forms(n016: ndspy.narc.NARC, lut: BB2Lookup, groups: dict[int, set[int]]) -> None:
    """Union in-battle form kits onto shared compiled learnsets."""
    for species, form_groups in _LAW8Z_BATTLE_FORM_GROUPS.items():
        try:
            rom_species = lut.rom_species(species)
        except Exception:
            continue
        if rom_species <= 0 or rom_species >= len(n016.files) or len(n016.files[rom_species]) < 33:
            continue
        form_count = int(n016.files[rom_species][32] or 1)
        for form_ids in form_groups:
            personal_indexes: list[int] = []
            for form in form_ids:
                if form < 0 or form >= form_count:
                    continue
                try:
                    personal_index = personal_index_for(n016, rom_species, form)
                except Exception:
                    continue
                if personal_index not in personal_indexes:
                    personal_indexes.append(personal_index)
            if len(personal_indexes) >= 2:
                _law8z_union_learnset_group(groups, personal_indexes)


def law8z_kit_for_learnset(
    n016: ndspy.narc.NARC,
    lut: BB2Lookup,
    personal_index: int,
    n065: ndspy.narc.NARC | None = None,
    mega_overrides: list[dict] | None = None,
    battle_ctx: tuple[dict[int, list[int]], dict[int, dict]] | None = None,
    n016_base: ndspy.narc.NARC | None = None,
) -> dict | None:
    """Law 6c kit for a compiled learnset, including Mega and in-battle forms."""
    if personal_index >= len(n016.files) or len(n016.files[personal_index]) < 27:
        return None

    def _kit_for(idx: int, mega_meta: dict[int, dict]) -> dict:
        kit = law8z_kit_from_personal(read_personal(bytes(n016.files[idx])), lut)
        info = mega_meta.get(idx)
        if not info:
            return kit
        ability_id = int(info.get('ability_id') or 0)
        if ability_id and 0 <= ability_id < len(lut.ability_names) and lut.ability_names[ability_id]:
            akey = norm_key(lut.ability_names[ability_id])
            kit['abilities'] = {akey}
            kit['ability_ids'] = {ability_id}
            kit['ability_slots'] = [(ability_id, akey)]
        if info.get('types'):
            kit['types'] = tuple(info['types'])
        return kit

    mega_meta: dict[int, dict] = {}
    members = [personal_index]
    if battle_ctx is not None:
        groups, mega_meta = battle_ctx
        members = groups.get(personal_index, [personal_index])
    elif n065 is not None:
        groups, mega_meta = law8z_mega_battle_context(
            n016, n065, lut, mega_overrides, n016_base=n016_base,
        )
        members = groups.get(personal_index, [personal_index])
    kit = _kit_for(personal_index, mega_meta)
    alts = [_kit_for(other, mega_meta) for other in members if other != personal_index]
    if alts:
        kit['alt_kits'] = alts
    return kit


def _law8z_weather_terrain(kit: dict) -> tuple[set[str], set[str]]:
    abilities = kit.get('abilities') or set()
    keys = kit.get('learnset_keys') or set()
    weather: set[str] = set()
    terrain: set[str] = set()
    if 'drizzle' in abilities or 'primordialsea' in abilities or 'raindance' in keys:
        weather.add('rain')
    if (
        'drought' in abilities or 'orichalcumpulse' in abilities or 'desolateland' in abilities
        or 'megasol' in abilities or 'sunnyday' in keys
    ):
        weather.add('sun')
    if 'sandstream' in abilities or 'sandspit' in abilities or 'quicksand' in abilities or 'sandstorm' in keys:
        weather.add('sand')
    if 'snowwarning' in abilities or 'hail' in keys or 'snowscape' in keys:
        weather.add('hail')
    if 'electricsurge' in abilities or 'hadronengine' in abilities or 'electerrain' in keys:
        terrain.add('electric')
    if (
        'grassysurge' in abilities or 'canopy' in abilities or 'seedsower' in abilities
        or 'grassyterrain' in keys
    ):
        terrain.add('grassy')
    if 'psychicsurge' in abilities or 'psychicterrain' in keys:
        terrain.add('psychic')
    if 'mistysurge' in abilities or 'mistyterrain' in keys:
        terrain.add('misty')
    # Weather negation only clears jobs when every ability slot ignores weather.
    if abilities and abilities <= {'canopy', 'cloudnine', 'airlock'}:
        weather.clear()
    return weather, terrain


def apply_law8z_kit(desc: dict, kit: dict | None) -> dict:
    """Add STAB, coverage, hidden partners, weather, and ability jobs to a move."""
    d = dict(desc)
    features = set(d['features'])
    drawbacks = set(d['drawbacks'])
    abilities = (kit or {}).get('abilities') or set()
    ability_ids = (kit or {}).get('ability_ids') or set()
    types = (kit or {}).get('types') or ()
    keys = (kit or {}).get('learnset_keys') or set()
    etype = d['type']
    if not d['status']:
        if 'normalize' in abilities:
            etype = 0
        elif d['type'] == 0:
            for ab, tid in _LAW8Z_ATE_ABILITIES.items():
                if ab in abilities:
                    etype = tid
                    break
        if d.get('sound') and 'liquidvoice' in abilities:
            etype = 10
    d['eff_type'] = etype
    type_shift = abilities & {
        'protean', 'libero', 'forecast', 'mimicry', 'multitype', 'rkssystem',
    }
    if kit and not d['status']:
        if etype in types or type_shift:
            features.add(('stab',))
        else:
            features.add(('coverage', etype))
    weather, terrain = _law8z_weather_terrain(kit or {})
    acc = d['acc']
    # Weather and terrain are jobs, not automatic upgrades: Rain Dance is not
    # always up, and a second ability slot can ignore Drizzle.
    if d['key'] in {'thunder', 'hurricane'} and 'rain' in weather:
        features.add(('weather', 'rain'))
    if d['key'] == 'blizzard' and 'hail' in weather:
        features.add(('weather', 'hail'))
    if d['key'] in {'solarbeam', 'solarblade', 'weatherball', 'synthesis', 'moonlight', 'morningsun'} and 'sun' in weather:
        features.add(('weather', 'sun'))
    if d['key'] in {'risingvoltage', 'terrainpulse'} and 'electric' in terrain:
        features.add(('terrain', 'electric'))
    if d['key'] in {'grassyglide', 'terrainpulse'} and 'grassy' in terrain:
        features.add(('terrain', 'grassy'))
    if d['key'] in {'expandingforce', 'terrainpulse'} and 'psychic' in terrain:
        features.add(('terrain', 'psychic'))
    if d['key'] == 'terrainpulse' and 'misty' in terrain:
        features.add(('terrain', 'misty'))
    all_abilities = abilities if abilities else set()
    always_norecoil = bool(all_abilities) and all_abilities <= {'rockhead', 'magicguard'}
    always_noguard = bool(all_abilities) and all_abilities <= {'noguard'}
    always_longreach = bool(all_abilities) and all_abilities <= {'longreach'}
    always_hustle = bool(all_abilities) and all_abilities <= {'hustle'}
    always_soulengine = bool(all_abilities) and all_abilities <= {'soulengine'}
    contact = bool(d.get('contact')) and not always_longreach
    if always_longreach:
        drawbacks.discard('contact')
    if d['key'] == 'charge':
        features.add(('partner', 'charge_spd'))
        if kit and kit.get('has_electric_attack'):
            features.add(('partner', 'charge_electric'))
    if d['key'] == 'defensecurl' and ({'rollout', 'iceball'} & keys):
        features.add(('partner', 'defensecurl_rollout'))
    if d['key'] == 'stockpile' and ({'swallow', 'spitup'} & keys):
        features.add(('partner', 'stockpile'))
    if d['key'] in {'rollout', 'iceball'} and 'defensecurl' in keys:
        features.add(('partner', 'rollout_curl'))
    if d['key'] in {'swallow', 'spitup'} and 'stockpile' in keys:
        features.add(('partner', 'stockpile_payoff'))
    # Ability jobs stay when the individual ability slot interacts with the move.
    if 'technician' in abilities and 1 <= d['bp'] <= 60:
        features.add(('ability', 'technician'))
    if 'ironfist' in abilities and d.get('punch'):
        features.add(('ability', 'ironfist'))
    if 'thunderfist' in abilities and d.get('punch'):
        features.add(('ability', 'thunderfist'))
    if 'strongjaw' in abilities and d.get('bite'):
        features.add(('ability', 'strongjaw'))
    if 'megalauncher' in abilities and d.get('pulse'):
        features.add(('ability', 'megalauncher'))
    if 'sharpness' in abilities and d.get('slice'):
        features.add(('ability', 'sharpness'))
    if 'punkrock' in abilities and d.get('sound'):
        features.add(('ability', 'punkrock'))
    if 'stunshock' in abilities and d.get('sound'):
        features.add(('ability', 'stunshock_sound'))
    if 'toughclaws' in abilities and contact and not d['status']:
        features.add(('ability', 'toughclaws'))
        drawbacks.discard('contact')
    if 'longreach' in abilities and d.get('contact') and not d['status']:
        features.add(('ability', 'longreach'))
    for ab in _LAW8Z_CONTACT_PIERCE_ABILITIES:
        if ab in abilities and contact and not d['status']:
            features.add(('ability', ab))
            drawbacks.discard('contact')
    if 'poisontouch' in abilities and contact and not d['status']:
        features.add(('ability', 'poisontouch'))
        drawbacks.discard('contact')
    if 'stunshock' in abilities and contact and not d['status']:
        features.add(('ability', 'stunshock_contact'))
        drawbacks.discard('contact')
    if 'stench' in abilities and not d['status']:
        features.add(('ability', 'stench'))
    if 'reckless' in abilities and ({'recoil', 'crash'} & drawbacks or d['key'] in _LAW8Z_CRASH or d.get('drain', 0) < 0):
        features.add(('ability', 'reckless'))
    if 'skilllink' in abilities and d['hits'] not in (0, 1):
        features.add(('ability', 'skilllink'))
    # Sheer Force boosts damaging moves with flinch, status, foe stat drops, or self stat boosts (never drain or self-drops).
    has_sheerforce_sec = (
        bool(d.get('flinch'))
        or bool(d.get('status_effect') and d.get('status_chance'))
        or bool(d.get('foe_stat_changes'))
        or bool(d.get('self_boost_stats'))
    )
    if 'sheerforce' in abilities and not d['status'] and has_sheerforce_sec:
        features.add(('ability', 'sheerforce'))
    # Contrary inverts self-drops, self-boosts, and self-targeting stat status moves.
    has_self_stat = bool(d.get('self_drop_stats')) or bool(d.get('self_boost_stats')) or (
        d['status'] and d['target'] == 7 and bool(d.get('stats'))
    )
    if 'contrary' in abilities and ('self_drop' in drawbacks or has_self_stat):
        features.add(('ability', 'contrary'))
        drawbacks.discard('self_drop')
        d['self_drop_stats'] = ()
    if 'unburden' in abilities and d['key'] == 'acrobatics':
        features.add(('ability', 'unburden'))
    # Vol. II Harvest restores White Herb (self-drop) & Power Herb (2-turn charge) in addition to Berries.
    if 'harvest' in abilities and ('self_drop' in drawbacks or d['key'] in _LAW8Z_CHARGE_MOVES):
        features.add(('ability', 'harvest'))
    # Soul Engine blocks self-inflicted stat drops (plus Sp. Atk boost on faints).
    if 'soulengine' in abilities and ('self_drop' in drawbacks or bool(d.get('self_drop_stats'))):
        features.add(('ability', 'soulengine_nodrop'))
        if always_soulengine:
            drawbacks.discard('self_drop')
            d['self_drop_stats'] = ()
    if 'guts' in abilities and (d['key'] == 'facade' or d['cat'] == 1):
        features.add(('ability', 'guts'))
    if 'toxicboost' in abilities and d['cat'] == 1:
        features.add(('ability', 'toxicboost'))
    if 'flareboost' in abilities and d['cat'] == 2:
        features.add(('ability', 'flareboost'))
    if 'hugepower' in abilities or 'purepower' in abilities:
        if d['cat'] == 1:
            features.add(('ability', 'hugepower'))
    if 'adaptability' in abilities and ('stab',) in features:
        features.add(('ability', 'adaptability'))
    if not d['status']:
        for ab, tids in _LAW8Z_TYPE_BOOST_ABILITIES.items():
            if ab in abilities and etype in tids:
                features.add(('ability', ab))
        if 'stormcommander' in abilities and etype in (10, 15):
            features.add(('ability', 'stormcommander'))
        if 'nihilcore' in abilities and etype == 15:
            features.add(('ability', 'nihilcore'))
        if 'boiler' in abilities and etype in (9, 10):
            features.add(('ability', 'boiler'))
        if 'electromorphosis' in abilities and etype == 12:
            features.add(('ability', 'electromorphosis'))
        if 'hustle' in abilities and d['cat'] == 1:
            features.add(('ability', 'hustle'))
            if always_hustle and _law8z_acc_rank(acc) < 101:
                acc = max(1, int(_law8z_acc_rank(d['acc']) * 80 / 100))
                if acc < 100:
                    drawbacks.add('inaccurate')
        if 'gorillatactics' in abilities and d['cat'] == 1:
            features.add(('ability', 'gorillatactics'))
        if 'solarpower' in abilities and d['cat'] == 2:
            features.add(('ability', 'solarpower'))
        if 'rivalry' in abilities:
            features.add(('ability', 'rivalry'))
        if 'stakeout' in abilities:
            features.add(('ability', 'stakeout'))
        if 'underdog' in abilities:
            features.add(('ability', 'underdog'))
        if 'tintedlens' in abilities:
            features.add(('ability', 'tintedlens'))
        if 'neuroforce' in abilities:
            features.add(('ability', 'neuroforce'))
        if 'infiltrator' in abilities:
            features.add(('ability', 'infiltrator'))
        if 'moldbreaker' in abilities or 'turboblaze' in abilities or 'teravolt' in abilities:
            features.add(('ability', 'moldbreaker'))
        if any(f[0] == 'crit' for f in features):
            for ab in ('sniper', 'superluck', 'deadeye', 'merciless'):
                if ab in abilities:
                    features.add(('ability', ab))
        if 'toxicchain' in abilities:
            features.add(('ability', 'toxicchain'))
        for ab in _LAW8Z_BLANKET_MOVE_ABILITIES:
            if ab in abilities:
                features.add(('ability', ab))
        if 'plus' in abilities or 'minus' in abilities:
            if d['cat'] == 2:
                features.add(('ability', 'plus'))
        if 'slowstart' in abilities and d['cat'] == 1:
            features.add(('ability', 'slowstart'))
        if 'intrepidsword' in abilities and d['cat'] == 1:
            features.add(('ability', 'intrepidsword'))
        if 'chillingneigh' in abilities and d['cat'] == 1:
            features.add(('ability', 'chillingneigh'))
        if 'grimneigh' in abilities and d['cat'] == 2:
            features.add(('ability', 'grimneigh'))
        if ('soulheart' in abilities or 'soulengine' in abilities) and d['cat'] == 2:
            features.add(('ability', 'soulheart' if 'soulheart' in abilities else 'soulengine'))
        # Ice Rider As One is ability 266; Shadow Rider As One is ability 267.
        # Both share the display name As One, so the kit keeps the raw IDs.
        ice_rider = 266 in ability_ids or ('asone' in abilities and not ability_ids and d['cat'] == 1)
        shadow_rider = 267 in ability_ids or ('asone' in abilities and not ability_ids and d['cat'] == 2)
        if ice_rider and d['cat'] == 1:
            features.add(('ability', 'chillingneigh'))
            features.add(('ability', 'asone'))
        if shadow_rider and d['cat'] == 2:
            features.add(('ability', 'grimneigh'))
            features.add(('ability', 'asone'))
        if 'moxie' in abilities and d['cat'] == 1:
            features.add(('ability', 'moxie'))
        if 'beastboost' in abilities or 'eelevate' in abilities:
            features.add(('ability', 'beastboost' if 'beastboost' in abilities else 'eelevate'))
        if 'defiant' in abilities and d['cat'] == 1:
            features.add(('ability', 'defiant'))
        if 'competitive' in abilities and d['cat'] == 2:
            features.add(('ability', 'competitive'))
        if 'berserk' in abilities and d['cat'] == 2:
            features.add(('ability', 'berserk'))
        if 'angerpoint' in abilities and d['cat'] == 1:
            features.add(('ability', 'angerpoint'))
        if 'swordofruin' in abilities and d['cat'] == 1:
            features.add(('ability', 'swordofruin'))
        if 'beadsofruin' in abilities and d['cat'] == 2:
            features.add(('ability', 'beadsofruin'))
        if 'magician' in abilities:
            features.add(('ability', 'magician'))
        if 'gulpmissile' in abilities and d['key'] in {'surf', 'dive'}:
            features.add(('ability', 'gulpmissile'))
        if 'aurabreak' in abilities and etype in (15, 16, 17):
            features.add(('ability', 'aurabreak'))
        if 'powerspot' in abilities:
            features.add(('ability', 'powerspot'))
        if 'windpower' in abilities and etype == 12:
            features.add(('ability', 'windpower'))
        if 'angershell' in abilities:
            features.add(('ability', 'angershell'))
        if 'unaware' in abilities:
            features.add(('ability', 'unaware'))
        if 'stalwart' in abilities or 'propellertail' in abilities:
            features.add(('ability', 'stalwart'))
        # Heavy Metal / Light Metal scale user-weight moves only (not target-weight Low Kick / Grass Knot).
        if ('heavymetal' in abilities or 'lightmetal' in abilities) and d['key'] in {'heatcrash', 'heavyslam'}:
            features.add(('ability', 'heavymetal' if 'heavymetal' in abilities else 'lightmetal'))
    if ('windrider' in abilities or 'windpower' in abilities) and d['key'] == 'tailwind':
        features.add(('ability', 'windrider' if 'windrider' in abilities else 'windpower'))
    if 'sandforce' in abilities and etype in (4, 5, 8) and not d['status']:
        features.add(('ability', 'sandforce'))
    if 'galewings' in abilities and etype == 2:
        features.add(('ability', 'galewings'))
    if 'corrosion' in abilities and d.get('can_poison'):
        features.add(('ability', 'corrosion'))
    if 'poisonpuppeteer' in abilities and d.get('can_poison'):
        features.add(('ability', 'poisonpuppeteer'))
    if ('baddreams' in abilities or 'endlessnightmare' in abilities) and d.get('can_sleep'):
        features.add(('ability', 'endlessnightmare' if 'endlessnightmare' in abilities else 'baddreams'))
    if 'comatose' in abilities and d['key'] in _LAW8Z_SLEEP_MOVES:
        features.add(('ability', 'comatose'))
    if 'dancer' in abilities and d['key'] in _LAW8Z_DANCE_MOVES:
        features.add(('ability', 'dancer'))
    if 'myceliummight' in abilities and d['status']:
        features.add(('ability', 'myceliummight'))
    # Vol. II Truant only loafs after damaging moves; status moves never trigger loafing.
    if 'truant' in abilities and d['status']:
        features.add(('ability', 'truant_free_turn'))
    # Simple doubles self-targeting stat changes only.
    if 'simple' in abilities and (bool(d.get('self_boost_stats')) or (d['status'] and d['target'] == 7 and bool(d.get('stats')))):
        features.add(('ability', 'simple'))
    if 'megasol' in abilities and d['key'] in {
        'solarbeam', 'solarblade', 'weatherball', 'synthesis', 'moonlight', 'morningsun',
    }:
        features.add(('ability', 'megasol'))
    if 'canopy' in abilities and d['key'] in {'grassyglide', 'terrainpulse'}:
        features.add(('ability', 'canopy'))
    if ('quicksand' in abilities or 'sandspit' in abilities) and (
        d['key'] in {'sandstorm', 'sandtomb', 'shoreup', 'scorchingsands'} or etype in (4, 5, 8)
    ):
        features.add(('ability', 'quicksand' if 'quicksand' in abilities else 'sandspit'))
    if 'prankster' in abilities and d['status']:
        features.add(('ability', 'prankster'))
    # Triage prioritizes direct healing and draining moves (not Rest or Wish).
    if 'triage' in abilities and (d.get('drain', 0) > 0 or d['key'] in {
        'recover', 'roost', 'softboiled', 'milkdrink', 'slackoff', 'synthesis', 'moonlight',
        'morningsun', 'shoreup', 'strengthsap', 'healorder', 'lifedew', 'healpulse', 'pollenpuff',
    }):
        features.add(('ability', 'triage'))
    if 'noguard' in abilities and not d['status']:
        features.add(('ability', 'noguard'))
        if always_noguard:
            acc = 101
            drawbacks.discard('inaccurate')
    # Compound Eyes (1.3x) / Victory Star (1.1x) improve effective accuracy instead of protecting weak inaccurate moves.
    if 'compoundeyes' in abilities and _law8z_acc_rank(acc) < 100:
        acc = min(100, int(acc * 130 / 100))
        if acc >= 100:
            drawbacks.discard('inaccurate')
    if 'victorystar' in abilities and _law8z_acc_rank(acc) < 100:
        acc = min(100, int(acc * 110 / 100))
        if acc >= 100:
            drawbacks.discard('inaccurate')
    if ('rockhead' in abilities or 'magicguard' in abilities) and ('recoil' in drawbacks or d.get('drain', 0) < 0):
        features.add(('ability', 'norecoil'))
        if always_norecoil:
            drawbacks.discard('recoil')
            d['recoil_pct'] = 0
    if 'scrappy' in abilities or 'mindseye' in abilities:
        if etype in (0, 1) and not d['status']:
            features.add(('ability', 'scrappy'))
    if 'parentalbond' in abilities and not d['status']:
        features.add(('ability', 'parentalbond'))
    if 'analytic' in abilities and not d['status']:
        features.add(('ability', 'analytic'))
    # Serene Grace doubles sub-100% damaging secondary chances only.
    has_sg_sec = (
        (0 < int(d.get('flinch') or 0) < 100)
        or (bool(d.get('status_effect')) and 0 < int(d.get('status_chance') or 0) < 100)
        or any(0 < ch < 100 for _stat_id, _stg, ch in d.get('foe_stat_changes') or ())
        or any(0 < ch < 100 for _stat_id, _stg, ch in d.get('self_boost_stats') or ())
    )
    if 'serenegrace' in abilities and not d['status'] and has_sg_sec:
        features.add(('ability', 'serenegrace'))
    if 'protean' in abilities or 'libero' in abilities:
        features.add(('ability', 'protean'))
    for ab in ('colorchange', 'forecast', 'mimicry', 'multitype', 'rkssystem'):
        if ab in abilities:
            features.add(('ability', ab))
    for ab in (
        'stancechange', 'zenmode', 'hungerswitch', 'schooling', 'shieldsdown',
        'iceface', 'zerotohero', 'battlebond', 'powerconstruct', 'terashift', 'disguise',
    ):
        if ab in abilities:
            features.add(('ability', ab))
    for ab, tid in _LAW8Z_ATE_ABILITIES.items():
        if ab in abilities and d['type'] == 0 and not d['status']:
            features.add(('ability', ab))
    if 'normalize' in abilities and not d['status']:
        features.add(('ability', 'normalize'))
    if 'liquidvoice' in abilities and d.get('sound'):
        features.add(('ability', 'liquidvoice'))
    d['features'] = features
    d['drawbacks'] = drawbacks
    d['acc'] = acc
    d['restricted'] = d['restricted'] and 'restricted' in drawbacks
    return d


# Move-flag and conversion jobs. Blanket boosts such as Guts or Huge Power tag
# almost every attack and are not used as cap-trim protection.
_LAW8Z_MOVE_SYNERGY_JOBS = {
    'technician', 'ironfist', 'thunderfist', 'strongjaw', 'megalauncher', 'sharpness',
    'punkrock', 'stunshock_sound', 'stunshock_contact', 'toughclaws', 'longreach',
    'unseenfist', 'piercingdrill', 'oneblow', 'rapidflow', 'reckless', 'skilllink',
    'sheerforce', 'norecoil', 'contrary', 'harvest', 'soulengine_nodrop',
    'unburden', 'waterbubble', 'sandforce', 'steelworker', 'transistor', 'dragonsmaw',
    'rockypayload', 'galewings', 'scrappy', 'serenegrace', 'pixilate', 'aerilate',
    'refrigerate', 'galvanize', 'dragonize', 'normalize', 'liquidvoice',
    'firemane', 'moltencore', 'steelyspirit', 'darkaura', 'fairyaura',
    'stormcommander', 'boiler', 'electromorphosis', 'corrosion', 'poisonpuppeteer',
    'dancer', 'comatose', 'baddreams', 'endlessnightmare', 'megasol', 'canopy',
    'quicksand', 'sandspit', 'sniper', 'superluck', 'deadeye', 'merciless',
    'poisontouch', 'simple', 'gulpmissile', 'triage', 'heavymetal', 'lightmetal',
}
_LAW8Z_OHKO_MOVES = {'sheercold', 'fissure', 'horndrill', 'guillotine'}

# Every ability on a compiled kit is classified here. Move-affecting abilities
# change power, type, accuracy, contact, recoil, or another move job. Weather
# and terrain setters are accounted through the weather/terrain jobs. Remaining
# abilities change switching, items, immunities, or incoming damage.
_LAW8Z_WEATHER_TERRAIN_ABILITIES = {
    'drizzle', 'primordialsea', 'drought', 'orichalcumpulse', 'desolateland',
    'megasol', 'sandstream', 'sandspit', 'quicksand', 'snowwarning',
    'electricsurge', 'hadronengine', 'grassysurge', 'canopy', 'seedsower',
    'psychicsurge', 'mistysurge', 'cloudnine', 'airlock', 'deltastream',
    'teraformzero',
}
_LAW8Z_MOVE_AFFECTING_ABILITIES = {
    'adaptability', 'aerilate', 'analytic', 'angerpoint', 'angershell', 'asone',
    'aurabreak', 'baddreams', 'battlebond', 'beadsofruin', 'beastboost', 'berserk',
    'blaze', 'boiler', 'canopy', 'chillingneigh', 'colorchange', 'comatose',
    'competitive', 'compoundeyes', 'contrary', 'corrosion', 'dancer', 'darkaura',
    'deadeye', 'defiant', 'disguise', 'download', 'dragonize', 'dragonsmaw',
    'eelevate', 'electromorphosis', 'endlessnightmare', 'fairyaura', 'firemane',
    'flareboost', 'flashfire', 'flowergift', 'forecast', 'galewings', 'galvanize',
    'gorillatactics', 'grimneigh', 'gulpmissile', 'guts', 'harvest', 'heavymetal',
    'hugepower', 'hungerswitch', 'hustle', 'iceface', 'infiltrator', 'intrepidsword',
    'ironfist', 'libero', 'lightmetal', 'liquidvoice', 'longreach', 'magicguard',
    'magician', 'megalauncher', 'megasol', 'merciless', 'mimicry', 'mindseye',
    'minus', 'moldbreaker', 'moltencore', 'moxie', 'multitype', 'myceliummight',
    'neuroforce', 'nihilcore', 'noguard', 'normalize', 'oneblow', 'overgrow', 'parentalbond',
    'piercingdrill', 'pixilate', 'plus', 'poisonpuppeteer', 'poisontouch',
    'powerconstruct', 'powerspot', 'prankster', 'propellertail', 'protean',
    'protosynthesis', 'punkrock', 'purepower', 'quarkdrive', 'quickdraw',
    'rapidflow', 'reckless', 'refrigerate', 'rivalry', 'rkssystem', 'rockhead',
    'rockypayload', 'sandforce', 'schooling', 'scrappy', 'serenegrace', 'sharpness',
    'sheerforce', 'shieldsdown', 'simple', 'skilllink', 'slowstart', 'sniper',
    'solarpower', 'soulengine', 'soulheart', 'stakeout', 'stalwart', 'stancechange',
    'steelworker', 'steelyspirit', 'stench', 'stormcommander', 'strongjaw',
    'stunshock', 'superluck', 'supremeoverlord', 'swarm', 'swordofruin',
    'technician', 'terashift', 'teravolt', 'thunderfist', 'tintedlens', 'torrent',
    'toughclaws', 'toxicboost', 'toxicchain', 'trace', 'transistor', 'triage',
    'truant', 'turboblaze', 'unaware', 'unburden', 'underdog', 'unseenfist',
    'victorystar', 'waterbubble', 'windpower', 'windrider', 'zenmode', 'zerotohero',
}
_LAW8Z_NON_MOVE_ABILITIES = {
    'aftermath', 'anticipation', 'arenatrap', 'armortail', 'aromaveil',
    'auraguard', 'battlearmor', 'battery', 'bulletproof', 'cheekpouch',
    'chlorophyll', 'clearbody', 'costar', 'cottondown', 'cudchew',
    'curiousmedicine', 'cursedbody', 'cutecharm', 'damp', 'dauntlessshield',
    'dazzling', 'dryskin', 'earlybird', 'eartheater', 'effectspore',
    'emergencyexit', 'filter', 'flamebody', 'flowerveil', 'fluffy', 'forewarn',
    'friendguard', 'frisk', 'fullmetalbody', 'furcoat', 'gluttony',
    'goodasgold', 'gooey', 'grasspelt', 'guarddog', 'healer',
    'heatproof', 'honeygather', 'hospitality', 'hydration', 'hypercutter',
    'icebody', 'icescales', 'illusion', 'immunity', 'imposter', 'innardsout',
    'innerfocus', 'insomnia', 'intimidate', 'ironbarbs', 'justified',
    'keeneye', 'klutz', 'leafguard', 'levitate', 'lightningrod', 'limber',
    'lingeringaroma', 'liquidooze', 'magicbounce', 'magmaarmor', 'magnetpull',
    'marvelscale', 'mirrorarmor', 'moody', 'motordrive', 'multiscale',
    'mummy', 'naturalcure', 'neutralizinggas', 'oblivious', 'opportunist',
    'overcoat', 'owntempo', 'pastelveil', 'perishbody', 'pickpocket',
    'pickup', 'poisonheal', 'poisonpoint', 'powerofalchemy', 'pressure',
    'prismarmor', 'purifyingsalt', 'queenlymajesty', 'quickfeet', 'raindish',
    'rattled', 'receiver', 'regenerator', 'ripen', 'roughskin', 'runaway', 'sandrush',
    'sandveil', 'sapsipper', 'screencleaner', 'shadowshield', 'shadowtag',
    'shedskin', 'shellarmor', 'shielddust', 'slushrush', 'snowcloak',
    'solidrock', 'soundproof', 'speedboost', 'spicyspray', 'stall',
    'stamina', 'static', 'steadfast', 'steamengine', 'stickyhold', 'stormdrain', 'sturdy', 'suctioncups',
    'supersweetsyrup', 'surgesurfer', 'sweetveil', 'swiftswim', 'symbiosis',
    'synchronize', 'tabletsofruin', 'tangledfeet', 'tanglinghair',
    'telepathy', 'terashell', 'thermalexchange', 'thickfat', 'toxicdebris', 'unnerve',
    'vesselofruin', 'vitalspirit', 'voltabsorb', 'wanderingspirit',
    'waterabsorb', 'watercompaction', 'waterveil', 'weakarmor',
    'wellbakedbody', 'whitesmoke', 'wimpout', 'wonderguard', 'wonderskin',
}


def law8z_ability_account_kind(ability: str) -> str | None:
    """Return how Law 6c accounts for a kit ability, or None if it is unclassified."""
    key = norm_key(ability)
    if key in _LAW8Z_MOVE_AFFECTING_ABILITIES:
        return 'move'
    if key in _LAW8Z_WEATHER_TERRAIN_ABILITIES:
        return 'weather'
    if key in _LAW8Z_NON_MOVE_ABILITIES:
        return 'nonmove'
    return None


def law8z_battle_kits(kit: dict | None) -> list[dict]:
    """Form 0 kit plus Mega Evolution and in-battle form kits."""
    if not kit:
        return []
    primary = {k: v for k, v in kit.items() if k != 'alt_kits'}
    return [primary, *(kit.get('alt_kits') or [])]


def law8z_scenario_kits(kit: dict | None) -> list[dict]:
    """Expand each battle form kit into one scenario per individual ability slot.

    Prevents impossible multi-ability hybrids (e.g. Liquid Voice + Pixilate + Torrent
    acting simultaneously on the same move).
    """
    scenarios: list[dict] = []
    for bk in law8z_battle_kits(kit):
        slots = bk.get('ability_slots')
        if slots:
            for aid, akey in slots:
                sc = dict(bk)
                sc['abilities'] = {akey}
                sc['ability_ids'] = {aid}
                sc['ability_slots'] = [(aid, akey)]
                scenarios.append(sc)
        else:
            abilities = sorted(bk.get('abilities') or ())
            if len(abilities) > 1:
                aids = set(bk.get('ability_ids') or ())
                for akey in abilities:
                    sc = dict(bk)
                    sc['abilities'] = {akey}
                    sc['ability_ids'] = aids if akey == 'asone' else set()
                    scenarios.append(sc)
            else:
                scenarios.append(bk)
    return scenarios


def law8z_move_has_synergy_or_mega_job(desc: dict, kit: dict | None) -> bool:
    """True when Form 0 or a Mega/battle form ability slot still gives this damaging move a job."""
    if not kit or desc.get('status') or int(desc.get('bp') or 0) <= 0:
        return False
    if desc.get('key') in _LAW8Z_OHKO_MOVES:
        return False
    battle_kits = law8z_battle_kits(kit)
    if not battle_kits:
        return False
    primary_types = set(battle_kits[0].get('types') or ())
    for form_idx, bk in enumerate(battle_kits):
        for sc in law8z_scenario_kits(bk):
            applied_desc = apply_law8z_kit(desc, sc)
            if any(
                feat and feat[0] == 'ability' and feat[1] in _LAW8Z_MOVE_SYNERGY_JOBS
                for feat in applied_desc['features']
            ):
                return True
            if form_idx > 0 and ('stab',) in applied_desc['features'] and applied_desc.get('eff_type', desc['type']) not in primary_types:
                return True
    return False


def _law8z_self_drops_covered(a: dict, b: dict) -> bool:
    """True when B's self-inflicted stat drops are no worse than A's."""
    b_drops = b.get('self_drop_stats') or ()
    if not b_drops:
        return True
    a_drops = a.get('self_drop_stats') or ()
    if not a_drops:
        return False
    a_by_stat: dict[int, tuple[int, int]] = {}
    for stat_id, stg, ch in a_drops:
        prev = a_by_stat.get(stat_id)
        if prev is None or abs(stg) > abs(prev[0]) or (abs(stg) == abs(prev[0]) and ch > prev[1]):
            a_by_stat[stat_id] = (stg, ch)
    for stat_id, stg, ch in b_drops:
        a_val = a_by_stat.get(stat_id)
        if a_val is None:
            return False
        if abs(stg) > abs(a_val[0]) or ch > a_val[1]:
            return False
    return True


def _law8z_drawbacks_covered(a: dict, b: dict) -> bool:
    """True when B introduces no new drawback beyond A (allowing smaller recoil/self-drops)."""
    extra = b['drawbacks'] - a['drawbacks']
    if extra:
        return False
    if int(b.get('recoil_pct') or 0) > int(a.get('recoil_pct') or 0):
        return False
    if not _law8z_self_drops_covered(a, b):
        return False
    return True


def _law8z_feature_covered(feat: tuple, b_features: set[tuple]) -> bool:
    """True when positive feature `feat` from A is covered (or strictly exceeded) by B."""
    if feat in b_features:
        return True
    tag = feat[0]
    if tag == 'pri':
        return any(bf[0] == 'pri' and bf[1] >= feat[1] for bf in b_features)
    if tag == 'flinch':
        return any(bf[0] == 'flinch' and bf[1] >= feat[1] for bf in b_features)
    if tag == 'drain':
        return any(bf[0] == 'drain' and bf[1] >= feat[1] for bf in b_features)
    if tag == 'crit':
        return any(bf[0] == 'crit' and bf[1] >= feat[1] for bf in b_features)
    if tag == 'status':
        return any(bf[0] == 'status' and bf[1] == feat[1] and bf[2] >= feat[2] for bf in b_features)
    if tag == 'stat':
        # ('stat', stat_id, stg, ch, who)
        _t, stat_id, stg, ch, who = feat
        return any(
            bf[0] == 'stat' and bf[1] == stat_id and bf[4] == who
            and ((stg > 0 and bf[2] >= stg) or (stg < 0 and bf[2] <= stg))
            and bf[3] >= ch
            for bf in b_features
        )
    return False


def _law8z_always_on_cover(a: dict, b: dict) -> bool:
    """True when B is an always-usable same-job attack at least as strong as A."""
    if a['mid'] == b['mid'] or a['status'] or b['status']:
        return False
    if a.get('eff_type', a['type']) != b.get('eff_type', b['type']) or a['cat'] != b['cat']:
        return False
    if a['target'] != b['target']:
        return False
    if b['variable'] or b['restricted'] or 'restricted' in b['drawbacks']:
        return False
    if b['pri'] < a['pri']:
        return False
    if not _law8z_drawbacks_covered(a, b):
        return False
    if b['bp'] < a['bp']:
        return False
    if _law8z_acc_rank(b['acc']) < _law8z_acc_rank(a['acc']):
        return False
    if int(b.get('pp') or 0) <= 5 and int(a.get('pp') or 0) >= 10:
        return False
    return True


def _law8z_status_clone(a: dict, b: dict) -> bool:
    if not (a['status'] and b['status']):
        return False
    # Defense Curl is never a clone of Harden/Withdraw when Rollout/Ice Ball is in the kit.
    if any(f[0] == 'partner' for f in a['features']):
        return False
    if a['stats'] != b['stats'] or a['target'] != b['target'] or a['pri'] != b['pri']:
        return False
    if a['sound'] != b['sound'] or a['powder'] != b['powder']:
        return False
    grouped = any(a['key'] in g and b['key'] in g for g in _LAW8Z_STATUS_CLONE_GROUPS)
    if not grouped and (a['script'] != b['script'] or a['type'] != b['type']):
        return False
    if a['distinct'] or b['distinct']:
        return grouped and a['key'] != b['key']
    return True


def _law8z_status_upgrade(a: dict, b: dict) -> bool:
    """True when status move B strictly upgrades status move A (same job, strictly better reliability/effect)."""
    if not (a['status'] and b['status']):
        return False
    if any(f[0] in {'partner', 'weather', 'terrain', 'ability'} for f in a['features'] - b['features']):
        return False
    stronger = _LAW8Z_STRICT_STATUS_UPGRADES.get(a['key'])
    if stronger and b['key'] in stronger:
        # Don't let powder sleep (Grass-immune) erase non-powder sleep, or vice versa?
        # Sing (55%, sound) < Lovely Kiss (75%, non-sound) / Sleep Powder (75%) on GrassWhistle (55%, sound).
        if a['key'] == 'sing' and b['powder'] and not a['powder']:
            return False
        return True
    return False


def move_b_dominates_a(a: dict, b: dict) -> bool:
    """True when already-available B makes A purposeless.

    Similar moves stay when a secondary or its trigger condition still gives A a job.
    Unconditional extras such as Quick Attack's priority can obsolete a plain clone
    once both are available; first-turn, fail-gated, or HP-scaled jobs cannot.
    """
    if a['mid'] == b['mid']:
        return False
    if a['status'] != b['status']:
        return False
    grouped_clone = a['status'] and _law8z_status_clone(a, b)
    strict_status = a['status'] and _law8z_status_upgrade(a, b)
    if a['restricted'] or a['variable'] or (a['distinct'] and not (grouped_clone or strict_status)):
        return False
    if a['status']:
        if a['field']:
            return False
        if strict_status:
            return True
        if not grouped_clone:
            return False
        return _law8z_acc_rank(b['acc']) >= _law8z_acc_rank(a['acc'])
    a_type = a.get('eff_type', a['type'])
    b_type = b.get('eff_type', b['type'])
    if a_type != b_type or a['cat'] != b['cat']:
        return False
    if a['target'] != b['target'] or (a['hits'] not in (0, 1)) != (b['hits'] not in (0, 1)):
        return False
    if b['variable'] or b['restricted'] or 'restricted' in b['drawbacks']:
        return False
    if b['distinct'] and not a['distinct']:
        # A named or conditional job such as Rapid Spin or Pluck does not obsolete
        # a plain early attack such as Tackle or Peck, even when listed BP is higher.
        return False
    if a['sound'] != b['sound'] or a['powder'] != b['powder']:
        return False
    if not _law8z_drawbacks_covered(a, b):
        return False
    if _law8z_acc_rank(b['acc']) < _law8z_acc_rank(a['acc']):
        return False
    if b['bp'] < a['bp']:
        return False
    # A 5-PP nuke does not erase a >=10-PP workhorse of the same type/category.
    if int(b.get('pp') or 0) <= 5 and int(a.get('pp') or 0) >= 10:
        return False
    # A's distinctive positive jobs must already be covered (or strictly exceeded) by B.
    if not all(_law8z_feature_covered(f, b['features']) for f in a['features']):
        return False
    if (
        b['bp'] > a['bp']
        or _law8z_acc_rank(b['acc']) > _law8z_acc_rank(a['acc'])
        or int(b.get('recoil_pct') or 0) < int(a.get('recoil_pct') or 0)
        or (a['drawbacks'] - b['drawbacks'])
    ):
        return True
    # Equal listed power: B must be a strict unconditional upgrade or a true clone.
    extra = {f for f in b['features'] if not _law8z_feature_covered(f, a['features'])}
    unconditional_extra = {f for f in extra if f[0] in {'pri', 'flinch', 'drain', 'status', 'stat', 'crit', 'nevermiss', 'field'}}
    # Equal listed power is redundant for true clones or an unconditional upgrade.
    a_core = {f for f in a['features'] if f[0] not in {'stab', 'coverage', 'ability'}}
    b_core = {f for f in b['features'] if f[0] not in {'stab', 'coverage', 'ability'}}
    return (a_core == b_core) or bool(unconditional_extra)


def _law8z_conditional_missing_trigger(key: str, described: list[tuple[int, dict]], kit_ctx: dict | None) -> bool:
    """True when a conditional-bonus attack lacks a reliable self-trigger in the kit."""
    req = _LAW8Z_CONDITIONAL_BONUS_RULES.get(key)
    if not req:
        return False
    if req == 'fail':
        return True
    if req == 'sleep':
        return not any(d.get('can_sleep') for _lv, d in described)
    if req == 'poison':
        return not any(d.get('can_poison') for _lv, d in described)
    if req == 'terrain':
        _w, terrain = _law8z_weather_terrain(kit_ctx or {})
        return not bool(terrain)
    return False


def find_redundant_levelup_moves(raw: bytes, n021, lut, kit: dict | None = None) -> list[dict]:
    """Return availability-aware redundant compiled level-up moves for Law 6c."""
    if kit:
        scenarios = law8z_scenario_kits(kit)
        if len(scenarios) > 1:
            hits = find_redundant_levelup_moves(raw, n021, lut, kit=scenarios[0])
            for alt in scenarios[1:]:
                alt_keys = {
                    (h['move'], h['level'])
                    for h in find_redundant_levelup_moves(raw, n021, lut, kit=alt)
                }
                hits = [h for h in hits if (h['move'], h['level']) in alt_keys]
            return hits
        kit = scenarios[0] if scenarios else kit
    pairs = parse_levelup_learnset(raw)
    described: list[tuple[int, dict]] = []
    learnset_keys: set[str] = set()
    has_electric_attack = False
    for lv, mid in pairs:
        if mid >= len(n021.files) or mid >= len(lut.move_names):
            continue
        name = lut.move_names[mid]
        if not name or str(name).startswith('-'):
            continue
        desc = describe_levelup_move(bytes(n021.files[mid]), mid, name)
        described.append((lv, desc))
        learnset_keys.add(desc['key'])
        if desc['type'] == 12 and desc['cat'] != 0 and desc['bp'] > 0:
            has_electric_attack = True
    kit_ctx = dict(kit) if kit else None
    if kit_ctx is not None:
        kit_ctx['learnset_keys'] = set(kit_ctx.get('learnset_keys') or ()) | learnset_keys
        kit_ctx['has_electric_attack'] = bool(kit_ctx.get('has_electric_attack') or has_electric_attack)
        described = [(lv, apply_law8z_kit(desc, kit_ctx)) for lv, desc in described]
    elif described:
        # Partner jobs still apply from the compiled kit even without species data.
        kit_fallback = {
            'types': (),
            'abilities': set(),
            'learnset_keys': learnset_keys,
            'has_electric_attack': has_electric_attack,
        }
        described = [(lv, apply_law8z_kit(desc, kit_fallback)) for lv, desc in described]
    out: list[dict] = []
    seen_mids: dict[int, int] = {}
    for lv_a, a in described:
        # Duplicate move ID in the same learnset (Sketch legitimately re-learns every 10 levels).
        if a['key'] != 'sketch' and a['mid'] in seen_mids:
            out.append({
                'move': a['name'],
                'level': lv_a,
                'dominated_by': a['name'],
                'dominator_level': seen_mids[a['mid']],
                'bp': a['bp'],
                'dominator_bp': a['bp'],
            })
            continue
        seen_mids.setdefault(a['mid'], lv_a)

        hard_setup = _law8z_conditional_missing_trigger(a['key'], described, kit_ctx)
        comparable = None
        if hard_setup:
            for lv_b, b in described:
                if lv_b > lv_a or b['mid'] == a['mid']:
                    continue
                if _law8z_always_on_cover(a, b):
                    comparable = (lv_b, b)
                    break
            if comparable:
                a = dict(a)
                a['features'] = {f for f in a['features'] if f != ('unique', a['key'])}
                a['unique'] = False
        if hard_setup and comparable:
            lv_b, b = comparable
            out.append({
                'move': a['name'],
                'level': lv_a,
                'dominated_by': b['name'],
                'dominator_level': lv_b,
                'bp': a['bp'],
                'dominator_bp': b['bp'],
            })
            continue
        # Lv 0/1 Move Reminder / pre-evo starting attacks stay (e.g. evolved Lv 1 Tackle/Water Gun
        # beside Lv 0 evo move); true status clones/upgrades and Lv >= 2 attacks are checked at every level.
        if lv_a <= 1 and not a['status']:
            continue
        winner = None
        for lv_b, b in described:
            if lv_b > lv_a:
                continue
            if not move_b_dominates_a(a, b):
                continue
            if lv_b == lv_a:
                # Same-level true clones: keep the stronger listed stats or earlier move id.
                a_score = (a['bp'], _law8z_acc_rank(a['acc']), -a['mid'])
                b_score = (b['bp'], _law8z_acc_rank(b['acc']), -b['mid'])
                if b_score < a_score:
                    continue
                if b_score == a_score and b['mid'] > a['mid']:
                    continue
            winner = (lv_b, b)
            break
        if winner:
            lv_b, b = winner
            out.append({
                'move': a['name'],
                'level': lv_a,
                'dominated_by': b['name'],
                'dominator_level': lv_b,
                'bp': a['bp'],
                'dominator_bp': b['bp'],
            })
    return out


SOUVENIRS = (
    'S.S. Ticket', 'SlowpokeTail', 'Lost Item', 'Pass', 'Machine Part', 'Rainbow Wing',
    'Mystery Egg', 'Tidal Bell', 'Jade Orb', 'Enigma Stone', 'Dragon Skull', 'Mt. Silver Pass',
)


def souvenir_descriptions(lut):
    return {lut.item_id(name): ('A collectible from Mt. Silver.\nYou do not need it to enter.' if name == 'Mt. Silver Pass'
                                else 'A collectible from Johto.\nKeep it as a souvenir.')
            for name in SOUVENIRS}


def duplicate_species(species: list[int], *, bw1_tid: int | None = None) -> set[int]:
    # Route 13's Fisherman Mick is a six-Magikarp joke in Black only.
    if bw1_tid == 434 and species == [129] * 6:
        return set()
    return {sp for sp in species if species.count(sp) > 1}


def encode_trainer(orig_tr_hdr: bytes, spec: dict, lut: BB2Lookup, n016: ndspy.narc.NARC) -> tuple[bytes, bytes]:
    """Encode a trainer header (20 B) and party blob (fmt=3: 18 B/mon) from JSON spec."""
    hdr = bytearray(orig_tr_hdr)
    if len(hdr) < 20:
        hdr.extend(b'\x00' * (20 - len(hdr)))

    mons = spec['pokemon']
    assert 1 <= len(mons) <= 6, f"Trainer {spec['id']} has invalid party size {len(mons)}"

    if repeated := duplicate_species([lut.rom_species(m['species']) for m in mons]):
        raise ValueError(f"[Law 15b Duplicate Species] tr_{spec['id']} repeats species {sorted(repeated)}")

    # Determine format_flag: 3 (moves + held item), 1 (moves only), etc. Never silently drop declared held items!
    has_any_item = any(bool(m.get('item')) for m in mons)
    use_fmt3 = int(spec.get('format_flag', 3))
    if has_any_item and use_fmt3 not in (2, 3):
        raise ValueError(
            f"Trainer {spec['id']} declares held items but sets format_flag={use_fmt3} (must be 3 to encode items!)"
        )
    hdr[0] = use_fmt3
    if 'trainer_class' in spec:
        hdr[1] = int(spec['trainer_class'])
    if 'battle_format' in spec:
        bf = spec['battle_format']
        hdr[2] = bf if isinstance(bf, int) else BATTLE_FORMAT_TO_ID[bf.lower()]
    hdr[3] = len(mons)

    # Bag items (default [0,0,0,0] — no unfair Full Restore spam unless explicitly specified)
    bag_items = spec.get('bag_items', [0, 0, 0, 0])
    for i in range(4):
        iid = lut.item_id(bag_items[i]) if i < len(bag_items) else 0
        struct.pack_into('<H', hdr, 4 + i * 2, iid)

    # AI flags: default 7 (Basic + CheckBadMove + Expert); preserve base BB2's higher/multi-battle AI bits (0x08 SetupFirstTurn, 0x80 Double/Multi, 0x100 CheckHP)
    orig_ai = struct.unpack_from('<I', hdr, 12)[0] if len(hdr) >= 16 else 0
    base_hi = orig_ai & 0x0188
    default_ai = (0x87 if hdr[2] in (1, 2) else 0x07) | base_hi
    ai_flags = int(spec.get('ai_flags', default_ai)) | base_hi
    if hdr[2] in (1, 2):
        ai_flags |= 0x80
    struct.pack_into('<I', hdr, 12, ai_flags)

    if 'healer' in spec:
        hdr[16] = int(spec['healer'])
    if 'money' in spec:
        hdr[17] = int(spec['money'])
    elif hdr[17] > 0:
        # Offset Vol. II's tighter level-cap curve (~14.5% lower avg trainer level) so player prize-money income stays generous
        hdr[17] = min(255, max(hdr[17] + 1, int(round(hdr[17] * 1.20))))

    if spec.get('victory_item'):
        reward = lut.item_id(spec['victory_item'])
        if struct.unpack_from('<H', hdr, 18)[0] not in (0, reward):
            raise ValueError(f"Trainer {spec['id']} already has a different victory reward")
        struct.pack_into('<H', hdr, 18, reward)

    party_buf = bytearray()
    for m in mons:
        sp_id = lut.rom_species(m['species'])
        form = int(m.get('form', 0))
        lv = int(m['level'])
        assert 1 <= lv <= 100, f"Invalid level {lv} on trainer {spec['id']}"
        iv_raw = int(m.get('ivs', spec.get('default_ivs', 180)))
        assert 0 <= iv_raw <= 255

        # Ability slot resolution: allow explicit slot (1, 2, 3) OR ability name!
        ab_slot = m.get('ability_slot')
        if ab_slot is None and 'ability' in m:
            want_ab = lut.ability_id(m['ability'])
            p_idx = personal_index_for(n016, sp_id, form)
            pdata = read_personal(bytes(n016.files[p_idx]))
            if pdata['ability1'] == want_ab:
                ab_slot = 1
            elif pdata['ability2'] == want_ab:
                ab_slot = 2
            elif pdata['ability_hidden'] == want_ab:
                ab_slot = 3
            else:
                raise ValueError(
                    f"Trainer {spec['id']} {m['species']}(form={form}) does not have ability {m['ability']!r} "
                    f"(has {[lut.ability_names[x] for x in (pdata['ability1'], pdata['ability2'], pdata['ability_hidden']) if x]})"
                )
        ab_slot = int(ab_slot) if ab_slot is not None else 1
        gender = int(m.get('gender', 0))  # 0=auto, 1=male, 2=female
        ab_gender = ((ab_slot & 0xF) << 4) | (gender & 0xF)

        item_id = lut.item_id(m.get('item'))
        moves = [lut.move_id(mv) for mv in m.get('moves', [])]
        while len(moves) < 4:
            moves.append(0)
        assert len(moves) == 4

        if use_fmt3 == 3:
            party_buf.extend(struct.pack(
                '<BBHHHHHHHH',
                iv_raw, ab_gender, lv, sp_id, form, item_id,
                moves[0], moves[1], moves[2], moves[3],
            ))
        elif use_fmt3 == 1:
            party_buf.extend(struct.pack(
                '<BBHHHHHHH',
                iv_raw, ab_gender, lv, sp_id, form,
                moves[0], moves[1], moves[2], moves[3],
            ))
        else:
            raise ValueError(f'Unsupported Vol. II trainer format {use_fmt3}')

    return bytes(hdr), bytes(party_buf)


def rescale_trainer_levels(hdr: bytes, party: bytes, target_min: int, target_max: int) -> bytes:
    """Smoothly rescale all Pokémon levels in an existing trainer party into [target_min, target_max]."""
    fmt = hdr[0]
    cnt = hdr[3]
    rec = {0: 8, 1: 16, 2: 10, 3: 18}.get(fmt, 8)
    buf = bytearray(party)
    lvs = [struct.unpack_from('<H', buf, k * rec + 2)[0] for k in range(cnt) if (k + 1) * rec <= len(buf)]
    if not lvs:
        return bytes(buf)
    lo, hi = min(lvs), max(lvs)
    for k, lv in enumerate(lvs):
        if hi == lo:
            new_lv = target_max if k == len(lvs) - 1 else target_min
        else:
            frac = (lv - lo) / (hi - lo)
            new_lv = int(round(target_min + frac * (target_max - target_min)))
        new_lv = max(1, min(100, new_lv))
        struct.pack_into('<H', buf, k * rec + 2, new_lv)
    return bytes(buf)


def patch_encounter_file(raw: bytes, spec: dict, lut: BB2Lookup) -> bytes:
    """Rewrite specified encounter method slots across all seasons (1 or 4) of an a/1/2/7 file.
    Supports optional per-season overrides via spec['season_methods']['0'..'3'].
    """
    buf = bytearray(raw)
    assert len(buf) in (232, 928), f'Unexpected encounter file length {len(buf)}'
    seasons = len(buf) // 232
    method_meta = {name: (off, count) for name, off, count, _ in ENC_SLOTS}
    season_overrides = spec.get('season_methods', {})

    for s in range(seasons):
        s_methods = dict(spec.get('methods', {}))
        if str(s) in season_overrides:
            s_methods.update(season_overrides[str(s)])
        for method_name, entries in s_methods.items():
            if method_name not in method_meta:
                raise KeyError(f'Unknown encounter method: {method_name!r}')
            off, count = method_meta[method_name]
            assert len(entries) == count, f'{spec.get("name")} s={s} {method_name}: expected {count} slots, got {len(entries)}'
            base = s * 232 + off
            for idx, e in enumerate(entries):
                sp_id = lut.rom_species(e['species'])
                form = int(e.get('form', 0))
                sp_word = (sp_id & 0x7FF) | ((form & 0x1F) << 11)
                lv_min = int(e['min'])
                lv_max = int(e['max'])
                assert 1 <= lv_min <= lv_max <= 100
                struct.pack_into('<HBB', buf, base + idx * 4, sp_word, lv_min, lv_max)
    return bytes(buf)


def build_tm_move_map(rom: ndspy.rom.NintendoDSRom) -> dict[int, int]:
    """Return {tm_item_id: move_id} for TM01..TM199 + HM01..HM07 (standard BW2 + BB2 v1.1.0/Def extended TMs)."""
    # Standard BW2 ARM9 TM table (101 u16s):
    #   indices 0..91  -> TM01..TM92 (item IDs 328..419)
    #   indices 92..97 -> HM01..HM06 (item IDs 420..425)
    #   indices 98..100 -> TM93..TM95 (item IDs 618..620: Wild Charge, Rock Smash, Snarl)
    # BB2 v1.1.0 + Definitive v1.1.0.5 extended ARM9 TM table (8-byte records <HHHH):
    #   TM96..TM199 (item IDs 1024..1127) + HM07 (item ID 1178 = Rock Climb).
    a9 = bytes(rom.arm9)
    pat = struct.pack('<5H', 468, 337, 473, 347, 46)
    pos = a9.find(pat)
    tm_to_move: dict[int, int] = {}
    if pos != -1:
        for i in range(92):
            tm_to_move[328 + i] = struct.unpack_from('<H', a9, pos + i * 2)[0]
        for i in range(6):
            tm_to_move[420 + i] = struct.unpack_from('<H', a9, pos + (92 + i) * 2)[0]
        for i in range(3):
            tm_to_move[618 + i] = struct.unpack_from('<H', a9, pos + (98 + i) * 2)[0]
    for iid, mid, _tm_num, _tml_idx in build_ext_tm_entries(rom):
        tm_to_move[iid] = mid
    return tm_to_move


PROTECTED_ITEM_SUFFIXES = ('ite', 'ite x', 'ite y', 'ite z', 'ite g', 'plate', 'stone', 'mail', 'incense')
PROTECTED_ITEM_EXACT = {
    'townmap', 'bicycle', 'dexnav', 'keystone', 'colressmchn', 'dnasplicers', 'permit',
    'prisonbottle', 'tealmask', 'droppeditem', 'oaksletter', 'infrarecandy', 'masterball',
    'hm01', 'hm02', 'hm03', 'hm04', 'hm05', 'hm06', 'reinsofunity', 'adamantcrystal',
    'lustrousglobe', 'rustedshield', 'rustedsword', 'ovalcharm', 'shinycharm',
    # Law 12a Player Item Preservation: never overwrite unique held items on the ground!
    'brightpowder', 'stickybarb', 'gripclaw', 'smokeball', 'quickclaw', 'kingsrock', 'razorfang',
    'leftovers', 'blacksludge', 'eviolite', 'rockyhelmet', 'lightclay', 'widelens', 'scopelens',
    'expertbelt', 'muscleband', 'wiseglasses', 'lifeorb', 'focussash', 'shellbell',
    'choiceband', 'choicespecs', 'choicescarf', 'assaultvest', 'heavydutyboots',
    'weaknesspolicy', 'safetygoggles', 'airballoon', 'flameorb', 'toxicorb', 'ejectbutton',
    'redcard', 'shedshell', 'floatstone', 'ringtarget', 'metronome', 'soothebell', 'destinyknot',
    'luckyegg', 'expshare', 'amuletcoin', 'cleanse tag',
}


def is_protected_item_name(name: str) -> bool:
    nk = norm_key(name)
    if nk in PROTECTED_ITEM_EXACT:
        return True
    low = name.strip().lower()
    if low.startswith('hm0'):
        return True
    if any(low.endswith(s) for s in PROTECTED_ITEM_SUFFIXES) and nk not in ('eviolite', 'hardstone', 'floatstone', 'everstone'):
        return True
    return False


def patch_script_items(n056: ndspy.narc.NARC, items: list[dict], lut: BB2Lookup) -> int:
    """In-place, 100% byte-length-preserving patching of ground itemballs (1240),
    hidden items (1241), and Johto script_gift_28 items inside a/0/5/6.

    Asserts exact opcode signature, exact expected_old item match, and refuses to
    overwrite any Key Item, HM, Mega/G-Max Stone, Plate, or Evolution Stone.
    """
    modified_files: dict[int, bytearray] = {}
    swap_old: list[str] = []
    swap_new: list[str] = []
    count = 0
    for entry in items:
        kind = entry['kind']
        fid = int(entry['script_file'])
        expected_old = entry['expected_old']
        new_item = entry['new_item']
        new_qty = int(entry.get('new_qty', 1))
        assert 1 <= new_qty <= 99, f'Invalid qty {new_qty} for {entry}'
        if entry.get('mega_swap'):
            swap_old.append(norm_key(expected_old))
            swap_new.append(norm_key(new_item))
        else:
            assert (not is_protected_item_name(expected_old)) or (norm_key(expected_old) == norm_key(new_item)), (
                f'Refusing to overwrite protected item {expected_old!r} in {entry}'
            )
        old_id = lut.item_id(expected_old)
        new_id = lut.item_id(new_item)

        if fid not in modified_files:
            modified_files[fid] = bytearray(n056.files[fid])
        buf = modified_files[fid]

        if kind == 'overworld_ball':
            idx = int(entry['entry_idx'])
            rel = struct.unpack_from('<I', buf, idx * 4)[0]
            off = (idx + 1) * 4 + rel
            assert buf[off:off + 6] == b'\x2e\x00\x28\x00\x0c\x80', f'Bad ball sig at 1240[{idx}]'
            assert buf[off + 8:off + 12] == b'\x28\x00\x0d\x80', f'Bad ball qty sig at 1240[{idx}]'
            cur_id = struct.unpack_from('<H', buf, off + 6)[0]
            assert cur_id == old_id, f'1240[{idx}] expected {expected_old}({old_id}), found {cur_id}'
            struct.pack_into('<H', buf, off + 6, new_id)
            struct.pack_into('<H', buf, off + 12, new_qty)
            count += 1
        elif kind == 'hidden_item':
            idx = int(entry['entry_idx'])
            rel = struct.unpack_from('<I', buf, idx * 4)[0]
            off = (idx + 1) * 4 + rel
            assert buf[off:off + 6] == b'\x2e\x00\x2a\x00\x00\x80', f'Bad hidden sig at 1241[{idx}]'
            assert buf[off + 8:off + 12] == b'\x2a\x00\x01\x80', f'Bad hidden qty sig at 1241[{idx}]'
            cur_id = struct.unpack_from('<H', buf, off + 6)[0]
            assert cur_id == old_id, f'1241[{idx}] expected {expected_old}({old_id}), found {cur_id}'
            struct.pack_into('<H', buf, off + 6, new_id)
            struct.pack_into('<H', buf, off + 12, new_qty)
            count += 1
        elif kind == 'script_gift_28':
            off = int(entry['offset'])
            assert buf[off:off + 4] == b'\x28\x00\x00\x80', f'Bad gift_28 sig at {fid}@0x{off:x}'
            assert buf[off + 6:off + 10] == b'\x28\x00\x01\x80', f'Bad gift_28 qty sig at {fid}@0x{off:x}'
            cur_id = struct.unpack_from('<H', buf, off + 4)[0]
            assert cur_id == old_id, f'script {fid}@0x{off:x} expected {expected_old}({old_id}), found {cur_id}'
            struct.pack_into('<H', buf, off + 4, new_id)
            struct.pack_into('<H', buf, off + 10, new_qty)
            count += 1
        elif kind == 'script_gift_28_800c':
            off = int(entry['offset'])
            assert buf[off:off + 4] == b'\x28\x00\x0c\x80', f'Bad gift_28_800c sig at {fid}@0x{off:x}'
            assert buf[off + 6:off + 10] == b'\x28\x00\x0d\x80', f'Bad gift_28_800c qty sig at {fid}@0x{off:x}'
            cur_id = struct.unpack_from('<H', buf, off + 4)[0]
            assert cur_id == old_id, f'script {fid}@0x{off:x} expected {expected_old}({old_id}), found {cur_id}'
            struct.pack_into('<H', buf, off + 4, new_id)
            struct.pack_into('<H', buf, off + 10, new_qty)
            count += 1
        else:
            raise ValueError(f'Unknown economy_items kind: {kind!r}')

    assert sorted(swap_old) == sorted(swap_new), (
        f'Unbalanced mega_swap entries: old={sorted(swap_old)} != new={sorted(swap_new)}'
    )

    for fid, buf in modified_files.items():
        n056.files[fid] = bytes(buf)
    return count


def disable_infinite_repel_script(n056: ndspy.narc.NARC) -> None:
    """In-place, 100% byte-length-preserving removal of BB2's Infinite Repel option
    from the Xtransceiver QoL common script a/0/5/6[1286] (keeps Auto Run & Close).

    - Replaces 0x0304..0x030F (`CmpVar 0x5011, 1; JumpIf EQ +14`) with
      `Jump +0x1D` + 6B zero pad (landing cleanly on `0x0327: ListMenuAdd "Close"`),
      hiding the Infinite Repel menu option from Xtransceiver WITHOUT clobbering
      EventWork 0x5011 if the player unlocked & enabled Infinite Repel via the
      Aspertia Home Wii + SELECT Quick Menu.
    - Replaces 0x0391..0x0396 (`SetVar 0x5011 = 1`) with `SetVar 0x5011 = 0` as defense-in-depth.
    """
    buf = bytearray(n056.files[1286])
    assert len(buf) == 949, f'Unexpected a/0/5/6[1286] length {len(buf)} != 949'
    exp_head = bytes.fromhex('19 00 11 50 01 00 1F 00 01 0E 00 00')
    assert bytes(buf[0x0304:0x0310]) == exp_head, (
        f'Unexpected a/0/5/6[1286]@0x0304 bytes: {buf[0x0304:0x0310].hex()}'
    )
    assert bytes(buf[0x0327:0x032F]) == bytes.fromhex('AF 00 05 00 FF FF 02 00'), (
        f'Unexpected Close ListMenuAdd at 0x0327: {buf[0x0327:0x032F].hex()}'
    )
    assert bytes(buf[0x0391:0x0397]) == bytes.fromhex('28 00 11 50 01 00'), (
        f'Unexpected SetVar 0x5011=1 at 0x0391: {buf[0x0391:0x0397].hex()}'
    )
    # Jump +0x1D -> 0x030A + 0x1D = 0x0327 (6B) + 6B dead pad (preserves Var 0x5011 if unlocked via Wii)
    buf[0x0304:0x0310] = bytes.fromhex('1E 00 1D 00 00 00 00 00 00 00 00 00')
    # Defense-in-depth: Xtransceiver never sets Var 0x5011 = 1
    buf[0x0391:0x0397] = bytes.fromhex('28 00 11 50 00 00')
    n056.files[1286] = bytes(buf)


RED_DEFEATED_FLAG = 0x3211  # trainer 834's own defeat flag in the extended EVNT bank


def record_red_victory(n056: ndspy.narc.NARC) -> None:
    """Make Mt. Silver Red's script (a/0/5/6[1293]) also set his permanent defeat flag.

    Its original flag 0x0AFA hides Red for the day. Midnight clears 0x0AA0..0x0B03, so
    the Lv 100 cap and Unwritten's postgame cannot depend on it. The new command replaces
    a half-second pause so the script keeps its length.
    """
    buf = bytearray(n056.files[1293])
    assert len(buf) == 121, f'Unexpected a/0/5/6[1293] length {len(buf)} != 121'
    # FlagSet 0x0AFA, then a 30-frame wait on the black screen
    assert buf[0x57:0x5F] == bytes.fromhex('23 00 FA 0A 03 00 1E 00'), 'Unexpected victory commands in Red script'
    struct.pack_into('<HH', buf, 0x5B, 0x23, RED_DEFEATED_FLAG)
    n056.files[1293] = bytes(buf)


FLOCCESY_BIANCA_GIFT = 'Amulet Coin'
FLOCCESY_BIANCA_LINES = {  # a/0/0/3[651], Floccesy Town's text bank
    24: "I'm sorry![PAGE]\nProfessor Juniper wanted you to\nhave this, and I almost forgot![PAGE]\nHere you go!",
    26: "That's an Amulet Coin! If a Pokémon\nholding it joins a Trainer battle,[PAGE]\nyou'll win double the prize money!",
    27: "Poké Balls and Potions add up fast,\nso this should really help![PAGE]\nIt's a little thank-you from the\nProfessor for filling the Pokédex!",
}


def replace_bianca_habitat_upgrade(n056: ndspy.narc.NARC, n003: ndspy.narc.NARC, lut: BB2Lookup) -> None:
    """Byte-length-preserving swap of Bianca's Floccesy Town Habitat List upgrade (a/0/5/6[878]) for an item.

    Boundless already opens the Pokédex on the Habitat List, so the upgrade did nothing. The
    jingle, "Pokédex was upgraded" box and PokemonDexEnableHabitatList become the standard
    item gift (0x8000 item, 0x8001 count, RTCallGlobal 2805), the "hear my explanation
    again?" prompt becomes a jump past its loop, and her lines explain the gift instead.
    """
    buf = bytearray(n056.files[878])
    assert len(buf) == 1852, f'Unexpected a/0/5/6[878] length {len(buf)} != 1852'
    upgrade = bytes.fromhex('A6 00 80 08 34 00 19 00 00 00 A8 00 4B 00 36 00 D0 02')
    assert bytes(buf[0x0472:0x0484]) == upgrade, f'Unexpected Habitat List upgrade at 0x0472: {buf[0x0472:0x0484].hex()}'
    assert bytes(buf[0x049C:0x04A2]) == bytes.fromhex('47 00 10 80 09 00'), (
        f'Unexpected YesNoWindow at 0x049C: {buf[0x049C:0x04A2].hex()}'
    )
    assert bytes(buf[0x04EE:0x04F0]) == bytes.fromhex('3F 00'), f'Unexpected loop exit at 0x04EE: {buf[0x04EE:0x04F0].hex()}'
    buf[0x0472:0x0484] = struct.pack('<HHHHHHHHH', 0x28, 0x8000, lut.item_id(FLOCCESY_BIANCA_GIFT),
                                     0x28, 0x8001, 1, 0x1C, 2805, 0x00)
    # Jump: 0x049C + 6 + 0x4C = 0x04EE (MessageWindowCloseAll after the explanation loop)
    buf[0x049C:0x04A2] = struct.pack('<Hi', 0x1E, 0x04EE - 0x04A2)
    n056.files[878] = bytes(buf)
    n003.files[651] = patch_gen5_dialogue_table(bytes(n003.files[651]), FLOCCESY_BIANCA_LINES)


def patch_early_journey(scripts, text, actors, lut):
    """Keep original entry offsets and use the existing rescue and gift flags."""
    gate = bytearray(scripts.files[876])
    assert gate[0xae:0xbe] == bytes.fromhex('2a00008011002a00018001001c00f50a')
    struct.pack_into('<HHHH', gate, 0xb2, lut.item_id('Oran Berry'), 0x2a, 0x8001, 6)
    scripts.files[876] = bytes(gate)
    route = bytearray(scripts.files[874])
    assert route[0x540:0x560] == bytes.fromhex('09000080090001802a0000809b002a00018005001c00f50a0a0001800a000080')
    route[0x540:0x560] = struct.pack('<Hi', 0x1e, 26) + bytes(26)
    scripts.files[874] = bytes(route)

    def jump(src, dest):
        return struct.pack('<Hi', 0x1e, dest - src - 6)

    def unless(src, dest):
        return struct.pack('<HBi', 0x1f, 0xff, dest - src - 7)

    # Owner's first thank-you and subsequent visits use separate message paths.
    ranch = bytearray(scripts.files[890])
    assert ranch[0xbf2:0xbfc] == bytes.fromhex('2300e2011e0051000000')
    assert ranch[0xc25:0xc33] == bytes.fromhex('3d00000425000000000032003e00')
    ranch[0xbf6:0xbfc] = jump(0xbf6, len(ranch))
    for slot in range(6):
        ranch.extend(struct.pack('<4H', 0xfd, slot, 30, 1))
    ranch.extend(jump(len(ranch), 0xc4d))
    ranch[0xc25:0xc2b] = jump(0xc25, len(ranch))
    ranch.extend(struct.pack('<9H', 0xfc, 0x8010, 0, 9, 0x8010, 8, 220, 0x11, 4))
    ranch.extend(unless(len(ranch), len(ranch) + 7 + 16))
    for line in (51, 37):
        ranch.extend(struct.pack('<5H', 0x3d, 0x400, line, 0, 0))
        ranch.extend(jump(len(ranch), 0xc2f))
    scripts.files[890] = bytes(ranch)

    # Keep Dawn's existing battle, blackout, costume and rematch guards intact.
    studio = bytearray(scripts.files[1132])
    assert studio[0xedf:0xeed] == bytes.fromhex('3c00000443002600000000003f00')
    assert studio[0xf68:] == bytes.fromhex('30002f000200')
    ask = studio[0xedf:0xeeb]
    studio[0xedf:0xee5] = jump(0xedf, len(studio))
    studio.extend(struct.pack('<6H', 0x10, 0x3113, 8, 1, 0x11, 1))
    missing = len(studio)
    studio.extend(bytes(7))
    studio.extend(ask)
    studio.extend(struct.pack('<8H', 0x47, 0x8010, 9, 0x8010, 8, 0, 0x11, 1))
    declined = len(studio)
    studio.extend(bytes(7))
    studio.extend(jump(len(studio), 0xeeb))
    studio[missing:missing + 7] = unless(missing, len(studio))
    studio.extend(struct.pack('<7H', 0x3d, 0x400, 71, 0, 0, 0x32, 0x3e))
    studio.extend(jump(len(studio), 0xf68))
    studio[declined:declined + 7] = unless(declined, len(studio))
    studio.extend(struct.pack('<H', 0x3f))
    studio.extend(jump(len(studio), 0xf68))
    scripts.files[1132] = bytes(studio)

    lines = {
        173: {13: "Press X to open your menu.[PAGE]\nThe Wii can unlock Infinite Repel\nfor your SELECT menu.[PAGE]\nNow go find Bianca!"},
        602: {2: "Six Oran Berries, one for each\nmember of a full team![PAGE]\nGive one to a Pokémon to hold.\nIt'll eat it when its HP runs low."},
        601: {26: "Wait! Did you give your Pokémon\nan Oran Berry to hold?",
              27: "The Berries from the gate can\nhelp you out in a battle.",
              28: "A Pokémon eats its Oran Berry\nwhen its HP drops to half or less.[PAGE]\nThat gives it 10 HP back!"},
        315: {36: "Thanks for finding Herdier!\nLet me groom your team.[PAGE]\nThere! That should bring you\na little closer together.",
              37: "Your lead Pokémon could use\na little more time with you.[PAGE]\nTry walking together. Have it\nhold a Soothe Bell, too!",
              51: "Your lead Pokémon really trusts\nyou! I can tell you're close."},
        200: {34: "Pikachu's already striking poses![PAGE]\nDawn's outside by the entrance.\nTalk to her when you're ready\nto battle."},
        198: {67: "I'm Dawn, from Twinleaf Town!\nI saw you in the movie![PAGE]\nMy team is pretty tough!\nAre you prepared?",
              71: "The staff inside the soundstage\nhave a gift for new stars.[PAGE]\nCome see me after you get it!"},
    }
    for bank, changes in lines.items():
        text.files[bank] = patch_gen5_dialogue_table(bytes(text.files[bank]), changes)

    exterior = bytearray(actors.files[192])
    dawn = 8 + exterior[4] * 20 + 38 * 36
    assert struct.unpack_from('<H', exterior, dawn + 10)[0] == 39
    assert struct.unpack_from('<HH', exterior, dawn + 28) == (18, 46)
    struct.pack_into('<HH', exterior, dawn + 28, 18, 21)
    actors.files[192] = bytes(exterior)

    field = bytearray(actors.files[560])
    assert field[4:6] == bytes((19, 26))
    for index, script, motion, facing, sight, x, z in (
        (4, 3173, 16, 2, 1, 165, 655),
        (5, 3174, 17, 3, 2, 169, 660),
        (6, 3176, 16, 2, 1, 168, 649),
        (15, 7005, 0, 1, 0, 167, 648),
    ):
        off = 8 + field[4] * 20 + index * 36
        assert struct.unpack_from('<H', field, off + 10)[0] == script
        struct.pack_into('<H', field, off + 4, motion)
        struct.pack_into('<HH', field, off + 12, facing, sight)
        struct.pack_into('<HH', field, off + 20, 0, 0)
        struct.pack_into('<HH', field, off + 28, x, z)
    actors.files[560] = bytes(field)


def encode_gen5_dialogue_codes(text: str) -> list[int]:
    """Encode plain dialogue text with \\n, [SCROLL], and [PAGE] tags into Gen 5 UTF-16 codewords."""
    codes: list[int] = []
    i = 0
    n = len(text)
    while i < n:
        if text.startswith('[PAGE]', i):
            codes.extend((0xF000, 0xBE01, 0x0000))
            i += 6
        elif text.startswith('[SCROLL]', i):
            codes.extend((0xF000, 0xBE00, 0x0000))
            i += 8
        elif text.startswith('[HILBERT]', i):
            codes.extend((0xF000, 0x0100, 0x0001, 0x0006))
            i += 9
        elif text.startswith('[ROSA]', i):
            codes.extend((0xF000, 0x0100, 0x0001, 0x0007))
            i += 6
        elif text[i] == '\n':
            codes.append(0xFFFE)
            i += 1
        else:
            codes.append(ord(text[i]))
            i += 1
    codes.append(0xFFFF)
    return codes


def patch_gen5_dialogue_table(raw: bytes, replacements: dict[int, str | list[int]]) -> bytes:
    """Replace or append specific strings in a single-section Gen 5 text container (a/0/0/2, a/0/0/3),
    preserving every untouched string verbatim and encrypting patched/appended strings cleanly."""
    sec_cnt, str_cnt, _, unk, sec_off = struct.unpack_from('<HHIII', raw, 0)
    assert sec_cnt == 1 and sec_off == 16, f'Unexpected Gen 5 text header: sec_cnt={sec_cnt}, sec_off={sec_off}'
    new_str_cnt = max(str_cnt, (max(replacements) + 1) if replacements else str_cnt)
    entries: list[tuple[bytes, int, int]] = []
    for i in range(new_str_cnt):
        if i in replacements or i >= str_cnt:
            val = replacements.get(i, '')
            if isinstance(val, list):
                assert val and val[-1] == 0xFFFF, f'Raw Gen 5 codeword list for idx {i} missing 0xFFFF terminator'
                codes = val
            else:
                codes = encode_gen5_dialogue_codes(val)
            n_codes = len(codes)
            key = (0x2983 * (i + 3)) & 0xFFFF
            enc = []
            for c in codes:
                enc.append(c ^ key)
                key = ((key << 3) | (key >> 13)) & 0xFFFF
            blob = struct.pack(f'<{n_codes}H', *enc)
            entries.append((blob, n_codes, 0))
        else:
            off, length, flags = struct.unpack_from('<IHH', raw, sec_off + 4 + i * 8)
            pos = sec_off + off
            entries.append((raw[pos : pos + length * 2], length, flags))

    header_table_sz = 4 + new_str_cnt * 8
    cur_off = header_table_sz
    table_buf = bytearray()
    str_buf = bytearray()
    for blob, length, flags in entries:
        table_buf.extend(struct.pack('<IHH', cur_off, length, flags))
        str_buf.extend(blob)
        cur_off += len(blob)
    sec_sz = header_table_sz + len(str_buf)
    out = bytearray(struct.pack('<HHIII', sec_cnt, new_str_cnt, sec_sz, unk, sec_off))
    out.extend(struct.pack('<I', sec_sz))
    out.extend(table_buf)
    out.extend(str_buf)
    return bytes(out)


def _decrypt_gen5_entry_codes(raw: bytes, sec_off: int, idx: int) -> list[int]:
    """Decrypt string `idx` from a single-section Gen 5 text container into raw u16 codewords (incl. 0xFFFF)."""
    off, length, _ = struct.unpack_from('<IHH', raw, sec_off + 4 + idx * 8)
    assert length >= 1, f'Empty Gen 5 text entry at idx {idx}'
    words = struct.unpack_from(f'<{length}H', raw, sec_off + off)
    key = words[-1] ^ 0xFFFF
    codes = [0] * length
    for j in range(length - 1, -1, -1):
        codes[j] = words[j] ^ key
        key = ((key >> 3) | (key << 13)) & 0xFFFF
    assert codes[-1] == 0xFFFF
    return codes


# Per-trainer overrides for Vol. II victory_item reward dialogue (a/0/8/9, a/0/9/0, a/0/0/2[381]).
# In BW2's shared trainer script (a/0/5/6[1239]), any non-healer overworld trainer with a/0/9/1[18..19] != 0
# displays msg_type 15 (with trailing [PAGE]) before granting the prize item, then msg_type 16 (no trailing
# [PAGE]) both immediately after the prize and whenever the player talks to them again.
_REWARD_MT15_TEMPLATES: dict[int, str] = {
    1109: "Tch... Fine, take this {item}!\nJust stay out of our way![PAGE]",
}
# Speaker-neutral mt=16 choices for double trainers whose mt=5 line names one partner or has a "Name: " prefix
# (both partners share mt=16 after battle when hdr[18..19] != 0).
_REWARD_MT16_USE_MT: dict[int, int] = {
    274: 9,   # Twins Sola & Ana
    291: 9,   # Backers Cleo & Rio (mt=5 mentions "Rio"; mt=9 works for both)
}
_REWARD_MT16_TEXT: dict[int, str] = {
    1074: "Even though we teamed up together,\nwe still lost...",
    1107: "You're really strong!\nOur Bug Pokémon lost--what a shame.",
    1265: "Thank you for the awe-inspiring\nbattle! Bye!",
    1266: "It seems your power is impossible\nto predict!",
}


def _strip_speaker_prefix_codes(codes: list[int]) -> list[int]:
    """Strip a leading 'Name: ' prefix from decrypted Gen 5 codewords when reusing a double-trainer line."""
    colon = ord(':')
    space = ord(' ')
    limit = min(len(codes) - 2, 16)
    for k in range(1, limit):
        if codes[k] == colon and codes[k + 1] == space:
            # Verify prefix is pure printable ASCII/Latin letters before ':'
            if all(0x20 < c < 0x100 for c in codes[:k]):
                return codes[k + 2 :]
    return codes


def patch_trainer_reward_dialogue(
    raw_089: bytes,
    raw_090: bytes,
    raw_381: bytes,
    n091: ndspy.narc.NARC,
    lut: BB2Lookup,
) -> tuple[bytes, bytes, bytes, list[int]]:
    """Populate missing msg_type 15 (pre-reward) and 16 (post-reward) entries in a/0/8/9, a/0/9/0,
    and a/0/0/2[381] for every overworld trainer with a non-zero victory_item (a/0/9/1[18..19]).

    Matches Boundless Black 2's own Veteran Murphy (tid=142) layout: appends a contiguous block for each
    affected trainer at the end of a/0/8/9 & a/0/0/2[381] and repoints a/0/9/0[tid], leaving all untouched
    trainers and existing indices 0..str_cnt-1 byte-for-byte intact.
    """
    assert len(raw_089) % 4 == 0, f'a/0/8/9[0] length {len(raw_089)} not divisible by 4'
    assert len(raw_090) % 2 == 0, f'a/0/9/0[0] length {len(raw_090)} not divisible by 2'
    sec_cnt, str_cnt, _, _, sec_off = struct.unpack_from('<HHIII', raw_381, 0)
    assert sec_cnt == 1 and sec_off == 16, f'Unexpected a/0/0/2[381] header: sec_cnt={sec_cnt}, sec_off={sec_off}'
    assert str_cnt == len(raw_089) // 4, (
        f'a/0/0/2[381] string count ({str_cnt}) != a/0/8/9[0] entry count ({len(raw_089) // 4})'
    )

    out_089 = bytearray(raw_089)
    out_090 = bytearray(raw_090)
    appended_codes: dict[int, list[int]] = {}
    patched_tids: list[int] = []
    n_tids = min(len(n091.files), len(raw_090) // 2)

    for tid in range(n_tids):
        hdr = n091.files[tid]
        if len(hdr) < 20:
            continue
        if hdr[16] & 1:
            continue  # Healer takes precedence over prize item in TrainerGetFieldAction (OV36 0x021A6A76)
        reward_id = struct.unpack_from('<H', hdr, 18)[0]
        if reward_id == 0:
            continue

        start_off = struct.unpack_from('<H', raw_090, tid * 2)[0]
        existing: list[tuple[int, int]] = []
        pos = start_off
        while pos + 4 <= len(raw_089):
            e_tid, e_mt = struct.unpack_from('<HH', raw_089, pos)
            if e_tid != tid:
                break
            existing.append((e_mt, pos // 4))
            pos += 4
        if not existing:
            continue  # Non-dialogue slot (e.g. TR3D Challenge-only shadow slots 871..930)

        existing_by_mt = {mt: idx for mt, idx in existing}
        if 15 in existing_by_mt and 16 in existing_by_mt:
            continue  # Already has full reward dialogue (e.g. vanilla Rangers, Breeders, Veteran Murphy)
        if not (set(existing_by_mt) & {0, 2, 3, 5, 7, 9}):
            continue  # Scripted battle with in-battle-only entries [1, 19, 20] (e.g. Shauna 817..819, Diantha 857)

        is_double = (2 not in existing_by_mt) and bool(set(existing_by_mt) & {5, 9})
        item_name = lut.item_names[reward_id]
        mt15_tpl = _REWARD_MT15_TEMPLATES.get(
            tid,
            "You beat both of us!\nHere, take this {item}![PAGE]"
            if is_double
            else "What a great battle!\nHere, take this {item}![PAGE]",
        )
        mt15_text = mt15_tpl.format(item=item_name)
        mt15_codes = encode_gen5_dialogue_codes(mt15_text)

        if tid in _REWARD_MT16_TEXT:
            mt16_codes = encode_gen5_dialogue_codes(_REWARD_MT16_TEXT[tid])
        elif tid in _REWARD_MT16_USE_MT and _REWARD_MT16_USE_MT[tid] in existing_by_mt:
            mt16_codes = _decrypt_gen5_entry_codes(raw_381, sec_off, existing_by_mt[_REWARD_MT16_USE_MT[tid]])
        elif 2 in existing_by_mt:
            mt16_codes = _decrypt_gen5_entry_codes(raw_381, sec_off, existing_by_mt[2])
        elif 5 in existing_by_mt:
            mt16_codes = _strip_speaker_prefix_codes(_decrypt_gen5_entry_codes(raw_381, sec_off, existing_by_mt[5]))
        elif 9 in existing_by_mt:
            mt16_codes = _strip_speaker_prefix_codes(_decrypt_gen5_entry_codes(raw_381, sec_off, existing_by_mt[9]))
        else:
            raise ValueError(f'Trainer {tid} has victory_item {item_name!r} but no base post-battle dialogue!')

        new_block: list[tuple[int, list[int]]] = []
        for mt, old_idx in existing:
            if mt == 2 and not is_double:
                continue  # Promoted to mt=16, matching all 149 vanilla reward trainers
            new_block.append((mt, _decrypt_gen5_entry_codes(raw_381, sec_off, old_idx)))
        if 15 not in existing_by_mt:
            new_block.append((15, mt15_codes))
        if 16 not in existing_by_mt:
            new_block.append((16, mt16_codes))

        new_start_off = len(out_089)
        assert new_start_off + len(new_block) * 4 <= 0xFFFC, (
            f'a/0/8/9[0] exceeded u16 byte offset limit while patching tid={tid}'
        )
        struct.pack_into('<H', out_090, tid * 2, new_start_off)
        for mt, codes in new_block:
            new_idx = len(out_089) // 4
            out_089.extend(struct.pack('<HH', tid, mt))
            appended_codes[new_idx] = codes
        patched_tids.append(tid)

    patched_381 = patch_gen5_dialogue_table(raw_381, appended_codes) if appended_codes else raw_381
    return bytes(out_089), bytes(out_090), patched_381, patched_tids


# =============================================================================
# Pokédex Habitat List (a/2/9/6[0..57]) & Area Detail Map (a/1/7/6[0..1246])
# =============================================================================
# BB2 form-slot run table (matches sBb2DexFormRuns in bb2_ui.c):
# (species, form_start, form_count, slot_base) -> one-based habitat ID = 1086 + slot_base + (form - form_start)
BB2_DEX_FORM_RUNS: tuple[tuple[int, int, int, int], ...] = (
    (19, 1, 1, 0), (20, 1, 1, 1), (25, 1, 14, 2), (26, 1, 1, 16),
    (27, 1, 1, 17), (28, 1, 1, 18), (37, 1, 1, 19), (38, 1, 1, 20),
    (50, 1, 1, 21), (51, 1, 1, 22), (52, 1, 2, 23), (53, 1, 1, 25),
    (58, 1, 1, 26), (59, 1, 1, 27), (74, 1, 1, 28), (75, 1, 1, 29),
    (76, 1, 1, 30), (77, 1, 1, 31), (78, 1, 1, 32), (79, 1, 1, 33),
    (80, 1, 1, 34), (83, 1, 1, 35), (88, 1, 1, 36), (89, 1, 1, 37),
    (100, 1, 1, 38), (101, 1, 1, 39), (103, 1, 1, 40), (105, 1, 1, 41),
    (110, 1, 1, 42), (122, 1, 1, 43), (128, 1, 3, 44), (144, 1, 1, 47),
    (145, 1, 1, 48), (146, 1, 1, 49), (157, 1, 1, 50), (194, 1, 1, 51),
    (199, 1, 1, 52), (211, 1, 1, 53), (215, 1, 1, 54), (222, 1, 1, 55),
    (263, 1, 1, 56), (264, 1, 1, 57), (483, 1, 1, 58), (484, 1, 1, 59),
    (493, 17, 1, 60), (503, 1, 1, 61), (549, 1, 1, 62), (550, 2, 1, 63),
    (554, 1, 1, 64), (555, 2, 1, 65), (562, 1, 1, 66), (570, 1, 1, 67),
    (571, 1, 1, 68), (618, 1, 1, 69), (628, 1, 1, 70),
    (712, 2, 1, 71), (716, 1, 4, 72), (717, 1, 5, 76), (718, 1, 4, 81),
    (723, 1, 1, 85), (724, 1, 2, 86), (761, 1, 1, 88), (830, 1, 1, 89),
    (868, 1, 1, 90), (875, 1, 1, 91), (876, 1, 1, 92), (877, 1, 1, 93),
    (885, 1, 19, 94), (928, 1, 7, 113), (929, 1, 3, 120), (930, 1, 3, 123),
    (941, 1, 2, 126), (951, 1, 1, 128), (958, 1, 1, 129), (962, 1, 1, 130),
    (970, 1, 17, 131), (975, 1, 1, 148), (1008, 1, 3, 149), (1011, 1, 1, 152),
    (1030, 1, 1, 153), (1048, 1, 2, 154), (1051, 1, 3, 156), (1054, 1, 2, 159),
    (1065, 1, 1, 161),
)


def bb2_dex_habitat_file_id(species: int, form: int, n_files: int = 1247) -> int:
    """Both games subtract one from the species or form ID when reading a/1/7/6."""
    if form > 0:
        for sp, f_start, f_cnt, s_base in BB2_DEX_FORM_RUNS:
            if sp == species and f_start <= form < f_start + f_cnt:
                fid = 1085 + s_base + (form - f_start)
                if fid < n_files:
                    return fid
                break
    return species - 1


# Exact 58-entry Unova Pokédex Habitat List mapping: a/2/9/6[hidx] -> (place_name_id, label, enc_ids)
HABITAT_ENC_MAP: dict[int, tuple[int, str, tuple[int, ...]]] = {
    0: (17, 'Route 4', (104, 105)),
    1: (28, 'Route 15', (124,)),
    2: (126, 'Route 21', (134,)),
    3: (137, 'Clay Tunnel / Underground Ruins', (84, 85, 86, 87, 88, 89, 90, 91, 92)),
    4: (38, 'Twist Mountain', (23, 24, 25, 26)),
    5: (67, 'Village Bridge', (97,)),
    6: (39, 'Dragonspiral Tower', (27, 28, 29, 30)),
    7: (136, 'Relic Passage', (81, 82, 83)),
    8: (29, 'Route 16', (125,)),
    9: (18, 'Route 5', (106,)),
    10: (68, 'Marvelous Bridge', (98,)),
    11: (70, 'Abundant Shrine', (123,)),
    12: (42, 'Undella Town', (132,)),
    13: (19, 'Route 6', (107,)),
    14: (71, 'Undella Bay', (43,)),
    15: (53, 'Wellspring Cave', (102, 103)),
    16: (147, 'Nature Preserve', (95,)),
    17: (31, 'Route 18', (127,)),
    18: (61, 'Giant Chasm', (32, 33, 34, 35, 36)),
    19: (20, 'Route 7', (111,)),
    20: (134, 'Victory Road', (71, 72, 73, 74, 75, 76, 77, 78, 79, 80)),
    21: (35, 'Relic Castle', (12, 13, 14, 15, 16, 17, 18, 19)),
    22: (6, 'Striaton City', (0,)),
    23: (124, 'Route 19', (128,)),
    24: (117, 'Aspertia City', (3,)),
    25: (21, 'Route 8', (116,)),
    26: (130, 'Floccesy Ranch', (44, 45)),
    27: (133, 'Strange House', (61, 62, 63, 64, 65, 66, 67, 68, 69, 70)),
    28: (125, 'Route 20', (129,)),
    29: (118, 'Virbank City', (4,)),
    30: (129, 'Castelia Sewers', (37, 38, 39, 40, 41)),
    31: (22, 'Route 9', (118,)),
    32: (131, 'Virbank Complex', (46, 47)),
    33: (63, 'P2 Laboratory', (42,)),
    34: (8, 'Castelia City', (1,)),
    35: (33, 'Pinwheel Forest', (8, 9)),
    36: (119, 'Humilau City', (5,)),
    37: (132, 'Reversal Mountain', (48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60)),
    38: (32, 'Dreamyard', (6, 7)),
    39: (56, 'Celestial Tower', (112, 113, 114, 115)),
    40: (127, 'Route 22', (130,)),
    41: (34, 'Desert Resort', (10, 11)),
    42: (24, 'Route 11', (119,)),
    43: (30, 'Route 17', (133,)),
    44: (14, 'Route 1', (99,)),
    45: (128, 'Route 23', (131,)),
    46: (57, 'Moor of Icirrus', (117,)),
    47: (25, 'Route 12', (120,)),
    48: (15, 'Route 2', (100,)),
    49: (54, 'Mistralton Cave / Guidance Chamber', (108, 109, 110)),
    50: (26, 'Route 13', (121,)),
    51: (16, 'Route 3', (101,)),
    52: (12, 'Icirrus City', (2,)),
    53: (65, 'Driftveil Drawbridge', (96,)),
    54: (141, 'Seaside Cave', (93, 94)),
    55: (72, 'Lostlorn Forest', (126,)),
    56: (27, 'Route 14', (122,)),
    57: (37, 'Chargestone Cave', (20, 21, 22)),
}

_ENC_RATE_OFF = {
    'grass': 0, 'dark_grass': 1, 'shimmering_grass': 2,
    'surf': 3, 'rippling_surf': 4, 'super_rod': 5, 'rippling_rod': 6,
}
_ENC_HAB_CAT = {
    'grass': 0, 'dark_grass': 0, 'shimmering_grass': 0,
    'surf': 1, 'rippling_surf': 1, 'super_rod': 2, 'rippling_rod': 2,
}
_ENC_AREA_BIT = {
    'grass': 0, 'dark_grass': 1, 'shimmering_grass': 2,
    'surf': 3, 'rippling_surf': 4, 'super_rod': 5, 'rippling_rod': 6,
}


def build_habitat_file(eids: tuple[int, ...] | list[int], n127: ndspy.narc.NARC, icon_u16: int) -> bytes:
    """Build one a/2/9/6[0..57] Pokédex Habitat List binary directly from patched a/1/2/7."""
    pres: dict[int, list[int]] = {}
    forms: dict[int, list[set[int]]] = {}
    for eid in sorted(eids):
        raw = n127.files[eid]
        if len(raw) not in (232, 928):
            continue
        n_s = len(raw) // 232
        for s in range(4):
            base = (s if n_s == 4 else 0) * 232
            for mn, off, cnt, _ in ENC_SLOTS:
                if raw[base + _ENC_RATE_OFF[mn]] == 0:
                    continue
                cat = _ENC_HAB_CAT[mn]
                for k in range(cnt):
                    w = struct.unpack_from('<H', raw, base + off + k * 4)[0]
                    sp = w & 0x7FF
                    fm = (w >> 11) & 0x1F
                    if sp == 0:
                        continue
                    if sp not in pres:
                        pres[sp] = [0] * 12
                        forms[sp] = [set() for _ in range(12)]
                    pres[sp][s * 3 + cat] = 1
                    # Deerling (585) / Sawsbuck (586) display seasonal form 0..3; others keep lowest form (0 if base present)
                    forms[sp][s * 3 + cat].add(s if sp in (585, 586) else fm)

    f_out = {sp: [min(fs) if fs else 0 for fs in flist] for sp, flist in forms.items()}
    has_cat = [int(any(p[s * 3 + c] for p in pres.values() for s in range(4))) for c in range(3)]
    has_seas = []
    for c in range(3):
        per_s = [frozenset((sp, f_out[sp][s * 3 + c]) for sp, p in pres.items() if p[s * 3 + c]) for s in range(4)]
        has_seas.append(1 if len(set(per_s)) > 1 else 0)

    out = bytearray(bytes(has_seas + has_cat) + struct.pack('<HH', icon_u16, len(pres)))
    for sp in sorted(pres):
        out.extend(struct.pack('<H', sp))
        out.extend(bytes(pres[sp]))
        out.extend(bytes(f_out[sp]))
        out.extend(b'\x00\x00')
    return bytes(out)


def rebuild_pokedex_habitat_narc(n127: ndspy.narc.NARC, n296_base: ndspy.narc.NARC) -> tuple[ndspy.narc.NARC, dict[int, int]]:
    """Rebuild a/2/9/6[0..57] Pokédex Habitat List from patched a/1/2/7, preserving [58..] (DXNV/DXNP/VFLP/PLST) verbatim."""
    n296 = ndspy.narc.NARC(n296_base.save())
    counts: dict[int, int] = {}
    for hidx, (_pid, _name, eids) in HABITAT_ENC_MAP.items():
        icon_u16 = struct.unpack_from('<H', n296_base.files[hidx], 6)[0]
        blob = build_habitat_file(eids, n127, icon_u16)
        n296.files[hidx] = blob
        counts[hidx] = struct.unpack_from('<H', blob, 8)[0]
    return n296, counts


def build_area_files(slot_encs: list[tuple[int, ...]], encounter_files: list[bytes], n_files: int,
                     place_count: int = 85) -> list[bytes]:
    """The Pokédex Area Detail Map files (one per a/1/7/6 id): each season's habitat bits per Town Map slot."""
    masks: dict[int, list[bytearray]] = {}
    for slot_idx, eids in enumerate(slot_encs):
        for eid in eids:
            raw = encounter_files[eid]
            if len(raw) not in (232, 928):
                continue
            n_s = len(raw) // 232
            for s in range(4):
                base = (s if n_s == 4 else 0) * 232
                for mn, off, cnt, _ in ENC_SLOTS:
                    if raw[base + _ENC_RATE_OFF[mn]] == 0:
                        continue
                    bit = 1 << _ENC_AREA_BIT[mn]
                    for k in range(cnt):
                        w = struct.unpack_from('<H', raw, base + off + k * 4)[0]
                        sp = w & 0x7FF
                        fm = (w >> 11) & 0x1F
                        if sp == 0:
                            continue
                        fid = bb2_dex_habitat_file_id(sp, fm, n_files)
                        if fid not in masks:
                            masks[fid] = [bytearray(place_count) for _ in range(4)]
                        masks[fid][s][slot_idx] |= bit

    files = []
    for fid in range(n_files):
        m = masks.get(fid)
        if m is None:
            # Area Unknown: allYear=1, each season has none=1 + zeros
            files.append(b'\x01' + (b'\x01' + bytes(place_count)) * 4)
            continue
        s_blobs = [bytes([0 if any(m[s]) else 1]) + bytes(m[s]) for s in range(4)]
        all_year = 1 if (s_blobs[0] == s_blobs[1] == s_blobs[2] == s_blobs[3]) else 0
        files.append(bytes([all_year]) + b''.join(s_blobs))
    return files


def rebuild_pokedex_area_narc(
    n127: ndspy.narc.NARC,
    n012: ndspy.narc.NARC,
    n085: ndspy.narc.NARC,
    n176_base: ndspy.narc.NARC,
) -> tuple[ndspy.narc.NARC, int]:
    """Rebuild all 1,247 345-byte Pokédex Area Detail Map files (a/1/7/6) directly from patched a/1/2/7."""
    n_files = len(n176_base.files)
    zdata = bytes(n012.files[0])
    tm0 = bytes(n085.files[0])
    assert len(tm0) == 85 * 54, f'Unexpected a/0/8/5[0] length {len(tm0)}'

    # Map place_name_id -> enc_ids (preferring HABITAT_ENC_MAP canonical unions for multi-zone dungeons)
    pid_to_encs: dict[int, tuple[int, ...]] = {pid: eids for _h, (pid, _nm, eids) in HABITAT_ENC_MAP.items()}
    # Resolve each of the 85 Town Map slots -> enc_ids
    slot_encs: list[tuple[int, ...]] = []
    for idx in range(85):
        zid = struct.unpack_from('<H', tm0, idx * 54)[0]
        zrec = zdata[zid * 48 : (zid + 1) * 48]
        pid = zrec[26] | ((zrec[27] & 0x03) << 8)
        slot_encs.append(pid_to_encs.get(pid, ()))

    files = build_area_files(slot_encs, n127.files, n_files)
    n176 = ndspy.narc.NARC(n176_base.save())
    n176.files = files
    unknown = b'\x01' + (b'\x01' + bytes(85)) * 4
    populated = sum(1 for f in files if f != unknown)
    return n176, populated


# =============================================================================
# Law 3: Three-Tier Difficulty Nature / IV / EV Engine (a/0/9/2[1329] 'TR3D')
#   + Legacy Boss Override Sync (a/0/9/2[1272..1328] via AL[4])
# =============================================================================

AL4_BOSS_TR_IDS = 0x02216D20
AL4_BOSS_TR_COUNTS = 0x02216D92
AL4_BOSS_TR_NUM = 57
TR3D_FILE_IDX = 1329
TR3D_MAGIC = b'TR3D'
TR3D_TRAINER_COUNT = 1272
TR3D_STRIDE = 288  # 3 difficulties (Easy=0, Normal=1, Challenge=2) * 6 slots * 16 B

# Story-incompetent trainers (Law 3: intentionally modest/unfocused even late-game)
TR3D_INCOMPETENT_TIDS: frozenset[int] = frozenset({4, 706, 707, 708})  # Bianca (all fights)

# Forced Lv 5 opening starter mirror duel (before the player can catch or buy anything!)
TR3D_OPENING_DUEL_TIDS: frozenset[int] = frozenset({161, 162, 163})  # Aspertia Hugh #1

# Elite-elite-elite Normal Mode apex trainers (Law 3: ONLY these may have at most 1 perfect Ace mon in Normal!)
TR3D_PINNACLE_TIDS: frozenset[int] = frozenset({
    341,   # Unova Champion Iris
    536,   # Unova Champion Iris (Rematch)
    456,   # Cynthia (Undella)
    1261,  # Cynthia (Rematch)
    1243,  # Johto Champion Lance
    1254,  # Hilda (Postgame Apex)
    1255,  # Hilbert (Postgame Apex)
    834,   # Mt. Silver Red (Final Apex)
})

# Iconic cameo & story boss TIDs whose JSON role may say regular/specialist_route/elite_route
TR3D_ICONIC_TIDS: frozenset[int] = frozenset({
    5, 201, 202, 582, 822, 823, 832, 833, 844, 849, 854, 855, 856, 857, 858, 859,
    867, 868, 869, 870, 1083, 1235, 1260, 1262,
})

TR3D_ICONIC_ROLES: frozenset[str] = frozenset({
    'gym_leader', 'rival', 'evil_boss', 'elite_four', 'champion', 'postgame_boss',
})

# Dedicated B2W2 Challenge Mode Gym / E4 / Champion trainer IDs (always battled in Challenge Mode)
TR3D_CHALLENGE_BOSS_TIDS: frozenset[int] = frozenset(range(764, 782))

# Aspertia Trainers' School gauntlet (Law 18a opening checkpoint)
TR3D_SCHOOL_TIDS: frozenset[int] = frozenset({817, 818, 819, 820, 821})


def classify_trainer_tier(tid: int, tr: dict | None = None, max_lv: int = 0) -> str:
    """Classify any trainer ID into its Law 3 archetype tier."""
    if tid in TR3D_INCOMPETENT_TIDS:
        return 'incompetent'
    if tid in TR3D_OPENING_DUEL_TIDS:
        return 'opening_duel'
    if tid in TR3D_PINNACLE_TIDS:
        return 'pinnacle'
    if tid in TR3D_CHALLENGE_BOSS_TIDS or tid in TR3D_ICONIC_TIDS:
        return 'iconic'
    role = str((tr or {}).get('role', 'regular') or 'regular')
    if role in TR3D_ICONIC_ROLES:
        return 'iconic'
    if role == 'elite_route' or (role == 'gym_trainer' and max_lv >= 45) or (
        role not in ('regular', 'specialist_route', 'gym_trainer')
    ):
        return 'route_elite'
    # Designated minibosses/tough route teams, early/mid Gym Trainers, and Trainers' School
    # escalate in Normal Mode (with beneficial Natures) while preserving Easy & Challenge calibration.
    if role == 'gym_trainer' or tid in TR3D_SCHOOL_TIDS or bool((tr or {}).get('challenge')):
        return 'route_tough'
    return 'route_standard'


def _easy_tier_params(tier: str, lv_ref: int, is_ace: bool) -> tuple[int, int, int, bool]:
    """Return (base_iv, key_iv, ev_budget, use_nature) for Easy Mode ('Classic Rules', diff=0) under Law 3.

    Easy Mode uses 0 EVs, gentle IVs (0..12), and neutral natures so story players never face EV-trained walls.
    """
    if tier in ('incompetent', 'opening_duel'):
        return (1, 2, 0, False)

    if tier == 'pinnacle':
        if lv_ref <= 66:
            return (8, 11 if is_ace else 10, 0, False)
        return (9, 12 if is_ace else 11, 0, False)

    if tier == 'iconic':
        if lv_ref <= 18:
            return (2, 4 if is_ace else 3, 0, False)
        if lv_ref <= 35:
            return (4, 7 if is_ace else 6, 0, False)
        if lv_ref <= 55:
            return (6, 9 if is_ace else 8, 0, False)
        if lv_ref <= 75:
            return (7, 10 if is_ace else 9, 0, False)
        return (8, 12 if is_ace else 10, 0, False)

    if tier == 'route_elite':
        if lv_ref <= 22:
            return (2, 4, 0, False)
        if lv_ref <= 45:
            return (4, 7, 0, False)
        if lv_ref <= 68:
            return (6, 9, 0, False)
        return (8, 11, 0, False)

    # route_standard / route_tough
    if lv_ref <= 18:
        return (1, 2, 0, False)
    if lv_ref <= 38:
        return (3, 5, 0, False)
    if lv_ref <= 60:
        return (5, 7, 0, False)
    return (7, 9, 0, False)


def _normal_tier_params(tier: str, lv_ref: int, is_ace: bool) -> tuple[int, int, int, bool]:
    """Return (base_iv, key_iv, ev_budget, use_nature) for Normal Mode (diff=1) under Law 3."""
    if tier == 'incompetent':
        if lv_ref <= 50:
            return (10, 10, 0, False)
        return (12, 12, 40, False)

    if tier == 'opening_duel':
        return (6, 8, 0, False)

    if tier == 'pinnacle':
        if is_ace:
            return (31, 31, 508, True)
        if lv_ref <= 66:
            return (21, 26, 260, True)
        if lv_ref <= 90:
            return (22, 27, 288, True)
        return (23, 28, 312, True)

    if tier == 'iconic':
        if lv_ref <= 14:
            return (12, 18 if is_ace else 16, 80 if is_ace else 56, True)
        if lv_ref <= 22:
            return (14, 20 if is_ace else 18, 112 if is_ace else 84, True)
        if lv_ref <= 30:
            return (16, 22 if is_ace else 20, 148 if is_ace else 116, True)
        if lv_ref <= 36:
            return (17, 23 if is_ace else 21, 180 if is_ace else 144, True)
        if lv_ref <= 43:
            return (18, 24 if is_ace else 22, 208 if is_ace else 172, True)
        if lv_ref <= 52:
            return (19, 25 if is_ace else 23, 236 if is_ace else 200, True)
        if lv_ref <= 61:
            return (20, 26 if is_ace else 24, 260 if is_ace else 224, True)
        if lv_ref <= 79:
            return (21, 27 if is_ace else 25, 276 if is_ace else 240, True)
        return (22, 28 if is_ace else 26, 292 if is_ace else 256, True)

    if tier == 'route_elite':
        if lv_ref <= 14:
            return (8, 13, 32, True)
        if lv_ref <= 22:
            return (10, 15, 56, True)
        if lv_ref <= 32:
            return (12, 17, 92, True)
        if lv_ref <= 43:
            return (14, 19, 136, True)
        if lv_ref <= 54:
            return (16, 21, 180, True)
        if lv_ref <= 66:
            return (18, 23, 216, True)
        if lv_ref <= 76:
            return (19, 25, 248, True)
        return (20, 26, 272, True)

    if tier == 'route_tough':
        if lv_ref <= 14:
            return (6, 10, 24, True)
        if lv_ref <= 22:
            return (9, 13, 48, True)
        if lv_ref <= 30:
            return (11, 16, 80, True)
        if lv_ref <= 38:
            return (13, 18, 116, True)
        if lv_ref <= 47:
            return (15, 20, 152, True)
        if lv_ref <= 57:
            return (17, 22, 188, True)
        if lv_ref <= 74:
            return (19, 24, 224, True)
        return (20, 25, 252, True)

    # route_standard
    if lv_ref <= 14:
        return (4, 6, 0, False)
    if lv_ref <= 22:
        return (6, 9, 16, False)
    if lv_ref <= 30:
        return (8, 12, 36, False)
    if lv_ref <= 38:
        return (10, 15, 68, False)
    if lv_ref <= 47:
        return (12, 17, 104, False)
    if lv_ref <= 57:
        return (14, 19, 144, False)
    if lv_ref <= 74:
        return (16, 21, 184, False)
    return (18, 23, 216, False)


def _challenge_tier_params(tier: str, lv_ref: int, is_ace: bool) -> tuple[int, int, int, bool]:
    """Return (base_iv, key_iv, ev_budget, use_nature) for Challenge Mode (diff=2) under Law 3."""
    if tier == 'incompetent':
        if lv_ref <= 50:
            return (18, 22, 160, True)
        return (20, 24, 220, True)

    if tier == 'opening_duel':
        # Fair Lv 5 starter mirror duel before the player can catch or buy items:
        # strictly > Normal (6/8 IV, 0 EV) without distorting Tackle hit counts!
        return (12, 16, 24, True)

    if tier in ('iconic', 'pinnacle'):
        if lv_ref <= 14:
            return (18, 24 if is_ace else 22, 128 if is_ace else 96, True)
        if lv_ref <= 22:
            return (20, 26 if is_ace else 24, 192 if is_ace else 152, True)
        if lv_ref <= 30:
            return (23, 28 if is_ace else 26, 256 if is_ace else 216, True)
        if lv_ref <= 36:
            return (26, 30 if is_ace else 28, 340 if is_ace else 296, True)
        if lv_ref <= 43:
            return (29, 31, 440 if is_ace else 396, True)
        return (31, 31, 508, True)

    if tier == 'route_elite':
        if lv_ref <= 22:
            return (16, 21, 136, True)
        if lv_ref <= 32:
            return (19, 24, 224, True)
        if lv_ref <= 43:
            return (22, 27, 312, True)
        if lv_ref <= 54:
            return (25, 30, 396, True)
        if lv_ref <= 66:
            return (28, 31, 460, True)
        return (31, 31, 508, True)

    # route_standard (route_tough preserves Challenge Mode calibration)
    if lv_ref <= 14:
        return (12, 16, 64, True)
    if lv_ref <= 22:
        return (15, 19, 120, True)
    if lv_ref <= 30:
        return (18, 22, 180, True)
    if lv_ref <= 38:
        return (20, 25, 240, True)
    if lv_ref <= 47:
        return (22, 27, 300, True)
    if lv_ref <= 57:
        return (24, 29, 360, True)
    if lv_ref <= 74:
        return (26, 30, 420, True)
    return (28, 31, 460, True)


def _allocate_role_evs(ev_budget: int, primary: int, secondary: int, tertiary: int, scattered: bool = False) -> list[int]:
    """Allocate an exact legal EV spread in [HP, Atk, Def, Spe, SpA, SpD] order (all multiples of 4, <=252, sum<=508)."""
    if ev_budget <= 0:
        return [0, 0, 0, 0, 0, 0]
    if scattered:
        # Unfocused casual spread (e.g. Bianca Lv 68 = 40 EVs)
        evs = [0, 0, 0, 0, 0, 0]
        rem = (ev_budget // 4) * 4
        idx = 0
        while rem >= 4:
            evs[idx % 6] += 4
            rem -= 4
            idx += 1
        return evs
    if ev_budget >= 508:
        evs = [0, 0, 0, 0, 0, 0]
        evs[primary] = 252
        evs[secondary] = 252
        evs[tertiary] = 4
        return evs
    ev_budget = (ev_budget // 4) * 4
    p_ev = min(252, max(4, (int(ev_budget * 0.54) // 4) * 4))
    s_ev = min(252, ((ev_budget - p_ev) // 4) * 4)
    rem = ev_budget - p_ev - s_ev
    evs = [0, 0, 0, 0, 0, 0]
    evs[primary] = p_ev
    evs[secondary] = s_ev
    if rem > 0:
        evs[tertiary] += rem
    return evs


def compute_trainer_slot_spread(
    rom_species: int,
    form: int,
    move_ids: list[int],
    item_nk: str,
    team_moves_nk: set[str],
    lut: BB2Lookup,
    n016: ndspy.narc.NARC,
    n021: ndspy.narc.NARC,
    tier: str,
    diff: int,
    lv_ref: int,
    is_ace: bool,
    is_shiny: bool = False,
    slot_lv: int = 0,
    zone_off: int | None = None,
    ability_nk: str = '',
) -> bytes:
    """Compute a 16-byte Law 3 (flags, nature, ivs[6], evs[6], 0, 0) record for (slot, diff=0|1|2)."""
    moves = []
    for mid in move_ids:
        if 0 < mid < len(n021.files):
            raw = n021.files[mid]
            name = norm_key(lut.move_names[mid]) if mid < len(lut.move_names) else ''
            moves.append((name, raw[0], raw[2], raw[3]))
    return trainer_slot_spread(
        read_personal(bytes(n016.files[personal_index_for(n016, rom_species, form)])), moves,
        rom_species=rom_species, item_nk=item_nk, team_moves_nk=team_moves_nk, tier=tier, diff=diff, lv_ref=lv_ref,
        is_ace=is_ace, is_shiny=is_shiny, slot_lv=slot_lv, zone_off=zone_off, ability_nk=ability_nk,
    )


def trainer_slot_spread(
    pr: dict,
    moves: list[tuple[str, int, int, int]],
    *,
    rom_species: int,
    item_nk: str,
    team_moves_nk: set[str],
    tier: str,
    diff: int,
    lv_ref: int,
    is_ace: bool,
    is_shiny: bool = False,
    slot_lv: int = 0,
    zone_off: int | None = None,
    ability_nk: str = '',
) -> bytes:
    """The Law 3 engine without a ROM. `pr` holds base stats and types, `moves` holds (key, type, category, power)."""
    phys_cnt = spec_cnt = 0
    real_phys_cnt = real_spec_cnt = 0
    phys_wt = spec_wt = 0.0
    mon_moves_nk: set[str] = set()
    for mnk, *_ in moves:
        if mnk:
            mon_moves_nk.add(mnk)

    _UTIL_PHYS = {'knockoff', 'uturn', 'flipturn', 'rapidspin', 'fakeout', 'feint', 'nuzzle', 'flamecharge', 'rocktomb'}
    _UTIL_SPEC = {'voltswitch', 'icywind', 'clearsmog', 'snarl', 'strugglebug', 'acidspray'}
    _PRIO_MOVES = {'suckerpunch', 'shadowsneak', 'iceshard', 'aquajet', 'bulletpunch', 'machpunch', 'quickattack', 'vacuumwave', 'watershuriken'}
    _STATUS_ENABLERS = {'willowisp', 'toxic', 'thunderwave', 'glare', 'spore', 'sleeppowder', 'hypnosis', 'darkvoid', 'toxicspikes', 'nuzzle', 'scald', 'yawn'}
    _POISON_ENABLERS = {'toxic', 'toxicspikes', 'sludgebomb', 'sludgewave', 'gunkshot', 'poisonjab', 'direclaw', 'mortalspin'}
    _SPEED_DOUBLERS = {'slushrush', 'swiftswim', 'sandrush', 'chlorophyll', 'surgesurfer', 'unburden'}
    is_speed_doubler = ability_nk in _SPEED_DOUBLERS
    eff_spe = max(pr['spe'], 100) if is_speed_doubler else pr['spe']
    all_team_mvs = team_moves_nk | mon_moves_nk
    mon_types = {pr['type1'], pr['type2']}
    for mnk, mtype, cat, bp in moves:
        stab = 1.5 if mtype in mon_types else 1.0
        eff_bp = max(bp, 40)
        if mnk in ('hex', 'infernalparade') and (all_team_mvs & _STATUS_ENABLERS):
            eff_bp = 130
        elif mnk in ('venoshock', 'barbbarrage') and (all_team_mvs & _POISON_ENABLERS):
            eff_bp = 130
        elif mnk in ('lowkick', 'grassknot'):
            eff_bp = 80
        elif mnk in ('boltbeak', 'fishiousrend') and eff_spe >= 85:
            eff_bp = 160
        if cat == 1 and mnk != 'bodypress' and mnk != 'foulplay':
            phys_cnt += 1
            if mnk not in _UTIL_PHYS:
                real_phys_cnt += 1
            u_fac = 0.45 if mnk in _UTIL_PHYS else (0.70 if mnk in _PRIO_MOVES and len(mon_moves_nk) > 1 else 1.0)
            phys_wt += eff_bp * stab * u_fac * max(pr['atk'], 30)
        elif cat == 2:
            spec_cnt += 1
            if mnk not in _UTIL_SPEC:
                real_spec_cnt += 1
            u_fac = 0.45 if mnk in _UTIL_SPEC else (0.70 if mnk in _PRIO_MOVES and len(mon_moves_nk) > 1 else 1.0)
            spec_wt += eff_bp * stab * u_fac * max(pr['spa'], 30)

    if item_nk in ('charizarditey', 'choicespecs'):
        spec_cnt += 2
        spec_wt += 50000.0
    elif item_nk in ('charizarditex', 'choiceband'):
        phys_cnt += 2
        phys_wt += 50000.0

    _RECOV_MOVES = {'roost', 'recover', 'slackoff', 'softboiled', 'moonlight', 'synthesis', 'morningsun', 'shoreup', 'milkdrink', 'strengthsap'}
    _DEF_BOOST_MOVES = {'irondefense', 'cottonguard', 'acidarmor', 'barrier', 'curse', 'coil', 'bulkup'}
    has_body_press = 'bodypress' in mon_moves_nk
    has_recov = bool(mon_moves_nk & _RECOV_MOVES)
    has_def_boost = bool(mon_moves_nk & _DEF_BOOST_MOVES)
    is_def_bruiser = (has_body_press and (has_def_boost or has_recov or pr['def'] >= 100)) or (
        pr['def'] >= 115 and has_recov and (phys_cnt + spec_cnt <= 2)
    )
    if phys_wt > 0.0 or spec_wt > 0.0:
        is_phys = (phys_wt >= spec_wt)
    else:
        is_phys = (pr['atk'] >= pr['spa'])
    is_mixed = (
        real_phys_cnt >= 1 and real_spec_cnt >= 1
        and item_nk not in ('choicespecs', 'choiceband', 'charizarditey', 'charizarditex')
        and (min(phys_wt, spec_wt) >= 0.18 * max(phys_wt, spec_wt) or rom_species in (25, 681))
    )
    is_wall = (not is_mixed) and (
        (phys_cnt + spec_cnt <= 1) or (
            max(pr['atk'], pr['spa']) <= 85 and (pr['hp'] + pr['def'] + pr['spd']) >= 260
        )
    )
    has_self_tr = 'trickroom' in mon_moves_nk
    has_slow_move = 'gyroball' in mon_moves_nk or 'revenge' in mon_moves_nk
    is_tr_slow = (
        (has_self_tr and pr['spe'] <= 90)
        or (has_slow_move and pr['spe'] <= 75)
        or ('trickroom' in team_moves_nk and pr['spe'] <= 55)
    )

    # Gen 5 stat indices: 0=HP, 1=Atk, 2=Def, 3=Spe, 4=SpA, 5=SpD
    # Nature IDs: 0=Hardy, 2=Brave(+A-S), 3=Adamant(+A-SpA), 4=Naughty(+A-SpD),
    # 5=Bold(+D-A), 7=Relaxed(+D-S), 8=Impish(+D-SpA), 10=Timid(+S-A), 11=Hasty(+S-D),
    # 13=Jolly(+S-SpA), 14=Naive(+S-SpD), 15=Modest(+SpA-A), 17=Quiet(+SpA-S),
    # 19=Rash(+SpA-SpD), 20=Calm(+SpD-A), 22=Sassy(+SpD-S), 23=Careful(+SpD-SpA)
    if is_def_bruiser and not is_mixed:
        if is_tr_slow:
            opt_nature = 7
        else:
            opt_nature = 8 if (phys_wt >= spec_wt and phys_cnt > 0) or not spec_cnt else 5
        primary, secondary, tertiary = 2, 0, (1 if (phys_wt >= spec_wt and phys_cnt > 0) else 5)
    elif is_wall:
        if pr['def'] >= pr['spd']:
            opt_nature = 7 if is_tr_slow else (8 if is_phys else 5)
            primary, secondary, tertiary = 0, 2, 5
        else:
            opt_nature = 22 if is_tr_slow else (23 if is_phys else 20)
            primary, secondary, tertiary = 0, 5, 2
    elif is_mixed:
        if is_tr_slow or rom_species == 681:  # Aegislash prefers -Spe to stay in Shield Forme
            opt_nature = 2 if is_phys else 17
            primary = 1 if is_phys else 4
            secondary, tertiary = 0, (4 if is_phys else 1)
        elif eff_spe >= 85:
            opt_nature = 14 if pr['def'] >= pr['spd'] else 11
            primary = 1 if is_phys else 4
            secondary, tertiary = 3, (4 if is_phys else 1)
        else:
            opt_nature = 4 if is_phys else 19
            primary = 1 if is_phys else 4
            secondary, tertiary = (3, 4 if is_phys else 1) if eff_spe >= 70 else (0, 4 if is_phys else 1)
    elif is_phys:
        if is_tr_slow:
            opt_nature = 2
            primary, secondary, tertiary = 1, 0, 2
        elif eff_spe >= 85:
            opt_nature = 13
            primary, secondary, tertiary = 1, 3, 0
        else:
            opt_nature = 3
            primary = 1
            secondary, tertiary = (3, 0) if eff_spe >= 70 else (0, 2)
    else:
        if is_tr_slow:
            opt_nature = 17
            primary, secondary, tertiary = 4, 0, 5
        elif eff_spe >= 85:
            opt_nature = 10
            primary, secondary, tertiary = 4, 3, 0
        else:
            opt_nature = 15
            primary = 4
            secondary, tertiary = (3, 0) if eff_spe >= 70 else (0, 5)

    if diff == 2:
        base_iv, key_iv, ev_budget, use_nature = _challenge_tier_params(tier, lv_ref, is_ace)
    elif diff == 1:
        base_iv, key_iv, ev_budget, use_nature = _normal_tier_params(tier, lv_ref, is_ace)
    else:
        base_iv, key_iv, ev_budget, use_nature = _easy_tier_params(tier, lv_ref, is_ace)

    ivs = [base_iv] * 6
    ivs[primary] = key_iv
    ivs[secondary] = key_iv
    if key_iv >= 26 and base_iv < key_iv:
        ivs[tertiary] = min(key_iv - 1, base_iv + 3)
    if is_tr_slow and diff >= 1 and (diff == 2 or lv_ref >= 45):
        ivs[3] = 0

    scattered = (diff in (0, 1) and tier == 'incompetent')
    evs = _allocate_role_evs(ev_budget, primary, secondary, tertiary, scattered=scattered)
    # Belly Drum + Sitrus Berry parity: ensure even max HP at the LIVE battle level (Normal & Challenge only; Easy stays 0 EV).
    if diff >= 1 and 'bellydrum' in mon_moves_nk and item_nk == 'sitrusberry' and not scattered:
        base_lv = max(1, min(100, slot_lv or lv_ref))
        z_off = zone_off if zone_off is not None else (4 if base_lv >= 47 else (3 if base_lv >= 35 else (2 if base_lv >= 24 else 1)))
        eff_lv = min(100, base_lv + z_off) if diff == 2 else (max(1, base_lv - z_off) if diff == 0 else base_lv)
        def _hp_at(hp_ev: int) -> int:
            return ((2 * pr['hp'] + ivs[0] + (hp_ev >> 2)) * eff_lv) // 100 + eff_lv + 10
        if _hp_at(evs[0]) % 2 == 1:
            for step in (4, 8, 12, 16):
                if evs[0] + step <= 252 and _hp_at(evs[0] + step) % 2 == 0:
                    donor = next((i for i in (tertiary, secondary, primary, 5, 2, 3) if i != 0 and evs[i] >= step), None)
                    if donor is not None:
                        evs[donor] -= step
                        evs[0] += step
                    elif sum(evs) + step <= (240 if diff == 0 else 508):
                        evs[0] += step
                    break
                if evs[0] >= step and _hp_at(evs[0] - step) % 2 == 0:
                    recv = next((i for i in (tertiary, secondary, primary, 5, 2, 3) if i != 0 and evs[i] + step <= 252), None)
                    if recv is not None:
                        evs[0] -= step
                        evs[recv] += step
                        break
    nature = opt_nature if use_nature else 0
    flags = 0x07 | (0x08 if is_shiny else 0)
    return struct.pack('<BB6B6B2B', flags, nature, *ivs, *evs, 0, 0)


def read_boss_override_table(arm9_raw: bytes) -> list[tuple[int, int]]:
    """Read BB2's 55-entry (trainer_id, max_slots) boss override table from ARM9 AL[4]."""
    from tools.nds.build_patch import blz_decompress, extract_autoloads
    a9_dec = blz_decompress(arm9_raw)
    _, _, segs = extract_autoloads(a9_dec)
    al4 = next(s for s in segs if s[0] <= AL4_BOSS_TR_IDS < s[0] + len(s[1]))
    ids = struct.unpack_from(f'<{AL4_BOSS_TR_NUM}H', al4[1], AL4_BOSS_TR_IDS - al4[0])
    cnts = list(al4[1][AL4_BOSS_TR_COUNTS - al4[0] : AL4_BOSS_TR_COUNTS - al4[0] + AL4_BOSS_TR_NUM])
    return list(zip(ids, cnts))


def compute_boss_slot_override(
    mon: dict,
    team_moves_nk: set[str],
    orig_entry: bytes,
    lut: BB2Lookup,
    n016: ndspy.narc.NARC,
    n021: ndspy.narc.NARC,
    trainer_id: int = 0,
    trainer_mode: str = 'Normal',
    trainer_max_lv: int = 0,
    trainer_spec: dict | None = None,
    is_ace: bool = False,
) -> bytes:
    """Compute a 16-byte a/0/9/2 override record using Law 3's unified 3-tier engine."""
    orig_flags = orig_entry[0] if len(orig_entry) >= 16 else 0x07
    is_shiny = bool(mon['shiny']) if 'shiny' in mon else bool(orig_flags & 8)
    rom_species = lut.rom_species(mon['species'])
    form = int(mon.get('form', 0))
    move_ids = [lut.move_id(m) for m in mon.get('moves', [])]
    item_nk = norm_key(mon.get('item') or '')
    lv_ref = trainer_max_lv or int(mon.get('level', 60))
    tier = classify_trainer_tier(trainer_id, trainer_spec, lv_ref)
    diff = 2 if trainer_mode == 'Challenge' else (0 if trainer_mode == 'Easy' else 1)
    return compute_trainer_slot_spread(
        rom_species=rom_species, form=form, move_ids=move_ids, item_nk=item_nk,
        team_moves_nk=team_moves_nk, lut=lut, n016=n016, n021=n021,
        tier=tier, diff=diff, lv_ref=lv_ref, is_ace=is_ace, is_shiny=is_shiny,
        slot_lv=int(mon.get('level', lv_ref)),
        ability_nk=norm_key(mon.get('ability') or ''),
    )


def _decode_raw_n092_party(hdr: bytes, party: bytes) -> list[dict]:
    """Decode raw a/0/9/1 + a/0/9/2 party entries for uncurated trainers."""
    if len(hdr) < 4 or hdr[3] == 0 or not party:
        return []
    fmt = hdr[0]
    nmon = min(6, hdr[3])
    esz = len(party) // nmon if nmon else 0
    if esz < 8:
        return []
    out = []
    for k in range(nmon):
        off = k * esz
        iv_raw, abg, lv, sp, fm = struct.unpack_from('<BBHHH', party, off)
        item_id = 0
        mvs: list[int] = []
        if fmt == 3 and esz >= 18:
            item_id = struct.unpack_from('<H', party, off + 8)[0]
            mvs = [m for m in struct.unpack_from('<4H', party, off + 10) if m > 0]
        elif fmt == 1 and esz >= 16:
            mvs = [m for m in struct.unpack_from('<4H', party, off + 8) if m > 0]
        elif fmt == 2 and esz >= 10:
            item_id = struct.unpack_from('<H', party, off + 8)[0]
        out.append({'rom_species': sp, 'form': fm, 'level': lv, 'item_id': item_id, 'move_ids': mvs})
    return out


CHALLENGE_PARTIES = range(871, 1000)


def party_signature(party):
    """Compare gameplay changes independently of encoding, IVs and move order."""
    return tuple((frozenset(norm_key(m) for m in member['moves']), norm_key(member.get('item') or ''))
                 for member in party)


def challenge_team(tr):
    """Keep encounter identity, species, ability and format fixed; allow tactical moves/item/level overrides."""
    plan = tr['challenge']
    if not plan['title'] or not plan['plan'] or len(set(plan['responses'])) < 2:
        raise ValueError(f"Incomplete challenge tactic tr_{tr['id']}")
    party = []
    for mon, edit in zip(tr['pokemon'], plan['sets'], strict=True):
        if not ({'moves', 'item'} <= set(edit) <= {'moves', 'item', 'level'}) or not 1 <= len(set(edit['moves'])) == len(edit['moves']) <= 4:
            raise ValueError(f"Invalid challenge set tr_{tr['id']}")
        party.append({**mon, **edit})
    if party_signature(party) == party_signature(tr['pokemon']):
        raise ValueError(f"Law 4: tr_{tr['id']} must change a move or held item in Challenge")
    return {**tr, 'pokemon': party, 'format_flag': 3, 'mode': 'Challenge'}


def sync_boss_trainer_overrides(
    n092: ndspy.narc.NARC,
    arm9_raw: bytes,
    trainers_by_id: dict[int, dict],
    lut: BB2Lookup,
    n016: ndspy.narc.NARC,
    n021: ndspy.narc.NARC,
    n091: ndspy.narc.NARC | None = None,
    n012: ndspy.narc.NARC | None = None,
    *, validation_errors: list[str] | None = None,
) -> int:
    """Sync legacy 55 boss overrides (a/0/9/2[1272..1326]) AND build full 1,272x3 Law 3 TR3D table at a/0/9/2[1329]."""
    _z012_buf = bytes(n012.files[0]) if (n012 is not None and n012.files) else b''
    def _zone_off_for_tid(t_spec: dict | None, tid_: int) -> int | None:
        if not _z012_buf:
            return None
        zid = t_spec.get('zone_id') if isinstance(t_spec, dict) else None
        if zid is None:
            zid = {497: 561, 1059: 1087}.get(tid_)
        if zid is not None and 0 <= int(zid) < len(_z012_buf) // 48:
            off_val = _z012_buf[int(zid) * 48 + 35] >> 5
            return min(4, off_val) if off_val == 5 else off_val
        return None
    boss_tbl = read_boss_override_table(arm9_raw)
    orig_shiny_by_tid: dict[int, set[int]] = {}
    for idx, (tid, max_slots) in enumerate(boss_tbl):
        n092_idx = 1272 + idx
        if n092_idx < len(n092.files):
            orig = bytes(n092.files[n092_idx])
            sh = {k for k in range(len(orig) // 16) if orig[k * 16] & 0x08}
            if sh:
                orig_shiny_by_tid[tid] = sh

    # 1. Sync legacy 55-entry AL[4] boss override files (a/0/9/2[1272..1326]) for compatibility
    synced = 0
    for idx, (tid, max_slots) in enumerate(boss_tbl):
        n092_idx = 1272 + idx
        if n092_idx >= len(n092.files):
            continue
        t = trainers_by_id.get(tid)
        if not t:
            continue
        orig = bytes(n092.files[n092_idx])
        total_slots = max(max_slots, len(orig) // 16)
        team_moves_nk = {norm_key(m) for p in t['pokemon'] for m in p.get('moves', [])}
        t_max_lv = max((int(p['level']) for p in t['pokemon']), default=0)
        n_mons = len(t['pokemon'])
        out = bytearray()
        for k in range(total_slots):
            orig_slot = orig[k * 16 : (k + 1) * 16] if (k + 1) * 16 <= len(orig) else b'\x00' * 16
            if k < n_mons:
                out.extend(compute_boss_slot_override(
                    t['pokemon'][k], team_moves_nk, orig_slot, lut, n016, n021,
                    trainer_id=tid, trainer_mode=str(t.get('mode', 'Normal')),
                    trainer_max_lv=t_max_lv, trainer_spec=t, is_ace=(k == n_mons - 1),
                ))
            else:
                out.extend(b'\x00' * 16)
        n092.files[n092_idx] = bytes(out)
        synced += 1

    # Use genuinely empty trainer records in the gap between Unova and Johto.
    # Reserve only the party data. No script, progression or map flag points here.
    trainers_by_id = dict(trainers_by_id)
    sources = {}
    for origin, tr in list(trainers_by_id.items()):
        if not tr.get('challenge'):
            continue
        dst = tr['challenge']['party_id']
        if (dst not in CHALLENGE_PARTIES or dst in trainers_by_id or n091 is None
                or any(n091.files[dst]) or any(n092.files[dst])):
            raise ValueError(f'Challenge party record {dst} is not free')
        alt = challenge_team(tr)
        if 'zone_id' not in alt and origin in (497, 1059):
            alt['zone_id'] = {497: 561, 1059: 1087}[origin]
        alt['money'] = n091.files[origin][17]
        try:
            n091.files[dst], n092.files[dst] = encode_trainer(bytes(n091.files[origin]), alt, lut, n016)
        except ValueError as exc:
            # Validation must report independent species errors too. Builds still fail immediately.
            if validation_errors is None:
                raise
            validation_errors.append(f"[trainers] tr_{origin} (Challenge): {exc}")
            continue
        trainers_by_id[dst] = alt
        sources[origin] = dst

    # 2. Build complete 1,272-trainer x 3-difficulty Law 3 TR3D table at a/0/9/2[1329]
    tr3d = bytearray(struct.pack('<4sHHII', TR3D_MAGIC, 1, TR3D_TRAINER_COUNT, TR3D_STRIDE, 0))
    for tid in range(TR3D_TRAINER_COUNT):
        t = trainers_by_id.get(tid)
        if t and t.get('pokemon'):
            mons_meta = []
            team_moves_nk = {norm_key(m) for p in t['pokemon'] for m in p.get('moves', [])}
            lv_ref = max(int(p['level']) for p in t['pokemon'])
            n_mons = len(t['pokemon'])
            sh_orig = orig_shiny_by_tid.get(tid, set())
            for k, p in enumerate(t['pokemon']):
                is_sh = bool(p['shiny']) if 'shiny' in p else (k in sh_orig)
                mons_meta.append((
                    lut.rom_species(p['species']),
                    int(p.get('form', 0)),
                    [lut.move_id(m) for m in p.get('moves', [])],
                    norm_key(p.get('item') or ''),
                    is_sh,
                    int(p['level']),
                    norm_key(p.get('ability') or ''),
                ))
        elif n091 is not None and tid < len(n091.files) and tid < len(n092.files):
            raw_mons = _decode_raw_n092_party(bytes(n091.files[tid]), bytes(n092.files[tid]))
            mons_meta = []
            team_moves_nk = {
                norm_key(lut.move_names[mid])
                for rm in raw_mons for mid in rm['move_ids']
                if 0 < mid < len(lut.move_names)
            }
            lv_ref = max((rm['level'] for rm in raw_mons), default=1)
            n_mons = len(raw_mons)
            sh_orig = orig_shiny_by_tid.get(tid, set())
            for k, rm in enumerate(raw_mons):
                it_nm = lut.item_names[rm['item_id']] if 0 < rm['item_id'] < len(lut.item_names) else ''
                mons_meta.append((
                    rm['rom_species'], rm['form'], rm['move_ids'], norm_key(it_nm), k in sh_orig, rm['level'], '',
                ))
        else:
            tr3d.extend(b'\x00' * TR3D_STRIDE)
            continue

        tier = classify_trainer_tier(tid, t, lv_ref)
        for diff in (0, 1, 2):
            for k in range(6):
                if k < n_mons:
                    rom_species, fm, mv_ids, it_nk, is_sh, slv, ab_nk = mons_meta[k]
                    if 0 < rom_species < len(n016.files):
                        tr3d.extend(compute_trainer_slot_spread(
                            rom_species=rom_species, form=fm, move_ids=mv_ids, item_nk=it_nk,
                            team_moves_nk=team_moves_nk, lut=lut, n016=n016, n021=n021,
                            tier=tier, diff=diff, lv_ref=lv_ref,
                            is_ace=(k == n_mons - 1), is_shiny=is_sh, slot_lv=slv,
                            zone_off=_zone_off_for_tid(t, tid),
                            ability_nk=ab_nk,
                        ))
                    else:
                        tr3d.extend(b'\x00' * 16)
                else:
                    tr3d.extend(b'\x00' * 16)

        # Also keep raw compiled iv_byte in a/0/9/2[tid] consistent with Normal/Challenge average IV
        if n091 is not None and tid < len(n091.files) and tid < len(n092.files) and n_mons > 0:
            hdr_b = bytes(n091.files[tid])
            p_b = bytearray(n092.files[tid])
            if len(hdr_b) >= 4 and hdr_b[3] == n_mons and len(p_b) % n_mons == 0:
                esz = len(p_b) // n_mons
                canon_diff = 2 if (t and str(t.get('mode', 'Normal')) == 'Challenge') else 1
                base_off = 16 + (tid * 3 + canon_diff) * 96
                for k in range(n_mons):
                    ivs_k = list(tr3d[base_off + k * 16 + 2 : base_off + k * 16 + 8])
                    avg_iv = sum(ivs_k) / 6.0
                    p_b[k * esz] = max(0, min(255, int(round(avg_iv * 255.0 / 31.0))))
                n092.files[tid] = bytes(p_b)

    for origin, dst in sources.items():
        target = 16 + (origin * 3 + 2) * 96
        source = 16 + (dst * 3 + 2) * 96
        tr3d[target:target + 96] = tr3d[source:source + 96]
        struct.pack_into('<H', tr3d, target + 14, dst)

    while len(n092.files) <= TR3D_FILE_IDX:
        n092.files.append(b'')
    n092.files[TR3D_FILE_IDX] = bytes(tr3d)
    return synced


def parse_tr3d_table(raw: bytes) -> dict[int, list[list[dict]]]:
    """Parse a/0/9/2[1329] TR3D table -> {tid: [easy_slots, normal_slots, challenge_slots]}."""
    if len(raw) < 16:
        return {}
    magic, ver, count, stride, _ = struct.unpack_from('<4sHHII', raw, 0)
    if magic != TR3D_MAGIC or stride != TR3D_STRIDE or count == 0:
        return {}
    out: dict[int, list[list[dict]]] = {}
    for tid in range(count):
        base = 16 + tid * stride
        if base + stride > len(raw):
            break
        tiers: list[list[dict]] = []
        for diff in range(3):
            slots: list[dict] = []
            for k in range(6):
                off = base + (diff * 6 + k) * 16
                fl, nat = raw[off], raw[off + 1]
                ivs = list(raw[off + 2 : off + 8])   # [HP, Atk, Def, Spe, SpA, SpD]
                evs = list(raw[off + 8 : off + 14])  # [HP, Atk, Def, Spe, SpA, SpD]
                slots.append({'flags': fl, 'nature': nat, 'ivs': ivs, 'evs': evs})
            tiers.append(slots)
        out[tid] = tiers
    return out


# =============================================================================
# Hidden Grotto Patcher (a/2/7/3[0..19], 220 bytes per grotto)
# =============================================================================
# B2W2 a/2/7/3[gi] binary layout (220 bytes):
#   0x00..0x4D (78 B): Black 2 Pokémon (3 rarity tiers x 26 B: 4x u16 sp, 4x u8 maxlv, 4x u8 minlv, 4x u8 gender, 4x u8 form, 2x u8 pad)
#   0x4E..0x9B (78 B): White 2 Pokémon (mirror same structure)
#   0x9C..0xBB (32 B): Visible items (16x u16 item_id: 4 rarity tiers x 4 slots)
#   0xBC..0xDB (32 B): Hidden items  (16x u16 item_id: 4 rarity tiers x 4 slots)

def patch_hidden_grotto(raw: bytes, spec: dict, lut: BB2Lookup) -> bytes:
    """Patch a 220-byte B2W2 Hidden Grotto table (a/2/7/3[gi]) with reward Pokémon & items."""
    assert len(raw) == 220, f'Unexpected hidden grotto size {len(raw)} != 220'
    buf = bytearray(raw)
    tiers = spec.get('pokemon_tiers')
    if tiers is not None:
        assert len(tiers) == 3, f'Hidden grotto must define 3 pokemon_tiers (got {len(tiers)})'
        for ver_base in (0x00, 0x4E):
            for t_idx, slots in enumerate(tiers):
                assert len(slots) == 4, f'Grotto tier {t_idx} must have 4 slots'
                off = ver_base + t_idx * 26
                for k, sl in enumerate(slots):
                    sp_id = lut.rom_species(sl['species'])
                    struct.pack_into('<H', buf, off + k * 2, sp_id)
                    buf[off + 8 + k] = int(sl['max_level'])
                    buf[off + 12 + k] = int(sl['min_level'])
                    buf[off + 16 + k] = int(sl.get('gender_pct', 30))
                    buf[off + 20 + k] = int(sl.get('form', 0))
    vis_items = spec.get('visible_items')
    if vis_items is not None:
        assert len(vis_items) == 16, f'Grotto visible_items must have 16 entries (got {len(vis_items)})'
        for k, it in enumerate(vis_items):
            struct.pack_into('<H', buf, 0x9C + k * 2, lut.item_id(it))
    hid_items = spec.get('hidden_items')
    if hid_items is not None:
        assert len(hid_items) == 16, f'Grotto hidden_items must have 16 entries (got {len(hid_items)})'
        for k, it in enumerate(hid_items):
            struct.pack_into('<H', buf, 0xBC + k * 2, lut.item_id(it))
    return bytes(buf)


def parse_mega_table(raw_mega: bytes, lut: BB2Lookup) -> list[dict]:
    """Parse all 18-byte Mega / G-Max / Ultra evolution records inside a/0/6/5[1017]."""
    out: list[dict] = []
    n_sp = len(lut.species_names)
    n_it = len(lut.item_names)
    for off in range(0, len(raw_mega) - 17, 18):
        sp, item, weight, abil, u0, form = struct.unpack_from('<HHHHBB', raw_mega, off)
        if 1 <= sp < n_sp and 1 <= item < n_it and 1 <= form <= 15 and raw_mega[off + 10:off + 18] == b'\x00' * 8:
            out.append({
                'offset': off,
                'rom_species': sp,
                'item_id': item,
                'weight': weight,
                'ability_id': abil,
                'u0': u0,
                'form': form,
            })
    return out


def sync_mega_forms(
    n065: ndspy.narc.NARC,
    n016: ndspy.narc.NARC,
    n018: ndspy.narc.NARC,
    tml_buf: bytearray,
    n016_vanilla: ndspy.narc.NARC,
    mega_overrides: list[dict],
    lut: BB2Lookup,
) -> dict:
    """Audit & synchronize ALL Mega / G-Max / Ultra forms across a/0/6/5[1017], a/0/1/6,
    a/0/1/8, and a/0/2/5[1687] (TML1) so Mega forms stay 100% consistent with Vol. II:

    1. Applies explicit `mega_overrides` (e.g., upgraded Mega abilities in a/0/6/5[1017],
       curated stat-cap refinements, or explicit type overrides).
    2. Mirrors every Mega's authoritative a/0/6/5[1017] ability into a/0/1/6
       (`ability1 = ability2 = ability_hidden = mega_ability`, with B2\\x01 extended encoding
       when ability_id >= 256).
    3. Propagates vanilla BB2 per-stat Mega transformation deltas onto Vol. II Form 0 stats
       (`vol2_mega[s] = clamp(vol2_base[s] + (vanilla_mega[s] - vanilla_base[s]), 1, 255)`),
       guaranteeing `mega.hp == base.hp` and zero unintended BST shrinkage or stat drops.
    4. Propagates Vol. II base retypes to any Mega whose vanilla form kept the base form's
       type pair (while preserving intentional Mega type changes like Charizard Y, Pinsir,
       Feraligatr, Absol Z, etc.).
    5. Syncs every Mega form's a/0/1/8 learnset, a/0/1/6 TM01-TM95 bits, and TML1 TM96-TM199
       bits to its Vol. II Form 0 entry.
    """
    ovr_by_key: dict[tuple[int, int], dict] = {}
    for o in mega_overrides or []:
        rom_species = lut.rom_species(o['species'])
        fm = int(o['form'])
        ovr_by_key[(rom_species, fm)] = o

    buf_mega = bytearray(n065.files[MEGA_TABLE_FILE_IDX])
    records = parse_mega_table(bytes(buf_mega), lut)

    # 1. Apply ability overrides directly to a/0/6/5[1017] (handles duplicate rows like Necrozma)
    ab_overrides_applied = 0
    for rec in records:
        key = (rec['rom_species'], rec['form'])
        ovr = ovr_by_key.get(key)
        if ovr and 'ability' in ovr:
            new_ab = lut.ability_id(ovr['ability'])
            struct.pack_into('<H', buf_mega, rec['offset'] + 6, new_ab)
            rec['ability_id'] = new_ab
            ab_overrides_applied += 1
    n065.files[MEGA_TABLE_FILE_IDX] = bytes(buf_mega)

    # TML1 metadata for copying Form 0 extended TM bits
    has_tml = len(tml_buf) >= 8 and bytes(tml_buf[:4]) == b'TML1'
    tml_entries, tml_stride = struct.unpack_from('<HH', tml_buf, 4) if has_tml else (0, 0)
    tml_rows = ((len(tml_buf) - 8) // tml_stride) if (has_tml and tml_stride) else 0

    seen: set[tuple[int, int]] = set()
    stats_updated = 0
    types_synced = 0
    megas_synced = 0

    for rec in records:
        sp = rec['rom_species']
        fm = rec['form']
        key = (sp, fm)
        if key in seen:
            continue
        seen.add(key)

        base_fm = int(rec.get('u0', 0))
        p0 = personal_index_for(n016, sp, base_fm)
        pf = personal_index_for(n016, sp, fm)
        b0_van = read_personal(bytes(n016_vanilla.files[p0]))
        mf_van = read_personal(bytes(n016_vanilla.files[pf]))
        b0_rx = read_personal(bytes(n016.files[p0]))
        mf_cur = read_personal(bytes(n016.files[pf]))
        ovr = ovr_by_key.get(key, {})

        patch: dict = {}

        # 2. Abilities synced to a/0/6/5[1017]
        ab_name = lut.ability_names[rec['ability_id']]
        patch['ability1'] = ab_name
        patch['ability2'] = ab_name
        patch['ability_hidden'] = ab_name

        # 3. Stats: apply exact vanilla per-stat delta onto Vol. II Form 0 (+ optional curated cap override)
        stat_changed = False
        for sk in ('hp', 'atk', 'def', 'spe', 'spa', 'spd'):
            if sk in ovr:
                nv = int(ovr[sk])
            else:
                nv = max(1, min(255, b0_rx[sk] + (mf_van[sk] - b0_van[sk])))
            patch[sk] = nv
            if nv != mf_cur[sk]:
                stat_changed = True
        if stat_changed:
            stats_updated += 1

        # 4. Types: explicit override, or propagate Vol. II base retype if vanilla Mega kept base type
        if 'type1' in ovr:
            patch['type1'] = ovr['type1']
            patch['type2'] = ovr.get('type2', ovr['type1'])
            types_synced += 1
        elif (b0_van['type1'], b0_van['type2']) == (mf_van['type1'], mf_van['type2']) and (
            (b0_rx['type1'], b0_rx['type2']) != (b0_van['type1'], b0_van['type2'])
        ):
            patch['type1'] = TYPES[b0_rx['type1']]
            patch['type2'] = TYPES[b0_rx['type2']]
            types_synced += 1

        new_pf = bytearray(write_personal(bytes(n016.files[pf]), patch, lut))
        # 5a. Sync TM01-TM95 + HM01-HM06 compatibility bitmask (0x28..0x34 in a/0/1/6;
        #     bytes 0x35..0x37 hold BB2's B2\x01 extended ability high-bytes and MUST NOT be overwritten!)
        new_pf[0x28:0x35] = bytes(n016.files[p0])[0x28:0x35]
        n016.files[pf] = bytes(new_pf)

        # 5b. Sync a/0/1/8 level-up learnset to Vol. II Form 0
        if p0 < len(n018.files) and pf < len(n018.files):
            n018.files[pf] = bytes(n018.files[p0])

        # 5c. Sync TML1 TM96-TM125 compatibility bits to Vol. II Form 0
        if has_tml and p0 < tml_entries and pf < tml_entries:
            src_byte, src_mask = p0 >> 3, 1 << (p0 & 7)
            dst_byte, dst_mask = pf >> 3, 1 << (pf & 7)
            for r in range(tml_rows):
                row_off = 8 + r * tml_stride
                if tml_buf[row_off + src_byte] & src_mask:
                    tml_buf[row_off + dst_byte] |= dst_mask
                else:
                    tml_buf[row_off + dst_byte] &= (~dst_mask & 0xFF)

        megas_synced += 1

    return {
        'megas_synced': megas_synced,
        'ab_overrides': ab_overrides_applied,
        'stats_updated': stats_updated,
        'types_synced': types_synced,
    }


# =============================================================================
# Non-Mega Alternate Form Learnset & TM Parity (Law 5g)
# =============================================================================
# Forms explicitly exempt from inheriting Form 0's Vol. II-added level-up moves / TMs
# because they have intentionally distinct elemental types or combat roles.
# (Regional forms whose vanilla typing AND vanilla learnset both differ from Form 0
#  are also automatically recognized as distinct and curated individually.)
INTENTIONAL_DISTINCT_FORMS: dict[tuple[str, int], str] = {
    ('Oricorio', 1): 'Pom-Pom (Electric/Flying) — distinct from Fire/Flying Baile',
    ('Oricorio', 2): "Pa'u (Psychic/Flying) — distinct from Fire/Flying Baile",
    ('Oricorio', 3): 'Sensu (Ghost/Flying) — distinct from Fire/Flying Baile',
    ('Rotom', 1): 'Rotom-Heat (Electric/Fire appliance) — distinct elemental movepool',
    ('Rotom', 2): 'Rotom-Wash (Electric/Water appliance) — distinct elemental movepool',
    ('Rotom', 3): 'Rotom-Frost (Electric/Ice appliance) — distinct elemental movepool',
    ('Rotom', 4): 'Rotom-Fan (Electric/Flying appliance) — distinct elemental movepool',
    ('Rotom', 5): 'Rotom-Mow (Electric/Grass appliance) — distinct elemental movepool',
    ('Shaymin', 1): 'Shaymin-Sky (Grass/Flying offensive sweeper) — distinct from Land cleric',
    ('Wormadam', 1): 'Wormadam-Sandy (Bug/Ground) — distinct elemental movepool',
    ('Wormadam', 2): 'Wormadam-Trash (Bug/Steel) — distinct elemental movepool',
    ('Ursaluna', 1): 'Ursaluna-Bloodmoon (Special Attacker) — distinct from Physical Ursaluna',
    ('Lycanroc', 1): 'Lycanroc-Midnight — distinct counter-bruiser movepool',
}


def _read_ls_pairs(raw: bytes) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for off in range(0, len(raw) - 3, 4):
        mv, lv = struct.unpack_from('<HH', raw, off)
        if mv == 0xFFFF and lv == 0xFFFF:
            break
        out.append((lv, mv))
    return out


EXACT_MIRROR_COSMETIC_FORMS: set[tuple[str, int]] = {
    ('Cramorant', 1), ('Cramorant', 2),
    ('Flabébé', 1), ('Flabébé', 2), ('Flabébé', 3), ('Flabébé', 4),
    ('Floette', 1), ('Floette', 2), ('Floette', 3), ('Floette', 4),
    ('Florges', 1), ('Florges', 2), ('Florges', 3), ('Florges', 4),
    ('Mimikyu', 1),
    ('Morpeko', 1),
    ('Tatsugiri', 1), ('Tatsugiri', 2),
    ('Zygarde', 2),
}


def is_distinct_non_mega_form(
    sp: int,
    fm: int,
    personal_index: int,
    n016_vanilla: ndspy.narc.NARC,
    n018_vanilla: ndspy.narc.NARC,
    lut: BB2Lookup,
) -> bool:
    """Return True iff non-Mega form (sp, fm) is intentionally exempt from Law 5g Form 0 move/TM parity."""
    sp_name = lut.species_names[sp] if sp < len(lut.species_names) else ''
    if (sp_name, fm) in INTENTIONAL_DISTINCT_FORMS:
        return True
    if (sp_name, fm) in EXACT_MIRROR_COSMETIC_FORMS:
        return False
    # Castform weather shifts (Sunny/Rainy/Snowy) are mid-battle Forecast forms -> always sync to Form 0!
    if sp == 351:
        return False
    p0_v = read_personal(bytes(n016_vanilla.files[sp]))
    pf_v = read_personal(bytes(n016_vanilla.files[personal_index]))
    same_type_v = {p0_v['type1'], p0_v['type2']} == {pf_v['type1'], pf_v['type2']}
    same_ls_v = (
        sp < len(n018_vanilla.files)
        and personal_index < len(n018_vanilla.files)
        and bytes(n018_vanilla.files[sp]) == bytes(n018_vanilla.files[personal_index])
    )
    # Regional forms (Alolan/Galarian/Hisuian/Paldean) differ in BOTH vanilla typing and vanilla learnset.
    if not same_type_v and not same_ls_v:
        return True
    return False


def sync_alternate_forms(
    n065: ndspy.narc.NARC,
    n016: ndspy.narc.NARC,
    n018: ndspy.narc.NARC,
    tml_buf: bytearray,
    n016_vanilla: ndspy.narc.NARC,
    n018_vanilla: ndspy.narc.NARC,
    tml_vanilla: bytes,
    n021: ndspy.narc.NARC,
    lut: BB2Lookup,
) -> dict:
    """Propagate Vol. II Form 0 level-up moves, TM01-TM95, and TML1 TM96-TM125 additions onto all
    non-Mega cosmetic/alternate/mid-battle forms (Law 5g) unless intentionally distinct
    (regional forms or explicitly declared in INTENTIONAL_DISTINCT_FORMS).

    - Forms whose vanilla learnset was identical to Form 0 receive Vol. II Form 0's exact learnset.
    - Forms with unique signature moves (e.g., Cosplay Pikachu, Kyurem-W/B, Eternal Floette,
      Lycanroc-Dusk, Indeedee-F, Zygarde) merge every Vol. II-added Form 0 move while preserving
      their unique signature moves and ARM9's 25-move learnset ceiling.
    - Newly added TM01-TM95 and TML1 TM96-TM125 bits on Form 0 are OR'd onto each synced form.
    """
    mega_recs = parse_mega_table(bytes(n065.files[MEGA_TABLE_FILE_IDX]), lut)
    mega_personal_indexes = {personal_index_for(n016, r['rom_species'], r['form']) for r in mega_recs}

    has_tml = len(tml_buf) >= 8 and bytes(tml_buf[:4]) == b'TML1' and len(tml_vanilla) == len(tml_buf)
    tml_entries, tml_stride = struct.unpack_from('<HH', tml_buf, 4) if has_tml else (0, 0)
    tml_rows = ((len(tml_buf) - 8) // tml_stride) if (has_tml and tml_stride) else 0

    forms_synced = 0
    ls_synced = 0
    tm_synced = 0
    tml_synced = 0

    for sp in range(1, len(lut.species_names)):
        if sp >= len(n016.files):
            continue
        raw0 = bytes(n016.files[sp])
        if len(raw0) < 53:
            continue
        fb, _fspr, fc = struct.unpack_from('<HHB', raw0, 28)
        if not fb or fc <= 1:
            continue

        # Compute Form 0 Vol. II deltas against vanilla
        ls0_van_raw = bytes(n018_vanilla.files[sp]) if sp < len(n018_vanilla.files) else b''
        ls0_rx_raw = bytes(n018.files[sp]) if sp < len(n018.files) else b''
        ls0_van_pairs = _read_ls_pairs(ls0_van_raw)
        ls0_van_min_lv: dict[int, int] = {}
        for _lv, _mv in ls0_van_pairs:
            if _mv not in ls0_van_min_lv or _lv < ls0_van_min_lv[_mv]:
                ls0_van_min_lv[_mv] = _lv
        ls0_rx_pairs = _read_ls_pairs(ls0_rx_raw)
        added_ls_pairs = [
            (lv, mv) for lv, mv in ls0_rx_pairs
            if mv not in ls0_van_min_lv or lv < ls0_van_min_lv[mv]
        ]

        tm0_van = bytes(n016_vanilla.files[sp])[0x28:0x35]
        tm0_rx = raw0[0x28:0x35]
        added_tm_mask = bytes(tm0_rx[i] & (~tm0_van[i] & 0xFF) for i in range(13))
        has_added_tm = any(added_tm_mask)

        added_tml_rows: list[int] = []
        if has_tml and sp < tml_entries:
            sb, sm = sp >> 3, 1 << (sp & 7)
            for r in range(tml_rows):
                ro = 8 + r * tml_stride
                if (tml_buf[ro + sb] & sm) and not (tml_vanilla[ro + sb] & sm):
                    added_tml_rows.append(r)

        sp_nm_loop = lut.species_names[sp] if sp < len(lut.species_names) else ''
        has_exact_cos = any((sp_nm_loop, _cf) in EXACT_MIRROR_COSMETIC_FORMS for _cf in range(1, fc))
        if not added_ls_pairs and not has_added_tm and not added_tml_rows and ls0_van_raw == ls0_rx_raw and not has_exact_cos:
            continue

        for fm in range(1, fc):
            personal_index = fb + fm - 1
            if personal_index >= len(n016.files) or personal_index in mega_personal_indexes:
                continue
            if is_distinct_non_mega_form(sp, fm, personal_index, n016_vanilla, n018_vanilla, lut):
                continue

            changed_any = False

            # 1. Sync level-up learnset (a/0/1/8)
            if sp < len(n018.files) and personal_index < len(n018.files):
                lsf_van_raw = bytes(n018_vanilla.files[personal_index])
                lsf_cur_raw = bytes(n018.files[personal_index])
                sp_nm = lut.species_names[sp] if sp < len(lut.species_names) else ''
                is_exact_cosmetic = (sp_nm, fm) in EXACT_MIRROR_COSMETIC_FORMS
                if is_exact_cosmetic or (lsf_van_raw == ls0_van_raw and lsf_cur_raw in (lsf_van_raw, dedupe_learnset_bytes(lsf_van_raw, lut))):
                    # Identical vanilla learnset (or exact cosmetic/mid-battle form) -> mirror Vol. II Form 0 exactly!
                    if ls0_rx_raw != lsf_cur_raw:
                        n018.files[personal_index] = ls0_rx_raw
                        ls_synced += 1
                        changed_any = True
                elif added_ls_pairs:
                    # Preserve form-specific moves while merging every newly added or accelerated Form 0 move!
                    cur_min_lv: dict[int, int] = {}
                    for _lv, _mv in _read_ls_pairs(lsf_cur_raw):
                        if _mv not in cur_min_lv or _lv < cur_min_lv[_mv]:
                            cur_min_lv[_mv] = _lv
                    to_add = [
                        {'level': lv, 'move': lut.move_names[mv]}
                        for lv, mv in added_ls_pairs
                        if (mv not in cur_min_lv or lv < cur_min_lv[mv]) and mv < len(lut.move_names)
                    ]
                    if to_add:
                        p_raw = bytes(n016.files[personal_index])
                        mon_types = (p_raw[6], p_raw[7]) if len(p_raw) >= 8 else None
                        n018.files[personal_index] = patch_learnset(
                            lsf_cur_raw, to_add, lut, n021=n021, mon_types=mon_types,
                        )
                        ls_synced += 1
                        changed_any = True

            # 2. Sync added TM01-TM95 bits (a/0/1/6 bytes 0x28..0x35)
            if has_added_tm:
                pf_buf = bytearray(n016.files[personal_index])
                tm_mod = False
                for i in range(13):
                    if added_tm_mask[i] and (pf_buf[0x28 + i] & added_tm_mask[i]) != added_tm_mask[i]:
                        pf_buf[0x28 + i] |= added_tm_mask[i]
                        tm_mod = True
                if tm_mod:
                    n016.files[personal_index] = bytes(pf_buf)
                    tm_synced += 1
                    changed_any = True

            # 3. Sync added TML1 TM96-TM125 bits (a/0/2/5[1535])
            if added_tml_rows and personal_index < tml_entries:
                db, dm = personal_index >> 3, 1 << (personal_index & 7)
                ext_mod = False
                for r in added_tml_rows:
                    ro = 8 + r * tml_stride
                    if not (tml_buf[ro + db] & dm):
                        tml_buf[ro + db] |= dm
                        ext_mod = True
                if ext_mod:
                    tml_synced += 1
                    changed_any = True

            if changed_any:
                forms_synced += 1

    return {
        'forms_synced': forms_synced,
        'ls_synced': ls_synced,
        'tm_synced': tm_synced,
        'tml_synced': tml_synced,
    }


# =============================================================================
# In-Game Trades (a/1/6/3) & Scripted Gift Pokémon (a/0/5/6)
# =============================================================================
TRADE_NATURE_NAMES: tuple[str, ...] = (
    'Hardy', 'Lonely', 'Brave', 'Adamant', 'Naughty',
    'Bold', 'Docile', 'Relaxed', 'Impish', 'Lax',
    'Timid', 'Hasty', 'Serious', 'Jolly', 'Naive',
    'Modest', 'Mild', 'Quiet', 'Bashful', 'Rash',
    'Calm', 'Gentle', 'Sassy', 'Careful', 'Quirky',
)
TRADE_NATURE_TO_ID: dict[str, int] = {n.lower(): i for i, n in enumerate(TRADE_NATURE_NAMES)}


def patch_field_trade(raw: bytes, spec: dict, lut: BB2Lookup) -> bytes:
    """Patch a 108-byte B2W2 FieldTradeOfferData entry (a/1/6/3[index]).
    Preserves wantedSpecies, nickname/OT message IDs, trainerId, and region for
    100% NPC dialogue parity while updating species/form/level/IVs/ability/nature/heldItem."""
    assert len(raw) == 108, f'Expected 108-byte FieldTradeOfferData, got {len(raw)}'
    u = list(struct.unpack('<27I', raw))
    idx = int(spec['index'])
    assert u[0] == idx, f'a/1/6/3[{idx}] index header mismatch: {u[0]} != {idx}'
    exp_sp = lut.rom_species(spec['species'])
    assert u[1] == exp_sp, f'a/1/6/3[{idx}] species mismatch ({u[1]} != {exp_sp} {spec["species"]}) — dialogue parity guard!'
    u[2] = int(spec.get('form', u[2]))
    u[3] = int(spec['level'])
    ivs = spec['ivs']
    assert len(ivs) == 6 and all(0 <= int(v) <= 31 for v in ivs), f'Trade #{idx} invalid IVs {ivs}'
    for k in range(6):
        u[4 + k] = int(ivs[k])
    ab_slot = int(spec['ability_slot'])
    assert ab_slot in (0, 1, 2), f'Trade #{idx} invalid ability_slot {ab_slot}'
    u[10] = ab_slot
    nat_name = str(spec['nature']).strip().lower()
    assert nat_name in TRADE_NATURE_TO_ID, f'Trade #{idx} unknown nature {spec["nature"]!r}'
    u[11] = TRADE_NATURE_TO_ID[nat_name]
    u[19] = lut.item_id(spec['held_item']) if spec.get('held_item') else 0
    return struct.pack('<27I', *u)


def patch_gift_scripts(n056, gift_patches: list[dict], lut: BB2Lookup) -> int:
    """Patch curated scripted Gift Pokémon levels & held items in a/0/5/6
    (PokemonPartyAdd 0x010C & PokemonPartyAddEx 0x010E) with strict opcode/species guards."""
    patched = 0
    for gp in gift_patches:
        scr_id = int(gp['scr_id'])
        off = int(gp['offset'])
        exp_op = int(gp['opcode'])
        exp_sp = lut.rom_species(gp['species'])
        exp_fm = int(gp.get('form', 0))
        new_lv = int(gp['new_level'])
        buf = bytearray(n056.files[scr_id])
        got_op, _rv, got_sp, got_fm, got_lv = struct.unpack_from('<HHHHH', buf, off)
        assert got_op == exp_op and exp_op in (0x010C, 0x010E), (
            f'a/0/5/6[{scr_id}]@{off:#x}: opcode {got_op:#x} != expected {exp_op:#x}'
        )
        assert got_sp == exp_sp and got_fm == exp_fm, (
            f'a/0/5/6[{scr_id}]@{off:#x}: (sp={got_sp}, fm={got_fm}) != expected ({exp_sp}, {exp_fm})'
        )
        if 'old_level' in gp:
            assert got_lv == int(gp['old_level']), (
                f'a/0/5/6[{scr_id}]@{off:#x}: old_level {got_lv} != expected {int(gp["old_level"])}'
            )
        assert 1 <= new_lv <= 100, f'Invalid gift level {new_lv}'
        struct.pack_into('<H', buf, off + 8, new_lv)
        if 'new_item' in gp:
            assert exp_op == 0x010E, f'Only 0x010E PokemonPartyAddEx supports held item patching (scr_{scr_id})'
            iid = lut.item_id(gp['new_item']) if gp['new_item'] else 0
            struct.pack_into('<H', buf, off + 16, iid)
        n056.files[scr_id] = bytes(buf)
        patched += 1
    return patched


def patch_static_encounters(n056, static_patches: list[dict], lut: BB2Lookup) -> int:
    """Patch curated Unova postgame & Act I/II Johto static wild encounter / gift levels in a/0/5/6
    (WildBattle 0x0174, WildBattleForm 0x0297, and GivePokemon 0x010C) in-place with strict guards."""
    patched = 0
    for sp_cfg in static_patches:
        scr_id = int(sp_cfg['scr_id'])
        off = int(sp_cfg['offset'])
        exp_op = int(sp_cfg['opcode'])
        exp_old = int(sp_cfg['old_level'])
        new_lv = int(sp_cfg['new_level'])
        assert 1 <= new_lv <= 100, f'Invalid static encounter level {new_lv}'
        buf = bytearray(n056.files[scr_id])
        if exp_op == 0x010C:
            got_op, _var_ret, got_sp, _fm, got_lv = struct.unpack_from('<HHHHH', buf, off)
            exp_sp = int(sp_cfg['species_var']) if 'species_var' in sp_cfg else lut.rom_species(sp_cfg['species'])
            assert got_op == exp_op, f'a/0/5/6[{scr_id}]@{off}: opcode {got_op:#x} != expected {exp_op:#x}'
            assert got_sp == exp_sp, f'a/0/5/6[{scr_id}]@{off}: sp={got_sp:#x} != expected {exp_sp:#x}'
            assert got_lv == exp_old, f'a/0/5/6[{scr_id}]@{off}: lv={got_lv} != expected {exp_old}'
            struct.pack_into('<H', buf, off + 8, new_lv)
        else:
            got_op, got_sp, got_lv = struct.unpack_from('<HHH', buf, off)
            exp_sp = int(sp_cfg['species_var']) if 'species_var' in sp_cfg else lut.rom_species(sp_cfg['species'])
            assert got_op == exp_op and exp_op in (0x0174, 0x0297), (
                f'a/0/5/6[{scr_id}]@{off}: opcode {got_op:#x} != expected {exp_op:#x}'
            )
            assert got_sp == exp_sp, f'a/0/5/6[{scr_id}]@{off}: sp={got_sp:#x} != expected {exp_sp:#x}'
            assert got_lv == exp_old, f'a/0/5/6[{scr_id}]@{off}: lv={got_lv} != expected {exp_old}'
            struct.pack_into('<H', buf, off + 4, new_lv)
        n056.files[scr_id] = bytes(buf)
        patched += 1
    return patched


# =============================================================================
# Compiled-ROM HM & Zone-Split Reachability Analyzer (Law 12c & Strategy Maps)
# =============================================================================
# Canonical Unova HM unlock splits in B2W2 / Boundless Black 2 Vol. II:
#   Cut (HM01): Split 1 (Virbank City / Complex)
#   Strength (HM04): Split 3 (Nimbasa City)
#   Surf (HM03): Split 5 (Route 6 — given by Cheren after Clay)
#   Waterfall (HM05): Split 8 (Victory Road — given by Hugh)
HM_UNLOCK_SPLITS: dict[str, int] = {
    'NONE': 0,
    'Cut': 1,
    'Strength': 3,
    'Cut+Strength': 3,
    'Surf': 5,
    'Surf+Cut/Str': 5,
    'Surf+Waterfall': 8,
}

# Minimum story split when each Unova zone first becomes reachable in normal progression
UNOVA_ZONE_MIN_SPLIT: dict[str, int] = {
    'aspertia city': 0, 'route 19': 0, 'floccesy town': 0, 'route 20': 0, 'floccesy ranch': 0,
    'virbank city': 1, 'virbank complex': 1,
    'castelia city': 2, 'castelia sewers': 2, 'castelia park': 2,
    'route 4': 3, 'desert resort': 3, 'relic castle': 3, 'nimbasa city': 3, 'route 16': 3, 'lostlorn forest': 3,
    'route 5': 4, 'driftveil drawbridge': 4, 'driftveil city': 4, 'relic passage': 4,
    'route 6': 5, 'chargestone cave': 5, 'mistralton city': 5, 'route 7': 5, 'mistralton cave': 5, 'celestial tower': 5,
    'lentimas town': 6, 'reversal mountain': 6, 'strange house': 6, 'undella town': 6, 'undella bay': 6,
    'route 13': 6, 'lacunosa town': 6, 'route 12': 6, 'village bridge': 6, 'route 11': 6,
    'opelucid city': 6, 'route 14': 6, 'abundant shrine': 6,
    'route 9': 7, 'route 21': 7, 'humilau city': 7, 'seaside cave': 7, 'route 22': 7,
    'giant chasm': 8, 'route 23': 8, 'victory road': 8, 'pokémon league': 8, 'pokemon league': 8,
    'nuvema town': 9, 'route 1': 9, 'accumula town': 9, 'route 2': 9, 'striaton city': 9,
    'dreamyard': 9, 'route 3': 9, 'wellspring cave': 9, 'nacrene city': 9, 'pinwheel forest': 9,
    'route 15': 9, 'marvelous bridge': 9, 'twist mountain': 9, 'icirrus city': 9,
    'dragonspiral tower': 9, 'route 8': 9, 'moor of icirrus': 9, 'route 17': 9, 'route 18': 9,
    'p2 laboratory': 9, 'clay tunnel': 9, 'black city': 9, 'white forest': 9,
    'nature preserve': 9, 'route 10': 9, 'flower paradise': 9, 'faraway island': 9,
}

# B2W2 Entralink Funfest-only duplicate zone IDs (not reachable in solo overworld play)
ENTRALINK_FUNFEST_ZIDS: set[int] = set(range(288, 317))

_WATER_BEHS = {0x10, 0x11, 0x12, 0x15, 0x17, 0x3D, 0x3E, 0x3F, 0x42, 0x43}
_SHORE_BEHS = {0x41, 0x44}
_WFALL_BEHS = {0x40, 0x13}
_CUT_BEHS   = {0x1D}
_LEDGE_DIRS = {
    0x72: (1, 0), 0x73: (-1, 0), 0x74: (0, -1), 0x75: (0, 1),
    0x38: (1, 0), 0x39: (-1, 0), 0x3A: (0, -1), 0x3B: (0, 1),
}


def _parse_chunk_flags(ch: bytes, cx: int, cz: int, out_grid: dict[tuple[int, int], int]) -> None:
    if len(ch) < 16 or ch[:2] not in (b'WB', b'GC', b'RD'):
        return
    ts = struct.unpack_from('<I', ch, 8)[0]
    if ts + 4 > len(ch):
        return
    tw, th = struct.unpack_from('<HH', ch, ts)
    stride, f_off = (24, 20) if ch[:2] == b'RD' else (8, 4)
    if ts + 4 + tw * th * stride > len(ch):
        return
    bx, bz = cx * 32, cz * 32
    for ti in range(tw * th):
        out_grid[(bx + (ti % tw), bz + (ti // tw))] = struct.unpack_from('<I', ch, ts + 4 + ti * stride + f_off)[0]


def _hm_bfs(
    grid: dict[tuple[int, int], int],
    cuts: set[tuple[int, int]],
    strs: set[tuple[int, int]],
    seeds: list[tuple[int, int]],
    allow_cut: bool,
    allow_str: bool,
    allow_surf: bool,
    allow_wfall: bool,
) -> set[tuple[int, int]]:
    from collections import deque
    q: deque[tuple[int, int]] = deque()
    vis: set[tuple[int, int]] = set()
    for sx, sz in seeds:
        for ox, oz in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0)):
            p = (sx + ox, sz + oz)
            if p in grid and p not in vis:
                fl = grid[p]
                if (fl & 0x00010000) == 0 and (fl & 0xFF) not in _WATER_BEHS:
                    vis.add(p)
                    q.append(p)
    while q:
        cx, cz = q.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = cx + dx, cz + dz
            if (nx, nz) in vis or (nx, nz) not in grid:
                continue
            if (nx, nz) in cuts and not allow_cut:
                continue
            if (nx, nz) in strs and not allow_str:
                continue
            fl = grid[(nx, nz)]
            beh = fl & 0xFF
            blk = (fl & 0x00010000) != 0
            if beh in _LEDGE_DIRS:
                ldx, ldz = _LEDGE_DIRS[beh]
                if (dx, dz) == (ldx, ldz):
                    lx, lz = nx + ldx, nz + ldz
                    if (lx, lz) in grid and (lx, lz) not in vis:
                        vis.add((lx, lz))
                        q.append((lx, lz))
                continue
            if beh in _CUT_BEHS:
                if allow_cut:
                    vis.add((nx, nz))
                    q.append((nx, nz))
                continue
            if beh in _WFALL_BEHS:
                if allow_surf and allow_wfall:
                    vis.add((nx, nz))
                    q.append((nx, nz))
                continue
            if beh in _SHORE_BEHS:
                if allow_surf:
                    vis.add((nx, nz))
                    q.append((nx, nz))
                continue
            if blk:
                continue
            if beh in _WATER_BEHS and not allow_surf:
                continue
            vis.add((nx, nz))
            q.append((nx, nz))
    return vis


class ZoneHMAnalyzer:
    """Fast compiled-ROM BFS HM reachability analyzer for a/0/0/8 + a/0/0/9 + a/1/2/6.
    Only loads chunks within a +-1 chunk neighborhood of each queried zone (~0.3s total)."""

    def __init__(self, rom: ndspy.rom.NintendoDSRom):
        self.zdata = bytes(ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/2')]).files[0])
        self.mat_narc = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/9')])
        self.map_narc = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/8')])
        self.ent_narc = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/1/2/6')])
        self.n_zones = len(self.zdata) // 48
        self._mat_cache: dict[int, tuple[int, int, int, tuple[int, ...], tuple[int, ...] | None]] = {}
        self._zone_cache: dict[int, tuple[set, set, set, set, set, set, set]] = {}
        self._mat0_obs: tuple[set[tuple[int, int]], set[tuple[int, int]]] | None = None
        self._scr_index: dict[int, tuple[int, int, int]] | None = None

    def _get_matrix(self, mat_id: int):
        if mat_id not in self._mat_cache:
            md = bytes(self.mat_narc.files[mat_id])
            hh, mw, mh = struct.unpack_from('<IHH', md, 0)
            nc = mw * mh
            cids = struct.unpack_from(f'<{nc}I', md, 8)
            zids = struct.unpack_from(f'<{nc}I', md, 8 + nc * 4) if hh else None
            self._mat_cache[mat_id] = (hh, mw, mh, cids, zids)
        return self._mat_cache[mat_id]

    def _get_mat0_obstacles(self) -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
        if self._mat0_obs is None:
            cuts, strs = set(), set()
            for zid in range(self.n_zones):
                rec = self.zdata[zid * 48:(zid + 1) * 48]
                _, mid, _ = struct.unpack_from('<HHH', rec, 2)
                if mid != 0:
                    continue
                _, eid = struct.unpack_from('<HH', rec, 20)
                if eid >= len(self.ent_narc.files):
                    continue
                ed = bytes(self.ent_narc.files[eid])
                if len(ed) < 8:
                    continue
                nb, nn = ed[4], ed[5]
                pos = 8 + nb * 20
                for _ in range(nn):
                    if pos + 36 > len(ed):
                        break
                    f = struct.unpack_from('<12HI8s', ed, pos)
                    pos += 36
                    if f[12]:
                        continue
                    gx, gz = struct.unpack_from('<HH', f[13], 0)
                    if f[5] == 10000:
                        cuts.add((gx, gz))
                    elif f[5] == 10004:
                        strs.add((gx, gz))
            self._mat0_obs = (cuts, strs)
        return self._mat0_obs

    def locate_script_items(self) -> dict[int, tuple[int, int, int]]:
        """Map every active a/1/2/6 item-ball (7000..7999) and hidden-item (8000..8999) script_id -> (zid, gx, gz)."""
        if self._scr_index is not None:
            return self._scr_index
        out: dict[int, tuple[int, int, int]] = {}
        for zid in range(self.n_zones):
            rec = self.zdata[zid * 48:(zid + 1) * 48]
            _, eid = struct.unpack_from('<HH', rec, 20)
            if eid >= len(self.ent_narc.files):
                continue
            ed = bytes(self.ent_narc.files[eid])
            if len(ed) < 8:
                continue
            nb, nn = ed[4], ed[5]
            pos = 8
            for _ in range(nb):
                if pos + 20 > len(ed):
                    break
                scr, cond, _d, is_r, u = struct.unpack_from('<HHHH12s', ed, pos)
                pos += 20
                if not is_r and cond == 2 and 8000 <= scr < 9000:
                    gx, gz, _ = struct.unpack_from('<iii', u)
                    out[scr] = (zid, gx, gz)
            for _ in range(nn):
                if pos + 36 > len(ed):
                    break
                f = struct.unpack_from('<12HI8s', ed, pos)
                pos += 36
                if not f[12] and f[1] == 110 and 7000 <= f[5] < 8000:
                    gx, gz = struct.unpack_from('<HH', f[13], 0)
                    out[f[5]] = (zid, gx, gz)
        self._scr_index = out
        return out

    def _get_zone_layers(self, zid: int):
        if zid in self._zone_cache:
            return self._zone_cache[zid]
        rec = self.zdata[zid * 48:(zid + 1) * 48]
        _, mid, _ = struct.unpack_from('<HHH', rec, 2)
        _, eid = struct.unpack_from('<HH', rec, 20)
        if mid >= len(self.mat_narc.files):
            empty = (set(),) * 7
            self._zone_cache[zid] = empty
            return empty
        hh, mw, mh, cids, zids = self._get_matrix(mid)
        own_cells = []
        for z in range(mh):
            for x in range(mw):
                idx = z * mw + x
                cid = cids[idx]
                if cid == 0xFFFFFFFF or cid >= len(self.map_narc.files):
                    continue
                if hh and zids is not None and zids[idx] != zid:
                    continue
                own_cells.append((x, z, cid))
        own_grid: dict[tuple[int, int], int] = {}
        for x, z, cid in own_cells:
            _parse_chunk_flags(bytes(self.map_narc.files[cid]), x, z, own_grid)

        # For matrix 0 seamless overworld zones, include immediate +-1 neighbor chunks so border-connected roads stay connected!
        bfs_grid = dict(own_grid)
        if mid == 0 and own_cells:
            xs = [x for x, _, _ in own_cells]
            zs = [z for _, z, _ in own_cells]
            x0, x1 = max(0, min(xs) - 1), min(mw - 1, max(xs) + 1)
            z0, z1 = max(0, min(zs) - 1), min(mh - 1, max(zs) + 1)
            own_set = {(x, z) for x, z, _ in own_cells}
            for z in range(z0, z1 + 1):
                for x in range(x0, x1 + 1):
                    if (x, z) in own_set:
                        continue
                    cid = cids[z * mw + x]
                    if cid != 0xFFFFFFFF and cid < len(self.map_narc.files):
                        _parse_chunk_flags(bytes(self.map_narc.files[cid]), x, z, bfs_grid)

        cuts, strs, warps = set(), set(), []
        if eid < len(self.ent_narc.files):
            ed = bytes(self.ent_narc.files[eid])
            if len(ed) >= 8:
                nb, nn, nw = ed[4], ed[5], ed[6]
                pos = 8 + nb * 20
                for _ in range(nn):
                    if pos + 36 > len(ed):
                        break
                    f = struct.unpack_from('<12HI8s', ed, pos)
                    pos += 36
                    if f[12]:
                        continue
                    gx, gz = struct.unpack_from('<HH', f[13], 0)
                    if f[5] == 10000:
                        cuts.add((gx, gz))
                    elif f[5] == 10004:
                        strs.add((gx, gz))
                for _ in range(nw):
                    if pos + 20 > len(ed):
                        break
                    _dz, _dw, _u4, _tr, is_r, u = struct.unpack_from('<HHBBH12s', ed, pos)
                    pos += 20
                    if is_r:
                        continue
                    wx, _wy, wz, *_ = struct.unpack_from('<6H', u)
                    warps.append((wx // 16, wz // 16))
        if mid == 0:
            cuts, strs = self._get_mat0_obstacles()

        # Pick seed from largest walkable land component among zone's warps (or fallback to largest land component in zone)
        best_seeds: list[tuple[int, int]] = []
        best_sz = -1
        for w in warps:
            v = _hm_bfs(own_grid, cuts, strs, [w], False, False, False, False)
            if len(v) > best_sz:
                best_sz = len(v)
                best_seeds = [w]
        if best_sz <= 0 and own_grid:
            for p, fl in own_grid.items():
                if (fl & 0x00010000) == 0 and (fl & 0xFF) not in _WATER_BEHS:
                    v = _hm_bfs(own_grid, cuts, strs, [p], False, False, False, False)
                    if len(v) > best_sz:
                        best_sz = len(v)
                        best_seeds = [p]
                        if best_sz >= 80:
                            break

        layers = (
            _hm_bfs(bfs_grid, cuts, strs, best_seeds, False, False, False, False),
            _hm_bfs(bfs_grid, cuts, strs, best_seeds, True,  False, False, False),
            _hm_bfs(bfs_grid, cuts, strs, best_seeds, False, True,  False, False),
            _hm_bfs(bfs_grid, cuts, strs, best_seeds, True,  True,  False, False),
            _hm_bfs(bfs_grid, cuts, strs, best_seeds, False, False, True,  False),
            _hm_bfs(bfs_grid, cuts, strs, best_seeds, True,  True,  True,  False),
            _hm_bfs(bfs_grid, cuts, strs, best_seeds, True,  True,  True,  True),
        )
        self._zone_cache[zid] = layers
        return layers

    def required_hm(self, zid: int, gx: int, gz: int) -> tuple[str, int]:
        """Return (hm_label, unlock_split) required to reach tile (gx, gz) inside zone zid."""
        r0, rc, rs, rcs, rsf, ralls, rall = self._get_zone_layers(zid)
        adj = ((gx, gz), (gx + 1, gz), (gx - 1, gz), (gx, gz + 1), (gx, gz - 1))
        if any(p in r0 for p in adj):
            return 'NONE', 0
        if any(p in rc for p in adj):
            return 'Cut', 1
        if any(p in rs for p in adj):
            return 'Strength', 3
        if any(p in rcs for p in adj):
            return 'Cut+Strength', 3
        if any(p in rsf for p in adj):
            return 'Surf', 5
        if any(p in ralls for p in adj):
            return 'Surf+Cut/Str', 5
        if any(p in rall for p in adj):
            return 'Surf+Waterfall', 8
        return 'OTHER', 9


# =============================================================================
# Law 11b: Canonical Logical-Area Map, Base-Stage Catchability, Multi-Area Floor
# & Anti-Monoculture Constants (all 212 reachable Black 2 encounter tables)
# =============================================================================
# 7 unreachable White 2 version-exclusive tables (W2 Reversal Mtn 55..60 & W2 Route 4 105)
W2_ONLY_ENC_IDS: frozenset[int] = frozenset({55, 56, 57, 58, 59, 60, 105})

# Canonical logical-area overrides for non-HABITAT_ENC_MAP tables (Unova specials + all Johto).
# Avoids raw a/0/1/2 place_name_id collisions where BB2 reuses Unova place IDs on Johto maps.
_EXTRA_ENC_LOGICAL_AREAS: dict[int, str] = {
    31: 'Victory Road',
    135: 'Pledge Grove',
    136: 'Flower Paradise',
    **{e: 'Mt. Silver' for e in range(137, 145)},
    145: 'Route 10',
    146: 'Faraway Island',
    147: 'Olivine City',
    148: 'Route 29',
    149: 'Route 30',
    150: 'Route 31',
    151: 'Violet City',
    152: 'Route 32',
    153: 'Route 33',
    154: 'Route 34',
    155: 'Route 35',
    156: 'Route 36',
    157: 'Route 37',
    158: 'Ecruteak City',
    159: 'Route 38',
    160: 'Route 39',
    161: 'Route 46',
    162: 'Ruins of Alph',
    163: 'Route 42',
    164: 'Route 43',
    165: 'Lake of Rage',
    166: 'Route 44',
    167: 'Blackthorn City',
    168: 'Route 40',
    169: 'Cianwood City',
    170: 'Route 41',
    171: 'Burned Tower',
    172: 'Burned Tower',
    173: 'Sprout Tower',
    174: 'Sprout Tower',
    175: 'Union Cave',
    176: 'Union Cave',
    177: 'Union Cave',
    178: 'Ilex Forest',
    179: 'Slowpoke Well',
    180: 'Slowpoke Well',
    181: 'National Park',
    182: 'Route 45',
    183: 'Route 47',
    184: 'Route 48',
    185: "Dragon's Den",
    186: 'Cliff Edge Gate',
    187: 'Tohjo Falls',
    **{e: 'Bell Tower' for e in range(188, 198)},
    198: 'Johto Victory Road',
    199: 'Johto Victory Road',
    200: 'Johto Victory Road',
    201: 'Mt. Mortar',
    202: 'Mt. Mortar',
    203: 'Mt. Mortar',
    204: 'Dark Cave',
    205: 'Dark Cave',
    206: 'Cherrygrove City',
    207: 'Route 27',
    **{e: 'Ice Path' for e in range(208, 212)},
    212: 'Route 28',
    213: 'Cliff Cave',
    **{e: 'Whirl Islands' for e in range(214, 218)},
    218: 'Ruins of Alph',
}


def build_enc_to_logical_area() -> dict[int, str]:
    """Return {enc_id: logical_area_name} for all 212 reachable Black 2 encounter tables."""
    out: dict[int, str] = {}
    for _hidx, (_pid, label, eids) in HABITAT_ENC_MAP.items():
        for eid in eids:
            if eid not in W2_ONLY_ENC_IDS:
                out[eid] = label
    for eid, label in _EXTRA_ENC_LOGICAL_AREAS.items():
        if eid not in W2_ONLY_ENC_IDS:
            out[eid] = label
    return out


ENC_TO_LOGICAL_AREA: dict[int, str] = build_enc_to_logical_area()

LAW8Y_MAX_AREAS_PER_SPECIES: int = 8

# Principled Law 11b-ii Multi-Route Floor (>=2 logical areas) exemptions:
# Starters (Law 10c), Johto Paradox landmarks, Fossils, Law 9b non-pseudo Ultra-Rares, & 6 Lore Specials.
LAW8Y_MULTI_AREA_EXEMPT_FAMILIES: frozenset[str] = frozenset(
    norm_key(x) for x in (
        # 27 Starters (governed by Law 10c)
        'Bulbasaur', 'Charmander', 'Squirtle', 'Chikorita', 'Cyndaquil', 'Totodile',
        'Treecko', 'Torchic', 'Mudkip', 'Turtwig', 'Chimchar', 'Piplup',
        'Snivy', 'Tepig', 'Oshawott', 'Chespin', 'Fennekin', 'Froakie',
        'Rowlet', 'Litten', 'Popplio', 'Grookey', 'Scorbunny', 'Sobble',
        'Sprigatito', 'Fuecoco', 'Quaxly',
        # 14 Paradox landmarks
        'Great Tusk', 'Scream Tail', 'Brute Bonnet', 'Flutter Mane', 'Slither Wing', 'Sandy Shocks', 'Roaring Moon',
        'Iron Treads', 'Iron Bundle', 'Iron Hands', 'Iron Jugulis', 'Iron Moth', 'Iron Thorns', 'Iron Valiant',
        # 15 Fossil lines
        'Omanyte', 'Kabuto', 'Aerodactyl', 'Lileep', 'Anorith', 'Cranidos', 'Shieldon',
        'Tirtouga', 'Archen', 'Tyrunt', 'Amaura', 'Dracozolt', 'Arctozolt', 'Dracovish', 'Arctovish',
        # 6 Law 9b non-pseudo Ultra-Rares (all 10 Pseudos satisfy >=2 logical areas!)
        'Feebas', 'Larvesta', 'Spiritomb', 'Rotom', 'Zorua', 'Gimmighoul',
        # 6 Lore / Gimmick Specials
        'Unown', 'Smeargle', 'Type: Null', 'Meltan', 'Castform', 'Kecleon',
    )
)

# Evolving Legendaries/Mythicals exempt from Law 11b-i wild base-stage catchability
LAW8Y_BASE_STAGE_EXEMPT: frozenset[str] = frozenset(
    norm_key(x) for x in ('Cosmog', 'Type: Null', 'Poipole', 'Kubfu', 'Meltan')
)

# Regional base forms explicitly required by Law 11b-i alongside all Form-0 evolving base stages
LAW8Y_REQUIRED_REGIONAL_BASES: tuple[tuple[str, int], ...] = (
    ('Rattata', 1), ('Sandshrew', 1), ('Vulpix', 1), ('Diglett', 1), ('Meowth', 1), ('Meowth', 2),
    ('Growlithe', 1), ('Geodude', 1), ('Ponyta', 1), ('Slowpoke', 1), ("Farfetch'd", 1),
    ('Grimer', 1), ('Voltorb', 1), ('Wooper', 1), ('Qwilfish', 1), ('Sneasel', 1),
    ('Corsola', 1), ('Zigzagoon', 1), ('Darumaka', 1), ('Yamask', 1), ('Zorua', 1),
    ('Basculin', 2), ('Shellos', 1),
)


# =============================================================================
# Law 14 (Battle Facilities): Battle Subway & PWT RNG-Cheese Sanitizer
#   Eliminates BrightPowder, Lax Incense, Quick Claw, King's Rock, Razor Fang,
#   Double Team, Minimize, Swagger, and OHKO moves across all 6 facility NARCs.
# =============================================================================
BATTLE_FACILITY_NARCS: tuple[str, ...] = (
    'a/2/1/1',  # Battle Subway Pokémon sets (1,658)
    'a/2/5/0',  # PWT Driftveil / Rental / Mix sets (1,000)
    'a/2/5/3',  # PWT Unova / Type Experts sets (1,000)
    'a/2/5/6',  # PWT World Leaders / Champions sets (1,000)
    'a/2/5/7',  # PWT Download / Mirror Subway sets (1,000)
    'a/2/6/1',  # PWT Gym Leaders / Masters sets (1,478)
)

_FACILITY_ITEM_REPLACEMENTS: dict[str, str] = {
    'brightpowder': 'Sitrus Berry',
    'laxincense':   'Sitrus Berry',
    'quickclaw':    'Lum Berry',
    'kingsrock':    'Scope Lens',
    'razorfang':    'Scope Lens',
}

_FACILITY_MOVE_FALLBACKS: dict[str, tuple[str, ...]] = {
    'doubleteam': (
        'Protect', 'Substitute', 'Recover', 'Roost', 'Moonlight', 'Synthesis', 'Softboiled',
        'Rest', 'Calm Mind', 'Bulk Up', 'Swords Dance', 'Nasty Plot', 'Agility', 'Toxic',
        'Will-O-Wisp', 'Thunder Wave', 'Taunt', 'Encore', 'Light Screen', 'Reflect',
        'Quick Attack', 'Ice Beam', 'Thunderbolt', 'Flamethrower', 'Shadow Ball', 'Return',
    ),
    'minimize': (
        'Protect', 'Substitute', 'Recover', 'Softboiled', 'Moonlight', 'Rest', 'Calm Mind',
        'Acid Armor', 'Iron Defense', 'Toxic', 'Thunder Wave', 'Flamethrower', 'Ice Beam',
        'Sludge Bomb', 'Shadow Ball', 'Return',
    ),
    'swagger': (
        'Taunt', 'Toxic', 'Thunder Wave', 'Will-O-Wisp', 'Encore', 'Foul Play', 'Knock Off',
        'Crunch', 'Dark Pulse', 'Swords Dance', 'Work Up', 'Bulk Up', 'Protect', 'Substitute',
        'Return', 'Facade',
    ),
    'sheercold': (
        'Ice Beam', 'Blizzard', 'Icicle Crash', 'Freeze-Dry', 'Avalanche', 'Ice Punch',
        'Ice Shard', 'Surf', 'Hydro Pump', 'Protect', 'Substitute', 'Return',
    ),
    'fissure': (
        'Earthquake', 'Earth Power', 'Drill Run', 'High Horsepower', 'Bulldoze', 'Rock Slide',
        'Stone Edge', 'Superpower', 'Iron Head', 'Body Slam', 'Protect', 'Return',
    ),
    'horndrill': (
        'Megahorn', 'Iron Head', 'Smart Strike', 'Drill Run', 'Earthquake', 'Waterfall',
        'Liquidation', 'Body Slam', 'Double-Edge', 'Return', 'Facade', 'Protect',
    ),
    'guillotine': (
        'X-Scissor', 'Close Combat', 'Brick Break', 'Night Slash', 'Crunch', 'Knock Off',
        'Iron Head', 'Crabhammer', 'Liquidation', 'Rock Slide', 'Swords Dance', 'Return', 'Protect',
    ),
    'acupressure': (
        'Swords Dance', 'Bulk Up', 'Calm Mind', 'Hone Claws', 'Coil', 'Work Up',
        'Agility', 'Protect', 'Substitute', 'Toxic', 'Knock Off', 'Crunch',
    ),
    'metronome': (
        'Body Slam', 'Return', 'Play Rough', 'Moonblast', 'Dazzling Gleam', 'Psychic',
        'Flamethrower', 'Ice Beam', 'Thunderbolt', 'Shadow Ball', 'Brick Break', 'Protect',
    ),
}


CHARGE = set('solarblade solarbeam phantomforce shadowforce skyattack geomancy skullbash '
             'razorwind meteorbeam electroshot freezeshock iceburn fly dig dive bounce'.lower().split())


# Law 15b covers duplicate effects and items whose trigger the ability prevents.
_REDUNDANT_ITEMS = {
    'focussash': {'sturdy'},
    'airballoon': {'levitate', 'eartheater'},
    'safetygoggles': {'overcoat'},
    'widelens': {'noguard'},
    'zoomlens': {'noguard'},
    'protectivepads': {'longreach'},
    'cheriberry': {'limber', 'purifyingsalt'},
    'chestoberry': {'insomnia', 'vitalspirit', 'sweetveil', 'purifyingsalt'},
    'pechaberry': {'immunity', 'pastelveil', 'purifyingsalt'},
    'rawstberry': {'waterveil', 'waterbubble', 'thermalexchange', 'purifyingsalt'},
    'aspearberry': {'magmaarmor', 'purifyingsalt'},
    'persimberry': {'owntempo'},
}


def ability_item_issue(ability, item, moves):
    """Check a trainer's effective ability and held item, allowing deliberate item transfers."""
    ab, it = norm_key(ability), norm_key(item or '')
    if not it:
        return None
    if ab in _REDUNDANT_ITEMS.get(it, ()):
        return 'item duplicates protection or accuracy already provided by the ability'
    if any(norm_key(m) in {'trick', 'switcheroo', 'fling'} for m in moves):
        return None
    if ab == 'klutz':
        return 'Klutz disables the held item'
    if (it == 'flameorb' and ab in _REDUNDANT_ITEMS['rawstberry']
            or it == 'toxicorb' and ab in _REDUNDANT_ITEMS['pechaberry']):
        return 'ability prevents the orb from inflicting its status'
    return None


_TRAPPING_MOVES = frozenset("""
    bind wrap firespin whirlpool sandtomb clamp magmastorm infestation snaptrap thundercage
""".split())

_SELF_DROP_MOVES = frozenset("""
    overheat leafstorm dracometeor psychoboost fleurcannon makeitrain superpower
    closecombat headlongrush armorcannon dragonascent vcreate hammerarm icehammer
    shellsmash clangingscales hyperspacefury spinout curse scaleshot
""".split())

_LAGGING_OK_MOVES = frozenset("""
    trick switcheroo fling gyroball payback avalanche revenge metalburst counter mirrorcoat
""".split())


def item_issue(item, moves):
    """Return a definite incompatibility. Conditional payoffs are audited separately."""
    if item == 'powerherb' and not moves & CHARGE:
        return 'no accelerated move'
    if item == 'lightclay' and not moves & {'reflect', 'lightscreen', 'auroraveil'}:
        return 'no screen'
    if item == 'bindingband' and not moves & _TRAPPING_MOVES:
        return 'no partial-trapping move'
    if item == 'whiteherb' and not moves & _SELF_DROP_MOVES:
        return 'no self-stat-dropping move'
    if item in ('fullincense', 'laggingtail') and not moves & _LAGGING_OK_MOVES:
        return 'moves last without Trick/Switcheroo/Fling/payoff'
    return None


# A stranded support set must still be able to act after turn one.
CONDITIONAL_ATTACKS = frozenset("""
    firstimpression fakeout dreameater belch explosion selfdestruct mistyexplosion
    finalgambit memento counter mirrorcoat metalburst suckerpunch upperhand
    lastresort fling spitup synchronoise snore naturalgift shelltrap focuspunch
    comeuppance endeavor superfang naturesmadness ruination
""".split())


def facility_ability_item_issue(personal, lut, species, form, item, moves):
    """Facility records have no fixed ability. Check both regular slots for this form."""
    if not species or not item:
        return None
    stats = read_personal(personal.files[personal_index_for(personal, species, form)])
    for aid in dict.fromkeys((stats['ability1'], stats['ability2'])):
        if aid:
            ability = lut.ability_names[aid]
            issue = ability_item_issue(ability, lut.item_names[item], moves)
            if issue:
                return f'{lut.species_names[species]} {ability} + {lut.item_names[item]}: {issue}'
    return None


def facility_progress(moves, lut, n021):
    """Retain indirect win conditions even on a last surviving support mon."""
    return any(m and ((n021.files[m][2] and norm_key(lut.move_names[m]) not in CONDITIONAL_ATTACKS) or norm_key(lut.move_names[m]) in {
        'toxic', 'willowisp', 'leechseed', 'perishsong', 'naturepower'
    }) for m in moves)


def sanitize_battle_facility_narc(
    narc: ndspy.narc.NARC,
    lut: BB2Lookup,
    n016: ndspy.narc.NARC,
    n018: ndspy.narc.NARC,
    n021: ndspy.narc.NARC,
    tm_bit_by_move: dict[int, int] | None = None,
) -> tuple[int, int]:
    """Sanitize Law 14 RNG-cheese items & moves in-place across a 16-byte Battle Subway/PWT NARC.

    Returns (items_replaced, moves_replaced).
    """
    item_map: dict[int, int] = {
        lut.item_id(k): lut.item_id(v)
        for k, v in _FACILITY_ITEM_REPLACEMENTS.items()
    }
    move_map: dict[int, list[int]] = {}
    for k, cands in _FACILITY_MOVE_FALLBACKS.items():
        try:
            bmid = lut.move_id(k)
        except KeyError:
            continue
        cids: list[int] = []
        for cn in cands:
            try:
                cids.append(lut.move_id(cn))
            except KeyError:
                pass
        move_map[bmid] = cids
    banned_mids = set(move_map.keys())
    protect_id = lut.move_id('Protect')
    cb_iid = lut.item_id('Choice Band')
    cs_iid = lut.item_id('Choice Scarf')
    csp_iid = lut.item_id('Choice Specs')
    choice_iids = {cb_iid, cs_iid, csp_iid}
    av_iid = lut.item_id('Assault Vest')
    bs_iid = lut.item_id('Black Sludge')
    sitrus_iid = lut.item_id('Sitrus Berry')
    trick_mids = {lut.move_id('Trick'), lut.move_id('Switcheroo')}

    # Cache per-(species, form) legal move pools (level-up + TM01..TM95)
    pool_cache: dict[tuple[int, int], list[int]] = {}

    def _legal_pool(rom_species: int, fm: int) -> list[int]:
        key = (rom_species, fm)
        if key in pool_cache:
            return pool_cache[key]
        mvs: list[int] = []
        seen: set[int] = set()
        if 0 < rom_species < len(n016.files):
            personal_index = personal_index_for(n016, rom_species, fm)
            if personal_index < len(n018.files):
                ls_raw = bytes(n018.files[personal_index])
                for off_l in range(0, len(ls_raw) - 3, 4):
                    mid, _lv = struct.unpack_from('<HH', ls_raw, off_l)
                    if mid == 0xFFFF and _lv == 0xFFFF:
                        break
                    if mid > 0 and mid not in banned_mids and mid not in seen:
                        seen.add(mid)
                        mvs.append(mid)
            if tm_bit_by_move and personal_index < len(n016.files):
                pbuf = bytes(n016.files[personal_index])
                if len(pbuf) >= 53:
                    tm_bytes = pbuf[40:53]
                    for mid, bit_i in tm_bit_by_move.items():
                        if mid not in banned_mids and mid not in seen:
                            if (tm_bytes[bit_i >> 3] >> (bit_i & 7)) & 1:
                                seen.add(mid)
                                mvs.append(mid)
        pool_cache[key] = mvs
        return mvs

    items_fixed = 0
    moves_fixed = 0
    for idx, raw in enumerate(narc.files):
        if len(raw) != 16:
            continue
        sp, m1, m2, m3, m4, ev, nat, it, fm = struct.unpack('<HHHHHBBHH', raw)
        changed = False
        if it in item_map:
            it = item_map[it]
            items_fixed += 1
            changed = True
        elif it == bs_iid and 0 < sp < len(n016.files):
            personal_index_bs = personal_index_for(n016, sp, fm)
            pr_bs = read_personal(bytes(n016.files[personal_index_bs]))
            if pr_bs['type1'] != 3 and pr_bs['type2'] != 3:
                it = sitrus_iid
                items_fixed += 1
                changed = True
        mvs = [m1, m2, m3, m4]
        seen_in_set: set[int] = set()
        dup_slots: set[int] = set()
        for slot_i, mv in enumerate(mvs):
            if mv > 0:
                if mv in seen_in_set:
                    dup_slots.add(slot_i)
                else:
                    seen_in_set.add(mv)
        has_trick = any(m in trick_mids for m in mvs)
        _choice_bad_nks = {
            'firstimpression', 'fakeout', 'hyperbeam', 'gigaimpact', 'rockwrecker',
            'blastburn', 'hydrocannon', 'frenzyplant', 'roaroftime', 'prismaticlaser',
            'eternabeam', 'meteorassault',
        }
        anti_syn_slots: set[int] = set()
        if (it in choice_iids and not has_trick) or it == av_iid:
            for slot_i, mv in enumerate(mvs):
                if 0 < mv < len(n021.files) and (
                    n021.files[mv][2] == 0
                    or (it in choice_iids and not has_trick and norm_key(lut.move_names[mv]) in _choice_bad_nks)
                ):
                    anti_syn_slots.add(slot_i)
        # Swap Rest off any facility mon whose regular ability slots include sleep/status immunity (Insomnia/Vital Spirit/Purifying Salt)
        rest_mid = lut.move_id('Rest')
        if rest_mid in mvs and 0 < sp < len(n016.files):
            _pr_rs = read_personal(bytes(n016.files[personal_index_for(n016, sp, fm)]))
            _ab_nks_rs = {norm_key(lut.ability_names[a]) for a in (_pr_rs['ability1'], _pr_rs['ability2']) if a}
            if _ab_nks_rs & {'insomnia', 'vitalspirit', 'purifyingsalt', 'sweetveil', 'comatose'}:
                for slot_i, mv in enumerate(mvs):
                    if mv == rest_mid:
                        rep_rs = next((c for c in (lut.move_id('Pain Split'), protect_id) if c not in mvs), protect_id)
                        mvs[slot_i] = rep_rs
                        moves_fixed += 1
                        changed = True
        if any(m in banned_mids for m in mvs) or dup_slots or anti_syn_slots:
            legal = _legal_pool(sp, fm)
            legal_set = set(legal)
            for slot_i, mv in enumerate(mvs):
                if mv not in banned_mids and slot_i not in dup_slots and slot_i not in anti_syn_slots:
                    continue
                need_dmg = slot_i in anti_syn_slots or (it in choice_iids and not has_trick) or it == av_iid
                pref_cat = 1 if it == cb_iid else (2 if it == csp_iid else 0)
                cur_set = set(mvs)
                rep = 0
                # 1. Prefer curated role-matched fallback that is actually legal for this species
                for cand in move_map.get(mv, ()):
                    if cand in legal_set and cand not in cur_set:
                        if need_dmg and (cand >= len(n021.files) or n021.files[cand][2] == 0):
                            continue
                        if it in choice_iids and norm_key(lut.move_names[cand]) in _choice_bad_nks:
                            continue
                        rep = cand
                        break
                # 2. Fallback to highest-BP reliable non-conditional move from the species' own movepool
                if rep == 0 and legal:
                    best_score = -1
                    for cand in legal:
                        if cand in cur_set or cand >= len(n021.files):
                            continue
                        cnk = norm_key(lut.move_names[cand])
                        if cnk in CONDITIONAL_ATTACKS or cnk in _choice_bad_nks:
                            continue
                        cat = n021.files[cand][2]
                        bp = n021.files[cand][3]
                        if need_dmg and (cat == 0 or bp == 0):
                            continue
                        score = bp + (25 if pref_cat and cat == pref_cat else 0)
                        if score > best_score:
                            best_score = score
                            rep = cand
                # 3. Last resort (e.g. gimmick species): Protect or first non-duplicate fallback
                if rep == 0:
                    for cand in ([lut.move_id('Return')] if need_dmg else [protect_id]) + list(move_map.get(mv, ())):
                        if cand not in cur_set:
                            rep = cand
                            break
                mvs[slot_i] = rep
                moves_fixed += 1
                changed = True
        # Retyped-STAB rescue: if a facility set carries damaging moves but ZERO damaging moves matching its current Vol. II typing,
        # upgrade its weakest non-STAB damaging slot to the strongest legal damaging STAB move!
        if 0 < sp < len(n016.files):
            personal_index_st = personal_index_for(n016, sp, fm)
            pr_st = read_personal(bytes(n016.files[personal_index_st]))
            cur_types = {pr_st['type1'], pr_st['type2']}
            dmg_slots = [
                (si, m, n021.files[m][0], n021.files[m][2], n021.files[m][3])
                for si, m in enumerate(mvs)
                if 0 < m < len(n021.files) and n021.files[m][2] in (1, 2) and n021.files[m][3] > 0
            ]
            if dmg_slots and not any(mt in cur_types for _, _, mt, _, _ in dmg_slots):
                legal_st = _legal_pool(sp, fm)
                pref_cat_st = 1 if (it == cb_iid or pr_st['atk'] > pr_st['spa']) else 2
                cur_set_st = set(mvs)
                best_stab = 0
                best_stab_sc = -1
                for cand in legal_st:
                    if cand in cur_set_st or cand >= len(n021.files) or norm_key(lut.move_names[cand]) in CONDITIONAL_ATTACKS:
                        continue
                    mt, mc, mbp = n021.files[cand][0], n021.files[cand][2], n021.files[cand][3]
                    if mt not in cur_types or mc not in (1, 2) or mbp < 40:
                        continue
                    sc = mbp + (30 if mc == pref_cat_st else 0)
                    if sc > best_stab_sc:
                        best_stab_sc = sc
                        best_stab = cand
                if best_stab:
                    weak_si = min(dmg_slots, key=lambda x: x[4])[0]
                    mvs[weak_si] = best_stab
                    moves_fixed += 1
                    changed = True
            # Post-rebalance Atk/SpA polarization rescue: if a species has a >20-pt stat gap
            # and its facility moveset runs >=2 attacks entirely in the weaker category without
            # strong matching setup (or any gap>=35 even with weak setup), rebuild those slots + EV/Nature!
            if abs(pr_st['atk'] - pr_st['spa']) >= 21 and len(dmg_slots) >= 1:
                pref_cat_pol = 1 if pr_st['atk'] > pr_st['spa'] else 2
                wrong_cat_pol = 2 if pref_cat_pol == 1 else 1
                _EXEMPT_POL = {'bodypress', 'foulplay', 'knockoff', 'uturn', 'flipturn', 'voltswitch', 'rapidspin', 'fakeout', 'icywind', 'bulldoze', 'nightshade', 'seismictoss'}
                _SETUP_FOR_WRONG = ({'nastyplot', 'calmmind', 'quiverdance', 'tailglow'} if wrong_cat_pol == 2
                                    else ({'swordsdance', 'dragondance', 'bulkup', 'coil', 'bellydrum', 'shiftgear'}
                                          if abs(pr_st['atk'] - pr_st['spa']) >= 40
                                          else {'swordsdance', 'dragondance', 'bulkup', 'curse', 'coil', 'bellydrum', 'shiftgear'}))
                cur_nks_pol = {norm_key(lut.move_names[m]) for m in mvs if m}
                non_exempt_dmg = [
                    (si, m, mt, mc, mbp) for si, m, mt, mc, mbp in dmg_slots
                    if norm_key(lut.move_names[m]) not in _EXEMPT_POL
                ]
                if (len(non_exempt_dmg) >= 1
                        and all(mc == wrong_cat_pol for _, _, _, mc, _ in non_exempt_dmg)
                        and not (cur_nks_pol & _SETUP_FOR_WRONG)):
                    legal_pol = [
                        c for c in _legal_pool(sp, fm)
                        if c < len(n021.files) and n021.files[c][2] == pref_cat_pol and n021.files[c][3] >= 55
                        and norm_key(lut.move_names[c]) not in CONDITIONAL_ATTACKS
                    ]
                    if len(legal_pol) >= len(non_exempt_dmg):
                        # Pick best distinct-type STABs first, then coverage
                        used_types_pol: set[int] = set()
                        picked_pol: list[int] = []
                        cur_keep = {mvs[i] for i in range(4) if i not in {x[0] for x in non_exempt_dmg}}
                        for stab_pass in (True, False):
                            cands = sorted(
                                [c for c in legal_pol if c not in cur_keep and c not in picked_pol
                                 and ((n021.files[c][0] in cur_types) == stab_pass)],
                                key=lambda c: (n021.files[c][3] <= 120, n021.files[c][3]),
                                reverse=True,
                            )
                            for c in cands:
                                ct = n021.files[c][0]
                                if ct not in used_types_pol:
                                    picked_pol.append(c)
                                    used_types_pol.add(ct)
                                    if len(picked_pol) >= len(non_exempt_dmg):
                                        break
                            if len(picked_pol) >= len(non_exempt_dmg):
                                break
                        if len(picked_pol) >= len(non_exempt_dmg):
                            for (si, _, _, _, _), new_m in zip(non_exempt_dmg, picked_pol):
                                mvs[si] = new_m
                                moves_fixed += 1
                            # If Curse was paired with now-Special moves on a >=40 SpA-biased mon, swap Curse -> Protect/Recover
                            if pref_cat_pol == 2:
                                curse_id = lut.move_id('Curse')
                                for ci in range(4):
                                    if mvs[ci] == curse_id:
                                        rep_c = next((c for c in _legal_pool(sp, fm) if c not in mvs and norm_key(lut.move_names[c]) in ('recover', 'calmmind', 'amnesia', 'protect')), protect_id)
                                        if rep_c not in mvs:
                                            mvs[ci] = rep_c
                                            moves_fixed += 1
                            # Flip EV bit (bit1=Atk <-> bit4=SpA) and nature (Adamant/Jolly <-> Modest/Timid)
                            if pref_cat_pol == 1:
                                if ev & 0x10:
                                    ev = (ev & ~0x10) | 0x02
                                if nat in (10, 15, 16, 17, 18, 19):
                                    nat = 13 if pr_st['spe'] >= 85 else 3
                                if it == csp_iid:
                                    it = cb_iid
                            else:
                                if ev & 0x02:
                                    ev = (ev & ~0x02) | 0x10
                                if nat in (1, 2, 3, 4, 13):
                                    nat = 10 if pr_st['spe'] >= 85 else 15
                                if it == cb_iid:
                                    it = csp_iid
                            changed = True
            # Backwards / orphaned setup rescue (e.g. Claydol Calm Mind / Houndour Howl with 0 matching attacks):
            _PHYS_SU = {'swordsdance', 'dragondance', 'bulkup', 'coil', 'bellydrum', 'honeclaws', 'shiftgear', 'victorydance', 'howl', 'tidyup'}
            _SPEC_SU = {'nastyplot', 'calmmind', 'quiverdance', 'tailglow', 'geomancy'}
            _n_p_now = sum(1 for m in mvs if 0 < m < len(n021.files) and n021.files[m][2] == 1 and n021.files[m][3] > 0)
            _n_s_now = sum(1 for m in mvs if 0 < m < len(n021.files) and n021.files[m][2] == 2 and n021.files[m][3] > 0)
            for si_su, m_su in enumerate(mvs):
                if not m_su:
                    continue
                nk_su = norm_key(lut.move_names[m_su])
                if (nk_su in _PHYS_SU and _n_p_now == 0) or (nk_su in _SPEC_SU and _n_s_now == 0):
                    want_cat = 2 if (_n_s_now > 0 or (_n_p_now == 0 and pr_st['spa'] >= pr_st['atk'])) else 1
                    pool_su = [
                        c for c in _legal_pool(sp, fm)
                        if c not in mvs and c < len(n021.files) and n021.files[c][2] == want_cat and 50 <= n021.files[c][3] <= 120
                        and norm_key(lut.move_names[c]) not in CONDITIONAL_ATTACKS
                    ]
                    if pool_su:
                        mvs[si_su] = max(pool_su, key=lambda c: (n021.files[c][0] in cur_types, n021.files[c][3]))
                        moves_fixed += 1
                        changed = True
                        if want_cat == 1:
                            _n_p_now += 1
                        else:
                            _n_s_now += 1
        # Check the final moves, since even a legal STAB substitution can orphan an item.
        if 0 < sp < len(n016.files) and not facility_progress(mvs, lut, n021):
            keep = {'followme', 'batonpass', 'lovelykiss', 'hypnosis', 'stealthrock', 'healpulse', 'trick', 'switcheroo'}
            slot = next((i for i, m in enumerate(mvs) if norm_key(lut.move_names[m]) not in keep), 0)
            # Prefer repeatable STAB over a high-power self-KO or recharge turn.
            pool = [m for m in _legal_pool(sp, fm) if m < len(n021.files)
                    and n021.files[m][2] and 40 <= n021.files[m][3] <= 100
                    and norm_key(lut.move_names[m]) not in CONDITIONAL_ATTACKS and m not in mvs]
            # Sketch gives Smeargle legal attacks outside its level/TM pool.
            if not pool and lut.species_names[sp] == 'Smeargle':
                pool = [lut.move_id('Swift')]
            if pool:
                slot = next((i for i, m in enumerate(mvs) if norm_key(lut.move_names[m]) in CONDITIONAL_ATTACKS), slot)
                preferred = 1 if pr_st['atk'] > pr_st['spa'] else 2
                mvs[slot] = max(pool, key=lambda m: (n021.files[m][0] in cur_types,
                                n021.files[m][2] == preferred, n021.files[m][3]))
                moves_fixed += 1
                changed = True
        # Universal Facility Nature & EV Coherence Rescue (runs after ALL move edits):
        # never leave -Atk/+SpA nature or SpA EVs on pure-physical sets, or -SpA/+Atk nature or Atk EVs on pure-special sets!
        if 0 < sp < len(n016.files):
            _final_ne_cats = {
                n021.files[m][2] for m in mvs
                if 0 < m < len(n021.files) and n021.files[m][2] in (1, 2) and n021.files[m][3] > 0
                and norm_key(lut.move_names[m]) not in {'bodypress', 'foulplay', 'knockoff', 'uturn', 'flipturn', 'voltswitch', 'rapidspin', 'fakeout', 'icywind', 'bulldoze', 'nightshade', 'seismictoss'}
            }
            if _final_ne_cats == {1}:
                if nat in (5, 10, 15, 16, 17, 19, 20):  # -Atk or +SpA on pure-physical
                    nat = {5: 8, 10: 13, 15: 3, 16: 3, 17: 2, 19: 3, 20: 23}[nat]
                    changed = True
                if ev & 0x10:
                    ev = (ev & ~0x10) | 0x02
                    changed = True
            elif _final_ne_cats == {2}:
                if nat in (1, 2, 3, 4, 8, 13, 23):  # -SpA or +Atk on pure-special
                    nat = {1: 15, 2: 17, 3: 15, 4: 15, 8: 5, 13: 10, 23: 20}[nat]
                    changed = True
                if ev & 0x02:
                    ev = (ev & ~0x02) | 0x10
                    changed = True
            _final_mkeys = {norm_key(lut.move_names[m]) for m in mvs if m}
            if ('trickroom' in _final_mkeys or 'gyroball' in _final_mkeys) and pr_st['spe'] <= 90:
                if nat in (10, 11, 13, 14):  # +Spe (Timid/Hasty/Jolly/Naive)
                    nat = 17 if _final_ne_cats == {2} else (2 if _final_ne_cats == {1} else (7 if pr_st['def'] >= pr_st['spd'] else 22))
                    changed = True
                if ev & 0x08:  # Spe EV bit -> move into HP
                    ev = (ev & ~0x08) | 0x01
                    changed = True
        move_keys = {norm_key(lut.move_names[m]) for m in mvs if m}
        mb_iid = lut.item_id('Muscle Band')
        wg_iid = lut.item_id('Wise Glasses')
        lefties_iid = lut.item_id('Leftovers')
        if it in (mb_iid, wg_iid):
            cats_bw = [n021.files[m][2] for m in mvs if 0 < m < len(n021.files) and n021.files[m][3] > 0]
            if it == mb_iid and 1 not in cats_bw:
                it = wg_iid if 2 in cats_bw else sitrus_iid
                items_fixed += 1
                changed = True
            elif it == wg_iid and 2 not in cats_bw:
                it = mb_iid if 1 in cats_bw else sitrus_iid
                items_fixed += 1
                changed = True
        if item_issue(norm_key(lut.item_names[it]), move_keys):
            it = lefties_iid if norm_key(lut.item_names[it]) in ('bindingband', 'fullincense', 'laggingtail') else sitrus_iid
            items_fixed += 1
            changed = True
        # Fix Choice Band / Choice Specs damage-category mismatches (preserving Trick/Switcheroo)
        if it in (cb_iid, csp_iid) and not any(m in trick_mids for m in mvs):
            cats_final = [n021.files[m][2] for m in mvs if 0 < m < len(n021.files)]
            if it == cb_iid and 1 not in cats_final:
                it = csp_iid if 2 in cats_final else sitrus_iid
                items_fixed += 1
                changed = True
            elif it == csp_iid and 2 not in cats_final:
                it = cb_iid if 1 in cats_final else sitrus_iid
                items_fixed += 1
                changed = True
        if facility_ability_item_issue(n016, lut, sp, fm, it, move_keys):
            # Healing would weaken the low-HP attack that Sturdy enables.
            replacement = 'Liechi Berry' if move_keys & {'flail', 'reversal'} else 'Sitrus Berry'
            it = lut.item_id(replacement)
            if facility_ability_item_issue(n016, lut, sp, fm, it, move_keys):
                it = 0  # Klutz can disable the replacement too.
            items_fixed += 1
            changed = True
        if changed:
            narc.files[idx] = struct.pack('<HHHHHBBHH', sp, mvs[0], mvs[1], mvs[2], mvs[3], ev, nat, it, fm)
    return items_fixed, moves_fixed


def patch_custom_mart_prices(
    n282: ndspy.narc.NARC,
    mart_counts: bytes | bytearray,
    custom_mart_prices: list[dict],
    lut: BB2Lookup,
) -> int:
    """Patch 0xFFFF-terminated 4-byte-aligned u32 custom prices in a/2/8/2[midx]."""
    patched = 0
    for entry in custom_mart_prices or []:
        midx = int(entry['mart_id'])
        raw = bytearray(n282.files[midx])
        cnt = mart_counts[midx] if midx < len(mart_counts) else (len(raw) // 2)
        sentinel_off = cnt * 2
        if len(raw) < sentinel_off + 2 or struct.unpack_from('<H', raw, sentinel_off)[0] != 0xFFFF:
            raise ValueError(f'mart {midx} does not contain a 0xFFFF custom-price table')
        price_off = sentinel_off + 2
        if price_off % 4 != 0:
            price_off += 2
        if len(raw) < price_off + cnt * 4:
            raise ValueError(f'mart {midx} custom-price table truncated ({len(raw)} < {price_off + cnt * 4})')
        item_ids = [struct.unpack_from('<H', raw, j * 2)[0] for j in range(cnt)]
        for it_name, new_price in (entry.get('prices') or {}).items():
            iid = lut.item_id(it_name)
            if iid not in item_ids:
                raise ValueError(f'mart {midx} does not stock {it_name!r} (id={iid})')
            slot_i = item_ids.index(iid)
            struct.pack_into('<I', raw, price_off + slot_i * 4, int(new_price))
            patched += 1
        n282.files[midx] = bytes(raw)
    return patched


def patch_egg_moves(n124: ndspy.narc.NARC, egg_additions: list[dict], lut: BB2Lookup) -> tuple[int, int]:
    """Patch curated STAB Egg Moves into a/1/2/4 for Vol. II-retyped evolutionary lines.
    Format per species file: u16 count + count * u16 move_id.
    Returns (species_patched, moves_added).
    """
    sp_patched = 0
    mv_added = 0
    for entry in egg_additions:
        rom_species = lut.rom_species(entry['species'])
        if rom_species <= 0 or rom_species >= len(n124.files):
            continue
        raw = bytes(n124.files[rom_species])
        if len(raw) >= 2:
            cnt = struct.unpack_from('<H', raw, 0)[0]
            cur = [struct.unpack_from('<H', raw, 2 + 2 * i)[0] for i in range(min(cnt, (len(raw) - 2) // 2))]
        else:
            cur = []
        added_here = 0
        for mv_nm in entry.get('add_moves', []):
            mid = lut.move_id(mv_nm)
            if mid > 0 and mid not in cur:
                cur.append(mid)
                added_here += 1
        if added_here:
            n124.files[rom_species] = struct.pack('<H', len(cur)) + b''.join(struct.pack('<H', m) for m in cur)
            sp_patched += 1
            mv_added += added_here
    return sp_patched, mv_added


def normalize_postgame_challenge_offsets(n012: ndspy.narc.NARC) -> int:
    """Normalize all zones whose native Challenge level offset (byte 35 >> 5) is +5
    down to +4 so no Unova postgame or Johto zone stacks a +5 level bonus on top of
    Normal +1 boss Aces or shared Edge EXP caps. Returns count of normalized zones.
    """
    buf = bytearray(n012.files[0])
    fixed = 0
    for zid in range(len(buf) // 48):
        off = zid * 48 + 35
        if (buf[off] >> 5) == 5:
            buf[off] = (buf[off] & 0x1F) | (4 << 5)
            fixed += 1
    n012.files[0] = bytes(buf)
    return fixed


# =============================================================================
# Law 6d: Zero Unaccounted Unused Abilities & Moves
#   Every non-placeholder ability and move in the ROM must have at least one
#   playable learner/holder (across a/0/1/6, a/0/6/5[1017] incl. special Megas,
#   a/0/1/8, TM01-TM199/HM01-HM06, Gen 5 special tutors, and a/1/2/4 egg moves)
#   UNLESS explicitly excluded below with a concrete design justification.
# =============================================================================

GEN5_SPECIAL_TUTOR_MOVES: tuple[int, ...] = (
    520,  # bit 0: Grass Pledge
    519,  # bit 1: Fire Pledge
    518,  # bit 2: Water Pledge
    338,  # bit 3: Frenzy Plant
    307,  # bit 4: Blast Burn
    308,  # bit 5: Hydro Cannon
    434,  # bit 6: Draco Meteor
    548,  # bit 7: Secret Sword
)

EXEMPT_UNUSED_ABILITIES: dict[int, tuple[str, str]] = {
    35: ('Illuminate', 'Zero combat effect in Gen 5 (wild encounter-rate bloat superseded by DexNav).'),
    129: ('Defeatist', 'Pure crippling handicap (-50% offenses below half HP) with zero strategic upside.'),
    145: ('Big Pecks', 'Blocks Defense drops only; strictly inferior subset of Clear Body / White Smoke / Mirror Armor.'),
    237: ('Ball Fetch', 'Retrieves one failed Poké Ball once if holding no item; dead in trainer battles and obsolete with ₽100 Poké Balls.'),
}

EXEMPT_UNUSED_MOVES: dict[int, tuple[str, str]] = {
    165: ('Struggle', 'Engine-only 0-PP desperation fallback; never learnable.'),
    627: ('Roar of Time', 'Unreferenced duplicate-name Collection custom slot (Dialga uses canonical 459: Roar of Time).'),
    851: ('Tera Blast', 'Gen 9 Terastallization move; without Terastallization it is a plain 80 BP Normal Special outclassed by Tri Attack / Hyper Voice.'),
}


def parse_all_mega_abilities(raw_mega: bytes, lut: BB2Lookup) -> set[int]:
    """Return every active transformation ability ID in a/0/6/5[1017], including both
    standard stone Megas (parse_mega_table) and special move/form-flag Megas
    (Mega Rayquaza Delta Stream, Terapagos Stellar Teraform Zero, Mega Zygarde Nihil Core).
    """
    used = {int(rec['ability_id']) for rec in parse_mega_table(raw_mega, lut) if rec.get('ability_id')}
    n_sp = len(lut.species_names)
    n_ab = len(lut.ability_names)
    for off in range(0, len(raw_mega) - 17, 18):
        sp, item, _weight, abil, _u0, form = struct.unpack_from('<HHHHBB', raw_mega, off)
        if not (1 <= sp < n_sp and 1 <= abil < n_ab and 1 <= form <= 15):
            continue
        tail = struct.unpack_from('<4H', raw_mega, off + 10)
        # Standard zero-tail, move-triggered Mega (e.g. Rayquaza Dragon Ascent move 620),
        # or form-flag Mega (e.g. Terapagos/Zygarde tail=(0,0,0,256)).
        if tail == (0, 0, 0, 0) or (item == 0 and 1 <= tail[0] < len(lut.move_names) and tail[1:] == (0, 0, 0)) or tail == (0, 0, 0, 256):
            used.add(int(abil))
    return used


def audit_unused_abilities_and_moves(
    n016: ndspy.narc.NARC,
    n018: ndspy.narc.NARC,
    n021: ndspy.narc.NARC,
    n065: ndspy.narc.NARC,
    n124: ndspy.narc.NARC,
    tml_buf: bytes | bytearray,
    tm_bit_map: dict[int, int],
    ext_tm_map: dict[int, int],
    lut: BB2Lookup,
) -> dict:
    """Audit Law 6d: every non-placeholder ability & move must either be used by a playable
    species/form/Mega or explicitly registered in EXEMPT_UNUSED_ABILITIES / EXEMPT_UNUSED_MOVES,
    with zero stale exemptions.
    """
    real_personal_indexes: set[int] = set()
    for sp in range(1, len(lut.species_names)):
        sn = lut.species_names[sp]
        if not sn or sn.startswith('-') or sp >= len(n016.files):
            continue
        raw0 = bytes(n016.files[sp])
        if len(raw0) < 33 or sum(raw0[:6]) == 0:
            continue
        real_personal_indexes.add(sp)
        fc = max(1, raw0[32])
        for fm in range(1, fc):
            try:
                idx = personal_index_for(n016, sp, fm)
            except ValueError:
                break
            if idx < len(n016.files) and sum(n016.files[idx][:6]) > 0:
                real_personal_indexes.add(idx)

    used_abs = parse_all_mega_abilities(bytes(n065.files[MEGA_TABLE_FILE_IDX]), lut)
    used_moves: set[int] = set()

    for personal_index in real_personal_indexes:
        rawp = bytes(n016.files[personal_index])
        pd = read_personal(rawp)
        for k in ('ability1', 'ability2', 'ability_hidden'):
            if pd[k]:
                used_abs.add(int(pd[k]))
        if personal_index < len(n018.files):
            for _lv, mid in parse_levelup_learnset(bytes(n018.files[personal_index])):
                if mid:
                    used_moves.add(int(mid))
        for mid, bit in tm_bit_map.items():
            if 40 + (bit >> 3) < len(rawp) and ((rawp[40 + (bit >> 3)] >> (bit & 7)) & 1):
                used_moves.add(int(mid))
        used_moves.update(read_tml1_compat(bytes(tml_buf), personal_index, ext_tm_map))
        if len(rawp) > 0x38:
            sb = rawp[0x38]
            for bit, mid in enumerate(GEN5_SPECIAL_TUTOR_MOVES):
                if (sb >> bit) & 1:
                    used_moves.add(mid)

    for rom_species in range(1, len(n124.files)):
        eraw = bytes(n124.files[rom_species])
        if len(eraw) >= 2:
            cnt = struct.unpack_from('<H', eraw, 0)[0]
            if 2 + cnt * 2 <= len(eraw):
                for mid in struct.unpack_from(f'<{cnt}H', eraw, 2):
                    if mid:
                        used_moves.add(int(mid))

    active_abs = {
        aid for aid in range(1, len(lut.ability_names))
        if lut.ability_names[aid] and not lut.ability_names[aid].startswith('-') and lut.ability_names[aid].strip()
    }
    active_moves = {
        mid for mid in range(1, min(len(lut.move_names), len(n021.files)))
        if lut.move_names[mid] and not lut.move_names[mid].startswith('-') and lut.move_names[mid].strip()
    }

    unused_abs = sorted(active_abs - used_abs)
    unused_moves = sorted(active_moves - used_moves)
    return {
        'active_abilities': len(active_abs),
        'used_abilities': len(active_abs & used_abs),
        'exempt_abilities': len(EXEMPT_UNUSED_ABILITIES),
        'unaccounted_abilities': [(aid, lut.ability_names[aid]) for aid in unused_abs if aid not in EXEMPT_UNUSED_ABILITIES],
        'stale_ability_exemptions': [(aid, EXEMPT_UNUSED_ABILITIES[aid][0]) for aid in sorted(EXEMPT_UNUSED_ABILITIES) if aid in used_abs],
        'active_moves': len(active_moves),
        'used_moves': len(active_moves & used_moves),
        'exempt_moves': len(EXEMPT_UNUSED_MOVES),
        'unaccounted_moves': [(mid, lut.move_names[mid]) for mid in unused_moves if mid not in EXEMPT_UNUSED_MOVES],
        'stale_move_exemptions': [(mid, EXEMPT_UNUSED_MOVES[mid][0]) for mid in sorted(EXEMPT_UNUSED_MOVES) if mid in used_moves],
    }









