#!/usr/bin/env python3
"""
Analyze how Mega Evolutions, G-Max-as-Mega forms, Primals, Z-Moves, and Regional Forms
are used across our 21-hack SQLite database AND inside Boundless Black 2 Definitive.
"""
import json
import re
import sqlite3
from collections import Counter, defaultdict

from research.scripts.init_db import DEFAULT_DB_PATH
from research.scripts.synergy_and_story_study import fetch_team

MEGA_HACKS = [
    ('xy_legacy', 'Normal'),
    ('eternal_x_wilting_y', 'Normal'),
    ('rising_ruby_sinking_sapphire', 'Normal'),
    ('photonic_sun_prismatic_moon', 'Normal'),
    ('inclement_emerald', 'Normal'),
    ('radical_red_4_1', 'Normal'),
    ('radical_red_4_1', 'Hardcore'),
    ('run_and_bun', 'Hardcore'),
    ('bb2_v10_definitive', 'Normal'),
]


def is_mega_mon(m: dict) -> bool:
    it = (m['item'] or '').lower()
    fm = (m['form'] or '').lower()
    sp = (m['sp'] or '').lower()
    if 'mega' in fm or 'mega' in sp or 'primal' in fm or 'primal' in sp or 'gmax' in fm or 'g-max' in fm:
        return True
    if it.endswith('ite') or it.endswith('ite x') or it.endswith('ite y') or it in ('red orb', 'blue orb', 'ultranecrozium z'):
        if it not in ('eviolite', 'air balloon', 'white herb', 'bright powder'):
            return True
    return False


def is_zmove_item(item: str) -> bool:
    it = (item or '').lower()
    return it.endswith('ium z') or it.endswith(' z')


def is_regional(m: dict) -> str:
    txt = f"{m['sp']} {m['form']}".lower()
    for tag in ('alola', 'galar', 'hisui', 'paldea'):
        if tag in txt:
            return tag
    return ''


