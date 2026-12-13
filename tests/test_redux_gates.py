#!/usr/bin/env python3
"""Permanent adversarial mutation regression suite for Boundless Black 2 Redux.

Proves that both tools/validate_redux.py and tools/verify_rom.py --with-redux
actively reject every critical/high/medium failure mode (zero false passes).
Run via: `make test-redux` or `PYTHONPATH=. python3 -m unittest tests/test_redux_gates.py -v`
"""
from __future__ import annotations

import copy
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import ndspy.narc
import ndspy.rom

import tools.redux_lib as rl
import tools.validate_redux as vr
from tools.verify_docs import verify_docs

ROOT = Path(__file__).resolve().parent.parent
BASE_ROM = ROOT / 'roms' / 'boundless_black2_enhanced.nds'
REDUX_ROM = ROOT / 'build' / 'bb2_enhanced_redux.nds'
DATA_DIR = ROOT / 'data' / 'redux'


def _mutate_rom_narc_in_place(src_rom: Path, dst_rom: Path, narc_path: str, mut_fn) -> None:
    """Mutate a NARC inside a built ROM in-place (preserving exact length, header & TWL)."""
    raw = bytearray(src_rom.read_bytes())
    r = ndspy.rom.NintendoDSRom.fromFile(str(src_rom))
    orig_bytes = r.getFileByName(narc_path)
    narc = ndspy.narc.NARC(orig_bytes)
    mut_fn(narc)
    mut_bytes = narc.save()
    assert len(mut_bytes) == len(orig_bytes), f'{narc_path} size changed {len(orig_bytes)} -> {len(mut_bytes)}'
    pos = raw.index(orig_bytes)
    raw[pos : pos + len(orig_bytes)] = mut_bytes
    dst_rom.write_bytes(raw)


_ORIG_LOAD_JSON = vr.load_json


