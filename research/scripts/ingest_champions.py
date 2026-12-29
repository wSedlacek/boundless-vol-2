#!/usr/bin/env python3
"""Ingest official Pokémon Champions data into research/romhack_analysis.sqlite.

Sources (fetched into research/sources/pokemon_champions/):
  1. projectpokemon/champout (raw game dumps: personal_dump.txt, waza.json, rental/*.json, rom-txt/)
  2. smogon/pokemon-showdown/data/mods/champions (moves.ts, abilities.ts)
  3. data.pkmn.cc/sets/champions*.json (curated competitive sets: OU, BSS, VGC 2026, general)

Populates:
  - hacks ('pokemon_champions')
  - species_changes (all 428 Champions species/Mega forms)
  - pokemon_learnsets (full curated Champions movepool per species/form)
  - move_changes (all Champions move power/acc/pp/mechanic balance diffs)
  - ability_changes (all Champions new/reworked abilities)
  - trainers & trainer_pokemon (all Smogon Champions sets + official in-game rental sets)
  - design_notes (Champions design-intent summary)
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

from research.scripts.init_db import DEFAULT_DB_PATH

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / DEFAULT_DB_PATH
SRC_DIR = ROOT / 'research' / 'sources' / 'pokemon_champions'
CHAMPOUT = SRC_DIR / 'champout'
SHOWDOWN = SRC_DIR / 'showdown'
SMOGON_SETS = SRC_DIR / 'smogon_sets'

NORM_RE = re.compile(r'[^a-z0-9]+')


def norm(s: str) -> str:
    return NORM_RE.sub('', s.lower())


def load_rom_txt_map(filename: str) -> dict[str, str]:
    """Build JPN -> USA text lookup from champout/rom-txt/{jpn,usa}/<filename>."""
    jpn_path = CHAMPOUT / 'rom-txt' / 'jpn' / filename
    usa_path = CHAMPOUT / 'rom-txt' / 'usa' / filename
    if not jpn_path.exists() or not usa_path.exists():
        return {}
    jpn_data = json.loads(jpn_path.read_text(encoding='utf-8'))
    usa_data = json.loads(usa_path.read_text(encoding='utf-8'))

    def extract_entries(doc: dict) -> dict[str, str]:
        out: dict[str, str] = {}
        for item in doc.get('mSDataSet', []):
            if not isinstance(item, dict):
                continue
            lbl = item.get('LabelName') or ''
            txt = (item.get('OriginalText') or '').strip().replace('’', "'")
            if lbl and txt:
                out[lbl] = txt
        return out

    jpn_map = extract_entries(jpn_data)
    usa_map = extract_entries(usa_data)
    return {jpn_text: usa_map[lbl] for lbl, jpn_text in jpn_map.items() if lbl in usa_map}


def parse_personal_dump() -> list[dict]:
    """Parse champout/parse/personal_dump.txt into structured species + movepools."""
    txt = (CHAMPOUT / 'parse' / 'personal_dump.txt').read_text(encoding='utf-8')
    blocks = [b.strip() for b in re.split(r'\n\s*\n', txt) if b.strip()]
    entries: list[dict] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 5:
            continue
        m = re.match(r'^(\d+)\s*-\s*(.+)$', lines[0])
        if not m:
            continue
        dex_num = int(m.group(1))
        full_name = m.group(2).strip().replace('’', "'")
        # Split species vs form (preserve hyphenated base names like Ho-Oh, Porygon-Z, Kommo-o, etc.)
        base_hyphen = {
            'Ho-Oh', 'Porygon-Z', 'Jangmo-o', 'Hakamo-o', 'Kommo-o',
            'Tapu Koko', 'Tapu Lele', 'Tapu Bulu', 'Tapu Fini',
            'Wo-Chien', 'Chien-Pao', 'Ting-Lu', 'Chi-Yu',
            'Mr. Mime', 'Mr. Rime', 'Mime Jr.', 'Nidoran♀', 'Nidoran♂',
        }
        species_name = full_name
        form_name = ''
        if full_name not in base_hyphen and '-' in full_name:
            # Handle hyphenated bases with forms (e.g., Porygon-Z-Mega? No, check prefix)
            matched_base = next((b for b in base_hyphen if full_name.startswith(b + '-')), None)
            if matched_base:
                species_name = matched_base
                form_name = full_name[len(matched_base) + 1:]
            else:
                species_name, form_name = full_name.split('-', 1)

        stats = [int(x) for x in lines[1].split('/')]
        if len(stats) != 6:
            continue
        hp, atk, df, spa, spd, spe = stats
        types = [t.strip() for t in lines[2].split('/')]
        t1 = types[0]
        t2 = types[1] if len(types) > 1 else types[0]
        abs_ = [a.strip() for a in lines[3].split('/')]
        a1 = abs_[0] if len(abs_) > 0 else ''
        a2 = abs_[1] if len(abs_) > 1 else ''
        ah = abs_[2] if len(abs_) > 2 else ''
        moves = [ln[2:].strip().replace('’', "'") for ln in lines[4:] if ln.startswith('- ')]
        entries.append({
            'dex_number': dex_num,
            'full_name': full_name,
            'species_name': species_name,
            'form_name': form_name,
            'type1': t1, 'type2': t2,
            'hp': hp, 'atk': atk, 'def': df, 'spa': spa, 'spd': spd, 'spe': spe,
            'bst': sum(stats),
            'ability1': a1, 'ability2': a2, 'ability_hidden': ah,
            'moves': moves,
        })
    return entries


def parse_showdown_ts_blocks(path: Path) -> list[tuple[str, str]]:
    """Extract top-level `{ key: { ... } }` blocks from a Showdown TypeScript mod file."""
    txt = path.read_text(encoding='utf-8')
    blocks: list[tuple[str, str]] = []
    # Match lines starting with single tab + key + ': {'
    lines = txt.splitlines()
    cur_key = None
    cur_lines: list[str] = []
    depth = 0
    for ln in lines:
        if cur_key is None:
            m = re.match(r'^\t([a-z0-9_]+):\s*\{(.*)$', ln)
            if m:
                cur_key = m.group(1)
                cur_lines = [ln]
                depth = ln.count('{') - ln.count('}')
                if depth <= 0:
                    blocks.append((cur_key, '\n'.join(cur_lines)))
                    cur_key = None
        else:
            cur_lines.append(ln)
            depth += ln.count('{') - ln.count('}')
            if depth <= 0:
                blocks.append((cur_key, '\n'.join(cur_lines)))
                cur_key = None
    return blocks


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute('PRAGMA foreign_keys = ON')
    cur = conn.cursor()

    # 1. Register / refresh pokemon_champions hack entry
    cur.execute("DELETE FROM hacks WHERE slug = 'pokemon_champions'")
    cur.execute(
        """INSERT INTO hacks (
            slug, name, base_game, base_gen, dex_gen_max, category,
            difficulty_modes, level_cap_style, battle_style_rule, ai_tier,
            source_url, docs_url, philosophy_summary, version
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            'pokemon_champions',
            'Pokémon Champions (Official 2026)',
            'Pokemon Champions',
            9,
            9,
            'official_competitive',
            json.dumps(['Champions OU', 'Battle Stadium Singles', 'VGC 2026', 'Official Rentals']),
            'flat_50',
            'forced_set',
            'Official PvP / Competitive Battle Platform',
            'https://github.com/projectpokemon/champout',
            'https://github.com/smogon/pokemon-showdown/tree/master/data/mods/champions',
            'Official battle-focused platform featuring curated per-species movepools, Mega Evolutions (including Legends Z-A Megas), targeted competitive move/ability balance tuning, and standardized SP/EV spreads (max 32 per stat / 66 total).',
            '2026-12 (Reg M-D)',
        ),
    )
    hack_id = cur.lastrowid

    # Load BB2 baseline species & moves for diffing
    bb2_row = cur.execute("SELECT id FROM hacks WHERE slug = 'bb2_v10_definitive'").fetchone()
    bb2_id = bb2_row[0] if bb2_row else None
    bb2_species: dict[tuple[str, str], dict] = {}
    bb2_moves: dict[str, dict] = {}
    if bb2_id:
        for r in cur.execute(
            """SELECT species_name, form_name, type1_new, type2_new,
                      hp_new, atk_new, def_new, spa_new, spd_new, spe_new, bst_new,
                      ability1_new, ability2_new, hidden_abil_new
               FROM species_changes WHERE hack_id = ?""",
            (bb2_id,),
        ):
            bb2_species[(norm(r[0]), norm(r[1] or ''))] = {
                't1': r[2], 't2': r[3],
                'hp': r[4], 'atk': r[5], 'def': r[6], 'spa': r[7], 'spd': r[8], 'spe': r[9], 'bst': r[10],
                'a1': r[11], 'a2': r[12], 'ah': r[13],
            }
        for r in cur.execute(
            """SELECT move_name, type_new, category_new, power_new, accuracy_new, pp_new, priority_new
               FROM move_changes WHERE hack_id = ?""",
            (bb2_id,),
        ):
            bb2_moves[norm(r[0])] = {
                'name': r[0], 'type': r[1], 'cat': r[2],
                'power': r[3], 'acc': r[4], 'pp': r[5], 'prio': r[6],
            }

    # 2. Ingest species_changes & pokemon_learnsets from champout/parse/personal_dump.txt
    personal_entries = parse_personal_dump()
    species_count = 0
    learnset_rows = []
    dex_to_name: dict[tuple[int, int], tuple[str, str]] = {}
    # Also read champout/masterdata/personal.json for exact (no, fo) -> name mapping
    mons_usa = {}
    try:
        mdata = json.loads((CHAMPOUT / 'rom-txt' / 'usa' / 'monsname_syn.json').read_text(encoding='utf-8'))
        for item in mdata.get('mSDataSet', []):
            lbl = item.get('LabelName', '')
            txt = (item.get('OriginalText') or '').strip().replace('’', "'")
            if lbl and txt:
                mons_usa[lbl] = txt
    except Exception:
        pass
    for rec in json.loads((CHAMPOUT / 'masterdata' / 'personal.json').read_text(encoding='utf-8')):
        no = int(rec.get('no', 0))
        fo = int(rec.get('fo', 0))
        lbl = rec.get('ms_name_lbl', '')
        if no and lbl in mons_usa:
            dex_to_name[(no, fo)] = (mons_usa[lbl].replace('’', "'"), f'Form {fo}' if fo else '')

    for e in personal_entries:
        base = bb2_species.get((norm(e['species_name']), norm(e['form_name'])))
        tags = ['champions_legal']
        if 'Mega' in e['form_name']:
            tags.append('mega_evolution')
        if base:
            if base['bst'] != e['bst']:
                tags.append('bst_diff_vs_bb2')
            if (base['t1'], base['t2']) != (e['type1'], e['type2']):
                tags.append('type_diff_vs_bb2')
            if (base['a1'], base['a2'], base['ah']) != (e['ability1'], e['ability2'], e['ability_hidden']):
                tags.append('ability_diff_vs_bb2')
        else:
            tags.append('champions_new_form')

        cur.execute(
            """INSERT OR REPLACE INTO species_changes (
                hack_id, dex_number, species_name, form_name,
                type1_old, type1_new, type2_old, type2_new,
                hp_old, hp_new, atk_old, atk_new, def_old, def_new,
                spa_old, spa_new, spd_old, spd_new, spe_old, spe_new,
                bst_old, bst_new,
                ability1_old, ability1_new, ability2_old, ability2_new,
                hidden_abil_old, hidden_abil_new,
                change_tags, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                hack_id, e['dex_number'], e['species_name'], e['form_name'],
                base['t1'] if base else None, e['type1'],
                base['t2'] if base else None, e['type2'],
                base['hp'] if base else None, e['hp'],
                base['atk'] if base else None, e['atk'],
                base['def'] if base else None, e['def'],
                base['spa'] if base else None, e['spa'],
                base['spd'] if base else None, e['spd'],
                base['spe'] if base else None, e['spe'],
                base['bst'] if base else None, e['bst'],
                base['a1'] if base else None, e['ability1'],
                base['a2'] if base else None, e['ability2'],
                base['ah'] if base else None, e['ability_hidden'],
                json.dumps(tags),
                f'Champions legal movepool size: {len(e["moves"])} moves',
            ),
        )
        species_count += 1
        for mv in e['moves']:
            learnset_rows.append((
                hack_id, e['species_name'], e['form_name'], mv,
                'champions_pool', None, 'champout', 0,
            ))

    cur.executemany(
        """INSERT INTO pokemon_learnsets (
            hack_id, species_name, form_name, move_name,
            learn_method, learn_level, source_code, is_changed_from_vanilla
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        learnset_rows,
    )

    # 3. Ingest move_changes from Showdown's data/mods/champions/moves.ts
    # Build nice display move name map from personal_dump + move_availability.txt + bb2_moves
    move_display: dict[str, str] = {k: v['name'] for k, v in bb2_moves.items()}
    for ln in (CHAMPOUT / 'parse' / 'move_availability.txt').read_text(encoding='utf-8').splitlines():
        parts = ln.split('\t')
        if len(parts) >= 2:
            mname = parts[1].strip().replace('’', "'")
            move_display[norm(mname)] = mname
    for e in personal_entries:
        for mv in e['moves']:
            move_display.setdefault(norm(mv), mv)

    move_blocks = parse_showdown_ts_blocks(SHOWDOWN / 'moves.ts')
    move_changes_count = 0
    for key, body in move_blocks:
        # Skip pure isNonstandard: "Past" removals without actual balance tweaks
        bp_m = re.search(r'\bbasePower:\s*(\d+)', body)
        acc_m = re.search(r'\baccuracy:\s*(\d+|true)', body)
        pp_m = re.search(r'\bpp:\s*(\d+)', body)
        prio_m = re.search(r'\bpriority:\s*(-?\d+)', body)
        sec_m = re.search(r'\bsecondary:', body)
        fn_m = re.search(r'\bon[A-Z][A-Za-z0-9_]*\(', body)
        nonstd_m = re.search(r'isNonstandard:\s*"([^"]+)"', body)
        if not (bp_m or acc_m or pp_m or prio_m or sec_m or fn_m):
            continue
        disp = move_display.get(key, key)
        base = bb2_moves.get(key)
        bp_new = int(bp_m.group(1)) if bp_m else (base['power'] if base else None)
        acc_new = (101 if acc_m.group(1) == 'true' else int(acc_m.group(1))) if acc_m else (base['acc'] if base else None)
        pp_new = int(pp_m.group(1)) if pp_m else (base['pp'] if base else None)
        prio_new = int(prio_m.group(1)) if prio_m else (base['prio'] if base else None)
        tags = ['champions_balance']
        if bp_m:
            tags.append('power_change')
        if acc_m:
            tags.append('accuracy_change')
        if pp_m:
            tags.append('pp_change')
        if prio_m:
            tags.append('priority_change')
        if sec_m or fn_m:
            tags.append('mechanic_change')
        if nonstd_m:
            tags.append(f'nonstandard_{nonstd_m.group(1).lower()}')
        # Compact snippet of changed lines
        summary_lines = [
            ln.strip() for ln in body.splitlines()[1:-1]
            if ln.strip() and not ln.strip().startswith('inherit:')
        ]
        eff_summary = ' '.join(summary_lines)[:300]
        cur.execute(
            """INSERT OR REPLACE INTO move_changes (
                hack_id, move_name, is_custom_or_new,
                type_old, type_new, category_old, category_new,
                power_old, power_new, accuracy_old, accuracy_new,
                pp_old, pp_new, priority_old, priority_new,
                effect_old, effect_new, change_tags, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                hack_id, disp, 0,
                base['type'] if base else None, base['type'] if base else None,
                base['cat'] if base else None, base['cat'] if base else None,
                base['power'] if base else None, bp_new,
                base['acc'] if base else None, acc_new,
                base['pp'] if base else None, pp_new,
                base['prio'] if base else None, prio_new,
                None, eff_summary, json.dumps(tags),
                'Parsed from smogon/pokemon-showdown data/mods/champions/moves.ts',
            ),
        )
        move_changes_count += 1

    # 4. Ingest ability_changes from Showdown's data/mods/champions/abilities.ts
    abil_blocks = parse_showdown_ts_blocks(SHOWDOWN / 'abilities.ts')
    abil_changes_count = 0
    for key, body in abil_blocks:
        # Include new Champions abilities (isNonstandard: null) or mechanical overrides (on* hooks / desc)
        is_new = bool(re.search(r'isNonstandard:\s*null', body))
        has_hook = bool(re.search(r'\bon[A-Z][A-Za-z0-9_]*\(', body))
        if not (is_new or has_hook):
            continue
        tags = ['champions_new_ability'] if is_new else ['champions_mechanic_change']
        summary_lines = [
            ln.strip() for ln in body.splitlines()[1:-1]
            if ln.strip() and not ln.strip().startswith('inherit:')
        ]
        cur.execute(
            """INSERT OR REPLACE INTO ability_changes (
                hack_id, ability_name, is_custom_or_new,
                effect_old, effect_new, change_tags, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                hack_id, key, 1 if is_new else 0,
                None, ' '.join(summary_lines)[:350], json.dumps(tags),
                'Parsed from smogon/pokemon-showdown data/mods/champions/abilities.ts',
            ),
        )
        abil_changes_count += 1

    # 5. Ingest Smogon Champions curated competitive movesets into trainers + trainer_pokemon
    set_files = [
        ('championsou.json', 'Champions OU', 'Single'),
        ('championsbattlestadiumsingles.json', 'Battle Stadium Singles', 'Single'),
        ('championsvgc2026.json', 'VGC 2026', 'Double'),
        ('champions.json', 'Champions General', 'Single'),
    ]
    smogon_set_count = 0
    for fname, fmt_label, bfmt in set_files:
        fpath = SMOGON_SETS / fname
        if not fpath.exists():
            continue
        sdata = json.loads(fpath.read_text(encoding='utf-8'))
        for sp_name, sets_dict in sdata.items():
            if not isinstance(sets_dict, dict):
                continue
            for set_name, spec in sets_dict.items():
                if not isinstance(spec, dict):
                    continue
                tr_key = f'smogon_{norm(fmt_label)}_{norm(sp_name)}_{norm(set_name)}'
                cur.execute(
                    """INSERT OR REPLACE INTO trainers (
                        hack_id, trainer_key, trainer_class, trainer_name,
                        difficulty_mode, split_index, level_cap, is_milestone,
                        milestone_type, battle_format, is_mandatory, team_archetype, context_notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        hack_id, tr_key, f'Smogon {fmt_label}', f'{sp_name} — {set_name}',
                        fmt_label, 9, 50, 0,
                        'competitive_set', bfmt, 0, set_name,
                        f'Curated Smogon Champions set from data.pkmn.cc/sets/{fname}',
                    ),
                )
                tr_id = cur.lastrowid

                def pick_first(v):
                    if isinstance(v, list):
                        return v[0] if v else ''
                    return v or ''

                raw_moves = spec.get('moves', [])
                moves_4 = [pick_first(raw_moves[i]) if i < len(raw_moves) else '' for i in range(4)]
                # Keep full slash options in notes
                slash_notes = []
                for mv in raw_moves:
                    if isinstance(mv, list) and len(mv) > 1:
                        slash_notes.append('/'.join(mv))
                evs_obj = spec.get('evs', {})
                if isinstance(evs_obj, list):
                    evs_obj = evs_obj[0] if evs_obj else {}
                evs_str = '/'.join(
                    str(evs_obj.get(st, 0)) for st in ('hp', 'atk', 'def', 'spa', 'spd', 'spe')
                ) if isinstance(evs_obj, dict) and evs_obj else ''

                cur.execute(
                    """INSERT INTO trainer_pokemon (
                        trainer_id, slot_index, species_name, form_name, level,
                        held_item, ability, nature, evs,
                        move1, move2, move3, move4, role_tags, notes
                    ) VALUES (?, 1, ?, '', 50, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        tr_id, sp_name,
                        pick_first(spec.get('item')),
                        pick_first(spec.get('ability')),
                        pick_first(spec.get('nature')),
                        evs_str,
                        moves_4[0], moves_4[1], moves_4[2], moves_4[3],
                        json.dumps([fmt_label, set_name]),
                        ('Slashes: ' + ', '.join(slash_notes)) if slash_notes else '',
                    ),
                )
                smogon_set_count += 1

    # 6. Ingest Game Freak official in-game rental movesets (translated JPN -> USA)
    jpn_to_usa_move = load_rom_txt_map('wazaname.json')
    jpn_to_usa_abil = load_rom_txt_map('tokusei.json')
    jpn_to_usa_nat = load_rom_txt_map('seikaku.json')
    rental_count = 0
    for rfile in sorted((CHAMPOUT / 'masterdata' / 'rental').glob('*.json')):
        rdata = json.loads(rfile.read_text(encoding='utf-8'))
        for rec in rdata:
            if not rec.get('#技1_指定内容'):
                continue
            no = int(rec.get('no', 0))
            fo = int(rec.get('fo', 0))
            sp_name, form_name = dex_to_name.get((no, fo), (f'Dex#{no}', f'Form {fo}' if fo else ''))
            mvs = [jpn_to_usa_move.get(rec.get(f'#技{i}_指定内容', ''), rec.get(f'#技{i}_指定内容', '')) for i in range(1, 5)]
            ab = jpn_to_usa_abil.get(rec.get('#特性内容', ''), rec.get('#特性内容', ''))
            nat = jpn_to_usa_nat.get(rec.get('#性格内容', ''), rec.get('#性格内容', ''))
            tr_key = f'rental_{rec["id"]}'
            cur.execute(
                """INSERT OR REPLACE INTO trainers (
                    hack_id, trainer_key, trainer_class, trainer_name,
                    difficulty_mode, split_index, level_cap, is_milestone,
                    milestone_type, battle_format, is_mandatory, team_archetype, context_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    hack_id, tr_key, 'Official Rental', f'{sp_name} ({rfile.stem})',
                    'Official Rentals', 9, 50, 0,
                    'official_rental', 'Double', 0, rfile.stem,
                    f'Official Pokémon Champions rental set from {rfile.name}',
                ),
            )
            tr_id = cur.lastrowid
            cur.execute(
                """INSERT INTO trainer_pokemon (
                    trainer_id, slot_index, species_name, form_name, level,
                    held_item, ability, nature,
                    move1, move2, move3, move4, role_tags, notes
                ) VALUES (?, 1, ?, ?, 50, '', ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    tr_id, sp_name, form_name, ab, nat,
                    mvs[0], mvs[1], mvs[2], mvs[3],
                    json.dumps(['Official Rental', rfile.stem]),
                    f'id={rec["id"]}',
                ),
            )
            rental_count += 1

    # 7. Design intent note
    cur.execute(
        """INSERT INTO design_notes (hack_id, topic, title, summary, source_url, source_type)
           VALUES (?, 'moves', 'Pokémon Champions Curated Movepools & Competitive Balance Tuning',
                   ?, 'https://github.com/projectpokemon/champout', 'official_doc')""",
        (
            hack_id,
            f'Pokémon Champions curates {species_count} legal species/Mega forms with streamlined movepools ({len(learnset_rows)} entries), {move_changes_count} targeted move balance changes, {abil_changes_count} new/adjusted abilities, {smogon_set_count} curated competitive sets (OU/BSS/VGC 2026), and {rental_count} official in-game rental movesets.',
        ),
    )

    conn.commit()
    conn.close()
    print(f'Ingested pokemon_champions (hack_id={hack_id}):')
    print(f'  species_changes  : {species_count}')
    print(f'  pokemon_learnsets: {len(learnset_rows)}')
    print(f'  move_changes     : {move_changes_count}')
    print(f'  ability_changes  : {abil_changes_count}')
    print(f'  smogon_sets      : {smogon_set_count}')
    print(f'  official_rentals : {rental_count}')


if __name__ == '__main__':
    main()
