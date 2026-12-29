"""Law 2: Normal-mode trainer curve from modeled Gen 5 party EXP and grind profiles."""
from __future__ import annotations

import json
import re
import struct
from collections import defaultdict
from bisect import bisect_right
from pathlib import Path

import ndspy.narc
import ndspy.rom

from tools.unwritten.base_lib import (
    BASE_VOL1_ROM, VOL2_DATA_DIR, UNOVA_BADGE_CAPS, CAPPED_BOSS_ACE_BONUS_TIDS, BB2Lookup,
    personal_index_for, write_personal,
)

ROOT = Path(__file__).resolve().parents[2]
TRAINER_FILES = (
    'trainers_unova.json',
    'trainers_johto.json',
    'trainers_routes.json',
)


def load_curve_policy() -> dict:
    path = Path(VOL2_DATA_DIR) / 'level_curve.json'
    return json.loads(path.read_text(encoding='utf-8'))


def load_normal_trainers() -> list[dict]:
    trainers = []
    for name in TRAINER_FILES:
        payload = json.loads((Path(VOL2_DATA_DIR) / name).read_text(encoding='utf-8'))
        trainers.extend(payload.get('trainers', []))
    return [
        t for t in trainers
        if t.get('mode', 'Normal') == 'Normal' and t.get('role') != 'unused_placeholder'
    ]


class ExpModel:
    def __init__(self, rom=None):
        if rom is None:
            rom = ndspy.rom.NintendoDSRom.fromFile(BASE_VOL1_ROM)
        self._curves: dict[tuple[str, int], tuple[int, ...]] = {}
        self.rom = rom
        self.lut = BB2Lookup(rom)
        self.personal = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/6')])
        self.growth = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/7')])
        # Apply Vol. II species edits onto personal in memory so modeled base EXP / growth matches Vol. II.
        sp_path = Path(VOL2_DATA_DIR) / 'balance_species.json'
        if sp_path.exists():
            sp_cfg = json.loads(sp_path.read_text(encoding='utf-8'))
            for spec in sp_cfg.get('species', []):
                try:
                    rom_species = self.lut.rom_species(spec['species'])
                    personal_index = personal_index_for(self.personal, rom_species, int(spec.get('form', 0)))
                    self.personal.files[personal_index] = write_personal(bytes(self.personal.files[personal_index]), spec, self.lut)
                except Exception:
                    continue

    def _personal(self, species: str, form: int = 0) -> bytes:
        idx = personal_index_for(self.personal, self.lut.rom_species(species), form)
        return bytes(self.personal.files[idx])

    def _curve(self, species: str, form: int = 0) -> tuple[int, ...]:
        """Total EXP at each level. `personal` never changes after __init__, so this stays valid."""
        key = species, form
        if key not in self._curves:
            self._curves[key] = struct.unpack_from('<101I', self.growth.files[self._personal(species, form)[21]])
        return self._curves[key]

    def growth_total(self, species: str, level: int, form: int = 0) -> int:
        return self._curve(species, form)[max(1, min(100, level))]

    def base_exp(self, species: str, form: int = 0) -> int:
        return struct.unpack_from('<H', self._personal(species, form), 34)[0]

    def _scaled(self, unscaled: int, faint_lv: int, player_lv: int) -> int:
        scale = ((2 * faint_lv + 10) / (faint_lv + player_lv + 10)) ** 2.5
        return max(1, int(unscaled * scale) + 1)

    def trainer_gain(self, species: str, faint_lv: int, player_lv: int, form: int = 0) -> int:
        unscaled = int(self.base_exp(species, form) * faint_lv * 1.5 / 5) + 1
        return self._scaled(unscaled, faint_lv, player_lv)

    def wild_gain(self, species: str, faint_lv: int, player_lv: int, form: int = 0) -> int:
        unscaled = int(self.base_exp(species, form) * faint_lv / 5) + 1
        return self._scaled(unscaled, faint_lv, player_lv)

    def edge_exp(self, species: str, cap: int, form: int = 0) -> int:
        if cap >= 100:
            return self.growth_total(species, 100, form)
        return self.growth_total(species, cap + 1, form) - 1

    def add_exp(self, species: str, exp: int, gain: int, cap: int, form: int = 0) -> tuple[int, int]:
        if cap < 100:
            exp = min(exp + gain, self.edge_exp(species, cap, form))
        else:
            exp += gain
        return exp, self.level_from_exp(species, exp, cap, form)

    def level_from_exp(self, species: str, exp: int, cap: int, form: int = 0) -> int:
        return bisect_right(self._curve(species, form), exp, 2, max(2, min(cap, 100) + 1)) - 1


