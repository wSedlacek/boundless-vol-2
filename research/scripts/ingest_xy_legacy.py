#!/usr/bin/env python3
"""
Ingest Pokemon X & Y Legacy from the official pokemonlegacy.com/data/xy-legacy/game-data.json:
  - Exact species diffs using built-in `vanilla` field
  - Move diffs (vs BB2/vanilla move baseline)
  - All 53 encounter maps + 55 static/gift encounters + 7 in-game trades with exact badgeSplit (1..11)
  - All 785 battles with exact badgeSplit, location, battleType, heldItem, ability, nature, IVs, moves
"""
import json
import os
import sqlite3
import urllib.request

from research.scripts.init_db import init_db, DEFAULT_DB_PATH

CACHE_PATH = os.path.join('research', 'sources', 'xy_legacy_game_data.json')
XY_URL = 'https://pokemonlegacy.com/data/xy-legacy/game-data.json'


def load_xy_data() -> dict:
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    if not os.path.exists(CACHE_PATH):
        req = urllib.request.Request(XY_URL, headers={'User-Agent': 'bb2-research'})
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
        with open(CACHE_PATH, 'wb') as f:
            f.write(raw)
    with open(CACHE_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def main():
    conn = init_db(DEFAULT_DB_PATH, reset=False)
    slug = 'xy_legacy'
    print(f'\n=== Ingesting {slug} from pokemonlegacy.com/data/xy-legacy/game-data.json ===')
    d = load_xy_data()

    # Load BB2 baseline moves for exact diffing
    bb2_row = conn.execute("SELECT id FROM hacks WHERE slug='bb2_v10_definitive'").fetchone()
    bb2_mv = {}
    if bb2_row:
        for r in conn.execute(
            'SELECT move_name, type_new, category_new, power_new, accuracy_new, pp_new, priority_new FROM move_changes WHERE hack_id=?',
            (bb2_row[0],),
        ):
            bb2_mv[r[0].lower()] = r[1:]

    conn.execute('DELETE FROM hacks WHERE slug = ?', (slug,))
    hack_id = conn.execute(
        '''INSERT INTO hacks (slug, name, base_game, base_gen, dex_gen_max, category,
           difficulty_modes, level_cap_style, battle_style_rule, ai_tier, source_url,
           docs_url, philosophy_summary, version)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (
            slug, 'Pokemon X & Y Legacy', 'X/Y', 6, 6, 'legacy',
            json.dumps(['Normal']), 'none', 'player_choice',
            'Y Nouveau Trainer AI + completely reworked Kalos gym/rival/Flare/Maison battles',
            'https://github.com/cRz-Shadows/Pokemon_XY_Legacy',
            'https://pokemonlegacy.com/xy-legacy',
            'X and Y perfected with 10+ years of retrospect: rebalanced around EXP. All as an intentional mechanic, redistributed Kalos Dex, buffed abilities/moves/species, curated synergistic boss & Double battles.',
            '1.0',
        ),
    ).lastrowid

    split_order = {e['id']: e['order'] for e in d.get('encounterProgression', [])}

    # 1. Species diffs using built-in `vanilla` field!
    sp_cnt = 0
    for p in d.get('pokedex', []):
        sname = p.get('name', '').strip()
        if not sname:
            continue
        form_name = p.get('formName', '')
        if form_name == 'Normal':
            form_name = ''
        bs = p.get('baseStats', {})
        hp, atk, df, spa, spd, spe = (bs.get(k, 0) for k in ('hp', 'attack', 'defense', 'specialAttack', 'specialDefense', 'speed'))
        bst = hp + atk + df + spa + spd + spe
        if bst == 0:
            continue
        ts = [t['name'] for t in p.get('types', []) if isinstance(t, dict) and t.get('name')]
        t1 = ts[0] if ts else ''
        t2 = ts[1] if len(ts) > 1 else t1
        abs_list = [a['name'] for a in p.get('abilities', []) if isinstance(a, dict) and a.get('name')]
        a1 = abs_list[0] if len(abs_list) > 0 else ''
        a2 = abs_list[1] if len(abs_list) > 1 else ''
        ha = abs_list[2] if len(abs_list) > 2 else ''

        van = p.get('vanilla') or {}
        vbs = van.get('baseStats') or {}
        vhp, vatk, vdf, vspa, vspd, vspe = (vbs.get(k, bs.get(k, 0)) for k in ('hp', 'attack', 'defense', 'specialAttack', 'specialDefense', 'speed'))
        vbst = vhp + vatk + vdf + vspa + vspd + vspe
        vts = [t['name'] for t in (van.get('types') or p.get('types', [])) if isinstance(t, dict) and t.get('name')]
        vt1 = vts[0] if vts else t1
        vt2 = vts[1] if len(vts) > 1 else vt1
        vabs = [a['name'] for a in (van.get('abilities') or p.get('abilities', [])) if isinstance(a, dict) and a.get('name')]
        va1 = vabs[0] if len(vabs) > 0 else a1
        va2 = vabs[1] if len(vabs) > 1 else a2
        vha = vabs[2] if len(vabs) > 2 else ha

        changed = (
            (hp, atk, df, spa, spd, spe, t1, t2, a1, a2, ha)
            != (vhp, vatk, vdf, vspa, vspd, vspe, vt1, vt2, va1, va2, vha)
        )
        if not changed:
            continue
        tags = []
        if bst > vbst: tags.append('bst_buff')
        elif bst < vbst: tags.append('bst_nerf')
        if (t1, t2) != (vt1, vt2): tags.append('retype')
        if (a1, a2, ha) != (va1, va2, vha): tags.append('ability_change')

        conn.execute(
            '''INSERT OR IGNORE INTO species_changes
               (hack_id, dex_number, species_name, form_name,
                type1_old, type1_new, type2_old, type2_new,
                hp_old, hp_new, atk_old, atk_new, def_old, def_new,
                spa_old, spa_new, spd_old, spd_new, spe_old, spe_new,
                bst_old, bst_new, ability1_old, ability1_new, ability2_old, ability2_new,
                hidden_abil_old, hidden_abil_new, change_tags)
               VALUES (?,?,?,?, ?,?,?,?, ?,?,?,?,?,?,?,?,?,?,?,?, ?,?, ?,?,?,?, ?,?, ?)''',
            (hack_id, p.get('species', {}).get('id'), sname, form_name,
             vt1, t1, vt2, t2,
             vhp, hp, vatk, atk, vdf, df, vspa, spa, vspd, spd, vspe, spe,
             vbst, bst, va1, a1, va2, a2, vha, ha, json.dumps(tags)),
        )
        sp_cnt += 1

    # 2. Moves (using built-in `vanilla` if present, else diff vs BB2 baseline)
    mv_cnt = 0
    for m in d.get('moves', []):
        mname = (m.get('name') or '').strip()
        if not mname or mname.startswith('-'):
            continue
        mtype = (m.get('type') or {}).get('name', '')
        cat = (m.get('category') or {}).get('name', '')
        pwr = int(m.get('power') or 0)
        acc = int(m.get('accuracy') or 0)
        pp = int(m.get('pp') or 0)
        prio = int(m.get('priority') or 0)
        desc = (m.get('description') or '').replace('\n', ' ').strip()

        van = m.get('vanilla')
        if isinstance(van, dict) and van:
            vt = (van.get('type') or {}).get('name', mtype) if isinstance(van.get('type'), dict) else mtype
            vcat = (van.get('category') or {}).get('name', cat) if isinstance(van.get('category'), dict) else cat
            vpwr = int(van.get('power', pwr) or 0)
            vacc = int(van.get('accuracy', acc) or 0)
            vpp = int(van.get('pp', pp) or 0)
            vprio = int(van.get('priority', prio) or 0)
        elif mname.lower() in bb2_mv:
            vt, vcat, vpwr, vacc, vpp, vprio = bb2_mv[mname.lower()]
        else:
            continue

        if (mtype, pwr, acc, prio) == (vt, vpwr, vacc, vprio):
            continue
        tags = []
        if pwr > vpwr: tags.append('power_buff')
        elif pwr < vpwr: tags.append('power_nerf')
        if acc > vacc: tags.append('acc_buff')
        if mtype != vt: tags.append('retype')
        if prio != vprio: tags.append('priority_change')

        conn.execute(
            '''INSERT OR IGNORE INTO move_changes
               (hack_id, move_name, type_old, type_new, category_old, category_new,
                power_old, power_new, accuracy_old, accuracy_new, pp_old, pp_new,
                priority_old, priority_new, effect_new, change_tags)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (hack_id, mname, vt, mtype, vcat, cat, vpwr, pwr, vacc, acc, vpp, pp, vprio, prio, desc, json.dumps(tags)),
        )
        mv_cnt += 1

    # 3. Locations & Encounters (wild + static + trades)
    loc_cache = {}

    def get_loc(lname: str, split_id: str | None = None, prog: int = 0) -> int:
        if lname in loc_cache:
            return loc_cache[lname]
        sp_idx = split_order.get(split_id) if split_id else None
        c = conn.execute(
            'INSERT OR IGNORE INTO locations (hack_id, name, region, split_index, progression_order) VALUES (?, ?, ?, ?, ?)',
            (hack_id, lname, 'Kalos', sp_idx, prog),
        )
        lid = c.lastrowid or conn.execute(
            'SELECT id FROM locations WHERE hack_id=? AND name=?', (hack_id, lname)
        ).fetchone()[0]
        loc_cache[lname] = lid
        return lid

    enc_cnt = 0
    for idx, emap in enumerate(d.get('encounters', [])):
        lname = (emap.get('location') or {}).get('name') or f"Map_{emap.get('mapId', idx)}"
        lid = get_loc(lname, emap.get('badgeSplit'), idx)
        for meth in emap.get('methods', []):
            mname = meth.get('id', meth.get('name', 'wild'))
            for slot in meth.get('slots', []):
                sp = (slot.get('species') or {}).get('name', '')
                if not sp:
                    continue
                conn.execute(
                    '''INSERT INTO encounters
                       (hack_id, location_id, method, slot_index, species_name, min_level, max_level, encounter_rate)
                       VALUES (?,?,?,?,?,?,?,?)''',
                    (hack_id, lid, mname, slot.get('slot', 1), sp,
                     slot.get('minLevel', slot.get('level', 0)),
                     slot.get('maxLevel', slot.get('level', 0)),
                     slot.get('ratePercent', 0.0)),
                )
                enc_cnt += 1

    for st in d.get('staticEncounters', []):
        lname = st.get('location') or 'Kalos Static'
        lid = get_loc(lname, st.get('badgeSplit'), st.get('sortOrder', 999))
        sp = (st.get('species') or {}).get('name', '')
        if sp:
            conn.execute(
                '''INSERT INTO encounters
                   (hack_id, location_id, method, slot_index, species_name, min_level, max_level, encounter_rate, condition_note)
                   VALUES (?,?,?,?,?,?,?,100.0,?)''',
                (hack_id, lid, st.get('source', 'static'), 1, sp, st.get('level', 0), st.get('level', 0), st.get('badgeSplit', '')),
            )
            enc_cnt += 1

    for trd in d.get('inGameTrades', []):
        lname = trd.get('location') or 'Kalos Trade'
        lid = get_loc(lname, trd.get('badgeSplit'), trd.get('sortOrder', 999))
        sp = (trd.get('received') or {}).get('name', '')
        req_sp = (trd.get('requested') or {}).get('name', '')
        if sp:
            conn.execute(
                '''INSERT INTO encounters
                   (hack_id, location_id, method, slot_index, species_name, min_level, max_level, encounter_rate, condition_note)
                   VALUES (?,?,?,?,?,?,?,100.0,?)''',
                (hack_id, lid, 'trade', 1, sp, trd.get('level', 0), trd.get('level', 0), f'trade_for:{req_sp} split={trd.get("badgeSplit","")}'),
            )
            enc_cnt += 1

    # 4. Battles (785 trainers!)
    tr_cnt = tp_cnt = 0
    for b in d.get('battles', []):
        team = b.get('team') or []
        if not team:
            continue
        tname = (b.get('name') or '').strip()
        if not tname or tname == '--':
            continue
        tclass = (b.get('trainerClass') or {}).get('name', '')
        cat = b.get('category', '')
        subcat = b.get('subcategory') or ''
        b_split = b.get('badgeSplit')
        sp_idx = split_order.get(b_split)
        lname = (b.get('location') or {}).get('name')
        lid = get_loc(lname, b_split, b.get('sortOrder', 0)) if lname else None

        bt_raw = (b.get('battleType') or {}).get('name', 'Single Battle')
        bfmt = 'Double' if 'Double' in bt_raw else ('Triple' if 'Triple' in bt_raw else ('Rotation' if 'Rotation' in bt_raw else 'Single'))
        is_m = 1 if (b.get('documented') or subcat in ('gym-leader', 'elite-four', 'champion', 'rival', 'team-flare-boss', 'team-flare-admin') or tclass in ('Leader', 'Elite Four', 'Champion', 'Team Flare Boss')) else 0
        mtype = None
        if subcat == 'gym-leader' or tclass == 'Leader': mtype = 'gym'
        elif subcat == 'elite-four' or tclass == 'Elite Four': mtype = 'e4'
        elif subcat == 'champion' or tclass == 'Champion': mtype = 'champion'
        elif 'rival' in subcat or tname in ('Calem', 'Serena', 'Shauna', 'Tierno', 'Trevor'): mtype = 'rival'
        elif 'flare' in subcat or 'Flare' in tclass or tname == 'Lysandre': mtype = 'evil_boss'
        elif is_m: mtype = 'miniboss'

        ctx = ' | '.join(x for x in (b.get('requirement'), ','.join(b.get('tags') or [])) if x)
        tr_db_id = conn.execute(
            '''INSERT OR IGNORE INTO trainers
               (hack_id, location_id, trainer_key, trainer_class, trainer_name, difficulty_mode,
                split_index, is_milestone, milestone_type, battle_format, context_notes)
               VALUES (?,?,?,?,?,'Normal',?,?,?,?,?)''',
            (hack_id, lid, f"xy_{b['id']}", tclass, tname, sp_idx, is_m, mtype, bfmt, ctx),
        ).lastrowid
        if not tr_db_id:
            continue
        tr_cnt += 1
        for mon in team[:6]:
            sp = (mon.get('species') or {}).get('name', '')
            if not sp:
                continue
            item = (mon.get('heldItem') or {}).get('name', '') if isinstance(mon.get('heldItem'), dict) else ''
            ab = (mon.get('ability') or {}).get('name', '') if isinstance(mon.get('ability'), dict) else ''
            nat = (mon.get('nature') or {}).get('name', '') if isinstance(mon.get('nature'), dict) else ''
            ivs_obj = mon.get('ivs') or {}
            ivs = str(ivs_obj.get('uniform', '')) if isinstance(ivs_obj, dict) else ''
            mnames = [(mv.get('name', '') if isinstance(mv, dict) else '') for mv in (mon.get('moves') or [])[:4]]
            mnames = (mnames + ['', '', '', ''])[:4]
            conn.execute(
                '''INSERT OR IGNORE INTO trainer_pokemon
                   (trainer_id, slot_index, species_name, level, held_item, ability,
                    nature, ivs, move1, move2, move3, move4)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)''',
                (tr_db_id, mon.get('slot', 1), sp, int(mon.get('level', 1) or 1),
                 item, ab, nat, ivs, mnames[0], mnames[1], mnames[2], mnames[3]),
            )
            tp_cnt += 1

    conn.commit()
    print(f'  Inserted: {sp_cnt} species changes, {mv_cnt} move changes, {len(loc_cache)} locations, '
          f'{enc_cnt} encounters/statics/trades, {tr_cnt} trainers, {tp_cnt} trainer mons')
    conn.close()


if __name__ == '__main__':
    main()
