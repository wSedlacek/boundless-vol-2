from __future__ import annotations

import re
import struct
import ndspy.rom
import ndspy.narc

from tools.unwritten.base_lib import (
    BANNED_ITEMS, BANNED_MOVES, item_issue, norm_key, personal_index_for, read_personal, patch_gen5_dialogue_table, read_levelup_moves, read_tml1_compat, decode_evo_target,
)


def check_recreatable_moves(lut, rom, n016, n018, n019, tm_bit_map, ext_tm_map, tml_buf, all_tr_by_id, variants, errors):
    # Law 15c-iv: All-Level Player-Recreatable Moveset Gate across ALL 1,139 active trainers
    # Every move on every non-Smeargle trainer Pokémon (at any level) MUST be obtainable by the player
    # via the evolutionary line's level-up learnsets, TM01-TM95 + HM01-HM06, TML1 (TM96-TM199), Egg moves,
    # or B2W2 Move Tutors!
    _tm_hm_bits_4e = dict(tm_bit_map)
    for _m_hm, _b_hm in (
        ('Wild Charge', 92), ('Rock Smash', 93), ('Snarl', 94),
        ('Cut', 95), ('Fly', 96), ('Surf', 97), ('Strength', 98), ('Waterfall', 99), ('Dive', 100),
    ):
        _tm_hm_bits_4e[lut.move_id(_m_hm)] = _b_hm
    _tutor_groups_4e = [
        (0x38, 1, [lut.move_id(m) for m in ('Grass Pledge', 'Fire Pledge', 'Water Pledge', 'Frenzy Plant', 'Blast Burn', 'Hydro Cannon', 'Draco Meteor')]),
        (0x3C, 4, [lut.move_id(m) for m in ('Bug Bite', 'Covet', 'Super Fang', 'Dual Chop', 'Signal Beam', 'Iron Head', 'Seed Bomb', 'Drill Run', 'Bounce', 'Low Kick', 'Gunk Shot', 'Uproar', 'ThunderPunch', 'Fire Punch', 'Ice Punch')]),
        (0x40, 4, [lut.move_id(m) for m in ('Magic Coat', 'Block', 'Earth Power', 'Foul Play', 'Gravity', 'Magnet Rise', 'Iron Defense', 'Last Resort', 'Superpower', 'Electroweb', 'Icy Wind', 'Aqua Tail', 'Dark Pulse', 'Zen Headbutt', 'Dragon Pulse', 'Hyper Voice', 'Iron Tail')]),
        (0x44, 4, [lut.move_id(m) for m in ('Bind', 'Snore', 'Knock Off', 'Synthesis', 'Heat Wave', 'Role Play', 'Heal Bell', 'Tailwind', 'Sky Attack', 'Pain Split', 'Giga Drain', 'Drain Punch', 'Roost')]),
        (0x48, 4, [lut.move_id(m) for m in ('Gastro Acid', 'Worry Seed', 'Spite', 'After You', 'Helping Hand', 'Trick', 'Magic Room', 'Wonder Room', 'Endeavor', 'Outrage', 'Recycle', 'Snatch', 'Stealth Rock', 'Sleep Talk', 'Skill Swap')]),
    ]
    _evo_parents_4e: dict[int, set[int]] = {}
    for _sp4e in range(1, min(len(n019.files), 1029)):
        _r19_4e = bytes(n019.files[_sp4e])
        for _o19_4e in range(0, len(_r19_4e) - 5, 6):
            _em4e, _ep4e, _et4e = struct.unpack_from('<HHH', _r19_4e, _o19_4e)
            if _em4e != 0:
                _ts4e, _ = decode_evo_target(_et4e)
                if 1 <= _ts4e < 1029 and _ts4e != _sp4e:
                    _evo_parents_4e.setdefault(_ts4e, set()).add(_sp4e)
    _n124_4e = ndspy.narc.NARC(rom.getFileByName('a/1/2/4'))
    _learn_pool_cache_4e: dict[tuple[int, int], set[int]] = {}

    def _full_player_pool_4e(rom_species_q: int, fm_q: int) -> set[int]:
        key_q = (rom_species_q, fm_q)
        if key_q in _learn_pool_cache_4e:
            return _learn_pool_cache_4e[key_q]
        ancs = {rom_species_q}
        stk = [rom_species_q]
        while stk:
            cur = stk.pop()
            for par in _evo_parents_4e.get(cur, ()):
                if par not in ancs:
                    ancs.add(par)
                    stk.append(par)
        mset: set[int] = set()
        for a in ancs:
            for f_try in ({fm_q, 0} if a == rom_species_q else {0}):
                personal_index_q = personal_index_for(n016, a, f_try)
                if personal_index_q < len(n018.files):
                    mset |= read_levelup_moves(bytes(n018.files[personal_index_q]))
                if personal_index_q < len(n016.files):
                    rp_q = bytes(n016.files[personal_index_q])
                    if len(rp_q) >= 53:
                        tmb_q = rp_q[40:53]
                        for mid_q, bit_q in _tm_hm_bits_4e.items():
                            if bit_q < 104 and ((tmb_q[bit_q >> 3] >> (bit_q & 7)) & 1):
                                mset.add(mid_q)
                    if len(rp_q) >= 0x4C:
                        for off_t, sz_t, mlist_t in _tutor_groups_4e:
                            val_t = rp_q[off_t] if sz_t == 1 else struct.unpack_from('<I', rp_q, off_t)[0]
                            for bi_t, mid_t in enumerate(mlist_t):
                                if (val_t >> bi_t) & 1:
                                    mset.add(mid_t)
                    mset |= read_tml1_compat(tml_buf, personal_index_q, ext_tm_map)
            if a < len(_n124_4e.files):
                eraw_q = bytes(_n124_4e.files[a])
                if len(eraw_q) >= 2:
                    ecnt_q = struct.unpack_from('<H', eraw_q, 0)[0]
                    if 2 + ecnt_q * 2 <= len(eraw_q):
                        mset.update(struct.unpack_from(f'<{ecnt_q}H', eraw_q, 2))
        _learn_pool_cache_4e[key_q] = mset
        return mset

    for _tr4e in [*all_tr_by_id.values(), *variants]:
        _tid4e = int(_tr4e['id'])
        for _p4e in _tr4e.get('pokemon', []):
            if norm_key(_p4e['species']) == 'smeargle':
                continue
            _rom_species_4e = lut.rom_species(_p4e['species'])
            _fm4e = int(_p4e.get('form', 0))
            _pool4e = _full_player_pool_4e(_rom_species_4e, _fm4e)
            for _mv4e in _p4e.get('moves', []):
                if _mv4e and lut.move_id(_mv4e) not in _pool4e:
                    errors.append(
                        f"[Law 15c-iv All-Level Legality] tr_{_tid4e} {_p4e['species']} Lv {_p4e['level']} uses "
                        f"player-unrecreatable move {_mv4e!r} (not in family level-up/TM01-199/HM/Egg/Tutor)"
                    )


