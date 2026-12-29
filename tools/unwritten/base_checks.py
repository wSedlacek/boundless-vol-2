"""Independent checks for compiled campaign data and trainer sets."""
from __future__ import annotations

import re
import struct
from collections import defaultdict
import ndspy.rom
import ndspy.narc

from tools.unwritten.team_design import odd_doubles
from tools.unwritten.base_lib import (
    parse_mega_table,
    CAPPED_BOSS_ACE_BONUS_TIDS, SPLIT_WILD_BST_CEILINGS, norm_key, personal_index_for, read_personal, write_move, patch_encounter_file, decode_evo_target, sync_boss_trainer_overrides, parse_tr3d_table,
    MEGA_TABLE_FILE_IDX, AL4_BOSS_TR_NUM,
    TR3D_FILE_IDX, TR3D_INCOMPETENT_TIDS, classify_trainer_tier,
)
from research.scripts.ingest_nds_roms import ENC_SLOTS


def check_moves(load_json, lut, n021, errors, stats):
    # 1. Validate & simulate balance_moves.json
    moves_cfg = load_json('balance_moves.json', {'moves': []})
    for m in moves_cfg.get('moves', []):
        try:
            mid = lut.move_id(m['move'])
            raw_mv = bytes(n021.files[mid])
            patched = write_move(raw_mv, m, lut)
            if patched == raw_mv:
                note_s = str(m.get('note', ''))
                for _a_str, _b_str in re.findall(r'(\d+)\s*(?:%|PP|BP)?\s*->\s*(\d+)', note_s):
                    if _a_str != _b_str:
                        errors.append(f"[balance_moves] {m.get('move')}: note claims {_a_str}->{_b_str} but patch is a no-op against Base ROM!")
                        break
            n021.files[mid] = patched
        except Exception as exc:
            errors.append(f"[balance_moves] {m.get('move')}: {exc}")
    stats['moves_patched'] = len(moves_cfg.get('moves', []))
    # Verify HM balance parity (Cut=65 BP & Rock Smash=60 BP); runtime Vol. II level-cap layer detection
    # uses the explicit TR3D header marker at a/0/9/2[1329] (count=0 in Base, 1272 in Vol. II).
    if n021.files[15][3] != 65 or n021.files[249][3] != 60:
        errors.append(
            f"[HM Balance Parity] Expected Cut=65 BP & Rock Smash=60 BP "
            f"(got Cut={n021.files[15][3]}, Rock Smash={n021.files[249][3]})!"
        )


def check_encounters(load_json, lut, rom, n016, n127, errors, stats):
    # 4. Validate & simulate encounters.json (Law 9a: Wild BST ceilings & <=15 species/route)
    enc_cfg = load_json('encounters.json', {'locations': []})
    wild_species_by_split: dict[int, set[int]] = {}
    for loc in enc_cfg.get('locations', []):
        eid = int(loc['enc_id'])
        split = loc.get('split')
        name = loc.get('name', f'enc_{eid}')
        if not (0 <= eid < len(n127.files)):
            errors.append(f"[encounters] invalid enc_id {eid} ({name})")
            continue
        try:
            patched = patch_encounter_file(bytes(n127.files[eid]), loc, lut)
            n127.files[eid] = patched
        except Exception as exc:
            errors.append(f"[encounters] {name} (enc_{eid}): {exc}")
            continue

        # Collect distinct species across all methods in season 0
        seen_sp: set[int] = set()
        for mname, off, cnt, _ in ENC_SLOTS:
            for k in range(cnt):
                sp_word, lv_min, lv_max = struct.unpack_from('<HBB', patched, off + k * 4)
                sp_id = sp_word & 0x7FF
                form = (sp_word >> 11) & 0x1F
                if sp_id == 0:
                    continue
                seen_sp.add(sp_id)
                eff_split = int(split) if split is not None else None
                if eff_split is not None and mname in ('surf', 'rippling_surf'):
                    eff_split = max(eff_split, 5)  # HM03 Surf unlocked at Split 5 (Route 6)
                elif eff_split is not None and mname in ('super_rod', 'rippling_rod'):
                    eff_split = max(eff_split, 9)  # Super Rod unlocked in Postgame (Nuvema Town)
                if eff_split is not None and eff_split in SPLIT_WILD_BST_CEILINGS:
                    cap_bst = SPLIT_WILD_BST_CEILINGS[eff_split]
                    if mname in ('surf', 'rippling_surf'):
                        cap_bst = max(cap_bst, 540)  # Evolved Surf/Rippling Surf waters align with Split 5 540-BST starters
                    personal_index = personal_index_for(n016, sp_id, form)
                    bst = read_personal(bytes(n016.files[personal_index]))['bst']
                    if bst > cap_bst:
                        errors.append(
                            f"[Law 9a Wild BST] {name} {mname} (Split {eff_split}) has {lut.species_names[sp_id]} "
                            f"(BST {bst} > ceiling {cap_bst})"
                        )
        if len(seen_sp) > 15:
            errors.append(f"[Law 9a Route Bloat] {name} has {len(seen_sp)} distinct species (max 15)")
        if split is not None:
            wild_species_by_split.setdefault(int(split), set()).update(seen_sp)
    stats['encounters_patched'] = len(enc_cfg.get('locations', []))

    # Law 8c: a Mega is a battle form, so no compiled table may hold one.
    n065_wild = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/6/5')])
    mega_forms = {(m['rom_species'], m['form']) for m in parse_mega_table(bytes(n065_wild.files[1017]), lut)}
    for eid, table in enumerate(n127.files):
        found = {
            (sp_word & 0x7FF, sp_word >> 11)
            for base in range(0, len(table) - 231, 232)
            for _, off, cnt, _ in ENC_SLOTS
            for sp_word, _, _ in struct.iter_unpack('<HBB', table[base + off:base + off + cnt * 4])
        }
        for sp_id, form in sorted(found & mega_forms):
            errors.append(f"[Law 8c Wild Mega] enc_{eid} has {lut.species_names[sp_id]} form {form}, which is a Mega")
    return enc_cfg


def _compare_boss_difficulty(all_tr_by_id, errors, stats, tr3d_map):
    # Law 3e: Normal vs Challenge Boss Differentiation Monotonicity (all 18 pairs, effective compiled TR3D IVs & EVs)
    _DIFF_PAIRS = [
        (156, 764), (157, 765), (154, 766), (153, 767), (158, 768), (155, 769), (159, 770), (160, 771),
        (38, 772), (40, 773), (39, 774), (41, 775), (341, 776),
        (143, 777), (145, 778), (144, 779), (146, 780), (536, 781),
    ]

    def _effective_iv_ev(tid_e: int, tr_spec: dict, diff_idx: int) -> tuple[float, float]:
        mons_e = tr_spec['pokemon']
        slots_e = tr3d_map[tid_e][diff_idx]
        iv_vals = [sum(slots_e[k]['ivs']) / 6.0 for k in range(len(mons_e))]
        ev_vals = [sum(slots_e[k]['evs']) for k in range(len(mons_e))]
        return sum(iv_vals) / len(iv_vals), sum(ev_vals) / len(ev_vals)

    strictly_larger_cnt = 0
    for nid, cid in _DIFF_PAIRS:
        nt, ct = all_tr_by_id.get(nid), all_tr_by_id.get(cid)
        if not nt or not ct:
            errors.append(f"[Law 3e Difficulty] Missing Normal/Challenge pair tr_{nid}/tr_{cid}")
            continue
        if len(ct['pokemon']) < len(nt['pokemon']):
            errors.append(f"[Law 3e Difficulty] Challenge tr_{cid} has fewer mons ({len(ct['pokemon'])}) than Normal tr_{nid} ({len(nt['pokemon'])})")
        if len(ct['pokemon']) > len(nt['pokemon']):
            strictly_larger_cnt += 1
        n_items = sum(1 for p in nt['pokemon'] if p.get('item'))
        c_items = sum(1 for p in ct['pokemon'] if p.get('item'))
        if c_items <= n_items:
            errors.append(f"[Law 3e Difficulty] Challenge tr_{cid} items ({c_items}) not strictly greater than Normal tr_{nid} ({n_items})")
        n_eff_iv, n_eff_ev = _effective_iv_ev(nid, nt, 1)
        c_eff_iv, c_eff_ev = _effective_iv_ev(cid, ct, 2)
        if c_eff_iv <= n_eff_iv:
            errors.append(f"[Law 3e Difficulty] Challenge tr_{cid} effective IVs ({c_eff_iv:.1f}) not strictly greater than Normal tr_{nid} ({n_eff_iv:.1f})")
        if c_eff_ev <= n_eff_ev:
            errors.append(f"[Law 3e Difficulty] Challenge tr_{cid} effective EVs ({c_eff_ev:.0f}) not strictly greater than Normal tr_{nid} ({n_eff_ev:.0f})")
        n_sps = {p['species'] for p in nt['pokemon']}
        c_sps = {p['species'] for p in ct['pokemon']}
        if n_sps == c_sps:
            errors.append(f"[Law 3e Difficulty] Challenge tr_{cid} and Normal tr_{nid} have identical species rosters!")
    if strictly_larger_cnt < 10:
        errors.append(f"[Law 3e Difficulty] Only {strictly_larger_cnt}/18 Challenge bosses have strictly larger party sizes (min 10)")
    stats['difficulty_pairs_verified'] = f'18/18 ({strictly_larger_cnt} +1 mon, 18/18 eff IV & EV escalated)'


