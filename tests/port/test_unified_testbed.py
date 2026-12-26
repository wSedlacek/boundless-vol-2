"""Host tests for the unified NDS + 3DS testbed (`tools/testbed.py`)."""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "port"), str(ROOT / "tools" / "nds")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nds_harness  # noqa: E402
import replay_harness  # noqa: E402
import testbed  # noqa: E402


class UnifiedTestbedTests(unittest.TestCase):
    def test_save_size_selects_matching_replay_target(self):
        for name in ('black2-debug', 'boundless-b2-debug', 'boundless-vol3-debug'):
            size = replay_harness.TARGETS[name]['expected_save_size']
            meta = replay_harness.inspect_save_bytes(bytes(size), {0: 'blank'})
            self.assertEqual(meta['variant_guess'], name)

    def test_single_unified_scenarios_file_and_aliases(self):
        self.assertTrue(testbed.SCENARIOS_PATH.is_file())
        self.assertFalse(
            (ROOT / "tests" / "replays" / "nds_scenarios.json").exists(),
            "legacy split nds_scenarios.json should stay merged into tests/replays/scenarios.json",
        )
        doc = testbed.load_scenarios_doc()
        self.assertEqual(doc["schema"], 2)
        scenarios = doc["scenarios"]

        # Every scenario resolves cleanly for every declared platform and compiles on 3DS.
        for name, spec in scenarios.items():
            plats = testbed.scenario_platforms(spec)
            self.assertTrue(plats, f"{name} has no platforms")
            for plat in plats:
                resolved = testbed.resolve_scenario_for_platform(name, spec, plat)
                self.assertEqual(resolved["platform"], plat)
                self.assertIn(resolved["crop"], ("both", "top", "bottom"))
                self.assertTrue(resolved["steps"], f"{name} ({plat}) has empty steps")
                if plat == "3ds":
                    script, shots, _ = replay_harness.compile_script_and_shots(resolved["steps"])
                    self.assertTrue(script.strip(), f"{name} compiled empty 3DS script")
                    if "max_field_p95_ms" in resolved.get("assert", {}):
                        self.assertTrue(resolved["otel_verbose"])
                        self.assertIn({"shot_done": False}, resolved["steps"])
                        self.assertFalse(shots.strip(), f"{name} capture would interfere with pacing")
                    else:
                        self.assertTrue(shots.strip(), f"{name} compiled empty 3DS shots")

        # Dual-platform parity scenarios and legacy aliases resolve cleanly.
        parity_names = testbed.select_scenarios(scenarios, tag="parity", platform="both")
        self.assertIn("boundless-route19-overworld", parity_names)
        self.assertIn("boundless-target-select-info", parity_names)
        self.assertEqual(
            testbed.select_scenarios(scenarios, name="nds-route19-overworld", platform="nds"),
            ["boundless-route19-overworld"],
        )
        self.assertEqual(
            testbed.select_scenarios(scenarios, name="route19-overworld", platform="both"),
            ["boundless-route19-overworld"],
        )
        self.assertEqual(
            testbed.select_scenarios(scenarios, name="castelia-double-battle", platform="both"),
            ["boundless-target-select-info"],
        )

    def test_replay_clock_is_a_real_ds_calendar_time(self):
        self.assertEqual(testbed.parse_replay_clock("2028-02-29-23-59"), "2028-02-29-23-59")
        for invalid in ("2026-02-29-12-00", "2100-01-01-00-00", "2026-01-01-24-00", "2026-1-1-0-0"):
            with self.assertRaises(argparse.ArgumentTypeError):
                testbed.parse_replay_clock(invalid)

    def test_unified_dsl_boot_and_touch_work_on_3ds_and_nds_parser(self):
        steps = [
            {"boot": "continue"},
            {"touch": [128, 96], "frames": 6, "gap": 30},
            {"tap": "T31_134", "frames": 5, "gap": 20, "zl": True},
            {"shot": "check"},
        ]
        script, shots, labels = replay_harness.compile_script_and_shots(steps)
        lines = script.splitlines()
        self.assertEqual(lines[0], "300 ZL")
        self.assertIn("6 T128_96", lines)
        self.assertIn("5 T31_134+ZL", lines)
        self.assertIn("check", labels.values())
        self.assertIn("at ", shots)

        # Shared adhoc macro parser understands both NDS and 3DS shorthand seamlessly.
        parsed = testbed.parse_adhoc_keys("wait:30,X,touch:120:96:45,T64_52:8,A*2,UP:40+,shot:done")
        self.assertEqual(parsed[0], {"wait": 30, "zl": False})
        self.assertEqual(parsed[1]["tap"], "X")
        self.assertEqual(parsed[2], {"touch": [120, 96], "frames": 6, "gap": 45, "zl": False})
        self.assertEqual(parsed[3], {"hold": "T64_52", "frames": 8, "zl": False})
        self.assertEqual(parsed[4], {"tap": "A", "frames": 6, "gap": 18, "repeat": 2, "zl": False})
        self.assertEqual(parsed[5], {"hold": "UP", "frames": 40, "zl": True})
        self.assertEqual(parsed[6], {"shot": "done"})
        self.assertIs(nds_harness.parse_adhoc_keys, testbed.parse_adhoc_keys)
        self.assertIs(replay_harness.parse_adhoc_script_keys, testbed.parse_adhoc_keys)

    def test_shared_contact_sheet_and_allocator(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            d1 = testbed.allocate_run_dir(root / "replays", "smoke-test")
            d2 = testbed.allocate_run_dir(root / "replays", "smoke-test")
            self.assertNotEqual(d1, d2)
            self.assertTrue(d1.is_dir() and d2.is_dir())

            rgb = bytes([255, 0, 0] * 16)
            p1 = root / "s1.png"
            p2 = root / "s2.png"
            testbed.write_png_rgb(p1, 4, 4, rgb)
            testbed.write_png_rgb(p2, 4, 4, rgb)
            shots = [
                {"label": "shot_a", "both": str(p1), "top": str(p1), "bottom": str(p1)},
                {"label": "shot_b", "both": str(p2), "top": str(p2), "bottom": str(p2)},
            ]
            sheet = testbed.build_contact_sheet(shots, root / "sheet.png", crop="bot", cols=2)
            self.assertIsNotNone(sheet)
            self.assertTrue(sheet.is_file())
            self.assertEqual(sheet.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_unified_cli_and_backend_entrypoints_list_scenarios(self):
        env = {"PYTHONPATH": f"{ROOT}:{ROOT / 'tools'}:{ROOT / 'tools' / 'port'}:{ROOT / 'tools' / 'nds'}"}
        for cmd in (
            [sys.executable, str(ROOT / "tools" / "testbed.py"), "scenarios", "list"],
            [sys.executable, str(ROOT / "tools" / "testbed.py"), "scenarios", "list", "--platform", "both"],
            [sys.executable, str(ROOT / "tools" / "nds" / "nds_harness.py"), "scenarios", "list"],
            [sys.executable, str(ROOT / "tools" / "port" / "replay_harness.py"), "scenarios", "list"],
        ):
            proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, f"{cmd} failed: {proc.stderr}\n{proc.stdout}")
            self.assertIn("boundless-route19-overworld", proc.stdout)

    def test_nds_harness_has_no_stale_sibling_repo_paths(self):
        src = (ROOT / "tools" / "nds" / "nds_harness.py").read_text(encoding="utf-8")
        self.assertNotIn("find_bw2_3ds", src)
        self.assertNotIn('repo_3ds / "tools" / "replay_harness.py"', src)
        self.assertIn("import testbed", src)

    def test_headless_nds_disables_audio_and_mic_processing(self):
        src = (ROOT / "tools" / "nds" / "headless_nds.py").read_text(encoding="utf-8")
        self.assertNotIn("melonds_audio_bitrate", src)
        self.assertIn("b'melonds_threaded_renderer': b'disabled'", src)
        self.assertIn("b'melonds_audio_bitdepth': b'10bit'", src)
        self.assertIn("b'melonds_audio_interpolation': b'disabled'", src)
        self.assertIn("b'melonds_mic_input': b'silence'", src)
        self.assertIn("b'melonds_mic_input_active': b'hold'", src)
        self.assertIn("AUDIO_SAMPLE_CB(0)", src)
        self.assertIn("AUDIO_BATCH_CB(0)", src)

    def test_global_store_lru_and_default_jobs(self):
        import os
        from unittest import mock
        import workspace

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with mock.patch.dict(os.environ, {"BW2_CACHE_DIR": str(root)}):
                d = workspace.global_store_dir("nds-state-cache")
                self.assertEqual(d, root.resolve() / "nds-state-cache")
                for i in range(5):
                    st = d / f"item_{i}.state"
                    st.write_bytes(b"s")
                    st.with_suffix(".state.rom_sha256").write_text("abc\n")
                    os.utime(st, (1000 + i, 1000 + i))
                removed = workspace.prune_lru(d, max_entries=2, pattern="*.state", sidecar_suffixes=(".rom_sha256",))
                self.assertEqual(removed, 3)
                remaining = sorted(p.name for p in d.iterdir())
                self.assertEqual(remaining, ["item_3.state", "item_3.state.rom_sha256", "item_4.state", "item_4.state.rom_sha256"])

            with mock.patch.dict(os.environ, {"BW2_MAX_JOBS": "3"}):
                self.assertEqual(workspace.default_jobs(), 3)
                self.assertEqual(workspace.default_jobs(cap=2), 2)


if __name__ == "__main__":
    unittest.main()
