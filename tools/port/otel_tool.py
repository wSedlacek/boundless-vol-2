#!/usr/bin/env python3
"""Unified OpenTelemetry (OTLP/JSON v1) inspector, live LiveSync debugger, and OTLP collector forwarder.

Works directly with:
  - SD card telemetry files (`telemetry.otel.jsonl`, standard OTel fileexporter OTLP/JSON NDJSON)
  - Live 3DS LiveSync server (`http://<3ds>:8765/api/v1/otel/*` and `ws://<3ds>:8765/ws/otel`)
  - Any standard OTLP/HTTP Collector (`http://localhost:4318/v1/{metrics,traces,logs}`)
"""

from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import statistics
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


_ZONE_ID_TO_NAME: dict[int, str] | None = None
_CONST_TABLE_CACHE: dict[str, dict[int, str]] = {}


def _find_generated_dir() -> Path | None:
    root = Path(__file__).resolve().parents[2]
    candidates = [
        root / 'build/workspaces/black2-boundless-b2/resident/generated',
        root / 'build/workspaces/black2/resident/generated',
        root / 'build/upstream/pokebw2/generated',
    ]
    try:
        tools_dir = str(Path(__file__).resolve().parent)
        if tools_dir not in sys.path:
            sys.path.insert(0, tools_dir)
        from tools.workspace import resolve_upstream_dir

        candidates.append(resolve_upstream_dir('pokebw2') / 'generated')
    except Exception:
        pass
    for c in candidates:
        if c.is_dir():
            return c
    return None


def load_const_table(filename: str) -> dict[int, str]:
    if filename in _CONST_TABLE_CACHE:
        return _CONST_TABLE_CACHE[filename]
    table: dict[int, str] = {}
    gdir = _find_generated_dir()
    if gdir is not None:
        fpath = gdir / filename
        if fpath.is_file():
            cur = 0
            for raw in fpath.read_text(encoding='utf-8', errors='ignore').splitlines():
                line = raw.split('#', 1)[0].strip()
                if not line:
                    continue
                if '=' in line:
                    name, val_s = [p.strip() for p in line.split('=', 1)]
                    try:
                        cur = int(val_s, 0)
                    except ValueError:
                        continue
                    table[cur] = name
                    cur += 1
                else:
                    table[cur] = line
                    cur += 1
    _CONST_TABLE_CACHE[filename] = table
    return table


def load_zone_id_map() -> dict[int, str]:
    global _ZONE_ID_TO_NAME
    if _ZONE_ID_TO_NAME is not None:
        return _ZONE_ID_TO_NAME
    try:
        tools_dir = str(Path(__file__).resolve().parent)
        if tools_dir not in sys.path:
            sys.path.insert(0, tools_dir)
        import make_replay_scene

        _, names, _ = make_replay_scene.pinned_metadata()
        _ZONE_ID_TO_NAME = {int(value): str(name) for name, value in names.items()}
    except Exception:
        _ZONE_ID_TO_NAME = load_const_table('zones.txt')
    return _ZONE_ID_TO_NAME


def resolve_zone_name(zone_id: int | None) -> str | None:
    if zone_id is None:
        return None
    zmap = load_zone_id_map()
    return zmap.get(int(zone_id), f'ZONE_{int(zone_id)}')


def resolve_move_name(move_id: int | None) -> str | None:
    if move_id is None or int(move_id) <= 0:
        return None
    m = load_const_table('moves.txt')
    return m.get(int(move_id), f'MOVE_{int(move_id)}')


def resolve_bgm_name(bgm_id: int | None) -> str | None:
    if bgm_id is None or int(bgm_id) <= 0:
        return None
    m = load_const_table('sound.txt')
    return m.get(int(bgm_id), f'BGM_{int(bgm_id)}')


def resolve_item_name(item_id: int | None) -> str | None:
    if item_id is None or int(item_id) <= 0:
        return None
    m = load_const_table('items.txt')
    return m.get(int(item_id), f'ITEM_{int(item_id)}')


def resolve_species_name(species_id: int | None) -> str | None:
    if species_id is None or int(species_id) <= 0:
        return None
    m = load_const_table('species.txt')
    return m.get(int(species_id), f'SPECIES_{int(species_id)}')


def resolve_ability_name(ability_id: int | None) -> str | None:
    if ability_id is None or int(ability_id) <= 0:
        return None
    m = load_const_table('abilities.txt')
    return m.get(int(ability_id), f'ABILITY_{int(ability_id)}')


def resolve_sprites_text(raw: str) -> str:
    """Resolve compact sprite tokens ('P0:495,E1:669,T7:18' or 'm0,m12,m45') into human-readable names."""
    if not raw:
        return raw
    species_map = load_const_table('species.txt')
    trainer_map = load_const_table('trainer_sprites.txt')
    obj_map = load_const_table('obj_codes.txt')
    out: list[str] = []
    for tok in raw.split(','):
        tok = tok.strip()
        if not tok:
            continue
        if tok.startswith('m') and tok[1:].isdigit():
            oid = int(tok[1:])
            name = obj_map.get(oid, f'OBJ_{oid}').removeprefix('OBJ_CODE_')
            out.append(f'{name}({oid})')
        elif ':' in tok:
            prefix, rest = tok.split(':', 1)
            shiny = rest.endswith('*')
            core = rest[:-1] if shiny else rest
            form_s = ''
            if 'f' in core:
                id_s, form_s = core.split('f', 1)
            else:
                id_s = core
            if id_s.isdigit():
                num = int(id_s)
                if prefix.startswith('T'):
                    nm = trainer_map.get(num, f'TR_{num}').removeprefix('TRAINER_SPRITE_')
                else:
                    nm = species_map.get(num, f'SPECIES_{num}').removeprefix('SPECIES_')
                suffix = (f'f{form_s}' if form_s else '') + ('*' if shiny else '')
                out.append(f'{prefix}:{nm}({num}){suffix}')
            else:
                out.append(tok)
        else:
            out.append(tok)
    return ','.join(out)


