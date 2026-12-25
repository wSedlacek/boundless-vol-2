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

/* ----------------------------------------------------- Streaming JSON API */

typedef struct JsonOut {
    NitroLiveSyncWriteFn write;
    void *ctx;
    int err;
} JsonOut;

static void j_raw(JsonOut *j, const char *s, size_t len)
{
    if (j->err != 0 || len == 0) {
        return;
    }
    if (j->write(j->ctx, s, len) != 0) {
        j->err = -1;
    }
}

static void j_lit(JsonOut *j, const char *s)
{
    j_raw(j, s, strlen(s));
}

static void j_fmt(JsonOut *j, const char *fmt, ...)
{
    char buf[384];
    va_list ap;
    int n;

    if (j->err != 0) {
        return;
    }
    va_start(ap, fmt);
    n = vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    if (n > 0) {
        size_t len = (size_t)n < sizeof(buf) ? (size_t)n : sizeof(buf) - 1;
        j_raw(j, buf, len);
    }
}

static void j_str(JsonOut *j, const char *s)
{
    const char *p = s != NULL ? s : "";

    j_raw(j, "\"", 1);
    while (*p != '\0' && j->err == 0) {
        unsigned char c = (unsigned char)*p++;

        if (c == '"' || c == '\\') {
            char esc[2] = { '\\', (char)c };
            j_raw(j, esc, 2);
        } else if (c == '\n') {
            j_raw(j, "\\n", 2);
        } else if (c == '\r') {
            j_raw(j, "\\r", 2);
        } else if (c == '\t') {
            j_raw(j, "\\t", 2);
        } else if (c < 0x20u) {
            j_fmt(j, "\\u%04x", (unsigned)c);
        } else {
            j_raw(j, (const char *)&c, 1);
        }
    }
    j_raw(j, "\"", 1);
}

static void j_hex(JsonOut *j, const uint8_t *data, size_t len)
{
    static const char kHex[] = "0123456789abcdef";
    char chunk[128];
    size_t i = 0;

    j_raw(j, "\"", 1);
    while (i < len && j->err == 0) {
        size_t o = 0;

        while (i < len && o + 2 <= sizeof(chunk)) {
            uint8_t b = data[i++];
            chunk[o++] = kHex[b >> 4];
            chunk[o++] = kHex[b & 0x0Fu];
        }
        j_raw(j, chunk, o);
    }
    j_raw(j, "\"", 1);
}

static void j_hex_u16_le(JsonOut *j, const uint16_t *data, size_t count)
{
    static const char kHex[] = "0123456789abcdef";
    char chunk[128];
    size_t i = 0;

    j_raw(j, "\"", 1);
    while (i < count && j->err == 0) {
        size_t o = 0;

        while (i < count && o + 4 <= sizeof(chunk)) {
            uint16_t v = data[i++];
            uint8_t lo = (uint8_t)(v & 0xFFu);
            uint8_t hi = (uint8_t)(v >> 8);
            chunk[o++] = kHex[lo >> 4];
            chunk[o++] = kHex[lo & 0x0Fu];
            chunk[o++] = kHex[hi >> 4];
            chunk[o++] = kHex[hi & 0x0Fu];
        }
        j_raw(j, chunk, o);
    }
    j_raw(j, "\"", 1);
}

static const char *season_name(uint8_t s)
{
    switch (s & 3u) {
    case 0:
        return "spring";
    case 1:
        return "summer";
    case 2:
        return "autumn";
    default:
        return "winter";
    }
}

static const char *difficulty_name(uint8_t d)
{
    switch (d) {
    case 0:
        return "easy";
    case 2:
        return "challenge";
    default:
        return "normal";
    }
}

static const char *starter_name(int8_t s)
{
    switch (s) {
    case 0:
        return "snivy";
    case 1:
        return "tepig";
    case 2:
        return "oshawott";
    default:
        return NULL;
    }
}

static const char *battle_kind_name(uint8_t kind)
{
    return kind == NITRO_LS_BATTLE_TRAINER ? "trainer" : "wild";
}

static const char *battle_style_name(uint8_t style)
{
    switch (style) {
    case NITRO_LS_STYLE_DOUBLE:
        return "double";
    case NITRO_LS_STYLE_TRIPLE:
        return "triple";
    case NITRO_LS_STYLE_ROTATION:
        return "rotation";
    default:
        return "single";
    }
}

static const char *battle_result_name(uint8_t res)
{
    switch (res) {
    case NITRO_LS_RESULT_WIN:
        return "win";
    case NITRO_LS_RESULT_LOSE:
        return "lose";
    case NITRO_LS_RESULT_FLEE:
        return "flee";
    case NITRO_LS_RESULT_CAPTURE:
        return "capture";
    default:
        return "draw";
    }
}

static const char *badge_region_name(uint8_t region)
{
    switch (region) {
    case NITRO_LS_BADGE_JOHTO:
        return "johto";
    case NITRO_LS_BADGE_LEAGUE:
        return "league";
    default:
        return "unova";
    }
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
        if (arr[i] != 0) {
            return 1;
        }
    }
    return 0;
}

static int any_u16_nonzero(const uint16_t *arr, size_t n)
{
    size_t i;
    for (i = 0; i < n; i++) {
        if (arr[i] != 0) {
            return 1;
        }
    }
    return 0;
}

static int any_i8_nonzero(const int8_t *arr, size_t n)
{
    size_t i;
    for (i = 0; i < n; i++) {
        if (arr[i] != 0) {
            return 1;
        }
    }
    return 0;
}

