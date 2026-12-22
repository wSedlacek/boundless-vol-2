#!/usr/bin/env python3
"""Extract official English Pokédex flavor entries from ALL mainline Pokémon games:
  - Gen 1 (GB):  Red, Blue, Yellow  (direct ROM extraction from ~/ROMS/Pokémon/GB/)
  - Gen 2 (GBC): Gold, Silver, Crystal (direct ROM extraction from ~/ROMS/Pokémon/GBC/)
  - Gen 3 (GBA): Ruby, Sapphire, Emerald, FireRed, LeafGreen (direct ROM extraction from ~/ROMS/Pokémon/GBA/)
  - Gen 4 (NDS): Diamond, Pearl, Platinum, HeartGold, SoulSilver (direct ROM extraction from ~/ROMS/Pokémon/NDS/)
  - Gen 5 (NDS): Black, White, Black 2, White 2 (direct ROM extraction from ~/ROMS/Pokémon/NDS/)
  - Gen 6–9:     X, Y, Omega Ruby, Alpha Sapphire, Sun, Moon, Ultra Sun, Ultra Moon,
                 Let's Go Pikachu/Eevee, Sword, Shield, BDSP, Legends: Arceus, Scarlet, Violet
                 (from cached PokeAPI official CSV in research/sources/pokeapi/)
  - Forms/Megas: Alternate forms, regional forms, and Legends Z-A Megas from roms/boundless_black2.nds

Writes:
  1. `pokedex_entries` table in `research/romhack_analysis.sqlite`
  2. `research/snapshots/pokedex_entries_db.json` (full structured multi-game Pokédex database)
"""
from __future__ import annotations

import csv
import json
import os
import re
import sqlite3
import struct
import unicodedata
from collections import defaultdict
from pathlib import Path

import ndspy.narc
import ndspy.rom

from research.scripts.ingest_nds_roms import decode_gen5_text
from research.scripts.init_db import DEFAULT_DB_PATH, init_db

ROOT = Path(__file__).resolve().parents[2]
POKEAPI_DIR = ROOT / 'research' / 'sources' / 'pokeapi'
OUT_JSON = ROOT / 'research' / 'snapshots' / 'pokedex_entries_db.json'
BB2_ROM = ROOT / 'roms' / 'boundless_black2.nds'


def find_roms_root() -> Path:
    """Resolve ~/ROMS/Pokémon regardless of NFC vs NFD Unicode normalization on macOS."""
    home = Path.home() / 'ROMS'
    if home.is_dir():
        for child in home.iterdir():
            if unicodedata.normalize('NFC', child.name).lower() == 'pokémon':
                return child
    return Path.home() / 'ROMS' / 'Pokémon'


def find_rom_file(subdir: str, target_nfc: str) -> Path | None:
    d = find_roms_root() / subdir
    if not d.is_dir():
        return None
    want = unicodedata.normalize('NFC', target_nfc)
    for child in d.iterdir():
        if unicodedata.normalize('NFC', child.name) == want:
            return child
    return None


# =============================================================================
# Text Normalization (clean ALL-CAPS Gen 1–3 species names & POKéMON -> Pokémon)
# =============================================================================