def _enrich_zone_attrs(attrs: dict) -> dict:
    if 'game.zone.id' in attrs and 'game.zone.name' not in attrs:
        zname = resolve_zone_name(attrs['game.zone.id'])
        if zname:
            attrs['game.zone.name'] = zname
    if 'game.zone.parent_id' in attrs and 'game.zone.parent_name' not in attrs:
        zname = resolve_zone_name(attrs['game.zone.parent_id'])
        if zname:
            attrs['game.zone.parent_name'] = zname
    if 'game.zone.prev_id' in attrs and 'game.zone.prev_name' not in attrs:
        zname = resolve_zone_name(attrs['game.zone.prev_id'])
        if zname:
            attrs['game.zone.prev_name'] = zname
    if 'game.battle.move_id' in attrs and 'game.battle.move_name' not in attrs:
        mname = resolve_move_name(attrs['game.battle.move_id'])
        if mname:
            attrs['game.battle.move_name'] = mname
    if 'game.move.id' in attrs and 'game.move.name' not in attrs:
        mname = resolve_move_name(attrs['game.move.id'])
        if mname:
            attrs['game.move.name'] = mname
    if 'game.item.id' in attrs and 'game.item.name' not in attrs:
        iname = resolve_item_name(attrs['game.item.id'])
        if iname:
            attrs['game.item.name'] = iname
    if 'game.battle.item_id' in attrs and 'game.battle.item_name' not in attrs:
        iname = resolve_item_name(attrs['game.battle.item_id'])
        if iname:
            attrs['game.battle.item_name'] = iname
    if 'game.battle.ability_id' in attrs and 'game.battle.ability_name' not in attrs:
        aname = resolve_ability_name(attrs['game.battle.ability_id'])
        if aname:
            attrs['game.battle.ability_name'] = aname
    for sp_key, name_key in (
        ('game.pokemon.species', 'game.pokemon.species_name'),
        ('game.pokemon.from_species', 'game.pokemon.from_species_name'),
        ('game.pokemon.to_species', 'game.pokemon.to_species_name'),
        ('game.battle.lead_species', 'game.battle.lead_species_name'),
        ('game.starter.species', 'game.starter.species_name'),
    ):
        if sp_key in attrs and name_key not in attrs:
            sname = resolve_species_name(attrs[sp_key])
            if sname:
                attrs[name_key] = sname
    if 'audio.bgm.id' in attrs and 'audio.bgm.name' not in attrs:
        bname = resolve_bgm_name(attrs['audio.bgm.id'])
        if bname:
            attrs['audio.bgm.name'] = bname
    if 'audio.bgm.prev_id' in attrs and 'audio.bgm.prev_name' not in attrs:
        bname = resolve_bgm_name(attrs['audio.bgm.prev_id'])
        if bname:
            attrs['audio.bgm.prev_name'] = bname
    if 'game.battle.sprites' in attrs and 'game.battle.sprites_named' not in attrs:
        attrs['game.battle.sprites_named'] = resolve_sprites_text(str(attrs['game.battle.sprites']))
    if 'field.sprites' in attrs and 'field.sprites_named' not in attrs:
        attrs['field.sprites_named'] = resolve_sprites_text(str(attrs['field.sprites']))
    if 'game.sprites' in attrs and 'game.sprites_named' not in attrs:
        attrs['game.sprites_named'] = resolve_sprites_text(str(attrs['game.sprites']))
    return attrs


def _attr_value(val: dict):
    if not isinstance(val, dict):
        return val
    if 'stringValue' in val:
        return val['stringValue']
    if 'intValue' in val:
        try:
            return int(val['intValue'])
        except (TypeError, ValueError):
            return val['intValue']
    if 'doubleValue' in val:
        return float(val['doubleValue'])
    if 'boolValue' in val:
        return bool(val['boolValue'])
    return val


def attrs_to_dict(attrs: list[dict] | None) -> dict:
    out: dict = {}
    for item in attrs or ():
        if isinstance(item, dict) and 'key' in item:
            out[item['key']] = _attr_value(item.get('value', {}))
    return out


def extract_metric_value(metric: dict):
    if 'gauge' in metric:
        dps = metric['gauge'].get('dataPoints') or []
        if not dps:
            return None
        dp = dps[0]
        if 'asDouble' in dp:
            return float(dp['asDouble'])
        if 'asInt' in dp:
            return int(dp['asInt'])
    if 'sum' in metric:
        dps = metric['sum'].get('dataPoints') or []
        if not dps:
            return None
        dp = dps[0]
        if 'asInt' in dp:
            return int(dp['asInt'])
        if 'asDouble' in dp:
            return float(dp['asDouble'])
    if 'histogram' in metric:
        dps = metric['histogram'].get('dataPoints') or []
        if not dps:
            return None
        dp = dps[0]
        a = attrs_to_dict(dp.get('attributes'))
        return {
            'count': int(dp.get('count', 0)),
            'sum': float(dp.get('sum', 0.0)),
            'min': float(dp.get('min', 0.0)),
            'max': float(dp.get('max', 0.0)),
            'p50': float(a.get('quantile.p50', 0.0)),
            'p95': float(a.get('quantile.p95', 0.0)),
            'p99': float(a.get('quantile.p99', 0.0)),
            'lost': int(a.get('samples.lost', 0)),
            'bucketCounts': [int(x) for x in dp.get('bucketCounts', [])],
            'explicitBounds': [float(x) for x in dp.get('explicitBounds', [])],
        }
    return None


class RecentSpans:
    """Reconnect snapshots can overlap even when their ending sequence changes."""

    def __init__(self):
        self.seen = {}

    def filter(self, payload):
        pending = {}
        if 'resourceSpans' not in payload:
            return payload, pending
        resources = []
        for resource in payload['resourceSpans']:
            scopes = []
            for scope in resource.get('scopeSpans', ()):
                spans = []
                for span in scope.get('spans', ()):
                    key = (span.get('traceId'), span.get('spanId'))
                    if all(key):
                        if key in self.seen or key in pending:
                            continue
                        pending[key] = None
                    spans.append(span)
                if spans:
                    scopes.append({**scope, 'spans': spans})
            if scopes:
                resources.append({**resource, 'scopeSpans': scopes})
        return ({**payload, 'resourceSpans': resources} if resources else None), pending

    def accept(self, pending):
        self.seen.update(pending)
        if len(self.seen) > 8192:
            self.seen = dict.fromkeys(list(self.seen)[-4096:])


