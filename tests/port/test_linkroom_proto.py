"""Host unit tests for LinkRoom protocol (C codec + local dev relay round-trip)."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
from pathlib import Path
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
INC = ROOT / '3ds_port/nitro/include'
PROTO_C = ROOT / '3ds_port/nitro/src/platform/linkroom_proto.c'
DEV_RELAY = ROOT / 'relay/dev_relay.py'


def _ws_connect(host: str, port: int, path: str) -> tuple[socket.socket, bytes]:
    sock = socket.create_connection((host, port), timeout=5.0)
    key = base64.b64encode(b'0123456789abcdef').decode('ascii')
    req = (
        f'GET {path} HTTP/1.1\r\n'
        f'Host: {host}:{port}\r\n'
        f'Upgrade: websocket\r\n'
        f'Connection: Upgrade\r\n'
        f'Sec-WebSocket-Key: {key}\r\n'
        f'Sec-WebSocket-Version: 13\r\n\r\n'
    ).encode('ascii')
    sock.sendall(req)
    resp = b''
    while b'\r\n\r\n' not in resp:
        chunk = sock.recv(4096)
        if not chunk:
            raise RuntimeError('EOF during WS handshake')
        resp += chunk
    hdr, extra = resp.split(b'\r\n\r\n', 1)
    assert b'101 Switching Protocols' in hdr
    expected = base64.b64encode(
        hashlib.sha1((key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode('ascii')).digest()
    ).decode('ascii')
    assert expected.encode('ascii') in hdr
    return sock, extra


def _ws_send(sock: socket.socket, obj: dict) -> None:
    payload = json.dumps(obj).encode('utf-8')
    mask = b'\x11\x22\x33\x44'
    n = len(payload)
    hdr = bytearray([0x81])
    if n < 126:
        hdr.append(0x80 | n)
    else:
        hdr.append(0x80 | 126)
        hdr.extend(struct.pack('!H', n))
    hdr.extend(mask)
    sock.sendall(bytes(hdr) + bytes(b ^ mask[i & 3] for i, b in enumerate(payload)))


def _ws_recv(sock: socket.socket, buf: bytearray) -> dict:
    def read_n(n: int) -> bytes:
        while len(buf) < n:
            c = sock.recv(4096)
            if not c:
                raise EOFError('closed')
            buf.extend(c)
        out = bytes(buf[:n])
        del buf[:n]
        return out

    b0, b1 = read_n(2)
    assert (b0 & 0x0F) == 1
    ln = b1 & 0x7F
    if ln == 126:
        ln = struct.unpack('!H', read_n(2))[0]
    data = read_n(ln)
    return json.loads(data.decode('utf-8'))


class LinkRoomProtoTests(unittest.TestCase):
    def test_c_protocol_codec_and_parser(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            harness = tmp / 'harness.c'
            harness.write_text(r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <nitro_port_linkroom.h>

static uint8_t gDirectFrom = 0;
static char gDirectKind[32];
static char gDirectPayload[128];

static void on_direct(void *ctx, uint8_t fromPeer, const char *kind, const char *payloadJson)
{
    (void)ctx;
    gDirectFrom = fromPeer;
    strncpy(gDirectKind, kind, sizeof(gDirectKind) - 1);
    strncpy(gDirectPayload, payloadJson, sizeof(gDirectPayload) - 1);
}

int main(void)
{
    /* 1. URL parsing */
    NitroLinkRoomUrl u;
    assert(NitroLinkRoom_ParseUrl("wss://pokebw-relay.example.workers.dev/", &u) == 0);
    assert(u.isTls == 1 && u.port == 443 && strcmp(u.host, "pokebw-relay.example.workers.dev") == 0 && u.basePath[0] == '\0');
    assert(NitroLinkRoom_ParseUrl("ws://127.0.0.1:8787/v1/", &u) == 0);
    assert(u.isTls == 0 && u.port == 8787 && strcmp(u.host, "127.0.0.1") == 0 && strcmp(u.basePath, "/v1") == 0);
    assert(NitroLinkRoom_ParseUrl("ftp://bad", &u) != 0);

    /* 2. Room code sanitization & POST /api/rooms response parse */
    char code[NITRO_LINKROOM_CODE_MAX];
    assert(NitroLinkRoom_SanitizeCode(" k7m4 \n", code) == 0 && strcmp(code, "K7M4") == 0);
    assert(NitroLinkRoom_SanitizeCode("ab", code) != 0);
    assert(NitroLinkRoom_ParseRoomCreateJson("{\"code\":\"ab9x\",\"wsPath\":\"/room/AB9X\"}", 38, code) == 0);
    assert(strcmp(code, "AB9X") == 0);

    /* 3. Join/Pos/Direct JSON formatting */
    NitroLinkRoomLocalState st;
    memset(&st, 0, sizeof(st));
    strcpy(st.game, "boundless-b2");
    strcpy(st.name, "Nate \"Pro\"");
    st.gender = 0;
    st.modelId = 0x0001;
    st.zoneId = 495;
    st.x = 1048576;
    st.y = 0;
    st.z = 2097152;
    st.dir = 2;
    st.drawStatus = 1;
    st.hasFollower = 1;
    st.followerSpecies = 25;
    st.followerForm = 0;
    st.followerShiny = 1;

    char buf[512];
    size_t n = NitroLinkRoom_FormatJoinJson(buf, sizeof(buf), &st);
    assert(n > 20);
    printf("JOIN:%s\n", buf);

    n = NitroLinkRoom_FormatPosJson(buf, sizeof(buf), &st);
    assert(n > 20);
    printf("POS:%s\n", buf);

    n = NitroLinkRoom_FormatDirectJson(buf, sizeof(buf), 3, "trade_offer", "{\"slot\":2}");
    assert(n > 10);
    printf("DIRECT:%s\n", buf);

    /* 4. Masked client frame */
    uint8_t frame[64];
    const uint8_t mask[4] = { 0xAA, 0x55, 0x12, 0x34 };
    size_t flen = NitroLinkRoom_BuildClientFrame(frame, sizeof(frame), 1, (const uint8_t *)"Hi", 2, mask);
    assert(flen == 8 && frame[0] == 0x81 && frame[1] == 0x82);
    assert((frame[6] ^ mask[0]) == 'H' && (frame[7] ^ mask[1]) == 'i');

    /* 5. Server message parser */
    NitroLinkRoomPeer peers[NITRO_LINKROOM_MAX_PEERS];
    uint8_t myId = 0;
    char roomCode[NITRO_LINKROOM_CODE_MAX] = {0};
    char err[48] = {0};

    const char *welcome =
        "{\"t\":\"welcome\",\"protocol\":1,\"peerId\":2,\"code\":\"K7M4\",\"game\":\"boundless-b2\","
        "\"peers\":[{\"id\":1,\"name\":\"Rosa\",\"gender\":1,\"modelId\":2,\"zoneId\":495,"
        "\"x\":65536,\"y\":0,\"z\":131072,\"dir\":1,\"drawStatus\":0,"
        "\"follower\":{\"species\":495,\"form\":0,\"shiny\":true}}]}";
    assert(NitroLinkRoom_ParseServerMessage(welcome, strlen(welcome), peers, &myId, roomCode, err, on_direct, NULL) == 1);
    assert(myId == 2 && strcmp(roomCode, "K7M4") == 0);
    assert(peers[0].active == 1 && peers[0].id == 1 && strcmp(peers[0].name, "Rosa") == 0);
    assert(peers[0].zoneId == 495 && peers[0].hasFollower == 1 && peers[0].followerSpecies == 495 && peers[0].followerShiny == 1);

    const char *posMsg =
        "{\"t\":\"peer_pos\",\"id\":1,\"zoneId\":495,\"x\":98304,\"y\":4096,\"z\":131072,"
        "\"dir\":3,\"drawStatus\":1,\"modelId\":2,\"follower\":null}";
    assert(NitroLinkRoom_ParseServerMessage(posMsg, strlen(posMsg), peers, &myId, roomCode, err, on_direct, NULL) == 2);
    assert(peers[0].x == 98304 && peers[0].y == 4096 && peers[0].dir == 3 && peers[0].hasFollower == 0);

    const char *dirMsg = "{\"t\":\"direct\",\"from\":1,\"kind\":\"trade_invite\",\"payload\":{\"ok\":true}}";
    assert(NitroLinkRoom_ParseServerMessage(dirMsg, strlen(dirMsg), peers, &myId, roomCode, err, on_direct, NULL) == 3);
    assert(gDirectFrom == 1 && strcmp(gDirectKind, "trade_invite") == 0 && strcmp(gDirectPayload, "{\"ok\":true}") == 0);

    const char *leaveMsg = "{\"t\":\"peer_leave\",\"id\":1}";
    assert(NitroLinkRoom_ParseServerMessage(leaveMsg, strlen(leaveMsg), peers, &myId, roomCode, err, on_direct, NULL) == 2);
    assert(peers[0].active == 0);

    const char *errMsg = "{\"t\":\"error\",\"code\":\"game_mismatch\",\"message\":\"Game mismatch\"}";
    assert(NitroLinkRoom_ParseServerMessage(errMsg, strlen(errMsg), peers, &myId, roomCode, err, on_direct, NULL) == -1);
    assert(strcmp(err, "Game mismatch") == 0);

    return 0;
}
''')
            binary = tmp / 'harness'
            subprocess.run(
                ['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                 f'-I{INC}', str(PROTO_C), str(harness), '-o', str(binary)],
                check=True,
            )
            out = subprocess.run([str(binary)], capture_output=True, text=True, check=True).stdout.splitlines()
            parsed = dict(line.split(':', 1) for line in out)
            j = json.loads(parsed['JOIN'])
            self.assertEqual(j['t'], 'join')
            self.assertEqual(j['name'], 'Nate "Pro"')
            self.assertEqual(j['follower'], {'species': 25, 'form': 0, 'shiny': True})
            p = json.loads(parsed['POS'])
            self.assertEqual(p['t'], 'pos')
            self.assertEqual(p['zoneId'], 495)
            d = json.loads(parsed['DIRECT'])
            self.assertEqual(d, {'t': 'direct', 'to': 3, 'kind': 'trade_offer', 'payload': {'slot': 2}})

    def test_dev_relay_two_peers_roundtrip(self):
        # Pick an ephemeral free port
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]

        proc = subprocess.Popen(
            [sys.executable, str(DEV_RELAY), '--host', '127.0.0.1', '--port', str(port)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            # Wait for /health
            deadline = time.monotonic() + 5.0
            while time.monotonic() < deadline:
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=1.0) as r:
                        health = json.loads(r.read().decode('utf-8'))
                        self.assertTrue(health['ok'])
                        break
                except Exception:
                    time.sleep(0.05)

            req = urllib.request.Request(f'http://127.0.0.1:{port}/api/rooms', method='POST')
            with urllib.request.urlopen(req, timeout=2.0) as r:
                created = json.loads(r.read().decode('utf-8'))
            code = created['code']
            self.assertEqual(len(code), 4)

            s1, e1 = _ws_connect('127.0.0.1', port, f'/room/{code}')
            s2, e2 = _ws_connect('127.0.0.1', port, f'/room/{code}')
            b1, b2 = bytearray(e1), bytearray(e2)
            try:
                _ws_send(s1, {'t': 'join', 'game': 'boundless-b2', 'name': 'Nyan', 'zoneId': 14, 'x': 100, 'y': 0, 'z': 200})
                w1 = _ws_recv(s1, b1)
                self.assertEqual(w1['t'], 'welcome')
                self.assertEqual(w1['peerId'], 1)
                self.assertEqual(w1['peers'], [])

                _ws_send(s2, {'t': 'join', 'game': 'boundless-b2', 'name': 'Hugh', 'zoneId': 14, 'x': 300, 'y': 0, 'z': 400,
                              'follower': {'species': 25, 'form': 0, 'shiny': True}})
                w2 = _ws_recv(s2, b2)
                self.assertEqual(w2['t'], 'welcome')
                self.assertEqual(w2['peerId'], 2)
                self.assertEqual(len(w2['peers']), 1)
                self.assertEqual(w2['peers'][0]['name'], 'Nyan')

                pj = _ws_recv(s1, b1)
                self.assertEqual(pj['t'], 'peer_join')
                self.assertEqual(pj['peer']['name'], 'Hugh')
                self.assertEqual(pj['peer']['follower']['species'], 25)

                _ws_send(s2, {'t': 'pos', 'zoneId': 14, 'x': 360, 'y': 0, 'z': 400, 'dir': 3, 'drawStatus': 1, 'modelId': 2})
                pp = _ws_recv(s1, b1)
                self.assertEqual(pp['t'], 'peer_pos')
                self.assertEqual(pp['x'], 360)

                _ws_send(s1, {'t': 'direct', 'to': 2, 'kind': 'trade_invite', 'payload': {'slot': 0}})
                dm = _ws_recv(s2, b2)
                self.assertEqual(dm, {'t': 'direct', 'from': 1, 'kind': 'trade_invite', 'payload': {'slot': 0}})

                # Infrared (lib/irc) frame tunnel broadcast inside LinkRoom
                _ws_send(s1, {'t': 'irc_frame', 'dataB64': 'qqqq'})
                ir = _ws_recv(s2, b2)
                self.assertEqual(ir, {'t': 'irc_frame', 'from': 1, 'dataB64': 'qqqq'})

                s2.close()
                pl = _ws_recv(s1, b1)
                self.assertEqual(pl, {'t': 'peer_leave', 'id': 2})
            finally:
                s1.close()
                s2.close()

            # DWC Real-Time Matchmaking (/dwc/<bucket>)
            d1, de1 = _ws_connect('127.0.0.1', port, '/dwc/gtsneg-b2')
            d2, de2 = _ws_connect('127.0.0.1', port, '/dwc/gtsneg-b2')
            db1, db2 = bytearray(de1), bytearray(de2)
            try:
                _ws_send(d1, {'t': 'dwc_join', 'game': 'boundless-b2', 'mode': 'any', 'name': 'Nate', 'pid': 1001})
                _ws_send(d2, {'t': 'dwc_join', 'game': 'boundless-b2', 'mode': 'any', 'name': 'Rosa', 'pid': 1002})
                m1 = _ws_recv(d1, db1)
                m2 = _ws_recv(d2, db2)
                self.assertEqual(m1['t'], 'dwc_matched')
                self.assertEqual(m2['t'], 'dwc_matched')
                self.assertEqual(m1['selfAid'], 0)
                self.assertEqual(m2['selfAid'], 1)
                _ws_send(d1, {'t': 'dwc_pkt', 'toAid': 1, 'reliable': True, 'dataB64': 'AQIDBA=='})
                pkt = _ws_recv(d2, db2)
                self.assertEqual(pkt['t'], 'dwc_pkt')
                self.assertEqual(pkt['fromAid'], 0)
                self.assertEqual(pkt['dataB64'], 'AQIDBA==')
            finally:
                d1.close()
                d2.close()

            # Cloud LiveSync Mirror (/livesync/<token>) host -> late-joining viewer + live event
            h1, he1 = _ws_connect('127.0.0.1', port, '/livesync/pokebw-test99?role=host')
            hb1 = bytearray(he1)
            v1 = None
            try:
                _ws_send(h1, {'type': 'snapshot', 'seq': 1, 'inGame': True, 'zoneId': 495})
                time.sleep(0.05)
                v1, ve1 = _ws_connect('127.0.0.1', port, '/livesync/pokebw-test99?role=viewer')
                vb1 = bytearray(ve1)
                conn_msg = _ws_recv(v1, vb1)
                self.assertEqual(conn_msg['type'], 'ls_connected')
                self.assertTrue(conn_msg['hostOnline'])
                snap = _ws_recv(v1, vb1)
                self.assertEqual(snap['type'], 'snapshot')
                self.assertEqual(snap['zoneId'], 495)
                _ws_send(h1, {'type': 'zone_changed', 'seq': 2, 'zoneId': 500})
                ev = _ws_recv(v1, vb1)
                self.assertEqual(ev['type'], 'zone_changed')
                self.assertEqual(ev['zoneId'], 500)
                # Viewer -> host request forwarding
                _ws_send(v1, {'type': 'request_snapshot'})
                req_msg = _ws_recv(h1, hb1)
                self.assertEqual(req_msg['type'], 'request_snapshot')
            finally:
                h1.close()
                if v1:
                    v1.close()
        finally:
            proc.terminate()
            proc.wait(timeout=3.0)
            if proc.stdout:
                proc.stdout.close()
            if proc.stderr:
                proc.stderr.close()


if __name__ == '__main__':
    unittest.main()
