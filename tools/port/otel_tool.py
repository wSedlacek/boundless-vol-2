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


def _kv_str(k: str, v: str) -> dict:
    return {'key': k, 'value': {'stringValue': v}}


def _kv_int(k: str, v: int) -> dict:
    return {'key': k, 'value': {'intValue': str(int(v))}}


def _kv_dbl(k: str, v: float) -> dict:
    return {'key': k, 'value': {'doubleValue': round(float(v), 4)}}


def _kv_bool(k: str, v: bool) -> dict:
    return {'key': k, 'value': {'boolValue': bool(v)}}


OTEL_SCHEMA_URL = 'https://opentelemetry.io/schemas/1.29.0'
OTEL_FRAME_BOUNDS = [4.0, 8.0, 12.0, 17.5, 22.0, 34.5, 51.0, 68.0, 100.0, 250.0]

_FACING_NAMES = {0: 'north', 1: 'south', 2: 'west', 3: 'east'}
_MOVE_MODE_NAMES = {0: 'walk', 1: 'bike', 2: 'surf', 3: 'dive', 4: 'rail'}
_SEASON_NAMES = {0: 'spring', 1: 'summer', 2: 'autumn', 3: 'winter'}
_DAY_PERIOD_NAMES = {0: 'morning', 1: 'day', 2: 'evening', 3: 'night', 4: 'late_night'}
_WEATHER_NAMES = {
    0: 'sunny', 1: 'snow', 2: 'rain', 3: 'sandstorm', 4: 'blizzard', 5: 'petals',
    6: 'thunderstorm', 7: 'gusty_rain', 8: 'diamond_dust', 9: 'tint',
    10: 'entralink_white', 11: 'entralink_black', 12: 'sandstorm_2',
    13: 'entralink_white_unvisited', 14: 'entralink_black_unvisited', 0xFFFF: 'none',
}
_DIFFICULTY_NAMES = {0: 'easy', 1: 'normal', 2: 'challenge'}
_BATTLE_KIND_NAMES = {1: 'wild', 2: 'trainer'}
_BATTLE_STYLE_NAMES = {0: 'single', 1: 'double', 2: 'triple', 3: 'rotation'}
_FILTER_2D_NAMES = {0: 'sharp', 1: 'nearest', 2: 'smooth', 3: 'scale2x', 4: 'xbrz'}
_FILTER_3D_NAMES = {0: 'off', 1: 'nearest', 2: 'smooth', 3: 'xbrz', 4: 'xbrz_smooth'}

_SUBSYS_EVENT_NAMES = {
    'crash': 'bw2.crash', 'context': 'bw2.context.snapshot', 'capture': 'bw2.capture',
    'shot': 'bw2.shot', 'options': 'bw2.options', 'livesync': 'bw2.livesync',
    'linkroom': 'bw2.linkroom', 'online': 'bw2.online', 'pak': 'bw2.pak', 'pakmiss': 'bw2.pak',
    'audio': 'bw2.audio', 'snd': 'bw2.audio', 'audio.bgm': 'bw2.audio.bgm', 'perf': 'bw2.perf',
    'gpu': 'bw2.gpu', 'gx3d': 'bw2.gpu', 'compose': 'bw2.compose', 'texcache': 'bw2.texcache',
    'render2d': 'bw2.render2d', '2d': 'bw2.render2d', 'hitch': 'bw2.display.hitch',
    'stall': 'bw2.stall', 'replay': 'bw2.replay', 'script': 'bw2.replay',
    'texstale': 'bw2.texture.stale', 'quit': 'bw2.lifecycle.quit', 'pokebw2': 'bw2.lifecycle',
    'save': 'bw2.save', 'card': 'bw2.save', 'extdata': 'bw2.extdata', 'nvram': 'bw2.nvram',
    'net': 'bw2.network', 'wm': 'bw2.network', 'udp': 'bw2.network', 'wide art': 'bw2.wideart',
    'bb2': 'bw2.boundless',
}

_SPAN_ERROR_TYPES = {
    'bw2.game.stall': 'game_stall', 'bw2.port.stall': 'port_stall',
    'bw2.display.hitch': 'display_hitch', 'bw2.display.late_3d': 'late_3d',
    'bw2.speed.transition': 'fast_forward_stepdown', 'bw2.audio.stream_refill': 'audio_stream_drop',
    'bw2.crash.exception': 'cpu_exception', 'bw2.crash.terminate': 'os_terminate',
    'bw2.crash.abort': 'sigabrt',
}


def _sev_text(num: int) -> str:
    if num >= 21:
        return 'FATAL'
    if num >= 17:
        return 'ERROR'
    if num >= 13:
        return 'WARN'
    if num >= 9:
        return 'INFO'
    if num >= 5:
        return 'DEBUG'
    return 'TRACE'


def _infer_event_name(subsys: str, body: str) -> str:
    if subsys in _SUBSYS_EVENT_NAMES:
        return _SUBSYS_EVENT_NAMES[subsys]
    if subsys.startswith(('game.', 'input.', 'battle.')):
        return f'bw2.{subsys}'
    if body.startswith('CRASH'):
        return 'bw2.crash'
    if 'overlay ' in body and ' loaded' in body:
        return 'bw2.overlay.load'
    if 'overlay ' in body and ' unloaded' in body:
        return 'bw2.overlay.unload'
    return 'bw2.log'


def _canonical_build_variant(build_var: str, raw_var: str) -> str:
    if build_var:
        lo = build_var.lower()
        if 'unwritten' in lo:
            return 'unwritten'
        if 'vol1' in lo:
            return 'bb2_vol1'
        if 'vol2' in lo:
            return 'bb2_vol1'
        if 'white' in lo:
            return 'white-2'
        if 'black' in lo:
            return 'black-2'
        return build_var
    if raw_var:
        lo = raw_var.lower()
        if 'unwritten' in lo:
            return 'unwritten'
        if 'vol1' in lo:
            return 'bb2_vol1'
        if 'vol2' in lo:
            return 'bb2_vol1'
        if 'white' in lo:
            return 'white-2'
        if 'boundless' not in lo and 'bb2' not in lo:
            return 'black-2'
    return ''


class _BinReader:
    __slots__ = ('data', 'pos', 'end')

    def __init__(self, data: bytes | memoryview, start: int = 0, end: int | None = None):
        self.data = data
        self.pos = start
        self.end = len(data) if end is None else end

    def unpack(self, fmt: str):
        sz = struct.calcsize(fmt)
        if self.pos + sz > self.end:
            raise ValueError('truncated B2OT record')
        res = struct.unpack_from(fmt, self.data, self.pos)
        self.pos += sz
        return res

    def u8(self) -> int:
        return self.unpack('<B')[0]

    def i8(self) -> int:
        return self.unpack('<b')[0]

    def u16(self) -> int:
        return self.unpack('<H')[0]

    def i16(self) -> int:
        return self.unpack('<h')[0]

    def u32(self) -> int:
        return self.unpack('<I')[0]

    def i32(self) -> int:
        return self.unpack('<i')[0]

    def u64(self) -> int:
        return self.unpack('<Q')[0]

    def i64(self) -> int:
        return self.unpack('<q')[0]

    def f64(self) -> float:
        return self.unpack('<d')[0]

    def raw(self, n: int) -> bytes:
        if self.pos + n > self.end:
            raise ValueError('truncated B2OT bytes')
        out = bytes(self.data[self.pos : self.pos + n])
        self.pos += n
        return out

    def str8(self) -> str:
        n = self.u8()
        return self.raw(n).decode('utf-8', errors='replace') if n else ''

    def str16(self) -> str:
        n = self.u16()
        return self.raw(n).decode('utf-8', errors='replace') if n else ''

    def attrs(self) -> list[dict]:
        cnt = self.u8()
        out: list[dict] = []
        for _ in range(cnt):
            atype = self.u8()
            key = self.str8()
            if atype == 1:
                out.append(_kv_int(key, self.i64()))
            elif atype == 2:
                out.append(_kv_dbl(key, self.f64()))
            elif atype == 3:
                out.append(_kv_bool(key, self.u8() != 0))
            else:
                out.append(_kv_str(key, self.str8()))
        return out

    def hist(self) -> dict:
        count, hsum, mn, mx, p50, p95, p99, lost = self.unpack('<QddddddI')
        buckets = list(self.unpack('<11I'))
        return {
            'count': count, 'sum': hsum, 'min': mn, 'max': mx,
            'p50': p50, 'p95': p95, 'p99': p99, 'lost': lost,
            'buckets': buckets,
        }

    def exemplar(self) -> dict:
        is_int = self.u8() != 0
        t_ns = self.u64()
        val = self.i64() if is_int else self.f64()
        tid = self.raw(16).hex()
        sid = self.raw(8).hex()
        ex = {'timeUnixNano': str(t_ns), 'traceId': tid, 'spanId': sid}
        if is_int:
            ex['asInt'] = str(val)
        else:
            ex['asDouble'] = round(val, 4)
        return ex


