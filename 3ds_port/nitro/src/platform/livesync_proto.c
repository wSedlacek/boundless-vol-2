/*
 * Portable LiveSync protocol implementation (C99, zero OS/libctru dependencies):
 *   - RFC 6455 WebSocket handshake (SHA-1 + Base64) and frame encode/decode
 *   - RFC 6762 mDNS probe, conflict check, and A-record responder
 *   - Streaming JSON emitter for hello, snapshot, party, PC box, and gameplay events
 */

#include <ctype.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

#include <nitro_port_livesync.h>

/* ------------------------------------------------------------------ SHA-1 */

typedef struct Sha1Ctx {
    uint32_t h[5];
    uint64_t totalBits;
    uint8_t buf[64];
    size_t bufLen;
} Sha1Ctx;

static uint32_t rotl32(uint32_t v, unsigned n)
{
    return (v << n) | (v >> (32u - n));
}

static void sha1_block(Sha1Ctx *ctx, const uint8_t block[64])
{
    uint32_t w[80];
    uint32_t a, b, c, d, e;
    int i;

    for (i = 0; i < 16; i++) {
        w[i] = ((uint32_t)block[i * 4] << 24) | ((uint32_t)block[i * 4 + 1] << 16) |
               ((uint32_t)block[i * 4 + 2] << 8) | (uint32_t)block[i * 4 + 3];
    }
    for (i = 16; i < 80; i++) {
        w[i] = rotl32(w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16], 1);
    }

    a = ctx->h[0];
    b = ctx->h[1];
    c = ctx->h[2];
    d = ctx->h[3];
    e = ctx->h[4];

    for (i = 0; i < 80; i++) {
        uint32_t f, k, tmp;

        if (i < 20) {
            f = (b & c) | ((~b) & d);
            k = 0x5A827999u;
        } else if (i < 40) {
            f = b ^ c ^ d;
            k = 0x6ED9EBA1u;
        } else if (i < 60) {
            f = (b & c) | (b & d) | (c & d);
            k = 0x8F1BBCDCu;
        } else {
            f = b ^ c ^ d;
            k = 0xCA62C1D6u;
        }
        tmp = rotl32(a, 5) + f + e + k + w[i];
        e = d;
        d = c;
        c = rotl32(b, 30);
        b = a;
        a = tmp;
    }

    ctx->h[0] += a;
    ctx->h[1] += b;
    ctx->h[2] += c;
    ctx->h[3] += d;
    ctx->h[4] += e;
}

static void sha1_init(Sha1Ctx *ctx)
{
    ctx->h[0] = 0x67452301u;
    ctx->h[1] = 0xEFCDAB89u;
    ctx->h[2] = 0x98BADCFEu;
    ctx->h[3] = 0x10325476u;
    ctx->h[4] = 0xC3D2E1F0u;
    ctx->totalBits = 0;
    ctx->bufLen = 0;
}

static void sha1_update(Sha1Ctx *ctx, const uint8_t *data, size_t len)
{
    size_t i;

    for (i = 0; i < len; i++) {
        ctx->buf[ctx->bufLen++] = data[i];
        ctx->totalBits += 8;
        if (ctx->bufLen == 64) {
            sha1_block(ctx, ctx->buf);
            ctx->bufLen = 0;
        }
    }
}

static void sha1_final(Sha1Ctx *ctx, uint8_t digest[20])
{
    uint64_t bits = ctx->totalBits;
    uint8_t pad = 0x80;
    uint8_t zero = 0x00;
    uint8_t lenBytes[8];
    int i;

    sha1_update(ctx, &pad, 1);
    while (ctx->bufLen != 56) {
        sha1_update(ctx, &zero, 1);
    }
    for (i = 0; i < 8; i++) {
        lenBytes[i] = (uint8_t)(bits >> (56 - i * 8));
    }
    sha1_update(ctx, lenBytes, 8);

    for (i = 0; i < 5; i++) {
        digest[i * 4 + 0] = (uint8_t)(ctx->h[i] >> 24);
        digest[i * 4 + 1] = (uint8_t)(ctx->h[i] >> 16);
        digest[i * 4 + 2] = (uint8_t)(ctx->h[i] >> 8);
        digest[i * 4 + 3] = (uint8_t)(ctx->h[i]);
    }
}

static void base64_encode(const uint8_t *in, size_t len, char *out)
{
    static const char kB64[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    size_t i = 0, o = 0;

    while (i < len) {
        size_t avail = len - i;
        uint32_t a = in[i++];
        uint32_t b = avail > 1 ? in[i++] : 0;
        uint32_t c = avail > 2 ? in[i++] : 0;
        uint32_t triple = (a << 16) | (b << 8) | c;

        out[o++] = kB64[(triple >> 18) & 0x3Fu];
        out[o++] = kB64[(triple >> 12) & 0x3Fu];
        out[o++] = (avail > 1) ? kB64[(triple >> 6) & 0x3Fu] : '=';
        out[o++] = (avail > 2) ? kB64[triple & 0x3Fu] : '=';
    }
    out[o] = '\0';
}

/* ----------------------------------------------------- RFC 6455 WebSocket */

int NitroLiveSync_WsAcceptKey(const char *clientKey, char outAccept[32])
{
    static const char kGuid[] = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11";
    Sha1Ctx sha;
    uint8_t digest[20];
    size_t keyLen;

    if (clientKey == NULL || outAccept == NULL) {
        return -1;
    }
    while (*clientKey == ' ' || *clientKey == '\t') {
        clientKey++;
    }
    keyLen = strlen(clientKey);
    while (keyLen > 0 && (clientKey[keyLen - 1] == ' ' || clientKey[keyLen - 1] == '\t' ||
                          clientKey[keyLen - 1] == '\r' || clientKey[keyLen - 1] == '\n')) {
        keyLen--;
    }
    if (keyLen == 0 || keyLen > 128) {
        return -1;
    }

    sha1_init(&sha);
    sha1_update(&sha, (const uint8_t *)clientKey, keyLen);
    sha1_update(&sha, (const uint8_t *)kGuid, sizeof(kGuid) - 1);
    sha1_final(&sha, digest);
    base64_encode(digest, sizeof(digest), outAccept);
    return 0;
}

size_t NitroLiveSync_WsFrameHeader(uint8_t *out, uint8_t fin, uint8_t opcode, size_t payloadLen)
{
    out[0] = (uint8_t)((fin ? 0x80u : 0x00u) | (opcode & 0x0Fu));
    if (payloadLen < 126u) {
        out[1] = (uint8_t)payloadLen;
        return 2;
    }
    if (payloadLen <= 0xFFFFu) {
        out[1] = 126u;
        out[2] = (uint8_t)(payloadLen >> 8);
        out[3] = (uint8_t)(payloadLen & 0xFFu);
        return 4;
    }
    out[1] = 127u;
    out[2] = 0;
    out[3] = 0;
    out[4] = 0;
    out[5] = 0;
    out[6] = (uint8_t)((payloadLen >> 24) & 0xFFu);
    out[7] = (uint8_t)((payloadLen >> 16) & 0xFFu);
    out[8] = (uint8_t)((payloadLen >> 8) & 0xFFu);
    out[9] = (uint8_t)(payloadLen & 0xFFu);
    return 10;
}

int NitroLiveSync_WsParseFrame(const uint8_t *buf, size_t len, uint8_t *outFin, uint8_t *outOpcode,
                               const uint8_t **outPayload, size_t *outPayloadLen, uint8_t outMask[4],
                               size_t *outConsumed)
{
    uint8_t b0, b1;
    int masked;
    size_t pos = 2;
    uint64_t plen;

    if (len < 2) {
        return 0; /* need more bytes */
    }
    b0 = buf[0];
    b1 = buf[1];
    masked = (b1 & 0x80u) != 0;
    plen = (uint64_t)(b1 & 0x7Fu);

    if (plen == 126u) {
        if (len < pos + 2) {
            return 0;
        }
        plen = ((uint64_t)buf[pos] << 8) | (uint64_t)buf[pos + 1];
        pos += 2;
    } else if (plen == 127u) {
        int i;
        if (len < pos + 8) {
            return 0;
        }
        plen = 0;
        for (i = 0; i < 8; i++) {
            plen = (plen << 8) | buf[pos + (size_t)i];
        }
        pos += 8;
        if (plen > 65536u) {
            return -1; /* reject oversized client frames */
        }
    }

    if (masked) {
        if (len < pos + 4) {
            return 0;
        }
        if (outMask != NULL) {
            memcpy(outMask, buf + pos, 4);
        }
        pos += 4;
    } else if (outMask != NULL) {
        memset(outMask, 0, 4);
    }

    if (len < pos + (size_t)plen) {
        return 0; /* incomplete payload */
    }

    if (outFin != NULL) {
        *outFin = (uint8_t)((b0 & 0x80u) ? 1 : 0);
    }
    if (outOpcode != NULL) {
        *outOpcode = (uint8_t)(b0 & 0x0Fu);
    }
    if (outPayload != NULL) {
        *outPayload = buf + pos;
    }
    if (outPayloadLen != NULL) {
        *outPayloadLen = (size_t)plen;
    }
    if (outConsumed != NULL) {
        *outConsumed = pos + (size_t)plen;
    }
    return 1;
}

void NitroLiveSync_WsUnmask(uint8_t *data, size_t len, const uint8_t mask[4])
{
    size_t i;

    for (i = 0; i < len; i++) {
        data[i] ^= mask[i & 3u];
    }
}

/* ---------------------------------------------------------- RFC 6762 mDNS */

static void mdns_put16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)(v >> 8);
    p[1] = (uint8_t)(v & 0xFFu);
}

