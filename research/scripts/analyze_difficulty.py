#!/usr/bin/env python3
"""
Quantitative & Structural Dissection of Battle Difficulty across the full ROM-hack spectrum:
  Legacy (xy_legacy, emerald_legacy)
  -> Drayano (renegade_platinum, bb2_redux_1_4)
  -> Tactical Gen 4/5 (cascade_white_2, sterling_silver, vintage_white_plus)
  -> Radical Red 4.1 (Normal vs Hardcore side-by-side!)
  -> Kaizo / Puzzle Peak (run_and_bun, emerald_kaizo)

Measures 6 hard mathematical levers of difficulty:
  1. Route Tax (regular route trainer lethality: team size, items, custom moves, hazards/pivots/priority)
  2. Milestone Action-Economy Density (priority, pivots, hazards, sash/sturdy, resist berries, Choice/LO)
  3. Anti-Switch-In Coverage Index (distinct offensive move types per mon)
  4. Power Density Curve (average enemy Pokémon BST at Early / Mid / Late / Endgame level brackets)
  5. Exact Radical Red Normal vs. Hardcore boss diff (same bosses side by side)
  6. Verbatim Run & Bun route & boss puzzle anatomy (zero-EV tactical chess)
"""
import sqlite3
from collections import Counter, defaultdict
from research.scripts.init_db import DEFAULT_DB_PATH
from research.scripts.synergy_and_story_study import fetch_team, fmt_mon, RESIST_BERRIES

PRIORITY_MOVES = {
    'Fake Out', 'First Impression', 'Extreme Speed', 'Quick Attack', 'Aqua Jet',
    'Bullet Punch', 'Mach Punch', 'Ice Shard', 'Shadow Sneak', 'Sucker Punch',
    'Vacuum Wave', 'Accelerock', 'Water Shuriken', 'Jet Punch', 'Grassy Glide',
    'Zippy Zap', 'Feint', 'Protect', 'Detect', 'Spiky Shield', 'King\'s Shield',
}
PIVOT_MOVES = {'U-turn', 'Volt Switch', 'Flip Turn', 'Parting Shot', 'Baton Pass', 'Teleport', 'Chilly Reception'}
HAZARD_MOVES = {'Stealth Rock', 'Spikes', 'Toxic Spikes', 'Sticky Web'}
SPEED_CTRL = {'Tailwind', 'Trick Room', 'Icy Wind', 'Electroweb', 'Sticky Web', 'Rock Tomb', 'Bulldoze', 'Thunder Wave', 'Glare', 'Nuzzle'}
OFFENSIVE_ITEMS = {'Life Orb', 'Choice Band', 'Choice Specs', 'Choice Scarf', 'Expert Belt', 'Muscle Band', 'Wise Glasses'}
SURVIVAL_ITEMS = {'Focus Sash', 'Leftovers', 'Sitrus Berry', 'Assault Vest', 'Eviolite', 'Air Balloon', 'Weakness Policy', 'White Herb'} | RESIST_BERRIES

SPECTRUM = [
    ('xy_legacy', 'Normal'),
    ('renegade_platinum', 'Normal'),
    ('bb2_redux_1_4', 'Normal'),
    ('cascade_white_2', 'Normal'),
    ('sterling_silver', 'Normal'),
    ('vintage_white_plus', 'Normal'),
    ('radical_red_4_1', 'Normal'),
    ('radical_red_4_1', 'Hardcore'),
    ('run_and_bun', 'Hardcore'),
    ('emerald_kaizo', 'Normal'),
]


