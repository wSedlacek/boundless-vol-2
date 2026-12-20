"""Host unit tests for portable LiveSync protocol (RFC 6455 WS, RFC 6762 mDNS, JSON, QR)."""

from __future__ import annotations

import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
INC = ROOT / '3ds_port/nitro/include'
PROTO_C = ROOT / '3ds_port/nitro/src/platform/livesync_proto.c'
QR_C = ROOT / '3ds_port/nitro/src/platform/livesync_qr.c'


def _gf_mul(a: int, b: int) -> int:
    r = 0
    for _ in range(8):
        if b & 1:
            r ^= a
        a = ((a << 1) ^ 0x11D) & 0xFF if (a & 0x80) else (a << 1)
        b >>= 1
    return r


def _qr_decode_byte_mode(grid: list[list[int]]) -> str:
    """Independent ISO/IEC 18004 Version 1..4 ECC-L byte-mode decoder & RS verifier."""
    size = len(grid)
    ver_map = {21: (1, 19, 7, 0), 25: (2, 34, 10, 18), 29: (3, 55, 15, 22), 33: (4, 80, 20, 26)}
    ver, data_cw, ecc_cw, align = ver_map[size]

    # Verify both format strips agree and match BCH(15,5) for ECC-L (01)
    fmt1_coords = [(i, 8) for i in range(6)] + [(7, 8), (8, 8), (8, 7)] + [(8, 5 - i) for i in range(6)]
    fmt2_coords = [(8, size - 1 - i) for i in range(7)] + [(size - 8 + i, 8) for i in range(8)]
    fmt1 = 0
    for x, y in fmt1_coords:
        fmt1 = (fmt1 << 1) | grid[y][x]
    fmt2 = 0
    for x, y in fmt2_coords:
        fmt2 = (fmt2 << 1) | grid[y][x]
    assert fmt1 == fmt2, f'format strips mismatch: {fmt1:#06x} != {fmt2:#06x}'
    assert grid[size - 8][8] == 1, 'dark module missing'

    unmasked_fmt = fmt1 ^ 0x5412
    # Verify BCH(15,5) remainder == 0
    rem = unmasked_fmt
    for shift in range(14, 9, -1):
        if rem & (1 << shift):
            rem ^= 0x537 << (shift - 10)
    assert rem == 0, f'bad format BCH: {unmasked_fmt:#06x}'
    ecc_level = (unmasked_fmt >> 13) & 3
    mask = (unmasked_fmt >> 10) & 7
    assert ecc_level == 1, f'expected ECC-L (01), got {ecc_level}'

    # Mark function modules
    is_func = [[False] * size for _ in range(size)]
    for i in range(size):
        is_func[6][i] = True
        is_func[i][6] = True
    for cx, cy in [(3, 3), (size - 4, 3), (3, size - 4)]:
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                x, y = cx + dx, cy + dy
                if 0 <= x < size and 0 <= y < size:
                    is_func[y][x] = True
    if align:
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                is_func[align + dy][align + dx] = True
    for x, y in fmt1_coords + fmt2_coords + [(8, size - 8)]:
        is_func[y][x] = True

    def mask_bit(m: int, x: int, y: int) -> int:
        if m == 0:
            return int((x + y) % 2 == 0)
        if m == 1:
            return int(y % 2 == 0)
        if m == 2:
            return int(x % 3 == 0)
        if m == 3:
            return int((x + y) % 3 == 0)
        if m == 4:
            return int(((y // 2) + (x // 3)) % 2 == 0)
        if m == 5:
            return int(((x * y) % 2) + ((x * y) % 3) == 0)
        if m == 6:
            return int((((x * y) % 2) + ((x * y) % 3)) % 2 == 0)
        return int((((x + y) % 2) + ((x * y) % 3)) % 2 == 0)

    # Read bits in zigzag order
    bits: list[int] = []
    upward = True
    right = size - 1
    while right >= 1:
        if right == 6:
            right = 5
        for vert in range(size):
            y = (size - 1 - vert) if upward else vert
            for j in range(2):
                x = right - j
                if not is_func[y][x]:
                    bits.append(grid[y][x] ^ mask_bit(mask, x, y))
        upward = not upward
        right -= 2

    total_cw = data_cw + ecc_cw
    cw = [0] * total_cw
    for i in range(total_cw):
        val = 0
        for b in range(8):
            val = (val << 1) | bits[i * 8 + b]
        cw[i] = val

    # Verify Reed-Solomon syndromes are all 0 for alpha^0 .. alpha^(ecc_cw-1)
    alpha = 1
    for i in range(ecc_cw):
        syn = 0
        for byte in cw:
            syn = _gf_mul(syn, alpha) ^ byte
        assert syn == 0, f'RS syndrome {i} non-zero ({syn}) for V{ver}'
        alpha = _gf_mul(alpha, 2)

    # Decode byte mode
    mode = (cw[0] >> 4) & 0xF
    assert mode == 4, f'expected byte mode 4, got {mode}'
    length = ((cw[0] & 0xF) << 4) | ((cw[1] >> 4) & 0xF)
    out = bytearray()
    for i in range(length):
        hi = (cw[1 + i] & 0xF) << 4
        lo = (cw[2 + i] >> 4) & 0xF
        out.append(hi | lo)
    return out.decode('ascii')


class LiveSyncProtoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls._tmp.name)
        harness = cls.tmp / 'harness.c'
        harness.write_text(r'''
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <nitro_port_livesync.h>

typedef struct BufCtx {
    char *data;
    size_t len;
    size_t cap;
} BufCtx;

static int buf_write(void *ctx, const char *s, size_t len)
{
    BufCtx *b = (BufCtx *)ctx;
    if (b->len + len + 1 > b->cap) {
        size_t ncap = (b->cap + len + 4096) * 2;
        char *p = (char *)realloc(b->data, ncap);
        if (!p) return -1;
        b->data = p;
        b->cap = ncap;
    }
    memcpy(b->data + b->len, s, len);
    b->len += len;
    b->data[b->len] = '\0';
    return 0;
}

static void print_buf(const char *tag, BufCtx *b)
{
    printf("%s:%s\n", tag, b->data ? b->data : "");
    b->len = 0;
    if (b->data) b->data[0] = '\0';
}

int main(void)
{
    /* 1. RFC 6455 official handshake vector */
    char accept[32];
    assert(NitroLiveSync_WsAcceptKey("dGhlIHNhbXBsZSBub25jZQ==", accept) == 0);
    assert(strcmp(accept, "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=") == 0);

    /* 2. WS frame encode/decode + unmask */
    {
        uint8_t hdr[10];
        assert(NitroLiveSync_WsFrameHeader(hdr, 1, 1, 5) == 2);
        assert(hdr[0] == 0x81 && hdr[1] == 5);
        assert(NitroLiveSync_WsFrameHeader(hdr, 0, 1, 300) == 4);
        assert(hdr[0] == 0x01 && hdr[1] == 126 && hdr[2] == 1 && hdr[3] == 44);

        /* Masked client text frame: "Hi" with mask {0x37, 0xfa, 0x21, 0x3d} */
        uint8_t frame[8] = { 0x81, 0x82, 0x37, 0xfa, 0x21, 0x3d, 'H' ^ 0x37, 'i' ^ 0xfa };
        uint8_t fin = 0, op = 0, mask[4];
        const uint8_t *pl = NULL;
        size_t plen = 0, consumed = 0;
        assert(NitroLiveSync_WsParseFrame(frame, 4, &fin, &op, &pl, &plen, mask, &consumed) == 0);
        assert(NitroLiveSync_WsParseFrame(frame, sizeof(frame), &fin, &op, &pl, &plen, mask, &consumed) == 1);
        assert(fin == 1 && op == 1 && plen == 2 && consumed == 8);
        uint8_t decoded[3] = { pl[0], pl[1], 0 };
        NitroLiveSync_WsUnmask(decoded, 2, mask);
        assert(strcmp((const char *)decoded, "Hi") == 0);
    }

    /* 3. mDNS probe, query answer (case-insensitive), conflict detection */
    {
        uint8_t probe[128], reply[256];
        size_t plen = NitroLiveSync_MdnsBuildProbe(probe, sizeof(probe), "PoKeBw.local");
        assert(plen > 16);
        size_t rlen = 0;
        int unicast = -1;
        uint32_t ip = (10u << 24) | (0u << 16) | (0u << 8) | 46u;
        assert(NitroLiveSync_MdnsHandleQuery(probe, plen, "pokebw.local", ip, 0, reply, sizeof(reply), &rlen, &unicast) == 1);
        assert(rlen > 20 && unicast == 1);
        assert(reply[rlen - 4] == 10 && reply[rlen - 3] == 0 && reply[rlen - 2] == 0 && reply[rlen - 1] == 46);
        assert(NitroLiveSync_MdnsCheckConflict(reply, rlen, "pokebw.local") == 1);
        assert(NitroLiveSync_MdnsCheckConflict(reply, rlen, "other.local") == 0);
    }

    /* 4. JSON emitters */
    BufCtx b = {0};
    assert(NitroLiveSync_WriteHelloJson(buf_write, &b, 1, "deadbeef", "boundless-b2", "pokebw.local", 40) == 0);
    print_buf("HELLO", &b);

    NitroLiveSyncSnapshot snap;
    memset(&snap, 0, sizeof(snap));
    snap.inGame = 1;
    strcpy(snap.game, "boundless-b2");
    strcpy(snap.trainerName, "Nate \"Ace\"");
    snap.tid = 12345;
    snap.sid = 54321;
    snap.gender = 0;
    snap.playSeconds = 7325;
    snap.difficulty = 2;
    snap.starter = 2;
    snap.zoneId = 14;
    snap.season = 1;
    snap.timeOfDay = 2;
    snap.unovaBadgeMask = 0xFF;
    snap.johtoBadgeMask = 0x05;
    snap.firstLeague = 1;
    snap.johtoLeague = 0;
    snap.partyCount = 1;
    snap.party[0].slot = 0;
    snap.party[0].species = 501;
    snap.party[0].form = 0;
    snap.party[0].level = 15;
    snap.party[0].shiny = 1;
    snap.party[0].heldItem = 656;
    snap.party[0].hp = 42;
    snap.party[0].maxHp = 45;
    strcpy(snap.party[0].nickname, "Oshawott");
    strcpy(snap.party[0].otName, "Nate");
    snap.hasVanillaDex = 1;
    snap.vanillaCaught[0] = 0x01;
    snap.vanillaSeen[2][0] = 0x01; /* shiny male */
    snap.vanillaSeenForms[0][0] = 0x03;
    snap.hasExtDex = 1;
    snap.extDexBytes = 4;
    snap.extCaught[0] = 0xAA;
    snap.extFormCount = 1;
    snap.extForms[0].species = 718;
    snap.extForms[0].normalMask = 3;
    snap.extForms[0].shinyMask = 1;
    snap.bagCount = 1;
    snap.bag[0].id = 656;
    snap.bag[0].count = 1;
    snap.extraTmLen = 2;
    snap.extraTm[0] = 0x0F;
    snap.stdFlagsLen = 2;
    snap.stdFlags[0] = 0x81;
    snap.stdWorksCount = 431;
    snap.stdWorks[0] = 0x1234;   /* local scratch 0x4000: in works.standardHex, skipped in vars */
    snap.stdWorks[0x30] = 2;     /* 0x4030 = 16432 (starter) */
    snap.stdWorks[0x189] = 4;    /* 0x4189 = 16777 (Xtransceiver counter) */
    snap.extWorksCount = 128;
    snap.extWorks[0x5A] = 2;     /* 0x505A = 20570 (Kubfu) */
    snap.highWorksCount = 64;
    snap.highWorks[0x02] = 2;    /* 0x5082 = 20610 (Cosmog) */
    snap.rgnWorksCount = 256;
    snap.rgnWorks[0x75] = 4;     /* 0x5175 = 20853 (Dragon's Den Dratini) */
    snap.grottoVisitedMask = 0x00003u;
    snap.grottoFilledMask = 0x00005u;
    snap.currentGrottoId = 1;
    snap.xtransceiverCounter = 4;
    snap.xtransceiverBase = 0;
    snap.xtransceiverCallCount = 35;
    snap.xtransceiverMeeting = 2;
    snap.xtransceiverMet = 1;
    snap.xtransceiverHasSpecies = 1;
    snap.xtransceiverLastSpecies = 506;
    snap.xtransceiverCompletedMask = 0x00000Fu;
    snap.fieldTradedMask = 0x05u;
    snap.boxesTotal = 40;
    snap.boxesUnlocked = 40;
    snap.boxOccupiedCounts[0] = 3;
    strcpy(snap.boxNames[0], "Shinies");
    snap.ownedShinyCount = 1;
    snap.ownedShinies[0].species = 501;
    snap.ownedFormCount = 1;
    snap.ownedForms[0].species = 585;
    snap.ownedForms[0].form = 2;
    snap.pcHeldItemCount = 1;
    snap.pcHeldItems[0] = 661;
    assert(NitroLiveSync_WriteSnapshotJson(buf_write, &b, 2, "deadbeef", &snap) == 0);
    print_buf("SNAP", &b);

    NitroLiveSyncEvent ev;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_BATTLE_START;
    ev.u.battle.kind = NITRO_LS_BATTLE_TRAINER;
    ev.u.battle.style = NITRO_LS_STYLE_DOUBLE;
    ev.u.battle.zoneId = 14;
    ev.u.battle.trainers[0] = 108;
    ev.u.battle.oppCount = 2;
    ev.u.battle.opps[0].species = 506;
    ev.u.battle.opps[0].level = 11;
    ev.u.battle.opps[1].species = 504;
    ev.u.battle.opps[1].level = 13;
    assert(NitroLiveSync_WriteEventJson(buf_write, &b, 3, "deadbeef", &ev) == 0);
    print_buf("BATTLE", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_WORLD_STATE_CHANGED;
    ev.u.world.season = 3;
    ev.u.world.timeOfDay = 2;
    assert(NitroLiveSync_WriteEventJson(buf_write, &b, 4, "deadbeef", &ev) == 0);
    print_buf("WORLD", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_WORK_CHANGED;
    ev.u.work.workId = 0x505Au;
    ev.u.work.oldValue = 1u;
    ev.u.work.value = 2u;
    assert(NitroLiveSync_WriteEventJson(buf_write, &b, 5, "deadbeef", &ev) == 0);
    print_buf("WORK", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_GROTTO_VISITED;
    ev.u.grotto.grottoId = 7u;
    ev.u.grotto.visitedMask = 0x00083u;
    assert(NitroLiveSync_WriteEventJson(buf_write, &b, 6, "deadbeef", &ev) == 0);
    print_buf("GROTTO", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_NPC_TRADE_COMPLETED;
    ev.u.npcTrade.tradeId = 12u;
    ev.u.npcTrade.species = 52u;
    ev.u.npcTrade.zoneId = 102u;
    assert(NitroLiveSync_WriteEventJson(buf_write, &b, 7, "deadbeef", &ev) == 0);
    print_buf("TRADE", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_POKEMON_CAUGHT;
    ev.u.monEvent.mon.species = 650u;
    ev.u.monEvent.mon.form = 0u;
    ev.u.monEvent.mon.shiny = 1u;
    ev.u.monEvent.newDex = 1u;
    ev.u.monEvent.destination = NITRO_LS_DEST_PARTY;
    ev.u.monEvent.slot = 2u;
    ev.u.monEvent.zoneId = 14u;
    assert(NitroLiveSync_WriteEventJson(buf_write, &b, 8, "deadbeef", &ev) == 0);
    print_buf("CATCH", &b);

    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_EGG_HATCHED;
    ev.u.egg.slot = 1u;
    ev.u.egg.species = 175u;
    ev.u.egg.form = 0u;
    ev.u.egg.shiny = 1u;
    ev.u.egg.zoneId = 439u;
    assert(NitroLiveSync_WriteEventJson(buf_write, &b, 9, "deadbeef", &ev) == 0);
    print_buf("EGG", &b);

    /* 5. QR encoding across versions 1..4 */
    const char *urls[] = {
        "http://10.0.0.46",
        "http://pokebw.local:8765",
        "http://192.168.100.254:8765/api/v1/live",
        "http://pokebw-2.local:8765/?mode=boundless-black-2&sync=1&box=40"
    };
    for (int u = 0; u < 4; u++) {
        uint8_t mods[NITRO_LIVESYNC_QR_MAX_SIZE * NITRO_LIVESYNC_QR_MAX_SIZE];
        int sz = NitroPort_LiveSyncEncodeQR(urls[u], mods, sizeof(mods));
        assert(sz == 21 || sz == 25 || sz == 29 || sz == 33);
        printf("QR%d:%d:", u, sz);
        for (int i = 0; i < sz * sz; i++) {
            putchar(mods[i] ? '1' : '0');
        }
        putchar('\n');
    }

    /* 6. Direct LAN TLS (*.lan.pokebw.dev) helpers */
    {
        char host[64], cert[256], key[256];
        int certReady = 0;
        uint64_t expMs = 0;

        assert(NitroLiveSync_IsRfc1918(0xC0A8012Au) == 1); /* 192.168.1.42 */
        assert(NitroLiveSync_IsRfc1918(0x0A000005u) == 1); /* 10.0.0.5 */
        assert(NitroLiveSync_IsRfc1918(0xAC100001u) == 1); /* 172.16.0.1 */
        assert(NitroLiveSync_IsRfc1918(0xAC1FFFFEu) == 1); /* 172.31.255.254 */
        assert(NitroLiveSync_IsRfc1918(0xAC0F0001u) == 0); /* 172.15.0.1 */
        assert(NitroLiveSync_IsRfc1918(0x08080808u) == 0); /* 8.8.8.8 */
        assert(NitroLiveSync_IsRfc1918(0x7F000001u) == 0); /* 127.0.0.1 */

        assert(NitroLiveSync_FormatLanTlsHost(0xC0A8012Au, "lan.pokebw.dev", host, sizeof(host)) == 0);
        assert(strcmp(host, "192-168-1-42.lan.pokebw.dev") == 0);
        assert(NitroLiveSync_FormatLanTlsHost(0x08080808u, "lan.pokebw.dev", host, sizeof(host)) != 0);

        const char *sampleResp =
            "{\"ok\":true,\"hostname\":\"192-168-1-42.lan.pokebw.dev\",\"certReady\":true,"
            "\"certExpiresAtMs\":1799999999000,"
            "\"certPem\":\"-----BEGIN CERTIFICATE-----\\nABC\\n-----END CERTIFICATE-----\\n\","
            "\"keyPem\":\"-----BEGIN PRIVATE KEY-----\\nXYZ\\n-----END PRIVATE KEY-----\\n\"}";
        assert(NitroLiveSync_ParseLanRegisterJson(sampleResp, host, sizeof(host), &certReady, &expMs,
                                                  cert, sizeof(cert), key, sizeof(key)) == 0);
        assert(strcmp(host, "192-168-1-42.lan.pokebw.dev") == 0);
        assert(certReady == 1);
        assert(expMs == 1799999999000ULL);
        assert(strcmp(cert, "-----BEGIN CERTIFICATE-----\nABC\n-----END CERTIFICATE-----\n") == 0);
        assert(strcmp(key, "-----BEGIN PRIVATE KEY-----\nXYZ\n-----END PRIVATE KEY-----\n") == 0);

        const char *pendingResp =
            "{\"ok\":true,\"hostname\":\"10-0-0-5.lan.pokebw.dev\",\"certReady\":false,\"certExpiresAtMs\":0}";
        assert(NitroLiveSync_ParseLanRegisterJson(pendingResp, host, sizeof(host), &certReady, &expMs,
                                                  cert, sizeof(cert), key, sizeof(key)) == 0);
        assert(strcmp(host, "10-0-0-5.lan.pokebw.dev") == 0);
        assert(certReady == 0);
        assert(expMs == 0);
        assert(cert[0] == '\0' && key[0] == '\0');
    }

    free(b.data);
    return 0;
}
''')
        cls.binary = cls.tmp / 'harness'
        subprocess.run(
            ['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
             f'-I{INC}', str(PROTO_C), str(QR_C), str(harness), '-o', str(cls.binary)],
            check=True,
        )
        cls.output = subprocess.run([str(cls.binary)], capture_output=True, text=True, check=True).stdout.splitlines()

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_json_outputs_parse_cleanly(self):
        parsed = {}
        for line in self.output:
            if ':' in line and not line.startswith('QR'):
                tag, body = line.split(':', 1)
                parsed[tag] = json.loads(body)

        self.assertEqual(parsed['HELLO']['type'], 'hello')
        self.assertEqual(parsed['HELLO']['boxCount'], 40)

        snap = parsed['SNAP']
        self.assertEqual(snap['trainer']['name'], 'Nate "Ace"')
        self.assertEqual(snap['difficulty'], 'challenge')
        self.assertEqual(snap['starter'], 'oshawott')
        self.assertEqual(snap['season'], 1)
        self.assertEqual(snap['seasonName'], 'summer')
        self.assertEqual(snap['badges']['unovaMask'], 255)
        self.assertEqual(snap['badges']['johtoMask'], 5)
        self.assertTrue(snap['badges']['firstLeague'])
        self.assertFalse(snap['badges']['johtoLeague'])
        self.assertEqual(snap['party'][0]['heldItem'], 656)
        self.assertTrue(snap['party'][0]['shiny'])
        self.assertEqual(snap['dex']['extended']['forms'][0], {'species': 718, 'normalMask': 3, 'shinyMask': 1})
        self.assertEqual(snap['ownedSummary']['pcHeldItems'], [661])
        self.assertTrue(snap['works']['standardHex'].startswith('3412'))
        self.assertEqual(snap['vars'], {
            '16432': 2,
            '16777': 4,
            '20570': 2,
            '20610': 2,
            '20853': 4,
        })
        self.assertEqual(snap['grottos'], {
            'visitedMask': 3,
            'filledMask': 5,
            'currentGrottoId': 1,
        })
        self.assertEqual(snap['trades'], {
            'xtransceiverCounter': 4,
            'xtransceiverBase': 0,
            'xtransceiverCallCount': 35,
            'xtransceiverMeeting': 2,
            'xtransceiverMet': True,
            'xtransceiverHasSpecies': True,
            'xtransceiverLastSpecies': 506,
            'xtransceiverCompletedMask': 15,
            'fieldTradedMask': 5,
        })
        self.assertEqual(snap['boxesMeta']['total'], 40)
        self.assertEqual(snap['boxesMeta']['names'][0], 'Shinies')

        battle = parsed['BATTLE']
        self.assertEqual(battle['type'], 'battle_start')
        self.assertEqual(battle['kind'], 'trainer')
        self.assertEqual(battle['style'], 'double')
        self.assertEqual(battle['trainers'], [108])
        self.assertEqual(len(battle['opponents']), 2)

        world = parsed['WORLD']
        self.assertEqual(world['type'], 'world_state_changed')
        self.assertEqual(world['season'], 3)
        self.assertEqual(world['seasonName'], 'winter')
        self.assertEqual(world['timeOfDay'], 2)

        work = parsed['WORK']
        self.assertEqual(work['type'], 'work_changed')
        self.assertEqual(work['workId'], 0x505A)
        self.assertEqual(work['varId'], 0x505A)
        self.assertEqual(work['oldValue'], 1)
        self.assertEqual(work['value'], 2)

        grotto = parsed['GROTTO']
        self.assertEqual(grotto['type'], 'grotto_visited')
        self.assertEqual(grotto['grottoId'], 7)
        self.assertEqual(grotto['visitedMask'], 0x83)

        trade = parsed['TRADE']
        self.assertEqual(trade['type'], 'npc_trade_completed')
        self.assertEqual(trade['tradeId'], 12)
        self.assertEqual(trade['species'], 52)
        self.assertEqual(trade['zoneId'], 102)

        catch = parsed['CATCH']
        self.assertEqual(catch['type'], 'pokemon_caught')
        self.assertEqual(catch['pokemon']['species'], 650)
        self.assertTrue(catch['pokemon']['shiny'])
        self.assertEqual(catch['zoneId'], 14)

        egg = parsed['EGG']
        self.assertEqual(egg['type'], 'egg_hatched')
        self.assertEqual(egg['species'], 175)
        self.assertTrue(egg['shiny'])
        self.assertEqual(egg['zoneId'], 439)

    def test_qr_codes_decode_and_pass_rs_and_bch(self):
        expected = [
            'http://10.0.0.46',
            'http://pokebw.local:8765',
            'http://192.168.100.254:8765/api/v1/live',
            'http://pokebw-2.local:8765/?mode=boundless-black-2&sync=1&box=40',
        ]
        qr_lines = [line for line in self.output if line.startswith('QR')]
        self.assertEqual(len(qr_lines), len(expected))
        for line, want in zip(qr_lines, expected):
            _, sz_s, bits = line.split(':', 2)
            sz = int(sz_s)
            grid = [[int(bits[y * sz + x]) for x in range(sz)] for y in range(sz)]
            decoded = _qr_decode_byte_mode(grid)
            self.assertEqual(decoded, want)

    def test_bb2_species_table_is_bijective(self):
        import re
        src = (ROOT / 'compat/boundless-b2/src/bb2_livesync.c').read_text()
        m = re.search(r'kBb2InternalToNatDex\[376\]\s*=\s*\{([^}]+)\}', src)
        self.assertIsNotNone(m, 'kBb2InternalToNatDex[376] missing')
        vals = [int(x) for x in re.findall(r'\d+', m.group(1))]
        self.assertEqual(len(vals), 376)
        self.assertEqual(sorted(vals), list(range(650, 1026)))
        self.assertEqual(vals[710 - 710], 656)   # Froakie
        self.assertEqual(vals[809 - 710], 650)   # Chespin
        self.assertEqual(vals[960 - 710], 717)   # Yveltal
        self.assertEqual(vals[1041 - 710], 803)  # Poipole
        self.assertEqual(vals[1052 - 710], 789)  # Cosmog
        self.assertEqual(vals[1069 - 710], 891)  # Kubfu
        self.assertEqual(vals[1085 - 710], 1025) # Pecharunt

    def test_early_livesync_access_contracts(self):
        prep = (ROOT / 'tools/port/prepare_project.py').read_text()
        self.assertIn('patches/pokebw2/0014-livesync-and-linkroom.patch', prep)

        port08 = (ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch').read_text()
        self.assertIn('id == NITRO_OPT_LIVESYNC_AUTOSTART', port08)
        self.assertIn('NitroPort_LiveSyncSetEnabled(value != 0)', port08)

        p14 = (ROOT / 'patches/pokebw2/0014-livesync-and-linkroom.patch').read_text()
        # Decoupled lifecycle + persisted toggle
        self.assertIn('NitroPort_Option(NITRO_OPT_LIVESYNC_AUTOSTART) != 0', p14)
        self.assertIn('NitroPort_Option(NITRO_OPT_LIVESYNC_AUTOSTART) == 0', p14)
        self.assertIn('NitroPort_OptionSet(NITRO_OPT_LIVESYNC_AUTOSTART, nextOn)', p14)
        # Direct LiveSync panel mode (skips C-Gear Game Sync / Wi-Fi Settings screen)
        self.assertIn('BOOL directLiveSync;', p14)
        # Pre-C-Gear standby bottom screen stays clean/untouched
        self.assertNotIn('c_gear_no_c_gear.c', p14)
        # In-game Options top-bar toggle (without adding extra scrolling rows)
        self.assertIn('ConfigPanel_ToggleLiveSync', p14)
        self.assertIn('ConfigPanelBg_UpdateLiveSyncLabel', p14)
        # Title Start Menu Game Sync Settings direct access
        self.assertIn('work->liveSyncEvent.directLiveSync = TRUE;', p14)
        self.assertIn('START_MENU_PROC_FUNCTIONS', p14)


if __name__ == '__main__':
    unittest.main()