def main():
    conn = sqlite3.connect(DEFAULT_DB_PATH)

    print('=' * 98)
    print('1. MEGA / PRIMAL / G-MAX / Z-MOVE USAGE ACROSS MILESTONE BOSSES')
    print('=' * 98)
    print(f'{"Hack (Mode)":32s} {"Boss":>5s} {"WithMega":>9s} {"1stLv":>6s} {"Lead%":>7s} {"Ace%":>7s} {"Z-Move":>7s} {"Regional":>9s}')
    for slug, dmode in MEGA_HACKS:
        rows = conn.execute('''
            SELECT t.id, t.trainer_name, t.split_index, t.level_cap
            FROM trainers t JOIN hacks h ON h.id=t.hack_id
            WHERE h.slug=? AND t.difficulty_mode=? AND t.is_milestone=1
            ORDER BY t.id
        ''', (slug, dmode)).fetchall()
        if not rows:
            continue
        bosses_with_mega = 0
        first_mega_lv = 999
        first_mega_boss = ''
        mega_leads = 0
        mega_aces = 0
        mega_total = 0
        z_bosses = 0
        reg_mons = 0
        mega_species = Counter()
        for tid, tn, sp_idx, cap in rows:
            team = fetch_team(conn, tid)
            if not team:
                continue
            has_m = False
            has_z = False
            for idx, m in enumerate(team):
                if is_regional(m):
                    reg_mons += 1
                if is_zmove_item(m['item']):
                    has_z = True
                if is_mega_mon(m):
                    has_m = True
                    mega_total += 1
                    mega_species[f"{m['sp']}{'('+m['form']+')' if m['form'] else ''}@{m['item']}"] += 1
                    if idx == 0:
                        mega_leads += 1
                    if idx == len(team) - 1:
                        mega_aces += 1
                    if m['lv'] < first_mega_lv:
                        first_mega_lv = m['lv']
                        first_mega_boss = f"{tn} ({m['sp']}@{m['item']} Lv{m['lv']})"
            if has_m:
                bosses_with_mega += 1
            if has_z:
                z_bosses += 1

        lbl = f'{slug} ({dmode[:4]})'
        lead_p = f'{100*mega_leads/max(1,mega_total):.0f}%' if mega_total else '-'
        ace_p = f'{100*mega_aces/max(1,mega_total):.0f}%' if mega_total else '-'
        f_lv = str(first_mega_lv) if first_mega_lv < 999 else '-'
        print(f'{lbl:32s} {len(rows):5d} {bosses_with_mega:9d} {f_lv:>6s} {lead_p:>7s} {ace_p:>7s} {z_bosses:7d} {reg_mons:9d}')
        if first_mega_boss:
            print(f'    earliest mega: {first_mega_boss}')

    print('\n' + '=' * 98)
    print('2. BOUNDLESS BLACK 2: ALL MEGA / G-MAX / SPECIAL FORMS IN #dexdata & MEGA STONE TIMING')
    print('=' * 98)
    html = open('research/sources/bb2_official_docs.html').read()
    D = json.loads(re.search(r'<script[^>]*id="dexdata"[^>]*>(.*?)</script>', html, re.S).group(1))
    megas = []
    regionals = Counter()
    specials = []
    for m in D['mons']:
        n = m['n']
        if 'Mega ' in n or 'Primal ' in n:
            megas.append((n, sum(m['s']), [D['abilities'].get(str(a), ['?'])[0] for a in m.get('a', [])]))
        elif any(x in n for x in ('G-Max', 'Gigantamax', 'Eternamax')):
            specials.append((n, sum(m['s'])))
        for r in ('Alolan', 'Galarian', 'Hisuian', 'Paldean'):
            if r in n:
                regionals[r] += 1
    print(f'BB2 Mega/Primal forms: {len(megas)} | G-Max forms: {len(specials)} | Regionals: {dict(regionals)}')
    # Highlight Legends Z-A / Gen 6-9 / custom Megas in BB2!
    za_or_custom = [x for x in megas if any(k in x[0] for k in (
        'Dragonite', 'Meganium', 'Feraligatr', 'Emboar', 'Excadrill', 'Scolipede', 'Chandelure',
        'Chesnaught', 'Delphox', 'Greninja', 'Pyroar', 'Floette', 'Malamar', 'Barbaracle',
        'Dragalge', 'Hawlucha', 'Zygarde', 'Drampa', 'Falinks', 'Clefable', 'Victreebel',
        'Starmie', 'Skarmory', 'Froslass', 'Eelektross', 'Scrafty', 'Pyroar', 'Raichu',
        'Chimecho', 'Baxcalibur', 'Darkrai', 'Heatran', 'Zeraora', 'Tatsugiri', 'Glimmora',
    ))]
    print(f'BB2 Legends Z-A / Custom Megas ({len(za_or_custom)}):')
    for n, bst, abs_list in za_or_custom[:25]:
        print(f'  {n:26s} BST={bst} | Abil={abs_list}')

    # Check Mega Ring / Mega Stone acquisition in BB2 official docs (key-items & secrets panels only!)
    print('\n--- BB2 Official Docs: Mega Ring & Mega Stones (key-items / secrets) ---')
    for pid in ('key-items', 'secrets'):
        m_pan = re.search(rf'<main id="{pid}"[^>]*>(.*?)</main>', html, re.S)
        if not m_pan:
            continue
        txt_pan = re.sub(r'<[^>]+>', ' ', m_pan.group(1))
        txt_pan = re.sub(r'\s+', ' ', txt_pan)
        for kw in ('Mega Ring', 'Mega Bracelet', 'Mega Stone'):
            idx = txt_pan.lower().find(kw.lower())
            if idx >= 0:
                print(f'  [{pid} -> {kw}]: {txt_pan[max(0,idx-40):idx+220]}')
        # Find explicit Mega Stone names
        stones = sorted(set(re.findall(r'\b[A-Z][a-z]+ite(?:\s+[XY])?\b', txt_pan)))
        stones = [s for s in stones if s not in ('White', 'Site', 'Bite', 'Kite', 'Spite', 'Quite', 'Write', 'Granite', 'Stalagmite')]
        if stones:
            print(f'  [{pid}] Mega Stones mentioned ({len(stones)}): {stones[:20]}')

    print('\n' + '=' * 98)
    print('3. RADICAL RED 4.1: G-MAX-AS-MEGA & CUSTOM MEGA FORMS ON BOSSES')
    print('=' * 98)
    for row in conn.execute('''
        SELECT DISTINCT tp.species_name, tp.form_name, tp.held_item, tp.ability, t.trainer_name, t.difficulty_mode, tp.level
        FROM trainer_pokemon tp
        JOIN trainers t ON t.id=tp.trainer_id
        JOIN hacks h ON h.id=t.hack_id
        WHERE h.slug='radical_red_4_1'
          AND (tp.held_item LIKE '%ite' OR tp.held_item LIKE '%ite %' OR tp.form_name LIKE '%Mega%' OR tp.species_name LIKE '%Mega%')
          AND tp.held_item != 'Eviolite'
        ORDER BY tp.level ASC LIMIT 35
    '''):
        print(f'  Lv{row[6]:2d} [{row[5]:8s}] {row[4]:28s}: {row[0]} {row[1]} @{row[2]} [{row[3]}]')

    print('\n' + '=' * 98)
    print('4. RUN & BUN: MEGA PROGRESSION (WHEN DO BOSSES USE MEGAS & IN WHAT ROLE?)')
    print('=' * 98)
    for row in conn.execute('''
        SELECT tp.level, t.trainer_name, tp.slot_index,
               (SELECT COUNT(*) FROM trainer_pokemon WHERE trainer_id=t.id) AS sz,
               tp.species_name, tp.form_name, tp.held_item, tp.ability,
               tp.move1, tp.move2, tp.move3, tp.move4
        FROM trainer_pokemon tp
        JOIN trainers t ON t.id=tp.trainer_id
        JOIN hacks h ON h.id=t.hack_id
        WHERE h.slug='run_and_bun'
          AND (tp.form_name LIKE '%Mega%' OR tp.held_item LIKE '%ite' OR tp.held_item LIKE '%ite %')
          AND tp.held_item != 'Eviolite'
        ORDER BY tp.level ASC LIMIT 25
    '''):
        lv, tn, slot, sz, sp, fm, it, ab, m1, m2, m3, m4 = row
        role = 'LEAD' if slot == 1 else ('ACE' if slot == sz else f'S{slot}/{sz}')
        print(f'  Lv{lv:3d} [{role:4s}] {tn:26s}: {sp}({fm}) @{it} [{ab}] ({m1}, {m2}, {m3}, {m4})')

    conn.close()


if __name__ == '__main__':
    main()