def iter_otel_records(text: str):
    """Yield parsed OTLP/JSON objects from NDJSON text (skipping blank or partial trailing lines)."""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or not line.startswith('{'):
            continue
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


def parse_otel_telemetry(text: str) -> dict:
    """Parse OTLP/JSON NDJSON into structured metrics, spans, logs, and replay-compatible telemetry."""
    overlays: list[str] = []
    overlay_counts: dict[str, int] = {}
    captures: list[str] = []
    shots: list[str] = []
    display_fps: list[float] = []
    game_fps: list[float] = []
    wait_ms: list[float] = []
    lcd_upper_p95: list[float] = []
    lcd_upper_max: list[float] = []
    linear_free_kb: list[float] = []
    underruns_total = 0
    upper_drops_total = 0
    fatal_lines: list[str] = []
    crashes: list[dict] = []
    metric_windows: list[dict] = []
    spans: list[dict] = []
    spans_by_name: dict[str, int] = {}
    logs: list[dict] = []
    logs_by_severity: dict[str, int] = {}
    logs_by_subsystem: dict[str, int] = {}
    exemplars: list[dict] = []
    resource: dict = {}
    latest_context: dict = {}
    loc_buckets: dict[tuple, dict] = {}

    ov_re = re.compile(r'overlay\s+(ov\d+)\s+loaded')
    fatal_re = re.compile(r'\b(Fatal|ERRF|panic|abort|crash|prefetch abort|data abort|OS_Terminate)\b', re.IGNORECASE)

    for obj in iter_otel_records(text):
        for rl in obj.get('resourceLogs', ()):
            if not resource and rl.get('resource'):
                resource = attrs_to_dict(rl['resource'].get('attributes'))
            for sl in rl.get('scopeLogs', ()):
                scope_attrs = _enrich_zone_attrs(attrs_to_dict((sl.get('scope') or {}).get('attributes')))
                if scope_attrs:
                    latest_context = scope_attrs
                for lr in sl.get('logRecords', ()):
                    body = lr.get('body', {}).get('stringValue', '')
                    attrs = _enrich_zone_attrs(attrs_to_dict(lr.get('attributes')))
                    subsys = str(attrs.get('bw2.subsystem', ''))
                    sev = int(lr.get('severityNumber', 9))
                    sev_text = str(lr.get('severityText', 'INFO'))
                    entry = {
                        'timeUnixNano': int(lr.get('timeUnixNano', 0)),
                        'severityNumber': sev,
                        'severityText': sev_text,
                        'subsystem': subsys,
                        'eventName': str(lr.get('eventName', '')),
                        'traceId': str(lr.get('traceId', '')),
                        'spanId': str(lr.get('spanId', '')),
                        'flags': int(lr.get('flags', 0)),
                        'frame': int(attrs.get('bw2.frame', 0)),
                        'vblank': int(attrs.get('bw2.vblank', 0)),
                        'body': body,
                        'attributes': attrs,
                    }
                    logs.append(entry)
                    logs_by_severity[sev_text] = logs_by_severity.get(sev_text, 0) + 1
                    if subsys:
                        logs_by_subsystem[subsys] = logs_by_subsystem.get(subsys, 0) + 1
                    m_ov = ov_re.search(body)
                    if m_ov:
                        ov = m_ov.group(1)
                        overlays.append(ov)
                        overlay_counts[ov] = overlay_counts.get(ov, 0) + 1
                    if subsys == 'capture' or '[capture]' in body:
                        captures.append(f'[{subsys}] {body}' if subsys else body)
                    if subsys == 'shot' or '[shot]' in body:
                        shots.append(f'[{subsys}] {body}' if subsys else body)
                    if sev >= 21 or fatal_re.search(body):
                        fatal_lines.append(f'[{subsys}] {body}' if subsys else body)

        for rs in obj.get('resourceSpans', ()):
            if not resource and rs.get('resource'):
                resource = attrs_to_dict(rs['resource'].get('attributes'))
            for ss in rs.get('scopeSpans', ()):
                scope_attrs = _enrich_zone_attrs(attrs_to_dict((ss.get('scope') or {}).get('attributes')))
                if scope_attrs:
                    latest_context = scope_attrs
                for sp in ss.get('spans', ()):
                    name = str(sp.get('name', ''))
                    start_ns = int(sp.get('startTimeUnixNano', 0))
                    end_ns = int(sp.get('endTimeUnixNano', start_ns))
                    dur_ms = round(max(0, end_ns - start_ns) / 1e6, 3)
                    attrs = _enrich_zone_attrs(attrs_to_dict(sp.get('attributes')))
                    status = sp.get('status') or {}
                    spans_by_name[name] = spans_by_name.get(name, 0) + 1
                    spans.append({
                        'name': name,
                        'traceId': sp.get('traceId', ''),
                        'spanId': sp.get('spanId', ''),
                        'parentSpanId': sp.get('parentSpanId', ''),
                        'duration_ms': dur_ms,
                        'frame': int(attrs.get('bw2.frame', 0)),
                        'vblank': int(attrs.get('bw2.vblank', 0)),
                        'status_code': int(status.get('code', 0)),
                        'status_message': str(status.get('message', '')),
                        'attributes': attrs,
                        'events': [ev.get('name', '') for ev in sp.get('events', ())],
                    })
                    if name.startswith('bw2.crash.'):
                        crashes.append({
                            'name': name,
                            'frame': int(attrs.get('bw2.frame', 0)),
                            'status_message': str(status.get('message', '')),
                            'attributes': attrs,
                        })

        for rm in obj.get('resourceMetrics', ()):
            if not resource and rm.get('resource'):
                resource = attrs_to_dict(rm['resource'].get('attributes'))
            for sm in rm.get('scopeMetrics', ()):
                scope_attrs = _enrich_zone_attrs(attrs_to_dict((sm.get('scope') or {}).get('attributes')))
                if scope_attrs:
                    latest_context = scope_attrs
                win: dict = {}
                frame_num = 0
                for m in sm.get('metrics', ()):
                    mname = m.get('name', '')
                    val = extract_metric_value(m)
                    if val is None:
                        continue
                    win[mname] = val
                    for kind_key in ('gauge', 'sum', 'histogram'):
                        if kind_key in m:
                            for dp in m[kind_key].get('dataPoints') or ():
                                for ex in dp.get('exemplars') or ():
                                    exemplars.append({
                                        'metric': mname,
                                        'timeUnixNano': int(ex.get('timeUnixNano', 0)),
                                        'traceId': str(ex.get('traceId', '')),
                                        'spanId': str(ex.get('spanId', '')),
                                        'value': ex.get('asDouble', ex.get('asInt')),
                                        'attributes': attrs_to_dict(ex.get('filteredAttributes')),
                                    })
                    if mname == 'bw2.game.frame':
                        frame_num = int(val)
                    elif mname in ('bw2.display.fps', 'bw2.game.fps'):
                        dps = m.get('gauge', {}).get('dataPoints') or []
                        if dps:
                            a = _enrich_zone_attrs(attrs_to_dict(dps[0].get('attributes')))
                            if not frame_num and 'bw2.frame' in a:
                                frame_num = int(a.get('bw2.frame', 0))
                            if a:
                                merged = dict(scope_attrs)
                                merged.update(a)
                                scope_attrs = merged
                if not win:
                    continue
                win['bw2.frame'] = frame_num
                if scope_attrs:
                    win['context'] = scope_attrs
                    latest_context = scope_attrs
                metric_windows.append(win)
                if 'bw2.display.fps' in win:
                    display_fps.append(float(win['bw2.display.fps']))
                if 'bw2.game.fps' in win:
                    game_fps.append(float(win['bw2.game.fps']))
                if 'bw2.game.read_wait_ms' in win:
                    wait_ms.append(float(win['bw2.game.read_wait_ms']))
                if 'bw2.audio.underruns' in win:
                    underruns_total = max(underruns_total, int(win['bw2.audio.underruns']))
                if 'bw2.display.upper_present_dropped_total' in win:
                    upper_drops_total = max(upper_drops_total, int(win['bw2.display.upper_present_dropped_total']))
                if 'bw2.display.lcd_upper_p95_ms' in win:
                    lcd_upper_p95.append(float(win['bw2.display.lcd_upper_p95_ms']))
                elif isinstance(win.get('bw2.display.lcd_upper_interval_ms'), dict):
                    h = win['bw2.display.lcd_upper_interval_ms']
                    if h.get('count', 0) > 0 and h.get('p95', 0) > 0:
                        lcd_upper_p95.append(float(h['p95']))
                if 'bw2.display.lcd_upper_max_ms' in win:
                    lcd_upper_max.append(float(win['bw2.display.lcd_upper_max_ms']))
                elif isinstance(win.get('bw2.display.lcd_upper_interval_ms'), dict):
                    h = win['bw2.display.lcd_upper_interval_ms']
                    if h.get('count', 0) > 0:
                        lcd_upper_max.append(float(h['max']))
                if 'bw2.memory.linear_free_bytes' in win:
                    linear_free_kb.append(float(win['bw2.memory.linear_free_bytes']) / 1024.0)

                if scope_attrs:
                    scene = str(scope_attrs.get('game.scene', 'unknown'))
                    zid = scope_attrs.get('game.zone.id')
                    zname = scope_attrs.get('game.zone.name') if zid is not None else None
                    weather = str(scope_attrs.get('game.weather', '')) if zid is not None else ''
                    ff = bool(scope_attrs.get('speed.fast_forward', False))
                    bkey = (scene, zid, zname, weather, ff)
                    b = loc_buckets.setdefault(bkey, {
                        'scene': scene,
                        'zone_id': zid,
                        'zone_name': zname,
                        'weather': weather or None,
                        'fast_forward': ff,
                        'dfps': [],
                        'gfps': [],
                        'p95': [],
                        'drops': 0,
                    })
                    if 'bw2.display.fps' in win:
                        b['dfps'].append(float(win['bw2.display.fps']))
                    if 'bw2.game.fps' in win:
                        b['gfps'].append(float(win['bw2.game.fps']))
                    if 'bw2.display.lcd_upper_p95_ms' in win:
                        b['p95'].append(float(win['bw2.display.lcd_upper_p95_ms']))
                    elif isinstance(win.get('bw2.display.lcd_upper_interval_ms'), dict):
                        h = win['bw2.display.lcd_upper_interval_ms']
                        if h.get('count', 0) > 0 and h.get('p95', 0) > 0:
                            b['p95'].append(float(h['p95']))
                    b['drops'] += int(win.get('bw2.display.upper_present_dropped_window', 0))

    def stats(vals: list[float]) -> dict | None:
        if not vals:
            return None
        return {
            'samples': len(vals),
            'min': round(min(vals), 2),
            'p50': round(statistics.median(vals), 2),
            'max': round(max(vals), 2),
        }

    by_location: list[dict] = []
    for b in loc_buckets.values():
        by_location.append({
            'scene': b['scene'],
            'zone_id': b['zone_id'],
            'zone_name': b['zone_name'],
            'weather': b['weather'],
            'fast_forward': b['fast_forward'],
            'display_fps': stats(b['dfps']),
            'game_fps': stats(b['gfps']),
            'lcd_upper_p95_max_ms': round(max(b['p95']), 2) if b['p95'] else None,
            'upper_drops': b['drops'],
        })
    by_location.sort(key=lambda x: ((x['display_fps'] or {}).get('min', 999.0), -(x['display_fps'] or {}).get('samples', 0)))

    return {
        'format': 'otlp/json-v1',
        'resource': resource,
        'latest_context': latest_context,
        'by_location': by_location,
        'overlays_loaded': overlays,
        'overlay_counts': overlay_counts,
        'captures': captures,
        'shots': shots,
        'display_fps': stats(display_fps),
        'game_fps': stats(game_fps),
        'game_wait_ms_max': round(max(wait_ms), 2) if wait_ms else None,
        'lcd_upper_p95_ms': stats(lcd_upper_p95),
        'lcd_upper_max_ms': round(max(lcd_upper_max), 2) if lcd_upper_max else None,
        'upper_present_dropped_total': upper_drops_total,
        'linear_free_min_kb': round(min(linear_free_kb), 1) if linear_free_kb else None,
        'sound_underruns_total': underruns_total,
        'crashes': crashes,
        'fatal_lines': fatal_lines,
        'metric_windows_count': len(metric_windows),
        'logs_count': len(logs),
        'logs_by_severity': logs_by_severity,
        'logs_by_subsystem': logs_by_subsystem,
        'spans_count': len(spans),
        'spans_by_name': spans_by_name,
        'exemplars_count': len(exemplars),
        '_metric_windows': metric_windows,
        '_spans': spans,
        '_logs': logs,
        '_exemplars': exemplars,
    }


