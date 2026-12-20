#!/usr/bin/env python3
"""
Download (cached in gitignored research/sources/dynamic_calc/) and ingest
premier difficulty ROM hacks from hzla/Dynamic-Calc, diffed against their
exact vanilla baselines:
  - Blaze Black 2 / Volt White 2 Redux 1.4  (vs bw2)
  - Renegade Platinum                        (vs pt)
  - Vintage White Plus                       (vs bw)
  - Inclement Emerald                        (vs em)
  - Sacred Gold / Storm Silver               (vs hgss)
  - Sterling Silver 1.17                     (vs hgss)
  - Emerald Kaizo                            (vs em)
"""
import json
import os
import re
import sqlite3
import urllib.request

from research.scripts.init_db import init_db, DEFAULT_DB_PATH

CACHE_DIR = os.path.join('research', 'sources', 'dynamic_calc')
BASE_URL = 'https://raw.githubusercontent.com/hzla/Dynamic-Calc/master/backups'

HACK_CONFIGS = [
    {
        'slug': 'bb2_redux_1_4', 'file': 'bb2redux1-4', 'vanilla': 'bw2',
        'name': 'Blaze Black 2 / Volt White 2 Redux 1.4', 'base_game': 'Black 2',
        'base_gen': 5, 'dex_gen_max': 5, 'category': 'difficulty',
        'difficulty_modes': ['Easy', 'Normal', 'Challenge'],
        'level_cap_style': 'mode_dependent', 'battle_style_rule': 'player_choice',
        'ai_tier': 'Upgraded B2W2 AI + Fairy type + curated boss/route rosters',
        'philosophy_summary': 'Drayano & AphexCubed B2W2 overhaul: rebalanced moves/types/stats, all 649 obtainable, Challenge Mode redesigned as a cohesive tactical experience.',
        'version': '1.4.1',
    },
    {
        'slug': 'renegade_platinum', 'file': 'rp', 'vanilla': 'pt',
        'name': 'Pokemon Renegade Platinum', 'base_game': 'Platinum',
        'base_gen': 4, 'dex_gen_max': 4, 'category': 'difficulty',
        'difficulty_modes': ['Normal'],
        'level_cap_style': 'none', 'battle_style_rule': 'player_choice',
        'ai_tier': 'Platinum smart AI + full 6-mon boss rosters & held items',
        'philosophy_summary': 'Drayano benchmark: systematic buffs to weak lines (stat/type/ability/learnset), Fairy type, rich route encounter variety, iconic boss upgrades.',
        'version': '1.3.0',
    },
    {
        'slug': 'vintage_white_plus', 'file': 'vwplus', 'vanilla': 'bw',
        'name': 'Pokemon Vintage White Plus', 'base_game': 'White',
        'base_gen': 5, 'dex_gen_max': 5, 'category': 'difficulty',
        'difficulty_modes': ['Normal'],
        'level_cap_style': 'hard_cap', 'battle_style_rule': 'forced_set',
        'ai_tier': 'BW1 smart AI + tight Nuzlocke boss tuning',
        'philosophy_summary': 'Gen 1-3 roster in BW1 engine with disciplined power-level curve, tight encounter economy, and synergy-driven gym & Plasma splits.',
        'version': 'Plus',
    },
    {
        'slug': 'inclement_emerald', 'file': 'inc', 'vanilla': 'em',
        'name': 'Pokemon Inclement Emerald', 'base_game': 'Emerald',
        'base_gen': 3, 'dex_gen_max': 7, 'category': 'difficulty',
        'difficulty_modes': ['Normal', 'Hard', 'Challenge'],
        'level_cap_style': 'hard_cap', 'battle_style_rule': 'mode_dependent',
        'ai_tier': 'Custom Gen 3 modern AI + Megas + Gen 1-7 mechanics',
        'philosophy_summary': 'Buffel Saft Hoenn overhaul: Gen 1-7 roster, sweeping buffs to underused species/moves/abilities, curated route tools for every boss.',
        'version': '1.13',
    },
    {
        'slug': 'sacred_gold_storm_silver', 'file': 'sgss', 'vanilla': 'hgss',
        'name': 'Pokemon Sacred Gold / Storm Silver', 'base_game': 'HeartGold',
        'base_gen': 4, 'dex_gen_max': 4, 'category': 'difficulty',
        'difficulty_modes': ['Normal'],
        'level_cap_style': 'none', 'battle_style_rule': 'player_choice',
        'ai_tier': 'HGSS AI + overhauled Johto & Kanto gyms/Rocket/League',
        'philosophy_summary': 'Drayano Johto+Kanto overhaul: fixes Johto encounter scarcity and level curve, buffs weak Gen 1-4 lines, upgrades every gym & rival.',
        'version': '1.05',
    },
    {
        'slug': 'sterling_silver', 'file': 'ster117', 'vanilla': 'hgss',
        'name': 'Pokemon Sterling Silver 1.17', 'base_game': 'SoulSilver',
        'base_gen': 4, 'dex_gen_max': 4, 'category': 'difficulty',
        'difficulty_modes': ['Normal'],
        'level_cap_style': 'hard_cap', 'battle_style_rule': 'forced_set',
        'ai_tier': 'Hardcore HGSS Nuzlocke AI + tactical synergy bosses',
        'philosophy_summary': 'Modern tactical Johto+Kanto difficulty hack: tight level caps, synergistic gym/Rocket teams, rich held items and strategic encounter design.',
        'version': '1.17',
    },
    {
        'slug': 'emerald_kaizo', 'file': 'ek', 'vanilla': 'em',
        'name': 'Pokemon Emerald Kaizo', 'base_game': 'Emerald',
        'base_gen': 3, 'dex_gen_max': 3, 'category': 'difficulty',
        'difficulty_modes': ['Normal'],
        'level_cap_style': 'hard_cap', 'battle_style_rule': 'forced_set',
        'ai_tier': 'Extreme Gen 3 Nuzlocke difficulty benchmark',
        'philosophy_summary': 'SHF extreme difficulty hack: study case for double-battle synergy, threat density, route gauntlet pacing, and where difficulty crosses into hyper-punishing.',
        'version': '1.0',
    },
    {
        'slug': 'firered_omega', 'file': 'fro', 'vanilla': 'fr',
        'name': 'Pokemon FireRed Omega', 'base_game': 'FireRed',
        'base_gen': 3, 'dex_gen_max': 3, 'category': 'difficulty',
        'difficulty_modes': ['Normal'],
        'level_cap_style': 'none', 'battle_style_rule': 'player_choice',
        'ai_tier': 'Drayano foundational Gen 3 Kanto overhaul (all 386 obtainable, curated 6-mon leaders)',
        'philosophy_summary': 'Drayano early blueprint: Elekid/Magby/Smoochum starters, weak-mon buffs, full 6-mon Gym Leaders & Kanto encounter variety.',
        'version': 'DX',
    },
    {
        'slug': 'blaze_black_1', 'file': 'bb', 'vanilla': 'bw',
        'name': 'Pokemon Blaze Black / Volt White', 'base_game': 'Black',
        'base_gen': 5, 'dex_gen_max': 5, 'category': 'difficulty',
        'difficulty_modes': ['Normal'],
        'level_cap_style': 'none', 'battle_style_rule': 'player_choice',
        'ai_tier': 'Drayano BW1 overhaul with extensive double/triple/rotation boss formats',
        'philosophy_summary': 'Drayano BW1 overhaul: early Unova variety, aggressive weak-line retyping & stat lifts, multi-format gym battles.',
        'version': '3.1',
    },
    {
        'slug': 'rising_ruby_sinking_sapphire', 'file': 'rrss', 'vanilla': 'em',
        'name': 'Pokemon Rising Ruby / Sinking Sapphire', 'base_game': 'Omega Ruby',
        'base_gen': 6, 'dex_gen_max': 6, 'category': 'difficulty',
        'difficulty_modes': ['Normal'],
        'level_cap_style': 'none', 'battle_style_rule': 'player_choice',
        'ai_tier': 'Drayano Gen 6 ORAS overhaul with Mega boss aces & rebalanced Hoenn curve',
        'philosophy_summary': 'Drayano Gen 6 ORAS design: Mega-equipped bosses, expanded Hoenn wild diversity, and modern move/ability access across Gens 1-6.',
        'version': '2.1',
    },
    {
        'slug': 'eternal_x_wilting_y', 'file': 'exwy', 'vanilla': 'bw2',
        'name': 'Pokemon Eternal X / Wilting Y (Insanity Rebalanced)', 'base_game': 'X/Y',
        'base_gen': 6, 'dex_gen_max': 6, 'category': 'difficulty',
        'difficulty_modes': ['Normal', 'Insanity'],
        'level_cap_style': 'none', 'battle_style_rule': 'player_choice',
        'ai_tier': 'Buffel Saft Gen 6 Kalos overhaul with competitive synergy & Mega bosses',
        'philosophy_summary': 'Buffel Saft Kalos blueprint: turns easy vanilla XY into a tactical Gen 6 experience with buffed underdogs, competitive held items, and themed Mega bosses.',
        'version': '2.1',
    },
    {
        'slug': 'photonic_sun_prismatic_moon', 'file': 'pspm', 'vanilla': 'bw2',
        'name': 'Pokemon Photonic Sun / Prismatic Moon', 'base_game': 'Ultra Sun',
        'base_gen': 7, 'dex_gen_max': 7, 'category': 'difficulty',
        'difficulty_modes': ['Normal'],
        'level_cap_style': 'none', 'battle_style_rule': 'player_choice',
        'ai_tier': 'Buffel Saft Gen 7 Alola overhaul (Totem & Kahuna synergy + Gen 1-7 buffs)',
        'philosophy_summary': 'Buffel Saft Alola design: maximizes strategic variety across Totems, Kahunas, and trials with accessible competitive tools and buffed underdogs.',
        'version': '1.0',
    },
    {
        'slug': 'luminescent_platinum', 'file': 'lumi', 'vanilla': 'pt',
        'name': 'Pokemon Luminescent Platinum', 'base_game': 'BDSP',
        'base_gen': 8, 'dex_gen_max': 4, 'category': 'difficulty',
        'difficulty_modes': ['Normal'],
        'level_cap_style': 'hard_cap', 'battle_style_rule': 'player_choice',
        'ai_tier': 'Modern Gen 8 BDSP port of Renegade Platinum with modern moves/abilities & curated boss AI',
        'philosophy_summary': 'Translates Drayano Renegade Platinum philosophy into modern Gen 8 mechanics with updated movesets, held items, and boss synergy.',
        'version': '2.0',
    },
]

