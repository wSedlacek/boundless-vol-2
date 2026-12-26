/*
 * Portable LinkRoom & DWC v2 pure-binary protocol codec (URL parsing,
 * RFC 6455 masked client frames, zero-allocation little-endian binary wire frames).
 *
 * Host-compiled with -std=c99 -Wall -Wextra -Werror in tests/port/test_linkroom_proto.py.
 */
#include <nitro_port_linkroom.h>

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

/* ---- Little-endian integer & fixed-point quantization helpers ---- */

static void put_u16_le(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
}

static void put_u32_le(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
    p[2] = (uint8_t)((v >> 16) & 0xFFu);
    p[3] = (uint8_t)((v >> 24) & 0xFFu);
}

static void put_fx24_le(uint8_t *p, int32_t fx)
{
    uint32_t q = (uint32_t)(fx >> 8);
    p[0] = (uint8_t)(q & 0xFFu);
    p[1] = (uint8_t)((q >> 8) & 0xFFu);
    p[2] = (uint8_t)((q >> 16) & 0xFFu);
}

static void put_fx16_off_le(uint8_t *p, int32_t diffFx)
{
    int32_t q = diffFx >> 8;
    if (q < -32768) q = -32768;
    else if (q > 32767) q = 32767;
    put_u16_le(p, (uint16_t)(int16_t)q);
}

