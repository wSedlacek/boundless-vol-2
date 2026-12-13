#!/usr/bin/env python3
"""
Shared binary codec & lookup library for Layer 2a: Boundless Black 2 Redux.

Reads and writes BB2 v1.0.10 + Layer 1 Base Enhanced NARCs cleanly:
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

import re
import struct
from dataclasses import dataclass
import ndspy.rom
import ndspy.narc

from research.ingest_nds_roms import decode_gen5_text, TYPES, ENC_SLOTS

BASE_ENHANCED_ROM = 'roms/boundless_black2_enhanced.nds'
REDUX_ROM_OUT     = 'build/bb2_enhanced_redux.nds'
REDUX_XDELTA_OUT  = 'output/boundless-black2-redux.xdelta'
REDUX_DATA_DIR    = 'data/redux'

TYPE_TO_ID = {t.lower(): i for i, t in enumerate(TYPES)}
CATEGORY_TO_ID = {'status': 0, 'physical': 1, 'special': 2}
BATTLE_FORMAT_TO_ID = {'single': 0, 'double': 1, 'triple': 2, 'rotation': 3}

# Doctrine Law 3: Permanently banned RNG-robbery items & OHKO/evasion cheese moves
BANNED_ITEMS = {
    'brightpowder', 'bright powder', 'lax incense', 'quick claw', "king's rock", 'kings rock', 'razor fang',
}
BANNED_MOVES = {
    'double team', 'minimize', 'sheer cold', 'fissure', 'horn drill', 'guillotine',
}

# BB2 native Unova badge level caps (AL[4] @ 0x02214940)
UNOVA_BADGE_CAPS = [15, 21, 28, 34, 38, 45, 53, 58, 74]

# Doctrine Law 8: Strict wild encounter BST ceilings per Unova split (0..7)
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


def norm_key(s: str) -> str:
    """Normalize names for typo-resistant lookup (ignores case, hyphens, spaces, apostrophes, periods)."""
    return re.sub(r"[^a-z0-9]+", "", s.lower().replace("é", "e"))


class BB2Lookup:
    """Name <-> ID resolver built directly from the Layer 1 Base Enhanced ROM."""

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
        # Species aliases for 10-char BB2 names
        sp_aliases = {
            'corviknight': 'corvknight',
            'barraskewda': 'barrskewda',
            'kilowattrel': 'kilwattrel',
            'roaringmoon': 'roarngmoon',
            'fletchinder': 'fletchindr',
            'crabominable': 'crabmnable',
            'centiskorch': 'centskorch',
            'stonjourner': 'stonjorner',
            'polteageist': 'poltegeist',
            'dudunsparce': 'dudnsparce',
            'basculegion': 'basculgion',
            'brambleghast': 'bramblghst',
            'skeledirge': 'skeledirge',
            'meowscarada': 'meowscrada',
            'squawkabilly': 'squawkbily',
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

    def species_id(self, name: str | int) -> int:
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

def get_personal_entry_idx(n016: ndspy.narc.NARC, species_id: int, form: int = 0) -> int:
    if form == 0:
        return species_id
    base = bytes(n016.files[species_id])
    form_base = struct.unpack_from('<H', base, 28)[0]
    form_cnt  = base[32]
    if form_base == 0:
        # Cosmetic forms (Sawsbuck, Deerling, Shellos, Gastrodon, Unown, Vivillon, etc.) share base personal stats
        return species_id
    if form < form_cnt and (form_base + form - 1) < len(n016.files):
        return form_base + form - 1
    raise ValueError(f'Invalid form {form} for species {species_id} (form_cnt={form_cnt}, form_base={form_base})')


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
    return bytes(buf)


def decode_evo_target(target_word: int) -> tuple[int, int]:
    """Decode a/0/1/9 target word -> (base_species_id, target_form).
    BB2 packs form-specific evolution targets as (base_id & 0x7FF) | ((target_form + 1) << 11).
    """
    base_id = target_word & 0x7FF
    hi = target_word >> 11
    target_form = (hi - 1) if hi > 0 else 0
    return base_id, target_form


def patch_evolution_levels(raw: bytes, new_level: int, target_species: int | None = None) -> bytes:
    """Update level-up evolution threshold(s) in a 42-byte a/0/1/9 evolution table."""
    buf = bytearray(raw)
    LEVEL_METHODS = {4, 9, 10, 11, 12, 13, 14, 15, 22, 23, 24, 25}
    changed = 0
    for slot in range(len(buf) // 6):
        method, param, target = struct.unpack_from('<HHH', buf, slot * 6)
        if method == 0:
            continue
        if method in LEVEL_METHODS and (target_species is None or (target & 0x7FF) == target_species):
            struct.pack_into('<H', buf, slot * 6 + 2, int(new_level))
            changed += 1
    assert changed > 0, f'No level-up evolution found to update (target_species={target_species})'
    return bytes(buf)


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


MAX_LEARNSET_MOVES = 25  # ARM9 PML_PokemonCalcLevelUpMoves/LevelUp & AL[4] Move Relearner allocate 0x68 (26 * 4 B incl. 0xFFFF terminator)

# Tier 0 filler moves dropped first if a learnset exceeds 25 moves (pure low-value early bloat)
_LEARNSET_FILLER_MOVES = {
    'growl', 'tailwhip', 'leer', 'splash', 'playnice', 'holdhands', 'babydolleyes',
    'watersport', 'mudsport', 'foresight', 'odorsleuth', 'miracleeye', 'bide', 'flash',
    'sandattack', 'smokescreen', 'harden', 'withdraw', 'defensecurl', 'sharpen',
    'meditate', 'focusenergy', 'laserfocus', 'mindreader', 'lockon', 'scaryface',
    'screech', 'metalsound', 'faketears', 'tickle', 'captivate', 'sweetscent',
    'stringshot', 'cottonspore', 'spite', 'grudge', 'swagger', 'flatter', 'supersonic',
    'confuseray', 'sing', 'grasswhistle', 'attract', 'block', 'meanlook', 'spiderweb',
    'stockpile', 'swallow', 'spitup', 'snatch', 'imprison', 'powerswap', 'guardswap',
    'heartswap', 'psychup', 'naturalgift', 'rototiller', 'magneticflux', 'flowerguard',
    'refresh', 'luckychant', 'mist', 'bestow', 'recycle', 'endure', 'disable', 'torment',
    'gastroacid', 'worryseed', 'entrainment', 'roleplay', 'skillswap', 'magiccoat',
    'gravity', 'afteryou', 'quash', 'allyswitch', 'spotlight', 'quickguard', 'wideguard',
    'craftyshield', 'matblock', 'detect', 'protect', 'rest', 'sleeptalk', 'substitute',
    'falseswipe', 'sonicboom', 'dragonrage', 'flail', 'reversal', 'wringout', 'endeavor',
    'furycutter', 'rollout', 'iceball', 'wrap', 'bind', 'clamp', 'constrict', 'firespin',
    'whirlpool', 'sandtomb', 'doubleslap', 'cometpunch', 'furyattack', 'furyswipes',
    'spikecannon', 'barrage', 'armthrust', 'twineedle', 'pinmissile', 'tackle', 'scratch',
    'pound', 'peck', 'absorb', 'ember', 'watergun', 'vinewhip', 'gust', 'thundershock',
    'powdersnow', 'confusion', 'lick', 'astonish', 'poisonsting', 'smog', 'acid',
    'mudslap', 'mudshot', 'rockthrow', 'helpinghand', 'charm', 'featherdance', 'nobleroar',
    'poisonpowder', 'safeguard', 'feint',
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

    added_mids: set[int] = set()
    for entry in add_moves:
        lv = int(entry['level'])
        mid = lut.move_id(entry['move'])
        assert 0 <= lv <= 100
        added_mids.add(mid)
        if mid not in by_mid or lv < by_mid[mid]:
            by_mid[mid] = lv

    pairs: list[tuple[int, int]] = [(lv, mid) for mid, lv in by_mid.items()]
    trimmed: list[tuple[int, int]] = []

    if len(pairs) > MAX_LEARNSET_MOVES:
        # Compute strongest BP per move type so weak redundant STABs can be dropped before tactical utility
        max_bp_by_type: dict[int, int] = {}
        if n021 is not None:
            for _, mid in pairs:
                if 0 <= mid < len(n021.files) and len(n021.files[mid]) >= 4:
                    mt = n021.files[mid][0]
                    bp = n021.files[mid][3]
                    if bp > max_bp_by_type.get(mt, 0):
                        max_bp_by_type[mt] = bp

        def _drop_rank(item: tuple[int, int]) -> tuple[int, int, int, int]:
            lv, mid = item
            if mid in added_mids:
                return (5, 1, 999, lv)
            mname = lut.move_names[mid] if 0 <= mid < len(lut.move_names) else ''
            nk = norm_key(mname)
            m_type = -1
            bp = 0
            if n021 is not None and 0 <= mid < len(n021.files) and len(n021.files[mid]) >= 4:
                m_type = n021.files[mid][0]
                bp = n021.files[mid][3]
            is_stab = 1 if (mon_types is not None and m_type in mon_types) else 0
            if nk in _LEARNSET_PROTECTED_MOVES:
                return (4, is_stab, bp if bp else 100, lv)
            if nk in _LEARNSET_FILLER_MOVES:
                return (0, is_stab, bp, lv)
            if bp > 0 and bp <= 60 and not is_stab:
                return (1, 0, bp, lv)
            if bp > 0 and bp <= 55 and is_stab and max_bp_by_type.get(m_type, 0) >= bp + 15:
                return (2, 1, bp, lv)
            return (3, is_stab, bp, lv)

        drop_order = sorted(range(len(pairs)), key=lambda idx: _drop_rank(pairs[idx]))
        to_drop = set(drop_order[: len(pairs) - MAX_LEARNSET_MOVES])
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
) -> bytes:
    """Merge (level, move) additions into a Gen 5 a/0/1/8 learnset, keeping sorted order, <= 25 moves (104 B cap), & 0xFFFF terminator."""
    out, _ = patch_learnset_detailed(raw, add_moves, lut, n021=n021, mon_types=mon_types)
    return out


def encode_trainer(orig_tr_hdr: bytes, spec: dict, lut: BB2Lookup, n016: ndspy.narc.NARC) -> tuple[bytes, bytes]:
    """Encode a trainer header (20 B) and party blob (fmt=3: 18 B/mon) from JSON spec."""
    hdr = bytearray(orig_tr_hdr)
    if len(hdr) < 20:
        hdr.extend(b'\x00' * (20 - len(hdr)))

    mons = spec['pokemon']
    assert 1 <= len(mons) <= 6, f"Trainer {spec['id']} has invalid party size {len(mons)}"

    # Determine whether we need fmt=3 (moves + held item), fmt=1 (moves only), etc. Always use fmt=3 for Redux bosses/curated teams.
    use_fmt3 = spec.get('format_flag', 3)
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

    # AI flags: default 7 (Basic + CheckBadMove + Expert); add Double AI bit (0x80) for Doubles
    default_ai = 0x87 if hdr[2] == 1 else 0x07
    ai_flags = int(spec.get('ai_flags', default_ai))
    struct.pack_into('<I', hdr, 12, ai_flags)

    if 'healer' in spec:
        hdr[16] = int(spec['healer'])
    if 'money' in spec:
        hdr[17] = int(spec['money'])

    party_buf = bytearray()
    for m in mons:
        sp_id = lut.species_id(m['species'])
        form = int(m.get('form', 0))
        lv = int(m['level'])
        assert 1 <= lv <= 100, f"Invalid level {lv} on trainer {spec['id']}"
        iv_raw = int(m.get('ivs', spec.get('default_ivs', 180)))
        assert 0 <= iv_raw <= 255

        # Ability slot resolution: allow explicit slot (1, 2, 3) OR ability name!
        ab_slot = m.get('ability_slot')
        if ab_slot is None and 'ability' in m:
            want_ab = lut.ability_id(m['ability'])
            p_idx = get_personal_entry_idx(n016, sp_id, form)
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
            raise ValueError(f'Unsupported Redux trainer format {use_fmt3}')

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
                sp_id = lut.species_id(e['species'])
                form = int(e.get('form', 0))
                sp_word = (sp_id & 0x7FF) | ((form & 0x1F) << 11)
                lv_min = int(e['min'])
                lv_max = int(e['max'])
                assert 1 <= lv_min <= lv_max <= 100
                struct.pack_into('<HBB', buf, base + idx * 4, sp_word, lv_min, lv_max)
    return bytes(buf)


def build_tm_move_map(rom: ndspy.rom.NintendoDSRom) -> dict[int, int]:
    """Return {tm_item_id: move_id} for TM01..TM125 + HM01..HM07 (standard BW2 + BB2 extended TMs)."""
    # Standard BW2 ARM9 TM table (101 u16s):
    #   indices 0..91  -> TM01..TM92 (item IDs 328..419)
    #   indices 92..97 -> HM01..HM06 (item IDs 420..425)
    #   indices 98..100 -> TM93..TM95 (item IDs 618..620: Wild Charge, Rock Smash, Snarl)
    # BB2 v1.0.10 extended ARM9 TM table (6-byte records <HHBB terminated by item_id==0):
    #   TM96..TM125 (item IDs 1024..1053) + HM07 (item ID 1178 = Rock Climb).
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
    # Locate the live v1.0.10 extended TM table (last match of TM96=Misty Terrain + TM97=Focus Punch)
    ext_sig = struct.pack('<HHBBHHBB', 1024, 581, 101, 96, 1025, 264, 102, 97)
    ext_pos = a9.rfind(ext_sig)
    if ext_pos != -1:
        off = ext_pos
        while off + 6 <= len(a9):
            iid, mid, _b4, _b5 = struct.unpack_from('<HHBB', a9, off)
            if iid == 0 or mid == 0:
                break
            tm_to_move[iid] = mid
            off += 6
    return tm_to_move


PROTECTED_ITEM_SUFFIXES = ('ite', 'ite x', 'ite y', 'ite z', 'ite g', 'plate', 'stone', 'mail', 'incense')
PROTECTED_ITEM_EXACT = {
    'townmap', 'bicycle', 'dexnav', 'keystone', 'colressmchn', 'dnasplicers', 'permit',
    'prisonbottle', 'tealmask', 'droppeditem', 'oaksletter', 'infrarecandy', 'masterball',
    'hm01', 'hm02', 'hm03', 'hm04', 'hm05', 'hm06', 'reinsofunity', 'adamantcrystal',
    'lustrousglobe', 'rustedshield', 'rustedsword', 'ovalcharm', 'shinycharm',
    # Law 9 Player Item Preservation: never overwrite unique held items on the ground!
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
    count = 0
    for entry in items:
        kind = entry['kind']
        fid = int(entry['script_file'])
        expected_old = entry['expected_old']
        new_item = entry['new_item']
        new_qty = int(entry.get('new_qty', 1))
        assert 1 <= new_qty <= 99, f'Invalid qty {new_qty} for {entry}'
        assert not is_protected_item_name(expected_old), (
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
        else:
            raise ValueError(f'Unknown economy_items kind: {kind!r}')

    for fid, buf in modified_files.items():
        n056.files[fid] = bytes(buf)
    return count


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
        elif text[i] == '\n':
            codes.append(0xFFFE)
            i += 1
        else:
            codes.append(ord(text[i]))
            i += 1
    codes.append(0xFFFF)
    return codes


def patch_gen5_dialogue_table(raw: bytes, replacements: dict[int, str]) -> bytes:
    """Replace specific strings in a single-section Gen 5 text container (a/0/0/3),
    preserving every untouched string verbatim and encrypting patched strings cleanly."""
    sec_cnt, str_cnt, _, unk, sec_off = struct.unpack_from('<HHIII', raw, 0)
    assert sec_cnt == 1 and sec_off == 16, f'Unexpected Gen 5 text header: sec_cnt={sec_cnt}, sec_off={sec_off}'
    entries: list[tuple[bytes, int, int]] = []
    for i in range(str_cnt):
        off, length, flags = struct.unpack_from('<IHH', raw, sec_off + 4 + i * 8)
        if i in replacements:
            codes = encode_gen5_dialogue_codes(replacements[i])
            n_codes = len(codes)
            key = (0x2983 * (i + 1)) & 0xFFFF
            enc = []
            for c in codes:
                enc.append(c ^ key)
                key = ((key << 3) | (key >> 13)) & 0xFFFF
            blob = struct.pack(f'<{n_codes}H', *enc)
            entries.append((blob, n_codes, 0))
        else:
            pos = sec_off + off
            entries.append((raw[pos : pos + length * 2], length, flags))

    header_table_sz = 4 + str_cnt * 8
    cur_off = header_table_sz
    table_buf = bytearray()
    str_buf = bytearray()
    for blob, length, flags in entries:
        table_buf.extend(struct.pack('<IHH', cur_off, length, flags))
        str_buf.extend(blob)
        cur_off += len(blob)
    sec_sz = header_table_sz + len(str_buf)
    out = bytearray(struct.pack('<HHIII', sec_cnt, str_cnt, sec_sz, unk, sec_off))
    out.extend(struct.pack('<I', sec_sz))
    out.extend(table_buf)
    out.extend(str_buf)
    return bytes(out)