def extract_searchable_log_text(text: str) -> str:
    """Return human-searchable text reconstructed from OTLP/JSON LogRecords for must_contain checks."""
    out: list[str] = []
    for obj in iter_otel_records(text):
        for rl in obj.get('resourceLogs', ()):
            for sl in rl.get('scopeLogs', ()):
                for lr in sl.get('logRecords', ()):
                    body = lr.get('body', {}).get('stringValue', '')
                    attrs = attrs_to_dict(lr.get('attributes'))
                    subsys = attrs.get('bw2.subsystem', '')
                    if subsys:
                        out.append(f'[{subsys}] {body}')
                    else:
                        out.append(body)
    return '\n'.join(out)


def _compact_context(ctx: dict | None) -> dict:
    if not ctx:
        return {}
    keys = (
        'game.scene', 'game.zone.id', 'game.zone.name', 'game.zone.parent_id', 'game.zone.parent_name',
        'game.zone.area_id', 'game.player.x', 'game.player.y', 'game.player.z',
        'game.player.world_x', 'game.player.world_y', 'game.player.world_z',
        'game.player.facing', 'game.player.move_mode', 'game.player.on_rail',
        'game.weather', 'game.season', 'game.time_of_day', 'game.clock.time',
        'audio.bgm.id', 'audio.bgm.name',
        'field.actors.visible', 'field.sprites', 'field.sprites_named',
        'game.battle.active', 'game.battle.kind', 'game.battle.style',
        'game.battle.sprites', 'game.battle.sprites_named',
        'game.battle.move_active', 'game.battle.move_id', 'game.battle.move_name',
        'gfx.oam.engine_a_sprites', 'gfx.oam.engine_b_sprites',
        'speed.fast_forward', 'gfx.stereo_active', 'gfx.smooth_3d', 'gfx.wide',
        'gfx.lower_menu', 'gfx.field_effect', 'game.overlays',
    )
    return {k: ctx[k] for k in keys if k in ctx}


