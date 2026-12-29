#!/usr/bin/env python3
"""
Ingest local NDS Gen 5 ROMs directly into research/romhack_analysis.sqlite:
  1. bb2_v10_definitive — Boundless Black 2 v1.1.0 + Definitive Edition (our sandbox baseline)
  2. cascade_white_2    — Cascade White 2 0.1.82 (diffed cleanly against vanilla White 2)
"""
import json
import sqlite3
import struct
import ndspy.rom
import ndspy.narc

from research.scripts.init_db import init_db, DEFAULT_DB_PATH
from tools.workspace import find_boundless_black2, find_vanilla_white2, sha256_file
from tools.nds.patch_features import DEF_BASE_ROM_PATH, DEF_EXPECTED_ROM_SHA256

VANILLA_W2_PATH = str(path) if (path := find_vanilla_white2()) else None
BB2_ENH_PATH = DEF_BASE_ROM_PATH
BB2_BASE_PATH = str(find_boundless_black2() or 'roms/boundless_black2.nds')
CW2_PATH = 'roms/cascade_white.nds'

TYPES = [
    'Normal', 'Fighting', 'Flying', 'Poison', 'Ground', 'Rock', 'Bug', 'Ghost',
    'Steel', 'Fire', 'Water', 'Grass', 'Electric', 'Psychic', 'Ice', 'Dragon',
    'Dark', 'Fairy',
]
CATEGORIES = {0: 'Status', 1: 'Physical', 2: 'Special'}
BATTLE_FORMATS = {0: 'Single', 1: 'Double', 2: 'Triple', 3: 'Rotation'}

# Standard B2W2 encounter slot rates per method
ENC_SLOTS = [
    ('grass',            0x08, 12, [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]),
    ('dark_grass',       0x38, 12, [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]),
    ('shimmering_grass', 0x68, 12, [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]),
    ('surf',             0x98,  5, [60, 30, 5, 4, 1]),
    ('rippling_surf',    0xAC,  5, [60, 30, 5, 4, 1]),
    ('super_rod',        0xC0,  5, [40, 40, 15, 4, 1]),
    ('rippling_rod',     0xD4,  5, [40, 40, 15, 4, 1]),
]

MILESTONE_CLASSES = {
    'Gym Leader', 'Leader', 'Champion', 'Elite Four', 'Plasma Boss',
    'Shadow', 'Rival', 'Subway Boss',
}
MILESTONE_NAMES = {
    'Cheren', 'Roxie', 'Burgh', 'Elesa', 'Clay', 'Skyla', 'Drayden', 'Marlon',
    'Shauntal', 'Grimsley', 'Caitlin', 'Marshal', 'Iris', 'Hugh', 'Colress',
    'Ghetsis', 'Zinzolin', 'N', 'Cynthia', 'Alder', 'Benga', 'Rood',
    'Falkner', 'Bugsy', 'Whitney', 'Morty', 'Chuck', 'Jasmine', 'Pryce', 'Clair',
    'Will', 'Koga', 'Bruno', 'Karen', 'Lance', 'Red', 'Blue', 'Silver',
}


