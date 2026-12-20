"""ROM-free regression tests for Layer 1 3DS-to-NDS backports."""
from pathlib import Path
import unittest

from tools.nds.patch_features import LAYER1_FEATURES, collect_hooks

ROOT = Path(__file__).resolve().parents[2]


class Layer1BackportsTests(unittest.TestCase):
    def test_move_relearner_heap_trim_registered(self):
        hooks = collect_hooks(LAYER1_FEATURES)
        ov258 = [
            p for p in hooks["ov_bytes"]
            if p[0] == 258 and p[1] == 0x021998C4
        ]
        self.assertEqual(len(ov258), 1)
        _, _, orig, patched, _ = ov258[0]
        self.assertEqual(orig, b"\x7f\x22")
        self.assertEqual(patched, b"\x50\x22")

    def test_default_qwerty_keyboard_patches_registered(self):
        hooks = collect_hooks(LAYER1_FEATURES)
        arm9 = [
            (addr, orig, patched)
            for addr, orig, patched, _ in hooks["arm9_bytes"]
            if addr == 0x0200C858
        ]
        self.assertEqual(arm9, [(0x0200C858, b"\x00\x21", b"\x03\x21")])

        ov280 = [
            (ov, addr, orig, patched)
            for ov, addr, orig, patched, _ in hooks["ov_bytes"]
            if ov == 280 and addr == 0x021D96F8
        ]
        self.assertEqual(
            ov280,
            [(280, 0x021D96F8, b"\xa8\x6a\x00\x28\x15\xd0", b"\x03\x20\x06\x90\x15\xe0")],
        )

    def test_quick_save_is_always_on_and_removed_from_options(self):
        quick_save = (ROOT / "nds/payload/quick_save.c").read_text()
        self.assertNotIn("is_quick_save_enabled", quick_save)
        self.assertNotIn("BB2_CFG0_QUICK_SAVE_BIT", quick_save)

        options = (ROOT / "nds/overlays/ov140_options.c").read_text()
        self.assertNotIn("0xFAu", options)
        self.assertNotIn("BB2_CFG0_QUICK_SAVE_BIT", options)
        self.assertNotIn('"QUICK SAVE"', options)

    def test_battle_info_type_badges_only_gate_on_mon_shown(self):
        battle_info = (ROOT / "nds/payload/battle_info.c").read_text()
        self.assertNotIn("0x20000008u", battle_info)
        self.assertIn("(flags & 0x00000008u) == 0u", battle_info)

    def test_select_quick_menu_accessible_before_starter(self):
        overworld_qol = (ROOT / "nds/payload/overworld_qol.c").read_text()
        fn_start = overworld_qol.index("c_hook_portable_pc_check_select(")
        fn_end = overworld_qol.index("\n}\n", fn_start)
        fn_body = overworld_qol[fn_start:fn_end]
        self.assertNotIn("B2_PokeParty_GetPkmCount", fn_body)
        self.assertIn("B2_OV12_EventScriptCall_Create(gameSys, 10091u", fn_body)


if __name__ == "__main__":
    unittest.main()
