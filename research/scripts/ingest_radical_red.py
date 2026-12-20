#!/usr/bin/env python3
"""
Download (cached in gitignored research/sources/) and ingest Radical Red 4.1
from JwowSquared/Radical-Red-Pokedex:
  - Species diffs vs BB2 Gen 1-9 baseline
  - Move diffs vs BB2 Gen 1-9 baseline
  - All 255 abilities (including custom/reworked descriptions)
  - All 221 areas & wild encounter tables (with exact split indices!)
  - All 464 trainers across BOTH Normal and Hardcore difficulty modes (with areaName, level caps, IVs/EVs/items/moves)
"""
import ast
import json
import os
import sqlite3
import urllib.request

from research.scripts.init_db import init_db, DEFAULT_DB_PATH

CACHE_PATH = os.path.join('research', 'sources', 'radical_red_4_1_data.pydict')
RR_URL = 'https://raw.githubusercontent.com/JwowSquared/Radical-Red-Pokedex/master/data.js'

MILESTONE_WORDS = (
    'Brock', 'Misty', 'Surge', 'Erika', 'Koga', 'Sabrina', 'Blaine', 'Giovanni',
    'Lorelei', 'Bruno', 'Agatha', 'Lance', 'Champion', 'Rival', 'Brendan', 'May',
    'Archer', 'Ariana', 'Falkner', 'Bugsy', 'Whitney', 'Morty', 'Chuck', 'Jasmine',
    'Pryce', 'Clair', 'Red', 'Blue', 'Green', 'Dumbass', 'Boss', 'Admin', 'Leader',
)


def load_rr_data() -> dict:
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    if not os.path.exists(CACHE_PATH):
        req = urllib.request.Request(RR_URL, headers={'User-Agent': 'bb2-research'})
        with urllib.request.urlopen(req, timeout=30) as resp:
            txt = resp.read().decode('utf-8', errors='replace')
        with open(CACHE_PATH, 'w', encoding='utf-8') as f:
            f.write(txt)
    else:
        with open(CACHE_PATH, 'r', encoding='utf-8') as f:
            txt = f.read()
    txt = txt.replace(':true', ':True').replace(':false', ':False').replace(':null', ':None')
    return ast.literal_eval(txt)


