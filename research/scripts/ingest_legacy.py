#!/usr/bin/env python3
"""
Ingest the Legacy Series directly from their open-source pret decompilation repos:
  - yellow_legacy  (cRz-Shadows/Pokemon_Yellow_Legacy)
  - crystal_legacy (cRz-Shadows/Pokemon_Crystal_Legacy)
  - emerald_legacy (cRz-Shadows/Pokemon_Emerald_Legacy)
"""
import glob
import json
import os
import re
import sqlite3

from research.scripts.init_db import init_db, DEFAULT_DB_PATH

SRC_ROOT = os.path.join('research', 'sources')


def clean_const(s: str, prefixes: tuple[str, ...] = ()) -> str:
    s = s.strip()
    for p in prefixes:
        if s.startswith(p):
            s = s[len(p):]
    if s in ('NONE', 'NO_ITEM', 'NO_MOVE', '0', ''):
        return ''
    # Special pret suffixes
    if s == 'PSYCHIC_M':
        return 'Psychic'
    if s == 'DOUBLE_EDGE':
        return 'Double-Edge'
    if s == 'WILL_O_WISP':
        return 'Will-O-Wisp'
    if s == 'SOFTBOILED':
        return 'Soft-Boiled'
    return ' '.join(w.capitalize() for w in s.split('_'))


def get_or_create_location(conn: sqlite3.Connection, hack_id: int, cache: dict,
                           name: str, region: str, prog_idx: int) -> int:
    if name in cache:
        return cache[name]
    c = conn.execute(
        'INSERT OR IGNORE INTO locations (hack_id, name, region, progression_order) VALUES (?, ?, ?, ?)',
        (hack_id, name, region, prog_idx),
    )
    lid = c.lastrowid or conn.execute(
        'SELECT id FROM locations WHERE hack_id = ? AND name = ?', (hack_id, name)
    ).fetchone()[0]
    cache[name] = lid
    return lid