class TestReduxGates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom = ndspy.rom.NintendoDSRom.fromFile(str(BASE_ROM))
        cls.lut = rl.BB2Lookup(cls.rom)

    def _validate_with_override(self, json_name: str, mut_fn) -> list[str]:
        obj = json.loads((DATA_DIR / json_name).read_text(encoding='utf-8'))
        mut_fn(obj)

        def fake_load(name, default=None):
            return copy.deepcopy(obj) if name == json_name else _ORIG_LOAD_JSON(name, default)

        vr.load_json = fake_load
        try:
            errs, _ = vr.validate_all(self.rom)
        finally:
            vr.load_json = _ORIG_LOAD_JSON
        return errs

    def test_01_clean_baseline_and_docs_pass(self):
        errs, stats = vr.validate_all(self.rom)
        self.assertEqual(errs, [], f'Baseline validation failed: {errs[:5]}')
        self.assertEqual(stats['rippling_distinct'], 'Surf 76/76, Rod 76/76')
        self.assertEqual(stats['boss_overrides_synced'], '55/55')
        self.assertEqual(stats['curriculum_milestones'], 17)
        self.assertEqual(verify_docs(), [])

    def test_02_zero_positive_priority_trims_offset_6(self):
        n016 = ndspy.narc.NARC(self.rom.getFileByName('a/0/1/6'))
        n018 = ndspy.narc.NARC(self.rom.getFileByName('a/0/1/8'))
        n021 = ndspy.narc.NARC(self.rom.getFileByName('a/0/2/1'))
        ls_cfg = json.loads((DATA_DIR / 'balance_learnsets.json').read_text(encoding='utf-8'))
        for ls in ls_cfg['learnsets']:
            sid = self.lut.species_id(ls['species'])
            lidx = rl.get_personal_entry_idx(n016, sid, int(ls.get('form', 0)))
            pr = n016.files[lidx]
            _, trimmed = rl.patch_learnset_detailed(
                bytes(n018.files[lidx]), ls['add_moves'], self.lut, n021=n021, mon_types=(pr[6], pr[7]),
            )
            for _lv, tmid in trimmed:
                prio = struct.unpack_from('<b', n021.files[tmid], 6)[0]
                self.assertLessEqual(prio, 0, f'{ls["species"]} trimmed +priority move {self.lut.move_names[tmid]}')

    def test_03_reject_curriculum_empty_and_all_tier3(self):
        e_empty = self._validate_with_override('curriculum.json', lambda c: c['milestones'].clear())
        self.assertTrue(any('[Law 2' in e for e in e_empty))

        def set_tier3(c):
            for s in c['milestones'][0]['intended_solutions']:
                s['tier'] = 3

        e_t3 = self._validate_with_override('curriculum.json', set_tier3)
        self.assertTrue(any('[Law 2 Tier<=2]' in e for e in e_t3))

    def test_04_reject_curriculum_dup_move_and_fictional_source(self):
        def mut(c):
            s0 = c['milestones'][0]['intended_solutions'][0]
            s0['moves'] = [s0['moves'][0], s0['moves'][0]]
            s0['source'] = 'Mars Crater (fictional)'

        errs = self._validate_with_override('curriculum.json', mut)
        self.assertTrue(any('[Law 2 Moves]' in e for e in errs))
        self.assertTrue(any('[Law 2 Source]' in e for e in errs))

    def test_05_reject_expensive_tm_sneaked_under_moves(self):
        def mut(c):
            for ms in c['milestones']:
                if ms['split'] >= 6:
                    ms['intended_solutions'].append({
                        'species': 'Tyranitar', 'tier': 1, 'source': 'Route 15',
                        'source_enc_id': 123, 'moves': ['Crunch', 'Rain Dance'],
                    })
                    break

        errs = self._validate_with_override('curriculum.json', mut)
        self.assertTrue(any('[Law 2 Move TM Price]' in e for e in errs))

    def test_06_reject_swapped_pokedex_habitats(self):
        orig_55, orig_56 = vr.HABITAT_ENC_MAP[55], vr.HABITAT_ENC_MAP[56]
        try:
            vr.HABITAT_ENC_MAP[55] = (orig_55[0], orig_55[1], orig_56[2])
            vr.HABITAT_ENC_MAP[56] = (orig_56[0], orig_56[1], orig_55[2])
            errs, _ = vr.validate_all(self.rom)
        finally:
            vr.HABITAT_ENC_MAP[55], vr.HABITAT_ENC_MAP[56] = orig_55, orig_56
        self.assertEqual(len([e for e in errs if '[Law 8i Habitat Zone Map]' in e]), 2)

    def test_07_reject_anatomy_violations_including_tail_shell_tml1(self):
        def mut(ls):
            ls['learnsets'][0]['add_moves'].append({'level': 10, 'move': 'Mach Punch'})
            ls['learnsets'].append({'species': 'Corphish', 'add_moves': [{'level': 20, 'move': 'Iron Tail'}]})
            ls['learnsets'].append({'species': 'Feraligatr', 'add_moves': [{'level': 20, 'move': 'Razor Shell'}]})
            ls['ext_tm_additions'].append({'species': 'Blastoise', 'add_tms': ['Steel Wing']})

        errs = self._validate_with_override('balance_learnsets.json', mut)
        self.assertTrue(any('Corphish' in e and '[Law 8j Anatomy]' in e for e in errs))
        self.assertTrue(any('Feraligatr' in e and '[Law 8j Anatomy]' in e for e in errs))
        self.assertTrue(any('Blastoise' in e and '[Law 8j Anatomy]' in e for e in errs))

    def test_08_reject_identical_rippling_surf(self):
        def mut(enc):
            for loc in enc['locations']:
                if 'surf' in loc.get('methods', {}) and 'rippling_surf' in loc.get('methods', {}):
                    loc['methods']['rippling_surf'] = copy.deepcopy(loc['methods']['surf'])
                    break

        errs = self._validate_with_override('encounters.json', mut)
        self.assertTrue(any('[Law 8k Rippling]' in e for e in errs))

    def test_09_reject_ai_antisynergy_and_difficulty_collapse(self):
        def mut_unova(u):
            by_id = {t['id']: t for t in u['trainers']}
            # Make Skyla Challenge identical to Normal
            by_id[769]['pokemon'] = copy.deepcopy(by_id[155]['pokemon'])
            # Inject Acrobatics + Life Orb anti-synergy
            by_id[155]['pokemon'][0]['item'] = 'Life Orb'
            by_id[155]['pokemon'][0]['moves'][0] = 'Acrobatics'

        errs = self._validate_with_override('trainers_unova.json', mut_unova)
        self.assertTrue(any('[Law 6b Difficulty]' in e for e in errs))
        self.assertTrue(any('[Law 4d AI Synergy]' in e for e in errs))

    def test_10_reject_law11_route_bloat(self):
        def mut_routes(r):
            # Inflate first route trainer to 6 mons
            t0 = r['trainers'][0]
            while len(t0['pokemon']) < 6:
                t0['pokemon'].append(copy.deepcopy(t0['pokemon'][0]))

        errs = self._validate_with_override('trainers_routes.json', mut_routes)
        self.assertTrue(any('[Law 11 Route Pacing]' in e for e in errs))

    def test_11_verify_rom_rejects_evo_zero_target_tml1_and_boss_ev_overflow(self):
        self.assertTrue(REDUX_ROM.exists(), 'Build build/bb2_enhanced_redux.nds first')
        with tempfile.TemporaryDirectory() as td:
            # a) a/0/1/9 active evo with target=0
            p1 = Path(td) / 'mut_evo0.nds'
            def mut_evo(n):
                b = bytearray(n.files[1])
                struct.pack_into('<HHH', b, 0, 4, 16, 0)
                n.files[1] = bytes(b)
            _mutate_rom_narc_in_place(REDUX_ROM, p1, 'a/0/1/9', mut_evo)
            res1 = subprocess.run([sys.executable, str(ROOT / 'tools/verify_rom.py'), '--rom', str(p1), '--with-redux'], capture_output=True, text=True)
            self.assertNotEqual(res1.returncode, 0)
            self.assertIn('zero target species', res1.stdout + res1.stderr)

            # b) a/0/2/5[1535] corrupt TML1 header
            p2 = Path(td) / 'mut_tml1.nds'
            def mut_tml(n):
                b = bytearray(n.files[1535])
                b[0:4] = b'BAD!'
                n.files[1535] = bytes(b)
            _mutate_rom_narc_in_place(REDUX_ROM, p2, 'a/0/2/5', mut_tml)
            res2 = subprocess.run([sys.executable, str(ROOT / 'tools/verify_rom.py'), '--rom', str(p2), '--with-redux'], capture_output=True, text=True)
            self.assertNotEqual(res2.returncode, 0)
            self.assertIn('TML1 corrupt header', res2.stdout + res2.stderr)

            # c) a/0/9/2[1296] boss EV sum > 510
            p3 = Path(td) / 'mut_bossev.nds'
            def mut_boss(n):
                b = bytearray(n.files[1296])
                b[8:14] = bytes([252, 252, 252, 0, 0, 0])  # sum = 756 > 510!
                n.files[1296] = bytes(b)
            _mutate_rom_narc_in_place(REDUX_ROM, p3, 'a/0/9/2', mut_boss)
            res3 = subprocess.run([sys.executable, str(ROOT / 'tools/verify_rom.py'), '--rom', str(p3), '--with-redux'], capture_output=True, text=True)
            self.assertNotEqual(res3.returncode, 0)
            self.assertIn('invalid EVs', res3.stdout + res3.stderr)


if __name__ == '__main__':
    unittest.main()