def _build_resource_obj(r: dict) -> dict:
    svc = r.get('serviceName') or 'bw2-3ds'
    ns = r.get('serviceNamespace') or 'pokebw-3ds'
    ver = r.get('serviceVersion') or 'unknown'
    inst = r.get('instanceId') or '00000000'
    raw_var = r.get('variant') or 'black-2'
    build_var = _canonical_build_variant(r.get('buildVariant', ''), raw_var)
    game_var = build_var or ('bb2_vol1' if 'boundless' in raw_var.lower() else raw_var)
    dev = r.get('deviceModel') or '3ds'
    prof = r.get('buildProfile') or 'release'
    model_id = 'KTR' if 'new' in dev.lower() else 'CTR'
    gv_lo = game_var.lower()
    if 'unwritten' in gv_lo:
        exec_name = 'unwritten.elf'
    elif 'vol1' in gv_lo:
        exec_name = 'bb2_vol1.elf'
    elif 'vol2' in gv_lo or 'bb2' in gv_lo or 'boundless' in gv_lo:
        exec_name = 'bb2_vol1.elf'
    elif 'white' in gv_lo:
        exec_name = 'white-2.elf'
    else:
        exec_name = 'black-2.elf'
    attrs = [
        _kv_str('service.name', svc),
        _kv_str('service.namespace', ns),
        _kv_str('service.version', ver),
        _kv_str('service.instance.id', inst),
        _kv_str('deployment.environment.name', prof),
        _kv_str('session.id', inst),
        _kv_str('rum.sessionId', inst),
        _kv_str('os.type', 'nintendo_3ds'),
        _kv_str('os.name', 'Nintendo 3DS Horizon OS'),
        _kv_str('host.arch', 'arm32'),
        _kv_str('device.manufacturer', 'Nintendo'),
        _kv_str('device.model.name', dev),
        _kv_str('device.model.identifier', model_id),
        _kv_str('process.executable.name', exec_name),
        _kv_str('game.variant', game_var),
    ]
    if build_var:
        attrs.append(_kv_str('build.variant', build_var))
    attrs.append(_kv_str('build.profile', prof))
    if r.get('pakSource'):
        attrs.append(_kv_str('storage.pak.source', r['pakSource']))
    attrs.extend([
        _kv_str('telemetry.sdk.name', 'nitro-otel-c'),
        _kv_str('telemetry.sdk.language', 'c'),
        _kv_str('telemetry.sdk.version', ver),
    ])
    return {'attributes': attrs}


