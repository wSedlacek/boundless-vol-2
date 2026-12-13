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
UNOVA_BADGE_CAPS = [13, 18, 24, 30, 35, 41, 47, 52, 62]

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


def build_ext_tm_bit_map(rom: ndspy.rom.NintendoDSRom) -> dict[int, int]:
    """Return {move_id: tml_index (101..254)} for BB2's extended TM96-TM125 + HM07 (TML1 in a/0/2/5[1535])."""
    a9 = bytes(rom.arm9)
    ext_sig = struct.pack('<HHBBHHBB', 1024, 581, 101, 96, 1025, 264, 102, 97)
    ext_pos = a9.rfind(ext_sig)
    assert ext_pos != -1, 'Could not locate BB2 extended TM table in ARM9'
    m: dict[int, int] = {}
    off = ext_pos
    while off + 6 <= len(a9):
        iid, mid, tml_idx, _tm_num = struct.unpack_from('<HHBB', a9, off)
        if iid == 0 or mid == 0:
            break
        if tml_idx >= 101:
            m[mid] = tml_idx
        off += 6
    return m


def read_tml1_compat(tml_raw: bytes, data_id: int, ext_tm_by_move: dict[int, int]) -> set[int]:
    """Return set of extended TM move IDs compatible with `data_id` inside a/0/2/5[1535] (TML1)."""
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

# Tier 0 filler moves dropped first if a learnset exceeds 25 moves (pure low-value early bloat)
_LEARNSET_FILLER_MOVES = {
    'growl', 'tailwhip', 'leer', 'splash', 'playnice', 'holdhands',
    'watersport', 'mudsport', 'foresight', 'odorsleuth', 'miracleeye', 'bide', 'flash',
    'sandattack', 'smokescreen', 'harden', 'withdraw', 'defensecurl', 'sharpen',
    'meditate', 'focusenergy', 'laserfocus', 'mindreader', 'lockon', 'scaryface',
    'screech', 'metalsound', 'faketears', 'tickle', 'captivate', 'sweetscent',
    'stringshot', 'cottonspore', 'spite', 'grudge', 'swagger', 'flatter', 'supersonic',
    'confuseray', 'sing', 'grasswhistle', 'attract', 'block', 'meanlook', 'spiderweb',
    'stockpile', 'swallow', 'spitup', 'snatch', 'imprison', 'powerswap', 'guardswap',
    'heartswap', 'psychup', 'naturalgift', 'rototiller', 'magneticflux', 'flowerguard',
    'refresh', 'luckychant', 'mist', 'bestow', 'recycle', 'disable', 'torment',
    'gastroacid', 'worryseed', 'entrainment', 'roleplay', 'skillswap',
    'gravity', 'afteryou', 'quash',
    'rest', 'sleeptalk', 'substitute',
    'falseswipe', 'sonicboom', 'dragonrage', 'flail', 'reversal', 'wringout', 'endeavor',
    'furycutter', 'rollout', 'iceball', 'wrap', 'bind', 'clamp', 'constrict', 'firespin',
    'whirlpool', 'sandtomb', 'doubleslap', 'cometpunch', 'furyattack', 'furyswipes',
    'spikecannon', 'barrage', 'armthrust', 'twineedle', 'pinmissile', 'tackle', 'scratch',
    'pound', 'peck', 'absorb', 'ember', 'watergun', 'vinewhip', 'gust', 'thundershock',
    'powdersnow', 'confusion', 'lick', 'astonish', 'poisonsting', 'smog', 'acid',
    'mudslap', 'mudshot', 'rockthrow', 'charm', 'featherdance', 'nobleroar',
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
            prio = 0
            if n021 is not None and 0 <= mid < len(n021.files) and len(n021.files[mid]) >= 7:
                m_type = n021.files[mid][0]
                bp = n021.files[mid][3]
                prio = struct.unpack_from('<b', n021.files[mid], 6)[0]
            is_stab = 1 if (mon_types is not None and m_type in mon_types) else 0
            if nk in _LEARNSET_PROTECTED_MOVES or prio > 0:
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
    remove_moves: list[str] | None = None,
) -> bytes:
    """Merge (level, move) additions into a Gen 5 a/0/1/8 learnset, keeping sorted order, <= 25 moves (104 B cap), & 0xFFFF terminator."""
    out, _ = patch_learnset_detailed(
        raw, add_moves, lut, n021=n021, mon_types=mon_types, remove_moves=remove_moves
    )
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

    # AI flags: default 7 (Basic + CheckBadMove + Expert); add Double/Multi AI bit (0x80) for Doubles & Triples!
    default_ai = 0x87 if hdr[2] in (1, 2) else 0x07
    ai_flags = int(spec.get('ai_flags', default_ai))
    if hdr[2] in (1, 2):
        ai_flags |= 0x80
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


