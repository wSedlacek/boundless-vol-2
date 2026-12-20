#!/usr/bin/env python3
"""
Deep Research Pass 2 on research/romhack_analysis.sqlite:
  1. Johto Milestones (Falkner..Clair, E4, Red) across Crystal Legacy, SGSS, Sterling Silver,
     and Boundless Black 2 Definitive (level curves, team sizes, synergy patterns).
  2. Route Trainer Class Identity & Micro-Themes across X&Y Legacy, Cascade White 2,
     BB2 Vol. II, and Renegade Platinum (how regular trainers embody their class & teach).
  3. Encounter Ecology & BST Power Curves across splits (BB2 vs X&Y Legacy vs Emerald Legacy
     vs Radical Red vs Cascade White 2) — spotting early stat-stick leaks & route bloat.
"""
import sqlite3
from collections import Counter, defaultdict
from research.scripts.init_db import DEFAULT_DB_PATH
from research.scripts.synergy_and_story_study import fetch_team, fmt_mon, classify_synergies

JOHTO_BOSSES = [
    'Falkner', 'Bugsy', 'Whitney', 'Morty', 'Chuck', 'Jasmine', 'Pryce', 'Clair',
    'Will', 'Koga', 'Bruno', 'Karen', 'Lance', 'Red',
]

BB2_LOC_SPLIT = {
    'Route 19': 0, 'Route 20': 0, 'Floccesy Ranch': 0, 'Aspertia City': 0, 'Pledge Grove': 0,
    'Virbank Complex': 1, 'Virbank City': 1,
    'Castelia Sewers': 2, 'Castelia City': 2, 'Relic Passage': 2,
    'Route 4': 3, 'Desert Resort': 3, 'Relic Castle': 3, 'Route 5': 3, 'Route 16': 3, 'Lostlorn Forest': 3,
    'Driftveil Drawbridge': 4, 'Route 6': 4,
    'Chargestone Cave': 5, 'Mistralton Cave': 5, 'Route 7': 5, 'Celestial Tower': 5,
    'Reversal Mountain': 6, 'Strange House': 6, 'Undella Bay': 6, 'Route 14': 6, 'Route 13': 6,
    'Route 12': 6, 'Village Bridge': 6, 'Route 11': 6, 'Route 9': 6, 'Abundant Shrine': 6,
    'Seaside Cave': 7, 'Humilau City': 7, 'Route 21': 7, 'Route 22': 7,
    'Giant Chasm': 8, 'Route 23': 8, 'Victory Road': 8,
}