static uint16_t mdns_get16(const uint8_t *p)
{
    return (uint16_t)(((uint16_t)p[0] << 8) | p[1]);
}

static size_t mdns_write_name(uint8_t *out, size_t outSize, const char *name)
{
    size_t used = 0;
    const char *p = name;

    while (*p != '\0') {
        const char *dot = strchr(p, '.');
        size_t len = dot != NULL ? (size_t)(dot - p) : strlen(p);

        if (len == 0 || len > 63 || used + 1 + len + 1 > outSize) {
            return 0;
        }
        out[used++] = (uint8_t)len;
        memcpy(out + used, p, len);
        used += len;
        p += len;
        if (*p == '.') {
            p++;
        }
    }
    if (used + 1 > outSize) {
        return 0;
    }
    out[used++] = 0;
    return used;
}

static size_t mdns_read_name(const uint8_t *pkt, size_t size, size_t at, char *out, size_t outSize)
{
    size_t used = 0;
    size_t end = 0;
    unsigned jumps = 0;

    if (outSize == 0) {
        return 0;
    }
    out[0] = '\0';

    while (at < size) {
        uint8_t len = pkt[at];

        if (len == 0) {
            return end != 0 ? end : at + 1;
        }
        if ((len & 0xC0u) == 0xC0u) {
            if (at + 1 >= size || ++jumps > 8) {
                return 0;
            }
            if (end == 0) {
                end = at + 2;
            }
            at = (size_t)(((len & 0x3Fu) << 8) | pkt[at + 1]);
            continue;
        }
        if (at + 1 + len > size || used + len + 2 > outSize) {
            return 0;
        }
        if (used > 0) {
            out[used++] = '.';
        }
        {
            uint8_t i;
            for (i = 0; i < len; i++) {
                out[used++] = (char)tolower((unsigned char)pkt[at + 1 + i]);
            }
        }
        out[used] = '\0';
        at += 1u + len;
    }
    return 0;
}

static int ascii_strcasecmp(const char *a, const char *b)
{
    while (*a != '\0' && *b != '\0') {
        int ca = tolower((unsigned char)*a++);
        int cb = tolower((unsigned char)*b++);
        if (ca != cb) {
            return ca - cb;
        }
    }
    return tolower((unsigned char)*a) - tolower((unsigned char)*b);
}

size_t NitroLiveSync_MdnsBuildProbe(uint8_t *out, size_t outSize, const char *name)
{
    size_t nlen;

    if (out == NULL || name == NULL || outSize < 32) {
        return 0;
    }
    memset(out, 0, 12);
    mdns_put16(out + 4, 1); /* QDCOUNT = 1 */
    nlen = mdns_write_name(out + 12, outSize - 16, name);
    if (nlen == 0) {
        return 0;
    }
    mdns_put16(out + 12 + nlen, 255);    /* QTYPE = ANY */
    mdns_put16(out + 12 + nlen + 2, 0x8001u); /* QCLASS = IN + QU */
    return 12 + nlen + 4;
}

size_t NitroLiveSync_MdnsBuildAnswer(uint8_t *out, size_t outSize, const char *name,
                                     uint32_t ipHostOrder, uint16_t queryId, int legacy)
{
    size_t used = 12;
    size_t nlen;
    uint32_t ttl = legacy ? 10u : 120u;

    if (out == NULL || name == NULL || outSize < 64) {
        return 0;
    }
    memset(out, 0, 12);
    mdns_put16(out + 0, legacy ? queryId : 0);
    mdns_put16(out + 2, 0x8400u); /* QR=1, AA=1 */
    mdns_put16(out + 4, legacy ? 1u : 0u);
    mdns_put16(out + 6, 1u); /* ANCOUNT = 1 */

    if (legacy) {
        nlen = mdns_write_name(out + used, outSize - used, name);
        if (nlen == 0 || used + nlen + 4 > outSize) {
            return 0;
        }
        used += nlen;
        mdns_put16(out + used, 1u); /* A */
        mdns_put16(out + used + 2, 1u); /* IN */
        used += 4;
    }

    nlen = mdns_write_name(out + used, outSize - used, name);
    if (nlen == 0 || used + nlen + 14 > outSize) {
        return 0;
    }
    used += nlen;
    mdns_put16(out + used, 1u); /* TYPE = A */
    mdns_put16(out + used + 2, legacy ? 1u : 0x8001u); /* IN (+ cache-flush) */
    out[used + 4] = (uint8_t)(ttl >> 24);
    out[used + 5] = (uint8_t)(ttl >> 16);
    out[used + 6] = (uint8_t)(ttl >> 8);
    out[used + 7] = (uint8_t)(ttl & 0xFFu);
    mdns_put16(out + used + 8, 4u); /* RDLENGTH = 4 */
    out[used + 10] = (uint8_t)(ipHostOrder >> 24);
    out[used + 11] = (uint8_t)((ipHostOrder >> 16) & 0xFFu);
    out[used + 12] = (uint8_t)((ipHostOrder >> 8) & 0xFFu);
    out[used + 13] = (uint8_t)(ipHostOrder & 0xFFu);
    return used + 14;
}

int NitroLiveSync_MdnsHandleQuery(const uint8_t *pkt, size_t len, const char *ourName,
                                  uint32_t ipHostOrder, int legacy, uint8_t *outReply,
                                  size_t outReplySize, size_t *outReplyLen, int *outUnicast)
{
    uint16_t id, flags, qcount, q;
    size_t at = 12;
    char qname[128];

    if (pkt == NULL || len < 12 || ourName == NULL || outReply == NULL || outReplyLen == NULL) {
        return 0;
    }
    id = mdns_get16(pkt);
    flags = mdns_get16(pkt + 2);
    if (flags & 0x8000u) {
        return 0; /* response, not a query */
    }
    qcount = mdns_get16(pkt + 4);
    for (q = 0; q < qcount; q++) {
        uint16_t qtype, qclass;

        at = mdns_read_name(pkt, len, at, qname, sizeof(qname));
        if (at == 0 || at + 4 > len) {
            return 0;
        }
        qtype = mdns_get16(pkt + at);
        qclass = mdns_get16(pkt + at + 2);
        at += 4;

        if ((qtype != 1u && qtype != 255u) || (qclass & 0x7FFFu) != 1u) {
            continue;
        }
        if (ascii_strcasecmp(qname, ourName) == 0) {
            size_t rlen = NitroLiveSync_MdnsBuildAnswer(outReply, outReplySize, ourName, ipHostOrder, id, legacy);
            if (rlen == 0) {
                return 0;
            }
            *outReplyLen = rlen;
            if (outUnicast != NULL) {
                *outUnicast = (legacy || ((qclass & 0x8000u) != 0)) ? 1 : 0;
            }
            return 1;
        }
    }
    return 0;
}

int NitroLiveSync_MdnsCheckConflict(const uint8_t *pkt, size_t len, const char *probingName)
{
    uint16_t flags, qcount, acount, i;
    size_t at = 12;
    char name[128];

    if (pkt == NULL || len < 12 || probingName == NULL) {
        return 0;
    }
    flags = mdns_get16(pkt + 2);
    if ((flags & 0x8000u) == 0) {
        return 0; /* query, not a response */
    }
    qcount = mdns_get16(pkt + 4);
    acount = mdns_get16(pkt + 6);
    for (i = 0; i < qcount; i++) {
        at = mdns_read_name(pkt, len, at, name, sizeof(name));
        if (at == 0 || at + 4 > len) {
            return 0;
        }
        at += 4;
    }
    for (i = 0; i < acount; i++) {
        uint16_t rdlen;

        at = mdns_read_name(pkt, len, at, name, sizeof(name));
        if (at == 0 || at + 10 > len) {
            return 0;
        }
        if (ascii_strcasecmp(name, probingName) == 0) {
            return 1;
        }
        rdlen = mdns_get16(pkt + at + 8);
        at += 10u + rdlen;
    }
    return 0;
}

/* --------------------------------------------- Streaming Binary v4 (B2L) */

