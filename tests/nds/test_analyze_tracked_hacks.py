"""Check committed research stats, current base data and SQLite exports."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from research.scripts.analyze_tracked_hacks import DEFAULT_DB_PATH, OUT_JSON, analyze_boundless_vol2, main, render_report
from research.scripts.init_db import init_db

ROOT = Path(__file__).resolve().parents[2]
SQLITE = ROOT / DEFAULT_DB_PATH


class TrackedHacksJsonTests(unittest.TestCase):
    def test_committed_stats_json_loads(self) -> None:
        data = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        self.assertEqual(OUT_JSON.with_name("TRACKED_HACKS_FULL_REPORT.md").read_text(), render_report(data))
        self.assertEqual(data["boundless_vol2"]["counts"], analyze_boundless_vol2()["counts"])
        self.assertIn("cascade_white_2", data["db_hacks"])

    def test_analyze_boundless_vol2_from_specs(self) -> None:
        # Pure filesystem path — no sqlite required.
        vol2 = analyze_boundless_vol2()
        self.assertIsInstance(vol2, dict)
        self.assertTrue(vol2, "expected non-empty Unwritten base summary")


class TrackedHacksSqliteTests(unittest.TestCase):
    def test_empty_database_preserves_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "sample.sqlite"
            out = Path(tmp) / "comparison.json"
            out.write_text("previous")
            with mock.patch("research.scripts.analyze_tracked_hacks.DEFAULT_DB_PATH", db), \
                 mock.patch("research.scripts.analyze_tracked_hacks.OUT_JSON", out):
                with self.assertRaises(SystemExit):
                    main()
                self.assertFalse(db.exists())
                conn = init_db(str(db))
                with self.assertRaises(SystemExit):
                    main()
                self.assertEqual(out.read_text(), "previous")
                with conn:
                    conn.execute("INSERT INTO hacks(slug,name,base_game,base_gen,dex_gen_max,category) "
                                 "VALUES ('sample','Sample','White 2',5,5,'difficulty')")
                conn.close()
                out.write_text(json.dumps({"db_hacks": {"missing": {}}}))
                with self.assertRaisesRegex(SystemExit, "Refusing to drop"):
                    main()
                out.unlink()
                main()
                self.assertIn("sample", json.loads(out.read_text())["db_hacks"])

    @unittest.skipUnless(SQLITE.is_file() and SQLITE.stat().st_size, "Local research database unavailable")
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
