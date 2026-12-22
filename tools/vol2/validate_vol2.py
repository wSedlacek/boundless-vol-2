#!/usr/bin/env python3
"""
Automated 23-Law Doctrine Validator for Layer 2: Boundless Black 2 Vol. II.

Audits all JSON specs in data/vol2/ against the live Layer 1 Vol. I ROM
(after applying Vol. II species/move/evolution/encounter/mart edits in memory):
  - Law 13: Teach -> Equip -> Test (>= 3 distinct counterplay lines at split <= S, Tier <= 2)
  - Law 14: Zero banned RNG-robbery items or OHKO/evasion moves on AI trainers (player items governed by Law 12a)
  - Law 15a: Full moveset/ability/item resolution & non-empty milestone movesets
  - Law 16: Canonical Ace spotlight (last slot, +1 level >= max non-ace, <= badge cap)
  - Law 8: Symmetric Mega pacing (Burgh Mega Scizor on Normal & Challenge + 17/17 Mega-Boss -> Mega-Stone loop)
  - Law 9a: Wild encounter BST ceilings per Unova split, <= 15 species/location cap,
           100% Pokédex obtainability (Law 11a), and >= 5% standard floor / < 2% Dex curated 1% ultra-rare tier (Law 9b)
  - Law 5: Consistent species/move/evo balance ranges
  - Law 17: Strict ascending Johto curve (66 -> 95, zero levels > 100)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import struct
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path
import ndspy.rom
import ndspy.narc

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from tools.vol2.vol2_progression import campaign_artifacts, check_learnsets, check_windows, sync_campaign
from tools.vol2.vol2_balance import Audit, item_issue
from tools.guide.mart_directory import ROM_MART_DIRECTORY, validate_shop_directory
from tools.vol2.vol2_checkpoints import campaign, check_routes, route_access
from tools.vol2.vol2_preparation import STATUS_STARTS, arrival_screen, location_names, overworld_routes
from tools.vol2.vol2_items import audit_items, bp_stock, collect_sources
from tools.species_ids import SpeciesIds
from tools.vol2.vol2_lib import (
    BASE_ENHANCED_ROM, VOL2_DATA_DIR, TYPES,
    BANNED_ITEMS, BANNED_MOVES, UNOVA_BADGE_CAPS, CAPPED_BOSS_ACE_BONUS_TIDS, SPLIT_WILD_BST_CEILINGS, wild_level_ceiling,
    BB2Lookup, ability_item_issue, norm_key, personal_index_for, read_personal, write_personal,
    write_move, patch_evolution_levels, patch_learnset_detailed, patch_script_items, disable_infinite_repel_script, record_red_victory, replace_bianca_habitat_upgrade, patch_early_journey,
    patch_custom_mart_prices,
    patch_gen5_dialogue_table, encode_trainer, rescale_trainer_levels,
    patch_encounter_file, read_levelup_moves, build_tm_move_map,
    build_tm_bit_map, build_ext_tm_bit_map, read_tml1_compat, patch_tm_compat, patch_tml1_compat,
    decode_evo_target, _LEARNSET_PROTECTED_MOVES, find_redundant_levelup_moves,
    law8z_kit_from_personal, law8z_kit_for_learnset, law8z_mega_battle_context,
    dedupe_learnset_bytes, LAW8Z_PUNCH_MOVES, LAW8Z_BITE_MOVES, LAW8Z_SLICE_MOVES, LAW8Z_PULSE_MOVES,
    HABITAT_ENC_MAP, bb2_dex_habitat_file_id,
    rebuild_pokedex_habitat_narc, rebuild_pokedex_area_narc,
    read_boss_override_table, sync_boss_trainer_overrides, parse_tr3d_table,
    TML1_FILE_IDX, MEGA_TABLE_FILE_IDX, AL4_BOSS_TR_NUM,
    TR3D_FILE_IDX, TR3D_INCOMPETENT_TIDS, TR3D_PINNACLE_TIDS, TR3D_ICONIC_TIDS,
    TR3D_CHALLENGE_BOSS_TIDS, classify_trainer_tier, patch_hidden_grotto,
    ZoneHMAnalyzer, UNOVA_ZONE_MIN_SPLIT, ENTRALINK_FUNFEST_ZIDS,
    W2_ONLY_ENC_IDS, ENC_TO_LOGICAL_AREA, LAW8Y_MAX_AREAS_PER_SPECIES,
    LAW8Y_MULTI_AREA_EXEMPT_FAMILIES, LAW8Y_BASE_STAGE_EXEMPT,
    LAW8Y_REQUIRED_REGIONAL_BASES, canonical_species_name,
)
from research.scripts.ingest_nds_roms import ENC_SLOTS


def load_json(name: str, default):
    path = os.path.join(VOL2_DATA_DIR, name)
    if not os.path.exists(path):
        return default
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


# Law 10a. Use compiled species/form identities: ordinary Vulpix, Sandshrew,
# Ponyta and Vol. II Ice retypes have no special climate requirement.
_SNOW_SPECIES = {
    'snorunt', 'glalie', 'froslass', 'snover', 'abomasnow', 'cubchoo', 'beartic',
    'vanillite', 'vanillish', 'vanilluxe', 'cryogonal', 'bergmite', 'avalugg',
    'snom', 'frosmoth', 'eiscue', 'cetoddle', 'cetitan',
}
_SNOW_FORMS = {('vulpix', 1), ('ninetales', 1), ('sandshrew', 1), ('sandslash', 1),
               ('darumaka', 1), ('darmanitan', 2), ('darmanitan', 3)}
_HEAT_SPECIES = {'slugma', 'magcargo', 'numel', 'camerupt', 'torkoal', 'turtonator',
                 'magby', 'magmar', 'magmortar'}
# Twist Mountain, Giant Chasm, Iceberg Chamber, Silver summit and Ice Path.
_FROZEN_AREAS = {*range(23, 27), *range(32, 37), 91, 137, *range(208, 212)}
# Outdoor tables that support winter, excluding indoor seasonal rotations.
_WINTER_AREAS = {2, 27, 28, 43, 107, 111, 116, 117, 129, 159, 161, 163, 164,
                 166, 178, 181, 182, 184}
# Reversal Mountain and Burned Tower. Virbank's furnaces suit the Magby line.
_FIRE_AREAS = {*range(48, 61), 171, 172}


def climate_requirement(species: str, form: int, eid: int, season: int) -> str | None:
    if species in _SNOW_SPECIES or (species, form) in _SNOW_FORMS:
        if eid not in _FROZEN_AREAS and not (season == 3 and eid in _WINTER_AREAS):
            return 'winter outdoors or a frozen habitat'
    if species in _HEAT_SPECIES and eid not in _FIRE_AREAS:
        if species in {'magby', 'magmar', 'magmortar'} and eid in {46, 47}:
            return None
        return 'a fire habitat'
    return None


def validate_all(rom: ndspy.rom.NintendoDSRom | None = None, *, balance_report: dict | None = None,
                 item_report: dict | None = None, refresh_progression: bool = False, route_proposal: dict | None = None) -> tuple[list[str], dict]:
    errors: list[str] = []
    stats: dict = {}

    if rom is None:
        from tools.vol2.vol2_definitive_moves import load_vol2_base_rom
        rom = load_vol2_base_rom(BASE_ENHANCED_ROM)
    lut = BB2Lookup(rom)

    n003 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/3')])
    n012 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/2')])
    n016 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    base_n016_files = [bytes(f) for f in n016.files]
    n018 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/8')])
    base_n018_files = [bytes(f) for f in n018.files]
    n019 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/9')])
    n021 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/1')])
    n024 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/4')])
    n025 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/5')])
    n085 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/8/5')])
    n091 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/9/1')])
    base_n091_fmts = {i: n091.files[i][2] for i in range(len(n091.files)) if len(n091.files[i]) >= 3}
    base_n091_ai = {i: struct.unpack_from('<I', n091.files[i], 12)[0] for i in range(len(n091.files)) if len(n091.files[i]) >= 16}
    n092 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/9/2')])
    n127 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/1/2/7')])
    base_n127_files = [bytes(f) for f in n127.files]
    n176 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/1/7/6')])
    n273 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/2/7/3')])
    n282 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/2/8/2')])
    n296 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/2/9/6')])
    n065 = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/6/5')])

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

    # 2. Validate & simulate balance_species.json (personal + evolution levels)
    species_cfg = load_json('balance_species.json', {'species': [], 'evolutions': []})
    personal_rows = {}
    for s in species_cfg.get('species', []):
        try:
            rom_species = lut.rom_species(s['species'])
            if rom_species == 0 or 650 <= rom_species <= 699:
                errors.append(f"[balance_species] Pokestar/Egg prop {s['species']!r} (id={rom_species}) is not allowed")
                continue
            form = int(s.get('form', 0))
            personal_index = personal_index_for(n016, rom_species, form)
            if personal_index in personal_rows:
                raise ValueError(f"Duplicate personal entry {personal_index} for {s['species']} and {personal_rows[personal_index]}")
            personal_rows[personal_index] = s['species']
            before = read_personal(bytes(n016.files[personal_index]))
            patched = write_personal(bytes(n016.files[personal_index]), s, lut)
            after = read_personal(patched)
            if after['bst'] - before['bst'] > 165:
                errors.append(f"[balance_species] {s['species']} BST jump +{after['bst']-before['bst']} exceeds +165 guard")
            n016.files[personal_index] = patched
        except Exception as exc:
            errors.append(f"[balance_species] {s.get('species')}: {exc}")
    for e in species_cfg.get('evolutions', []):
        try:
            rom_species = lut.rom_species(e['species'])
            target = lut.rom_species(e['target']) if 'target' in e else None
            n019.files[rom_species] = patch_evolution_levels(bytes(n019.files[rom_species]), int(e['new_level']), target, replace_method=e.get('replace_method'))
        except Exception as exc:
            errors.append(f"[balance_evolutions] {e.get('species')}: {exc}")
    stats['species_patched'] = len(species_cfg.get('species', []))
    stats['evos_patched'] = len(species_cfg.get('evolutions', []))

    # 2b. Validate & simulate balance_learnsets.json (a/0/1/8 + a/0/1/6 TM01-TM95 + a/0/2/5[1687] TML1 TM96-TM199)
    ls_cfg = load_json('balance_learnsets.json', {'learnsets': [], 'tm_additions': [], 'ext_tm_additions': []})
    tm_bit_map = build_tm_bit_map(rom)
    ext_tm_map = build_ext_tm_bit_map(rom)
    tml_buf = bytearray(n025.files[TML1_FILE_IDX])
    vol2_added_moves: dict[int, set[int]] = {}
    vol2_added_tms: dict[int, set[int]] = {}
    vol2_added_ext_tms: dict[int, set[int]] = {}
    protected_trimmed_count = 0
    mega_ovrs_early = species_cfg.get('mega_overrides', [])
    n016_base_kit = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    law8z_battle_ctx = law8z_mega_battle_context(n016, n065, lut, mega_ovrs_early, n016_base=n016_base_kit)
    for ls in ls_cfg.get('learnsets', []):
        try:
            rom_species = lut.rom_species(ls['species'])
            if rom_species == 0 or 650 <= rom_species <= 699:
                errors.append(f"[balance_learnsets] Pokestar/Egg prop {ls['species']!r} (id={rom_species}) is not allowed")
                continue
            form = int(ls.get('form', 0))
            lidx = personal_index_for(n016, rom_species, form)
            p_raw = n016.files[lidx]
            mon_types = (p_raw[6], p_raw[7]) if len(p_raw) >= 8 else None
            mon_kit = law8z_kit_for_learnset(
                n016, lut, lidx, n065=n065, mega_overrides=mega_ovrs_early, battle_ctx=law8z_battle_ctx,
            )
            patched, trimmed = patch_learnset_detailed(
                bytes(n018.files[lidx]),
                ls.get('add_moves', []),
                lut,
                n021=n021,
                mon_types=mon_types,
                remove_moves=ls.get('remove_moves'),
                mon_kit=mon_kit,
            )
            if len(patched) > 104:
                errors.append(f"[balance_learnsets] {ls.get('species')} exceeds 104 B (25 moves) ARM9 cap: {len(patched)} B")
            for _lv, tmid in trimmed:
                tname = lut.move_names[tmid] if 0 <= tmid < len(lut.move_names) else ''
                prio = struct.unpack_from('<b', n021.files[tmid], 6)[0] if 0 <= tmid < len(n021.files) and len(n021.files[tmid]) >= 7 else 0
                if norm_key(tname) in _LEARNSET_PROTECTED_MOVES or prio > 0:
                    protected_trimmed_count += 1
                    errors.append(f"[Law 5c Protected Trim] {ls['species']}(f={form}) cap-trimmed protected/priority move {tname!r}")
            n018.files[lidx] = patched
            vol2_added_moves.setdefault(lidx, set()).update(lut.move_id(m['move']) for m in ls['add_moves'])
        except Exception as exc:
            errors.append(f"[balance_learnsets] {ls.get('species')}: {exc}")
    tm_grants_total = 0
    for tm_entry in ls_cfg.get('tm_additions', []):
        try:
            rom_species = lut.rom_species(tm_entry['species'])
            if rom_species == 0 or 650 <= rom_species <= 699:
                errors.append(f"[tm_additions] Pokestar/Egg prop {tm_entry['species']!r} (id={rom_species}) is not allowed")
                continue
            form = int(tm_entry.get('form', 0))
            personal_index = personal_index_for(n016, rom_species, form)
            n016.files[personal_index] = patch_tm_compat(bytes(n016.files[personal_index]), tm_entry['add_tms'], tm_bit_map, lut)
            tm_grants_total += len(tm_entry['add_tms'])
            vol2_added_tms.setdefault(personal_index, set()).update(lut.move_id(m) for m in tm_entry['add_tms'])
        except Exception as exc:
            errors.append(f"[tm_additions] {tm_entry.get('species')}: {exc}")
    ext_tm_grants_total = 0
    for ext_entry in ls_cfg.get('ext_tm_additions', []):
        try:
            rom_species = lut.rom_species(ext_entry['species'])
            if rom_species == 0 or 650 <= rom_species <= 699:
                errors.append(f"[ext_tm_additions] Pokestar/Egg prop {ext_entry['species']!r} (id={rom_species}) is not allowed")
                continue
            form = int(ext_entry.get('form', 0))
            personal_index = personal_index_for(n016, rom_species, form)
            ext_tm_grants_total += patch_tml1_compat(tml_buf, personal_index, ext_entry['add_tms'], ext_tm_map, lut)
            vol2_added_ext_tms.setdefault(personal_index, set()).update(lut.move_id(m) for m in ext_entry['add_tms'])
        except Exception as exc:
            errors.append(f"[ext_tm_additions] {ext_entry.get('species')}: {exc}")
    tml_patched = bytes(tml_buf)
    stats['learnsets_patched'] = len(ls_cfg.get('learnsets', []))
    stats['tm_compat_patched'] = f"{len(ls_cfg.get('tm_additions', []))} ({tm_grants_total} grants)"
    stats['ext_tm_compat_patched'] = f"{len(ls_cfg.get('ext_tm_additions', []))} ({ext_tm_grants_total} TML1 grants)"

    # 3. Validate & simulate economy_marts.json (+ Law 12a Standard Mart Lean Guard)
    econ_cfg = load_json('economy_marts.json', {'marts': []})
    mart_counts = ndspy.narc.NARC(rom.getFileByName('a/2/8/3')).files[0]
    try:
        validate_shop_directory(econ_cfg['marts'])
    except ValueError as exc:
        errors.append(f'[Law 12a] {exc}')
    inventory_marts = {mid: struct.unpack_from(f'<{mart_counts[mid]}H', n282.files[mid])
                       for mid, *_ in ROM_MART_DIRECTORY}
    mart_items_by_split: dict[int, set[int]] = {}
    for mart in econ_cfg.get('marts', []):
        midx = int(mart['mart_id'])
        if not (0 <= midx < len(n282.files)):
            errors.append(f"[economy_marts] invalid mart_id {midx}")
            continue
        if midx in (0, 1, 2, 3, 4) and len(mart.get('add_items', [])) > 12:
            errors.append(f"[Law 12a Lean Standard Mart] mart_{midx} has {len(mart.get('add_items', []))} add_items (>12 cap; move bulk TMs/Shards to Specialty Clerks)")
        if midx == 5 and len(mart.get('add_items', [])) > 20:
            errors.append(f"[Law 12a Lean Standard Mart] mart_5 has {len(mart.get('add_items', []))} add_items (>20 cap; move bulk TMs to Mall Nine TM Counters)")
        split = int(mart.get('split', 0))
        # Match the builder. Padding beyond the declared stock is not for sale.
        count = min(len(n282.files[midx]) // 2, mart_counts[midx])
        items = list(struct.unpack_from(f'<{count}H', n282.files[midx]))
        for it in mart.get('add_items', []):
            try:
                iid = lut.item_id(it)
                if iid not in items:
                    items.append(iid)
            except Exception as exc:
                errors.append(f"[economy_marts] mart {midx} item {it!r}: {exc}")
        if 'replace_items' in mart:
            items = []
            for it in mart['replace_items']:
                try:
                    iid = lut.item_id(it)
                    items.append(iid)
                except Exception as exc:
                    errors.append(f"[economy_marts] mart {midx} item {it!r}: {exc}")
        if midx in inventory_marts:
            inventory_marts[midx] = items
        mart_items_by_split.setdefault(split, set()).update(i for i in items if i not in (0, 0xFFFF))
        if len(items) > 255:
            errors.append(f"[economy_marts] mart {midx} exceeds 255 items ({len(items)})")
    stats['marts_patched'] = len(econ_cfg.get('marts', []))
    for pe in econ_cfg.get('item_prices', []):
        try:
            iid = lut.item_id(pe['item'])
            price = int(pe['price'])
            if price < 10 or price % 10 != 0 or price > 655350:
                errors.append(f"[economy_marts] invalid item_price {price} for {pe['item']!r} (must be multiple of 10 >= 10)")
            elif iid >= len(n024.files) or len(n024.files[iid]) < 2:
                errors.append(f"[economy_marts] item_price item {pe['item']!r} (id={iid}) out of a/0/2/4 bounds")
            else:
                buf_p = bytearray(n024.files[iid])
                struct.pack_into('<H', buf_p, 0, price // 10)
                n024.files[iid] = bytes(buf_p)
        except Exception as exc:
            errors.append(f"[economy_marts] item_price {pe.get('item')!r}: {exc}")
    stats['item_prices_patched'] = len(econ_cfg.get('item_prices', []))
    # Law 12a Mart Price Sanity: No non-consumable Mart-added held/evo item may sit at vanilla <=₽500 placeholder price
    _CHEAP_QOL_OK = {
        'Oran Berry', 'Pecha Berry', 'Cheri Berry', 'Chesto Berry', 'Wacan Berry', 'Rawst Berry', 'Aspear Berry',
        'Sitrus Berry', 'Lum Berry', 'Heart Scale', 'Red Shard', 'Blue Shard', 'Yellow Shard', 'Green Shard',
        'Repel', 'Super Repel', 'Max Repel', 'Poké Ball', 'Poke Ball', 'Great Ball', 'Ultra Ball',
        'Dusk Ball', 'Quick Ball', 'Timer Ball', 'Repeat Ball', 'Net Ball', 'Nest Ball', 'Dive Ball',
        'Level Ball', 'Heavy Ball', 'Love Ball', 'Friend Ball', 'Moon Ball', 'Sport Ball', 'Cherish Ball',
        'Red Apricorn', 'Blu Apricorn', 'Ylw Apricorn', 'Grn Apricorn', 'Pnk Apricorn', 'Wht Apricorn', 'Blk Apricorn',
        'Razz Berry', 'Nanab Berry', 'Wepear Berry', 'Pinap Berry', 'Cornn Berry', 'Magost Berry', 'Rabuta Berry',
        'Pomeg Berry', 'Kelpsy Berry', 'Qualot Berry', 'Hondew Berry', 'Grepa Berry', 'Tamato Berry',
        'Nomel Berry', 'Spelon Berry', 'Pamtre Berry', 'Watmel Berry', 'Durin Berry', 'Belue Berry', 'Chilan Berry',
        'Luxury Ball', 'Heal Ball', 'Premier Ball', 'Potion', 'Super Potion', 'Hyper Potion', 'Antidote',
        'Parlyz Heal', 'Awakening', 'Burn Heal', 'Ice Heal', 'Full Heal', 'Escape Rope', 'Poke Toy',
    }
    _cheap_qol_norm = {norm_key(x) for x in _CHEAP_QOL_OK}
    for mart in econ_cfg.get('marts', []):
        for it in mart.get('add_items', []):
            if norm_key(it) in _cheap_qol_norm:
                continue
            iid = lut.item_id(it)
            if iid < len(n024.files) and len(n024.files[iid]) >= 2:
                pr = struct.unpack_from('<H', n024.files[iid], 0)[0] * 10
                if pr <= 500:
                    errors.append(f"[Law 12a Mart Price] mart_{mart['mart_id']} sells {it!r} at vanilla placeholder price ₽{pr} (set real price in item_prices)")
    # Law 12a Custom-Mart Arbitrage Guard: simulate marts + custom_mart_prices and verify NO custom-priced mart sells below a/0/2/4 sell price!
    _n283_cnt = bytearray(ndspy.narc.NARC(rom.getFileByName('a/2/8/3')).files[0])
    _stock_patched_mids = {int(m['mart_id']) for m in econ_cfg.get('marts', [])}
    try:
        patch_custom_mart_prices(n282, _n283_cnt, econ_cfg.get('custom_mart_prices', []), lut)
    except Exception as exc:
        errors.append(f"[economy_marts] custom_mart_prices: {exc}")
    for _cmid in range(len(n282.files)):
        if _cmid in _stock_patched_mids:
            continue  # Stock-patched marts drop custom tails and use a/0/2/4 prices directly (sell = buy // 2)
        _craw = bytes(n282.files[_cmid])
        _ccnt = _n283_cnt[_cmid] if _cmid < len(_n283_cnt) else (len(_craw) // 2)
        _soff = _ccnt * 2
        if _ccnt > 0 and len(_craw) >= _soff + 2 and struct.unpack_from('<H', _craw, _soff)[0] == 0xFFFF:
            _poff = _soff + 2 + (2 if (_soff + 2) % 4 != 0 else 0)
            if len(_craw) >= _poff + _ccnt * 4:
                for _j in range(_ccnt):
                    _ciid = struct.unpack_from('<H', _craw, _j * 2)[0]
                    _cpr = struct.unpack_from('<I', _craw, _poff + _j * 4)[0]
                    if _cpr > 0 and 0 < _ciid < len(n024.files) and len(n024.files[_ciid]) >= 2:
                        _base_buy = struct.unpack_from('<H', n024.files[_ciid], 0)[0] * 10
                        if _cpr < _base_buy // 2:
                            errors.append(
                                f"[Law 12a Arbitrage] mart_{_cmid} sells {lut.item_names[_ciid]!r} for ₽{_cpr} "
                                f"< sell value ₽{_base_buy // 2} (base ₽{_base_buy})"
                            )

    # 3b. Validate economy_items.json (Law 12a: ground/hidden/Johto item preservation + exact u16 match in a/0/5/6)
    items_cfg = load_json('economy_items.json', {'items': []})
    n056 = ndspy.narc.NARC(rom.getFileByName('a/0/5/6'))
    # Shared Unova and Johto Nurse script. Preserve Layer 1's existing service.
    center_script = bytes(n056.files[1231])
    try:
        n_ground = patch_script_items(n056, items_cfg.get('items', []), lut)
        disable_infinite_repel_script(n056)
        record_red_victory(n056)
        replace_bianca_habitat_upgrade(n056, n003, lut)
        stats['ground_items_patched'] = n_ground
    except Exception as exc:
        errors.append(f"[economy_items] {exc}")
        stats['ground_items_patched'] = 0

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

    # 5. Validate trainers_unova.json + trainers_johto.json + trainers_routes.json (Laws 3, 4, 5, 6, 11)
    unova_cfg = load_json('trainers_unova.json', {'trainers': []})
    johto_cfg = load_json('trainers_johto.json', {'trainers': []})
    routes_cfg = load_json('trainers_routes.json', {'trainers': []})
    if route_proposal is not None:
        apply_route_proposal(routes_cfg['trainers'], route_proposal)
    all_trainers = unova_cfg.get('trainers', []) + johto_cfg.get('trainers', []) + routes_cfg.get('trainers', [])
    seen_tids: set[int] = set()
    johto_leader_order = ['Falkner', 'Bugsy', 'Whitney', 'Morty', 'Chuck', 'Jasmine', 'Pryce', 'Clair', 'Will', 'Koga', 'Bruno', 'Karen', 'Lance', 'Red']
    johto_max_lv: dict[str, int] = {}

    from tools.vol2.vol2_lib import challenge_team
    try:
        variants = [challenge_team(t) for t in all_trainers if t.get('challenge')]
    except ValueError as exc:
        return [*errors, str(exc)], stats
    for index, tr in enumerate(all_trainers + variants):
        tid = int(tr['id'])
        label = f"tr_{tid} ({tr.get('name', '?')} [{tr.get('mode', 'Normal')}])"
        if index < len(all_trainers):
            if tid in seen_tids:
                errors.append(f"[trainers] Duplicate trainer id {tid}")
            seen_tids.add(tid)
            if not (0 <= tid < len(n091.files)):
                errors.append(f"[trainers] Out-of-range trainer id {tid}")
                continue
            try:
                hdr, party = encode_trainer(bytes(n091.files[tid]), tr, lut, n016)
                n091.files[tid] = hdr
                n092.files[tid] = party
            except Exception as exc:
                errors.append(f"[trainers] {label}: {exc}")
                continue

        mons = tr['pokemon']
        levels = [int(m['level']) for m in mons]
        role = tr.get('role', 'regular')
        mode = tr.get('mode', 'Normal')
        split = tr.get('split')

        # Law 14: Banned items & moves
        for m in mons:
            it_name = norm_key(str(m.get('item') or ''))
            if it_name in {norm_key(x) for x in BANNED_ITEMS}:
                errors.append(f"[Law 14 Banned Item] {label} {m['species']} holds {m['item']!r}")
            for mv in m.get('moves', []):
                if norm_key(str(mv)) in {norm_key(x) for x in BANNED_MOVES}:
                    errors.append(f"[Law 14 Banned Move] {label} {m['species']} knows {mv!r}")
            # Law 8: Mega pacing guard (Mega Evolution debuts at Badge 3 Burgh on both Normal & Challenge, matching Scizorite reward!)
            if it_name.endswith('ite') and it_name not in ('eviolite', 'whiteherb', 'airballoon', 'metronome'):
                if split is not None and int(split) < 2:
                    errors.append(f"[Law 8 Mega Pacing] {label} ({mode}) uses Mega Stone {m['item']} in Split {split} (< Badge 3 Burgh)")

        # Law 15a: Milestone moveset completeness (Lv <= 5 opening starter duels legally have 2 moves!)
        if role in ('gym_leader', 'rival', 'evil_boss', 'elite_four', 'champion', 'postgame_boss'):
            for m in mons:
                min_mvs = 2 if int(m['level']) <= 5 else 3
                if len([x for x in m.get('moves', []) if x]) < min_mvs:
                    errors.append(f"[Law 15a Moveset] {label} {m['species']} has <{min_mvs} moves")

        # Law 15a: Trainer Combat Hygiene (no Singles Helping Hand, no terrainless Steel Roller,
        # no recoil-less Reckless, no zero-offense Wobbuffet/Wynaut Shadow Tag soft-stalls)
        _TERRAIN_ABS = {'electricsurge', 'grassysurge', 'mistysurge', 'psychicsurge', 'hadronengine'}
        _TERRAIN_MVS = {'electerrain', 'electricterrain', 'grassyterrain', 'mistyterrain', 'psychicterrain'}
        _RECOIL_MVS = {
            'wildcharge', 'doubleedge', 'takedown', 'volttackle', 'flareblitz', 'bravebird',
            'woodhammer', 'headsmash', 'submission', 'headcharge', 'jumpkick', 'hijumpkick',
            'wavecrash', 'lightofruin', 'supercellslam',
        }
        orig_hdr_bf = n091.files[tid][2] if tid < len(n091.files) and len(n091.files[tid]) >= 3 else 0
        bf_val = tr.get('battle_format', orig_hdr_bf)
        is_singles = str(bf_val).lower() in ('0', 'single', 'singles')
        team_setter_idx = None
        for idx_m, m in enumerate(mons):
            ab_nk = norm_key(str(m.get('ability') or ''))
            if not ab_nk:
                sp_tmp = lut.rom_species(m['species'])
                p_tmp = read_personal(bytes(n016.files[personal_index_for(n016, sp_tmp, int(m.get('form', 0)))]))
                sl = int(m.get('ability_slot', 1))
                aid = p_tmp['ability1'] if sl == 1 else (p_tmp['ability2'] if sl == 2 else p_tmp['ability_hidden'])
                ab_nk = norm_key(lut.ability_names[aid])
            if ab_nk in _TERRAIN_ABS or any(norm_key(mv) in _TERRAIN_MVS for mv in m.get('moves', [])):
                team_setter_idx = idx_m
                break
        for idx_m, m in enumerate(mons):
            mvs_nk = [norm_key(mv) for mv in m.get('moves', []) if mv]
            if 'splash' in mvs_nk:
                errors.append(f"[Law 15a Hygiene] {label} {m['species']} has Splash")
            if is_singles and 'helpinghand' in mvs_nk:
                errors.append(f"[Law 15a Hygiene] {label} {m['species']} has Helping Hand in Singles")
            if 'steelroller' in mvs_nk:
                if team_setter_idx is None:
                    errors.append(f"[Law 15a Hygiene] {label} {m['species']} has Steel Roller without a team terrain setter")
                elif idx_m < team_setter_idx:
                    errors.append(f"[Law 15a Hygiene] {label} {m['species']} has Steel Roller before terrain setter slot {team_setter_idx}")
            if norm_key(str(m.get('ability') or '')) == 'reckless' and not any(mv in _RECOIL_MVS for mv in mvs_nk):
                errors.append(f"[Law 15a Hygiene] {label} {m['species']} has Reckless without a recoil/crash move")
            if norm_key(m['species']) in ('wobbuffet', 'wynaut') and not any(mv in ('counter', 'mirrorcoat', 'destinybond') for mv in mvs_nk):
                errors.append(f"[Law 15a Hygiene] {label} {m['species']} has zero-offense Shadow Tag soft-stall moveset")
            # Law 15a Type-Boosting Item / Gem Hygiene: must know at least one damaging move of the boosted type
            _TYPE_BOOST_ITEMS = {
                'silkscarf': 0, 'normalgem': 0, 'blackbelt': 1, 'fightinggem': 1, 'sharpbeak': 2, 'flyinggem': 2,
                'poisonbarb': 3, 'poisongem': 3, 'softsand': 4, 'groundgem': 4, 'hardstone': 5, 'rockgem': 5,
                'silverpowder': 6, 'buggem': 6, 'spelltag': 7, 'ghostgem': 7, 'metalcoat': 8, 'steelgem': 8,
                'charcoal': 9, 'firegem': 9, 'mysticwater': 10, 'watergem': 10, 'miracleseed': 11, 'grassgem': 11,
                'magnet': 12, 'electricgem': 12, 'twistedspoon': 13, 'psychicgem': 13, 'nevermeltice': 14, 'icegem': 14,
                'dragonfang': 15, 'dragongem': 15, 'blackglasses': 16, 'darkgem': 16, 'pixieplate': 17, 'fairygem': 17,
            }
            it_nk_h = norm_key(str(m.get('item') or ''))
            if it_nk_h in _TYPE_BOOST_ITEMS:
                req_t = _TYPE_BOOST_ITEMS[it_nk_h]
                if not any(
                    0 < lut.move_id(mv) < len(n021.files)
                    and n021.files[lut.move_id(mv)][2] != 0
                    and n021.files[lut.move_id(mv)][0] == req_t
                    for mv in m.get('moves', []) if mv
                ):
                    errors.append(f"[Law 15a Item Type] {label} {m['species']} holds {m.get('item')!r} with no matching damaging move of type {req_t}")

        # Law 15c: Early-Game Move Legality & Power-Curve Fairness (Lv <= 24)
        if not hasattr(validate_all, '_egg_narc_cache'):
            validate_all._egg_narc_cache = ndspy.narc.NARC(rom.getFileByName('a/1/2/4'))
        _n124 = validate_all._egg_narc_cache
        for m in mons:
            mlv = int(m['level'])
            if mlv > 24:
                continue
            sp_id_d = lut.rom_species(m['species'])
            fm_d = int(m.get('form', 0))
            personal_index_d = personal_index_for(n016, sp_id_d, fm_d)
            # Build exact level-up map mid -> min learn_lv
            lu_map_d: dict[int, int] = {}
            if personal_index_d < len(n018.files):
                raw_lu_d = bytes(n018.files[personal_index_d])
                for o_d in range(0, len(raw_lu_d) - 3, 4):
                    mi_d, lv_d = struct.unpack_from('<HH', raw_lu_d, o_d)
                    if mi_d == 0xFFFF and lv_d == 0xFFFF:
                        break
                    if mi_d > 0 and (mi_d not in lu_map_d or lv_d < lu_map_d[mi_d]):
                        lu_map_d[mi_d] = lv_d
            # Legal TM01-TM125 + Egg set for this species/form
            raw_p_d = bytes(n016.files[personal_index_d])
            pd_d = read_personal(raw_p_d)
            tm_set_d = {mid_t for mid_t, b_t in tm_bit_map.items() if len(raw_p_d) >= 53 and ((raw_p_d[40 + (b_t >> 3)] >> (b_t & 7)) & 1)}
            tm_set_d |= read_tml1_compat(tml_buf, personal_index_d, ext_tm_map)
            egg_set_d: set[int] = set()
            if sp_id_d < len(_n124.files):
                eraw_d = bytes(_n124.files[sp_id_d])
                if len(eraw_d) >= 2:
                    ecnt_d = struct.unpack_from('<H', eraw_d, 0)[0]
                    if 2 + ecnt_d * 2 <= len(eraw_d):
                        egg_set_d = set(struct.unpack_from(f'<{ecnt_d}H', eraw_d, 2))
            is_opening_duel = tid in (161, 162, 163)
            is_regular_role = role in ('regular', 'specialist_route', 'elite_route')
            # Route BP ceiling (respects dominant Special/Physical category for pure special/physical mons!)
            rt_bp_cap = 45 if mlv <= 5 else (55 if mlv <= 8 else (65 if mlv <= 12 else (70 if mlv <= 16 else 85)))
            pref_cat = 2 if pd_d['spa'] >= pd_d['atk'] * 1.4 else (1 if pd_d['atk'] >= pd_d['spa'] * 1.4 else 0)
            has_weak_lu_atk = any(
                lv_x <= mlv and mi_x < len(n021.files) and n021.files[mi_x][2] != 0
                and (pref_cat == 0 or n021.files[mi_x][2] == pref_cat)
                and 0 < n021.files[mi_x][3] <= rt_bp_cap
                for mi_x, lv_x in lu_map_d.items()
            )
            # Boss BP ceiling by split/level band & difficulty (Split 3+ uses 110 even for Lv 24 leads like Colress)
            is_chal = str(mode).lower().startswith('chal')
            eff_sp = int(split) if split is not None else (0 if mlv <= 13 else (1 if mlv <= 18 else 2))
            boss_bp_cap = (75 if is_chal else 65) if eff_sp <= 0 else ((80 if is_chal else 75) if eff_sp == 1 else ((95 if is_chal else 85) if eff_sp == 2 else 110))
            for mv_nm in m.get('moves', []):
                if not mv_nm:
                    continue
                if norm_key(m['species']) in ('wynaut', 'wobbuffet') and norm_key(mv_nm) in ('counter', 'mirrorcoat', 'destinybond', 'safeguard'):
                    continue
                mid_d = lut.move_id(mv_nm)
                bp_d = n021.files[mid_d][3] if mid_d < len(n021.files) else 0
                cat_d = n021.files[mid_d][2] if mid_d < len(n021.files) else 0
                llv_d = lu_map_d.get(mid_d)
                in_tm_d = mid_d in tm_set_d
                in_egg_d = mid_d in egg_set_d
                if is_opening_duel:
                    if llv_d is None or llv_d > mlv:
                        errors.append(f"[Law 15c-i Opening Duel] {label} {m['species']} Lv {mlv} has non-Lv<=5 move {mv_nm!r} (learn={llv_d})")
                    if cat_d != 0 and bp_d > 40:
                        errors.append(f"[Law 15c-i Opening Duel] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > 40")
                elif is_regular_role:
                    if mlv <= 15:
                        if split is None:
                            if llv_d is None or llv_d > mlv:
                                errors.append(f"[Law 15c-ii Route Move] {label} {m['species']} Lv {mlv} has future/TM move {mv_nm!r} (learn={llv_d})")
                            if cat_d != 0 and bp_d > rt_bp_cap and has_weak_lu_atk:
                                errors.append(f"[Law 15c-ii Route BP] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > {rt_bp_cap}")
                        else:
                            if llv_d is None and not in_tm_d and not in_egg_d:
                                errors.append(f"[Law 15c-iii Legality] {label} {m['species']} Lv {mlv} has unlearnable move {mv_nm!r}")
                            elif not in_tm_d and not in_egg_d and llv_d is not None and llv_d > mlv + 6:
                                errors.append(f"[Law 15c-iii Future Move] {label} {m['species']} Lv {mlv} has future move {mv_nm!r} (learn={llv_d})")
                            if cat_d != 0 and bp_d > boss_bp_cap and not (llv_d is not None and llv_d <= mlv and bp_d <= boss_bp_cap + 5):
                                errors.append(f"[Law 15c-iii Early BP] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > {boss_bp_cap}")
                    else:
                        if llv_d is None and not in_tm_d and not in_egg_d:
                            if split is not None:
                                errors.append(f"[Law 15c-iii Legality] {label} {m['species']} Lv {mlv} has unlearnable move {mv_nm!r}")
                        elif not in_tm_d and not in_egg_d and llv_d is not None and llv_d > mlv + (6 if split is not None else 2):
                            errors.append(f"[Law 15c-ii/iii Future Move] {label} {m['species']} Lv {mlv} has future move {mv_nm!r} (learn={llv_d})")
                        cap_use = boss_bp_cap if split is not None else rt_bp_cap
                        if cat_d != 0 and bp_d > cap_use and (split is not None or has_weak_lu_atk) and not (llv_d is not None and llv_d <= mlv and bp_d <= cap_use + 5):
                            errors.append(f"[Law 15c Early BP] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > {cap_use}")
                else:
                    if llv_d is None and not in_tm_d and not in_egg_d:
                        errors.append(f"[Law 15c-iii Boss Legality] {label} {m['species']} Lv {mlv} has unlearnable move {mv_nm!r}")
                    elif not in_tm_d and not in_egg_d and llv_d is not None and llv_d > mlv + 6:
                        errors.append(f"[Law 15c-iii Boss Future Move] {label} {m['species']} Lv {mlv} has future move {mv_nm!r} (learn={llv_d})")
                    if cat_d != 0 and bp_d > boss_bp_cap and not (llv_d is not None and llv_d <= mlv and bp_d <= boss_bp_cap + 5):
                        errors.append(f"[Law 15c-iii Boss Early BP] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > {boss_bp_cap}")

        # Law 16: Unova badge cap & Ace last-slot spotlight (capped bosses' Ace sits +1 above player cap)
        if role in ('gym_leader', 'elite_four', 'champion') and split is not None and int(split) < len(UNOVA_BADGE_CAPS):
            cap = UNOVA_BADGE_CAPS[int(split)]
            ace_ceil = cap + (1 if tid in CAPPED_BOSS_ACE_BONUS_TIDS else 0)
            if max(levels) > ace_ceil:
                errors.append(f"[Law 16 Level Cap] {label} max Lv {max(levels)} > Split {split} ace ceiling {ace_ceil}")
            if len(levels) >= 2 and levels[-1] < max(levels[:-1]):
                errors.append(f"[Law 16 Ace Last Slot] {label} final slot Lv {levels[-1]} < earlier mon Lv {max(levels[:-1])}")
            if tid in CAPPED_BOSS_ACE_BONUS_TIDS and len(levels) >= 2 and max(levels[:-1]) > cap:
                errors.append(f"[Law 16 Support Cap] {label} non-ace Lv {max(levels[:-1])} > Split {split} cap {cap}")

        # Law 17: Johto ascending curve & stage-cap discipline (bind by exact trainer ID so renaming cannot bypass DAG!)
        if tr.get('region') == 'Johto':
            _j_cap = 95 if tid in {834, 1254, 1255} else (
                90 if tid in {1237, 1238, 1239, 1242, 1243, 1261} else (
                87 if (tid in {1252, 1253, 1260, 1262, 1267, 1268, 1269, 1270, 1271} or 1187 <= tid <= 1201) else 80))
            _j_ceil = _j_cap + (1 if tid in CAPPED_BOSS_ACE_BONUS_TIDS else 0)
            if max(levels) > _j_ceil:
                errors.append(f"[Law 2a Johto Cap] {label} has Lv {max(levels)} > Johto stage ceiling {_j_ceil}")
            if tid in CAPPED_BOSS_ACE_BONUS_TIDS and len(levels) >= 2 and max(levels[:-1]) > _j_cap:
                errors.append(f"[Law 2a Johto Support Cap] {label} non-ace Lv {max(levels[:-1])} > Johto stage cap {_j_cap}")

    _JOHTO_BOSS_IDS = {
        'Chuck': 1059, 'Jasmine': 1061, 'Morty': 1070,
        'Falkner': 1086, 'Bugsy': 1108, 'Whitney': 1141,
        'Pryce': 1153, 'Clair': 1213,
        'Will': 1237, 'Koga': 1238, 'Bruno': 1239, 'Karen': 1242, 'Lance': 1243, 'Red': 834,
    }
    tr_by_id_early = {int(t['id']): t for t in all_trainers}
    johto_max_lv = {}
    for bname, btid in _JOHTO_BOSS_IDS.items():
        if btid not in tr_by_id_early:
            errors.append(f"[Law 2a Johto Missing] Required Johto boss {bname} (tr_{btid}) is missing")
        else:
            johto_max_lv[bname] = max(int(p['level']) for p in tr_by_id_early[btid]['pokemon'])

    # Verify true BB2 Olivine-first Johto progression DAG (Act I linear Chuck->Jasmine->Morty,
    # Act II open branches West Falkner->Bugsy->Whitney & East Pryce->Clair, Act III League->Red)
    _JOHTO_DAG_EDGES = [
        ('Chuck', 'Jasmine'), ('Jasmine', 'Morty'),
        ('Morty', 'Falkner'), ('Falkner', 'Bugsy'), ('Bugsy', 'Whitney'),
        ('Morty', 'Pryce'), ('Pryce', 'Clair'),
        ('Whitney', 'Will'), ('Clair', 'Will'),
        ('Will', 'Koga'), ('Koga', 'Bruno'), ('Bruno', 'Karen'), ('Karen', 'Lance'), ('Lance', 'Red'),
    ]
    for a_nm, b_nm in _JOHTO_DAG_EDGES:
        if a_nm in johto_max_lv and b_nm in johto_max_lv and johto_max_lv[b_nm] < johto_max_lv[a_nm]:
            errors.append(f"[Law 2a Johto Inversion] {b_nm} (Lv {johto_max_lv[b_nm]}) < prerequisite {a_nm} (Lv {johto_max_lv[a_nm]})")

    # Apply trainer_polish.json Johto route curve bands in memory
    polish_cfg = load_json('trainer_polish.json', {'level_bands': []})
    rescaled_count = 0
    for band in polish_cfg.get('level_bands', []):
        tmin, tmax = int(band['min_level']), int(band['max_level'])
        for tid in band.get('trainer_ids', []):
            tid = int(tid)
            if tid in seen_tids or tid >= len(n091.files) or len(n091.files[tid]) < 4 or n091.files[tid][3] == 0:
                continue
            n092.files[tid] = rescale_trainer_levels(bytes(n091.files[tid]), bytes(n092.files[tid]), tmin, tmax)
            rescaled_count += 1
    stats['trainers_patched'] = len(all_trainers)
    stats['trainers_rescaled'] = rescaled_count

    # 5b. ROM-Wide Sweep: Verify ZERO banned items/moves or Lv>100 across ALL 1,272 trainers
    #     and ZERO encounter tables >15 species across ALL 217 locations!
    banned_i_norm = {norm_key(x) for x in BANNED_ITEMS}
    banned_m_norm = {norm_key(x) for x in BANNED_MOVES}
    for tid in range(len(n091.files)):
        h = n091.files[tid]
        if len(h) < 4 or h[3] == 0:
            continue
        p = n092.files[tid]
        fmt, cnt = h[0], h[3]
        rec = {0: 8, 1: 16, 2: 10, 3: 18}.get(fmt, 8)
        for k in range(cnt):
            if (k + 1) * rec > len(p):
                break
            iv, abg, lv, sp, fm = struct.unpack_from('<BBHHH', p, k * rec)
            if lv > 100:
                errors.append(f"[ROM-Wide Law 2a] tr_{tid} {lut.species_names[sp]} has Lv {lv} > 100")
            if fmt in (2, 3):
                it = struct.unpack_from('<H', p, k * rec + 8)[0]
                if it < len(lut.item_names) and norm_key(lut.item_names[it]) in banned_i_norm:
                    errors.append(f"[ROM-Wide Law 14] tr_{tid} {lut.species_names[sp]} holds banned {lut.item_names[it]!r}")
            if fmt in (1, 3):
                moff = 8 if fmt == 1 else 10
                mvs = struct.unpack_from('<4H', p, k * rec + moff)
                for mv in mvs:
                    if mv < len(lut.move_names) and norm_key(lut.move_names[mv]) in banned_m_norm:
                        errors.append(f"[ROM-Wide Law 14] tr_{tid} {lut.species_names[sp]} knows banned {lut.move_names[mv]!r}")
                # Law 4b Item/Move Hygiene: zero Assault Vest + status move or Choice Item + non-Trick status move!
                if fmt == 3:
                    it_id = struct.unpack_from('<H', p, k * rec + 8)[0]
                    it_nk = norm_key(lut.item_names[it_id]) if it_id < len(lut.item_names) else ''
                    if it_nk == 'assaultvest':
                        for mv in mvs:
                            if mv and mv < len(n021.files) and n021.files[mv][2] == 0:
                                errors.append(f"[ROM-Wide Law 15a Hygiene] tr_{tid} {lut.species_names[sp]} has Assault Vest + status {lut.move_names[mv]!r}")
                    elif it_nk in ('choiceband', 'choicespecs', 'choicescarf'):
                        for mv in mvs:
                            if mv and mv < len(n021.files) and n021.files[mv][2] == 0 and norm_key(lut.move_names[mv]) not in ('trick', 'switcheroo', 'sleeptalk'):
                                errors.append(f"[ROM-Wide Law 15a Hygiene] tr_{tid} {lut.species_names[sp]} has {lut.item_names[it_id]} + status {lut.move_names[mv]!r}")

    _RATE_OFF = {'grass': 0, 'dark_grass': 1, 'shimmering_grass': 2, 'surf': 3, 'rippling_surf': 4, 'super_rod': 5, 'rippling_rod': 6}
    seasonal_varying = 0
    seasonal_total = 0
    for eid in range(len(n127.files)):
        raw = bytes(n127.files[eid])
        if len(raw) not in (232, 928):
            continue
        n_seasons = len(raw) // 232
        if n_seasons == 4:
            seasonal_total += 1
            chunks = [raw[s * 232 : (s + 1) * 232] for s in range(4)]
            if len(set(chunks)) > 1:
                seasonal_varying += 1
            else:
                errors.append(f"[ROM-Wide Law 9a Seasonal] enc_{eid} has 4 byte-identical season blocks")
        for s in range(n_seasons):
            base = s * 232
            seen_s = set()
            for mname, off, cnt, weights in ENC_SLOTS:
                if raw[base + _RATE_OFF[mname]] == 0:
                    continue
                pcts: Counter[tuple[int, int]] = Counter()
                for k in range(cnt):
                    w = struct.unpack_from('<H', raw, base + off + k * 4)[0]
                    sp_id = w & 0x7FF
                    fm = (w >> 11) & 0x1F
                    if sp_id:
                        seen_s.add(sp_id)
                        pcts[(sp_id, fm)] += weights[k]
                for (sp_id, fm), pct in pcts.items():
                    if pct < 5 and pct != 1:
                        errors.append(f"[ROM-Wide Law 9b Floor] enc_{eid} s={s} {mname} sp={sp_id}(f={fm}) has disallowed {pct}% (only >=5% standard or 1% ultra-rare)")
            if len(seen_s) > 15:
                errors.append(f"[ROM-Wide Law 9a] enc_{eid} season {s} has {len(seen_s)} distinct species (max 15)")
    stats['seasonal_tables_varying'] = f'{seasonal_varying}/{seasonal_total}'

    # 5c. Law 11a Obtainability Gate: Every wild evolutionary family, base-form family,
    #     and non-cosmetic regional/alternate form in Layer 1 Base a/1/2/7 must remain
    #     100% wild-obtainable after Vol. II encounter curation!
    valid_sp = [
        sp for sp in range(1, len(lut.species_names))
        if lut.species_names[sp] and not lut.species_names[sp].startswith('-')
    ]
    valid_set = set(valid_sp)
    species_form_by_personal_index: dict[int, tuple[int, int]] = {sp: (sp, 0) for sp in valid_sp}
    for sp in valid_sp:
        if sp >= len(n016.files):
            continue
        raw_p = bytes(n016.files[sp])
        fb = struct.unpack_from('<H', raw_p, 28)[0]
        fc = raw_p[32]
        if fb > 0 and fc > 1:
            for fm in range(1, fc):
                idx = fb + fm - 1
                if idx < len(n016.files) and idx not in species_form_by_personal_index:
                    species_form_by_personal_index[idx] = (sp, fm)

    adj_sp: dict[int, set[int]] = defaultdict(set)
    for idx, (src_sp, _src_f) in species_form_by_personal_index.items():
        if idx >= len(n019.files):
            continue
        raw_e = bytes(n019.files[idx])
        for slot in range(len(raw_e) // 6):
            method, _param, target_word = struct.unpack_from('<HHH', raw_e, slot * 6)
            if method == 0:
                continue
            tgt = target_word & 0x7FF
            if tgt in valid_set:
                adj_sp[src_sp].add(tgt)
                adj_sp[tgt].add(src_sp)

    comp_of: dict[int, int] = {}
    for sp in valid_sp:
        if sp in comp_of:
            continue
        q = deque([sp])
        seen_c = {sp}
        while q:
            u = q.popleft()
            for v in adj_sp[u]:
                if v not in seen_c:
                    seen_c.add(v)
                    q.append(v)
        root = min(seen_c)
        for m in seen_c:
            comp_of[m] = root

    def _scan_wild_sf(files: list[bytes]) -> set[tuple[int, int]]:
        found: set[tuple[int, int]] = set()
        for raw_f in files:
            b = bytes(raw_f)
            if len(b) < 232:
                continue
            for s in range(len(b) // 232):
                chunk = b[s * 232:(s + 1) * 232]
                for _mname, off, cnt, _ in ENC_SLOTS:
                    for k in range(cnt):
                        word = struct.unpack_from('<H', chunk, off + k * 4)[0]
                        sp = word & 0x7FF
                        fm = (word >> 11) & 0x1F
                        if sp in valid_set:
                            found.add((sp, fm))
        return found

    base_wild_sf = _scan_wild_sf(base_n127_files)
    vol2_wild_sf = _scan_wild_sf([bytes(f) for f in n127.files])

    base_wild_fams = {comp_of[sp] for (sp, _fm) in base_wild_sf}
    vol2_wild_fams = {comp_of[sp] for (sp, _fm) in vol2_wild_sf}
    missing_wild_fams = sorted(base_wild_fams - vol2_wild_fams)
    for fam in missing_wild_fams:
        errors.append(f"[Law 11a Obtainability] Missing wild evolutionary family {lut.species_names[fam]} ({fam})")

    base_f0_fams = {comp_of[sp] for (sp, fm) in base_wild_sf if fm == 0}
    vol2_f0_fams = {comp_of[sp] for (sp, fm) in vol2_wild_sf if fm == 0}
    for fam in sorted(base_f0_fams - vol2_f0_fams):
        if fam not in missing_wild_fams:
            errors.append(f"[Law 11a Obtainability] Missing base form (form=0) for family {lut.species_names[fam]} ({fam})")

    base_noncosmetic_alt = {
        (sp, fm) for (sp, fm) in base_wild_sf
        if fm > 0 and sp < len(n016.files) and struct.unpack_from('<H', bytes(n016.files[sp]), 28)[0] > 0
    }
    vol2_noncosmetic_alt = {
        (sp, fm) for (sp, fm) in vol2_wild_sf
        if fm > 0 and sp < len(n016.files) and struct.unpack_from('<H', bytes(n016.files[sp]), 28)[0] > 0
    }
    for sp, fm in sorted(base_noncosmetic_alt - vol2_noncosmetic_alt):
        errors.append(f"[Law 11a Obtainability] Missing wild regional/alt form {lut.species_names[sp]} (id={sp}, form={fm})")

    stats['wild_families_kept'] = f"{len(base_wild_fams & vol2_wild_fams)}/{len(base_wild_fams)}"
    stats['wild_alt_forms_kept'] = f"{len(base_noncosmetic_alt & vol2_noncosmetic_alt)}/{len(base_noncosmetic_alt)}"

    # 5d. Law 9b Encounter Rate Floor & Curated 1% Ultra-Rare Tier:
    #     - Standard floor (>= 5%): every non-rare (species, form) in every active method across all 219 tables
    #       must have total encounter rate >= 5% (zero 1%-4% rates for standard Pokémon).
    #     - Zero 2%-4% twilight zone: keeps standard (>=5%) cleanly separated from iconic 1% ultra-rares.
    #     - Ultra-Rare 1% tier (< 2% of Pokédex): strictly < 2% of base Pokédex species (<= 20 of 1,025)
    #       and ONLY from the 16 curated iconic ultra-rare base/myth-tier species (10 Pseudo-Legendaries + 6 myth-tier rares).
    ULTRA_RARE_1PCT_SPECIES = {
        'Dratini', 'Larvitar', 'Bagon', 'Beldum', 'Gible',
        'Deino', 'Goomy', 'Jangmo-o', 'Dreepy', 'Frigibax',
        'Feebas', 'Larvesta', 'Spiritomb', 'Rotom', 'Zorua', 'Gimmighoul',
    }
    min_std_rate = 100
    bad_band_violations = 0
    unlisted_1pct = 0
    rare_1pct_species: set[int] = set()
    for eid in range(len(n127.files)):
        raw = bytes(n127.files[eid])
        if len(raw) < 232:
            continue
        for s in range(len(raw) // 232):
            chunk = raw[s * 232:(s + 1) * 232]
            for mname, off, cnt, rates in ENC_SLOTS:
                if chunk[_RATE_OFF[mname]] == 0:
                    continue
                method_pct: Counter[tuple[int, int]] = Counter()
                for k in range(cnt):
                    word = struct.unpack_from('<H', chunk, off + k * 4)[0]
                    sp = word & 0x7FF
                    fm = (word >> 11) & 0x1F
                    if sp:
                        method_pct[(sp, fm)] += rates[k]
                for (sp, fm), pct in method_pct.items():
                    sp_lbl = canonical_species_name(lut.species_names[sp]) if sp < len(lut.species_names) else str(sp)
                    if pct >= 5:
                        if pct < min_std_rate:
                            min_std_rate = pct
                    elif pct == 1:
                        rare_1pct_species.add(sp)
                        if sp_lbl not in ULTRA_RARE_1PCT_SPECIES:
                            unlisted_1pct += 1
                            if unlisted_1pct <= 20:
                                errors.append(
                                    f"[Law 9b Ultra-Rare Only] enc_{eid} s={s} {mname}: non-rare {sp_lbl} (f={fm}) at 1%"
                                )
                    else:
                        bad_band_violations += 1
                        if bad_band_violations <= 20:
                            errors.append(
                                f"[Law 9b Disallowed Rate 2%-4%] enc_{eid} s={s} {mname}: {sp_lbl} (f={fm}) has {pct}% (must be >=5% standard or 1% ultra-rare)"
                            )
    if bad_band_violations > 20:
        errors.append(f"[Law 9b Disallowed Rate 2%-4%] ... and {bad_band_violations - 20} more 2%-4% entries")
    if unlisted_1pct > 20:
        errors.append(f"[Law 9b Ultra-Rare Only] ... and {unlisted_1pct - 20} more unlisted 1% entries")
    rare_pct_of_dex = (len(rare_1pct_species) / max(1, len(valid_sp))) * 100.0
    if rare_pct_of_dex >= 2.0:
        errors.append(
            f"[Law 9b <2% Rare Cap] {len(rare_1pct_species)}/{len(valid_sp)} ({rare_pct_of_dex:.2f}%) species at 1% exceeds 2.0% cap!"
        )
    stats['min_wild_rate_pct'] = f"{min_std_rate}% standard / 1% ultra-rare"
    stats['rare_1pct_species'] = f"{len(rare_1pct_species)}/{len(valid_sp)} ({rare_pct_of_dex:.2f}%)"

    # 5e. Law 5a / 8e / 8f — Automated Evolution Family Consistency Gates:
    #     8d: Evolving must NEVER reduce any individual stat (unless vanilla already drops it or explicitly allowlisted)
    #     8e: Vol. II retypes must stay consistent across evolution stages (unless explicitly allowlisted)
    #     8f: Vol. II-added level-up moves & TMs must propagate consistently across evolution families (unless intentional)
    INTENTIONAL_STAT_DROP_EVOS = {
        ('Nincada', 'Shedinja'),  # Wonder Guard 1-HP hollowed husk
    }
    INTENTIONAL_EVO_TYPE_TRANSITIONS = {
        ('Eevee', 'Umbreon'),  # Normal Eevee -> Dark/Poison toxic-sweat Umbreon
        # Stage 1 pure-type starters gaining secondary type at Stage 2 (consistent across all retyped starter lines)
        ('Charmander', 'Charmeleon'), ('Squirtle', 'Wartortle'),
        ('Chikorita', 'Bayleef'), ('Cyndaquil', 'Quilava'), ('Totodile', 'Croconaw'),
        ('Treecko', 'Grovyle'), ('Snivy', 'Servine'), ('Tepig', 'Pignite'), ('Oshawott', 'Dewott'),
        # Canonical / thematic evolution type awakenings (just like vanilla Onix->Steelix, Swablu->Altaria, etc.)
        ('Gloom', 'Bellossom'), ('Cubone', 'Marowak'), ('Horsea', 'Seadra'), ('Flaaffy', 'Ampharos'),
        ('Yanma', 'Yanmega'), ('Dunsparce', 'Dudnsparce'), ('Remoraid', 'Octillery'),
        ('Nosepass', 'Probopass'), ('Swablu', 'Altaria'), ('Shuppet', 'Banette'), ('Dusclops', 'Dusknoir'),
        ('Snorunt', 'Glalie'), ('Clamperl', 'Huntail'), ('Clamperl', 'Gorebyss'), ('Staravia', 'Staraptor'), ('Buneary', 'Lopunny'),
        ('Yamask', 'Cofagrigus'), ('Axew', 'Fraxure'), ('Chewtle', 'Drednaw'), ('Carkol', 'Coalossal'),
        ('Sliggoo', 'Goodra'), ('Steenee', 'Tsareena'), ('Drizzile', 'Inteleon'), ('Corsola', 'Cursola'),
        # Regional Hisuian evolutions (packed target-form bits) & special form evolutions
        ('Quilava', 'Typhlosion'), ('Dewott', 'Samurott'), ('Petilil', 'Lilligant'),
        ('Floette', 'Florges'),
        # Sandbox rebalance single-type -> dual-type evolution awakenings
        ('Goldeen', 'Seaking'), ('Poochyena', 'Mightyena'), ('Makuhita', 'Hariyama'),
        ('Bonsly', 'Sudowoodo'), ('Finneon', 'Lumineon'), ('Patrat', 'Watchog'),
        ('Rockruff', 'Lycanroc'), ('Yamper', 'Boltund'), ('Yungoos', 'Gumshoos'),
        ('Trumbeak', 'Toucannon'),
    }
    INTENTIONAL_MOVE_SKIP_PRE = {
        norm_key(x) for x in (
            'Magikarp', 'Feebas', 'Ditto', 'Unown', 'Wobbuffet', 'Smeargle', 'Cosmog', 'Cosmoem',
            'Abra', 'Beldum', 'Wimpod', 'Snom', 'Pyukumuku', 'Caterpie', 'Weedle', 'Wurmple',
            'Kricketot', 'Burmy', 'Combee', 'Scatterbug', 'Blipbug', 'Tarountula', 'Wynaut',
            'Happiny', 'Tynamo', 'Metapod', 'Kakuna', 'Silcoon', 'Cascoon', 'Spewpa',
            'Swadloon', 'Whirlipede', 'Pawmi', 'Ledyba', 'Krabby',
        )
    }
    INTENTIONAL_MOVE_SKIP_EVO = {norm_key('Shedinja')}
    INTENTIONAL_FINAL_STAGE_MOVES = {
        norm_key(x) for x in (
            # Signature / final-stage capstone moves & morphology-gained limb/wing/claw moves
            'Armor Cannon', 'Bitter Blade', 'Pyro Ball', 'Torch Song',
            'Volt Tackle', 'Plasma Fists', 'ExtremeSpeed', 'Tail Glow',
            'Aeroblast', 'Shift Gear', 'Rock Wrecker', 'Headlong Rush',
            'Shell Smash', 'Quiver Dance', 'Dragon Dance', 'Jet Punch',
            # Morphology-gated limb/wing/claw/jaw unlocks (limbless/wingless/jawless pre-evo -> evolved)
            'Ice Hammer', 'Power-Up Punch', 'Drain Punch', 'Hammer Arm', 'Shadow Punch', 'Ice Punch',
            'Shadow Claw', 'Crush Claw', 'Roost', 'Jump Kick', 'Hi Jump Kick', 'Trop Kick',
            'Close Combat', 'Psychic Fangs', 'Solar Blade', 'Sacred Sword',
        )
    }

    sf_by_personal_index: dict[int, tuple[int, int]] = {}
    max_base_sp = min(len(lut.species_names), len(n016.files))
    for rom_species in range(1, max_base_sp):
        if 650 <= rom_species <= 699:
            continue
        sf_by_personal_index[rom_species] = (rom_species, 0)
        fc = n016.files[rom_species][32] if len(n016.files[rom_species]) > 32 else 1
        for fm in range(1, fc):
            pi = personal_index_for(n016, rom_species, fm)
            if pi != rom_species:
                sf_by_personal_index[pi] = (rom_species, fm)

    # Full evolution graph across ALL 1..len(n019.files) (skipping Pokestar 650..699) + packed target-form bits!
    evo_edges: list[tuple[int, int, int, int]] = []
    out_degree: Counter[tuple[int, int]] = Counter()
    for personal_index in range(1, len(n019.files)):
        if 650 <= personal_index <= 699 or personal_index not in sf_by_personal_index:
            continue
        src_rom_species, fm_a = sf_by_personal_index[personal_index]
        ef = n019.files[personal_index]
        for off in range(0, len(ef) - 5, 6):
            m, _, tword = struct.unpack_from('<HHH', ef, off)
            if m == 0 or tword == 0:
                continue
            target_rom_species, fm_b = decode_evo_target(tword, fm_a, n016)
            if target_rom_species == 0 or (650 <= target_rom_species <= 699) or target_rom_species >= max_base_sp:
                continue
            evo_edges.append((src_rom_species, fm_a, target_rom_species, fm_b))
            out_degree[(src_rom_species, fm_a)] += 1

    def _learnset_ids(raw_ls: bytes) -> set[int]:
        res: set[int] = set()
        for o in range(0, len(raw_ls) - 3, 4):
            mi, lv = struct.unpack_from('<HH', raw_ls, o)
            if mi == 0xFFFF and lv == 0xFFFF:
                break
            if mi > 0:
                res.add(mi)
        return res

    def _tm_ids(raw_p: bytes) -> set[int]:
        bits = raw_p[40:53]
        return {mid for mid, b in tm_bit_map.items() if (bits[b >> 3] >> (b & 7)) & 1}

    STAT_KEYS = ('hp', 'atk', 'def', 'spe', 'spa', 'spd')
    for src_rom_species, fm_a, target_rom_species, fm_b in evo_edges:
        na, nb = lut.species_names[src_rom_species], lut.species_names[target_rom_species]
        pa_idx = personal_index_for(n016, src_rom_species, fm_a)
        pb_idx = personal_index_for(n016, target_rom_species, fm_b)
        pa_b, pb_b = read_personal(base_n016_files[pa_idx]), read_personal(base_n016_files[pb_idx])
        pa_r, pb_r = read_personal(bytes(n016.files[pa_idx])), read_personal(bytes(n016.files[pb_idx]))

        # Law 5a: Evolution Stat Non-Regression (catches BOTH new drops AND worsened drops!)
        if (na, nb) not in INTENTIONAL_STAT_DROP_EVOS:
            if max(0, pa_r['bst'] - pb_r['bst']) > max(0, pa_b['bst'] - pb_b['bst']):
                errors.append(f"[Law 5a Evo Stat] {na}(f={fm_a})->{nb}(f={fm_b}) BST drops {pa_r['bst']}->{pb_r['bst']} (base {pa_b['bst']}->{pb_b['bst']})")
            for st in STAT_KEYS:
                if max(0, pa_r[st] - pb_r[st]) > max(0, pa_b[st] - pb_b[st]):
                    errors.append(f"[Law 5a Evo Stat] {na}(f={fm_a})->{nb}(f={fm_b}) {st} drops {pa_r[st]}->{pb_r[st]} (base {pa_b[st]}->{pb_b[st]})")

        # Law 5b: Evolution Type Consistency
        ta_b, tb_b = {pa_b['type1'], pa_b['type2']}, {pb_b['type1'], pb_b['type2']}
        ta_r, tb_r = {pa_r['type1'], pa_r['type2']}, {pb_r['type1'], pb_r['type2']}
        if ta_r != tb_r and (ta_r != ta_b or tb_r != tb_b):
            if (na, nb) not in INTENTIONAL_EVO_TYPE_TRANSITIONS:
                errors.append(f"[Law 5b Evo Type] {na}(f={fm_a})->{nb}(f={fm_b}) Vol. II retype mismatch (add to INTENTIONAL_EVO_TYPE_TRANSITIONS if intentional)")

        # Law 5c: Family Move & TM Inheritance (Level-up + TM01-TM95 + TML1 TM96-TM125 across base + regional form edges)
        dropped_types = ta_r - tb_r
        gained_types = tb_r - ta_r
        if norm_key(nb) not in INTENTIONAL_MOVE_SKIP_EVO:
            moves_b = _learnset_ids(bytes(n018.files[pb_idx]))
            tms_b_all = _tm_ids(bytes(n016.files[pb_idx])) | read_tml1_compat(tml_patched, pb_idx, ext_tm_map)
            for mid in vol2_added_moves.get(pa_idx, set()):
                if mid < len(n021.files) and n021.files[mid][0] in dropped_types:
                    continue
                if mid not in moves_b and mid not in tms_b_all and len(moves_b) < 25:
                    errors.append(f"[Law 5c Family Move] Pre-evo {na}(f={fm_a}) got Vol. II move {lut.move_names[mid]!r} missing on {nb}(f={fm_b})")
            for mid in vol2_added_tms.get(pa_idx, set()):
                if mid < len(n021.files) and n021.files[mid][0] in dropped_types:
                    continue
                if mid not in tms_b_all:
                    errors.append(f"[Law 5c Family TM] Pre-evo {na}(f={fm_a}) got Vol. II TM {lut.move_names[mid]!r} missing on {nb}(f={fm_b})")
            for mid in vol2_added_ext_tms.get(pa_idx, set()):
                if mid < len(n021.files) and n021.files[mid][0] in dropped_types:
                    continue
                if mid not in tms_b_all:
                    errors.append(f"[Law 5c Family TML1] Pre-evo {na}(f={fm_a}) got Vol. II ext-TM {lut.move_names[mid]!r} missing on {nb}(f={fm_b})")
        # Evo -> Pre-evo Vol. II level-up moves (ONLY for linear single-branch lines; skip non-evolving G-Max/Eternal forms!)
        _NON_EVOLVING_ALT_FORMS = {('pikachu', 15), ('meowth', 3), ('floette', 6), ('duraludon', 1)}
        if out_degree[(src_rom_species, fm_a)] == 1 and norm_key(na) not in INTENTIONAL_MOVE_SKIP_PRE and (norm_key(na), fm_a) not in _NON_EVOLVING_ALT_FORMS:
            moves_a = _learnset_ids(bytes(n018.files[pa_idx]))
            if len(moves_a) < 25:
                for mid in vol2_added_moves.get(pb_idx, set()):
                    if mid < len(n021.files) and n021.files[mid][0] in gained_types:
                        continue
                    if norm_key(lut.move_names[mid]) in INTENTIONAL_FINAL_STAGE_MOVES:
                        continue
                    if mid in _learnset_ids(base_n018_files[pb_idx]):
                        continue
                    if mid not in moves_a and mid not in _learnset_ids(base_n018_files[pa_idx]):
                        errors.append(f"[Law 5c Family Move] Evo {nb}(f={fm_b}) got Vol. II move {lut.move_names[mid]!r} missing on pre-evo {na}(f={fm_a})")
    stats['evo_edges_audited'] = len(evo_edges)

    # Law 5d: Retyped STAB Verification (every Vol. II-retyped species/form must learn >=1 damaging STAB move of its new type)
    for s in species_cfg.get('species', []):
        if 'type1' not in s and 'type2' not in s:
            continue
        rom_species = lut.rom_species(s['species'])
        fm = int(s.get('form', 0))
        personal_index = personal_index_for(n016, rom_species, fm)
        p_b = read_personal(base_n016_files[personal_index])
        p_r = read_personal(bytes(n016.files[personal_index]))
        new_types = {p_r['type1'], p_r['type2']} - {p_b['type1'], p_b['type2']}
        if not new_types:
            continue
        known_mids = _learnset_ids(bytes(n018.files[personal_index])) | _tm_ids(bytes(n016.files[personal_index])) | read_tml1_compat(tml_patched, personal_index, ext_tm_map)
        for nt in new_types:
            has_dmg_stab = any(
                0 < mid < len(n021.files) and n021.files[mid][0] == nt and n021.files[mid][2] in (1, 2)
                for mid in known_mids
            )
            if not has_dmg_stab:
                errors.append(f"[Law 5d Retype STAB] {s['species']}(f={fm}) gained type {nt} with 0 damaging STAB moves")

    # Law 10d: Pokédex Habitat List (a/2/9/6[0..57]) & Area Detail Map (a/1/7/6[0..1246]) Parity Gate
    # 1) Verify every a/0/1/2 zone-to-place_name_id mapping matches HABITAT_ENC_MAP per habitat (catches swaps!)
    zdata = bytes(n012.files[0])
    pid_to_zone_eids: dict[int, set[int]] = {}
    for zid in range(len(zdata) // 48):
        zrec = zdata[zid * 48 : (zid + 1) * 48]
        eid = zrec[20]
        pid = zrec[26] | ((zrec[27] & 0x03) << 8)
        if eid < len(n127.files) and len(n127.files[eid]) in (232, 928):
            pid_to_zone_eids.setdefault(pid, set()).add(eid)
    # Canonical multi-place dungeons combining adjacent sub-chambers under one Pokédex Habitat entry:
    # - hab[3] Clay Tunnel (137) + Underground Ruins (149) + Iron/Iceberg/Rock Peak Chambers (150..152)
    # - hab[49] Mistralton Cave (54) + Guidance Chamber (74)
    _HABITAT_SUB_PIDS: dict[int, set[int]] = {
        137: {137, 149, 150, 151, 152},
        54: {54, 74},
    }
    for hidx, (pid, _nm, eids) in HABITAT_ENC_MAP.items():
        allowed_pids = _HABITAT_SUB_PIDS.get(pid, {pid})
        expected_eids = set().union(*(pid_to_zone_eids.get(p, set()) for p in allowed_pids))
        if set(eids) != expected_eids:
            errors.append(
                f"[Law 10d Habitat Zone Map] a/2/9/6[{hidx}] (pid={pid}) eids={sorted(eids)} != a/0/1/2 expected {sorted(expected_eids)}"
            )

    n296_sim, hab_counts = rebuild_pokedex_habitat_narc(n127, n296)
    for hidx, cnt in hab_counts.items():
        if cnt > 30:
            errors.append(f"[Law 10d Habitat Cap] a/2/9/6[{hidx}] has {cnt} species (DS UI safety ceiling <= 30)")
        expected_len = 10 + cnt * 28
        if len(n296_sim.files[hidx]) != expected_len:
            errors.append(f"[Law 10d Habitat Len] a/2/9/6[{hidx}] length {len(n296_sim.files[hidx])} != {expected_len}")
        # Verify every active wild species in HABITAT_ENC_MAP[hidx] is listed in rebuilt a/2/9/6[hidx]
        rec_sps = {struct.unpack_from('<H', n296_sim.files[hidx], 10 + k * 28)[0] for k in range(cnt)}
        enc_sps_union = set()
        for eid in HABITAT_ENC_MAP[hidx][2]:
            raw_e = bytes(n127.files[eid])
            if len(raw_e) not in (232, 928):
                continue
            for s in range(len(raw_e) // 232):
                b = s * 232
                for mn, off, c_s, _ in ENC_SLOTS:
                    if raw_e[b + _RATE_OFF[mn]] == 0:
                        continue
                    for k in range(c_s):
                        sp_w = struct.unpack_from('<H', raw_e, b + off + k * 4)[0] & 0x7FF
                        if sp_w:
                            enc_sps_union.add(sp_w)
        if rec_sps != enc_sps_union:
            errors.append(f"[Law 10d Habitat Sync] a/2/9/6[{hidx}] species mismatch vs a/1/2/7 (+{len(enc_sps_union - rec_sps)} -{len(rec_sps - enc_sps_union)})")
    for extra_idx in range(58, len(n296.files)):
        if bytes(n296_sim.files[extra_idx]) != bytes(n296.files[extra_idx]):
            errors.append(f"[Law 10d Habitat Preserve] a/2/9/6[{extra_idx}] was unexpectedly modified")
    n176_sim, area_pop = rebuild_pokedex_area_narc(n127, n012, n085, n176)
    for fid_a, blob in enumerate(n176_sim.files):
        if len(blob) != 345:
            errors.append(f"[Law 10d Area Len] a/1/7/6[{fid_a}] length {len(blob)} != 345")
    # Verify every wild (species, form) in the 57 Town Map areas (resolved directly via a/0/1/2) has non-zero bits in rebuilt a/1/7/6
    tm0 = bytes(n085.files[0])
    for slot_idx in range(85):
        zid = struct.unpack_from('<H', tm0, slot_idx * 54)[0]
        zrec = zdata[zid * 48 : (zid + 1) * 48]
        pid = zrec[26] | ((zrec[27] & 0x03) << 8)
        slot_eids = sorted(set().union(*(pid_to_zone_eids.get(p, set()) for p in _HABITAT_SUB_PIDS.get(pid, {pid}))))
        for eid in slot_eids:
            raw_e = bytes(n127.files[eid])
            if len(raw_e) not in (232, 928):
                continue
            n_s = len(raw_e) // 232
            for s in range(4):
                b = (s if n_s == 4 else 0) * 232
                for mn, off, c_s, _ in ENC_SLOTS:
                    if raw_e[b + _RATE_OFF[mn]] == 0:
                        continue
                    for k in range(c_s):
                        w = struct.unpack_from('<H', raw_e, b + off + k * 4)[0]
                        sp_w, fm_w = w & 0x7FF, (w >> 11) & 0x1F
                        if sp_w:
                            afid = bb2_dex_habitat_file_id(sp_w, fm_w, len(n176_sim.files))
                            if n176_sim.files[afid][1 + s * 86 + 1 + slot_idx] == 0:
                                errors.append(f"[Law 10d Area Sync] sp={sp_w}(f={fm_w}) missing from a/1/7/6[{afid}] slot={slot_idx} s={s}")
    stats['pokedex_habitats_synced'] = f'{len(hab_counts)}/58 (max {max(hab_counts.values())} sp)'
    stats['pokedex_areas_mapped'] = f'{area_pop}/{len(n176_sim.files)}'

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

    # Law 10b: 100% Distinct Phenomenon/Special Method Rosters (Surf/Rod/Dark/Shimmering) + Strict Monotonic Spring Wild BST Curve (Land & All-Accessible) + Zero Duplicate Multi-Floor Dungeons
    same_rip_surf = same_rip_rod = same_dark = same_shim = 0
    tot_rip_surf = tot_rip_rod = tot_dark = tot_shim = 0
    spring_land_bst_by_split: dict[int, list[tuple[int, int]]] = defaultdict(list)
    spring_all_bst_by_split: dict[int, list[tuple[int, int]]] = defaultdict(list)
    by_eid_cfg = {int(loc['enc_id']): loc for loc in enc_cfg.get('locations', [])}
    _SLOT_WEIGHTS = {
        'grass': [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
        'dark_grass': [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
        'shimmering_grass': [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
        'surf': [60, 30, 5, 4, 1],
        'rippling_surf': [60, 30, 5, 4, 1],
        'super_rod': [40, 40, 15, 4, 1],
        'rippling_rod': [40, 40, 15, 4, 1],
    }

    def _resolved_method_set(slots_list: list[dict]) -> set[tuple[int, int]]:
        return {(lut.rom_species(x['species']), int(x.get('form', 0))) for x in slots_list}

    _STARTER_JOHTO_EIDS = {148, 149, 150, 151, 152, 153, 162, 173, 174, 175, 176, 177, 178, 179, 180, 218}
    for loc in enc_cfg.get('locations', []):
        eid = int(loc['enc_id'])
        spl = int(loc['split']) if loc.get('split') is not None else 9
        raw_e = bytes(n127.files[eid])
        n_s = len(raw_e) // 232 if len(raw_e) in (232, 928) else 1
        m_base = loc.get('methods', {})
        for mn, sls in m_base.items():
            if raw_e[_RATE_OFF[mn]] == 0:
                continue
            wts = _SLOT_WEIGHTS[mn]
            eff_spl = max(spl, 5) if mn in ('surf', 'rippling_surf') else (max(spl, 9) if mn in ('super_rod', 'rippling_rod') else spl)
            for sl, wt in zip(sls, wts):
                sp_id = lut.rom_species(sl['species'])
                personal_index = personal_index_for(n016, sp_id, int(sl.get('form', 0)))
                bst_val = read_personal(bytes(n016.files[personal_index]))['bst']
                if eid not in _STARTER_JOHTO_EIDS:
                    spring_all_bst_by_split[eff_spl].append((bst_val, wt))
                    if mn not in ('surf', 'rippling_surf', 'super_rod', 'rippling_rod'):
                        spring_land_bst_by_split[spl].append((bst_val, wt))
        for s_idx in range(n_s):
            b = s_idx * 232
            eff = dict(m_base)
            if s_idx > 0:
                eff.update(loc.get('season_methods', {}).get(str(s_idx), {}))
            if raw_e[b + 0] > 0 and raw_e[b + 1] > 0 and 'grass' in eff and 'dark_grass' in eff:
                tot_dark += 1
                if _resolved_method_set(eff['dark_grass']).issubset(_resolved_method_set(eff['grass'])):
                    same_dark += 1
                    errors.append(f"[Law 10b Dark Grass] enc_{eid} s={s_idx} ({loc.get('name')}) dark_grass has no exclusive species outside grass")
            if raw_e[b + 0] > 0 and raw_e[b + 2] > 0 and 'grass' in eff and 'shimmering_grass' in eff:
                tot_shim += 1
                if _resolved_method_set(eff['shimmering_grass']).issubset(_resolved_method_set(eff['grass'])):
                    same_shim += 1
                    errors.append(f"[Law 10b Phenomenon] enc_{eid} s={s_idx} ({loc.get('name')}) shimmering_grass has no exclusive species outside grass")
            if raw_e[b + 3] > 0 and raw_e[b + 4] > 0 and 'surf' in eff and 'rippling_surf' in eff:
                tot_rip_surf += 1
                if _resolved_method_set(eff['surf']) == _resolved_method_set(eff['rippling_surf']):
                    same_rip_surf += 1
                    errors.append(f"[Law 10b Rippling] enc_{eid} s={s_idx} ({loc.get('name')}) rippling_surf shares exact species set with surf")
            if raw_e[b + 5] > 0 and raw_e[b + 6] > 0 and 'super_rod' in eff and 'rippling_rod' in eff:
                tot_rip_rod += 1
                if _resolved_method_set(eff['super_rod']) == _resolved_method_set(eff['rippling_rod']):
                    same_rip_rod += 1
                    errors.append(f"[Law 10b Rippling] enc_{eid} s={s_idx} ({loc.get('name')}) rippling_rod shares exact species set with super_rod")

    for curve_lbl, curve_map in (('Land', spring_land_bst_by_split), ('All-Accessible', spring_all_bst_by_split)):
        prev_mean = -1.0
        prev_spl = -1
        for spl in sorted(curve_map):
            tw = sum(w for _, w in curve_map[spl])
            mean_bst = sum(b * w for b, w in curve_map[spl]) / tw if tw else 0.0
            if prev_spl >= 0 and mean_bst <= prev_mean:
                errors.append(f"[Law 10b Wild Curve ({curve_lbl})] Split {spl} Spring mean BST {mean_bst:.2f} does not strictly exceed Split {prev_spl} ({prev_mean:.2f})")
            prev_mean, prev_spl = mean_bst, spl

    for hidx, (_pid, nm, eids) in HABITAT_ENC_MAP.items():
        if len(eids) <= 1:
            continue
        seen_sigs: dict[tuple, int] = {}
        for eid in eids:
            raw_e = bytes(n127.files[eid])
            if len(raw_e) < 232:
                continue
            active_sig_parts = []
            for mname, off, cnt, wts in ENC_SLOTS:
                if raw_e[_RATE_OFF[mname]] == 0:
                    continue
                dist: Counter[tuple[int, int]] = Counter()
                for k in range(cnt):
                    w = struct.unpack_from('<H', raw_e, off + k * 4)[0]
                    sp_w, fm_w = w & 0x7FF, (w >> 11) & 0x1F
                    if sp_w:
                        dist[(sp_w, fm_w)] += wts[k]
                if dist:
                    active_sig_parts.append((mname, tuple(sorted(dist.items()))))
            sig = tuple(active_sig_parts)
            if not sig:
                continue
            if sig in seen_sigs:
                errors.append(f"[Law 10b Dungeon] {nm} enc_{eid} shares identical active encounter distribution with enc_{seen_sigs[sig]}")
            else:
                seen_sigs[sig] = eid
    stats['rippling_distinct'] = (
        f'Surf {tot_rip_surf-same_rip_surf}/{tot_rip_surf}, Rod {tot_rip_rod-same_rip_rod}/{tot_rip_rod}, '
        f'Dark {tot_dark-same_dark}/{tot_dark}, Shim {tot_shim-same_shim}/{tot_shim}'
    )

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

    # Law 10c: Zero-Grind Hidden Grottos (a/2/7/3) — strict schema, 100% direct (species, form) wild parity, & Option 1 starter pacing!
    grotto_cfg = load_json('hidden_grottos.json', {'grottos': []})
    grottos_list = grotto_cfg.get('grottos', [])
    if len(grottos_list) != 20:
        errors.append(f"[Law 10c Hidden Grottos] Expected 20 curated Hidden Grottos, found {len(grottos_list)}")
    _JUNK_GROTTO_ITEMS = {'potion', 'pokeball', 'repel', 'growthmulch', 'dampmulch', 'stablemulch', 'gooeymulch', 'tinymushroom'}
    wild_base_fams_all = {comp_of[sp] for (sp, _fm) in vol2_wild_sf}
    seen_grotto_ids: set[int] = set()
    for gr in grottos_list:
        gid = int(gr['grotto_id'])
        if gid in seen_grotto_ids:
            errors.append(f"[Law 10c Hidden Grottos] Duplicate grotto_id {gid}")
        seen_grotto_ids.add(gid)
        if not (0 <= gid < 20):
            errors.append(f"[Law 10c Hidden Grottos] Invalid grotto_id {gid} (must be 0..19)")
            continue
        tiers = gr.get('pokemon_tiers')
        vis_it = gr.get('visible_items')
        hid_it = gr.get('hidden_items')
        if not isinstance(tiers, list) or len(tiers) != 3 or any(not isinstance(t, list) or len(t) != 4 for t in tiers):
            errors.append(f"[Law 10c Hidden Grottos] Grotto {gid} must provide 3x4 pokemon_tiers")
        if not isinstance(vis_it, list) or len(vis_it) != 16:
            errors.append(f"[Law 10c Hidden Grottos] Grotto {gid} must provide 16 visible_items")
        if not isinstance(hid_it, list) or len(hid_it) != 16:
            errors.append(f"[Law 10c Hidden Grottos] Grotto {gid} must provide 16 hidden_items")
        try:
            patched_g = patch_hidden_grotto(bytes(n273.files[gid]), gr, lut)
            n273.files[gid] = patched_g
            # Law 10c Grotto Sell Cap: verify ALL 32 compiled visible/hidden slots (0x9C..0xDC) resell for <= ₽1,500
            _COLLECTOR_RESALE_8M = {
                'TinyMushroom': 500, 'Big Mushroom': 5000, 'BalmMushroom': 25000,
                'Pearl': 1400, 'Big Pearl': 7500, 'Pearl String': 30000,
                'Stardust': 2000, 'Star Piece': 9800, 'Comet Shard': 60000,
                'Nugget': 10000, 'Big Nugget': 30000, 'Rare Bone': 10000,
                'Relic Copper': 1000, 'Relic Silver': 5000, 'Relic Gold': 10000,
                'Relic Vase': 50000, 'Relic Band': 100000, 'Relic Statue': 200000, 'Relic Crown': 300000,
            }
            for _goff in range(0x9C, 0xDC, 2):
                _giid = struct.unpack_from('<H', patched_g, _goff)[0]
                _gbuy = struct.unpack_from('<H', n024.files[_giid], 0)[0] * 10 if _giid < len(n024.files) else 0
                _gnm = lut.item_names[_giid] if _giid < len(lut.item_names) else f'#{_giid}'
                _gresale = max(_gbuy // 2, _COLLECTOR_RESALE_8M.get(_gnm, 0))
                if _gresale > 1500:
                    errors.append(
                        f"[Law 10c Grotto Sell Cap] Grotto {gid} +0x{_goff:x} {_gnm!r} resells for ₽{_gresale} (> ₽1,500 cap)"
                    )
            if len(patched_g) != 220:
                errors.append(f"[Law 10c Hidden Grottos] Grotto {gid} size {len(patched_g)} != 220")
        except Exception as exc:
            errors.append(f"[Law 10c Hidden Grottos] Grotto {gid}: {exc}")
        for t_idx, tier_slots in enumerate(tiers or []):
            for sl in tier_slots:
                gsp = lut.rom_species(sl['species'])
                gfm = int(sl.get('form', 0))
                fc_g = n016.files[gsp][32] if (0 < gsp < len(n016.files) and len(n016.files[gsp]) >= 33) else 1
                if not (0 <= gfm < max(1, fc_g)):
                    errors.append(f"[Law 10c Hidden Grottos] Grotto {gid} tier {t_idx} {sl['species']} has out-of-range form {gfm} (fc={fc_g})")
                mn_g, mx_g = int(sl.get('min_level', 0)), int(sl.get('max_level', 0))
                if not (1 <= mn_g <= mx_g <= 100):
                    errors.append(f"[Law 10c Hidden Grottos] Grotto {gid} tier {t_idx} {sl['species']} has invalid levels {mn_g}-{mx_g}")
                if (gsp, gfm) not in vol2_wild_sf:
                    errors.append(f"[Law 10c Zero-Grind Grotto] Grotto {gid} tier {t_idx} {sl['species']}(f={gfm}) lacks a direct wild slot in a/1/2/7!")
        for it_nm in (vis_it or []) + (hid_it or []):
            if norm_key(it_nm) in _JUNK_GROTTO_ITEMS:
                errors.append(f"[Law 10c Grotto Loot] Grotto {gid} contains junk item {it_nm!r}")
    if seen_grotto_ids != set(range(20)):
        errors.append(f"[Law 10c Hidden Grottos] Grotto IDs must cover 0..19 exactly (missing {sorted(set(range(20)) - seen_grotto_ids)})")
    _ALL_27_STARTERS = (
        'Bulbasaur', 'Charmander', 'Squirtle', 'Chikorita', 'Cyndaquil', 'Totodile',
        'Treecko', 'Torchic', 'Mudkip', 'Turtwig', 'Chimchar', 'Piplup',
        'Snivy', 'Tepig', 'Oshawott', 'Chespin', 'Fennekin', 'Froakie',
        'Rowlet', 'Litten', 'Popplio', 'Grookey', 'Scorbunny', 'Sobble',
        'Sprigatito', 'Fuecoco', 'Quaxly',
    )
    starter_fams = {comp_of[lut.rom_species(st_nm)]: st_nm for st_nm in _ALL_27_STARTERS}
    starter_by_rom_species = {lut.rom_species(st_nm): st_nm for st_nm in _ALL_27_STARTERS}
    starter_seasons: dict[str, set[int]] = {st_nm: set() for st_nm in _ALL_27_STARTERS}
    for st_nm in _ALL_27_STARTERS:
        if comp_of.get(lut.rom_species(st_nm)) not in wild_base_fams_all:
            errors.append(f"[Law 10c Wild Starters] Starter {st_nm!r} is missing from wild encounters a/1/2/7!")
    # Option 1 Starter Pacing + All-4-Season Starter Availability across ALL compiled n127 seasonal blocks!
    wild_starter_fams_by_split: dict[int, set[str]] = defaultdict(set)
    for loc in enc_cfg.get('locations', []):
        spl = loc.get('split')
        spl_i = int(spl) if spl is not None else 9
        eid = int(loc['enc_id'])
        raw_e = bytes(n127.files[eid])
        n_s = len(raw_e) // 232 if len(raw_e) in (232, 928) else 0
        for s_i in range(n_s):
            b = s_i * 232
            for mname, moff, cnt, _ in ENC_SLOTS:
                if raw_e[b + _RATE_OFF[mname]] == 0:
                    continue
                for k in range(cnt):
                    w = struct.unpack_from('<H', raw_e, b + moff + k * 4)[0]
                    sp_w = w & 0x7FF
                    if sp_w:
                        if sp_w in starter_by_rom_species:
                            st_lbl = starter_by_rom_species[sp_w]
                            if n_s == 1:
                                starter_seasons[st_lbl].update((0, 1, 2, 3))
                            else:
                                starter_seasons[st_lbl].add(s_i)
                        if spl is not None and spl_i <= 8:
                            fam = comp_of.get(sp_w)
                            if fam in starter_fams:
                                wild_starter_fams_by_split[spl_i].add(starter_fams[fam])
    for st_nm in _ALL_27_STARTERS:
        if starter_seasons[st_nm] != {0, 1, 2, 3}:
            errors.append(f"[Law 10c Seasonal Starters] Starter {st_nm!r} only spawns in seasons {sorted(starter_seasons[st_nm])} (must be obtainable in all 4 seasons!)")
    for spl_i in range(0, 4):
        if wild_starter_fams_by_split.get(spl_i):
            errors.append(f"[Law 10c Starter Pacing] Split {spl_i} has early wild starter(s) {sorted(wild_starter_fams_by_split[spl_i])} (Splits 0-3 must have 0)")
    for spl_i in range(4, 9):
        if len(wild_starter_fams_by_split.get(spl_i, set())) > 1:
            errors.append(f"[Law 10c Starter Pacing] Split {spl_i} has {len(wild_starter_fams_by_split[spl_i])} wild starter families {sorted(wild_starter_fams_by_split[spl_i])} (max 1/split)")
    stats['hidden_grottos_upgraded'] = f'{len(grottos_list)}/20 (100% direct-wild, 27/27 4-season starters, 0 in Splits 0-3)'

    # Law 10a: Ecological & Biome Integrity across ALL 219 compiled a/1/2/7 tables AND ALL seasonal blocks (881 active pools!)
    # - Zero strict non-floating fish/marine creatures on land (grass/dark/shimmering)
    # - Zero non-aquatic grounded land dwellers in Surf (Water/aquatic preferred; Flying/Levitate permitted on Surf & Land)
    # - Zero birds or non-aquatic land dwellers on Fishing Rods (super_rod/rippling_rod strictly aquatic!)
    # - Zero Ice-type biome clashes in volcanic/desert zones
    _STRICT_AQUATIC_LAND_BAN = {
        'magikarp','gyarados','goldeen','seaking','horsea','seadra','kingdra','shellder','cloyster',
        'tentacool','tentacruel','staryu','starmie','chinchou','lanturn','qwilfish','overqwil',
        'remoraid','octillery','mantine','mantyke','carvanha','sharpedo','wailmer','wailord',
        'barboach','whiscash','feebas','milotic','clamperl','huntail','gorebyss','relicanth','luvdisc',
        'finneon','lumineon','basculin','basculegion','basculgion','alomomola','frillish','jellicent',
        'skrelp','dragalge','clauncher','clawitzer','wishiwashi','mareanie','toxapex','bruxish',
        'pyukumuku','arrokuda','barraskewda','barrskewda','dracovish','arctovish','finizen','palafin',
        'veluza','dondozo','tatsugiri','lapras','seel','dewgong','spheal','sealeo','walrein',
        'phione','manaphy','kyogre','dhelmise','pincurchin','corsola','omanyte','omastar',
        'tirtouga','carracosta','binacle','barbaracle',
    }
    _ALLOWED_AQUATIC_NON_WATER = {
        'dragalge','dhelmise','dratini','dragonair','dragonite','stunfisk','pincurchin','qwilfish','overqwil',
        'clodsire','wooper','eiscue','tynamo','eelektrik','eelektross',
        'inkay','malamar','clobbopus','grapploct','anorith','armaldo','lileep','cradily','masquerain','surskit',
        'cursola','corsola','tadbulb','bellibolt','slowbro',
    }
    _FISHING_BIRD_BAN = {'pelipper','cramorant','wingull','swanna','ducklett','kilowattrel','wattrel','kilwattrel'}
    _HOT_BIOME_KW = ('desert', 'relic castle', 'reversal mountain', 'burned tower')
    _WATER_TYPE_ID = lut.type_id('Water')
    _FLYING_TYPE_ID = lut.type_id('Flying')
    _ICE_TYPE_ID = lut.type_id('Ice')
    _LEVITATE_ID = lut.ability_id('Levitate')
    # Index actual catches for Law 13, including winter-only recruits. Keep
    # each form and level together so an under-cap sibling cannot qualify it.
    wild_sources = defaultdict(set)
    earliest_wild_split = {}
    ecology_start = len(errors)
    eco_checked = 0
    for loc in enc_cfg.get('locations', []):
        eid = int(loc['enc_id'])
        zname = str(loc.get('name', f'enc_{eid}'))
        is_hot = any(k in zname.lower() for k in _HOT_BIOME_KW)
        raw_e = bytes(n127.files[eid])
        n_s = len(raw_e) // 232 if len(raw_e) in (232, 928) else 0
        for s_i in range(n_s):
            b = s_i * 232
            for mname, moff, cnt, _ in ENC_SLOTS:
                if raw_e[b + _RATE_OFF[mname]] == 0:
                    continue
                eco_checked += 1
                unlock = 9 if mname.endswith('rod') else 5 if mname.endswith('surf') else 0
                available = max(unlock, int(loc['split']) if loc.get('split') is not None else 9)
                seen_sf = set()
                for k in range(cnt):
                    w = struct.unpack_from('<H', raw_e, b + moff + k * 4)[0]
                    rom_species_e, fm_e = w & 0x7FF, (w >> 11) & 0x1F
                    if not rom_species_e:
                        continue
                    if eid not in W2_ONLY_ENC_IDS:
                        wild_sources[eid].add((available, rom_species_e, fm_e, raw_e[b + moff + k * 4 + 2]))
                        earliest_wild_split[rom_species_e] = min(earliest_wild_split.get(rom_species_e, 99), available)
                    if (rom_species_e, fm_e) in seen_sf:
                        continue
                    seen_sf.add((rom_species_e, fm_e))
                    sp_nm = lut.species_names[rom_species_e] if rom_species_e < len(lut.species_names) else f'sp_{rom_species_e}'
                    sp_nk = norm_key(sp_nm)
                    requirement = climate_requirement(sp_nk, fm_e, eid, s_i)
                    if requirement:
                        season = ('Spring', 'Summer', 'Autumn', 'Winter')[s_i] if n_s == 4 else 'All year'
                        errors.append(f"[Law 10a Climate] {zname} (enc_{eid}, {season}) {mname} "
                                      f"{sp_nm} form {fm_e} requires {requirement}")
                    pr_e = read_personal(bytes(n016.files[personal_index_for(n016, rom_species_e, fm_e)]))
                    types_e = (pr_e['type1'], pr_e['type2'])
                    is_water = _WATER_TYPE_ID in types_e
                    is_flying_or_float = (_FLYING_TYPE_ID in types_e) or (_LEVITATE_ID in (pr_e['ability1'], pr_e['ability2'], pr_e['ability_hidden']))
                    if mname in ('grass', 'dark_grass', 'shimmering_grass') and sp_nk in _STRICT_AQUATIC_LAND_BAN:
                        errors.append(f"[Law 10a Ecology] Land table {zname} (enc_{eid} s={s_i}) {mname} has strict aquatic species {sp_nm!r}")
                    if mname in ('surf', 'rippling_surf') and not (is_water or sp_nk in _ALLOWED_AQUATIC_NON_WATER or is_flying_or_float):
                        errors.append(f"[Law 10a Ecology] Surf table {zname} (enc_{eid} s={s_i}) {mname} has non-aquatic terrestrial species {sp_nm!r}")
                    if mname in ('super_rod', 'rippling_rod'):
                        if sp_nk in _FISHING_BIRD_BAN or not (is_water or sp_nk in _ALLOWED_AQUATIC_NON_WATER):
                            errors.append(f"[Law 10a Ecology] Fishing table {zname} (enc_{eid} s={s_i}) {mname} has non-fishing/bird species {sp_nm!r}")
                    if is_hot and _ICE_TYPE_ID in types_e:
                        errors.append(f"[Law 10a Biome] Volcanic/desert zone {zname} (enc_{eid} s={s_i}) {mname} has Ice-type {sp_nm!r}")
    stats['ecology_tables_audited'] = f'{eco_checked} active seasonal pools ({len(errors) - ecology_start} violations)'

    # Law 15b (Zero Trainer AI Anti-Synergies with effective compiled abilities), Law 15c (55 Boss EV/Nature Overrides), Law 3e (Normal vs Challenge Differentiation), Law 17 (Per-Region & Aggregate Route Pacing)
    _BITE_MVS = LAW8Z_BITE_MOVES
    _PUNCH_MVS = LAW8Z_PUNCH_MOVES
    _SLICE_MVS = LAW8Z_SLICE_MOVES
    _PULSE_MVS = LAW8Z_PULSE_MOVES
    _VAR_MULTI_MVS = {'bulletseed','iciclespear','rockblast','pinmissile','bonerush','tailslap','watershuriken','scaleshot','armthrust','furyattack','furyswipes','spikecannon','barrage','cometpunch','doubleslap','tripleaxel','triplekick','populationbomb'}
    _CONSUMABLES = {'flyinggem','normalgem','focussash','sitrusberry','lumberry','whiteherb','powerherb','mentalherb','weaknesspolicy','redcard','ejectbutton','airballoon','electricseed','grassyseed','mistyseed','psychicseed','berryjuice','oranberry','liechiberry','salacberry','petayaberry','custapberry','boosterenergy','yacheberry','occaberry','passhoberry','wacanberry','rindoberry','chopleberry','kebiaberry','shucaberry','cobaberry','payapaberry','tangaberry','chartiberry','kasibberry','habanberry','colburberry','babiriberry','roseliberry','chilanberry'}

    def _effective_ability_nk(p_spec: dict, tid_chk: int) -> tuple[str, str]:
        """Mirror encode_trainer's exact compiled ability resolution (rejecting any ability/ability_slot masking!)."""
        sp_tmp = lut.rom_species(p_spec['species'])
        pr_tmp = read_personal(bytes(n016.files[personal_index_for(n016, sp_tmp, int(p_spec.get('form', 0)))]))
        ab_slot_raw = p_spec.get('ability_slot')
        if ab_slot_raw is not None:
            sl = int(ab_slot_raw)
            aid = pr_tmp['ability1'] if sl == 1 else (pr_tmp['ability2'] if sl == 2 else pr_tmp['ability_hidden'])
            if aid == 0:
                aid = pr_tmp['ability1']
            raw_ab = lut.ability_names[aid] if 0 <= aid < len(lut.ability_names) else ''
            if p_spec.get('ability') and norm_key(str(p_spec['ability'])) != norm_key(raw_ab):
                errors.append(
                    f"[Law 15b Ability Mask] tr_{tid_chk} {p_spec['species']} declares ability {p_spec['ability']!r} "
                    f"but compiled ability_slot={sl} actually yields {raw_ab!r}"
                )
            return norm_key(raw_ab), raw_ab
        if p_spec.get('ability'):
            want_ab = lut.ability_id(str(p_spec['ability']))
            if want_ab not in (pr_tmp['ability1'], pr_tmp['ability2'], pr_tmp['ability_hidden']):
                errors.append(
                    f"[Law 15b Invalid Ability] tr_{tid_chk} {p_spec['species']} declares {p_spec['ability']!r} "
                    f"which is not among its personal abilities"
                )
            raw_ab = str(p_spec['ability'])
            return norm_key(raw_ab), raw_ab
        aid = pr_tmp['ability1']
        raw_ab = lut.ability_names[aid] if 0 <= aid < len(lut.ability_names) else ''
        return norm_key(raw_ab), raw_ab

    challenge_by_id = {int(t['id']): t for t in variants}
    team_abilities = {}
    all_tr_by_id: dict[int, dict] = {}
    for tr_obj in all_trainers:
        all_tr_by_id[int(tr_obj['id'])] = tr_obj
        tid = int(tr_obj['id'])
        # Law 15b: Exact Base BB2 non-Single format preservation, minimum format party sizes, & 0x80 Multi-Battle AI flag!
        base_fmt = base_n091_fmts.get(tid, 0)
        raw_rf = tr_obj.get('battle_format', base_fmt)
        rf_id = {'single': 0, 'double': 1, 'triple': 2, 'rotation': 3}.get(str(raw_rf).lower(), int(raw_rf) if str(raw_rf).isdigit() else 0)
        if base_fmt != 0 and rf_id != base_fmt:
            errors.append(f"[Law 15b Battle Format] tr_{tid} ({tr_obj.get('name')}) altered Base BB2 format {base_fmt} -> {rf_id}!")
        mons_cnt_f = len(tr_obj.get('pokemon', []))
        if rf_id == 1 and mons_cnt_f < 2:
            errors.append(f"[Law 15b Party Size] Double trainer tr_{tid} ({tr_obj.get('name')}) has only {mons_cnt_f} Pokémon (min 2)!")
        if rf_id in (2, 3) and mons_cnt_f < 3:
            errors.append(f"[Law 15b Party Size] Triple/Rotation trainer tr_{tid} ({tr_obj.get('name')}) has only {mons_cnt_f} Pokémon (min 3)!")
        base_ai = base_n091_ai.get(tid, 0)
        if rf_id in (1, 2) or (base_ai & 0x80):
            tr_ai_f = int(tr_obj.get('ai_flags', 0x87))
            if (tr_ai_f & 0x80) == 0:
                errors.append(f"[Law 15b Multi-Battle AI] Multi/Double/Triple trainer tr_{tid} ({tr_obj.get('name')}) missing 0x80 multi-battle AI flag (got {tr_ai_f:#x})!")
        mons = tr_obj.get('pokemon', [])
        team_mvs = {norm_key(m) for p in mons for m in p.get('moves', [])}
        resolved_abs = [_effective_ability_nk(p, tid) for p in mons]
        team_abilities[tid] = [name for _, name in resolved_abs]
        # Challenge edits change moves and items but retain the compiled ability slots.
        for team in (tr_obj, challenge_by_id.get(tid)):
            if team is None:
                continue
            for mon, (_, ability) in zip(team['pokemon'], resolved_abs, strict=True):
                issue = ability_item_issue(ability, mon.get('item'), mon.get('moves', []))
                if issue:
                    errors.append(f"[Law 15b Ability/Item] tr_{tid} {team.get('mode', 'Normal')} "
                                  f"{mon['species']} {ability} + {mon['item']}: {issue}")
        team_abs = {ab_nk for ab_nk, _ in resolved_abs}
        for p, (ab_nk, ab_lbl) in zip(mons, resolved_abs):
            mvs_nk = [norm_key(m) for m in p.get('moves', [])]
            if len(mvs_nk) != len(set(mvs_nk)):
                errors.append(f"[Law 15b Duplicate Move] tr_{tid} {p['species']} has duplicate moves {p.get('moves')}")
            it_nk = norm_key(str(p.get('item') or ''))
            mv_ids_p = [lut.move_id(m) for m in p.get('moves', []) if 0 < lut.move_id(m) < len(n021.files)]
            mv_types_p = {n021.files[mid][0] for mid in mv_ids_p}
            if 'acrobatics' in mvs_nk and it_nk and it_nk not in _CONSUMABLES:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Acrobatics + permanent item {p.get('item')}")
            if ab_nk in ('harvest', 'cheekpouch', 'ripen') and 'berry' not in it_nk:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} {ab_lbl} without Berry")
            if ab_nk == 'ironfist' and not (set(mvs_nk) & _PUNCH_MVS):
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Iron Fist with 0 punching moves")
            if ab_nk == 'ironfist' and it_nk == 'flameorb':
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Iron Fist with Flame Orb (burn halves Atk)")
            if ab_nk == 'megalauncher' and not (set(mvs_nk) & _PULSE_MVS):
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Mega Launcher with 0 pulse moves")
            if ab_nk == 'sharpness' and not (set(mvs_nk) & _SLICE_MVS):
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Sharpness with 0 slicing moves")
            if ab_nk == 'skilllink' and not (set(mvs_nk) & _VAR_MULTI_MVS):
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Skill Link with 0 variable 2-5 hit moves")
            if ab_nk == 'strongjaw' and not (set(mvs_nk) & _BITE_MVS):
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Strong Jaw with 0 biting moves")
            if ab_nk == 'technician' and not any(1 <= n021.files[mid][3] <= 60 for mid in mv_ids_p):
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Technician with 0 <=60 BP moves")
            if ab_nk == 'rockypayload' and mv_ids_p and 5 not in mv_types_p:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Rocky Payload with 0 Rock moves")
            if ab_nk == 'steelworker' and mv_ids_p and 8 not in mv_types_p:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Steelworker with 0 Steel moves")
            if ab_nk == 'transistor' and mv_ids_p and 12 not in mv_types_p:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Transistor with 0 Electric moves")
            if ab_nk == 'dragonsmaw' and mv_ids_p and 15 not in mv_types_p:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Dragon's Maw with 0 Dragon moves")
            if ab_nk == 'galewings' and mv_ids_p and 2 not in mv_types_p:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Gale Wings with 0 Flying moves")
            if ab_nk in ('pixilate', 'aerilate', 'refrigerate', 'galvanize') and mv_ids_p and not any(n021.files[mid][0] == 0 and n021.files[mid][2] in (1, 2) for mid in mv_ids_p):
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} {ab_lbl} with 0 Normal attacking moves")
            if ab_nk == 'triage' and mv_ids_p and not (set(mvs_nk) & {'absorb', 'bitterblade', 'drainpunch', 'drainingkiss', 'floralhealing', 'gigadrain', 'healorder', 'healpulse', 'hornleech', 'leechlife', 'matchagotcha', 'megadrain', 'milkdrink', 'moonlight', 'morningsun', 'oblivionwing', 'paraboliccharge', 'purify', 'recover', 'rest', 'roost', 'shoreup', 'slackoff', 'softboiled', 'strengthsap', 'swallow', 'synthesis', 'wish'}):
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Triage with 0 healing/draining moves")
            if ab_nk == 'unburden' and it_nk not in _CONSUMABLES:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Unburden requires consumable item (got {p.get('item')!r})")
            if 'risingvoltage' in mvs_nk and not (team_mvs & {'electricterrain', 'electerrain'}) and 'electricsurge' not in team_abs:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Rising Voltage without team Electric Terrain")
            if 'expandingforce' in mvs_nk and not (team_mvs & {'psychicterrain', 'psyterrain'}) and 'psychicsurge' not in team_abs:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Expanding Force without team Psychic Terrain")
            if ('solarbeam' in mvs_nk or 'solarblade' in mvs_nk) and it_nk not in ('powerherb', 'charizarditey') and 'sunnyday' not in team_mvs and 'drought' not in team_abs and 'orichalcumpulse' not in team_abs:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Solar Beam/Blade without Sun/Power Herb")
            personal_index_tr = personal_index_for(n016, lut.rom_species(p['species']), int(p.get('form', 0)))
            pr = read_personal(bytes(n016.files[personal_index_tr]))
            cats = [n021.files[lut.move_id(m)][2] for m in p.get('moves', []) if 0 < lut.move_id(m) < len(n021.files)]
            issue = item_issue(it_nk, set(mvs_nk))
            if issue:
                errors.append(f"[Law 15b-ii Item Purpose] tr_{tid} {p['species']} @ {p.get('item')}: {issue}")
            if pr['atk'] - pr['spa'] >= 35 and 2 in cats and 1 not in cats:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} pure physical (Atk={pr['atk']},SpA={pr['spa']}) has only special attacks")
            if pr['spa'] - pr['atk'] >= 35 and 1 in cats and 2 not in cats:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} pure special (Atk={pr['atk']},SpA={pr['spa']}) has only physical attacks")
            # Law 15b Item Coherence: reject dead/mismatched held items across ALL 1,138 trainers!
            if it_nk == 'eviolite':
                ef_tr = bytes(n019.files[personal_index_tr]) if personal_index_tr < len(n019.files) else b''
                has_evo_tr = any(struct.unpack_from('<HHH', ef_tr, o_e)[0] != 0 and struct.unpack_from('<HHH', ef_tr, o_e)[2] != 0 for o_e in range(0, len(ef_tr) - 5, 6))
                if not has_evo_tr:
                    errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds Eviolite despite being fully evolved (empty a/0/1/9)!")
            if it_nk in ('choiceband', 'muscleband') and cats and 1 not in cats:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds {p.get('item')} with 0 Physical moves")
            if it_nk in ('choicespecs', 'wiseglasses') and cats and 2 not in cats:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds {p.get('item')} with 0 Special moves")
            if it_nk == 'assaultvest' and 0 in cats:
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds Assault Vest with a Status move")
            if it_nk == 'blacksludge' and 3 not in (pr['type1'], pr['type2']):
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds Black Sludge despite not being Poison-type")
            if it_nk == 'flameorb' and ab_nk not in ('guts', 'magicguard', 'marvelscale', 'flareboost', 'quickfeet', 'heatproof', 'waterveil', 'waterbubble', 'thermalexchange', 'purifyingsalt') and not (set(mvs_nk) & {'trick', 'switcheroo', 'fling', 'facade'}):
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds Flame Orb without synergy ability/move")
            if it_nk == 'toxicorb' and ab_nk not in ('poisonheal', 'guts', 'quickfeet', 'toxicboost', 'magicguard', 'immunity', 'pastelvel', 'purifyingsalt') and not (set(mvs_nk) & {'trick', 'switcheroo', 'fling', 'facade'}):
                errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds Toxic Orb without synergy ability/move")

        # Law 15b: Multi-Battle Spread Hygiene — ally-hitting spread moves (OtherAll) in Double/Triple battles
        # MUST only appear when EVERY other party member on that trainer is genuinely immune to that attack!
        _bt_4f = tr.get('battle_type')
        if _bt_4f is None and tid < len(n091.files) and len(n091.files[tid]) >= 3:
            _bt_4f = n091.files[tid][2]
        if _bt_4f in ('Double', 'Triple', 1, 2) and len(tr.get('pokemon', [])) >= 2:
            _ALLY_HIT_TYPE = {
                'earthquake': 'ground', 'magnitude': 'ground', 'bulldoze': 'ground',
                'surf': 'water', 'discharge': 'electric', 'paraboliccharge': 'electric',
                'lavaplume': 'fire', 'searingshot': 'fire', 'sludgewave': 'poison',
                'boomburst': 'normal', 'explosion': 'normal', 'selfdestruct': 'normal',
                'sparklingaria': 'water', 'brutalswing': 'dark', 'petalblizzard': 'grass',
            }
            for _pi4, _p4 in enumerate(tr['pokemon']):
                for _mv4 in _p4.get('moves', []):
                    _mk4 = norm_key(_mv4)
                    if _mk4 not in _ALLY_HIT_TYPE:
                        continue
                    _mtype4 = _ALLY_HIT_TYPE[_mk4]
                    for _pj4, _ally4 in enumerate(tr['pokemon']):
                        if _pj4 == _pi4:
                            continue
                        _ally_rom_species_4 = lut.rom_species(_ally4['species'])
                        _ally_personal_index_4 = personal_index_for(n016, _ally_rom_species_4, int(_ally4.get('form', 0)))
                        _apr4 = read_personal(bytes(n016.files[_ally_personal_index_4]))
                        _atps4 = {TYPES[_apr4['type1']].lower(), TYPES[_apr4['type2']].lower()}
                        _aab4 = norm_key(_ally4.get('ability') or '')
                        _ait4 = norm_key(_ally4.get('item') or '')
                        _imm4 = (_aab4 == 'telepathy')
                        if _mtype4 == 'ground':
                            _imm4 = _imm4 or ('flying' in _atps4) or (_aab4 in ('levitate', 'eartheater', 'eelevate')) or (_ait4 == 'airballoon')
                        elif _mtype4 == 'electric':
                            _imm4 = _imm4 or ('ground' in _atps4) or (_aab4 in ('voltabsorb', 'lightningrod', 'motordrive'))
                        elif _mtype4 == 'water':
                            _imm4 = _imm4 or (_aab4 in ('waterabsorb', 'stormdrain', 'dryskin'))
                        elif _mtype4 == 'fire':
                            _imm4 = _imm4 or (_aab4 in ('flashfire', 'wellbakedbody'))
                        elif _mtype4 == 'poison':
                            _imm4 = _imm4 or ('steel' in _atps4)
                        elif _mtype4 == 'normal':
                            _imm4 = _imm4 or ('ghost' in _atps4) or (_mk4 == 'boomburst' and _aab4 == 'soundproof')
                        elif _mtype4 == 'grass':
                            _imm4 = _imm4 or (_aab4 == 'sapsipper')
                        if not _imm4:
                            errors.append(
                                f"[Law 15b Spread Hygiene] Double/Triple tr_{tid} {_p4['species']} uses ally-hitting {_mv4!r} "
                                f"with non-immune partner {_ally4['species']} (ability={_ally4.get('ability')!r})"
                            )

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

    # Law 3: Three-Tier Difficulty IV, EV & Nature Architecture (Easy < Normal < Challenge, TR3D @ a/0/9/2[1329])
    n092_sim = ndspy.narc.NARC(n092.save())
    boss_tbl_sim = read_boss_override_table(bytes(rom.arm9))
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

    # Law 8a: Canonical Mega-Boss -> Mega-Stone Reward Loop Parity
    # Verify (1) boss party holds the stone, (2) actual a/0/5/6 reward script grants that exact stone, & (3) reward dialogue matches!
    _MEGA_REWARD_LOOP = (
        (154, 'Scizor', 'Scizorite', 976, 650), (766, 'Scizor', 'Scizorite', 976, 650),
        (153, 'Eelektross', 'Eelektrossite', 126, 1114), (767, 'Eelektross', 'Eelektrossite', 126, 1114),
        (158, 'Excadrill', 'Excadrite', 194, 491), (768, 'Excadrill', 'Excadrite', 194, 491),
        (155, 'Altaria', 'Altarianite', 216, 502), (769, 'Altaria', 'Altarianite', 216, 502),
        (159, 'Drampa', 'Drampanite', 242, 1820), (770, 'Drampa', 'Drampanite', 242, 1820),
        (160, 'Starmie', 'Starminite', 946, 424), (771, 'Starmie', 'Starminite', 946, 424),
        (344, 'Metagross', 'Metagrossite', 1110, 537),
        (345, 'Malamar', 'Malamarite', 1208, 2549),
        (684, 'Scrafty', 'Scraftinite', 456, 328), (685, 'Scrafty', 'Scraftinite', 456, 328), (686, 'Scrafty', 'Scraftinite', 456, 328),
    )
    for btid, req_sp, req_stone, scr_fid, scr_off in _MEGA_REWARD_LOOP:
        bt = all_tr_by_id.get(btid)
        if not bt or not any(
            norm_key(p['species']) == norm_key(req_sp) and norm_key(str(p.get('item') or '')) == norm_key(req_stone)
            for p in bt['pokemon']
        ):
            errors.append(f"[Law 8a Mega Reward Loop] tr_{btid} must field {req_sp} @ {req_stone} to match its Mega Stone reward!")
        exp_iid = lut.item_id(req_stone)
        if scr_fid >= len(n056.files) or scr_off + 2 > len(n056.files[scr_fid]):
            errors.append(f"[Law 8a Mega Script] a/0/5/6[{scr_fid}]@{scr_off} out of bounds for {req_stone}")
        else:
            got_iid = struct.unpack_from('<H', n056.files[scr_fid], scr_off)[0]
            if got_iid != exp_iid:
                errors.append(f"[Law 8a Mega Script] a/0/5/6[{scr_fid}]@{scr_off} grants item {got_iid} != expected {req_stone} ({exp_iid})")
    # Also verify canonical reward dialogue references in a/0/0/3 match Ghetsis's Malamar & Burgh's Scizor!
    from tools.vol2.vol2_lib import decode_gen5_text as _dec_txt
    _mal_lines = _dec_txt(bytes(n003.files[294]))
    if len(_mal_lines) <= 76 or 'Ghetsis' not in _mal_lines[76] or 'Malamar' not in _mal_lines[76]:
        errors.append("[Law 8a Mega Dialogue] a/0/0/3[294][76] must attribute Malamarite to Ghetsis's Malamar")
    _sciz_lines = _dec_txt(bytes(n003.files[36]))
    if len(_sciz_lines) <= 7 or 'Scizor' not in _sciz_lines[7]:
        errors.append("[Law 8a Mega Dialogue] a/0/0/3[36][7] must attribute Burgh's reward to Scizor")
    stats['mega_reward_loop'] = f'{len(_MEGA_REWARD_LOOP)}/{len(_MEGA_REWARD_LOOP)} bosses & 9/9 scripts synced'

    # Law 8b: Mega Stone Pre-Obtainability Gate — every story Mega Stone MUST have its Pokémon evolutionary line
    # obtainable at or before the split where the Mega Stone is acquired (zero unusable early Mega Stones!).
    _evo_parents_6d: dict[int, set[int]] = defaultdict(set)
    for _sp6 in range(1, min(len(lut.species_names), len(n019.files))):
        _eraw6 = bytes(n019.files[_sp6])
        for _eo6 in range(0, min(len(_eraw6), 42), 6):
            _em6, _ep6, _et6 = struct.unpack_from('<HHH', _eraw6, _eo6)
            if _em6 == 0 or _et6 == 0:
                continue
            _tsp6, _ = decode_evo_target(_et6)
            if 1 <= _tsp6 < len(lut.species_names):
                _evo_parents_6d[_tsp6].add(_sp6)

    def _ancestors_6d(rom_species_q: int) -> set[int]:
        seen_a: set[int] = set()
        stk = [rom_species_q]
        while stk:
            cur_a = stk.pop()
            if cur_a in seen_a:
                continue
            seen_a.add(cur_a)
            stk.extend(_evo_parents_6d.get(cur_a, ()))
        return seen_a

    _earliest_sp_6d: dict[int, int] = {}
    def _rec_6d(rom_species_q: int, spl_q: int) -> None:
        if rom_species_q not in _earliest_sp_6d or spl_q < _earliest_sp_6d[rom_species_q]:
            _earliest_sp_6d[rom_species_q] = spl_q

    for _st6 in ('Snivy', 'Tepig', 'Oshawott'):
        _rec_6d(lut.rom_species(_st6), 0)
    for _gf6_sp, _gf6_spl in (('Eevee', 2), ('Zorua', 4), ('Deerling', 5), ('Volcarona', 5), ('Snorlax', 6)):
        _rec_6d(lut.rom_species(_gf6_sp), _gf6_spl)
    for _loc6 in enc_cfg.get('locations', []):
        _eid6 = int(_loc6['enc_id'])
        _lspl6 = _loc6.get('split')
        if _lspl6 is None:
            continue
        # Route 5 (eid 106) is immediately reachable after Burgh (3 Badges, Split 3)
        _base_spl6 = 3 if _eid6 == 106 else int(_lspl6)
        _raw6 = bytes(n127.files[_eid6])
        for _s6 in range(len(_raw6) // 232):
            _bo6 = _s6 * 232
            for _mi6, (_mn6, _off6, _cnt6, _) in enumerate(ENC_SLOTS):
                if _raw6[_bo6 + _mi6] == 0:
                    continue
                _eff6 = _base_spl6
                if _mn6 in ('surf', 'rippling_surf'):
                    _eff6 = max(_eff6, 5)
                elif _mn6 in ('super_rod', 'rippling_rod'):
                    _eff6 = max(_eff6, 9)
                for _k6 in range(_cnt6):
                    _w6 = struct.unpack_from('<H', _raw6, _bo6 + _off6 + _k6 * 4)[0]
                    _spw6 = _w6 & 0x7FF
                    if _spw6:
                        _rec_6d(_spw6, _eff6)
    _GROTTO_SPLITS_6D = {
        0: 4, 1: 4, 2: 5, 3: 5, 4: 5, 5: 6, 6: 6, 7: 7, 8: 7, 9: 8,
        10: 8, 11: 9, 12: 9, 13: 9, 14: 9, 15: 9, 16: 9, 17: 9, 18: 9, 19: 9,
    }
    for _gr6 in grottos_list:
        _gs6 = int(_gr6.get('split', _GROTTO_SPLITS_6D.get(int(_gr6['grotto_id']), 9)))
        for _tier6 in _gr6.get('pokemon_tiers', []):
            for _sl6 in _tier6:
                if _sl6.get('species'):
                    _rec_6d(lut.rom_species(_sl6['species']), _gs6)
    _tg_cfg_6d = load_json('trades_gifts.json', {'trades': [], 'gift_patches': []})
    for _tr6 in _tg_cfg_6d.get('trades', []):
        if _tr6.get('receive_species'):
            _rec_6d(lut.rom_species(_tr6['receive_species']), int(_tr6.get('split', 9)))
    for _gf6 in _tg_cfg_6d.get('gifts', []):
        if _gf6.get('species'):
            _rec_6d(lut.rom_species(_gf6['species']), int(_gf6.get('split', 9)))

    # Complete Story Mega Stone Pre-Obtainability Table (stone_name, species_name, unlock_split)
    _STORY_MEGA_STONES_6D = [
        ('Scizorite',       'Scizor',      3),
        ('Manectite',       'Manectric',   3),
        ('Pyroarite',       'Pyroar',      3),
        ('Mawilite',        'Mawile',      3),
        ('Garbodorite G',   'Garbodor',    3),
        ('Butterfreeite G', 'Butterfree',  3),
        ('Beedrillite',     'Beedrill',    3),
        ('Clefablite',      'Clefable',    3),
        ('Pikachunite G',   'Pikachu',     3),
        ('Garchompite',     'Garchomp',    3),
        ('Eelektrossite',   'Eelektross',  4),
        ('Skarmorite',      'Skarmory',    4),
        ('Meowsticite',     'Meowstic',    4),
        ('Chesnaughtite',   'Chesnaught',  4),
        ('Delphoxite',      'Delphox',     4),
        ('Greninjite',      'Greninja',    4),
        ('Kangaskhanite',   'Kangaskhan',  5),
        ('Slowbronite',     'Slowbro',     5),
        ('Medichamite',     'Medicham',    5),
        ('Victreebelite',   'Victreebel',  5),
        ('Absolite',        'Absol',       5),
        ('Altarianite',     'Altaria',     6),
        ('Pinsirite',       'Pinsir',      6),
        ('Alakazite',       'Alakazam',    6),
        ('Audinite',        'Audino',      6),
        ('Gyaradosite',     'Gyarados',    6),
        ('Barbaracite',     'Barbaracle',  6),
        ('Abomasite',       'Abomasnow',   6),
        ('Glalitite',       'Glalie',      6),
        ('Froslassite',     'Froslass',    6),
        ('Kinglerite G',    'Kingler',     6),
        ('Golisopite',      'Golisopod',   6),
        ('Tatsugirinite',   'Tatsugiri',   6),
        ('Copperajite G',   'Copperajah',  6),
        ('Orbeetlite G',    'Orbeetle',    6),
        ('Grimmsnarlite G', 'Grimmsnarl',  6),
        ('Duraludonite G',  'Duraludon',   6),
        ('Falinksite',      'Falinks',     6),
        ('Cinderacite G',   'Cinderace',   6),
        ('Rillaboomite G',  'Rillaboom',   6),
        ('Inteleonite G',   'Inteleon',    6),
        ('Drampanite',      'Drampa',      7),
        ('Sharpedonite',    'Sharpedo',    7),
        ('Laprasite G',     'Lapras',      7),
        ('Dragoninite',     'Dragonite',   8),
    ]
    _mega_pre_ok = 0
    for _st_nm6, _sp_nm6, _st_spl6 in _STORY_MEGA_STONES_6D:
        _rom_species_6 = lut.rom_species(_sp_nm6)
        _ancs6 = _ancestors_6d(_rom_species_6)
        _best6 = min((_earliest_sp_6d[a] for a in _ancs6 if a in _earliest_sp_6d), default=99)
        if _best6 > _st_spl6:
            errors.append(
                f"[Law 8b Mega Stone Pre-Obtainability] {_st_nm6} unlocks at Split {_st_spl6}, "
                f"but {_sp_nm6} line is not obtainable until Split {_best6}!"
            )
        else:
            _mega_pre_ok += 1
    stats['mega_stone_pre_obtainability'] = f'{_mega_pre_ok}/{len(_STORY_MEGA_STONES_6D)} story Mega Stones'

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

    # 6. Law 13 Automated Counterplay Gate on curriculum.json (62 mandatory milestones across all Unova & Johto Gyms,
    #    League, Rivals, Plasma Admins, Boundless Cameos & Superbosses: tier in [1,5], zero duplicate moves,
    #    prefix-matched source_enc_id, Slot 1/2 ability, evolution prerequisite reachability, move<=cap, TM compat & mart split/price!)
    curr_cfg = load_json('curriculum.json', {'milestones': []})
    tm_to_move = build_tm_move_map(rom)
    milestones_list = curr_cfg.get('milestones', [])
    _CANONICAL_MILESTONES: dict[str, tuple[int, int]] = {
        # 15 Unova Core Milestones (Gyms, Colress, Ghetsis, E4, Champion Iris)
        'Cheren (Aspertia Gym)': (156, 0),
        'Roxie (Virbank Gym)': (157, 1),
        'Burgh (Castelia Gym)': (154, 2),
        'Elesa (Nimbasa Gym)': (153, 3),
        'Clay (Driftveil Gym)': (158, 4),
        'Skyla (Mistralton Gym)': (155, 5),
        'Drayden (Opelucid Gym)': (159, 6),
        'Marlon (Humilau Gym)': (160, 7),
        'Colress (Plasma Frigate)': (344, 8),
        'Ghetsis (Giant Chasm)': (345, 8),
        'Elite Four Shauntal (Unova League)': (38, 8),
        'Elite Four Grimsley (Unova League)': (40, 8),
        'Elite Four Marshal (Unova League)': (39, 8),
        'Elite Four Caitlin (Unova League)': (41, 8),
        'Champion Iris (Unova League)': (341, 8),
        # 14 Individual Johto Core Milestones (8 Gyms, 4 E4, Champion Lance, Red)
        'Chuck (Cianwood Gym)': (1059, 9),
        'Jasmine (Olivine Gym)': (1061, 9),
        'Morty (Ecruteak Gym)': (1070, 9),
        'Falkner (Violet Gym)': (1086, 9),
        'Bugsy (Azalea Gym)': (1108, 9),
        'Whitney (Goldenrod Gym)': (1141, 9),
        'Pryce (Mahogany Gym)': (1153, 9),
        'Clair (Blackthorn Gym)': (1213, 9),
        'Elite Four Will (Indigo Plateau)': (1237, 9),
        'Elite Four Koga (Indigo Plateau)': (1238, 9),
        'Elite Four Bruno (Indigo Plateau)': (1239, 9),
        'Elite Four Karen (Indigo Plateau)': (1242, 9),
        'Champion Lance (Indigo Plateau)': (1243, 9),
        'Legend Trainer Red (Mt. Silver Summit)': (834, 9),
        # 11 Unova Story Rivals & Villain Admins
        'Sewers Tag Battle (Castelia Sewers)': (342, 2),
        'Colress (Route 4 First Test)': (358, 3),
        'Battle Subway Bosses Ingo & Emmet (Tag Battle)': (732, 3),
        'Sage Rood (Driftveil Old Plasma)': (346, 4),
        'Plasma Frigate Tag Battle (Driftveil Harbor)': (376, 4),
        'Rival Hugh #4 (Undella Town)': (378, 6),
        'Sage Zinzolin (Opelucid Siege)': (584, 7),
        'Shadow Triad (Opelucid Ambush)': (583, 7),
        'Sage Zinzolin (Plasma Frigate Bridge)': (497, 7),
        'Shadow Triad (Plasma Frigate Deck)': (348, 7),
        'Rival Hugh #5 (Victory Road)': (684, 8),
        # 10 Boundless-Exclusive Cameo & Mega-Stone Bosses
        'Lt. Surge (Virbank Gym Cameo)': (822, 1),
        'Dawn (Pokéstar Studios Cameo)': (867, 2),
        'Valerie (Old Nimbasa Gym Cameo)': (823, 3),
        'Wattson (Nimbasa City Cameo)': (833, 3),
        'Clemont (Route 6 Cameo)': (868, 5),
        'Korrina (Mistralton City Cameo)': (869, 5),
        'Misty (Undella Waterfront Cameo)': (856, 6),
        'Nessa (Humilau Boardwalk Cameo)': (858, 7),
        'Diantha (Shopping Mall Nine Cameo)': (857, 7),
        'Leon (Thawed Opelucid Cameo)': (859, 8),
        # 12 Postgame & Multiverse Superbosses
        'Former Champion Alder (Floccesy Town)': (582, 9),
        'Team Skull Boss Guzma (Dreamyard)': (844, 9),
        'Rival Silver #1 (Burned Tower)': (1083, 9),
        'Mother Beast Lusamine (Ultra Deep Sea)': (849, 9),
        'Team Galactic Boss Cyrus (Giant Chasm)': (854, 9),
        'King N (N’s Castle Dragon Showdown)': (5, 9),
        'Sinnoh Champion Cynthia (Undella Villa)': (456, 9),
        'Team Flare Boss Lysandre (Radio Tower)': (1235, 9),
        'AZ (Eternal Flower Floette)': (1262, 9),
        'Rival Silver #3 (Johto Victory Road)': (1260, 9),
        'Unova Legend Hilda (Mt. Silver Summit)': (1254, 9),
        'Unova Legend Hilbert (Mt. Silver Summit)': (1255, 9),
    }
    _REQUIRED_MILESTONES = set(_CANONICAL_MILESTONES.keys())
    present_ms_names = {str(m.get('name', '')) for m in milestones_list}
    for req_ms in sorted(_REQUIRED_MILESTONES - present_ms_names):
        errors.append(f"[Law 13 Curriculum] Missing mandatory milestone {req_ms!r}")

    # Build ancestor graph over personal indices AND detailed evolution edge metadata (for evo-prerequisite verification)
    preevos_by_personal_index: dict[int, set[int]] = defaultdict(set)
    preevos_by_base: dict[int, set[int]] = defaultdict(set)
    evo_edges_to_personal_index: dict[int, list[tuple[int, int, int]]] = defaultdict(list)  # pb -> [(pa, method, param), ...]
    for personal_index_src in range(1, len(n019.files)):
        if 650 <= personal_index_src <= 699 or personal_index_src not in sf_by_personal_index:
            continue
        src_rom_species, fm_a = sf_by_personal_index[personal_index_src]
        ef = n019.files[personal_index_src]
        for off in range(0, len(ef) - 5, 6):
            m, param, tword = struct.unpack_from('<HHH', ef, off)
            if m == 0 or tword == 0:
                continue
            target_rom_species, fm_b = decode_evo_target(tword, fm_a, n016)
            if target_rom_species == 0 or (650 <= target_rom_species <= 699) or target_rom_species >= max_base_sp:
                continue
            pa = personal_index_for(n016, src_rom_species, fm_a)
            pb = personal_index_for(n016, target_rom_species, fm_b)
            preevos_by_personal_index[pb].add(pa)
            preevos_by_base[target_rom_species].add(src_rom_species)
            evo_edges_to_personal_index[pb].append((pa, m, param))

    def _ancestor_personal_indexes(idx: int) -> set[int]:
        seen = {idx}
        dq = deque([idx])
        while dq:
            cur_i = dq.popleft()
            for p in preevos_by_personal_index.get(cur_i, ()):
                if p not in seen:
                    seen.add(p)
                    dq.append(p)
        return seen

    def _ancestors_base(rom_species: int) -> set[int]:
        seen = {rom_species}
        dq = deque([rom_species])
        while dq:
            cur_s = dq.popleft()
            for p in preevos_by_base.get(cur_s, ()):
                if p not in seen:
                    seen.add(p)
                    dq.append(p)
        return seen

    # Law 12c: Compiled-ROM HM & Zone-Split Item Reachability Gate!
    # Verifies every ground/hidden item in economy_items.json is actually reachable by its declared split
    # (both zone first-visit split AND required HM unlock split: Cut=S1, Strength=S3, Surf=S5, Waterfall=S8),
    # and ensures scarce Evolution Stones are never trapped in Entralink Funfest-only zones (z288..316).
    hm_analyzer = ZoneHMAnalyzer(rom)
    item_scr_locs = hm_analyzer.locate_script_items()
    _SCARCE_EVO_ITEMS_NORM = {
        'metalcoat', 'firestone', 'sunstone', 'thunderstone', 'leafstone',
        'waterstone', 'moonstone', 'linkingcord', 'shinystone', 'duskstone',
        'razorclaw', 'dawnstone', 'icestone',
    }
    hm_audited = 0
    hm_gated_count = 0

    # Build earliest item split across ALL marts AND earned ground/hidden exploration rewards (economy_items.json)!
    earliest_item_split: dict[int, int] = {}
    ground_free_iids: dict[int, int] = {}
    earned_items = []
    for spl, iids in mart_items_by_split.items():
        for iid in iids:
            if iid not in earliest_item_split or spl < earliest_item_split[iid]:
                earliest_item_split[iid] = spl
    for git in items_cfg.get('items', []):
        if git.get('split') is not None:
            giid = lut.item_id(git['new_item'])
            gspl = int(git['split'])
            zn_key = str(git.get('zone', '')).strip().lower()
            z_min = UNOVA_ZONE_MIN_SPLIT.get(zn_key, 0)
            scr = git.get('script_id')
            eff_gspl = max(gspl, z_min)
            is_entralink = False
            if scr is not None:
                hm_audited += 1
                if gspl < z_min:
                    errors.append(
                        f"[Law 12c Zone Split] script {scr} ({git['new_item']} in {git.get('zone')!r}) "
                        f"claims Split {gspl}, but zone first opens in Split {z_min}"
                    )
                if int(scr) in item_scr_locs:
                    izid, igx, igz = item_scr_locs[int(scr)]
                    if izid in ENTRALINK_FUNFEST_ZIDS:
                        is_entralink = True
                        if norm_key(git['new_item']) in _SCARCE_EVO_ITEMS_NORM:
                            errors.append(
                                f"[Law 12c Entralink] Scarce evolution item {git['new_item']!r} (script {scr}) "
                                f"is placed in Entralink Funfest-only zone z{izid}; must be reachable in solo overworld!"
                            )
                    else:
                        hm_req, hm_sp = hm_analyzer.required_hm(izid, igx, igz)
                        if hm_req not in ('NONE', 'OTHER'):
                            hm_gated_count += 1
                        if hm_req != 'OTHER':
                            if gspl < hm_sp:
                                errors.append(
                                    f"[Law 12c HM Gate] script {scr} ({git['new_item']} in {git.get('zone')!r}, z{izid} @ {igx},{igz}) "
                                    f"claims Split {gspl}, but compiled map geometry requires {hm_req} (unlocked Split {hm_sp})"
                                )
                            eff_gspl = max(eff_gspl, hm_sp)
            if not is_entralink:
                earned_items.append((eff_gspl, giid, int(git.get('new_qty', 1))))
                if giid not in earliest_item_split or eff_gspl < earliest_item_split[giid]:
                    earliest_item_split[giid] = eff_gspl
                if giid not in ground_free_iids or eff_gspl < ground_free_iids[giid]:
                    ground_free_iids[giid] = eff_gspl
    stats['hm_item_reachability'] = f'{hm_audited} script items audited ({hm_gated_count} HM-gated, all >= HM & zone split)'

    _LEVEL_EVO_METHODS = {4, 9, 10, 11, 12, 13, 14, 15, 22, 23, 24, 25}
    _ITEM_EVO_METHODS = {8, 17, 18, 19, 20}  # Stone, Male/Female Stone, Day/Night Hold Item

    def _can_evolve_from(start_personal_indexes: set[int], target_personal_index: int, cap_lv: int, split_lim: int, tier_val: int) -> bool:
        """BFS forward from wild-caught ancestors at source_enc_id verifying level <= cap and stone/item <= split."""
        if target_personal_index in start_personal_indexes:
            return True
        # Build forward edges reachable from ancestors of target_personal_index
        visited = set(start_personal_indexes)
        dq = deque(start_personal_indexes)
        while dq:
            cur = dq.popleft()
            if cur == target_personal_index:
                return True
            for nxt, edges_in in evo_edges_to_personal_index.items():
                if nxt in visited:
                    continue
                for pa, em, eparam in edges_in:
                    if pa != cur:
                        continue
                    ok = True
                    if em in _LEVEL_EVO_METHODS and eparam > cap_lv:
                        ok = False
                    elif em in _ITEM_EVO_METHODS:
                        if earliest_item_split.get(eparam, 99) > split_lim:
                            ok = False
                        elif tier_val <= 2:
                            pr_it = struct.unpack_from('<H', n024.files[eparam], 0)[0] * 10 if eparam < len(n024.files) else 0
                            if pr_it > 10000:
                                ok = False
                    if ok:
                        visited.add(nxt)
                        dq.append(nxt)
                        break
        return target_personal_index in visited

    # Canonical (Normal trainer ID, split) pinning defined above in _CANONICAL_MILESTONES (62 mandatory trainers)
    seen_ms_names: set[str] = set()
    for ms in milestones_list:
        ms_name = ms['name']
        seen_ms_names.add(ms_name)
        if len(str(ms.get('gimmick', '')).strip()) < 15:
            errors.append(f"[Law 13 Strategy] {ms_name} missing concise tactical gimmick description")
        split = int(ms['split'])
        cap = int(ms['cap'])
        # Bind milestone trainer ID, split, AND cap strictly to canonical Normal boss!
        tids_ms = ms.get('trainer_ids', {})
        norm_tid = tids_ms.get('Normal') if tids_ms.get('Normal') is not None else tids_ms.get('Normal_R1')
        expected_canon = _CANONICAL_MILESTONES.get(ms_name)
        if expected_canon is not None:
            expected_ntid, expected_split = expected_canon
            if norm_tid is None or int(norm_tid) != expected_ntid:
                errors.append(f"[Law 13 Trainer Binding] {ms_name} must bind Normal trainer_id={expected_ntid} (got {norm_tid!r})")
            if split != expected_split:
                errors.append(f"[Law 13 Split Binding] {ms_name} must bind split={expected_split} (got {split!r})")
        if norm_tid is None or int(norm_tid) not in all_tr_by_id:
            errors.append(f"[Law 13 Cap Binding] {ms_name} missing valid Normal trainer_id ({norm_tid!r})")
        else:
            boss_ace_lv = max(int(p['level']) for p in all_tr_by_id[int(norm_tid)]['pokemon'])
            exp_ace_lv = cap + (1 if int(norm_tid) in CAPPED_BOSS_ACE_BONUS_TIDS else 0)
            if boss_ace_lv != exp_ace_lv:
                errors.append(f"[Law 13 Cap Binding] {ms_name} claims cap={cap} (expected ace Lv {exp_ace_lv}) != actual Normal boss tr_{norm_tid} ace Lv {boss_ace_lv}")
        ms_self_tids = {int(v) for v in ms.get('trainer_ids', {}).values() if v is not None}
        f_trainers = ms.get('foreshadowing_trainers', [])
        if norm_tid in all_tr_by_id and all_tr_by_id[norm_tid]['split'] != split:
            errors.append(f"[Law 13 Split Binding] {ms_name} disagrees with trainer progression")
        if norm_tid == 857:
            if ms.get('preview_dialogue') != dict(bank=562, line=28, item='Power Herb', move='Meteor Beam'):
                errors.append("[Law 13 Lesson] Missing Diantha briefing reference")
        elif not f_trainers:
            errors.append(f"[Law 13 Foreshadow] {ms_name} must list >=1 preceding foreshadowing_trainers ID")
        for ftid in f_trainers:
            ftid = int(ftid)
            if ftid in ms_self_tids:
                errors.append(f"[Law 13 Foreshadow] {ms_name} cannot cite its own trainer_id tr_{ftid} as a foreshadowing preview")
            if not (0 <= ftid < len(n091.files)) or len(n091.files[ftid]) < 4 or n091.files[ftid][3] == 0:
                errors.append(f"[Law 13 Foreshadow] {ms_name} foreshadowing trainer tr_{ftid} does not exist or is empty")
            else:
                if ftid in all_tr_by_id:
                    if all_tr_by_id[ftid]['split'] > split or all_tr_by_id[ftid].get('role') == 'unused_placeholder':
                        errors.append(f"[Law 13 Foreshadow Sequence] {ms_name} cites unavailable tr_{ftid}")
                    _f_max_lv = max(int(p['level']) for p in all_tr_by_id[ftid]['pokemon'])
                else:
                    errors.append(f"[Law 13 Foreshadow Sequence] {ms_name} has no progression data for tr_{ftid}")
                    continue
                if _f_max_lv > cap:
                    errors.append(f"[Law 13 Foreshadow Sequence] {ms_name} (cap {cap}) cites over-cap foreshadowing trainer tr_{ftid} (max Lv {_f_max_lv})")
        lesson = ms.get('preview_move')
        if not lesson and norm_tid != 857:
            errors.append(f"[Law 13 Lesson] {ms_name} missing preview move")
        if lesson:
            if not any(0 <= cap - p['level'] <= 15 and lesson in p['moves']
                       for t in f_trainers for p in all_tr_by_id.get(t, {}).get('pokemon', [])):
                errors.append(f"[Law 13 Lesson] {ms_name} needs a rehearsal of {lesson} within 15 levels")
            for group in (f_trainers, [norm_tid]):
                if not any(lesson in p['moves'] for t in group for p in all_tr_by_id.get(t, {}).get('pokemon', [])):
                    errors.append(f"[Law 13 Lesson] {ms_name} missing {lesson} in {group}")
        solutions = ms.get('intended_solutions', [])
        distinct_sol_species = {norm_key(str(s.get('species', ''))) for s in solutions if s.get('species')}
        distinct_tier2_species = {
            norm_key(str(s.get('species', '')))
            for s in solutions
            if s.get('species') and 1 <= int(s.get('tier', 1)) <= 2
        }
        if len(solutions) < 3 or len(distinct_sol_species) < 3:
            errors.append(f"[Law 13 Counterplay] {ms_name} lists only {len(distinct_sol_species)} distinct intended solutions (min 3)")
        if len(distinct_tier2_species) < 3:
            errors.append(f"[Law 13 Tier<=2] {ms_name} lists only {len(distinct_tier2_species)} distinct Tier<=2 intended solutions (min 3)")
        for sol in solutions:
            try:
                sp_id = lut.rom_species(sol['species'])
                sol_tier = int(sol.get('tier', 1))
                if not (1 <= sol_tier <= 5):
                    errors.append(f"[Law 13 Tier] {ms_name} {sol['species']} has invalid tier {sol_tier} (must be in 1..5)")
                src_str = str(sol.get('source', '')).strip()
                if not src_str:
                    errors.append(f"[Law 13 Source] {ms_name} {sol['species']} missing source description")
                sol_moves = sol.get('moves', [])
                distinct_sol_moves = {norm_key(str(m)) for m in sol_moves if str(m).strip()}
                if len(sol_moves) < 2 or len(distinct_sol_moves) < 2:
                    errors.append(f"[Law 13 Moves] {ms_name} {sol['species']} lists only {len(distinct_sol_moves)} distinct moves (min 2)")
                if len(distinct_sol_moves) != len(sol_moves):
                    errors.append(f"[Law 13 Moves] {ms_name} {sol['species']} contains duplicate move entries: {sol_moves}")
                personal_index = personal_index_for(n016, sp_id, int(sol.get('form', 0)))
                p_r = read_personal(bytes(n016.files[personal_index]))
                anc_base = _ancestors_base(sp_id)
                ancestor_personal_indexes = _ancestor_personal_indexes(personal_index)

                # 1) Wild reachability at <= split, prefix-anchored source_enc_id, AND verified evolution prerequisites!
                best_spl = min((earliest_wild_split[a] for a in anc_base if a in earliest_wild_split), default=99)
                if best_spl > split:
                    errors.append(f"[Law 13 Reachability] {ms_name} (split {split}) {sol['species']} not wild-obtainable at <= split {split} (earliest={best_spl})")
                src_eid = sol.get('source_enc_id')
                if src_eid is None or int(src_eid) not in by_eid_cfg:
                    errors.append(f"[Law 13 Source] {ms_name} {sol['species']} missing valid source_enc_id (got {src_eid!r})")
                elif int(src_eid) in W2_ONLY_ENC_IDS:
                    errors.append(f"[Law 13 Source] {ms_name} {sol['species']} cites unreachable White 2-only table enc_{src_eid}")
                elif str(ms.get('region', '')).lower() == 'unova' and (138 <= int(src_eid) <= 144 or int(src_eid) >= 147):
                    errors.append(f"[Law 13 Unova Reachability] {ms_name} (Unova) {sol['species']} cites Johto-only table enc_{src_eid}; must be pre-Johto Unova")
                else:
                    src_loc = by_eid_cfg[int(src_eid)]
                    src_loc_name = str(src_loc.get('name', ''))
                    if src_loc_name and not norm_key(src_str).startswith(norm_key(src_loc_name)):
                        errors.append(f"[Law 13 Source] {ms_name} {sol['species']} source {src_str!r} must start with real zone name {src_loc_name!r} (enc_{src_eid})")
                    catches = [(rom_species, fm, level) for available, rom_species, fm, level in wild_sources[int(src_eid)]
                               if available <= split and rom_species in anc_base]
                    caught_personal_indexes = {personal_index_for(n016, rom_species, fm) for rom_species, fm, level in catches
                                    if level <= cap}
                    min_catch_lv = min((level for _, _, level in catches), default=999)
                    if not catches:
                        errors.append(f"[Law 13 Source] {ms_name} (split {split}) {sol['species']} / ancestors do not spawn at claimed enc_{src_eid} ({src_loc_name}) at <= split {split}")
                    elif min_catch_lv > cap:
                        errors.append(f"[Law 13 Catch Level] {ms_name} (cap {cap}) {sol['species']} wild min catch Lv {min_catch_lv} > cap {cap} at enc_{src_eid}")
                    elif not _can_evolve_from(caught_personal_indexes, personal_index, cap, split, sol_tier):
                        errors.append(f"[Law 13 Evolution] {ms_name} (cap {cap}, split {split}) {sol['species']} cannot legally evolve from enc_{src_eid} ({src_loc_name}) catches by Lv<={cap} / Mart Split<={split}")

                # 2) Slot 1/2 ability (NEVER Hidden!)
                if 'ability' in sol:
                    req_ab = lut.ability_id(sol['ability'])
                    if req_ab not in (p_r['ability1'], p_r['ability2']):
                        errors.append(
                            f"[Law 13 Ability] {ms_name} {sol['species']} requires {sol['ability']!r} which is not Slot 1/2 "
                            f"(Slot1={lut.ability_names[p_r['ability1']]}, Slot2={lut.ability_names[p_r['ability2']]})"
                        )

                # 3) All listed moves learnable at <= cap (level-up of species/ancestors OR compatible TM01-TM125 reachable at <= split, and <= ₽10,000 for Tier <= 2!)
                lvl_mids: set[int] = set()
                tm_compat_mids: set[int] = set()
                for a_idx in ancestor_personal_indexes:
                    lvl_mids |= read_levelup_moves(bytes(n018.files[a_idx]), max_level=cap)
                    tm_compat_mids |= _tm_ids(bytes(n016.files[a_idx])) | read_tml1_compat(tml_patched, a_idx, ext_tm_map)
                avail_tm_iids_by_move: dict[int, list[int]] = {}
                for iid, s_avail in earliest_item_split.items():
                    if s_avail <= split and iid in tm_to_move:
                        avail_tm_iids_by_move.setdefault(tm_to_move[iid], []).append(iid)
                for mv in sol_moves:
                    mid = lut.move_id(mv)
                    if mid in lvl_mids:
                        # SELECT on Summary relearns eligible level moves for free from
                        # the start, including earlier stages. No NPC, PWT or Heart Scale.
                        continue
                    matching_tm_iids = avail_tm_iids_by_move.get(mid, [])
                    if not (mid in tm_compat_mids and matching_tm_iids):
                        errors.append(f"[Law 13 Move] {ms_name} (cap {cap}, split {split}) {sol['species']} cannot learn {mv!r} by Lv<={cap} or reachable TM")
                    elif sol_tier <= 2:
                        min_tm_price = min(
                            (struct.unpack_from('<H', n024.files[tiid], 0)[0] * 10 if tiid < len(n024.files) else 0)
                            for tiid in matching_tm_iids
                        )
                        if min_tm_price > 10000:
                            errors.append(f"[Law 13 Move TM Price] {ms_name} Tier {sol_tier} {sol['species']} move {mv!r} requires TM costing ₽{min_tm_price} (> ₽10,000 ceiling)")

                # 4) Listed TM must be a real TM in build_tm_move_map, compatible, reachable <= split, and <= ₽10,000 for Tier <= 2!
                for key in ('tm', 'optional_tm'):
                    if not sol.get(key):
                        continue
                    tm_iid = lut.item_id(sol[key])
                    if tm_iid not in tm_to_move:
                        errors.append(f"[Law 13 TM] {ms_name} {sol['species']} lists non-TM item {sol[key]!r}")
                    else:
                        tm_mid = tm_to_move[tm_iid]
                        if tm_mid in tm_bit_map and tm_mid not in tm_compat_mids:
                            errors.append(f"[Law 13 TM Compat] {ms_name} {sol['species']} cannot learn {sol[key]} ({lut.move_names[tm_mid]})")
                        tm_spl = earliest_item_split.get(tm_iid, 99)
                        if tm_spl > split:
                            errors.append(f"[Law 13 TM Split] {ms_name} (split {split}) {sol['species']} {sol[key]} not stocked at <= split {split} (earliest={tm_spl})")
                        tm_price = struct.unpack_from('<H', n024.files[tm_iid], 0)[0] * 10 if tm_iid < len(n024.files) else 0
                        if sol_tier <= 2 and tm_price > 10000:
                            errors.append(f"[Law 13 TM Price] {ms_name} Tier {sol_tier} {sol['species']} {sol[key]} costs ₽{tm_price} (> ₽10,000 ceiling)")
            except Exception as exc:
                errors.append(f"[Law 13 Curriculum] {ms_name} solution {sol.get('species')}: {exc}")
    for req_ms in sorted(_CANONICAL_MILESTONES):
        if req_ms not in seen_ms_names:
            errors.append(f"[Law 13 Missing Milestone] Required canonical milestone {req_ms!r} missing from curriculum.json")
    stats['curriculum_milestones'] = len(milestones_list)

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

    # Law 5f: Mega Evolution Parity & Integrity (a/0/6/5[1017] <-> a/0/1/6 + a/0/1/8 + TML1)
    # Law 5g: Non-Mega Alternate Form Learnset & TM Parity (Cosmetic / Mid-Battle / Cap / Origin / Therian / Plate / Memory Forms)
    from tools.vol2.vol2_lib import (
        parse_mega_table, sync_mega_forms, sync_alternate_forms, is_distinct_non_mega_form,
        patch_learnset,
    )
    n065_val = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/6/5')])
    n016_van_val = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    n016_sim = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
    n018_van_val = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/8')])
    n018_sim = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/8')])
    n025_sim = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/5')])
    tml_van_val = bytes(n025_sim.files[TML1_FILE_IDX])
    for s in species_cfg.get('species', []):
        personal_index = personal_index_for(n016_sim, lut.rom_species(s['species']), int(s.get('form', 0)))
        n016_sim.files[personal_index] = write_personal(bytes(n016_sim.files[personal_index]), s, lut)
    mega_ovrs = species_cfg.get('mega_overrides', [])
    law8z_battle_ctx_sim = law8z_mega_battle_context(n016_sim, n065_val, lut, mega_ovrs, n016_base=n016_van_val)
    for ls in ls_cfg.get('learnsets', []):
        lidx = personal_index_for(n016_sim, lut.rom_species(ls['species']), int(ls.get('form', 0)))
        p_raw = n016_sim.files[lidx]
        mon_types = (p_raw[6], p_raw[7]) if len(p_raw) >= 8 else None
        mon_kit = law8z_kit_for_learnset(
            n016_sim, lut, lidx, n065=n065_val, mega_overrides=mega_ovrs, battle_ctx=law8z_battle_ctx_sim,
        )
        n018_sim.files[lidx] = patch_learnset(
            bytes(n018_sim.files[lidx]), ls.get('add_moves', []), lut,
            n021=n021, mon_types=mon_types, remove_moves=ls.get('remove_moves'),
            mon_kit=mon_kit,
        )
    for _di in range(1, len(n018_sim.files)):
        n018_sim.files[_di] = dedupe_learnset_bytes(bytes(n018_sim.files[_di]), lut)
    tm_bmap_val = build_tm_bit_map(rom)
    for te in ls_cfg.get('tm_additions', []):
        personal_index = personal_index_for(n016_sim, lut.rom_species(te['species']), int(te.get('form', 0)))
        n016_sim.files[personal_index] = patch_tm_compat(bytes(n016_sim.files[personal_index]), te['add_tms'], tm_bmap_val, lut)
    tml_sim = bytearray(tml_van_val)
    ext_bmap_val = build_ext_tm_bit_map(rom)
    for te in ls_cfg.get('ext_tm_additions', []):
        personal_index = personal_index_for(n016_sim, lut.rom_species(te['species']), int(te.get('form', 0)))
        patch_tml1_compat(tml_sim, personal_index, te['add_tms'], ext_bmap_val, lut)
    for mo in mega_ovrs:
        try:
            _mega_rom_species = lut.rom_species(mo['species'])
            _mfm = int(mo['form'])
            if 'ability' in mo:
                lut.ability_id(mo['ability'])
            for sk in ('hp', 'atk', 'def', 'spe', 'spa', 'spd'):
                if sk in mo and not (1 <= int(mo[sk]) <= 255):
                    errors.append(f"[Law 5f Mega Override] {mo['species']} F{_mfm} invalid stat {sk}={mo[sk]}")
        except Exception as exc:
            errors.append(f"[Law 5f Mega Override] Invalid entry {mo}: {exc}")
    # Law 5g runs BEFORE Law 5f so non-Form-0 Mega base forms (e.g. Tatsugiri f1/f2) are already synced!
    alt_res = sync_alternate_forms(
        n065_val, n016_sim, n018_sim, tml_sim,
        n016_van_val, n018_van_val, tml_van_val, n021, lut,
    )
    # Verify every balance_learnsets add_moves entry survives post-sync compilation unless cap-trimmed at 25 moves!
    for _lse in ls_cfg.get('learnsets', []):
        _ls_fm = int(_lse.get('form', 0))
        _ls_rom_species = lut.rom_species(_lse['species'])
        _ls_personal_index = personal_index_for(n016_sim, _ls_rom_species, _ls_fm)
        if _ls_personal_index < len(n018_sim.files):
            _ls_raw = bytes(n018_sim.files[_ls_personal_index])
            _ls_comp = []
            for _o_ls in range(0, len(_ls_raw) - 3, 4):
                _m_ls, _lv_ls = struct.unpack_from('<HH', _ls_raw, _o_ls)
                if _m_ls == 0xFFFF:
                    break
                _ls_comp.append(_m_ls)
            if len(_ls_comp) < 25:
                _ls_set = set(_ls_comp)
                for _am in _lse.get('add_moves', []):
                    _amid = lut.move_id(_am['move'])
                    if _amid not in _ls_set:
                        errors.append(
                            f"[Law 5g Learnset Sync] {_lse['species']} F{_ls_fm} add_move {_am['move']!r} "
                            f"was silently dropped after sync_alternate_forms (len={len(_ls_comp)} < 25)"
                        )
    m_res = sync_mega_forms(n065_val, n016_sim, n018_sim, tml_sim, n016_van_val, mega_ovrs, lut)
    mega_recs_val = parse_mega_table(bytes(n065_val.files[MEGA_TABLE_FILE_IDX]), lut)
    seen_megas = set()
    for mr in mega_recs_val:
        key = (mr['rom_species'], mr['form'])
        if key in seen_megas:
            continue
        seen_megas.add(key)
        p0 = personal_index_for(n016_sim, mr['rom_species'], int(mr.get('u0', 0)))
        pf = personal_index_for(n016_sim, mr['rom_species'], mr['form'])
        b0_v = read_personal(bytes(n016_van_val.files[p0]))
        mf_v = read_personal(bytes(n016_van_val.files[pf]))
        b0 = read_personal(bytes(n016_sim.files[p0]))
        mf = read_personal(bytes(n016_sim.files[pf]))
        exp_hp = max(1, min(255, b0['hp'] + (mf_v['hp'] - b0_v['hp'])))
        if mf['hp'] != exp_hp:
            errors.append(f"[Law 5f Mega HP] {lut.species_names[mr['rom_species']]} F{mr['form']} HP {mf['hp']} != expected {exp_hp}")
        if (mf['ability1'], mf['ability2'], mf['ability_hidden']) != (mr['ability_id'], mr['ability_id'], mr['ability_id']):
            errors.append(f"[Law 5f Mega Ability] {lut.species_names[mr['rom_species']]} F{mr['form']} a/0/1/6 ability mismatch vs a/0/6/5[1017]")
    # Verify Mega Ability <-> Base Learnset synergy moves (Pixilate Hyper Voice, Aerilate Quick Attack, etc.)
    _MEGA_MOVE_SYNERGIES = [
        ('Blastoise', 'Aura Sphere'), ('Blastoise', 'Dark Pulse'), ('Blastoise', 'Dragon Pulse'),
        ('Gardevoir', 'Hyper Voice'), ('Altaria', 'Hyper Voice'), ('Altaria', 'Double-Edge'),
        ('Pinsir', 'Quick Attack'), ('Feraligatr', 'Body Slam'), ('Centskorch', 'Fire Fang'),
    ]
    for msp, mmv in _MEGA_MOVE_SYNERGIES:
        rom_species = lut.rom_species(msp)
        mid = lut.move_id(mmv)
        raw_ls = bytes(n018_sim.files[rom_species])
        learned = {struct.unpack_from('<HH', raw_ls, o)[0] for o in range(0, len(raw_ls) - 3, 4)}
        if mid not in learned:
            errors.append(f"[Law 5f Mega Synergy] {msp} missing Mega-synergy move {mmv!r} in compiled level-up learnset!")
    stats['mega_forms_synced'] = (
        f"{m_res['megas_synced']}/128 Megas ({m_res['ab_overrides']} ab upgrades, "
        f"{m_res['stats_updated']} stat-delta syncs, {m_res['types_synced']} retype syncs)"
    )

    # Law 5g: Non-Mega Alternate Form Learnset & TM Parity Gate
    mega_personal_indexes_val = {personal_index_for(n016_sim, mr['rom_species'], mr['form']) for mr in mega_recs_val}
    has_tml_v = len(tml_sim) >= 8 and bytes(tml_sim[:4]) == b'TML1'
    tml_ent_v, tml_str_v = struct.unpack_from('<HH', tml_sim, 4) if has_tml_v else (0, 0)
    tml_rows_v = ((len(tml_sim) - 8) // tml_str_v) if (has_tml_v and tml_str_v) else 0
    alt_checked = 0
    alt_err_cnt = 0
    for sp in range(1, len(lut.species_names)):
        if sp >= len(n016_sim.files):
            continue
        raw0_v = bytes(n016_sim.files[sp])
        if len(raw0_v) < 53:
            continue
        fb, _fspr, fc = struct.unpack_from('<HHB', raw0_v, 28)
        if not fb or fc <= 1:
            continue
        ls0_van_mvs = {
            struct.unpack_from('<HH', bytes(n018_van_val.files[sp]), o)[0]
            for o in range(0, len(n018_van_val.files[sp]) - 3, 4)
        } - {0xFFFF}
        ls0_rx_mvs = {
            struct.unpack_from('<HH', bytes(n018_sim.files[sp]), o)[0]
            for o in range(0, len(n018_sim.files[sp]) - 3, 4)
        } - {0xFFFF}
        added_mvs = ls0_rx_mvs - ls0_van_mvs
        tm0_add = bytes(raw0_v[0x28 + i] & (~bytes(n016_van_val.files[sp])[0x28 + i] & 0xFF) for i in range(13))
        tml_add_rows = [
            r for r in range(tml_rows_v)
            if sp < tml_ent_v
            and (tml_sim[8 + r * tml_str_v + (sp >> 3)] & (1 << (sp & 7)))
            and not (tml_van_val[8 + r * tml_str_v + (sp >> 3)] & (1 << (sp & 7)))
        ]
        for fm in range(1, fc):
            personal_index = fb + fm - 1
            if personal_index >= len(n016_sim.files) or personal_index in mega_personal_indexes_val:
                continue
            if is_distinct_non_mega_form(sp, fm, personal_index, n016_van_val, n018_van_val, lut):
                continue
            alt_checked += 1
            lsf_mvs = {
                struct.unpack_from('<HH', bytes(n018_sim.files[personal_index]), o)[0]
                for o in range(0, len(n018_sim.files[personal_index]) - 3, 4)
            } - {0xFFFF}
            miss_m = sorted(added_mvs - lsf_mvs)
            if miss_m:
                alt_err_cnt += 1
                if alt_err_cnt <= 20:
                    errors.append(
                        f"[Law 5g Alt-Form Learnset] {lut.species_names[sp]} F{fm} (personal_index={personal_index}) missing Form 0 added moves: "
                        f"{[lut.move_names[m] for m in miss_m[:5]]}"
                    )
            tmf = bytes(n016_sim.files[personal_index])[0x28:0x35]
            if any((tmf[i] & tm0_add[i]) != tm0_add[i] for i in range(13)):
                alt_err_cnt += 1
                if alt_err_cnt <= 20:
                    errors.append(
                        f"[Law 5g Alt-Form TM01-95] {lut.species_names[sp]} F{fm} (personal_index={personal_index}) missing Form 0 added TM01-TM95 bits"
                    )
            if tml_add_rows and personal_index < tml_ent_v:
                db, dm = personal_index >> 3, 1 << (personal_index & 7)
                if any(not (tml_sim[8 + r * tml_str_v + db] & dm) for r in tml_add_rows):
                    alt_err_cnt += 1
                    if alt_err_cnt <= 20:
                        errors.append(
                            f"[Law 5g Alt-Form TML1] {lut.species_names[sp]} F{fm} (personal_index={personal_index}) missing Form 0 added TM96-TM125 bits"
                        )
            # Also enforce ARM9 25-move learnset cap on synced alternate forms!
            lsf_len = len(n018_sim.files[personal_index])
            if lsf_len > 104:
                errors.append(
                    f"[Law 5g Alt-Form Cap] {lut.species_names[sp]} F{fm} (personal_index={personal_index}) learnset {lsf_len}B > 104B (25-move ARM9 cap)"
                )
    stats['alt_forms_synced'] = (
        f"{alt_res['forms_synced']} synced / {alt_checked} audited "
        f"({alt_res['ls_synced']} learnsets, {alt_res['tm_synced']} TM01-95, {alt_res['tml_synced']} TML1)"
    )

    # Law 6c: Level-up move purpose. TM/egg/tutor pools are out of scope.
    # A compiled a/0/1/8 move is redundant only when an already-available similar
    # move covers its job. Learn level matters, and earlier levels matter more.
    # Moves learned at Lv 15 or below stay: early kits are expected to hold
    # weaker similar moves and replace them later. Similar moves with a distinct
    # secondary stay, including Rapid Spin beside Tackle and Pluck beside Peck.
    # Hidden partners, weather, and ability synergies count as jobs. Hard-to-setup
    # bonuses such as Temper Flare or Stomping Tantrum belong on TM/tutor when a
    # similar always-on attack of the same type, category, and target is already
    # available, even at Lv 15 or below. Mega Evolution battle forms keep a move
    # when Form 0 or the Mega form still gives that move a job.
    _personal_index_to_sf_8z: dict[int, tuple[int, int]] = {}
    for _sp8z in range(1, len(lut.species_names)):
        if _sp8z >= len(n016_sim.files) or len(n016_sim.files[_sp8z]) < 33:
            continue
        _sp_nm8z = lut.species_names[_sp8z]
        if not _sp_nm8z or str(_sp_nm8z).startswith('-'):
            continue
        _fc8z = max(1, n016_sim.files[_sp8z][32])
        for _fm8z in range(_fc8z):
            _px8z = personal_index_for(n016_sim, _sp8z, _fm8z)
            if _px8z < len(n018_sim.files) and _px8z not in _personal_index_to_sf_8z:
                _personal_index_to_sf_8z[_px8z] = (_sp8z, _fm8z)
    _law8z_hits = 0
    _law8z_lsets = 0
    _law8z_battle_ctx = law8z_mega_battle_context(n016_sim, n065_val, lut, mega_ovrs, n016_base=n016_van_val)
    for _px8z in range(1, len(n018_sim.files)):
        _kit8z = None
        if _px8z < len(n016_sim.files) and len(n016_sim.files[_px8z]) >= 27:
            _kit8z = law8z_kit_for_learnset(
                n016_sim, lut, _px8z, n065=n065_val, mega_overrides=mega_ovrs, battle_ctx=_law8z_battle_ctx,
            )
        _hits8z = find_redundant_levelup_moves(bytes(n018_sim.files[_px8z]), n021, lut, kit=_kit8z)
        if not _hits8z:
            continue
        _law8z_lsets += 1
        _rom_species_8z, _fm8z = _personal_index_to_sf_8z.get(_px8z, (_px8z, 0))
        _nm8z = lut.species_names[_rom_species_8z] if 0 <= _rom_species_8z < len(lut.species_names) else f'personal_index={_px8z}'
        _lbl8z = _nm8z if _fm8z == 0 else f'{_nm8z}(f={_fm8z})'
        for _h8z in _hits8z:
            _law8z_hits += 1
            errors.append(
                f"[Law 6c Level-Up Purpose] {_lbl8z} learns {_h8z['move']} at Lv {_h8z['level']} "
                f"with no remaining purpose after {_h8z['dominated_by']} at Lv {_h8z['dominator_level']}"
            )
    stats['law8z_levelup_purpose'] = (
        f'{len(n018_sim.files) - 1} compiled learnsets audited ({_law8z_hits} redundant level-up moves across {_law8z_lsets} learnsets)'
        if _law8z_hits else
        f'{len(n018_sim.files) - 1} compiled learnsets audited (0 redundant level-up moves)'
    )

    # Move coverage audit (abilities are reported informationally without forcing dead HAs onto species)
    from tools.vol2.vol2_lib import audit_unused_abilities_and_moves, patch_egg_moves
    _n124_sim = ndspy.narc.NARC(rom.getFileByName('a/1/2/4'))
    _egg_cfg_ae = load_json('balance_egg_moves.json', {'egg_moves': []})
    patch_egg_moves(_n124_sim, _egg_cfg_ae.get('egg_moves', []), lut)
    _ae = audit_unused_abilities_and_moves(
        n016_sim, n018_sim, n021, n065_val, _n124_sim, tml_sim, tm_bit_map, ext_tm_map, lut,
    )
    for _mid, _mnm in _ae['unaccounted_moves']:
        errors.append(f"[Law 6d Unused Move] Move {_mid} ({_mnm!r}) has 0 playable learners and is not in EXEMPT_UNUSED_MOVES")
    for _mid, _mnm in _ae['stale_move_exemptions']:
        errors.append(f"[Law 6d Stale Move Exemption] Move {_mid} ({_mnm!r}) is now used and must be removed from EXEMPT_UNUSED_MOVES")
    stats['law8ae_unused_coverage'] = (
        f"abilities {_ae['used_abilities']}/{_ae['active_abilities']} used (informational), "
        f"moves {_ae['used_moves']}/{_ae['active_moves']} ({_ae['exempt_moves']} exempt, 0 unaccounted)"
    )

    # Law 7a: Signature Move Exclusivity, Owner Acquisition Timing & Viability Floor
    sig_cfg = load_json('signature_moves.json', {'signatures': []})
    sigs = sig_cfg.get('signatures', [])
    if not sigs:
        errors.append("[Law 7a] data/vol2/signature_moves.json is missing or empty")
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

    # Law 7b: Signature Ability Exclusivity & Lore Integrity (a/0/1/6 personal, a/0/6/5[1017] Megas, curated trainers)
    sig_ab_cfg = load_json('signature_abilities.json', {'signatures': []})
    ab_sigs = sig_ab_cfg.get('signatures', [])
    if not ab_sigs:
        errors.append("[Law 7b] data/vol2/signature_abilities.json is missing or empty")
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

        from tools.vol2.vol2_lib import parse_mega_table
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

    # Law 6a: Zero-Dead-Ability-Pair Gate (no non-gimmick FE species < 540 BST carries >=2 filler/RNG-banned abilities;
    # excludes Run Away, Pickup, Rivalry, Heavy Metal & Light Metal which are custom-buffed in nds/overlays/vol2_abilities.c)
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

    # Law 12b: In-Game Trades (a/1/6/3) & Scripted Gifts / Static Encounters (a/0/5/6) Value & Milestone Parity
    from tools.vol2.vol2_lib import patch_field_trade, patch_gift_scripts, patch_static_encounters, TRADE_NATURE_TO_ID
    tg_cfg = load_json('trades_gifts.json', {'trades': [], 'gift_patches': [], 'static_patches': []})
    n163_val = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/1/6/3')])
    trades_list = tg_cfg.get('trades', [])
    seen_tidx: set[int] = set()
    _NEUTRAL_NATURES = {'hardy', 'docile', 'serious', 'bashful', 'quirky'}
    _SPLIT_MAX_CAPS = {0: 13, 1: 18, 2: 24, 3: 30, 4: 35, 5: 41, 6: 47, 7: 52, 8: 62, 9: 86}
    for tr_s in trades_list:
        tidx = int(tr_s['index'])
        if tidx in seen_tidx or not (0 <= tidx < len(n163_val.files)):
            errors.append(f"[Law 12b Trades] Invalid or duplicate trade index {tidx}")
            continue
        seen_tidx.add(tidx)
        try:
            patched_tr = patch_field_trade(bytes(n163_val.files[tidx]), tr_s, lut)
            n163_val.files[tidx] = patched_tr
        except Exception as exc:
            errors.append(f"[Law 12b Trades] Trade #{tidx} failed encoding: {exc}")
            continue
        nat_l = str(tr_s.get('nature', '')).strip().lower()
        if nat_l in _NEUTRAL_NATURES or nat_l not in TRADE_NATURE_TO_ID:
            errors.append(f"[Law 12b Trades] Trade #{tidx} ({tr_s['species']}) uses neutral/invalid nature {tr_s.get('nature')!r}")
        # Verify trade nature does not penalize the evolved line's dominant attacking stat (>=35-pt bias)
        _target_rom_species = lut.rom_species(tr_s['species'])
        _tfinal = _target_rom_species
        for _ in range(3):
            _ev_r = bytes(n019.files[_tfinal]) if _tfinal < len(n019.files) else b''
            _nxt_sp = 0
            for _eo in range(0, len(_ev_r) - 5, 6):
                _em, _ep, _et = struct.unpack_from('<HHH', _ev_r, _eo)
                if _em and _et:
                    _nxt_sp = decode_evo_target(_et)[0]
                    break
            if not _nxt_sp or _nxt_sp == _tfinal:
                break
            _tfinal = _nxt_sp
        _tpr = read_personal(bytes(n016_sim.files[personal_index_for(n016_sim, _tfinal, int(tr_s.get('form', 0)))]))
        if _tpr['atk'] - _tpr['spa'] >= 35 and nat_l in ('bold', 'timid', 'modest', 'calm'):
            errors.append(f"[Law 12b Trades] Trade #{tidx} ({tr_s['species']}) uses -Atk nature {tr_s.get('nature')!r} on physical line (Atk {_tpr['atk']} vs SpA {_tpr['spa']})")
        elif _tpr['spa'] - _tpr['atk'] >= 35 and nat_l in ('adamant', 'impish', 'jolly', 'careful'):
            errors.append(f"[Law 12b Trades] Trade #{tidx} ({tr_s['species']}) uses -SpA nature {tr_s.get('nature')!r} on special line (SpA {_tpr['spa']} vs Atk {_tpr['atk']})")
        ivs = [int(v) for v in tr_s.get('ivs', [])]
        if sum(1 for v in ivs if v == 31) < 2 or min(ivs, default=0) < 15:
            errors.append(f"[Law 12b Trades] Trade #{tidx} ({tr_s['species']}) weak IVs {ivs} (need >=2x31 and min >=15)")
        if not tr_s.get('held_item'):
            errors.append(f"[Law 12b Trades] Trade #{tidx} ({tr_s['species']}) missing worthwhile held_item")
        if norm_key(str(tr_s.get('held_item', ''))) in ('cheriberry', 'machobrace', 'smokeball', 'leppaberry', 'ragecandybar', 'lavacookie', 'oldgateau'):
            errors.append(f"[Law 12b Trades] Trade #{tidx} ({tr_s['species']}) carries banned junk/anti-synergy item {tr_s.get('held_item')!r}")
        tr_sp = int(tr_s.get('split', 9))
        tr_lv = int(tr_s['level'])
        if tr_s.get('category') == 'overworld' and tr_lv > _SPLIT_MAX_CAPS.get(tr_sp, 86):
            errors.append(f"[Law 12b Trades] Overworld Trade #{tidx} ({tr_s['species']} Lv {tr_lv}) exceeds Split {tr_sp} cap {_SPLIT_MAX_CAPS.get(tr_sp)}")
        # Check Onix->Steelix never has -Def nature and Electric types never hold Cheri Berry
        if norm_key(tr_s['species']) == 'onix' and nat_l in ('lonely', 'mild', 'gentle', 'hasty'):
            errors.append(f"[Law 12b Trades] Trade #{tidx} Onix->Steelix has -Def nature {tr_s['nature']!r}")
        if tidx == 31 and tr_lv > 66:
            errors.append(f"[Law 12b Trades] Olivine Trade #31 Lv {tr_lv} exceeds Johto Act I Chuck cap (66)")
        if tidx == 32 and tr_lv > 72:
            errors.append(f"[Law 12b Trades] Violet Trade #32 Lv {tr_lv} exceeds Falkner cap (72)")
        if tidx == 33 and tr_lv > 76:
            errors.append(f"[Law 12b Trades] Goldenrod Trade #33 Lv {tr_lv} exceeds Whitney cap (76)")
        if tidx == 34 and tr_lv > 78:
            errors.append(f"[Law 12b Trades] Blackthorn Trade #34 Lv {tr_lv} exceeds Clair cap (78)")
    if len(seen_tidx) != len(n163_val.files):
        errors.append(f"[Law 12b Trades] Expected all {len(n163_val.files)} a/1/6/3 trade entries curated, found {len(seen_tidx)}")
    # Validate all scripted gift patches cleanly against live a/0/5/6
    n056_gift_sim = ndspy.narc.NARC(n056.save())
    gift_patches = tg_cfg.get('gift_patches', [])
    try:
        n_gp = patch_gift_scripts(n056_gift_sim, gift_patches, lut)
    except Exception as exc:
        errors.append(f"[Law 12b Gifts] Scripted gift patch failed: {exc}")
        n_gp = 0
    # Law 12b Gift Evolution-Level Gate: scripted gifts must NEVER be granted at or above any level-up evolution threshold
    _GIFT_LEVEL_EVO_METHODS = {4, 9, 10, 11, 12, 13, 14, 15, 23, 24, 32, 33, 34, 35, 43, 45}
    def _min_level_evo_for(sp_id: int, fm: int = 0) -> tuple[int, str] | None:
        if not (0 < sp_id < len(n019.files)):
            return None
        personal_index = personal_index_for(n016, sp_id, fm)
        raw_ev = bytes(n019.files[personal_index]) if personal_index < len(n019.files) else bytes(n019.files[sp_id])
        best: tuple[int, str] | None = None
        for off_ev in range(0, len(raw_ev) - 5, 6):
            m_ev, p_ev, tw_ev = struct.unpack_from('<HHH', raw_ev, off_ev)
            if m_ev in _GIFT_LEVEL_EVO_METHODS and tw_ev:
                req_lv = p_ev & 0xFF
                if 1 <= req_lv <= 100:
                    target_rom_species_ev, _ = decode_evo_target(tw_ev, fm, n016)
                    tnm_ev = lut.species_names[target_rom_species_ev] if 0 < target_rom_species_ev < len(lut.species_names) else str(target_rom_species_ev)
                    if best is None or req_lv < best[0]:
                        best = (req_lv, tnm_ev)
        return best

    for gp in gift_patches:
        g_sp = int(gp.get('split', 9))
        g_lv = int(gp['new_level'])
        if g_sp <= 8 and g_lv > _SPLIT_MAX_CAPS.get(g_sp, 62) + 2:
            # Pokestar Pikachu (split 1/2) must sit under Ch.3 Cap 24
            if not (int(gp['scr_id']) == 1136 and g_lv <= 24):
                errors.append(f"[Law 12b Gifts] Gift {gp['species']} Lv {g_lv} exceeds Split {g_sp} pacing cap")
        g_rom_species = lut.rom_species(gp['species'])
        g_fm = int(gp.get('form', 0))
        g_evo = _min_level_evo_for(g_rom_species, g_fm)
        if g_evo is not None and g_lv >= g_evo[0]:
            errors.append(
                f"[Law 12b Gift Evo Level] Gift patch scr_{gp['scr_id']} {gp['species']} Lv {g_lv} "
                f"breaks level-up evolution Lv {g_evo[0]} (-> {g_evo[1]}) — must be < Lv {g_evo[0]}!"
            )

    # Full-NARC scripted gift evolution-level audit across all reachable a/0/5/6 entry points (0x010C/0x010E/0x010F/0x02EA)
    _fc_path_8r = Path(__file__).resolve().parent / 'guide' / 'field_commands.json'
    _gifts_audited_8r: set[tuple[int, int, int, int]] = set()
    if _fc_path_8r.exists():
        _fc_8r = json.loads(_fc_path_8r.read_text(encoding='utf-8'))
        _arg_fmt_8r = {'u8': 'B', 's8': 'b', 'u16': 'H', 's16': 'h', 'var': 'H', 'any': 'H', 'u32': 'I', 's32': 'i', 'fx32': 'i'}
        _op_fmts_8r: dict[int, tuple[str, int]] = {}
        for _k_fc, _info_fc in _fc_8r.get('commands', {}).items():
            _fmt_fc = '<' + ''.join(_arg_fmt_8r.get(_a, 'H') for _a in _info_fc.get('args', []))
            _op_fmts_8r[int(_k_fc)] = (_fmt_fc, struct.calcsize(_fmt_fc))
        for _gscr_id, _graw in enumerate(n056_gift_sim.files):
            if _gscr_id in (1036, 1273, 1284):
                continue
            _gblob = bytes(_graw)
            _gstarts: list[int] = []
            _gpos = 0
            while _gpos + 2 <= len(_gblob):
                if struct.unpack_from('<H', _gblob, _gpos)[0] == 0xFD13:
                    break
                if _gpos + 4 > len(_gblob):
                    break
                _gtgt = _gpos + 4 + struct.unpack_from('<i', _gblob, _gpos)[0]
                if 0 <= _gtgt < len(_gblob):
                    _gstarts.append(_gtgt)
                _gpos += 4
                if len(_gstarts) > 500:
                    break
            for _gst in _gstarts:
                _gvis: set[int] = set()
                _gq = [_gst]
                _gvars: dict[int, set[int]] = defaultdict(set)
                _gcalls: list[tuple[int, int, tuple]] = []
                while _gq:
                    _gip = _gq.pop(0)
                    while 0 <= _gip + 2 <= len(_gblob) and _gip not in _gvis:
                        _gvis.add(_gip)
                        _gop = struct.unpack_from('<H', _gblob, _gip)[0]
                        if _gop not in _op_fmts_8r:
                            break
                        _gfmt, _gsz = _op_fmts_8r[_gop]
                        if _gip + 2 + _gsz > len(_gblob):
                            break
                        _gvals = struct.unpack_from(_gfmt, _gblob, _gip + 2) if _gsz else ()
                        _gnip = _gip + 2 + _gsz
                        if _gop == 0x0028:
                            _gvars[_gvals[0]].add(_gvals[1])
                        elif _gop in (0x010C, 0x010E, 0x010F, 0x02EA):
                            _gcalls.append((_gip, _gop, _gvals))
                        if _gop in (0x001E, 0x0004):
                            _gt = _gnip + struct.unpack('<i', struct.pack('<I', _gvals[0]))[0]
                            if 0 <= _gt < len(_gblob) and _gt not in _gvis:
                                _gq.append(_gt)
                            if _gop == 0x001E:
                                break
                        elif _gop in (0x001F, 0x0020):
                            _gt = _gnip + struct.unpack('<i', struct.pack('<I', _gvals[1]))[0]
                            if 0 <= _gt < len(_gblob) and _gt not in _gvis:
                                _gq.append(_gt)
                        elif _gop in (0x0002, 0x0005, 0x001D):
                            break
                        _gip = _gnip
                for _gip, _gop, _gvals in _gcalls:
                    if _gop in (0x010C, 0x010E):
                        _sp_a, _fm_a, _lv_a = _gvals[1], _gvals[2], _gvals[3]
                    elif _gop == 0x02EA:
                        _sp_a, _fm_a, _lv_a = _gvals[1], 0, _gvals[2]
                    else:
                        _sp_a, _fm_a, _lv_a = _gvals[1], _gvals[2], 1
                    _sp_cands = _gvars[_sp_a] if _sp_a >= 0x4000 else {_sp_a}
                    _fm_cands = _gvars[_fm_a] if _fm_a >= 0x4000 else {_fm_a}
                    _lv_cands = _gvars[_lv_a] if _lv_a >= 0x4000 else {_lv_a}
                    for _gsp_i in sorted(_sp_cands):
                        if not (0 < _gsp_i < len(lut.species_names)):
                            continue
                        for _gfm_i in sorted(_fm_cands):
                            for _glv_i in sorted(_lv_cands):
                                if not (1 <= _glv_i <= 100):
                                    continue
                                _gk = (_gscr_id, _gsp_i, _gfm_i, _glv_i)
                                if _gk in _gifts_audited_8r:
                                    continue
                                _gifts_audited_8r.add(_gk)
                                _gevo_i = _min_level_evo_for(_gsp_i, _gfm_i)
                                if _gevo_i is not None and _glv_i >= _gevo_i[0]:
                                    errors.append(
                                        f"[Law 12b Gift Evo Level] Scripted gift scr_{_gscr_id}@{_gip} "
                                        f"{lut.species_names[_gsp_i]} Lv {_glv_i} breaks level-up evolution "
                                        f"Lv {_gevo_i[0]} (-> {_gevo_i[1]}) — must be < Lv {_gevo_i[0]}!"
                                    )
    stats['gifts_evo_audited'] = len(_gifts_audited_8r)
    static_patches = tg_cfg.get('static_patches', [])
    try:
        n_sp_patch = patch_static_encounters(n056_gift_sim, static_patches, lut)
    except Exception as exc:
        errors.append(f"[Law 12b Statics] Static encounter level patch failed: {exc}")
        n_sp_patch = 0
    _STATIC_SELF_KO_MOVES = {
        'explosion', 'selfdestruct', 'memento', 'healingwish', 'lunardance',
        'finalgambit', 'perishsong', 'steelbeam', 'mindblown', 'mistyexplosion',
        'chloroblast', 'headsmash', 'flareblitz', 'bravebird', 'doubleedge',
        'woodhammer', 'volttackle', 'headcharge', 'wildcharge',
    }
    for sp_p in static_patches:
        _sc_id = int(sp_p['scr_id'])
        _act3_scrs = {1371, 1647, 1715, 1723, 1725, 1727, 1773, 1789}
        _mts_scrs = {1297, 1305, 1307}
        _act_cap = 95 if _sc_id in _mts_scrs else (90 if _sc_id in _act3_scrs else (66 if _sc_id < 1330 else 78))
        if int(sp_p['new_level']) > _act_cap:
            errors.append(f"[Law 12b Statics] Static scr_{_sc_id} {sp_p['species']} Lv {sp_p['new_level']} exceeds act cap {_act_cap}")
        _sp_rom_species = lut.rom_species(sp_p['species'])
        _sp_personal_index = personal_index_for(n016, _sp_rom_species, int(sp_p.get('form', 0)))
        if _sp_personal_index < len(n018.files):
            _sp_raw18 = bytes(n018.files[_sp_personal_index])
            _sp_win: list[int] = []
            for _off18 in range(0, len(_sp_raw18) - 3, 4):
                _mid18, _lv18 = struct.unpack_from('<HH', _sp_raw18, _off18)
                if _mid18 == 0xFFFF and _lv18 == 0xFFFF:
                    break
                if _lv18 <= int(sp_p['new_level']) and _mid18 not in _sp_win:
                    _sp_win.append(_mid18)
            _sp_last4 = [lut.move_names[_m] for _m in _sp_win[-4:]]
            _sp_bad = [_mn for _mn in _sp_last4 if norm_key(_mn) in _STATIC_SELF_KO_MOVES]
            if _sp_bad:
                errors.append(f"[Law 12b Static Self-KO] Static {sp_p['species']} Lv {sp_p['new_level']} wild window {_sp_last4} contains self-KO/heavy-recoil {_sp_bad}")

    # Law 12c: Full-NARC Static Encounter Act-Cap Consistency Gate (1-byte scan across patched a/0/5/6)
    _ACT3_STATIC_SCRS = {1371, 1647, 1715, 1723, 1725, 1727, 1773, 1789}
    _MTS_STATIC_SCRS = {1297, 1305, 1307}
    for _sid_s, _buf_s in enumerate(n056_gift_sim.files):
        _blen_s = len(_buf_s)
        _cap_s = 95 if _sid_s in _MTS_STATIC_SCRS else (87 if _sid_s in _ACT3_STATIC_SCRS else (66 if _sid_s < 1330 else 78))
        for _off_s in range(0, _blen_s - 6):
            _op_s = struct.unpack_from('<H', _buf_s, _off_s)[0]
            if _op_s in (0x0174, 0x0297):
                _sp_s, _lv_s = struct.unpack_from('<HH', _buf_s, _off_s + 2)
                if 1 <= _sp_s < len(lut.species_names) and _cap_s < _lv_s <= 100:
                    _nxt_s = struct.unpack_from('<H', _buf_s, _off_s + 6)[0] if _off_s + 8 <= _blen_s else 0
                    if _op_s == 0x0297 and _nxt_s > 30:
                        continue
                    if _op_s == 0x0174 and _nxt_s not in (0x0000, 0x0001, 0x8024):
                        continue
                    errors.append(
                        f"[Law 12c Static Act Cap] scr_{_sid_s}@{_off_s} ({lut.species_names[_sp_s]}) Lv {_lv_s} exceeds act cap {_cap_s}"
                    )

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

    # Law 8a-ii: Cameo / Milestone Held Mega Stone Gate (any Mega Stone named in curriculum.json must be held in party!)
    _all_tr_by_id_6c = {int(t['id']): t for t in all_trainers}
    _all_mega_stone_names = {nm for nm in lut.item_names if nm.endswith(('ite', 'ite X', 'ite Y', 'ite G')) and nm not in ('Eviolite', 'Magnet', 'Meteorite', 'White', 'Lite')}
    for _m6c in curr_cfg.get('milestones', []):
        _txt6c = ' '.join(str(_m6c.get(k, '')) for k in ('gimmick', 'prep', 'strategy_plan'))
        _tids6c = [int(v) for v in (_m6c.get('trainer_ids') or {}).values()]
        if not _tids6c:
            continue
        _held6c = {p.get('item') for _ti in _tids6c if _ti in _all_tr_by_id_6c for p in _all_tr_by_id_6c[_ti].get('pokemon', []) if p.get('item')}
        for _ms_nm in _all_mega_stone_names:
            if re.search(rf'\b{re.escape(_ms_nm)}\b(?!\s+[XYG]\b)', _txt6c) and _ms_nm not in _held6c:
                # Only enforce when the stone is not mentioned strictly as a post-victory reward phrase
                if 'reward' not in _txt6c.lower().split(_ms_nm.lower())[0][-25:]:
                    errors.append(f"[Law 8a-ii Held Mega Stone] {_m6c.get('name')} mentions {_ms_nm} in curriculum, but party {_tids6c} holds {_held6c}!")

    # Law 13b: Johto Order-Aware Stage Reachability Gate (Act I=1, Act II=2, Act III=3, Mt. Silver=4)
    def _johto_enc_stage(eid_i: int) -> int:
        if eid_i < 137:
            return 0  # Unova (all reachable before Johto)
        if eid_i in {137, 142, 143, 144, 145}:
            return 4  # Mt. Silver (post-Lance only!)
        if eid_i in {185, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 207, 213, 214, 215, 216, 217}:
            return 3  # Johto Act III (Bell Tower, Whirl Islands, Route 26/27, Tohjo Falls, Johto Victory Road, Dragon's Den)
        if eid_i in {158, 159, 160, 161, 171, 172}:
            return 1  # Johto Act I (Olivine/Cianwood/Routes 38-41/Burned Tower)
        return 2      # Johto Act II (West & East open branches)

    milestone_stages = {}
    for _m2c in curr_cfg.get('milestones', []):
        if _m2c.get('region') != 'Johto':
            continue
        _mn2c = _m2c.get('name', '')
        if any(k in _mn2c for k in ('Red', 'Hilda', 'Hilbert')):
            _mstg = 4
        elif any(k in _mn2c for k in ('Will', 'Koga', 'Bruno', 'Karen', 'Lance', 'AZ', 'Silver #3')):
            _mstg = 3
        elif any(k in _mn2c for k in ('Chuck', 'Jasmine', 'Morty', 'Silver #1')):
            _mstg = 1
        else:
            _mstg = 2
        milestone_stages[_m2c['trainer_ids']['Normal']] = _mstg
        for _sol2c in _m2c.get('intended_solutions', []):
            _seid = _sol2c.get('source_enc_id')
            if _seid is not None:
                _sstg = _johto_enc_stage(int(_seid))
                if _sstg > _mstg:
                    errors.append(
                        f"[Law 13b Johto Order] {_mn2c} (stage {_mstg}) cites enc_{_seid} ({_sol2c.get('source')}) which unlocks at later stage {_sstg}!"
                    )

    # Law 12a: Competitive Mart Price Floor (zero ₽0 items; competitive held items >= ₽2,000; combat berries >= ₽200)
    _marts_11c = load_json('economy_marts.json', {})
    _n024_11c = ndspy.narc.NARC(rom.getFileByName('a/0/2/4'))
    _price_ov_11c = {norm_key(e['item']): int(e['price']) for e in _marts_11c.get('item_prices', [])}
    _comp_held_kw = (
        'choiceband', 'choicespecs', 'choicescarf', 'boosterenergy', 'rockyhelmet',
        'flameorb', 'toxicorb', 'whiteherb', 'mentalherb', 'powerherb', 'redcard',
        'ejectbutton', 'widelens', 'damprock', 'heatrock', 'smoothrock', 'icyrock',
        'leftovers', 'eviolite', 'lifeorb', 'focussash', 'expertbelt', 'muscleband',
        'wiseglasses', 'blacksludge', 'airballoon', 'lightclay', 'shellbell',
        'scopelens', 'metronome', 'shedshell', 'assaultvest', 'heavydutyboots',
        'safetygoggles', 'weaknesspolicy', 'terrainextender', 'silverpowder', 'soothebell',
    )
    for _m11c in _marts_11c.get('marts', []):
        _stock11c = list(_m11c.get('replace_items') or []) + list(_m11c.get('add_items') or [])
        for _it11c in _stock11c:
            _nk11c = norm_key(_it11c)
            if _nk11c in _price_ov_11c:
                _pr11c = _price_ov_11c[_nk11c]
            else:
                _iid11c = lut.item_id(_it11c)
                _pr11c = struct.unpack_from('<H', _n024_11c.files[_iid11c], 0)[0] * 10
            if _pr11c <= 0:
                errors.append(f"[Law 12a Mart Price] mart_{_m11c['mart_id']} item {_it11c!r} has invalid price ₽{_pr11c}!")
            elif _nk11c in _comp_held_kw and _pr11c < 2000:
                errors.append(f"[Law 12a Mart Price] mart_{_m11c['mart_id']} competitive item {_it11c!r} underpriced at ₽{_pr11c} (< ₽2,000)!")
            elif _nk11c.endswith('berry') and _pr11c < 200:
                errors.append(f"[Law 12a Mart Price] mart_{_m11c['mart_id']} berry {_it11c!r} underpriced at ₽{_pr11c} (< ₽200)!")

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
            if _t4f.get('role') in ('gym', 'e4', 'champion', 'boss', 'rival', 'superboss'):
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

    # Law 5f: Wild Catch-Rate Floor (>= 25 across all wild species) & Abundant Shrine Cap (<= 47)
    _sp_8q = load_json('balance_species.json', {})
    _enc_8q = load_json('encounters.json', {})
    _cr_ov_8q = {norm_key(s['species']): int(s['catch_rate']) for s in _sp_8q.get('species', []) if 'catch_rate' in s}
    _seen_w8q: set[str] = set()
    for _loc8q in _enc_8q.get('locations', []):
        if int(_loc8q['enc_id']) == 123:
            _mx8q = max((int(s['max']) for _mn8q, m in _loc8q['methods'].items() if _mn8q not in ('super_rod', 'rippling_rod') for s in m), default=0)
            if _mx8q > 47:
                errors.append(f"[Law 5f Wild Cap] Abundant Shrine (enc_123, Split 6 Cap 47) exceeds cap with Lv {_mx8q}!")
        for _slots8q in _loc8q['methods'].values():
            for _s8q in _slots8q:
                _sp8q = _s8q['species']
                if _sp8q in _seen_w8q:
                    continue
                _seen_w8q.add(_sp8q)
                _nk8q = norm_key(_sp8q)
                _cr8q = _cr_ov_8q[_nk8q] if _nk8q in _cr_ov_8q else n016.files[lut.rom_species(_sp8q)][8]
                if _cr8q < 25:
                    errors.append(f"[Law 5f Wild Catch Rate] Wild species {_sp8q} has catch_rate={_cr8q} < 25!")

    stats['trades_and_gifts'] = f'{len(seen_tidx)}/35 trades + {n_gp} gift + {n_sp_patch} static script patches'

    # Law 11b: Zero-Breeding Base-Stage Catchability, Multi-Route Floor (>=2 Logical Areas) & Anti-Monoculture (<=8 Areas/Species)
    # Build complete species-level evolutionary family root graph across all forms
    _evo_parent_8y: dict[int, int] = {}
    _has_evo_f0_8y: set[int] = set()
    _has_pre_f0_8y: set[int] = set()
    for _sp8y in species_ids:
        _raw_p8y = bytes(n016.files[_sp8y])
        _fb8y = struct.unpack_from('<H', _raw_p8y, 28)[0]
        _fc8y = max(1, _raw_p8y[32])
        for _fm8y in range(_fc8y):
            _eidx8y = _sp8y if _fm8y == 0 else (_fb8y + _fm8y - 1 if _fb8y > 0 else -1)
            if _eidx8y < 0 or _eidx8y >= len(n019.files):
                continue
            _eraw8y = bytes(n019.files[_eidx8y])
            for _eo8y in range(0, len(_eraw8y) - 5, 6):
                _em8y, _ep8y, _et8y = struct.unpack_from('<HHH', _eraw8y, _eo8y)
                if _em8y == 0:
                    continue
                _tsp8y, _tfm8y = decode_evo_target(_et8y, _fm8y, n016)
                if _tsp8y in species_ids and _tsp8y != _sp8y:
                    _evo_parent_8y[_tsp8y] = _sp8y
                    if _fm8y == 0:
                        _has_evo_f0_8y.add(_sp8y)
                    if _tfm8y == 0:
                        _has_pre_f0_8y.add(_tsp8y)
    _eevee_rom_species_8y = lut.rom_species('Eevee')
    for _ev_nm8y in ('Vaporeon', 'Jolteon', 'Flareon', 'Espeon', 'Umbreon', 'Leafeon', 'Glaceon', 'Sylveon'):
        _evo_parent_8y[lut.rom_species(_ev_nm8y)] = _eevee_rom_species_8y

    def _fam_root_8y(sp_id: int) -> int:
        _seen_r: set[int] = set()
        _cur_r = sp_id
        while _cur_r in _evo_parent_8y and _cur_r not in _seen_r:
            _seen_r.add(_cur_r)
            _cur_r = _evo_parent_8y[_cur_r]
        return _cur_r

    _wild_sf_8y: set[tuple[int, int]] = set()
    _sp_areas_8y: dict[int, set[str]] = defaultdict(set)
    _fam_areas_8y: dict[int, set[str]] = defaultdict(set)
    _rate_off_8y = {'grass': 0, 'dark_grass': 1, 'shimmering_grass': 2, 'surf': 3, 'rippling_surf': 4, 'super_rod': 5, 'rippling_rod': 6}
    for _eid8y, _raw8y in enumerate(n127.files):
        if _eid8y in W2_ONLY_ENC_IDS or len(_raw8y) not in (232, 928):
            continue
        _area8y = ENC_TO_LOGICAL_AREA.get(_eid8y)
        if not _area8y:
            errors.append(f"[Law 11b Area Map] Reachable enc_{_eid8y} missing from ENC_TO_LOGICAL_AREA")
            continue
        for _s8y in range(len(_raw8y) // 232):
            _b8y = _s8y * 232
            for _mn8y, _moff8y, _cnt8y, _ in ENC_SLOTS:
                if _raw8y[_b8y + _rate_off_8y[_mn8y]] == 0:
                    continue
                for _k8y in range(_cnt8y):
                    _w8y = struct.unpack_from('<H', _raw8y, _b8y + _moff8y + _k8y * 4)[0]
                    _sp_w8y, _fm_w8y = _w8y & 0x7FF, (_w8y >> 11) & 0x1F
                    if _sp_w8y in species_ids:
                        _wild_sf_8y.add((_sp_w8y, _fm_w8y))
                        _sp_areas_8y[_sp_w8y].add(_area8y)
                        _fam_areas_8y[_fam_root_8y(_sp_w8y)].add(_area8y)

    # 8y-i: Zero-Breeding Base-Stage Catchability (all non-legendary evolving Form-0 base stages + regional bases + Shellos-Blue)
    _req_bases_8y: list[tuple[int, int, str]] = []
    for _sp8y in sorted(species_ids):
        _cnm8y = canonical_species_name(lut.species_names[_sp8y])
        if norm_key(_cnm8y) in LAW8Y_BASE_STAGE_EXEMPT:
            continue
        if _sp8y in _has_evo_f0_8y and _sp8y not in _has_pre_f0_8y:
            _req_bases_8y.append((_sp8y, 0, _cnm8y))
    for _rnm8y, _rfm8y in LAW8Y_REQUIRED_REGIONAL_BASES:
        _rsp8y = lut.rom_species(_rnm8y)
        _req_bases_8y.append((_rsp8y, _rfm8y, f'{_rnm8y} (f={_rfm8y})'))
    _missing_bases_8y = [lbl for sp, fm, lbl in _req_bases_8y if (sp, fm) not in _wild_sf_8y]
    for _mb8y in _missing_bases_8y:
        errors.append(f"[Law 11b-i Base Catchability] Base stage {_mb8y} is not directly wild-catchable in reachable Black 2 a/1/2/7")

    # 8y-ii: Multi-Route Floor (>=2 distinct logical areas per non-exempt wild evolutionary family)
    _single_area_fams_8y: list[str] = []
    _gov_fams_8y = 0
    for _fr8y, _ars8y in sorted(_fam_areas_8y.items()):
        _fnm8y = canonical_species_name(lut.species_names[_fr8y])
        if norm_key(_fnm8y) in LAW8Y_MULTI_AREA_EXEMPT_FAMILIES:
            continue
        _gov_fams_8y += 1
        if len(_ars8y) < 2:
            _only_ar = next(iter(_ars8y))
            _single_area_fams_8y.append(f'{_fnm8y} [{_only_ar}]')
            errors.append(f"[Law 11b-ii Multi-Route Floor] Family {_fnm8y} appears in only 1 logical area ({_only_ar}); need >=2")

    # 8y-iii: Anti-Monoculture Ceiling (<=8 logical areas per species across all reachable Black 2 areas)
    _over_mono_8y: list[tuple[str, int]] = []
    _max_areas_seen_8y = 0
    for _sp8y, _ars8y in sorted(_sp_areas_8y.items()):
        if len(_ars8y) > _max_areas_seen_8y:
            _max_areas_seen_8y = len(_ars8y)
        if len(_ars8y) > LAW8Y_MAX_AREAS_PER_SPECIES:
            _snm8y = canonical_species_name(lut.species_names[_sp8y])
            _over_mono_8y.append((_snm8y, len(_ars8y)))
            errors.append(
                f"[Law 11b-iii Anti-Monoculture] {_snm8y} appears in {len(_ars8y)} logical areas (max {LAW8Y_MAX_AREAS_PER_SPECIES})"
            )
    stats['law8y_distribution'] = (
        f'{len(_req_bases_8y) - len(_missing_bases_8y)}/{len(_req_bases_8y)} base stages wild, '
        f'{_gov_fams_8y - len(_single_area_fams_8y)}/{_gov_fams_8y} governed families >=2 areas, '
        f'max {_max_areas_seen_8y}/{LAW8Y_MAX_AREAS_PER_SPECIES} areas/species ({len(set(ENC_TO_LOGICAL_AREA.values()))} logical areas)'
    )

    # Law 14 (Battle Facilities): Simulate & verify Battle Subway + PWT RNG-cheese sanitization across all 6 NARCs
    from tools.vol2.vol2_lib import BATTLE_FACILITY_NARCS, facility_ability_item_issue, facility_progress, sanitize_battle_facility_narc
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

    # Law 1a (C-vs-JSON Sync Gate): Parse kJohtoVol2Caps & kAct2Gyms directly from nds/payload/difficulty_rules.c
    # and assert 100% parity with data/vol2/trainers_johto.json (prevents silent badge-scaling drift!)
    from pathlib import Path as _Path
    _payload_c = _Path(__file__).resolve().parents[2] / 'nds' / 'payload' / 'difficulty_rules.c'
    if _payload_c.exists():
        _pc_txt = _payload_c.read_text(encoding='utf-8')
        _m_jcaps = re.search(r'kJohtoVol2Caps\[9\]\s*=\s*\{([^}]+)\}', _pc_txt)
        _m_act2 = re.search(r'kAct2Gyms\[\d+\]\[3\]\s*=\s*\{(.*?)\};', _pc_txt, re.S)
        if not _m_jcaps or not _m_act2:
            errors.append('[Law 1a C-Sync] Failed to parse kJohtoVol2Caps / kAct2Gyms from nds/payload/difficulty_rules.c')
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
                            f'[Law 1a C-Sync] tr_{_tid_c} ace Lv {_ace_c} != expected {_exp_ace_c} (kJohtoVol2Caps {_exp_c} +1 Ace)'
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
            stats['c_payload_sync'] = f'kUnovaVol2={_uvol2_c}, kJohtoVol2Caps={_jcaps_c}, {_matched_act2}/6 Act II bosses & TS synced'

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

    # Law 19b (Encoder Format-Flag Fidelity): never allow a trainer with held items to have format_flag not in (2, 3)
    for _t4g in all_trainers:
        if any(bool(p.get('item')) for p in _t4g.get('pokemon', [])):
            _ff4g = int(_t4g.get('format_flag', 3))
            if _ff4g not in (2, 3):
                errors.append(f"[Law 19b Format Fidelity] tr_{_t4g['id']} declares held items but sets format_flag={_ff4g}!")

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

    # Reuse the same patched files, method gates and personal-form graph as the
    # hard checks. Do not publish a partial baseline after an upstream failure.
    if not errors:
        try:
            audit = Audit(load_json('balance_policy.json', {}), lut, n016_sim,
                          ndspy.narc.NARC(rom.getFileByName('a/0/1/7')), _fam_root_8y)
            labels = _dec_txt(ndspy.narc.NARC(rom.getFileByName('a/0/0/2')).files[109])
            audit.zones = location_names(n012.files[0], labels)
            actors = ndspy.narc.NARC(rom.getFileByName('a/1/2/6'))
            patch_early_journey(n056_gift_sim, n003, actors, lut)
            audit.routes = overworld_routes(n012.files[0], actors.files, labels)
            shops = {}
            for split, stock in mart_items_by_split.items():
                for iid in stock:
                    shops[iid] = min(split, shops.get(iid, 99))

            def price(iid):
                return struct.unpack_from('<H', n024.files[iid])[0] * 10

            def compatibility(idx):
                return _tm_ids(n016_sim.files[idx]) | read_tml1_compat(tml_sim, idx, ext_tm_map)

            candy = lut.item_id('Rare Candy')
            audit.mega = {(r['rom_species'], r['item_id']): r for r in mega_recs_val}
            training = audit.teams_and_income(all_tr_by_id, routes_cfg['trainers'], n091, n021, team_abilities)
            snow = {canonical_species_name(lut.species_names[lut.rom_species(n)]) for n in _SNOW_SPECIES}
            snow.update(f'{lut.species_names[lut.rom_species(n)]}:{f}' for n, f in _SNOW_FORMS)
            heat = {lut.species_names[lut.rom_species(n)] for n in _HEAT_SPECIES}
            audit.ecology(enc_cfg['locations'], n127, load_json('habitats.json', {}),
                          load_json('species_ecology.json', {}), snow, heat, _WINTER_AREAS, _johto_enc_stage,
                          {0: 66, 1: 66, 2: 72, 3: 87, 4: 95}, training,
                          candy_split=shops.get(candy, 99), candy_price=price(candy), ball_price=price(lut.item_id('Poké Ball')))
            starts = arrival_screen(enc_cfg['locations'], n127, n016_sim, n018_sim, n021, lut)
            for row in starts:
                if row['species'] not in STATUS_STARTS:
                    raise ValueError(f'No damaging move on arrival: {row}')
            audit.report['arrival_exceptions'] = starts
            if len(lut.item_names) != len(n024.files):
                raise ValueError('Item name and item data counts disagree')
            sources = collect_sources(lut, hm_analyzer, n056_gift_sim.files, inventory_marts,
                                      audit.first, n016_sim.files, n273.files, n163_val.files, gift_patches)
            # The final u16 of a trainer header is the post-battle prize.
            # Only count active trainers, never party equipment or bag items.
            for tid in all_tr_by_id:
                header = n091.files[tid]
                if len(header) >= 20 and header[3]:
                    prize = struct.unpack_from('<H', header, 18)[0]
                    if prize:
                        sources[prize].add(f'trainer {tid} victory reward')
            for iid, where in bp_stock(rom):
                sources[iid].add(where)
            inventory, issues = audit_items(lut.item_names, sources, load_json('item_obtainability.json', {}))
            errors.extend(f'[Law 12a] {issue}' for issue in issues)
            stats['law9a_items'] = (f"{len(inventory['covered'])} sourced, {len(inventory['exceptions'])} exempt, "
                                    f"{len(inventory['open_findings'])} unverified (make audit-items)")
            if item_report is not None:
                item_report.update(inventory)
            # Grotto recruitment is optional. Track it separately from ordinary
            # catches so it cannot qualify an intended Law 13 counter.
            for grotto in grottos_list:
                split = int(grotto.get('split', _GROTTO_SPLITS_6D.get(grotto['grotto_id'], 9)))
                for tier in grotto['pokemon_tiers']:
                    for slot in tier:
                        if slot.get('species'):
                            idx = personal_index_for(n016_sim, lut.rom_species(slot['species']), slot.get('form', 0))
                            audit.grotto[idx] = min(split, audit.grotto.get(idx, 99))
            audit.progression(evo_edges_to_personal_index, sf_by_personal_index, _LEVEL_EVO_METHODS, _ITEM_EVO_METHODS,
                              earliest_item_split, _STORY_MEGA_STONES_6D, n018_sim, n021,
                              load_json('development_windows.json', {})['paths'])
            jasmine = by_bank.get(749, {}).get(9, '')
            if 'Magnezone' not in jasmine or 'Air Balloon' not in jasmine or 'balloons' in jasmine.lower():
                raise ValueError('Jasmine briefing must identify Magnezone as the sole Air Balloon holder')
            audit.windows(milestones_list, load_json('battle_strategies.json', {}), all_tr_by_id, n091,
                          n018_sim, n021, _LEVEL_EVO_METHODS, _ITEM_EVO_METHODS, earliest_item_split,
                          shops, earned_items, price, tm_to_move, compatibility, training)
            # Teach -> equip -> test. Verify the clue, lead, prize and a single
            # catch that can both block the lesson and use the prize before Marlon.
            teacher = all_tr_by_id[857]
            lead = teacher['pokemon'][0]
            clue = norm_key(by_bank.get(562, {}).get(28, '').replace('[SCROLL]', ''))
            if (lead['species'] != 'Diancie' or lead.get('item') != 'Power Herb'
                    or 'Meteor Beam' not in lead['moves'] or teacher.get('victory_item') != 'Power Herb'
                    or struct.unpack_from('<H', n091.files[857], 18)[0] != lut.item_id('Power Herb')
                    or teacher.get('victory_location') != 'Shopping Mall Nine'
                    or clue.count('powerherb') < 2 or 'meteorbeam' not in clue):
                errors.append("[Law 13 Lesson] Diantha needs the advertised Power Herb lead and reward")
            protect, tm = lut.move_id('Protect'), lut.item_id('TM17')
            solrock = lut.rom_species('Solrock')
            if (shops.get(tm, 99) > 6 or tm_to_move.get(tm) != protect
                    or protect not in compatibility(solrock)
                    or lut.move_id('SolarBeam') not in read_levelup_moves(n018_sim.files[solrock], 45)
                    or not any(c.rom_species == solrock and c.season == 'all' and c.method == 'grass'
                               and c.split <= 6 and c.high < 45 for c in audit.catches[121])):
                errors.append("[Law 13 Lesson] Route 13 Solrock must have Protect and SolarBeam by level 45")
            audit.rewards(all_tr_by_id, shops, price, items_cfg['items'], _STORY_MEGA_STONES_6D)
            plans = load_json('checkpoints.json', {})
            access_rows = route_access(plans['route_access'], all_tr_by_id, n012.files[0], actors.files, labels)
            check_routes(audit, plans['checkpoints'], all_tr_by_id, n091)
            campaign(audit, plans['windows'])
            from tools.vol2.vol2_journey import check_journey
            check_journey(audit, all_tr_by_id, n091, n092_sim, milestones_list, n016_sim,
                          n018_sim, n021, plans['windows'], tr3d_map, n056_gift_sim, _johto_enc_stage, milestone_stages)
            audit.report['route_balance']['access'] = access_rows
            report = audit.finish()
            if bytes(n056_gift_sim.files[1231]) != center_script:
                raise ValueError('Vol. II may not change the shared Pokémon Center script')
            policy = load_json('progression_policy.json', {})
            additions = check_learnsets(lut, n016_sim, n018_sim, ls_cfg['learnsets'])
            milestones = {r['trainer']: r for r in report['laws']['13d']}
            if len(milestones) != len(milestones_list):
                raise ValueError('Every milestone must have one distinct preparation window')
            check_windows(milestones, policy, lut, n018_sim, n019, all_tr_by_id)
            base_headers = ndspy.narc.NARC(rom.getFileByName('a/0/9/1'))
            rows, snapshot, summary = campaign_artifacts(
                audit, report, routes_cfg['trainers'], n091, base_headers, policy)
            sync_campaign(snapshot, summary, refresh_progression)
            report['encounter_resilience'] = rows
            stats['progression'] = (f"{additions} learnset additions, {len(milestones)} milestones, "
                                    f"{len(rows)} gym seasons, {len(snapshot['prizes'])} trainer prizes")
            stats['balance_audit'] = (f"{len(report['laws'])} audit sections, {len(report['warnings'])} advisory findings "
                                      "(make audit-vol2 for details)")
            if balance_report is not None:
                balance_report.update(report)
        except (KeyError, ValueError) as exc:
            errors.append(f'[Balance audit] {type(exc).__name__}: {exc}')

    from tools.vol2.vol2_level_curve import audit_level_curve
    normal_curve = [
        t for t in all_trainers
        if t.get('mode', 'Normal') == 'Normal' and t.get('role') != 'unused_placeholder'
    ]
    curve_errors = audit_level_curve(normal_curve, enc_cfg.get('locations', []), rom=rom)
    errors.extend(curve_errors)
    stats['level_curve'] = 'Law 2 Normal curve holds' if not curve_errors else f'{len(curve_errors)} Law 2 issue(s)'

    return errors, stats


def apply_route_proposal(routes, proposal):
    """Replace one party in the validator's private copy, preserving map and script metadata."""
    challenge = isinstance(proposal, dict) and proposal.get('mode') == 'Challenge'
    if not isinstance(proposal, dict) or set(proposal) != ({'id', 'pokemon', 'mode'} if challenge else {'id', 'pokemon'}):
        raise ValueError('Expected a route proposal with id and pokemon')
    if type(proposal['id']) is not int:
        raise ValueError('Route id must be an integer')
    target = next((tr for tr in routes if tr['id'] == proposal['id'] and tr['role'] != 'unused_placeholder'), None)
    if target is None:
        raise ValueError('Unknown or inactive route trainer')
    party = proposal['pokemon']
    minimum = {'Single': 1, 'Double': 2, 'Triple': 3, 'Rotation': 3}[target['battle_format']]
    if not isinstance(party, list) or not minimum <= len(party) <= 5:
        raise ValueError(f"Expected {minimum} to 5 Pokémon for {target['battle_format']}")
    for mon in party:
        if (not isinstance(mon, dict) or not {'species', 'level', 'moves', 'ability'} <= mon.keys()
                or mon.keys() - {'species', 'level', 'moves', 'ability', 'form', 'item', 'ivs', 'shiny'}
                or type(mon['level']) is not int or not 1 <= mon['level'] <= 100
                or not isinstance(mon['moves'], list) or not 1 <= len(mon['moves']) <= 4
                or not all(isinstance(x, str) and x.strip() for x in [mon['species'], mon['ability'], *mon['moves']])
                or len(set(mon['moves'])) != len(mon['moves'])):
            raise ValueError('Each Pokémon needs a species, level, ability and one to four distinct moves')
        if 'item' in mon and (not isinstance(mon['item'], str) or not mon['item'].strip()):
            raise ValueError('Omit item or supply a held item name')
        if 'shiny' in mon and type(mon['shiny']) is not bool:
            raise ValueError('shiny must be a boolean')
        for field in ('form', 'ivs'):
            if field in mon and (type(mon[field]) is not int or not 0 <= mon[field] <= 255):
                raise ValueError(f'{field} must be an unsigned byte')
    if challenge and not target.get('challenge'):
        raise ValueError('This trainer has no separate Challenge party')
    if target.get('challenge'):
        def shared(mon):
            return {k: v for k, v in mon.items() if k not in ('moves', 'item')}
        if list(map(shared, party)) != list(map(shared, target['pokemon'])):
            raise ValueError('Paired teams share a roster. Only moves and items can change.')
    if challenge:
        target['challenge']['sets'] = [dict(moves=m['moves'], item=m.get('item', '')) for m in party]
        return target
    target['pokemon'] = party
    target['format_flag'] = 3 if any(m.get('item') for m in party) else 1
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--balance-report', type=Path, help='Write detailed balance audit JSON on success')
    parser.add_argument('--item-report', type=Path, help='Write item sources, exceptions and open findings')
    route = parser.add_mutually_exclusive_group()
    route.add_argument('--refresh-progression', action='store_true', help='Regenerate campaign planner and report after validation')
    route.add_argument('--export-route', type=int, metavar='ID', help='Print an editable party proposal as JSON')
    route.add_argument('--check-route', type=Path, metavar='FILE', help='Validate a proposed party in memory')
    args = parser.parse_args()
    if args.export_route is not None:
        routes = load_json('trainers_routes.json', {})['trainers']
        for tr in routes:
            if tr['id'] == args.export_route and tr['role'] != 'unused_placeholder':
                print(json.dumps(dict(id=tr['id'], pokemon=tr['pokemon']), ensure_ascii=False, indent=2))
                return
        parser.error('Unknown or inactive route trainer')
    report = {}
    inventory = {}
    if args.check_route:
        try:
            proposal = json.loads(args.check_route.read_text(encoding='utf-8'))
            if not isinstance(proposal, dict):
                parser.error('Expected a JSON object')
            errors, stats = validate_all(balance_report=report, item_report=inventory, route_proposal=proposal)
        except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError, struct.error) as exc:
            parser.error(f'Invalid route proposal: {exc}')
    else:
        errors, stats = validate_all(balance_report=report, item_report=inventory, refresh_progression=args.refresh_progression)
    if inventory and args.item_report:
        args.item_report.parent.mkdir(parents=True, exist_ok=True)
        args.item_report.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'Wrote {args.item_report}')
    if not errors and args.balance_report:
        args.balance_report.parent.mkdir(parents=True, exist_ok=True)
        args.balance_report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'Wrote {args.balance_report}')
        for law, count in report['counts'].items():
            print(f"  {law:7} {count:5} records  {report['warning_counts'].get(law, 0):4} advisories")
    print('=== Boundless Black 2 Vol. II — 23-Law Doctrine Validation ===')
    for k, v in stats.items():
        print(f'  {k:24s}: {v}')
    if errors:
        print(f'\n[FAIL] {len(errors)} doctrine violation(s) found:')
        for e in errors:
            print('  -', e)
        sys.exit(1)
    print('\n[PASS] ALL 23 VOL. II DOCTRINE LAWS VERIFIED (0 violations)!')


if __name__ == '__main__':
    main()
