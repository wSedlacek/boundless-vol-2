#!/usr/bin/env python3
"""
Shared binary codec & lookup library for Layer 2: Boundless Black 2 Redux.

Reads and writes BB2 v1.1.0 + Layer 1 Base Enhanced NARCs cleanly (all 29 Redux NARCs):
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
from dataclasses import dataclass
from pathlib import Path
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
    'double team', 'minimize', 'acupressure', 'sheer cold', 'fissure', 'horn drill', 'guillotine',
}

# Redux Unova badge level caps (synced with src/difficulty_rules.c kUnovaRedux)
UNOVA_BADGE_CAPS = [13, 18, 24, 30, 35, 41, 47, 52, 62]

# Law 8p is keyed by ROM encounter table, never by a mutable display name.
UNOVA_VICTORY_ROAD = frozenset({31, *range(71, 81)})
JOHTO_VICTORY_ROAD = frozenset({198, 199, 200})
MT_SILVER = frozenset(range(137, 145))


def wild_level_ceiling(eid, split, method):
    """The Super Rod unlocks after Iris. Avoid pre-League catches above Normal Edge."""
    fishing = method.endswith('rod')
    if eid in MT_SILVER:
        return 70
    if eid in JOHTO_VICTORY_ROAD or (eid in UNOVA_VICTORY_ROAD and fishing):
        return 65
    if eid in UNOVA_VICTORY_ROAD:
        return 62
    if split in (None, 9) or fishing:
        return 58
    return 56 if split == 8 else 52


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


def build_sid_nat_dex_maps(
    lut: BB2Lookup,
    repo_root: Path | None = None,
) -> tuple[dict[int, int], dict[int, int]]:
    """Build exact verified 1:1 bijection between BB2 internal species IDs (1..649, 710..1085)
    and National Pokédex numbers (1..1025).

    NOTE: In Boundless Black 2 Enhanced, internal Gen 6–9 species IDs 710..1085 are NOT in
    National Dex order (e.g. sid 710 = Froakie #656, sid 960 = Yveltal #717). Never assume
    `nat = sid - 60`!
    """
    root = repo_root or Path(__file__).resolve().parent.parent
    nat_by_name: dict[str, int] = {}
    van_path = root / 'research' / 'vanilla_base_baseline.json'
    if van_path.is_file():
        van_sp = json.loads(van_path.read_text(encoding='utf-8')).get('species', {})
        for k, v in van_sp.items():
            if ':' in k and not k.startswith('ident:'):
                p0, p1 = k.split(':', 1)
                if p0.isdigit() and p1 == '0' and v.get('name'):
                    nat_by_name[norm_key(v['name'])] = int(p0)
    dex_path = root / 'data' / 'redux' / 'pokedex_entries.json'
    if dex_path.is_file():
        dex_sp = json.loads(dex_path.read_text(encoding='utf-8')).get('species', {})
        for k, v in dex_sp.items():
            snm = v.get('species_name') or v.get('name') or ''
            dn = int(v.get('dex_number') or (k if str(k).isdigit() else 0) or 0)
            if snm and dn > 0:
                nat_by_name.setdefault(norm_key(snm), dn)

    sid_to_nat: dict[int, int] = {i: i for i in range(1, 650)}
    for sid in range(710, min(1086, len(lut.species_names))):
        raw_nm = lut.species_names[sid]
        full_nm = canonical_species_name(raw_nm)
        nk = norm_key(full_nm)
        if nk not in nat_by_name:
            raise ValueError(f'Unresolved ROM species sid={sid} ({raw_nm!r} -> {full_nm!r}) in National Dex lookup')
        sid_to_nat[sid] = nat_by_name[nk]

    nat_to_sid = {nat: sid for sid, nat in sid_to_nat.items()}
    if len(sid_to_nat) != 1025 or len(nat_to_sid) != 1025 or set(nat_to_sid) != set(range(1, 1026)):
        raise ValueError(
            f'ROM sid <-> NatDex bijection failed: {len(sid_to_nat)} sids -> {len(nat_to_sid)} unique NatDex IDs'
        )
    return sid_to_nat, nat_to_sid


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
    if not 0 < form < form_cnt:
        raise ValueError(f'Invalid form {form} for species {species_id} (form_cnt={form_cnt}, form_base={form_base})')
    if form_base == 0:
        # Cosmetic forms (Sawsbuck, Deerling, Shellos, Gastrodon, Unown, Vivillon, etc.) share base personal stats
        return species_id
    if (form_base + form - 1) < len(n016.files):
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
    """Decode a/0/1/9 target word -> (base_species_id, target_form).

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
            if replace_method not in (36, 37, 39) or not target_species or not 2 <= new_level <= 100:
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
        if entry.get('replace_level') or mid not in by_mid or lv < by_mid[mid]:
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


SOUVENIRS = (
    'S.S. Ticket', 'SlowpokeTail', 'Lost Item', 'Pass', 'Machine Part', 'Rainbow Wing',
    'Mystery Egg', 'Tidal Bell', 'Jade Orb', 'Enigma Stone', 'Dragon Skull', 'Mt. Silver Pass',
)


def souvenir_descriptions(lut):
    return {lut.item_id(name): ('A collectible from Mt. Silver.\nYou do not need it to enter.' if name == 'Mt. Silver Pass'
                                else 'A collectible from Johto.\nKeep it as a souvenir.')
            for name in SOUVENIRS}


def encode_trainer(orig_tr_hdr: bytes, spec: dict, lut: BB2Lookup, n016: ndspy.narc.NARC) -> tuple[bytes, bytes]:
    """Encode a trainer header (20 B) and party blob (fmt=3: 18 B/mon) from JSON spec."""
    hdr = bytearray(orig_tr_hdr)
    if len(hdr) < 20:
        hdr.extend(b'\x00' * (20 - len(hdr)))

    mons = spec['pokemon']
    assert 1 <= len(mons) <= 6, f"Trainer {spec['id']} has invalid party size {len(mons)}"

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
        # Offset Redux's tighter level-cap curve (~14.5% lower avg trainer level) so player prize-money income stays generous
        hdr[17] = min(255, max(hdr[17] + 1, int(round(hdr[17] * 1.20))))

    if spec.get('victory_item'):
        reward = lut.item_id(spec['victory_item'])
        if struct.unpack_from('<H', hdr, 18)[0] not in (0, reward):
            raise ValueError(f"Trainer {spec['id']} already has a different victory reward")
        struct.pack_into('<H', hdr, 18, reward)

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


# Per-trainer overrides for Redux victory_item reward dialogue (a/0/8/9, a/0/9/0, a/0/0/2[381]).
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
# Law 12: Three-Tier Difficulty Nature / IV / EV Engine (a/0/9/2[1329] 'TR3D')
#   + Legacy Boss Override Sync (a/0/9/2[1272..1328] via AL[4])
# =============================================================================

AL4_BOSS_TR_IDS = 0x02216D20
AL4_BOSS_TR_COUNTS = 0x02216D92
AL4_BOSS_TR_NUM = 57
TR3D_FILE_IDX = 1329
TR3D_MAGIC = b'TR3D'
TR3D_TRAINER_COUNT = 1272
TR3D_STRIDE = 288  # 3 difficulties (Easy=0, Normal=1, Challenge=2) * 6 slots * 16 B

# Story-incompetent trainers (Law 12: intentionally modest/unfocused even late-game)
TR3D_INCOMPETENT_TIDS: frozenset[int] = frozenset({4, 706, 707, 708})  # Bianca (all fights)

# Forced Lv 5 opening starter mirror duel (before the player can catch or buy anything!)
TR3D_OPENING_DUEL_TIDS: frozenset[int] = frozenset({161, 162, 163})  # Aspertia Hugh #1

# Elite-elite-elite Normal Mode apex trainers (Law 12: ONLY these may have at most 1 perfect Ace mon in Normal!)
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


def classify_trainer_tier(tid: int, tr: dict | None = None, max_lv: int = 0) -> str:
    """Classify any trainer ID into its Law 12 archetype tier."""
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
    return 'route_standard'


def _easy_tier_params(tier: str, lv_ref: int, is_ace: bool) -> tuple[int, int, int, bool]:
    """Return (base_iv, key_iv, ev_budget, use_nature) for Easy Mode ('Classic Rules', diff=0) under Law 12.

    Provides light, organic classic-Pokémon stat progression strictly below Normal Mode on every
    trainer and slot (Law 12a), keeping Neutral Natures everywhere except Pinnacle Aces.
    """
    if tier == 'incompetent':
        if lv_ref <= 50:
            return (4, 4, 0, False)
        return (6, 6, 16, False)

    if tier == 'opening_duel':
        return (2, 4, 0, False)

    if tier == 'pinnacle':
        if is_ace:
            return (15, 20, 240, True)
        if lv_ref <= 66:
            return (12, 16, 176, False)
        if lv_ref <= 90:
            return (13, 17, 192, False)
        return (14, 18, 208, False)

    if tier == 'iconic':
        if lv_ref <= 14:
            return (4, 7 if is_ace else 6, 0, False)
        if lv_ref <= 22:
            return (5, 9 if is_ace else 8, 24 if is_ace else 16, False)
        if lv_ref <= 30:
            return (7, 11 if is_ace else 10, 56 if is_ace else 40, False)
        if lv_ref <= 36:
            return (8, 13 if is_ace else 11, 88 if is_ace else 68, False)
        if lv_ref <= 43:
            return (9, 14 if is_ace else 13, 120 if is_ace else 96, False)
        if lv_ref <= 52:
            return (11, 16 if is_ace else 14, 156 if is_ace else 128, False)
        if lv_ref <= 61:
            return (12, 17 if is_ace else 16, 188 if is_ace else 160, False)
        if lv_ref <= 79:
            return (13, 18 if is_ace else 17, 208 if is_ace else 180, False)
        return (14, 19 if is_ace else 18, 220 if is_ace else 192, False)

    if tier == 'route_elite':
        if lv_ref <= 22:
            return (4, 6, 0, False)
        if lv_ref <= 32:
            return (6, 9, 32, False)
        if lv_ref <= 43:
            return (7, 11, 64, False)
        if lv_ref <= 54:
            return (9, 13, 96, False)
        if lv_ref <= 66:
            return (11, 15, 136, False)
        if lv_ref <= 76:
            return (12, 16, 164, False)
        return (13, 17, 184, False)

    # route_standard
    if lv_ref <= 14:
        return (1, 2, 0, False)
    if lv_ref <= 22:
        return (2, 4, 0, False)
    if lv_ref <= 30:
        return (4, 6, 0, False)
    if lv_ref <= 38:
        return (5, 8, 24, False)
    if lv_ref <= 47:
        return (7, 10, 48, False)
    if lv_ref <= 57:
        return (8, 12, 76, False)
    if lv_ref <= 74:
        return (10, 14, 104, False)
    return (11, 15, 132, False)


def _normal_tier_params(tier: str, lv_ref: int, is_ace: bool) -> tuple[int, int, int, bool]:
    """Return (base_iv, key_iv, ev_budget, use_nature) for Normal Mode (diff=1) under Law 12."""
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
            return (23, 28, 420, True)
        if lv_ref <= 90:
            return (24, 29, 444, True)
        return (25, 29, 460, True)

    if tier == 'iconic':
        if lv_ref <= 14:
            return (8, 14 if is_ace else 12, 48 if is_ace else 32, False)
        if lv_ref <= 22:
            return (10, 16 if is_ace else 14, 88 if is_ace else 64, False)
        if lv_ref <= 30:
            return (12, 19 if is_ace else 17, 152 if is_ace else 120, True)
        if lv_ref <= 36:
            return (14, 22 if is_ace else 20, 220 if is_ace else 180, True)
        if lv_ref <= 43:
            return (16, 25 if is_ace else 22, 288 if is_ace else 240, True)
        if lv_ref <= 52:
            return (18, 27 if is_ace else 25, 360 if is_ace else 312, True)
        if lv_ref <= 61:
            return (20, 29 if is_ace else 27, 424 if is_ace else 384, True)
        if lv_ref <= 79:
            return (22, 30 if is_ace else 28, 452 if is_ace else 416, True)
        return (23, 30 if is_ace else 29, 468 if is_ace else 436, True)

    if tier == 'route_elite':
        if lv_ref <= 22:
            return (8, 13, 48, False)
        if lv_ref <= 32:
            return (11, 16, 104, False)
        if lv_ref <= 43:
            return (14, 20, 180, False)
        if lv_ref <= 54:
            return (17, 23, 260, False)
        if lv_ref <= 66:
            return (20, 26, 352, True)
        if lv_ref <= 76:
            return (22, 28, 404, True)
        return (23, 29, 428, True)

    # route_standard
    if lv_ref <= 14:
        return (4, 6, 0, False)
    if lv_ref <= 22:
        return (6, 9, 20, False)
    if lv_ref <= 30:
        return (8, 12, 48, False)
    if lv_ref <= 38:
        return (10, 15, 92, False)
    if lv_ref <= 47:
        return (13, 18, 148, False)
    if lv_ref <= 57:
        return (16, 22, 212, False)
    if lv_ref <= 74:
        return (18, 24, 280, False)
    return (20, 26, 340, False)


def _challenge_tier_params(tier: str, lv_ref: int, is_ace: bool) -> tuple[int, int, int, bool]:
    """Return (base_iv, key_iv, ev_budget, use_nature) for Challenge Mode (diff=2) under Law 12."""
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
            return (20, 28 if is_ace else 26, 252 if is_ace else 192, True)
        if lv_ref <= 22:
            return (22, 30 if is_ace else 28, 320 if is_ace else 260, True)
        if lv_ref <= 30:
            return (25, 31 if is_ace else 30, 404 if is_ace else 340, True)
        if lv_ref <= 36:
            return (28, 31, 468 if is_ace else 420, True)
        if lv_ref <= 43:
            return (30, 31, 508 if is_ace else 476, True)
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

    # route_standard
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
    sid: int,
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
) -> bytes:
    """Compute a 16-byte Law 12 (flags, nature, ivs[6], evs[6], 0, 0) record for (slot, diff=0|1|2)."""
    pidx = get_personal_entry_idx(n016, sid, form)
    pr = read_personal(bytes(n016.files[pidx]))

    phys_cnt = spec_cnt = 0
    mon_moves_nk: set[str] = set()
    for mid in move_ids:
        if 0 < mid < len(n021.files):
            mnk = norm_key(lut.move_names[mid]) if mid < len(lut.move_names) else ''
            if mnk:
                mon_moves_nk.add(mnk)
            cat = n021.files[mid][2]
            if cat == 1 and mnk != 'bodypress':
                phys_cnt += 1
            elif cat == 2:
                spec_cnt += 1

    if item_nk == 'charizarditey':
        spec_cnt += 2
    elif item_nk == 'charizarditex':
        phys_cnt += 2

    _RECOV_MOVES = {'roost', 'recover', 'slackoff', 'softboiled', 'moonlight', 'synthesis', 'morningsun', 'shoreup', 'milkdrink', 'strengthsap'}
    _DEF_BOOST_MOVES = {'irondefense', 'cottonguard', 'acidarmor', 'barrier', 'curse', 'coil', 'bulkup'}
    has_body_press = 'bodypress' in mon_moves_nk
    has_recov = bool(mon_moves_nk & _RECOV_MOVES)
    has_def_boost = bool(mon_moves_nk & _DEF_BOOST_MOVES)
    is_def_bruiser = (has_body_press and (has_def_boost or has_recov or pr['def'] >= 100)) or (
        pr['def'] >= 115 and has_recov and (phys_cnt + spec_cnt <= 2)
    )
    is_phys = (phys_cnt > spec_cnt) or (phys_cnt == spec_cnt and pr['atk'] >= pr['spa'])
    is_wall = (phys_cnt + spec_cnt <= 1) or (
        max(pr['atk'], pr['spa']) <= 85 and (pr['hp'] + pr['def'] + pr['spd']) >= 260
    )
    is_tr_slow = ('trickroom' in team_moves_nk or 'gyroball' in mon_moves_nk) and pr['spe'] <= 55

    # Gen 5 stat indices: 0=HP, 1=Atk, 2=Def, 3=Spe, 4=SpA, 5=SpD
    # Nature IDs: 0=Hardy, 2=Brave, 3=Adamant, 5=Bold, 8=Impish, 10=Timid, 13=Jolly, 15=Modest, 17=Quiet, 20=Calm, 23=Careful
    if is_def_bruiser:
        opt_nature = 8 if (phys_cnt > 0 or not spec_cnt) else 5
        primary, secondary, tertiary = 2, 0, (1 if phys_cnt > 0 else 5)
    elif is_wall:
        if pr['def'] >= pr['spd']:
            opt_nature = 8 if is_phys else 5
            primary, secondary, tertiary = 0, 2, 5
        else:
            opt_nature = 23 if is_phys else 20
            primary, secondary, tertiary = 0, 5, 2
    elif is_phys:
        if is_tr_slow:
            opt_nature = 2
            primary, secondary, tertiary = 1, 0, 2
        elif pr['spe'] >= 85:
            opt_nature = 13
            primary, secondary, tertiary = 1, 3, 0
        else:
            opt_nature = 3
            primary = 1
            secondary, tertiary = (3, 0) if pr['spe'] >= 70 else (0, 2)
    else:
        if is_tr_slow:
            opt_nature = 17
            primary, secondary, tertiary = 4, 0, 5
        elif pr['spe'] >= 85:
            opt_nature = 10
            primary, secondary, tertiary = 4, 3, 0
        else:
            opt_nature = 15
            primary = 4
            secondary, tertiary = (3, 0) if pr['spe'] >= 70 else (0, 5)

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
    # Belly Drum + Sitrus Berry parity: ensure even max HP at the LIVE battle level (using real a/0/1/2 zone offset when available!)
    if 'bellydrum' in mon_moves_nk and item_nk == 'sitrusberry' and not scattered:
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
    trainer_max_lv: int = 0,
    trainer_spec: dict | None = None,
    is_ace: bool = False,
) -> bytes:
    """Compute a 16-byte a/0/9/2 override record using Law 12's unified 3-tier engine."""
    orig_flags = orig_entry[0] if len(orig_entry) >= 16 else 0x07
    is_shiny = bool(mon['shiny']) if 'shiny' in mon else bool(orig_flags & 8)
    sid = lut.species_id(mon['species'])
    form = int(mon.get('form', 0))
    move_ids = [lut.move_id(m) for m in mon.get('moves', [])]
    item_nk = norm_key(mon.get('item') or '')
    lv_ref = trainer_max_lv or int(mon.get('level', 60))
    tier = classify_trainer_tier(trainer_id, trainer_spec, lv_ref)
    diff = 2 if trainer_mode == 'Challenge' else (0 if trainer_mode == 'Easy' else 1)
    return compute_trainer_slot_spread(
        sid=sid, form=form, move_ids=move_ids, item_nk=item_nk,
        team_moves_nk=team_moves_nk, lut=lut, n016=n016, n021=n021,
        tier=tier, diff=diff, lv_ref=lv_ref, is_ace=is_ace, is_shiny=is_shiny,
        slot_lv=int(mon.get('level', lv_ref)),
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
        out.append({'species_id': sp, 'form': fm, 'level': lv, 'item_id': item_id, 'move_ids': mvs})
    return out


CHALLENGE_PARTIES = range(871, 931)


def party_signature(party):
    """Compare gameplay changes independently of encoding, IVs and move order."""
    return tuple((frozenset(norm_key(m) for m in member['moves']), norm_key(member.get('item') or ''))
                 for member in party)


def challenge_team(tr):
    """Keep encounter identity, species, ability, level and format fixed."""
    plan = tr['challenge']
    if not plan['title'] or not plan['plan'] or len(set(plan['responses'])) < 2:
        raise ValueError(f"Incomplete challenge tactic tr_{tr['id']}")
    party = []
    for mon, edit in zip(tr['pokemon'], plan['sets'], strict=True):
        if set(edit) != {'moves', 'item'} or not 1 <= len(set(edit['moves'])) == len(edit['moves']) <= 4:
            raise ValueError(f"Invalid challenge set tr_{tr['id']}")
        party.append({**mon, **edit})
    if party_signature(party) == party_signature(tr['pokemon']):
        raise ValueError(f"Law 19: tr_{tr['id']} must change a move or held item in Challenge")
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
    """Sync legacy 55 boss overrides (a/0/9/2[1272..1326]) AND build full 1,272x3 Law 12 TR3D table at a/0/9/2[1329]."""
    _z012_buf = bytes(n012.files[0]) if (n012 is not None and n012.files) else b''
    def _zone_off_for_tid(t_spec: dict | None, tid_: int) -> int | None:
        if not _z012_buf:
            return None
        zid = t_spec.get('zone_id') if isinstance(t_spec, dict) else None
        if zid is None:
            zid = {497: 561, 1059: 1087}.get(tid_)
        if zid is not None and 0 <= int(zid) < len(_z012_buf) // 48:
            off_val = _z012_buf[int(zid) * 48 + 35] >> 5
            return min(4, off_val) if int(zid) < 640 and off_val == 5 else off_val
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

    # 2. Build complete 1,272-trainer x 3-difficulty Law 12 TR3D table at a/0/9/2[1329]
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
                    lut.species_id(p['species']),
                    int(p.get('form', 0)),
                    [lut.move_id(m) for m in p.get('moves', [])],
                    norm_key(p.get('item') or ''),
                    is_sh,
                    int(p['level']),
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
                    rm['species_id'], rm['form'], rm['move_ids'], norm_key(it_nm), k in sh_orig, rm['level'],
                ))
        else:
            tr3d.extend(b'\x00' * TR3D_STRIDE)
            continue

        tier = classify_trainer_tier(tid, t, lv_ref)
        for diff in (0, 1, 2):
            for k in range(6):
                if k < n_mons:
                    sid, fm, mv_ids, it_nk, is_sh, slv = mons_meta[k]
                    if 0 < sid < len(n016.files):
                        tr3d.extend(compute_trainer_slot_spread(
                            sid=sid, form=fm, move_ids=mv_ids, item_nk=it_nk,
                            team_moves_nk=team_moves_nk, lut=lut, n016=n016, n021=n021,
                            tier=tier, diff=diff, lv_ref=lv_ref,
                            is_ace=(k == n_mons - 1), is_shiny=is_sh, slot_lv=slv,
                            zone_off=_zone_off_for_tid(t, tid),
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
                'species_id': sp,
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
    a/0/1/8, and a/0/2/5[1687] (TML1) so Mega forms stay 100% consistent with Redux:

    1. Applies explicit `mega_overrides` (e.g., upgraded Mega abilities in a/0/6/5[1017],
       curated stat-cap refinements, or explicit type overrides).
    2. Mirrors every Mega's authoritative a/0/6/5[1017] ability into a/0/1/6
       (`ability1 = ability2 = ability_hidden = mega_ability`, with B2\\x01 extended encoding
       when ability_id >= 256).
    3. Propagates vanilla BB2 per-stat Mega transformation deltas onto Redux Form 0 stats
       (`redux_mega[s] = clamp(redux_base[s] + (vanilla_mega[s] - vanilla_base[s]), 1, 255)`),
       guaranteeing `mega.hp == base.hp` and zero unintended BST shrinkage or stat drops.
    4. Propagates Redux base retypes to any Mega whose vanilla form kept the base form's
       type pair (while preserving intentional Mega type changes like Charizard Y, Pinsir,
       Feraligatr, Absol Z, etc.).
    5. Syncs every Mega form's a/0/1/8 learnset, a/0/1/6 TM01-TM95 bits, and TML1 TM96-TM199
       bits to its Redux Form 0 entry.
    """
    ovr_by_key: dict[tuple[int, int], dict] = {}
    for o in mega_overrides or []:
        sid = lut.species_id(o['species'])
        fm = int(o['form'])
        ovr_by_key[(sid, fm)] = o

    buf_mega = bytearray(n065.files[MEGA_TABLE_FILE_IDX])
    records = parse_mega_table(bytes(buf_mega), lut)

    # 1. Apply ability overrides directly to a/0/6/5[1017] (handles duplicate rows like Necrozma)
    ab_overrides_applied = 0
    for rec in records:
        key = (rec['species_id'], rec['form'])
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
        sp = rec['species_id']
        fm = rec['form']
        key = (sp, fm)
        if key in seen:
            continue
        seen.add(key)

        p0 = get_personal_entry_idx(n016, sp, 0)
        pf = get_personal_entry_idx(n016, sp, fm)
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

        # 3. Stats: apply exact vanilla per-stat delta onto Redux Form 0 (+ optional curated cap override)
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

        # 4. Types: explicit override, or propagate Redux base retype if vanilla Mega kept base type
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
        # 5a. Sync TM01-TM95 + HM01-HM06 compatibility bitmask (bytes 40..52 = 0x28..0x35 in a/0/1/6)
        new_pf[0x28:0x35] = bytes(n016.files[p0])[0x28:0x35]
        n016.files[pf] = bytes(new_pf)

        # 5b. Sync a/0/1/8 level-up learnset to Redux Form 0
        if p0 < len(n018.files) and pf < len(n018.files):
            n018.files[pf] = bytes(n018.files[p0])

        # 5c. Sync TML1 TM96-TM125 compatibility bits to Redux Form 0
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
# Non-Mega Alternate Form Learnset & TM Parity (Law 8t)
# =============================================================================
# Forms explicitly exempt from inheriting Form 0's Redux-added level-up moves / TMs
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


def is_distinct_non_mega_form(
    sp: int,
    fm: int,
    pidx: int,
    n016_vanilla: ndspy.narc.NARC,
    n018_vanilla: ndspy.narc.NARC,
    lut: BB2Lookup,
) -> bool:
    """Return True iff non-Mega form (sp, fm) is intentionally exempt from Law 8t Form 0 move/TM parity."""
    sp_name = lut.species_names[sp] if sp < len(lut.species_names) else ''
    if (sp_name, fm) in INTENTIONAL_DISTINCT_FORMS:
        return True
    # Castform weather shifts (Sunny/Rainy/Snowy) are mid-battle Forecast forms -> always sync to Form 0!
    if sp == 351:
        return False
    p0_v = read_personal(bytes(n016_vanilla.files[sp]))
    pf_v = read_personal(bytes(n016_vanilla.files[pidx]))
    same_type_v = (p0_v['type1'], p0_v['type2']) == (pf_v['type1'], pf_v['type2'])
    same_ls_v = (
        sp < len(n018_vanilla.files)
        and pidx < len(n018_vanilla.files)
        and bytes(n018_vanilla.files[sp]) == bytes(n018_vanilla.files[pidx])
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
    """Propagate Redux Form 0 level-up moves, TM01-TM95, and TML1 TM96-TM125 additions onto all
    non-Mega cosmetic/alternate/mid-battle forms (Law 8t) unless intentionally distinct
    (regional forms or explicitly declared in INTENTIONAL_DISTINCT_FORMS).

    - Forms whose vanilla learnset was identical to Form 0 receive Redux Form 0's exact learnset.
    - Forms with unique signature moves (e.g., Cosplay Pikachu, Kyurem-W/B, Eternal Floette,
      Lycanroc-Dusk, Indeedee-F, Zygarde) merge every Redux-added Form 0 move while preserving
      their unique signature moves and ARM9's 25-move learnset ceiling.
    - Newly added TM01-TM95 and TML1 TM96-TM125 bits on Form 0 are OR'd onto each synced form.
    """
    mega_recs = parse_mega_table(bytes(n065.files[MEGA_TABLE_FILE_IDX]), lut)
    mega_pidxs = {get_personal_entry_idx(n016, r['species_id'], r['form']) for r in mega_recs}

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

        # Compute Form 0 Redux deltas against vanilla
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

        if not added_ls_pairs and not has_added_tm and not added_tml_rows and ls0_van_raw == ls0_rx_raw:
            continue

        for fm in range(1, fc):
            pidx = fb + fm - 1
            if pidx >= len(n016.files) or pidx in mega_pidxs:
                continue
            if is_distinct_non_mega_form(sp, fm, pidx, n016_vanilla, n018_vanilla, lut):
                continue

            changed_any = False

            # 1. Sync level-up learnset (a/0/1/8)
            if sp < len(n018.files) and pidx < len(n018.files):
                lsf_van_raw = bytes(n018_vanilla.files[pidx])
                lsf_cur_raw = bytes(n018.files[pidx])
                if lsf_van_raw == ls0_van_raw and lsf_cur_raw == lsf_van_raw:
                    # Identical vanilla learnset and not individually customized -> mirror Redux Form 0 exactly!
                    if ls0_rx_raw != lsf_cur_raw:
                        n018.files[pidx] = ls0_rx_raw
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
                        p_raw = bytes(n016.files[pidx])
                        mon_types = (p_raw[6], p_raw[7]) if len(p_raw) >= 8 else None
                        n018.files[pidx] = patch_learnset(
                            lsf_cur_raw, to_add, lut, n021=n021, mon_types=mon_types,
                        )
                        ls_synced += 1
                        changed_any = True

            # 2. Sync added TM01-TM95 bits (a/0/1/6 bytes 0x28..0x35)
            if has_added_tm:
                pf_buf = bytearray(n016.files[pidx])
                tm_mod = False
                for i in range(13):
                    if added_tm_mask[i] and (pf_buf[0x28 + i] & added_tm_mask[i]) != added_tm_mask[i]:
                        pf_buf[0x28 + i] |= added_tm_mask[i]
                        tm_mod = True
                if tm_mod:
                    n016.files[pidx] = bytes(pf_buf)
                    tm_synced += 1
                    changed_any = True

            # 3. Sync added TML1 TM96-TM125 bits (a/0/2/5[1535])
            if added_tml_rows and pidx < tml_entries:
                db, dm = pidx >> 3, 1 << (pidx & 7)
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
    exp_sp = lut.species_id(spec['species'])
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
        exp_sp = lut.species_id(gp['species'])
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
            exp_sp = int(sp_cfg['species_var']) if 'species_var' in sp_cfg else lut.species_id(sp_cfg['species'])
            assert got_op == exp_op, f'a/0/5/6[{scr_id}]@{off}: opcode {got_op:#x} != expected {exp_op:#x}'
            assert got_sp == exp_sp, f'a/0/5/6[{scr_id}]@{off}: sp={got_sp:#x} != expected {exp_sp:#x}'
            assert got_lv == exp_old, f'a/0/5/6[{scr_id}]@{off}: lv={got_lv} != expected {exp_old}'
            struct.pack_into('<H', buf, off + 8, new_lv)
        else:
            got_op, got_sp, got_lv = struct.unpack_from('<HHH', buf, off)
            exp_sp = int(sp_cfg['species_var']) if 'species_var' in sp_cfg else lut.species_id(sp_cfg['species'])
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
# Compiled-ROM HM & Zone-Split Reachability Analyzer (Law 8s & Strategy Maps)
# =============================================================================
# Canonical Unova HM unlock splits in B2W2 / Boundless Black 2 Redux:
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
# Law 8y: Canonical Logical-Area Map, Base-Stage Catchability, Multi-Area Floor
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

# Principled Law 8y-ii Multi-Route Floor (>=2 logical areas) exemptions:
# Starters (Law 8m), Johto Paradox landmarks, Fossils, Law 8c non-pseudo Ultra-Rares, & 6 Lore Specials.
LAW8Y_MULTI_AREA_EXEMPT_FAMILIES: frozenset[str] = frozenset(
    norm_key(x) for x in (
        # 27 Starters (governed by Law 8m)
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
        # 6 Law 8c non-pseudo Ultra-Rares (all 10 Pseudos satisfy >=2 logical areas!)
        'Feebas', 'Larvesta', 'Spiritomb', 'Rotom', 'Zorua', 'Gimmighoul',
        # 6 Lore / Gimmick Specials
        'Unown', 'Smeargle', 'Type: Null', 'Meltan', 'Castform', 'Kecleon',
    )
)

# Evolving Legendaries/Mythicals exempt from Law 8y-i wild base-stage catchability
LAW8Y_BASE_STAGE_EXEMPT: frozenset[str] = frozenset(
    norm_key(x) for x in ('Cosmog', 'Type: Null', 'Poipole', 'Kubfu', 'Meltan')
)

# Regional base forms explicitly required by Law 8y-i alongside all Form-0 evolving base stages
LAW8Y_REQUIRED_REGIONAL_BASES: tuple[tuple[str, int], ...] = (
    ('Rattata', 1), ('Sandshrew', 1), ('Vulpix', 1), ('Diglett', 1), ('Meowth', 1), ('Meowth', 2),
    ('Growlithe', 1), ('Geodude', 1), ('Ponyta', 1), ('Slowpoke', 1), ("Farfetch'd", 1),
    ('Grimer', 1), ('Voltorb', 1), ('Wooper', 1), ('Qwilfish', 1), ('Sneasel', 1),
    ('Corsola', 1), ('Zigzagoon', 1), ('Darumaka', 1), ('Yamask', 1), ('Zorua', 1),
    ('Basculin', 2), ('Shellos', 1),
)


# =============================================================================
# Law 3 (Battle Facilities): Battle Subway & PWT RNG-Cheese Sanitizer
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


# Law 4d covers duplicate effects and items whose trigger the ability prevents.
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


def item_issue(item, moves):
    """Return a definite incompatibility. Conditional payoffs are audited separately."""
    if item == 'powerherb' and not moves & CHARGE:
        return 'no accelerated move'
    if item == 'lightclay' and not moves & {'reflect', 'lightscreen', 'auroraveil'}:
        return 'no screen'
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
    stats = read_personal(personal.files[get_personal_entry_idx(personal, species, form)])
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
    """Sanitize Law 3 RNG-cheese items & moves in-place across a 16-byte Battle Subway/PWT NARC.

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

    def _legal_pool(sid: int, fm: int) -> list[int]:
        key = (sid, fm)
        if key in pool_cache:
            return pool_cache[key]
        mvs: list[int] = []
        seen: set[int] = set()
        if 0 < sid < len(n016.files):
            pidx = get_personal_entry_idx(n016, sid, fm)
            if pidx < len(n018.files):
                ls_raw = bytes(n018.files[pidx])
                for off_l in range(0, len(ls_raw) - 3, 4):
                    mid, _lv = struct.unpack_from('<HH', ls_raw, off_l)
                    if mid == 0xFFFF and _lv == 0xFFFF:
                        break
                    if mid > 0 and mid not in banned_mids and mid not in seen:
                        seen.add(mid)
                        mvs.append(mid)
            if tm_bit_by_move and pidx < len(n016.files):
                pbuf = bytes(n016.files[pidx])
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
            pidx_bs = get_personal_entry_idx(n016, sp, fm)
            pr_bs = read_personal(bytes(n016.files[pidx_bs]))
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
        anti_syn_slots: set[int] = set()
        if (it in choice_iids and not has_trick) or it == av_iid:
            for slot_i, mv in enumerate(mvs):
                if 0 < mv < len(n021.files) and n021.files[mv][2] == 0:
                    anti_syn_slots.add(slot_i)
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
                        rep = cand
                        break
                # 2. Fallback to highest-BP legal non-banned move from the species' own movepool
                if rep == 0 and legal:
                    best_score = -1
                    for cand in legal:
                        if cand in cur_set or cand >= len(n021.files):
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
        # Retyped-STAB rescue: if a facility set carries damaging moves but ZERO damaging moves matching its current Redux typing,
        # upgrade its weakest non-STAB damaging slot to the strongest legal damaging STAB move!
        if 0 < sp < len(n016.files):
            pidx_st = get_personal_entry_idx(n016, sp, fm)
            pr_st = read_personal(bytes(n016.files[pidx_st]))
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
        move_keys = {norm_key(lut.move_names[m]) for m in mvs if m}
        if item_issue(norm_key(lut.item_names[it]), move_keys):
            it = sitrus_iid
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


def patch_egg_moves(n124: ndspy.narc.NARC, egg_additions: list[dict], lut: BB2Lookup) -> tuple[int, int]:
    """Patch curated STAB Egg Moves into a/1/2/4 for Redux-retyped evolutionary lines.
    Format per species file: u16 count + count * u16 move_id.
    Returns (species_patched, moves_added).
    """
    sp_patched = 0
    mv_added = 0
    for entry in egg_additions:
        sid = lut.species_id(entry['species'])
        if sid <= 0 or sid >= len(n124.files):
            continue
        raw = bytes(n124.files[sid])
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
            n124.files[sid] = struct.pack('<H', len(cur)) + b''.join(struct.pack('<H', m) for m in cur)
            sp_patched += 1
            mv_added += added_here
    return sp_patched, mv_added


def normalize_postgame_challenge_offsets(n012: ndspy.narc.NARC) -> int:
    """Normalize Unova postgame zones (zid < 640) whose native Challenge level offset (byte 35 >> 5)
    is +5 down to +4 so 100% of Unova postgame & Johto zones match src/difficulty_rules.c chal_rx's +4 cap!
    Returns count of normalized zones.
    """
    buf = bytearray(n012.files[0])
    fixed = 0
    for zid in range(min(640, len(buf) // 48)):
        off = zid * 48 + 35
        if (buf[off] >> 5) == 5:
            buf[off] = (buf[off] & 0x1F) | (4 << 5)
            fixed += 1
    n012.files[0] = bytes(buf)
    return fixed