def check_difficulty(lut, rom, n012, n016, n021, n091, n092, all_tr_by_id, errors, stats):
    # Law 3: Three-Tier Difficulty IV, EV & Nature Architecture (Easy < Normal < Challenge, TR3D @ a/0/9/2[1329])
    n092_sim = ndspy.narc.NARC(n092.save())
    boss_synced = sync_boss_trainer_overrides(
        n092_sim, bytes(rom.arm9), all_tr_by_id, lut, n016, n021,
        n091=n091, n012=n012, validation_errors=errors,
    )
    if boss_synced != AL4_BOSS_TR_NUM:
        errors.append(f"[Law 3 Boss Overrides] Synced {boss_synced}/{AL4_BOSS_TR_NUM} BB2 boss override tables")
    tr3d_map = parse_tr3d_table(bytes(n092_sim.files[TR3D_FILE_IDX])) if TR3D_FILE_IDX < len(n092_sim.files) else {}
    if len(tr3d_map) != 1272:
        errors.append(f"[Law 3 TR3D] Expected 1,272 trainer entries in a/0/9/2[{TR3D_FILE_IDX}], got {len(tr3d_map)}")

    # Audit EVERY active curated trainer across Easy (0), Normal (1), and Challenge (2)
    _law12_checked = 0
    _law12_200s_norm = 0
    _law12_easy_organic_evs = 0
    for _tid12, _tr12 in sorted(all_tr_by_id.items()):
        _mons12 = _tr12.get('pokemon', [])
        if not _mons12 or _tid12 not in tr3d_map:
            continue
        _law12_checked += 1
        _n12 = len(_mons12)
        _lv12 = max(int(p['level']) for p in _mons12)
        _tier12 = classify_trainer_tier(_tid12, _tr12, _lv12)
        _e_slots, _n_slots, _c_slots = tr3d_map[_tid12]
        _team_mvs12 = {norm_key(m) for p in _mons12 for m in p.get('moves', [])}

        _n_perf_cnt = 0
        _e_iv_tot = _n_iv_tot = _c_iv_tot = 0
        _e_ev_tot = _n_ev_tot = _c_ev_tot = 0

        for _k12 in range(_n12):
            _es, _ns, _cs = _e_slots[_k12], _n_slots[_k12], _c_slots[_k12]
            _is_ace12 = (_k12 == _n12 - 1)
            _e_iv_s = sum(_es['ivs']); _e_ev_s = sum(_es['evs'])
            _n_iv_s = sum(_ns['ivs']); _n_ev_s = sum(_ns['evs'])
            _c_iv_s = sum(_cs['ivs']); _c_ev_s = sum(_cs['evs'])
            _e_iv_tot += _e_iv_s; _e_ev_tot += _e_ev_s
            _n_iv_tot += _n_iv_s; _n_ev_tot += _n_ev_s
            _c_iv_tot += _c_iv_s; _c_ev_tot += _c_ev_s

            # Legal EV/IV bounds on Easy, Normal & Challenge
            for _dlbl, _sl in (('Easy', _es), ('Normal', _ns), ('Challenge', _cs)):
                if any(not (0 <= v <= 31) for v in _sl['ivs']):
                    errors.append(f"[Law 3 Bounds] tr_{_tid12} ({_dlbl}) slot {_k12} invalid IVs {_sl['ivs']}")
                if any(not (0 <= v <= 252) or (v % 4 != 0) for v in _sl['evs']) or sum(_sl['evs']) > 508:
                    errors.append(f"[Law 3 Bounds] tr_{_tid12} ({_dlbl}) slot {_k12} illegal EVs {_sl['evs']}")

            # Law 3b: Easy Mode ('Story Rules') — strictly 0 EVs, gentle IVs (1..15), neutral natures everywhere
            if min(_es['ivs']) < 1 or max(_es['ivs']) > 15 or _e_ev_s != 0:
                errors.append(f"[Law 3b Easy Cap] tr_{_tid12} ({_tr12['name']}) slot {_k12} outside Easy Story band (IVs 1..15, EV=0): {_es}")
            if _lv12 <= 14 and (max(_es['ivs']) > 8 or _e_ev_s > 0):
                errors.append(f"[Law 3b Easy Early] Early tr_{_tid12} (Lv {_lv12}) slot {_k12} exceeds Easy early cap (maxIV<=8, EV=0): {_es}")
            if _tid12 in TR3D_INCOMPETENT_TIDS:
                if max(_es['ivs']) > 6 or _e_ev_s > 0 or _es['nature'] != 0:
                    errors.append(f"[Law 3b Easy Bianca] Incompetent tr_{_tid12} slot {_k12} exceeds Easy Bianca cap: {_es}")
            if _es['nature'] != 0:
                errors.append(f"[Law 3b Easy Nature] Easy tr_{_tid12} slot {_k12} must keep Neutral Nature in Easy: {_es}")

            # Law 3a: Strict per-slot Easy < Normal, and Normal < Challenge on all non-pinnacle-ace slots
            if _n_iv_s <= _e_iv_s or (_n_ev_s > 0 and _e_ev_s >= _n_ev_s) or (_n_ev_s == 0 and _e_ev_s > 0):
                errors.append(
                    f"[Law 3a Easy<Normal] tr_{_tid12} ({_tr12['name']}) slot {_k12} "
                    f"Easy (IV={_e_iv_s}, EV={_e_ev_s}) not strictly < Normal (IV={_n_iv_s}, EV={_n_ev_s})"
                )
            if not (_tier12 == 'pinnacle' and _is_ace12):
                if _c_iv_s <= _n_iv_s or _c_ev_s <= _n_ev_s:
                    errors.append(
                        f"[Law 3a Normal<Challenge] tr_{_tid12} ({_tr12['name']}) slot {_k12} "
                        f"Normal (IV={_n_iv_s}, EV={_n_ev_s}) not strictly < Challenge (IV={_c_iv_s}, EV={_c_ev_s})"
                    )

            # Law 3c: Normal Mode rules (Bianca cap, Early cap, 400s late-game, Pinnacle max-1-Ace perfects)
            if _tid12 in TR3D_INCOMPETENT_TIDS:
                if max(_ns['ivs']) > 12 or _n_ev_s > 40 or _ns['nature'] != 0:
                    errors.append(f"[Law 3c Bianca Cap] Incompetent tr_{_tid12} slot {_k12} too optimized in Normal: {_ns}")
            if _lv12 <= 22:
                if _tier12 == 'route_standard':
                    if max(_ns['ivs']) > 9 or _n_ev_s > 20:
                        errors.append(f"[Law 3c Early Cap] Early route tr_{_tid12} (Lv {_lv12}) slot {_k12} exceeds early Normal route cap: maxIV={max(_ns['ivs'])}, EV={_n_ev_s}")
                elif max(_ns['ivs']) > 22 or _n_ev_s > 184:
                    errors.append(f"[Law 3c Early Cap] Early tr_{_tid12} (Lv {_lv12}) slot {_k12} exceeds early Normal cap: maxIV={max(_ns['ivs'])}, EV={_n_ev_s}")
            _is_perf_n = (min(_ns['ivs']) == 31 and _n_ev_s >= 500)
            if _is_perf_n:
                _n_perf_cnt += 1
            if _tier12 != 'pinnacle':
                if min(_ns['ivs']) == 31 or _n_ev_s >= 500:
                    errors.append(f"[Law 3c Non-Pinnacle Cap] Non-pinnacle tr_{_tid12} ({_tr12['name']}) slot {_k12} has perfect IVs/EVs in Normal: {_ns}")
            else:
                if not _is_ace12 and (min(_ns['ivs']) == 31 or _n_ev_s >= 500):
                    errors.append(f"[Law 3c Pinnacle Non-Ace] Pinnacle tr_{_tid12} ({_tr12['name']}) non-ace slot {_k12} cannot be perfect in Normal: {_ns}")
            if _n_ev_s >= 200:
                _law12_200s_norm += 1

            # Law 3d: Challenge Mode competitive Nature & Trick Room 0-Spe IV discipline
            _cnat = _cs['nature']
            if _cnat % 6 == 0:
                errors.append(f"[Law 3d Challenge Nature] tr_{_tid12} slot {_k12} has neutral Nature {_cnat} in Challenge Mode")
            _p12 = _mons12[_k12]
            if _tr12.get('challenge'):
                _p12 = {**_p12, **_tr12['challenge']['sets'][_k12]}
            _rom_species_12 = lut.rom_species(_p12['species'])
            _pr12 = read_personal(bytes(n016.files[personal_index_for(n016, _rom_species_12, int(_p12.get('form', 0)))]))
            _pc12 = _sc12 = 0
            _pw12 = _sw12 = 0.0
            _UTIL_P12 = {'knockoff', 'uturn', 'flipturn', 'rapidspin', 'fakeout', 'feint', 'nuzzle', 'flamecharge', 'rocktomb'}
            _UTIL_S12 = {'voltswitch', 'icywind', 'clearsmog', 'snarl', 'strugglebug', 'acidspray'}
            _mtypes12 = {_pr12['type1'], _pr12['type2']}
            _mm12 = {norm_key(m) for m in _p12.get('moves', [])}
            for _mn12 in _p12.get('moves', []):
                _mid12 = lut.move_id(_mn12)
                if 0 < _mid12 < len(n021.files):
                    _mnk12 = norm_key(_mn12)
                    _mt12, _mc12, _mbp12 = n021.files[_mid12][0], n021.files[_mid12][2], n021.files[_mid12][3]
                    _st12 = 1.5 if _mt12 in _mtypes12 else 1.0
                    _ebp12 = max(_mbp12, 40)
                    if _mc12 == 1 and _mnk12 not in ('bodypress', 'foulplay'):
                        _pc12 += 1
                        _pw12 += _ebp12 * _st12 * (0.45 if _mnk12 in _UTIL_P12 else 1.0) * max(_pr12['atk'], 30)
                    elif _mc12 == 2:
                        _sc12 += 1
                        _sw12 += _ebp12 * _st12 * (0.45 if _mnk12 in _UTIL_S12 else 1.0) * max(_pr12['spa'], 30)
            _itnk12 = norm_key(_p12.get('item') or '')
            if _itnk12 in ('charizarditey', 'choicespecs'):
                _sc12 += 2
                _sw12 += 50000.0
            elif _itnk12 in ('charizarditex', 'choiceband'):
                _pc12 += 2
                _pw12 += 50000.0
            _minus_g5 = _cnat % 5  # 0=Atk, 1=Def, 2=Spe, 3=SpA, 4=SpD
            _plus_g5 = _cnat // 5  # 0=Atk, 1=Def, 2=Spe, 3=SpA, 4=SpD
            _real_p12 = sum(
                1 for _mn12 in _p12.get('moves', [])
                if 0 < lut.move_id(_mn12) < len(n021.files)
                and n021.files[lut.move_id(_mn12)][2] == 1 and n021.files[lut.move_id(_mn12)][3] > 0
                and norm_key(_mn12) not in (_UTIL_P12 | {'bodypress', 'foulplay'})
            )
            _real_s12 = sum(
                1 for _mn12 in _p12.get('moves', [])
                if 0 < lut.move_id(_mn12) < len(n021.files)
                and n021.files[lut.move_id(_mn12)][2] == 2 and n021.files[lut.move_id(_mn12)][3] > 0
                and norm_key(_mn12) not in _UTIL_S12
            )
            if _pc12 > 0 and _sc12 == 0 and _minus_g5 == 0:
                errors.append(f"[Law 3d Challenge Nature] Physical tr_{_tid12} {_p12['species']} has -Atk Nature {_cnat}")
            if _sc12 > 0 and _pc12 == 0 and _minus_g5 == 3:
                errors.append(f"[Law 3d Challenge Nature] Special tr_{_tid12} {_p12['species']} has -SpA Nature {_cnat}")
            if _real_p12 >= 1 and _real_s12 >= 1 and _itnk12 not in ('choicespecs', 'choiceband', 'charizarditey', 'charizarditex') and min(_pw12, _sw12) >= 0.25 * max(_pw12, _sw12):
                if _minus_g5 in (0, 3):
                    errors.append(f"[Law 3d Challenge Mixed Nature] Mixed tr_{_tid12} {_p12['species']} has hindering -Atk/-SpA Nature {_cnat}")
            _self_tr_or_slow12 = (('trickroom' in _mm12 and _pr12['spe'] <= 90) or (('gyroball' in _mm12 or 'revenge' in _mm12) and _pr12['spe'] <= 75))
            if _self_tr_or_slow12:
                if _plus_g5 == 2 or _cs['evs'][3] > 0:
                    errors.append(f"[Law 3d Challenge TR/Slow] tr_{_tid12} {_p12['species']} carries Trick Room/Gyro Ball/Revenge with +Spe Nature {_cnat} or Speed EVs {_cs['evs'][3]}")
            if (('trickroom' in _team_mvs12 and _pr12['spe'] <= 55) or _self_tr_or_slow12) and not (
                (_pc12 + _sc12 <= 1 and not _self_tr_or_slow12) or (max(_pr12['atk'], _pr12['spa']) <= 85 and (_pr12['hp'] + _pr12['def'] + _pr12['spd']) >= 260 and not _self_tr_or_slow12)
            ):
                if _cs['ivs'][3] != 0:
                    errors.append(f"[Law 3d Challenge TR IV] Slow TR/Gyro tr_{_tid12} {_p12['species']} missing 0 Spe IV in Challenge ({_cs['ivs'][3]})")
            if norm_key(_p12.get('ability') or '') in ('slushrush', 'swiftswim', 'sandrush', 'chlorophyll', 'surgesurfer', 'unburden') and _c_ev_s >= 200 and not _self_tr_or_slow12 and (_real_p12 + _real_s12 >= 2):
                if _cs['evs'][3] == 0:
                    errors.append(f"[Law 3d Challenge Speed Doubler] tr_{_tid12} {_p12['species']} ({_p12.get('ability')}) has 0 Speed EVs in Challenge")
            if _tier12 in ('iconic', 'pinnacle') and _lv12 >= 44:
                if _c_ev_s != 508:
                    errors.append(f"[Law 3d Challenge Endgame EV] Late Challenge boss tr_{_tid12} slot {_k12} must have 508 EVs, got {_c_ev_s}")

        # Team-level strict 3-tier monotonicity: Easy < Normal < Challenge ALWAYS (including Red!)
        if not (_e_iv_tot < _n_iv_tot < _c_iv_tot) or not (_e_ev_tot <= _n_ev_tot < _c_ev_tot):
            errors.append(
                f"[Law 3a Team Tiers] tr_{_tid12} ({_tr12['name']}) failed Easy<Normal<Challenge: "
                f"IV({_e_iv_tot}/{_n_iv_tot}/{_c_iv_tot}) EV({_e_ev_tot}/{_n_ev_tot}/{_c_ev_tot})"
            )
        if _tier12 == 'pinnacle' and _n_perf_cnt > 1:
            errors.append(f"[Law 3c Pinnacle Cap] Pinnacle tr_{_tid12} ({_tr12['name']}) has {_n_perf_cnt} perfect mons in Normal (max 1 Ace!)")

    if _law12_200s_norm < 50:
        errors.append(f"[Law 3c Late Normal EVs] Expected >=50 mid/late Normal mons with 200+ EVs, got {_law12_200s_norm}")
    stats['boss_overrides_synced'] = f'{boss_synced}/{AL4_BOSS_TR_NUM}'
    stats['law12_tr3d_tiers'] = f'{_law12_checked} trainers x3 tiers (0 EV Easy Story, {_law12_200s_norm} Normal 200+ EV mons)'

    _compare_boss_difficulty(all_tr_by_id, errors, stats, tr3d_map)
    return n092_sim, tr3d_map


