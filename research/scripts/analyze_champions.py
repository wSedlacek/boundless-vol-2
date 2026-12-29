#!/usr/bin/env python3
"""Compare Pokémon Champions (2026) data against Boundless Black 2 & Unwritten base.

Queries research/romhack_analysis.sqlite (hack='pokemon_champions' vs 'bb2_v10_definitive')
and data/unwritten/base/ to surface:
  1. Official Champions move balance tweaks vs BB2 & Unwritten base balance_moves.json
  2. Champions new/adjusted abilities & Mega Evolutions
  3. High-signal competitive movesets (OU / BSS / VGC 2026 / Official Rentals)
     whose moves exist in BB2 but are missing from the species' BB2 movepool!
  4. Top Champions-exclusive movepool additions across overlapping species.
"""
from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / 'research' / 'romhack_analysis.sqlite'

NORM_RE = re.compile(r'[^a-z0-9]+')


def norm(s: str) -> str:
    return NORM_RE.sub('', (s or '').lower())


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    ch_id = cur.execute("SELECT id FROM hacks WHERE slug = 'pokemon_champions'").fetchone()[0]
    bb2_id = cur.execute("SELECT id FROM hacks WHERE slug = 'bb2_v10_definitive'").fetchone()[0]

    vol2_moves = {
        norm(m['move']): m
        for m in json.loads((ROOT / 'data/unwritten/base/balance_moves.json').read_text())['moves']
    }
    vol2_learnsets = {
        norm(e['species']): {norm(x['move']) for x in e.get('add_moves', [])}
        for e in json.loads((ROOT / 'data/unwritten/base/balance_learnsets.json').read_text())['learnsets']
    }

    print('=' * 78)
    print('1. OFFICIAL POKÉMON CHAMPIONS MOVE BALANCE CHANGES vs BB2 & UNWRITTEN BASE')
    print('=' * 78)
    rows = cur.execute(
        """SELECT move_name, power_old, power_new, accuracy_old, accuracy_new,
                  pp_old, pp_new, priority_old, priority_new, effect_new
           FROM move_changes WHERE hack_id = ? ORDER BY move_name""",
        (ch_id,),
    ).fetchall()
    for name, po, pn, ao, an, ppo, ppn, pro, prn, eff in rows:
        diffs = []
        if pn is not None and po != pn:
            diffs.append(f'BP {po}->{pn}')
        if an is not None and ao != an:
            diffs.append(f'Acc {ao}->{an}')
        if ppn is not None and ppo != ppn:
            diffs.append(f'PP {ppo}->{ppn}')
        if prn is not None and pro != prn:
            diffs.append(f'Prio {pro}->{prn}')
        in_vol2 = ' [IN UNWRITTEN BASE]' if norm(name) in vol2_moves else ''
        diff_str = ', '.join(diffs) if diffs else eff[:75]
        print(f'  {name:22s}: {diff_str}{in_vol2}')

    print('\n' + '=' * 78)
    print('2. POKÉMON CHAMPIONS NEW / REWORKED ABILITIES')
    print('=' * 78)
    for name, is_new, eff in cur.execute(
        "SELECT ability_name, is_custom_or_new, effect_new FROM ability_changes WHERE hack_id = ? ORDER BY is_custom_or_new DESC, ability_name",
        (ch_id,),
    ):
        tag = 'NEW' if is_new else 'MOD'
        print(f'  [{tag}] {name:20s}: {eff[:90]}')

    print('\n' + '=' * 78)
    print('3. POKÉMON CHAMPIONS NEW MEGA EVOLUTIONS (vs BB2)')
    print('=' * 78)
    megas = cur.execute(
        """SELECT species_name, form_name, type1_new, type2_new,
                  hp_new, atk_new, def_new, spa_new, spd_new, spe_new, bst_new, ability1_new
           FROM species_changes
           WHERE hack_id = ? AND form_name LIKE '%Mega%' AND bst_old IS NULL
           ORDER BY dex_number, form_name""",
        (ch_id,),
    ).fetchall()
    print(f'  Total Mega forms in Champions not in BB2 base personal table: {len(megas)}')
    for sp, fm, t1, t2, hp, atk, df, spa, spd, spe, bst, ab in megas[:35]:
        tstr = t1 if t1 == t2 else f'{t1}/{t2}'
        print(f'  {sp}-{fm:16s} ({tstr:15s}) BST={bst} [{hp},{atk},{df},{spa},{spd},{spe}] ab={ab}')

    # Build BB2 full movepool map (level_up + tm + hm + tutor + egg + evo) and BB2 known move set
    bb2_all_moves = {
        norm(r[0]): r[0]
        for r in cur.execute("SELECT move_name FROM move_changes WHERE hack_id = ?", (bb2_id,))
    }
    bb2_sp_pool: dict[str, set[str]] = defaultdict(set)
    bb2_sp_lvl: dict[str, set[str]] = defaultdict(set)
    for sp, mv, meth in cur.execute(
        "SELECT species_name, move_name, learn_method FROM pokemon_learnsets WHERE hack_id = ?",
        (bb2_id,),
    ):
        bb2_sp_pool[norm(sp)].add(norm(mv))
        if meth == 'level_up':
            bb2_sp_lvl[norm(sp)].add(norm(mv))

    print('\n' + '=' * 78)
    print('4. CHAMPIONS COMPETITIVE MOVESET GAPS vs BB2 FULL MOVEPOOLS (Moves that EXIST in BB2!)')
    print('=' * 78)
    # Inspect all 466 Champions sets (Smogon OU/BSS/VGC + Official Rentals)
    set_rows = cur.execute(
        """SELECT t.difficulty_mode, t.trainer_name, tp.species_name, tp.held_item,
                  tp.ability, tp.nature, tp.move1, tp.move2, tp.move3, tp.move4
           FROM trainers t
           JOIN trainer_pokemon tp ON tp.trainer_id = t.id
           WHERE t.hack_id = ?""",
        (ch_id,),
    ).fetchall()

    missing_in_bb2_pool: dict[tuple[str, str], list[str]] = defaultdict(list)
    missing_move_counts: Counter[str] = Counter()
    not_in_bb2_engine: Counter[str] = Counter()

    for mode, tname, sp, item, ab, nat, m1, m2, m3, m4 in set_rows:
        # Normalize base species (strip -Mega, -Mega-X, -Mega-Y, etc.)
        base_sp = re.sub(r'-Mega(?:-[XY])?$', '', sp)
        sp_k = norm(base_sp)
        if sp_k not in bb2_sp_pool:
            continue
        pool = bb2_sp_pool[sp_k] | vol2_learnsets.get(sp_k, set())
        for mv in (m1, m2, m3, m4):
            if not mv:
                continue
            mk = norm(mv)
            if mk not in bb2_all_moves:
                not_in_bb2_engine[mv] += 1
                continue
            if mk not in pool:
                missing_in_bb2_pool[(base_sp, bb2_all_moves[mk])].append(mode)
                missing_move_counts[bb2_all_moves[mk]] += 1

    print(f'  Analyzed {len(set_rows)} Champions competitive & rental sets.')
    print(f'  Unique (Species, Move) staple combos missing from BB2+Unwritten base full pool (while move exists in BB2): {len(missing_in_bb2_pool)}')
    print('\n  Top missing staple moves across Champions competitive sets (move EXISTS in BB2):')
    for mv, cnt in missing_move_counts.most_common(25):
        sps = sorted({sp for (sp, m) in missing_in_bb2_pool if m == mv})
        print(f'    {mv:22s} ({cnt:2d} sets): {", ".join(sps[:10])}{" ..." if len(sps) > 10 else ""}')

    print('\n  Top Champions moves NOT yet in BB2 move engine:')
    for mv, cnt in not_in_bb2_engine.most_common(15):
        print(f'    {mv:22s} ({cnt:2d} sets)')

    print('\n' + '=' * 78)
    print('5. SAMPLE OFFICIAL GAME FREAK RENTAL SETS (WCS 2026 & Reg M-D)')
    print('=' * 78)
    for tname, sp, ab, nat, m1, m2, m3, m4 in cur.execute(
        """SELECT t.trainer_name, tp.species_name, tp.ability, tp.nature,
                  tp.move1, tp.move2, tp.move3, tp.move4
           FROM trainers t JOIN trainer_pokemon tp ON tp.trainer_id = t.id
           WHERE t.hack_id = ? AND t.difficulty_mode = 'Official Rentals'
           ORDER BY t.id LIMIT 15""",
        (ch_id,),
    ):
        print(f'  {sp:14s} ({nat:8s} | {ab:16s}): {m1}, {m2}, {m3}, {m4}')

    conn.close()


if __name__ == '__main__':
    main()
