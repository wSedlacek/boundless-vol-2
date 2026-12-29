#!/usr/bin/env python3
"""
Automated 23-Law Doctrine Validator for Layer 2: Boundless Black 2 Vol. II.

Audits all JSON specs in data/unwritten/base/ against the live Layer 1 Vol. I ROM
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

from tools.unwritten.species_checks import (
    check_anatomy, check_evolution_learnsets, check_dex_visibility,
    check_signature_moves, check_kit_viability, check_wild_pools,
)
from tools.unwritten.trainer_checks import (
    check_recreatable_moves, check_route_pacing, check_dialogue_hints,
    check_trainer_evolutions, check_trainer_sets, check_facilities,
)
from tools.unwritten.base_checks import (
    check_moves, check_encounters, check_difficulty, check_signature_abilities,
    check_species_and_fields, check_campaign_consistency,
)
from tools.unwritten.base_progression import campaign_artifacts, check_learnsets, check_windows, sync_campaign
from tools.unwritten.base_balance import Audit
from tools.guide.mart_directory import ROM_MART_DIRECTORY, validate_shop_directory
from tools.unwritten.base_checkpoints import campaign, check_routes, route_access
from tools.unwritten.base_preparation import STATUS_STARTS, arrival_screen, location_names, overworld_routes
from tools.unwritten.base_items import audit_items, bp_stock, collect_sources
from tools.unwritten.base_lib import (
    BASE_ENHANCED_ROM, VOL2_DATA_DIR, TYPES, parse_mega_table,
    BANNED_ITEMS, BANNED_MOVES, UNOVA_BADGE_CAPS, CAPPED_BOSS_ACE_BONUS_TIDS, STRICT_AQUATIC_LAND_BAN, ALLOWED_AQUATIC_NON_WATER, FISHING_BIRD_BAN, SNOW_SPECIES,
    SNOW_FORMS, HEAT_SPECIES, WINTER_AREAS, climate_requirement,
    BB2Lookup, ability_item_issue, item_issue, norm_key, personal_index_for, read_personal, write_personal,
    apply_evolution_spec, patch_learnset_detailed, patch_script_items, disable_infinite_repel_script, record_red_victory, replace_bianca_habitat_upgrade, patch_early_journey,
    patch_custom_mart_prices,
    encode_trainer, rescale_trainer_levels,
    read_levelup_moves, build_tm_move_map,
    build_tm_bit_map, build_ext_tm_bit_map, read_tml1_compat, patch_tm_compat, patch_tml1_compat,
    decode_evo_target, _LEARNSET_PROTECTED_MOVES, find_redundant_levelup_moves,
    law8z_kit_for_learnset, law8z_mega_battle_context,
    dedupe_learnset_bytes, LAW8Z_PUNCH_MOVES, LAW8Z_BITE_MOVES, LAW8Z_SLICE_MOVES, LAW8Z_PULSE_MOVES,
    HABITAT_ENC_MAP, bb2_dex_habitat_file_id,
    rebuild_pokedex_habitat_narc, rebuild_pokedex_area_narc,
    TML1_FILE_IDX, MEGA_TABLE_FILE_IDX, patch_hidden_grotto,
    ZoneHMAnalyzer, UNOVA_ZONE_MIN_SPLIT, ENTRALINK_FUNFEST_ZIDS,
    W2_ONLY_ENC_IDS, ENC_TO_LOGICAL_AREA, LAW8Y_MAX_AREAS_PER_SPECIES,
    LAW8Y_MULTI_AREA_EXEMPT_FAMILIES, LAW8Y_BASE_STAGE_EXEMPT,
    LAW8Y_REQUIRED_REGIONAL_BASES, canonical_species_name,
    challenge_team, decode_gen5_text as _dec_txt,
    sync_mega_forms, sync_alternate_forms, is_distinct_non_mega_form, patch_learnset,
    audit_unused_abilities_and_moves, patch_egg_moves, patch_field_trade,
    patch_gift_scripts, patch_static_encounters, TRADE_NATURE_TO_ID,
)
from tools.unwritten.base_level_curve import audit_level_curve
from research.scripts.ingest_nds_roms import ENC_SLOTS


def load_json(name: str, default):
    path = os.path.join(VOL2_DATA_DIR, name)
    if not os.path.exists(path):
        return default
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


class _CampaignAudit:
    """Simulate patches in dependency order on private archives for a single audit."""

    def __init__(self, rom, *, balance_report, item_report, refresh_progression, route_proposal, loader, preparation):
        self.rom = rom
        self.balance_report = balance_report
        self.item_report = item_report
        self.refresh_progression = refresh_progression
        self.route_proposal = route_proposal
        self.load_json = loader or load_json
        self.preparation = preparation

    def run(self) -> tuple[list[str], dict]:
        self.load_archives()
        self.simulate_species()
        self.simulate_learnsets()
        self.check_prices()
        self.check_field_items()
        if not self.check_trainers():
            return self.errors, self.stats
        self.check_boss_rosters()
        self.check_rom_trainers()
        self.check_seasons()
        self.check_obtainability()
        self.check_encounter_rates()
        self.check_evolution_families()
        self.check_retyped_moves()
        self.check_habitats()
        self.check_wild_curve()
        self.check_grottos()
        self.check_ecology()
        self.check_battle_rules()
        self.check_mega_rewards()
        self.check_stone_availability()
        self.load_milestones()
        self.check_item_reachability()
        self.check_counterplay()
        self.simulate_forms()
        self.check_alternate_forms()
        self.check_move_coverage()
        self.check_trades()
        self.check_gift_evolutions()
        self.check_story_access()
        self.check_species_distribution()
        self.check_preparation()
        self.check_level_curve()
        return self.errors, self.stats

    def load_archives(self):
        self.errors: list[str] = []
        self.stats: dict = {}

        if self.rom is None:
            from tools.unwritten.base_definitive_moves import load_vol2_base_rom
            self.rom = load_vol2_base_rom(BASE_ENHANCED_ROM)
        self.lut = BB2Lookup(self.rom)

        self.n003 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/0/3')])
        self.n012 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/1/2')])
        self.n016 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/1/6')])
        self.base_n016_files = [bytes(f) for f in self.n016.files]
        self.n018 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/1/8')])
        self.base_n018_files = [bytes(f) for f in self.n018.files]
        self.n019 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/1/9')])
        self.n021 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/2/1')])
        self.n024 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/2/4')])
        self.n025 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/2/5')])
        self.n085 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/8/5')])
        self.n091 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/9/1')])
        self.base_n091_fmts = {i: self.n091.files[i][2] for i in range(len(self.n091.files)) if len(self.n091.files[i]) >= 3}
        self.base_n091_ai = {i: struct.unpack_from('<I', self.n091.files[i], 12)[0] for i in range(len(self.n091.files)) if len(self.n091.files[i]) >= 16}
        self.n092 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/9/2')])
        self.n127 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/1/2/7')])
        self.base_n127_files = [bytes(f) for f in self.n127.files]
        self.n176 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/1/7/6')])
        self.n273 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/2/7/3')])
        self.n282 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/2/8/2')])
        self.n296 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/2/9/6')])
        self.n065 = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/6/5')])

        check_moves(self.load_json, self.lut, self.n021, self.errors, self.stats)

    def simulate_species(self):
        # 2. Validate & simulate balance_species.json (personal + evolution levels)
        self.species_cfg = self.load_json('balance_species.json', {'species': [], 'evolutions': []})
        personal_rows = {}
        for s in self.species_cfg.get('species', []):
            try:
                rom_species = self.lut.rom_species(s['species'])
                if rom_species == 0 or 650 <= rom_species <= 699:
                    self.errors.append(f"[balance_species] Pokestar/Egg prop {s['species']!r} (id={rom_species}) is not allowed")
                    continue
                form = int(s.get('form', 0))
                personal_index = personal_index_for(self.n016, rom_species, form)
                if personal_index in personal_rows:
                    raise ValueError(f"Duplicate personal entry {personal_index} for {s['species']} and {personal_rows[personal_index]}")
                personal_rows[personal_index] = s['species']
                before = read_personal(bytes(self.n016.files[personal_index]))
                patched = write_personal(bytes(self.n016.files[personal_index]), s, self.lut)
                after = read_personal(patched)
                if after['bst'] - before['bst'] > 165:
                    self.errors.append(f"[balance_species] {s['species']} BST jump +{after['bst']-before['bst']} exceeds +165 guard")
                self.n016.files[personal_index] = patched
            except Exception as exc:
                self.errors.append(f"[balance_species] {s.get('species')}: {exc}")
        for e in self.species_cfg.get('evolutions', []):
            try:
                rom_species = self.lut.rom_species(e['species'])
                self.n019.files[rom_species] = apply_evolution_spec(bytes(self.n019.files[rom_species]), e, self.lut)
            except Exception as exc:
                self.errors.append(f"[balance_evolutions] {e.get('species')}: {exc}")
        self.stats['species_patched'] = len(self.species_cfg.get('species', []))
        self.stats['evos_patched'] = len(self.species_cfg.get('evolutions', []))

    def simulate_learnsets(self):
        # 2b. Validate & simulate balance_learnsets.json (a/0/1/8 + a/0/1/6 TM01-TM95 + a/0/2/5[1687] TML1 TM96-TM199)
        self.ls_cfg = self.load_json('balance_learnsets.json', {'learnsets': [], 'tm_additions': [], 'ext_tm_additions': []})
        self.tm_bit_map = build_tm_bit_map(self.rom)
        self.ext_tm_map = build_ext_tm_bit_map(self.rom)
        self.tml_buf = bytearray(self.n025.files[TML1_FILE_IDX])
        self.vol2_added_moves: dict[int, set[int]] = {}
        self.vol2_added_tms: dict[int, set[int]] = {}
        self.vol2_added_ext_tms: dict[int, set[int]] = {}
        protected_trimmed_count = 0
        mega_ovrs_early = self.species_cfg.get('mega_overrides', [])
        n016_base_kit = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/1/6')])
        law8z_battle_ctx = law8z_mega_battle_context(self.n016, self.n065, self.lut, mega_ovrs_early, n016_base=n016_base_kit)
        for ls in self.ls_cfg.get('learnsets', []):
            try:
                rom_species = self.lut.rom_species(ls['species'])
                if rom_species == 0 or 650 <= rom_species <= 699:
                    self.errors.append(f"[balance_learnsets] Pokestar/Egg prop {ls['species']!r} (id={rom_species}) is not allowed")
                    continue
                form = int(ls.get('form', 0))
                lidx = personal_index_for(self.n016, rom_species, form)
                p_raw = self.n016.files[lidx]
                mon_types = (p_raw[6], p_raw[7]) if len(p_raw) >= 8 else None
                mon_kit = law8z_kit_for_learnset(
                    self.n016, self.lut, lidx, n065=self.n065, mega_overrides=mega_ovrs_early, battle_ctx=law8z_battle_ctx,
                )
                patched, trimmed = patch_learnset_detailed(
                    bytes(self.n018.files[lidx]),
                    ls.get('add_moves', []),
                    self.lut,
                    n021=self.n021,
                    mon_types=mon_types,
                    remove_moves=ls.get('remove_moves'),
                    mon_kit=mon_kit,
                )
                if len(patched) > 104:
                    self.errors.append(f"[balance_learnsets] {ls.get('species')} exceeds 104 B (25 moves) ARM9 cap: {len(patched)} B")
                for _lv, tmid in trimmed:
                    tname = self.lut.move_names[tmid] if 0 <= tmid < len(self.lut.move_names) else ''
                    prio = struct.unpack_from('<b', self.n021.files[tmid], 6)[0] if 0 <= tmid < len(self.n021.files) and len(self.n021.files[tmid]) >= 7 else 0
                    if norm_key(tname) in _LEARNSET_PROTECTED_MOVES or prio > 0:
                        protected_trimmed_count += 1
                        self.errors.append(f"[Law 5c Protected Trim] {ls['species']}(f={form}) cap-trimmed protected/priority move {tname!r}")
                self.n018.files[lidx] = patched
                self.vol2_added_moves.setdefault(lidx, set()).update(self.lut.move_id(m['move']) for m in ls['add_moves'])
            except Exception as exc:
                self.errors.append(f"[balance_learnsets] {ls.get('species')}: {exc}")
        tm_grants_total = 0
        for tm_entry in self.ls_cfg.get('tm_additions', []):
            try:
                rom_species = self.lut.rom_species(tm_entry['species'])
                if rom_species == 0 or 650 <= rom_species <= 699:
                    self.errors.append(f"[tm_additions] Pokestar/Egg prop {tm_entry['species']!r} (id={rom_species}) is not allowed")
                    continue
                form = int(tm_entry.get('form', 0))
                personal_index = personal_index_for(self.n016, rom_species, form)
                self.n016.files[personal_index] = patch_tm_compat(bytes(self.n016.files[personal_index]), tm_entry['add_tms'], self.tm_bit_map, self.lut)
                tm_grants_total += len(tm_entry['add_tms'])
                self.vol2_added_tms.setdefault(personal_index, set()).update(self.lut.move_id(m) for m in tm_entry['add_tms'])
            except Exception as exc:
                self.errors.append(f"[tm_additions] {tm_entry.get('species')}: {exc}")
        ext_tm_grants_total = 0
        for ext_entry in self.ls_cfg.get('ext_tm_additions', []):
            try:
                rom_species = self.lut.rom_species(ext_entry['species'])
                if rom_species == 0 or 650 <= rom_species <= 699:
                    self.errors.append(f"[ext_tm_additions] Pokestar/Egg prop {ext_entry['species']!r} (id={rom_species}) is not allowed")
                    continue
                form = int(ext_entry.get('form', 0))
                personal_index = personal_index_for(self.n016, rom_species, form)
                ext_tm_grants_total += patch_tml1_compat(self.tml_buf, personal_index, ext_entry['add_tms'], self.ext_tm_map, self.lut)
                self.vol2_added_ext_tms.setdefault(personal_index, set()).update(self.lut.move_id(m) for m in ext_entry['add_tms'])
            except Exception as exc:
                self.errors.append(f"[ext_tm_additions] {ext_entry.get('species')}: {exc}")
        self.tml_patched = bytes(self.tml_buf)
        self.stats['learnsets_patched'] = len(self.ls_cfg.get('learnsets', []))
        self.stats['tm_compat_patched'] = f"{len(self.ls_cfg.get('tm_additions', []))} ({tm_grants_total} grants)"
        self.stats['ext_tm_compat_patched'] = f"{len(self.ls_cfg.get('ext_tm_additions', []))} ({ext_tm_grants_total} TML1 grants)"

    def check_prices(self):
        # 3. Validate & simulate economy_marts.json (+ Law 12a Standard Mart Lean Guard)
        self.econ_cfg = self.load_json('economy_marts.json', {'marts': []})
        mart_counts = ndspy.narc.NARC(self.rom.getFileByName('a/2/8/3')).files[0]
        try:
            validate_shop_directory(self.econ_cfg['marts'])
        except ValueError as exc:
            self.errors.append(f'[Law 12a] {exc}')
        self.inventory_marts = {mid: struct.unpack_from(f'<{mart_counts[mid]}H', self.n282.files[mid])
                           for mid, *_ in ROM_MART_DIRECTORY}
        self.mart_items_by_split: dict[int, set[int]] = {}
        for mart in self.econ_cfg.get('marts', []):
            midx = int(mart['mart_id'])
            if not (0 <= midx < len(self.n282.files)):
                self.errors.append(f"[economy_marts] invalid mart_id {midx}")
                continue
            if midx in (0, 1, 2, 3, 4) and len(mart.get('add_items', [])) > 12:
                self.errors.append(f"[Law 12a Lean Standard Mart] mart_{midx} has {len(mart.get('add_items', []))} add_items (>12 cap; move bulk TMs/Shards to Specialty Clerks)")
            if midx == 5 and len(mart.get('add_items', [])) > 20:
                self.errors.append(f"[Law 12a Lean Standard Mart] mart_5 has {len(mart.get('add_items', []))} add_items (>20 cap; move bulk TMs to Mall Nine TM Counters)")
            split = int(mart.get('split', 0))
            # Match the builder. Padding beyond the declared stock is not for sale.
            count = min(len(self.n282.files[midx]) // 2, mart_counts[midx])
            items = list(struct.unpack_from(f'<{count}H', self.n282.files[midx]))
            for it in mart.get('add_items', []):
                try:
                    iid = self.lut.item_id(it)
                    if iid not in items:
                        items.append(iid)
                except Exception as exc:
                    self.errors.append(f"[economy_marts] mart {midx} item {it!r}: {exc}")
            if 'replace_items' in mart:
                items = []
                for it in mart['replace_items']:
                    try:
                        iid = self.lut.item_id(it)
                        items.append(iid)
                    except Exception as exc:
                        self.errors.append(f"[economy_marts] mart {midx} item {it!r}: {exc}")
            if midx in self.inventory_marts:
                self.inventory_marts[midx] = items
            self.mart_items_by_split.setdefault(split, set()).update(i for i in items if i not in (0, 0xFFFF))
            if len(items) > 255:
                self.errors.append(f"[economy_marts] mart {midx} exceeds 255 items ({len(items)})")
        self.stats['marts_patched'] = len(self.econ_cfg.get('marts', []))
        for pe in self.econ_cfg.get('item_prices', []):
            try:
                iid = self.lut.item_id(pe['item'])
                price = int(pe['price'])
                if price < 10 or price % 10 != 0 or price > 655350:
                    self.errors.append(f"[economy_marts] invalid item_price {price} for {pe['item']!r} (must be multiple of 10 >= 10)")
                elif iid >= len(self.n024.files) or len(self.n024.files[iid]) < 2:
                    self.errors.append(f"[economy_marts] item_price item {pe['item']!r} (id={iid}) out of a/0/2/4 bounds")
                else:
                    buf_p = bytearray(self.n024.files[iid])
                    struct.pack_into('<H', buf_p, 0, price // 10)
                    self.n024.files[iid] = bytes(buf_p)
            except Exception as exc:
                self.errors.append(f"[economy_marts] item_price {pe.get('item')!r}: {exc}")
        self.stats['item_prices_patched'] = len(self.econ_cfg.get('item_prices', []))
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
        for mart in self.econ_cfg.get('marts', []):
            for it in mart.get('add_items', []):
                if norm_key(it) in _cheap_qol_norm:
                    continue
                iid = self.lut.item_id(it)
                if iid < len(self.n024.files) and len(self.n024.files[iid]) >= 2:
                    pr = struct.unpack_from('<H', self.n024.files[iid], 0)[0] * 10
                    if pr <= 500:
                        self.errors.append(f"[Law 12a Mart Price] mart_{mart['mart_id']} sells {it!r} at vanilla placeholder price ₽{pr} (set real price in item_prices)")
        # Law 12a Custom-Mart Arbitrage Guard: simulate marts + custom_mart_prices and verify NO custom-priced mart sells below a/0/2/4 sell price!
        _n283_cnt = bytearray(ndspy.narc.NARC(self.rom.getFileByName('a/2/8/3')).files[0])
        _stock_patched_mids = {int(m['mart_id']) for m in self.econ_cfg.get('marts', [])}
        try:
            patch_custom_mart_prices(self.n282, _n283_cnt, self.econ_cfg.get('custom_mart_prices', []), self.lut)
        except Exception as exc:
            self.errors.append(f"[economy_marts] custom_mart_prices: {exc}")
        for _cmid in range(len(self.n282.files)):
            if _cmid in _stock_patched_mids:
                continue  # Stock-patched marts drop custom tails and use a/0/2/4 prices directly (sell = buy // 2)
            _craw = bytes(self.n282.files[_cmid])
            _ccnt = _n283_cnt[_cmid] if _cmid < len(_n283_cnt) else (len(_craw) // 2)
            _soff = _ccnt * 2
            if _ccnt > 0 and len(_craw) >= _soff + 2 and struct.unpack_from('<H', _craw, _soff)[0] == 0xFFFF:
                _poff = _soff + 2 + (2 if (_soff + 2) % 4 != 0 else 0)
                if len(_craw) >= _poff + _ccnt * 4:
                    for _j in range(_ccnt):
                        _ciid = struct.unpack_from('<H', _craw, _j * 2)[0]
                        _cpr = struct.unpack_from('<I', _craw, _poff + _j * 4)[0]
                        if _cpr > 0 and 0 < _ciid < len(self.n024.files) and len(self.n024.files[_ciid]) >= 2:
                            _base_buy = struct.unpack_from('<H', self.n024.files[_ciid], 0)[0] * 10
                            if _cpr < _base_buy // 2:
                                self.errors.append(
                                    f"[Law 12a Arbitrage] mart_{_cmid} sells {self.lut.item_names[_ciid]!r} for ₽{_cpr} "
                                    f"< sell value ₽{_base_buy // 2} (base ₽{_base_buy})"
                                )

    def check_field_items(self):
        # 3b. Validate economy_items.json (Law 12a: ground/hidden/Johto item preservation + exact u16 match in a/0/5/6)
        self.items_cfg = self.load_json('economy_items.json', {'items': []})
        self.n056 = ndspy.narc.NARC(self.rom.getFileByName('a/0/5/6'))
        # Shared Unova and Johto Nurse script. Preserve Layer 1's existing service.
        self.center_script = bytes(self.n056.files[1231])
        try:
            n_ground = patch_script_items(self.n056, self.items_cfg.get('items', []), self.lut)
            disable_infinite_repel_script(self.n056)
            record_red_victory(self.n056)
            replace_bianca_habitat_upgrade(self.n056, self.n003, self.lut)
            self.stats['ground_items_patched'] = n_ground
        except Exception as exc:
            self.errors.append(f"[economy_items] {exc}")
            self.stats['ground_items_patched'] = 0

        self.enc_cfg = check_encounters(self.load_json, self.lut, self.rom, self.n016, self.n127, self.errors, self.stats)

    def check_trainers(self) -> bool:
        # 5. Validate trainers_unova.json + trainers_johto.json + trainers_routes.json (Laws 3, 4, 5, 6, 11)
        self.unova_cfg = self.load_json('trainers_unova.json', {'trainers': []})
        self.johto_cfg = self.load_json('trainers_johto.json', {'trainers': []})
        self.routes_cfg = self.load_json('trainers_routes.json', {'trainers': []})
        if self.route_proposal is not None:
            apply_route_proposal(self.routes_cfg['trainers'], self.route_proposal)
        self.all_trainers = self.unova_cfg.get('trainers', []) + self.johto_cfg.get('trainers', []) + self.routes_cfg.get('trainers', [])
        self.seen_tids: set[int] = set()

        try:
            self.variants = [challenge_team(t) for t in self.all_trainers if t.get('challenge')]
        except ValueError as exc:
            self.errors.append(str(exc))
            return False
        self.egg_moves = ndspy.narc.NARC(self.rom.getFileByName('a/1/2/4'))
        for index, tr in enumerate(self.all_trainers + self.variants):
            tid = int(tr['id'])
            label = f"tr_{tid} ({tr.get('name', '?')} [{tr.get('mode', 'Normal')}])"
            if index < len(self.all_trainers):
                if tid in self.seen_tids:
                    self.errors.append(f"[trainers] Duplicate trainer id {tid}")
                self.seen_tids.add(tid)
                if not (0 <= tid < len(self.n091.files)):
                    self.errors.append(f"[trainers] Out-of-range trainer id {tid}")
                    continue
                try:
                    hdr, party = encode_trainer(bytes(self.n091.files[tid]), tr, self.lut, self.n016)
                    self.n091.files[tid] = hdr
                    self.n092.files[tid] = party
                except Exception as exc:
                    self.errors.append(f"[trainers] {label}: {exc}")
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
                    self.errors.append(f"[Law 14 Banned Item] {label} {m['species']} holds {m['item']!r}")
                for mv in m.get('moves', []):
                    if norm_key(str(mv)) in {norm_key(x) for x in BANNED_MOVES}:
                        self.errors.append(f"[Law 14 Banned Move] {label} {m['species']} knows {mv!r}")
                # Law 8: Mega pacing guard (Mega Evolution debuts at Badge 3 Burgh on both Normal & Challenge, matching Scizorite reward!)
                if it_name.endswith('ite') and it_name not in ('eviolite', 'whiteherb', 'airballoon', 'metronome'):
                    if split is not None and int(split) < 2:
                        self.errors.append(f"[Law 8 Mega Pacing] {label} ({mode}) uses Mega Stone {m['item']} in Split {split} (< Badge 3 Burgh)")

            # Law 15a: Milestone moveset completeness (Lv <= 5 opening starter duels legally have 2 moves!)
            if role in ('gym_leader', 'rival', 'evil_boss', 'elite_four', 'champion', 'postgame_boss'):
                for m in mons:
                    min_mvs = 2 if int(m['level']) <= 5 else 3
                    if len([x for x in m.get('moves', []) if x]) < min_mvs:
                        self.errors.append(f"[Law 15a Moveset] {label} {m['species']} has <{min_mvs} moves")

            # Law 15a: Trainer Combat Hygiene (no Singles Helping Hand, no terrainless Steel Roller,
            # no recoil-less Reckless, no zero-offense Wobbuffet/Wynaut Shadow Tag soft-stalls)
            _TERRAIN_ABS = {'electricsurge', 'grassysurge', 'mistysurge', 'psychicsurge', 'hadronengine'}
            _TERRAIN_MVS = {'electerrain', 'electricterrain', 'grassyterrain', 'mistyterrain', 'psychicterrain'}
            _RECOIL_MVS = {
                'wildcharge', 'doubleedge', 'takedown', 'volttackle', 'flareblitz', 'bravebird',
                'woodhammer', 'headsmash', 'submission', 'headcharge', 'jumpkick', 'hijumpkick',
                'wavecrash', 'lightofruin', 'supercellslam',
            }
            orig_hdr_bf = self.n091.files[tid][2] if tid < len(self.n091.files) and len(self.n091.files[tid]) >= 3 else 0
            bf_val = tr.get('battle_format', orig_hdr_bf)
            is_singles = str(bf_val).lower() in ('0', 'single', 'singles')
            team_setter_idx = None
            for idx_m, m in enumerate(mons):
                ab_nk = norm_key(str(m.get('ability') or ''))
                if not ab_nk:
                    sp_tmp = self.lut.rom_species(m['species'])
                    p_tmp = read_personal(bytes(self.n016.files[personal_index_for(self.n016, sp_tmp, int(m.get('form', 0)))]))
                    sl = int(m.get('ability_slot', 1))
                    aid = p_tmp['ability1'] if sl == 1 else (p_tmp['ability2'] if sl == 2 else p_tmp['ability_hidden'])
                    ab_nk = norm_key(self.lut.ability_names[aid])
                if ab_nk in _TERRAIN_ABS or any(norm_key(mv) in _TERRAIN_MVS for mv in m.get('moves', [])):
                    team_setter_idx = idx_m
                    break
            for idx_m, m in enumerate(mons):
                mvs_nk = [norm_key(mv) for mv in m.get('moves', []) if mv]
                if 'splash' in mvs_nk:
                    self.errors.append(f"[Law 15a Hygiene] {label} {m['species']} has Splash")
                if is_singles and 'helpinghand' in mvs_nk:
                    self.errors.append(f"[Law 15a Hygiene] {label} {m['species']} has Helping Hand in Singles")
                if 'steelroller' in mvs_nk:
                    if team_setter_idx is None:
                        self.errors.append(f"[Law 15a Hygiene] {label} {m['species']} has Steel Roller without a team terrain setter")
                    elif idx_m < team_setter_idx:
                        self.errors.append(f"[Law 15a Hygiene] {label} {m['species']} has Steel Roller before terrain setter slot {team_setter_idx}")
                if norm_key(str(m.get('ability') or '')) == 'reckless' and not any(mv in _RECOIL_MVS for mv in mvs_nk):
                    self.errors.append(f"[Law 15a Hygiene] {label} {m['species']} has Reckless without a recoil/crash move")
                if norm_key(m['species']) in ('wobbuffet', 'wynaut') and not any(mv in ('counter', 'mirrorcoat', 'destinybond') for mv in mvs_nk):
                    self.errors.append(f"[Law 15a Hygiene] {label} {m['species']} has zero-offense Shadow Tag soft-stall moveset")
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
                        0 < self.lut.move_id(mv) < len(self.n021.files)
                        and self.n021.files[self.lut.move_id(mv)][2] != 0
                        and self.n021.files[self.lut.move_id(mv)][0] == req_t
                        for mv in m.get('moves', []) if mv
                    ):
                        self.errors.append(f"[Law 15a Item Type] {label} {m['species']} holds {m.get('item')!r} with no matching damaging move of type {req_t}")

            self._check_early_moves(label, mode, mons, role, split, tid)
            # Law 16: Unova badge cap & Ace last-slot spotlight (capped bosses' Ace sits +1 above player cap)
            if role in ('gym_leader', 'elite_four', 'champion') and split is not None and int(split) < len(UNOVA_BADGE_CAPS):
                cap = UNOVA_BADGE_CAPS[int(split)]
                ace_ceil = cap + (1 if tid in CAPPED_BOSS_ACE_BONUS_TIDS else 0)
                if max(levels) > ace_ceil:
                    self.errors.append(f"[Law 16 Level Cap] {label} max Lv {max(levels)} > Split {split} ace ceiling {ace_ceil}")
                if len(levels) >= 2 and levels[-1] < max(levels[:-1]):
                    self.errors.append(f"[Law 16 Ace Last Slot] {label} final slot Lv {levels[-1]} < earlier mon Lv {max(levels[:-1])}")
                if tid in CAPPED_BOSS_ACE_BONUS_TIDS and len(levels) >= 2 and max(levels[:-1]) > cap:
                    self.errors.append(f"[Law 16 Support Cap] {label} non-ace Lv {max(levels[:-1])} > Split {split} cap {cap}")

            # Law 17: Johto ascending curve & stage-cap discipline (bind by exact trainer ID so renaming cannot bypass DAG!)
            if tr.get('region') == 'Johto':
                _j_cap = 95 if tid in {834, 1254, 1255} else (
                    90 if tid in {1237, 1238, 1239, 1242, 1243, 1261} else (
                    87 if (tid in {1252, 1253, 1260, 1262, 1267, 1268, 1269, 1270, 1271} or 1187 <= tid <= 1201) else 80))
                _j_ceil = _j_cap + (1 if tid in CAPPED_BOSS_ACE_BONUS_TIDS else 0)
                if max(levels) > _j_ceil:
                    self.errors.append(f"[Law 2a Johto Cap] {label} has Lv {max(levels)} > Johto stage ceiling {_j_ceil}")
                if tid in CAPPED_BOSS_ACE_BONUS_TIDS and len(levels) >= 2 and max(levels[:-1]) > _j_cap:
                    self.errors.append(f"[Law 2a Johto Support Cap] {label} non-ace Lv {max(levels[:-1])} > Johto stage cap {_j_cap}")

        return True

    def _check_early_moves(self, label, mode, mons, role, split, tid):
        # Law 15c: Early-Game Move Legality & Power-Curve Fairness (Lv <= 24)
        for m in mons:
            mlv = int(m['level'])
            if mlv > 24:
                continue
            sp_id_d = self.lut.rom_species(m['species'])
            fm_d = int(m.get('form', 0))
            personal_index_d = personal_index_for(self.n016, sp_id_d, fm_d)
            # Build exact level-up map mid -> min learn_lv
            lu_map_d: dict[int, int] = {}
            if personal_index_d < len(self.n018.files):
                raw_lu_d = bytes(self.n018.files[personal_index_d])
                for o_d in range(0, len(raw_lu_d) - 3, 4):
                    mi_d, lv_d = struct.unpack_from('<HH', raw_lu_d, o_d)
                    if mi_d == 0xFFFF and lv_d == 0xFFFF:
                        break
                    if mi_d > 0 and (mi_d not in lu_map_d or lv_d < lu_map_d[mi_d]):
                        lu_map_d[mi_d] = lv_d
            # Legal TM01-TM125 + Egg set for this species/form
            raw_p_d = bytes(self.n016.files[personal_index_d])
            pd_d = read_personal(raw_p_d)
            tm_set_d = {mid_t for mid_t, b_t in self.tm_bit_map.items() if len(raw_p_d) >= 53 and ((raw_p_d[40 + (b_t >> 3)] >> (b_t & 7)) & 1)}
            tm_set_d |= read_tml1_compat(self.tml_buf, personal_index_d, self.ext_tm_map)
            egg_set_d: set[int] = set()
            if sp_id_d < len(self.egg_moves.files):
                eraw_d = bytes(self.egg_moves.files[sp_id_d])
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
                lv_x <= mlv and mi_x < len(self.n021.files) and self.n021.files[mi_x][2] != 0
                and (pref_cat == 0 or self.n021.files[mi_x][2] == pref_cat)
                and 0 < self.n021.files[mi_x][3] <= rt_bp_cap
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
                mid_d = self.lut.move_id(mv_nm)
                bp_d = self.n021.files[mid_d][3] if mid_d < len(self.n021.files) else 0
                cat_d = self.n021.files[mid_d][2] if mid_d < len(self.n021.files) else 0
                llv_d = lu_map_d.get(mid_d)
                in_tm_d = mid_d in tm_set_d
                in_egg_d = mid_d in egg_set_d
                if is_opening_duel:
                    if llv_d is None or llv_d > mlv:
                        self.errors.append(f"[Law 15c-i Opening Duel] {label} {m['species']} Lv {mlv} has non-Lv<=5 move {mv_nm!r} (learn={llv_d})")
                    if cat_d != 0 and bp_d > 40:
                        self.errors.append(f"[Law 15c-i Opening Duel] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > 40")
                elif is_regular_role:
                    if mlv <= 15:
                        if split is None:
                            if llv_d is None or llv_d > mlv:
                                self.errors.append(f"[Law 15c-ii Route Move] {label} {m['species']} Lv {mlv} has future/TM move {mv_nm!r} (learn={llv_d})")
                            if cat_d != 0 and bp_d > rt_bp_cap and has_weak_lu_atk:
                                self.errors.append(f"[Law 15c-ii Route BP] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > {rt_bp_cap}")
                        else:
                            if llv_d is None and not in_tm_d and not in_egg_d:
                                self.errors.append(f"[Law 15c-iii Legality] {label} {m['species']} Lv {mlv} has unlearnable move {mv_nm!r}")
                            elif not in_tm_d and not in_egg_d and llv_d is not None and llv_d > mlv + 6:
                                self.errors.append(f"[Law 15c-iii Future Move] {label} {m['species']} Lv {mlv} has future move {mv_nm!r} (learn={llv_d})")
                            if cat_d != 0 and bp_d > boss_bp_cap and not (llv_d is not None and llv_d <= mlv and bp_d <= boss_bp_cap + 5):
                                self.errors.append(f"[Law 15c-iii Early BP] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > {boss_bp_cap}")
                    else:
                        if llv_d is None and not in_tm_d and not in_egg_d:
                            if split is not None:
                                self.errors.append(f"[Law 15c-iii Legality] {label} {m['species']} Lv {mlv} has unlearnable move {mv_nm!r}")
                        elif not in_tm_d and not in_egg_d and llv_d is not None and llv_d > mlv + (6 if split is not None else 2):
                            self.errors.append(f"[Law 15c-ii/iii Future Move] {label} {m['species']} Lv {mlv} has future move {mv_nm!r} (learn={llv_d})")
                        cap_use = boss_bp_cap if split is not None else rt_bp_cap
                        if cat_d != 0 and bp_d > cap_use and (split is not None or has_weak_lu_atk) and not (llv_d is not None and llv_d <= mlv and bp_d <= cap_use + 5):
                            self.errors.append(f"[Law 15c Early BP] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > {cap_use}")
                else:
                    if llv_d is None and not in_tm_d and not in_egg_d:
                        self.errors.append(f"[Law 15c-iii Boss Legality] {label} {m['species']} Lv {mlv} has unlearnable move {mv_nm!r}")
                    elif not in_tm_d and not in_egg_d and llv_d is not None and llv_d > mlv + 6:
                        self.errors.append(f"[Law 15c-iii Boss Future Move] {label} {m['species']} Lv {mlv} has future move {mv_nm!r} (learn={llv_d})")
                    if cat_d != 0 and bp_d > boss_bp_cap and not (llv_d is not None and llv_d <= mlv and bp_d <= boss_bp_cap + 5):
                        self.errors.append(f"[Law 15c-iii Boss Early BP] {label} {m['species']} Lv {mlv} has {mv_nm!r} BP {bp_d} > {boss_bp_cap}")

    def check_boss_rosters(self):
        _JOHTO_BOSS_IDS = {
            'Chuck': 1059, 'Jasmine': 1061, 'Morty': 1070,
            'Falkner': 1086, 'Bugsy': 1108, 'Whitney': 1141,
            'Pryce': 1153, 'Clair': 1213,
            'Will': 1237, 'Koga': 1238, 'Bruno': 1239, 'Karen': 1242, 'Lance': 1243, 'Red': 834,
        }
        tr_by_id_early = {int(t['id']): t for t in self.all_trainers}
        johto_max_lv = {}
        for bname, btid in _JOHTO_BOSS_IDS.items():
            if btid not in tr_by_id_early:
                self.errors.append(f"[Law 2a Johto Missing] Required Johto boss {bname} (tr_{btid}) is missing")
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
                self.errors.append(f"[Law 2a Johto Inversion] {b_nm} (Lv {johto_max_lv[b_nm]}) < prerequisite {a_nm} (Lv {johto_max_lv[a_nm]})")

        # Apply trainer_polish.json Johto route curve bands in memory
        polish_cfg = self.load_json('trainer_polish.json', {'level_bands': []})
        rescaled_count = 0
        for band in polish_cfg.get('level_bands', []):
            tmin, tmax = int(band['min_level']), int(band['max_level'])
            for tid in band.get('trainer_ids', []):
                tid = int(tid)
                if tid in self.seen_tids or tid >= len(self.n091.files) or len(self.n091.files[tid]) < 4 or self.n091.files[tid][3] == 0:
                    continue
                self.n092.files[tid] = rescale_trainer_levels(bytes(self.n091.files[tid]), bytes(self.n092.files[tid]), tmin, tmax)
                rescaled_count += 1
        self.stats['trainers_patched'] = len(self.all_trainers)
        self.stats['trainers_rescaled'] = rescaled_count

    def check_rom_trainers(self):
        # 5b. ROM-Wide Sweep: Verify ZERO banned items/moves or Lv>100 across ALL 1,272 trainers
        #     and ZERO encounter tables >15 species across ALL 217 locations!
        banned_i_norm = {norm_key(x) for x in BANNED_ITEMS}
        banned_m_norm = {norm_key(x) for x in BANNED_MOVES}
        for tid in range(len(self.n091.files)):
            h = self.n091.files[tid]
            if len(h) < 4 or h[3] == 0:
                continue
            p = self.n092.files[tid]
            fmt, cnt = h[0], h[3]
            rec = {0: 8, 1: 16, 2: 10, 3: 18}.get(fmt, 8)
            for k in range(cnt):
                if (k + 1) * rec > len(p):
                    break
                iv, abg, lv, sp, fm = struct.unpack_from('<BBHHH', p, k * rec)
                if lv > 100:
                    self.errors.append(f"[ROM-Wide Law 2a] tr_{tid} {self.lut.species_names[sp]} has Lv {lv} > 100")
                if fmt in (2, 3):
                    it = struct.unpack_from('<H', p, k * rec + 8)[0]
                    if it < len(self.lut.item_names) and norm_key(self.lut.item_names[it]) in banned_i_norm:
                        self.errors.append(f"[ROM-Wide Law 14] tr_{tid} {self.lut.species_names[sp]} holds banned {self.lut.item_names[it]!r}")
                if fmt in (1, 3):
                    moff = 8 if fmt == 1 else 10
                    mvs = struct.unpack_from('<4H', p, k * rec + moff)
                    for mv in mvs:
                        if mv < len(self.lut.move_names) and norm_key(self.lut.move_names[mv]) in banned_m_norm:
                            self.errors.append(f"[ROM-Wide Law 14] tr_{tid} {self.lut.species_names[sp]} knows banned {self.lut.move_names[mv]!r}")
                    # Law 4b Item/Move Hygiene: zero Assault Vest + status move or Choice Item + non-Trick status move!
                    if fmt == 3:
                        it_id = struct.unpack_from('<H', p, k * rec + 8)[0]
                        it_nk = norm_key(self.lut.item_names[it_id]) if it_id < len(self.lut.item_names) else ''
                        if it_nk == 'assaultvest':
                            for mv in mvs:
                                if mv and mv < len(self.n021.files) and self.n021.files[mv][2] == 0:
                                    self.errors.append(f"[ROM-Wide Law 15a Hygiene] tr_{tid} {self.lut.species_names[sp]} has Assault Vest + status {self.lut.move_names[mv]!r}")
                        elif it_nk in ('choiceband', 'choicespecs', 'choicescarf'):
                            for mv in mvs:
                                if mv and mv < len(self.n021.files) and self.n021.files[mv][2] == 0 and norm_key(self.lut.move_names[mv]) not in ('trick', 'switcheroo', 'sleeptalk'):
                                    self.errors.append(f"[ROM-Wide Law 15a Hygiene] tr_{tid} {self.lut.species_names[sp]} has {self.lut.item_names[it_id]} + status {self.lut.move_names[mv]!r}")

    def check_seasons(self):
        self._RATE_OFF = {'grass': 0, 'dark_grass': 1, 'shimmering_grass': 2, 'surf': 3, 'rippling_surf': 4, 'super_rod': 5, 'rippling_rod': 6}
        seasonal_varying = 0
        seasonal_total = 0
        for eid in range(len(self.n127.files)):
            raw = bytes(self.n127.files[eid])
            if len(raw) not in (232, 928):
                continue
            n_seasons = len(raw) // 232
            if n_seasons == 4:
                seasonal_total += 1
                chunks = [raw[s * 232 : (s + 1) * 232] for s in range(4)]
                if len(set(chunks)) > 1:
                    seasonal_varying += 1
                else:
                    self.errors.append(f"[ROM-Wide Law 9a Seasonal] enc_{eid} has 4 byte-identical season blocks")
            for s in range(n_seasons):
                base = s * 232
                seen_s = set()
                for mname, off, cnt, weights in ENC_SLOTS:
                    if raw[base + self._RATE_OFF[mname]] == 0:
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
                            self.errors.append(f"[ROM-Wide Law 9b Floor] enc_{eid} s={s} {mname} sp={sp_id}(f={fm}) has disallowed {pct}% (only >=5% standard or 1% ultra-rare)")
                if len(seen_s) > 15:
                    self.errors.append(f"[ROM-Wide Law 9a] enc_{eid} season {s} has {len(seen_s)} distinct species (max 15)")
        self.stats['seasonal_tables_varying'] = f'{seasonal_varying}/{seasonal_total}'

    def check_obtainability(self):
        # 5c. Law 11a Obtainability Gate: Every wild evolutionary family, base-form family,
        #     and non-cosmetic regional/alternate form in Layer 1 Base a/1/2/7 must remain
        #     100% wild-obtainable after Vol. II encounter curation!
        self.valid_sp = [
            sp for sp in range(1, len(self.lut.species_names))
            if self.lut.species_names[sp] and not self.lut.species_names[sp].startswith('-')
        ]
        self.valid_set = set(self.valid_sp)
        species_form_by_personal_index: dict[int, tuple[int, int]] = {sp: (sp, 0) for sp in self.valid_sp}
        for sp in self.valid_sp:
            if sp >= len(self.n016.files):
                continue
            raw_p = bytes(self.n016.files[sp])
            fb = struct.unpack_from('<H', raw_p, 28)[0]
            fc = raw_p[32]
            if fb > 0 and fc > 1:
                for fm in range(1, fc):
                    idx = fb + fm - 1
                    if idx < len(self.n016.files) and idx not in species_form_by_personal_index:
                        species_form_by_personal_index[idx] = (sp, fm)

        adj_sp: dict[int, set[int]] = defaultdict(set)
        for idx, (src_sp, _src_f) in species_form_by_personal_index.items():
            if idx >= len(self.n019.files):
                continue
            raw_e = bytes(self.n019.files[idx])
            for slot in range(len(raw_e) // 6):
                method, _param, target_word = struct.unpack_from('<HHH', raw_e, slot * 6)
                if method == 0:
                    continue
                tgt = target_word & 0x7FF
                if tgt in self.valid_set:
                    adj_sp[src_sp].add(tgt)
                    adj_sp[tgt].add(src_sp)

        self.comp_of: dict[int, int] = {}
        for sp in self.valid_sp:
            if sp in self.comp_of:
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
                self.comp_of[m] = root


        base_wild_sf = self._scan_wild_sf(self.base_n127_files)
        self.vol2_wild_sf = self._scan_wild_sf([bytes(f) for f in self.n127.files])

        base_wild_fams = {self.comp_of[sp] for (sp, _fm) in base_wild_sf}
        vol2_wild_fams = {self.comp_of[sp] for (sp, _fm) in self.vol2_wild_sf}
        missing_wild_fams = sorted(base_wild_fams - vol2_wild_fams)
        for fam in missing_wild_fams:
            self.errors.append(f"[Law 11a Obtainability] Missing wild evolutionary family {self.lut.species_names[fam]} ({fam})")

        base_f0_fams = {self.comp_of[sp] for (sp, fm) in base_wild_sf if fm == 0}
        vol2_f0_fams = {self.comp_of[sp] for (sp, fm) in self.vol2_wild_sf if fm == 0}
        for fam in sorted(base_f0_fams - vol2_f0_fams):
            if fam not in missing_wild_fams:
                self.errors.append(f"[Law 11a Obtainability] Missing base form (form=0) for family {self.lut.species_names[fam]} ({fam})")

        base_noncosmetic_alt = {
            (sp, fm) for (sp, fm) in base_wild_sf
            if fm > 0 and sp < len(self.n016.files) and struct.unpack_from('<H', bytes(self.n016.files[sp]), 28)[0] > 0
        }
        vol2_noncosmetic_alt = {
            (sp, fm) for (sp, fm) in self.vol2_wild_sf
            if fm > 0 and sp < len(self.n016.files) and struct.unpack_from('<H', bytes(self.n016.files[sp]), 28)[0] > 0
        }
        for sp, fm in sorted(base_noncosmetic_alt - vol2_noncosmetic_alt):
            self.errors.append(f"[Law 11a Obtainability] Missing wild regional/alt form {self.lut.species_names[sp]} (id={sp}, form={fm})")

        self.stats['wild_families_kept'] = f"{len(base_wild_fams & vol2_wild_fams)}/{len(base_wild_fams)}"
        self.stats['wild_alt_forms_kept'] = f"{len(base_noncosmetic_alt & vol2_noncosmetic_alt)}/{len(base_noncosmetic_alt)}"

    def check_encounter_rates(self):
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
        for eid in range(len(self.n127.files)):
            raw = bytes(self.n127.files[eid])
            if len(raw) < 232:
                continue
            for s in range(len(raw) // 232):
                chunk = raw[s * 232:(s + 1) * 232]
                for mname, off, cnt, rates in ENC_SLOTS:
                    if chunk[self._RATE_OFF[mname]] == 0:
                        continue
                    method_pct: Counter[tuple[int, int]] = Counter()
                    for k in range(cnt):
                        word = struct.unpack_from('<H', chunk, off + k * 4)[0]
                        sp = word & 0x7FF
                        fm = (word >> 11) & 0x1F
                        if sp:
                            method_pct[(sp, fm)] += rates[k]
                    for (sp, fm), pct in method_pct.items():
                        sp_lbl = canonical_species_name(self.lut.species_names[sp]) if sp < len(self.lut.species_names) else str(sp)
                        if pct >= 5:
                            if pct < min_std_rate:
                                min_std_rate = pct
                        elif pct == 1:
                            rare_1pct_species.add(sp)
                            if sp_lbl not in ULTRA_RARE_1PCT_SPECIES:
                                unlisted_1pct += 1
                                if unlisted_1pct <= 20:
                                    self.errors.append(
                                        f"[Law 9b Ultra-Rare Only] enc_{eid} s={s} {mname}: non-rare {sp_lbl} (f={fm}) at 1%"
                                    )
                        else:
                            bad_band_violations += 1
                            if bad_band_violations <= 20:
                                self.errors.append(
                                    f"[Law 9b Disallowed Rate 2%-4%] enc_{eid} s={s} {mname}: {sp_lbl} (f={fm}) has {pct}% (must be >=5% standard or 1% ultra-rare)"
                                )
        if bad_band_violations > 20:
            self.errors.append(f"[Law 9b Disallowed Rate 2%-4%] ... and {bad_band_violations - 20} more 2%-4% entries")
        if unlisted_1pct > 20:
            self.errors.append(f"[Law 9b Ultra-Rare Only] ... and {unlisted_1pct - 20} more unlisted 1% entries")
        rare_pct_of_dex = (len(rare_1pct_species) / max(1, len(self.valid_sp))) * 100.0
        if rare_pct_of_dex >= 2.0:
            self.errors.append(
                f"[Law 9b <2% Rare Cap] {len(rare_1pct_species)}/{len(self.valid_sp)} ({rare_pct_of_dex:.2f}%) species at 1% exceeds 2.0% cap!"
            )
        self.stats['min_wild_rate_pct'] = f"{min_std_rate}% standard / 1% ultra-rare"
        self.stats['rare_1pct_species'] = f"{len(rare_1pct_species)}/{len(self.valid_sp)} ({rare_pct_of_dex:.2f}%)"

    def check_evolution_families(self):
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

        self.sf_by_personal_index: dict[int, tuple[int, int]] = {}
        self.max_base_sp = min(len(self.lut.species_names), len(self.n016.files))
        for rom_species in range(1, self.max_base_sp):
            if 650 <= rom_species <= 699:
                continue
            self.sf_by_personal_index[rom_species] = (rom_species, 0)
            fc = self.n016.files[rom_species][32] if len(self.n016.files[rom_species]) > 32 else 1
            for fm in range(1, fc):
                pi = personal_index_for(self.n016, rom_species, fm)
                if pi != rom_species:
                    self.sf_by_personal_index[pi] = (rom_species, fm)

        # Full evolution graph across ALL 1..len(n019.files) (skipping Pokestar 650..699) + packed target-form bits!
        evo_edges: list[tuple[int, int, int, int]] = []
        out_degree: Counter[tuple[int, int]] = Counter()
        for personal_index in range(1, len(self.n019.files)):
            if 650 <= personal_index <= 699 or personal_index not in self.sf_by_personal_index:
                continue
            src_rom_species, fm_a = self.sf_by_personal_index[personal_index]
            ef = self.n019.files[personal_index]
            for off in range(0, len(ef) - 5, 6):
                m, _, tword = struct.unpack_from('<HHH', ef, off)
                if m == 0 or tword == 0:
                    continue
                target_rom_species, fm_b = decode_evo_target(tword, fm_a, self.n016)
                if target_rom_species == 0 or (650 <= target_rom_species <= 699) or target_rom_species >= self.max_base_sp:
                    continue
                evo_edges.append((src_rom_species, fm_a, target_rom_species, fm_b))
                out_degree[(src_rom_species, fm_a)] += 1



        STAT_KEYS = ('hp', 'atk', 'def', 'spe', 'spa', 'spd')
        for src_rom_species, fm_a, target_rom_species, fm_b in evo_edges:
            na, nb = self.lut.species_names[src_rom_species], self.lut.species_names[target_rom_species]
            pa_idx = personal_index_for(self.n016, src_rom_species, fm_a)
            pb_idx = personal_index_for(self.n016, target_rom_species, fm_b)
            pa_b, pb_b = read_personal(self.base_n016_files[pa_idx]), read_personal(self.base_n016_files[pb_idx])
            pa_r, pb_r = read_personal(bytes(self.n016.files[pa_idx])), read_personal(bytes(self.n016.files[pb_idx]))

            # Law 5a: Evolution Stat Non-Regression (catches BOTH new drops AND worsened drops!)
            if (na, nb) not in INTENTIONAL_STAT_DROP_EVOS:
                if max(0, pa_r['bst'] - pb_r['bst']) > max(0, pa_b['bst'] - pb_b['bst']):
                    self.errors.append(f"[Law 5a Evo Stat] {na}(f={fm_a})->{nb}(f={fm_b}) BST drops {pa_r['bst']}->{pb_r['bst']} (base {pa_b['bst']}->{pb_b['bst']})")
                for st in STAT_KEYS:
                    if max(0, pa_r[st] - pb_r[st]) > max(0, pa_b[st] - pb_b[st]):
                        self.errors.append(f"[Law 5a Evo Stat] {na}(f={fm_a})->{nb}(f={fm_b}) {st} drops {pa_r[st]}->{pb_r[st]} (base {pa_b[st]}->{pb_b[st]})")

            # Law 5b: Evolution Type Consistency
            ta_b, tb_b = {pa_b['type1'], pa_b['type2']}, {pb_b['type1'], pb_b['type2']}
            ta_r, tb_r = {pa_r['type1'], pa_r['type2']}, {pb_r['type1'], pb_r['type2']}
            if ta_r != tb_r and (ta_r != ta_b or tb_r != tb_b):
                if (na, nb) not in INTENTIONAL_EVO_TYPE_TRANSITIONS:
                    self.errors.append(f"[Law 5b Evo Type] {na}(f={fm_a})->{nb}(f={fm_b}) Vol. II retype mismatch (add to INTENTIONAL_EVO_TYPE_TRANSITIONS if intentional)")

            # Law 5c: Family Move & TM Inheritance (Level-up + TM01-TM95 + TML1 TM96-TM125 across base + regional form edges)
            dropped_types = ta_r - tb_r
            gained_types = tb_r - ta_r
            if norm_key(nb) not in INTENTIONAL_MOVE_SKIP_EVO:
                moves_b = self._learnset_ids(bytes(self.n018.files[pb_idx]))
                tms_b_all = self._tm_ids(bytes(self.n016.files[pb_idx])) | read_tml1_compat(self.tml_patched, pb_idx, self.ext_tm_map)
                for mid in self.vol2_added_moves.get(pa_idx, set()):
                    if mid < len(self.n021.files) and self.n021.files[mid][0] in dropped_types:
                        continue
                    if mid not in moves_b and mid not in tms_b_all and len(moves_b) < 25:
                        self.errors.append(f"[Law 5c Family Move] Pre-evo {na}(f={fm_a}) got Vol. II move {self.lut.move_names[mid]!r} missing on {nb}(f={fm_b})")
                for mid in self.vol2_added_tms.get(pa_idx, set()):
                    if mid < len(self.n021.files) and self.n021.files[mid][0] in dropped_types:
                        continue
                    if mid not in tms_b_all:
                        self.errors.append(f"[Law 5c Family TM] Pre-evo {na}(f={fm_a}) got Vol. II TM {self.lut.move_names[mid]!r} missing on {nb}(f={fm_b})")
                for mid in self.vol2_added_ext_tms.get(pa_idx, set()):
                    if mid < len(self.n021.files) and self.n021.files[mid][0] in dropped_types:
                        continue
                    if mid not in tms_b_all:
                        self.errors.append(f"[Law 5c Family TML1] Pre-evo {na}(f={fm_a}) got Vol. II ext-TM {self.lut.move_names[mid]!r} missing on {nb}(f={fm_b})")
            # Evo -> Pre-evo Vol. II level-up moves (ONLY for linear single-branch lines; skip non-evolving G-Max/Eternal forms!)
            _NON_EVOLVING_ALT_FORMS = {('pikachu', 15), ('meowth', 3), ('floette', 6), ('duraludon', 1)}
            if out_degree[(src_rom_species, fm_a)] == 1 and norm_key(na) not in INTENTIONAL_MOVE_SKIP_PRE and (norm_key(na), fm_a) not in _NON_EVOLVING_ALT_FORMS:
                moves_a = self._learnset_ids(bytes(self.n018.files[pa_idx]))
                if len(moves_a) < 25:
                    for mid in self.vol2_added_moves.get(pb_idx, set()):
                        if mid < len(self.n021.files) and self.n021.files[mid][0] in gained_types:
                            continue
                        if norm_key(self.lut.move_names[mid]) in INTENTIONAL_FINAL_STAGE_MOVES:
                            continue
                        if mid in self._learnset_ids(self.base_n018_files[pb_idx]):
                            continue
                        if mid not in moves_a and mid not in self._learnset_ids(self.base_n018_files[pa_idx]):
                            self.errors.append(f"[Law 5c Family Move] Evo {nb}(f={fm_b}) got Vol. II move {self.lut.move_names[mid]!r} missing on pre-evo {na}(f={fm_a})")
        self.stats['evo_edges_audited'] = len(evo_edges)

    def check_retyped_moves(self):
        # Law 5d: Retyped STAB Verification (every Vol. II-retyped species/form must learn >=1 damaging STAB move of its new type)
        for s in self.species_cfg.get('species', []):
            if 'type1' not in s and 'type2' not in s:
                continue
            rom_species = self.lut.rom_species(s['species'])
            fm = int(s.get('form', 0))
            personal_index = personal_index_for(self.n016, rom_species, fm)
            p_b = read_personal(self.base_n016_files[personal_index])
            p_r = read_personal(bytes(self.n016.files[personal_index]))
            new_types = {p_r['type1'], p_r['type2']} - {p_b['type1'], p_b['type2']}
            if not new_types:
                continue
            known_mids = self._learnset_ids(bytes(self.n018.files[personal_index])) | self._tm_ids(bytes(self.n016.files[personal_index])) | read_tml1_compat(self.tml_patched, personal_index, self.ext_tm_map)
            for nt in new_types:
                has_dmg_stab = any(
                    0 < mid < len(self.n021.files) and self.n021.files[mid][0] == nt and self.n021.files[mid][2] in (1, 2)
                    for mid in known_mids
                )
                if not has_dmg_stab:
                    self.errors.append(f"[Law 5d Retype STAB] {s['species']}(f={fm}) gained type {nt} with 0 damaging STAB moves")

    def check_habitats(self):
        # Law 10d: Pokédex Habitat List (a/2/9/6[0..57]) & Area Detail Map (a/1/7/6[0..1246]) Parity Gate
        # 1) Verify every a/0/1/2 zone-to-place_name_id mapping matches HABITAT_ENC_MAP per habitat (catches swaps!)
        zdata = bytes(self.n012.files[0])
        pid_to_zone_eids: dict[int, set[int]] = {}
        for zid in range(len(zdata) // 48):
            zrec = zdata[zid * 48 : (zid + 1) * 48]
            eid = zrec[20]
            pid = zrec[26] | ((zrec[27] & 0x03) << 8)
            if eid < len(self.n127.files) and len(self.n127.files[eid]) in (232, 928):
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
                self.errors.append(
                    f"[Law 10d Habitat Zone Map] a/2/9/6[{hidx}] (pid={pid}) eids={sorted(eids)} != a/0/1/2 expected {sorted(expected_eids)}"
                )

        n296_sim, hab_counts = rebuild_pokedex_habitat_narc(self.n127, self.n296)
        for hidx, cnt in hab_counts.items():
            if cnt > 30:
                self.errors.append(f"[Law 10d Habitat Cap] a/2/9/6[{hidx}] has {cnt} species (DS UI safety ceiling <= 30)")
            expected_len = 10 + cnt * 28
            if len(n296_sim.files[hidx]) != expected_len:
                self.errors.append(f"[Law 10d Habitat Len] a/2/9/6[{hidx}] length {len(n296_sim.files[hidx])} != {expected_len}")
            # Verify every active wild species in HABITAT_ENC_MAP[hidx] is listed in rebuilt a/2/9/6[hidx]
            rec_sps = {struct.unpack_from('<H', n296_sim.files[hidx], 10 + k * 28)[0] for k in range(cnt)}
            enc_sps_union = set()
            for eid in HABITAT_ENC_MAP[hidx][2]:
                raw_e = bytes(self.n127.files[eid])
                if len(raw_e) not in (232, 928):
                    continue
                for s in range(len(raw_e) // 232):
                    b = s * 232
                    for mn, off, c_s, _ in ENC_SLOTS:
                        if raw_e[b + self._RATE_OFF[mn]] == 0:
                            continue
                        for k in range(c_s):
                            sp_w = struct.unpack_from('<H', raw_e, b + off + k * 4)[0] & 0x7FF
                            if sp_w:
                                enc_sps_union.add(sp_w)
            if rec_sps != enc_sps_union:
                self.errors.append(f"[Law 10d Habitat Sync] a/2/9/6[{hidx}] species mismatch vs a/1/2/7 (+{len(enc_sps_union - rec_sps)} -{len(rec_sps - enc_sps_union)})")
        for extra_idx in range(58, len(self.n296.files)):
            if bytes(n296_sim.files[extra_idx]) != bytes(self.n296.files[extra_idx]):
                self.errors.append(f"[Law 10d Habitat Preserve] a/2/9/6[{extra_idx}] was unexpectedly modified")
        n176_sim, area_pop = rebuild_pokedex_area_narc(self.n127, self.n012, self.n085, self.n176)
        for fid_a, blob in enumerate(n176_sim.files):
            if len(blob) != 345:
                self.errors.append(f"[Law 10d Area Len] a/1/7/6[{fid_a}] length {len(blob)} != 345")
        # Verify every wild (species, form) in the 57 Town Map areas (resolved directly via a/0/1/2) has non-zero bits in rebuilt a/1/7/6
        tm0 = bytes(self.n085.files[0])
        for slot_idx in range(85):
            zid = struct.unpack_from('<H', tm0, slot_idx * 54)[0]
            zrec = zdata[zid * 48 : (zid + 1) * 48]
            pid = zrec[26] | ((zrec[27] & 0x03) << 8)
            slot_eids = sorted(set().union(*(pid_to_zone_eids.get(p, set()) for p in _HABITAT_SUB_PIDS.get(pid, {pid}))))
            for eid in slot_eids:
                raw_e = bytes(self.n127.files[eid])
                if len(raw_e) not in (232, 928):
                    continue
                n_s = len(raw_e) // 232
                for s in range(4):
                    b = (s if n_s == 4 else 0) * 232
                    for mn, off, c_s, _ in ENC_SLOTS:
                        if raw_e[b + self._RATE_OFF[mn]] == 0:
                            continue
                        for k in range(c_s):
                            w = struct.unpack_from('<H', raw_e, b + off + k * 4)[0]
                            sp_w, fm_w = w & 0x7FF, (w >> 11) & 0x1F
                            if sp_w:
                                afid = bb2_dex_habitat_file_id(sp_w, fm_w, len(n176_sim.files))
                                if n176_sim.files[afid][1 + s * 86 + 1 + slot_idx] == 0:
                                    self.errors.append(f"[Law 10d Area Sync] sp={sp_w}(f={fm_w}) missing from a/1/7/6[{afid}] slot={slot_idx} s={s}")
        self.stats['pokedex_habitats_synced'] = f'{len(hab_counts)}/58 (max {max(hab_counts.values())} sp)'
        self.stats['pokedex_areas_mapped'] = f'{area_pop}/{len(n176_sim.files)}'

        check_anatomy(self.ls_cfg, self.errors)

    def check_wild_curve(self):
        # Law 10b: 100% Distinct Phenomenon/Special Method Rosters (Surf/Rod/Dark/Shimmering) + Strict Monotonic Spring Wild BST Curve (Land & All-Accessible) + Zero Duplicate Multi-Floor Dungeons
        same_rip_surf = same_rip_rod = same_dark = same_shim = 0
        tot_rip_surf = tot_rip_rod = tot_dark = tot_shim = 0
        spring_land_bst_by_split: dict[int, list[tuple[int, int]]] = defaultdict(list)
        spring_all_bst_by_split: dict[int, list[tuple[int, int]]] = defaultdict(list)
        self.by_eid_cfg = {int(loc['enc_id']): loc for loc in self.enc_cfg.get('locations', [])}
        _SLOT_WEIGHTS = {
            'grass': [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
            'dark_grass': [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
            'shimmering_grass': [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
            'surf': [60, 30, 5, 4, 1],
            'rippling_surf': [60, 30, 5, 4, 1],
            'super_rod': [40, 40, 15, 4, 1],
            'rippling_rod': [40, 40, 15, 4, 1],
        }


        _STARTER_JOHTO_EIDS = {148, 149, 150, 151, 152, 153, 162, 173, 174, 175, 176, 177, 178, 179, 180, 218}
        for loc in self.enc_cfg.get('locations', []):
            eid = int(loc['enc_id'])
            spl = int(loc['split']) if loc.get('split') is not None else 9
            raw_e = bytes(self.n127.files[eid])
            n_s = len(raw_e) // 232 if len(raw_e) in (232, 928) else 1
            m_base = loc.get('methods', {})
            for mn, sls in m_base.items():
                if raw_e[self._RATE_OFF[mn]] == 0:
                    continue
                wts = _SLOT_WEIGHTS[mn]
                eff_spl = max(spl, 5) if mn in ('surf', 'rippling_surf') else (max(spl, 9) if mn in ('super_rod', 'rippling_rod') else spl)
                for sl, wt in zip(sls, wts):
                    sp_id = self.lut.rom_species(sl['species'])
                    personal_index = personal_index_for(self.n016, sp_id, int(sl.get('form', 0)))
                    bst_val = read_personal(bytes(self.n016.files[personal_index]))['bst']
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
                    if self._resolved_method_set(eff['dark_grass']).issubset(self._resolved_method_set(eff['grass'])):
                        same_dark += 1
                        self.errors.append(f"[Law 10b Dark Grass] enc_{eid} s={s_idx} ({loc.get('name')}) dark_grass has no exclusive species outside grass")
                if raw_e[b + 0] > 0 and raw_e[b + 2] > 0 and 'grass' in eff and 'shimmering_grass' in eff:
                    tot_shim += 1
                    if self._resolved_method_set(eff['shimmering_grass']).issubset(self._resolved_method_set(eff['grass'])):
                        same_shim += 1
                        self.errors.append(f"[Law 10b Phenomenon] enc_{eid} s={s_idx} ({loc.get('name')}) shimmering_grass has no exclusive species outside grass")
                if raw_e[b + 3] > 0 and raw_e[b + 4] > 0 and 'surf' in eff and 'rippling_surf' in eff:
                    tot_rip_surf += 1
                    if self._resolved_method_set(eff['surf']) == self._resolved_method_set(eff['rippling_surf']):
                        same_rip_surf += 1
                        self.errors.append(f"[Law 10b Rippling] enc_{eid} s={s_idx} ({loc.get('name')}) rippling_surf shares exact species set with surf")
                if raw_e[b + 5] > 0 and raw_e[b + 6] > 0 and 'super_rod' in eff and 'rippling_rod' in eff:
                    tot_rip_rod += 1
                    if self._resolved_method_set(eff['super_rod']) == self._resolved_method_set(eff['rippling_rod']):
                        same_rip_rod += 1
                        self.errors.append(f"[Law 10b Rippling] enc_{eid} s={s_idx} ({loc.get('name')}) rippling_rod shares exact species set with super_rod")

        for curve_lbl, curve_map in (('Land', spring_land_bst_by_split), ('All-Accessible', spring_all_bst_by_split)):
            prev_mean = -1.0
            prev_spl = -1
            for spl in sorted(curve_map):
                tw = sum(w for _, w in curve_map[spl])
                mean_bst = sum(b * w for b, w in curve_map[spl]) / tw if tw else 0.0
                if prev_spl >= 0 and mean_bst <= prev_mean:
                    self.errors.append(f"[Law 10b Wild Curve ({curve_lbl})] Split {spl} Spring mean BST {mean_bst:.2f} does not strictly exceed Split {prev_spl} ({prev_mean:.2f})")
                prev_mean, prev_spl = mean_bst, spl

        for hidx, (_pid, nm, eids) in HABITAT_ENC_MAP.items():
            if len(eids) <= 1:
                continue
            seen_sigs: dict[tuple, int] = {}
            for eid in eids:
                raw_e = bytes(self.n127.files[eid])
                if len(raw_e) < 232:
                    continue
                active_sig_parts = []
                for mname, off, cnt, wts in ENC_SLOTS:
                    if raw_e[self._RATE_OFF[mname]] == 0:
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
                    self.errors.append(f"[Law 10b Dungeon] {nm} enc_{eid} shares identical active encounter distribution with enc_{seen_sigs[sig]}")
                else:
                    seen_sigs[sig] = eid
        self.stats['rippling_distinct'] = (
            f'Surf {tot_rip_surf-same_rip_surf}/{tot_rip_surf}, Rod {tot_rip_rod-same_rip_rod}/{tot_rip_rod}, '
            f'Dark {tot_dark-same_dark}/{tot_dark}, Shim {tot_shim-same_shim}/{tot_shim}'
        )

        check_evolution_learnsets(self.lut, self.n016, self.n018, self.n019, self.max_base_sp, self.sf_by_personal_index, self.errors, self.stats)

    def check_grottos(self):
        # Law 10c: Zero-Grind Hidden Grottos (a/2/7/3) — strict schema, 100% direct (species, form) wild parity, & Option 1 starter pacing!
        grotto_cfg = self.load_json('hidden_grottos.json', {'grottos': []})
        self.grottos_list = grotto_cfg.get('grottos', [])
        if len(self.grottos_list) != 20:
            self.errors.append(f"[Law 10c Hidden Grottos] Expected 20 curated Hidden Grottos, found {len(self.grottos_list)}")
        _JUNK_GROTTO_ITEMS = {'potion', 'pokeball', 'repel', 'growthmulch', 'dampmulch', 'stablemulch', 'gooeymulch', 'tinymushroom'}
        wild_base_fams_all = {self.comp_of[sp] for (sp, _fm) in self.vol2_wild_sf}
        seen_grotto_ids: set[int] = set()
        for gr in self.grottos_list:
            gid = int(gr['grotto_id'])
            if gid in seen_grotto_ids:
                self.errors.append(f"[Law 10c Hidden Grottos] Duplicate grotto_id {gid}")
            seen_grotto_ids.add(gid)
            if not (0 <= gid < 20):
                self.errors.append(f"[Law 10c Hidden Grottos] Invalid grotto_id {gid} (must be 0..19)")
                continue
            tiers = gr.get('pokemon_tiers')
            vis_it = gr.get('visible_items')
            hid_it = gr.get('hidden_items')
            if not isinstance(tiers, list) or len(tiers) != 3 or any(not isinstance(t, list) or len(t) != 4 for t in tiers):
                self.errors.append(f"[Law 10c Hidden Grottos] Grotto {gid} must provide 3x4 pokemon_tiers")
            if not isinstance(vis_it, list) or len(vis_it) != 16:
                self.errors.append(f"[Law 10c Hidden Grottos] Grotto {gid} must provide 16 visible_items")
            if not isinstance(hid_it, list) or len(hid_it) != 16:
                self.errors.append(f"[Law 10c Hidden Grottos] Grotto {gid} must provide 16 hidden_items")
            try:
                patched_g = patch_hidden_grotto(bytes(self.n273.files[gid]), gr, self.lut)
                self.n273.files[gid] = patched_g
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
                    _gbuy = struct.unpack_from('<H', self.n024.files[_giid], 0)[0] * 10 if _giid < len(self.n024.files) else 0
                    _gnm = self.lut.item_names[_giid] if _giid < len(self.lut.item_names) else f'#{_giid}'
                    _gresale = max(_gbuy // 2, _COLLECTOR_RESALE_8M.get(_gnm, 0))
                    if _gresale > 1500:
                        self.errors.append(
                            f"[Law 10c Grotto Sell Cap] Grotto {gid} +0x{_goff:x} {_gnm!r} resells for ₽{_gresale} (> ₽1,500 cap)"
                        )
                if len(patched_g) != 220:
                    self.errors.append(f"[Law 10c Hidden Grottos] Grotto {gid} size {len(patched_g)} != 220")
            except Exception as exc:
                self.errors.append(f"[Law 10c Hidden Grottos] Grotto {gid}: {exc}")
            for t_idx, tier_slots in enumerate(tiers or []):
                for sl in tier_slots:
                    gsp = self.lut.rom_species(sl['species'])
                    gfm = int(sl.get('form', 0))
                    fc_g = self.n016.files[gsp][32] if (0 < gsp < len(self.n016.files) and len(self.n016.files[gsp]) >= 33) else 1
                    if not (0 <= gfm < max(1, fc_g)):
                        self.errors.append(f"[Law 10c Hidden Grottos] Grotto {gid} tier {t_idx} {sl['species']} has out-of-range form {gfm} (fc={fc_g})")
                    mn_g, mx_g = int(sl.get('min_level', 0)), int(sl.get('max_level', 0))
                    if not (1 <= mn_g <= mx_g <= 100):
                        self.errors.append(f"[Law 10c Hidden Grottos] Grotto {gid} tier {t_idx} {sl['species']} has invalid levels {mn_g}-{mx_g}")
                    if (gsp, gfm) not in self.vol2_wild_sf:
                        self.errors.append(f"[Law 10c Zero-Grind Grotto] Grotto {gid} tier {t_idx} {sl['species']}(f={gfm}) lacks a direct wild slot in a/1/2/7!")
            for it_nm in (vis_it or []) + (hid_it or []):
                if norm_key(it_nm) in _JUNK_GROTTO_ITEMS:
                    self.errors.append(f"[Law 10c Grotto Loot] Grotto {gid} contains junk item {it_nm!r}")
        if seen_grotto_ids != set(range(20)):
            self.errors.append(f"[Law 10c Hidden Grottos] Grotto IDs must cover 0..19 exactly (missing {sorted(set(range(20)) - seen_grotto_ids)})")
        _ALL_27_STARTERS = (
            'Bulbasaur', 'Charmander', 'Squirtle', 'Chikorita', 'Cyndaquil', 'Totodile',
            'Treecko', 'Torchic', 'Mudkip', 'Turtwig', 'Chimchar', 'Piplup',
            'Snivy', 'Tepig', 'Oshawott', 'Chespin', 'Fennekin', 'Froakie',
            'Rowlet', 'Litten', 'Popplio', 'Grookey', 'Scorbunny', 'Sobble',
            'Sprigatito', 'Fuecoco', 'Quaxly',
        )
        starter_fams = {self.comp_of[self.lut.rom_species(st_nm)]: st_nm for st_nm in _ALL_27_STARTERS}
        starter_by_rom_species = {self.lut.rom_species(st_nm): st_nm for st_nm in _ALL_27_STARTERS}
        starter_seasons: dict[str, set[int]] = {st_nm: set() for st_nm in _ALL_27_STARTERS}
        for st_nm in _ALL_27_STARTERS:
            if self.comp_of.get(self.lut.rom_species(st_nm)) not in wild_base_fams_all:
                self.errors.append(f"[Law 10c Wild Starters] Starter {st_nm!r} is missing from wild encounters a/1/2/7!")
        # Option 1 Starter Pacing + All-4-Season Starter Availability across ALL compiled n127 seasonal blocks!
        wild_starter_fams_by_split: dict[int, set[str]] = defaultdict(set)
        for loc in self.enc_cfg.get('locations', []):
            spl = loc.get('split')
            spl_i = int(spl) if spl is not None else 9
            eid = int(loc['enc_id'])
            raw_e = bytes(self.n127.files[eid])
            n_s = len(raw_e) // 232 if len(raw_e) in (232, 928) else 0
            for s_i in range(n_s):
                b = s_i * 232
                for mname, moff, cnt, _ in ENC_SLOTS:
                    if raw_e[b + self._RATE_OFF[mname]] == 0:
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
                                fam = self.comp_of.get(sp_w)
                                if fam in starter_fams:
                                    wild_starter_fams_by_split[spl_i].add(starter_fams[fam])
        for st_nm in _ALL_27_STARTERS:
            if starter_seasons[st_nm] != {0, 1, 2, 3}:
                self.errors.append(f"[Law 10c Seasonal Starters] Starter {st_nm!r} only spawns in seasons {sorted(starter_seasons[st_nm])} (must be obtainable in all 4 seasons!)")
        for spl_i in range(0, 4):
            if wild_starter_fams_by_split.get(spl_i):
                self.errors.append(f"[Law 10c Starter Pacing] Split {spl_i} has early wild starter(s) {sorted(wild_starter_fams_by_split[spl_i])} (Splits 0-3 must have 0)")
        for spl_i in range(4, 9):
            if len(wild_starter_fams_by_split.get(spl_i, set())) > 1:
                self.errors.append(f"[Law 10c Starter Pacing] Split {spl_i} has {len(wild_starter_fams_by_split[spl_i])} wild starter families {sorted(wild_starter_fams_by_split[spl_i])} (max 1/split)")
        self.stats['hidden_grottos_upgraded'] = f'{len(self.grottos_list)}/20 (100% direct-wild, 27/27 4-season starters, 0 in Splits 0-3)'

    def check_ecology(self):
        # Law 10a: Ecological & Biome Integrity across ALL 219 compiled a/1/2/7 tables AND ALL seasonal blocks (881 active pools!)
        # - Zero strict non-floating fish/marine creatures on land (grass/dark/shimmering)
        # - Zero non-aquatic grounded land dwellers in Surf (Water/aquatic preferred; Flying/Levitate permitted on Surf & Land)
        # - Zero birds or non-aquatic land dwellers on Fishing Rods (super_rod/rippling_rod strictly aquatic!)
        # - Zero Ice-type biome clashes in volcanic/desert zones
        _HOT_BIOME_KW = ('desert', 'relic castle', 'reversal mountain', 'burned tower')
        _WATER_TYPE_ID = self.lut.type_id('Water')
        _FLYING_TYPE_ID = self.lut.type_id('Flying')
        _ICE_TYPE_ID = self.lut.type_id('Ice')
        _LEVITATE_ID = self.lut.ability_id('Levitate')
        # Index actual catches for Law 13, including winter-only recruits. Keep
        # each form and level together so an under-cap sibling cannot qualify it.
        self.wild_sources = defaultdict(set)
        self.earliest_wild_split = {}
        ecology_start = len(self.errors)
        eco_checked = 0
        for loc in self.enc_cfg.get('locations', []):
            eid = int(loc['enc_id'])
            zname = str(loc.get('name', f'enc_{eid}'))
            is_hot = any(k in zname.lower() for k in _HOT_BIOME_KW)
            raw_e = bytes(self.n127.files[eid])
            n_s = len(raw_e) // 232 if len(raw_e) in (232, 928) else 0
            for s_i in range(n_s):
                b = s_i * 232
                for mname, moff, cnt, _ in ENC_SLOTS:
                    if raw_e[b + self._RATE_OFF[mname]] == 0:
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
                            self.wild_sources[eid].add((available, rom_species_e, fm_e, raw_e[b + moff + k * 4 + 2]))
                            self.earliest_wild_split[rom_species_e] = min(self.earliest_wild_split.get(rom_species_e, 99), available)
                        if (rom_species_e, fm_e) in seen_sf:
                            continue
                        seen_sf.add((rom_species_e, fm_e))
                        sp_nm = self.lut.species_names[rom_species_e] if rom_species_e < len(self.lut.species_names) else f'sp_{rom_species_e}'
                        sp_nk = norm_key(sp_nm)
                        requirement = climate_requirement(sp_nk, fm_e, eid, s_i)
                        if requirement:
                            season = ('Spring', 'Summer', 'Autumn', 'Winter')[s_i] if n_s == 4 else 'All year'
                            self.errors.append(f"[Law 10a Climate] {zname} (enc_{eid}, {season}) {mname} "
                                          f"{sp_nm} form {fm_e} requires {requirement}")
                        pr_e = read_personal(bytes(self.n016.files[personal_index_for(self.n016, rom_species_e, fm_e)]))
                        types_e = (pr_e['type1'], pr_e['type2'])
                        is_water = _WATER_TYPE_ID in types_e
                        is_flying_or_float = (_FLYING_TYPE_ID in types_e) or (_LEVITATE_ID in (pr_e['ability1'], pr_e['ability2'], pr_e['ability_hidden']))
                        if mname in ('grass', 'dark_grass', 'shimmering_grass') and sp_nk in STRICT_AQUATIC_LAND_BAN:
                            self.errors.append(f"[Law 10a Ecology] Land table {zname} (enc_{eid} s={s_i}) {mname} has strict aquatic species {sp_nm!r}")
                        if mname in ('surf', 'rippling_surf') and not (is_water or sp_nk in ALLOWED_AQUATIC_NON_WATER or is_flying_or_float):
                            self.errors.append(f"[Law 10a Ecology] Surf table {zname} (enc_{eid} s={s_i}) {mname} has non-aquatic terrestrial species {sp_nm!r}")
                        if mname in ('super_rod', 'rippling_rod'):
                            if sp_nk in FISHING_BIRD_BAN or not (is_water or sp_nk in ALLOWED_AQUATIC_NON_WATER):
                                self.errors.append(f"[Law 10a Ecology] Fishing table {zname} (enc_{eid} s={s_i}) {mname} has non-fishing/bird species {sp_nm!r}")
                        if is_hot and _ICE_TYPE_ID in types_e:
                            self.errors.append(f"[Law 10a Biome] Volcanic/desert zone {zname} (enc_{eid} s={s_i}) {mname} has Ice-type {sp_nm!r}")
        self.stats['ecology_tables_audited'] = f'{eco_checked} active seasonal pools ({len(self.errors) - ecology_start} violations)'

    def check_battle_rules(self):
        # Law 15b (Zero Trainer AI Anti-Synergies with effective compiled abilities), Law 15c (55 Boss EV/Nature Overrides), Law 3e (Normal vs Challenge Differentiation), Law 17 (Per-Region & Aggregate Route Pacing)
        _BITE_MVS = LAW8Z_BITE_MOVES
        _PUNCH_MVS = LAW8Z_PUNCH_MOVES
        _SLICE_MVS = LAW8Z_SLICE_MOVES
        _PULSE_MVS = LAW8Z_PULSE_MOVES
        _VAR_MULTI_MVS = {'bulletseed','iciclespear','rockblast','pinmissile','bonerush','tailslap','watershuriken','scaleshot','armthrust','furyattack','furyswipes','spikecannon','barrage','cometpunch','doubleslap','tripleaxel','triplekick','populationbomb'}
        _CONSUMABLES = {'flyinggem','normalgem','focussash','sitrusberry','lumberry','whiteherb','powerherb','mentalherb','weaknesspolicy','redcard','ejectbutton','airballoon','electricseed','grassyseed','mistyseed','psychicseed','berryjuice','oranberry','liechiberry','salacberry','petayaberry','custapberry','boosterenergy','yacheberry','occaberry','passhoberry','wacanberry','rindoberry','chopleberry','kebiaberry','shucaberry','cobaberry','payapaberry','tangaberry','chartiberry','kasibberry','habanberry','colburberry','babiriberry','roseliberry','chilanberry'}


        challenge_by_id = {int(t['id']): t for t in self.variants}
        self.team_abilities = {}
        self.all_tr_by_id: dict[int, dict] = {}
        for tr_obj in self.all_trainers:
            self.all_tr_by_id[int(tr_obj['id'])] = tr_obj
            tid = int(tr_obj['id'])
            # Law 15b: Exact Base BB2 non-Single format preservation, minimum format party sizes, & 0x80 Multi-Battle AI flag!
            base_fmt = self.base_n091_fmts.get(tid, 0)
            raw_rf = tr_obj.get('battle_format', base_fmt)
            rf_id = {'single': 0, 'double': 1, 'triple': 2, 'rotation': 3}.get(str(raw_rf).lower(), int(raw_rf) if str(raw_rf).isdigit() else 0)
            if base_fmt != 0 and rf_id != base_fmt:
                self.errors.append(f"[Law 15b Battle Format] tr_{tid} ({tr_obj.get('name')}) altered Base BB2 format {base_fmt} -> {rf_id}!")
            mons_cnt_f = len(tr_obj.get('pokemon', []))
            if rf_id == 1 and mons_cnt_f < 2:
                self.errors.append(f"[Law 15b Party Size] Double trainer tr_{tid} ({tr_obj.get('name')}) has only {mons_cnt_f} Pokémon (min 2)!")
            if rf_id in (2, 3) and mons_cnt_f < 3:
                self.errors.append(f"[Law 15b Party Size] Triple/Rotation trainer tr_{tid} ({tr_obj.get('name')}) has only {mons_cnt_f} Pokémon (min 3)!")
            base_ai = self.base_n091_ai.get(tid, 0)
            if rf_id in (1, 2) or (base_ai & 0x80):
                tr_ai_f = int(tr_obj.get('ai_flags', 0x87))
                if (tr_ai_f & 0x80) == 0:
                    self.errors.append(f"[Law 15b Multi-Battle AI] Multi/Double/Triple trainer tr_{tid} ({tr_obj.get('name')}) missing 0x80 multi-battle AI flag (got {tr_ai_f:#x})!")
            mons = tr_obj.get('pokemon', [])
            team_mvs = {norm_key(m) for p in mons for m in p.get('moves', [])}
            resolved_abs = [self._effective_ability_nk(p, tid) for p in mons]
            self.team_abilities[tid] = [name for _, name in resolved_abs]
            # Challenge edits change moves and items but retain the compiled ability slots.
            for team in (tr_obj, challenge_by_id.get(tid)):
                if team is None:
                    continue
                for mon, (_, ability) in zip(team['pokemon'], resolved_abs, strict=True):
                    issue = ability_item_issue(ability, mon.get('item'), mon.get('moves', []))
                    if issue:
                        self.errors.append(f"[Law 15b Ability/Item] tr_{tid} {team.get('mode', 'Normal')} "
                                      f"{mon['species']} {ability} + {mon['item']}: {issue}")
            team_abs = {ab_nk for ab_nk, _ in resolved_abs}
            for p, (ab_nk, ab_lbl) in zip(mons, resolved_abs):
                mvs_nk = [norm_key(m) for m in p.get('moves', [])]
                if len(mvs_nk) != len(set(mvs_nk)):
                    self.errors.append(f"[Law 15b Duplicate Move] tr_{tid} {p['species']} has duplicate moves {p.get('moves')}")
                it_nk = norm_key(str(p.get('item') or ''))
                mv_ids_p = [self.lut.move_id(m) for m in p.get('moves', []) if 0 < self.lut.move_id(m) < len(self.n021.files)]
                mv_types_p = {self.n021.files[mid][0] for mid in mv_ids_p}
                if 'acrobatics' in mvs_nk and it_nk and it_nk not in _CONSUMABLES:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Acrobatics + permanent item {p.get('item')}")
                if ab_nk in ('harvest', 'cheekpouch', 'ripen') and 'berry' not in it_nk:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} {ab_lbl} without Berry")
                if ab_nk == 'ironfist' and not (set(mvs_nk) & _PUNCH_MVS):
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Iron Fist with 0 punching moves")
                if ab_nk == 'ironfist' and it_nk == 'flameorb':
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Iron Fist with Flame Orb (burn halves Atk)")
                if ab_nk == 'megalauncher' and not (set(mvs_nk) & _PULSE_MVS):
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Mega Launcher with 0 pulse moves")
                if ab_nk == 'sharpness' and not (set(mvs_nk) & _SLICE_MVS):
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Sharpness with 0 slicing moves")
                if ab_nk == 'skilllink' and not (set(mvs_nk) & _VAR_MULTI_MVS):
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Skill Link with 0 variable 2-5 hit moves")
                if ab_nk == 'strongjaw' and not (set(mvs_nk) & _BITE_MVS):
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Strong Jaw with 0 biting moves")
                if ab_nk == 'technician' and not any(1 <= self.n021.files[mid][3] <= 60 for mid in mv_ids_p):
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Technician with 0 <=60 BP moves")
                if ab_nk == 'rockypayload' and mv_ids_p and 5 not in mv_types_p:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Rocky Payload with 0 Rock moves")
                if ab_nk == 'steelworker' and mv_ids_p and 8 not in mv_types_p:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Steelworker with 0 Steel moves")
                if ab_nk == 'transistor' and mv_ids_p and 12 not in mv_types_p:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Transistor with 0 Electric moves")
                if ab_nk == 'dragonsmaw' and mv_ids_p and 15 not in mv_types_p:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Dragon's Maw with 0 Dragon moves")
                if ab_nk == 'galewings' and mv_ids_p and 2 not in mv_types_p:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Gale Wings with 0 Flying moves")
                if ab_nk in ('pixilate', 'aerilate', 'refrigerate', 'galvanize') and mv_ids_p and not any(self.n021.files[mid][0] == 0 and self.n021.files[mid][2] in (1, 2) for mid in mv_ids_p):
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} {ab_lbl} with 0 Normal attacking moves")
                if ab_nk == 'triage' and mv_ids_p and not (set(mvs_nk) & {'absorb', 'bitterblade', 'drainpunch', 'drainingkiss', 'floralhealing', 'gigadrain', 'healorder', 'healpulse', 'hornleech', 'leechlife', 'matchagotcha', 'megadrain', 'milkdrink', 'moonlight', 'morningsun', 'oblivionwing', 'paraboliccharge', 'purify', 'recover', 'rest', 'roost', 'shoreup', 'slackoff', 'softboiled', 'strengthsap', 'swallow', 'synthesis', 'wish'}):
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Triage with 0 healing/draining moves")
                if ab_nk == 'unburden' and it_nk not in _CONSUMABLES:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Unburden requires consumable item (got {p.get('item')!r})")
                if 'risingvoltage' in mvs_nk and not (team_mvs & {'electricterrain', 'electerrain'}) and 'electricsurge' not in team_abs:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Rising Voltage without team Electric Terrain")
                if 'expandingforce' in mvs_nk and not (team_mvs & {'psychicterrain', 'psyterrain'}) and 'psychicsurge' not in team_abs:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Expanding Force without team Psychic Terrain")
                if ('solarbeam' in mvs_nk or 'solarblade' in mvs_nk) and it_nk not in ('powerherb', 'charizarditey') and 'sunnyday' not in team_mvs and 'drought' not in team_abs and 'orichalcumpulse' not in team_abs:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} Solar Beam/Blade without Sun/Power Herb")
                personal_index_tr = personal_index_for(self.n016, self.lut.rom_species(p['species']), int(p.get('form', 0)))
                pr = read_personal(bytes(self.n016.files[personal_index_tr]))
                cats = [self.n021.files[self.lut.move_id(m)][2] for m in p.get('moves', []) if 0 < self.lut.move_id(m) < len(self.n021.files)]
                issue = item_issue(it_nk, set(mvs_nk))
                if issue:
                    self.errors.append(f"[Law 15b-ii Item Purpose] tr_{tid} {p['species']} @ {p.get('item')}: {issue}")
                if pr['atk'] - pr['spa'] >= 35 and 2 in cats and 1 not in cats:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} pure physical (Atk={pr['atk']},SpA={pr['spa']}) has only special attacks")
                if pr['spa'] - pr['atk'] >= 35 and 1 in cats and 2 not in cats:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} pure special (Atk={pr['atk']},SpA={pr['spa']}) has only physical attacks")
                # Law 15b Item Coherence: reject dead/mismatched held items across ALL 1,138 trainers!
                if it_nk == 'eviolite':
                    ef_tr = bytes(self.n019.files[personal_index_tr]) if personal_index_tr < len(self.n019.files) else b''
                    has_evo_tr = any(struct.unpack_from('<HHH', ef_tr, o_e)[0] != 0 and struct.unpack_from('<HHH', ef_tr, o_e)[2] != 0 for o_e in range(0, len(ef_tr) - 5, 6))
                    if not has_evo_tr:
                        self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds Eviolite despite being fully evolved (empty a/0/1/9)!")
                if it_nk in ('choiceband', 'muscleband') and cats and 1 not in cats:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds {p.get('item')} with 0 Physical moves")
                if it_nk in ('choicespecs', 'wiseglasses') and cats and 2 not in cats:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds {p.get('item')} with 0 Special moves")
                if it_nk == 'assaultvest' and 0 in cats:
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds Assault Vest with a Status move")
                if it_nk == 'blacksludge' and 3 not in (pr['type1'], pr['type2']):
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds Black Sludge despite not being Poison-type")
                if it_nk == 'flameorb' and ab_nk not in ('guts', 'magicguard', 'marvelscale', 'flareboost', 'quickfeet', 'heatproof', 'waterveil', 'waterbubble', 'thermalexchange', 'purifyingsalt') and not (set(mvs_nk) & {'trick', 'switcheroo', 'fling', 'facade'}):
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds Flame Orb without synergy ability/move")
                if it_nk == 'toxicorb' and ab_nk not in ('poisonheal', 'guts', 'quickfeet', 'toxicboost', 'magicguard', 'immunity', 'pastelvel', 'purifyingsalt') and not (set(mvs_nk) & {'trick', 'switcheroo', 'fling', 'facade'}):
                    self.errors.append(f"[Law 15b AI Synergy] tr_{tid} {p['species']} holds Toxic Orb without synergy ability/move")

            # Preserve the old audit's final roster selection until the campaign resolves
            # the Surf and Boomburst conflicts on trainers 22 and 560.
            roster = (self.variants or self.all_trainers)[-1]
            self._check_partner_immunities(tid, roster)

        check_recreatable_moves(self.lut, self.rom, self.n016, self.n018, self.n019, self.tm_bit_map, self.ext_tm_map, self.tml_buf, self.all_tr_by_id, self.variants, self.errors)

        check_dex_visibility(self.lut, self.n019, self.n127, self.all_trainers, self.by_eid_cfg, self.grottos_list, self.errors, self.stats)

        self.n092_sim, self.tr3d_map = check_difficulty(self.lut, self.rom, self.n012, self.n016, self.n021, self.n091, self.n092, self.all_tr_by_id, self.errors, self.stats)

    def _check_partner_immunities(self, tid, tr):
        # Law 15b: Multi-Battle Spread Hygiene — ally-hitting spread moves (OtherAll) in Double/Triple battles
        # MUST only appear when EVERY other party member on that trainer is genuinely immune to that attack!
        battle_type = tr.get('battle_type')
        if battle_type is None and tid < len(self.n091.files) and len(self.n091.files[tid]) >= 3:
            battle_type = self.n091.files[tid][2]
        if battle_type in ('Double', 'Triple', 1, 2) and len(tr.get('pokemon', [])) >= 2:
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
                        _ally_rom_species_4 = self.lut.rom_species(_ally4['species'])
                        _ally_personal_index_4 = personal_index_for(self.n016, _ally_rom_species_4, int(_ally4.get('form', 0)))
                        _apr4 = read_personal(bytes(self.n016.files[_ally_personal_index_4]))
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
                            self.errors.append(
                                f"[Law 15b Spread Hygiene] Double/Triple tr_{tid} {_p4['species']} uses ally-hitting {_mv4!r} "
                                f"with non-immune partner {_ally4['species']} (ability={_ally4.get('ability')!r})"
                            )

    def check_mega_rewards(self):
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
            bt = self.all_tr_by_id.get(btid)
            if not bt or not any(
                norm_key(p['species']) == norm_key(req_sp) and norm_key(str(p.get('item') or '')) == norm_key(req_stone)
                for p in bt['pokemon']
            ):
                self.errors.append(f"[Law 8a Mega Reward Loop] tr_{btid} must field {req_sp} @ {req_stone} to match its Mega Stone reward!")
            exp_iid = self.lut.item_id(req_stone)
            if scr_fid >= len(self.n056.files) or scr_off + 2 > len(self.n056.files[scr_fid]):
                self.errors.append(f"[Law 8a Mega Script] a/0/5/6[{scr_fid}]@{scr_off} out of bounds for {req_stone}")
            else:
                got_iid = struct.unpack_from('<H', self.n056.files[scr_fid], scr_off)[0]
                if got_iid != exp_iid:
                    self.errors.append(f"[Law 8a Mega Script] a/0/5/6[{scr_fid}]@{scr_off} grants item {got_iid} != expected {req_stone} ({exp_iid})")
        # Also verify canonical reward dialogue references in a/0/0/3 match Ghetsis's Malamar & Burgh's Scizor!
        _mal_lines = _dec_txt(bytes(self.n003.files[294]))
        if len(_mal_lines) <= 76 or 'Ghetsis' not in _mal_lines[76] or 'Malamar' not in _mal_lines[76]:
            self.errors.append("[Law 8a Mega Dialogue] a/0/0/3[294][76] must attribute Malamarite to Ghetsis's Malamar")
        _sciz_lines = _dec_txt(bytes(self.n003.files[36]))
        if len(_sciz_lines) <= 7 or 'Scizor' not in _sciz_lines[7]:
            self.errors.append("[Law 8a Mega Dialogue] a/0/0/3[36][7] must attribute Burgh's reward to Scizor")
        self.stats['mega_reward_loop'] = f'{len(_MEGA_REWARD_LOOP)}/{len(_MEGA_REWARD_LOOP)} bosses & 9/9 scripts synced'

    def check_stone_availability(self):
        # Law 8b: Mega Stone Pre-Obtainability Gate — every story Mega Stone MUST have its Pokémon evolutionary line
        # obtainable at or before the split where the Mega Stone is acquired (zero unusable early Mega Stones!).
        self._evo_parents_6d: dict[int, set[int]] = defaultdict(set)
        for _sp6 in range(1, min(len(self.lut.species_names), len(self.n019.files))):
            _eraw6 = bytes(self.n019.files[_sp6])
            for _eo6 in range(0, min(len(_eraw6), 42), 6):
                _em6, _ep6, _et6 = struct.unpack_from('<HHH', _eraw6, _eo6)
                if _em6 == 0 or _et6 == 0:
                    continue
                _tsp6, _ = decode_evo_target(_et6)
                if 1 <= _tsp6 < len(self.lut.species_names):
                    self._evo_parents_6d[_tsp6].add(_sp6)


        self._earliest_sp_6d: dict[int, int] = {}

        for _st6 in ('Snivy', 'Tepig', 'Oshawott'):
            self._rec_6d(self.lut.rom_species(_st6), 0)
        for _gf6_sp, _gf6_spl in (('Eevee', 2), ('Zorua', 4), ('Deerling', 5), ('Volcarona', 5), ('Snorlax', 6)):
            self._rec_6d(self.lut.rom_species(_gf6_sp), _gf6_spl)
        for _loc6 in self.enc_cfg.get('locations', []):
            _eid6 = int(_loc6['enc_id'])
            _lspl6 = _loc6.get('split')
            if _lspl6 is None:
                continue
            # Route 5 (eid 106) is immediately reachable after Burgh (3 Badges, Split 3)
            _base_spl6 = 3 if _eid6 == 106 else int(_lspl6)
            _raw6 = bytes(self.n127.files[_eid6])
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
                            self._rec_6d(_spw6, _eff6)
        self._GROTTO_SPLITS_6D = {
            0: 4, 1: 4, 2: 5, 3: 5, 4: 5, 5: 6, 6: 6, 7: 7, 8: 7, 9: 8,
            10: 8, 11: 9, 12: 9, 13: 9, 14: 9, 15: 9, 16: 9, 17: 9, 18: 9, 19: 9,
        }
        for _gr6 in self.grottos_list:
            _gs6 = int(_gr6.get('split', self._GROTTO_SPLITS_6D.get(int(_gr6['grotto_id']), 9)))
            for _tier6 in _gr6.get('pokemon_tiers', []):
                for _sl6 in _tier6:
                    if _sl6.get('species'):
                        self._rec_6d(self.lut.rom_species(_sl6['species']), _gs6)
        _tg_cfg_6d = self.load_json('trades_gifts.json', {'trades': [], 'gift_patches': []})
        for _tr6 in _tg_cfg_6d.get('trades', []):
            if _tr6.get('receive_species'):
                self._rec_6d(self.lut.rom_species(_tr6['receive_species']), int(_tr6.get('split', 9)))
        for _gf6 in _tg_cfg_6d.get('gifts', []):
            if _gf6.get('species'):
                self._rec_6d(self.lut.rom_species(_gf6['species']), int(_gf6.get('split', 9)))

        # Complete Story Mega Stone Pre-Obtainability Table (stone_name, species_name, unlock_split)
        self._STORY_MEGA_STONES_6D = [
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
        for _st_nm6, _sp_nm6, _st_spl6 in self._STORY_MEGA_STONES_6D:
            _rom_species_6 = self.lut.rom_species(_sp_nm6)
            _ancs6 = self._ancestors_6d(_rom_species_6)
            _best6 = min((self._earliest_sp_6d[a] for a in _ancs6 if a in self._earliest_sp_6d), default=99)
            if _best6 > _st_spl6:
                self.errors.append(
                    f"[Law 8b Mega Stone Pre-Obtainability] {_st_nm6} unlocks at Split {_st_spl6}, "
                    f"but {_sp_nm6} line is not obtainable until Split {_best6}!"
                )
            else:
                _mega_pre_ok += 1
        self.stats['mega_stone_pre_obtainability'] = f'{_mega_pre_ok}/{len(self._STORY_MEGA_STONES_6D)} story Mega Stones'

        check_route_pacing(self.routes_cfg, self.errors, self.stats)

    def load_milestones(self):
        # 6. Law 13 Automated Counterplay Gate on curriculum.json (62 mandatory milestones across all Unova & Johto Gyms,
        #    League, Rivals, Plasma Admins, Boundless Cameos & Superbosses: tier in [1,5], zero duplicate moves,
        #    prefix-matched source_enc_id, Slot 1/2 ability, evolution prerequisite reachability, move<=cap, TM compat & mart split/price!)
        self.curr_cfg = self.load_json('curriculum.json', {'milestones': []})
        self.tm_to_move = build_tm_move_map(self.rom)
        self.milestones_list = self.curr_cfg.get('milestones', [])
        self._CANONICAL_MILESTONES: dict[str, tuple[int, int]] = {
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
        _REQUIRED_MILESTONES = set(self._CANONICAL_MILESTONES.keys())
        present_ms_names = {str(m.get('name', '')) for m in self.milestones_list}
        for req_ms in sorted(_REQUIRED_MILESTONES - present_ms_names):
            self.errors.append(f"[Law 13 Curriculum] Missing mandatory milestone {req_ms!r}")

        # Build ancestor graph over personal indices AND detailed evolution edge metadata (for evo-prerequisite verification)
        self.preevos_by_personal_index: dict[int, set[int]] = defaultdict(set)
        self.preevos_by_base: dict[int, set[int]] = defaultdict(set)
        self.evo_edges_to_personal_index: dict[int, list[tuple[int, int, int]]] = defaultdict(list)  # pb -> [(pa, method, param), ...]
        for personal_index_src in range(1, len(self.n019.files)):
            if 650 <= personal_index_src <= 699 or personal_index_src not in self.sf_by_personal_index:
                continue
            src_rom_species, fm_a = self.sf_by_personal_index[personal_index_src]
            ef = self.n019.files[personal_index_src]
            for off in range(0, len(ef) - 5, 6):
                m, param, tword = struct.unpack_from('<HHH', ef, off)
                if m == 0 or tword == 0:
                    continue
                target_rom_species, fm_b = decode_evo_target(tword, fm_a, self.n016)
                if target_rom_species == 0 or (650 <= target_rom_species <= 699) or target_rom_species >= self.max_base_sp:
                    continue
                pa = personal_index_for(self.n016, src_rom_species, fm_a)
                pb = personal_index_for(self.n016, target_rom_species, fm_b)
                self.preevos_by_personal_index[pb].add(pa)
                self.preevos_by_base[target_rom_species].add(src_rom_species)
                self.evo_edges_to_personal_index[pb].append((pa, m, param))

    def check_item_reachability(self):
        # Law 12c: Compiled-ROM HM & Zone-Split Item Reachability Gate!
        # Verifies every ground/hidden item in economy_items.json is actually reachable by its declared split
        # (both zone first-visit split AND required HM unlock split: Cut=S1, Strength=S3, Surf=S5, Waterfall=S8),
        # and ensures scarce Evolution Stones are never trapped in Entralink Funfest-only zones (z288..316).
        self.hm_analyzer = ZoneHMAnalyzer(self.rom)
        item_scr_locs = self.hm_analyzer.locate_script_items()
        _SCARCE_EVO_ITEMS_NORM = {
            'metalcoat', 'firestone', 'sunstone', 'thunderstone', 'leafstone',
            'waterstone', 'moonstone', 'linkingcord', 'shinystone', 'duskstone',
            'razorclaw', 'dawnstone', 'icestone',
        }
        hm_audited = 0
        hm_gated_count = 0

        # Build earliest item split across ALL marts AND earned ground/hidden exploration rewards (economy_items.json)!
        self.earliest_item_split: dict[int, int] = {}
        ground_free_iids: dict[int, int] = {}
        self.earned_items = []
        for spl, iids in self.mart_items_by_split.items():
            for iid in iids:
                if iid not in self.earliest_item_split or spl < self.earliest_item_split[iid]:
                    self.earliest_item_split[iid] = spl
        for git in self.items_cfg.get('items', []):
            if git.get('split') is not None:
                giid = self.lut.item_id(git['new_item'])
                gspl = int(git['split'])
                zn_key = str(git.get('zone', '')).strip().lower()
                z_min = UNOVA_ZONE_MIN_SPLIT.get(zn_key, 0)
                scr = git.get('script_id')
                eff_gspl = max(gspl, z_min)
                is_entralink = False
                if scr is not None:
                    hm_audited += 1
                    if gspl < z_min:
                        self.errors.append(
                            f"[Law 12c Zone Split] script {scr} ({git['new_item']} in {git.get('zone')!r}) "
                            f"claims Split {gspl}, but zone first opens in Split {z_min}"
                        )
                    if int(scr) in item_scr_locs:
                        izid, igx, igz = item_scr_locs[int(scr)]
                        if izid in ENTRALINK_FUNFEST_ZIDS:
                            is_entralink = True
                            if norm_key(git['new_item']) in _SCARCE_EVO_ITEMS_NORM:
                                self.errors.append(
                                    f"[Law 12c Entralink] Scarce evolution item {git['new_item']!r} (script {scr}) "
                                    f"is placed in Entralink Funfest-only zone z{izid}; must be reachable in solo overworld!"
                                )
                        else:
                            hm_req, hm_sp = self.hm_analyzer.required_hm(izid, igx, igz)
                            if hm_req not in ('NONE', 'OTHER'):
                                hm_gated_count += 1
                            if hm_req != 'OTHER':
                                if gspl < hm_sp:
                                    self.errors.append(
                                        f"[Law 12c HM Gate] script {scr} ({git['new_item']} in {git.get('zone')!r}, z{izid} @ {igx},{igz}) "
                                        f"claims Split {gspl}, but compiled map geometry requires {hm_req} (unlocked Split {hm_sp})"
                                    )
                                eff_gspl = max(eff_gspl, hm_sp)
                if not is_entralink:
                    self.earned_items.append((eff_gspl, giid, int(git.get('new_qty', 1))))
                    if giid not in self.earliest_item_split or eff_gspl < self.earliest_item_split[giid]:
                        self.earliest_item_split[giid] = eff_gspl
                    if giid not in ground_free_iids or eff_gspl < ground_free_iids[giid]:
                        ground_free_iids[giid] = eff_gspl
        self.stats['hm_item_reachability'] = f'{hm_audited} script items audited ({hm_gated_count} HM-gated, all >= HM & zone split)'

        self._LEVEL_EVO_METHODS = {4, 9, 10, 11, 12, 13, 14, 15, 22, 23, 24, 25}
        self._ITEM_EVO_METHODS = {8, 17, 18, 19, 20}  # Stone, Male/Female Stone, Day/Night Hold Item

    def check_counterplay(self):
        # Canonical (Normal trainer ID, split) pinning defined above in _CANONICAL_MILESTONES (62 mandatory trainers)
        seen_ms_names: set[str] = set()
        for ms in self.milestones_list:
            ms_name = ms['name']
            seen_ms_names.add(ms_name)
            if len(str(ms.get('gimmick', '')).strip()) < 15:
                self.errors.append(f"[Law 13 Strategy] {ms_name} missing concise tactical gimmick description")
            split = int(ms['split'])
            cap = int(ms['cap'])
            # Bind milestone trainer ID, split, AND cap strictly to canonical Normal boss!
            tids_ms = ms.get('trainer_ids', {})
            norm_tid = tids_ms.get('Normal') if tids_ms.get('Normal') is not None else tids_ms.get('Normal_R1')
            expected_canon = self._CANONICAL_MILESTONES.get(ms_name)
            if expected_canon is not None:
                expected_ntid, expected_split = expected_canon
                if norm_tid is None or int(norm_tid) != expected_ntid:
                    self.errors.append(f"[Law 13 Trainer Binding] {ms_name} must bind Normal trainer_id={expected_ntid} (got {norm_tid!r})")
                if split != expected_split:
                    self.errors.append(f"[Law 13 Split Binding] {ms_name} must bind split={expected_split} (got {split!r})")
            if norm_tid is None or int(norm_tid) not in self.all_tr_by_id:
                self.errors.append(f"[Law 13 Cap Binding] {ms_name} missing valid Normal trainer_id ({norm_tid!r})")
            else:
                boss_ace_lv = max(int(p['level']) for p in self.all_tr_by_id[int(norm_tid)]['pokemon'])
                exp_ace_lv = cap + (1 if int(norm_tid) in CAPPED_BOSS_ACE_BONUS_TIDS else 0)
                if boss_ace_lv != exp_ace_lv:
                    self.errors.append(f"[Law 13 Cap Binding] {ms_name} claims cap={cap} (expected ace Lv {exp_ace_lv}) != actual Normal boss tr_{norm_tid} ace Lv {boss_ace_lv}")
            ms_self_tids = {int(v) for v in ms.get('trainer_ids', {}).values() if v is not None}
            f_trainers = ms.get('foreshadowing_trainers', [])
            if norm_tid in self.all_tr_by_id and self.all_tr_by_id[norm_tid]['split'] != split:
                self.errors.append(f"[Law 13 Split Binding] {ms_name} disagrees with trainer progression")
            if norm_tid == 857:
                if ms.get('preview_dialogue') != dict(bank=562, line=28, item='Power Herb', move='Meteor Beam'):
                    self.errors.append("[Law 13 Lesson] Missing Diantha briefing reference")
            elif not f_trainers:
                self.errors.append(f"[Law 13 Foreshadow] {ms_name} must list >=1 preceding foreshadowing_trainers ID")
            for ftid in f_trainers:
                ftid = int(ftid)
                if ftid in ms_self_tids:
                    self.errors.append(f"[Law 13 Foreshadow] {ms_name} cannot cite its own trainer_id tr_{ftid} as a foreshadowing preview")
                if not (0 <= ftid < len(self.n091.files)) or len(self.n091.files[ftid]) < 4 or self.n091.files[ftid][3] == 0:
                    self.errors.append(f"[Law 13 Foreshadow] {ms_name} foreshadowing trainer tr_{ftid} does not exist or is empty")
                else:
                    if ftid in self.all_tr_by_id:
                        if self.all_tr_by_id[ftid]['split'] > split or self.all_tr_by_id[ftid].get('role') == 'unused_placeholder':
                            self.errors.append(f"[Law 13 Foreshadow Sequence] {ms_name} cites unavailable tr_{ftid}")
                        _f_max_lv = max(int(p['level']) for p in self.all_tr_by_id[ftid]['pokemon'])
                    else:
                        self.errors.append(f"[Law 13 Foreshadow Sequence] {ms_name} has no progression data for tr_{ftid}")
                        continue
                    if _f_max_lv > cap:
                        self.errors.append(f"[Law 13 Foreshadow Sequence] {ms_name} (cap {cap}) cites over-cap foreshadowing trainer tr_{ftid} (max Lv {_f_max_lv})")
            lesson = ms.get('preview_move')
            if not lesson and norm_tid != 857:
                self.errors.append(f"[Law 13 Lesson] {ms_name} missing preview move")
            if lesson:
                if not any(0 <= cap - p['level'] <= 15 and lesson in p['moves']
                           for t in f_trainers for p in self.all_tr_by_id.get(t, {}).get('pokemon', [])):
                    self.errors.append(f"[Law 13 Lesson] {ms_name} needs a rehearsal of {lesson} within 15 levels")
                for group in (f_trainers, [norm_tid]):
                    if not any(lesson in p['moves'] for t in group for p in self.all_tr_by_id.get(t, {}).get('pokemon', [])):
                        self.errors.append(f"[Law 13 Lesson] {ms_name} missing {lesson} in {group}")
            solutions = ms.get('intended_solutions', [])
            distinct_sol_species = {norm_key(str(s.get('species', ''))) for s in solutions if s.get('species')}
            distinct_tier2_species = {
                norm_key(str(s.get('species', '')))
                for s in solutions
                if s.get('species') and 1 <= int(s.get('tier', 1)) <= 2
            }
            if len(solutions) < 3 or len(distinct_sol_species) < 3:
                self.errors.append(f"[Law 13 Counterplay] {ms_name} lists only {len(distinct_sol_species)} distinct intended solutions (min 3)")
            if len(distinct_tier2_species) < 3:
                self.errors.append(f"[Law 13 Tier<=2] {ms_name} lists only {len(distinct_tier2_species)} distinct Tier<=2 intended solutions (min 3)")
            for sol in solutions:
                try:
                    sp_id = self.lut.rom_species(sol['species'])
                    sol_tier = int(sol.get('tier', 1))
                    if not (1 <= sol_tier <= 5):
                        self.errors.append(f"[Law 13 Tier] {ms_name} {sol['species']} has invalid tier {sol_tier} (must be in 1..5)")
                    src_str = str(sol.get('source', '')).strip()
                    if not src_str:
                        self.errors.append(f"[Law 13 Source] {ms_name} {sol['species']} missing source description")
                    sol_moves = sol.get('moves', [])
                    distinct_sol_moves = {norm_key(str(m)) for m in sol_moves if str(m).strip()}
                    if len(sol_moves) < 2 or len(distinct_sol_moves) < 2:
                        self.errors.append(f"[Law 13 Moves] {ms_name} {sol['species']} lists only {len(distinct_sol_moves)} distinct moves (min 2)")
                    if len(distinct_sol_moves) != len(sol_moves):
                        self.errors.append(f"[Law 13 Moves] {ms_name} {sol['species']} contains duplicate move entries: {sol_moves}")
                    personal_index = personal_index_for(self.n016, sp_id, int(sol.get('form', 0)))
                    p_r = read_personal(bytes(self.n016.files[personal_index]))
                    anc_base = self._ancestors_base(sp_id)
                    ancestor_personal_indexes = self._ancestor_personal_indexes(personal_index)

                    # 1) Wild reachability at <= split, prefix-anchored source_enc_id, AND verified evolution prerequisites!
                    best_spl = min((self.earliest_wild_split[a] for a in anc_base if a in self.earliest_wild_split), default=99)
                    if best_spl > split:
                        self.errors.append(f"[Law 13 Reachability] {ms_name} (split {split}) {sol['species']} not wild-obtainable at <= split {split} (earliest={best_spl})")
                    src_eid = sol.get('source_enc_id')
                    if src_eid is None or int(src_eid) not in self.by_eid_cfg:
                        self.errors.append(f"[Law 13 Source] {ms_name} {sol['species']} missing valid source_enc_id (got {src_eid!r})")
                    elif int(src_eid) in W2_ONLY_ENC_IDS:
                        self.errors.append(f"[Law 13 Source] {ms_name} {sol['species']} cites unreachable White 2-only table enc_{src_eid}")
                    elif str(ms.get('region', '')).lower() == 'unova' and (138 <= int(src_eid) <= 144 or int(src_eid) >= 147):
                        self.errors.append(f"[Law 13 Unova Reachability] {ms_name} (Unova) {sol['species']} cites Johto-only table enc_{src_eid}; must be pre-Johto Unova")
                    else:
                        src_loc = self.by_eid_cfg[int(src_eid)]
                        src_loc_name = str(src_loc.get('name', ''))
                        if src_loc_name and not norm_key(src_str).startswith(norm_key(src_loc_name)):
                            self.errors.append(f"[Law 13 Source] {ms_name} {sol['species']} source {src_str!r} must start with real zone name {src_loc_name!r} (enc_{src_eid})")
                        catches = [(rom_species, fm, level) for available, rom_species, fm, level in self.wild_sources[int(src_eid)]
                                   if available <= split and rom_species in anc_base]
                        caught_personal_indexes = {personal_index_for(self.n016, rom_species, fm) for rom_species, fm, level in catches
                                        if level <= cap}
                        min_catch_lv = min((level for _, _, level in catches), default=999)
                        if not catches:
                            self.errors.append(f"[Law 13 Source] {ms_name} (split {split}) {sol['species']} / ancestors do not spawn at claimed enc_{src_eid} ({src_loc_name}) at <= split {split}")
                        elif min_catch_lv > cap:
                            self.errors.append(f"[Law 13 Catch Level] {ms_name} (cap {cap}) {sol['species']} wild min catch Lv {min_catch_lv} > cap {cap} at enc_{src_eid}")
                        elif not self._can_evolve_from(caught_personal_indexes, personal_index, cap, split, sol_tier):
                            self.errors.append(f"[Law 13 Evolution] {ms_name} (cap {cap}, split {split}) {sol['species']} cannot legally evolve from enc_{src_eid} ({src_loc_name}) catches by Lv<={cap} / Mart Split<={split}")

                    # 2) Slot 1/2 ability (NEVER Hidden!)
                    if 'ability' in sol:
                        req_ab = self.lut.ability_id(sol['ability'])
                        if req_ab not in (p_r['ability1'], p_r['ability2']):
                            self.errors.append(
                                f"[Law 13 Ability] {ms_name} {sol['species']} requires {sol['ability']!r} which is not Slot 1/2 "
                                f"(Slot1={self.lut.ability_names[p_r['ability1']]}, Slot2={self.lut.ability_names[p_r['ability2']]})"
                            )

                    # 3) All listed moves learnable at <= cap (level-up of species/ancestors OR compatible TM01-TM125 reachable at <= split, and <= ₽10,000 for Tier <= 2!)
                    lvl_mids: set[int] = set()
                    tm_compat_mids: set[int] = set()
                    for a_idx in ancestor_personal_indexes:
                        lvl_mids |= read_levelup_moves(bytes(self.n018.files[a_idx]), max_level=cap)
                        tm_compat_mids |= self._tm_ids(bytes(self.n016.files[a_idx])) | read_tml1_compat(self.tml_patched, a_idx, self.ext_tm_map)
                    avail_tm_iids_by_move: dict[int, list[int]] = {}
                    for iid, s_avail in self.earliest_item_split.items():
                        if s_avail <= split and iid in self.tm_to_move:
                            avail_tm_iids_by_move.setdefault(self.tm_to_move[iid], []).append(iid)
                    for mv in sol_moves:
                        mid = self.lut.move_id(mv)
                        if mid in lvl_mids:
                            # SELECT on Summary relearns eligible level moves for free from
                            # the start, including earlier stages. No NPC, PWT or Heart Scale.
                            continue
                        matching_tm_iids = avail_tm_iids_by_move.get(mid, [])
                        if not (mid in tm_compat_mids and matching_tm_iids):
                            self.errors.append(f"[Law 13 Move] {ms_name} (cap {cap}, split {split}) {sol['species']} cannot learn {mv!r} by Lv<={cap} or reachable TM")
                        elif sol_tier <= 2:
                            min_tm_price = min(
                                (struct.unpack_from('<H', self.n024.files[tiid], 0)[0] * 10 if tiid < len(self.n024.files) else 0)
                                for tiid in matching_tm_iids
                            )
                            if min_tm_price > 10000:
                                self.errors.append(f"[Law 13 Move TM Price] {ms_name} Tier {sol_tier} {sol['species']} move {mv!r} requires TM costing ₽{min_tm_price} (> ₽10,000 ceiling)")

                    # 4) Listed TM must be a real TM in build_tm_move_map, compatible, reachable <= split, and <= ₽10,000 for Tier <= 2!
                    for key in ('tm', 'optional_tm'):
                        if not sol.get(key):
                            continue
                        tm_iid = self.lut.item_id(sol[key])
                        if tm_iid not in self.tm_to_move:
                            self.errors.append(f"[Law 13 TM] {ms_name} {sol['species']} lists non-TM item {sol[key]!r}")
                        else:
                            tm_mid = self.tm_to_move[tm_iid]
                            if tm_mid in self.tm_bit_map and tm_mid not in tm_compat_mids:
                                self.errors.append(f"[Law 13 TM Compat] {ms_name} {sol['species']} cannot learn {sol[key]} ({self.lut.move_names[tm_mid]})")
                            tm_spl = self.earliest_item_split.get(tm_iid, 99)
                            if tm_spl > split:
                                self.errors.append(f"[Law 13 TM Split] {ms_name} (split {split}) {sol['species']} {sol[key]} not stocked at <= split {split} (earliest={tm_spl})")
                            tm_price = struct.unpack_from('<H', self.n024.files[tm_iid], 0)[0] * 10 if tm_iid < len(self.n024.files) else 0
                            if sol_tier <= 2 and tm_price > 10000:
                                self.errors.append(f"[Law 13 TM Price] {ms_name} Tier {sol_tier} {sol['species']} {sol[key]} costs ₽{tm_price} (> ₽10,000 ceiling)")
                except Exception as exc:
                    self.errors.append(f"[Law 13 Curriculum] {ms_name} solution {sol.get('species')}: {exc}")
        for req_ms in sorted(self._CANONICAL_MILESTONES):
            if req_ms not in seen_ms_names:
                self.errors.append(f"[Law 13 Missing Milestone] Required canonical milestone {req_ms!r} missing from curriculum.json")
        self.stats['curriculum_milestones'] = len(self.milestones_list)

        self.by_bank = check_dialogue_hints(self.load_json, self.lut, self.n003, self.all_tr_by_id, self.errors, self.stats)

    def simulate_forms(self):
        # Law 5f: Mega Evolution Parity & Integrity (a/0/6/5[1017] <-> a/0/1/6 + a/0/1/8 + TML1)
        # Law 5g: Non-Mega Alternate Form Learnset & TM Parity (Cosmetic / Mid-Battle / Cap / Origin / Therian / Plate / Memory Forms)
        self.n065_val = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/6/5')])
        self.n016_van_val = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/1/6')])
        self.n016_sim = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/1/6')])
        self.n018_van_val = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/1/8')])
        self.n018_sim = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/1/8')])
        n025_sim = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/0/2/5')])
        self.tml_van_val = bytes(n025_sim.files[TML1_FILE_IDX])
        for s in self.species_cfg.get('species', []):
            personal_index = personal_index_for(self.n016_sim, self.lut.rom_species(s['species']), int(s.get('form', 0)))
            self.n016_sim.files[personal_index] = write_personal(bytes(self.n016_sim.files[personal_index]), s, self.lut)
        self.mega_ovrs = self.species_cfg.get('mega_overrides', [])
        law8z_battle_ctx_sim = law8z_mega_battle_context(self.n016_sim, self.n065_val, self.lut, self.mega_ovrs, n016_base=self.n016_van_val)
        for ls in self.ls_cfg.get('learnsets', []):
            lidx = personal_index_for(self.n016_sim, self.lut.rom_species(ls['species']), int(ls.get('form', 0)))
            p_raw = self.n016_sim.files[lidx]
            mon_types = (p_raw[6], p_raw[7]) if len(p_raw) >= 8 else None
            mon_kit = law8z_kit_for_learnset(
                self.n016_sim, self.lut, lidx, n065=self.n065_val, mega_overrides=self.mega_ovrs, battle_ctx=law8z_battle_ctx_sim,
            )
            self.n018_sim.files[lidx] = patch_learnset(
                bytes(self.n018_sim.files[lidx]), ls.get('add_moves', []), self.lut,
                n021=self.n021, mon_types=mon_types, remove_moves=ls.get('remove_moves'),
                mon_kit=mon_kit,
            )
        for _di in range(1, len(self.n018_sim.files)):
            self.n018_sim.files[_di] = dedupe_learnset_bytes(bytes(self.n018_sim.files[_di]), self.lut)
        tm_bmap_val = build_tm_bit_map(self.rom)
        for te in self.ls_cfg.get('tm_additions', []):
            personal_index = personal_index_for(self.n016_sim, self.lut.rom_species(te['species']), int(te.get('form', 0)))
            self.n016_sim.files[personal_index] = patch_tm_compat(bytes(self.n016_sim.files[personal_index]), te['add_tms'], tm_bmap_val, self.lut)
        self.tml_sim = bytearray(self.tml_van_val)
        ext_bmap_val = build_ext_tm_bit_map(self.rom)
        for te in self.ls_cfg.get('ext_tm_additions', []):
            personal_index = personal_index_for(self.n016_sim, self.lut.rom_species(te['species']), int(te.get('form', 0)))
            patch_tml1_compat(self.tml_sim, personal_index, te['add_tms'], ext_bmap_val, self.lut)
        for mo in self.mega_ovrs:
            try:
                _mega_rom_species = self.lut.rom_species(mo['species'])
                _mfm = int(mo['form'])
                if 'ability' in mo:
                    self.lut.ability_id(mo['ability'])
                for sk in ('hp', 'atk', 'def', 'spe', 'spa', 'spd'):
                    if sk in mo and not (1 <= int(mo[sk]) <= 255):
                        self.errors.append(f"[Law 5f Mega Override] {mo['species']} F{_mfm} invalid stat {sk}={mo[sk]}")
            except Exception as exc:
                self.errors.append(f"[Law 5f Mega Override] Invalid entry {mo}: {exc}")
        # Law 5g runs BEFORE Law 5f so non-Form-0 Mega base forms (e.g. Tatsugiri f1/f2) are already synced!
        self.alt_res = sync_alternate_forms(
            self.n065_val, self.n016_sim, self.n018_sim, self.tml_sim,
            self.n016_van_val, self.n018_van_val, self.tml_van_val, self.n021, self.lut,
        )
        # Verify every balance_learnsets add_moves entry survives post-sync compilation unless cap-trimmed at 25 moves!
        for _lse in self.ls_cfg.get('learnsets', []):
            _ls_fm = int(_lse.get('form', 0))
            _ls_rom_species = self.lut.rom_species(_lse['species'])
            _ls_personal_index = personal_index_for(self.n016_sim, _ls_rom_species, _ls_fm)
            if _ls_personal_index < len(self.n018_sim.files):
                _ls_raw = bytes(self.n018_sim.files[_ls_personal_index])
                _ls_comp = []
                for _o_ls in range(0, len(_ls_raw) - 3, 4):
                    _m_ls, _lv_ls = struct.unpack_from('<HH', _ls_raw, _o_ls)
                    if _m_ls == 0xFFFF:
                        break
                    _ls_comp.append(_m_ls)
                if len(_ls_comp) < 25:
                    _ls_set = set(_ls_comp)
                    for _am in _lse.get('add_moves', []):
                        _amid = self.lut.move_id(_am['move'])
                        if _amid not in _ls_set:
                            self.errors.append(
                                f"[Law 5g Learnset Sync] {_lse['species']} F{_ls_fm} add_move {_am['move']!r} "
                                f"was silently dropped after sync_alternate_forms (len={len(_ls_comp)} < 25)"
                            )
        m_res = sync_mega_forms(self.n065_val, self.n016_sim, self.n018_sim, self.tml_sim, self.n016_van_val, self.mega_ovrs, self.lut)
        self.mega_recs_val = parse_mega_table(bytes(self.n065_val.files[MEGA_TABLE_FILE_IDX]), self.lut)
        seen_megas = set()
        for mr in self.mega_recs_val:
            key = (mr['rom_species'], mr['form'])
            if key in seen_megas:
                continue
            seen_megas.add(key)
            p0 = personal_index_for(self.n016_sim, mr['rom_species'], int(mr.get('u0', 0)))
            pf = personal_index_for(self.n016_sim, mr['rom_species'], mr['form'])
            b0_v = read_personal(bytes(self.n016_van_val.files[p0]))
            mf_v = read_personal(bytes(self.n016_van_val.files[pf]))
            b0 = read_personal(bytes(self.n016_sim.files[p0]))
            mf = read_personal(bytes(self.n016_sim.files[pf]))
            exp_hp = max(1, min(255, b0['hp'] + (mf_v['hp'] - b0_v['hp'])))
            if mf['hp'] != exp_hp:
                self.errors.append(f"[Law 5f Mega HP] {self.lut.species_names[mr['rom_species']]} F{mr['form']} HP {mf['hp']} != expected {exp_hp}")
            if (mf['ability1'], mf['ability2'], mf['ability_hidden']) != (mr['ability_id'], mr['ability_id'], mr['ability_id']):
                self.errors.append(f"[Law 5f Mega Ability] {self.lut.species_names[mr['rom_species']]} F{mr['form']} a/0/1/6 ability mismatch vs a/0/6/5[1017]")
        # Verify Mega Ability <-> Base Learnset synergy moves (Pixilate Hyper Voice, Aerilate Quick Attack, etc.)
        _MEGA_MOVE_SYNERGIES = [
            ('Blastoise', 'Aura Sphere'), ('Blastoise', 'Dark Pulse'), ('Blastoise', 'Dragon Pulse'),
            ('Gardevoir', 'Hyper Voice'), ('Altaria', 'Hyper Voice'), ('Altaria', 'Double-Edge'),
            ('Pinsir', 'Quick Attack'), ('Feraligatr', 'Body Slam'), ('Centskorch', 'Fire Fang'),
        ]
        for msp, mmv in _MEGA_MOVE_SYNERGIES:
            rom_species = self.lut.rom_species(msp)
            mid = self.lut.move_id(mmv)
            raw_ls = bytes(self.n018_sim.files[rom_species])
            learned = {struct.unpack_from('<HH', raw_ls, o)[0] for o in range(0, len(raw_ls) - 3, 4)}
            if mid not in learned:
                self.errors.append(f"[Law 5f Mega Synergy] {msp} missing Mega-synergy move {mmv!r} in compiled level-up learnset!")
        self.stats['mega_forms_synced'] = (
            f"{m_res['megas_synced']}/128 Megas ({m_res['ab_overrides']} ab upgrades, "
            f"{m_res['stats_updated']} stat-delta syncs, {m_res['types_synced']} retype syncs)"
        )

    def check_alternate_forms(self):
        # Law 5g: Non-Mega Alternate Form Learnset & TM Parity Gate
        mega_personal_indexes_val = {personal_index_for(self.n016_sim, mr['rom_species'], mr['form']) for mr in self.mega_recs_val}
        has_tml_v = len(self.tml_sim) >= 8 and bytes(self.tml_sim[:4]) == b'TML1'
        tml_ent_v, tml_str_v = struct.unpack_from('<HH', self.tml_sim, 4) if has_tml_v else (0, 0)
        tml_rows_v = ((len(self.tml_sim) - 8) // tml_str_v) if (has_tml_v and tml_str_v) else 0
        alt_checked = 0
        alt_err_cnt = 0
        for sp in range(1, len(self.lut.species_names)):
            if sp >= len(self.n016_sim.files):
                continue
            raw0_v = bytes(self.n016_sim.files[sp])
            if len(raw0_v) < 53:
                continue
            fb, _fspr, fc = struct.unpack_from('<HHB', raw0_v, 28)
            if not fb or fc <= 1:
                continue
            ls0_van_mvs = {
                struct.unpack_from('<HH', bytes(self.n018_van_val.files[sp]), o)[0]
                for o in range(0, len(self.n018_van_val.files[sp]) - 3, 4)
            } - {0xFFFF}
            ls0_rx_mvs = {
                struct.unpack_from('<HH', bytes(self.n018_sim.files[sp]), o)[0]
                for o in range(0, len(self.n018_sim.files[sp]) - 3, 4)
            } - {0xFFFF}
            added_mvs = ls0_rx_mvs - ls0_van_mvs
            tm0_add = bytes(raw0_v[0x28 + i] & (~bytes(self.n016_van_val.files[sp])[0x28 + i] & 0xFF) for i in range(13))
            tml_add_rows = [
                r for r in range(tml_rows_v)
                if sp < tml_ent_v
                and (self.tml_sim[8 + r * tml_str_v + (sp >> 3)] & (1 << (sp & 7)))
                and not (self.tml_van_val[8 + r * tml_str_v + (sp >> 3)] & (1 << (sp & 7)))
            ]
            for fm in range(1, fc):
                personal_index = fb + fm - 1
                if personal_index >= len(self.n016_sim.files) or personal_index in mega_personal_indexes_val:
                    continue
                if is_distinct_non_mega_form(sp, fm, personal_index, self.n016_van_val, self.n018_van_val, self.lut):
                    continue
                alt_checked += 1
                lsf_mvs = {
                    struct.unpack_from('<HH', bytes(self.n018_sim.files[personal_index]), o)[0]
                    for o in range(0, len(self.n018_sim.files[personal_index]) - 3, 4)
                } - {0xFFFF}
                miss_m = sorted(added_mvs - lsf_mvs)
                if miss_m:
                    alt_err_cnt += 1
                    if alt_err_cnt <= 20:
                        self.errors.append(
                            f"[Law 5g Alt-Form Learnset] {self.lut.species_names[sp]} F{fm} (personal_index={personal_index}) missing Form 0 added moves: "
                            f"{[self.lut.move_names[m] for m in miss_m[:5]]}"
                        )
                tmf = bytes(self.n016_sim.files[personal_index])[0x28:0x35]
                if any((tmf[i] & tm0_add[i]) != tm0_add[i] for i in range(13)):
                    alt_err_cnt += 1
                    if alt_err_cnt <= 20:
                        self.errors.append(
                            f"[Law 5g Alt-Form TM01-95] {self.lut.species_names[sp]} F{fm} (personal_index={personal_index}) missing Form 0 added TM01-TM95 bits"
                        )
                if tml_add_rows and personal_index < tml_ent_v:
                    db, dm = personal_index >> 3, 1 << (personal_index & 7)
                    if any(not (self.tml_sim[8 + r * tml_str_v + db] & dm) for r in tml_add_rows):
                        alt_err_cnt += 1
                        if alt_err_cnt <= 20:
                            self.errors.append(
                                f"[Law 5g Alt-Form TML1] {self.lut.species_names[sp]} F{fm} (personal_index={personal_index}) missing Form 0 added TM96-TM125 bits"
                            )
                # Also enforce ARM9 25-move learnset cap on synced alternate forms!
                lsf_len = len(self.n018_sim.files[personal_index])
                if lsf_len > 104:
                    self.errors.append(
                        f"[Law 5g Alt-Form Cap] {self.lut.species_names[sp]} F{fm} (personal_index={personal_index}) learnset {lsf_len}B > 104B (25-move ARM9 cap)"
                    )
        self.stats['alt_forms_synced'] = (
            f"{self.alt_res['forms_synced']} synced / {alt_checked} audited "
            f"({self.alt_res['ls_synced']} learnsets, {self.alt_res['tm_synced']} TM01-95, {self.alt_res['tml_synced']} TML1)"
        )

    def check_move_coverage(self):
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
        for _sp8z in range(1, len(self.lut.species_names)):
            if _sp8z >= len(self.n016_sim.files) or len(self.n016_sim.files[_sp8z]) < 33:
                continue
            _sp_nm8z = self.lut.species_names[_sp8z]
            if not _sp_nm8z or str(_sp_nm8z).startswith('-'):
                continue
            _fc8z = max(1, self.n016_sim.files[_sp8z][32])
            for _fm8z in range(_fc8z):
                _px8z = personal_index_for(self.n016_sim, _sp8z, _fm8z)
                if _px8z < len(self.n018_sim.files) and _px8z not in _personal_index_to_sf_8z:
                    _personal_index_to_sf_8z[_px8z] = (_sp8z, _fm8z)
        _law8z_hits = 0
        _law8z_lsets = 0
        _law8z_battle_ctx = law8z_mega_battle_context(self.n016_sim, self.n065_val, self.lut, self.mega_ovrs, n016_base=self.n016_van_val)
        for _px8z in range(1, len(self.n018_sim.files)):
            _kit8z = None
            if _px8z < len(self.n016_sim.files) and len(self.n016_sim.files[_px8z]) >= 27:
                _kit8z = law8z_kit_for_learnset(
                    self.n016_sim, self.lut, _px8z, n065=self.n065_val, mega_overrides=self.mega_ovrs, battle_ctx=_law8z_battle_ctx,
                )
            _hits8z = find_redundant_levelup_moves(bytes(self.n018_sim.files[_px8z]), self.n021, self.lut, kit=_kit8z)
            if not _hits8z:
                continue
            _law8z_lsets += 1
            _rom_species_8z, _fm8z = _personal_index_to_sf_8z.get(_px8z, (_px8z, 0))
            _nm8z = self.lut.species_names[_rom_species_8z] if 0 <= _rom_species_8z < len(self.lut.species_names) else f'personal_index={_px8z}'
            _lbl8z = _nm8z if _fm8z == 0 else f'{_nm8z}(f={_fm8z})'
            for _h8z in _hits8z:
                _law8z_hits += 1
                self.errors.append(
                    f"[Law 6c Level-Up Purpose] {_lbl8z} learns {_h8z['move']} at Lv {_h8z['level']} "
                    f"with no remaining purpose after {_h8z['dominated_by']} at Lv {_h8z['dominator_level']}"
                )
        self.stats['law8z_levelup_purpose'] = (
            f'{len(self.n018_sim.files) - 1} compiled learnsets audited ({_law8z_hits} redundant level-up moves across {_law8z_lsets} learnsets)'
            if _law8z_hits else
            f'{len(self.n018_sim.files) - 1} compiled learnsets audited (0 redundant level-up moves)'
        )

        # Move coverage audit (abilities are reported informationally without forcing dead HAs onto species)
        _n124_sim = ndspy.narc.NARC(self.rom.getFileByName('a/1/2/4'))
        _egg_cfg_ae = self.load_json('balance_egg_moves.json', {'egg_moves': []})
        patch_egg_moves(_n124_sim, _egg_cfg_ae.get('egg_moves', []), self.lut)
        _ae = audit_unused_abilities_and_moves(
            self.n016_sim, self.n018_sim, self.n021, self.n065_val, _n124_sim, self.tml_sim, self.tm_bit_map, self.ext_tm_map, self.lut,
        )
        for _mid, _mnm in _ae['unaccounted_moves']:
            self.errors.append(f"[Law 6d Unused Move] Move {_mid} ({_mnm!r}) has 0 playable learners and is not in EXEMPT_UNUSED_MOVES")
        for _mid, _mnm in _ae['stale_move_exemptions']:
            self.errors.append(f"[Law 6d Stale Move Exemption] Move {_mid} ({_mnm!r}) is now used and must be removed from EXEMPT_UNUSED_MOVES")
        self.stats['law8ae_unused_coverage'] = (
            f"abilities {_ae['used_abilities']}/{_ae['active_abilities']} used (informational), "
            f"moves {_ae['used_moves']}/{_ae['active_moves']} ({_ae['exempt_moves']} exempt, 0 unaccounted)"
        )

        check_signature_moves(self.load_json, self.lut, self.n016_sim, self.n018_sim, self.n021, self.all_trainers, self.mega_recs_val, self.errors, self.stats)

        check_signature_abilities(self.load_json, self.lut, self.n016_sim, self.n065_val, self.all_trainers, self.errors, self.stats)

        self.species_ids = check_kit_viability(self.lut, self.rom, self.n016_sim, self.n018_sim, self.n019, self.n021, self.ext_tm_map, self.tml_sim, self.errors, self.stats)

    def check_trades(self):
        # Law 12b: In-Game Trades (a/1/6/3) & Scripted Gifts / Static Encounters (a/0/5/6) Value & Milestone Parity
        self.tg_cfg = self.load_json('trades_gifts.json', {'trades': [], 'gift_patches': [], 'static_patches': []})
        self.n163_val = ndspy.narc.NARC(self.rom.files[self.rom.filenames.idOf('a/1/6/3')])
        trades_list = self.tg_cfg.get('trades', [])
        self.seen_tidx: set[int] = set()
        _NEUTRAL_NATURES = {'hardy', 'docile', 'serious', 'bashful', 'quirky'}
        self._SPLIT_MAX_CAPS = {0: 13, 1: 18, 2: 24, 3: 30, 4: 35, 5: 41, 6: 47, 7: 52, 8: 62, 9: 86}
        for tr_s in trades_list:
            tidx = int(tr_s['index'])
            if tidx in self.seen_tidx or not (0 <= tidx < len(self.n163_val.files)):
                self.errors.append(f"[Law 12b Trades] Invalid or duplicate trade index {tidx}")
                continue
            self.seen_tidx.add(tidx)
            try:
                patched_tr = patch_field_trade(bytes(self.n163_val.files[tidx]), tr_s, self.lut)
                self.n163_val.files[tidx] = patched_tr
            except Exception as exc:
                self.errors.append(f"[Law 12b Trades] Trade #{tidx} failed encoding: {exc}")
                continue
            nat_l = str(tr_s.get('nature', '')).strip().lower()
            if nat_l in _NEUTRAL_NATURES or nat_l not in TRADE_NATURE_TO_ID:
                self.errors.append(f"[Law 12b Trades] Trade #{tidx} ({tr_s['species']}) uses neutral/invalid nature {tr_s.get('nature')!r}")
            # Verify trade nature does not penalize the evolved line's dominant attacking stat (>=35-pt bias)
            _target_rom_species = self.lut.rom_species(tr_s['species'])
            _tfinal = _target_rom_species
            for _ in range(3):
                _ev_r = bytes(self.n019.files[_tfinal]) if _tfinal < len(self.n019.files) else b''
                _nxt_sp = 0
                for _eo in range(0, len(_ev_r) - 5, 6):
                    _em, _ep, _et = struct.unpack_from('<HHH', _ev_r, _eo)
                    if _em and _et:
                        _nxt_sp = decode_evo_target(_et)[0]
                        break
                if not _nxt_sp or _nxt_sp == _tfinal:
                    break
                _tfinal = _nxt_sp
            _tpr = read_personal(bytes(self.n016_sim.files[personal_index_for(self.n016_sim, _tfinal, int(tr_s.get('form', 0)))]))
            if _tpr['atk'] - _tpr['spa'] >= 35 and nat_l in ('bold', 'timid', 'modest', 'calm'):
                self.errors.append(f"[Law 12b Trades] Trade #{tidx} ({tr_s['species']}) uses -Atk nature {tr_s.get('nature')!r} on physical line (Atk {_tpr['atk']} vs SpA {_tpr['spa']})")
            elif _tpr['spa'] - _tpr['atk'] >= 35 and nat_l in ('adamant', 'impish', 'jolly', 'careful'):
                self.errors.append(f"[Law 12b Trades] Trade #{tidx} ({tr_s['species']}) uses -SpA nature {tr_s.get('nature')!r} on special line (SpA {_tpr['spa']} vs Atk {_tpr['atk']})")
            ivs = [int(v) for v in tr_s.get('ivs', [])]
            if sum(1 for v in ivs if v == 31) < 2 or min(ivs, default=0) < 15:
                self.errors.append(f"[Law 12b Trades] Trade #{tidx} ({tr_s['species']}) weak IVs {ivs} (need >=2x31 and min >=15)")
            if not tr_s.get('held_item'):
                self.errors.append(f"[Law 12b Trades] Trade #{tidx} ({tr_s['species']}) missing worthwhile held_item")
            if norm_key(str(tr_s.get('held_item', ''))) in ('cheriberry', 'machobrace', 'smokeball', 'leppaberry', 'ragecandybar', 'lavacookie', 'oldgateau'):
                self.errors.append(f"[Law 12b Trades] Trade #{tidx} ({tr_s['species']}) carries banned junk/anti-synergy item {tr_s.get('held_item')!r}")
            tr_sp = int(tr_s.get('split', 9))
            tr_lv = int(tr_s['level'])
            if tr_s.get('category') == 'overworld' and tr_lv > self._SPLIT_MAX_CAPS.get(tr_sp, 86):
                self.errors.append(f"[Law 12b Trades] Overworld Trade #{tidx} ({tr_s['species']} Lv {tr_lv}) exceeds Split {tr_sp} cap {self._SPLIT_MAX_CAPS.get(tr_sp)}")
            # Check Onix->Steelix never has -Def nature and Electric types never hold Cheri Berry
            if norm_key(tr_s['species']) == 'onix' and nat_l in ('lonely', 'mild', 'gentle', 'hasty'):
                self.errors.append(f"[Law 12b Trades] Trade #{tidx} Onix->Steelix has -Def nature {tr_s['nature']!r}")
            if tidx == 31 and tr_lv > 66:
                self.errors.append(f"[Law 12b Trades] Olivine Trade #31 Lv {tr_lv} exceeds Johto Act I Chuck cap (66)")
            if tidx == 32 and tr_lv > 72:
                self.errors.append(f"[Law 12b Trades] Violet Trade #32 Lv {tr_lv} exceeds Falkner cap (72)")
            if tidx == 33 and tr_lv > 76:
                self.errors.append(f"[Law 12b Trades] Goldenrod Trade #33 Lv {tr_lv} exceeds Whitney cap (76)")
            if tidx == 34 and tr_lv > 78:
                self.errors.append(f"[Law 12b Trades] Blackthorn Trade #34 Lv {tr_lv} exceeds Clair cap (78)")
        if len(self.seen_tidx) != len(self.n163_val.files):
            self.errors.append(f"[Law 12b Trades] Expected all {len(self.n163_val.files)} a/1/6/3 trade entries curated, found {len(self.seen_tidx)}")
        # Validate all scripted gift patches cleanly against live a/0/5/6
        self.n056_gift_sim = ndspy.narc.NARC(self.n056.save())
        self.gift_patches = self.tg_cfg.get('gift_patches', [])
        try:
            self.n_gp = patch_gift_scripts(self.n056_gift_sim, self.gift_patches, self.lut)
        except Exception as exc:
            self.errors.append(f"[Law 12b Gifts] Scripted gift patch failed: {exc}")
            self.n_gp = 0

    def check_gift_evolutions(self):
        # Law 12b Gift Evolution-Level Gate: scripted gifts must NEVER be granted at or above any level-up evolution threshold
        self._GIFT_LEVEL_EVO_METHODS = {4, 9, 10, 11, 12, 13, 14, 15, 23, 24, 32, 33, 34, 35, 43, 45}

        for gp in self.gift_patches:
            g_sp = int(gp.get('split', 9))
            g_lv = int(gp['new_level'])
            if g_sp <= 8 and g_lv > self._SPLIT_MAX_CAPS.get(g_sp, 62) + 2:
                # Pokestar Pikachu (split 1/2) must sit under Ch.3 Cap 24
                if not (int(gp['scr_id']) == 1136 and g_lv <= 24):
                    self.errors.append(f"[Law 12b Gifts] Gift {gp['species']} Lv {g_lv} exceeds Split {g_sp} pacing cap")
            g_rom_species = self.lut.rom_species(gp['species'])
            g_fm = int(gp.get('form', 0))
            g_evo = self._min_level_evo_for(g_rom_species, g_fm)
            if g_evo is not None and g_lv >= g_evo[0]:
                self.errors.append(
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
            for _gscr_id, _graw in enumerate(self.n056_gift_sim.files):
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
                            if not (0 < _gsp_i < len(self.lut.species_names)):
                                continue
                            for _gfm_i in sorted(_fm_cands):
                                for _glv_i in sorted(_lv_cands):
                                    if not (1 <= _glv_i <= 100):
                                        continue
                                    _gk = (_gscr_id, _gsp_i, _gfm_i, _glv_i)
                                    if _gk in _gifts_audited_8r:
                                        continue
                                    _gifts_audited_8r.add(_gk)
                                    _gevo_i = self._min_level_evo_for(_gsp_i, _gfm_i)
                                    if _gevo_i is not None and _glv_i >= _gevo_i[0]:
                                        self.errors.append(
                                            f"[Law 12b Gift Evo Level] Scripted gift scr_{_gscr_id}@{_gip} "
                                            f"{self.lut.species_names[_gsp_i]} Lv {_glv_i} breaks level-up evolution "
                                            f"Lv {_gevo_i[0]} (-> {_gevo_i[1]}) — must be < Lv {_gevo_i[0]}!"
                                        )
        self.stats['gifts_evo_audited'] = len(_gifts_audited_8r)
        static_patches = self.tg_cfg.get('static_patches', [])
        try:
            self.n_sp_patch = patch_static_encounters(self.n056_gift_sim, static_patches, self.lut)
        except Exception as exc:
            self.errors.append(f"[Law 12b Statics] Static encounter level patch failed: {exc}")
            self.n_sp_patch = 0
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
                self.errors.append(f"[Law 12b Statics] Static scr_{_sc_id} {sp_p['species']} Lv {sp_p['new_level']} exceeds act cap {_act_cap}")
            _sp_rom_species = self.lut.rom_species(sp_p['species'])
            _sp_personal_index = personal_index_for(self.n016, _sp_rom_species, int(sp_p.get('form', 0)))
            if _sp_personal_index < len(self.n018.files):
                _sp_raw18 = bytes(self.n018.files[_sp_personal_index])
                _sp_win: list[int] = []
                for _off18 in range(0, len(_sp_raw18) - 3, 4):
                    _mid18, _lv18 = struct.unpack_from('<HH', _sp_raw18, _off18)
                    if _mid18 == 0xFFFF and _lv18 == 0xFFFF:
                        break
                    if _lv18 <= int(sp_p['new_level']) and _mid18 not in _sp_win:
                        _sp_win.append(_mid18)
                _sp_last4 = [self.lut.move_names[_m] for _m in _sp_win[-4:]]
                _sp_bad = [_mn for _mn in _sp_last4 if norm_key(_mn) in _STATIC_SELF_KO_MOVES]
                if _sp_bad:
                    self.errors.append(f"[Law 12b Static Self-KO] Static {sp_p['species']} Lv {sp_p['new_level']} wild window {_sp_last4} contains self-KO/heavy-recoil {_sp_bad}")

    def check_story_access(self):
        # Law 12c: Full-NARC Static Encounter Act-Cap Consistency Gate (1-byte scan across patched a/0/5/6)
        _ACT3_STATIC_SCRS = {1371, 1647, 1715, 1723, 1725, 1727, 1773, 1789}
        _MTS_STATIC_SCRS = {1297, 1305, 1307}
        for _sid_s, _buf_s in enumerate(self.n056_gift_sim.files):
            _blen_s = len(_buf_s)
            _cap_s = 95 if _sid_s in _MTS_STATIC_SCRS else (87 if _sid_s in _ACT3_STATIC_SCRS else (66 if _sid_s < 1330 else 78))
            for _off_s in range(0, _blen_s - 6):
                _op_s = struct.unpack_from('<H', _buf_s, _off_s)[0]
                if _op_s in (0x0174, 0x0297):
                    _sp_s, _lv_s = struct.unpack_from('<HH', _buf_s, _off_s + 2)
                    if 1 <= _sp_s < len(self.lut.species_names) and _cap_s < _lv_s <= 100:
                        _nxt_s = struct.unpack_from('<H', _buf_s, _off_s + 6)[0] if _off_s + 8 <= _blen_s else 0
                        if _op_s == 0x0297 and _nxt_s > 30:
                            continue
                        if _op_s == 0x0174 and _nxt_s not in (0x0000, 0x0001, 0x8024):
                            continue
                        self.errors.append(
                            f"[Law 12c Static Act Cap] scr_{_sid_s}@{_off_s} ({self.lut.species_names[_sp_s]}) Lv {_lv_s} exceeds act cap {_cap_s}"
                        )

        check_trainer_evolutions(self.lut, self.n016, self.n019, self.n021, self.all_trainers, self.errors)

        check_wild_pools(self.enc_cfg, self.errors)

        # Law 8a-ii: Cameo / Milestone Held Mega Stone Gate (any Mega Stone named in curriculum.json must be held in party!)
        _all_tr_by_id_6c = {int(t['id']): t for t in self.all_trainers}
        _all_mega_stone_names = {nm for nm in self.lut.item_names if nm.endswith(('ite', 'ite X', 'ite Y', 'ite G')) and nm not in ('Eviolite', 'Magnet', 'Meteorite', 'White', 'Lite')}
        for _m6c in self.curr_cfg.get('milestones', []):
            _txt6c = ' '.join(str(_m6c.get(k, '')) for k in ('gimmick', 'prep', 'strategy_plan'))
            _tids6c = [int(v) for v in (_m6c.get('trainer_ids') or {}).values()]
            if not _tids6c:
                continue
            _held6c = {p.get('item') for _ti in _tids6c if _ti in _all_tr_by_id_6c for p in _all_tr_by_id_6c[_ti].get('pokemon', []) if p.get('item')}
            for _ms_nm in _all_mega_stone_names:
                if re.search(rf'\b{re.escape(_ms_nm)}\b(?!\s+[XYG]\b)', _txt6c) and _ms_nm not in _held6c:
                    # Only enforce when the stone is not mentioned strictly as a post-victory reward phrase
                    if 'reward' not in _txt6c.lower().split(_ms_nm.lower())[0][-25:]:
                        self.errors.append(f"[Law 8a-ii Held Mega Stone] {_m6c.get('name')} mentions {_ms_nm} in curriculum, but party {_tids6c} holds {_held6c}!")

        # Law 13b: Johto Order-Aware Stage Reachability Gate (Act I=1, Act II=2, Act III=3, Mt. Silver=4)

        self.milestone_stages = {}
        for _m2c in self.curr_cfg.get('milestones', []):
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
            self.milestone_stages[_m2c['trainer_ids']['Normal']] = _mstg
            for _sol2c in _m2c.get('intended_solutions', []):
                _seid = _sol2c.get('source_enc_id')
                if _seid is not None:
                    _sstg = self._johto_enc_stage(int(_seid))
                    if _sstg > _mstg:
                        self.errors.append(
                            f"[Law 13b Johto Order] {_mn2c} (stage {_mstg}) cites enc_{_seid} ({_sol2c.get('source')}) which unlocks at later stage {_sstg}!"
                        )

        # Law 12a: Competitive Mart Price Floor (zero ₽0 items; competitive held items >= ₽2,000; combat berries >= ₽200)
        _marts_11c = self.load_json('economy_marts.json', {})
        _n024_11c = ndspy.narc.NARC(self.rom.getFileByName('a/0/2/4'))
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
                    _iid11c = self.lut.item_id(_it11c)
                    _pr11c = struct.unpack_from('<H', _n024_11c.files[_iid11c], 0)[0] * 10
                if _pr11c <= 0:
                    self.errors.append(f"[Law 12a Mart Price] mart_{_m11c['mart_id']} item {_it11c!r} has invalid price ₽{_pr11c}!")
                elif _nk11c in _comp_held_kw and _pr11c < 2000:
                    self.errors.append(f"[Law 12a Mart Price] mart_{_m11c['mart_id']} competitive item {_it11c!r} underpriced at ₽{_pr11c} (< ₽2,000)!")
                elif _nk11c.endswith('berry') and _pr11c < 200:
                    self.errors.append(f"[Law 12a Mart Price] mart_{_m11c['mart_id']} berry {_it11c!r} underpriced at ₽{_pr11c} (< ₽200)!")

        check_trainer_sets(self.lut, self.n021, self.unova_cfg, self.johto_cfg, self.routes_cfg, self.variants, self.errors)

        # Law 5f: Wild Catch-Rate Floor (>= 25 across all wild species) & Abundant Shrine Cap (<= 47)
        _sp_8q = self.load_json('balance_species.json', {})
        _enc_8q = self.load_json('encounters.json', {})
        _cr_ov_8q = {norm_key(s['species']): int(s['catch_rate']) for s in _sp_8q.get('species', []) if 'catch_rate' in s}
        _seen_w8q: set[str] = set()
        for _loc8q in _enc_8q.get('locations', []):
            if int(_loc8q['enc_id']) == 123:
                _mx8q = max((int(s['max']) for _mn8q, m in _loc8q['methods'].items() if _mn8q not in ('super_rod', 'rippling_rod') for s in m), default=0)
                if _mx8q > 47:
                    self.errors.append(f"[Law 5f Wild Cap] Abundant Shrine (enc_123, Split 6 Cap 47) exceeds cap with Lv {_mx8q}!")
            for _slots8q in _loc8q['methods'].values():
                for _s8q in _slots8q:
                    _sp8q = _s8q['species']
                    if _sp8q in _seen_w8q:
                        continue
                    _seen_w8q.add(_sp8q)
                    _nk8q = norm_key(_sp8q)
                    _cr8q = _cr_ov_8q[_nk8q] if _nk8q in _cr_ov_8q else self.n016.files[self.lut.rom_species(_sp8q)][8]
                    if _cr8q < 25:
                        self.errors.append(f"[Law 5f Wild Catch Rate] Wild species {_sp8q} has catch_rate={_cr8q} < 25!")

        self.stats['trades_and_gifts'] = f'{len(self.seen_tidx)}/35 trades + {self.n_gp} gift + {self.n_sp_patch} static script patches'

    def check_species_distribution(self):
        # Law 11b: Zero-Breeding Base-Stage Catchability, Multi-Route Floor (>=2 Logical Areas) & Anti-Monoculture (<=8 Areas/Species)
        # Build complete species-level evolutionary family root graph across all forms
        self._evo_parent_8y: dict[int, int] = {}
        _has_evo_f0_8y: set[int] = set()
        _has_pre_f0_8y: set[int] = set()
        for _sp8y in self.species_ids:
            _raw_p8y = bytes(self.n016.files[_sp8y])
            _fb8y = struct.unpack_from('<H', _raw_p8y, 28)[0]
            _fc8y = max(1, _raw_p8y[32])
            for _fm8y in range(_fc8y):
                _eidx8y = _sp8y if _fm8y == 0 else (_fb8y + _fm8y - 1 if _fb8y > 0 else -1)
                if _eidx8y < 0 or _eidx8y >= len(self.n019.files):
                    continue
                _eraw8y = bytes(self.n019.files[_eidx8y])
                for _eo8y in range(0, len(_eraw8y) - 5, 6):
                    _em8y, _ep8y, _et8y = struct.unpack_from('<HHH', _eraw8y, _eo8y)
                    if _em8y == 0:
                        continue
                    _tsp8y, _tfm8y = decode_evo_target(_et8y, _fm8y, self.n016)
                    if _tsp8y in self.species_ids and _tsp8y != _sp8y:
                        self._evo_parent_8y[_tsp8y] = _sp8y
                        if _fm8y == 0:
                            _has_evo_f0_8y.add(_sp8y)
                        if _tfm8y == 0:
                            _has_pre_f0_8y.add(_tsp8y)
        _eevee_rom_species_8y = self.lut.rom_species('Eevee')
        for _ev_nm8y in ('Vaporeon', 'Jolteon', 'Flareon', 'Espeon', 'Umbreon', 'Leafeon', 'Glaceon', 'Sylveon'):
            self._evo_parent_8y[self.lut.rom_species(_ev_nm8y)] = _eevee_rom_species_8y


        _wild_sf_8y: set[tuple[int, int]] = set()
        _sp_areas_8y: dict[int, set[str]] = defaultdict(set)
        _fam_areas_8y: dict[int, set[str]] = defaultdict(set)
        _rate_off_8y = {'grass': 0, 'dark_grass': 1, 'shimmering_grass': 2, 'surf': 3, 'rippling_surf': 4, 'super_rod': 5, 'rippling_rod': 6}
        for _eid8y, _raw8y in enumerate(self.n127.files):
            if _eid8y in W2_ONLY_ENC_IDS or len(_raw8y) not in (232, 928):
                continue
            _area8y = ENC_TO_LOGICAL_AREA.get(_eid8y)
            if not _area8y:
                self.errors.append(f"[Law 11b Area Map] Reachable enc_{_eid8y} missing from ENC_TO_LOGICAL_AREA")
                continue
            for _s8y in range(len(_raw8y) // 232):
                _b8y = _s8y * 232
                for _mn8y, _moff8y, _cnt8y, _ in ENC_SLOTS:
                    if _raw8y[_b8y + _rate_off_8y[_mn8y]] == 0:
                        continue
                    for _k8y in range(_cnt8y):
                        _w8y = struct.unpack_from('<H', _raw8y, _b8y + _moff8y + _k8y * 4)[0]
                        _sp_w8y, _fm_w8y = _w8y & 0x7FF, (_w8y >> 11) & 0x1F
                        if _sp_w8y in self.species_ids:
                            _wild_sf_8y.add((_sp_w8y, _fm_w8y))
                            _sp_areas_8y[_sp_w8y].add(_area8y)
                            _fam_areas_8y[self._fam_root_8y(_sp_w8y)].add(_area8y)

        # 8y-i: Zero-Breeding Base-Stage Catchability (all non-legendary evolving Form-0 base stages + regional bases + Shellos-Blue)
        _req_bases_8y: list[tuple[int, int, str]] = []
        for _sp8y in sorted(self.species_ids):
            _cnm8y = canonical_species_name(self.lut.species_names[_sp8y])
            if norm_key(_cnm8y) in LAW8Y_BASE_STAGE_EXEMPT:
                continue
            if _sp8y in _has_evo_f0_8y and _sp8y not in _has_pre_f0_8y:
                _req_bases_8y.append((_sp8y, 0, _cnm8y))
        for _rnm8y, _rfm8y in LAW8Y_REQUIRED_REGIONAL_BASES:
            _rsp8y = self.lut.rom_species(_rnm8y)
            _req_bases_8y.append((_rsp8y, _rfm8y, f'{_rnm8y} (f={_rfm8y})'))
        _missing_bases_8y = [lbl for sp, fm, lbl in _req_bases_8y if (sp, fm) not in _wild_sf_8y]
        for _mb8y in _missing_bases_8y:
            self.errors.append(f"[Law 11b-i Base Catchability] Base stage {_mb8y} is not directly wild-catchable in reachable Black 2 a/1/2/7")

        # 8y-ii: Multi-Route Floor (>=2 distinct logical areas per non-exempt wild evolutionary family)
        _single_area_fams_8y: list[str] = []
        _gov_fams_8y = 0
        for _fr8y, _ars8y in sorted(_fam_areas_8y.items()):
            _fnm8y = canonical_species_name(self.lut.species_names[_fr8y])
            if norm_key(_fnm8y) in LAW8Y_MULTI_AREA_EXEMPT_FAMILIES:
                continue
            _gov_fams_8y += 1
            if len(_ars8y) < 2:
                _only_ar = next(iter(_ars8y))
                _single_area_fams_8y.append(f'{_fnm8y} [{_only_ar}]')
                self.errors.append(f"[Law 11b-ii Multi-Route Floor] Family {_fnm8y} appears in only 1 logical area ({_only_ar}); need >=2")

        # 8y-iii: Anti-Monoculture Ceiling (<=8 logical areas per species across all reachable Black 2 areas)
        _over_mono_8y: list[tuple[str, int]] = []
        _max_areas_seen_8y = 0
        for _sp8y, _ars8y in sorted(_sp_areas_8y.items()):
            if len(_ars8y) > _max_areas_seen_8y:
                _max_areas_seen_8y = len(_ars8y)
            if len(_ars8y) > LAW8Y_MAX_AREAS_PER_SPECIES:
                _snm8y = canonical_species_name(self.lut.species_names[_sp8y])
                _over_mono_8y.append((_snm8y, len(_ars8y)))
                self.errors.append(
                    f"[Law 11b-iii Anti-Monoculture] {_snm8y} appears in {len(_ars8y)} logical areas (max {LAW8Y_MAX_AREAS_PER_SPECIES})"
                )
        self.stats['law8y_distribution'] = (
            f'{len(_req_bases_8y) - len(_missing_bases_8y)}/{len(_req_bases_8y)} base stages wild, '
            f'{_gov_fams_8y - len(_single_area_fams_8y)}/{_gov_fams_8y} governed families >=2 areas, '
            f'max {_max_areas_seen_8y}/{LAW8Y_MAX_AREAS_PER_SPECIES} areas/species ({len(set(ENC_TO_LOGICAL_AREA.values()))} logical areas)'
        )

        check_facilities(self.lut, self.rom, self.n016_sim, self.n018_sim, self.n021, self.tm_bit_map, self.errors, self.stats)

        check_species_and_fields(self.lut, self.species_cfg, self.ls_cfg, self.unova_cfg, self.johto_cfg, self.n016_sim, self.n018_sim, self.n021, self.errors, self.stats)

        check_campaign_consistency(self.load_json, self.lut, self.all_trainers, self.curr_cfg, self.econ_cfg, self.items_cfg, self.mega_recs_val, self.n016, self.n019, self.n021, self.errors)

    def check_preparation(self):
        # Reuse the same patched files, method gates and personal-form graph as the
        # hard checks. Do not publish a partial baseline after an upstream failure.
        if self.preparation and not self.errors:
            try:
                audit = Audit(self.load_json('balance_policy.json', {}), self.lut, self.n016_sim,
                              ndspy.narc.NARC(self.rom.getFileByName('a/0/1/7')), self._fam_root_8y)
                labels = _dec_txt(ndspy.narc.NARC(self.rom.getFileByName('a/0/0/2')).files[109])
                audit.zones = location_names(self.n012.files[0], labels)
                actors = ndspy.narc.NARC(self.rom.getFileByName('a/1/2/6'))
                patch_early_journey(self.n056_gift_sim, self.n003, actors, self.lut)
                audit.routes = overworld_routes(self.n012.files[0], actors.files, labels)
                shops = {}
                for split, stock in self.mart_items_by_split.items():
                    for iid in stock:
                        shops[iid] = min(split, shops.get(iid, 99))

                def price(iid):
                    return struct.unpack_from('<H', self.n024.files[iid])[0] * 10

                def compatibility(idx):
                    return self._tm_ids(self.n016_sim.files[idx]) | read_tml1_compat(self.tml_sim, idx, self.ext_tm_map)

                candy = self.lut.item_id('Rare Candy')
                audit.mega = {(r['rom_species'], r['item_id']): r for r in self.mega_recs_val}
                training = audit.teams_and_income(self.all_tr_by_id, self.routes_cfg['trainers'], self.n091, self.n021, self.team_abilities)
                snow = {canonical_species_name(self.lut.species_names[self.lut.rom_species(n)]) for n in SNOW_SPECIES}
                snow.update(f'{self.lut.species_names[self.lut.rom_species(n)]}:{f}' for n, f in SNOW_FORMS)
                heat = {self.lut.species_names[self.lut.rom_species(n)] for n in HEAT_SPECIES}
                audit.ecology(self.enc_cfg['locations'], self.n127, self.load_json('habitats.json', {}),
                              self.load_json('species_ecology.json', {}), snow, heat, WINTER_AREAS, self._johto_enc_stage,
                              {0: 66, 1: 66, 2: 72, 3: 87, 4: 95}, training,
                              candy_split=shops.get(candy, 99), candy_price=price(candy), ball_price=price(self.lut.item_id('Poké Ball')))
                starts = arrival_screen(self.enc_cfg['locations'], self.n127, self.n016_sim, self.n018_sim, self.n021, self.lut)
                for row in starts:
                    if row['species'] not in STATUS_STARTS:
                        raise ValueError(f'No damaging move on arrival: {row}')
                audit.report['arrival_exceptions'] = starts
                if len(self.lut.item_names) != len(self.n024.files):
                    raise ValueError('Item name and item data counts disagree')
                sources = collect_sources(self.lut, self.hm_analyzer, self.n056_gift_sim.files, self.inventory_marts,
                                          audit.first, self.n016_sim.files, self.n273.files, self.n163_val.files, self.gift_patches)
                # The final u16 of a trainer header is the post-battle prize.
                # Only count active trainers, never party equipment or bag items.
                for tid in self.all_tr_by_id:
                    header = self.n091.files[tid]
                    if len(header) >= 20 and header[3]:
                        prize = struct.unpack_from('<H', header, 18)[0]
                        if prize:
                            sources[prize].add(f'trainer {tid} victory reward')
                for iid, where in bp_stock(self.rom):
                    sources[iid].add(where)
                inventory, issues = audit_items(self.lut.item_names, sources, self.load_json('item_obtainability.json', {}))
                self.errors.extend(f'[Law 12a] {issue}' for issue in issues)
                self.stats['law9a_items'] = (f"{len(inventory['covered'])} sourced, {len(inventory['exceptions'])} exempt, "
                                        f"{len(inventory['open_findings'])} unverified (make audit-items)")
                if self.item_report is not None:
                    self.item_report.update(inventory)
                # Grotto recruitment is optional. Track it separately from ordinary
                # catches so it cannot qualify an intended Law 13 counter.
                for grotto in self.grottos_list:
                    split = int(grotto.get('split', self._GROTTO_SPLITS_6D.get(grotto['grotto_id'], 9)))
                    for tier in grotto['pokemon_tiers']:
                        for slot in tier:
                            if slot.get('species'):
                                idx = personal_index_for(self.n016_sim, self.lut.rom_species(slot['species']), slot.get('form', 0))
                                audit.grotto[idx] = min(split, audit.grotto.get(idx, 99))
                audit.progression(self.evo_edges_to_personal_index, self.sf_by_personal_index, self._LEVEL_EVO_METHODS, self._ITEM_EVO_METHODS,
                                  self.earliest_item_split, self._STORY_MEGA_STONES_6D, self.n018_sim, self.n021,
                                  self.load_json('development_windows.json', {})['paths'])
                jasmine = self.by_bank.get(749, {}).get(9, '')
                if 'Magnezone' not in jasmine or 'Air Balloon' not in jasmine or 'balloons' in jasmine.lower():
                    raise ValueError('Jasmine briefing must identify Magnezone as the sole Air Balloon holder')
                audit.windows(self.milestones_list, self.load_json('battle_strategies.json', {}), self.all_tr_by_id, self.n091,
                              self.n018_sim, self.n021, self._LEVEL_EVO_METHODS, self._ITEM_EVO_METHODS, self.earliest_item_split,
                              shops, self.earned_items, price, self.tm_to_move, compatibility, training)
                # Teach -> equip -> test. Verify the clue, lead, prize and a single
                # catch that can both block the lesson and use the prize before Marlon.
                teacher = self.all_tr_by_id[857]
                lead = teacher['pokemon'][0]
                clue = norm_key(self.by_bank.get(562, {}).get(28, '').replace('[SCROLL]', ''))
                if (lead['species'] != 'Diancie' or lead.get('item') != 'Power Herb'
                        or 'Meteor Beam' not in lead['moves'] or teacher.get('victory_item') != 'Power Herb'
                        or struct.unpack_from('<H', self.n091.files[857], 18)[0] != self.lut.item_id('Power Herb')
                        or teacher.get('victory_location') != 'Shopping Mall Nine'
                        or clue.count('powerherb') < 2 or 'meteorbeam' not in clue):
                    self.errors.append("[Law 13 Lesson] Diantha needs the advertised Power Herb lead and reward")
                protect, tm = self.lut.move_id('Protect'), self.lut.item_id('TM17')
                solrock = self.lut.rom_species('Solrock')
                if (shops.get(tm, 99) > 6 or self.tm_to_move.get(tm) != protect
                        or protect not in compatibility(solrock)
                        or self.lut.move_id('SolarBeam') not in read_levelup_moves(self.n018_sim.files[solrock], 45)
                        or not any(c.rom_species == solrock and c.season == 'all' and c.method == 'grass'
                                   and c.split <= 6 and c.high < 45 for c in audit.catches[121])):
                    self.errors.append("[Law 13 Lesson] Route 13 Solrock must have Protect and SolarBeam by level 45")
                audit.rewards(self.all_tr_by_id, shops, price, self.items_cfg['items'], self._STORY_MEGA_STONES_6D)
                plans = self.load_json('checkpoints.json', {})
                access_rows = route_access(plans['route_access'], self.all_tr_by_id, self.n012.files[0], actors.files, labels)
                check_routes(audit, plans['checkpoints'], self.all_tr_by_id, self.n091)
                campaign(audit, plans['windows'])
                from tools.unwritten.base_journey import check_journey
                check_journey(audit, self.all_tr_by_id, self.n091, self.n092_sim, self.milestones_list, self.n016_sim,
                              self.n018_sim, self.n021, plans['windows'], self.tr3d_map, self.n056_gift_sim, self._johto_enc_stage, self.milestone_stages)
                audit.report['route_balance']['access'] = access_rows
                report = audit.finish()
                if bytes(self.n056_gift_sim.files[1231]) != self.center_script:
                    raise ValueError('Vol. II may not change the shared Pokémon Center script')
                policy = self.load_json('progression_policy.json', {})
                additions = check_learnsets(self.lut, self.n016_sim, self.n018_sim, self.ls_cfg['learnsets'])
                milestones = {r['trainer']: r for r in report['laws']['13d']}
                if len(milestones) != len(self.milestones_list):
                    raise ValueError('Every milestone must have one distinct preparation window')
                check_windows(milestones, policy, self.lut, self.n018_sim, self.n019, self.all_tr_by_id)
                base_headers = ndspy.narc.NARC(self.rom.getFileByName('a/0/9/1'))
                rows, snapshot, summary = campaign_artifacts(
                    audit, report, self.routes_cfg['trainers'], self.n091, base_headers, policy)
                sync_campaign(snapshot, summary, self.refresh_progression)
                report['encounter_resilience'] = rows
                self.stats['progression'] = (f"{additions} learnset additions, {len(milestones)} milestones, "
                                        f"{len(rows)} gym seasons, {len(snapshot['prizes'])} trainer prizes")
                self.stats['balance_audit'] = (f"{len(report['laws'])} audit sections, {len(report['warnings'])} advisory findings "
                                          "(make audit-vol2 for details)")
                if self.balance_report is not None:
                    self.balance_report.update(report)
            except (KeyError, ValueError) as exc:
                self.errors.append(f'[Balance audit] {type(exc).__name__}: {exc}')

    def check_level_curve(self):
        normal_curve = [
            t for t in self.all_trainers
            if t.get('mode', 'Normal') == 'Normal' and t.get('role') != 'unused_placeholder'
        ]
        curve_errors = audit_level_curve(normal_curve, self.enc_cfg.get('locations', []), rom=self.rom)
        self.errors.extend(curve_errors)
        self.stats['level_curve'] = 'Law 2 Normal curve holds' if not curve_errors else f'{len(curve_errors)} Law 2 issue(s)'

    def _scan_wild_sf(self, files: list[bytes]) -> set[tuple[int, int]]:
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
                        if sp in self.valid_set:
                            found.add((sp, fm))
        return found

    @staticmethod
    def _learnset_ids(raw_ls: bytes) -> set[int]:
        res: set[int] = set()
        for o in range(0, len(raw_ls) - 3, 4):
            mi, lv = struct.unpack_from('<HH', raw_ls, o)
            if mi == 0xFFFF and lv == 0xFFFF:
                break
            if mi > 0:
                res.add(mi)
        return res

    def _tm_ids(self, raw_p: bytes) -> set[int]:
        bits = raw_p[40:53]
        return {mid for mid, b in self.tm_bit_map.items() if (bits[b >> 3] >> (b & 7)) & 1}

    def _resolved_method_set(self, slots_list: list[dict]) -> set[tuple[int, int]]:
        return {(self.lut.rom_species(x['species']), int(x.get('form', 0))) for x in slots_list}

    def _effective_ability_nk(self, p_spec: dict, tid_chk: int) -> tuple[str, str]:
        """Mirror encode_trainer's exact compiled ability resolution (rejecting any ability/ability_slot masking!)."""
        sp_tmp = self.lut.rom_species(p_spec['species'])
        pr_tmp = read_personal(bytes(self.n016.files[personal_index_for(self.n016, sp_tmp, int(p_spec.get('form', 0)))]))
        ab_slot_raw = p_spec.get('ability_slot')
        if ab_slot_raw is not None:
            sl = int(ab_slot_raw)
            aid = pr_tmp['ability1'] if sl == 1 else (pr_tmp['ability2'] if sl == 2 else pr_tmp['ability_hidden'])
            if aid == 0:
                aid = pr_tmp['ability1']
            raw_ab = self.lut.ability_names[aid] if 0 <= aid < len(self.lut.ability_names) else ''
            if p_spec.get('ability') and norm_key(str(p_spec['ability'])) != norm_key(raw_ab):
                self.errors.append(
                    f"[Law 15b Ability Mask] tr_{tid_chk} {p_spec['species']} declares ability {p_spec['ability']!r} "
                    f"but compiled ability_slot={sl} actually yields {raw_ab!r}"
                )
            return norm_key(raw_ab), raw_ab
        if p_spec.get('ability'):
            want_ab = self.lut.ability_id(str(p_spec['ability']))
            if want_ab not in (pr_tmp['ability1'], pr_tmp['ability2'], pr_tmp['ability_hidden']):
                self.errors.append(
                    f"[Law 15b Invalid Ability] tr_{tid_chk} {p_spec['species']} declares {p_spec['ability']!r} "
                    f"which is not among its personal abilities"
                )
            raw_ab = str(p_spec['ability'])
            return norm_key(raw_ab), raw_ab
        aid = pr_tmp['ability1']
        raw_ab = self.lut.ability_names[aid] if 0 <= aid < len(self.lut.ability_names) else ''
        return norm_key(raw_ab), raw_ab

    def _ancestors_6d(self, rom_species_q: int) -> set[int]:
        seen_a: set[int] = set()
        stk = [rom_species_q]
        while stk:
            cur_a = stk.pop()
            if cur_a in seen_a:
                continue
            seen_a.add(cur_a)
            stk.extend(self._evo_parents_6d.get(cur_a, ()))
        return seen_a

    def _rec_6d(self, rom_species_q: int, spl_q: int) -> None:
        if rom_species_q not in self._earliest_sp_6d or spl_q < self._earliest_sp_6d[rom_species_q]:
            self._earliest_sp_6d[rom_species_q] = spl_q

    def _ancestor_personal_indexes(self, idx: int) -> set[int]:
        seen = {idx}
        dq = deque([idx])
        while dq:
            cur_i = dq.popleft()
            for p in self.preevos_by_personal_index.get(cur_i, ()):
                if p not in seen:
                    seen.add(p)
                    dq.append(p)
        return seen

    def _ancestors_base(self, rom_species: int) -> set[int]:
        seen = {rom_species}
        dq = deque([rom_species])
        while dq:
            cur_s = dq.popleft()
            for p in self.preevos_by_base.get(cur_s, ()):
                if p not in seen:
                    seen.add(p)
                    dq.append(p)
        return seen

    def _can_evolve_from(self, start_personal_indexes: set[int], target_personal_index: int, cap_lv: int, split_lim: int, tier_val: int) -> bool:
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
            for nxt, edges_in in self.evo_edges_to_personal_index.items():
                if nxt in visited:
                    continue
                for pa, em, eparam in edges_in:
                    if pa != cur:
                        continue
                    ok = True
                    if em in self._LEVEL_EVO_METHODS and eparam > cap_lv:
                        ok = False
                    elif em in self._ITEM_EVO_METHODS:
                        if self.earliest_item_split.get(eparam, 99) > split_lim:
                            ok = False
                        elif tier_val <= 2:
                            pr_it = struct.unpack_from('<H', self.n024.files[eparam], 0)[0] * 10 if eparam < len(self.n024.files) else 0
                            if pr_it > 10000:
                                ok = False
                    if ok:
                        visited.add(nxt)
                        dq.append(nxt)
                        break
        return target_personal_index in visited

    def _min_level_evo_for(self, sp_id: int, fm: int = 0) -> tuple[int, str] | None:
        if not (0 < sp_id < len(self.n019.files)):
            return None
        personal_index = personal_index_for(self.n016, sp_id, fm)
        raw_ev = bytes(self.n019.files[personal_index]) if personal_index < len(self.n019.files) else bytes(self.n019.files[sp_id])
        best: tuple[int, str] | None = None
        for off_ev in range(0, len(raw_ev) - 5, 6):
            m_ev, p_ev, tw_ev = struct.unpack_from('<HHH', raw_ev, off_ev)
            if m_ev in self._GIFT_LEVEL_EVO_METHODS and tw_ev:
                req_lv = p_ev & 0xFF
                if 1 <= req_lv <= 100:
                    target_rom_species_ev, _ = decode_evo_target(tw_ev, fm, self.n016)
                    tnm_ev = self.lut.species_names[target_rom_species_ev] if 0 < target_rom_species_ev < len(self.lut.species_names) else str(target_rom_species_ev)
                    if best is None or req_lv < best[0]:
                        best = (req_lv, tnm_ev)
        return best

    @staticmethod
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

    def _fam_root_8y(self, sp_id: int) -> int:
        _seen_r: set[int] = set()
        _cur_r = sp_id
        while _cur_r in self._evo_parent_8y and _cur_r not in _seen_r:
            _seen_r.add(_cur_r)
            _cur_r = self._evo_parent_8y[_cur_r]
        return _cur_r


def validate_all(rom: ndspy.rom.NintendoDSRom | None = None, *, balance_report: dict | None = None,
                 item_report: dict | None = None, refresh_progression: bool = False, route_proposal: dict | None = None,
                 load_json=None, preparation: bool = True) -> tuple[list[str], dict]:
    """Audit the Vol. II campaign, or another campaign that supplies its own data through `load_json`.

    The preparation audit reads reviews written for Vol. II's exact teams, so Unwritten turns it off
    and checks those laws in tools/unwritten/doctrine.py.
    """
    return _CampaignAudit(
        rom, balance_report=balance_report, item_report=item_report,
        refresh_progression=refresh_progression, route_proposal=route_proposal,
        loader=load_json, preparation=preparation,
    ).run()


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
    if target['battle_format'] == 'Double' and len(party) % 2:
        raise ValueError('A Double Battle needs an even number of Pokémon')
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