def disable_infinite_repel_script(n056: ndspy.narc.NARC) -> None:
    """In-place, 100% byte-length-preserving removal of BB2's Infinite Repel cheat
    from the Xtransceiver QoL common script a/0/5/6[1286] (keeps Auto Run & Close).

    - Replaces 0x0304..0x030F (`CmpVar 0x5011, 1; JumpIf EQ +14`) with
      `SetVar 0x5011 = 0; Jump +0x17` (landing cleanly on `0x0327: ListMenuAdd "Close"`),
      hiding the Infinite Repel menu option and clearing Var 0x5011 whenever the
      Xtransceiver menu is opened.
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
    # SetVar 0x5011 = 0 (6B) + Jump +0x17 -> 0x0310 + 0x17 = 0x0327 (6B)
    buf[0x0304:0x0310] = bytes.fromhex('28 00 11 50 00 00 1E 00 17 00 00 00')
    # Defense-in-depth: never allow SetVar 0x5011 = 1
    buf[0x0391:0x0397] = bytes.fromhex('28 00 11 50 00 00')
    n056.files[1286] = bytes(buf)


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


# =============================================================================
# Pokédex Habitat List (a/2/9/6[0..57]) & Area Detail Map (a/1/7/6[0..1246])
# =============================================================================
# Exact 84-entry BB2 form-slot run table (matches sBb2DexFormRuns in bb2_ui.c):
# (species, form_start, form_count, slot_base) -> file_id = 1086 + slot_base + (form - form_start)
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
    """Resolve (species, form) -> file index inside a/1/7/6 (Pokédex Area Detail Map)."""
    if form > 0:
        for sp, f_start, f_cnt, s_base in BB2_DEX_FORM_RUNS:
            if sp == species and f_start <= form < f_start + f_cnt:
                fid = 1086 + s_base + (form - f_start)
                if fid < n_files:
                    return fid
                break
    return species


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

    # Accumulate 4 seasons x 85 slots bitmasks per a/1/7/6 file ID
    masks: dict[int, list[bytearray]] = {}
    for slot_idx, eids in enumerate(slot_encs):
        for eid in eids:
            raw = n127.files[eid]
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
                            masks[fid] = [bytearray(85) for _ in range(4)]
                        masks[fid][s][slot_idx] |= bit

    n176 = ndspy.narc.NARC(n176_base.save())
    populated = 0
    for fid in range(n_files):
        m = masks.get(fid)
        if m is None:
            # Area Unknown: allYear=1, each season has none=1 + 85 zeros
            season_empty = b'\x01' + b'\x00' * 85
            n176.files[fid] = b'\x01' + season_empty * 4
        else:
            populated += 1
            s_blobs = []
            for s in range(4):
                none_flag = 0 if any(m[s]) else 1
                s_blobs.append(bytes([none_flag]) + bytes(m[s]))
            all_year = 1 if (s_blobs[0] == s_blobs[1] == s_blobs[2] == s_blobs[3]) else 0
            n176.files[fid] = bytes([all_year]) + b''.join(s_blobs)
    return n176, populated


# =============================================================================
# Boss Trainer Nature / IV / EV Override Sync (a/0/9/2[1272..1326] via AL[4])
# =============================================================================

AL4_BOSS_TR_IDS = 0x02215D5C
AL4_BOSS_TR_COUNTS = 0x02215DCA
AL4_BOSS_TR_NUM = 55


def read_boss_override_table(arm9_raw: bytes) -> list[tuple[int, int]]:
    """Read BB2's 55-entry (trainer_id, max_slots) boss override table from ARM9 AL[4]."""
    from tools.build_patch import blz_decompress, extract_autoloads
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
) -> bytes:
    """Compute a 16-byte a/0/9/2 boss override record matched to the Redux mon's actual stats & moveset."""
    orig_flags = orig_entry[0] if len(orig_entry) >= 16 else 0x07
    is_shiny = bool(orig_flags & 8)
    # Normal-mode bosses that have dedicated Challenge counterparts (Normal Iris R1=341, R2=536)
    # stay strictly EV-free with moderate IVs (22 / 25) so Challenge Mode (31 IVs + 510 EVs) is unmistakably distinct!
    if trainer_id == 341:
        use_evs = False
        ivs = [22] * 6
    elif trainer_id == 536:
        use_evs = False
        ivs = [25] * 6
    elif trainer_mode == 'Challenge':
        use_evs = True
        ivs = [31] * 6
    else:
        use_evs = bool(orig_flags & 4) or (orig_flags == 0)
        orig_ivs = list(orig_entry[2:8]) if len(orig_entry) >= 8 and orig_flags != 0 else [31] * 6
        ivs = [31 if v == 0xFF else v for v in orig_ivs]

    sid = lut.species_id(mon['species'])
    pidx = get_personal_entry_idx(n016, sid, int(mon.get('form', 0)))
    pr = read_personal(bytes(n016.files[pidx]))

    phys_cnt = spec_cnt = 0
    mon_moves_nk = {norm_key(m) for m in mon.get('moves', [])}
    for mv in mon.get('moves', []):
        mid = lut.move_id(mv)
        if 0 < mid < len(n021.files):
            cat = n021.files[mid][2]
            if cat == 1:
                phys_cnt += 1
            elif cat == 2:
                spec_cnt += 1

    # Mega Stone orientation hints (e.g. Charizardite Y -> Special, Charizardite X -> Physical)
    it_nk = norm_key(mon.get('item') or '')
    if it_nk == 'charizarditey':
        spec_cnt += 2
    elif it_nk == 'charizarditex':
        phys_cnt += 2

    is_phys = (phys_cnt > spec_cnt) or (phys_cnt == spec_cnt and pr['atk'] >= pr['spa'])
    is_wall = (phys_cnt + spec_cnt <= 1) or (
        max(pr['atk'], pr['spa']) <= 85 and (pr['hp'] + pr['def'] + pr['spd']) >= 260
    )
    is_tr_slow = ('trickroom' in team_moves_nk or 'gyroball' in mon_moves_nk) and pr['spe'] <= 55

    # Nature IDs: 2=Brave, 3=Adamant, 5=Bold, 8=Impish, 10=Timid, 13=Jolly, 15=Modest, 17=Quiet, 20=Calm, 23=Careful
    if is_wall:
        if pr['def'] >= pr['spd']:
            nature = 8 if is_phys else 5
            evs = [252, 0, 252, 0, 0, 4]
        else:
            nature = 23 if is_phys else 20
            evs = [252, 0, 4, 0, 0, 252]
    elif is_phys:
        if is_tr_slow:
            nature = 2
            evs = [252, 252, 4, 0, 0, 0]
            ivs[3] = 0
        elif pr['spe'] >= 85:
            nature = 13
            evs = [4, 252, 0, 252, 0, 0]
        else:
            nature = 3
            evs = [4, 252, 0, 252, 0, 0] if pr['spe'] >= 70 else [252, 252, 4, 0, 0, 0]
    else:
        if is_tr_slow:
            nature = 17
            evs = [252, 0, 0, 0, 252, 4]
            ivs[3] = 0
        elif pr['spe'] >= 85:
            nature = 10
            evs = [4, 0, 0, 252, 252, 0]
        else:
            nature = 15
            evs = [4, 0, 0, 252, 252, 0] if pr['spe'] >= 70 else [252, 0, 0, 0, 252, 4]

    if not use_evs:
        evs = [0, 0, 0, 0, 0, 0]

    flags = 0x03 | (0x04 if use_evs else 0) | (0x08 if is_shiny else 0)
    return struct.pack('<BB6B6B2B', flags, nature, *ivs, *evs, 0, 0)


def sync_boss_trainer_overrides(
    n092: ndspy.narc.NARC,
    arm9_raw: bytes,
    trainers_by_id: dict[int, dict],
    lut: BB2Lookup,
    n016: ndspy.narc.NARC,
    n021: ndspy.narc.NARC,
) -> int:
    """Sync all 55 BB2 boss override tables (a/0/9/2[1272..1326]) to compiled Redux boss parties."""
    boss_tbl = read_boss_override_table(arm9_raw)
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
        out = bytearray()
        for k in range(total_slots):
            orig_slot = orig[k * 16 : (k + 1) * 16] if (k + 1) * 16 <= len(orig) else b'\x00' * 16
            if k < len(t['pokemon']):
                out.extend(compute_boss_slot_override(
                    t['pokemon'][k], team_moves_nk, orig_slot, lut, n016, n021,
                    trainer_id=tid, trainer_mode=str(t.get('mode', 'Normal')),
                ))
            else:
                out.extend(b'\x00' * 16)
        n092.files[n092_idx] = bytes(out)
        synced += 1
    return synced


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
                    sp_id = lut.species_id(sl['species'])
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


