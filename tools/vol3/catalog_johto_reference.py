#!/usr/bin/env python3
"""Clean-room Johto Reference DB extraction & normalization pipeline.

Extracts structured world, entity, script, encounter, trainer, item, move,
species, shop, static/gift, and dialogue data from local Johto reference ROMs
and upstream documentation into a normalized, deeply indexed SQLite database at:

    build/johto_reference/johto_catalog.sqlite

All generated artifacts (patched ROMs, SQLite databases, intermediate caches)
stay strictly inside gitignored ``build/johto_reference/``.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sqlite3
import struct
import subprocess
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import ndspy.codeCompression
import ndspy.narc
import ndspy.rom

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "build" / "johto_reference"
DEFAULT_DB_PATH = OUT_DIR / "johto_catalog.sqlite"
HEARTFELT_REPO = REPO_ROOT / "build" / "upstream" / "heartfelt-gold"

DEFAULT_SOURCES: dict[str, dict[str, Any]] = {
    "journey": {
        "title": "Pokémon Journey (v1.0.5)",
        "platform": "gba",
        "engine_family": "gba-decomp-bpre",
        "paths": [
            Path("/Users/wsedlacek/.t3/userdata/attachments/16be79f9-7d69-46c5-8497-a67c8e5d0ea1-03367ce3-568f-4c56-8389-864c71385cfc-gba.gba"),
        ],
    },
    "soulgold": {
        "title": "Soulgold (v1.2.1)",
        "platform": "gba",
        "engine_family": "gba-decomp-bpee",
        "paths": [
            Path("/Users/wsedlacek/.t3/userdata/attachments/16be79f9-7d69-46c5-8497-a67c8e5d0ea1-342b54b0-17e7-4f52-9d77-13cba7e2796a-gba.gba"),
        ],
    },
    "heart_and_soul": {
        "title": "Pokémon Heart and Soul (v2.0.6)",
        "platform": "gba",
        "engine_family": "gba-decomp-bpee",
        "paths": [
            Path("/Users/wsedlacek/.t3/userdata/attachments/16be79f9-7d69-46c5-8497-a67c8e5d0ea1-3b2522d2-b8af-431d-9443-fa3f0d18600c-gba.gba"),
        ],
    },
    "base_heartgold": {
        "title": "Pokémon HeartGold (USA)",
        "platform": "nds",
        "engine_family": "gen4-hgss",
        "paths": [
            Path("/Users/wsedlacek/ROMS/Pokémon/NDS/Pokémon HeartGold (USA).nds"),
            Path("/Users/wsedlacek/Code/boundless-vol-2/roms/Pokémon HeartGold (USA).nds"),
            REPO_ROOT / "roms" / "Pokémon HeartGold (USA).nds",
        ],
    },
    "base_soulsilver": {
        "title": "Pokémon SoulSilver (USA)",
        "platform": "nds",
        "engine_family": "gen4-hgss",
        "paths": [
            Path("/Users/wsedlacek/ROMS/Pokémon/NDS/Pokémon SoulSilver (USA).nds"),
            Path("/Users/wsedlacek/Code/boundless-vol-2/roms/Pokémon SoulSilver (USA).nds"),
            REPO_ROOT / "roms" / "Pokémon SoulSilver (USA).nds",
        ],
    },
    "heartfelt_gold_rom": {
        "title": "Heartfelt Gold (v1.0.15 Patched ROM)",
        "platform": "nds",
        "engine_family": "gen4-hg-engine",
        "xdelta": HEARTFELT_REPO / "xDelta" / "Heartfelt-Gold-v1.0.15-Patch.xdelta",
        "out_rom": OUT_DIR / "heartfelt_gold_v1.0.15.nds",
    },
    "origin_heartgold": {
        "title": "Origin HeartGold (v4.0.3-EN-1.0.0-RC8)",
        "platform": "nds",
        "engine_family": "gen4-hg-engine",
        "paths": [
            Path("/Users/wsedlacek/Desktop/originhg-4.0.3-EN-1.0.0-RC8.nds"),
        ],
    },
    "boundless_black2": {
        "title": "Boundless Black 2 (Base NDS ROM)",
        "platform": "nds",
        "engine_family": "gen5-bw2",
        "paths": [
            Path("/Users/wsedlacek/Code/boundless-vol-2/roms/boundless_black2.nds"),
            REPO_ROOT / "roms" / "boundless_black2.nds",
        ],
    },
    "heartfelt_gold_repo": {
        "title": "Heartfelt Gold (Upstream Repo Docs, HG-Engine & Maps)",
        "platform": "repo",
        "engine_family": "hg-engine-docs",
        "paths": [HEARTFELT_REPO],
    },
}

NATURES = [
    "Hardy", "Lonely", "Brave", "Adamant", "Naughty",
    "Bold", "Docile", "Relaxed", "Impish", "Lax",
    "Timid", "Hasty", "Serious", "Jolly", "Naive",
    "Modest", "Mild", "Quiet", "Bashful", "Rash",
    "Calm", "Gentle", "Sassy", "Careful", "Quirky",
]

GBA_TYPES = {
    0: "None", 1: "Normal", 2: "Fighting", 3: "Flying", 4: "Poison",
    5: "Ground", 6: "Rock", 7: "Bug", 8: "Ghost", 9: "Steel",
    10: "Mystery", 11: "Fire", 12: "Water", 13: "Grass", 14: "Electric",
    15: "Psychic", 16: "Ice", 17: "Dragon", 18: "Dark", 19: "Fairy",
}

GEN4_TYPES = [
    "Normal", "Fighting", "Flying", "Poison", "Ground", "Rock", "Bug",
    "Ghost", "Steel", "Mystery", "Fire", "Water", "Grass", "Electric",
    "Psychic", "Ice", "Dragon", "Dark", "Fairy",
]

GEN5_TYPES = [
    "Normal", "Fighting", "Flying", "Poison", "Ground", "Rock", "Bug",
    "Ghost", "Steel", "Fire", "Water", "Grass", "Electric", "Psychic",
    "Ice", "Dragon", "Dark", "Fairy",
]


# =============================================================================
# SQLite Schema
# =============================================================================

SCHEMA_SQL = """
PRAGMA foreign_keys = OFF;

CREATE TABLE sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    platform TEXT NOT NULL,
    engine_family TEXT NOT NULL,
    rom_path TEXT,
    sha256 TEXT,
    status TEXT NOT NULL,
    notes TEXT
);

CREATE TABLE species (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    species_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    type1 TEXT,
    type2 TEXT,
    bst INTEGER,
    base_stats_json TEXT
);

CREATE TABLE moves (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    move_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    type TEXT,
    category TEXT,
    power INTEGER,
    accuracy INTEGER,
    pp INTEGER
);

CREATE TABLE items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    item_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    pocket TEXT,
    price INTEGER,
    tm_hm_move TEXT,
    description TEXT
);

CREATE TABLE maps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    map_id TEXT NOT NULL,
    group_id INTEGER,
    local_id INTEGER,
    zone_id INTEGER,
    name TEXT,
    region TEXT,
    width INTEGER,
    height INTEGER,
    music_id INTEGER,
    weather TEXT,
    script_file_id INTEGER,
    text_bank_id INTEGER,
    entity_file_id INTEGER,
    encounter_id INTEGER,
    raw_header_json TEXT
);

CREATE TABLE npcs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    map_id TEXT NOT NULL,
    npc_index INTEGER NOT NULL,
    obj_id INTEGER,
    sprite_id INTEGER,
    x INTEGER,
    y INTEGER,
    z INTEGER,
    facing INTEGER,
    movement_type INTEGER,
    sight_range INTEGER,
    flag_id INTEGER,
    script_id TEXT,
    is_trainer INTEGER DEFAULT 0,
    trainer_id INTEGER,
    label TEXT,
    raw_json TEXT
);

CREATE TABLE warps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    map_id TEXT NOT NULL,
    warp_index INTEGER NOT NULL,
    x INTEGER,
    y INTEGER,
    z INTEGER,
    dest_map_id TEXT,
    dest_warp_id INTEGER,
    dest_x INTEGER,
    dest_y INTEGER,
    dest_z INTEGER,
    raw_json TEXT
);

CREATE TABLE triggers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    map_id TEXT NOT NULL,
    trigger_index INTEGER NOT NULL,
    x INTEGER,
    y INTEGER,
    z INTEGER,
    width INTEGER,
    height INTEGER,
    var_id INTEGER,
    var_value INTEGER,
    script_id TEXT,
    raw_json TEXT
);

CREATE TABLE bg_events_and_hidden_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    map_id TEXT NOT NULL,
    event_index INTEGER NOT NULL,
    kind TEXT NOT NULL,
    x INTEGER,
    y INTEGER,
    z INTEGER,
    item_id INTEGER,
    item_name TEXT,
    quantity INTEGER,
    flag_id INTEGER,
    script_id TEXT,
    text_preview TEXT,
    raw_json TEXT
);

CREATE TABLE world_items_and_tms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    map_id TEXT NOT NULL,
    source_kind TEXT NOT NULL,
    x INTEGER,
    y INTEGER,
    z INTEGER,
    item_id INTEGER,
    item_name TEXT,
    quantity INTEGER,
    is_tm_hm INTEGER DEFAULT 0,
    flag_id INTEGER,
    script_id TEXT,
    raw_json TEXT
);

CREATE TABLE encounters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    map_id TEXT,
    encounter_table_id INTEGER,
    method TEXT NOT NULL,
    slot_index INTEGER,
    species_id INTEGER,
    species_name TEXT NOT NULL,
    min_level INTEGER,
    max_level INTEGER,
    rate_pct REAL,
    time_or_season TEXT
);

CREATE TABLE trainers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    trainer_id INTEGER NOT NULL,
    name TEXT,
    trainer_class TEXT,
    map_id TEXT,
    location_name TEXT,
    is_double INTEGER DEFAULT 0,
    ai_flags INTEGER,
    items_json TEXT,
    prize_money INTEGER,
    intro_text TEXT,
    defeat_text TEXT,
    post_text TEXT
);

CREATE TABLE trainer_pokemon (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    trainer_id INTEGER NOT NULL,
    slot_index INTEGER NOT NULL,
    species_id INTEGER,
    species_name TEXT NOT NULL,
    level INTEGER,
    held_item TEXT,
    ability TEXT,
    nature TEXT,
    iv_or_difficulty TEXT,
    evs_json TEXT,
    moves_json TEXT
);

CREATE TABLE dialogue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    bank_id INTEGER,
    entry_id INTEGER,
    map_id TEXT,
    speaker TEXT,
    text TEXT NOT NULL,
    context_tag TEXT
);

CREATE VIRTUAL TABLE dialogue_fts USING fts5(
    text,
    speaker,
    context_tag,
    content='dialogue',
    content_rowid='id'
);

CREATE TABLE scripts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    script_file_id INTEGER,
    script_id TEXT,
    map_id TEXT,
    size_bytes INTEGER,
    calls_trainers_json TEXT,
    gives_items_json TEXT,
    sets_flags_json TEXT,
    references_texts_json TEXT,
    notes TEXT
);

CREATE TABLE shops_and_marts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    map_id TEXT,
    shop_id TEXT,
    item_id INTEGER,
    item_name TEXT,
    price INTEGER
);

