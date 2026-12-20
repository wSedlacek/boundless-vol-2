#!/usr/bin/env python3
"""Zero-dependency local HTTP + RFC 6455 WebSocket room relay + Mystery Gift / GTS / Wonder Trade.

Matches relay/src/lib.rs 1:1 for local LAN play, unit tests, and automated Azahar verification.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
from datetime import datetime, timezone
import hashlib
import json
import secrets
import struct
import time
from typing import Any
from urllib.parse import parse_qs, urlsplit

PROTOCOL_VERSION = 1
MAX_PEERS = 8
CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
WS_GUID = '258EAFA5-E914-47DA-95CA-C5AB0DC85B11'


def game_group(game: str) -> str:
    return 'bw2' if game in ('black2', 'white2') else game


def is_valid_pkm_hex(s: str) -> bool:
    return len(s) in (272, 440) and all(c in '0123456789abcdefABCDEF' for c in s)


def _parse_iso_utc_ms(s: str, end_of_day: bool) -> int | None:
    s = (s or '').strip()
    if len(s) < 10:
        return None
    try:
        if len(s) == 10:
            dt = datetime.strptime(s, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            if end_of_day:
                return int(dt.timestamp() * 1000) + 86399999
            return int(dt.timestamp() * 1000)
        dt = datetime.fromisoformat(s.replace('Z', '+00:00'))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp() * 1000)
    except Exception:
        return None


def gift_is_active(g: dict[str, Any], now_ms: int) -> bool:
    sa = str(g.get('startsAt') or '')
    ea = str(g.get('endsAt') or '')
    if sa:
        s_ms = _parse_iso_utc_ms(sa, False)
        if s_ms is not None and now_ms < s_ms:
            return False
    if ea:
        e_ms = _parse_iso_utc_ms(ea, True)
        if e_ms is not None and now_ms > e_ms:
            return False
    return True


_DREAM_RADAR_LEGENDS: dict[str, tuple[int, int]] = {
    'tornadus': (0x80808080, 0x01),
    'tornadus-t': (0x80808080, 0x01),
    'tornadus-therian': (0x80808080, 0x01),
    'thundurus': (0x92567284, 0x02),
    'thundurus-t': (0x92567284, 0x02),
    'thundurus-therian': (0x92567284, 0x02),
    'landorus': (0x87643567, 0x04),
    'landorus-t': (0x87643567, 0x04),
    'landorus-therian': (0x87643567, 0x04),
    'dialga': (0x96436763, 0x08),
    'palkia': (0x43867368, 0x10),
    'giratina': (0x17693572, 0x20),
    'ho-oh': (0x44798367, 0x40),
    'hooh': (0x44798367, 0x40),
    'ho_oh': (0x44798367, 0x40),
    'lugia': (0x96636983, 0x80),
}


def _crc16_ccitt_local(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= (b << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def encode_cygnus_save_data(seed: int, received_mask: int, batch: dict[str, Any]) -> bytes:
    words = [0] * 32
    ls = 0
    for name in batch.get('legends') or []:
        if ls >= 8:
            break
        hit = _DREAM_RADAR_LEGENDS.get(str(name).lower())
        if hit and (received_mask & hit[1]) == 0:
            words[ls] = hit[0]
            ls += 1
    fs = 8
    for mon in batch.get('pokemon') or []:
        if fs >= 14:
            break
        sp = int(mon.get('species', 0))
        if sp > 0:
            fm = int(mon.get('form', 0)) & 0xFF
            sx = int(mon.get('sex', 0)) & 0xFF
            words[fs] = ((sp & 0xFFFF) << 16) | (fm << 8) | sx
            fs += 1
    its = 14
    for it in batch.get('items') or []:
        if its >= 20:
            break
        iid = int(it.get('item', 0))
        qty = min(99, max(0, int(it.get('quantity', 1))))
        if iid > 0 and qty > 0:
            words[its] = ((iid & 0xFFFF) << 16) | qty
            its += 1
    mask = ((((seed & 0xFFFFFFFF) * 0x5D588B656C078965) + 0x269EC3) >> 32) & 0xFFFFFFFF
    out = bytearray(0x98)
    struct.pack_into('<IIII', out, 0x00, 0, seed & 0xFFFFFFFF, 0x43524746, (received_mask ^ mask) & 0xFFFFFFFF)
    struct.pack_into('<H', out, 0x10, _crc16_ccitt_local(bytes(out[0x00:0x10])))
    for i in range(32):
        struct.pack_into('<I', out, 0x14 + i * 4, (words[i] ^ mask) & 0xFFFFFFFF)
    struct.pack_into('<H', out, 0x94, _crc16_ccitt_local(bytes(out[0x14:0x94])))
    return bytes(out)


def builtin_gifts(group: str) -> list[dict[str, Any]]:
    if group == 'boundless-b2':
        return [
            {
                'id': 951,
                'gameGroup': 'boundless-b2',
                'kind': 'pokemon',
                'title': 'Shiny Battle Bond Greninja',
                'text': 'A special Shiny Battle Bond\nGreninja from Mystery Gift!\nPick it up from the Deliveryman\nin any Pokemon Center.',
                'species': 658,
                'form': 2,
                'level': 50,
                'shiny': True,
                'item': 234,
                'ball': 16,
                'abilityType': 0,
                'moves': [594, 400, 58, 369],
                'otName': 'CLOUD',
                'once': True,
            },
            {
                'id': 952,
                'gameGroup': 'boundless-b2',
                'kind': 'item',
                'title': 'Charizardite X Gift',
                'text': 'A Mega Stone gift for\nBoundless Black 2!\nPick it up from the Deliveryman\nin any Pokemon Center.',
                'species': 0,
                'form': 0,
                'level': 0,
                'shiny': False,
                'item': 660,
                'ball': 0,
                'abilityType': 0,
                'moves': [0, 0, 0, 0],
                'otName': '',
                'once': True,
            },
            {
                'id': 953,
                'gameGroup': 'boundless-b2',
                'kind': 'item',
                'title': 'Master Ball Gift',
                'text': 'Thank you for playing pokebw-3ds!\nPick up your Master Ball from\nthe Deliveryman in any\nPokemon Center.',
                'species': 0,
                'form': 0,
                'level': 0,
                'shiny': False,
                'item': 1,
                'ball': 0,
                'abilityType': 0,
                'moves': [0, 0, 0, 0],
                'otName': '',
                'once': True,
            },
        ]
    return [
        {
            'id': 901,
            'gameGroup': 'bw2',
            'kind': 'pokemon',
            'title': 'Liberty Victini Gift',
            'text': 'A special Victini from\nCloudflare Mystery Gift!\nPick it up from the Deliveryman\nin any Pokemon Center.',
            'species': 494,
            'form': 0,
            'level': 50,
            'shiny': False,
            'item': 213,
            'ball': 16,
            'abilityType': 0,
            'moves': [557, 545, 94, 526],
            'otName': 'CLOUD',
            'once': True,
        },
        {
            'id': 902,
            'gameGroup': 'bw2',
            'kind': 'item',
            'title': 'Master Ball Gift',
            'text': 'Thank you for playing pokebw-3ds!\nPick up your Master Ball from\nthe Deliveryman in any\nPokemon Center.',
            'species': 0,
            'form': 0,
            'level': 0,
            'shiny': False,
            'item': 1,
            'ball': 0,
            'abilityType': 0,
            'moves': [0, 0, 0, 0],
            'otName': '',
            'once': True,
        },
    ]


def sanitize_code(raw: str) -> str | None:
    s = raw.strip().upper()
    if not (3 <= len(s) <= 12):
        return None
    if all(c.isalnum() and (c.isupper() or c.isdigit()) or c == '-' for c in s):
        return s
    return None


def gen_code() -> str:
    return ''.join(CODE_ALPHABET[secrets.randbelow(len(CODE_ALPHABET))] for _ in range(4))


def ws_frame(payload: bytes, opcode: int = 1) -> bytes:
    n = len(payload)
    if n < 126:
        hdr = bytes([0x80 | opcode, n])
    elif n < 65536:
        hdr = struct.pack('!BBH', 0x80 | opcode, 126, n)
    else:
        hdr = struct.pack('!BBQ', 0x80 | opcode, 127, n)
    return hdr + payload


async def ws_read_message(reader: asyncio.StreamReader) -> tuple[int, bytes] | None:
    chunks = []
    first_op = None
    while True:
        try:
            hdr = await reader.readexactly(2)
        except asyncio.IncompleteReadError:
            return None
        b0, b1 = hdr[0], hdr[1]
        fin = (b0 & 0x80) != 0
        op = b0 & 0x0F
        masked = (b1 & 0x80) != 0
        ln = b1 & 0x7F
        if ln == 126:
            ln = struct.unpack('!H', await reader.readexactly(2))[0]
        elif ln == 127:
            ln = struct.unpack('!Q', await reader.readexactly(8))[0]
        mask = await reader.readexactly(4) if masked else None
        data = await reader.readexactly(ln)
        if mask:
            data = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
        if op == 8:
            return 8, data
        if op == 9:
            return 9, data
        if op == 10:
            continue
        if first_op is None:
            first_op = op
        chunks.append(data)
        if fin:
            return first_op, b''.join(chunks)


class ClientConn:
    def __init__(self, writer: asyncio.StreamWriter):
        self.writer = writer
        self.peer: dict[str, Any] | None = None

    def send_json(self, obj: dict[str, Any]) -> None:
        try:
            data = json.dumps(obj, separators=(',', ':')).encode('utf-8')
            self.writer.write(ws_frame(data, 1))
        except Exception:
            pass


class RelayServer:
    def __init__(self) -> None:
        self.rooms: dict[str, list[ClientConn]] = {}
        self.custom_gifts: list[dict[str, Any]] = []
        self.gts_listings: list[dict[str, Any]] = []
        self.gts_seq = 0
        self.wonder_queue: list[dict[str, Any]] = []
        self.wonder_seq = 0
        self.dpw_gts: list[dict[str, Any]] = []
        self.dpw_bt: list[dict[str, Any]] = []
        self.gds_musicals: list[dict[str, Any]] = []
        self.gds_videos: list[dict[str, Any]] = []
        self.gds_seq = 0
        self.pwt_packs: dict[str, str] = {}
        self.avenue_visitors: list[dict[str, Any]] = []
        self.avenue_seq = 0
        self.profiles: dict[str, dict[str, Any]] = {}
        self.profile_seq = 0
        self.backups: dict[str, dict[str, Any]] = {}
        self.backup_seq = 0
        self.dreamradar_batches: list[dict[str, Any]] = []
        self.dreamradar_seq = 0
        self.dreamradar_tokens: dict[int, str] = {}
        self.memlinks: dict[str, dict[str, Any]] = {}
        self.gamesync_users: dict[int, dict[str, Any]] = {}
        self.gamesync_assets: dict[str, str] = {}
        self.livesync_hosts: dict[str, list[ClientConn]] = {}
        self.livesync_viewers: dict[str, list[ClientConn]] = {}
        self.livesync_snapshots: dict[str, str] = {}
        self.dwc_rooms: dict[str, list[ClientConn]] = {}

    def _all_gifts_for(self, grp: str) -> list[dict[str, Any]]:
        scheduled: list[dict[str, Any]] = []
        evergreen = list(builtin_gifts(grp))
        for g in self.custom_gifts:
            if g.get('gameGroup') in (grp, 'all'):
                evergreen = [x for x in evergreen if x['id'] != g['id']]
                if g.get('startsAt') or g.get('endsAt'):
                    scheduled.append(g)
                else:
                    evergreen.append(g)
        return scheduled + evergreen

    def _peers_in(self, code: str) -> list[dict[str, Any]]:
        return [c.peer for c in self.rooms.get(code, []) if c.peer is not None]

    def _alloc_id(self, code: str) -> int | None:
        used = {c.peer['id'] for c in self.rooms.get(code, []) if c.peer is not None}
        for i in range(1, 255):
            if i not in used:
                return i
        return None

    def _broadcast_except(self, code: str, skip_id: int, obj: dict[str, Any]) -> None:
        for c in list(self.rooms.get(code, [])):
            if c.peer is not None and c.peer['id'] != skip_id:
                c.send_json(obj)

    def _detach(self, code: str, conn: ClientConn) -> None:
        conns = self.rooms.get(code)
        if conns and conn in conns:
            conns.remove(conn)
        if conn.peer is not None:
            pid = conn.peer['id']
            conn.peer = None
            self._broadcast_except(code, pid, {'t': 'peer_leave', 'id': pid})
        if conns is not None and not conns:
            self.rooms.pop(code, None)

    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            raw_hdr = await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'), timeout=5.0)
        except Exception:
            writer.close()
            return

        lines = raw_hdr.decode('ascii', errors='replace').split('\r\n')
        parts = lines[0].split(' ')
        if len(parts) < 2:
            writer.close()
            return
        method, full_path = parts[0].upper(), parts[1]
        sp = urlsplit(full_path)
        path = sp.path
        qs = {k: v[0] for k, v in parse_qs(sp.query).items() if v}
        headers: dict[str, str] = {}
        for ln in lines[1:]:
            if ':' in ln:
                k, v = ln.split(':', 1)
                headers[k.strip().lower()] = v.strip()

        req_body = b''
        if method == 'POST':
            cl = int(headers.get('content-length', '0') or '0')
            if 0 < cl <= 2097152:
                try:
                    req_body = await asyncio.wait_for(reader.readexactly(cl), timeout=5.0)
                except Exception:
                    writer.close()
                    return

        def http_json(status: str, obj: dict[str, Any]) -> None:
            body = json.dumps(obj, separators=(',', ':')).encode('utf-8')
            resp = (
                f'HTTP/1.1 {status}\r\n'
                f'Content-Type: application/json\r\n'
                f'Access-Control-Allow-Origin: *\r\n'
                f'Content-Length: {len(body)}\r\n'
                f'Connection: close\r\n\r\n'
            ).encode('ascii') + body
            writer.write(resp)

        if method == 'OPTIONS':
            writer.write(
                b'HTTP/1.1 204 No Content\r\n'
                b'Access-Control-Allow-Origin: *\r\n'
                b'Access-Control-Allow-Methods: GET, POST, DELETE, OPTIONS\r\n'
                b'Access-Control-Allow-Headers: Content-Type, Authorization, X-Backup-Token, X-Profile-Token\r\n'
                b'Access-Control-Max-Age: 86400\r\n'
                b'Connection: close\r\n\r\n'
            )
            await writer.drain()
            writer.close()
            return

        if path in ('/', '/health') and method == 'GET':
            http_json('200 OK', {
                'ok': True,
                'service': 'unova-link-dev',
                'protocol': PROTOCOL_VERSION,
                'maxPeers': MAX_PEERS,
                'features': [
                    'rooms', 'shared_overworld', 'wm_tunnel', 'direct_trade',
                    'mystery_gift', 'gift_calendar', 'dream_radar', 'gts',
                    'gts_web_browser', 'battle_subway', 'battle_videos',
                    'musical_photos', 'pwt_downloads', 'join_avenue',
                    'profile_share', 'cloud_backups', 'wonder_trade',
                ],
            })
            await writer.drain()
            writer.close()
            return

        if path == '/api/rooms' and method == 'POST':
            code = gen_code()
            http_json('200 OK', {'code': code, 'wsPath': f'/room/{code}', 'protocol': PROTOCOL_VERSION})
            await writer.drain()
            writer.close()
            return

        # ---- Mystery Gifts & Calendar ----
        if path == '/api/v1/gifts' and method == 'GET':
            grp = game_group(qs.get('game', 'boundless-b2'))
            show_all = qs.get('schedule') == 'all'
            now_ms = int(time.time() * 1000)
            all_g = self._all_gifts_for(grp)
            gifts = all_g if show_all else [g for g in all_g if gift_is_active(g, now_ms)]
            http_json('200 OK', {
                'gameGroup': grp,
                'nowMs': now_ms,
                'schedule': 'all' if show_all else 'active',
                'gifts': gifts,
            })
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gifts/next' and method == 'GET':
            grp = game_group(qs.get('game', 'boundless-b2'))
            skip = {int(x) for x in qs.get('skip', '').split(',') if x.strip().isdigit()}
            now_ms = int(time.time() * 1000)
            for g in self._all_gifts_for(grp):
                if gift_is_active(g, now_ms) and g['id'] not in skip:
                    http_json('200 OK', {'found': True, 'gift': g})
                    await writer.drain()
                    writer.close()
                    return
            http_json('200 OK', {'found': False})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gifts' and method == 'POST':
            g = json.loads(req_body.decode('utf-8'))
            self.custom_gifts = [x for x in self.custom_gifts if x['id'] != g['id']]
            self.custom_gifts.append(g)
            http_json('200 OK', {'ok': True, 'id': g['id']})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gifts/bulk' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            if b.get('replaceCalendar'):
                self.custom_gifts = []
            incoming = b.get('gifts') or []
            for g in incoming:
                self.custom_gifts = [x for x in self.custom_gifts if x['id'] != g['id']]
                self.custom_gifts.append(g)
            http_json('200 OK', {'ok': True, 'count': len(incoming), 'total': len(self.custom_gifts)})
            await writer.drain()
            writer.close()
            return

        # ---- Native Pokémon Dream Radar (Unova Link -> Nintendo 3DS Link) ----
        if path == '/api/v1/dreamradar/lock' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            tid = int(b.get('trainerId', 0))
            tok = str(b.get('token', '')).strip()[:64]
            old_tok = str(b.get('oldToken', ''))
            if not tid or not tok:
                http_json('400 Bad Request', {'error': 'trainerId and token required'})
            elif self.dreamradar_tokens.get(tid) and old_tok != self.dreamradar_tokens[tid]:
                http_json('401 Unauthorized', {'error': 'unauthorized'})
            else:
                self.dreamradar_tokens[tid] = tok
                http_json('200 OK', {'ok': True, 'trainerId': tid, 'locked': True})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/dreamradar/queue' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            tid = int(b.get('trainerId', 0))
            got_tok = headers.get('x-dreamradar-token') or str(b.get('token', '')).strip()[:64]
            if tid and self.dreamradar_tokens.get(tid) and got_tok != self.dreamradar_tokens[tid]:
                http_json('401 Unauthorized', {'error': 'unauthorized'})
                await writer.drain()
                writer.close()
                return
            if tid and got_tok and tid not in self.dreamradar_tokens:
                self.dreamradar_tokens[tid] = got_tok
            legends = list(b.get('legends') or [])[:8]
            pokemon = list(b.get('pokemon') or [])[:6]
            items = list(b.get('items') or [])[:6]
            if not legends and not pokemon and not items:
                http_json('400 Bad Request', {'error': 'Empty batch'})
                await writer.drain()
                writer.close()
                return
            g = str(b.get('game') or 'all')
            grp = 'all' if g in ('', 'all') else game_group(g)
            self.dreamradar_seq += 1
            batch_id = f'dr-{self.dreamradar_seq}'
            self.dreamradar_batches.append({
                'batchId': batch_id,
                'gameGroup': grp,
                'trainerId': int(b.get('trainerId', 0)),
                'label': str(b.get('label', ''))[:48],
                'legends': legends,
                'pokemon': pokemon,
                'items': items,
                'createdMs': int(time.time() * 1000),
                'claimedBy': [],
            })
            http_json('200 OK', {'ok': True, 'batchId': batch_id})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/dreamradar/next' and method == 'GET':
            grp = game_group(qs.get('game', 'boundless-b2'))
            tid = int(qs.get('trainerId', '0') or '0')
            seed = int(qs.get('seed', '0') or '0')
            rmask = int(qs.get('receivedMask', '0') or '0')
            found = None
            for b in self.dreamradar_batches:
                if b['gameGroup'] in ('all', grp) and b['trainerId'] != 0 and b['trainerId'] == tid and tid not in b['claimedBy']:
                    found = b
                    break
            if found is None:
                for b in self.dreamradar_batches:
                    if b['gameGroup'] in ('all', grp) and b['trainerId'] == 0 and tid not in b['claimedBy']:
                        found = b
                        break
            if found is not None:
                raw = encode_cygnus_save_data(seed, rmask, found)
                http_json('200 OK', {
                    'hasData': True,
                    'batchId': found['batchId'],
                    'label': found['label'],
                    'cygnusB64': base64.b64encode(raw).decode('ascii'),
                })
            else:
                http_json('200 OK', {'hasData': False})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/dreamradar/ack' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            bid = str(b.get('batchId', ''))
            tid = int(b.get('trainerId', 0))
            acked = False
            for idx, entry in enumerate(self.dreamradar_batches):
                if entry['batchId'] == bid:
                    acked = True
                    if entry['trainerId'] != 0:
                        self.dreamradar_batches.pop(idx)
                    elif tid not in entry['claimedBy']:
                        entry['claimedBy'].append(tid)
                    break
            http_json('200 OK', {'ok': True, 'acked': acked})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/dreamradar/status' and method == 'GET':
            tid = int(qs.get('trainerId', '0') or '0')
            pending = [
                {
                    'batchId': b['batchId'],
                    'gameGroup': b['gameGroup'],
                    'trainerId': b['trainerId'],
                    'label': b['label'],
                    'legends': b['legends'],
                    'pokemonCount': len(b['pokemon']),
                    'itemCount': len(b['items']),
                    'createdMs': b['createdMs'],
                }
                for b in self.dreamradar_batches
                if b['trainerId'] in (0, tid) and tid not in b['claimedBy']
            ]
            http_json('200 OK', {'trainerId': tid, 'pendingCount': len(pending), 'batches': pending})
            await writer.drain()
            writer.close()
            return

        # ---- Memory Link & Game Sync ----
        if path == '/api/v1/memorylink' and method == 'GET':
            gsid = (qs.get('gsid') or qs.get('trainerId') or 'DEFAULT').strip()[:32] or 'DEFAULT'
            game = qs.get('game', 'boundless-b2')
            st = self.memlinks.get(gsid)
            if st:
                http_json('200 OK', {'ok': True, 'found': True, **{k: v for k, v in st.items() if k != 'editToken'}})
            else:
                http_json('200 OK', {
                    'ok': True, 'found': True, 'gsid': gsid, 'trainerName': 'Hilbert',
                    'trainerId': 54321, 'gender': 0, 'version': 20 if game == 'white2' else 21,
                    'starter': 0, 'memoriesMask': 0xFFFF,
                })
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/memorylink' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            gsid = str(b.get('gsid') or b.get('trainerId') or '').strip()[:32]
            if not gsid:
                http_json('400 Bad Request', {'error': 'invalid gsid'})
            else:
                tok = headers.get('x-profile-token') or str(b.get('editToken') or '').strip()[:64] or (gen_code() + gen_code())
                self.memlinks[gsid] = {
                    'gsid': gsid, 'trainerName': str(b.get('trainerName') or 'Hilbert')[:7],
                    'trainerId': int(b.get('trainerId', 54321)), 'gender': int(b.get('gender', 0)),
                    'version': int(b.get('version', 21)), 'starter': int(b.get('starter', 0)),
                    'memoriesMask': int(b.get('memoriesMask', 0xFFFF)), 'editToken': tok,
                }
                http_json('200 OK', {'ok': True, 'gsid': gsid, 'token': tok})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gamesync/queue' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            pid = int(b.get('profileId', 0))
            st = self.gamesync_users.setdefault(pid, {'pokemon': [], 'items': [], 'cgearSkinId': 0, 'pokedexSkinId': 0, 'musicalId': 0, 'tuckedIn': False})
            for k in ('cgearSkinId', 'pokedexSkinId', 'musicalId'):
                if int(b.get(k, 0)) > 0:
                    st[k] = int(b[k])
            if b.get('pokemon'):
                st['pokemon'] = list(b['pokemon'])[:10]
            if b.get('items'):
                st['items'] = list(b['items'])[:20]
            http_json('200 OK', {'ok': True, 'profileId': pid})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gamesync/asset' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            kind = str(b.get('kind', 'cgear'))
            aid = int(b.get('id', 1))
            self.gamesync_assets[f'{kind}:{aid}'] = b['dataB64']
            http_json('200 OK', {'ok': True, 'kind': kind, 'id': aid})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gamesync/asset' and method == 'GET':
            kind = qs.get('kind', 'cgear')
            aid = int(qs.get('id', '1') or '1')
            b64 = self.gamesync_assets.get(f'{kind}:{aid}')
            http_json('200 OK', {'ok': True, 'found': True, 'kind': kind, 'id': aid, 'dataB64': b64} if b64 else {'ok': True, 'found': False})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gamesync/rap' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            rt = int(b.get('requestType', 0))
            pid = int(b.get('profileId', 0))
            st = self.gamesync_users.setdefault(pid, {'pokemon': [], 'items': [], 'cgearSkinId': 0, 'pokedexSkinId': 0, 'musicalId': 0, 'tuckedIn': False})
            resp = bytearray(0x80 + 0x2A0)
            if rt == 2:
                struct.pack_into('<I', resp, 0x80, pid & 0xFFFFFFFF)
                for i, mon in enumerate(st['pokemon'][:10]):
                    off = 0x84 + i * 8
                    struct.pack_into('<HHBB', resp, off, int(mon.get('species', 0)), int(mon.get('moveId', 0)), int(mon.get('form', 0)), int(mon.get('sex', 0)))
                resp[0x80 + 0x57] = st['musicalId']
                resp[0x80 + 0x58] = st['cgearSkinId']
                resp[0x80 + 0x59] = st['pokedexSkinId']
                for i, it in enumerate(st['items'][:20]):
                    struct.pack_into('<H', resp, 0x80 + 0x5C + i * 2, int(it.get('item', 0)))
                    resp[0x80 + 0x84 + i] = int(it.get('count', 1))
            elif rt == 3:
                st['tuckedIn'] = True
                resp = bytearray(0x90)
            elif rt == 8:
                st['tuckedIn'] = False
                st['pokemon'] = []
                st['items'] = []
                st['cgearSkinId'] = st['pokedexSkinId'] = st['musicalId'] = 0
                resp = bytearray(0x90)
            elif rt == 7:
                resp = bytearray(32)
            else:
                resp = bytearray(0x90)
            http_json('200 OK', {'ok': True, 'httpStatus': 200, 'dataB64': base64.b64encode(bytes(resp)).decode('ascii')})
            await writer.drain()
            writer.close()
            return

        # ---- GTS ----
        if path == '/api/v1/dpw/gts' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            grp = game_group(str(b.get('game') or 'boundless-b2'))
            page = str(b.get('page', ''))
            pid = int(b.get('pid', 0))
            payload = bytes.fromhex(str(b.get('payloadHex', ''))) if b.get('payloadHex') else b''
            dpw_size = 296
            resp_hex = '0100'

            if page in (
                '/web/worldexchange/info.asp',
                '/web/battletower/info.asp',
                '/web/worldexchange/post_finish.asp',
                '/web/worldexchange/exchange_finish.asp',
            ):
                resp_hex = '0100'
            elif page == '/web/common/setProfile.asp':
                resp_hex = '0000000000000000'
            elif page == '/web/worldexchange/post.asp':
                if len(payload) < dpw_size:
                    resp_hex = '0300'
                elif any(s['gameGroup'] == grp and s['pid'] == pid for s in self.dpw_gts):
                    resp_hex = '0200'
                else:
                    rec = bytearray(payload[:dpw_size])
                    rec[0x108:0x10C] = struct.pack('<i', pid)
                    rec[0x123] = 0
                    species = struct.unpack_from('<h', rec, 0xEC)[0]
                    gender = struct.unpack_from('<b', rec, 0xEE)[0]
                    level = struct.unpack_from('<b', rec, 0xEF)[0]
                    country = rec[0x120]
                    self.dpw_gts.append({
                        'gameGroup': grp,
                        'pid': pid,
                        'species': species,
                        'gender': gender,
                        'level': level,
                        'country': country,
                        'isTrade': False,
                        'dataHex': bytes(rec).hex(),
                    })
                    resp_hex = '0100'
            elif page == '/web/worldexchange/get.asp':
                hit = next((s for s in self.dpw_gts if s['gameGroup'] == grp and s['pid'] == pid), None)
                resp_hex = hit['dataHex'] if hit else '0500'
            elif page == '/web/worldexchange/result.asp':
                hit = next((s for s in self.dpw_gts if s['gameGroup'] == grp and s['pid'] == pid), None)
                if not hit:
                    resp_hex = '0500'
                elif not hit['isTrade']:
                    resp_hex = '0400'
                else:
                    resp_hex = hit['dataHex']
            elif page == '/web/worldexchange/return.asp':
                idx = next((i for i, s in enumerate(self.dpw_gts) if s['gameGroup'] == grp and s['pid'] == pid), None)
                if idx is None:
                    resp_hex = '0300'
                elif self.dpw_gts[idx]['isTrade']:
                    resp_hex = '0500'
                else:
                    self.dpw_gts.pop(idx)
                    resp_hex = '0100'
            elif page == '/web/worldexchange/delete.asp':
                self.dpw_gts = [s for s in self.dpw_gts if not (s['gameGroup'] == grp and s['pid'] == pid)]
                resp_hex = '0100'
            elif page == '/web/worldexchange/search.asp':
                if len(payload) < 7:
                    resp_hex = '0100'
                else:
                    species = struct.unpack_from('<h', payload, 0)[0]
                    gender = struct.unpack_from('<b', payload, 2)[0]
                    min_lv = struct.unpack_from('<b', payload, 3)[0]
                    max_lv = struct.unpack_from('<b', payload, 4)[0]
                    max_num = max(1, min(7, payload[6]))
                    country = payload[7] if len(payload) >= 8 else 0
                    chunks = ['0100']
                    for s in reversed(self.dpw_gts):
                        if len(chunks) - 1 >= max_num:
                            break
                        if s['gameGroup'] != grp or s['isTrade'] or s['pid'] == pid:
                            continue
                        if species and s['species'] != species:
                            continue
                        if gender and s['gender'] != gender:
                            continue
                        if min_lv and s['level'] < min_lv:
                            continue
                        if max_lv and s['level'] > max_lv:
                            continue
                        if country and s['country'] != country:
                            continue
                        chunks.append(s['dataHex'])
                    resp_hex = ''.join(chunks)
            elif page == '/web/worldexchange/exchange.asp':
                if len(payload) < dpw_size + 4:
                    resp_hex = '0200'
                else:
                    target_pid = struct.unpack_from('<i', payload, 0x128)[0]
                    slot = next(
                        (s for s in self.dpw_gts if s['gameGroup'] == grp and s['pid'] == target_pid and not s['isTrade']),
                        None,
                    )
                    if slot is None:
                        resp_hex = '0200'
                    else:
                        target_hex = slot['dataHex']
                        inc = bytearray(payload[:dpw_size])
                        inc[0x108:0x10C] = struct.pack('<i', pid)
                        inc[0x123] = 1
                        slot['isTrade'] = True
                        slot['dataHex'] = bytes(inc).hex()
                        resp_hex = target_hex

            elif page == '/web/battletower/roomnum.asp':
                resp_hex = '0a00'
            elif page == '/web/battletower/upload.asp':
                if len(payload) < 0xF0 + 3:
                    resp_hex = '0200'
                else:
                    rank, room, wins = payload[0xF0], payload[0xF1], payload[0xF2]
                    self.dpw_bt = [
                        e for e in self.dpw_bt
                        if not (e['gameGroup'] == grp and e['pid'] == pid and e['rank'] == rank and e['room'] == room)
                    ]
                    self.dpw_bt.append({
                        'gameGroup': grp, 'pid': pid, 'rank': rank, 'room': room, 'wins': wins,
                        'teamHex': payload[:0xF0].hex(),
                    })
                    resp_hex = '0100'
            elif page == '/web/battletower/download.asp':
                rank = payload[0] if len(payload) > 0 else 0
                room = payload[1] if len(payload) > 1 else 0
                out = bytearray(0xA8C)
                picked = [e for e in reversed(self.dpw_bt) if e['gameGroup'] == grp and e['rank'] == rank and e['room'] == room][:7]
                if len(picked) < 7:
                    for e in reversed(self.dpw_bt):
                        if len(picked) >= 7:
                            break
                        if e['gameGroup'] == grp and e not in picked:
                            picked.append(e)
                for slot in range(7):
                    off = slot * 0xF0
                    if slot < len(picked):
                        raw = bytes.fromhex(picked[slot]['teamHex'])
                        out[off:off + 0xF0] = raw[:0xF0]
                    else:
                        label = f'UNOVA{slot + 1}'.encode('utf-16-le') + b'\xff\xff'
                        out[off:off + len(label)] = label
                        out[off + 0x10:off + 0x14] = bytes([21, 2, 49, 1])
                        struct.pack_into('<I', out, off + 0x14, 10001 + slot)
                        for p_i, sp in enumerate((497, 500, 503)):
                            pb = off + 0x38 + p_i * 0x38
                            struct.pack_into('<HH4HIII', out, pb, sp, 234, 437, 202, 235, 347, 10001 + slot, 0x12345678 + slot, 0x3FFFFFFF)
                            out[pb + 30:pb + 33] = bytes([2, 1, 255])
                            out[pb + 34:pb + 36] = b'\xff\xff'
                resp_hex = bytes(out).hex()

            http_json('200 OK', {'ok': True, 'dataHex': resp_hex})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/dpw/gts/listings' and method == 'GET':
            grp = game_group(qs.get('game', 'boundless-b2'))
            fsp = int(qs.get('species', '0') or '0')
            fpid = int(qs['pid']) if 'pid' in qs and qs['pid'] else None
            out = []
            for s in reversed(self.dpw_gts):
                if s['gameGroup'] != grp:
                    continue
                if fsp and s['species'] != fsp:
                    continue
                if fpid is not None and s['pid'] != fpid:
                    continue
                raw = bytes.fromhex(s['dataHex'])
                want_sp, want_g, want_min, want_max = (
                    struct.unpack_from('<hbbb', raw, 0xF0) if len(raw) >= 0xF6 else (0, 0, 0, 0)
                )
                out.append({
                    'pid': s['pid'], 'species': s['species'], 'gender': s['gender'], 'level': s['level'],
                    'wantSpecies': want_sp, 'wantGender': want_g, 'wantMinLv': want_min, 'wantMaxLv': want_max,
                    'country': s['country'], 'isTrade': s['isTrade'],
                })
            http_json('200 OK', {'gameGroup': grp, 'count': len(out), 'listings': out})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gds' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            grp = game_group(str(b.get('game') or 'boundless-b2'))
            req_code = int(b.get('reqCode', 0))
            pid = int(b.get('pid', 0))
            payload = base64.b64decode(b['payloadB64']) if b.get('payloadB64') else bytes.fromhex(b.get('payloadHex', ''))
            resp = bytearray(struct.pack('<HH', req_code, 0))
            if req_code == 21000:
                if len(payload) < 0x230:
                    struct.pack_into('<H', resp, 2, 1)
                else:
                    self.gds_seq += 1
                    code = 10_0000_0000_00 + self.gds_seq
                    sp = struct.unpack_from('<H', payload, 0x84)[0]
                    self.gds_musicals.append({'gameGroup': grp, 'pid': pid, 'code': code, 'species': sp, 'dataB64': base64.b64encode(payload[:0x230]).decode('ascii')})
                    resp.extend(struct.pack('<Q', code))
            elif req_code == 21001:
                want_sp = struct.unpack_from('<q', payload, 4)[0] & 0xFFFF if len(payload) >= 12 else 0
                hits = [m for m in reversed(self.gds_musicals) if m['gameGroup'] == grp and (not want_sp or m['species'] == want_sp)][:5]
                resp.extend(struct.pack('<iI', len(hits), 0))
                for m in hits:
                    resp.extend(struct.pack('<iIQ', m['pid'], 0, m['code']))
                    raw = base64.b64decode(m['dataB64'])
                    resp.extend(raw.ljust(0x230, b'\x00')[:0x230])
            elif req_code == 22000:
                if len(payload) < 0xC8 + 0x104:
                    struct.pack_into('<H', resp, 2, 1)
                else:
                    self.gds_seq += 1
                    code = 50_0000_0000_00 + self.gds_seq
                    video = bytearray(payload[:-0x104])
                    struct.pack_into('<Q', video, 0xB8, code)
                    species = [struct.unpack_from('<H', video, 0x80 + i * 2)[0] for i in range(12)]
                    species = [sp for sp in species if sp]
                    mode = struct.unpack_from('<H', video, 0x80 + 38)[0]
                    self.gds_videos.append({
                        'gameGroup': grp, 'pid': pid, 'code': code, 'favorites': 0,
                        'mode': mode, 'country': video[0x17], 'area': video[0x18], 'species': species,
                        'outlineB64': base64.b64encode(bytes(video[:0xC8])).decode('ascii'),
                        'videoB64': base64.b64encode(bytes(video)).decode('ascii'),
                    })
                    resp.extend(struct.pack('<Q', code))
            elif req_code == 22001:
                st = struct.unpack_from('<H', payload, 0)[0] if len(payload) >= 2 else 1
                wsp, wmode, wmask, wc, wa = struct.unpack_from('<HHHBB', payload, 4) if len(payload) >= 12 else (0, 0, 0, 0xFF, 0xFF)
                hits = []
                for v in self.gds_videos:
                    if v['gameGroup'] != grp:
                        continue
                    if st == 0:
                        if wsp and wsp not in v['species']: continue
                        if wmask and (v['mode'] & wmask) != (wmode & wmask): continue
                        if wc != 0xFF and v['country'] != wc: continue
                        if wa != 0xFF and v['area'] != wa: continue
                    hits.append(v)
                if st == 2:
                    hits.sort(key=lambda x: (-x['favorites'], -x['code']))
                else:
                    hits.reverse()
                hits = hits[:30]
                resp.extend(struct.pack('<iI', len(hits), 0))
                for v in hits:
                    resp.extend(struct.pack('<iIQ', v['pid'], 0, v['code']))
                    resp.extend(base64.b64decode(v['outlineB64']).ljust(0xC8, b'\x00')[:0xC8])
            elif req_code == 22002:
                code = struct.unpack_from('<Q', payload, 0)[0] if len(payload) >= 8 else 0
                v = next((x for x in self.gds_videos if x['code'] == code), None)
                if v:
                    resp.extend(struct.pack('<iIQ', v['pid'], 0, v['code']))
                    resp.extend(base64.b64decode(v['videoB64']))
                else:
                    struct.pack_into('<H', resp, 2, 2)
            elif req_code == 22003:
                code = struct.unpack_from('<Q', payload, 0)[0] if len(payload) >= 8 else 0
                for v in self.gds_videos:
                    if v['code'] == code:
                        v['favorites'] += 1
            http_json('200 OK', {'ok': True, 'dataB64': base64.b64encode(bytes(resp)).decode('ascii')})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gds/videos' and method == 'GET':
            grp = game_group(qs.get('game', 'boundless-b2'))
            vids = [{'code': str(v['code']), 'pid': v['pid'], 'favorites': v['favorites'], 'mode': v['mode'], 'species': v['species'], 'country': v['country']} for v in reversed(self.gds_videos) if v['gameGroup'] == grp]
            http_json('200 OK', {'gameGroup': grp, 'videos': vids})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/pwt/pack' and method == 'GET':
            grp = game_group(qs.get('game', 'boundless-b2'))
            b64 = self.pwt_packs.get(grp)
            http_json('200 OK', {'found': True, 'gameGroup': grp, 'dataB64': b64} if b64 else {'found': False, 'gameGroup': grp})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/pwt' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            grp = game_group(str(b.get('game') or 'boundless-b2'))
            raw = bytearray(base64.b64decode(b['packB64']))
            raw.extend(b'\x00' * max(0, 0xD8F4 - len(raw)))
            raw = raw[:0xD8F4]
            crc = 0xFFFF
            for byte in raw[:-4]:
                crc ^= byte << 8
                for _ in range(8):
                    crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
            struct.pack_into('<I', raw, 0xD8F0, crc)
            self.pwt_packs[grp] = base64.b64encode(bytes(raw)).decode('ascii')
            http_json('200 OK', {'ok': True, 'gameGroup': grp, 'size': 0xD8F4})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/avenue/publish' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            grp = game_group(str(b.get('game') or 'boundless-b2'))
            tid = int(b.get('trainerId', 0))
            self.avenue_seq += 1
            self.avenue_visitors = [v for v in self.avenue_visitors if not (v['gameGroup'] == grp and v['trainerId'] == tid)]
            self.avenue_visitors.append({'gameGroup': grp, 'trainerId': tid, 'name': str(b.get('name', ''))[:16], 'visitorB64': b['visitorB64'], 'updatedSeq': self.avenue_seq})
            http_json('200 OK', {'ok': True, 'seq': self.avenue_seq})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/avenue/visitors' and method == 'GET':
            grp = game_group(qs.get('game', 'boundless-b2'))
            excl = int(qs.get('exclude', '0') or '0')
            lim = min(int(qs.get('limit', '4') or '4'), 8)
            vis = [{'trainerId': v['trainerId'], 'name': v['name'], 'visitorB64': v['visitorB64']} for v in reversed(self.avenue_visitors) if v['gameGroup'] == grp and (not excl or v['trainerId'] != excl)][:lim]
            http_json('200 OK', {'gameGroup': grp, 'count': len(vis), 'visitors': vis})
            await writer.drain()
            writer.close()
            return

        if path in ('/api/v1/leaderboards', '/api/v1/profiles') and method == 'GET':
            g = qs.get('game', 'boundless-b2')
            grp = 'all' if g == 'all' else game_group(g)
            sort = qs.get('sort', 'dexCaught')
            lim = max(1, min(200, int(qs.get('limit', '50') or '50')))
            entries = []
            for p in self.profiles.values():
                if not p.get('public', True):
                    continue
                if grp != 'all' and game_group(p['game']) != grp:
                    continue
                pr = p.get('profile') or {}
                st = pr.get('stats') if isinstance(pr.get('stats'), dict) else pr
                entries.append({
                    'id': p['id'], 'game': p['game'], 'gameGroup': game_group(p['game']),
                    'trainerName': pr.get('trainerName') or pr.get('name') or p['id'],
                    'trainerId': int(pr.get('trainerId') or 0),
                    'badges': int(st.get('badges') or pr.get('badges') or 0),
                    'dexCaught': int(st.get('dexCaught') or pr.get('dexCaught') or 0),
                    'dexSeen': int(st.get('dexSeen') or pr.get('dexSeen') or 0),
                    'shinies': int(st.get('shinies') or pr.get('shinies') or 0),
                    'altForms': int(st.get('altForms') or pr.get('altForms') or 0),
                    'legendaries': int(st.get('legendaries') or pr.get('legendaries') or 0),
                    'playTimeSeconds': int(st.get('playTimeSeconds') or pr.get('playTimeSeconds') or 0),
                    'updatedSeq': p['updatedSeq'], 'updatedMs': p.get('updatedMs', 0),
                })
            entries.sort(key=lambda e: e.get(sort, e['dexCaught']), reverse=True)
            ranked = [{**e, 'rank': i + 1} for i, e in enumerate(entries[:lim])]
            http_json('200 OK', {'ok': True, 'gameGroup': grp, 'sort': sort, 'total': len(entries), 'nowMs': int(time.time() * 1000), 'entries': ranked})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/profile/publish' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            pid_slug = str(b.get('id', '')).strip()[:32] or gen_code() + gen_code()
            req_tok = headers.get('x-profile-token') or str(b.get('token', '')).strip()[:64]
            prev = self.profiles.get(pid_slug)
            if prev and prev.get('editToken') and req_tok != prev['editToken']:
                http_json('401 Unauthorized', {'error': 'unauthorized'})
                await writer.drain()
                writer.close()
                return
            edit_tok = (prev['editToken'] if prev and prev.get('editToken') else (req_tok or gen_code() + gen_code() + gen_code()))
            self.profile_seq += 1
            now_ms = int(time.time() * 1000)
            pub = bool(b.get('public', True))
            self.profiles[pid_slug] = {
                'id': pid_slug, 'game': str(b.get('game') or 'boundless-b2'), 'public': pub,
                'editToken': edit_tok, 'updatedSeq': self.profile_seq, 'updatedMs': now_ms,
                'profile': b.get('profile', {}),
            }
            http_json('200 OK', {'ok': True, 'id': pid_slug, 'token': edit_tok, 'public': pub, 'url': f'/api/v1/profile/{pid_slug}', 'updatedSeq': self.profile_seq, 'updatedMs': now_ms})
            await writer.drain()
            writer.close()
            return

        if path.startswith('/api/v1/profile/') and method in ('GET', 'DELETE'):
            slug = path[len('/api/v1/profile/'):]
            prof = self.profiles.get(slug)
            if not prof:
                http_json('404 Not Found', {'error': 'not_found'})
            elif method == 'GET':
                http_json('200 OK', {'ok': True, **{k: v for k, v in prof.items() if k != 'editToken'}})
            else:
                got_tok = headers.get('x-profile-token') or qs.get('token', '')
                if prof.get('editToken') and got_tok != prof['editToken']:
                    http_json('401 Unauthorized', {'error': 'unauthorized'})
                else:
                    self.profiles.pop(slug, None)
                    http_json('200 OK', {'ok': True, 'deleted': True, 'id': slug})
            await writer.drain()
            writer.close()
            return

        if path in ('/api/v1/backups', '/api/v1/cloudsaves') and method == 'GET':
            got_tok = headers.get('x-backup-token') or qs.get('token', '')
            if not got_tok:
                http_json('401 Unauthorized', {'error': 'missing_token'})
            else:
                saves = [
                    {'id': v['id'], 'game': v['game'], 'label': v['label'], 'size': v['size'], 'seq': v['seq'], 'updatedMs': v.get('updatedMs', 0), 'meta': v.get('meta', {})}
                    for v in reversed(list(self.backups.values())) if v['token'] == got_tok
                ]
                http_json('200 OK', {'ok': True, 'count': len(saves), 'backups': saves})
            await writer.drain()
            writer.close()
            return

        if path in ('/api/v1/backups/upload', '/api/v1/cloudsaves', '/api/v1/cloudsaves/upload') and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            raw = base64.b64decode(b['dataB64'])
            bid = str(b.get('id', '')).strip()[:32] or (gen_code() + gen_code())
            tok = headers.get('x-backup-token') or str(b.get('token', '')).strip()[:64] or (gen_code() + gen_code() + gen_code())
            prev = self.backups.get(bid)
            if prev and prev['token'] and tok != prev['token']:
                http_json('401 Unauthorized', {'error': 'unauthorized'})
                await writer.drain()
                writer.close()
                return
            self.backup_seq += 1
            now_ms = int(time.time() * 1000)
            self.backups[bid] = {
                'id': bid, 'game': str(b.get('game') or 'boundless-b2'),
                'label': str(b.get('label', ''))[:48], 'token': tok, 'size': len(raw),
                'seq': self.backup_seq, 'updatedMs': now_ms, 'meta': b.get('meta', {}),
                'dataB64': b['dataB64'],
            }
            http_json('200 OK', {'ok': True, 'id': bid, 'token': tok, 'game': self.backups[bid]['game'], 'label': self.backups[bid]['label'], 'size': len(raw), 'seq': self.backup_seq, 'updatedMs': now_ms, 'meta': b.get('meta', {})})
            await writer.drain()
            writer.close()
            return

        if (path.startswith('/api/v1/backups/') or path.startswith('/api/v1/cloudsaves/')) and method in ('GET', 'DELETE'):
            bid = path.split('/', 4)[-1]
            bk = self.backups.get(bid)
            if not bk:
                http_json('404 Not Found', {'error': 'not_found'})
            else:
                got_tok = headers.get('x-backup-token') or qs.get('token', '')
                if bk['token'] and got_tok != bk['token']:
                    http_json('401 Unauthorized', {'error': 'unauthorized'})
                elif method == 'DELETE':
                    self.backups.pop(bid, None)
                    http_json('200 OK', {'ok': True, 'deleted': True, 'id': bid})
                else:
                    http_json('200 OK', {'ok': True, **{k: v for k, v in bk.items() if k != 'token'}})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gts/search' and method == 'GET':
            grp = game_group(qs.get('game', 'boundless-b2'))
            fsp = int(qs.get('species', '0') or '0')
            excl = qs.get('exclude', '')
            lim = min(int(qs.get('limit', '12') or '12'), 24)
            hits = []
            for x in reversed(self.gts_listings):
                if x['status'] != 'open' or x['gameGroup'] != grp:
                    continue
                if fsp and x['species'] != fsp:
                    continue
                if excl and x['depositor'] == excl:
                    continue
                hits.append({
                    'id': x['id'],
                    'trainerName': x['trainerName'],
                    'species': x['species'],
                    'form': x['form'],
                    'level': x['level'],
                    'gender': x['gender'],
                    'shiny': x['shiny'],
                    'wantSpecies': x['wantSpecies'],
                    'wantMinLv': x['wantMinLv'],
                    'wantMaxLv': x['wantMaxLv'],
                    'wantGender': x['wantGender'],
                })
                if len(hits) >= lim:
                    break
            http_json('200 OK', {'listings': hits})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gts/deposit' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            phex = str(b.get('pkmHex', ''))
            if not is_valid_pkm_hex(phex) or not b.get('species') or not b.get('wantSpecies'):
                http_json('400 Bad Request', {'error': 'invalid_deposit'})
                await writer.drain()
                writer.close()
                return
            dep = str(b.get('depositor', ''))
            if any(x['depositor'] == dep and x['status'] == 'open' for x in self.gts_listings):
                http_json('409 Conflict', {'error': 'already_open'})
                await writer.drain()
                writer.close()
                return
            self.gts_seq += 1
            self.gts_listings.append({
                'id': self.gts_seq,
                'gameGroup': game_group(str(b.get('game', 'boundless-b2'))),
                'depositor': dep,
                'trainerName': str(b.get('trainerName', 'Player'))[:16],
                'species': int(b['species']),
                'form': int(b.get('form', 0)),
                'level': int(b.get('level', 1)),
                'gender': int(b.get('gender', 0)),
                'shiny': bool(b.get('shiny', False)),
                'wantSpecies': int(b['wantSpecies']),
                'wantMinLv': int(b.get('wantMinLv', 1)),
                'wantMaxLv': int(b.get('wantMaxLv', 100)),
                'wantGender': int(b.get('wantGender', 0)),
                'pkmHex': phex,
                'status': 'open',
                'tradedPkmHex': '',
                'traderName': '',
            })
            http_json('200 OK', {'ok': True, 'listingId': self.gts_seq})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gts/trade' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            phex = str(b.get('pkmHex', ''))
            lid = int(b.get('listingId', 0))
            item = next((x for x in self.gts_listings if x['id'] == lid and x['status'] == 'open'), None)
            if not item or not is_valid_pkm_hex(phex):
                http_json('404 Not Found', {'error': 'unavailable'})
                await writer.drain()
                writer.close()
                return
            if item['wantSpecies'] != int(b.get('species', 0)):
                http_json('400 Bad Request', {'error': 'species_mismatch'})
                await writer.drain()
                writer.close()
                return
            lv = int(b.get('level', 1))
            if lv < item['wantMinLv'] or (item['wantMaxLv'] > 0 and lv > item['wantMaxLv']):
                http_json('400 Bad Request', {'error': 'level_mismatch'})
                await writer.drain()
                writer.close()
                return
            gd = int(b.get('gender', 0))
            if item['wantGender'] != 0 and ((item['wantGender'] == 1 and gd != 0) or (item['wantGender'] == 2 and gd != 1)):
                http_json('400 Bad Request', {'error': 'gender_mismatch'})
                await writer.drain()
                writer.close()
                return
            received = item['pkmHex']
            orig_trainer = item['trainerName']
            item['status'] = 'traded'
            item['tradedPkmHex'] = phex
            item['traderName'] = str(b.get('trainerName', 'Player'))[:16]
            http_json('200 OK', {'ok': True, 'receivedPkmHex': received, 'traderName': orig_trainer})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gts/check' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            dep = str(b.get('depositor', ''))
            lid = int(b.get('listingId', 0))
            idx = next((i for i, x in enumerate(self.gts_listings)
                        if x['depositor'] == dep and (lid == 0 or x['id'] == lid)), None)
            if idx is None:
                http_json('200 OK', {'status': 'none'})
            elif self.gts_listings[idx]['status'] == 'traded':
                entry = self.gts_listings.pop(idx)
                http_json('200 OK', {
                    'status': 'traded',
                    'listingId': entry['id'],
                    'receivedPkmHex': entry['tradedPkmHex'],
                    'traderName': entry['traderName'],
                })
            else:
                e = self.gts_listings[idx]
                http_json('200 OK', {'status': 'open', 'listingId': e['id'], 'species': e['species'], 'wantSpecies': e['wantSpecies']})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/gts/withdraw' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            dep = str(b.get('depositor', ''))
            lid = int(b.get('listingId', 0))
            idx = next((i for i, x in enumerate(self.gts_listings)
                        if x['depositor'] == dep and (lid == 0 or x['id'] == lid)), None)
            if idx is None:
                http_json('404 Not Found', {'error': 'not_found'})
            else:
                entry = self.gts_listings.pop(idx)
                was_traded = entry['status'] == 'traded'
                http_json('200 OK', {'ok': True, 'wasTraded': was_traded,
                                     'pkmHex': entry['tradedPkmHex'] if was_traded else entry['pkmHex']})
            await writer.drain()
            writer.close()
            return

        # ---- Wonder Trade ----
        if path == '/api/v1/wondertrade/submit' and method == 'POST':
            b = json.loads(req_body.decode('utf-8'))
            phex = str(b.get('pkmHex', ''))
            if not is_valid_pkm_hex(phex) or not b.get('species'):
                http_json('400 Bad Request', {'error': 'invalid_wonder'})
                await writer.drain()
                writer.close()
                return
            grp = game_group(str(b.get('game', 'boundless-b2')))
            waiting = next((x for x in self.wonder_queue if not x['matched'] and x['gameGroup'] == grp), None)
            if waiting is not None:
                partner_hex = waiting['pkmHex']
                partner_name = waiting['trainerName']
                waiting['matched'] = True
                waiting['receivedPkmHex'] = phex
                waiting['partnerName'] = str(b.get('trainerName', 'Player'))[:16]
                http_json('200 OK', {'matched': True, 'receivedPkmHex': partner_hex, 'partnerName': partner_name})
            else:
                self.wonder_seq += 1
                self.wonder_queue.append({
                    'ticketId': self.wonder_seq,
                    'gameGroup': grp,
                    'trainerName': str(b.get('trainerName', 'Player'))[:16],
                    'species': int(b['species']),
                    'form': int(b.get('form', 0)),
                    'level': int(b.get('level', 1)),
                    'shiny': bool(b.get('shiny', False)),
                    'pkmHex': phex,
                    'matched': False,
                    'receivedPkmHex': '',
                    'partnerName': '',
                })
                http_json('200 OK', {'matched': False, 'ticketId': self.wonder_seq})
            await writer.drain()
            writer.close()
            return

        if path == '/api/v1/wondertrade/status' and method == 'GET':
            tid = int(qs.get('ticket', '0') or '0')
            idx = next((i for i, x in enumerate(self.wonder_queue) if x['ticketId'] == tid), None)
            if idx is None:
                http_json('404 Not Found', {'error': 'not_found'})
            elif self.wonder_queue[idx]['matched']:
                e = self.wonder_queue.pop(idx)
                http_json('200 OK', {'matched': True, 'receivedPkmHex': e['receivedPkmHex'], 'partnerName': e['partnerName']})
            else:
                http_json('200 OK', {'matched': False, 'ticketId': tid})
            await writer.drain()
            writer.close()
            return

        if path.startswith('/room/') and headers.get('upgrade', '').lower() == 'websocket':
            code = sanitize_code(path[6:])
            ws_key = headers.get('sec-websocket-key')
            if not code or not ws_key:
                http_json('400 Bad Request', {'error': 'bad_room_or_ws'})
                await writer.drain()
                writer.close()
                return
            accept = base64.b64encode(hashlib.sha1((ws_key + WS_GUID).encode('ascii')).digest()).decode('ascii')
            writer.write((
                'HTTP/1.1 101 Switching Protocols\r\n'
                'Upgrade: websocket\r\n'
                'Connection: Upgrade\r\n'
                f'Sec-WebSocket-Accept: {accept}\r\n\r\n'
            ).encode('ascii'))
            await writer.drain()

            conn = ClientConn(writer)
            self.rooms.setdefault(code, []).append(conn)
            try:
                while True:
                    msg = await ws_read_message(reader)
                    if msg is None:
                        break
                    op, payload = msg
                    if op == 8:
                        break
                    if op == 9:
                        writer.write(ws_frame(payload, 10))
                        await writer.drain()
                        continue
                    try:
                        obj = json.loads(payload.decode('utf-8'))
                    except Exception:
                        conn.send_json({'t': 'error', 'code': 'bad_json', 'message': 'Malformed message'})
                        await writer.drain()
                        continue

                    t = obj.get('t')
                    if t == 'ping':
                        conn.send_json({'t': 'pong'})
                    elif t == 'join':
                        game = str(obj.get('game', 'black2'))[:20]
                        grp = game_group(game)
                        peers = self._peers_in(code)
                        if conn.peer is None:
                            if len(peers) >= MAX_PEERS:
                                conn.send_json({'t': 'error', 'code': 'room_full', 'message': 'Room is full'})
                                break
                            if peers and peers[0]['group'] != grp:
                                conn.send_json({'t': 'error', 'code': 'game_mismatch', 'message': 'Game mismatch'})
                                break
                            pid = self._alloc_id(code)
                            if pid is None:
                                break
                            conn.peer = {
                                'id': pid,
                                'game': game,
                                'group': grp,
                                'name': str(obj.get('name', 'Player'))[:16],
                                'gender': int(obj.get('gender', 0)),
                                'modelId': int(obj.get('modelId', 0)),
                                'zoneId': int(obj.get('zoneId', 0)),
                                'x': int(obj.get('x', 0)),
                                'y': int(obj.get('y', 0)),
                                'z': int(obj.get('z', 0)),
                                'dir': int(obj.get('dir', 0)),
                                'drawStatus': int(obj.get('drawStatus', 0)),
                            }
                            if obj.get('follower') is not None:
                                conn.peer['follower'] = obj['follower']
                            conn.send_json({
                                't': 'welcome',
                                'protocol': PROTOCOL_VERSION,
                                'peerId': pid,
                                'code': code,
                                'game': game,
                                'peers': peers,
                            })
                            self._broadcast_except(code, pid, {'t': 'peer_join', 'peer': conn.peer})
                    elif t == 'pos' and conn.peer is not None:
                        p = conn.peer
                        p['zoneId'] = int(obj.get('zoneId', p['zoneId']))
                        p['x'] = int(obj.get('x', p['x']))
                        p['y'] = int(obj.get('y', p['y']))
                        p['z'] = int(obj.get('z', p['z']))
                        p['dir'] = int(obj.get('dir', p['dir']))
                        p['drawStatus'] = int(obj.get('drawStatus', p['drawStatus']))
                        if int(obj.get('modelId', 0)) != 0:
                            p['modelId'] = int(obj['modelId'])
                        if 'follower' in obj:
                            if obj['follower'] is None:
                                p.pop('follower', None)
                            else:
                                p['follower'] = obj['follower']
                        out = {
                            't': 'peer_pos',
                            'id': p['id'],
                            'zoneId': p['zoneId'],
                            'x': p['x'],
                            'y': p['y'],
                            'z': p['z'],
                            'dir': p['dir'],
                            'drawStatus': p['drawStatus'],
                            'modelId': p['modelId'],
                        }
                        if 'follower' in p:
                            out['follower'] = p['follower']
                        self._broadcast_except(code, p['id'], out)
                    elif t == 'direct' and conn.peer is not None:
                        to_id = int(obj.get('to', 0))
                        for other in self.rooms.get(code, []):
                            if other.peer and other.peer['id'] == to_id:
                                other.send_json({
                                    't': 'direct',
                                    'from': conn.peer['id'],
                                    'kind': str(obj.get('kind', '')),
                                    'payload': obj.get('payload'),
                                })
                                break
                    elif t == 'wm_beacon' and conn.peer is not None:
                        self._broadcast_except(code, conn.peer['id'], {
                            't': 'wm_beacon', 'from': conn.peer['id'],
                            'mac': str(obj.get('mac', '')), 'ggid': int(obj.get('ggid', 0)),
                            'tgid': int(obj.get('tgid', 0)), 'pSize': int(obj.get('pSize', 0)),
                            'cSize': int(obj.get('cSize', 0)), 'entry': int(obj.get('entry', 1)),
                            'infoB64': str(obj.get('infoB64', '')),
                        })
                    elif t in ('wm_connect', 'wm_connect_ack', 'wm_mp', 'wm_disconnect', 'irc_frame') and conn.peer is not None:
                        to_id = int(obj.get('to', 0))
                        fwd = {k: v for k, v in obj.items() if k != 'to'}
                        fwd['from'] = conn.peer['id']
                        if to_id == 0:
                            self._broadcast_except(code, conn.peer['id'], fwd)
                        else:
                            for other in self.rooms.get(code, []):
                                if other.peer and other.peer['id'] == to_id:
                                    other.send_json(fwd)
                                    break
                    elif t == 'leave':
                        break
                    await writer.drain()
            finally:
                self._detach(code, conn)
                try:
                    writer.close()
                except Exception:
                    pass
            return

        if path.startswith('/livesync/') and method == 'GET':
            key = headers.get('sec-websocket-key')
            if not key:
                http_json('426 Upgrade Required', {'error': 'websocket_required'})
                await writer.drain()
                writer.close()
                return
            tok = path[len('/livesync/'):].strip('/')[:32] or 'DEFAULT'
            is_host = qs.get('role') == 'host'
            accept = base64.b64encode(hashlib.sha1((key + WS_GUID).encode('ascii')).digest()).decode('ascii')
            writer.write(
                f'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {accept}\r\n\r\n'.encode('ascii')
            )
            await writer.drain()
            conn = ClientConn(writer)
            bucket = self.livesync_hosts if is_host else self.livesync_viewers
            bucket.setdefault(tok, []).append(conn)
            try:
                if is_host:
                    for v in list(self.livesync_viewers.get(tok, [])):
                        v.send_json({'type': 'ls_host_online'})
                        await v.writer.drain()
                else:
                    conn.send_json({'type': 'ls_connected', 'hostOnline': bool(self.livesync_hosts.get(tok))})
                    if tok in self.livesync_snapshots:
                        conn.writer.write(ws_frame(self.livesync_snapshots[tok].encode('utf-8'), 1))
                    await writer.drain()
                while True:
                    msg = await ws_read_message(reader)
                    if msg is None:
                        break
                    opcode, payload = msg
                    if opcode == 0x8:
                        break
                    if opcode == 0x9:
                        writer.write(ws_frame(payload, 0xA))
                        await writer.drain()
                        continue
                    if opcode != 0x1:
                        continue
                    txt = payload.decode('utf-8', errors='replace')
                    if is_host:
                        if '"type":"snapshot"' in txt or '"type": "snapshot"' in txt:
                            self.livesync_snapshots[tok] = txt
                        for v in list(self.livesync_viewers.get(tok, [])):
                            v.writer.write(ws_frame(txt.encode('utf-8'), 1))
                            await v.writer.drain()
                    else:
                        for h in list(self.livesync_hosts.get(tok, [])):
                            h.writer.write(ws_frame(txt.encode('utf-8'), 1))
                            await h.writer.drain()
            finally:
                if conn in bucket.get(tok, []):
                    bucket[tok].remove(conn)
                if is_host and not self.livesync_hosts.get(tok):
                    for v in list(self.livesync_viewers.get(tok, [])):
                        v.send_json({'type': 'ls_host_offline'})
                try:
                    writer.close()
                except Exception:
                    pass
            return

        if path.startswith('/dwc/') and method == 'GET':
            key = headers.get('sec-websocket-key')
            if not key:
                http_json('426 Upgrade Required', {'error': 'websocket_required'})
                await writer.drain()
                writer.close()
                return
            bkt = path[len('/dwc/'):].strip('/')[:32] or 'default'
            accept = base64.b64encode(hashlib.sha1((key + WS_GUID).encode('ascii')).digest()).decode('ascii')
            writer.write(
                f'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {accept}\r\n\r\n'.encode('ascii')
            )
            await writer.drain()
            conn = ClientConn(writer)
            self.dwc_rooms.setdefault(bkt, []).append(conn)
            try:
                while True:
                    msg = await ws_read_message(reader)
                    if msg is None:
                        break
                    opcode, payload = msg
                    if opcode == 0x8:
                        break
                    if opcode == 0x9:
                        writer.write(ws_frame(payload, 0xA))
                        await writer.drain()
                        continue
                    if opcode != 0x1:
                        continue
                    obj = json.loads(payload.decode('utf-8'))
                    t = obj.get('t')
                    if t == 'dwc_join':
                        used = {c.peer['aid'] for c in self.dwc_rooms.get(bkt, []) if c.peer}
                        aid = next(i for i in range(8) if i not in used)
                        conn.peer = {'aid': aid, 'pid': int(obj.get('pid', 0)), 'name': str(obj.get('name', 'Player'))[:16]}
                        for other in list(self.dwc_rooms.get(bkt, [])):
                            if other is not conn and other.peer:
                                self_srv = aid < other.peer['aid']
                                conn.send_json({'t': 'dwc_matched', 'selfAid': aid, 'peerAid': other.peer['aid'], 'isServer': self_srv, 'peerPid': other.peer['pid'], 'peerName': other.peer['name']})
                                other.send_json({'t': 'dwc_matched', 'selfAid': other.peer['aid'], 'peerAid': aid, 'isServer': not self_srv, 'peerPid': conn.peer['pid'], 'peerName': conn.peer['name']})
                                await other.writer.drain()
                        await writer.drain()
                    elif t == 'dwc_pkt' and conn.peer:
                        to_aid = int(obj.get('toAid', 255))
                        fwd = {'t': 'dwc_pkt', 'fromAid': conn.peer['aid'], 'reliable': bool(obj.get('reliable', True)), 'dataB64': str(obj.get('dataB64', ''))}
                        for other in list(self.dwc_rooms.get(bkt, [])):
                            if other is not conn and other.peer and (to_aid == 255 or other.peer['aid'] == to_aid):
                                other.send_json(fwd)
                                await other.writer.drain()
            finally:
                if conn in self.dwc_rooms.get(bkt, []):
                    self.dwc_rooms[bkt].remove(conn)
                if conn.peer:
                    for other in list(self.dwc_rooms.get(bkt, [])):
                        if other.peer:
                            other.send_json({'t': 'dwc_peer_left', 'aid': conn.peer['aid']})
                try:
                    writer.close()
                except Exception:
                    pass
            return

        http_json('404 Not Found', {'error': 'not_found'})
        await writer.drain()
        writer.close()


async def run_server(host: str, port: int) -> None:
    relay = RelayServer()
    srv = await asyncio.start_server(relay.handle_client, host, port)
    print(f'pokebw-linkroom-relay dev listening on http://{host}:{port}', flush=True)
    async with srv:
        await srv.serve_forever()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--port', type=int, default=8787)
    args = ap.parse_args()
    asyncio.run(run_server(args.host, args.port))


if __name__ == '__main__':
    main()