def check_route_pacing(routes_cfg, errors, stats):
    # Law 17: Normal Route Pacing Gate — Aggregate AND Per-Region (Unova & Johto independently, zero untagged trainers!)
    route_list = routes_cfg.get('trainers', [])
    if route_list:
        for rt in route_list:
            if rt.get('region') not in ('Unova', 'Johto'):
                errors.append(f"[Law 17 Route Region] Route trainer tr_{rt.get('id')} has invalid/empty region {rt.get('region')!r} (must be 'Unova' or 'Johto')")
        active_routes = [t for t in route_list if t.get('role') != 'unused_placeholder']
        pacing_parts = []
        for reg_lbl, sub_list in (
            ('All', active_routes),
            ('Unova', [t for t in active_routes if t.get('region') == 'Unova']),
            ('Johto', [t for t in active_routes if t.get('region') == 'Johto']),
        ):
            if not sub_list:
                continue
            r_mons = sum(len(t['pokemon']) for t in sub_list)
            r_avg = r_mons / len(sub_list)
            r_items = sum(1 for t in sub_list for m in t['pokemon'] if m.get('item'))
            r_item_pct = 100.0 * r_items / r_mons if r_mons else 0.0
            r_six = sum(1 for t in sub_list if len(t['pokemon']) == 6)
            if not (2.2 <= r_avg <= 2.8):
                errors.append(f"[Law 17 Route Pacing ({reg_lbl})] avg mons {r_avg:.2f} outside [2.20, 2.80]")
            if r_item_pct > 15.0:
                errors.append(f"[Law 17 Route Pacing ({reg_lbl})] item rate {r_item_pct:.1f}% exceeds 15.0% cap")
            if r_six > 0:
                errors.append(f"[Law 17 Route Pacing ({reg_lbl})] found {r_six} 6-Pokémon route trainers (must be 0)")
            pacing_parts.append(f'{reg_lbl} {r_avg:.2f}/{r_item_pct:.1f}%')
        stats['route_pacing'] = ', '.join(pacing_parts)


