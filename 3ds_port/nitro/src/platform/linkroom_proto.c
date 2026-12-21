/*
 * Portable LinkRoom client protocol (URL parsing, RFC 6455 masked client frames,
 * compact JSON message formatting and zero-allocation parser).
 *
 * Host-compiled with -std=c99 -Wall -Wextra -Werror in tests/test_linkroom_proto.py.
 */
#include <nitro_port_linkroom.h>

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void safe_copy(char *dst, size_t cap, const char *src, size_t srcLen)
{
    size_t n;
    if (cap == 0) {
        return;
    }
    n = srcLen < cap - 1 ? srcLen : cap - 1;
    if (n > 0 && src != NULL) {
        memcpy(dst, src, n);
    }
    dst[n] = '\0';
}

int NitroLinkRoom_ParseUrl(const char *url, NitroLinkRoomUrl *out)
{
    const char *p;
    const char *hostEnd;
    const char *colon;
    const char *slash;

    if (url == NULL || out == NULL) {
        return -1;
    }
    memset(out, 0, sizeof(*out));

    if (strncmp(url, "wss://", 6) == 0) {
        out->isTls = 1;
        out->port = 443;
        p = url + 6;
    } else if (strncmp(url, "https://", 8) == 0) {
        out->isTls = 1;
        out->port = 443;
        p = url + 8;
    } else if (strncmp(url, "ws://", 5) == 0) {
        out->isTls = 0;
        out->port = 80;
        p = url + 5;
    } else if (strncmp(url, "http://", 7) == 0) {
        out->isTls = 0;
        out->port = 80;
        p = url + 7;
    } else {
        return -1;
    }

    slash = strchr(p, '/');
    hostEnd = slash != NULL ? slash : p + strlen(p);
    if (hostEnd == p) {
        return -1;
    }

    colon = NULL;
    {
        const char *q;
        for (q = p; q < hostEnd; q++) {
            if (*q == ':') {
                colon = q;
                break;
            }
        }
    }

    if (colon != NULL) {
        long portVal;
        char portBuf[12];
        size_t hostLen = (size_t)(colon - p);
        size_t portLen = (size_t)(hostEnd - (colon + 1));
        if (hostLen == 0 || hostLen >= sizeof(out->host) || portLen == 0 || portLen >= sizeof(portBuf)) {
            return -1;
        }
        safe_copy(out->host, sizeof(out->host), p, hostLen);
        safe_copy(portBuf, sizeof(portBuf), colon + 1, portLen);
        portVal = strtol(portBuf, NULL, 10);
        if (portVal <= 0 || portVal > 65535) {
            return -1;
        }
        out->port = (uint16_t)portVal;
    } else {
        size_t hostLen = (size_t)(hostEnd - p);
        if (hostLen == 0 || hostLen >= sizeof(out->host)) {
            return -1;
        }
        safe_copy(out->host, sizeof(out->host), p, hostLen);
    }

    if (slash != NULL) {
        size_t plen = strlen(slash);
        while (plen > 0 && slash[plen - 1] == '/') {
            plen--;
        }
        safe_copy(out->basePath, sizeof(out->basePath), slash, plen);
    }
    return 0;
}

int NitroLinkRoom_SanitizeCode(const char *raw, char out[NITRO_LINKROOM_CODE_MAX])
{
    size_t n = 0;
    const char *p;

    if (raw == NULL || out == NULL) {
        return -1;
    }
    p = raw;
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') {
        p++;
    }
    while (*p != '\0' && *p != ' ' && *p != '\t' && *p != '\r' && *p != '\n') {
        unsigned char c = (unsigned char)*p++;
        if (c >= 'a' && c <= 'z') {
            c = (unsigned char)(c - 'a' + 'A');
        }
        if (!((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '-')) {
            return -1;
        }
        if (n + 1 >= NITRO_LINKROOM_CODE_MAX || n >= 12) {
            return -1;
        }
        out[n++] = (char)c;
    }
    out[n] = '\0';
    return (n >= 3 && n <= 12) ? 0 : -1;
}

/* ---- JSON escape & formatting helpers ---- */