class OtelBinDecoder:
    """Stateful decoder turning compact B2OT v1 binary frames into standard OTLP/JSON v1 dicts."""

    def __init__(self):
        self.raw_resource: dict = {
            'serviceName': 'bw2-3ds',
            'serviceNamespace': 'pokebw-3ds',
            'serviceVersion': 'unknown',
            'instanceId': '00000000',
            'variant': 'black-2',
            'buildVariant': '',
            'deviceModel': '3ds',
            'buildProfile': 'release',
            'pakSource': '',
        }
        self.resource_obj = _build_resource_obj(self.raw_resource)
        self.scope_obj = {'name': 'bw2-3ds', 'version': 'unknown'}
        self.last_context: dict = {}

    def _add_if_absent(self, attrs: list[dict], present: set[str], item: dict) -> None:
        if item['key'] not in present:
            attrs.append(item)

    def decode_frame(self, kind: int, flags_or_sev: int, payload: bytes | memoryview) -> dict | None:
        br = _BinReader(payload)
        if kind == 1:  # RESOURCE
            _seq = br.u32()
            self.raw_resource = {
                'serviceName': br.str8(),
                'serviceNamespace': br.str8(),
                'serviceVersion': br.str8(),
                'instanceId': br.str8(),
                'variant': br.str8(),
                'buildVariant': br.str8(),
                'deviceModel': br.str8(),
                'buildProfile': br.str8(),
                'pakSource': br.str8(),
            }
            self.resource_obj = _build_resource_obj(self.raw_resource)
            self.scope_obj = {'name': 'bw2-3ds', 'version': self.raw_resource['serviceVersion'] or 'unknown'}
            return None

        if kind == 2:  # LOG
            sev = flags_or_sev
            _seq = br.u32()
            time_ns = br.u64()
            obs_ns = br.u64()
            frame = br.u32()
            vblank = br.u32()
            lf = br.u8()
            tid_hex = ''
            sid_hex = ''
            if lf & 1:
                tid_hex = br.raw(16).hex()
                sid_hex = br.raw(8).hex()
            thread_name = br.str8()
            subsys = br.str8()
            body = br.str16()
            ctx_valid = (lf & 2) != 0
            ctx_in_game = (lf & 4) != 0
            ctx_on_rail = (lf & 8) != 0
            ctx_battle = (lf & 16) != 0
            ctx_move = (lf & 32) != 0
            ctx_ff = (lf & 64) != 0
            ctx_scene = ''
            ctx_fields: dict = {}
            if ctx_valid:
                ctx_scene = br.str8()
                if ctx_in_game:
                    zid, zpar, zarea, wid = br.unpack('<HHHH')
                    tx, ty, tz = br.unpack('<hhh')
                    px, py, pz = br.unpack('<iii')
                    facing, mmode, prot = br.unpack('<BBH')
                    ctx_fields = {
                        'zoneId': zid, 'zoneParentId': zpar, 'zoneAreaId': zarea, 'weatherId': wid,
                        'tileX': tx, 'tileY': ty, 'tileZ': tz, 'posX': px, 'posY': py, 'posZ': pz,
                        'facing': facing, 'moveMode': mmode, 'playerRotation': prot,
                    }
                    if ctx_on_rail:
                        rc, rf, rs = br.unpack('<HHh')
                        ctx_fields.update({'railComp': rc, 'railFront': rf, 'railSide': rs})
                    if ctx_move:
                        ctx_fields['battleMoveId'] = br.u16()
            explicit = br.attrs()
            present = {a['key'] for a in explicit}
            attrs: list[dict] = [
                _kv_str('bw2.subsystem', subsys or 'runtime'),
                _kv_int('bw2.frame', frame),
                _kv_int('bw2.vblank', vblank),
            ]
            if thread_name:
                attrs.append(_kv_str('thread.name', thread_name))
            if sev >= 17:
                self._add_if_absent(attrs, present, _kv_str('error.type', subsys or 'runtime'))
            self._add_if_absent(attrs, present, _kv_str('session.id', self.raw_resource['instanceId'] or '00000000'))
            if ctx_valid:
                if ctx_scene:
                    self._add_if_absent(attrs, present, _kv_str('game.scene', ctx_scene))
                if ctx_in_game:
                    self._add_if_absent(attrs, present, _kv_int('game.zone.id', ctx_fields['zoneId']))
                    if ctx_fields['zoneAreaId']:
                        self._add_if_absent(attrs, present, _kv_int('game.zone.area_id', ctx_fields['zoneAreaId']))
                    if ctx_fields['zoneParentId']:
                        self._add_if_absent(attrs, present, _kv_int('game.zone.parent_id', ctx_fields['zoneParentId']))
                    self._add_if_absent(attrs, present, _kv_int('game.player.x', ctx_fields['tileX']))
                    self._add_if_absent(attrs, present, _kv_int('game.player.y', ctx_fields['tileY']))
                    self._add_if_absent(attrs, present, _kv_int('game.player.z', ctx_fields['tileZ']))
                    if ctx_fields['posX'] or ctx_fields['posY'] or ctx_fields['posZ']:
                        self._add_if_absent(attrs, present, _kv_dbl('game.player.world_x', ctx_fields['posX'] / 4096.0))
                        self._add_if_absent(attrs, present, _kv_dbl('game.player.world_y', ctx_fields['posY'] / 4096.0))
                        self._add_if_absent(attrs, present, _kv_dbl('game.player.world_z', ctx_fields['posZ'] / 4096.0))
                    self._add_if_absent(attrs, present, _kv_str('game.player.facing', _FACING_NAMES.get(ctx_fields['facing'], 'unknown')))
                    self._add_if_absent(attrs, present, _kv_str('game.player.move_mode', _MOVE_MODE_NAMES.get(ctx_fields['moveMode'], 'unknown')))
                    if ctx_on_rail:
                        self._add_if_absent(attrs, present, _kv_bool('game.player.on_rail', True))
                        self._add_if_absent(attrs, present, _kv_int('game.player.rail.component_id', ctx_fields['railComp']))
                        self._add_if_absent(attrs, present, _kv_int('game.player.rail.front', ctx_fields['railFront']))
                        self._add_if_absent(attrs, present, _kv_int('game.player.rail.side', ctx_fields['railSide']))
                    if ctx_fields['weatherId'] != 0xFFFF:
                        self._add_if_absent(attrs, present, _kv_str('game.weather', _WEATHER_NAMES.get(ctx_fields['weatherId'], 'unknown')))
                    if ctx_battle:
                        self._add_if_absent(attrs, present, _kv_bool('game.battle.active', True))
                        if ctx_move and ctx_fields.get('battleMoveId'):
                            self._add_if_absent(attrs, present, _kv_int('game.battle.move_id', ctx_fields['battleMoveId']))
                self._add_if_absent(attrs, present, _kv_bool('speed.fast_forward', ctx_ff))
            attrs.extend(explicit)
            lr: dict = {
                'timeUnixNano': str(time_ns),
                'observedTimeUnixNano': str(obs_ns),
                'severityNumber': sev,
                'severityText': _sev_text(sev),
                'eventName': _infer_event_name(subsys, body),
                'body': {'stringValue': body},
                'attributes': attrs,
            }
            if tid_hex:
                lr['traceId'] = tid_hex
                lr['spanId'] = sid_hex
                lr['flags'] = 1
            return {
                'resourceLogs': [{
                    'resource': self.resource_obj,
                    'schemaUrl': OTEL_SCHEMA_URL,
                    'scopeLogs': [{
                        'scope': self.scope_obj,
                        'schemaUrl': OTEL_SCHEMA_URL,
                        'logRecords': [lr],
                    }],
                }]
            }

        if kind == 3:  # SPAN
            _seq = br.u32()
            tid_hex = br.raw(16).hex()
            sid_hex = br.raw(8).hex()
            sf, skind, status_code, event_count = br.unpack('<BBBB')
            frame, vblank = br.unpack('<II')
            start_ns, end_ns = br.unpack('<QQ')
            parent_hex = br.raw(8).hex() if (sf & 1) else ''
            thread_name = br.str8()
            name = br.str8()
            status_msg = br.str8() if (sf & 128) else ''

            ctx_valid = (sf & 2) != 0
            ctx_in_game = (sf & 4) != 0
            ctx_on_rail = (sf & 8) != 0
            ctx_battle = (sf & 16) != 0
            ctx_move = (sf & 32) != 0
            ctx_clock = (sf & 64) != 0
            sctx: dict = {}
            if ctx_valid:
                rt_bits, speed_tenths, oam_a, oam_b, batt = br.unpack('<BHBBB')
                sctx = {
                    'rtBits': rt_bits, 'speedTenths': speed_tenths,
                    'oamA': oam_a, 'oamB': oam_b, 'batt': batt,
                    'scene': br.str8(), 'overlays': br.str8(),
                }
                if ctx_in_game:
                    zid, zpar, zarea, wid, bgm = br.unpack('<HHHHH')
                    tx, ty, tz = br.unpack('<hhh')
                    px, py, pz = br.unpack('<iii')
                    facing, mmode, season, tod, vis_act, prot = br.unpack('<BBBBBH')
                    sctx.update({
                        'zoneId': zid, 'zoneParentId': zpar, 'zoneAreaId': zarea,
                        'weatherId': wid, 'bgmId': bgm, 'tileX': tx, 'tileY': ty, 'tileZ': tz,
                        'posX': px, 'posY': py, 'posZ': pz, 'facing': facing, 'moveMode': mmode,
                        'season': season, 'timeOfDay': tod, 'visAct': vis_act, 'rot': prot,
                    })
                    if ctx_clock:
                        sctx['clockH'], sctx['clockM'] = br.unpack('<BB')
                    if ctx_on_rail:
                        sctx['railComp'], sctx['railFront'], sctx['railSide'] = br.unpack('<HHh')
                    if ctx_battle:
                        sctx['bKind'], sctx['bStyle'], sctx['bSprCnt'] = br.unpack('<BBB')
                        if ctx_move:
                            sctx['bMoveId'] = br.u16()
                    sctx['sprites'] = br.str8()

            explicit = br.attrs()
            events: list[dict] = []
            for _ in range(event_count):
                ev_t = br.u64()
                ev_name = br.str8()
                ev_attrs = br.attrs()
                ev_obj: dict = {'timeUnixNano': str(ev_t), 'name': ev_name}
                if ev_attrs:
                    ev_obj['attributes'] = ev_attrs
                events.append(ev_obj)

            present = {a['key'] for a in explicit}
            attrs = [_kv_int('bw2.frame', frame), _kv_int('bw2.vblank', vblank)]
            if thread_name:
                attrs.append(_kv_str('thread.name', thread_name))
            self._add_if_absent(attrs, present, _kv_str('session.id', self.raw_resource['instanceId'] or '00000000'))
            if status_code == 2:
                self._add_if_absent(attrs, present, _kv_str('error.type', _SPAN_ERROR_TYPES.get(name, name)))
            if ctx_valid:
                if sctx['scene']:
                    self._add_if_absent(attrs, present, _kv_str('game.scene', sctx['scene']))
                if ctx_in_game:
                    self._add_if_absent(attrs, present, _kv_int('game.zone.id', sctx['zoneId']))
                    if sctx['zoneAreaId']:
                        self._add_if_absent(attrs, present, _kv_int('game.zone.area_id', sctx['zoneAreaId']))
                    if sctx['zoneParentId']:
                        self._add_if_absent(attrs, present, _kv_int('game.zone.parent_id', sctx['zoneParentId']))
                    self._add_if_absent(attrs, present, _kv_int('game.player.x', sctx['tileX']))
                    self._add_if_absent(attrs, present, _kv_int('game.player.y', sctx['tileY']))
                    self._add_if_absent(attrs, present, _kv_int('game.player.z', sctx['tileZ']))
                    if sctx['posX'] or sctx['posY'] or sctx['posZ']:
                        self._add_if_absent(attrs, present, _kv_dbl('game.player.world_x', sctx['posX'] / 4096.0))
                        self._add_if_absent(attrs, present, _kv_dbl('game.player.world_y', sctx['posY'] / 4096.0))
                        self._add_if_absent(attrs, present, _kv_dbl('game.player.world_z', sctx['posZ'] / 4096.0))
                    self._add_if_absent(attrs, present, _kv_str('game.player.facing', _FACING_NAMES.get(sctx['facing'], 'unknown')))
                    self._add_if_absent(attrs, present, _kv_str('game.player.move_mode', _MOVE_MODE_NAMES.get(sctx['moveMode'], 'unknown')))
                    if ctx_on_rail:
                        self._add_if_absent(attrs, present, _kv_bool('game.player.on_rail', True))
                        self._add_if_absent(attrs, present, _kv_int('game.player.rail.component_id', sctx['railComp']))
                        self._add_if_absent(attrs, present, _kv_int('game.player.rail.front', sctx['railFront']))
                        self._add_if_absent(attrs, present, _kv_int('game.player.rail.side', sctx['railSide']))
                    if sctx['weatherId'] != 0xFFFF:
                        self._add_if_absent(attrs, present, _kv_str('game.weather', _WEATHER_NAMES.get(sctx['weatherId'], 'unknown')))
                    self._add_if_absent(attrs, present, _kv_str('game.season', _SEASON_NAMES.get(sctx['season'], 'unknown')))
                    self._add_if_absent(attrs, present, _kv_str('game.time_of_day', _DAY_PERIOD_NAMES.get(sctx['timeOfDay'], 'unknown')))
                    if ctx_clock:
                        self._add_if_absent(attrs, present, _kv_str('game.clock.time', f"{sctx['clockH']:02d}:{sctx['clockM']:02d}"))
                    if sctx['bgmId']:
                        self._add_if_absent(attrs, present, _kv_int('audio.bgm.id', sctx['bgmId']))
                    if sctx['sprites']:
                        self._add_if_absent(attrs, present, _kv_str('game.sprites', sctx['sprites']))
                    if sctx['visAct'] > 0:
                        self._add_if_absent(attrs, present, _kv_int('field.actors.visible', sctx['visAct']))
                    self._add_if_absent(attrs, present, _kv_bool('game.battle.active', ctx_battle))
                    if ctx_battle:
                        self._add_if_absent(attrs, present, _kv_str('game.battle.kind', _BATTLE_KIND_NAMES.get(sctx['bKind'], 'none')))
                        self._add_if_absent(attrs, present, _kv_str('game.battle.style', _BATTLE_STYLE_NAMES.get(sctx['bStyle'], 'unknown')))
                        self._add_if_absent(attrs, present, _kv_int('game.battle.sprite_count', sctx['bSprCnt']))
                        if ctx_move and sctx.get('bMoveId'):
                            self._add_if_absent(attrs, present, _kv_int('game.battle.move_id', sctx['bMoveId']))
                rb = sctx['rtBits']
                self._add_if_absent(attrs, present, _kv_bool('speed.fast_forward', bool(rb & 1)))
                self._add_if_absent(attrs, present, _kv_dbl('speed.multiplier', sctx['speedTenths'] / 10.0))
                self._add_if_absent(attrs, present, _kv_bool('gfx.stereo_active', bool(rb & 2)))
                self._add_if_absent(attrs, present, _kv_bool('gfx.smooth_3d', bool(rb & 4)))
                self._add_if_absent(attrs, present, _kv_bool('gfx.wide', bool(rb & 8)))
                self._add_if_absent(attrs, present, _kv_bool('gfx.fps60', bool(rb & 16)))
                self._add_if_absent(attrs, present, _kv_bool('gfx.field_effect', bool(rb & 32)))
                self._add_if_absent(attrs, present, _kv_bool('gfx.lower_menu', bool(rb & 64)))
                self._add_if_absent(attrs, present, _kv_int('gfx.oam.engine_a_sprites', sctx['oamA']))
                self._add_if_absent(attrs, present, _kv_int('gfx.oam.engine_b_sprites', sctx['oamB']))
                self._add_if_absent(attrs, present, _kv_int('device.battery.level', sctx['batt']))
                if sctx['overlays']:
                    self._add_if_absent(attrs, present, _kv_str('game.overlays', sctx['overlays']))
            attrs.extend(explicit)
            sp: dict = {
                'traceId': tid_hex,
                'spanId': sid_hex,
                'flags': 1,
                'name': name,
                'kind': skind,
                'startTimeUnixNano': str(start_ns),
                'endTimeUnixNano': str(end_ns),
                'attributes': attrs,
                'status': {'code': status_code},
            }
            if parent_hex:
                sp['parentSpanId'] = parent_hex
            if events:
                sp['events'] = events
            if status_code == 2 and status_msg:
                sp['status']['message'] = status_msg
            return {
                'resourceSpans': [{
                    'resource': self.resource_obj,
                    'schemaUrl': OTEL_SCHEMA_URL,
                    'scopeSpans': [{
                        'scope': self.scope_obj,
                        'schemaUrl': OTEL_SCHEMA_URL,
                        'spans': [sp],
                    }],
                }]
            }

        if kind == 4:  # METRICS
            _seq = br.u32()
            t_s, t_w, t_n = br.unpack('<QQQ')
            frame, vblank = br.unpack('<II')
            _win_sec = br.f64()
            p_flags, geo_core, _gpu_core, active_drawers = br.unpack('<BbbB')
            remaster = (p_flags & 1) != 0
            has_geo = (p_flags & 2) != 0
            has_outlines = (p_flags & 4) != 0
            has_mem = (p_flags & 8) != 0
            mixed_speed = (p_flags & 16) != 0

            g_fps, g_fms, g_rwms, spd_mult, spd_ce = br.unpack('<ddddi')
            g_hist = br.hist()

            disp: dict = {}
            if remaster:
                (
                    d_fps, d_n3d, d_mid, d_made, d_bld, d_gpu, d_wait,
                    d_p2d, d_p2dms, d_st, d_ste, d_s22, d_s21, d_cmd, d_uf,
                    d_lag, d_scdrop, d_late, d_mlate, d_dcut, d_updrop,
                ) = br.unpack('<15di5I')
                u_hist = br.hist()
                l_hist = br.hist()
                disp = {
                    'fps': d_fps, 'new3d': d_n3d, 'mid': d_mid, 'made': d_made,
                    'build': d_bld, 'gpu': d_gpu, 'wait': d_wait, 'p2d': d_p2d, 'p2dms': d_p2dms,
                    'st': d_st, 'ste': d_ste, 's22': d_s22, 's21': d_s21, 'cmd': d_cmd, 'uf': d_uf,
                    'lag': d_lag, 'scdrop': d_scdrop, 'late': d_late, 'mlate': d_mlate,
                    'dcut': d_dcut, 'updrop': d_updrop, 'u_hist': u_hist, 'l_hist': l_hist,
                }
                if has_outlines:
                    disp['om'], disp['od'], disp['op'] = br.unpack('<ddd')

            geo: dict = {}
            if has_geo:
                vals = br.unpack('<11d3I')
                geo = dict(zip(
                    ('scenes', 'skip', 'same', 'ms', 'busy', 'wake', 'stretch', 'swap', 'mid', 'match', 'mdrop', 'verts', 'cverts', 'polys'),
                    vals,
                ))

            gpu_ms, gpu_tri, gpu_dtri, tex_conv, tex_avg = br.unpack('<dIIId')
            drawers: list[dict] = []
            for _ in range(active_drawers):
                dcore = br.i8()
                dscr = br.str8()
                dfps, dnfps, dfms, dshms, dchms, ddwms, dsprms = br.unpack('<7d')
                drawers.append({
                    'core': dcore, 'screen': dscr, 'fps': dfps, 'newFps': dnfps,
                    'frameMs': dfms, 'showMs': dshms, 'checkMs': dchms, 'drawMs': ddwms, 'spritesMs': dsprms,
                })
            aud_cpu, aud_ur = br.unpack('<dI')
            mem = br.unpack('<6Q') if has_mem else None
            (
                fs_r, fs_b, pak_dr, pak_db, pak_pf, pak_pfu, pak_dm, pak_wr,
                pak_cm, cap_c, cap_2d, cap_l,
            ) = br.unpack('<IQIQ8I')

            ctx_mask = br.u8()
            ctx_flat: dict = {}
            g_in_game = False
            g_scene = 'boot'
            g_zone_id = 0
            g_weather = 'none'
            g_season = 'spring'
            g_tod = 'morning'
            g_battle_active = False
            g_move_active = False
            g_move_id = 0
            if ctx_mask & 1:
                g_bits = br.u8()
                g_in_game = (g_bits & 1) != 0
                g_clock_valid = (g_bits & 2) != 0
                g_on_rail = (g_bits & 4) != 0
                g_battle_active = (g_bits & 8) != 0
                g_move_active = (g_bits & 16) != 0
                g_scene = br.str8() or 'boot'
                g_overlays = br.str8()
                ctx_flat['game.scene'] = g_scene
                ctx_flat['game.in_game'] = g_in_game
                if g_in_game:
                    g_zone_id, zpar, zarea, zplace = br.unpack('<4H')
                    tx, ty, tz, px, py, pz = br.unpack('<6i')
                    facing, prot, mmode = br.unpack('<BHB')
                    ctx_flat['game.zone.id'] = g_zone_id
                    if zarea:
                        ctx_flat['game.zone.area_id'] = zarea
                    if zpar:
                        ctx_flat['game.zone.parent_id'] = zpar
                    if zplace:
                        ctx_flat['game.zone.place_name_id'] = zplace
                    ctx_flat['game.player.x'] = tx
                    ctx_flat['game.player.y'] = ty
                    ctx_flat['game.player.z'] = tz
                    if px or py or pz:
                        ctx_flat['game.player.world_x'] = round(px / 4096.0, 4)
                        ctx_flat['game.player.world_y'] = round(py / 4096.0, 4)
                        ctx_flat['game.player.world_z'] = round(pz / 4096.0, 4)
                    ctx_flat['game.player.facing'] = _FACING_NAMES.get(facing, 'unknown')
                    if prot:
                        ctx_flat['game.player.rotation'] = prot
                    ctx_flat['game.player.move_mode'] = _MOVE_MODE_NAMES.get(mmode, 'unknown')
                    if g_on_rail:
                        rc, rf, rs = br.unpack('<HHh')
                        ctx_flat['game.player.on_rail'] = True
                        ctx_flat['game.player.rail.component_id'] = rc
                        ctx_flat['game.player.rail.front'] = rf
                        ctx_flat['game.player.rail.side'] = rs
                    wid, season, tod = br.unpack('<HBB')
                    g_weather = _WEATHER_NAMES.get(wid, 'unknown')
                    g_season = _SEASON_NAMES.get(season, 'unknown')
                    g_tod = _DAY_PERIOD_NAMES.get(tod, 'unknown')
                    ctx_flat['game.weather.id'] = wid
                    ctx_flat['game.weather'] = g_weather
                    ctx_flat['game.season'] = g_season
                    ctx_flat['game.time_of_day'] = g_tod
                    if g_clock_valid:
                        ch, cm = br.unpack('<BB')
                        ctx_flat['game.clock.time'] = f'{ch:02d}:{cm:02d}'
                        ctx_flat['game.clock.hour'] = ch
                    diff, pcnt, bgm, scrip, fat, fav = br.unpack('<BBHHBB')
                    fspr = br.str8()
                    ctx_flat['game.difficulty'] = _DIFFICULTY_NAMES.get(diff, 'unknown')
                    ctx_flat['game.party.count'] = pcnt
                    if bgm:
                        ctx_flat['audio.bgm.id'] = bgm
                    if scrip:
                        ctx_flat['game.script.id'] = scrip
                    if fat > 0 or fspr:
                        ctx_flat['field.actors.total'] = fat
                        ctx_flat['field.actors.visible'] = fav
                        if fspr:
                            ctx_flat['field.sprites'] = fspr
                        if g_bits & 32:
                            ctx_flat['field.fading'] = True
                        if g_bits & 64:
                            ctx_flat['field.effect_running'] = True
                        if g_bits & 128:
                            ctx_flat['field.castelia_rush'] = True
                    ctx_flat['game.battle.active'] = g_battle_active
                    if g_battle_active:
                        bk, bs, bo, bsc = br.unpack('<4B')
                        bspr = br.str8()
                        ctx_flat['game.battle.kind'] = _BATTLE_KIND_NAMES.get(bk, 'none')
                        ctx_flat['game.battle.style'] = _BATTLE_STYLE_NAMES.get(bs, 'unknown')
                        ctx_flat['game.battle.opponent_count'] = bo
                        ctx_flat['game.battle.sprite_count'] = bsc
                        if bspr:
                            ctx_flat['game.battle.sprites'] = bspr
                        ctx_flat['game.battle.move_active'] = g_move_active
                        if g_move_active:
                            g_move_id, batk, btgt = br.unpack('<HBB')
                            if g_move_id:
                                ctx_flat['game.battle.move_id'] = g_move_id
                                ctx_flat['game.battle.move_attacker'] = batk
                                ctx_flat['game.battle.move_target'] = btgt
                if g_overlays:
                    ctx_flat['game.overlays'] = g_overlays

            r_ff = r_wide = r_sm3d = r_stereo = False
            r_batt = r_oam_a = r_oam_b = 0
            r_slider = 0.0
            if ctx_mask & 2:
                rb = br.u16()
                r_ff = bool(rb & 1)
                r_wide = bool(rb & 2)
                r_sm3d = bool(rb & 16)
                r_stereo = bool(rb & 32)
                r_spd, r_slider = br.unpack('<dd')
                f2d, f3d, r_oam_a, r_oam_b, r_batt, wifi = br.unpack('<6B')
                pak_src = br.str8()
                ctx_flat.update({
                    'speed.fast_forward': r_ff, 'speed.multiplier': round(r_spd, 4),
                    'gfx.wide': r_wide, 'gfx.wide_800px': bool(rb & 4),
                    'gfx.fps60': bool(rb & 8), 'gfx.smooth_3d': r_sm3d,
                    'gfx.filter_2d': _FILTER_2D_NAMES.get(f2d, 'unknown'),
                    'gfx.filter_3d': _FILTER_3D_NAMES.get(f3d, 'unknown'),
                    'gfx.stereo_active': r_stereo, 'gfx.stereo_slider': round(r_slider, 4),
                    'gfx.oam.engine_a_sprites': r_oam_a, 'gfx.oam.engine_b_sprites': r_oam_b,
                    'device.battery.level': r_batt, 'device.battery.charging': bool(rb & 64),
                    'device.wifi.strength': wifi,
                })
                if pak_src:
                    ctx_flat['storage.pak.source'] = pak_src

            self.last_context = ctx_flat

            ex_mask = br.u8()
            game_ex = br.exemplar() if (ex_mask & 1) else None
            disp_ex = br.exemplar() if (ex_mask & 2) else None
            aud_ex = br.exemplar() if (ex_mask & 4) else None
            sess_ex = br.exemplar() if (ex_mask & 8) else None

            (
                tot_gs, tot_ps, tot_dh, tot_l3d, tot_st, tot_ts, tot_tc,
                tot_upd, tot_sd, tot_dc, tot_sr, tot_sdrop,
                s_gap, s_fill,
                tot_btn, tot_tap, tot_step,
                ot_logs, ot_spans, ot_mets, ot_drops, ot_sd_ms,
            ) = br.unpack('<12Q2I7Qd')

            def _dim_attrs(screen: str | None = None) -> list[dict]:
                da: list[dict] = []
                if screen is not None:
                    da.append(_kv_str('display.screen', screen))
                if ctx_mask & 1:
                    da.append(_kv_str('game.scene', g_scene))
                    if g_in_game:
                        da.extend([
                            _kv_int('game.zone.id', g_zone_id),
                            _kv_str('game.weather', g_weather),
                            _kv_str('game.season', g_season),
                            _kv_str('game.time_of_day', g_tod),
                            _kv_bool('game.battle.active', g_battle_active),
                        ])
                        if g_move_active and g_move_id:
                            da.append(_kv_int('game.battle.move_id', g_move_id))
                if ctx_mask & 2:
                    da.extend([
                        _kv_bool('speed.fast_forward', r_ff),
                        _kv_bool('gfx.stereo_active', r_stereo),
                        _kv_bool('gfx.smooth_3d', r_sm3d),
                        _kv_bool('gfx.wide', r_wide),
                    ])
                return da

            dim_attr = _dim_attrs() + [_kv_bool('speed.mixed_window', mixed_speed)]
            upper_attr = _dim_attrs('upper')
            lower_attr = [_kv_str('display.screen', 'lower')]
            g_ex = game_ex or sess_ex
            d_ex = disp_ex or sess_ex

            metrics: list[dict] = []

            def m_gauge_dbl(nm: str, unit: str, val: float, attrs: list[dict] | None = None, ex: dict | None = None):
                dp: dict = {'startTimeUnixNano': str(t_w), 'timeUnixNano': str(t_n), 'asDouble': round(val, 4)}
                if attrs:
                    dp['attributes'] = attrs
                if ex:
                    dp['exemplars'] = [ex]
                metrics.append({'name': nm, 'unit': unit, 'gauge': {'dataPoints': [dp]}})

            def m_gauge_int(nm: str, unit: str, val: int, attrs: list[dict] | None = None):
                dp: dict = {'startTimeUnixNano': str(t_w), 'timeUnixNano': str(t_n), 'asInt': str(int(val))}
                if attrs:
                    dp['attributes'] = attrs
                metrics.append({'name': nm, 'unit': unit, 'gauge': {'dataPoints': [dp]}})

            def m_sum_u64(nm: str, unit: str, val: int, ex: dict | None = None, delta: bool = False):
                dp: dict = {
                    'startTimeUnixNano': str(t_w if delta else t_s),
                    'timeUnixNano': str(t_n),
                    'asInt': str(int(val)),
                }
                if ex:
                    dp['exemplars'] = [ex]
                metrics.append({
                    'name': nm, 'unit': unit,
                    'sum': {'aggregationTemporality': 1 if delta else 2, 'isMonotonic': True, 'dataPoints': [dp]},
                })

            def m_sum_dbl(nm: str, unit: str, val: float):
                dp: dict = {'startTimeUnixNano': str(t_s), 'timeUnixNano': str(t_n), 'asDouble': round(val, 4)}
                metrics.append({
                    'name': nm, 'unit': unit,
                    'sum': {'aggregationTemporality': 2, 'isMonotonic': True, 'dataPoints': [dp]},
                })

            def m_hist(nm: str, unit: str, h: dict, attrs: list[dict] | None = None, ex: dict | None = None):
                dp: dict = {
                    'startTimeUnixNano': str(t_w), 'timeUnixNano': str(t_n),
                    'count': str(h['count']), 'sum': round(h['sum'], 4),
                    'bucketCounts': [str(c) for c in h['buckets']],
                    'explicitBounds': OTEL_FRAME_BOUNDS,
                }
                if h['count'] > 0:
                    dp['min'] = round(h['min'], 4)
                    dp['max'] = round(h['max'], 4)
                if attrs:
                    dp['attributes'] = attrs
                if ex:
                    dp['exemplars'] = [ex]
                metrics.append({'name': nm, 'unit': unit, 'histogram': {'aggregationTemporality': 1, 'dataPoints': [dp]}})

            m_sum_u64('bw2.game.frame', '1', frame, g_ex)
            m_sum_u64('bw2.display.vblank', '1', vblank)
            m_gauge_dbl('bw2.game.fps', '1/s', g_fps, dim_attr, g_ex)
            m_gauge_dbl('bw2.game.frame_ms', 'ms', g_fms)
            m_gauge_dbl('bw2.game.read_wait_ms', 'ms', g_rwms)
            m_gauge_dbl('bw2.speed.multiplier', '1', spd_mult)
            m_gauge_int('bw2.speed.compose_every_vblanks', '1', spd_ce)
            if g_hist['count'] > 0:
                m_hist('bw2.game.frame_interval_ms', 'ms', g_hist, dim_attr, g_ex)
                m_gauge_dbl('bw2.game.frame_interval_p95_ms', 'ms', g_hist['p95'], dim_attr)
                m_gauge_dbl('bw2.game.frame_interval_max_ms', 'ms', g_hist['max'])

            if remaster:
                m_gauge_dbl('bw2.display.fps', '1/s', disp['fps'], dim_attr, d_ex)
                m_gauge_dbl('bw2.display.new_3d_fps', '1/s', disp['new3d'])
                m_gauge_dbl('bw2.display.mid_fps', '1/s', disp['mid'])
                m_gauge_dbl('bw2.display.made_scenes_fps', '1/s', disp['made'])
                m_gauge_dbl('bw2.display.build_ms', 'ms', disp['build'], dim_attr)
                m_gauge_dbl('bw2.display.gpu_ms', 'ms', disp['gpu'], dim_attr)
                m_gauge_dbl('bw2.display.wait_ms', 'ms', disp['wait'])
                m_gauge_dbl('bw2.display.publish_2d_fps', '1/s', disp['p2d'])
                m_gauge_dbl('bw2.display.publish_2d_ms', 'ms', disp['p2dms'])
                m_gauge_int('bw2.display.lag_vblanks', '1', disp['lag'])
                m_sum_u64('bw2.display.late_frames', '1', disp['late'], delta=True)
                m_sum_u64('bw2.display.mid_late_frames', '1', disp['mlate'], delta=True)
                m_sum_u64('bw2.display.upper_present_dropped_window', '1', disp['updrop'], delta=True)
                m_gauge_dbl('bw2.display.stereo_ratio', '1', disp['st'])
                m_gauge_dbl('bw2.display.stereo_edges_ratio', '1', disp['ste'])
                m_gauge_dbl('bw2.display.smooth_2x2_ratio', '1', disp['s22'])
                m_gauge_dbl('bw2.display.smooth_2x1_ratio', '1', disp['s21'])
                m_gauge_dbl('bw2.display.cmd_list_peak_ratio', '1', disp['cmd'])
                m_gauge_dbl('bw2.display.under_fills_per_frame', '1', disp['uf'])

                idle = 0
                if (not mixed_speed and spd_mult == 1.0 and g_fps >= 55.0 and
                        g_hist['count'] > 0 and g_hist['max'] < 34.0 and
                        not disp['updrop'] and disp['new3d'] == 0.0):
                    for dm in drawers:
                        if dm['screen'] == 'upper' and dm['fps'] >= 50.0 and dm['newFps'] <= 1.0:
                            idle = 1
                upper_attr = upper_attr + [_kv_bool('display.upper_idle', bool(idle))]
                m_gauge_dbl('bw2.display.upper_idle', '1', float(idle), dim_attr)
                m_hist('bw2.display.lcd_upper_interval_ms', 'ms', disp['u_hist'], upper_attr, d_ex)
                if disp['u_hist']['count'] > 0:
                    m_gauge_dbl('bw2.display.lcd_upper_p50_ms', 'ms', disp['u_hist']['p50'])
                    m_gauge_dbl('bw2.display.lcd_upper_p95_ms', 'ms', disp['u_hist']['p95'], upper_attr)
                    m_gauge_dbl('bw2.display.lcd_upper_p99_ms', 'ms', disp['u_hist']['p99'])
                    m_gauge_dbl('bw2.display.lcd_upper_max_ms', 'ms', disp['u_hist']['max'], upper_attr)
                m_hist('bw2.display.lcd_lower_interval_ms', 'ms', disp['l_hist'], lower_attr)
                if has_outlines:
                    m_gauge_dbl('bw2.display.outlines_moved_ratio', '1', disp['om'])
                    m_gauge_dbl('bw2.display.outlines_drawn_ratio', '1', disp['od'])
                    m_gauge_dbl('bw2.display.outlines_prune_ms', 'ms', disp['op'])

            if has_geo:
                m_gauge_dbl('bw2.geo.scenes_per_sec', '1/s', geo['scenes'], [_kv_int('cpu.core', geo_core)])
                m_gauge_dbl('bw2.geo.skipped_per_sec', '1/s', geo['skip'])
                m_gauge_dbl('bw2.geo.same_skipped_per_sec', '1/s', geo['same'])
                m_gauge_dbl('bw2.geo.ms_per_scene', 'ms', geo['ms'])
                m_gauge_dbl('bw2.geo.busy_ratio', '1', geo['busy'])
                m_gauge_dbl('bw2.geo.wakeups_per_scene', '1', geo['wake'])
                m_gauge_dbl('bw2.geo.longest_stretch_ms', 'ms', geo['stretch'])
                m_gauge_dbl('bw2.geo.swap_ms', 'ms', geo['swap'])
                m_gauge_dbl('bw2.geo.mid_ms', 'ms', geo['mid'])
                m_gauge_dbl('bw2.geo.match_ms', 'ms', geo['match'])
                m_gauge_dbl('bw2.geo.mid_dropped_per_sec', '1/s', geo['mdrop'])
                m_gauge_int('bw2.geo.vertices_per_scene', '1', geo['verts'])
                m_gauge_int('bw2.geo.culled_vertices_per_scene', '1', geo['cverts'])
                m_gauge_int('bw2.geo.polygons_per_scene', '1', geo['polys'])

            m_gauge_dbl('bw2.gpu.ms_per_scene', 'ms', gpu_ms)
            m_gauge_int('bw2.gpu.triangles_per_scene', '1', gpu_tri)
            m_gauge_int('bw2.gpu.dropped_triangles_per_scene', '1', gpu_dtri)
            m_sum_u64('bw2.texture.conversions_window', '1', tex_conv, delta=True)
            m_gauge_dbl('bw2.texture.conversion_avg_ms', 'ms', tex_avg)
            if p_flags & 32:
                counts = br.unpack('<III')
                for (group, stages), count in zip(SHADOW_STAGES, counts):
                    if count:
                        m_gauge_int('bw2.shadow.' + group, '1', count)
                    for stage in stages:
                        duration = br.f64()
                        if count:
                            m_gauge_dbl('bw2.shadow.' + stage + '_ms', 'ms', duration)

            for dm in drawers:
                da = [_kv_str('display.screen', dm['screen']), _kv_int('cpu.core', dm['core'])]
                m_gauge_dbl('bw2.drawer.fps', '1/s', dm['fps'], da)
                m_gauge_dbl('bw2.drawer.new_fps', '1/s', dm['newFps'], da)
                m_gauge_dbl('bw2.drawer.frame_ms', 'ms', dm['frameMs'], da)
                m_gauge_dbl('bw2.drawer.show_ms', 'ms', dm['showMs'], da)
                if dm['checkMs'] > 0.0 or dm['drawMs'] > 0.0:
                    m_gauge_dbl('bw2.drawer.check_ms', 'ms', dm['checkMs'], da)
                    m_gauge_dbl('bw2.drawer.draw_ms', 'ms', dm['drawMs'], da)
                    if dm['spritesMs'] > 0.0:
                        m_gauge_dbl('bw2.drawer.sprites_ms', 'ms', dm['spritesMs'], da)

            m_gauge_dbl('bw2.audio.cpu_ratio', '1', aud_cpu)
            m_sum_u64('bw2.audio.underruns', '1', aud_ur)
            m_sum_u64('bw2.audio.stream_refills', '1', tot_sr, aud_ex)
            m_sum_u64('bw2.audio.stream_drops', '1', tot_sdrop, aud_ex)
            m_gauge_int('bw2.audio.stream_max_gap_ms', 'ms', s_gap)
            m_gauge_int('bw2.audio.stream_max_fill_ms', 'ms', s_fill)

            if mem is not None:
                m_gauge_int('bw2.memory.linear_free_bytes', 'By', mem[0], dim_attr)
                m_gauge_int('bw2.memory.linear_total_bytes', 'By', mem[1])
                m_gauge_int('bw2.memory.heap_used_bytes', 'By', mem[2], dim_attr)
                m_gauge_int('bw2.memory.heap_total_bytes', 'By', mem[3])
                m_gauge_int('bw2.memory.heap_arena_bytes', 'By', mem[4])
                m_gauge_int('bw2.memory.heap_free_in_arena_bytes', 'By', mem[5])
            if ctx_mask & 2:
                m_gauge_int('bw2.device.battery_level', '1', r_batt)
                m_gauge_dbl('bw2.gfx.stereo_slider', '1', r_slider)
                m_gauge_int('bw2.gfx.oam_engine_a_sprites', '1', r_oam_a)
                m_gauge_int('bw2.gfx.oam_engine_b_sprites', '1', r_oam_b)

            m_sum_u64('bw2.fs.reads', '1', fs_r)
            m_sum_u64('bw2.fs.read_bytes', 'By', fs_b)
            m_sum_u64('bw2.pak.disk_reads', '1', pak_dr)
            m_sum_u64('bw2.pak.disk_bytes', 'By', pak_db)
            m_sum_u64('bw2.pak.prefetch_blocks', '1', pak_pf)
            m_sum_u64('bw2.pak.prefetch_blocks_used', '1', pak_pfu)
            m_sum_u64('bw2.pak.demand_misses', '1', pak_dm)
            m_sum_u64('bw2.pak.warm_reads', '1', pak_wr)
            m_sum_u64('bw2.pak.cache_misses', '1', pak_cm)
            m_sum_u64('bw2.capture.completed', '1', cap_c)
            m_sum_u64('bw2.capture.2d_only', '1', cap_2d)
            m_sum_u64('bw2.capture.lost', '1', cap_l)
            m_sum_u64('bw2.stall.game_count', '1', tot_gs, game_ex)
            m_sum_u64('bw2.stall.port_count', '1', tot_ps)
            m_sum_u64('bw2.hitch.display_count', '1', tot_dh, disp_ex)
            m_sum_u64('bw2.hitch.late_3d_count', '1', tot_l3d)
            m_sum_u64('bw2.speed.transitions', '1', tot_st)
            m_sum_u64('bw2.texture.stale_count', '1', tot_ts)
            m_sum_u64('bw2.texture.conversions_total', '1', tot_tc)
            m_sum_u64('bw2.display.upper_present_dropped_total', '1', tot_upd)
            m_sum_u64('bw2.display.scenes_dropped_total', '1', tot_sd)
            m_sum_u64('bw2.display.draws_cut_total', '1', tot_dc)
            m_sum_u64('bw2.input.button_presses', '{press}', tot_btn, sess_ex)
            m_sum_u64('bw2.input.touch_taps', '{tap}', tot_tap, sess_ex)
            m_sum_u64('bw2.game.player.steps', '{step}', tot_step, sess_ex)
            m_sum_u64('bw2.otel.logs_emitted', '1', ot_logs)
            m_sum_u64('bw2.otel.spans_emitted', '1', ot_spans)
            m_sum_u64('bw2.otel.metrics_emitted', '1', ot_mets)
            m_sum_u64('bw2.otel.records_dropped', '1', ot_drops)
            m_sum_dbl('bw2.otel.sd_flush_ms_total', 'ms', ot_sd_ms)

            return {
                'resourceMetrics': [{
                    'resource': self.resource_obj,
                    'schemaUrl': OTEL_SCHEMA_URL,
                    'scopeMetrics': [{
                        'scope': self.scope_obj,
                        'schemaUrl': OTEL_SCHEMA_URL,
                        'metrics': metrics,
                    }],
                }]
            }
        return None

    def iter_frames(self, data: bytes | bytearray | memoryview):
        mv = memoryview(data)
        pos = 0
        n = len(mv)
        while pos + 8 <= n:
            if mv[pos] != 0xB2 or mv[pos + 1] != 0x0E:
                # Resync for tail-read chunks (e.g. wait_for_log_marker)
                idx = bytes(mv[pos:]).find(b'\xb2\x0e')
                if idx < 0:
                    break
                pos += idx
                if pos + 8 > n:
                    break
            kind = mv[pos + 2]
            flags = mv[pos + 3]
            plen = struct.unpack_from('<I', mv, pos + 4)[0]
            if kind not in (1, 2, 3, 4) or plen < 4 or plen > 65536 or pos + 8 + plen > n:
                if pos + 8 + plen > n and kind in (1, 2, 3, 4) and 4 <= plen <= 65536:
                    break  # partial trailing frame while writer is active
                pos += 2
                continue
            payload = mv[pos + 8 : pos + 8 + plen]
            pos += 8 + plen
            try:
                obj = self.decode_frame(kind, flags, payload)
            except Exception:
                continue
            if obj is not None:
                yield obj