def check_dialogue_hints(load_json, lut, n003, all_tr_by_id, errors, stats):
    # 7. Law 13 Dialogue Hints Validation (a/0/0/3 round-trip check + Law 13a Gym Guide Roster Parity!)
    dlg_cfg = load_json('dialogue_hints.json', {'hints': []})
    _GYM_BANK_ROSTERS: dict[int, tuple[int, ...]] = {
        171: (156, 764),  # Cheren
        181: (157, 765),  # Roxie
        35:  (154, 766),  # Burgh
        73:  (153, 767),  # Elesa
        108: (158, 768),  # Clay
        127: (155, 769),  # Skyla
        140: (159, 770),  # Drayden
        190: (160, 771),  # Marlon
        165: (38, 40, 39, 41, 341, 772, 773, 774, 775, 776),  # Unova League Lobby
        156: (38, 40, 39, 41, 341, 772, 773, 774, 775, 776),  # Unova League Plaza Statue (Per-Room Briefings)
        783: (1086,),  # Falkner
        798: (1108,),  # Bugsy
        819: (1141,),  # Whitney
        771: (1070,),  # Morty
        754: (1059,),  # Chuck
        749: (1061,),  # Jasmine
        835: (1153,),  # Pryce
        845: (1213,),  # Clair
    }
    species_word_re = {
        lut.species_names[rom_species]: re.compile(r'(?<![A-Za-z])' + re.escape(lut.species_names[rom_species]) + r'(?![A-Za-z])')
        for rom_species in range(1, len(lut.species_names))
        if lut.species_names[rom_species] and len(lut.species_names[rom_species]) >= 4 and not lut.species_names[rom_species].startswith('-')
    }
    by_bank: dict[int, dict[int, str]] = {}
    for h in dlg_cfg.get('hints', []):
        bid, lid, txt = int(h['bank_id']), int(h['line_id']), str(h['text'])
        if not (0 <= bid < len(n003.files)):
            errors.append(f"[dialogue_hints] Invalid a/0/0/3 bank_id {bid} ({h.get('gym')})")
            continue
        by_bank.setdefault(bid, {})[lid] = txt
        if bid in _GYM_BANK_ROSTERS:
            roster_sps = {
                norm_key(p['species'])
                for rtid in _GYM_BANK_ROSTERS[bid]
                if rtid in all_tr_by_id
                for p in all_tr_by_id[rtid]['pokemon']
            }
            _flat_dlg = txt.replace('[SCROLL]\n', ' ').replace('\n', ' ')
            _boss_sents = [
                _s.strip()
                for _pb in _flat_dlg.split('[PAGE]')
                for _s in re.split(r'[.!]', _pb)
                if _s.strip() and not _s.strip().lower().startswith(('bring ', 'prep '))
            ]
            _boss_txt = ' '.join(_boss_sents)
            if bid not in (165, 156) and sum(norm_key(name) in roster_sps and bool(rx.search(_boss_txt))
                                               for name, rx in species_word_re.items()) > 2:
                errors.append(f"[Law 13a Dialogue Roster] {bid}:{lid} reveals more than two team members")
            for sp_nm, rx in species_word_re.items():
                if rx.search(_boss_txt) and norm_key(sp_nm) not in roster_sps:
                    errors.append(f"[Law 13a Dialogue Roster] {h.get('gym')} (bank {bid}:{lid}) names {sp_nm!r} which is not on that leader's roster")
    # Exact canonical (bank_id, line_id) & required tactical keywords for Law 13a (rejects relocated lines & unrelated prose!)
    _REQUIRED_BRIEFING_LINES: dict[tuple[int, int], tuple[str, ...]] = {
        (171, 22): ('Cheren', 'Work Up'),
        (181, 1):  ('Poison', 'Toxic Spikes'),
        (35,  6):  ('Burgh', 'Scizor'),
        (73,  20): ('Elesa', 'Volt Switch'),
        (108, 22): ('Clay', 'Sandstorm'),
        (127, 8):  ('Skyla', 'Tailwind'),
        (127, 9):  ('Skyla', 'Tailwind'),
        (140, 21): ('Drayden', 'Haxorus'),
        (190, 10): ('Marlon', 'Rain'),
        (165, 1):  ('Elite Four', 'Shauntal', 'Grimsley', 'Marshal', 'Caitlin', 'Iris'),
        (156, 0):  ('Shauntal', 'Grimsley', 'Marshal', 'Caitlin', 'Iris', 'Knock Off'),
        (783, 1):  ('Falkner', 'Tailwind'),
        (798, 0):  ('Bugsy', 'Scizor'),
        (819, 8):  ('Whitney', 'Miltank'),
        (771, 7):  ('Morty', 'Gengar'),
        (754, 2):  ('Chuck', 'Fighting'),
        (749, 9):  ('Jasmine', 'Steelix'),
        (835, 0):  ('Pryce', 'Abomasnow'),
        (845, 0):  ('Clair', 'Kingdra'),
    }
    # Full multi-word + signature single-word move vocabulary (catches ANY phantom move like 'Sacred Fire', NOT a short allowlist!)
    _EXTRA_SINGLE_MVS = {
        'pursuit', 'hex', 'tailwind', 'earthquake', 'outrage', 'hurricane', 'blizzard',
        'overheat', 'scald', 'spore', 'taunt', 'encore', 'roost', 'defog', 'explosion',
        'megahorn', 'flamethrower', 'thunderbolt', 'surf', 'psychic',
    }
    _GENERIC_PHRASE_SKIP = {'psychic terrain', 'electric terrain', 'grassy terrain', 'misty terrain', 'white herb'}
    move_word_re = {
        lut.move_names[mid]: re.compile(r'(?<![A-Za-z])' + re.escape(lut.move_names[mid]) + r'(?![A-Za-z])')
        for mid in range(1, len(lut.move_names))
        if lut.move_names[mid]
        and not lut.move_names[mid].startswith('-')
        and lut.move_names[mid].lower() not in _GENERIC_PHRASE_SKIP
        and (
            (' ' in lut.move_names[mid] or '-' in lut.move_names[mid])
            or norm_key(lut.move_names[mid]) in _EXTRA_SINGLE_MVS
        )
    }
    # Per-chamber League Plaza Statue roster mapping (prevents cross-chamber move pooling like 'Grimsley uses Calm Mind'!)
    _STATUE_CHAMBER_ROSTERS: list[tuple[str, tuple[int, ...]]] = [
        ('shauntal', (38, 772)),
        ('grimsley', (40, 773)),
        ('marshal',  (39, 774)),
        ('caitlin',  (41, 775)),
        ('iris',     (341, 776)),
    ]

    def _check_briefing_moves(req_bank: int, req_line: int, txt_chunk: str, tids: tuple[int, ...], label: str = '', normal_tid: int | None = None) -> None:
        roster_mvs = {
            norm_key(mv)
            for rtid in tids
            if rtid in all_tr_by_id
            for p in all_tr_by_id[rtid]['pokemon']
            for mv in p.get('moves', [])
        }
        normal_mvs = {
            norm_key(mv)
            for p in all_tr_by_id[normal_tid]['pokemon']
            for mv in p.get('moves', [])
        } if (normal_tid is not None and normal_tid in all_tr_by_id) else roster_mvs
        flat_txt = txt_chunk.replace('[SCROLL]\n', ' ').replace('\n', ' ')
        for page_blk in flat_txt.split('[PAGE]'):
            for sent in re.split(r'[.!]', page_blk):
                sl = sent.strip()
                if not sl:
                    continue
                low_s = sl.lower()
                if low_s.startswith(('bring ', 'prep ', 'strong ', 'ground,', 'fire,', 'water,', 'electric,', 'fairy,', 'grass,', 'dark ', 'brick break', 'ice,')):
                    continue
                if any(p in low_s for p in ('will carry', 'will shut', 'will tear', 'can break', 'can turn', 'can ground', 'will clip', 'will burn', 'will break', 'will pierce', 'will crack', 'will claim', 'will melt')):
                    continue
                # Strip parenthetical "(... on Challenge)" clauses when checking unconditional Normal-mode accuracy
                uncond_sl = re.sub(r'\([^)]*challenge[^)]*\)', '', sl, flags=re.IGNORECASE)
                for mv_nm, mrx in move_word_re.items():
                    if mrx.search(sl):
                        if mv_nm.lower() == 'psychic' and re.search(r'Psychic(?:-type| Terrain| setup| moves| coverage)', sl):
                            continue
                        if norm_key(mv_nm) not in roster_mvs:
                            errors.append(f"[Law 13a Briefing Move] a/0/0/3[{req_bank}][{req_line}]{label} warns about {mv_nm!r} which is not on that leader's roster")
                        elif normal_tid is not None and mrx.search(uncond_sl) and norm_key(mv_nm) not in normal_mvs:
                            errors.append(f"[Law 13a Briefing Mode] a/0/0/3[{req_bank}][{req_line}]{label} lists Challenge-only move {mv_nm!r} without '(... on Challenge)' qualifier!")

    for (req_bank, req_line), req_kws in sorted(_REQUIRED_BRIEFING_LINES.items()):
        if req_bank not in by_bank or req_line not in by_bank[req_bank]:
            errors.append(f"[Law 13a Missing Briefing] Required Gym/League briefing a/0/0/3[{req_bank}][{req_line}] is missing from dialogue_hints.json!")
        else:
            btxt = by_bank[req_bank][req_line]
            for kw in req_kws:
                if kw.lower() not in btxt.lower():
                    errors.append(f"[Law 13a Briefing Content] a/0/0/3[{req_bank}][{req_line}] missing required tactical keyword {kw!r}")
            if req_bank == 156 and req_line == 0:
                # Per-chamber verification on League Plaza Statue (enforcing BOTH roster membership AND Normal vs Challenge qualifier!)
                for pg in btxt.split('[PAGE]'):
                    pg_low = pg.lower()
                    matched_tids = None
                    matched_lbl = ''
                    for ch_kw, ch_tids in _STATUE_CHAMBER_ROSTERS:
                        if ch_kw in pg_low:
                            matched_tids = ch_tids
                            matched_lbl = f' ({ch_kw.title()})'
                            break
                    if matched_tids is not None:
                        _check_briefing_moves(req_bank, req_line, pg, matched_tids, matched_lbl, normal_tid=matched_tids[0])
            elif req_bank in _GYM_BANK_ROSTERS:
                _gym_tids = _GYM_BANK_ROSTERS[req_bank]
                _check_briefing_moves(req_bank, req_line, btxt, _gym_tids, normal_tid=_gym_tids[0])
    for bid, repl in by_bank.items():
        try:
            patched_bank = patch_gen5_dialogue_table(bytes(n003.files[bid]), repl)
            # Sanity-check header & string count preserved
            _, sc_old = struct.unpack_from('<HH', bytes(n003.files[bid]), 0)
            _, sc_new = struct.unpack_from('<HH', patched_bank, 0)
            if sc_old != sc_new:
                errors.append(f"[dialogue_hints] a/0/0/3[{bid}] string count changed {sc_old}->{sc_new}")
        except Exception as exc:
            errors.append(f"[dialogue_hints] a/0/0/3[{bid}]: {exc}")
    stats['dialogue_hints_patched'] = len(dlg_cfg.get('hints', []))
    return by_bank