def _windows_cfg(policy: dict) -> list[dict]:
    if policy.get('windows'):
        return list(policy['windows'])
    return [
        {
            'key': str(s),
            'split': s,
            'cap': UNOVA_BADGE_CAPS[s],
            'floor': int(policy.get('window_floors', {}).get(str(s), 1)),
            'party_size': min(6, s + 2),
            'boss_id': int(policy['gym_ids'][str(s)]),
            'label': f'Split {s}',
        }
        for s in range(0, 9)
    ]


def window_key_of(trainer: dict, policy: dict) -> str | None:
    tid = int(trainer['id'])
    override = policy.get('access_splits', {}).get(str(tid))
    split = int(override) if override is not None else trainer.get('split')
    if split is None:
        return None
    split = int(split)
    if split > 8:
        return None
    if split == 8:
        split8b = {int(x) for x in policy.get('split8b_ids', [])}
        if tid in split8b or (tid not in (344, 345) and ace_of(trainer) > 57):
            return '8b'
        return '8a'
    return str(split)


def window_of(trainer: dict, policy: dict) -> int | None:
    override = policy.get('access_splits', {}).get(str(trainer['id']))
    if override is not None:
        return int(override)
    split = trainer.get('split')
    return None if split is None else int(split)


def ace_of(trainer: dict) -> int:
    return max(int(m['level']) for m in trainer['pokemon'])


def avg_level_of(trainer: dict) -> float:
    lvs = [int(m['level']) for m in trainer['pokemon']]
    return sum(lvs) / len(lvs) if lvs else 0.0


def is_optional(trainer: dict, wkey: str, policy: dict) -> bool:
    if trainer.get('role') in set(policy.get('mandatory_roles', [])):
        return False
    mandatory = {int(x) for x in policy.get('mandatory_ids', {}).get(str(wkey), [])}
    return int(trainer['id']) not in mandatory


def _openers_by_window(policy: dict) -> dict[str, set[int]]:
    raw = policy.get('post_badge_openers', {})
    if isinstance(raw, dict):
        return {str(k): {int(x) for x in v} for k, v in raw.items()}
    return {'1': {int(x) for x in raw}}


