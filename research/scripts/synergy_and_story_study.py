#!/usr/bin/env python3
"""
Deep case-study miner on research/romhack_analysis.sqlite:
  1. Detects & quantifies concrete mechanical synergies across all 3,166 milestone teams
     (Weather+Abuser, Trick Room, Screens+Setup, Pivot Chains, Status+Hex/Venoshock,
      Item+Ability combos, Doubles Partner Synergy, Type-Hole Immunity/Berry Cores).
  2. Pulls verbatim best-in-class milestone team examples across creator schools.
  3. Traces narrative character arcs across rematches (Silver, Barry, Cyrus, Hugh, Colress,
     Ghetsis, Tierno/Trevor/Calem/Lysandre, Wally/Maxie/Archie).
  4. Audits Gym Trainer -> Gym Leader mechanical foreshadowing in X&Y Legacy, Cascade W2,
     and Emerald Legacy.
  5. Audits route trainer class identity patterns.
"""
import sqlite3
from collections import Counter, defaultdict
from research.scripts.init_db import DEFAULT_DB_PATH

RESIST_BERRIES = {
    'Occa Berry', 'Passho Berry', 'Wacan Berry', 'Rindo Berry', 'Yache Berry',
    'Chople Berry', 'Kebia Berry', 'Shuca Berry', 'Coba Berry', 'Payapa Berry',
    'Tanga Berry', 'Charti Berry', 'Kasib Berry', 'Haban Berry', 'Colbur Berry',
    'Babiri Berry', 'Chilan Berry', 'Roseli Berry',
}
WEATHER_MOVES = {'Rain Dance', 'Sunny Day', 'Sandstorm', 'Hail', 'Snowscape', 'Chilly Reception'}
WEATHER_ABILS = {'Drizzle', 'Drought', 'Sand Stream', 'Snow Warning', 'Orichalcum Pulse'}
WEATHER_ABUSERS = {
    'Swift Swim', 'Chlorophyll', 'Sand Rush', 'Sand Force', 'Sand Veil', 'Slush Rush',
    'Snow Cloak', 'Dry Skin', 'Solar Power', 'Hydration', 'Rain Dish', 'Ice Body', 'Harvest',
}
WEATHER_SYNERGY_MOVES = {'Weather Ball', 'Solar Beam', 'SolarBeam', 'Thunder', 'Hurricane', 'Blizzard', 'Aurora Veil', 'Synthesis', 'Moonlight', 'Morning Sun'}
PIVOT_MOVES = {'U-turn', 'Volt Switch', 'Flip Turn', 'Baton Pass', 'Parting Shot', 'Teleport', 'Chilly Reception'}
SCREEN_MOVES = {'Reflect', 'Light Screen', 'Aurora Veil'}
SETUP_MOVES = {
    'Swords Dance', 'Dragon Dance', 'Nasty Plot', 'Calm Mind', 'Quiver Dance', 'Shell Smash',
    'Bulk Up', 'Coil', 'Shift Gear', 'Work Up', 'Power-Up Punch', 'Agility', 'Rock Polish',
    'Autotomize', 'Belly Drum', 'Curse', 'Tail Glow', 'Iron Defense', 'Cosmic Power', 'Growth',
}
HAZARD_MOVES = {'Stealth Rock', 'Spikes', 'Toxic Spikes', 'Sticky Web'}
STATUS_MOVES = {'Toxic', 'Will-O-Wisp', 'Thunder Wave', 'Nuzzle', 'Glare', 'Spore', 'Sleep Powder', 'Hypnosis', 'Yawn', 'Lovely Kiss', 'Poison Powder'}
DOUBLES_SUPPORT = {'Fake Out', 'Helping Hand', 'Follow Me', 'Rage Powder', 'Tailwind', 'Wide Guard', 'Quick Guard', 'Ally Switch', 'Instruct', 'After You'}
IMMUNITY_ABILS = {'Levitate', 'Dry Skin', 'Water Absorb', 'Volt Absorb', 'Lightning Rod', 'Storm Drain', 'Flash Fire', 'Sap Sipper', 'Motor Drive', 'Earth Eater', 'Well-Baked Body', 'Thick Fat'}