def check_trainer_evolutions(lut, n016, n019, n021, all_trainers, errors):
    # Law 15c-v & 4e-vi: Opponent Evolution-Stage Legality, Explicit Ability & Non-Zero-Damage Move Gates (all trainers)
    _min_evo_lv_4ev: dict[int, tuple[int, int]] = {}
    for _src_4ev, _eraw_4ev in enumerate(n019.files):
        for _ej_4ev in range(0, len(_eraw_4ev) - 5, 6):
            _em_4ev, _ep_4ev, _et_4ev = struct.unpack_from('<HHH', _eraw_4ev, _ej_4ev)
            if _em_4ev == 0 or _et_4ev == 0:
                continue
            _tsp_4ev, _tfm_4ev = decode_evo_target(_et_4ev, 0, n016)
            if _em_4ev in (4, 9, 10, 11, 12, 13, 14, 15, 23, 24) and 2 <= _ep_4ev <= 99:
                _prev_4ev = _min_evo_lv_4ev.get(_tsp_4ev)
                if _prev_4ev is None or _ep_4ev < _prev_4ev[0]:
                    _min_evo_lv_4ev[_tsp_4ev] = (_ep_4ev, _src_4ev)
    _ZERO_DMG_EXEMPT = {'ditto', 'wobbuffet', 'wynaut', 'pyukumuku'}
    for _t4ev in all_trainers:
        _tid4ev = int(_t4ev['id'])
        for _p4ev in _t4ev.get('pokemon', []):
            _sp4ev = _p4ev.get('species', '')
            _lv4ev = int(_p4ev.get('level', 1))
            _rom_species_4ev = lut.rom_species(_sp4ev)
            if _rom_species_4ev in _min_evo_lv_4ev:
                _req4ev, _pre4ev = _min_evo_lv_4ev[_rom_species_4ev]
                if _lv4ev < _req4ev:
                    errors.append(
                        f"[Law 15c-v Evo Legality] tr_{_tid4ev} ({_t4ev.get('name')}) {_sp4ev} Lv {_lv4ev} < req evo Lv {_req4ev}"
                    )
            _ab4ev = _p4ev.get('ability')
            if not _ab4ev or _ab4ev == 0 or _ab4ev == '':
                errors.append(f"[Law 15c-vi Explicit Ability] tr_{_tid4ev} ({_t4ev.get('name')}) {_sp4ev} missing explicit ability")
            if norm_key(_sp4ev) not in _ZERO_DMG_EXEMPT:
                _mvs4ev = [m for m in _p4ev.get('moves', []) if m]
                _has_dmg4ev = False
                for _mn4ev in _mvs4ev:
                    _mid4ev = lut.move_id(_mn4ev)
                    if _mid4ev < len(n021.files) and n021.files[_mid4ev][2] != 0:
                        _has_dmg4ev = True
                        break
                if not _has_dmg4ev:
                    errors.append(
                        f"[Law 15c-vi No Damaging Move] tr_{_tid4ev} ({_t4ev.get('name')}) {_sp4ev} Lv {_lv4ev} has no damaging move ({_mvs4ev})"
                    )


