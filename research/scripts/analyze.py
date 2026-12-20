#!/usr/bin/env python3
"""
Mass cross-hack empirical analysis over research/romhack_analysis.sqlite.
Surfaces evidence-backed patterns in:
  1. Move buff consensus (power, accuracy, typing)
  2. Species buff & retyping consensus (BST lift, weak-line targets)
  3. Milestone vs regular trainer team-building techniques (items, roles, formats, Normal vs Hardcore)
  4. Encounter table architecture (diversity, level spreads, regional pacing)
"""
import sqlite3
from collections import Counter

from research.scripts.init_db import DEFAULT_DB_PATH

ROLE_MOVES = {
    'pivot': {'U-turn', 'Volt Switch', 'Flip Turn', 'Parting Shot', 'Baton Pass', 'Teleport', 'Chilly Reception'},
    'hazard': {'Stealth Rock', 'Spikes', 'Toxic Spikes', 'Sticky Web', 'Ceaseless Edge', 'Stone Axe'},
    'hazard_removal': {'Rapid Spin', 'Defog', 'Mortal Spin', 'Court Change', 'Tidy Up'},
    'phaze_disrupt': {'Roar', 'Whirlwind', 'Dragon Tail', 'Circle Throw', 'Haze', 'Clear Smog', 'Taunt', 'Encore', 'Yawn', 'Perish Song'},
    'setup': {'Swords Dance', 'Nasty Plot', 'Dragon Dance', 'Calm Mind', 'Bulk Up', 'Quiver Dance', 'Shell Smash', 'Coil', 'Shift Gear', 'Agility', 'Rock Polish', 'Work Up', 'Belly Drum', 'Iron Defense', 'Curse', 'Tail Glow', 'Geomancy', 'Victory Dance'},
    'screens_support': {'Light Screen', 'Reflect', 'Aurora Veil', 'Tailwind', 'Trick Room', 'Helping Hand', 'Follow Me', 'Rage Powder', 'Wide Guard', 'Quick Guard'},
    'status': {'Will-O-Wisp', 'Thunder Wave', 'Toxic', 'Spore', 'Sleep Powder', 'Hypnosis', 'Glare', 'Stun Spore', 'Nuzzle'},
    'recovery': {'Recover', 'Roost', 'Soft-Boiled', 'Slack Off', 'Synthesis', 'Moonlight', 'Morning Sun', 'Synthesis', 'Wish', 'Pain Split', 'Rest', 'Shore Up', 'Strength Sap', 'Milk Drink'},
    'priority': {'Fake Out', 'Quick Attack', 'Aqua Jet', 'Mach Punch', 'Bullet Punch', 'Ice Shard', 'Sucker Punch', 'Shadow Sneak', 'Extreme Speed', 'ExtremeSpeed', 'First Impression', 'Accelerock', 'Jet Punch', 'Vacuum Wave', 'Water Shuriken', 'Grassy Glide', 'Protect', 'Detect'},
    'weather_terrain': {'Rain Dance', 'Sunny Day', 'Sandstorm', 'Hail', 'Snowscape', 'Electric Terrain', 'Grassy Terrain', 'Psychic Terrain', 'Misty Terrain'},
}


