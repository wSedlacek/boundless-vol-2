#!/usr/bin/env python3
"""Smoke tests for tracked-hacks analyzer output."""
from __future__ import annotations

import json
import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATS = ROOT / "docs" / "legacy_research" / "tracked_hacks_stats.json"
DB = ROOT / "research" / "romhack_analysis.sqlite"


class TestTrackedHacksStats(unittest.TestCase):
    def test_stats_json_shape(self) -> None:
        self.assertTrue(STATS.is_file(), f"missing {STATS}")
        data = json.loads(STATS.read_text())
        self.assertIn("db_hacks", data)
        self.assertIn("boundless_redux", data)
        self.assertIn("datapoints", data)
        self.assertGreaterEqual(len(data["db_hacks"]), 17)
        # Newly ingestable caches should appear when present locally
        for slug in ("run_and_bun", "yellow_legacy", "crystal_legacy", "emerald_legacy"):
            if slug in data["db_hacks"]:
                self.assertNotIn(slug, data.get("documentary_only", {}))

    def test_datapoints_leaderboards(self) -> None:
        data = json.loads(STATS.read_text())
        dp = data["datapoints"]
        for key in (
            "top5_setup_mon_pct",
            "top5_hazard_team_pct",
            "top5_held_pct",
            "dynamic_calc_bias_note",
        ):
            self.assertIn(key, dp)

    @unittest.skipUnless(DB.is_file(), "romhack_analysis.sqlite not present")
    def test_sqlite_hack_count_matches_stats(self) -> None:
        data = json.loads(STATS.read_text())
        conn = sqlite3.connect(DB)
        n = conn.execute("SELECT COUNT(*) FROM hacks").fetchone()[0]
        conn.close()
        self.assertEqual(n, len(data["db_hacks"]))


if __name__ == "__main__":
    unittest.main()
