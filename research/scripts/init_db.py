#!/usr/bin/env python3
"""Initialize (or verify) the isolated SQLite ROM-hack analysis database."""
import argparse
import os
import sqlite3

DEFAULT_DB_PATH = os.environ.get('RESEARCH_DB_PATH', os.path.join('research', 'romhack_analysis.sqlite'))
SCHEMA_PATH = os.path.join('research', 'scripts', 'schema.sql')


def init_db(db_path: str = DEFAULT_DB_PATH, reset: bool = False) -> sqlite3.Connection:
    if reset and os.path.exists(db_path):
        os.remove(db_path)
    os.makedirs(os.path.dirname(db_path) or '.', exist_ok=True)
    conn = sqlite3.connect(db_path)
    with open(SCHEMA_PATH, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    conn.commit()
    return conn


def main():
    parser = argparse.ArgumentParser(description='Initialize the ROM-hack analysis SQLite database.')
    parser.add_argument('--db', default=DEFAULT_DB_PATH, help=f'Path to SQLite file (default: {DEFAULT_DB_PATH})')
    parser.add_argument('--reset', action='store_true', help='Delete existing database before recreating schema')
    args = parser.parse_args()

    conn = init_db(args.db, reset=args.reset)
    tables = [
        r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
    ]
    views = [
        r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='view' ORDER BY name"
        ).fetchall()
    ]
    conn.close()
    print(f'Initialized {args.db}')
    print(f'  Tables ({len(tables)}): {", ".join(tables)}')
    print(f'  Views  ({len(views)}): {", ".join(views)}')


if __name__ == '__main__':
    main()