typedef struct BinStream {
    NitroLiveSyncWriteFn write;
    void *ctx;
    uint8_t buf[256];
    size_t used;
    int err;
} BinStream;

static void bs_flush(BinStream *b)
{
    if (b->err != 0 || b->used == 0) {
        return;
    }
    if (b->write(b->ctx, (const char *)b->buf, b->used) != 0) {
        b->err = -1;
    }
    b->used = 0;
}

static void bs_bytes(BinStream *b, const void *src, size_t len)
{
    const uint8_t *p = (const uint8_t *)src;
    if (b->err != 0 || len == 0) {
        return;
    }
    if (len >= sizeof(b->buf)) {
        bs_flush(b);
        if (b->err == 0 && b->write(b->ctx, (const char *)p, len) != 0) {
            b->err = -1;
        }
        return;
    }
    if (b->used + len > sizeof(b->buf)) {
        bs_flush(b);
        if (b->err != 0) return;
    }
    memcpy(b->buf + b->used, p, len);
    b->used += len;
}

static void bs_u8(BinStream *b, uint8_t v) { bs_bytes(b, &v, 1); }
static void bs_i8(BinStream *b, int8_t v)  { bs_u8(b, (uint8_t)v); }

static void bs_u16(BinStream *b, uint16_t v)
{
    uint8_t t[2];
    t[0] = (uint8_t)(v & 0xFFu);
    t[1] = (uint8_t)((v >> 8) & 0xFFu);
    bs_bytes(b, t, 2);
}

static void bs_i16(BinStream *b, int16_t v) { bs_u16(b, (uint16_t)v); }

static void bs_u32(BinStream *b, uint32_t v)
{
    uint8_t t[4];
    t[0] = (uint8_t)(v & 0xFFu);
    t[1] = (uint8_t)((v >> 8) & 0xFFu);
    t[2] = (uint8_t)((v >> 16) & 0xFFu);
    t[3] = (uint8_t)((v >> 24) & 0xFFu);
    bs_bytes(b, t, 4);
}

static void bs_i32(BinStream *b, int32_t v) { bs_u32(b, (uint32_t)v); }

static void bs_u64(BinStream *b, uint64_t v)
{
    uint8_t t[8];
    t[0] = (uint8_t)(v & 0xFFu);
    t[1] = (uint8_t)((v >> 8) & 0xFFu);
    t[2] = (uint8_t)((v >> 16) & 0xFFu);
    t[3] = (uint8_t)((v >> 24) & 0xFFu);
    t[4] = (uint8_t)((v >> 32) & 0xFFu);
    t[5] = (uint8_t)((v >> 40) & 0xFFu);
    t[6] = (uint8_t)((v >> 48) & 0xFFu);
    t[7] = (uint8_t)((v >> 56) & 0xFFu);
    bs_bytes(b, t, 8);
}

static void bs_str8(BinStream *b, const char *s)
{
    size_t n = s != NULL ? strlen(s) : 0;
    if (n > 255u) n = 255u;
    bs_u8(b, (uint8_t)n);
    if (n > 0) bs_bytes(b, s, n);
}

static void bs_header(BinStream *b, uint8_t msgType, uint32_t seq, uint32_t sessionId)
{
    uint8_t hdr[NITRO_LS_BIN_HDR_SIZE];
    hdr[0] = NITRO_LS_BIN_MAGIC_0;
    hdr[1] = NITRO_LS_BIN_MAGIC_1;
    hdr[2] = msgType;
    hdr[3] = NITRO_LS_BIN_VERSION;
    hdr[4] = (uint8_t)(seq & 0xFFu);
    hdr[5] = (uint8_t)((seq >> 8) & 0xFFu);
    hdr[6] = (uint8_t)((seq >> 16) & 0xFFu);
    hdr[7] = (uint8_t)((seq >> 24) & 0xFFu);
    hdr[8] = (uint8_t)(sessionId & 0xFFu);
    hdr[9] = (uint8_t)((sessionId >> 8) & 0xFFu);
    hdr[10] = (uint8_t)((sessionId >> 16) & 0xFFu);
    hdr[11] = (uint8_t)((sessionId >> 24) & 0xFFu);
    bs_bytes(b, hdr, sizeof(hdr));
}

static uint8_t move_list_len(const uint16_t moves[4])
{
    uint8_t n = 4;
    while (n > 0 && moves[n - 1] == 0) {
        n--;
    }
    return n;
}

static int any_u8_nonzero(const uint8_t *arr, size_t n)
{
    size_t i;
    for (i = 0; i < n; i++) {
        if (arr[i] != 0) return 1;
    }
    return 0;
}

static int any_u16_nonzero(const uint16_t *arr, size_t n)
{
    size_t i;
    for (i = 0; i < n; i++) {
        if (arr[i] != 0) return 1;
    }
    return 0;
}

static int any_i8_nonzero(const int8_t *arr, size_t n)
{
    size_t i;
    for (i = 0; i < n; i++) {
        if (arr[i] != 0) return 1;
    }
    return 0;
}

static void bs_mon(BinStream *b, const NitroLiveSyncMon *m, int includeHp)
{
    uint8_t mvLen = move_list_len(m->moves);
    int hasEvs = any_u8_nonzero(m->evs, 6);
    int hasMeta = (m->exp != 0 || m->pid != 0 || m->heldItem != 0 || m->ball != 0 ||
                   m->friendship != 0 || m->pokerus != 0 || m->metLocation != 0 ||
                   m->status != 0 || m->companionSteps != 0 || m->markings != 0);
    uint8_t flags = (uint8_t)(
        (m->shiny ? 1u : 0u) |
        ((m->egg ? 1u : 0u) << 1) |
        ((m->fateful ? 1u : 0u) << 2) |
        ((m->hiddenAbility ? 1u : 0u) << 3) |
        ((includeHp ? 1u : 0u) << 4) |
        ((hasEvs ? 1u : 0u) << 5) |
        ((mvLen > 0 ? 1u : 0u) << 6) |
        ((hasMeta ? 1u : 0u) << 7));
    uint8_t i;

    bs_u8(b, m->slot);
    bs_u16(b, m->species);
    bs_u8(b, m->form);
    bs_u8(b, m->gender);
    bs_u8(b, m->level);
    bs_u16(b, m->ability);
    bs_u8(b, m->nature);
    bs_u8(b, flags);
    if (includeHp) {
        bs_u16(b, m->hp);
        bs_u16(b, m->maxHp);
    }
    if (hasMeta) {
        bs_u32(b, m->exp);
        bs_u32(b, m->pid);
        bs_u16(b, m->heldItem);
        bs_u16(b, m->metLocation);
        bs_u16(b, m->companionSteps);
        bs_u8(b, m->status);
        bs_u8(b, m->ball);
        bs_u8(b, m->friendship);
        bs_u8(b, m->pokerus);
        bs_u8(b, m->markings);
    }
    bs_bytes(b, m->ivs, 6);
    if (hasEvs) {
        bs_bytes(b, m->evs, 6);
    }
    if (mvLen > 0) {
        bs_u8(b, mvLen);
        for (i = 0; i < mvLen; i++) bs_u16(b, m->moves[i]);
        bs_bytes(b, m->pp, mvLen);
    }
    bs_str8(b, m->nickname);
    bs_str8(b, m->otName);
}

static void bs_battle_mon(BinStream *b, const NitroLiveSyncBattleMon *m)
{
    uint8_t mvLen = move_list_len(m->moves);
    int hasStats = any_u16_nonzero(m->stats, 5);
    int hasStages = any_i8_nonzero(m->stages, 7);
    int hasMaxPp = mvLen > 0 && any_u8_nonzero(m->maxPp, mvLen);
    int hasEvs = any_u8_nonzero(m->evs, 6);
    int hasExtra = (m->ball != 0 || m->pid != 0 || m->exp != 0 ||
                    m->friendship != 0 || m->pokerus != 0 || m->metLocation != 0);
    uint8_t bmFlags = (uint8_t)(
        (hasStats ? 1u : 0u) |
        ((hasStages ? 1u : 0u) << 1) |
        ((mvLen > 0 ? 1u : 0u) << 2) |
        ((hasMaxPp ? 1u : 0u) << 3) |
        ((hasEvs ? 1u : 0u) << 4) |
        ((hasExtra ? 1u : 0u) << 5));
    uint8_t i;

    bs_u8(b, m->slot);
    bs_i8(b, m->activeSlot);
    bs_u16(b, m->species);
    bs_u8(b, m->form);
    bs_u8(b, m->gender);
    bs_u8(b, m->level);
    bs_u8(b, m->shiny ? 1u : 0u);
    bs_u8(b, m->flags);
    bs_u8(b, m->status);
    bs_u16(b, m->hp);
    bs_u16(b, m->maxHp);
    bs_u16(b, m->ability);
    bs_u16(b, m->heldItem);
    bs_u8(b, m->nature);
    bs_u8(b, m->types[0]);
    bs_u8(b, m->types[1]);
    bs_u8(b, bmFlags);
    bs_bytes(b, m->ivs, 6);
    if (hasStats) {
        for (i = 0; i < 5; i++) bs_u16(b, m->stats[i]);
    }
    if (hasStages) {
        bs_bytes(b, m->stages, 7);
    }
    if (mvLen > 0) {
        bs_u8(b, mvLen);
        for (i = 0; i < mvLen; i++) bs_u16(b, m->moves[i]);
        bs_bytes(b, m->pp, mvLen);
        if (hasMaxPp) bs_bytes(b, m->maxPp, mvLen);
    }
    if (hasEvs) bs_bytes(b, m->evs, 6);
    if (hasExtra) {
        bs_u32(b, m->exp);
        bs_u32(b, m->pid);
        bs_u16(b, m->metLocation);
        bs_u8(b, m->ball);
        bs_u8(b, m->friendship);
        bs_u8(b, m->pokerus);
    }
    bs_str8(b, m->nickname);
    bs_str8(b, m->otName);
}

