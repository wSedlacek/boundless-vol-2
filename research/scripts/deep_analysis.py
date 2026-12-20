#!/usr/bin/env python3
"""
Deep creator-intent & team-building analysis across all 20 hacks (Gens 1-8)
in research/romhack_analysis.sqlite, grouped by creator school:
  - Legacy Team (Yellow, Crystal, Emerald, X&Y Legacy)
  - Drayano (FireRed Omega, SGSS, Blaze Black 1, BB2 Vol. II, RenPlat, Rising Ruby)
  - Buffel Saft (Eternal X/Wilting Y, Photonic Sun/Prismatic Moon, Inclement Emerald)
  - Tactical Nuzlocke / Modern (Cascade White 2, Sterling Silver, Radical Red 4.1, Luminescent Platinum, VW+, EK)
"""
import sqlite3
from collections import Counter

from research.scripts.init_db import DEFAULT_DB_PATH

SCHOOLS = {
    'Legacy Team': ['yellow_legacy', 'crystal_legacy', 'emerald_legacy', 'xy_legacy'],
    'Drayano': ['firered_omega', 'sacred_gold_storm_silver', 'blaze_black_1', 'bb2_redux_1_4', 'renegade_platinum', 'rising_ruby_sinking_sapphire'],
    'Buffel Saft': ['eternal_x_wilting_y', 'photonic_sun_prismatic_moon', 'inclement_emerald'],
    'Tactical/Modern': ['cascade_white_2', 'sterling_silver', 'radical_red_4_1', 'luminescent_platinum', 'vintage_white_plus'],
}

LEAD_MOVES = {
    'Stealth Rock', 'Spikes', 'Toxic Spikes', 'Sticky Web', 'Fake Out', 'U-turn', 'Volt Switch',
    'Flip Turn', 'Parting Shot', 'Tailwind', 'Light Screen', 'Reflect', 'Aurora Veil', 'Taunt',
    'Rain Dance', 'Sunny Day', 'Sandstorm', 'Hail', 'Trick Room', 'Will-O-Wisp', 'Thunder Wave',
    'Yawn', 'Sleep Powder', 'Spore', 'Glare', 'Baton Pass', 'Struggle Bug', 'Electroweb', 'Icy Wind',
}
ACE_SETUP = {
    'Swords Dance', 'Nasty Plot', 'Dragon Dance', 'Calm Mind', 'Bulk Up', 'Quiver Dance',
    'Shell Smash', 'Coil', 'Shift Gear', 'Agility', 'Work Up', 'Belly Drum', 'Curse',
    'Hone Claws', 'Power-Up Punch', 'Flame Charge', 'Growth', 'Geomancy',
}
STAB_OR_COVERAGE_FILLER = {'Protect', 'Detect', 'Substitute', 'Recover', 'Roost', 'Synthesis', 'Slack Off', 'Rest'}


