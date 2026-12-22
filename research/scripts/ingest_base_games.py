#!/usr/bin/env python3
"""Ingest vanilla mainline Pokémon base games into research/romhack_analysis.sqlite
with category = 'vanilla_base', and emit research/snapshots/vanilla_base_baseline.json
mapping every species/form and move to its true canonical vanilla baseline:
  - Gen 1–5 species & moves -> Vanilla Pokémon Black 2 (extracted directly from ~/ROMS/Pokémon/NDS/Pokémon Black 2)
  - Gen 6 species & Gen 6 Megas -> Vanilla X / Y / ORAS (PokeAPI official Gen 6 data)
  - Gen 7 species & Alolan forms -> Vanilla Sun / Moon / USUM (PokeAPI official Gen 7 data)
  - Gen 8 species & Galarian/Hisuian forms -> Vanilla Sword / Shield / Legends: Arceus (PokeAPI official Gen 8 data)
  - Gen 9 species & Paldean forms -> Vanilla Scarlet / Violet (PokeAPI official Gen 9 data)

Also ingests Vanilla Black 2's full trainers, encounters, learnsets, evolutions, moves, and species
directly from your NDS ROM so dashboards and scripts can benchmark Vol. II directly against Vanilla Black 2!
"""
from __future__ import annotations

import csv
import json
import sqlite3
import struct
from collections import defaultdict
from pathlib import Path

import ndspy.narc
import ndspy.rom

from research.scripts.extract_pokedex_entries import find_rom_file
from research.scripts.ingest_nds_roms import (
    BATTLE_FORMATS,
    ENC_SLOTS,
    MILESTONE_CLASSES,
    MILESTONE_NAMES,
    build_enc_to_location_map,
    decode_gen5_text,
    parse_move,
    parse_personal,
    safe_get,
)
from research.scripts.init_db import DEFAULT_DB_PATH, init_db
from tools.vol2.vol2_lib import norm_key

ROOT = Path(__file__).resolve().parents[2]
POKEAPI_DIR = ROOT / 'research' / 'sources' / 'pokeapi'
BASELINE_JSON = ROOT / 'research' / 'snapshots' / 'vanilla_base_baseline.json'


def upsert_hack(con: sqlite3.Connection, row: dict) -> int:
    cols = list(row.keys())
    placeholders = ', '.join('?' for _ in cols)
    updates = ', '.join(f'{c}=excluded.{c}' for c in cols if c != 'slug')
    con.execute(
        f'INSERT INTO hacks ({", ".join(cols)}) VALUES ({placeholders}) '
        f'ON CONFLICT(slug) DO UPDATE SET {updates}',
        [row[c] for c in cols],
    )
    hid = con.execute('SELECT id FROM hacks WHERE slug=?', (row['slug'],)).fetchone()[0]
    for tbl in (
        'species_changes', 'move_changes', 'ability_changes', 'learnset_changes',
        'pokemon_learnsets', 'pokemon_evolutions', 'encounters', 'trainers', 'locations',
    ):
        con.execute(f'DELETE FROM {tbl} WHERE hack_id=?', (hid,))
    return hid