static int bmon_diff_mask(const NitroLiveSyncBattleMon *a, const NitroLiveSyncBattleMon *b)
{
    int mask = 0;
    if (a->activeSlot != b->activeSlot) mask |= 1 << 0;
    if (a->hp != b->hp || a->maxHp != b->maxHp) mask |= 1 << 1;
    if (a->status != b->status) mask |= 1 << 2;
    if (a->level != b->level) mask |= 1 << 3;
    if (a->species != b->species) mask |= 1 << 4;
    if (a->form != b->form) mask |= 1 << 5;
    if (a->ability != b->ability) mask |= 1 << 6;
    if (a->heldItem != b->heldItem) mask |= 1 << 7;
    if (a->flags != b->flags) mask |= 1 << 8;
    if (a->types[0] != b->types[0] || a->types[1] != b->types[1]) mask |= 1 << 9;
    if (memcmp(a->stats, b->stats, sizeof(a->stats)) != 0) mask |= 1 << 10;
    if (memcmp(a->stages, b->stages, sizeof(a->stages)) != 0) mask |= 1 << 11;
    if (memcmp(a->moves, b->moves, sizeof(a->moves)) != 0) mask |= 1 << 12;
    if (memcmp(a->pp, b->pp, sizeof(a->pp)) != 0) mask |= 1 << 13;
    if (memcmp(a->maxPp, b->maxPp, sizeof(a->maxPp)) != 0) mask |= 1 << 14;
    if (a->exp != b->exp) mask |= 1 << 15;
    if (a->gender != b->gender) mask |= 1 << 16;
    if (a->shiny != b->shiny) mask |= 1 << 17;
    return mask;
}

static void bs_battle_mon_delta(BinStream *b, const NitroLiveSyncBattleMon *curr, uint32_t diff)
{
    uint8_t mvLen = move_list_len(curr->moves);
    uint8_t i;
    int emitMaxPp = ((diff & (1u << 14)) != 0u) || ((diff & (1u << 12)) != 0u && any_u8_nonzero(curr->maxPp, mvLen));
    if (emitMaxPp) diff |= (1u << 14);
    if (diff & (1u << 12)) diff |= (1u << 13);

    bs_u8(b, curr->slot);
    bs_u32(b, diff);
    if (diff & (1u << 0)) bs_i8(b, curr->activeSlot);
    if (diff & (1u << 1)) { bs_u16(b, curr->hp); bs_u16(b, curr->maxHp); }
    if (diff & (1u << 2)) bs_u8(b, curr->status);
    if (diff & (1u << 3)) bs_u8(b, curr->level);
    if (diff & (1u << 4)) bs_u16(b, curr->species);
    if (diff & (1u << 5)) bs_u8(b, curr->form);
    if (diff & (1u << 6)) bs_u16(b, curr->ability);
    if (diff & (1u << 7)) bs_u16(b, curr->heldItem);
    if (diff & (1u << 8)) bs_u8(b, curr->flags);
    if (diff & (1u << 9)) { bs_u8(b, curr->types[0]); bs_u8(b, curr->types[1]); }
    if (diff & (1u << 10)) {
        for (i = 0; i < 5; i++) bs_u16(b, curr->stats[i]);
    }
    if (diff & (1u << 11)) bs_bytes(b, curr->stages, 7);
    if (diff & (1u << 12)) {
        bs_u8(b, mvLen);
        for (i = 0; i < mvLen; i++) bs_u16(b, curr->moves[i]);
    }
    if (diff & (1u << 13)) {
        bs_u8(b, mvLen);
        if (mvLen > 0) bs_bytes(b, curr->pp, mvLen);
    }
    if (diff & (1u << 14)) {
        bs_u8(b, mvLen);
        if (mvLen > 0) bs_bytes(b, curr->maxPp, mvLen);
    }
    if (diff & (1u << 15)) bs_u32(b, curr->exp);
    if (diff & (1u << 16)) bs_u8(b, curr->gender);
    if (diff & (1u << 17)) bs_u8(b, curr->shiny ? 1u : 0u);
}

static void bs_battle_info(BinStream *b, const NitroLiveSyncBattleInfo *bi)
{
    uint8_t ac = bi->allyCount <= NITRO_LIVESYNC_MAX_BATTLE_ALLY ? bi->allyCount : NITRO_LIVESYNC_MAX_BATTLE_ALLY;
    uint8_t fc = bi->foeCount <= NITRO_LIVESYNC_MAX_BATTLE_SIDE ? bi->foeCount : NITRO_LIVESYNC_MAX_BATTLE_SIDE;
    uint8_t i;

    bs_u8(b, bi->kind);
    bs_u8(b, bi->style);
    bs_u8(b, bi->weather);
    bs_u8(b, bi->weatherTurns);
    bs_u8(b, bi->fieldFlags);
    bs_u8(b, ac);
    bs_u8(b, fc);
    bs_u16(b, bi->zoneId);
    bs_u16(b, bi->turn);
    bs_u16(b, bi->trainers[0]);
    bs_u16(b, bi->trainers[1]);
    bs_u32(b, bi->fieldState);
    for (i = 0; i < ac; i++) bs_battle_mon(b, &bi->ally[i]);
    for (i = 0; i < fc; i++) bs_battle_mon(b, &bi->foe[i]);
}

/* ------------------------------------------- Capabilities JSON (HTTP/RPC) */

typedef struct JsonOut {
    NitroLiveSyncWriteFn write;
    void *ctx;
    int err;
} JsonOut;

static void j_raw(JsonOut *j, const char *s, size_t len)
{
    if (j->err != 0 || len == 0) return;
    if (j->write(j->ctx, s, len) != 0) j->err = -1;
}

static void j_str(JsonOut *j, const char *s)
{
    const char *p = s != NULL ? s : "";
    j_raw(j, "\"", 1);
    j_raw(j, p, strlen(p));
    j_raw(j, "\"", 1);
}

typedef struct LsBufWriteCtx {
    char *buf;
    size_t len;
    size_t cap;
} LsBufWriteCtx;

static int ls_buf_write_cb(void *ctx, const char *data, size_t len)
{
    LsBufWriteCtx *b = (LsBufWriteCtx *)ctx;
    if (b->cap == 0) return 0;
    if (b->len + len >= b->cap) {
        len = (b->len < b->cap - 1) ? (b->cap - 1 - b->len) : 0;
    }
    if (len > 0) {
        memcpy(b->buf + b->len, data, len);
        b->len += len;
    }
    b->buf[b->len] = '\0';
    return 0;
}