static void j_mon(JsonOut *j, const NitroLiveSyncMon *m, int includeHp)
{
    uint8_t mvLen = move_list_len(m->moves);
    uint8_t i;

    j_fmt(j, "{\"slot\":%u,\"species\":%u,\"gender\":%u,\"level\":%u,\"ability\":%u,\"nature\":%u",
          (unsigned)m->slot, (unsigned)m->species, (unsigned)m->gender, (unsigned)m->level,
          (unsigned)m->ability, (unsigned)m->nature);
    if (m->form != 0) {
        j_fmt(j, ",\"form\":%u", (unsigned)m->form);
    }
    if (m->exp != 0) {
        j_fmt(j, ",\"exp\":%lu", (unsigned long)m->exp);
    }
    if (m->shiny) {
        j_lit(j, ",\"shiny\":true");
    }
    j_fmt(j, ",\"companionSteps\":%u", (unsigned)m->companionSteps);
    j_fmt(j, ",\"markings\":%u,\"fateful\":%s", (unsigned)m->markings, m->fateful ? "true" : "false");
    if (m->egg) {
        j_lit(j, ",\"egg\":true");
    }
    if (m->hiddenAbility) {
        j_lit(j, ",\"hiddenAbility\":true");
    }
    if (m->status != 0) {
        j_fmt(j, ",\"status\":%u", (unsigned)m->status);
    }
    if (m->ball != 0) {
        j_fmt(j, ",\"ball\":%u", (unsigned)m->ball);
    }
    if (m->heldItem != 0) {
        j_fmt(j, ",\"heldItem\":%u", (unsigned)m->heldItem);
    }
    if (m->friendship != 0) {
        j_fmt(j, ",\"friendship\":%u", (unsigned)m->friendship);
    }
    if (m->pokerus != 0) {
        j_fmt(j, ",\"pokerus\":%u", (unsigned)m->pokerus);
    }
    if (m->metLocation != 0) {
        j_fmt(j, ",\"metLocation\":%u", (unsigned)m->metLocation);
    }
    if (m->pid != 0) {
        j_fmt(j, ",\"pid\":\"%08lx\"", (unsigned long)m->pid);
    }
    if (includeHp) {
        j_fmt(j, ",\"hp\":%u,\"maxHp\":%u", (unsigned)m->hp, (unsigned)m->maxHp);
    }
    if (m->nickname[0] != '\0') {
        j_lit(j, ",\"nickname\":");
        j_str(j, m->nickname);
    }
    if (m->otName[0] != '\0') {
        j_lit(j, ",\"otName\":");
        j_str(j, m->otName);
    }
    j_fmt(j, ",\"ivs\":[%u,%u,%u,%u,%u,%u]",
          (unsigned)m->ivs[0], (unsigned)m->ivs[1], (unsigned)m->ivs[2],
          (unsigned)m->ivs[3], (unsigned)m->ivs[4], (unsigned)m->ivs[5]);
    if (any_u8_nonzero(m->evs, 6)) {
        j_fmt(j, ",\"evs\":[%u,%u,%u,%u,%u,%u]",
              (unsigned)m->evs[0], (unsigned)m->evs[1], (unsigned)m->evs[2],
              (unsigned)m->evs[3], (unsigned)m->evs[4], (unsigned)m->evs[5]);
    }
    if (mvLen > 0) {
        j_lit(j, ",\"moves\":[");
        for (i = 0; i < mvLen; i++) {
            if (i > 0) j_raw(j, ",", 1);
            j_fmt(j, "%u", (unsigned)m->moves[i]);
        }
        j_lit(j, "],\"pp\":[");
        for (i = 0; i < mvLen; i++) {
            if (i > 0) j_raw(j, ",", 1);
            j_fmt(j, "%u", (unsigned)m->pp[i]);
        }
        j_raw(j, "]", 1);
    }
    j_raw(j, "}", 1);
}

static void j_battle_mon(JsonOut *j, const NitroLiveSyncBattleMon *m)
{
    uint8_t mvLen = move_list_len(m->moves);
    uint8_t i;

    j_fmt(j, "{\"i\":%u,\"sp\":%u,\"lv\":%u,\"g\":%u,\"h\":[%u,%u],\"ab\":%u,\"nt\":%u",
          (unsigned)m->slot, (unsigned)m->species, (unsigned)m->level, (unsigned)m->gender,
          (unsigned)m->hp, (unsigned)m->maxHp, (unsigned)m->ability, (unsigned)m->nature);
    if (m->activeSlot >= 0) {
        j_fmt(j, ",\"p\":%d", (int)m->activeSlot);
    }
    if (m->form != 0) {
        j_fmt(j, ",\"fm\":%u", (unsigned)m->form);
    }
    if (m->shiny) {
        j_lit(j, ",\"sh\":1");
    }
    if (m->flags != 0) {
        j_fmt(j, ",\"fl\":%u", (unsigned)m->flags);
    }
    if (m->status != 0) {
        j_fmt(j, ",\"st\":%u", (unsigned)m->status);
    }
    if (m->heldItem != 0) {
        j_fmt(j, ",\"it\":%u", (unsigned)m->heldItem);
    }
    if (any_u16_nonzero(m->stats, 5)) {
        j_fmt(j, ",\"bs\":[%u,%u,%u,%u,%u]",
              (unsigned)m->stats[0], (unsigned)m->stats[1], (unsigned)m->stats[2],
              (unsigned)m->stats[3], (unsigned)m->stats[4]);
    }
    if (m->types[0] != 0xFFu) {
        if (m->types[1] == 0xFFu || m->types[1] == m->types[0]) {
            j_fmt(j, ",\"tp\":[%u]", (unsigned)m->types[0]);
        } else {
            j_fmt(j, ",\"tp\":[%u,%u]", (unsigned)m->types[0], (unsigned)m->types[1]);
        }
    }
    if (any_i8_nonzero(m->stages, 7)) {
        j_fmt(j, ",\"sg\":[%d,%d,%d,%d,%d,%d,%d]",
              (int)m->stages[0], (int)m->stages[1], (int)m->stages[2], (int)m->stages[3],
              (int)m->stages[4], (int)m->stages[5], (int)m->stages[6]);
    }
    if (mvLen > 0) {
        j_lit(j, ",\"mv\":[");
        for (i = 0; i < mvLen; i++) {
            if (i > 0) j_raw(j, ",", 1);
            j_fmt(j, "%u", (unsigned)m->moves[i]);
        }
        j_lit(j, "],\"pp\":[");
        for (i = 0; i < mvLen; i++) {
            if (i > 0) j_raw(j, ",", 1);
            j_fmt(j, "%u", (unsigned)m->pp[i]);
        }
        j_raw(j, "]", 1);
        if (any_u8_nonzero(m->maxPp, mvLen)) {
            j_lit(j, ",\"mp\":[");
            for (i = 0; i < mvLen; i++) {
                if (i > 0) j_raw(j, ",", 1);
                j_fmt(j, "%u", (unsigned)m->maxPp[i]);
            }
            j_raw(j, "]", 1);
        }
    }
    j_fmt(j, ",\"iv\":[%u,%u,%u,%u,%u,%u]",
          (unsigned)m->ivs[0], (unsigned)m->ivs[1], (unsigned)m->ivs[2],
          (unsigned)m->ivs[3], (unsigned)m->ivs[4], (unsigned)m->ivs[5]);
    if (any_u8_nonzero(m->evs, 6)) {
        j_fmt(j, ",\"ev\":[%u,%u,%u,%u,%u,%u]",
              (unsigned)m->evs[0], (unsigned)m->evs[1], (unsigned)m->evs[2],
              (unsigned)m->evs[3], (unsigned)m->evs[4], (unsigned)m->evs[5]);
    }
    if (m->ball != 0) {
        j_fmt(j, ",\"bl\":%u", (unsigned)m->ball);
    }
    if (m->pid != 0) {
        j_fmt(j, ",\"pid\":\"%08lx\"", (unsigned long)m->pid);
    }
    if (m->exp != 0) {
        j_fmt(j, ",\"exp\":%lu", (unsigned long)m->exp);
    }
    if (m->friendship != 0) {
        j_fmt(j, ",\"fr\":%u", (unsigned)m->friendship);
    }
    if (m->pokerus != 0) {
        j_fmt(j, ",\"pk\":%u", (unsigned)m->pokerus);
    }
    if (m->metLocation != 0) {
        j_fmt(j, ",\"ml\":%u", (unsigned)m->metLocation);
    }
    if (m->nickname[0] != '\0') {
        j_lit(j, ",\"nk\":");
        j_str(j, m->nickname);
    }
    if (m->otName[0] != '\0') {
        j_lit(j, ",\"ot\":");
        j_str(j, m->otName);
    }
    j_raw(j, "}", 1);
}