MILESTONE_KEYWORDS = (
    'Leader', 'Gym', 'Champion', 'Elite Four', 'Rival', 'Boss', 'Admin', 'Executive',
    'Commander', 'Plasma', 'Galactic', 'Rocket', 'Aqua', 'Magma', 'Cheren', 'Roxie',
    'Burgh', 'Elesa', 'Clay', 'Skyla', 'Drayden', 'Marlon', 'Shauntal', 'Grimsley',
    'Caitlin', 'Marshal', 'Iris', 'Colress', 'Ghetsis', 'Hugh', 'Cynthia', 'Alder',
    'Roark', 'Gardenia', 'Fantina', 'Maylene', 'Crasher', 'Byron', 'Candice', 'Volkner',
    'Aaron', 'Bertha', 'Flint', 'Lucian', 'Cyrus', 'Mars', 'Jupiter', 'Saturn', 'Barry',
    'Falkner', 'Bugsy', 'Whitney', 'Morty', 'Chuck', 'Jasmine', 'Pryce', 'Clair',
    'Will', 'Koga', 'Bruno', 'Karen', 'Lance', 'Red', 'Blue', 'Silver', 'Giovanni',
    'Archer', 'Ariana', 'Petrel', 'Proton', 'Roxanne', 'Brawly', 'Wattson', 'Flannery',
    'Norman', 'Winona', 'Tate', 'Liza', 'Juan', 'Wallace', 'Steven', 'Sidney', 'Phoebe',
    'Glacia', 'Drake', 'Maxie', 'Archie', 'May', 'Brendan', 'Wally', 'N ',
)