def decode_gen5_text(raw: bytes) -> list[str]:
    """Decode a Gen 5 text container (supporting both standard and 0xF100 9-bit compressed strings)."""
    _, count = struct.unpack_from('<HH', raw, 0)
    sec_off = struct.unpack_from('<I', raw, 12)[0]
    strings = []
    for i in range(count):
        off, length, _ = struct.unpack_from('<IHH', raw, sec_off + 4 + i * 8)
        pos = sec_off + off
        if length == 0 or pos + length * 2 > len(raw):
            strings.append('')
            continue
        chars = list(struct.unpack_from(f'<{length}H', raw, pos))
        key = chars[-1] ^ 0xFFFF
        dec = [0] * length
        for j in range(length - 1, -1, -1):
            dec[j] = chars[j] ^ key
            key = ((key >> 3) | (key << 13)) & 0xFFFF

        # Decompress 9-bit packed text if leading marker is 0xF100
        if dec and dec[0] == 0xF100:
            unpacked = []
            bits = 0
            bit_cnt = 0
            for w in dec[1:]:
                if w == 0xFFFF:
                    break
                bits |= (w << bit_cnt)
                bit_cnt += 16
                while bit_cnt >= 9:
                    c9 = bits & 0x1FF
                    bits >>= 9
                    bit_cnt -= 9
                    if c9 == 0x1FF:
                        break
                    unpacked.append(c9)
            dec = unpacked

        out = []
        idx = 0
        while idx < len(dec):
            c = dec[idx]
            if c == 0xFFFF:
                break
            elif c == 0xF000:
                extra = dec[idx + 2] if idx + 2 < len(dec) else 0
                idx += 3 + extra
                continue
            elif c == 0xFFFE:
                out.append(' ')
            elif 0x20 <= c < 0xE000:
                out.append(chr(c))
            idx += 1
        strings.append(''.join(out).strip())
    return strings


def safe_get(lst: list[str], idx: int, prefix: str = '#') -> str:
    if 0 <= idx < len(lst) and lst[idx]:
        return lst[idx]
    return f'{prefix}{idx}'


def parse_personal(raw: bytes, abils: list[str], is_bb2: bool) -> dict:
    hp, atk, df, spe, spa, spd = struct.unpack_from('<6B', raw, 0)
    t1, t2 = raw[6], raw[7]
    # BB2 stores ability high bits in bytes 27..29 (or raw[24..26] directly for <=255)
    a1, a2, ha = raw[24], raw[25], raw[26]
    if is_bb2 and len(raw) >= 32:
        # Check if BB2 uses high-bit flags or 16-bit extended ability IDs elsewhere; clamp safely
        pass
    return {
        'hp': hp, 'atk': atk, 'def': df, 'spa': spa, 'spd': spd, 'spe': spe,
        'bst': hp + atk + df + spa + spd + spe,
        'type1': TYPES[t1] if t1 < len(TYPES) else f'Type{t1}',
        'type2': TYPES[t2] if t2 < len(TYPES) else f'Type{t2}',
        'abil1': safe_get(abils, a1, 'Abil#') if a1 else '',
        'abil2': safe_get(abils, a2, 'Abil#') if a2 else '',
        'ha': safe_get(abils, ha, 'Abil#') if ha else '',
    }


def parse_move(raw: bytes) -> dict:
    t = raw[0]
    cat = raw[2]
    pwr = raw[3]
    acc = raw[4]
    pp = raw[5]
    prio = struct.unpack_from('<b', raw, 6)[0]
    return {
        'type': TYPES[t] if t < len(TYPES) else f'Type{t}',
        'category': CATEGORIES.get(cat, f'Cat{cat}'),
        'power': pwr,
        'accuracy': acc,
        'pp': pp,
        'priority': prio,
    }