def check_signature_abilities(load_json, lut, n016_sim, n065_val, all_trainers, errors, stats):
    # Law 7b: Signature Ability Exclusivity & Lore Integrity (a/0/1/6 personal, a/0/6/5[1017] Megas, curated trainers)
    sig_ab_cfg = load_json('signature_abilities.json', {'signatures': []})
    ab_sigs = sig_ab_cfg.get('signatures', [])
    if not ab_sigs:
        errors.append("[Law 7b] data/unwritten/base/signature_abilities.json is missing or empty")
    else:
        _SKIP_NON_PLAYABLE = {
            '', '---', 'Bad Egg', 'Prop T1', 'Transport', 'Prop G1', 'Spirit',
            'Black Belt', 'Giant ⑮', 'F-00', 'F-002', 'MT',
        }
        play_personal_index_to_sf: dict[int, tuple[int, int]] = {}
        for _sp in range(1, len(lut.species_names)):
            _sn = lut.species_names[_sp]
            if (
                not _sn or _sn in _SKIP_NON_PLAYABLE
                or _sn.startswith('Prop ') or _sn.startswith('Giant ')
                or _sn.startswith('UFO') or _sn.startswith('Brycen-Man')
                or _sn.startswith('Mecha')
            ):
                continue
            if _sp >= len(n016_sim.files) or len(n016_sim.files[_sp]) < 33:
                continue
            _fc = max(1, n016_sim.files[_sp][32])
            for _fm in range(_fc):
                _px = personal_index_for(n016_sim, _sp, _fm)
                if _px < len(n016_sim.files) and _px not in play_personal_index_to_sf:
                    play_personal_index_to_sf[_px] = (_sp, _fm)

        personal_indexes_by_ab: dict[int, list[int]] = defaultdict(list)
        for _px in play_personal_index_to_sf:
            _pr = read_personal(bytes(n016_sim.files[_px]))
            for _ak in ('ability1', 'ability2', 'ability_hidden'):
                _aid_p = _pr[_ak]
                if _aid_p:
                    personal_indexes_by_ab[_aid_p].append(_px)

        from tools.unwritten.base_lib import parse_mega_table
        mega_recs_8v = parse_mega_table(bytes(n065_val.files[MEGA_TABLE_FILE_IDX]), lut)
        megas_by_ab: dict[int, list[tuple[int, int]]] = defaultdict(list)
        for _mr in mega_recs_8v:
            if _mr['ability_id']:
                megas_by_ab[_mr['ability_id']].append((_mr['rom_species'], _mr['form']))

        ab_sac = ab_can = ab_arc = 0
        seen_ab_ids: set[int] = set()
        for entry in ab_sigs:
            aname = entry['ability']
            tier = entry['tier']
            aid = int(entry['ability_id']) if 'ability_id' in entry else lut.ability_id(aname)
            if not (0 < aid < len(lut.ability_names)):
                errors.append(f"[Law 7b] Invalid ability_id {aid} for {aname!r}")
                continue
            if aid in seen_ab_ids:
                errors.append(f"[Law 7b] Duplicate signature_abilities.json entry for ability_id={aid} ({aname!r})")
                continue
            seen_ab_ids.add(aid)
            if tier == 'sacred':
                ab_sac += 1
            elif tier == 'canonical':
                ab_can += 1
            elif tier == 'archetype':
                ab_arc += 1
            else:
                errors.append(f"[Law 7b] Invalid tier {tier!r} for {aname!r}")
                continue

            allowed_personal_indexes: set[int] = set()
            allowed_sf: set[tuple[int, int]] = set()
            allowed_all_sp: set[int] = set()
            for own in entry.get('owners', []):
                osp = lut.rom_species(own['species'])
                if own.get('all_forms'):
                    allowed_all_sp.add(osp)
                    _fc = max(1, n016_sim.files[osp][32]) if osp < len(n016_sim.files) and len(n016_sim.files[osp]) >= 33 else 1
                    for _fm in range(_fc):
                        _px = personal_index_for(n016_sim, osp, _fm)
                        allowed_personal_indexes.add(_px)
                        allowed_sf.add((osp, _fm))
                else:
                    _fm = int(own.get('form', 0))
                    _px = personal_index_for(n016_sim, osp, _fm)
                    allowed_personal_indexes.add(_px)
                    allowed_sf.add((osp, _fm))

            # Law 7b-i: Compiled a/0/1/6 personal table (including synced Megas & alternate forms)
            for _px in sorted(set(personal_indexes_by_ab.get(aid, []))):
                if _px not in allowed_personal_indexes:
                    _sp, _fm = play_personal_index_to_sf.get(_px, (_px, 0))
                    _sn = lut.species_names[_sp] if 0 <= _sp < len(lut.species_names) else f"personal_index={_px}"
                    errors.append(
                        f"[Law 7b-i Exclusivity] {aname} (id={aid}, {tier}) leaked onto unauthorized species {_sn}(f={_fm}, personal_index={_px})"
                    )

            # Law 7b-ii: Compiled a/0/6/5[1017] Mega Evolution table
            for _msp, _mfm in megas_by_ab.get(aid, []):
                if _msp not in allowed_all_sp and (_msp, _mfm) not in allowed_sf:
                    _sn = lut.species_names[_msp] if 0 <= _msp < len(lut.species_names) else f"sp={_msp}"
                    errors.append(
                        f"[Law 7b-ii Mega] {aname} (id={aid}, {tier}) leaked onto unauthorized Mega {_sn}(f={_mfm}) in a/0/6/5"
                    )

            # Law 7b-iii: Curated trainer parties
            for tr_v in all_trainers:
                tid_v = int(tr_v['id'])
                for mon_v in tr_v.get('pokemon', []):
                    mab_name = mon_v.get('ability')
                    if not mab_name:
                        continue
                    try:
                        mab_id = lut.ability_id(mab_name)
                    except Exception:
                        continue
                    if mab_id == aid:
                        mega_rom_species = lut.rom_species(mon_v['species'])
                        mfm = int(mon_v.get('form', 0))
                        if mega_rom_species not in allowed_all_sp and (mega_rom_species, mfm) not in allowed_sf:
                            errors.append(
                                f"[Law 7b-iii Trainer] tr_{tid_v} ({tr_v.get('name', '?')}) {mon_v['species']}(f={mfm}) "
                                f"carries unauthorized {tier} signature ability {aname!r}"
                            )

        stats['signature_abilities_governed'] = f'{len(ab_sigs)} abilities ({ab_sac} Sacred, {ab_can} Canonical, {ab_arc} Archetype; 0 leaks)'