def check_trainer_sets(lut, n021, unova_cfg, johto_cfg, routes_cfg, variants, errors):
    # Law 15b: Global Trainer Moveset & Ability Hygiene (0 double-lock, 0 Lv50+ filler, 0 inert weather, 0 NoGuard+DynPunch, 0 SereneGrace+Flinch)
    _LOCK_4F = {'Outrage', 'Thrash', 'Petal Dance', 'Raging Fury', 'Uproar'}
    _FILL50_4F = {
        'Round', 'Secret Power', 'Last Resort', 'Chip Away', 'Snore', 'Echoed Voice', 'Covet',
        'Tackle', 'Scratch', 'Pound', 'Quick Attack', 'Swift', 'Strength', 'Cut', 'Rock Smash',
        'Slam', 'Stomp', 'Take Down', 'Headbutt', 'Fury Swipes', 'Fury Attack', 'Double Hit',
        'Comet Punch', 'Bide', 'Mega Punch', 'Mega Kick', 'Rage', 'Retaliate', 'Flame Wheel',
        'Shadow Punch', 'Ominous Wind', 'Acid', 'Shock Wave', 'BubbleBeam', 'Spark', 'Bite',
        'Gust', 'Ember', 'Water Gun', 'Vine Whip', 'ThunderShock', 'Confusion', 'Mud-Slap',
        'Smog', 'Poison Sting', 'Rollout',
    }
    _WDEP_4F = {
        'Solar Power', 'Chlorophyll', 'Leaf Guard', 'Harvest', 'Flower Gift',
        'Swift Swim', 'Rain Dish', 'Sand Rush', 'Sand Force', 'Sand Veil',
        'Slush Rush', 'Ice Body', 'Snow Cloak',
    }
    _WSET_4F = {
        'Drought', 'Drizzle', 'Sand Stream', 'Snow Warning', 'Orichalcum Pulse',
        'Sunny Day', 'Rain Dance', 'Sandstorm', 'Hail', 'Snowscape', 'Chilly Reception',
    }
    _REC_4F = {
        'Brave Bird', 'Flare Blitz', 'Head Smash', 'Double-Edge', 'Wild Charge', 'Wood Hammer',
        'Wave Crash', 'Volt Tackle', 'Head Charge', 'Submission', 'Take Down', 'Jump Kick',
        'Hi Jump Kick', 'High Jump Kick', 'Light of Ruin',
    }
    _SET_4F = {
        'Swords Dance', 'Nasty Plot', 'Dragon Dance', 'Calm Mind', 'Bulk Up', 'Quiver Dance',
        'Shell Smash', 'Shift Gear', 'Coil', 'Curse', 'Work Up', 'Agility', 'Rock Polish',
        'Autotomize', 'Iron Defense', 'Amnesia', 'Acid Armor', 'Cotton Guard', 'Barrier',
        'Cosmic Power', 'Stockpile', 'Tail Glow', 'Growth', 'Hone Claws', 'Howl', 'Meditate',
        'Focus Energy', 'Victory Dance', 'Tidy Up', 'No Retreat', 'Clangorous Soul',
        'Acupressure', 'Belly Drum', 'Geomancy', 'Charge Beam', 'Flame Charge',
        'Power-Up Punch', 'Trailblaze',
    }
    _SG_FLINCH_4F = {'Air Slash', 'Iron Head', 'Rock Slide', 'Zen Headbutt'}
    _status_mvs_4f = {lut.move_names[i] for i in range(len(n021.files)) if len(n021.files[i]) >= 4 and n021.files[i][2] == 0}
    _NON_MEGA_ITE_4F = {'Eviolite', 'Meteorite'}
    def _is_mega_stone_4f(it_s: str) -> bool:
        s = (it_s or '').strip()
        return bool(s) and s not in _NON_MEGA_ITE_4F and (
            s.endswith('ite') or s.endswith('ite X') or s.endswith('ite Y') or s.endswith('ite G')
        )
    _inline_chal_4f = []
    for _grp_c in (unova_cfg, johto_cfg, routes_cfg):
        for _tc_src in _grp_c.get('trainers', []):
            _chp = _tc_src.get('challenge')
            if not (_chp and _chp.get('party_id') and _chp.get('sets')):
                continue
            _cmons = []
            for _s_idx, (_pm, _cs) in enumerate(zip(_tc_src['pokemon'], _chp['sets'])):
                _mc = dict(_pm)
                if _cs.get('moves'):
                    _mc['moves'] = list(_cs['moves'])
                if 'item' in _cs:
                    _mc['item'] = _cs['item']
                for _kov in ('level', 'ability', 'form', 'species'):
                    if _cs.get(_kov) is not None:
                        _mc[_kov] = int(_cs[_kov]) if _kov in ('level', 'form') else _cs[_kov]
                _norm_it = (_pm.get('item') or '').strip()
                _chal_it = (_mc.get('item') or '').strip()
                if _norm_it and not _chal_it:
                    errors.append(
                        f"[Law 15b Challenge Item Drop] tr_{_tc_src['id']}→{_chp['party_id']} "
                        f"slot {_s_idx} ({_mc['species']}) drops Normal held item {_norm_it!r}"
                    )
                if _is_mega_stone_4f(_norm_it) and not _is_mega_stone_4f(_chal_it):
                    errors.append(
                        f"[Law 15b Challenge Mega Stone Drop] tr_{_tc_src['id']}→{_chp['party_id']} "
                        f"slot {_s_idx} ({_mc['species']}) drops Normal Mega Stone {_norm_it!r} for {_chal_it!r}"
                    )
                _cmons.append(_mc)
            _crec = dict(_tc_src)
            _crec['id'] = int(_chp['party_id'])
            _crec['mode'] = 'Challenge'
            _crec['pokemon'] = _cmons
            _inline_chal_4f.append(_crec)
    for group in (unova_cfg, johto_cfg, routes_cfg, {'trainers': variants}, {'trainers': _inline_chal_4f}):
        for _t4f in group.get('trainers', []):
            _tmvs4f = {m for p in _t4f['pokemon'] for m in p.get('moves', [])}
            _tabs4f = {p.get('ability') for p in _t4f['pokemon']}
            _tits4f = {p.get('item') for p in _t4f['pokemon']}
            _hasw4f = bool((_tmvs4f | _tabs4f) & _WSET_4F) or ('Charizardite Y' in _tits4f)
            # Law 15b Boss Duplicate Held Item Gate (applies to BOTH Normal & inline Challenge bosses!)
            if _t4f.get('role') in ('gym_leader', 'elite_four', 'champion', 'evil_boss', 'rival', 'postgame_boss'):
                _seen_boss_it: set[str] = set()
                for _p4f_it in _t4f['pokemon']:
                    _bit = (_p4f_it.get('item') or '').strip()
                    if _bit and _bit in _seen_boss_it:
                        errors.append(f"[Law 15b Boss Dup Item] tr_{_t4f['id']} ({_t4f.get('name', '?')}) carries duplicate held item {_bit!r}")
                    elif _bit:
                        _seen_boss_it.add(_bit)
            for _p4f in _t4f['pokemon']:
                _m4f = set(_p4f.get('moves', []))
                _a4f = _p4f.get('ability')
                _it4f = _p4f.get('item') or ''
                _lv4f = int(_p4f['level'])
                if len(_m4f & _LOCK_4F) >= 2:
                    errors.append(f"[Law 15b Double-Lock] tr_{_t4f['id']} {_p4f['species']} carries 2+ locking moves: {sorted(_m4f & _LOCK_4F)}")
                if _lv4f >= 50 and (_m4f & _FILL50_4F):
                    errors.append(f"[Law 15b Lv50 Filler] tr_{_t4f['id']} Lv{_lv4f} {_p4f['species']} carries filler move(s): {sorted(_m4f & _FILL50_4F)}")
                if _a4f in _WDEP_4F and not _hasw4f and not (_it4f.endswith('ite') or 'ite ' in _it4f):
                    errors.append(f"[Law 15b Inert Weather] tr_{_t4f['id']} {_p4f['species']} has inert {_a4f} without team weather setter")
                if _a4f == 'Prankster' and not (_m4f & _status_mvs_4f):
                    errors.append(f"[Law 15b Dead Prankster] tr_{_t4f['id']} {_p4f['species']} has Prankster with 0 status moves")
                if _a4f == 'Rock Head' and _lv4f >= 15 and not (_m4f & _REC_4F):
                    errors.append(f"[Law 15b Dead Rock Head] tr_{_t4f['id']} {_p4f['species']} has Rock Head with 0 recoil moves")
                if _a4f == 'Simple' and not (_m4f & _SET_4F):
                    errors.append(f"[Law 15b Dead Simple] tr_{_t4f['id']} {_p4f['species']} has Simple with 0 setup moves")
                if _it4f == 'Light Clay' and not (_m4f & {'Reflect', 'Light Screen', 'Aurora Veil'}):
                    errors.append(f"[Law 15b Dead Light Clay] tr_{_t4f['id']} {_p4f['species']} holds Light Clay with 0 screen moves")
                if _a4f == 'No Guard' and 'DynamicPunch' in _m4f:
                    errors.append(f"[Law 15b Guaranteed Confusion] tr_{_t4f['id']} {_p4f['species']} pairs No Guard + DynamicPunch")
                if _a4f == 'Serene Grace' and (_m4f & _SG_FLINCH_4F):
                    errors.append(f"[Law 15b Serene Grace Flinch] tr_{_t4f['id']} {_p4f['species']} pairs Serene Grace + {sorted(_m4f & _SG_FLINCH_4F)}")
                # Law 15b Backwards Setup & Dead Route Abilities gates
                _cats4f = [n021.files[lut.move_id(m)][2] for m in _m4f if 0 < lut.move_id(m) < len(n021.files)]
                _np4f = sum(1 for c in _cats4f if c == 1)
                _ns4f = sum(1 for c in _cats4f if c == 2)
                _mnk4f = {norm_key(m) for m in _m4f}
                _tmnk4f = {norm_key(m) for m in _tmvs4f}
                _tabnk4f = {norm_key(a or '') for a in _tabs4f}
                _ank4f = norm_key(_a4f or '')
                _itnk4f = norm_key(_it4f)
                if (_mnk4f & {'swordsdance', 'dragondance', 'bulkup', 'coil', 'bellydrum', 'honeclaws', 'shiftgear', 'victorydance', 'tidyup', 'howl'}) and _np4f == 0 and _ns4f > 0:
                    errors.append(f"[Law 15b Backwards Setup] tr_{_t4f['id']} {_p4f['species']} has Physical setup with 0 Physical attacks: {sorted(_m4f)}")
                if (_mnk4f & {'nastyplot', 'calmmind', 'quiverdance', 'tailglow', 'geomancy', 'takeheart'}) and _ns4f == 0 and _np4f > 0:
                    errors.append(f"[Law 15b Backwards Setup] tr_{_t4f['id']} {_p4f['species']} has Special setup with 0 Special attacks: {sorted(_m4f)}")
                if _ank4f == 'sheerforce' and not _itnk4f.endswith('ite') and not any(
                    n021.files[lut.move_id(m)][1] in (4, 6, 7) and n021.files[lut.move_id(m)][2] in (1, 2)
                    for m in _m4f if 0 < lut.move_id(m) < len(n021.files)
                ):
                    errors.append(f"[Law 15b Dead Sheer Force] tr_{_t4f['id']} {_p4f['species']} has Sheer Force with 0 secondary-effect attacks")
                if _ank4f in ('poisonheal', 'toxicboost') and _itnk4f != 'toxicorb':
                    errors.append(f"[Law 15b Dead {_a4f}] tr_{_t4f['id']} {_p4f['species']} has {_a4f} without Toxic Orb")
                if _ank4f == 'quickfeet' and _itnk4f not in ('toxicorb', 'flameorb'):
                    errors.append(f"[Law 15b Dead Quick Feet] tr_{_t4f['id']} {_p4f['species']} has Quick Feet without Toxic/Flame Orb")
                if _ank4f == 'baddreams' and not (_tmnk4f & {'hypnosis', 'spore', 'sleeppowder', 'yawn', 'darkvoid', 'lovelykiss', 'sing', 'grasswhistle', 'relicsong'}):
                    errors.append(f"[Law 15b Dead Bad Dreams] tr_{_t4f['id']} {_p4f['species']} has Bad Dreams with 0 team sleep moves")
                if _ank4f == 'surgesurfer' and 'electricterrain' not in _tmnk4f and 'electricsurge' not in _tabnk4f and 'hadronengine' not in _tabnk4f:
                    errors.append(f"[Law 15b Dead Surge Surfer] tr_{_t4f['id']} {_p4f['species']} has Surge Surfer without Electric Terrain")
                if _ank4f == 'liquidvoice' and not (_mnk4f & {'hypervoice', 'boomburst', 'uproar', 'round', 'echoedvoice', 'disarmingvoice', 'alluringvoice', 'snarl', 'overdrive', 'clangingscales', 'sparklingaria', 'relicsong', 'bugbuzz', 'chatter', 'torchsong', 'psychicnoise'}):
                    errors.append(f"[Law 15b Dead Liquid Voice] tr_{_t4f['id']} {_p4f['species']} has Liquid Voice with 0 sound moves")
                if _ank4f in ('friendguard', 'telepathy') and _t4f.get('battle_format', 'Single') == 'Single':
                    errors.append(f"[Law 15b Dead Singles {_a4f}] tr_{_t4f['id']} {_p4f['species']} has Doubles-only {_a4f} in Single battle")
                if _ank4f == 'contrary' and not (_mnk4f & {'leafstorm', 'superpower', 'overheat', 'dracometeor', 'closecombat', 'hammerarm', 'vcreate', 'fleurcannon', 'psychoboost', 'makeitrain', 'spinout', 'headlongrush', 'armorcannon', 'scaleshot', 'dragonascent', 'clangingscales', 'hyperspacefury'}):
                    errors.append(f"[Law 15b Dead Contrary] tr_{_t4f['id']} {_p4f['species']} has Contrary with 0 self-stat-drop moves")
                if _ank4f in ('pixilate', 'aerilate', 'refrigerate', 'galvanize', 'dragonize') and _itnk4f in ('silkscarf', 'normalgem'):
                    errors.append(f"[Law 15b Dead -ate Item] tr_{_t4f['id']} {_p4f['species']} pairs {_a4f} with {_it4f} (Normal moves convert types)")
                if _itnk4f == 'muscleband' and _np4f == 0:
                    errors.append(f"[Law 15b Dead Muscle Band] tr_{_t4f['id']} {_p4f['species']} holds Muscle Band with 0 Physical moves")
                if _itnk4f == 'wiseglasses' and _ns4f == 0:
                    errors.append(f"[Law 15b Dead Wise Glasses] tr_{_t4f['id']} {_p4f['species']} holds Wise Glasses with 0 Special moves")
                _it_iss_4f = item_issue(_itnk4f, _mnk4f)
                if _it_iss_4f:
                    errors.append(f"[Law 15b Dead Item] tr_{_t4f['id']} {_p4f['species']} {_it4f}: {_it_iss_4f}")
                if _ank4f == 'mistysurge' and (_mnk4f & {'thunderwave', 'willowisp', 'toxic', 'glare', 'yawn', 'spore', 'hypnosis', 'sleeppowder', 'stunspore', 'poisonpowder', 'lovelykiss', 'sing', 'darkvoid', 'rest'}):
                    errors.append(f"[Law 15b Self-Anti-Synergy] tr_{_t4f['id']} {_p4f['species']} pairs Misty Surge with status move(s)")
                if _ank4f in ('electricsurge', 'hadronengine') and (_mnk4f & {'spore', 'hypnosis', 'sleeppowder', 'yawn', 'lovelykiss', 'sing', 'darkvoid', 'rest'}):
                    errors.append(f"[Law 15b Self-Anti-Synergy] tr_{_t4f['id']} {_p4f['species']} pairs {_a4f} with sleep move(s)")


