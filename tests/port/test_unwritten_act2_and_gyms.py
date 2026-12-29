"""Unit & ROM-verification tests for Unwritten Act II scenes and 24 Gym Leader beats."""
from __future__ import annotations

import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.unwritten.base_lib import decode_gen5_text, patch_gen5_dialogue_table  # noqa: E402
from tools.unwritten.story_act2_and_gyms import (  # noqa: E402
    ACT2_SCENE_PATCHES,
    ALL_ACT2_AND_GYM_PATCHES,
    ALL_DIALOGUE_STRINGS,
    BW1_GYM_PATCHES,
    BW2_GYM_PATCHES,
    JOHTO_GYM_PATCHES,
    MAX_GEN5_LINE_CHARS,
    S2_01A_WEATHER_GLITCH_PATTERNS,
    apply_act2_and_gym_story_patches,
    split_gen5_lines,
    validate_all_act2_and_gym_dialogue,
    validate_dialogue_line_budget,
    validate_s2_01a_grounded_rules,
    validate_voiceless_protagonist_rules,
)


def _make_text_bank(strings: list[str]) -> bytes:
    """Build a valid single-section Gen 5 text bank (`a/0/0/3`) from plain strings."""
    n = len(strings)
    sec_sz = 4 + n * 8 + n * 2
    hdr = struct.pack("<HHIII", 1, n, sec_sz, 0, 16) + struct.pack("<I", sec_sz)
    tbl = bytearray()
    data = bytearray()
    cur = 4 + n * 8
    for i in range(n):
        tbl.extend(struct.pack("<IHH", cur, 1, 0))
        key = ((i + 3) * 0x2983) & 0xFFFF
        data.extend(struct.pack("<H", 0xFFFF ^ key))
        cur += 2
    raw = hdr + bytes(tbl) + bytes(data)
    return patch_gen5_dialogue_table(raw, dict(enumerate(strings)))


def _plain(text: str) -> str:
    return text.replace("[PAGE]", "").replace("[SCROLL]", "").replace("[WAIT]", "").replace("\n", " ")


def _make_synthetic_banks() -> tuple[list[bytes], list[bytes], list[bytes], list[bytes]]:
    """Create minimal valid mock BW2/BW1 script and text NARC lists covering every target."""
    max_v2_txt = max(s.text_bank for s in ALL_ACT2_AND_GYM_PATCHES if s.era == "bw2")
    max_v2_scr = max(s.script_id for s in ALL_ACT2_AND_GYM_PATCHES if s.era == "bw2")
    max_b1_txt = max(s.text_bank for s in ALL_ACT2_AND_GYM_PATCHES if s.era == "bw1")
    max_b1_scr = max(s.script_id for s in ALL_ACT2_AND_GYM_PATCHES if s.era == "bw1")

    vol2_texts: list[bytes] = [b""] * (max_v2_txt + 1)
    vol2_scripts: list[bytes] = [b""] * (max_v2_scr + 1)
    bw1_texts: list[bytes] = [b""] * (max_b1_txt + 1)
    bw1_scripts: list[bytes] = [b""] * (max_b1_scr + 1)

    max_msg_by_bank: dict[tuple[str, int], int] = {}
    for spec in ALL_ACT2_AND_GYM_PATCHES:
        key = (spec.era, spec.text_bank)
        max_msg_by_bank[key] = max(max_msg_by_bank.get(key, -1), spec.msg_id)
        if spec.era == "bw1":
            bw1_scripts[spec.script_id] = b"\x02\x00\x00\x00"
        else:
            vol2_scripts[spec.script_id] = b"\x02\x00\x00\x00"

    for (era, bank_id), max_mid in max_msg_by_bank.items():
        count = max_mid + 3  # include untouched neighbors before/after target indices
        blob = _make_text_bank([f"Vanilla {era} b{bank_id} m{i}" for i in range(count)])
        if era == "bw1":
            bw1_texts[bank_id] = blob
        else:
            vol2_texts[bank_id] = blob

    return vol2_scripts, vol2_texts, bw1_scripts, bw1_texts