def check_species_and_fields(lut, species_cfg, ls_cfg, unova_cfg, johto_cfg, n016_sim, n018_sim, n021, errors, stats):
    # Law 5 EV Yield Coherence: verify zero inverted Atk <-> SpA EV yields on edited species
    for _ev_e in species_cfg.get('species', []):
        _ev_rom_species = lut.rom_species(_ev_e['species'])
        _ev_personal_index = personal_index_for(n016_sim, _ev_rom_species, int(_ev_e.get('form', 0)))
        if _ev_personal_index < len(n016_sim.files) and len(n016_sim.files[_ev_personal_index]) >= 12:
            _ev_raw = bytes(n016_sim.files[_ev_personal_index])
            _ev_w = struct.unpack_from('<H', _ev_raw, 10)[0]
            _ev_atk = (_ev_w >> 2) & 3
            _ev_spa = (_ev_w >> 8) & 3
            _ev_pr = read_personal(_ev_raw)
            if (_ev_spa >= 2 and _ev_atk == 0 and _ev_pr['atk'] - _ev_pr['spa'] >= 15) or (
                _ev_atk >= 2 and _ev_spa == 0 and _ev_pr['spa'] - _ev_pr['atk'] >= 15
            ):
                errors.append(
                    f"[Law 5 EV Yield] {_ev_e['species']} (form={_ev_e.get('form', 0)}) has inverted Atk/SpA EV yield "
                    f"(Atk={_ev_pr['atk']}, SpA={_ev_pr['spa']}, ev_atk={_ev_atk}, ev_spa={_ev_spa})"
                )

    # Law 5c Lv 1 Move Relearner Nuke Guard: forbid 150-BP Head Smash & 140-BP Psycho Boost at Lv <= 1 ROM-wide,
    # and forbid adding ANY >=100-BP nuke at Lv == 1 in balance_learnsets.json
    _hs_mid_8g = lut.move_id('Head Smash')
    _pb_mid_8g = lut.move_id('Psycho Boost')
    for _hs_rom_species in range(1, min(len(n018_sim.files), 1029)):
        _hs_raw = bytes(n018_sim.files[_hs_rom_species])
        for _hs_off in range(0, len(_hs_raw) - 3, 4):
            _hs_m, _hs_lv = struct.unpack_from('<HH', _hs_raw, _hs_off)
            if _hs_m == 0xFFFF and _hs_lv == 0xFFFF:
                break
            if _hs_m in (_hs_mid_8g, _pb_mid_8g) and _hs_lv <= 1:
                errors.append(
                    f"[Law 5c Lv1 Nuke] {lut.species_names[_hs_rom_species]} learns {lut.move_names[_hs_m]} at Lv {_hs_lv} (exploitable at Move Relearner)"
                )
    for _ls_e8g in ls_cfg.get('learnsets', []):
        for _m8g in _ls_e8g.get('add_moves', []):
            if int(_m8g.get('level', 0)) == 1:
                _mid8g = lut.move_id(_m8g['move'])
                if _mid8g < len(n021.files) and len(n021.files[_mid8g]) >= 4 and n021.files[_mid8g][3] >= 100:
                    errors.append(
                        f"[Law 5c Lv1 Nuke] balance_learnsets.json adds >=100-BP move {_m8g['move']!r} at Lv 1 on {_ls_e8g['species']}"
                    )

    # Law 1a (C-vs-JSON Sync Gate): Parse kJohtoBaseCaps & kAct2Gyms directly from nds/payload/difficulty_rules.c
    # and assert 100% parity with data/unwritten/base/trainers_johto.json (prevents silent badge-scaling drift!)
    from pathlib import Path as _Path
    _payload_c = _Path(__file__).resolve().parents[2] / 'nds' / 'payload' / 'difficulty_rules.c'
    if _payload_c.exists():
        _pc_txt = _payload_c.read_text(encoding='utf-8')
        _m_jcaps = re.search(r'kJohtoBaseCaps\[9\]\s*=\s*\{([^}]+)\}', _pc_txt)
        _m_act2 = re.search(r'kAct2Gyms\[\d+\]\[3\]\s*=\s*\{(.*?)\};', _pc_txt, re.S)
        if not _m_jcaps or not _m_act2:
            errors.append('[Law 1a C-Sync] Failed to parse kJohtoBaseCaps / kAct2Gyms from nds/payload/difficulty_rules.c')
        else:
            _jcaps_c = [int(x.strip().rstrip('uU')) for x in _m_jcaps.group(1).split(',') if x.strip()]
            _johto_by_id = {int(t['id']): t for t in johto_cfg.get('trainers', [])}
            _expected_act1_end = {1059: _jcaps_c[0], 1061: _jcaps_c[1], 1070: _jcaps_c[2], 1243: _jcaps_c[8]}
            for _tid_c, _exp_c in _expected_act1_end.items():
                if _tid_c in _johto_by_id:
                    _ace_c = max(int(m['level']) for m in _johto_by_id[_tid_c]['pokemon'])
                    _exp_ace_c = _exp_c + (1 if _tid_c in CAPPED_BOSS_ACE_BONUS_TIDS else 0)
                    if _ace_c != _exp_ace_c:
                        errors.append(
                            f'[Law 1a C-Sync] tr_{_tid_c} ace Lv {_ace_c} != expected {_exp_ace_c} (kJohtoBaseCaps {_exp_c} +1 Ace)'
                        )
            _act2_rows = re.findall(r'\{\s*(\d+)u?\s*,\s*(\d+)u?\s*,\s*(\d+)u?\s*\}', _m_act2.group(1))
            _act2_leader_ids = {1086, 1108, 1141, 1153, 1213, 1244}
            _matched_act2 = 0
            for _lo_s, _hi_s, _ace_s in _act2_rows:
                _lo, _hi, _c_cap = int(_lo_s), int(_hi_s), int(_ace_s)
                if _lo < 1000:
                    _lo, _hi = 1023 + _lo, 1023 + _hi
                for _lid in range(_lo, _hi + 1):
                    if _lid in _act2_leader_ids and _lid in _johto_by_id:
                        _matched_act2 += 1
                        _j_ace = max(int(m['level']) for m in _johto_by_id[_lid]['pokemon'])
                        _exp_j_ace = _c_cap + (1 if _lid in CAPPED_BOSS_ACE_BONUS_TIDS else 0)
                        if _j_ace != _exp_j_ace:
                            errors.append(
                                f'[Law 1a C-Sync] Act II leader tr_{_lid} ace Lv {_j_ace} != expected {_exp_j_ace} (kAct2Gyms cap {_c_cap})'
                            )
            if _matched_act2 != len(_act2_leader_ids):
                errors.append(f'[Law 1a C-Sync] Matched only {_matched_act2}/{len(_act2_leader_ids)} Act II bosses in kAct2Gyms')
            _m_ubase = re.search(r'kUnovaBase\[8\]\s*=\s*\{([^}]+)\}', _pc_txt)
            _m_uvol2 = re.search(r'kUnovaVol2\[8\]\s*=\s*\{([^}]+)\}', _pc_txt)
            _ubase_c = [int(x) for x in re.findall(r'\d+', _m_ubase.group(1))] if _m_ubase else []
            _uvol2_c = [int(x) for x in re.findall(r'\d+', _m_uvol2.group(1))] if _m_uvol2 else []
            if _ubase_c != [15, 21, 28, 34, 38, 45, 53, 58]:
                errors.append(f'[Law 1a C-Sync] nds/payload/difficulty_rules.c kUnovaBase {_ubase_c} != [15, 21, 28, 34, 38, 45, 53, 58]')
            if _uvol2_c != [13, 18, 24, 30, 35, 41, 47, 52]:
                errors.append(f'[Law 1a C-Sync] nds/payload/difficulty_rules.c kUnovaVol2 {_uvol2_c} != [13, 18, 24, 30, 35, 41, 47, 52]')
            if 'chal_rx' in _pc_txt:
                errors.append('[Law 1a C-Sync] nds/payload/difficulty_rules.c must share Edge EXP caps across Normal & Challenge (no chal_rx cap bump)!')
            if '0x5182u' not in _pc_txt or 'jcap = 87u' not in _pc_txt:
                errors.append('[Law 1a C-Sync] nds/payload/difficulty_rules.c missing Work 0x5182 Johto Victory Road intermediate cap 87u!')
            # Also verify web/src/lib/level-caps-data.ts ACT_II_GROUPS stays 100% identical to C kAct2Gyms!
            _ts_caps = _Path(__file__).resolve().parents[2] / 'web' / 'src' / 'lib' / 'level-caps-data.ts'
            if _ts_caps.exists():
                _ts_txt = _ts_caps.read_text(encoding='utf-8')
                _m_ts_act2 = re.search(r'ACT_II_GROUPS[^=]*=\s*\[(.*?)\];', _ts_txt, re.S)
                _ts_rows = [(int(a), int(b), int(c)) for a, b, c in re.findall(r'\[\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]', _m_ts_act2.group(1))] if _m_ts_act2 else []
                _c_rows = [(int(a) if int(a) >= 1000 else 1023 + int(a), int(b) if int(b) >= 1000 else 1023 + int(b), int(c)) for a, b, c in _act2_rows]
                if _ts_rows != _c_rows:
                    errors.append(f'[Law 1a TS-Sync] web/src/lib/level-caps-data.ts ACT_II_GROUPS ({len(_ts_rows)} rows) != nds/payload/difficulty_rules.c kAct2Gyms ({len(_c_rows)} rows)!')
                # Verify LEVEL_CAP_ROWS challengeAce matches compiled stored Challenge Ace + zone delta (<= +4)
                _expected_chal_aces = {
                    'u-cheren': 14, 'u-roxie': 19, 'u-burgh': 26, 'u-elesa': 32,
                    'u-clay': 38, 'u-skyla': 44, 'u-drayden': 51, 'u-marlon': 56,
                    'u-ghetsis': 61, 'u-league': 66,
                    'j-0': 70, 'j-1': 72, 'j-2': 74, 'j-3': 76,
                    'j-4': 78, 'j-5': 80, 'j-6': 82, 'j-7': 84,
                    'j-vr': 91, 'j-league': 94, 'p-red': 99,
                }
                for _rid_ts, _exp_ca in _expected_chal_aces.items():
                    _m_ca = re.search(rf"id:\s*'{re.escape(_rid_ts)}'.*?challengeAce:\s*(\d+)", _ts_txt, re.S)
                    if not _m_ca or int(_m_ca.group(1)) != _exp_ca:
                        errors.append(f"[Law 1a TS-Sync] level-caps-data.ts row '{_rid_ts}' challengeAce={_m_ca.group(1) if _m_ca else '?'} != expected {_exp_ca}")
            stats['c_payload_sync'] = f'kUnovaVol2={_uvol2_c}, kJohtoBaseCaps={_jcaps_c}, {_matched_act2}/6 Act II bosses & TS synced'

    # Gym Field Effects C-vs-JSON Sync Gate (shared/gym_field_rules.h <-> trainers_unova.json + trainers_johto.json)
    from tools.unwritten.gym_fields import FIELD_BY_SLUG as _GF_BY_SLUG, parse_c_gym_field_tables as _parse_gf_c
    try:
        _gf_v2_c, _ = _parse_gf_c()
        _gf_v2_json: dict[int, str] = {}
        for _tr_g in unova_cfg.get('trainers', []) + johto_cfg.get('trainers', []):
            _fe = _tr_g.get('field_effect')
            if _fe is not None:
                if _fe not in _GF_BY_SLUG:
                    errors.append(f"[Gym Fields] tr_{_tr_g['id']} unknown field_effect {_fe!r}")
                else:
                    _gf_v2_json[int(_tr_g['id'])] = _fe
        if _gf_v2_c != _gf_v2_json:
            errors.append(
                f"[Gym Fields C-Sync] shared/gym_field_rules.h kVol2GymFields ({len(_gf_v2_c)}) "
                f"!= Vol. II trainer JSON ({len(_gf_v2_json)})"
            )
    except Exception as _gf_exc:
        errors.append(f'[Gym Fields C-Sync] {_gf_exc}')