def load_species_names_from_pokeapi() -> dict[int, str]:
    names: dict[int, str] = {}
    with open(POKEAPI_DIR / 'pokemon_species_names.csv', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row['local_language_id'] == '9':
                names[int(row['pokemon_species_id'])] = row['name']
    return names


_ALL_SPECIES_UPPER: dict[str, str] = {}


def clean_flavor_text(text: str, species_name: str = '') -> str:
    # Join soft-hyphen line wraps (e.g. "anger-\ned" -> "angered", "emer-\ngency" -> "emergency")
    t = re.sub(r'([A-Za-z])-\s*[\r\n\f]+\s*([a-z])', r'\1\2', text)
    # Also catch GB/GBC hyphen + space + lowercase fragment wraps if control char became space earlier
    t = re.sub(r'\b(emer|anger|surround|under|over|disap|temper|electro|uncon|immedi|appro|contin|dange|terri|poiso|myste|incred)- ([a-z]+)\b', r'\1\2', t, flags=re.IGNORECASE)
    # Replace control breaks with spaces
    t = re.sub(r'[\r\n\f\x0c]+', ' ', t)
    # Collapse whitespace
    t = ' '.join(t.split()).strip()
    # Fix classic Gen 1–3 POKéMON / POKé BALL / BERRIES casing
    t = re.sub(r'\bPOK[eéEÉ]MON\b', 'Pokémon', t)
    t = re.sub(r'\bPOK[eéEÉ]\s*BALL(S?)\b', r'Poké Ball\1', t)
    t = re.sub(r'\bPOK[eéEÉ]\s*DEX\b', 'Pokédex', t)
    t = re.sub(r'\bPOK[eéEÉ]\s*FLUTE\b', 'Poké Flute', t)
    t = re.sub(r'\bPOK[eéEÉ]\s*BLOCKS?\b', lambda m: 'Pokéblocks' if m.group(0).endswith('S') else 'Pokéblock', t)
    t = re.sub(r'\bBERRIES\b', 'berries', t)
    t = re.sub(r'\bBERRY\b', 'berry', t)
    # Replace ALL-CAPS Pokémon names anywhere in Gen 1–3 entries (e.g. CLAMPERL -> Clamperl, PIKACHU's -> Pikachu's)
    if _ALL_SPECIES_UPPER:
        def _fix_cap(m: re.Match) -> str:
            w = m.group(1)
            suf = m.group(2) or ''
            if w in _ALL_SPECIES_UPPER:
                return _ALL_SPECIES_UPPER[w] + (suf.lower() if suf else '')
            return m.group(0)
        t = re.sub(r"\b([A-Z]{3,})('S|S)?\b", _fix_cap, t)
    elif species_name and len(species_name) >= 3:
        up = species_name.upper()
        if up != species_name:
            t = re.sub(rf'\b{re.escape(up)}\b', species_name, t)
            t = re.sub(rf"\b{re.escape(up)}('S|'s)\b", f"{species_name}'s", t)
            t = re.sub(rf'\b{re.escape(up)}S\b', f'{species_name}s', t)
    # Fix missing space after sentence punctuation in GB ROM page transitions
    t = re.sub(r'([.!?])([A-Z])', r'\1 \2', t)
    # Normalize curly quotes/apostrophes & double spaces
    t = t.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
    t = t.replace('\u00ad', '')  # soft hyphen
    t = ' '.join(t.split()).strip()
    return t


# =============================================================================
# Gen 1 (GB) Extractor: Red, Blue, Yellow
# =============================================================================

GB_MAP = {
    0x7F: ' ', 0x49: '\n', 0x4E: '\n', 0x4F: '\n', 0x51: '\n', 0x55: '\n', 0x5F: '.',
    0xE0: "'", 0xE1: 'PK', 0xE2: 'MN', 0xE3: '-', 0xE6: '?', 0xE7: '!',
    0xE8: '.', 0xF4: ',', 0x9A: '(', 0x9B: ')', 0x9C: ':', 0x9D: ';',
    0x9E: '[', 0x9F: ']', 0x54: 'POKé', 0xBA: 'é', 0xD0: "'d", 0xD1: "'l",
    0xD2: "'m", 0xD3: "'r", 0xD4: "'s", 0xD5: "'t", 0xD6: "'v",
    0xF2: '.', 0xF3: '/', 0xEE: '↓', 0xEF: '♂', 0xF5: '♀', 0xE4: "'r", 0xE5: "'m",
    0x4B: ' ', 0x4C: ' ', 0x4D: ' ', 0x52: 'PLAYER', 0x53: 'RIVAL',
}
for _i in range(26):
    GB_MAP[0x80 + _i] = chr(ord('A') + _i)
    GB_MAP[0xA0 + _i] = chr(ord('a') + _i)
for _i in range(10):
    GB_MAP[0xF6 + _i] = chr(ord('0') + _i)


def extract_gen1_rom(rom_path: Path, sp_names: dict[int, str]) -> dict[int, str]:
    raw = rom_path.read_bytes()
    # In Red/Blue/Yellow USA: PokedexOrder is a 190-byte table mapping internal ID (1..190) -> NatDex (1..151)
    # Known pattern at start of PokedexOrder: Rhydon(112), Kangaskhan(115), NidoranM(32), Clefairy(35), Spearow(21), Voltorb(100), Nidoking(34), Slowbro(80)
    order_sig = bytes([112, 115, 32, 35, 21, 100, 34, 80])
    order_off = raw.find(order_sig)
    assert order_off != -1, f'Could not find PokedexOrder in {rom_path.name}'

    # Find Ivysaur 'SEED\x50' (internal ID 0x09, NatDex 2) and its pointer table PokedexEntryPointers (190 entries of u16)
    # Wait: Bulbasaur is internal ID 0x99 (153, index 152 in 0-based table), Rhydon is internal ID 0x01 (index 0, 'DRILL\x50')
    # Find Kangaskhan 'PARENT\x50' (internal ID 0x02, index 1 in 0-based PokedexEntryPointers)
    parent_sig = bytes([0x8F, 0x80, 0x91, 0x84, 0x8D, 0x93, 0x50])  # "PARENT\x50"
    parent_off = raw.find(parent_sig, 0x40000)
    assert parent_off != -1, f'Could not find Kangaskhan PARENT in {rom_path.name}'
    bank = parent_off // 0x4000
    parent_addr = 0x4000 + (parent_off % 0x4000)
    t1 = raw.find(struct.pack('<H', parent_addr), bank * 0x4000, (bank + 1) * 0x4000)
    assert t1 != -1, f'Could not find PokedexEntryPointers in {rom_path.name}'
    tbl_off = t1 - 2

    out: dict[int, str] = {}
    for idx in range(190):
        dex_no = raw[order_off + idx]
        if dex_no == 0 or dex_no > 151 or dex_no in out:
            continue
        ptr = struct.unpack_from('<H', raw, tbl_off + idx * 2)[0]
        entry_off = bank * 0x4000 + (ptr - 0x4000)
        # Skip species category string ending in 0x50
        p = entry_off
        while p < len(raw) and raw[p] != 0x50:
            p += 1
        # After 0x50: height(2B), weight(2B), 0x00, 0x17(TX_FAR), addr(2B), bank(1B)
        far_pos = raw.find(b'\x17', p + 1, p + 16)
        if far_pos == -1:
            continue
        taddr, tbank = struct.unpack_from('<HB', raw, far_pos + 1)
        toff = tbank * 0x4000 + (taddr - 0x4000)
        chars = []
        i = toff
        while i < len(raw) and raw[i] != 0x50:
            b = raw[i]
            i += 1
            if b in (0x00, 0x57, 0x58):
                continue
            if b == 0x5F:  # Gen 1 dex terminator = period
                chars.append('.')
                continue
            chars.append(GB_MAP.get(b, ''))
        txt = clean_flavor_text(''.join(chars), sp_names.get(dex_no, ''))
        if txt:
            out[dex_no] = txt
    return out


# =============================================================================
# Gen 2 (GBC) Extractor: Gold, Silver, Crystal
# =============================================================================

def extract_gen2_rom(rom_path: Path, sp_names: dict[int, str]) -> dict[int, str]:
    raw = rom_path.read_bytes()
    # Gold/Silver: PokedexDataPointerTable has 251 entries (2-byte pointers in bank 0x11 -> entries in banks 0x68..0x73?)
    # Actually in G/S/C, entries are stored in order 1..251 as:
    #   category_str + 0x50 + height(u16) + weight(u16) + page1_str + 0x5F(page) + page2_str + 0x50 (or 0x50 between pages in GS!)
    # Let's locate PokedexDataPointerTable (251 entries of u16 addr + u8 bank in G/S? No, in pokegold/pokecrystal it's dba = 3B or dw = 2B in bank!)
    # Let's check: Bulbasaur starts with "SEED\x50" = 92 84 84 83 50
    seed_sig = bytes([0x92, 0x84, 0x84, 0x83, 0x50])
    pos = raw.find(seed_sig)
    pos1 = raw.find(seed_sig, pos + 10)
    assert pos != -1 and pos1 != -1, f'Could not find Bulbasaur/Ivysaur SEED in {rom_path.name}'
    b_bank = pos // 0x4000
    b_addr = 0x4000 + (pos % 0x4000)
    i_addr = 0x4000 + (pos1 % 0x4000)

    tbl_off = raw.find(struct.pack('<HH', b_addr, i_addr))
    stride = 2
    assert tbl_off != -1, f'Could not locate Gen 2 PokedexDataPointerTable in {rom_path.name}'

    # Determine banks for the 4 chunks (1..64, 65..128, 129..192, 193..251) if stride == 2
    # In G/S/C, the 4 entry banks are consecutive (b_bank, b_bank+1, b_bank+2, b_bank+3) OR we check the bank where entry 65 ("KADABRA" -> "PSI\x50") lives!
    chunk_banks = [b_bank, b_bank + 1, b_bank + 2, b_bank + 3]
    if stride == 2:
        # Verify bank for chunk 1 (dex 65 Alakazam = "PSI\x50"), chunk 2 (dex 129 Magikarp = "FISH\x50"), chunk 3 (dex 193 Yanma = "CLEAR WING\x50")
        checks = [
            (0, bytes([0x92, 0x84, 0x84, 0x83, 0x50])),  # 1 Bulbasaur SEED
            (64, bytes([0x8F, 0x92, 0x88, 0x50])),       # 65 Alakazam PSI
            (128, bytes([0x85, 0x88, 0x92, 0x87, 0x50])),  # 129 Magikarp FISH
            (192, bytes([0x82, 0x8B, 0x84, 0x80, 0x91, 0x7F, 0x96, 0x88, 0x8D, 0x86, 0x50])),  # 193 Yanma CLEAR WING
        ]
        for ci, (idx0, sig) in enumerate(checks):
            ptr0 = struct.unpack_from('<H', raw, tbl_off + idx0 * 2)[0]
            rel = ptr0 - 0x4000
            found_b = None
            for bk in range(len(raw) // 0x4000):
                off = bk * 0x4000 + rel
                if raw[off:off + len(sig)] == sig:
                    found_b = bk
                    break
            if found_b is not None:
                chunk_banks[ci] = found_b

    out: dict[int, str] = {}
    for dex_no in range(1, 252):
        i0 = dex_no - 1
        if stride == 2:
            ptr = struct.unpack_from('<H', raw, tbl_off + i0 * 2)[0]
            bk = chunk_banks[i0 // 64]
        else:
            bk, ptr = struct.unpack_from('<BH', raw, tbl_off + i0 * 3)
        p = bk * 0x4000 + (ptr - 0x4000)
        # Skip category until 0x50
        while p < len(raw) and raw[p] != 0x50:
            p += 1
        p += 1 + 4  # skip 0x50 + height(2B) + weight(2B)
        # Read both pages: page 1 ends with 0x5F (page) or 0x50, followed by page 2 ending in 0x50
        chars = []
        pages_seen = 0
        while p < len(raw) and len(chars) < 500:
            b = raw[p]
            p += 1
            if b == 0x50:
                # In Gen 2, 0x50 ends the entire entry (0x5F separates page 1 & page 2),
                # EXCEPT in Gold/Silver where page 1 ends in 0x50 and page 2 starts immediately if next byte is printable!
                if pages_seen == 0 and p < len(raw) and raw[p] != 0x50 and (0x80 <= raw[p] <= 0xB9 or raw[p] in (0x54, 0x7F)):
                    # Check if this isn't the NEXT species' category (which is all uppercase followed by 0x50 within 12 bytes)
                    nxt_end = raw.find(b'\x50', p, p + 14)
                    is_next_cat = (nxt_end != -1 and all((0x80 <= x <= 0x99 or x in (0x7F, 0xE3, 0xF4, 0xBA)) for x in raw[p:nxt_end]))
                    if not is_next_cat:
                        chars.append('\n')
                        pages_seen += 1
                        continue
                break
            if b == 0x5F:
                chars.append('\n')
                pages_seen += 1
                continue
            chars.append(GB_MAP.get(b, ''))
        txt = clean_flavor_text(''.join(chars), sp_names.get(dex_no, ''))
        if txt:
            out[dex_no] = txt
    return out


# =============================================================================
# Gen 3 (GBA) Extractor: Ruby, Sapphire, Emerald, FireRed, LeafGreen
# =============================================================================

GBA_MAP = {
    0x00: ' ', 0xFE: '\n', 0xFA: ' ', 0xFB: ' ', 0xAB: '!', 0xAC: '?', 0xAD: '.',
    0xAE: '-', 0xB0: '...', 0xB1: '"', 0xB2: '"', 0xB3: "'", 0xB4: "'",
    0xB5: '♂', 0xB6: '♀', 0xB8: ',', 0xBA: '/', 0x1B: 'é', 0x53: 'PK', 0x54: 'MN',
    0xF0: ':', 0x5C: '(', 0x5D: ')', 0xB7: '$', 0xB9: '×', 0xF1: 'Ä', 0xF2: 'Ö',
    0xF3: 'Ü', 0xF4: 'ä', 0xF5: 'ö', 0xF6: 'ü',
}
for _i, _ch in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
    GBA_MAP[0xBB + _i] = _ch
for _i, _ch in enumerate('abcdefghijklmnopqrstuvwxyz'):
    GBA_MAP[0xD5 + _i] = _ch
for _i, _ch in enumerate('0123456789'):
    GBA_MAP[0xA1 + _i] = _ch


def read_gba_str(raw: bytes, off: int) -> str:
    chars = []
    while off < len(raw) and raw[off] != 0xFF and len(chars) < 600:
        chars.append(GBA_MAP.get(raw[off], ''))
        off += 1
    return ''.join(chars)


def extract_gen3_rom(rom_path: Path, sp_names: dict[int, str]) -> dict[int, str]:
    raw = rom_path.read_bytes()
    needle = bytes([0xCD, 0xBF, 0xBF, 0xBE, 0xFF])  # "SEED\xFF"
    pos = 0
    base = -1
    stride = 0
    while True:
        pos = raw.find(needle, pos)
        if pos == -1:
            break
        ptr = struct.unpack_from('<I', raw, pos + 16)[0]
        if 0x08000000 <= ptr < 0x08000000 + len(raw):
            if raw[pos + 36:pos + 41] == needle:
                base, stride = pos, 36
                break
            if raw[pos + 32:pos + 37] == needle:
                base, stride = pos, 32
                break
        pos += 1
    assert base != -1, f'Could not locate gPokedexEntries in {rom_path.name}'

    out: dict[int, str] = {}
    for dex_no in range(1, 387):
        ep = base + (dex_no - 1) * stride
        p1 = struct.unpack_from('<I', raw, ep + 16)[0]
        if not (0x08000000 <= p1 < 0x08000000 + len(raw)):
            continue
        s = read_gba_str(raw, p1 - 0x08000000)
        if stride == 36:
            p2 = struct.unpack_from('<I', raw, ep + 20)[0]
            if 0x08000000 <= p2 < 0x08000000 + len(raw):
                s2 = read_gba_str(raw, p2 - 0x08000000)
                if s2:
                    s = s + ' ' + s2
        txt = clean_flavor_text(s, sp_names.get(dex_no, ''))
        if txt:
            out[dex_no] = txt
    return out


# =============================================================================
# Gen 4 (NDS) Extractor: Diamond, Pearl, Platinum, HeartGold, SoulSilver
# =============================================================================

G4_MAP = {
    0x01DE: ' ', 0xE000: '\n', 0x25BC: ' ', 0x25BD: ' ',
    0x01AB: '!', 0x01AC: '?', 0x01AD: ',', 0x01AE: '.', 0x01AF: '...',
    0x01B0: '·', 0x01B1: '/', 0x01B2: "'", 0x01B3: "'", 0x01B4: '"', 0x01B5: '"',
    0x01B6: '(', 0x01B7: ')', 0x01B8: '♂', 0x01B9: '♀', 0x01BA: '+', 0x01BB: '-',
    0x01BC: '×', 0x01BD: '÷', 0x01BE: '-', 0x01BF: '~', 0x01C0: ':', 0x01C1: ';',
    0x01C2: '.', 0x01C3: ',', 0x01C4: '♠', 0x01C5: '♣', 0x01C6: '♥', 0x01C7: '♦',
    0x01C8: '★', 0x01C9: '◎', 0x01CA: '○', 0x01CB: '□', 0x01CC: '△', 0x01CD: '◇',
    0x01CE: '@', 0x01CF: '♪', 0x01D0: '%', 0x01D1: ' ', 0x01D2: '%', 0x01D3: ' ',
    0x01D4: '☃', 0x01D5: '😊', 0x01D6: '😆', 0x01D7: '😠', 0x01D8: '😢',
    0x01DF: ' ', 0x01E0: ' ', 0x01E1: "'", 0x01E2: '"', 0x01E3: '"',
    0x016B: 'À', 0x016C: 'Á', 0x016D: 'Â', 0x016E: 'Ã', 0x016F: 'Ä',
    0x0170: 'Å', 0x0171: 'Æ', 0x0172: 'Ç', 0x0173: 'È', 0x0174: 'É',
    0x0175: 'Ê', 0x0176: 'Ë', 0x0177: 'Ì', 0x0178: 'Í', 0x0179: 'Î',
    0x017A: 'Ï', 0x017B: 'Ð', 0x017C: 'Ñ', 0x017D: 'Ò', 0x017E: 'Ó',
    0x017F: 'Ô', 0x0180: 'Õ', 0x0181: 'Ö', 0x0182: 'Ø', 0x0183: 'Ù',
    0x0184: 'Ú', 0x0185: 'Û', 0x0186: 'Ü', 0x0187: 'Ý', 0x0188: 'é',
    0x0189: 'à', 0x018A: 'á', 0x018B: 'â', 0x018C: 'ã', 0x018D: 'ä',
    0x018E: 'å', 0x018F: 'æ', 0x0190: 'ç', 0x0191: 'è', 0x0192: 'é',
    0x0193: 'ê', 0x0194: 'ë', 0x0195: 'ì', 0x0196: 'í', 0x0197: 'î',
    0x0198: 'ï', 0x0199: 'ñ', 0x019A: 'ò', 0x019B: 'ó', 0x019C: 'ô',
    0x019D: 'õ', 0x019E: 'ö', 0x019F: 'ù', 0x01A0: 'ú', 0x01A1: 'û',
    0x01A2: 'ü', 0x01A3: '°', 0x01A4: 'º', 0x01A5: 'ª', 0x01A6: '°',
    0x01A7: '°', 0x01A8: '°', 0x01A9: '°', 0x01AA: '°',
    0x01D9: '°', 0x01DA: '°',
}
for _i, _c in enumerate('0123456789'):
    G4_MAP[0x0121 + _i] = _c
for _i, _c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
    G4_MAP[0x012B + _i] = _c
for _i, _c in enumerate('abcdefghijklmnopqrstuvwxyz'):
    G4_MAP[0x0145 + _i] = _c


def decode_gen4_msg(raw: bytes) -> tuple[list[str], set[int]]:
    cnt, seed = struct.unpack_from('<HH', raw, 0)
    out: list[str] = []
    unknown: set[int] = set()
    for i in range(cnt):
        k = (0x2FD * (i + 1) * seed) & 0xFFFF
        k32 = k | (k << 16)
        off, length = struct.unpack_from('<II', raw, 4 + i * 8)
        off ^= k32
        length ^= k32
        if off + length * 2 > len(raw) or length > 2000:
            out.append('')
            continue
        ck = (0x91BD3 * (i + 1)) & 0xFFFF
        chars = []
        j = 0
        while j < length:
            w = struct.unpack_from('<H', raw, off + j * 2)[0] ^ ck
            ck = (ck + 0x493D) & 0xFFFF
            j += 1
            if w == 0xFFFF:
                break
            if w == 0xFFFE:
                if j + 1 < length:
                    _tag = struct.unpack_from('<H', raw, off + j * 2)[0] ^ ck
                    ck = (ck + 0x493D) & 0xFFFF
                    j += 1
                    nargs = struct.unpack_from('<H', raw, off + j * 2)[0] ^ ck
                    ck = (ck + 0x493D) & 0xFFFF
                    j += 1
                    for _ in range(nargs):
                        if j < length:
                            ck = (ck + 0x493D) & 0xFFFF
                            j += 1
                continue
            ch = G4_MAP.get(w)
            if ch is None:
                unknown.add(w)
            else:
                chars.append(ch)
        out.append(''.join(chars))
    return out, unknown


def extract_gen4_rom(rom_path: Path, narc_path: str, bank_id: int, sp_names: dict[int, str]) -> dict[int, str]:
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    narc = ndspy.narc.NARC(rom.files[rom.filenames.idOf(narc_path)])
    strings, unk = decode_gen4_msg(bytes(narc.files[bank_id]))
    if unk:
        print(f'  [note] {rom_path.name} bank {bank_id} unmapped chars: {[hex(x) for x in sorted(unk)]}')
    out: dict[int, str] = {}
    for dex_no in range(1, min(494, len(strings))):
        txt = clean_flavor_text(strings[dex_no], sp_names.get(dex_no, ''))
        if txt and txt not in ('-', '---', '-----'):
            out[dex_no] = txt
    return out


# =============================================================================
# Gen 5 (NDS) Extractor: Black, White, Black 2, White 2
# =============================================================================

def extract_gen5_rom(rom_path: Path, bank_id: int, sp_names: dict[int, str]) -> dict[int, str]:
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    narc = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/2')])
    strings = decode_gen5_text(bytes(narc.files[bank_id]))
    out: dict[int, str] = {}
    for dex_no in range(1, min(650, len(strings))):
        txt = clean_flavor_text(strings[dex_no], sp_names.get(dex_no, ''))
        if txt and txt not in ('-', '---', '-----'):
            out[dex_no] = txt
    return out


# =============================================================================
# PokeAPI Gen 6–9 Extractor (plus full version metadata)
# =============================================================================

VERSION_GEN_MAP = {
    'red': ('Red', 1), 'blue': ('Blue', 1), 'yellow': ('Yellow', 1),
    'gold': ('Gold', 2), 'silver': ('Silver', 2), 'crystal': ('Crystal', 2),
    'ruby': ('Ruby', 3), 'sapphire': ('Sapphire', 3), 'emerald': ('Emerald', 3),
    'firered': ('FireRed', 3), 'leafgreen': ('LeafGreen', 3),
    'diamond': ('Diamond', 4), 'pearl': ('Pearl', 4), 'platinum': ('Platinum', 4),
    'heartgold': ('HeartGold', 4), 'soulsilver': ('SoulSilver', 4),
    'black': ('Black', 5), 'white': ('White', 5),
    'black-2': ('Black 2', 5), 'white-2': ('White 2', 5),
    'x': ('X', 6), 'y': ('Y', 6),
    'omega-ruby': ('Omega Ruby', 6), 'alpha-sapphire': ('Alpha Sapphire', 6),
    'sun': ('Sun', 7), 'moon': ('Moon', 7),
    'ultra-sun': ('Ultra Sun', 7), 'ultra-moon': ('Ultra Moon', 7),
    'lets-go-pikachu': ("Let's Go, Pikachu!", 7), 'lets-go-eevee': ("Let's Go, Eevee!", 7),
    'sword': ('Sword', 8), 'shield': ('Shield', 8),
    'brilliant-diamond': ('Brilliant Diamond', 8), 'shining-pearl': ('Shining Pearl', 8),
    'legends-arceus': ('Legends: Arceus', 8),
    'scarlet': ('Scarlet', 9), 'violet': ('Violet', 9),
}


def extract_pokeapi_entries(sp_names: dict[int, str]) -> list[tuple[int, str, str, str, str, int, str, str]]:
    """Returns tuples: (dex_no, species_name, form_name, game_slug, game_name, gen, entry_text, source)."""
    ver_id_to_slug: dict[int, str] = {}
    with open(POKEAPI_DIR / 'versions.csv', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            ver_id_to_slug[int(row['id'])] = row['identifier']

    rows = []
    seen = set()
    with open(POKEAPI_DIR / 'pokemon_species_flavor_text.csv', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row['language_id'] != '9':
                continue
            dex_no = int(row['species_id'])
            vslug_raw = ver_id_to_slug.get(int(row['version_id']), '')
            if vslug_raw not in VERSION_GEN_MAP:
                continue
            gname, gen = VERSION_GEN_MAP[vslug_raw]
            gslug = vslug_raw.replace('-', '_')
            if (dex_no, gslug) in seen:
                continue
            seen.add((dex_no, gslug))
            sp_nm = sp_names.get(dex_no, f'Species#{dex_no}')
            txt = clean_flavor_text(row['flavor_text'], sp_nm)
            if txt:
                rows.append((dex_no, sp_nm, '', gslug, gname, gen, txt, 'pokeapi_csv'))
    return rows


# =============================================================================
# BB2 ROM Extractor (Gen 6–9 + Alternate / Regional Forms)
# =============================================================================

# Canonical 84-entry BB2 form description runs in a/0/0/2[442] starting at index 1109
from tools.vol2.vol2_lib import BB2_DEX_FORM_RUNS


# =============================================================================
# Official Mega / Primal / Ultra / Gigantamax Extractor (Bulbapedia MediaWiki API)
# =============================================================================

BULBAPEDIA_VERSION_MAP: dict[str, tuple[str, str, int]] = {
    'X': ('x', 'X', 6),
    'Y': ('y', 'Y', 6),
    'Omega Ruby': ('omega_ruby', 'Omega Ruby', 6),
    'Alpha Sapphire': ('alpha_sapphire', 'Alpha Sapphire', 6),
    'Sun': ('sun', 'Sun', 7),
    'Moon': ('moon', 'Moon', 7),
    'Ultra Sun': ('ultra_sun', 'Ultra Sun', 7),
    'Ultra Moon': ('ultra_moon', 'Ultra Moon', 7),
    "Let's Go Pikachu": ('lets_go_pikachu', "Let's Go, Pikachu!", 7),
    "Let's Go Eevee": ('lets_go_eevee', "Let's Go, Eevee!", 7),
    'Sword': ('sword', 'Sword', 8),
    'Shield': ('shield', 'Shield', 8),
    'Brilliant Diamond': ('brilliant_diamond', 'Brilliant Diamond', 8),
    'Shining Pearl': ('shining_pearl', 'Shining Pearl', 8),
    'Legends: Arceus': ('legends_arceus', 'Legends: Arceus', 8),
    'Scarlet': ('scarlet', 'Scarlet', 9),
    'Violet': ('violet', 'Violet', 9),
    'Legends: Z-A': ('legends_za', 'Legends: Z-A', 9),
}


def _clean_bulbapedia_text(s: str) -> str:
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'<ref[^>]*>.*?</ref>', '', s, flags=re.S)
    s = re.sub(r'<ref[^/>]*/>', '', s)
    s = re.sub(r'<small>.*?</small>', '', s, flags=re.S)
    s = re.sub(r'</?sc>', '', s)
    s = re.sub(r'\{\{ScPkmn\}\}', 'Pokémon', s)
    s = re.sub(r'\{\{pkmn\}\}', 'Pokémon', s)
    s = re.sub(r'\{\{mdash\}\}', '—', s)
    s = re.sub(r'\{\{ndash\}\}', '–', s)
    for _ in range(5):
        s = re.sub(r'\{\{tt\|([^|{}]+)\|[^|{}]+\}\}', r'\1', s)
        s = re.sub(r'\{\{OBP\|([^|{}]+)\|[^|{}]+\}\}', r'\1', s)
        s = re.sub(r'\{\{(?:p|m|a|t|i|pkmn|cat|type|status|stat)\|[^|{}]+\|([^|{}]+)\}\}', r'\1', s)
        s = re.sub(r'\{\{(?:p|m|a|t|i|pkmn|cat|type|status|stat)\|([^|{}]+)\}\}', r'\1', s)
        s = re.sub(r'\{\{wp\|[^|{}]+\|([^|{}]+)\}\}', r'\1', s)
        s = re.sub(r'\{\{wp\|([^|{}]+)\}\}', r'\1', s)
        s = re.sub(r'\{\{dl\|[^|{}]+\|([^|{}]+)\}\}', r'\1', s)
        s = re.sub(r'\{\{ga\|([^|{}]+)\}\}', r'\1', s)
        s = re.sub(r'\[\[[^|\[\]]+\|([^\[\]]+)\]\]', r'\1', s)
        s = re.sub(r'\[\[([^\[\]]+)\]\]', r'\1', s)
    s = s.replace('<br>', ' ').replace('<br/>', ' ').replace('<br />', ' ')
    s = re.sub(r'<[^>]+>', '', s)
    s = s.replace('&mdash;', '—').replace('&ndash;', '–').replace('&nbsp;', ' ')
    s = s.replace('&quot;', '"').replace('&#39;', "'")
    s = re.sub(r'\s+', ' ', s).strip()
    # Strip Bulbapedia footnote markers like trailing '*' on G-Max Melmetal
    s = re.sub(r'\*+$', '', s).strip()
    return s


def _split_wiki_template_args(body: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    cur: list[str] = []
    i = 0
    while i < len(body):
        two = body[i:i + 2]
        if two in ('{{', '[['):
            depth += 1
            cur.append(two)
            i += 2
            continue
        if two in ('}}', ']]'):
            depth = max(0, depth - 1)
            cur.append(two)
            i += 2
            continue
        if body[i] == '|' and depth == 0:
            parts.append(''.join(cur))
            cur = []
            i += 1
            continue
        cur.append(body[i])
        i += 1
    parts.append(''.join(cur))
    return parts


def _parse_bulbapedia_dex_section(wt: str) -> dict[str, list[dict]]:
    m = re.search(
        r'(?m)^===\s*(?:\[\[)?Pokédex(?:\]\])?\s*entries\s*===\s*\n(.*?)(?:\n===\s*[^=]|\n==\s*[^=]|\Z)',
        wt,
        re.S,
    )
    sec = m.group(1) if m else ''
    cur_form = ''
    entries_by_form: dict[str, list[dict]] = defaultdict(list)
    i, n = 0, len(sec)
    while i < n:
        pos = sec.find('{{', i)
        if pos == -1:
            break
        depth, j = 0, pos
        while j < n:
            if sec[j:j + 2] == '{{':
                depth += 1
                j += 2
            elif sec[j:j + 2] == '}}':
                depth -= 1
                j += 2
                if depth == 0:
                    break
            else:
                j += 1
        args = _split_wiki_template_args(sec[pos + 2:j - 2])
        tname = args[0].strip()
        if tname.startswith('Dex/Gen'):
            cur_form = ''
        elif tname == 'Dex/Form':
            cur_form = _clean_bulbapedia_text(args[1]) if len(args) > 1 else ''
        elif tname.startswith('Dex/Entry'):
            kv: dict[str, str] = {}
            for a in args[1:]:
                if '=' in a:
                    k, v = a.split('=', 1)
                    kv[k.strip()] = v.strip()
            entry_txt = _clean_bulbapedia_text(kv.get('entry', ''))
            versions = [kv[k] for k in ('v', 'v2', 'v3', 'v4') if k in kv and kv[k]]
            if entry_txt and versions:
                entries_by_form[cur_form].append({'versions': versions, 'text': entry_txt})
        i = j
    return dict(entries_by_form)


def extract_mega_entries_from_bulbapedia(
    mega_specs: list[tuple[int, int, str, str]],
) -> dict[str, dict]:
    """Fetch official Mega / Primal / Ultra / Gigantamax Pokédex entries from Bulbapedia.

    mega_specs: list of (dex_number, form_id, form_display_name, base_species_name).
    Returns dict keyed by f'{dex_number}:{form_id}'.
    """
    import time
    import urllib.parse
    import urllib.request

    base_by_dex = {d: base_nm for d, _, _, base_nm in mega_specs}
    unique_dex = sorted(base_by_dex)
    titles = [f'{base_by_dex[d]}_(Pokémon)' for d in unique_dex]

    wikitext_by_title: dict[str, str] = {}
    for i in range(0, len(titles), 15):
        batch = titles[i:i + 15]
        params = urllib.parse.urlencode({
            'action': 'query',
            'prop': 'revisions',
            'rvprop': 'content',
            'rvslots': 'main',
            'titles': '|'.join(batch),
            'redirects': '1',
            'format': 'json',
            'formatversion': '2',
        })
        url = f'https://bulbapedia.bulbagarden.net/w/api.php?{params}'
        req = urllib.request.Request(url, headers={'User-Agent': 'BoundlessBlack2DexResearch/1.0'})
        resp = json.loads(urllib.request.urlopen(req, timeout=30).read().decode('utf-8'))
        redir = {r['from']: r['to'] for r in resp.get('query', {}).get('redirects', [])}
        norm = {r['from']: r['to'] for r in resp.get('query', {}).get('normalized', [])}
        pages_by_t = {p['title']: p for p in resp['query']['pages']}
        for t in batch:
            t2 = norm.get(t, t.replace('_', ' '))
            t3 = redir.get(t2, t2)
            p = pages_by_t.get(t3)
            if p and 'revisions' in p:
                wikitext_by_title[t] = p['revisions'][0]['slots']['main']['content']
        if i + 15 < len(titles):
            time.sleep(0.3)

    parsed_by_dex = {
        d: _parse_bulbapedia_dex_section(wikitext_by_title.get(f'{base_by_dex[d]}_(Pokémon)', ''))
        for d in unique_dex
    }

    out: dict[str, dict] = {}
    for d, fm, disp_nm, base_nm in sorted(mega_specs):
        mega_forms = {k: v for k, v in parsed_by_dex.get(d, {}).items() if k}
        matched_k = None
        if disp_nm.endswith(' G'):
            for k in mega_forms:
                if 'gigantamax' in k.lower():
                    if d == 892:
                        if fm == 2 and 'single' in k.lower():
                            matched_k = k
                            break
                        if fm == 3 and 'rapid' in k.lower():
                            matched_k = k
                            break
                    else:
                        matched_k = k
                        break
        elif d in (382, 383):
            for k in mega_forms:
                if 'primal' in k.lower():
                    matched_k = k
                    break
        elif d == 678:
            for k in mega_forms:
                if 'mega' in k.lower():
                    matched_k = k
                    break
        elif d == 978:
            want = {3: 'curly', 4: 'droopy', 5: 'stretchy'}[fm]
            for k in mega_forms:
                if 'mega' in k.lower() and want in k.lower():
                    matched_k = k
                    break
        else:
            for k in mega_forms:
                if k.lower() == disp_nm.lower():
                    matched_k = k
                    break
            if not matched_k:
                for k in mega_forms:
                    if disp_nm.lower() in k.lower():
                        matched_k = k
                        break
        if not matched_k:
            raise RuntimeError(f'No Bulbapedia Pokédex entry found for #{d} f={fm} ({disp_nm}); forms={list(mega_forms)}')

        recs = []
        for e in mega_forms[matched_k]:
            txt = e['text']
            assert not any(ch in txt for ch in '{}[]<>'), f'Unparsed wiki markup in {disp_nm}: {txt!r}'
            for v in e['versions']:
                if v in BULBAPEDIA_VERSION_MAP:
                    slug, gname, gen = BULBAPEDIA_VERSION_MAP[v]
                    recs.append({
                        'game_slug': slug,
                        'game': gname,
                        'gen': gen,
                        'text': txt,
                        'source': 'bulbapedia_official',
                    })
        recs.sort(key=lambda r: (r['gen'], r['game_slug']))
        out[f'{d}:{fm}'] = {
            'dex_number': d,
            'form': fm,
            'form_name': disp_nm,
            'base_species': base_nm,
            'bp_form': matched_k,
            'entries': recs,
        }
    return out


def extract_bb2_entries(sp_names: dict[int, str]) -> list[tuple[int, str, str, str, str, int, str, str]]:
    if not BB2_ROM.is_file():
        return []
    from tools.vol2.vol2_lib import BB2Lookup, species_ids_from_rom
    rom = ndspy.rom.NintendoDSRom.fromFile(str(BB2_ROM))
    species_ids = species_ids_from_rom(BB2Lookup(rom))
    n002 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/2')])
    desc_442 = decode_gen5_text(bytes(n002.files[442]))
    rows = []
    # Base species 710..1085 -> exact National Dex via verified bijection
    for rom_species in range(710, 1086):
        nat = species_ids.to_national_dex(rom_species)
        idx = rom_species + 23
        if idx < len(desc_442):
            txt = clean_flavor_text(desc_442[idx], sp_names.get(nat, ''))
            if txt and txt not in ('-', '---', '-----'):
                rows.append((nat, sp_names.get(nat, f'Species#{nat}'), '', 'bb2_base', 'Boundless Black 2', 9, txt, 'bb2_rom'))
    # Alternate / regional / Mega form entries (1109..1270)
    for fsp, ff0, fcnt, fbase in BB2_DEX_FORM_RUNS:
        nat = species_ids.to_national_dex(fsp)
        for fi in range(fcnt):
            fm = ff0 + fi
            idx = 1109 + fbase + fi
            if idx < len(desc_442):
                txt = clean_flavor_text(desc_442[idx], sp_names.get(nat, ''))
                if txt and txt not in ('-', '---', '-----'):
                    rows.append((nat, sp_names.get(nat, f'Species#{nat}'), f'form_{fm}', 'bb2_base', 'Boundless Black 2', 9, txt, 'bb2_rom'))
    return rows


def main() -> None:
    global _ALL_SPECIES_UPPER
    sp_names = load_species_names_from_pokeapi()
    _ALL_SPECIES_UPPER = {v.upper(): v for v in sp_names.values() if v.isalpha() and len(v) >= 4}
    print(f'Loaded {len(sp_names)} official English species names from PokeAPI.')

    # Collect entries keyed by (dex_no, form_name, game_slug) -> row
    # ROM-extracted Gen 1–5 entries take priority over PokeAPI CSV!
    entries: dict[tuple[int, str, str], tuple[int, str, str, str, str, int, str, str]] = {}

    rom_specs = [
        # (subdir, filename, game_slug, game_name, gen, kind, extra)
        ('GB',  'Pokémon Red (USA, Europe).gb',                'red',         'Red',         1, 'gb',  None),
        ('GB',  'Pokémon Blue (USA, Europe).gb',               'blue',        'Blue',        1, 'gb',  None),
        ('GB',  'Pokémon Yellow (USA, Europe).gbc',            'yellow',      'Yellow',      1, 'gb',  None),
        ('GBC', 'Pokémon Gold (USA, Europe).gbc',              'gold',        'Gold',        2, 'gbc', None),
        ('GBC', 'Pokémon Silver (USA, Europe).gbc',            'silver',      'Silver',      2, 'gbc', None),
        ('GBC', 'Pokémon Crystal (Rev 1) (USA, Europe).gbc',   'crystal',     'Crystal',     2, 'gbc', None),
        ('GBA', 'Pokémon Ruby (Rev 2) (USA, Europe).gba',      'ruby',        'Ruby',        3, 'gba', None),
        ('GBA', 'Pokémon Sapphire (Rev 2) (USA, Europe).gba',  'sapphire',    'Sapphire',    3, 'gba', None),
        ('GBA', 'Pokémon Emerald (USA, Europe).gba',           'emerald',     'Emerald',     3, 'gba', None),
        ('GBA', 'Pokémon FireRed (Rev 1) (USA, Europe).gba',   'firered',     'FireRed',     3, 'gba', None),
        ('GBA', 'Pokémon LeafGreen (Rev 1) (USA, Europe).gba', 'leafgreen',   'LeafGreen',   3, 'gba', None),
        ('NDS', 'Pokémon Diamond (USA).nds',                   'diamond',     'Diamond',     4, 'g4',  ('msgdata/msg.narc', 615)),
        ('NDS', 'Pokémon Pearl (USA).nds',                     'pearl',       'Pearl',       4, 'g4',  ('msgdata/msg.narc', 616)),
        ('NDS', 'Pokémon Platinum (Rev 1) (USA).nds',          'platinum',    'Platinum',    4, 'g4',  ('msgdata/pl_msg.narc', 700)),
        ('NDS', 'Pokémon HeartGold (USA).nds',                 'heartgold',   'HeartGold',   4, 'g4',  ('a/0/2/7', 803)),
        ('NDS', 'Pokémon SoulSilver (USA).nds',                'soulsilver',  'SoulSilver',  4, 'g4',  ('a/0/2/7', 804)),
        ('NDS', 'Pokémon Black (USA, Europe).nds',             'black',       'Black',       5, 'g5',  235),
        ('NDS', 'Pokémon White (USA, Europe).nds',             'white',       'White',       5, 'g5',  236),
        ('NDS', 'Pokémon Black 2 (USA, Europe).nds',           'black_2',     'Black 2',     5, 'g5',  442),
        ('NDS', 'Pokémon White 2 (USA, Europe).nds',           'white_2',     'White 2',     5, 'g5',  442),
    ]

    print('=== Extracting Gen 1–5 Pokédex entries directly from local ROMs ===')
    for subdir, fn, gslug, gname, gen, kind, extra in rom_specs:
        path = find_rom_file(subdir, fn)
        if not path:
            print(f'  [WARN] Missing ROM: {subdir}/{fn}')
            continue
        if kind == 'gb':
            data = extract_gen1_rom(path, sp_names)
            src = 'rom_gb'
        elif kind == 'gbc':
            data = extract_gen2_rom(path, sp_names)
            src = 'rom_gbc'
        elif kind == 'gba':
            data = extract_gen3_rom(path, sp_names)
            src = 'rom_gba'
        elif kind == 'g4':
            data = extract_gen4_rom(path, extra[0], extra[1], sp_names)
            src = 'rom_nds'
        else:
            data = extract_gen5_rom(path, extra, sp_names)
            src = 'rom_nds'
        for dex_no, txt in data.items():
            entries[(dex_no, '', gslug)] = (dex_no, sp_names.get(dex_no, f'Species#{dex_no}'), '', gslug, gname, gen, txt, src)
        print(f'  [{src:7s}] {gname:14s} (Gen {gen}): {len(data):4d} entries | #1={data.get(1, "")[:52]!r}')

    print('=== Loading Gen 6–9 entries from PokeAPI CSV (and filling any ROM gaps) ===')
    pa_rows = extract_pokeapi_entries(sp_names)
    pa_added = 0
    for row in pa_rows:
        key = (row[0], row[2], row[3])
        if key not in entries:
            entries[key] = row
            pa_added += 1
    print(f'  Added {pa_added:,} PokeAPI entries (Gen 6–9 + any gaps across {len(set(r[3] for r in pa_rows))} versions).')

    print('=== Loading BB2 alternate-form, regional-form & Mega entries ===')
    bb2_rows = extract_bb2_entries(sp_names)
    bb2_added = 0
    for row in bb2_rows:
        key = (row[0], row[2], row[3])
        if key not in entries:
            entries[key] = row
            bb2_added += 1
    print(f'  Added {bb2_added:,} BB2 ROM entries (including {sum(1 for r in bb2_rows if r[2])} alternate/regional/Mega forms).')

    # Write into SQLite
    con = init_db(DEFAULT_DB_PATH)
    con.execute('DELETE FROM pokedex_entries')
    con.executemany(
        '''INSERT OR REPLACE INTO pokedex_entries
           (dex_number, species_name, form_name, game_slug, game_name, gen, entry_text, source)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
        sorted(entries.values(), key=lambda r: (r[0], r[2], r[5], r[3])),
    )
    con.commit()
    total_sql = con.execute('SELECT COUNT(*) FROM pokedex_entries').fetchone()[0]
    uniq_sp = con.execute('SELECT COUNT(DISTINCT dex_number) FROM pokedex_entries').fetchone()[0]
    uniq_games = con.execute('SELECT COUNT(DISTINCT game_slug) FROM pokedex_entries').fetchone()[0]
    con.close()
    print(f'=== SQLite updated: {total_sql:,} rows across {uniq_sp} species and {uniq_games} games ===')

    # Write standalone JSON DB grouped by dex_number
    by_dex: dict[str, dict] = {}
    for dex_no, sp_nm, form_nm, gslug, gname, gen, txt, src in sorted(entries.values(), key=lambda r: (r[0], r[2], r[5], r[3])):
        k = str(dex_no)
        if k not in by_dex:
            by_dex[k] = {'dex_number': dex_no, 'species_name': sp_nm, 'entries': [], 'form_entries': defaultdict(list)}
        rec = {'game_slug': gslug, 'game': gname, 'gen': gen, 'text': txt, 'source': src}
        if form_nm:
            by_dex[k]['form_entries'][form_nm].append(rec)
        else:
            by_dex[k]['entries'].append(rec)
    # Convert defaultdicts to normal dicts
    for v in by_dex.values():
        v['form_entries'] = dict(v['form_entries'])

    payload = {
        'meta': {
            'total_entries': total_sql,
            'unique_species': uniq_sp,
            'unique_games': uniq_games,
            'sources': sorted(set(r[7] for r in entries.values())),
        },
        'species': by_dex,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'Wrote {OUT_JSON} ({OUT_JSON.stat().st_size / 1_048_576:.2f} MB)')


def _fetch_bulbapedia_wikitexts(species_by_dex: dict[int, str]) -> dict[int, str]:
    import time
    import urllib.parse
    import urllib.request

    unique_dex = sorted(species_by_dex)
    titles = [f'{species_by_dex[d]}_(Pokémon)' for d in unique_dex]
    wt_by_dex: dict[int, str] = {}
    for i in range(0, len(titles), 15):
        batch_dex = unique_dex[i:i + 15]
        batch = titles[i:i + 15]
        params = urllib.parse.urlencode({
            'action': 'query',
            'prop': 'revisions',
            'rvprop': 'content',
            'rvslots': 'main',
            'titles': '|'.join(batch),
            'redirects': '1',
            'format': 'json',
            'formatversion': '2',
        })
        url = f'https://bulbapedia.bulbagarden.net/w/api.php?{params}'
        req = urllib.request.Request(url, headers={'User-Agent': 'BoundlessBlack2DexResearch/1.0'})
        resp = json.loads(urllib.request.urlopen(req, timeout=30).read().decode('utf-8'))
        redir = {r['from']: r['to'] for r in resp.get('query', {}).get('redirects', [])}
        norm = {r['from']: r['to'] for r in resp.get('query', {}).get('normalized', [])}
        pages_by_t = {p['title']: p for p in resp['query']['pages']}
        for d, t in zip(batch_dex, batch):
            t2 = norm.get(t, t.replace('_', ' '))
            t3 = redir.get(t2, t2)
            p = pages_by_t.get(t3)
            if p and 'revisions' in p:
                wt_by_dex[d] = p['revisions'][0]['slots']['main']['content']
        if i + 15 < len(titles):
            time.sleep(0.3)
    return wt_by_dex


def _match_bp_regional_form(nat: int, fm: int, label450: str, forms_dict: dict[str, list[dict]]) -> list[str]:
    lbl = label450.replace('’', "'").strip()
    low = lbl.lower()
    if nat == 53 and fm == 1:
        return [k for k in forms_dict if 'alolan' in k.lower()]
    if nat == 128:
        return [k for k in forms_dict if low in k.lower()]
    if nat == 25:
        return [k for k in forms_dict if 'cap' in low and low in k.lower()]
    if nat == 774:
        return [k for k in forms_dict if 'core' in k.lower()]
    if nat == 773:
        return [k for k in forms_dict if 'all other' in k.lower()]
    if nat == 718:
        want = '10% forme' if fm in (1, 3) else '50% forme'
        return [k for k in forms_dict if k.lower() == want]
    if nat == 550 and fm == 2:
        return [k for k in forms_dict if 'white-striped' in k.lower()]
    if nat == 555 and fm == 2:
        return [k for k in forms_dict if k.lower() == 'galarian form']
    if nat == 892 and fm == 1:
        return [k for k in forms_dict if k.lower() == 'rapid strike style']
    if nat == 666:
        return [k for k in forms_dict if k.lower() == low or k.lower() == low + ' pattern']
    return [k for k in forms_dict if k.replace('’', "'").lower() == low]


def update_megas_in_db_json() -> None:
    """Pull all 130 official Mega / Primal / Ultra / Gigantamax entries AND all 153 official
    regional/alternate form entries into research/snapshots/pokedex_entries_db.json."""
    import zipfile

    snap = ROOT / 'data' / 'guide' / 'guide_assets.zip'
    with zipfile.ZipFile(snap) as z:
        dex_fn = [n for n in z.namelist() if n.startswith('public/data/dex.')][0]
        dex = json.loads(z.read(dex_fn))
    base_names = {r['d']: r['n'] for r in dex if r['f'] == 0}
    mega_specs = [(r['d'], r['f'], r['n'], base_names[r['d']]) for r in dex if r.get('m')]
    megas = extract_mega_entries_from_bulbapedia(mega_specs)

    db = json.loads(OUT_JSON.read_text(encoding='utf-8'))
    sp_names = {int(k): v['species_name'] for k, v in db['species'].items()}

    # Also pull all BB2_DEX_FORM_RUNS regional/alternate forms (bank 442 slots 1109..1270)
    rom_path = BB2_ROM if BB2_ROM.is_file() else (ROOT / 'roms' / 'boundless_black2_vol1.nds')
    forms_out: dict[str, dict] = {}
    if rom_path.is_file():
        from tools.vol2.vol2_lib import BB2Lookup, species_ids_from_rom
        rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
        lut = BB2Lookup(rom)
        species_ids = species_ids_from_rom(lut)
        n002 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/2')])
        f450 = decode_gen5_text(bytes(n002.files[450]))

        run_species_by_dex = {species_ids.to_national_dex(sp): sp_names[species_ids.to_national_dex(sp)] for sp, _, _, _ in BB2_DEX_FORM_RUNS}
        wt_by_dex = _fetch_bulbapedia_wikitexts(run_species_by_dex)
        parsed_by_dex = {d: _parse_bulbapedia_dex_section(wt) for d, wt in wt_by_dex.items()}

        for sp, f0, fcnt, sbase in BB2_DEX_FORM_RUNS:
            nat = species_ids.to_national_dex(sp)
            fd = {k: v for k, v in parsed_by_dex.get(nat, {}).items() if k}
            for fi in range(fcnt):
                fm = f0 + fi
                b442_idx = 1109 + sbase + fi
                lbl = f450[b442_idx]
                ks = _match_bp_regional_form(nat, fm, lbl, fd)
                recs = []
                for k in ks:
                    for e in fd[k]:
                        txt = e['text']
                        assert not any(ch in txt for ch in '{}[]<>'), f'Unparsed wiki markup in #{nat} {lbl}: {txt!r}'
                        for v in e['versions']:
                            if v in BULBAPEDIA_VERSION_MAP:
                                slug, gname, gen = BULBAPEDIA_VERSION_MAP[v]
                                recs.append({
                                    'game_slug': slug,
                                    'game': gname,
                                    'gen': gen,
                                    'text': txt,
                                    'source': 'bulbapedia_official',
                                })
                if recs:
                    recs.sort(key=lambda r: (r['gen'], r['game_slug']))
                    forms_out[f'{nat}:{fm}'] = {
                        'dex_number': nat,
                        'rom_sid': sp,
                        'form': fm,
                        'form_label': lbl,
                        'species_name': sp_names[nat],
                        'bank442_idx': b442_idx,
                        'entries': recs,
                    }

    # Remove any stale bogus bb2_rom entries that previously collided with Mega form slots
    mega_keys = {(v['dex_number'], v['form']) for v in megas.values()}
    for d, fm in mega_keys:
        sp_rec = db['species'].get(str(d))
        if sp_rec and isinstance(sp_rec.get('form_entries'), dict):
            fk = f'form_{fm}'
            if fk in sp_rec['form_entries']:
                sp_rec['form_entries'][fk] = [
                    e for e in sp_rec['form_entries'][fk] if e.get('source') != 'bb2_rom'
                ]
                if not sp_rec['form_entries'][fk]:
                    del sp_rec['form_entries'][fk]
    db['megas'] = megas
    if forms_out:
        db['forms'] = forms_out
    total_mega_entries = sum(len(v['entries']) for v in megas.values())
    total_form_entries = sum(len(v['entries']) for v in forms_out.values())
    sources = sorted(set(db.get('meta', {}).get('sources', [])) | {'bulbapedia_official'})
    db['meta']['total_megas'] = len(megas)
    db['meta']['total_mega_entries'] = total_mega_entries
    db['meta']['total_forms'] = len(forms_out)
    db['meta']['total_form_entries'] = total_form_entries
    db['meta']['sources'] = sources
    OUT_JSON.write_text(json.dumps(db, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'Updated {OUT_JSON}: {len(megas)} Megas ({total_mega_entries} entries) + {len(forms_out)} Regional/Alt Forms ({total_form_entries} entries)')


if __name__ == '__main__':
    import sys
    if '--update-megas-only' in sys.argv:
        update_megas_in_db_json()
    else:
        main()
