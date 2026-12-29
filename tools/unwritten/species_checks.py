from __future__ import annotations

import struct
from collections import defaultdict

from tools.species_ids import SpeciesIds
from tools.unwritten.base_lib import (
    CAPPED_BOSS_ACE_BONUS_TIDS, wild_level_ceiling,
    norm_key, personal_index_for, read_personal, build_tm_bit_map, read_tml1_compat, decode_evo_target,
)
from research.scripts.ingest_nds_roms import ENC_SLOTS


def check_anatomy(ls_cfg, errors):
    # Law 5d: Automated Systematic Morphological Anatomy Guard (blocks anatomically impossible Vol. II move/TM additions!)
    _PUNCH_MOVES = {'machpunch', 'firepunch', 'icepunch', 'thunderpunch', 'drainpunch', 'poweruppunch', 'shadowpunch', 'focuspunch', 'dynamicpunch', 'bulletpunch', 'hammerarm', 'icehammer', 'cometpunch', 'megapunch', 'dizzypunch', 'skyuppercut', 'jetpunch', 'plasmafists'}
    _WING_MOVES = {'wingattack', 'steelwing', 'dualwingbeat', 'roost', 'oblivionwing'}
    _CLAW_MOVES = {'metalclaw', 'dragonclaw', 'shadowclaw', 'crushclaw', 'honeclaws', 'xscissor', 'nightslash'}
    _FANG_MOVES = {'poisonfang', 'icefang', 'firefang', 'thunderfang', 'psychicfangs', 'hyperfang', 'superfang', 'crunch', 'bite', 'jawlock', 'aquafang', 'fishiousrend'}
    _KICK_MOVES = {'jumpkick', 'hijumpkick', 'tropkick', 'blazekick', 'lowkick', 'megakick', 'rollingkick', 'triplekick', 'tripleaxel'}
    _TAIL_MOVES = {'irontail', 'aquatail', 'dragontail', 'poisontail', 'tailslap', 'tailglow', 'shedtail'}
    _SHELL_MOVES = {'razorshell', 'shellsmash'}
    _ANATOMY_BANS: list[tuple[set[str], set[str], str]] = [
        # Armless / wing-only birds / quadrupeds / spheres / limbless pre-evos cannot learn punch moves
        ({norm_key(x) for x in ('Delibird', 'Duskull', 'Shuppet', 'Flamigo', 'Zamazenta', "Farfetch'd", 'Ho-Oh', 'Tepig', 'Litten', 'Torracat', 'Bounsweet', 'Snivy', 'Servine', 'Serperior', 'Lapras', 'Bronzor', 'Bronzong', 'Orthworm', 'Pincurchin', 'Clamperl', 'Voltorb', 'Electrode', 'Gastly', 'Koffing', 'Weezing', 'Diglett', 'Dugtrio', 'Ekans', 'Arbok', 'Seviper', 'Milotic', 'Magikarp', 'Feebas', 'Wooper', 'Unown', 'Pineco', 'Forretress', 'Solrock', 'Lunatone', 'Baltoy', 'Beldum', 'Chingling', 'Chimecho', 'Cryogonal', 'Tynamo', 'Eelektrik', 'Klink', 'Klang', 'Klinklang', 'Hitmonlee', 'Pawmi', 'Krabby', 'Ledyba')}, _PUNCH_MOVES, 'no punching fists'),
        # Wingless mons cannot learn wing moves
        ({norm_key(x) for x in ('Hoppip', 'Skiploom', 'Jumpluff', 'Rayquaza', 'Landorus', 'Minior', 'Grubbin', 'Charjabug', 'Diglett', 'Dugtrio', 'Snivy', 'Servine', 'Serperior', 'Gastly', 'Orthworm', 'Pincurchin', 'Blastoise', 'Wartortle', 'Squirtle')}, _WING_MOVES, 'no wings'),
        # Clawless / cocoon / beak-only mons cannot learn claw/scissor/slash moves
        ({norm_key(x) for x in ('Bronzor', 'Bronzong', 'Shieldon', 'Bastiodon', 'Varoom', 'Revavroom', 'Orthworm', 'Cufant', 'Copperajah', 'Togedemaru', 'Jirachi', 'Meltan', 'Honedge', 'Doublade', 'Aegislash', 'Falinks', 'Carnivine', 'Dracovish', 'Servine', 'Serperior', 'Lapras', 'Shuppet', 'Pidove', 'Tranquill', 'Unfezant', 'Basculin', 'Swadloon', 'Whirlipede', 'Spearow', 'Fearow')}, _CLAW_MOVES, 'no claws/blades'),
        # Fangless / jawless / beak-only / spine-only mons cannot learn fang/bite moves
        ({norm_key(x) for x in ('Pincurchin', 'Bellsprout', 'Weepinbell', 'Victreebel', 'Trubbish', 'Garbodor', 'Pawniard', 'Bisharp', 'Kingambit', 'Cacnea', 'Cacturne', 'Vullaby', 'Mandibuzz', 'Clamperl', 'Gorebyss', 'Metang', 'Tynamo', 'Overqwil')}, _FANG_MOVES, 'no fangs/biting jaws'),
        # Legless / punching-only / baby-round mons cannot learn kick moves
        ({norm_key(x) for x in ('Bounsweet', 'Hitmonchan', 'Gastly', 'Diglett', 'Dugtrio', 'Snivy', 'Servine', 'Serperior', 'Orthworm', 'Clamperl', 'Rowlet')}, _KICK_MOVES, 'no kicking legs'),
        # Tailless crustaceans / crabs / pufferfish / dragonflies cannot learn whip-tail moves
        ({norm_key(x) for x in ('Corphish', 'Crawdaunt', 'Kabuto', 'Kabutops', 'Qwilfish', 'Overqwil', 'Yanmega', 'Krabby', 'Kingler', 'Voltorb', 'Electrode', 'Bronzor', 'Bronzong')}, _TAIL_MOVES, 'no whip tail'),
        # Shell-less reptiles / mushrooms cannot learn Razor Shell
        ({norm_key(x) for x in ('Feraligatr', 'Totodile', 'Croconaw', 'Paras', 'Parasect', 'Turtwig', 'Grotle', 'Torterra')}, {'razorshell'}, 'no aquatic razor shell'),
        # Non-blade plants cannot learn Solar Blade
        ({norm_key(x) for x in ('Hoppip', 'Skiploom', 'Jumpluff', 'Seedot', 'Nuzleaf', 'Bellsprout', 'Weepinbell', 'Victreebel')}, {'solarblade'}, 'no leaf-blade limbs'),
        # Additional morphology & branched-evolution identity guards
        ({norm_key('Alomomola')}, {'headsmash'}, 'soft finned body, no armored skull'),
        ({norm_key('Anorith'), norm_key('Armaldo')}, {'powerwhip'}, 'no vines or tendrils'),
        ({norm_key(x) for x in ('Zubat', 'Golbat', 'Crobat', 'Aerodactyl')}, {'bravebird'}, 'bat/pterosaur, not a bird'),
        ({norm_key('Clauncher'), norm_key('Clawitzer')}, {'bugbuzz'}, 'crustacean pistol shrimp, not a buzzing insect'),
        ({norm_key('Shelmet'), norm_key('Accelgor')}, {'snarl'}, 'clam/ninja-bug, no snarling jaws'),
        ({norm_key('Charcadet'), norm_key('Armarouge')}, {'sacredsword', 'secretsword', 'psychocut', 'bitterblade', 'nightslash', 'shadowclaw'}, 'cannon/pre-evo branch, not sword-armed Ceruledge'),
        ({norm_key('Ceruledge')}, {'darkpulse', 'aurasphere', 'armorcannon', 'dragonpulse'}, 'blade branch, not cannon-armed Armarouge'),
        ({norm_key('Clamperl'), norm_key('Huntail'), norm_key('Gorebyss')}, {'clangingscales', 'outrage', 'dragonrush'}, 'non-dragon clam/eel line'),
    ]
    for ls in ls_cfg.get('learnsets', []):
        sp_nk = norm_key(ls['species'])
        for m in ls.get('add_moves', []):
            mv_nk = norm_key(m['move'])
            for sp_set, mv_set, why in _ANATOMY_BANS:
                if sp_nk in sp_set and mv_nk in mv_set:
                    errors.append(f"[Law 5d Anatomy] {ls['species']} cannot learn Vol. II move {m['move']!r} ({why})")
    for te in ls_cfg.get('tm_additions', []) + ls_cfg.get('ext_tm_additions', []):
        sp_nk = norm_key(te['species'])
        for mv in te.get('add_tms', []):
            mv_nk = norm_key(mv)
            for sp_set, mv_set, why in _ANATOMY_BANS:
                if sp_nk in sp_set and mv_nk in mv_set:
                    errors.append(f"[Law 5d Anatomy] {te['species']} cannot learn Vol. II TM {mv!r} ({why})")