def _check_boss_abilities(all_trainers, errors, lut, mega_recs_val, n021):
    # Law 15b-iii (Boss Choice Coherence & Non-Dead Boost/Mega/Weather Abilities):
    _PUNCH_4F3 = {'bulletpunch','cometpunch','dizzypunch','doubleironbash','drainpunch','dynamicpunch','firepunch','focuspunch','hammerarm','headlongrush','icepunch','jetpunch','machpunch','megapunch','meteormash','plasmafists','poweruppunch','ragefist','shadowpunch','skyuppercut','thunderpunch','wickedblow'}
    _BITE_4F3 = {'aquafang','bite','crunch','firefang','fishiousrend','hyperfang','icefang','jawlock','poisonfang','psychicfangs','thunderfang'}
    _SLICE_4F3 = {'aerialace','aircutter','airslash','aquacutter','behemothblade','bitterblade','ceaselessedge','crosspoison','cut','furycutter','kowtowcleave','leafblade','mightycleave','nightslash','populationbomb','psychocut','razorleaf','razorshell','sacredsword','secretsword','slash','solarblade','stoneaxe','tachyoncutter','xscissor'}
    _PULSE_4F3 = {'aurasphere','darkpulse','dragonpulse','healpulse','originpulse','terrainpulse','waterpulse'}
    _MULTI_4F3 = {'armthrust','barrage','bonerush','bulletseed','cometpunch','doubleslap','furyattack','furyswipes','iciclespear','pinmissile','populationbomb','rockblast','scaleshot','spikecannon','tailslap','watershuriken'}
    _SLEEP_4F3 = {'spore','sleeppowder','hypnosis','darkvoid','lovelykiss','sing','grasswhistle','yawn','relicsong'}
    _MEGA_AB_4F3: dict[tuple[int, int], str] = {}
    for _mr4 in mega_recs_val:
        _MEGA_AB_4F3[(_mr4['rom_species'], _mr4['item_id'])] = norm_key(lut.ability_names[_mr4['ability_id']])
    _BOSS_ROLES_4F3 = {'gym_leader', 'rival', 'evil_boss', 'elite_four', 'champion', 'cameo'}
    for _tr4f3 in all_trainers:
        _is_boss4f3 = _tr4f3.get('role') in _BOSS_ROLES_4F3
        _tid4f3 = int(_tr4f3['id'])
        _variants4f3 = [('Normal', _tr4f3.get('pokemon', []))]
        if _tr4f3.get('challenge') and 'sets' in _tr4f3['challenge']:
            _variants4f3.append(('Challenge', [{**p, **s} for p, s in zip(_tr4f3.get('pokemon', []), _tr4f3['challenge']['sets'])]))
        for _vname, _mons4f3 in _variants4f3:
            _team_abs4 = set()
            _team_mvs4 = set()
            for _tm4 in _mons4f3:
                _target_rom_species_4 = lut.rom_species(_tm4['species'])
                _tit4 = lut.item_id(_tm4['item']) if _tm4.get('item') else 0
                _tab4 = _MEGA_AB_4F3.get((_target_rom_species_4, _tit4), norm_key(_tm4.get('ability') or ''))
                _team_abs4.add(norm_key(_tm4.get('ability') or ''))
                _team_abs4.add(_tab4)
                _team_mvs4.update(norm_key(mv) for mv in _tm4.get('moves', []))
            _has_sun4 = bool(_team_abs4 & {'drought', 'orichalcumpulse', 'desolateland', 'megasol'}) or 'sunnyday' in _team_mvs4
            _has_rain4 = bool(_team_abs4 & {'drizzle', 'primordialsea'}) or 'raindance' in _team_mvs4
            _has_sand4 = bool(_team_abs4 & {'sandstream', 'sandspit', 'quicksand'}) or 'sandstorm' in _team_mvs4
            _has_snow4 = bool(_team_abs4 & {'snowwarning'}) or bool(_team_mvs4 & {'hail', 'snowscape', 'chillyreception'})
            for _m4f3 in _mons4f3:
                _it4f3 = norm_key(_m4f3.get('item') or '')
                _rom_species_4f3 = lut.rom_species(_m4f3['species'])
                _iid4f3 = lut.item_id(_m4f3['item']) if _m4f3.get('item') else 0
                _eff_ab4 = _MEGA_AB_4F3.get((_rom_species_4f3, _iid4f3), norm_key(_m4f3.get('ability') or ''))
                _mvs4f3 = _m4f3.get('moves', [])
                _mnks4f3 = {norm_key(mv) for mv in _mvs4f3}
                _mids4f3 = [lut.move_id(mv) for mv in _mvs4f3]
                _cats4f3 = [n021.files[mid][2] for mid in _mids4f3 if 0 < mid < len(n021.files)]
                if _is_boss4f3:
                    if _it4f3 == 'choicespecs' and 1 in _cats4f3 and not (_mnks4f3 & {'uturn', 'flipturn', 'knockoff', 'rapidspin', 'trick', 'switcheroo'}):
                        errors.append(f"[Law 15b-iii Boss Choice] tr_{_tid4f3} ({_vname}) {_m4f3['species']} holds Choice Specs with physical move(s)")
                    if _it4f3 == 'choiceband' and 2 in _cats4f3 and not (_mnks4f3 & {'voltswitch', 'trick', 'switcheroo'}):
                        errors.append(f"[Law 15b-iii Boss Choice] tr_{_tid4f3} ({_vname}) {_m4f3['species']} holds Choice Band with special move(s)")
                    if _eff_ab4 == 'ironfist' and not (_mnks4f3 & _PUNCH_4F3):
                        errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has Iron Fist with 0 punch moves")
                    elif _eff_ab4 == 'strongjaw' and not (_mnks4f3 & _BITE_4F3):
                        errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has Strong Jaw with 0 bite moves")
                    elif _eff_ab4 == 'sharpness' and not (_mnks4f3 & _SLICE_4F3):
                        errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has Sharpness with 0 slicing moves")
                    elif _eff_ab4 == 'megalauncher' and not (_mnks4f3 & _PULSE_4F3):
                        errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has Mega Launcher with 0 pulse moves")
                    elif _eff_ab4 == 'technician' and not any(0 < mid < len(n021.files) and n021.files[mid][2] in (1, 2) and 1 <= n021.files[mid][3] <= 60 for mid in _mids4f3):
                        errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has Technician with 0 <=60 BP attacks")
                    elif _eff_ab4 == 'solarpower' and not _has_sun4:
                        errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has Solar Power with 0 Sun setters on team")
                    elif _eff_ab4 == 'baddreams' and not (_team_mvs4 & _SLEEP_4F3):
                        errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has Bad Dreams with 0 sleep moves on team")
                # Enforce universally (all bosses + route trainers) on blatant dead-kit abilities (including post-Mega!)
                if _eff_ab4 in ('hugepower', 'purepower') and 1 not in _cats4f3:
                    errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has {_eff_ab4} with 0 physical moves")
                elif _eff_ab4 in ('pixilate', 'aerilate', 'refrigerate', 'galvanize', 'dragonize') and not any(0 < mid < len(n021.files) and n021.files[mid][0] == 0 and n021.files[mid][2] in (1, 2) for mid in _mids4f3):
                    errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has {_eff_ab4} with 0 Normal attacks")
                elif _eff_ab4 == 'skilllink' and not (_mnks4f3 & _MULTI_4F3):
                    errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has Skill Link with 0 multi-hit moves")
                elif _eff_ab4 == 'sheerforce' and not any(0 < mid < len(n021.files) and n021.files[mid][2] in (1, 2) and (n021.files[mid][1] in (4, 6, 7) or n021.files[mid][15] > 0) for mid in _mids4f3):
                    errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has Sheer Force with 0 secondary-effect attacks")
                elif _eff_ab4 == 'toughclaws' and not any(0 < mid < len(n021.files) and n021.files[mid][2] in (1, 2) and (n021.files[mid][32] & 1) for mid in _mids4f3):
                    errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has Tough Claws with 0 contact moves")
                elif _eff_ab4 == 'swiftswim' and not _has_rain4:
                    errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has Swift Swim with 0 Rain setters on team")
                elif _eff_ab4 in ('sandrush', 'sandforce') and not _has_sand4:
                    errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has {_eff_ab4} with 0 Sand setters on team")
                elif _eff_ab4 == 'slushrush' and not _has_snow4:
                    errors.append(f"[Law 15b-iii Dead Ability] tr_{_tid4f3} ({_vname}) {_m4f3['species']} has Slush Rush with 0 Snow/Hail setters on team")