# =============================================================================
# 1. POKEMON YELLOW LEGACY (Gen 1 pokeyellow)
# =============================================================================
def ingest_yellow_legacy(conn: sqlite3.Connection):
    root = os.path.join(SRC_ROOT, 'Pokemon_Yellow_Legacy')
    slug = 'yellow_legacy'
    print(f'\n=== Ingesting {slug} from {root} ===')
    conn.execute('DELETE FROM hacks WHERE slug = ?', (slug,))
    hack_id = conn.execute(
        '''INSERT INTO hacks (slug, name, base_game, base_gen, dex_gen_max, category,
           difficulty_modes, level_cap_style, battle_style_rule, ai_tier, source_url,
           philosophy_summary, version)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (
            slug, 'Pokemon Yellow Legacy', 'Yellow', 1, 1, 'legacy',
            json.dumps(['Normal', 'Hard']), 'mode_dependent', 'mode_dependent',
            'Enhanced Gen 1 trainer AI (smart move selection, switching on Hard)',
            'https://github.com/cRz-Shadows/Pokemon_Yellow_Legacy',
            'Faithful Gen 1 enhancement: fix weak types/moves (Bug/Ghost/Dragon), make all 151 obtainable, tighten gym & rival pacing.',
            '1.0.x',
        ),
    ).lastrowid

    # Moves
    mv_cnt = 0
    with open(os.path.join(root, 'data/moves/moves.asm'), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*move\s+(\w+),\s*(\w+),\s*(\d+),\s*(\w+),\s*(\d+),\s*(\d+)', line)
            if not m:
                continue
            mname = clean_const(m.group(1))
            eff, pwr, mtype, acc, pp = m.group(2), int(m.group(3)), clean_const(m.group(4)), int(m.group(5)), int(m.group(6))
            conn.execute(
                '''INSERT OR IGNORE INTO move_changes
                   (hack_id, move_name, type_new, power_new, accuracy_new, pp_new, effect_new)
                   VALUES (?,?,?,?,?,?,?)''',
                (hack_id, mname, mtype, pwr, acc, pp, eff),
            )
            mv_cnt += 1

    # Species base stats
    sp_cnt = 0
    for path in sorted(glob.glob(os.path.join(root, 'data/pokemon/base_stats/*.asm'))):
        txt = open(path, encoding='utf-8').read()
        m_name = re.search(r'db\s+DEX_(\w+)', txt)
        m_stats = re.search(r'db\s+(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)', txt)
        m_types = re.search(r'db\s+(\w+),\s*(\w+)\s*;\s*type', txt)
        if not (m_name and m_stats and m_types):
            continue
        hp, atk, df, spe, spc = map(int, m_stats.groups())
        t1, t2 = clean_const(m_types.group(1)), clean_const(m_types.group(2))
        conn.execute(
            '''INSERT OR IGNORE INTO species_changes
               (hack_id, species_name, type1_new, type2_new,
                hp_new, atk_new, def_new, spa_new, spd_new, spe_new, bst_new)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
            (hack_id, clean_const(m_name.group(1)), t1, t2, hp, atk, df, spc, spc, spe, hp + atk + df + spc + spe),
        )
        sp_cnt += 1

    # Encounters (data/wild/maps/*.asm)
    loc_cache = {}
    enc_cnt = 0
    rates_g1 = [19.9, 19.9, 15.2, 9.8, 9.8, 9.8, 5.1, 5.1, 4.3, 1.2]
    for idx, path in enumerate(sorted(glob.glob(os.path.join(root, 'data/wild/maps/*.asm')))):
        lname = re.sub(r'([a-z])([A-Z0-9])', r'\1 \2', os.path.splitext(os.path.basename(path))[0])
        txt = open(path, encoding='utf-8').read()
        lid = get_or_create_location(conn, hack_id, loc_cache, lname, 'Kanto', idx)
        mode = None
        slot = 0
        for line in txt.splitlines():
            if 'def_grass_wildmons' in line:
                mode = 'grass'; slot = 0; continue
            if 'def_water_wildmons' in line:
                mode = 'surf'; slot = 0; continue
            if 'end_grass_wildmons' in line or 'end_water_wildmons' in line:
                mode = None; continue
            if mode:
                em = re.match(r'\s*db\s+(\d+),\s*(\w+)', line)
                if em:
                    lv, sp = int(em.group(1)), clean_const(em.group(2))
                    rate = rates_g1[slot] if slot < len(rates_g1) else 5.0
                    conn.execute(
                        '''INSERT INTO encounters
                           (hack_id, location_id, method, slot_index, species_name, min_level, max_level, encounter_rate)
                           VALUES (?,?,?,?,?,?,?,?)''',
                        (hack_id, lid, mode, slot + 1, sp, lv, lv, rate),
                    )
                    slot += 1
                    enc_cnt += 1

    # Trainers (data/trainers/parties.asm)
    mile_groups = {'Brock', 'Misty', 'LtSurge', 'Erika', 'Koga', 'Sabrina', 'Blaine', 'Giovanni',
                   'Lorelei', 'Bruno', 'Agatha', 'Lance', 'Rival1', 'Rival2', 'Rival3', 'ProfOak', 'JessieJames'}
    tr_cnt = tp_cnt = 0
    cur_group = None
    cur_idx = 0
    cur_ctx = ''
    with open(os.path.join(root, 'data/trainers/parties.asm'), encoding='utf-8') as f:
        for line in f:
            s = line.strip()
            mg = re.match(r'^(\w+)Data:', s)
            if mg:
                cur_group = mg.group(1)
                cur_idx = 0
                cur_ctx = ''
                continue
            if s.startswith(';') and cur_group:
                cur_ctx = s.lstrip('; ').strip()
                continue
            if cur_group and s.startswith('db ') and not s.startswith('db -1'):
                body = s[3:].split(';')[0]
                toks = [t.strip() for t in body.split(',') if t.strip()]
                if not toks or toks[-1] != '0':
                    continue
                toks = toks[:-1]
                mons = []
                if toks[0] == '$FF':
                    for i in range(1, len(toks) - 1, 2):
                        if toks[i].isdigit():
                            mons.append((int(toks[i]), clean_const(toks[i + 1])))
                elif toks[0].isdigit():
                    lv = int(toks[0])
                    for sp_tok in toks[1:]:
                        mons.append((lv, clean_const(sp_tok)))
                if not mons:
                    continue
                cur_idx += 1
                is_m = 1 if cur_group in mile_groups else 0
                mtype = 'rival' if cur_group.startswith('Rival') else ('e4' if cur_group in ('Lorelei', 'Bruno', 'Agatha', 'Lance') else ('evil_boss' if cur_group in ('Giovanni', 'JessieJames') else ('gym' if is_m else None)))
                tr_id = conn.execute(
                    '''INSERT OR IGNORE INTO trainers
                       (hack_id, trainer_key, trainer_class, trainer_name, is_milestone, milestone_type, context_notes)
                       VALUES (?,?,?,?,?,?,?)''',
                    (hack_id, f'{cur_group}_{cur_idx}', cur_group, f'{cur_group} #{cur_idx}', is_m, mtype, cur_ctx),
                ).lastrowid
                if tr_id:
                    tr_cnt += 1
                    for slot_i, (lv, sp) in enumerate(mons, 1):
                        conn.execute(
                            'INSERT OR IGNORE INTO trainer_pokemon (trainer_id, slot_index, species_name, level) VALUES (?,?,?,?)',
                            (tr_id, slot_i, sp, lv),
                        )
                        tp_cnt += 1

    conn.commit()
    print(f'  Inserted: {sp_cnt} species, {mv_cnt} moves, {len(loc_cache)} locations, {enc_cnt} enc slots, {tr_cnt} trainers, {tp_cnt} trainer mons')