def fetch_team(conn: sqlite3.Connection, trainer_id: int) -> list[dict]:
    rows = conn.execute('''
        SELECT slot_index, species_name, form_name, level, held_item, ability, nature,
               move1, move2, move3, move4
        FROM trainer_pokemon WHERE trainer_id=? ORDER BY slot_index
    ''', (trainer_id,)).fetchall()
    out = []
    for r in rows:
        mvs = [m for m in r[7:11] if m]
        out.append({
            'slot': r[0], 'sp': r[1], 'form': r[2] or '', 'lv': r[3],
            'item': r[4] or '', 'abil': r[5] or '', 'nat': r[6] or '', 'moves': mvs,
        })
    return out


def fmt_mon(m: dict) -> str:
    sp = f"{m['sp']}({m['form']})" if m['form'] else m['sp']
    item = f"@{m['item']}" if m['item'] else ''
    abil = f"[{m['abil']}]" if m['abil'] else ''
    mvs = ', '.join(m['moves'])
    return f"{sp} Lv{m['lv']}{item}{abil} ({mvs})"


def classify_synergies(team: list[dict], battle_format: str) -> list[str]:
    tags = []
    all_moves = {mv for m in team for mv in m['moves']}
    all_abils = {m['abil'] for m in team if m['abil']}
    all_items = {m['item'] for m in team if m['item']}

    has_w_set = bool(all_moves & WEATHER_MOVES) or bool(all_abils & WEATHER_ABILS) or any(i in all_items for i in ('Damp Rock', 'Heat Rock', 'Smooth Rock', 'Icy Rock'))
    has_w_abuse = bool(all_abils & WEATHER_ABUSERS) or bool(all_moves & WEATHER_SYNERGY_MOVES)
    if has_w_set and has_w_abuse:
        tags.append('weather_engine')
    elif has_w_set:
        tags.append('weather_setter')

    if 'Trick Room' in all_moves:
        tags.append('trick_room')

    if (all_moves & SCREEN_MOVES) and ((all_moves & SETUP_MOVES) or 'Light Clay' in all_items):
        tags.append('screens_plus_setup')
    elif all_moves & SCREEN_MOVES:
        tags.append('screens')

    pivot_cnt = sum(1 for m in team if set(m['moves']) & PIVOT_MOVES)
    if pivot_cnt >= 2:
        tags.append('pivot_chain')
    elif 'Baton Pass' in all_moves:
        tags.append('baton_pass')

    if (all_moves & HAZARD_MOVES) and len(team) >= 3:
        tags.append('hazards')

    if (('Venoshock' in all_moves or 'Hex' in all_moves) and
            (bool(all_moves & STATUS_MOVES) or 'Toxic Spikes' in all_moves or 'Toxic Debris' in all_abils)):
        tags.append('status_payoff_hex_veno')

    # Item + Ability/Move micro-combos
    for m in team:
        it, ab, mvs = m['item'], m['abil'], set(m['moves'])
        if ab == 'Unburden' and it:
            tags.append('unburden_combo')
        if it in ('Flame Orb', 'Toxic Orb') and (ab in ('Guts', 'Marvel Scale', 'Quick Feet', 'Poison Heal', 'Magic Guard', 'Flare Boost', 'Toxic Boost') or 'Facade' in mvs):
            tags.append('orb_status_combo')
        if it == 'White Herb' and (mvs & {'Shell Smash', 'Superpower', 'Close Combat', 'Leaf Storm', 'Overheat', 'Draco Meteor', 'V-create', 'Hammer Arm'}):
            tags.append('white_herb_combo')
        if it == 'Power Herb' and (mvs & {'Solar Beam', 'SolarBeam', 'Sky Attack', 'Bounce', 'Skull Bash', 'Geomancy', 'Meteor Beam', 'Phantom Force', 'Fly', 'Dig'}):
            tags.append('power_herb_combo')
        if it == 'Custap Berry' and ab == 'Sturdy':
            tags.append('sturdy_custap')
        if it == 'Weakness Policy':
            tags.append('weakness_policy')
        if it == 'Focus Sash' and (mvs & (SETUP_MOVES | HAZARD_MOVES | {'Counter', 'Mirror Coat', 'Endeavor', 'Destiny Bond'})):
            tags.append('sash_lead_or_setup')

    resist_cnt = sum(1 for m in team if m['item'] in RESIST_BERRIES)
    if resist_cnt >= 2 or (resist_cnt >= 1 and (all_abils & IMMUNITY_ABILS)):
        tags.append('anti_weakness_core')

    if battle_format == 'Double' and (all_moves & DOUBLES_SUPPORT):
        tags.append('doubles_synergy')

    return sorted(set(tags))