def main():
    conn = sqlite3.connect(DEFAULT_DB_PATH)

    # Reference BST and move-type lookup from bb2_v10_definitive + radical_red_4_1
    bb2_id = conn.execute("SELECT id FROM hacks WHERE slug='bb2_v10_definitive'").fetchone()[0]
    bst_map = {}
    for sp, bst in conn.execute("SELECT species_name, bst_new FROM species_changes WHERE hack_id=? AND form_name=''", (bb2_id,)):
        if bst:
            bst_map[sp.lower()] = bst
    mv_type = {}
    mv_cat = {}
    for mn, ty, cat in conn.execute("SELECT move_name, type_new, category_new FROM move_changes WHERE hack_id=?", (bb2_id,)):
        if mn and ty:
            mv_type[mn.lower()] = ty
            mv_cat[mn.lower()] = cat or ''

    print('=' * 100)
    print('1. ROUTE TAX: HOW LETHAL ARE NON-MILESTONE (REGULAR ROUTE) TRAINERS?')
    print('=' * 100)
    print(f'{"Hack (Mode)":28s} {"Routes":>7s} {"AvgMon":>7s} {"Item%":>7s} {"4Mv%":>7s} {"Prio%":>7s} {"Piv%":>7s} {"Haz%":>6s}')
    for slug, dmode in SPECTRUM:
        rows = conn.execute('''
            SELECT t.id FROM trainers t JOIN hacks h ON h.id=t.hack_id
            WHERE h.slug=? AND t.difficulty_mode=? AND t.is_milestone=0
        ''', (slug, dmode)).fetchall()
        if not rows:
            continue
        n_tr = len(rows)
        mons = 0
        items = four_mv = prio = piv = haz = 0
        for (tid,) in rows:
            team = fetch_team(conn, tid)
            for m in team:
                mons += 1
                if m['item']:
                    items += 1
                if len(m['moves']) >= 4:
                    four_mv += 1
                ms = set(m['moves'])
                if ms & PRIORITY_MOVES:
                    prio += 1
                if ms & PIVOT_MOVES:
                    piv += 1
                if ms & HAZARD_MOVES:
                    haz += 1
        if mons == 0:
            continue
        lbl = f'{slug} ({dmode[:4]})'
        print(f'{lbl:28s} {n_tr:7d} {mons/n_tr:7.2f} {100*items/mons:6.1f}% {100*four_mv/mons:6.1f}% '
              f'{100*prio/mons:6.1f}% {100*piv/mons:6.1f}% {100*haz/mons:5.1f}%')

    print('\n' + '=' * 100)
    print('2. MILESTONE ACTION-ECONOMY & ANTI-SWITCH-IN COVERAGE DENSITY')
    print('=' * 100)
    print(f'{"Hack (Mode)":28s} {"Boss":>5s} {"AvgM":>5s} {"Item%":>6s} {"OffIt%":>7s} {"Surv%":>6s} {"Prio%":>6s} {"Piv%":>6s} {"SpdC%":>6s} {"CovTyp":>7s}')
    for slug, dmode in SPECTRUM:
        rows = conn.execute('''
            SELECT t.id FROM trainers t JOIN hacks h ON h.id=t.hack_id
            WHERE h.slug=? AND t.difficulty_mode=? AND t.is_milestone=1
        ''', (slug, dmode)).fetchall()
        if not rows:
            continue
        mons = items = off_it = surv_it = prio = piv = spdc = 0
        cov_types_sum = 0
        cov_mons = 0
        for (tid,) in rows:
            for m in fetch_team(conn, tid):
                mons += 1
                if m['item']:
                    items += 1
                if m['item'] in OFFENSIVE_ITEMS:
                    off_it += 1
                if m['item'] in SURVIVAL_ITEMS:
                    surv_it += 1
                ms = set(m['moves'])
                if ms & PRIORITY_MOVES:
                    prio += 1
                if ms & PIVOT_MOVES:
                    piv += 1
                if ms & SPEED_CTRL or m['item'] == 'Choice Scarf':
                    spdc += 1
                atk_types = {mv_type[x.lower()] for x in m['moves'] if x.lower() in mv_type and mv_cat.get(x.lower()) in ('Physical', 'Special')}
                if m['moves']:
                    cov_types_sum += len(atk_types)
                    cov_mons += 1
        if mons == 0:
            continue
        lbl = f'{slug} ({dmode[:4]})'
        print(f'{lbl:28s} {len(rows):5d} {mons/len(rows):5.1f} {100*items/mons:5.1f}% {100*off_it/mons:6.1f}% '
              f'{100*surv_it/mons:5.1f}% {100*prio/mons:5.1f}% {100*piv/mons:5.1f}% {100*spdc/mons:5.1f}% '
              f'{cov_types_sum/max(1,cov_mons):7.2f}')

    print('\n' + '=' * 100)
    print('3. POWER DENSITY CURVE: AVERAGE MILESTONE POKEMON BST BY LEVEL BRACKET')
    print('=' * 100)
    brackets = [('Early (1-25)', 1, 25), ('Mid (26-45)', 26, 45), ('Late (46-65)', 46, 65), ('End (66+)', 66, 120)]
    print(f'{"Hack (Mode)":28s}' + ''.join(f'{b[0]:>16s}' for b in brackets))
    for slug, dmode in SPECTRUM:
        line = f'{f"{slug} ({dmode[:4]})":28s}'
        for _, lo, hi in brackets:
            rows = conn.execute('''
                SELECT tp.species_name FROM trainer_pokemon tp
                JOIN trainers t ON t.id=tp.trainer_id
                JOIN hacks h ON h.id=t.hack_id
                WHERE h.slug=? AND t.difficulty_mode=? AND t.is_milestone=1
                  AND tp.level BETWEEN ? AND ?
            ''', (slug, dmode, lo, hi)).fetchall()
            vals = [bst_map[r[0].lower()] for r in rows if r[0].lower() in bst_map]
            if vals:
                line += f'{f"{sum(vals)/len(vals):.0f} (n={len(vals)})":>16s}'
            else:
                line += f'{"-":>16s}'
        print(line)

    print('\n' + '=' * 100)
    print('4. RADICAL RED 4.1: EXACT NORMAL vs. HARDCORE BOSS DIFF (SAME BOSSES SIDE BY SIDE)')
    print('=' * 100)
    for kw in ['Leader Brock', 'Leader Misty', 'Leader Lt. Surge', 'Leader Sabrina', 'Leader Blaine']:
        print(f'\n  >>> {kw} <<<')
        for dm in ('Normal', 'Hardcore'):
            row = conn.execute('''
                SELECT t.id, t.trainer_name, COALESCE(l.name,''), t.level_cap
                FROM trainers t JOIN hacks h ON h.id=t.hack_id
                LEFT JOIN locations l ON l.id=t.location_id
                WHERE h.slug='radical_red_4_1' AND t.difficulty_mode=? AND t.trainer_name LIKE ?
                ORDER BY t.id ASC LIMIT 1
            ''', (dm, f'%{kw}%')).fetchone()
            if not row:
                continue
            tid, tn, loc, cap = row
            team = fetch_team(conn, tid)
            bsts = [bst_map.get(m['sp'].lower(), 0) for m in team if bst_map.get(m['sp'].lower(), 0)]
            avg_b = sum(bsts) / max(1, len(bsts))
            print(f'    [{dm:8s}] {tn} (Cap {cap}, avgBST={avg_b:.0f}):')
            for m in team:
                print(f'      {m["slot"]}. {fmt_mon(m)}')

    print('\n' + '=' * 100)
    print('5. RUN & BUN (DEKZEH): VERBATIM ROUTE & BOSS PUZZLE ANATOMY (ZERO-EV CHESS DESIGN)')
    print('=' * 100)
    for kw in ['Leader Roxanne', 'Leader Brawly', 'Leader Wattson', 'Leader Flannery', 'Leader Norman', 'Leader Tate']:
        row = conn.execute('''
            SELECT t.id, t.trainer_name, t.battle_format, t.context_notes
            FROM trainers t JOIN hacks h ON h.id=t.hack_id
            WHERE h.slug='run_and_bun' AND t.trainer_name LIKE ?
            ORDER BY t.id ASC LIMIT 1
        ''', (f'%{kw}%',)).fetchone()
        if not row:
            continue
        tid, tn, bf, ctx = row
        team = fetch_team(conn, tid)
        print(f'\n  [run_and_bun] {tn} ({bf}, {ctx}):')
        for m in team:
            print(f'    {m["slot"]}. {fmt_mon(m)}')

    # Also show 4 representative early/mid Run & Bun REGULAR ROUTE trainers!
    print('\n  --- Representative Run & Bun REGULAR ROUTE Trainers (Why Routes Are Dangerous!) ---')
    for lo, hi in [(10, 16), (25, 32), (45, 55), (70, 80)]:
        row = conn.execute('''
            SELECT t.id, t.trainer_name, t.battle_format
            FROM trainers t JOIN hacks h ON h.id=t.hack_id
            JOIN trainer_pokemon tp ON tp.trainer_id=t.id
            WHERE h.slug='run_and_bun' AND t.is_milestone=0
            GROUP BY t.id
            HAVING AVG(tp.level) BETWEEN ? AND ? AND COUNT(tp.id) >= 3
            ORDER BY t.id ASC LIMIT 1
        ''', (lo, hi)).fetchone()
        if not row:
            continue
        tid, tn, bf = row
        team = fetch_team(conn, tid)
        print(f'    Route [{tn}] ({bf}): ' + ' | '.join(fmt_mon(m) for m in team))

    conn.close()


if __name__ == '__main__':
    main()