# =============================================================================
# 2. POKEMON CRYSTAL LEGACY (Gen 2 pokecrystal)
# =============================================================================
def ingest_crystal_legacy(conn: sqlite3.Connection):
    root = os.path.join(SRC_ROOT, 'Pokemon_Crystal_Legacy')
    slug = 'crystal_legacy'
    print(f'\n=== Ingesting {slug} from {root} ===')
    conn.execute('DELETE FROM hacks WHERE slug = ?', (slug,))
    hack_id = conn.execute(
        '''INSERT INTO hacks (slug, name, base_game, base_gen, dex_gen_max, category,
           difficulty_modes, level_cap_style, battle_style_rule, ai_tier, source_url,
           philosophy_summary, version)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (
            slug, 'Pokemon Crystal Legacy', 'Crystal', 2, 2, 'legacy',
            json.dumps(['Normal', 'Hard']), 'mode_dependent', 'mode_dependent',
            'Upgraded Gen 2 AI + curated Johto & Kanto Gym/Rival/Rocket rosters',
            'https://github.com/cRz-Shadows/Pokemon_Crystal_Legacy',
            'Fixes Johto notorious level curve & encounter availability (putting Johto mons IN Johto), buffs underperforming lines, tightens Kanto post-game.',
            '1.3.x',
        ),
    ).lastrowid

    # Moves
    mv_cnt = 0
    with open(os.path.join(root, 'data/moves/moves.asm'), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*move\s+(\w+),\s*(\w+),\s*(\d+),\s*(\w+),\s*(\d+),\s*(\d+)', line)
            if not m:
                continue
            conn.execute(
                '''INSERT OR IGNORE INTO move_changes
                   (hack_id, move_name, type_new, power_new, accuracy_new, pp_new, effect_new)
                   VALUES (?,?,?,?,?,?,?)''',
                (hack_id, clean_const(m.group(1)), clean_const(m.group(4)), int(m.group(3)), int(m.group(5)), int(m.group(6)), m.group(2)),
            )
            mv_cnt += 1

    # Species base stats
    sp_cnt = 0
    for path in sorted(glob.glob(os.path.join(root, 'data/pokemon/base_stats/*.asm'))):
        txt = open(path, encoding='utf-8').read()
        m_name = re.search(r'db\s+(\w+)\s*;\s*\d+', txt)
        m_stats = re.search(r'db\s+(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)', txt)
        m_types = re.search(r'db\s+(\w+),\s*(\w+)\s*;\s*type', txt)
        if not (m_name and m_stats and m_types):
            continue
        hp, atk, df, spe, spa, spd = map(int, m_stats.groups())
        t1, t2 = clean_const(m_types.group(1)), clean_const(m_types.group(2))
        conn.execute(
            '''INSERT OR IGNORE INTO species_changes
               (hack_id, species_name, type1_new, type2_new,
                hp_new, atk_new, def_new, spa_new, spd_new, spe_new, bst_new)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
            (hack_id, clean_const(m_name.group(1)), t1, t2, hp, atk, df, spa, spd, spe, hp + atk + df + spa + spd + spe),
        )
        sp_cnt += 1

    # Encounters (johto_grass, kanto_grass, johto_water, kanto_water)
    loc_cache = {}
    enc_cnt = 0
    rates_grass = [30, 30, 20, 10, 5, 4, 1]
    rates_water = [60, 30, 10]
    for fname, region, kind in [
        ('johto_grass.asm', 'Johto', 'grass'),
        ('kanto_grass.asm', 'Kanto', 'grass'),
        ('johto_water.asm', 'Johto', 'surf'),
        ('kanto_water.asm', 'Kanto', 'surf'),
    ]:
        fpath = os.path.join(root, 'data/wild', fname)
        if not os.path.exists(fpath):
            continue
        cur_loc = None
        cur_time = 'day'
        slot = 0
        for line in open(fpath, encoding='utf-8'):
            s = line.strip()
            ml = re.match(r'def_(?:grass|water)_wildmons\s+(\w+)', s)
            if ml:
                cur_loc = clean_const(ml.group(1))
                cur_time = 'morning' if kind == 'grass' else 'surf'
                slot = 0
                continue
            if s.startswith('end_'):
                cur_loc = None
                continue
            if s in ('; morn', '; day', '; nite'):
                cur_time = {'morn': 'morning', 'day': 'day', 'nite': 'night'}[s[2:]]
                slot = 0
                continue
            if cur_loc:
                em = re.match(r'db\s+(\d+),\s*(\w+)', s)
                if em:
                    lv, sp = int(em.group(1)), clean_const(em.group(2))
                    lid = get_or_create_location(conn, hack_id, loc_cache, cur_loc, region, len(loc_cache))
                    rates = rates_grass if kind == 'grass' else rates_water
                    rate = rates[slot] if slot < len(rates) else 1.0
                    conn.execute(
                        '''INSERT INTO encounters
                           (hack_id, location_id, method, slot_index, species_name, min_level, max_level, encounter_rate)
                           VALUES (?,?,?,?,?,?,?,?)''',
                        (hack_id, lid, cur_time if kind == 'grass' else 'surf', slot + 1, sp, lv, lv, rate),
                    )
                    slot += 1
                    enc_cnt += 1

    # Trainers (data/trainers/parties.asm)
    mile_groups = {
        'Falkner', 'Bugsy', 'Whitney', 'Morty', 'Chuck', 'Jasmine', 'Pryce', 'Clair',
        'Will', 'Koga', 'Bruno', 'Karen', 'Champion', 'Rival1', 'Rival2', 'ExecutiveM',
        'ExecutiveF', 'Brock', 'Misty', 'LtSurge', 'Erika', 'Janine', 'Sabrina', 'Blaine',
        'Blue', 'Red', 'Eusine', 'Cal',
    }
    tr_cnt = tp_cnt = 0
    cur_group = None
    cur_tr_id = None
    cur_tr_type = ''
    cur_slot = 0
    cur_idx = 0
    cur_ctx = ''
    with open(os.path.join(root, 'data/trainers/parties.asm'), encoding='utf-8') as f:
        for line in f:
            s = line.strip()
            mg = re.match(r'^(\w+)Group:', s)
            if mg:
                cur_group = mg.group(1)
                cur_idx = 0
                cur_tr_id = None
                continue
            if s.startswith(';'):
                cur_ctx = s.lstrip('; ').strip()
                continue
            mt = re.match(r'db\s+"([^"]+)@",\s*(TRAINERTYPE_\w+)', s)
            if mt and cur_group:
                cur_idx += 1
                tname = mt.group(1).title()
                cur_tr_type = mt.group(2)
                is_m = 1 if cur_group in mile_groups else 0
                mtype = 'champion' if cur_group in ('Champion', 'Red', 'Blue') else (
                    'e4' if cur_group in ('Will', 'Koga', 'Bruno', 'Karen') else (
                    'rival' if cur_group.startswith('Rival') else (
                    'evil_boss' if cur_group.startswith('Executive') else ('gym' if is_m else None))))
                cur_tr_id = conn.execute(
                    '''INSERT OR IGNORE INTO trainers
                       (hack_id, trainer_key, trainer_class, trainer_name, is_milestone, milestone_type, context_notes)
                       VALUES (?,?,?,?,?,?,?)''',
                    (hack_id, f'{cur_group}_{cur_idx}', cur_group, tname, is_m, mtype, cur_ctx),
                ).lastrowid
                cur_slot = 0
                if cur_tr_id:
                    tr_cnt += 1
                continue
            if s.startswith('db -1'):
                cur_tr_id = None
                continue
            if cur_tr_id and s.startswith('db '):
                body = s[3:].split(';')[0]
                toks = [t.strip() for t in body.split(',') if t.strip()]
                if len(toks) < 2 or not toks[0].isdigit():
                    continue
                lv = int(toks[0])
                sp = clean_const(toks[1])
                item = ''
                moves = ['', '', '', '']
                rest = toks[2:]
                if 'ITEM' in cur_tr_type and rest:
                    item = clean_const(rest[0])
                    rest = rest[1:]
                if 'MOVES' in cur_tr_type and rest:
                    moves = [clean_const(x) for x in rest[:4]] + [''] * max(0, 4 - len(rest))
                cur_slot += 1
                conn.execute(
                    '''INSERT OR IGNORE INTO trainer_pokemon
                       (trainer_id, slot_index, species_name, level, held_item, move1, move2, move3, move4)
                       VALUES (?,?,?,?,?,?,?,?,?)''',
                    (cur_tr_id, cur_slot, sp, lv, item, moves[0], moves[1], moves[2], moves[3]),
                )
                tp_cnt += 1

    conn.commit()
    print(f'  Inserted: {sp_cnt} species, {mv_cnt} moves, {len(loc_cache)} locations, {enc_cnt} enc slots, {tr_cnt} trainers, {tp_cnt} trainer mons')