def main():
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    conn.row_factory = sqlite3.Row

    print('=' * 78)
    print('1. DATABASE COVERAGE SUMMARY')
    print('=' * 78)
    rows = conn.execute('''
        SELECT h.slug, h.category, h.dex_gen_max AS gen,
               (SELECT COUNT(*) FROM species_changes s WHERE s.hack_id=h.id) AS sp,
               (SELECT COUNT(*) FROM move_changes m WHERE m.hack_id=h.id) AS mv,
               (SELECT COUNT(*) FROM locations l WHERE l.hack_id=h.id) AS locs,
               (SELECT COUNT(*) FROM encounters e WHERE e.hack_id=h.id) AS encs,
               (SELECT COUNT(*) FROM trainers t WHERE t.hack_id=h.id) AS trs,
               (SELECT COUNT(*) FROM trainers t WHERE t.hack_id=h.id AND t.is_milestone=1) AS miles,
               (SELECT COUNT(*) FROM trainer_pokemon tp JOIN trainers t ON t.id=tp.trainer_id WHERE t.hack_id=h.id) AS mons
        FROM hacks h ORDER BY h.category, h.slug
    ''').fetchall()
    print(f"{'Hack':26s} {'Cat':11s} {'G':>2s} {'Sp':>5s} {'Mv':>4s} {'Loc':>4s} {'Enc':>5s} {'Tr':>5s} {'Mile':>4s} {'Mons':>5s}")
    tot = Counter()
    for r in rows:
        print(f"{r['slug']:26s} {r['category'][:11]:11s} {r['gen']:2d} {r['sp']:5d} {r['mv']:4d} {r['locs']:4d} {r['encs']:5d} {r['trs']:5d} {r['miles']:4d} {r['mons']:5d}")
        for k in ('sp', 'mv', 'locs', 'encs', 'trs', 'miles', 'mons'):
            tot[k] += r[k]
    print('-' * 78)
    print(f"{'TOTAL (' + str(len(rows)) + ' hacks)':26s} {'':11s} {'':2s} {tot['sp']:5d} {tot['mv']:4d} {tot['locs']:4d} {tot['encs']:5d} {tot['trs']:5d} {tot['miles']:4d} {tot['mons']:5d}")

    print('\n' + '=' * 78)
    print('2. HIGH-CONSENSUS MOVE BUFFS (Diffed Across Independent Hacks)')
    print('=' * 78)
    mv_rows = conn.execute('''
        SELECT m.move_name,
               COUNT(DISTINCT m.hack_id) AS n_hacks,
               GROUP_CONCAT(h.slug || ':' || COALESCE(m.type_old,'?') || '->' || COALESCE(m.type_new,'?') ||
                            ' ' || COALESCE(m.power_old,0) || '->' || COALESCE(m.power_new,0), ' | ') AS details
        FROM move_changes m
        JOIN hacks h ON h.id = m.hack_id
        WHERE h.category != 'sandbox_baseline'
          AND m.is_custom_or_new = 0
          AND m.power_old IS NOT NULL
          AND (m.power_new > m.power_old OR m.accuracy_new > m.accuracy_old OR (m.type_old != m.type_new AND m.type_old != ''))
        GROUP BY m.move_name
        HAVING n_hacks >= 3
        ORDER BY n_hacks DESC, m.move_name
        LIMIT 30
    ''').fetchall()
    for r in mv_rows:
        print(f"  [{r['n_hacks']} hacks] {r['move_name']:20s} :: {r['details'][:105]}")

    print('\n' + '=' * 78)
    print('3. HIGH-CONSENSUS SPECIES BUFFS & RETYPINGS (Diffed Across Independent Hacks)')
    print('=' * 78)
    sp_rows = conn.execute('''
        SELECT s.species_name,
               COUNT(DISTINCT s.hack_id) AS n_hacks,
               ROUND(AVG(s.bst_new - s.bst_old), 1) AS avg_bst_delta,
               SUM(CASE WHEN (s.type1_old != s.type1_new OR s.type2_old != s.type2_new) THEN 1 ELSE 0 END) AS retypes,
               GROUP_CONCAT(h.slug || '(' || (s.bst_new - s.bst_old) || ',' || s.type1_new ||
                            CASE WHEN s.type2_new != s.type1_new AND s.type2_new != '' THEN '/' || s.type2_new ELSE '' END || ')', ', ') AS details
        FROM species_changes s
        JOIN hacks h ON h.id = s.hack_id
        WHERE h.category != 'sandbox_baseline'
          AND s.bst_old IS NOT NULL AND s.bst_new IS NOT NULL
          AND (s.bst_new > s.bst_old OR s.type1_old != s.type1_new OR s.type2_old != s.type2_new)
        GROUP BY s.species_name
        HAVING n_hacks >= 4
        ORDER BY n_hacks DESC, avg_bst_delta DESC
        LIMIT 30
    ''').fetchall()
    for r in sp_rows:
        print(f"  [{r['n_hacks']} hacks, avg +{r['avg_bst_delta']:4.1f} BST, {r['retypes']} retypes] {r['species_name']:14s} :: {r['details'][:88]}")

    print('\n' + '=' * 78)
    print('4. MILESTONE vs REGULAR TRAINER TEAM ARCHITECTURE BY HACK')
    print('=' * 78)
    print(f"{'Hack':24s} {'RegSz':>5s} {'MilSz':>5s} {'RegItm%':>7s} {'MilItm%':>7s} {'Dbl%':>5s} {'Setup%':>6s} {'Pivot%':>6s} {'Haz%':>5s} {'Phaze%':>6s} {'Stat%':>6s}")
    for r in rows:
        slug = r['slug']
        hid = conn.execute('SELECT id FROM hacks WHERE slug=?', (slug,)).fetchone()[0]
        reg = conn.execute('''
            SELECT AVG(cnt), AVG(itm_pct) FROM (
                SELECT t.id, COUNT(tp.id) AS cnt,
                       100.0 * SUM(CASE WHEN tp.held_item!='' AND tp.held_item IS NOT NULL THEN 1 ELSE 0 END) / COUNT(tp.id) AS itm_pct
                FROM trainers t JOIN trainer_pokemon tp ON tp.trainer_id=t.id
                WHERE t.hack_id=? AND t.is_milestone=0 GROUP BY t.id
            )
        ''', (hid,)).fetchone()
        mil = conn.execute('''
            SELECT AVG(cnt), AVG(itm_pct),
                   100.0 * SUM(CASE WHEN battle_format='Double' THEN 1 ELSE 0 END) / COUNT(*)
            FROM (
                SELECT t.id, t.battle_format, COUNT(tp.id) AS cnt,
                       100.0 * SUM(CASE WHEN tp.held_item!='' AND tp.held_item IS NOT NULL THEN 1 ELSE 0 END) / COUNT(tp.id) AS itm_pct
                FROM trainers t JOIN trainer_pokemon tp ON tp.trainer_id=t.id
                WHERE t.hack_id=? AND t.is_milestone=1 GROUP BY t.id
            )
        ''', (hid,)).fetchone()

        # Role presence across milestone teams (% of milestone teams containing >=1 move in role)
        mil_teams = conn.execute('''
            SELECT t.id, tp.move1, tp.move2, tp.move3, tp.move4
            FROM trainers t JOIN trainer_pokemon tp ON tp.trainer_id=t.id
            WHERE t.hack_id=? AND t.is_milestone=1
        ''', (hid,)).fetchall()
        team_moves: dict[int, set[str]] = {}
        for mr in mil_teams:
            s = team_moves.setdefault(mr['id'], set())
            for k in ('move1', 'move2', 'move3', 'move4'):
                if mr[k]:
                    s.add(mr[k])
        nt = max(len(team_moves), 1)
        role_pct = {
            rk: 100.0 * sum(1 for ms in team_moves.values() if ms & rset) / nt
            for rk, rset in ROLE_MOVES.items()
        }
        print(f"{slug:24s} {(reg[0] or 0):5.2f} {(mil[0] or 0):5.2f} {(reg[1] or 0):6.1f}% {(mil[1] or 0):6.1f}% {(mil[2] or 0):4.1f}% "
              f"{role_pct['setup']:5.1f}% {role_pct['pivot']:5.1f}% {role_pct['hazard']:4.1f}% {role_pct['phaze_disrupt']:5.1f}% {role_pct['status']:5.1f}%")

    print('\n' + '=' * 78)
    print('5. TOP HELD ITEMS ON MILESTONE BOSS TEAMS (Difficulty Hacks)')
    print('=' * 78)
    it_rows = conn.execute('''
        SELECT tp.held_item, COUNT(*) AS cnt, COUNT(DISTINCT t.hack_id) AS n_hacks
        FROM trainer_pokemon tp
        JOIN trainers t ON t.id = tp.trainer_id
        JOIN hacks h ON h.id = t.hack_id
        WHERE h.category = 'difficulty' AND t.is_milestone = 1
          AND tp.held_item IS NOT NULL AND tp.held_item != ''
        GROUP BY tp.held_item
        ORDER BY cnt DESC
        LIMIT 20
    ''').fetchall()
    for r in it_rows:
        print(f"  {r['held_item']:22s}: {r['cnt']:4d} uses across {r['n_hacks']} difficulty hacks")

    print('\n' + '=' * 78)
    print('6. RADICAL RED 4.1 NORMAL vs HARDCORE MILESTONE SCALING')
    print('=' * 78)
    rr_rows = conn.execute('''
        SELECT t.difficulty_mode, COUNT(DISTINCT t.id) AS n_bosses,
               ROUND(AVG(sub.sz), 2) AS avg_team_sz,
               ROUND(AVG(sub.itm_pct), 1) AS avg_item_pct,
               ROUND(AVG(sub.max_lv - t.level_cap), 2) AS avg_ace_vs_cap
        FROM trainers t
        JOIN hacks h ON h.id = t.hack_id
        JOIN (
            SELECT trainer_id, COUNT(*) AS sz, MAX(level) AS max_lv,
                   100.0 * SUM(CASE WHEN held_item!='' AND held_item IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*) AS itm_pct
            FROM trainer_pokemon GROUP BY trainer_id
        ) sub ON sub.trainer_id = t.id
        WHERE h.slug = 'radical_red_4_1' AND t.is_milestone = 1 AND t.level_cap IS NOT NULL
        GROUP BY t.difficulty_mode
    ''').fetchall()
    for r in rr_rows:
        print(f"  {r['difficulty_mode']:10s}: {r['n_bosses']} milestones, avg team={r['avg_team_sz']}, items={r['avg_item_pct']}%, ace vs cap={r['avg_ace_vs_cap']:+.2f}")

    print('\n' + '=' * 78)
    print('7. ENCOUNTER TABLE DIVERSITY BY HACK')
    print('=' * 78)
    enc_rows = conn.execute('''
        SELECT h.slug, COUNT(DISTINCT l.id) AS locs,
               COUNT(DISTINCT e.species_name) AS unique_sp,
               ROUND(AVG(sub.sp_per_loc), 2) AS avg_sp_per_loc,
               ROUND(AVG(sub.lv_span), 2) AS avg_lv_span
        FROM hacks h
        JOIN locations l ON l.hack_id = h.id
        JOIN encounters e ON e.location_id = l.id
        JOIN (
            SELECT location_id, COUNT(DISTINCT species_name) AS sp_per_loc,
                   MAX(max_level) - MIN(min_level) AS lv_span
            FROM encounters GROUP BY location_id
        ) sub ON sub.location_id = l.id
        GROUP BY h.id
        ORDER BY unique_sp DESC
    ''').fetchall()
    for r in enc_rows:
        print(f"  {r['slug']:24s}: {r['locs']:3d} locs, {r['unique_sp']:4d} unique species, avg {r['avg_sp_per_loc']:5.2f} species/loc, avg level span {r['avg_lv_span']:4.2f}")

    conn.close()


if __name__ == '__main__':
    main()