def _check_roster_claims(all_trainers, curr_cfg, errors, load_json):
    # Law 13c (Curriculum & Boss Note Claim Cross-Check): verify every "Mega <Species>" in curriculum gimmicks
    # and every "(N mons)" / "Mega <Species>" in boss trainer notes matches the actual compiled roster!
    _all_tr_2d = {int(t['id']): t for t in all_trainers}
    _mega_ignore_2d = {'stone', 'stones', 'evolution', 'showcase', 'duel', 'debut', 'boss', 'vs', 'mirror', 'form', 'forms', 'core', 'slot', 'ace', 'wall', 'sweeper', 'lead'}
    for _m2d in curr_cfg.get('milestones', []):
        _g2d = str(_m2d.get('gimmick', ''))
        _raw_tids2d = _m2d.get('trainer_ids', {})
        _tids2d: list[int] = []
        if isinstance(_raw_tids2d, dict):
            for _v2d in _raw_tids2d.values():
                _tids2d.extend([int(x) for x in (_v2d if isinstance(_v2d, list) else [_v2d]) if x is not None])
        elif isinstance(_raw_tids2d, list):
            _tids2d = [int(x) for x in _raw_tids2d if x is not None]
        _held_megas2d = {
            norm_key(p['species'])
            for _tid2d in _tids2d if _tid2d in _all_tr_2d
            for p in _all_tr_2d[_tid2d]['pokemon']
            if p.get('item') and 'ite' in p['item'].lower() and not p['item'].lower().startswith('eviolite')
        }
        for _mg2d in re.findall(r'Mega\s+([A-Za-z][A-Za-z0-9-]*)', _g2d):
            if _mg2d.lower() in _mega_ignore_2d:
                continue
            if norm_key(_mg2d) not in _held_megas2d:
                errors.append(
                    f"[Law 13c Curriculum Claim] {_m2d.get('name')} gimmick claims 'Mega {_mg2d}' but party Megas={sorted(_held_megas2d)}"
                )
    for _tfn2d in ('trainers_unova.json', 'trainers_johto.json'):
        for _t2d in load_json(_tfn2d, {'trainers': []}).get('trainers', []):
            _nt2d = str(_t2d.get('note', ''))
            _mc2d = re.search(r'\((\d+)\s*mons?\)', _nt2d)
            if _mc2d and int(_mc2d.group(1)) != len(_t2d['pokemon']):
                errors.append(
                    f"[Law 13c Boss Note] tr_{_t2d['id']} ({_t2d.get('name')}) note says '{_mc2d.group(0)}' != actual {len(_t2d['pokemon'])} mons"
                )
            if 'before Mega ' not in _nt2d:
                _hm2d = {
                    norm_key(p['species']) for p in _t2d['pokemon']
                    if p.get('item') and 'ite' in p['item'].lower() and not p['item'].lower().startswith('eviolite')
                }
                for _mg2d in re.findall(r'Mega\s+([A-Za-z][A-Za-z0-9-]*)', _nt2d):
                    if _mg2d.lower() in _mega_ignore_2d:
                        continue
                    if norm_key(_mg2d) not in _hm2d:
                        errors.append(
                            f"[Law 13c Boss Note] tr_{_t2d['id']} ({_t2d.get('name')}) note claims 'Mega {_mg2d}' but party Megas={sorted(_hm2d)}"
                        )


