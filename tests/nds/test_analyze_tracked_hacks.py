"""Unit tests for analyze_tracked_hacks (#53).

Prefers the committed JSON export when present. If
`research/romhack_analysis.sqlite` exists, also runs `main()` against a
temp output path. Skips the live-DB path when sqlite is absent (CI /
fresh clones without a rebuilt research DB).

PYTHONPATH=. python3 -m unittest research.test_analyze_tracked_hacks
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from research.scripts.analyze_tracked_hacks import OUT_JSON, analyze_boundless_redux, main

ROOT = Path(__file__).resolve().parents[2]
SQLITE = Path(__file__).resolve().parent / "romhack_analysis.sqlite"


class TrackedHacksJsonTests(unittest.TestCase):
    def test_committed_stats_json_loads(self) -> None:
        if not OUT_JSON.is_file():
            self.skipTest(f"missing {OUT_JSON}")
        data = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        self.assertIsInstance(data, dict)
        # Analyzer historically nests hacks / datapoints / redux summaries.
        self.assertTrue(
            any(k in data for k in ("hacks", "datapoints", "boundless_redux", "generated")),
            f"unexpected top-level keys: {sorted(data.keys())[:20]}",
        )

    def test_analyze_boundless_redux_from_specs(self) -> None:
        # Pure filesystem path — no sqlite required.
        redux = analyze_boundless_redux()
        self.assertIsInstance(redux, dict)
        self.assertTrue(redux, "expected non-empty Boundless Redux summary")


@unittest.skipUnless(SQLITE.is_file(), "research/romhack_analysis.sqlite not present")
class TrackedHacksSqliteTests(unittest.TestCase):
    def test_main_writes_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "tracked_hacks_stats.json"
            with mock.patch("research.scripts.analyze_tracked_hacks.OUT_JSON", out):
                main()
            self.assertTrue(out.is_file())
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertIsInstance(payload, dict)
            self.assertTrue(payload)


if __name__ == "__main__":
    unittest.main()
