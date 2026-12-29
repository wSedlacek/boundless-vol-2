"""Install the Vol. II-only ability payload into existing, unused ARM9 space."""
from pathlib import Path
import struct
import subprocess

from tools.nds.build_patch import (
    _find_llvm_nm, extract_autoloads, encode_thumb_bl, encode_thumb_safe_jump,
)
from tools.nds.patch_features import FeaturePatch, PAYLOAD_ADDR, OW_NEW_AL6_BASE

ABILITY_PAYLOAD_ADDR = 0x0223F880
ABILITY_PAYLOAD_LIMIT = 0x0223FC80
ABILITY_BINARY = Path('build/nds/unwritten_abilities.bin')
ABILITY_ELF = Path('build/nds/unwritten_abilities.elf')

VOL2_ABILITY_FEATURE = FeaturePatch(
    id='unwritten_abilities', name='Vol. II Ability Rules',
    source='nds/overlays/unwritten_abilities.c + nds/overlays/unwritten_abilities_native.c',
    ov_entry_hooks=((167, 0x021BE4D4, 'Vol2Ability_Pinch', 'f8b5061c'),),
    ov_bl_hooks=(
        (167, 0x021B4B06, 'Vol2Ability_Trapping', 0x01FFFAF0),
        (167, 0x021C2382, 'Vol2Ability_Harvest', 0x02026BF4),
    ),
    ov_ptr_hooks=(
        (167, 0x021D8134, 'Vol2Ability_HeatproofEvents', 0x021C00C5),
        (167, 0x021D7FAC, 'Vol2Ability_RivalryEvents', 0x021BE905),
        (167, 0x021D81FC, 'Vol2Ability_TruantEvents', 0x021C0621),
        (167, 0x021D82CC, 'Vol2Ability_HeavyMetalEvents', 0x021C2405),
        (167, 0x021D82D4, 'Vol2Ability_LightMetalEvents', 0x021C242D),
        (167, 0x021D8274, 'Vol2Ability_PickupEvents', 0x021C13F5),
    ),
    ov_byte_patches=(
        (167, 0x021BE96C, bytes.fromhex('3313'), bytes.fromhex('cd14'), 'Vol. II Iron Fist Q12 1.3x'),
        (167, 0x021C1DD2, bytes.fromhex('0321'), bytes.fromhex('0421'), 'Vol. II Regenerator divisor 4'),
    ),
)

ABILITY_DESCRIPTIONS = {
    50: 'Cannot be trapped; sure wild getaway.',
    53: 'Recovers its used item when switching out.',
    54: 'Must rest between attacks; can use status moves.',
    65: 'Boosts Grass moves, especially in a pinch.',
    66: 'Boosts Fire moves, especially in a pinch.',
    67: 'Boosts Water moves, especially in a pinch.',
    68: 'Boosts Bug moves, especially in a pinch.',
    79: 'Boosts moves against a foe sharing a type.',
    85: 'Weakens Fire moves and prevents burns.',
    89: 'Boosts punching moves by 30 percent.',
    134: 'Doubles weight; boosts Defense but lowers Speed.',
    135: 'Halves weight; boosts Speed but lowers Defense.',
    139: 'May restore a used Berry or Herb.',
    144: 'Restores a quarter of its HP when withdrawn.',
}


def load_ability_symbols():
    output = subprocess.check_output([_find_llvm_nm(), '-n', str(ABILITY_ELF)], text=True)
    symbols = {}
    for line in output.splitlines():
        parts = line.split()
        # llvm-nm: "ADDR TYPE NAME" or "ADDR SIZE TYPE NAME"
        if len(parts) == 3 and parts[1] in 'tTdDbBrR':
            symbols[parts[2]] = int(parts[0], 16)
        elif len(parts) == 4 and parts[2] in 'tTdDbBrR':
            symbols[parts[3]] = int(parts[0], 16)
    required = (
        'Vol2Ability_Pinch', 'Vol2Ability_Trapping', 'Vol2Ability_Harvest',
        'Vol2Ability_HeatproofEvents', 'Vol2Ability_RivalryEvents',
        'Vol2Ability_TruantEvents', 'Vol2Ability_HeavyMetalEvents',
        'Vol2Ability_LightMetalEvents', 'Vol2Ability_PickupEvents',
    )
    missing = [name for name in required if name not in symbols]
    if missing:
        raise AssertionError(f'Vol. II ability ELF is missing required symbols: {missing}')
    return symbols