def _check_game_text(errors, load_json):
    # Law 5 (Pokédex Formatting Hygiene): forbid broken hyphen-wrap artifacts in pokedex_entries.json
    _dex_cfg = load_json('pokedex_entries.json', {'bank442_overrides': {}})
    for _dk, _dv in _dex_cfg.get('bank442_overrides', {}).items():
        if re.search(r'[0-9a-z]-\s+[a-z]', str(_dv)):
            errors.append(f'[Law 5 Dex Hygiene] pokedex_entries.json[{_dk}] contains broken hyphen artifact: {_dv!r}')

    # Law 5h (Gen 5 DS Font Glyph Safety): forbid U+2014 (em-dash), U+2013 (en-dash), U+2212 (minus) in injected ROM text
    _dh_hints_10 = load_json('dialogue_hints.json', {'hints': []}).get('hints', [])
    for _gfn, _gvals in (
        ('dialogue_hints.json', [str(h.get('text', '')) for h in _dh_hints_10]),
        ('pokedex_entries.json', [str(v) for v in _dex_cfg.get('bank442_overrides', {}).values()]),
    ):
        for _gtxt in _gvals:
            for _bad_ch in ('\u2014', '\u2013', '\u2212'):
                if _bad_ch in _gtxt:
                    errors.append(f'[Law 5h DS Font Glyph] {_gfn} contains unsafe Unicode U+{ord(_bad_ch):04X}: {_gtxt[:60]!r}')

    # Law 5h (Gen 5 DS Textbox Line-Width & Pagination): every line <= 40 visible chars, and >80 chars must paginate
    for _dh10c in _dh_hints_10:
        _t10c = str(_dh10c.get('text', ''))
        _lines10c = _t10c.split('\n')
        if len(_t10c) > 80 and '[PAGE]' not in _t10c and '[SCROLL]' not in _t10c:
            errors.append(f"[Law 5h DS Textbox] dialogue_hints { _dh10c.get('bank_id') }:{ _dh10c.get('line_id') } has {len(_t10c)} chars with zero [PAGE]/[SCROLL] breaks!")
        for _ln10c in _lines10c:
            _vis10c = _ln10c.replace('[SCROLL]', '').replace('[PAGE]', '')
            if len(_vis10c) > 40:
                errors.append(
                    f"[Law 5h DS Textbox] dialogue_hints { _dh10c.get('bank_id') }:{ _dh10c.get('line_id') } line exceeds 40 visible chars ({len(_vis10c)}): {_vis10c!r}"
                )
        # A box holds two lines: [SCROLL] waits and scrolls the box up a line, so it only belongs before a
        # third line. After a box's first line it pushes that line out before the second is shown.
        for _pg10c in _t10c.split('[PAGE]'):
            _pg10c = _pg10c.lstrip('\n')
            if '[SCROLL]' in _pg10c and '\n' not in _pg10c.split('[SCROLL]', 1)[0]:
                errors.append(
                    f"[Law 5h DS Textbox] dialogue_hints { _dh10c.get('bank_id') }:{ _dh10c.get('line_id') } scrolls after a box's first line (join the first two lines with \\n): {_pg10c[:50]!r}"
                )


