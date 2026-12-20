"""Run the built Thumb hooks with deterministic game services. Requires unicorn 2."""
import os
from pathlib import Path
import struct
import subprocess

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
from tools.nds.patch_features import PAYLOAD_ADDR


def main():
    nm = subprocess.check_output([os.getenv('LLVM_NM', 'llvm-nm'), 'build/nds/payload.elf'], text=True)
    symbols = {name: int(addr, 16) for addr, _, name in
               (line.split() for line in nm.splitlines() if len(line.split()) == 3)}
    cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    cpu.mem_map(0x02000000, 0x400000)
    cpu.mem_write(PAYLOAD_ADDR, Path('build/nds/payload.bin').read_bytes())
    mon, gain, work, end = 0x02300000, 0x02300200, 0x02300300, 0x02301000
    cpu.mem_write(0x0209A338, struct.pack('<I', mon))
    cpu.mem_write(symbols['s_tr3d_count'], struct.pack('<H', 1272))
    flags = set()
    # Mock save and battle engine calls only. Use a cubic growth curve.
    services = {
        0x020104A4: lambda: mon, 0x02010528: lambda: mode, 0x0200A5E4: lambda: mon,
        0x020191AC: lambda: int(cpu.reg_read(UC_ARM_REG_R1) in flags),
        0x02019294: lambda: work if cpu.reg_read(UC_ARM_REG_R1) == 0x5182 else 0,
        0x02215714: lambda: base, 0x021BB1B4: lambda: level,
        0x0201D5B4: lambda: cpu.reg_read(UC_ARM_REG_R0 + 2) ** 3,
    }

    def service(uc, addr, size, _):
        uc.reg_write(UC_ARM_REG_R0, services[addr]())
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    for addr in services:
        cpu.hook_add(UC_HOOK_CODE, service, begin=addr, end=addr)

    def call(name, *args):
        for i, arg in enumerate(args):
            cpu.reg_write(UC_ARM_REG_R0 + i, arg)
        cpu.reg_write(UC_ARM_REG_LR, end | 1)
        cpu.reg_write(UC_ARM_REG_SP, 0x023FF000)
        cpu.emu_start(symbols['c_hook_' + name] | 1, end, count=10000)
        assert cpu.reg_read(UC_ARM_REG_PC) == end
        return cpu.reg_read(UC_ARM_REG_R0)

    cases = 0
    for mode in range(3):
        flags.clear()
        cpu.mem_write(work, b'\0\0')
        for step, (base, normal) in enumerate(zip(
                [15, 21, 28, 34, 38, 45, 53, 58] + [74]*14,
                [13, 18, 24, 30, 35, 41, 47, 52, 57, 62, 66, 68, 70, 72, 74, 76, 78, 80, 87, 90, 95, 100])):
            if step in (9, 10, 20, 21):
                flags.add({9: 0x375, 10: 0x960, 20: 0x352B, 21: 0xAFA}[step])
            if 11 <= step <= 18:
                flags.add(0x3F62 + step - 11)
            if step == 19:
                cpu.mem_write(work, b'\1\0')
            # Normal and Challenge share the exact same Edge EXP level cap; Easy has caps OFF.
            cap = 0 if not mode else normal
            got = call('get_difficulty_level_cap')
            assert got == cap, (mode, step, got, cap)
            edge = (min(cap or 50, 99) + 1)**3 - 1
            for delta in (-10, -1, 0, 1):
                level = min(100, (cap or 50) + int(delta > 0))
                cur = edge + delta
                cpu.mem_write(mon + 8, struct.pack('<IH', cur, 1))
                cpu.mem_write(gain, struct.pack('<I', 5))
                active = 0 < cap < 100
                ret = call('clamp_battle_exp_edge', mon, 0, gain)
                assert ret == (100 if active and delta >= 0 else level)
                if ret != 100:
                    assert struct.unpack('<I', cpu.mem_read(gain, 4))[0] == (min(5, -delta) if active else 5)
                target = call('clamp_exp_at_level_edge', 1, 0, 100, mon)
                assert target == (max(cur, edge) if active else 100**3)
                cases += 1
    print(f'{cases} ARM EXP boundary cases passed across 3 modes and 22 milestones')


if __name__ == '__main__':
    main()