def ability_payload():
    if not ABILITY_BINARY.is_file():
        raise FileNotFoundError('Build the Vol. II ability payload with make unwritten-abilities first')
    raw = ABILITY_BINARY.read_bytes()
    assert 0 < len(raw) <= ABILITY_PAYLOAD_LIMIT - ABILITY_PAYLOAD_ADDR
    return raw


def ability_slot(arm9, base):
    _, fields, segments = extract_autoloads(bytes(arm9), base)
    position = fields[2] - base
    for address, data, _, _ in segments:
        if address == PAYLOAD_ADDR:
            assert address <= ABILITY_PAYLOAD_ADDR < ABILITY_PAYLOAD_LIMIT == OW_NEW_AL6_BASE
            offset = ABILITY_PAYLOAD_ADDR - address
            end = ABILITY_PAYLOAD_LIMIT - address
            assert len(data) >= end
            return position + offset, bytes(data[offset:end])
        position += len(data)
    raise AssertionError('Missing native payload autoload segment')


def install_ability_rules(rom):
    from tools.nds.build_patch import decode_thumb_bl
    from tools.nds.patch_features import LAYER1_FEATURES, validate_feature_registry
    syms = load_ability_symbols()
    # Check combined hook sites without requiring Layer 1 symbols in this module.
    validate_feature_registry(LAYER1_FEATURES + (VOL2_ABILITY_FEATURE,))
    raw = ability_payload()
    offset, existing = ability_slot(rom.arm9, rom.arm9RamAddress)
    assert not any(existing), 'Vol. II ability slot is occupied in the supplied Layer 1 ROM'
    arm9 = bytearray(rom.arm9)
    arm9[offset:offset + len(raw)] = raw
    rom.arm9 = bytes(arm9)

    _, ram, size, _, _, _, fid, flags = struct.unpack_from('<8I', rom.arm9OverlayTable, 167 * 32)
    assert flags >> 24 & 1 == 0, 'Layer 1 OV 167 must already be decompressed'
    overlay = bytearray(rom.files[fid])
    assert len(overlay) == size
    for _, address, symbol, prefix in VOL2_ABILITY_FEATURE.ov_entry_hooks:
        index = address - ram
        assert overlay[index:index + 4].hex() == prefix
        overlay[index:index + 16] = encode_thumb_safe_jump(address, syms[symbol])
    for _, address, symbol, expected in VOL2_ABILITY_FEATURE.ov_bl_hooks:
        index = address - ram
        assert decode_thumb_bl(address, overlay[index:index + 4]) == expected
        overlay[index:index + 4] = encode_thumb_bl(address, syms[symbol])
    for _, address, symbol, expected in VOL2_ABILITY_FEATURE.ov_ptr_hooks:
        index = address - ram
        assert struct.unpack_from('<I', overlay, index)[0] == expected
        struct.pack_into('<I', overlay, index, syms[symbol] | 1)
    for _, address, expected, replacement, _ in VOL2_ABILITY_FEATURE.ov_byte_patches:
        index = address - ram
        assert overlay[index:index + len(expected)] == expected
        overlay[index:index + len(replacement)] = replacement
    rom.files[fid] = bytes(overlay)
    print(f'  Installed Unwritten ability rules: {len(raw)} B @ {ABILITY_PAYLOAD_ADDR:#x}, OV 167 hooks only')


def verify_ability_slot(rom, enabled):
    _, actual = ability_slot(rom.arm9, rom.arm9RamAddress)
    expected = ability_payload() if enabled else b''
    assert actual == expected.ljust(len(actual), b'\0'), 'Vol. II ability payload/isolation mismatch'
    print('[PASS] Unwritten ability code present' if enabled else '[PASS] Vol. I contains no Unwritten ability code')