int NitroLiveSync_WriteCapabilitiesJson(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t capsMask)
{
    static const struct {
        uint32_t bit;
        const char *name;
    } kBaseCaps[] = {
        { NITRO_LS_CAP_SNAPSHOT,      "snapshot" },
        { NITRO_LS_CAP_EVENTS,        "events" },
        { NITRO_LS_CAP_LOCATION,      "location" },
        { NITRO_LS_CAP_BATTLE_LIVE,   "battle_live" },
        { NITRO_LS_CAP_BATTLE_FIELD,  "battle_field" },
        { NITRO_LS_CAP_BOXES,         "boxes" },
        { NITRO_LS_CAP_SAVE_EXPORT,   "save_export" },
        { NITRO_LS_CAP_OTEL,          "otel" },
        { NITRO_LS_CAP_LINKROOM,      "linkroom" },
        { NITRO_LS_CAP_TIME_SYNC,       "time_sync" },
        { NITRO_LS_CAP_PLAYER_POSITION, "player_position" },
        { NITRO_LS_CAP_BOUNDLESS_EXT,   "boundless_ext" },
        { NITRO_LS_CAP_LAN_TLS,         "lan_tls" },
    };
#if defined(PORT_DEBUG) && PORT_DEBUG
    static const struct {
        uint32_t bit;
        const char *name;
    } kDebugCaps[] = {
        { NITRO_LS_CAP_RPC,            "rpc" },
        { NITRO_LS_CAP_INPUT,          "input" },
        { NITRO_LS_CAP_FRAME_CONTROL,  "frame_control" },
        { NITRO_LS_CAP_CLOCK_OVERRIDE, "clock_override" },
        { NITRO_LS_CAP_RNG_CONTROL,    "rng_control" },
        { NITRO_LS_CAP_STATE_MUTATE,   "state_mutate" },
        { NITRO_LS_CAP_WORLD_CONTROL,  "world_control" },
        { NITRO_LS_CAP_MOCK_BATTLE,    "mock_battle" },
        { NITRO_LS_CAP_SCREENSHOT,     "screenshot" },
        { NITRO_LS_CAP_ANIM_CAPTURE,   "anim_capture" },
    };
#endif
    JsonOut j = { writeFn, ctx, 0 };
    size_t i;
    int first = 1;

    j_raw(&j, "[", 1);
    for (i = 0; i < sizeof(kBaseCaps) / sizeof(kBaseCaps[0]); i++) {
        if ((capsMask & kBaseCaps[i].bit) != 0u) {
            if (!first) j_raw(&j, ",", 1);
            first = 0;
            j_str(&j, kBaseCaps[i].name);
        }
    }
#if defined(PORT_DEBUG) && PORT_DEBUG
    for (i = 0; i < sizeof(kDebugCaps) / sizeof(kDebugCaps[0]); i++) {
        if ((capsMask & kDebugCaps[i].bit) != 0u) {
            if (!first) j_raw(&j, ",", 1);
            first = 0;
            j_str(&j, kDebugCaps[i].name);
        }
    }
#endif
    j_raw(&j, "]", 1);
    return j.err;
}

size_t NitroLiveSync_FormatCapabilitiesJson(char *out, size_t outCap, uint32_t capsMask)
{
    LsBufWriteCtx b = { out, 0, outCap };
    if (out != NULL && outCap > 0) out[0] = '\0';
    NitroLiveSync_WriteCapabilitiesJson(ls_buf_write_cb, &b, capsMask);
    return b.len;
}

int NitroLiveSync_WriteHelloBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                const char *platform, const char *game, const char *hostname,
                                uint8_t boxCount, uint32_t capsMask)
{
    BinStream b = { writeFn, ctx, { 0 }, 0, 0 };
    bs_header(&b, NITRO_LS_BIN_HELLO, seq, sessionId);
    bs_u8(&b, boxCount);
    bs_u32(&b, capsMask);
    bs_str8(&b, (platform != NULL && platform[0] != '\0') ? platform : "3ds");
    bs_str8(&b, game != NULL ? game : "black2");
    bs_str8(&b, hostname != NULL ? hostname : "pokebw.local");
    bs_flush(&b);
    return b.err;
}

int NitroLiveSync_WritePartyBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                const NitroLiveSyncMon *party, uint8_t count)
{
    BinStream b = { writeFn, ctx, { 0 }, 0, 0 };
    uint8_t n = count <= NITRO_LIVESYNC_MAX_PARTY ? count : NITRO_LIVESYNC_MAX_PARTY;
    uint8_t i;

    bs_header(&b, NITRO_LS_BIN_PARTY, seq, sessionId);
    bs_u8(&b, n);
    for (i = 0; i < n; i++) {
        bs_mon(&b, &party[i], 1);
    }
    bs_flush(&b);
    return b.err;
}

int NitroLiveSync_WriteBoxBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                              uint8_t msgType, const NitroLiveSyncBox *box)
{
    BinStream b = { writeFn, ctx, { 0 }, 0, 0 };
    uint8_t n, i;

    if (box == NULL) return -1;
    n = box->monCount <= NITRO_LIVESYNC_BOX_SLOTS ? box->monCount : NITRO_LIVESYNC_BOX_SLOTS;
    bs_header(&b, msgType == NITRO_LS_BIN_BOX_CHANGED ? NITRO_LS_BIN_BOX_CHANGED : NITRO_LS_BIN_BOX_DATA,
              seq, sessionId);
    bs_u8(&b, box->boxIndex);
    bs_u8(&b, box->wallpaper);
    bs_u8(&b, n);
    bs_str8(&b, box->name);
    for (i = 0; i < n; i++) {
        bs_mon(&b, &box->mons[i], 0);
    }
    bs_flush(&b);
    return b.err;
}

int NitroLiveSync_WritePlayerPosBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                    const NitroLiveSyncPlayerPos *pos)
{
    BinStream b = { writeFn, ctx, { 0 }, 0, 0 };
    if (pos == NULL) return -1;
    bs_header(&b, NITRO_LS_BIN_PLAYER_POS, seq, sessionId);
    bs_u16(&b, pos->zoneId);
    bs_i32(&b, pos->x);
    bs_i32(&b, pos->y);
    bs_i32(&b, pos->z);
    bs_u8(&b, pos->facing);
    bs_flush(&b);
    return b.err;
}

int NitroLiveSync_WriteEventBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                const NitroLiveSyncEvent *ev)
{
    BinStream b = { writeFn, ctx, { 0 }, 0, 0 };
    if (ev == NULL) return -1;

    bs_header(&b, NITRO_LS_BIN_EVENT, seq, sessionId);
    bs_u8(&b, ev->type);
    switch (ev->type) {
    case NITRO_LS_EVT_SAVE_LOADED:
    case NITRO_LS_EVT_NEW_GAME:
    case NITRO_LS_EVT_GAME_SAVED:
        break;
    case NITRO_LS_EVT_ZONE_CHANGED:
        bs_u16(&b, ev->u.zone.zoneId);
        bs_u16(&b, ev->u.zone.prevZoneId);
        break;
    case NITRO_LS_EVT_DIFFICULTY_CHANGED:
        bs_u8(&b, ev->u.difficulty.difficulty);
        break;
    case NITRO_LS_EVT_STARTER_CHOSEN:
        bs_u8(&b, ev->u.starter.starter);
        bs_u16(&b, ev->u.starter.species);
        bs_u8(&b, ev->u.starter.gender);
        break;
    case NITRO_LS_EVT_BADGE_EARNED:
        bs_u8(&b, ev->u.badge.region);
        bs_u8(&b, ev->u.badge.badge);
        bs_u8(&b, ev->u.badge.unovaMask);
        bs_u8(&b, ev->u.badge.johtoMask);
        break;
    case NITRO_LS_EVT_FLAG_CHANGED:
        bs_u16(&b, ev->u.flag.flagId);
        bs_u8(&b, ev->u.flag.value ? 1u : 0u);
        break;
    case NITRO_LS_EVT_WORK_CHANGED:
        bs_u16(&b, ev->u.work.workId);
        bs_u16(&b, ev->u.work.oldValue);
        bs_u16(&b, ev->u.work.value);
        break;
    case NITRO_LS_EVT_SCRIPT_STARTED:
        bs_u16(&b, ev->u.script.zoneId);
        bs_u16(&b, ev->u.script.scriptId);
        break;
    case NITRO_LS_EVT_WORLD_STATE_CHANGED:
        bs_u8(&b, ev->u.world.season);
        bs_u8(&b, ev->u.world.timeOfDay);
        break;
    case NITRO_LS_EVT_BATTLE_END:
        bs_u8(&b, ev->u.battleEnd.result);
        bs_u8(&b, ev->u.battleEnd.kind);
        bs_u16(&b, ev->u.battleEnd.trainers[0]);
        bs_u16(&b, ev->u.battleEnd.trainers[1]);
        break;
    case NITRO_LS_EVT_POKEMON_CAUGHT:
    case NITRO_LS_EVT_POKEMON_RECEIVED:
        bs_mon(&b, &ev->u.monEvent.mon, ev->u.monEvent.destination == NITRO_LS_DEST_PARTY);
        bs_u8(&b, ev->u.monEvent.newDex ? 1u : 0u);
        bs_u8(&b, ev->u.monEvent.destination);
        bs_u8(&b, ev->u.monEvent.box);
        bs_u8(&b, ev->u.monEvent.slot);
        bs_u16(&b, ev->u.monEvent.zoneId);
        break;
    case NITRO_LS_EVT_POKEMON_EVOLVED:
        bs_u8(&b, ev->u.evolve.slot);
        bs_u16(&b, ev->u.evolve.fromSpecies);
        bs_u16(&b, ev->u.evolve.toSpecies);
        bs_u8(&b, ev->u.evolve.form);
        bs_u8(&b, ev->u.evolve.gender);
        bs_u8(&b, ev->u.evolve.shiny ? 1u : 0u);
        break;
    case NITRO_LS_EVT_EGG_RECEIVED:
    case NITRO_LS_EVT_EGG_HATCHED:
        bs_u8(&b, ev->u.egg.slot);
        bs_u16(&b, ev->u.egg.species);
        bs_u8(&b, ev->u.egg.form);
        bs_u8(&b, ev->u.egg.gender);
        bs_u8(&b, ev->u.egg.shiny ? 1u : 0u);
        bs_u16(&b, ev->u.egg.zoneId);
        break;
    case NITRO_LS_EVT_DEX_SEEN:
        bs_u16(&b, ev->u.dexSeen.species);
        bs_u8(&b, ev->u.dexSeen.form);
        bs_u8(&b, ev->u.dexSeen.gender);
        bs_u8(&b, ev->u.dexSeen.shiny ? 1u : 0u);
        break;
    case NITRO_LS_EVT_ITEM_OBTAINED:
    case NITRO_LS_EVT_ITEM_USED:
        bs_u16(&b, ev->u.item.itemId);
        bs_i32(&b, ev->u.item.delta);
        bs_u16(&b, ev->u.item.total);
        bs_u16(&b, ev->u.item.zoneId);
        break;
    case NITRO_LS_EVT_GROTTO_VISITED:
        bs_u8(&b, ev->u.grotto.grottoId);
        bs_u32(&b, ev->u.grotto.visitedMask);
        break;
    case NITRO_LS_EVT_NPC_TRADE_COMPLETED:
        bs_u8(&b, ev->u.npcTrade.tradeId);
        bs_u16(&b, ev->u.npcTrade.species);
        bs_u8(&b, ev->u.npcTrade.form);
        bs_u8(&b, ev->u.npcTrade.gender);
        bs_u8(&b, ev->u.npcTrade.shiny ? 1u : 0u);
        bs_u16(&b, ev->u.npcTrade.zoneId);
        break;
    default:
        return -1;
    }
    bs_flush(&b);
    return b.err;
}

