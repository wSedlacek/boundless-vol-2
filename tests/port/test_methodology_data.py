"""Map references must identify battle opponents, even in multi-trainer scripts."""
import struct
import unittest

from tools.guide.methodology_data import field_references


class FieldReferencesTest(unittest.TestCase):
    def test_only_follows_map_entries_and_live_branches(self):
        # Entry 1's relative pointer starts with the battle opcode. Entry 2
        # halts before a battle, and entry 3 has no map interaction.
        bank = bytearray(137)
        struct.pack_into('<3IH', bank, 0, 133, 137, 143, 0xFD13)
        bank.extend(struct.pack('<4H', 0x85, 835, 836, 0))
        bank.extend(struct.pack('<5H', 2, 0x85, 136, 238, 0))
        bank.extend(struct.pack('<5H', 0x85, 844, 845, 0, 2))
        zones = bytearray(48)
        struct.pack_into('<H', zones, 8, 1)
        actors = bytearray(8 + 36 * 2)
        actors[5] = 2
        struct.pack_into('<H', actors, 18, 1)
        struct.pack_into('<H', actors, 54, 2)
        _, _, opponents = field_references(zones, [actors], [bank, b''])
        self.assertEqual(opponents, {835, 836})

    def test_tag_ally_is_not_an_opponent(self):
        bank = struct.pack('<I7H', 2, 0xFD13, 0x86, 34, 846, 847, 0, 2)
        zones = bytearray(48)
        struct.pack_into('<H', zones, 8, 1)
        actors = bytearray(44)
        actors[5] = 1
        struct.pack_into('<H', actors, 18, 1)
        _, _, opponents = field_references(zones, [actors], [bank, b''])
        self.assertEqual(opponents, {846, 847})

    def test_overwritten_opponent_and_branch_join(self):
        from tools.guide.render_all_maps import analyze_script_entry, load_op_fmts

        start = struct.pack('<I4H', 2, 0xFD13, 0x2A, 0x8000, 123)
        replace = struct.pack('<3H', 0x2A, 0x8000, 456)
        battle = struct.pack('<5H', 0x85, 0x8000, 0, 0, 2)
        branch = struct.pack('<HBI', 0x1F, 1, len(replace))
        for jump, expected in [(b'', {456}), (branch, {123, 456})]:
            result = analyze_script_entry(start + jump + replace + battle, 1, load_op_fmts(), 0, 0)
            self.assertEqual(set(result['trainers']), expected)

    def test_priority_counts_rom_aliases_once_per_member(self):
        from tools.guide.methodology_data import metrics

        party = [{'moves': moves} for moves in [['ExtremeSpeed', 'Protect'], ['FirstImpression'], ['ExtremeSpeed'], []]]
        self.assertEqual(metrics([party], False)[4], 75)