def main():
    conn = sqlite3.connect(DEFAULT_DB_PATH)

    print('=' * 96)
    print('1. JOHTO MILESTONE CURVE & TEAM ANATOMY: Crystal Legacy vs SGSS vs Sterling Silver vs BB2')
    print('=' * 96)
    jhacks = ['crystal_legacy', 'sacred_gold_storm_silver', 'sterling_silver', 'bb2_v10_definitive']
    hdr = f'{"Boss":10s}' + ''.join(f'{h[:18]:>21s}' for h in jhacks)
    print(hdr)
    for boss in JOHTO_BOSSES:
        line = f'{boss:10s}'
        for slug in jhacks:
            rows = conn.execute('''
                SELECT t.id, t.trainer_name, COUNT(tp.id), MIN(tp.level), MAX(tp.level)
                FROM trainers t JOIN hacks h ON h.id=t.hack_id
                JOIN trainer_pokemon tp ON tp.trainer_id=t.id
                WHERE h.slug=? AND (t.trainer_name LIKE ? OR t.trainer_class LIKE ?)
                  AND t.trainer_name NOT LIKE '%2%' AND t.trainer_name NOT LIKE '%Rematch%'
                GROUP BY t.id
                ORDER BY CASE WHEN t.is_milestone=1 THEN 0 ELSE 1 END, MIN(tp.level) ASC
                LIMIT 1
            ''', (slug, f'%{boss}%', f'%{boss}%')).fetchall()
            if not rows:
                line += f'{"-":>21s}'
            else:
                tid, tn, cnt, mn, mx = rows[0]
                line += f'{f"{cnt}m Lv{mn}-{mx}":>21s}'
        print(line)

    print('\n--- Verbatim Johto Standouts (Sterling Silver & Crystal Legacy & BB2 Johto) ---')
    for slug, kw in [
        ('sterling_silver', 'Whitney'),
        ('sterling_silver', 'Morty'),
        ('sterling_silver', 'Jasmine'),
        ('sterling_silver', 'Clair'),
        ('crystal_legacy', 'Jasmine'),
        ('crystal_legacy', 'Clair'),
        ('bb2_v10_definitive', 'Falkner'),
        ('bb2_v10_definitive', 'Whitney'),
        ('bb2_v10_definitive', 'Clair'),
        ('bb2_v10_definitive', 'Red'),
    ]:
        row = conn.execute('''
            SELECT t.id, t.trainer_name, t.battle_format, COALESCE(l.name,'')
            FROM trainers t JOIN hacks h ON h.id=t.hack_id
            LEFT JOIN locations l ON l.id=t.location_id
            WHERE h.slug=? AND t.trainer_name LIKE ? AND t.trainer_name NOT LIKE '%Rematch%'
            ORDER BY CASE WHEN t.is_milestone=1 THEN 0 ELSE 1 END, t.id ASC LIMIT 1
        ''', (slug, f'%{kw}%')).fetchone()
        if not row:
            continue
        tid, tn, bf, loc = row
        team = fetch_team(conn, tid)
        tags = classify_synergies(team, bf or 'Single')
        print(f'\n  [{slug}] {tn} ({bf}) | Synergies: {", ".join(tags) or "classic"}')
        for m in team:
            print(f'    {m["slot"]}. {fmt_mon(m)}')

    print('\n' + '=' * 96)
    print('2. ROUTE TRAINER CLASS IDENTITY & MICRO-THEMES (NON-MILESTONE TRAINERS)')
    print('=' * 96)
    for slug, classes in [
        ('cascade_white_2', ['Harlequin', 'Doctor', 'Scientist', 'Hiker', 'Musician', 'Roughneck', 'Ace Trainer']),
        ('xy_legacy', ['Hex Maniac', 'Scientist', 'Battle Girl', 'Sky Trainer', 'Psychic', 'Artist', 'Ranger']),
    ]:
        print(f'\n  --- [{slug}] Class Fingerprints ---')
        for cls in classes:
            rows = conn.execute('''
                SELECT t.id, t.trainer_name, COALESCE(l.name,'')
                FROM trainers t JOIN hacks h ON h.id=t.hack_id
                LEFT JOIN locations l ON l.id=t.location_id
                WHERE h.slug=? AND t.is_milestone=0 AND t.trainer_class LIKE ?
                ORDER BY t.id ASC
            ''', (slug, f'%{cls}%')).fetchall()
            if not rows:
                continue
            sp_c = Counter()
            mv_c = Counter()
            it_c = Counter()
            sizes = []
            sample_line = ''
            for tid, tn, loc in rows:
                team = fetch_team(conn, tid)
                if not team:
                    continue
                sizes.append(len(team))
                for m in team:
                    sp_c[m['sp']] += 1
                    for mv in m['moves']:
                        mv_c[mv] += 1
                    if m['item']:
                        it_c[m['item']] += 1
                if not sample_line and any(m['moves'] for m in team):
                    sample_line = f"{tn}@{loc or '?'}: " + ' | '.join(
                        f"{m['sp']} Lv{m['lv']}" + (f"@{m['item']}" if m['item'] else '') + f"({','.join(m['moves'][:3])})"
                        for m in team[:4]
                    )
            if not sizes:
                continue
            top_sp = ', '.join(f'{k}({v})' for k, v in sp_c.most_common(4))
            top_mv = ', '.join(f'{k}({v})' for k, v in mv_c.most_common(4))
            top_it = ', '.join(f'{k}({v})' for k, v in it_c.most_common(3)) or 'none'
            print(f'    {cls:13s} (n={len(sizes):2d}, avg {sum(sizes)/len(sizes):.1f}m): sp=[{top_sp}] | mv=[{top_mv}] | it=[{top_it}]')
            if sample_line:
                print(f'      ex: {sample_line}')

    print('\n' + '=' * 96)
    print('3. ENCOUNTER ECOLOGY: WILD POKEMON BST ENVELOPE BY SPLIT (BB2 vs X&Y LEGACY vs RADICAL RED)')
    print('=' * 96)
    # Build reference BST map from bb2_v10_definitive species_changes
    bb2_id = conn.execute("SELECT id FROM hacks WHERE slug='bb2_v10_definitive'").fetchone()[0]
    bst_map = {}
    for sp, bst in conn.execute("SELECT species_name, bst_new FROM species_changes WHERE hack_id=? AND form_name=''", (bb2_id,)):
        if bst:
            bst_map[sp.lower()] = bst

    # 3a. BB2 Definitive BST curve per Unova split
    print('\n  --- Boundless Black 2 Definitive: Wild Encounter BST by Unova Split ---')
    for sp in range(9):
        locs = [k for k, v in BB2_LOC_SPLIT.items() if v == sp]
        ph = ','.join('?' for _ in locs)
        mons = conn.execute(f'''
            SELECT DISTINCT e.species_name, MIN(e.min_level), MAX(e.max_level), l.name
            FROM encounters e JOIN locations l ON l.id=e.location_id
            WHERE e.hack_id=? AND l.name IN ({ph}) AND e.method IN ('grass','dark_grass','shimmering_grass','cave')
            GROUP BY e.species_name
        ''', [bb2_id] + locs).fetchall()
        bsts = [(bst_map.get(m[0].lower(), 0), m[0], m[1], m[3]) for m in mons if bst_map.get(m[0].lower(), 0) > 0]
        if not bsts:
            continue
        vals = sorted(x[0] for x in bsts)
        avg = sum(vals) / len(vals)
        med = vals[len(vals) // 2]
        top3 = sorted(bsts, reverse=True)[:4]
        top_str = ', '.join(f'{n}({b}@{loc})' for b, n, lv, loc in top3)
        print(f'    Split {sp}: {len(bsts):3d} distinct mons | avgBST={avg:5.1f} med={med:3d} max={vals[-1]:3d} | top: {top_str}')

    # 3b. X&Y Legacy BST curve per progression split (via locations.split_index)
    xy_id = conn.execute("SELECT id FROM hacks WHERE slug='xy_legacy'").fetchone()[0]
    print('\n  --- X & Y Legacy: Wild Encounter BST by Kalos Progression Split ---')
    xy_splits = conn.execute('''
        SELECT DISTINCT l.split_index FROM locations l
        JOIN encounters e ON e.location_id=l.id
        WHERE l.hack_id=? AND l.split_index IS NOT NULL ORDER BY l.split_index
    ''', (xy_id,)).fetchall()
    for (sp,) in xy_splits[:10]:
        mons = conn.execute('''
            SELECT DISTINCT e.species_name, l.name
            FROM encounters e JOIN locations l ON l.id=e.location_id
            WHERE e.hack_id=? AND l.split_index=? AND e.method NOT IN ('gift','static','trade')
        ''', (xy_id, sp)).fetchall()
        bsts = [(bst_map.get(m[0].lower(), 0), m[0], m[1]) for m in mons if bst_map.get(m[0].lower(), 0) > 0]
        if not bsts:
            continue
        vals = sorted(x[0] for x in bsts)
        avg = sum(vals) / len(vals)
        med = vals[len(vals) // 2]
        top3 = sorted(bsts, reverse=True)[:3]
        top_str = ', '.join(f'{n}({b})' for b, n, _ in top3)
        print(f'    Split {sp}: {len(bsts):3d} distinct mons | avgBST={avg:5.1f} med={med:3d} max={vals[-1]:3d} | top: {top_str}')

    # 3c. Radical Red 4.1 BST curve per split
    rr_id = conn.execute("SELECT id FROM hacks WHERE slug='radical_red_4_1'").fetchone()[0]
    print('\n  --- Radical Red 4.1: Wild Encounter BST by Kanto Split ---')
    rr_splits = conn.execute('''
        SELECT DISTINCT l.split_index FROM locations l
        JOIN encounters e ON e.location_id=l.id
        WHERE l.hack_id=? AND l.split_index IS NOT NULL ORDER BY l.split_index
    ''', (rr_id,)).fetchall()
    for (sp,) in rr_splits[:10]:
        mons = conn.execute('''
            SELECT DISTINCT e.species_name, l.name
            FROM encounters e JOIN locations l ON l.id=e.location_id
            WHERE e.hack_id=? AND l.split_index=?
        ''', (rr_id, sp)).fetchall()
        bsts = [(bst_map.get(m[0].lower(), 0), m[0], m[1]) for m in mons if bst_map.get(m[0].lower(), 0) > 0]
        if not bsts:
            continue
        vals = sorted(x[0] for x in bsts)
        avg = sum(vals) / len(vals)
        med = vals[len(vals) // 2]
        top3 = sorted(bsts, reverse=True)[:3]
        top_str = ', '.join(f'{n}({b})' for b, n, _ in top3)
        print(f'    Split {sp}: {len(bsts):3d} distinct mons | avgBST={avg:5.1f} med={med:3d} max={vals[-1]:3d} | top: {top_str}')

    conn.close()


if __name__ == '__main__':
    main()