def find_fps_dips(parsed: dict) -> list[dict]:
    """Identify every FPS dip, stall, hitch, speed transition, and LCD drop window with location & conditions."""
    findings: list[dict] = []
    for w in parsed.get('_metric_windows', ()):
        speed = float(w.get('bw2.speed.multiplier', 1.0))
        dfps = float(w.get('bw2.display.fps', 0.0))
        expected_min = 27.0 if speed > 1.1 else 55.0
        upper_h = w.get('bw2.display.lcd_upper_interval_ms') or {}
        p95_val = float(w.get('bw2.display.lcd_upper_p95_ms', 0.0))
        if p95_val == 0.0 and isinstance(upper_h, dict):
            p95_val = float(upper_h.get('p95', 0.0))
        max_val = float(w.get('bw2.display.lcd_upper_max_ms', 0.0))
        if max_val == 0.0 and isinstance(upper_h, dict):
            max_val = float(upper_h.get('max', 0.0))
        drops = int(w.get('bw2.display.upper_present_dropped_window', 0))
        if w.get('bw2.display.upper_idle') and not drops:
            continue
        if (dfps > 0.0 and dfps < expected_min) or drops > 0 or (
            p95_val > (36.0 if speed > 1.1 else 20.0)
        ):
            item = {
                'kind': 'metric_dip',
                'frame': w.get('bw2.frame', 0),
                'speed_x': speed,
                'display_fps': round(dfps, 2),
                'game_fps': round(float(w.get('bw2.game.fps', 0.0)), 2),
                'build_ms': round(float(w.get('bw2.display.build_ms', 0.0)), 2),
                'gpu_ms': round(float(w.get('bw2.display.gpu_ms', 0.0)), 2),
                'lcd_upper_p95_ms': round(p95_val, 2) if p95_val > 0.0 else None,
                'lcd_upper_max_ms': round(max_val, 2) if max_val > 0.0 else None,
                'upper_drops': drops,
            }
            ctx = _compact_context(w.get('context'))
            if ctx:
                item['context'] = ctx
            findings.append(item)
    for sp in parsed.get('_spans', ()):
        if sp['status_code'] == 2 or sp['name'] in (
            'bw2.game.stall', 'bw2.port.stall', 'bw2.display.hitch',
            'bw2.display.late_3d', 'bw2.speed.transition', 'bw2.pak.miss_burst',
            'bw2.crash.exception', 'bw2.crash.terminate', 'bw2.crash.abort',
        ):
            findings.append({
                'kind': 'span',
                'name': sp['name'],
                'traceId': sp['traceId'],
                'spanId': sp['spanId'],
                'frame': sp['frame'],
                'duration_ms': sp['duration_ms'],
                'status': sp['status_message'],
                'attributes': sp['attributes'],
            })
    findings.sort(key=lambda x: x.get('frame', 0))
    return findings