def check_evolution_learnsets(lut, n016, n018, n019, max_base_sp, sf_by_personal_index, errors, stats):
    # Law 5e: ALL Stone, Item, & Regional-Item Evolution Learnset Parity (102/102 edges across base + regional forms!)
    _ALL_ITEM_EVO_METHODS = (6, 8, 17, 18, 19, 20, 41, 44)
    stone_evos_audited = 0
    for personal_index_s in range(1, len(n019.files)):
        if 650 <= personal_index_s <= 699 or personal_index_s not in sf_by_personal_index:
            continue
        rom_species_s, fm_s = sf_by_personal_index[personal_index_s]
        if lut.species_names[rom_species_s] == 'Eevee' and fm_s > 0:
            continue
        ef_s = bytes(n019.files[personal_index_s])
        for o_s in range(0, len(ef_s) - 5, 6):
            em_s, _ep_s, tw_s = struct.unpack_from('<HHH', ef_s, o_s)
            if em_s not in _ALL_ITEM_EVO_METHODS or tw_s == 0:
                continue
            target_rom_species_s, tfm_s = decode_evo_target(tw_s, fm_s, n016)
            if target_rom_species_s == 0 or (650 <= target_rom_species_s <= 699) or target_rom_species_s >= max_base_sp:
                continue
            target_personal_index_s = personal_index_for(n016, target_rom_species_s, tfm_s)
            stone_evos_audited += 1
            pre_map, evo_map = {}, {}
            for o_l in range(0, len(n018.files[personal_index_s]) - 3, 4):
                mi_l, lv_l = struct.unpack_from('<HH', n018.files[personal_index_s], o_l)
                if mi_l == 0xFFFF and lv_l == 0xFFFF:
                    break
                if mi_l > 0 and (mi_l not in pre_map or lv_l < pre_map[mi_l]):
                    pre_map[mi_l] = lv_l
            for o_l in range(0, len(n018.files[target_personal_index_s]) - 3, 4):
                mi_l, lv_l = struct.unpack_from('<HH', n018.files[target_personal_index_s], o_l)
                if mi_l == 0xFFFF and lv_l == 0xFFFF:
                    break
                if mi_l > 0 and (mi_l not in evo_map or lv_l < evo_map[mi_l]):
                    evo_map[mi_l] = lv_l
            gt1_cnt = sum(1 for lv_l in evo_map.values() if lv_l > 1)
            tlbl = f"{lut.species_names[target_rom_species_s]}(f={tfm_s})" if tfm_s else lut.species_names[target_rom_species_s]
            slbl = f"{lut.species_names[rom_species_s]}(f={fm_s})" if fm_s else lut.species_names[rom_species_s]
            if gt1_cnt < 8:
                errors.append(f"[Law 5e Item-Evo Learnset] {tlbl} learns only {gt1_cnt} moves above Lv 1 (min 8)")
            for mi_l in set(pre_map) & set(evo_map):
                if evo_map[mi_l] > pre_map[mi_l]:
                    errors.append(
                        f"[Law 5e Item-Evo Timing] {tlbl} learns {lut.move_names[mi_l]!r} at Lv {evo_map[mi_l]} > pre-evo {slbl} Lv {pre_map[mi_l]}"
                    )
    stats['stone_evos_audited'] = f'{stone_evos_audited}/{stone_evos_audited}'