def decode_otel_bin(data: bytes | bytearray | memoryview) -> list[dict]:
    """Decode a B2OT v1 binary stream into standard OTLP/JSON v1 objects."""
    return list(OtelBinDecoder().iter_frames(data))


def load_otel_source(path: Path | str) -> bytes | str:
    """Load either a binary B2OT (.otel.bin) or legacy OTLP/JSON (.otel.jsonl) file."""
    raw = Path(path).read_bytes()
    if raw[:2] == b'\xb2\x0e':
        return raw
    return raw.decode('utf-8', errors='ignore')


def iter_otel_records(source: str | bytes | bytearray | memoryview):
    """Yield parsed OTLP/JSON objects from either B2OT binary bytes or NDJSON text."""
    if isinstance(source, (bytes, bytearray, memoryview)):
        if len(source) >= 2 and (source[:2] == b'\xb2\x0e' or b'\xb2\x0e' in bytes(source[:4096])):
            yield from OtelBinDecoder().iter_frames(source)
            return
        text = bytes(source).decode('utf-8', errors='ignore')
    else:
        text = source
    for raw in text.splitlines():
        line = raw.strip()
        if not line or not line.startswith('{'):
            continue
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


SHADOW_STAGES = (
    ('prepares', ('setup', 'batches', 'roles', 'reach', 'classify', 'decals')),
    ('maps', ('map',)),
    ('views', ('opaque', 'cards', 'world')),
)