class TestDialogueConstraintsAndCoverage(unittest.TestCase):
    def test_all_dialogue_fits_34_char_gen5_line_budget(self):
        self.assertEqual(len(ALL_DIALOGUE_STRINGS), len(ALL_ACT2_AND_GYM_PATCHES))
        for name, text in ALL_DIALOGUE_STRINGS:
            validate_dialogue_line_budget(text, name)
            for line in split_gen5_lines(text):
                self.assertLessEqual(
                    len(line),
                    MAX_GEN5_LINE_CHARS,
                    f"{name} exceeds 34 chars ({len(line)}): {line!r}",
                )

    def test_voiceless_protagonist_and_no_silence_acknowledgment(self):
        extra_banned = (
            "silent",
            "silence",
            "wordless",
            "speechless",
            "mute",
            "didn't say a word",
            "doesn't talk",
            "never speaks",
            "without a word",
            "not a word",
            "hilbert:",
            "rosa:",
        )
        for name, text in ALL_DIALOGUE_STRINGS:
            validate_voiceless_protagonist_rules(text, name)
            lower = text.lower()
            for phrase in extra_banned:
                self.assertNotIn(phrase, lower, f"Disallowed phrase {phrase!r} found in {name}")

    def test_s2_01a_purely_grounded_with_zero_weather_glitches(self):
        s2_01a_specs = [s for s in ACT2_SCENE_PATCHES if s.scene_or_gym == "S2-01A"]
        self.assertGreaterEqual(len(s2_01a_specs), 2)
        for spec in s2_01a_specs:
            validate_s2_01a_grounded_rules(spec.text, spec.key)
            for pat in S2_01A_WEATHER_GLITCH_PATTERNS:
                self.assertIsNone(pat.search(spec.text), f"Weather glitch term in {spec.key}")
            self.assertIn("Purrloin", spec.text)

    def test_all_dialogue_free_of_ai_tells(self):
        banned = (
            "delve", "underscore", "showcase", "pivotal", "intricate", "meticulous",
            "realm", "tapestry", "testament", "boast", "garnered", "notably",
            "comprehensive", "multifaceted", "nuanced", "seamless", "leverage",
            "foster", "elevate", "embark", "navigate", "landscape", "palpable",
            "vibrant", "robust", "holistic", "poised", "resonate", "crucial",
            "harness", "the way",
        )
        for name, blob in ALL_DIALOGUE_STRINGS:
            lower = blob.lower()
            for word in banned:
                self.assertIsNone(
                    re.search(rf"\b{re.escape(word)}\b", lower),
                    f"AI tell {word!r} found in {name}",
                )
            self.assertNotIn(", yet ", lower, f"Crutch ', yet ' found in {name}")
            for dash in ("--", "\u2014", "\u2013"):
                self.assertNotIn(dash, blob, f"Banned dash {dash!r} found in {name}")

    def test_johto_gyms_remove_pre_league_unova_champion_anachronism(self):
        for spec in JOHTO_GYM_PATCHES:
            self.assertNotIn(
                "champion",
                spec.text.lower(),
                f"Johto Act III gym beat {spec.key} should not treat Rosa as Unova Champion",
            )

    def test_exact_coverage_of_4_act2_scenes_and_24_gym_leaders(self):
        validate_all_act2_and_gym_dialogue()

        act2_scenes = {s.scene_or_gym for s in ACT2_SCENE_PATCHES}
        self.assertEqual(act2_scenes, {"S2-01A", "S2-03A", "S2-03B", "S2-03C"})

        bw1_gyms = {s.scene_or_gym for s in BW1_GYM_PATCHES}
        self.assertEqual(bw1_gyms, {f"BW1_G{i}" for i in range(1, 9)})
        # Striaton Gym covers all three brothers (Chili, Cress, Cilan)
        striaton_speakers = {s.speaker for s in BW1_GYM_PATCHES if s.scene_or_gym == "BW1_G1"}
        self.assertEqual(striaton_speakers, {"Chili", "Cress", "Cilan"})

        bw2_gyms = {s.scene_or_gym for s in BW2_GYM_PATCHES}
        self.assertEqual(bw2_gyms, {f"BW2_G{i}" for i in range(1, 9)})

        johto_gyms = {s.scene_or_gym for s in JOHTO_GYM_PATCHES}
        self.assertEqual(johto_gyms, {f"JOHTO_G{i}" for i in range(1, 9)})
        # Every Johto Gym updates both pre-battle and post-battle beats
        for i in range(1, 9):
            gym_entries = [s for s in JOHTO_GYM_PATCHES if s.scene_or_gym == f"JOHTO_G{i}"]
            self.assertEqual(len(gym_entries), 3, f"Expected pre+victory+post beats for JOHTO_G{i}")

    def test_zero_overlap_with_story_scripts_and_aspertia_targets(self):
        # Reserved in-place indices owned by tools/unwritten/story_scripts.py and tools/unwritten/aspertia.py
        reserved = {
            ("bw1", 69, 7),    # F03 Nimbasa Ferris Wheel
            ("bw1", 112, 27),  # F02 Mistralton N
            ("bw2", 169, 48),  # S2-01 Aspertia Overlook Bianca Pokédex
            ("bw2", 171, 11),  # F05 Aspertia Gym Cheren
            ("bw2", 525, 9),   # F06 Route 4 Colress
            ("bw2", 793, 28),  # Ilex Forest Shrine inscription
            ("bw2", 793, 29),  # Ilex Forest Shrine Celebi
        }
        ours = {(s.era, s.text_bank, s.msg_id) for s in ALL_ACT2_AND_GYM_PATCHES}
        self.assertEqual(len(ours), len(ALL_ACT2_AND_GYM_PATCHES))
        self.assertEqual(ours & reserved, set())

    def test_key_story_lines_present_in_act2_scenes_and_gyms(self):
        by_key = {s.key: s.text for s in ALL_ACT2_AND_GYM_PATCHES}
        self.assertIn("stolen\nSewaddle", by_key["S2_03A_old_plasma_sewaddle"])
        self.assertIn("he should have known", by_key["S2_03A_rood_n_accountability"])
        self.assertIn("I'm the Champion now,", by_key["S2_03B_opelucid_iris_steps_up"])
        self.assertIn("were\nscreaming", by_key["S2_03C_frigate_colress_measure"])
        self.assertIn("instruments could measure", by_key["S2_03C_frigate_colress_measure"])
        self.assertIn("only made them[SCROLL]weaker", by_key["S2_03C_frigate_colress_measure"])
        self.assertIn("Can't freeze water that keeps", by_key["BW2_G8_humilau_marlon"])
        self.assertFalse(by_key["BW2_G8_humilau_marlon"].startswith("Marlon:"))

    def test_validators_reject_invalid_inputs(self):
        with self.assertRaises(ValueError):
            validate_dialogue_line_budget("A" * 35, "too_long")
        with self.assertRaises(ValueError):
            validate_voiceless_protagonist_rules("Hilbert: Hello!", "hilbert_speaks")
        with self.assertRaises(ValueError):
            validate_voiceless_protagonist_rules("You stood completely silent.", "silent_ack")
        with self.assertRaises(ValueError):
            validate_s2_01a_grounded_rules("It's snowing in summer!", "weather_glitch")


