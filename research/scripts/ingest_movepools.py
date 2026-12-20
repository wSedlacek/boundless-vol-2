#!/usr/bin/env python3
"""
Ingest FULL movepools (level-up, evo, TM, HM, tutor, egg) and evolution graphs into
research/romhack_analysis.sqlite across 7 deep-data ROM hacks:
  1. bb2_v10_definitive (NDS ROM binary: a/0/1/6, a/0/1/8, a/0/1/9, a/1/2/4, a/0/2/5[1687] TML1)
  2. cascade_white_2    (NDS ROM binary: ARM9 TM table + a/0/1/6, a/0/1/8, a/0/1/9, a/1/2/4, diffed vs Vanilla W2)
  3. yellow_legacy      (pokemonlegacy.com game-data.json, diffed vs vanilla)
  4. crystal_legacy     (pokemonlegacy.com game-data.json, diffed vs vanilla)
  5. emerald_legacy     (pokemonlegacy.com game-data.json, diffed vs vanilla)
  6. xy_legacy          (pokemonlegacy.com game-data.json, diffed vs vanilla)
  7. radical_red_4_1    (Radical Red 4.1 data.js pydict: level-up, TM, tutor, egg, evolutions)
"""
import ast
import json
import os
import sqlite3
import struct
import ndspy.codeCompression
import ndspy.narc
import ndspy.rom

from research.scripts.init_db import DEFAULT_DB_PATH, init_db
from research.scripts.ingest_nds_roms import (
    BB2_BASE_PATH,
    BB2_ENH_PATH,
    CW2_PATH,
    VANILLA_W2_PATH,
    decode_gen5_text,
    safe_get,
)

# Exact BW2 tutor bit layout in a/0/1/6 bytes 0x38..0x4B (verified 1.0 Jaccard against BB2 docs)
BW2_TUTOR_BITS = {
    # 0x38 special tutors
    0: ('PWT', 'Grass Pledge'),
    1: ('PWT', 'Fire Pledge'),
    2: ('PWT', 'Water Pledge'),
    3: ('PWT', 'Frenzy Plant'),
    4: ('PWT', 'Blast Burn'),
    5: ('PWT', 'Hydro Cannon'),
    6: ('Opelucid City', 'Draco Meteor'),
    # 0x3C Driftveil City (Red Shards)
    32: ('Driftveil City', 'Bug Bite'),
    33: ('Driftveil City', 'Covet'),
    34: ('Driftveil City', 'Super Fang'),
    35: ('Driftveil City', 'Dual Chop'),
    36: ('Driftveil City', 'Signal Beam'),
    37: ('Driftveil City', 'Iron Head'),
    38: ('Driftveil City', 'Seed Bomb'),
    39: ('Driftveil City', 'Drill Run'),
    40: ('Driftveil City', 'Bounce'),
    41: ('Driftveil City', 'Low Kick'),
    42: ('Driftveil City', 'Gunk Shot'),
    43: ('Driftveil City', 'Uproar'),
    44: ('Driftveil City', 'ThunderPunch'),
    45: ('Driftveil City', 'Fire Punch'),
    46: ('Driftveil City', 'Ice Punch'),
    # 0x40 Lentimas Town (Blue Shards)
    64: ('Lentimas Town', 'Magic Coat'),
    65: ('Lentimas Town', 'Block'),
    66: ('Lentimas Town', 'Earth Power'),
    67: ('Lentimas Town', 'Foul Play'),
    68: ('Lentimas Town', 'Gravity'),
    69: ('Lentimas Town', 'Magnet Rise'),
    70: ('Lentimas Town', 'Iron Defense'),
    71: ('Lentimas Town', 'Last Resort'),
    72: ('Lentimas Town', 'Superpower'),
    73: ('Lentimas Town', 'Electroweb'),
    74: ('Lentimas Town', 'Icy Wind'),
    75: ('Lentimas Town', 'Aqua Tail'),
    76: ('Lentimas Town', 'Dark Pulse'),
    77: ('Lentimas Town', 'Zen Headbutt'),
    78: ('Lentimas Town', 'Dragon Pulse'),
    79: ('Lentimas Town', 'Hyper Voice'),
    80: ('Lentimas Town', 'Iron Tail'),
    # 0x44 Humilau City (Yellow Shards)
    96: ('Humilau City', 'Bind'),
    97: ('Humilau City', 'Snore'),
    98: ('Humilau City', 'Knock Off'),
    99: ('Humilau City', 'Synthesis'),
    100: ('Humilau City', 'Heat Wave'),
    101: ('Humilau City', 'Role Play'),
    102: ('Humilau City', 'Heal Bell'),
    103: ('Humilau City', 'Tailwind'),
    104: ('Humilau City', 'Sky Attack'),
    105: ('Humilau City', 'Pain Split'),
    106: ('Humilau City', 'Giga Drain'),
    107: ('Humilau City', 'Drain Punch'),
    108: ('Humilau City', 'Roost'),
    # 0x48 Nacrene City (Green Shards)
    128: ('Nacrene City', 'Gastro Acid'),
    129: ('Nacrene City', 'Worry Seed'),
    130: ('Nacrene City', 'Spite'),
    131: ('Nacrene City', 'After You'),
    132: ('Nacrene City', 'Helping Hand'),
    133: ('Nacrene City', 'Trick'),
    134: ('Nacrene City', 'Magic Room'),
    135: ('Nacrene City', 'Wonder Room'),
    136: ('Nacrene City', 'Endeavor'),
    137: ('Nacrene City', 'Outrage'),
    138: ('Nacrene City', 'Recycle'),
    139: ('Nacrene City', 'Snatch'),
    140: ('Nacrene City', 'Stealth Rock'),
    141: ('Nacrene City', 'Sleep Talk'),
    142: ('Nacrene City', 'Skill Swap'),
}