int NitroLiveSync_WriteBattleStartBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                      const NitroLiveSyncBattleInfo *battle)
{
    BinStream b = { writeFn, ctx, { 0 }, 0, 0 };
    if (battle == NULL) return -1;
    bs_header(&b, NITRO_LS_BIN_BATTLE_START, seq, sessionId);
    bs_battle_info(&b, battle);
    bs_flush(&b);
    return b.err;
}

int NitroLiveSync_BattleHasDiff(const NitroLiveSyncBattleInfo *prev, const NitroLiveSyncBattleInfo *curr)
{
    uint8_t i;
    if (curr == NULL) return 0;
    if (prev == NULL) return 1;
    if (prev->turn != curr->turn || prev->allyCount != curr->allyCount || prev->foeCount != curr->foeCount ||
        prev->weather != curr->weather || prev->weatherTurns != curr->weatherTurns ||
        prev->fieldState != curr->fieldState || prev->fieldFlags != curr->fieldFlags) {
        return 1;
    }
    for (i = 0; i < curr->allyCount && i < NITRO_LIVESYNC_MAX_BATTLE_ALLY; i++) {
        if (bmon_diff_mask(&prev->ally[i], &curr->ally[i]) != 0) return 1;
    }
    for (i = 0; i < curr->foeCount && i < NITRO_LIVESYNC_MAX_BATTLE_SIDE; i++) {
        if (bmon_diff_mask(&prev->foe[i], &curr->foe[i]) != 0) return 1;
    }
    return 0;
}

int NitroLiveSync_WriteBattleUpdateBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                       const NitroLiveSyncBattleInfo *prev, const NitroLiveSyncBattleInfo *curr)
{
    BinStream b = { writeFn, ctx, { 0 }, 0, 0 };
    uint8_t hdrMask = 0, allyChanged = 0, foeChanged = 0, i;
    int allyDiffs[NITRO_LIVESYNC_MAX_BATTLE_ALLY];
    int foeDiffs[NITRO_LIVESYNC_MAX_BATTLE_SIDE];
    uint8_t ac, fc;

    if (curr == NULL) return -1;
    if (prev == NULL) {
        return NitroLiveSync_WriteBattleStartBin(writeFn, ctx, seq, sessionId, curr);
    }

    ac = curr->allyCount <= NITRO_LIVESYNC_MAX_BATTLE_ALLY ? curr->allyCount : NITRO_LIVESYNC_MAX_BATTLE_ALLY;
    fc = curr->foeCount <= NITRO_LIVESYNC_MAX_BATTLE_SIDE ? curr->foeCount : NITRO_LIVESYNC_MAX_BATTLE_SIDE;

    if (prev->turn != curr->turn) hdrMask |= 1u << 0;
    if (prev->weather != curr->weather || prev->weatherTurns != curr->weatherTurns) hdrMask |= 1u << 1;
    if (prev->fieldState != curr->fieldState) hdrMask |= 1u << 2;
    if (prev->fieldFlags != curr->fieldFlags) hdrMask |= 1u << 3;

    for (i = 0; i < ac; i++) {
        allyDiffs[i] = (i >= prev->allyCount) ? -1 : bmon_diff_mask(&prev->ally[i], &curr->ally[i]);
        if (allyDiffs[i] != 0) allyChanged++;
    }
    for (i = 0; i < fc; i++) {
        foeDiffs[i] = (i >= prev->foeCount) ? -1 : bmon_diff_mask(&prev->foe[i], &curr->foe[i]);
        if (foeDiffs[i] != 0) foeChanged++;
    }
    if (allyChanged > 0) hdrMask |= 1u << 4;
    if (foeChanged > 0) hdrMask |= 1u << 5;

    bs_header(&b, NITRO_LS_BIN_BATTLE_UPDATE, seq, sessionId);
    bs_u8(&b, hdrMask);
    if (hdrMask & (1u << 0)) bs_u16(&b, curr->turn);
    if (hdrMask & (1u << 1)) { bs_u8(&b, curr->weather); bs_u8(&b, curr->weatherTurns); }
    if (hdrMask & (1u << 2)) bs_u32(&b, curr->fieldState);
    if (hdrMask & (1u << 3)) bs_u8(&b, curr->fieldFlags);
    if (allyChanged > 0) {
        bs_u8(&b, allyChanged);
        for (i = 0; i < ac; i++) {
            if (allyDiffs[i] == -1) {
                bs_u8(&b, 1u);
                bs_battle_mon(&b, &curr->ally[i]);
            } else if (allyDiffs[i] != 0) {
                bs_u8(&b, 0u);
                bs_battle_mon_delta(&b, &curr->ally[i], (uint32_t)allyDiffs[i]);
            }
        }
    }
    if (foeChanged > 0) {
        bs_u8(&b, foeChanged);
        for (i = 0; i < fc; i++) {
            if (foeDiffs[i] == -1) {
                bs_u8(&b, 1u);
                bs_battle_mon(&b, &curr->foe[i]);
            } else if (foeDiffs[i] != 0) {
                bs_u8(&b, 0u);
                bs_battle_mon_delta(&b, &curr->foe[i], (uint32_t)foeDiffs[i]);
            }
        }
    }
    bs_flush(&b);
    return b.err;
}

