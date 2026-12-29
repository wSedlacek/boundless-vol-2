"""Execute the built Thumb hook up to the original party loader (optional Unicorn)."""
import json
from pathlib import Path
import subprocess
import unittest

import ndspy.narc
import ndspy.rom

try:
    import unicorn
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
except ImportError:
    unicorn = None


@unittest.skipUnless(unicorn and Path('build/nds/payload.elf').exists() and Path('build/nds/unwritten_base.nds').exists(),
                     'build Vol. II and install unicorn to exercise compiled party selection')
class ChallengeLoader(unittest.TestCase):
    def test_compiled_party_selection(self):
        names = subprocess.check_output(['llvm-nm', 'build/nds/payload.elf'], text=True)
        symbols = {fields[2]: int(fields[0], 16) for line in names.splitlines()
                   if len(fields := line.split()) == 3}
        rom = ndspy.rom.NintendoDSRom.fromFile('build/nds/unwritten_base.nds')
        tr3d = bytes(ndspy.narc.NARC(rom.getFileByName('a/0/9/2')).files[1329])
        payload = Path('build/nds/payload.bin').read_bytes()
        self.assertIn(payload, bytes(rom.arm9))
        cpu = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_THUMB)
        cpu.mem_map(0x02000000, 0x400000)
        cpu.mem_write(0x02236C80, payload)
        original = 0x02216ab8
        read_archive = 0x0204a940

        def intercept(uc, pc, size, user):
            if pc == symbols['bb2_get_difficulty_mode']:
                uc.reg_write(UC_ARM_REG_R0, mode)
            elif pc == read_archive:
                dest = uc.reg_read(UC_ARM_REG_R0)
                offset = uc.reg_read(UC_ARM_REG_R3)
                count = int.from_bytes(uc.mem_read(uc.reg_read(UC_ARM_REG_SP), 4), 'little')
                uc.mem_write(dest, tr3d[offset:offset + count] if is_unwritten_base else bytes(count))
            else:
                return
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

        cpu.hook_add(unicorn.UC_HOOK_CODE, intercept)
        rows = json.loads(Path('data/unwritten/base/trainers_routes.json').read_text())['trainers']
        for is_unwritten_base in (False, True):
            cpu.mem_write(symbols['s_tr3d_count'], b'\xff\xff')
            for mode in (0, 1, 2, 3):
                for t in rows:
                    tid = t['id']
                    expected = t['challenge']['party_id'] if is_unwritten_base and mode == 2 and t.get('challenge') else tid
                    cpu.reg_write(UC_ARM_REG_SP, 0x023ff000)
                    cpu.reg_write(UC_ARM_REG_R0, tid)
                    cpu.emu_start(symbols['c_hook_trainer_party_difficulty'] | 1, original, count=300)
                    self.assertEqual(cpu.reg_read(UC_ARM_REG_PC), original)
                    self.assertEqual(cpu.reg_read(UC_ARM_REG_R0), expected, (is_unwritten_base, mode, tid))