static uint16_t get_u16_le(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t get_u32_le(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static int32_t get_fx24_le(const uint8_t *p)
{
    uint32_t v = (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16);
    if (v & 0x00800000u) {
        v |= 0xFF000000u;
    }
    return (int32_t)(v << 8);
}

static int32_t get_fx16_off_le(const uint8_t *p)
{
    int16_t v = (int16_t)get_u16_le(p);
    return (int32_t)v << 8;
}

static void unwrap_ts16(NitroLinkRoomPeer *p, uint16_t ts16)
{
    if (p->tsMs == 0u) {
        p->tsMs = 0x00010000u | (uint32_t)ts16;
    } else {
        int16_t dt = (int16_t)(ts16 - (uint16_t)(p->tsMs & 0xFFFFu));
        p->tsMs = (uint32_t)((int32_t)p->tsMs + (int32_t)dt);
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
        freeSlot->active = 1u;
        freeSlot->id = id;
    }
    return freeSlot;
}

/* ---- Encoders ---- */

size_t NitroLinkRoom_EncodeJoinBin(uint8_t *out, size_t outCap, const NitroLinkRoomLocalState *st)
{
    const char *game;
    const char *name;
    size_t gameLen, nameLen, pos;
    uint8_t flags = 0u;
    size_t folBytes = 0u;

    if (out == NULL || st == NULL) {
        return 0;
    }
    game = st->game[0] ? st->game : "black2";
    name = st->name[0] ? st->name : "Player";
    gameLen = strlen(game);
    if (gameLen > 20u) gameLen = 20u;
    nameLen = strlen(name);
    if (nameLen > 16u) nameLen = 16u;

    if (st->hasFollower && st->followerSpecies != 0u) {
        flags |= NITRO_LR_META_FLAG_FOLLOWER;
        if (st->followerShiny) flags |= NITRO_LR_META_FLAG_FOL_SHINY;
        folBytes += 3u;
        if (st->followerHasPose) {
            flags |= NITRO_LR_META_FLAG_FOL_POSE;
            if (st->followerMoving) flags |= NITRO_LR_META_FLAG_FOL_MOVING;
            flags |= (uint8_t)(((st->followerDir & 3u) << NITRO_LR_META_FLAG_FOL_DIR_SHIFT) & NITRO_LR_META_FLAG_FOL_DIR_MASK);
            folBytes += 6u;
            if (st->followerJumpY != 0) {
                flags |= NITRO_LR_META_FLAG_FOL_JUMPY;
                folBytes += 2u;
            }
        }
    }

    if (outCap < 25u + gameLen + nameLen + folBytes) {
        return 0;
    }

    out[0] = NITRO_LR_BIN_MAGIC;
    out[1] = NITRO_LR_BIN_JOIN;
    out[2] = (uint8_t)NITRO_LINKROOM_PROTOCOL_VERSION;
    out[3] = st->gender;
    put_u16_le(out + 4, st->modelId);
    put_u16_le(out + 6, st->zoneId);
    put_u16_le(out + 8, st->drawStatus);
    out[10] = (uint8_t)(st->dir & 3u);
    out[11] = flags;
    put_u16_le(out + 12, (uint16_t)(st->tsMs & 0xFFFFu));
    put_fx24_le(out + 14, st->x);
    put_fx24_le(out + 17, st->y);
    put_fx24_le(out + 20, st->z);
    pos = 23u;

    out[pos++] = (uint8_t)gameLen;
    if (gameLen > 0u) {
        memcpy(out + pos, game, gameLen);
        pos += gameLen;
    }
    out[pos++] = (uint8_t)nameLen;
    if (nameLen > 0u) {
        memcpy(out + pos, name, nameLen);
        pos += nameLen;
    }

    if (flags & NITRO_LR_META_FLAG_FOLLOWER) {
        put_u16_le(out + pos, st->followerSpecies);
        out[pos + 2] = st->followerForm;
        pos += 3u;
        if (flags & NITRO_LR_META_FLAG_FOL_POSE) {
            put_fx16_off_le(out + pos, st->followerX - st->x);
            put_fx16_off_le(out + pos + 2, st->followerY - st->y);
            put_fx16_off_le(out + pos + 4, st->followerZ - st->z);
            pos += 6u;
            if (flags & NITRO_LR_META_FLAG_FOL_JUMPY) {
                put_fx16_off_le(out + pos, st->followerJumpY);
                pos += 2u;
            }
        }
    }
    return pos;
}

size_t NitroLinkRoom_EncodeMetaBin(uint8_t *out, size_t outCap, const NitroLinkRoomLocalState *st)
{
    uint8_t flags = 0u;
    if (out == NULL || st == NULL || outCap < 10u) {
        return 0;
    }
    if (st->hasFollower && st->followerSpecies != 0u) {
        flags |= NITRO_LR_META_FLAG_FOLLOWER;
        if (st->followerShiny) flags |= NITRO_LR_META_FLAG_FOL_SHINY;
    }
    out[0] = NITRO_LR_BIN_MAGIC;
    out[1] = NITRO_LR_BIN_PEER_META;
    out[2] = flags;
    put_u16_le(out + 3, st->zoneId);
    put_u16_le(out + 5, st->modelId);
    put_u16_le(out + 7, (flags & NITRO_LR_META_FLAG_FOLLOWER) ? st->followerSpecies : 0u);
    out[9] = (flags & NITRO_LR_META_FLAG_FOLLOWER) ? st->followerForm : 0u;
    return 10u;
}

size_t NitroLinkRoom_EncodePosDeltaBin(uint8_t *out, size_t outCap, const NitroLinkRoomLocalState *st,
                                       int includeY, int includeFollowerOffset, int reconcile)
{
    uint8_t flags = 0u;
    size_t need = 12u;
    size_t pos;

    if (out == NULL || st == NULL) {
        return 0;
    }
    if (st->drawStatus != 0u) {
        flags |= NITRO_LR_POS_FLAG_MOVING;
    }
    if (includeY) {
        flags |= NITRO_LR_POS_FLAG_HAS_Y;
        need += 3u;
    }
    if (reconcile) {
        flags |= NITRO_LR_POS_FLAG_RECONCILE;
    }
    if (includeFollowerOffset && st->hasFollower && st->followerHasPose && st->followerSpecies != 0u) {
        flags |= NITRO_LR_POS_FLAG_FOL_OFFSET;
        if (st->followerMoving) flags |= NITRO_LR_POS_FLAG_FOL_MOVING;
        flags |= (uint8_t)(((st->followerDir & 3u) << NITRO_LR_POS_FLAG_FOL_DIR_SHIFT) & NITRO_LR_POS_FLAG_FOL_DIR_MASK);
        need += includeY ? 6u : 4u;
        if (st->followerJumpY != 0) {
            flags |= NITRO_LR_POS_FLAG_FOL_JUMPY;
            need += 2u;
        }
    }
    if (outCap < need) {
        return 0;
    }

    out[0] = NITRO_LR_BIN_MAGIC;
    out[1] = NITRO_LR_BIN_POS_DELTA;
    out[2] = flags;
    out[3] = (uint8_t)((st->dir & 3u) | ((st->drawStatus & 0x3Fu) << 2));
    put_u16_le(out + 4, (uint16_t)(st->tsMs & 0xFFFFu));
    put_fx24_le(out + 6, st->x);
    put_fx24_le(out + 9, st->z);
    pos = 12u;

    if (flags & NITRO_LR_POS_FLAG_HAS_Y) {
        put_fx24_le(out + pos, st->y);
        pos += 3u;
    }
    if (flags & NITRO_LR_POS_FLAG_FOL_OFFSET) {
        put_fx16_off_le(out + pos, st->followerX - st->x);
        put_fx16_off_le(out + pos + 2, st->followerZ - st->z);
        pos += 4u;
        if (flags & NITRO_LR_POS_FLAG_HAS_Y) {
            put_fx16_off_le(out + pos, st->followerY - st->y);
            pos += 2u;
        }
        if (flags & NITRO_LR_POS_FLAG_FOL_JUMPY) {
            put_fx16_off_le(out + pos, st->followerJumpY);
            pos += 2u;
        }
    }
    return pos;
}

size_t NitroLinkRoom_EncodeDirectBin(uint8_t *out, size_t outCap, uint8_t toPeer,
                                     const char *kind, const uint8_t *payload, size_t payloadLen)
{
    size_t klen;
    if (out == NULL || kind == NULL || (payload == NULL && payloadLen > 0u)) {
        return 0;
    }
    klen = strlen(kind);
    if (klen > 31u) klen = 31u;
    if (4u + klen + payloadLen > outCap) {
        return 0;
    }
    out[0] = NITRO_LR_BIN_MAGIC;
    out[1] = NITRO_LR_BIN_DIRECT;
    out[2] = toPeer;
    out[3] = (uint8_t)klen;
    if (klen > 0u) memcpy(out + 4, kind, klen);
    if (payloadLen > 0u) memcpy(out + 4u + klen, payload, payloadLen);
    return 4u + klen + payloadLen;
}

size_t NitroLinkRoom_EncodeWmBeaconBin(uint8_t *out, size_t outCap, const uint8_t mac[6],
                                       uint32_t ggid, uint16_t tgid, uint16_t pSize, uint16_t cSize,
                                       uint8_t entry, const uint8_t *info, size_t infoLen)
{
    if (out == NULL || mac == NULL || (info == NULL && infoLen > 0u)) {
        return 0;
    }
    if (infoLen > NITRO_LR_WM_INFO_MAX) {
        infoLen = NITRO_LR_WM_INFO_MAX;
    }
    if (20u + infoLen > outCap) {
        return 0;
    }
    out[0] = NITRO_LR_BIN_MAGIC;
    out[1] = NITRO_LR_BIN_WM_BEACON;
    memcpy(out + 2, mac, 6);
    put_u32_le(out + 8, ggid);
    put_u16_le(out + 12, tgid);
    put_u16_le(out + 14, pSize);
    put_u16_le(out + 16, cSize);
    out[18] = entry ? 1u : 0u;
    out[19] = (uint8_t)infoLen;
    if (infoLen > 0u) {
        memcpy(out + 20, info, infoLen);
    }
    return 20u + infoLen;
}

size_t NitroLinkRoom_EncodeWmConnectBin(uint8_t *out, size_t outCap, uint8_t toPeer,
                                        const uint8_t mac[6], const uint8_t *ssid, size_t ssidLen)
{
    if (out == NULL || mac == NULL || (ssid == NULL && ssidLen > 0u)) {
        return 0;
    }
    if (ssidLen > NITRO_LR_WM_SSID_MAX) {
        ssidLen = NITRO_LR_WM_SSID_MAX;
    }
    if (10u + ssidLen > outCap) {
        return 0;
    }
    out[0] = NITRO_LR_BIN_MAGIC;
    out[1] = NITRO_LR_BIN_WM_CONNECT;
    out[2] = toPeer;
    memcpy(out + 3, mac, 6);
    out[9] = (uint8_t)ssidLen;
    if (ssidLen > 0u) {
        memcpy(out + 10, ssid, ssidLen);
    }
    return 10u + ssidLen;
}

size_t NitroLinkRoom_EncodeWmConnectAckBin(uint8_t *out, size_t outCap, uint8_t toPeer,
                                           uint8_t aid, uint8_t ok, uint16_t pSize, uint16_t cSize)
{
    if (out == NULL || outCap < 9u) {
        return 0;
    }
    out[0] = NITRO_LR_BIN_MAGIC;
    out[1] = NITRO_LR_BIN_WM_CONNECT_ACK;
    out[2] = toPeer;
    out[3] = aid;
    out[4] = ok ? 1u : 0u;
    put_u16_le(out + 5, pSize);
    put_u16_le(out + 7, cSize);
    return 9u;
}

size_t NitroLinkRoom_EncodeWmDisconnectBin(uint8_t *out, size_t outCap, uint8_t toPeer, uint8_t aid)
{
    if (out == NULL || outCap < 4u) {
        return 0;
    }
    out[0] = NITRO_LR_BIN_MAGIC;
    out[1] = NITRO_LR_BIN_WM_DISCONNECT;
    out[2] = toPeer;
    out[3] = aid;
    return 4u;
}

size_t NitroLinkRoom_EncodeWmMpBin(uint8_t *out, size_t outCap, uint8_t toPeer, uint8_t aid,
                                   uint16_t port, uint16_t seq, const uint8_t *payload, size_t payloadLen)
{
    if (out == NULL || (payload == NULL && payloadLen > 0u) || 8u + payloadLen > outCap) {
        return 0;
    }
    out[0] = NITRO_LR_BIN_MAGIC;
    out[1] = NITRO_LR_BIN_WM_MP;
    out[2] = toPeer;
    out[3] = aid;
    put_u16_le(out + 4, port);
    put_u16_le(out + 6, seq);
    if (payloadLen > 0u) {
        memcpy(out + 8, payload, payloadLen);
    }
    return 8u + payloadLen;
}

size_t NitroLinkRoom_EncodeIrcBin(uint8_t *out, size_t outCap, uint8_t toPeer,
                                  const uint8_t *payload, size_t payloadLen)
{
    if (out == NULL || (payload == NULL && payloadLen > 0u) || 4u + payloadLen > outCap) {
        return 0;
    }
    out[0] = NITRO_LR_BIN_MAGIC;
    out[1] = NITRO_LR_BIN_IRC;
    out[2] = toPeer;
    out[3] = 0u;
    if (payloadLen > 0u) {
        memcpy(out + 4, payload, payloadLen);
    }
    return 4u + payloadLen;
}

size_t NitroLinkRoom_EncodeDwcJoinBin(uint8_t *out, size_t outCap, int32_t pid,
                                      const char *game, const char *name)
{
    size_t glen, nlen, pos;
    if (out == NULL) {
        return 0;
    }
    if (game == NULL || !game[0]) game = "boundless-b2";
    if (name == NULL || !name[0]) name = "Player";
    glen = strlen(game);
    if (glen > 20u) glen = 20u;
    nlen = strlen(name);
    if (nlen > 16u) nlen = 16u;
    if (outCap < 8u + glen + nlen) {
        return 0;
    }
    out[0] = NITRO_LR_BIN_MAGIC;
    out[1] = NITRO_LR_BIN_DWC_JOIN;
    put_u32_le(out + 2, (uint32_t)pid);
    pos = 6u;
    out[pos++] = (uint8_t)glen;
    memcpy(out + pos, game, glen);
    pos += glen;
    out[pos++] = (uint8_t)nlen;
    memcpy(out + pos, name, nlen);
    pos += nlen;
    return pos;
}

size_t NitroLinkRoom_EncodeDwcPktBin(uint8_t *out, size_t outCap, uint8_t toAid, uint8_t reliable,
                                     const uint8_t *payload, size_t payloadLen)
{
    if (out == NULL || (payload == NULL && payloadLen > 0u) || 4u + payloadLen > outCap) {
        return 0;
    }
    out[0] = NITRO_LR_BIN_MAGIC;
    out[1] = NITRO_LR_BIN_DWC_PKT;
    out[2] = toAid;
    out[3] = reliable ? 1u : 0u;
    if (payloadLen > 0u) {
        memcpy(out + 4, payload, payloadLen);
    }
    return 4u + payloadLen;
}

/* ---- Decoders ---- */

int NitroLinkRoom_DecodeDwcMatchedBin(const uint8_t *data, size_t len, uint8_t *outSelfAid,
                                      uint8_t *outPeerAid, int *outIsServer, int32_t *outPeerPid)
{
    if (data == NULL || len < 11u || data[0] != NITRO_LR_BIN_MAGIC || data[1] != NITRO_LR_BIN_DWC_MATCHED) {
        return 0;
    }
    if (outSelfAid != NULL) *outSelfAid = data[2];
    if (outPeerAid != NULL) *outPeerAid = data[3];
    if (outIsServer != NULL) *outIsServer = data[4] ? 1 : 0;
    if (outPeerPid != NULL) *outPeerPid = (int32_t)get_u32_le(data + 6);
    return 1;
}

int NitroLinkRoom_DecodeDwcPktBin(const uint8_t *data, size_t len, uint8_t *outFromAid,
                                  uint8_t *outReliable, const uint8_t **outPayload, size_t *outPayloadLen)
{
    if (data == NULL || len < 4u || data[0] != NITRO_LR_BIN_MAGIC || data[1] != NITRO_LR_BIN_DWC_PKT) {
        return 0;
    }
    if (outFromAid != NULL) *outFromAid = data[2];
    if (outReliable != NULL) *outReliable = data[3];
    if (outPayload != NULL) *outPayload = data + 4;
    if (outPayloadLen != NULL) *outPayloadLen = len - 4u;
    return 1;
}

int NitroLinkRoom_DecodeWmMpBin(const uint8_t *data, size_t len, uint8_t *outFromPeer, uint8_t *outAid,
                                uint16_t *outPort, uint16_t *outSeq, const uint8_t **outPayload,
                                size_t *outPayloadLen)
{
    if (data == NULL || len < 8u || data[0] != NITRO_LR_BIN_MAGIC || data[1] != NITRO_LR_BIN_WM_MP) {
        return 0;
    }
    if (outFromPeer != NULL) *outFromPeer = data[2];
    if (outAid != NULL) *outAid = data[3];
    if (outPort != NULL) *outPort = get_u16_le(data + 4);
    if (outSeq != NULL) *outSeq = get_u16_le(data + 6);
    if (outPayload != NULL) *outPayload = data + 8;
    if (outPayloadLen != NULL) *outPayloadLen = len - 8u;
    return 1;
}

int NitroLinkRoom_DecodeIrcBin(const uint8_t *data, size_t len, uint8_t *outFromPeer,
                               const uint8_t **outPayload, size_t *outPayloadLen)
{
    if (data == NULL || len < 4u || data[0] != NITRO_LR_BIN_MAGIC || data[1] != NITRO_LR_BIN_IRC) {
        return 0;
    }
    if (outFromPeer != NULL) *outFromPeer = data[2];
    if (outPayload != NULL) *outPayload = data + 4;
    if (outPayloadLen != NULL) *outPayloadLen = len - 4u;
    return 1;
}

int NitroLinkRoom_DecodeWmEventBin(const uint8_t *data, size_t len, NitroLinkRoomWmEvent *out)
{
    if (data == NULL || out == NULL || len < 4u || data[0] != NITRO_LR_BIN_MAGIC) {
        return 0;
    }
    memset(out, 0, sizeof(*out));
    out->kind = data[1];
    out->fromPeer = data[2];
    switch (out->kind) {
    case NITRO_LR_BIN_WM_BEACON: {
        uint8_t infoLen;
        if (len < 21u) return 0;
        memcpy(out->mac, data + 3, 6);
        out->ggid = get_u32_le(data + 9);
        out->tgid = get_u16_le(data + 13);
        out->pSize = get_u16_le(data + 15);
        out->cSize = get_u16_le(data + 17);
        out->entry = data[19];
        infoLen = data[20];
        if (21u + (size_t)infoLen > len) return 0;
        if (infoLen > NITRO_LR_WM_INFO_MAX) infoLen = NITRO_LR_WM_INFO_MAX;
        out->dataLen = infoLen;
        if (infoLen > 0u) memcpy(out->data, data + 21, infoLen);
        return 1;
    }
    case NITRO_LR_BIN_WM_CONNECT: {
        uint8_t ssidLen;
        if (len < 10u) return 0;
        memcpy(out->mac, data + 3, 6);
        ssidLen = data[9];
        if (10u + (size_t)ssidLen > len) return 0;
        if (ssidLen > NITRO_LR_WM_SSID_MAX) ssidLen = NITRO_LR_WM_SSID_MAX;
        out->dataLen = ssidLen;
        if (ssidLen > 0u) memcpy(out->data, data + 10, ssidLen);
        return 1;
    }
    case NITRO_LR_BIN_WM_CONNECT_ACK:
        if (len < 9u) return 0;
        out->aid = data[3];
        out->ok = data[4];
        out->pSize = get_u16_le(data + 5);
        out->cSize = get_u16_le(data + 7);
        return 1;
    case NITRO_LR_BIN_WM_DISCONNECT:
        out->aid = data[3];
        return 1;
    default:
        return 0;
    }
}

static int decode_peer_record(const uint8_t *data, size_t len, size_t *ioPos,
                              NitroLinkRoomPeer peers[NITRO_LINKROOM_MAX_PEERS])
{
    size_t pos = *ioPos;
    uint8_t peerId, gender, dir, flags, nameLen;
    uint16_t modelId, zoneId, drawStatus, ts16;
    int32_t x, y, z;
    NitroLinkRoomPeer *p;

    if (pos + 22u > len) {
        return 0;
    }
    peerId = data[pos];
    gender = data[pos + 1];
    modelId = get_u16_le(data + pos + 2);
    zoneId = get_u16_le(data + pos + 4);
    drawStatus = get_u16_le(data + pos + 6);
    dir = (uint8_t)(data[pos + 8] & 3u);
    flags = data[pos + 9];
    ts16 = get_u16_le(data + pos + 10);
    x = get_fx24_le(data + pos + 12);
    y = get_fx24_le(data + pos + 15);
    z = get_fx24_le(data + pos + 18);
    nameLen = data[pos + 21];
    pos += 22u;
    if (pos + (size_t)nameLen > len) {
        return 0;
    }

    p = (peerId != 0u) ? find_or_alloc_peer(peers, peerId) : NULL;
    if (p != NULL) {
        p->gender = gender;
        if (modelId != 0u) p->modelId = modelId;
        p->zoneId = zoneId;
        p->drawStatus = drawStatus;
        p->moving = drawStatus != 0u ? 1u : 0u;
        p->reconcile = 1u;
        p->dir = dir;
        unwrap_ts16(p, ts16);
        p->x = x;
        p->y = y;
        p->z = z;
        if (nameLen > 0u) {
            safe_copy(p->name, sizeof(p->name), (const char *)(data + pos), nameLen);
        }
    }
    pos += nameLen;

    if (flags & NITRO_LR_META_FLAG_FOLLOWER) {
        uint16_t sp;
        uint8_t form;
        if (pos + 3u > len) return 0;
        sp = get_u16_le(data + pos);
        form = data[pos + 2];
        pos += 3u;
        if (p != NULL) {
            if (sp != 0u) {
                p->hasFollower = 1u;
                p->followerSpecies = sp;
                p->followerForm = form;
                p->followerShiny = (flags & NITRO_LR_META_FLAG_FOL_SHINY) ? 1u : 0u;
            } else {
                p->hasFollower = 0u;
                p->followerSpecies = 0u;
            }
        }
        if (flags & NITRO_LR_META_FLAG_FOL_POSE) {
            int32_t dfx, dfy, dfz, jy = 0;
            if (pos + 6u > len) return 0;
            dfx = get_fx16_off_le(data + pos);
            dfy = get_fx16_off_le(data + pos + 2);
            dfz = get_fx16_off_le(data + pos + 4);
            pos += 6u;
            if (flags & NITRO_LR_META_FLAG_FOL_JUMPY) {
                if (pos + 2u > len) return 0;
                jy = get_fx16_off_le(data + pos);
                pos += 2u;
            }
            if (p != NULL && p->hasFollower) {
                p->followerHasPose = 1u;
                p->followerX = p->x + dfx;
                p->followerY = p->y + dfy;
                p->followerZ = p->z + dfz;
                p->followerDir = (uint8_t)((flags & NITRO_LR_META_FLAG_FOL_DIR_MASK) >> NITRO_LR_META_FLAG_FOL_DIR_SHIFT);
                p->followerMoving = (flags & NITRO_LR_META_FLAG_FOL_MOVING) ? 1u : 0u;
                p->followerJumpY = jy;
            }
        } else if (p != NULL) {
            p->followerHasPose = 0u;
            p->followerMoving = 0u;
            p->followerJumpY = 0;
        }
    } else if (p != NULL) {
        p->hasFollower = 0u;
        p->followerSpecies = 0u;
        p->followerForm = 0u;
        p->followerShiny = 0u;
        p->followerHasPose = 0u;
        p->followerMoving = 0u;
        p->followerJumpY = 0;
    }

    if (p != NULL) {
        p->updateSeq++;
    }
    *ioPos = pos;
    return 1;
}

int NitroLinkRoom_DecodeServerFrame(const uint8_t *data, size_t len,
                                    NitroLinkRoomPeer peers[NITRO_LINKROOM_MAX_PEERS],
                                    uint8_t *ioPeerId, char ioCode[NITRO_LINKROOM_CODE_MAX],
                                    char outErr[48], NitroLinkRoomDirectCb directCb, void *directCtx)
{
    uint8_t kind;

    if (data == NULL || len < 2u || peers == NULL || data[0] != NITRO_LR_BIN_MAGIC) {
        return 0;
    }
    kind = data[1];

    switch (kind) {
    case NITRO_LR_BIN_WELCOME: {
        size_t pos = 5u;
        uint8_t codeLen, count, i;
        if (len < 6u) return 0;
        memset(peers, 0, sizeof(NitroLinkRoomPeer) * NITRO_LINKROOM_MAX_PEERS);
        if (ioPeerId != NULL) *ioPeerId = data[3];
        codeLen = data[4];
        if (pos + (size_t)codeLen + 1u > len) return 0;
        if (ioCode != NULL) {
            char rawCode[NITRO_LINKROOM_CODE_MAX];
            safe_copy(rawCode, sizeof(rawCode), (const char *)(data + pos), codeLen);
            if (NitroLinkRoom_SanitizeCode(rawCode, ioCode) != 0) {
                safe_copy(ioCode, NITRO_LINKROOM_CODE_MAX, rawCode, strlen(rawCode));
            }
        }
        pos += codeLen;
        count = data[pos++];
        for (i = 0; i < count; i++) {
            if (!decode_peer_record(data, len, &pos, peers)) break;
        }
        return 1;
    }

    case NITRO_LR_BIN_PEER_JOIN: {
        size_t pos = 2u;
        if (!decode_peer_record(data, len, &pos, peers)) return 0;
        return 2;
    }

    case NITRO_LR_BIN_ZONE_SNAPSHOT: {
        size_t pos = 3u;
        uint8_t count, i;
        if (len < 3u) return 0;
        count = data[2];
        for (i = 0; i < count; i++) {
            if (!decode_peer_record(data, len, &pos, peers)) break;
        }
        return 2;
    }

    case NITRO_LR_BIN_PEER_META: {
        NitroLinkRoomPeer *p;
        uint8_t peerId, flags;
        uint16_t zoneId, modelId, sp;
        if (len < 11u) return 0;
        peerId = data[2];
        if (peerId == 0u) return 0;
        p = find_or_alloc_peer(peers, peerId);
        if (p == NULL) return 0;
        flags = data[3];
        zoneId = get_u16_le(data + 4);
        modelId = get_u16_le(data + 6);
        sp = get_u16_le(data + 8);
        p->zoneId = zoneId;
        if (modelId != 0u) p->modelId = modelId;
        if ((flags & NITRO_LR_META_FLAG_FOLLOWER) && sp != 0u) {
            p->hasFollower = 1u;
            p->followerSpecies = sp;
            p->followerForm = data[10];
            p->followerShiny = (flags & NITRO_LR_META_FLAG_FOL_SHINY) ? 1u : 0u;
        } else {
            p->hasFollower = 0u;
            p->followerSpecies = 0u;
            p->followerForm = 0u;
            p->followerShiny = 0u;
            p->followerHasPose = 0u;
            p->followerMoving = 0u;
            p->followerJumpY = 0;
        }
        p->updateSeq++;
        return 2;
    }

    case NITRO_LR_BIN_PEER_POS_DELTA: {
        NitroLinkRoomPeer *p;
        uint8_t peerId, flags, dg;
        size_t pos = 13u;
        if (len < 13u) return 0;
        peerId = data[2];
        if (peerId == 0u) return 0;
        flags = data[3];
        dg = data[4];
        {
            size_t need = 13u;
            if (flags & NITRO_LR_POS_FLAG_HAS_Y) need += 3u;
            if (flags & NITRO_LR_POS_FLAG_FOL_OFFSET) {
                need += (flags & NITRO_LR_POS_FLAG_HAS_Y) ? 6u : 4u;
                if (flags & NITRO_LR_POS_FLAG_FOL_JUMPY) need += 2u;
            }
            if (len < need) return 0;
        }
        p = find_or_alloc_peer(peers, peerId);
        if (p == NULL) return 0;
        p->dir = (uint8_t)(dg & 3u);
        p->drawStatus = (uint16_t)((dg >> 2) & 0x3Fu);
        p->moving = (flags & NITRO_LR_POS_FLAG_MOVING) ? 1u : 0u;
        p->reconcile = (flags & NITRO_LR_POS_FLAG_RECONCILE) ? 1u : 0u;
        unwrap_ts16(p, get_u16_le(data + 5));
        p->x = get_fx24_le(data + 7);
        p->z = get_fx24_le(data + 10);
        if (flags & NITRO_LR_POS_FLAG_HAS_Y) {
            p->y = get_fx24_le(data + pos);
            pos += 3u;
        }
        if (flags & NITRO_LR_POS_FLAG_FOL_OFFSET) {
            int32_t dfx = get_fx16_off_le(data + pos);
            int32_t dfz = get_fx16_off_le(data + pos + 2);
            pos += 4u;
            p->followerHasPose = 1u;
            p->followerX = p->x + dfx;
            p->followerZ = p->z + dfz;
            if (flags & NITRO_LR_POS_FLAG_HAS_Y) {
                p->followerY = p->y + get_fx16_off_le(data + pos);
                pos += 2u;
            } else {
                p->followerY = p->y;
            }
            p->followerDir = (uint8_t)((flags & NITRO_LR_POS_FLAG_FOL_DIR_MASK) >> NITRO_LR_POS_FLAG_FOL_DIR_SHIFT);
            p->followerMoving = (flags & NITRO_LR_POS_FLAG_FOL_MOVING) ? 1u : 0u;
            p->followerJumpY = (flags & NITRO_LR_POS_FLAG_FOL_JUMPY) ? get_fx16_off_le(data + pos) : 0;
        } else {
            p->followerHasPose = 0u;
            p->followerJumpY = 0;
        }
        p->updateSeq++;
        return 2;
    }

    case NITRO_LR_BIN_PEER_LEAVE: {
        uint8_t id;
        uint32_t i;
        if (len < 3u) return 0;
        id = data[2];
        for (i = 0; i < NITRO_LINKROOM_MAX_PEERS; i++) {
            if (peers[i].active && peers[i].id == id) {
                memset(&peers[i], 0, sizeof(peers[i]));
            }
        }
        return 2;
    }

    case NITRO_LR_BIN_DIRECT: {
        uint8_t from, klen;
        if (len < 4u) return 0;
        from = data[2];
        klen = data[3];
        if (4u + (size_t)klen > len) return 0;
        if (directCb != NULL) {
            char kindBuf[32];
            char payloadBuf[512];
            safe_copy(kindBuf, sizeof(kindBuf), (const char *)(data + 4), klen);
            safe_copy(payloadBuf, sizeof(payloadBuf), (const char *)(data + 4u + klen), len - (4u + (size_t)klen));
            directCb(directCtx, from, kindBuf, payloadBuf);
        }
        return 3;
    }

    case NITRO_LR_BIN_PONG:
        return 4;

    case NITRO_LR_BIN_ERROR: {
        uint8_t mlen;
        if (len < 4u) return 0;
        mlen = data[3];
        if (4u + (size_t)mlen > len) mlen = (uint8_t)(len - 4u);
        if (outErr != NULL) {
            safe_copy(outErr, 48u, (const char *)(data + 4), mlen);
        }
        return -1;
    }

    default:
        return 0;
    }
}