# BB2 TM96..TM125 move names (row 0..29 in a/0/2/5[1535] TML1)
BB2_EXTRA_TMS = [
    ('TM96', 'Misty Terrain'),
    ('TM97', 'Focus Punch'),
    ('TM98', 'Water Pulse'),
    ('TM99', 'Bullet Seed'),
    ('TM100', 'Giga Drain'),
    ('TM101', 'Iron Tail'),
    ('TM102', 'Shock Wave'),
    ('TM103', 'Secret Power'),
    ('TM104', 'Steel Wing'),
    ('TM105', 'Skill Swap'),
    ('TM106', 'Snatch'),
    ('TM107', 'Roost'),
    ('TM108', 'Brine'),
    ('TM109', 'Endure'),
    ('TM110', 'Dragon Pulse'),
    ('TM111', 'Drain Punch'),
    ('TM112', 'Silver Wind'),
    ('TM113', 'Recycle'),
    ('TM114', 'Avalanche'),
    ('TM115', 'Stealth Rock'),
    ('TM116', 'Captivate'),
    ('TM117', 'Dark Pulse'),
    ('TM118', 'Sleep Talk'),
    ('TM119', 'Natural Gift'),
    ('TM120', 'Expanding Force'),
    ('TM121', 'Rising Voltage'),
    ('TM122', 'Triple Axel'),
    ('TM123', 'Psychic Noise'),
    ('TM124', 'Terrain Pulse'),
    ('TM125', 'Steel Roller'),
]

GEN5_EVO_METHODS = {
    1: 'friendship',
    2: 'friendship_day',
    3: 'friendship_night',
    4: 'level',
    5: 'trade',
    6: 'trade_item',
    7: 'trade_species',
    8: 'item',
    9: 'level_atk_gt_def',
    10: 'level_atk_eq_def',
    11: 'level_def_gt_atk',
    12: 'level_silcoon',
    13: 'level_cascoon',
    14: 'level_ninjask',
    15: 'level_shedinja',
    16: 'beauty',
    17: 'item_male',
    18: 'item_female',
    19: 'level_item_day',
    20: 'level_item_night',
    21: 'level_move',
    22: 'level_party_species',
    23: 'level_male',
    24: 'level_female',
    25: 'level_magnetic',
    26: 'level_moss_rock',
    27: 'level_ice_rock',
}


def get_hack_id(conn: sqlite3.Connection, slug: str) -> int:
    row = conn.execute('SELECT id FROM hacks WHERE slug = ?', (slug,)).fetchone()
    if not row:
        raise RuntimeError(f'Hack {slug} not found in DB!')
    return row[0]


def clear_hack_movepools(conn: sqlite3.Connection, hack_id: int) -> None:
    conn.execute('DELETE FROM pokemon_learnsets WHERE hack_id = ?', (hack_id,))
    conn.execute('DELETE FROM pokemon_evolutions WHERE hack_id = ?', (hack_id,))