static size_t append_str_escaped(char *buf, size_t cap, size_t pos, const char *src)
{
    const char *p = src != NULL ? src : "";
    if (pos + 1 < cap) {
        buf[pos++] = '"';
    }
    while (*p != '\0' && pos + 2 < cap) {
        unsigned char c = (unsigned char)*p++;
        if (c == '"' || c == '\\') {
            if (pos + 3 >= cap) break;
            buf[pos++] = '\\';
            buf[pos++] = (char)c;
        } else if (c >= 0x20u && c < 0x7Fu) {
            buf[pos++] = (char)c;
        }
    }
    if (pos + 1 < cap) {
        buf[pos++] = '"';
    }
    if (cap > 0) {
        buf[pos < cap ? pos : cap - 1] = '\0';
    }
    return pos;
}

static size_t append_lit(char *buf, size_t cap, size_t pos, const char *lit)
{
    while (*lit != '\0' && pos + 1 < cap) {
        buf[pos++] = *lit++;
    }
    if (cap > 0) {
        buf[pos < cap ? pos : cap - 1] = '\0';
    }
    return pos;
}

static size_t append_follower_json(char *buf, size_t cap, size_t pos, const NitroLinkRoomLocalState *st)
{
    int n = snprintf(buf + pos, cap - pos,
                     ",\"follower\":{\"species\":%u,\"form\":%u,\"shiny\":%s",
                     (unsigned)st->followerSpecies, (unsigned)st->followerForm,
                     st->followerShiny ? "true" : "false");
    if (n > 0) {
        pos += (size_t)n < (cap - pos) ? (size_t)n : (cap - pos - 1);
    }
    if (st->followerHasPose) {
        n = snprintf(buf + pos, cap - pos,
                     ",\"x\":%ld,\"y\":%ld,\"z\":%ld,\"dir\":%u,\"moving\":%s",
                     (long)st->followerX, (long)st->followerY, (long)st->followerZ,
                     (unsigned)(st->followerDir & 3u), st->followerMoving ? "true" : "false");
        if (n > 0) {
            pos += (size_t)n < (cap - pos) ? (size_t)n : (cap - pos - 1);
        }
        if (st->followerJumpY != 0) {
            n = snprintf(buf + pos, cap - pos, ",\"jumpY\":%ld", (long)st->followerJumpY);
            if (n > 0) {
                pos += (size_t)n < (cap - pos) ? (size_t)n : (cap - pos - 1);
            }
        }
    }
    return append_lit(buf, cap, pos, "}");
}

size_t NitroLinkRoom_FormatJoinJson(char *buf, size_t cap, const NitroLinkRoomLocalState *st)
{
    size_t pos = 0;
    int n;

    if (buf == NULL || cap == 0 || st == NULL) {
        return 0;
    }
    pos = append_lit(buf, cap, pos, "{\"t\":\"join\",\"game\":");
    pos = append_str_escaped(buf, cap, pos, st->game[0] ? st->game : "black2");
    pos = append_lit(buf, cap, pos, ",\"name\":");
    pos = append_str_escaped(buf, cap, pos, st->name[0] ? st->name : "Player");
    n = snprintf(buf + pos, cap - pos,
                 ",\"gender\":%u,\"modelId\":%u,\"zoneId\":%u,\"x\":%ld,\"y\":%ld,\"z\":%ld,\"dir\":%u,\"drawStatus\":%u",
                 (unsigned)st->gender, (unsigned)st->modelId, (unsigned)st->zoneId,
                 (long)st->x, (long)st->y, (long)st->z, (unsigned)st->dir, (unsigned)st->drawStatus);
    if (n > 0) {
        pos += (size_t)n < (cap - pos) ? (size_t)n : (cap - pos - 1);
    }
    if (st->tsMs != 0u) {
        n = snprintf(buf + pos, cap - pos, ",\"ts\":%lu", (unsigned long)st->tsMs);
        if (n > 0) {
            pos += (size_t)n < (cap - pos) ? (size_t)n : (cap - pos - 1);
        }
    }
    if (st->hasFollower && st->followerSpecies != 0) {
        pos = append_follower_json(buf, cap, pos, st);
    }
    pos = append_lit(buf, cap, pos, "}");
    return pos;
}