def check_facilities(lut, rom, n016_sim, n018_sim, n021, tm_bit_map, errors, stats):
    # Law 14 (Battle Facilities): Simulate & verify Battle Subway + PWT RNG-cheese sanitization across all 6 NARCs
    from tools.unwritten.base_lib import BATTLE_FACILITY_NARCS, facility_ability_item_issue, facility_progress, sanitize_battle_facility_narc
    _fac_banned_iids = {lut.item_id(x) for x in BANNED_ITEMS}
    _fac_banned_mids = {lut.move_id(x) for x in BANNED_MOVES}
    _fac_choice_iids = {lut.item_id('Choice Band'), lut.item_id('Choice Scarf'), lut.item_id('Choice Specs')}
    _fac_av_iid = lut.item_id('Assault Vest')
    _fac_bs_iid = lut.item_id('Black Sludge')
    _fac_trick_mids = {lut.move_id('Trick'), lut.move_id('Switcheroo')}
    _fac_i_tot = _fac_m_tot = _fac_sets_tot = 0
    for _fp in BATTLE_FACILITY_NARCS:
        _nf = ndspy.narc.NARC(rom.files[rom.filenames.idOf(_fp)])
        _fi, _fm = sanitize_battle_facility_narc(_nf, lut, n016_sim, n018_sim, n021, tm_bit_by_move=tm_bit_map)
        _fac_i_tot += _fi
        _fac_m_tot += _fm
        for _sidx, _fraw in enumerate(_nf.files):
            if len(_fraw) != 16:
                continue
            _fac_sets_tot += 1
            _fsp, _fm1, _fm2, _fm3, _fm4, _fev, _fnat, _fit, _ffm = struct.unpack('<HHHHHBBHH', _fraw)
            if _fit in _fac_banned_iids:
                errors.append(f"[Law 14 Facility Item] {_fp}[{_sidx}] still holds banned item {_fit}")
            if _fit == _fac_bs_iid and 0 < _fsp < len(n016_sim.files):
                _pr_bs = read_personal(bytes(n016_sim.files[personal_index_for(n016_sim, _fsp, _ffm)]))
                if _pr_bs['type1'] != 3 and _pr_bs['type2'] != 3:
                    errors.append(f"[Law 14 Facility Black Sludge] {_fp}[{_sidx}] non-Poison {_fsp} holds self-damaging Black Sludge")
            for _fmv in (_fm1, _fm2, _fm3, _fm4):
                if _fmv in _fac_banned_mids:
                    errors.append(f"[Law 14 Facility Move] {_fp}[{_sidx}] still knows banned move {_fmv}")
            _non0 = [m for m in (_fm1, _fm2, _fm3, _fm4) if m > 0]
            if _fsp and not facility_progress(_non0, lut, n021):
                errors.append(f"[Law 14 Facility Progress] {_fp}[{_sidx}] has no damage or indirect win condition")
            move_keys = {norm_key(lut.move_names[m]) for m in _non0}
            conflict = facility_ability_item_issue(n016_sim, lut, _fsp, _ffm, _fit, move_keys)
            if conflict:
                errors.append(f"[Law 15b Facility Ability/Item] {_fp}[{_sidx}] {conflict}")
            issue = item_issue(norm_key(lut.item_names[_fit]), move_keys)
            if issue:
                errors.append(f"[Law 14 Facility Item] {_fp}[{_sidx}] {issue}")
            if len(_non0) != len(set(_non0)):
                errors.append(f"[Law 14 Facility DupMove] {_fp}[{_sidx}] has duplicate moves {_non0}")
            _fac_choice_bad_nks = {
                'firstimpression', 'fakeout', 'hyperbeam', 'gigaimpact', 'rockwrecker',
                'blastburn', 'hydrocannon', 'frenzyplant', 'roaroftime',
                'prismaticlaser', 'eternabeam', 'meteorassault',
            }
            if (_fit in _fac_choice_iids and not any(m in _fac_trick_mids for m in _non0)) or _fit == _fac_av_iid:
                for _fmv in _non0:
                    if _fmv < len(n021.files) and (
                        n021.files[_fmv][2] == 0
                        or (_fit in _fac_choice_iids and not any(m in _fac_trick_mids for m in _non0) and norm_key(lut.move_names[_fmv]) in _fac_choice_bad_nks)
                    ):
                        errors.append(f"[Law 14 Facility Choice/AV] {_fp}[{_sidx}] holds item {_fit} with incompatible move {_fmv}")
            if _fit in (lut.item_id('Choice Band'), lut.item_id('Choice Specs')) and _non0 and not any(m in _fac_trick_mids for m in _non0):
                _fcats = [n021.files[m][2] for m in _non0 if m < len(n021.files)]
                if _fit == lut.item_id('Choice Band') and 1 not in _fcats:
                    errors.append(f"[Law 14 Facility Choice Cat] {_fp}[{_sidx}] holds Choice Band with 0 Physical moves")
                elif _fit == lut.item_id('Choice Specs') and 2 not in _fcats:
                    errors.append(f"[Law 14 Facility Choice Cat] {_fp}[{_sidx}] holds Choice Specs with 0 Special moves")
            if _fit in (lut.item_id('Muscle Band'), lut.item_id('Wise Glasses')) and _non0:
                _fcats_bw = [n021.files[m][2] for m in _non0 if m < len(n021.files) and n021.files[m][3] > 0]
                if _fit == lut.item_id('Muscle Band') and 1 not in _fcats_bw:
                    errors.append(f"[Law 14 Facility Item Cat] {_fp}[{_sidx}] holds Muscle Band with 0 Physical moves")
                elif _fit == lut.item_id('Wise Glasses') and 2 not in _fcats_bw:
                    errors.append(f"[Law 14 Facility Item Cat] {_fp}[{_sidx}] holds Wise Glasses with 0 Special moves")
            if 'rest' in move_keys and 0 < _fsp < len(n016_sim.files):
                _pr_frs = read_personal(bytes(n016_sim.files[personal_index_for(n016_sim, _fsp, _ffm)]))
                _ab_frs = {norm_key(lut.ability_names[a]) for a in (_pr_frs['ability1'], _pr_frs['ability2']) if a}
                if _ab_frs & {'insomnia', 'vitalspirit', 'purifyingsalt', 'sweetveil', 'comatose'}:
                    errors.append(f"[Law 14 Facility Rest] {_fp}[{_sidx}] pairs Rest with status/sleep immunity {_ab_frs}")
            # Backwards/orphan setup & nature/EV coherence gates across all 6 Battle Facility NARCs
            _f_np = sum(1 for m in _non0 if m < len(n021.files) and n021.files[m][2] == 1 and n021.files[m][3] > 0)
            _f_ns = sum(1 for m in _non0 if m < len(n021.files) and n021.files[m][2] == 2 and n021.files[m][3] > 0)
            if (move_keys & {'swordsdance', 'dragondance', 'bulkup', 'coil', 'bellydrum', 'honeclaws', 'shiftgear', 'victorydance', 'howl', 'tidyup'}) and _f_np == 0:
                errors.append(f"[Law 14 Facility Setup] {_fp}[{_sidx}] has Physical setup with 0 Physical attacks")
            if (move_keys & {'nastyplot', 'calmmind', 'quiverdance', 'tailglow', 'geomancy'}) and _f_ns == 0:
                errors.append(f"[Law 14 Facility Setup] {_fp}[{_sidx}] has Special setup with 0 Special attacks")
            _f_ne_cats = {
                n021.files[m][2] for m in _non0
                if m < len(n021.files) and n021.files[m][2] in (1, 2) and n021.files[m][3] > 0
                and norm_key(lut.move_names[m]) not in {'bodypress', 'foulplay', 'knockoff', 'uturn', 'flipturn', 'voltswitch', 'rapidspin', 'fakeout', 'icywind', 'bulldoze', 'nightshade', 'seismictoss'}
            }
            if _f_ne_cats == {1} and (_fnat in (5, 10, 15, 16, 17, 19, 20) or (_fev & 0x10)):
                errors.append(f"[Law 14 Facility Nature/EV] {_fp}[{_sidx}] pure-Physical set has -Atk/+SpA nature {_fnat} or SpA EVs {_fev:#x}")
            elif _f_ne_cats == {2} and (_fnat in (1, 2, 3, 4, 8, 13, 23) or (_fev & 0x02)):
                errors.append(f"[Law 14 Facility Nature/EV] {_fp}[{_sidx}] pure-Special set has -SpA/+Atk nature {_fnat} or Atk EVs {_fev:#x}")
            if ('trickroom' in move_keys or 'gyroball' in move_keys) and 0 < _fsp < len(n016_sim.files):
                _f_pr = read_personal(bytes(n016_sim.files[personal_index_for(n016_sim, _fsp, _ffm)]))
                if _f_pr['spe'] <= 90 and (_fnat in (10, 11, 13, 14) or (_fev & 0x08)):
                    errors.append(f"[Law 14 Facility TR/Gyro] {_fp}[{_sidx}] Trick Room/Gyro Ball set has +Spe nature {_fnat} or Spe EVs {_fev:#x}")
    stats['battle_facilities_sanitized'] = (
        f'{len(BATTLE_FACILITY_NARCS)} NARCs / {_fac_sets_tot:,} sets '
        f'({_fac_i_tot} item + {_fac_m_tot} move substitutions, 0 leaks)'
    )
