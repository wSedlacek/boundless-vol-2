#!/usr/bin/env python3
"""Execute compiled save-size getters from a supported ROM and native ARM ELF.

Optional host dependencies are ndspy, pyelftools, and unicorn. Inputs remain local.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from builder.verify_rom import SUPPORTED, sha1_of
from save_image import DS_SIZES


def machine():
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM

    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x00100000, 0x03000000)
    cpu.mem_map(0x0F000000, 0x10000)
    return cpu


def getter(cpu, address):
    from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_PC

    cpu.reg_write(UC_ARM_REG_SP, 0x0F00FFF0)
    cpu.reg_write(UC_ARM_REG_LR, 0x03000001)
    cpu.reg_write(UC_ARM_REG_R0, 0)
    cpu.emu_start(address, 0x03000000, count=1000)
    if cpu.reg_read(UC_ARM_REG_PC) != 0x03000000:
        raise ValueError(f'getter at {address:#x} did not return within 1000 instructions')
    return cpu.reg_read(UC_ARM_REG_R0)


def audit(rom_path, elf_path, symbols_path):
    from elftools.elf.elffile import ELFFile
    from ndspy.codeCompression import decompress
    from ndspy.rom import NintendoDSRom

    digest = sha1_of(rom_path)
    if digest not in SUPPORTED:
        raise ValueError('requires a supported clean ROM')
    table_address = re.search(r'^SAVEDATA_INIT .* addr:(0x[0-9a-f]+)$',
                              symbols_path.read_text(), re.MULTILINE)
    if table_address is None:
        raise ValueError('SAVEDATA_INIT address missing from pinned symbols')

    native = machine()
    with elf_path.open('rb') as stream:
        elf = ELFFile(stream)
        if elf['e_machine'] != 'EM_ARM':
            raise ValueError('native executable must be an ARM ELF')
        for segment in elf.iter_segments():
            if segment['p_type'] == 'PT_LOAD':
                native.mem_write(segment['p_vaddr'], segment.data())
        symbols = elf.get_section_by_name('.symtab')
        definitions = symbols.get_symbol_by_name('SAVEDATA_INIT') if symbols else None
        if not definitions:
            raise ValueError('native ELF is missing its save table symbol')
        table = definitions[0]
        address, count = table['st_value'], table['st_size'] // 12
        names = {symbol['st_value'] & ~1: symbol.name for symbol in symbols.iter_symbols()
                 if symbol['st_info']['type'] == 'STT_FUNC'}
    if count != len(DS_SIZES):
        raise ValueError('native save table does not contain the expected 73 blocks')

    ds = machine()
    rom = NintendoDSRom.fromFile(str(rom_path))
    ds.mem_write(rom.arm9RamAddress, bytes(decompress(rom.arm9)))
    # The table has one size getter in the field overlay.
    field = rom.loadArm9Overlays({12})[12]
    ds.mem_write(field.ramAddress, bytes(field.data))

    rows = []
    for index, recorded_size in enumerate(DS_SIZES):
        native_id, native_getter, _ = struct.unpack('<III', native.mem_read(address + index * 12, 12))
        ds_id, ds_getter, _ = struct.unpack('<III', ds.mem_read(int(table_address[1], 16) + index * 12, 12))
        if native_id != index or ds_id != index:
            raise ValueError('save table IDs differ from their expected order')
        actual, expected = getter(native, native_getter), getter(ds, ds_getter)
        rows.append({'id': index, 'name': names.get(native_getter & ~1), 'native_size': actual,
                     'cartridge_size': expected, 'matches': actual == expected == recorded_size})
    return {'rom_sha1': digest, 'elf_sha256': hashlib.sha256(elf_path.read_bytes()).hexdigest(),
            'matches': all(row['matches'] for row in rows), 'blocks': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    parser.add_argument('elf', type=Path)
    parser.add_argument('--symbols', type=Path, required=True, help='pinned game ARM9 symbols.txt')
    args = parser.parse_args()
    try:
        result = audit(args.rom, args.elf, args.symbols)
    except (ImportError, OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')
    print(json.dumps(result, indent=2))
    return 0 if result['matches'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
