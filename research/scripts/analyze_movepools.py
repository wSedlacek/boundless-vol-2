#!/usr/bin/env python3
"""
Movepool, TM Economy, and Split-Counterplay Analysis on research/romhack_analysis.sqlite.

Answers five core design questions:
  1. How do Legacy / Cascade / BB2 compare on TM & Tutor investment tiers (1..5)?
  2. When & at what investment do different hacks unlock 20 staple tactical TMs?
  3. Which high-value tactical moves in BB2 are trapped behind BP/Shard grind or Postgame?
  4. How heavily do top creators edit Level-Up vs TM vs Tutor vs Egg pools?
  5. Live "Full Obtainable Movepool" check in BB2 (Level-Up <= Cap vs Free/Cheap TM vs
     Grind TM/Tutor vs Egg Moves) + Unova's worst late-evolving lines.
"""
import sqlite3
from research.scripts.init_db import DEFAULT_DB_PATH

KEY_TACTICAL_MOVES = [
    'Protect', 'Substitute', 'Roar', 'Taunt', 'Will-O-Wisp', 'Thunder Wave',
    'Toxic', 'Light Screen', 'Reflect', 'U-turn', 'Volt Switch', 'Stealth Rock',
    'Trick Room', 'Knock Off', 'Drain Punch', 'Roost', 'Earthquake', 'Rock Slide',
    'Ice Beam', 'Flamethrower',
]

HACKS = [
    'yellow_legacy', 'crystal_legacy', 'emerald_legacy',
    'xy_legacy', 'cascade_white_2', 'bb2_v10_definitive',
]

# BB2 location -> rough Unova progression split for live split-counterplay queries
BB2_LOC_SPLIT = {
    'Route 19': 0, 'Route 20': 0, 'Floccesy Ranch': 0, 'Aspertia City': 0, 'Pledge Grove': 0,
    'Virbank Complex': 1, 'Virbank City': 1,
    'Castelia Sewers': 2, 'Castelia City': 2, 'Relic Passage': 2,
    'Route 4': 3, 'Desert Resort': 3, 'Relic Castle': 3, 'Route 5': 3, 'Route 16': 3, 'Lostlorn Forest': 3,
    'Driftveil Drawbridge': 4, 'Route 6': 4, 'Chargestone Cave': 5, 'Mistralton Cave': 5, 'Route 7': 5, 'Celestial Tower': 5,
}
BB2_CAPS = {0: 15, 1: 21, 2: 28, 3: 34, 4: 38, 5: 45, 6: 53, 7: 58, 8: 74}


