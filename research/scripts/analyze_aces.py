#!/usr/bin/env python3
"""
Empirical analysis of Signature Pokemon (Milestone Aces) across selected projects in
research/romhack_analysis.sqlite:
  1. Ace Spotlight Metrics by School: Level Delta, BST Delta vs teammates, Item %,
     Mega %, Setup %, Survival/Anti-Counter Item %.
  2. Canonical Ace Continuity: How Legacy, Drayano, Cascade W2, BB2 Redux, and BB2
     handle iconic Unova & Johto Gym Leader / Champion aces (and where BB2 displaced them!).
  3. Top Ace Item + Ability + Move Archetypes (what mechanically makes an Ace memorable).
"""
import sqlite3
from collections import Counter, defaultdict
from research.scripts.init_db import DEFAULT_DB_PATH
from research.scripts.synergy_and_story_study import fetch_team, fmt_mon, RESIST_BERRIES, SETUP_MOVES

SCHOOL = {
    'yellow_legacy': 'Legacy', 'crystal_legacy': 'Legacy', 'emerald_legacy': 'Legacy', 'xy_legacy': 'Legacy',
    'firered_omega': 'Drayano', 'sacred_gold_storm_silver': 'Drayano', 'blaze_black_1': 'Drayano',
    'bb2_redux_1_4': 'Drayano', 'renegade_platinum': 'Drayano', 'rising_ruby_sinking_sapphire': 'Drayano',
    'eternal_x_wilting_y': 'BuffelSaft', 'photonic_sun_prismatic_moon': 'BuffelSaft', 'inclement_emerald': 'BuffelSaft',
    'cascade_white_2': 'Tactical', 'radical_red_4_1': 'Tactical', 'sterling_silver': 'Tactical',
    'luminescent_platinum': 'Tactical', 'vintage_white_plus': 'Tactical', 'run_and_bun': 'Tactical',
    'bb2_v10_definitive': 'BB2_Base',
}