static void j_battle_info_fields(JsonOut *j, const NitroLiveSyncBattleInfo *b)
{
    uint8_t i;

    j_fmt(j, "\"kind\":\"%s\",\"style\":\"%s\",\"zoneId\":%u",
          battle_kind_name(b->kind), battle_style_name(b->style), (unsigned)b->zoneId);
    if (b->turn > 0) {
        j_fmt(j, ",\"turn\":%u", (unsigned)b->turn);
    }
    if (b->weather != 0 || b->weatherTurns != 0) {
        j_fmt(j, ",\"weather\":%u,\"weatherTurns\":%u",
              (unsigned)b->weather, (unsigned)b->weatherTurns);
    }
    if (b->fieldState != 0) {
        j_fmt(j, ",\"fieldState\":%u", (unsigned)b->fieldState);
    }
    if (b->fieldFlags != 0) {
        j_fmt(j, ",\"fieldFlags\":%u", (unsigned)b->fieldFlags);
        if (b->fieldFlags & NITRO_LS_FIELD_WAITING_CMD) {
            j_lit(j, ",\"waitingForCommand\":true");
        }
    }
    if (b->trainers[0] != 0) {
        j_fmt(j, ",\"trainers\":[%u", (unsigned)b->trainers[0]);
        if (b->trainers[1] != 0) {
            j_fmt(j, ",%u", (unsigned)b->trainers[1]);
        }
        j_raw(j, "]", 1);
    }
    j_lit(j, ",\"ally\":[");
    for (i = 0; i < b->allyCount && i < NITRO_LIVESYNC_MAX_BATTLE_ALLY; i++) {
        if (i > 0) {
            j_raw(j, ",", 1);
        }
        j_battle_mon(j, &b->ally[i]);
    }
    j_lit(j, "],\"foe\":[");
    for (i = 0; i < b->foeCount && i < NITRO_LIVESYNC_MAX_BATTLE_SIDE; i++) {
        if (i > 0) {
            j_raw(j, ",", 1);
        }
        j_battle_mon(j, &b->foe[i]);
    }
    j_raw(j, "]", 1);
}