def main():
    conn = sqlite3.connect(DEFAULT_DB_PATH)

    print('=' * 92)
    print('1. TM / HM / TUTOR INVESTMENT TIER DISTRIBUTION BY HACK (1=Free .. 4=Grind, 5=Postgame)')
    print('=' * 92)
    print(f'{"Hack":20s} {"Type":6s} {"T1:Free":>8s} {"T2:Easy":>8s} {"T3:Mod":>8s} {"T4:Grind":>9s} {"T5:Post":>8s} {"Total":>6s}')
    for slug in HACKS:
        for mtype in ('TM', 'Tutor'):
            counts = {t: 0 for t in range(1, 6)}
            for tier, cnt in conn.execute('''
                SELECT ta.investment_tier, COUNT(*)
                FROM tm_availability ta JOIN hacks h ON h.id=ta.hack_id
                WHERE h.slug=? AND ta.machine_type=?
                GROUP BY ta.investment_tier
            ''', (slug, mtype)):
                counts[tier] = cnt
            tot = sum(counts.values())
            if tot:
                print(f'{slug:20s} {mtype:6s} {counts[1]:8d} {counts[2]:8d} {counts[3]:8d} {counts[4]:9d} {counts[5]:8d} {tot:6d}')

    print('\n' + '=' * 92)
    print('2. TACTICAL TM/TUTOR GATING MATRIX: Earliest Split (S#) & Investment Tier (T#) Across Hacks')
    print('=' * 92)
    hdr = f'{"Move":15s}' + ''.join(f'{h[:12]:>13s}' for h in HACKS)
    print(hdr)
    for mv in KEY_TACTICAL_MOVES:
        line = f'{mv:15s}'
        for slug in HACKS:
            row = conn.execute('''
                SELECT ta.split_index, ta.investment_tier, ta.obtain_method, ta.cost_amount, ta.cost_currency
                FROM tm_availability ta JOIN hacks h ON h.id=ta.hack_id
                WHERE h.slug=? AND LOWER(ta.move_name)=LOWER(?)
                ORDER BY ta.split_index ASC, ta.investment_tier ASC LIMIT 1
            ''', (slug, mv)).fetchone()
            if not row:
                cell = '-'
            else:
                sp, tier, om, cost, curr = row
                tag = ''
                if om == 'bp_shop':
                    tag = f' {cost}BP'
                elif om == 'shard_tutor':
                    tag = f' {cost}Sh'
                elif om == 'game_corner':
                    tag = ' GC'
                elif om == 'mart_purchase':
                    tag = f' ${cost//1000}k'
                elif om == 'gym_reward':
                    tag = ' Gym'
                cell = f'S{sp}/T{tier}{tag}'
            line += f'{cell:>13s}'
        print(line)

    print('\n' + '=' * 92)
    print('3. BOUNDLESS BLACK 2 TM/TUTOR PAIN POINTS (High-Value Moves Stuck in Tier 4 Grind or Tier 5 Postgame)')
    print('=' * 92)
    for row in conn.execute('''
        SELECT ta.code, ta.move_name, ta.split_index, ta.investment_tier,
               ta.obtain_method, ta.cost_amount, ta.cost_currency, ta.location
        FROM tm_availability ta JOIN hacks h ON h.id=ta.hack_id
        WHERE h.slug='bb2_v10_definitive' AND ta.investment_tier >= 4
          AND ta.move_name IN (
            'Protect','U-turn','Swords Dance','Brick Break','Hidden Power','Sludge Wave',
            'Earthquake','Substitute','Stone Edge','Focus Blast','Sludge Bomb','Flash Cannon',
            'Stealth Rock','Roost','Drain Punch','Giga Drain','Dark Pulse','Dragon Pulse',
            'Knock Off','Tailwind','Heal Bell','Ice Punch','Fire Punch','ThunderPunch',
            'Earth Power','Superpower','Calm Mind','Bulk Up','Poison Jab','Grass Knot','Low Sweep','Endure'
          )
        ORDER BY ta.investment_tier ASC, ta.split_index ASC, ta.move_name
    '''):
        code, mv, sp, tier, om, cost, curr, loc = row
        cstr = f'{cost} {curr}' if cost else 'free (gated)'
        print(f'  {code:18s} {mv:16s} | Split {sp} | Tier {tier} | {om:14s} ({cstr:16s}) @ {loc}')

    print('\n' + '=' * 92)
    print('4. LEARNSET OVERHAUL FOOTPRINT BY HACK (Total Entries & % Changed From Vanilla)')
    print('=' * 92)
    print(f'{"Hack":20s} {"LevelUp (Chg%)":>18s} {"TM/HM (Chg%)":>16s} {"Tutor (Chg%)":>16s} {"Egg (Chg%)":>15s}')
    for slug in ['yellow_legacy', 'crystal_legacy', 'emerald_legacy', 'xy_legacy', 'cascade_white_2', 'bb2_v10_definitive', 'radical_red_4_1']:
        stats = {}
        for m, tot, chg in conn.execute('''
            SELECT CASE WHEN learn_method IN ('tm','hm') THEN 'tmhm'
                        WHEN learn_method IN ('level_up','evo') THEN 'lu'
                        ELSE learn_method END AS grp,
                   COUNT(*), SUM(is_changed_from_vanilla)
            FROM pokemon_learnsets pl JOIN hacks h ON h.id=pl.hack_id
            WHERE h.slug=? GROUP BY grp
        ''', (slug,)):
            stats[m] = (tot, chg or 0)
        def fmt(k):
            t, c = stats.get(k, (0, 0))
            if t == 0:
                return '-'
            return f'{t:,} ({100*c/t:.0f}%)' if c > 0 else f'{t:,}'
        print(f'{slug:20s} {fmt("lu"):>18s} {fmt("tmhm"):>16s} {fmt("tutor"):>16s} {fmt("egg"):>15s}')

    print('\n' + '=' * 92)
    print('5. LIVE SPLIT-COUNTERPLAY AUDIT IN BB2 DEFINITIVE (Example: Anti-Setup / Phazing Moves)')
    print('   Moves checked: Roar, Whirlwind, Haze, Clear Smog, Taunt, Encore, Yawn, Dragon Tail')
    print('=' * 92)
    anti_setup = ('Roar', 'Whirlwind', 'Haze', 'Clear Smog', 'Taunt', 'Encore', 'Yawn', 'Dragon Tail')
    bb2_id = conn.execute("SELECT id FROM hacks WHERE slug='bb2_v10_definitive'").fetchone()[0]
    for sp_limit in (0, 1, 2, 3, 4):
        cap = BB2_CAPS[sp_limit]
        # Catchable species up to split sp_limit
        locs = [k for k, v in BB2_LOC_SPLIT.items() if v <= sp_limit]
        placeholders = ','.join('?' for _ in locs)
        catchable = {
            r[0] for r in conn.execute(
                f'''SELECT DISTINCT e.species_name
                    FROM encounters e JOIN locations l ON l.id=e.location_id
                    WHERE e.hack_id=? AND l.name IN ({placeholders})''',
                [bb2_id] + locs,
            )
        }
        # Expand one evolution step reachable at <= cap
        evos = conn.execute(
            "SELECT from_species, to_species, evo_method, evo_param FROM pokemon_evolutions WHERE hack_id=?",
            (bb2_id,),
        ).fetchall()
        for _ in range(2):
            added = set()
            for fr, to, meth, par in evos:
                if fr in catchable and to not in catchable:
                    if meth.startswith('level') and par.isdigit() and int(par) <= cap:
                        added.add(to)
                    elif meth in ('friendship', 'friendship_day', 'friendship_night'):
                        added.add(to)
            catchable |= added

        # Check who learns any anti_setup move via Level-Up <= cap, Easy TM (<=sp, tier<=2), Grind TM/Tutor, or Egg!
        sp_ph = ','.join('?' for _ in catchable) if catchable else "''"
        mv_ph = ','.join('?' for _ in anti_setup)
        lu_hits = conn.execute(
            f'''SELECT DISTINCT species_name, move_name, learn_level
                FROM pokemon_learnsets
                WHERE hack_id=? AND species_name IN ({sp_ph})
                  AND move_name IN ({mv_ph})
                  AND learn_method IN ('level_up','evo') AND learn_level <= ?''',
            [bb2_id] + list(catchable) + list(anti_setup) + [cap],
        ).fetchall()
        tm_easy = conn.execute(
            f'''SELECT DISTINCT pl.species_name, pl.move_name, ta.code, ta.location
                FROM pokemon_learnsets pl
                JOIN tm_availability ta ON ta.hack_id=pl.hack_id AND ta.move_name=pl.move_name
                WHERE pl.hack_id=? AND pl.species_name IN ({sp_ph})
                  AND pl.move_name IN ({mv_ph})
                  AND pl.learn_method IN ('tm','tutor')
                  AND ta.split_index <= ? AND ta.investment_tier <= 2''',
            [bb2_id] + list(catchable) + list(anti_setup) + [sp_limit],
        ).fetchall()
        egg_hits = conn.execute(
            f'''SELECT DISTINCT species_name, move_name
                FROM pokemon_learnsets
                WHERE hack_id=? AND species_name IN ({sp_ph})
                  AND move_name IN ({mv_ph}) AND learn_method='egg' ''',
            [bb2_id] + list(catchable) + list(anti_setup),
        ).fetchall()
        sample_lu = sorted({f'{s}({m}@{lv})' for s, m, lv in lu_hits})[:6]
        print(f'  Split {sp_limit} (Cap {cap:2d}, {len(catchable):3d} avail mons): '
              f'LvlUp={len({x[0] for x in lu_hits}):2d} mons | EasyTM={len({x[0] for x in tm_easy}):2d} mons | '
              f'Egg(Postgame DayCare!)={len({x[0] for x in egg_hits}):2d} mons')
        if sample_lu:
            print(f'    Sample LvlUp: {", ".join(sample_lu)}')

    print('\n' + '=' * 92)
    print('6. LATE-EVOLVING LINES IN BB2 DEFINITIVE (Evolution Level >= 42 — X&Y Legacy Pre-Evo Buff Candidates)')
    print('=' * 92)
    late = conn.execute('''
        SELECT pe.from_species, pe.to_species, CAST(pe.evo_param AS INTEGER) AS evo_lv, sc.bst_new
        FROM pokemon_evolutions pe
        LEFT JOIN species_changes sc ON sc.hack_id=pe.hack_id AND sc.species_name=pe.from_species AND sc.form_name=''
        WHERE pe.hack_id=? AND pe.evo_method LIKE 'level%' AND CAST(pe.evo_param AS INTEGER) >= 42
        ORDER BY evo_lv DESC, sc.bst_new ASC LIMIT 25
    ''', (bb2_id,)).fetchall()
    for fr, to, lv, bst in late:
        print(f'  {fr:16s} -> {to:16s} at Lv {lv:2d} (pre-evo BST = {bst})')

    conn.close()


if __name__ == '__main__':
    main()