int NitroLiveSync_WriteSnapshotBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                   const NitroLiveSyncSnapshot *s)
{
    BinStream b = { writeFn, ctx, { 0 }, 0, 0 };
    uint32_t i;
    uint8_t snapFlags;
    uint32_t nStd, nExt, nHigh, nRgn;
    uint16_t workCount = 0;

    if (s == NULL) return -1;

    bs_header(&b, NITRO_LS_BIN_SNAPSHOT, seq, sessionId);
    bs_u8(&b, s->inGame ? 1u : 0u);
    bs_str8(&b, s->game[0] != '\0' ? s->game : "black2");
    if (!s->inGame) {
        bs_flush(&b);
        return b.err;
    }

    snapFlags = (uint8_t)(
        (s->hasPlayerPos ? 1u : 0u) |
        ((s->hasLocation ? 1u : 0u) << 1) |
        ((s->hasTower ? 1u : 0u) << 2) |
        ((s->towerRunning ? 1u : 0u) << 3) |
        ((s->hasVanillaDex ? 1u : 0u) << 4) |
        (((s->hasExtDex && s->extDexBytes <= sizeof(s->extCaught)) ? 1u : 0u) << 5) |
        ((s->hasActiveBattle ? 1u : 0u) << 6) |
        ((s->hasUnwritten ? 1u : 0u) << 7));

    bs_str8(&b, s->trainerName);
    bs_u16(&b, s->tid);
    bs_u16(&b, s->sid);
    bs_u8(&b, s->gender);
    bs_u8(&b, s->difficulty);
    bs_i8(&b, s->starter);
    bs_u8(&b, s->levelCap);
    bs_u8(&b, s->nuzlocke ? 1u : 0u);
    bs_u32(&b, s->money);
    bs_u32(&b, s->playSeconds);
    bs_u16(&b, s->zoneId);
    bs_u8(&b, s->season);
    bs_u8(&b, s->timeOfDay);
    bs_u8(&b, snapFlags);

    if (snapFlags & (1u << 0)) {
        bs_u16(&b, s->playerPos.zoneId);
        bs_i32(&b, s->playerPos.x);
        bs_i32(&b, s->playerPos.y);
        bs_i32(&b, s->playerPos.z);
        bs_u8(&b, s->playerPos.facing);
    }
    if (snapFlags & (1u << 1)) {
        bs_i16(&b, s->gridX);
        bs_i16(&b, s->gridY);
        bs_i16(&b, s->gridZ);
        bs_u8(&b, s->facing);
        bs_u8(&b, s->fieldWeather);
    }
    if (snapFlags & (1u << 2)) {
        bs_u8(&b, s->towerBlack);
        bs_u8(&b, s->towerWhite);
        if (snapFlags & (1u << 3)) {
            bs_u8(&b, s->towerFloor);
            bs_u8(&b, s->towerRoom);
            for (i = 0; i < 5u; i++) bs_u32(&b, s->towerFlags[i]);
        }
    }

    bs_u8(&b, s->unovaBadgeMask);
    bs_u8(&b, s->johtoBadgeMask);
    bs_u8(&b, s->firstLeague ? 1u : 0u);
    bs_u8(&b, s->johtoLeague ? 1u : 0u);

    {
        uint8_t pc = s->partyCount <= NITRO_LIVESYNC_MAX_PARTY ? s->partyCount : NITRO_LIVESYNC_MAX_PARTY;
        bs_u8(&b, pc);
        for (i = 0; i < pc; i++) bs_mon(&b, &s->party[i], 1);
    }

    if (snapFlags & (1u << 4)) {
        bs_bytes(&b, s->vanillaCaught, sizeof(s->vanillaCaught));
        for (i = 0; i < 4u; i++) bs_bytes(&b, s->vanillaSeen[i], sizeof(s->vanillaSeen[i]));
        bs_bytes(&b, s->vanillaSeenForms[0], sizeof(s->vanillaSeenForms[0]));
        bs_bytes(&b, s->vanillaSeenForms[1], sizeof(s->vanillaSeenForms[1]));
    }
    if (snapFlags & (1u << 5)) {
        uint16_t fc = s->extFormCount <= NITRO_LIVESYNC_MAX_EXT_FORMS ? s->extFormCount : NITRO_LIVESYNC_MAX_EXT_FORMS;
        bs_u16(&b, s->extDexBytes);
        bs_bytes(&b, s->extCaught, s->extDexBytes);
        for (i = 0; i < 4u; i++) bs_bytes(&b, s->extSeen[i], s->extDexBytes);
        bs_u16(&b, fc);
        for (i = 0; i < fc; i++) {
            bs_u16(&b, s->extForms[i].species);
            bs_u32(&b, s->extForms[i].normalMask);
            bs_u32(&b, s->extForms[i].shinyMask);
        }
    }

    {
        uint16_t bc = s->bagCount <= NITRO_LIVESYNC_MAX_BAG_ITEMS ? s->bagCount : NITRO_LIVESYNC_MAX_BAG_ITEMS;
        uint8_t tmLen = s->extraTmLen <= sizeof(s->extraTm) ? s->extraTmLen : (uint8_t)sizeof(s->extraTm);
        bs_u16(&b, bc);
        for (i = 0; i < bc; i++) {
            bs_u16(&b, s->bag[i].id);
            bs_u16(&b, s->bag[i].count);
        }
        bs_u8(&b, tmLen);
        bs_bytes(&b, s->extraTm, tmLen);
    }

    /* Raw flag bitmaps (no 2x hex expansion) */
    {
        uint16_t l0 = s->stdFlagsLen <= sizeof(s->stdFlags) ? s->stdFlagsLen : (uint16_t)sizeof(s->stdFlags);
        uint16_t l1 = s->extFlagsLen <= sizeof(s->extFlags) ? s->extFlagsLen : (uint16_t)sizeof(s->extFlags);
        uint16_t l2 = s->rgnFlagsLen <= sizeof(s->rgnFlags) ? s->rgnFlagsLen : (uint16_t)sizeof(s->rgnFlags);
        uint16_t l3 = s->rgnExtraFlagsLen <= sizeof(s->rgnExtraFlags) ? s->rgnExtraFlagsLen : (uint16_t)sizeof(s->rgnExtraFlags);
        bs_u16(&b, l0); bs_bytes(&b, s->stdFlags, l0);
        bs_u16(&b, l1); bs_bytes(&b, s->extFlags, l1);
        bs_u16(&b, l2); bs_bytes(&b, s->rgnFlags, l2);
        bs_u16(&b, l3); bs_bytes(&b, s->rgnExtraFlags, l3);
    }

    /* Sparse non-zero works (eliminates duplicate hex + vars payload) */
    nStd = s->stdWorksCount <= 431u ? s->stdWorksCount : 431u;
    nExt = s->extWorksCount <= 128u ? s->extWorksCount : 128u;
    nHigh = s->highWorksCount <= 64u ? s->highWorksCount : 64u;
    nRgn = s->rgnWorksCount <= 256u ? s->rgnWorksCount : 256u;
    for (i = 32u; i < nStd; i++) if (s->stdWorks[i] != 0u) workCount++;
    for (i = 0u; i < nExt; i++) if (s->extWorks[i] != 0u) workCount++;
    for (i = 0u; i < nHigh; i++) if (s->highWorks[i] != 0u) workCount++;
    for (i = 0u; i < nRgn; i++) if (s->rgnWorks[i] != 0u) workCount++;
    bs_u16(&b, workCount);
    for (i = 32u; i < nStd; i++) if (s->stdWorks[i] != 0u) { bs_u16(&b, (uint16_t)(0x4000u + i)); bs_u16(&b, s->stdWorks[i]); }
    for (i = 0u; i < nExt; i++) if (s->extWorks[i] != 0u) { bs_u16(&b, (uint16_t)(0x5000u + i)); bs_u16(&b, s->extWorks[i]); }
    for (i = 0u; i < nHigh; i++) if (s->highWorks[i] != 0u) { bs_u16(&b, (uint16_t)(0x5080u + i)); bs_u16(&b, s->highWorks[i]); }
    for (i = 0u; i < nRgn; i++) if (s->rgnWorks[i] != 0u) { bs_u16(&b, (uint16_t)(0x5100u + i)); bs_u16(&b, s->rgnWorks[i]); }

    /* PC boxes metadata */
    {
        uint8_t total = s->boxesTotal <= NITRO_LIVESYNC_MAX_BOXES ? s->boxesTotal : NITRO_LIVESYNC_MAX_BOXES;
        bs_u8(&b, total);
        bs_u8(&b, s->boxesUnlocked);
        bs_bytes(&b, s->boxOccupiedCounts, total);
        bs_bytes(&b, s->boxWallpapers, total);
        for (i = 0; i < total; i++) bs_str8(&b, s->boxNames[i]);
    }

    /* Owned summary */
    {
        uint16_t sc = s->ownedShinyCount <= NITRO_LIVESYNC_MAX_OWNED_SHINY ? s->ownedShinyCount : NITRO_LIVESYNC_MAX_OWNED_SHINY;
        uint16_t fc = s->ownedFormCount <= NITRO_LIVESYNC_MAX_OWNED_FORMS ? s->ownedFormCount : NITRO_LIVESYNC_MAX_OWNED_FORMS;
        uint16_t hc = s->pcHeldItemCount <= NITRO_LIVESYNC_MAX_PC_HELD ? s->pcHeldItemCount : NITRO_LIVESYNC_MAX_PC_HELD;
        bs_u16(&b, sc);
        for (i = 0; i < sc; i++) {
            bs_u16(&b, s->ownedShinies[i].species);
            bs_u8(&b, s->ownedShinies[i].form);
            bs_u8(&b, s->ownedShinies[i].gender);
            bs_u8(&b, s->ownedShinies[i].box);
            bs_u8(&b, s->ownedShinies[i].slot);
        }
        bs_u16(&b, fc);
        for (i = 0; i < fc; i++) {
            bs_u16(&b, s->ownedForms[i].species);
            bs_u8(&b, s->ownedForms[i].form);
            bs_u8(&b, s->ownedForms[i].shiny ? 1u : 0u);
        }
        bs_u16(&b, hc);
        for (i = 0; i < hc; i++) bs_u16(&b, s->pcHeldItems[i]);
    }

    if (snapFlags & (1u << 6)) {
        bs_battle_info(&b, &s->activeBattle);
    }

    bs_u32(&b, s->grottoVisitedMask & 0xFFFFFu);
    bs_u32(&b, s->grottoFilledMask & 0xFFFFFu);
    bs_i8(&b, (s->currentGrottoId >= 0 && s->currentGrottoId < 20) ? s->currentGrottoId : -1);

    bs_u32(&b, s->xtransceiverCompletedMask & 0xFFFFFFu);
    bs_u16(&b, s->xtransceiverCounter);
    bs_u16(&b, s->xtransceiverLastSpecies);
    bs_u8(&b, s->xtransceiverBase);
    bs_u8(&b, s->xtransceiverCallCount);
    bs_u8(&b, s->xtransceiverMeeting);
    bs_u8(&b, s->xtransceiverMet ? 1u : 0u);
    bs_u8(&b, s->xtransceiverHasSpecies ? 1u : 0u);
    bs_u8(&b, s->fieldTradedMask & 0x0Fu);

    if (snapFlags & (1u << 7)) {
        uint16_t v3Bits = (uint16_t)(
            (s->unwrittenBw1Started ? 1u : 0u) |
            ((s->unwrittenBw1Completed ? 1u : 0u) << 1) |
            ((s->unwrittenIrisCleared ? 1u : 0u) << 2) |
            ((s->unwrittenBw1MegaRingClaimed ? 1u : 0u) << 3) |
            ((s->unwrittenBw1LibertyPassClaimed ? 1u : 0u) << 4) |
            ((s->unwrittenBw1E4Cleared ? 1u : 0u) << 5) |
            ((s->unwrittenMemoryLinkActive ? 1u : 0u) << 6) |
            ((s->unwrittenVaultUnlocked ? 1u : 0u) << 7) |
            ((s->unwrittenAct2FractureVaultActive ? 1u : 0u) << 8));
        uint8_t msCnt = s->unwrittenBw1MegaStoneCount <= 16u ? s->unwrittenBw1MegaStoneCount : 16u;
        uint16_t fLen = s->unwrittenBw1FlagsLen <= sizeof(s->unwrittenBw1Flags) ? s->unwrittenBw1FlagsLen : (uint16_t)sizeof(s->unwrittenBw1Flags);
        uint16_t wTotal = s->unwrittenBw1WorksCount <= 512u ? s->unwrittenBw1WorksCount : 512u;
        uint16_t wNonZero = 0;

        bs_u8(&b, s->unwrittenVersion);
        bs_u8(&b, s->unwrittenEra);
        bs_u16(&b, v3Bits);
        bs_u8(&b, s->unwrittenCampaignStage);
        bs_u8(&b, s->unwrittenIdeologyChoice);
        bs_u8(&b, s->unwrittenBw1BadgeMask);
        bs_i8(&b, s->unwrittenBw1Starter);
        bs_u8(&b, s->unwrittenDexSnapshotFlags);
        bs_u16(&b, s->unwrittenVaultMonCount);
        bs_u16(&b, s->unwrittenVaultClaimedCount);
        bs_u64(&b, s->unwrittenGeneration);
        bs_u64(&b, s->unwrittenCaughtStatics);
        bs_u8(&b, msCnt);
        for (i = 0; i < msCnt; i++) bs_u16(&b, s->unwrittenBw1MegaStones[i]);
        bs_str8(&b, s->unwrittenBw1PlayerName);
        bs_u16(&b, fLen);
        bs_bytes(&b, s->unwrittenBw1Flags, fLen);
        for (i = 0; i < wTotal; i++) if (s->unwrittenBw1Works[i] != 0u) wNonZero++;
        bs_u16(&b, wNonZero);
        for (i = 0; i < wTotal; i++) {
            if (s->unwrittenBw1Works[i] != 0u) {
                bs_u16(&b, (uint16_t)i);
                bs_u16(&b, s->unwrittenBw1Works[i]);
            }
        }
    }

    bs_flush(&b);
    return b.err;
}