def parse_gen5_levelup(raw: bytes, moves: list[str]) -> list[tuple[int, str]]:
    out = []
    for off in range(0, len(raw) - 3, 4):
        mid, lv = struct.unpack_from('<HH', raw, off)
        if mid == 0xFFFF and lv == 0xFFFF:
            break
        if mid > 0:
            out.append((lv, safe_get(moves, mid, 'Move#')))
    return out


def parse_gen5_eggs(raw: bytes, moves: list[str]) -> list[str]:
    if len(raw) < 2:
        return []
    cnt = struct.unpack_from('<H', raw, 0)[0]
    if 2 + cnt * 2 > len(raw):
        return []
    return [safe_get(moves, m, 'Move#') for m in struct.unpack_from(f'<{cnt}H', raw, 2) if m > 0]


def get_gen5_tm_move_names(rom: ndspy.rom.NintendoDSRom, moves: list[str]) -> list[tuple[str, str]]:
    """Read the 101 TM/HM move entries (TM01..92, HM01..06, TM93..95) from BW2 ARM9 0x8CCB0."""
    try:
        arm9 = ndspy.codeCompression.decompress(rom.arm9)
    except ValueError:
        arm9 = rom.arm9
    # Locate offset 0x8CCB0 in vanilla/Cascade W2; in BB2 ARM9 may be relocated so search standard signature
    pos = arm9.find(struct.pack('<5H', 468, 337, 473, 347, 46))
    if pos < 0:
        pos = 0x8CCB0
    raw_ids = struct.unpack_from('<101H', arm9, pos)
    # Reorder into bit order of a/0/1/6 bytes 0x28..0x34:
    # bits 0..91 = TM01..TM92 (raw_ids[0..91])
    # bits 92..94 = TM93..TM95 (raw_ids[98..100])
    # bits 95..100 = HM01..HM06 (raw_ids[92..97])
    ordered = []
    for i in range(92):
        ordered.append((f'TM{i+1:02d}', safe_get(moves, raw_ids[i], 'Move#')))
    for i in range(3):
        ordered.append((f'TM{93+i:02d}', safe_get(moves, raw_ids[98 + i], 'Move#')))
    for i in range(6):
        ordered.append((f'HM{i+1:02d}', safe_get(moves, raw_ids[92 + i], 'Move#')))
    return ordered


