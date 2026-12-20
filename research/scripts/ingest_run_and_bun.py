#!/usr/bin/env python3
"""
Ingest Pokemon Run & Bun (dekzeh/calc) into research/romhack_analysis.sqlite
from research/sources/run_and_bun/gen8_sets.js.
"""
import json
import re
import sqlite3
from collections import defaultdict

from research.scripts.init_db import DEFAULT_DB_PATH, init_db

MILESTONE_KEYWORDS = (
    'Leader ', 'Elite Four ', 'Champion ', 'Magma Leader', 'Aqua Leader',
    'Magma Admin', 'Aqua Admin', 'Rival ', 'Wally', 'May', 'Brendan',
    'Winstrate ', 'Steven', 'Juan', 'Wallace', 'Roxanne', 'Brawly',
    'Wattson', 'Flannery', 'Norman', 'Winona', 'Tate', 'Liza',
    'Maxie', 'Archie', 'Courtney', 'Tabitha', 'Matt', 'Shelly',
)


def parse_js_obj(path: str) -> dict:
    txt = open(path, encoding='utf-8', errors='ignore').read()
    # Strip var SETDEX_SS = ... ;
    txt = re.sub(r'^\s*var\s+\w+\s*=\s*', '', txt)
    txt = txt.strip().rstrip(';')
    # Remove trailing commas before } or ] and fix stray JS escapes (e.g. King\s Shield)
    txt = txt.replace("\\'", "'")
    txt = re.sub(r'\\([^"\\/bfnrtu])', r"'\1", txt)
    txt = re.sub(r',\s*([}\]])', r'\1', txt)
    return json.loads(txt)


def main():
    init_db()
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    data = parse_js_obj('research/sources/run_and_bun/gen8_sets.js')

    conn.execute('DELETE FROM hacks WHERE slug = ?', ('run_and_bun',))
    cur = conn.execute(
        '''INSERT INTO hacks
           (slug, name, base_game, base_gen, dex_gen_max, category, difficulty_modes,
            level_cap_style, battle_style_rule, ai_tier, source_url, philosophy_summary, version)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (
            'run_and_bun',
            'Pokemon Run & Bun',
            'Emerald',
            3,
            8,
            'difficulty',
            '["Hardcore"]',
            'hard_cap',
            'forced_set',
            'Fully documented deterministic scoring + max-roll switch-in AI (Croven/dekzeh)',
            'https://github.com/dekzeh/calc',
            'Zero-EV chess-puzzle difficulty hack: curated encounter economy, custom synergistic movesets on every route & boss trainer, forced Set, no bag items, hard caps, complete AI documentation.',
            '1.07',
        ),
    )
    hack_id = cur.lastrowid

    # Group sets by trainer name, ordered by index
    by_trainer = defaultdict(list)
    for species, sets in data.items():
        if not isinstance(sets, dict):
            continue
        for tname, info in sets.items():
            if not isinstance(info, dict):
                continue
            by_trainer[tname].append((info.get('index', 99999), species, info))

    tr_count = 0
    ms_count = 0
    mon_count = 0
    for tname, entries in sorted(by_trainer.items(), key=lambda kv: min(x[0] for x in kv[1])):
        entries.sort(key=lambda x: x[0])
        is_double = 'double' in tname.lower() or ' & ' in tname or 'twins' in tname.lower() or 'tate' in tname.lower()
        bfmt = 'Double' if is_double else 'Single'
        is_ms = 1 if any(k.lower() in tname.lower() for k in MILESTONE_KEYWORDS) else 0
        mtype = None
        if is_ms:
            tl = tname.lower()
            if 'leader' in tl and 'magma' not in tl and 'aqua' not in tl:
                mtype = 'gym'
            elif 'elite four' in tl:
                mtype = 'e4'
            elif 'champion' in tl or 'steven' in tl or 'wallace' in tl:
                mtype = 'champion'
            elif 'magma' in tl or 'aqua' in tl or 'maxie' in tl or 'archie' in tl or 'courtney' in tl or 'tabitha' in tl or 'matt' in tl or 'shelly' in tl:
                mtype = 'evil_boss'
            elif 'rival' in tl or 'wally' in tl or 'may' in tl or 'brendan' in tl:
                mtype = 'rival'
            else:
                mtype = 'miniboss'
            ms_count += 1

        # Extract trainer class prefix if present
        tcls = tname.split()[0] if tname else ''
        tkey = f'rnb_{tr_count:04d}'
        tcur = conn.execute(
            '''INSERT INTO trainers
               (hack_id, trainer_key, trainer_class, trainer_name, difficulty_mode,
                is_milestone, milestone_type, battle_format, context_notes)
               VALUES (?,?,?,?,?,?,?,?,?)''',
            (hack_id, tkey, tcls, tname, 'Hardcore', is_ms, mtype, bfmt, f'prog_index={entries[0][0]}'),
        )
        tid = tcur.lastrowid
        tr_count += 1

        # Cap at 6 slots per trainer (some entries with same name might be multi-variants if >6, split safely)
        for slot, (_, sp_full, info) in enumerate(entries[:6], start=1):
            sp, form = (sp_full.split('-', 1)[0], sp_full.split('-', 1)[1]) if '-' in sp_full and sp_full not in ('Ho-Oh', 'Porygon-Z', 'Jangmo-o', 'Hakamo-o', 'Kommo-o', 'Tapu-Koko') else (sp_full, '')
            mvs = (info.get('moves') or []) + ['', '', '', '']
            item = info.get('item') or ''
            if item in ('-', 'None', 'No Item'):
                item = ''
            conn.execute(
                '''INSERT INTO trainer_pokemon
                   (trainer_id, slot_index, species_name, form_name, level, held_item,
                    ability, nature, move1, move2, move3, move4)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)''',
                (
                    tid, slot, sp, form, int(info.get('level', 1)), item,
                    info.get('ability') or '', info.get('nature') or '',
                    mvs[0], mvs[1], mvs[2], mvs[3],
                ),
            )
            mon_count += 1

    conn.commit()
    conn.close()
    print(f'[run_and_bun] trainers={tr_count} (milestones={ms_count}) | pokemon={mon_count}')


if __name__ == '__main__':
    main()