class TestPatchingRoundTripAndSafety(unittest.TestCase):
    def test_mock_patch_round_trip_preserves_neighbors_and_is_idempotent(self):
        v2_scr, v2_txt, b1_scr, b1_txt = _make_synthetic_banks()
        orig_v2_decoded = {i: decode_gen5_text(b) for i, b in enumerate(v2_txt) if b}
        orig_b1_decoded = {i: decode_gen5_text(b) for i, b in enumerate(b1_txt) if b}

        report = apply_act2_and_gym_story_patches(v2_scr, v2_txt, b1_scr, b1_txt)
        self.assertEqual(report["total_act2_scenes"], 4)
        self.assertEqual(report["total_gym_leaders"], 24)
        self.assertEqual(report["total_entries_patched"], len(ALL_ACT2_AND_GYM_PATCHES))
        self.assertEqual(report["bw1_gyms"]["gyms_patched"], 8)
        self.assertEqual(report["bw2_gyms"]["gyms_patched"], 8)
        self.assertEqual(report["johto_gyms"]["gyms_patched"], 8)

        patched_by_bank: dict[tuple[str, int], dict[int, str]] = {}
        for spec in ALL_ACT2_AND_GYM_PATCHES:
            patched_by_bank.setdefault((spec.era, spec.text_bank), {})[spec.msg_id] = _plain(spec.text)

        for (era, bank_id), expected_map in patched_by_bank.items():
            raw = b1_txt[bank_id] if era == "bw1" else v2_txt[bank_id]
            orig = orig_b1_decoded[bank_id] if era == "bw1" else orig_v2_decoded[bank_id]
            decoded = decode_gen5_text(raw)
            self.assertEqual(len(decoded), len(orig))
            for idx, line in enumerate(decoded):
                if idx in expected_map:
                    self.assertEqual(line, expected_map[idx], f"Mismatch at {era} txt={bank_id}[{idx}]")
                else:
                    self.assertEqual(line, orig[idx], f"Untouched line mutated at {era} txt={bank_id}[{idx}]")

        # Idempotence: applying a second time produces identical bytes
        snap_v2 = list(v2_txt)
        snap_b1 = list(b1_txt)
        report2 = apply_act2_and_gym_story_patches(v2_scr, v2_txt, b1_scr, b1_txt)
        self.assertEqual(report2["total_entries_patched"], report["total_entries_patched"])
        self.assertEqual(v2_txt, snap_v2)
        self.assertEqual(b1_txt, snap_b1)

    def test_fail_fast_on_missing_bank_or_oob_msg_id_or_missing_script(self):
        v2_scr, v2_txt, b1_scr, b1_txt = _make_synthetic_banks()
        v2_txt[174] = b""
        with self.assertRaises(ValueError):
            apply_act2_and_gym_story_patches(v2_scr, v2_txt, b1_scr, b1_txt)

        v2_scr, v2_txt, b1_scr, b1_txt = _make_synthetic_banks()
        b1_txt[12] = _make_text_bank(["only_one_entry"])
        with self.assertRaises(ValueError):
            apply_act2_and_gym_story_patches(v2_scr, v2_txt, b1_scr, b1_txt)

        v2_scr, v2_txt, b1_scr, b1_txt = _make_synthetic_banks()
        v2_scr[1110] = b""
        with self.assertRaises(ValueError):
            apply_act2_and_gym_story_patches(v2_scr, v2_txt, b1_scr, b1_txt)