def _wild_sample(encounters: list[dict], split: int) -> tuple[int, str, int]:
    rows = []
    for loc in encounters:
        if int(loc.get('split', 99)) != split:
            continue
        for slot in (loc.get('methods') or {}).get('grass') or []:
            rows.append((
                (int(slot['min']) + int(slot['max'])) / 2,
                slot['species'],
                int(slot.get('form', 0)),
            ))
    if not rows:
        return 5, 'Patrat', 0
    level = int(round(sum(r[0] for r in rows) / len(rows)))
    species, form = rows[len(rows) // 2][1], rows[len(rows) // 2][2]
    return max(1, level), species, form


def _shift_party(levels: list[int], target_ace: int, cap: int) -> list[int]:
    if not levels:
        return levels
    old_ace = max(levels)
    delta = target_ace - old_ace
    return [max(1, min(cap, lv + delta)) for lv in levels]


def _award_party_exp(
    model: ExpModel,
    roster: tuple[str, ...],
    party: list[int],
    species: str,
    faint_lv: int,
    cap: int,
    *,
    is_trainer: bool,
    form: int = 0,
    exp_share: bool = False,
) -> int:
    """Award EXP for one KO to the lowest-level party slot (plus 50% bench if exp_share=True).

    Each party slot uses its own species growth curve from `roster` (mixed Fast / Med-Fast /
    Med-Slow / Slow) so growth-rate skew is faithfully modeled.
    """
    # Rotate the lowest-level active Pokémon to the front (realistic balanced party training).
    lead_idx = min(range(len(party)), key=lambda i: (model.level_from_exp(roster[i], party[i], cap), party[i]))
    lead_sp = roster[lead_idx]
    lead_lv = model.level_from_exp(lead_sp, party[lead_idx], cap)
    base_gain = (
        model.trainer_gain(species, faint_lv, lead_lv, form)
        if is_trainer else
        model.wild_gain(species, faint_lv, lead_lv, form)
    )
    surplus = 0
    if not exp_share:
        edge = model.edge_exp(lead_sp, cap)
        new_exp = party[lead_idx] + base_gain
        if cap < 100 and new_exp > edge:
            surplus += new_exp - edge
            new_exp = edge
        party[lead_idx] = new_exp
        return surplus

    for i in range(len(party)):
        sp_i = roster[i]
        edge = model.edge_exp(sp_i, cap)
        mlv = model.level_from_exp(sp_i, party[i], cap)
        raw_g = (
            model.trainer_gain(species, faint_lv, mlv, form)
            if is_trainer else
            model.wild_gain(species, faint_lv, mlv, form)
        )
        g = raw_g if i == lead_idx else max(1, raw_g // 2)
        new_exp = party[i] + g
        if cap < 100 and new_exp > edge:
            surplus += new_exp - edge
            new_exp = edge
        party[i] = new_exp
    return surplus


def simulate_profiles(trainers: list[dict], encounters: list[dict], policy: dict, model: ExpModel) -> dict:
    """Simulate a growing Unova party (2->6 mons, mixed growth curves) across all campaign windows.

    Models rotating-party EXP (classic 1-mon active) AND Global EXP Share (100% active +
    50% bench) with interleaved wild encounters and pre-gym grinding so Weak, On-Par,
    and Strong profiles are compared consistently within each EXP mode.
    """
    starter = policy.get('starter', 'Snivy')
    roster = (starter, 'Clefairy', 'Magnemite', 'Riolu', 'Eevee', 'Axew')
    start_lv = int(policy.get('start_level', 5))
    skip = {int(x) for x in policy.get('rival_skip_ids', [])} | {int(x) for x in policy.get('exclude_daily_ids', [])}
    windows_cfg = _windows_cfg(policy)
    by_id = {int(t['id']): t for t in trainers}

    buckets: dict[str, list[dict]] = defaultdict(list)
    for trainer in trainers:
        if trainer.get('region') == 'Johto':
            continue
        wkey = window_key_of(trainer, policy)
        if wkey is not None:
            buckets[wkey].append(trainer)

    results = {}
    for profile, cfg in policy['profiles'].items():
        # Start with starter + early recruits using each slot's true growth curve.
        party_classic = [model.growth_total(roster[0], start_lv)]
        party_share = [model.growth_total(roster[0], start_lv)]
        rows = []
        for w_idx, wcfg in enumerate(windows_cfg):
            wkey = wcfg['key']
            split = int(wcfg['split'])
            cap = int(wcfg['cap'])
            boss_id = int(wcfg['boss_id'])
            target_size = int(wcfg.get('party_size', 6))
            wild_lv, wild_sp, wild_form = _wild_sample(encounters, split)

            # Grow party to target_size by recruiting wild catches at the split's wild level.
            recruit_lv = max(start_lv - 2, min(wild_lv, cap - 1)) if w_idx > 0 else max(3, wild_lv)
            while len(party_classic) < target_size:
                sp_slot = roster[len(party_classic)]
                party_classic.append(model.growth_total(sp_slot, recruit_lv))
            while len(party_share) < target_size:
                sp_slot = roster[len(party_share)]
                party_share.append(model.growth_total(sp_slot, recruit_lv))

            mandatory_fights = []
            optional_fights = []
            for trainer in buckets.get(wkey, []):
                tid = int(trainer['id'])
                if tid in skip or tid == boss_id:
                    continue
                if is_optional(trainer, wkey, policy):
                    optional_fights.append(trainer)
                else:
                    mandatory_fights.append(trainer)
            opt_frac = float(cfg.get('optional_fraction', 1.0 if cfg.get('include_optionals') else 0.0))
            optional_fights.sort(key=lambda t: (ace_of(t), int(t['id'])))
            if opt_frac <= 0.0 or not cfg.get('include_optionals', True):
                chosen_optionals = []
            elif opt_frac >= 1.0:
                chosen_optionals = optional_fights
            else:
                k_opt = max(1, int(round(len(optional_fights) * opt_frac))) if optional_fights else 0
                step = len(optional_fights) / max(1, k_opt)
                chosen_optionals = [optional_fights[min(len(optional_fights) - 1, int(i * step))] for i in range(k_opt)]
            fights = mandatory_fights + chosen_optionals
            # Route trainers first, gym trainers right before the boss.
            fights.sort(key=lambda t: (t.get('role') == 'gym_trainer', ace_of(t), int(t['id'])))

            start_avg = sum(model.level_from_exp(roster[i], e, cap) for i, e in enumerate(party_classic)) / len(party_classic)
            start_lead = max(model.level_from_exp(roster[i], e, cap) for i, e in enumerate(party_classic))
            n_wild = int(cfg['wild_faints'])
            n_grind = int(cfg['grind_faints'])

            # Run proactive early-window grinding at the start of the split so Strong reaches cap
            # genuinely earlier than On-Par in both Classic and Global EXP Share modes.
            n_pre_gym = max(1, sum(1 for t in fights if t.get('role') != 'gym_trainer'))
            wilds_done = 0
            grind_done = False
            surplus_classic = 0
            surplus_share = 0
            cap_hit_classic = None
            cap_hit_share = None
            faced = []

            if n_grind > 0:
                for _ in range(n_grind):
                    surplus_classic += _award_party_exp(
                        model, roster, party_classic, wild_sp, wild_lv, cap,
                        is_trainer=False, form=wild_form, exp_share=False,
                    )
                    surplus_share += _award_party_exp(
                        model, roster, party_share, wild_sp, wild_lv, cap,
                        is_trainer=False, form=wild_form, exp_share=True,
                    )
                grind_done = True
                if all(model.level_from_exp(roster[i], e, cap) >= cap for i, e in enumerate(party_classic)):
                    cap_hit_classic = 0
                if all(model.level_from_exp(roster[i], e, cap) >= cap for i, e in enumerate(party_share)):
                    cap_hit_share = 0

            for f_idx, trainer in enumerate(fights):

                cur_avg = sum(model.level_from_exp(roster[i], e, cap) for i, e in enumerate(party_classic)) / len(party_classic)
                faced.append({
                    'id': int(trainer['id']),
                    'ace': ace_of(trainer),
                    'player': int(round(cur_avg)),
                })
                for mon in trainer['pokemon']:
                    surplus_classic += _award_party_exp(
                        model, roster, party_classic, mon['species'], int(mon['level']), cap,
                        is_trainer=True, form=int(mon.get('form', 0)), exp_share=False,
                    )
                    surplus_share += _award_party_exp(
                        model, roster, party_share, mon['species'], int(mon['level']), cap,
                        is_trainer=True, form=int(mon.get('form', 0)), exp_share=True,
                    )

                # Interleave walking wild KOs proportionally across route fights.
                if n_wild > wilds_done and trainer.get('role') != 'gym_trainer':
                    target_wild = int(round(n_wild * (f_idx + 1) / n_pre_gym))
                    while wilds_done < min(n_wild, target_wild):
                        surplus_classic += _award_party_exp(
                            model, roster, party_classic, wild_sp, wild_lv, cap,
                            is_trainer=False, form=wild_form, exp_share=False,
                        )
                        surplus_share += _award_party_exp(
                            model, roster, party_share, wild_sp, wild_lv, cap,
                            is_trainer=False, form=wild_form, exp_share=True,
                        )
                        wilds_done += 1

                if cap_hit_classic is None and all(model.level_from_exp(roster[i], e, cap) >= cap for i, e in enumerate(party_classic)):
                    cap_hit_classic = f_idx + 1
                if cap_hit_share is None and all(model.level_from_exp(roster[i], e, cap) >= cap for i, e in enumerate(party_share)):
                    cap_hit_share = f_idx + 1

            # Finish any remaining wilds / grind if the window has no gym_trainer role (e.g. 8a/8b).
            while wilds_done < n_wild:
                surplus_classic += _award_party_exp(
                    model, roster, party_classic, wild_sp, wild_lv, cap,
                    is_trainer=False, form=wild_form, exp_share=False,
                )
                surplus_share += _award_party_exp(
                    model, roster, party_share, wild_sp, wild_lv, cap,
                    is_trainer=False, form=wild_form, exp_share=True,
                )
                wilds_done += 1
            if not grind_done and n_grind > 0:
                for _ in range(n_grind):
                    surplus_classic += _award_party_exp(
                        model, roster, party_classic, wild_sp, wild_lv, cap,
                        is_trainer=False, form=wild_form, exp_share=False,
                    )
                    surplus_share += _award_party_exp(
                        model, roster, party_share, wild_sp, wild_lv, cap,
                        is_trainer=False, form=wild_form, exp_share=True,
                    )

            boss = by_id[boss_id]
            ace = ace_of(boss)
            classic_lvs = [model.level_from_exp(roster[i], e, cap) for i, e in enumerate(party_classic)]
            share_lvs = [model.level_from_exp(roster[i], e, cap) for i, e in enumerate(party_share)]
            incoming_avg = sum(classic_lvs) / len(classic_lvs)
            share_avg = sum(share_lvs) / len(share_lvs)
            bench_from = min(wild_lv, max(2, cap - 5))
            cost_one_bench = max(1, model.growth_total(starter, cap) - model.growth_total(starter, bench_from))
            bench_ready = round(surplus_share / cost_one_bench, 2)

            # Fight the window boss under the current cap.
            for mon in boss['pokemon']:
                _award_party_exp(
                    model, roster, party_classic, mon['species'], int(mon['level']), cap,
                    is_trainer=True, form=int(mon.get('form', 0)), exp_share=False,
                )
                _award_party_exp(
                    model, roster, party_share, mon['species'], int(mon['level']), cap,
                    is_trainer=True, form=int(mon.get('form', 0)), exp_share=True,
                )
            next_cap = int(windows_cfg[w_idx + 1]['cap']) if w_idx + 1 < len(windows_cfg) else cap
            post_avg = sum(model.level_from_exp(roster[i], e, next_cap) for i, e in enumerate(party_classic)) / len(party_classic)
            rows.append({
                'window': wkey,
                'split': split,
                'label': wcfg.get('label', wkey),
                'cap': cap,
                'ace': ace,
                'party_size': target_size,
                'start': round(start_avg, 2),
                'start_lead': start_lead,
                'incoming': round(incoming_avg, 2),
                'share_incoming': round(share_avg, 2),
                'post_badge': round(post_avg, 2),
                'cap_hit': cap_hit_classic,
                'share_cap_hit': cap_hit_share,
                'surplus_exp': surplus_classic,
                'share_surplus_exp': surplus_share,
                'bench_ready': bench_ready,
                'fights': len(fights),
                'faced': faced,
            })
        results[profile] = rows
    return results


def audit_level_curve(trainers: list[dict], encounters: list[dict], rom=None, policy: dict | None = None) -> list[str]:
    policy = policy or load_curve_policy()
    model = ExpModel(rom)
    errors = []
    by_id = {int(t['id']): t for t in trainers}
    windows_cfg = _windows_cfg(policy)
    wcfg_by_key = {w['key']: w for w in windows_cfg}
    protected = {int(x) for x in policy.get('protected_ids', [])}
    access = {int(k): int(v) for k, v in policy.get('access_splits', {}).items()}
    openers_by_w = _openers_by_window(policy)
    opener_band = int(policy.get('opener_band', 3))

    # 1. Policy completeness: every window 0..8b must have mandatory_ids, and 1..8b must have openers.
    for w in windows_cfg:
        wkey = w['key']
        m_ids = {int(x) for x in policy.get('mandatory_ids', {}).get(wkey, [])}
        if not m_ids:
            errors.append(f'[Law 2 Policy] window {wkey} has no mandatory_ids')
        for tid in sorted(m_ids):
            tr = by_id.get(tid)
            if tr is None:
                errors.append(f'[Law 2 Policy] mandatory tr_{tid} in window {wkey} is missing')
            elif window_key_of(tr, policy) != wkey:
                errors.append(
                    f'[Law 2 Policy] mandatory tr_{tid} ({tr.get("name")}) is listed in window {wkey}, '
                    f'but window_key_of() resolves to {window_key_of(tr, policy)}'
                )
        if wkey != '0' and not openers_by_w.get(wkey):
            errors.append(f'[Law 2 Policy] post-badge window {wkey} has no post_badge_openers')

    # 2. Honest split tags: access_splits must match trainer JSON split (no hidden economy loopholes).
    for tid, split in access.items():
        trainer = by_id.get(tid)
        if trainer is None:
            errors.append(f'[Law 2 Access] missing trainer tr_{tid}')
            continue
        json_split = int(trainer.get('split', -1))
        if json_split != split:
            errors.append(
                f'[Law 2 Access] tr_{tid} {trainer.get("name")} is split {json_split}, '
                f'but first becomes reachable in split {split}'
            )

    # 3. Per-trainer level ladder, opener band, and gym-trainer hierarchy checks.
    for trainer in trainers:
        wkey = window_key_of(trainer, policy)
        if wkey is None or wkey not in wcfg_by_key:
            continue
        w = wcfg_by_key[wkey]
        tid = int(trainer['id'])
        ace = ace_of(trainer)
        cap = int(w['cap'])
        floor = int(w['floor'])
        boss = by_id.get(int(w['boss_id']))
        boss_ace = ace_of(boss) if boss else cap
        boss_avg = avg_level_of(boss) if boss else float(cap)

        boss_cap_ceil = cap + (1 if tid in CAPPED_BOSS_ACE_BONUS_TIDS else 0)
        if ace > boss_cap_ceil and tid not in protected:
            errors.append(f'[Law 2 Cap] tr_{tid} {trainer.get("name")} ace Lv {ace} > window {wkey} cap {boss_cap_ceil}')
        if trainer.get('region') == 'Johto':
            continue
        if wkey == '0':
            continue
        if tid in protected:
            continue
        if ace < floor:
            errors.append(
                f'[Law 2 Floor] tr_{tid} {trainer.get("name")} ace Lv {ace} < window {wkey} floor {floor}'
            )
        if tid in openers_by_w.get(wkey, set()):
            if ace < floor + 1:
                errors.append(
                    f'[Law 2 Opener] tr_{tid} {trainer.get("name")} ace Lv {ace} < post-badge opener {floor + 1}'
                )
            if ace > floor + opener_band:
                errors.append(
                    f'[Law 2 Cliff] tr_{tid} {trainer.get("name")} ace Lv {ace} jumps more than '
                    f'{opener_band} above post-badge floor {floor}'
                )
        if trainer.get('role') == 'gym_trainer':
            if ace < cap - 2:
                errors.append(
                    f'[Law 2 Gym Approach] tr_{tid} {trainer.get("name")} ace Lv {ace} < gym approach {cap - 2}'
                )
            if ace >= boss_ace or avg_level_of(trainer) > boss_avg + 0.01:
                errors.append(
                    f'[Law 2 Boss Hierarchy] gym trainer tr_{tid} {trainer.get("name")} '
                    f'(ace {ace}, avg {avg_level_of(trainer):.2f}) must sit below gym leader '
                    f'{boss.get("name")} (ace {boss_ace}, avg {boss_avg:.2f})'
                )

    # 4. Modeled party EXP profile separation (Weak < On-Par <= Strong, with real grind/bench gains).
    profiles = simulate_profiles(trainers, encounters, policy, model)
    for w_idx, w in enumerate(windows_cfg):
        wkey = w['key']
        weak = profiles['weak'][w_idx]
        onpar = profiles['onpar'][w_idx]
        strong = profiles['strong'][w_idx]

        # Consistent within-mode profile separation (no cross-mode classic-vs-share comparison):
        # Classic mode: Weak < On-Par <= Strong strictly ordered.
        if not (weak['incoming'] < onpar['incoming'] <= strong['incoming']):
            errors.append(
                f'[Law 2 Classic Profiles] window {wkey} classic party levels not separated '
                f'({weak["incoming"]}, {onpar["incoming"]}, {strong["incoming"]})'
            )
        # Global EXP Share mode: Weak <= On-Par <= Strong, On-Par reaches within 1 of cap,
        # and Strong builds strictly more reserve/bench surplus than On-Par (and Weak < Strong surplus).
        if not (weak['share_incoming'] <= onpar['share_incoming'] <= strong['share_incoming']):
            errors.append(
                f'[Law 2 Share Profiles] window {wkey} EXP Share party levels not ordered '
                f'({weak["share_incoming"]}, {onpar["share_incoming"]}, {strong["share_incoming"]})'
            )
        if onpar['share_incoming'] < onpar['cap'] - 1.0:
            errors.append(
                f'[Law 2 On Par] window {wkey} on-par EXP Share party Lv {onpar["share_incoming"]} '
                f'falls more than 1 below player cap {onpar["cap"]}'
            )
        if strong['share_incoming'] < strong['cap'] - 0.5:
            errors.append(
                f'[Law 2 Strong] window {wkey} light-grind EXP Share party Lv {strong["share_incoming"]} '
                f'does not reach cap {strong["cap"]}'
            )
        if not (weak['share_surplus_exp'] < onpar['share_surplus_exp'] < strong['share_surplus_exp']):
            errors.append(
                f'[Law 2 Share Surplus] window {wkey} EXP Share bench surplus not strictly ordered '
                f'({weak["share_surplus_exp"]}, {onpar["share_surplus_exp"]}, {strong["share_surplus_exp"]})'
            )
    # Also verify Johto post-Unova EXP supply: Johto Act III (Lv >= 81) + Mt. Silver wilds (>= Lv 85)
    # must supply viable training into Cap 87 / 90 / 95 without a dead Lv 70 cliff.
    johto_act3_tr = [t for t in trainers if t.get('region') == 'Johto' and ace_of(t) >= 81]
    if len(johto_act3_tr) < 25:
        errors.append(
            f'[Law 2 Johto Supply] Only {len(johto_act3_tr)} Johto Act III trainers at Lv >= 81 (min 25 to bridge Cap 80 -> 95)'
        )
    mt_silver_max = max(
        (int(s['max']) for loc in encounters if 137 <= int(loc['enc_id']) <= 144
         for slots in loc.get('methods', {}).values() if isinstance(slots, list)
         for s in slots if 'max' in s),
        default=0,
    )
    if mt_silver_max < 85:
        errors.append(
            f'[Law 2 Johto Wilds] Mt. Silver max wild level is Lv {mt_silver_max} (< 85; leaves a dead grinding cliff before Lv 95 Red)'
        )
    return errors


def propose_adjustments(trainers: list[dict], policy: dict | None = None) -> dict[int, dict]:
    policy = policy or load_curve_policy()
    windows_cfg = _windows_cfg(policy)
    wcfg_by_key = {w['key']: w for w in windows_cfg}
    protected = {int(x) for x in policy.get('protected_ids', [])}
    openers_by_w = _openers_by_window(policy)
    opener_band = int(policy.get('opener_band', 3))
    changes = {}
    for trainer in trainers:
        tid = int(trainer['id'])
        old_split = trainer.get('split')
        if old_split is None:
            continue
        old_split = int(old_split)
        wkey = window_key_of(trainer, policy)
        if wkey is None or wkey not in wcfg_by_key:
            continue
        w = wcfg_by_key[wkey]
        target_split = int(w['split'])
        old_levels = [int(m['level']) for m in trainer['pokemon']]
        old_ace = max(old_levels)
        target = old_ace
        cap = int(w['cap'])
        floor = int(w['floor'])
        if tid not in protected and trainer.get('region') != 'Johto' and wkey != '0':
            if old_ace < floor:
                target = floor
            if tid in openers_by_w.get(wkey, set()):
                if old_ace < floor + 1 or old_ace > floor + opener_band:
                    target = floor + 2
            if trainer.get('role') == 'gym_trainer':
                target = max(min(target, cap - 1), cap - 2)
            if trainer.get('role') in ('gym_leader', 'elite_four', 'champion'):
                target = old_ace
            target = min(max(target, 1), cap)
        new_levels = _shift_party(old_levels, target, cap) if target != old_ace else list(old_levels)
        if new_levels != old_levels or target_split != old_split:
            changes[tid] = {'split': target_split, 'levels': new_levels, 'old_levels': old_levels, 'old_split': old_split}
    return changes


def _trainer_block(text: str, tid: int) -> tuple[int, int]:
    marker = f'"id": {tid},'
    start = text.find(marker)
    if start < 0:
        raise ValueError(f'missing trainer id {tid}')
    nxt = text.find('\n    {\n      "id": ', start + len(marker))
    end = len(text) if nxt < 0 else nxt
    return start, end


def apply_adjustments(changes: dict[int, dict]) -> int:
    updated = 0
    for name in TRAINER_FILES:
        path = Path(VOL2_DATA_DIR) / name
        text = path.read_text(encoding='utf-8')
        payload = json.loads(text)
        dirty = False
        pending = []
        for trainer in payload.get('trainers', []):
            change = changes.get(int(trainer['id']))
            if not change or trainer.get('mode', 'Normal') != 'Normal':
                continue
            pending.append(trainer)
        pending.sort(key=lambda tr: _trainer_block(text, int(tr['id']))[0], reverse=True)
        for trainer in pending:
            change = changes[int(trainer['id'])]
            start, end = _trainer_block(text, int(trainer['id']))
            block = text[start:end]
            old_split = int(trainer.get('split'))
            if old_split != change['split']:
                old = f'"split": {old_split}'
                if block.count(old) != 1:
                    raise ValueError(f'tr_{trainer["id"]} split field is not unique')
                block = block.replace(old, f'"split": {change["split"]}', 1)
            old_levels = [int(m['level']) for m in trainer['pokemon']]
            if old_levels != change['levels']:
                idx = 0
                new_levels = change['levels']

                def _replace_level(match, _new=new_levels):
                    nonlocal idx
                    if idx >= len(_new):
                        return match.group(0)
                    value = _new[idx]
                    idx += 1
                    return f'"level": {value}'

                block = re.sub(r'"level": \d+', _replace_level, block)
                if idx != len(new_levels):
                    raise ValueError(f'tr_{trainer["id"]} level rewrite counted {idx}, expected {len(new_levels)}')
            text = text[:start] + block + text[end:]
            dirty = True
            updated += 1
        if dirty:
            path.write_text(text, encoding='utf-8')
    return updated


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Audit or apply the Law 2 Normal level curve')
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    policy = load_curve_policy()
    trainers = load_normal_trainers()
    encounters = json.loads((Path(VOL2_DATA_DIR) / 'encounters.json').read_text(encoding='utf-8'))['locations']
    if args.apply:
        changes = propose_adjustments(trainers, policy)
        print(f'Applying {len(changes)} trainer curve updates')
        for tid, change in sorted(changes.items()):
            print(f"  tr_{tid}: split {change['old_split']}->{change['split']} levels {change['old_levels']}->{change['levels']}")
        apply_adjustments(changes)
        trainers = load_normal_trainers()
    errors = audit_level_curve(trainers, encounters, policy=policy)
    profiles = simulate_profiles(trainers, encounters, policy, ExpModel())
    for name, rows in profiles.items():
        print(name)
        for row in rows:
            print(
                f"  win {row['window']:2s} ({row['label']:7s}, {row['party_size']}p) "
                f"classic={row['incoming']:5.2f} share={row['share_incoming']:5.2f} "
                f"ace={row['ace']:2d} cap={row['cap']:2d} bench={row['bench_ready']:4.2f} "
                f"cap_hit={row['share_cap_hit']}/{row['fights']}"
            )
    if errors:
        print(f'{len(errors)} Law 2 issue(s):')
        for err in errors:
            print(' ', err)
        raise SystemExit(1)
    print('Law 2 curve holds')


if __name__ == '__main__':
    main()