def load_backup(name: str) -> dict:
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache_path = os.path.join(CACHE_DIR, f'{name}.json')
    if os.path.exists(cache_path):
        with open(cache_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    url = f'{BASE_URL}/{name}.js'
    req = urllib.request.Request(url, headers={'User-Agent': 'bb2-research'})
    with urllib.request.urlopen(req, timeout=30) as resp:
        txt = resp.read().decode('utf-8', errors='replace')
    data = json.loads(txt[txt.find('{'):].rstrip(';\r\n '))
    with open(cache_path, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    return data


def safe_int(v, default: int = 0) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def format_iv_ev(d: dict | None) -> str:
    if not isinstance(d, dict) or not d:
        return ''
    vals = [str(d.get(k, 0)) for k in ('hp', 'at', 'df', 'sa', 'sd', 'sp')]
    return '/'.join(vals)


def classify_milestone(tr_label: str) -> tuple[int, str | None]:
    if not any(k in tr_label for k in MILESTONE_KEYWORDS):
        return 0, None
    low = tr_label.lower()
    if 'champion' in low or 'cynthia' in low or 'red ' in low or 'iris' in low or 'lance' in low or 'steven' in low:
        return 1, 'champion'
    if 'elite four' in low or any(x in tr_label for x in ('Shauntal', 'Grimsley', 'Caitlin', 'Marshal', 'Aaron', 'Bertha', 'Flint', 'Lucian', 'Sidney', 'Phoebe', 'Glacia', 'Drake', 'Will', 'Karen')):
        return 1, 'e4'
    if 'leader' in low or 'gym' in low or any(x in tr_label for x in ('Cheren', 'Roxie', 'Burgh', 'Elesa', 'Clay', 'Skyla', 'Drayden', 'Marlon', 'Roark', 'Gardenia', 'Fantina', 'Maylene', 'Byron', 'Candice', 'Volkner', 'Falkner', 'Bugsy', 'Whitney', 'Morty', 'Chuck', 'Jasmine', 'Pryce', 'Clair', 'Roxanne', 'Brawly', 'Wattson', 'Flannery', 'Norman', 'Winona', 'Tate', 'Juan')):
        return 1, 'gym'
    if 'rival' in low or any(x in tr_label for x in ('Hugh', 'Barry', 'Silver', 'May ', 'Brendan', 'Wally', 'Blue ')):
        return 1, 'rival'
    if any(x in tr_label for x in ('Ghetsis', 'Colress', 'Cyrus', 'Giovanni', 'Maxie', 'Archie', 'Boss', 'Admin', 'Commander', 'Executive', 'Mars', 'Jupiter', 'Saturn', 'Archer', 'Ariana')):
        return 1, 'evil_boss'
    return 1, 'miniboss'


def ingest_hack(conn: sqlite3.Connection, cfg: dict):
    slug = cfg['slug']
    print(f"\n=== Ingesting {slug} ({cfg['file']} vs {cfg['vanilla']}) ===")
    hack_data = load_backup(cfg['file'])
    van_data = load_backup(cfg['vanilla'])

    conn.execute('DELETE FROM hacks WHERE slug = ?', (slug,))
    hack_id = conn.execute(
        '''INSERT INTO hacks (slug, name, base_game, base_gen, dex_gen_max, category,
           difficulty_modes, level_cap_style, battle_style_rule, ai_tier, source_url,
           philosophy_summary, version)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (
            slug, cfg['name'], cfg['base_game'], cfg['base_gen'], cfg['dex_gen_max'],
            cfg['category'], json.dumps(cfg['difficulty_modes']), cfg['level_cap_style'],
            cfg['battle_style_rule'], cfg['ai_tier'],
            f"https://github.com/hzla/Dynamic-Calc/blob/master/backups/{cfg['file']}.js",
            cfg['philosophy_summary'], cfg['version'],
        ),
    ).lastrowid

    # 1. Species changes vs vanilla
    sp_cnt = 0
    van_poks = van_data.get('poks', {})
    for sname, p in hack_data.get('poks', {}).items():
        if not sname.strip() or sname.strip() in ('Egg', 'Mt', 'MT', 'Bad Egg', '-----'):
            continue
        bs = p.get('bs', {})
        types = p.get('types', ['', ''])
        if not isinstance(bs, dict) or not bs:
            continue
        t1 = types[0] if len(types) > 0 else ''
        t2 = types[1] if len(types) > 1 else t1
        hp, atk, df, spa, spd, spe = (safe_int(bs.get(k)) for k in ('hp', 'at', 'df', 'sa', 'sd', 'sp'))
        bst = hp + atk + df + spa + spd + spe
        if bst == 0:
            continue
        vp = van_poks.get(sname)
        if vp and isinstance(vp.get('bs'), dict) and vp['bs']:
            vbs = vp['bs']
            vtypes = vp.get('types', ['', ''])
            vt1 = vtypes[0] if len(vtypes) > 0 else ''
            vt2 = vtypes[1] if len(vtypes) > 1 else vt1
            vhp, vatk, vdf, vspa, vspd, vspe = (safe_int(vbs.get(k)) for k in ('hp', 'at', 'df', 'sa', 'sd', 'sp'))
            vbst = vhp + vatk + vdf + vspa + vspd + vspe
            if (hp, atk, df, spa, spd, spe, t1, t2) == (vhp, vatk, vdf, vspa, vspd, vspe, vt1, vt2):
                continue
            tags = []
            if bst > vbst: tags.append('bst_buff')
            elif bst < vbst: tags.append('bst_nerf')
            if (t1, t2) != (vt1, vt2): tags.append('retype')
        else:
            vhp, vatk, vdf, vspa, vspd, vspe, vbst, vt1, vt2 = hp, atk, df, spa, spd, spe, bst, t1, t2
            tags = ['added_species']

        conn.execute(
            '''INSERT OR IGNORE INTO species_changes
               (hack_id, species_name, type1_old, type1_new, type2_old, type2_new,
                hp_old, hp_new, atk_old, atk_new, def_old, def_new,
                spa_old, spa_new, spd_old, spd_new, spe_old, spe_new,
                bst_old, bst_new, change_tags)
               VALUES (?,?,?,?,?,?, ?,?,?,?,?,?,?,?,?,?,?,?, ?,?, ?)''',
            (hack_id, sname.strip(), vt1, t1, vt2, t2,
             vhp, hp, vatk, atk, vdf, df, vspa, spa, vspd, spd, vspe, spe,
             vbst, bst, json.dumps(tags)),
        )
        sp_cnt += 1

    # 2. Move changes vs vanilla
    mv_cnt = 0
    van_moves = van_data.get('moves', {})
    for mname, m in hack_data.get('moves', {}).items():
        if not mname.strip() or mname.startswith('-'):
            continue
        t = m.get('type', '')
        cat = m.get('category', '')
        pwr = safe_int(m.get('basePower'))
        acc = safe_int(m.get('accuracy'))
        prio = safe_int(m.get('priority'))
        vm = van_moves.get(mname)
        if vm:
            vt = vm.get('type', '')
            vcat = vm.get('category', '')
            vpwr = safe_int(vm.get('basePower'))
            vacc = safe_int(vm.get('accuracy'))
            vprio = safe_int(vm.get('priority'))
            if (t, cat, pwr, acc, prio) == (vt, vcat, vpwr, vacc, vprio):
                continue
            is_custom = 0
            tags = []
            if pwr > vpwr: tags.append('power_buff')
            elif pwr < vpwr: tags.append('power_nerf')
            if acc > vacc: tags.append('acc_buff')
            if t != vt: tags.append('retype')
            if cat != vcat: tags.append('category_change')
            if prio != vprio: tags.append('priority_change')
        else:
            vt, vcat, vpwr, vacc, vprio = t, cat, pwr, acc, prio
            is_custom = 1
            tags = ['added_move']

        conn.execute(
            '''INSERT OR IGNORE INTO move_changes
               (hack_id, move_name, is_custom_or_new, type_old, type_new,
                category_old, category_new, power_old, power_new,
                accuracy_old, accuracy_new, priority_old, priority_new, change_tags)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (hack_id, mname.strip(), is_custom, vt, t, vcat, cat, vpwr, pwr, vacc, acc, vprio, prio, json.dumps(tags)),
        )
        mv_cnt += 1

    # 3. Trainers & parties reconstructed from formatted_sets grouped by tr_id (or trainer label)
    grouped: dict[str, dict] = {}
    for sp_name, tr_map in hack_data.get('formatted_sets', {}).items():
        if not isinstance(tr_map, dict):
            continue
        for raw_label, mon in tr_map.items():
            if not isinstance(mon, dict):
                continue
            tr_id_val = mon.get('tr_id')
            # Strip leading "Lvl XX " from trainer label
            clean_lbl = re.sub(r'^Lvl\s+\d+\s+', '', raw_label).strip()
            tkey = f"tr_{tr_id_val}" if tr_id_val is not None else clean_lbl
            g = grouped.setdefault(tkey, {
                'label': clean_lbl,
                'ai': str(mon.get('ai', '')),
                'btype': mon.get('battle_type', 'Singles'),
                'mons': [],
            })
            g['mons'].append((mon.get('sub_index', 99), sp_name, mon))

    tr_cnt = tp_cnt = 0
    for tkey, g in grouped.items():
        lbl = g['label']
        is_m, mtype = classify_milestone(lbl)
        btype = {'Singles': 'Single', 'Doubles': 'Double', 'Triples': 'Triple', 'Rotation': 'Rotation'}.get(g['btype'], g['btype'])
        tr_db_id = conn.execute(
            '''INSERT OR IGNORE INTO trainers
               (hack_id, trainer_key, trainer_name, difficulty_mode, is_milestone,
                milestone_type, battle_format, ai_flags)
               VALUES (?,?,?,'Normal',?,?,?,?)''',
            (hack_id, tkey, lbl, is_m, mtype, btype, g['ai']),
        ).lastrowid
        if not tr_db_id:
            continue
        tr_cnt += 1
        g['mons'].sort(key=lambda x: x[0])
        for slot_i, (_, sp_name, mon) in enumerate(g['mons'][:6], 1):
            moves = list(mon.get('moves') or [])
            moves = (moves + ['', '', '', ''])[:4]
            item = (mon.get('item', '') or '').strip()
            if item in ('None', 'No Item', '-', '-----'):
                item = ''
            conn.execute(
                '''INSERT OR IGNORE INTO trainer_pokemon
                   (trainer_id, slot_index, species_name, level, held_item, ability,
                    nature, ivs, evs, move1, move2, move3, move4)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                (tr_db_id, slot_i, sp_name, int(mon.get('level', 1) or 1), item,
                 mon.get('ability', '') or '', mon.get('nature', '') or '',
                 format_iv_ev(mon.get('ivs')), format_iv_ev(mon.get('evs')),
                 moves[0], moves[1], moves[2], moves[3]),
            )
            tp_cnt += 1

    conn.commit()
    print(f'  Inserted: {sp_cnt} species changes, {mv_cnt} move changes, {tr_cnt} trainers, {tp_cnt} trainer mons')


def main():
    conn = init_db(DEFAULT_DB_PATH, reset=False)
    for cfg in HACK_CONFIGS:
        ingest_hack(conn, cfg)
    conn.close()


if __name__ == '__main__':
    main()