def shadow_timings(windows: list[dict]) -> dict:
    """Weight CPU times by actual preparations, map submissions and receiver views."""
    result = {}
    for group, stages in SHADOW_STAGES:
        count_key = f'bw2.shadow.{group}'
        samples = [(w, int(w[count_key])) for w in windows if w.get(count_key, 0) > 0]
        count = sum(n for _, n in samples)
        if count:
            result[group] = count
            for stage in stages:
                key = f'bw2.shadow.{stage}_ms'
                if all(key in w for w, _ in samples):
                    result[stage + '_ms'] = round(sum(w[key] * n for w, n in samples) / count, 4)
    return result


def shadow_pacing(windows: list[dict]) -> dict:
    """Only full-speed field windows. Keep stalls, exclude fast-forward transitions."""
    active = [w for w in windows if w.get('bw2.shadow.views') and
              w.get('bw2.speed.multiplier') == 1 and w.get('bw2.game.fps', 0) <= 61 and
              'bw2.display.lcd_upper_p95_ms' in w and 'bw2.display.lcd_upper_max_ms' in w]
    if not active:
        return {}
    return {
        'windows': len(active),
        'worst_p95_ms': max(w['bw2.display.lcd_upper_p95_ms'] for w in active),
        'max_ms': max(w['bw2.display.lcd_upper_max_ms'] for w in active),
        'late_windows': sum(w['bw2.display.lcd_upper_max_ms'] > 25 for w in active),
        'dropped': sum(int(w.get('bw2.display.upper_present_dropped_window', 0)) for w in active),
    }