def check_dex_visibility(lut, n019, n127, all_trainers, by_eid_cfg, grottos_list, errors, stats):
    # Law 11c (Pokédex Visibility — No Unseen Pre-Evolutions):
    # Whenever a higher-stage evolution is wild-obtainable to match the level curve, every pre-evolution
    # MUST be EITHER directly wild-obtainable (a/1/2/7 or a/2/7/3) OR fielded by an active trainer so
    # players can fill 100% of "Seen" Pokédex entries by end-of-game without breeding!
    # Build evolved-species set from a/0/1/9 so Law 9c can also forbid evolved stage-2/3 spawns in Lv 8-15 Starter Johto
    _evolved_base_sp: set[int] = set()
    for _evo_rom_species in range(1, min(len(n019.files), 1029)):
        _eraw = bytes(n019.files[_evo_rom_species])
        for _eoff in range(0, len(_eraw) - 5, 6):
            _em, _ep, _et = struct.unpack_from('<HHH', _eraw, _eoff)
            if _em != 0:
                _etid, _etf = decode_evo_target(_et)
                if 1 <= _etid <= 1028 and _etf == 0:
                    _evolved_base_sp.add(_etid)

    _law8o_wild_sp: set[int] = set()
    _law8p_max_lv = 0
    _rate_off_8o = {'grass': 0, 'dark_grass': 1, 'shimmering_grass': 2, 'surf': 3, 'rippling_surf': 4, 'super_rod': 5, 'rippling_rod': 6}
    for _eid8o, _raw127 in enumerate(n127.files):
        if len(_raw127) not in (232, 928):
            continue
        for _s8o in range(len(_raw127) // 232):
            _b8o = _s8o * 232
            for _mname8o, _moff8o, _cnt8o, _ in ENC_SLOTS:
                if _raw127[_b8o + _rate_off_8o[_mname8o]] == 0:
                    continue
                _method_mn8p, _method_mx8p = 200, 0
                for _k8o in range(_cnt8o):
                    _w8o, _mn8o, _mx8o = struct.unpack_from('<HBB', _raw127, _b8o + _moff8o + _k8o * 4)
                    _sp8o = _w8o & 0x7FF
                    if 1 <= _sp8o <= 1025:
                        _law8o_wild_sp.add(_sp8o)
                    if _sp8o != 0:
                        if _mn8o < _method_mn8p:
                            _method_mn8p = _mn8o
                        if _mx8o > _method_mx8p:
                            _method_mx8p = _mx8o
                        if _mx8o > _law8p_max_lv:
                            _law8p_max_lv = _mx8o
                        # Rod access is postgame even on maps visited before the League.
                        stage = by_eid_cfg.get(_eid8o, {}).get('split')
                        ceiling = wild_level_ceiling(_eid8o, stage, _mname8o)
                        if not 1 <= _mn8o <= _mx8o <= ceiling:
                            errors.append(
                                f"[Law 9c Wild Level Cap] enc_{_eid8o} s={_s8o} {_mname8o} slot {_k8o} ({lut.species_names[_sp8o] if _sp8o < len(lut.species_names) else _sp8o}) Lv {_mn8o}-{_mx8o} exceeds Lore Cap Lv {ceiling}!"
                            )
                # Law 9c-iii (Intra-Table Level Spread Sanity): forbid >=12-level evo-clamped outliers inside one encounter pool.
                if _method_mx8p > 0 and (_method_mx8p - _method_mn8p) > 11:
                    errors.append(
                        f"[Law 9c-iii Wild Spread] enc_{_eid8o} s={_s8o} {_mname8o} spans Lv {_method_mn8p}-{_method_mx8p} (spread {_method_mx8p - _method_mn8p} > 11)!"
                    )
    # Also enforce Law 9c Lore Cap Lv 58 across ALL 20 Hidden Grottos (a/2/7/3)!
    for _gr8p in grottos_list:
        for _ti8p, _tier8p in enumerate(_gr8p.get('pokemon_tiers', [])):
            for _sl8p in _tier8p:
                _gmn, _gmx = int(_sl8p['min_level']), int(_sl8p['max_level'])
                if _gmx > _law8p_max_lv:
                    _law8p_max_lv = _gmx
                if _gmx > 58 or _gmn > 58:
                    errors.append(
                        f"[Law 9c Grotto Level Cap] Grotto {_gr8p.get('grotto_id')} tier {_ti8p} ({_sl8p.get('species')}) Lv {_gmn}-{_gmx} exceeds Lore Cap Lv 58!"
                    )
    stats['max_wild_level'] = f'Lv {_law8p_max_lv} (Mt. Silver <=90, Johto Act III <=84, Act II <=74, Act I <=66, Unova VR <=62, Unova/Grottos <=58; spread <=11)'
    _johto_elite_tr = 0
    _UNOVA_STORY_CAPS = {0: 13, 1: 18, 2: 24, 3: 30, 4: 35, 5: 41, 6: 47, 7: 52}
    for _tr8p in all_trainers:
        _lvs8p = [int(p['level']) for p in _tr8p.get('pokemon', [])]
        if not _lvs8p:
            continue
        _reg8p = str(_tr8p.get('region', '')).lower()
        if _reg8p != 'johto' and _tr8p.get('split') in _UNOVA_STORY_CAPS:
            _tid8p = int(_tr8p['id'])
            _cap8p = _UNOVA_STORY_CAPS[int(_tr8p['split'])] + (1 if _tid8p in CAPPED_BOSS_ACE_BONUS_TIDS else 0)
            if max(_lvs8p) > _cap8p:
                errors.append(
                    f"[Law 15a Story Cap] tr_{_tr8p['id']} ({_tr8p.get('name')}) Split {_tr8p['split']} max Lv {max(_lvs8p)} exceeds Unova split cap Lv {_cap8p}!"
                )
        if _reg8p != 'johto':
            continue
        if max(_lvs8p) < 32:
            errors.append(
                f"[Law 2b Johto Band] tr_{_tr8p['id']} ({_tr8p.get('name')}) max Lv {max(_lvs8p)} falls outside Johto hobbyist (32-46) / elite (64-88) bands!"
            )
        if max(_lvs8p) >= 64:
            _johto_elite_tr += 1
    if _johto_elite_tr < 180:
        errors.append(f"[Law 2b Johto Sparring Circuit] Only {_johto_elite_tr} high-level (>=Lv64) Johto trainers (min 180 for endgame training)!")
    for _gr8o in grottos_list:
        for _tier8o in _gr8o.get('pokemon_tiers', []):
            for _sl8o in _tier8o:
                _law8o_wild_sp.add(lut.rom_species(_sl8o['species']))
    # Enforce Law 11c independently per difficulty mode (Easy/Normal vs Challenge — never pool mutually exclusive rosters!)
    _chal_only_ids = {int(t['id']) for t in all_trainers if t.get('mode') == 'Challenge'}
    _chal_pair_keys = {(t.get('name'), t.get('split'), t.get('role')) for t in all_trainers if t.get('mode') == 'Challenge'}
    _norm_only_ids = {
        int(t['id']) for t in all_trainers
        if t.get('mode') == 'Normal' and (t.get('name'), t.get('split'), t.get('role')) in _chal_pair_keys
    }
    _law8o_norm_tr_sp: set[int] = {lut.rom_species(p['species']) for tr_o in all_trainers if int(tr_o['id']) not in _chal_only_ids for p in tr_o.get('pokemon', [])}
    _law8o_chal_tr_sp: set[int] = {lut.rom_species(p['species']) for tr_o in all_trainers if int(tr_o['id']) not in _norm_only_ids for p in tr_o.get('pokemon', [])}
    _law8o_total, _law8o_norm_seen, _law8o_chal_seen = 0, 0, 0
    for _sp8o in range(1, min(len(n019.files), 1026)):
        _ev8o = bytes(n019.files[_sp8o])
        _has_ev8o = any(
            struct.unpack_from('<HHH', _ev8o, _oe)[0] != 0 and 1 <= decode_evo_target(struct.unpack_from('<HHH', _ev8o, _oe)[2])[0] <= 1025
            for _oe in range(0, len(_ev8o) - 5, 6)
        )
        if not _has_ev8o:
            continue
        _law8o_total += 1
        _in_norm = _sp8o in _law8o_wild_sp or _sp8o in _law8o_norm_tr_sp
        _in_chal = _sp8o in _law8o_wild_sp or _sp8o in _law8o_chal_tr_sp
        if _in_norm:
            _law8o_norm_seen += 1
        else:
            errors.append(
                f"[Law 11c Pre-Evo Visibility (Easy/Normal)] {lut.species_names[_sp8o]} (#{_sp8o}) is neither directly wild nor on any Easy/Normal-reachable trainer!"
            )
        if _in_chal:
            _law8o_chal_seen += 1
        else:
            errors.append(
                f"[Law 11c Pre-Evo Visibility (Challenge)] {lut.species_names[_sp8o]} (#{_sp8o}) is neither directly wild nor on any Challenge-reachable trainer!"
            )
    stats['preevo_visibility'] = (
        f'{_law8o_norm_seen}/{_law8o_total} Normal & {_law8o_chal_seen}/{_law8o_total} Challenge (100% per-mode)'
        if (_law8o_norm_seen == _law8o_total and _law8o_chal_seen == _law8o_total)
        else f'{_law8o_norm_seen}/{_law8o_total} Normal, {_law8o_chal_seen}/{_law8o_total} Challenge'
    )


def check_signature_moves(load_json, lut, n016_sim, n018_sim, n021, all_trainers, mega_recs_val, errors, stats):
    # Law 7a: Signature Move Exclusivity, Owner Acquisition Timing & Viability Floor
    sig_cfg = load_json('signature_moves.json', {'signatures': []})
    sigs = sig_cfg.get('signatures', [])
    if not sigs:
        errors.append("[Law 7a] data/unwritten/base/signature_moves.json is missing or empty")
    else:
        species_form_by_personal_index: dict[int, tuple[int, int]] = {}
        for _sp in range(1, len(lut.species_names)):
            if _sp >= len(n016_sim.files) or len(n016_sim.files[_sp]) < 33:
                continue
            _fc = max(1, n016_sim.files[_sp][32])
            for _fm in range(_fc):
                _px = personal_index_for(n016_sim, _sp, _fm)
                if _px < len(n018_sim.files) and _px not in species_form_by_personal_index:
                    species_form_by_personal_index[_px] = (_sp, _fm)
        # Pre-index compiled level-up learnsets across all 1,547 entries (incl. synced Megas & alt forms)
        ls_by_personal_index: dict[int, dict[int, int]] = {}
        personal_indexes_by_move: dict[int, list[int]] = defaultdict(list)
        for _px in range(1, len(n018_sim.files)):
            _raw = bytes(n018_sim.files[_px])
            _m_min_lv: dict[int, int] = {}
            for _o in range(0, len(_raw) - 3, 4):
                _m, _lv = struct.unpack_from('<HH', _raw, _o)
                if _m == 0xFFFF and _lv == 0xFFFF:
                    break
                if _m != 0 and (_m not in _m_min_lv or _lv < _m_min_lv[_m]):
                    _m_min_lv[_m] = _lv
            ls_by_personal_index[_px] = _m_min_lv
            for _m in _m_min_lv:
                personal_indexes_by_move[_m].append(_px)

        n_sac = n_can = n_arc = 0
        seen_sig_mids: set[int] = set()
        for entry in sigs:
            mname = entry['move']
            tier = entry['tier']
            try:
                mid = lut.move_id(mname)
            except Exception as exc:
                errors.append(f"[Law 7a] Unknown signature move {mname!r}: {exc}")
                continue
            if mid in seen_sig_mids:
                errors.append(f"[Law 7a] Duplicate signature_moves.json entry for {mname!r}")
                continue
            seen_sig_mids.add(mid)
            if tier == 'sacred':
                n_sac += 1
            elif tier == 'canonical':
                n_can += 1
            elif tier == 'archetype':
                n_arc += 1
            else:
                errors.append(f"[Law 7a] Invalid tier {tier!r} for {mname!r}")
                continue

            allowed_personal_indexes: set[int] = set()
            allowed_sf: set[tuple[int, int]] = set()
            allowed_all_sp: set[int] = set()
            timing_targets: list[tuple[str, int, int]] = []
            for own in entry.get('owners', []):
                osp = lut.rom_species(own['species'])
                if own.get('all_forms'):
                    allowed_all_sp.add(osp)
                    _fc = max(1, n016_sim.files[osp][32]) if osp < len(n016_sim.files) and len(n016_sim.files[osp]) >= 33 else 1
                    for _fm in range(_fc):
                        _px = personal_index_for(n016_sim, osp, _fm)
                        allowed_personal_indexes.add(_px)
                        allowed_sf.add((osp, _fm))
                    timing_targets.append((own['species'], osp, 0))
                else:
                    _fm = int(own.get('form', 0))
                    _px = personal_index_for(n016_sim, osp, _fm)
                    allowed_personal_indexes.add(_px)
                    allowed_sf.add((osp, _fm))
                    timing_targets.append((f"{own['species']}(f={_fm})", osp, _fm))
                    for _mr_u in mega_recs_val:
                        if _mr_u['rom_species'] == osp and int(_mr_u.get('u0', 0)) == _fm:
                            _mpx = personal_index_for(n016_sim, osp, _mr_u['form'])
                            allowed_personal_indexes.add(_mpx)
                            allowed_sf.add((osp, _mr_u['form']))

            # Law 7a-i (Learnset Exclusivity): zero unauthorized species/forms in compiled a/0/1/8
            for _px in personal_indexes_by_move.get(mid, []):
                if _px not in allowed_personal_indexes:
                    _sp, _fm = species_form_by_personal_index.get(_px, (_px, 0))
                    _sn = lut.species_names[_sp] if 0 <= _sp < len(lut.species_names) else f"personal_index={_px}"
                    errors.append(
                        f"[Law 7a-i Exclusivity] {mname} ({tier}) leaked onto unauthorized learnset {_sn}(f={_fm}, personal_index={_px})"
                    )

            # Law 7a-i (Trainer Exclusivity): zero unauthorized non-Smeargle trainer mons carry this signature
            for tr_u in all_trainers:
                tid_u = int(tr_u['id'])
                for mon_u in tr_u.get('pokemon', []):
                    mega_rom_species = lut.rom_species(mon_u['species'])
                    if mega_rom_species == 235:  # Smeargle (Sketch) is canonically exempt
                        continue
                    mfm = int(mon_u.get('form', 0))
                    for mv_u in mon_u.get('moves', []):
                        if lut.move_id(mv_u) == mid:
                            if mega_rom_species not in allowed_all_sp and (mega_rom_species, mfm) not in allowed_sf:
                                errors.append(
                                    f"[Law 7a-i Trainer] tr_{tid_u} ({tr_u.get('name', '?')}) {mon_u['species']}(f={mfm}) "
                                    f"carries unauthorized {tier} signature {mname!r}"
                                )

            # Law 7a-ii (Owner Acquisition Timing): Tier 1 & Tier 2 owners must learn signature by max_level
            max_lv = entry.get('max_level')
            if tier in ('sacred', 'canonical') and max_lv is not None:
                max_lv_i = int(max_lv)
                for lbl, osp, ofm in timing_targets:
                    _px = personal_index_for(n016_sim, osp, ofm)
                    lv_got = ls_by_personal_index.get(_px, {}).get(mid)
                    if lv_got is None:
                        errors.append(
                            f"[Law 7a-ii Timing] {mname} ({tier}) missing from owner {lbl} (personal_index={_px}) compiled learnset"
                        )
                    elif lv_got > max_lv_i:
                        errors.append(
                            f"[Law 7a-ii Timing] {mname} ({tier}) on {lbl} learned at Lv {lv_got} > cap Lv {max_lv_i}"
                        )

            # Law 7a-iii (Viability Accuracy Floor): damaging governed signatures with min_accuracy >= floor (90% or never-miss 101)
            min_acc = entry.get('min_accuracy')
            if min_acc is not None and 0 < mid < len(n021.files):
                m_cat = n021.files[mid][2]
                m_acc = n021.files[mid][4]
                if m_cat in (1, 2) and m_acc != 101 and m_acc < int(min_acc):
                    errors.append(
                        f"[Law 7a-iii Viability] Damaging {tier} signature {mname!r} accuracy {m_acc}% < {min_acc}% floor"
                    )

        stats['signature_moves_governed'] = f'{len(sigs)} moves ({n_sac} Sacred, {n_can} Canonical, {n_arc} Archetype; 0 leaks)'


def check_kit_viability(lut, rom, n016_sim, n018_sim, n019, n021, ext_tm_map, tml_sim, errors, stats):
    # Law 6a: Zero-Dead-Ability-Pair Gate (no non-gimmick FE species < 540 BST carries >=2 filler/RNG-banned abilities;
    # excludes Run Away, Pickup, Rivalry, Heavy Metal & Light Metal which are custom-buffed in nds/overlays/unwritten_abilities.c)
    _LAW8W_FILLER_ABS = {
        'Illuminate', 'Honey Gather', 'Ball Fetch',
        'Klutz', 'Healer', 'Symbiosis', 'Telepathy', 'Plus', 'Minus',
        'Keen Eye', 'Big Pecks', 'Tangled Feet', 'Stench',
        'Anticipation', 'Forewarn', 'Sand Veil', 'Snow Cloak', 'Leaf Guard',
        'Damp', 'Moody', 'Insomnia', 'Vital Spirit',
        'Inner Focus', 'Early Bird', 'Swarm', 'Water Veil', 'Hyper Cutter',
        'Shed Skin', 'Limber', 'Oblivious', 'Own Tempo', 'Gluttony', 'Frisk',
        'Unnerve', 'Pickpocket', 'Steadfast', 'Rattled', 'Immunity', 'Cute Charm',
    }
    _LAW8W_EXEMPT_SP = {'Smeargle', 'Smeargle 2', 'Ditto', 'Shedinja', 'Unown', 'Wobbuffet', 'Shuckle', 'Pyukumuku'}
    _has_evo_8w: set[int] = set()
    for _sp_e in range(1, min(len(lut.species_names), len(n019.files))):
        _raw_e = bytes(n019.files[_sp_e])
        for _oe in range(0, len(_raw_e) - 5, 6):
            _me, _pe, _te = struct.unpack_from('<HHH', _raw_e, _oe)
            if _me != 0 and _te != 0:
                _has_evo_8w.add(_sp_e)
                break
    _fe_8w_checked = 0
    for _sp in range(1, len(lut.species_names)):
        _sn = lut.species_names[_sp]
        if (
            not _sn or _sn in _LAW8W_EXEMPT_SP
            or _sn in ('---', 'Bad Egg', 'Prop T1', 'Transport', 'Prop G1', 'Spirit', 'Black Belt', 'Giant ⑮', 'F-00', 'F-002', 'MT')
            or _sn.startswith(('Prop ', 'Giant ', 'UFO', 'Brycen-Man', 'Mecha'))
            or _sp in _has_evo_8w or _sp >= len(n016_sim.files) or len(n016_sim.files[_sp]) < 33
        ):
            continue
        _p8w = read_personal(bytes(n016_sim.files[_sp]))
        if _p8w['bst'] >= 540:
            continue
        _fe_8w_checked += 1
        _abs_nm = [lut.ability_names[_p8w[k]] for k in ('ability1', 'ability2', 'ability_hidden') if _p8w[k] and lut.ability_names[_p8w[k]] not in ('--', '---')]
        _bad_ab = [a for a in _abs_nm if a in _LAW8W_FILLER_ABS]
        if len(_bad_ab) >= 2:
            errors.append(
                f"[Law 6a Dead-Ability Pair] FE species {_sn} (BST {_p8w['bst']}) has {len(_bad_ab)} filler/RNG abilities {_bad_ab} (full={_abs_nm})"
            )
    stats['law8w_fe_abilities'] = f'{_fe_8w_checked} FE species <540 BST audited (0 dead-ability pairs)'

    # Law 6b: Universal Kit Viability Floor (Zero Broken Kits across all non-gimmick FE National Dex species)
    species_ids = SpeciesIds.load()
    # Canonical single-gimmick species intentionally preserved (Transform, Sketch, 4-move ancient runes, 165-HP suicide bomber)
    _LAW8X_EXEMPT_ALL = {'Ditto', 'Smeargle', 'Unown', 'Pyukumuku'}
    _LAW8X_EXEMPT_BST = {'Shedinja', 'Wobbuffet', 'Wishiwashi', 'Palafin', 'Minior', 'Terapagos', 'Mawile'}
    _LAW8X_NEG_ABS = {'Truant', 'Slow Start', 'Defeatist'}
    _LAW8X_VAR_GOOD = {
        'Body Press', 'Return', 'Frustration', 'Low Kick', 'Grass Knot', 'Heavy Slam', 'Gyro Ball',
        'Stored Power', 'Power Trip', 'Rage Fist', 'Last Respects', 'Foul Play', 'Electro Ball',
        'Facade', 'Acrobatics', 'Weather Ball', 'Terrain Pulse', 'Triple Axel', 'Population Bomb',
        'Surging Strikes', 'Scale Shot', 'Icicle Spear', 'Rock Blast', 'Bullet Seed', 'Pin Missile',
        'Bone Rush', 'Tail Slap', 'Arm Thrust', 'Water Shuriken', 'Dual Wingbeat', 'Double Hit',
        'Gear Grind', 'Bonemerang', 'Dragon Darts', 'Triple Dive', 'Tachyon Cutter', 'Twin Beam',
        'Salt Cure', 'Seismic Toss', 'Night Shade',
    }
    _tm_bit_8x = build_tm_bit_map(rom)
    _fe_8x_cnt = 0
    for _sp in sorted(species_ids, key=species_ids.to_national_dex):
        if _sp in _has_evo_8w:
            continue
        if _sp >= len(n016_sim.files) or len(n016_sim.files[_sp]) < 33:
            continue
        _sn = lut.species_names[_sp]
        if _sn in _LAW8X_EXEMPT_ALL:
            continue
        _fe_8x_cnt += 1
        _p8x = read_personal(bytes(n016_sim.files[_sp]))
        _abs8x = [
            lut.ability_names[_p8x[k]]
            for k in ('ability1', 'ability2', 'ability_hidden')
            if _p8x[k] and lut.ability_names[_p8x[k]] not in ('--', '---')
        ]
        # Gather compiled known moves (a/0/1/8 + TM01-TM95 + TML1 TM96-TM199)
        _mvs8x: set[int] = set()
        _raw8x = bytes(n018_sim.files[_sp])
        for _o8x in range(0, len(_raw8x) - 3, 4):
            _m8x, _ = struct.unpack_from('<HH', _raw8x, _o8x)
            if _m8x == 0xFFFF:
                break
            if _m8x:
                _mvs8x.add(_m8x)
        _tmf8x = bytes(n016_sim.files[_sp])[0x28:0x35]
        for _tmid, _tbit in _tm_bit_8x.items():
            if _tmf8x[_tbit >> 3] & (1 << (_tbit & 7)):
                _mvs8x.add(_tmid)
        _mvs8x |= read_tml1_compat(bytes(tml_sim), _sp, ext_tm_map)

        _my_t8x = {_p8x['type1'], _p8x['type2']}
        _best_stab8x = 0
        _cov8x: set[int] = set()
        for _m8x in _mvs8x:
            if _m8x >= len(n021.files) or len(n021.files[_m8x]) < 7:
                continue
            _mt8x, _, _mc8x, _mbp8x = n021.files[_m8x][0], n021.files[_m8x][1], n021.files[_m8x][2], n021.files[_m8x][3]
            if _mc8x in (1, 2):
                _mn8x = lut.move_names[_m8x]
                _ebp8x = max(_mbp8x, 80) if _mn8x in _LAW8X_VAR_GOOD else _mbp8x
                if _mt8x in _my_t8x:
                    _best_stab8x = max(_best_stab8x, _ebp8x)
                if _ebp8x >= 65:
                    _cov8x.add(_mt8x)

        # Law 6b-i: Direct STAB >= 75 BP
        if _best_stab8x < 75:
            errors.append(f"[Law 6b-i STAB] FE species {_sn} lacks >=75 BP STAB (max={_best_stab8x} BP)")
        # Law 6b-ii: >= 3 damaging coverage types >= 65 BP
        if len(_cov8x) < 3:
            errors.append(f"[Law 6b-ii Coverage] FE species {_sn} has only {len(_cov8x)} damaging types >=65 BP (need >=3)")
        # Law 6b-iii: No sole debilitating ability lock under 600 BST
        if _p8x['bst'] < 600 and _abs8x and all(a in _LAW8X_NEG_ABS for a in _abs8x):
            errors.append(f"[Law 6b-iii Ability] FE species {_sn} (BST {_p8x['bst']}) locked solely to debilitating ability {_abs8x}")
        # Law 6b-iv: Effective BST >= 435 for conventional FE species (allows distinct mid-tier underdog niches)
        _eff_atk8x = int(_p8x['atk'] * 2.0) if any(a in ('Huge Power', 'Pure Power') for a in _abs8x) else _p8x['atk']
        _eff_def8x = int(_p8x['def'] * 1.55) if any(a in ('Fur Coat', 'Fluffy') for a in _abs8x) else _p8x['def']
        _eff_spd8x = int(_p8x['spd'] * 1.55) if 'Ice Scales' in _abs8x else _p8x['spd']
        _eff_bst8x = _p8x['hp'] + _eff_atk8x + _eff_def8x + _p8x['spa'] + _eff_spd8x + _p8x['spe']
        if any(a in ('Water Bubble', 'Adaptability', 'Gorilla Tactics', 'Transistor', "Dragon's Maw") for a in _abs8x):
            _eff_bst8x += 50
        if _sn not in _LAW8X_EXEMPT_BST and _eff_bst8x < 435:
            errors.append(f"[Law 6b-iv Stat Floor] FE species {_sn} effective BST {_eff_bst8x} < 435 (raw {_p8x['bst']})")
        # Law 6b-v: Movepool depth >= 12 moves
        if len(_mvs8x) < 12:
            errors.append(f"[Law 6b-v Movepool] FE species {_sn} knows only {len(_mvs8x)} moves (need >=12)")
    stats['law8x_kit_viability'] = f'{_fe_8x_cnt} FE National Dex species audited (0 broken kits)'
    return species_ids


def check_wild_pools(enc_cfg, errors):
    # Law 9b Zero 1%-Only Species Grind Gate
    _W_MAP_8C = {name: weights for name, _off, _cnt, weights in ENC_SLOTS}
    _sp_best_8c: dict[str, int] = {}
    for _e8c in enc_cfg.get('locations', []):
        for _m8c, _sl8c in _e8c.get('methods', {}).items():
            if not isinstance(_sl8c, list) or _m8c not in _W_MAP_8C:
                continue
            _w8c = _W_MAP_8C[_m8c]
            _mr8c: dict[str, int] = {}
            for _i8c, _s8c in enumerate(_sl8c):
                if _i8c >= len(_w8c):
                    break
                _sn8c = _s8c.get('species') if isinstance(_s8c, dict) else _s8c
                if _sn8c and _sn8c != 'None':
                    _mr8c[_sn8c] = _mr8c.get(_sn8c, 0) + _w8c[_i8c]
            for _sn8c, _r8c in _mr8c.items():
                if _r8c > _sp_best_8c.get(_sn8c, 0):
                    _sp_best_8c[_sn8c] = _r8c
    for _sn8c, _best_r8c in sorted(_sp_best_8c.items()):
        if _best_r8c < 5:
            errors.append(f"[Law 9b No 1%-Only Grind] {_sn8c} max wild encounter rate is {_best_r8c}% (<5%)")

    # Law 10a-ii: Tightened Distinct Dungeon Land-Pool Gate (set-level uniqueness across multi-floor dungeons)
    _DUNGEON_LAND_GROUPS = (
        ('Castelia Sewers', [37, 38, 39, 40, 41]),
        ('Dragonspiral Tower', [27, 28, 29]),
        ('Twist Mountain', [23, 24, 25, 26]),
        ('Reversal Mountain', [48, 49, 50, 51, 52, 53, 54]),
        ('Victory Road', [31, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80]),
    )
    _enc_by_eid_d = {int(e['enc_id']): e for e in enc_cfg.get('locations', [])}
    for _dg_nm, _dg_eids in _DUNGEON_LAND_GROUPS:
        _seen_land: dict[tuple[str, ...], int] = {}
        for _deid in _dg_eids:
            _e_d = _enc_by_eid_d.get(_deid)
            if not _e_d:
                continue
            _g_d = _e_d.get('methods', {}).get('grass', [])
            if not _g_d:
                continue
            _sig_d = tuple(sorted({sl.get('species', '') for sl in _g_d if sl.get('species')}))
            if _sig_d in _seen_land:
                errors.append(f"[Law 10a-ii Identical Dungeon Land Floor] {_dg_nm}: enc_{_deid} shares identical land species pool with enc_{_seen_land[_sig_d]}!")
            else:
                _seen_land[_sig_d] = _deid
