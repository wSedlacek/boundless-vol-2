"""Host checks: remaster resident is the preferred Makefile development app."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAKEFILE = ROOT / "Makefile"
BUILD_SDK = ROOT / "tools" / "port" / "build_sdk.py"


class DevDefaultTests(unittest.TestCase):
    def test_makefile_prefers_resident_keeps_classic(self):
        text = MAKEFILE.read_text(encoding="utf-8")
        # `make game` / `make resident` build the remaster path.
        self.assertRegex(
            text,
            r"(?m)^game\s+resident:\s*\n\t.*tools/port/build_sdk\.py .*--stage resident\s*$",
        )
        # Classic composition stays an explicit target.
        self.assertRegex(
            text,
            r"(?m)^classic:\s*\n\t.*tools/port/build_sdk\.py .*--stage app\s*$",
        )
        self.assertRegex(
            text,
            r"(?m)^resident-debug:\s*\n\t.*tools/port/build_sdk\.py .*--stage resident --debug\s*$",
        )

    def test_build_sdk_still_exposes_classic_app_stage(self):
        text = BUILD_SDK.read_text(encoding="utf-8")
        # CLI keeps both stages; Makefile preference must not remove classic builds.
        self.assertIn("'app'", text)
        self.assertIn("'resident'", text)
        self.assertRegex(
            text,
            re.compile(r"choices=\[.*'app'.*'resident'.*\]", re.S),
        )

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