size_t NitroLinkRoom_FormatPosJson(char *buf, size_t cap, const NitroLinkRoomLocalState *st)
{
    size_t pos = 0;
    int n;

    if (buf == NULL || cap == 0 || st == NULL) {
        return 0;
    }
    n = snprintf(buf, cap,
                 "{\"t\":\"pos\",\"zoneId\":%u,\"x\":%ld,\"y\":%ld,\"z\":%ld,\"dir\":%u,\"drawStatus\":%u,\"modelId\":%u",
                 (unsigned)st->zoneId, (long)st->x, (long)st->y, (long)st->z,
                 (unsigned)st->dir, (unsigned)st->drawStatus, (unsigned)st->modelId);
    if (n > 0) {
        pos = (size_t)n < cap ? (size_t)n : cap - 1;
    }
    if (st->tsMs != 0u) {
        n = snprintf(buf + pos, cap - pos, ",\"ts\":%lu", (unsigned long)st->tsMs);
        if (n > 0) {
            pos += (size_t)n < (cap - pos) ? (size_t)n : (cap - pos - 1);
        }
    }
    if (st->hasFollower && st->followerSpecies != 0) {
        pos = append_follower_json(buf, cap, pos, st);
    } else {
        pos = append_lit(buf, cap, pos, ",\"follower\":null");
    }
    pos = append_lit(buf, cap, pos, "}");
    return pos;
}

size_t NitroLinkRoom_FormatDirectJson(char *buf, size_t cap, uint8_t toPeer, const char *kind,
                                      const char *rawPayloadJson)
{
    size_t pos = 0;
    int n;

    if (buf == NULL || cap == 0 || kind == NULL) {
        return 0;
    }
    n = snprintf(buf, cap, "{\"t\":\"direct\",\"to\":%u,\"kind\":", (unsigned)toPeer);
    if (n > 0) {
        pos = (size_t)n < cap ? (size_t)n : cap - 1;
    }
    pos = append_str_escaped(buf, cap, pos, kind);
    pos = append_lit(buf, cap, pos, ",\"payload\":");
    pos = append_lit(buf, cap, pos, (rawPayloadJson != NULL && rawPayloadJson[0] != '\0') ? rawPayloadJson : "null");
    pos = append_lit(buf, cap, pos, "}");
    return pos;
}

size_t NitroLinkRoom_BuildClientFrame(uint8_t *out, size_t outCap, uint8_t opcode,
                                      const uint8_t *payload, size_t payloadLen, const uint8_t mask[4])
{
    size_t hdrLen;
    size_t i;

    if (out == NULL || mask == NULL || payloadLen > 65535u) {
        return 0;
    }
    hdrLen = (payloadLen < 126u ? 2u : 4u) + 4u;
    if (hdrLen + payloadLen > outCap) {
        return 0;
    }
    out[0] = (uint8_t)(0x80u | (opcode & 0x0Fu));
    if (payloadLen < 126u) {
        out[1] = (uint8_t)(0x80u | payloadLen);
        memcpy(out + 2, mask, 4);
    } else {
        out[1] = (uint8_t)(0x80u | 126u);
        out[2] = (uint8_t)((payloadLen >> 8) & 0xFFu);
        out[3] = (uint8_t)(payloadLen & 0xFFu);
        memcpy(out + 4, mask, 4);
    }
    for (i = 0; i < payloadLen; i++) {
        out[hdrLen + i] = (uint8_t)(payload[i] ^ mask[i & 3u]);
    }
    return hdrLen + payloadLen;
}

/* ---- Lightweight zero-malloc JSON field extractor ---- */

static const char *skip_ws(const char *p, const char *end)
{
    while (p < end && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) {
        p++;
    }
    return p;
}

