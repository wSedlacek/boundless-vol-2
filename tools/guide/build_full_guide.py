#!/usr/bin/env python3
"""Build the Ultimate Boundless Black 2 Vol. II Official Two-Volume Strategy Guide.

Volume 1: Deluxe Walkthrough & Reference Manual
  - Collector's Cover + Print-Style Table of Contents + Interactive In-Game Unova Map (a/0/8/4)
  - Trainer's Handbook (Level Caps, Difficulty Modes, Economy, Interactive 18x18 Type Chart)
  - Chapters 1-9 (Unova Splits 0-8) & Chapters 10-13 (Unova Postgame + Johto Acts I-III):
      * 100% original strategy prose, Objectives Checklist, Key Pickups with in-game Item Icons
      * PokéMart & TM Stock Sidebars with in-game Item Icons & live compiled prices (a/0/2/4)
      * All 219 Wild Encounter Tables across ALL 4 Seasons (interactive Spring/Summer/Autumn/Winter
        tabs for all 29 seasonal zones) with exact % rates, levels, and Pokémon sprites
      * All 1,139 Active Trainers (29 Milestone Boss Spreads + Story/Gym/Rival/Rematch Bosses +
        all 1,004 Route Trainers placed by region & level band, filterable by format/search,
        showing full teams, abilities, items, and 4 moves)
  - Appendices A-I:
      * Complete TM01-TM199 Directory (live ROM move stats + a/0/2/4 prices + sources)
      * All 20 Hidden Grottos (exact Pokémon tiers/rates + all visible & hidden loot)
      * Complete PokéMart & Shop Directory (every active Unova & Johto mart compiled live from a/2/8/2)
      * Complete Moves Directory (all playable moves with live ROM stats & descriptions from a/0/2/1)
      * Static Legendaries, Mythicals, Ultra Beasts, Gift Pokémon, In-Game Trades, Mega Stones & Key Items
      * Hidden Secrets, Ultra Warp Ride, Battle Venues, Wild Held Items, Shiny Odds & 25-Nature Matrix

Volume 2: National Pokédex Companion (All 1,062+ Playable Species & Alternate Forms)
  - Real in-game Gen 1-5 96x96 battle sprites decoded directly from a/0/0/4 (+ crisp Gen 6-9/Form art)
  - Live search by Name / Type / Ability / Move / Catch Zone + quick filters
  - Expandable full datasheet for every Pokémon: Base->Vol. II stats & bars, retypes, abilities,
    complete compiled Evolution Chain (a/0/1/9), exact Wild & Grotto catch locations across all
    seasons, COMPLETE compiled level-up learnset (a/0/1/8), and COMPLETE TM01-TM125 compatibility
    (a/0/1/6 + a/0/2/5[1535] TML1).

Strictly read-only on the git repository; writes only into scratch/.
"""
from __future__ import annotations

import base64
import html
import json
import re
import shutil
import struct
import subprocess
import sys
import zlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GUIDE_DIR = Path(__file__).resolve().parent
REPO = GUIDE_DIR.parent.parent
OUT_SNAPSHOT = REPO / 'data' / 'guide' / 'guide_assets.zip'
ASSETS_DIR = REPO / 'build' / 'guide_assets'
MAPS_DIR = ASSETS_DIR / 'maps'
MAPS_OPT_DIR = ASSETS_DIR / 'maps_opt'
MAPS_MANIFEST = MAPS_DIR / 'maps_manifest.json'
MON_DIR = ASSETS_DIR / 'mon'

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import ndspy.codeCompression
import ndspy.lz10
import ndspy.narc
import ndspy.rom

from research.scripts.ingest_nds_roms import TYPES
from tools.vol2.vol2_matchups import TYPE_EFFECTIVENESS as _TYPE_EFF_MAP
from tools.nds.build_patch import extract_autoloads
from tools.guide.mart_directory import ROM_MART_DIRECTORY
from tools.vol2.vol2_lib import (
    BASE_VOL1_ROM,
    BB2_DEX_FORM_RUNS,
    BB2Lookup,
    build_ext_tm_bit_map,
    build_sid_nat_dex_maps,
    build_tm_bit_map,
    build_tm_move_map,
    canonical_species_name,
    decode_evo_target,
    decode_gen5_text,
    get_personal_entry_idx,
    norm_key,
    parse_mega_table,
    read_boss_override_table,
    parse_tr3d_table,
    TML1_FILE_IDX,
    MEGA_TABLE_FILE_IDX,
    TR3D_FILE_IDX,
    TR3D_CHALLENGE_BOSS_TIDS,
    read_move,
    read_personal,
    read_tml1_compat,
    TRADE_NATURE_NAMES,
)

# Import reusable boss chapter specs, story walkthroughs, map events, profile suite & web exporter
from tools.guide import (  # noqa: E402
    export_web_data,
    guide_content,
    guide_profile_suite,
    map_story_events,
)
from tools.guide.castelia_map import COLORS as CASTELIA_COLORS, render_castelia  # noqa: E402
from tools.guide.guide_constants import (  # noqa: E402
    CHAPTER_META,
    MEGA_STONE_SPECIES,
    REGIONAL_FORM_SLUGS,
    TRAINER_SPRITES,
    TYPE_COLORS,
    js_str_attr,
)
from tools.guide.special_spreads import build_special_spread_plan, classify_legendary_variant  # noqa: E402

# Raw ROM move base power == 1 is a sentinel for both variable-power scaling moves
# (Grass Knot, Low Kick, Gyro Ball, Return, Heavy Slam, etc.) and fixed/OHKO/counter
# moves (SonicBoom, Dragon Rage, Seismic Toss, Counter, Sheer Cold, etc.).
# NEVER display literal "1" in generated move tables!
_FIXED_OR_OHKO_BP1_MOVES: frozenset[str] = frozenset({
    'guillotine', 'horndrill', 'fissure', 'sheercold',
    'sonicboom', 'dragonrage', 'seismictoss', 'nightshade', 'psywave',
    'superfang', 'endeavor', 'finalgambit', 'naturesmadness', 'ruination',
    'counter', 'mirrorcoat', 'metalburst', 'bide', 'comeuppance',
    'mefirst',
})
_VARIABLE_BP1_MOVES: frozenset[str] = frozenset({
    'lowkick', 'grassknot', 'heavyslam', 'heatcrash',
    'electroball', 'gyroball', 'sonicslash',
    'return', 'frustration',
    'flail', 'reversal', 'wringout', 'crushgrip', 'hardpress',
    'fling', 'naturalgift',
    'magnitude', 'present', 'hiddenpower', 'beatup', 'spitup', 'trumpcard', 'punishment',
})


def _fmt_move_bp(power: int, move_name: str = '', category: int | None = None) -> str:
    """Format a ROM move base power for human display (never leaks raw sentinel ``1``)."""
    bp = int(power or 0)
    if bp > 1:
        return str(bp)
    if bp <= 0 or category == 0:
        return '—'
    # bp == 1 sentinel: distinguish fixed/OHKO/counter moves ('—') from variable-BP moves ('Var')
    nk = re.sub(r'[^a-z0-9]+', '', str(move_name or '').lower())
    if nk in _FIXED_OR_OHKO_BP1_MOVES:
        return '—'
    if nk in _VARIABLE_BP1_MOVES:
        return 'Var'
    return 'Var'

CHAPTER_WALKTHROUGHS = guide_content.CHAPTER_WALKTHROUGHS
CHAPTER_GIFT_PAGES = guide_content.CHAPTER_GIFT_PAGES
CHAPTER_STORY_DOSSIERS = guide_content.CHAPTER_STORY_DOSSIERS
POST_GYM_WALKTHROUGHS = guide_content.POST_GYM_WALKTHROUGHS
GYM_INTERIOR_TRAINERS = guide_content.GYM_INTERIOR_TRAINERS
SCRIPTED_ENCOUNTERS = guide_content.SCRIPTED_ENCOUNTERS
MILESTONE_DOSSIERS = guide_content.MILESTONE_DOSSIERS
KEY_ITEM_TIPS = guide_content.KEY_ITEM_TIPS
build_trainers_school_html = guide_content.build_trainers_school_html

MAP_EVENT_SPECS = map_story_events.MAP_EVENT_SPECS
DROP_DUPLICATE_EVENT_PINS = map_story_events.DROP_DUPLICATE_EVENT_PINS


def _contrast_fg(hex_col: str) -> str:
    """Return #09090b on bright backgrounds and #ffffff on dark backgrounds (WCAG AA+)."""
    h = str(hex_col or '').strip().lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    if len(h) != 6:
        return '#ffffff'
    try:
        r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    except ValueError:
        return '#ffffff'
    def _lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    lum = 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)
    return '#09090b' if lum > 0.30 else '#ffffff'
CAT_SHORT = {0: ('Sta', '#64748b'), 1: ('Phy', '#dc2626'), 2: ('Spc', '#2563eb')}
FORMAT_BADGE = {
    0: ('SINGLE',   '#475569', '#f1f5f9'),
    1: ('DOUBLE',   '#1d4ed8', '#dbeafe'),
    2: ('TRIPLE',   '#7c3aed', '#ede9fe'),
    3: ('ROTATION', '#be185d', '#fce7f3'),
}


def format_badge(bf) -> tuple[str, str, str]:
    if isinstance(bf, str):
        m = {'single': 0, 'double': 1, 'triple': 2, 'rotation': 3}
        bf = m.get(bf.strip().lower(), 0)
    return FORMAT_BADGE.get(int(bf or 0), FORMAT_BADGE[0])


# Compiled ROM access hints for warp-only / special scripted Legendary & Gift zones
SCRIPT_ZONE_HINTS: dict[str, str] = {
    'Liberty Garden': 'sail from Castelia City Pier',
    'Flower Paradise': 'sail from Castelia City Pier',
    'Faraway Island': 'sail from Castelia City Pier w/ Old Sea Chart',
    'Distortion World': 'via Anville Town Team Galactic story',
    'Sinjoh Ruins': 'via Ruins of Alph w/ Cynthia',
    'Rock Peak Chamber': 'Underground Ruins via Clay Tunnel',
    'Iceberg Chamber': 'Underground Ruins via Clay Tunnel',
    'Iron Chamber': 'Underground Ruins via Clay Tunnel',
    'Ultra Deep Sea': 'via Giant Chasm / P2 Lab Ultra Wormhole',
    'Ultra Forest': 'via Giant Chasm / P2 Lab Ultra Wormhole',
    'Ultra Crater': 'via Giant Chasm / P2 Lab Ultra Wormhole',
    'Ultra Desert': 'via Giant Chasm / P2 Lab Ultra Wormhole',
    'Ultra Jungle': 'via Giant Chasm / P2 Lab Ultra Wormhole',
    'Embedded Tower': 'via Route 47 Zinnia storyline',
}

# Legendary / Mythical / Ultra Beast / Paradox Legendary species IDs (for Appendix E + Pokédex filter)
LEGENDARY_SPECIES_IDS: set[int] = {
    144, 145, 146, 150, 151,                          # Kanto
    243, 244, 245, 249, 250, 251,                     # Johto
    377, 378, 379, 380, 381, 382, 383, 384, 385, 386, # Hoenn
    480, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, # Sinnoh
    494, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649,      # Unova
    959, 960, 961, 965, 966, 967, 968, 969, 971, 972, 974,                # Gen 6-9 Legendaries/UBs
    1000, 1001, 1002, 1003, 1004, 1006, 1007, 1008,                       # Xerneas/Solgaleo/Lunala/Zacian/Zamazenta/Koraidon/Miraidon/Zygarde
    1012, 1013, 1014, 1015, 1016, 1017, 1018, 1021, 1029, 1030, 1032,     # Tapus, Ruin, UBs, Volcanion, Fezandipiti, Enamorus, Zeraora
    1037, 1038, 1039, 1040, 1041, 1042, 1043, 1044, 1045, 1046, 1047, 1048, 1051, 1052, 1053, 1054, # UBs, Meltan/Melmetal, Zarude, Calyrex, Ogerpon, Cosmog/Cosmoem, Necrozma
    1062, 1063, 1064, 1065, 1066, 1067, 1069, 1070, 1071,                 # Paradox Beasts, Hoopa, Type: Null/Silvally, Kubfu, Regis
    1078, 1080, 1081, 1082, 1083, 1084, 1085,                             # Chien-Pao, Paradox Swords, Okidogi, Terapagos, Pecharunt
}

SPECIAL_FORM_LABELS: dict[tuple[int, int], str] = {
    (19, 1): 'Alolan Rattata',
    (20, 1): 'Alolan Raticate',
    (25, 1): 'Pikachu (Cosplay)',
    (25, 2): 'Pikachu (Rock Star)',
    (25, 3): 'Pikachu (Belle)',
    (25, 4): 'Pikachu (Pop Star)',
    (25, 5): 'Pikachu (Ph.D.)',
    (25, 6): 'Pikachu (Libre)',
    (25, 7): 'Pikachu (Original Cap)',
    (25, 8): 'Pikachu (Hoenn Cap)',
    (25, 9): 'Pikachu (Sinnoh Cap)',
    (25, 10): 'Pikachu (Unova Cap)',
    (25, 11): 'Pikachu (Kalos Cap)',
    (25, 12): 'Pikachu (Alola Cap)',
    (25, 13): 'Pikachu (Partner Cap)',
    (25, 14): 'Pikachu (World Cap)',
    (128, 1): 'Paldean Tauros (Combat)',
    (128, 2): 'Paldean Tauros (Blaze)',
    (128, 3): 'Paldean Tauros (Aqua)',
    (144, 1): 'Galarian Articuno',
    (145, 1): 'Galarian Zapdos',
    (146, 1): 'Galarian Moltres',
    (351, 1): 'Castform (Sunny)',
    (351, 2): 'Castform (Rainy)',
    (351, 3): 'Castform (Snowy)',
    (384, 1): 'Mega Rayquaza',
    (386, 1): 'Deoxys (Attack Forme)',
    (386, 2): 'Deoxys (Defense Forme)',
    (386, 3): 'Deoxys (Speed Forme)',
    (412, 1): 'Burmy (Sandy Cloak)',
    (412, 2): 'Burmy (Trash Cloak)',
    (413, 1): 'Wormadam (Sandy Cloak)',
    (413, 2): 'Wormadam (Trash Cloak)',
    (421, 1): 'Cherrim (Sunshine)',
    (422, 1): 'Shellos (East Sea)',
    (423, 1): 'Gastrodon (East Sea)',
    (483, 1): 'Dialga (Origin Forme)',
    (484, 1): 'Palkia (Origin Forme)',
    (487, 1): 'Giratina (Origin Forme)',
    (492, 1): 'Shaymin (Sky Forme)',
    (550, 1): 'Basculin (Blue-Striped)',
    (550, 2): 'Basculin (White-Striped)',
    (555, 1): 'Darmanitan (Zen Mode)',
    (555, 2): 'Galarian Darmanitan',
    (555, 3): 'Galarian Darmanitan (Zen Mode)',
    (585, 1): 'Deerling (Summer)',
    (585, 2): 'Deerling (Autumn)',
    (585, 3): 'Deerling (Winter)',
    (586, 1): 'Sawsbuck (Summer)',
    (586, 2): 'Sawsbuck (Autumn)',
    (586, 3): 'Sawsbuck (Winter)',
    (641, 1): 'Tornadus (Therian Forme)',
    (642, 1): 'Thundurus (Therian Forme)',
    (645, 1): 'Landorus (Therian Forme)',
    (646, 1): 'White Kyurem',
    (646, 2): 'Black Kyurem',
    (647, 1): 'Keldeo (Resolute Form)',
    (648, 1): 'Meloetta (Pirouette Forme)',
    (649, 1): 'Genesect (Douse Drive)',
    (649, 2): 'Genesect (Shock Drive)',
    (649, 3): 'Genesect (Burn Drive)',
    (649, 4): 'Genesect (Chill Drive)',
    (712, 2): 'Greninja (Battle Bond)',
    (712, 3): 'Ash-Greninja',
    (716, 1): 'Flabébé (Yellow Flower)',
    (716, 2): 'Flabébé (Orange Flower)',
    (716, 3): 'Flabébé (Blue Flower)',
    (716, 4): 'Flabébé (White Flower)',
    (717, 1): 'Floette (Yellow Flower)',
    (717, 2): 'Floette (Orange Flower)',
    (717, 3): 'Floette (Blue Flower)',
    (717, 4): 'Floette (White Flower)',
    (717, 5): 'Floette (Eternal Flower)',
    (718, 1): 'Florges (Yellow Flower)',
    (718, 2): 'Florges (Orange Flower)',
    (718, 3): 'Florges (Blue Flower)',
    (718, 4): 'Florges (White Flower)',
    (723, 1): 'Rockruff (Own Tempo)',
    (724, 1): 'Lycanroc (Midnight)',
    (724, 2): 'Lycanroc (Dusk)',
    (761, 1): 'Oinkologne (Female)',
    (830, 1): 'Toxtricity (Low Key)',
    (865, 1): 'Cramorant (Gulping)',
    (865, 2): 'Cramorant (Gorging)',
    (868, 1): 'Meowstic (Female)',
    (873, 1): 'Mimikyu (Busted)',
    (877, 1): 'Indeedee (Female)',
    (890, 1): 'Morpeko (Hangry Mode)',
    (903, 1): 'Aegislash (Blade Forme)',
    (904, 1): 'Gimmighoul (Roaming)',
    (928, 1): 'Minior (Red Core)',
    (928, 2): 'Minior (Orange Core)',
    (928, 3): 'Minior (Yellow Core)',
    (928, 4): 'Minior (Green Core)',
    (928, 5): 'Minior (Blue Core)',
    (928, 6): 'Minior (Indigo Core)',
    (928, 7): 'Minior (Violet Core)',
    (929, 1): 'Oricorio (Pom-Pom)',
    (929, 2): "Oricorio (Pa'u)",
    (929, 3): 'Oricorio (Sensu)',
    (930, 1): 'Squawkabilly (Blue Plumage)',
    (930, 2): 'Squawkabilly (Yellow Plumage)',
    (930, 3): 'Squawkabilly (White Plumage)',
    (938, 1): 'Palafin (Hero)',
    (939, 1): 'Wishiwashi (School Form)',
    (941, 1): 'Tatsugiri (Droopy)',
    (941, 2): 'Tatsugiri (Stretchy)',
    (945, 1): 'Eiscue (Noice Face)',
    (958, 1): 'Basculegion (Female)',
    (962, 1): 'Urshifu (Rapid Strike)',
    (1003, 1): 'Zacian (Crowned Sword)',
    (1004, 1): 'Zamazenta (Crowned Shield)',
    (1008, 1): 'Zygarde (10% Forme)',
    (1008, 2): 'Zygarde (50% Power Construct)',
    (1008, 3): 'Zygarde (10% Power Construct)',
    (1008, 4): 'Zygarde (Complete Forme)',
    (1008, 5): 'Mega Zygarde',
    (1011, 1): 'Ursaluna (Bloodmoon)',
    (1030, 1): 'Enamorus (Therian Forme)',
    (1048, 1): 'Calyrex (Ice Rider)',
    (1048, 2): 'Calyrex (Shadow Rider)',
    (1051, 1): 'Ogerpon (Wellspring Mask)',
    (1051, 2): 'Ogerpon (Hearthflame Mask)',
    (1051, 3): 'Ogerpon (Cornerstone Mask)',
    (1054, 1): 'Necrozma (Dusk Mane)',
    (1054, 2): 'Necrozma (Dawn Wings)',
    (1065, 1): 'Hoopa (Unbound)',
    (1084, 1): 'Terapagos (Terastal Form)',
    (1084, 2): 'Terapagos (Stellar Form)',
}
_ARCEUS_PLATES = [
    '', 'Fighting', 'Flying', 'Poison', 'Ground', 'Rock', 'Bug', 'Ghost', 'Steel',
    'Fire', 'Water', 'Grass', 'Electric', 'Psychic', 'Ice', 'Dragon', 'Dark', 'Fairy',
]
for _ai in range(1, len(_ARCEUS_PLATES)):
    SPECIAL_FORM_LABELS[(493, _ai)] = f'Arceus ({_ARCEUS_PLATES[_ai]})'
    SPECIAL_FORM_LABELS[(970, _ai)] = f'Silvally ({_ARCEUS_PLATES[_ai]})'
_UNOWN_GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ!?'
for _ui in range(1, len(_UNOWN_GLYPHS)):
    SPECIAL_FORM_LABELS[(201, _ui)] = f'Unown ({_UNOWN_GLYPHS[_ui]})'
_VIVILLON_PATTERNS = [
    '', 'Meadow', 'Modern', 'Fancy', 'Icy Snow', 'Polar', 'Tundra', 'Continental',
    'Garden', 'Elegant', 'Marine', 'High Plains', 'Sandstorm', 'River', 'Monsoon',
    'Savanna', 'Sun', 'Ocean', 'Jungle', 'Poké Ball',
]
for _vi in range(1, len(_VIVILLON_PATTERNS)):
    SPECIAL_FORM_LABELS[(885, _vi)] = f'Vivillon ({_VIVILLON_PATTERNS[_vi]})'


def extract_scripted_encounters(rom_rx, lut, n016_rx) -> list[dict]:
    """Decode all static encounters, gift Pokémon, gift eggs, and Ultra Space spawns directly from a/0/5/6."""
    fc_path = GUIDE_DIR / 'field_commands.json'
    fc = json.loads(fc_path.read_text())
    arg_fmt = {'u8': 'B', 's8': 'b', 'u16': 'H', 's16': 'h', 'var': 'H', 'any': 'H', 'u32': 'I', 's32': 'i', 'fx32': 'i'}
    op_fmts: dict[int, tuple[str, int]] = {}
    for k, info in fc['commands'].items():
        fmt = '<' + ''.join(arg_fmt.get(a, 'H') for a in info.get('args', []))
        op_fmts[int(k)] = (fmt, struct.calcsize(fmt))

    zd_narc = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/1/2')])
    t2_narc = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/0/2')])
    loc_names = decode_gen5_text(bytes(t2_narc.files[109]))
    zd = bytes(zd_narc.files[0])
    scr_to_zones: dict[int, list[tuple[int, str]]] = defaultdict(list)
    for z in range(len(zd) // 48):
        ent = zd[z * 48:(z + 1) * 48]
        scr_id = struct.unpack_from('<H', ent, 0x06)[0]
        nid = struct.unpack_from('<H', ent, 0x1A)[0] & 0x3FF
        nm = loc_names[nid] if nid < len(loc_names) else 'Unknown Area'
        if nm == 'Victory Road':
            nm = 'Johto Victory Road' if z >= 1000 else 'Unova Victory Road'
        scr_to_zones[scr_id].append((z, nm))

    scr_narc = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/5/6')])
    events: list[dict] = []
    seen: set[tuple] = set()
    ultra_dedicated_zones: dict[int, str] = {}

    for scr_id, raw_blob in enumerate(scr_narc.files):
        if scr_id in (1036, 1273, 1284):
            continue
        blob = bytes(raw_blob)
        starts: list[int] = []
        pos = 0
        while pos + 2 <= len(blob):
            if struct.unpack_from('<H', blob, pos)[0] == 0xFD13:
                break
            if pos + 4 > len(blob):
                break
            tgt = pos + 4 + struct.unpack_from('<i', blob, pos)[0]
            if 0 <= tgt < len(blob):
                starts.append(tgt)
            pos += 4
            if len(starts) > 500:
                break
        zlist = scr_to_zones.get(scr_id, [])
        if not zlist:
            continue
        z_ids = [z for z, _ in zlist]
        z_names = sorted(set(nm for _, nm in zlist))
        zone_nm = z_names[0]
        is_johto = any(z >= 1000 or z in (620, 624, 625) for z in z_ids)

        def add_ev(kind: str, sp_id: int, fm: int, lv: int, note: str = ''):
            if not (0 < sp_id < len(lut.species_names)):
                return
            sp_nm = lut.species_names[sp_id]
            if not sp_nm or sp_nm.startswith('-'):
                return
            p0_raw = bytes(n016_rx.files[sp_id]) if sp_id < len(n016_rx.files) else b''
            fc_cnt = p0_raw[0x20] if len(p0_raw) > 0x20 else 1
            if fm >= fc_cnt:
                fm = 0
            k = (kind, sp_id, fm, zone_nm, lv)
            if k in seen:
                return
            seen.add(k)
            hint = note or SCRIPT_ZONE_HINTS.get(zone_nm, '')
            if scr_id == 930 and sp_id == 490:
                hint = 'Gift Egg from Pokémon Ranger Kate'
            elif scr_id == 792 and sp_id == 1052:
                hint = "Gift at Juniper's Lab · unlocks Ultra Wormhole"
            elif scr_id == 880 and sp_id == 1069:
                hint = 'Gift from Alder'
            elif scr_id == 880 and sp_id in (147, 443):
                hint = 'Gift from Benga (White Treehollow / Black Tower)'
            elif scr_id == 1371 and sp_id == 717 and fm == 5:
                hint = 'Gift from AZ (Ch. 13 — after Bell Tower Summit / Ho-Oh climax)'
            elif scr_id == 464 and sp_id in (1001, 1002):
                hint = 'Postgame — Guards the Ultra Wormhole (opposite of P2 Lab gift)'
            elif scr_id == 478 and sp_id in (1001, 1002):
                hint = 'Postgame Gift (opposite of Giant Chasm static)'
            elif scr_id == 464 and sp_id == 1041:
                hint = 'Postgame — Soliera gift after 5 Ultra Space Wormhole runs'
            elif scr_id == 880 and sp_id == 1069:
                hint = 'Postgame — Gift from Champion Alder after Hall of Fame + Alder battle (2nd after Black Tower)'
            elif scr_id == 930 and sp_id == 490:
                hint = 'Postgame — Gift Egg from Ranger Kate after Hall of Fame'
            elif scr_id == 854 and sp_id in (495, 498, 501):
                hint = 'Starter Pokémon from Bianca'
            elif scr_id == 988 and sp_id == 133:
                hint = 'Postgame — Gift from Amanita after Hall of Fame (Hidden Ability)'
            elif scr_id == 1551 and sp_id == 133:
                hint = 'Gift from Bill (after meeting Bill in Ecruteak PC)'
            elif scr_id == 1731 and sp_id == 236:
                hint = 'Gift from Karate King Kiyo (Lv 70–72, requires HM07 Waterfall)'
            elif scr_id == 1649 and sp_id == 147:
                hint = 'Gift from Dragon Master (Extreme Speed, after Clair & Proton)'
            elif scr_id == 384 and sp_id == 25 and fm >= 7:
                hint = 'Postgame — PWT Heroes Tournament Cap Pikachu reward'
            elif scr_id == 1168 and sp_id == 612:
                hint = 'Guaranteed Shiny static encounter'
            elif scr_id == 1389 and sp_id == 130:
                hint = 'Guaranteed Shiny Red Gyarados'
            events.append({
                'kind': kind,
                'species_id': sp_id,
                'species': sp_nm,
                'form': fm,
                'level': lv,
                'zone': zone_nm,
                'hint': hint,
                'scr_id': scr_id,
                'shiny': (scr_id, sp_id) in {(1168, 612), (1389, 130), (880, 443), (880, 147)},
                'is_johto': is_johto,
                'is_ultra': zone_nm.startswith('Ultra '),
            })

        # Traverse each script entry point independently so reused temp vars (e.g. scr_478 0x8024=1
        # battle flag in Genesect's script vs 0x8024=Solgaleo/Lunala in the P2 Lab gift script)
        # never bleed phantom species across unrelated entry points.
        ultra_sp_set: set[int] = set()
        for st in starts:
            visited: set[int] = set()
            queue = [st]
            var_vals: dict[int, set[int]] = defaultdict(set)
            calls: list[tuple[int, tuple]] = []
            while queue:
                ip = queue.pop(0)
                while 0 <= ip + 2 <= len(blob) and ip not in visited:
                    visited.add(ip)
                    op = struct.unpack_from('<H', blob, ip)[0]
                    if op not in op_fmts:
                        break
                    fmt, sz = op_fmts[op]
                    if ip + 2 + sz > len(blob):
                        break
                    vals = struct.unpack_from(fmt, blob, ip + 2) if sz else ()
                    nip = ip + 2 + sz
                    if op == 0x0028:
                        var_vals[vals[0]].add(vals[1])
                    elif op == 0x0019 and vals[0] == 0x500C and 0 < vals[1] < len(lut.species_names):
                        ultra_sp_set.add(vals[1])
                    if op in (0x0174, 0x0297, 0x010C, 0x010E, 0x010F):
                        calls.append((op, vals))
                    if op in (0x001E, 0x0004):
                        t = nip + struct.unpack('<i', struct.pack('<I', vals[0]))[0]
                        if 0 <= t < len(blob) and t not in visited:
                            queue.append(t)
                        if op == 0x001E:
                            break
                    elif op in (0x001F, 0x0020):
                        t = nip + struct.unpack('<i', struct.pack('<I', vals[1]))[0]
                        if 0 <= t < len(blob) and t not in visited:
                            queue.append(t)
                    elif op in (0x0002, 0x0005, 0x001D):
                        break
                    ip = nip

            for op, vals in calls:
                if op == 0x0174:
                    sp_a, lv_a, fl_a = vals
                    fl_vals = var_vals[fl_a] if fl_a >= 0x4000 else {fl_a}
                    if fl_vals and all(f & 0x0800 for f in fl_vals):
                        continue
                    sp_cands = var_vals[sp_a] if sp_a >= 0x4000 else {sp_a}
                    lv_cands = var_vals[lv_a] if lv_a >= 0x4000 else {lv_a}
                    for sp in sorted(sp_cands):
                        for lv in sorted(lv_cands):
                            if 0 < sp < len(lut.species_names) and 1 <= lv <= 100:
                                add_ev('static', sp, 0, lv)
                                if zone_nm.startswith('Ultra '):
                                    ultra_dedicated_zones[sp] = zone_nm
                elif op == 0x0297:
                    sp_a, lv_a, fm_a, fl_a = vals
                    fl_vals = var_vals[fl_a] if fl_a >= 0x4000 else {fl_a}
                    if fl_vals and all(f & 0x0800 for f in fl_vals):
                        continue
                    sp_cands = var_vals[sp_a] if sp_a >= 0x4000 else {sp_a}
                    lv_cands = var_vals[lv_a] if lv_a >= 0x4000 else {lv_a}
                    fm_cands = var_vals[fm_a] if fm_a >= 0x4000 else {fm_a}
                    for sp in sorted(sp_cands):
                        for fm in sorted(fm_cands):
                            if scr_id == 1208 and sp == 646 and fm in (1, 2):
                                continue  # Uncatchable Ghetsis story boss White/Black Kyurem (flags=0x0800)
                            for lv in sorted(lv_cands):
                                if 0 < sp < len(lut.species_names) and 1 <= lv <= 100:
                                    add_ev('static', sp, fm, lv)
                elif op == 0x010C:
                    _, sp_a, fm_a, lv_a = vals
                    sp_cands = var_vals[sp_a] if sp_a >= 0x4000 else {sp_a}
                    fm_cands = var_vals[fm_a] if fm_a >= 0x4000 else {fm_a}
                    lv_cands = var_vals[lv_a] if lv_a >= 0x4000 else {lv_a}
                    for sp in sorted(sp_cands):
                        for fm in sorted(fm_cands):
                            for lv in sorted(lv_cands):
                                if 0 < sp < len(lut.species_names) and 1 <= lv <= 100:
                                    add_ev('gift', sp, fm, lv)
                elif op == 0x010E:
                    _, sp_a, fm_a, lv_a = vals[0], vals[1], vals[2], vals[3]
                    sp_cands = var_vals[sp_a] if sp_a >= 0x4000 else {sp_a}
                    fm_cands = var_vals[fm_a] if fm_a >= 0x4000 else {fm_a}
                    lv_cands = var_vals[lv_a] if lv_a >= 0x4000 else {lv_a}
                    for sp in sorted(sp_cands):
                        for fm in sorted(fm_cands):
                            for lv in sorted(lv_cands):
                                if 0 < sp < len(lut.species_names) and 1 <= lv <= 100:
                                    add_ev('gift', sp, fm, lv)
                elif op == 0x010F:
                    _, sp_a, fm_a = vals
                    sp_cands = var_vals[sp_a] if sp_a >= 0x4000 else {sp_a}
                    fm_cands = var_vals[fm_a] if fm_a >= 0x4000 else {fm_a}
                    for sp in sorted(sp_cands):
                        for fm in sorted(fm_cands):
                            if 0 < sp < len(lut.species_names):
                                add_ev('egg', sp, fm, 1)

        if scr_id == 1309 and ultra_sp_set:
            for usp in sorted(ultra_sp_set):
                if usp not in ultra_dedicated_zones:
                    add_ev('ultra', usp, 0, 80, 'via Giant Chasm / P2 Lab Ultra Wormhole')

    # Clean duplicate Ultra Deep Sea entries for species that also have a dedicated Ultra zone
    events = [
        e for e in events
        if not (e['kind'] == 'ultra' and e['species_id'] in ultra_dedicated_zones)
    ]
    return events

METHOD_STYLE = {
    'grass':            ('GRASS',       '#15803d', '#dcfce7'),
    'dark_grass':       ('DARK GRASS',  '#166534', '#bbf7d0'),
    'shimmering_grass': ('SHIMMER',     '#a16207', '#fef9c3'),
    'surf':             ('SURF',        '#0369a1', '#e0f2fe'),
    'rippling_surf':    ('RIPPLE SURF', '#1d4ed8', '#dbeafe'),
    'super_rod':        ('SUPER ROD',   '#0f766e', '#ccfbf1'),
    'rippling_rod':     ('RIPPLE ROD',  '#4338ca', '#e0e7ff'),
}

SLOT_WEIGHTS = {
    'grass':            [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
    'dark_grass':       [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
    'shimmering_grass': [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
    'surf':             [60, 30, 5, 4, 1],
    'rippling_surf':    [60, 30, 5, 4, 1],
    'super_rod':        [40, 40, 15, 4, 1],
    'rippling_rod':     [40, 40, 15, 4, 1],
}

MART_LABELS = {mid: title for mid, _, title, *_ in ROM_MART_DIRECTORY}

# Interactive chapter pins positioned over the real 256x168 in-game Unova Town Map (a/0/8/4)
# Coordinates in % of the 256x168 map image
UNOVA_MAP_PINS = [
    (1,  'ch-1',  'Aspertia & Floccesy',    12, 74, '#64748b', 'Cap 13'),
    (2,  'ch-2',  'Virbank City',           24, 71, '#9141cb', 'Cap 18'),
    (3,  'ch-3',  'Castelia City',          53, 74, '#91a119', 'Cap 24'),
    (4,  'ch-4',  'Nimbasa & Desert',       53, 47, '#d97706', 'Cap 30'),
    (5,  'ch-5',  'Driftveil City',         33, 44, '#915121', 'Cap 35'),
    (6,  'ch-6',  'Mistralton & Cave',      25, 29, '#0284c7', 'Cap 41'),
    (7,  'ch-7',  'Opelucid & Reversal',    75, 36, '#4f46e5', 'Cap 47'),
    (8,  'ch-8',  'Humilau & Seaside',      86, 20, '#0891b2', 'Cap 52'),
    (9,  'ch-9',  'Pokémon League',         67, 10, '#7c3aed', 'Cap 62'),
    (10, 'ch-10', 'East Unova Postgame',    83, 68, '#0f766e', 'Lv 66+'),
]

# Full 18-type chart (Gen 6+ with Fairy) matching TYPES order
TYPE_ORDER = [
    'Normal', 'Fighting', 'Flying', 'Poison', 'Ground', 'Rock',
    'Bug', 'Ghost', 'Steel', 'Fire', 'Water', 'Grass',
    'Electric', 'Psychic', 'Ice', 'Dragon', 'Dark', 'Fairy',
]

UNOVA_CHAPTERS = [
    {
        'ch': 1, 'id': 'ch-1', 'split': 0, 'cap': 13, 'lv_lo': 1, 'lv_hi': 13, 'badge': 'Basic Badge', 'color': '#64748b',
        'title': 'Aspertia City to Floccesy Ranch',
        'subtitle': 'Aspertia City, Floccesy Ranch & Cheren’s Gym',
        'prose': (
            'Your playthrough starts in Aspertia City in southwest Unova. Pick your starter from Bianca at Aspertia '
            'Lookout, battle your rival Hugh, then head through Route 19, Floccesy Town, Route 20, and Floccesy Ranch '
            'before returning to the Trainers’ School for the Basic Badge. Catching a Fighting or Fairy type along '
            'Route 20 or at the ranch gives you a clean answer to Cheren’s Normal-type team.'
        ),
        'objectives': [
            'Claim your starter in Aspertia City, defeat Rival Hugh (Lv 8), and gather early berries on Route 19.',
            'Scout Floccesy Ranch & Route 20 for Riolu, Machop, Mareep, Rookidee, and Azurill.',
            'Defeat the two Aspertia Gym Trainers (Lv 10) before taking on Cheren (Cap Lv 13).',
        ],
        'boss_slugs': ['cheren'],
    },
    {
        'ch': 2, 'id': 'ch-2', 'split': 1, 'cap': 18, 'lv_lo': 14, 'lv_hi': 18, 'badge': 'Toxic Badge', 'color': '#9141cb',
        'title': 'Virbank City & Virbank Complex',
        'subtitle': 'Virbank Complex, Pokéstar Studios & Roxie’s Gym',
        'prose': (
            'With the Basic Badge, Hiker Jerome opens Route 20 East to Virbank City. Before challenging Roxie in her '
            'underground Gym, explore Virbank Complex south of town for Magnemite, Koffing, Growlithe, or Timburr, '
            'and pick up Pecha Berries for Toxic Spikes and Venoshock. After the Gym, Pokéstar Studios opens for '
            'Partner Pikachu and the Team Plasma chase leads to the Castelia ferry.'
        ),
        'objectives': [
            'Stock up at the Tier 1 PokéMart (₽1,000 Heart Scale, cheap story TMs, ₽10 Repels).',
            'Explore Virbank Complex Outer & Inner for Magnemite, Koffing, Growlithe, and Timburr.',
            'Read the Virbank Gym Guide briefing and defeat Roxie (Cap Lv 18) to unlock the Castelia ferry.',
        ],
        'boss_slugs': ['roxie'],
    },
    {
        'ch': 3, 'id': 'ch-3', 'split': 2, 'cap': 24, 'lv_lo': 19, 'lv_hi': 24, 'badge': 'Insect Badge', 'color': '#91a119',
        'title': 'Castelia City, Sewers & Relic Passage',
        'subtitle': 'Castelia Sewers, Relic Passage & Burgh’s Mega Scizor',
        'prose': (
            'The Virbank ferry drops you at Castelia City. Before Castelia Gym opens, follow Burgh and Iris into '
            'Castelia Sewers, where Hugh heals your party after every Double Battle. Grab Safety Goggles and the Fire '
            'Stone in the sewers, check Castelia Park and Relic Passage for team options, and prepare a Fire move for '
            'Burgh’s Mega Scizor.'
        ),
        'objectives': [
            'Team up with Hugh in Castelia Sewers and grab Safety Goggles + the early Fire Stone pickup.',
            'Train Fletchinder, Growlithe, Golbat, or Sturdy Boldore (Relic Passage) to Cap Lv 24.',
            'Defeat Burgh to earn the Insect Badge and Scizorite.',
        ],
        'boss_slugs': ['burgh'],
    },
    {
        'ch': 4, 'id': 'ch-4', 'split': 3, 'cap': 30, 'lv_lo': 25, 'lv_hi': 30, 'badge': 'Bolt Badge', 'color': '#d97706',
        'title': 'Route 4, Desert Resort, Relic Castle & Nimbasa',
        'subtitle': 'Colress on Route 4, Desert Resort & Elesa’s Gym',
        'prose': (
            'North of Castelia, Colress wakes the sleeping Crustle on Route 4 and gives you the Key Stone after your '
            'battle. Take the western detour into Desert Resort and Relic Castle for Ground types such as Sandile, '
            'Trapinch, or Gligar, plus a fossil. In Nimbasa City, Tier 2 PokéMarts unlock Ability Capsules, Shards, '
            'and TM78 Bulldoze ahead of Elesa’s Electric Terrain and Volt Switch team.'
        ),
        'objectives': [
            'Defeat Colress on Route 4 (Lv 26) and scout Desert Resort & Relic Castle for Sandile, Trapinch, and Gligar.',
            'Visit Nimbasa City’s Tier 2 Mart for Ability Capsules, Color Shards, and TM78 Bulldoze.',
            'Defeat Elesa (Cap Lv 30) to earn the Bolt Badge and Eelektrossite.',
        ],
        'boss_slugs': ['elesa'],
    },
    {
        'ch': 5, 'id': 'ch-5', 'split': 4, 'cap': 35, 'lv_lo': 31, 'lv_hi': 35, 'badge': 'Quake Badge', 'color': '#915121',
        'title': 'Route 5, Driftveil Drawbridge & Driftveil City',
        'subtitle': 'Driftveil Market, PWT & Clay’s Sand Gym',
        'prose': (
            'Route 5 introduces Hidden Grottos and HM02 Fly before Driftveil Drawbridge takes you into Driftveil City. '
            'Browse Driftveil Market for herbs, battle items, and competitive gear, visit Sage Rood uphill for N’s '
            'Zorua, and prepare Grass, Water, or weather answers for Clay’s Sandstorm team. Beating Clay opens the '
            'Pokémon World Tournament and the first Plasma Frigate raid.'
        ),
        'objectives': [
            'Scout Route 5 (Ferroseed, Bulbasaur) and Lostlorn Forest (Tympole).',
            'Visit Driftveil Market, battle Rood (Lv 32), and defeat Rival Hugh (Lv 35).',
            'Defeat Clay (Cap Lv 35) to earn the Quake Badge and Excadrite.',
        ],
        'boss_slugs': ['clay'],
    },
    {
        'ch': 6, 'id': 'ch-6', 'split': 5, 'cap': 41, 'lv_lo': 36, 'lv_hi': 41, 'badge': 'Jet Badge', 'color': '#0284c7',
        'title': 'Route 6, Chargestone Cave & Mistralton City',
        'subtitle': 'Chargestone Cave, Celestial Tower & Skyla’s Gym',
        'prose': (
            'Cheren gives you HM03 Surf at the start of Route 6. Cross Chargestone Cave (where Magneton, Nosepass, '
            'and Charjabug evolve on level-up) to reach Mistralton City, pick up the Master Ball from Professor '
            'Juniper, and climb Celestial Tower to meet Skyla. Mistralton’s Tier 3 Mart stocks Heavy-Duty Boots, '
            'TM80 Rock Slide, and TM72 Volt Switch to help against Skyla’s Tailwind team.'
        ),
        'objectives': [
            'Navigate Chargestone Cave (3 distinct floors) and evolve Magneton → Magnezone.',
            'Upgrade at the Tier 3 Mart (Mistralton) and pick up scarce mid-game Evolution Stones.',
            'Defeat Skyla (Cap Lv 41) to earn the Jet Badge and Altarianite.',
        ],
        'boss_slugs': ['skyla'],
    },
    {
        'ch': 7, 'id': 'ch-7', 'split': 6, 'cap': 47, 'lv_lo': 42, 'lv_hi': 47, 'badge': 'Legend Badge', 'color': '#4f46e5',
        'title': 'Reversal Mountain, Undella & Opelucid City',
        'subtitle': 'Reversal Mountain, Undella Bay & Drayden’s Gym',
        'prose': (
            'Skyla flies you from Mistralton Airport to Lentimas Town. Visit the Strange House for the Lunar Wing, '
            'cross Reversal Mountain with Bianca healing your party between fights, and follow Routes 13, 12, and 11 '
            'through Undella and Village Bridge to Opelucid City. Prepare Fairy, Ice, and Ground coverage for Drayden '
            'and the Neo Team Plasma freeze event right after the Gym.'
        ),
        'objectives': [
            'Explore Reversal Mountain, Undella Bay, and Routes 12–13 (watch how each season transforms spawns).',
            'Prepare Fairy/Ice/Steel answers for Drayden’s Dragon cores (Cap Lv 47) and Opelucid’s Gym Veterans.',
            'Defeat Drayden to earn the Legend Badge and Drampanite, then repel Zinzolin & the Shadow Triad.',
        ],
        'boss_slugs': ['drayden'],
    },
    {
        'ch': 8, 'id': 'ch-8', 'split': 7, 'cap': 52, 'lv_lo': 48, 'lv_hi': 52, 'badge': 'Wave Badge', 'color': '#0891b2',
        'title': 'Seaside Cave, Route 21 & Humilau City',
        'subtitle': 'Marine Tube, Marlon’s Rain Gym & Plasma Frigate',
        'prose': (
            'Take the Marine Tube from Undella Town to Humilau City. Humilau’s Tier 4 Mart sells Sunny Day, Sandstorm, '
            'and Hail to cancel Marlon’s Pelipper rain. After winning the Wave Badge, collect the Colress Machine on '
            'Route 22, clear Seaside Cave, and board the Plasma Frigate for rematches with Zinzolin and the Shadow '
            'Triad.'
        ),
        'objectives': [
            'Take the Marine Tube to Humilau City and shop for Tier 4 weather TMs.',
            'Defeat Marlon (Cap Lv 52) to earn the Wave Badge and Starminite.',
            'Get the Colress Machine on Route 22, then take Route 21 to Seaside Cave and board the Plasma Frigate.',
        ],
        'boss_slugs': ['marlon'],
    },
    {
        'ch': 9, 'id': 'ch-9', 'split': 8, 'cap': 62, 'lv_lo': 53, 'lv_hi': 62, 'badge': 'Unova Champion', 'color': '#7c3aed',
        'title': 'Giant Chasm, Victory Road & Pokémon League',
        'subtitle': 'Giant Chasm, Victory Road & the Unova League',
        'prose': (
            'Board the Plasma Frigate in Giant Chasm to face Colress, then head into the inner cavern for fused '
            'Kyurem and Ghetsis. Beyond the Badge Check Gates, Route 23 and Victory Road lead to the Tier 5 League '
            'Mart, where unlimited Evolution Stones, Linking Cords, and battle items let you finish your roster before '
            'the Elite Four (Lv 60) and Champion Iris (Lv 62).'
        ),
        'objectives': [
            'Defeat Colress (Lv 55) on Plasma Frigate and Ghetsis (Lv 57, Mega Malamar) in Giant Chasm.',
            'Visit the Pokémon League Tier 5 Mart for unlimited Evolution Stones, Linking Cords, and TMs.',
            'Read the League Plaza Statue briefings and defeat the Elite Four (Lv 60) + Champion Iris (Lv 62).',
        ],
        'boss_slugs': ['colress', 'ghetsis', 'shauntal', 'grimsley', 'marshal', 'caitlin', 'iris'],
    },
]

POSTGAME_CHAPTERS = [
    {
        'ch': 10, 'id': 'ch-10', 'color': '#0f766e', 'cap': '66→80', 'badge': 'Unova Postgame',
        'title': 'Unova Postgame Sanctuaries & League Rematches',
        'subtitle': 'Eastern Unova, Ultra Space & League Rematches',
        'prose': (
            'Entering the Hall of Fame opens eastern Unova, Ultra Space, the Distortion World, League Round 2 '
            'rematches, and the ferry to Johto. Your postgame level cap starts at Lv 66 and rises to Lv 80 as you earn '
            'Johto Badges, so you can clear Unova’s legendary hunts, N’s Castle, and Black Tower in any order you '
            'like.'
        ),
        'enc_filter': lambda eid: eid < 145,
        'route_filter': lambda t: t.get('region') == 'Unova' and max(p['level'] for p in t['pokemon']) >= 63,
        'boss_slugs': [],
        'rematch_ids': [143, 777, 145, 778, 144, 779, 146, 780, 536, 781],
    },
    {
        'ch': 11, 'id': 'ch-11', 'color': '#b45309', 'cap': '66–70', 'badge': 'Johto Act I',
        'title': 'Johto Act I — Olivine Landing, Cianwood & Ecruteak',
        'toc_title': 'Olivine, Cianwood & Ecruteak',
        'subtitle': 'Olivine Lighthouse, Cianwood & Ecruteak City',
        'prose': (
            'The ferry from Unova lands at Olivine City. Climb Glitter Lighthouse to talk to Jasmine, surf to Cianwood '
            'City for Chuck (Lv 66) and the SecretPotion, return to challenge Jasmine (Lv 68), and head north to '
            'Ecruteak City for Burned Tower and Morty (Lv 70). Wild Pokémon on southern routes stay low level, but '
            'Johto trainers scale into the 60s and 70s, so keep your main team on hand.'
        ),
        'enc_filter': lambda eid: eid in {148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 173, 174, 175, 176, 177, 178, 179, 180, 181, 218},
        'route_filter': lambda t: t.get('region') == 'Johto' and (max(p['level'] for p in t['pokemon']) <= 25 or 60 <= max(p['level'] for p in t['pokemon']) <= 70),
        'boss_slugs': ['chuck', 'jasmine', 'morty'],
    },
    {
        'ch': 12, 'id': 'ch-12', 'color': '#be123c', 'cap': '72–80', 'badge': 'Johto Act II',
        'title': 'Johto Act II — Two Roads from Ecruteak',
        'toc_title': 'Two Roads from Ecruteak',
        'subtitle': 'West Branch (Violet–Goldenrod) & East Branch (Mahogany–Blackthorn)',
        'prose': (
            'After Morty, you can clear the next five Johto Gyms in any order. Take the west road through Violet, '
            'Azalea, and Goldenrod (Falkner, Bugsy, Whitney) or head east through Mahogany and Blackthorn (Pryce, '
            'Clair), switching branches anytime. Act II Gyms scale from Lv 72 to Lv 80 as your badge count grows, and '
            'collecting your seventh badge starts the Team Flare Radio Tower event.'
        ),
        'enc_filter': lambda eid: eid >= 145 and eid not in {148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 173, 174, 175, 176, 177, 178, 179, 180, 181, 218, 185, 198, 199, 200, 201, 202, 203, 215, 216, 217},
        'route_filter': lambda t: t.get('region') == 'Johto' and (26 <= max(p['level'] for p in t['pokemon']) <= 59 or 71 <= max(p['level'] for p in t['pokemon']) <= 80),
        'boss_slugs': ['falkner', 'bugsy', 'whitney', 'pryce', 'clair'],
    },
    {
        'ch': 13, 'id': 'ch-13', 'color': '#991b1b', 'cap': '80–95', 'toc_cap': '80–90', 'badge': 'Johto Apex',
        'title': 'Johto Act III — Indigo Plateau & Mt. Silver Summit',
        'toc_title': 'Indigo Plateau & Johto League',
        'subtitle': 'Radio Tower, Bell Tower, Indigo Plateau & Mt. Silver',
        'prose': (
            'Finish the Team Flare Radio Tower finale (Lv 80), clear the five Kimono Girls for Ho-Oh at Bell Tower, '
            'and use HM07 Waterfall in Mt. Mortar and Tohjo Falls on your way to Johto Victory Road. Indigo Plateau '
            'raises the cap to Lv 90 for the Johto Elite Four and Champion Lance, opening Route 28 and Mt. Silver '
            '(cap Lv 95) for Trainer Red.'
        ),
        'enc_filter': lambda eid: eid in {185, 198, 199, 200, 201, 202, 203, 215, 216, 217},
        'route_filter': lambda t: t.get('region') == 'Johto' and max(p['level'] for p in t['pokemon']) >= 81,
        'boss_slugs': ['will', 'koga', 'bruno', 'karen', 'lance', 'red'],
    },
]


# ---------------------------------------------------------------------------
# Pure-Python DS Graphics Decoders (Unova Map, Item Icons, 96x96 Battle Sprites)
# ---------------------------------------------------------------------------

def png_bytes(w: int, h: int, rgba: bytes) -> bytes:
    raw = b''.join(b'\x00' + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
        + chunk(b'IDAT', zlib.compress(raw, 9))
        + chunk(b'IEND', b'')
    )


def decomp_ds(data: bytes) -> bytes:
    if not data:
        return data
    if data[:4] in (b'RGCN', b'RLCN', b'RCSN', b'RECN'):
        return data
    if data[0] == 0x11:
        out_len = data[1] | (data[2] << 8) | (data[3] << 16)
        out = bytearray()
        i = 4
        n = len(data)
        while len(out) < out_len and i < n:
            flags = data[i]; i += 1
            for bit in range(8):
                if len(out) >= out_len or i >= n:
                    break
                if not (flags & (0x80 >> bit)):
                    out.append(data[i]); i += 1
                else:
                    b1 = data[i]; i += 1
                    ind = b1 >> 4
                    if ind == 0:
                        b2, b3 = data[i], data[i + 1]; i += 2
                        length = (((b1 & 0xF) << 4) | (b2 >> 4)) + 0x11
                        disp = (((b2 & 0xF) << 8) | b3) + 1
                    elif ind == 1:
                        b2, b3, b4 = data[i], data[i + 1], data[i + 2]; i += 3
                        length = (((b1 & 0xF) << 12) | (b2 << 4) | (b3 >> 4)) + 0x111
                        disp = (((b3 & 0xF) << 8) | b4) + 1
                    else:
                        b2 = data[i]; i += 1
                        length = ind + 1
                        disp = (((b1 & 0xF) << 8) | b2) + 1
                    for _ in range(length):
                        out.append(out[-disp])
        return bytes(out)
    if data[0] == 0x10:
        try:
            return ndspy.lz10.decompress(data)
        except Exception:
            return data
    return data


def decode_unova_map_b64(rom: ndspy.rom.NintendoDSRom) -> str:
    """Decode genuine in-game 8bpp 256-color Unova Town Map from a/0/8/4 (NCGR 7 + NCLR 0 + NSCR 16), cropped 256x168."""
    n084 = ndspy.narc.NARC(rom.getFileByName('a/0/8/4'))
    ncgr = decomp_ds(bytes(n084.files[7]))
    nclr = decomp_ds(bytes(n084.files[0]))
    nscr = decomp_ds(bytes(n084.files[16]))
    pos = ncgr.find(b'RAHC')
    pix = ncgr[pos + 0x20:]
    ppos = nclr.find(b'TTLP')
    pal_raw = nclr[ppos + 0x18:]
    # 8bpp extended 256-color palettes (512 bytes per palette)
    num_pals = len(pal_raw) // 512
    pals = []
    for pi in range(num_pals):
        p = []
        for ci in range(256):
            c = struct.unpack_from('<H', pal_raw, pi * 512 + ci * 2)[0]
            p.append(((c & 31) * 255 // 31, ((c >> 5) & 31) * 255 // 31, ((c >> 10) & 31) * 255 // 31, 255))
        pals.append(p)
    spos = nscr.find(b'NRCS')
    scr_raw = nscr[spos + 0x14:]
    w, h = 256, 168
    rgba = bytearray(w * h * 4)
    for ty in range(h // 8):
        for tx in range(w // 8):
            entry = struct.unpack_from('<H', scr_raw, (ty * 32 + tx) * 2)[0]
            tidx = entry & 0x3FF
            hflip = bool(entry & 0x400)
            vflip = bool(entry & 0x800)
            pidx = (entry >> 12) & 0xF
            pal = pals[pidx] if pidx < len(pals) else pals[0]
            b0 = tidx * 64
            for py in range(8):
                sy = 7 - py if vflip else py
                for px in range(8):
                    sx = 7 - px if hflip else px
                    ci = pix[b0 + sy * 8 + sx] if b0 + sy * 8 + sx < len(pix) else 0
                    ox, oy = tx * 8 + px, ty * 8 + py
                    rgba[(oy * w + ox) * 4:(oy * w + ox) * 4 + 4] = bytes(pal[ci])
    return 'data:image/png;base64,' + base64.b64encode(png_bytes(w, h, bytes(rgba))).decode('ascii')


def decode_item_icon_b64(arm9: bytes, n025: ndspy.narc.NARC, iid: int) -> str | None:
    """Decode genuine in-game 24x24 item icon from a/0/2/5 via ARM9 @ 0x8cd50 ItemIconTable."""
    if iid <= 0 or iid > 638:
        return None
    nc_i, pl_i = struct.unpack_from('<HH', arm9, 0x8CD50 + iid * 4)
    if nc_i >= len(n025.files) or pl_i >= len(n025.files):
        return None
    ncgr = decomp_ds(bytes(n025.files[nc_i]))
    nclr = decomp_ds(bytes(n025.files[pl_i]))
    pos = ncgr.find(b'RAHC')
    ppos = nclr.find(b'TTLP')
    if pos < 0 or ppos < 0:
        return None
    pix = ncgr[pos + 0x20:]
    pal_raw = nclr[ppos + 0x18:]
    if len(pal_raw) < 32:
        return None
    pal = []
    for i in range(16):
        c = struct.unpack_from('<H', pal_raw, i * 2)[0]
        pal.append(((c & 31) * 255 // 31, ((c >> 5) & 31) * 255 // 31, ((c >> 10) & 31) * 255 // 31, 0 if i == 0 else 255))
    # Decode full 32x32 tile grid and crop tight 24x24 icon
    buf = bytearray(32 * 32 * 4)
    for ti in range(16):
        tx, ty = ti % 4, ti // 4
        b0 = ti * 32
        for py in range(8):
            for px in range(0, 8, 2):
                bv = pix[b0 + py * 4 + px // 2] if b0 + py * 4 + px // 2 < len(pix) else 0
                for k, ci in enumerate((bv & 0xF, bv >> 4)):
                    ox, oy = tx * 8 + px + k, ty * 8 + py
                    buf[(oy * 32 + ox) * 4:(oy * 32 + ox) * 4 + 4] = bytes(pal[ci])
    crop = bytearray(24 * 24 * 4)
    for y in range(24):
        crop[y * 24 * 4:(y + 1) * 24 * 4] = buf[y * 32 * 4:y * 32 * 4 + 24 * 4]
    return 'data:image/png;base64,' + base64.b64encode(png_bytes(24, 24, bytes(crop))).decode('ascii')


def decode_mon_sprite_at_base(n004: ndspy.narc.NARC, base_idx: int, shiny: bool = False) -> bytes | None:
    """Decode genuine in-game Gen 5/BB2 battle sprite from a/0/0/4[base_idx] + [base_idx+18 normal / +19 shiny].

    For Boundless-expanded Gen 6-9 / Mega sprites (base_idx >= 13000) that exceed the 96x96 static sub=0 box
    (e.g., Walking Wake, Roaring Moon, Koraidon, Tinkaton, Mega Heatran/Darkrai/Rayquaza/Metagross/Dragonite),
    automatically decodes the full unclipped single-cell linear composite from sub=2 (256x128) centered cleanly
    inside a square padded canvas so zero wings, crests, hammers, or tails are ever cut off!
    """
    pal_off = 19 if shiny else 18
    if base_idx < 0 or base_idx + pal_off >= len(n004.files):
        return None
    raw_g = bytes(n004.files[base_idx])
    raw_p = bytes(n004.files[base_idx + pal_off])
    if shiny and len(raw_p) < 32 and base_idx + 18 < len(n004.files):
        raw_p = bytes(n004.files[base_idx + 18])
    if len(raw_g) < 100 or len(raw_p) < 32:
        return None
    ncgr = decomp_ds(raw_g)
    nclr = decomp_ds(raw_p)
    pos = ncgr.find(b'RAHC')
    ppos = nclr.find(b'TTLP')
    if pos < 0 or ppos < 0:
        return None
    pix = ncgr[pos + 0x20:]
    pal_raw = nclr[ppos + 0x18:]
    if len(pal_raw) < 32:
        return None
    pal = []
    for i in range(16):
        c = struct.unpack_from('<H', pal_raw, i * 2)[0]
        pal.append(((c & 31) * 255 // 31, ((c >> 5) & 31) * 255 // 31, ((c >> 10) & 31) * 255 // 31, 0 if i == 0 else 255))

    # Decode sub=0 (96x96 tiled quadrant layout)
    rgba = bytearray(96 * 96 * 4)
    ti = 0
    px0_cnt = 0
    edge_hit = False
    for qx, qy, qw, qh in [(0, 0, 64, 64), (64, 0, 32, 64), (0, 64, 64, 32), (64, 64, 32, 32)]:
        for ty in range(qh // 8):
            for tx in range(qw // 8):
                b0 = ti * 32
                for py in range(8):
                    for px in range(0, 8, 2):
                        bv = pix[b0 + py * 4 + px // 2] if b0 + py * 4 + px // 2 < len(pix) else 0
                        for k, ci in enumerate((bv & 0xF, bv >> 4)):
                            if ci:
                                ox, oy = qx + tx * 8 + px + k, qy + ty * 8 + py
                                rgba[(oy * 96 + ox) * 4:(oy * 96 + ox) * 4 + 4] = bytes(pal[ci])
                                px0_cnt += 1
                                if ox == 0 or ox == 95 or oy == 0 or oy == 95:
                                    edge_hit = True
                ti += 1

    # Check if Boundless-expanded sprite (base_idx >= 13000) has a full unclipped single-cell composite in sub=2
    if base_idx >= 13000 and base_idx + 4 < len(n004.files):
        raw2 = bytes(n004.files[base_idx + 2])
        raw4 = bytes(n004.files[base_idx + 4])
        if len(raw2) >= 64 and len(raw4) >= 32:
            ncer = decomp_ds(raw4)
            cebk = ncer.find(b'KBEC')
            n_cells = struct.unpack_from('<H', ncer, cebk + 8)[0] if cebk >= 0 else 99
            if n_cells == 1:
                ncgr2 = decomp_ds(raw2)
                rpos2 = ncgr2.find(b'RAHC')
                if rpos2 >= 0:
                    th2, tw2 = struct.unpack_from('<HH', ncgr2, rpos2 + 8)
                    pix2 = ncgr2[rpos2 + 0x20:]
                    W2, H2 = tw2 * 8, th2 * 8
                    min_x, max_x, min_y, max_y = W2, -1, H2, -1
                    px2_cnt = 0
                    for y in range(H2):
                        row_off = (y * W2) >> 1
                        for x in range(0, W2, 2):
                            bi = row_off + (x >> 1)
                            if bi < len(pix2):
                                bv = pix2[bi]
                                if bv & 0xF:
                                    px2_cnt += 1
                                    if x < min_x: min_x = x
                                    if x > max_x: max_x = x
                                    if y < min_y: min_y = y
                                    if y > max_y: max_y = y
                                if bv >> 4:
                                    px2_cnt += 1
                                    if x + 1 < min_x: min_x = x + 1
                                    if x + 1 > max_x: max_x = x + 1
                                    if y < min_y: min_y = y
                                    if y > max_y: max_y = y
                    if max_x >= min_x and max_y >= min_y:
                        bw, bh = max_x - min_x + 1, max_y - min_y + 1
                        if (bw > 96 or bh > 96) or (edge_hit and px2_cnt > px0_cnt):
                            side = max(96, bw + 4, bh + 4)
                            ox0 = (side - bw) // 2
                            oy0 = (side - bh) // 2
                            sq = bytearray(side * side * 4)
                            for y in range(bh):
                                sy = min_y + y
                                row_off = (sy * W2) >> 1
                                dst_row = (oy0 + y) * side + ox0
                                for x in range(bw):
                                    sx = min_x + x
                                    bi = row_off + (sx >> 1)
                                    bv = pix2[bi] if bi < len(pix2) else 0
                                    ci = (bv >> 4) if (sx & 1) else (bv & 0xF)
                                    if ci:
                                        d = (dst_row + x) * 4
                                        sq[d:d + 4] = bytes(pal[ci])
                            return png_bytes(side, side, bytes(sq))

    return png_bytes(96, 96, bytes(rgba))


def load_al4_form_sprite_table(arm9: bytes) -> dict[tuple[int, int], int]:
    """Dynamically locate & read BB2's 307-entry (species, form) -> a/0/0/4 base_idx table from AL[4]."""
    als = [x for x in extract_autoloads(arm9) if isinstance(x, list)][0]
    al4_addr, al4_data = als[4][0], als[4][1]
    tbl_off = -1
    # Signature scan: sid=3, fm=1 (Mega Venusaur) followed 14 bytes later by sid=3, fm=2 and sid=6, fm=1 (Mega Charizard X)
    for off in range(0, len(al4_data) - 42, 2):
        a = struct.unpack_from('<3H', al4_data, off)
        if a[0] == 3 and a[1] == 1 and 13000 <= a[2] <= 29000:
            b = struct.unpack_from('<3H', al4_data, off + 14)
            c = struct.unpack_from('<3H', al4_data, off + 28)
            if b[0] == 3 and b[1] == 2 and c[0] == 6 and c[1] == 1:
                tbl_off = off
                break
    if tbl_off < 0:
        tbl_off = 0x02205498 - al4_addr
    out: dict[tuple[int, int], int] = {}
    cur = tbl_off
    while cur + 14 <= len(al4_data):
        sid, fm, n004_idx = struct.unpack_from('<3H', al4_data, cur)
        if not (1 <= sid <= 1150 and 1 <= fm <= 40 and 13000 <= n004_idx <= 30000):
            break
        out[(sid, fm)] = n004_idx
        cur += 14
    return out


# Visually verified a/0/8/2[33..58] in-game 32x16 English Type & Category badges
ROM_TYPE_PAL = {
    'Normal':   (34, 0), 'Fighting': (35, 0), 'Flying':   (36, 1), 'Poison':   (37, 1),
    'Ground':   (38, 0), 'Rock':     (39, 0), 'Bug':      (40, 2), 'Ghost':    (41, 1),
    'Steel':    (42, 0), 'Fire':     (43, 0), 'Water':    (44, 1), 'Grass':    (45, 2),
    'Electric': (46, 0), 'Psychic':  (47, 1), 'Ice':      (48, 1), 'Dragon':   (49, 2),
    'Dark':     (50, 0), 'Fairy':    (51, 2),
}
ROM_CAT_PAL = {
    0: (56, 0, 'Status'),    # Slate-gray yin-yang
    1: (57, 0, 'Physical'),  # Fiery red-orange starburst
    2: (58, 1, 'Special'),   # Indigo concentric rings
}

# Visually verified a/0/7/1 in-game 80x80 Trainer Battle Sprite indices for all 29 Milestone Bosses + Story Characters
BOSS_TRAINER_N071_IDX = {
    'cheren': 97, 'roxie': 98, 'burgh': 95, 'elesa': 94, 'clay': 99,
    'skyla': 96, 'drayden': 100, 'marlon': 101, 'colress': 148, 'ghetsis': 151,
    'shauntal': 77, 'marshal': 78, 'grimsley': 79, 'caitlin': 80, 'iris': 155,
    'falkner': 109, 'bugsy': 110, 'whitney': 111, 'morty': 112, 'chuck': 113,
    'jasmine': 114, 'pryce': 115, 'clair': 116,
    'will': 230, 'koga': 229, 'bruno': 227, 'karen': 228, 'lance': 138, 'red': 187,
    'hugh': 127, 'plasma_m': 149, 'plasma_f': 150, 'rood': 152, 'zinzolin': 153,
    'shadow': 154, 'alder': 88, 'benga': 185, 'cynthia': 91, 'ingo': 87,
    'emmet': 92, 'galactic': 210, 'cyrus': 201, 'proton': 231, 'rocket': 250,
    'silver': 294, 'lyra': 270, 'az': 194, 'gladion': 211, 'lusamine': 269,
    'nessa': 279, 'eusine': 237, 'n': 40, 'xerosic': 315, 'aliana': 272,
    'lysandre': 271, 'calem': 199, 'bianca': 38, 'hilda': 145, 'hilbert': 144,
}


def decode_type_and_cat_icons_b64(rom: ndspy.rom.NintendoDSRom) -> tuple[dict[str, str], dict[int, str]]:
    """Decode genuine in-game 32x16 English Type badges (Normal..Fairy) and Physical/Special/Status logos from a/0/8/2."""
    n082 = ndspy.narc.NARC(rom.getFileByName('a/0/8/2'))
    pal_file = bytes(n082.files[33])
    ppos = pal_file.find(b'TTLP')
    pal_raw = pal_file[ppos + 0x18:]
    pals = []
    for pi in range(len(pal_raw) // 32):
        p = []
        for i in range(16):
            c = struct.unpack_from('<H', pal_raw, pi * 32 + i * 2)[0]
            p.append(((c & 31) * 255 // 31, ((c >> 5) & 31) * 255 // 31, ((c >> 10) & 31) * 255 // 31, 0 if i == 0 else 255))
        pals.append(p)

    def dec32x16(fi: int, pi: int, y0: int = 0, y1: int = 16) -> str:
        raw = bytes(n082.files[fi])
        pos = raw.find(b'RAHC')
        pix = raw[pos + 0x20:]
        pal = pals[pi]
        rgba = bytearray(32 * 16 * 4)
        for ti in range(8):
            tx, ty = ti % 4, ti // 4
            b0 = ti * 32
            for py in range(8):
                for px in range(0, 8, 2):
                    bv = pix[b0 + py * 4 + px // 2]
                    for k, ci in enumerate((bv & 0xF, bv >> 4)):
                        ox, oy = tx * 8 + px + k, ty * 8 + py
                        rgba[(oy * 32 + ox) * 4:(oy * 32 + ox) * 4 + 4] = bytes(pal[ci])
        h_out = y1 - y0
        cropped = bytes(rgba[y0 * 32 * 4:y1 * 32 * 4])
        return 'data:image/png;base64,' + base64.b64encode(png_bytes(32, h_out, cropped)).decode('ascii')

    # Crop 32x16 DS type tiles to their exact opaque 32x12 bounds (y=2..14) so logos fill cell height cleanly
    type_b64 = {t: dec32x16(fi, pi, 2, 14) for t, (fi, pi) in ROM_TYPE_PAL.items()}
    cat_b64 = {cat: dec32x16(fi, pi) for cat, (fi, pi, _) in ROM_CAT_PAL.items()}
    return type_b64, cat_b64


# Visually verified a/0/8/2[11..12] in-game DS Status Condition icons (PKRS, PAR, FRZ, SLP, PSN, BRN, FNT, TOX)
ROM_STATUS_ROWS = [
    ('PKRS', 0, 0, 23),
    ('PAR',  1, 1, 20),
    ('FRZ',  2, 1, 20),
    ('SLP',  3, 1, 20),
    ('PSN',  4, 1, 20),
    ('BRN',  5, 1, 20),
    ('FNT',  6, 1, 20),
    ('TOX',  7, 1, 20),
]


def decode_status_icons_b64(rom: ndspy.rom.NintendoDSRom) -> dict[str, str]:
    """Decode genuine in-game DS status condition badges (BRN, PAR, PSN, TOX, SLP, FRZ, FNT, PKRS) from a/0/8/2[11..12]."""
    n082 = ndspy.narc.NARC(rom.getFileByName('a/0/8/2'))
    pal_file = bytes(n082.files[11])
    ppos = pal_file.find(b'TTLP')
    pal_raw = pal_file[ppos + 0x18:]
    pal = []
    for i in range(16):
        c = struct.unpack_from('<H', pal_raw, i * 2)[0]
        pal.append(((c & 31) * 255 // 31, ((c >> 5) & 31) * 255 // 31, ((c >> 10) & 31) * 255 // 31, 0 if i == 0 else 255))
    raw = bytes(n082.files[12])
    pos = raw.find(b'RAHC')
    pix = raw[pos + 0x20:]
    out: dict[str, str] = {}
    for code, row, x0, x1 in ROM_STATUS_ROWS:
        full = bytearray(32 * 8 * 4)
        for tx in range(4):
            ti = row * 4 + tx
            b0 = ti * 32
            for py in range(8):
                for px in range(0, 8, 2):
                    bv = pix[b0 + py * 4 + px // 2]
                    for k, ci in enumerate((bv & 0xF, bv >> 4)):
                        ox = tx * 8 + px + k
                        full[(py * 32 + ox) * 4:(py * 32 + ox) * 4 + 4] = bytes(pal[ci])
        cw, ch = x1 - x0, 6
        crop = bytearray(cw * ch * 4)
        for py in range(ch):
            for px in range(cw):
                src_i = (py * 32 + (x0 + px)) * 4
                dst_i = (py * cw + px) * 4
                crop[dst_i:dst_i + 4] = full[src_i:src_i + 4]
        out[code] = 'data:image/png;base64,' + base64.b64encode(png_bytes(cw, ch, bytes(crop))).decode('ascii')
    return out


_DS_OAM_SHAPES = {
    (0, 0): (8, 8),   (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
    (1, 0): (16, 8),  (1, 1): (32, 8),  (1, 2): (32, 16), (1, 3): (64, 32),
    (2, 0): (8, 16),  (2, 1): (8, 32),  (2, 2): (16, 32), (2, 3): (32, 64),
}


def decode_trainer_n071_b64(n071: ndspy.narc.NARC, idx: int) -> str | None:
    """Decode any genuine in-game DS Trainer Battle Sprite from a/0/7/1 (static 80x80 or animated MultiCell)."""
    if idx < 0 or idx * 8 + 7 >= len(n071.files):
        return None
    raw_g = bytes(n071.files[idx * 8])
    raw_p = bytes(n071.files[idx * 8 + 7])
    nclr = decomp_ds(raw_p)
    ppos = nclr.find(b'TTLP')
    if ppos < 0:
        return None
    pal_raw = nclr[ppos + 0x18:]
    pal = [
        ((struct.unpack_from('<H', pal_raw, i * 2)[0] & 31) * 255 // 31,
         ((struct.unpack_from('<H', pal_raw, i * 2)[0] >> 5) & 31) * 255 // 31,
         ((struct.unpack_from('<H', pal_raw, i * 2)[0] >> 10) & 31) * 255 // 31,
         0 if i == 0 else 255)
        for i in range(16)
    ]
    # Primary path: 80x80 tiled static trainer sprite in sub=0
    if len(raw_g) >= 150:
        ncgr = decomp_ds(raw_g)
        pos = ncgr.find(b'RAHC')
        if pos >= 0:
            pix = ncgr[pos + 0x20:]
            rgba = bytearray(80 * 80 * 4)
            ti = 0
            for qx, qy, qw, qh in [(0, 0, 64, 64), (64, 0, 16, 32), (64, 32, 16, 32), (0, 64, 32, 16), (32, 64, 32, 16), (64, 64, 16, 16)]:
                for ty in range(qh // 8):
                    for tx in range(qw // 8):
                        b0 = ti * 32
                        for py in range(8):
                            for px in range(0, 8, 2):
                                bv = pix[b0 + py * 4 + px // 2] if b0 + py * 4 + px // 2 < len(pix) else 0
                                for k, ci in enumerate((bv & 0xF, bv >> 4)):
                                    ox, oy = qx + tx * 8 + px + k, qy + ty * 8 + py
                                    rgba[(oy * 80 + ox) * 4:(oy * 80 + ox) * 4 + 4] = bytes(pal[ci])
                        ti += 1
            return 'data:image/png;base64,' + base64.b64encode(png_bytes(80, 80, bytes(rgba))).decode('ascii')

    # Fallback path: animated MultiCell trainer sprite (sub=1 linear 2D NCGR + sub=2 NCER + sub=3 NANR + sub=4 NMCR)
    try:
        ncgr = decomp_ds(bytes(n071.files[idx * 8 + 1]))
        ncer = decomp_ds(bytes(n071.files[idx * 8 + 2]))
        nanr = decomp_ds(bytes(n071.files[idx * 8 + 3]))
        nmcr = decomp_ds(bytes(n071.files[idx * 8 + 4]))
        rpos = ncgr.find(b'RAHC')
        kpos = ncer.find(b'KBEC')
        apos = nanr.find(b'KNBA')
        mpos = nmcr.find(b'KBCM')
        if min(rpos, kpos, apos, mpos) < 0:
            return None
        pix = ncgr[rpos + 0x20:]
        num_cells, bank_type, oam_off, _mapping = struct.unpack_from('<HHII', ncer, kpos + 8)
        b_start = kpos + 8 + oam_off
        entry_sz = 16 if bank_type == 1 else 8
        cells = []
        for ci in range(num_cells):
            oam_cnt, _, cell_oam_off = struct.unpack_from('<HHI', ncer, b_start + ci * entry_sz)
            oam_base = b_start + num_cells * entry_sz + cell_oam_off
            cells.append([struct.unpack_from('<HHH', ncer, oam_base + oi * 6) for oi in range(oam_cnt)])
        nseq, _totf, pseq, pfrm, panim = struct.unpack_from('<HHIII', nanr, apos + 8)
        seq_first = []
        for si in range(nseq):
            _nf, _sf, elem_type, _sa, _pm, f_off = struct.unpack_from('<HHHHII', nanr, apos + 8 + pseq + si * 16)
            d_off, _dur, _ = struct.unpack_from('<IHH', nanr, apos + 8 + pfrm + f_off)
            ad = apos + 8 + panim + d_off
            if elem_type == 0:
                c_idx = struct.unpack_from('<H', nanr, ad)[0]
                tx, ty = 0, 0
            elif elem_type == 1:
                c_idx, _, _, _, tx, ty = struct.unpack_from('<HHiihh', nanr, ad)
            else:
                c_idx, _, tx, ty = struct.unpack_from('<HHhh', nanr, ad)
            seq_first.append((c_idx, tx, ty))
        _nmc, _, mcoff, hoff = struct.unpack_from('<HHII', nmcr, mpos + 8)
        nn, _, noff = struct.unpack_from('<HHI', nmcr, mpos + 8 + mcoff)
        nodes = [struct.unpack_from('<HhhH', nmcr, mpos + 8 + hoff + noff + ni * 8)[:3] for ni in range(nn)]
        ops = []
        minx, miny, maxx, maxy = 9999, 9999, -9999, -9999
        for seq_i, nx, ny in reversed(nodes):
            if seq_i >= len(seq_first):
                continue
            c_idx, tx, ty = seq_first[seq_i]
            if c_idx >= len(cells):
                continue
            for a0, a1, a2 in reversed(cells[c_idx]):
                y = a0 & 0xFF
                y = y - 256 if y >= 128 else y
                x = a1 & 0x1FF
                x = x - 512 if x >= 256 else x
                w, h = _DS_OAM_SHAPES.get(((a0 >> 14) & 3, (a1 >> 14) & 3), (8, 8))
                is_aff = bool(a0 & 0x0100)
                if is_aff and bool(a0 & 0x0200):
                    x += w // 2
                    y += h // 2
                hflip = False if is_aff else bool(a1 & 0x1000)
                vflip = False if is_aff else bool(a1 & 0x2000)
                px0, py0 = nx + tx + x, ny + ty + y
                minx = min(minx, px0)
                miny = min(miny, py0)
                maxx = max(maxx, px0 + w)
                maxy = max(maxy, py0 + h)
                ops.append((px0, py0, w, h, hflip, vflip, a2 & 0x3FF))
        if not ops:
            return None
        bw, bh = maxx - minx, maxy - miny
        cw, ch = max(80, bw + 4), max(80, bh + 4)
        offx = (cw - bw) // 2 - minx
        offy = (ch - bh) // 2 - miny
        rgba = bytearray(cw * ch * 4)
        for px0, py0, w, h, hflip, vflip, raw_tile in ops:
            bx = (raw_tile & 31) * 8
            by = (raw_tile >> 5) * 8
            for py in range(h):
                for px in range(w):
                    sx = (w - 1 - px) if hflip else px
                    sy = (h - 1 - py) if vflip else py
                    gx, gy = bx + sx, by + sy
                    b_off = gy * 128 + (gx >> 1)
                    if b_off >= len(pix):
                        continue
                    bv = pix[b_off]
                    ci = (bv >> 4) if (gx & 1) else (bv & 0xF)
                    if ci == 0:
                        continue
                    ox, oy = offx + px0 + px, offy + py0 + py
                    if 0 <= ox < cw and 0 <= oy < ch:
                        rgba[(oy * cw + ox) * 4:(oy * cw + ox) * 4 + 4] = bytes(pal[ci])
        return 'data:image/png;base64,' + base64.b64encode(png_bytes(cw, ch, bytes(rgba))).decode('ascii')
    except Exception:
        return None


def decode_boss_trainer_sprites_b64(rom: ndspy.rom.NintendoDSRom) -> dict[str, str]:
    """Decode genuine in-game DS Trainer Battle Sprites for all 29 Milestone Bosses from a/0/7/1."""
    n071 = ndspy.narc.NARC(rom.getFileByName('a/0/7/1'))
    out: dict[str, str] = {}
    for slug, idx in BOSS_TRAINER_N071_IDX.items():
        uri = decode_trainer_n071_b64(n071, idx)
        if uri:
            out[slug] = uri
    return out


def format_evo_cond(method: int, param: int, lut: BB2Lookup) -> tuple[str, str]:
    """Return (condition_label, item_name_or_empty) for visual Pokédex evolution chain arrows."""
    iname = (lambda x: lut.item_names[x] if 0 < x < len(lut.item_names) else f'Item #{x}')
    mname = (lambda x: lut.move_names[x] if 0 < x < len(lut.move_names) else f'Move #{x}')
    sname = (lambda x: lut.species_names[x] if 0 < x < len(lut.species_names) else f'Species #{x}')
    if method == 4:
        return (f'Lv {param}', '')
    if method in (1, 39):
        return ('High Friendship', '')
    if method in (3, 37):
        return ('Friendship (Night)', '')
    if method == 36:
        return ('Friendship (Day)', '')
    if method in (5, 7):
        return ('Trade / Linking Cord', 'Linking Cord')
    if method == 6:
        it = iname(param)
        return (f'Trade / Use {it}', it)
    if method == 8:
        it = iname(param)
        return (f'Use {it}', it)
    if method == 9:
        return (f'Lv {param} (Atk > Def)', '')
    if method == 10:
        return (f'Lv {param} (Atk = Def)', '')
    if method == 11:
        return (f'Lv {param} (Atk < Def)', '')
    if method == 45:
        return (f'Lv {param & 0xff} (Nature)', '')
    if method in (12, 13, 14):
        return (f'Lv {param}', '')
    if method == 15:
        return (f'Lv {param} (Empty Slot + Poké Ball)', 'Poké Ball')
    if method == 17:
        it = iname(param)
        return (f'Use {it} (♂ Male)', it)
    if method == 18:
        it = iname(param)
        return (f'Use {it} (♀ Female)', it)
    if method == 19:
        it = iname(param)
        return (f'Lv Up holding {it} (Day)', it)
    if method == 20:
        it = iname(param)
        return (f'Lv Up holding {it} (Night)', it)
    if method == 21:
        return (f'Lv Up knowing {mname(param)}', '')
    if method == 22:
        return (f'Lv Up w/ {sname(param)} in party', '')
    if method == 23:
        return (f'Lv {param} (♂ Male)', '')
    if method == 24:
        return (f'Lv {param} (♀ Female)', '')
    if method == 32:
        return (f'Lv {param} (Day)', '')
    if method == 33:
        return (f'Lv {param} (Night)', '')
    if method == 34:
        return (f'Lv {param & 0xFF} (+ Dark in party)', '')
    if method == 35:
        return (f'Lv {param} (Rain)', '')
    if method == 38:
        return ('Lv Up (Companion)', '')
    if method == 41:
        it = iname(param)
        return (f'Use {it} (Night)', it)
    if method == 42:
        return ('Friendship + Fairy Move', '')
    if method == 43:
        return (f'Lv {param} (Dusk)', '')
    if method == 44:
        it = iname(param)
        return (f'Use {it} (Regional)', it)
    return (f'Special ({method}:{param})', '')


def aggregate_pool(method_name: str, slots: list[dict]) -> list[tuple[str, int, int, int, int]]:
    wts = SLOT_WEIGHTS.get(method_name, [10] * len(slots))
    agg: dict[tuple[str, int], list[int]] = {}
    for sl, wt in zip(slots, wts):
        key = (sl['species'], int(sl.get('form', 0)))
        mn, mx = int(sl['min']), int(sl['max'])
        if key not in agg:
            agg[key] = [wt, mn, mx]
        else:
            agg[key][0] += wt
            agg[key][1] = min(agg[key][1], mn)
            agg[key][2] = max(agg[key][2], mx)
    rows = [(sp, fm, v[0], v[1], v[2]) for (sp, fm), v in agg.items()]
    rows.sort(key=lambda r: (-r[2], r[0]))
    return rows


def main() -> None:
    print('[1/6] Loading compiled ROMs & archives...')
    rom_rx = ndspy.rom.NintendoDSRom.fromFile(str(REPO / 'build' / 'nds' / 'bb2_vol2.nds'))
    rom_base = ndspy.rom.NintendoDSRom.fromFile(str(REPO / BASE_VOL1_ROM))
    lut = BB2Lookup(rom_rx)
    sid_to_nat, _ = build_sid_nat_dex_maps(lut, REPO)

    arm9_rx = ndspy.codeCompression.decompress(rom_rx.arm9)
    n004_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/0/0/4'))
    n016_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/0/1/6'))
    n016_bs = ndspy.narc.NARC(rom_base.getFileByName('a/0/1/6'))
    n018_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/0/1/8'))
    n018_bs = ndspy.narc.NARC(rom_base.getFileByName('a/0/1/8'))
    n019_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/0/1/9'))
    n021_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/0/2/1'))
    n024_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/0/2/4'))
    n025_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/0/2/5'))
    n282_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/2/8/2'))
    n283_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/2/8/3'))
    mart_counts_rx = bytes(n283_rx.files[0])
    # Decode official in-game text banks early so Big Cards (solo rosters) & modals share ROM descriptions
    n002_dex = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/0/2')])
    dex_desc_442 = decode_gen5_text(bytes(n002_dex.files[442]))
    dex_cat_464 = decode_gen5_text(bytes(n002_dex.files[464]))
    item_desc_63 = decode_gen5_text(bytes(n002_dex.files[63]))
    ab_names_374 = decode_gen5_text(bytes(n002_dex.files[374]))
    ab_desc_375 = decode_gen5_text(bytes(n002_dex.files[375]))
    move_desc_402 = decode_gen5_text(bytes(n002_dex.files[402]))

    def _clean_rom_desc(s: str) -> str:
        c = ' '.join((s or '').replace('\n', ' ').split())
        return '' if c in ('-', '---', '-----') else c

    ab_desc_lookup: dict[str, str] = {}
    for _aid_l in range(1, min(len(ab_names_374), len(ab_desc_375))):
        _anm_l = _clean_rom_desc(ab_names_374[_aid_l])
        if _anm_l:
            ab_desc_lookup[norm_key(_anm_l)] = _clean_rom_desc(ab_desc_375[_aid_l])

    print('[2/6] Extracting real in-game DS graphics (Unova Map, Type/Category Logos, 29 Boss Sprites, Item Icons, 649 Gen 1-5 Sprites)...')
    MON_DIR.mkdir(parents=True, exist_ok=True)
    unova_map_b64 = decode_unova_map_b64(rom_rx)
    type_icons_b64, cat_icons_b64 = decode_type_and_cat_icons_b64(rom_rx)
    status_icons_b64 = decode_status_icons_b64(rom_rx)
    boss_trainer_b64 = decode_boss_trainer_sprites_b64(rom_rx)

    def type_badge_img(tname: str, cls: str = 't-img') -> str:
        if tname in type_icons_b64:
            slug = re.sub(r'[^a-z0-9]', '', tname.lower())
            esc_t = html.escape(tname)
            return f'<i class="{cls} t-bg-{slug}" role="img" aria-label="{esc_t}" title="{esc_t}"></i>'
        return f'<span class="tpill" style="background:{TYPE_COLORS.get(tname, "#64748b")}">{html.escape(tname)}</span>'

    def cat_logo_img(cat_id: int, cls: str = 'cat-img') -> str:
        lbl = ROM_CAT_PAL.get(cat_id, (56, 0, 'Status'))[2]
        if cat_id in cat_icons_b64:
            return f'<i class="{cls} cat-bg-{cat_id}" role="img" aria-label="{lbl}" title="{lbl}"></i>'
        return f'<span class="mv-cat">{lbl[:3]}</span>'

    # Load all 16 genuine official Gym Badge PNG artworks (8 Unova + 8 Johto) as reusable CSS data-URI classes!
    BADGES_DIR = GUIDE_DIR / 'assets' / 'badges'
    GYM_BADGE_ORDER: list[dict] = [
        # Unova (8)
        {'boss': 'cheren',  'slug': 'basic',   'name': 'Basic Badge',   'region': 'Unova', 'num': 1, 'leader': 'Cheren',  'gym': 'Aspertia City Gym',   'ch': 'ch-1'},
        {'boss': 'roxie',   'slug': 'toxic',   'name': 'Toxic Badge',   'region': 'Unova', 'num': 2, 'leader': 'Roxie',   'gym': 'Virbank City Gym',    'ch': 'ch-2'},
        {'boss': 'burgh',   'slug': 'insect',  'name': 'Insect Badge',  'region': 'Unova', 'num': 3, 'leader': 'Burgh',   'gym': 'Castelia City Gym',   'ch': 'ch-3'},
        {'boss': 'elesa',   'slug': 'bolt',    'name': 'Bolt Badge',    'region': 'Unova', 'num': 4, 'leader': 'Elesa',   'gym': 'Nimbasa City Gym',    'ch': 'ch-4'},
        {'boss': 'clay',    'slug': 'quake',   'name': 'Quake Badge',   'region': 'Unova', 'num': 5, 'leader': 'Clay',    'gym': 'Driftveil City Gym',  'ch': 'ch-5'},
        {'boss': 'skyla',   'slug': 'jet',     'name': 'Jet Badge',     'region': 'Unova', 'num': 6, 'leader': 'Skyla',   'gym': 'Mistralton City Gym', 'ch': 'ch-6'},
        {'boss': 'drayden', 'slug': 'legend',  'name': 'Legend Badge',  'region': 'Unova', 'num': 7, 'leader': 'Drayden', 'gym': 'Opelucid City Gym',   'ch': 'ch-7'},
        {'boss': 'marlon',  'slug': 'wave',    'name': 'Wave Badge',    'region': 'Unova', 'num': 8, 'leader': 'Marlon',  'gym': 'Humilau City Gym',    'ch': 'ch-8'},
        # Johto (8)
        {'boss': 'chuck',   'slug': 'storm',   'name': 'Storm Badge',   'region': 'Johto', 'num': 1, 'leader': 'Chuck',   'gym': 'Cianwood City Gym',   'ch': 'ch-11'},
        {'boss': 'jasmine', 'slug': 'mineral', 'name': 'Mineral Badge', 'region': 'Johto', 'num': 2, 'leader': 'Jasmine', 'gym': 'Olivine City Gym',    'ch': 'ch-11'},
        {'boss': 'morty',   'slug': 'fog',     'name': 'Fog Badge',     'region': 'Johto', 'num': 3, 'leader': 'Morty',   'gym': 'Ecruteak City Gym',   'ch': 'ch-11'},
        {'boss': 'falkner', 'slug': 'zephyr',  'name': 'Zephyr Badge',  'region': 'Johto', 'num': 4, 'leader': 'Falkner', 'gym': 'Violet City Gym',     'ch': 'ch-12'},
        {'boss': 'bugsy',   'slug': 'hive',    'name': 'Hive Badge',    'region': 'Johto', 'num': 5, 'leader': 'Bugsy',   'gym': 'Azalea Town Gym',     'ch': 'ch-12'},
        {'boss': 'whitney', 'slug': 'plain',   'name': 'Plain Badge',   'region': 'Johto', 'num': 6, 'leader': 'Whitney', 'gym': 'Goldenrod City Gym',  'ch': 'ch-12'},
        {'boss': 'pryce',   'slug': 'glacier', 'name': 'Glacier Badge', 'region': 'Johto', 'num': 7, 'leader': 'Pryce',   'gym': 'Mahogany Town Gym',   'ch': 'ch-12'},
        {'boss': 'clair',   'slug': 'rising',  'name': 'Rising Badge',  'region': 'Johto', 'num': 8, 'leader': 'Clair',   'gym': 'Blackthorn City Gym', 'ch': 'ch-12'},
    ]
    GYM_BADGE_BY_BOSS: dict[str, dict] = {b['boss']: b for b in GYM_BADGE_ORDER}
    GYM_BADGES_BY_CH: dict[str, list[dict]] = defaultdict(list)
    for _gb in GYM_BADGE_ORDER:
        GYM_BADGES_BY_CH[_gb['ch']].append(_gb)
    gym_badge_b64: dict[str, str] = {}
    for _gb in GYM_BADGE_ORDER:
        _bp = BADGES_DIR / f'{_gb["slug"]}.png'
        assert _bp.exists(), f'Missing official badge PNG: {_bp}'
        _raw_b = _bp.read_bytes()
        assert _raw_b[:8] == b'\x89PNG\r\n\x1a\n', f'Invalid PNG header for badge: {_bp}'
        gym_badge_b64[_gb['slug']] = 'data:image/png;base64,' + base64.b64encode(_raw_b).decode('ascii')

    def gym_badge_art(badge_slug: str, cls: str = 'gb-art', title_txt: str = '') -> str:
        esc_t = html.escape(title_txt or badge_slug.title() + ' Badge')
        return f'<i class="{cls} gb-bg-{badge_slug}" role="img" aria-label="{esc_t}" title="{esc_t}"></i>'

    badge_css_rules = '\n'.join(
        [f'.t-bg-{re.sub(r"[^a-z0-9]", "", t.lower())} {{ background-image: url("{type_icons_b64[t]}"); }}' for t in TYPE_ORDER if t in type_icons_b64]
        + [f'.cat-bg-{cid} {{ background-image: url("{cat_icons_b64[cid]}"); }}' for cid in (0, 1, 2) if cid in cat_icons_b64]
        + [f'.gb-bg-{b["slug"]} {{ background-image: url("{gym_badge_b64[b["slug"]]}"); }}' for b in GYM_BADGE_ORDER]
    )

    def _svg_placeholder(w: int, h: int) -> str:
        return f"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='{max(1, int(w))}' height='{max(1, int(h))}'/%3E"

    _png_dims_cache: dict[str, tuple[int, int]] = {}
    def _png_dims(uri: str) -> tuple[int, int]:
        if not uri:
            return (0, 0)
        hit = _png_dims_cache.get(uri)
        if hit is not None:
            return hit
        dims = (0, 0)
        try:
            if uri.startswith('data:image/png;base64,'):
                raw = base64.b64decode(uri.split(',', 1)[1][:64])
                if len(raw) >= 24 and raw[:8] == b'\x89PNG\r\n\x1a\n':
                    dims = struct.unpack('>II', raw[16:24])
        except Exception:
            dims = (0, 0)
        _png_dims_cache[uri] = dims
        return dims

    def _dims_attr(uri: str, fallback: tuple[int, int] = (0, 0)) -> str:
        w, h = _png_dims(uri)
        if not (w and h):
            w, h = fallback
        return f' width="{w}" height="{h}"' if (w and h) else ''

    # Calibrated per-section reserved heights (desktop 1280px, mobile 390px) so lazy <template>
    # hydration never causes the scrollbar thumb to jump or shrink while scrolling down.
    _LAZY_SEC_HEIGHTS: dict[str, tuple[int, int]] = {
        'ch-2': (14228, 26246), 'ch-3': (15310, 29300), 'ch-4': (18420, 37667),
        'ch-5': (18037, 34161), 'ch-6': (24692, 50637), 'ch-7': (33410, 65960),
        'ch-8': (20870, 40124), 'ch-9': (38127, 73830), 'unova-backtracking': (19051, 35977),
        'ch-10': (109537, 210935), 'ch-11': (43691, 78584), 'ch-12': (59872, 112146),
        'ch-13': (47335, 88844), 'app-tms': (4294, 13296), 'app-grottos': (4122, 10764),
        'app-econ': (14500, 32000), 'app-moves': (27000, 76000), 'app-legends': (8210, 23838),
        'app-trades': (4130, 11455), 'app-megastones': (12651, 37602),
    }
    def _lazy_sec_style(sec_id: str) -> str:
        hd, hm = _LAZY_SEC_HEIGHTS.get(sec_id, (18000, 34000))
        return f' style="--sec-h-d:{hd}px;--sec-h-m:{hm}px"'

    def status_icon_img(code: str, title: str | None = None) -> str:
        src = status_icons_b64.get(code)
        lbl = html.escape(title or code)
        if src:
            return f'<img class="st-ico-img" src="{src}"{_dims_attr(src, (24, 10))} alt="{html.escape(code)}" title="{lbl}">'
        return f'<span class="st-badge">{html.escape(code)}</span>'

    # Build 100% genuine in-game ROM sprite extractor for ALL Gen 1-9, Regional Forms, and Mega Evolutions!
    al4_forms = load_al4_form_sprite_table(arm9_rx)
    rom_mon_cache: dict[tuple[int, int], str] = {}

    def resolve_n004_base(sid: int, fm: int) -> int | None:
        if (sid, fm) in al4_forms:
            return al4_forms[(sid, fm)]
        if fm == 0:
            if 1 <= sid <= 649:
                return sid * 20
            if 710 <= sid <= 1085:
                return 15065 + (sid - 710) * 20
        # Vanilla Gen 1-5 alternate forms: use a/0/1/6 `form_sprites_start` (bytes 30..31), NOT `form_stats_start`!
        # In BW2 a/0/0/4, vanilla alternate forms start at slot 685 (Unown: 0..26, Castform: 27..29, Deoxys: 30..32,
        # Burmy/Wormadam: 33..36, Cherrim/Shellos/Gastrodon: 37..39, Rotom: 40..44, Giratina/Shaymin: 45..46,
        # Basculin/Darmanitan: 47..48, Deerling/Sawsbuck: 49..54, Forces/Kyurem/Keldeo/Meloetta/Genesect: 55..65).
        if 1 <= sid <= 649 and sid < len(n016_rx.files):
            _fstat, fspr, fcnt = struct.unpack_from('<HHB', bytes(n016_rx.files[sid]), 28)
            if 1 <= fm < fcnt and (fspr > 0 or sid == 201):
                slot = 685 + fspr + (fm - 1)
                b_idx = slot * 20
                if b_idx + 19 < len(n004_rx.files) and len(n004_rx.files[b_idx]) >= 150:
                    return b_idx
        if 1 <= sid <= 649:
            return sid * 20
        if 710 <= sid <= 1085:
            return 15065 + (sid - 710) * 20
        return None

    rom_mon_b64: dict[str, str] = {}
    rom_mon_shiny_b64: dict[str, str] = {}
    BLANK_GIF = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'

    def get_rom_mon_key(sid: int, fm: int, ensure_shiny: bool = False) -> str | None:
        key = (sid, fm)
        mkey = f'{sid}_f{fm}'
        if key not in rom_mon_cache:
            bidx = resolve_n004_base(sid, fm)
            if bidx is None:
                return None
            # Include exact a/0/0/4 base index in disk cache filename so AL[4] offset or ROM updates never serve stale sprites!
            out_p = MON_DIR / f'{sid}_f{fm}_b{bidx}.png'
            if out_p.exists():
                pb = out_p.read_bytes()
            else:
                pb = decode_mon_sprite_at_base(n004_rx, bidx, shiny=False)
                if not pb:
                    return None
                out_p.write_bytes(pb)
            rom_mon_b64[mkey] = 'data:image/png;base64,' + base64.b64encode(pb).decode('ascii')
            rom_mon_cache[key] = mkey
        if ensure_shiny and mkey not in rom_mon_shiny_b64:
            bidx = resolve_n004_base(sid, fm)
            if bidx is not None:
                out_sp = MON_DIR / f'{sid}_f{fm}_b{bidx}_s.png'
                if out_sp.exists():
                    spb = out_sp.read_bytes()
                else:
                    spb = decode_mon_sprite_at_base(n004_rx, bidx, shiny=True)
                    if spb:
                        out_sp.write_bytes(spb)
                if spb:
                    rom_mon_shiny_b64[mkey] = 'data:image/png;base64,' + base64.b64encode(spb).decode('ascii')
        return rom_mon_cache[key]

    # Cache decoded in-game item icons (tiny ~220B base64 PNGs)
    item_icon_cache: dict[str, str] = {}

    def get_item_icon(item_name: str) -> str:
        if not item_name:
            return ''
        k = norm_key(item_name)
        if k in item_icon_cache:
            return item_icon_cache[k]
        b64 = ''
        try:
            iid = lut.item_id(item_name)
            res = decode_item_icon_b64(arm9_rx, n025_rx, iid)
            if res:
                b64 = res
        except Exception:
            pass
        # Fallback for extended TM96-TM125 -> use TM01 disc icon
        if not b64 and item_name.upper().startswith('TM'):
            res = decode_item_icon_b64(arm9_rx, n025_rx, 328)
            if res:
                b64 = res
        item_icon_cache[k] = b64
        return b64

    def item_img_tag(item_name: str, cls: str = 'it-ic') -> str:
        b64 = get_item_icon(item_name)
        if not b64:
            return ''
        k = norm_key(item_name)
        return f'<img class="{cls}" data-item="{html.escape(k)}" src="{BLANK_GIF}" width="24" height="24" decoding="async" alt="">'

    def mon_sprite_key(sp_name: str, fm: int = 0, item_name: str = '') -> str:
        """Always extract genuine in-game 96x96 DS battle sprites from a/0/0/4 (Gen 1-9, Regional Forms & Megas!)."""
        try:
            sid = lut.species_id(sp_name)
            eff_fm = fm
            if item_name:
                try:
                    iid = lut.item_id(item_name)
                    if (sid, iid) in mega_form_by_sp_item:
                        eff_fm = mega_form_by_sp_item[(sid, iid)]
                except Exception:
                    pass
            k = get_rom_mon_key(sid, eff_fm)
            if k:
                return k
        except Exception:
            pass
        return ''

    def mon_img_tag(sp_name: str, fm: int = 0, item_name: str = '', cls: str = 'mon-spr', alt: str | None = None, shiny: bool = False) -> str:
        k = mon_sprite_key(sp_name, fm, item_name)
        alt_txt = html.escape(sp_name if alt is None else alt)
        if not k:
            cls_attr = f' class="{cls}"' if cls else ''
            return f'<img{cls_attr} src="{BLANK_GIF}" width="96" height="96" alt="{alt_txt}" style="opacity:0.2">'
        sh_cls = f'{cls} img-shimmer'.strip() if cls != 'tb-st-spr' else cls
        cls_attr = f' class="{sh_cls}"' if sh_cls else ''
        sh_attr = ' data-mon-shiny="1"' if shiny else ''
        return f'<img{cls_attr} data-mon="{k}"{sh_attr} src="{BLANK_GIF}" width="96" height="96" decoding="async" alt="{alt_txt}">'

    def eff_price(item_name: str) -> int:
        try:
            iid = lut.item_id(item_name)
            return struct.unpack_from('<H', n024_rx.files[iid], 0)[0] * 10
        except Exception:
            return 0

    print('[3/6] Loading Vol. II JSON datasets & compiling TM/Learnset/Evolution tables...')
    enc_all = json.load(open(REPO / 'data/vol2/encounters.json'))['locations']
    from tools.guide.vol2_facts import wild_grass
    meltan_area, meltan_hint, meltan_level = wild_grass(enc_all, 'Meltan')
    econ_marts = json.load(open(REPO / 'data/vol2/economy_marts.json'))
    marts_all = econ_marts['marts']
    items_all = json.load(open(REPO / 'data/vol2/economy_items.json'))['items']
    grottos_all = json.load(open(REPO / 'data/vol2/hidden_grottos.json'))['grottos']
    tr_unova = json.load(open(REPO / 'data/vol2/trainers_unova.json'))['trainers']
    tr_johto = json.load(open(REPO / 'data/vol2/trainers_johto.json'))['trainers']
    tr_routes = json.load(open(REPO / 'data/vol2/trainers_routes.json'))['trainers']
    route_plans = json.loads((REPO / 'data/vol2/checkpoints.json').read_text())
    checkpoints = route_plans['checkpoints']
    minibosses = {tid: c['tip'] for c in checkpoints if c['kind'] == 'miniboss' for tid in c['ids']}
    from collections import Counter
    # Search both sets even if the player is viewing the other difficulty.
    trainer_terms = {}
    for trainer in (*tr_unova, *tr_johto, *tr_routes):
        party = [*trainer.get('pokemon', []), *trainer.get('challenge', {}).get('sets', [])]
        terms = (term for mon in party for term in
                 (mon.get('species'), mon.get('ability'), mon.get('item'), *mon.get('moves', [])) if term)
        trainer_terms[trainer['id']] = ' '.join(dict.fromkeys(terms))
    _SPECIALIST_NOTE_TEMPLATES = {
        'Intimidate': '{user} lowers your Attack on switch-in with Intimidate.',
        'Will-O-Wisp': 'Watch for {user}’s Will-O-Wisp burning physical attackers.',
        'Sucker Punch': 'Watch for {user}’s Sucker Punch punishing direct attacks with priority.',
        'Stealth Rock': 'Watch for {user} setting Stealth Rock entry hazards.',
        'Toxic': 'Watch for {user}’s Toxic wearing down bulky Pokémon.',
        'Yawn': 'Watch for {user}’s Yawn forcing switches or sleep.',
        'Rapid Spin': '{user} can clear entry hazards and boost Speed with Rapid Spin.',
        'Knock Off': 'Watch for {user}’s Knock Off removing held items.',
        'Fake Out': 'Watch for {user} opening with a turn-1 Fake Out flinch.',
        'FirstImpression': 'Watch for {user}’s turn-1 First Impression priority hit.',
        'Stun Spore': 'Watch for {user}’s Stun Spore inflicting paralysis.',
        'Reflect': 'Watch for {user} setting Reflect to halve physical damage.',
        'Swords Dance': 'Don’t let {user} set up Swords Dance uncontested.',
        'U-turn': 'Watch for {user} pivoting out with U-turn.',
        'Volt Switch': 'Watch for {user} pivoting out with Volt Switch.',
        'Toxic Spikes': 'Watch for {user} laying Toxic Spikes — a grounded Poison type absorbs them.',
        'Roost': 'Keep pressure on {user} so it can’t stall with Roost.',
        'Protect': 'Expect {user} to scout or stall turns with Protect.',
        'Dragon Dance': 'Don’t let {user} boost Attack and Speed with Dragon Dance.',
        'Icy Wind': 'Watch for {user}’s Icy Wind lowering your Speed.',
        'Rock Tomb': 'Watch for {user}’s Rock Tomb lowering your Speed.',
        'Thunder Wave': 'Watch for {user}’s Thunder Wave — bring a Ground type or Cheri Berry.',
        'Sunny Day': 'Watch for {user} setting harsh sunlight with Sunny Day.',
    }
    tough_trainers, specialist_lessons = {}, {}
    areas = Counter(t['victory_location'] for t in tr_routes if t.get('challenge'))
    for trainer in tr_routes:
        tid = trainer['id']
        if lesson := trainer.get('lesson'):
            user = trainer['pokemon'][lesson['slot']]['species']
            mech = lesson['mechanic']
            tmpl = _SPECIALIST_NOTE_TEMPLATES.get(mech)
            specialist_lessons[tid] = (
                tmpl.format(user=user)
                if tmpl
                else f"Watch for {user}’s {mech.replace('FirstImpression', 'First Impression')}."
            )
        if plan := trainer.get('challenge'):
            route = route_plans['route_access'][str(tid)]
            tough_trainers[tid] = {
                'access': route['access'].title() + ' battle',
                'rest': 'Heal up at ' + route['prepare'],
                'label': ('Miniboss' if tid in minibosses else
                          'Challenge miniboss' if plan['tier'] == 'miniboss' else 'Tough in Challenge'),
                'tier': plan['tier'], 'window': plan['window'], 'prize': trainer['victory_item'],
                'recovery': areas[trainer['victory_location']] > 1,
                'tip': minibosses.get(tid, 'Switch to Challenge Mode to view this trainer’s upgraded moveset and held items.'),
                'title': plan['title'], 'plan': plan['plan'], 'responses': plan['responses'],
            }
    curr_cfg = json.load(open(REPO / 'data/vol2/curriculum.json'))['milestones']
    hints_cfg = json.load(open(REPO / 'data/vol2/dialogue_hints.json'))['hints']

    # Build TM01-TM199 complete map
    tm_move_map = build_tm_move_map(rom_rx)       # item_id -> move_id
    tm_bit_map = build_tm_bit_map(rom_rx)         # move_id -> bit (0..94 for TM01-TM95)
    ext_tm_bit_map = build_ext_tm_bit_map(rom_rx) # move_id -> tml_index (101..254 for TM96-TM199 + HM07)
    tml1_raw = bytes(n025_rx.files[TML1_FILE_IDX])

    # Parse live compiled ROM PokéMarts (a/2/8/2 + a/2/8/3 + per-mart custom prices / a/0/2/4)
    def read_rom_mart_items(mart_id: int) -> list[tuple[int, str, str, int]]:
        """Return [(item_id, item_name, tm_move_name, price_yen), ...] for a compiled ROM mart."""
        if mart_id >= len(n282_rx.files):
            return []
        raw = bytes(n282_rx.files[mart_id])
        cnt = mart_counts_rx[mart_id] if mart_id < len(mart_counts_rx) else (len(raw) // 2)
        if cnt <= 0 or len(raw) < cnt * 2:
            return []
        item_ids = [struct.unpack_from('<H', raw, j * 2)[0] for j in range(cnt)]
        custom_prices: list[int] | None = None
        sentinel_off = cnt * 2
        if len(raw) >= sentinel_off + 2 and struct.unpack_from('<H', raw, sentinel_off)[0] == 0xFFFF:
            price_off = sentinel_off + 2
            if price_off % 4 != 0:
                price_off += 2
            if len(raw) >= price_off + cnt * 4:
                custom_prices = [struct.unpack_from('<I', raw, price_off + j * 4)[0] for j in range(cnt)]
        out_items: list[tuple[int, str, str, int]] = []
        for j, iid in enumerate(item_ids):
            if iid <= 0 or iid >= len(lut.item_names):
                continue
            inm = (lut.item_names[iid] or '').strip()
            if not inm or inm.startswith('-'):
                continue
            base_pr = struct.unpack_from('<H', bytes(n024_rx.files[iid]), 0)[0] * 10 if iid < len(n024_rx.files) else 0
            pr = custom_prices[j] if (custom_prices and custom_prices[j] > 0) else base_pr
            mv_nm = ''
            if iid in tm_move_map:
                _tmid = tm_move_map[iid]
                if 0 < _tmid < len(lut.move_names):
                    mv_nm = lut.move_names[_tmid]
            out_items.append((iid, inm, mv_nm, pr))
        return out_items

    # Reverse map bit -> TM label + move name (sourced directly from all active ROM marts!)
    tm_entries: list[dict] = []
    tm_item_to_mart: dict[str, list[str]] = defaultdict(list)
    _tm_std_tier_earliest: dict[str, str] = {}
    for _mid, _mcat, _mttl, _msub, _mtag, _mshort in ROM_MART_DIRECTORY:
        for _iid_m, _inm_m, _mv_m, _pr_m in read_rom_mart_items(_mid):
            if not _inm_m.upper().startswith('TM'):
                continue
            _ik_tm = norm_key(_inm_m)
            if _mcat == 'tiers':
                if _ik_tm not in _tm_std_tier_earliest:
                    _tm_std_tier_earliest[_ik_tm] = _mshort
            else:
                if _mshort not in tm_item_to_mart[_ik_tm]:
                    tm_item_to_mart[_ik_tm].append(_mshort)
    for _ik_tm, _tier_lbl in _tm_std_tier_earliest.items():
        tm_item_to_mart[_ik_tm].insert(0, _tier_lbl)
    tm_item_to_pickup: dict[str, list[str]] = defaultdict(list)
    for it in items_all:
        tm_item_to_pickup[norm_key(it['new_item'])].append(it.get('zone', ''))

    # Ordered TM01..TM125
    bit_to_tm_std: dict[int, tuple[str, str, int]] = {}
    bit_to_tm_ext: dict[int, tuple[str, str, int]] = {}
    for iid, mid in sorted(tm_move_map.items()):
        iname = lut.item_names[iid] if iid < len(lut.item_names) else f'Item {iid}'
        if not iname.upper().startswith('TM'):
            continue
        mname = lut.move_names[mid] if mid < len(lut.move_names) else f'Move {mid}'
        md = read_move(bytes(n021_rx.files[mid]))
        mt = TYPES[md['type']]
        pr = struct.unpack_from('<H', n024_rx.files[iid], 0)[0] * 10
        srcs = tm_item_to_mart.get(norm_key(iname), []) + [f'Pickup: {z}' for z in tm_item_to_pickup.get(norm_key(iname), [])]
        if not srcs:
            srcs = ['Story / Overworld']
        # Extract numeric TM number
        digits = ''.join(c for c in iname[2:5] if c.isdigit())
        tm_num = int(digits) if digits else 999
        tm_entries.append({
            'num': tm_num, 'item': iname, 'iid': iid, 'move': mname, 'mid': mid,
            'type': mt, 'cat': md['category'], 'bp': md['power'], 'acc': md['accuracy'], 'pp': md['pp'],
            'price': pr, 'src': '; '.join(dict.fromkeys(srcs)),
        })
        if mid in tm_bit_map:
            bit_to_tm_std[tm_bit_map[mid]] = (f'TM{tm_num:02d}', mname, md['type'])
        if mid in ext_tm_bit_map:
            bit_to_tm_ext[ext_tm_bit_map[mid]] = (f'TM{tm_num:02d}', mname, md['type'])
    tm_entries.sort(key=lambda x: x['num'])

    # Map bosses & Gym Guide briefings
    tr_by_id = {int(t['id']): t for t in tr_unova + tr_johto}
    all_tr_by_id = {int(t['id']): t for t in tr_routes + tr_unova + tr_johto}
    # Challenge Mode boss TIDs are difficulty variants of the Normal roster — never list them
    # as separate trainers (boss cards already expose both teams via Easy/Normal/Challenge panes).
    rendered_trainer_ids: set[int] = set(TR3D_CHALLENGE_BOSS_TIDS)
    # Synthesize virtual Challenge boss records for inline `challenge` plans (Colress, Ghetsis, Johto bosses)
    # so boss cards render distinct Normal vs Challenge rosters and validate_battle_advice audits both modes.
    for _t_src in tr_unova + tr_johto:
        _ch_plan = _t_src.get('challenge')
        if not (_ch_plan and _ch_plan.get('party_id') and _ch_plan.get('sets')):
            continue
        _cpid = int(_ch_plan['party_id'])
        if _cpid in tr_by_id:
            continue
        _c_mons = []
        for _pm, _cs in zip(_t_src['pokemon'], _ch_plan['sets']):
            _m_copy = dict(_pm)
            if _cs.get('moves'):
                _m_copy['moves'] = list(_cs['moves'])
            if 'item' in _cs:
                _m_copy['item'] = _cs['item']
            for _k_ov in ('level', 'ability', 'form', 'species'):
                if _cs.get(_k_ov) is not None:
                    _m_copy[_k_ov] = int(_cs[_k_ov]) if _k_ov in ('level', 'form') else _cs[_k_ov]
            _c_mons.append(_m_copy)
        _c_rec = dict(_t_src)
        _c_rec['id'] = _cpid
        _c_rec['mode'] = 'Challenge'
        _c_rec['pokemon'] = _c_mons
        _c_rec['_tr3d_tid'] = int(_t_src['id'])
        tr_by_id[_cpid] = _c_rec
        all_tr_by_id[_cpid] = _c_rec
        rendered_trainer_ids.add(_cpid)
    rendered_trainer_anchor: dict[int, str] = {}
    gift_anchor_by_sp: dict[tuple[str, int], str] = {}
    gift_anchors_list_by_sp: dict[tuple[str, int], list[tuple[str, str]]] = defaultdict(list)
    _used_gift_ids: set[str] = set()
    special_spread_plan: dict = {}
    leg_anchor_by_sp: dict[tuple[str, int], str] = {}
    trainer_mon_db: dict[str, dict] = {}
    trainer_meta_db: dict[int, dict] = {}
    _cur_ch_ctx: dict[str, str] = {'id': '', 'lbl': ''}
    referenced_items_norm: set[str] = set()

    def _register_trainer_meta(
        tid: int, *, name: str = '', role: str = '', fmt: str = '',
        loc: str = '', ch: str = '', zid: int | None = None,
        anchor: str = '', prio: int = 0, pin: str = ''
    ) -> None:
        tid_i = int(tid)
        cur = trainer_meta_db.setdefault(tid_i, {})
        if prio >= int(cur.get('p', -1)):
            cur['p'] = prio
            if name: cur['n'] = name
            if role: cur['r'] = role
            if loc: cur['loc'] = loc
            if anchor: cur['a'] = anchor
        else:
            if name and not cur.get('n'): cur['n'] = name
            if role and not cur.get('r'): cur['r'] = role
            if loc and not cur.get('loc'): cur['loc'] = loc
            if anchor and not cur.get('a'): cur['a'] = anchor
        if fmt and not cur.get('f'): cur['f'] = fmt
        if ch or _cur_ch_ctx.get('lbl'):
            if not cur.get('ch') or prio >= int(cur.get('p', 0)):
                cur['ch'] = ch or _cur_ch_ctx.get('lbl', '')
        if zid is not None and not cur.get('z'):
            cur['z'] = int(zid)
        if pin and not cur.get('pin'):
            cur['pin'] = pin

    def _safe_pidx(sp_name: str, fm: int = 0) -> int:
        try:
            sid = lut.species_id(sp_name)
            return get_personal_entry_idx(n016_rx, sid, int(fm))
        except Exception:
            return 0

    # Decode ALL 55 compiled AL[4] + a/0/9/2[1272..1326] Boss Nature / IV / EV override tables
    # AND compiled a/0/6/5[1017] Mega Stone -> Mega Form table for exact in-battle stat spreads!
    n092_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/0/9/2'))
    n091_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/0/9/1'))
    n071_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/0/7/1'))
    n065_rx = ndspy.narc.NARC(rom_rx.getFileByName('a/0/6/5'))

    # Dynamically locate the ARM9 Trainer Class -> a/0/7/1 battle sprite index table
    # (shifted from 0xb8eb8 in BB2 v1.0.9 to 0xb9f58 in BB2 v1.1.0) using canonical Unova bosses.
    _TR_CLS_SPR_ANCHORS = (
        (112, 94), (113, 95), (114, 96), (116, 98), (117, 99),
        (118, 100), (119, 101), (186, 148), (189, 151), (193, 155), (197, 97),
    )
    _tr_cls_spr_table_off: int | None = None
    _c0_a, _i0_a = _TR_CLS_SPR_ANCHORS[0]
    _needle_a = struct.pack('<H', _i0_a)
    _pos_a = 0
    while True:
        _hit_a = arm9_rx.find(_needle_a, _pos_a)
        if _hit_a < 0:
            break
        _pos_a = _hit_a + 1
        _cand_base = _hit_a - _c0_a * 2
        if _cand_base < 0 or (_cand_base & 1):
            continue
        if all(
            _cand_base + _ac * 2 + 2 <= len(arm9_rx)
            and struct.unpack_from('<H', arm9_rx, _cand_base + _ac * 2)[0] == _ai
            for _ac, _ai in _TR_CLS_SPR_ANCHORS
        ):
            _tr_cls_spr_table_off = _cand_base
            break
    if _tr_cls_spr_table_off is None:
        raise RuntimeError("Failed to locate ARM9 Trainer Class -> a/0/7/1 sprite table!")

    # On-demand genuine in-game DS trainer battle portrait cache (ARM9 class -> a/0/7/1 idx)
    tr_spr_b64: dict[str, str] = {}

    def get_trainer_sprite_idx(tid: int) -> int | None:
        if not (0 <= tid < len(n091_rx.files)):
            return None
        h_b = bytes(n091_rx.files[tid])
        if len(h_b) < 17:
            return None
        cls = h_b[1] + (256 if (h_b[16] & 0x02) else 0)
        off = _tr_cls_spr_table_off + cls * 2
        if off + 2 > len(arm9_rx):
            return None
        idx = struct.unpack_from('<H', arm9_rx, off)[0]
        key = str(idx)
        if key not in tr_spr_b64:
            uri = decode_trainer_n071_b64(n071_rx, idx)
            if not uri:
                return None
            tr_spr_b64[key] = uri
        return idx
    mega_records = parse_mega_table(bytes(n065_rx.files[MEGA_TABLE_FILE_IDX]), lut)
    mega_form_by_sp_item: dict[tuple[int, int], int] = {
        (r['species_id'], r['item_id']): r['form']
        for r in mega_records
    }
    mega_ability_by_sp_item: dict[tuple[int, int], str] = {}
    for _mk, _mfm in mega_form_by_sp_item.items():
        _mpidx = get_personal_entry_idx(n016_rx, _mk[0], _mfm)
        _mab1 = read_personal(bytes(n016_rx.files[_mpidx]))['ability1']
        if 0 < _mab1 < len(lut.ability_names):
            mega_ability_by_sp_item[_mk] = lut.ability_names[_mab1]
    mega_by_key: dict[tuple[int, int], dict] = {}
    for mr in mega_records:
        mkey_t = (mr['species_id'], mr['form'])
        if mkey_t not in mega_by_key:
            mega_by_key[mkey_t] = mr

    def mega_display_name(nm: str, item_name: str) -> str:
        low = item_name.lower()
        if low == 'blue orb' or low == 'red orb':
            return f'Primal {nm}'
        if 'ultranecroz' in low:
            return f'Ultra {nm}'
        for suf in (' X', ' Y', ' Z', ' G'):
            if item_name.endswith(suf):
                return f'Mega {nm}{suf}'
        return f'Mega {nm}'

    def _form_disp_name(s_id: int, s_nm: str, f_id: int) -> str:
        full_nm = canonical_species_name(s_nm)
        if not f_id:
            return full_nm
        if (s_id, f_id) in mega_by_key:
            return mega_display_name(full_nm, lut.item_names[mega_by_key[(s_id, f_id)]['item_id']])
        if (s_id, f_id) in SPECIAL_FORM_LABELS:
            return SPECIAL_FORM_LABELS[(s_id, f_id)]
        slug_hint = (
            REGIONAL_FORM_SLUGS.get((norm_key(s_nm), f_id))
            or REGIONAL_FORM_SLUGS.get((norm_key(full_nm), f_id))
        )
        if slug_hint:
            if '-alola' in slug_hint:
                return f'Alolan {full_nm}'
            if '-galar' in slug_hint:
                return f'Galarian {full_nm}'
            if '-hisui' in slug_hint:
                return f'Hisuian {full_nm}'
            if slug_hint.endswith('-paldeacombat'):
                return f'Paldean {full_nm} (Combat)'
            if slug_hint.endswith('-paldeablaze'):
                return f'Paldean {full_nm} (Blaze)'
            if slug_hint.endswith('-paldeaaqua'):
                return f'Paldean {full_nm} (Aqua)'
            if '-paldea' in slug_hint:
                return f'Paldean {full_nm}'
            return f'{full_nm} ({slug_hint.split("-", 1)[-1].title()})'
        return f'{full_nm} (Form {f_id})'

    def _mon_disp_name(sp_name: str, fm: int = 0) -> str:
        try:
            s_id = lut.species_id(sp_name)
        except Exception:
            s_id = 0
        return _form_disp_name(s_id, sp_name, int(fm))
    tr3d_by_tid: dict[int, list[list[dict]]] = (
        parse_tr3d_table(bytes(n092_rx.files[TR3D_FILE_IDX]))
        if TR3D_FILE_IDX < len(n092_rx.files) else {}
    )
    # Extract AL[4] TrainerClassResource table (0x0221BC18, 512 x 4B; byte +1 = class sex)
    # to derive every trainer Pokémon's exact deterministic in-game gender (TrainerUtil_LoadParty).
    _tr_cls_res_tbl = b''
    try:
        from tools.nds.build_patch import blz_decompress as _blz_dec_g, extract_autoloads as _ext_al_g
        _AL4_TR_CLASS_RES = 0x0221BC18
        _, _, _al_segs_g = _ext_al_g(_blz_dec_g(bytes(rom_rx.arm9)))
        _al4_g = next((s for s in _al_segs_g if s[0] <= _AL4_TR_CLASS_RES < s[0] + len(s[1])), None)
        if _al4_g is not None:
            _tr_cls_res_tbl = bytes(_al4_g[1][_AL4_TR_CLASS_RES - _al4_g[0] : _AL4_TR_CLASS_RES - _al4_g[0] + 512 * 4])
    except Exception:
        _tr_cls_res_tbl = b''

    _tr_gender_cache: dict[int, list[int]] = {}

    def _compute_trainer_slot_gender(tid: int, slot_idx: int, pidx: int) -> int:
        """Exact Gen 5 / BB2 TrainerUtil_LoadParty gender: 0=Male, 1=Female, 2=Genderless."""
        if tid not in _tr_gender_cache:
            genders: list[int] = []
            if 0 <= tid < len(n091_rx.files) and tid < len(n092_rx.files):
                h_b = bytes(n091_rx.files[tid])
                p_b = bytes(n092_rx.files[tid])
                nmon = h_b[3] if len(h_b) >= 4 else 0
                if nmon > 0 and len(p_b) >= nmon * 8:
                    tr_cls = h_b[1] + (256 if (len(h_b) > 16 and (h_b[16] & 0x02)) else 0)
                    cls_sex = _tr_cls_res_tbl[tr_cls * 4 + 1] if (tr_cls * 4 + 1) < len(_tr_cls_res_tbl) else 0
                    esz = len(p_b) // nmon
                    pid_base = 0x78 if cls_sex == 1 else 0x88
                    for si in range(nmon):
                        _, ga, _, sp_i, fm_i = struct.unpack_from('<BBHHH', p_b, si * esz)
                        p_idx_i = get_personal_entry_idx(n016_rx, sp_i, fm_i)
                        gr_i = n016_rx.files[p_idx_i][0x12] if p_idx_i < len(n016_rx.files) else 127
                        if ga != 0:
                            sex_req = ga & 0x0F
                            ab_req = (ga >> 4) & 0x0F
                            if sex_req != 0:
                                pid_base = gr_i + (2 if sex_req == 1 else -2)
                            if ab_req == 1:
                                pid_base &= ~1
                            elif ab_req == 2:
                                pid_base |= 1
                        pl = pid_base & 0xFF
                        if gr_i == 255:
                            genders.append(2)
                        elif gr_i == 254:
                            genders.append(1)
                        elif gr_i == 0:
                            genders.append(0)
                        else:
                            genders.append(1 if pl < gr_i else 0)
            _tr_gender_cache[tid] = genders
        cached = _tr_gender_cache[tid]
        if 0 <= slot_idx < len(cached):
            return cached[slot_idx]
        gr_f = n016_rx.files[pidx][0x12] if 0 <= pidx < len(n016_rx.files) else 255
        if gr_f == 255:
            return 2
        if gr_f == 254:
            return 1
        return 0

    def _fmt_gender_badge_html(g: int) -> str:
        if g == 0:
            return ' <span class="pf-g-badge text-sky-500 dark:text-sky-400 font-bold text-[0.72em] leading-none" title="Male" aria-label="Male">♂</span>'
        if g == 1:
            return ' <span class="pf-g-badge text-pink-500 dark:text-pink-400 font-bold text-[0.72em] leading-none" title="Female" aria-label="Female">♀</span>'
        return ''
    boss_overrides_by_tid: dict[int, list[dict]] = {}
    for _bidx, (_btid, _bmax) in enumerate(read_boss_override_table(bytes(rom_rx.arm9))):
        _fidx = 1272 + _bidx
        if _fidx >= len(n092_rx.files):
            continue
        _raw = bytes(n092_rx.files[_fidx])
        _slots = []
        for _k in range(len(_raw) // 16):
            _fl, _nat = _raw[_k * 16], _raw[_k * 16 + 1]
            _ivs = list(_raw[_k * 16 + 2 : _k * 16 + 8])   # [HP, Atk, Def, Spe, SpA, SpD]
            _evs = list(_raw[_k * 16 + 8 : _k * 16 + 14])  # [HP, Atk, Def, Spe, SpA, SpD]
            _slots.append({'flags': _fl, 'nature': _nat, 'ivs': _ivs, 'evs': _evs})
        boss_overrides_by_tid[_btid] = _slots

    # Nature stat multipliers indexed in display order (0=HP, 1=Atk, 2=Def, 3=SpA, 4=SpD, 5=Spe)
    # Gen 5 nature_id: plus = 1 + (id // 5), minus = 1 + (id % 5) in Gen 5 order [Atk, Def, Spe, SpA, SpD]
    _G5_NAT_TO_DISP = {0: 1, 1: 2, 2: 5, 3: 3, 4: 4}

    def _decode_slot_pack(sl: dict) -> tuple[str, int, int, list[int], list[int], bool]:
        is_sh = bool(sl['flags'] & 0x08)
        nat_id = sl['nature'] if (sl['flags'] & 1) else -1
        raw_ivs = sl['ivs'] if (sl['flags'] & 2) else [31] * 6
        raw_evs = sl['evs'] if (sl['flags'] & 4) else [0] * 6
        ivs_d = [raw_ivs[0], raw_ivs[1], raw_ivs[2], raw_ivs[4], raw_ivs[5], raw_ivs[3]]
        evs_d = [raw_evs[0], raw_evs[1], raw_evs[2], raw_evs[4], raw_evs[5], raw_evs[3]]
        pi = mi = -1
        nat_nm = 'Neutral'
        if 0 <= nat_id < len(TRADE_NATURE_NAMES):
            nat_nm = TRADE_NATURE_NAMES[nat_id]
            p5, m5 = nat_id // 5, nat_id % 5
            if p5 != m5:
                pi = _G5_NAT_TO_DISP[p5]
                mi = _G5_NAT_TO_DISP[m5]
        return nat_nm, pi, mi, ivs_d, evs_d, is_sh

    def _compute_boss_stat_spread(tid: int, slot_idx: int, p: dict, sid: int, fm: int, item_name: str, diff_tier: int | None = None) -> dict:
        lv = int(p['level'])
        # Use Mega-evolved base stats when holding matching Mega Stone!
        eff_fm = fm
        is_mega_form = False
        if item_name:
            try:
                iid = lut.item_id(item_name)
                if (sid, iid) in mega_form_by_sp_item:
                    eff_fm = mega_form_by_sp_item[(sid, iid)]
                    is_mega_form = True
            except Exception:
                pass
        pidx_e = get_personal_entry_idx(n016_rx, sid, eff_fm)
        pr_e = read_personal(bytes(n016_rx.files[pidx_e]))
        bases = [pr_e['hp'], pr_e['atk'], pr_e['def'], pr_e['spa'], pr_e['spd'], pr_e['spe']]

        if diff_tier is None:
            diff_tier = 2 if tid in TR3D_CHALLENGE_BOSS_TIDS else 1

        # Read compiled Law 3 TR3D table (a/0/9/2[1327]) for ALL 3 difficulties (0=Easy, 1=Normal, 2=Challenge)!
        tr3_tiers = tr3d_by_tid.get(tid)
        tr3_packs = None
        is_shiny_b = bool(p.get('shiny'))
        if tr3_tiers and slot_idx < 6 and (tr3_tiers[diff_tier][slot_idx]['flags'] & 0x0F):
            tr3_packs = []
            for _d in range(3):
                _nm, _pi, _mi, _ivs, _evs, _sh = _decode_slot_pack(tr3_tiers[_d][slot_idx])
                tr3_packs.append([_nm, _pi, _mi, _ivs, _evs])
            nat_lbl, plus_i, minus_i, ivs, evs, is_shiny_b = _decode_slot_pack(tr3_tiers[diff_tier][slot_idx])
        else:
            ovr_slots = boss_overrides_by_tid.get(tid)
            if ovr_slots and slot_idx < len(ovr_slots) and (ovr_slots[slot_idx]['flags'] & 0x0F):
                nat_lbl, plus_i, minus_i, ivs, evs, is_shiny_b = _decode_slot_pack(ovr_slots[slot_idx])
            else:
                nat_lbl, plus_i, minus_i = 'Neutral', -1, -1
                iv_val = 0
                if 0 <= tid < len(n091_rx.files) and tid < len(n092_rx.files):
                    h_b = bytes(n091_rx.files[tid])
                    p_b = bytes(n092_rx.files[tid])
                    nmon = h_b[3] if len(h_b) >= 4 else 0
                    if nmon > 0 and slot_idx < nmon:
                        esz = len(p_b) // nmon
                        iv_byte = p_b[slot_idx * esz]
                        iv_val = (iv_byte * 31) // 255
                ivs = [iv_val] * 6
                evs = [0] * 6

        stats_v = []
        for idx_s in range(6):
            bs, iv, ev = bases[idx_s], ivs[idx_s], evs[idx_s]
            if idx_s == 0:
                val = 1 if sid == 292 else ((2 * bs + iv + (ev // 4)) * lv) // 100 + lv + 10
            else:
                val = ((2 * bs + iv + (ev // 4)) * lv) // 100 + 5
                if idx_s == plus_i:
                    val = (val * 110) // 100
                elif idx_s == minus_i:
                    val = (val * 90) // 100
            stats_v.append(val)

        return {
            'stats': stats_v, 'bases': bases, 'ivs': ivs, 'evs': evs,
            'nature': nat_lbl, 'plus_i': plus_i, 'minus_i': minus_i,
            'is_mega': is_mega_form, 'is_shiny': is_shiny_b, 'bst': sum(bases),
            'tr3': tr3_packs,
        }
    from tools.vol2.vol2_preparation import battles, ceilings
    curr_by_tid = {}
    for m in curr_cfg:
        for _, opponents in battles(m):
            for tid in opponents:
                curr_by_tid[tid] = m
        for sol in m['intended_solutions']:
            if sol.get('optional_tm'):
                sol['role'] = f"{sol.get('role', '')} Optional move swap — {sol['optional_tm']}."

    def prep_summary(m):
        limits = ceilings(m)
        def band(mode):
            levels = limits[mode]
            return str(levels[0]) if len(levels) == 1 else f'{levels[0]}–{levels[-1]}'
        line = (f"Training target Lv. {m['cap']} · Normal cap {band('Normal')} · "
                f"Challenge cap {band('Challenge')} · Easy uncapped.")
        if m.get('pair_plan'):
            line = 'Double Battle. Bring two healthy leads. ' + line
        if m.get('arrival_tip'):
            line += ' ' + m['arrival_tip']
        if m.get('first_encounter_tip'):
            line += ' First encounter — ' + m['first_encounter_tip']
        return f'<div class="sol-prep">{_linkify_strategy_text(line)}</div>'

    briefings_by_slug = {}
    for h in hints_cfg:
        gym_l = (h.get('gym', '') + ' ' + h.get('note', '')).lower()
        for slug in TRAINER_SPRITES:
            if re.search(rf'\b{re.escape(slug)}\b', gym_l) and slug not in briefings_by_slug:
                briefings_by_slug[slug] = h['text']

    boss_spec_by_slug = {ch['key']: ch for ch in CHAPTER_META}
    milestone_tids = set()
    for ch in CHAPTER_META:
        milestone_tids.add(ch['normal_tid'])
        if ch.get('challenge_tid'):
            milestone_tids.add(ch['challenge_tid'])

    # ------------------------------------------------------------------
    # Full In-Game 3D Route, City & Dungeon Atlas Loader (142 Maps)
    # ------------------------------------------------------------------
    maps_manifest: list[dict] = []
    woven_events_by_ch: dict[str, list[dict]] = defaultdict(list)
    pg_return_maps_ordered: list[dict] = []
    maps_by_ch: dict[str, list[dict]] = defaultdict(list)
    map_img_b64: dict[str, str] = {}
    # Building interior maps (modal-only: never rendered as chapter spreads)
    interior_manifest: list[dict] = []
    interiors_by_parent: dict[int, list[dict]] = defaultdict(list)
    def _declutter_map_pins(mm: dict) -> None:
        """Deduplicate multi-tile identical event strips, bundle same-tile NPC gifts,
        and separate any remaining overlapping pins with deterministic collision repulsion
        while saving true tile anchor (ax, ay) for crisp SVG leader lines."""
        import math
        raw_pins = mm.get('pins', [])
        if not raw_pins:
            return

        # 0. Relocate story-gated static/gift pins on early-chapter maps into clean 'Return Later (Postgame / Climax)' badges
        #    so players never mistake a Postgame Lv 75 Legendary or Champion-gated Gift for an active early-chapter encounter!
        _CH_CAP_MAP = {
            'ch-1': 13, 'ch-2': 18, 'ch-3': 24, 'ch-4': 30, 'ch-5': 35,
            'ch-6': 41, 'ch-7': 47, 'ch-8': 52, 'ch-9': 62,
            'ch-10': 78, 'ch-11': 70, 'ch-12': 76, 'ch-13': 95,
        }
        ch_cur = mm.get('ch', '')
        ch_cap = _CH_CAP_MAP.get(ch_cur, 99)
        ch_num = int(ch_cur.split('-')[1]) if ch_cur.startswith('ch-') and ch_cur.split('-')[1].isdigit() else 10
        zid_cur = mm.get('zid')
        # Deduplicate Aspertia City's idle Rival NPC battle (same Rival #1 fight as Lookout stairs trigger E2)
        if zid_cur == 427:
            raw_pins = [
                p for p in raw_pins
                if not (p.get('k') == 'event' and str(p.get('l', '')).startswith('Battle:') and 'rival' in str(p.get('l', '')).lower())
            ]
        # Challenge Mode gym / E4 / Champion TIDs share the same NPC tile as the Normal roster —
        # keep one pin; Challenge teams live on the boss card's difficulty panes.
        raw_pins = [
            p for p in raw_pins
            if not (p.get('k') == 'trainer' and int(p.get('id') or 0) in TR3D_CHALLENGE_BOSS_TIDS)
        ]
        _POSTGAME_UNOVA_ITEMS = {
            "oak's letter": 'Chapter 10 · Postgame (Unova Champion — Professor Oak spawns at Lookout)',
            "oak’s letter": 'Chapter 10 · Postgame (Unova Champion — Professor Oak spawns at Lookout)',
            'prison bottle': 'Chapter 10 · Postgame (Unova Champion — spawns beside Hoopa)',
            'reins of unity': 'Chapter 10 · Postgame (Unova Champion — spawns beside Calyrex)',
            'rusted sword': 'Chapter 10 · Postgame (Unova Champion — beside Zacian in Pledge Grove)',
        }
        for p in raw_pins:
            pk_cur = p.get('k')
            lbl_l = str(p.get('l', '')).lower()
            it_l = str(p.get('it', '')).lower()
            if pk_cur in ('static', 'gift'):
                m_lv = re.search(r'lv\s*(\d+)', lbl_l)
                plv = int(m_lv.group(1)) if m_lv else 0
                is_pg_unova = (ch_num <= 9) and (
                    plv >= 70
                    or any(w in lbl_l for w in ('manaphy', 'poipole', 'solgaleo', 'lunala', 'kubfu', 'amanita', 'keldeo', 'zacian'))
                )
                is_late_johto = (ch_num in (11, 12)) and (
                    'floette' in lbl_l or (ch_num == 11 and plv >= 85)
                )
                if is_pg_unova:
                    p['k'] = 'postgame'
                    p['unlock'] = 'Chapter 10 · Postgame (Unova Champion)'
                elif is_late_johto:
                    p['k'] = 'postgame'
                    p['unlock'] = 'Chapter 13 · Johto Endgame / Bell Tower Climax'
            elif pk_cur in ('item', 'hidden') and ch_num <= 9:
                if it_l in _POSTGAME_UNOVA_ITEMS:
                    p['k'] = 'postgame'
                    p['unlock'] = _POSTGAME_UNOVA_ITEMS[it_l]
                elif zid_cur == 412 and it_l == 'hm06':
                    p['k'] = 'postgame'
                    p['unlock'] = 'Chapter 10 · Postgame (Unova Champion — Hugh Rematch in Undella Town)'
                elif zid_cur == 412 and it_l == 'big pearl' and '(npc)' in lbl_l:
                    p['k'] = 'postgame'
                    p['unlock'] = 'Chapter 10 · Postgame (Unova Champion — Swimmer after HM06 Dive scene)'
                elif zid_cur == 120 and it_l == 'charizardite g':
                    p['k'] = 'postgame'
                    p['unlock'] = 'Chapter 9 · After 8 Badges (Marlon) & Opelucid City Thaws (Leon Lv 60)'
            elif pk_cur == 'event' and ch_num <= 9:
                ev_txt = f"{p.get('l', '')} {p.get('s', '')}"
                ev_lvs = [int(x) for x in re.findall(r'Lv\s*(\d+)', ev_txt)]
                if ev_lvs and max(ev_lvs) > ch_cap + 10:
                    p['k'] = 'postgame'
                    p['unlock'] = 'Chapter 10 · Postgame (Unova Champion)'

        # 1. Collapse connected chains of same-label event triggers (e.g. 13-tile Eusine strip -> 1 centroid pin)
        ev_indices = [i for i, p in enumerate(raw_pins) if p.get('k') == 'event' or (p.get('k') == 'postgame' and 'battle:' in str(p.get('l', '')).lower())]
        parent = {i: i for i in ev_indices}
        def _find(a: int) -> int:
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for idx_a in range(len(ev_indices)):
            i = ev_indices[idx_a]
            pi = raw_pins[i]
            li = str(pi.get('l', '')).strip().lower()
            for idx_b in range(idx_a + 1, len(ev_indices)):
                j = ev_indices[idx_b]
                pj = raw_pins[j]
                if str(pj.get('l', '')).strip().lower() == li:
                    if math.hypot(pi['x'] - pj['x'], pi['y'] - pj['y']) <= 7.0:
                        ra, rb = _find(i), _find(j)
                        if ra != rb:
                            parent[rb] = ra
        ev_groups: dict[int, list[int]] = defaultdict(list)
        for i in ev_indices:
            ev_groups[_find(i)].append(i)
        collapsed_ev_rep: dict[int, dict] = {}
        drop_ev: set[int] = set()
        for grp in ev_groups.values():
            rep_i = grp[0]
            if len(grp) > 1:
                cx = round(sum(raw_pins[g]['x'] for g in grp) / len(grp), 2)
                cy = round(sum(raw_pins[g]['y'] for g in grp) / len(grp), 2)
                merged = dict(raw_pins[rep_i])
                merged['x'] = cx
                merged['y'] = cy
                collapsed_ev_rep[rep_i] = merged
                for g in grp[1:]:
                    drop_ev.add(g)

        # 2. Bundle multiple item pickups sitting on the exact same tile (e.g. Route 5 6x Berries NPC, Route 13 5x Flutes)
        it_indices = [i for i, p in enumerate(raw_pins) if p.get('k') == 'item']
        it_parent = {i: i for i in it_indices}
        def _ifind(a: int) -> int:
            while it_parent[a] != a:
                it_parent[a] = it_parent[it_parent[a]]
                a = it_parent[a]
            return a
        for idx_a in range(len(it_indices)):
            i = it_indices[idx_a]
            pi = raw_pins[i]
            for idx_b in range(idx_a + 1, len(it_indices)):
                j = it_indices[idx_b]
                pj = raw_pins[j]
                if math.hypot(pi['x'] - pj['x'], pi['y'] - pj['y']) <= 0.85:
                    ra, rb = _ifind(i), _ifind(j)
                    if ra != rb:
                        it_parent[rb] = ra
        it_groups: dict[int, list[int]] = defaultdict(list)
        for i in it_indices:
            it_groups[_ifind(i)].append(i)
        bundled_it_rep: dict[int, dict] = {}
        drop_it: set[int] = set()
        for grp in it_groups.values():
            if len(grp) > 1:
                rep_i = grp[0]
                merged = dict(raw_pins[rep_i])
                items_list = []
                seen_lbls = set()
                for g in grp:
                    pg = raw_pins[g]
                    lbl_g = str(pg.get('l', '')).strip()
                    it_g = str(pg.get('it', '')).strip()
                    if (lbl_g, it_g) not in seen_lbls:
                        seen_lbls.add((lbl_g, it_g))
                        items_list.append([lbl_g, it_g])
                merged['its'] = items_list
                clean_names = [x[0].replace(' (NPC)', '') for x in items_list]
                suf = ' (NPC)' if any('(NPC)' in x[0] for x in items_list) else ''
                merged['l'] = ', '.join(clean_names) + suf
                if not merged.get('s'):
                    merged['s'] = f'Multi-item spot ({len(items_list)} items)'
                bundled_it_rep[rep_i] = merged
                for g in grp[1:]:
                    drop_it.add(g)

        # Rebuild deduplicated pin list & renumber Event / Item / Static / Postgame / Trainer codes sequentially
        pins: list[dict] = []
        ev_n = 0
        it_n = 0
        sp_n = 0
        pg_n = 0
        tr_n = 0
        for i, p in enumerate(raw_pins):
            if i in drop_ev or i in drop_it:
                continue
            np = dict(collapsed_ev_rep.get(i, bundled_it_rep.get(i, p)))
            if np.get('k') == 'event':
                ev_n += 1
                np['c'] = f'E{ev_n}'
            elif np.get('k') == 'item':
                it_n += 1
                np['c'] = str(it_n)
            elif np.get('k') in ('static', 'gift'):
                sp_n += 1
                np['c'] = f'★{sp_n}'
            elif np.get('k') == 'postgame':
                pg_n += 1
                np['c'] = f'🔒{pg_n}'
            elif np.get('k') == 'trainer':
                tr_n += 1
                np['c'] = f'T{tr_n}'
            pins.append(np)

        # 3. True-Pixel Cartographic Pin Placement (V-fan / radial cluster pre-seed,
        #    pin-vs-pin + pin-vs-anchor-dot clearance, zero crossing leader lines!)
        w_px = max(1, int(mm.get('w', 512)))
        h_px = max(1, int(mm.get('h', 512)))
        if w_px >= h_px * 1.15:
            scale = min(820.0 / w_px, 480.0 / h_px)
        else:
            scale = min(420.0 / w_px, 660.0 / h_px)
        rw = max(220.0, w_px * scale)
        rh = max(180.0, h_px * scale)

        n = len(pins)
        ax_pct = [float(p['x']) for p in pins]
        ay_pct = [float(p['y']) for p in pins]
        ax = [v * rw / 100.0 for v in ax_pct]
        ay = [v * rh / 100.0 for v in ay_pct]
        dx = list(ax)
        dy = list(ay)
        hw = []
        hh = []
        for p in pins:
            k = p.get('k', '')
            code = str(p.get('c', ''))
            lbl = str(p.get('l', ''))
            if k == 'warp':
                pw = max(56.0, min(115.0, len(lbl) * 5.8 + 16.0))
                ph = 20.0
            elif k in ('later', 'postgame'):
                pw = max(34.0, len(code) * 7.4 + 14.0)
                ph = 20.0
            elif k in ('static', 'gift'):
                pw = max(30.0, len(code) * 7.4 + 12.0)
                ph = 22.0
            elif k == 'event':
                pw = max(28.0, len(code) * 7.4 + 12.0)
                ph = 20.0
            elif k in ('trainer', 'grotto'):
                pw = max(24.0, len(code) * 6.8 + 10.0)
                ph = 21.0
            else:
                pw = max(22.0, len(code) * 6.8 + 10.0)
                ph = 19.0
            # Include generous 8px inter-badge breathing margin (+4px per side)
            hw.append(pw * 0.5 + 4.0)
            hh.append(ph * 0.5 + 4.0)

        # Detect tight anchor clusters (pins whose natural boxes overlap)
        cp = list(range(n))
        def _cfind(a: int) -> int:
            while cp[a] != a:
                cp[a] = cp[cp[a]]
                a = cp[a]
            return a
        for i in range(n):
            for j in range(i + 1, n):
                if abs(ax[i] - ax[j]) < (hw[i] + hw[j] + 4.0) and abs(ay[i] - ay[j]) < (hh[i] + hh[j] + 4.0):
                    ra, rb = _cfind(i), _cfind(j)
                    if ra != rb:
                        cp[rb] = ra
        cgroups: dict[int, list[int]] = defaultdict(list)
        for i in range(n):
            cgroups[_cfind(i)].append(i)

        # Pre-seed tight clusters with crisp V-fans (2 pins) or open-sector radial fans (3+ pins)
        # so badges lift cleanly off their circular anchor dots instead of forming cramped barbells!
        in_cluster = set()
        for grp in cgroups.values():
            if len(grp) < 2:
                continue
            in_cluster.update(grp)
            cx = sum(ax[i] for i in grp) / len(grp)
            cy = sum(ay[i] for i in grp) / len(grp)
            if len(grp) == 2:
                i, j = grp[0], grp[1]
                # Order left-to-right (or top-to-bottom) for deterministic non-crossing fan
                if (ax[i], ay[i]) > (ax[j], ay[j]):
                    i, j = j, i
                vx, vy = ax[j] - ax[i], ay[j] - ay[i]
                dist = math.hypot(vx, vy)
                if dist < 2.0:
                    # Coincident anchors (e.g. Aspertia Starter + Oak's Letter): fan into open interior quadrant
                    sx = 1.0 if cx < rw * 0.5 else -1.0
                    sy = 1.0 if cy < rh * 0.5 else -1.0
                    rad = max(hw[i], hw[j], hh[i], hh[j]) + 17.0
                    # Fan at ~20° and ~72° into the open quadrant
                    a1 = math.atan2(sy * 0.35, sx * 0.94)
                    a2 = math.atan2(sy * 0.94, sx * 0.35)
                    dx[i], dy[i] = cx + math.cos(a1) * rad, cy + math.sin(a1) * rad
                    dx[j], dy[j] = cx + math.cos(a2) * rad, cy + math.sin(a2) * rad
                else:
                    ux, uy = vx / dist, vy / dist
                    # Choose perpendicular pointing away from nearest map border (prefer UP for horizontal pairs)
                    px_n, py_n = -uy, ux
                    if abs(ux) >= abs(uy):
                        # Horizontal pair (e.g. Route 19 E3 & E2): prefer lifting UP unless too close to top edge
                        if py_n > 0:
                            px_n, py_n = -px_n, -py_n
                        if cy < 48.0:
                            px_n, py_n = -px_n, -py_n
                    else:
                        # Vertical pair: prefer fanning toward interior horizontally
                        if (cx > rw * 0.5 and px_n > 0) or (cx <= rw * 0.5 and px_n < 0):
                            px_n, py_n = -px_n, -py_n
                    # If very close to right/left edge, bias V-fan centroid inward so badges don't squish back onto dots
                    bias_x = 0.0
                    if cx > rw - 68.0:
                        bias_x = -(cx - (rw - 68.0)) * 0.65
                    elif cx < 68.0:
                        bias_x = (68.0 - cx) * 0.65
                    spread = max(hw[i] + hw[j] + 8.0, dist + 22.0) * 0.5
                    lift = max(hh[i], hh[j], hw[i] * abs(px_n), hw[j] * abs(px_n)) + 16.0
                    dx[i] = cx + bias_x - ux * spread + px_n * lift
                    dy[i] = cy - uy * spread + py_n * lift
                    dx[j] = cx + bias_x + ux * spread + px_n * lift
                    dy[j] = cy + uy * spread + py_n * lift
            else:
                # 3+ pin cluster: fan around an open arc facing away from the closest map border
                m_l, m_r, m_t, m_b = cx, rw - cx, cy, rh - cy
                inward_x = (1.0 if m_l < 75.0 else 0.0) - (1.0 if m_r < 75.0 else 0.0)
                inward_y = (1.0 if m_t < 70.0 else 0.0) - (1.0 if m_b < 70.0 else 0.0)
                if inward_x == 0.0 and inward_y == 0.0:
                    # Interior cluster: full 360° sorted by anchor angle around centroid
                    base_ang = -math.pi * 0.5
                    span = math.pi * 2.0 * (len(grp) - 1) / len(grp)
                else:
                    base_ang = math.atan2(inward_y, inward_x)
                    span = math.pi * (0.85 if (inward_x != 0.0 and inward_y != 0.0) else 1.25)
                # Sort by relative angle to base_ang so leader lines never cross
                def _rel_ang(idx_g: int) -> float:
                    vx_g, vy_g = ax[idx_g] - cx, ay[idx_g] - cy
                    if abs(vx_g) < 0.5 and abs(vy_g) < 0.5:
                        return float(idx_g) * 0.01
                    a = math.atan2(vy_g, vx_g) - base_ang
                    while a <= -math.pi: a += 2.0 * math.pi
                    while a > math.pi: a -= 2.0 * math.pi
                    return a
                grp_s = sorted(grp, key=_rel_ang)
                rad = max(32.0, len(grp_s) * 10.5)
                for k_idx, gi in enumerate(grp_s):
                    t = (k_idx / max(1, len(grp_s) - 1)) - 0.5
                    ang = base_ang + t * span
                    dx[gi] = cx + math.cos(ang) * rad
                    dy[gi] = cy + math.sin(ang) * rad

        def _seg_cross(x1: float, y1: float, x2: float, y2: float, x3: float, y3: float, x4: float, y4: float) -> bool:
            def _ccw(ax0, ay0, bx0, by0, cx0, cy0):
                return (cy0 - ay0) * (bx0 - ax0) - (by0 - ay0) * (cx0 - ax0)
            d1 = _ccw(x1, y1, x2, y2, x3, y3)
            d2 = _ccw(x1, y1, x2, y2, x4, y4)
            d3 = _ccw(x3, y3, x4, y4, x1, y1)
            d4 = _ccw(x3, y3, x4, y4, x2, y2)
            return (d1 * d2 < -1e-3) and (d3 * d4 < -1e-3)

        def _relax(steps: int, do_pull: bool) -> None:
            DOT_CLEAR = 10.5
            for it_step in range(steps):
                moved = False
                # (a) Pin-vs-Pin bounding-box separation
                for i in range(n):
                    for j in range(i + 1, n):
                        ox = (hw[i] + hw[j]) - abs(dx[i] - dx[j])
                        oy = (hh[i] + hh[j]) - abs(dy[i] - dy[j])
                        if ox > 0.0 and oy > 0.0:
                            moved = True
                            sx = -1.0 if dx[i] < dx[j] else 1.0
                            sy = -1.0 if dy[i] < dy[j] else 1.0
                            if abs(dx[i] - dx[j]) < 0.01:
                                sx = -1.0 if (i % 2 == 0) else 1.0
                            if abs(dy[i] - dy[j]) < 0.01:
                                sy = -1.0 if (i % 2 == 0) else 1.0
                            if ox < oy:
                                push = ox * 0.54
                                dx[i] += sx * push
                                dx[j] -= sx * push
                            else:
                                push = oy * 0.54
                                dy[i] += sy * push
                                dy[j] -= sy * push
                # (b) Pin-vs-Anchor-Dot clearance (prevent ANY badge from covering/touching a circular anchor dot!)
                displaced = [k for k in range(n) if (k in in_cluster) or math.hypot(dx[k] - ax[k], dy[k] - ay[k]) > 4.5]
                for i in range(n):
                    for k in displaced:
                        if i != k and i not in in_cluster and math.hypot(dx[i] - ax[i], dy[i] - ay[i]) <= 1.0:
                            continue
                        ox = (hw[i] - 1.5 + DOT_CLEAR) - abs(dx[i] - ax[k])
                        oy = (hh[i] - 1.5 + DOT_CLEAR) - abs(dy[i] - ay[k])
                        if ox > 0.0 and oy > 0.0:
                            moved = True
                            vx_d, vy_d = dx[i] - ax[k], dy[i] - ay[k]
                            d_d = math.hypot(vx_d, vy_d)
                            if d_d < 0.5:
                                vx_d = 1.0 if ax[k] < rw * 0.5 else -1.0
                                vy_d = -1.0 if ay[k] > rh * 0.35 else 1.0
                                d_d = math.hypot(vx_d, vy_d)
                            push_d = min(ox, oy) * 0.65 + 1.2
                            dx[i] += (vx_d / d_d) * push_d
                            dy[i] += (vy_d / d_d) * push_d
                # (c) Mild spring pull toward true anchor so pins stay nearby without collapsing onto dots
                if do_pull and it_step < 55:
                    for i in range(n):
                        dx[i] += (ax[i] - dx[i]) * 0.025
                        dy[i] += (ay[i] - dy[i]) * 0.025
                # (d) Clamp cleanly inside viewport bounds
                for i in range(n):
                    mx = min(rw * 0.25, hw[i] + 3.0)
                    my = min(rh * 0.25, hh[i] + 3.0)
                    dx[i] = max(mx, min(rw - mx, dx[i]))
                    dy[i] = max(my, min(rh - my, dy[i]))
                if not moved and it_step > 18:
                    break

        _relax(120, do_pull=True)

        # (e) 2-Opt Euclidean uncrossing & leader-length minimization:
        #     Guarantees zero crossing leader lines AND prevents any leader from cutting across a neighbor's dot!
        swapped = False
        for _ in range(8):
            found_imp = False
            for i in range(n):
                li = math.hypot(dx[i] - ax[i], dy[i] - ay[i])
                if li < 5.0:
                    continue
                is_wi = (pins[i].get('k') == 'warp')
                for j in range(i + 1, n):
                    lj = math.hypot(dx[j] - ax[j], dy[j] - ay[j])
                    if lj < 5.0 or (pins[j].get('k') == 'warp') != is_wi:
                        continue
                    crosses = _seg_cross(ax[i], ay[i], dx[i], dy[i], ax[j], ay[j], dx[j], dy[j])
                    alt_len = math.hypot(dx[j] - ax[i], dy[j] - ay[i]) + math.hypot(dx[i] - ax[j], dy[i] - ay[j])
                    if crosses or (alt_len + 2.0 < li + lj):
                        dx[i], dx[j] = dx[j], dx[i]
                        dy[i], dy[j] = dy[j], dy[i]
                        li = math.hypot(dx[i] - ax[i], dy[i] - ay[i])
                        found_imp = True
                        swapped = True
            if not found_imp:
                break
        if swapped:
            _relax(55, do_pull=False)

        for i, p in enumerate(pins):
            dist_px = math.hypot(dx[i] - ax[i], dy[i] - ay[i])
            p['ax'] = round(ax_pct[i], 2)
            p['ay'] = round(ay_pct[i], 2)
            if dist_px < 5.0:
                p['x'] = round(ax_pct[i], 2)
                p['y'] = round(ay_pct[i], 2)
                p['ld'] = 0
            else:
                p['x'] = round(dx[i] / rw * 100.0, 2)
                p['y'] = round(dy[i] / rh * 100.0, 2)
                p['ld'] = 1
        mm['pins'] = pins

    def _crop_png_file(src_path: Path, dst_path: Path, x0_pct: float, y0_pct: float, x1_pct: float, y1_pct: float, scale_up: int = 1) -> tuple[int, int]:
        """Pure-Python exact PNG decoder + pixel cropper (supports all 5 PNG scanline filters, RGB/RGBA)."""
        raw = src_path.read_bytes()
        assert raw[:8] == b'\x89PNG\r\n\x1a\n'
        pos = 8
        w = h = ct = 0
        idat_chunks = []
        while pos + 8 <= len(raw):
            clen, ctype = struct.unpack_from('>I4s', raw, pos)
            cdata = raw[pos + 8:pos + 8 + clen]
            pos += 12 + clen
            if ctype == b'IHDR':
                w, h, _bd, ct = struct.unpack_from('>IIBB', cdata, 0)
            elif ctype == b'IDAT':
                idat_chunks.append(cdata)
            elif ctype == b'IEND':
                break
        bpp = 4 if ct == 6 else 3
        stride = w * bpp
        decomp = zlib.decompress(b''.join(idat_chunks))
        rows = []
        prev = bytearray(stride)
        for ry in range(h):
            ft = decomp[ry * (stride + 1)]
            cur = bytearray(decomp[ry * (stride + 1) + 1:(ry + 1) * (stride + 1)])
            if ft == 1:
                for i in range(bpp, stride):
                    cur[i] = (cur[i] + cur[i - bpp]) & 0xFF
            elif ft == 2:
                for i in range(stride):
                    cur[i] = (cur[i] + prev[i]) & 0xFF
            elif ft == 3:
                for i in range(stride):
                    a = cur[i - bpp] if i >= bpp else 0
                    cur[i] = (cur[i] + ((a + prev[i]) >> 1)) & 0xFF
            elif ft == 4:
                for i in range(stride):
                    a = cur[i - bpp] if i >= bpp else 0
                    b = prev[i]
                    c = prev[i - bpp] if i >= bpp else 0
                    p = a + b - c
                    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                    pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                    cur[i] = (cur[i] + pr) & 0xFF
            rows.append(cur)
            prev = cur
        px0 = max(0, min(w - 1, int(round(w * x0_pct / 100.0))))
        px1 = max(px0 + 1, min(w, int(round(w * x1_pct / 100.0))))
        py0 = max(0, min(h - 1, int(round(h * y0_pct / 100.0))))
        py1 = max(py0 + 1, min(h, int(round(h * y1_pct / 100.0))))
        cw, ch = px1 - px0, py1 - py0
        ow, oh = cw * scale_up, ch * scale_up
        out = bytearray(ow * oh * 4)
        for y in range(ch):
            src_row = rows[py0 + y]
            for x in range(cw):
                si = (px0 + x) * bpp
                r, g, b_v = src_row[si], src_row[si + 1], src_row[si + 2]
                a = src_row[si + 3] if bpp == 4 else 255
                for dy in range(scale_up):
                    oy = y * scale_up + dy
                    for dx in range(scale_up):
                        ox = x * scale_up + dx
                        di = (oy * ow + ox) * 4
                        out[di:di + 4] = bytes((r, g, b_v, a))
        dst_path.write_bytes(png_bytes(ow, oh, bytes(out)))
        return ow, oh

    def _remap_split_pins(src_pins: list[dict], x0: float, y0: float, x1: float, y1: float, keep_fn, transform_fn=None) -> list[dict]:
        out_p = []
        for p in src_pins:
            if not keep_fn(p):
                continue
            np = dict(p)
            if transform_fn:
                np = transform_fn(np)
                if not np:
                    continue
            nx = (float(np['x']) - x0) / (x1 - x0) * 100.0
            ny = (float(np['y']) - y0) / (y1 - y0) * 100.0
            np['x'] = round(max(2.0, min(98.0, nx)), 2)
            np['y'] = round(max(2.5, min(97.5, ny)), 2)
            if 'ax' in np and 'ay' in np:
                nax = (float(np['ax']) - x0) / (x1 - x0) * 100.0
                nay = (float(np['ay']) - y0) / (y1 - y0) * 100.0
                np['ax'] = round(max(1.0, min(99.0, nax)), 2)
                np['ay'] = round(max(1.0, min(99.0, nay)), 2)
            if 'w' in np and isinstance(np['w'], (int, float)):
                np['w'] = round(min(70.0, float(np['w']) * 100.0 / (x1 - x0)), 2)
            if 'h' in np and isinstance(np['h'], (int, float)):
                np['h'] = round(min(70.0, float(np['h']) * 100.0 / (y1 - y0)), 2)
            out_p.append(np)
        # Re-number pin codes cleanly for this split section
        cnts: dict[str, int] = defaultdict(int)
        for np in out_p:
            k = np.get('k', '')
            if k == 'item':
                cnts['i'] += 1; np['c'] = str(cnts['i'])
            elif k == 'hidden':
                cnts['h'] += 1; np['c'] = f'H{cnts["h"]}'
            elif k == 'trainer':
                cnts['t'] += 1; np['c'] = f'T{cnts["t"]}'
            elif k == 'event':
                cnts['e'] += 1; np['c'] = f'E{cnts["e"]}'
            elif k in ('static', 'gift'):
                cnts['s'] += 1; np['c'] = f'★{cnts["s"]}'
            elif k == 'postgame':
                cnts['pg'] += 1; np['c'] = f'🔒{cnts["pg"]}'
            elif k == 'later':
                hm = np.get('hm', 'Surf')
                ic = '💧' if 'Waterfall' in hm else ('🌊' if 'Surf' in hm else ('💪' if 'Strength' in hm else '✂'))
                ok = np.get('ok', 'item')
                lk = f'l_{ic}_{ok}'
                cnts[lk] += 1
                np['c'] = f'{ic}H{cnts[lk]}' if ok == 'hidden' else f'{ic}{cnts[lk]}'
        return out_p

    # Relocate zones whose chapter in maps_manifest differs from walkthrough chronology.
    # Pledge Grove: Early Forest wilds belong in Ch. 1 (after training at Alder’s house); Keldeo/Zacian/Rusted Sword
    # are tagged postgame by _declutter_map_pins and surface on the Ch. 10 return atlas.
    _MAP_CHAPTER_RELOCATE = {
        614: 'ch-1',
    }

    if MAPS_MANIFEST.exists():
        raw_manifest = json.loads(MAPS_MANIFEST.read_text(encoding='utf-8'))
        expanded_manifest: list[dict] = []
        extra_inserts: list[tuple[str, int, dict]] = []  # (target_ch, position_idx_hint, mm_dict)

        for mm in raw_manifest:
            zid_raw = int(mm['zid'])
            if mm.get('interior'):
                interior_manifest.append(mm)
                continue
            if zid_raw in _MAP_CHAPTER_RELOCATE:
                mm['ch'] = _MAP_CHAPTER_RELOCATE[zid_raw]
            if zid_raw == 614:
                # Early-chapter framing (postgame Keldeo hunt moves to the Ch. 10 return atlas).
                mm['subtitle'] = 'After training at Alder’s house · Wild Grass & Seasonal Pond'
                mm['enc_title'] = 'Pledge Grove (Early Forest)'

            # Split Multi-Part Gated Routes into Literally Cropped Maps, Pins, Trainers & Encounters!
            if zid_raw == 326 and (MAPS_DIR / mm['file']).exists():
                src_p = MAPS_DIR / mm['file']
                src_pins = mm.get('pins', [])
                # Part 1: Route 4 — South (Ch. 3, Before Burgh / Crustle Roadblock)
                sx0, sy0, sx1, sy1 = 0.0, 79.0, 100.0, 100.0
                sw, sh = _crop_png_file(src_p, MAPS_DIR / 'z_32601.png', sx0, sy0, sx1, sy1, scale_up=1)
                def _r4s_xform(np):
                    if np.get('k') == 'event' and 'Colress' in np.get('l', ''):
                        np['l'] = 'Crustle Roadblock (Route 4 North Unlocks in Ch. 4)'
                        np['s'] = 'Sleeping Crustle block the northern highway! Defeat Burgh in Castelia Gym, then meet Colress here in Chapter 4 to wake them.'
                    return np
                s_pins = _remap_split_pins(src_pins, sx0, sy0, sx1, sy1, lambda p: float(p['y']) >= 82.0, _r4s_xform)
                s_pins.append({'k': 'warp', 'c': '→', 'x': 77.3, 'y': 6.0, 'l': '→ Route 4 — North (Ch. 4)', 'tz': 326})
                extra_inserts.append(('ch-3', 99, {
                    'ch': 'ch-3', 'zid': 32601, 'orig_zid': 326,
                    'title': 'Route 4 — South (Before Crustle Roadblock)',
                    'subtitle': 'Pre-Burgh Desert Beach · 4 Lv 19 Trainers & Mystic Water (North Highway Unlocks in Ch. 4)',
                    'enc_id': 104, 'enc_methods': ['grass'], 'enc_title': 'Route 4 — South Sand Grass (Pre-Burgh)',
                    'region': 'Unova', 'file': 'z_32601.png', 'w': sw, 'h': sh, 'pins': s_pins,
                    'split_note': '🚧 <b>Part 1 of 2 (Pre-Burgh):</b> You can explore South Route 4 immediately from Castelia City’s North Gate to battle 4 Lv 19 Trainers, catch early Ground/Dark/Fire counters, and grab <b>Mystic Water</b>. Sleeping Crustle block the road north at <code>E1</code> until you win Burgh’s Insect Badge and return to meet Colress in <a href="#zone-326" style="color:#fde68a;font-weight:800">Chapter 4 (Route 4 — North) →</a>.',
                }))
                # Part 2: Route 4 — North (Ch. 4, Past Crustle Roadblock via Colress)
                nx0, ny0, nx1, ny1 = 0.0, 0.0, 100.0, 87.0
                nw, nh = _crop_png_file(src_p, MAPS_DIR / 'z_326_n.png', nx0, ny0, nx1, ny1, scale_up=1)
                n_pins = _remap_split_pins(src_pins, nx0, ny0, nx1, ny1, lambda p: float(p['y']) <= 85.0)
                # The matrix seam crosses the road well before the visible trail
                # leaves the cropped map. Put the shortcut on the west path mouth.
                for pin in n_pins:
                    if pin['k'] == 'warp' and pin.get('tz') == 157:
                        pin.pop('tz')
                        pin.update(x=3.0, y=100 * 96 / nh, l='← Desert Resort Gate', iz=159)
                n_pins.append({'k': 'warp', 'c': '→', 'x': 77.3, 'y': 96.5, 'l': '→ Route 4 — South (Ch. 3)', 'tz': 32601})
                mm_n = dict(mm)
                mm_n.update({
                    'title': 'Route 4 — North (Past Crustle Roadblock)',
                    'subtitle': 'Colress Awakening Battle · Mandibuzz · Pyroarite & Road to Desert Resort / Nimbasa',
                    'file': 'z_326_n.png', 'w': nw, 'h': nh, 'pins': n_pins,
                    'enc_title': 'Route 4 — North & Desert Road',
                    'split_note': '⚡ <b>Part 2 of 2 (Post-Burgh):</b> After earning the Insect Badge, meet Colress at <code>E1</code> to awaken the sleeping Crustle and unlock the entire northern boulevard, Desert Resort, and Join Avenue! Looking for the southern Castelia Gate beach? See <a href="#zone-32601" style="color:#fde68a;font-weight:800">Chapter 3 (Route 4 — South) →</a>.',
                })
                expanded_manifest.append(mm_n)
                continue

            if zid_raw == 446 and (MAPS_DIR / mm['file']).exists():
                src_p = MAPS_DIR / mm['file']
                src_pins = mm.get('pins', [])
                # Part 1: Route 20 — West (Ch. 1, Floccesy Town -> Floccesy Ranch, Pre-Cheren)
                wx0, wy0, wx1, wy1 = 0.0, 0.0, 54.0, 48.0
                ww, wh = _crop_png_file(src_p, MAPS_DIR / 'z_446_w.png', wx0, wy0, wx1, wy1, scale_up=1)
                def _r20w_keep(p):
                    if float(p['x']) > 51.0 or float(p['y']) > 46.0:
                        return False
                    if p.get('k') == 'event' and ('Team Plasma' in p.get('l', '') or 'Hiker Jerome' in p.get('l', '')):
                        return False
                    if p.get('k') == 'later':
                        return False
                    return True
                def _r20w_xform(np):
                    if np.get('k') == 'event' and 'without a single' in np.get('s', '').lower():
                        np['l'] = 'Hiker Jerome Roadblock (Route 20 East Unlocks in Ch. 2)'
                        np['s'] = 'Refuses passage east until you win Cheren’s Basic Badge in Aspertia City Gym!'
                    return np
                w_pins = _remap_split_pins(src_pins, wx0, wy0, wx1, wy1, _r20w_keep, _r20w_xform)
                w_pins.append({'k': 'warp', 'c': '→', 'x': 94.0, 'y': 27.0, 'l': '→ Route 20 — East (Ch. 2)', 'tz': 44602})
                mm_w = dict(mm)
                mm_w.update({
                    'title': 'Route 20 — West (Floccesy Town to Floccesy Ranch)',
                    'subtitle': 'Pre-Cheren Tall Grass & Lv 4–6 Trainers (East Bridge Unlocks After Basic Badge)',
                    'file': 'z_446_w.png', 'w': ww, 'h': wh, 'pins': w_pins,
                    'enc_methods': ['grass', 'shimmering_grass'], 'enc_title': 'Route 20 — West Tall Grass (Pre-Cheren)',
                    'split_note': '🚧 <b>Part 1 of 3 (Pre-Cheren):</b> Explorable before your first Gym Badge—cross the west bridge north to Floccesy Ranch! Hiker Jerome blocks the eastern staircase at <code>E1</code> until you win Cheren’s Basic Badge (<a href="#zone-44602" style="color:#fde68a;font-weight:800">Ch. 2: Route 20 — East →</a>). The southern riverbank opens with Surf in <a href="#zone-44603" style="color:#fde68a;font-weight:800">Ch. 6 →</a>.',
                })
                expanded_manifest.append(mm_w)

                # Part 2: Route 20 — East (Ch. 2, Past Hiker Jerome to Virbank City)
                ex0, ey0, ex1, ey1 = 42.0, 0.0, 100.0, 56.0
                ew, eh = _crop_png_file(src_p, MAPS_DIR / 'z_44602.png', ex0, ey0, ex1, ey1, scale_up=1)
                def _r20e_keep(p):
                    if float(p['x']) < 43.0 or float(p['y']) > 46.0:
                        return False
                    if p.get('k') == 'later':
                        return False
                    if p.get('l') in ('3× Oran Berry', 'Wise Glasses', 'Lass Isabel', 'Youngster Petey'):
                        return False
                    if p.get('k') == 'event' and 'without a single' in p.get('s', '').lower():
                        return False
                    return True
                e_pins = _remap_split_pins(src_pins, ex0, ey0, ex1, ey1, _r20e_keep)
                e_pins.append({'k': 'warp', 'c': '→', 'x': 6.0, 'y': 23.0, 'l': '→ Route 20 — West (Ch. 1)', 'tz': 446})
                extra_inserts.append(('ch-2', 0, {
                    'ch': 'ch-2', 'zid': 44602, 'orig_zid': 446,
                    'title': 'Route 20 — East (Past Hiker Jerome to Virbank City)',
                    'subtitle': 'Opens After Basic Badge · Dark Grass Tutorial, Muscle Band & Virbank Road',
                    'enc_id': 129, 'enc_methods': ['dark_grass', 'shimmering_grass'], 'enc_title': 'Route 20 — East Dark Grass (Post-Cheren)',
                    'region': 'Unova', 'file': 'z_44602.png', 'w': ew, 'h': eh, 'pins': e_pins,
                    'split_note': '⚡ <b>Part 2 of 3 (Post-Cheren):</b> With the Basic Badge in hand, defeat Hiker Jerome at the eastern stairs to reach Cheren’s Dark Grass tutorial (<code>Pecha Berry</code>), grab <b>Muscle Band</b>, battle 4 Lv 15–16 Trainers, and cross east into Virbank City! (You also chase a Team Plasma Grunt back here after beating Roxie!)',
                }))

                # Part 3: Route 20 — South Riverbank & Cave of Being (Ch. 6, Requires HM03 Surf)
                rx0, ry0, rx1, ry1 = 0.0, 42.0, 100.0, 100.0
                rw, rh = _crop_png_file(src_p, MAPS_DIR / 'z_44603.png', rx0, ry0, rx1, ry1, scale_up=1)
                def _r20s_keep(p):
                    if float(p['y']) < 44.0:
                        return False
                    if p.get('k') == 'event' and 'Team Plasma' in p.get('l', ''):
                        return False
                    return True
                def _r20s_xform(np):
                    # In Ch. 6 you have Surf! Upgrade Surf-only items to claimable item/hidden pins (keep Waterfall gated!)
                    if np.get('k') == 'later' and 'Waterfall' not in np.get('hm', ''):
                        ok = np.get('ok', 'item')
                        hm = np.get('hm', 'Surf')
                        np['k'] = 'hidden' if ok == 'hidden' else 'item'
                        np['s'] = 'Autumn only (use SELECT → Season)' if 'Autumn' in hm else 'Reached via Surf'
                        np.pop('hm', None); np.pop('hc', None); np.pop('ok', None)
                    return np
                r_pins = _remap_split_pins(src_pins, rx0, ry0, rx1, ry1, _r20s_keep, _r20s_xform)
                r_pins.append({'k': 'warp', 'c': '→', 'x': 27.0, 'y': 7.0, 'l': '→ Route 20 — West Bridge (Ch. 1)', 'tz': 446})
                extra_inserts.append(('ch-6', 1, {
                    'ch': 'ch-6', 'zid': 44603, 'orig_zid': 446,
                    'title': 'Route 20 — South Riverbank & Cave of Being (Surf Detour)',
                    'subtitle': 'Unlocks w/ HM03 Surf · 4 Lv 38 Pokémon Rangers, Blastoisinite & Autumn Leaf Pickups',
                    'enc_id': 129, 'enc_methods': ['surf', 'rippling_surf', 'super_rod', 'rippling_rod'], 'enc_title': 'Route 20 — South Riverbank Waters (Surf & Rod)',
                    'region': 'Unova', 'file': 'z_44603.png', 'w': rw, 'h': rh, 'pins': r_pins,
                    'split_note': '🌊 <b>Part 3 of 3 (Surf Unlocked in Ch. 6):</b> Once Cheren gifts you <b>HM03 Surf</b> on Route 6, Fly back to Floccesy Town and Surf down Route 20’s river to claim <b>Blastoisinite</b>, battle 4 Lv 38 Pokémon Rangers, switch to Autumn (<code>SELECT → Season</code>) for Rare Candy / Max Revive / Sticky Barb, and visit the Cave of Being!',
                }))
                continue

            if zid_raw == 374 and (MAPS_DIR / mm['file']).exists():
                src_p = MAPS_DIR / mm['file']
                src_pins = mm.get('pins', [])
                # Part 1: Route 14 — Lower Bridges & Trails (Ch. 7, Undella -> Opelucid)
                lx0, ly0, lx1, ly1 = 34.0, 0.0, 100.0, 100.0
                lw, lh = _crop_png_file(src_p, MAPS_DIR / 'z_374_e.png', lx0, ly0, lx1, ly1, scale_up=1)
                def _r14l_keep(p):
                    if p.get('k') == 'later' and 'Waterfall' in p.get('hm', ''):
                        return False
                    if p.get('l') in ('Black Belt Jay', 'Static: Enamorus (Lv 66)', '→ Abundant Shrine'):
                        return False
                    return float(p['x']) >= 34.0
                l_pins = _remap_split_pins(src_pins, lx0, ly0, lx1, ly1, _r14l_keep)
                l_pins.append({'k': 'warp', 'c': '→', 'x': 6.0, 'y': 56.0, 'l': '→ Route 14 — Waterfall Plateau (Ch. 10)', 'tz': 37402})
                mm_l = dict(mm)
                mm_l.update({
                    'title': 'Route 14 — Lower Bridges & Trails',
                    'subtitle': 'Undella to Black City Gate · 7 Lv 41–42 Trainers (Upper Waterfall Plateau Unlocks in Ch. 10)',
                    'file': 'z_374_e.png', 'w': lw, 'h': lh, 'pins': l_pins,
                    'enc_title': 'Route 14 — Lower Trails & River',
                    'split_note': '🌊 <b>Part 1 of 2 (Ch. 7):</b> Explore the eastern bridges and coastal paths between Undella Town and Black City’s gate. The western waterfall cliffs (Lv 58 Black Belt Jay, <b>Hawluchanite</b>, <b>Enamorus</b> &amp; Abundant Shrine) require <b>HM05 Waterfall</b> and are covered in <a href="#zone-37402" style="color:#fde68a;font-weight:800">Chapter 10 (Route 14 — Waterfall Plateau) →</a>.',
                })
                expanded_manifest.append(mm_l)

                # Part 2: Route 14 — Upper Waterfall Plateau & Abundant Shrine Entrance (Ch. 10, Requires HM05 Waterfall)
                ux0, uy0, ux1, uy1 = 0.0, 26.0, 58.0, 92.0
                uw, uh = _crop_png_file(src_p, MAPS_DIR / 'z_37402.png', ux0, uy0, ux1, uy1, scale_up=1)
                def _r14u_keep(p):
                    if p.get('iz') == 375:  # Black Gate lies outside the lower map crop.
                        return True
                    if p.get('k') == 'later' and 'Waterfall' in p.get('hm', ''):
                        return True
                    if p.get('l') in ('Black Belt Jay', 'Static: Enamorus (Lv 66)', '→ Abundant Shrine'):
                        return True
                    return False
                def _r14u_xform(np):
                    if np.get('k') == 'later':
                        ok = np.get('ok', 'item')
                        np['k'] = 'hidden' if ok == 'hidden' else 'item'
                        np['s'] = 'Reached via HM05 Waterfall'
                        np.pop('hm', None); np.pop('hc', None); np.pop('ok', None)
                    return np
                u_pins = _remap_split_pins(src_pins, ux0, uy0, ux1, uy1, _r14u_keep, _r14u_xform)
                u_pins.append({'k': 'warp', 'c': '→', 'x': 94.0, 'y': 50.0, 'l': '→ Route 14 — Lower Bridges (Ch. 7)', 'tz': 374})
                extra_inserts.append(('ch-10', 13, {
                    'ch': 'ch-10', 'zid': 37402, 'orig_zid': 374,
                    'title': 'Route 14 — Upper Waterfall Plateau & Shrine Approach',
                    'subtitle': 'Requires HM05 Waterfall · Black Belt Jay (Lv 58), Hawluchanite & Enamorus (Lv 66)',
                    'enc_id': 122, 'enc_methods': ['dark_grass', 'shimmering_grass'], 'enc_title': 'Route 14 — Upper Plateau Dark Grass',
                    'region': 'Unova', 'file': 'z_37402.png', 'w': uw, 'h': uh, 'pins': u_pins,
                    'split_note': '💧 <b>Part 2 of 2 (HM05 Waterfall Unlocked):</b> Climb Route 14’s western waterfalls to battle Black Belt Jay (Lv 58), claim <b>Hawluchanite</b>, confront static <b>Enamorus (Lv 66)</b>, and step straight west into <b>Abundant Shrine</b> below!',
                }))
                continue

            # Split Super-Tall (ar <= 0.36) & Super-Wide (ar >= 3.0) Routes into 2 Crisp Readable Sections (Part 1 -> Part 2 in travel order)!
            _LONG_ROUTE_SPLITS: dict[int, tuple] = {
                # zid: (axis, first_side, split_pct, p1_label, p1_sub, p2_label, p2_sub)
                1036: ('v', 'N', 50.5, 'North', 'Violet Gate to Magnet Train Overpass', 'South', 'Fishing Piers, PokéCenter & Union Cave'),
                1168: ('v', 'N', 50.0, 'North', 'Blackthorn Exit & Upper Ledges', 'South', 'Lower Ledges & Dark Cave'),
                1179: ('v', 'S', 50.0, 'South', 'Tohjo Bridge & Healing House', 'North', 'Cliff Trail & Victory Road Gate'),
                1032: ('v', 'S', 50.0, 'South', 'Cherrygrove Trail & Berry House', 'North', 'Forked Trail & Mr. Pokémon’s House'),
                1039: ('v', 'S', 50.0, 'South', 'Ilex Forest Gate & Surf Cove', 'North', 'Day-Care & Goldenrod Approach'),
                1178: ('h', 'W', 50.0, 'West', 'New Bark Surf Landing & Tohjo Falls', 'East', 'Boardwalk, Whirlpools & Route 26 Bridge'),
                263:  ('h', 'W', 50.0, 'West Span', 'Route 16 Gate Approach', 'East Span', 'Route 15 Gate Approach'),
                1050: ('h', 'W', 50.0, 'West', 'Ecruteak Gate & Mt. Mortar West', 'East', 'Mt. Mortar East & Mahogany Trail'),
                253:  ('h', 'E', 50.0, 'East Span', 'Route 5 / Nimbasa Approach', 'West Span', 'Driftveil City Entry'),
                589:  ('h', 'W', 50.0, 'West', 'Ruins & Waterfall Basin', 'East', 'Cliff Bridge & League Ascent'),
            }
            if zid_raw in _LONG_ROUTE_SPLITS and (MAPS_DIR / mm['file']).exists():
                axis, first_side, sp_t, p1_lbl, p1_sub, p2_lbl, p2_sub = _LONG_ROUTE_SPLITS[zid_raw]
                src_p = MAPS_DIR / mm['file']
                src_pins = mm.get('pins', [])
                ov = 1.5
                p2_zid = zid_raw * 100 + 2
                base_title = mm['title']
                if axis == 'v':
                    box_n = (0.0, 0.0, 100.0, min(100.0, sp_t + ov))
                    box_s = (0.0, max(0.0, sp_t - ov), 100.0, 100.0)
                    keep_n = lambda p, _t=sp_t: float(p['y']) < _t
                    keep_s = lambda p, _t=sp_t: float(p['y']) >= _t
                    if first_side == 'N':
                        b1, k1, seam1 = box_n, keep_n, (50.0, 96.5)
                        b2, k2, seam2 = box_s, keep_s, (50.0, 3.5)
                    else:
                        b1, k1, seam1 = box_s, keep_s, (50.0, 3.5)
                        b2, k2, seam2 = box_n, keep_n, (50.0, 96.5)
                else:
                    box_w = (0.0, 0.0, min(100.0, sp_t + ov), 100.0)
                    box_e = (max(0.0, sp_t - ov), 0.0, 100.0, 100.0)
                    keep_w = lambda p, _t=sp_t: float(p['x']) < _t
                    keep_e = lambda p, _t=sp_t: float(p['x']) >= _t
                    if first_side == 'W':
                        b1, k1, seam1 = box_w, keep_w, (96.0, 50.0)
                        b2, k2, seam2 = box_e, keep_e, (4.0, 50.0)
                    else:
                        b1, k1, seam1 = box_e, keep_e, (4.0, 50.0)
                        b2, k2, seam2 = box_w, keep_w, (96.0, 50.0)

                f1 = f'z_{zid_raw}_p1.png'
                f2 = f'z_{zid_raw}_p2.png'
                w1, h1 = _crop_png_file(src_p, MAPS_DIR / f1, *b1, scale_up=1)
                w2, h2 = _crop_png_file(src_p, MAPS_DIR / f2, *b2, scale_up=1)
                pins1 = _remap_split_pins(src_pins, *b1, k1)
                pins2 = _remap_split_pins(src_pins, *b2, k2)
                pins1.append({'k': 'warp', 'c': '→', 'x': seam1[0], 'y': seam1[1], 'l': f'→ {p2_lbl}', 's': f'{base_title} — {p2_lbl}', 'tz': p2_zid})
                pins2.append({'k': 'warp', 'c': '→', 'x': seam2[0], 'y': seam2[1], 'l': f'→ {p1_lbl}', 's': f'{base_title} — {p1_lbl}', 'tz': zid_raw})

                mm1 = dict(mm)
                mm1.update({
                    'title': f'{base_title} — {p1_lbl}',
                    'subtitle': p1_sub,
                    'file': f1, 'w': w1, 'h': h1, 'pins': pins1,
                    'split_note': f'🗺 <b>Part 1 of 2 ({p1_lbl}):</b> <a href="#zone-{p2_zid}" style="color:#fde68a;font-weight:800">{base_title} — {p2_lbl} →</a>',
                })
                mm2 = dict(mm)
                mm2.update({
                    'zid': p2_zid, 'orig_zid': zid_raw,
                    'title': f'{base_title} — {p2_lbl}',
                    'subtitle': p2_sub,
                    'enc_id': -1,
                    'file': f2, 'w': w2, 'h': h2, 'pins': pins2,
                    'split_note': f'🗺 <b>Part 2 of 2 ({p2_lbl}):</b> <a href="#zone-{zid_raw}" style="color:#fde68a;font-weight:800">{base_title} — {p1_lbl} ↑</a>',
                })
                expanded_manifest.append(mm1)
                expanded_manifest.append(mm2)
                continue

            # Split Massive L-Shaped / Dense Routes (huge unreachable forest corners + 20-34 pins) into 2 Zoomed Halves!
            _L_ROUTE_SPLITS: dict[int, tuple] = {
                # zid: (b1, k1, seam1, p1_lbl, p1_sub, b2, k2, seam2, p2_lbl, p2_sub)
                475: (
                    (68.0, 0.0, 100.0, 100.0), lambda p: float(p.get('ax', p['x'])) >= 72.0, (12.0, 16.0),
                    'East River Canyon', 'Giant Chasm Exit North to Waterfall Bridge & Hidden Grotto',
                    (0.0, 0.0, 75.0, 46.0), lambda p: float(p.get('ax', p['x'])) < 72.0, (94.0, 42.0),
                    'North Highland Plateau', 'Strength Puzzles, Azelf Cavern & Victory Road Badge Gate',
                ),
                370: (
                    (22.0, 48.0, 100.0, 100.0), lambda p: (float(p.get('ay', p['y'])) >= 50.0 and float(p.get('ax', p['x'])) >= 25.0), (26.0, 6.0),
                    'South Coast & Coves', 'Undella Beach, Flute NPC, Coves & TM29 Psychic',
                    (0.0, 0.0, 56.0, 62.0), lambda p: not (float(p.get('ay', p['y'])) >= 50.0 and float(p.get('ax', p['x'])) >= 25.0), (66.0, 94.0),
                    'North Cliffs & Lacunosa Trail', 'Cobalion, 2 Hidden Grottos, Charizardite X/Y & Giant Chasm Path',
                ),
                331: (
                    (45.0, 0.0, 100.0, 100.0), lambda p: (float(p.get('ax', p['x'])) >= 70.0 or float(p.get('ay', p['y'])) >= 44.0), (14.0, 32.0),
                    'East River Bridges', 'Driftveil Entry North Past Wooden Bridges & Mistralton Cave',
                    (0.0, 0.0, 70.0, 46.0), lambda p: not (float(p.get('ax', p['x'])) >= 70.0 or float(p.get('ay', p['y'])) >= 44.0), (92.0, 76.0),
                    'North-West Trail & Lab', 'Season Research Lab, Sceptilite / Victreebelite & Chargestone Approach',
                ),
                337: (
                    (0.0, 0.0, 50.0, 100.0), lambda p: float(p.get('ax', p['x'])) <= 48.0, (92.0, 32.0),
                    'West Trail & Celestial Tower', 'Mistralton Entry North to Hidden Grotto, Absolite & Celestial Tower',
                    (36.0, 0.0, 100.0, 44.0), lambda p: float(p.get('ax', p['x'])) > 48.0, (8.0, 74.0),
                    'North-East Beams & Marsh', 'Elevated Beams, TM81 X-Scissor & Twist Mountain Approach',
                ),
                155: (
                    (50.0, 4.0, 100.0, 88.0), lambda p: float(p.get('ax', p['x'])) >= 53.0, (8.0, 48.0),
                    'East Highway & River', 'Outer Forest Entry, Highway Overpass, TM22 & Rumination Field',
                    (4.0, 6.0, 60.0, 96.0), lambda p: float(p.get('ax', p['x'])) < 53.0, (92.0, 46.0),
                    'West Woods & Moss Rock', 'Moss Rock, Hidden Grotto, TM86 Grass Knot & Static Zarude',
                ),
            }
            if zid_raw in _L_ROUTE_SPLITS and (MAPS_DIR / mm['file']).exists():
                b1, k1, seam1, p1_lbl, p1_sub, b2, k2, seam2, p2_lbl, p2_sub = _L_ROUTE_SPLITS[zid_raw]
                src_p = MAPS_DIR / mm['file']
                src_pins = mm.get('pins', [])
                p2_zid = zid_raw * 100 + 2
                base_title = mm['title']
                f1 = f'z_{zid_raw}_p1.png'
                f2 = f'z_{zid_raw}_p2.png'
                w1, h1 = _crop_png_file(src_p, MAPS_DIR / f1, *b1, scale_up=1)
                w2, h2 = _crop_png_file(src_p, MAPS_DIR / f2, *b2, scale_up=1)
                pins1 = _remap_split_pins(src_pins, *b1, k1)
                pins2 = _remap_split_pins(src_pins, *b2, k2)
                pins1.append({'k': 'warp', 'c': '→', 'x': seam1[0], 'y': seam1[1], 'l': f'→ {p2_lbl}', 's': f'{base_title} — {p2_lbl}', 'tz': p2_zid})
                pins2.append({'k': 'warp', 'c': '→', 'x': seam2[0], 'y': seam2[1], 'l': f'→ {p1_lbl}', 's': f'{base_title} — {p1_lbl}', 'tz': zid_raw})
                mm1 = dict(mm)
                mm1.update({
                    'title': f'{base_title} — {p1_lbl}',
                    'subtitle': p1_sub,
                    'file': f1, 'w': w1, 'h': h1, 'pins': pins1,
                    'split_note': f'🗺 <b>Part 1 of 2 ({p1_lbl}):</b> <a href="#zone-{p2_zid}" style="color:#fde68a;font-weight:800">{base_title} — {p2_lbl} →</a>',
                })
                mm2 = dict(mm)
                mm2.update({
                    'zid': p2_zid, 'orig_zid': zid_raw,
                    'title': f'{base_title} — {p2_lbl}',
                    'subtitle': p2_sub,
                    'enc_id': -1,
                    'file': f2, 'w': w2, 'h': h2, 'pins': pins2,
                    'split_note': f'🗺 <b>Part 2 of 2 ({p2_lbl}):</b> <a href="#zone-{zid_raw}" style="color:#fde68a;font-weight:800">{base_title} — {p1_lbl} ↑</a>',
                })
                expanded_manifest.append(mm1)
                expanded_manifest.append(mm2)
                continue

            expanded_manifest.append(mm)

        # Add clickable Ferry / Cargo Plane / Gate transit warps that aren't plain door-to-exterior warps in a/1/2/6
        for mm in expanded_manifest:
            _mz = int(mm['zid'])
            _mp = mm.get('pins', [])
            if _mz == 448:  # Virbank City: Ferry boat -> Castelia City + Gate links!
                for p in _mp:
                    if p.get('k') == 'warp' and 'Virbank Gate' in p.get('l', ''):
                        if float(p['x']) < 20.0:
                            p['l'] = '← Route 20 — East'
                            p['tz'] = 44602
                        else:
                            p['l'] = '↑ Pokéstar Studios'
                            p['tz'] = 566
                _mp.append({'k': 'warp', 'c': '→', 'x': 88.0, 'y': 68.0, 'l': '⛵ Castelia City (Ferry)', 's': 'Board Roxie’s dad’s boat after beating Roxie & Team Plasma to sail to Castelia City!', 'tz': 32})
            elif _mz == 107:  # Mistralton City: Cargo Plane -> Lentimas Town
                _mp.append({'k': 'warp', 'c': '→', 'x': 43.0, 'y': 40.0, 'l': '✈ Lentimas Town (Plane)', 's': 'Talk to Skyla & Prof. Juniper in the Cargo Terminal after Badge #6 to fly to Lentimas Town!', 'tz': 458})
            elif _mz == 1024:  # Olivine City: S.S. Aqua Harbor -> Unova Ferry
                _mp.append({'k': 'warp', 'c': '→', 'x': 39.5, 'y': 90.5, 'l': '⛵ Unova Ferry (Castelia)', 's': 'Return ferry to Unova (Castelia City Harbor)', 'tz': 32})
            elif _mz == 62:  # Nimbasa City: Join Avenue + Route 5 / Route 16 gate links
                for p in _mp:
                    if p.get('k') != 'warp':
                        continue
                    if 'Join Avenue' in p.get('l', ''):
                        p['tz'] = 490
                        p.pop('th', None)
                    elif 'Nimbasa Gate' in p.get('l', ''):
                        if float(p['x']) < 25.0:
                            p['l'] = '← Route 5 (Gate)'
                            p['tz'] = 329
                        else:
                            p['l'] = '→ Route 16 (Gate)'
                            p['tz'] = 383
            elif _mz == 427:  # Aspertia City -> Route 19 via Gate
                for p in _mp:
                    if p.get('k') == 'warp' and 'Aspertia Gate' in p.get('l', ''):
                        p['l'] = '↑ Route 19 (Gate)'
                        p['tz'] = 437
            elif _mz == 437:  # Route 19 -> Aspertia City via Gate
                for p in _mp:
                    if p.get('k') == 'warp' and 'Aspertia Gate' in p.get('l', ''):
                        p['l'] = '↓ Aspertia City (Gate)'
                        p['tz'] = 427
            elif _mz == 445:  # Floccesy Ranch -> Route 20 — West (seamless south bridge exit)
                if not any(p.get('k') == 'warp' and p.get('tz') == 446 for p in _mp):
                    _mp.append({'k': 'warp', 'c': '→', 'x': 71.3, 'y': 95.5, 'l': '↓ Route 20 — West', 'tz': 446})

        # Build final ordered maps_manifest & maps_by_ch with split parts placed in exact chronological slots!
        maps_manifest = []
        by_ch_tmp: dict[str, list[dict]] = defaultdict(list)
        for mm in expanded_manifest:
            by_ch_tmp[mm['ch']].append(mm)
        for tch, pos_hint, smm in extra_inserts:
            lst = by_ch_tmp[tch]
            if tch == 'ch-10':
                # Place Route 14 Waterfall Plateau right before Abundant Shrine (z376)!
                idx_sh = next((i for i, x in enumerate(lst) if int(x['zid']) == 376), len(lst))
                lst.insert(idx_sh, smm)
            elif pos_hint <= 0:
                lst.insert(0, smm)
            elif pos_hint < len(lst):
                lst.insert(pos_hint, smm)
            else:
                lst.append(smm)
        # Extract Chapter 10 Postgame-only pins out of Ch. 1-9 maps so early chapters stay 100% spoiler-free,
        # and build story-ordered Postgame Return Maps (reusing existing map images at 0 KB overhead!) for Ch. 10.
        pg_return_by_orig_zid: dict[int, dict] = {}
        _PG_RETURN_VISIT_ORDER: list[tuple[int, str, str]] = [
            (427, 'Wave 1 · Immediate Champion Return', 'Professor Oak spawns at Aspertia Lookout with Oak’s Letter (unlocks Flower Paradise / Shaymin)'),
            (329, 'Wave 1 · Immediate Champion Return', 'Postgame Rematch with Gym Leader Cheren (Lv 58) right outside Nimbasa/Driftveil'),
            (465, 'Wave 1 · Immediate Champion Return', 'Pokémon Ranger Kate spawns on the northeast boardwalk with the Mythical Manaphy Egg'),
            (412, 'Wave 1 · Immediate Champion Return', 'Hugh’s Postgame scene awards HM06 Dive (unlocks Abyssal Ruins / Kyogre) + Big Pearl'),
            (614, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Keldeo & Zacian (Lv 66) plus Rusted Sword in Pledge Grove (west of Floccesy)'),
            (158, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Ting-Lu (Lv 66) awakens in the desert sands'),
            (385, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Tapu Lele (Lv 66) appears deep inside Lostlorn Forest'),
            (504, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Hoopa (Lv 66) & Prison Bottle spawn in Relic Passage'),
            (195, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Zapdos (Lv 66) roosts on Chargestone Cave 1F'),
            (197, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Regieleki (Lv 66) sparks in Chargestone Cave B2F'),
            (458, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Chi-Yu (Lv 66) appears near Lentimas Town'),
            (461, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Moltres (Lv 66) perches on Reversal Mountain’s outer rim'),
            (255, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Calyrex (Lv 66) & Reins of Unity spawn at Village Bridge'),
            (475, 'Wave 2 · Lv 66 Unova Legendary Sweep', 'Static Azelf (Lv 66) awaits along Route 23'),
            (516, 'Wave 3 · Lv 66 Dimensional & Cosmic Climax', 'Static Palkia (Lv 66) & Postgame Plasma Frigate Colress Rematch (Lv 66)'),
            (232, 'Wave 3 · Lv 66 Dimensional & Cosmic Climax', 'Static Articuno (Lv 66), Solgaleo/Lunala (Lv 66) & Gift Poipole (Lv 40 after 5 Ultra Space runs)'),
        ]

        def _is_ch10_pg_pin(ch_str: str, pin_d: dict) -> bool:
            if not ch_str.startswith('ch-'):
                return False
            cnum = int(ch_str.split('-')[1]) if ch_str.split('-')[1].isdigit() else 99
            if cnum > 9 or pin_d.get('k') != 'postgame':
                return False
            ul = str(pin_d.get('unlock', '')).lower()
            return ('chapter 10' in ul) or ('postgame' in ul)

        def _promote_pg_pin(pin_d: dict, counters: dict[str, int]) -> dict:
            np = dict(pin_d)
            lbl_l = str(np.get('l', '')).lower()
            ul_raw = str(np.get('unlock', '')).strip()
            ul_clean = re.sub(r'^Chapter 10\s*·\s*Postgame\s*\(([^)]+)\)\s*$', r'\1', ul_raw).strip()
            if ul_clean.lower() in ('unova champion', 'chapter 10 · postgame', ''):
                ul_clean = 'Unlocked in Chapter 10 (Unova Champion)'
            np['s'] = ul_clean
            np.pop('unlock', None)
            if lbl_l.startswith('static:') or lbl_l.startswith('gift:'):
                np['k'] = 'gift' if lbl_l.startswith('gift:') else 'static'
                counters['sp'] += 1
                np['c'] = f'★{counters["sp"]}'
            elif 'battle:' in lbl_l:
                np['k'] = 'event'
                counters['ev'] += 1
                np['c'] = f'E{counters["ev"]}'
            else:
                np['k'] = 'item'
                counters['it'] += 1
                np['c'] = str(counters['it'])
            return np

        for ch_k, lst in by_ch_tmp.items():
            for mm in lst:
                _declutter_map_pins(mm)
                # Extract Chapter 10 postgame-only pins AFTER decluttering tags them, keeping Ch. 1-9 maps 100% spoiler-free!
                _extracted_pg = [dict(p) for p in mm.get('pins', []) if _is_ch10_pg_pin(ch_k, p)]
                if _extracted_pg:
                    mm['pins'] = [p for p in mm.get('pins', []) if not _is_ch10_pg_pin(ch_k, p)]
                    orig_z = int(mm.get('orig_zid') or mm['zid'])
                    if orig_z not in pg_return_by_orig_zid:
                        # Deduplicate identical battle trigger tiles (e.g. Seaside Cave B1F Colress)
                        seen_lbls: set[str] = set()
                        dedup_pg: list[dict] = []
                        ctrs = {'sp': 0, 'ev': 0, 'it': 0}
                        for ep in _extracted_pg:
                            lk_d = str(ep.get('l', '')).strip().lower()
                            if lk_d in seen_lbls and 'battle:' in lk_d:
                                continue
                            seen_lbls.add(lk_d)
                            dedup_pg.append(_promote_pg_pin(ep, ctrs))
                        # Keep orientation warps on the return map
                        wp_copies = [dict(p) for p in mm.get('pins', []) if p.get('k') == 'warp']
                        pg_mm = {
                            'zid': 90000 + orig_z,
                            'orig_zid': orig_z,
                            'img_zid': orig_z,
                            'ch': 'ch-10',
                            'title': mm['title'],
                            'subtitle': f'Postgame Return Visit (Originally {ch_k.upper().replace("CH-", "Ch. ")})',
                            'file': mm['file'],
                            'w': mm['w'],
                            'h': mm['h'],
                            'enc_id': -1,
                            'pins': dedup_pg + wp_copies,
                            'is_pg_return': True,
                        }
                        _declutter_map_pins(pg_mm)
                        pg_return_by_orig_zid[orig_z] = pg_mm
                if int(mm['zid']) == 495 and mm.get('variants'):
                    # Castelia Sewers: in the default Autumn/Winter (Drained) variant, the lower canals are dry
                    # and all 9 canal pickups are reachable on foot without Surf; in Spring/Summer (Flooded),
                    # those exact 9 lower-canal pickups require Surf! Keep 1:1 pin indices so tracker keys stay synced.
                    next_it_n = sum(1 for p in mm.get('pins', []) if p.get('k') == 'item') + 1
                    next_hi_n = sum(1 for p in mm.get('pins', []) if p.get('k') == 'hidden') + 1
                    drained_pins: list[dict] = []
                    flooded_pins: list[dict] = []
                    for p in mm.get('pins', []):
                        if p.get('k') == 'later' and 'Autumn/Winter' in str(p.get('hm', '')):
                            pf = dict(p)
                            pf['hm'] = 'Surf'
                            pf['hc'] = 'Ch. 6 (Route 6) — or switch to Autumn/Winter (SELECT)'
                            flooded_pins.append(pf)
                            pd = dict(p)
                            pd.pop('hm', None)
                            pd.pop('hc', None)
                            orig_k = pd.pop('ok', 'item')
                            if orig_k == 'hidden':
                                pd['k'] = 'hidden'
                                pd['c'] = f'H{next_hi_n}'
                                pd['s'] = 'Dowsing Machine · Lower Canal (on foot in Autumn/Winter; Surf in Spring/Summer)'
                                next_hi_n += 1
                            else:
                                pd['k'] = 'item'
                                pd['c'] = str(next_it_n)
                                pd['s'] = 'Lower Canal (on foot in Autumn/Winter; Surf in Spring/Summer)'
                                next_it_n += 1
                            drained_pins.append(pd)
                        else:
                            drained_pins.append(dict(p))
                            flooded_pins.append(dict(p))
                    mm['pins'] = drained_pins
                    mm['var_pins'] = {'495': drained_pins, '495_v1': flooded_pins}
                p = MAPS_DIR / mm['file']
                if p.exists():
                    maps_manifest.append(mm)
                    maps_by_ch[mm['ch']].append(mm)
                    map_img_b64[str(mm['zid'])] = str(p)
                    for v in mm.get('variants', []):
                        vk = str(v['k'])
                        vp = MAPS_DIR / v['file']
                        if vk not in map_img_b64 and vp.exists():
                            map_img_b64[vk] = str(vp)
                    for pin in mm.get('pins', []):
                        if pin.get('it'):
                            get_item_icon(pin['it'])
                        for _bl, bit in pin.get('its', []):
                            if bit:
                                get_item_icon(bit)

        # Register story-ordered Chapter 10 Postgame Return Maps (zero duplicate image encoding!)
        pg_return_maps_ordered: list[dict] = []
        _seen_pg_z: set[int] = set()
        for _pz, _pwave, _psub in _PG_RETURN_VISIT_ORDER:
            if _pz in pg_return_by_orig_zid:
                _pmm = pg_return_by_orig_zid[_pz]
                _pmm['pg_wave'] = _pwave
                _pmm['subtitle'] = _psub
                pg_return_maps_ordered.append(_pmm)
                _seen_pg_z.add(_pz)
        for _pz, _pmm in sorted(pg_return_by_orig_zid.items()):
            if _pz not in _seen_pg_z:
                _pmm['pg_wave'] = 'Postgame Return Visit'
                pg_return_maps_ordered.append(_pmm)
        for _pmm in pg_return_maps_ordered:
            maps_manifest.append(_pmm)
            for pin in _pmm.get('pins', []):
                if pin.get('it'):
                    get_item_icon(pin['it'])

        # Register modal-only building interiors (images + item icons; decluttered like route maps)
        _int_kept: list[dict] = []
        for _imm in interior_manifest:
            _ip = MAPS_DIR / _imm['file']
            if not _ip.exists():
                continue
            _declutter_map_pins(_imm)
            map_img_b64[str(_imm['zid'])] = str(_ip)
            for pin in _imm.get('pins', []):
                if pin.get('it'):
                    get_item_icon(pin['it'])
                for _bl, bit in pin.get('its', []):
                    if bit:
                        get_item_icon(bit)
            _int_kept.append(_imm)
            interiors_by_parent[int(_imm.get('parent_zid', 0))].append(_imm)
        interior_manifest = _int_kept

        # Normalize, deduplicate, chronologically order & wire EVERY map `k == 'event'` pin to its woven walkthrough beat!
        woven_events_by_ch: dict[str, list[dict]] = defaultdict(list)
        all_expected_event_pins: list[tuple[int, str, str, str, str]] = []  # (zid, code, label, anchor, ch)

        def _normalize_map_events(mm_obj: dict) -> None:
            zid_i = int(mm_obj['zid'])
            pins_orig = list(mm_obj.get('pins', []))
            raw_ev = [p for p in pins_orig if p.get('k') == 'event']
            if not raw_ev:
                return
            non_ev = [p for p in pins_orig if p.get('k') != 'event']
            specs = MAP_EVENT_SPECS.get(zid_i, [])
            drops = DROP_DUPLICATE_EVENT_PINS.get(zid_i, [])

            # Drop bogus duplicate trigger/NPC ghost pins first (keeping one copy when both share identical text)
            filtered_ev: list[dict] = []
            seen_drop_keep: set[tuple[str, str]] = set()
            for p in raw_ev:
                pl = str(p.get('l', ''))
                ps = str(p.get('s', ''))
                dropped = False
                for dl, ds in drops:
                    if dl.lower() in pl.lower() and (not ds or ds.lower() in ps.lower()):
                        if zid_i == 324 and (dl, ds) not in seen_drop_keep:
                            seen_drop_keep.add((dl, ds))
                            break
                        dropped = True
                        break
                if not dropped:
                    filtered_ev.append(p)

            used_idx: set[int] = set()
            ordered_ev: list[dict] = []
            for spec in specs:
                ml, ms = spec['match']
                match_i = -1
                for idx_e, p in enumerate(filtered_ev):
                    if idx_e in used_idx:
                        continue
                    pl = str(p.get('l', ''))
                    ps = str(p.get('s', ''))
                    if (not ml or ml.lower() in pl.lower()) and (not ms or ms.lower() in ps.lower()):
                        match_i = idx_e
                        break
                if match_i < 0:
                    continue
                used_idx.add(match_i)
                ep = dict(filtered_ev[match_i])
                code_num = len(ordered_ev) + 1
                code_s = f'E{code_num}'
                ep['c'] = code_s
                ep['l'] = spec['label']
                ep['s'] = spec['sub']
                if spec.get('link_to'):
                    anchor_id = str(spec['link_to'])
                    ep['ea'] = anchor_id
                else:
                    anchor_id = f'ev-{zid_i}-{code_s.lower()}'
                    ep['ea'] = anchor_id
                    beat_d = dict(spec['beat'])
                    beat_d['ev_id'] = anchor_id
                    beat_d['ev_zid'] = zid_i
                    beat_d['ev_code'] = code_s
                    beat_d['ev_zone_title'] = mm_obj.get('title', '')
                    woven_events_by_ch[beat_d['ch']].append(beat_d)
                ordered_ev.append(ep)
                all_expected_event_pins.append((zid_i, code_s, ep['l'], anchor_id, mm_obj.get('ch', '')))

            # Keep any unmatched event pins so the build-time gate immediately reports any forgotten pin
            for idx_e, p in enumerate(filtered_ev):
                if idx_e not in used_idx:
                    ep = dict(p)
                    ep['c'] = f'E{len(ordered_ev) + 1}'
                    ordered_ev.append(ep)
                    all_expected_event_pins.append((zid_i, ep['c'], ep.get('l', ''), ep.get('ea', ''), mm_obj.get('ch', '')))

            mm_obj['pins'] = ordered_ev + non_ev
            if mm_obj.get('var_pins'):
                for _vk, _vlist in list(mm_obj['var_pins'].items()):
                    _v_nonev = [vp for vp in _vlist if vp.get('k') != 'event']
                    mm_obj['var_pins'][_vk] = [dict(x) for x in ordered_ev] + _v_nonev

        for _mm_ev in maps_manifest:
            _normalize_map_events(_mm_ev)

        # Wire `ea` / curated labels onto modal interior event pins that have MAP_EVENT_SPECS
        # (client-side interior keys are JS-built, so these stay out of Gate 4's static-HTML checks).
        def _wire_interior_event_links(mm_obj: dict) -> None:
            zid_i = int(mm_obj['zid'])
            specs = MAP_EVENT_SPECS.get(zid_i)
            if not specs:
                return
            pins = list(mm_obj.get('pins', []))
            used_idx: set[int] = set()
            for spec in specs:
                ml, ms = spec['match']
                for idx_e, p in enumerate(pins):
                    if idx_e in used_idx or p.get('k') != 'event':
                        continue
                    pl = str(p.get('l', ''))
                    ps = str(p.get('s', ''))
                    if (not ml or ml.lower() in pl.lower()) and (not ms or ms.lower() in ps.lower()):
                        used_idx.add(idx_e)
                        ep = dict(p)
                        ep['l'] = spec['label']
                        ep['s'] = spec['sub']
                        if spec.get('link_to'):
                            ep['ea'] = str(spec['link_to'])
                        pins[idx_e] = ep
                        break
            mm_obj['pins'] = pins

        for _imm_ev in interior_manifest:
            _wire_interior_event_links(_imm_ev)

        # Sanitize any remaining modal interior event pins whose ROM-scraped subtitle is a
        # bare 1-word NPC greeting ("Hey!", "Ow...", "Wait! Wait!") or truncated dialogue line.
        _STORY_ITEM_EV_RE = re.compile(r'^Story Event\s*\((.+)\)\s*$', re.IGNORECASE)
        _BARE_NPC_SUB_RE = re.compile(
            r'^(?:[A-Za-z]+:\s*)?(?:hey!?|hee+y!?|ow\.+|wait!?\s*wait!?|hello!?|whoa!?|hi!?|um\.+|hm+\.+)$',
            re.IGNORECASE,
        )

        def _sanitize_interior_event_pins(mm_obj: dict) -> None:
            room_ttl = str(mm_obj.get('title') or '').strip()
            room_low = room_ttl.lower()
            for p in mm_obj.get('pins', []):
                if p.get('k') != 'event':
                    continue
                lbl = str(p.get('l') or '').strip()
                sub = str(p.get('s') or '').strip()
                m_item = _STORY_ITEM_EV_RE.match(lbl)
                is_truncated = sub.endswith((',', '...')) or (len(sub) > 20 and sub.endswith((' you', ' the', ' which', ' your')))
                is_unhelpful = (not sub) or len(sub) < 16 or bool(_BARE_NPC_SUB_RE.match(sub)) or is_truncated
                if m_item:
                    it_nm = m_item.group(1).strip()
                    if is_unhelpful or it_nm.lower() not in sub.lower():
                        if 'gate' in room_low:
                            p['s'] = f'Gate attendant gifts a free {it_nm}.'
                        elif 'gym' in room_low and it_nm.lower() == 'fresh water':
                            p['s'] = 'Gym guide welcomes you with a free Fresh Water.'
                        elif 'gym' in room_low:
                            p['s'] = f'Gym NPC gifts a free {it_nm}.'
                        else:
                            p['s'] = f'Talk to the NPC here to receive a free {it_nm}.'
                elif lbl == 'Full Party Healer':
                    if is_unhelpful or 'heal' not in sub.lower() and 'rest' not in sub.lower():
                        p['s'] = 'Talk to the NPC here for a free full party HP & PP heal.'
                elif lbl == 'Story Event' and (not sub or len(sub) < 16 or bool(_BARE_NPC_SUB_RE.match(sub))):
                    p['s'] = f'Scripted NPC event inside {room_ttl}.' if room_ttl else 'Scripted NPC event.'

        for _imm_ev in interior_manifest:
            _sanitize_interior_event_pins(_imm_ev)

        # Story / scripted battles must not appear as Route Trainer T-pins (Hugh #1 empty-team bug class).
        # Drop those trainer pins; if the map has no covering Event pin yet, promote one Event Battle
        # marker that jumps to the dossier / mini-boss card.
        _story_tr_meta: dict[int, tuple[str, str, str]] = {}  # tid -> (anchor, title, group_key)
        for _scl in CHAPTER_STORY_DOSSIERS.values():
            for _d in _scl:
                _tids = [int(_t) for _t in (_d.get('trainer_ids') or _d.get('tids') or [])]
                if not _tids:
                    continue
                _anchor = str(_d.get('anchor') or f'sd-tr-{_tids[0]}')
                _title = str(_d.get('title') or 'Story Battle')
                for _t in _tids:
                    _story_tr_meta[_t] = (_anchor, _title, _anchor)
        for _scl in SCRIPTED_ENCOUNTERS.values():
            for _sc in _scl:
                _tids = [int(_t) for _t in (_sc.get('tids') or _sc.get('trainer_ids') or [])]
                if not _tids:
                    continue
                _anchor = str(_sc.get('anchor') or f'mb-tr-{_tids[0]}')
                _title = str(_sc.get('title') or 'Event Battle')
                for _t in _tids:
                    _story_tr_meta.setdefault(_t, (_anchor, _title, _anchor))

        def _event_covers_story(pins: list[dict], anchor: str, title: str, name_hint: str) -> bool:
            title_l = title.lower()
            hint_l = name_hint.lower()
            for _p in pins:
                if _p.get('k') != 'event':
                    continue
                if str(_p.get('ea') or '') == anchor:
                    return True
                lbl = str(_p.get('l') or '').lower()
                if title_l and title_l in lbl:
                    return True
                if hint_l and len(hint_l) >= 3 and hint_l in lbl:
                    return True
            return False

        def _reclassify_story_trainer_pins(mm_obj: dict) -> None:
            pins = list(mm_obj.get('pins') or [])
            if not pins or not _story_tr_meta:
                return
            groups: dict[str, list[int]] = defaultdict(list)
            for _i, _p in enumerate(pins):
                if _p.get('k') != 'trainer':
                    continue
                _tid = int(_p.get('id') or 0)
                _meta = _story_tr_meta.get(_tid)
                if not _meta:
                    continue
                groups[_meta[2]].append(_i)
            if not groups:
                return
            drop: set[int] = set()
            promoted: list[dict] = []
            next_e = sum(1 for _p in pins if _p.get('k') == 'event') + 1
            for _gkey, _idxs in groups.items():
                _anchor, _title, _ = _story_tr_meta[int(pins[_idxs[0]].get('id') or 0)]
                _label_hint = str(pins[_idxs[0]].get('l') or '')
                # Prefer a meaningful proper name token from the NPC label (e.g. Hugh, Rood, Nessa)
                _hint = re.sub(
                    r'^(?:pokémon trainer|pokemon trainer|leader|champion|team\s+\w+\s+)?',
                    '',
                    _label_hint,
                    flags=re.I,
                ).strip() or _title
                _hint = re.split(r'[/·]', _hint)[0].strip()
                drop.update(_idxs)
                if _event_covers_story(pins, _anchor, _title, _hint):
                    continue
                _src = pins[_idxs[0]]
                _team = str(_src.get('t') or '')
                promoted.append({
                    'k': 'event',
                    'c': f'E{next_e}',
                    'x': _src.get('x', 50.0),
                    'y': _src.get('y', 50.0),
                    'l': f'Event Battle: {_title}',
                    's': _team or _title,
                    'ea': _anchor,
                    **({'ax': _src['ax'], 'ay': _src['ay'], 'ld': _src.get('ld', 0)} if 'ax' in _src else {}),
                })
                next_e += 1
            if not drop and not promoted:
                return
            kept = [p for i, p in enumerate(pins) if i not in drop] + promoted
            # Re-number trainer codes only — leave existing Event E# codes stable for Gate 4 / specs
            _tn = 0
            for _p in kept:
                if _p.get('k') == 'trainer':
                    _tn += 1
                    _p['c'] = f'T{_tn}'
            mm_obj['pins'] = kept
            if mm_obj.get('var_pins'):
                for _vk, _vlist in list(mm_obj['var_pins'].items()):
                    _v_drop_tids = {
                        int(pins[i].get('id') or 0) for i in drop
                    }
                    _v_kept = [
                        vp for vp in _vlist
                        if not (vp.get('k') == 'trainer' and int(vp.get('id') or 0) in _v_drop_tids)
                    ]
                    # Mirror newly promoted events onto variants at the same indices family
                    if promoted:
                        _v_ev_n = sum(1 for vp in _v_kept if vp.get('k') == 'event')
                        for _pe in promoted:
                            _v_ev_n += 1
                            _vp = dict(_pe)
                            _vp['c'] = f'E{_v_ev_n}'
                            _v_kept.append(_vp)
                    _vtn = 0
                    for _vp in _v_kept:
                        if _vp.get('k') == 'trainer':
                            _vtn += 1
                            _vp['c'] = f'T{_vtn}'
                    mm_obj['var_pins'][_vk] = _v_kept

        for _mm_story in maps_manifest:
            _reclassify_story_trainer_pins(_mm_story)
        for _imm_story in interior_manifest:
            _reclassify_story_trainer_pins(_imm_story)

        # Optimize map PNGs to cached crisp 256-color indexed PNG8 (cuts MAP_IMG ~53% with zero pixel blur!)
        _ffmpeg_bin = shutil.which('ffmpeg') or 'ffmpeg'
        MAPS_OPT_DIR.mkdir(parents=True, exist_ok=True)
        def _encode_opt_map(kv):
            k_m, src_str = kv
            sp_m = Path(src_str)
            op_m = MAPS_OPT_DIR / sp_m.name
            if _ffmpeg_bin and (not op_m.exists() or op_m.stat().st_mtime < sp_m.stat().st_mtime):
                try:
                    subprocess.run(
                        [_ffmpeg_bin, '-y', '-loglevel', 'error', '-i', str(sp_m),
                         '-vf', 'split[s0][s1];[s0]palettegen=max_colors=256:stats_mode=single[p];[s1][p]paletteuse=dither=sierra2_4a',
                         '-compression_level', '100', str(op_m)],
                        check=True,
                    )
                except Exception:
                    pass
            use_p = op_m if (op_m.exists() and op_m.stat().st_size > 0 and op_m.stat().st_size < sp_m.stat().st_size) else sp_m
            return k_m, 'data:image/png;base64,' + base64.b64encode(use_p.read_bytes()).decode('ascii')

        with ThreadPoolExecutor(max_workers=8) as _ex:
            for _km, _uri in _ex.map(_encode_opt_map, list(map_img_b64.items())):
                map_img_b64[_km] = _uri

    enc_by_id: dict[int, dict] = {int(loc['enc_id']): loc for loc in enc_all}
    map_title_to_zid: dict[str, int] = {mm['title'].lower(): int(mm['zid']) for mm in maps_manifest}
    zid_to_title: dict[int, str] = {int(mm['zid']): mm['title'] for mm in maps_manifest}

    # Build ROM-exact per-zone & per-trainer Easy/Challenge level delta map from compiled a/0/1/2 + a/0/5/6!
    # Matches ARM9 0x020185D0 -> AL[4] 0x02218170 (Challenge: +delta & recalculated stats; Easy: -delta & recalculated stats)
    _zdata_diff = bytes(ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/1/2')]).files[0])
    _scr_diff = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/5/6')])
    _n_zones_diff = len(_zdata_diff) // 48
    zone_diff_delta: dict[int, int] = {}
    _scr_to_zdeltas: dict[int, list[int]] = defaultdict(list)
    for _zd_i in range(_n_zones_diff):
        _zrec = _zdata_diff[_zd_i * 48 : (_zd_i + 1) * 48]
        _dd = (struct.unpack_from('<H', _zrec, 0x22)[0] >> 13) & 7
        zone_diff_delta[_zd_i] = _dd
        _sid_z = struct.unpack_from('<H', _zrec, 6)[0]
        _scr_to_zdeltas[_sid_z].append(_dd)

    def get_zone_diff_delta(zid: int | None) -> int:
        if zid is None:
            return 0
        z = int(zid)
        if z in zone_diff_delta:
            return zone_diff_delta[z]
        if z >= 90000 and (z - 90000) in zone_diff_delta:
            return zone_diff_delta[z - 90000]
        if z >= 10000 and (z // 100) in zone_diff_delta:
            return zone_diff_delta[z // 100]
        return 0

    trainer_diff_delta: dict[int, int] = {}
    # Pass 1: Overworld trainer pins in maps_manifest (exact map zone delta)
    for _mm_d in maps_manifest:
        _zd_m = get_zone_diff_delta(int(_mm_d['zid']))
        for _pp_d in _mm_d.get('pins', []):
            if _pp_d.get('k') == 'trainer' and int(_pp_d.get('id', 0)) > 0:
                trainer_diff_delta[int(_pp_d['id'])] = _zd_m
    # Pass 2: Scripted trainer battles in a/0/5/6 (0x0085 / 0x0086 u16 tid) -> real battle zone delta
    _all_known_tids = set(all_tr_by_id.keys())
    for _sid_d, _sbytes in enumerate(_scr_diff.files):
        _zd_list = _scr_to_zdeltas.get(_sid_d)
        if not _zd_list or len(_sbytes) < 6:
            continue
        _nz_d = [x for x in _zd_list if x > 0]
        _best_dd = _nz_d[0] if _nz_d else _zd_list[0]
        for _off_s in range(0, len(_sbytes) - 4):
            _op_s = _sbytes[_off_s] | (_sbytes[_off_s + 1] << 8)
            if _op_s == 0x0085 or _op_s == 0x0086:
                _t_cand = _sbytes[_off_s + 2] | (_sbytes[_off_s + 3] << 8)
                if _t_cand in _all_known_tids and (_t_cand not in trainer_diff_delta or trainer_diff_delta[_t_cand] == 0):
                    trainer_diff_delta[_t_cand] = _best_dd
    # Pass 3: Fallback from trainer split for any unscripted/dynamic encounters
    for _tid_fb, _trec_fb in all_tr_by_id.items():
        if _tid_fb not in trainer_diff_delta:
            _spl_fb = int(_trec_fb.get('split', 0) or 0)
            trainer_diff_delta[_tid_fb] = 1 if _spl_fb <= 1 else (2 if _spl_fb <= 3 else (3 if _spl_fb <= 5 else 4))
    for _tid_fb, _trec_fb in all_tr_by_id.items():
        if _trec_fb.get('_tr3d_tid') and int(_trec_fb['_tr3d_tid']) in trainer_diff_delta:
            trainer_diff_delta[_tid_fb] = trainer_diff_delta[int(_trec_fb['_tr3d_tid'])]

    def get_tr_diff_delta(tid: int, zid: int | None = None) -> int:
        if zid is not None:
            zd = get_zone_diff_delta(zid)
            if zd > 0:
                return zd
        return trainer_diff_delta.get(int(tid), 0)

    def _tag_lv_html(escaped_html: str, dd: int) -> str:
        if dd <= 0:
            return escaped_html
        return re.sub(
            r'\b(Ace\s+Lv|Lv)(\s|&nbsp;)(\d{1,3})\b',
            lambda m: f'<span data-lv-b="{m.group(3)}" data-lv-d="{dd}" data-lv-p="{m.group(1)}{m.group(2)}">{m.group(1)}{m.group(2)}{m.group(3)}</span>',
            escaped_html,
        )

    def _clean_pin_txt(s: str) -> str:
        return (
            (s or '')
            .replace('\u2486\u2487', 'Pokémon')
            .replace('⒆⒇', 'Pokémon')
            .replace('\u246d', '♂')
            .replace('\u246e', '♀')
        )

    # Resolve 100% of map warp pins to exact guide targets (zone spreads, encounter cards, or story/boss sections)
    # using both the compiled ROM's a/0/1/2 + a/1/2/6 warp graph (2-hop through Gates) and split-route awareness!
    def _resolve_all_warp_targets() -> None:
        all_zone_titles = dict(zid_to_title)
        all_zone_titles[32] = 'Castelia City'  # Schematic architectural map rendered at #zone-32
        mapped_zids = set(all_zone_titles.keys())
        norm_title_to_zid: dict[str, int] = {}
        for mm in maps_manifest:
            t_low = mm['title'].lower().replace('’', "'")
            norm_title_to_zid[t_low] = int(mm['zid'])
            # Also register base name without trailing parenthetical (first appearance wins, e.g. "(1F)" / "(Main)")
            base_t = re.sub(r'\s*\([^)]*\)\s*$', '', t_low).strip()
            if base_t and base_t not in norm_title_to_zid:
                norm_title_to_zid[base_t] = int(mm['zid'])

        # Parse compiled ROM warps (a/0/1/2[0] + a/1/2/6 + a/0/0/2[109]) for automatic 1/2/3-hop Gate tracing
        zdata_w = bytes(ndspy.narc.NARC(rom_rx.getFileByName('a/0/1/2')).files[0])
        ent_narc_w = ndspy.narc.NARC(rom_rx.getFileByName('a/1/2/6'))
        t2_narc_w = ndspy.narc.NARC(rom_rx.getFileByName('a/0/0/2'))
        n_zones_w = len(zdata_w) // 48
        w_struct = struct.Struct('<HHBBH12s')
        from tools.guide.render_all_maps import decode_text_file as _dec_txt_w
        places_w = _dec_txt_w(bytes(t2_narc_w.files[109]))

        warp_cache: dict[int, list[tuple[int, str]]] = {}
        def _zone_warps(z: int) -> list[tuple[int, str]]:
            if z in warp_cache:
                return warp_cache[z]
            out: list[tuple[int, str]] = []
            if 0 <= z < n_zones_w:
                ent_id = struct.unpack_from('<H', zdata_w, z * 48 + 22)[0]
                if ent_id < len(ent_narc_w.files):
                    ed = bytes(ent_narc_w.files[ent_id])
                    if len(ed) >= 8:
                        nb, nn, nw, _nt = ed[4:8]
                        pos = 8 + nb * 20 + nn * 36
                        for _ in range(nw):
                            if pos + 20 > len(ed):
                                break
                            dzn, _dwp, _u4, _tr, is_r, _u = w_struct.unpack_from(ed, pos)
                            pos += 20
                            # Marine Tube (464) only has rail warps to the Undella and Humilau gates.
                            # Keep those hops so each Bridge Gate exit can land on the far city map.
                            if dzn == 0xFFFF or dzn >= n_zones_w:
                                continue
                            if is_r and z != 464:
                                continue
                            dpid = struct.unpack_from('<H', zdata_w, dzn * 48 + 26)[0] & 0x3FF
                            dpname = places_w[dpid] if dpid < len(places_w) else ''
                            out.append((dzn, dpname))
            warp_cache[z] = out
            return out

        def _trace_mapped(src_orig: int, dzn: int, visited: frozenset[int] | None = None, depth: int = 0) -> list[int]:
            if visited is None:
                visited = frozenset({src_orig})
            if dzn in mapped_zids and dzn != src_orig:
                return [dzn]
            if depth >= 2 or dzn in visited:
                return []
            nv = visited | {dzn}
            found: list[int] = []
            for d2, _ in _zone_warps(dzn):
                if d2 == src_orig or d2 in nv:
                    continue
                if d2 in mapped_zids:
                    if d2 not in found:
                        found.append(d2)
                else:
                    for r in _trace_mapped(src_orig, d2, nv, depth + 1):
                        if r not in found:
                            found.append(r)
            return found

        # Split multi-part routes: warps must land on the physically adjacent half, not the
        # unsplit base zid (or the wrong chapter crop). Keys are destination base → {src: half}.
        _SPLIT_ROUTE_LANDINGS: dict[int, dict[int, int]] = {
            446: {  # Route 20
                448: 44602,   # Virbank City → East
                447: 44602,   # Virbank Gate → East
                439: 446,     # Floccesy Town → West
                445: 446,     # Floccesy Ranch → West
                517: 44603,   # Cave of Being → South riverbank
                44602: 446,   # East ↔ West cross-link
                44603: 446,   # South → West bridge
            },
            326: {  # Route 4
                32: 32601,    # Castelia City → South
                51: 32601,    # Castelia Gate → South
                495: 32601,   # Castelia Sewers → South
                490: 326,     # Join Avenue → North
                157: 326,     # Desert Resort entrance → North
                32601: 326,   # South ↔ North cross-link
            },
            374: {  # Route 14
                376: 37402,   # Abundant Shrine → Waterfall plateau
                412: 374,     # Undella Town → Lower bridges
                375: 37402,   # Black Gate lies on the upper map
                0: 374,       # Black City via gate
                37402: 374,   # Plateau ↔ Lower cross-link
            },
            331: {  # Route 6
                96: 331,      # Driftveil City → East river
                195: 331,     # Chargestone Cave → East river
                33102: 331,   # NW trail ↔ East cross-link
            },
        }

        def _adjust_split_dest(src_zid: int, dest_zid: int, parent_zid: int | None = None) -> int:
            """Ensure warps into split routes land on the physically adjacent half."""
            landings = _SPLIT_ROUTE_LANDINGS.get(int(dest_zid))
            if not landings:
                return int(dest_zid)
            src = int(src_zid)
            if src in landings:
                return landings[src]
            if parent_zid is not None and int(parent_zid) in landings:
                return landings[int(parent_zid)]
            return int(dest_zid)

        def _apply_split_half_label(pin: dict, dest_zid: int) -> None:
            """Rename plain Route N exit/warp labels to the split half's full title."""
            half_ttl = all_zone_titles.get(int(dest_zid))
            if not half_ttl:
                return
            raw = _clean_pin_txt(pin.get('l', ''))
            low = raw.lower()
            if not any(k in low for k in ('route 20', 'route 4', 'route 14', 'route 6')):
                return
            if low.startswith('← exit') or 'exit (' in low or low.startswith('exit →'):
                pin['l'] = f'Exit → {half_ttl}'
            elif raw[:1] in '→←↑↓➜':
                pin['l'] = f'{raw[0]} {half_ttl}'

        for room in interior_manifest:
            for pin in room['pins']:
                if pin.get('k') == 'warp' and pin.get('tz'):
                    pin['tz'] = _adjust_split_dest(room['zid'], pin['tz'])

        # All major interiors/sanctuaries now have genuine rendered 3D maps in CHAPTER_MAP_SPECS!
        INTERIOR_TARGETS: dict[str, tuple[str, str]] = {}

        _warp_maps = list(maps_manifest) + list(interior_manifest)
        for mm in _warp_maps:
            zid = int(mm['zid'])
            orig_z = int(mm.get('orig_zid', zid))
            parent_z = int(mm['parent_zid']) if mm.get('parent_zid') not in (None, '') else None
            # Build ROM 2-hop lookup for this zone (exteriors + gate interiors)
            by_dp: dict[str, list[int]] = defaultdict(list)
            warp_src = orig_z if not mm.get('interior') else zid
            for dzn, dpname in _zone_warps(warp_src):
                k_dp = dpname.lower().replace('’', "'")
                for dst in _trace_mapped(warp_src, dzn):
                    dst_adj = _adjust_split_dest(zid, dst, parent_z)
                    if dst_adj != zid and dst_adj not in by_dp[k_dp]:
                        by_dp[k_dp].append(dst_adj)

            for p in mm.get('pins', []):
                if p.get('k') != 'warp':
                    continue
                if p.get('iz'):
                    continue  # A gate shortcut opens an interior, not a chapter anchor.
                lbl = _clean_pin_txt(p.get('l', ''))
                clean = re.sub(r'^[→➜←↑↓\s]+', '', lbl)
                clean = re.sub(r'^exit\s*\((.+)\)$', r'\1', clean, flags=re.I)
                clean = clean.strip().lower().replace('’', "'")
                px, py = float(p.get('x', 50.0)), float(p.get('y', 50.0))

                # 1. Explicit tz / th already attached — still re-home split-route bases!
                tz: int | None = int(p['tz']) if p.get('tz') else None
                th: str = str(p.get('th') or '')
                tl: str = str(p.get('tl') or '')
                if tz is not None:
                    tz = _adjust_split_dest(zid, tz, parent_z)
                    # zone-NNN th may still point at the unsplit base
                    if th.startswith('zone-'):
                        try:
                            th_z = int(th.split('-', 1)[1])
                            th_adj = _adjust_split_dest(zid, th_z, parent_z)
                            if th_adj != th_z:
                                th = f'zone-{th_adj}'
                                tl = all_zone_titles.get(th_adj, tl)
                        except ValueError:
                            pass
                if th and tz is not None and tz in all_zone_titles:
                    p['tz'] = tz
                    p['th'] = f'zone-{tz}'
                    p['tl'] = all_zone_titles.get(tz, tl)
                    _apply_split_half_label(p, tz)
                    continue
                if th and tz is None:
                    if not tl:
                        tl = 'Join Avenue' if th == 'join-avenue' else ('Gym Leader Guide' if th.startswith('boss-') else '')
                    p['th'] = th
                    if tl:
                        p['tl'] = tl
                    continue

                # 2. Directional / multi-gate & special connector disambiguation (uses orig_z so split/postgame revisits match too!)
                if tz is None:
                    if zid == 252 and clean == 'skyarrow bridge':
                        # Skyarrow has no guide spread. Only the far door leads across it.
                        tz = 155
                    elif orig_z == 62 and clean == 'nimbasa gate':
                        tz = 329 if px < 50.0 else 383
                    elif orig_z == 255 and clean == 'bridge gate':
                        tz = 365 if px < 50.0 else 368
                    elif orig_z == 120 and clean == 'opelucid gate':
                        tz = 635 if py < 30.0 else (348 if px < 50.0 else 365)
                    elif orig_z == 263 and clean == 'bridge gate':
                        tz = 383 if px < 50.0 else 378
                    elif orig_z == 1120 and clean == 'ilex forest gate':
                        tz = 1039 if py < 50.0 else 1038
                    elif orig_z == 1042 and clean == 'route 36 gate':
                        tz = 1034 if px > 85.0 else 1049
                    elif orig_z == 448 and clean == 'virbank gate':
                        tz = 566 if py < 25.0 else 44602
                    elif orig_z == 495 and clean in ('castelia city (pier)', 'castelia back alley'):
                        tz = 32
                    elif zid == 32601 and clean == 'castelia gate':
                        tz = 32
                    elif orig_z == 158 and clean == 'route gate':
                        tz = 326
                    elif (zid == 51 or orig_z == 51) and clean.startswith('route 4'):
                        tz = 32601  # Castelia Gate always opens onto Route 4 South
                    elif orig_z == 504 and clean == 'relic castle':
                        tz = 160
                    elif orig_z == 505 and clean == 'pwt':
                        tz = 191
                    elif orig_z == 337 and clean == 'celestial tower':
                        tz = 338
                    elif orig_z == 348 and clean == 'bridge gate':
                        tz = 345
                    elif orig_z == 345 and clean == 'bridge gate':
                        tz = 348
                    elif orig_z == 155 and clean == 'bridge gate':
                        tz = 32
                    elif orig_z == 475 and clean == 'victory road':
                        tz = 573
                    elif orig_z == 1180 and clean == 'victory road':
                        tz = 1219
                    elif orig_z == 378 and clean == 'black gate':
                        tz = 374
                    elif orig_z == 376 and clean == 'route 14':
                        tz = 37402
                    elif orig_z == 617 and clean == 'mt. silver 1f':
                        tz = 622
                    elif orig_z == 622 and clean == 'mt. silver':
                        tz = 617
                    elif orig_z == 618 and clean == 'mt. silver cave':
                        tz = 619
                    elif clean == 'olivine lighthouse':
                        tz = 1062
                    elif clean == 'shopping mall':
                        tz = 350
                    elif clean == 'embedded tower':
                        tz = 1248
                    elif clean == 'cave of being':
                        tz = 517
                    elif clean == 'rumination field':
                        tz = 156
                    elif clean == 'join avenue':
                        tz = 490
                    elif clean == 'pokéstar studios':
                        tz = 566
                    elif clean == 'safari zone gate':
                        tz = 1229
                    elif clean == 'lacunosa town':
                        tz = 406
                    elif clean == 'plasma frigate':
                        tz = 552
                    elif clean == 'pwt':
                        tz = 191
                    elif clean == 'gear station':
                        tz = 66
                    elif clean == 'musical theater':
                        tz = 77
                    elif clean == 'poké transfer lab':
                        tz = 381
                    elif clean == 'kyurem\'s cave':
                        tz = 234

                # 3. Non-map interior landmark targets (encounter cards / boss / appendix sections)
                if tz is None and clean in INTERIOR_TARGETS:
                    th, tl = INTERIOR_TARGETS[clean]

                # 4. Exact or base title match in rendered maps
                if tz is None and not th and clean in norm_title_to_zid:
                    cand = _adjust_split_dest(zid, norm_title_to_zid[clean], parent_z)
                    if cand != zid:
                        tz = cand

                # 5. Compiled ROM 1/2/3-hop Gate tracer
                if tz is None and not th:
                    rom_dests = by_dp.get(clean, [])
                    if len(rom_dests) == 1:
                        tz = rom_dests[0]

                if tz is not None:
                    tz = _adjust_split_dest(zid, tz, parent_z)
                if tz is not None and tz in all_zone_titles:
                    p['tz'] = tz
                    p['th'] = f'zone-{tz}'
                    p['tl'] = all_zone_titles[tz]
                    _apply_split_half_label(p, tz)
                elif th:
                    p['th'] = th
                    p['tl'] = tl

    _resolve_all_warp_targets()

    # Clean up building interior exit rows so every exit uses ONE clear directional indicator
    # (`Exit → Destination` + `Return to overworld map`, eliminating `[→] ← Exit (...) / Back to map →` triple arrows).
    _EXIT_PAREN_RE = re.compile(r'^[←→↑↓➜\s]*Exit\s*\((.+)\)\s*$', re.IGNORECASE)
    for _im_ex in interior_manifest:
        _pz_ex = int(_im_ex['parent_zid']) if _im_ex.get('parent_zid') not in (None, '') else None
        for _p_ex in _im_ex.get('pins', []):
            if _p_ex.get('k') != 'warp':
                continue
            _raw_l = _clean_pin_txt(_p_ex.get('l', ''))
            _m_ex = _EXIT_PAREN_RE.match(_raw_l)
            if _m_ex:
                _dest_nm = _m_ex.group(1).strip()
                _p_ex['l'] = f'Exit → {_dest_nm}'
            elif _raw_l.startswith(('← ', '→ ', '➜ ')):
                _dest_nm = re.sub(r'^[←→➜\s]+', '', _raw_l).strip()
                if _dest_nm and not _dest_nm.lower().startswith('exit'):
                    _p_ex['l'] = f'Exit → {_dest_nm}'
            if _p_ex.get('c') in ('→', '←', '➜'):
                _p_ex['c'] = ''
            if not _p_ex.get('s'):
                _tz_ex = int(_p_ex['tz']) if _p_ex.get('tz') else None
                if _pz_ex is not None and _tz_ex == _pz_ex:
                    _p_ex['s'] = 'Return to overworld map'
                elif _p_ex.get('tl'):
                    _p_ex['s'] = f'Continue to {_p_ex["tl"]}'
                else:
                    _p_ex['s'] = 'Return to overworld map'

    # Check physical door order as well as count. Shared place names can hide wrong targets.
    for gate_id, expected in ((51, [32601, 32]), (159, [158, 157])):
        gate = next(m for m in interior_manifest if m['zid'] == gate_id)
        exits = sorted((p for p in gate['pins'] if p['k'] == 'warp'), key=lambda p: p['ay'])
        targets = [p.get('tz') for p in exits]
        if targets != expected:
            raise ValueError(f'Gate {gate_id} exits north to south: {targets}, expected {expected}. Re-render guide maps.')

    # Multi-pool routes & dungeons paired directly onto their primary 3D map spread
    MAP_EXTRA_ENCS: dict[int, list[int]] = {
        326: [105],                                     # Route 4 -> East / Waters
        495: [38, 39, 40, 41],                          # Castelia Sewers -> Sectors 2-5
        152: [7],                                       # Dreamyard -> B1F
        199: [23, 24, 25, 26],                          # Twist Mountain -> Caverns 1-4
        206: [27, 29, 30],                              # Dragonspiral Tower -> Exterior, 2F, 3F
        508: [84],                                      # Clay Tunnel -> Secondary chamber
        333: [109, 110],                                # Mistralton Cave -> 2F & Guidance Chamber
        339: [113, 114, 115],                           # Celestial Tower -> 3F, 4F, 5F
        1092: [172],                                    # Burned Tower -> B1F
        1108: [174],                                    # Sprout Tower -> 3F
        1113: [176, 177],                               # Union Cave -> B1F, B2F
        1123: [180],                                    # Slowpoke Well -> B2F
        1239: [210, 211],                          # Ice Path B1F -> B2F-B3F
        1208: [190, 191, 192, 193, 194, 195, 196], # Bell Tower 2F -> 3F-9F
        1250: [217],                                    # Whirl Islands -> Deep
        1049: [218],                                    # Ruins of Alph -> Inner
    }

    # Floors that now have their own map no longer need a duplicate table on the entrance.
    primary_eids = {int(m.get('enc_id', -1)) for maps in maps_by_ch.values() for m in maps}
    MAP_EXTRA_ENCS = {z: [eid for eid in extra if eid not in primary_eids] for z, extra in MAP_EXTRA_ENCS.items()}

    STAGE_ZID_MAP: dict[str, int] = {
        '1.1': 427, '1.2': 437, '1.3': 445, '1.4': 0, '1.5': 0,
        '2.1': 448, '2.2': 457, '2.3': 0,
        '3.1': 32,  '3.2': 495, '3.3': 0,
        '4.1': 326, '4.2': 158, '4.3': 62,
        '5.1': 329, '5.2': 96,  '5.3': 0,
        '6.1': 331, '6.2': 195, '6.3': 107,
        '7.1': 458, '7.2': 412, '7.3': 120,
        '8.1': 465, '8.2': 474,
        '9.1': 231, '9.2': 234, '9.3': 475, '9.4': 137,
        '10.1': 6,  '10.2': 508, '10.3': 0,
        '11.1': 1024, '11.2': 1079, '11.3': 1044, '11.4': 1028,
        '12.1': 1034, '12.2': 1052, '12.3': 1246,
        '13.1': 1207, '13.2': 1207, '13.3': 1207, '13.4': 1178, '13.5': 1180,
    }
    TRADE_ZID_MAP: dict[int, int] = {
        24: 326, 25: 326, 26: 337, 27: 465, 28: 378,
        29: 397, 30: 397, 31: 1024, 32: 1034, 33: 1040, 34: 1055,
    }
    # Prefer building interior modals when the trade is indoors; else overworld atlas.
    # Values: ('interior'|'atlas', zid)
    TRADE_WHERE_MAP: dict[int, tuple[str, int]] = {
        24: ('interior', 520),  # Route 4 East House → Wide Lens 1F
        25: ('interior', 327),  # Route 4 West House (W2) → Health Wing
        26: ('atlas', 337),     # Route 7 Cabin (no cabin interior map)
        27: ('interior', 467),  # Humilau City House → Full Restore
        28: ('atlas', 378),     # Route 15 Trailer
        29: ('interior', 403),  # Accumula House #1 → Fire Gem 1F
        30: ('interior', 405),  # Accumula House #2 → Metronome
        31: ('interior', 1071), # Olivine House → Battle House
        32: ('interior', 1102), # Violet House → Gift House
        33: ('interior', 1142), # Goldenrod Dept. Store 5F
        34: ('atlas', 1055),    # Blackthorn House (no house interior)
    }

    def _where_map_link(label: str, mode: str | None = None, zid: int | None = None) -> str:
        """Clickable 📍 Where / trade location → atlas or building interior modal."""
        text = html.escape(label)
        if not mode or not zid:
            return f'<span class="gp-claim-v">{text}</span>'
        tip = html.escape(f'Open map for {label}')
        attr = f'{mode}:{int(zid)}'
        onclick = (
            f'openInteriorMap({int(zid)})'
            if mode == 'interior'
            else f"openAtlasZoomByZid({int(zid)},'')"
        )
        return (
            f'<button type="button" class="gp-claim-v where-map-link" data-where-map="{attr}" '
            f'onclick="event.stopPropagation();{onclick}" title="{tip}">{text}</button>'
        )

    def _gift_where_link(label: str, parent_zid: int = 0) -> str:
        """Gift/static Where row — prefer parent zone atlas when known."""
        if parent_zid:
            return _where_map_link(label, 'atlas', parent_zid)
        return _where_map_link(label)

    def _trade_map_target(tr: dict) -> tuple[str, int] | None:
        tidx = int(tr.get('index', -1))
        if tidx in TRADE_WHERE_MAP:
            return TRADE_WHERE_MAP[tidx]
        if tidx in TRADE_ZID_MAP:
            return ('atlas', TRADE_ZID_MAP[tidx])
        return None

    def _trade_where_link(tr: dict) -> str:
        loc = tr.get('location') or ''
        mode_zid = _trade_map_target(tr)
        if mode_zid:
            return _where_map_link(loc, mode_zid[0], mode_zid[1])
        return _where_map_link(loc)

    def _trade_loc_label(tr: dict, css: str = 'tr-loc', prefix: str = '🤝 ') -> str:
        loc = tr.get('location') or ''
        mode_zid = _trade_map_target(tr)
        tip = html.escape(loc)
        body = f'{prefix}{html.escape(loc)}'
        if not mode_zid:
            return f'<span class="{css}" title="{tip}">{body}</span>'
        mode, zid = mode_zid
        return (
            f'<span class="{css} where-map-link" data-where-map="{mode}:{int(zid)}" '
            f'role="button" tabindex="0" title="{html.escape(f"Open map for {loc}")}">{body}</span>'
        )

    def _gift_target_zid(ch_id: str, g: dict) -> int:
        gv = (g.get('giver', '') + ' ' + g.get('headline', '')).lower()
        if 'relic passage (driftveil)' in gv: return 504
        if 'relic passage (center)' in gv: return 505
        if 'relic passage' in gv: return 503
        if 'aspertia' in gv: return 427
        if 'floccesy' in gv and 'alder' in gv and ch_id == 'ch-1': return 439
        if 'pokéstar' in gv or 'virbank' in gv: return 448
        if 'castelia' in gv or 'amanita' in gv: return 32
        if 'driftveil' in gv or 'pwt' in gv: return 96
        if 'route 6' in gv or 'weather institute' in gv: return 331
        if 'humilau' in gv or 'manaphy' in gv: return 465
        if "kyurem's cave" in gv or 'kyurem’s cave' in gv: return 234
        if 'giant chasm' in gv or 'poipole' in gv: return 232
        if 'nuvema' in gv or 'cosmog' in gv: return 389
        if 'benga' in gv: return 0
        if 'ecruteak' in gv or 'eternal flower' in gv: return 1207 if ch_id == 'ch-13' else 1044
        if 'mt. mortar' in gv or 'kiyo' in gv: return 1207 if ch_id == 'ch-13' else 1222
        if 'goldenrod' in gv or 'bill' in gv: return 1040
        if 'dragon’s den' in gv or "dragon's den" in gv: return 1182
        return 0

    # Single-source chronological sequencing rules:
    # 1) Mid-chapter & multi-Gym story bosses that occur immediately after a specific map (before later maps in the chapter!)
    _INLINE_BOSSES_AFTER_ZID: dict[int, list[str]] = {
        231:  ['colress'],                                    # Ch. 9: Plasma Frigate Colress right after Giant Chasm Cave (Stage 9.1), BEFORE Crater/Ghetsis!
        234:  ['ghetsis'],                                    # Ch. 9: Giant Chasm Inner Cave Ghetsis (Stage 9.2) BEFORE Route 23 / Victory Road!
        1079: ['chuck', 'jasmine'],                           # Ch. 11: Chuck at Cianwood City -> Stage 11.2 SecretPotion return to Olivine for Jasmine BEFORE Routes 38-39!
        1093: ['morty'],                                      # Ch. 11: Morty at Ecruteak / Burned Tower BEFORE New Bark & Starter Countryside!
        1109: ['falkner'],                                    # Ch. 12: Falkner right after Violet City & Sprout Tower!
        1123: ['bugsy'],                                      # Ch. 12: Bugsy at Azalea Town!
        1040: ['whitney'],                                    # Ch. 12: Whitney at Goldenrod City (BEFORE Lv 80 Goldenrod Underground return)!
        1051: ['pryce'],                                      # Ch. 12: Pryce right after Lake of Rage -> Mahogany Hideout BEFORE Route 44 & Ice Path!
        1055: ['clair'],                                      # Ch. 12: Clair at Blackthorn City BEFORE Routes 45-48!
        1180: ['will', 'koga', 'bruno', 'karen', 'lance'],    # Ch. 13: Johto E4 & Lance at Indigo Plateau happen BEFORE Route 28 / Mt. Silver Summit (Red)!
    }
    # 1b) Walkthrough stages that introduce a specific inline boss right before that boss renders
    _STAGE_BEFORE_INLINE_BOSS: dict[str, str] = {
        'jasmine': '11.2',                                    # Ch. 11: Stage 11.2 (Olivine Gym & SecretPotion) sits between Chuck & Jasmine!
    }
    # 1c) Canonical in-game geographic/story map ordering overrides (when raw manifest order differs from true playthrough order)
    _CH_MAP_ORDER_OVERRIDES: dict[str, list[int]] = {
        'ch-1': [427, 437, 439, 446, 445, 614],
        # Reach Route 16 through Nimbasa's east gate.
        'ch-4': [326, 157, 158, 160, 161, 490, 62, 66, 77, 64, 585, 383],
        # Keep Surf detours with their entrances, before leaving for Mistralton.
        'ch-6': [331, 44603, 517, 33102, 333, 334, 335, 195, 196, 197, 107, 337, 33702, 338, 339],
        'ch-7': [458, 461, 462, 533, 531, 532, 534, 535, 536, 412, 240, 374, 370, 37002, 406, 368, 255, 365, 120],
        'ch-10': [
            378, 381, 263, 26302, 37402, 376, 6, 152, 321, 324, 16, 154, 155, 15502, 156,
            319, 397, 317, 389, 199, 113, 206, 345, 346, 423, 387, 238, 552, 508, 565, 584, 635, 636, 616,
        ],
        'ch-12': [
            1034, 1107, 1108, 1109, 1036, 103602, 1113, 1114, 1115, 1037, 1038, 1123, 1120, 1039, 103902, 1040, 1041, 1129, 1042, 1043,
            1050, 1222, 105002, 1052, 1053, 1051, 1054, 1238, 1239, 1055, 1168, 116802,
            1048, 1225, 1246, 1247, 1248, 1228, 1229,
        ],
    }
    # Maps reached immediately after a Gym, before the next stage.
    _POST_GYM_MAP_ZIDS = {'ch-5': [191], 'ch-8': [474, 463, 515, 516]}
    # A warp is not proof of access. Insert these complete spreads (including
    # encounters) between the ordered events of the stage that opens the path.
    _MAP_UNLOCKS = {
        614: ('1.4', 30),   # After the pupils and Habitat List, before returning to Route 19.
        566: ('2.4', 6),    # Studios open after Roxie, before Partner Pikachu & Dawn.
        505: ('5.5', 20), 504: ('5.5', 21),  # Driftveil side of Relic Passage after the harbor raid.
        616: ('10.3', 6),   # Oak's Letter at Aspertia Lookout.
        1207: ('13.2', 11), 1208: ('13.2', 12),  # Kimono Girls before the climb, AZ afterward.
    }
    unlocked_maps: dict[str, list[tuple[int, str]]] = defaultdict(list)
    rendered_boss_slugs: set[str] = set()

    # Real overworld interior & sub-area trainers attached directly to their parent city/route/dungeon map!
    # Every TID here is ROM-verified via a/1/2/6 NPC scripts on an actual reachable interior sub-zone.
    MAP_INTERIOR_TRAINERS: dict[int, tuple[str, str, list[int]]] = {
        32:   ('🏛 Castelia Battle Company (47F–55F)', 'Castelia Battle Company', [691, 692]),
        326:  ('🏛 Route 4 Interior Houses & Side Rooms', 'Route 4 Interior', [147, 213, 221, 222, 223, 224, 225, 226]),
        62:   ('🏟 Nimbasa Big Stadium & Small Court — Daily Sports Trainers', 'Nimbasa Stadium / Court',
               [48, 51, 52, 53, 56, 57, 58, 61, 62, 63, 66, 67, 68, 71, 72, 74, 76, 78, 79, 80, 82, 84, 85, 86, 87, 97]),
        339:  ('🏛 Celestial Tower (3F–4F Interior)', 'Celestial Tower 3F–4F', [550, 551, 552, 553, 555, 556, 673]),
        333:  ('🏛 Mistralton Cave (2F / Guidance Chamber)', 'Mistralton Cave 2F', [682, 683]),
        533:  ('🏛 Reversal Mountain — Side Caverns', 'Reversal Mountain Side Caverns', [514, 515, 516, 518, 519, 787, 788]),
        462:  ('🏛 Strange House — Basement Chambers', 'Strange House Basement', [390, 391]),
        348:  ('🏛 Shopping Mall Nine — Interior Battles', 'Shopping Mall Nine', [11, 12]),
        232:  ('🚢 Team Plasma Frigate — Boarding, Deck & Engine Room Battles', 'Plasma Frigate',
               [343, 426, 427, 428, 429, 431, 436, 437, 445, 446, 447, 448, 449, 452, 453, 454,
                800, 801, 802, 807, 808, 809, 810, 811, 812]),
        592:  ('🏛 Victory Road — Lower & Side Chambers', 'Victory Road Interior', [602, 603, 611, 612, 657, 658, 659]),
        152:  ('🏛 Dreamyard — Basement Ruins', 'Dreamyard Basement', [741, 742, 743, 744, 840, 841, 842]),
        324:  ('🏛 Wellspring Cave — B1F Surf Cavern', 'Wellspring Cave B1F', [42, 676, 677, 678]),
        199:  ('🏛 Twist Mountain — Interior Tunnels', 'Twist Mountain Interior', [525, 526, 527, 528, 529, 530, 532, 533, 535]),
        508:  ('🏛 Clay Tunnel — Side Passages', 'Clay Tunnel Side Passages', [487, 488, 489, 490, 491]),
        1024: ('🏛 Glitter Lighthouse (2F–5F Interior)', 'Glitter Lighthouse', [1035, 1036, 1037, 1038, 1039, 1040, 1041, 1042, 1043]),
        1208: ('🏛 Bell Tower — Upper Floors', 'Bell Tower', [1253]),
        1113: ('🏛 Union Cave (B1F–B2F Interior)', 'Union Cave B1F–B2F', [1097, 1098, 1099, 1100, 1101, 1102, 1103]),
        1034: ('🏛 Sprout Tower (2F–3F Interior)', 'Sprout Tower', [1075, 1078, 1079, 1080]),
        1040: ('🗼 Goldenrod Underground & Radio Tower Takeover', 'Goldenrod Radio Tower / Underground',
               [1142, 1143, 1144, 1145, 1215, 1216, 1217, 1218, 1219, 1220, 1221, 1222, 1223, 1224,
                1226, 1227, 1228, 1229, 1230, 1231, 1232, 1233, 1234]),
        1222: ('🏛 Mt. Mortar — Upper Cavern', 'Mt. Mortar Upper', [1258]),
        1051: ('🏛 Team Rocket HQ — Mahogany Basement', 'Team Rocket HQ', [1168, 1169, 1172, 1173, 1174, 1177, 1178]),
    }

    # A room with a walkthrough map owns its pinned trainers. Parent-area
    # summaries cover only interiors without a standalone walkthrough spread.
    pinned_trainers = {p['id'] for m in maps_manifest for p in m['pins'] if p['k'] == 'trainer' and 'id' in p}
    MAP_INTERIOR_TRAINERS = {
        zid: (title, location, [tid for tid in tids if tid not in pinned_trainers])
        for zid, (title, location, tids) in MAP_INTERIOR_TRAINERS.items()
    }

    # Trainers owned by scripted mini-boss / story dossier cards (NPC-script battles now also pin as map trainers;
    # keep them out of the generic route trainer strip so their dedicated cards & anchors still render).
    # SCRIPTED_ENCOUNTERS use `tids`; CHAPTER_STORY_DOSSIERS use `trainer_ids` — both must be reserved.
    _scripted_story_tids: set[int] = {
        int(_t)
        for _scl in list(SCRIPTED_ENCOUNTERS.values()) + list(CHAPTER_STORY_DOSSIERS.values())
        for _sc in _scl
        for _t in (_sc.get('tids') or _sc.get('trainer_ids') or [])
    }

    def render_map_interior_trainers(parent_zid: int) -> str:
        spec = MAP_INTERIOR_TRAINERS.get(int(parent_zid))
        if not spec:
            return ''
        title_s, loc_s, tids = spec
        t_objs = []
        for tid in tids:
            tid_i = int(tid)
            if tid_i in rendered_trainer_ids:
                continue
            t_obj = all_tr_by_id.get(tid_i) or get_live_trainer(tid_i)
            if t_obj and t_obj.get('pokemon'):
                rendered_trainer_ids.add(tid_i)
                t_objs.append(t_obj)
        if not t_objs:
            return ''
        t_objs.sort(key=lambda t: (max(p['level'] for p in t['pokemon']), int(t['id'])))
        if len(t_objs) > 12:
            # Keep big multi-floor venues collapsible right inside their parent city/dungeon spread
            fmt_counts = defaultdict(int)
            for t in t_objs:
                fmt_counts[format_badge(t.get('battle_format', 0))[0]] += 1
            fmt_summary = ' · '.join(f'{k}: {v}' for k, v in fmt_counts.items())
            cards = ''.join(render_trainer_row(t, loc_hint=loc_s, prio=1) for t in t_objs)
            return (
                f'<div class="rs-tr-wrap">'
                f'<details class="rt-details" id="rt-int-{parent_zid}">'
                f'<summary class="rt-summary">'
                f'<span>{html.escape(title_s)} ({len(t_objs)} Trainers)</span>'
                f'<span class="rt-sum-meta">{fmt_summary} — Click to Expand</span>'
                f'</summary>'
                f'<template class="rt-tpl">'
                f'<div class="rt-controls">'
                f'<input class="rt-search" type="search" placeholder="Filter trainers or Pokémon here..." oninput="filterRT(this)">'
                f'<select class="rt-fmt-sel" onchange="filterRT(this)">'
                f'<option value="">All Formats</option>'
                f'<option value="single">Single</option>'
                f'<option value="double">Double</option>'
                f'<option value="triple">Triple</option>'
                f'<option value="rotation">Rotation</option>'
                f'</select></div>'
                f'<div class="rt-grid">{cards}</div>'
                f'</template></details></div>'
            )
        cards = ''.join(render_trainer_row(t, loc_hint=loc_s, prio=1) for t in t_objs)
        return (
            f'<div class="rs-tr-wrap">'
            f'<div class="rs-tr-hdr">{html.escape(title_s)} '
            f'({len(t_objs)} {"Trainer" if len(t_objs) == 1 else "Trainers"})</div>'
            f'<div class="rs-tr-grid">{cards}</div>'
            f'</div>'
        )

    def render_chapter_maps(ch_id: str, ch_encs: list[dict]) -> tuple[str, set[int], str, str]:
        cmaps_all = list(maps_by_ch.get(ch_id, []))
        if not cmaps_all and ch_id != 'ch-3':
            return '', set(), '', ''
        _ov_ord = _CH_MAP_ORDER_OVERRIDES.get(ch_id)
        if _ov_ord:
            _rank = {z: i for i, z in enumerate(_ov_ord)}
            actual = {int(m['zid']) for m in cmaps_all}
            if actual != set(_rank) or len(_rank) != len(_ov_ord):
                raise ValueError(f'{ch_id}: review walkthrough map order, changed zones: {actual ^ set(_rank)}')
            cmaps_all.sort(key=lambda m: _rank[int(m['zid'])])
        pg_order = _POST_GYM_MAP_ZIDS.get(ch_id, [])
        pg_set = set(pg_order)
        cmaps_pre = [m for m in cmaps_all if int(m['zid']) not in pg_set]
        cmaps_post_by_z = {int(m['zid']): m for m in cmaps_all if int(m['zid']) in pg_set}
        cmaps_post = [cmaps_post_by_z[z] for z in pg_order if z in cmaps_post_by_z]
        cmaps = cmaps_pre + cmaps_post
        ch_zids = {int(m['zid']) for m in cmaps}
        if ch_id == 'ch-3':
            ch_zids.add(32)
        attached_eids: set[int] = set()
        jump_html: list[str] = []
        spreads_html: list[str] = []
        post_spreads_html: list[str] = []

        # Group chapter's Walkthrough Stages, Gift Spotlights, Trades, and Story Dossiers by exact Zone ID
        # so EVERY area shows its 3D Map + Key + Wild Encounters FIRST, then everything that happens there in exact order!
        stages_by_zid: dict[int, list[tuple]] = defaultdict(list)
        stage_before_boss: dict[str, tuple] = {}
        _sbb_by_code = {code: bslug for bslug, code in _STAGE_BEFORE_INLINE_BOSS.items()}
        wt_ch = CHAPTER_WALKTHROUGHS.get(ch_id) or {}
        for st in wt_ch.get('stages', []):
            if st[0] in _sbb_by_code:
                stage_before_boss[_sbb_by_code[st[0]]] = st
                continue
            sz = STAGE_ZID_MAP.get(st[0], 0)
            stages_by_zid[sz if sz in ch_zids else 0].append(st)

        gifts_by_zid: dict[int, list[dict]] = defaultdict(list)
        for g in CHAPTER_GIFT_PAGES.get(ch_id, []):
            if g.get('placement') == 'post_gym':
                continue
            gz = _gift_target_zid(ch_id, g)
            gifts_by_zid[gz if gz in ch_zids else 0].append(g)
        # Auto static / gift full-page spreads from map pins (skip species already curated above).
        _curated_sp = {(int(g['species_id']), int(g.get('form', 0))) for g in CHAPTER_GIFT_PAGES.get(ch_id, [])}
        for _zid_a, _auto_pages in (special_spread_plan.get('pages_by_zid') or {}).items():
            if int(_zid_a) not in ch_zids:
                continue
            for _ap in _auto_pages:
                if str(_ap.get('chid') or ch_id) not in ('', ch_id):
                    continue
                if (int(_ap['species_id']), int(_ap.get('form', 0))) in _curated_sp:
                    continue
                gifts_by_zid[int(_zid_a)].append(_ap)

        trades_by_zid: dict[int, list[dict]] = defaultdict(list)
        for tr in trades_by_ch.get(ch_id, []):
            tz = TRADE_ZID_MAP.get(int(tr['index']), 0)
            trades_by_zid[tz if tz in ch_zids else 0].append(tr)
        # Prefer full-page trade spreads (special_spread_plan) over compact tr-cards when available.
        trade_pages_by_zid: dict[int, list[dict]] = defaultdict(list)
        for _tz, _tps in (special_spread_plan.get('trade_pages_by_zid') or {}).items():
            if int(_tz) in ch_zids:
                trade_pages_by_zid[int(_tz)].extend(_tps)

        dossiers_by_zid: dict[int, list[dict]] = defaultdict(list)
        dossiers_after_boss: dict[str, list[dict]] = defaultdict(list)
        for d in CHAPTER_STORY_DOSSIERS.get(ch_id, []):
            if d.get('placement') == 'post_gym':
                continue
            if d.get('after_boss'):
                dossiers_after_boss[str(d['after_boss'])].append(d)
                continue
            dz = int(d.get('zid', 0))
            dossiers_by_zid[dz if dz in ch_zids else 0].append(d)

        scripted_by_zid: dict[int, list[dict]] = defaultdict(list)
        scripted_after_boss: dict[str, list[dict]] = defaultdict(list)
        for sc in SCRIPTED_ENCOUNTERS.get(ch_id, []):
            if sc.get('placement') == 'area':
                if sc.get('after_boss'):
                    scripted_after_boss[str(sc['after_boss'])].append(sc)
                    continue
                sz = int(sc.get('zid', 0))
                scripted_by_zid[sz if sz in ch_zids else 0].append(sc)

        tips_by_zid: dict[int, list[dict]] = defaultdict(list)
        for kt in KEY_ITEM_TIPS.get(ch_id, []):
            if kt.get('placement') == 'post_gym':
                continue
            kz = int(kt.get('zid', 0))
            tips_by_zid[kz if kz in ch_zids else 0].append(kt)

        events_by_zid: dict[int, list[dict]] = defaultdict(list)
        events_after_boss: dict[str, list[dict]] = defaultdict(list)
        for ev in woven_events_by_ch.get(ch_id, []):
            if ev.get('placement') == 'post_gym':
                continue
            if ev.get('after_boss'):
                events_after_boss[str(ev['after_boss'])].append(ev)
                continue
            ez = int(ev.get('zid', 0))
            events_by_zid[ez if ez in ch_zids else 0].append(ev)

        # Chapter 3 Official Interactive Architectural Master Map of Castelia City (All 5 Piers, 4 Radial Streets, Buildings & Harlequin Hunt!)
        if ch_id == 'ch-3':
            jump_html.append(
                '<a class="atlas-jump" href="#zone-32">'
                'Castelia City'
                '<span class="mt-c mt-ev">🏛11</span><span class="mt-c mt-st">🤡4</span><span class="mt-c mt-hi">⚓5</span></a>'
            )
            c_beats: list[str] = _weave_story_beats(
                stages_by_zid.get(32, []),
                dossiers_by_zid.get(32, []),
                scripted_by_zid.get(32, []),
                gifts_by_zid.get(32, []),
                tips=tips_by_zid.get(32, []),
                unattached_gifts_first=False,
            )
            if trade_pages_by_zid.get(32):
                c_beats.extend(render_trade_page(tp) for tp in trade_pages_by_zid[32])
            elif trades_by_zid.get(32):
                c_beats.append(f'<div class="tr-grid">{"".join(render_trade_card(tr) for tr in trades_by_zid[32])}</div>')
            c_beats_html = f'<div class="area-beat-stack">{"".join(c_beats)}</div>' if c_beats else ''

            castelia_dir = [
                ('B1', 'Castelia City Gym (Burgh)',          'Gym Street (East Side) · Cap Lv 24, Mega Scizor → Scizorite!'),
                ('B2', 'Medal Office / Massage / Amanita',   'Gym Street (West Side) · 1F Massage Girl · 2F Medal Office (🤡 #1) · 3F Amanita (Ch. 10 HA Eevee!)'),
                ('B3', 'Secret Underground Game Corner',     'Narrow Street (West Side) · Slots & Coin Case → Clefablite (10,000 Coins)'),
                ('B4', 'Café Sonata & Narrow Street Alley',  'Narrow Street (East Side) · TM70 Flash, Black Glasses, Meowthite G & Meloetta Relic Song'),
                ('B5', 'Casteliacone Stand',                 'Mode Street (West Side) · ₽100 status-cure Casteliacones'),
                ('B6', 'Studio Castelia (Art Gallery)',      'Mode Street (East Side) · Show requested type for daily Berries'),
                ('B7', 'GAME FREAK HQ (22F)',                'Castelia Street (East Side) · Game Director, Morimoto, Nishino & Pippa (Pikachunite G!)'),
                ('W1', 'Passerby Analytics HQ — 🤡 #2',      'South Waterfront (Between Gym St & Narrow St) · Talk to Harlequin inside!'),
                ('W2', 'Battle Company (47F/55F) — 🤡 #3',   'South Waterfront (Between Narrow St & Mode St) · Harlequin in Lobby + 47F/55F → 🎁 Exp. Share!'),
                ('W3', 'Pokémon Center & PokéMart',          'South Waterfront (Between Mode St & Castelia St) · Heal & restock'),
                ('N1', 'Name Rater & Mr. Lock (11F)',        'North Boulevard (West Side above Central Plaza) · Rename Pokémon'),
                ('N2', 'Pokémon Fanatic — 🎁 Eviolite!',     'North Boulevard (East Side above Central Plaza) · 1F Eviolite (40+ Dex seen) · 47F Badge Expert'),
                ('N3', 'Route 4 North Gate — 🤡 Check-In',  'North End of North Boulevard · Bianca gifts Dowsing Machine + Harlequin check-in → Route 4!'),
                ('SKY', 'Skyarrow Bridge Gate — 🤡 Check-In', 'Far East of Waterfront · Harlequin check-in inside gate · Opens Postgame → Pinwheel Forest!'),
            ]
            castelia_piers = [
                ('P1', 'Liberty Pier (Far West · Gym St)',   'Postgame boats → Liberty Garden (Victini), Flower Paradise (Shaymin), Faraway Island (Mew)'),
                ('P2', 'Unity Pier (2nd · Narrow St)',       'Unity Tower ferry dock'),
                ('P3', 'Prime Pier (Center · Mode St)',      'Virbank City Ferry arrival dock & Harlequin Hunt start on promenade'),
                ('P4', 'Cruise Dock (4th · Castelia St)',    'Royal Unova evening trainer cruise'),
                ('P5', 'Thumb Pier (Far East) → Sewers!',    '⬇️ Stairs down to Castelia Sewers (Safety Goggles, Fire Stone & Castelia Park!) · East to Skyarrow Bridge'),
            ]
            # The schematic and its key share a single set of doors. A gate
            # always opens its own room before either exit is offered.
            city_doors = {
                'B1': 29, 'B2': 56, 'B3': 632, 'B4': 53, 'B6': 43, 'B7': 47,
                'W1': 42, 'W2': 44, 'W3': 41, 'N1': 49, 'N2': 58, 'N3': 51,
                'SKY': 252, 'P4': 52,
            }
            city_links = {'P1': 'leg-494-0', 'P3': 'zone-448', 'P5': 'zone-495'}
            city_titles = {r[0]: r[1] for r in castelia_dir + castelia_piers}
            missing = set(city_doors.values()) - {im['zid'] for im in interiors_by_parent.get(32, [])}
            if missing:
                raise ValueError(f'Missing Castelia interiors {sorted(missing)}. Run render_all_maps.py --pins-only.')

            def _city_action(code: str) -> str:
                if code in city_doors:
                    return f'openInteriorMap({city_doors[code]})'
                if code in city_links:
                    return f"scrollToMapTarget('{city_links[code]}')"
                return ''

            def _city_node(code: str) -> str:
                action = _city_action(code)
                attrs = ''
                if action:
                    label = html.escape(city_titles[code])
                    attrs = f' role="button" tabindex="0" data-keyboard-action aria-label="{label}" onclick="{action}"'
                return f'<g class="cm-node" data-cid="{code}"{attrs}>'

            def _c_dir_row(code: str, title_s: str, sub_s: str) -> str:
                action = _city_action(code)
                attrs = f'class="ak-row ak-jump" onclick="{action}"' if action else 'class="ak-row"'
                title = f'<b>{html.escape(title_s)}</b>'
                if action:
                    title = f'<span class="ak-link">{title}</span>'
                return (
                    f'<div {attrs} onmouseenter="hiCastelia(\'{code}\',true)" onmouseleave="hiCastelia(\'{code}\',false)">'
                    f'<span class="ak-code" style="background:{CASTELIA_COLORS[code]};color:white">{html.escape(code)}</span>'
                    f'<div>{title}<span class="ak-sub">{html.escape(sub_s)}</span></div></div>'
                )
            c_key_html = (
                '<div class="ak-sec"><div class="ak-hdr">🏛 Buildings &amp; landmarks</div>'
                + ''.join(_c_dir_row(*r) for r in castelia_dir) + '</div>'
                '<div class="ak-sec"><div class="ak-hdr">⚓ Waterfront piers · West to east</div>'
                + ''.join(_c_dir_row(*r) for r in castelia_piers) + '</div>'
            )
            castelia_svg = render_castelia(_city_node)
            puzzles_html = (
                '<div class="castelia-puzzles">'
                '<div class="cp-box cp-clown">'
                '<div class="cp-hdr">🤡 Castelia Clown Hunt</div>'
                '<ol class="cp-steps">'
                '<li><b>Start on the South Waterfront (<code>🤡 START</code>):</b> Right as you exit Prime Pier from the Virbank Ferry, talk to the Harlequin on the waterfront promenade. He immediately gifts you the <b>Bicycle</b> and challenges you to find 3 hidden Harlequins!</li>'
                '<li><b>Clown #1 — The Medal Office (<code>B2</code>, 2F):</b> Head north up <b>Gym Street</b> (far west avenue), enter the building directly across from Castelia Gym (1F has the Massage Girl), ride the elevator to <b>2F Medal Office</b>, and speak to the Harlequin! (3F is Amanita &amp; Fennel’s Lab.)</li>'
                '<li><b>Clown #2 — Passerby Analytics HQ (<code>W1</code>):</b> Ride along the South Waterfront (between Gym Street and Narrow Street), step inside <b>Passerby Analytics HQ</b>, and talk to the Harlequin inside.</li>'
                '<li><b>Clown #3 — Battle Company (<code>W2</code>):</b> Continue slightly east on the South Waterfront (between Narrow Street and Mode Street) — talk to the Harlequin in the 1F Lobby (and ride the elevator to 47F/55F to beat the Clerks and claim the <b>Exp. Share</b>!).</li>'
                '<li><b>Claim Your Reward:</b> Return to the starting Harlequin on the South Waterfront (<code>🤡 START</code>) — or speak to the Harlequin inside <b>Skyarrow Bridge Gate (<code>SKY</code>)</b> or <b>Route 4 Gate (<code>N3</code>)</b> — to check off 0 remaining locations and collect your <b>Rare Candy</b>!</li>'
                '</ol></div>'
                '<div class="cp-box cp-gym">'
                '<div class="cp-hdr">🕸 Castelia Gym Maze (<code>B1</code>)</div>'
                '<ol class="cp-steps">'
                '<li>Ride the middle cocoon to 2F, then take the right one to 3F.</li>'
                '<li>Jack’s cocoon drops you back to 1F. Enter Gary’s cocoon from the right, then the west cocoon from the left.</li>'
                '<li><a href="#zone-29" class="ak-link">Follow the five rides to Burgh →</a></li>'
                '</ol></div>'
                '</div>'
            )
            spreads_html.append(
                '<article class="route-spread" id="zone-32" data-zid="32">'
                '<div class="rs-main-sec">'
                '<div class="rs-hdr"><div class="rs-hdr-left">'
                '<h4 class="rs-title">Castelia City — Street Map</h4>'
                '<span class="rs-chips"><span class="mt-c mt-ev">🏛14</span><span class="mt-c mt-st">🤡6</span><span class="mt-c mt-hi">⚓5</span></span>'
                '</div></div>'
                '<div class="rs-body">'
                '<div class="atlas-stage-col cm-stage">'
                '<button type="button" class="cm-zoom" aria-pressed="false" aria-label="Magnify Castelia map" '
                'onclick="toggleCasteliaZoom(this)"><span aria-hidden="true"></span></button>'
                f'<div class="cm-canvas">{castelia_svg}</div></div>'
                f'<div class="atlas-key">{c_key_html}</div>'
                '</div>'
                f'{render_map_interior_trainers(32)}'
                '</div>'
                f'{puzzles_html}'
                f'{c_beats_html}'
                '</article>'
            )

        def area_story(zid: int) -> list[str]:
            return _weave_story_beats(
                stages_by_zid.get(zid, []),
                dossiers_by_zid.get(zid, []),
                scripted_by_zid.get(zid, []),
                gifts_by_zid.get(zid, []),
                tips=tips_by_zid.get(zid, []),
                events=events_by_zid.get(zid, []),
                unattached_gifts_first=True,
            )

        for mm in cmaps:
            zid = int(mm['zid'])
            is_join_avenue = (ch_id == 'ch-4' and zid == 490)
            pins = mm.get('pins', [])
            ne = sum(1 for p in pins if p['k'] == 'event')
            ns = sum(1 for p in pins if p['k'] in ('static', 'gift', 'trade'))
            nt = sum(1 for p in pins if p['k'] == 'trainer')
            ni = sum(1 for p in pins if p['k'] == 'item')
            nh = sum(1 for p in pins if p['k'] == 'hidden')
            nl = sum(1 for p in pins if p['k'] == 'later')
            ng = sum(1 for p in pins if p['k'] == 'grotto')
            nb_int = sum(1 for p in pins if p['k'] == 'interior')
            chips = []
            if ne: chips.append(f'<span class="mt-c mt-ev">⚡{ne}</span>')
            if ns: chips.append(f'<span class="mt-c mt-st">★{ns}</span>')
            if ni: chips.append(f'<span class="mt-c mt-it">●{ni}</span>')
            if nh: chips.append(f'<span class="mt-c mt-hi">✦{nh}</span>')
            if nl: chips.append(f'<span class="mt-c mt-lt" title="Return later with HM">🌊{nl}</span>')
            if nt: chips.append(f'<span class="mt-c mt-tr">⚔{nt}</span>')
            if ng: chips.append(f'<span class="mt-c mt-gr">🌿{ng}</span>')
            if nb_int: chips.append(f'<span class="mt-c mt-bd" title="Buildings with interior maps">🏠{nb_int}</span>')
            chips_str = ''.join(chips)

            def _short_jump_title(raw_t: str) -> str:
                s = re.sub(r'\s*\((?:Past|Floccesy|Before|Surf|After|Originally)[^)]*\)', '', raw_t).strip()
                s = s.replace(' — South Riverbank & Cave of Being', ' — South Riverbank')
                s = s.replace(' — Upper Waterfall Plateau & Shrine Approach', ' — Upper')
                s = s.replace(' — Lower Bridges & Trails', ' — Lower')
                return s

            jump_chips_str = (
                f'{chips_str}<span class="mt-c mt-ev">🏬8 Shops</span>'
                if is_join_avenue else chips_str
            )
            jump_html.append(
                f'<a class="atlas-jump" href="#zone-{zid}">'
                f'{html.escape(_short_jump_title(mm["title"]))}{jump_chips_str}</a>'
            )

            # Build all numbered pins directly in HTML (hydrated map image via data-map)
            pins_html = []
            leaders_svg: list[str] = []
            for idx, p in enumerate(pins):
                k = p['k']
                lbl = _clean_pin_txt(p.get('l', ''))
                code = p.get('c', '')
                tag = f'<span class="ap-tag">{html.escape(lbl)}</span>' if k not in ('warp', 'trainer') else ''
                if k == 'event':
                    pcls, inner = 'atlas-pin ap-event', html.escape(code or 'E') + tag
                elif k in ('static', 'gift', 'trade'):
                    pcls, inner = 'atlas-pin ap-special', html.escape(code or ('🤝' if k == 'trade' else '★')) + tag
                elif k == 'trainer':
                    pcls, inner = 'atlas-pin ap-trainer', html.escape(code or p.get('d') or 'T')
                elif k == 'item':
                    pcls, inner = 'atlas-pin ap-item', html.escape(code or '●') + tag
                elif k == 'hidden':
                    pcls, inner = 'atlas-pin ap-hidden', html.escape(code or 'H') + tag
                elif k == 'later':
                    pcls, inner = 'atlas-pin ap-later', html.escape(code or '🌊') + tag
                elif k == 'postgame':
                    pcls, inner = 'atlas-pin ap-postgame', html.escape(code or '🔒') + tag
                elif k == 'grotto':
                    pcls, inner = 'atlas-pin ap-grotto', html.escape(code or 'G')
                elif k == 'interior':
                    pcls, inner = 'atlas-pin ap-interior', html.escape(code or 'B') + tag
                else:
                    pcls, inner = 'atlas-pin ap-warp', html.escape(lbl)
                pin_click = ''
                # Shared runtime handler keeps map markers + Atlas Key legend in sync
                # (gifts, grottos, events, items, warps, interiors…).
                _pin_action = False
                if k == 'interior' and p.get('iz'):
                    _pin_action = True
                elif k == 'trainer' and int(p.get('id', 0)) > 0:
                    _pin_action = True
                elif k == 'event' and (p.get('ea') or ('battle:' in lbl.lower())):
                    _pin_action = True
                elif k in ('static', 'gift', 'trade', 'grotto'):
                    _pin_action = True
                elif k in ('item', 'hidden', 'later', 'postgame'):
                    _pin_it = p.get('it') or (p['its'][0][1] if p.get('its') and len(p['its']) and len(p['its'][0]) > 1 else '')
                    if _pin_it:
                        _pin_ik = norm_key(_pin_it)
                        referenced_items_norm.add(_pin_ik)
                        pin_click = f' data-item-link="{html.escape(_pin_ik)}"'
                        _pin_action = True
                elif k == 'warp':
                    th_w = p.get('th') or (f'zone-{int(p["tz"])}' if p.get('tz') else '')
                    if th_w or p.get("iz"):
                        _pin_action = True
                if _pin_action:
                    pin_click += f' onclick="event.stopPropagation();jumpToAtlasPin({zid},{idx},event)"'
                px_s, py_s = float(p['x']), float(p['y'])
                if k == 'warp':
                    px_s = round(max(2.0, min(98.0, px_s)), 2)
                    py_s = round(max(3.0, min(97.0, py_s)), 2)
                else:
                    px_s = round(max(3.0, min(97.0, px_s)), 2)
                    py_s = round(max(3.5, min(96.5, py_s)), 2)
                # Draw crisp non-scaling SVG leader line + true circular HTML anchor dot whenever pin was separated from its true tile
                ax_p = p.get('ax', px_s)
                ay_p = p.get('ay', py_s)
                show_ld = bool(p['ld']) if 'ld' in p else (((px_s - ax_p) ** 2 + (py_s - ay_p) ** 2) ** 0.5 >= 1.1)
                lk = 'special' if k in ('static', 'gift', 'trade') else ('later' if k == 'postgame' else k)
                if show_ld:
                    leaders_svg.append(
                        f'<g class="al-seg al-{lk}" data-pi="{idx}">'
                        f'<line class="al-bg" x1="{ax_p}" y1="{ay_p}" x2="{px_s}" y2="{py_s}" vector-effect="non-scaling-stroke"/>'
                        f'<line class="al-fg" x1="{ax_p}" y1="{ay_p}" x2="{px_s}" y2="{py_s}" vector-effect="non-scaling-stroke"/>'
                        f'</g>'
                    )
                    pins_html.append(f'<span class="al-dot-pin al-{lk}" data-pi="{idx}" style="left:{ax_p}%;top:{ay_p}%"></span>')
                pins_html.append(
                    f'<div class="{pcls}" data-pi="{idx}" data-ax="{ax_p}" data-ay="{ay_p}" data-lk="{lk}" style="left:{px_s}%;top:{py_s}%" '
                    f'onmouseenter="showAtlasTip(event,pinTooltipHtml(getActiveMapPins(\'{zid}\')[{idx}],{zid}))" '
                    f'onmousemove="moveAtlasTip(event)" onmouseleave="hideAtlasTip()"{pin_click}>{inner}</div>'
                )
            leaders_html = (
                f'<svg class="atlas-leaders" viewBox="0 0 100 100" preserveAspectRatio="none">{"".join(leaders_svg)}</svg>'
            ) if leaders_svg else ''

            # Build complete numbered Official Map Key directly in HTML (100% Cmd+F searchable!)
            def _key_row(p: dict, idx: int, bg_col: str, fg_col: str, sub_txt: str = '', href: str = '', onclick_js: str = '', trk_key: str = '', trk_group: str = '') -> str:
                lbl_c = _clean_pin_txt(p.get('l', ''))
                code_c = p.get('c', '')
                ic = ''
                item_attr = ''
                grp_attr = f' data-trk-group="{html.escape(trk_group)}"' if trk_group else ''
                cb_html = (
                    f'<input type="checkbox" class="trk-cb" data-trk="{html.escape(trk_key)}"{grp_attr} '
                    f'data-mp="{zid}:{idx}" title="Mark as obtained / completed" onclick="event.stopPropagation()">'
                ) if trk_key else ''
                badge = f'<span class="ak-code" style="background:{bg_col};color:{fg_col}">{html.escape(code_c)}</span>' if code_c else ''
                if p.get('its') and len(p['its']) > 1:
                    # Bundled multi-item NPC spot: render each item with its own clickable modal link & icon!
                    parts_b = []
                    for blbl, bit in p['its']:
                        bik = norm_key(bit) if bit else ''
                        if bik:
                            referenced_items_norm.add(bik)
                        bic = f'<img class="ak-ic" data-item="{bik}" src="{BLANK_GIF}" width="24" height="24" decoding="async" alt="">' if (bik and item_icon_cache.get(bik)) else ''
                        if bik:
                            parts_b.append(f'<span class="clk-inline ak-bitem" data-item-link="{html.escape(bik)}">{bic}<b>{html.escape(_clean_pin_txt(blbl))}</b></span>')
                        else:
                            parts_b.append(f'<b>{html.escape(_clean_pin_txt(blbl))}</b>')
                    sub_el = f'<span class="ak-sub">{html.escape(_clean_pin_txt(sub_txt))}</span>' if sub_txt else ''
                    return (
                        f'<div class="ak-row" onmouseenter="hiZonePin({zid},{idx},true)" '
                        f'onmouseleave="hiZonePin({zid},{idx},false)">'
                        f'{badge}<div class="ak-bundle">{" · ".join(parts_b)}{sub_el}</div>{cb_html}</div>'
                    )
                if p['k'] in ('item', 'hidden', 'later', 'postgame') and p.get('it'):
                    ik = norm_key(p['it'])
                    referenced_items_norm.add(ik)
                    item_attr = f' data-item-link="{html.escape(ik)}"'
                    if item_icon_cache.get(ik):
                        ic = f'<img class="ak-ic" data-item="{ik}" src="{BLANK_GIF}" width="24" height="24" decoding="async" alt="">'
                click_attr = f' onclick="{onclick_js}"' if onclick_js else ''
                row_cls = 'ak-row ak-jump' if onclick_js else 'ak-row'
                title_el = f'<a class="ak-link" href="{href}"><b>{html.escape(lbl_c)}</b></a>' if href else (f'<span class="ak-link"><b>{html.escape(lbl_c)}</b></span>' if onclick_js else f'<b>{html.escape(lbl_c)}</b>')
                sub_el = f'<span class="ak-sub">{html.escape(_clean_pin_txt(sub_txt))}</span>' if sub_txt else ''
                return (
                    f'<div class="{row_cls}" onmouseenter="hiZonePin({zid},{idx},true)" '
                    f'onmouseleave="hiZonePin({zid},{idx},false)"{item_attr}{click_attr}>'
                    f'{badge}{ic}<div>{title_el}{sub_el}</div>{cb_html}</div>'
                )

            def _build_key_html(pins_src: list[dict], is_wide: bool = False) -> str:
                ev_p = [(p, i) for i, p in enumerate(pins_src) if p['k'] == 'event']
                sp_p = [(p, i) for i, p in enumerate(pins_src) if p['k'] in ('static', 'gift', 'trade')]
                it_p = [(p, i) for i, p in enumerate(pins_src) if p['k'] == 'item']
                hi_p = [(p, i) for i, p in enumerate(pins_src) if p['k'] == 'hidden']
                lt_p = [(p, i) for i, p in enumerate(pins_src) if p['k'] == 'later']
                pg_p = [(p, i) for i, p in enumerate(pins_src) if p['k'] == 'postgame']
                gr_p = [(p, i) for i, p in enumerate(pins_src) if p['k'] == 'grotto']
                tr_p_l = [(p, i) for i, p in enumerate(pins_src) if p['k'] == 'trainer']
                wp_p = [(p, i) for i, p in enumerate(pins_src) if p['k'] == 'warp']
                bd_p = [(p, i) for i, p in enumerate(pins_src) if p['k'] == 'interior']

                def _est_h(rows_subs: list[str]) -> float:
                    h = 1.3
                    for st in rows_subs:
                        s_len = len(st or '')
                        h += 1.0 + (0.85 if s_len > 0 else 0.0) + (0.9 * (s_len // 52))
                    return h

                kp: list[tuple[float, str]] = []
                if ev_p:
                    ev_key_rows = []
                    ev_subs = []
                    for p, i in ev_p:
                        ev_ea = str(p.get('ea', '')).strip()
                        ev_href = f'#{ev_ea}' if ev_ea else ''
                        ev_oc = f"event.preventDefault();scrollToMapTarget('{html.escape(ev_ea)}')" if ev_ea else ''
                        sub_e = p.get('s', '')
                        ev_subs.append(sub_e)
                        ev_tk, ev_tg = _event_anchor_trk(ev_ea)
                        ev_key_rows.append(_key_row(p, i, '#f59e0b', '#0f172a', sub_e, href=ev_href, onclick_js=ev_oc, trk_key=ev_tk, trk_group=ev_tg))
                    kp.append((_est_h(ev_subs),
                        f'<div class="ak-sec"><div class="ak-hdr">⚡ Story Events &amp; Cutscenes ({len(ev_p)})</div>'
                        f'<div class="ak-rows">{"".join(ev_key_rows)}</div></div>'
                    ))
                if sp_p:
                    sp_key_rows = []
                    sp_subs = []
                    for p, i in sp_p:
                        sp_ea = str(p.get('ea', '')).strip()
                        sp_href = f'#{sp_ea}' if sp_ea else ''
                        sp_oc = (
                            f"event.preventDefault();scrollToMapTarget('{html.escape(sp_ea)}')"
                            if sp_ea else
                            f'event.preventDefault();jumpToAtlasPin({zid},{i})'
                        )
                        sub_s = p.get('s', '')
                        sp_subs.append(sub_s)
                        sp_key_rows.append(_key_row(
                            p, i, '#db2777', '#fff', sub_s,
                            href=sp_href, onclick_js=sp_oc, trk_key=f'mp:{zid}:{i}',
                        ))
                    kp.append((_est_h(sp_subs),
                        f'<div class="ak-sec"><div class="ak-hdr">⭐ Static, Gift &amp; Trade Pokémon ({len(sp_p)})</div>'
                        f'<div class="ak-rows">{"".join(sp_key_rows)}</div></div>'
                    ))
                if it_p:
                    it_p_ord = sorted(it_p, key=lambda x: (0, int(x[0].get('c', ''))) if str(x[0].get('c', '')).isdigit() else (1, x[1]))
                    it_subs = [p.get('s', '') for p, _ in it_p_ord]
                    kp.append((_est_h(it_subs),
                        f'<div class="ak-sec"><div class="ak-hdr">🔴 Item Pickups &amp; NPC Gifts ({len(it_p_ord)})</div>'
                        f'<div class="ak-rows">{"".join(_key_row(p, i, "#fef08a", "#0f172a", p.get("s", ""), trk_key=f"mp:{zid}:{i}") for p, i in it_p_ord)}</div></div>'
                    ))
                if hi_p:
                    hi_subs = [p.get('s') or 'Dowsing Machine' for p, _ in hi_p]
                    kp.append((_est_h(hi_subs),
                        f'<div class="ak-sec"><div class="ak-hdr">✦ Hidden Items — Dowsing Machine ({len(hi_p)})</div>'
                        f'<div class="ak-rows">{"".join(_key_row(p, i, "#0284c7", "#fff", p.get("s") or "Dowsing Machine", trk_key=f"mp:{zid}:{i}") for p, i in hi_p)}</div></div>'
                    ))
                if lt_p:
                    lt_rows = []
                    lt_subs = []
                    for p, i in lt_p:
                        hm_req = p.get('hm', 'Surf')
                        hm_ch = p.get('hc', '')
                        hid_note = 'Hidden (Dowsing Machine) · ' if p.get('ok') == 'hidden' else ''
                        sub_l = f'{hid_note}Requires {hm_req}' + (f' · Unlocks {hm_ch}' if hm_ch else '')
                        lt_subs.append(sub_l)
                        lt_rows.append(_key_row(p, i, '#0f766e', '#f0fdfa', sub_l, trk_key=f'mp:{zid}:{i}'))
                    kp.append((_est_h(lt_subs),
                        f'<div class="ak-sec ak-sec-later"><div class="ak-hdr ak-hdr-later">🌊 Return Later — Requires HM ({len(lt_p)})</div>'
                        f'<div class="ak-rows">{"".join(lt_rows)}</div></div>'
                    ))
                if pg_p:
                    pg_subs = [f'Unlocks {p.get("unlock", "Postgame (Ch. 10)")}' for p, _ in pg_p]
                    pg_rows = [_key_row(p, i, '#4338ca', '#eef2ff', f'Unlocks {p.get("unlock", "Postgame (Ch. 10)")}', trk_key=f'mp:{zid}:{i}') for p, i in pg_p]
                    if all('badge' in str(p.get('unlock', '')).lower() for p, _ in pg_p):
                        pg_title = '🔒 Return Later — Badge / Story Unlock'
                    elif all(not str(p.get('l', '')).lower().startswith(('static:', 'gift:')) for p, _ in pg_p):
                        pg_title = '🔒 Return Later — Postgame Unlock'
                    else:
                        pg_title = '🔒 Return Later — Postgame / Climax Unlocks'
                    kp.append((_est_h(pg_subs),
                        f'<div class="ak-sec ak-sec-pg"><div class="ak-hdr ak-hdr-pg">{pg_title} ({len(pg_p)})</div>'
                        f'<div class="ak-rows">{"".join(pg_rows)}</div></div>'
                    ))
                if gr_p:
                    _zone_gr_map = {
                        445: (0,), 329: (1,), 385: (2,), 331: (3, 5), 387: (4,),
                        37002: (6, 13), 337: (7,), 348: (8,), 232: (9,), 154: (10,),
                        321: (11, 18), 376: (12, 19), 15502: (14,), 474: (15,), 475: (16,), 319: (17,),
                    }
                    _z_gids = _zone_gr_map.get(int(zid), ())
                    gr_rows_html = []
                    for _gi, (p, i) in enumerate(gr_p):
                        _gr_href = f'#grotto-{_z_gids[min(_gi, len(_z_gids) - 1)]}' if _z_gids else '#app-grottos'
                        gr_rows_html.append(_key_row(p, i, '#7c3aed', '#fff', 'Jump to Appendix B for HA Spawns & Loot', _gr_href, trk_key=f'mp:{zid}:{i}'))
                    gr_subs = ['Jump to Appendix B for HA Spawns & Loot' for _ in gr_p]
                    kp.append((_est_h(gr_subs),
                        f'<div class="ak-sec"><div class="ak-hdr">🌿 Hidden Grottos ({len(gr_p)})</div>'
                        f'<div class="ak-rows">{"".join(gr_rows_html)}</div></div>'
                    ))
                if tr_p_l:
                    tr_key_rows = []
                    tr_subs = []
                    for p, i in tr_p_l:
                        ptid = int(p.get('id', 0))
                        tr_oc = f'event.preventDefault();event.stopPropagation();scrollToMapTrainer({zid},{ptid})' if ptid > 0 else ''
                        sub_t = f'{p.get("f", "SINGLE")} · {p.get("t", "")}'
                        tr_subs.append(sub_t)
                        tr_k = _trainer_trk_key(ptid) if ptid > 0 else ''
                        tr_key_rows.append(_key_row(p, i, '#dc2626', '#fff', sub_t, href='', onclick_js=tr_oc, trk_key=tr_k))
                    kp.append((_est_h(tr_subs),
                        f'<div class="ak-sec"><div class="ak-hdr">⚔ Overworld Trainers ({len(tr_p_l)})</div>'
                        f'<div class="ak-rows">{"".join(tr_key_rows)}</div></div>'
                    ))
                if bd_p:
                    bd_rows = []
                    bd_subs = []
                    for p, i in bd_p:
                        sub_b = (p.get('s') or 'Interior map') + ' · Open map →'
                        bd_subs.append(sub_b)
                        oc_b = f'event.preventDefault();openInteriorMap({int(p.get("iz", 0))})'
                        bd_rows.append(_key_row(p, i, '#0e7490', '#ecfeff', sub_b, onclick_js=oc_b))
                    kp.append((_est_h(bd_subs),
                        f'<div class="ak-sec"><div class="ak-hdr">🏠 Buildings &amp; Interiors ({len(bd_p)})</div>'
                        f'<div class="ak-rows">{"".join(bd_rows)}</div></div>'
                    ))
                if wp_p:
                    wp_rows = []
                    wp_subs = []
                    for p, i in wp_p:
                        if p.get('iz'):
                            wp_subs.append('Open gate map →')
                            wp_rows.append(_key_row(p, i, '#065f46', '#ecfdf5', wp_subs[-1], '', onclick_js=f'jumpToAtlasPin({zid},{i},event)'))
                            continue
                        th_w = p.get('th') or (f'zone-{int(p["tz"])}' if p.get('tz') else '')
                        tl_w = p.get('tl', '')
                        sub_w = f'Jump to {tl_w} →' if tl_w else ('Jump to Gym Leader Guide →' if th_w.startswith('boss-') else ('Jump to map →' if th_w else ''))
                        if zid == 439 and th_w == 'zone-614':
                            sub_w = 'Opens after training at Alder’s house (Stage 1.4) →'
                        oc_w = f"event.preventDefault();scrollToMapTarget('{html.escape(th_w)}')" if th_w else ''
                        wp_subs.append(sub_w)
                        wp_rows.append(_key_row(p, i, '#065f46', '#ecfdf5', sub_w, f'#{th_w}' if th_w else '', onclick_js=oc_w))
                    kp.append((_est_h(wp_subs),
                        f'<div class="ak-sec"><div class="ak-hdr">➜ Connections &amp; Exits ({len(wp_p)})</div>'
                        f'<div class="ak-rows">{"".join(wp_rows)}</div></div>'
                    ))
                if not kp:
                    return ''
                if is_wide:
                    if len(kp) == 1:
                        return f'<div class="ak-cols ak-cols-1">{kp[0][1]}</div>'
                    tot_h = sum(h for h, _ in kp)
                    max_h = max(h for h, _ in kp)
                    n_cols = 2 if (len(kp) == 2 or tot_h <= 10.5 or max_h > tot_h * 0.54) else 3
                    cols: list[list[str]] = [[] for _ in range(n_cols)]
                    col_h = [0.0] * n_cols
                    for sec_i, (sh, s_html) in enumerate(kp):
                        target_c = 0 if sec_i == 0 else min(range(n_cols), key=lambda ci: col_h[ci])
                        cols[target_c].append(s_html)
                        col_h[target_c] += sh
                    active_cols = [c for c in cols if c]
                    return (
                        f'<div class="ak-cols" style="--ak-cols:{len(active_cols)}">'
                        + ''.join(f'<div class="ak-col">{"".join(c)}</div>' for c in active_cols)
                        + '</div>'
                    )
                return ''.join(s_html for _, s_html in kp)

            is_wide_map = (mm['w'] / max(1, mm['h'])) >= 1.70
            tr_p = [(p, i) for i, p in enumerate(pins) if p['k'] == 'trainer']
            if mm.get('var_pins') and mm.get('variants'):
                key_html = ''.join(
                    f'<div class="ak-var-pane{" active" if vi == 0 else ""}" data-vk="{html.escape(str(v["k"]))}">'
                    f'{_build_key_html(mm["var_pins"].get(str(v["k"]), pins), is_wide=is_wide_map)}'
                    f'</div>'
                    for vi, v in enumerate(mm['variants'])
                )
            else:
                key_html = _build_key_html(pins, is_wide=is_wide_map)

            # Attach this route/area's own Wild Encounter Table(s) directly inside its spread!
            map_eids: list[int] = []
            if int(mm.get('enc_id', -1)) >= 0:
                map_eids.append(int(mm['enc_id']))
            for ex_eid in MAP_EXTRA_ENCS.get(zid, []):
                if ex_eid not in map_eids:
                    map_eids.append(ex_eid)

            m_filter = set(mm['enc_methods']) if mm.get('enc_methods') else None
            route_enc_cards: list[str] = []
            for idx_e, eid in enumerate(map_eids):
                loc = enc_by_id.get(eid)
                if not loc:
                    continue
                raw_nm = loc.get('name') or ''
                disp_nm = (mm.get('enc_title') if (idx_e == 0 and mm.get('enc_title')) else (mm['title'] if (not raw_nm or raw_nm.startswith('Zone enc_')) else raw_nm))
                bt_anchor = f'#bt-z{mm.get("orig_zid", zid)}'
                card_h = render_encounter_card(
                    loc, display_title=disp_nm, uid_prefix=f'z{zid}-',
                    methods_filter=(m_filter if idx_e == 0 else None),
                    ch_id=ch_id, bt_href=bt_anchor,
                    exclude_species=(special_spread_plan.get('exclude_by_zid') or {}).get(zid),
                )
                if card_h:
                    route_enc_cards.append(card_h)
                    attached_eids.add(eid)

            enc_strip_html = ''
            if route_enc_cards:
                enc_strip_html = (
                    f'<div class="rs-enc-wrap">'
                    f'<div class="rs-enc-hdr">🌿 Wild Encounters — {html.escape(mm["title"])} '
                    f'({len(route_enc_cards)} {"Table" if len(route_enc_cards) == 1 else "Tables"})</div>'
                    f'<div class="rs-enc-grid">{"".join(route_enc_cards)}</div>'
                    f'</div>'
                )

            # Always-visible per-route Trainer Team Breakdown (brief, scannable, hover-linked to map pins!)
            route_tr_cards: list[str] = []
            seen_z_tids: set[int] = set()
            for p, pi in tr_p:
                tid = int(p.get('id', 0))
                if tid <= 0 or tid in seen_z_tids or tid in rendered_trainer_ids or tid in _scripted_story_tids:
                    continue
                seen_z_tids.add(tid)
                t_obj = all_tr_by_id.get(tid) or get_live_trainer(tid)
                if t_obj:
                    rendered_trainer_ids.add(tid)
                    route_tr_cards.append(render_trainer_row(t_obj, pin_code=p.get('c', ''), zid=zid, pin_idx=pi))
            route_tr_strip_html = ''
            if route_tr_cards:
                route_tr_strip_html = (
                    f'<div class="rs-tr-wrap">'
                    f'<div class="rs-tr-hdr">⚔ Route Trainers — {html.escape(mm["title"])} '
                    f'({len(route_tr_cards)} {"Trainer" if len(route_tr_cards) == 1 else "Trainers"} · Hover to highlight on map)</div>'
                    f'<div class="rs-tr-grid">{"".join(route_tr_cards)}</div>'
                    f'</div>'
                )

            # Assemble chronological area story beats, arrival gifts, dossiers, scripted cameos & trades RIGHT UNDER THIS AREA'S MAP!
            # Weaves each stage directly with any dossiers, scripted encounters, and gifts tagged via `after_stage`,
            # while keeping unattached arrival gifts (e.g. Starter Choice) ahead of unattached battles!
            # The opening of Chapter 13 spans both floors. Weave it once both maps exist.
            area_beats = [] if zid == 1207 else area_story(zid)
            if trade_pages_by_zid.get(zid):
                area_beats.extend(render_trade_page(tp) for tp in trade_pages_by_zid[zid])
            elif trades_by_zid.get(zid):
                area_beats.append(
                    f'<div class="tr-grid">{"".join(render_trade_card(tr) for tr in trades_by_zid[zid])}</div>'
                )
            for ib_slug in _INLINE_BOSSES_AFTER_ZID.get(zid, []):
                if ib_slug not in rendered_boss_slugs:
                    rendered_boss_slugs.add(ib_slug)
                    if ib_slug in stage_before_boss:
                        area_beats.append(render_walkthrough_stage_card(stage_before_boss[ib_slug]))
                    g_lead_i = render_gym_interior_card(ib_slug)
                    if g_lead_i:
                        area_beats.append(g_lead_i)
                    area_beats.append(render_boss_spread(ib_slug))
                    if dossiers_after_boss.get(ib_slug) or scripted_after_boss.get(ib_slug) or events_after_boss.get(ib_slug):
                        area_beats.extend(_weave_story_beats(
                            [],
                            dossiers_after_boss.get(ib_slug, []),
                            scripted_after_boss.get(ib_slug, []),
                            [],
                            events=events_after_boss.get(ib_slug, []),
                            unattached_gifts_first=False,
                        ))
            area_beats_html = (
                f'<div class="area-beat-stack">{"".join(area_beats)}</div>'
            ) if area_beats else ''

            enc_badge = ''
            var_bar_html = ''
            if mm.get('variants'):
                v_btns = ''.join(
                    f'<button type="button" class="atlas-var-btn{" active" if vi == 0 else ""}" data-vk="{html.escape(v["k"])}" '
                    f'onclick="setAtlasVariant({zid},{js_str_attr(v["k"])},this)">{html.escape(v["l"])}</button>'
                    for vi, v in enumerate(mm['variants'])
                )
                var_bar_html = f'<div class="atlas-var-bar"><span class="atlas-var-lbl">🗺 Map Variant:</span>{v_btns}</div>'
            zone_note_html = ''
            if zid == 500:
                zone_note_html = (
                    '<div class="atlas-note-bar">'
                    '🔒 <b>Access &amp; Unlock Timing:</b> Reached <i>only</i> via the stairs inside <b>Castelia Sewers</b> (Warp 1). '
                    'Blocked by NPC at Sewer Pin <code>E2</code> while paired with Hugh — <b>opens immediately after beating Team Plasma in Castelia Sewers</b> (before Burgh!). '
                    'Grass encounters &amp; <b>Miracle Seed</b> are available right away; <b>Pidgeotite</b> (<code>🔒1</code>) unlocks <b>after defeating Burgh (Insect Badge)</b>.'
                    '</div>'
                )
            elif mm.get('split_note'):
                zone_note_html = f'<div class="atlas-note-bar">{mm["split_note"]}</div>'
            map_ar = mm['w'] / max(1, mm['h'])
            rs_body_style = ''
            if map_ar >= 3.2:
                rs_body_cls = 'rs-body rs-body-wide rs-body-pano'
            elif map_ar >= 1.70:
                rs_body_cls = 'rs-body rs-body-wide'
            elif map_ar >= 1.15:
                rs_body_cls = 'rs-body rs-body-land'
            else:
                rs_body_cls = 'rs-body rs-body-port'
                _port_w = max(230, min(680, int(round(min(mm['w'], 720 * map_ar))) + 4))
                rs_body_style = f' style="--port-w:{_port_w}px"'
            pano_hint = ''
            spread_cls = 'route-spread ja-spread' if is_join_avenue else 'route-spread'
            main_sec_attr = ' id="join-avenue"' if is_join_avenue else ''
            card_title_html = (
                'Join Avenue — Player-Run Shopping Mall &amp; Training Hub'
                if is_join_avenue else html.escape(mm['title'])
            )
            card_chips_html = chips_str
            if is_join_avenue:
                rs_body_cls += ' ja-rs-body'
            pano_open = '<div class="pano-track">' if map_ar >= 3.2 else ''
            spread_card_html = (
                f'<article class="{spread_cls}" id="zone-{zid}" data-zid="{zid}">'
                f'<div class="rs-main-sec"{main_sec_attr}>'
                f'<div class="rs-hdr">'
                f'<div class="rs-hdr-left">'
                f'<h4 class="rs-title">{card_title_html}</h4>'
                f'{enc_badge}'
                f'<span class="rs-chips">{card_chips_html}</span>'
                f'</div>'
                f'</div>'
                f'{var_bar_html}'
                f'{zone_note_html}'
                f'<div class="{rs_body_cls}"{rs_body_style}>'
                f'<div class="atlas-stage-col">'
                f'{pano_hint}'
                f'{pano_open}'
            )
            ja_right_html = ''
            ja_tips_html = ''
            if is_join_avenue:
                ja_right_html = (
                    '<div class="ja-body" id="join-avenue-hub">'
                    '<div class="ja-intro">'
                    '<p>As you walk north out of <b>Route 4</b> toward <b>Nimbasa City</b>, the Avenue’s owner immediately appoints you as <b>Manager of Join Avenue</b>. '
                    'Talk to visitors strolling through the concourse to <b>Invite</b> them to open up to <b>8 custom shops</b>, or <b>Recommend</b> an existing shop to raise both that shop’s <b>Rank (1 to 10)</b> and your overall <b>Avenue Rank</b>. '
                    'Even playing <b>100% offline</b>, fresh NPC fans arrive every single day (scaling up to <b>8 daily visitors</b> as you collect Badges and climb Avenue Ranks), and after entering the Hall of Fame, Unova’s <b>Gym Leaders</b> visit for a massive <b>+1,000 Popularity</b> boost!</p>'
                    '</div>'
                    '<div class="ja-grid">'
                    '<div class="ja-shop" style="--ja-c:#dc2626"><div class="ja-shop-hdr"><span class="ja-shop-ico">🥋</span><b>Dojo</b><span class="ja-tag">EVs &amp; Levels</span></div>'
                    '<p>Train exact <b>EV spreads</b> (+4 to +64 EVs per course) and quick <b>Level-Up</b> sessions for Pokédollars—great for fine-tuning Challenge Mode teams! <i>(Moves skipped by Dojo leveling can be relearned anytime in Mistralton City.)</i></p></div>'
                    '<div class="ja-shop" style="--ja-c:#059669"><div class="ja-shop-hdr"><span class="ja-shop-ico">🥚</span><b>Nursery</b><span class="ja-tag">Postgame</span></div>'
                    '<p>Unlocks right after entering the <b>Hall of Fame</b>. Drop Pokémon Eggs into Warm/Hot Incubators to cut thousands of hatching steps down to a single walk—hands-down the fastest Egg hatcher in Gen 5.</p></div>'
                    '<div class="ja-shop" style="--ja-c:#2563eb"><div class="ja-shop-hdr"><span class="ja-shop-ico">🛒</span><b>Market</b><span class="ja-tag">PP Up &amp; Deals</span></div>'
                    '<p>Sells discounted daily multipacks of healing items and Poké Balls—and once upgraded to high ranks (Rank 7–10), stocks scarce <b>PP Ups</b>, <b>PP Maxes</b>, <b>Max Revives</b>, and <b>Sacred Ash</b>.</p></div>'
                    '<div class="ja-shop" style="--ja-c:#d97706"><div class="ja-shop-hdr"><span class="ja-shop-ico">🎟</span><b>Raffle Shop</b><span class="ja-tag">Master Ball!</span></div>'
                    '<p>Claim a <b>free daily lottery ticket</b> every day per Raffle Shop! Prizes range from Berry Juice &amp; Ultra Balls up to <b>PP Max (3rd)</b>, <b>Rare Candy (2nd)</b>, and a <b>Master Ball (1st Prize)</b>.</p></div>'
                    '<div class="ja-shop" style="--ja-c:#16a34a"><div class="ja-shop-hdr"><span class="ja-shop-ico">🌺</span><b>Florist</b><span class="ja-tag">EV Berries</span></div>'
                    '<p>Stocks rare <b>EV-reducing Friendship Berries</b> (Pomeg, Kelpsy, Qualot, Hondew, Grepa, Tamato), Berry Mulch, and status Berries—essential for resetting stray story EVs without grinding.</p></div>'
                    '<div class="ja-shop" style="--ja-c:#7c3aed"><div class="ja-shop-hdr"><span class="ja-shop-ico">🏺</span><b>Antique Shop</b><span class="ja-tag">Stones &amp; Fossils</span></div>'
                    '<p>Buy Dusty Boxes &amp; Hard Boxes and have them appraised immediately into <b>Evolutionary Stones</b>, <b>Color Shards</b>, <b>Fossils</b>, Nuggets, Heart Scales, and Rare Candies.</p></div>'
                    '<div class="ja-shop" style="--ja-c:#ea580c"><div class="ja-shop-hdr"><span class="ja-shop-ico">☕</span><b>Café</b><span class="ja-tag">Meals &amp; Happiness</span></div>'
                    '<p>Serve Pokémon-favorite meals that boost <b>Friendship</b> and raise specific <b>Base Stats (EVs)</b> simultaneously—at high ranks, Secret Menus grant huge bulk EV + Friendship gains.</p></div>'
                    '<div class="ja-shop" style="--ja-c:#db2777"><div class="ja-shop-hdr"><span class="ja-shop-ico">✂️</span><b>Beauty Salon</b><span class="ja-tag">Friendship</span></div>'
                    '<p>Haircuts and makeovers rapidly max <b>Friendship</b> (perfect for Eevee, Budew, Togepi, Buneary &amp; Golbat evolutions) while optionally lowering unwanted EVs.</p></div>'
                    '</div>'
                    '</div>'
                )
                ja_tips_html = (
                    '<div class="ja-tips-wrap">'
                    '<div class="ja-tips">'
                    '<div class="ja-tip-box"><div class="ja-tip-hdr">⭐ Recommended 8-Shop Lineup</div>'
                    '<ul><li><b>Early Story (Ch. 4–9):</b> Open a <b>Dojo</b>, <b>Market</b>, <b>Beauty Salon</b>, <b>Florist</b>, <b>Raffle Shop</b>, and <b>Antique Shop</b> so you have cheap Friendship, EV berries, stones, and a daily Master Ball roll all game.</li>'
                    '<li><b>Postgame Swap (Ch. 10+):</b> As soon as you enter the Hall of Fame, invite a <b>Nursery</b> into your 8th slot (or replace a duplicate) for instant Egg hatching.</li></ul></div>'
                    '<div class="ja-tip-box"><div class="ja-tip-hdr">📈 Fast Rank-Up &amp; Solo Play Tips</div>'
                    '<ul><li><b>Match Visitor Hints:</b> Listen to each fan’s dialogue before recommending—matching their desired shop grants <b>2× Popularity</b>! (Check your Office assistant at the north end to check Avenue Rank &amp; recruit helpers.)</li>'
                    '<li><b>Rank 15 Milestone:</b> Reaching <b>Avenue Rank 15</b> unlocks naming rights for your Avenue, a celebratory gift from the Owner, and lets your Office assistants help route visitors faster.</li></ul></div>'
                    '</div>'
                    '</div>'
                )
            right_col_html = (
                f'<div class="ja-side-col"><div class="atlas-key">{key_html}</div></div>'
                if is_join_avenue else f'<div class="atlas-key">{key_html}</div>'
            )
            interior_tr_html = render_map_interior_trainers(zid)
            spread_card_html += (
                f'<div class="atlas-viewport" style="--mw:{mm["w"]}px;--mh:{mm["h"]}px;--mar:{mm["w"]/max(1,mm["h"]):.6f}" title="Click map to open zoomed full-screen viewer" onclick="if(!event.target.closest(\'.atlas-pin\'))openAtlasZoomByZid({zid},\'{ch_id}\',event)">'
                f'<img class="atlas-img img-shimmer" data-map="{zid}" src="{_svg_placeholder(mm["w"], mm["h"])}" decoding="async" alt="{html.escape(mm["title"])}" width="{mm["w"]}" height="{mm["h"]}" style="aspect-ratio:{mm["w"]}/{mm["h"]}">'
                f'{leaders_html}{"".join(pins_html)}'
                f'</div>'
                f'{"</div>" if map_ar >= 3.2 else ""}</div>'
                f'{right_col_html}'
                f'</div>'
                f'{ja_right_html}'
                f'{ja_tips_html}'
                f'{enc_strip_html}'
                f'{route_tr_strip_html}'
                f'{interior_tr_html}'
                f'</div>'
                f'{area_beats_html}'
                f'</article>'
            )
            if zid in _MAP_UNLOCKS:
                stage, order = _MAP_UNLOCKS[zid]
                unlocked_maps[stage].append((order, spread_card_html))
            elif zid in pg_set:
                post_spreads_html.append(spread_card_html)
            else:
                spreads_html.append(spread_card_html)

        if 1207 in ch_zids:
            spreads_html[:0] = area_story(1207)

        # Chapter-finale beats (e.g., Alder's House -> Aspertia Gym -> Cheren, Virbank Gym, Secrets box)
        tail_parts: list[str] = _weave_story_beats(
            stages_by_zid.get(0, []),
            dossiers_by_zid.get(0, []),
            scripted_by_zid.get(0, []),
            gifts_by_zid.get(0, []),
            tips=tips_by_zid.get(0, []),
            events=events_by_zid.get(0, []),
            unattached_gifts_first=False,
        )
        if trade_pages_by_zid.get(0):
            tail_parts.extend(render_trade_page(tp) for tp in trade_pages_by_zid[0])
        elif trades_by_zid.get(0):
            tail_parts.append(f'<div class="tr-grid">{"".join(render_trade_card(tr) for tr in trades_by_zid[0])}</div>')
        sec_box = render_chapter_secrets_box(ch_id)
        if sec_box:
            tail_parts.append(sec_box)
        tail_html = f'<div class="ch-tail-beats">{"".join(tail_parts)}</div>' if tail_parts else ''

        return (
            f'<div class="atlas-box" id="atlas-{ch_id}" data-ch="{ch_id}">'
            # No decorative atlas-hdr banner — route spreads open directly.
            # Layer toggles live in each map's ⚙ menu (web: openMapLayerMenu).
            f'<div class="atlas-stack">{"".join(spreads_html)}</div>'
            f'</div>'
        ), attached_eids, tail_html, ''.join(post_spreads_html)

    # ------------------------------------------------------------------
    # Full Story Walkthrough & Upcoming Gift Pokémon Feature Page Renderers
    # ------------------------------------------------------------------
    n065_early = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/6/5')])
    mega_recs_early = parse_mega_table(bytes(n065_early.files[MEGA_TABLE_FILE_IDX]), lut)
    mega_by_sid_early: dict[int, list[dict]] = defaultdict(list)
    for _mr in mega_recs_early:
        mega_by_sid_early[_mr['species_id']].append(_mr)

    def _sbar_col(v: int) -> str:
        if v >= 120: return '#059669'
        if v >= 95: return '#16a34a'
        if v >= 75: return '#ca8a04'
        if v >= 55: return '#ea580c'
        return '#dc2626'

    def _stat_bars_html(pr: dict, pb: dict) -> str:
        rows = []
        for lbl, key in (('HP', 'hp'), ('Atk', 'atk'), ('Def', 'def'), ('SpA', 'spa'), ('SpD', 'spd'), ('Spe', 'spe')):
            v = pr[key]
            d = v - pb[key]
            ds = f' <em style="color:{"#15803d" if d > 0 else "#dc2626"};font-style:normal;font-size:10px">({d:+d})</em>' if d else ''
            pct = min(100, round(v / 180 * 100))
            rows.append(
                f'<div class="gp-srow"><b>{lbl}</b><span>{v}{ds}</span>'
                f'<div class="gp-strack"><div class="gp-sfill" style="width:{pct}%;background:{_sbar_col(v)}"></div></div></div>'
            )
        return ''.join(rows)

    # Decode compiled ROM trainers on demand (fallback for BB2 custom postgame/Johto story bosses)
    n091_rx_d = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/9/1')])
    n092_rx_d = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/9/2')])
    t2_rx_d = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/0/2')])
    rom_tr_nms = decode_gen5_text(bytes(t2_rx_d.files[382]))
    rom_tr_cls = decode_gen5_text(bytes(t2_rx_d.files[383]))

    def get_live_trainer(tid: int) -> dict | None:
        if tid in tr_by_id:
            return tr_by_id[tid]
        if tid >= len(n091_rx_d.files) or tid >= len(n092_rx_d.files):
            return None
        h = bytes(n091_rx_d.files[tid])
        p = bytes(n092_rx_d.files[tid])
        if len(h) < 4 or h[3] == 0:
            return None
        flags, tcls, bfmt, nmon = h[0], h[1], h[2], h[3]
        has_mv, has_it = bool(flags & 1), bool(flags & 2)
        esz = 8 + (2 if has_it else 0) + (8 if has_mv else 0)
        mons = []
        for mi in range(nmon):
            off = mi * esz
            if off + esz > len(p):
                break
            _iv, ab_byte = p[off], p[off + 1]
            lv, sp, fm = struct.unpack_from('<HHH', p, off + 2)
            cur = off + 8
            it_id = 0
            if has_it:
                it_id = struct.unpack_from('<H', p, cur)[0]
                cur += 2
            mvs = []
            if has_mv:
                for k in range(4):
                    mid = struct.unpack_from('<H', p, cur + k * 2)[0]
                    if 0 < mid < len(lut.move_names):
                        mvs.append(lut.move_names[mid])
            sp_nm = lut.species_names[sp] if sp < len(lut.species_names) else f'#{sp}'
            pidx_m = get_personal_entry_idx(n016_rx, sp, fm)
            pr_m = read_personal(bytes(n016_rx.files[pidx_m])) if pidx_m < len(n016_rx.files) else read_personal(bytes(n016_rx.files[sp]))
            ab_slot = (ab_byte >> 4) & 3
            ab_id = pr_m['ability_hidden'] if ab_slot == 3 else (pr_m['ability2'] if ab_slot == 2 else pr_m['ability1'])
            ab_nm = lut.ability_names[ab_id] if ab_id < len(lut.ability_names) else ''
            it_nm = lut.item_names[it_id] if 0 < it_id < len(lut.item_names) else ''
            mons.append({'species': sp_nm, 'form': fm, 'level': lv, 'ability': ab_nm, 'item': it_nm, 'moves': mvs})
        nm = rom_tr_nms[tid] if tid < len(rom_tr_nms) else f'Trainer #{tid}'
        cl = rom_tr_cls[tcls] if tcls < len(rom_tr_cls) else ''
        full_nm = f'{cl} {nm}'.strip() if (cl and not cl.startswith('⒆')) else nm
        return {'id': tid, 'name': full_nm, 'battle_format': bfmt, 'pokemon': mons}

    # Global Starter-Synced & Seasonal/Version Variant Trainer Groups (never render 3x/4x duplicate teams!)
    # Format: tuple of tids -> (kind, [(key, pill_label), ...])
    _STARTER_GROUPS: dict[tuple[int, int, int], str] = {
        (161, 162, 163): 'Rival Hugh #1 (Aspertia Lookout)',
        (166, 167, 168): 'Rival Hugh #2 (Floccesy Ranch)',
        (817, 818, 819): 'Trainer Shauna (Kalos Trio Cameo)',
        (588, 589, 590): 'Hugh (Tag Partner · Castelia Sewers)',
        (368, 369, 370): 'Hugh (Tag Partner · Plasma Frigate)',
        (378, 379, 380): 'Rival Hugh #4 (Undella Town)',
        (684, 685, 686): 'Rival Hugh #5 (Victory Road Finale)',
        (706, 707, 708): 'Bianca Postgame Rematch',
        (709, 710, 711): 'Cheren Postgame Rematch',
    }
    _STARTER_FIRST: dict[int, tuple[int, int, int]] = {g[0]: g for g in _STARTER_GROUPS}
    # Paired starter-variant encounters where TWO trainers both vary by your starter (e.g., Alder's House Seymour & Cassie!)
    _STARTER_PAIR_GROUPS: dict[int, tuple[tuple[int, int], tuple[int, int], tuple[int, int]]] = {
        169: ((169, 170), (747, 748), (749, 750)),  # Snivy: (169,170) · Tepig: (747,748) · Oshawott: (749,750)
    }
    _STARTER_KEYS = [('snivy', '🌿 Picked Snivy'), ('tepig', '🔥 Picked Tepig'), ('oshawott', '💧 Picked Oshawott')]
    # Only mutually-exclusive "fight one" variant groups (version, season, or pick-1 opponent).
    # Multi-battle gauntlets where you fight every trainer are NEVER tabbed—all teams render directly on the page!
    _LOCAL_VAR_GROUPS: dict[int, tuple[tuple[int, ...], str, list[tuple[str, str]]]] = {
        5:    ((5, 6), 'King N — Castle Dragon Showdown', [('b2', '⚡ Black 2 (Zekrom)'), ('w2', '🔥 White 2 (Reshiram)')]),
        782:  ((782, 783, 784, 785), 'King N — Seasonal Weather Rematches', [
            ('sp', '🌸 Spring Rain'), ('su', '☀️ Summer Sun'), ('au', '🍂 Autumn Sand'), ('wi', '❄️ Winter Snow'),
        ]),
        339:  ((339, 340), 'Heartbreaker Charles — Battle Format', [
            ('rot', '🔄 Rotation Battle (Lv 29)'), ('tri', '3️⃣ Triple Battle (Lv 22)'),
        ]),
        494:  ((494, 495, 496), 'Striaton Triplets — Choose One Brother', [
            ('chili', '🔥 Chili (Fire)'), ('cress', '💧 Cress (Water)'), ('cilan', '🌿 Cilan (Grass)'),
        ]),
        201:  ((201, 202), 'Boss Benga — Choose Facility Tier', [
            ('b70', '🏛 Challenge (Lv 70 · Latias)'), ('b80', '🏆 Apex (Lv 80 · Latios)'),
        ]),
    }
    _RIVAL_MILESTONE_SLUGS: dict[int, str] = {
        161: 'hugh-1', 166: 'hugh-2', 378: 'hugh-4', 684: 'hugh-5',  # hugh-3 = Driftveil PWT (tournament roster; dossier 'rival_slug')
        1083: 'silver-1', 1244: 'silver-2', 1260: 'silver-3',
    }
    # Non-opponent ally tag-partners (ROM CallTrainerMultiBattle partner slot: Hugh in Castelia Sewers 588–590 &
    # Plasma Frigate 368–370, Frigate Cheren, Reversal Bianca) & unused Lv 1 Colress dummy
    _NON_OPPONENT_TIDS = {581, 824, 825, 826, 371, 4, 588, 589, 590, 368, 369, 370}

    # Canonical Trainer Tracker Key Map:
    # - Milestone Bosses (Normal/Challenge) & Rival Milestones (Hugh #1-5, Silver #1-3) -> 'boss:{slug}'
    # - Starter-variant trainers (Shauna, Bianca, Cheren Rematch, Seymour, Cassie) -> 'tr:{canonical_tid}'
    # - Unova League R2 Normal/Challenge pairs -> 'tr:{normal_r2_tid}'
    # - Version-exclusive King N Castle (5/6) -> 'tr:5'
    # - Every other trainer -> 'tr:{tid}'
    _TR_TID_TO_KEY_MAP: dict[int, str] = {}
    for _bslug, _bch in boss_spec_by_slug.items():
        if _bch.get('normal_tid'):
            _TR_TID_TO_KEY_MAP[int(_bch['normal_tid'])] = f'boss:{_bslug}'
        if _bch.get('challenge_tid'):
            _TR_TID_TO_KEY_MAP[int(_bch['challenge_tid'])] = f'boss:{_bslug}'
    for _rtid_m, _rslug_m in _RIVAL_MILESTONE_SLUGS.items():
        _TR_TID_TO_KEY_MAP[int(_rtid_m)] = f'boss:{_rslug_m}'
    for _sg_tids in _STARTER_GROUPS:
        _rslug_sg = next((_RIVAL_MILESTONE_SLUGS[t] for t in _sg_tids if t in _RIVAL_MILESTONE_SLUGS), '')
        _canon_sg = f'boss:{_rslug_sg}' if _rslug_sg else f'tr:{_sg_tids[0]}'
        for _st in _sg_tids:
            if _canon_sg != f'tr:{_st}':
                _TR_TID_TO_KEY_MAP[int(_st)] = _canon_sg
    for _sp_pairs in _STARTER_PAIR_GROUPS.values():
        _canon_a, _canon_b = _sp_pairs[0]
        for _pa, _pb in _sp_pairs[1:]:
            _TR_TID_TO_KEY_MAP[int(_pa)] = f'tr:{_canon_a}'
            _TR_TID_TO_KEY_MAP[int(_pb)] = f'tr:{_canon_b}'
    for _r2_norm, _r2_chal in ((143, 777), (145, 778), (144, 779), (146, 780), (536, 781)):
        _TR_TID_TO_KEY_MAP[_r2_chal] = f'tr:{_r2_norm}'
    _TR_TID_TO_KEY_MAP[6] = 'tr:5'  # King N Castle B2/W2 version pair

    def _trainer_trk_key(tid: int) -> str:
        ti = int(tid)
        return _TR_TID_TO_KEY_MAP.get(ti, f'tr:{ti}')

    _EVENT_ANCHOR_TRK_EXPLICIT: dict[str, tuple[str, str]] = {
        'sd-hugh-pwt': ('boss:hugh-3', ''),
        'join-avenue-hub': ('ev:490:E1', ''),
        'sd-tr-342': ('sd:342', 'tr:342,tr:356'),
        'sd-tr-687': ('sd:687', 'tr:687,tr:688,tr:689'),
        'mb-tr-821': ('mb:821', 'tr:821,tr:820,tr:817'),
    }

    def _event_anchor_trk(ev_ea: str) -> tuple[str, str]:
        clean = str(ev_ea or '').lstrip('#').strip()
        if not clean:
            return ('', '')
        if clean in _EVENT_ANCHOR_TRK_EXPLICIT:
            return _EVENT_ANCHOR_TRK_EXPLICIT[clean]
        m_ev = re.match(r'^ev-(\d+)-(e\d+)$', clean, re.I)
        if m_ev:
            return (f'ev:{m_ev.group(1)}:{m_ev.group(2).upper()}', '')
        m_tr = re.match(r'^(?:sd|mb)-tr-(\d+)$', clean, re.I)
        if m_tr:
            return (_trainer_trk_key(int(m_tr.group(1))), '')
        return ('', '')

    _STARTER_TID_TRIPLES: dict[int, tuple[int, int, int]] = {}
    for _sg in _STARTER_GROUPS:
        for _st in _sg:
            _STARTER_TID_TRIPLES[int(_st)] = _sg
    for _sp_pairs in _STARTER_PAIR_GROUPS.values():
        _a_trip = (_sp_pairs[0][0], _sp_pairs[1][0], _sp_pairs[2][0])
        _b_trip = (_sp_pairs[0][1], _sp_pairs[1][1], _sp_pairs[2][1])
        for _st in _a_trip:
            _STARTER_TID_TRIPLES[int(_st)] = _a_trip
        for _st in _b_trip:
            _STARTER_TID_TRIPLES[int(_st)] = _b_trip

    # Same-character format/version/season/phase variants that occupy 1 portrait slot
    _SAME_CHAR_VAR_CANON: dict[int, int] = {
        6: 5, 783: 782, 784: 782, 785: 782, 340: 339, 202: 201, 1236: 1235,
    }

    def _clean_tr_disp_name(tid: int, fallback: str = '') -> str:
        t_rec = all_tr_by_id.get(int(tid)) or get_live_trainer(int(tid))
        raw = str((t_rec or {}).get('name') or fallback or f'Trainer #{tid}')
        raw = re.sub(r'[⑭⑮♂♀⒆⒇]+', '', raw).strip()
        return raw

    def _tr_link_attrs(tid: int | None, label: str = '', chal_tid: int | None = None) -> str:
        if not tid:
            return ''
        ti = int(tid)
        sv = _STARTER_TID_TRIPLES.get(ti)
        sv_attr = f' data-tr-sv="{sv[0]},{sv[1]},{sv[2]}"' if sv else ''
        ch_attr = f' data-tr-chal="{int(chal_tid)}"' if chal_tid else ''
        tip = f"View {label}'s team" if label else 'View trainer team'
        return f' data-trainer-link="{ti}"{sv_attr}{ch_attr} role="button" tabindex="0" title="{html.escape(tip)}"'

    def _render_starter_empty_state() -> str:
        opts = [
            ('snivy', 'Snivy', 'Grass', TYPE_COLORS['Grass'], 'Rival picks Tepig'),
            ('tepig', 'Tepig', 'Fire', TYPE_COLORS['Fire'], 'Rival picks Oshawott'),
            ('oshawott', 'Oshawott', 'Water', TYPE_COLORS['Water'], 'Rival picks Snivy'),
        ]
        cards = []
        for sk, snm, styp, scol, ssub in opts:
            spr = mon_img_tag(snm, 0, '', 'stvar-pick-spr', snm)
            cards.append(
                f'<button type="button" class="stvar-pick-card stvar-pick-{sk}" '
                f'onclick="setStarter(\'{sk}\', this.closest(\'.stvar-wrap\'))">'
                f'<span class="stvar-pick-spr-box">{spr}</span>'
                f'<span class="stvar-pick-name">{snm}</span>'
                f'<span class="stvar-pick-meta">'
                f'<span class="stvar-pick-type" style="background:{scol}">{styp}</span>'
                f'<span class="stvar-pick-rival">{ssub}</span>'
                f'</span>'
                f'</button>'
            )
        return (
            '<div class="stvar-empty" role="region" aria-label="Choose your starter Pokémon to reveal this team">'
            '<div class="stvar-empty-inner">'
            '<div class="stvar-empty-head">'
            '<span class="stvar-empty-eye">STARTER-SYNCED BATTLE</span>'
            '<div class="stvar-empty-title">Choose your starter to reveal this team</div>'
            '<div class="stvar-empty-sub">Your pick syncs across every Rival &amp; starter-variant battle — switch anytime in the header.</div>'
            '</div>'
            f'<div class="stvar-pick-grid">{"".join(cards)}</div>'
            '</div></div>'
        )

    def _render_variant_or_teams(tids_raw: list[int], acc: str, use_portraits: bool = False, show_tr_cb: bool = False) -> str:
        """Render a list of trainer IDs, automatically collapsing starter/season/version variants into clean switchers."""
        tids = [int(t) for t in tids_raw]
        items: list[tuple[int, str]] = []
        i = 0
        n = len(tids)
        while i < n:
            t0 = tids[i]
            if t0 in rendered_trainer_ids:
                i += 1
                continue
            # 0. Paired starter-synced group (e.g., Alder's House Seymour & Cassie side-by-side per starter!)
            spg = _STARTER_PAIR_GROUPS.get(t0)
            if spg and all(x in tids for pair in spg for x in pair):
                panes = []
                for (sk, slbl), (ta, tb) in zip(_STARTER_KEYS, spg):
                    pair_items: list[tuple[int, str]] = []
                    for vtid in (ta, tb):
                        trec = all_tr_by_id.get(vtid) or get_live_trainer(vtid)
                        rendered_trainer_ids.add(vtid)
                        if trec and trec.get('pokemon'):
                            max_lv = max(int(m['level']) for m in trec['pokemon'])
                            t_sidx = get_trainer_sprite_idx(vtid) if use_portraits else None
                            tnm_v = trec['name']
                            pair_items.append((
                                len(trec['pokemon']),
                                lambda c=False, _t=trec, _l=f'{tnm_v} · Ace Lv {max_lv}', _a=acc, _s=t_sidx, _cb=show_tr_cb: render_team_grid(_t, _l, _a, tr_spr_idx=_s, compact_ace=c, show_tr_cb=_cb),
                            ))
                    if pair_items:
                        panes.append(f'<div class="stvar-pane stvar-{sk}">{pack_team_blocks(pair_items)}</div>')
                if panes:
                    items.append((6, (
                        f'<div class="var-switcher stvar-wrap">'
                        f'{_render_starter_empty_state()}'
                        f'{"".join(panes)}</div>'
                    )))
                i += 1
                continue
            # 1. Starter-synced 3-variant group (Hugh #1-6, Shauna, Bianca, Cheren)
            sg = _STARTER_FIRST.get(t0)
            if sg and all(x in tids for x in sg):
                panes = []
                for (sk, slbl), vtid in zip(_STARTER_KEYS, sg):
                    trec = all_tr_by_id.get(vtid) or get_live_trainer(vtid)
                    rendered_trainer_ids.add(vtid)
                    if trec and trec.get('pokemon'):
                        max_lv = max(int(m['level']) for m in trec['pokemon'])
                        t_sidx = get_trainer_sprite_idx(vtid) if use_portraits else None
                        tnm_v = trec['name']
                        panes.append(
                            f'<div class="stvar-pane stvar-{sk}">'
                            f'{render_team_grid(trec, f"{tnm_v} · Ace Lv {max_lv}", acc, tr_spr_idx=t_sidx, show_tr_cb=show_tr_cb)}'
                            f'</div>'
                        )
                if panes:
                    items.append((6, (
                        f'<div class="var-switcher stvar-wrap">'
                        f'{_render_starter_empty_state()}'
                        f'{"".join(panes)}</div>'
                    )))
                i += 1
                continue
            # 2. Local version / 4-season variant group (King N Castle & Seasonal Weather)
            lg = _LOCAL_VAR_GROUPS.get(t0)
            if lg and all(x in tids for x in lg[0]):
                gtids, gtitle, gtabs = lg
                gid = f'lvar-{t0}'
                btns = []
                panes = []
                for gi, ((gk, glbl), vtid) in enumerate(zip(gtabs, gtids)):
                    trec = all_tr_by_id.get(vtid) or get_live_trainer(vtid)
                    rendered_trainer_ids.add(vtid)
                    if trec and trec.get('pokemon'):
                        max_lv = max(int(m['level']) for m in trec['pokemon'])
                        act = ' active' if gi == 0 else ''
                        pid = f'{gid}-{gk}'
                        tnm_v = trec['name']
                        gl_short = glbl.split(' ', 1)[-1]
                        t_sidx = get_trainer_sprite_idx(vtid) if use_portraits else None
                        _skey_norm = {'sp': 'spring', 'su': 'summer', 'au': 'autumn', 'wi': 'winter', 'spring': 'spring', 'summer': 'summer', 'autumn': 'autumn', 'winter': 'winter'}.get(gk, '')
                        skey_attr = f' data-season-key="{_skey_norm}"' if _skey_norm else ''
                        btns.append(f'<button type="button" class="lvar-btn{act}"{skey_attr} onclick="switchLocalVar(this,\'{pid}\')">{glbl}</button>')
                        panes.append(
                            f'<div class="lvar-pane{act}" id="{pid}">'
                            f'{render_team_grid(trec, f"{tnm_v} ({gl_short}) · Ace Lv {max_lv}", acc, tr_spr_idx=t_sidx, show_tr_cb=show_tr_cb)}'
                            f'</div>'
                        )
                if panes:
                    items.append((6, (
                        f'<div class="var-switcher">'
                        f'<div class="var-sw-bar"><span class="var-sw-lbl">🗓 {html.escape(gtitle)}:</span>'
                        f'<div class="var-sw-btns">{"".join(btns)}</div></div>'
                        f'{"".join(panes)}</div>'
                    )))
                i += 1
                continue
            # 3. Normal single trainer (with inline Challenge Mode roster switcher when present!)
            trec = all_tr_by_id.get(t0) or get_live_trainer(t0)
            if trec and trec.get('pokemon'):
                rendered_trainer_ids.add(t0)
                max_lv = max(int(m['level']) for m in trec['pokemon'])
                t_sidx = get_trainer_sprite_idx(t0) if use_portraits else None
                _ch_pid = int((trec.get('challenge') or {}).get('party_id') or 0)
                _c_trec = tr_by_id.get(_ch_pid) if _ch_pid else None
                if _c_trec and _c_trec.get('pokemon'):
                    _c_max_lv = max(int(m['level']) for m in _c_trec['pokemon'])
                    items.append((
                        len(trec['pokemon']),
                        lambda c=False, _t=trec, _ct=_c_trec, _l=f'{trec["name"]} · Ace Lv {max_lv}', _cl=f'{_c_trec["name"]} (Challenge) · Ace Lv {_c_max_lv}', _a=acc, _s=t_sidx, _cb=show_tr_cb: (
                            f'<div class="diff-pane diff-normal">{render_team_grid(_t, _l, _a, tr_spr_idx=_s, compact_ace=c, show_tr_cb=_cb)}</div>'
                            f'<div class="diff-pane diff-challenge">{render_team_grid(_ct, _cl, "#dc2626", tr_spr_idx=_s, compact_ace=c, show_tr_cb=_cb)}</div>'
                        ),
                    ))
                else:
                    items.append((
                        len(trec['pokemon']),
                        lambda c=False, _t=trec, _l=f'{trec["name"]} · Ace Lv {max_lv}', _a=acc, _s=t_sidx, _cb=show_tr_cb: render_team_grid(_t, _l, _a, tr_spr_idx=_s, compact_ace=c, show_tr_cb=_cb),
                    ))
            i += 1
        return pack_team_blocks(items)

    def render_story_dossier_card(d: dict) -> str:
        acc = d.get('accent', '#1e293b')
        d_tids = [int(t) for t in d.get('trainer_ids', [])]
        # Canonical distinct opponents in this card (collapsing starter/version/season/same-char variants)
        canon_opps: list[int] = []
        seen_opp_keys: set[str] = set()
        for _tid in d_tids:
            if _tid in _NON_OPPONENT_TIDS:
                continue
            _c_tid = _SAME_CHAR_VAR_CANON.get(_tid, _tid)
            _okey = _trainer_trk_key(_c_tid)
            if _okey not in seen_opp_keys:
                seen_opp_keys.add(_okey)
                canon_opps.append(_c_tid)
        if not canon_opps and d_tids:
            canon_opps = [d_tids[0]]

        def _match_pslug_tid(pslug: str) -> tuple[int | None, int | None, str]:
            slug_l = str(pslug or '').lower()
            for _ctid in canon_opps:
                nm_l = _clean_tr_disp_name(_ctid).lower()
                if slug_l and (slug_l in nm_l or (slug_l == 'n' and re.search(r'\bn\b', nm_l))):
                    return _ctid, None, _clean_tr_disp_name(_ctid)
            if len(d.get('portraits', [])) == 1 and canon_opps:
                return canon_opps[0], None, _clean_tr_disp_name(canon_opps[0], d.get('title', pslug))
            bspec = boss_spec_by_slug.get(slug_l)
            if bspec and bspec.get('normal_tid'):
                return int(bspec['normal_tid']), (int(bspec['challenge_tid']) if bspec.get('challenge_tid') else None), bspec.get('title', pslug)
            return None, None, pslug.replace('_', ' ').title()

        # Build up to 4 portrait entries: (img_html, tid, chal_tid, disp_name)
        sd_port_specs: list[tuple[str, int | None, int | None, str]] = []
        raw_pslugs = list(d.get('portraits', []))
        if len(raw_pslugs) == 1 and len(canon_opps) > 1 and boss_trainer_b64.get(raw_pslugs[0]):
            _uri = boss_trainer_b64[raw_pslugs[0]]
            for _idx, _ctid in enumerate(canon_opps[:4], 1):
                _nm = _clean_tr_disp_name(_ctid, raw_pslugs[0])
                _lbl = f'{_nm} #{_idx}' if len(canon_opps) > 1 else _nm
                sd_port_specs.append((
                    f'<img class="sd-port-img" src="{_uri}"{_dims_attr(_uri, (80, 80))} alt="{html.escape(_lbl)}">',
                    _ctid, None, _lbl,
                ))
        else:
            for pslug in raw_pslugs:
                uri = boss_trainer_b64.get(pslug)
                if uri:
                    _mtid, _mchal, _mnm = _match_pslug_tid(pslug)
                    sd_port_specs.append((
                        f'<img class="sd-port-img" src="{uri}"{_dims_attr(uri, (80, 80))} alt="{html.escape(_mnm)}">',
                        _mtid, _mchal, _mnm,
                    ))
                    if len(sd_port_specs) >= 4:
                        break
        if not sd_port_specs and canon_opps:
            for _ctid in canon_opps[:4]:
                s_idx = get_trainer_sprite_idx(_ctid)
                if s_idx is not None:
                    _mnm = _clean_tr_disp_name(_ctid)
                    sd_port_specs.append((
                        f'<img class="sd-port-img img-shimmer" data-trspr="{s_idx}" src="{BLANK_GIF}" width="80" height="80" decoding="async" alt="{html.escape(_mnm)}">',
                        _ctid, None, _mnm,
                    ))
        sd_port_specs = sd_port_specs[:4]
        _sd_dd = get_tr_diff_delta(d_tids[0], int(d['zid']) if d.get('zid') else None) if d_tids else 0
        bul_html = ''.join(
            f'<li><b>{html.escape(bt)}</b> {_tag_lv_html(_fmt_prose(bd), _sd_dd)}</li>'
            for bt, bd in d.get('bullets', [])
        )
        # Check if this dossier represents a Rival Milestone battle (Hugh #1-5 or Silver #1-3) or any Story Trainer battle
        rival_slug = d.get('rival_slug') or next((_RIVAL_MILESTONE_SLUGS[t] for t in d_tids if t in _RIVAL_MILESTONE_SLUGS), '')
        rival_cls = ' sd-rival-ms' if rival_slug else ''
        sd_tr_keys = list(dict.fromkeys(_trainer_trk_key(t) for t in d_tids if t not in _NON_OPPONENT_TIDS))
        if not sd_tr_keys and d_tids:
            sd_tr_keys = [_trainer_trk_key(d_tids[0])]
        sd_is_group = (not rival_slug) and len(sd_tr_keys) > 1
        if rival_slug:
            rival_trk = (
                f'<label class="trk-pill-lbl trk-cb-only" onclick="event.stopPropagation()" title="Mark rival battle defeated" aria-label="Mark rival battle defeated">'
                f'<input type="checkbox" class="trk-cb" data-trk="boss:{rival_slug}"></label>'
            )
        elif len(sd_tr_keys) == 1:
            rival_trk = (
                f'<label class="trk-pill-lbl trk-cb-only" onclick="event.stopPropagation()" title="Mark battle defeated" aria-label="Mark battle defeated">'
                f'<input type="checkbox" class="trk-cb" data-trk="{html.escape(sd_tr_keys[0])}"></label>'
            )
        elif len(sd_tr_keys) > 1:
            rival_trk = (
                f'<label class="trk-pill-lbl trk-cb-only" onclick="event.stopPropagation()" title="Mark all {len(sd_tr_keys)} battles defeated" aria-label="Mark all battles defeated">'
                f'<input type="checkbox" class="trk-cb" data-trk="sd:{d_tids[0]}" data-trk-group="{html.escape(",".join(sd_tr_keys))}"></label>'
            )
        else:
            rival_trk = ''
        kicker_txt = ('RIVAL BATTLE' if rival_slug and 'RIVAL' not in d['kind'].upper() else re.sub(r'^⚔\s*', '', str(d['kind'] or '')).strip())
        uniq_sprs = {get_trainer_sprite_idx(t) for t in d_tids if t not in rendered_trainer_ids}
        teams_packed = _render_variant_or_teams(d_tids, acc, use_portraits=(len(uniq_sprs) > 1), show_tr_cb=sd_is_group)
        tnote = f'<div class="sd-tnote">{html.escape(d["trainer_note"])}</div>' if (d.get('trainer_note') and not any(t in _STARTER_FIRST for t in d_tids)) else ''
        tip_html = (
            f'<div class="sd-tip"><b><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bulb"/></svg> '
            f'Battle tip</b> {_fmt_prose(d["tip"])}</div>'
            if d.get('tip') else ''
        )
        curr_strat_html = render_curriculum_strategy_box(d_tids)
        if len(sd_port_specs) == 1:
            _img_h, _ptid, _pchal, _pnm = sd_port_specs[0]
            _l_attr = _tr_link_attrs(_ptid, _pnm, chal_tid=_pchal)
            _clk_c = ' is-click' if _ptid else ''
            sd_ports_html = f'<div class="sd-ports"><div class="sd-port-box sd-port-single{_clk_c}"{_l_attr}>{_img_h}</div></div>'
        elif len(sd_port_specs) >= 2:
            _q_cells = []
            for _img_h, _ptid, _pchal, _pnm in sd_port_specs[:4]:
                _l_attr = _tr_link_attrs(_ptid, _pnm, chal_tid=_pchal)
                _clk_c = ' is-click' if _ptid else ''
                _q_cells.append(f'<div class="sd-port-q{_clk_c}"{_l_attr}>{_img_h}</div>')
            sd_ports_html = f'<div class="sd-ports"><div class="sd-port-box sd-port-quad is-n{len(_q_cells)}">{"".join(_q_cells)}</div></div>'
        else:
            sd_ports_html = ''
        sd_id = d.get('anchor') or (f'sd-tr-{d_tids[0]}' if d_tids else '')
        sd_id_attr = f' id="{sd_id}"' if sd_id else ''
        if d_tids:
            _sd_loc = d.get('badge') or d.get('title') or _cur_ch_ctx.get('lbl', '')
            _sd_role = re.sub(r'^[^\w]+', '', str(kicker_txt or '')).strip() or 'Story Battle'
            _sd_zid = int(d['zid']) if d.get('zid') else None
            _sd_name_counts = Counter((all_tr_by_id.get(_t) or {}).get('name', '') for _t in d_tids)
            _sd_name_seen: dict[str, int] = {}
            for _dtid in d_tids:
                _drec = all_tr_by_id.get(_dtid) or {}
                _d_ch_pid = int((_drec.get('challenge') or {}).get('party_id') or 0)
                if _d_ch_pid and _d_ch_pid in tr_by_id:
                    _base_dnm = _drec.get('name') or f'Trainer #{_dtid}'
                    if _sd_name_counts[_base_dnm] > 1:
                        _sd_name_seen[_base_dnm] = _sd_name_seen.get(_base_dnm, 0) + 1
                        _base_dnm = f'{_base_dnm} #{_sd_name_seen[_base_dnm]}'
                    _register_trainer_meta(_dtid, name=f'{_base_dnm} (Normal)', role=f'{_sd_role} · Normal', loc=_sd_loc, zid=_sd_zid, anchor=sd_id, prio=2)
                    _register_trainer_meta(_d_ch_pid, name=f'{_base_dnm} (Challenge)', role=f'{_sd_role} · Challenge', loc=_sd_loc, zid=_sd_zid, anchor=sd_id, prio=2)
                else:
                    _register_trainer_meta(_dtid, role=_sd_role, loc=_sd_loc, zid=_sd_zid, anchor=sd_id, prio=2)
        _k_parts = [x.strip() for x in str(kicker_txt).split('·') if x.strip()]
        _b_parts = [x.strip() for x in str(d['badge']).split('·') if x.strip()]
        _k_main = _k_parts[0] if _k_parts else ''
        _b_lv = [x for x in _b_parts if re.search(r'\bLv\s*\d+', x)]
        _b_rest = [x for x in _b_parts if x not in _b_lv]
        if rival_slug and _b_rest and 'RIVAL' in _b_rest[0].upper():
            _sd_k_pri = ' · '.join(_b_rest[:1] + _b_lv)
            _sd_k_ext = ' · '.join(_b_rest[1:])
        else:
            _sd_k_pri = ' · '.join(([ _k_main ] if _k_main else []) + _b_lv)
            _sd_k_ext = ' · '.join(_k_parts[1:] + _b_rest)
        _sd_k_full_plain = ' · '.join(x for x in (_k_parts + _b_parts) if x)
        # If this story dossier has inline Challenge boss(es) with a different base Ace level (Normal - 1),
        # render separate Normal/Easy vs Challenge topbar level panes so Challenge topbars match the roster!
        _sd_ch_ace_lv = None
        _sd_n_ace_lv = None
        for _dtid_lv in d_tids:
            _dr_lv = all_tr_by_id.get(_dtid_lv)
            _cp_lv = int(((_dr_lv or {}).get('challenge') or {}).get('party_id') or 0)
            if _dr_lv and _cp_lv and _cp_lv in tr_by_id:
                _n_mx = max(int(m['level']) for m in _dr_lv['pokemon'])
                _c_mx = max(int(m['level']) for m in tr_by_id[_cp_lv]['pokemon'])
                _sd_n_ace_lv = max(_sd_n_ace_lv or 0, _n_mx)
                _sd_ch_ace_lv = max(_sd_ch_ace_lv or 0, _c_mx)
        _sd_k_raw = f'{html.escape(_sd_k_pri)}<span class="k-extra"> · {html.escape(_sd_k_ext)}</span>' if _sd_k_ext else html.escape(_sd_k_pri or _sd_k_full_plain)
        if _sd_ch_ace_lv is not None and _sd_n_ace_lv is not None and _sd_ch_ace_lv != _sd_n_ace_lv:
            _sd_k_chal = re.sub(r'\bLv\s*\d+', f'Lv {_sd_ch_ace_lv}', _sd_k_raw)
            _sd_kicker_h = (
                f'<span class="diff-pane diff-normal">{_tag_lv_html(_sd_k_raw, _sd_dd)}</span>'
                f'<span class="diff-pane diff-challenge">{_tag_lv_html(_sd_k_chal, _sd_dd)}</span>'
            )
        else:
            _sd_kicker_h = _tag_lv_html(_sd_k_raw, _sd_dd)
        _sd_title_h = _tag_lv_html(html.escape(d['title']), _sd_dd)
        sd_id_cls = 'sd-id-row'
        if not sd_port_specs:
            sd_id_cls += ' sd-no-ports'
        return (
            f'<article class="sd-card{rival_cls}"{sd_id_attr} style="border-color:{acc}">'
            f'<div class="sd-topbar card-stk-hdr" style="background:linear-gradient(135deg,{acc} 0%,var(--hdr-fade) 100%)">'
            f'<div class="stk-swap">'
            f'<span class="stk-kicker"><span class="sd-kicker" title="{html.escape(_sd_k_full_plain)}">{_sd_kicker_h}</span></span>'
            f'<span class="stk-ttl stk-ttl-light"><span class="stk-ttl-txt">{_sd_title_h}</span></span>'
            f'</div>'
            f'{rival_trk}'
            f'</div>'
            f'<div class="sd-hdr" style="background:linear-gradient(135deg,{acc} 0%,var(--hdr-fade) 100%)">'
            f'<div class="{sd_id_cls}">'
            f'{sd_ports_html}'
            f'<div class="sd-id-text">'
            f'<h3 title="{html.escape(d["title"])}">{_sd_title_h}</h3>'
            f'<div class="sd-sub">{html.escape(d["subtitle"])}</div>'
            f'</div></div></div>'
            f'<div class="sd-body">'
            f'<p class="sd-story">{_fmt_prose(d["story"])}</p>'
            f'{f"<ul class=sd-bul>{bul_html}</ul>" if bul_html else ""}'
            f'{tnote}'
            f'{teams_packed}'
            f'{tip_html}'
            f'{curr_strat_html}'
            f'</div></article>'
        )

    def _fmt_prose(text: str) -> str:
        s = html.escape(text)
        s = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', s)
        s = re.sub(r'`([^`]+)`', r'<code class="wt-code">\1</code>', s)
        return s

    def _balanced_cols(n: int, max_per_row: int = 5) -> int:
        # Equal-width columns so tab/chip groups never leave a lone item on a final row (8 → 4+4, 7 → 4+3, 5 → 5)
        rows = max(1, -(-n // max_per_row))
        return max(1, -(-n // rows))

    def render_walkthrough_stage_card(st: tuple) -> str:
        code, loc, ttl, story, tag = st
        return (
            f'<div class="wt-stage">'
            f'<div class="wt-stage-hdr">'
            f'<span class="wt-num">STAGE {html.escape(code)}</span>'
            f'<span class="wt-loc">📍 {html.escape(loc)}</span>'
            f'<span class="wt-tag">{html.escape(tag)}</span>'
            f'</div>'
            f'<h4>{html.escape(ttl)}</h4>'
            + (f'<p>{_fmt_prose(story)}</p>' if str(story).strip() else '')
            + '</div>'
        )

    def render_chapter_secrets_box(ch_id: str) -> str:
        wt = CHAPTER_WALKTHROUGHS.get(ch_id)
        if not wt:
            return ''
        sec_items = [
            f'<div class="wt-sec-card"><b><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bulb"/></svg> '
            f'{html.escape(sttl)}</b><div>{_fmt_prose(sdet)}</div></div>'
            for sttl, sdet in wt.get('secrets', [])
        ]
        if not sec_items:
            return ''
        return (
            f'<div class="wt-secrets"><div class="wt-sec-hdr">'
            f'<svg class="ui-ic" aria-hidden="true"><use href="#ic-search"/></svg> Secrets &amp; Sidequests</div>'
            f'<div class="wt-sec-grid">{"".join(sec_items)}</div></div>'
        )

    def _build_gift_parts(g: dict) -> dict:
        if True:
            sid, fm = g['species_id'], g['form']
            shiny = bool(g.get('shiny'))
            esid, efm = g.get('evo_sid', sid), g.get('evo_fm', fm)
            nm = lut.species_names[sid]
            pidx = get_personal_entry_idx(n016_rx, sid, fm)
            pr = read_personal(bytes(n016_rx.files[pidx]))
            pb = read_personal(bytes(n016_bs.files[pidx])) if pidx < len(n016_bs.files) else pr
            t_html = type_badge_img(TYPES[pr['type1']]) + ('' if pr['type1'] == pr['type2'] else ' ' + type_badge_img(TYPES[pr['type2']]))
            abs_list = [lut.ability_names[pr[k]] if pr[k] < len(lut.ability_names) else '' for k in ('ability1', 'ability2', 'ability_hidden')]
            def _ab_span(anm: str, is_ha: bool = False) -> str:
                ak = html.escape(norm_key(anm))
                if is_ha:
                    return f' · <span class="clk-inline" data-ab-link="{ak}" style="color:#7c3aed;font-weight:700">HA: {html.escape(anm)}</span>'
                return f'<b class="clk-inline" data-ab-link="{ak}">{html.escape(anm)}</b>'
            ab_str = _ab_span(abs_list[0])
            if abs_list[1] and abs_list[1] != abs_list[0] and abs_list[1] != '--':
                ab_str += ' / ' + _ab_span(abs_list[1])
            if abs_list[2] and abs_list[2] != '--':
                ab_str += _ab_span(abs_list[2], True)
            bst_d = pr['bst'] - pb['bst']
            bst_str = f'{pb["bst"]} → <b>{pr["bst"]}</b> ({bst_d:+d})' if bst_d else f'<b>{pr["bst"]}</b>'

            # Build-time ROM safeguard: verify any cross-species evo_sid actually evolves in a/0/1/9!
            if esid != sid and pidx < len(n019_rx.files):
                _raw_ev = bytes(n019_rx.files[pidx])
                _has_rom_evo = any(
                    struct.unpack_from('<HHH', _raw_ev, _off)[0] != 0
                    for _off in range(0, len(_raw_ev) - 5, 6)
                )
                assert _has_rom_evo, (
                    f"Gift spotlight {nm} (sid={sid}, form={fm}, pidx={pidx}) cannot evolve in ROM a/0/1/9, "
                    f"but specifies evo_sid={esid}!"
                )

            # Final Evolution, Branched Evolution & Switchable Form Preview Card (live compiled ROM stats!)
            _BRANCHED_GIFT_EVOS: dict[int, list[tuple[int, int, str]]] = {
                133: [
                    (197, 0, 'Moon Stone'),
                    (135, 0, 'Thunder Stone'),
                    (196, 0, 'Sun Stone'),
                    (134, 0, 'Water Stone'),
                    (923, 0, 'Shiny Stone'),
                    (471, 0, 'Ice Stone'),
                    (470, 0, 'Leaf Stone'),
                    (136, 0, 'Fire Stone'),
                ],
                1069: [
                    (962, 0, 'Single Strike'),
                    (962, 1, 'Rapid Strike'),
                ],
                1052: [
                    (1001, 0, 'Lv 53 · Day'),
                    (1002, 0, 'Lv 53 · Night'),
                ],
                236: [
                    (106, 0, 'Atk > Def'),
                    (107, 0, 'Def > Atk'),
                    (237, 0, 'Atk = Def'),
                ],
            }
            _ALT_FORM_GIFT_PREVIEWS: dict[tuple[int, int], tuple[str, list[tuple[int, int, str]]]] = {
                (25, 1): (
                    '👗 Switchable Cosplay Costumes (5 Forms · Cannot Evolve · Click Tab to Compare, Card for Pokédex)',
                    [
                        (25, 2, 'Dawn · Pokéstar Studios'),
                        (25, 3, 'Dawn · Pokéstar Studios'),
                        (25, 4, 'May · Nimbasa Theater'),
                        (25, 5, 'Clemont · Route 6 Lab'),
                        (25, 6, 'Korrina · Mistralton'),
                    ],
                ),
            }
            _COSPLAY_TAB_SHORT = {2: 'Rock Star', 3: 'Belle', 4: 'Pop Star', 5: 'Ph.D.', 6: 'Libre'}
            evo_targets: list[tuple[int, int, str]] = []
            custom_evo_hdr = ''
            if (sid, fm) in _ALT_FORM_GIFT_PREVIEWS:
                custom_evo_hdr, evo_targets = _ALT_FORM_GIFT_PREVIEWS[(sid, fm)]
            elif sid in _BRANCHED_GIFT_EVOS:
                evo_targets = list(_BRANCHED_GIFT_EVOS[sid])
            elif sid == 443 and 'Dratini' in g.get('headline', ''):
                evo_targets = [(445, 0, 'Gible → Lv 48'), (149, 0, 'Dratini → Lv 55')]
            elif (esid, efm) != (sid, fm):
                evo_targets = [(esid, efm, '')]

            # Check if the gift form or its final evolution has a matching-base-form Mega Evolution in a/0/6/5[1017]
            m_cands = (
                [mr for mr in mega_by_sid_early.get(esid, []) if mr.get('u0', 0) == efm]
                or [mr for mr in mega_by_sid_early.get(sid, []) if mr.get('u0', 0) == fm]
            )
            _evo_target_keys = {(t_s, t_f) for t_s, t_f, _ in evo_targets}

            evo_card = ''
            if evo_targets:
                def _render_evo_pane(tsid: int, tfm: int, method_lbl: str, is_act: bool, pane_i: int) -> tuple[str, str]:
                    enm = lut.species_names[tsid]
                    epidx = get_personal_entry_idx(n016_rx, tsid, tfm)
                    epr = read_personal(bytes(n016_rx.files[epidx]))
                    epb = read_personal(bytes(n016_bs.files[epidx])) if epidx < len(n016_bs.files) else epr
                    et_html = type_badge_img(TYPES[epr['type1']]) + ('' if epr['type1'] == epr['type2'] else ' ' + type_badge_img(TYPES[epr['type2']]))
                    eabs = [lut.ability_names[epr[k]] if epr[k] < len(lut.ability_names) else '' for k in ('ability1', 'ability2', 'ability_hidden')]
                    eab_str = _ab_span(eabs[0]) + (f' / {_ab_span(eabs[1])}' if eabs[1] and eabs[1] != eabs[0] and eabs[1] != '--' else '') + (_ab_span(eabs[2], True) if eabs[2] and eabs[2] != '--' else '')
                    edisp = _form_disp_name(tsid, enm, tfm)
                    if tsid == 962 and tfm == 0:
                        edisp = 'Urshifu (Single Strike)'
                    elif tsid == 962 and tfm == 1:
                        edisp = 'Urshifu (Rapid Strike)'
                    elif any(mr['species_id'] == tsid and mr['form'] == tfm for mr in m_cands):
                        _mr_m = next(mr for mr in m_cands if mr['species_id'] == tsid and mr['form'] == tfm)
                        _st_nm = lut.item_names[_mr_m['item_id']]
                        edisp = f'Mega {enm}' if 'Mega' not in edisp else edisp
                        if not method_lbl:
                            method_lbl = f'Hold {_st_nm}'
                    ebst_d = epr['bst'] - epb['bst']
                    ebst_s = f'{epb["bst"]}→<b>{epr["bst"]}</b> ({ebst_d:+d})' if ebst_d else f'<b>{epr["bst"]}</b>'
                    meth_pill = f'<span class="gp-evo-meth">{html.escape(method_lbl)}</span>' if method_lbl else ''
                    tab_lbl = (
                        _COSPLAY_TAB_SHORT[tfm] if (tsid == 25 and tfm in _COSPLAY_TAB_SHORT)
                        else ('Single Strike' if (tsid == 962 and tfm == 0)
                              else ('Rapid Strike' if (tsid == 962 and tfm == 1) else edisp))
                    )
                    tab_btn = (
                        f'<button type="button" class="gp-evo-tab{" active" if is_act else ""}" '
                        f'onclick="event.stopPropagation();switchGiftEvo(this,{pane_i})">'
                        f'{mon_img_tag(enm, tfm, "", "gp-evo-tab-spr", tab_lbl, shiny=shiny)}'
                        f'<span class="gp-evo-tab-lbl">{html.escape(tab_lbl)}</span></button>'
                    )
                    pane_html = (
                        f'<div class="gp-evo-pane clk-card{" active" if is_act else ""}" data-ep="{pane_i}" data-dex="{epidx}">'
                        f'<div class="gp-evo-top">'
                        f'{mon_img_tag(enm, tfm, "", "gp-evo-spr", edisp, shiny=shiny)}'
                        f'<div style="min-width:0;flex:1">'
                        f'<div class="gp-evo-nm">{html.escape(edisp)} {meth_pill}</div>'
                        f'<div style="margin:3px 0">{et_html}</div>'
                        f'<div class="gp-ab-line">{eab_str}</div>'
                        f'<div class="gp-bst-line">BST {ebst_s} · '
                        f'{epr["hp"]}/{epr["atk"]}/{epr["def"]}/{epr["spa"]}/{epr["spd"]}/{epr["spe"]}</div>'
                        f'</div></div>{_stat_bars_html(epr, epb)}</div>'
                    )
                    return tab_btn, pane_html

                tabs_h: list[str] = []
                panes_h: list[str] = []
                for pi_e, (tsid, tfm, mlbl) in enumerate(evo_targets):
                    tb_e, pn_e = _render_evo_pane(tsid, tfm, mlbl, pi_e == 0, pi_e)
                    tabs_h.append(tb_e)
                    panes_h.append(pn_e)
                if len(evo_targets) > 1:
                    _evo_title = custom_evo_hdr.split('(')[0].strip() if custom_evo_hdr else '🧬 Evolution Choices'
                    evo_card = (
                        f'<div class="gp-evo-box">'
                        f'<div class="gp-subhdr"><span class="gp-subhdr-t">{html.escape(_evo_title)}</span>'
                        f'<span class="gp-subhdr-meta">{len(evo_targets)} Forms</span></div>'
                        f'<div class="gp-evo-tabs" style="--tab-cols:{_balanced_cols(len(tabs_h))}">{"".join(tabs_h)}</div>'
                        f'{"".join(panes_h)}</div>'
                    )
                else:
                    _single_is_mega = any(mr['species_id'] == evo_targets[0][0] and mr['form'] == evo_targets[0][1] for mr in m_cands)
                    _single_hdr = '💎 Mega Evolution' if _single_is_mega else '🧬 Final Evolution'
                    evo_card = (
                        f'<div class="gp-evo-box">'
                        f'<div class="gp-subhdr"><span class="gp-subhdr-t">{_single_hdr}</span>'
                        f'<span class="gp-subhdr-meta">Pokédex ↗</span></div>'
                        f'{panes_h[0]}</div>'
                    )
            mega_note = ''
            m_banner_cands = [mr for mr in m_cands if (mr['species_id'], mr['form']) not in _evo_target_keys]
            if m_banner_cands:
                mr = m_banner_cands[0]
                msid, mfm = mr['species_id'], mr['form']
                mpidx = get_personal_entry_idx(n016_rx, msid, mfm)
                mpr = read_personal(bytes(n016_rx.files[mpidx]))
                mstone = lut.item_names[mr['item_id']]
                mab = lut.ability_names[mr['ability_id']]
                mt_html = type_badge_img(TYPES[mpr['type1']]) + ('' if mpr['type1'] == mpr['type2'] else ' ' + type_badge_img(TYPES[mpr['type2']]))
                mnm = lut.species_names[msid]
                mega_note = (
                    f'<div class="gp-mega-banner clk-card" data-dex="{mpidx}">'
                    f'{mon_img_tag(mnm, mfm, "", "gp-mega-spr", f"Mega {mnm}", shiny=shiny)}'
                    f'<div class="gp-mega-body"><div class="gp-mega-hd">'
                    f'<span class="gp-mega-ttl">💎 {html.escape(_form_disp_name(msid, mnm, mfm))}</span>'
                    f'<span class="gp-mega-stone clk-inline" data-item-link="{html.escape(norm_key(mstone))}" title="Hold {html.escape(mstone)} to Mega Evolve">{html.escape(mstone)}</span></div>'
                    f'<div class="gp-mega-row">{mt_html}'
                    f'<span class="gp-mega-ab"><span class="clk-inline" data-ab-link="{html.escape(norm_key(mab))}">{html.escape(mab)}</span></span>'
                                        f'</div>'
                    f'<div class="gp-mega-bst">BST <b>{mpr["bst"]}</b> ({mpr["hp"]}/{mpr["atk"]}/{mpr["def"]}/{mpr["spa"]}/{mpr["spd"]}/{mpr["spe"]})</div>'
                    f'</div></div>'
                )

            # Live compiled level-up learnset from a/0/1/8 (use final evo if gift is Lv 1/5/10 and evolves, else gift form)
            ls_pidx = get_personal_entry_idx(n016_rx, esid, efm) if (esid != sid and g['level'] <= 40) else pidx
            ls_owner = _form_disp_name(esid, lut.species_names[esid], efm) if ls_pidx != pidx else _form_disp_name(sid, nm, fm)
            ls_rows = []
            if ls_pidx < len(n018_rx.files):
                raw_ls = bytes(n018_rx.files[ls_pidx])
                base_mids = set()
                if ls_pidx < len(n018_bs.files):
                    raw_bs = bytes(n018_bs.files[ls_pidx])
                    for off in range(0, len(raw_bs) - 3, 4):
                        m_id, lv_m = struct.unpack_from('<HH', raw_bs, off)
                        if m_id == 0xFFFF and lv_m == 0xFFFF: break
                        base_mids.add(m_id)
                for off in range(0, len(raw_ls) - 3, 4):
                    m_id, lv_m = struct.unpack_from('<HH', raw_ls, off)
                    if m_id == 0xFFFF and lv_m == 0xFFFF: break
                    if 0 < m_id < len(n021_rx.files) and m_id < len(lut.move_names):
                        md = read_move(bytes(n021_rx.files[m_id]))
                        lv_lbl = 'Evo' if lv_m == 0 else f'Lv {lv_m}'
                        bp_s = _fmt_move_bp(md['power'], lut.move_names[m_id], md['category'])
                        acc_s = f'{md["accuracy"]}%' if 1 <= md['accuracy'] <= 100 else '—'
                        is_new = m_id not in base_mids
                        star = '&nbsp;<span style="color:#d97706;font-weight:900">★</span>' if is_new else ''
                        ls_rows.append(
                            f'<tr class="clk-row {"ls-new" if is_new else ""}" data-move-link="{m_id}"><td><b>{lv_lbl}</b></td>'
                            f'<td>{html.escape(lut.move_names[m_id])}{star}</td>'
                            f'<td>{type_badge_img(TYPES[md["type"]], "t-img-sm")}</td>'
                            f'<td>{cat_logo_img(md["category"], "cat-img-sm")}</td>'
                            f'<td>{bp_s}</td><td>{acc_s}</td></tr>'
                        )

            # Live compiled TM recommendations verified against a/0/1/6 + TML1!
            tm_pidx = get_personal_entry_idx(n016_rx, esid, efm)
            raw_tp = bytes(n016_rx.files[tm_pidx])
            compat_tms = set()
            if len(raw_tp) >= 0x38:
                for b_i, (tlbl, mnm_t, ti_t) in bit_to_tm_std.items():
                    if raw_tp[0x28 + (b_i // 8)] & (1 << (b_i % 8)):
                        compat_tms.add((f'{tlbl} {mnm_t}', ti_t, lut.move_id(mnm_t)))
            for ext_mid in read_tml1_compat(tml1_raw, tm_pidx, ext_tm_bit_map):
                eb = ext_tm_bit_map.get(ext_mid)
                if eb in bit_to_tm_ext:
                    tlbl, mnm_t, ti_t = bit_to_tm_ext[eb]
                    compat_tms.add((f'{tlbl} {mnm_t}', ti_t, ext_mid))
            compat_by_str = {s: (ti, mm) for s, ti, mm in compat_tms}
            tm_chips_html = []
            for req in g.get('key_tms', []):
                if req in compat_by_str:
                    ti_t, mm_t = compat_by_str[req]
                    _tc = TYPE_COLORS[TYPES[ti_t]]
                    tm_chips_html.append(f'<span class="tm-chip clk-inline" data-move-link="{mm_t}" style="background:{_tc};color:{_contrast_fg(_tc)}">{html.escape(req)}</span>')
            # Add extra high-impact compatible TMs if fewer than 6 matched
            if len(tm_chips_html) < 6:
                for s_t, ti_t, mm_t in sorted(compat_tms):
                    if any(w in s_t for w in ('Protect', 'Substitut', 'Surf', 'Thunderbolt', 'Ice Beam', 'Flamethrower', 'Earthquake', 'Psychic', 'Shadow Ball', 'Energy Ball', 'Dazzling Gleam', 'Scald', 'U-turn', 'Volt Switch', 'Swords Dance', 'Calm Mind', 'Bulk Up', 'Rock Slide', 'Brick Break', 'Drain Punch', 'Sludge Bomb', 'Dragon Pulse', 'Dark Pulse', 'Flash Cannon')):
                        _tc = TYPE_COLORS[TYPES[ti_t]]
                        chip = f'<span class="tm-chip clk-inline" data-move-link="{mm_t}" style="background:{_tc};color:{_contrast_fg(_tc)}">{html.escape(s_t)}</span>'
                        if chip not in tm_chips_html:
                            tm_chips_html.append(chip)
                        if len(tm_chips_html) >= 10:
                            break

            lv_badge = 'Egg · Lv 1' if g['level'] == 1 and sid == 490 else f'Lv {g["level"]}'
            g_trk = f'gift:{sid}_{fm}_{norm_key(g["badge"])}'
            also_keys = [f'mon:{pidx}']
            if sid == 443 and 'Dratini' in g.get('headline', ''):
                also_keys.append(f'mon:{get_personal_entry_idx(n016_rx, 147, 0)}')
            evo_nm_short = _form_disp_name(esid, lut.species_names[esid], efm)
            epr_short = read_personal(bytes(n016_rx.files[get_personal_entry_idx(n016_rx, esid, efm)]))
            evo_t_sm = type_badge_img(TYPES[epr_short['type1']], 't-img-sm') + (
                '' if epr_short['type1'] == epr_short['type2'] else ' ' + type_badge_img(TYPES[epr_short['type2']], 't-img-sm')
            )
            has_evo = bool(evo_card or mega_note)
            if g.get('auto'):
                # Generated encounters have facts, but no authored strategy.
                tips_inline = ''.join(
                    f'<p class="gp-tips-sum">{html.escape(fact)}</p>'
                    for fact in (g['availability'], g['nature']) if fact
                )
                tips_footer = ''
            elif has_evo:
                tips_inline = ''
                tips_footer = (
                    f'<div class="gp-tips gp-tips-wide">'
                    f'<div class="gp-subhdr"><span class="gp-subhdr-t">🧠 Build &amp; Strategy Tips</span></div>'
                    f'<p class="gp-tips-sum">{_fmt_prose(g["summary"])}</p>'
                    f'<div class="gp-tip-grid">'
                    f'<div class="gp-tip-col"><span class="gp-tip-lbl">Recommended Nature</span><p>{_fmt_prose(g["nature"])}</p></div>'
                    f'<div class="gp-tip-col"><span class="gp-tip-lbl">Ability &amp; Item Synergy</span><p>{_fmt_prose(g["ability_tip"])}</p></div>'
                    f'<div class="gp-tip-col"><span class="gp-tip-lbl">Key Upcoming Matchups</span><p>{_fmt_prose(g["matchups"])}</p></div>'
                    f'</div></div>'
                )
            else:
                tips_inline = (
                    f'<div class="gp-tips">'
                    f'<div class="gp-subhdr"><span class="gp-subhdr-t">🧠 Build &amp; Strategy Tips</span></div>'
                    f'<p class="gp-tips-sum">{_fmt_prose(g["summary"])}</p>'
                    f'<ul class="gp-tip-ul">'
                    f'<li><b>Recommended Nature:</b> {_fmt_prose(g["nature"])}</li>'
                    f'<li><b>Ability &amp; Item Synergy:</b> {_fmt_prose(g["ability_tip"])}</li>'
                    f'<li><b>Key Upcoming Matchups:</b> {_fmt_prose(g["matchups"])}</li>'
                    f'</ul></div>'
                )
                tips_footer = ''
            grid_html = (
                f'<div class="gp-grid">'
                f'<div class="gp-col-left">'
                f'<div class="gp-hero clk-card" data-dex="{pidx}">'
                f'{mon_img_tag(nm, fm, "", "gp-hero-spr", _form_disp_name(sid, nm, fm), shiny=shiny)}'
                f'<div style="flex:1">'
                f'<div class="gp-hero-nm">{html.escape(_form_disp_name(sid, nm, fm))} <span class="gp-lv-pill">Lv {g["level"]}</span></div>'
                f'<div style="margin:4px 0">{t_html}</div>'
                f'<div class="gp-ab-line" style="margin-bottom:4px">{ab_str}</div>'
                f'<div class="gp-bst-line">Base Stats · BST {bst_str}</div>'
                f'</div></div>'
                f'<div class="gp-sbox">{_stat_bars_html(pr, pb)}</div>'
                f'{evo_card}'
                f'{mega_note}'
                f'{tips_inline}'
                f'</div>'
                f'<div class="gp-col-right">'
                f'<div class="gp-subhdr" title="Level-Up Moveset — {html.escape(ls_owner)} ({len(ls_rows)} Moves · ★ = New Move)">'
                f'<span class="gp-subhdr-t">📖 Moveset — {html.escape(ls_owner)}</span>'
                f'<span class="gp-subhdr-meta">{len(ls_rows)} · ★ New</span></div>'
                f'<div class="gp-ls-shell"><div class="gp-ls-frame">'
                f'<div class="ls-head-bar"><table class="ls-tbl ls-head-tbl"><thead><tr><th>Lv</th><th>Move</th><th>Type</th><th>Cat</th><th>BP</th><th>Acc</th></tr></thead></table></div>'
                f'<div class="sc-shell sc-shell-flush gp-ls-sc"><div class="gp-ls-wrap sc-mask-y"><table class="ls-tbl">'
                f'<tbody>{"".join(ls_rows)}</tbody></table></div></div></div></div>'
                f'<div class="gp-tm-block">'
                f'<div class="gp-subhdr" title="Recommended Compatible TMs ({len(compat_tms)} Total in ROM)">'
                f'<span class="gp-subhdr-t">💿 Compatible TMs</span>'
                f'<span class="gp-subhdr-meta">{len(compat_tms)} in ROM</span></div>'
                f'<div class="tm-bag">{"".join(tm_chips_html)}</div>'
                f'</div>'
                f'</div>'
                f'{tips_footer}'
                f'</div>'
            )
            return {
                'sid': sid, 'fm': fm, 'pidx': pidx, 'nm': nm,
                'disp': _form_disp_name(sid, nm, fm),
                'evo_disp': evo_nm_short, 'evo_t_sm': evo_t_sm,
                'has_mega': bool(m_cands), 'level': g['level'],
                'lv_badge': lv_badge, 'g_trk': g_trk,
                'also_str': ','.join(also_keys), 'grid_html': grid_html,
                'g': g,
            }

    def render_gift_page_card(g: dict) -> str:
        d = _build_gift_parts(g)
        kind = str(g.get('kind') or 'gift')
        prefix = 'static' if kind == 'static' else ('egg' if kind == 'egg' else 'gift')
        emoji = {'static': '⭐', 'egg': '🥚', 'gift': '🎁'}.get(kind, '🎁')
        kind_cls = ' is-static' if kind == 'static' else ' is-gift'
        if g.get('anchor'):
            gid_anc = str(g['anchor'])
            _used_gift_ids.add(gid_anc)
        else:
            base_anc = f'{prefix}-{d["sid"]}-{d["fm"]}'
            gid_anc = base_anc
            _g_dup = 2
            while gid_anc in _used_gift_ids:
                gid_anc = f'{base_anc}-{_g_dup}'
                _g_dup += 1
            _used_gift_ids.add(gid_anc)
        _g_ctx = f"{g.get('giver', '')} {g.get('badge', '')} {g.get('headline', '')}".lower()
        gift_anchor_by_sp.setdefault((norm_key(d['nm']), d['fm']), gid_anc)
        gift_anchors_list_by_sp[(norm_key(d['nm']), d['fm'])].append((gid_anc, _g_ctx))
        _gb_parts = [x.strip() for x in str(g['badge']).split('·') if x.strip()]
        _gb_pri = _gb_parts[0] if _gb_parts else str(g['badge'])
        _gb_ext = ' · '.join(_gb_parts[1:])
        _gp_k_full = f'{emoji} {g["badge"]} · {d["lv_badge"]}'
        _gp_k_html = (
            f'{emoji} {html.escape(_gb_pri)}<span class="k-extra"> · {html.escape(_gb_ext)}</span> · {d["lv_badge"]}'
            if _gb_ext else f'{emoji} {html.escape(_gb_pri)} · {d["lv_badge"]}'
        )
        claim_title = (
            'Mark static caught &amp; add to Pokédex' if kind == 'static'
            else 'Mark gift claimed &amp; add to Pokédex'
        )
        return (
            f'<article class="gift-page{kind_cls}" id="{gid_anc}">'
            f'<div class="gp-topbar card-stk-hdr">'
            f'<div class="stk-swap">'
            f'<span class="stk-kicker"><div class="gp-kicker" title="{html.escape(_gp_k_full)}">{_gp_k_html}</div></span>'
            f'<span class="stk-ttl stk-ttl-light"><span class="stk-ttl-txt">{html.escape(g["headline"])}</span></span>'
            f'</div>'
            f'<label class="trk-pill-lbl trk-cb-only" onclick="event.stopPropagation()" title="{claim_title}" aria-label="Mark special claimed">'
            f'<input type="checkbox" class="trk-cb" data-trk="{html.escape(d["g_trk"])}" data-trk-also="{html.escape(d["also_str"])}"></label>'
            f'</div>'
            f'<div class="gp-banner">'
            f'<h3 title="{html.escape(g["headline"])}">{html.escape(g["headline"])}</h3>'
            f'<div class="gp-claim">'
            f'<div class="gp-claim-row"><span class="gp-claim-k">📍 Where</span>'
            f'{_gift_where_link(g["giver"], int(g.get("zid") or _gift_target_zid(g.get("chid") or "", g) or 0))}</div>'
            f'<div class="gp-claim-row"><span class="gp-claim-k">🕒 When</span><span class="gp-claim-v">{html.escape(g["when"])}</span></div>'
            f'</div>'
            f'</div>'
            f'{d["grid_html"]}'
            f'</article>'
        )

    def _gift_choice_group(g: dict) -> str:
        if g.get('choice_group'):
            return str(g['choice_group'])
        if 'STARTER CHOICE' in str(g.get('badge', '')).upper():
            return 'unova-starter'
        return ''

    def render_gift_choice_card(group_id: str, gifts: list[dict]) -> str:
        parts = [_build_gift_parts(g) for g in gifts]
        is_starter = (group_id == 'unova-starter')
        first_g = gifts[0]
        lv_badge = parts[0]['lv_badge']
        names_list = ', '.join(d['disp'] for d in parts[:-1]) + f', or {parts[-1]["disp"]}'
        if is_starter:
            kicker = f'🎁 STARTER CHOICE · ASPERTIA LOOKOUT · {lv_badge}'
            kicker_html = f'🎁 STARTER CHOICE<span class="k-extra"> · ASPERTIA LOOKOUT</span> · {lv_badge}'
            headline = f'Choose Your Unova Starter — {names_list}'
            headline_html = f'Choose Your Unova Starter<span class="k-extra"> — {html.escape(names_list)}</span>'
        else:
            kicker = f'🎁 GIFT CHOICE · {lv_badge}'
            kicker_html = f'🎁 GIFT CHOICE · {lv_badge}'
            headline = f'Choose One Gift Pokémon — {names_list}'
            headline_html = f'Choose One Gift Pokémon<span class="k-extra"> — {html.escape(names_list)}</span>'
        trk_key = f'gift:choice:{group_id}'
        opt_cards: list[str] = []
        panes_html: list[str] = []
        for idx_o, d in enumerate(parts):
            cval = d['nm'].lower()
            mega_tag = '<span class="gp-ch-mega">💎 Mega</span>' if d['has_mega'] else ''
            opt_cards.append(
                f'<div class="gp-choice-opt{" previewing" if idx_o == 0 else ""}" '
                f'data-choice-idx="{idx_o}" data-choice-val="{html.escape(cval)}" '
                f'data-choice-pidx="{d["pidx"]}" data-choice-nm="{html.escape(d["disp"])}" '
                f'onclick="previewGiftChoice(this,{idx_o})">'
                f'<div class="gp-ch-top">'
                f'{mon_img_tag(d["nm"], d["fm"], "", "gp-ch-spr", d["disp"])}'
                f'<div class="gp-ch-meta">'
                f'<div class="gp-ch-nm"><b>{html.escape(d["disp"])}</b> <span class="gp-lv-pill">Lv&nbsp;{d["level"]}</span></div>'
                f'<div class="gp-ch-evo">→ {html.escape(d["evo_disp"])} {mega_tag}</div>'
                f'<div class="t-pair" style="margin-top:3px">{d["evo_t_sm"]}</div>'
                f'</div></div>'
                f'<button type="button" class="gp-claim-btn" '
                f'onclick="event.stopPropagation();claimGiftChoice(this.closest(\'.gift-choice-card\'),{js_str_attr(cval)})">'
                f'<span class="gp-claim-ico" aria-hidden="true">○</span>'
                f'<span class="gp-claim-txt">Claim<span class="gp-claim-long"> {html.escape(d["disp"])}</span></span>'
                f'</button>'
                f'</div>'
            )
            panes_html.append(
                f'<div class="gp-choice-pane{" active" if idx_o == 0 else ""}" data-choice-pane="{idx_o}" data-choice-val="{html.escape(cval)}">'
                f'{d["grid_html"]}'
                f'</div>'
            )
        choice_anc = f'gift-choice-{group_id}'
        for d in parts:
            gift_anchor_by_sp.setdefault((norm_key(d['nm']), d['fm']), choice_anc)
        return (
            f'<article class="gift-page gift-choice-card" id="{html.escape(choice_anc)}" data-choice-group="{html.escape(group_id)}" '
            f'data-starter-sync="{"1" if is_starter else "0"}">'
            f'<input type="checkbox" class="trk-cb gp-choice-trk" data-trk="{html.escape(trk_key)}" style="display:none" aria-hidden="true">'
            f'<div class="gp-topbar card-stk-hdr">'
            f'<div class="stk-swap">'
            f'<span class="stk-kicker"><div class="gp-kicker" title="{html.escape(kicker)}">{kicker_html}</div></span>'
            f'<span class="stk-ttl stk-ttl-light"><span class="stk-ttl-txt">{headline_html}</span></span>'
            f'</div>'
            f'<span class="gp-choice-status" data-choice-status>○ Choose 1<span class="k-extra"> of {len(parts)}</span></span>'
            f'</div>'
            f'<div class="gp-banner">'
            f'<h3 title="{html.escape(headline)}">{headline_html}</h3>'
            f'<div class="gp-claim">'
            f'<div class="gp-claim-row"><span class="gp-claim-k">📍 Where</span>'
            f'{_gift_where_link(first_g["giver"], int(first_g.get("zid") or _gift_target_zid("", first_g) or 0))}</div>'
            f'<div class="gp-claim-row"><span class="gp-claim-k">🕒 When</span><span class="gp-claim-v">{html.escape(first_g["when"])}</span></div>'
            f'</div>'
            f'</div>'
            f'<div class="gp-choice-bar-wrap">'
            f'<div class="gp-choice-hint">Click any card to compare full stats, evolutions, moveset &amp; TMs below · Claiming marks your pick caught in Pokédex{" &amp; updates Rival/Pupil battles" if is_starter else ""}</div>'
            f'<div class="gp-choice-bar" style="--gp-ch-n:{len(parts)}">{"".join(opt_cards)}</div>'
            f'</div>'
            f'<div class="gp-choice-panes">{"".join(panes_html)}</div>'
            f'</article>'
        )

    def render_gift_pages(gifts: list[dict]) -> str:
        out: list[str] = []
        i = 0
        while i < len(gifts):
            grp = _gift_choice_group(gifts[i])
            if grp:
                batch = [gifts[i]]
                j = i + 1
                while j < len(gifts) and _gift_choice_group(gifts[j]) == grp:
                    batch.append(gifts[j])
                    j += 1
                if len(batch) > 1:
                    out.append(render_gift_choice_card(grp, batch))
                else:
                    out.append(render_gift_page_card(batch[0]))
                i = j
            else:
                out.append(render_gift_page_card(gifts[i]))
                i += 1
        return ''.join(out)

    # ------------------------------------------------------------------
    # Rebalanced In-Game Trades Renderer (Live from compiled a/1/6/3 + trades_gifts.json)
    # ------------------------------------------------------------------
    tg_data = json.loads((REPO / 'data' / 'vol2' / 'trades_gifts.json').read_text()) if (REPO / 'data' / 'vol2' / 'trades_gifts.json').exists() else {'trades': []}
    n163_rx = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/1/6/3')])
    _TRADE_CH_MAP = {
        24: 'ch-4', 25: 'ch-4',
        26: 'ch-6',
        27: 'ch-8',
        28: 'ch-10', 29: 'ch-10', 30: 'ch-10',
        31: 'ch-11',
        32: 'ch-12', 33: 'ch-12', 34: 'ch-12',
    }
    compiled_trades: list[dict] = []
    trades_by_ch: dict[str, list[dict]] = defaultdict(list)
    for tmeta in tg_data.get('trades', []):
        tidx = int(tmeta['index'])
        if tidx >= len(n163_rx.files):
            continue
        u = struct.unpack('<27I', bytes(n163_rx.files[tidx]))
        sp_id, fm, lv = u[1], u[2], u[3]
        ivs_rom = list(u[4:10])  # Raw ROM order: HP, Atk, Def, Spe, SpA, SpD (expected by guide-engine tradeIvsToDisplay)
        ivs = [u[4], u[5], u[6], u[8], u[9], u[7]]  # Standard display order: HP, Atk, Def, SpA, SpD, Spe
        ab_slot, nat_i, item_i, wsp_i = u[10], u[11], u[19], u[23]
        sp_nm = lut.species_names[sp_id]
        pidx_t = get_personal_entry_idx(n016_rx, sp_id, fm)
        pr_t = read_personal(bytes(n016_rx.files[pidx_t]))
        ab_ids = [pr_t['ability1'], pr_t['ability2'], pr_t['ability_hidden']]
        ab_nm = lut.ability_names[ab_ids[ab_slot]] if ab_slot < 3 and ab_ids[ab_slot] < len(lut.ability_names) else ''
        nat_nm = TRADE_NATURE_NAMES[nat_i] if nat_i < len(TRADE_NATURE_NAMES) else 'Random'
        item_nm = lut.item_names[item_i] if 0 < item_i < len(lut.item_names) else ''
        if item_nm:
            get_item_icon(item_nm)
        want_nm = tmeta.get('wanted_species') or (lut.species_names[wsp_i] if 0 < wsp_i < len(lut.species_names) else 'Any')
        disp_t = _form_disp_name(sp_id, sp_nm, fm)
        trec = {
            'index': tidx, 'category': tmeta.get('category', 'overworld'),
            'location': tmeta.get('location', ''), 'milestone': tmeta.get('milestone', ''),
            'want': want_nm, 'species': sp_nm, 'disp': disp_t, 'species_id': sp_id, 'form': fm,
            'level': lv, 'ability': ab_nm, 'nature': nat_nm, 'ivs': ivs, 'ivs_rom': ivs_rom,
            'item': item_nm, 'note': tmeta.get('note', ''), 'pr': pr_t,
        }
        compiled_trades.append(trec)
        if tidx in _TRADE_CH_MAP:
            trades_by_ch[_TRADE_CH_MAP[tidx]].append(trec)

    # Full-page static / gift / trade spreads + map pin anchors (before chapter HTML is rendered).
    # Interior (modal) maps hold most legendaries/gifts — process them too so pins get `ea`
    # and spreads weave under the parent overworld zone (not lost inside wild tables).
    script_events = extract_scripted_encounters(rom_rx, lut, n016_rx)
    special_spread_plan = build_special_spread_plan(
        maps_manifest,
        CHAPTER_GIFT_PAGES,
        script_events,
        lut.species_id,
        TRADE_ZID_MAP,
        compiled_trades,
        interior_manifest=interior_manifest,
    )
    _used_gift_ids.update(special_spread_plan.get('used_anchors') or [])

    def render_trade_card(tr: dict) -> str:
        pr_t = tr['pr']
        t_html = type_badge_img(TYPES[pr_t['type1']]) + ('' if pr_t['type1'] == pr_t['type2'] else ' ' + type_badge_img(TYPES[pr_t['type2']]))
        iv_s = '/'.join(str(v) for v in tr['ivs'])
        iv_rom_s = '/'.join(str(v) for v in tr['ivs_rom'])
        ic = item_img_tag(tr['item']) if tr['item'] else ''
        tr_rcv_pidx = _safe_pidx(tr["species"], tr["form"])
        want_pidx = _safe_pidx(tr['want'], 0) if tr['want'] != 'Any' else 0
        if tr['want'] != 'Any' and want_pidx:
            pr_w = read_personal(bytes(n016_rx.files[want_pidx]))
            wt_html = type_badge_img(TYPES[pr_w['type1']]) + ('' if pr_w['type1'] == pr_w['type2'] else ' ' + type_badge_img(TYPES[pr_w['type2']]))
            w_spr = mon_img_tag(tr['want'], 0, '', 'tr-w-spr', tr['want'])
            give_html = (
                f'<div class="tr-side clk-link" data-dex="{want_pidx}">{w_spr}'
                f'<div><div class="tr-side-lbl">GIVE</div><div class="tr-nm-row"><b>{html.escape(tr["want"])}</b></div>'
                f'<div class="t-pair" style="margin-top:3px">{wt_html}</div></div></div>'
            )
        else:
            give_html = (
                f'<div class="tr-side trc-any"><span class="trc-any-badge">{item_img_tag("Poké Ball")}</span>'
                f'<div><div class="tr-side-lbl">GIVE</div><div class="tr-nm-row"><b>Any Pokémon</b></div></div></div>'
            )
        return (
            f'<div class="tr-card">'
            f'<div class="tr-hdr">'
            f'{_trade_loc_label(tr, "tr-loc")}'
            f'<label class="trk-pill-lbl trk-pill-sm trk-cb-only" onclick="event.stopPropagation()" title="Mark trade completed" aria-label="Mark trade completed"><input type="checkbox" class="trk-cb" data-trk="trade:{tr["index"]}" data-trk-also="mon:{tr_rcv_pidx}"></label>'
            f'</div>'
            f'<div class="tr-body">'
            f'<div class="tr-swap">'
            f'{give_html}'
            f'<div class="tr-arrow">⇄</div>'
            f'<div class="tr-side tr-get clk-link" data-dex="{tr_rcv_pidx}" data-trade-lv="{tr["level"]}" '
            f'data-trade-nat="{html.escape(tr["nature"])}" data-trade-ab="{html.escape(tr["ability"])}" '
            f'data-trade-item="{html.escape(tr["item"])}" data-trade-ivs="{html.escape(iv_rom_s)}" '
            f'data-trade-loc="{html.escape(tr["location"])}">{mon_img_tag(tr["species"], tr["form"], "", "tr-g-spr", tr["disp"])}'
            f'<div><div class="tr-side-lbl">RECEIVE</div><div class="tr-nm-row"><b>{html.escape(tr["disp"])}</b> <span class="gp-lv-pill">Lv {tr["level"]}</span></div>'
            f'<div class="t-pair" style="margin-top:3px">{t_html}</div></div></div>'
            f'</div>'
            f'<div class="tr-specs">'
            f'<span><b>Nature:</b> {html.escape(tr["nature"])}</span>'
            f'<span><b>Ability:</b> <span class="clk-inline" data-ab-link="{html.escape(norm_key(tr["ability"]))}">{html.escape(tr["ability"])}</span></span>'
            f'<span><b>Held:</b> <span class="clk-inline" data-item-link="{html.escape(norm_key(tr["item"]))}">{ic}<b>{html.escape(tr["item"])}</b></span></span>'
            f'<span><b>IVs (HP/Atk/Def/SpA/SpD/Spe):</b> <code>{iv_s}</code></span>'
            f'</div>'
            f'<div class="tr-note"><span class="tr-ms">Helps: {html.escape(tr["milestone"])}</span> {html.escape(tr["note"])}</div>'
            f'</div></div>'
        )

    def render_trade_page(tp: dict) -> str:
        """Full-page trade spotlight (same collector-edition layout as gift/static spreads)."""
        tr = tp['trade']
        anc = str(tp.get('anchor') or f'trade-{tr["index"]}')
        _used_gift_ids.add(anc)
        pr_t = tr['pr']
        t_html = type_badge_img(TYPES[pr_t['type1']]) + (
            '' if pr_t['type1'] == pr_t['type2'] else ' ' + type_badge_img(TYPES[pr_t['type2']])
        )
        iv_s = '/'.join(str(v) for v in tr['ivs'])
        iv_rom_s = '/'.join(str(v) for v in tr['ivs_rom'])
        ic = item_img_tag(tr['item']) if tr['item'] else ''
        tr_rcv_pidx = _safe_pidx(tr['species'], tr['form'])
        gift_anchor_by_sp.setdefault((norm_key(tr['species']), int(tr['form'])), anc)
        want_pidx = _safe_pidx(tr['want'], 0) if tr['want'] != 'Any' else 0
        if tr['want'] != 'Any' and want_pidx:
            pr_w = read_personal(bytes(n016_rx.files[want_pidx]))
            wt_html = type_badge_img(TYPES[pr_w['type1']]) + (
                '' if pr_w['type1'] == pr_w['type2'] else ' ' + type_badge_img(TYPES[pr_w['type2']])
            )
            give_block = (
                f'<div class="gp-hero clk-card" data-dex="{want_pidx}">'
                f'{mon_img_tag(tr["want"], 0, "", "gp-hero-spr", tr["want"])}'
                f'<div style="flex:1"><div class="gp-hero-nm">Give · {html.escape(tr["want"])}</div>'
                f'<div style="margin:4px 0">{wt_html}</div></div></div>'
            )
        else:
            give_block = (
                f'<div class="gp-hero"><span class="trc-any-badge">{item_img_tag("Poké Ball")}</span>'
                f'<div style="flex:1"><div class="gp-hero-nm">Give · Any Pokémon</div></div></div>'
            )
        summary = tr.get('note') or (
            f'In-game trade at {tr["location"]} — receive {tr["disp"]} (Lv {tr["level"]}) '
            f'for {tr["want"]}.'
        )
        held_html = ''
        if tr['item']:
            held_html = (
                f' · {ic}<b class="clk-inline" data-item-link="{html.escape(norm_key(tr["item"]))}">'
                f'{html.escape(tr["item"])}</b>'
            )
        return (
            f'<article class="gift-page is-trade" id="{html.escape(anc)}">'
            f'<div class="gp-topbar card-stk-hdr">'
            f'<div class="stk-swap">'
            f'<span class="stk-kicker"><div class="gp-kicker" title="🤝 In-Game Trade · {html.escape(tr["location"])}">'
            f'🤝 IN-GAME TRADE · {html.escape(tr["location"].upper())} · Lv {tr["level"]}</div></span>'
            f'<span class="stk-ttl stk-ttl-light"><span class="stk-ttl-txt">'
            f'{html.escape(tr["disp"])} ⇄ {html.escape(tr["want"])}</span></span>'
            f'</div>'
            f'<label class="trk-pill-lbl trk-cb-only" onclick="event.stopPropagation()" title="Mark trade completed" aria-label="Mark trade completed">'
            f'<input type="checkbox" class="trk-cb" data-trk="trade:{tr["index"]}" data-trk-also="mon:{tr_rcv_pidx}"></label>'
            f'</div>'
            f'<div class="gp-banner">'
            f'<h3 title="{html.escape(tr["disp"])}">Trade for {html.escape(tr["disp"])}</h3>'
            f'<div class="gp-claim">'
            f'<div class="gp-claim-row"><span class="gp-claim-k">📍 Where</span>'
            f'{_trade_where_link(tr)}</div>'
            f'<div class="gp-claim-row"><span class="gp-claim-k">🏁 Helps</span>'
            f'<span class="gp-claim-v">{html.escape(tr["milestone"])}</span></div>'
            f'</div></div>'
            f'<div class="gp-grid">'
            f'<div class="gp-col-left">'
            f'{give_block}'
            f'<div class="gp-hero clk-card" data-dex="{tr_rcv_pidx}" data-trade-lv="{tr["level"]}" '
            f'data-trade-nat="{html.escape(tr["nature"])}" data-trade-ab="{html.escape(tr["ability"])}" '
            f'data-trade-item="{html.escape(tr["item"])}" data-trade-ivs="{html.escape(iv_rom_s)}" '
            f'data-trade-loc="{html.escape(tr["location"])}" style="margin-top:10px">'
            f'{mon_img_tag(tr["species"], tr["form"], "", "gp-hero-spr", tr["disp"])}'
            f'<div style="flex:1">'
            f'<div class="gp-hero-nm">Receive · {html.escape(tr["disp"])} '
            f'<span class="gp-lv-pill">Lv {tr["level"]}</span></div>'
            f'<div style="margin:4px 0">{t_html}</div>'
            f'<div class="gp-ab-line" style="margin-bottom:4px">'
            f'<b class="clk-inline" data-ab-link="{html.escape(norm_key(tr["ability"]))}">{html.escape(tr["ability"])}</b>'
            f' · {html.escape(tr["nature"])}{held_html}</div>'
            f'<div class="gp-bst-line">IVs · <code>{iv_s}</code> (HP/Atk/Def/SpA/SpD/Spe)</div>'
            f'</div></div>'
            f'<div class="gp-tips"><div class="gp-subhdr"><span class="gp-subhdr-t">🧠 Trade Notes</span></div>'
            f'<p class="gp-tips-sum">{_fmt_prose(summary)}</p></div>'
            f'</div>'
            f'<div class="gp-col-right">'
            f'<div class="gp-sbox">{_stat_bars_html(pr_t, pr_t)}</div>'
            f'<div class="gp-subhdr"><span class="gp-subhdr-t">📊 Received Stats</span>'
            f'<span class="gp-subhdr-meta">BST {pr_t["bst"]}</span></div>'
            f'<p class="gp-tips-sum">Nature, Ability and IVs are fixed.</p>'
            f'</div></div></article>'
        )

    # ------------------------------------------------------------------
    # Encounter Card Renderer (Spacious 40px Tiles + Progression Filtering!)
    # ------------------------------------------------------------------
    SEASON_NAMES = [('0', 'Spring'), ('1', 'Summer'), ('2', 'Autumn'), ('3', 'Winter')]
    _LAND_METHODS = {'grass', 'dark_grass', 'shimmering_grass'}
    _SURF_METHODS = {'surf', 'rippling_surf'}
    _ROD_METHODS = {'super_rod', 'rippling_rod'}

    def _chapter_unlocked_methods(ch_id: str) -> set[str] | None:
        """Return methods accessible on first reading of ch_id (None = all methods unlocked)."""
        if not ch_id or not ch_id.startswith('ch-'):
            return None
        try:
            cn = int(ch_id.split('-')[1])
        except Exception:
            return None
        if cn <= 5:
            # Ch. 1-5: On-foot grass & phenomena only (Surf unlocks in Ch. 6; Super Rod in Postgame Ch. 10)
            return set(_LAND_METHODS)
        if cn <= 9:
            # Ch. 6-9: Surf is unlocked! Super Rod still unlocks from Cedric Juniper in Nuvema Town (Postgame)
            return set(_LAND_METHODS | _SURF_METHODS)
        return None

    def render_method_rows(
        methods_dict: dict,
        methods_filter: set[str] | None = None,
        exclude_species: set[tuple[str, int]] | None = None,
    ) -> str:
        blocks = []
        for mname in ('grass', 'dark_grass', 'shimmering_grass', 'surf', 'rippling_surf', 'super_rod', 'rippling_rod'):
            if methods_filter is not None and mname not in methods_filter:
                continue
            if mname not in methods_dict or not methods_dict[mname]:
                continue
            lbl, fg, bg = METHOD_STYLE[mname]
            rows = aggregate_pool(mname, methods_dict[mname])
            if exclude_species:
                rows = [
                    (sp, fm, pct, mn, mx) for sp, fm, pct, mn, mx in rows
                    if (re.sub(r'[^a-z0-9]+', '', str(sp).lower()), int(fm)) not in exclude_species
                ]
            if not rows:
                continue
            chips = []
            for sp, fm, pct, mn, mx in rows:
                disp_sp = _mon_disp_name(sp, fm)
                lv_str = f'Lv {mn}' if mn == mx else f'Lv {mn}–{mx}'
                epidx = _safe_pidx(sp, fm)
                tb_enc = ''
                if epidx > 0 and epidx < len(n016_rx.files):
                    pr_e = read_personal(bytes(n016_rx.files[epidx]))
                    et1 = TYPES[pr_e['type1']]
                    et2 = TYPES[pr_e['type2']] if pr_e['type2'] != pr_e['type1'] else None
                    tb_enc = type_badge_img(et1, 't-img-sm') + (type_badge_img(et2, 't-img-sm') if et2 else '')
                cb_mon = f'<input type="checkbox" class="trk-cb trk-enc-cb" data-trk="mon:{epidx}" title="Mark {html.escape(disp_sp)} as caught" onclick="event.stopPropagation()">' if epidx > 0 else ''
                rare_cls = ' enc-rate-ultra' if pct <= 4 else (' enc-rate-rare' if pct <= 5 else '')
                rate_txt = f'★ {pct}%' if pct <= 4 else f'{pct}%'
                chips.append(
                    f'<div class="enc-chip clk-link" data-dex="{epidx}">'
                    f'{cb_mon}{mon_img_tag(sp, fm, "", "enc-spr", "")}'
                    f'<div class="enc-info">'
                    f'<div class="enc-row1"><b class="enc-sp">{html.escape(disp_sp)}</b><span class="enc-rate{rare_cls}"{(" title=\"Ultra-Rare 4% Encounter\"" if pct <= 4 else "")}>{rate_txt}</span></div>'
                    f'<div class="enc-row2"><span class="enc-types">{tb_enc}</span><span class="enc-lv">{lv_str}</span></div>'
                    f'</div></div>'
                )
            blocks.append(
                f'<div class="enc-method">'
                f'<div class="enc-mhdr" style="border-left:3px solid {fg};background:{bg}">'
                f'<span class="enc-badge" style="color:{fg};background:#fff;border-color:{fg}55">{lbl}</span>'
                f'<span class="enc-mcnt">{len(rows)} species</span>'
                f'</div>'
                f'<div class="enc-chips">{"".join(chips)}</div>'
                f'</div>'
            )
        return ''.join(blocks)

    rendered_enc_card_ids: set[int] = set()

    def render_encounter_card(
        loc: dict,
        display_title: str = '',
        uid_prefix: str = '',
        methods_filter: set[str] | None = None,
        ch_id: str = '',
        bt_href: str = '#unova-backtracking',
        explicit_id: str = '',
        exclude_species: set[tuple[str, int]] | None = None,
    ) -> str:
        eid = int(loc['enc_id'])
        card_id_attr = ''
        if explicit_id:
            card_id_attr = f' id="{html.escape(explicit_id)}"'
        elif eid not in rendered_enc_card_ids:
            rendered_enc_card_ids.add(eid)
            card_id_attr = f' id="enc-card-{eid}"'
        name = html.escape(display_title or loc.get('name') or f'Zone enc_{eid}')
        base_methods = loc.get('methods', {})
        sm = loc.get('season_methods') or {}

        # Determine which methods exist on this table vs which are unlocked on first reading of ch_id
        present_methods: set[str] = {m for m, sl in base_methods.items() if sl}
        for s_dict in sm.values():
            for m, sl in s_dict.items():
                if sl:
                    present_methods.add(m)
        if methods_filter is not None:
            present_methods &= methods_filter

        unlocked = _chapter_unlocked_methods(ch_id)
        deferred_methods: set[str] = set()
        eff_filter = methods_filter
        if unlocked is not None:
            cand_filter = (present_methods & unlocked)
            deferred_methods = present_methods - cand_filter
            eff_filter = cand_filter

        def _deferred_banner() -> str:
            if not deferred_methods:
                return ''
            lbls = [METHOD_STYLE[m][0].title() for m in ('surf', 'rippling_surf', 'super_rod', 'rippling_rod') if m in deferred_methods]
            has_surf = bool(deferred_methods & _SURF_METHODS)
            has_rod = bool(deferred_methods & _ROD_METHODS)
            req_s = 'Surf (Ch. 6) &amp; Super Rod (Postgame)' if (has_surf and has_rod) else ('Surf (Ch. 6)' if has_surf else 'Super Rod (Postgame)')
            return (
                f'<div class="enc-defer-bar">'
                f'<span>🧭 <b>Later-Access Pools Deferred:</b> {html.escape(" · ".join(lbls))} <em>({req_s})</em></span>'
                f'<a class="enc-defer-link" href="{html.escape(bt_href)}">Backtracking Sweep</a>'
                f'</div>'
            )

        # If ALL encounters in this zone are deferred (e.g. Aspertia City / Virbank City Surf+Rod-only water in Ch. 1-2),
        # show a clean compact backtracking notice on first visit instead of cluttering with Lv 40+ Rod tables!
        if deferred_methods and eff_filter is not None and not eff_filter:
            return (
                f'<div class="area-card area-deferred"{card_id_attr}>'
                f'<div class="area-hdr"><span class="area-title">{name}</span>'
                f'<span class="area-id">Wild Encounters</span></div>'
                f'{_deferred_banner()}'
                f'</div>'
            )

        if not sm:
            body = render_method_rows(base_methods, eff_filter, exclude_species=exclude_species)
            if not body:
                return ''
            return (
                f'<div class="area-card"{card_id_attr}>'
                f'<div class="area-hdr"><span class="area-title">{name}</span>'
                f'<span class="area-id">Wild Encounters</span></div>'
                f'{body}{_deferred_banner()}</div>'
            )
        # 4-Season interactive tabs!
        tabs_btn = []
        panels = []
        any_rows = False
        season_rows: list[tuple[str, str, str]] = []
        for skey, sname in SEASON_NAMES:
            merged = dict(base_methods)
            if skey != '0' and skey in sm:
                merged.update(sm[skey])
            rows_h = render_method_rows(merged, eff_filter, exclude_species=exclude_species)
            if rows_h:
                any_rows = True
            season_rows.append((skey, sname, rows_h))
        if not any_rows:
            return ''
        if len({rh for _, _, rh in season_rows}) == 1:
            body = season_rows[0][2]
            return (
                f'<div class="area-card"{card_id_attr}>'
                f'<div class="area-hdr"><span class="area-title">{name}</span>'
                f'<span class="area-id">Wild Encounters</span></div>'
                f'{body}{_deferred_banner()}</div>'
            )
        for skey, sname, rows_h in season_rows:
            act = ' active' if skey == '0' else ''
            pid = f'{uid_prefix}enc-{eid}-s{skey}'
            tabs_btn.append(
                f'<button type="button" class="st-btn{act}" data-season="{skey}" data-panel="{pid}" onclick="switchSeason(this,\'{pid}\')">{sname}</button>'
            )
            panels.append(
                f'<div class="st-panel{act}" id="{pid}">{rows_h if skey == "0" else f"<template class=st-tpl>{rows_h}</template>"}</div>'
            )
        return (
            f'<div class="area-card area-seasonal"{card_id_attr}>'
            f'<div class="area-hdr"><span class="area-title">{name}</span>'
            f'<span class="area-id"><span class="tag-season">4 SEASONS</span></span></div>'
            f'<div class="st-bar">{"".join(tabs_btn)}</div>'
            f'{"".join(panels)}{_deferred_banner()}</div>'
        )

    # ------------------------------------------------------------------
    # Route & Story Trainer Roster Renderer
    # ------------------------------------------------------------------
    def render_trainer_row(tr: dict, pin_code: str = '', zid: int | None = None, pin_idx: int | None = None, loc_hint: str = '', prio: int = 0) -> str:
        tid = int(tr['id'])
        dd_rt = get_tr_diff_delta(tid, zid)
        nm = html.escape(tr.get('name') or f'Trainer #{tid}')
        flbl, ffg, fbg = format_badge(tr.get('battle_format', 0))
        role = html.escape(str(tr.get('role') or 'route').replace('_', ' '))
        mons = tr.get('pokemon', [])
        max_lv = max((int(p['level']) for p in mons), default=0)
        mon_chips = []
        for slot_i, p in enumerate(mons):
            sp = p['species']
            fm = int(p.get('form', 0))
            lv = int(p['level'])
            ab = p.get('ability') or ''
            it = p.get('item') or ''
            m_list = p.get('moves', [])
            sid_r = lut.species_id(sp)
            sp_info_r = _compute_boss_stat_spread(tid, slot_i, p, sid_r, fm, it)
            if sp_info_r['is_mega'] and it:
                ab = mega_ability_by_sp_item.get((sid_r, lut.item_id(it)), ab)
            eff_pidx = get_personal_entry_idx(n016_rx, sid_r, mega_form_by_sp_item[(sid_r, lut.item_id(it))] if sp_info_r['is_mega'] else fm)
            pr_rt = read_personal(bytes(n016_rx.files[eff_pidx]))
            rt_t1 = TYPES[pr_rt['type1']]
            rt_t2 = TYPES[pr_rt['type2']] if pr_rt['type2'] != pr_rt['type1'] else None
            rt_type_pills = (
                f'<span class="rt-types">'
                f'<span class="rt-type tp-{rt_t1.lower()}">{rt_t1}</span>'
                + (f'<span class="rt-type tp-{rt_t2.lower()}">{rt_t2}</span>' if rt_t2 else '')
                + '</span>'
            )

            def _rt_move_chip(mnm_c: str) -> tuple[int | None, str]:
                try:
                    mmid_c = lut.move_id(mnm_c)
                    md_c = read_move(bytes(n021_rx.files[mmid_c]))
                    mtype_c = TYPES[md_c['type']]
                    is_stab_c = md_c['category'] in (1, 2) and (mtype_c == rt_t1 or (rt_t2 is not None and mtype_c == rt_t2))
                    stab_attr_c = ' data-stab="1"' if is_stab_c else ''
                    return mmid_c, (
                        f'<span class="clk-inline rt-mv-chip" data-move-link="{mmid_c}" '
                        f'data-mv-type="{mtype_c.lower()}"{stab_attr_c}>{html.escape(mnm_c)}</span>'
                    )
                except Exception:
                    return None, f'<span class="rt-mv-chip">{html.escape(mnm_c)}</span>'

            mv_ids_r = []
            mv_spans = []
            for mnm in m_list:
                mmid_out, chip_html = _rt_move_chip(mnm)
                if mmid_out is not None:
                    mv_ids_r.append(mmid_out)
                mv_spans.append(chip_html)
            if it:
                referenced_items_norm.add(norm_key(it))
            tmk = f'{tid}:{slot_i}'
            rt_g = _compute_trainer_slot_gender(tid, slot_i, eff_pidx)
            if tmk not in trainer_mon_db:
                trainer_mon_db[tmk] = {
                    'tr': tr.get('name') or f'Trainer #{tid}',
                    'md': str(tr.get('role') or 'route').replace('_', ' ').title(),
                    'f': flbl, 'tid': tid, 'i': eff_pidx, 'lv': lv, 'dd': dd_rt, 'g': rt_g,
                    'ab': ab, 'it': it, 'mvs': mv_ids_r,
                    'st': sp_info_r['stats'], 'bs': sp_info_r['bases'],
                    'nat': sp_info_r['nature'], 'pi': sp_info_r['plus_i'], 'mi': sp_info_r['minus_i'],
                    'iv': sp_info_r['ivs'], 'ev': sp_info_r['evs'], 'mg': 1 if sp_info_r['is_mega'] else 0,
                    **({'tr3': sp_info_r['tr3']} if sp_info_r.get('tr3') else {}),
                    **({'preMegaSpe': n016_rx.files[get_personal_entry_idx(n016_rx, sid_r, fm)][3]} if sp_info_r['is_mega'] else {}),
                    **({'sh': 1} if sp_info_r.get('is_shiny') else {}),
                }
            it_str = f' @ <span class="clk-inline" data-item-link="{html.escape(norm_key(it))}">{html.escape(it)}</span>' if it else ''
            ab_str = f' [<span class="clk-inline" data-ab-link="{html.escape(norm_key(ab))}">{html.escape(ab)}</span>]' if ab else ''
            is_sh_r = bool(sp_info_r.get('is_shiny'))
            sh_pill_r = ' <span class="shiny-boss-tag" title="Guaranteed Shiny in battle!">✨ SHINY</span>' if is_sh_r else ''
            rt_g_html = _fmt_gender_badge_html(rt_g)
            spr = mon_img_tag(sp, fm, it, cls='rt-spr', shiny=is_sh_r)
            sp_disp_rt = _mon_disp_name(sp, fm)
            move_html = ' '.join(mv_spans)
            if plan := tr.get('challenge'):
                edit = plan['sets'][slot_i]
                alt_item = edit['item']
                if alt_item:
                    referenced_items_norm.add(norm_key(alt_item))
                alt_moves = ' '.join(_rt_move_chip(m)[1] for m in edit['moves'])
                alt_it = (f' @ <span class="clk-inline" data-item-link="{html.escape(norm_key(alt_item))}">'
                          f'{html.escape(alt_item)}</span>') if alt_item else ''
                it_str = f'<span class="route-standard">{it_str}</span><span class="route-challenge">{alt_it}</span>'
                move_html = f'<span class="route-standard">{move_html}</span><span class="route-challenge">{alt_moves}</span>'
            mon_chips.append(
                f'<div class="rt-mon clk-card{" shiny-card" if is_sh_r else ""}" data-trmon="{tmk}" data-gender="{rt_g}">'
                f'{spr}<div class="rt-mon-body">'
                f'<div class="rt-mon-top"><b>{html.escape(sp_disp_rt)}</b>{rt_g_html}{rt_type_pills} <span class="rt-lv" data-lv-b="{lv}" data-lv-tid="{tid}" data-lv-d="{dd_rt}" data-lv-p="Lv ">Lv {lv}</span>{sh_pill_r}'
                f'<span class="rt-ab">{ab_str}{it_str}</span></div>'
                f'<div class="rt-mvs">{move_html}</div>'
                f'</div></div>'
            )
        search_txt = f"{nm} tr_{tid} {flbl} {role} {' '.join(_mon_disp_name(p['species'], int(p.get('form', 0))) for p in mons)}".lower()
        search_txt += ' ' + trainer_terms.get(tid, '').lower()
        pin_badge = f'<span class="rt-pin-code">{html.escape(pin_code)}</span>' if pin_code else ''
        hi_attrs = (
            f' onmouseenter="hiZonePin({zid},{pin_idx},true)" onmouseleave="hiZonePin({zid},{pin_idx},false)"'
            if (zid is not None and pin_idx is not None) else ''
        )
        card_id = f'tr-z{zid}-{tid}' if zid is not None else f'tr-id-{tid}'
        id_attr = f' id="{card_id}"'
        if tid not in rendered_trainer_anchor or zid is not None:
            rendered_trainer_anchor[tid] = card_id
        _rt_loc = (
            zid_to_title.get(int(zid), '') if zid is not None else ''
        ) or loc_hint or str(tr.get('location') or tr.get('zone') or '').strip() or _cur_ch_ctx.get('lbl', '')
        _rt_role = 'Gym Trainer' if prio == 1 else (str(tr.get('role') or 'Route Trainer').replace('_', ' ').title())
        _register_trainer_meta(
            tid, name=str(tr.get('name') or f'Trainer #{tid}'), role=_rt_role,
            fmt=flbl, loc=_rt_loc, zid=zid, anchor=card_id, prio=prio, pin=pin_code
        )
        rt_trk_key = _trainer_trk_key(tid)
        tactics = ''
        warning = ''
        if lesson := specialist_lessons.get(tid):
            search_txt += f' specialist {lesson}'.lower()
            warning = (f'<div class="trainer-warning"><span class="lesson-badge">Specialist</span>'
                       f'<span>{html.escape(lesson)}</span></div>')
        if watch := tough_trainers.get(tid):
            search_txt += ' '.join([' tough challenging', watch['label'], watch['title'], watch['tip'],
                                    watch['plan'], *watch['responses'], watch['window'], watch['prize'],
                                    watch['access'], watch['rest']]).lower()
            warning = (f'<div class="trainer-warning"><span class="tough-badge">{watch["label"]}</span>'
                       f'<span class="route-challenge">{html.escape(watch["title"])}</span></div>')
            warning += f'<div class="rt-mvs">{html.escape(watch["access"])} · {html.escape(watch["rest"])}</div>'
            if watch['recovery']:
                warning += '<div class="rt-mvs">Two tough trainers are in this area. Heal between fights.</div>'
            if tid in minibosses:
                tactics = f'<div class="route-standard rt-mvs">{html.escape(watch["tip"])}</div>'
        if plan := tr.get('challenge'):
            tactics += (f'<div class="route-challenge rt-mvs">'
                       f'{html.escape(plan["plan"])} {html.escape(" ".join(plan["responses"]))}</div>')
        if tr.get('victory_item'):
            tactics += f'<div class="rt-mvs">Prize · {html.escape(tr["victory_item"])}</div>'
        return (
            f'<div class="rt-card"{id_attr} data-tid="{tid}" data-fmt="{flbl.lower()}" data-q="{html.escape(search_txt)}"{hi_attrs}>'
            f'<div class="rt-hdr clk-tr-hdr" data-trainer-link="{tid}" title="Click to view trainer sprite, location &amp; full team">'
            f'<span class="rt-name">{pin_badge}{nm}</span>'
            f'<span class="rt-meta">'
            f'<span class="fmt-pill" style="color:{ffg};background:{fbg}">{flbl}</span>'
            f'<span class="rt-id" data-lv-b="{max_lv}" data-lv-tid="{tid}" data-lv-d="{dd_rt}" data-lv-p="Lv ">Lv {max_lv}</span>'
            f'<label class="trk-pill-lbl trk-pill-sm trk-cb-only rt-hdr-cb" onclick="event.stopPropagation()" title="Mark trainer defeated" aria-label="Mark trainer defeated">'
            f'<input type="checkbox" class="trk-cb" data-trk="{html.escape(rt_trk_key)}"></label>'
            f'</span></div>'
            f'{warning}<div class="rt-party">{"".join(mon_chips)}</div>{tactics}'
            f'</div>'
        )

    def render_scripted_encounter_card(sc: dict) -> str:
        accent = sc.get('accent', '#7c3aed')
        avail_tids = [int(tid) for tid in sc.get('tids', []) if int(tid) not in rendered_trainer_ids]
        t_objs = []
        for tid_i in avail_tids:
            t_obj = all_tr_by_id.get(tid_i) or get_live_trainer(tid_i)
            if t_obj:
                t_objs.append(t_obj)
        if not t_objs:
            return ''

        def _short_trainer_cap(t_rec: dict) -> str:
            _tid_c = int(t_rec['id'])
            raw_p = (rom_tr_nms[_tid_c] if _tid_c < len(rom_tr_nms) else '').strip()
            raw_p = re.sub(r'[⑭⑮♂♀⒆⒇]+', '', raw_p).strip()
            if raw_p and raw_p not in ('-', '---', '???'):
                # Collapse accidental duplicate words like "Wattson Wattson"
                parts = raw_p.split()
                if len(parts) == 2 and parts[0].lower() == parts[1].lower():
                    return parts[0]
                return raw_p
            s = re.sub(r'\s*\([^)]*\)\s*$', '', str(t_rec.get('name') or f'Trainer #{_tid_c}')).strip()
            s = re.sub(r'[⑭⑮♂♀⒆⒇]+', '', s).strip()
            parts = s.split()
            return parts[-1] if parts else s

        # Collect up to 4 canonical opponent portraits for the mini-boss hero box
        # (collapsing starter/same-character variants while keeping distinct teammates like Kimono Girls/Battle Co)
        seen_mb_keys: set[str] = set()
        port_entries: list[tuple[int, int, str]] = []
        for t_obj in t_objs:
            _raw_tid = int(t_obj['id'])
            if _raw_tid in _NON_OPPONENT_TIDS:
                continue
            _c_tid = _SAME_CHAR_VAR_CANON.get(_raw_tid, _raw_tid)
            _okey = _trainer_trk_key(_c_tid)
            if _okey in seen_mb_keys:
                continue
            s_idx = get_trainer_sprite_idx(_c_tid)
            if s_idx is not None:
                seen_mb_keys.add(_okey)
                _full_nm = _clean_tr_disp_name(_c_tid)
                port_entries.append((_c_tid, s_idx, _full_nm))
                if len(port_entries) >= 4:
                    break

        # Render every mini-boss trainer using full Boss-style cards with automatic starter/season variant switching!
        mb_tr_keys = list(dict.fromkeys(_trainer_trk_key(t) for t in avail_tids if t not in _NON_OPPONENT_TIDS))
        if not mb_tr_keys and avail_tids:
            mb_tr_keys = [_trainer_trk_key(avail_tids[0])]
        mb_is_group = len(mb_tr_keys) > 1
        if len(mb_tr_keys) == 1:
            mb_trk_html = (
                f'<label class="trk-pill-lbl trk-cb-only" onclick="event.stopPropagation()" title="Mark battle defeated" aria-label="Mark battle defeated">'
                f'<input type="checkbox" class="trk-cb" data-trk="{html.escape(mb_tr_keys[0])}"></label>'
            )
        elif len(mb_tr_keys) > 1:
            mb_trk_html = (
                f'<label class="trk-pill-lbl trk-cb-only" onclick="event.stopPropagation()" title="Mark all {len(mb_tr_keys)} trainers defeated" aria-label="Mark all trainers defeated">'
                f'<input type="checkbox" class="trk-cb" data-trk="mb:{avail_tids[0]}" data-trk-group="{html.escape(",".join(mb_tr_keys))}"></label>'
            )
        else:
            mb_trk_html = ''
        multi_char = len(port_entries) > 1
        teams_packed = _render_variant_or_teams(avail_tids, accent, use_portraits=multi_char, show_tr_cb=mb_is_group)

        title_clean = re.sub(r'^(?:[⚡🌟💎🔥🌊🌿⚔🏆🎯✨🎁💰🔓👷🌌]\ufe0f?\s*)+', '', str(sc.get('title', ''))).strip()
        sub_clean = str(sc.get('sub', '') or '').strip()
        loc_raw = str(sc.get('loc', '') or '').strip()
        loc_clean = re.sub(
            r'\s*\((?:right after|right before|return after|spawns after|after claiming|requires |immediately after)[^)]*\)\s*$',
            '', loc_raw, flags=re.I
        ).strip()
        kind_txt = str(sc.get('kind') or '').strip() or 'MINI-BOSS ENCOUNTER'
        rew_raw = str(sc.get('reward', '') or '').strip()
        mb_max_lv = max((int(p['level']) for t in t_objs for p in t.get('pokemon', [])), default=0)
        _mb_zid = int(sc['meta_zid']) if sc.get('meta_zid') else (int(sc['zid']) if sc.get('zid') else None)
        mb_dd = get_tr_diff_delta(avail_tids[0], _mb_zid) if avail_tids else 0
        mb_kicker_loc = f'MINI-BOSS · {loc_clean.upper()}' if loc_clean else 'MINI-BOSS'
        mb_lv_pill_html = (
            f'<span class="mb-lv-pill" data-lv-b="{mb_max_lv}" data-lv-tid="{avail_tids[0]}" data-lv-d="{mb_dd}" data-lv-p="Lv ">Lv {mb_max_lv}</span>'
            if mb_max_lv > 0 else ''
        )
        if rew_raw:
            _has_lead_ico = bool(re.match(r'^[^\w\s]', rew_raw))
            _rew_disp = rew_raw if _has_lead_ico else f'🎁 {rew_raw}'
            mb_stats_bar_html = (
                f'<div class="mp-stats-bar mb-stats-bar">'
                f'<div class="mp-stat-cell mp-stat-cap">'
                f'<span class="mp-stat-lbl">ACE LEVEL</span>'
                f'<span class="mp-stat-val" data-lv-b="{mb_max_lv}" data-lv-tid="{avail_tids[0]}" data-lv-d="{mb_dd}" data-lv-p="Lv ">Lv {mb_max_lv}</span>'
                f'</div>'
                f'<div class="mp-stat-cell">'
                f'<span class="mp-stat-lbl">VICTORY REWARD</span>'
                f'<span class="mp-stat-val">{html.escape(_rew_disp)}</span>'
                f'</div></div>'
            )
        else:
            mb_stats_bar_html = ''
        mb_sub_html = f'<div class="mb-sub">{html.escape(sub_clean)}</div>' if sub_clean else ''
        mb_loc_html = f'<div class="mb-loc">📍 {html.escape(loc_clean)}</div>' if loc_clean else ''
        mb_desc_html = f'<div class="mb-desc">{_fmt_prose(sc.get("desc", ""))}</div>' if sc.get('desc') else ''
        mb_strat_html = render_curriculum_strategy_box(avail_tids)
        mb_id = f'mb-tr-{avail_tids[0]}' if avail_tids else ''
        mb_id_attr = f' id="{mb_id}"' if mb_id else ''
        _mb_role = re.sub(r'^[^\w]+', '', str(kind_txt or '')).strip() or 'Mini-Boss'
        _mb_loc = loc_clean or title_clean or _cur_ch_ctx.get('lbl', '')
        for _mtid in avail_tids:
            _register_trainer_meta(_mtid, role=_mb_role, loc=_mb_loc, zid=_mb_zid, anchor=mb_id, prio=2)
        n_ports = len(port_entries)
        if n_ports == 1:
            _ptid, _psidx, _pnm = port_entries[0]
            _mb_box_html = (
                f'<div class="mb-port-box mb-port-single is-click" style="--mb-acc:{accent}"{_tr_link_attrs(_ptid, _pnm)}>'
                f'<img class="mb-portrait img-shimmer" data-trspr="{_psidx}" src="{BLANK_GIF}" width="80" height="80" decoding="async" alt="{html.escape(_pnm)}">'
                f'</div>'
            )
            hero_id_html = (
                f'<div class="mb-id-row">'
                f'<div class="mb-portraits">{_mb_box_html}</div>'
                f'<div class="mb-id-text">'
                f'<h4 class="mb-title">{html.escape(title_clean)}</h4>'
                f'{mb_sub_html}'
                f'{mb_loc_html}'
                f'</div></div>'
            )
        elif n_ports >= 2:
            _mb_qs = []
            for _idx, (_ptid, _psidx, _pnm) in enumerate(port_entries[:4], 1):
                _dup_nm = sum(1 for _, _, _x in port_entries[:4] if _x == _pnm) > 1
                _tip_nm = f'{_pnm} #{_idx}' if _dup_nm else _pnm
                _mb_qs.append(
                    f'<div class="mb-port-q is-click"{_tr_link_attrs(_ptid, _tip_nm)}>'
                    f'<img class="mb-port-q-img img-shimmer" data-trspr="{_psidx}" src="{BLANK_GIF}" width="40" height="40" decoding="async" alt="{html.escape(_tip_nm)}">'
                    f'</div>'
                )
            _mb_box_html = f'<div class="mb-port-box mb-port-quad is-n{len(_mb_qs)}" style="--mb-acc:{accent}">{"".join(_mb_qs)}</div>'
            hero_id_html = (
                f'<div class="mb-id-row">'
                f'<div class="mb-portraits">{_mb_box_html}</div>'
                f'<div class="mb-id-text">'
                f'<h4 class="mb-title">{html.escape(title_clean)}</h4>'
                f'{mb_sub_html}'
                f'{mb_loc_html}'
                f'</div></div>'
            )
        else:
            hero_id_html = (
                f'<div class="mb-id-row mb-no-ports">'
                f'<div class="mb-id-text">'
                f'<h4 class="mb-title">{html.escape(title_clean)}</h4>'
                f'{mb_sub_html}'
                f'{mb_loc_html}'
                f'</div></div>'
            )
        return (
            (render_gym_floor(sc['gym_floor']) if sc.get('gym_floor') else '')
            + f'<div class="mb-card"{mb_id_attr} data-mb-accent="{html.escape(accent)}" data-mb-loc="{html.escape(loc_clean)}">'
            f'<div class="mb-topbar card-stk-hdr" style="border-top:4px solid {accent}">'
            f'<div class="stk-swap">'
            f'<span class="stk-kicker">'
            f'<span class="mb-kind-pill" title="{html.escape(kind_txt)}" style="background:{accent};color:{_contrast_fg(accent)}">{html.escape(kind_txt)}</span>'
            f'<span class="mb-kicker-loc">{html.escape(mb_kicker_loc)}</span>'
            f'</span>'
            f'<span class="stk-ttl"><span class="stk-dot" style="background:{accent}"></span><span class="stk-ttl-txt">{html.escape(title_clean)}</span></span>'
            f'</div>'
            f'<div class="mb-topbar-meta">{mb_lv_pill_html}{mb_trk_html}</div>'
            f'</div>'
            f'<div class="mb-hdr">'
            f'{hero_id_html}'
            f'{mb_stats_bar_html}'
            f'{mb_desc_html}'
            f'</div>'
            f'<div class="mb-body">{teams_packed}{mb_strat_html}</div>'
            f'</div>'
        )

    # Emit real zone anchors in reading order, even for small cards in the
    # chapter shell. The web app fills each slot with its interactive layout.
    gym_floors: dict[str, list[dict]] = defaultdict(list)
    for room in interior_manifest:
        if room.get('boss_anchor'):
            gym_floors[room['boss_anchor']].append(room)
    rendered_floors: set[int] = set()

    def render_gym_floor(zid: int) -> str:
        if zid in rendered_floors:
            return ''
        rendered_floors.add(zid)
        return f'<div id="zone-{zid}" data-gym-layout="{zid}"></div>'

    def render_gym_interior_card(slug: str) -> str:
        rooms = sorted(gym_floors.get(f'boss-{slug}', []), key=lambda room: room['zid'])
        ginfo = GYM_INTERIOR_TRAINERS.get(slug)
        if not ginfo:
            return ''.join(render_gym_floor(room['zid']) for room in rooms)
        if not rooms:
            raise ValueError(f'Missing gym layout for {slug}')
        # Scripted battles may have no NPC pin. In that case use the arena.
        floor_by_tid = {p['id']: room['zid'] for room in rooms for p in room['pins']
                        if p['k'] == 'trainer' and 'id' in p}
        cards = defaultdict(list)
        for tid in ginfo['tids']:
            zid = floor_by_tid.get(tid, rooms[-1]['zid'])
            trainer = all_tr_by_id.get(tid) or get_live_trainer(tid)
            if not trainer or tid in rendered_trainer_ids:
                raise ValueError(f'Missing or misplaced {slug} gym trainer {tid}')
            rendered_trainer_ids.add(tid)
            cards[zid].append(render_trainer_row(trainer, zid=zid, loc_hint=ginfo['gym'], prio=1))
        gym_short = re.sub(r'\s+(?:City|Town)\s+Gym\b.*$', ' Gym', ginfo['gym'])
        parts = []
        for room in rooms:
            zid = room['zid']
            parts.append(render_gym_floor(zid))
            if not cards[zid]:
                continue
            note = f'<div class="gym-lead-note">⚡ {_fmt_prose(ginfo["note"])}</div>' if ginfo.get('note') else ''
            parts.append(
                f'<div class="gym-lead-card" data-gym-zone="{zid}">'
                f'<div class="gym-lead-hdr">🏛 {html.escape(gym_short)} Trainers ({len(cards[zid])})</div>'
                f'{note}<div class="rs-tr-grid">{"".join(cards[zid])}</div></div>'
            )
        return ''.join(parts)

    def render_key_item_tip_card(kt: dict) -> str:
        ic_html = item_img_tag(kt['icon'], 'ki-tip-spr') if kt.get('icon') else ''
        if not ic_html:
            ic_html = f'<span class="ki-tip-emoji" aria-hidden="true">{html.escape(kt.get("fallback", "🔑"))}</span>'
        pts = ''.join(
            f'<li><b>{html.escape(pk)}</b> {_fmt_prose(pv)}</li>'
            for pk, pv in kt.get('points', [])
        )
        giver_s = f'<span class="ki-tip-giver">🎁 {html.escape(kt["giver"])}</span>' if kt.get('giver') else ''
        _ki_b_raw = str(kt.get("badge", "KEY ITEM TIP"))
        _ki_b_short = re.sub(r'\bUNLOCKED\s*·\s*', '· ', _ki_b_raw)
        return (
            f'<aside class="ki-tip-card">'
            f'<div class="ki-tip-meta"><span class="ki-tip-badge" title="{html.escape(_ki_b_raw)}">{html.escape(_ki_b_short)}</span>{giver_s}</div>'
            f'<div class="ki-tip-hdr">'
            f'<div class="ki-tip-ico">{ic_html}</div>'
            f'<h5 class="ki-tip-title" title="{html.escape(kt["title"])}">{html.escape(kt["title"])}</h5>'
            f'</div>'
            f'<ul class="ki-tip-list">{pts}</ul>'
            f'</aside>'
        )

    def render_story_event_card(ev: dict) -> str:
        ev_id = str(ev.get('ev_id', ''))
        ev_zid = int(ev.get('ev_zid', 0))
        ev_code = str(ev.get('ev_code', 'E'))
        badge_s = str(ev.get('badge', 'STORY EVENT'))
        title_s = str(ev.get('title', ''))
        body_s = _fmt_prose(str(ev.get('body', '')))
        rew_s = str(ev.get('reward', ''))
        trk_k = f'ev:{ev_zid}:{ev_code}'
        map_jump = (
            f'<a class="ev-map-jump" href="#zone-{ev_zid}" onclick="event.preventDefault();scrollToMapTarget(\'zone-{ev_zid}\')" '
            f'title="Jump back to {html.escape(ev.get("ev_zone_title", "Area Map"))}">🗺 Map ↑</a>'
        ) if ev_zid > 0 else ''
        rew_html = f'<div class="ev-beat-rew">{html.escape(rew_s)}</div>' if rew_s else ''
        tr_html = ''
        if ev.get('tids'):
            t_cards = []
            for tid_v in ev['tids']:
                tid_i = int(tid_v)
                t_obj = all_tr_by_id.get(tid_i) or get_live_trainer(tid_i)
                if t_obj:
                    rendered_trainer_ids.add(tid_i)
                    t_cards.append(render_trainer_row(t_obj, pin_code=ev_code, loc_hint=ev.get('ev_zone_title', ''), prio=2))
            if t_cards:
                tr_html = f'<div class="ev-beat-trs rs-tr-grid">{"".join(t_cards)}</div>'
        return (
            f'<aside class="ev-beat-card" id="{html.escape(ev_id)}">'
            f'<div class="ev-beat-top">'
            f'<span class="ev-beat-code">{html.escape(ev_code)}</span>'
            f'<span class="ev-beat-badge">⚡ {html.escape(badge_s)}</span>'
            f'<div class="ev-beat-acts">{map_jump}'
            f'<label class="trk-pill-lbl trk-cb-only" onclick="event.stopPropagation()" title="Mark story event completed" aria-label="Mark story event completed">'
            f'<input type="checkbox" class="trk-cb" data-trk="{html.escape(trk_k)}"></label></div>'
            f'</div>'
            f'<h5 class="ev-beat-title">{html.escape(title_s)}</h5>'
            f'<p class="ev-beat-body">{body_s}</p>'
            f'{rew_html}{tr_html}'
            f'</aside>'
        )

    def _weave_story_beats(
        stages: list[tuple],
        dossiers: list[dict],
        scripted: list[dict],
        gifts: list[dict],
        tips: list[dict] | None = None,
        events: list[dict] | None = None,
        unattached_gifts_first: bool = False,
    ) -> list[str]:
        """Weave walkthrough stage cards seamlessly with their attached story events, battles, dossiers, gifts & key item tips."""
        stage_ids = {st[0] for st in stages}
        att_d: dict[str, list[dict]] = defaultdict(list)
        att_s: dict[str, list[dict]] = defaultdict(list)
        att_g: dict[str, list[dict]] = defaultdict(list)
        att_t: dict[str, list[dict]] = defaultdict(list)
        att_e: dict[str, list[dict]] = defaultdict(list)
        rem_d: list[dict] = []
        rem_s: list[dict] = []
        rem_g: list[dict] = []
        rem_t: list[dict] = []
        rem_e: list[dict] = []
        for d in dossiers:
            ak = d.get('after_stage')
            (att_d[ak] if ak in stage_ids else rem_d).append(d)
        for sc in scripted:
            ak = sc.get('after_stage')
            (att_s[ak] if ak in stage_ids else rem_s).append(sc)
        for g in gifts:
            ak = g.get('after_stage')
            (att_g[ak] if ak in stage_ids else rem_g).append(g)
        for kt in (tips or []):
            ak = kt.get('after_stage')
            (att_t[ak] if ak in stage_ids else rem_t).append(kt)
        for ev in (events or []):
            ak = ev.get('after_stage')
            (att_e[ak] if ak in stage_ids else rem_e).append(ev)

        def _render_batch(ds: list[dict], scs: list[dict], gs: list[dict], kts: list[dict], evs: list[dict], gifts_first: bool = False, stage: str = '') -> list[str]:
            out: list[str] = []
            if gifts_first and gs:
                out.append(render_gift_pages(gs))
                gs = []
            mixed: list[tuple[int, int, int, str, dict]] = []
            for _i, ev in enumerate(evs):
                mixed.append((int(ev.get('order', 45)), 0, _i, 'e', ev))
            for _i, kt in enumerate(kts):
                mixed.append((int(kt.get('order', 80)), 1, _i, 't', kt))
            for _i, d in enumerate(ds):
                mixed.append((int(d.get('order', 50)), 2, _i, 'd', d))
            for _i, sc in enumerate(scs):
                mixed.append((int(sc.get('order', 60)), 3, _i, 's', sc))
            for _i, g in enumerate(gs):
                mixed.append((int(g.get('order', 70)), 4, _i, 'g', g))
            for _i, (order, spread) in enumerate(unlocked_maps.pop(stage, [])):
                mixed.append((order, 5, _i, 'map', {'html': spread}))
            mixed.sort(key=lambda x: (x[0], x[1], x[2]))
            g_buf: list[dict] = []
            def _flush_gifts() -> None:
                if g_buf:
                    out.append(render_gift_pages(list(g_buf)))
                    g_buf.clear()
            for _, _, _, _k, _obj in mixed:
                if _k == 'g':
                    g_buf.append(_obj)
                else:
                    _flush_gifts()
                    if _k == 'map':
                        out.append(_obj['html'])
                    elif _k == 'e':
                        out.append(render_story_event_card(_obj))
                    elif _k == 't':
                        out.append(render_key_item_tip_card(_obj))
                    elif _k == 'd':
                        out.append(render_story_dossier_card(_obj))
                    else:
                        sc_h = render_scripted_encounter_card(_obj)
                        if sc_h:
                            out.append(sc_h)
            _flush_gifts()
            return out

        out_parts: list[str] = []
        for st in stages:
            out_parts.append(render_walkthrough_stage_card(st))
            out_parts.extend(_render_batch(att_d.get(st[0], []), att_s.get(st[0], []), att_g.get(st[0], []), att_t.get(st[0], []), att_e.get(st[0], []), stage=st[0]))
        out_parts.extend(_render_batch(rem_d, rem_s, rem_g, rem_t, rem_e, gifts_first=unattached_gifts_first))
        return out_parts

    def render_post_gym_section(ch_id: str, post_maps_html: str = '') -> str:
        pg_stages = POST_GYM_WALKTHROUGHS.get(ch_id, [])
        pg_dossiers = [d for d in CHAPTER_STORY_DOSSIERS.get(ch_id, []) if d.get('placement') == 'post_gym']
        pg_encs = [sc for sc in SCRIPTED_ENCOUNTERS.get(ch_id, []) if sc.get('placement') == 'post_gym']
        pg_gifts = [g for g in CHAPTER_GIFT_PAGES.get(ch_id, []) if g.get('placement') == 'post_gym']
        pg_tips = [kt for kt in KEY_ITEM_TIPS.get(ch_id, []) if kt.get('placement') == 'post_gym']
        pg_events = [ev for ev in woven_events_by_ch.get(ch_id, []) if ev.get('placement') == 'post_gym']
        if not pg_stages and not pg_dossiers and not pg_encs and not pg_gifts and not pg_tips and not pg_events and not post_maps_html:
            return ''
        parts: list[str] = []
        if post_maps_html:
            parts.append(f'<div class="atlas-stack">{post_maps_html}</div>')
        parts.extend(_weave_story_beats(pg_stages, pg_dossiers, pg_encs, pg_gifts, tips=pg_tips, events=pg_events, unattached_gifts_first=False))
        return f'<div class="ch-tail-beats">{"".join(parts)}</div>'

    def render_route_trainers_panel(chapter_id: str, trainers: list[dict], title: str) -> str:
        if not trainers:
            return ''
        trainers_sorted = sorted(trainers, key=lambda t: (max(p['level'] for p in t['pokemon']), int(t['id'])))
        fmt_counts = defaultdict(int)
        for t in trainers_sorted:
            fmt_counts[format_badge(t.get('battle_format', 0))[0]] += 1
        fmt_summary = ' · '.join(f'{k}: {v}' for k, v in fmt_counts.items())
        _panel_loc = f'{_cur_ch_ctx["lbl"]} · Sub-Area / Interior' if _cur_ch_ctx.get('lbl') else title
        cards = ''.join(render_trainer_row(t, loc_hint=_panel_loc) for t in trainers_sorted)
        return (
            f'<details class="rt-details" id="rt-{chapter_id}">'
            f'<summary class="rt-summary">'
            f'<span>📋 {html.escape(title)} ({len(trainers_sorted)} Trainers)</span>'
            f'<span class="rt-sum-meta">{fmt_summary} — Click to Expand</span>'
            f'</summary>'
            f'<template class="rt-tpl">'
            f'<div class="rt-controls">'
            f'<input class="rt-search" type="search" placeholder="Filter trainers or Pokémon in this chapter..." oninput="filterRT(this)">'
            f'<select class="rt-fmt-sel" onchange="filterRT(this)">'
            f'<option value="">All Formats</option>'
            f'<option value="single">Single</option>'
            f'<option value="double">Double</option>'
            f'<option value="triple">Triple</option>'
            f'<option value="rotation">Rotation</option>'
            f'</select></div>'
            f'<div class="rt-grid">{cards}</div>'
            f'</template>'
            f'</details>'
        )

    # ------------------------------------------------------------------
    # Mart & Item Sidebars (with real in-game ROM icons!)
    # ------------------------------------------------------------------
    def render_mart_box(marts: list[dict], wide: bool = False) -> str:
        if not marts:
            return ''
        parts = []
        for m in marts:
            items = m.get('add_items') or m.get('replace_items') or []
            if not items:
                continue
            lbl = html.escape(MART_LABELS.get(m['mart_id'], f"PokéMart #{m['mart_id']}"))
            pills = []
            for it in items:
                pr = eff_price(it)
                p_str = f'₽{pr:,}' if pr else ''
                ic = item_img_tag(it)
                ik = norm_key(it)
                referenced_items_norm.add(ik)
                pills.append(f'<span class="mart-item clk-link" data-item-link="{html.escape(ik)}">{ic}<b>{html.escape(it)}</b> <em>{p_str}</em></span>')
            parts.append(
                f'<div class="mart-sub"><div class="mart-sub-hdr">{lbl}</div>'
                f'<div class="mart-grid">{"".join(pills)}</div></div>'
            )
        if not parts:
            return ''
        wcls = ' ch-bento-wide' if wide else ''
        return (
            f'<div class="sidebar-box mart-box{wcls}">'
            f'<div class="sb-title">🛒 New PokéMart &amp; TM Stock</div>'
            f'<div class="mart-subs">{"".join(parts)}</div></div>'
        )

    def render_items_checklist(items: list[dict], wide: bool = False) -> str:
        if not items:
            return ''
        rows = []
        for idx_i, it in enumerate(items):
            qty = f' ×{it["new_qty"]}' if int(it.get('new_qty', 1)) > 1 else ''
            kind = 'Hidden' if 'hidden' in str(it.get('kind', '')).lower() else 'Item'
            ic = item_img_tag(it['new_item'])
            ik = norm_key(it['new_item'])
            zk = norm_key(it.get('zone', ''))
            sp_i = it.get('split', 9)
            referenced_items_norm.add(ik)
            rows.append(
                f'<li class="clk-row" data-item-link="{html.escape(ik)}">'
                f'<input type="checkbox" class="trk-cb" data-trk="ki:{sp_i}:{idx_i}:{ik}:{zk}" title="Mark pickup as obtained" onclick="event.stopPropagation()">'
                f'{ic}<span><b>{html.escape(it["new_item"])}{qty}</b> '
                f'— <span class="it-zone">{html.escape(it.get("zone", ""))}</span> '
                f'<span class="it-kind">({kind})</span></span></li>'
            )
        wcls = ' ch-bento-wide' if wide else ''
        ul_cls = 'chk-list chk-list-2col' if wide else 'chk-list'
        return (
            f'<div class="sidebar-box item-box{wcls}">'
            f'<div class="sb-title">🎒 Key Pickups ({len(items)})</div>'
            f'<ul class="{ul_cls}">{"".join(rows)}</ul></div>'
        )

    # ------------------------------------------------------------------
    # Boss Spread Renderer (real ROM sprites + ROM item icons + full rosters!)
    # ------------------------------------------------------------------
    def pack_team_blocks(items: list[tuple[int, object]]) -> str:
        """Pack consecutive small-party trainer blocks into balanced horizontal rows so zero dead space appears."""
        def _eval(b, compact: bool = False) -> str:
            return b(compact) if callable(b) else str(b)
        out: list[str] = []
        i = 0
        n = len(items)
        while i < n:
            sz, blk = items[i]
            if sz == 1:
                j = i
                while j < n and items[j][0] == 1:
                    j += 1
                rlen = j - i
                if rlen >= 2:
                    run = [_eval(b, True) for _, b in items[i:j]]
                    cols = 3 if len(run) >= 3 else 2
                    out.append(f'<div class="team-row team-row-{cols}">{"".join(run)}</div>')
                    i = j
                    continue
            if sz == 3 and i + 1 < n and items[i + 1][0] == 1:
                out.append(f'<div class="team-row team-row-31">{_eval(blk, True)}{_eval(items[i + 1][1], True)}</div>')
                i += 2
                continue
            if sz == 2:
                j = i
                while j < n and items[j][0] == 2:
                    j += 1
                rlen = j - i
                if rlen >= 2:
                    for k in range(rlen // 2):
                        b_left = _eval(items[i + 2 * k][1], True)
                        b_right = _eval(items[i + 2 * k + 1][1], True)
                        out.append(f'<div class="team-row team-row-2">{b_left}{b_right}</div>')
                    if rlen % 2 == 1:
                        out.append(_eval(items[j - 1][1], False))
                    i = j
                    continue
            out.append(_eval(blk, False))
            i += 1
        return ''.join(out)

    def render_team_grid(tr_obj: dict | None, label: str, accent: str, tr_spr_idx: int | None = None, label_html: str | None = None, compact_ace: bool = False, show_tr_cb: bool = False) -> str:
        if not tr_obj:
            return ''
        flbl, ffg, fbg = format_badge(tr_obj.get('battle_format', 0))
        tid_int = int(tr_obj['id'])
        dd_tr = get_tr_diff_delta(tid_int)
        mons_raw = tr_obj['pokemon']
        n_mons = len(mons_raw)
        # Identify the team's Ace (highest-level Mega first, else highest-level Pokémon, last slot on tie)
        ace_idx = n_mons - 1
        if n_mons > 1:
            mega_slots = [i for i, pm in enumerate(mons_raw) if norm_key(pm.get('item') or '') in MEGA_STONE_SPECIES]
            pool = mega_slots if mega_slots else list(range(n_mons))
            ace_idx = max(pool, key=lambda i: (int(mons_raw[i]['level']), i))
        # Bento Grid placement:
        # - Paired inside .team-row (compact_ace=True): clean uniform 1x1 cards (Ace highlighted in gold)
        # - N in (3, 5, 6): True 2x2 (4x area) Bento Ace placed FIRST (cols 1-2, rows 1-2) with 1x1 teammates filling the grid!
        # - N in (2, 4): Ace placed LAST (span-2 for N=2; full 3x1 for N=4) so every cell fills cleanly with zero gaps!
        if not compact_ace and n_mons in (3, 5, 6):
            render_order = [ace_idx] + [i for i in range(n_mons) if i != ace_idx]
        elif not compact_ace and n_mons in (2, 4) and ace_idx != n_mons - 1:
            render_order = [i for i in range(n_mons) if i != ace_idx] + [ace_idx]
        else:
            render_order = list(range(n_mons))
        cards = []
        _ST_LABELS = ('HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe')
        for slot_idx in render_order:
            p = mons_raw[slot_idx]
            is_ace = (n_mons > 1 and slot_idx == ace_idx)
            is_lead = (n_mons > 1 and slot_idx == 0)
            role_attr = ' data-role="lead"' if is_lead else (' data-role="ace"' if is_ace else '')
            lead_pill = ' <span class="lead-tag" title="Battle Lead (sent out first)">LEAD</span>' if is_lead else ''
            if compact_ace:
                card_mode = 'std'
            else:
                card_mode = (
                    'big3' if (n_mons == 1 or (n_mons == 4 and is_ace)) else
                    'ace2' if (n_mons == 2 and is_ace) else
                    'ace2x2' if (n_mons in (3, 5, 6) and is_ace) else
                    'std'
                )
            sp_name = p['species']
            fm = int(p.get('form', 0))
            sid = lut.species_id(sp_name)
            sp_disp_b = _form_disp_name(sid, sp_name, fm)
            pidx = get_personal_entry_idx(n016_rx, sid, fm)
            pr = read_personal(bytes(n016_rx.files[pidx]))
            item_name = p.get('item') or ''
            is_mega = norm_key(item_name) in MEGA_STONE_SPECIES
            sp_info = _compute_boss_stat_spread(
                int(tr_obj.get('_tr3d_tid', tid_int)),
                slot_idx,
                p,
                sid,
                fm,
                item_name,
                diff_tier=(2 if tr_obj.get('mode') == 'Challenge' else None),
            )
            # If Mega-evolving, show Mega form types on the card too!
            if sp_info['is_mega']:
                iid_m = lut.item_id(item_name)
                pidx_m = get_personal_entry_idx(n016_rx, sid, mega_form_by_sp_item[(sid, iid_m)])
                pr_disp = read_personal(bytes(n016_rx.files[pidx_m]))
            else:
                pr_disp = pr
            t1 = TYPES[pr_disp['type1']]
            t2 = TYPES[pr_disp['type2']] if pr_disp['type2'] != pr_disp['type1'] else None
            tb = type_badge_img(t1) + (type_badge_img(t2) if t2 else '')

            # Build crisp 6-stat spread strip (Exact Lv Stats + Nature +/- + IVs + EVs — strictly single-line header!)
            iv_set = set(sp_info['ivs'])
            iv_summary = f'{sp_info["ivs"][0]} IV' if len(iv_set) == 1 else f'IV {"/".join(str(x) for x in sp_info["ivs"])}'
            ev_total = sum(sp_info['evs'])
            ev_summary = f'{ev_total} EV' if ev_total > 0 else '0 EV'
            nat_short = 'Neutral' if sp_info['nature'] == 'Neutral / Rand' else sp_info['nature']
            mega_tag = '<span class="ace-tag ace-tag-mega">💎 MEGA</span>' if sp_info['is_mega'] else ''
            hdr_tip = f'{sp_info["nature"]} · {iv_summary} · {ev_summary} · BST {sp_info["bst"]}'
            st_cells = []
            for si in range(6):
                lbl_s = _ST_LABELS[si]
                cls_s = 'ms-plus' if si == sp_info['plus_i'] else ('ms-minus' if si == sp_info['minus_i'] else '')
                arrow = '▲' if si == sp_info['plus_i'] else ('▼' if si == sp_info['minus_i'] else '')
                ev_s = f'<span class="ms-ev">{sp_info["evs"][si]}</span>' if sp_info['evs'][si] > 0 else f'<span class="ms-bs">B{sp_info["bases"][si]}</span>'
                tip_s = f'{lbl_s}: {sp_info["stats"][si]} (Base {sp_info["bases"][si]}, IV {sp_info["ivs"][si]}, EV {sp_info["evs"][si]})'
                st_cells.append(
                    f'<div class="ms-cell {cls_s}" title="{html.escape(tip_s)}">'
                    f'<span class="ms-lbl">{lbl_s}{arrow}</span>'
                    f'<span class="ms-val">{sp_info["stats"][si]}</span>'
                    f'{ev_s}</div>'
                )
            tmk_b = f'{tid_int}:{slot_idx}'
            stat_spread_html = (
                f'<div class="mon-stats" data-st-tmk="{tmk_b}">'
                f'<div class="ms-hdr" title="{html.escape(hdr_tip)}">'
                f'<span class="ms-hdr-l"><b>{html.escape(nat_short)}</b> · {html.escape(iv_summary)} · {ev_summary}</span>'
                f'<span class="ms-bst">BST {sp_info["bst"]}</span></div>'
                f'<div class="ms-grid">{"".join(st_cells)}</div>'
                f'</div>'
            )

            mv_html = []
            mv_big_html = []
            mv_ids_b = []
            for mv in p.get('moves', []):
                mid = lut.move_id(mv)
                mv_ids_b.append(mid)
                md = read_move(bytes(n021_rx.files[mid]))
                mtype = TYPES[md['type']]
                bp_txt = _fmt_move_bp(md['power'], mv, md['category'])
                mv_html.append(
                    f'<div class="mv-row clk-row" data-move-link="{mid}">'
                    f'{type_badge_img(mtype, "t-img-sm")}'
                    f'<span class="mv-nm">{html.escape(mv)}</span>'
                    f'{cat_logo_img(md["category"], "cat-img-sm")}'
                    f'<span class="mv-bp">{bp_txt}</span>'
                    f'</div>'
                )
                if card_mode in ('big3', 'ace2', 'ace2x2'):
                    is_stab = md['category'] in (1, 2) and (mtype == t1 or (t2 and mtype == t2))
                    stab_tag = '<span class="mcb-stab">STAB</span>' if is_stab else ''
                    acc_val = int(md.get('accuracy', 0))
                    acc_txt = f'{acc_val}%' if 1 <= acc_val <= 100 else '—'
                    pp_val = int(md.get('pp', 0))
                    pp_txt = f'{pp_val} PP' if pp_val > 0 else ''
                    mdesc = _clean_rom_desc(move_desc_402[mid]) if mid < len(move_desc_402) else ''
                    mv_big_html.append(
                        f'<div class="mcb-mv clk-row" data-move-link="{mid}">'
                        f'<div class="mcb-mv-top">'
                        f'{type_badge_img(mtype, "t-img-sm")}'
                        f'<span class="mcb-mv-nm">{html.escape(mv)}</span>'
                        f'{stab_tag}'
                        f'<span class="mcb-mv-specs">'
                        f'{cat_logo_img(md["category"], "cat-img-sm")}'
                        f'<span class="mcb-mv-bp" title="Base Power">{bp_txt}</span>'
                        f'<span class="mcb-mv-acc" title="Accuracy">{acc_txt}</span>'
                        f'<span class="mcb-mv-pp" title="PP">{pp_txt}</span>'
                        f'</span></div>'
                        f'{(f"<div class=&quot;mcb-mv-desc&quot;>{html.escape(mdesc)}</div>".replace("&quot;", chr(34))) if mdesc else ""}'
                        f'</div>'
                    )
            mega_cls = ' mega-card' if is_mega else ''
            ic = item_img_tag(item_name) if item_name else ''
            if item_name:
                referenced_items_norm.add(norm_key(item_name))
                item_str = f'<span class="clk-inline" data-item-link="{html.escape(norm_key(item_name))}">{ic}{html.escape(item_name)}</span>'
            else:
                item_str = '—'
            ab_b = (
                mega_ability_by_sp_item.get((sid, iid_m), p.get('ability') or '')
                if sp_info['is_mega']
                else (p.get('ability') or '')
            )
            ab_html = f'<b class="clk-inline" data-ab-link="{html.escape(norm_key(ab_b))}">{html.escape(ab_b)}</b>' if ab_b else '<b>—</b>'
            eff_pidx_b = pidx_m if sp_info['is_mega'] else pidx
            is_sh_b = bool(sp_info.get('is_shiny'))
            sh_cls_b = ' shiny-card' if is_sh_b else ''
            sh_pill_b = ' <span class="shiny-boss-tag" title="Guaranteed Shiny in battle!">✨ SHINY</span>' if is_sh_b else ''
            boss_g = _compute_trainer_slot_gender(int(tr_obj.get('_tr3d_tid', tid_int)), slot_idx, eff_pidx_b)
            boss_g_html = _fmt_gender_badge_html(boss_g)
            trainer_mon_db[tmk_b] = {
                'tr': tr_obj.get('name') or f'Boss #{tid_int}',
                'md': label, 'f': flbl, 'tid': tid_int, 'i': eff_pidx_b, 'lv': int(p['level']), 'dd': dd_tr, 'g': boss_g,
                'ab': ab_b, 'it': item_name, 'mvs': mv_ids_b,
                'st': sp_info['stats'], 'bs': sp_info['bases'],
                'nat': sp_info['nature'], 'pi': sp_info['plus_i'], 'mi': sp_info['minus_i'],
                'iv': sp_info['ivs'], 'ev': sp_info['evs'], 'mg': 1 if sp_info['is_mega'] else 0,
                **({'tr3': sp_info['tr3']} if sp_info.get('tr3') else {}),
                **({'preMegaSpe': n016_rx.files[pidx][3]} if sp_info['is_mega'] else {}),
                **({'sh': 1} if is_sh_b else {}),
            }
            if card_mode in ('big3', 'ace2', 'ace2x2'):
                # Enriched Ace / Solo Showcase Card (3x1 for N=1,4; 2x1 for standalone N=2; 2x2 Bento for N=3,5,6!)
                ab_desc_txt = ab_desc_lookup.get(norm_key(ab_b), '') if ab_b else ''
                iid_disp = lut.item_id(item_name) if item_name else 0
                it_desc_txt = _clean_rom_desc(item_desc_63[iid_disp]) if 0 < iid_disp < len(item_desc_63) else ''
                weak_4x, weak_2x, res_half, res_qtr, imm_0x = [], [], [], [], []
                for atk_t in TYPE_ORDER:
                    mult = _TYPE_EFF_MAP.get(atk_t, {}).get(t1, 1.0)
                    if t2:
                        mult *= _TYPE_EFF_MAP.get(atk_t, {}).get(t2, 1.0)
                    if mult == 0:
                        imm_0x.append(atk_t)
                    elif mult >= 4:
                        weak_4x.append(atk_t)
                    elif mult >= 2:
                        weak_2x.append(atk_t)
                    elif mult <= 0.25:
                        res_qtr.append(atk_t)
                    elif mult < 1:
                        res_half.append(atk_t)
                mu_rows = []
                if weak_4x or weak_2x:
                    w_pills = ''.join(
                        f'<span class="mcb-mu-chip mcb-mu-4x">{type_badge_img(x, "t-img-sm")}<b>4×</b></span>' for x in weak_4x
                    ) + ''.join(
                        f'<span class="mcb-mu-chip mcb-mu-2x">{type_badge_img(x, "t-img-sm")}</span>' for x in weak_2x
                    )
                    mu_rows.append(f'<div class="mcb-mu-row"><span class="mcb-mu-lbl mcb-mu-w">Weak</span><div class="mcb-mu-list">{w_pills}</div></div>')
                if imm_0x:
                    i_pills = ''.join(f'<span class="mcb-mu-chip mcb-mu-0x">{type_badge_img(x, "t-img-sm")}<b>0×</b></span>' for x in imm_0x)
                    mu_rows.append(f'<div class="mcb-mu-row"><span class="mcb-mu-lbl mcb-mu-i">Immune</span><div class="mcb-mu-list">{i_pills}</div></div>')
                if card_mode == 'big3' and (res_qtr or res_half):
                    r_pills = ''.join(
                        f'<span class="mcb-mu-chip mcb-mu-q">{type_badge_img(x, "t-img-sm")}<b>¼×</b></span>' for x in res_qtr
                    ) + ''.join(
                        f'<span class="mcb-mu-chip mcb-mu-r">{type_badge_img(x, "t-img-sm")}</span>' for x in res_half
                    )
                    mu_rows.append(f'<div class="mcb-mu-row"><span class="mcb-mu-lbl mcb-mu-res">Resists</span><div class="mcb-mu-list">{r_pills}</div></div>')

                item_val_html = item_str if item_name else '<span class="mcb-none">None</span>'
                ace_pill = (
                    '<span class="ace-tag ace-tag-mega">💎 MEGA ACE</span>' if (is_ace and is_mega)
                    else '<span class="ace-tag">★ ACE</span>' if is_ace else ''
                )
                ace_cls = ' ace-card' if is_ace else ''
                mon_calc_btn = ''

                if card_mode == 'ace2':
                    # 2-Column Span-2 Ace Showcase — Unified Single-Card Dossier with Shared Hero Header
                    atk_v2, spa_v2, spe_v2 = sp_info['bases'][1], sp_info['bases'][3], sp_info['bases'][5]
                    off_role2 = (
                        'Physical Striker' if atk_v2 >= spa_v2 + 15 else
                        'Special Striker' if spa_v2 >= atk_v2 + 15 else
                        'Mixed Attacker'
                    )
                    spd_role2 = 'Fast' if spe_v2 >= 100 else ('Mid-Speed' if spe_v2 >= 65 else 'Slow')
                    cards.append(
                        f'<div class="mon-card mon-card-ace2 clk-card{mega_cls}{ace_cls}{sh_cls_b}" data-trmon="{tmk_b}" data-gender="{boss_g}"{role_attr} title="Click for Pokédex &amp; full stat breakdown">'
                        f'<div class="mcb-topbar mcb-topbar-sm">'
                        f'<div class="mcb-pedestal mcb-ped-sm">{mon_img_tag(sp_name, fm, item_name, "mcb-spr-sm", sp_disp_b, shiny=is_sh_b)}</div>'
                        f'<div class="mcb-head">'
                        f'<div class="mcb-name-row">'
                        f'<div class="mcb-name mcb-name-sm"><span class="mcb-sp">{html.escape(sp_disp_b)}</span>{boss_g_html}<span class="mon-lv" data-lv-b="{p["level"]}" data-lv-tid="{tid_int}" data-lv-d="{dd_tr}" data-lv-p="Lv ">Lv {p["level"]}</span>{lead_pill}{ace_pill}{sh_pill_b}</div>'
                        f'<span class="mcb-head-actions"><span class="mcb-bst">BST {sp_info["bst"]}</span>{mon_calc_btn}</span>'
                        f'</div>'
                        f'<div class="mcb-subrow"><div class="mon-types">{tb}</div><span class="mcb-role">· {spd_role2} {off_role2}</span></div>'
                        f'</div>'
                        f'</div>'
                        f'<div class="mcb-id mcb-id-ace2">'
                        f'<div class="mcb-traits mcb-traits-sm">'
                        f'<div class="mcb-trait"><div class="mcb-trow"><span class="mcb-tlbl">Ability</span><span class="mcb-tval">{ab_html}</span></div>'
                        f'{(f"<div class=&quot;mcb-tdesc&quot;>{html.escape(ab_desc_txt)}</div>".replace("&quot;", chr(34))) if ab_desc_txt else ""}</div>'
                        f'<div class="mcb-trait"><div class="mcb-trow"><span class="mcb-tlbl">Item</span><span class="mcb-tval">{item_val_html}</span></div>'
                        f'{(f"<div class=&quot;mcb-tdesc&quot;>{html.escape(it_desc_txt)}</div>".replace("&quot;", chr(34))) if it_desc_txt else ""}</div>'
                        f'</div>'
                        f'{(f"<div class=&quot;mcb-matchups mcb-mu-sm&quot;>{str().join(mu_rows)}</div>".replace("&quot;", chr(34))) if mu_rows else ""}'
                        f'<div class="ace2-stats-wrap">{stat_spread_html}</div>'
                        f'</div>'
                        f'<div class="mcb-moves">'
                        f'<div class="mcb-sec-hdr">'
                        f'<span class="mcb-sec-ttl"><b>Ace Moveset</b> · {len(mv_big_html)} Moves</span></div>'
                        f'<div class="mcb-mv-list">{"".join(mv_big_html)}</div>'
                        f'</div>'
                        f'</div>'
                    )
                else:
                    bar_rows = []
                    for si in range(6):
                        lbl_s = _ST_LABELS[si]
                        cls_s = 'ms-plus' if si == sp_info['plus_i'] else ('ms-minus' if si == sp_info['minus_i'] else '')
                        arrow = '▲' if si == sp_info['plus_i'] else ('▼' if si == sp_info['minus_i'] else '')
                        bval = sp_info['bases'][si]
                        sval = sp_info['stats'][si]
                        evv = sp_info['evs'][si]
                        pct = max(8, min(100, round(bval / 170.0 * 100)))
                        bcol = ('#ef4444' if bval < 50 else '#f97316' if bval < 70 else '#eab308' if bval < 90
                                else '#22c55e' if bval < 115 else '#14b8a6' if bval < 135 else '#38bdf8')
                        ev_tag = f' <span class="mcb-ev">+{evv}</span>' if evv > 0 else ''
                        tip_s = f'{lbl_s}: {sval} (Base {bval}, IV {sp_info["ivs"][si]}, EV {evv})'
                        bar_rows.append(
                            f'<div class="mcb-bar-row {cls_s}" title="{html.escape(tip_s)}">'
                            f'<span class="mcb-blbl">{lbl_s}{arrow}</span>'
                            f'<span class="mcb-bval">{sval}</span>'
                            f'<span class="mcb-track"><span class="mcb-fill" style="width:{pct}%;background:{bcol}"></span></span>'
                            f'<span class="mcb-bmeta">B{bval}{ev_tag}</span>'
                            f'</div>'
                        )
                    cat_txt = _clean_rom_desc(dex_cat_464[sid]) if sid < len(dex_cat_464) else ''
                    cat_html = f'<span class="mcb-cat">· {html.escape(cat_txt)}</span>' if cat_txt else ''
                    stat_sum = sum(sp_info['stats'])
                    nat_eff = (
                        f'+{_ST_LABELS[sp_info["plus_i"]]} / −{_ST_LABELS[sp_info["minus_i"]]}'
                        if sp_info['plus_i'] >= 0 and sp_info['minus_i'] >= 0 else 'Neutral (±0%)'
                    )
                    atk_v, spa_v, spe_v = sp_info['bases'][1], sp_info['bases'][3], sp_info['bases'][5]
                    off_role = (
                        'Physical Striker' if atk_v >= spa_v + 15 else
                        'Special Striker' if spa_v >= atk_v + 15 else
                        'Mixed Attacker'
                    )
                    spd_role = 'Fast' if spe_v >= 100 else ('Mid-Speed' if spe_v >= 65 else 'Slow')
                    big_cls = 'mon-card-ace2x2' if card_mode == 'ace2x2' else 'mon-card-big'
                    cards.append(
                        f'<div class="mon-card {big_cls} clk-card{mega_cls}{ace_cls}{sh_cls_b}" data-trmon="{tmk_b}" data-gender="{boss_g}"{role_attr} title="Click for Pokédex &amp; full stat breakdown">'
                        f'<div class="mcb-topbar">'
                        f'<div class="mcb-pedestal">{mon_img_tag(sp_name, fm, item_name, "mcb-spr", sp_disp_b, shiny=is_sh_b)}</div>'
                        f'<div class="mcb-head">'
                        f'<div class="mcb-name-row">'
                        f'<div class="mcb-name"><span class="mcb-sp">{html.escape(sp_disp_b)}</span>{boss_g_html}<span class="mon-lv" data-lv-b="{p["level"]}" data-lv-tid="{tid_int}" data-lv-d="{dd_tr}" data-lv-p="Lv ">Lv {p["level"]}</span>{lead_pill}{ace_pill or mega_tag}{sh_pill_b}</div>'
                        f'<span class="mcb-head-actions"><span class="mcb-bst">BST {sp_info["bst"]}</span>{mon_calc_btn}</span>'
                        f'</div>'
                        f'<div class="mcb-subrow"><div class="mon-types">{tb}</div><span class="mcb-role">· {spd_role} {off_role}</span>{cat_html}</div>'
                        f'</div>'
                        f'</div>'
                        f'<div class="mcb-id">'
                        f'<div class="mcb-traits">'
                        f'<div class="mcb-trait"><div class="mcb-trow"><span class="mcb-tlbl">Ability</span><span class="mcb-tval">{ab_html}</span></div>'
                        f'{(f"<div class=&quot;mcb-tdesc&quot;>{html.escape(ab_desc_txt)}</div>".replace("&quot;", chr(34))) if ab_desc_txt else ""}</div>'
                        f'<div class="mcb-trait"><div class="mcb-trow"><span class="mcb-tlbl">Item</span><span class="mcb-tval">{item_val_html}</span></div>'
                        f'{(f"<div class=&quot;mcb-tdesc&quot;>{html.escape(it_desc_txt)}</div>".replace("&quot;", chr(34))) if it_desc_txt else ""}</div>'
                        f'</div>'
                        f'<div class="mcb-matchups">{"".join(mu_rows)}</div>'
                        f'</div>'
                        f'<div class="mcb-stats" data-st-tmk="{tmk_b}">'
                        f'<div class="mcb-sec-hdr" title="{html.escape(hdr_tip)}">'
                        f'<span class="mcb-sec-ttl"><b>{html.escape(nat_short)}</b> · {html.escape(iv_summary)} · {ev_summary}</span>'
                        f'<span class="mcb-sf-meta" data-nat-eff="{html.escape(nat_eff)}">{nat_eff} · {stat_sum}</span></div>'
                        f'<div class="mcb-bars">{"".join(bar_rows)}</div>'
                        f'</div>'
                        f'<div class="mcb-moves">'
                        f'<div class="mcb-sec-hdr">'
                        f'<span class="mcb-sec-ttl"><b>{"Ace " if is_ace else ""}Moveset</b> · {len(mv_big_html)} Moves</span></div>'
                        f'<div class="mcb-mv-list">{"".join(mv_big_html)}</div>'
                        f'</div>'
                        f'</div>'
                    )
            else:
                ace_cls = ' ace-card' if is_ace else ''
                ace_pill_std = (
                    ' <span class="ace-tag ace-tag-mega">💎 MEGA ACE</span>' if (is_ace and is_mega)
                    else ' <span class="ace-tag">★ ACE</span>' if is_ace
                    else ' <span class="ace-tag ace-tag-mega">💎 MEGA</span>' if is_mega
                    else ''
                )
                mon_calc_btn_std = ''
                cards.append(
                    f'<div class="mon-card clk-card{mega_cls}{ace_cls}{sh_cls_b}" data-trmon="{tmk_b}" data-gender="{boss_g}"{role_attr}>'
                    f'<div class="mon-top">'
                    f'{mon_img_tag(sp_name, fm, item_name, "mon-spr", sp_disp_b, shiny=is_sh_b)}'
                    f'<div class="mon-info">'
                    f'<div class="mon-name">{html.escape(sp_disp_b)}{boss_g_html} <span class="mon-lv" data-lv-b="{p["level"]}" data-lv-tid="{tid_int}" data-lv-d="{dd_tr}" data-lv-p="Lv ">Lv {p["level"]}</span>{lead_pill}{ace_pill_std}{sh_pill_b}{mon_calc_btn_std}</div>'
                    f'<div class="mon-types">{tb}</div>'
                    f'<div class="mon-meta" title="{html.escape((ab_b or "—") + " · " + (item_name or "—"))}">{ab_html} · {item_str}</div>'
                    f'</div></div>'
                    f'{stat_spread_html}'
                    f'<div class="mv-list">{"".join(mv_html)}</div>'
                    f'</div>'
                )
        tr_ico_html = (
            f'<img class="mode-tr-ico" data-trspr="{tr_spr_idx}" src="{BLANK_GIF}" width="80" height="80" decoding="async" alt="{html.escape(label)}">'
            if tr_spr_idx is not None else ''
        )
        n_c = len(cards)
        lbl_span = label_html if label_html is not None else f'<span>{_tag_lv_html(html.escape(label), dd_tr)}</span>'
        tr_cb_html = (
            f'<label class="trk-pill-lbl trk-pill-sm trk-cb-only mode-hdr-cb" onclick="event.stopPropagation()" title="Mark trainer defeated" aria-label="Mark trainer defeated">'
            f'<input type="checkbox" class="trk-cb" data-trk="{html.escape(_trainer_trk_key(tid_int))}"></label>'
        ) if show_tr_cb else ''
        return (
            f'<div class="mode-block">'
            f'<div class="mode-hdr clk-tr-hdr" data-trainer-link="{tid_int}" style="border-left:4px solid {accent}" title="Click to open trainer dossier &amp; full team">{tr_ico_html}{lbl_span} '
            f'<span class="fmt-pill" style="color:{ffg};background:{fbg}">{flbl}</span> '
            f'<span class="mode-cnt">({len(tr_obj["pokemon"])} Pokémon)</span>{tr_cb_html}</div>'
            f'<div class="mon-grid mon-grid-{min(6, max(1, n_c))}">{"".join(cards)}</div>'
            f'</div>'
        )

    # ------------------------------------------------------------------
    # Live ROM Entity Linkifier & Auto-Counter Synthesizer for Strategies
    # ------------------------------------------------------------------
    _strat_tm_by_num: dict[int, tuple[str, int]] = {
        int(t['num']): (f'tm{int(t["num"]):02d}', int(t['mid'])) for t in tm_entries
    }
    _strat_move_by_nm: dict[str, int] = {}
    for _mid_s in range(1, len(lut.move_names)):
        _mnm_s = (lut.move_names[_mid_s] or '').strip()
        if _mnm_s and not _mnm_s.startswith('-'):
            _strat_move_by_nm[_mnm_s] = _mid_s
    # Standard modern spaced aliases for Gen 5 ROM move names
    _MOVE_ALIASES_STRAT = {
        'Extreme Speed': 'ExtremeSpeed', 'High Jump Kick': 'Hi Jump Kick',
        'Thunder Punch': 'ThunderPunch', 'Dynamic Punch': 'DynamicPunch',
        'Solar Beam': 'SolarBeam', 'Ancient Power': 'AncientPower',
        'Feather Dance': 'FeatherDance', 'Bubble Beam': 'BubbleBeam',
        'Dragon Breath': 'DragonBreath', 'Poison Powder': 'PoisonPowder',
        'Self-Destruct': 'Selfdestruct', 'Soft-Boiled': 'Softboiled',
        'Smokescreen': 'SmokeScreen', 'Sand Attack': 'Sand-Attack',
        'Sonic Boom': 'SonicBoom', 'Vice Grip': 'ViceGrip',
        'Faint Attack': 'Faint Attack', 'Feint Attack': 'Faint Attack',
        'Double Slap': 'DoubleSlap', 'Electric Terrain': 'Elec. Terrain',
    }
    for _al_k, _al_v in _MOVE_ALIASES_STRAT.items():
        if _al_v in _strat_move_by_nm:
            _strat_move_by_nm[_al_k] = _strat_move_by_nm[_al_v]

    _strat_ab_by_nm: dict[str, str] = {}
    for _aid_s in range(1, len(lut.ability_names)):
        _anm_s = (lut.ability_names[_aid_s] or '').strip()
        if _anm_s and not _anm_s.startswith('-'):
            _strat_ab_by_nm[_anm_s] = norm_key(_anm_s)
    for _ab_al, _ab_tgt in {
        'Lightning Rod': 'Lightningrod', 'Compound Eyes': 'Compoundeyes',
        'Tinted Lens': 'Tinted Lens', 'Flame Body': 'Flame Body',
    }.items():
        if _ab_tgt in _strat_ab_by_nm:
            _strat_ab_by_nm[_ab_al] = _strat_ab_by_nm[_ab_tgt]

    _strat_item_by_nm: dict[str, str] = {}
    _GENERIC_SINGLE_ITEMS = {
        'Ball', 'Berry', 'Stone', 'Gem', 'Wing', 'Coin', 'Pearl', 'Star', 'Root', 'Claw',
        'Band', 'Lens', 'Coat', 'Dust', 'Bone', 'Herb', 'Seed', 'Rock', 'Scale', 'Shell',
        'Plate', 'Drive', 'Scarf', 'Scope', 'Specs', 'Charm', 'Crown', 'Mask', 'Orb',
        'Guard', 'Potion', 'Powder', 'Juice', 'Honey', 'Water', 'Milk', 'Soda', 'Candy',
        'Mint', 'Shard', 'Flute', 'Sweet', 'Apple', 'Stick', 'Leek', 'Bulb', 'Cell',
        'Knot', 'Vest', 'Boots', 'Glove', 'Dice', 'Cloak', 'Mirror', 'Mail', 'Pass',
        'Card', 'Key', 'Item', 'Ring', 'Ether', 'Elixir', 'Revive', 'Brace', 'Bell',
        'Sash', 'Herb', 'Feather', 'Fossil', 'Nugget', 'Incense', 'Balloon', 'Capsule',
        'Patch', 'Policy', 'Sludge', 'Light', 'Magnet', 'Charcoal', 'Poison', 'Dragon',
    }
    for _iid_s in range(1, len(lut.item_names)):
        _inm_s = (lut.item_names[_iid_s] or '').strip()
        if not _inm_s or _inm_s.startswith('-') or len(_inm_s) < 4:
            continue
        if ' ' not in _inm_s and '-' not in _inm_s and _inm_s in _GENERIC_SINGLE_ITEMS:
            continue
        if re.match(r'^(?:TM|HM)\d+$', _inm_s):
            continue
        _strat_item_by_nm[_inm_s] = norm_key(_inm_s)
    # Common spaced/modern item aliases
    for _it_al, _it_tgt in {
        'Silver Powder': 'SilverPowder', 'Never-Melt Ice': 'NeverMeltIce',
        'Black Glasses': 'BlackGlasses', 'Twisted Spoon': 'TwistedSpoon',
        'Bright Powder': 'BrightPowder', 'Deep Sea Tooth': 'DeepSeaTooth',
        'Deep Sea Scale': 'DeepSeaScale', 'Exp. Share': 'Exp. Share',
    }.items():
        if _it_tgt in _strat_item_by_nm:
            _strat_item_by_nm[_it_al] = _strat_item_by_nm[_it_tgt]
    # Add common plural item aliases (e.g., "Oran Berries" -> "oranberry", "Poké Balls" -> "pokeball")
    for _base_inm, _base_ik in list(_strat_item_by_nm.items()):
        if _base_inm.endswith(' Berry'):
            _strat_item_by_nm.setdefault(_base_inm[:-1] + 'ies', _base_ik)
        elif _base_inm.endswith(' Ball') or _base_inm.endswith(' Potion') or _base_inm.endswith(' Repel') or _base_inm.endswith(' Stone'):
            _strat_item_by_nm.setdefault(_base_inm + 's', _base_ik)
    for _sing_p, _plur_p in [('Repel', 'Repels'), ('Potion', 'Potions'), ('Hyper Potion', 'Hyper Potions'), ('Full Restore', 'Full Restores'), ('Max Repel', 'Max Repels'), ('Super Repel', 'Super Repels')]:
        if _sing_p in _strat_item_by_nm:
            _strat_item_by_nm.setdefault(_plur_p, _strat_item_by_nm[_sing_p])

    _strat_mon_by_nm: dict[str, tuple[int, int, int]] = {}  # label -> (sid, fm, pidx)
    for _sid_s in range(1, len(lut.species_names)):
        if 650 <= _sid_s <= 709:
            continue
        _snm_s = (lut.species_names[_sid_s] or '').strip()
        if _snm_s and not _snm_s.startswith('-') and _sid_s < len(n016_rx.files):
            _strat_mon_by_nm[_snm_s] = (_sid_s, 0, _sid_s)
    # Register Mega Evolutions ("Mega Scizor", "Mega Excadrill", etc.) and key alternate form aliases
    for _msid_s, _mrecs_s in mega_by_sid_early.items():
        _mb_nm = lut.species_names[_msid_s]
        for _mr_s in _mrecs_s:
            _mfm_s = int(_mr_s['form'])
            _mpidx_s = get_personal_entry_idx(n016_rx, _msid_s, _mfm_s)
            _mstone_s = lut.item_names[_mr_s['item_id']]
            if _mstone_s.endswith(' X'):
                _strat_mon_by_nm[f'Mega {_mb_nm} X'] = (_msid_s, _mfm_s, _mpidx_s)
            elif _mstone_s.endswith(' Y'):
                _strat_mon_by_nm[f'Mega {_mb_nm} Y'] = (_msid_s, _mfm_s, _mpidx_s)
            else:
                _strat_mon_by_nm.setdefault(f'Mega {_mb_nm}', (_msid_s, _mfm_s, _mpidx_s))
    for _fm_al, (_fs_id, _ff_id) in {
        'Rotom-Wash': (479, 2), 'Rotom-W': (479, 2), 'Wash Rotom': (479, 2),
        'Rotom-Heat': (479, 1), 'Rotom-H': (479, 1), 'Heat Rotom': (479, 1),
        'Rotom-Frost': (479, 3), 'Rotom-Fan': (479, 4), 'Rotom-Mow': (479, 5),
        'Landorus-T': (645, 1), 'Landorus-Therian': (645, 1),
        'Thundurus-T': (642, 1), 'Tornadus-T': (641, 1),
        'Alolan Ninetales': (38, 1), 'Alolan Muk': (89, 1), 'Alolan Sandslash': (28, 1),
        'Alolan Marowak': (105, 1), 'Alolan Raichu': (26, 1), 'Alolan Exeggutor': (103, 1),
        'Hisuian Arcanine': (59, 1), 'Hisuian Samurott': (503, 1), 'Hisuian Goodra': (lut.species_id('Goodra'), 1),
        'Galarian Darmanitan': (555, 2), 'Galarian Weezing': (110, 1), 'Galarian Slowbro': (80, 1),
        'Urshifu-Single': (962, 0), 'Urshifu-Rapid': (962, 1),
    }.items():
        if _fs_id < len(n016_rx.files):
            _fp_idx = get_personal_entry_idx(n016_rx, _fs_id, _ff_id)
            _strat_mon_by_nm[_fm_al] = (_fs_id, _ff_id, _fp_idx)

    _strat_zone_by_nm: dict[str, int] = {}
    for _mm_s in maps_manifest:
        _zt = _mm_s['title']
        _zid_s = int(_mm_s['zid'])
        _strat_zone_by_nm.setdefault(_zt, _zid_s)
        _zbase = re.sub(r'\s*[—–(].*$', '', _zt).strip()
        if len(_zbase) >= 5 and _zbase not in ('Inner', 'Outer', 'North', 'South', 'Plaza'):
            _strat_zone_by_nm.setdefault(_zbase, _zid_s)
    _strat_zone_by_nm.setdefault('Castelia City', 32)

    # Ambiguous English words that should NOT be auto-linked as single-word moves/abilities
    _AMBIG_SINGLE_WORDS = {
        'Cut', 'Fly', 'Dig', 'Rest', 'Return', 'Focus', 'Flash', 'Strength', 'Bite',
        'Pound', 'Growl', 'Scratch', 'Tackle', 'Leer', 'Splash', 'Rage', 'Bind',
        'Wrap', 'Slam', 'Stomp', 'Clamp', 'Crush', 'Slash', 'Thief', 'Snore',
        'Charm', 'Flail', 'Thief', 'Assist', 'Refresh', 'Recycle', 'Secret', 'Dive',
        'Bounce', 'Covet', 'Pluck', 'Feint', 'Fling', 'Worry', 'Embargo', 'Avalanche',
        'Chatter', 'Charge', 'Guard', 'Wonder', 'Storm', 'Flame', 'Heavy', 'Soak',
        'Simple', 'Clear', 'Quick', 'Shift', 'Circle', 'Round', 'Echo', 'Chip',
        'Bestow', 'Inferno', 'Work', 'Drill', 'Dual', 'Heart', 'Horn', 'Heat',
        'Leaf', 'Cotton', 'Night', 'Tail', 'Head', 'Gear', 'Relic', 'Bolt', 'Blue',
        'Freeze', 'Fusion', 'Normal', 'Fire', 'Water', 'Grass', 'Electric', 'Ice',
        'Fighting', 'Poison', 'Ground', 'Flying', 'Psychic', 'Bug', 'Rock', 'Ghost',
        'Dragon', 'Dark', 'Steel', 'Fairy', 'Static', 'Stench', 'Swarm', 'Blaze',
        'Torrent', 'Overgrow', 'Pressure', 'Trace', 'Run', 'Pickup', 'Truant',
        'Hustle', 'Plus', 'Minus', 'Forecast', 'Stall', 'Frisk', 'Klutz', 'Rivalry',
        'Adapt', 'Tangled', 'Anticipation', 'Forewarn', 'Unaware', 'Filter', 'Slow',
        'Scrappy', 'Tinted', 'Snow', 'Honey', 'Heatproof', 'Simple', 'Unburden',
        'Moody', 'Overcoat', 'Mummy', 'Moxie', 'Justified', 'Rattled', 'Illusion',
        'Imposter', 'Infiltrator', 'Harvest', 'Telepathy', 'Friend', 'Healer',
        'Victory', 'Regenerator', 'Analytic', 'Sheer', 'Contrary', 'Defiant',
        'Cursed', 'Competitive', 'Strong', 'Mega', 'Tough', 'Pixilate', 'Refrigerate',
        'Aerilate', 'Parental', 'Gale', 'Stance', 'Sweet', 'Aroma', 'Flower', 'Cheek',
        'Protean', 'Fur', 'Magician', 'Bulletproof', 'Symbiosis', 'Gooey', 'Dark',
        'Fairy', 'Aura', 'Primordial', 'Desolate', 'Delta', 'Stamina', 'Wimp',
        'Emergency', 'Water', 'Merciless', 'Shields', 'Stakeout', 'Corrosion',
        'Comatose', 'Queenly', 'Innards', 'Dancer', 'Battery', 'Fluffy', 'Dazzling',
        'Tangling', 'Receiver', 'Power', 'Disguise', 'Schooling', 'Surge', 'Steelworker',
        'Berserk', 'Slush', 'Long', 'Liquid', 'Triage', 'Galvanize', 'Electric',
        'Psychic', 'Misty', 'Grassy', 'Full', 'Shadow', 'Prism', 'Neuroforce',
        'Intrepid', 'Dauntless', 'Libero', 'Ball', 'Cotton', 'Propeller', 'Mirror',
        'Gulp', 'Stalwart', 'Steam', 'Punk', 'Sand', 'Ice', 'Ripen', 'Mimicry',
        'Screen', 'Steely', 'Perish', 'Wandering', 'Gorilla', 'Neutralizing', 'Pastel',
        'Hunger', 'Quick', 'Unseen', 'Curious', 'Transistor', 'Dragon', 'Chilling',
        'Grim', 'As', 'Lingering', 'Seed', 'Thermal', 'Anger', 'Purifying', 'Well',
        'Wind', 'Guard', 'Rocky', 'Sharpness', 'Supreme', 'Costar', 'Toxic', 'Armor',
        'Earth', 'Mycelium', 'Mind', 'Hospitality', 'Embody', 'Tera', 'Poison',
        'Good', 'Beads', 'Sword', 'Tablets', 'Vessel', 'Orichalcum', 'Hadron',
        'Opportunist', 'Cud', 'Electromorphosis', 'Protosynthesis', 'Quark',
        'Commander', 'Zero', 'Thermal', 'Supersweet', 'Underdog', 'Sandstorm', 'Hail',
        'Growth', 'Mimic', 'Curse', 'Wish', 'Spikes', 'Trick', 'Haze', 'Taunt', 'Encore',
        'Roar', 'Roost', 'Defog', 'Scald', 'Surf', 'Recover', 'Protect', 'Substitute',
        'Counter', 'Intimidate', 'Guts', 'Sturdy', 'Levitate', 'Prankster', 'Multiscale',
        'Technician', 'Drizzle', 'Drought',
    }
    # Whitelist of crystal-clear single-word moves & abilities players actually search in strategies
    _CLEAR_SINGLE_MOVES = {
        'Counter', 'Protect', 'Substitute', 'Toxic', 'Scald', 'Surf', 'Roost', 'Defog',
        'Taunt', 'Encore', 'Roar', 'Haze', 'Recover', 'Earthquake', 'Thunderbolt',
        'Flamethrower', 'Blizzard', 'Hurricane', 'Waterfall', 'Megahorn', 'Outrage',
        'Overheat', 'Superpower', 'Psyshock', 'Venoshock', 'Acrobatics', 'Bulldoze',
        'Facade', 'Payback', 'Assurance', 'Revenge', 'Avalanche', 'Synthesis', 'Moonlight',
        'Hypnosis', 'Yawn', 'Spore', 'Wish', 'Curse', 'Spikes', 'Agility', 'Autotomize',
        'Explosion', 'Knock', 'Psychic', 'Crunch', 'Brick', 'Drain', 'U-turn', 'Spark',
        'Discharge', 'Whirlwind', 'Teleport', 'Trick', 'Memento', 'Endeavor', 'Snarl',
        'Infestation', 'Liquidation', 'Play', 'Hex', 'Dazzling', 'Tailwind', 'Metronome',
        'Pluck', 'Foul', 'Volt', 'Nuzzle', 'Lunge', 'Chatter', 'Gyro', 'Electroweb',
    } - {'Knock', 'Brick', 'Drain', 'Play', 'Dazzling', 'Foul', 'Volt', 'Gyro', 'Psychic'}
    _CLEAR_SINGLE_ABILITIES = {
        'Intimidate', 'Guts', 'Sturdy', 'Levitate', 'Prankster', 'Multiscale',
        'Technician', 'Contrary', 'Pixilate', 'Sharpness', 'Unaware', 'Regenerator',
        'Adaptability', 'Analytic', 'Reckless', 'Moxie', 'Defiant', 'Competitive',
        'Infiltrator', 'Bulletproof', 'Overcoat', 'Soundproof', 'Synchronize', 'Scrappy',
        'Unburden', 'Drizzle', 'Drought', 'Corrosion', 'Merciless', 'Disguise', 'Fluffy',
        'Chlorophyll', 'Costar', 'Underdog', 'Protean', 'Libero', 'Stamina', 'Truant',
        'Illusion', 'Imposter', 'Harvest', 'Filter', 'Pressure', 'Download',
    }

    _strat_tok_map: dict[str, tuple[str, str]] = {}
    # Priority order (later entries only fill if key absent, so specific beats generic):
    # 1. Map zones
    for _zn, _zz in _strat_zone_by_nm.items():
        _strat_tok_map[_zn] = ('zone', f'zone-{_zz}')
    # 2. Pokémon (incl. Mega / Form aliases)
    for _pn, (_ps, _pf, _pp) in _strat_mon_by_nm.items():
        if _pn not in ('Egg', 'Bad Egg', 'None', 'Type: Null'):
            _strat_tok_map[_pn] = ('mon', str(_pp))
    # 3. Items (multi-word + unambiguous single-word like Leftovers, Eviolite, Repels)
    for _inm_k, _iik in _strat_item_by_nm.items():
        if (' ' in _inm_k or '-' in _inm_k or _inm_k in ('Leftovers', 'Eviolite', 'Magnet', 'Charcoal', 'Metronome', 'Shed Shell', 'Repel', 'Repels', 'Potions')):
            _strat_tok_map.setdefault(_inm_k, ('item', _iik))
    # 4. Abilities (multi-word + whitelisted single-word)
    for _anm_k, _aak in _strat_ab_by_nm.items():
        if ' ' in _anm_k or '-' in _anm_k or _anm_k in _CLEAR_SINGLE_ABILITIES:
            _strat_tok_map.setdefault(_anm_k, ('ab', _aak))
    # 5. Moves (multi-word + whitelisted single-word)
    for _mnm_k, _mmid in _strat_move_by_nm.items():
        if ' ' in _mnm_k or '-' in _mnm_k or _mnm_k in _CLEAR_SINGLE_MOVES:
            _strat_tok_map.setdefault(_mnm_k, ('move', str(_mmid)))
    # Also allow "Psychic" as move when NOT followed by -type/type/STAB/etc. (handled in callback)
    if 'Psychic' in _strat_move_by_nm:
        _strat_tok_map.setdefault('Psychic', ('move_ctx', str(_strat_move_by_nm['Psychic'])))

    _strat_sorted_keys = sorted(_strat_tok_map.keys(), key=len, reverse=True)
    _STRAT_LINK_RE = re.compile(
        r'(?<![A-Za-z0-9\'-])('
        + r'(?:TM|HM)\d{2,3}'
        + r'|'
        + '|'.join(re.escape(k) for k in _strat_sorted_keys)
        + r')(?![A-Za-z0-9\'-])'
    )
    _TYPE_CTX_FOLLOW_RE = re.compile(r'^(?:\s*-?\s*type\b|\s+(?:STAB|moves?|team|core|wall|sweeper|attacker|hits?|coverage|weak|resist))', re.I)

    def _linkify_strategy_text(raw_text: str) -> str:
        if not raw_text:
            return ''
        parts: list[str] = []
        last = 0
        for m in _STRAT_LINK_RE.finditer(raw_text):
            s_i, e_i = m.span()
            tok = m.group(1)
            parts.append(html.escape(raw_text[last:s_i]))
            last = e_i
            tm_m = re.match(r'^(TM|HM)(\d{2,3})$', tok)
            if tm_m:
                ik = f'{tm_m.group(1).lower()}{int(tm_m.group(2)):02d}'
                referenced_items_norm.add(ik)
                parts.append(f'<span class="clk-inline sol-link sol-link-item" data-item-link="{ik}">{html.escape(tok)}</span>')
                continue
            entry = _strat_tok_map.get(tok)
            if not entry:
                parts.append(html.escape(tok))
                continue
            kind, val = entry
            if kind == 'move_ctx':
                if _TYPE_CTX_FOLLOW_RE.match(raw_text[e_i:]):
                    parts.append(html.escape(tok))
                    continue
                kind = 'move'
            if kind == 'mon':
                parts.append(f'<span class="clk-inline sol-link sol-link-mon" data-dex="{val}">{html.escape(tok)}</span>')
            elif kind == 'move':
                parts.append(f'<span class="clk-inline sol-link sol-link-move" data-move-link="{val}">{html.escape(tok)}</span>')
            elif kind == 'item':
                referenced_items_norm.add(val)
                parts.append(f'<span class="clk-inline sol-link sol-link-item" data-item-link="{html.escape(val)}">{html.escape(tok)}</span>')
            elif kind == 'ab':
                parts.append(f'<span class="clk-inline sol-link sol-link-ab" data-ab-link="{html.escape(val)}">{html.escape(tok)}</span>')
            elif kind == 'zone':
                parts.append(f'<span class="clk-inline sol-link sol-link-loc" data-guide-jump="{html.escape(val)}">{html.escape(tok)}</span>')
            else:
                parts.append(html.escape(tok))
        parts.append(html.escape(raw_text[last:]))
        return ''.join(parts)

    # Resolve any generic 'Zone enc_XX' names from compiled a/0/1/2 zone data so strategy source labels are always player-readable
    _zd_narc_early = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/1/2')])
    _t2_narc_early = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/0/2')])
    _loc_names_early = decode_gen5_text(bytes(_t2_narc_early.files[109]))
    _zd_early = bytes(_zd_narc_early.files[0])
    _enc_to_zname_early: dict[int, str] = {}
    for _ze in range(len(_zd_early) // 48):
        _eide = _zd_early[_ze * 48 + 0x14]
        _nide = struct.unpack_from('<H', _zd_early, _ze * 48 + 0x1A)[0] & 0x3FF
        if _eide != 0xFF and _eide not in _enc_to_zname_early and _nide < len(_loc_names_early):
            _enc_to_zname_early[_eide] = _loc_names_early[_nide]

    def _clean_player_src(raw_src: str, source_enc_id: int | None = None) -> str:
        txt = (raw_src or '').strip()
        if source_enc_id is not None and (txt.startswith('Zone enc_') or not txt):
            z_real = _enc_to_zname_early.get(int(source_enc_id))
            if z_real:
                txt = z_real
        m_ze = re.match(r'^Zone enc_(\d+)\b', txt)
        if m_ze:
            z_real = _enc_to_zname_early.get(int(m_ze.group(1)))
            if z_real:
                txt = z_real
        txt = re.sub(r'\(enc_\d+,\s*([^)]+)\)', r'(\1)', txt)
        txt = re.sub(r'\s*\(enc_\d+\)', '', txt)
        txt = re.sub(r',\s*≥5%', '', txt)
        txt = re.sub(r'\s*\(≥5%\)', '', txt)
        txt = txt.replace('Pledge Grove (Early Forest)', 'Floccesy / Route 20 Area')
        txt = txt.replace(' (Main)', '')
        return txt.strip()

    def _render_sol_mon_shared(s: dict) -> str:
        fm_s = int(s.get('form', 0))
        disp_s = s.get('display') or s['species']
        sp_pidx = _safe_pidx(s['species'], fm_s)
        clk_a = f' data-dex="{sp_pidx}"' if sp_pidx > 0 else ''
        hint_html = '<span class="sol-dex-hint">Dex ›</span>' if sp_pidx > 0 else ''
        ab_raw = (s.get('ability') or '').strip()
        if ab_raw:
            ab_k = _strat_ab_by_nm.get(ab_raw) or norm_key(ab_raw)
            ab_html = f' <span class="sol-ab clk-inline" data-ab-link="{html.escape(ab_k)}">({html.escape(ab_raw)})</span>'
        else:
            ab_html = ''
        mv_links = []
        for mv_s in s.get('moves') or []:
            mid_m = _strat_move_by_nm.get(mv_s)
            if mid_m:
                mv_links.append(f'<span class="clk-inline sol-link sol-link-move" data-move-link="{mid_m}">{html.escape(mv_s)}</span>')
            else:
                mv_links.append(html.escape(mv_s))
        mvs_html = ', '.join(mv_links)
        tm_raw = (s.get('tm') or '').strip()
        if tm_raw:
            tm_m = re.match(r'^(TM|HM)(\d{2,3})\b', tm_raw, re.I)
            if tm_m:
                tm_ik = f'{tm_m.group(1).lower()}{int(tm_m.group(2)):02d}'
                referenced_items_norm.add(tm_ik)
                tm_html = f' · <span class="clk-inline sol-link sol-link-item" data-item-link="{tm_ik}">{html.escape(tm_raw)}</span>'
            else:
                tm_html = f' · {_linkify_strategy_text(tm_raw)}'
        else:
            tm_html = ''
        src_clean = _clean_player_src(s.get('source') or '', s.get('source_enc_id'))
        src_html = _linkify_strategy_text(src_clean)
        role_html = f'<div class="sol-role">{_linkify_strategy_text(s["role"])}</div>' if s.get('role') else ''
        return (
            f'<div class="sol-mon clk-card"{clk_a}>'
            f'{mon_img_tag(s["species"], fm_s, "", "sol-spr", disp_s)}'
            f'<div class="sol-mon-body">'
            f'<div class="sol-mon-id">'
            f'<div class="sol-mon-top"><span class="sol-name">{html.escape(disp_s)}{ab_html}</span>{hint_html}</div>'
            f'<div class="sol-src">📍 {src_html}</div>'
            f'</div>'
            f'<div class="sol-mon-info">'
            f'<div class="sol-mvs">⚔ {mvs_html}{tm_html}</div>'
            f'{role_html}</div>'
            f'</div>'
            f'</div>'
        )

    rendered_curriculum_names: set[str] = set()

    def render_curriculum_strategy_box(tids: list[int]) -> str:
        matched: list[dict] = []
        seen_nm: set[str] = set()
        for tid in tids:
            ti = int(tid)
            if ti in milestone_tids:
                continue
            c = curr_by_tid.get(ti)
            if c and c['name'] not in seen_nm:
                seen_nm.add(c['name'])
                matched.append(c)
        if not matched:
            return ''
        boxes: list[str] = []
        multi = len(matched) > 1
        for c in matched:
            rendered_curriculum_names.add(c['name'])
            hdr_lbl = (
                f'🏆 Verified Strategy — {html.escape(c["name"].split(" (", 1)[0])}'
                if multi else '🏆 Verified Strategy &amp; Counterplay'
            )
            parts_c: list[str] = [prep_summary(c)]
            if c.get('gimmick'):
                parts_c.append(f'<div class="sol-gimmick"><b>🎯 Battle Profile:</b> {_linkify_strategy_text(c["gimmick"])}</div>')
            if c.get('prep'):
                parts_c.append(f'<div class="sol-prep"><b>🎒 Before You Battle:</b> {_linkify_strategy_text(c["prep"])}</div>')
            if c.get('strategy_plan'):
                parts_c.append(f'<div class="sol-gameplan"><b>⚔ Tactical Gameplan:</b> {_linkify_strategy_text(c["strategy_plan"])}</div>')
            sols_c = c.get('intended_solutions') or []
            if sols_c:
                cards_c = ''.join(_render_sol_mon_shared(s) for s in sols_c)
                parts_c.append(
                    f'<div class="sol-subhdr">ROM-Verified Counterplay Picks ({len(sols_c)})</div>'
                    f'<div class="sol-curr-grid">{cards_c}</div>'
                )
            boxes.append(
                f'<div class="sol-box sol-curr-box">'
                f'<div class="sol-hdr"><span>{hdr_lbl}</span>'
                f'<span class="sol-hdr-hint">Click any Pokémon, move, item, ability, or route for details</span></div>'
                f'{"".join(parts_c)}'
                f'</div>'
            )
        return ''.join(boxes)

    # Pre-index wild encounter locations (with split for earliest-route sorting!) & reverse evolution parents
    _sp_wild_locs: dict[int, list[tuple[int, str]]] = defaultdict(list)
    for _el in enc_all:
        _zn_w = re.sub(r'\s*\((?:Main|Spring|Summer|Autumn|Winter)\)', '', str(_el.get('name') or _el.get('zone') or '')).strip()
        _spl_w = int(_el.get('split', 99))
        for _pk_w, _rows_w in (_el.get('methods') or _el.get('pools') or {}).items():
            for _rw in _rows_w or []:
                _sp_w = _rw.get('species')
                if _sp_w:
                    try:
                        _sid_w = lut.species_id(_sp_w)
                        if _zn_w and not any(z == _zn_w for _, z in _sp_wild_locs[_sid_w]):
                            _sp_wild_locs[_sid_w].append((_spl_w, _zn_w))
                    except Exception:
                        pass
    for _sid_w in _sp_wild_locs:
        _sp_wild_locs[_sid_w].sort(key=lambda x: x[0])

    def _evo_min_level(method: int, param: int) -> int:
        if method in (4, 9, 10, 11, 12, 13, 14, 15, 23, 24, 32, 33, 35, 43):
            return int(param)
        if method in (34, 45):
            return int(param & 0xFF)
        return 0

    _rev_evo_parents: dict[int, list[tuple[int, int]]] = defaultdict(list)
    for _es_p in range(1, min(len(n019_rx.files), len(lut.species_names))):
        _eraw = bytes(n019_rx.files[_es_p])
        for _eo in range(0, len(_eraw) - 5, 6):
            _em, _ep, _etw = struct.unpack_from('<HHH', _eraw, _eo)
            if _em != 0 and _etw != 0:
                _et_sid = _etw & 0x7FF
                if 0 < _et_sid < len(lut.species_names) and _et_sid != _es_p:
                    _edge = (_es_p, _evo_min_level(_em, _ep))
                    if _edge not in _rev_evo_parents[_et_sid]:
                        _rev_evo_parents[_et_sid].append(_edge)

    def _is_evo_legal_at_cap(sid: int, cap: int | None, boss_split: int | None = None, _depth: int = 0) -> bool:
        if cap is None or _depth > 3:
            return True
        if _sp_wild_locs.get(sid):
            if boss_split is None or any(spl <= boss_split for spl, _ in _sp_wild_locs[sid]):
                return True
        parents = _rev_evo_parents.get(sid)
        if not parents:
            return True
        return any(
            req_lv <= cap and _is_evo_legal_at_cap(par, cap, boss_split, _depth + 1)
            for par, req_lv in parents
        )

    def _find_sp_earliest_and_src(sid: int, cap: int | None = None) -> tuple[int, str]:
        best_spl, best_src = 99, ''
        if _sp_wild_locs.get(sid):
            best_spl, best_src = _sp_wild_locs[sid][0]
        frontier = [sid]
        seen_anc = {sid}
        for _ in range(2):
            nxt: list[int] = []
            for cur in frontier:
                for par, req_lv in _rev_evo_parents.get(cur, ()):
                    if cap is not None and req_lv > cap:
                        continue
                    if par in seen_anc:
                        continue
                    seen_anc.add(par)
                    nxt.append(par)
                    if _sp_wild_locs.get(par):
                        pspl, pzn = _sp_wild_locs[par][0]
                        if pspl < best_spl:
                            best_spl = pspl
                            best_src = f'{pzn} (catch {lut.species_names[par]})'
            frontier = nxt
            if not frontier:
                break
        if best_src:
            return best_spl, best_src
        if sid == 479:
            return 4, 'Route 15 / Trade / Shopping Mall Nine (Appliances)'
        if sid == 645:
            return 9, 'Abundant Shrine / Ultra Space'
        return 99, 'Wild / Evolution (click Dex › for exact routes)'

    def _sp_known_moves_set(pidx: int) -> tuple[list[tuple[int, str]], set[str]]:
        lvl_mvs: list[tuple[int, str]] = []
        all_mvs: set[str] = set()
        if pidx < len(n018_rx.files):
            raw_ls = bytes(n018_rx.files[pidx])
            for off in range(0, len(raw_ls) - 3, 4):
                m_id, lv_m = struct.unpack_from('<HH', raw_ls, off)
                if m_id == 0xFFFF and lv_m == 0xFFFF:
                    break
                if 0 < m_id < len(lut.move_names):
                    mnm = lut.move_names[m_id]
                    if mnm not in all_mvs:
                        lvl_mvs.append((lv_m, mnm))
                    all_mvs.add(mnm)
        if pidx < len(n016_rx.files):
            raw_tp = bytes(n016_rx.files[pidx])
            if len(raw_tp) >= 0x38:
                for b_i, (_, mnm_t, _) in bit_to_tm_std.items():
                    if raw_tp[0x28 + (b_i // 8)] & (1 << (b_i % 8)):
                        all_mvs.add(mnm_t)
        for ext_mid in read_tml1_compat(tml1_raw, pidx, ext_tm_bit_map):
            if 0 < ext_mid < len(lut.move_names):
                all_mvs.add(lut.move_names[ext_mid])
        return lvl_mvs, all_mvs

    def _synth_sol_mon(
        sp_label: str,
        strat_ttl: str,
        strat_need: str,
        strat_exec: str,
        boss_lv: int = 100,
        cap: int | None = None,
        boss_split: int | None = None,
    ) -> dict | None:
        info = _strat_mon_by_nm.get(sp_label)
        if not info:
            return None
        sid, fm, pidx = info
        if pidx >= len(n016_rx.files):
            return None
        if not _is_evo_legal_at_cap(sid, cap, boss_split):
            return None
        pr = read_personal(bytes(n016_rx.files[pidx]))
        abs_raw = [lut.ability_names[pr[k]] for k in ('ability1', 'ability2', 'ability_hidden') if pr[k] < len(lut.ability_names) and lut.ability_names[pr[k]] not in ('', '--')]
        strat_all = f'{strat_ttl} {strat_need} {strat_exec}'
        chosen_ab = next((a for a in abs_raw if a.lower() in strat_all.lower()), abs_raw[0] if abs_raw else '')
        lvl_mvs, compat_all = _sp_known_moves_set(pidx)
        picked_mvs: list[str] = []
        for m in _STRAT_LINK_RE.finditer(strat_all):
            tok = m.group(1)
            ent = _strat_tok_map.get(tok)
            if ent and ent[0] in ('move', 'move_ctx'):
                mid_c = int(ent[1])
                rom_mnm = lut.move_names[mid_c]
                if rom_mnm in compat_all and rom_mnm not in picked_mvs:
                    picked_mvs.append(rom_mnm)
                    if len(picked_mvs) >= 3:
                        break
        # Fill remaining move slots with cap-legal level-up moves first, then lowest level
        mv_ceiling = cap if cap is not None else boss_lv + 4
        if len(picked_mvs) < 3:
            avail_lvl = [(lv, mn) for lv, mn in lvl_mvs if mn not in picked_mvs and lv <= mv_ceiling]
            if not avail_lvl:
                avail_lvl = [(lv, mn) for lv, mn in lvl_mvs if mn not in picked_mvs][:6]
            scored_lvl = []
            for lv_l, mn in avail_lvl:
                mid_l = _strat_move_by_nm.get(mn, 0)
                bp_l = read_move(bytes(n021_rx.files[mid_l]))['power'] if 0 < mid_l < len(n021_rx.files) else 0
                scored_lvl.append((bp_l, lv_l, mn))
            scored_lvl.sort(key=lambda x: (-x[0], -x[1]))
            for _, _, mn in scored_lvl:
                picked_mvs.append(mn)
                if len(picked_mvs) >= 3:
                    break
        # Pick matching TM if mentioned in strategy and compatible
        tm_str = ''
        for tm_m in re.finditer(r'\bTM(\d{2,3})\b', strat_all):
            tnum = int(tm_m.group(1))
            if tnum in _strat_tm_by_num:
                _, tmid = _strat_tm_by_num[tnum]
                if 0 < tmid < len(lut.move_names) and lut.move_names[tmid] in compat_all:
                    tm_str = f'TM{tnum:02d}'
                    break
        disp_nm = SPECIAL_FORM_LABELS.get((sid, fm), sp_label if fm else lut.species_names[sid])
        role_txt = strat_ttl.strip()
        if len(role_txt) > 58:
            role_txt = role_txt[:55].rsplit(' ', 1)[0] + '…'
        earliest_spl, src_str = _find_sp_earliest_and_src(sid, cap=cap)
        return {
            'species': lut.species_names[sid],
            'display': disp_nm,
            'form': fm,
            'ability': chosen_ab,
            'source': src_str,
            'earliest_split': earliest_spl,
            'moves': picked_mvs[:3],
            'tm': tm_str,
            'role': f'Key pick for {role_txt}',
        }

    # Curated fallbacks ONLY for pure-mechanic strategies whose "What You'll Need" names no Pokémon
    _FALLBACK_STRAT_COUNTERS: dict[tuple[str, int], list[str]] = {
        ('grimsley', 2): ['Chandelure', 'Lucario'],
        ('caitlin', 2): ['Drapion', 'Empoleon'],
        ('whitney', 1): ['Sableye', 'Dusknoir'],
        ('clair', 2): ['Whimsicott', 'Weavile'],
        ('will', 2): ['Metagross', 'Aggron'],
        ('karen', 2): ['Crobat', 'Whimsicott'],
    }

    from tools.guide.vol2_facts import validate_battle_advice
    advice_machines = {entry['num']: entry for entry in tm_entries}

    def compatible_machine(sid, mid):
        if mid in tm_bit_map:
            bit = tm_bit_map[mid]
            return bool(n016_rx.files[sid][40 + bit // 8] & (1 << (bit % 8)))
        return mid in read_tml1_compat(tml1_raw, sid, ext_tm_bit_map)

    def render_boss_spread(slug: str) -> str:
        spec = boss_spec_by_slug.get(slug)
        if not spec:
            return ''
        n_tid = spec['normal_tid']
        c_tid = spec.get('challenge_tid')
        n_tr = tr_by_id.get(n_tid)
        c_tr = tr_by_id.get(c_tid) if c_tid else None
        curr = curr_by_tid.get(n_tid) or (curr_by_tid.get(c_tid) if c_tid else None)
        if curr:
            rendered_curriculum_names.add(curr['name'])
        dossier = MILESTONE_DOSSIERS.get(slug, {})
        validate_battle_advice(spec, dossier, all_tr_by_id, lut, mega_form_by_sp_item,
                               advice_machines, compatible_machine, mega_ability_by_sp_item)
        theme = spec['theme']

        portrait = boss_trainer_b64.get(slug)
        if portrait:
            portrait_img = f'<img class="mp-portrait img-shimmer" src="{portrait}"{_dims_attr(portrait, (80, 80))} alt="{html.escape(spec["title"])}" loading="lazy" onload="this.classList.remove(\'img-shimmer\')">'
        else:
            s_idx_b = get_trainer_sprite_idx(n_tid)
            portrait_img = (
                f'<img class="mp-portrait img-shimmer" data-trspr="{s_idx_b}" src="{BLANK_GIF}" width="80" height="80" decoding="async" alt="{html.escape(spec["title"])}">'
                if s_idx_b is not None else ''
            )

        # Specialty type logos & region/badge pills
        spec_types = dossier.get('specialty', [])
        if spec_types:
            spec_badges = ''.join(type_badge_img(t) for t in spec_types)
        else:
            spec_badges = '<span class="mp-spec-all">ALL-TYPE MASTER</span>'
        region_txt = dossier.get('region', 'Unova League')
        epithet = dossier.get('epithet', spec.get('badge', 'Milestone Boss'))
        quote = dossier.get('quote', '')
        bio = dossier.get('bio', '')
        signature = dossier.get('signature', '')
        gimmick = (curr.get('gimmick') if curr else None) or spec.get('gimmick') or ''

        # Live Easy / Normal / Challenge diff bar + Mega Evolution ace badge (mode-aware!)
        e_diff_line = ''
        n_diff_line = ''
        c_diff_line = ''
        n_megas: list[str] = []
        c_megas: list[str] = []
        def _diff_segs(mode: str, segs: list[str]) -> str:
            # Each segment is an unbreakable unit; lines may only break at the · separators
            return f'<b>{mode}:</b> ' + ' · '.join(f'<span class="dseg">{x}</span>' for x in segs if x)
        n_dd = get_tr_diff_delta(n_tid) if n_tr else 0
        c_dd = get_tr_diff_delta(c_tid) if c_tr else n_dd
        if n_tr:
            n_cnt = len(n_tr['pokemon'])
            n_max = max(int(p['level']) for p in n_tr['pokemon'])
            n_fmt = format_badge(n_tr.get('battle_format', 0))[0]
            e_lv_h = f'<span data-lv-b="{n_max}" data-lv-tid="{n_tid}" data-lv-d="{n_dd}" data-lv-p="Lv ">Lv {n_max}</span>'
            e_diff_line = _diff_segs('Easy', [f'{n_cnt} Pokémon', f'Ace {e_lv_h}', n_fmt, 'Switch', 'Items ON'])
            n_diff_line = _diff_segs('Normal', [f'{n_cnt} Pokémon', f'Ace {e_lv_h}', n_fmt, 'Set', 'No Items'])
            for p in n_tr['pokemon']:
                if norm_key(p.get('item') or '') in MEGA_STONE_SPECIES:
                    n_megas.append(f"{p['species']} ({p['item']})")
        if c_tr:
            c_cnt = len(c_tr['pokemon'])
            c_max = max(int(p['level']) for p in c_tr['pokemon'])
            c_fmt = format_badge(c_tr.get('battle_format', 0))[0]
            extra_s = f' (+{c_cnt - len(n_tr["pokemon"])})' if (n_tr and c_cnt > len(n_tr['pokemon'])) else ''
            c_lv_h = f'<span data-lv-b="{c_max}" data-lv-tid="{c_tid}" data-lv-d="{c_dd}" data-lv-p="Lv ">Lv {c_max}</span>'
            c_diff_line = _diff_segs('Challenge', [f'{c_cnt} Pokémon{extra_s}', f'Ace {c_lv_h}', c_fmt, 'Comp IV/EV', 'Set', 'No Items'])
            for p in c_tr['pokemon']:
                if norm_key(p.get('item') or '') in MEGA_STONE_SPECIES:
                    c_megas.append(f"{p['species']} ({p['item']})")
        elif n_tr:
            # Shared roster across all difficulties: Challenge scales levels & stats by +zone_delta!
            n_cnt = len(n_tr['pokemon'])
            n_max = max(int(p['level']) for p in n_tr['pokemon'])
            n_fmt = format_badge(n_tr.get('battle_format', 0))[0]
            c_lv_h = f'<span data-lv-b="{n_max}" data-lv-tid="{n_tid}" data-lv-d="{n_dd}" data-lv-p="Lv ">Lv {n_max}</span>'
            c_diff_line = _diff_segs('Challenge', [f'{n_cnt} Pokémon', f'Ace {c_lv_h}', n_fmt, 'Set', 'No Items'])
            c_megas = list(n_megas)

        if c_tr and n_megas != c_megas:
            mc_parts = []
            if n_megas:
                mc_parts.append(f'<div class="mp-mega-strip diff-pane diff-normal">💎 <b>Mega Evolution Threat (Normal / Easy):</b> {html.escape(" · ".join(n_megas))}</div>')
            if c_megas:
                mc_parts.append(f'<div class="mp-mega-strip diff-pane diff-challenge">💎 <b>Mega Evolution Threat (Challenge):</b> {html.escape(" · ".join(c_megas))}</div>')
            mega_callout = ''.join(mc_parts)
        else:
            mega_callout = (
                f'<div class="mp-mega-strip">💎 <b>Mega Evolution Threat:</b> {html.escape(" · ".join(n_megas or c_megas))}</div>'
                if (n_megas or c_megas) else ''
            )
        diff_strip_html = (
            f'<div class="mp-diff-strip">'
            f'<span class="diff-pane diff-easy-only">{e_diff_line}</span>'
            f'<span class="diff-pane diff-norm-only">{n_diff_line}</span>'
            f'<span class="diff-pane diff-challenge">{c_diff_line}</span>'
            f'</div>'
        )

        curr_rec_entries: list[dict] = []
        if curr and curr.get('intended_solutions'):
            for s in curr['intended_solutions']:
                curr_rec_entries.append({
                    'species': s['species'],
                    'ability': s.get('ability') or '',
                    'source': _clean_player_src(s.get('source', ''), s.get('source_enc_id')),
                    'moves': s.get('moves', []),
                    'tm': s.get('tm') or '',
                    'role': s.get('role') or '',
                })
        jc_rec_entries: list[dict] = []
        if spec.get('johto_counters'):
            for sp_j, src_j, ab_j, mvs_j, role_j in spec['johto_counters']:
                jc_rec_entries.append({
                    'species': sp_j,
                    'ability': ab_j or '',
                    'source': _clean_player_src(src_j),
                    'moves': list(mvs_j),
                    'tm': '',
                    'role': role_j or '',
                })

        strats_list = list(spec.get('strategies') or [])

        def _sp_pats(sp_name: str) -> list[str]:
            base = sp_name.split(' (')[0].strip()
            pats = [base]
            if '-' in base:
                pats.append(base.split('-')[0].strip())
            return [p for p in pats if p]

        if curr_rec_entries and jc_rec_entries and strats_list:
            def _need_match_cnt(entries: list[dict]) -> int:
                return sum(
                    1 for r in entries
                    if any(
                        re.search(r'\b' + re.escape(p) + r'\b', st[1], re.I)
                        for st in strats_list
                        for p in _sp_pats(r['species'])
                    )
                )
            rec_entries = jc_rec_entries if _need_match_cnt(jc_rec_entries) > _need_match_cnt(curr_rec_entries) else curr_rec_entries
        else:
            rec_entries = curr_rec_entries or jc_rec_entries

        def _render_sol_mon(s: dict) -> str:
            fm_s = int(s.get('form', 0))
            disp_s = s.get('display') or s['species']
            sp_pidx = _safe_pidx(s['species'], fm_s)
            clk_a = f' data-dex="{sp_pidx}"' if sp_pidx > 0 else ''
            hint_html = '<span class="sol-dex-hint">Dex ›</span>' if sp_pidx > 0 else ''
            ab_raw = (s.get('ability') or '').strip()
            if ab_raw:
                ab_k = _strat_ab_by_nm.get(ab_raw) or norm_key(ab_raw)
                ab_html = f' <span class="sol-ab clk-inline" data-ab-link="{html.escape(ab_k)}">({html.escape(ab_raw)})</span>'
            else:
                ab_html = ''
            mv_links = []
            for mv_s in s.get('moves') or []:
                mid_m = _strat_move_by_nm.get(mv_s)
                if mid_m:
                    mv_links.append(f'<span class="clk-inline sol-link sol-link-move" data-move-link="{mid_m}">{html.escape(mv_s)}</span>')
                else:
                    mv_links.append(html.escape(mv_s))
            mvs_html = ', '.join(mv_links)
            tm_raw = (s.get('tm') or '').strip()
            if tm_raw:
                tm_m = re.match(r'^(TM|HM)(\d{2,3})\b', tm_raw, re.I)
                if tm_m:
                    tm_ik = f'{tm_m.group(1).lower()}{int(tm_m.group(2)):02d}'
                    referenced_items_norm.add(tm_ik)
                    tm_html = f' · <span class="clk-inline sol-link sol-link-item" data-item-link="{tm_ik}">{html.escape(tm_raw)}</span>'
                else:
                    tm_html = f' · {_linkify_strategy_text(tm_raw)}'
            else:
                tm_html = ''
            src_html = _linkify_strategy_text(s.get('source') or '')
            role_html = f'<div class="sol-role">{_linkify_strategy_text(s["role"])}</div>' if s.get('role') else ''
            return (
                f'<div class="sol-mon clk-card"{clk_a}>'
                f'{mon_img_tag(s["species"], fm_s, "", "sol-spr", disp_s)}'
                f'<div class="sol-mon-body">'
                f'<div class="sol-mon-id">'
                f'<div class="sol-mon-top"><span class="sol-name">{html.escape(disp_s)}{ab_html}</span>{hint_html}</div>'
                f'<div class="sol-src">📍 {src_html}</div>'
                f'</div>'
                f'<div class="sol-mon-info">'
                f'<div class="sol-mvs">⚔ {mvs_html}{tm_html}</div>'
                f'{role_html}</div>'
                f'</div>'
                f'</div>'
            )

        def _assign_recs_to_strats(strats: list, entries: list[dict]) -> list[list[dict]]:
            n_s = len(strats)
            buckets: list[list[dict]] = [[] for _ in range(n_s)]
            if not n_s:
                return buckets
            if entries:
                candidates = []
                for r in entries:
                    ps = _sp_pats(r['species'])
                    need_hits = []
                    all_hits = []
                    for i, st in enumerate(strats):
                        need_txt = st[1]
                        full_txt = ' '.join(st)
                        if any(re.search(r'\b' + re.escape(p) + r'\b', need_txt, re.I) for p in ps):
                            need_hits.append(i)
                        if any(re.search(r'\b' + re.escape(p) + r'\b', full_txt, re.I) for p in ps):
                            all_hits.append(i)
                    candidates.append((r, need_hits, all_hits))
                deferred = []
                for r, need_hits, all_hits in candidates:
                    if len(need_hits) == 1 and len(buckets[need_hits[0]]) < 2:
                        buckets[need_hits[0]].append(r)
                    else:
                        deferred.append((r, need_hits, all_hits))

                _stop = {'with', 'from', 'that', 'this', 'into', 'your', 'very', 'more', 'while', 'every', 'cleans', 'breaks', 'checks', 'walls'}

                def _kw_score(r: dict, st) -> int:
                    txt = ' '.join(st).lower()
                    sc_v = 0
                    if r.get('tm') and r['tm'].lower() in txt:
                        sc_v += 6
                    for mv in r.get('moves', []):
                        if mv.lower() in txt:
                            sc_v += 4
                    if r.get('ability') and r['ability'].lower() in txt:
                        sc_v += 4
                    for w in re.findall(r'[a-z]{4,}', (r.get('role') or '').lower()):
                        if w not in _stop and w in txt:
                            sc_v += 1
                    return sc_v

                for r, need_hits, all_hits in deferred:
                    pool = [i for i in (need_hits or all_hits or list(range(n_s))) if len(buckets[i]) < 2] or list(range(n_s))
                    best_i = max(pool, key=lambda i: (_kw_score(r, strats[i]), -len(buckets[i]), -i))
                    if len(buckets[best_i]) < 2:
                        buckets[best_i].append(r)

            # Cap every strategy at 2 cards; synthesize only cap-legal picks named in "What You'll Need",
            # and fall back to _FALLBACK_STRAT_COUNTERS only for pure-mechanic strategies naming no Pokémon.
            boss_lv_est = max((int(pm['level']) for pm in (n_tr or c_tr or {}).get('pokemon', [])), default=50)
            boss_cap = int((curr.get('cap') if curr else None) or spec.get('cap') or boss_lv_est)
            boss_split = int(curr['split']) if (curr and curr.get('split') is not None) else None
            target_per_strat = min(2, max(1, max((len(b) for b in buckets), default=1)))
            for i, st in enumerate(strats):
                if len(buckets[i]) >= target_per_strat:
                    continue
                st_ttl = st[0]
                st_need = st[1] if len(st) >= 2 else ''
                st_exec = st[2] if len(st) >= 3 else ''
                existing_sp = {r['species'].lower() for r in buckets[i]}

                def _ancestors_of(sid_a: int) -> set[int]:
                    out, cur = {sid_a}, [sid_a]
                    for _ in range(3):
                        nxt = [par for c in cur for par, _ in _rev_evo_parents.get(c, ()) if par not in out]
                        out.update(nxt)
                        cur = nxt
                        if not cur:
                            break
                    return out

                existing_fam: set[int] = set()
                for r in buckets[i]:
                    info_e = _strat_mon_by_nm.get(r['species'])
                    if info_e:
                        existing_fam.update(_ancestors_of(info_e[0]))
                need_labels: list[str] = []
                for m in _STRAT_LINK_RE.finditer(st_need):
                    tok = m.group(1)
                    ent = _strat_tok_map.get(tok)
                    if ent and ent[0] == 'mon' and not tok.startswith('Mega '):
                        if tok not in need_labels:
                            need_labels.append(tok)
                cand_labels = list(need_labels)
                if not buckets[i] and not cand_labels:
                    cand_labels = list(_FALLBACK_STRAT_COUNTERS.get((slug, i), []))
                cand_syns: list[dict] = []
                for lbl_c in cand_labels:
                    info_l = _strat_mon_by_nm.get(lbl_c)
                    if info_l and (_ancestors_of(info_l[0]) & existing_fam):
                        continue
                    syn = _synth_sol_mon(
                        lbl_c,
                        st_ttl,
                        st_need,
                        st_exec,
                        boss_lv=boss_lv_est,
                        cap=boss_cap,
                        boss_split=boss_split,
                    )
                    if syn and syn['species'].lower() not in existing_sp:
                        cand_syns.append(syn)
                # Prefer earliest catchable candidates (especially important for early gyms like Cheren/Roxie!)
                cand_syns.sort(key=lambda x: x.get('earliest_split', 99))
                for syn in cand_syns:
                    if len(buckets[i]) >= target_per_strat:
                        break
                    info_s = _strat_mon_by_nm.get(syn['species'])
                    if info_s and (_ancestors_of(info_s[0]) & existing_fam):
                        continue
                    if syn['species'].lower() not in existing_sp:
                        existing_sp.add(syn['species'].lower())
                        if info_s:
                            existing_fam.update(_ancestors_of(info_s[0]))
                        buckets[i].append(syn)
            for s_idx, b_recs in enumerate(buckets):
                for rec in b_recs:
                    info_c = _strat_mon_by_nm.get(rec['species'])
                    if info_c and not _is_evo_legal_at_cap(info_c[0], boss_cap, boss_split):
                        raise ValueError(
                            f"{slug} strategy {s_idx + 1} recommends {rec['species']} "
                            f"which cannot evolve by Lv {boss_cap} cap"
                        )
            return buckets

        sol_parts: list[str] = [prep_summary(curr)] if curr else []
        prep_line = (
            f'<div class="sol-prep"><b>🎒 Before You Battle:</b> {_linkify_strategy_text(spec["prep"])}</div>'
            if spec.get('prep') else ''
        )
        if prep_line:
            sol_parts.append(prep_line)

        if strats_list:
            rec_buckets = _assign_recs_to_strats(strats_list, rec_entries)
            plan_items = []
            for s_idx, (strat, b_recs) in enumerate(zip(strats_list, rec_buckets), 1):
                inline_mons_html = ''
                if b_recs:
                    n_b = min(3, len(b_recs))
                    inline_mons_html = (
                        f'<div class="sol-inline-mons sol-inline-n{n_b}">'
                        f'{"".join(_render_sol_mon(s) for s in b_recs)}'
                        f'</div>'
                    )
                if len(strat) == 3:
                    pname, pneed, pexec = strat
                    plan_items.append(
                        f'<div class="sol-plan-card">'
                        f'<div class="sol-plan-head"><span class="sol-num">Strategy {s_idx}</span>'
                        f'<span class="sol-plan-ttl">{html.escape(pname)}</span></div>'
                        f'<div class="sol-need-box"><span class="sol-step-lbl sol-lbl-need">What You’ll Need</span>'
                        f'<div class="sol-step-txt">{_linkify_strategy_text(pneed)}</div>'
                        f'{inline_mons_html}</div>'
                        f'<div class="sol-exec-box"><span class="sol-step-lbl sol-lbl-exec">How to Execute</span>'
                        f'<div class="sol-step-txt">{_linkify_strategy_text(pexec)}</div></div>'
                        f'</div>'
                    )
                else:
                    pname, pdesc = strat
                    plan_items.append(
                        f'<div class="sol-plan-card">'
                        f'<div class="sol-plan-head"><span class="sol-num">Strategy {s_idx}</span>'
                        f'<span class="sol-plan-ttl">{html.escape(pname)}</span></div>'
                        f'<div class="sol-plan-txt">{_linkify_strategy_text(pdesc)}</div>'
                        f'{inline_mons_html}'
                        f'</div>'
                    )
            sol_parts.append(f'<div class="sol-plans">{"".join(plan_items)}</div>')
        elif rec_entries:
            n_b = min(3, len(rec_entries))
            sol_parts.append(
                f'<div class="sol-inline-mons sol-inline-n{n_b}">'
                f'{"".join(_render_sol_mon(s) for s in rec_entries)}'
                f'</div>'
            )

        sol_hdr_hint = (
            '<span class="sol-hdr-hint">Click any Pokémon, move, item, ability, or route for details</span>'
            if (rec_entries or strats_list) else ''
        )
        sol_html = (
            f'<div class="sol-box">'
            f'<div class="sol-hdr"><span>🏆 Strategies to Win</span>{sol_hdr_hint}</div>'
            f'{"".join(sol_parts)}'
            f'</div>'
        ) if sol_parts else ''

        brief = briefings_by_slug.get(slug, '')
        brief_html = (
            f'<div class="brief-box"><b>💬 In-Game Gym Guide Briefing:</b> '
            f'“{html.escape(brief.replace("[SCROLL]", " ").replace("[PAGE]", " "))}”</div>'
            if brief else ''
        )
        reward = spec.get('reward') or ''
        quote_html = f'<blockquote class="mp-quote">{html.escape(quote)}</blockquote>' if quote else ''
        dossier_grid_html = ''
        if bio or signature or gimmick:
            dossier_grid_html = (
                f'<div class="mp-dossier-grid">'
                f'<div class="mp-dossier-card" style="border-left-color:{theme}">'
                f'<div class="mp-d-hdr">📖 Trainer Dossier &amp; Story Background</div>'
                f'<p class="mp-d-text">{_fmt_prose(bio)}</p>'
                f'</div>'
                f'<div class="mp-dossier-card" style="border-left-color:#0f172a">'
                f'<div class="mp-d-hdr">⚔ Arena Specialty &amp; Battle Profile</div>'
                f'<p class="mp-d-text">{_fmt_prose(signature)}</p>'
                f'<div class="mp-gimmick-line"><b>Core Mechanic:</b> {html.escape(gimmick)}</div>'
                f'{mega_callout}'
                f'{diff_strip_html}'
                f'</div>'
                f'</div>'
            )

        if n_tr and c_tr:
            teams_section_html = (
                f'<div class="diff-pane diff-normal">{render_team_grid(n_tr, "Standard Roster", "#2563eb", label_html="<span class=&quot;diff-pane diff-easy-only&quot;>Easy Mode Roster (Classic · Switch · Items ON)</span><span class=&quot;diff-pane diff-norm-only&quot;>Normal Mode Roster (Forced Set · No Battle Items)</span>".replace("&quot;", chr(34)))}</div>'
                f'<div class="diff-pane diff-challenge">{render_team_grid(c_tr, "Challenge Mode Roster (Forced Set · No Battle Items · Competitive IV/EV/Nature)", "#dc2626")}</div>'
            )
        elif n_tr:
            teams_section_html = render_team_grid(
                n_tr,
                "Shared Roster (Easy / Normal / Challenge)",
                "#2563eb",
                label_html=(
                    '<span class="diff-pane diff-easy-only">Easy Mode Roster (Classic · Switch · Items ON)</span>'
                    '<span class="diff-pane diff-norm-only">Normal Mode Roster (Forced Set · No Battle Items)</span>'
                    '<span class="diff-pane diff-challenge" style="color:#dc2626">Challenge Mode Roster (Boosted Levels · Competitive IV/EV/Nature)</span>'
                ),
            )
        else:
            teams_section_html = render_team_grid(c_tr, "Challenge Mode Roster (Forced Set · No Battle Items · Competitive IV/EV/Nature)", "#dc2626")

        # Build crisp, de-duplicated boss identity + structured 2-cell stat bar (zero redundant tag soup!)
        _raw_t = spec['title']
        _rhs = _raw_t.split('—')[-1].strip() if '—' in _raw_t else _raw_t
        _m_par = re.search(r'\(([^)]+)\)\s*$', _rhs)
        boss_disp_name = _m_par.group(1).strip() if _m_par else _rhs
        boss_disp_name = re.sub(r'^(?:Team Plasma Boss|Neo Team Plasma Boss)\s+', '', boss_disp_name).strip()
        _loc_s = str(spec.get('location', '') or '').strip()
        _bdg_s = str(spec.get('badge', '') or '').strip()
        if n_tr:
            _n_nm = f'{boss_disp_name} (Normal)' if c_tr else boss_disp_name
            _register_trainer_meta(
                int(n_tid), name=_n_nm, role=f'{_bdg_s or "Milestone Boss"} · Normal',
                loc=_loc_s or _bdg_s, anchor=f'boss-{slug}', prio=3
            )
        if c_tr:
            _c_nm = f'{boss_disp_name} (Challenge)' if n_tr else boss_disp_name
            _register_trainer_meta(
                int(c_tid), name=_c_nm, role=f'{_bdg_s or "Milestone Boss"} · Challenge',
                loc=_loc_s or _bdg_s, anchor=f'boss-{slug}', prio=3
            )
        _gb_info = GYM_BADGE_BY_BOSS.get(slug)
        _meta_bits = []
        if _loc_s:
            _meta_bits.append(f'📍 {html.escape(_loc_s)}')
        if _bdg_s and _bdg_s.lower() not in _loc_s.lower() and not _gb_info:
            _meta_bits.append(f'🏅 {html.escape(_bdg_s)}')
        meta_line_html = f'<div class="mp-meta-line">{" · ".join(_meta_bits)}</div>' if _meta_bits else ''
        # Strip duplicate badge name from reward string if already displayed in the Badge Medallion
        _rew_clean = reward
        if _bdg_s and _rew_clean.lower().startswith(_bdg_s.lower()):
            _rew_clean = re.sub(r'^[^·]+·\s*', '', _rew_clean).strip()
        if _gb_info and not _rew_clean:
            _rew_clean = f'{_gb_info["name"]} · {_gb_info["region"]} Gym #{_gb_info["num"]} Cleared'
        _stats_cells = [
            f'<div class="mp-stat-cell mp-stat-cap"><span class="mp-stat-lbl">LEVEL CAP</span><b class="mp-stat-val">Lv&nbsp;{html.escape(str(spec.get("cap", "")))}</b></div>'
        ]
        if _rew_clean:
            _stats_cells.append(
                f'<div class="mp-stat-cell mp-stat-rew"><span class="mp-stat-lbl">VICTORY REWARD</span><b class="mp-stat-val">💎 {html.escape(_rew_clean)}</b></div>'
            )

        mp_badge_medal_html = ''
        badge_obtain_html = ''
        if _gb_info:
            _b_art_hero = gym_badge_art(_gb_info['slug'], 'gb-art gb-art-hero', f'{_gb_info["name"]} — {_gb_info["gym"]}')
            _b_art_card = gym_badge_art(_gb_info['slug'], 'gb-art gb-art-card', f'{_gb_info["name"]} — Obtained at {_gb_info["gym"]}')
            mp_badge_medal_html = (
                f'<div class="mp-badge-medal" title="Defeat {html.escape(boss_disp_name)} to earn the {html.escape(_gb_info["name"])}">'
                f'<div class="mp-badge-art-wrap">{_b_art_hero}</div>'
                f'<div class="mp-badge-meta">'
                f'<span class="mp-badge-kicker">{html.escape(_gb_info["region"].upper())} GYM #{_gb_info["num"]}</span>'
                f'<b class="mp-badge-nm">{html.escape(_gb_info["name"])}</b>'
                f'</div></div>'
            )
            _unlock_detail = _rew_clean or reward
            badge_obtain_html = (
                f'<div class="badge-obtain-bar" data-badge-boss="{html.escape(slug)}" style="--gb-accent:{theme}">'
                f'<div class="bo-art-slot">{_b_art_card}</div>'
                f'<div class="bo-info">'
                f'<div class="bo-kicker">BADGE OBTAINED · {html.escape(_gb_info["region"].upper())} GYM #{_gb_info["num"]} · {html.escape(_gb_info["gym"].upper())}</div>'
                f'<div class="bo-title">{html.escape(_gb_info["name"])} Earned</div>'
                f'<div class="bo-sub">Defeat <b>{html.escape(boss_disp_name)}</b> here to obtain the <b>{html.escape(_gb_info["name"])}</b>'
                f'{f" · Unlocks: {html.escape(_unlock_detail)}" if _unlock_detail and _unlock_detail != _gb_info["name"] else ""}</div>'
                f'</div>'
                f'<button type="button" class="bo-claim-btn" onclick="toggleBossBadge({js_str_attr(slug)})">Mark Obtained</button>'
                f'</div>'
            )

        _CHAMPION_BOSS_SLUGS = {'iris', 'lance', 'red'}
        _gym_accent = (
            'champion' if slug in _CHAMPION_BOSS_SLUGS
            else (re.sub(r'[^a-z]+', '', str(spec_types[0]).lower()) if spec_types else 'champion')
        )
        return (
            f'<article class="boss-spread milestone-page" id="boss-{slug}" data-gym-accent="{html.escape(_gym_accent)}">'
            f'<div class="mp-topbar card-stk-hdr" style="border-top:4px solid {theme}">'
            f'<div class="stk-swap">'
            f'<span class="stk-kicker"><span class="mp-pill-reg" title="{html.escape(region_txt)}" style="background:{theme};color:{_contrast_fg(theme)}">{html.escape(region_txt)}</span></span>'
            f'<span class="stk-ttl"><span class="stk-dot" style="background:{theme}"></span><span class="stk-ttl-txt">{html.escape(boss_disp_name)}</span></span>'
            f'</div>'
            f'<label class="trk-pill-lbl trk-cb-only" onclick="event.stopPropagation()" title="Mark boss defeated" aria-label="Mark boss defeated"><input type="checkbox" class="trk-cb" data-trk="boss:{html.escape(slug)}"></label>'
            f'</div>'
            f'<div class="mp-hero">'
            f'<div class="mp-id-row{" mp-id-has-badge" if _gb_info else ""}">'
            f'<div class="mp-pedestal is-click" style="border-color:{theme}"{_tr_link_attrs(n_tid, boss_disp_name, chal_tid=c_tid)}>'
            f'{portrait_img}'
            f'<div class="mp-ped-types">{spec_badges}</div>'
            f'</div>'
            f'<div class="mp-id-text">'
            f'<h3 class="mp-title">{html.escape(boss_disp_name)}</h3>'
            f'<div class="mp-epithet">{html.escape(epithet)}</div>'
            f'{meta_line_html}'
            f'</div>'
            f'{mp_badge_medal_html}'
            f'</div>'
            f'<div class="mp-stats-bar">{"".join(_stats_cells)}</div>'
            f'{quote_html}'
            f'</div>'
            f'<div class="mp-body">'
            f'{dossier_grid_html}'
            f'{brief_html}'
            f'{teams_section_html}'
            f'{sol_html}'
            f'{badge_obtain_html}'
            f'</div>'
            f'</article>'
        )

    # ------------------------------------------------------------------
    # Assemble Volume 1 Chapters 1-13
    # ------------------------------------------------------------------
    print('[4/6] Rendering Chapters 1-13 (219 Encounters, 29 Boss Spreads, 1,139 Trainers)...')
    extra_unova_story = [t for t in tr_unova if int(t['id']) not in milestone_tids and t.get('mode', 'Normal') == 'Normal' and int(t['id']) not in {143, 144, 145, 146, 536}]
    unova_routes = [t for t in tr_routes if t.get('region') == 'Unova']

    toc_unova_rows = []
    toc_johto_rows = []
    cap_ladder_items = []
    chapters_html = []
    # Split/level bands cannot establish access. A table with a dedicated
    # map must never leak into an earlier chapter's additional encounters.
    mapped_eids = set(primary_eids)
    mapped_eids.update(eid for zid, extras in MAP_EXTRA_ENCS.items() if str(zid) in map_img_b64 for eid in extras)
    globally_rendered_eids: set[int] = set()
    # Reserve all trainers explicitly pinned on ANY chapter's atlas map (including split sub-maps),
    # scripted encounter cards, or Gym interior cards so they never leak into an earlier chapter's fallback drawer!
    reserved_atlas_tr_ids: set[int] = set()
    for _mm in maps_manifest:
        for _p in _mm.get('pins', []):
            if _p.get('k') == 'trainer' and int(_p.get('id', 0)) > 0:
                reserved_atlas_tr_ids.add(int(_p['id']))
    for _scs in SCRIPTED_ENCOUNTERS.values():
        for _sc in _scs:
            for _tid in _sc.get('tids', []):
                reserved_atlas_tr_ids.add(int(_tid))
    for _gi in GYM_INTERIOR_TRAINERS.values():
        for _tid in _gi.get('tids', []):
            reserved_atlas_tr_ids.add(int(_tid))
    for _mi in MAP_INTERIOR_TRAINERS.values():
        for _tid in _mi[2]:
            reserved_atlas_tr_ids.add(int(_tid))
    for _ds in CHAPTER_STORY_DOSSIERS.values():
        for _d in _ds:
            for _tid in _d.get('trainer_ids', []):
                reserved_atlas_tr_ids.add(int(_tid))
    reserved_atlas_tr_ids |= _NON_OPPONENT_TIDS

    # Precompute concise chronological Route Progression Rail stops per chapter from maps_manifest
    def _build_ch_route_stops(ch_id: str, max_stops: int = 7) -> str:
        stops: list[str] = []
        seen_s: set[str] = set()
        for _mm_s in maps_manifest:
            if _mm_s.get('ch') != ch_id or _mm_s.get('interior'):
                continue
            _ttl_s = str(_mm_s.get('title') or '').strip()
            if not _ttl_s:
                continue
            # Strip split suffixes (" — East ...") and floor/sub-area parentheticals (" (1F)")
            _short_s = re.split(r'\s+[—–-]\s+', _ttl_s, maxsplit=1)[0]
            _short_s = re.sub(r'\s*\([^)]*\)\s*$', '', _short_s).strip()
            _key_s = _short_s.lower()
            if _short_s and _key_s not in seen_s:
                seen_s.add(_key_s)
                stops.append(_short_s)
        if len(stops) > max_stops:
            # Keep start, evenly spaced middle milestones, and final destination
            idxs = [round(i * (len(stops) - 1) / (max_stops - 1)) for i in range(max_stops)]
            stops = [stops[i] for i in dict.fromkeys(idxs)]
        return '|'.join(stops)

    for ch in UNOVA_CHAPTERS:
        _cur_ch_ctx['id'] = ch['id']
        _cur_ch_ctx['lbl'] = f'Ch. {ch["ch"]}'
        sp = ch['split']
        lo, hi = ch['lv_lo'], ch['lv_hi']
        ch_encs = [loc for loc in enc_all if loc.get('split') == sp]
        ch_marts = [m for m in marts_all if m.get('split') == sp]
        ch_items = [it for it in items_all if it.get('split') == sp]
        ch_route_tr = [t for t in unova_routes if lo <= max(p['level'] for p in t['pokemon']) <= hi]

        _pin_col = next((c for n, _, _, _, _, c, _ in UNOVA_MAP_PINS if n == ch['ch']), ch['color'])
        _pin_lbl = next((l for n, _, l, _, _, _, _ in UNOVA_MAP_PINS if n == ch['ch']), ch['title'])
        _ch_gbs = GYM_BADGES_BY_CH.get(ch['id'], [])
        _toc_gb_html = (
            '<span class="toc-gb-wrap">' + ''.join(gym_badge_art(b['slug'], 'gb-art gb-art-toc', f'{b["name"]} ({b["gym"]})') for b in _ch_gbs) + '</span>'
            if _ch_gbs else ''
        )
        toc_unova_rows.append(
            f'<li><a class="toc-ch-row" href="#{ch["id"]}" data-pin="{ch["ch"]}" style="--pin-c:{_pin_col}" '
            f'data-spot-num="{ch["ch"]}" data-spot-ttl="Ch. {ch["ch"]:02d} · {html.escape(ch["title"])}" '
            f'data-spot-sub="{html.escape(ch["badge"])} · {html.escape(_pin_lbl)}" data-spot-cap="Cap Lv {ch["cap"]}">'
            f'<span class="toc-pin-dot">{ch["ch"]}</span>'
            f'<span class="toc-ttl">{html.escape(ch["title"])}</span>'
            f'{_toc_gb_html}'
            f'<span class="toc-cap">Cap {ch["cap"]}</span></a></li>'
        )
        _cl_lbl = 'E4' if ch['ch'] == 9 else f'G{ch["ch"]}'
        cap_ladder_items.append(
            f'<a class="cap-node" href="#{ch["id"]}" data-pin="{ch["ch"]}" style="--pin-c:{_pin_col}" '
            f'title="Ch. {ch["ch"]:02d} · {html.escape(ch["title"])} (Cap Lv {ch["cap"]})">'
            f'<span class="cap-stage">{_cl_lbl}</span>'
            f'<span class="cap-dot"></span>'
            f'<span class="cap-val">{ch["cap"]}</span>'
            f'</a>'
        )

        maps_html, attached_eids, tail_beats_html, post_maps_html = render_chapter_maps(ch['id'], ch_encs)
        globally_rendered_eids |= attached_eids
        rem_encs = [loc for loc in ch_encs if int(loc['enc_id']) not in mapped_eids]
        for loc in rem_encs:
            globally_rendered_eids.add(int(loc['enc_id']))
        enc_cards = ''.join(
            render_encounter_card(
                loc, uid_prefix=f'{ch["id"]}-', ch_id=ch['id'],
                bt_href=f'#bt-enc-{int(loc["enc_id"])}',
            )
            for loc in rem_encs
        )
        rem_enc_block = (
            f'<h4 class="sec-subhdr">🌿 Additional Sub-Areas &amp; Interiors Wild Encounters in Chapter {ch["ch"]} ({len(rem_encs)} Zones)</h4>'
            f'<div class="enc-grid">{enc_cards}</div>'
        ) if enc_cards else ''
        obj_lis = ''.join(
            f'<li><label class="trk-obj-lbl"><span>{html.escape(o)}</span> <input type="checkbox" class="trk-cb" data-trk="obj:{ch["id"]}:{oi}"></label></li>'
            for oi, o in enumerate(ch['objectives'])
        )
        pre_gym_html = ''.join(
            render_scripted_encounter_card(sc)
            for sc in SCRIPTED_ENCOUNTERS.get(ch['id'], [])
            if sc.get('placement') == 'pre_gym'
        )
        boss_blocks = []
        for sl in ch['boss_slugs']:
            if sl in rendered_boss_slugs:
                continue
            rendered_boss_slugs.add(sl)
            g_lead = render_gym_interior_card(sl)
            if g_lead:
                boss_blocks.append(g_lead)
            boss_blocks.append(render_boss_spread(sl))
        bosses = ''.join(boss_blocks)
        post_gym_html = render_post_gym_section(ch['id'], post_maps_html)
        # All real route, gym, story & interior trainers are now pinned on maps or placed directly
        # inside their landmark/event spreads (no catch-all "Additional Trainers" dumps!).
        story_tr_html = ''
        route_tr_html = ''

        # Build compact clickable Boss Target Preview chips for the Chapter Banner right side
        def _build_ch_boss_chips(slugs: list[str]) -> str:
            chips_b = []
            for sl in slugs[:4]:
                sp_b = boss_spec_by_slug.get(sl)
                if not sp_b:
                    continue
                port_b = boss_trainer_b64.get(sl)
                if port_b:
                    p_img = f'<img class="ch-boss-spr img-shimmer" src="{port_b}"{_dims_attr(port_b, (80, 80))} alt="{html.escape(sp_b["title"])}" loading="lazy" onload="this.classList.remove(\'img-shimmer\')">'
                else:
                    si_b = get_trainer_sprite_idx(sp_b['normal_tid'])
                    p_img = f'<img class="ch-boss-spr img-shimmer" data-trspr="{si_b}" src="{BLANK_GIF}" width="80" height="80" decoding="async" alt="{html.escape(sp_b["title"])}">' if si_b is not None else ''
                dos_b = MILESTONE_DOSSIERS.get(sl, {})
                stypes = dos_b.get('specialty', [])
                t_html = ''.join(type_badge_img(t, 't-img-xs') for t in stypes[:2])
                _rhs_b = sp_b['title'].split('—')[-1].strip() if '—' in sp_b['title'] else sp_b['title']
                _mp_b = re.search(r'\(([^)]+)\)\s*$', _rhs_b)
                short_nm = _mp_b.group(1).strip() if _mp_b else _rhs_b
                short_nm = re.sub(r'^(?:Team Plasma Boss|Scientist|Living Legend|Gym Leader|Champion)\s+', '', short_nm).strip()
                chips_b.append(
                    f'<a class="ch-boss-chip" href="#boss-{sl}" title="Jump to {html.escape(sp_b["title"])}">'
                    f'{p_img}<span class="ch-boss-meta"><b>{html.escape(short_nm)}</b>'
                    f'<span class="ch-boss-sub">{t_html}<span>Lv&nbsp;{sp_b["cap"]}</span></span></span>'
                    f'<span class="ch-boss-arr" aria-hidden="true">→</span></a>'
                )
            if len(slugs) > 4:
                chips_b.append(f'<a class="ch-boss-chip ch-boss-more" href="#boss-{slugs[4]}">+{len(slugs) - 4} more ↓</a>')
            return f'<div class="ch-banner-bosses" data-bcnt="{len(chips_b)}">{"".join(chips_b)}</div>' if chips_b else ''

        _has_marts = any((m.get('add_items') or m.get('replace_items')) for m in ch_marts)
        _mart_item_cnt = sum(len(m.get('add_items') or m.get('replace_items') or []) for m in ch_marts)
        _items_wide = len(ch_items) > 6
        _mart_wide = _has_marts and (bool(ch_items) or _mart_item_cnt > 10 or len(ch_marts) > 1)
        _obj_wide = (not ch_items and not _has_marts) or _items_wide or (not ch_items and _mart_wide)
        _mart_html = render_mart_box(ch_marts, wide=_mart_wide)
        _items_html = render_items_checklist(ch_items, wide=_items_wide)
        _obj_wcls = ' ch-bento-wide' if _obj_wide else ''
        _obj_ulcls = 'chk-list chk-list-2col' if _obj_wide else 'chk-list'
        _bento_cards = [
            f'<div class="sidebar-box obj-box{_obj_wcls}"><div class="sb-title">🧭 Chapter Objectives</div>'
            f'<ul class="{_obj_ulcls}">{obj_lis}</ul></div>'
        ]
        if _items_html:
            _bento_cards.append(_items_html)
        if _mart_html:
            _bento_cards.append(_mart_html)

        _ch_body_inner = (
            f'<p class="lead-prose" style="border-left-color:{ch["color"]}">{html.escape(ch["prose"])}</p>'
            f'<div class="ch-bento">{"".join(_bento_cards)}</div>'
            f'{maps_html}'
            f'{tail_beats_html}'
            f'{rem_enc_block}'
            f'{pre_gym_html}'
            f'{bosses}'
            f'{post_gym_html}'
            f'{story_tr_html}'
            f'{route_tr_html}'
        )
        _ch_kicker_badges = (
            '<span class="ch-kicker-badges">' + ''.join(gym_badge_art(b['slug'], 'gb-art gb-art-kicker', f'{b["name"]} — {b["gym"]}') for b in _ch_gbs) + '</span>'
            if _ch_gbs else ''
        )
        _is_lazy_ch = ch['id'] != 'ch-1'
        _ch_num_pad = f'{int(ch["ch"]):02d}'
        _ch_route_stops = _build_ch_route_stops(ch['id'])
        chapters_html.append(
            f'<section class="chapter{" lazy-sec" if _is_lazy_ch else ""}" id="{ch["id"]}"{_lazy_sec_style(ch["id"]) if _is_lazy_ch else ""}>'
            f'<div class="ch-banner" data-chapter-num="{_ch_num_pad}" data-route-stops="{html.escape(_ch_route_stops)}" style="background:linear-gradient(135deg,{ch["color"]} 0%,var(--hdr-fade) 100%)">'
            f'<div class="ch-banner-top">'
            f'<span class="ch-kicker">{_ch_kicker_badges}CHAPTER {ch["ch"]} · UNOVA · {html.escape(ch["badge"]).upper()}</span>'
            f'<span class="ch-cap-pill">Cap Lv&nbsp;{ch["cap"]}</span>'
            f'</div>'
            f'<div class="ch-banner-body">'
            f'<div class="ch-banner-main">'
            f'<h2>{html.escape(ch["title"])}</h2>'
            f'<div class="ch-sub">{html.escape(ch["subtitle"])}</div>'
            f'</div>'
            f'{_build_ch_boss_chips(ch["boss_slugs"])}'
            f'</div></div>'
            f'{f"<template class=sec-tpl>{_ch_body_inner}</template>" if _is_lazy_ch else _ch_body_inner}'
            f'</section>'
        )

    # ------------------------------------------------------------------
    # Dedicated Unova Backtracking & HM / Rod Sweep (Between Ch. 9 & Ch. 10!)
    # Re-displays every Ch. 1-9 map with HM-gated treasures + ALL deferred Surf & Super Rod encounters!
    # ------------------------------------------------------------------
    _bt_ch_set = {f'ch-{i}' for i in range(1, 10)}
    _bt_ch_label = {f'ch-{i}': f'Ch. {i}' for i in range(1, 10)}
    _bt_sweep1_cards: list[str] = []   # Maps with HM-gated treasures and/or Ch. 1-5 Surf+Rod waters (with interactive 3D map!)
    _bt_sweep2_cards: list[str] = []   # Ch. 6-9 water routes & non-map sub-areas (Super Rod fishing sweep!)
    _bt_covered_eids: set[int] = set()
    _bt_total_items = 0
    _bt_total_zones = 0

    def _loc_has_any(loc_d: dict, mset: set[str]) -> bool:
        if any(loc_d.get('methods', {}).get(m) for m in mset):
            return True
        for s_d in (loc_d.get('season_methods') or {}).values():
            if any(s_d.get(m) for m in mset):
                return True
        return False

    seen_bt_zids: set[int] = set()
    for mm in maps_manifest:
        mch = mm.get('ch', '')
        if mch not in _bt_ch_set:
            continue
        if mm.get('orig_zid') is not None:
            continue
        orig_zid = int(mm['zid'])
        if orig_zid in seen_bt_zids:
            continue
        ch_num = int(mch.split('-')[1])
        _bt_map_key = str(orig_zid)
        _bt_pins_src = mm.get('pins', [])
        if mm.get('var_pins'):
            for _vk, _vp in mm['var_pins'].items():
                if any(p.get('k') == 'later' for p in _vp):
                    _bt_map_key = str(_vk)
                    _bt_pins_src = _vp
                    break
        later_pins = [(p, i) for i, p in enumerate(_bt_pins_src) if p.get('k') == 'later']
        wp_pins = [(p, i) for i, p in enumerate(_bt_pins_src) if p.get('k') == 'warp']
        eid = int(mm.get('enc_id', -1))
        loc = enc_by_id.get(eid) if eid >= 0 else None
        def_mset = (_SURF_METHODS | _ROD_METHODS) if ch_num <= 5 else _ROD_METHODS
        has_def_enc = bool(loc and _loc_has_any(loc, def_mset))
        if not later_pins and not has_def_enc:
            continue
        seen_bt_zids.add(orig_zid)
        _bt_total_zones += 1
        _bt_total_items += len(later_pins)

        # Render deferred Water & Fishing Encounter Card (full 4-season, big 40px tiles!)
        bt_enc_html = ''
        if loc and has_def_enc:
            eid_first = eid not in _bt_covered_eids
            _bt_covered_eids.add(eid)
            bt_enc_html = render_encounter_card(
                loc,
                display_title=f'{mm["title"]} — {"Surf & Super Rod Waters" if ch_num <= 5 else "Super Rod Fishing Waters"}',
                uid_prefix=f'bt-z{orig_zid}-',
                methods_filter=def_mset,
                ch_id='',
                explicit_id=(f'bt-enc-{eid}' if eid_first else ''),
            )
        for ex_eid in MAP_EXTRA_ENCS.get(orig_zid, []):
            ex_loc = enc_by_id.get(ex_eid)
            if ex_loc and _loc_has_any(ex_loc, def_mset):
                ex_first = ex_eid not in _bt_covered_eids
                _bt_covered_eids.add(ex_eid)
                bt_enc_html += render_encounter_card(
                    ex_loc,
                    display_title=f'{ex_loc.get("name") or f"Zone enc_{ex_eid}"} — Deferred Waters',
                    uid_prefix=f'bt-ex{orig_zid}-{ex_eid}-',
                    methods_filter=def_mset,
                    ch_id='',
                    explicit_id=(f'bt-enc-{ex_eid}' if ex_first else ''),
                )

        if later_pins or ch_num <= 5:
            # Sweep 1: Full interactive 3D Map showing all now-reachable HM items + Surf/Rod waters!
            bt_pins_html = []
            bt_leaders_svg: list[str] = []
            for p, pi in later_pins + wp_pins:
                pk = p['k']
                lbl_c = _clean_pin_txt(p.get('l', ''))
                pc = html.escape(p.get('c', '') or ('🌊' if pk == 'later' else ''))
                px_v, py_v = float(p['x']), float(p['y'])
                ax_p = float(p.get('ax', px_v))
                ay_p = float(p.get('ay', py_v))
                pin_click = ''
                if pk == 'later':
                    pcls = 'atlas-pin ap-later'
                    inner = pc + f'<span class="ap-tag">{html.escape(lbl_c)}</span>'
                    px_s = round(max(3.0, min(97.0, px_v)), 2)
                    py_s = round(max(3.5, min(96.5, py_v)), 2)
                    _bt_it = p.get('it') or (p['its'][0][1] if p.get('its') and len(p['its']) and len(p['its'][0]) > 1 else '')
                    if _bt_it:
                        _bt_ik = norm_key(_bt_it)
                        referenced_items_norm.add(_bt_ik)
                        pin_click = f' data-item-link="{html.escape(_bt_ik)}" onclick="event.stopPropagation();hideAtlasTip();openItemModal({js_str_attr(_bt_ik)})"'
                else:
                    pcls = 'atlas-pin ap-warp'
                    inner = html.escape(lbl_c)
                    px_s = round(max(2.0, min(98.0, px_v)), 2)
                    py_s = round(max(3.0, min(97.0, py_v)), 2)
                    th_w = p.get('th') or (f'zone-{int(p["tz"])}' if p.get('tz') else '')
                    if th_w:
                        pin_click = f' onclick="event.stopPropagation();scrollToMapTarget({js_str_attr(th_w)})"'
                show_bt_ld = bool(p['ld']) if 'ld' in p else (((px_s - ax_p) ** 2 + (py_s - ay_p) ** 2) ** 0.5 >= 1.1)
                if show_bt_ld:
                    bt_leaders_svg.append(
                        f'<g class="al-seg al-{pk}" data-pi="{pi}">'
                        f'<line class="al-bg" x1="{ax_p}" y1="{ay_p}" x2="{px_s}" y2="{py_s}" vector-effect="non-scaling-stroke"/>'
                        f'<line class="al-fg" x1="{ax_p}" y1="{ay_p}" x2="{px_s}" y2="{py_s}" vector-effect="non-scaling-stroke"/>'
                        f'</g>'
                    )
                    bt_pins_html.append(f'<span class="al-dot-pin al-{pk}" data-pi="{pi}" style="left:{ax_p}%;top:{ay_p}%"></span>')
                bt_pins_html.append(
                    f'<div class="{pcls}" data-pi="{pi}" data-ax="{ax_p}" data-ay="{ay_p}" data-lk="{pk}" style="left:{px_s}%;top:{py_s}%" '
                    f'onmouseenter="showAtlasTip(event,pinTooltipHtml(((MAPS_META[\'{orig_zid}\'].vp && MAPS_META[\'{orig_zid}\'].vp[\'{_bt_map_key}\']) || MAPS_META[\'{orig_zid}\'].p)[{pi}]))" '
                    f'onmousemove="moveAtlasTip(event)" onmouseleave="hideAtlasTip()"{pin_click}>{inner}</div>'
                )
            bt_leaders_html = (
                f'<svg class="atlas-leaders" viewBox="0 0 100 100" preserveAspectRatio="none">{"".join(bt_leaders_svg)}</svg>'
            ) if bt_leaders_svg else ''
            bt_item_rows = []
            for p, pi in later_pins:
                pc = html.escape(p['c'])
                pl = html.escape(_clean_pin_txt(p['l']))
                hm_req = html.escape(p.get('hm', 'Surf'))
                it_nm = p.get('it') or ''
                ic_h = item_img_tag(it_nm) if it_nm else ''
                ik_h = f' data-item-link="{html.escape(norm_key(it_nm))}"' if it_nm else ''
                bt_item_rows.append(
                    f'<div class="ak-row bt-item-row" '
                    f'onmouseenter="hiZonePin({orig_zid},{pi},true)" onmouseleave="hiZonePin({orig_zid},{pi},false)">'
                    f'<span class="ak-code" style="background:#0f766e;color:#f0fdfa">{pc}</span>'
                    f'<span class="ak-txt{" clk-inline" if it_nm else ""}"{ik_h}>{ic_h}<b>{pl}</b> <span class="bt-hm-tag">{hm_req}</span></span>'
                    f'<input type="checkbox" class="trk-cb" data-trk="mp:{orig_zid}:{pi}" data-mp="{orig_zid}:{pi}" title="Mark {pl} as collected" onclick="event.stopPropagation()">'
                    f'</div>'
                )
            items_col = (
                f'<div class="ak-sec ak-sec-later"><div class="ak-hdr ak-hdr-later">🌊 Now-Reachable HM Pickups ({len(later_pins)})</div><div class="bt-items-list">{"".join(bt_item_rows)}</div></div>'
                if bt_item_rows else
                '<div class="ak-sec ak-sec-later"><div class="ak-hdr ak-hdr-later">🌊 Surf &amp; Super Rod Waters Unlocked</div>'
                '<div class="ak-empty">All on-foot items were already obtainable on your first visit. Surf and fish the waters below.</div></div>'
            )
            _bt_ar = mm['w'] / max(1, mm['h'])
            _bt_body_style = ''
            if _bt_ar >= 3.2:
                _bt_body_cls = 'rs-body rs-body-wide rs-body-pano'
            elif _bt_ar >= 1.70:
                _bt_body_cls = 'rs-body rs-body-wide'
            elif _bt_ar >= 1.15:
                _bt_body_cls = 'rs-body rs-body-land'
            else:
                _bt_body_cls = 'rs-body rs-body-port'
                _port_w = max(280, min(680, int(round(min(mm['w'], 580 * _bt_ar))) + 4))
                _bt_body_style = f' style="--port-w:{_port_w}px"'
            _bt_pano_hint = ''
            _bt_vp = (
                f'<div class="atlas-viewport" style="--mw:{mm["w"]}px;--mh:{mm["h"]}px;--mar:{mm["w"]/max(1,mm["h"]):.6f}" title="Click map to open zoomed full-screen viewer" onclick="if(!event.target.closest(\'.atlas-pin\')){{atlasActiveVar[\'{orig_zid}\']=\'{_bt_map_key}\';openAtlasZoomByZid({orig_zid},\'{mch}\',event);}}">'
                f'<img class="atlas-img img-shimmer" data-map="{_bt_map_key}" src="{_svg_placeholder(mm["w"], mm["h"])}" decoding="async" alt="{html.escape(mm["title"])}" width="{mm["w"]}" height="{mm["h"]}" style="aspect-ratio:{mm["w"]}/{mm["h"]}">'
                f'{bt_leaders_html}{"".join(bt_pins_html)}'
                f'</div>'
            )
            _bt_stage_inner = f'{_bt_pano_hint}<div class="pano-track">{_bt_vp}</div>' if _bt_ar >= 3.2 else _bt_vp
            _bt_sub = (
                'Spring / Summer (Flooded) · Surf & Super Rod Waters (switch to Autumn/Winter via SELECT to walk canals on foot)'
                if orig_zid == 495 else mm['subtitle']
            )
            _bt_sweep1_cards.append(
                f'<article class="route-spread bt-card" id="bt-z{orig_zid}" data-zid="{orig_zid}">'
                f'<div class="rs-hdr">'
                f'<div class="rs-hdr-left">'
                f'<span class="bt-ch-pill">{_bt_ch_label[mch]}</span>'
                f'<h4 class="rs-title">{html.escape(mm["title"])}</h4>'
                f'<a class="bt-orig-link" href="#zone-{orig_zid}">Ch. Map ↗</a>'
                f'</div>'
                f'</div>'
                f'<div class="{_bt_body_cls}"{_bt_body_style}>'
                f'<div class="atlas-stage-col">{_bt_stage_inner}</div>'
                f'<div class="atlas-key">{items_col}</div>'
                f'</div>'
                f'{f"<div class=rs-enc-wrap>{bt_enc_html}</div>" if bt_enc_html else ""}'
                f'</article>'
            )
        else:
            # Sweep 2 (Ch. 6-9 routes that already showed Surf on first visit — now adding Postgame Super Rod!)
            _bt_sweep2_cards.append(
                f'<div class="bt-rod-card" id="bt-z{orig_zid}">'
                f'<div class="bt-rod-top">'
                f'<span class="bt-ch-pill">{_bt_ch_label[mch]}</span>'
                f'<b>{html.escape(mm["title"])}</b>'
                f'<a class="bt-orig-link" href="#zone-{orig_zid}">View Full Map ↗</a>'
                f'</div>'
                f'{bt_enc_html}'
                f'</div>'
            )

    # Also capture ANY non-map Ch. 1-9 sub-area (Splits 0-8) that had deferred Surf or Super Rod pools!
    for loc in enc_all:
        sp_e = loc.get('split')
        eid = int(loc['enc_id'])
        if sp_e is None or sp_e > 8 or eid in _bt_covered_eids:
            continue
        def_mset = (_SURF_METHODS | _ROD_METHODS) if sp_e <= 4 else _ROD_METHODS
        if not _loc_has_any(loc, def_mset):
            continue
        _bt_covered_eids.add(eid)
        _bt_total_zones += 1
        card_h = render_encounter_card(
            loc,
            display_title=f'{loc.get("name") or f"Zone enc_{eid}"} — {"Surf & Super Rod" if sp_e <= 4 else "Super Rod"}',
            uid_prefix=f'bt-sub-{eid}-',
            methods_filter=def_mset,
            ch_id='',
            explicit_id=f'bt-enc-{eid}',
        )
        if card_h:
            _bt_sweep2_cards.append(card_h)

    toc_unova_rows.append(
        f'<li><a class="toc-ch-row toc-sweep-row" href="#unova-backtracking">'
        f'<span class="toc-pin-dot toc-sweep-dot">🧭</span>'
        f'<span class="toc-ttl">Unova Backtracking &amp; HM / Super Rod Sweep</span>'
        f'<span class="toc-cap">Fly + HMs</span></a></li>'
    )
    chapters_html.append(
        f'<section class="chapter bt-section lazy-sec" id="unova-backtracking"{_lazy_sec_style("unova-backtracking")}>'
        f'<div class="ch-banner" data-chapter-num="BT" data-route-stops="HM01 Cut|HM04 Strength|HM02 Fly|HM03 Surf|HM05 Waterfall|Super Rod" style="background:linear-gradient(135deg,#0369a1 0%,var(--hdr-fade) 100%)">'
        f'<div class="ch-kicker">VOLUME 1 · UNOVA COMPLETION SWEEP · RIGHT BEFORE POSTGAME</div>'
        f'<h2>🧭 Unova Backtracking &amp; HM / Super Rod Sweep</h2>'
        f'<div class="ch-sub">Fly Back Across Early Unova Once You Have <b>HM02 Fly</b>, <b>HM03 Surf</b>, <b>HM04 Strength</b>, <b>HM05 Waterfall</b> &amp; <b>Super Rod</b> · '
        f'{_bt_total_zones} Zones · {_bt_total_items} Deferred HM Treasures · All Early Water &amp; Fishing Pools</div>'
        f'</div>'
        f'<template class="sec-tpl">'
        f'<p class="lead-prose">Early Unova routes (such as Route 19, Aspertia City, Floccesy Ranch, Virbank, and Castelia Sewers) hold Mega Stones, TMs, Rare Candies, '
        f'and water or fishing encounters that require <b>HM03 Surf</b> (Ch. 6), <b>HM05 Waterfall</b> (Ch. 9), or the <b>Super Rod</b> (from Prof. Cedric Juniper in Nuvema Town after the Hall of Fame). '
        f'Use this checklist once you have those HMs to sweep earlier areas with Fly. Every checkbox stays synced with the chapter maps and Progress Tracker.</p>'
        f'<div class="bt-toolkit">'
        f'<span>✂ <b>HM01 Cut</b> (Ch. 2)</span>'
        f'<span>💪 <b>HM04 Strength</b> (Ch. 3)</span>'
        f'<span>🕊 <b>HM02 Fly</b> (Ch. 5)</span>'
        f'<span>🌊 <b>HM03 Surf</b> (Ch. 6)</span>'
        f'<span>💧 <b>HM05 Waterfall</b> (Ch. 9)</span>'
        f'<span>🎣 <b>Super Rod</b> (Nuvema Town · Start of Postgame)</span>'
        f'</div>'
        f'<h4 class="sec-subhdr">🗺 Part 1 — HM Treasures, Maps &amp; Early Surf/Rod Backtracking ({len(_bt_sweep1_cards)} Key Unova Locations)</h4>'
        f'<div class="bt-stack">{"".join(_bt_sweep1_cards)}</div>'
        f'<h4 class="sec-subhdr">🎣 Part 2 — Super Rod &amp; Sub-Area Water Sweep ({len(_bt_sweep2_cards)} Zones)</h4>'
        f'<div class="bt-rod-grid">{"".join(_bt_sweep2_cards)}</div>'
        f'</template>'
        f'</section>'
    )

    # Postgame & Johto Chapters (10-13) — include both split==9 AND split is None so zero of 219 encounters are ever dropped!
    s9_encs = [loc for loc in enc_all if loc.get('split') in (9, None)]
    s9_items = [it for it in items_all if (it.get('split') if it.get('split') is not None else 9) >= 9]
    s9_unova_story = [t for t in extra_unova_story if max(p['level'] for p in t['pokemon']) >= 63]

    for ch in POSTGAME_CHAPTERS:
        ch_encs = [loc for loc in s9_encs if ch['enc_filter'](int(loc['enc_id']))]
        ch_route_tr = [t for t in tr_routes if ch['route_filter'](t)]
        _cur_ch_ctx['id'] = ch['id']
        _cur_ch_ctx['lbl'] = f'Ch. {ch["ch"]}'
        if ch['ch'] == 10:
            ch_route_tr = s9_unova_story + ch_route_tr

        if ch['ch'] == 10:
            _pin_col10 = next((c for n, _, _, _, _, c, _ in UNOVA_MAP_PINS if n == 10), ch['color'])
            toc_unova_rows.append(
                f'<li><a class="toc-ch-row" href="#{ch["id"]}" data-pin="10" style="--pin-c:{_pin_col10}" '
                f'data-spot-num="10" data-spot-ttl="Ch. 10 · {html.escape(ch["title"])}" '
                f'data-spot-sub="East Unova Postgame · League R2 &amp; Legendaries" data-spot-cap="Lv {ch["cap"]}">'
                f'<span class="toc-pin-dot">10</span>'
                f'<span class="toc-ttl">{html.escape(ch["title"])}</span>'
                f'<span class="toc-cap">Lv {ch["cap"]}</span></a></li>'
            )
        else:
            _pg_gbs = GYM_BADGES_BY_CH.get(ch['id'], [])
            _toc_jgb = (
                '<span class="toc-gb-wrap">' + ''.join(gym_badge_art(b['slug'], 'gb-art gb-art-toc', f'{b["name"]} ({b["gym"]})') for b in _pg_gbs) + '</span>'
                if _pg_gbs else ''
            )
            _toc_short_title = ch.get('toc_title', ch['title'])
            _toc_cap = ch.get('toc_cap', ch['cap'])
            toc_johto_rows.append(
                f'<a class="toc-mini-row" href="#{ch["id"]}">'
                f'<span class="toc-mini-badge" style="--mb-c:{ch["color"]}">Ch. {ch["ch"]}</span>'
                f'<span class="toc-mini-ttl">{html.escape(_toc_short_title)}</span>'
                f'{_toc_jgb}'
                f'<span class="toc-cap">Lv {_toc_cap}</span></a>'
            )
        maps_html, attached_eids, tail_beats_html, post_maps_html = render_chapter_maps(ch['id'], ch_encs)
        globally_rendered_eids |= attached_eids
        rem_encs = [loc for loc in ch_encs if int(loc['enc_id']) not in mapped_eids and int(loc['enc_id']) not in globally_rendered_eids]
        for loc in rem_encs:
            globally_rendered_eids.add(int(loc['enc_id']))
        enc_cards = ''.join(
            render_encounter_card(
                loc, uid_prefix=f'{ch["id"]}-', ch_id=ch['id'],
                bt_href=f'#bt-enc-{int(loc["enc_id"])}',
            )
            for loc in rem_encs
        )
        rem_enc_block = (
            f'<h4 class="sec-subhdr">🌿 Additional Sub-Areas, Caves &amp; Chambers Wild Encounters ({len(rem_encs)} Zones)</h4>'
            f'<div class="enc-grid">{enc_cards}</div>'
        ) if enc_cards else ''
        pre_gym_html = ''.join(
            render_scripted_encounter_card(sc)
            for sc in SCRIPTED_ENCOUNTERS.get(ch['id'], [])
            if sc.get('placement') == 'pre_gym'
        )
        boss_blocks = []
        for sl in ch['boss_slugs']:
            if sl in rendered_boss_slugs:
                continue
            rendered_boss_slugs.add(sl)
            g_lead = render_gym_interior_card(sl)
            if g_lead:
                boss_blocks.append(g_lead)
            boss_blocks.append(render_boss_spread(sl))
        bosses = ''.join(boss_blocks)
        post_gym_html = render_post_gym_section(ch['id'], post_maps_html)
        extra_items = render_items_checklist(s9_items) if ch['ch'] == 10 else ''
        rematch_html = ''
        if ch.get('rematch_ids'):
            r_blocks = []
            for rid in ch['rematch_ids']:
                rtr = tr_by_id.get(rid) or get_live_trainer(rid)
                if rtr:
                    rendered_trainer_ids.add(int(rid))
                    is_ch_r2 = rid in {777, 778, 779, 780, 781}
                    mlbl = 'Challenge Mode R2' if is_ch_r2 else 'Normal Mode R2'
                    mcol = '#dc2626' if is_ch_r2 else '#0f766e'
                    dcls = 'diff-challenge' if is_ch_r2 else 'diff-normal'
                    r_lbl = f"Postgame Rematch — {rtr['name']} ({mlbl})"
                    _register_trainer_meta(
                        int(rid), name=f"{rtr['name']} ({mlbl})", role='League Round 2 Rematch',
                        loc='Pokémon League (Unova R2)', anchor='ch-10-rematches', prio=3
                    )
                    r_blocks.append(f'<div class="diff-pane {dcls}">{render_team_grid(rtr, r_lbl, mcol, tr_spr_idx=get_trainer_sprite_idx(int(rid)), show_tr_cb=True)}</div>')
            rematch_html = f'<h4 class="sec-subhdr" id="ch-10-rematches">🏆 Unova League Round 2 Rematches</h4><div class="boss-spread" data-gym-accent="champion">{"".join(r_blocks)}</div>'
        # Real interior trainers are attached directly to their parent city/dungeon maps via MAP_INTERIOR_TRAINERS.
        route_tr_html = ''

        # Build Chapter 10's dedicated Story-Ordered Postgame Return Sweep Atlas (15 revisit maps, 0 KB extra images!)
        pg_return_atlas_html = ''
        if ch['ch'] == 10 and pg_return_maps_ordered:
            pg_jump_bits: list[str] = []
            pg_cards_html: list[str] = []
            _last_wave = ''
            for _pmm in pg_return_maps_ordered:
                _pzid = int(_pmm['zid'])
                _img_z = int(_pmm['img_zid'])
                _orig_z = int(_pmm['orig_zid'])
                _wave = _pmm.get('pg_wave', '')
                if _wave and _wave != _last_wave:
                    _last_wave = _wave
                    pg_cards_html.append(f'<div class="pg-wave-hdr">✨ {html.escape(_wave)}</div>')
                _ppins = _pmm.get('pins', [])
                _n_sp = sum(1 for p in _ppins if p['k'] in ('static', 'gift'))
                _n_it = sum(1 for p in _ppins if p['k'] == 'item')
                _n_ev = sum(1 for p in _ppins if p['k'] == 'event')
                _pchips = []
                if _n_sp: _pchips.append(f'<span class="mt-c mt-st">★{_n_sp}</span>')
                if _n_it: _pchips.append(f'<span class="mt-c mt-it">●{_n_it}</span>')
                if _n_ev: _pchips.append(f'<span class="mt-c mt-ev">⚡{_n_ev}</span>')
                _pchips_s = ''.join(_pchips)
                pg_jump_bits.append(f'<a class="atlas-jump" href="#zone-{_pzid}">{html.escape(_pmm["title"])}{_pchips_s}</a>')

                _p_els: list[str] = []
                _p_lds: list[str] = []
                _k_rows: list[str] = []
                for _pi, p in enumerate(_ppins):
                    pk = p['k']
                    lbl_c = _clean_pin_txt(p.get('l', ''))
                    code_c = p.get('c', '')
                    px_s, py_s = float(p['x']), float(p['y'])
                    pin_click = ''
                    if pk == 'warp':
                        pcls, inner = 'atlas-pin ap-warp', html.escape(lbl_c)
                        px_s = round(max(2.0, min(98.0, px_s)), 2)
                        py_s = round(max(3.0, min(97.0, py_s)), 2)
                    else:
                        tag = f'<span class="ap-tag">{html.escape(lbl_c)}</span>'
                        px_s = round(max(3.0, min(97.0, px_s)), 2)
                        py_s = round(max(3.5, min(96.5, py_s)), 2)
                        if pk in ('static', 'gift'):
                            pcls, inner, bbg, bfg = 'atlas-pin ap-special', html.escape(code_c or '★') + tag, '#db2777', '#fff'
                        elif pk == 'event':
                            pcls, inner, bbg, bfg = 'atlas-pin ap-event', html.escape(code_c or 'E') + tag, '#f59e0b', '#0f172a'
                            if p.get('ea'):
                                pin_click = f' onclick="event.stopPropagation();scrollToMapTarget({js_str_attr(p["ea"])})"'
                        else:
                            pcls, inner, bbg, bfg = 'atlas-pin ap-item', html.escape(code_c or '●') + tag, '#fef08a', '#0f172a'
                        if pk == 'event':
                            ev_ea = str(p.get('ea', '')).strip()
                            ev_oc = f' onclick="event.preventDefault();scrollToMapTarget({js_str_attr(ev_ea)})"' if ev_ea else ''
                            ev_cls = 'ak-row ak-jump' if ev_ea else 'ak-row'
                            ev_t = f'<a class="ak-link" href="#{html.escape(ev_ea)}"><b>{html.escape(lbl_c)}</b></a>' if ev_ea else f'<b>{html.escape(lbl_c)}</b>'
                            sub_s = html.escape(_clean_pin_txt(p.get('s', '')))
                            ev_tk, ev_tg = _event_anchor_trk(ev_ea)
                            ev_grp = f' data-trk-group="{html.escape(ev_tg)}"' if ev_tg else ''
                            ev_cb = (
                                f'<input type="checkbox" class="trk-cb" data-trk="{html.escape(ev_tk)}"{ev_grp} '
                                f'data-mp="{_pzid}:{_pi}" title="Mark as obtained / completed" onclick="event.stopPropagation()">'
                            ) if ev_tk else ''
                            _k_rows.append(
                                f'<div class="{ev_cls}" onmouseenter="hiZonePin({_pzid},{_pi},true)" onmouseleave="hiZonePin({_pzid},{_pi},false)"{ev_oc}>'
                                f'<span class="ak-code" style="background:{bbg};color:{bfg}">{html.escape(code_c)}</span>'
                                f'<div>{ev_t}<span class="ak-sub">{sub_s}</span></div>{ev_cb}</div>'
                            )
                        else:
                            it_nm = p.get('it') or (p['its'][0][1] if p.get('its') and len(p['its']) and len(p['its'][0]) > 1 else '')
                            ic_h = item_img_tag(it_nm, 'ak-ic') if it_nm else ''
                            _pg_ik = norm_key(it_nm) if it_nm else ''
                            if _pg_ik:
                                referenced_items_norm.add(_pg_ik)
                                pin_click = f' data-item-link="{html.escape(_pg_ik)}" onclick="event.stopPropagation();hideAtlasTip();openItemModal({js_str_attr(_pg_ik)})"'
                            ik_attr = f' data-item-link="{html.escape(_pg_ik)}"' if _pg_ik else ''
                            sub_s = html.escape(_clean_pin_txt(p.get('s', '')))
                            _k_rows.append(
                                f'<div class="ak-row" onmouseenter="hiZonePin({_pzid},{_pi},true)" onmouseleave="hiZonePin({_pzid},{_pi},false)"{ik_attr}>'
                                f'<span class="ak-code" style="background:{bbg};color:{bfg}">{html.escape(code_c)}</span>'
                                f'{ic_h}<div><b>{html.escape(lbl_c)}</b><span class="ak-sub">{sub_s}</span></div>'
                                f'<input type="checkbox" class="trk-cb" data-trk="mp:{_pzid}:{_pi}" data-mp="{_pzid}:{_pi}" title="Mark completed" onclick="event.stopPropagation()">'
                                f'</div>'
                            )
                    ax_p = float(p.get('ax', px_s))
                    ay_p = float(p.get('ay', py_s))
                    show_ld = bool(p['ld']) if 'ld' in p else (((px_s - ax_p) ** 2 + (py_s - ay_p) ** 2) ** 0.5 >= 1.1)
                    lk = 'special' if pk in ('static', 'gift') else pk
                    if show_ld:
                        _p_lds.append(
                            f'<g class="al-seg al-{lk}" data-pi="{_pi}">'
                            f'<line class="al-bg" x1="{ax_p}" y1="{ay_p}" x2="{px_s}" y2="{py_s}" vector-effect="non-scaling-stroke"/>'
                            f'<line class="al-fg" x1="{ax_p}" y1="{ay_p}" x2="{px_s}" y2="{py_s}" vector-effect="non-scaling-stroke"/>'
                            f'</g>'
                        )
                        _p_els.append(f'<span class="al-dot-pin al-{lk}" data-pi="{_pi}" style="left:{ax_p}%;top:{ay_p}%"></span>')
                    _p_els.append(
                        f'<div class="{pcls}" data-pi="{_pi}" data-ax="{ax_p}" data-ay="{ay_p}" data-lk="{lk}" style="left:{px_s}%;top:{py_s}%" '
                        f'onmouseenter="showAtlasTip(event,pinTooltipHtml(getActiveMapPins(\'{_pzid}\')[{_pi}]))" '
                        f'onmousemove="moveAtlasTip(event)" onmouseleave="hideAtlasTip()"{pin_click}>{inner}</div>'
                    )
                _p_lds_html = f'<svg class="atlas-leaders" viewBox="0 0 100 100" preserveAspectRatio="none">{"".join(_p_lds)}</svg>' if _p_lds else ''
                _par = _pmm['w'] / max(1, _pmm['h'])
                _pb_style = ''
                if _par >= 3.2:
                    _pb_cls = 'rs-body rs-body-wide rs-body-pano'
                elif _par >= 1.70:
                    _pb_cls = 'rs-body rs-body-wide'
                elif _par >= 1.15:
                    _pb_cls = 'rs-body rs-body-land'
                else:
                    _pb_cls = 'rs-body rs-body-port'
                    _pw = max(230, min(680, int(round(min(_pmm['w'], 620 * _par))) + 4))
                    _pb_style = f' style="--port-w:{_pw}px"'
                _key_box = (
                    f'<div class="ak-sec"><div class="ak-hdr">✨ Newly Unlocked in Postgame ({len(_k_rows)})</div>'
                    f'<div class="ak-rows">{"".join(_k_rows)}</div></div>'
                ) if _k_rows else (
                    '<div class="ak-empty">Click any amber <b>E#</b> pin on this map to jump directly to its woven Postgame showdown in Chapter 10.</div>'
                )
                pg_cards_html.append(
                    f'<article class="route-spread" id="zone-{_pzid}" data-zid="{_pzid}">'
                    f'<div class="rs-hdr"><div class="rs-hdr-left">'
                    f'<h4 class="rs-title">{html.escape(_pmm["title"])} — Postgame</h4>'
                    f'<span class="rs-chips">{_pchips_s}</span>'
                    f'</div></div>'
                    f'<div class="{_pb_cls}"{_pb_style}>'
                    f'<div class="atlas-stage-col">'
                    f'<div class="atlas-viewport" style="--mw:{_pmm["w"]}px;--mh:{_pmm["h"]}px;--mar:{_pmm["w"]/max(1,_pmm["h"]):.6f}" title="Click map to open zoomed full-screen viewer" onclick="if(!event.target.closest(\'.atlas-pin\'))openAtlasZoomByZid({_pzid},\'ch-10-pg\',event)">'
                    f'<img class="atlas-img img-shimmer" data-map="{_img_z}" src="{_svg_placeholder(_pmm["w"], _pmm["h"])}" decoding="async" alt="{html.escape(_pmm["title"])}" width="{_pmm["w"]}" height="{_pmm["h"]}" style="aspect-ratio:{_pmm["w"]}/{_pmm["h"]}">'
                    f'{_p_lds_html}{"".join(_p_els)}'
                    f'</div></div>'
                    f'<div class="atlas-key">{_key_box}</div>'
                    f'</div></article>'
                )
            pg_return_atlas_html = (
                f'<div class="atlas-box pg-return-box" id="atlas-ch-10-pg" data-ch="ch-10-pg">'
                f'<div class="atlas-jumpbar"><span class="aj-lbl">Jump to Return Map:</span>{"".join(pg_jump_bits)}</div>'
                f'<div class="atlas-stack">{"".join(pg_cards_html)}</div>'
                f'</div>'
            )

        _pg_gbs_b = GYM_BADGES_BY_CH.get(ch['id'], [])
        _pg_kicker_badges = (
            '<span class="ch-kicker-badges">' + ''.join(gym_badge_art(b['slug'], 'gb-art gb-art-kicker', f'{b["name"]} — {b["gym"]}') for b in _pg_gbs_b) + '</span>'
            if _pg_gbs_b else ''
        )
        _pg_num_pad = f'{int(ch["ch"]):02d}'
        _pg_route_stops = _build_ch_route_stops(ch['id'])
        chapters_html.append(
            f'<section class="chapter lazy-sec" id="{ch["id"]}"{_lazy_sec_style(ch["id"])}>'
            f'<div class="ch-banner" data-chapter-num="{_pg_num_pad}" data-route-stops="{html.escape(_pg_route_stops)}" style="background:linear-gradient(135deg,{ch["color"]} 0%,var(--hdr-fade) 100%)">'
            f'<div class="ch-banner-top">'
            f'<span class="ch-kicker">{_pg_kicker_badges}CHAPTER {ch["ch"]} · {"UNOVA POSTGAME" if ch["ch"] == 10 else "JOHTO"} · {html.escape(ch["badge"]).upper()}</span>'
            f'<span class="ch-cap-pill">Lv&nbsp;{ch["cap"]}</span>'
            f'</div>'
            f'<div class="ch-banner-body">'
            f'<div class="ch-banner-main">'
            f'<h2>{html.escape(ch["title"])}</h2>'
            f'<div class="ch-sub">{html.escape(ch["subtitle"])}</div>'
            f'</div>'
            f'{_build_ch_boss_chips(ch["boss_slugs"])}'
            f'</div></div>'
            f'<template class="sec-tpl">'
            f'<p class="lead-prose" style="border-left-color:{ch["color"]}">{html.escape(ch["prose"])}</p>'
            f'{extra_items}'
            f'{maps_html}'
            f'{pg_return_atlas_html}'
            f'{tail_beats_html}'
            f'{rem_enc_block}'
            f'{rematch_html}'
            f'{pre_gym_html}'
            f'{bosses if bosses else ""}'
            f'{post_gym_html}'
            f'{route_tr_html}'
            f'</template>'
            f'</section>'
        )

    # ------------------------------------------------------------------
    # Appendices A-E
    # ------------------------------------------------------------------
    print('[5/6] Building Appendices A-I (TM01-TM199, 20 Grottos, Complete PokéMarts, All Moves, Legendaries, Trades, Key Items, Secrets)...')

    # Interactive 18x18 Type Chart (Genuine in-game Type icons on BOTH rows AND columns, tight crisp cells!)
    tc_hdr = ''.join(f'<th class="tc-col" data-ti="{i}">{type_badge_img(t, "t-img-tc")}</th>' for i, t in enumerate(TYPE_ORDER))
    tc_rows = []
    for ai, at in enumerate(TYPE_ORDER):
        cells = []
        for di, dt in enumerate(TYPE_ORDER):
            val = _TYPE_EFF_MAP.get(at, {}).get(dt, 1.0)
            if val == 2:
                cls, txt = 'tc-2x', '2×'
            elif val == 0.5:
                cls, txt = 'tc-half', '½'
            elif val == 0:
                cls, txt = 'tc-0x', '0'
            else:
                cls, txt = 'tc-1x', '·'
            cells.append(f'<td class="{cls}" data-a="{ai}" data-d="{di}">{txt}</td>')
        tc_rows.append(f'<tr><th class="tc-row" data-ti="{ai}">{type_badge_img(at, "t-img-tc")}</th>{"".join(cells)}</tr>')
    type_chart_html = (
        f'<div class="tc-wrap"><table class="tc-tbl" id="type-chart">'
        f'<thead><tr><th class="tc-corner">ATK↓<br>DEF→</th>{tc_hdr}</tr></thead>'
        f'<tbody>{"".join(tc_rows)}</tbody></table></div>'
    )

    # Appendix A: Complete TM01-TM125 Directory
    tm_rows_html = []
    for t in tm_entries:
        cat_lbl, cat_col = CAT_SHORT[t['cat']]
        ic = item_img_tag(t['item'])
        bp_s = _fmt_move_bp(t['bp'], t['move'], t['cat'])
        acc_s = f'{t["acc"]}%' if 1 <= t['acc'] <= 100 else '—'
        pr_s = f'₽{t["price"]:,}' if t['price'] > 0 else 'Free'
        tm_ik = norm_key(t['item'])
        referenced_items_norm.add(tm_ik)
        tm_rows_html.append(
            f'<tr data-q="{html.escape((t["item"] + " " + t["move"] + " " + t["type"] + " " + t["src"]).lower())}">'
            f'<td style="text-align:center;width:30px"><input type="checkbox" class="trk-cb" data-trk="tm:{t["num"]}" title="Mark TM{t["num"]:02d} as obtained"></td>'
            f'<td class="clk-inline nw" data-item-link="{html.escape(tm_ik)}">{ic}<b>TM{t["num"]:02d}</b></td>'
            f'<td class="clk-inline nw" data-move-link="{t["mid"]}"><b>{html.escape(t["move"])}</b></td>'
            f'<td class="nw">{type_badge_img(t["type"])}</td>'
            f'<td class="nw">{cat_logo_img(t["cat"])}</td>'
            f'<td class="nw">{bp_s}</td><td class="nw">{acc_s}</td><td class="nw">{t["pp"]}</td>'
            f'<td class="pr-new">{pr_s}</td>'
            f'<td class="tm-src">{html.escape(t["src"])}</td>'
            f'</tr>'
        )

    # Appendix B: All 20 Hidden Grottos (visual sprite cards + HA labels + clean 2-col loot trays!)
    _GR_TIER_NUMS = ['5', '15', '20']
    grotto_cards = []
    for g in grottos_all:
        gid = g['grotto_id']
        gname = g['name']
        lvs = []
        mon_agg: dict[tuple[str, int], dict] = {}
        for ti, tier in enumerate(g['pokemon_tiers']):
            rt = _GR_TIER_NUMS[ti] if ti < len(_GR_TIER_NUMS) else '5'
            seen_t = set()
            for e in tier:
                lvs.extend([e['min_level'], e['max_level']])
                sp_g = e['species']
                fm_g = int(e.get('form', 0))
                mk = (sp_g, fm_g)
                if mk in seen_t:
                    continue
                seen_t.add(mk)
                rec = mon_agg.setdefault(mk, {'rates': [], 'mn': 999, 'mx': 0})
                rec['rates'].append(rt)
                rec['mn'] = min(rec['mn'], int(e['min_level']))
                rec['mx'] = max(rec['mx'], int(e['max_level']))
        mon_tiles = []
        for (sp_g, fm_g), rec in mon_agg.items():
            gpidx = _safe_pidx(sp_g, fm_g)
            ha_nm = ''
            if 0 < gpidx < len(n016_rx.files):
                pr_g = read_personal(bytes(n016_rx.files[gpidx]))
                ha_id = pr_g.get('ability_hidden') or pr_g.get('ability1') or 0
                if 0 < ha_id < len(lut.ability_names):
                    ha_nm = lut.ability_names[ha_id]
            disp_g = _mon_disp_name(sp_g, fm_g)
            spr_g = mon_img_tag(sp_g, fm_g, '', 'gr-mon-spr', disp_g)
            rate_s = f'{rec["rates"][0]}%' if len(rec['rates']) == 1 else f'{"/".join(rec["rates"])}%'
            tier_cls = 'gr-rate-rare' if rec['rates'] == ['5'] else ('gr-rate-mid' if rec['rates'] == ['15'] else 'gr-rate-com')
            ha_html = f'<span class="gr-mon-ha">HA: {html.escape(ha_nm)}</span>' if ha_nm else ''
            mon_tiles.append(
                f'<div class="gr-mon clk-link" data-dex="{gpidx}">'
                f'<span class="gr-rate {tier_cls}">{rate_s}</span>'
                f'{spr_g}'
                f'<b class="gr-mon-nm">{html.escape(disp_g)}</b>'
                f'{ha_html}'
                f'</div>'
            )
        # Clean non-redundant location subtitle
        if 'Starter Bonus' in gname:
            loc_clean = 'Starter Bonus Grotto'
        else:
            loc_clean = re.sub(r'\s*Grotto$', '', gname).strip()
        vis_list = list(dict.fromkeys(g['visible_items']))
        hid_list = list(dict.fromkeys(g['hidden_items']))
        vis_tags = ''.join(f'<span class="gr-it clk-link" data-item-link="{html.escape(norm_key(it))}">{item_img_tag(it)}{html.escape(it)}</span>' for it in vis_list)
        hid_tags = ''.join(f'<span class="gr-it clk-link" data-item-link="{html.escape(norm_key(it))}">{item_img_tag(it)}{html.escape(it)}</span>' for it in hid_list)
        for it in vis_list + hid_list:
            referenced_items_norm.add(norm_key(it))
        grotto_cards.append(
            f'<div class="grotto-card" id="grotto-{gid}">'
            f'<div class="gr-hdr">'
            f'<div class="gr-hdr-l">'
            f'<span class="gr-badge">🌿 #{gid}</span>'
            f'<span class="gr-loc" title="{html.escape(gname)}">{html.escape(loc_clean)}</span>'
            f'</div>'
            f'<div class="gr-hdr-r">'
            f'<span class="gr-lv">Lv {min(lvs)}–{max(lvs)}</span>'
            f'<label class="trk-pill-lbl trk-pill-sm trk-cb-only" onclick="event.stopPropagation()" title="Mark Hidden Grotto found" aria-label="Mark Hidden Grotto found"><input type="checkbox" class="trk-cb" data-trk="gr:{gid}"></label>'
            f'</div>'
            f'</div>'
            f'<div class="gr-body">'
            f'<div class="gr-mons">{"".join(mon_tiles)}</div>'
            f'<div class="gr-loot-grid">'
            f'<div class="gr-loot-box"><div class="gr-loot-lbl">🔴 Visible Loot ({len(vis_list)})</div><div class="gr-it-wrap">{vis_tags}</div></div>'
            f'<div class="gr-loot-box"><div class="gr-loot-lbl">✦ Hidden Loot ({len(hid_list)})</div><div class="gr-it-wrap">{hid_tags}</div></div>'
            f'</div>'
            f'</div>'
            f'</div>'
        )

    # Appendix C: Complete PokéMart & Shop Directory (ALL active Unova & Johto marts live from a/2/8/2 + a/0/2/4)
    _MART_CAT_BADGE = {
        'tiers':       ('#fef3c7', '#92400e'),
        'unova_towns': ('#dbeafe', '#1d4ed8'),
        'unova_hubs':  ('#dcfce7', '#166534'),
        'johto':       ('#ede9fe', '#6d28d9'),
    }
    # Where each shop counter lives on the map: (town/zone title, interior title or None). Tier rows span every
    # Pokémon Center, so they stay unlinked; towns whose Center has no rendered interior open the town map instead.
    _MART_MAP_LOC: dict[str, tuple[str, str | None]] = {
        'Aspertia City Mart': ('Aspertia City', None),
        'Floccesy Town Mart': ('Floccesy Town', None),
        'Virbank City Mart': ('Virbank City', None),
        'Castelia City Mart': ('Castelia City', None),
        'Nimbasa City Mart': ('Nimbasa City', None),
        'Driftveil City Mart': ('Driftveil City', None),
        'Mistralton City Mart': ('Mistralton City', None),
        'Lentimas Town Mart': ('Lentimas Town', None),
        'Undella Town Mart': ('Undella Town', None),
        'Lacunosa Town Mart': ('Lacunosa Town', None),
        'Opelucid City Mart': ('Opelucid City', None),
        'Humilau City Mart': ('Humilau City', None),
        'Victory Road Mart': ('Route 23 — North Highland Plateau', None),
        'Pokémon League Mart': ('Pokémon League', None),
        'Accumula Town Mart': ('Accumula Town', None),
        'Striaton City Mart': ('Striaton City', 'Pokémon Center'),
        'Nacrene City Mart': ('Nacrene City', None),
        'Icirrus City Mart': ('Icirrus City', None),
        'Driftveil — Herb Shop': ('Driftveil City', None),
        'Driftveil — Incense & Gear': ('Driftveil City', None),
        'Driftveil — Evo Items': ('Driftveil City', None),
        'Driftveil — Kalos Megas': ('Driftveil City', None),
        'Driftveil — Memories': ('Driftveil City', None),
        'PWT — Caps & Mints': ('PWT', None),
        'PWT — EV Doctor': ('PWT', None),
        'PWT — Battle Gear': ('PWT', None),
        'Mall Nine 1F — Medicine': ('Shopping Mall Nine', 'Shopping Mall'),
        'Mall Nine 1F — Poké Balls': ('Shopping Mall Nine', 'Shopping Mall'),
        'Mall Nine 2F — Battle Gear': ('Shopping Mall Nine', 'Shopping Mall'),
        'Mall Nine 2F — Vitamins': ('Shopping Mall Nine', 'Shopping Mall'),
        'Mall Nine 3F — Expanded TMs': ('Shopping Mall Nine', 'Shopping Mall'),
        'Mall Nine 3F — Mega Stones': ('Shopping Mall Nine', 'Shopping Mall'),
        'Mall Nine 3F — G-Max Stones': ('Shopping Mall Nine', 'Shopping Mall'),
        'Goldenrod 2F — Medicine': ('Goldenrod City', 'Goldenrod Dept. Store (2F)'),
        'Goldenrod 2F — Poké Balls': ('Goldenrod City', 'Goldenrod Dept. Store (2F)'),
        'Goldenrod 3F — Battle Gear': ('Goldenrod City', 'Goldenrod Dept. Store (3F)'),
        'Goldenrod 4F — Vitamins': ('Goldenrod City', 'Goldenrod Dept. Store (4F)'),
        'Goldenrod 5F — TMs': ('Goldenrod City', 'Goldenrod Dept. Store (5F)'),
        'Goldenrod 5F — Evo Items': ('Goldenrod City', 'Goldenrod Dept. Store (5F)'),
        'Goldenrod — Herb Shop': ('Goldenrod City', None),
        'Cherrygrove City Mart': ('Cherrygrove City', None),
        'Violet City Mart': ('Violet City', None),
        'Azalea Town Mart': ('Azalea Town', None),
        'Ecruteak City Mart': ('Ecruteak City', None),
        'Olivine City Mart': ('Olivine City', None),
        'Mahogany Souvenir Shop': ('Mahogany Town', None),
        'Blackthorn City Mart': ('Blackthorn City', None),
        'Safari Zone Gate Mart': ('Safari Zone Gate', None),
        'Indigo Plateau Mart': ('Indigo Plateau', 'Indigo Plateau (Lobby)'),
    }
    _mart_zone_by_title: dict[str, int] = {}
    for _mm_z in maps_manifest:
        _mart_zone_by_title.setdefault(_mm_z['title'], int(_mm_z['zid']))
    _mart_int_by_key: dict[tuple[int, str], int] = {}
    for _im_z in interior_manifest:
        _mart_int_by_key.setdefault((int(_im_z.get('parent_zid', 0)), _im_z['title']), int(_im_z['zid']))

    def _mart_map_btn(mart_title: str) -> str:
        loc = _MART_MAP_LOC.get(mart_title)
        if not loc:
            return ''
        town, interior = loc
        zid = _mart_zone_by_title.get(town)
        int_zid = _mart_int_by_key.get((zid, interior)) if (zid is not None and interior) else None
        if int_zid is not None:
            onclick = f'openInteriorMap({int_zid})'
            tip = f'Open the {interior} map ({town})'
        elif zid is not None:
            onclick = f"openAtlasZoomByZid({zid},'')"
            tip = f'Open the {town} map'
        elif town in _strat_zone_by_nm:
            # No atlas image for this town (e.g. Castelia's hand-built master map) — jump to its Walkthrough spread
            return (
                f'<button type="button" class="mart-dir-map" data-guide-jump="zone-{_strat_zone_by_nm[town]}" '
                f'title="{html.escape(f"Jump to {town} in the Walkthrough")}" aria-label="{html.escape(f"Jump to {town} in the Walkthrough")}">'
                f'<svg class="ui-ic" aria-hidden="true"><use href="#ic-map"/></svg><span>Map</span></button>'
            )
        else:
            raise AssertionError(f'Appendix C mart {mart_title!r} points at unknown map zone {town!r}')
        return (
            f'<button type="button" class="mart-dir-map" onclick="event.stopPropagation();{onclick}" '
            f'title="{html.escape(tip)}" aria-label="{html.escape(tip)}">'
            f'<svg class="ui-ic" aria-hidden="true"><use href="#ic-map"/></svg><span>Map</span></button>'
        )

    mart_cards: list[str] = []
    mart_cat_counts: dict[str, int] = defaultdict(int)
    _covered_mart_ids: set[int] = set()
    _seen_mart_dom_ids: set[int] = set()
    for _mid, _mcat, _mttl, _msub, _mtag, _mshort in ROM_MART_DIRECTORY:
        m_items = read_rom_mart_items(_mid)
        if not m_items:
            continue
        _covered_mart_ids.add(_mid)
        mart_cat_counts[_mcat] += 1
        _dom_id = f'mart-{_mid}' if _mid not in _seen_mart_dom_ids else f'mart-{_mid}-{_mcat}'
        _seen_mart_dom_ids.add(_mid)
        _mbg, _mfg = _MART_CAT_BADGE.get(_mcat, ('#f1f5f9', '#334155'))
        _item_pills: list[str] = []
        _q_parts: list[str] = [_mttl, _msub, _mtag, _mshort]
        for _iid_m, _inm_m, _mv_m, _pr_m in m_items:
            _ik_m = norm_key(_inm_m)
            referenced_items_norm.add(_ik_m)
            _ic_m = item_img_tag(_inm_m)
            _pr_s = f'₽{_pr_m:,}' if _pr_m > 0 else 'Free'
            _mv_html = f'<span class="mart-dir-mv">{html.escape(_mv_m)}</span>' if _mv_m else ''
            _iq = f'{_inm_m} {_mv_m}'.strip().lower()
            _q_parts.append(_inm_m)
            if _mv_m:
                _q_parts.append(_mv_m)
            _item_pills.append(
                f'<span class="mart-dir-item clk-link" data-item-link="{html.escape(_ik_m)}" data-iq="{html.escape(_iq)}">'
                f'{_ic_m}<b class="mart-dir-nm">{html.escape(_inm_m)}</b>{_mv_html}'
                f'<em class="mart-dir-pr">{_pr_s}</em></span>'
            )
        _mq = ' '.join(_q_parts).lower()
        mart_cards.append(
            f'<article class="mart-dir-card" id="{_dom_id}" data-mcat="{_mcat}" data-q="{html.escape(_mq)}">'
            f'<div class="mart-dir-hdr">'
            f'<div class="mart-dir-hdr-l">'
            f'<span class="pill" style="background:{_mbg};color:{_mfg}">{html.escape(_mtag)}</span>'
            f'<div class="mart-dir-titles">'
            f'<h3 class="mart-dir-ttl">{html.escape(_mttl)}</h3>'
            f'<div class="mart-dir-sub">{html.escape(_msub)}</div>'
            f'</div>'
            f'</div>'
            f'<div class="mart-dir-hdr-r">{_mart_map_btn(_mttl)}<span class="mart-dir-cnt">{len(m_items)} items</span></div>'
            f'</div>'
            f'<div class="mart-dir-items">{"".join(_item_pills)}</div>'
            f'</article>'
        )
    _missing_marts = [
        _mid_chk for _mid_chk in range(len(n282_rx.files))
        if _mid_chk != 24 and read_rom_mart_items(_mid_chk) and _mid_chk not in _covered_mart_ids
    ]
    assert not _missing_marts, f'Active ROM marts missing from Appendix C directory: {_missing_marts}'

    # Appendix D: Complete Moves Directory (ALL playable moves live from a/0/2/1 — no base-game diffs)
    _MV_CAT_KEY = {0: 'stat', 1: 'phys', 2: 'spec'}
    _MV_CAT_WORD = {0: 'status', 1: 'physical', 2: 'special'}
    move_rows: list[str] = []
    mv_cat_counts: dict[str, int] = defaultdict(int)
    vol2_move_notes: dict[int, str] = {}
    _all_moves_list: list[tuple[str, int]] = []
    for _mid_a in range(1, min(len(n021_rx.files), len(lut.move_names))):
        _mnm_a = (lut.move_names[_mid_a] or '').strip()
        if not _mnm_a or _mnm_a in ('-', '---', '-----', '???'):
            continue
        _all_moves_list.append((_mnm_a, _mid_a))
    _all_moves_list.sort(key=lambda x: x[0].lower())
    for mname, mid in _all_moves_list:
        mr = read_move(bytes(n021_rx.files[mid]))
        t_new = TYPES[mr['type']]
        _mc_key = _MV_CAT_KEY.get(mr['category'], 'stat')
        _mc_word = _MV_CAT_WORD.get(mr['category'], 'status')
        mv_cat_counts[_mc_key] += 1
        bp_s = _fmt_move_bp(mr['power'], mname, mr['category'])
        acc_s = f'{mr["accuracy"]}%' if 1 <= mr['accuracy'] <= 100 else '—'
        pp_s = str(mr['pp'])
        mdesc_tbl = _clean_rom_desc(move_desc_402[mid]) if mid < len(move_desc_402) else ''
        move_rows.append(
            f'<tr class="clk-row" data-move-link="{mid}" data-mcat="{_mc_key}" data-q="{html.escape((mname + " " + t_new + " " + _mc_word + " " + mdesc_tbl).lower())}">'
            f'<td class="nw"><b>{html.escape(mname)}</b></td>'
            f'<td class="nw">{type_badge_img(t_new)}</td>'
            f'<td class="nw">{cat_logo_img(mr["category"])}</td>'
            f'<td class="nw">{bp_s}</td><td class="nw">{acc_s}</td><td class="nw">{pp_s}</td>'
            f'<td>{html.escape(mdesc_tbl)}</td></tr>'
        )

    # ------------------------------------------------------------------
    # Appendix E: Static Legendaries, Mythicals, Ultra Beasts & Gift Pokémon (from a/0/5/6)
    # ------------------------------------------------------------------
    # script_events already extracted earlier for special spreads / encounter filtering.
    sp_static_locs: dict[tuple[str, int], list[str]] = defaultdict(list)

    def fmt_script_loc(ev: dict) -> str:
        z = ev['zone']
        lv = ev['level']
        hint = ev.get('hint') or ''
        tip = f'{z} (Lv {lv}) — {hint}' if hint else ''
        if ev['kind'] == 'egg':
            base = f'🥚 {z} — Gift Egg'
            return f'{base}||{z} — {hint}' if hint else base
        if ev['kind'] == 'gift':
            base = f'🎁 {z} — Gift Lv {lv}'
            return f'{base}||{tip}' if tip else base
        if ev['kind'] == 'ultra':
            base = f'🌌 {z} — Wormhole Lv {lv}'
            return f'{base}||{tip}' if tip else base
        base = f'⭐ {z} — Static Lv {lv}'
        return f'{base}||{tip}' if tip else base

    for ev in script_events:
        key = (norm_key(ev['species']), ev['form'])
        lbl = fmt_script_loc(ev)
        if lbl not in sp_static_locs[key]:
            sp_static_locs[key].append(lbl)

    # Extra verified non-script Legendary / Mythical / Form-Change obtainment notes (compact chip || full tooltip)
    extra_special_locs: list[tuple[int, int, str]] = [
        (384, 1, '💎 Mega Rayquaza — Dragon Ascent||Teach Dragon Ascent to Rayquaza (Embedded Tower, Lv 76)'),
        (483, 1, '💎 Origin Forme — Adamant Crystal||Hold Adamant Crystal on Dialga (Reversal Mountain, Lv 66)'),
        (484, 1, '💎 Origin Forme — Lustrous Globe||Hold Lustrous Globe on Palkia (Seaside Cave, Lv 66)'),
        (489, 0, '🥚 Breed Manaphy — With Ditto||Breed Manaphy (Humilau City Postgame Gift Egg) with Ditto'),
        (487, 0, '⭐ Distortion World — Static Lv 66||Via Anville Town; remove Griseous Orb for Altered Forme'),
        (1008, 0, '⭐ Dragon\'s Den — Static Lv 87||Route 42 (10% Forme, Lv 74) & Dragon\'s Den (50% Power Construct, Lv 87)'),
        (1008, 3, '⭐ Route 42 — Static Lv 74||Route 42 (10% Forme, Lv 74 · Power Construct)'),
        (1008, 4, '🧬 Power Construct — Below 50% HP||Zygarde with Power Construct below 50% HP (Route 42 Lv 74 / Dragon\'s Den Lv 87)'),
        (1008, 5, '💎 Mega Zygarde — In Battle||Mega Evolve Complete Zygarde in battle (Route 42 Lv 74 / Dragon\'s Den Lv 87)'),
        (646, 1, '🧬 DNA Splicers — Kyurem + Reshiram||Fuse Kyurem (Giant Chasm, Lv 66) with Reshiram (Dragonspiral Tower)'),
        (646, 2, '🧬 DNA Splicers — Kyurem + Zekrom||Fuse Kyurem (Giant Chasm, Lv 66) with Zekrom (Dragonspiral Tower)'),
        (386, 1, '☄️ Form Change — Meteorite||Catch Deoxys at Route 47 (Lv 76) and change form at Nacrene Museum meteorite'),
        (386, 2, '☄️ Form Change — Meteorite||Catch Deoxys at Route 47 (Lv 76) and change form at Nacrene Museum meteorite'),
        (386, 3, '☄️ Form Change — Meteorite||Catch Deoxys at Route 47 (Lv 76) and change form at Nacrene Museum meteorite'),
        (492, 1, '🌺 Gracidea — Use on Shaymin||Use Gracidea on Shaymin (Flower Paradise, Lv 66 · sail from Castelia Pier)'),
        (641, 1, '🪞 Reveal Glass — On Tornadus||Use Reveal Glass on Tornadus (Twist Mountain, Lv 66)'),
        (642, 1, '🪞 Reveal Glass — On Thundurus||Use Reveal Glass on Thundurus (Route 8, Lv 66)'),
        (645, 1, '🪞 Reveal Glass — On Landorus||Use Reveal Glass on Landorus (Abundant Shrine, Lv 66)'),
        (1030, 1, '🪞 Reveal Glass — On Enamorus||Use Reveal Glass on Enamorus (Route 14, Lv 66)'),
        (647, 1, '⚔️ Form Change — Secret Sword||Teach Secret Sword to Keldeo (Pledge Grove, Lv 66)'),
        (648, 1, '🎵 Battle Form — Relic Song||Use Relic Song in battle with Meloetta (Nacrene City, Lv 66)'),
        (1065, 1, '🏺 Prison Bottle — Use on Hoopa||Use Prison Bottle on Hoopa (Relic Passage, Lv 66)'),
        (1048, 1, '👑 Reins of Unity — + Glastrier||Fuse Calyrex (Village Bridge, Lv 66) with Glastrier (Twist Mountain, Lv 66)'),
        (1048, 2, '👑 Reins of Unity — + Spectrier||Fuse Calyrex (Village Bridge, Lv 66) with Spectrier (Celestial Tower, Lv 66)'),
        (1054, 1, '☀️ N-Solarizer — + Solgaleo||Fuse Necrozma (Ultra Space, Lv 80) with Solgaleo (Giant Chasm / P2 Lab)'),
        (1054, 2, '🌙 N-Lunarizer — + Lunala||Fuse Necrozma (Ultra Space, Lv 80) with Lunala (Giant Chasm / P2 Lab)'),
        (1003, 1, '⚔️ Battle Form — Rusted Sword||Hold Rusted Sword on Zacian (Pledge Grove, Lv 75)'),
        (1004, 1, '🛡️ Battle Form — Rusted Shield||Hold Rusted Shield on Zamazenta (Guidance Chamber, Lv 75)'),
        (1051, 1, '🎭 Form Change — Wellspring Mask||Hold Wellspring Mask on Ogerpon (Unova Victory Road, Lv 75)'),
        (1051, 2, '🎭 Form Change — Hearthflame Mask||Hold Hearthflame Mask on Ogerpon (Unova Victory Road, Lv 75)'),
        (1051, 3, '🎭 Form Change — Cornerstone Mask||Hold Cornerstone Mask on Ogerpon (Unova Victory Road, Lv 75)'),
        (1084, 1, '💎 Battle Form — Mt. Silver Lv 95||Catch Terapagos at Mt. Silver Chamber A (Lv 95)'),
        (1084, 2, '💎 Battle Form — Mt. Silver Lv 95||Catch Terapagos at Mt. Silver Chamber A (Lv 95)'),
        (1053, 0, '🧬 Evolve Cosmog — Gift Lv 5||Evolve Gift Cosmog (Nuvema Town Juniper\'s Lab, Lv 5)'),
        (1042, 0, '🧬 Evolve Poipole — Dragon Pulse||Evolve Gift Poipole (Giant Chasm Postgame after 5 Ultra Space runs, Lv 40)'),
        (1067, 0, '🧬 Evolve Type: Null — P2 Lab||Evolve Type: Null (Wild at P2 Laboratory)'),
        (1046, 0, f'🧬 Evolve Meltan — {meltan_area}||Evolve Meltan (Wild at {meltan_area})'),
    ] + [
        (493, _ai, f'🌟 Plate Form — {_ARCEUS_PLATES[_ai]} Plate||Hold {_ARCEUS_PLATES[_ai]} Plate on Arceus (Sinjoh Ruins, Lv 100 · via Ruins of Alph)')
        for _ai in range(1, len(_ARCEUS_PLATES))
    ]
    for esid, efm, elbl in extra_special_locs:
        if 0 < esid < len(lut.species_names):
            ek = (norm_key(lut.species_names[esid]), efm)
            if elbl not in sp_static_locs[ek]:
                sp_static_locs[ek].append(elbl)

    # Also add Urshifu (if separate species ID) via evolution check from Kubfu (#1069)
    if 1069 < len(n019_rx.files):
        raw_k = bytes(n019_rx.files[1069])
        for slot in range(0, len(raw_k) - 5, 6):
            m, param, tw = struct.unpack_from('<HHH', raw_k, slot)
            if m:
                tsid, tfm = decode_evo_target(tw)
                if 0 < tsid < len(lut.species_names):
                    LEGENDARY_SPECIES_IDS.add(tsid)
                    uk = (norm_key(lut.species_names[tsid]), tfm)
                    ulbl = '🧬 Evolve Kubfu — Scroll||Evolve Gift Kubfu (Floccesy Town Postgame from Champion Alder, Lv 62)'
                    if ulbl not in sp_static_locs[uk]:
                        sp_static_locs[uk].append(ulbl)

    # Build Appendix E rows: all Legendaries, Mythicals, Ultra Beasts, Paradox Legendaries, and Notable Gifts
    legend_entries: list[dict] = []
    seen_leg_row: set[tuple] = set()
    # 1. Scripted static / gift / egg / ultra events
    for ev in script_events:
        sid, fm = ev['species_id'], ev['form']
        is_leg = sid in LEGENDARY_SPECIES_IDS or (sid == 717 and fm == 5)
        is_notable_gift = ev['kind'] in ('gift', 'egg')
        if not (is_leg or is_notable_gift):
            continue
        if ev['kind'] == 'gift' and sid == 25 and fm > 7:
            continue  # summarize Cap Pikachus once on form 7
        if ev['kind'] in ('gift', 'egg'):
            cat_key, cat_lbl, cat_col, cat_bg = ('gift', 'GIFT & EGG', '#0f766e', '#ccfbf1')
        elif ev['is_ultra'] or ev['kind'] == 'ultra':
            cat_key, cat_lbl, cat_col, cat_bg = ('ultra', 'ULTRA SPACE', '#6d28d9', '#ede9fe')
        elif ev['is_johto'] or ev['zone'] in ('Faraway Island', 'Sinjoh Ruins'):
            cat_key, cat_lbl, cat_col, cat_bg = ('johto', 'JOHTO & MT. SILVER', '#b45309', '#fef3c7')
        else:
            cat_key, cat_lbl, cat_col, cat_bg = ('unova', 'UNOVA STATIC', '#1d4ed8', '#dbeafe')
        rk = (sid, fm, ev['zone'], ev['level'], cat_key)
        if rk in seen_leg_row:
            continue
        seen_leg_row.add(rk)
        disp = _form_disp_name(sid, ev['species'], fm)
        if sid == 25 and fm == 7 and ev['zone'] == 'PWT':
            disp = 'Pikachu (Cap Forms 7–14)'
        elif sid == 25 and fm == 1 and ev['zone'] == 'Pokéstar Studios':
            disp = 'Pikachu (Cosplay / Partner)'
        legend_entries.append({
            'sid': sid, 'fm': fm, 'nm': ev['species'], 'disp': disp,
            'cat_key': cat_key, 'cat_lbl': cat_lbl, 'cat_col': cat_col, 'cat_bg': cat_bg,
            'zone': ev['zone'], 'hint': ev['hint'], 'lv': ev['level'], 'kind': ev['kind'], 'shiny': ev.get('shiny', False),
            'sort': (0 if is_leg else 1, 0 if cat_key == 'unova' else (1 if cat_key == 'ultra' else (2 if cat_key == 'johto' else 3)), ev['level'], sid, fm),
        })

    # 2. Wild / Evo / Breeding Legendaries & Mythicals (Meltan, Melmetal, Type: Null, Silvally, Phione, Cosmoem, Naganadel, Urshifu)
    extra_app_e = [
        (489, 0, 'Breeding', 'Breed Manaphy (Humilau City Postgame Gift Egg) with Ditto', 1, 'breed'),
        (1045, 0, meltan_area, meltan_hint, meltan_level, 'wild'),
        (1046, 0, 'Evolution', f'Evolve Meltan ({meltan_area})', 0, 'evo'),
        (1066, 0, 'P2 Laboratory', 'Wild Grass & Shimmering Grass (10%, Lv 53–54 · all seasons)', 53, 'wild'),
        (1067, 0, 'Evolution', 'Evolve Type: Null (P2 Laboratory)', 0, 'evo'),
        (1053, 0, 'Evolution', 'Evolve Gift Cosmog (Nuvema Town, Lv 5)', 43, 'evo'),
        (1042, 0, 'Evolution', 'Evolve Gift Poipole (Giant Chasm Postgame after 5 Ultra Space runs, Lv 40 · knows Dragon Pulse)', 41, 'evo'),
    ]
    if 1069 < len(n019_rx.files):
        raw_k = bytes(n019_rx.files[1069])
        for slot in range(0, len(raw_k) - 5, 6):
            m, param, tw = struct.unpack_from('<HHH', raw_k, slot)
            if m:
                tsid, tfm = decode_evo_target(tw)
                if 0 < tsid < len(lut.species_names):
                    extra_app_e.append((tsid, tfm, 'Evolution', 'Evolve Gift Kubfu (Floccesy Town Postgame from Champion Alder, Lv 62)', 0, 'evo'))

    for sid, fm, zn, hnt, lv, knd in extra_app_e:
        if 0 < sid < len(lut.species_names):
            nm = lut.species_names[sid]
            disp = _form_disp_name(sid, nm, fm)
            legend_entries.append({
                'sid': sid, 'fm': fm, 'nm': nm, 'disp': disp,
                'cat_key': 'other', 'cat_lbl': 'WILD / EVO / BREED', 'cat_col': '#15803d', 'cat_bg': '#dcfce7',
                'zone': zn, 'hint': hnt, 'lv': lv, 'kind': knd,
                'sort': (0, 4, lv, sid, fm),
            })

    # 2.5 Merge Official Boundless Black 2 Legendaries (fills any 10 missing entries + enriches ALL triggers!)
    _extras_path = Path(__file__).resolve().parent / 'boundless_official_extras.json'
    _official_extras: dict = json.loads(_extras_path.read_text(encoding='utf-8')) if _extras_path.exists() else {}
    _off_leg_by_norm: dict[str, dict] = {}
    for _ol in _official_extras.get('legendaries', []):
        _off_leg_by_norm[norm_key(_ol['name'])] = _ol

    # Enrich existing legend_entries with official unlock triggers when available
    _existing_leg_norms: set[str] = set()
    _existing_leg_sf: dict[tuple[int, int], dict] = {}
    for _le in legend_entries:
        _k1 = norm_key(_le['disp'])
        _k2 = norm_key(_le['nm'])
        _existing_leg_norms.add(_k1)
        _existing_leg_norms.add(_k2)
        _existing_leg_sf.setdefault((int(_le['sid']), int(_le['fm'])), _le)
        _match = _off_leg_by_norm.get(_k1) or _off_leg_by_norm.get(_k2)
        if _match:
            _parts = []
            if _match.get('needs'):
                _parts.append(f'Requires: {_match["needs"]}')
            if _match.get('trigger'):
                _parts.append(_match['trigger'])
            _rich = ' · '.join(_parts)
            if _rich and len(_rich) > len(_le.get('hint', '')):
                _le['hint'] = _rich
            if _match.get('where') and _le['zone'] in ('Unknown', 'Special', ''):
                _le['zone'] = _match['where']

    # Add the 10 official Legendaries not directly captured by static-script scanner (Paradox beasts, Blacephalon, Fezandipiti, Zygarde forms, Eternal Floette)
    _MISSING_OFF_LEGS: list[tuple[str, int, str, str, str, str, str, int, int]] = [
        ('Blacphalon', 0, 'Blacephalon', 'ultra', 'ULTRA SPACE', '#6d28d9', '#ede9fe', 80, 1),
        ('Fezandipti', 0, 'Fezandipiti', 'johto', 'JOHTO & MT. SILVER', '#b45309', '#fef3c7', 90, 2),
        ('WalkngWake', 0, 'Walking Wake', 'johto', 'JOHTO & MT. SILVER', '#b45309', '#fef3c7', 90, 2),
        ('IronBouldr', 0, 'Iron Boulder', 'johto', 'JOHTO & MT. SILVER', '#b45309', '#fef3c7', 90, 2),
        ('GougngFire', 0, 'Gouging Fire', 'johto', 'JOHTO & MT. SILVER', '#b45309', '#fef3c7', 90, 2),
        ('RagingBolt', 0, 'Raging Bolt', 'johto', 'JOHTO & MT. SILVER', '#b45309', '#fef3c7', 90, 2),
        ('IronLeaves', 0, 'Iron Leaves', 'johto', 'JOHTO & MT. SILVER', '#b45309', '#fef3c7', 90, 2),
        ('Zygarde', 0, '50% Zygarde', 'johto', 'JOHTO & MT. SILVER', '#b45309', '#fef3c7', 87, 2),
        ('Zygarde', 3, '10% Zygarde', 'johto', 'JOHTO & MT. SILVER', '#b45309', '#fef3c7', 74, 2),
        ('Floette', 5, 'Eternal Floette', 'gift', 'GIFT & EGG', '#0f766e', '#ccfbf1', 90, 3),
    ]
    for _snm, _sfm, _disp_nm, _ckey, _clbl, _ccol, _cbg, _slv, _csort in _MISSING_OFF_LEGS:
        _ol = _off_leg_by_norm.get(norm_key(_disp_nm)) or _off_leg_by_norm.get(norm_key(_snm))
        if not _ol:
            continue
        try:
            _ssid = lut.species_id(_snm)
        except Exception:
            continue
        _hparts = []
        if _ol.get('needs'): _hparts.append(f'Requires: {_ol["needs"]}')
        if _ol.get('trigger'): _hparts.append(_ol['trigger'])
        _rich_ol = ' · '.join(_hparts)
        # Deduplicate by (sid, fm) as well as display name so Eternal Floette (Floette form 5)
        # enriches its existing script entry instead of creating a duplicate card!
        if (_ssid, _sfm) in _existing_leg_sf:
            _ex_le = _existing_leg_sf[(_ssid, _sfm)]
            if _rich_ol and len(_rich_ol) > len(_ex_le.get('hint', '')):
                _ex_le['hint'] = _rich_ol
            continue
        if norm_key(_disp_nm) in _existing_leg_norms:
            continue
        legend_entries.append({
            'sid': _ssid, 'fm': _sfm, 'nm': _snm, 'disp': _disp_nm,
            'cat_key': _ckey, 'cat_lbl': _clbl, 'cat_col': _ccol, 'cat_bg': _cbg,
            'zone': _ol.get('where', ''), 'hint': _rich_ol, 'lv': _slv,
            'kind': 'gift' if _ckey == 'gift' else ('ultra' if _ckey == 'ultra' else 'static'),
            'sort': (0, _csort, _slv, _ssid, _sfm),
        })
        _existing_leg_norms.add(norm_key(_disp_nm))
        _existing_leg_sf[(_ssid, _sfm)] = legend_entries[-1]

    legend_entries.sort(key=lambda x: x['sort'])
    _leg_sf_counts: dict[tuple[int, int], int] = defaultdict(int)
    for _le_c in legend_entries:
        _leg_sf_counts[(int(_le_c['sid']), int(_le_c['fm']))] += 1
    legend_rows = []
    for leg_i, le in enumerate(legend_entries):
        pidx_l = get_personal_entry_idx(n016_rx, le['sid'], le['fm'])
        pr_l = read_personal(bytes(n016_rx.files[pidx_l])) if pidx_l < len(n016_rx.files) else read_personal(bytes(n016_rx.files[le['sid']]))
        t_html = type_badge_img(TYPES[pr_l['type1']]) + ('' if pr_l['type1'] == pr_l['type2'] else ' ' + type_badge_img(TYPES[pr_l['type2']]))
        lv_s = 'Egg (Lv 1)' if le['kind'] == 'egg' else (f'Lv {le["lv"]}' if le['lv'] > 0 else 'Evolve')
        _leg_var = (
            classify_legendary_variant(le['nm'], int(le['lv']), str(le['kind']), str(le['zone']))
            if _leg_sf_counts[(int(le['sid']), int(le['fm']))] > 1 else None
        )
        _leg_var_lbl = _leg_var[0] if _leg_var else ''
        _leg_var_slug = _leg_var[1] if _leg_var else ''
        _leg_var_attr = f' data-static-variant="{html.escape(_leg_var_lbl)}"' if _leg_var_lbl else ''
        _leg_var_pill = f' <span class="leg-diff-tag" data-leg-variant="{html.escape(_leg_var_slug)}">{html.escape(_leg_var_lbl)}</span>' if _leg_var_lbl else ''
        q_str = f'{le["disp"]} {le["nm"]} {le["zone"]} {le["hint"]} {le["cat_lbl"]} {_leg_var_lbl} {TYPES[pr_l["type1"]]} {TYPES[pr_l["type2"]]}'.lower()
        leg_trk = f'leg:{le["sid"]}_{le["fm"]}_{norm_key(le["zone"])}_{le["lv"]}'
        leg_anc = f'leg-{le["sid"]}-{le["fm"]}'
        leg_id_attr = ''
        if (norm_key(le['nm']), le['fm']) not in leg_anchor_by_sp:
            leg_anchor_by_sp[(norm_key(le['nm']), le['fm'])] = leg_anc
            leg_id_attr = f' id="{leg_anc}"'
        ab_l = [lut.ability_names[pr_l[k]] if pr_l[k] < len(lut.ability_names) else '' for k in ('ability1', 'ability2', 'ability_hidden')]
        ab_l_str = f'<b>{html.escape(ab_l[0])}</b>' if ab_l[0] else ''
        if ab_l[1] and ab_l[1] != ab_l[0] and ab_l[1] != '--':
            ab_l_str += f' / <b>{html.escape(ab_l[1])}</b>'
        if ab_l[2] and ab_l[2] != '--' and ab_l[2] not in (ab_l[0], ab_l[1]):
            ab_l_str += f' · <span style="color:#7c3aed">HA: {html.escape(ab_l[2])}</span>'
        mini_st_l = ''.join(
            f'<div class="dex-ms"><span>{lb}</span><b>{pr_l[k]}</b></div>'
            for lb, k in (('HP', 'hp'), ('Atk', 'atk'), ('Def', 'def'), ('SpA', 'spa'), ('SpD', 'spd'), ('Spe', 'spe'))
        )
        if _leg_var_slug == 'respawn':
            snip_txt = 'Postgame respawn at Lv 65 after the Hall of Fame if fainted or fled during the story.'
        else:
            snip_txt = le['hint'] if le['hint'] else f'{le["cat_lbl"]} · {le["zone"]}'
        legend_rows.append(
            f'<article class="dex-card leg-dex-card"{leg_id_attr} data-dex="{pidx_l}" data-cat="{le["cat_key"]}" '
            f'data-static-lv="{le["lv"]}" data-static-zone="{html.escape(le["zone"])}" '
            f'data-static-kind="{html.escape(le["kind"])}" data-static-cat="{html.escape(le["cat_lbl"])}"{_leg_var_attr} '
            f'data-q="{html.escape(q_str)}" role="button" tabindex="0" '
            f'title="Open encounter moveset for {html.escape(canonical_species_name(le["disp"]))}">'
            f'<div class="dex-card-hdr">'
            f'<div class="dex-nm"><span class="dex-num">#{sid_to_nat.get(le["sid"], le["sid"]):03d}</span> {html.escape(canonical_species_name(le["disp"]))} <span class="gp-lv-pill">{lv_s}</span>{_leg_var_pill}</div>'
            f'<div class="dex-card-hdr-r"><div class="dex-card-types">{t_html}</div>'
            f'<label class="trk-pill-lbl trk-pill-sm trk-cb-only" onclick="event.stopPropagation()" title="Mark as caught / claimed" aria-label="Mark as caught">'
            f'<input type="checkbox" class="trk-cb" data-trk="{html.escape(leg_trk)}" data-trk-also="mon:{pidx_l}"></label></div>'
            f'</div>'
            f'<div class="dex-card-body">'
            f'{mon_img_tag(le["nm"], le["fm"], "", "dex-spr", le["disp"], shiny=le.get("shiny", False))}'
            f'<div style="flex:1;min-width:0">'
            f'<div class="dex-cat">📍 {html.escape(le["zone"])} · <span class="leg-cat-tag" style="color:{le["cat_col"]}">{html.escape(le["cat_lbl"])}</span></div>'
            f'<div class="dex-abs">{ab_l_str}</div>'
            f'<div class="dex-mini-stats">{mini_st_l}</div>'
            f'<div class="dex-desc-snip" title="{html.escape(snip_txt)}">{html.escape(snip_txt)}</div>'
            f'</div>'
            f'</div>'
            f'<div class="dex-card-foot">'
            f'<span>BST <b>{pr_l["bst"]}</b></span>'
            f'<span class="dex-card-cta">Encounter moves →</span>'
            f'</div>'
            f'</article>'
        )

    # Append compiled In-Game Trades to Pokédex sp_static_locs & build Appendix F rows
    trade_rows = []
    for tr in sorted(compiled_trades, key=lambda x: (0 if x['category'] == 'overworld' else 1, x['index'])):
        tk = (norm_key(tr['species']), tr['form'])
        tr_loc_short = re.sub(r'\s*\((?:House(?:\s*#\d+)?|Cabin|Trailer|Dept\.\s*Store\s*5F|East House)\)', '', tr['location'])
        tr_loc_short = tr_loc_short.replace(' (West House · W2 Variant)', ' (W2)')
        if 'Xtransceiver (' in tr_loc_short:
            tr_loc_short = tr_loc_short.replace('Xtransceiver (', 'Xtransceiver · ').rstrip(')')
        tlbl = (
            f'🤝 {tr_loc_short} — Trade {tr["want"]} · Lv {tr["level"]}'
            f'||{tr["location"]}: Trade {tr["want"]} → Lv {tr["level"]} {tr["nature"]} {tr["ability"]} @ {tr["item"]}'
            f'||#trade-{tr["index"]}'
        )
        if tlbl not in sp_static_locs[tk]:
            sp_static_locs[tk].append(tlbl)
        pr_t = tr['pr']
        t_html = type_badge_img(TYPES[pr_t['type1']]) + ('' if pr_t['type1'] == pr_t['type2'] else ' ' + type_badge_img(TYPES[pr_t['type2']]))
        ic = item_img_tag(tr['item']) if tr['item'] else ''
        if tr['item']:
            referenced_items_norm.add(norm_key(tr['item']))
        cat_bg, cat_fg, cat_lbl = ('#dcfce7', '#166534', 'OVERWORLD') if tr['category'] == 'overworld' else ('#ede9fe', '#6d28d9', 'XTRANSCEIVER')
        iv_s = '/'.join(str(v) for v in tr['ivs'])
        iv_rom_s = '/'.join(str(v) for v in tr['ivs_rom'])
        q_t = f'{tr["disp"]} {tr["species"]} {tr["want"]} {tr["location"]} {tr["milestone"]} {tr["nature"]} {tr["ability"]} {tr["item"]} {tr["note"]}'.lower()
        tr_pidx = _safe_pidx(tr['species'], tr['form'])
        want_pidx = _safe_pidx(tr['want'], 0) if tr['want'] != 'Any' else 0
        if tr['want'] != 'Any' and want_pidx:
            pr_w = read_personal(bytes(n016_rx.files[want_pidx]))
            wt_html = type_badge_img(TYPES[pr_w['type1']]) + ('' if pr_w['type1'] == pr_w['type2'] else ' ' + type_badge_img(TYPES[pr_w['type2']]))
            trc_give_html = (
                f'<div class="trc-give clk-link" data-dex="{want_pidx}">'
                f'{mon_img_tag(tr["want"], 0, "", "trc-spr", tr["want"])}'
                f'<div class="trc-mon-info"><div class="tr-side-lbl">GIVE</div>'
                f'<div class="nw"><b>{html.escape(tr["want"])}</b></div>'
                f'<div class="t-pair" style="margin-top:2px">{wt_html}</div></div></div>'
            )
        else:
            trc_give_html = (
                f'<div class="trc-give trc-any">'
                f'<span class="trc-any-badge">{item_img_tag("Poké Ball")}</span>'
                f'<div class="trc-mon-info"><div class="tr-side-lbl">GIVE</div>'
                f'<div class="nw"><b>Any Pokémon</b></div></div></div>'
            )
        trade_rows.append(
            f'<article class="trc-card" id="trade-{tr["index"]}" data-tcat="{tr["category"]}" data-q="{html.escape(q_t)}">'
            f'<div class="trc-hdr">'
            f'<div class="trc-hdr-l"><span class="pill" style="background:{cat_bg};color:{cat_fg}">{cat_lbl}</span>'
            f'{_trade_loc_label(tr, "trc-loc", prefix="")}</div>'
            f'<label class="trk-pill-lbl trk-pill-sm trk-cb-only" onclick="event.stopPropagation()" title="Mark trade as completed" aria-label="Mark trade completed">'
            f'<input type="checkbox" class="trk-cb" data-trk="trade:{tr["index"]}" data-trk-also="mon:{tr_pidx}"></label>'
            f'</div>'
            f'<div class="trc-swap">'
            f'{trc_give_html}'
            f'<span class="trc-arr">⇄</span>'
            f'<div class="trc-recv clk-link" data-dex="{tr_pidx}" data-trade-lv="{tr["level"]}" '
            f'data-trade-nat="{html.escape(tr["nature"])}" data-trade-ab="{html.escape(tr["ability"])}" '
            f'data-trade-item="{html.escape(tr["item"])}" data-trade-ivs="{html.escape(iv_rom_s)}" '
            f'data-trade-loc="{html.escape(tr["location"])}">{mon_img_tag(tr["species"], tr["form"], "", "trc-spr", tr["disp"])}'
            f'<div class="trc-mon-info"><div class="tr-side-lbl">RECEIVE</div>'
            f'<div class="nw"><b>{html.escape(tr["disp"])}</b> <span class="gp-lv-pill">Lv&nbsp;{tr["level"]}</span></div>'
            f'<div class="t-pair" style="margin-top:2px">{t_html}</div></div></div>'
            f'</div>'
            f'<div class="trc-specs">'
            f'<span><b>{html.escape(tr["nature"])}</b></span>'
            f'<span>· <span class="clk-inline" data-ab-link="{html.escape(norm_key(tr["ability"]))}">{html.escape(tr["ability"])}</span></span>'
            f'<span>· <span class="clk-inline" data-item-link="{html.escape(norm_key(tr["item"]))}">{ic}<b>{html.escape(tr["item"])}</b></span></span>'
            f'<span title="IVs (HP/Atk/Def/SpA/SpD/Spe)">· <code>{iv_s}</code></span>'
            f'</div>'
            f'<div class="trc-note"><b>{html.escape(tr["milestone"])}:</b> {html.escape(tr["note"])}</div>'
            f'</article>'
        )

    # ------------------------------------------------------------------
    # Volume 2: COMPLETE National Pokédex Companion (All 1,062+ Species/Forms!)
    # Includes COMPLETE compiled learnsets (a/0/1/8), COMPLETE TM01-TM125,
    # COMPLETE Evolution trees (a/0/1/9), and COMPLETE Static/Gift + 4-Season Wild & Grotto Locations!
    # ------------------------------------------------------------------
    print('[6/6] Compiling Volume 2 National Pokédex (learnsets, TM01-TM125, evolutions, static/gift & 4-season locations)...')

    # Index wild locations across ALL 4 seasons (species_norm, form) -> list of compact strings
    # Resolve any generic 'Zone enc_XX' names from compiled a/0/1/2 zone data
    _zd_narc_w = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/1/2')])
    _t2_narc_w = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/0/2')])
    _loc_names_w = decode_gen5_text(bytes(_t2_narc_w.files[109]))
    _zd_w = bytes(_zd_narc_w.files[0])
    _enc_to_zname: dict[int, str] = {}
    for _z in range(len(_zd_w) // 48):
        _eid = _zd_w[_z * 48 + 0x14]
        _nid = struct.unpack_from('<H', _zd_w, _z * 48 + 0x1A)[0] & 0x3FF
        if _eid != 0xFF and _eid not in _enc_to_zname and _nid < len(_loc_names_w):
            _enc_to_zname[_eid] = _loc_names_w[_nid]

    _SHORT_METHOD = {
        'GRASS': 'Grass', 'DARK GRASS': 'Dark Grass', 'SHIMMER': 'Shimmer',
        'SURF': 'Surf', 'RIPPLE SURF': 'Ripple Surf', 'SUPER ROD': 'Super Rod',
        'RIPPLE ROD': 'Ripple Rod', 'FISHING': 'Fish', 'CAVE': 'Cave',
        'DUST': 'Dust', 'SHADOW': 'Shadow', 'BRIDGE': 'Bridge', 'HEADBUTT': 'Headbutt',
    }
    _SEASON_ABBR = {'Spring': 'Spr', 'Summer': 'Sum', 'Autumn': 'Aut', 'Winter': 'Win'}
    _enc_to_zone_anchor: dict[int, str] = {}
    for _mm_e in maps_manifest:
        if _mm_e.get('enc_id') is not None:
            _enc_to_zone_anchor.setdefault(int(_mm_e['enc_id']), f'zone-{int(_mm_e["zid"])}')
    # Workbench keys use the ROM spelling for round trips, including truncated names.
    route_species = {lut.species_id(mon['species']): mon['species'] for tr in tr_routes for mon in tr['pokemon']}
    first_wild = {}
    for area in enc_all:
        pools = [area.get('methods', {}), *(area.get('season_methods') or {}).values()]
        for pool in pools:
            for slots in pool.values():
                for row in slots:
                    pair = (lut.species_id(row['species']), int(row.get('form', 0)))
                    first_wild[pair] = min(first_wild.get(pair, 99), int(area.get('split', 99)))
    sp_wild_locs: dict[tuple[str, int], list[str]] = defaultdict(list)
    for loc in enc_all:
        _eid_w = int(loc['enc_id'])
        _anc_w = f'enc-card-{_eid_w}' if _eid_w in rendered_enc_card_ids else _enc_to_zone_anchor.get(_eid_w, '')
        _anc_suf = f'||#{_anc_w}' if _anc_w else ''
        lname = loc.get('name') or f"enc_{loc['enc_id']}"
        if lname.startswith('Zone enc_') and _eid_w in _enc_to_zname:
            lname = _enc_to_zname[_eid_w]
        base_m = loc.get('methods', {})
        sm = loc.get('season_methods') or {}
        if not sm:
            for mname, slots in base_m.items():
                mlbl = METHOD_STYLE.get(mname, (mname.upper(), '', ''))[0]
                mshort = _SHORT_METHOD.get(mlbl.upper(), mlbl.title())
                for sp, fm, pct, mn, mx in aggregate_pool(mname, slots):
                    key = (norm_key(sp), fm)
                    lv_s = f'Lv {mn}' if mn == mx else f'Lv {mn}–{mx}'
                    entry = f'{lname} — {mshort} {pct}% · {lv_s}||{_anc_suf[2:]}' if _anc_suf else f'{lname} — {mshort} {pct}% · {lv_s}'
                    if _anc_suf:
                        entry = f'{lname} — {mshort} {pct}% · {lv_s}||||#{_anc_w}'
                    if entry not in sp_wild_locs[key]:
                        sp_wild_locs[key].append(entry)
        else:
            # Collapse identical seasonal appearances into 1 clean chip (omitting season tag when all 4 match!)
            s_groups: dict[tuple[str, int, str, int, int, int], list[str]] = defaultdict(list)
            for skey, sname in SEASON_NAMES:
                merged = dict(base_m)
                if skey != '0' and skey in sm:
                    merged.update(sm[skey])
                for mname, slots in merged.items():
                    mlbl = METHOD_STYLE.get(mname, (mname.upper(), '', ''))[0]
                    mshort = _SHORT_METHOD.get(mlbl.upper(), mlbl.title())
                    for sp, fm, pct, mn, mx in aggregate_pool(mname, slots):
                        s_groups[(norm_key(sp), fm, mshort, pct, mn, mx)].append(_SEASON_ABBR.get(sname, sname[:3]))
            for (sp_k, fm, mshort, pct, mn, mx), s_list in s_groups.items():
                lv_s = f'Lv {mn}' if mn == mx else f'Lv {mn}–{mx}'
                if len(s_list) >= 4:
                    entry = f'{lname} — {mshort} {pct}% · {lv_s}||||#{_anc_w}' if _anc_w else f'{lname} — {mshort} {pct}% · {lv_s}'
                else:
                    if len(s_list) == 3:
                        missing = [ab for ab in ('Spr', 'Sum', 'Aut', 'Win') if ab not in s_list]
                        s_tag = f'Excl. {missing[0]}' if missing else '/'.join(s_list)
                    else:
                        s_tag = '/'.join(s_list)
                    entry = f'{lname} ({s_tag}) — {mshort} {pct}% · {lv_s}||{lname} [{", ".join(s_list)}]: {mshort} {pct}%, {lv_s}{_anc_suf}'
                if entry not in sp_wild_locs[(sp_k, fm)]:
                    sp_wild_locs[(sp_k, fm)].append(entry)

    # Index Hidden Grotto spawns (consolidate all slots per Grotto into 1 crisp chip, deduplicating B2/W2 pairs per tier!)
    _TIER_NUMS = [5, 15, 20]
    for g in grottos_all:
        gid = g['grotto_id']
        gname = g['name']
        if 'Starter Bonus' in gname:
            g_short = f'Grotto #{gid}'
        else:
            clean_gn = re.sub(r'\s*Grotto$', '', gname.split('/')[0]).strip()
            g_short = f'Grotto #{gid} · {clean_gn}' if clean_gn else f'Grotto #{gid}'
        g_agg: dict[tuple[str, int], dict] = {}
        for ti, tier in enumerate(g['pokemon_tiers']):
            rate_i = _TIER_NUMS[ti] if ti < len(_TIER_NUMS) else 5
            seen_in_tier = set()
            for e in tier:
                key = (norm_key(e['species']), int(e.get('form', 0)))
                if key in seen_in_tier:
                    continue
                seen_in_tier.add(key)
                rec = g_agg.setdefault(key, {'rates': [], 'mn': 999, 'mx': 0})
                rec['rates'].append(str(rate_i))
                rec['mn'] = min(rec['mn'], int(e['min_level']))
                rec['mx'] = max(rec['mx'], int(e['max_level']))
        for key, rec in g_agg.items():
            lv_s = f'Lv {rec["mn"]}' if rec['mn'] == rec['mx'] else f'Lv {rec["mn"]}–{rec["mx"]}'
            rate_s = f'{rec["rates"][0]}%' if len(rec['rates']) == 1 else f'{"/".join(rec["rates"])}%'
            entry = (
                f'🌿 {g_short} — HA {rate_s} · {lv_s}'
                f'||Hidden Grotto #{gid} ({gname}) · Hidden Ability · Tiers {rate_s}, {lv_s}'
                f'||#grotto-{gid}'
            )
            if entry not in sp_wild_locs[key]:
                sp_wild_locs[key].append(entry)

    # Build complete evolution graph from compiled a/0/1/9 + a/0/6/5[1017] Mega table + a/1/2/4 Egg Moves
    evo_out: dict[int, list[str]] = defaultdict(list)
    evo_in: dict[int, list[str]] = defaultdict(list)
    pidx_to_meta: dict[int, tuple[int, str, int]] = {}

    n124_rx = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/1/2/4')])
    egg_moves_by_sp: dict[int, list[int]] = {}
    for esid in range(1, len(n124_rx.files)):
        eraw = bytes(n124_rx.files[esid])
        if len(eraw) >= 2:
            ecnt = struct.unpack_from('<H', eraw, 0)[0]
            if ecnt > 0 and 2 + ecnt * 2 <= len(eraw):
                egg_moves_by_sp[esid] = list(struct.unpack_from(f'<{ecnt}H', eraw, 2))

    # Identify all valid playable species & forms from personal NARC (a/0/1/6)
    dex_entries_list: list[tuple[int, int, str, int]] = []  # (pidx, sid, name, form)
    seen_pidx = set()
    for sid in range(1, len(lut.species_names)):
        if 650 <= sid <= 709:  # Exclude Egg, Bad Egg, and Pokéstar Studios movie props
            continue
        nm = lut.species_names[sid]
        if not nm or nm.startswith('-') or nm == 'Egg':
            continue
        p0 = get_personal_entry_idx(n016_rx, sid, 0)
        if p0 < len(n016_rx.files) and p0 not in seen_pidx:
            pr0 = read_personal(bytes(n016_rx.files[p0]))
            bst0 = pr0['hp'] + pr0['atk'] + pr0['def'] + pr0['spa'] + pr0['spd'] + pr0['spe']
            if bst0 >= 150:
                seen_pidx.add(p0)
                dex_entries_list.append((p0, sid, nm, 0))
                pidx_to_meta[p0] = (sid, nm, 0)
                # Alternate forms (byte 0x20 of personal entry is form_count in Gen 5)
                raw0 = bytes(n016_rx.files[p0])
                fc = raw0[0x20] if len(raw0) > 0x20 else 1
                for fm in range(1, fc):
                    pf = get_personal_entry_idx(n016_rx, sid, fm)
                    if pf < len(n016_rx.files) and pf not in seen_pidx:
                        prf = read_personal(bytes(n016_rx.files[pf]))
                        bstf = prf['hp'] + prf['atk'] + prf['def'] + prf['spa'] + prf['spd'] + prf['spe']
                        if bstf >= 150:
                            seen_pidx.add(pf)
                            dex_entries_list.append((pf, sid, nm, fm))
                            pidx_to_meta[pf] = (sid, nm, fm)

    # Decode a/0/1/9 evolutions for all pidx (both readable strings & structured graph edges for visual evo trees!)
    evo_edges_js: dict[str, list] = defaultdict(list)
    seen_evo_edge: set[tuple[int, int]] = set()
    for pidx, (sid, nm, fm) in pidx_to_meta.items():
        if (sid, fm) in mega_by_key:
            continue  # Mega/Primal/Ultra forms are in-battle transformations and never evolve further!
        if pidx >= len(n019_rx.files):
            continue
        raw = bytes(n019_rx.files[pidx])
        slots_list = list(struct.unpack_from('<HHH', raw, slot) for slot in range(0, len(raw) - 5, 6))
        # Boundless Black 2 engine injects Eevee's 8th evolution (Water Stone -> Vaporeon) in bb2_load_evo_entries
        if sid == 133 and fm == 0:
            slots_list.append((8, 84, 134))
        src_disp = _form_disp_name(sid, nm, fm)
        for m, param, tw in slots_list:
            if m == 0 and tw == 0:
                continue
            tsid, tfm = decode_evo_target(tw, fm, n016_rx)
            if tsid <= 0 or tsid >= len(lut.species_names):
                continue
            tnm = lut.species_names[tsid]
            tgt_disp = _form_disp_name(tsid, tnm, tfm)
            cond_lbl, cond_item = format_evo_cond(m, param, lut)
            s_out = f'{cond_lbl} → {tgt_disp}'
            if s_out not in evo_out[pidx]:
                evo_out[pidx].append(s_out)
            tpidx = get_personal_entry_idx(n016_rx, tsid, tfm)
            s_in = f'Evolves from {src_disp}'
            if s_in not in evo_in[tpidx]:
                evo_in[tpidx].append(s_in)
            if tpidx in pidx_to_meta and tpidx != pidx and (pidx, tpidx) not in seen_evo_edge:
                seen_evo_edge.add((pidx, tpidx))
                ik = ''
                if cond_item:
                    ik = norm_key(cond_item)
                    referenced_items_norm.add(ik)
                    get_item_icon(cond_item)
                evo_edges_js[str(pidx)].append([tpidx, cond_lbl, ik, 0])

    # Link all Mega / Primal / Ultra evolutions into the evolution graph using their exact required base form (u0)
    for mr in mega_records:
        msid, mfm, mbase_fm = mr['species_id'], mr['form'], mr.get('u0', 0)
        mp0 = get_personal_entry_idx(n016_rx, msid, mbase_fm)
        mpf = get_personal_entry_idx(n016_rx, msid, mfm)
        base_nm = _form_disp_name(msid, lut.species_names[msid], mbase_fm)
        stone_nm = lut.item_names[mr['item_id']]
        m_disp = mega_display_name(lut.species_names[msid], stone_nm)
        get_item_icon(stone_nm)
        referenced_items_norm.add(norm_key(stone_nm))
        s_out = f'Mega Evolves → {m_disp} (Hold {stone_nm})'
        s_in = f'Mega Evolution of {base_nm} (Hold {stone_nm})'
        if s_out not in evo_out[mp0]:
            evo_out[mp0].append(s_out)
        if s_in not in evo_in[mpf]:
            evo_in[mpf].append(s_in)
        if mp0 in pidx_to_meta and mpf in pidx_to_meta and (mp0, mpf) not in seen_evo_edge:
            seen_evo_edge.add((mp0, mpf))
            evo_edges_js[str(mp0)].append([mpf, f'Hold {stone_nm}', norm_key(stone_nm), 1])

    # Compact Move Metadata table for JS Pokédex datasheet renderer (move_id -> [name, type_idx, cat, bp, acc])
    move_meta_js: dict[int, list] = {}
    for mid in range(1, len(n021_rx.files)):
        if mid >= len(lut.move_names):
            break
        md = read_move(bytes(n021_rx.files[mid]))
        move_meta_js[mid] = [lut.move_names[mid], md['type'], md['category'], md['power'], md['accuracy']]

    # (n002_dex, dex_desc_442, dex_cat_464, item_desc_63, ab_names_374, ab_desc_375, move_desc_402, _clean_rom_desc decoded above)
    # Enrich MOVES JS table: mid -> [name, type, cat, bp, acc, pp, desc, vol2_note, tm_label, priority]
    tm_label_by_mid: dict[int, str] = {t['mid']: f'TM{t["num"]:02d}' for t in tm_entries}
    for mid in list(move_meta_js.keys()):
        md = read_move(bytes(n021_rx.files[mid]))
        mdesc = _clean_rom_desc(move_desc_402[mid]) if mid < len(move_desc_402) else ''
        move_meta_js[mid] = [
            lut.move_names[mid], md['type'], md['category'], md['power'], md['accuracy'], md['pp'],
            mdesc, vol2_move_notes.get(mid, ''), tm_label_by_mid.get(mid, ''), md['priority'],
        ]

    # Build ABILITIES_DB (norm_key -> [displayName, desc])
    abilities_db_js: dict[str, list[str]] = {}
    for aid in range(1, min(len(ab_names_374), len(ab_desc_375))):
        anm = _clean_rom_desc(ab_names_374[aid])
        if anm and not anm.startswith('-'):
            ak = norm_key(anm)
            if not ak:
                continue
            desc_s = _clean_rom_desc(ab_desc_375[aid])
            if ak in abilities_db_js and desc_s and desc_s not in abilities_db_js[ak][1]:
                abilities_db_js[ak] = [anm, f"{abilities_db_js[ak][1]} / {desc_s}"]
            else:
                abilities_db_js[ak] = [anm, desc_s]

    # Build ITEMS_DB (norm_key -> [name, vol2Price, basePrice, desc, sources, tmMid, megaPidx])
    n024_bs = ndspy.narc.NARC(rom_base.getFileByName('a/0/2/4'))
    item_sources_map: dict[str, list[str]] = defaultdict(list)
    def _add_item_src(iname: str, src: str) -> None:
        ik = norm_key(iname)
        referenced_items_norm.add(ik)
        if src and src not in item_sources_map[ik]:
            item_sources_map[ik].append(src)
        # Keep ROM name (`Darkness Scroll`) synced with guide prose (`Scroll of Darkness`)
        _alias_map = {'scrollofdarkness': 'darknessscroll', 'darknessscroll': 'scrollofdarkness'}
        if ik in _alias_map:
            ak = _alias_map[ik]
            referenced_items_norm.add(ak)
            if src and src not in item_sources_map[ak]:
                item_sources_map[ak].append(src)
    def _short_req_tag(req: str) -> str:
        r = (req or '').strip()
        if not r or r.lower() == 'anytime':
            return ''
        if re.search(r'after the champion', r, re.I):
            return 'Post-Game'
        m_b = re.search(r'(\d+)\s*badges?', r, re.I)
        if m_b:
            return f'{m_b.group(1)} Badges'
        r = re.sub(r'\s*\([^)]*\)', '', r).strip()
        return r[:20]

    def _condense_key_item_sources(cat_icon: str, where: str, req: str) -> list[str]:
        """Turn verbose prose item locations into crisp, short clickable chips with full details in tooltip."""
        w = ' '.join((where or '').split()).strip().rstrip('.')
        req_tag = _short_req_tag(req)
        full_tip = w + (f' ({req})' if req else '')
        out: list[str] = []

        # Special high-frequency multi-venue patterns
        if 'The doctor, World Tournament grounds: vitamins' in w:
            for lbl in ['🛒 PWT Grounds — Doctor', '🏛 BP Exchange', '🛒 Mall Nine', '🛒 Goldenrod Dept. 4F']:
                out.append(f'{lbl}||{full_tip}')
            return out

        m_vet = re.match(r'^The Veteran, World Tournament grounds, or Goldenrod Dept\. Store 3F, (₽[\d,]+)', w, re.I)
        if m_vet:
            pr = m_vet.group(1)
            out.append(f'🛒 PWT Grounds ({pr})||{full_tip}')
            out.append(f'🛒 Goldenrod Dept. 3F ({pr})||{full_tip}')
            return out

        m_rem = re.match(r'^From the reminder girl, World Tournament grounds, (₽[\d,]+)', w, re.I)
        if m_rem:
            return [f'🛒 PWT Grounds ({m_rem.group(1)})||{full_tip}']

        m_evo = re.match(r"^Driftveil's market, the independent clerk, or Goldenrod Dept\. Store 5F, (₽[\d,]+)", w, re.I)
        if m_evo:
            pr = m_evo.group(1)
            out.append(f'🛒 Driftveil Market ({pr})||{full_tip}')
            out.append(f'🛒 Goldenrod Dept. 5F ({pr})||{full_tip}')
            return out

        m_bpevo = re.match(r"^BP exchange, (\d+ BP) \(World Tournament lobby or Battle Subway\); or Driftveil's market or Goldenrod Dept\. Store 5F, (₽[\d,]+)", w, re.I)
        if m_bpevo:
            bp, pr = m_bpevo.group(1), m_bpevo.group(2)
            return [
                f'🏛 PWT / Subway ({bp})||{full_tip}',
                f'🛒 Driftveil Market ({pr})||{full_tip}',
                f'🛒 Goldenrod Dept. 5F ({pr})||{full_tip}',
            ]

        m_bp = re.match(r'^BP exchange, (\d+ BP) \(World Tournament lobby or Battle Subway\)', w, re.I)
        if m_bp:
            return [f'🏛 PWT / Subway ({m_bp.group(1)})||{full_tip}']

        m_sonia = re.match(r'^Sonia, in Shopping Mall Nine, (₽[\d,]+)', w, re.I)
        if m_sonia:
            return [f'{cat_icon} Mall Nine — Sonia ({m_sonia.group(1)})||{full_tip}']

        m_m9 = re.match(r'^Shopping Mall Nine, (₽[\d,]+)', w, re.I)
        if m_m9:
            return [f'{cat_icon} Mall Nine ({m_m9.group(1)})||{full_tip}']

        m_skull = re.match(r"^Driftveil City's market, (?:a former Team Skull Grunt|the Kalos Veteran), (₽[\d,]+)", w, re.I)
        if m_skull:
            return [f'{cat_icon} Driftveil Market ({m_skull.group(1)})||{full_tip}']

        if w.startswith('Abyssal Ruins 1F'):
            return [f'{cat_icon} Abyssal Ruins 1F (Dive · Post-Game)||{full_tip}']

        if w.startswith('The flying shadows on Driftveil Drawbridge'):
            return [
                f'{cat_icon} Driftveil Drawbridge (Shadows)||{full_tip}',
                f'{cat_icon} Marvelous Bridge (Post-Game)||{full_tip}',
            ]

        if w.startswith('Unova PokéMarts (3+ Badges'):
            return [
                f'🛒 Unova PokéMarts (3+ Badges · ₽10k)||{full_tip}',
                f'🛒 PWT Grounds — Reminder Girl||{full_tip}',
            ]

        if w.startswith('Flower Paradise, where Shaymin rested'):
            return [
                f'{cat_icon} Flower Paradise (Post-Game)||{full_tip}',
                f'{cat_icon} Striaton / Goldenrod Flower Shop||{full_tip}',
            ]

        # Generic concise condenser for all remaining single-source key items / Mega Stones / Form Items
        s = w
        # Strip secondary instructional sentences without splitting on abbreviations like Mt., St., Dept., Prof.
        s = re.split(r'(?<!\bMt)(?<!\bSt)(?<!\bMr)(?<!\bDr)(?<!\bDept)(?<!\bProf)\.\s+', s, maxsplit=1)[0].strip()
        # Clean common verbose phrasing into crisp map/NPC references
        _repls = [
            (r"World Tournament grounds", "PWT Grounds"),
            (r"World Tournament lobby", "PWT Lobby"),
            (r"Goldenrod Dept\. Store", "Goldenrod Dept."),
            (r"Shopping Mall Nine", "Mall Nine"),
            (r"Driftveil City's market", "Driftveil Market"),
            (r"Driftveil's market", "Driftveil Market"),
            (r"Castelia's secret Game Corner\s*\([^)]*\)", "Castelia Game Corner"),
            (r",?\s*once it thaws", ""),
            (r",?\s*on your first visit", ""),
            (r",?\s*at the hero's homecoming in ", " — "),
            (r",?\s*after (?:his|her|their) battle in ", " — "),
            (r",?\s*while an? ([^,]+?) follows you", r" (\1)"),
            (r",?\s*with ([^,]+?) (?:in your party|following you)", r" (\1)"),
            (r"^A Pokémon Breeder in ", "Breeder — "),
            (r"^The doorman of ", ""),
            (r"^The ", ""),
            (r", by Surf$", " (Surf)"),
            (r", lower floor$", " B1F"),
            (r"\(Surf and Waterfall\)", "(Surf/Waterfall)"),
            (r"in Juniper's lab", "Juniper's Lab"),
            (r"at the Aspertia lookout", "Aspertia Lookout"),
            (r", in ", " — "),
            (r", at ", " — "),
        ]
        for pat, rep in _repls:
            s = re.sub(pat, rep, s, flags=re.I)
        s = re.sub(r'\s+', ' ', s).strip(' ,;—')
        # Append short badge tag only if concise & adds context
        if req_tag and req_tag.lower() not in s.lower() and len(s) + len(req_tag) + 3 <= 46:
            s = f'{s} ({req_tag})'
        if len(s) > 48:
            # Trim cleanly at a natural boundary
            cut = s[:46].rsplit(' ', 1)[0].rstrip(' ,;—(')
            s = cut + '…'
        return [f'{cat_icon} {s}||{full_tip}']

    _STD_TIER_META = {
        0: ('0+ Badges', 'Aspertia'),
        1: ('1+ Badges', 'Virbank'),
        2: ('3+ Badges', 'Nimbasa'),
        3: ('5+ Badges', 'Mistralton'),
        4: ('7+ Badges', 'Opelucid'),
        5: ('8 Badges', 'League'),
    }
    _std_mart_tiers: dict[str, list[int]] = defaultdict(list)
    _std_mart_names: dict[str, str] = {}
    for mid in sorted(MART_LABELS.keys()):
        mlbl = MART_LABELS[mid]
        for _iid, it, _mv_nm, _pr in read_rom_mart_items(mid):
            if mid in _STD_TIER_META:
                ik_m = norm_key(it)
                referenced_items_norm.add(ik_m)
                _std_mart_names[ik_m] = it
                if mid not in _std_mart_tiers[ik_m]:
                    _std_mart_tiers[ik_m].append(mid)
            else:
                _add_item_src(it, f'🛒 {mlbl} (PokéMart #{mid})')
    for ik_m, tiers in _std_mart_tiers.items():
        tiers.sort()
        inm_m = _std_mart_names[ik_m]
        if len(tiers) == 1:
            t0 = tiers[0]
            mlbl = MART_LABELS[t0]
            _add_item_src(inm_m, f'🛒 {mlbl} (PokéMart #{t0})')
        else:
            full_t = 'Standard Unova PokéMarts: ' + ', '.join(MART_LABELS.get(t, f'Tier {t}') for t in tiers)
            b0, c0 = _STD_TIER_META[tiers[0]]
            _, c1 = _STD_TIER_META[tiers[-1]]
            if 5 in tiers:
                _add_item_src(inm_m, f'🛒 PokéMarts ({b0} · {c0}+)||{full_t}')
            else:
                _add_item_src(inm_m, f'🛒 PokéMarts ({c0}–{c1})||{full_t}')
    for trainer in tr_routes:
        if trainer.get('victory_item'):
            _add_item_src(trainer['victory_item'], f"🏆 {trainer['name']} · {trainer.get('victory_location', 'Route battle')}")
    for it in items_all:
        kind = 'Hidden' if 'hidden' in str(it.get('kind', '')).lower() else 'Pickup'
        qty = f' ×{it["new_qty"]}' if int(it.get('new_qty', 1)) > 1 else ''
        _add_item_src(it['new_item'], f'🎒 {kind}: {it.get("zone", "")}{qty}')
    for g in grottos_all:
        vis_items = list(dict.fromkeys(g['visible_items']))
        hid_items = list(dict.fromkeys(g['hidden_items']))
        vis_set = set(vis_items)
        hid_set = set(hid_items)
        for it in dict.fromkeys(vis_items + hid_items):
            in_v = it in vis_set
            in_h = it in hid_set
            tag = 'Visible & Hidden' if (in_v and in_h) else ('Visible' if in_v else 'Hidden')
            _add_item_src(it, f'🌿 Hidden Grotto #{g["grotto_id"]} ({g["name"]}, {tag})')
    for mm in maps_manifest:
        _map_item_kinds: dict[str, dict] = {}
        for p in mm.get('pins', []):
            if p.get('its'):
                for _bl, bit in p['its']:
                    if bit:
                        ik_p = norm_key(bit)
                        rec = _map_item_kinds.setdefault(ik_p, {'name': bit, 'vis': False, 'hid': False, 'later': []})
                        rec['vis'] = True
            elif p.get('it'):
                bit = p['it']
                ik_p = norm_key(bit)
                rec = _map_item_kinds.setdefault(ik_p, {'name': bit, 'vis': False, 'hid': False, 'later': []})
                if p['k'] == 'later':
                    hm = str(p.get('hm') or '').strip()
                    if hm and hm not in rec['later']:
                        rec['later'].append(hm)
                elif p['k'] == 'hidden':
                    rec['hid'] = True
                else:
                    rec['vis'] = True
        for rec in _map_item_kinds.values():
            if rec['vis'] and rec['hid']:
                _add_item_src(rec['name'], f'🗺 {mm["title"]} (Visible & Hidden)')
            elif rec['vis']:
                _add_item_src(rec['name'], f'🗺 {mm["title"]}')
            elif rec['hid']:
                _add_item_src(rec['name'], f'🗺 {mm["title"]} [Hidden]')
            for hm in rec['later']:
                if not rec['vis'] and not rec['hid']:
                    _add_item_src(rec['name'], f'🗺 {mm["title"]} [Later: {hm}]')
    mega_pidx_by_item: dict[str, int] = {}
    for mr in mega_records:
        inm = lut.item_names[mr['item_id']] if mr['item_id'] < len(lut.item_names) else ''
        if inm:
            ik = norm_key(inm)
            referenced_items_norm.add(ik)
            mega_pidx_by_item[ik] = get_personal_entry_idx(n016_rx, mr['species_id'], mr['form'])
    tm_mid_by_item: dict[str, int] = {norm_key(t['item']): t['mid'] for t in tm_entries}
    # Pre-register all wild held items from a/0/1/6 so clicking any wild held item opens its Item Modal!
    for _pidx_w in pidx_to_meta:
        _rw = bytes(n016_rx.files[_pidx_w])
        if len(_rw) >= 18:
            for _wi_id in struct.unpack_from('<HHH', _rw, 12):
                if 0 < _wi_id < len(lut.item_names):
                    _wnm = lut.item_names[_wi_id]
                    if _wnm and _wnm != 'None' and not _wnm.startswith('-'):
                        referenced_items_norm.add(norm_key(_wnm))
    # Also index official Mega Stones, Form Items, Tools, Costumes, Battle/Stat/Evo Items into ITEMS_DB & build Appendix G!
    _KI_CAT_META = [
        ('Mega Stones',             'mega',   '💎 MEGA STONE',     '#92400e', '#fef3c7'),
        ('Form Items',              'form',   '🔮 FORM ITEM',      '#6d28d9', '#ede9fe'),
        ('Tools',                   'tool',   '🗝 KEY TOOL',       '#1d4ed8', '#dbeafe'),
        ('Cosplay Pikachu Costumes','tool',   '👗 COSTUME',        '#be185d', '#fce7f3'),
        ('Evolution Items',         'evo',    '🧬 EVO ITEM',       '#0f766e', '#ccfbf1'),
        ('Battle Items',            'battle', '⚔ BATTLE ITEM',     '#b91c1c', '#fee2e2'),
        ('Stat Items',              'stat',   '💊 STAT / TRAINING','#166534', '#dcfce7'),
    ]
    key_item_rows: list[str] = []
    key_item_ids: set[str] = set()
    ki_counts: dict[str, int] = defaultdict(int)
    for _sec_nm, _ckey, _clbl, _ccol, _cbg in _KI_CAT_META:
        for _ki_idx, _kr in enumerate(_official_extras.get('key_items', {}).get(_sec_nm, [])):
            _inm = _kr['name']
            _iwhere = _kr['where']
            _ireq = _kr.get('req', '')
            _ik = norm_key(_inm)
            _cat_ic = _clbl.split(' ', 1)[0]
            for _csrc in _condense_key_item_sources(_cat_ic, _iwhere, _ireq):
                _add_item_src(_inm, _csrc)
            _ic = item_img_tag(_inm)
            _q = f'{_inm} {_iwhere} {_ireq} {_sec_nm} {_clbl}'.lower()
            _trk_id = f'ki_app:{_ckey}:{_ik}'
            ki_counts[_ckey] += 1
            key_item_ids.add(_ik)
            _ki_id_attr = f' id="ki-{html.escape(_ik)}"'
            key_item_rows.append(
                f'<article class="ki-card clk-card"{_ki_id_attr} data-item-link="{html.escape(_ik)}" data-kcat="{_ckey}" data-q="{html.escape(_q)}">'
                f'<div class="ki-top">'
                f'<div class="ki-nm-wrap">{_ic}<b class="ki-nm">{html.escape(_inm)}</b></div>'
                f'<label class="trk-pill-lbl trk-pill-sm trk-cb-only" onclick="event.stopPropagation()" title="Mark item as obtained" aria-label="Mark item obtained">'
                f'<input type="checkbox" class="trk-cb" data-trk="{html.escape(_trk_id)}"></label>'
                f'</div>'
                f'<div class="ki-tags">'
                f'<span class="pill" style="background:{_cbg};color:{_ccol}">{_clbl}</span>'
                f'<span class="ki-req">{html.escape(_ireq or "Anytime")}</span>'
                f'</div>'
                f'<div class="ki-where">{html.escape(_iwhere)}</div>'
                f'</article>'
            )

    _CURATED_ICONS = ('💎', '🔮', '🗝', '👗', '🧬', '⚔', '💊')
    def _norm_zone_text(s: str) -> str:
        t = (s or '').split('||', 1)[0].strip().lower()
        t = t.replace('’', "'").replace('‘', "'")
        t = re.sub(r'^[^\w]+', '', t)
        t = re.sub(r'^(?:pickup|hidden|mart|pokémarts?)\s*:\s*', '', t)
        t = re.sub(r'\s*\[(?:hidden|later:[^\]]*)\]', '', t)
        t = re.sub(r'\s*\(visible\s*&\s*hidden\)', '', t)
        t = re.sub(r'\s*[×x]\s*\d+\s*$', '', t)
        t = re.split(r'\s*[—–(,:·]', t, maxsplit=1)[0].strip()
        t = re.sub(r"'s\b", '', t)
        t = re.sub(r'\s+(?:b?\d+f|inner|outer|grounds|lobby|ruins|beach|runway)\s*$', '', t)
        return re.sub(r'\s+', ' ', t).strip()

    def _zone_mentioned(base_z: str, chip: str) -> bool:
        if len(base_z) < 4:
            return False
        hay = (chip or '').lower().replace('’', "'").replace('‘', "'")
        hay = re.sub(r"'s\b", '', hay)
        hay = re.sub(r'\s+', ' ', hay)
        return bool(re.search(rf'(?<![a-z0-9]){re.escape(base_z)}(?![a-z0-9])', hay))

    def _dedupe_item_sources(srcs: list[str]) -> list[str]:
        if len(srcs) <= 1:
            return list(srcs)
        # Pass A: Curated key-item/Mega Stone/Form Item/Costume chips absorb redundant bare 🗺 / 🎒 chips for the same zone
        cur_chips = [s for s in srcs if s and s[0] in _CURATED_ICONS]
        step1: list[str] = []
        for s in srcs:
            if cur_chips and s and s[0] in ('🗺', '🎒'):
                bz = _norm_zone_text(s)
                if any(_zone_mentioned(bz, c) for c in cur_chips):
                    continue
            step1.append(s)

        # Pass B: Merge 🎒 Pickup:/Hidden: with matching 🗺 <map_title> for the same base zone & hidden-ness
        bag_entries: list[tuple[int, bool, str, str]] = []  # (idx, is_hidden, qty, base_zone)
        map_entries: list[tuple[int, bool, bool, str, str]] = []  # (idx, is_hidden, is_both, body, base_zone)
        for idx, s in enumerate(step1):
            if s.startswith('🎒 '):
                is_hid = s.startswith('🎒 Hidden:')
                qm = re.search(r'\s*(×\d+)\s*$', s)
                qty = qm.group(1) if qm else ''
                bag_entries.append((idx, is_hid, qty, _norm_zone_text(s)))
            elif s.startswith('🗺 '):
                is_both = '(Visible & Hidden)' in s
                is_hid = '[Hidden]' in s
                body = s[2:].strip()
                body = re.sub(r'\s*\[Hidden\]\s*$', '', body).strip()
                map_entries.append((idx, is_hid, is_both, body, _norm_zone_text(s)))

        drop_idx: set[int] = set()
        replace_map: dict[int, str] = {}
        for b_idx, b_hid, b_qty, b_zone in bag_entries:
            if len(b_zone) < 4:
                continue
            matches = [me for me in map_entries if me[4] == b_zone and (me[2] or me[1] == b_hid)]
            if not matches:
                continue
            # Prefer upgrading matching map chip(s) with Pickup/Hidden prefix & quantity, dropping generic 🎒 chip
            drop_idx.add(b_idx)
            for m_idx, m_hid, m_both, m_body, _ in matches:
                kind_lbl = 'Pickup & Hidden' if m_both else ('Hidden' if b_hid else 'Pickup')
                clean_body = re.sub(r'\s*\(Visible\s*&\s*Hidden\)\s*$', '', m_body).strip()
                hm_m = re.search(r'(\s*\[Later:[^\]]+\])\s*$', clean_body)
                hm_suf = hm_m.group(1) if hm_m else ''
                if hm_m:
                    clean_body = clean_body[:hm_m.start()].strip()
                qty_suf = f' {b_qty}' if b_qty else ''
                replace_map[m_idx] = f'🎒 {kind_lbl}: {clean_body}{qty_suf}{hm_suf}'

        step2 = [replace_map.get(i, s) for i, s in enumerate(step1) if i not in drop_idx]

        # Pass B2: If an item has both 🎒 Pickup: <exact> and 🎒 Hidden: <exact> for the same map, combine them
        pickup_by_key: dict[str, tuple[int, str]] = {}
        drop2: set[int] = set()
        rep2: dict[int, str] = {}
        for i, s in enumerate(step2):
            if s.startswith('🎒 Pickup: '):
                rest = s[len('🎒 Pickup: '):].strip()
                pickup_by_key[_norm_zone_text(s)] = (i, rest)
        for i, s in enumerate(step2):
            if s.startswith('🎒 Hidden: '):
                zk = _norm_zone_text(s)
                if zk in pickup_by_key:
                    p_idx, p_rest = pickup_by_key[zk]
                    h_rest = s[len('🎒 Hidden: '):].strip()
                    if p_rest == h_rest:
                        rep2[p_idx] = f'🎒 Pickup & Hidden: {p_rest}'
                        drop2.add(i)
        step3 = [rep2.get(i, s) for i, s in enumerate(step2) if i not in drop2]

        # Pass C: Curated 🛒 Unova PokéMarts absorbs redundant 🛒 PokéMarts / standard-tier 🛒 Mart: chips
        has_curated_unova_mart = any(s.startswith('🛒 Unova PokéMarts') for s in step3)
        out: list[str] = []
        seen: set[str] = set()
        for s in step3:
            if has_curated_unova_mart and (s.startswith('🛒 PokéMarts (') or s.startswith('🛒 Mart: Unlimited Evo Stones')):
                continue
            if s not in seen:
                seen.add(s)
                out.append(s)
        return out

    items_db_js: dict[str, list] = {}
    for iid in range(1, len(lut.item_names)):
        inm = lut.item_names[iid]
        if not inm or inm.startswith('-'):
            continue
        ik = norm_key(inm)
        if ik not in referenced_items_norm and iid not in tm_move_map:
            continue
        pr_rx = struct.unpack_from('<H', n024_rx.files[iid], 0)[0] * 10 if iid < len(n024_rx.files) else 0
        pr_bs = struct.unpack_from('<H', n024_bs.files[iid], 0)[0] * 10 if iid < len(n024_bs.files) else pr_rx
        idesc = _clean_rom_desc(item_desc_63[iid]) if iid < len(item_desc_63) else ''
        # Ensure item icon is cached for modal display
        get_item_icon(inm)
        dedup_srcs = _dedupe_item_sources(item_sources_map.get(ik, []))
        items_db_js[ik] = [
            inm, pr_rx, pr_bs, idesc, dedup_srcs[:12],
            tm_mid_by_item.get(ik, 0), mega_pidx_by_item.get(ik, 0),
        ]

    # Build Appendix H HTML: All 6 Hidden Secrets, Ultra Warp Ride (4 Grades / 120 Pokémon), 7 Battle Venues, and Optional Wii Utilities!
    _SECRET_SPR_MAP = [
        ('Shiny Hisuian Zorua', 'Zorua', 1, True),
        ('Shiny Tyranitar', 'Tyranitar', 0, True),
        ('Shiny Musharna', 'Musharna', 0, True),
        ('Cosplay Pikachu', 'Pikachu', 1, False),
        ('Original Cap Pikachu', 'Pikachu', 7, False),
        ('Shiny Johto starter', 'Totodile', 0, True),
    ]
    _secret_cards_html: list[str] = []
    for _si_idx, _sc in enumerate(_official_extras.get('secrets', [])):
        _sp_nm, _sp_fm, _sp_sh = 'Pikachu', 0, False
        for _pref, _sn, _sf, _ssh in _SECRET_SPR_MAP:
            if _sc['title'].lower().startswith(_pref.lower()):
                _sp_nm, _sp_fm, _sp_sh = _sn, _sf, _ssh
                break
        _sp_pidx = _safe_pidx(_sp_nm, _sp_fm)
        _sp_k = mon_sprite_key(_sp_nm, _sp_fm)
        if _sp_sh and _sp_k and _sp_k in rom_mon_shiny_b64:
            _sp_img = f'<img class="sec-spr" src="{rom_mon_shiny_b64[_sp_k]}" width="96" height="96" alt="{html.escape(_sc["title"])}">'
        else:
            _sp_img = mon_img_tag(_sp_nm, _sp_fm, '', 'sec-spr', _sc['title'])
        _needs_b = f'<span class="sec-needs">🏆 {html.escape(_sc["needs"])}</span>' if _sc.get('needs') else '<span class="sec-needs sec-story">★ Story</span>'
        _trig_h = f'<div class="sec-trig"><b>How to Trigger:</b> {html.escape(_sc["trigger"])}</div>' if _sc.get('trigger') else ''
        _sec_trk = f'secret:{_si_idx}:{norm_key(_sc["title"])}'
        _secret_cards_html.append(
            f'<article class="sec-card" data-dex="{_sp_pidx}">'
            f'<div class="sec-card-top">'
            f'{_sp_img}'
            f'<div class="sec-card-meta">'
            f'<div class="sec-card-hdr"><b>{html.escape(_sc["title"])}</b>{_needs_b}</div>'
            f'<div class="sec-where">📍 {html.escape(_sc["where"])}</div>'
            f'{_trig_h}'
            f'</div>'
            f'<label class="trk-pill-lbl trk-pill-sm trk-cb-only" onclick="event.stopPropagation()" title="Mark secret discovered" aria-label="Mark secret discovered">'
            f'<input type="checkbox" class="trk-cb" data-trk="{html.escape(_sec_trk)}" data-trk-also="mon:{_sp_pidx}"></label>'
            f'</div></article>'
        )

    _WARP_COLORS = ['#1d4ed8', '#7c3aed', '#d97706', '#dc2626']
    _warp_cards_html: list[str] = []
    for _wi, _wg in enumerate(_official_extras.get('warp_ride', [])):
        _wcol = _WARP_COLORS[_wi % len(_WARP_COLORS)]
        _pool_blocks: list[str] = []
        for _wp in _wg.get('pools', []):
            _chips = []
            _WR_ROM_ALIAS = {'Blacephalon': 'Blacphalon', 'Fezandipiti': 'Fezandipti', 'Walking Wake': 'WalkngWake', 'Iron Boulder': 'IronBouldr', 'Gouging Fire': 'GougngFire', 'Raging Bolt': 'RagingBolt', 'Iron Leaves': 'IronLeaves'}
            for _mnm in _wp.get('mons', []):
                _rnm = _WR_ROM_ALIAS.get(_mnm, _mnm)
                _mpidx = _safe_pidx(_rnm, 0)
                _mimg = mon_img_tag(_rnm, 0, '', '', _mnm)
                _chips.append(
                    f'<span class="wr-chip clk-inline" data-dex="{_mpidx}">'
                    f'{_mimg}<span>{html.escape(_mnm)}</span></span>'
                )
            _pnote = f'<div class="wr-pnote">{html.escape(_wp["note"])}</div>' if _wp.get('note') else ''
            _plbl = f'<div class="wr-plbl">{html.escape(_wp["label"])} ({len(_chips)})</div>' if _wp.get('label') else ''
            _pool_blocks.append(f'{_plbl}{_pnote}<div class="wr-chips">{"".join(_chips)}</div>')
        _warp_cards_html.append(
            f'<div class="wr-card" style="border-top:4px solid {_wcol}">'
            f'<div class="wr-hdr"><b style="color:{_wcol}">🌌 {html.escape(_wg["grade"])}</b><span>{html.escape(_wg["subtitle"])}</span></div>'
            f'{"".join(_pool_blocks)}</div>'
        )

    _venue_cards_html: list[str] = []
    for _ven in _official_extras.get('venues', []):
        _vdesc = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', html.escape(_ven['desc']))
        _venue_cards_html.append(
            f'<div class="ven-card">'
            f'<div class="ven-hdr"><b>{html.escape(_ven["name"])}</b><span>📍 {html.escape(_ven["loc"])}</span></div>'
            f'<div class="ven-when">🕒 {html.escape(_ven["when"])}</div>'
            f'<p class="ven-desc">{_vdesc}</p>'
            f'</div>'
        )

    _wii_items_html = ''.join(
        f'<div class="wii-item"><b>{html.escape(c["name"])}</b><span>{html.escape(c["where"])}</span></div>'
        for c in _official_extras.get('key_items', {}).get('Cheats', [])
    )

    # Compact TM Metadata table for JS (tm_idx -> [label, move_name, type_idx, move_id])
    tm_std_js = {b: [v[0], v[1], v[2], lut.move_id(v[1])] for b, v in bit_to_tm_std.items()}
    tm_ext_js = {b: [v[0], v[1], v[2], lut.move_id(v[1])] for b, v in bit_to_tm_ext.items()}
    dex_form_desc_idx: dict[tuple[int, int], int] = {}
    for _fsp, _ff0, _fcnt, _fbase in BB2_DEX_FORM_RUNS:
        for _fi in range(_fcnt):
            dex_form_desc_idx[(_fsp, _ff0 + _fi)] = 1109 + _fbase + _fi

    # Load curated all-game Pokédex entries (for full official entry + source game badge)
    # and canonical vanilla base-game baseline (Gen 1–5 -> Vanilla Black 2; Gen 6–9 -> Native-Gen Base Game)
    _curated_dex_path = REPO / 'data' / 'vol2' / 'pokedex_entries.json'
    _curated_dex_raw = (
        json.loads(_curated_dex_path.read_text(encoding='utf-8'))
        if _curated_dex_path.is_file() else {}
    )
    _curated_dex_sp = _curated_dex_raw.get('species', {})
    _curated_dex_forms = _curated_dex_raw.get('forms', {})
    _curated_dex_megas = _curated_dex_raw.get('megas', {})
    _van_base_path = REPO / 'research' / 'vanilla_base_baseline.json'
    _van_base_sp = (
        json.loads(_van_base_path.read_text(encoding='utf-8')).get('species', {})
        if _van_base_path.is_file() else {}
    )
    _TYPE_NAME_TO_IDX = {t: i for i, t in enumerate(TYPES)}
    def _resolve_nat_dex(sid: int, nm: str = '') -> int:
        return sid_to_nat.get(sid, sid)

    def get_dex_desc_and_cat(sid: int, fm: int, nm: str = '') -> tuple[str, str, str]:
        cat = ''
        if 1 <= sid <= 649 and sid < len(dex_cat_464):
            cat = dex_cat_464[sid]
        elif 710 <= sid <= 1085 and (sid - 60) < len(dex_cat_464):
            cat = dex_cat_464[sid - 60]
        cat = ' '.join(cat.replace('\n', ' ').split())
        if cat in ('-', '---', '-----'):
            cat = ''

        desc = ''
        src_game = ''
        nat = _resolve_nat_dex(sid, nm)
        if fm > 0:
            mcur = _curated_dex_megas.get(f'{nat}:{fm}') or _curated_dex_forms.get(f'{nat}:{fm}')
            if mcur and mcur.get('text_full'):
                desc = mcur['text_full']
                src_game = mcur.get('source_game', '')
        if not desc and fm > 0 and (sid, fm) in dex_form_desc_idx:
            di = dex_form_desc_idx[(sid, fm)]
            if di < len(dex_desc_442):
                desc = dex_desc_442[di]
        if not desc:
            cur = _curated_dex_sp.get(str(nat))
            if cur and cur.get('text_full'):
                desc = cur['text_full']
                src_game = cur.get('source_game', '')
            elif 1 <= sid <= 649 and sid < len(dex_desc_442):
                desc = dex_desc_442[sid]
            elif 710 <= sid <= 1085 and (sid + 23) < len(dex_desc_442):
                desc = dex_desc_442[sid + 23]
        desc = ' '.join(desc.replace('\n', ' ').split())
        if desc in ('-', '---', '-----'):
            desc = ''
        return desc, cat, src_game

    # Build compact JSON Pokédex array (1,406 playable species, regional forms & Megas with Shiny sprites + Pokédex entries!)
    dex_json_records = []
    for pidx, sid, nm, fm in dex_entries_list:
        pr = read_personal(bytes(n016_rx.files[pidx]))
        pb_bb2 = read_personal(bytes(n016_bs.files[pidx])) if pidx < len(n016_bs.files) else pr
        # Compare against Vanilla Black 2 (Gen 1–5) or Native-Gen Base Game (Gen 6–9 & Regional/Mega forms)!
        _nat = _resolve_nat_dex(sid, nm)
        full_nm = canonical_species_name(nm)
        _van_rec = None
        if fm == 0:
            _van_rec = _van_base_sp.get(f'{_nat}:0')
        else:
            _van_rec = _van_base_sp.get(f'{_nat}:{fm}')
            if not _van_rec and (norm_key(nm), fm) in REGIONAL_FORM_SLUGS:
                _van_rec = _van_base_sp.get(f'ident:{REGIONAL_FORM_SLUGS[(norm_key(nm), fm)]}')
            if not _van_rec and (sid, fm) in mega_by_key:
                _stone_nm = lut.item_names[mega_by_key[(sid, fm)]['item_id']]
                _slug_base = full_nm.lower().replace(' ', '-').replace('.', '').replace("'", '')
                if _stone_nm.endswith(' X'):
                    _van_rec = _van_base_sp.get(f'ident:{_slug_base}-mega-x')
                elif _stone_nm.endswith(' Y'):
                    _van_rec = _van_base_sp.get(f'ident:{_slug_base}-mega-y')
                else:
                    _van_rec = _van_base_sp.get(f'ident:{_slug_base}-mega')
        if _van_rec:
            pb = {
                'hp': _van_rec['hp'], 'atk': _van_rec['atk'], 'def': _van_rec['def'],
                'spa': _van_rec['spa'], 'spd': _van_rec['spd'], 'spe': _van_rec['spe'],
                'type1': _TYPE_NAME_TO_IDX.get(_van_rec['type1'], pb_bb2['type1']),
                'type2': _TYPE_NAME_TO_IDX.get(_van_rec['type2'], pb_bb2['type2']),
            }
            _van_abs = tuple(norm_key(_van_rec.get(k, '')) for k in ('ability1', 'ability2', 'ability_hidden'))
        else:
            pb = pb_bb2
            _van_abs = None
        bst_r = pr['hp'] + pr['atk'] + pr['def'] + pr['spa'] + pr['spd'] + pr['spe']
        bst_b = pb['hp'] + pb['atk'] + pb['def'] + pb['spa'] + pb['spd'] + pb['spe']
        t1, t2 = pr['type1'], pr['type2']
        retyped = {t1, t2} != {pb['type1'], pb['type2']}
        ab_names = [lut.ability_names[pr[k]] if pr[k] < len(lut.ability_names) else '—' for k in ('ability1', 'ability2', 'ability_hidden')]
        if _van_abs is not None:
            _rx_abs = tuple(norm_key('' if x in ('—', '--', '-') else x) for x in ab_names)
            ab_changed = _rx_abs != _van_abs
        else:
            ab_changed = any(pr[k] != pb_bb2[k] for k in ('ability1', 'ability2', 'ability_hidden'))
        stat_changed = any(pr[k] != pb[k] for k in ('hp', 'atk', 'def', 'spa', 'spd', 'spe'))
        is_changed = retyped or ab_changed or stat_changed

        # Complete compiled level-up learnset from a/0/1/8
        ls_pairs = []
        if pidx < len(n018_rx.files):
            raw_ls = bytes(n018_rx.files[pidx])
            base_mids = set()
            if pidx < len(n018_bs.files):
                raw_bs = bytes(n018_bs.files[pidx])
                for off in range(0, len(raw_bs) - 3, 4):
                    m_id, lv = struct.unpack_from('<HH', raw_bs, off)
                    if m_id == 0xFFFF and lv == 0xFFFF:
                        break
                    base_mids.add(m_id)
            for off in range(0, len(raw_ls) - 3, 4):
                m_id, lv = struct.unpack_from('<HH', raw_ls, off)
                if m_id == 0xFFFF and lv == 0xFFFF:
                    break
                if m_id in move_meta_js:
                    is_new = 1 if m_id not in base_mids else 0
                    ls_pairs.append([lv, m_id, is_new])

        # Complete TM01-TM95 compatibility bits from a/0/1/6[pidx] @ 0x28..0x37
        raw_p = bytes(n016_rx.files[pidx])
        tm_bits_std = []
        if len(raw_p) >= 0x38:
            for bit in range(95):
                if bit in bit_to_tm_std and (raw_p[0x28 + (bit // 8)] & (1 << (bit % 8))):
                    tm_bits_std.append(bit)
        # Complete TM96-TM125 compatibility from TML1 (a/0/2/5[1535])
        ext_mids = read_tml1_compat(tml1_raw, pidx, ext_tm_bit_map)
        tm_bits_ext = sorted(ext_tm_bit_map[m] for m in ext_mids if m in ext_tm_bit_map and ext_tm_bit_map[m] in bit_to_tm_ext)

        # Static / Gift / Ultra Space + Complete Wild & Grotto locations (with direct jump anchors!)
        def _attach_static_anchor(raw_s: str, sp_k: str, fm_i: int) -> str:
            if '||#' in raw_s:
                return raw_s
            head = raw_s.split('||', 1)[0]
            tip = raw_s.split('||', 1)[1] if '||' in raw_s else ''
            anc = ''
            # Form changes name the required tool before the dash.
            tool = norm_key(head.split(' — ', 1)[0])
            if tool in key_item_ids:
                anc = f'ki-{tool}'
            elif head.startswith(('🎁', '🥚')):
                _g_cands = gift_anchors_list_by_sp.get((sp_k, fm_i), [])
                if len(_g_cands) > 1:
                    _hl = (head + ' ' + tip).lower()
                    _best_anc = ''
                    for _ga, _gctx in _g_cands:
                        if any(tok in _hl and tok in _gctx for tok in ('bill', 'goldenrod', 'amanita', 'castelia', 'benga', 'alder', 'floccesy', 'az', 'ecruteak', 'shrine')):
                            _best_anc = _ga
                            break
                    anc = _best_anc or _g_cands[0][0]
                else:
                    anc = gift_anchor_by_sp.get((sp_k, fm_i)) or leg_anchor_by_sp.get((sp_k, fm_i)) or ''
            elif head.startswith('🌌'):
                anc = leg_anchor_by_sp.get((sp_k, fm_i)) or 'app-legends'
            elif head.startswith('💎') and 'Mega' in head:
                anc = 'app-megastones'
            else:
                anc = leg_anchor_by_sp.get((sp_k, fm_i)) or gift_anchor_by_sp.get((sp_k, fm_i)) or ''
            if not anc:
                # Match zone name prefix against rendered map titles
                z_cand = re.sub(r'^[^\w]+', '', head.split('—', 1)[0]).strip().lower()
                if z_cand in map_title_to_zid:
                    anc = f'zone-{map_title_to_zid[z_cand]}'
                else:
                    for m_ttl, m_zid in map_title_to_zid.items():
                        if len(z_cand) >= 5 and (z_cand in m_ttl or m_ttl.startswith(z_cand)):
                            anc = f'zone-{m_zid}'
                            break
            if not anc and any(w in head for w in ('Static', 'Wormhole', 'Form', 'Plate', 'Splicers', 'Unity', 'Solarizer', 'Lunarizer', 'Glass', 'Bottle', 'Gracidea', 'Meteorite', 'Evolve')):
                anc = leg_anchor_by_sp.get((sp_k, 0)) or 'app-legends'
            return f'{head}||{tip}||#{anc}' if anc else raw_s

        static_locs = [_attach_static_anchor(x, norm_key(nm), fm) for x in sp_static_locs.get((norm_key(nm), fm), [])]
        wild_locs = sp_wild_locs.get((norm_key(nm), fm), [])
        mega_info = mega_by_key.get((sid, fm))
        if mega_info:
            stone_nm = lut.item_names[mega_info['item_id']]
            stone_anc = f'ki-{norm_key(stone_nm)}' if norm_key(stone_nm) else 'app-megastones'
            mega_loc = f'💎 Mega Evolution — Hold {stone_nm} on {nm} in battle||||#{stone_anc}'
            if mega_loc not in static_locs:
                static_locs.insert(0, mega_loc)
        locs = static_locs + [w for w in wild_locs if w not in static_locs]
        # Bulbapedia-style Biology / Training / Breeding fields directly from compiled a/0/1/6[pidx]
        bio_info = [0, 0, 0, 0, 70, 0, 127, 20, 0, 0, '', []]
        if len(raw_p) >= 40:
            _cr = raw_p[8]
            _evy = struct.unpack_from('<H', raw_p, 10)[0]
            _it1, _it2, _it3 = struct.unpack_from('<HHH', raw_p, 12)
            _gr, _ec, _fr, _xg, _eg1, _eg2 = struct.unpack_from('<6B', raw_p, 18)
            _bx, _ht, _wt = struct.unpack_from('<HHH', raw_p, 34)
            _ev_lbls = ('HP', 'Atk', 'Def', 'Spe', 'SpA', 'SpD')
            _ev_parts = [f'+{(_evy >> (i * 2)) & 3} {_ev_lbls[i]}' for i in range(6) if ((_evy >> (i * 2)) & 3) > 0]
            _wi_list = []
            for _wi_id, _wi_pct in ((_it1, '50%'), (_it2, '5%'), (_it3, '1%')):
                if 0 < _wi_id < len(lut.item_names):
                    _wnm = lut.item_names[_wi_id]
                    if _wnm and _wnm != 'None' and not _wnm.startswith('-'):
                        _wik = norm_key(_wnm)
                        referenced_items_norm.add(_wik)
                        get_item_icon(_wnm)
                        _wi_list.append([_wnm, _wi_pct, _wik])
            bio_info = [_ht, _wt, _cr, _bx, _fr, _xg, _gr, _ec, _eg1, _eg2, ', '.join(_ev_parts) or 'None', _wi_list]
        # Evolutions
        evos = evo_in.get(pidx, []) + evo_out.get(pidx, [])

        # Display label for forms (unified across Pokédex, Encounters, Trainers, Grottos & Legendaries!)
        disp_name = _form_disp_name(sid, full_nm, fm)
        if mega_info:
            mega_ab_nm = lut.ability_names[mega_info['ability_id']]
            ab_names = [mega_ab_nm, '', '']

        egg_mids = [m for m in egg_moves_by_sp.get(sid, []) if m in move_meta_js]
        is_special_src = 1 if (sid in LEGENDARY_SPECIES_IDS or (static_locs and not mega_info)) else 0
        skey = get_rom_mon_key(sid, fm, ensure_shiny=True) or mon_sprite_key(nm, fm, '')
        dex_desc, dex_cat, dex_src_game = get_dex_desc_and_cat(sid, fm, nm)

        # Battle-only / temporary forms (Megas, Primals, Ultra, Crowned, Terastal/Stellar, mid-battle form changes)
        # do not register as separate Pokédex species catches and should never show a Caught checkmark!
        _TEMP_NO_DEX_FORMS = {
            (351, 1), (351, 2), (351, 3),       # Castform Sunny/Rainy/Snowy
            (382, 1), (383, 1),                 # Primal Kyogre / Groudon
            (384, 1),                           # Mega Rayquaza
            (421, 1),                           # Cherrim Sunshine
            (555, 1), (555, 3),                 # Darmanitan Zen & Galarian Zen
            (648, 1),                           # Meloetta Pirouette
            (658, 3),                           # Ash-Greninja (Battle Bond)
            (681, 1),                           # Aegislash Blade
            (718, 4), (718, 5),                 # Zygarde Complete & Mega Zygarde
            (746, 1),                           # Wishiwashi School
            (774, 1), (774, 2), (774, 3), (774, 4), (774, 5), (774, 6), (774, 7),  # Minior Core Forms
            (778, 1),                           # Mimikyu Busted
            (800, 3),                           # Ultra Necrozma
            (845, 1), (845, 2),                 # Cramorant Gulping / Gorging
            (875, 1),                           # Eiscue Noice
            (877, 1),                           # Morpeko Hangry
            (888, 1), (889, 1),                 # Zacian Crowned / Zamazenta Crowned
            (964, 1),                           # Palafin Hero
            (1024, 1), (1024, 2),               # Terapagos Terastal & Stellar
        }
        is_mega_flag = 1 if (mega_info or (_nat, fm) in {(384, 1), (718, 5)}) else 0
        is_non_trackable = 1 if (is_mega_flag or (_nat, fm) in _TEMP_NO_DEX_FORMS) else 0

        dex_json_records.append({
            'rx': route_species.get(sid, lut.species_names[sid]),
            'wildSplit': first_wild.get((sid, fm)),
            'i': pidx,
            'd': _nat,
            'f': fm,
            'm': is_mega_flag,
            **({'nt': 1} if is_non_trackable else {}),
            'ms': lut.item_names[mega_info['item_id']] if mega_info else '',
            'lg': is_special_src,
            'n': disp_name,
            'ct': dex_cat,
            'ds': dex_desc,
            'dg': dex_src_game,
            's': skey,
            't': [t1] if t1 == t2 else [t1, t2],
            'ot': [pb['type1']] if pb['type1'] == pb['type2'] else [pb['type1'], pb['type2']],
            'r': 1 if retyped else 0,
            'c': 1 if is_changed else 0,
            'st': [pr['hp'], pr['atk'], pr['def'], pr['spa'], pr['spd'], pr['spe'], bst_r],
            'ob': bst_b,
            'ab': ab_names,
            'bi': bio_info,
            'ev': evos,
            'lc': locs,
            'ls': ls_pairs,
            'eg': egg_mids,
            'tm': tm_bits_std,
            'xt': tm_bits_ext,
        })
    dex_json_records.sort(key=lambda r: (r['d'], r['f'], r['i']))

    # Compile complete Trainer Directory payload (every rendered Boss, Rival, Mini-Boss, Gym & Route Trainer!)
    _tmk_by_tid: dict[int, list[tuple[int, str]]] = defaultdict(list)
    for _tmk, _tm in trainer_mon_db.items():
        if _tm.get('mg') == 1 and int(_tm.get('i', 0)) < len(n016_rx.files):
            _exp_mab = lut.ability_names[read_personal(bytes(n016_rx.files[int(_tm['i'])]))['ability1']]
            assert _tm.get('ab') == _exp_mab, (
                f"Mega boss {_tmk} ({_tm.get('tr')}) ability {_tm.get('ab')!r} != Mega ability {_exp_mab!r}"
            )
        try:
            _tid_k = int(_tm['tid'])
            _slot_k = int(_tmk.split(':')[1])
        except Exception:
            continue
        if plan := all_tr_by_id.get(_tid_k, {}).get('challenge'):
            edit = plan['sets'][_slot_k]
            _tm['challenge'] = {'it': edit['item'], 'mvs': [lut.move_id(m) for m in edit['moves']]}
        _tmk_by_tid[_tid_k].append((_slot_k, _tmk))
    trainer_db: dict[str, dict] = {}
    for _tid_k, _slot_list in _tmk_by_tid.items():
        _slot_list.sort(key=lambda x: x[0])
        _keys = [x[1] for x in _slot_list]
        _first_tm = trainer_mon_db[_keys[0]]
        _meta = trainer_meta_db.get(_tid_k, {})
        _trec_raw = all_tr_by_id.get(_tid_k) or {}
        _sidx = get_trainer_sprite_idx(_tid_k)
        _nm = html.unescape(_meta.get('n') or _first_tm.get('tr') or _trec_raw.get('name') or f'Trainer #{_tid_k}').replace('\u00a0', ' ')
        _role = html.unescape(_meta.get('r') or _first_tm.get('md') or str(_trec_raw.get('role') or 'Trainer').replace('_', ' ').title()).replace('\u00a0', ' ')
        _fmt = html.unescape(_meta.get('f') or _first_tm.get('f') or 'Single').replace('\u00a0', ' ')
        _loc = html.unescape(_meta.get('loc') or str(_trec_raw.get('location') or _trec_raw.get('zone') or '').strip()).replace('\u00a0', ' ')
        _ch = html.unescape(_meta.get('ch') or '').replace('\u00a0', ' ')
        _zid = _meta.get('z')
        _anc = _meta.get('a') or rendered_trainer_anchor.get(_tid_k, '')
        _rec: dict[str, object] = {
            'n': _nm, 'r': _role, 'f': _fmt, 'k': _keys,
            'p': int(_meta.get('p', 0)),
        }
        if _sidx is not None: _rec['s'] = int(_sidx)
        if _loc: _rec['loc'] = _loc
        if _ch: _rec['ch'] = _ch
        if _zid: _rec['z'] = int(_zid)
        if _anc: _rec['a'] = _anc
        if _meta.get('pin'): _rec['pin'] = html.unescape(str(_meta['pin'])).replace('\u00a0', ' ')
        if terms := trainer_terms.get(_tid_k):
            _rec['loadouts'] = terms
        if _tid_k in tough_trainers:
            route = route_plans['route_access'][str(_tid_k)]
            if _ch != f"Ch. {route['chapter']}":
                raise ValueError(f'Guide chapter disagrees with access plan for tr_{_tid_k}: {_ch}')
            _rec['tough'] = tough_trainers[_tid_k]
        if _tid_k in specialist_lessons: _rec['lesson'] = specialist_lessons[_tid_k]
        trainer_db[str(_tid_k)] = _rec
    _missing_tr_spr = [
        f"tr_{k} ({v.get('n')})" for k, v in trainer_db.items() if 's' not in v
    ]
    if _missing_tr_spr:
        raise RuntimeError(
            f"Trainer sprite resolution failed for {len(_missing_tr_spr)} trainers "
            f"(ARM9 table @ 0x{_tr_cls_spr_table_off:x}): {_missing_tr_spr[:8]}"
        )

    # Build Complete Beginner-to-Master Trainer's School & Mechanics Manual (Stats, Natures, IVs, EVs, Status, Field, Items, QoL)
    trainers_school_html = build_trainers_school_html(cat_logo_img, item_img_tag, status_icon_img)

    # Precompute exact unique tracker totals across ALL chapters & appendices (including lazy <template> sections!)
    _trk_sets: dict[str, set[str]] = {k: set() for k in ('mp', 'ki', 'tm', 'gr', 'gift', 'trade', 'leg', 'boss', 'obj', 'tr')}
    _all_guide_trk_keys: set[str] = set()
    for _chunk in (chapters_html + tm_rows_html + grotto_cards + legend_rows + trade_rows + key_item_rows + _secret_cards_html):
        for _tk in re.findall(r'data-trk="([^"]+)"', _chunk):
            _all_guide_trk_keys.add(_tk)
            _tp = _tk.split(':', 1)[0]
            if _tp in _trk_sets:
                _trk_sets[_tp].add(_tk)
    trk_totals_precomp = {k: len(v) for k, v in _trk_sets.items()}
    _canonical_trainer_total = len({_trainer_trk_key(int(t)) for t in trainer_db if int(t) not in _NON_OPPONENT_TIDS})
    _tr_tid_to_key_js = {str(k): v for k, v in _TR_TID_TO_KEY_MAP.items()}

    # Build Trainer Profile, 3DS C-Gear LiveSync, Save Reader, 18-Type Team Coverage, 40-Box PC,
    # Gen 5 Damage Calculator, Shiny Hunt Tracker, Companion Tools & Reference Compendium Parity
    _pf_zid_to_title = {int(m['zid']): m['title'] for m in maps_manifest}
    pf_bundle = guide_profile_suite.build_profile_datasets(
        rom_rx=rom_rx,
        n016_rx=n016_rx,
        lut=lut,
        enc_all=enc_all,
        maps_manifest=maps_manifest,
        dex_json_records=dex_json_records,
        mega_form_by_sp_item=mega_form_by_sp_item,
        read_personal=read_personal,
        get_personal_entry_idx=get_personal_entry_idx,
        norm_key=norm_key,
        item_img_tag=item_img_tag,
        mon_img_tag=mon_img_tag,
        referenced_items_norm=referenced_items_norm,
        zid_to_title=_pf_zid_to_title,
        total_trainers=_canonical_trainer_total,
        tm_entries=tm_entries,
        boss_spec_by_slug=boss_spec_by_slug,
        rival_milestone_slugs=_RIVAL_MILESTONE_SLUGS,
        starter_groups=_STARTER_GROUPS,
        trainer_db=trainer_db,
        map_event_specs=MAP_EVENT_SPECS,
        all_trk_keys=_all_guide_trk_keys,
    )
    _pf_sync = pf_bundle['pf_data'].get('sync', {})
    print(
        f'  LiveSync maps compiled: {len(_pf_sync.get("flagToTrk", {}))} ROM item/hidden flags, '
        f'{len(_pf_sync.get("itemToTrk", {}))} items/TMs/Mega Stones, '
        f'{len(_pf_sync.get("zoneItemToTrk", {}))} zone-item pairs, '
        f'{len(_pf_sync.get("tidToBoss", {}))} boss TIDs, '
        f'{len(_pf_sync.get("evMeta", []))} story events, '
        f'{len(_pf_sync.get("spToTrk", {}))} legendary/secret species'
    )
    wild_held_html = pf_bundle['wild_held_html']
    shiny_rates_html = pf_bundle['shiny_rates_html']
    natures_matrix_html = pf_bundle['natures_matrix_html']

    # Interactive Unova Map pins HTML
    map_pins_html = []
    for num, cid, label, xpct, ypct, col, cap in UNOVA_MAP_PINS:
        map_pins_html.append(
            f'<a class="map-pin" href="#{cid}" data-pin="{num}" style="left:{xpct}%;top:{ypct}%;--pin-c:{col}" '
            f'title="Chapter {num}: {html.escape(label)} ({cap})">'
            f'<span class="pin-dot">{num}</span>'
            f'<span class="pin-lbl"><b>Ch.{num}</b> {html.escape(label)} <em>{cap}</em></span>'
            f'</a>'
        )

    # Assemble pure ROM-derived content HTML (UI shell, CSS, JS, Pokédex & Companion Suite live in web/src/)
    topbar_html = f'''<nav class="topbar" id="guide-topbar">
  <div class="topbar-row1">
    <div class="topbar-left">
      <a href="#view-guide" class="topbar-brand" title="Back to Top of Strategy Guide">📘 <span>BB2 Vol. II</span><span class="topbar-brand-full"> · Strategy Guide</span></a>
      <span class="topbar-now" id="hdr-now" title="Current Section in Guide">
        <span class="topbar-now-dot" id="hdr-now-dot"></span>
        <span class="topbar-now-txt" id="hdr-now-txt">Map &amp; Contents</span>
      </span>
      <button type="button" class="tb-live-battle" id="tb-live-battle" hidden onclick="pfOpenLiveBattleModal()" title="Open modal for current live battle">
        <span class="tb-lb-dot" aria-hidden="true"></span>
        <span class="tb-lb-txt" id="tb-lb-txt">⚔ Battle</span>
      </button>
    </div>
    <div class="topbar-tools">
      <span class="topbar-mob-brk" aria-hidden="true"></span>
      <div class="tb-dd" id="tb-ref-wrap">
        <button type="button" class="tb-link" id="tb-ref-btn" onclick="toggleTopMenu('tb-ref-wrap', event)" aria-expanded="false" aria-haspopup="true" title="Reference Guides &amp; Appendices">
          <svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 3.5h4a2 2 0 0 1 2 2v8a1.5 1.5 0 0 0-1.5-1.5h-4.5v-8.5Z"/><path d="M13.5 3.5h-4a2 2 0 0 0-2 2v8a1.5 1.5 0 0 1 1.5-1.5h4.5v-8.5Z"/></svg>
          <span class="tb-ref-long">Reference</span><span class="tb-ref-short">Ref</span>
          <svg class="tb-chev" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 6l4 4 4-4"/></svg>
        </button>
        <div class="tb-pop tb-ref-pop" id="tb-ref-pop">
          <div class="tb-ref-hdr-row">
            <div class="tb-ref-hdr">Walkthrough Sections</div>
          </div>
          <div class="tb-ref-grid">
            <a class="tb-ref-item" href="#difficulty-select" onclick="closeRefMenu()">🎚 Difficulty Modes</a>
            <button type="button" class="tb-ref-item" data-ref="world-map" onclick="closeRefMenu(); window.openWorldMapModal && window.openWorldMapModal()">🗺 Map</button>
            <a class="tb-ref-item" href="#join-avenue" onclick="closeRefMenu()">🏬 Join Avenue</a>
            <a class="tb-ref-item" href="#unova-backtracking" onclick="closeRefMenu()">🧭 Backtracking Sweep</a>
          </div>
          <div class="tb-ref-hdr-row tb-ref-hdr-sep">
            <div class="tb-ref-hdr">Reference Compendium · Appendices</div>
          </div>
          <div class="tb-ref-grid">
            <a class="tb-ref-item" href="#controls-options" onclick="closeRefMenu()">🎮 Controls &amp; Options</a>
            <a class="tb-ref-item" href="#type-chart-sec" onclick="closeRefMenu()">⚔ 18×18 Type Chart</a>
            <a class="tb-ref-item" href="#trainers-school" onclick="closeRefMenu()">🎓 Trainer’s School</a>
            <a class="tb-ref-item" href="#app-tms" onclick="closeRefMenu()">💿 TM01–TM199</a>
            <a class="tb-ref-item" href="#app-grottos" onclick="closeRefMenu()">🌳 Hidden Grottos</a>
            <a class="tb-ref-item" href="#app-econ" onclick="closeRefMenu()">🛒 PokéMarts &amp; Shops</a>
            <a class="tb-ref-item" href="#app-moves" onclick="closeRefMenu()">⚡ Moves Directory</a>
            <a class="tb-ref-item" href="#app-legends" onclick="closeRefMenu()">✨ Legendaries</a>
            <a class="tb-ref-item" href="#app-trades" onclick="closeRefMenu()">🔄 Trades (35)</a>
            <a class="tb-ref-item" href="#app-megastones" onclick="closeRefMenu()">💎 Mega &amp; Key Items</a>
            <a class="tb-ref-item" href="#app-secrets" onclick="closeRefMenu()">🌌 Secrets &amp; Warp Ride</a>
            <a class="tb-ref-item" href="#app-wild-held" onclick="closeRefMenu()">🎒 Wild Held Items</a>
            <a class="tb-ref-item" href="#app-shiny-rates" onclick="closeRefMenu()">✨ Shiny Odds &amp; DexNav</a>
            <a class="tb-ref-item" href="#app-natures" onclick="closeRefMenu()">🧭 25-Nature Matrix</a>
          </div>
        </div>
      </div>
      <a href="#type-chart-sec" class="tb-link tb-link-hide-sm" id="tb-types-link" title="Jump to Interactive 18×18 Type Chart">
        <svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="5" height="5" rx="1"/><rect x="9" y="2" width="5" height="5" rx="1"/><rect x="2" y="9" width="5" height="5" rx="1"/><rect x="9" y="9" width="5" height="5" rx="1"/></svg>
        <span>Types</span>
      </a>
      <button type="button" class="tb-link tb-dex-toggle" id="tb-dex-link" onclick="toggleDexView()" aria-pressed="false" title="Switch to Volume 2 National Pokédex ({len(dex_json_records)} Entries)">
        <svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="8" cy="8" r="6"/><path d="M2 8h4m4 0h4"/><circle cx="8" cy="8" r="2"/></svg>
        <span class="tb-ref-long">Pokédex</span><span class="tb-ref-short">Dex</span>
      </button>
      <div class="tb-dd" id="tb-diff-wrap">
        <button type="button" class="tb-link tb-dd-btn tb-diff-btn" id="tb-diff-btn" onclick="toggleTopMenu('tb-diff-wrap', event)" aria-expanded="false" aria-haspopup="true" title="Select Difficulty Mode (Easy / Normal / Challenge)">
          <span class="tb-diff-dot" aria-hidden="true"></span><span class="tb-diff-lbl" id="tb-diff-lbl">Normal</span>
          <svg class="tb-chev" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 6l4 4 4-4"/></svg>
        </button>
        <div class="tb-pop tb-menu-pop" id="tb-diff-pop" role="menu" aria-label="Difficulty Mode">
          <div class="tb-ref-hdr">Difficulty Mode</div>
          <div class="tb-menu-list">
            <button type="button" class="tb-opt tb-opt-diff" data-diff-opt="easy" role="menuitemradio" aria-checked="false" onclick="setDifficulty('easy'); closeAllTopMenus();">
              <span class="tb-opt-badge tb-opt-badge-easy"><svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-leaf"/></svg></span>
              <span class="tb-opt-main"><b>Easy Mode</b><small>Caps OFF · Switch · Items ON · −Lv</small></span>
              <span class="tb-opt-chk" aria-hidden="true"><svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-check"/></svg></span>
            </button>
            <button type="button" class="tb-opt tb-opt-diff" data-diff-opt="normal" role="menuitemradio" aria-checked="true" onclick="setDifficulty('normal'); closeAllTopMenus();">
              <span class="tb-opt-badge tb-opt-badge-norm"><svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords"/></svg></span>
              <span class="tb-opt-main"><b>Normal Mode</b><small>Caps ON · Set · No Items · Standard</small></span>
              <span class="tb-opt-chk" aria-hidden="true"><svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-check"/></svg></span>
            </button>
            <button type="button" class="tb-opt tb-opt-diff" data-diff-opt="challenge" role="menuitemradio" aria-checked="false" onclick="setDifficulty('challenge'); closeAllTopMenus();">
              <span class="tb-opt-badge tb-opt-badge-chal"><svg class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-flame"/></svg></span>
              <span class="tb-opt-main"><b>Challenge Mode</b><small>Caps ON · Set · No Items · +Lv · Comp</small></span>
              <span class="tb-opt-chk" aria-hidden="true"><svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-check"/></svg></span>
            </button>
          </div>
        </div>
      </div>
      <button type="button" class="tb-link tb-prof-btn" id="tb-prof-btn" onclick="toggleProfileView()" aria-pressed="false" aria-label="3DS LiveSync &amp; Trainer Profile" title="3DS C-Gear LiveSync, Trainer Profile, Team, 40-Box PC, Calc &amp; Shiny Hunt">
        <svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13.5 6.5A5.5 5.5 0 0 0 3.7 4.2"/><path d="M3.2 2v2.8H6"/><path d="M2.5 9.5a5.5 5.5 0 0 0 9.8 2.3"/><path d="M12.8 14v-2.8H10"/></svg>
        <span class="tb-sync-dot" id="tb-sync-dot"></span>
      </button>
      <button type="button" class="tracker-btn" id="tracker-btn" onclick="openTrackerModal()" title="Open Completion &amp; Catch Checklist Tracker"><svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-check"/></svg><span>0%</span></button>
      <button type="button" class="theme-btn" id="theme-btn" onclick="toggleTheme()" title="Toggle Light / Dark Mode"><svg class="ui-ic ui-ic-violet" aria-hidden="true"><use href="#ic-moon"/></svg><span>Dark</span></button>
    </div>
  </div>
  <div class="sc-shell sc-shell-flush journey-sc" id="journey-sc">
  <div class="journey-bar" id="journey-bar" aria-label="Walkthrough Milestone Progress">
    <div class="journey-inner" id="journey-inner">
      <div class="journey-track"><div class="journey-fill" id="journey-fill"></div></div>
      <a class="j-step" href="#view-guide" data-sec="view-guide" data-title="Map &amp; Contents" data-color="#f59e0b"><span class="j-dot"></span><span class="j-lbl">Intro</span><span class="j-tip"><b>Intro</b> · Cover, Difficulty Mode, Controls &amp; School</span></a>
      <a class="j-step" href="#ch-1" data-sec="ch-1" data-boss="hugh-1" data-title="Ch. 1 · Aspertia &amp; Cheren (Cap 13)" data-color="#2563eb"><span class="j-dot"></span><span class="j-lbl">Start</span><span class="j-tip"><b>Ch. 1 (0 Badges)</b> · Aspertia, Starter &amp; Cheren · Cap Lv 13</span></a>
      <a class="j-step" href="#ch-2" data-sec="ch-2" data-boss="cheren" data-title="Ch. 2 · Virbank &amp; Roxie (Cap 18)" data-color="#7c3aed"><span class="j-dot"></span><span class="j-lbl">1</span><span class="j-tip"><b>1 Badge · Ch. 2</b> · After Cheren → Virbank &amp; Roxie · Cap Lv 18</span></a>
      <a class="j-step" href="#ch-3" data-sec="ch-3" data-boss="roxie" data-title="Ch. 3 · Castelia &amp; Burgh (Cap 24)" data-color="#16a34a"><span class="j-dot"></span><span class="j-lbl">2</span><span class="j-tip"><b>2 Badges · Ch. 3</b> · After Roxie → Castelia &amp; Burgh · Cap Lv 24</span></a>
      <a class="j-step" href="#ch-4" data-sec="ch-4" data-boss="burgh" data-title="Ch. 4 · Nimbasa &amp; Elesa (Cap 30)" data-color="#ca8a04"><span class="j-dot"></span><span class="j-lbl">3</span><span class="j-tip"><b>3 Badges · Ch. 4</b> · After Burgh → Nimbasa &amp; Elesa · Cap Lv 30</span></a>
      <a class="j-step" href="#ch-5" data-sec="ch-5" data-boss="elesa" data-title="Ch. 5 · Driftveil &amp; Clay (Cap 35)" data-color="#b45309"><span class="j-dot"></span><span class="j-lbl">4</span><span class="j-tip"><b>4 Badges · Ch. 5</b> · After Elesa → Driftveil &amp; Clay · Cap Lv 35</span></a>
      <a class="j-step" href="#ch-6" data-sec="ch-6" data-boss="clay" data-title="Ch. 6 · Mistralton &amp; Skyla (Cap 41)" data-color="#0284c7"><span class="j-dot"></span><span class="j-lbl">5</span><span class="j-tip"><b>5 Badges · Ch. 6</b> · After Clay → Mistralton &amp; Skyla · Cap Lv 41</span></a>
      <a class="j-step" href="#ch-7" data-sec="ch-7" data-boss="skyla" data-title="Ch. 7 · Opelucid &amp; Drayden (Cap 47)" data-color="#4338ca"><span class="j-dot"></span><span class="j-lbl">6</span><span class="j-tip"><b>6 Badges · Ch. 7</b> · After Skyla → Opelucid &amp; Drayden · Cap Lv 47</span></a>
      <a class="j-step" href="#ch-8" data-sec="ch-8" data-boss="drayden" data-title="Ch. 8 · Humilau &amp; Marlon (Cap 52)" data-color="#0891b2"><span class="j-dot"></span><span class="j-lbl">7</span><span class="j-tip"><b>7 Badges · Ch. 8</b> · After Drayden → Humilau &amp; Marlon · Cap Lv 52</span></a>
      <a class="j-step" href="#ch-9" data-sec="ch-9" data-boss="marlon" data-title="Ch. 9 · Victory Road &amp; League (Cap 62)" data-color="#9333ea"><span class="j-dot"></span><span class="j-lbl">8</span><span class="j-tip"><b>8 Badges · Ch. 9</b> · After Marlon → Giant Chasm &amp; Victory Road</span></a>
      <a class="j-step" href="#boss-shauntal" data-sec="boss-shauntal" data-fallback-sec="ch-9" data-boss="iris" data-title="Unova Elite Four &amp; Champion Iris (Cap 62)" data-color="#a855f7"><span class="j-dot"></span><span class="j-lbl">E4</span><span class="j-tip"><b>Unova League</b> · Elite Four &amp; Champion Iris · Cap Lv 62</span></a>
      <a class="j-step" href="#unova-backtracking" data-sec="unova-backtracking" data-title="Unova Backtracking &amp; HM / Rod Sweep" data-color="#0284c7"><span class="j-dot"></span><span class="j-lbl">HM</span><span class="j-tip"><b>HM Sweep</b> · Fly Back for Surf, Waterfall &amp; Super Rod!</span></a>
      <a class="j-step j-reg-split" href="#ch-10" data-sec="ch-10" data-title="Ch. 10 · Unova Postgame (Lv 62–76)" data-color="#0f766e"><span class="j-dot"></span><span class="j-lbl">PG</span><span class="j-tip"><b>Ch. 10</b> · Unova Postgame, N &amp; Multiverse</span></a>
      <a class="j-step" href="#ch-11" data-sec="ch-11" data-boss="morty" data-title="Ch. 11 · West Johto (Lv 66–70)" data-color="#ea580c"><span class="j-dot"></span><span class="j-lbl">J1</span><span class="j-tip"><b>Ch. 11</b> · West Johto · Chuck, Jasmine, Morty</span></a>
      <a class="j-step" href="#ch-12" data-sec="ch-12" data-boss="clair" data-title="Ch. 12 · East Johto (Lv 72–78)" data-color="#be123c"><span class="j-dot"></span><span class="j-lbl">J2</span><span class="j-tip"><b>Ch. 12</b> · East Johto · Falkner → Clair</span></a>
      <a class="j-step" href="#ch-13" data-sec="ch-13" data-boss="lance" data-title="Ch. 13 · Indigo Plateau &amp; Lance" data-color="#9f1239"><span class="j-dot"></span><span class="j-lbl">J3</span><span class="j-tip"><b>Ch. 13</b> · Johto Elite Four &amp; Champion Lance</span></a>
      <a class="j-step" href="#boss-red" data-sec="boss-red" data-fallback-sec="ch-13" data-boss="red" data-title="Mt. Silver · Trainer Red (Lv 95)" data-color="#dc2626"><span class="j-dot"></span><span class="j-lbl">RED</span><span class="j-tip"><b>Finale</b> · Trainer Red on Mt. Silver (Lv 95)</span></a>
    </div>
  </div>
  </div>
</nav>'''
    mega_forms = [record for record in dex_json_records if record['m']]
    mega_species = {record['d'] for record in mega_forms}
    min_counters = min(len(battle['intended_solutions']) for battle in curr_cfg)
    view_guide_inner = f'''<header class="cover">
  <div class="cover-badge">Collector’s Edition · Unova &amp; Johto</div>
  <h1>Pokémon Boundless Black&nbsp;2&nbsp;Vol.&nbsp;II<br>Complete Official Strategy Guide</h1>
  <p class="cover-sub">
    Volume 1 Unova &amp; Johto Walkthrough and Volume 2 National Pokédex Companion, with an interactive Unova Region
    Map, 3D route and dungeon maps marking items and events, all 219 wild encounter tables across all 4 seasons,
    29 boss guides, TM01–TM199 locations, and full level-up learnsets and evolution chains.
  </p>
  <div class="cover-stats">
    <div class="cstat"><b>2 Regions</b><span>Unova &amp; Johto Story</span></div>
    <div class="cstat"><b>16 Badges</b><span>2 Leagues &amp; Mt. Silver</span></div>
    <div class="cstat"><b>Gen 1–9</b><span>{len(dex_json_records):,} Pokémon Forms</span></div>
    <div class="cstat"><b>27 Starters</b><span>All 9 Gens Catchable</span></div>
    <div class="cstat"><b>{len(mega_forms)} Megas</b><span>Across {len(mega_species)} Species</span></div>
    <div class="cstat"><b>{len(curr_cfg)} Key Battles</b><span>{min_counters}+ Counters Each</span></div>
  </div>
</header>

<section class="diff-sec" id="difficulty-select">
  <div class="diff-sec-hdr">
    <div>
      <div class="sec-eyebrow">Before You Begin · Pick How You Play</div>
      <h2>Choose Your Difficulty Mode</h2>
      <p class="diff-sec-sub">Choose the difficulty you use in the game. The guide will show the teams, levels and stats you’ll face.</p>
    </div>
    <span class="diff-sync-note">Syncs with the header menu · Change anytime</span>
  </div>
  <div class="diff-cards" role="radiogroup" aria-label="Choose Your Difficulty Mode">
    <button type="button" class="diff-card" data-diff-card="easy" role="radio" aria-checked="false" onclick="setDifficulty('easy')">
      <div class="dc-top">
        <span class="dc-ico" aria-hidden="true"><svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-leaf"/></svg></span>
        <div class="dc-title-wrap">
          <div class="dc-title-row"><span class="dc-title">Easy Mode</span><span class="dc-tag">Classic Rules</span></div>
        </div>
      </div>
      <p class="dc-pitch">Train past the next Gym’s level, switch between knockouts and use items from your Bag in battle.</p>
      <div class="dc-specs">
        <div class="dc-spec-row"><span class="dc-spec-k">Level Caps</span><span class="dc-spec-v">OFF</span></div>
        <div class="dc-spec-row"><span class="dc-spec-k">Battle Rules</span><span class="dc-spec-v">Switch Style · Bag Items ON</span></div>
        <div class="dc-spec-row"><span class="dc-spec-k">Boss Teams</span><span class="dc-spec-v">Standard Rosters · Light IV/EV · −1 to −5 Lv</span></div>
      </div>
      <div class="dc-who"><b>Best for:</b> Story-first runs, relaxed Pokédex hunting, or bringing any team you love without level caps or item limits.</div>
      <span class="dc-cta" data-cta-idle="Select Easy Mode"><svg class="ui-ic dc-cta-check" aria-hidden="true"><use href="#ic-check"/></svg><span class="dc-cta-lbl">Select Easy Mode</span></span>
    </button>

    <button type="button" class="diff-card active" data-diff-card="normal" role="radio" aria-checked="true" onclick="setDifficulty('normal')">
      <div class="dc-top">
        <span class="dc-ico" aria-hidden="true"><svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords"/></svg></span>
        <div class="dc-title-wrap">
          <div class="dc-title-row"><span class="dc-title">Normal Mode</span><span class="dc-tag">Recommended</span></div>
        </div>
      </div>
      <p class="dc-pitch">Your team has a level cap. Battles use Set style, so switching costs a turn, and you can’t use Bag items.</p>
      <div class="dc-specs">
        <div class="dc-spec-row"><span class="dc-spec-k">Level Caps</span><span class="dc-spec-v">ON</span></div>
        <div class="dc-spec-row"><span class="dc-spec-k">Battle Rules</span><span class="dc-spec-v">Forced Set · No Bag Items</span></div>
        <div class="dc-spec-row"><span class="dc-spec-k">Boss Teams</span><span class="dc-spec-v">Scaling IV/EV (400s Late · Max 1 Perfect Ace)</span></div>
      </div>
      <div class="dc-who"><b>Best for:</b> Most players. Balanced fights with level caps from Aspertia through Johto and Mt. Silver.</div>
      <span class="dc-cta" data-cta-idle="Select Normal Mode"><svg class="ui-ic dc-cta-check" aria-hidden="true"><use href="#ic-check"/></svg><span class="dc-cta-lbl">Active Difficulty</span></span>
    </button>

    <button type="button" class="diff-card" data-diff-card="challenge" role="radio" aria-checked="false" onclick="setDifficulty('challenge')">
      <div class="dc-top">
        <span class="dc-ico" aria-hidden="true"><svg class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-flame"/></svg></span>
        <div class="dc-title-wrap">
          <div class="dc-title-row"><span class="dc-title">Challenge Mode</span><span class="dc-tag">Hardcore</span></div>
        </div>
      </div>
      <p class="dc-pitch">Expect larger teams at higher levels. Check held items and EVs before deciding who should lead.</p>
      <div class="dc-specs">
        <div class="dc-spec-row"><span class="dc-spec-k">Level Caps</span><span class="dc-spec-v">ON</span></div>
        <div class="dc-spec-row"><span class="dc-spec-k">Battle Rules</span><span class="dc-spec-v">Forced Set · No Bag Items</span></div>
        <div class="dc-spec-row"><span class="dc-spec-k">Boss Teams</span><span class="dc-spec-v">Expanded Rosters · +1 to +5 Lv · Competitive IV/EV/Nature</span></div>
      </div>
      <div class="dc-who"><b>Best for:</b> Experienced players and Nuzlocke runs looking for larger teams, higher levels, and full competitive sets.</div>
      <span class="dc-cta" data-cta-idle="Select Challenge Mode"><svg class="ui-ic dc-cta-check" aria-hidden="true"><use href="#ic-check"/></svg><span class="dc-cta-lbl">Select Challenge Mode</span></span>
    </button>
  </div>
  <div class="diff-mob-detail" id="diff-mob-detail" data-diff-card="normal" aria-live="polite"></div>
</section>

<section class="toc-section" id="toc">
  <div class="sec-eyebrow">Contents &amp; Interactive World Atlas</div>
  <h2>Table of Contents &amp; In-Game Unova Region Map</h2>
  <div class="toc-grid">
    <div class="toc-panel">
      <div class="toc-panel-hdr">Unova Campaign <span>Chapters 1–10</span></div>
      <ul class="toc-list">
        {"".join(toc_unova_rows)}
      </ul>
    </div>
    <div class="map-card">
      <div class="map-hdr">
        <b>🗺 Unova Map</b>
        <span>Tap any pin or chapter</span>
        <button type="button" class="map-expand-btn" title="Open the full interactive World Map" aria-label="Open the full interactive World Map">
          <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.5 2.5h4v4M13.5 2.5 9 7M6.5 13.5h-4v-4M2.5 13.5 7 9"/></svg>
        </button>
      </div>
      <div class="map-stage">
        <img class="map-img" src="{unova_map_b64}"{_dims_attr(unova_map_b64, (256, 192))} alt="In-Game Unova Town Map">
        {"".join(map_pins_html)}
      </div>
    </div>
  </div>
  <div class="toc-lower">
    <div class="toc-pair-grid">
      <div class="toc-panel">
        <div class="toc-panel-hdr">Getting Started <span>Vol. 1 Essentials</span></div>
        <div class="toc-mini-list">
          <a class="toc-mini-row" href="#difficulty-select"><span class="toc-mini-badge" style="--mb-c:#2563eb">Mode</span><span class="toc-mini-ttl">Choose Your Difficulty</span><span class="toc-cap">3 Modes</span></a>
          <a class="toc-mini-row" href="#controls-options"><span class="toc-mini-badge" style="--mb-c:#7c3aed">Setup</span><span class="toc-mini-ttl">Controls, Menus, Bag &amp; Options</span><span class="toc-cap">Quick Start</span></a>
          <a class="toc-mini-row" href="#trainers-school"><span class="toc-mini-badge" style="--mb-c:#d97706">School</span><span class="toc-mini-ttl">Pokémon Fundamentals</span><span class="toc-cap">8 Lessons</span></a>
          <a class="toc-mini-row" href="#type-chart-sec"><span class="toc-mini-badge" style="--mb-c:#0891b2">Chart</span><span class="toc-mini-ttl">18×18 Type Effectiveness Matrix</span><span class="toc-cap">18 Types</span></a>
        </div>
      </div>
      <div class="toc-panel">
        <div class="toc-panel-hdr">Johto Postgame <span>Ch. 11–13 · Lv 66–95</span></div>
        <div class="toc-mini-list">
          {"".join(toc_johto_rows)}
          <a class="toc-mini-row" href="#boss-red"><span class="toc-mini-badge" style="--mb-c:#dc2626">Red</span><span class="toc-mini-ttl">Trainer Red at Mt. Silver</span><span class="toc-cap">Lv 95</span></a>
        </div>
      </div>
    </div>
    <div class="toc-ref-shelf">
      <a class="toc-ref-tile" href="#app-tms"><span class="toc-ref-ico">💿</span><div class="toc-ref-meta"><span class="toc-ref-k">Appendix A</span><span class="toc-ref-t">TM01–TM199 Directory</span></div><span class="toc-cap">199 TMs</span></a>
      <a class="toc-ref-tile" href="#app-grottos"><span class="toc-ref-ico">🌿</span><div class="toc-ref-meta"><span class="toc-ref-k">Appendix B</span><span class="toc-ref-t">Hidden Grottos (All 20)</span></div><span class="toc-cap">HA Spawns</span></a>
      <a class="toc-ref-tile" href="#app-econ"><span class="toc-ref-ico">🛒</span><div class="toc-ref-meta"><span class="toc-ref-k">Appendix C</span><span class="toc-ref-t">PokéMarts &amp; Shops Directory</span></div><span class="toc-cap">{len(mart_cards)} Marts</span></a>
      <a class="toc-ref-tile" href="#app-moves"><span class="toc-ref-ico">⚡</span><div class="toc-ref-meta"><span class="toc-ref-k">Appendix D</span><span class="toc-ref-t">Complete Moves Directory</span></div><span class="toc-cap">{len(move_rows)} Moves</span></a>
      <a class="toc-ref-tile" href="#app-legends"><span class="toc-ref-ico">⭐</span><div class="toc-ref-meta"><span class="toc-ref-k">Appendix E</span><span class="toc-ref-t">Legendaries &amp; Gifts</span></div><span class="toc-cap">{len(legend_rows)} Entries</span></a>
      <a class="toc-ref-tile" href="#app-trades"><span class="toc-ref-ico">🤝</span><div class="toc-ref-meta"><span class="toc-ref-k">Appendix F</span><span class="toc-ref-t">In-Game Trades Compendium</span></div><span class="toc-cap">{len(trade_rows)} Trades</span></a>
      <a class="toc-ref-tile" href="#app-megastones"><span class="toc-ref-ico">💎</span><div class="toc-ref-meta"><span class="toc-ref-k">Appendix G</span><span class="toc-ref-t">Mega Stones, Tools &amp; Vendors</span></div><span class="toc-cap">{len(key_item_rows)} Items</span></a>
      <a class="toc-ref-tile" href="#app-secrets"><span class="toc-ref-ico">🌌</span><div class="toc-ref-meta"><span class="toc-ref-k">Appendix H</span><span class="toc-ref-t">Secrets, Warp Ride &amp; Venues</span></div><span class="toc-cap">6 + 120 + 7</span></a>
      <a class="toc-ref-tile toc-dex-tile" href="#vol2-dex"><span class="toc-ref-ico">🧬</span><div class="toc-ref-meta"><span class="toc-ref-k">Volume 2 · Pokédex</span><span class="toc-ref-t">National Pokédex</span></div><span class="toc-cap">{len(dex_json_records):,} Forms</span></a>
    </div>
  </div>
</section>

<section class="ctl-sec" id="controls-options">
  <div class="sec-eyebrow">New-Player Quick Start · Controls, Menus &amp; Custom Features</div>
  <h2>Controls, Quick Menus, Bag &amp; In-Game Options</h2>
  <p class="ctl-lead">
    Boundless Black 2 Vol. II keeps standard Nintendo DS controls and adds several built-in quality-of-life shortcuts. Here is what each button and menu setting does from the start of your save; major Key Items are covered in the chapters where you receive them.
  </p>

  <div class="ctl-grid">
    <div class="ctl-card" style="--ctl-c:#7c3aed">
      <div class="ctl-card-hdr">
        <div class="ctl-card-ttl">⚡ SELECT Quick Menu</div>
        <span class="ctl-kbd">SELECT</span>
      </div>
      <ul class="ctl-list">
        <li><b>Portable PC:</b> Stand idle anywhere in the field (once you have your starter) and press <b>SELECT</b> to open your PC Boxes. Swap teammates, check IVs and EVs, or move items without returning to a Pokémon Center.</li>
        <li><b>Change Season:</b> Switch between <code>Auto</code>, <code>Spring</code>, <code>Summer</code>, <code>Autumn</code>, and <code>Winter</code> to access seasonal wild spawns, winter snowdrifts, or dry Castelia Sewers canals.</li>
        <li><b>Auto Run:</b> Turn Auto Run <b>ON</b> to run automatically without holding <b>B</b> (works as soon as Mom gives you the Running Shoes).</li>
      </ul>
    </div>

    <div class="ctl-card" style="--ctl-c:#0284c7">
      <div class="ctl-card-hdr">
        <div class="ctl-card-ttl">⭐ Y-Button Shortcuts</div>
        <span class="ctl-kbd">Y BUTTON</span>
      </div>
      <ul class="ctl-list">
        <li><b>Register Favorites:</b> Open <b>Bag → Key Items</b> (or the main <b>X</b> menu for <b>Save</b>, <b>Pokédex</b>, and <b>Options</b>) and check <b>Register</b> next to items you use often.</li>
        <li><b>Quick Menu:</b> Press <b>Y</b> in the overworld to open your shortcut list directly.</li>
        <li><b>Useful Picks:</b> Register <b>Town Map</b> early, then add <b>Bicycle</b>, <b>Dowsing Machine</b>, and <b>Super Rod</b> as you get them.</li>
      </ul>
    </div>

    <div class="ctl-card" style="--ctl-c:#d97706">
      <div class="ctl-card-hdr">
        <div class="ctl-card-ttl">🎒 Bag &amp; Free Space</div>
        <span class="ctl-kbd">X → BAG</span>
      </div>
      <ul class="ctl-list">
        <li><b>Free Space Pocket:</b> Move common items ({item_img_tag('Poké Ball')} Poké Balls, {item_img_tag('Repel')} Repels, {item_img_tag('Heart Scale')} Heart Scales, Mega Stones, held items) into <b>Free Space</b> to keep them in one tab.</li>
        <li><b>Auto-Sort &amp; Smart Repels:</b> Press <b>SELECT</b> inside any Bag pocket to sort by Name, Type, or Quantity. When a Repel wears off, the game asks if you want to use another right away.</li>
        <li><b>199 Reusable TMs:</b> Every TM (<code>TM01–TM199</code>) has infinite uses, so you can teach and replace moves freely.</li>
      </ul>
    </div>

    <div class="ctl-card" style="--ctl-c:#10b981">
      <div class="ctl-card-hdr">
        <div class="ctl-card-ttl">🎮 Everyday Controls</div>
        <span class="ctl-kbd">X · B · L</span>
      </div>
      <ul class="ctl-list">
        <li><b>Main Menu (<code>X</code>):</b> Opens Pokémon, Bag, Pokédex, Trainer Card, Save, and Options.</li>
        <li><b>Safe Early Evolutions:</b> Evolving early or using an Evolution Stone never locks you out of moves. The Pokémon Summary Move Relearner can recall earlier-stage level-up moves anytime.</li>
        <li><b>Low Mart Prices:</b> Poké Balls (₽100) and Repels (₽10) stay cheap from Route 19 onward, and Heart Scales (₽1,000) unlock after Badge 1.</li>
        <li><b>One-Handed Play:</b> Set <b>Button Mode: L=A</b> in Options to confirm menus and battles with your left hand.</li>
      </ul>
    </div>
  </div>

  <div class="opt-panel">
    <div class="opt-panel-hdr">
      <h3>⚙ In-Game Options</h3>
      <span>X → Options · Auto-saved</span>
    </div>
    <div class="opt-cols">
      <div class="opt-col">
        <div class="opt-col-ttl">Classic Nintendo DS Settings</div>
        <div class="opt-row"><span class="opt-name">Text Speed</span><span class="opt-desc">Controls dialogue speed (<b>Fast</b> is recommended, or use <b>Instant UI</b>).</span></div>
        <div class="opt-row"><span class="opt-name">Battle Scene</span><span class="opt-desc">Turns move animations <b>ON</b> or <b>OFF</b> for faster training.</span></div>
        <div class="opt-row diff-pane diff-easy-only"><span class="opt-name">Battle Style</span><span class="opt-desc"><b>Switch</b> previews incoming foes; <b>Set</b> removes free switches between KOs.</span></div>
        <div class="opt-row"><span class="opt-name">Sound</span><span class="opt-desc">Switch between <b>Stereo</b> and <b>Mono</b> audio output.</span></div>
        <div class="opt-row"><span class="opt-name">Button Mode</span><span class="opt-desc"><b>Normal</b> or <b>L=A</b> (lets the left shoulder button act as <b>A</b>).</span></div>
      </div>
      <div class="opt-col opt-col-rx">
        <div class="opt-col-ttl">Boundless Vol. II Upgrades</div>
        <div class="opt-row"><span class="opt-name">INSTANT UI <span class="opt-badge opt-badge-hot">QoL</span></span><span class="opt-desc">Makes dialogue text and HP/EXP bars update immediately across menus and battles.</span></div>
        <div class="opt-row"><span class="opt-name">FAST BATTLES <span class="opt-badge opt-badge-hot">QoL</span></span><span class="opt-desc">Runs battle animations at <b>2X</b> speed while overworld movement stays at normal speed.</span></div>
        <div class="opt-row"><span class="opt-name">3D BACKDROPS</span><span class="opt-desc">Toggles animated 3D battle backgrounds (<b>OFF</b> uses standard 2D Gen 5 arenas).</span></div>
        <div class="opt-row"><span class="opt-name">BATTLE INFO <span class="opt-badge opt-badge-on">ON Default</span></span><span class="opt-desc">Shows compact 9×9 type badges, move effectiveness pills, and live catch-rate percentages in battle.</span></div>
        <div class="opt-row"><span class="opt-name">OVERWORLD ENC. <span class="opt-badge opt-badge-on">ON Default</span></span><span class="opt-desc"><b>ON</b> spawns visible wild Pokémon in tall grass and water; turn <b>OFF</b> for standard random encounters.</span></div>
        <div class="opt-row"><span class="opt-name">QUICK SAVE <span class="opt-badge opt-badge-hot">QoL</span></span><span class="opt-desc">Skips the long saving animation for faster saves from the field menu.</span></div>
        <div class="opt-row"><span class="opt-name">BAG AUTO-SORT <span class="opt-badge opt-badge-on">ON Default</span></span><span class="opt-desc">Automatically sorts Field Bag and Battle Bag pockets on open using your last chosen sort order.</span></div>
        <div class="opt-row"><span class="opt-name">UI THEME</span><span class="opt-desc">Switches UI frames, banners, battle HUD chrome, intro skin picker, and menus between <b>Black 2</b> and <b>White 2</b> styling.</span></div>
        <div class="opt-row"><span class="opt-name">COLOR THEME</span><span class="opt-desc">Recolors UI accent palettes (X-Menu, Bag, C-Gear, Start Menu) across <b>Default</b>, <b>Blue</b>, <b>Pink</b>, <b>Red</b>, <b>Green</b>, <b>Purple</b>, <b>Gold</b>, <b>Teal</b>, or <b>Black</b>.</span></div>
      </div>
    </div>
  </div>
</section>

<section class="handbook" id="type-chart-sec">
  <div class="sec-eyebrow">Quick Reference · Click any Row or Column Header to Highlight</div>
  <h2 style="margin:0 0 8px;font-size:21px;font-weight:900">Interactive 18×18 Type Effectiveness Chart (Including Fairy)</h2>
  {type_chart_html}
</section>

{trainers_school_html}

{"".join(chapters_html)}
<div id="guide-end" aria-hidden="true"></div>'''
    view_ref_inner = f'''<section class="appendix ref-view-top" id="vol-ref">
  <div class="dex-view-hdr">
    <div>
      <div class="sec-eyebrow">Reference Compendium · Appendices A–I</div>
      <h2 style="margin:0 0 6px;font-size:24px;font-weight:900">Complete Reference Compendium</h2>
    </div>
  </div>
  <p style="font-size:13px;color:#475569;margin:0">
    Every Technical Machine, Hidden Grotto, PokéMart and shop inventory, move, static Legendary and gift, in-game trade, Mega Stone, key item, secret, battle venue, wild held item, shiny rate, and Nature in Boundless Black 2 Vol. II, extracted directly from the ROM.
  </p>
  <nav class="ref-jump-bar" id="ref-jump-bar" aria-label="Jump to Appendix">
    <a class="ref-jump-pill" href="#app-tms" data-ref-sec="app-tms">💿 TM01–TM199</a>
    <a class="ref-jump-pill" href="#app-grottos" data-ref-sec="app-grottos">🌳 Hidden Grottos</a>
    <a class="ref-jump-pill" href="#app-econ" data-ref-sec="app-econ">🛒 PokéMarts ({len(mart_cards)})</a>
    <a class="ref-jump-pill" href="#app-moves" data-ref-sec="app-moves">⚡ Moves ({len(move_rows)})</a>
    <a class="ref-jump-pill" href="#app-legends" data-ref-sec="app-legends">✨ Legendaries ({len(legend_rows)})</a>
    <a class="ref-jump-pill" href="#app-trades" data-ref-sec="app-trades">🔄 Trades ({len(trade_rows)})</a>
    <a class="ref-jump-pill" href="#app-megastones" data-ref-sec="app-megastones">💎 Mega Stones &amp; Items</a>
    <a class="ref-jump-pill" href="#app-secrets" data-ref-sec="app-secrets">🌌 Secrets &amp; Venues</a>
    <a class="ref-jump-pill" href="#app-wild-held" data-ref-sec="app-wild-held">🎒 Wild Held Items</a>
    <a class="ref-jump-pill" href="#app-shiny-rates" data-ref-sec="app-shiny-rates">✨ Shiny Odds</a>
    <a class="ref-jump-pill" href="#app-natures" data-ref-sec="app-natures">🧭 25 Natures</a>
  </nav>
</section>

<section class="appendix lazy-sec" id="app-tms"{_lazy_sec_style("app-tms")}>
  <div class="sec-eyebrow">Volume 1 · Appendix A</div>
  <h2 style="margin:0 0 10px;font-size:22px;font-weight:900">Complete TM01–TM199 Directory</h2>
  <template class="sec-tpl">
  <p style="font-size:13px;color:#475569;margin:0 0 12px">
    Every reusable Technical Machine available across Unova and Johto, with full battle stats, PokéMart prices, and where to find each one.
  </p>
  <div class="filter-bar">
    <input type="search" placeholder="Search TM number, move name, type, or location..." oninput="filterTable(this,'tm-tbl')">
  </div>
  <div class="tbl-scroll">
    <table class="data-tbl" id="tm-tbl">
      <thead><tr><th style="width:30px;text-align:center" title="Obtained">✓</th><th>TM</th><th>Move</th><th>Type</th><th>Cat</th><th>BP</th><th>Acc</th><th>PP</th><th>Price</th><th>Availability / Source</th></tr></thead>
      <tbody>{"".join(tm_rows_html)}</tbody>
    </table>
  </div>
  </template>
</section>

<section class="appendix lazy-sec" id="app-grottos"{_lazy_sec_style("app-grottos")}>
  <div class="sec-eyebrow">Volume 1 · Appendix B</div>
  <h2 style="margin:0 0 10px;font-size:22px;font-weight:900">Hidden Grottos Compendium (All 20 Grottos)</h2>
  <template class="sec-tpl">
  <p style="font-size:13px;color:#475569;margin:0 0 14px">
    Hidden Grottos are secret clearings tucked between trees and ledges across Unova. Check them as you travel to discover Pokémon with their Hidden Abilities alongside valuable visible and hidden items.
  </p>
  <div class="grotto-grid">{"".join(grotto_cards)}</div>
  </template>
</section>

<section class="appendix lazy-sec" id="app-econ"{_lazy_sec_style("app-econ")}>
  <div class="sec-eyebrow">Volume 1 · Appendix C</div>
  <h2 style="margin:0 0 10px;font-size:22px;font-weight:900">Complete PokéMart &amp; Shop Directory ({len(mart_cards)} Marts)</h2>
  <template class="sec-tpl">
  <p style="font-size:13px;color:#475569;margin:0 0 12px">
    Every item and price sold at every PokéMart, specialty clerk, market counter, and department store across Unova and Johto, extracted directly from the ROM. Search by town, shop, item, TM, or move name, and click any item for details.
  </p>
  <div class="filter-bar">
    <input id="mart-q" type="search" placeholder="Search town, mart, item, TM, or move (e.g. Fire Stone, Leftovers, Goldenrod, PWT, Protect)..." oninput="filterMarts()">
    <button type="button" class="pill-toggle active" data-mcat="all" onclick="setMartCat(this,'all')">All ({len(mart_cards)})</button>
    <button type="button" class="pill-toggle" data-mcat="tiers" onclick="setMartCat(this,'tiers')">Badge Tiers ({mart_cat_counts['tiers']})</button>
    <button type="button" class="pill-toggle" data-mcat="unova_towns" onclick="setMartCat(this,'unova_towns')">Unova Towns ({mart_cat_counts['unova_towns']})</button>
    <button type="button" class="pill-toggle" data-mcat="unova_hubs" onclick="setMartCat(this,'unova_hubs')">Unova Hubs ({mart_cat_counts['unova_hubs']})</button>
    <button type="button" class="pill-toggle" data-mcat="johto" onclick="setMartCat(this,'johto')">Johto &amp; Dept. Store ({mart_cat_counts['johto']})</button>
  </div>
  <div class="mart-dir-grid" id="mart-grid">{"".join(mart_cards)}</div>
  </template>
</section>

<section class="appendix lazy-sec" id="app-moves"{_lazy_sec_style("app-moves")}>
  <div class="sec-eyebrow">Volume 1 · Appendix D</div>
  <h2 style="margin:0 0 10px;font-size:22px;font-weight:900">Complete Moves Directory ({len(move_rows)} Moves)</h2>
  <template class="sec-tpl">
  <p style="font-size:13px;color:#475569;margin:0 0 12px">
    Every playable move in Boundless Black 2 Vol. II with its type, category, power, accuracy, PP, and in-game description. Click any row to inspect which Pokémon learn the move.
  </p>
  <div class="filter-bar">
    <input id="mv-q" type="search" placeholder="Filter moves by name, type, category, or effect (e.g. Rock Slide, Fairy, Drain)..." oninput="filterMoves()">
    <button type="button" class="pill-toggle active" data-mvcat="all" onclick="setMoveCat(this,'all')">All ({len(move_rows)})</button>
    <button type="button" class="pill-toggle" data-mvcat="phys" onclick="setMoveCat(this,'phys')">Physical ({mv_cat_counts['phys']})</button>
    <button type="button" class="pill-toggle" data-mvcat="spec" onclick="setMoveCat(this,'spec')">Special ({mv_cat_counts['spec']})</button>
    <button type="button" class="pill-toggle" data-mvcat="stat" onclick="setMoveCat(this,'stat')">Status ({mv_cat_counts['stat']})</button>
  </div>
  <div class="tbl-scroll">
    <table class="data-tbl" id="mv-tbl">
      <thead><tr><th>Move</th><th>Type</th><th>Cat</th><th>Power</th><th>Acc</th><th>PP</th><th>Description</th></tr></thead>
      <tbody>{"".join(move_rows)}</tbody>
    </table>
  </div>
  </template>
</section>

<section class="appendix lazy-sec" id="app-legends"{_lazy_sec_style("app-legends")}>
  <div class="sec-eyebrow">Volume 1 · Appendix E</div>
  <h2 style="margin:0 0 10px;font-size:22px;font-weight:900">Static Legendaries, Mythicals, Ultra Beasts &amp; Gift Pokémon ({len(legend_rows)} Entries)</h2>
  <template class="sec-tpl">
  <p style="font-size:13px;color:#475569;margin:0 0 12px">
    Every static encounter, Ultra Wormhole legendary, special gift Pokémon, and gift Egg across Unova, Ultra Space, Johto, and Mt. Silver.
  </p>
  <div class="filter-bar">
    <input id="leg-q" type="search" placeholder="Search Legendary, location, type, or unlock hint (e.g. Arceus, Giant Chasm, Ultra Wormhole, Gift)..." oninput="filterLegends()">
    <button type="button" class="pill-toggle active" data-lcat="all" onclick="setLegendCat(this,'all')">All ({len(legend_rows)})</button>
    <button type="button" class="pill-toggle" data-lcat="unova" onclick="setLegendCat(this,'unova')">Unova Static</button>
    <button type="button" class="pill-toggle" data-lcat="ultra" onclick="setLegendCat(this,'ultra')">Ultra Space</button>
    <button type="button" class="pill-toggle" data-lcat="johto" onclick="setLegendCat(this,'johto')">Johto &amp; Mt. Silver</button>
    <button type="button" class="pill-toggle" data-lcat="gift" onclick="setLegendCat(this,'gift')">Gifts &amp; Eggs</button>
    <button type="button" class="pill-toggle" data-lcat="other" onclick="setLegendCat(this,'other')">Wild / Evo / Breed</button>
  </div>
  <div class="dex-grid" id="leg-grid">{"".join(legend_rows)}</div>
  </template>
</section>

<section class="appendix lazy-sec" id="app-trades"{_lazy_sec_style("app-trades")}>
  <div class="sec-eyebrow">Volume 1 · Appendix F</div>
  <h2 style="margin:0 0 10px;font-size:22px;font-weight:900">In-Game Trades Compendium ({len(trade_rows)} Trades)</h2>
  <template class="sec-tpl">
  <p style="font-size:13px;color:#475569;margin:0 0 12px">
    All <b>11 Overworld NPC Trades</b> across Unova and Johto and <b>24 Curtis/Yancy Xtransceiver Trades</b>. Each traded Pokémon comes with a helpful nature, strong IVs (<code>&ge;2&times;31</code>), a useful ability, and a held item (Sun Stones, Hard Stone, Rocky Helmet, Flame Orb, Life Orb, Metal Coat, or Choice Band).
  </p>
  <div class="filter-bar">
    <input id="tr-q" type="search" placeholder="Search trade Pokémon, wanted Pokémon, location, milestone, or held item..." oninput="filterTrades()">
    <button type="button" class="pill-toggle active" data-tcat="all" onclick="setTradeCat(this,'all')">All ({len(trade_rows)})</button>
    <button type="button" class="pill-toggle" data-tcat="overworld" onclick="setTradeCat(this,'overworld')">Overworld Trades (11)</button>
    <button type="button" class="pill-toggle" data-tcat="xtransceiver" onclick="setTradeCat(this,'xtransceiver')">Xtransceiver Trades (24)</button>
  </div>
  <div class="trc-grid" id="tr-grid">{"".join(trade_rows)}</div>
  </template>
</section>

<section class="appendix lazy-sec" id="app-megastones"{_lazy_sec_style("app-megastones")}>
  <div class="sec-eyebrow">Volume 1 · Appendix G</div>
  <h2 style="margin:0 0 10px;font-size:22px;font-weight:900">Mega Stones, Form Items, Key Tools &amp; Competitive Vendors ({len(key_item_rows)} Items)</h2>
  <template class="sec-tpl">
  <p style="font-size:13px;color:#475569;margin:0 0 12px">
    Complete directory of all <b>{ki_counts['mega']} Mega Stones</b>, <b>{ki_counts['form']} Form Items</b> (Orbs, Plates, Memories, Ogerpon Masks, Splicers), <b>{ki_counts['tool']} Key Tools &amp; Cosplay Pikachu Costumes</b>, <b>{ki_counts['evo']} Evolution Items</b>, <b>{ki_counts['battle']} Competitive Battle Items</b> (PWT Veteran &amp; Goldenrod Dept. Store 3F), and <b>{ki_counts['stat']} Stat &amp; Training Items</b>. Click any row for full item details.
  </p>
  <div class="filter-bar">
    <input id="ki-q" type="search" placeholder="Search Mega Stone, Form Item, Tool, NPC, or location (e.g. Lucarionite, Mask, Coin Case, Boots)..." oninput="filterKeyItems()">
    <button type="button" class="pill-toggle active" data-kcat="all" onclick="setKeyItemCat(this,'all')">All ({len(key_item_rows)})</button>
    <button type="button" class="pill-toggle" data-kcat="mega" onclick="setKeyItemCat(this,'mega')">💎 Mega Stones ({ki_counts['mega']})</button>
    <button type="button" class="pill-toggle" data-kcat="form" onclick="setKeyItemCat(this,'form')">🔮 Form Items ({ki_counts['form']})</button>
    <button type="button" class="pill-toggle" data-kcat="tool" onclick="setKeyItemCat(this,'tool')">🗝 Tools &amp; Costumes ({ki_counts['tool']})</button>
    <button type="button" class="pill-toggle" data-kcat="evo" onclick="setKeyItemCat(this,'evo')">🧬 Evo Items ({ki_counts['evo']})</button>
    <button type="button" class="pill-toggle" data-kcat="battle" onclick="setKeyItemCat(this,'battle')">⚔ Battle Items ({ki_counts['battle']})</button>
    <button type="button" class="pill-toggle" data-kcat="stat" onclick="setKeyItemCat(this,'stat')">💊 Stat Items ({ki_counts['stat']})</button>
  </div>
  <div class="ki-grid" id="ki-grid">{"".join(key_item_rows)}</div>
  </template>
</section>

<section class="appendix" id="app-secrets">
  <div class="sec-eyebrow">Volume 1 · Appendix H</div>
  <h2 style="margin:0 0 10px;font-size:22px;font-weight:900">Hidden Secrets, Ultra Warp Ride &amp; Battle Venues</h2>

  <h4 class="sec-subhdr" style="margin-top:8px">✨ 6 Hidden Secrets &amp; Special Shiny Encounters</h4>
  <div class="sec-grid">{"".join(_secret_cards_html)}</div>

  <h4 class="sec-subhdr">🌌 Ultra Warp Ride — All 4 Wormhole Grades (120 Pokémon)</h4>
  <p style="font-size:12.5px;color:#475569;margin:0 0 10px">
    Enter Ultra Wormholes in the Postgame to encounter high-level rare Pokémon across four Wormhole Grades. Click any Pokémon to inspect its full Pokédex entry and learnset.
  </p>
  <div class="wr-grid">{"".join(_warp_cards_html)}</div>

  <h4 class="sec-subhdr">🏟 Unova Battle Venues &amp; Daily Schedules (7 Facilities)</h4>
  <div class="ven-grid">{"".join(_venue_cards_html)}</div>

  <details class="wii-box">
    <summary>🎮 Optional Aspertia Bedroom Wii Utility Menu (Egg Move Relearner &amp; Training Shortcuts)</summary>
    <p style="font-size:12px;color:#475569;margin:8px 0 0">
      Inspect the Wii console in your bedroom in Aspertia City at any time to toggle optional quality-of-life utilities, including <b>Egg Move Relearner ON</b> so the Mistralton Move Relearner teaches Egg Moves directly without breeding.
    </p>
    <div class="wii-grid">{_wii_items_html}</div>
  </details>
</section>

<section class="appendix" id="app-parity-ref">
  <div class="sec-eyebrow">Volume 1 · Appendix I</div>
  <h2 style="margin:0 0 12px;font-size:22px;font-weight:900">Wild Held Items, Shiny Odds &amp; 25-Nature Matrix</h2>
  {wild_held_html}
  {shiny_rates_html}
  {natures_matrix_html}
</section>'''

    def _clean_gen5_glyphs(s: str) -> str:
        return (
            s.replace('\u2486\u2487', 'Pokémon').replace('\\u2486\\u2487', 'Pokémon')
            .replace('\u2472\u2473', 'Pokémon').replace('\\u2472\\u2473', 'Pokémon')
            .replace('\u246d', '♂').replace('\\u246d', '♂')
            .replace('\u246e', '♀').replace('\\u246e', '♀')
        )

    # Holistic non-breaking token guard across static HTML text nodes
    # Prevents mid-token wraps like "Lv\n50", "BST\n580", "Cap\nLv 24", "31\nIVs", "Ch.\n10", "Split\n4", "Zone\n#326".
    _NB_PATS = [
        (re.compile(r'\bCap Lv (\d)'), r'Cap&nbsp;Lv&nbsp;\1'),
        (re.compile(r'\bAce Lv (\d)'), r'Ace&nbsp;Lv&nbsp;\1'),
        (re.compile(r'\bLv\.? (\d)'), r'Lv&nbsp;\1'),
        (re.compile(r'\bBST (\d)'), r'BST&nbsp;\1'),
        (re.compile(r'\b(\d+) (IVs?|EVs?)\b'), r'\1&nbsp;\2'),
        (re.compile(r'\b(Ch\.|Split|Zone|Grotto|Route|Part|Stage) (#?\d)'), r'\1&nbsp;\2'),
        (re.compile(r'\b(TM|HM) (\d)'), r'\1&nbsp;\2'),
        (re.compile(r'(\d+×) ([A-Za-z])'), r'\1&nbsp;\2'),
    ]
    def _nbsp_text_node(m: re.Match) -> str:
        txt = m.group(1)
        for pat, rep in _NB_PATS:
            txt = pat.sub(rep, txt)
        return '>' + txt + '<'

    def _polish_html(s: str) -> str:
        return re.sub(r'>([^<]+)<', _nbsp_text_node, _clean_gen5_glyphs(s))

    topbar_html = _polish_html(topbar_html)
    view_guide_inner = _polish_html(view_guide_inner)
    view_ref_inner = _polish_html(view_ref_inner)
    html_doc = topbar_html + '\n' + view_guide_inner + '\n' + view_ref_inner

    # Permanent build-time chronological invariant gate across all 13 chapters:
    # Fails the build immediately if any map, gift, rival battle, story beat, cameo, or boss
    # ever renders out of the exact order a player experiences it in-game.
    _CHRONO_CHAINS: dict[str, list[tuple[str, str]]] = {
        'ch-1': [
            ('Aspertia City map', 'id="zone-427"'),
            ('Starter Choice gift', 'id="gift-choice-unova-starter"'),
            ('Rival Hugh #1', 'id="sd-tr-161"'),
            ('Running Shoes & Town Map Tip', 'Running Shoes, Town Map &amp; National Pokédex'),
            ('Route 19 map', 'id="zone-437"'),
            ('DexNav Tip', 'DexNav — Radar Hunting, Hidden Abilities &amp; Egg Moves'),
            ('Floccesy Town map', 'id="zone-439"'),
            ('Route 20 West map', 'id="zone-446"'),
            ('Floccesy Ranch map', 'id="zone-445"'),
            ('Rival Hugh #2', 'id="sd-tr-166"'),
            ('Stage 1.4 Alder House', 'STAGE 1.4</span>'),
            ('Alder’s House Pupils', 'id="mb-tr-169"'),
            ('Medal Box Tip', 'Medal Box — Tracking Achievements Across Unova'),
            ('Pledge Grove', 'id="zone-614"'),
            ('Stage 1.5 Trainers School', 'STAGE 1.5</span>'),
            ('Aspertia Gym lobby', 'id="zone-436"'),
            ('Kalos Trio Cameo', 'id="mb-tr-821"'),
            ('Cheren courtyard', 'id="zone-489"'),
            ('Aspertia Gym trainers', 'data-gym-zone="489"'),
            ('Cheren Milestone', 'id="boss-cheren"'),
            ('C-Gear Post-Gym Tip', 'C-Gear — Bottom-Screen Hub'),
        ],
        'ch-2': [
            ('Route 20 East map', 'id="zone-44602"'),
            ('Hiker Jerome Battle', 'id="ev-44602-e1"'),
            ('Cheren Dark Grass', 'id="ev-44602-e2"'),
            ('Virbank City map', 'id="zone-448"'),
            ('Virbank Arrival Call', 'id="ev-448-e1"'),
            ('Roxie & Dad Argue', 'id="ev-448-e2"'),
            ('Virbank Complex Outer', 'id="zone-456"'),
            ('Virbank Complex Inner', 'id="zone-457"'),
            ('Foreman’s 3 Workers', 'id="mb-tr-203"'),
            ('Virbank Gym lobby', 'id="zone-455"'),
            ('Lt. Surge Cameo', 'id="mb-tr-822"'),
            ('Roxie stage', 'id="zone-502"'),
            ('Virbank Gym trainers', 'data-gym-zone="502"'),
            ('Roxie Milestone', 'id="boss-roxie"'),
            ('Post-Gym Pokéstar Stage 2.4', 'STAGE 2.4</span>'),
            ('Pokéstar Opens Event', 'id="ev-448-e3"'),
            ('Pokéstar Studios', 'id="zone-566"'),
            ('Partner Pikachu Gift', 'STUDIO REWARD GIFT · POKÉSTAR STUDIOS'),
            ('Dawn Cameo', 'id="mb-tr-867"'),
            ('Post-Gym Harbor Stage 2.5', 'STAGE 2.5</span>'),
            ('Team Plasma Harbor Ambush', 'id="mb-tr-690"'),
            ('Post-Gym Route 20 Stage 2.6', 'STAGE 2.6</span>'),
            ('Route 20 Plasma Chase', 'id="mb-tr-763"'),
        ],
        'ch-3': [
            ('Castelia City map', 'id="zone-32"'),
            ('Bicycle Key Item Tip', 'Bicycle — Instant 2×&nbsp;Speed'),
            ('Battle Company', 'id="mb-tr-501"'),
            ('Exp. Share Key Item Tip', 'Exp. Share — Safe Team Leveling'),
            ('GAME FREAK HQ', 'id="mb-tr-592"'),
            ('Castelia Sewers map', 'id="zone-495"'),
            ('Sewers Tag Battle', 'id="sd-tr-342"'),
            ('Castelia Park map', 'id="zone-500"'),
            ('Relic Passage map', 'id="zone-503"'),
            ('Route 4 South map', 'id="zone-32601"'),
            ('Stage 3.3 Castelia Gym', 'STAGE 3.3</span>'),
            ('Burgh Milestone', 'id="boss-burgh"'),
            ('Pippa Post-Gym', 'id="mb-tr-827"'),
        ],
        'ch-4': [
            ('Route 4 North map', 'id="zone-326"'),
            ('Dowsing Machine Tip', 'Dowsing Machine — Finding Invisible Hidden Items'),
            ('Colress First Test', 'id="sd-tr-358"'),
            ('Mega Evolution Key Stone Tip', 'Mega Evolution — How to Mega Evolve in Battle'),
            ('Desert Resort map', 'id="zone-158"'),
            ('Relic Castle 1F', 'id="zone-160"'),
            ('Nimbasa City map', 'id="zone-62"'),
            ('Ingo & Emmet', 'id="sd-tr-732"'),
            ('Wattson Cameo', 'id="mb-tr-833"'),
            ('Amusement Park', 'id="zone-64"'),
            ('Old Nimbasa Gym', 'id="zone-585"'),
            ('Valerie Cameo', 'id="mb-tr-823"'),
            ('Route 16', 'id="zone-383"'),
            ('Elesa Milestone', 'id="boss-elesa"'),
        ],
        'ch-5': [
            ('Route 5 map', 'id="zone-329"'),
            ('Heartbreaker Charles', 'id="mb-tr-339"'),
            ('Driftveil City map', 'id="zone-96"'),
            ('Sage Rood Dossier', 'id="sd-tr-346"'),
            ('Clay Milestone', 'id="boss-clay"'),
            ('PWT plaza', 'id="zone-191"'),
            ('PWT Stage 5.4', 'STAGE 5.4</span>'),
            ('PWT Hugh #3', 'id="sd-hugh-pwt"'),
            ('Plasma Frigate Stage 5.5', 'STAGE 5.5</span>'),
            ('Plasma Frigate Raid #1', 'id="mb-tr-372"'),
            ('Relic Passage center', 'id="zone-505"'),
            ('Relic Passage north', 'id="zone-504"'),
        ],
        'ch-6': [
            ('Route 6 map', 'id="zone-331"'),
            ('HM03 Surf Tip', 'HM03 Surf — Water Exploration &amp; Backtracking'),
            ('Deerling Gift', 'SEASONAL GIFT · ROUTE 6 RESEARCH LAB'),
            ('Clemont Cameo', 'id="mb-tr-868"'),
            ('Cave of Being', 'id="zone-517"'),
            ('Chargestone Cave 1F', 'id="zone-195"'),
            ('Mistralton City map', 'id="zone-107"'),
            ('Korrina Cameo', 'id="mb-tr-869"'),
            ('Celestial Tower 2F', 'id="zone-339"'),
            ('Skyla Milestone', 'id="boss-skyla"'),
        ],
        'ch-7': [
            ('Lentimas Town map', 'id="zone-458"'),
            ('Reversal Mountain Outer', 'id="zone-461"'),
            ('Strange House 1F', 'id="zone-462"'),
            ('Lunar Wing Tip', 'Lunar Wing — Summoning Cresselia'),
            ('Reversal Mountain Inner', 'id="zone-533"'),
            ('Reversal Mountain side caves', 'id="zone-531"'),
            ('Undella Town map', 'id="zone-412"'),
            ('Rival Hugh #4', 'id="sd-tr-378"'),
            ('Misty Cameo', 'id="mb-tr-856"'),
            ('Route 13 north', 'id="zone-37002"'),
            ('Lacunosa Town', 'id="zone-406"'),
            ('Route 12', 'id="zone-368"'),
            ('Opelucid City map', 'id="zone-120"'),
            ('Drayden Milestone', 'id="boss-drayden"'),
            ('Stage 7.4 Frozen Plaza', 'STAGE 7.4</span>'),
            ('Frozen Opelucid Vanguard', 'id="mb-tr-585"'),
            ('Stage 7.5 Zinzolin Square', 'STAGE 7.5</span>'),
            ('Zinzolin Siege', 'id="sd-tr-584"'),
            ('Stage 7.6 Shadow Triad', 'STAGE 7.6</span>'),
            ('Shadow Triad Ambush', 'id="sd-tr-583"'),
        ],
        'ch-8': [
            ('Route 9 map', 'id="zone-348"'),
            ('Shopping Mall Nine', 'id="zone-350"'),
            ('Diantha Cameo', 'id="mb-tr-857"'),
            ('Humilau City map', 'id="zone-465"'),
            ('Nessa Dossier', 'id="sd-tr-858"'),
            ('Marlon Milestone', 'id="boss-marlon"'),
            ('Route 22 Post-Gym map', 'id="zone-474"'),
            ('Stage 8.2 Route 22', 'STAGE 8.2</span>'),
            ('Colress Machine Tip', 'Colress Machine — Waking Sleeping Crustle'),
            ('Route 21 map', 'id="zone-463"'),
            ('Seaside Cave 1F', 'id="zone-515"'),
            ('Seaside Cave B1F', 'id="zone-516"'),
            ('Stage 8.3 Frigate Bridge', 'STAGE 8.3</span>'),
            ('Frigate Bridge Zinzolin', 'id="sd-tr-497"'),
            ('Stage 8.4 Frigate Deck', 'STAGE 8.4</span>'),
            ('Frigate Deck Shadow Triad', 'id="sd-tr-348"'),
        ],
        'ch-9': [
            ('Giant Chasm Cave', 'id="zone-231"'),
            ('Stage 9.1 Plasma Frigate', 'STAGE 9.1</span>'),
            ('Colress Milestone', 'id="boss-colress"'),
            ('Giant Chasm Crater', 'id="zone-232"'),
            ('Kyurem’s Cave', 'id="zone-234"'),
            ('Stage 9.2 Inner Cave', 'STAGE 9.2</span>'),
            ('Ghetsis Milestone', 'id="boss-ghetsis"'),
            ('Route 23 map', 'id="zone-475"'),
            ('Victory Road Summit', 'id="zone-594"'),
            ('Hugh Final Showdown #6', 'id="sd-tr-684"'),
            ('Pokémon League map', 'id="zone-137"'),
            ('Shauntal Milestone', 'id="boss-shauntal"'),
            ('Iris Milestone', 'id="boss-iris"'),
        ],
        'ch-10': [
            ('Striaton City map', 'id="zone-6"'),
            ('Stage 10.1 Eastern Unova', 'STAGE 10.1</span>'),
            ('Striaton Triplets', 'id="sd-tr-494"'),
            ('Gladion Beat 1', 'id="sd-tr-837"'),
            ('Dreamyard map', 'id="zone-152"'),
            ('Plumeria Beat 2A', 'id="mb-tr-845"'),
            ('Guzma Beat 2B', 'id="mb-tr-844"'),
            ('Nuvema Town map', 'id="zone-389"'),
            ('Super Rod & Old Sea Map Tip', 'Super Rod &amp; Old Sea Map'),
            ('Bianca Rematch', 'id="sd-tr-706"'),
            ('Aether Intercept Beat 3', 'id="mb-tr-846"'),
            ('Icirrus City map', 'id="zone-113"'),
            ('Brycen Rematch', 'id="mb-tr-855"'),
            ('Shadow Triad Icirrus', 'id="sd-tr-687"'),
            ('Dragonspiral Tower map', 'id="zone-206"'),
            ('King N Castle', 'id="sd-tr-5"'),
            ('King N Seasons', 'id="sd-tr-782"'),
            ('P2 Laboratory map', 'id="zone-238"'),
            ('Colress Frigate', 'id="sd-tr-852"'),
            ('Lusamine P2 Lab Beat 4', 'id="sd-tr-848"'),
            ('Mother Beast Lusamine Beat 5', 'id="sd-tr-849"'),
            ('Clay Tunnel map', 'id="zone-508"'),
            ('Stage 10.2 Distortion World', 'STAGE 10.2</span>'),
            ('Galactic Vanguard Beat 1', 'id="mb-tr-829"'),
            ('Cyrus Distortion World Beat 2', 'id="sd-tr-854"'),
            ('Alder Floccesy', 'id="sd-tr-582"'),
            ('Benga Apex', 'id="sd-tr-201"'),
            ('Cynthia Undella', 'id="sd-tr-456"'),
            ('Aspertia Postgame Return map', 'id="zone-90427"'),
            ('Oak’s Letter Tip', 'Oak’s Letter — Sailing to Flower Paradise (Shaymin)'),
            ('Flower Paradise', 'id="zone-616"'),
        ],
        'ch-11': [
            ('Olivine City map', 'id="zone-1024"'),
            ('Charlotte Cameo', 'id="mb-tr-1044"'),
            ('Cianwood City map', 'id="zone-1079"'),
            ('Eusine Cianwood', 'id="sd-tr-1060"'),
            ('Chuck Milestone', 'id="boss-chuck"'),
            ('Stage 11.2 Olivine Gym', 'STAGE 11.2</span>'),
            ('Jasmine Milestone', 'id="boss-jasmine"'),
            ('Route 39', 'id="zone-1046"'),
            ('Route 38', 'id="zone-1045"'),
            ('Ecruteak City map', 'id="zone-1044"'),
            ('Stage 11.3 Ecruteak', 'STAGE 11.3</span>'),
            ('Dance Theater Grunt', 'id="mb-tr-1073"'),
            ('Burned Tower 1F', 'id="zone-1092"'),
            ('Rival Silver #1', 'id="sd-tr-1083"'),
            ('Burned Tower basement', 'id="zone-1093"'),
            ('Morty Milestone', 'id="boss-morty"'),
            ('New Bark Town map', 'id="zone-1028"'),
            ('Lyra First Duel', 'id="sd-tr-1113"'),
        ],
        'ch-12': [
            ('Violet City map', 'id="zone-1034"'),
            ('Sprout Tower 1F', 'id="zone-1107"'),
            ('Sprout Tower 2F', 'id="zone-1108"'),
            ('Sprout Tower 3F', 'id="zone-1109"'),
            ('Elder Li Sprout Tower', 'id="mb-tr-1081"'),
            ('Falkner Milestone', 'id="boss-falkner"'),
            ('Route 32 north', 'id="zone-1036"'),
            ('Union Cave', 'id="zone-1113"'),
            ('Route 33', 'id="zone-1037"'),
            ('Azalea Town map', 'id="zone-1038"'),
            ('Slowpoke Well', 'id="zone-1123"'),
            ('Slowpoke Well Mable', 'id="mb-tr-1112"'),
            ('Bugsy Milestone', 'id="boss-bugsy"'),
            ('Ilex Forest', 'id="zone-1120"'),
            ('Goldenrod City map', 'id="zone-1040"'),
            ('Whitney Milestone', 'id="boss-whitney"'),
            ('Rival Silver #2', 'id="sd-tr-1244"'),
            ('Goldenrod Bryony', 'id="mb-tr-1147"'),
            ('Route 43 map', 'id="zone-1052"'),
            ('Stage 12.2 East Branch', 'STAGE 12.2</span>'),
            ('Lake of Rage map', 'id="zone-1053"'),
            ('Proton Lake of Rage', 'id="sd-tr-1207"'),
            ('Mahogany Town map', 'id="zone-1051"'),
            ('Aliana Mahogany', 'id="sd-tr-1181"'),
            ('Xerosic Mahogany', 'id="sd-tr-1179"'),
            ('Calem Crossover', 'id="sd-tr-1180"'),
            ('Pryce Milestone', 'id="boss-pryce"'),
            ('Ice Path 1F', 'id="zone-1238"'),
            ('Ice Path B1F', 'id="zone-1239"'),
            ('Blackthorn City map', 'id="zone-1055"'),
            ('Lyra Blackthorn', 'id="sd-tr-1251"'),
            ('Clair Milestone', 'id="boss-clair"'),
        ],
        'ch-13': [
            ('Stage 13.1 Radio Tower', 'STAGE 13.1</span>'),
            ('Radio Tower Bryony', 'id="mb-tr-1225"'),
            ('Lysandre & Yveltal', 'id="sd-tr-1235"'),
            ('Stage 13.2 Bell Tower', 'STAGE 13.2</span>'),
            ('5 Kimono Girls', 'id="mb-tr-1271"'),
            ('Bell Tower 1F', 'id="zone-1207"'),
            ('Bell Tower 2F', 'id="zone-1208"'),
            ('AZ Courtyard', 'id="sd-tr-1262"'),
            ('AZ Floette Gift', 'BELL TOWER CLIMAX GIFT'),
            ('Stage 13.3 Mt. Mortar', 'STAGE 13.3</span>'),
            ('Kiyo Mt. Mortar', 'id="mb-tr-1259"'),
            ('Kiyo Tyrogue Gift', 'MARTIAL ARTS GIFT'),
            ('Dragon’s Den map', 'id="zone-1182"'),
            ('Extreme Speed Dratini Gift', 'DRAGON MASTER’S TRIAL GIFT'),
            ('Johto Victory Road 3F', 'id="zone-1221"'),
            ('Rival Silver #3', 'id="sd-tr-1260"'),
            ('Indigo Plateau map', 'id="zone-1180"'),
            ('Will Milestone', 'id="boss-will"'),
            ('Lance Milestone', 'id="boss-lance"'),
            ('Route 28 map', 'id="zone-1234"'),
            ('Mt. Silver Summit', 'id="zone-618"'),
            ('Cynthia Sinjoh', 'id="sd-tr-1261"'),
            ('Hilda & Hilbert', 'id="sd-tr-1254"'),
            ('Red Milestone', 'id="boss-red"'),
        ],
    }
    _sec_bounds = [(m.start(), m.group(1)) for m in re.finditer(r'<section[^>]+id="([^"]+)"', html_doc)]
    _sec_pos_map: dict[str, tuple[int, int]] = {}
    for _si, (_sp, _sid) in enumerate(_sec_bounds):
        _se = _sec_bounds[_si + 1][0] if _si + 1 < len(_sec_bounds) else len(html_doc)
        _sec_pos_map[_sid] = (_sp, _se)
    _chrono_errs: list[str] = []
    missing_encounters = set(enc_by_id) - globally_rendered_eids
    if missing_encounters:
        _chrono_errs.append(f'Missing walkthrough encounter tables: {sorted(missing_encounters)}')
    if unlocked_maps:
        _chrono_errs.append(f'No matching unlock stage for maps at {list(unlocked_maps)}')
    for _cid, _chain in _CHRONO_CHAINS.items():
        if _cid not in _sec_pos_map:
            _chrono_errs.append(f'{_cid}: missing section')
            continue
        _cs, _ce = _sec_pos_map[_cid]
        _chunk = html_doc[_cs:_ce]
        _prev_pos = -1
        _prev_lbl = ''
        for _lbl, _needle in _chain:
            _p = _chunk.find(_needle)
            if _p < 0:
                _chrono_errs.append(f'{_cid}: missing "{_lbl}" ({_needle!r})')
                continue
            if _p < _prev_pos:
                _chrono_errs.append(f'{_cid}: "{_lbl}" rendered BEFORE "{_prev_lbl}" ({_p} < {_prev_pos})')
            _prev_pos = _p
            _prev_lbl = _lbl
    # Gate 2: Automatic Multi-Beat Story Arc Monotonicity Gate ("ARC · BEAT N OF M")
    # Fails the build immediately if ANY story arc's beats (1 -> 2A -> 2B -> 3 -> 4 -> 5) ever render out of order!
    _arc_beats_seen: dict[str, list[tuple[tuple[int, str], str, int]]] = defaultdict(list)
    for _bm in re.finditer(r'([A-Z0-9 ’\'-]{3,40})\s*·\s*BEAT\s+(\d+)([A-Z]?)\s+OF\s+(\d+)', html_doc):
        _arc_nm = _bm.group(1).strip()
        _b_key = (int(_bm.group(2)), _bm.group(3) or '')
        _b_lbl = f'BEAT {_bm.group(2)}{_bm.group(3)} OF {_bm.group(4)}'
        _arc_beats_seen[_arc_nm].append((_b_key, _b_lbl, _bm.start()))
    for _arc_nm, _blist in _arc_beats_seen.items():
        for _bi in range(1, len(_blist)):
            if _blist[_bi][0] < _blist[_bi - 1][0]:
                _chrono_errs.append(
                    f'Story arc "{_arc_nm}" out of order: {_blist[_bi][1]} rendered AFTER {_blist[_bi - 1][1]}'
                )

    # Gate 3: Automatic Rival Progression Gate (Hugh #1..#6 and Silver #1..#3 strictly ascending across full guide)
    for _r_nm, _r_pats in [
        ('Rival Hugh', ['id="sd-tr-161"', 'id="sd-tr-166"', 'id="sd-hugh-pwt"', 'id="sd-tr-378"', 'id="sd-tr-684"']),
        ('Rival Silver', ['id="sd-tr-1083"', 'id="sd-tr-1244"', 'id="sd-tr-1260"']),
    ]:
        _r_prev = -1
        _r_prev_s = ''
        for _rp in _r_pats:
            _rp_pos = html_doc.find(_rp)
            if _rp_pos < 0:
                _chrono_errs.append(f'{_r_nm}: missing "{_rp}"')
                continue
            if _rp_pos < _r_prev:
                _chrono_errs.append(f'{_r_nm}: "{_rp}" rendered BEFORE "{_r_prev_s}"')
            _r_prev = _rp_pos
            _r_prev_s = _rp

    # Gate 3b: Starter-synced dossier teams must render inside the card (not get claimed by route trainer strips)
    for _sv_lbl, _sv_id in [
        ('Rival Hugh #1', 'sd-tr-161'),
        ('Rival Hugh #2', 'sd-tr-166'),
        ('Rival Hugh #4', 'sd-tr-378'),
        ('Rival Hugh #5', 'sd-tr-684'),
    ]:
        _sv_pos = html_doc.find(f'id="{_sv_id}"')
        if _sv_pos < 0:
            continue
        _sv_end = html_doc.find('</article>', _sv_pos)
        _sv_art = html_doc[_sv_pos:_sv_end] if _sv_end > _sv_pos else ''
        if 'stvar-wrap' not in _sv_art:
            _chrono_errs.append(
                f'{_sv_lbl}: missing starter-synced team switcher (stvar-wrap) — '
                f'trainer_ids likely claimed by the route trainer strip before the dossier card'
            )

    # Gate 4: Compiled ROM Script Anchor Gate (verifies guide battle order against live a/0/5/6 map scripts!)
    _rom_zd = bytes(ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/1/2')]).files[0])
    _rom_scr = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/5/6')])
    def _rom_zone_has_tid(z_id: int, tid: int) -> bool:
        if z_id * 48 + 48 > len(_rom_zd):
            return False
        s_id = struct.unpack_from('<H', _rom_zd, z_id * 48 + 6)[0]
        if s_id >= len(_rom_scr.files):
            return False
        b_s = bytes(_rom_scr.files[s_id])
        return struct.pack('<HH', 0x0085, tid) in b_s or struct.pack('<HH', 0x0086, tid) in b_s
    # Dreamyard (152) script launches Guzma/Plumeria (844/845) BEFORE Nuvema Aether Foundation Intercept
    if _rom_zone_has_tid(152, 844) and html_doc.find('id="mb-tr-844"') > html_doc.find('id="mb-tr-846"'):
        _chrono_errs.append('ROM Script Gate (Zone 152): Dreamyard Team Skull must precede Nuvema Aether Intercept')
    # Live ROM Dialogue Gate (a/0/0/3): verify Aspertia Running Shoes/Town Map come AFTER Rival #1 & Route 4 Key Stone comes AFTER Colress!
    _rom_n003 = ndspy.narc.NARC(rom_rx.files[rom_rx.filenames.idOf('a/0/0/3')])
    _b169 = decode_gen5_text(bytes(_rom_n003.files[169]))
    _b169_battle = next((i for i, s in enumerate(_b169) if "Why don't you have a Pokémon battle?" in s), -1)
    _b169_shoes = next((i for i, s in enumerate(_b169) if 'Running Shoes!' in s), -1)
    if _b169_battle >= 0 and _b169_shoes > _b169_battle:
        if html_doc.find('Running Shoes, Town Map') < html_doc.find('id="sd-tr-161"'):
            _chrono_errs.append('ROM Text Gate (Bank 169): Running Shoes & Town Map must appear AFTER Rival Hugh #1')
    _b525 = decode_gen5_text(bytes(_rom_n003.files[525]))
    if any('Key Stone' in s for s in _b525):
        if html_doc.find('Mega Evolution — How to Mega Evolve in Battle') < html_doc.find('id="sd-tr-358"'):
            _chrono_errs.append('ROM Text Gate (Bank 525): Mega Evolution / Key Stone must appear AFTER Colress’s First Test on Route 4')

    # Gate 6: Complete Key Item Coverage Gate (every KEY_ITEM_TIPS card MUST be explicitly anchored & verified in _CHRONO_CHAINS!)
    _all_chain_needles = ' || '.join(nd for ch_list in _CHRONO_CHAINS.values() for _, nd in ch_list).replace('&nbsp;', ' ')
    _html_norm_sp = html_doc.replace('&nbsp;', ' ')
    for _kt_ch, _kt_list in KEY_ITEM_TIPS.items():
        for _kt_item in _kt_list:
            _kt_t_esc = html.escape(_kt_item['title'])
            if _kt_t_esc not in _all_chain_needles and _kt_item['title'][:20] not in _all_chain_needles:
                _chrono_errs.append(f'Gate 6 ({_kt_ch}): Key Item Tip "{_kt_item["title"]}" is not covered by _CHRONO_CHAINS!')
            if _kt_t_esc not in _html_norm_sp:
                _chrono_errs.append(f'Gate 6 ({_kt_ch}): Key Item Tip "{_kt_item["title"]}" was not rendered in HTML!')
    if 'SHINY ODDS: ON' in html_doc or 'Enable <b>Shiny Odds</b> in Options' in html_doc or '<span class="opt-name">SHINY SPARKLE</span>' in html_doc or '<span class="opt-name">SPEED LEVEL</span>' in html_doc or 'Move Notes:' in html_doc or 'hack consensus' in html_doc:
        _chrono_errs.append('Gate 6: Stale option row or internal dev Move Notes detected in guide HTML!')
    for _bad_tr_drawer in ('Additional Story & Side-Building Battles', 'Additional Sub-Area & Interior Trainers', 'Additional Chapter'):
        if _bad_tr_drawer in html_doc:
            _chrono_errs.append(f'Gate 6: Removed catch-all trainer drawer still present: {_bad_tr_drawer}')

    # Gate 5: Zero Postgame Spoilers in Chapters 1-9 & Ordered Postgame Return Sweep in Chapter 10
    for _ch_k in [f'ch-{i}' for i in range(1, 10)]:
        if _ch_k in _sec_pos_map:
            _cs, _ce = _sec_pos_map[_ch_k]
            _cchunk = html_doc[_cs:_ce]
            if 'Return Later — Postgame' in _cchunk or 'Unlocks Chapter&nbsp;10' in _cchunk or 'Unlocks Chapter 10' in _cchunk:
                _chrono_errs.append(f'{_ch_k}: contains Chapter 10 postgame-only pin (must only appear in Ch. 10 Postgame Return Sweep!)')
    if 'ch-10' in _sec_pos_map:
        _cs10, _ce10 = _sec_pos_map['ch-10']
        _c10 = html_doc[_cs10:_ce10]
        _pg_prev = -1
        _pg_prev_l = ''
        for _pz, _, _ in _PG_RETURN_VISIT_ORDER:
            if _pz in pg_return_by_orig_zid:
                _pn = f'id="zone-{90000 + _pz}"'
                _pp = _c10.find(_pn)
                if _pp < 0:
                    _chrono_errs.append(f'ch-10: missing Postgame Return Map {_pn}')
                elif _pp < _pg_prev:
                    _chrono_errs.append(f'ch-10: Postgame Return Map {_pn} rendered BEFORE {_pg_prev_l}')
                _pg_prev = _pp
                _pg_prev_l = _pn

    # Gate 4: 100% Map Story Event Coverage + Chronological Map-Key Links & Woven Walkthrough Order Gate
    _ev_by_zid_pos: dict[int, list[tuple[str, int, str]]] = defaultdict(list)
    for _ez, _ec, _el, _ea, _ech in all_expected_event_pins:
        if not _el or _el.strip() == 'Story Event' or _el.strip().startswith('Story Event ('):
            _chrono_errs.append(f'Zone {_ez} {_ec}: generic unlabeled map pin "{_el}"')
        if not _ea:
            _chrono_errs.append(f'Zone {_ez} {_ec} ({_el}): missing woven walkthrough anchor!')
            continue
        if f'href="#{_ea}"' not in html_doc:
            _chrono_errs.append(f'Zone {_ez} {_ec} ({_el}): missing clickable map-key link href="#{_ea}"!')
        _apos = html_doc.find(f'id="{_ea}"')
        if _apos < 0:
            _chrono_errs.append(f'Zone {_ez} {_ec} ({_el}): target anchor id="{_ea}" not found in guide HTML!')
            continue
        _ev_by_zid_pos[_ez].append((_ec, _apos, _el))
    for _ez, _items in _ev_by_zid_pos.items():
        for _ii in range(1, len(_items)):
            _pc, _pp, _pl = _items[_ii - 1]
            _cc, _cp, _cl = _items[_ii]
            if _cp < _pp:
                _chrono_errs.append(f'Zone {_ez}: {_cc} ({_cl}) rendered BEFORE {_pc} ({_pl}) in guide ({_cp} < {_pp})')

    if _chrono_errs:
        raise RuntimeError('Chronological order verification FAILED:\n  - ' + '\n  - '.join(_chrono_errs))

    # Content gate: gift card title / Where / When must each fit one line on a phone
    _long_gift = [f'{_ch}: {_k}="{_g[_k]}" ({len(_g[_k])} > {_lim})' for _ch, _gl in CHAPTER_GIFT_PAGES.items() for _g in _gl
                  for _k, _lim in (('headline', 26), ('giver', 32), ('when', 32)) if len(str(_g.get(_k, ''))) > _lim]
    if _long_gift:
        raise RuntimeError('Gift card text too long (wraps on mobile):\n  - ' + '\n  - '.join(_long_gift))

    # Content gate: Secrets & Sidequests card titles must fit one line on a phone (no wrapping titles)
    _long_sec = [f'{_ch}: {_t} ({len(_t)})' for _ch, _w in CHAPTER_WALKTHROUGHS.items() for _t, _ in _w.get('secrets', []) if len(_t) > 28]
    if _long_sec:
        raise RuntimeError('Secret titles longer than 28 chars (wrap on mobile):\n  - ' + '\n  - '.join(_long_sec))

    # Content gate: internal ROM/code identifiers (tr_822, enc_48, Zone #97, ...) must never appear in visible guide text
    _vis_txt = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)\b.*?</\1>', ' ', html_doc, flags=re.S | re.I)))
    _id_leaks = sorted(set(m.group(0) for m in re.finditer(r'\btr_\d+|\benc_\d+|\bZone ?#\s?\d+|\(Zone \d+\)|\btid[_ ]?\d+', _vis_txt)))
    if _id_leaks:
        raise RuntimeError('Internal identifiers visible in guide text: ' + ', '.join(_id_leaks[:20]))

    # Permanent CSS Syntax & Integrity Gate (validates the live Svelte web/src/styles/*.css directly!)
    _styles_dir = REPO / 'web' / 'src' / 'styles'
    _css_files = sorted(_styles_dir.glob('*.css'))
    assert _css_files, f'Missing Svelte stylesheets in {_styles_dir}!'
    for _cf in _css_files:
        _css_raw_f = _cf.read_text(encoding='utf-8')
        _css_nc = re.sub(r'/\*.*?\*/', '', _css_raw_f, flags=re.S)
        if _css_nc.count('{') != _css_nc.count('}'):
            raise RuntimeError(f'CSS brace mismatch in {_cf.name}: {_css_nc.count("{")} open vs {_css_nc.count("}")} close')
        _css_nd = re.sub(r'url\("data:[^"]*"\)', 'url()', _css_nc)
        if re.search(r'\b\d+(?:\.\d+)?vh\b', _css_nd):
            raise RuntimeError(f'Forbidden vh unit detected in {_cf.name}!')
        for _li, _cl in enumerate(_css_nc.splitlines(), 1):
            if _cl.count('"') % 2 != 0 or _cl.count("'") % 2 != 0:
                raise RuntimeError(f'Unbalanced quote in {_cf.name} line {_li}: {_cl[:120]}')

    _vs_leaks = re.findall(r'\(vs\s+[^)<"]{1,40}\)|Vanilla BB2|ORAS-formula', html_doc, re.I)
    if _vs_leaks:
        raise RuntimeError(f'Forbidden game-comparison copy found in guide HTML: {_vs_leaks[:5]}')
    _app_diff_leaks = re.findall(r'Earlier Evolution Levels|Updated Moves (?:Compendium|Reference)|Notable PokéMart Prices|Rebalanced Moves|Move &amp; Evo Changes', view_ref_inner, re.I)
    if _app_diff_leaks:
        raise RuntimeError(f'Forbidden base-game diff framing found in Reference Compendium: {_app_diff_leaks[:5]}')

    for _gb in GYM_BADGE_ORDER:
        assert f'.gb-bg-{_gb["slug"]} {{' in badge_css_rules, f'Missing CSS badge artwork for {_gb["slug"]}'
        assert f'data-badge-boss="{_gb["boss"]}"' in html_doc, f'Missing Badge Obtained bar for {_gb["boss"]}'
    assert 'id="join-avenue"' in html_doc, 'Missing Join Avenue section!'
    for _sp_z in (47502, 37002, 33102, 33702, 15502):
        assert f'id="zone-{_sp_z}"' in html_doc, f'Missing split route Part 2 zone-{_sp_z}!'

    # Gate 5: Law 13 Important Trainer Strategy Coverage (all 62/62 curriculum milestones must render strategies in the guide!)
    _missing_curr = [m['name'] for m in curr_cfg if m['name'] not in rendered_curriculum_names]
    if _missing_curr:
        raise RuntimeError(f'Law 13 Strategy Guide coverage FAILED ({len(_missing_curr)} missing): {_missing_curr}')

    # Gate 6: Form Display Name Hygiene (zero raw "F1" / "(F1)" / "(Form N)" labels in encounters, legendaries, or Pokédex!)
    _bad_form_names = [r['n'] for r in dex_json_records if re.search(r'(?:\bF\d+\b|\(Form\s+\d+\))', r['n'])]
    if _bad_form_names:
        raise RuntimeError(f'Raw form-number labels found in Pokédex ({len(_bad_form_names)}): {_bad_form_names[:10]}')
    _bad_enc_forms = re.findall(r'<b class="enc-sp">([^<]*(?:\bF\d+\b|\(Form\s+\d+\))[^<]*)</b>', view_guide_inner)
    if _bad_enc_forms:
        raise RuntimeError(f'Raw form-number labels found in Encounter cards ({len(_bad_enc_forms)}): {_bad_enc_forms[:10]}')

    # Standardize ALL ROM 10-char/12-char truncated display names & raw Trainer glyphs across rendered HTML
    from tools.vol2.vol2_lib import ROM_TRUNCATED_FULL_NAMES as _ROM_FULL_NAMES
    _sp_re = re.compile(r'\b(' + '|'.join(re.escape(k) for k in _ROM_FULL_NAMES) + r')\b', re.IGNORECASE)
    def _clean_rom_names(html_str: str) -> str:
        _parts = re.split(r'(data:image/[^"\')\s]+)', html_str)
        for _pi in range(0, len(_parts), 2):
            _seg = _parts[_pi]
            _seg = _seg.replace('⒆⒇', 'Pokémon').replace('FirstImpression', 'First Impression').replace('ExtremeSpeed', 'Extreme Speed').replace('Hi Jump Kick', 'High Jump Kick')
            _seg = _sp_re.sub(lambda _m: _ROM_FULL_NAMES[_m.group(1).lower()], _seg)
            _parts[_pi] = _seg
        return ''.join(_parts)

    topbar_html = _clean_rom_names(topbar_html)
    view_guide_inner = _clean_rom_names(view_guide_inner)
    view_ref_inner = _clean_rom_names(view_ref_inner)

    # Export directly into the Svelte 5 project (`web/`) & compact ROM snapshot (`data/guide/guide_assets.zip`)
    maps_meta_dict = {
        str(m['zid']): {
            't': m['title'],
            's': m['subtitle'],
            'w': m['w'],
            'h': m['h'],
            'e': m['enc_id'],
            'p': m['pins'],
            **({'ik': str(m['img_zid'])} if m.get('img_zid') else {}),
            **({'v': [{'k': x['k'], 'l': x['l']} for x in m['variants']]} if m.get('variants') else {}),
            **({'vp': m['var_pins']} if m.get('var_pins') else {}),
        }
        for m in maps_manifest
    }
    for _im in interior_manifest:
        maps_meta_dict[str(_im['zid'])] = {
            't': _im['title'],
            's': _im.get('subtitle', ''),
            'w': _im['w'],
            'h': _im['h'],
            'e': -1,
            'p': _im['pins'],
            'int': 1,
            'pz': int(_im.get('parent_zid', 0)),
            'pt': _im.get('parent_title', ''),
            **({'fl': _im['floors']} if _im.get('floors') else {}),
            **({'ba': _im['boss_anchor']} if _im.get('boss_anchor') else {}),
        }

    web_payload = {
        'topbar_html': topbar_html,
        'view_guide_inner': view_guide_inner,
        'view_ref_inner': view_ref_inner,
        'map_img_b64': map_img_b64,
        'rom_mon_b64': rom_mon_b64,
        'rom_mon_shiny_b64': rom_mon_shiny_b64,
        'tr_spr_b64': tr_spr_b64,
        'item_icons_b64': {k: v for k, v in item_icon_cache.items() if v},
        'type_img_list': [type_icons_b64[t] for t in TYPE_ORDER],
        'cat_img_list': [cat_icons_b64[0], cat_icons_b64[1], cat_icons_b64[2]],
        'ui_css_raw_rules': badge_css_rules.splitlines(),
        'types': TYPE_ORDER,
        'tcol': [TYPE_COLORS[t] for t in TYPE_ORDER],
        'type_eff': [[_TYPE_EFF_MAP.get(at, {}).get(dt, 1) for dt in TYPE_ORDER] for at in TYPE_ORDER],
        'gym_badges': GYM_BADGE_ORDER,
        'trk_totals_init': trk_totals_precomp,
        'tr_tid_to_key': _tr_tid_to_key_js,
        'core_payload': {
            'MAPS_META': maps_meta_dict,
            'MOVES': move_meta_js,
            'TM_STD': tm_std_js,
            'TM_EXT': tm_ext_js,
            'ITEMS_DB': items_db_js,
            'ABILITIES_DB': abilities_db_js,
            'EVO_EDGES': evo_edges_js,
            'trainers': trainer_db,
        },
        'dex_list': dex_json_records,
        'tr_mons': trainer_mon_db,
        'pf_data': pf_bundle['pf_data'],
    }
    export_web_data.export_from_builder(
        web_payload,
        snapshot_zip=OUT_SNAPSHOT,
        rom_ani_path=REPO / 'data' / 'guide' / 'rom_ani.bin',
        web_dir=REPO / 'web',
    )

    print(f'  CSS syntax & integrity gate: PASSED ({len(_css_files)} Svelte CSS files: balanced braces/quotes, 0 vh units)')
    print(f'  Law 13 important trainer strategy coverage: PASSED ({len(rendered_curriculum_names)}/{len(curr_cfg)} trainers)')
    print(f'  Chronological order gate: PASSED ({sum(len(v) for v in _CHRONO_CHAINS.values())} checkpoints + {len(_arc_beats_seen)} multi-beat arcs + Rival #1-5/#1-3 + ROM script anchors)')
    print(f'  Extracted ROM sprites: {len(rom_mon_cache)} genuine in-game Gen 1-9/Form/Mega PNGs in {MON_DIR}')
    print(f'  Decoded in-game Item Icons: {sum(1 for v in item_icon_cache.values() if v)}')
    print(f'  Encounters: {len(enc_all)} zones | Route trainers: {len(tr_routes)} | TMs: {len(tm_entries)} | Pokédex forms: {len(dex_json_records)}')


if __name__ == '__main__':
    main()
