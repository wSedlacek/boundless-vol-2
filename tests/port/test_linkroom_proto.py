"""Host unit tests for LinkRoom & DWC v2 pure-binary protocol (C codec + dev relay round-trip)."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import socket
import struct
import subprocess
import sys
import tempfile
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


def _ws_send_bin(sock: socket.socket, payload: bytes) -> None:
    mask = b'\x11\x22\x33\x44'
    n = len(payload)
    hdr = bytearray([0x82])
    if n < 126:
        hdr.append(0x80 | n)
    else:
        hdr.append(0x80 | 126)
        hdr.extend(struct.pack('!H', n))
    hdr.extend(mask)
    sock.sendall(bytes(hdr) + bytes(b ^ mask[i & 3] for i, b in enumerate(payload)))


def _ws_recv_bin(sock: socket.socket, buf: bytearray) -> bytes:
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
    op = b0 & 0x0F
    assert op == 2, f'expected binary frame (2), got opcode {op}'
    ln = b1 & 0x7F
    if ln == 126:
        ln = struct.unpack('!H', read_n(2))[0]
    return read_n(ln)


def _fx24(v: int) -> bytes:
    q = (v >> 8) & 0xFFFFFF
    return bytes([q & 0xFF, (q >> 8) & 0xFF, (q >> 16) & 0xFF])


def _make_join(
    game: str = 'boundless-b2',
    name: str = 'Player',
    zone_id: int = 14,
    x: int = 65536,
    y: int = 0,
    z: int = 131072,
    model_id: int = 1,
    follower_sp: int = 0,
) -> bytes:
    gb = game.encode('utf-8')
    nb = name.encode('utf-8')
    flags = 0x03 if follower_sp else 0x00
    out = bytearray(struct.pack('<BBBBHHHBBH', 0xB2, 0x10, 2, 0, model_id, zone_id, 0, 1, flags, 1000))
    out.extend(_fx24(x))
    out.extend(_fx24(y))
    out.extend(_fx24(z))
    out.append(len(gb))
    out.extend(gb)
    out.append(len(nb))
    out.extend(nb)
    if follower_sp:
        out.extend(struct.pack('<HB', follower_sp, 0))
    return bytes(out)


def _make_meta(zone_id: int, model_id: int = 1, follower_sp: int = 0, shiny: bool = False) -> bytes:
    flags = (0x01 | (0x02 if shiny else 0)) if follower_sp else 0
    return struct.pack('<BBBHHHB', 0xB2, 0x18, flags, zone_id, model_id, follower_sp, 0)


def _make_pos_delta(
    x: int,
    z: int,
    pdir: int = 3,
    draw_status: int = 10,
    ts16: int = 1200,
    y: int | None = None,
    reconcile: bool = True,
) -> bytes:
    flags = (0x01 if draw_status else 0) | (0x02 if y is not None else 0) | (0x80 if reconcile else 0)
    dg = (pdir & 3) | ((draw_status & 0x3F) << 2)
    out = bytearray(struct.pack('<BBBBH', 0xB2, 0x01, flags, dg, ts16 & 0xFFFF))
    out.extend(_fx24(x))
    out.extend(_fx24(z))
    if y is not None:
        out.extend(_fx24(y))
    return bytes(out)


class LinkRoomProtoTests(unittest.TestCase):
    def test_c_v2_binary_codec_and_decoder(self):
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

static void on_direct(void *ctx, uint8_t fromPeer, const char *kind, const char *payload)
{
    (void)ctx;
    gDirectFrom = fromPeer;
    strncpy(gDirectKind, kind, sizeof(gDirectKind) - 1);
    strncpy(gDirectPayload, payload, sizeof(gDirectPayload) - 1);
}

int main(void)
{
    /* 1. URL parsing & room code sanitization */
    NitroLinkRoomUrl u;
    assert(NitroLinkRoom_ParseUrl("wss://pokebw-relay.example.workers.dev/", &u) == 0);
    assert(u.isTls == 1 && u.port == 443 && strcmp(u.host, "pokebw-relay.example.workers.dev") == 0 && u.basePath[0] == '\0');
    assert(NitroLinkRoom_ParseUrl("ws://127.0.0.1:8787/v2/", &u) == 0);
    assert(u.isTls == 0 && u.port == 8787 && strcmp(u.host, "127.0.0.1") == 0 && strcmp(u.basePath, "/v2") == 0);
    assert(NitroLinkRoom_ParseUrl("ftp://bad", &u) != 0);

    char code[NITRO_LINKROOM_CODE_MAX];
    assert(NitroLinkRoom_SanitizeCode(" k7m4 \n", code) == 0 && strcmp(code, "K7M4") == 0);
    assert(NitroLinkRoom_SanitizeCode("ab", code) != 0);

    /* 2. Masked binary client WS frame */
    uint8_t wsFrame[64];
    const uint8_t mask[4] = { 0xAA, 0x55, 0x12, 0x34 };
    const uint8_t ping[2] = { NITRO_LR_BIN_MAGIC, NITRO_LR_BIN_PING };
    size_t flen = NitroLinkRoom_BuildClientFrame(wsFrame, sizeof(wsFrame), 2u, ping, sizeof(ping), mask);
    assert(flen == 8 && wsFrame[0] == 0x82 && wsFrame[1] == 0x82);
    assert((wsFrame[6] ^ mask[0]) == NITRO_LR_BIN_MAGIC && (wsFrame[7] ^ mask[1]) == NITRO_LR_BIN_PING);

    /* 3. Join, PeerMeta, and 12-byte PosDelta encoding + decode round-trips */
    NitroLinkRoomLocalState st;
    memset(&st, 0, sizeof(st));
    strcpy(st.game, "boundless-b2");
    strcpy(st.name, "Nate");
    st.gender = 0;
    st.modelId = 231;
    st.zoneId = 495;
    st.x = 1048576;
    st.y = 65536;
    st.z = 2097152;
    st.dir = 2;
    st.drawStatus = 10;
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

    uint8_t buf[256];
    size_t jlen = NitroLinkRoom_EncodeJoinBin(buf, sizeof(buf), &st);
    assert(jlen > 40u && buf[0] == NITRO_LR_BIN_MAGIC && buf[1] == NITRO_LR_BIN_JOIN && buf[2] == 2u);

    /* Flat-ground POS_DELTA: exact 12 bytes! */
    size_t plen12 = NitroLinkRoom_EncodePosDeltaBin(buf, sizeof(buf), &st, 0, 0, 0);
    assert(plen12 == 12u);

    /* Full POS_DELTA with Y + follower relative offset + jumpY: 23 bytes */
    size_t plenFull = NitroLinkRoom_EncodePosDeltaBin(buf, sizeof(buf), &st, 1, 1, 1);
    assert(plenFull == 23u);

    NitroLinkRoomPeer peers[NITRO_LINKROOM_MAX_PEERS];
    memset(peers, 0, sizeof(peers));
    uint8_t myId = 0;
    char roomCode[NITRO_LINKROOM_CODE_MAX] = {0};
    char err[48] = {0};

    /* Decode PEER_META (11 bytes) + PEER_POS_DELTA (24 bytes) */
    uint8_t metaOut[16];
    assert(NitroLinkRoom_EncodeMetaBin(metaOut, sizeof(metaOut), &st) == 10u);
    uint8_t peerMeta[11];
    peerMeta[0] = NITRO_LR_BIN_MAGIC;
    peerMeta[1] = NITRO_LR_BIN_PEER_META;
    peerMeta[2] = 4u;
    memcpy(peerMeta + 3, metaOut + 2, 8u);
    assert(NitroLinkRoom_DecodeServerFrame(peerMeta, sizeof(peerMeta), peers, &myId, roomCode, err, on_direct, NULL) == 2);
    assert(peers[0].active == 1 && peers[0].id == 4 && peers[0].zoneId == 495 && peers[0].modelId == 231);
    assert(peers[0].hasFollower == 1 && peers[0].followerSpecies == 25 && peers[0].followerShiny == 1);

    uint8_t peerPos[32];
    peerPos[0] = NITRO_LR_BIN_MAGIC;
    peerPos[1] = NITRO_LR_BIN_PEER_POS_DELTA;
    peerPos[2] = 4u;
    memcpy(peerPos + 3, buf + 2, plenFull - 2u);
    assert(NitroLinkRoom_DecodeServerFrame(peerPos, plenFull + 1u, peers, &myId, roomCode, err, on_direct, NULL) == 2);
    assert(peers[0].x == 1048576 && peers[0].y == 65536 && peers[0].z == 2097152);
    assert(peers[0].dir == 2 && peers[0].drawStatus == 10 && peers[0].moving == 1 && peers[0].reconcile == 1);
    assert(peers[0].followerHasPose == 1 && peers[0].followerX == 983040 && peers[0].followerY == 65536);
    assert(peers[0].followerZ == 2097152 && peers[0].followerJumpY == 12288 && peers[0].followerDir == 2);
    assert((peers[0].tsMs & 0xFFFFu) == 12345u);

    /* ts16 wraparound test (65500 -> 100 = +136ms monotonic!) */
    st.tsMs = 65500u;
    size_t wrap1 = NitroLinkRoom_EncodePosDeltaBin(buf, sizeof(buf), &st, 0, 0, 0);
    peerPos[2] = 4u;
    memcpy(peerPos + 3, buf + 2, wrap1 - 2u);
    NitroLinkRoom_DecodeServerFrame(peerPos, wrap1 + 1u, peers, &myId, roomCode, err, NULL, NULL);
    uint32_t tBefore = peers[0].tsMs;
    st.tsMs = 100u;
    size_t wrap2 = NitroLinkRoom_EncodePosDeltaBin(buf, sizeof(buf), &st, 0, 0, 0);
    memcpy(peerPos + 3, buf + 2, wrap2 - 2u);
    NitroLinkRoom_DecodeServerFrame(peerPos, wrap2 + 1u, peers, &myId, roomCode, err, NULL, NULL);
    assert(peers[0].tsMs == tBefore + 136u);

    /* Direct binary message */
    size_t dlen = NitroLinkRoom_EncodeDirectBin(buf, sizeof(buf), 1u, "trade_invite", (const uint8_t *)"{\"slot\":2}", 10u);
    assert(dlen == 26u);
    assert(NitroLinkRoom_DecodeServerFrame(buf, dlen, peers, &myId, roomCode, err, on_direct, NULL) == 3);
    assert(gDirectFrom == 1u && strcmp(gDirectKind, "trade_invite") == 0 && strcmp(gDirectPayload, "{\"slot\":2}") == 0);

    /* WM Beacon / Connect / Ack / Disconnect / MP + IRC binary codecs */
    const uint8_t mac[6] = { 0x02, 0xb2, 0x3d, 0x51, 0x01, 0x01 };
    const uint8_t info[4] = { 1, 2, 3, 4 };
    size_t blen = NitroLinkRoom_EncodeWmBeaconBin(buf, sizeof(buf), mac, 0x12345678u, 7u, 128u, 64u, 1u, info, 4u);
    assert(blen == 24u);
    uint8_t srvBeacon[32];
    srvBeacon[0] = NITRO_LR_BIN_MAGIC;
    srvBeacon[1] = NITRO_LR_BIN_WM_BEACON;
    srvBeacon[2] = 2u;
    memcpy(srvBeacon + 3, buf + 2, blen - 2u);
    NitroLinkRoomWmEvent ev;
    assert(NitroLinkRoom_DecodeWmEventBin(srvBeacon, blen + 1u, &ev) == 1);
    assert(ev.kind == NITRO_LR_BIN_WM_BEACON && ev.fromPeer == 2u && ev.ggid == 0x12345678u && ev.tgid == 7u);
    assert(ev.pSize == 128u && ev.cSize == 64u && ev.entry == 1u && ev.dataLen == 4u && memcmp(ev.data, info, 4u) == 0);

    size_t alen = NitroLinkRoom_EncodeWmConnectAckBin(buf, sizeof(buf), 2u, 3u, 1u, 128u, 64u);
    assert(alen == 9u && NitroLinkRoom_DecodeWmEventBin(buf, alen, &ev) == 1);
    assert(ev.kind == NITRO_LR_BIN_WM_CONNECT_ACK && ev.aid == 3u && ev.ok == 1u);

    size_t mplen = NitroLinkRoom_EncodeWmMpBin(buf, sizeof(buf), 2u, 1u, 13u, 77u, info, 4u);
    uint8_t outFrom = 0, outAid = 0;
    uint16_t outPort = 0, outSeq = 0;
    const uint8_t *outPl = NULL;
    size_t outPlLen = 0;
    assert(NitroLinkRoom_DecodeWmMpBin(buf, mplen, &outFrom, &outAid, &outPort, &outSeq, &outPl, &outPlLen) == 1);
    assert(outFrom == 2u && outAid == 1u && outPort == 13u && outSeq == 77u && outPlLen == 4u);

    size_t ilen = NitroLinkRoom_EncodeIrcBin(buf, sizeof(buf), 0u, info, 4u);
    assert(NitroLinkRoom_DecodeIrcBin(buf, ilen, &outFrom, &outPl, &outPlLen) == 1 && outPlLen == 4u);

    /* DWC binary codecs */
    size_t djlen = NitroLinkRoom_EncodeDwcJoinBin(buf, sizeof(buf), 1001, "boundless-b2", "Nate");
    assert(djlen == 24u);
    size_t dplen = NitroLinkRoom_EncodeDwcPktBin(buf, sizeof(buf), 1u, 1u, info, 4u);
    uint8_t outRel = 0;
    assert(NitroLinkRoom_DecodeDwcPktBin(buf, dplen, &outAid, &outRel, &outPl, &outPlLen) == 1);
    assert(outAid == 1u && outRel == 1u && outPlLen == 4u);

    /* Error & PeerLeave */
    const uint8_t errFrame[] = { NITRO_LR_BIN_MAGIC, NITRO_LR_BIN_ERROR, 3u, 4u, 'F', 'u', 'l', 'l' };
    assert(NitroLinkRoom_DecodeServerFrame(errFrame, sizeof(errFrame), peers, &myId, roomCode, err, NULL, NULL) == -1);
    assert(strcmp(err, "Full") == 0);
    const uint8_t leaveFrame[3] = { NITRO_LR_BIN_MAGIC, NITRO_LR_BIN_PEER_LEAVE, 4u };
    assert(NitroLinkRoom_DecodeServerFrame(leaveFrame, sizeof(leaveFrame), peers, &myId, roomCode, err, NULL, NULL) == 2);
    assert(peers[0].active == 0);

    printf("V2_CODEC_OK\n");
    return 0;
}
''')
            binary = tmp / 'harness'
            subprocess.run(
                ['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                 f'-I{INC}', str(PROTO_C), str(harness), '-o', str(binary)],
                check=True,
            )
            out = subprocess.run([str(binary)], capture_output=True, text=True, check=True).stdout.strip()
            self.assertEqual(out, 'V2_CODEC_OK')

    def test_remote_follower_and_dead_reckoning(self):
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

    /* 1. Initial spawn + straight walk + 90-degree corner + 180-degree reversal + pushback */
    int32_t px = tile_center(10), pz = tile_center(5);
    lr_fol_update(&f, px, 0, pz, 3u, 0u, 0, 0u);
    assert(f.folGridX == 9 && f.folGridZ == 5 && f.dir == 3u);

    for (int step = 0; step < 24; step++) {
        px += 0x2000;
        lr_fol_update(&f, px, 0, pz, 3u, 1u, 1, 0u);
        assert(f.baseZ == tile_center(5) && f.dir == 3u && f.drawStatus == 1u);
    }
    for (int i = 0; i < 12; i++) lr_fol_update(&f, px, 0, pz, 3u, 0u, 0, 0u);
    assert(f.folGridX == 12 && f.folGridZ == 5 && f.drawStatus == 0u);

    /* 2. Low-latency 33ms playout + 5 Hz (200ms) dead reckoning runs smoothly at exact 0x4000/tick */
    {
        LrSnapBuf sb;
        LrFollowerState fb;
        memset(&sb, 0, sizeof(sb));
        memset(&fb, 0, sizeof(fb));
        int32_t prevPx = 0;
        int steadyFrames = 0;

        /* Send packets only every 6 ticks (200ms = 5 Hz!) while running east at 0x4000/tick */
        for (int tick = 0; tick < 30; tick++) {
            if (tick % 6 == 0) {
                LrSnapshot s;
                memset(&s, 0, sizeof(s));
                s.tsMs = 1000u + (uint32_t)((tick * 100) / 3);
                s.px = tile_center(10) + tick * 0x4000;
                s.pz = tile_center(5);
                s.pdir = 3u;
                s.pdraw = 10u;
                lr_snap_push(&sb, &s);
            }
            LrSampledPose pose;
            lr_snap_step_and_sample(&sb, &pose);
            lr_fol_update(&fb, pose.px, pose.py, pose.pz, pose.pdir, pose.pdraw, pose.pMoving, 6u);
            if (tick >= 2 && tick <= 24) {
                int32_t dpx = pose.px - prevPx;
                assert(lr_iabs32(dpx - 0x4000) <= 0x200);
                assert(pose.pMoving == 1);
                assert(lr_select_trainer_anim(240u, &pose) == 10u);
                steadyFrames++;
            }
            prevPx = pose.px;
        }
        assert(steadyFrames == 23);
    }

    /* 3. Idle-to-move resume (>500ms stationary gap) preserves true run speed & animation */
    {
        LrSnapBuf idleBuf;
        LrSnapshot s0, s1;
        LrSampledPose pose;
        memset(&idleBuf, 0, sizeof(idleBuf));
        memset(&s0, 0, sizeof(s0));
        memset(&s1, 0, sizeof(s1));
        s0.tsMs = 1000u;
        s0.px = tile_center(10);
        s0.pz = tile_center(5);
        s0.pdir = 3u;
        s0.pdraw = 0u;
        lr_snap_push(&idleBuf, &s0);
        for (int t = 0; t < 15; t++) lr_snap_step_and_sample(&idleBuf, &pose);
        s1.tsMs = 11000u;
        s1.px = tile_center(10) + 0x8000;
        s1.pz = tile_center(5);
        s1.pdir = 3u;
        s1.pdraw = 10u;
        lr_snap_push(&idleBuf, &s1);
        lr_snap_step_and_sample(&idleBuf, &pose);
        lr_snap_step_and_sample(&idleBuf, &pose);
        assert(pose.pMoving == 1);
        assert(pose.pSpeedPerTick >= 0x3800 && pose.pSpeedPerTick <= 0x4400);
        assert(lr_select_trainer_anim(240u, &pose) == 10u);
    }

    printf("DEAD_RECKONING_OK\n");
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
            self.assertEqual(out, 'DEAD_RECKONING_OK')

    def test_dev_relay_v2_1rtt_zone_filter_cached_beacons_dwc_and_replay(self):
        with tempfile.TemporaryDirectory() as td:
            trace_path = Path(td) / 'v2_trace.jsonl'
            with socket.socket() as s:
                s.bind(('127.0.0.1', 0))
                port = s.getsockname()[1]

            proc = subprocess.Popen(
                [sys.executable, str(DEV_RELAY), '--host', '127.0.0.1', '--port', str(port),
                 '--record', str(trace_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                deadline = time.monotonic() + 5.0
                while time.monotonic() < deadline:
                    try:
                        with urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=1.0) as r:
                            if json.loads(r.read().decode('utf-8'))['ok']:
                                break
                    except Exception:
                        time.sleep(0.05)

                # 1. 1-RTT Host via WS /room/NEW (zero POST /api/rooms!)
                s1, e1 = _ws_connect('127.0.0.1', port, '/room/NEW')
                b1 = bytearray(e1)
                _ws_send_bin(s1, _make_join(name='Nyan', zone_id=14, x=65536, z=131072, follower_sp=25))
                w1 = _ws_recv_bin(s1, b1)
                self.assertEqual(w1[0], 0xB2)
                self.assertEqual(w1[1], 0x11)  # WELCOME
                self.assertEqual(w1[2], 2)     # protocol v2
                self.assertEqual(w1[3], 1)     # peerId 1
                clen = w1[4]
                code = w1[5:5 + clen].decode('ascii')
                self.assertEqual(len(code), 4)

                # Peer 1 publishes a cached WM beacon BEFORE Peer 2 joins
                beacon = struct.pack('<BB6sIHHHBB', 0xB2, 0x20, b'\x02\xb2\x3d\x51\x01\x01', 0x11223344, 5, 128, 64, 1, 3) + b'XYZ'
                _ws_send_bin(s1, beacon)

                # Peer 2 joins in zone 99 -> gets WELCOME (with Peer 1) AND Peer 1's cached WM beacon immediately!
                s2, e2 = _ws_connect('127.0.0.1', port, f'/room/{code}')
                b2 = bytearray(e2)
                s3, e3 = _ws_connect('127.0.0.1', port, f'/room/{code}')
                b3 = bytearray(e3)
                try:
                    _ws_send_bin(s2, _make_join(name='Hugh', zone_id=99, x=500 << 8, z=600 << 8))
                    w2 = _ws_recv_bin(s2, b2)
                    self.assertEqual(w2[:4], bytes([0xB2, 0x11, 2, 2]))
                    cached_b = _ws_recv_bin(s2, b2)
                    self.assertEqual(cached_b[:3], bytes([0xB2, 0x20, 1]))
                    self.assertTrue(cached_b.endswith(b'XYZ'))
                    self.assertEqual(_ws_recv_bin(s1, b1)[:2], bytes([0xB2, 0x12]))  # PEER_JOIN

                    _ws_send_bin(s3, _make_join(name='Rosa', zone_id=14, x=131072, z=131072))
                    _ws_recv_bin(s3, b3)  # WELCOME
                    _ws_recv_bin(s3, b3)  # cached beacon
                    self.assertEqual(_ws_recv_bin(s1, b1)[:2], bytes([0xB2, 0x12]))
                    self.assertEqual(_ws_recv_bin(s2, b2)[:2], bytes([0xB2, 0x12]))

                    # 2. Zone-scoped 12-byte POS_DELTA: Peer 1 moves in zone 14 -> Peer 3 gets 13-byte PEER_POS_DELTA, Peer 2 (zone 99) gets NOTHING
                    pos12 = _make_pos_delta(196608, 131072, pdir=3, draw_status=10, ts16=2000)
                    self.assertEqual(len(pos12), 12)
                    _ws_send_bin(s1, pos12)
                    p3 = _ws_recv_bin(s3, b3)
                    self.assertEqual(len(p3), 13)
                    self.assertEqual(p3[:3], bytes([0xB2, 0x02, 1]))

                    # Confirm Peer 2 received no pos frame before its PONG
                    _ws_send_bin(s2, bytes([0xB2, 0x16]))
                    self.assertEqual(_ws_recv_bin(s2, b2), bytes([0xB2, 0x17]))

                    # 3. Peer 2 warps into zone 14 via 10-byte PEER_META -> receives ONE batched ZONE_SNAPSHOT containing Peer 1 & Peer 3!
                    _ws_send_bin(s2, _make_meta(zone_id=14, model_id=240, follower_sp=495, shiny=True))
                    self.assertEqual(_ws_recv_bin(s1, b1)[:3], bytes([0xB2, 0x18, 2]))
                    self.assertEqual(_ws_recv_bin(s3, b3)[:3], bytes([0xB2, 0x18, 2]))
                    snap = _ws_recv_bin(s2, b2)
                    self.assertEqual(snap[:3], bytes([0xB2, 0x06, 2]))  # ZONE_SNAPSHOT with 2 peers!

                    # 4. Binary Direct, WM MP, and IRC forwarding
                    _ws_send_bin(s1, bytes([0xB2, 0x05, 2, 4]) + b'ping' + b'hello')
                    self.assertEqual(_ws_recv_bin(s2, b2), bytes([0xB2, 0x05, 1, 4]) + b'ping' + b'hello')

                    _ws_send_bin(s1, struct.pack('<BBBBHH', 0xB2, 0x03, 2, 1, 13, 9) + b'\xaa\xbb')
                    self.assertEqual(_ws_recv_bin(s2, b2), struct.pack('<BBBBHH', 0xB2, 0x03, 1, 1, 13, 9) + b'\xaa\xbb')

                    _ws_send_bin(s2, bytes([0xB2, 0x04, 1, 0, 0xDE, 0xAD]))
                    self.assertEqual(_ws_recv_bin(s1, b1), bytes([0xB2, 0x04, 2, 0, 0xDE, 0xAD]))

                    s2.close()
                    self.assertEqual(_ws_recv_bin(s1, b1), bytes([0xB2, 0x13, 2]))
                finally:
                    s1.close()
                    s2.close()
                    s3.close()

                # 5. Pure-Binary DWC (/dwc/<bucket>)
                d1, de1 = _ws_connect('127.0.0.1', port, '/dwc/gtsneg-b2')
                d2, de2 = _ws_connect('127.0.0.1', port, '/dwc/gtsneg-b2')
                db1, db2 = bytearray(de1), bytearray(de2)
                try:
                    _ws_send_bin(d1, struct.pack('<BBiB', 0xB2, 0x30, 1001, 12) + b'boundless-b2' + bytes([4]) + b'Nate')
                    _ws_send_bin(d2, struct.pack('<BBiB', 0xB2, 0x30, 1002, 12) + b'boundless-b2' + bytes([4]) + b'Rosa')
                    m1 = _ws_recv_bin(d1, db1)
                    m2 = _ws_recv_bin(d2, db2)
                    self.assertEqual(m1[:5], bytes([0xB2, 0x31, 0, 1, 1]))
                    self.assertEqual(m2[:5], bytes([0xB2, 0x31, 1, 0, 0]))
                    _ws_send_bin(d1, bytes([0xB2, 0x32, 1, 1, 0x01, 0x02, 0x03]))
                    self.assertEqual(_ws_recv_bin(d2, db2), bytes([0xB2, 0x32, 0, 1, 0x01, 0x02, 0x03]))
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

            # 6. Replay recorded binary trace deterministically into an observer client
            with socket.socket() as s:
                s.bind(('127.0.0.1', 0))
                rport = s.getsockname()[1]

            rproc = subprocess.Popen(
                [sys.executable, str(DEV_RELAY), '--host', '127.0.0.1', '--port', str(rport),
                 '--replay', str(trace_path), '--replay-speed', '0'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                deadline = time.monotonic() + 5.0
                while time.monotonic() < deadline:
                    try:
                        with urllib.request.urlopen(f'http://127.0.0.1:{rport}/health', timeout=1.0) as r:
                            if json.loads(r.read().decode('utf-8'))['ok']:
                                break
                    except Exception:
                        time.sleep(0.05)

                so, eo = _ws_connect('127.0.0.1', rport, '/room/TEST')
                bo = bytearray(eo)
                so.settimeout(3.0)
                try:
                    _ws_send_bin(so, _make_join(name='Observer', zone_id=14))
                    w = _ws_recv_bin(so, bo)
                    self.assertEqual(w[:2], bytes([0xB2, 0x11]))
                    saw_join = 0
                    saw_pos = False
                    saw_beacon = False
                    for _ in range(25):
                        pkt = _ws_recv_bin(so, bo)
                        if pkt[1] == 0x12:
                            saw_join += 1
                        elif pkt[1] == 0x02:
                            saw_pos = True
                        elif pkt[1] == 0x20:
                            saw_beacon = True
                        if saw_join >= 3 and saw_pos and saw_beacon:
                            break
                    self.assertGreaterEqual(saw_join, 3)
                    self.assertTrue(saw_pos)
                    self.assertTrue(saw_beacon)
                finally:
                    so.close()
            finally:
                rproc.terminate()
                rproc.wait(timeout=3.0)
                if rproc.stdout:
                    rproc.stdout.close()
                if rproc.stderr:
                    rproc.stderr.close()


if __name__ == '__main__':
    unittest.main()