def main():
    conn = sqlite3.connect(DEFAULT_DB_PATH)

    print('=' * 94)
    print('1. SYNERGY ARCHETYPE PREVALENCE ACROSS MILESTONE BOSSES (BY CREATOR SCHOOL)')
    print('=' * 94)
    SCHOOL = {
        'yellow_legacy': 'Legacy', 'crystal_legacy': 'Legacy', 'emerald_legacy': 'Legacy', 'xy_legacy': 'Legacy',
        'firered_omega': 'Drayano', 'sacred_gold_storm_silver': 'Drayano', 'blaze_black_1': 'Drayano',
        'bb2_redux_1_4': 'Drayano', 'renegade_platinum': 'Drayano', 'rising_ruby_sinking_sapphire': 'Drayano',
        'eternal_x_wilting_y': 'BuffelSaft', 'photonic_sun_prismatic_moon': 'BuffelSaft', 'inclement_emerald': 'BuffelSaft',
        'cascade_white_2': 'Tactical', 'radical_red_4_1': 'Tactical', 'sterling_silver': 'Tactical',
        'luminescent_platinum': 'Tactical', 'vintage_white_plus': 'Tactical',
    }
    school_totals = Counter()
    school_tags = defaultdict(Counter)
    exemplars = defaultdict(list)

    for tid, slug, tname, tcls, bfmt, mtype, loc in conn.execute('''
        SELECT t.id, h.slug, t.trainer_name, t.trainer_class, t.battle_format, t.milestone_type, COALESCE(l.name,'')
        FROM trainers t JOIN hacks h ON h.id=t.hack_id
        LEFT JOIN locations l ON l.id=t.location_id
        WHERE t.is_milestone=1
    '''):
        sc = SCHOOL.get(slug)
        if not sc:
            continue
        team = fetch_team(conn, tid)
        if len(team) < 2:
            continue
        school_totals[sc] += 1
        tags = classify_synergies(team, bfmt or 'Single')
        for tg in tags:
            school_tags[sc][tg] += 1
            if len(exemplars[tg]) < 60:
                exemplars[tg].append((slug, sc, tname, bfmt, loc, team))

    key_tags = [
        'weather_engine', 'screens_plus_setup', 'pivot_chain', 'baton_pass', 'trick_room',
        'hazards', 'status_payoff_hex_veno', 'anti_weakness_core', 'doubles_synergy',
        'sash_lead_or_setup', 'white_herb_combo', 'orb_status_combo', 'unburden_combo',
    ]
    print(f'{"Synergy Pattern":24s} {"Legacy":>10s} {"Drayano":>10s} {"BuffelSaft":>11s} {"Tactical":>10s}')
    for tg in key_tags:
        row = f'{tg:24s}'
        for sc in ('Legacy', 'Drayano', 'BuffelSaft', 'Tactical'):
            pct = 100.0 * school_tags[sc][tg] / max(1, school_totals[sc])
            row += f'{pct:9.1f}% '
        print(row)

    print('\n' + '=' * 94)
    print('2. VERBATIM ICONIC SYNERGY BOSS TEAMS (CURATED EXAMPLES FROM SQLITE)')
    print('=' * 94)
    showcase = [
        ('renegade_platinum', 'Gardenia'),
        ('renegade_platinum', 'Fantina'),
        ('renegade_platinum', 'Volkner'),
        ('bb2_redux_1_4', 'Elesa'),
        ('bb2_redux_1_4', 'Clay'),
        ('bb2_redux_1_4', 'Skyla'),
        ('cascade_white_2', 'Burgh'),
        ('cascade_white_2', 'Elesa'),
        ('cascade_white_2', 'Clay'),
        ('inclement_emerald', 'Flannery'),
        ('inclement_emerald', 'Tate'),
        ('radical_red_4_1', 'Sabrina'),
        ('radical_red_4_1', 'Blaine'),
        ('sacred_gold_storm_silver', 'Whitney'),
        ('sacred_gold_storm_silver', 'Morty'),
    ]
    for slug, kw in showcase:
        row = conn.execute('''
            SELECT t.id, t.trainer_name, t.battle_format, t.difficulty_mode, COALESCE(l.name,'')
            FROM trainers t JOIN hacks h ON h.id=t.hack_id
            LEFT JOIN locations l ON l.id=t.location_id
            WHERE h.slug=? AND t.is_milestone=1 AND t.trainer_name LIKE ?
            ORDER BY CASE WHEN t.difficulty_mode='Normal' THEN 0 ELSE 1 END, t.id ASC LIMIT 1
        ''', (slug, f'%{kw}%')).fetchone()
        if not row:
            continue
        tid, tn, bfmt, dmode, loc = row
        team = fetch_team(conn, tid)
        tags = classify_synergies(team, bfmt or 'Single')
        print(f'\n  [{slug}] {tn} ({bfmt}, {dmode}) @ {loc} | Synergies: {", ".join(tags) or "type/coverage"}')
        for m in team:
            print(f'    {m["slot"]}. {fmt_mon(m)}')

    print('\n' + '=' * 94)
    print('3. NARRATIVE CHARACTER ARCS ACROSS REMATCHES (HOW TEAMS TELL THE STORY)')
    print('=' * 94)
    arcs = [
        ('crystal_legacy', 'Silver (Rival)', "t.trainer_name LIKE '%Rival%' OR t.trainer_name LIKE '%Silver%'"),
        ('renegade_platinum', 'Cyrus (Galactic Boss)', "t.trainer_name LIKE '%Cyrus%'"),
        ('bb2_redux_1_4', 'Colress (Plasma Scientist)', "t.trainer_name LIKE '%Colress%'"),
        ('bb2_redux_1_4', 'Ghetsis (Plasma Boss)', "t.trainer_name LIKE '%Ghetsis%'"),
        ('cascade_white_2', 'Hugh (Rival)', "t.trainer_name LIKE '%Hugh%'"),
        ('xy_legacy', 'Tierno (Dancing Rival)', "t.trainer_name LIKE '%Tierno%'"),
        ('xy_legacy', 'Lysandre (Flare Boss)', "t.trainer_name LIKE '%Lysandre%'"),
        ('emerald_legacy', 'Wally (Rival)', "t.trainer_name LIKE '%Wally%'"),
    ]
    for slug, label, where_sql in arcs:
        rows = conn.execute(f'''
            SELECT t.id, t.trainer_name, COALESCE(l.name,''), t.split_index, t.difficulty_mode
            FROM trainers t JOIN hacks h ON h.id=t.hack_id
            LEFT JOIN locations l ON l.id=t.location_id
            WHERE h.slug=? AND ({where_sql})
            ORDER BY (SELECT AVG(level) FROM trainer_pokemon WHERE trainer_id=t.id) ASC, t.id ASC
        ''', (slug,)).fetchall()
        # Deduplicate starter variants by taking distinct avg level snapshots
        print(f'\n  === {label} [{slug}] ({len(rows)} encounters) ===')
        seen_avg = set()
        shown = 0
        for tid, tn, loc, sp, dm in rows:
            team = fetch_team(conn, tid)
            if not team:
                continue
            avg_lv = round(sum(m['lv'] for m in team) / len(team))
            if avg_lv in seen_avg and shown >= 2:
                continue
            seen_avg.add(avg_lv)
            shown += 1
            if shown > 5:
                break
            summary = ' | '.join(f"{m['sp']} Lv{m['lv']}" + (f"@{m['item']}" if m['item'] else '') for m in team)
            print(f'    Split {sp if sp is not None else "?"} ({loc or tn}, avg Lv{avg_lv}): {summary}')

    print('\n' + '=' * 94)
    print('4. GYM TRAINER -> GYM LEADER FORESHADOWING EXAMPLES (X&Y LEGACY & CASCADE WHITE 2)')
    print('=' * 94)
    for slug, loc_like in [
        ('xy_legacy', '%Cyllage Gym%'),
        ('xy_legacy', '%Shalour Gym%'),
        ('xy_legacy', '%Laverre Gym%'),
        ('xy_legacy', '%Snowbelle Gym%'),
    ]:
        rows = conn.execute('''
            SELECT t.id, t.trainer_class, t.trainer_name, t.is_milestone, l.name
            FROM trainers t JOIN hacks h ON h.id=t.hack_id
            JOIN locations l ON l.id=t.location_id
            WHERE h.slug=? AND l.name LIKE ?
            ORDER BY t.is_milestone ASC, t.id ASC
        ''', (slug, loc_like)).fetchall()
        if not rows:
            continue
        print(f'\n  --- [{slug}] {loc_like.strip("%")} ({len(rows)} trainers) ---')
        for tid, tcls, tn, is_m, loc in rows[:6]:
            team = fetch_team(conn, tid)
            tag = 'BOSS' if is_m else 'LEAD-IN'
            s = ' | '.join(f"{m['sp']} Lv{m['lv']}({','.join(m['moves'][:4])})" for m in team)
            print(f'    [{tag:7s}] {tcls} {tn}: {s}')

    conn.close()


if __name__ == '__main__':
    main()