CREATE TABLE gifts_trades_statics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    map_id TEXT,
    kind TEXT NOT NULL,
    x INTEGER,
    y INTEGER,
    z INTEGER,
    species_id INTEGER,
    species_name TEXT,
    level INTEGER,
    held_item TEXT,
    script_id TEXT,
    notes TEXT
);
"""

INDEX_SQL = """
CREATE INDEX idx_species_src_name ON species(source_id, name);
CREATE INDEX idx_species_src_id ON species(source_id, species_id);
CREATE INDEX idx_moves_src_name ON moves(source_id, name);
CREATE INDEX idx_moves_src_id ON moves(source_id, move_id);
CREATE INDEX idx_items_src_name ON items(source_id, name);
CREATE INDEX idx_items_src_id ON items(source_id, item_id);
CREATE INDEX idx_maps_src_map ON maps(source_id, map_id);
CREATE INDEX idx_maps_src_name ON maps(source_id, name);
CREATE INDEX idx_maps_src_zone ON maps(source_id, zone_id);
CREATE INDEX idx_npcs_src_map ON npcs(source_id, map_id);
CREATE INDEX idx_npcs_src_tr ON npcs(source_id, trainer_id);
CREATE INDEX idx_warps_src_map ON warps(source_id, map_id);
CREATE INDEX idx_triggers_src_map ON triggers(source_id, map_id);
CREATE INDEX idx_bg_src_map ON bg_events_and_hidden_items(source_id, map_id);
CREATE INDEX idx_bg_src_item ON bg_events_and_hidden_items(source_id, item_name);
CREATE INDEX idx_world_items_src_map ON world_items_and_tms(source_id, map_id);
CREATE INDEX idx_world_items_src_item ON world_items_and_tms(source_id, item_name);
CREATE INDEX idx_enc_src_map ON encounters(source_id, map_id);
CREATE INDEX idx_enc_src_sp ON encounters(source_id, species_name);
CREATE INDEX idx_tr_src_id ON trainers(source_id, trainer_id);
CREATE INDEX idx_tr_src_map ON trainers(source_id, map_id);
CREATE INDEX idx_trp_src_tr ON trainer_pokemon(source_id, trainer_id);
CREATE INDEX idx_trp_src_sp ON trainer_pokemon(source_id, species_name);
CREATE INDEX idx_dlg_src_map ON dialogue(source_id, map_id);
CREATE INDEX idx_dlg_src_bank ON dialogue(source_id, bank_id, entry_id);
CREATE INDEX idx_scr_src_map ON scripts(source_id, map_id);
CREATE INDEX idx_shops_src_map ON shops_and_marts(source_id, map_id);
CREATE INDEX idx_shops_src_item ON shops_and_marts(source_id, item_name);
CREATE INDEX idx_gifts_src_map ON gifts_trades_statics(source_id, map_id);
CREATE INDEX idx_gifts_src_sp ON gifts_trades_statics(source_id, species_name);
"""


# =============================================================================
# Helpers
# =============================================================================

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def find_existing(paths: list[Path]) -> Path | None:
    for p in paths:
        if p.exists():
            return p
    return None


def is_tm_hm_name(name: str) -> int:
    u = (name or "").strip().upper()
    return 1 if re.match(r"^(TM|HM|TR)\d{2}\b", u) else 0


def extract_speaker(text: str) -> str | None:
    if not text:
        return None
    first = text.split("\n", 1)[0].strip()
    m = re.match(r"^([A-Z][A-Za-z0-9 .'\-♂♀]{1,22}):\s+\S", first)
    if m:
        cand = m.group(1).strip()
        if cand.lower() not in ("note", "tip", "warning", "hint", "trainer tips", "sign"):
            return cand
    return None


def classify_region(name: str) -> str:
    n = (name or "").lower()
    if any(k in n for k in (
        "new bark", "cherrygrove", "violet", "azalea", "goldenrod", "ecruteak",
        "olivine", "cianwood", "mahogany", "blackthorn", "lake of rage", "mt. silver",
        "sprout tower", "ruins of alph", "union cave", "slowpoke well", "ilex forest",
        "national park", "burned tower", "bell tower", "tin tower", "whirl islands",
        "mt. mortar", "ice path", "dragon's den", "dragons den", "dark cave",
        "tohjo", "silver cave", "bellchime", "embedded tower", "cliff cave",
        "safari zone", "lighthouse", "battle frontier", "pokeathlon", "pokéathlon",
        "radio tower",
    )):
        return "Johto"
    m = re.search(r"\broute\s+(\d+)\b", n)
    if m:
        rn = int(m.group(1))
        if 26 <= rn <= 48:
            return "Johto"
        if 1 <= rn <= 25:
            return "Kanto"
        if 101 <= rn <= 134:
            return "Hoenn"
        if 201 <= rn <= 230:
            return "Sinnoh"
    if any(k in n for k in (
        "pallet", "viridian", "pewter", "cerulean", "vermilion", "lavender",
        "celadon", "fuchsia", "saffron", "cinnabar", "indigo plateau", "mt. moon",
        "rock tunnel", "power plant", "diglett", "seafoam", "victory road",
        "silph", "s.s. anne", "s.s. aqua", "kanto", "sevii", "one island",
        "two island", "three island", "four island", "five island", "six island", "seven island",
    )):
        return "Kanto"
    if any(k in n for k in (
        "aspertia", "floccesy", "virbank", "castelia", "nimbasa", "driftveil",
        "mistralton", "lentimas", "undella", "lacunosa", "opelucid", "humilau",
        "nuvema", "accumula", "striaton", "nacrene", "icirrus", "black city",
        "white forest", "unova", "pwt", "pokéstar", "chargestone", "relic castle",
        "giant chasm", "pinwheel", "desert resort", "reversal", "twist mountain",
        "dragonspiral", "celestial tower", "plasma", "pledge grove",
    )):
        return "Unova"
    if any(k in n for k in (
        "littleroot", "oldale", "petalburg", "rustboro", "dewford", "slateport",
        "mauville", "verdanturf", "fallarbor", "lavaridge", "fortree", "lilycove",
        "mossdeep", "sootopolis", "pacifidlog", "ever grande", "hoenn",
    )):
        return "Hoenn"
    if any(k in n for k in (
        "twinleaf", "sandgem", "jubilife", "oreburgh", "floaroma", "eterna",
        "hearthome", "solaceon", "veilstone", "pastoria", "celestic", "canalave",
        "snowpoint", "sunyshore", "sinnoh", "sinjoh",
    )):
        return "Sinnoh"
    return "Other"


class SourceWriter:
    """Batched relational inserter for one source_id."""

    def __init__(self, conn: sqlite3.Connection, source_id: int) -> None:
        self.conn = conn
        self.sid = source_id
        self.bufs: dict[str, list[tuple[Any, ...]]] = defaultdict(list)

    def add(self, table: str, row: tuple[Any, ...]) -> None:
        self.bufs[table].append((self.sid,) + row)

    def flush(self) -> None:
        inserts = {
            "species": "INSERT INTO species(source_id, species_id, name, type1, type2, bst, base_stats_json) VALUES (?,?,?,?,?,?,?)",
            "moves": "INSERT INTO moves(source_id, move_id, name, type, category, power, accuracy, pp) VALUES (?,?,?,?,?,?,?,?)",
            "items": "INSERT INTO items(source_id, item_id, name, pocket, price, tm_hm_move, description) VALUES (?,?,?,?,?,?,?)",
            "maps": "INSERT INTO maps(source_id, map_id, group_id, local_id, zone_id, name, region, width, height, music_id, weather, script_file_id, text_bank_id, entity_file_id, encounter_id, raw_header_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            "npcs": "INSERT INTO npcs(source_id, map_id, npc_index, obj_id, sprite_id, x, y, z, facing, movement_type, sight_range, flag_id, script_id, is_trainer, trainer_id, label, raw_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            "warps": "INSERT INTO warps(source_id, map_id, warp_index, x, y, z, dest_map_id, dest_warp_id, dest_x, dest_y, dest_z, raw_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            "triggers": "INSERT INTO triggers(source_id, map_id, trigger_index, x, y, z, width, height, var_id, var_value, script_id, raw_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            "bg_events_and_hidden_items": "INSERT INTO bg_events_and_hidden_items(source_id, map_id, event_index, kind, x, y, z, item_id, item_name, quantity, flag_id, script_id, text_preview, raw_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            "world_items_and_tms": "INSERT INTO world_items_and_tms(source_id, map_id, source_kind, x, y, z, item_id, item_name, quantity, is_tm_hm, flag_id, script_id, raw_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            "encounters": "INSERT INTO encounters(source_id, map_id, encounter_table_id, method, slot_index, species_id, species_name, min_level, max_level, rate_pct, time_or_season) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            "trainers": "INSERT INTO trainers(source_id, trainer_id, name, trainer_class, map_id, location_name, is_double, ai_flags, items_json, prize_money, intro_text, defeat_text, post_text) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            "trainer_pokemon": "INSERT INTO trainer_pokemon(source_id, trainer_id, slot_index, species_id, species_name, level, held_item, ability, nature, iv_or_difficulty, evs_json, moves_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            "dialogue": "INSERT INTO dialogue(source_id, bank_id, entry_id, map_id, speaker, text, context_tag) VALUES (?,?,?,?,?,?,?)",
            "scripts": "INSERT INTO scripts(source_id, script_file_id, script_id, map_id, size_bytes, calls_trainers_json, gives_items_json, sets_flags_json, references_texts_json, notes) VALUES (?,?,?,?,?,?,?,?,?,?)",
            "shops_and_marts": "INSERT INTO shops_and_marts(source_id, map_id, shop_id, item_id, item_name, price) VALUES (?,?,?,?,?,?)",
            "gifts_trades_statics": "INSERT INTO gifts_trades_statics(source_id, map_id, kind, x, y, z, species_id, species_name, level, held_item, script_id, notes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        }
        cur = self.conn.cursor()
        for table, sql in inserts.items():
            rows = self.bufs.get(table)
            if rows:
                cur.executemany(sql, rows)
                rows.clear()
        self.conn.commit()


# =============================================================================
# Gen 3 (GBA Decomp / pokeemerald-expansion / pokefirered) Extractor
# =============================================================================

G3_CHARMAP: dict[int, str] = {
    0x00: " ", 0x01: "À", 0x02: "Á", 0x03: "Â", 0x04: "Ç", 0x05: "È", 0x06: "É",
    0x07: "Ê", 0x08: "Ë", 0x09: "Ì", 0x0B: "Î", 0x0C: "Ï", 0x0D: "Ò", 0x0E: "Ó",
    0x0F: "Ô", 0x10: "Œ", 0x11: "Ù", 0x12: "Ú", 0x13: "Û", 0x14: "Ñ", 0x15: "ß",
    0x16: "à", 0x17: "á", 0x19: "ç", 0x1A: "è", 0x1B: "é", 0x1C: "ê", 0x1D: "ë",
    0x1E: "ì", 0x20: "î", 0x21: "ï", 0x22: "ò", 0x23: "ó", 0x24: "ô", 0x25: "œ",
    0x26: "ù", 0x27: "ú", 0x28: "û", 0x29: "ñ", 0x2A: "º", 0x2B: "ª", 0x2D: "&",
    0x2E: "+", 0x34: "Lv", 0x35: "=", 0x36: ";", 0x51: "¿", 0x52: "¡",
    0x53: "PK", 0x54: "MN", 0x55: "PO", 0x56: "Ké", 0x57: "BL", 0x58: "OC", 0x59: "K",
    0x5A: "Í", 0x5B: "%", 0x5C: "(", 0x5D: ")", 0x68: "â", 0x6F: "í", 0x77: " ",
    0x79: "↑", 0x7A: "↓", 0x7B: "←", 0x7C: "→",
    0x85: "<", 0x86: ">",
    0xA0: "ʳ",
    0xAB: "!", 0xAC: "?", 0xAD: ".", 0xAE: "-", 0xAF: "·", 0xB0: "…",
    0xB1: "“", 0xB2: "”", 0xB3: "‘", 0xB4: "'", 0xB5: "♂", 0xB6: "♀",
    0xB7: "$", 0xB8: ",", 0xB9: "×", 0xBA: "/",
    0xEF: "▶", 0xF0: ":", 0xF1: "Ä", 0xF2: "Ö", 0xF3: "Ü", 0xF4: "ä", 0xF5: "ö", 0xF6: "ü",
    0xFA: "\n", 0xFB: "\n", 0xFE: "\n",
}
for _i, _ch in enumerate("0123456789"):
    G3_CHARMAP[0xA1 + _i] = _ch
for _i, _ch in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    G3_CHARMAP[0xBB + _i] = _ch
for _i, _ch in enumerate("abcdefghijklmnopqrstuvwxyz"):
    G3_CHARMAP[0xD5 + _i] = _ch

G3_REV = {v: k for k, v in G3_CHARMAP.items() if len(v) == 1 and k >= 0x00}
G3_REV[" "] = 0x00

G3_FD_VARS = {
    0x01: "{PLAYER}", 0x02: "{STR_VAR_1}", 0x03: "{STR_VAR_2}", 0x04: "{STR_VAR_3}",
    0x05: "{KUN}", 0x06: "{RIVAL}", 0x07: "{VERSION}", 0x08: "{EVIL_TEAM}",
    0x09: "{GOOD_TEAM}", 0x0A: "{EVIL_LEADER}", 0x0B: "{GOOD_LEADER}",
    0x0C: "{EVIL_LEGENDARY}", 0x0D: "{GOOD_LEGENDARY}",
}


def encode_g3(s: str) -> bytes:
    return bytes([G3_REV[c] for c in s])


def decode_g3(data: bytes, off: int, maxlen: int = 512) -> str:
    size = len(data)
    if off < 0 or off >= size:
        return ""
    out: list[str] = []
    i = 0
    while i < maxlen and off + i < size:
        b = data[off + i]
        i += 1
        if b == 0xFF:
            break
        if b == 0xFD:
            if off + i < size:
                v = data[off + i]
                i += 1
                out.append(G3_FD_VARS.get(v, f"{{VAR:{v:02X}}}"))
            continue
        if b == 0xFC:
            if off + i < size:
                cmd = data[off + i]
                i += 1
                # Control code arg lengths in Gen 3 text
                if cmd in (0x01, 0x02, 0x03, 0x06, 0x08, 0x0B, 0x0C, 0x0D, 0x0E, 0x10, 0x11, 0x12, 0x13, 0x14):
                    i += 1
                elif cmd == 0x04:
                    i += 3
                elif cmd in (0x05, 0x17, 0x18):
                    i += 2
            continue
        if b == 0xF7 or b == 0xF8 or b == 0xF9:
            if off + i < size:
                i += 1
            continue
        ch = G3_CHARMAP.get(b)
        if ch is not None:
            out.append(ch)
        else:
            return "" if len(out) < 3 and i < 6 else "".join(out)
    return "".join(out).strip()


def is_gba_ptr(v: int, size: int) -> bool:
    return 0x08000000 <= v < 0x08000000 + size


def gba_looks_like_text(data: bytes, off: int) -> str | None:
    if off < 0 or off + 4 >= len(data):
        return None
    s = decode_g3(data, off, 600)
    if len(s) < 3:
        return None
    printable = sum(1 for c in s if c.isprintable() or c == "\n")
    alpha = sum(1 for c in s if c.isalpha())
    if printable == len(s) and alpha >= 2:
        return s
    return None


def ingest_gba_rom(slug: str, rom_path: Path, writer: SourceWriter) -> dict[str, Any]:
    data = rom_path.read_bytes()
    size = len(data)
    meta: dict[str, Any] = {}

    # 1. Species (gSpeciesInfo)
    species_map: dict[int, str] = {}
    sp_base = sp_stride = sp_name_off = -1
    for b_s, i_s in (("Bulbasaur", "Ivysaur"), ("BULBASAUR", "IVYSAUR")):
        pb = data.find(encode_g3(b_s) + b"\xFF")
        if pb == -1:
            continue
        pi = data.find(encode_g3(i_s) + b"\xFF", pb + 1, pb + 600)
        if pi == -1:
            continue
        stride = pi - pb
        stats_b = bytes([45, 49, 49, 45, 65, 65])
        sb = data.rfind(stats_b, max(0, pb - 256), pb)
        if sb != -1:
            sp_stride = stride
            sp_name_off = pb - sb
            sp_base = sb - stride  # entry 0 = SPECIES_NONE
            break
    if sp_base >= 0:
        empty_run = 0
        for sid in range(1, 1800):
            o = sp_base + sid * sp_stride
            if o + sp_stride > size:
                break
            nm = decode_g3(data, o + sp_name_off, 24)
            hp, atk, df, spd, spa, spd2, t1, t2 = struct.unpack_from("<8B", data, o)
            if not nm or len(nm) > 22 or (hp == 0 and atk == 0 and df == 0):
                empty_run += 1
                if sid > 1000 and empty_run > 80:
                    break
                continue
            empty_run = 0
            type1 = GBA_TYPES.get(t1, str(t1))
            type2 = GBA_TYPES.get(t2, str(t2)) if t2 != t1 else None
            bst = hp + atk + df + spd + spa + spd2
            species_map[sid] = nm
            writer.add("species", (
                sid, nm, type1, type2, bst,
                json.dumps({"hp": hp, "atk": atk, "def": df, "spe": spd, "spa": spa, "spd": spd2}),
            ))
    meta["species_count"] = len(species_map)

    # 2. Moves (gMovesInfo)
    move_map: dict[int, str] = {}
    mv_base = mv_stride = -1
    for m1, m2 in (("Pound", "Karate Chop"), ("POUND", "KARATE CHOP")):
        p1 = data.find(encode_g3(m1) + b"\xFF")
        p2 = data.find(encode_g3(m2) + b"\xFF")
        if p1 == -1 or p2 == -1:
            continue
        r1 = data.find(struct.pack("<I", 0x08000000 + p1))
        r2 = data.find(struct.pack("<I", 0x08000000 + p2))
        if r1 != -1 and r2 != -1 and 32 <= (r2 - r1) <= 128:
            mv_stride = r2 - r1
            mv_base = r1 - mv_stride
            break
    if mv_base >= 0:
        # Detect category offset (journey uses 1=Physical/2=Special/3=Status, soulgold/hns use 0/1/2)
        b10_pound = data[mv_base + mv_stride + 10]
        cat_one_based = ((b10_pound >> 5) & 3) == 1
        cat_names = {1: "Physical", 2: "Special", 3: "Status"} if cat_one_based else {0: "Physical", 1: "Special", 2: "Status"}
        for mid in range(1, 1200):
            o = mv_base + mid * mv_stride
            if o + mv_stride > size:
                break
            np_ = struct.unpack_from("<I", data, o)[0]
            if not is_gba_ptr(np_, size):
                break
            nm = decode_g3(data, np_ - 0x08000000, 32)
            if not nm or len(nm) > 28:
                break
            u16_10 = struct.unpack_from("<H", data, o + 10)[0]
            mtype = GBA_TYPES.get(u16_10 & 0x1F, str(u16_10 & 0x1F))
            cat = cat_names.get((u16_10 >> 5) & 3, "Status")
            power = (u16_10 >> 7) & 0x1FF
            acc = data[o + 12] & 0x7F
            pp = data[o + 14]
            move_map[mid] = nm
            writer.add("moves", (mid, nm, mtype, cat, power, acc, pp))
    meta["moves_count"] = len(move_map)

    # 3. Items (gItemsInfo)
    item_map: dict[int, str] = {}
    item_price_map: dict[int, int] = {}
    it_name_off0 = it_stride = -1
    for m_s, u_s in (("Master Ball", "Ultra Ball"), ("MASTER BALL", "ULTRA BALL")):
        pm = data.find(encode_g3(m_s) + b"\xFF")
        pu = data.find(encode_g3(u_s) + b"\xFF")
        if pm == -1 or pu == -1:
            continue
        rm = data.find(struct.pack("<I", 0x08000000 + pm))
        # Find Ultra Ball ptr near rm
        for stride in (44, 48, 52, 40):
            if rm - stride >= 0:
                cand_u = struct.unpack_from("<I", data, rm - stride)[0]
                if is_gba_ptr(cand_u, size) and decode_g3(data, cand_u - 0x08000000, 24).lower() == "ultra ball":
                    it_stride = stride
                    it_name_off0 = rm - 4 * stride
                    break
        if it_stride > 0:
            break
    if it_name_off0 >= 0:
        for iid in range(1, 1500):
            np_off = it_name_off0 + iid * it_stride
            if np_off + 24 > size or np_off < 20:
                break
            np_ = struct.unpack_from("<I", data, np_off)[0]
            if not is_gba_ptr(np_, size):
                if iid > 300:
                    break
                continue
            nm = decode_g3(data, np_ - 0x08000000, 28)
            if not nm or len(nm) > 26:
                if iid > 300:
                    break
                continue
            price = struct.unpack_from("<I", data, np_off - 20)[0]
            if price > 1_000_000:
                price = 0
            dp = struct.unpack_from("<I", data, np_off - 8)[0]
            desc = decode_g3(data, dp - 0x08000000, 200) if is_gba_ptr(dp, size) else ""
            # Pocket byte sits near +12..+14 after name ptr; normalize by item name/prefix
            pocket_byte = data[np_off + 12] if np_off + 12 < size else 0
            tm_mv = None
            if is_tm_hm_name(nm):
                tm_mv = desc.split("\n")[0][:60] if desc else nm
            item_map[iid] = nm
            item_price_map[iid] = price
            writer.add("items", (iid, nm, str(pocket_byte), price, tm_mv, desc))
    meta["items_count"] = len(item_map)

    # 4. Region Map Entries (gRegionMapEntries)
    # First check Littleroot Town (exact sec=0 in Emerald/Expansion-based hacks like Journey & Soulgold),
    # else locate Violet City / New Bark Town and anchor against map(0,0) / map(0,2) once gMapGroups is found.
    sec_names: dict[int, str] = {}
    rm_base = -1
    for probe in ("Littleroot Town", "LITTLEROOT TOWN"):
        p = data.find(encode_g3(probe) + b"\xFF")
        if p == -1:
            continue
        target = struct.pack("<I", 0x08000000 + p)
        pos_r = 0
        while True:
            ref = data.find(target, pos_r)
            if ref == -1:
                break
            if (ref & 3) == 0 and ref >= 4:
                # Verify entry+1 (Oldale Town) is also a valid RegionMapLocation
                x1, y1, w1, h1, np1 = struct.unpack_from("<BBBBI", data, ref + 4)
                if x1 <= 40 and y1 <= 40 and w1 <= 20 and h1 <= 20 and is_gba_ptr(np1, size):
                    s1 = decode_g3(data, np1 - 0x08000000, 32)
                    if s1 and len(s1) >= 3:
                        rm_base = ref - 4
                        break
            pos_r = ref + 1
        if rm_base >= 0:
            break
    if rm_base >= 0:
        for idx in range(260):
            cur = rm_base + idx * 8
            if cur + 8 > size:
                break
            x, y, w, h, np_ = struct.unpack_from("<BBBBI", data, cur)
            if np_ == 0 and x == 0 and y == 0 and w == 0 and h == 0:
                continue
            if x > 45 or y > 45 or w > 25 or h > 25 or not is_gba_ptr(np_, size):
                if idx > 150:
                    break
                continue
            s = decode_g3(data, np_ - 0x08000000, 36)
            if s:
                sec_names[idx] = s

    # 5. MapGroups (gMapGroups) -> Maps + Events + Script Walking
    def valid_map_header(off: int) -> bool:
        if off < 0 or off + 28 > size or (off & 3):
            return False
        ml, ev, ms, conn, mus, mlid, sec, cave, weath, mtype = struct.unpack_from("<IIIIHHBBBB", data, off)
        if not (is_gba_ptr(ml, size) and is_gba_ptr(ev, size) and is_gba_ptr(ms, size)):
            return False
        if conn != 0 and not is_gba_ptr(conn, size):
            return False
        if mlid == 0 or mlid > 2500 or mtype > 15 or weath > 30:
            return False
        ev_off = ev - 0x08000000
        if ev_off + 20 > size:
            return False
        no, nw, nc, nb, po, pw, pc, pb = struct.unpack_from("<BBBBIIII", data, ev_off)
        if no > 80 or nw > 80 or nc > 80 or nb > 80:
            return False
        for cnt, ptr in ((no, po), (nw, pw), (nc, pc), (nb, pb)):
            if cnt > 0 and not is_gba_ptr(ptr, size):
                return False
            if cnt == 0 and ptr != 0 and not is_gba_ptr(ptr, size):
                return False
        ml_off = ml - 0x08000000
        if ml_off + 24 > size:
            return False
        w, h, _, p2, p3, _ = struct.unpack_from("<IIIIII", data, ml_off)
        return 1 <= w <= 256 and 1 <= h <= 256 and is_gba_ptr(p2, size) and is_gba_ptr(p3, size)

    gmg_off = ngroups = -1
    for off in range(0x100000, size - 64, 4):
        p0, p1, p2, p3 = struct.unpack_from("<IIII", data, off)
        if not (is_gba_ptr(p0, size) and is_gba_ptr(p1, size) and is_gba_ptr(p2, size) and is_gba_ptr(p3, size)):
            continue
        if (p0 | p1 | p2 | p3) & 3:
            continue
        ok4 = True
        for gp in (p0, p1, p2, p3):
            mp = struct.unpack_from("<I", data, gp - 0x08000000)[0]
            if not is_gba_ptr(mp, size) or not valid_map_header(mp - 0x08000000):
                ok4 = False
                break
        if not ok4:
            continue
        g = 0
        while off + g * 4 + 4 <= size and g < 80:
            gp = struct.unpack_from("<I", data, off + g * 4)[0]
            if not is_gba_ptr(gp, size) or (gp & 3):
                break
            mp = struct.unpack_from("<I", data, gp - 0x08000000)[0]
            if not is_gba_ptr(mp, size) or not valid_map_header(mp - 0x08000000):
                break
            g += 1
        if g >= 10:
            gmg_off, ngroups = off, g
            break

    # Fallback RegionMap alignment (e.g., Heart & Soul where sec 0..58 are NULLed out):
    # Anchor NEW BARK TOWN to map (0,0)'s regionMapSectionId!
    if not sec_names and gmg_off >= 0:
        gp0 = struct.unpack_from("<I", data, gmg_off)[0] - 0x08000000
        mp0 = struct.unpack_from("<I", data, gp0)[0] - 0x08000000
        sec0 = data[mp0 + 20]
        for probe in ("NEW BARK TOWN", "New Bark Town", "PALLET TOWN", "Pallet Town"):
            p = data.find(encode_g3(probe) + b"\xFF")
            if p == -1:
                continue
            target = struct.pack("<I", 0x08000000 + p)
            pos_r = 0
            while True:
                ref = data.find(target, pos_r)
                if ref == -1:
                    break
                if (ref & 3) == 0 and ref >= 4:
                    rm_try = (ref - 4) - sec0 * 8
                    if rm_try >= 0:
                        for idx in range(260):
                            cur = rm_try + idx * 8
                            if cur + 8 > size:
                                break
                            x, y, w, h, np_ = struct.unpack_from("<BBBBI", data, cur)
                            if np_ == 0 and x == 0 and y == 0 and w == 0 and h == 0:
                                continue
                            if x > 45 or y > 45 or w > 25 or h > 25 or not is_gba_ptr(np_, size):
                                if idx > sec0 + 10:
                                    break
                                continue
                            s = decode_g3(data, np_ - 0x08000000, 36)
                            if s:
                                sec_names[idx] = s
                        if len(sec_names) >= 20:
                            break
                pos_r = ref + 1
            if sec_names:
                break
    meta["region_map_entries"] = len(sec_names)

    # XSE / GBA bytecode mini-analyzer for a script pointer
    seen_dialogue_ptrs: set[tuple[str, int]] = set()
    trainer_map_links: dict[int, dict[str, Any]] = {}
    seen_shop_ptrs: set[tuple[str, int]] = set()
    map_names_by_id: dict[str, str] = {}

    def walk_gba_script(
        script_ptr: int,
        map_id: str,
        x: int | None,
        y: int | None,
        z: int | None,
        flag_id: int | None,
        context_kind: str,
    ) -> dict[str, Any]:
        result: dict[str, Any] = {
            "trainers": [],
            "items": [],
            "flags": [],
            "texts": [],
            "shops": [],
            "gifts": [],
            "size": 0,
        }
        if not is_gba_ptr(script_ptr, size):
            return result
        root_off = script_ptr - 0x08000000
        queue = [root_off]
        visited: set[int] = set()
        var_state: dict[int, int] = {}
        steps = 0

        # Minimal XSE opcode length table (opcode -> total byte length including opcode)
        FIXED_LEN = {
            0x00: 1, 0x01: 1, 0x02: 1, 0x03: 1, 0x04: 5, 0x05: 5, 0x06: 6, 0x07: 6,
            0x08: 2, 0x09: 2, 0x0A: 3, 0x0B: 3, 0x0C: 1, 0x0D: 1, 0x0E: 2, 0x0F: 6,
            0x10: 3, 0x11: 6, 0x12: 6, 0x13: 6, 0x14: 6, 0x15: 6, 0x16: 5, 0x17: 5,
            0x18: 5, 0x19: 5, 0x1A: 5, 0x1B: 5, 0x1C: 5, 0x1D: 5, 0x1E: 5, 0x1F: 5,
            0x20: 5, 0x21: 5, 0x22: 5, 0x23: 5, 0x24: 5, 0x25: 3, 0x26: 3, 0x27: 1,
            0x28: 2, 0x29: 3, 0x2A: 3, 0x2B: 3, 0x2C: 1, 0x2D: 1, 0x2E: 1, 0x2F: 3,
            0x30: 1, 0x31: 3, 0x32: 1, 0x33: 3, 0x34: 3, 0x35: 1, 0x36: 1, 0x37: 1,
            0x38: 1, 0x39: 8, 0x3A: 8, 0x3B: 8, 0x3C: 8, 0x3D: 8, 0x3E: 8, 0x3F: 8,
            0x40: 6, 0x41: 6, 0x42: 3, 0x43: 3, 0x44: 5, 0x45: 5, 0x46: 5, 0x47: 5,
            0x48: 5, 0x49: 5, 0x4A: 3, 0x4B: 3, 0x4C: 3, 0x4D: 3, 0x4E: 3, 0x4F: 7,
            0x50: 7, 0x51: 3, 0x52: 3, 0x53: 3, 0x54: 3, 0x55: 1, 0x56: 1, 0x57: 7,
            0x58: 3, 0x59: 3, 0x5A: 1, 0x5B: 3,
            0x5D: 1, 0x5E: 5, 0x5F: 5, 0x60: 3, 0x61: 3, 0x62: 3, 0x63: 7, 0x64: 5,
            0x65: 3, 0x66: 1, 0x67: 5, 0x68: 1, 0x69: 1, 0x6A: 1, 0x6B: 1, 0x6C: 1,
            0x6D: 1, 0x6E: 3, 0x6F: 3, 0x70: 2, 0x71: 1, 0x72: 1, 0x73: 1, 0x74: 1,
            0x75: 1, 0x76: 1, 0x77: 2, 0x78: 2, 0x7A: 3, 0x7B: 1, 0x7C: 1, 0x7D: 3,
            0x7E: 2, 0x7F: 5, 0x80: 5, 0x81: 5, 0x82: 5, 0x83: 5, 0x84: 5, 0x85: 5,
            0x86: 5, 0x87: 5, 0x88: 5, 0x89: 3, 0x8A: 5, 0x8B: 5, 0x8C: 1, 0x8D: 3,
            0x8E: 1, 0x8F: 1, 0x90: 6, 0x91: 6, 0x92: 6, 0x93: 1, 0x94: 1, 0x95: 1,
            0x96: 1, 0x97: 2, 0x98: 3, 0x99: 3, 0x9A: 1, 0x9B: 3, 0x9C: 1, 0x9D: 1,
            0x9E: 1, 0x9F: 1, 0xA0: 5, 0xA1: 5, 0xA2: 9, 0xA3: 1, 0xA4: 1, 0xA5: 1,
            0xA6: 1, 0xA7: 3, 0xA8: 1, 0xA9: 1, 0xAA: 1, 0xAB: 1, 0xAC: 2, 0xAD: 1,
            0xAE: 1, 0xAF: 1, 0xB0: 1, 0xB1: 3, 0xB2: 1, 0xB3: 3, 0xB4: 3, 0xB5: 1,
            0xB6: 6, 0xB7: 1, 0xB8: 1, 0xB9: 3, 0xBA: 1, 0xBB: 2, 0xBC: 1, 0xBD: 1,
            0xBE: 1, 0xBF: 3, 0xC0: 3, 0xC1: 1, 0xC2: 1, 0xC3: 1, 0xC4: 1, 0xC5: 1,
            0xC6: 1, 0xC7: 1, 0xC8: 1, 0xC9: 1, 0xCA: 1, 0xCB: 1, 0xCC: 1, 0xCD: 1,
            0xCE: 1, 0xCF: 1, 0xD0: 1, 0xD1: 1, 0xD2: 1, 0xD3: 1, 0xD4: 1, 0xD5: 1,
            0xD6: 1, 0xD7: 1, 0xD8: 1, 0xD9: 1, 0xDA: 1, 0xDB: 1, 0xDC: 1, 0xDD: 1,
            0xDE: 1, 0xDF: 1, 0xE0: 1, 0xE1: 1, 0xE2: 1,
        }

        while queue and steps < 180:
            off = queue.pop(0)
            if off in visited or off < 0 or off >= size:
                continue
            visited.add(off)
            local_steps = 0
            while off < size and steps < 180 and local_steps < 64:
                op = data[off]
                steps += 1
                local_steps += 1
                result["size"] += 1
                if op in (0x02, 0x03):  # end / return
                    break
                if op in (0x04, 0x05) and off + 5 <= size:  # call / goto
                    dst = struct.unpack_from("<I", data, off + 1)[0]
                    if is_gba_ptr(dst, size):
                        queue.append(dst - 0x08000000)
                    off += 5
                    if op == 0x05:
                        break
                    continue
                if op in (0x06, 0x07) and off + 6 <= size:  # if1 / if2 goto/call
                    dst = struct.unpack_from("<I", data, off + 2)[0]
                    if is_gba_ptr(dst, size):
                        queue.append(dst - 0x08000000)
                    off += 6
                    continue
                if op == 0x0F and off + 6 <= size:  # loadword reg, ptr
                    reg = data[off + 1]
                    ptr = struct.unpack_from("<I", data, off + 2)[0]
                    if reg == 0 and is_gba_ptr(ptr, size):
                        txt = gba_looks_like_text(data, ptr - 0x08000000)
                        if txt:
                            key = (map_id, ptr)
                            if key not in seen_dialogue_ptrs:
                                seen_dialogue_ptrs.add(key)
                                writer.add("dialogue", (
                                    None, ptr, map_id, extract_speaker(txt), txt, f"gba_{context_kind}",
                                ))
                            result["texts"].append(txt[:80])
                    off += 6
                    continue
                if op == 0x67 and off + 5 <= size:  # message ptr
                    ptr = struct.unpack_from("<I", data, off + 1)[0]
                    if is_gba_ptr(ptr, size):
                        txt = gba_looks_like_text(data, ptr - 0x08000000)
                        if txt:
                            key = (map_id, ptr)
                            if key not in seen_dialogue_ptrs:
                                seen_dialogue_ptrs.add(key)
                                writer.add("dialogue", (
                                    None, ptr, map_id, extract_speaker(txt), txt, f"gba_{context_kind}",
                                ))
                            result["texts"].append(txt[:80])
                    off += 5
                    continue
                if op == 0x1A and off + 5 <= size:  # copyvarifnotzero var, val (used by giveitem/finditem!)
                    var_id, val = struct.unpack_from("<HH", data, off + 1)
                    var_state[var_id] = val
                    off += 5
                    continue
                if op == 0x16 and off + 5 <= size:  # setvar var, val
                    var_id, val = struct.unpack_from("<HH", data, off + 1)
                    var_state[var_id] = val
                    off += 5
                    continue
                if op == 0x09 and off + 2 <= size:  # callstd
                    std = data[off + 1]
                    if std in (0x00, 0x01):  # STD_OBTAIN_ITEM / STD_FIND_ITEM
                        iid = var_state.get(0x8000, 0)
                        qty = var_state.get(0x8001, 1)
                        if 0 < iid < 2000 and iid in item_map:
                            nm = item_map[iid]
                            result["items"].append({"item_id": iid, "name": nm, "qty": qty})
                            writer.add("world_items_and_tms", (
                                map_id,
                                "item_ball" if std == 0x01 else f"script_{context_kind}",
                                x, y, z, iid, nm, qty, is_tm_hm_name(nm), flag_id,
                                hex(script_ptr), json.dumps({"std": std}),
                            ))
                    off += 2
                    continue
                if op == 0x44 and off + 5 <= size:  # additem item, qty
                    iid, qty = struct.unpack_from("<HH", data, off + 1)
                    if 0 < iid < 2000 and iid in item_map:
                        nm = item_map[iid]
                        result["items"].append({"item_id": iid, "name": nm, "qty": qty})
                        writer.add("world_items_and_tms", (
                            map_id, f"additem_{context_kind}", x, y, z, iid, nm, qty,
                            is_tm_hm_name(nm), flag_id, hex(script_ptr), None,
                        ))
                    off += 5
                    continue
                if op == 0x29 and off + 3 <= size:  # setflag
                    fl = struct.unpack_from("<H", data, off + 1)[0]
                    result["flags"].append(fl)
                    off += 3
                    continue
                if op == 0x5C and off + 14 <= size:  # trainerbattle
                    btype = data[off + 1]
                    tid = struct.unpack_from("<H", data, off + 2)[0]
                    p_intro = struct.unpack_from("<I", data, off + 6)[0]
                    p_defeat = struct.unpack_from("<I", data, off + 10)[0]
                    intro = gba_looks_like_text(data, p_intro - 0x08000000) if is_gba_ptr(p_intro, size) else None
                    defeat = gba_looks_like_text(data, p_defeat - 0x08000000) if is_gba_ptr(p_defeat, size) else None
                    if 0 < tid < 3000:
                        result["trainers"].append(tid)
                        info = trainer_map_links.setdefault(tid, {})
                        info.setdefault("map_id", map_id)
                        if intro:
                            info.setdefault("intro", intro)
                        if defeat:
                            info.setdefault("defeat", defeat)
                        if intro and (map_id, p_intro) not in seen_dialogue_ptrs:
                            seen_dialogue_ptrs.add((map_id, p_intro))
                            writer.add("dialogue", (None, p_intro, map_id, None, intro, "gba_trainer_intro"))
                        if defeat and (map_id, p_defeat) not in seen_dialogue_ptrs:
                            seen_dialogue_ptrs.add((map_id, p_defeat))
                            writer.add("dialogue", (None, p_defeat, map_id, None, defeat, "gba_trainer_defeat"))
                    # Advance past trainerbattle args
                    if btype in (1, 2, 4, 7, 8) and off + 18 <= size:
                        p_post = struct.unpack_from("<I", data, off + 14)[0]
                        if is_gba_ptr(p_post, size):
                            if btype in (1, 2):
                                queue.append(p_post - 0x08000000)
                            else:
                                post_txt = gba_looks_like_text(data, p_post - 0x08000000)
                                if post_txt and 0 < tid < 3000:
                                    trainer_map_links.setdefault(tid, {}).setdefault("post", post_txt)
                        off += 18 if btype != 4 else 22
                    elif btype == 3:
                        off += 10
                    else:
                        off += 14
                    continue
                if op == 0x86 and off + 5 <= size:  # pokemart ptr
                    mptr = struct.unpack_from("<I", data, off + 1)[0]
                    if is_gba_ptr(mptr, size) and (map_id, mptr) not in seen_shop_ptrs:
                        seen_shop_ptrs.add((map_id, mptr))
                        mo = mptr - 0x08000000
                        for k in range(60):
                            if mo + k * 2 + 2 > size:
                                break
                            iid = struct.unpack_from("<H", data, mo + k * 2)[0]
                            if iid == 0:
                                break
                            if iid in item_map:
                                result["shops"].append(iid)
                                writer.add("shops_and_marts", (
                                    map_id, hex(mptr), iid, item_map[iid], item_price_map.get(iid, 0),
                                ))
                    off += 5
                    continue
                if op == 0x79 and off + 8 <= size:  # givemon species, lv, item
                    sp = struct.unpack_from("<H", data, off + 1)[0]
                    lv = data[off + 3]
                    it = struct.unpack_from("<H", data, off + 4)[0]
                    if sp in species_map and 1 <= lv <= 100:
                        result["gifts"].append({"kind": "gift", "species": species_map[sp], "level": lv})
                        writer.add("gifts_trades_statics", (
                            map_id, "gift", x, y, z, sp, species_map[sp], lv,
                            item_map.get(it) if it else None, hex(script_ptr), f"gba_givemon_{context_kind}",
                        ))
                    off += 15  # pokeemerald-expansion givemon can be 14-15 bytes; break safely
                    break
                if op == 0x7A and off + 3 <= size:  # giveegg species
                    sp = struct.unpack_from("<H", data, off + 1)[0]
                    if sp in species_map:
                        writer.add("gifts_trades_statics", (
                            map_id, "egg", x, y, z, sp, species_map[sp], 1, None,
                            hex(script_ptr), f"gba_giveegg_{context_kind}",
                        ))
                    off += 3
                    continue
                if op == 0xB6 and off + 6 <= size:  # setwildbattle species, lv, item
                    sp = struct.unpack_from("<H", data, off + 1)[0]
                    lv = data[off + 3]
                    it = struct.unpack_from("<H", data, off + 4)[0]
                    if sp in species_map and 1 <= lv <= 100:
                        writer.add("gifts_trades_statics", (
                            map_id, "static", x, y, z, sp, species_map[sp], lv,
                            item_map.get(it) if it else None, hex(script_ptr), f"gba_static_{context_kind}",
                        ))
                    off += 6
                    continue
                step = FIXED_LEN.get(op)
                if step is None:
                    break
                off += step
        return result

    total_maps = 0
    if gmg_off >= 0:
        g_ptrs = [struct.unpack_from("<I", data, gmg_off + g * 4)[0] - 0x08000000 for g in range(ngroups)]
        all_bounds = sorted(set(g_ptrs + [gmg_off]))
        for g, gp in enumerate(g_ptrs):
            hi = size
            for b in all_bounds:
                if b > gp:
                    hi = min(hi, b)
                    break
            max_n = min((hi - gp) // 4, 140)
            for m in range(max_n):
                mp = struct.unpack_from("<I", data, gp + m * 4)[0]
                if not is_gba_ptr(mp, size) or (mp & 3):
                    break
                mh_off = mp - 0x08000000
                if not valid_map_header(mh_off):
                    break
                ml, ev, ms, conn, mus, mlid, sec, cave, weath, mtype = struct.unpack_from("<IIIIHHBBBB", data, mh_off)
                w, h = struct.unpack_from("<II", data, ml - 0x08000000)
                map_id = f"{g}_{m}"
                mname = sec_names.get(sec, f"Map {g}:{m}")
                map_names_by_id[map_id] = mname
                total_maps += 1
                writer.add("maps", (
                    map_id, g, m, sec, mname, classify_region(mname), w, h,
                    mus, str(weath), ms, None, ev, None,
                    json.dumps({"layout_id": mlid, "cave": cave, "map_type": mtype, "header_ptr": hex(mp)}),
                ))
                no, nw, nc, nb, po, pw, pc, pb = struct.unpack_from("<BBBBIIII", data, ev - 0x08000000)
                # Object Events (NPCs, 24 bytes each)
                if no > 0 and is_gba_ptr(po, size):
                    oo = po - 0x08000000
                    for i in range(no):
                        if oo + (i + 1) * 24 > size:
                            break
                        # pokeemerald-expansion ObjectEventTemplate (24B):
                        # 0: localId(u8), 1: graphicsId(u16/u8), 4: x(s16), 6: y(s16), 8: elev(u8), 9: movType(u8),
                        # 10: range(u8), 11: pad, 12: trainerType(u16), 14: trainerRange(u16), 16: script(u32), 20: flagId(u16)
                        local_id = data[oo + i * 24]
                        gfx_id = struct.unpack_from("<H", data, oo + i * 24 + 1)[0]
                        ox, oy = struct.unpack_from("<hh", data, oo + i * 24 + 4)
                        elev, mov, rng = struct.unpack_from("<BBB", data, oo + i * 24 + 8)
                        tr_type, sight, sptr, flg = struct.unpack_from("<HHIH", data, oo + i * 24 + 12)
                        sres = walk_gba_script(sptr, map_id, ox, oy, elev, flg, "npc") if is_gba_ptr(sptr, size) else None
                        tid = sres["trainers"][0] if sres and sres["trainers"] else None
                        is_tr = 1 if (tr_type > 0 or tid is not None) else 0
                        lbl = None
                        if sres and sres["items"]:
                            lbl = f"Item: {sres['items'][0]['name']}"
                        elif tid is not None:
                            lbl = f"Trainer #{tid}"
                        writer.add("npcs", (
                            map_id, i, local_id, gfx_id, ox, oy, elev, None, mov, sight, flg,
                            hex(sptr) if sptr else None, is_tr, tid, lbl,
                            json.dumps({"trainer_type": tr_type, "range": rng}),
                        ))
                        if sres and (sres["trainers"] or sres["items"] or sres["flags"] or sres["texts"]):
                            writer.add("scripts", (
                                None, hex(sptr), map_id, sres["size"],
                                json.dumps(sres["trainers"]), json.dumps(sres["items"]),
                                json.dumps(sres["flags"]), json.dumps(sres["texts"][:5]), "gba_npc_script",
                            ))
                # Warp Events (8 bytes each)
                if nw > 0 and is_gba_ptr(pw, size):
                    wo = pw - 0x08000000
                    for i in range(nw):
                        if wo + (i + 1) * 8 > size:
                            break
                        wx, wy, wz, dwarp, dnum, dgrp = struct.unpack_from("<hhBBBB", data, wo + i * 8)
                        writer.add("warps", (
                            map_id, i, wx, wy, wz, f"{dgrp}_{dnum}", dwarp, None, None, None, None,
                        ))
                # Coord Events / Triggers (16 bytes each)
                if nc > 0 and is_gba_ptr(pc, size):
                    co = pc - 0x08000000
                    for i in range(nc):
                        if co + (i + 1) * 16 > size:
                            break
                        cx, cy, cz, _, var_id, var_val, _, sptr = struct.unpack_from("<hhBBHHHI", data, co + i * 16)
                        sres = walk_gba_script(sptr, map_id, cx, cy, cz, None, "trigger") if is_gba_ptr(sptr, size) else None
                        writer.add("triggers", (
                            map_id, i, cx, cy, cz, 1, 1, var_id, var_val, hex(sptr) if sptr else None, None,
                        ))
                        if sres and (sres["trainers"] or sres["items"] or sres["flags"] or sres["texts"]):
                            writer.add("scripts", (
                                None, hex(sptr), map_id, sres["size"],
                                json.dumps(sres["trainers"]), json.dumps(sres["items"]),
                                json.dumps(sres["flags"]), json.dumps(sres["texts"][:5]), "gba_trigger_script",
                            ))
                # BG Events & Hidden Items (12 bytes each)
                if nb > 0 and is_gba_ptr(pb, size):
                    bo = pb - 0x08000000
                    for i in range(nb):
                        if bo + (i + 1) * 12 > size:
                            break
                        bx, by, bz, kind, _pad, raw_u32 = struct.unpack_from("<HHBBHI", data, bo + i * 12)
                        if kind == 7:  # BG_EVENT_HIDDEN_ITEM (pokeemerald-expansion bitfield: item:11, flag:13, qty:7)
                            hi_item = raw_u32 & 0x7FF
                            hi_flag = (raw_u32 >> 11) & 0x1FFF
                            hi_qty = max(1, (raw_u32 >> 24) & 0x7F)
                            if hi_qty > 50:
                                hi_qty = 1
                            inm = item_map.get(hi_item, f"Item#{hi_item}")
                            writer.add("bg_events_and_hidden_items", (
                                map_id, i, "hidden_item", bx, by, bz, hi_item, inm, hi_qty,
                                hi_flag, None, None, json.dumps({"raw_u32": hex(raw_u32)}),
                            ))
                            writer.add("world_items_and_tms", (
                                map_id, "hidden_item", bx, by, bz, hi_item, inm, hi_qty,
                                is_tm_hm_name(inm), hi_flag, None, json.dumps({"raw_u32": hex(raw_u32)}),
                            ))
                        else:
                            txt_prev = None
                            if is_gba_ptr(raw_u32, size):
                                sres = walk_gba_script(raw_u32, map_id, bx, by, bz, None, "bg")
                                if sres["texts"]:
                                    txt_prev = sres["texts"][0]
                            writer.add("bg_events_and_hidden_items", (
                                map_id, i, f"bg_kind_{kind}", bx, by, bz, None, None, None,
                                None, hex(raw_u32) if is_gba_ptr(raw_u32, size) else str(raw_u32),
                                txt_prev, None,
                            ))
    meta["maps_count"] = total_maps

    # 6. Trainers (gTrainers, 52-byte pokeemerald-expansion struct)
    tr_start = tr_name_off = -1
    for probe in ("Falkner", "FALKNER", "Brock", "BROCK", "Joey", "JOEY"):
        b = encode_g3(probe) + b"\xFF"
        idx = 0
        while True:
            p = data.find(b, idx)
            if p == -1:
                break
            s_prev = decode_g3(data, p - 52, 12)
            s_next = decode_g3(data, p + 52, 12)
            if 2 <= len(s_prev) <= 12 and 2 <= len(s_next) <= 12:
                # Find party_ptr offset (-23 or -24 before name)
                for noff in (23, 24):
                    base_try = p - noff
                    if base_try >= 0 and (base_try & 3) == 0:
                        pp = struct.unpack_from("<I", data, base_try)[0]
                        if is_gba_ptr(pp, size):
                            tr_name_off = noff
                            # Walk backwards to trainer 0
                            cur = base_try
                            while cur >= 52:
                                p_prev = struct.unpack_from("<I", data, cur - 52)[0]
                                if p_prev != 0 and not is_gba_ptr(p_prev, size):
                                    break
                                cur -= 52
                            tr_start = cur
                            break
                if tr_start >= 0:
                    break
            idx = p + 1
        if tr_start >= 0:
            break

    # Detect TrainerMon stride (36 vs 40 bytes) and extract all trainers cleanly
    tr_mon_stride = 40 if slug == "soulgold" else 36
    tr_count = 0
    if tr_start >= 0:
        # First pass: collect all valid trainers and sorted party pointers (for ROMs like Journey
        # where partySize is omitted/zeroed in Trainer struct and party arrays are packed back-to-back!)
        raw_trainers: list[tuple[int, int, str, list[int], int, int, int, int]] = []
        party_ptrs: set[int] = set()
        for tid in range(1, 2600):
            o = tr_start + tid * 52
            if o + 52 > size:
                break
            p_ptr = struct.unpack_from("<I", data, o)[0]
            if p_ptr != 0 and not is_gba_ptr(p_ptr, size):
                break
            if not is_gba_ptr(p_ptr, size):
                continue
            nm = decode_g3(data, o + tr_name_off, 12)
            items_ids = list(struct.unpack_from("<4H", data, o + 4))
            tcls = data[o + 20]
            is_dbl = 1 if (data[o + 21] & 1) else 0
            if tr_name_off == 24:
                ai_flags = struct.unpack_from("<I", data, o + 44)[0]
                party_sz = 0  # derived via sorted party pointers below
            else:
                ai_flags = struct.unpack_from("<I", data, o + 12)[0]
                party_sz = data[o + 35]
                if party_sz == 0 or party_sz > 6:
                    party_sz = data[o + 36]
                if party_sz > 6:
                    party_sz = 0
            party_ptrs.add(p_ptr)
            raw_trainers.append((tid, p_ptr, nm, items_ids, tcls, is_dbl, ai_flags, party_sz))

        sorted_p = sorted(party_ptrs)
        next_p_map = {sorted_p[i]: sorted_p[i + 1] for i in range(len(sorted_p) - 1)}

        for tid, p_ptr, nm, items_ids, tcls, is_dbl, ai_flags, party_sz in raw_trainers:
            if party_sz == 0:
                nxt = next_p_map.get(p_ptr)
                if nxt and 0 < (nxt - p_ptr) <= 6 * tr_mon_stride and (nxt - p_ptr) % tr_mon_stride == 0:
                    party_sz = (nxt - p_ptr) // tr_mon_stride
                else:
                    # Validate up to 6 consecutive TrainerMons
                    poff = p_ptr - 0x08000000
                    party_sz = 0
                    for s_try in range(6):
                        mo = poff + s_try * tr_mon_stride
                        if mo + tr_mon_stride > size:
                            break
                        sp_id = struct.unpack_from("<H", data, mo + 20)[0]
                        lv = data[mo + (28 if tr_mon_stride == 40 else 26)]
                        if sp_id in species_map and 1 <= lv <= 100:
                            party_sz += 1
                        else:
                            break
            if party_sz == 0:
                continue
            tr_count += 1
            link = trainer_map_links.get(tid, {})
            mid_link = link.get("map_id")
            loc_nm = map_names_by_id.get(mid_link) if mid_link else None
            item_nms = [item_map.get(x, f"Item#{x}") for x in items_ids if x > 0]
            writer.add("trainers", (
                tid, nm, f"Class#{tcls}", mid_link, loc_nm, is_dbl, ai_flags,
                json.dumps(item_nms), None, link.get("intro"), link.get("defeat"), link.get("post"),
            ))
            poff = p_ptr - 0x08000000
            for slot in range(party_sz):
                mo = poff + slot * tr_mon_stride
                if mo + tr_mon_stride > size:
                    break
                mvs = [move_map[m] for m in struct.unpack_from("<4H", data, mo + 12) if m > 0 and m in move_map]
                sp_id = struct.unpack_from("<H", data, mo + 20)[0]
                held_id = struct.unpack_from("<H", data, mo + 22)[0]
                lv = data[mo + (28 if tr_mon_stride == 40 else 26)]
                ev_ptr = struct.unpack_from("<I", data, mo + 4)[0]
                evs = list(data[ev_ptr - 0x08000000 : ev_ptr - 0x08000000 + 6]) if is_gba_ptr(ev_ptr, size) else None
                iv_packed = struct.unpack_from("<I", data, mo + 8)[0]
                if sp_id not in species_map or not (1 <= lv <= 100):
                    continue
                writer.add("trainer_pokemon", (
                    tid, slot, sp_id, species_map[sp_id], lv,
                    item_map.get(held_id) if held_id > 0 else None,
                    None, None, hex(iv_packed) if iv_packed else None,
                    json.dumps(evs) if evs else None, json.dumps(mvs),
                ))
    meta["trainers_count"] = tr_count

    # 7. Wild Encounters (gWildMonHeaders — 84B or 100B stride across all tables)
    # Find WildPokemonInfo arrays and their referencing WildPokemonHeaders tables!
    wild_stride = 100 if slug == "journey" else 84
    nptrs = (wild_stride - 4) // 4
    nmethods = 6 if wild_stride == 100 else 5
    method_names_5 = ["land", "water", "rock_smash_or_headbutt", "fishing", "hidden"]
    method_names_6 = ["land", "water", "rock_smash", "fishing", "hidden", "headbutt"]
    slot_lens = {"land": 12, "water": 5, "rock_smash": 5, "rock_smash_or_headbutt": 5, "fishing": 10, "hidden": 3, "headbutt": 5}
    times_4 = ["Morning", "Day", "Evening", "Night"]

    # Locate all wild header tables ending in 0xFF 0xFF 0x00 0x00 with >= 4 headers
    enc_rows = 0
    seen_wild_tables: set[int] = set()
    pos = 0x200000
    while True:
        sp = data.find(b"\xFF\xFF\x00\x00", pos)
        if sp == -1:
            break
        if (sp & 3) == 0 and sp >= wild_stride * 4:
            cur = sp - wild_stride
            cnt = 0
            non_null = 0
            while cur >= 0x200000 and cnt < 800:
                mg, mn, pad = struct.unpack_from("<BBH", data, cur)
                if mg >= 120 or pad != 0:
                    break
                ps = struct.unpack_from(f"<{nptrs}I", data, cur + 4)
                if not all(p == 0 or (is_gba_ptr(p, size) and (p & 3) == 0) for p in ps):
                    break
                if any(p != 0 for p in ps):
                    non_null += 1
                cnt += 1
                cur -= wild_stride
            start = cur + wild_stride
            if cnt >= 4 and non_null >= 3 and start not in seen_wild_tables:
                # Verify at least one pointer actually points to valid WildPokemonInfo!
                verified = False
                for k in range(min(cnt, 20)):
                    ps = struct.unpack_from(f"<{nptrs}I", data, start + k * wild_stride + 4)
                    for p in ps:
                        if p:
                            r, arr = struct.unpack_from("<II", data, p - 0x08000000)
                            if 1 <= r <= 100 and is_gba_ptr(arr, size):
                                ao = arr - 0x08000000
                                mnl, mxl, spid = struct.unpack_from("<BBH", data, ao)
                                if 1 <= mnl <= mxl <= 100 and spid in species_map:
                                    verified = True
                                    break
                    if verified:
                        break
                if verified:
                    seen_wild_tables.add(start)
                    for k in range(cnt):
                        o = start + k * wild_stride
                        mg, mn, _ = struct.unpack_from("<BBH", data, o)
                        mid_str = f"{mg}_{mn}"
                        ps = struct.unpack_from(f"<{nptrs}I", data, o + 4)
                        for idx_p, p in enumerate(ps):
                            if not p:
                                continue
                            tod = times_4[idx_p // nmethods] if (idx_p // nmethods) < 4 else f"Slot{idx_p // nmethods}"
                            meth = (method_names_6 if nmethods == 6 else method_names_5)[idx_p % nmethods]
                            rate, arr = struct.unpack_from("<II", data, p - 0x08000000)
                            if not is_gba_ptr(arr, size):
                                continue
                            ao = arr - 0x08000000
                            nslots = slot_lens.get(meth, 5)
                            for s_i in range(nslots):
                                if ao + s_i * 4 + 4 > size:
                                    break
                                mnl, mxl, spid = struct.unpack_from("<BBH", data, ao + s_i * 4)
                                if spid not in species_map or not (1 <= mnl <= mxl <= 100):
                                    break
                                writer.add("encounters", (
                                    mid_str, k, meth, s_i, spid, species_map[spid], mnl, mxl, float(rate), tod,
                                ))
                                enc_rows += 1
        pos = sp + 4
    meta["encounters_count"] = enc_rows
    return meta


# =============================================================================
# Gen 4 (NDS HeartGold / SoulSilver / hg-engine) Extractor
# =============================================================================

GEN4_CHARMAP: dict[int, str] = {
    0x0001: " ", 0x01DE: " ", 0x01E0: " ", 0x01E1: "Poké",
    0xE000: "\n", 0x25BC: "\n", 0x25BD: "\n",
    0x0188: "é", 0x0187: "é", 0x0168: "É", 0x01A8: "₽",
    0x01AB: "!", 0x01AC: "?", 0x01AD: ",", 0x01AE: ".", 0x01AF: "…", 0x01B0: "·",
    0x01B1: "/", 0x01B2: "‘", 0x01B3: "’", 0x01B4: "“", 0x01B5: "”",
    0x01B6: "„", 0x01B7: "«", 0x01B8: "»", 0x01B9: "(", 0x01BA: ")",
    0x01BB: "♂", 0x01BC: "♀", 0x01BD: "+", 0x01BE: "-", 0x01BF: "*",
    0x01C0: "#", 0x01C1: "=", 0x01C2: "&", 0x01C3: "~", 0x01C4: ":",
    0x01C5: ";", 0x01C6: "♠", 0x01C7: "♣", 0x01C8: "♥", 0x01C9: "♦",
    0x01CA: "★", 0x01CB: "◎", 0x01CC: "○", 0x01CD: "□", 0x01CE: "△",
    0x01CF: "◇", 0x01D0: "@", 0x01D1: "'", 0x01D2: '"', 0x01D3: "%",
    0x01D4: "☀", 0x01D5: "é", 0x01D6: "☂", 0x01D7: "☃", 0x01E2: "$",
    0x01E3: "↑", 0x01E4: "↓", 0x01E5: "←", 0x01E6: "→",
    0x01F0: "PK", 0x01F1: "MN",
}
for _i, _ch in enumerate("0123456789"):
    GEN4_CHARMAP[0x0121 + _i] = _ch
for _i, _ch in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    GEN4_CHARMAP[0x012B + _i] = _ch
for _i, _ch in enumerate("abcdefghijklmnopqrstuvwxyz"):
    GEN4_CHARMAP[0x0145 + _i] = _ch


def decode_gen4_bank(data: bytes) -> list[str]:
    if len(data) < 4:
        return []
    count, seed = struct.unpack_from("<HH", data, 0)
    if count > 8000 or 4 + count * 8 > len(data):
        return []
    out: list[str] = []
    ekey = (seed * 0x2FD) & 0xFFFF
    for i in range(count):
        k = (ekey * (i + 1)) & 0xFFFF
        k32 = k | (k << 16)
        raw_off, raw_len = struct.unpack_from("<II", data, 4 + i * 8)
        off = raw_off ^ k32
        slen = raw_len ^ k32
        if off + slen * 2 > len(data) or slen > 4096:
            out.append("")
            continue
        skey = ((i + 1) * 0x91BD3) & 0xFFFF
        raw = [0] * slen
        for j in range(slen):
            raw[j] = struct.unpack_from("<H", data, off + j * 2)[0] ^ skey
            skey = (skey + 0x493D) & 0xFFFF
        chars: list[str] = []
        j = 0
        while j < slen:
            v = raw[j]
            j += 1
            if v == 0xFFFF:
                break
            if v == 0xF100:
                # 15-bit words containing 9-bit packed characters
                bb = 0
                bits = 0
                for w in raw[j:]:
                    bb |= (w & 0x7FFF) << bits
                    bits += 15
                    while bits >= 9:
                        c = bb & 0x1FF
                        bb >>= 9
                        bits -= 9
                        if c == 0x1FF:
                            break
                        chars.append(GEN4_CHARMAP.get(c, ""))
                break
            if v == 0xFFFE:
                if j + 1 < slen:
                    tag = raw[j]
                    pc = raw[j + 1]
                    j += 2 + pc
                    chars.append(f"{{VAR:{tag:04X}}}")
                continue
            ch = GEN4_CHARMAP.get(v)
            if ch is not None:
                chars.append(ch)
        out.append("".join(chars).strip())
    return out


def parse_nds_scr_offsets(blob: bytes) -> list[int]:
    offs: list[int] = []
    pos = 0
    while pos + 4 <= len(blob):
        v = struct.unpack_from("<I", blob, pos)[0]
        if (v & 0xFFFF) == 0xFD13:
            break
        dst = pos + 4 + v
        if dst > len(blob):
            break
        offs.append(dst)
        pos += 4
    return offs


def ingest_gen4_rom(slug: str, rom_path: Path, writer: SourceWriter) -> dict[str, Any]:
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    try:
        arm9 = ndspy.codeCompression.decompress(rom.arm9)
    except Exception:
        arm9 = bytes(rom.arm9)

    msg_narc = ndspy.narc.NARC(rom.getFileByName("a/0/2/7"))
    evt_narc = ndspy.narc.NARC(rom.getFileByName("a/0/3/2"))
    trd_narc = ndspy.narc.NARC(rom.getFileByName("a/0/5/5"))
    trp_narc = ndspy.narc.NARC(rom.getFileByName("a/0/5/6"))
    enc_narc = ndspy.narc.NARC(rom.getFileByName("a/0/3/7"))
    pers_narc = ndspy.narc.NARC(rom.getFileByName("a/0/0/2"))
    mv_narc = ndspy.narc.NARC(rom.getFileByName("a/0/1/1"))
    it_narc = ndspy.narc.NARC(rom.getFileByName("a/0/1/7"))
    scr_narc = ndspy.narc.NARC(rom.getFileByName("a/0/1/2"))

    # Decode all text banks once (fast & reused for lookups + dialogue table!)
    all_banks: list[list[str]] = [decode_gen4_bank(bytes(f)) for f in msg_narc.files]

    # Locate system text banks dynamically (case-insensitive; keep FIRST match so full species/move/ability tables win over later Pokédex subsets!)
    banks: dict[str, int] = {}
    for bid, entries in enumerate(all_banks):
        if len(entries) < 15:
            continue
        e0 = entries[0].lower()
        e1 = entries[1].lower()
        e2 = entries[2].lower()
        e3 = entries[3].lower() if len(entries) > 3 else ""
        if "items" not in banks and len(entries) >= 400 and e1 == "master ball" and e2 == "ultra ball":
            banks["items"] = bid
            banks["item_desc"] = bid - 1
        elif "species" not in banks and len(entries) >= 400 and e1 == "bulbasaur" and e2 == "ivysaur":
            banks["species"] = bid
        elif "moves" not in banks and len(entries) >= 400 and e1 == "pound" and e2 == "karate chop":
            banks["moves"] = bid
        elif "places" not in banks and len(entries) >= 200 and len(entries) <= 400:
            lows = {x.lower() for x in entries}
            if "new bark town" in lows and "violet city" in lows and "cherrygrove city" in lows and "goldenrod city" in lows:
                banks["places"] = bid
        elif "tr_classes" not in banks and len(entries) >= 100 and e2 == "youngster" and e3 == "lass":
            banks["tr_classes"] = bid
            banks["tr_names"] = bid - 1
            banks["tr_text"] = bid - 2
        elif "abilities" not in banks and len(entries) >= 100 and e1 == "stench" and e2 == "drizzle":
            banks["abilities"] = bid
        elif "types" not in banks and 16 <= len(entries) <= 22 and e0 == "normal" and e1 == "fighting":
            banks["types"] = bid

    item_names = all_banks[banks["items"]] if "items" in banks else []
    item_descs = all_banks[banks["item_desc"]] if "item_desc" in banks else []
    species_names = all_banks[banks["species"]] if "species" in banks else []
    move_names = all_banks[banks["moves"]] if "moves" in banks else []
    place_names = all_banks[banks["places"]] if "places" in banks else []
    tr_classes = all_banks[banks["tr_classes"]] if "tr_classes" in banks else []
    tr_names = all_banks[banks["tr_names"]] if "tr_names" in banks else []
    abilities = all_banks[banks["abilities"]] if "abilities" in banks else []
    type_names = all_banks[banks["types"]] if "types" in banks else GEN4_TYPES

    # 1. Species (a/0/0/2)
    for sid in range(1, min(len(pers_narc.files), len(species_names))):
        nm = species_names[sid]
        if not nm or nm.startswith("---"):
            continue
        b = pers_narc.files[sid]
        if len(b) < 8:
            continue
        hp, atk, df, spd, spa, spd2, t1, t2 = struct.unpack_from("<8B", b, 0)
        if hp + atk + df == 0:
            continue
        tn1 = type_names[t1] if t1 < len(type_names) else str(t1)
        tn2 = (type_names[t2] if t2 < len(type_names) else str(t2)) if t2 != t1 else None
        writer.add("species", (
            sid, nm, tn1, tn2, hp + atk + df + spd + spa + spd2,
            json.dumps({"hp": hp, "atk": atk, "def": df, "spe": spd, "spa": spa, "spd": spd2}),
        ))

    # 2. Moves (a/0/1/1)
    cat_map = {0: "Physical", 1: "Special", 2: "Status"}
    for mid in range(1, min(len(mv_narc.files), len(move_names))):
        nm = move_names[mid]
        if not nm or nm.startswith("---"):
            continue
        b = mv_narc.files[mid]
        if len(b) < 8:
            continue
        # Gen 4 move struct (16B): 0..1=effect, 2=split/cat, 3=power, 4=type, 5=acc, 6=pp
        cat = cat_map.get(b[2], str(b[2]))
        power = b[3]
        mtype = type_names[b[4]] if b[4] < len(type_names) else str(b[4])
        acc = b[5]
        pp = b[6]
        writer.add("moves", (mid, nm, mtype, cat, power, acc, pp))

    # 3. Items (a/0/1/7)
    pockets = {0: "Items", 1: "Medicine", 2: "Poké Balls", 3: "TMs & HMs", 4: "Berries", 5: "Mail", 6: "Battle Items", 7: "Key Items"}
    for iid in range(1, min(len(it_narc.files), len(item_names))):
        nm = item_names[iid]
        if not nm or nm in ("None", "???"):
            continue
        b = it_narc.files[iid]
        price = struct.unpack_from("<H", b, 0)[0] if len(b) >= 2 else 0
        pkt_idx = (b[10] & 0x0F) if len(b) > 10 else 0
        desc = item_descs[iid] if iid < len(item_descs) else ""
        tm_mv = desc.split("\n")[0][:60] if is_tm_hm_name(nm) and desc else None
        writer.add("items", (iid, nm, pockets.get(pkt_idx, str(pkt_idx)), price, tm_mv, desc))

    # 4. MapHeaders (a/0/5/0 dynamic headers if >=500 files, else ARM9 table of 540 entries!)
    raw_headers: list[tuple[int, bytes]] = []
    try:
        dyn_narc = ndspy.narc.NARC(rom.getFileByName("a/0/5/0"))
        if len(dyn_narc.files) >= 500 and len(dyn_narc.files[0]) == 24:
            raw_headers = [(i, bytes(f)) for i, f in enumerate(dyn_narc.files)]
    except Exception:
        pass
    if not raw_headers:
        sig = struct.pack("<HHHHHHH", 0, 139, 399, 3, 1000, 1000, 0)
        mh = arm9.find(sig)
        if mh != -1:
            mh -= 4
            for i in range(540):
                o = mh + i * 24
                if o + 24 <= len(arm9):
                    raw_headers.append((i, arm9[o : o + 24]))

    # Hidden items table in ARM9 (struct { u16 item; u8 qty; u8 range; u16 dummy=0; u16 index; })
    hidden_table: dict[int, tuple[int, int]] = {}
    anchor = struct.pack("<HBBHH", 86, 1, 0, 0, 125) + struct.pack("<HBBHH", 87, 1, 0, 0, 126)
    ha = arm9.find(anchor)
    if ha != -1:
        # Walk backwards and forwards by 8 bytes
        cur = ha
        while cur >= 8:
            it, q, r, d0, idx = struct.unpack_from("<HBBHH", arm9, cur - 8)
            if not (0 < it < len(item_names) and 1 <= q <= 20 and r <= 3 and d0 == 0 and idx < 400):
                break
            cur -= 8
        while cur + 8 <= len(arm9):
            it, q, r, d0, idx = struct.unpack_from("<HBBHH", arm9, cur)
            if not (0 < it < len(item_names) and 1 <= q <= 20 and r <= 3 and d0 == 0 and idx < 400):
                break
            hidden_table[8000 + idx] = (it, q)
            cur += 8

    # Item ball table from script bank 141 (scripts 7000..7255)
    item_balls: dict[int, tuple[int, int]] = {}
    if len(scr_narc.files) > 141:
        b141 = bytes(scr_narc.files[141])
        offs = parse_nds_scr_offsets(b141)
        for idx, st in enumerate(offs):
            if st + 12 <= len(b141) and b141[st : st + 4] == b"\x29\x00\x08\x80":
                it_id = struct.unpack_from("<H", b141, st + 4)[0]
                qty = struct.unpack_from("<H", b141, st + 10)[0]
                if 0 < it_id < len(item_names) and 1 <= qty <= 99:
                    item_balls[7000 + idx] = (it_id, qty)

    # Index maps & reverse lookups for msg_bank -> map_id, evt_id -> map_id, enc_id -> map_id, scr_id -> map_id
    msg_to_map: dict[int, str] = {}
    scr_to_map: dict[int, str] = {}
    enc_to_maps: dict[int, list[str]] = defaultdict(list)
    map_names_by_id: dict[str, str] = {}
    evt_to_maps: dict[int, list[str]] = defaultdict(list)

    for map_idx, hb in raw_headers:
        enc_id, area_id, bitf, mat_id, scr_id, lscr_id, msg_id, dmus, nmus, evt_id, loc_id, b11, b12 = struct.unpack_from("<BBHHHHHHHHBBH", hb, 0)
        mid = str(map_idx)
        mname = place_names[loc_id] if loc_id < len(place_names) else f"Map#{map_idx}"
        map_names_by_id[mid] = mname
        writer.add("maps", (
            mid, mat_id, map_idx, map_idx, mname, classify_region(mname), None, None,
            dmus, str(b11 & 0x0F), scr_id, msg_id, evt_id, None if enc_id == 255 else enc_id,
            json.dumps({"area_id": area_id, "level_script": lscr_id, "night_music": nmus, "loc_id": loc_id}),
        ))
        if msg_id not in msg_to_map and msg_id != 3:
            msg_to_map[msg_id] = mid
        if scr_id not in scr_to_map and scr_id != 139:
            scr_to_map[scr_id] = mid
        if enc_id != 255:
            enc_to_maps[enc_id].append(mid)
        evt_to_maps[evt_id].append(mid)

    # 5. Events (a/0/3/2): BG + hidden items, NPCs + item balls + trainers, Warps, Triggers
    trainer_map_links: dict[int, str] = {}
    for evt_id, eb in enumerate(evt_narc.files):
        eb = bytes(eb)
        if len(eb) < 16:
            continue
        maps_for_evt = evt_to_maps.get(evt_id, [f"evt_{evt_id}"])
        mid = maps_for_evt[0]
        p = 0
        nbg = struct.unpack_from("<I", eb, p)[0]
        p += 4
        if p + nbg * 20 > len(eb):
            continue
        for i in range(nbg):
            scr_num, typ, x, y, z, dir_ = struct.unpack_from("<HHIIHH", eb, p)
            p += 20
            if typ == 2:  # Hidden item!
                hi = hidden_table.get(scr_num)
                iid, qty = hi if hi else (None, None)
                inm = item_names[iid] if iid and iid < len(item_names) else None
                writer.add("bg_events_and_hidden_items", (
                    mid, i, "hidden_item", x, y, z, iid, inm, qty, scr_num - 8000 if scr_num >= 8000 else None,
                    str(scr_num), None, json.dumps({"dir": dir_, "evt_id": evt_id}),
                ))
                if iid and inm:
                    writer.add("world_items_and_tms", (
                        mid, "hidden_item", x, y, z, iid, inm, qty, is_tm_hm_name(inm),
                        scr_num - 8000 if scr_num >= 8000 else None, str(scr_num), None,
                    ))
            else:
                writer.add("bg_events_and_hidden_items", (
                    mid, i, f"bg_type_{typ}", x, y, z, None, None, None, None, str(scr_num), None,
                    json.dumps({"dir": dir_, "evt_id": evt_id}),
                ))
        if p + 4 > len(eb):
            continue
        nnpc = struct.unpack_from("<I", eb, p)[0]
        p += 4
        if p + nnpc * 32 > len(eb):
            continue
        for i in range(nnpc):
            obj_id, spr, mov, ev_type, flg, scr_num, facing, sight, u1, u2, xr, yr, x, y, z = struct.unpack_from("<14HI", eb, p)
            p += 32
            tid = None
            is_tr = 0
            lbl = None
            if 3000 <= scr_num < 5000:
                tid = scr_num - 3000
                is_tr = 1
                trainer_map_links.setdefault(tid, mid)
                lbl = f"Trainer #{tid}"
            elif 5000 <= scr_num < 7000:
                tid = scr_num - 5000
                is_tr = 1
                trainer_map_links.setdefault(tid, mid)
                lbl = f"Trainer #{tid} (Double)"
            elif scr_num in item_balls:
                iid, qty = item_balls[scr_num]
                inm = item_names[iid] if iid < len(item_names) else f"Item#{iid}"
                lbl = f"Item Ball: {inm}"
                writer.add("world_items_and_tms", (
                    mid, "item_ball", x, y, z, iid, inm, qty, is_tm_hm_name(inm), flg, str(scr_num),
                    json.dumps({"obj_id": obj_id, "evt_id": evt_id}),
                ))
            writer.add("npcs", (
                mid, i, obj_id, spr, x, y, z, facing, mov, sight, flg, str(scr_num), is_tr, tid, lbl,
                json.dumps({"event_type": ev_type, "x_range": xr, "y_range": yr, "evt_id": evt_id}),
            ))
        if p + 4 > len(eb):
            continue
        nwarp = struct.unpack_from("<I", eb, p)[0]
        p += 4
        if p + nwarp * 12 > len(eb):
            continue
        for i in range(nwarp):
            x, y, dest_hdr, dest_warp, z = struct.unpack_from("<HHHHI", eb, p)
            p += 12
            writer.add("warps", (mid, i, x, y, z, str(dest_hdr), dest_warp, None, None, None, None))
        if p + 4 > len(eb):
            continue
        ntrig = struct.unpack_from("<I", eb, p)[0]
        p += 4
        if p + ntrig * 16 > len(eb):
            continue
        for i in range(ntrig):
            scr_num, x, y, w, h, z, var_val, var_id = struct.unpack_from("<8H", eb, p)
            p += 16
            writer.add("triggers", (mid, i, x, y, z, w, h, var_id, var_val, str(scr_num), None))

    # 6. Script bytecode scan (a/0/1/2) for GiveItem, TrainerBattle, WildBattle, GivePokemon, SetFlag, Message
    for scr_fid, blob in enumerate(scr_narc.files):
        blob = bytes(blob)
        if len(blob) < 6:
            continue
        mid = scr_to_map.get(scr_fid)
        # Lightweight bytecode pattern scans (HGSS 16-bit opcodes):
        # 0x007D item qty (GiveItem), 0x00E5 tr1 tr2 (TrainerBattle), 0x00EC sp lv (WildBattle),
        # 0x0096 sp lv item (GivePokemon), 0x001E flag (SetFlag)
        offs = parse_nds_scr_offsets(blob)
        if not offs:
            continue
        start_code = min(offs)
        tr_calls: list[int] = []
        item_gives: list[dict[str, Any]] = []
        flags_set: list[int] = []
        # Scan common patterns cleanly from start_code
        # SetVar 0x8004 item + SetVar 0x8005 qty (used for CommonScript GiveItem!)
        for m in re.finditer(re.escape(b"\x29\x00\x04\x80") + b"(..)" + re.escape(b"\x29\x00\x05\x80") + b"(..)", blob[start_code:], re.DOTALL):
            iid = int.from_bytes(m.group(1), "little")
            qty = int.from_bytes(m.group(2), "little")
            if 0 < iid < len(item_names) and 1 <= qty <= 50 and item_names[iid] not in ("", "None", "???"):
                inm = item_names[iid]
                item_gives.append({"item_id": iid, "name": inm, "qty": qty})
                if mid:
                    writer.add("world_items_and_tms", (
                        mid, "script_gift", None, None, None, iid, inm, qty,
                        is_tm_hm_name(inm), None, f"bank_{scr_fid}", None,
                    ))
        # WildBattle (0x0190 sp lv or 0x00EC sp lv)
        for m in re.finditer(b"\x90\x01(..)(..)", blob[start_code:], re.DOTALL):
            sp = int.from_bytes(m.group(1), "little")
            lv = int.from_bytes(m.group(2), "little")
            if 1 <= sp < len(species_names) and 1 <= lv <= 100 and not species_names[sp].startswith("---"):
                if mid:
                    writer.add("gifts_trades_statics", (
                        mid, "static", None, None, None, sp, species_names[sp], lv,
                        None, f"bank_{scr_fid}", "gen4_wildbattle",
                    ))
        # GivePokemon (0x0096 sp lv item ...)
        for m in re.finditer(b"\x96\x00(..)(..)(..)", blob[start_code:], re.DOTALL):
            sp = int.from_bytes(m.group(1), "little")
            lv = int.from_bytes(m.group(2), "little")
            it = int.from_bytes(m.group(3), "little")
            if 1 <= sp < len(species_names) and 1 <= lv <= 100 and it < len(item_names) and not species_names[sp].startswith("---"):
                if mid:
                    writer.add("gifts_trades_statics", (
                        mid, "gift", None, None, None, sp, species_names[sp], lv,
                        item_names[it] if it > 0 else None, f"bank_{scr_fid}", "gen4_givepokemon",
                    ))
        if tr_calls or item_gives or flags_set or mid:
            writer.add("scripts", (
                scr_fid, f"bank_{scr_fid}", mid, len(blob),
                json.dumps(tr_calls[:20]), json.dumps(item_gives[:20]),
                json.dumps(flags_set[:20]), json.dumps([]), f"{len(offs)} sub-scripts",
            ))

    # 7. Wild Encounters (a/0/3/7, 196-byte HGSS encounter files)
    walk_rates = [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]
    water_rates = [60, 30, 5, 4, 1]
    rs_rates = [90, 10]
    rod_rates = [40, 30, 15, 10, 5]
    for enc_id, eb in enumerate(enc_narc.files):
        eb = bytes(eb)
        if len(eb) < 196:
            continue
        maps_here = enc_to_maps.get(enc_id, [None])
        mid = maps_here[0]
        walk_lvs = list(eb[8:20])
        for tod_name, base_off in (("Morning", 20), ("Day", 44), ("Night", 68)):
            if eb[0] > 0:
                sps = struct.unpack_from("<12H", eb, base_off)
                for s_i, sp in enumerate(sps):
                    if 0 < sp < len(species_names) and walk_lvs[s_i] > 0:
                        writer.add("encounters", (
                            mid, enc_id, "grass", s_i, sp, species_names[sp],
                            walk_lvs[s_i], walk_lvs[s_i], float(walk_rates[s_i]), tod_name,
                        ))
        for meth, base_off, nslots, rates in (
            ("surf", 100, 5, water_rates),
            ("rock_smash", 120, 2, rs_rates),
            ("old_rod", 128, 5, rod_rates),
            ("good_rod", 148, 5, rod_rates),
            ("super_rod", 168, 5, rod_rates),
        ):
            for s_i in range(nslots):
                mn, mx, sp = struct.unpack_from("<BBH", eb, base_off + s_i * 4)
                if 0 < sp < len(species_names) and mn > 0:
                    writer.add("encounters", (
                        mid, enc_id, meth, s_i, sp, species_names[sp], mn, mx, float(rates[s_i]), "Any",
                    ))
        # Hoenn/Sinnoh Radio Sound + Swarms
        for meth, base_off, nslots in (("hoenn_sound", 92, 2), ("sinnoh_sound", 96, 2), ("swarm", 188, 4)):
            sps = struct.unpack_from(f"<{nslots}H", eb, base_off)
            for s_i, sp in enumerate(sps):
                if 0 < sp < len(species_names):
                    writer.add("encounters", (
                        mid, enc_id, meth, s_i, sp, species_names[sp], None, None, None, "Radio/Swarm",
                    ))

    # 8. Trainers (a/0/5/5 + a/0/5/6 — auto-detects vanilla 8/10/16/18B vs hg-engine 28B!)
    for tid in range(1, min(len(trd_narc.files), len(trp_narc.files))):
        td = bytes(trd_narc.files[tid])
        tp = bytes(trp_narc.files[tid])
        if len(td) < 20:
            continue
        fmt, tcls, _, nmon = td[0], td[1], td[2], td[3]
        if nmon == 0 or nmon > 6:
            continue
        t_items = [item_names[x] for x in struct.unpack_from("<4H", td, 4) if 0 < x < len(item_names)]
        ai_flags = struct.unpack_from("<I", td, 12)[0]
        is_dbl = 1 if td[16] == 2 else 0
        tname = tr_names[tid] if tid < len(tr_names) else f"Trainer#{tid}"
        cls_nm = tr_classes[tcls] if tcls < len(tr_classes) else f"Class#{tcls}"
        mid = trainer_map_links.get(tid)
        loc_nm = map_names_by_id.get(mid) if mid else None
        writer.add("trainers", (
            tid, tname, cls_nm, mid, loc_nm, is_dbl, ai_flags, json.dumps(t_items), None, None, None, None,
        ))
        per_mon = len(tp) // nmon if nmon else 0
        for s_i in range(nmon):
            if (s_i + 1) * per_mon > len(tp):
                break
            chunk = tp[s_i * per_mon : (s_i + 1) * per_mon]
            if per_mon == 28:  # hg-engine extended format (OriginHG!)
                iv = chunk[0]
                nat_idx = chunk[3]
                nat = NATURES[nat_idx] if nat_idx < len(NATURES) else None
                ab_id, lv, sp_raw, item_id = struct.unpack_from("<4H", chunk, 4)
                sp_id = sp_raw & 0x7FF
                mvs = [move_names[m] for m in struct.unpack_from("<4H", chunk, 12) if 0 < m < len(move_names)]
                evs = list(chunk[20:26])
                ab_nm = abilities[ab_id] if 0 < ab_id < len(abilities) else None
                it_nm = item_names[item_id] if 0 < item_id < len(item_names) else None
                sp_nm = species_names[sp_id] if sp_id < len(species_names) else f"Species#{sp_id}"
                writer.add("trainer_pokemon", (
                    tid, s_i, sp_id, sp_nm, lv, it_nm, ab_nm, nat, str(iv),
                    json.dumps(evs) if any(evs) else None, json.dumps(mvs),
                ))
            elif per_mon >= 8:  # Vanilla HGSS & Heartfelt Gold (fmt bitflags: 1=moves, 2=item, 16=ivs+evs)
                iv = chunk[0]
                lv = struct.unpack_from("<H", chunk, 2)[0]
                sp_raw = struct.unpack_from("<H", chunk, 4)[0]
                sp_id = sp_raw & 0x7FF
                it_nm = None
                mvs: list[str] = []
                evs_json = None
                off_m = 6
                if (fmt & 2) and off_m + 2 <= len(chunk):
                    iid = struct.unpack_from("<H", chunk, off_m)[0]
                    it_nm = item_names[iid] if 0 < iid < len(item_names) else None
                    off_m += 2
                if (fmt & 1) and off_m + 8 <= len(chunk):
                    mvs = [move_names[m] for m in struct.unpack_from("<4H", chunk, off_m) if 0 < m < len(move_names)]
                    off_m += 8
                if (fmt & 16) and off_m + 12 <= len(chunk):
                    evs = list(chunk[off_m + 6 : off_m + 12])
                    if any(evs):
                        evs_json = json.dumps(evs)
                sp_nm = species_names[sp_id] if sp_id < len(species_names) else f"Species#{sp_id}"
                writer.add("trainer_pokemon", (
                    tid, s_i, sp_id, sp_nm, lv, it_nm, None, None, str(iv), evs_json, json.dumps(mvs),
                ))

    # 9. Dialogue (ALL text banks in a/0/2/7, skipping pure lookup tables)
    skip_banks = set(banks.values()) - {banks.get("tr_text", -1)}
    for bid, entries in enumerate(all_banks):
        if bid in skip_banks:
            continue
        mid = msg_to_map.get(bid)
        tag = "trainer_dialogue" if bid == banks.get("tr_text") else ("map_dialogue" if mid else "system_text")
        for eid, txt in enumerate(entries):
            if len(txt) < 3:
                continue
            writer.add("dialogue", (bid, eid, mid, extract_speaker(txt), txt, tag))

    return {
        "headers": len(raw_headers),
        "banks_detected": banks,
        "hidden_items_table": len(hidden_table),
        "item_balls_table": len(item_balls),
    }


# =============================================================================
# Gen 5 (Boundless Black 2) Extractor
# =============================================================================

def decode_gen5_text(data: bytes) -> list[str]:
    if len(data) < 16:
        return []
    sections, entries = struct.unpack_from("<HH", data, 0)
    if sections == 0 or entries == 0 or entries > 20000:
        return []
    sec_off = struct.unpack_from("<I", data, 12)[0]
    if sec_off + 4 + entries * 8 > len(data):
        return []
    out: list[str] = []
    for i in range(entries):
        rel_off, char_cnt, _flags = struct.unpack_from("<IHH", data, sec_off + 4 + i * 8)
        abs_off = sec_off + rel_off
        if abs_off + char_cnt * 2 > len(data) or char_cnt > 4096:
            out.append("")
            continue
        # Decrypt backwards from final 0xFFFF sentinel
        raw = list(struct.unpack_from(f"<{char_cnt}H", data, abs_off))
        if not raw:
            out.append("")
            continue
        key = raw[-1] ^ 0xFFFF
        dec = [0] * char_cnt
        for j in range(char_cnt - 1, -1, -1):
            dec[j] = raw[j] ^ key
            key = ((key >> 3) | ((key & 7) << 13)) & 0xFFFF
        # Decompress Gen 5 9-bit packed text if leading marker is 0xF100
        if dec and dec[0] == 0xF100:
            unpacked: list[int] = []
            bits = 0
            bit_cnt = 0
            for w in dec[1:]:
                if w == 0xFFFF:
                    break
                bits |= w << bit_cnt
                bit_cnt += 16
                while bit_cnt >= 9:
                    c9 = bits & 0x1FF
                    bits >>= 9
                    bit_cnt -= 9
                    if c9 == 0x1FF:
                        break
                    unpacked.append(c9)
            dec = unpacked
            char_cnt = len(dec)
        chars: list[str] = []
        j = 0
        while j < char_cnt:
            v = dec[j]
            j += 1
            if v == 0xFFFF:
                break
            if v == 0xFFFE:
                chars.append("\n")
                continue
            if v == 0xF000:
                if j + 1 < char_cnt:
                    tag = dec[j]
                    pc = dec[j + 1]
                    j += 2 + pc
                    if tag in (0xBE00, 0xBE01):
                        chars.append("\n")
                    else:
                        chars.append(f"{{VAR:{tag:04X}}}")
                continue
            if v == 0x246C or v == 0x2486:
                chars.append("Poké")
                continue
            if v == 0x246D or v == 0x2487:
                continue
            if 0x0020 <= v <= 0xD7FF or 0xE000 <= v <= 0xFFFD:
                chars.append(chr(v))
        out.append("".join(chars).strip())
    return out


_G5_GIFT_CALL = re.compile(
    b"".join(re.escape(struct.pack("<HH", 0x2A, 0x8000 + i)) + b"(..)" for i in range(6))
    + struct.pack("<HHHH", 0xCC, 0x8006, 0x1C, 0xAF0),
    re.DOTALL,
)


def ingest_gen5_bb2(rom_path: Path, writer: SourceWriter) -> dict[str, Any]:
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))

    def load_narc(path: str) -> list[bytes]:
        return [bytes(f) for f in ndspy.narc.NARC(rom.getFileByName(path)).files]

    sys_txt = load_narc("a/0/0/2")
    story_txt = load_narc("a/0/0/3")
    item_descs = decode_gen5_text(sys_txt[63])
    item_names = decode_gen5_text(sys_txt[64])
    species_names = decode_gen5_text(sys_txt[90])
    place_names = decode_gen5_text(sys_txt[109])
    tr_text_bank = decode_gen5_text(sys_txt[381])
    tr_names = decode_gen5_text(sys_txt[382])
    tr_classes = decode_gen5_text(sys_txt[383])
    type_names = decode_gen5_text(sys_txt[398]) or GEN5_TYPES
    move_names = decode_gen5_text(sys_txt[403])

    # 1. Species (a/0/1/6)
    pers = load_narc("a/0/1/6")
    for sid in range(1, min(len(pers), len(species_names))):
        nm = species_names[sid]
        if not nm or nm.startswith("―"):
            continue
        b = pers[sid]
        if len(b) < 8:
            continue
        hp, atk, df, spd, spa, spd2, t1, t2 = struct.unpack_from("<8B", b, 0)
        if hp + atk + df == 0:
            continue
        tn1 = type_names[t1] if t1 < len(type_names) else str(t1)
        tn2 = (type_names[t2] if t2 < len(type_names) else str(t2)) if t2 != t1 else None
        writer.add("species", (
            sid, nm, tn1, tn2, hp + atk + df + spd + spa + spd2,
            json.dumps({"hp": hp, "atk": atk, "def": df, "spe": spd, "spa": spa, "spd": spd2}),
        ))

    # 2. Moves (a/0/2/1)
    mvs = load_narc("a/0/2/1")
    cat_map = {0: "Status", 1: "Physical", 2: "Special"}
    for mid in range(1, min(len(mvs), len(move_names))):
        nm = move_names[mid]
        if not nm or nm.startswith("---"):
            continue
        b = mvs[mid]
        if len(b) < 8:
            continue
        mtype = type_names[b[0]] if b[0] < len(type_names) else str(b[0])
        cat = cat_map.get(b[2], str(b[2]))
        power, acc, pp = b[3], b[4], b[5]
        writer.add("moves", (mid, nm, mtype, cat, power, acc, pp))

    # 3. Items (a/0/2/4)
    its = load_narc("a/0/2/4")
    pockets = {0: "Items", 1: "Medicine", 2: "TMs & HMs", 3: "Berries", 4: "Key Items"}
    for iid in range(1, min(len(its), len(item_names))):
        nm = item_names[iid]
        if not nm or nm in ("None", "???"):
            continue
        b = its[iid]
        price = struct.unpack_from("<H", b, 0)[0] * 10 if len(b) >= 2 else 0
        pkt = pockets.get(b[10] & 0x0F, str(b[10] & 0x0F)) if len(b) > 10 else None
        desc = item_descs[iid] if iid < len(item_descs) else ""
        tm_mv = desc.split("\n")[0][:60] if is_tm_hm_name(nm) and desc else None
        writer.add("items", (iid, nm, pkt, price, tm_mv, desc))

    # 4. Zones (a/0/1/2, 48B each)
    zd = load_narc("a/0/1/2")[0]
    nzones = len(zd) // 48
    txt_to_zone: dict[int, str] = {}
    scr_to_zone: dict[int, str] = {}
    ent_to_zones: dict[int, list[str]] = defaultdict(list)
    enc_to_zones: dict[int, list[str]] = defaultdict(list)
    zone_names: dict[str, str] = {}

    for z in range(nzones):
        vals = struct.unpack_from("<BBHHHHHHHHHHHHHHBB", zd, z * 48)
        mtype, _, tex, mat, scr_id, init_scr, txt_id, bgm1, bgm2, bgm3, bgm4, enc_raw, ent_id, parent, name_raw, _u15, _name_icon, weather = vals
        name_idx = name_raw & 0x3FF
        zname = place_names[name_idx] if name_idx < len(place_names) and place_names[name_idx] else f"Zone#{z}"
        zid = str(z)
        zone_names[zid] = zname
        enc_id = enc_raw & 0x1FF if (enc_raw & 0x1FF) < 250 else None
        writer.add("maps", (
            zid, mat, z, z, zname, classify_region(zname), None, None,
            bgm1, str(weather), scr_id, txt_id, ent_id, enc_id,
            json.dumps({"map_type": mtype, "init_script": init_scr, "parent": parent, "name_raw": name_raw}),
        ))
        txt_to_zone.setdefault(txt_id, zid)
        scr_to_zone.setdefault(scr_id, zid)
        ent_to_zones[ent_id].append(zid)
        if enc_id is not None:
            enc_to_zones[enc_id].append(zid)

    # 5. Pickup scripts (1240 = item balls 7000+, 1241 = hidden items 8000+)
    scrs = load_narc("a/0/5/6")
    item_balls: dict[int, tuple[int, int]] = {}
    if len(scrs) > 1240:
        b1240 = scrs[1240]
        for idx, st in enumerate(parse_nds_scr_offsets(b1240)):
            if st + 14 <= len(b1240) and b1240[st : st + 6] == b"\x2e\x00\x28\x00\x0c\x80":
                iid = struct.unpack_from("<H", b1240, st + 6)[0]
                qty = struct.unpack_from("<H", b1240, st + 12)[0]
                if 0 < iid < len(item_names):
                    item_balls[7000 + idx] = (iid, qty)
    hidden_items: dict[int, tuple[int, int]] = {}
    if len(scrs) > 1241:
        b1241 = scrs[1241]
        for idx, st in enumerate(parse_nds_scr_offsets(b1241)):
            if st + 14 <= len(b1241) and b1241[st : st + 6] == b"\x2e\x00\x2a\x00\x00\x80":
                iid = struct.unpack_from("<H", b1241, st + 6)[0]
                qty = struct.unpack_from("<H", b1241, st + 12)[0]
                if 0 < iid < len(item_names):
                    hidden_items[8000 + idx] = (iid, qty)

    # 6. Entities (a/1/2/6: BG=20B, NPC=36B, Warp=20B, Trigger=22B)
    ents = load_narc("a/1/2/6")
    trainer_zone_links: dict[int, str] = {}
    for eid, eb in enumerate(ents):
        if len(eb) < 8:
            continue
        zid = ent_to_zones.get(eid, [f"ent_{eid}"])[0]
        _sz, n_bg, n_npc, n_warp, n_trig = struct.unpack_from("<IBBBB", eb, 0)
        p = 8
        for i in range(n_bg):
            if p + 20 > len(eb):
                break
            scr_num, btype, u1, u2 = struct.unpack_from("<HHHH", eb, p)
            x, y, z = struct.unpack_from("<iii", eb, p + 8)
            p += 20
            if scr_num in hidden_items:
                iid, qty = hidden_items[scr_num]
                inm = item_names[iid]
                writer.add("bg_events_and_hidden_items", (
                    zid, i, "hidden_item", x, y, z, iid, inm, qty, scr_num - 8000, str(scr_num), None, None,
                ))
                writer.add("world_items_and_tms", (
                    zid, "hidden_item", x, y, z, iid, inm, qty, is_tm_hm_name(inm), scr_num - 8000, str(scr_num), None,
                ))
            else:
                writer.add("bg_events_and_hidden_items", (
                    zid, i, f"bg_type_{btype}", x, y, z, None, None, None, None, str(scr_num), None, None,
                ))
        for i in range(n_npc):
            if p + 36 > len(eb):
                break
            obj_id, spr, mov, perm, flg, scr_num, facing, sight, u1, u2, xr, yr, x_raw, y_raw, z_raw = struct.unpack_from("<12Hiii", eb, p)
            p += 36
            x = x_raw >> 16 if abs(x_raw) > 2048 else x_raw
            y = y_raw >> 16 if abs(y_raw) > 2048 else y_raw
            z = z_raw >> 16 if abs(z_raw) > 2048 else z_raw
            tid = None
            is_tr = 0
            lbl = None
            if 3000 <= scr_num < 5000:
                tid = scr_num - 3000
                is_tr = 1
                trainer_zone_links.setdefault(tid, zid)
                lbl = f"Trainer #{tid}"
            elif 5000 <= scr_num < 7000:
                tid = scr_num - 5000
                is_tr = 1
                trainer_zone_links.setdefault(tid, zid)
                lbl = f"Trainer #{tid} (Double)"
            elif scr_num in item_balls:
                iid, qty = item_balls[scr_num]
                inm = item_names[iid]
                lbl = f"Item Ball: {inm}"
                writer.add("world_items_and_tms", (
                    zid, "item_ball", x, y, z, iid, inm, qty, is_tm_hm_name(inm), flg, str(scr_num), None,
                ))
            writer.add("npcs", (
                zid, i, obj_id, spr, x, y, z, facing, mov, sight, flg, str(scr_num), is_tr, tid, lbl,
                json.dumps({"perm": perm, "x_range": xr, "y_range": yr, "ent_id": eid}),
            ))
        for i in range(n_warp):
            if p + 20 > len(eb):
                break
            dest_z, dest_w, wdir, _, _, wx, wz, wy = struct.unpack_from("<HHBBHiii", eb, p)
            p += 20
            writer.add("warps", (
                zid, i, wx >> 16 if abs(wx) > 2048 else wx, wy >> 16 if abs(wy) > 2048 else wy,
                wz >> 16 if abs(wz) > 2048 else wz, str(dest_z), dest_w, None, None, None, None,
            ))
        for i in range(n_trig):
            if p + 22 > len(eb):
                break
            scr_num, var_val, var_id, _, _, tx, ty, tw, th, tz, _ = struct.unpack_from("<11H", eb, p)
            p += 22
            writer.add("triggers", (zid, i, tx, ty, tz, tw, th, var_id, var_val, str(scr_num), None))

    # 7. Scripts (a/0/5/6)
    for scr_fid, blob in enumerate(scrs):
        if len(blob) < 6:
            continue
        zid = scr_to_zone.get(scr_fid)
        offs = parse_nds_scr_offsets(blob)
        gifts: list[dict[str, Any]] = []
        for m in _G5_GIFT_CALL.finditer(blob):
            iid = int.from_bytes(m.group(1), "little")
            qty = int.from_bytes(m.group(2), "little")
            if 0 < iid < len(item_names) and 0 < qty < 100:
                inm = item_names[iid]
                gifts.append({"item_id": iid, "name": inm, "qty": qty})
                if zid:
                    writer.add("world_items_and_tms", (
                        zid, "npc_gift", None, None, None, iid, inm, qty, is_tm_hm_name(inm), None, f"bank_{scr_fid}", None,
                    ))
        if gifts or zid:
            writer.add("scripts", (
                scr_fid, f"bank_{scr_fid}", zid, len(blob),
                json.dumps([]), json.dumps(gifts[:20]), json.dumps([]), json.dumps([]), f"{len(offs)} sub-scripts",
            ))

    # 8. Trainers (a/0/9/1 + a/0/9/2)
    trd_files = load_narc("a/0/9/1")
    trp_files = load_narc("a/0/9/2")
    for tid in range(1, min(len(trd_files), len(trp_files))):
        td = trd_files[tid]
        tp = trp_files[tid]
        if len(td) < 20:
            continue
        fmt, tcls, btype, nmon = td[0], td[1], td[2], td[3]
        if nmon == 0 or nmon > 6:
            continue
        t_items = [item_names[x] for x in struct.unpack_from("<4H", td, 4) if 0 < x < len(item_names)]
        ai_flags = struct.unpack_from("<I", td, 12)[0]
        is_dbl = 1 if btype == 1 else 0
        tname = tr_names[tid] if tid < len(tr_names) else f"Trainer#{tid}"
        cls_nm = tr_classes[tcls] if tcls < len(tr_classes) else f"Class#{tcls}"
        zid = trainer_zone_links.get(tid)
        loc_nm = zone_names.get(zid) if zid else None
        writer.add("trainers", (
            tid, tname, cls_nm, zid, loc_nm, is_dbl, ai_flags, json.dumps(t_items), None, None, None, None,
        ))
        stride = {0: 8, 1: 16, 2: 10, 3: 18}.get(fmt, 8)
        for s_i in range(nmon):
            if (s_i + 1) * stride > len(tp):
                break
            chunk = tp[s_i * stride : (s_i + 1) * stride]
            iv = chunk[0]
            lv = struct.unpack_from("<H", chunk, 2)[0]
            sp_id = struct.unpack_from("<H", chunk, 4)[0]
            it_nm = None
            mvs_list: list[str] = []
            if fmt == 2 and len(chunk) >= 10:
                iid = struct.unpack_from("<H", chunk, 8)[0]
                it_nm = item_names[iid] if 0 < iid < len(item_names) else None
            elif fmt == 1 and len(chunk) >= 16:
                mvs_list = [move_names[m] for m in struct.unpack_from("<4H", chunk, 8) if 0 < m < len(move_names)]
            elif fmt == 3 and len(chunk) >= 18:
                iid = struct.unpack_from("<H", chunk, 8)[0]
                it_nm = item_names[iid] if 0 < iid < len(item_names) else None
                mvs_list = [move_names[m] for m in struct.unpack_from("<4H", chunk, 10) if 0 < m < len(move_names)]
            sp_nm = species_names[sp_id] if sp_id < len(species_names) else f"Species#{sp_id}"
            writer.add("trainer_pokemon", (
                tid, s_i, sp_id, sp_nm, lv, it_nm, None, None, str(iv), None, json.dumps(mvs_list),
            ))

    # 9. Wild Encounters (a/1/2/7, 232B per season block, 1 or 4 seasons)
    encs = load_narc("a/1/2/7")
    seasons = ["Spring", "Summer", "Autumn", "Winter"]
    g5_tables = [
        ("grass", 8, 12, [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]),
        ("double_grass", 56, 12, [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]),
        ("shaking_grass", 104, 12, [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]),
        ("surf", 152, 5, [60, 30, 5, 4, 1]),
        ("surf_ripple", 172, 5, [60, 30, 5, 4, 1]),
        ("fish", 192, 5, [40, 40, 15, 4, 1]),
        ("fish_ripple", 212, 5, [40, 40, 15, 4, 1]),
    ]
    for enc_id, eb in enumerate(encs):
        n_seasons = len(eb) // 232
        zid = enc_to_zones.get(enc_id, [None])[0]
        for s_idx in range(min(n_seasons, 4)):
            blk = eb[s_idx * 232 : (s_idx + 1) * 232]
            sname = "All" if n_seasons == 1 else seasons[s_idx]
            for meth, off, nslots, rates in g5_tables:
                for i in range(nslots):
                    sp_raw, mn, mx = struct.unpack_from("<HBB", blk, off + i * 4)
                    sp_id = sp_raw & 0x7FF
                    if 0 < sp_id < len(species_names) and mn > 0:
                        writer.add("encounters", (
                            zid, enc_id, meth, i, sp_id, species_names[sp_id], mn, mx, float(rates[i]), sname,
                        ))

    # 10. Dialogue (a/0/0/3 all 941 story banks + bank 381 trainer dialogue)
    for bid, blob in enumerate(story_txt):
        zid = txt_to_zone.get(bid)
        for eid, txt in enumerate(decode_gen5_text(blob)):
            if len(txt) < 3:
                continue
            writer.add("dialogue", (bid, eid, zid, extract_speaker(txt), txt, "story_dialogue"))
    for eid, txt in enumerate(tr_text_bank):
        if len(txt) < 3:
            continue
        writer.add("dialogue", (381, eid, None, extract_speaker(txt), txt, "trainer_dialogue"))

    return {"zones": nzones, "item_balls": len(item_balls), "hidden_items": len(hidden_items)}


# =============================================================================
# Heartfelt Gold Upstream Repo (Docs / Guides / HG-Engine / Maps) Extractor
# =============================================================================

def ingest_heartfelt_repo(repo_dir: Path, writer: SourceWriter) -> dict[str, Any]:
    site_dir = repo_dir / "Docs" / "Player-Guide" / "site"
    counts: dict[str, int] = defaultdict(int)

    def read_csv(name: str) -> list[dict[str, str]]:
        p = site_dir / name
        if not p.exists():
            return []
        with p.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
            return list(csv.DictReader(f))

    # 1. Wild encounters (Grass, Surfing/Fishing, Headbutt/Rock Smash)
    for fn in ("Wild-Grass.csv", "Wild-Surfing-Fishing.csv", "Wild-Headbutt-Rock-Smash.csv"):
        for idx, r in enumerate(read_csv(fn)):
            sp = (r.get("Pokémon") or "").strip()
            if not sp:
                continue
            tid = int(r["Encounter table"]) if (r.get("Encounter table") or "").isdigit() else None
            mn = int(r["Min level"]) if (r.get("Min level") or "").isdigit() else None
            mx = int(r["Max level"]) if (r.get("Max level") or "").isdigit() else None
            rate_s = (r.get("Slot share") or r.get("Method encounter rate") or "").replace("%", "").strip()
            try:
                rate = float(rate_s)
            except ValueError:
                rate = None
            writer.add("encounters", (
                (r.get("Area") or "").strip() or None, tid,
                (r.get("Method") or fn).strip().lower(), idx, None, sp, mn, mx, rate,
                (r.get("Time") or "Any").strip(),
            ))
            counts["encounters"] += 1

    # 2. Trainers & Rematch Trainers
    seen_tr: set[tuple[int, str]] = set()
    for fn, suffix in (("Trainers-Story-Order.csv", ""), ("Rematch-Trainers.csv", "_rematch")):
        for r in read_csv(fn):
            tid_s = (r.get("Trainer ID") or "").strip()
            if not tid_s.isdigit():
                continue
            tid = int(tid_s) + (10000 if suffix else 0)
            key = (tid, suffix)
            loc = (r.get("Location") or "").strip()
            if key not in seen_tr:
                seen_tr.add(key)
                bkind = (r.get("Battle kind") or "").lower()
                writer.add("trainers", (
                    tid, (r.get("Trainer") or "").strip(), (r.get("Story stage (approx.)") or "").strip(),
                    loc or None, loc or None, 1 if "double" in bkind else 0, None,
                    json.dumps([x.strip() for x in (r.get("Battle items") or "").split(",") if x.strip()]),
                    None, None, None, None,
                ))
                counts["trainers"] += 1
            slot = int(r["Party slot"]) - 1 if (r.get("Party slot") or "").isdigit() else 0
            lv = int(r["Level"]) if (r.get("Level") or "").isdigit() else None
            mvs = [m.strip() for m in (r.get("Moves") or "").split(",") if m.strip()]
            writer.add("trainer_pokemon", (
                tid, slot, None, (r.get("Pokémon") or "").strip(), lv,
                (r.get("Held item") or "").strip() or None,
                (r.get("Ability") or "").strip() or None,
                None, (r.get("Variant") or "").strip() or None, None, json.dumps(mvs),
            ))
            counts["trainer_pokemon"] += 1

    # 3. Ground Pickups + Item Locations + Script Item Interactions
    for idx, r in enumerate(read_csv("Release-v22-Ground-Pickups.csv")):
        area = (r.get("Area") or r.get("Map") or "").strip()
        inm = (r.get("Item") or "").strip()
        qty = int(r["Quantity"]) if (r.get("Quantity") or "").isdigit() else 1
        x = int(r["X"]) if (r.get("X") or "").lstrip("-").isdigit() else None
        y = int(r["Y"]) if (r.get("Y") or "").lstrip("-").isdigit() else None
        ptype = (r.get("Pickup type") or "").strip().lower()
        is_hidden = "hidden" in ptype
        scr = (r.get("Script entry") or "").strip()
        writer.add("world_items_and_tms", (
            area, "hidden_item" if is_hidden else "item_ball", x, y, 0, None, inm, qty,
            is_tm_hm_name(inm), None, scr, json.dumps(r),
        ))
        if is_hidden:
            writer.add("bg_events_and_hidden_items", (
                area, idx, "hidden_item", x, y, 0, None, inm, qty, None, scr, None, json.dumps(r),
            ))
        counts["ground_pickups"] += 1

    for r in read_csv("Item-Locations.csv"):
        inm = (r.get("Item") or "").strip()
        if not inm:
            continue
        loc = (r.get("Location / holder") or "").strip()
        writer.add("world_items_and_tms", (
            loc or "Unknown", (r.get("Type") or "guide_item").strip(), None, None, None,
            None, inm, 1, is_tm_hm_name(inm), None, None, json.dumps({"coords": r.get("Coordinates"), "notes": r.get("Notes")}),
        ))
        counts["item_locations"] += 1

    for r in read_csv("Release-v22-Script-Item-Interactions.csv"):
        sb = (r.get("Script bank") or "").strip()
        se = (r.get("Script entry") or "").strip()
        inm = (r.get("Item") or "").strip()
        area = (r.get("Map areas using bank") or "").strip()
        writer.add("scripts", (
            int(sb) if sb.isdigit() else None, se, area or None, None,
            json.dumps([]), json.dumps([inm] if inm else []), json.dumps([]), json.dumps([]),
            (r.get("Relevant commands") or "").strip(),
        ))
        if inm:
            writer.add("world_items_and_tms", (
                area or f"bank_{sb}", "script_interaction", None, None, None, None, inm, 1,
                is_tm_hm_name(inm), None, f"{sb}:{se}", json.dumps(r),
            ))
        counts["script_items"] += 1

    # 4. Static Encounters + Evolutions
    for r in read_csv("Static-Encounters.csv"):
        sp = (r.get("Pokémon") or "").strip()
        if not sp:
            continue
        lv = int(r["Level"]) if (r.get("Level") or "").isdigit() else None
        area = (r.get("Area") or "").strip()
        writer.add("gifts_trades_statics", (
            area or None, "static", None, None, None, None, sp, lv, None,
            (r.get("Script bank") or "").strip() or None,
            f"hdr={r.get('Map header', '')}; {r.get('Notes', '')}".strip("; "),
        ))
        counts["statics"] += 1

    for r in read_csv("Evolution-Guide.csv"):
        frm = (r.get("From") or "").strip()
        to = (r.get("Evolves into") or "").strip()
        if not frm or not to:
            continue
        writer.add("gifts_trades_statics", (
            None, "evolution", None, None, None, None, to, None, None, None,
            f"{frm} -> {to} ({r.get('Requirement', '')} | {r.get('Engine method', '')})",
        ))
        counts["evolutions"] += 1

    # 5. Shops & Marts
    for r in read_csv("Marts-and-Department-Stores.csv"):
        inm = (r.get("Item") or "").strip()
        if not inm:
            continue
        pr_s = re.sub(r"[^\d]", "", r.get("Price") or "")
        price = int(pr_s) if pr_s else None
        writer.add("shops_and_marts", (
            (r.get("Shop") or "").strip() or None,
            f"{r.get('Shop type', '')} | {r.get('Floor / state', '')} | badges={r.get('Badges required', '')}".strip(),
            None, inm, price,
        ))
        counts["marts"] += 1

    # 6. Maps metadata: Matrix 0.mtx + Maps/{Overworld,Caves}/*.bld (building placements!)
    mtx_path = repo_dir / "Data" / "Matrices" / "Matrix 0.mtx"
    if mtx_path.exists():
        mb = mtx_path.read_bytes()
        if len(mb) >= 4:
            mw, mh = mb[0], mb[1]
            writer.add("maps", (
                "matrix_0", 0, 0, 0, "Heartfelt Gold Overworld Matrix 0", "Johto",
                mw, mh, None, None, None, None, None, None, json.dumps({"file": str(mtx_path.name), "bytes": len(mb)}),
            ))
    for sub in ("Overworld", "Caves"):
        mdir = repo_dir / "Maps" / sub
        if not mdir.exists():
            continue
        for bld in sorted(mdir.glob("*.bld")):
            stem = bld.stem
            raw = bld.read_bytes()
            # DSPRE / Gen 4 .bld: 48-byte building entries (u32 model_id, s32 x_fx, s32 y_fx, s32 z_fx, ...)
            nbld = len(raw) // 48
            writer.add("maps", (
                stem, 0 if sub == "Overworld" else 1, None, None, stem, "Johto",
                32, 32, None, None, None, None, None, None,
                json.dumps({"folder": sub, "building_count": nbld, "per_exists": (mdir / f"{stem}.per").exists()}),
            ))
            counts["map_chunks"] += 1
            for bi in range(nbld):
                model_id, x_fx, y_fx, z_fx = struct.unpack_from("<Iiii", raw, bi * 48)
                writer.add("bg_events_and_hidden_items", (
                    stem, bi, "building_placement", x_fx >> 12, z_fx >> 12, y_fx >> 12,
                    None, None, None, None, f"model_{model_id}", None,
                    json.dumps({"model_id": model_id, "raw_xyz": [x_fx, y_fx, z_fx]}),
                ))
                counts["buildings"] += 1

    # 7. HG-Engine/data/itemdata/itemdata.c (quick regex parse of item definitions)
    itemdata_c = repo_dir / "HG-Engine" / "data" / "itemdata" / "itemdata.c"
    if itemdata_c.exists():
        txt = itemdata_c.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"\[(ITEM_[A-Z0-9_]+)\]\s*=\s*\{([^}]+)\}", txt, re.DOTALL):
            tok, body = m.group(1), m.group(2)
            pr_m = re.search(r"\.price\s*=\s*(\d+)", body)
            pkt_m = re.search(r"\.pocket\s*=\s*([A-Z0-9_]+)", body)
            nm = tok.removeprefix("ITEM_").replace("_", " ").title()
            writer.add("items", (
                counts["hg_items"] + 1, nm, pkt_m.group(1) if pkt_m else None,
                int(pr_m.group(1)) if pr_m else None, None, tok,
            ))
            counts["hg_items"] += 1

    return dict(counts)


# =============================================================================
# Main Pipeline
# =============================================================================

def build_catalog(db_path: Path) -> None:
    t0 = time.time()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA synchronous = OFF;")
    conn.execute("PRAGMA journal_mode = MEMORY;")
    conn.executescript(SCHEMA_SQL)
    conn.commit()

    def register_source(
        slug: str,
        title: str,
        platform: str,
        engine_family: str,
        rom_path: Path | None,
        status: str,
        notes: str = "",
    ) -> int:
        sha = sha256_file(rom_path) if (rom_path and rom_path.is_file()) else None
        cur = conn.execute(
            "INSERT INTO sources(slug, title, platform, engine_family, rom_path, sha256, status, notes) VALUES (?,?,?,?,?,?,?,?)",
            (slug, title, platform, engine_family, str(rom_path) if rom_path else None, sha, status, notes),
        )
        conn.commit()
        return int(cur.lastrowid)

    # 1. GBA ROMs
    for slug in ("journey", "soulgold", "heart_and_soul"):
        cfg = DEFAULT_SOURCES[slug]
        rp = find_existing(cfg["paths"])
        if not rp:
            register_source(slug, cfg["title"], cfg["platform"], cfg["engine_family"], None, "missing")
            print(f"[SKIP] {slug}: ROM not found")
            continue
        ts = time.time()
        sid = register_source(slug, cfg["title"], cfg["platform"], cfg["engine_family"], rp, "ok")
        w = SourceWriter(conn, sid)
        meta = ingest_gba_rom(slug, rp, w)
        w.flush()
        conn.execute("UPDATE sources SET notes = ? WHERE id = ?", (json.dumps(meta), sid))
        conn.commit()
        print(f"[OK] {slug:20s} ({time.time()-ts:5.1f}s): {meta}")

    # 2. Vanilla HGSS + Heartfelt Gold Patched ROM + Origin HeartGold
    base_hg_path = find_existing(DEFAULT_SOURCES["base_heartgold"]["paths"])
    for slug in ("base_heartgold", "base_soulsilver", "origin_heartgold"):
        cfg = DEFAULT_SOURCES[slug]
        rp = find_existing(cfg["paths"])
        if not rp:
            status = "missing_base_hgss_rom" if slug.startswith("base_") else "missing"
            register_source(slug, cfg["title"], cfg["platform"], cfg["engine_family"], None, status)
            print(f"[SKIP] {slug}: {status}")
            continue
        ts = time.time()
        sid = register_source(slug, cfg["title"], cfg["platform"], cfg["engine_family"], rp, "ok")
        w = SourceWriter(conn, sid)
        meta = ingest_gen4_rom(slug, rp, w)
        w.flush()
        conn.execute("UPDATE sources SET notes = ? WHERE id = ?", (json.dumps(meta), sid))
        conn.commit()
        print(f"[OK] {slug:20s} ({time.time()-ts:5.1f}s): {meta}")

    # Heartfelt Gold Patched NDS ROM (apply xdelta onto clean HG inside gitignored build/johto_reference/)
    hfg_cfg = DEFAULT_SOURCES["heartfelt_gold_rom"]
    xdelta_path: Path = hfg_cfg["xdelta"]
    hfg_rom_out: Path = hfg_cfg["out_rom"]
    if base_hg_path and xdelta_path.exists():
        if not hfg_rom_out.exists():
            subprocess.run(
                ["xdelta3", "-d", "-f", "-s", str(base_hg_path), str(xdelta_path), str(hfg_rom_out)],
                check=True,
            )
        ts = time.time()
        sid = register_source("heartfelt_gold_rom", hfg_cfg["title"], hfg_cfg["platform"], hfg_cfg["engine_family"], hfg_rom_out, "ok")
        w = SourceWriter(conn, sid)
        meta = ingest_gen4_rom("heartfelt_gold_rom", hfg_rom_out, w)
        w.flush()
        conn.execute("UPDATE sources SET notes = ? WHERE id = ?", (json.dumps(meta), sid))
        conn.commit()
        print(f"[OK] {'heartfelt_gold_rom':20s} ({time.time()-ts:5.1f}s): {meta}")
    else:
        register_source(
            "heartfelt_gold_rom", hfg_cfg["title"], hfg_cfg["platform"], hfg_cfg["engine_family"],
            None, "missing_base_hgss_rom", "Requires clean HeartGold (USA) ROM + xDelta patch",
        )
        print("[SKIP] heartfelt_gold_rom: missing_base_hgss_rom")

    # 3. Base Boundless Black 2 (Gen 5)
    bb2_cfg = DEFAULT_SOURCES["boundless_black2"]
    bb2_path = find_existing(bb2_cfg["paths"])
    if bb2_path:
        ts = time.time()
        sid = register_source("boundless_black2", bb2_cfg["title"], bb2_cfg["platform"], bb2_cfg["engine_family"], bb2_path, "ok")
        w = SourceWriter(conn, sid)
        meta = ingest_gen5_bb2(bb2_path, w)
        w.flush()
        conn.execute("UPDATE sources SET notes = ? WHERE id = ?", (json.dumps(meta), sid))
        conn.commit()
        print(f"[OK] {'boundless_black2':20s} ({time.time()-ts:5.1f}s): {meta}")
    else:
        register_source("boundless_black2", bb2_cfg["title"], bb2_cfg["platform"], bb2_cfg["engine_family"], None, "missing")
        print("[SKIP] boundless_black2: ROM not found")

    # 4. Heartfelt Gold Repo (Docs / Player-Guide CSVs / HG-Engine / Maps)
    hfg_repo_cfg = DEFAULT_SOURCES["heartfelt_gold_repo"]
    hfg_repo_path = find_existing(hfg_repo_cfg["paths"])
    if hfg_repo_path:
        ts = time.time()
        sid = register_source("heartfelt_gold_repo", hfg_repo_cfg["title"], hfg_repo_cfg["platform"], hfg_repo_cfg["engine_family"], hfg_repo_path, "ok")
        w = SourceWriter(conn, sid)
        meta = ingest_heartfelt_repo(hfg_repo_path, w)
        w.flush()
        conn.execute("UPDATE sources SET notes = ? WHERE id = ?", (json.dumps(meta), sid))
        conn.commit()
        print(f"[OK] {'heartfelt_gold_repo':20s} ({time.time()-ts:5.1f}s): {meta}")
    else:
        register_source("heartfelt_gold_repo", hfg_repo_cfg["title"], hfg_repo_cfg["platform"], hfg_repo_cfg["engine_family"], None, "missing")

    # Build indexes + populate FTS5 virtual table
    print("Building indexes and FTS5 dialogue index...")
    conn.executescript(INDEX_SQL)
    conn.execute("INSERT INTO dialogue_fts(dialogue_fts) VALUES('rebuild');")
    conn.commit()
    conn.execute("ANALYZE;")
    conn.commit()
    conn.close()
    print(f"Done in {time.time()-t0:.1f}s -> {db_path} ({db_path.stat().st_size / (1024*1024):.1f} MiB)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Johto Reference SQLite Catalog")
    ap.add_argument("--out", type=Path, default=DEFAULT_DB_PATH, help="Output SQLite DB path (gitignored)")
    args = ap.parse_args()
    build_catalog(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