static const char *skip_json_value(const char *p, const char *end)
{
    p = skip_ws(p, end);
    if (p >= end) return end;
    if (*p == '"') {
        p++;
        while (p < end) {
            if (*p == '\\' && p + 1 < end) {
                p += 2;
            } else if (*p == '"') {
                return p + 1;
            } else {
                p++;
            }
        }
        return end;
    }
    if (*p == '{' || *p == '[') {
        int depth = 0;
        int inStr = 0;
        while (p < end) {
            if (inStr) {
                if (*p == '\\' && p + 1 < end) {
                    p += 2;
                    continue;
                }
                if (*p == '"') inStr = 0;
            } else {
                if (*p == '"') inStr = 1;
                else if (*p == '{' || *p == '[') depth++;
                else if (*p == '}' || *p == ']') {
                    depth--;
                    if (depth == 0) return p + 1;
                }
            }
            p++;
        }
        return end;
    }
    while (p < end && *p != ',' && *p != '}' && *p != ']' && *p != ' ' && *p != '\t' && *p != '\r' && *p != '\n') {
        p++;
    }
    return p;
}

/* Finds direct top-level key inside JSON object [objStart, objEnd). Returns pointer to value start. */
static const char *find_key(const char *objStart, const char *objEnd, const char *key, const char **outValEnd)
{
    const char *p = skip_ws(objStart, objEnd);
    size_t keyLen = strlen(key);

    if (p >= objEnd || *p != '{') {
        return NULL;
    }
    p++;
    while (p < objEnd) {
        const char *kStart;
        const char *kEnd;
        const char *valStart;
        const char *valEnd;

        p = skip_ws(p, objEnd);
        if (p >= objEnd || *p == '}') {
            return NULL;
        }
        if (*p == ',') {
            p++;
            continue;
        }
        if (*p != '"') {
            return NULL;
        }
        kStart = p + 1;
        kEnd = skip_json_value(p, objEnd);
        if (kEnd <= kStart) {
            return NULL;
        }
        p = skip_ws(kEnd, objEnd);
        if (p >= objEnd || *p != ':') {
            return NULL;
        }
        valStart = skip_ws(p + 1, objEnd);
        valEnd = skip_json_value(valStart, objEnd);
        if ((size_t)((kEnd - 1) - kStart) == keyLen && memcmp(kStart, key, keyLen) == 0) {
            if (outValEnd != NULL) {
                *outValEnd = valEnd;
            }
            return valStart;
        }
        p = valEnd;
    }
    return NULL;
}

static int read_json_str(const char *objStart, const char *objEnd, const char *key, char *out, size_t cap)
{
    const char *ve = NULL;
    const char *vs = find_key(objStart, objEnd, key, &ve);
    size_t pos = 0;

    if (vs == NULL || vs >= ve || *vs != '"' || cap == 0) {
        return 0;
    }
    vs++;
    while (vs < ve - 1 && pos + 1 < cap) {
        if (*vs == '\\' && vs + 1 < ve - 1) {
            vs++;
        }
        out[pos++] = *vs++;
    }
    out[pos] = '\0';
    return 1;
}

static int read_json_i32(const char *objStart, const char *objEnd, const char *key, int32_t *out)
{
    const char *ve = NULL;
    const char *vs = find_key(objStart, objEnd, key, &ve);
    char num[24];
    char *ep = NULL;
    long v;

    if (vs == NULL || vs >= ve) {
        return 0;
    }
    if (*vs != '-' && !(*vs >= '0' && *vs <= '9')) {
        return 0;
    }
    safe_copy(num, sizeof(num), vs, (size_t)(ve - vs));
    v = strtol(num, &ep, 10);
    if (ep == num) {
        return 0;
    }
    *out = (int32_t)v;
    return 1;
}

static int read_json_bool(const char *objStart, const char *objEnd, const char *key, uint8_t *out)
{
    const char *ve = NULL;
    const char *vs = find_key(objStart, objEnd, key, &ve);

    if (vs == NULL || vs >= ve) {
        return 0;
    }
    if (ve - vs >= 4 && memcmp(vs, "true", 4) == 0) {
        *out = 1;
        return 1;
    }
    if (ve - vs >= 5 && memcmp(vs, "false", 5) == 0) {
        *out = 0;
        return 1;
    }
    return 0;
}