def ingest_nds_movepools(conn: sqlite3.Connection, slug: str, rom_path: str, ref_rom_path: str | None, is_bb2: bool):
    hack_id = get_hack_id(conn, slug)
    clear_hack_movepools(conn, hack_id)

    rom = ndspy.rom.NintendoDSRom.fromFile(rom_path)
    txt = ndspy.narc.NARC(rom.getFileByName('a/0/0/2'))
    sp_names = decode_gen5_text(txt.files[90])
    moves = decode_gen5_text(txt.files[403])
    items = decode_gen5_text(txt.files[64])

    pers = ndspy.narc.NARC(rom.getFileByName('a/0/1/6'))
    lvlup = ndspy.narc.NARC(rom.getFileByName('a/0/1/8'))
    evos = ndspy.narc.NARC(rom.getFileByName('a/0/1/9'))
    eggs = ndspy.narc.NARC(rom.getFileByName('a/1/2/4'))

    tm_list = get_gen5_tm_move_names(rom, moves)

    tml1 = None
    if is_bb2:
        n025 = ndspy.narc.NARC(rom.getFileByName('a/0/2/5'))
        tml1 = n025.files[1687] if len(n025.files) > 1687 and n025.files[1687][:4] == b'TML1' else n025.files[1535]

    # Optional reference ROM for is_changed_from_vanilla detection
    ref_pers = ref_lvlup = ref_eggs = ref_tm_list = None
    ref_moves = moves
    if ref_rom_path and os.path.exists(ref_rom_path):
        rrom = ndspy.rom.NintendoDSRom.fromFile(ref_rom_path)
        rtxt = ndspy.narc.NARC(rrom.getFileByName('a/0/0/2'))
        ref_moves = decode_gen5_text(rtxt.files[403])
        ref_pers = ndspy.narc.NARC(rrom.getFileByName('a/0/1/6'))
        ref_lvlup = ndspy.narc.NARC(rrom.getFileByName('a/0/1/8'))
        ref_eggs = ndspy.narc.NARC(rrom.getFileByName('a/1/2/4'))
        ref_tm_list = tm_list if is_bb2 else get_gen5_tm_move_names(rrom, ref_moves)

    max_sp = min(len(pers.files), len(sp_names))
    if not is_bb2:
        max_sp = min(max_sp, 650)

    ls_rows = []
    evo_rows = []

    for sid in range(1, max_sp):
        if is_bb2 and 650 <= sid <= 684:
            continue  # Skip Pokestar Studios placeholder entries
        sname = sp_names[sid].strip()
        if not sname or sname.startswith('---') or sname == '?????':
            continue
        p = pers.files[sid]
        if len(p) < 76 or (p[0] == 0 and p[1] == 0 and p[2] == 0):
            continue

        # Reference sets for diffing
        ref_lu_set = set()
        ref_tm_set = set()
        ref_egg_set = set()
        if ref_pers and sid < len(ref_pers.files):
            if sid < len(ref_lvlup.files):
                ref_lu_set = set(parse_gen5_levelup(ref_lvlup.files[sid], ref_moves))
            rp = ref_pers.files[sid]
            for bit, (code, mv) in enumerate(ref_tm_list):
                if rp[0x28 + (bit // 8)] & (1 << (bit % 8)):
                    ref_tm_set.add(mv)
            if sid < len(ref_eggs.files):
                ref_egg_set = set(parse_gen5_eggs(ref_eggs.files[sid], ref_moves))

        # 1. Level-up + Evo moves
        if sid < len(lvlup.files):
            for lv, mv in parse_gen5_levelup(lvlup.files[sid], moves):
                method = 'evo' if lv == 0 else 'level_up'
                chg = 1 if (ref_pers and (lv, mv) not in ref_lu_set) else 0
                ls_rows.append((hack_id, sname, '', mv, method, lv, '', chg))

        # 2. TM01..TM95 + HM01..HM06 (a/0/1/6 bytes 0x28..0x34)
        for bit, (code, mv) in enumerate(tm_list):
            if p[0x28 + (bit // 8)] & (1 << (bit % 8)):
                mtype = 'hm' if code.startswith('HM') else 'tm'
                chg = 1 if (ref_pers and mv not in ref_tm_set) else 0
                ls_rows.append((hack_id, sname, '', mv, mtype, None, code, chg))

        # 3. BB2 extra TMs (a/0/2/5[1687] TML1; fallback [1535] on v1.0.x ROMs)
        if tml1 is not None and tml1[:4] == b'TML1':
            tml_entries, tml_stride = struct.unpack_from('<HH', tml1, 4)
            if sid < tml_entries and (sid >> 3) < tml_stride:
                for r, (code, mv) in enumerate(BB2_EXTRA_TMS):
                    off = 8 + r * tml_stride + (sid >> 3)
                    if off < len(tml1) and (tml1[off] & (1 << (sid & 7))):
                        chg = 1 if r >= 24 else 0
                        ls_rows.append((hack_id, sname, '', mv, 'tm', None, code, chg))

        # 4. BW2 Move Tutors (a/0/1/6 bytes 0x38..0x4B)
        for bit, (place, mv) in BW2_TUTOR_BITS.items():
            if p[0x38 + (bit // 8)] & (1 << (bit % 8)):
                chg = 0
                if ref_pers and sid < len(ref_pers.files):
                    if not (ref_pers.files[sid][0x38 + (bit // 8)] & (1 << (bit % 8))):
                        chg = 1
                ls_rows.append((hack_id, sname, '', mv, 'tutor', None, place, chg))

        # 5. Egg moves (a/1/2/4)
        if sid < len(eggs.files):
            for mv in parse_gen5_eggs(eggs.files[sid], moves):
                chg = 1 if (ref_pers and mv not in ref_egg_set) else 0
                ls_rows.append((hack_id, sname, '', mv, 'egg', None, 'Egg', chg))

        # 6. Evolutions (a/0/1/9: 7 slots * 6 bytes = 42 bytes)
        if sid < len(evos.files) and len(evos.files[sid]) >= 42:
            eraw = evos.files[sid]
            for slot in range(7):
                emeth, eparam, etarget = struct.unpack_from('<HHH', eraw, slot * 6)
                if emeth == 0 or etarget == 0 or etarget >= len(sp_names):
                    continue
                tname = sp_names[etarget].strip()
                if not tname:
                    continue
                mstr = GEN5_EVO_METHODS.get(emeth, f'method_{emeth}')
                if emeth in (6, 8, 17, 18, 19, 20):
                    pstr = safe_get(items, eparam, 'Item#')
                elif emeth == 21:
                    pstr = safe_get(moves, eparam, 'Move#')
                elif emeth in (7, 22):
                    pstr = safe_get(sp_names, eparam, 'Sp#')
                else:
                    pstr = str(eparam)
                evo_rows.append((hack_id, sname, '', tname, '', mstr, pstr))

    conn.executemany(
        '''INSERT INTO pokemon_learnsets
           (hack_id, species_name, form_name, move_name, learn_method, learn_level, source_code, is_changed_from_vanilla)
           VALUES (?,?,?,?,?,?,?,?)''',
        ls_rows,
    )
    conn.executemany(
        '''INSERT INTO pokemon_evolutions
           (hack_id, from_species, from_form, to_species, to_form, evo_method, evo_param)
           VALUES (?,?,?,?,?,?,?)''',
        evo_rows,
    )
    conn.commit()
    print(f'[{slug}] movepools={len(ls_rows):,} rows | evolutions={len(evo_rows):,} rows')


def ingest_legacy_json_movepools(conn: sqlite3.Connection, slug: str, json_path: str):
    hack_id = get_hack_id(conn, slug)
    clear_hack_movepools(conn, hack_id)

    with open(json_path) as f:
        data = json.load(f)

    ls_rows = []
    evo_rows = []

    for p in data.get('pokedex', []):
        sname = p['name']
        fname = p.get('formName') or ''
        v = p.get('vanilla') or {}

        # Reference vanilla sets when available
        v_lu = None
        if 'levelUpMoves' in v and isinstance(v['levelUpMoves'], list):
            v_lu = {(e.get('level'), e['move']['name']) for e in v['levelUpMoves'] if e.get('move')}
        v_tm = None
        if 'machineMoves' in v and isinstance(v['machineMoves'], list):
            v_tm = {e['move']['name'] for e in v['machineMoves'] if e.get('move')}
        v_egg = None
        if 'eggMoves' in v and isinstance(v['eggMoves'], list):
            v_egg = {e['name'] for e in v['eggMoves'] if isinstance(e, dict) and 'name' in e}
        v_tut = None
        if 'tutorMoves' in v and isinstance(v['tutorMoves'], list):
            v_tut = {e['name'] for e in v['tutorMoves'] if isinstance(e, dict) and 'name' in e}

        for e in p.get('levelUpMoves') or []:
            mv = e['move']['name']
            lv = e.get('level', 1)
            method = 'evo' if lv == 0 else 'level_up'
            chg = 1 if (v_lu is not None and (lv, mv) not in v_lu) else 0
            ls_rows.append((hack_id, sname, fname, mv, method, lv, '', chg))

        for e in p.get('machineMoves') or []:
            mv = e['move']['name']
            lbl = e.get('label') or f"{e.get('kind','TM')}{e.get('number',0):02d}"
            mtype = 'hm' if lbl.upper().startswith('HM') else 'tm'
            chg = 1 if (v_tm is not None and mv not in v_tm) else 0
            ls_rows.append((hack_id, sname, fname, mv, mtype, None, lbl, chg))

        for e in p.get('tutorMoves') or []:
            mv = e['name'] if isinstance(e, dict) else str(e)
            chg = 1 if (v_tut is not None and mv not in v_tut) else 0
            ls_rows.append((hack_id, sname, fname, mv, 'tutor', None, 'Tutor', chg))

        for e in p.get('eggMoves') or []:
            mv = e['name'] if isinstance(e, dict) else str(e)
            chg = 1 if (v_egg is not None and mv not in v_egg) else 0
            ls_rows.append((hack_id, sname, fname, mv, 'egg', None, 'Egg', chg))

        for ev in p.get('evolutions') or []:
            to_sp = ev.get('targetName') or ev.get('toName') or (ev.get('target', {}) if isinstance(ev.get('target'), dict) else {}).get('name') or str(ev.get('target', ''))
            if to_sp:
                emeth = str(ev.get('method') or ev.get('kind') or ev.get('trigger') or '')
                eparam = str(ev.get('level') or ev.get('item') or ev.get('condition') or ev.get('requirement') or '')
                evo_rows.append((hack_id, sname, fname, to_sp, '', emeth, eparam))

    conn.executemany(
        '''INSERT INTO pokemon_learnsets
           (hack_id, species_name, form_name, move_name, learn_method, learn_level, source_code, is_changed_from_vanilla)
           VALUES (?,?,?,?,?,?,?,?)''',
        ls_rows,
    )
    conn.executemany(
        '''INSERT INTO pokemon_evolutions
           (hack_id, from_species, from_form, to_species, to_form, evo_method, evo_param)
           VALUES (?,?,?,?,?,?,?)''',
        evo_rows,
    )
    conn.commit()
    print(f'[{slug}] movepools={len(ls_rows):,} rows | evolutions={len(evo_rows):,} rows')


def ingest_radical_red_movepools(conn: sqlite3.Connection):
    hack_id = get_hack_id(conn, 'radical_red_4_1')
    clear_hack_movepools(conn, hack_id)

    with open('research/sources/radical_red_4_1_data.pydict') as f:
        rr = ast.literal_eval(f.read())

    moves = {int(k): v['name'] for k, v in rr['moves'].items()}
    species = {int(k): v for k, v in rr['species'].items()}
    tm_moves = {int(k): moves.get(int(v), f'Move#{v}') for k, v in rr['tmMoves'].items()}
    tutor_moves = {int(k): moves.get(int(v), f'Move#{v}') for k, v in rr['tutorMoves'].items()}

    ls_rows = []
    evo_rows = []
    for sid, sp in species.items():
        sname = sp.get('name', '').strip()
        if not sname or sname == 'None':
            continue
        for mid, lv in sp.get('levelupMoves') or []:
            mv = moves.get(int(mid))
            if mv:
                method = 'evo' if lv == 0 else 'level_up'
                ls_rows.append((hack_id, sname, '', mv, method, int(lv), '', 0))
        for tidx in sp.get('tmMoves') or []:
            mv = tm_moves.get(int(tidx))
            if mv:
                ls_rows.append((hack_id, sname, '', mv, 'tm', None, f'TM{int(tidx)+1:03d}', 0))
        for tidx in sp.get('tutorMoves') or []:
            mv = tutor_moves.get(int(tidx))
            if mv:
                ls_rows.append((hack_id, sname, '', mv, 'tutor', None, 'RR Tutor', 0))
        for mid in sp.get('eggMoves') or []:
            mv = moves.get(int(mid))
            if mv:
                ls_rows.append((hack_id, sname, '', mv, 'egg', None, 'Egg', 0))
        for ev in sp.get('evolutions') or []:
            if isinstance(ev, list) and len(ev) >= 3:
                # [method, param, target_species_id, ...]
                t_sp = species.get(int(ev[2]), {}).get('name', '')
                if t_sp:
                    evo_rows.append((hack_id, sname, '', t_sp, '', str(ev[0]), str(ev[1])))

    conn.executemany(
        '''INSERT INTO pokemon_learnsets
           (hack_id, species_name, form_name, move_name, learn_method, learn_level, source_code, is_changed_from_vanilla)
           VALUES (?,?,?,?,?,?,?,?)''',
        ls_rows,
    )
    conn.executemany(
        '''INSERT INTO pokemon_evolutions
           (hack_id, from_species, from_form, to_species, to_form, evo_method, evo_param)
           VALUES (?,?,?,?,?,?,?)''',
        evo_rows,
    )
    conn.commit()
    print(f'[radical_red_4_1] movepools={len(ls_rows):,} rows | evolutions={len(evo_rows):,} rows')


def main():
    init_db()
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    try:
        ingest_nds_movepools(conn, 'bb2_v10_definitive', BB2_ENH_PATH, BB2_BASE_PATH, is_bb2=True)
        ingest_nds_movepools(conn, 'cascade_white_2', CW2_PATH, VANILLA_W2_PATH, is_bb2=False)
        for slug in ('yellow_legacy', 'crystal_legacy', 'emerald_legacy', 'xy_legacy'):
            ingest_legacy_json_movepools(conn, slug, f'research/sources/{slug}_game_data.json')
        ingest_radical_red_movepools(conn)

        tot_ls = conn.execute('SELECT COUNT(*) FROM pokemon_learnsets').fetchone()[0]
        tot_ev = conn.execute('SELECT COUNT(*) FROM pokemon_evolutions').fetchone()[0]
        print(f'\nTOTAL pokemon_learnsets = {tot_ls:,} | pokemon_evolutions = {tot_ev:,}')
    finally:
        conn.close()


if __name__ == '__main__':
    main()
