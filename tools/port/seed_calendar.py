#!/usr/bin/env python3
"""Validate and seed the 2026-2027 Unova-Link Mystery Gift Calendar.

Usage:
  python3 tools/port/seed_calendar.py --validate
  python3 tools/port/seed_calendar.py --url https://unova-link.arcanus-studio.workers.dev --replace
  UNOVA_ADMIN_TOKEN=... python3 tools/port/seed_calendar.py --url https://unova-link.arcanus-studio.workers.dev
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request

DEFAULT_CALENDAR = Path(__file__).resolve().parents[2] / 'relay' / 'calendar_2026_2027.json'
DEFAULT_URL = 'https://unova-link.arcanus-studio.workers.dev'


def validate_calendar(gifts: list[dict]) -> list[str]:
    errors: list[str] = []
    seen_ids: set[int] = set()
    for idx, g in enumerate(gifts):
        gid = g.get('id')
        if not isinstance(gid, int) or not (1 <= gid < 2048):
            errors.append(f'[{idx}] invalid id: {gid}')
        elif gid in seen_ids:
            errors.append(f'[{idx}] duplicate id: {gid}')
        else:
            seen_ids.add(gid)

        grp = g.get('gameGroup', '')
        if grp not in ('all', 'bw2', 'boundless-b2'):
            errors.append(f'id={gid}: invalid gameGroup {grp!r}')

        kind = g.get('kind', '')
        if kind not in ('pokemon', 'item'):
            errors.append(f'id={gid}: invalid kind {kind!r}')

        title = g.get('title', '')
        if not title or len(title) > 36:
            errors.append(f'id={gid}: title must be 1..36 chars (got {len(title)})')
        text = g.get('text', '')
        if not text or len(text) > 250:
            errors.append(f'id={gid}: text must be 1..250 chars (got {len(text)})')

        max_sp = 1025 if grp == 'boundless-b2' else 649
        max_it = 1178 if grp == 'boundless-b2' else 638
        max_mv = 950 if grp == 'boundless-b2' else 559

        if kind == 'pokemon':
            sp = int(g.get('species', 0))
            if not (1 <= sp <= max_sp):
                errors.append(f'id={gid}: species {sp} out of range 1..{max_sp} for {grp}')
            lv = int(g.get('level', 0))
            if not (1 <= lv <= 100):
                errors.append(f'id={gid}: level {lv} out of range 1..100')
            it = int(g.get('item', 0))
            if not (0 <= it <= max_it):
                errors.append(f'id={gid}: held item {it} out of range 0..{max_it}')
            moves = g.get('moves', [0, 0, 0, 0])
            if len(moves) != 4 or any(not (0 <= int(m) <= max_mv) for m in moves):
                errors.append(f'id={gid}: moves {moves} invalid for {grp} (max {max_mv})')
            ot = g.get('otName', '')
            if len(ot) > 7:
                errors.append(f'id={gid}: otName {ot!r} exceeds 7 Gen 5 characters')
        else:
            it = int(g.get('item', 0))
            if not (1 <= it <= max_it):
                errors.append(f'id={gid}: gift item {it} out of range 1..{max_it}')

        sa = g.get('startsAt', '')
        ea = g.get('endsAt', '')
        if sa and ea:
            try:
                ds = datetime.strptime(sa[:10], '%Y-%m-%d')
                de = datetime.strptime(ea[:10], '%Y-%m-%d')
                if ds > de:
                    errors.append(f'id={gid}: startsAt {sa} > endsAt {ea}')
            except ValueError as e:
                errors.append(f'id={gid}: bad date format ({e})')

    return errors


def upload_calendar(base_url: str, gifts: list[dict], token: str, replace: bool) -> dict:
    url = base_url.rstrip('/') + '/api/v1/gifts/bulk'
    payload = json.dumps({'gifts': gifts, 'replaceCalendar': replace}).encode('utf-8')
    headers = {'Content-Type': 'application/json', 'User-Agent': 'pokemon-unwritten-seed/1.0'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    req = urllib.request.Request(url, data=payload, headers=headers, method='POST')
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode('utf-8'))


def main() -> int:
    ap = argparse.ArgumentParser(description='Validate and upload the Unova-Link Mystery Gift Calendar.')
    ap.add_argument('--file', type=Path, default=DEFAULT_CALENDAR)
    ap.add_argument('--url', default=DEFAULT_URL)
    ap.add_argument('--token', default=os.environ.get('UNOVA_ADMIN_TOKEN', ''))
    ap.add_argument('--validate', action='store_true', help='Validate only without uploading')
    ap.add_argument('--replace', action='store_true', help='Replace all custom gifts with this calendar')
    args = ap.parse_args()

    data = json.loads(args.file.read_text(encoding='utf-8'))
    gifts = data['gifts'] if isinstance(data, dict) else data
    errs = validate_calendar(gifts)
    if errs:
        for e in errs:
            print(f'ERROR: {e}', file=sys.stderr)
        return 1

    univ = sum(1 for g in gifts if g['gameGroup'] == 'all')
    bb2 = sum(1 for g in gifts if g['gameGroup'] == 'boundless-b2')
    print(f'Calendar valid: {len(gifts)} Wonder Cards ({univ} universal, {bb2} Boundless bonus).')
    if args.validate:
        return 0

    try:
        res = upload_calendar(args.url, gifts, args.token, args.replace)
    except urllib.error.HTTPError as e:
        print(f'HTTP {e.code}: {e.read().decode("utf-8", "replace")}', file=sys.stderr)
        return 1
    print(f'Uploaded to {args.url}: {json.dumps(res)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
