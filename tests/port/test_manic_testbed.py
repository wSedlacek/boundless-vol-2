import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "port")]

import manic_testbed  # type: ignore
import run_azahar_test as rat  # type: ignore


class ManicTestbedTests(unittest.TestCase):
    def test_manic_profiles_cover_old3ds_vulkan_opengl_and_no_dspfirm(self):
        names = set(manic_testbed.PROFILE_MAP)
        self.assertIn("old3ds-smdh-gate", names)
        self.assertIn("old3ds-runtime-gate", names)
        self.assertIn("vulkan-no-dspfirm", names)
        self.assertIn("opengl-no-dspfirm", names)
        self.assertIn("vulkan-jitless-no-dspfirm", names)
        self.assertIn("vulkan-with-dspfirm", names)

        vulkan_no_dsp = manic_testbed.PROFILE_MAP["vulkan-no-dspfirm"]
        self.assertTrue(vulkan_no_dsp.is_new_3ds)
        self.assertEqual(vulkan_no_dsp.graphics_api, "vulkan")
        self.assertFalse(vulkan_no_dsp.include_dspfirm)
        cfg = vulkan_no_dsp.config_overrides(gdb_port=24999, jitless_override=True)
        self.assertEqual(cfg["System"]["is_new_3ds"], "true")
        self.assertEqual(cfg["Renderer"]["graphics_api"], "2")
        self.assertEqual(cfg["Audio"]["audio_emulation"], "0")
        self.assertEqual(cfg["Core"]["use_cpu_jit"], "false")
        self.assertEqual(cfg["Core"]["use_fastinterp"], "true")
        self.assertEqual(cfg["Debugging"]["gdbstub_port"], "24999")

        opengl_no_dsp = manic_testbed.PROFILE_MAP["opengl-no-dspfirm"]
        self.assertEqual(opengl_no_dsp.config_overrides()["Renderer"]["graphics_api"], "1")

    def test_sandbox_omits_dspfirm_and_applies_config_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_host = root / "host-azahar"
            (fake_host / "config").mkdir(parents=True)
            (fake_host / "sdmc" / "3ds").mkdir(parents=True)
            (fake_host / "sdmc" / "3ds" / "dspfirm.cdc").write_bytes(b"DSP1_FAKE")
            (fake_host / "config" / "qt-config.ini").write_text(
                "[System]\nis_new_3ds=true\n[Renderer]\ngraphics_api=2\n",
                encoding="utf-8",
            )

            with rat.azahar_sandbox(
                root=root / "sb-no-dsp",
                host_user_dir=fake_host,
                include_dspfirm=False,
                config_overrides={
                    "System": {"is_new_3ds": "false", r"is_new_3ds\default": "false"},
                    "Renderer": {"graphics_api": "1", r"graphics_api\default": "false"},
                },
                keep=False,
            ) as sb:
                self.assertFalse((sb.sdmc_dir / "3ds" / "dspfirm.cdc").exists())
                cfg_text = sb.config_path.read_text(encoding="utf-8")
                self.assertIn("is_new_3ds=false", cfg_text)
                self.assertIn("graphics_api=1", cfg_text)

            with rat.azahar_sandbox(
                root=root / "sb-with-dsp",
                host_user_dir=fake_host,
                include_dspfirm=True,
                keep=False,
            ) as sb:
                self.assertTrue((sb.sdmc_dir / "3ds" / "dspfirm.cdc").exists())


if __name__ == "__main__":
    unittest.main()
