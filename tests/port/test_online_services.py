"""Host unit tests for Online Services codec + Mystery Gift / GTS / Wonder Trade E2E against dev_relay.py."""

from __future__ import annotations

import base64
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
INC = ROOT / '3ds_port/nitro/include'
ONLINE_PROTO_C = ROOT / '3ds_port/nitro/src/platform/online_proto.c'
DEV_RELAY = ROOT / 'relay/dev_relay.py'
CALENDAR_JSON = ROOT / 'relay/calendar_2026_2027.json'


def _http_json(url: str, body: dict | None = None, headers: dict[str, str] | None = None) -> dict:
    hdrs = dict(headers or {})
    if body is not None:
        data = json.dumps(body).encode('utf-8')
        hdrs.setdefault('Content-Type', 'application/json')
        req = urllib.request.Request(url, data=data, headers=hdrs, method='POST')
    else:
        req = urllib.request.Request(url, headers=hdrs, method='GET')
    with urllib.request.urlopen(req, timeout=3.0) as r:
        return json.loads(r.read().decode('utf-8'))


def _crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= (b << 8)
        for _ in range(8):
            crc = (((crc << 1) ^ 0x1021) if (crc & 0x8000) else (crc << 1)) & 0xFFFF
    return crc


class OnlineServicesTests(unittest.TestCase):
    def test_c_online_proto_codecs(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            harness = tmp / 'harness.c'
            harness.write_text(r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <nitro_port_online.h>

int main(void)
{
    uint8_t raw[NITRO_ONLINE_BOXPKM_BYTES];
    uint8_t dec[NITRO_ONLINE_BOXPKM_BYTES];
    char hex[NITRO_ONLINE_BOXPKM_BYTES * 2 + 1];
    for (size_t i = 0; i < sizeof(raw); i++) raw[i] = (uint8_t)((i * 37u + 11u) & 0xFFu);
    assert(NitroOnline_HexEncode(raw, sizeof(raw), hex, sizeof(hex)) == NITRO_ONLINE_BOXPKM_BYTES * 2u);
    assert(NitroOnline_HexDecode(hex, dec, sizeof(dec)) == 0);
    assert(memcmp(raw, dec, sizeof(raw)) == 0);

    /* Mystery Gift JSON (including calendar/6IV/Masuda/Egg fields) */
    const char *giftJson =
        "{\"found\":true,\"gift\":{\"id\":1037,\"kind\":\"pokemon\",\"title\":\"6IV Day-Care Shiny Ditto\","
        "\"text\":\"Enjoy!\",\"species\":132,\"form\":0,\"level\":50,\"shiny\":true,\"item\":280,"
        "\"ball\":21,\"abilityType\":2,\"moves\":[144,0,0,0],\"otName\":\"DAYCARE\",\"once\":true,"
        "\"trainerId\":2147,\"isEgg\":false,\"special\":true,\"ribbonMask\":16,\"perfectIvs\":true,\"language\":1}}";
    NitroOnlineGift g;
    assert(NitroOnline_ParseGiftNextJson(giftJson, strlen(giftJson), &g) == 0);
    assert(g.found == 1 && g.id == 1037 && g.kind == NITRO_ONLINE_GIFT_POKEMON);
    assert(g.species == 132 && g.level == 50 && g.shiny == 1 && g.item == 280 && g.moves[0] == 144);
    assert(g.trainerId == 2147u && g.isEgg == 0 && g.special == 1 && g.ribbonMask == 16u && g.perfectIvs == 1 && g.language == 1);
    assert(strcmp(g.title, "6IV Day-Care Shiny Ditto") == 0 && strcmp(g.otName, "DAYCARE") == 0);

    /* Base64 round-trip */
    char b64[256];
    uint8_t bdec[NITRO_ONLINE_BOXPKM_BYTES];
    size_t b64n = NitroOnline_B64Encode(raw, sizeof(raw), b64, sizeof(b64));
    assert(b64n > 180);
    size_t bdecn = NitroOnline_B64Decode(b64, b64n, bdec, sizeof(bdec));
    assert(bdecn == sizeof(raw) && memcmp(raw, bdec, sizeof(raw)) == 0);

    /* GDS B64 field parser */
    char gdsJson[320];
    snprintf(gdsJson, sizeof(gdsJson), "{\"ok\":true,\"dataB64\":\"%s\"}", b64);
    uint8_t gdsOut[NITRO_ONLINE_BOXPKM_BYTES];
    size_t gdsLen = 0;
    assert(NitroOnline_ParseB64FieldJson(gdsJson, strlen(gdsJson), "dataB64", gdsOut, sizeof(gdsOut), &gdsLen) == 0);
    assert(gdsLen == sizeof(raw) && memcmp(raw, gdsOut, sizeof(raw)) == 0);

    /* PWT pack JSON parser */
    char pwtJson[320];
    snprintf(pwtJson, sizeof(pwtJson), "{\"found\":true,\"dataB64\":\"%s\"}", b64);
    int pwtFound = 0;
    uint8_t pwtOut[NITRO_ONLINE_BOXPKM_BYTES];
    size_t pwtLen = 0;
    assert(NitroOnline_ParsePwtPackJson(pwtJson, strlen(pwtJson), &pwtFound, pwtOut, sizeof(pwtOut), &pwtLen) == 0);
    assert(pwtFound == 1 && pwtLen == sizeof(raw) && memcmp(raw, pwtOut, sizeof(raw)) == 0);

    /* Join Avenue visitors JSON parser */
    char aveJson[600];
    snprintf(aveJson, sizeof(aveJson), "{\"visitors\":[{\"trainerId\":1,\"visitorB64\":\"%s\"}]}", b64);
    uint8_t aveVis[NITRO_ONLINE_AVENUE_MAX_VISITORS][NITRO_ONLINE_AVENUE_VISITOR_MAX];
    uint16_t aveLens[NITRO_ONLINE_AVENUE_MAX_VISITORS];
    uint8_t aveCount = 0;
    assert(NitroOnline_ParseAvenueVisitorsJson(aveJson, strlen(aveJson), aveVis, aveLens, &aveCount) == 0);
    assert(aveCount == 1 && aveLens[0] == sizeof(raw) && memcmp(raw, aveVis[0], sizeof(raw)) == 0);

    /* Dream Radar CygnusSaveData JSON parser (152 bytes) */
    uint8_t cyg[NITRO_ONLINE_CYGNUS_BYTES];
    for (size_t i = 0; i < sizeof(cyg); i++) cyg[i] = (uint8_t)(i ^ 0x5Au);
    char cygB64[256];
    size_t cygB64Len = NitroOnline_B64Encode(cyg, sizeof(cyg), cygB64, sizeof(cygB64));
    assert(cygB64Len > 200);
    char drJson[384];
    snprintf(drJson, sizeof(drJson), "{\"hasData\":true,\"batchId\":\"dr-9\",\"cygnusB64\":\"%s\"}", cygB64);
    int drHas = 0;
    char drBatch[48];
    uint8_t drOut[NITRO_ONLINE_CYGNUS_BYTES];
    assert(NitroOnline_ParseDreamRadarJson(drJson, strlen(drJson), &drHas, drBatch, drOut) == 0);
    assert(drHas == 1 && strcmp(drBatch, "dr-9") == 0 && memcmp(cyg, drOut, sizeof(cyg)) == 0);

    /* GTS search */
    const char *searchJson =
        "{\"listings\":[{\"id\":7,\"trainerName\":\"Nyan\",\"species\":658,\"form\":0,\"level\":50,"
        "\"gender\":0,\"shiny\":true,\"wantSpecies\":495,\"wantMinLv\":1,\"wantMaxLv\":100,\"wantGender\":0}]}";
    NitroOnlineGtsEntry list[NITRO_ONLINE_MAX_GTS_HITS];
    uint8_t cnt = 0;
    assert(NitroOnline_ParseGtsSearchJson(searchJson, strlen(searchJson), list, &cnt) == 0);
    assert(cnt == 1 && list[0].id == 7 && list[0].species == 658 && list[0].shiny == 1 && list[0].wantSpecies == 495);

    /* Direct trade payload round-trip */
    char tbuf[512];
    size_t tn = NitroOnline_FormatTradeDirectJson(tbuf, sizeof(tbuf), 93, 0, 32, 1, "Ash", raw);
    assert(tn > 280);
    uint16_t sp = 0; uint8_t fm = 0, lv = 0, sh = 0; char tr[20];
    memset(dec, 0, sizeof(dec));
    assert(NitroOnline_ParseTradeDirectJson(tbuf, tn, &sp, &fm, &lv, &sh, tr, dec) == 0);
    assert(sp == 93 && lv == 32 && sh == 1 && strcmp(tr, "Ash") == 0 && memcmp(raw, dec, sizeof(raw)) == 0);

    /* Native DPW GTS binary hex response parser */
    const char *dpwJson = "{\"ok\":true,\"dataHex\":\"0100aabbccdd\"}";
    uint8_t dpwBuf[32];
    size_t dpwLen = 0;
    assert(NitroOnline_ParseDpwGtsJson(dpwJson, strlen(dpwJson), dpwBuf, sizeof(dpwBuf), &dpwLen) == 0);
    assert(dpwLen == 6 && dpwBuf[0] == 0x01 && dpwBuf[1] == 0x00 && dpwBuf[2] == 0xaa && dpwBuf[5] == 0xdd);

    /* Memory Link JSON parser */
    const char *mlJson = "{\"found\":true,\"trainerId\":54321,\"trainerName\":\"Hilda\",\"gender\":1,\"version\":20,\"starter\":2,\"memoriesMask\":255}";
    NitroOnlineMemoryLink ml;
    assert(NitroOnline_ParseMemoryLinkJson(mlJson, strlen(mlJson), &ml) == 0);
    assert(ml.found == 1 && ml.trainerId == 54321u && ml.gender == 1 && ml.version == 20 && ml.starter == 2 && ml.memoriesMask == 255u);
    assert(strcmp(ml.trainerName, "Hilda") == 0);

    /* Game Sync RAP + Asset JSON parsers */
    char gsRapJson[320];
    snprintf(gsRapJson, sizeof(gsRapJson), "{\"ok\":true,\"httpStatus\":200,\"dataB64\":\"%s\"}", b64);
    int gsHttp = 0;
    uint8_t gsOut[NITRO_ONLINE_BOXPKM_BYTES];
    size_t gsLen = 0;
    assert(NitroOnline_ParseGameSyncRapJson(gsRapJson, strlen(gsRapJson), &gsHttp, gsOut, sizeof(gsOut), &gsLen) == 0);
    assert(gsHttp == 200 && gsLen == sizeof(raw) && memcmp(raw, gsOut, sizeof(raw)) == 0);

    char gsAssetJson[320];
    snprintf(gsAssetJson, sizeof(gsAssetJson), "{\"found\":true,\"dataB64\":\"%s\"}", b64);
    int gsFound = 0;
    size_t gsALen = 0;
    memset(gsOut, 0, sizeof(gsOut));
    assert(NitroOnline_ParseGameSyncAssetJson(gsAssetJson, strlen(gsAssetJson), &gsFound, gsOut, sizeof(gsOut), &gsALen) == 0);
    assert(gsFound == 1 && gsALen == sizeof(raw) && memcmp(raw, gsOut, sizeof(raw)) == 0);

    return 0;
}
''')
            binary = tmp / 'harness'
            subprocess.run(
                ['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                 f'-I{INC}', str(ONLINE_PROTO_C), str(harness), '-o', str(binary)],
                check=True,
            )
            subprocess.run([str(binary)], check=True)

    def test_dev_relay_gifts_gts_and_wondertrade(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]

        proc = subprocess.Popen(
            [sys.executable, str(DEV_RELAY), '--host', '127.0.0.1', '--port', str(port)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        base = f'http://127.0.0.1:{port}'
        try:
            deadline = time.monotonic() + 5.0
            while time.monotonic() < deadline:
                try:
                    h = _http_json(f'{base}/health')
                    if h.get('ok'):
                        break
                except Exception:
                    time.sleep(0.05)

            # 1. Mystery Gifts (Boundless + skip filtering)
            g1 = _http_json(f'{base}/api/v1/gifts/next?game=boundless-b2&skip=')
            self.assertTrue(g1['found'])
            self.assertEqual(g1['gift']['id'], 951)
            self.assertEqual(g1['gift']['species'], 658)
            self.assertEqual(g1['gift']['form'], 2)
            self.assertEqual(g1['gift']['abilityType'], 0)
            self.assertIn('Battle Bond', g1['gift']['title'])
            self.assertEqual(g1['gift']['moves'][0], 594)
            g2 = _http_json(f'{base}/api/v1/gifts/next?game=boundless-b2&skip=951')
            self.assertTrue(g2['found'])
            self.assertEqual(g2['gift']['id'], 952)
            self.assertEqual(g2['gift']['item'], 660)

            # 2. Boundless GTS full deposit -> search -> trade -> depositor check/claim
            pkm_a = 'aa' * 136
            pkm_b = 'bb' * 136
            dep = _http_json(f'{base}/api/v1/gts/deposit', {
                'game': 'boundless-b2',
                'depositor': '12345_54321',
                'trainerName': 'Nyan',
                'species': 658,
                'level': 50,
                'shiny': True,
                'wantSpecies': 495,
                'wantMinLv': 1,
                'wantMaxLv': 100,
                'pkmHex': pkm_a,
            })
            lid = dep['listingId']
            srch = _http_json(f'{base}/api/v1/gts/search?game=boundless-b2&species=658')
            self.assertEqual(len(srch['listings']), 1)
            self.assertEqual(srch['listings'][0]['id'], lid)

            tr = _http_json(f'{base}/api/v1/gts/trade', {
                'listingId': lid,
                'trainerName': 'Rosa',
                'species': 495,
                'level': 10,
                'gender': 0,
                'pkmHex': pkm_b,
            })
            self.assertEqual(tr['receivedPkmHex'], pkm_a)
            self.assertEqual(tr['traderName'], 'Nyan')

            chk = _http_json(f'{base}/api/v1/gts/check', {'depositor': '12345_54321', 'listingId': lid})
            self.assertEqual(chk['status'], 'traded')
            self.assertEqual(chk['receivedPkmHex'], pkm_b)
            self.assertEqual(chk['traderName'], 'Rosa')

            # 3. Wonder Trade two-player match
            wt1 = _http_json(f'{base}/api/v1/wondertrade/submit', {
                'game': 'boundless-b2', 'trainerName': 'Nyan', 'species': 25, 'level': 12, 'pkmHex': pkm_a,
            })
            self.assertFalse(wt1['matched'])
            wt2 = _http_json(f'{base}/api/v1/wondertrade/submit', {
                'game': 'boundless-b2', 'trainerName': 'Rosa', 'species': 133, 'level': 15, 'pkmHex': pkm_b,
            })
            self.assertTrue(wt2['matched'])
            self.assertEqual(wt2['receivedPkmHex'], pkm_a)
            st1 = _http_json(f'{base}/api/v1/wondertrade/status?ticket={wt1["ticketId"]}')
            self.assertTrue(st1['matched'])
            self.assertEqual(st1['receivedPkmHex'], pkm_b)

            # 4. Native Gen 5 DPW GTS (exact 296-byte Dpw_Tr_Data protocol)
            import struct
            info = _http_json(f'{base}/api/v1/dpw/gts', {
                'game': 'boundless-b2', 'page': '/web/worldexchange/info.asp', 'pid': 1001, 'payloadHex': ''
            })
            self.assertEqual(info['dataHex'], '0100')
            prof = _http_json(f'{base}/api/v1/dpw/gts', {
                'game': 'boundless-b2', 'page': '/web/common/setProfile.asp', 'pid': 1001, 'payloadHex': ''
            })
            self.assertEqual(prof['dataHex'], '0000000000000000')

            # Depositor 1001 deposits Shiny Greninja (#658, male=1, Lv50, country=49)
            rec1 = bytearray(296)
            rec1[0:236] = bytes([0x11] * 236)
            struct.pack_into('<hbb', rec1, 0xEC, 658, 1, 50)
            rec1[0x120] = 49
            post1 = _http_json(f'{base}/api/v1/dpw/gts', {
                'game': 'boundless-b2', 'page': '/web/worldexchange/post.asp', 'pid': 1001, 'payloadHex': rec1.hex()
            })
            self.assertEqual(post1['dataHex'], '0100')

            # Depositor 1001 checks result before trade -> 0400 (NOT_TRADED)
            res_pre = _http_json(f'{base}/api/v1/dpw/gts', {
                'game': 'boundless-b2', 'page': '/web/worldexchange/result.asp', 'pid': 1001, 'payloadHex': ''
            })
            self.assertEqual(res_pre['dataHex'], '0400')

            # Player 2002 searches for species 658 (Boundless Gen 6!)
            q = struct.pack('<hbbbbbb', 658, 0, 1, 100, 0, 7, 0)
            srch_dpw = _http_json(f'{base}/api/v1/dpw/gts', {
                'game': 'boundless-b2', 'page': '/web/worldexchange/search.asp', 'pid': 2002, 'payloadHex': q.hex()
            })
            raw_srch = bytes.fromhex(srch_dpw['dataHex'])
            self.assertEqual(raw_srch[:2], b'\x01\x00')
            self.assertEqual(len(raw_srch), 2 + 296)
            self.assertEqual(struct.unpack_from('<i', raw_srch, 2 + 0x108)[0], 1001)

            # Player 2002 exchanges their Snivy (#495) for 1001's Greninja
            rec2 = bytearray(296)
            rec2[0:236] = bytes([0x22] * 236)
            struct.pack_into('<hbb', rec2, 0xEC, 495, 2, 12)
            exch_payload = bytes(rec2) + struct.pack('<i', 1001)
            exch = _http_json(f'{base}/api/v1/dpw/gts', {
                'game': 'boundless-b2', 'page': '/web/worldexchange/exchange.asp',
                'pid': 2002, 'payloadHex': exch_payload.hex()
            })
            exch_raw = bytes.fromhex(exch['dataHex'])
            self.assertEqual(len(exch_raw), 296)
            self.assertEqual(exch_raw[0], 0x11)

            # Depositor 1001 checks result -> gets 2002's Snivy (isTrade==1), then deletes!
            res_post = _http_json(f'{base}/api/v1/dpw/gts', {
                'game': 'boundless-b2', 'page': '/web/worldexchange/result.asp', 'pid': 1001, 'payloadHex': ''
            })
            res_raw = bytes.fromhex(res_post['dataHex'])
            self.assertEqual(len(res_raw), 296)
            self.assertEqual(res_raw[0], 0x22)
            self.assertEqual(res_raw[0x123], 1)

            del_res = _http_json(f'{base}/api/v1/dpw/gts', {
                'game': 'boundless-b2', 'page': '/web/worldexchange/delete.asp', 'pid': 1001, 'payloadHex': ''
            })
            self.assertEqual(del_res['dataHex'], '0100')
            res_gone = _http_json(f'{base}/api/v1/dpw/gts', {
                'game': 'boundless-b2', 'page': '/web/worldexchange/result.asp', 'pid': 1001, 'payloadHex': ''
            })
            self.assertEqual(res_gone['dataHex'], '0500')

            # 5. Mystery Gift Calendar bulk upload + date-window filtering + 6IV Ditto
            cal = json.loads(CALENDAR_JSON.read_text(encoding='utf-8'))
            bulk_res = _http_json(f'{base}/api/v1/gifts/bulk', {'gifts': cal['gifts'], 'replaceCalendar': True})
            self.assertTrue(bulk_res['ok'])
            self.assertEqual(bulk_res['count'], len(cal['gifts']))
            all_sched = _http_json(f'{base}/api/v1/gifts?game=boundless-b2&schedule=all')
            self.assertEqual(all_sched['schedule'], 'all')
            ditto_cards = [g for g in all_sched['gifts'] if g['id'] == 1037]
            self.assertEqual(len(ditto_cards), 1)
            self.assertTrue(ditto_cards[0]['perfectIvs'])
            self.assertEqual(ditto_cards[0]['language'], 1)
            # Upload one expired and one future gift and verify neither is returned by /gifts/next
            _http_json(f'{base}/api/v1/gifts', {
                'id': 1998, 'gameGroup': 'all', 'kind': 'item', 'title': 'Past Gift',
                'text': 'Past', 'item': 1, 'startsAt': '2020-01-01', 'endsAt': '2020-01-02',
            })
            _http_json(f'{base}/api/v1/gifts', {
                'id': 1999, 'gameGroup': 'all', 'kind': 'item', 'title': 'Far Future Gift',
                'text': 'Future', 'item': 1, 'startsAt': '2099-01-01', 'endsAt': '2099-01-02',
            })
            active_now = _http_json(f'{base}/api/v1/gifts?game=boundless-b2')
            active_ids = {g['id'] for g in active_now['gifts']}
            self.assertNotIn(1998, active_ids)
            self.assertNotIn(1999, active_ids)

            # 6. Native Dream Radar (CygnusSaveData 152-byte binary + CRC16 + XOR mask)
            dr_q = _http_json(f'{base}/api/v1/dreamradar/queue', {
                'game': 'boundless-b2',
                'trainerId': 42424,
                'label': 'Therian Expedition',
                'legends': ['tornadus', 'landorus'],
                'pokemon': [{'species': 137, 'form': 0, 'sex': 2}, {'species': 374, 'form': 0, 'sex': 2}],
                'items': [{'item': 44, 'quantity': 2}],
            })
            self.assertTrue(dr_q['ok'])
            seed = 0x13579BDF
            dr_next = _http_json(f'{base}/api/v1/dreamradar/next?game=boundless-b2&trainerId=42424&seed={seed}&receivedMask=0')
            self.assertTrue(dr_next['hasData'])
            self.assertEqual(dr_next['batchId'], dr_q['batchId'])
            raw_cyg = base64.b64decode(dr_next['cygnusB64'])
            self.assertEqual(len(raw_cyg), 0x98)
            state_v, seed_v, magic_v, rec_enc, hcrc = struct.unpack_from('<IIIIH', raw_cyg, 0)
            self.assertEqual(state_v, 0)
            self.assertEqual(seed_v, seed)
            self.assertEqual(magic_v, 0x43524746)
            self.assertEqual(hcrc, _crc16_ccitt(raw_cyg[0x00:0x10]))
            wcrc = struct.unpack_from('<H', raw_cyg, 0x94)[0]
            self.assertEqual(wcrc, _crc16_ccitt(raw_cyg[0x14:0x94]))
            mask = ((((seed * 0x5D588B656C078965) + 0x269EC3) >> 32) & 0xFFFFFFFF)
            words = [struct.unpack_from('<I', raw_cyg, 0x14 + i * 4)[0] ^ mask for i in range(32)]
            self.assertEqual(words[0], 0x80808080)  # Tornadus Therian
            self.assertEqual(words[1], 0x87643567)  # Landorus Therian
            self.assertEqual(words[8], (137 << 16) | 2)  # Porygon
            self.assertEqual(words[9], (374 << 16) | 2)  # Beldum
            self.assertEqual(words[14], (44 << 16) | 2)  # Sacred Ash x2
            self.assertEqual(words[31], 0)
            dr_ack = _http_json(f'{base}/api/v1/dreamradar/ack', {'batchId': dr_q['batchId'], 'trainerId': 42424})
            self.assertTrue(dr_ack['acked'])
            dr_after = _http_json(f'{base}/api/v1/dreamradar/next?game=boundless-b2&trainerId=42424&seed={seed}&receivedMask=5')
            self.assertFalse(dr_after['hasData'])

            # 7. Wi-Fi Battle Subway (0xA8C room download)
            bt_up = _http_json(f'{base}/api/v1/dpw/gts', {
                'game': 'boundless-b2', 'page': '/web/battletower/upload.asp', 'pid': 1001,
                'payloadHex': (bytes([0x55] * 0xF0) + bytes([0x01, 0x01, 0x07])).hex(),
            })
            self.assertEqual(bt_up['dataHex'], '0100')
            bt_rn = _http_json(f'{base}/api/v1/dpw/gts', {
                'game': 'boundless-b2', 'page': '/web/battletower/roomnum.asp', 'pid': 1001,
                'payloadHex': '01',
            })
            self.assertEqual(len(bytes.fromhex(bt_rn['dataHex'])), 2)
            bt_dl = _http_json(f'{base}/api/v1/dpw/gts', {
                'game': 'boundless-b2', 'page': '/web/battletower/download.asp', 'pid': 1001,
                'payloadHex': '0101',
            })
            self.assertEqual(len(bytes.fromhex(bt_dl['dataHex'])), 0xA8C)

            # 8. GDS Battle Videos + Musical Photos + Web Video Browser
            bv_payload = bytearray(0x200 + 0x104)
            struct.pack_into('<H', bv_payload, 0x80, 658)  # Shiny Greninja in video header
            bv_up = _http_json(f'{base}/api/v1/gds', {
                'game': 'boundless-b2', 'reqCode': 22000, 'pid': 1001,
                'payloadB64': base64.b64encode(bytes(bv_payload)).decode('ascii'),
            })
            self.assertTrue(bv_up['ok'])
            bv_list = _http_json(f'{base}/api/v1/gds/videos?game=boundless-b2')
            self.assertGreaterEqual(len(bv_list['videos']), 1)
            self.assertIn(658, bv_list['videos'][0]['species'])
            ms_payload = bytearray(0x230)
            struct.pack_into('<H', ms_payload, 0x84, 494)
            ms_up = _http_json(f'{base}/api/v1/gds', {
                'game': 'boundless-b2', 'reqCode': 21000, 'pid': 1001,
                'payloadB64': base64.b64encode(bytes(ms_payload)).decode('ascii'),
            })
            self.assertTrue(ms_up['ok'])

            # 9. PWT Download Tournament Pack
            pwt_raw = bytes([0x33] * 256)
            pwt_up = _http_json(f'{base}/api/v1/pwt', {
                'game': 'boundless-b2', 'packB64': base64.b64encode(pwt_raw).decode('ascii'),
            })
            self.assertTrue(pwt_up['ok'])
            pwt_dl = _http_json(f'{base}/api/v1/pwt/pack?game=boundless-b2')
            self.assertTrue(pwt_dl['found'])
            pwt_got = base64.b64decode(pwt_dl['dataB64'])
            self.assertEqual(len(pwt_got), 0xD8F4)
            self.assertEqual(pwt_got[:256], pwt_raw)
            self.assertEqual(struct.unpack_from('<I', pwt_got, 0xD8F0)[0], _crc16_ccitt(pwt_got[:-4]))

            # 10. Join Avenue Visitor Publish & Fetch
            ave_bytes = bytes([0x77] * 64)
            _http_json(f'{base}/api/v1/avenue/publish', {
                'game': 'boundless-b2', 'trainerId': 11111, 'name': 'Hilbert',
                'visitorB64': base64.b64encode(ave_bytes).decode('ascii'),
            })
            ave_res = _http_json(f'{base}/api/v1/avenue/visitors?game=boundless-b2&exclude=22222&limit=4')
            self.assertEqual(len(ave_res['visitors']), 1)
            self.assertEqual(base64.b64decode(ave_res['visitors'][0]['visitorB64']), ave_bytes)

            # 11. Shareable Profile & Token-Protected Cloud Save Backup
            prof_p = _http_json(f'{base}/api/v1/profile/publish', {
                'game': 'boundless-b2', 'profile': {'trainerName': 'Nate', 'stats': {'badges': 19, 'badgeTotal': 24}},
            })
            self.assertTrue(prof_p['ok'])
            ranks = _http_json(f'{base}/api/v1/leaderboards')
            row = next(row for row in ranks['entries'] if row['id'] == prof_p['id'])
            self.assertEqual((row['badges'], row['badgeTotal']), (19, 24))
            prof_g = _http_json(f'{base}/api/v1/profile/{prof_p["id"]}')
            self.assertEqual(prof_g['profile']['trainerName'], 'Nate')
            bk_p = _http_json(f'{base}/api/v1/backups/upload', {
                'game': 'boundless-b2', 'token': 'sec-tok-99',
                'dataB64': base64.b64encode(b'SAVEDATA123').decode('ascii'),
            })
            self.assertTrue(bk_p['ok'])
            bk_g = _http_json(f'{base}/api/v1/backups/{bk_p["id"]}', headers={'X-Backup-Token': 'sec-tok-99'})
            self.assertEqual(base64.b64decode(bk_g['dataB64']), b'SAVEDATA123')
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                _http_json(f'{base}/api/v1/backups/{bk_p["id"]}', headers={'X-Backup-Token': 'wrong'})
            self.assertEqual(ctx.exception.code, 401)
            ctx.exception.close()

            # 12. Memory Link (default profile + custom BW1 profile upload)
            ml_def = _http_json(f'{base}/api/v1/memorylink?game=boundless-b2&trainerId=7777')
            self.assertTrue(ml_def['found'])
            self.assertEqual(ml_def['memoriesMask'], 0xFFFF)
            ml_up = _http_json(f'{base}/api/v1/memorylink', {
                'game': 'boundless-b2', 'trainerId': 7777, 'trainerName': 'Hilda',
                'gender': 1, 'version': 20, 'starter': 2, 'memoriesMask': 255,
            })
            self.assertTrue(ml_up['ok'])
            ml_got = _http_json(f'{base}/api/v1/memorylink?game=boundless-b2&trainerId=7777')
            self.assertEqual(ml_got['trainerName'], 'Hilda')
            self.assertEqual(ml_got['starter'], 2)

            # 13. Game Sync (queue Dream World + upload C-Gear skin + RAP + Asset download)
            skin_bytes = bytes([0x42] * 64)
            gs_q = _http_json(f'{base}/api/v1/gamesync/queue', {
                'profileId': 7777, 'cgearSkinId': 7,
                'pokemon': [{'species': 133, 'moveId': 144, 'form': 0, 'sex': 0}],
            })
            self.assertTrue(gs_q['ok'])
            gs_up = _http_json(f'{base}/api/v1/gamesync/asset', {
                'kind': 'cgear', 'id': 7,
                'dataB64': base64.b64encode(skin_bytes).decode('ascii'),
            })
            self.assertTrue(gs_up['ok'])
            gs_rap = _http_json(f'{base}/api/v1/gamesync/rap', {
                'game': 'boundless-b2', 'requestType': 2, 'profileId': 7777, 'payloadB64': '',
            })
            self.assertTrue(gs_rap['ok'])
            self.assertEqual(gs_rap['httpStatus'], 200)
            rap_raw = base64.b64decode(gs_rap['dataB64'])
            self.assertEqual(rap_raw[0x80 + 0x58], 7)
            gs_a = _http_json(f'{base}/api/v1/gamesync/asset?game=boundless-b2&kind=cgear&id=7')
            self.assertTrue(gs_a['found'])
            self.assertEqual(base64.b64decode(gs_a['dataB64']), skin_bytes)

            # 14. Dream Radar per-trainer token lock
            dr_lock = _http_json(f'{base}/api/v1/dreamradar/lock', {
                'trainerId': 8888, 'token': 'dr-secret-42',
            })
            self.assertTrue(dr_lock['ok'])
            with self.assertRaises(urllib.error.HTTPError) as ctx2:
                _http_json(f'{base}/api/v1/dreamradar/queue', {
                    'game': 'boundless-b2', 'trainerId': 8888,
                    'pokemon': [{'species': 641, 'form': 1, 'level': 40}],
                })
            self.assertEqual(ctx2.exception.code, 401)
            ctx2.exception.close()
            dr_ok = _http_json(f'{base}/api/v1/dreamradar/queue', {
                'game': 'boundless-b2', 'trainerId': 8888,
                'pokemon': [{'species': 641, 'form': 1, 'level': 40}],
            }, headers={'X-DreamRadar-Token': 'dr-secret-42'})
            self.assertTrue(dr_ok['ok'])
        finally:
            proc.terminate()
            proc.wait(timeout=3.0)
            if proc.stdout:
                proc.stdout.close()
            if proc.stderr:
                proc.stderr.close()

    def test_boundless_battle_bond_greninja_and_species_resolution(self):
        # 1. Relay Rust builtin Gift 951 matches Battle Bond Greninja (NatDex 658, form 2, ability_type 0)
        rust_src = (ROOT / 'relay/src/lib.rs').read_text(encoding='utf-8')
        idx = rust_src.find('id: 951,')
        self.assertGreater(idx, 0)
        gift_block = rust_src[idx:idx + 650]
        self.assertIn('Battle Bond', gift_block)
        self.assertIn('species: 658,', gift_block)
        self.assertIn('form: 2,', gift_block)
        self.assertIn('ability_type: 0,', gift_block)

        # 2. Boundless OnlineExt_NationalDexToRomSpecies & OnlineExt_MaxSpecies host compile check
        bb2_src_dir = ROOT / 'compat/boundless-b2/src'
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            harness = tmp / 'bb2_online_test.c'
            harness.write_text(r'''
#include <assert.h>
#include <stdint.h>

extern uint16_t OnlineExt_MaxSpecies(void);
extern uint16_t OnlineExt_NationalDexToRomSpecies(uint16_t species);
extern uint16_t LiveSyncExt_RomSpeciesToNationalDex(uint16_t species);

int main(void)
{
    assert(OnlineExt_MaxSpecies() == 1085u);
    assert(OnlineExt_NationalDexToRomSpecies(1u) == 1u);
    assert(OnlineExt_NationalDexToRomSpecies(494u) == 494u);
    assert(OnlineExt_NationalDexToRomSpecies(649u) == 649u);
    /* Greninja (NatDex 658) -> Boundless internal 712 */
    assert(OnlineExt_NationalDexToRomSpecies(658u) == 712u);
    /* Hoopa (NatDex 720) -> Boundless internal 1065 */
    assert(OnlineExt_NationalDexToRomSpecies(720u) == 1065u);
    /* Pecharunt (NatDex 1025) -> Boundless internal 1085 */
    assert(OnlineExt_NationalDexToRomSpecies(1025u) == 1085u);

    /* Full 1:1 round-trip over all 376 Gen 6-9 species */
    for (uint16_t nat = 650u; nat <= 1025u; nat++) {
        uint16_t internal = OnlineExt_NationalDexToRomSpecies(nat);
        assert(internal >= 710u && internal <= 1085u);
        assert(LiveSyncExt_RomSpeciesToNationalDex(internal) == nat);
    }
    return 0;
}
''')
            # Provide minimal stubs for bb2_livesync.c's external LiveSync / ext-save calls
            stub = tmp / 'stub.c'
            stub.write_text(r'''
#include <stdint.h>
#include <stddef.h>
#include "bb2_ext_save.h"

#include "bb2_pml.h"
#include "bb2_nuzlocke.h"

uint32_t bb2_get_level_cap(uint32_t mask) { (void)mask; return 100; }
bool bb2_nuzlocke_clause(uint32_t idx) { (void)idx; return false; }
void NitroPort_LiveSyncEmitFlag(uint16_t id, uint8_t val) { (void)id; (void)val; }
void NitroPort_LiveSyncEmitWork(uint16_t id, uint16_t val) { (void)id; (void)val; }
const uint8_t *bb2_ext_get_dex_section(uint32_t section, uint16_t *out_len) { (void)section; if (out_len) *out_len = 0; return NULL; }
uint32_t bb2_ext_get_form_entries(uint16_t *s, uint32_t *n, uint32_t *sh, uint32_t m) { (void)s; (void)n; (void)sh; (void)m; return 0; }
const uint8_t *bb2_ext_get_tmhm_buf(uint8_t *out_len) { if (out_len) *out_len = 0; return NULL; }
const uint8_t *bb2_ext_get_evnt_buf(uint16_t *out_len) { if (out_len) *out_len = 0; return NULL; }
const uint8_t *bb2_ext_get_rgnv_buf(uint16_t *out_len) { if (out_len) *out_len = 0; return NULL; }
const uint8_t *bb2_ext_get_hvar_buf(uint16_t *out_len) { if (out_len) *out_len = 0; return NULL; }
const uint8_t *bb2_ext_get_rgnf_buf(uint16_t *out_len) { if (out_len) *out_len = 0; return NULL; }
uint32_t bb2_get_load_generation(void) { return 0; }
''')
            binary = tmp / 'bb2_online_test'
            subprocess.run(
                ['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                 f'-I{INC}', f'-I{bb2_src_dir}', f'-I{ROOT / "shared"}',
                 str(bb2_src_dir / 'bb2_species_ids.c'),
                 str(bb2_src_dir / 'bb2_online.c'),
                 str(bb2_src_dir / 'bb2_livesync.c'),
                 str(stub), str(harness), '-o', str(binary)],
                check=True,
            )
            subprocess.run([str(binary)], check=True)


if __name__ == '__main__':
    unittest.main()