def main():
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    bb2_id = conn.execute("SELECT id FROM hacks WHERE slug='bb2_v10_definitive'").fetchone()[0]
    bst_map = {}
    for sp, bst in conn.execute("SELECT species_name, bst_new FROM species_changes WHERE hack_id=? AND form_name=''", (bb2_id,)):
        if bst:
            bst_map[sp.lower()] = bst

    print('=' * 98)
    print('1. ACE SPOTLIGHT METRICS BY CREATOR SCHOOL (LAST SLOT vs. TEAMMATES ON MILESTONES >=3 MONS)')
    print('=' * 98)
    stats = defaultdict(lambda: defaultdict(list))
    ace_items = Counter()
    for tid, slug, tn, bf in conn.execute('''
        SELECT t.id, h.slug, t.trainer_name, t.battle_format
        FROM trainers t JOIN hacks h ON h.id=t.hack_id
        WHERE t.is_milestone=1 AND t.difficulty_mode IN ('Normal', 'Hardcore')
    '''):
        sc = SCHOOL.get(slug)
        if not sc:
            continue
        team = fetch_team(conn, tid)
        if len(team) < 3:
            continue
        ace = team[-1]
        others = team[:-1]
        avg_lv = sum(m['lv'] for m in others) / len(others)
        stats[sc]['lv_delta'].append(ace['lv'] - avg_lv)
        ace_bst = bst_map.get(ace['sp'].lower(), 0)
        oth_bsts = [bst_map.get(m['sp'].lower(), 0) for m in others if bst_map.get(m['sp'].lower(), 0)]
        if ace_bst and oth_bsts:
            stats[sc]['bst_delta'].append(ace_bst - (sum(oth_bsts) / len(oth_bsts)))
        it = ace['item']
        stats[sc]['has_item'].append(1 if it else 0)
        is_mega = 1 if (it.lower().endswith('ite') or 'ite ' in it.lower() or 'mega' in ace['form'].lower()) and it != 'Eviolite' else 0
        stats[sc]['is_mega'].append(is_mega)
        stats[sc]['has_setup'].append(1 if set(ace['moves']) & SETUP_MOVES else 0)
        stats[sc]['has_resist_or_sash'].append(1 if (it in RESIST_BERRIES or it in ('Focus Sash', 'Sitrus Berry', 'Lum Berry', 'White Herb', 'Custap Berry')) else 0)
        if it:
            ace_items[it] += 1

    print(f'{"School":12s} {"Bosses":>7s} {"LvDelta":>8s} {"BSTDelta":>9s} {"Item%":>7s} {"Mega%":>7s} {"Setup%":>7s} {"AntiKO%":>8s}')
    for sc in ('Legacy', 'Drayano', 'BuffelSaft', 'Tactical', 'BB2_Base'):
        s = stats[sc]
        n = len(s['lv_delta'])
        if not n:
            continue
        lvd = sum(s['lv_delta']) / n
        bstd = sum(s['bst_delta']) / max(1, len(s['bst_delta']))
        print(f'{sc:12s} {n:7d} {lvd:+8.2f} {bstd:+9.1f} {100*sum(s["has_item"])/n:6.1f}% '
              f'{100*sum(s["is_mega"])/n:6.1f}% {100*sum(s["has_setup"])/n:6.1f}% '
              f'{100*sum(s["has_resist_or_sash"])/n:7.1f}%')

    print('\nTop 15 Non-Mega Held Items on Milestone Aces:')
    non_mega_items = [(k, v) for k, v in ace_items.most_common(40) if not (k.lower().endswith('ite') and k != 'Eviolite')][:15]
    print(' ', ', '.join(f'{k}({v})' for k, v in non_mega_items))

    print('\n' + '=' * 98)
    print('2. UNOVA ICONIC ACE CONTINUITY: BB2 Redux vs Cascade White 2 vs Boundless Black 2')
    print('=' * 98)
    unova_bosses = [
        ('Cheren', 'Herdier/Stoutland'),
        ('Roxie', 'Whirlipede/Scolipede'),
        ('Burgh', 'Leavanny'),
        ('Elesa', 'Zebstrika'),
        ('Clay', 'Excadrill'),
        ('Skyla', 'Swanna'),
        ('Drayden', 'Haxorus'),
        ('Marlon', 'Jellicent'),
        ('Colress', 'Klinklang'),
        ('Ghetsis', 'Hydreigon'),
        ('Iris', 'Haxorus'),
    ]
    print(f'{"Boss (Canon Ace)":28s} | {"bb2_redux_1_4":26s} | {"cascade_white_2":24s} | {"bb2_v10_definitive":26s}')
    for bname, canon in unova_bosses:
        cells = []
        for slug in ('bb2_redux_1_4', 'cascade_white_2', 'bb2_v10_definitive'):
            row = conn.execute('''
                SELECT t.id, t.trainer_name
                FROM trainers t JOIN hacks h ON h.id=t.hack_id
                WHERE h.slug=? AND t.is_milestone=1 AND t.trainer_name LIKE ?
                  AND t.trainer_name NOT LIKE '%Rematch%' AND t.trainer_name NOT LIKE '%PWT%'
                ORDER BY (SELECT MAX(level) FROM trainer_pokemon WHERE trainer_id=t.id) ASC
                LIMIT 1
            ''', (slug, f'%{bname}%')).fetchone()
            if not row:
                cells.append('-')
                continue
            team = fetch_team(conn, row[0])
            if not team:
                cells.append('-')
                continue
            ace = team[-1]
            # Check if a Mega sits in slot 5 of 6 (like BB2 Drayden/Marlon/Colress/Ghetsis)
            mega_note = ''
            for m in team[:-1]:
                if m['item'].lower().endswith('ite') and m['item'] != 'Eviolite':
                    mega_note = f' (+M-{m["sp"]})'
            it = f"@{ace['item']}" if ace['item'] else ''
            cells.append(f"{ace['sp']} Lv{ace['lv']}{it}{mega_note}"[:26])
        print(f'{f"{bname} ({canon})":28s} | {cells[0]:26s} | {cells[1]:24s} | {cells[2]:26s}')

    print('\n' + '=' * 98)
    print('3. VERBATIM EXAMPLES OF GREAT SIGNATURE ACES (ANTI-COUNTER + PAYOFF DESIGN)')
    print('=' * 98)
    examples = [
        ('renegade_platinum', 'Champion Cynthia'),
        ('bb2_redux_1_4', 'Leader Clay'),
        ('bb2_redux_1_4', 'Leader Drayden'),
        ('bb2_redux_1_4', 'Champion Iris'),
        ('xy_legacy', 'Korrina'),
        ('xy_legacy', 'Wulfric'),
        ('crystal_legacy', 'Whitney'),
        ('sacred_gold_storm_silver', 'Leader Clair'),
        ('bb2_v10_definitive', 'Iris'),
    ]
    for slug, kw in examples:
        row = conn.execute('''
            SELECT t.id, t.trainer_name FROM trainers t JOIN hacks h ON h.id=t.hack_id
            WHERE h.slug=? AND t.is_milestone=1 AND t.trainer_name LIKE ?
            ORDER BY (SELECT MAX(level) FROM trainer_pokemon WHERE trainer_id=t.id) ASC LIMIT 1
        ''', (slug, f'%{kw}%')).fetchone()
        if not row:
            continue
        team = fetch_team(conn, row[0])
        if len(team) < 2:
            continue
        ace = team[-1]
        print(f'  [{slug:22s}] {row[1]:20s} -> ACE: {fmt_mon(ace)}')

    conn.close()


if __name__ == '__main__':
    main()