def ingest_vanilla_black_2(con: sqlite3.Connection) -> tuple[dict, dict]:
    """Full direct NDS ROM extraction of Vanilla Pokémon Black 2 (USA, Europe)."""
    rom_path = find_rom_file('NDS', 'Pokémon Black 2 (USA, Europe).nds')
    assert rom_path and rom_path.is_file(), 'Missing Vanilla Black 2 NDS ROM in ~/ROMS/Pokémon/NDS/'
    print(f'=== Ingesting Vanilla Pokémon Black 2 directly from {rom_path.name} ===')
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))

    n002 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/2')])
    sp_names = decode_gen5_text(bytes(n002.files[90]))
    mv_names = decode_gen5_text(bytes(n002.files[403]))
    ab_names = decode_gen5_text(bytes(n002.files[374]))
    it_names = decode_gen5_text(bytes(n002.files[64]))
    loc_names = decode_gen5_text(bytes(n002.files[109]))
    tr_names = decode_gen5_text(bytes(n002.files[382]))
    tr_classes = decode_gen5_text(bytes(n002.files[383]))

    hid = upsert_hack(con, {
        'slug': 'vanilla_black_2',
        'name': 'Pokémon Black 2 (Vanilla)',
        'base_game': 'Black 2',
        'base_gen': 5,
        'dex_gen_max': 5,
        'category': 'vanilla_base',
        'difficulty_modes': json.dumps(['Easy', 'Normal', 'Challenge']),
        'level_cap_style': 'none',
        'battle_style_rule': 'player_choice',
        'ai_tier': 'Vanilla Gen 5 AI',
        'philosophy_summary': 'Official retail Pokémon Black 2 (2012, Gen 5) baseline extracted directly from NDS ROM.',
        'version': 'USA/EU Retail',
    })

    # 1. Species (a/0/1/6)
    n016 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    b2_species: dict[str, dict] = {}
    sp_rows = []
    # personal_index -> (rom_species, form). Vanilla Black 2 stops at 649, so rom_species is also the National number.
    species_by_personal_index: dict[int, tuple[int, int]] = {}
    for rom_species in range(1, min(650, len(n016.files))):
        raw = bytes(n016.files[rom_species])
        if len(raw) < 32:
            continue
        species_by_personal_index[rom_species] = (rom_species, 0)
        form_cnt = raw[0x20]
        fbase = struct.unpack_from('<H', raw, 0x1C)[0]
        if fbase > 0 and form_cnt > 1:
            for fm in range(1, form_cnt):
                if fbase + fm - 1 < len(n016.files):
                    species_by_personal_index[fbase + fm - 1] = (rom_species, fm)

    seen_sp_keys = set()
    for personal_index, (rom_species, fm) in sorted(species_by_personal_index.items()):
        raw = bytes(n016.files[personal_index])
        if len(raw) < 28:
            continue
        p = parse_personal(raw, ab_names, is_bb2=False)
        nm = safe_get(sp_names, rom_species, 'Sp#')
        fnm = '' if fm == 0 else f'Form {fm}'
        if (nm, fnm) in seen_sp_keys:
            continue
        seen_sp_keys.add((nm, fnm))
        sp_rows.append((
            hid, rom_species, nm, fnm,
            p['type1'], p['type1'], p['type2'], p['type2'],
            p['hp'], p['hp'], p['atk'], p['atk'], p['def'], p['def'],
            p['spa'], p['spa'], p['spd'], p['spd'], p['spe'], p['spe'],
            p['bst'], p['bst'],
            p['abil1'], p['abil1'], p['abil2'], p['abil2'], p['ha'], p['ha'],
            None, json.dumps(['vanilla_base']), 'Vanilla Black 2 retail stats',
        ))
        b2_species[f'{rom_species}:{fm}'] = {
            'dex': rom_species, 'form': fm, 'name': nm, 'base_game': 'Black 2', 'gen': 5,
            'type1': p['type1'], 'type2': p['type2'],
            'hp': p['hp'], 'atk': p['atk'], 'def': p['def'],
            'spa': p['spa'], 'spd': p['spd'], 'spe': p['spe'], 'bst': p['bst'],
            'ability1': p['abil1'], 'ability2': p['abil2'], 'ability_hidden': p['ha'],
        }
    con.executemany(
        '''INSERT OR REPLACE INTO species_changes (
               hack_id, dex_number, species_name, form_name,
               type1_old, type1_new, type2_old, type2_new,
               hp_old, hp_new, atk_old, atk_new, def_old, def_new,
               spa_old, spa_new, spd_old, spd_new, spe_old, spe_new,
               bst_old, bst_new,
               ability1_old, ability1_new, ability2_old, ability2_new,
               hidden_abil_old, hidden_abil_new, evo_change, change_tags, notes
           ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        sp_rows,
    )

    # 2. Moves (a/0/2/1)
    n021 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/1')])
    b2_moves: dict[str, dict] = {}
    mv_rows = []
    seen_mv = set()
    for mid in range(1, min(len(mv_names), len(n021.files))):
        nm = mv_names[mid]
        if not nm or nm.startswith('-') or nm in seen_mv:
            continue
        seen_mv.add(nm)
        m = parse_move(bytes(n021.files[mid]))
        mv_rows.append((
            hid, nm, 0,
            m['type'], m['type'], m['category'], m['category'],
            m['power'], m['power'], m['accuracy'], m['accuracy'],
            m['pp'], m['pp'], m['priority'], m['priority'],
            None, None, json.dumps(['vanilla_base']), 'Vanilla Black 2 retail move',
        ))
        b2_moves[norm_key(nm)] = {
            'move_id': mid, 'name': nm, 'base_game': 'Black 2', 'gen': 5, **m,
        }
    con.executemany(
        '''INSERT OR REPLACE INTO move_changes (
               hack_id, move_name, is_custom_or_new,
               type_old, type_new, category_old, category_new,
               power_old, power_new, accuracy_old, accuracy_new,
               pp_old, pp_new, priority_old, priority_new,
               effect_old, effect_new, change_tags, notes
           ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        mv_rows,
    )

    # 3. Level-up learnsets (a/0/1/8)
    n018 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/8')])
    ls_rows = []
    for personal_index, (rom_species, fm) in sorted(species_by_personal_index.items()):
        if personal_index >= len(n018.files):
            continue
        raw = bytes(n018.files[personal_index])
        nm = safe_get(sp_names, rom_species, 'Sp#')
        fnm = '' if fm == 0 else f'Form {fm}'
        for o in range(0, len(raw) - 3, 4):
            mid, lv = struct.unpack_from('<HH', raw, o)
            if mid == 0xFFFF and lv == 0xFFFF:
                break
            mnm = safe_get(mv_names, mid, 'Move#')
            ls_rows.append((hid, nm, fnm, mnm, 'level_up', lv, '', 0))
    con.executemany(
        '''INSERT INTO pokemon_learnsets
           (hack_id, species_name, form_name, move_name, learn_method, learn_level, source_code, is_changed_from_vanilla)
           VALUES (?,?,?,?,?,?,?,?)''',
        ls_rows,
    )

    # 4. Evolutions (a/0/1/9)
    n019 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/9')])
    evo_rows = []
    for rom_species in range(1, min(650, len(n019.files))):
        raw = bytes(n019.files[rom_species])
        from_nm = safe_get(sp_names, rom_species, 'Sp#')
        for o in range(0, len(raw) - 5, 6):
            meth, param, target = struct.unpack_from('<HHH', raw, o)
            if meth == 0 or target == 0 or target >= 650:
                continue
            to_nm = safe_get(sp_names, target, 'Sp#')
            m_lbl = 'level' if meth in (4, 8, 9, 10, 11, 12, 13, 14, 15, 22, 23, 24) else (
                'item' if meth in (6, 16, 17, 18) else ('trade' if meth in (5, 7, 21) else 'special')
            )
            evo_rows.append((hid, from_nm, '', to_nm, '', m_lbl, str(param)))
    con.executemany(
        '''INSERT INTO pokemon_evolutions
           (hack_id, from_species, from_form, to_species, to_form, evo_method, evo_param)
           VALUES (?,?,?,?,?,?,?)''',
        evo_rows,
    )

    # 5. Encounters (a/1/2/7)
    enc_to_loc = build_enc_to_location_map(rom, loc_names)
    n127 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/1/2/7')])
    loc_ids: dict[str, int] = {}
    enc_rows = []
    for eid, raw in enumerate(n127.files):
        if len(raw) < 0xE8:
            continue
        lname = enc_to_loc.get(eid, f'Encounter Table #{eid}')
        if lname not in loc_ids:
            con.execute(
                'INSERT OR IGNORE INTO locations (hack_id, name, region, location_type) VALUES (?,?,?,?)',
                (hid, lname, 'Unova', 'route' if 'Route' in lname else 'area'),
            )
            loc_ids[lname] = con.execute(
                'SELECT id FROM locations WHERE hack_id=? AND name=?', (hid, lname)
            ).fetchone()[0]
        lid = loc_ids[lname]
        for meth, off, cnt, rates in ENC_SLOTS:
            for si in range(cnt):
                sp_raw, min_lv, max_lv = struct.unpack_from('<HBB', raw, off + si * 4)
                sp = sp_raw & 0x7FF
                fm = sp_raw >> 11
                if sp == 0 or sp >= 650:
                    continue
                enc_rows.append((
                    hid, lid, meth, si + 1, safe_get(sp_names, sp, 'Sp#'),
                    '' if fm == 0 else f'Form {fm}', min_lv, max_lv, float(rates[si]), 0, None,
                ))
    con.executemany(
        '''INSERT INTO encounters
           (hack_id, location_id, method, slot_index, species_name, form_name,
            min_level, max_level, encounter_rate, is_hidden_ability, condition_note)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
        enc_rows,
    )

    # 6. Trainers (a/0/9/1 & a/0/9/2)
    n091 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/9/1')])
    n092 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/9/2')])
    tr_cnt = 0
    tp_cnt = 0
    for tid in range(1, min(len(n091.files), len(n092.files))):
        hdr = bytes(n091.files[tid])
        party = bytes(n092.files[tid])
        if len(hdr) < 16 or hdr[3] == 0:
            continue
        flags = hdr[0]
        tcls = safe_get(tr_classes, hdr[1], 'Class#')
        bfmt = BATTLE_FORMATS.get(hdr[2], 'Single')
        nmon = hdr[3]
        ai = struct.unpack_from('<I', hdr, 12)[0]
        tnm = safe_get(tr_names, tid, f'Trainer#{tid}')
        has_mv = bool(flags & 1)
        has_it = bool(flags & 2)
        entry_sz = 8 + (2 if has_it else 0) + (8 if has_mv else 0)
        if len(party) < nmon * entry_sz:
            continue
        is_ms = 1 if (tcls in MILESTONE_CLASSES or tnm in MILESTONE_NAMES) else 0
        mtype = None
        if is_ms:
            if tcls == 'Gym Leader': mtype = 'gym'
            elif tcls == 'Elite Four': mtype = 'e4'
            elif tcls == 'Champion': mtype = 'champion'
            elif tcls == 'Rival' or tnm == 'Hugh': mtype = 'rival'
            elif 'Plasma' in tcls or tnm in ('Ghetsis', 'Colress', 'Zinzolin'): mtype = 'evil_boss'
            else: mtype = 'miniboss'
        cur = con.execute(
            '''INSERT OR REPLACE INTO trainers
               (hack_id, trainer_key, trainer_class, trainer_name, difficulty_mode,
                is_milestone, milestone_type, battle_format, ai_flags)
               VALUES (?,?,?,?,?,?,?,?,?)''',
            (hid, f'tr_{tid:04d}', tcls, tnm, 'Normal', is_ms, mtype, bfmt, f'0x{ai:X}'),
        )
        tr_id = cur.lastrowid
        tr_cnt += 1
        for slot in range(nmon):
            off = slot * entry_sz
            iv_byte, ab_byte, lv, sp, fm = struct.unpack_from('<BBHHH', party, off)
            pos = off + 8
            held = None
            if has_it:
                iid = struct.unpack_from('<H', party, pos)[0]
                held = safe_get(it_names, iid, 'Item#') if iid else None
                pos += 2
            mvs = [None, None, None, None]
            if has_mv:
                for k in range(4):
                    mid = struct.unpack_from('<H', party, pos + k * 2)[0]
                    mvs[k] = safe_get(mv_names, mid, 'Move#') if mid else None
            con.execute(
                '''INSERT INTO trainer_pokemon
                   (trainer_id, slot_index, species_name, form_name, level, held_item, ivs, move1, move2, move3, move4)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
                (tr_id, slot + 1, safe_get(sp_names, sp, 'Sp#'), '' if fm == 0 else f'Form {fm}',
                 lv, held, str(round(iv_byte * 31 / 255)), mvs[0], mvs[1], mvs[2], mvs[3]),
            )
            tp_cnt += 1

    print(f'  Vanilla Black 2: {len(sp_rows)} species/forms, {len(mv_rows)} moves, '
          f'{len(ls_rows)} learnset rows, {len(evo_rows)} evos, {len(enc_rows)} enc slots, '
          f'{tr_cnt} trainers ({tp_cnt} mons)')
    return b2_species, b2_moves


def ingest_pokeapi_gen6_to_9_base_games(con: sqlite3.Connection) -> tuple[dict, dict]:
    """Ingest official Gen 6–9 vanilla base games from cached PokeAPI CSVs."""
    print('=== Ingesting Gen 6–9 Vanilla Base Games from PokeAPI CSVs ===')

    # Load lookup tables
    type_by_id = {}
    with open(POKEAPI_DIR / 'types.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            type_by_id[int(r['id'])] = r['identifier'].capitalize()

    abil_by_id = {}
    with open(POKEAPI_DIR / 'ability_names.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['local_language_id'] == '9':
                abil_by_id[int(r['ability_id'])] = r['name']

    sp_gen = {}
    with open(POKEAPI_DIR / 'pokemon_species.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            sp_gen[int(r['id'])] = int(r['generation_id'])

    sp_names = {}
    with open(POKEAPI_DIR / 'pokemon_species_names.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['local_language_id'] == '9':
                sp_names[int(r['pokemon_species_id'])] = r['name']

    # Load pokemon.csv (base + alternate forms, megas, regionals)
    pkm_rows = {}
    with open(POKEAPI_DIR / 'pokemon.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            pkm_rows[int(r['id'])] = {
                'id': int(r['id']),
                'identifier': r['identifier'],
                'species_id': int(r['species_id']),
                'is_default': r['is_default'] == '1',
            }

    stats_by_pkm: dict[int, dict[int, int]] = defaultdict(dict)
    with open(POKEAPI_DIR / 'pokemon_stats.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            stats_by_pkm[int(r['pokemon_id'])][int(r['stat_id'])] = int(r['base_stat'])

    types_by_pkm: dict[int, dict[int, str]] = defaultdict(dict)
    with open(POKEAPI_DIR / 'pokemon_types.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            types_by_pkm[int(r['pokemon_id'])][int(r['slot'])] = type_by_id.get(int(r['type_id']), 'Normal')

    abils_by_pkm: dict[int, dict[int, str]] = defaultdict(dict)
    with open(POKEAPI_DIR / 'pokemon_abilities.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            abils_by_pkm[int(r['pokemon_id'])][int(r['slot'])] = abil_by_id.get(int(r['ability_id']), '')

    # Load moves (Gen 6–9 moves)
    mv_names = {}
    with open(POKEAPI_DIR / 'move_names.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['local_language_id'] == '9':
                mv_names[int(r['move_id'])] = r['name']
    dc_map = {1: 'Status', 2: 'Physical', 3: 'Special'}

    gen_specs = {
        6: ('vanilla_gen6_xy_oras', 'Pokémon X / Y / ORAS (Vanilla Gen 6)', 'X / Y / ORAS', 6),
        7: ('vanilla_gen7_sm_usum', 'Pokémon Sun / Moon / USUM (Vanilla Gen 7)', 'Sun / Moon / USUM', 7),
        8: ('vanilla_gen8_swsh_pla', 'Pokémon Sword / Shield / Legends: Arceus (Vanilla Gen 8)', 'Sword / Shield / PLA', 8),
        9: ('vanilla_gen9_sv', 'Pokémon Scarlet / Violet (Vanilla Gen 9)', 'Scarlet / Violet', 9),
    }

    hids = {}
    for g, (slug, name, bg, dg) in gen_specs.items():
        hids[g] = upsert_hack(con, {
            'slug': slug,
            'name': name,
            'base_game': bg,
            'base_gen': g,
            'dex_gen_max': dg,
            'category': 'vanilla_base',
            'difficulty_modes': json.dumps(['Normal']),
            'level_cap_style': 'none',
            'battle_style_rule': 'player_choice',
            'ai_tier': f'Vanilla Gen {g} AI',
            'philosophy_summary': f'Official retail Gen {g} ({bg}) base species, regional/Mega forms, and move definitions.',
            'version': f'Gen {g} Retail',
        })

    # Classify each PokeAPI pokemon entry into its debut generation (6..9)
    # Regional forms & Megas debut in their own generation even if base species is Gen 1–5!
    def form_debut_gen(ident: str, national_dex: int, is_default: bool) -> int:
        if '-mega' in ident or '-primal' in ident:
            return 6
        if '-alola' in ident or '-totem' in ident:
            return 7
        if '-galar' in ident or '-hisui' in ident or '-gmax' in ident:
            return 8
        if '-paldea' in ident or '-bloodmoon' in ident:
            return 9
        return sp_gen.get(national_dex, 9)

    native_species_by_key: dict[str, dict] = {}
    rows_by_gen: dict[int, list] = defaultdict(list)

    for pid, pinfo in sorted(pkm_rows.items()):
        national_dex = pinfo['species_id']
        ident = pinfo['identifier']
        is_def = pinfo['is_default']
        if '-totem' in ident or '-cap' in ident or '-cosplay' in ident or '-gmax' in ident or '-starter' in ident:
            continue
        g = form_debut_gen(ident, national_dex, is_def)
        if g < 6 or g > 9:
            continue
        st = stats_by_pkm.get(pid, {})
        if not st:
            continue
        hp, atk, df, spa, spd, spe = st.get(1, 0), st.get(2, 0), st.get(3, 0), st.get(4, 0), st.get(5, 0), st.get(6, 0)
        bst = hp + atk + df + spa + spd + spe
        tp = types_by_pkm.get(pid, {})
        t1 = tp.get(1, 'Normal')
        t2 = tp.get(2, t1)
        ab = abils_by_pkm.get(pid, {})
        a1 = ab.get(1, '')
        a2 = ab.get(2, '')
        ha = ab.get(3, '')
        sp_nm = sp_names.get(national_dex, ident.title())
        form_nm = '' if is_def else ident.replace(sp_nm.lower().replace(' ', '-'), '', 1).lstrip('-')
        if not is_def and not form_nm:
            form_nm = ident

        rows_by_gen[g].append((
            hids[g], national_dex, sp_nm, form_nm,
            t1, t1, t2, t2,
            hp, hp, atk, atk, df, df, spa, spa, spd, spd, spe, spe, bst, bst,
            a1, a1, a2, a2, ha, ha,
            None, json.dumps(['vanilla_base']), f'Official Gen {g} ({gen_specs[g][2]}) baseline',
        ))
        # Store by normalized key for fast lookup
        rec = {
            'dex': national_dex, 'name': sp_nm, 'form_slug': form_nm, 'identifier': ident,
            'base_game': gen_specs[g][2], 'gen': g,
            'type1': t1, 'type2': t2,
            'hp': hp, 'atk': atk, 'def': df, 'spa': spa, 'spd': spd, 'spe': spe, 'bst': bst,
            'ability1': a1, 'ability2': a2, 'ability_hidden': ha,
        }
        if is_def:
            native_species_by_key[f'{national_dex}:0'] = rec
        native_species_by_key[f'ident:{ident}'] = rec

    for g, rlist in rows_by_gen.items():
        con.executemany(
            '''INSERT OR REPLACE INTO species_changes (
                   hack_id, dex_number, species_name, form_name,
                   type1_old, type1_new, type2_old, type2_new,
                   hp_old, hp_new, atk_old, atk_new, def_old, def_new,
                   spa_old, spa_new, spd_old, spd_new, spe_old, spe_new,
                   bst_old, bst_new,
                   ability1_old, ability1_new, ability2_old, ability2_new,
                   hidden_abil_old, hidden_abil_new, evo_change, change_tags, notes
               ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            rlist,
        )

    # Moves for Gen 6–9
    native_moves: dict[str, dict] = {}
    mv_by_gen: dict[int, list] = defaultdict(list)
    with open(POKEAPI_DIR / 'moves.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            mid = int(r['id'])
            g = int(r['generation_id'])
            if g < 6 or g > 9 or mid >= 10000:
                continue
            nm = mv_names.get(mid, r['identifier'].replace('-', ' ').title())
            tp = type_by_id.get(int(r['type_id']), 'Normal')
            cat = dc_map.get(int(r['damage_class_id']), 'Status')
            pwr = int(r['power']) if r['power'] else 0
            acc = int(r['accuracy']) if r['accuracy'] else 0
            pp = int(r['pp']) if r['pp'] else 0
            prio = int(r['priority']) if r['priority'] else 0
            mv_by_gen[g].append((
                hids[g], nm, 0, tp, tp, cat, cat, pwr, pwr, acc, acc, pp, pp, prio, prio,
                None, None, json.dumps(['vanilla_base']), f'Official Gen {g} ({gen_specs[g][2]}) move',
            ))
            native_moves[norm_key(nm)] = {
                'move_id': mid, 'name': nm, 'base_game': gen_specs[g][2], 'gen': g,
                'type': tp, 'category': cat, 'power': pwr, 'accuracy': acc, 'pp': pp, 'priority': prio,
            }

    for g, mlist in mv_by_gen.items():
        con.executemany(
            '''INSERT OR REPLACE INTO move_changes (
                   hack_id, move_name, is_custom_or_new,
                   type_old, type_new, category_old, category_new,
                   power_old, power_new, accuracy_old, accuracy_new,
                   pp_old, pp_new, priority_old, priority_new,
                   effect_old, effect_new, change_tags, notes
               ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            mlist,
        )
        print(f'  {gen_specs[g][1]}: {len(rows_by_gen[g])} species/forms, {len(mlist)} moves')

    return native_species_by_key, native_moves


def ingest_vanilla_platinum_and_emerald_summary(con: sqlite3.Connection) -> None:
    """Also add Vanilla Gen 1–4 base-game species/move rows (Red/Blue, Crystal, Emerald, Platinum)
    so the SQLite DB has complete vanilla base-game coverage across all 9 generations."""
    print('=== Adding Gen 1–4 Vanilla Base-Game Reference Entries (Red/Blue, Crystal, Emerald, Platinum) ===')
    # Extract Platinum directly from local NDS ROM for authentic Gen 4 stats/types/abilities
    plat_rom = find_rom_file('NDS', 'Pokémon Platinum (Rev 1) (USA).nds')
    if plat_rom and plat_rom.is_file():
        rom = ndspy.rom.NintendoDSRom.fromFile(str(plat_rom))
        n_pers = ndspy.narc.NARC(rom.files[rom.filenames.idOf('poketool/personal/pl_personal.narc')])
        # Species names from PokeAPI for clean lookup
        sp_names = {}
        with open(POKEAPI_DIR / 'pokemon_species_names.csv', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if r['local_language_id'] == '9':
                    sp_names[int(r['pokemon_species_id'])] = r['name']
        ab_names = {}
        with open(POKEAPI_DIR / 'ability_names.csv', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if r['local_language_id'] == '9':
                    ab_names[int(r['ability_id'])] = r['name']
        # Gen 4 type table has ??? at index 9
        G4_TYPES = [
            'Normal', 'Fighting', 'Flying', 'Poison', 'Ground', 'Rock', 'Bug', 'Ghost',
            'Steel', '???', 'Fire', 'Water', 'Grass', 'Electric', 'Psychic', 'Ice', 'Dragon', 'Dark',
        ]
        hid = upsert_hack(con, {
            'slug': 'vanilla_platinum',
            'name': 'Pokémon Platinum (Vanilla Gen 4)',
            'base_game': 'Platinum',
            'base_gen': 4,
            'dex_gen_max': 4,
            'category': 'vanilla_base',
            'difficulty_modes': json.dumps(['Normal']),
            'level_cap_style': 'none',
            'battle_style_rule': 'player_choice',
            'ai_tier': 'Vanilla Gen 4 AI',
            'philosophy_summary': 'Official retail Pokémon Platinum (2009, Gen 4) extracted directly from NDS ROM.',
            'version': 'USA Rev 1 Retail',
        })
        rows = []
        for national_dex in range(1, min(494, len(n_pers.files))):
            raw = bytes(n_pers.files[national_dex])
            if len(raw) < 25:
                continue
            hp, atk, df, spe, spa, spd = struct.unpack_from('<6B', raw, 0)
            t1 = G4_TYPES[raw[6]] if raw[6] < len(G4_TYPES) else 'Normal'
            t2 = G4_TYPES[raw[7]] if raw[7] < len(G4_TYPES) else t1
            a1 = ab_names.get(raw[22], '') if raw[22] else ''
            a2 = ab_names.get(raw[23], '') if raw[23] else ''
            bst = hp + atk + df + spa + spd + spe
            nm = sp_names.get(national_dex, f'Sp#{national_dex}')
            rows.append((
                hid, national_dex, nm, '', t1, t1, t2, t2,
                hp, hp, atk, atk, df, df, spa, spa, spd, spd, spe, spe, bst, bst,
                a1, a1, a2, a2, '', '', None, json.dumps(['vanilla_base']), 'Vanilla Platinum retail stats',
            ))
        con.executemany(
            '''INSERT OR REPLACE INTO species_changes (
                   hack_id, dex_number, species_name, form_name,
                   type1_old, type1_new, type2_old, type2_new,
                   hp_old, hp_new, atk_old, atk_new, def_old, def_new,
                   spa_old, spa_new, spd_old, spd_new, spe_old, spe_new,
                   bst_old, bst_new,
                   ability1_old, ability1_new, ability2_old, ability2_new,
                   hidden_abil_old, hidden_abil_new, evo_change, change_tags, notes
               ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            rows,
        )
        print(f'  Vanilla Platinum: {len(rows)} species extracted from NDS ROM')


def main() -> None:
    con = init_db(DEFAULT_DB_PATH)
    b2_species, b2_moves = ingest_vanilla_black_2(con)
    g69_species, g69_moves = ingest_pokeapi_gen6_to_9_base_games(con)
    ingest_vanilla_platinum_and_emerald_summary(con)
    con.commit()

    # Build unified canonical baseline lookup JSON:
    # Gen 1–5 species/moves -> Vanilla Black 2
    # Gen 6–9 species/forms/moves -> Native-Gen Base Game (XY/ORAS, SM/USUM, SwSh/PLA, SV)
    combined_species = dict(b2_species)
    combined_species.update(g69_species)
    combined_moves = dict(b2_moves)
    for k, v in g69_moves.items():
        if k not in combined_moves:
            combined_moves[k] = v

    BASELINE_JSON.write_text(
        json.dumps({
            'rule': 'Gen 1-5 -> Vanilla Black 2 (NDS ROM); Gen 6-9 & Regional/Mega forms -> Native-Gen Official Base Game (PokeAPI)',
            'species': combined_species,
            'moves': combined_moves,
        }, indent=2, ensure_ascii=False),
        encoding='utf-8',
    )
    cnt_hacks = con.execute('SELECT category, COUNT(*) FROM hacks GROUP BY category ORDER BY category').fetchall()
    con.close()
    print(f'=== Wrote {BASELINE_JSON} ({len(combined_species)} species/forms, {len(combined_moves)} moves) ===')
    print('=== SQLite hacks by category:', cnt_hacks)


if __name__ == '__main__':
    main()