def print_shadow_timings(parsed: dict) -> None:
    if pacing := parsed.get('shadow_pacing'):
        print('[SHADOW LCD] ' + ' '.join(f'{key}={value}' for key, value in pacing.items()), flush=True)
    if timings := parsed.get('shadow_timings'):
        print('[SHADOW CPU] ' + ' '.join(f'{key}={value}' for key, value in timings.items()), flush=True)


def parse_otel_telemetry(source: str | bytes | bytearray | memoryview) -> dict:
    """Parse B2OT binary or OTLP/JSON NDJSON into structured metrics, spans, logs, and replay telemetry."""
    text = source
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

    shadow = shadow_timings(metric_windows)
    pacing = shadow_pacing(metric_windows)
    return {
        **({'shadow_timings': shadow} if shadow else {}),
        **({'shadow_pacing': pacing} if pacing else {}),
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


def extract_searchable_log_text(source: str | bytes | bytearray | memoryview) -> str:
    """Return human-searchable text reconstructed from B2OT binary or OTLP/JSON LogRecords for must_contain checks."""
    out: list[str] = []
    for obj in iter_otel_records(source):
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
        if (dfps > 0.0 and dfps < expected_min) or drops > 0 or (speed == 1 and max_val > 25 and w.get('bw2.shadow.views')) or (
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


def _ws_recv_message(sock: socket.socket) -> str | bytes | None:
    parts: list[bytes] = []
    msg_op = 0x1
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
        if op in (0x1, 0x2):
            msg_op = op
            parts.append(data)
            if fin:
                raw = b''.join(parts)
                return raw if msg_op == 0x2 else raw.decode('utf-8', errors='replace')
        elif op == 0x0:
            parts.append(data)
            if fin:
                raw = b''.join(parts)
                return raw if msg_op == 0x2 else raw.decode('utf-8', errors='replace')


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
    src = load_otel_source(args.file)
    parsed = parse_otel_telemetry(src)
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
    print_shadow_timings(public)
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
    src = load_otel_source(args.file)
    parsed = parse_otel_telemetry(src)
    dips = find_fps_dips(parsed)
    if args.json:
        print(json.dumps(dips, indent=2))
        return 0
    print(f'Found {len(dips)} anomaly/dip events:')
    for item in dips[: args.limit]:
        print(' ', json.dumps(item, separators=(',', ':')))
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    src = load_otel_source(args.file)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with out.open('w', encoding='utf-8') as fp:
        for obj in iter_otel_records(src):
            fp.write(json.dumps(obj, separators=(',', ':')) + '\n')
            count += 1
    print(f'Exported {count} OTLP/JSON records -> {out}')
    return 0


def cmd_pull(args: argparse.Namespace) -> int:
    host, port = _resolve_cli_host_port(args.host)
    url = f'http://{host}:{port}/api/v1/otel/export'
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = resp.read()
    if args.jsonl or out.suffix == '.jsonl':
        count = 0
        with out.open('w', encoding='utf-8') as fp:
            for obj in iter_otel_records(data):
                fp.write(json.dumps(obj, separators=(',', ':')) + '\n')
                count += 1
        print(f'Downloaded {len(data):,} binary bytes -> decoded {count} OTLP/JSON records -> {out}')
    else:
        out.write_bytes(data)
        print(f'Downloaded {len(data):,} bytes from {url} -> {out}')
    return 0


def cmd_forward(args: argparse.Namespace) -> int:
    src = load_otel_source(args.file)
    ok_count = 0
    err_count = 0
    recent = RecentSpans()
    for obj in iter_otel_records(src):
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
    bin_dec = OtelBinDecoder()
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
            events: list[tuple[str, dict | None, dict | None]] = []
            if isinstance(msg, bytes):
                prev_res = bin_dec.raw_resource
                for otlp in bin_dec.iter_frames(msg):
                    if 'resourceMetrics' in otlp:
                        events.append(('otel_metrics', otlp, bin_dec.last_context))
                    elif 'resourceSpans' in otlp:
                        events.append(('otel_traces', otlp, None))
                    elif 'resourceLogs' in otlp:
                        events.append(('otel_logs', otlp, None))
                if bin_dec.raw_resource is not prev_res:
                    print(f'[HELLO] {bin_dec.raw_resource}', flush=True)
            else:
                obj = json.loads(msg)
                mtype = str(obj.get('type', ''))
                if mtype == 'otel_hello':
                    print(f'[HELLO] {obj}', flush=True)
                    continue
                events.append((mtype, obj.get('otlp'), obj.get('context')))

            for mtype, otlp, live_ctx in events:
                if otlp is not None:
                    if save_fp is not None:
                        save_fp.write(json.dumps(otlp, separators=(',', ':')) + '\n')
                        save_fp.flush()
                    if args.otlp_forward:
                        batch, pending = recent.filter(otlp)
                        if batch is not None and forward_otlp_payload(args.otlp_forward, batch)[0]:
                            recent.accept(pending)
                if mtype == 'otel_metrics' and otlp:
                    parsed = parse_otel_telemetry(json.dumps(otlp))
                    w = parsed['_metric_windows'][0] if parsed['_metric_windows'] else {}
                    uh = w.get('bw2.display.lcd_upper_interval_ms') or {}
                    ctx = _enrich_zone_attrs(dict(live_ctx or w.get('context') or {}))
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
                    print_shadow_timings(parsed)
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

    pp = sub.add_parser('pull', help='Download telemetry.otel.bin (or decode to .otel.jsonl) from 3DS LiveSync server')
    pp.add_argument('--host', default=None, help='3DS host[:port] (defaults to mDNS pokebw.local:8765)')
    pp.add_argument('--out', default='telemetry.otel.bin')
    pp.add_argument('--jsonl', action='store_true', help='Decode binary B2OT to standard OTLP/JSON NDJSON')
    pp.set_defaults(func=cmd_pull)

    pe = sub.add_parser('export', help='Convert a binary telemetry.otel.bin file to standard OTLP/JSON NDJSON')
    pe.add_argument('file')
    pe.add_argument('--out', required=True)
    pe.set_defaults(func=cmd_export)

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
                    help='Enable verbose OTel traces, frame inputs, positions and shadow timings on 3DS')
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