static void j_battle_info(JsonOut *j, const NitroLiveSyncBattleInfo *b)
{
    j_raw(j, "{", 1);
    j_battle_info_fields(j, b);
    j_raw(j, "}", 1);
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

static void j_battle_mon_delta(JsonOut *j, const NitroLiveSyncBattleMon *prev, const NitroLiveSyncBattleMon *curr,
                               int diff)
{
    uint8_t mvLen = move_list_len(curr->moves);
    uint8_t i;

    j_fmt(j, "{\"i\":%u", (unsigned)curr->slot);
    if (diff & (1 << 0)) j_fmt(j, ",\"p\":%d", (int)curr->activeSlot);
    if (diff & (1 << 1)) j_fmt(j, ",\"h\":[%u,%u]", (unsigned)curr->hp, (unsigned)curr->maxHp);
    if (diff & (1 << 2)) j_fmt(j, ",\"st\":%u", (unsigned)curr->status);
    if (diff & (1 << 3)) j_fmt(j, ",\"lv\":%u", (unsigned)curr->level);
    if (diff & (1 << 4)) j_fmt(j, ",\"sp\":%u", (unsigned)curr->species);
    if (diff & (1 << 5)) j_fmt(j, ",\"fm\":%u", (unsigned)curr->form);
    if (diff & (1 << 6)) j_fmt(j, ",\"ab\":%u", (unsigned)curr->ability);
    if (diff & (1 << 7)) j_fmt(j, ",\"it\":%u", (unsigned)curr->heldItem);
    if (diff & (1 << 8)) j_fmt(j, ",\"fl\":%u", (unsigned)curr->flags);
    if (diff & (1 << 9)) {
        if (curr->types[0] == 0xFFu) {
            j_lit(j, ",\"tp\":[]");
        } else if (curr->types[1] == 0xFFu || curr->types[1] == curr->types[0]) {
            j_fmt(j, ",\"tp\":[%u]", (unsigned)curr->types[0]);
        } else {
            j_fmt(j, ",\"tp\":[%u,%u]", (unsigned)curr->types[0], (unsigned)curr->types[1]);
        }
    }
    if (diff & (1 << 10)) {
        j_fmt(j, ",\"bs\":[%u,%u,%u,%u,%u]",
              (unsigned)curr->stats[0], (unsigned)curr->stats[1], (unsigned)curr->stats[2],
              (unsigned)curr->stats[3], (unsigned)curr->stats[4]);
    }
    if (diff & (1 << 11)) {
        if (any_i8_nonzero(curr->stages, 7)) {
            j_fmt(j, ",\"sg\":[%d,%d,%d,%d,%d,%d,%d]",
                  (int)curr->stages[0], (int)curr->stages[1], (int)curr->stages[2], (int)curr->stages[3],
                  (int)curr->stages[4], (int)curr->stages[5], (int)curr->stages[6]);
        } else {
            j_lit(j, ",\"sg\":[]");
        }
    }
    if (diff & (1 << 12)) {
        j_lit(j, ",\"mv\":[");
        for (i = 0; i < mvLen; i++) {
            if (i > 0) j_raw(j, ",", 1);
            j_fmt(j, "%u", (unsigned)curr->moves[i]);
        }
        j_raw(j, "]", 1);
    }
    if (diff & ((1 << 12) | (1 << 13))) {
        j_lit(j, ",\"pp\":[");
        for (i = 0; i < mvLen; i++) {
            if (i > 0) j_raw(j, ",", 1);
            j_fmt(j, "%u", (unsigned)curr->pp[i]);
        }
        j_raw(j, "]", 1);
    }
    if ((diff & (1 << 14)) || ((diff & (1 << 12)) && any_u8_nonzero(curr->maxPp, mvLen))) {
        j_lit(j, ",\"mp\":[");
        for (i = 0; i < mvLen; i++) {
            if (i > 0) j_raw(j, ",", 1);
            j_fmt(j, "%u", (unsigned)curr->maxPp[i]);
        }
        j_raw(j, "]", 1);
    }
    if (diff & (1 << 15)) j_fmt(j, ",\"exp\":%lu", (unsigned long)curr->exp);
    if (diff & (1 << 16)) j_fmt(j, ",\"g\":%u", (unsigned)curr->gender);
    if (diff & (1 << 17)) j_fmt(j, ",\"sh\":%u", curr->shiny ? 1u : 0u);
    (void)prev;
    j_raw(j, "}", 1);
}

static void j_envelope(JsonOut *j, uint32_t seq, const char *session, const char *type)
{
    j_fmt(j, "{\"seq\":%lu,\"session\":", (unsigned long)seq);
    j_str(j, session != NULL ? session : "");
    j_lit(j, ",\"type\":");
    j_str(j, type);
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

int NitroLiveSync_WriteHelloCapsJson(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, const char *session,
                                     const char *platform, const char *game, const char *hostname,
                                     uint8_t boxCount, uint32_t capsMask)
{
    JsonOut j = { writeFn, ctx, 0 };

    j_envelope(&j, seq, session, "hello");
    j_fmt(&j, ",\"protocol\":%u,\"platform\":", (unsigned)NITRO_LIVESYNC_PROTOCOL_VERSION);
    j_str(&j, (platform != NULL && platform[0] != '\0') ? platform : "3ds");
    j_lit(&j, ",\"game\":");
    j_str(&j, game != NULL ? game : "black2");
    j_lit(&j, ",\"hostname\":");
    j_str(&j, hostname != NULL ? hostname : "pokebw.local");
    j_fmt(&j, ",\"boxCount\":%u,\"capabilities\":", (unsigned)boxCount);
    if (NitroLiveSync_WriteCapabilitiesJson(writeFn, ctx, capsMask) != 0) {
        j.err = -1;
    }
    j_raw(&j, "}", 1);
    return j.err;
}

int NitroLiveSync_WriteHelloJson(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, const char *session,
                                 const char *game, const char *hostname, uint8_t boxCount)
{
    return NitroLiveSync_WriteHelloCapsJson(writeFn, ctx, seq, session, "3ds", game, hostname,
                                            boxCount, NITRO_LS_CAPS_BASE);
}

int NitroLiveSync_WritePartyJson(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, const char *session,
                                 const NitroLiveSyncMon *party, uint8_t count)
{
    JsonOut j = { writeFn, ctx, 0 };
    uint8_t i;

    j_envelope(&j, seq, session, "party_changed");
    j_lit(&j, ",\"party\":[");
    for (i = 0; i < count && i < NITRO_LIVESYNC_MAX_PARTY; i++) {
        if (i > 0) {
            j_raw(&j, ",", 1);
        }
        j_mon(&j, &party[i], 1);
    }
    j_lit(&j, "]}");
    return j.err;
}

int NitroLiveSync_WriteBoxJson(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, const char *session,
                               const char *msgType, const NitroLiveSyncBox *box)
{
    JsonOut j = { writeFn, ctx, 0 };
    uint8_t i;

    if (box == NULL) {
        return -1;
    }
    j_envelope(&j, seq, session, msgType != NULL ? msgType : "box_data");
    j_fmt(&j, ",\"box\":%u,\"wallpaper\":%u,\"name\":", (unsigned)box->boxIndex, (unsigned)box->wallpaper);
    j_str(&j, box->name);
    j_lit(&j, ",\"mons\":[");
    for (i = 0; i < box->monCount && i < NITRO_LIVESYNC_BOX_SLOTS; i++) {
        if (i > 0) {
            j_raw(&j, ",", 1);
        }
        j_mon(&j, &box->mons[i], 0);
    }
    j_lit(&j, "]}");
    return j.err;
}

int NitroLiveSync_WritePlayerPosJson(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, const char *session,
                                     const NitroLiveSyncPlayerPos *pos)
{
    JsonOut j = { writeFn, ctx, 0 };

    if (pos == NULL) {
        return -1;
    }
    j_envelope(&j, seq, session, "player_position");
    j_fmt(&j, ",\"zoneId\":%u,\"x\":%ld,\"y\":%ld,\"z\":%ld,\"facing\":%u}",
          (unsigned)pos->zoneId, (long)pos->x, (long)pos->y, (long)pos->z, (unsigned)pos->facing);
    return j.err;
}

int NitroLiveSync_WriteEventJson(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, const char *session,
                                 const NitroLiveSyncEvent *ev)
{
    JsonOut j = { writeFn, ctx, 0 };

    if (ev == NULL) {
        return -1;
    }
    switch (ev->type) {
    case NITRO_LS_EVT_SAVE_LOADED:
        j_envelope(&j, seq, session, "save_loaded");
        j_raw(&j, "}", 1);
        break;
    case NITRO_LS_EVT_NEW_GAME:
        j_envelope(&j, seq, session, "new_game");
        j_raw(&j, "}", 1);
        break;
    case NITRO_LS_EVT_GAME_SAVED:
        j_envelope(&j, seq, session, "game_saved");
        j_raw(&j, "}", 1);
        break;
    case NITRO_LS_EVT_ZONE_CHANGED:
        j_envelope(&j, seq, session, "zone_changed");
        j_fmt(&j, ",\"zoneId\":%u,\"prevZoneId\":%u}", (unsigned)ev->u.zone.zoneId,
              (unsigned)ev->u.zone.prevZoneId);
        break;
    case NITRO_LS_EVT_DIFFICULTY_CHANGED:
        j_envelope(&j, seq, session, "difficulty_changed");
        j_fmt(&j, ",\"difficulty\":\"%s\"}", difficulty_name(ev->u.difficulty.difficulty));
        break;
    case NITRO_LS_EVT_STARTER_CHOSEN: {
        const char *sname = starter_name((int8_t)ev->u.starter.starter);
        j_envelope(&j, seq, session, "starter_chosen");
        j_lit(&j, ",\"starter\":");
        if (sname != NULL) {
            j_str(&j, sname);
        } else {
            j_lit(&j, "null");
        }
        j_fmt(&j, ",\"species\":%u,\"gender\":%u}", (unsigned)ev->u.starter.species,
              (unsigned)ev->u.starter.gender);
        break;
    }
    case NITRO_LS_EVT_BADGE_EARNED:
        j_envelope(&j, seq, session, "badge_earned");
        j_fmt(&j, ",\"region\":\"%s\",\"badge\":%u,\"unovaMask\":%u,\"johtoMask\":%u}",
              badge_region_name(ev->u.badge.region), (unsigned)ev->u.badge.badge,
              (unsigned)ev->u.badge.unovaMask, (unsigned)ev->u.badge.johtoMask);
        break;
    case NITRO_LS_EVT_FLAG_CHANGED:
        j_envelope(&j, seq, session, "flag_changed");
        j_fmt(&j, ",\"flagId\":%u,\"value\":%s}", (unsigned)ev->u.flag.flagId,
              ev->u.flag.value ? "true" : "false");
        break;
    case NITRO_LS_EVT_WORK_CHANGED:
        j_envelope(&j, seq, session, "work_changed");
        j_fmt(&j, ",\"workId\":%u,\"varId\":%u,\"oldValue\":%u,\"value\":%u}",
              (unsigned)ev->u.work.workId, (unsigned)ev->u.work.workId,
              (unsigned)ev->u.work.oldValue, (unsigned)ev->u.work.value);
        break;
    case NITRO_LS_EVT_SCRIPT_STARTED:
        j_envelope(&j, seq, session, "script_started");
        j_fmt(&j, ",\"zoneId\":%u,\"scriptId\":%u}", (unsigned)ev->u.script.zoneId,
              (unsigned)ev->u.script.scriptId);
        break;
    case NITRO_LS_EVT_WORLD_STATE_CHANGED:
        j_envelope(&j, seq, session, "world_state_changed");
        j_fmt(&j, ",\"season\":%u,\"seasonName\":\"%s\",\"timeOfDay\":%u}", (unsigned)ev->u.world.season,
              season_name(ev->u.world.season), (unsigned)ev->u.world.timeOfDay);
        break;
    case NITRO_LS_EVT_BATTLE_END:
        j_envelope(&j, seq, session, "battle_end");
        j_fmt(&j, ",\"result\":\"%s\",\"kind\":\"%s\"",
              battle_result_name(ev->u.battleEnd.result), battle_kind_name(ev->u.battleEnd.kind));
        if (ev->u.battleEnd.trainers[0] != 0) {
            j_fmt(&j, ",\"trainers\":[%u", (unsigned)ev->u.battleEnd.trainers[0]);
            if (ev->u.battleEnd.trainers[1] != 0) {
                j_fmt(&j, ",%u", (unsigned)ev->u.battleEnd.trainers[1]);
            }
            j_raw(&j, "]", 1);
        }
        j_raw(&j, "}", 1);
        break;
    case NITRO_LS_EVT_POKEMON_CAUGHT:
        j_envelope(&j, seq, session, "pokemon_caught");
        j_lit(&j, ",\"pokemon\":");
        j_mon(&j, &ev->u.monEvent.mon, ev->u.monEvent.destination == NITRO_LS_DEST_PARTY);
        j_fmt(&j, ",\"newDex\":%s,\"destination\":\"%s\",\"box\":%u,\"slot\":%u,\"zoneId\":%u}",
              ev->u.monEvent.newDex ? "true" : "false",
              ev->u.monEvent.destination == NITRO_LS_DEST_BOX ? "box" : "party",
              (unsigned)ev->u.monEvent.box, (unsigned)ev->u.monEvent.slot,
              (unsigned)ev->u.monEvent.zoneId);
        break;
    case NITRO_LS_EVT_POKEMON_RECEIVED:
        j_envelope(&j, seq, session, "pokemon_received");
        j_lit(&j, ",\"pokemon\":");
        j_mon(&j, &ev->u.monEvent.mon, ev->u.monEvent.destination == NITRO_LS_DEST_PARTY);
        j_fmt(&j, ",\"destination\":\"%s\",\"box\":%u,\"slot\":%u,\"zoneId\":%u}",
              ev->u.monEvent.destination == NITRO_LS_DEST_BOX ? "box" : "party",
              (unsigned)ev->u.monEvent.box, (unsigned)ev->u.monEvent.slot,
              (unsigned)ev->u.monEvent.zoneId);
        break;
    case NITRO_LS_EVT_POKEMON_EVOLVED:
        j_envelope(&j, seq, session, "pokemon_evolved");
        j_fmt(&j, ",\"slot\":%u,\"fromSpecies\":%u,\"toSpecies\":%u,\"gender\":%u",
              (unsigned)ev->u.evolve.slot, (unsigned)ev->u.evolve.fromSpecies,
              (unsigned)ev->u.evolve.toSpecies, (unsigned)ev->u.evolve.gender);
        if (ev->u.evolve.form != 0) {
            j_fmt(&j, ",\"form\":%u", (unsigned)ev->u.evolve.form);
        }
        if (ev->u.evolve.shiny) {
            j_lit(&j, ",\"shiny\":true");
        }
        j_raw(&j, "}", 1);
        break;
    case NITRO_LS_EVT_EGG_RECEIVED:
    case NITRO_LS_EVT_EGG_HATCHED:
        j_envelope(&j, seq, session, ev->type == NITRO_LS_EVT_EGG_HATCHED ? "egg_hatched" : "egg_received");
        j_fmt(&j, ",\"slot\":%u,\"species\":%u,\"form\":%u,\"gender\":%u,\"shiny\":%s,\"zoneId\":%u}",
              (unsigned)ev->u.egg.slot, (unsigned)ev->u.egg.species, (unsigned)ev->u.egg.form,
              (unsigned)ev->u.egg.gender, ev->u.egg.shiny ? "true" : "false", (unsigned)ev->u.egg.zoneId);
        break;
    case NITRO_LS_EVT_DEX_SEEN:
        j_envelope(&j, seq, session, "dex_seen");
        j_fmt(&j, ",\"species\":%u,\"form\":%u,\"gender\":%u,\"shiny\":%s}",
              (unsigned)ev->u.dexSeen.species, (unsigned)ev->u.dexSeen.form,
              (unsigned)ev->u.dexSeen.gender, ev->u.dexSeen.shiny ? "true" : "false");
        break;
    case NITRO_LS_EVT_ITEM_OBTAINED:
    case NITRO_LS_EVT_ITEM_USED:
        j_envelope(&j, seq, session, ev->type == NITRO_LS_EVT_ITEM_OBTAINED ? "item_obtained" : "item_used");
        j_fmt(&j, ",\"itemId\":%u,\"delta\":%ld,\"total\":%u,\"zoneId\":%u}",
              (unsigned)ev->u.item.itemId, (long)ev->u.item.delta, (unsigned)ev->u.item.total,
              (unsigned)ev->u.item.zoneId);
        break;
    case NITRO_LS_EVT_GROTTO_VISITED:
        j_envelope(&j, seq, session, "grotto_visited");
        j_fmt(&j, ",\"grottoId\":%u,\"visitedMask\":%lu}",
              (unsigned)ev->u.grotto.grottoId, (unsigned long)ev->u.grotto.visitedMask);
        break;
    case NITRO_LS_EVT_NPC_TRADE_COMPLETED:
        j_envelope(&j, seq, session, "npc_trade_completed");
        j_fmt(&j, ",\"tradeId\":%u,\"species\":%u,\"gender\":%u",
              (unsigned)ev->u.npcTrade.tradeId, (unsigned)ev->u.npcTrade.species,
              (unsigned)ev->u.npcTrade.gender);
        if (ev->u.npcTrade.form != 0) {
            j_fmt(&j, ",\"form\":%u", (unsigned)ev->u.npcTrade.form);
        }
        if (ev->u.npcTrade.shiny) {
            j_lit(&j, ",\"shiny\":true");
        }
        j_fmt(&j, ",\"zoneId\":%u}", (unsigned)ev->u.npcTrade.zoneId);
        break;
    default:
        return -1;
    }
    return j.err;
}

int NitroLiveSync_WriteBattleStartJson(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, const char *session,
                                       const NitroLiveSyncBattleInfo *battle)
{
    JsonOut j = { writeFn, ctx, 0 };

    if (battle == NULL) {
        return -1;
    }
    j_envelope(&j, seq, session, "battle_start");
    j_raw(&j, ",", 1);
    j_battle_info_fields(&j, battle);
    j_raw(&j, "}", 1);
    return j.err;
}

int NitroLiveSync_BattleHasDiff(const NitroLiveSyncBattleInfo *prev, const NitroLiveSyncBattleInfo *curr)
{
    uint8_t i;

    if (curr == NULL) {
        return 0;
    }
    if (prev == NULL) {
        return 1;
    }
    if (prev->turn != curr->turn || prev->allyCount != curr->allyCount || prev->foeCount != curr->foeCount ||
        prev->weather != curr->weather || prev->weatherTurns != curr->weatherTurns ||
        prev->fieldState != curr->fieldState || prev->fieldFlags != curr->fieldFlags) {
        return 1;
    }
    for (i = 0; i < curr->allyCount && i < NITRO_LIVESYNC_MAX_BATTLE_ALLY; i++) {
        if (bmon_diff_mask(&prev->ally[i], &curr->ally[i]) != 0) {
            return 1;
        }
    }
    for (i = 0; i < curr->foeCount && i < NITRO_LIVESYNC_MAX_BATTLE_SIDE; i++) {
        if (bmon_diff_mask(&prev->foe[i], &curr->foe[i]) != 0) {
            return 1;
        }
    }
    return 0;
}

int NitroLiveSync_WriteBattleUpdateJson(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, const char *session,
                                        const NitroLiveSyncBattleInfo *prev, const NitroLiveSyncBattleInfo *curr)
{
    JsonOut j = { writeFn, ctx, 0 };
    uint8_t i;
    int anyAlly = 0;
    int anyFoe = 0;

    if (curr == NULL) {
        return -1;
    }
    if (prev == NULL) {
        return NitroLiveSync_WriteBattleStartJson(writeFn, ctx, seq, session, curr);
    }

    j_envelope(&j, seq, session, "battle_update");
    if (prev->turn != curr->turn) {
        j_fmt(&j, ",\"turn\":%u", (unsigned)curr->turn);
    }
    if (prev->weather != curr->weather || prev->weatherTurns != curr->weatherTurns) {
        j_fmt(&j, ",\"weather\":%u,\"weatherTurns\":%u",
              (unsigned)curr->weather, (unsigned)curr->weatherTurns);
    }
    if (prev->fieldState != curr->fieldState) {
        j_fmt(&j, ",\"fieldState\":%u", (unsigned)curr->fieldState);
    }
    if (prev->fieldFlags != curr->fieldFlags) {
        j_fmt(&j, ",\"fieldFlags\":%u,\"waitingForCommand\":%s",
              (unsigned)curr->fieldFlags,
              (curr->fieldFlags & NITRO_LS_FIELD_WAITING_CMD) ? "true" : "false");
    }

    for (i = 0; i < curr->allyCount && i < NITRO_LIVESYNC_MAX_BATTLE_ALLY; i++) {
        int isNew = (i >= prev->allyCount);
        int diff = isNew ? 1 : bmon_diff_mask(&prev->ally[i], &curr->ally[i]);
        if (diff != 0) {
            if (!anyAlly) {
                j_lit(&j, ",\"a\":[");
                anyAlly = 1;
            } else {
                j_raw(&j, ",", 1);
            }
            if (isNew) {
                j_battle_mon(&j, &curr->ally[i]);
            } else {
                j_battle_mon_delta(&j, &prev->ally[i], &curr->ally[i], diff);
            }
        }
    }
    if (anyAlly) {
        j_raw(&j, "]", 1);
    }

    for (i = 0; i < curr->foeCount && i < NITRO_LIVESYNC_MAX_BATTLE_SIDE; i++) {
        int isNew = (i >= prev->foeCount);
        int diff = isNew ? 1 : bmon_diff_mask(&prev->foe[i], &curr->foe[i]);
        if (diff != 0) {
            if (!anyFoe) {
                j_lit(&j, ",\"f\":[");
                anyFoe = 1;
            } else {
                j_raw(&j, ",", 1);
            }
            if (isNew) {
                j_battle_mon(&j, &curr->foe[i]);
            } else {
                j_battle_mon_delta(&j, &prev->foe[i], &curr->foe[i], diff);
            }
        }
    }
    if (anyFoe) {
        j_raw(&j, "]", 1);
    }

    j_raw(&j, "}", 1);
    return j.err;
}

int NitroLiveSync_WriteSnapshotJson(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, const char *session,
                                    const NitroLiveSyncSnapshot *s)
{
    JsonOut j = { writeFn, ctx, 0 };
    uint32_t i;
    const char *sname;

    if (s == NULL) {
        return -1;
    }

    j_envelope(&j, seq, session, "snapshot");
    j_fmt(&j, ",\"inGame\":%s,\"game\":", s->inGame ? "true" : "false");
    j_str(&j, s->game[0] != '\0' ? s->game : "black2");

    if (!s->inGame) {
        j_raw(&j, "}", 1);
        return j.err;
    }

    /* Trainer & metadata */
    j_lit(&j, ",\"trainer\":{\"name\":");
    j_str(&j, s->trainerName);
    j_fmt(&j, ",\"tid\":%u,\"sid\":%u,\"gender\":%u,\"money\":%lu,\"playSeconds\":%lu}",
          (unsigned)s->tid, (unsigned)s->sid, (unsigned)s->gender,
          (unsigned long)s->money, (unsigned long)s->playSeconds);
    j_fmt(&j, ",\"difficulty\":\"%s\",\"starter\":", difficulty_name(s->difficulty));
    sname = starter_name(s->starter);
    if (sname != NULL) {
        j_str(&j, sname);
    } else {
        j_lit(&j, "null");
    }
    j_fmt(&j, ",\"zoneId\":%u,\"season\":%u,\"seasonName\":\"%s\",\"timeOfDay\":%u",
          (unsigned)s->zoneId, (unsigned)s->season, season_name(s->season), (unsigned)s->timeOfDay);
    if (s->hasPlayerPos) {
        j_fmt(&j, ",\"playerPos\":{\"zoneId\":%u,\"x\":%ld,\"y\":%ld,\"z\":%ld,\"facing\":%u}",
              (unsigned)s->playerPos.zoneId, (long)s->playerPos.x, (long)s->playerPos.y,
              (long)s->playerPos.z, (unsigned)s->playerPos.facing);
    }
    if (s->levelCap > 0u) {
        j_fmt(&j, ",\"levelCap\":%u", (unsigned)s->levelCap);
    }
    if (s->nuzlocke) {
        j_lit(&j, ",\"nuzlocke\":true");
    }
    if (s->hasLocation) {
        j_fmt(&j, ",\"location\":{\"zoneId\":%u,\"gridX\":%d,\"gridY\":%d,\"gridZ\":%d,\"facing\":%u,\"weather\":%u}",
              (unsigned)s->zoneId, (int)s->gridX, (int)s->gridY, (int)s->gridZ,
              (unsigned)s->facing, (unsigned)s->fieldWeather);
    }

    if (s->hasTower) {
        j_fmt(&j, ",\"tower\":{\"black\":%u,\"white\":%u,\"run\":", (unsigned)s->towerBlack, (unsigned)s->towerWhite);
        if (s->towerRunning) {
            j_fmt(&j, "{\"floor\":%u,\"room\":%u,\"flags\":[", (unsigned)s->towerFloor, (unsigned)s->towerRoom);
            for (i = 0; i < 5; ++i) {
                j_fmt(&j, "%s%lu", i ? "," : "", (unsigned long)s->towerFlags[i]);
            }
            j_lit(&j, "]}");
        } else {
            j_lit(&j, "null");
        }
        j_lit(&j, "}");
    }

    /* Badges & leagues */
    j_fmt(&j, ",\"badges\":{\"unovaMask\":%u,\"johtoMask\":%u,\"firstLeague\":%s,\"johtoLeague\":%s}",
          (unsigned)s->unovaBadgeMask, (unsigned)s->johtoBadgeMask,
          s->firstLeague ? "true" : "false", s->johtoLeague ? "true" : "false");

    /* Party */
    j_lit(&j, ",\"party\":[");
    for (i = 0; i < s->partyCount && i < NITRO_LIVESYNC_MAX_PARTY; i++) {
        if (i > 0) {
            j_raw(&j, ",", 1);
        }
        j_mon(&j, &s->party[i], 1);
    }
    j_raw(&j, "]", 1);

    /* Pokédex */
    j_lit(&j, ",\"dex\":{\"vanilla\":");
    if (s->hasVanillaDex) {
        j_lit(&j, "{\"caughtHex\":");
        j_hex(&j, s->vanillaCaught, sizeof(s->vanillaCaught));
        j_lit(&j, ",\"seenMaleHex\":");
        j_hex(&j, s->vanillaSeen[0], sizeof(s->vanillaSeen[0]));
        j_lit(&j, ",\"seenFemaleHex\":");
        j_hex(&j, s->vanillaSeen[1], sizeof(s->vanillaSeen[1]));
        j_lit(&j, ",\"seenShinyMaleHex\":");
        j_hex(&j, s->vanillaSeen[2], sizeof(s->vanillaSeen[2]));
        j_lit(&j, ",\"seenShinyFemaleHex\":");
        j_hex(&j, s->vanillaSeen[3], sizeof(s->vanillaSeen[3]));
        j_lit(&j, ",\"seenFormsHex\":");
        j_hex(&j, s->vanillaSeenForms[0], sizeof(s->vanillaSeenForms[0]));
        j_lit(&j, ",\"seenShinyFormsHex\":");
        j_hex(&j, s->vanillaSeenForms[1], sizeof(s->vanillaSeenForms[1]));
        j_raw(&j, "}", 1);
    } else {
        j_lit(&j, "null");
    }

    j_lit(&j, ",\"extended\":");
    if (s->hasExtDex && s->extDexBytes <= sizeof(s->extCaught)) {
        j_lit(&j, "{\"caughtHex\":");
        j_hex(&j, s->extCaught, s->extDexBytes);
        j_lit(&j, ",\"seenMaleHex\":");
        j_hex(&j, s->extSeen[0], s->extDexBytes);
        j_lit(&j, ",\"seenFemaleHex\":");
        j_hex(&j, s->extSeen[1], s->extDexBytes);
        j_lit(&j, ",\"seenShinyMaleHex\":");
        j_hex(&j, s->extSeen[2], s->extDexBytes);
        j_lit(&j, ",\"seenShinyFemaleHex\":");
        j_hex(&j, s->extSeen[3], s->extDexBytes);
        j_lit(&j, ",\"forms\":[");
        for (i = 0; i < s->extFormCount && i < NITRO_LIVESYNC_MAX_EXT_FORMS; i++) {
            if (i > 0) {
                j_raw(&j, ",", 1);
            }
            j_fmt(&j, "{\"species\":%u,\"normalMask\":%lu,\"shinyMask\":%lu}",
                  (unsigned)s->extForms[i].species, (unsigned long)s->extForms[i].normalMask,
                  (unsigned long)s->extForms[i].shinyMask);
        }
        j_lit(&j, "]}");
    } else {
        j_lit(&j, "null");
    }
    j_raw(&j, "}", 1);

    /* Bag & extra TMs */
    j_lit(&j, ",\"bag\":{");
    for (i = 0; i < s->bagCount && i < NITRO_LIVESYNC_MAX_BAG_ITEMS; i++) {
        if (i > 0) {
            j_raw(&j, ",", 1);
        }
        j_fmt(&j, "\"%u\":%u", (unsigned)s->bag[i].id, (unsigned)s->bag[i].count);
    }
    j_lit(&j, "},\"extraTmHex\":");
    j_hex(&j, s->extraTm, s->extraTmLen <= sizeof(s->extraTm) ? s->extraTmLen : sizeof(s->extraTm));

    /* Flags & works */
    j_lit(&j, ",\"flags\":{\"standardHex\":");
    j_hex(&j, s->stdFlags, s->stdFlagsLen <= sizeof(s->stdFlags) ? s->stdFlagsLen : sizeof(s->stdFlags));
    j_lit(&j, ",\"extHex\":");
    j_hex(&j, s->extFlags, s->extFlagsLen <= sizeof(s->extFlags) ? s->extFlagsLen : sizeof(s->extFlags));
    j_lit(&j, ",\"regionalHex\":");
    j_hex(&j, s->rgnFlags, s->rgnFlagsLen <= sizeof(s->rgnFlags) ? s->rgnFlagsLen : sizeof(s->rgnFlags));
    j_lit(&j, ",\"regionalExtraHex\":");
    j_hex(&j, s->rgnExtraFlags,
          s->rgnExtraFlagsLen <= sizeof(s->rgnExtraFlags) ? s->rgnExtraFlagsLen : sizeof(s->rgnExtraFlags));
    j_lit(&j, "},\"works\":{\"standardHex\":");
    j_hex_u16_le(&j, s->stdWorks, s->stdWorksCount <= 431u ? s->stdWorksCount : 431u);
    j_lit(&j, ",\"extHex\":");
    j_hex_u16_le(&j, s->extWorks, s->extWorksCount <= 128u ? s->extWorksCount : 128u);
    j_lit(&j, ",\"regionalHex\":");
    j_hex_u16_le(&j, s->rgnWorks, s->rgnWorksCount <= 256u ? s->rgnWorksCount : 256u);
    j_lit(&j, ",\"highHex\":");
    j_hex_u16_le(&j, s->highWorks, s->highWorksCount <= 64u ? s->highWorksCount : 64u);
    j_lit(&j, "},\"vars\":{");
    {
        uint32_t firstVar = 1u;
        uint32_t nStd = s->stdWorksCount <= 431u ? s->stdWorksCount : 431u;
        uint32_t nExt = s->extWorksCount <= 128u ? s->extWorksCount : 128u;
        uint32_t nHigh = s->highWorksCount <= 64u ? s->highWorksCount : 64u;
        uint32_t nRgn = s->rgnWorksCount <= 256u ? s->rgnWorksCount : 256u;

        /* Skip volatile local scratch 0x4000..0x401F */
        for (i = 32u; i < nStd; i++) {
            if (s->stdWorks[i] != 0u) {
                if (!firstVar) j_raw(&j, ",", 1);
                firstVar = 0u;
                j_fmt(&j, "\"%u\":%u", (unsigned)(0x4000u + i), (unsigned)s->stdWorks[i]);
            }
        }
        for (i = 0u; i < nExt; i++) {
            if (s->extWorks[i] != 0u) {
                if (!firstVar) j_raw(&j, ",", 1);
                firstVar = 0u;
                j_fmt(&j, "\"%u\":%u", (unsigned)(0x5000u + i), (unsigned)s->extWorks[i]);
            }
        }
        for (i = 0u; i < nHigh; i++) {
            if (s->highWorks[i] != 0u) {
                if (!firstVar) j_raw(&j, ",", 1);
                firstVar = 0u;
                j_fmt(&j, "\"%u\":%u", (unsigned)(0x5080u + i), (unsigned)s->highWorks[i]);
            }
        }
        for (i = 0u; i < nRgn; i++) {
            if (s->rgnWorks[i] != 0u) {
                if (!firstVar) j_raw(&j, ",", 1);
                firstVar = 0u;
                j_fmt(&j, "\"%u\":%u", (unsigned)(0x5100u + i), (unsigned)s->rgnWorks[i]);
            }
        }
    }
    j_raw(&j, "}", 1);

    /* PC boxes metadata */
    {
        uint8_t total = s->boxesTotal <= NITRO_LIVESYNC_MAX_BOXES ? s->boxesTotal : NITRO_LIVESYNC_MAX_BOXES;

        j_fmt(&j, ",\"boxesMeta\":{\"total\":%u,\"unlocked\":%u,\"occupiedCounts\":[",
              (unsigned)total, (unsigned)s->boxesUnlocked);
        for (i = 0; i < total; i++) {
            if (i > 0) {
                j_raw(&j, ",", 1);
            }
            j_fmt(&j, "%u", (unsigned)s->boxOccupiedCounts[i]);
        }
        j_lit(&j, "],\"wallpapers\":[");
        for (i = 0; i < total; i++) {
            if (i > 0) {
                j_raw(&j, ",", 1);
            }
            j_fmt(&j, "%u", (unsigned)s->boxWallpapers[i]);
        }
        j_lit(&j, "],\"names\":[");
        for (i = 0; i < total; i++) {
            if (i > 0) {
                j_raw(&j, ",", 1);
            }
            j_str(&j, s->boxNames[i]);
        }
        j_lit(&j, "]}");
    }

    /* Owned summary (shinies, forms, PC held items for Mega/G-Max) */
    j_lit(&j, ",\"ownedSummary\":{\"shinies\":[");
    for (i = 0; i < s->ownedShinyCount && i < NITRO_LIVESYNC_MAX_OWNED_SHINY; i++) {
        if (i > 0) {
            j_raw(&j, ",", 1);
        }
        j_fmt(&j, "{\"species\":%u,\"form\":%u,\"gender\":%u,\"box\":%u,\"slot\":%u}",
              (unsigned)s->ownedShinies[i].species, (unsigned)s->ownedShinies[i].form,
              (unsigned)s->ownedShinies[i].gender, (unsigned)s->ownedShinies[i].box,
              (unsigned)s->ownedShinies[i].slot);
    }
    j_lit(&j, "],\"forms\":[");
    for (i = 0; i < s->ownedFormCount && i < NITRO_LIVESYNC_MAX_OWNED_FORMS; i++) {
        if (i > 0) {
            j_raw(&j, ",", 1);
        }
        j_fmt(&j, "{\"species\":%u,\"form\":%u,\"shiny\":%s}",
              (unsigned)s->ownedForms[i].species, (unsigned)s->ownedForms[i].form,
              s->ownedForms[i].shiny ? "true" : "false");
    }
    j_lit(&j, "],\"pcHeldItems\":[");
    for (i = 0; i < s->pcHeldItemCount && i < NITRO_LIVESYNC_MAX_PC_HELD; i++) {
        if (i > 0) {
            j_raw(&j, ",", 1);
        }
        j_fmt(&j, "%u", (unsigned)s->pcHeldItems[i]);
    }
    j_lit(&j, "]}");

    /* Active battle */
    j_lit(&j, ",\"activeBattle\":");
    if (s->hasActiveBattle) {
        j_battle_info(&j, &s->activeBattle);
    } else {
        j_lit(&j, "null");
    }

    /* Hidden Grottos (20 grottos, IDs 0..19) */
    j_fmt(&j, ",\"grottos\":{\"visitedMask\":%lu,\"filledMask\":%lu,\"currentGrottoId\":",
          (unsigned long)(s->grottoVisitedMask & 0xFFFFFu),
          (unsigned long)(s->grottoFilledMask & 0xFFFFFu));
    if (s->currentGrottoId >= 0 && s->currentGrottoId < 20) {
        j_fmt(&j, "%d}", (int)s->currentGrottoId);
    } else {
        j_lit(&j, "null}");
    }

    /* In-game & Xtransceiver trades */
    j_fmt(&j,
          ",\"trades\":{\"xtransceiverCounter\":%u,\"xtransceiverBase\":%u,"
          "\"xtransceiverCallCount\":%u,\"xtransceiverMeeting\":%u",
          (unsigned)s->xtransceiverCounter, (unsigned)s->xtransceiverBase,
          (unsigned)s->xtransceiverCallCount, (unsigned)s->xtransceiverMeeting);
    j_fmt(&j,
          ",\"xtransceiverMet\":%s,\"xtransceiverHasSpecies\":%s,"
          "\"xtransceiverLastSpecies\":%u,\"xtransceiverCompletedMask\":%lu,"
          "\"fieldTradedMask\":%u}",
          s->xtransceiverMet ? "true" : "false", s->xtransceiverHasSpecies ? "true" : "false",
          (unsigned)s->xtransceiverLastSpecies,
          (unsigned long)(s->xtransceiverCompletedMask & 0xFFFFFFu),
          (unsigned)(s->fieldTradedMask & 0x0Fu));

    /* Vol. III Trilogy state (only emitted when running boundless-vol3) */
    if (s->hasVol3) {
        const char *bw1Sname = starter_name(s->vol3Bw1Starter);
        j_fmt(&j,
              ",\"vol3\":{\"version\":%u,\"generation\":%llu,\"era\":\"%s\","
              "\"bw1Started\":%s,\"bw1Completed\":%s,\"campaignStage\":%u,"
              "\"ideologyChoice\":%u,\"irisCleared\":%s,\"bw1BadgeMask\":%u,\"bw1Starter\":",
              (unsigned)s->vol3Version, (unsigned long long)s->vol3Generation,
              s->vol3Era == 1u ? "bw1" : "bw2",
              s->vol3Bw1Started ? "true" : "false",
              s->vol3Bw1Completed ? "true" : "false",
              (unsigned)s->vol3CampaignStage,
              (unsigned)s->vol3IdeologyChoice,
              s->vol3IrisCleared ? "true" : "false",
              (unsigned)s->vol3Bw1BadgeMask);
        if (bw1Sname != NULL) {
            j_str(&j, bw1Sname);
        } else {
            j_lit(&j, "null");
        }
        j_fmt(&j,
              ",\"bw1MegaRingClaimed\":%s,\"bw1LibertyPassClaimed\":%s,"
              "\"bw1E4Cleared\":%s,\"bw1MegaStoneCount\":%u,\"bw1MegaStones\":[",
              s->vol3Bw1MegaRingClaimed ? "true" : "false",
              s->vol3Bw1LibertyPassClaimed ? "true" : "false",
              s->vol3Bw1E4Cleared ? "true" : "false",
              (unsigned)s->vol3Bw1MegaStoneCount);
        for (i = 0; i < s->vol3Bw1MegaStoneCount && i < 16u; i++) {
            if (i > 0) j_raw(&j, ",", 1);
            j_fmt(&j, "%u", (unsigned)s->vol3Bw1MegaStones[i]);
        }
        j_lit(&j, "],\"bw1PlayerName\":");
        j_str(&j, s->vol3Bw1PlayerName);
        j_fmt(&j,
              ",\"memoryLinkActive\":%s,\"vaultUnlocked\":%s,"
              "\"vaultMonCount\":%u,\"vaultClaimedCount\":%u,"
              "\"act2FractureVaultActive\":%s,\"dexSnapshotFlags\":%u,"
              "\"caughtStaticsLo\":%lu,\"caughtStaticsHi\":%lu,\"bw1FlagsHex\":",
              s->vol3MemoryLinkActive ? "true" : "false",
              s->vol3VaultUnlocked ? "true" : "false",
              (unsigned)s->vol3VaultMonCount,
              (unsigned)s->vol3VaultClaimedCount,
              s->vol3Act2FractureVaultActive ? "true" : "false",
              (unsigned)s->vol3DexSnapshotFlags,
              (unsigned long)(s->vol3CaughtStatics & 0xFFFFFFFFu),
              (unsigned long)((s->vol3CaughtStatics >> 32) & 0xFFFFFFFFu));
        j_hex(&j, s->vol3Bw1Flags,
              s->vol3Bw1FlagsLen <= sizeof(s->vol3Bw1Flags) ? s->vol3Bw1FlagsLen : sizeof(s->vol3Bw1Flags));
        j_lit(&j, ",\"bw1WorksHex\":");
        j_hex_u16_le(&j, s->vol3Bw1Works,
                     s->vol3Bw1WorksCount <= 512u ? s->vol3Bw1WorksCount : 512u);
        j_raw(&j, "}", 1);
    }

    j_raw(&j, "}", 1);
    return j.err;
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