def main():
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    conn.row_factory = sqlite3.Row

    # 1. Total DB summary
    tot = conn.execute('''
        SELECT COUNT(DISTINCT id) AS hacks,
               (SELECT COUNT(*) FROM trainers) AS trainers,
               (SELECT COUNT(*) FROM trainers WHERE is_milestone=1) AS milestones,
               (SELECT COUNT(*) FROM trainer_pokemon) AS mons,
               (SELECT COUNT(*) FROM encounters) AS encounters,
               (SELECT COUNT(*) FROM species_changes) AS sp_changes,
               (SELECT COUNT(*) FROM move_changes) AS mv_changes
        FROM hacks
    ''').fetchone()
    print('=' * 82)
    print(f"DATABASE TOTALS: {tot['hacks']} hacks | {tot['trainers']:,} trainers ({tot['milestones']:,} milestones) | "
          f"{tot['mons']:,} mons | {tot['encounters']:,} encounters | {tot['sp_changes']:,} sp rows | {tot['mv_changes']:,} mv rows")
    print('=' * 82)

    # 2. School-by-school Lead (slot 1) vs Mid vs Ace (last slot) architecture on milestone battles!
    print('\n=== 1. SLOT ARCHITECTURE ON MILESTONE BOSSES BY CREATOR SCHOOL ===')
    print(f"{'School':16s} {'Milestones':>10s} {'LeadUtil%':>10s} {'LeadItem%':>10s} {'AceSetup%':>10s} {'AceItem%':>10s} {'AceLvDelta':>11s}")
    for school, slugs in SCHOOLS.items():
        ph = ','.join('?' * len(slugs))
        rows = conn.execute(f'''
            SELECT t.id, tp.slot_index, tp.level, tp.held_item, tp.move1, tp.move2, tp.move3, tp.move4,
                   (SELECT MAX(slot_index) FROM trainer_pokemon tp2 WHERE tp2.trainer_id=t.id) AS max_slot,
                   (SELECT AVG(level) FROM trainer_pokemon tp2 WHERE tp2.trainer_id=t.id) AS avg_lv
            FROM trainers t
            JOIN hacks h ON h.id = t.hack_id
            JOIN trainer_pokemon tp ON tp.trainer_id = t.id
            WHERE h.slug IN ({ph}) AND t.is_milestone = 1
        ''', slugs).fetchall()
        leads = [r for r in rows if r['slot_index'] == 1 and r['max_slot'] >= 3]
        aces = [r for r in rows if r['slot_index'] == r['max_slot'] and r['max_slot'] >= 3]
        if not leads or not aces:
            continue
        has_move = lambda r, mset: bool({r['move1'], r['move2'], r['move3'], r['move4']} & mset)
        has_item = lambda r: bool(r['held_item'] and r['held_item'].strip())
        lead_util = 100.0 * sum(1 for r in leads if has_move(r, LEAD_MOVES)) / len(leads)
        lead_itm = 100.0 * sum(1 for r in leads if has_item(r)) / len(leads)
        ace_setup = 100.0 * sum(1 for r in aces if has_move(r, ACE_SETUP)) / len(aces)
        ace_itm = 100.0 * sum(1 for r in aces if has_item(r)) / len(aces)
        ace_delta = sum(r['level'] - r['avg_lv'] for r in aces) / len(aces)
        print(f"{school:16s} {len(leads):10d} {lead_util:9.1f}% {lead_itm:9.1f}% {ace_setup:9.1f}% {ace_itm:9.1f}% {ace_delta:+10.2f}")

    # 3. X & Y Legacy Gym Leader Case Studies + Split Encounters/Trades (Backward Design in Action!)
    print('\n=== 2. POKEMON X & Y LEGACY: GYM LEADERS & SPLIT COUNTERPLAY TOOLS ===')
    xy_id = conn.execute("SELECT id FROM hacks WHERE slug='xy_legacy'").fetchone()[0]
    gyms = conn.execute('''
        SELECT t.id, t.split_index, t.trainer_name, t.battle_format, l.name AS loc, t.context_notes
        FROM trainers t LEFT JOIN locations l ON l.id=t.location_id
        WHERE t.hack_id=? AND t.milestone_type='gym' AND t.split_index <= 9
        ORDER BY t.split_index, t.id
    ''', (xy_id,)).fetchall()
    for g in gyms[:10]:
        mons = conn.execute('''
            SELECT slot_index, species_name, level, held_item, ability, move1, move2, move3, move4
            FROM trainer_pokemon WHERE trainer_id=? ORDER BY slot_index
        ''', (g['id'],)).fetchall()
        team_str = ' | '.join(
            f"{m['species_name']} Lv{m['level']}"
            + (f"@{m['held_item']}" if m['held_item'] else '')
            + (f"[{m['ability']}]" if m['ability'] else '')
            + f"({','.join(x for x in (m['move1'],m['move2'],m['move3'],m['move4']) if x)})"
            for m in mons
        )
        # Check trades/statics in this exact split
        tools = conn.execute('''
            SELECT e.method, e.species_name, e.min_level, e.condition_note, l.name AS loc
            FROM encounters e JOIN locations l ON l.id=e.location_id
            WHERE e.hack_id=? AND l.split_index=? AND e.method IN ('trade','gift','static')
            LIMIT 6
        ''', (xy_id, g['split_index'])).fetchall()
        tool_str = ', '.join(f"{t['method']}:{t['species_name']}@{t['loc']}" for t in tools)
        print(f"  [Split {g['split_index']}] {g['trainer_name']} ({g['battle_format']}, {g['loc']}):")
        print(f"    Team : {team_str}")
        if tool_str:
            print(f"    Tools: {tool_str}")

    # 4. Drayano (BB2 Vol. II + Renegade Platinum) & Buffel Saft (Eternal X) Early/Mid Gym Case Studies
    print('\n=== 3. DRAYANO & BUFFEL SAFT: ICONIC EARLY/MID MILESTONE TEAMS ===')
    for slug, names in [
        ('bb2_redux_1_4', ['Cheren', 'Roxie', 'Burgh', 'Elesa', 'Clay']),
        ('renegade_platinum', ['Roark', 'Gardenia', 'Fantina', 'Maylene']),
        ('eternal_x_wilting_y', ['Viola', 'Grant', 'Korrina', 'Clemont']),
    ]:
        hid = conn.execute('SELECT id FROM hacks WHERE slug=?', (slug,)).fetchone()[0]
        print(f"\n  --- {slug} ---")
        for nm in names:
            tr = conn.execute('''
                SELECT t.id, t.trainer_name, t.battle_format, COUNT(tp.id) AS cnt, MAX(tp.level) AS max_lv
                FROM trainers t JOIN trainer_pokemon tp ON tp.trainer_id=t.id
                WHERE t.hack_id=? AND t.trainer_name LIKE ? AND t.is_milestone=1
                GROUP BY t.id ORDER BY max_lv ASC LIMIT 1
            ''', (hid, f'%{nm}%')).fetchone()
            if not tr:
                continue
            mons = conn.execute('''
                SELECT species_name, level, held_item, ability, move1, move2, move3, move4
                FROM trainer_pokemon WHERE trainer_id=? ORDER BY slot_index
            ''', (tr['id'],)).fetchall()
            tstr = ' | '.join(
                f"{m['species_name']} Lv{m['level']}"
                + (f"@{m['held_item']}" if m['held_item'] else '')
                + f"({','.join(x for x in (m['move1'],m['move2'],m['move3'],m['move4']) if x)})"
                for m in mons
            )
            print(f"    {tr['trainer_name']} ({tr['battle_format']}): {tstr}")

    # 5. Species Balance Philosophy Comparison: Legacy vs Drayano vs Buffel Saft
    print('\n=== 4. SPECIES BALANCE PHILOSOPHY: BST DELTAS & RETYPE RATES BY SCHOOL ===')
    print(f"{'School':16s} {'SpChanged':>10s} {'AvgBSTDelta':>12s} {'MedianDelta':>12s} {'Retype%':>9s} {'AbilChg%':>10s}")
    for school, slugs in SCHOOLS.items():
        ph = ','.join('?' * len(slugs))
        rows = conn.execute(f'''
            SELECT bst_new - bst_old AS d,
                   (CASE WHEN type1_old != type1_new OR type2_old != type2_new THEN 1 ELSE 0 END) AS rt,
                   (CASE WHEN ability1_old != ability1_new OR ability2_old != ability2_new OR hidden_abil_old != hidden_abil_new THEN 1 ELSE 0 END) AS ab
            FROM species_changes s JOIN hacks h ON h.id=s.hack_id
            WHERE h.slug IN ({ph}) AND bst_old IS NOT NULL AND bst_new IS NOT NULL AND bst_old > 0
              AND (bst_new != bst_old OR type1_old != type1_new OR type2_old != type2_new OR ability1_old != ability1_new)
        ''', slugs).fetchall()
        if not rows:
            continue
        deltas = sorted(r['d'] for r in rows)
        med = deltas[len(deltas) // 2]
        avg = sum(deltas) / len(deltas)
        rt_pct = 100.0 * sum(r['rt'] for r in rows) / len(rows)
        ab_pct = 100.0 * sum(r['ab'] for r in rows) / len(rows)
        print(f"{school:16s} {len(rows):10d} {avg:+11.1f} {med:+11d} {rt_pct:8.1f}% {ab_pct:9.1f}%")

    # 6. X & Y Legacy specific species & ability balance examples (Gen 6 intent!)
    print('\n=== 5. X & Y LEGACY SPECIES/ABILITY/MOVE REBALANCE EXAMPLES ===')
    for r in conn.execute('''
        SELECT species_name, type1_old, type2_old, type1_new, type2_new,
               bst_old, bst_new, ability1_old, ability1_new, hidden_abil_old, hidden_abil_new
        FROM species_changes WHERE hack_id=?
          AND (bst_new - bst_old >= 20 OR type1_old != type1_new OR type2_old != type2_new OR ability1_old != ability1_new)
        ORDER BY (bst_new - bst_old) DESC LIMIT 18
    ''', (xy_id,)):
        t_old = r['type1_old'] + (f"/{r['type2_old']}" if r['type2_old'] != r['type1_old'] else '')
        t_new = r['type1_new'] + (f"/{r['type2_new']}" if r['type2_new'] != r['type1_new'] else '')
        print(f"  {r['species_name']:14s}: BST {r['bst_old']}->{r['bst_new']} ({r['bst_new']-r['bst_old']:+d}), "
              f"Type {t_old}->{t_new}, Ab1 {r['ability1_old']}->{r['ability1_new']}, HA {r['hidden_abil_old']}->{r['hidden_abil_new']}")

    print('\n=== 6. X & Y LEGACY MOVE CHANGES SAMPLE ===')
    for r in conn.execute('''
        SELECT move_name, type_old, type_new, power_old, power_new, accuracy_old, accuracy_new, priority_old, priority_new
        FROM move_changes WHERE hack_id=? AND power_new != power_old
        ORDER BY ABS(power_new - power_old) DESC LIMIT 18
    ''', (xy_id,)):
        print(f"  {r['move_name']:20s}: {r['type_old']}->{r['type_new']} | BP {r['power_old']}->{r['power_new']} | Acc {r['accuracy_old']}->{r['accuracy_new']}")

    conn.close()


if __name__ == '__main__':
    main()