def main():
    conn = init_db(DEFAULT_DB_PATH, reset=False)
    slug = 'radical_red_4_1'
    print(f'\n=== Ingesting {slug} from Radical-Red-Pokedex ===')
    data = load_rr_data()

    # Load BB2 baseline species & moves for exact Gen 1-9 diffing
    bb2_id_row = conn.execute("SELECT id FROM hacks WHERE slug='bb2_v10_definitive'").fetchone()
    bb2_sp = {}
    bb2_mv = {}
    if bb2_id_row:
        for r in conn.execute(
            '''SELECT species_name, type1_new, type2_new, hp_new, atk_new, def_new, spa_new, spd_new, spe_new, bst_new
               FROM species_changes WHERE hack_id=? AND form_name='' ''', (bb2_id_row[0],)
        ):
            bb2_sp[r[0].lower()] = r[1:]
        for r in conn.execute(
            '''SELECT move_name, type_new, category_new, power_new, accuracy_new, pp_new, priority_new
               FROM move_changes WHERE hack_id=?''', (bb2_id_row[0],)
        ):
            bb2_mv[r[0].lower()] = r[1:]

    conn.execute('DELETE FROM hacks WHERE slug = ?', (slug,))
    hack_id = conn.execute(
        '''INSERT INTO hacks (slug, name, base_game, base_gen, dex_gen_max, category,
           difficulty_modes, level_cap_style, battle_style_rule, ai_tier, source_url,
           philosophy_summary, version)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (
            slug, 'Pokemon Radical Red 4.1', 'FireRed', 3, 9, 'difficulty',
            json.dumps(['Easy', 'Normal', 'Hardcore']), 'hard_cap', 'mode_dependent',
            'CFRU modern competitive AI + Gen 1-9 roster & Megas + extensive species/ability/move balance pass',
            'https://github.com/JwowSquared/Radical-Red-Pokedex',
            'Gold standard for making almost every Gen 1-9 final evolution viable via targeted stat, typing, ability, and movepool buffs paired with puzzle-style bosses.',
            '4.1',
        ),
    ).lastrowid

    types_map = {tid: t['name'] for tid, t in data.get('types', {}).items()}
    abils_map = {}
    for aid, a in data.get('abilities', {}).items():
        nm = a.get('names', [a.get('name', '')])[0] if isinstance(a.get('names'), list) else a.get('name', '')
        abils_map[aid] = nm.strip()
    moves_map = {mid: m.get('name', '').strip() for mid, m in data.get('moves', {}).items()}
    items_map = {iid: it.get('name', '').strip() for iid, it in data.get('items', {}).items()} if isinstance(data.get('items'), dict) else {}
    natures_map = {nid: (n.get('name', '') if isinstance(n, dict) else str(n)) for nid, n in data.get('natures', {}).items()} if isinstance(data.get('natures'), dict) else {}
    species_map = {sid: sp.get('name', '').strip() for sid, sp in data.get('species', {}).items()}
    cats_map = {0: 'Physical', 1: 'Special', 2: 'Status'}
    # cap_id -> (normal_cap, hardcore_cap)
    cap_by_id = {}
    for _, cobj in data.get('caps', {}).items():
        if isinstance(cobj, dict) and 'ID' in cobj and 'cap' in cobj:
            cap_by_id[cobj['ID']] = tuple(cobj['cap'])

    # 1. Abilities
    ab_cnt = 0
    for aid, a in data.get('abilities', {}).items():
        aname = abils_map.get(aid, '')
        desc = a.get('description', '').strip()
        if not aname or aname == 'None':
            continue
        conn.execute(
            '''INSERT OR IGNORE INTO ability_changes (hack_id, ability_name, effect_new, change_tags)
               VALUES (?,?,?,?)''',
            (hack_id, aname, desc, json.dumps(['rr_4_1'])),
        )
        ab_cnt += 1

    # 2. Moves
    mv_cnt = 0
    for mid, m in data.get('moves', {}).items():
        mname = m.get('name', '').strip()
        if not mname or mname in ('None', '-----'):
            continue
        mtype = types_map.get(m.get('type'), str(m.get('type', '')))
        cat = cats_map.get(m.get('split'), str(m.get('split', '')))
        pwr = int(m.get('power', 0) or 0)
        acc = int(m.get('accuracy', 0) or 0)
        pp = int(m.get('pp', m.get('PP', 0)) or 0)
        prio = int(m.get('priority', 0) or 0)
        desc = m.get('description', '').strip()

        base = bb2_mv.get(mname.lower())
        if base:
            vt, vcat, vpwr, vacc, vpp, vprio = base
            if (mtype, pwr, acc, prio) == (vt, vpwr, vacc, vprio):
                continue
            tags = []
            if pwr > vpwr: tags.append('power_buff')
            elif pwr < vpwr: tags.append('power_nerf')
            if acc > vacc: tags.append('acc_buff')
            if mtype != vt: tags.append('retype')
            if prio != vprio: tags.append('priority_change')
        else:
            vt, vcat, vpwr, vacc, vpp, vprio = mtype, cat, pwr, acc, pp, prio
            tags = ['rr_move']

        conn.execute(
            '''INSERT OR IGNORE INTO move_changes
               (hack_id, move_name, type_old, type_new, category_old, category_new,
                power_old, power_new, accuracy_old, accuracy_new, pp_old, pp_new,
                priority_old, priority_new, effect_new, change_tags)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (hack_id, mname, vt, mtype, vcat, cat, vpwr, pwr, vacc, acc, vpp, pp, vprio, prio, desc, json.dumps(tags)),
        )
        mv_cnt += 1

    # 3. Species
    sp_cnt = 0
    sp_abil_lookup = {}
    for sid, sp in data.get('species', {}).items():
        sname = sp.get('name', '').strip()
        stats = sp.get('stats', [])
        if not sname or len(stats) < 6 or sum(stats[:6]) == 0:
            continue
        hp, atk, df, spe, spa, spd = stats[:6]
        bst = hp + atk + df + spa + spd + spe
        ts = sp.get('type', [])
        t1 = types_map.get(ts[0], '') if len(ts) > 0 else ''
        t2 = types_map.get(ts[1], t1) if len(ts) > 1 else t1
        ab_list = sp.get('abilities', [])
        get_ab = lambda i: abils_map.get(ab_list[i][0], '') if i < len(ab_list) and ab_list[i][0] else ''
        a1, a2, ha = get_ab(0), get_ab(1), get_ab(2)
        sp_abil_lookup[sid] = (a1, a2, ha)

        base = bb2_sp.get(sname.lower())
        if base:
            vt1, vt2, vhp, vatk, vdf, vspa, vspd, vspe, vbst = base
            if (hp, atk, df, spa, spd, spe, t1, t2) == (vhp, vatk, vdf, vspa, vspd, vspe, vt1, vt2):
                continue
            tags = []
            if bst > vbst: tags.append('bst_buff')
            elif bst < vbst: tags.append('bst_nerf')
            if (t1, t2) != (vt1, vt2): tags.append('retype')
        else:
            vt1, vt2, vhp, vatk, vdf, vspa, vspd, vspe, vbst = t1, t2, hp, atk, df, spa, spd, spe, bst
            tags = ['rr_form_or_species']

        conn.execute(
            '''INSERT OR IGNORE INTO species_changes
               (hack_id, dex_number, species_name, type1_old, type1_new, type2_old, type2_new,
                hp_old, hp_new, atk_old, atk_new, def_old, def_new,
                spa_old, spa_new, spd_old, spd_new, spe_old, spe_new,
                bst_old, bst_new, ability1_new, ability2_new, hidden_abil_new, change_tags)
               VALUES (?,?,?, ?,?,?,?, ?,?,?,?,?,?,?,?,?,?,?,?, ?,?, ?,?,?, ?)''',
            (hack_id, sp.get('ID'), sname, vt1, t1, vt2, t2,
             vhp, hp, vatk, atk, vdf, df, vspa, spa, vspd, spd, vspe, spe,
             vbst, bst, a1, a2, ha, json.dumps(tags)),
        )
        sp_cnt += 1

    # 4. Areas & Wild Encounters (with split index!)
    loc_cache = {}
    enc_cnt = 0
    for idx, area in enumerate(data.get('areas', [])):
        if not isinstance(area, dict):
            continue
        lname = area.get('name', f'Area_{idx}')
        # Determine earliest split index across wild methods
        splits_seen = []
        for k, v in area.items():
            if k.startswith('wild-') and isinstance(v, dict):
                splits_seen.extend(int(sk) for sk in v.keys() if str(sk).isdigit())
        earliest_split = min(splits_seen) if splits_seen else None
        lcap = cap_by_id[earliest_split][0] if earliest_split in cap_by_id else None
        c = conn.execute(
            '''INSERT OR IGNORE INTO locations (hack_id, name, region, split_index, level_cap, progression_order)
               VALUES (?, ?, 'Kanto', ?, ?, ?)''',
            (hack_id, lname, earliest_split, lcap, idx),
        )
        loc_db_id = c.lastrowid or conn.execute(
            'SELECT id FROM locations WHERE hack_id=? AND name=?', (hack_id, lname)
        ).fetchone()[0]
        loc_cache[lname] = loc_db_id

        for k, v in area.items():
            if not k.startswith('wild-') or not isinstance(v, dict):
                continue
            method = k[5:]
            for split_k, slots in v.items():
                if not isinstance(slots, list):
                    continue
                for slot_i, ent in enumerate(slots, 1):
                    if isinstance(ent, list) and len(ent) >= 3:
                        sp_nm = species_map.get(ent[0], f'Sp#{ent[0]}')
                        conn.execute(
                            '''INSERT INTO encounters
                               (hack_id, location_id, method, slot_index, species_name, min_level, max_level, condition_note)
                               VALUES (?,?,?,?,?,?,?,?)''',
                            (hack_id, loc_db_id, method, slot_i, sp_nm, ent[1], ent[2], f'split={split_k}'),
                        )
                        enc_cnt += 1

    # 5. Trainers (Normal & Hardcore modes!)
    tr_cnt = tp_cnt = 0
    for tid_k, tr in data.get('trainers', {}).items():
        if not isinstance(tr, dict):
            continue
        tname = tr.get('name', f'Trainer_{tid_k}')
        aname = tr.get('areaName', '')
        loc_db_id = loc_cache.get(aname)
        if aname and loc_db_id is None:
            c = conn.execute(
                'INSERT OR IGNORE INTO locations (hack_id, name, region, split_index) VALUES (?, ?, ?, ?)',
                (hack_id, aname, 'Kanto', tr.get('cap')),
            )
            loc_db_id = c.lastrowid or conn.execute(
                'SELECT id FROM locations WHERE hack_id=? AND name=?', (hack_id, aname)
            ).fetchone()[0]
            loc_cache[aname] = loc_db_id

        split_idx = tr.get('cap')
        is_m = 1 if any(w in tname for w in MILESTONE_WORDS) else 0
        mtype = None
        if is_m:
            if any(w in tname for w in ('Champion', 'Blue', 'Lance', 'Red')): mtype = 'champion'
            elif any(w in tname for w in ('Lorelei', 'Bruno', 'Agatha')): mtype = 'e4'
            elif any(w in tname for w in ('Brock', 'Misty', 'Surge', 'Erika', 'Koga', 'Sabrina', 'Blaine', 'Leader')): mtype = 'gym'
            elif any(w in tname for w in ('Giovanni', 'Archer', 'Ariana', 'Boss', 'Admin')): mtype = 'evil_boss'
            elif any(w in tname for w in ('Rival', 'Brendan', 'May')): mtype = 'rival'
            else: mtype = 'miniboss'

        for mode_key, mode_label, cap_i in (('normal', 'Normal', 0), ('hardcore', 'Hardcore', 1)):
            party = tr.get(mode_key)
            if not isinstance(party, list) or not party:
                continue
            lcap = cap_by_id[split_idx][cap_i] if split_idx in cap_by_id else None
            tr_db_id = conn.execute(
                '''INSERT OR IGNORE INTO trainers
                   (hack_id, location_id, trainer_key, trainer_name, difficulty_mode,
                    split_index, level_cap, is_milestone, milestone_type)
                   VALUES (?,?,?,?,?,?,?,?,?)''',
                (hack_id, loc_db_id, f'rr_{tid_k}', tname, mode_label, split_idx, lcap, is_m, mtype),
            ).lastrowid
            if not tr_db_id:
                continue
            tr_cnt += 1
            for slot_i, mon in enumerate(party[:6], 1):
                sid = mon.get('species')
                sname = species_map.get(sid, f'Sp#{sid}')
                ab_idx = mon.get('ability', 0)
                ab_tup = sp_abil_lookup.get(sid, ('', '', ''))
                ab_name = ab_tup[ab_idx] if isinstance(ab_idx, int) and 0 <= ab_idx < 3 else ''
                it_id = mon.get('item', 0)
                it_name = items_map.get(it_id, '') if it_id else ''
                nat_name = natures_map.get(mon.get('nature'), '')
                mids = mon.get('moves', [])
                mnames = [moves_map.get(m, '') if m else '' for m in mids[:4]]
                mnames = (mnames + ['', '', '', ''])[:4]
                ivs = '/'.join(str(x) for x in mon.get('IVs', [])) if mon.get('IVs') else ''
                evs = '/'.join(str(x) for x in mon.get('EVs', [])) if mon.get('EVs') else ''
                conn.execute(
                    '''INSERT OR IGNORE INTO trainer_pokemon
                       (trainer_id, slot_index, species_name, level, held_item, ability,
                        nature, ivs, evs, move1, move2, move3, move4)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (tr_db_id, slot_i, sname, int(mon.get('level', 1) or 1), it_name, ab_name,
                     nat_name, ivs, evs, mnames[0], mnames[1], mnames[2], mnames[3]),
                )
                tp_cnt += 1

    conn.commit()
    print(f'  Inserted: {sp_cnt} species diffs/forms, {mv_cnt} move diffs, {ab_cnt} abilities, '
          f'{len(loc_cache)} locations, {enc_cnt} encounters, {tr_cnt} trainers (Normal+Hardcore), {tp_cnt} trainer mons')
    conn.close()


if __name__ == '__main__':
    main()