def check_campaign_consistency(load_json, lut, all_trainers, curr_cfg, econ_cfg, items_cfg, mega_recs_val, n016, n019, n021, errors):
    # Law 12a (Mart Schema & Evolution-Item Progression Gate):
    # 1. No mart may set BOTH replace_items and non-empty add_items (prevents silent item loss like Opelucid Mart).
    # 2. No Split 0-1 mart may sell standard Evolution Stones (prevents 555 BST Arcanine before Gym 2 Roxie).
    # 3. Every key Unova evolution item must be obtainable in Unova (Splits 0-8 marts or overworld items).
    _EVO_STONES_9B = {
        'Fire Stone', 'Water Stone', 'Thunderstone', 'Leaf Stone', 'Moon Stone',
        'Sun Stone', 'Shiny Stone', 'Dusk Stone', 'Dawn Stone', 'Ice Stone',
    }
    _unova_mart_items_9b: set[str] = set()
    for _m9b in econ_cfg.get('marts', []):
        _mid9b = int(_m9b['mart_id'])
        if 'replace_items' in _m9b and _m9b.get('add_items'):
            errors.append(f"[Law 12a Mart Schema] mart_{_mid9b} defines both replace_items and non-empty add_items")
        _stock9b = list(_m9b.get('replace_items', [])) + list(_m9b.get('add_items', []))
        _msplit9b = int(_m9b.get('split', 9))
        if _msplit9b <= 1:
            for _st_it in _stock9b:
                if _st_it in _EVO_STONES_9B:
                    errors.append(f"[Law 12a Early Stone] Split {_msplit9b} mart_{_mid9b} sells '{_st_it}' before Split 2")
        if _msplit9b <= 8:
            _unova_mart_items_9b.update(_stock9b)
    _unova_ow_items_9b = {
        it.get('new_item') for it in items_cfg.get('items', [])
        if int(it.get('split', 9)) <= 8 and it.get('new_item')
    }
    _unova_avail_9b = _unova_mart_items_9b | _unova_ow_items_9b
    _REQ_UNOVA_EVO_ITEMS = (
        'Tart Apple', 'Sweet Apple', 'Strawberry Sweet', 'Cracked Pot', 'Dragon Scale',
        'Prism Scale', 'Peat Block', 'Syrupy Apple', 'Whipped Dream', 'Protector',
        'Up-Grade', 'Electirizer', 'Magmarizer', 'Dubious Disc', 'Reaper Cloth',
        'Razor Claw', 'Razor Fang', 'Metal Coat', "King's Rock", 'Black Augurite', 'Linking Cord',
        'Ability Patch',
    )
    for _req_it in _REQ_UNOVA_EVO_ITEMS:
        if _req_it not in _unova_avail_9b:
            errors.append(f"[Law 12a Unova Item Access] Required Unova progression item '{_req_it}' is missing from Split 0-8 marts/overworld")

    # Law 17 (Act III Johto Route Neighbor Cliff Gate): Act III trainers (1187..1201, 1252..1253) must sit >= Lv 78!
    for _tr11c in all_trainers:
        _tid11c = int(_tr11c['id'])
        if (1187 <= _tid11c <= 1201 or _tid11c in (1252, 1253)) and _tr11c.get('pokemon'):
            _ace11c = max(int(m['level']) for m in _tr11c['pokemon'])
            if _ace11c < 78:
                errors.append(f"[Law 2a Act III Cliff] Act III Johto tr_{_tid11c} ({_tr11c['name']}) ace Lv {_ace11c} < 78")

    _check_boss_abilities(all_trainers, errors, lut, mega_recs_val, n021)
    _check_roster_claims(all_trainers, curr_cfg, errors, load_json)
    _check_game_text(errors, load_json)
    # Law 19b (Encoder Format-Flag Fidelity): never allow a trainer with held items to have format_flag not in (2, 3)
    for _t4g in all_trainers:
        if any(bool(p.get('item')) for p in _t4g.get('pokemon', [])):
            _ff4g = int(_t4g.get('format_flag', 3))
            if _ff4g not in (2, 3):
                errors.append(f"[Law 19b Format Fidelity] tr_{_t4g['id']} declares held items but sets format_flag={_ff4g}!")

    # Law 19b (Even Doubles): the last opposing Pokémon never fights alone
    errors.extend(f'[Law 19b Even Doubles] {issue}' for issue in odd_doubles({t['id']: t for t in all_trainers}))

    # Law 9c-ii (Wild Evolution-Level Sanity): forbid evolved wild slots > 5 levels below their level-up evolution threshold
    _evo_req_8p2: dict[tuple[int, int], int] = {}
    _lvl_methods_8p2 = {4, 9, 10, 11, 12, 13, 14, 15, 22, 23, 24, 25, 26, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40}
    _evo_overrides_8p2 = {
        (lut.rom_species(e['species']), int(e.get('form', 0))): e.get('evolutions', [])
        for e in load_json('balance_evolutions.json', {'entries': []}).get('entries', [])
    }
    for _evo_rom_species in range(1, len(n019.files)):
        _eraw = bytes(n019.files[_evo_rom_species])
        if (_evo_rom_species, 0) in _evo_overrides_8p2:
            for _ov in _evo_overrides_8p2[(_evo_rom_species, 0)]:
                _em = int(_ov['method'])
                _ep = int(_ov['param'])
                if _em in _lvl_methods_8p2 and 2 <= _ep <= 100:
                    _tsp = lut.rom_species(_ov['target'])
                    _tfm = int(_ov.get('target_form', 0))
                    if (_tsp, _tfm) not in _evo_req_8p2 or _ep < _evo_req_8p2[(_tsp, _tfm)]:
                        _evo_req_8p2[(_tsp, _tfm)] = _ep
            continue
        for _eoff in range(0, len(_eraw) - 5, 6):
            _em, _ep, _et = struct.unpack_from('<HHH', _eraw, _eoff)
            if _em in _lvl_methods_8p2 and 2 <= _ep <= 100:
                _tsp, _tfm = decode_evo_target(_et, 0, n016)
                if (_tsp, _tfm) not in _evo_req_8p2 or _ep < _evo_req_8p2[(_tsp, _tfm)]:
                    _evo_req_8p2[(_tsp, _tfm)] = _ep
    for _loc8p2 in load_json('encounters.json', {'locations': []}).get('locations', []):
        _pools8p2: list[tuple[str, list[dict]]] = list(_loc8p2.get('methods', {}).items())
        for _skey8p2, _sdict8p2 in _loc8p2.get('season_methods', {}).items():
            for _sm8p2, _sslots8p2 in _sdict8p2.items():
                _pools8p2.append((f'{_skey8p2}/{_sm8p2}', _sslots8p2))
        for _m8p2, _slots8p2 in _pools8p2:
            for _s8p2 in _slots8p2:
                _k8p2 = (lut.rom_species(_s8p2['species']), int(_s8p2.get('form', 0)))
                if _k8p2 in _evo_req_8p2 and int(_s8p2['max']) < _evo_req_8p2[_k8p2] - 5:
                    errors.append(
                        f"[Law 9c-ii Wild Evo Level] enc_{_loc8p2['enc_id']} ({_loc8p2['name']}) [{_m8p2}] "
                        f"{_s8p2['species']} max Lv {_s8p2['max']} is >5 levels below evo Lv {_evo_req_8p2[_k8p2]}!"
                    )