def build_enc_to_location_map(rom: ndspy.rom.NintendoDSRom, loc_names: list[str]) -> dict[int, str]:
    n012 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/2')])
    z0 = n012.files[0]
    enc_map: dict[int, list[str]] = {}
    for z in range(len(z0) // 48):
        e = z0[z * 48 : (z + 1) * 48]
        enc_id = e[0x14]
        loc_id = struct.unpack_from('<H', e, 0x1A)[0] & 0x3FF
        if enc_id != 0xFF and loc_id < len(loc_names) and loc_names[loc_id]:
            name = loc_names[loc_id]
            enc_map.setdefault(enc_id, [])
            if name not in enc_map[enc_id]:
                enc_map[enc_id].append(name)
    res = {}
    for eid, names in enc_map.items():
        res[eid] = names[0] if len(names) == 1 else f'{names[0]} (Zone {eid})'
    return res


def ingest_rom(conn: sqlite3.Connection, slug: str, meta: dict, rom_path: str,
               baseline_rom: ndspy.rom.NintendoDSRom | None = None, is_bb2: bool = False):
    print(f'\n=== Ingesting {slug} from {rom_path} ===')
    rom = ndspy.rom.NintendoDSRom.fromFile(rom_path)
    n002 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/2')])
    species_names = decode_gen5_text(n002.files[90])
    move_names = decode_gen5_text(n002.files[403])
    abil_names = decode_gen5_text(n002.files[374])
    item_names = decode_gen5_text(n002.files[64])
    loc_names = decode_gen5_text(n002.files[109])
    tr_classes = decode_gen5_text(n002.files[383])
    tr_names = decode_gen5_text(n002.files[382])

    # Upsert hack row (delete existing cascade if re-running)
    conn.execute('DELETE FROM hacks WHERE slug = ?', (slug,))
    cur = conn.execute(
        '''INSERT INTO hacks (slug, name, base_game, base_gen, dex_gen_max, category,
           difficulty_modes, level_cap_style, battle_style_rule, ai_tier, source_url,
           docs_url, philosophy_summary, version)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (
            slug, meta['name'], meta['base_game'], 5, meta['dex_gen_max'], meta['category'],
            json.dumps(meta['difficulty_modes']), meta['level_cap_style'], meta['battle_style_rule'],
            meta['ai_tier'], meta.get('source_url'), meta.get('docs_url'),
            meta['philosophy_summary'], meta['version'],
        ),
    )
    hack_id = cur.lastrowid

    # 1. Species & moves (either baseline dump or exact diff vs vanilla W2)
    n16 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    n21 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/1')])
    n16_base = ndspy.narc.NARC(baseline_rom.files[baseline_rom.filenames.idOf('a/0/1/6')]) if baseline_rom else None
    n21_base = ndspy.narc.NARC(baseline_rom.files[baseline_rom.filenames.idOf('a/0/2/1')]) if baseline_rom else None
    base_abils = decode_gen5_text(ndspy.narc.NARC(baseline_rom.files[baseline_rom.filenames.idOf('a/0/0/2')]).files[374]) if baseline_rom else abil_names

    sp_count = 0
    seen_sp = set()
    limit_sp = min(len(n16.files), len(species_names))
    for sid in range(1, limit_sp):
        sname = species_names[sid]
        if not sname or sname.startswith('―') or sname.startswith('-') or sname == 'Egg':
            continue
        p_new = parse_personal(n16.files[sid], abil_names, is_bb2)
        if p_new['bst'] == 0:
            continue
        form_name = ''
        if sname in seen_sp:
            form_name = f'Form#{sid}'
        seen_sp.add(sname)

        if n16_base and sid < len(n16_base.files):
            p_old = parse_personal(n16_base.files[sid], base_abils, False)
            if p_old == p_new:
                continue
            tags = []
            if p_new['bst'] > p_old['bst']: tags.append('bst_buff')
            elif p_new['bst'] < p_old['bst']: tags.append('bst_nerf')
            if (p_new['type1'], p_new['type2']) != (p_old['type1'], p_old['type2']): tags.append('retype')
            if (p_new['abil1'], p_new['abil2'], p_new['ha']) != (p_old['abil1'], p_old['abil2'], p_old['ha']): tags.append('ability_change')
        else:
            p_old = p_new
            tags = ['baseline']

        conn.execute(
            '''INSERT OR IGNORE INTO species_changes
               (hack_id, dex_number, species_name, form_name,
                type1_old, type1_new, type2_old, type2_new,
                hp_old, hp_new, atk_old, atk_new, def_old, def_new,
                spa_old, spa_new, spd_old, spd_new, spe_old, spe_new,
                bst_old, bst_new, ability1_old, ability1_new, ability2_old, ability2_new,
                hidden_abil_old, hidden_abil_new, change_tags)
               VALUES (?,?,?,?, ?,?,?,?, ?,?,?,?,?,?,?,?,?,?,?,?, ?,?, ?,?,?,?, ?,?, ?)''',
            (
                hack_id, sid, sname, form_name,
                p_old['type1'], p_new['type1'], p_old['type2'], p_new['type2'],
                p_old['hp'], p_new['hp'], p_old['atk'], p_new['atk'], p_old['def'], p_new['def'],
                p_old['spa'], p_new['spa'], p_old['spd'], p_new['spd'], p_old['spe'], p_new['spe'],
                p_old['bst'], p_new['bst'], p_old['abil1'], p_new['abil1'], p_old['abil2'], p_new['abil2'],
                p_old['ha'], p_new['ha'], json.dumps(tags),
            ),
        )
        sp_count += 1

    mv_count = 0
    for mid in range(1, min(len(n21.files), len(move_names))):
        mname = move_names[mid]
        if not mname or mname.startswith('-'):
            continue
        m_new = parse_move(n21.files[mid])
        if n21_base and mid < len(n21_base.files):
            m_old = parse_move(n21_base.files[mid])
            base_mnames = decode_gen5_text(ndspy.narc.NARC(baseline_rom.files[baseline_rom.filenames.idOf('a/0/0/2')]).files[403])
            is_custom = 1 if (mid < len(base_mnames) and base_mnames[mid] != mname) else 0
            if not is_custom and m_old == m_new:
                continue
            tags = []
            if is_custom: tags.append('repurposed_or_new')
            if m_new['power'] > m_old['power']: tags.append('power_buff')
            elif m_new['power'] < m_old['power']: tags.append('power_nerf')
            if m_new['accuracy'] > m_old['accuracy']: tags.append('acc_buff')
            if m_new['type'] != m_old['type']: tags.append('retype')
            if m_new['pp'] != m_old['pp']: tags.append('pp_change')
            if m_new['priority'] != m_old['priority']: tags.append('priority_change')
        else:
            m_old = m_new
            is_custom = 1 if mid >= 560 else 0
            tags = ['baseline'] if mid < 560 else ['gen6_9_or_definitive']

        conn.execute(
            '''INSERT OR IGNORE INTO move_changes
               (hack_id, move_name, is_custom_or_new, type_old, type_new, category_old, category_new,
                power_old, power_new, accuracy_old, accuracy_new, pp_old, pp_new,
                priority_old, priority_new, change_tags)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (
                hack_id, mname, is_custom, m_old['type'], m_new['type'],
                m_old['category'], m_new['category'], m_old['power'], m_new['power'],
                m_old['accuracy'], m_new['accuracy'], m_old['pp'], m_new['pp'],
                m_old['priority'], m_new['priority'], json.dumps(tags),
            ),
        )
        mv_count += 1

    # 2. Encounters (a/1/2/7 mapped via a/0/1/2 ZoneData)
    enc_to_loc = build_enc_to_location_map(rom, loc_names)
    n127 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/1/2/7')])
    loc_id_cache: dict[str, int] = {}
    enc_count = 0

    def get_loc_id(lname: str, prog_idx: int) -> int:
        if lname in loc_id_cache:
            return loc_id_cache[lname]
        region = 'Johto' if any(k in lname for k in (
            'New Bark', 'Cherrygrove', 'Violet', 'Azalea', 'Goldenrod', 'Ecruteak',
            'Olivine', 'Cianwood', 'Mahogany', 'Blackthorn', 'Mt. Silver', 'Lake of Rage',
            'Route 29', 'Route 30', 'Route 31', 'Route 32', 'Route 33', 'Route 34',
            'Route 35', 'Route 36', 'Route 37', 'Route 38', 'Route 39', 'Route 40',
            'Route 41', 'Route 42', 'Route 43', 'Route 44', 'Route 45', 'Route 46',
            'Sprout', 'Dark Cave', 'Union Cave', 'Slowpoke', 'Ilex', 'National Park',
            'Burned Tower', 'Tin Tower', 'Whirl Islands', 'Mt. Mortar', 'Ice Path',
            'Dragon', 'Tohjo', 'Ruins of Alph',
        )) else 'Unova'
        c = conn.execute(
            'INSERT OR IGNORE INTO locations (hack_id, name, region, progression_order) VALUES (?, ?, ?, ?)',
            (hack_id, lname, region, prog_idx),
        )
        lid = c.lastrowid or conn.execute(
            'SELECT id FROM locations WHERE hack_id = ? AND name = ?', (hack_id, lname)
        ).fetchone()[0]
        loc_id_cache[lname] = lid
        return lid

    for eid, raw in enumerate(n127.files):
        if len(raw) < 232:
            continue
        base_lname = enc_to_loc.get(eid, f'EncounterTable_{eid:03d}')
        lid = get_loc_id(base_lname, eid)
        # Parse Spring (season 0) — and note if multi-season differs
        block = raw[:232]
        for method, off, nslots, rates in ENC_SLOTS:
            for slot in range(nslots):
                so = off + slot * 4
                if so + 4 > len(block):
                    break
                sp_raw, min_lv, max_lv = struct.unpack_from('<HBB', block, so)
                sp_id = sp_raw & 0x7FF
                form_id = sp_raw >> 11
                if sp_id == 0 or max_lv == 0:
                    continue
                sname = safe_get(species_names, sp_id, 'Sp#')
                conn.execute(
                    '''INSERT INTO encounters
                       (hack_id, location_id, method, slot_index, species_name, form_name,
                        min_level, max_level, encounter_rate)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                    (hack_id, lid, method, slot + 1, sname, f'Form{form_id}' if form_id else '',
                     min_lv, max_lv, rates[slot]),
                )
                enc_count += 1

    # 3. Trainers (a/0/9/1 + a/0/9/2)
    n91 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/9/1')])
    n92 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/9/2')])
    tr_count = 0
    tp_count = 0
    for tid in range(1, min(len(n91.files), len(n92.files))):
        td = n91.files[tid]
        tp_raw = n92.files[tid]
        if len(td) < 20 or len(tp_raw) < 8:
            continue
        fmt = td[0]
        tclass_id = td[1]
        btype = td[2]
        num_mons = td[3]
        if num_mons == 0 or num_mons > 6:
            continue
        ai_flags = struct.unpack_from('<I', td, 12)[0]
        stride = len(tp_raw) // num_mons
        if stride not in (8, 10, 16, 18):
            continue

        tclass = safe_get(tr_classes, tclass_id, 'Class#').replace('⒆⒇', 'Pokémon')
        tname = safe_get(tr_names, tid, 'Trainer#')
        is_mile = 1 if (tclass in MILESTONE_CLASSES or tname in MILESTONE_NAMES) else 0
        mtype = None
        if tclass in ('Gym Leader', 'Leader'): mtype = 'gym'
        elif tclass == 'Elite Four': mtype = 'e4'
        elif tclass == 'Champion': mtype = 'champion'
        elif tclass == 'Rival' or tname in ('Hugh', 'Silver'): mtype = 'rival'
        elif is_mile and ('Plasma' in tclass or tname in ('Colress', 'Ghetsis', 'Zinzolin', 'N')): mtype = 'evil_boss'
        elif is_mile: mtype = 'miniboss'

        c = conn.execute(
            '''INSERT OR IGNORE INTO trainers
               (hack_id, trainer_key, trainer_class, trainer_name, difficulty_mode,
                is_milestone, milestone_type, battle_format, ai_flags)
               VALUES (?, ?, ?, ?, 'Normal', ?, ?, ?, ?)''',
            (hack_id, f'tr_{tid:04d}', tclass, tname, is_mile, mtype,
             BATTLE_FORMATS.get(btype, f'Type{btype}'), f'{ai_flags:#x}'),
        )
        tr_id = c.lastrowid
        if not tr_id:
            continue
        tr_count += 1

        has_moves = bool(fmt & 1)
        has_item = bool(fmt & 2)
        for k in range(num_mons):
            mo = k * stride
            iv_byte = tp_raw[mo]
            abil_byte = tp_raw[mo + 1]
            lv, sp_id, form_id = struct.unpack_from('<HHH', tp_raw, mo + 2)
            if sp_id == 0:
                continue
            item_str = ''
            m_off = mo + 8
            if has_item:
                item_id = struct.unpack_from('<H', tp_raw, mo + 8)[0]
                item_str = safe_get(item_names, item_id, 'Item#') if item_id else ''
                m_off = mo + 10
            ms = ['', '', '', '']
            if has_moves and m_off + 8 <= mo + stride:
                mids = struct.unpack_from('<4H', tp_raw, m_off)
                ms = [safe_get(move_names, m, 'Move#') if m else '' for m in mids]

            conn.execute(
                '''INSERT OR IGNORE INTO trainer_pokemon
                   (trainer_id, slot_index, species_name, form_name, level, held_item,
                    ability, ivs, move1, move2, move3, move4)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (tr_id, k + 1, safe_get(species_names, sp_id, 'Sp#'),
                 f'Form{form_id}' if form_id else '', lv, item_str,
                 f'Slot{abil_byte >> 4}' if (abil_byte >> 4) else '',
                 str(round(iv_byte * 31 / 255)), ms[0], ms[1], ms[2], ms[3]),
            )
            tp_count += 1

    conn.commit()
    print(f'  Inserted: {sp_count} species, {mv_count} moves, {len(loc_id_cache)} locations, '
          f'{enc_count} encounter slots, {tr_count} trainers, {tp_count} trainer mons')


def main():
    conn = init_db(DEFAULT_DB_PATH, reset=False)
    r_w2 = ndspy.rom.NintendoDSRom.fromFile(VANILLA_W2_PATH) if VANILLA_W2_PATH else None

    if r_w2 is None:
        raise SystemExit("Cascade White comparisons require a clean White 2 ROM.")
    if sha256_file(BB2_ENH_PATH) != DEF_EXPECTED_ROM_SHA256:
        raise SystemExit("Unexpected Definitive ROM. Rebuild with make rom.")
    cascade_digest = sha256_file(CW2_PATH)
    ingest_rom(
        conn,
        slug='bb2_v10_definitive',
        meta={
            'name': 'Boundless Black 2 v1.1.0 + Definitive Edition (Sandbox Baseline)',
            'base_game': 'Black 2',
            'dex_gen_max': 9,
            'category': 'sandbox_baseline',
            'difficulty_modes': ['Easy', 'Normal', 'Challenge'],
            'level_cap_style': 'mode_dependent',
            'battle_style_rule': 'mode_dependent',
            'ai_tier': 'Unverified by roster extraction',
            'source_url': 'https://github.com/magickappy/boundless-black-2',
            'docs_url': 'https://magickappy.github.io/boundless-black-2/docs/',
            'philosophy_summary': 'Definitive Edition comparison build, separate from the Unwritten campaign.',
            'version': '1.1.0+def1.1.0.5',
        },
        rom_path=BB2_ENH_PATH,
        baseline_rom=None,
        is_bb2=True,
    )

    ingest_rom(
        conn,
        slug='cascade_white_2',
        meta={
            'name': 'Pokemon Cascade White 2',
            'base_game': 'White 2',
            'dex_gen_max': 5,
            'category': 'difficulty',
            'difficulty_modes': ['Normal'],
            'level_cap_style': 'unknown',
            'battle_style_rule': 'unknown',
            'ai_tier': 'Unverified by roster extraction',
            'source_url': 'https://github.com/GabrielGroenendaal/CascadeWhite2CodeInjection',
            'docs_url': 'https://github.com/GabrielGroenendaal/CascadeWhite2CodeInjection',
            'philosophy_summary': 'Local roster and encounter extraction with species and move differences against White 2.',
            'version': ('0.1.82 (local label)' if cascade_digest ==
                        '184b2f953768806bdc2dda79dc99aae8cea059d43e270ceeea19db7c5e88e819'
                        else 'local ' + cascade_digest[:12]),
        },
        rom_path=CW2_PATH,
        baseline_rom=r_w2,
        is_bb2=False,
    )
    conn.close()


if __name__ == '__main__':
    main()