# =============================================================================
# 3. POKEMON EMERALD LEGACY (Gen 3 pokeemerald)
# =============================================================================
def ingest_emerald_legacy(conn: sqlite3.Connection):
    root = os.path.join(SRC_ROOT, 'Pokemon_Emerald_Legacy')
    slug = 'emerald_legacy'
    print(f'\n=== Ingesting {slug} from {root} ===')
    conn.execute('DELETE FROM hacks WHERE slug = ?', (slug,))
    hack_id = conn.execute(
        '''INSERT INTO hacks (slug, name, base_game, base_gen, dex_gen_max, category,
           difficulty_modes, level_cap_style, battle_style_rule, ai_tier, source_url,
           philosophy_summary, version)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (
            slug, 'Pokemon Emerald Legacy', 'Emerald', 3, 3, 'legacy',
            json.dumps(['Normal', 'Hard']), 'mode_dependent', 'mode_dependent',
            'Polished Gen 3 smart AI + redesigned Hoenn gyms, rivals, Aqua/Magma, and Battle Frontier',
            'https://github.com/cRz-Shadows/Pokemon_Emerald_Legacy',
            'Faithful Hoenn enhancement: balanced late-game water routes, improved team variety, fair gym curves, and all 386 obtainable.',
            '1.1.x',
        ),
    ).lastrowid

    # Moves (src/data/battle_moves.h)
    mv_cnt = 0
    mv_txt = open(os.path.join(root, 'src/data/battle_moves.h'), encoding='utf-8').read()
    for m in re.finditer(r'\[MOVE_(\w+)\]\s*=\s*\{([^}]+)\}', mv_txt):
        mname = clean_const(m.group(1))
        if not mname:
            continue
        body = m.group(2)
        g = lambda k: re.search(rf'\.{k}\s*=\s*([^,\s]+)', body)
        pwr = int(g('power').group(1)) if g('power') and g('power').group(1).isdigit() else 0
        acc = int(g('accuracy').group(1)) if g('accuracy') and g('accuracy').group(1).isdigit() else 0
        pp = int(g('pp').group(1)) if g('pp') and g('pp').group(1).isdigit() else 0
        prio_s = g('priority').group(1) if g('priority') else '0'
        prio = int(prio_s) if re.match(r'^-?\d+$', prio_s) else 0
        mtype = clean_const(g('type').group(1), ('TYPE_',)) if g('type') else ''
        eff = g('effect').group(1) if g('effect') else ''
        conn.execute(
            '''INSERT OR IGNORE INTO move_changes
               (hack_id, move_name, type_new, power_new, accuracy_new, pp_new, priority_new, effect_new)
               VALUES (?,?,?,?,?,?,?,?)''',
            (hack_id, mname, mtype, pwr, acc, pp, prio, eff),
        )
        mv_cnt += 1

    # Species (src/data/pokemon/species_info.h)
    sp_cnt = 0
    sp_path = os.path.join(root, 'src/data/pokemon/species_info.h')
    if os.path.exists(sp_path):
        sp_txt = open(sp_path, encoding='utf-8').read()
        for m in re.finditer(r'\[SPECIES_(\w+)\]\s*=\s*\{([^;]+?)\n    \},', sp_txt):
            sname = clean_const(m.group(1))
            if not sname or sname.startswith('Old Unown'):
                continue
            body = m.group(2)
            gi = lambda k: int(re.search(rf'\.{k}\s*=\s*(\d+)', body).group(1)) if re.search(rf'\.{k}\s*=\s*(\d+)', body) else 0
            hp, atk, df, spe, spa, spd = gi('baseHP'), gi('baseAttack'), gi('baseDefense'), gi('baseSpeed'), gi('baseSpAttack'), gi('baseSpDefense')
            if hp == 0:
                continue
            mt = re.search(r'\.types\s*=\s*\{\s*TYPE_(\w+),\s*TYPE_(\w+)\s*\}', body)
            t1, t2 = (clean_const(mt.group(1)), clean_const(mt.group(2))) if mt else ('', '')
            ma = re.search(r'\.abilities\s*=\s*\{\s*ABILITY_(\w+),\s*ABILITY_(\w+)\s*\}', body)
            a1, a2 = (clean_const(ma.group(1)), clean_const(ma.group(2))) if ma else ('', '')
            conn.execute(
                '''INSERT OR IGNORE INTO species_changes
                   (hack_id, species_name, type1_new, type2_new,
                    hp_new, atk_new, def_new, spa_new, spd_new, spe_new, bst_new,
                    ability1_new, ability2_new)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                (hack_id, sname, t1, t2, hp, atk, df, spa, spd, spe, hp + atk + df + spa + spd + spe, a1, a2),
            )
            sp_cnt += 1

    # Encounters (src/data/wild_encounters.json)
    loc_cache = {}
    enc_cnt = 0
    we = json.load(open(os.path.join(root, 'src/data/wild_encounters.json'), encoding='utf-8'))
    grp = we['wild_encounter_groups'][0]
    rate_map = {f['type']: f['encounter_rates'] for f in grp['fields']}
    method_map = {'land_mons': 'grass', 'water_mons': 'surf', 'rock_smash_mons': 'rock_smash', 'fishing_mons': 'fishing'}
    for idx, entry in enumerate(grp['encounters']):
        lname = clean_const(entry.get('map', entry.get('base_label', f'Map{idx}')), ('MAP_',))
        lid = get_or_create_location(conn, hack_id, loc_cache, lname, 'Hoenn', idx)
        for field_key, mname in method_map.items():
            if field_key not in entry:
                continue
            rates = rate_map.get(field_key, [])
            for slot_i, mon in enumerate(entry[field_key].get('mons', [])):
                sp = clean_const(mon['species'], ('SPECIES_',))
                rate = rates[slot_i] if slot_i < len(rates) else 5.0
                conn.execute(
                    '''INSERT INTO encounters
                       (hack_id, location_id, method, slot_index, species_name, min_level, max_level, encounter_rate)
                       VALUES (?,?,?,?,?,?,?,?)''',
                    (hack_id, lid, mname, slot_i + 1, sp, mon['min_level'], mon['max_level'], rate),
                )
                enc_cnt += 1

    # Trainers (src/data/trainers.h + src/data/trainer_parties.h)
    tp_txt = open(os.path.join(root, 'src/data/trainer_parties.h'), encoding='utf-8').read()
    parties: dict[str, tuple[str, list[dict]]] = {}
    for m in re.finditer(r'(?://\s*([^\n]*)\n)?static const struct TrainerMon\w*\s+(\w+)\[\]\s*=\s*\{(.*?)\n\};', tp_txt, re.S):
        ctx = (m.group(1) or '').strip()
        pname = m.group(2)
        body = m.group(3)
        mons = []
        for bm in re.finditer(r'\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}', body):
            mb = bm.group(1)
            msp = re.search(r'\.species\s*=\s*SPECIES_(\w+)', mb)
            mlv = re.search(r'\.lvl\s*=\s*(\d+)', mb)
            if not (msp and mlv):
                continue
            mit = re.search(r'\.heldItem\s*=\s*ITEM_(\w+)', mb)
            miv = re.search(r'\.iv\s*=\s*(\d+)', mb)
            mmv = re.search(r'\.moves\s*=\s*\{([^}]+)\}', mb)
            moves = [clean_const(x, ('MOVE_',)) for x in mmv.group(1).split(',')] if mmv else []
            moves = (moves + ['', '', '', ''])[:4]
            mons.append({
                'species': clean_const(msp.group(1)),
                'level': int(mlv.group(1)),
                'item': clean_const(mit.group(1)) if mit else '',
                'iv': miv.group(1) if miv else '',
                'moves': moves,
            })
        parties[pname] = (ctx, mons)

    tr_txt = open(os.path.join(root, 'src/data/trainers.h'), encoding='utf-8').read()
    mile_classes = {'Leader', 'Elite Four', 'Champion', 'Aqua Leader', 'Magma Leader', 'Aqua Admin', 'Magma Admin', 'Rival', 'Pkmn Trainer 1'}
    mile_names = {'Roxanne', 'Brawly', 'Wattson', 'Flannery', 'Norman', 'Winona', 'Tate&Liza', 'Juan',
                  'Sidney', 'Phoebe', 'Glacia', 'Drake', 'Wallace', 'Steven', 'May', 'Brendan', 'Wally',
                  'Maxie', 'Archie', 'Courtney', 'Tabitha', 'Matt', 'Shelly', 'Scott', 'Cynthia'}
    tr_cnt = tp_cnt = 0
    for m in re.finditer(r'\[TRAINER_(\w+)\]\s*=\s*\{(.*?)\n    \},', tr_txt, re.S):
        tkey = m.group(1)
        if tkey == 'NONE':
            continue
        body = m.group(2)
        mc = re.search(r'\.trainerClass\s*=\s*TRAINER_CLASS_(\w+)', body)
        mn = re.search(r'\.trainerName\s*=\s*_\("([^"]*)"\)', body)
        md = re.search(r'\.doubleBattle\s*=\s*(TRUE|FALSE)', body)
        mp = re.search(r'TRAINER_MON\w*\((\w+)\)', body)
        if not mp or mp.group(1) not in parties:
            continue
        ctx, mons = parties[mp.group(1)]
        if not mons:
            continue
        tclass = clean_const(mc.group(1)) if mc else ''
        tname = mn.group(1).title() if mn else tkey
        bfmt = 'Double' if (md and md.group(1) == 'TRUE') else 'Single'
        is_m = 1 if (tclass in mile_classes or tname in mile_names) else 0
        mtype = 'champion' if tclass == 'Champion' else (
            'e4' if tclass == 'Elite Four' else (
            'gym' if tclass == 'Leader' else (
            'evil_boss' if ('Aqua' in tclass or 'Magma' in tclass) else (
            'rival' if tname in ('May', 'Brendan', 'Wally') else None))))
        tr_id = conn.execute(
            '''INSERT OR IGNORE INTO trainers
               (hack_id, trainer_key, trainer_class, trainer_name, is_milestone, milestone_type, battle_format, context_notes)
               VALUES (?,?,?,?,?,?,?,?)''',
            (hack_id, tkey, tclass, tname, is_m, mtype, bfmt, ctx),
        ).lastrowid
        if tr_id:
            tr_cnt += 1
            for slot_i, mon in enumerate(mons, 1):
                conn.execute(
                    '''INSERT OR IGNORE INTO trainer_pokemon
                       (trainer_id, slot_index, species_name, level, held_item, ivs, move1, move2, move3, move4)
                       VALUES (?,?,?,?,?,?,?,?,?,?)''',
                    (tr_id, slot_i, mon['species'], mon['level'], mon['item'], mon['iv'],
                     mon['moves'][0], mon['moves'][1], mon['moves'][2], mon['moves'][3]),
                )
                tp_cnt += 1

    conn.commit()
    print(f'  Inserted: {sp_cnt} species, {mv_cnt} moves, {len(loc_cache)} locations, {enc_cnt} enc slots, {tr_cnt} trainers, {tp_cnt} trainer mons')


def main():
    conn = init_db(DEFAULT_DB_PATH, reset=False)
    ingest_yellow_legacy(conn)
    ingest_crystal_legacy(conn)
    ingest_emerald_legacy(conn)
    conn.close()


if __name__ == '__main__':
    main()
