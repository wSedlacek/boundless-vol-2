"""Host checks: resident is the sole canonical 3DS runtime and legacy classic app stage is removed."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAKEFILE = ROOT / "Makefile"
BUILD_SDK = ROOT / "tools" / "port" / "build_sdk.py"


class DevDefaultTests(unittest.TestCase):
    def test_makefile_uses_resident_and_drops_classic(self):
        text = MAKEFILE.read_text(encoding="utf-8")
        # `make resident` builds the resident path, which is the default stage.
        self.assertRegex(
            text,
            r"(?m)^resident:.*\n\t\$\(BUILD_ELF\) --game both\s*$",
        )
        # Legacy classic target, no3d targets, and duplicate release-cia targets are removed.
        self.assertRegex(text, r"(?m)^BUILD_ELF\s*:= \$\(PYTHON\) tools/port/build_sdk\.py")
        self.assertNotRegex(text, r"(?m)^classic:")
        self.assertNotRegex(text, r"(?m)^rom-no3d:")
        self.assertNotRegex(text, r"(?m)^release-cia:")
        self.assertRegex(text, r"(?m)^release-web:")
        self.assertRegex(text, r"(?m)^release-web-local:")
        self.assertRegex(
            text,
            r"(?m)^resident-debug:.*\n\t\$\(BUILD_ELF\) --game both --debug\s*$",
        )

    def test_build_sdk_removes_legacy_classic_app_stage(self):
        text = BUILD_SDK.read_text(encoding="utf-8")
        self.assertIn("'resident'", text)
        self.assertNotRegex(text, re.compile(r"choices=\[.*'app'.*\]", re.S))

    def test_build_sdk_defaults_to_resident_and_infers_compat_game(self):
        import sys
        tools_dir = str(ROOT / "tools" / "port")
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        if tools_dir not in sys.path:
            sys.path.insert(0, tools_dir)
        import build_sdk

        self.assertEqual(build_sdk.resolve_build_games(None, "boundless-b2"), ["black2"])
        self.assertEqual(build_sdk.resolve_build_games(None, None), ["black2", "white2"])
        self.assertEqual(build_sdk.resolve_build_games("white2", None), ["white2"])
        text = BUILD_SDK.read_text(encoding="utf-8")
        self.assertRegex(text, r"default='resident'")


if __name__ == "__main__":
    unittest.main()