/* ------------------------------------------- Direct LAN TLS JSON helpers */

int NitroLiveSync_IsRfc1918(uint32_t ipHostOrder)
{
    uint8_t a = (uint8_t)((ipHostOrder >> 24) & 0xFFu);
    uint8_t b = (uint8_t)((ipHostOrder >> 16) & 0xFFu);
    if (a == 10u) return 1;
    if (a == 172u && b >= 16u && b <= 31u) return 1;
    if (a == 192u && b == 168u) return 1;
    return 0;
}

int NitroLiveSync_FormatLanTlsHost(uint32_t ipHostOrder, const char *domain, char *out, size_t outCap)
{
    int n;
    if (out == NULL || outCap == 0) return -1;
    out[0] = '\0';
    if (!NitroLiveSync_IsRfc1918(ipHostOrder) || domain == NULL || domain[0] == '\0') {
        return -1;
    }
    n = snprintf(out, outCap, "%u-%u-%u-%u.%s",
                 (unsigned)((ipHostOrder >> 24) & 0xFFu),
                 (unsigned)((ipHostOrder >> 16) & 0xFFu),
                 (unsigned)((ipHostOrder >> 8) & 0xFFu),
                 (unsigned)(ipHostOrder & 0xFFu),
                 domain);
    return (n > 0 && (size_t)n < outCap) ? 0 : -1;
}

static const char *ls_json_find_value(const char *json, const char *key)
{
    char pat[64];
    const char *p;
    size_t klen;

    if (json == NULL || key == NULL) return NULL;
    klen = strlen(key);
    if (klen + 3 > sizeof(pat)) return NULL;
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    p = json;
    while ((p = strstr(p, pat)) != NULL) {
        const char *q = p + strlen(pat);
        while (*q == ' ' || *q == '\t' || *q == '\r' || *q == '\n') q++;
        if (*q == ':') {
            q++;
            while (*q == ' ' || *q == '\t' || *q == '\r' || *q == '\n') q++;
            return q;
        }
        p += strlen(pat);
    }
    return NULL;
}

static int ls_json_read_unescaped_str(const char *json, const char *key, char *out, size_t cap)
{
    const char *p = ls_json_find_value(json, key);
    size_t i = 0;

    if (out == NULL || cap == 0) return 0;
    out[0] = '\0';
    if (p == NULL || *p != '"') return 0;
    p++;
    while (*p != '\0' && *p != '"') {
        char ch;
        if (*p == '\\' && p[1] != '\0') {
            p++;
            switch (*p) {
            case 'n':  ch = '\n'; break;
            case 'r':  ch = '\r'; break;
            case 't':  ch = '\t'; break;
            case '\\': ch = '\\'; break;
            case '"':  ch = '"';  break;
            case '/':  ch = '/';  break;
            default:   ch = *p;   break;
            }
        } else {
            ch = *p;
        }
        if (i + 1 >= cap) {
            out[0] = '\0';
            return -1; /* truncated */
        }
        out[i++] = ch;
        p++;
    }
    out[i] = '\0';
    return (*p == '"' && i > 0) ? 1 : 0;
}

int NitroLiveSync_ParseLanRegisterJson(const char *json, char *outHost, size_t hostCap,
                                       int *outCertReady, uint64_t *outExpiresAtMs,
                                       char *outCertPem, size_t certCap,
                                       char *outKeyPem, size_t keyCap)
{
    const char *v;

    if (json == NULL) return -1;
    if (outHost != NULL && hostCap > 0) outHost[0] = '\0';
    if (outCertReady != NULL) *outCertReady = 0;
    if (outExpiresAtMs != NULL) *outExpiresAtMs = 0;
    if (outCertPem != NULL && certCap > 0) outCertPem[0] = '\0';
    if (outKeyPem != NULL && keyCap > 0) outKeyPem[0] = '\0';

    v = ls_json_find_value(json, "ok");
    if (v == NULL || strncmp(v, "true", 4) != 0) {
        return -1;
    }
    if (outHost != NULL && hostCap > 0) {
        ls_json_read_unescaped_str(json, "hostname", outHost, hostCap);
    }
    if (outCertReady != NULL) {
        v = ls_json_find_value(json, "certReady");
        if (v != NULL && strncmp(v, "true", 4) == 0) {
            *outCertReady = 1;
        }
    }
    if (outExpiresAtMs != NULL) {
        v = ls_json_find_value(json, "certExpiresAtMs");
        if (v != NULL) {
            uint64_t acc = 0;
            while (*v >= '0' && *v <= '9') {
                acc = acc * 10u + (uint64_t)(*v - '0');
                v++;
            }
            *outExpiresAtMs = acc;
        }
    }
    if (outCertPem != NULL && certCap > 0) {
        if (ls_json_read_unescaped_str(json, "certPem", outCertPem, certCap) < 0) {
            return -1;
        }
    }
    if (outKeyPem != NULL && keyCap > 0) {
        if (ls_json_read_unescaped_str(json, "keyPem", outKeyPem, keyCap) < 0) {
            return -1;
        }
    }
    return 0;
}