def forward_otlp_payload(endpoint: str, payload: dict) -> tuple[bool, str]:
    """POST an OTLP/JSON object to an OTLP/HTTP Collector (/v1/{logs,metrics,traces})."""
    base = endpoint.rstrip('/')
    if 'resourceMetrics' in payload:
        url = f'{base}/v1/metrics'
    elif 'resourceSpans' in payload:
        url = f'{base}/v1/traces'
    elif 'resourceLogs' in payload:
        url = f'{base}/v1/logs'
    else:
        return False, 'unknown OTLP payload'
    data = json.dumps(payload, separators=(',', ':')).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return 200 <= resp.status < 300, f'{resp.status}'
    except urllib.error.URLError as exc:
        return False, str(exc)


def _ws_connect(host: str, port: int, path: str) -> socket.socket:
    sock = socket.create_connection((host, port), timeout=10)
    key = base64.b64encode(os.urandom(16)).decode('ascii')
    req = (
        f'GET {path} HTTP/1.1\r\n'
        f'Host: {host}:{port}\r\n'
        f'Upgrade: websocket\r\n'
        f'Connection: Upgrade\r\n'
        f'Sec-WebSocket-Key: {key}\r\n'
        f'Sec-WebSocket-Version: 13\r\n\r\n'
    )
    sock.sendall(req.encode('ascii'))
    buf = b''
    while b'\r\n\r\n' not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            raise ConnectionError('WebSocket handshake closed')
        buf += chunk
    head = buf.split(b'\r\n\r\n', 1)[0].decode('latin1')
    if '101 ' not in head.splitlines()[0]:
        raise ConnectionError(f'WebSocket handshake rejected: {head.splitlines()[0]}')
    expected = base64.b64encode(
        hashlib.sha1((key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode('ascii')).digest()
    ).decode('ascii')
    if expected not in head:
        raise ConnectionError('Invalid Sec-WebSocket-Accept header')
    return sock


def _ws_send_text(sock: socket.socket, text: str) -> None:
    payload = text.encode('utf-8')
    mask = os.urandom(4)
    hdr = bytearray([0x81])
    n = len(payload)
    if n < 126:
        hdr.append(0x80 | n)
    elif n < 65536:
        hdr.append(0x80 | 126)
        hdr.extend(struct.pack('!H', n))
    else:
        hdr.append(0x80 | 127)
        hdr.extend(struct.pack('!Q', n))
    hdr.extend(mask)
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    sock.sendall(bytes(hdr) + masked)


def _ws_recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise EOFError('WebSocket closed')
        buf.extend(chunk)
    return bytes(buf)


def _ws_recv_message(sock: socket.socket) -> str | None:
    parts: list[bytes] = []
    while True:
        b1, b2 = _ws_recv_exact(sock, 2)
        fin = (b1 & 0x80) != 0
        op = b1 & 0x0F
        masked = (b2 & 0x80) != 0
        plen = b2 & 0x7F
        if plen == 126:
            plen = struct.unpack('!H', _ws_recv_exact(sock, 2))[0]
        elif plen == 127:
            plen = struct.unpack('!Q', _ws_recv_exact(sock, 8))[0]
        mask = _ws_recv_exact(sock, 4) if masked else b''
        data = _ws_recv_exact(sock, plen) if plen else b''
        if masked:
            data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        if op == 0x8:
            return None
        if op == 0x9:  # PING -> PONG
            pong_mask = os.urandom(4)
            hdr = bytearray([0x8A, 0x80 | len(data)]) + pong_mask
            sock.sendall(bytes(hdr) + bytes(b ^ pong_mask[i % 4] for i, b in enumerate(data)))
            continue
        if op in (0x0, 0x1):
            parts.append(data)
            if fin:
                return b''.join(parts).decode('utf-8', errors='replace')


MDNS_CLI_NAMES = ('pokebw.local', 'pokebw-2.local', 'pokebw-3.local')


def _parse_host_port(spec: str, default_port: int = 8765) -> tuple[str, int]:
    spec = spec.removeprefix('http://').removeprefix('https://').removeprefix('ws://').removeprefix('wss://')
    spec = spec.split('/', 1)[0]
    if ':' in spec:
        h, p = spec.rsplit(':', 1)
        return h, int(p)
    return spec, default_port


def _resolve_mdns_one(name: str, port: int) -> tuple[str, str, int] | None:
    try:
        infos = socket.getaddrinfo(name, port, socket.AF_INET, socket.SOCK_STREAM)
    except OSError:
        return None
    for info in infos:
        return (name, str(info[4][0]), port)
    return None


def _discover_mdns_hosts(port: int = 8765, *, first_only: bool = False) -> list[tuple[str, str, int]]:
    """Resolve 3DS mDNS hostnames (pokebw.local .. pokebw-3.local) for CLI tooling."""
    found: list[tuple[str, str, int]] = []
    seen_ips: set[str] = set()
    if first_only:
        for name in MDNS_CLI_NAMES:
            hit = _resolve_mdns_one(name, port)
            if hit is not None:
                return [hit]
        return []
    with ThreadPoolExecutor(max_workers=len(MDNS_CLI_NAMES)) as pool:
        for hit in pool.map(lambda n: _resolve_mdns_one(n, port), MDNS_CLI_NAMES):
            if hit is not None and hit[1] not in seen_ips:
                seen_ips.add(hit[1])
                found.append(hit)
    return found


def _resolve_cli_host_port(spec: str | None, default_port: int = 8765) -> tuple[str, int]:
    if spec:
        return _parse_host_port(spec, default_port)
    found = _discover_mdns_hosts(default_port, first_only=True)
    if found:
        name, ip, port = found[0]
        print(f'[mDNS] Resolved {name} -> {ip}:{port}', file=sys.stderr)
        return ip, port
    raise SystemExit(
        'Could not resolve pokebw.local via mDNS. Ensure 3DS LiveSync is ON on the same Wi-Fi, '
        'or pass --host <3ds-lan-ip>:8765.'
    )


def cmd_discover(args: argparse.Namespace) -> int:
    found = _discover_mdns_hosts(args.port)
    if not found:
        print('No 3DS LiveSync device found via mDNS (pokebw.local).', file=sys.stderr)
        return 1
    results = []
    for name, ip, port in found:
        entry: dict[str, object] = {'mdns': name, 'ip': ip, 'port': port}
        try:
            with urllib.request.urlopen(f'http://{ip}:{port}/api/v1/health', timeout=2) as resp:
                entry['health'] = json.loads(resp.read().decode('utf-8', errors='replace'))
        except Exception:
            entry['health'] = None
        results.append(entry)
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            ok = bool((r.get('health') or {}).get('ok'))
            print(f'{r["mdns"]:16s}  {r["ip"]}:{r["port"]}  health={"ok" if ok else "unreachable"}')
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    text = Path(args.file).read_text(encoding='utf-8', errors='ignore')
    parsed = parse_otel_telemetry(text)
    public = {k: v for k, v in parsed.items() if not k.startswith('_')}
    if args.json:
        print(json.dumps(public, indent=2))
        return 0
    print(f'Resource:  {public["resource"]}')
    print(f'Signals:   metrics={public["metric_windows_count"]} spans={public["spans_count"]} logs={public["logs_count"]}')
    print(f'Display:   {public["display_fps"]} | LCD upper p95={public["lcd_upper_p95_ms"]} max={public["lcd_upper_max_ms"]} ms | drops={public["upper_present_dropped_total"]}')
    print(f'Game:      {public["game_fps"]} | max draw wait={public["game_wait_ms_max"]} ms | underruns={public["sound_underruns_total"]}')
    print(f'Memory:    min linear free={public["linear_free_min_kb"]} KB')
    print(f'Spans:     {public["spans_by_name"]}')
    if public.get('by_location'):
        print('By Location & Conditions:')
        for loc in public['by_location'][:20]:
            zstr = f'{loc["zone_name"]}({loc["zone_id"]})' if loc['zone_id'] is not None else '-'
            wstr = f' weather={loc["weather"]}' if loc.get('weather') else ''
            ffstr = ' FF' if loc.get('fast_forward') else ''
            df = loc.get('display_fps') or {}
            gf = loc.get('game_fps') or {}
            print(
                f'  scene={loc["scene"]:10s} zone={zstr:28s}{wstr}{ffstr} | '
                f'n={df.get("samples",0)} disp={df.get("min",0):.1f}/{df.get("p50",0):.1f}/{df.get("max",0):.1f}fps '
                f'game={gf.get("p50",0):.1f}fps p95max={loc.get("lcd_upper_p95_max_ms")}ms drops={loc.get("upper_drops",0)}'
            )
    if public.get('crashes'):
        print(f'CRASHES ({len(public["crashes"])}):')
        for cr in public['crashes']:
            print(f'  [{cr["name"]} F{cr["frame"]}] {cr["status_message"]} {json.dumps(cr["attributes"], separators=(",", ":"))}')
    if public['fatal_lines']:
        print(f'FATAL ({len(public["fatal_lines"])}):')
        for ln in public['fatal_lines'][:10]:
            print(f'  {ln}')
    return 0


def cmd_dips(args: argparse.Namespace) -> int:
    text = Path(args.file).read_text(encoding='utf-8', errors='ignore')
    parsed = parse_otel_telemetry(text)
    dips = find_fps_dips(parsed)
    if args.json:
        print(json.dumps(dips, indent=2))
        return 0
    print(f'Found {len(dips)} anomaly/dip events:')
    for item in dips[: args.limit]:
        print(' ', json.dumps(item, separators=(',', ':')))
    return 0


def cmd_pull(args: argparse.Namespace) -> int:
    host, port = _resolve_cli_host_port(args.host)
    url = f'http://{host}:{port}/api/v1/otel/export'
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = resp.read()
    out.write_bytes(data)
    print(f'Downloaded {len(data):,} bytes from {url} -> {out}')
    return 0


def cmd_forward(args: argparse.Namespace) -> int:
    text = Path(args.file).read_text(encoding='utf-8', errors='ignore')
    ok_count = 0
    err_count = 0
    recent = RecentSpans()
    for obj in iter_otel_records(text):
        obj, pending = recent.filter(obj)
        if obj is None:
            continue
        ok, status = forward_otlp_payload(args.endpoint, obj)
        if ok:
            recent.accept(pending)
            ok_count += 1
        else:
            err_count += 1
            if err_count <= 5:
                print(f'forward error: {status}', file=sys.stderr)
    print(f'Forwarded {ok_count} OTLP/JSON batches to {args.endpoint} ({err_count} errors)')
    return 0 if err_count == 0 else 1


def cmd_live(args: argparse.Namespace) -> int:
    host, port = _resolve_cli_host_port(args.host)
    recent = RecentSpans()
    sock = _ws_connect(host, port, '/ws/otel')
    sock.settimeout(None)
    save_fp = Path(args.save).open('a', encoding='utf-8') if args.save else None
    try:
        _ws_send_text(sock, json.dumps({'type': 'sync_time', 'utcUnixSec': int(time.time())}))
        if args.trace_sample is not None:
            _ws_send_text(sock, json.dumps({'type': 'trace_sample', 'every': args.trace_sample}))
        if args.verbose is not None:
            _ws_send_text(sock, json.dumps({'type': 'verbose', 'enabled': bool(args.verbose)}))
        if args.profile_gpu:
            _ws_send_text(sock, json.dumps({'type': 'profile_gpu'}))
        print(f'Connected to ws://{host}:{port}/ws/otel (Ctrl+C to stop)', flush=True)
        while True:
            msg = _ws_recv_message(sock)
            if msg is None:
                break
            obj = json.loads(msg)
            mtype = obj.get('type')
            otlp = obj.get('otlp')
            if otlp is not None:
                if save_fp is not None:
                    save_fp.write(json.dumps(otlp, separators=(',', ':')) + '\n')
                    save_fp.flush()
                if args.otlp_forward:
                    batch, pending = recent.filter(otlp)
                    if batch is not None and forward_otlp_payload(args.otlp_forward, batch)[0]:
                        recent.accept(pending)
            if mtype == 'otel_hello':
                print(f'[HELLO] {obj}', flush=True)
            elif mtype == 'otel_metrics' and otlp:
                parsed = parse_otel_telemetry(json.dumps(otlp))
                w = parsed['_metric_windows'][0] if parsed['_metric_windows'] else {}
                uh = w.get('bw2.display.lcd_upper_interval_ms') or {}
                ctx = _enrich_zone_attrs(dict(obj.get('context') or w.get('context') or {}))
                loc = ''
                if ctx:
                    sc = ctx.get('game.scene', '')
                    if ctx.get('game.in_game') or 'game.zone.id' in ctx:
                        spr_s = ctx.get('game.battle.sprites_named') or ctx.get('field.sprites_named') or ''
                        mv_s = f' move={ctx.get("game.battle.move_name")}' if ctx.get('game.battle.move_active') else ''
                        clk_s = f' {ctx.get("game.clock.time")}' if ctx.get('game.clock.time') else ''
                        loc = (
                            f' [{sc} {ctx.get("game.zone.name","")}({ctx.get("game.zone.id","")}) '
                            f'({ctx.get("game.player.x",0)},{ctx.get("game.player.y",0)},{ctx.get("game.player.z",0)}) '
                            f'{ctx.get("game.weather","")}{clk_s}{mv_s}'
                            f'{(" spr=" + spr_s[:40]) if spr_s else ""}]'
                        )
                    elif sc:
                        loc = f' [{sc}]'
                p95_v = w.get('bw2.display.lcd_upper_p95_ms', uh.get('p95', 0) if isinstance(uh, dict) else 0)
                max_v = w.get('bw2.display.lcd_upper_max_ms', uh.get('max', 0) if isinstance(uh, dict) else 0)
                print(
                    f'[METRICS F{w.get("bw2.frame",0)}]{loc} disp={w.get("bw2.display.fps",0):.1f}fps '
                    f'game={w.get("bw2.game.fps",0):.1f}fps speed={w.get("bw2.speed.multiplier",1):.1f}x '
                    f'build={w.get("bw2.display.build_ms",0):.1f}ms gpu={w.get("bw2.display.gpu_ms",0):.1f}ms '
                    f'lcd_p95={float(p95_v):.2f}ms '
                    f'lcd_max={float(max_v):.2f}ms '
                    f'drops={w.get("bw2.display.upper_present_dropped_window",0)}',
                    flush=True,
                )
            elif mtype == 'otel_traces' and otlp:
                for rs in otlp.get('resourceSpans', ()):
                    for ss in rs.get('scopeSpans', ()):
                        for sp in ss.get('spans', ()):
                            dur = (int(sp['endTimeUnixNano']) - int(sp['startTimeUnixNano'])) / 1e6
                            a = attrs_to_dict(sp.get('attributes'))
                            print(f'[SPAN F{a.get("bw2.frame",0)}] {sp["name"]} {dur:.2f}ms status={sp.get("status",{}).get("code",0)} {a}', flush=True)
            elif mtype == 'otel_logs' and otlp:
                for rl in otlp.get('resourceLogs', ()):
                    for sl in rl.get('scopeLogs', ()):
                        for lr in sl.get('logRecords', ()):
                            a = attrs_to_dict(lr.get('attributes'))
                            print(f'[LOG F{a.get("bw2.frame",0)}] {lr.get("severityText","INFO")} [{a.get("bw2.subsystem","")}] {lr.get("body",{}).get("stringValue","")}', flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        if save_fp is not None:
            save_fp.close()
        sock.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)

    ps = sub.add_parser('summary', help='Summarize an OTLP/JSON telemetry.otel.jsonl file')
    ps.add_argument('file')
    ps.add_argument('--json', action='store_true')
    ps.set_defaults(func=cmd_summary)

    pd = sub.add_parser('dips', help='List FPS dips, stalls, hitches, and speed transitions')
    pd.add_argument('file')
    pd.add_argument('--limit', type=int, default=100)
    pd.add_argument('--json', action='store_true')
    pd.set_defaults(func=cmd_dips)

    pdisc = sub.add_parser('discover', help='Find 3DS LiveSync devices on local Wi-Fi via mDNS (pokebw.local)')
    pdisc.add_argument('--port', type=int, default=8765)
    pdisc.add_argument('--json', action='store_true')
    pdisc.set_defaults(func=cmd_discover)

    pp = sub.add_parser('pull', help='Download telemetry.otel.jsonl from 3DS LiveSync server')
    pp.add_argument('--host', default=None, help='3DS host[:port] (defaults to mDNS pokebw.local:8765)')
    pp.add_argument('--out', default='telemetry.otel.jsonl')
    pp.set_defaults(func=cmd_pull)

    pf = sub.add_parser('forward', help='Replay telemetry.otel.jsonl to an OTLP/HTTP collector')
    pf.add_argument('file')
    pf.add_argument('--endpoint', default='http://localhost:4318')
    pf.set_defaults(func=cmd_forward)

    pl = sub.add_parser('live', help='Stream live OTel metrics/traces/logs over LiveSync /ws/otel')
    pl.add_argument('--host', default=None, help='3DS host[:port] (defaults to mDNS pokebw.local:8765)')
    pl.add_argument('--save', help='Optionally append raw OTLP/JSON lines to file')
    pl.add_argument('--otlp-forward', help='Optionally forward live OTLP/JSON to OTLP/HTTP collector')
    pl.add_argument('--trace-sample', type=int, help='Set frame trace sampling cadence on 3DS')
    pl.add_argument('--verbose', dest='verbose', action='store_true', default=None,
                    help='Enable verbose OTel TRACE + per-frame input/position telemetry on 3DS')
    pl.add_argument('--no-verbose', dest='verbose', action='store_false',
                    help='Disable verbose OTel telemetry on 3DS')
    pl.add_argument('--profile-gpu', action='store_true', help='Request immediate GPU pass trace span')
    pl.set_defaults(func=cmd_live)

    return p


def main() -> int:
    args = build_parser().parse_args()
    return int(args.func(args))


if __name__ == '__main__':
    raise SystemExit(main())