class TestRealRomVerification(unittest.TestCase):
    def test_all_43_targets_verified_against_real_roms(self):
        from tools.workspace import find_boundless_black2, find_vanilla_black1, unwritten_base_rom

        vol2_path: Path | None = None
        try:
            vol2_path = unwritten_base_rom(local_3d_bgs=False)
        except FileNotFoundError:
            vol2_path = find_boundless_black2()
        bw1_path = find_vanilla_black1()
        if vol2_path is None or bw1_path is None:
            self.skipTest("Local Vol. II / BW1 ROMs not present in workspace")

        import ndspy.narc
        import ndspy.rom

        v2 = ndspy.rom.NintendoDSRom.fromFile(str(vol2_path))
        b1 = ndspy.rom.NintendoDSRom.fromFile(str(bw1_path))

        vol2_scripts = list(ndspy.narc.NARC(v2.getFileByName("a/0/5/6")).files)
        vol2_texts = list(ndspy.narc.NARC(v2.getFileByName("a/0/0/3")).files)
        bw1_scripts = list(ndspy.narc.NARC(b1.getFileByName("a/0/5/7")).files)
        bw1_texts = list(ndspy.narc.NARC(b1.getFileByName("a/0/0/3")).files)

        # Verify every vanilla target has zero dynamic [VAR] tags and matches trailing [PAGE]
        def _inspect_raw_entry(raw: bytes, idx: int) -> tuple[bool, bool]:
            _, str_cnt, _, _, sec_off = struct.unpack_from("<HHIII", raw, 0)
            self.assertLess(idx, str_cnt)
            off, length, _ = struct.unpack_from("<IHH", raw, sec_off + 4 + idx * 8)
            words = struct.unpack_from(f"<{length}H", raw, sec_off + off)
            key = (0x2983 * (idx + 3)) & 0xFFFF
            dec = []
            for w in words:
                dec.append(w ^ key)
                key = ((key << 3) | (key >> 13)) & 0xFFFF
            has_var = False
            last_is_page = False
            j = 0
            while j < len(dec):
                c = dec[j]
                if c == 0xFFFF:
                    break
                if c == 0xF000:
                    tag = dec[j + 1] if j + 1 < len(dec) else 0
                    argc = dec[j + 2] if j + 2 < len(dec) else 0
                    if tag == 0xBE01:
                        last_is_page = True
                    elif tag == 0xBE00:
                        last_is_page = False
                    else:
                        has_var = True
                        last_is_page = False
                    j += 3 + argc
                else:
                    last_is_page = False
                    j += 1
            return has_var, last_is_page

        for spec in ALL_ACT2_AND_GYM_PATCHES:
            banks = bw1_texts if spec.era == "bw1" else vol2_texts
            scripts = bw1_scripts if spec.era == "bw1" else vol2_scripts
            has_var, trailing_page = _inspect_raw_entry(banks[spec.text_bank], spec.msg_id)
            self.assertFalse(has_var, f"Vanilla target {spec.key} has dynamic [VAR] code")
            self.assertEqual(
                trailing_page,
                spec.trailing_page,
                f"Trailing [PAGE] mismatch on {spec.key}",
            )
            # Confirm script actively references msg_id
            scr = scripts[spec.script_id]
            needles = (
                struct.pack("<HH", 0x0400, spec.msg_id),
                struct.pack("<HH", 0x0034, spec.msg_id),
                struct.pack("<HH", 0x0038, spec.msg_id),
                struct.pack("<HH", 0x0039, spec.msg_id),
                struct.pack("<HH", 0x0040, spec.msg_id),
                struct.pack("<HH", 0x0043, spec.msg_id),
            )
            self.assertTrue(
                any(n in scr for n in needles),
                f"{spec.key}: msg_id {spec.msg_id} not referenced in {spec.era} scr={spec.script_id}",
            )

        report = apply_act2_and_gym_story_patches(vol2_scripts, vol2_texts, bw1_scripts, bw1_texts)
        self.assertEqual(report["total_act2_scenes"], 4)
        self.assertEqual(report["total_gym_leaders"], 24)
        self.assertEqual(report["total_entries_patched"], len(ALL_ACT2_AND_GYM_PATCHES))

        decoded_cache: dict[tuple[str, int], list[str]] = {}
        for spec in ALL_ACT2_AND_GYM_PATCHES:
            key = (spec.era, spec.text_bank)
            if key not in decoded_cache:
                raw = bw1_texts[spec.text_bank] if spec.era == "bw1" else vol2_texts[spec.text_bank]
                decoded_cache[key] = decode_gen5_text(raw)
            self.assertEqual(decoded_cache[key][spec.msg_id], _plain(spec.text))


if __name__ == "__main__":
    unittest.main()
