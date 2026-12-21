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
LINKROOM_PATCH = ROOT / 'patches/pokebw2/0014-livesync-and-linkroom.patch'
DEV_RELAY = ROOT / 'relay/dev_relay.py'


def _extract_new_file_from_patch(patch_path: Path, rel_path: str) -> str:
    text = patch_path.read_text(encoding='utf-8')
    marker = f'diff --git a/{rel_path} b/{rel_path}\n'
    idx = text.index(marker)
    end = text.find('\ndiff --git ', idx + len(marker))
    block = text[idx:] if end == -1 else text[idx:end]
    hunk_idx = block.index('\n@@ ')
    lines = block[hunk_idx + 1:].splitlines()
    out: list[str] = []
    for line in lines[1:]:
        if line.startswith('+'):
            out.append(line[1:])
        elif line.startswith('\\'):
            continue
    return '\n'.join(out) + '\n'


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
    st.followerHasPose = 1;
    st.followerX = 983040;
    st.followerY = 65536;
    st.followerZ = 2097152;
    st.followerDir = 2;
    st.followerMoving = 1;
    st.followerJumpY = 12288;
    st.tsMs = 12345;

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
        "\"x\":65536,\"y\":0,\"z\":131072,\"dir\":1,\"drawStatus\":0,\"ts\":4200,"
        "\"follower\":{\"species\":495,\"form\":0,\"shiny\":true,"
        "\"x\":65536,\"y\":4096,\"z\":65536,\"dir\":1,\"moving\":true,\"jumpY\":8192}}]}";
    assert(NitroLinkRoom_ParseServerMessage(welcome, strlen(welcome), peers, &myId, roomCode, err, on_direct, NULL) == 1);
    assert(myId == 2 && strcmp(roomCode, "K7M4") == 0);
    assert(peers[0].active == 1 && peers[0].id == 1 && strcmp(peers[0].name, "Rosa") == 0);
    assert(peers[0].zoneId == 495 && peers[0].tsMs == 4200 && peers[0].hasFollower == 1 && peers[0].followerSpecies == 495 && peers[0].followerShiny == 1);
    assert(peers[0].followerHasPose == 1 && peers[0].followerX == 65536 && peers[0].followerY == 4096 && peers[0].followerZ == 65536);
    assert(peers[0].followerDir == 1 && peers[0].followerMoving == 1 && peers[0].followerJumpY == 8192);

    const char *legacyPosMsg =
        "{\"t\":\"peer_pos\",\"id\":1,\"zoneId\":495,\"x\":98304,\"y\":4096,\"z\":131072,"
        "\"dir\":3,\"drawStatus\":1,\"modelId\":2,\"follower\":{\"species\":495,\"form\":0,\"shiny\":false}}";
    assert(NitroLinkRoom_ParseServerMessage(legacyPosMsg, strlen(legacyPosMsg), peers, &myId, roomCode, err, on_direct, NULL) == 2);
    assert(peers[0].hasFollower == 1 && peers[0].followerHasPose == 0);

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
            self.assertEqual(
                j['follower'],
                {
                    'species': 25,
                    'form': 0,
                    'shiny': True,
                    'x': 983040,
                    'y': 65536,
                    'z': 2097152,
                    'dir': 2,
                    'moving': True,
                    'jumpY': 12288,
                },
            )
            self.assertEqual(j['ts'], 12345)
            p = json.loads(parsed['POS'])
            self.assertEqual(p['t'], 'pos')
            self.assertEqual(p['zoneId'], 495)
            self.assertEqual(p['ts'], 12345)
            d = json.loads(parsed['DIRECT'])
            self.assertEqual(d, {'t': 'direct', 'to': 3, 'kind': 'trade_offer', 'payload': {'slot': 2}})

    def test_remote_follower_tile_queue_and_pushback(self):
        src = _extract_new_file_from_patch(LINKROOM_PATCH, 'src/system/linkroom_game.c')
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / 'types.h').write_text('#include <stdint.h>\n', encoding='utf-8')
            (tmp / 'linkroom_game.c').write_text(src, encoding='utf-8')
            harness = tmp / 'follower_harness.c'
            harness.write_text(r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "linkroom_game.c"

static int32_t tile_center(int tile) {
    return (tile << 16) + LR_FOL_HALF_TILE_FX;
}

int main(void) {
    LrFollowerState f;
    memset(&f, 0, sizeof(f));

    /* 1. Initial spawn 1 tile behind player facing RIGHT (dir=3) */
    int32_t px = tile_center(10), pz = tile_center(5);
    lr_fol_update(&f, px, 0, pz, 3u, 0u, 0, 0u);
    assert(f.initialized == 1u);
    assert(f.folGridX == 9 && f.folGridZ == 5);
    assert(f.baseX == tile_center(9) && f.baseZ == tile_center(5));
    assert(f.dir == 3u && f.drawStatus == 0u);

    /* 2. Straight walk EAST 3 tiles (8 frames/tile = 0x2000/frame) */
    int32_t prevFolX = f.baseX;
    for (int step = 0; step < 24; step++) {
        px += 0x2000;
        lr_fol_update(&f, px, 0, pz, 3u, 1u, 1, 0u);
        assert(f.baseZ == tile_center(5));
        assert(f.baseX >= prevFolX);
        assert(px - f.baseX >= 0xC000 && px - f.baseX <= 0x14000);
        assert(f.dir == 3u);
        assert(f.drawStatus == 1u);
        prevFolX = f.baseX;
    }
    /* Settle idle at (13, 5) -> follower arrives cleanly at (12, 5) facing RIGHT */
    for (int i = 0; i < 12; i++) {
        lr_fol_update(&f, px, 0, pz, 3u, 0u, 0, 0u);
    }
    assert(f.folGridX == 12 && f.folGridZ == 5);
    assert(f.baseX == tile_center(12) && f.baseZ == tile_center(5));
    assert(f.dir == 3u && f.drawStatus == 0u);

    /* 3. 90-degree corner turn: EAST (13,5)->(14,5), then SOUTH (14,5)->(14,7) */
    int sawEastCorner = 0, sawSouthAfterCorner = 0;
    for (int step = 0; step < 8; step++) {
        px += 0x2000;
        lr_fol_update(&f, px, 0, pz, 3u, 1u, 1, 0u);
        assert(f.baseZ == tile_center(5));
    }
    for (int step = 0; step < 16; step++) {
        pz += 0x2000;
        lr_fol_update(&f, px, 0, pz, 1u, 1u, 1, 0u);
        /* Never cut diagonally across the corner! */
        assert(f.baseZ == tile_center(5) || f.baseX == tile_center(14));
        if (f.baseZ == tile_center(5) && f.baseX < tile_center(14)) {
            assert(f.dir == 3u);
            sawEastCorner = 1;
        } else if (f.baseX == tile_center(14) && f.baseZ > tile_center(5)) {
            assert(f.dir == 1u);
            sawSouthAfterCorner = 1;
        }
    }
    for (int i = 0; i < 12; i++) {
        lr_fol_update(&f, px, 0, pz, 1u, 0u, 0, 0u);
    }
    assert(sawEastCorner && sawSouthAfterCorner);
    assert(f.folGridX == 14 && f.folGridZ == 6);
    assert(f.baseX == tile_center(14) && f.baseZ == tile_center(6));
    assert(f.dir == 1u && f.drawStatus == 0u);

    /* 4. 180-degree reversal: player at (14,7), follower at (14,6) -> player walks NORTH to (14,5) */
    int sawSwapSouth = 0, sawFollowNorth = 0;
    for (int step = 0; step < 8; step++) {
        pz -= 0x2000;
        lr_fol_update(&f, px, 0, pz, 0u, 1u, 1, 0u);
        assert(f.baseX == tile_center(14));
        /* On first reversed tile, follower steps SOUTH into vacated (14,7) facing DOWN, then faces UP once arrived */
        if (f.stepping && f.baseZ > tile_center(6)) {
            assert(f.dir == 1u);
            sawSwapSouth = 1;
        } else if (!f.stepping && f.baseZ == tile_center(7)) {
            assert(f.dir == 0u);
        }
    }
    for (int step = 0; step < 8; step++) {
        pz -= 0x2000;
        lr_fol_update(&f, px, 0, pz, 0u, 1u, 1, 0u);
        assert(f.baseX == tile_center(14));
        if (f.dir == 0u) {
            sawFollowNorth = 1;
        }
    }
    for (int i = 0; i < 12; i++) {
        lr_fol_update(&f, px, 0, pz, 0u, 0u, 0, 0u);
    }
    assert(sawSwapSouth && sawFollowNorth);
    assert(f.folGridX == 14 && f.folGridZ == 6);
    assert(f.baseX == tile_center(14) && f.baseZ == tile_center(6));
    assert(f.dir == 0u && f.drawStatus == 0u);

    /* 5. Large-sprite pushback matches bb2_follower.c formula */
    lr_fol_update(&f, px, 0, pz, 0u, 0u, 0, 6u);
    assert(f.renderX == f.baseX);
    assert(f.renderZ == f.baseZ + ((LR_FOL_TILE_FX >> 4) * 6));

    /* 6. Teleport reset snaps cleanly 1 tile behind new position */
    px = tile_center(25);
    pz = tile_center(20);
    lr_fol_update(&f, px, 0, pz, 2u, 0u, 0, 0u);
    assert(f.folGridX == 26 && f.folGridZ == 20);
    assert(f.baseX == tile_center(26) && f.baseZ == tile_center(20));
    assert(f.dir == 2u && f.stepping == 0u && f.qCount == 0u);

    /* 7. Timestamped snapshot ring buffer eliminates +/-25ms Wi-Fi arrival jitter */
    {
        LrSnapBuf sb;
        LrFollowerState fb;
        memset(&sb, 0, sizeof(sb));
        memset(&fb, 0, sizeof(fb));
        /* Remote peer runs east at exact 0x4000 (1/4 tile) per 30 Hz tick (33.333ms).
         * Packets are sent every 2 ticks (66.667ms) but delivered with heavy irregular
         * arrival jitter: delays of {0, 1, 0, 2, 0, 1, 2, 0} ticks! */
        const int jitterTicks[12] = { 0, 1, 0, 2, 0, 1, 2, 0, 1, 0, 1, 0 };
        int32_t prevPx = 0, prevFx = 0, prevFbX = 0;
        int steadyFrames = 0;

        for (int tick = 0; tick < 36; tick++) {
            /* Deliver any packets whose (sendTick + jitter) == tick */
            for (int pkt = 0; pkt < 12; pkt++) {
                int sendTick = pkt * 2;
                if (sendTick + jitterTicks[pkt] == tick) {
                    LrSnapshot s;
                    memset(&s, 0, sizeof(s));
                    s.tsMs = 1000u + (uint32_t)((sendTick * 100) / 3);
                    s.px = tile_center(10) + sendTick * 0x4000;
                    s.pz = tile_center(5);
                    s.pdir = 3u;
                    s.pdraw = 1u;
                    s.hasFolPose = 1u;
                    s.fx = s.px - LR_FOL_TILE_FX;
                    s.fz = s.pz;
                    s.fdir = 3u;
                    s.fmoving = 1u;
                    lr_snap_push(&sb, &s);
                }
            }
            LrSampledPose pose;
            lr_snap_step_and_sample(&sb, &pose);
            lr_fol_update(&fb, pose.px, pose.py, pose.pz, pose.pdir, pose.pdraw, pose.pMoving, 6u);
            if (tick >= 6 && tick <= 22) {
                int32_t dpx = pose.px - prevPx;
                int32_t dfx = pose.fx - prevFx;
                int32_t dfbx = fb.renderX - prevFbX;
                /* Exact constant 0x4000/tick velocity within < 1/128 tile despite +/-67ms arrival jitter! */
                assert(lr_iabs32(dpx - 0x4000) <= 0x200);
                assert(lr_iabs32(dfx - 0x4000) <= 0x200);
                assert(lr_iabs32(dfbx - 0x4000) <= 0x400);
                assert(pose.pMoving == 1 && pose.fmoving == 1u);
                /* Protagonists (Hilbert/Hilda/Nate/Rosa) moving at >= 0x3000/tick auto-select DRAW_STATUS_ANIM_10 (running!) */
                assert(lr_select_trainer_anim(240u, &pose) == 10u);
                assert(lr_select_trainer_anim(4u, &pose) == 10u);
                assert(lr_select_trainer_anim(231u, &pose) == 10u);
                assert(lr_select_trainer_anim(1u, &pose) == 10u);
                steadyFrames++;
            }
            prevPx = pose.px;
            prevFx = pose.fx;
            prevFbX = fb.renderX;
        }
        assert(steadyFrames == 17);
    }

    /* Turn just past a tile center, then resume a full-speed run. */
    lr_fol_reset(&f, px, 0, tile_center(20), 1u, 6u);
    lr_fol_update(&f, px, 0, tile_center(20) + 0x400, 1u, 10u, 1, 6u);
    for (int i = 1; i <= 16; ++i) {
        pz = tile_center(20) + 0x400 - i * 0x4000;
        lr_fol_update(&f, px, 0, pz, 0u, 10u, 1, 6u);
        assert(lr_iabs32(f.baseZ - pz) <= LR_FOL_TILE_FX);
        if (i >= 5) assert(f.renderZ - pz == LR_FOL_TILE_FX + 6 * 0x1000);
    }

    printf("FOLLOWER_OK\n");
    return 0;
}
''')
            binary = tmp / 'follower_harness'
            subprocess.run(
                ['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                 '-DLR_FOLLOWER_HOST_TEST', f'-I{tmp}', str(harness), '-o', str(binary)],
                check=True,
            )
            out = subprocess.run([str(binary)], capture_output=True, text=True, check=True).stdout.strip()
            self.assertEqual(out, 'FOLLOWER_OK')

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
        finally:
            proc.terminate()
            proc.wait(timeout=3.0)
            if proc.stdout:
                proc.stdout.close()
            if proc.stderr:
                proc.stderr.close()


if __name__ == '__main__':
    unittest.main()