static void parse_follower_field(const char *objStart, const char *objEnd, NitroLinkRoomPeer *peer)
{
    const char *fe = NULL;
    const char *fs = find_key(objStart, objEnd, "follower", &fe);
    int32_t sp = 0, fm = 0, fx = 0, fy = 0, fz = 0, fdir = 0, fjump = 0;
    uint8_t sh = 0, mv = 0;

    if (fs == NULL) {
        return;
    }
    if (*fs != '{') {
        peer->hasFollower = 0;
        peer->followerSpecies = 0;
        peer->followerForm = 0;
        peer->followerShiny = 0;
        peer->followerHasPose = 0;
        peer->followerDir = 0;
        peer->followerMoving = 0;
        peer->followerX = 0;
        peer->followerY = 0;
        peer->followerZ = 0;
        peer->followerJumpY = 0;
        return;
    }
    if (read_json_i32(fs, fe, "species", &sp) && sp > 0) {
        peer->hasFollower = 1;
        peer->followerSpecies = (uint16_t)sp;
        peer->followerForm = read_json_i32(fs, fe, "form", &fm) ? (uint8_t)fm : 0;
        peer->followerShiny = read_json_bool(fs, fe, "shiny", &sh) ? sh : 0;
        if (read_json_i32(fs, fe, "x", &fx) && read_json_i32(fs, fe, "z", &fz)) {
            peer->followerHasPose = 1;
            peer->followerX = fx;
            peer->followerY = read_json_i32(fs, fe, "y", &fy) ? fy : peer->y;
            peer->followerZ = fz;
            peer->followerDir = read_json_i32(fs, fe, "dir", &fdir) ? (uint8_t)(fdir & 3) : peer->dir;
            peer->followerMoving = read_json_bool(fs, fe, "moving", &mv) ? mv : 0;
            peer->followerJumpY = read_json_i32(fs, fe, "jumpY", &fjump) ? fjump : 0;
        } else {
            peer->followerHasPose = 0;
            peer->followerJumpY = 0;
        }
    } else {
        peer->hasFollower = 0;
        peer->followerSpecies = 0;
        peer->followerHasPose = 0;
    }
}

static NitroLinkRoomPeer *find_or_alloc_peer(NitroLinkRoomPeer peers[NITRO_LINKROOM_MAX_PEERS], uint8_t id)
{
    uint32_t i;
    NitroLinkRoomPeer *freeSlot = NULL;

    for (i = 0; i < NITRO_LINKROOM_MAX_PEERS; i++) {
        if (peers[i].active && peers[i].id == id) {
            return &peers[i];
        }
        if (!peers[i].active && freeSlot == NULL) {
            freeSlot = &peers[i];
        }
    }
    if (freeSlot != NULL) {
        memset(freeSlot, 0, sizeof(*freeSlot));
        freeSlot->active = 1;
        freeSlot->id = id;
    }
    return freeSlot;
}

static void parse_peer_obj(const char *s, const char *e, NitroLinkRoomPeer peers[NITRO_LINKROOM_MAX_PEERS])
{
    int32_t id = 0, v = 0;
    NitroLinkRoomPeer *p;

    if (!read_json_i32(s, e, "id", &id) || id <= 0 || id > 255) {
        return;
    }
    p = find_or_alloc_peer(peers, (uint8_t)id);
    if (p == NULL) {
        return;
    }
    read_json_str(s, e, "name", p->name, sizeof(p->name));
    if (read_json_i32(s, e, "gender", &v)) p->gender = (uint8_t)v;
    if (read_json_i32(s, e, "modelId", &v)) p->modelId = (uint16_t)v;
    if (read_json_i32(s, e, "zoneId", &v)) p->zoneId = (uint16_t)v;
    if (read_json_i32(s, e, "x", &v)) p->x = v;
    if (read_json_i32(s, e, "y", &v)) p->y = v;
    if (read_json_i32(s, e, "z", &v)) p->z = v;
    if (read_json_i32(s, e, "dir", &v)) p->dir = (uint8_t)v;
    if (read_json_i32(s, e, "drawStatus", &v)) p->drawStatus = (uint16_t)v;
    if (read_json_i32(s, e, "ts", &v) && v >= 0) p->tsMs = (uint32_t)v;
    parse_follower_field(s, e, p);
    p->updateSeq++;
}

