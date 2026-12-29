"""Rebuild the research database from local ROMs, caches and the Pokédex snapshot."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from research.scripts.init_db import DEFAULT_DB_PATH
from research.scripts.fetch_sources import main as fetch_sources

IMPORTS = (
    "base_games", "nds_roms", "legacy", "xy_legacy", "dynamic_calc", "radical_red",
    "run_and_bun", "unbound_heartfelt", "movepools", "tm_availability", "design_notes", "champions",
)


def restore_entries(conn):
    snapshot = json.loads(Path("research/snapshots/pokedex_entries_db.json").read_text())
    rows = []
    def add(number, name, form, entries):
        for entry in entries:
            rows.append((number, name, form, entry["game_slug"], entry["game"],
                         entry["gen"], entry["text"], entry["source"]))

    for sp in snapshot["species"].values():
        add(sp["dex_number"], sp["species_name"], "", sp["entries"])
        for form, entries in sp["form_entries"].items():
            add(sp["dex_number"], sp["species_name"], form, entries)
    # Keep the curated sections distinct from the original ROM's numbered slots.
    for section, label in (("megas", "mega"), ("forms", "regional")):
        for record in snapshot[section].values():
            number = record["dex_number"]
            name = snapshot["species"][str(number)]["species_name"]
            add(number, name, f"{label}_{record['form']}", record["entries"])
    conn.executemany(
        "INSERT INTO pokedex_entries (dex_number,species_name,form_name,game_slug,game_name,gen,entry_text,source) "
        "VALUES (?,?,?,?,?,?,?,?)", rows)


def main():
    fetch_sources()
    target = Path(DEFAULT_DB_PATH).resolve()
    with TemporaryDirectory(dir=target.parent, suffix=".sqlite") as tmp:
        db = Path(tmp) / target.name
        for name in IMPORTS:
            subprocess.run([sys.executable, "-m", "research.scripts.ingest_" + name],
                           env=dict(os.environ, RESEARCH_DB_PATH=str(db)), check=True)
        conn = sqlite3.connect(db)
        try:
            with conn:
                restore_entries(conn)
            if conn.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("SQLite integrity check failed")
            if conn.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Orphaned research records")
            previous = Path("research/notes/other_hacks/tracked_hacks_stats.json")
            if previous.exists():
                expected = set(json.loads(previous.read_text())["db_hacks"])
                missing = expected - {r[0] for r in conn.execute("SELECT slug FROM hacks")}
                if missing:
                    raise ValueError(f"Missing research datasets: {sorted(missing)}")
            print(conn.execute("SELECT category, count(*) FROM hacks GROUP BY category").fetchall())
        finally:
            conn.close()
        db.replace(target)


if __name__ == "__main__":
    main()