int NitroLinkRoom_ParseRoomCreateJson(const char *json, size_t len, char outCode[NITRO_LINKROOM_CODE_MAX])
{
    char raw[32];
    if (json == NULL || outCode == NULL) {
        return -1;
    }
    if (!read_json_str(json, json + len, "code", raw, sizeof(raw))) {
        return -1;
    }
    return NitroLinkRoom_SanitizeCode(raw, outCode);
}

int NitroLinkRoom_ParseServerMessage(const char *json, size_t len,
                                     NitroLinkRoomPeer peers[NITRO_LINKROOM_MAX_PEERS],
                                     uint8_t *ioPeerId, char ioCode[NITRO_LINKROOM_CODE_MAX],
                                     char outErr[48], NitroLinkRoomDirectCb directCb, void *directCtx)
{
    const char *end = json + len;
    char msgType[24];

    if (json == NULL || len < 2 || peers == NULL) {
        return 0;
    }
    if (!read_json_str(json, end, "t", msgType, sizeof(msgType))) {
        return 0;
    }

    if (strcmp(msgType, "welcome") == 0) {
        int32_t pid = 0;
        const char *ae = NULL;
        const char *as;
        memset(peers, 0, sizeof(NitroLinkRoomPeer) * NITRO_LINKROOM_MAX_PEERS);
        if (read_json_i32(json, end, "peerId", &pid) && ioPeerId != NULL) {
            *ioPeerId = (uint8_t)pid;
        }
        if (ioCode != NULL) {
            char rawCode[32];
            if (read_json_str(json, end, "code", rawCode, sizeof(rawCode))) {
                NitroLinkRoom_SanitizeCode(rawCode, ioCode);
            }
        }
        as = find_key(json, end, "peers", &ae);
        if (as != NULL && *as == '[') {
            const char *p = as + 1;
            while (p < ae) {
                p = skip_ws(p, ae);
                if (p >= ae || *p == ']') break;
                if (*p == ',') {
                    p++;
                    continue;
                }
                if (*p == '{') {
                    const char *oe = skip_json_value(p, ae);
                    parse_peer_obj(p, oe, peers);
                    p = oe;
                } else {
                    p = skip_json_value(p, ae);
                }
            }
        }
        return 1;
    }

    if (strcmp(msgType, "peer_join") == 0) {
        const char *pe = NULL;
        const char *ps = find_key(json, end, "peer", &pe);
        if (ps != NULL && *ps == '{') {
            parse_peer_obj(ps, pe, peers);
        }
        return 2;
    }

    if (strcmp(msgType, "peer_pos") == 0) {
        parse_peer_obj(json, end, peers);
        return 2;
    }

    if (strcmp(msgType, "peer_leave") == 0) {
        int32_t id = 0;
        uint32_t i;
        if (read_json_i32(json, end, "id", &id)) {
            for (i = 0; i < NITRO_LINKROOM_MAX_PEERS; i++) {
                if (peers[i].active && peers[i].id == (uint8_t)id) {
                    memset(&peers[i], 0, sizeof(peers[i]));
                }
            }
        }
        return 2;
    }

    if (strcmp(msgType, "direct") == 0) {
        int32_t from = 0;
        char kind[32];
        const char *pe = NULL;
        const char *ps;
        if (directCb != NULL && read_json_i32(json, end, "from", &from) &&
            read_json_str(json, end, "kind", kind, sizeof(kind))) {
            char payloadBuf[512];
            ps = find_key(json, end, "payload", &pe);
            if (ps != NULL && pe > ps) {
                safe_copy(payloadBuf, sizeof(payloadBuf), ps, (size_t)(pe - ps));
            } else {
                safe_copy(payloadBuf, sizeof(payloadBuf), "null", 4);
            }
            directCb(directCtx, (uint8_t)from, kind, payloadBuf);
        }
        return 3;
    }

    if (strcmp(msgType, "pong") == 0) {
        return 4;
    }

    if (strcmp(msgType, "error") == 0) {
        if (outErr != NULL) {
            if (!read_json_str(json, end, "message", outErr, 48)) {
                read_json_str(json, end, "code", outErr, 48);
            }
        }
        return -1;
    }

    return 0;
}
