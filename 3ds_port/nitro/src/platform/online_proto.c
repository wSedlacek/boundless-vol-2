/*
 * Portable Online Services codec (Mystery Gift, Boundless GTS, Wonder Trade, Direct Trade).
 * Host-compiled with -std=c99 -O2 -Wall -Wextra -Werror in tests/test_online_services.py.
 */
#include <nitro_port_online.h>

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void safe_copy(char *dst, size_t cap, const char *src, size_t srcLen)
{
    size_t n;
    if (cap == 0) return;
    n = srcLen < cap - 1 ? srcLen : cap - 1;
    if (n > 0 && src != NULL) memcpy(dst, src, n);
    dst[n] = '\0';
}

static int hex_nibble(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

size_t NitroOnline_HexEncode(const uint8_t *src, size_t len, char *out, size_t outCap)
{
    static const char kHex[] = "0123456789abcdef";
    size_t i;
    if (src == NULL || out == NULL || outCap < len * 2u + 1u) {
        return 0;
    }
    for (i = 0; i < len; i++) {
        out[i * 2u] = kHex[src[i] >> 4];
        out[i * 2u + 1u] = kHex[src[i] & 0x0Fu];
    }
    out[len * 2u] = '\0';
    return len * 2u;
}

int NitroOnline_HexDecode(const char *hex, uint8_t *out, size_t expectedBytes)
{
    size_t i;
    if (hex == NULL || out == NULL) return -1;
    if (strlen(hex) < expectedBytes * 2u) return -1;
    for (i = 0; i < expectedBytes; i++) {
        int hi = hex_nibble(hex[i * 2u]);
        int lo = hex_nibble(hex[i * 2u + 1u]);
        if (hi < 0 || lo < 0) return -1;
        out[i] = (uint8_t)((hi << 4) | lo);
    }
    return 0;
}

/* ---- Zero-malloc JSON traversal helpers ---- */

static const char *skip_ws(const char *p, const char *end)
{
    while (p < end && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) p++;
    return p;
}

static const char *skip_val(const char *p, const char *end)
{
    p = skip_ws(p, end);
    if (p >= end) return end;
    if (*p == '"') {
        p++;
        while (p < end) {
            if (*p == '\\' && p + 1 < end) p += 2;
            else if (*p == '"') return p + 1;
            else p++;
        }
        return end;
    }
    if (*p == '{' || *p == '[') {
        int depth = 0, inStr = 0;
        while (p < end) {
            if (inStr) {
                if (*p == '\\' && p + 1 < end) { p += 2; continue; }
                if (*p == '"') inStr = 0;
            } else {
                if (*p == '"') inStr = 1;
                else if (*p == '{' || *p == '[') depth++;
                else if (*p == '}' || *p == ']') {
                    if (--depth == 0) return p + 1;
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

static const char *find_key(const char *s, const char *e, const char *key, const char **outEnd)
{
    const char *p = skip_ws(s, e);
    size_t klen = strlen(key);
    if (p >= e || *p != '{') return NULL;
    p++;
    while (p < e) {
        const char *ks, *ke, *vs, *ve;
        p = skip_ws(p, e);
        if (p >= e || *p == '}') return NULL;
        if (*p == ',') { p++; continue; }
        if (*p != '"') return NULL;
        ks = p + 1;
        ke = skip_val(p, e);
        if (ke <= ks) return NULL;
        p = skip_ws(ke, e);
        if (p >= e || *p != ':') return NULL;
        vs = skip_ws(p + 1, e);
        ve = skip_val(vs, e);
        if ((size_t)((ke - 1) - ks) == klen && memcmp(ks, key, klen) == 0) {
            if (outEnd) *outEnd = ve;
            return vs;
        }
        p = ve;
    }
    return NULL;
}

static int j_str(const char *s, const char *e, const char *key, char *out, size_t cap)
{
    const char *ve = NULL;
    const char *vs = find_key(s, e, key, &ve);
    size_t pos = 0;
    if (vs == NULL || vs >= ve || *vs != '"' || cap == 0) return 0;
    vs++;
    while (vs < ve - 1 && pos + 1 < cap) {
        if (*vs == '\\' && vs + 1 < ve - 1) {
            vs++;
            if (*vs == 'n') { out[pos++] = '\n'; vs++; continue; }
        }
        out[pos++] = *vs++;
    }
    out[pos] = '\0';
    return 1;
}

static int j_i32(const char *s, const char *e, const char *key, int32_t *out)
{
    const char *ve = NULL;
    const char *vs = find_key(s, e, key, &ve);
    char num[24];
    char *ep = NULL;
    long v;
    if (vs == NULL || vs >= ve) return 0;
    if (*vs != '-' && !(*vs >= '0' && *vs <= '9')) return 0;
    safe_copy(num, sizeof(num), vs, (size_t)(ve - vs));
    v = strtol(num, &ep, 10);
    if (ep == num) return 0;
    *out = (int32_t)v;
    return 1;
}

static int j_bool(const char *s, const char *e, const char *key, uint8_t *out)
{
    const char *ve = NULL;
    const char *vs = find_key(s, e, key, &ve);
    if (vs == NULL || vs >= ve) return 0;
    if (ve - vs >= 4 && memcmp(vs, "true", 4) == 0) { *out = 1; return 1; }
    if (ve - vs >= 5 && memcmp(vs, "false", 5) == 0) { *out = 0; return 1; }
    return 0;
}

/* ---- Mystery Gift parser ---- */

int NitroOnline_ParseGiftNextJson(const char *json, size_t len, NitroOnlineGift *out)
{
    const char *end = json + len;
    const char *gs, *ge = NULL;
    uint8_t found = 0;
    int32_t v = 0;
    char kindStr[24];
    char pgfHex[NITRO_ONLINE_PGF_BYTES * 2u + 8u];

    if (json == NULL || out == NULL) return -1;
    memset(out, 0, sizeof(*out));
    if (!j_bool(json, end, "found", &found)) return -1;
    if (!found) {
        out->found = 0;
        return 0;
    }
    gs = find_key(json, end, "gift", &ge);
    if (gs == NULL || *gs != '{') return -1;

    out->found = 1;
    out->once = 1;
    if (j_i32(gs, ge, "id", &v)) out->id = (uint16_t)v;
    if (j_str(gs, ge, "kind", kindStr, sizeof(kindStr))) {
        if (strcmp(kindStr, "pokemon") == 0) out->kind = NITRO_ONLINE_GIFT_POKEMON;
        else if (strcmp(kindStr, "item") == 0) out->kind = NITRO_ONLINE_GIFT_ITEM;
    }
    j_str(gs, ge, "title", out->title, sizeof(out->title));
    j_str(gs, ge, "text", out->text, sizeof(out->text));
    j_str(gs, ge, "otName", out->otName, sizeof(out->otName));
    if (j_i32(gs, ge, "species", &v)) out->species = (uint16_t)v;
    if (j_i32(gs, ge, "form", &v)) out->form = (uint8_t)v;
    if (j_i32(gs, ge, "level", &v)) out->level = (uint8_t)v;
    j_bool(gs, ge, "shiny", &out->shiny);
    if (j_i32(gs, ge, "item", &v)) out->item = (uint16_t)v;
    if (j_i32(gs, ge, "ball", &v)) out->ball = (uint8_t)v;
    if (j_i32(gs, ge, "abilityType", &v)) out->abilityType = (uint8_t)v;
    j_bool(gs, ge, "once", &out->once);
    j_bool(gs, ge, "isEgg", &out->isEgg);
    j_bool(gs, ge, "special", &out->special);
    j_bool(gs, ge, "perfectIvs", &out->perfectIvs);
    if (j_i32(gs, ge, "language", &v)) out->language = (uint8_t)v;
    if (j_i32(gs, ge, "ribbonMask", &v)) out->ribbonMask = (uint16_t)v;
    if (j_i32(gs, ge, "trainerId", &v)) out->trainerId = (uint32_t)v;

    {
        const char *me = NULL;
        const char *ms = find_key(gs, ge, "moves", &me);
        if (ms != NULL && *ms == '[') {
            const char *p = ms + 1;
            int idx = 0;
            while (p < me && idx < 4) {
                p = skip_ws(p, me);
                if (p >= me || *p == ']') break;
                if (*p == ',') { p++; continue; }
                {
                    const char *ve = skip_val(p, me);
                    char num[16];
                    safe_copy(num, sizeof(num), p, (size_t)(ve - p));
                    out->moves[idx++] = (uint16_t)strtol(num, NULL, 10);
                    p = ve;
                }
            }
        }
    }

    if (j_str(gs, ge, "pgfHex", pgfHex, sizeof(pgfHex)) && strlen(pgfHex) == NITRO_ONLINE_PGF_BYTES * 2u) {
        if (NitroOnline_HexDecode(pgfHex, out->pgf, NITRO_ONLINE_PGF_BYTES) == 0) {
            out->hasPgf = 1;
        }
    }
    return 0;
}

/* ---- GTS parsers ---- */

int NitroOnline_ParseGtsSearchJson(const char *json, size_t len,
                                   NitroOnlineGtsEntry out[NITRO_ONLINE_MAX_GTS_HITS], uint8_t *outCount)
{
    const char *end = json + len;
    const char *ae = NULL;
    const char *as;
    uint8_t n = 0;

    if (json == NULL || out == NULL || outCount == NULL) return -1;
    memset(out, 0, sizeof(NitroOnlineGtsEntry) * NITRO_ONLINE_MAX_GTS_HITS);
    *outCount = 0;
    as = find_key(json, end, "listings", &ae);
    if (as == NULL || *as != '[') return -1;

    {
        const char *p = as + 1;
        while (p < ae && n < NITRO_ONLINE_MAX_GTS_HITS) {
            p = skip_ws(p, ae);
            if (p >= ae || *p == ']') break;
            if (*p == ',') { p++; continue; }
            if (*p == '{') {
                const char *oe = skip_val(p, ae);
                NitroOnlineGtsEntry *e = &out[n];
                int32_t v = 0;
                if (j_i32(p, oe, "id", &v)) e->id = (uint32_t)v;
                if (j_i32(p, oe, "species", &v)) e->species = (uint16_t)v;
                if (j_i32(p, oe, "form", &v)) e->form = (uint8_t)v;
                if (j_i32(p, oe, "level", &v)) e->level = (uint8_t)v;
                if (j_i32(p, oe, "gender", &v)) e->gender = (uint8_t)v;
                j_bool(p, oe, "shiny", &e->shiny);
                if (j_i32(p, oe, "wantSpecies", &v)) e->wantSpecies = (uint16_t)v;
                if (j_i32(p, oe, "wantMinLv", &v)) e->wantMinLv = (uint8_t)v;
                if (j_i32(p, oe, "wantMaxLv", &v)) e->wantMaxLv = (uint8_t)v;
                if (j_i32(p, oe, "wantGender", &v)) e->wantGender = (uint8_t)v;
                j_str(p, oe, "trainerName", e->trainerName, sizeof(e->trainerName));
                if (e->id != 0) n++;
                p = oe;
            } else {
                p = skip_val(p, ae);
            }
        }
    }
    *outCount = n;
    return 0;
}

int NitroOnline_ParseGtsDepositJson(const char *json, size_t len, uint32_t *outListingId)
{
    int32_t lid = 0;
    if (json == NULL || outListingId == NULL) return -1;
    if (!j_i32(json, json + len, "listingId", &lid) || lid <= 0) return -1;
    *outListingId = (uint32_t)lid;
    return 0;
}

int NitroOnline_ParseGtsTradeJson(const char *json, size_t len,
                                  uint8_t outPkm[NITRO_ONLINE_BOXPKM_BYTES], char outTrader[20])
{
    char hex[NITRO_ONLINE_BOXPKM_BYTES * 2u + 8u];
    if (json == NULL || outPkm == NULL) return -1;
    if (!j_str(json, json + len, "receivedPkmHex", hex, sizeof(hex))) return -1;
    if (NitroOnline_HexDecode(hex, outPkm, NITRO_ONLINE_BOXPKM_BYTES) != 0) return -1;
    if (outTrader != NULL) {
        outTrader[0] = '\0';
        j_str(json, json + len, "traderName", outTrader, 20);
    }
    return 0;
}

int NitroOnline_ParseGtsCheckJson(const char *json, size_t len, int *outTraded, uint32_t *outListingId,
                                  uint8_t outPkm[NITRO_ONLINE_BOXPKM_BYTES], char outTrader[20])
{
    char status[20];
    int32_t lid = 0;
    if (json == NULL || outTraded == NULL) return -1;
    *outTraded = 0;
    if (!j_str(json, json + len, "status", status, sizeof(status))) return -1;
    if (j_i32(json, json + len, "listingId", &lid) && outListingId != NULL) {
        *outListingId = (uint32_t)lid;
    }
    if (strcmp(status, "traded") == 0) {
        char hex[NITRO_ONLINE_BOXPKM_BYTES * 2u + 8u];
        if (!j_str(json, json + len, "receivedPkmHex", hex, sizeof(hex))) return -1;
        if (NitroOnline_HexDecode(hex, outPkm, NITRO_ONLINE_BOXPKM_BYTES) != 0) return -1;
        if (outTrader != NULL) {
            outTrader[0] = '\0';
            j_str(json, json + len, "traderName", outTrader, 20);
        }
        *outTraded = 1;
        return 0;
    }
    return (strcmp(status, "open") == 0 || strcmp(status, "none") == 0) ? 0 : -1;
}

int NitroOnline_ParseGtsWithdrawJson(const char *json, size_t len, uint8_t *outWasTraded,
                                     uint8_t outPkm[NITRO_ONLINE_BOXPKM_BYTES])
{
    char hex[NITRO_ONLINE_BOXPKM_BYTES * 2u + 8u];
    uint8_t wt = 0;
    if (json == NULL || outPkm == NULL) return -1;
    j_bool(json, json + len, "wasTraded", &wt);
    if (outWasTraded) *outWasTraded = wt;
    if (!j_str(json, json + len, "pkmHex", hex, sizeof(hex))) return -1;
    return NitroOnline_HexDecode(hex, outPkm, NITRO_ONLINE_BOXPKM_BYTES);
}

int NitroOnline_ParseWonderJson(const char *json, size_t len, uint8_t *outMatched, uint32_t *outTicketId,
                                uint8_t outPkm[NITRO_ONLINE_BOXPKM_BYTES], char outPartner[20])
{
    uint8_t matched = 0;
    int32_t tid = 0;
    if (json == NULL || outMatched == NULL) return -1;
    if (!j_bool(json, json + len, "matched", &matched)) return -1;
    *outMatched = matched;
    if (j_i32(json, json + len, "ticketId", &tid) && outTicketId != NULL) {
        *outTicketId = (uint32_t)tid;
    }
    if (matched) {
        char hex[NITRO_ONLINE_BOXPKM_BYTES * 2u + 8u];
        if (!j_str(json, json + len, "receivedPkmHex", hex, sizeof(hex))) return -1;
        if (NitroOnline_HexDecode(hex, outPkm, NITRO_ONLINE_BOXPKM_BYTES) != 0) return -1;
        if (outPartner != NULL) {
            outPartner[0] = '\0';
            j_str(json, json + len, "partnerName", outPartner, 20);
        }
    }
    return 0;
}

/* ---- Direct Room Trade payload codec ---- */

size_t NitroOnline_FormatTradeDirectJson(char *buf, size_t cap, uint16_t species, uint8_t form,
                                         uint8_t level, uint8_t shiny, const char *trainerName,
                                         const uint8_t pkm[NITRO_ONLINE_BOXPKM_BYTES])
{
    char hex[NITRO_ONLINE_BOXPKM_BYTES * 2u + 1u];
    char cleanName[20];
    size_t i = 0;
    const char *s = trainerName != NULL ? trainerName : "Player";
    int n;

    if (buf == NULL || cap == 0 || pkm == NULL) return 0;
    if (NitroOnline_HexEncode(pkm, NITRO_ONLINE_BOXPKM_BYTES, hex, sizeof(hex)) == 0) return 0;
    while (*s != '\0' && i + 1 < sizeof(cleanName)) {
        if (*s != '"' && *s != '\\' && (unsigned char)*s >= 0x20u && (unsigned char)*s < 0x7Fu) {
            cleanName[i++] = *s;
        }
        s++;
    }
    cleanName[i] = '\0';
    n = snprintf(buf, cap,
                 "{\"species\":%u,\"form\":%u,\"level\":%u,\"shiny\":%s,\"name\":\"%s\",\"pkmHex\":\"%s\"}",
                 (unsigned)species, (unsigned)form, (unsigned)level,
                 shiny ? "true" : "false", cleanName, hex);
    return (n > 0 && (size_t)n < cap) ? (size_t)n : 0;
}

int NitroOnline_ParseTradeDirectJson(const char *json, size_t len, uint16_t *outSpecies, uint8_t *outForm,
                                     uint8_t *outLevel, uint8_t *outShiny, char outTrainer[20],
                                     uint8_t outPkm[NITRO_ONLINE_BOXPKM_BYTES])
{
    const char *end = json + len;
    int32_t v = 0;
    char hex[NITRO_ONLINE_BOXPKM_BYTES * 2u + 8u];

    if (json == NULL || outPkm == NULL) return -1;
    if (!j_str(json, end, "pkmHex", hex, sizeof(hex))) return -1;
    if (NitroOnline_HexDecode(hex, outPkm, NITRO_ONLINE_BOXPKM_BYTES) != 0) return -1;
    if (outSpecies != NULL) *outSpecies = j_i32(json, end, "species", &v) ? (uint16_t)v : 0;
    if (outForm != NULL) *outForm = j_i32(json, end, "form", &v) ? (uint8_t)v : 0;
    if (outLevel != NULL) *outLevel = j_i32(json, end, "level", &v) ? (uint8_t)v : 1;
    if (outShiny != NULL) {
        *outShiny = 0;
        j_bool(json, end, "shiny", outShiny);
    }
    if (outTrainer != NULL) {
        outTrainer[0] = '\0';
        j_str(json, end, "name", outTrainer, 20);
    }
    return 0;
}

int NitroOnline_ParseDpwGtsJson(const char *json, size_t len,
                                uint8_t *outBytes, size_t outCap, size_t *outLen)
{
    const char *p;
    const char *end;
    const char *ve = NULL;
    size_t n = 0;

    if (json == NULL || outBytes == NULL || outLen == NULL) return -1;
    end = json + len;
    p = find_key(json, end, "dataHex", &ve);
    if (p == NULL || p >= end || *p != '"') return -1;
    p++;
    while (p + 1 < end && *p != '"') {
        int hi = hex_nibble(p[0]);
        int lo = hex_nibble(p[1]);
        if (hi < 0 || lo < 0 || n >= outCap) return -1;
        outBytes[n++] = (uint8_t)((hi << 4) | lo);
        p += 2;
    }
    if (p >= end || *p != '"') return -1;
    *outLen = n;
    return 0;
}

size_t NitroOnline_B64Encode(const uint8_t *src, size_t len, char *out, size_t outCap)
{
    static const char T[65] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    size_t i = 0, o = 0;
    if (out == NULL || outCap == 0) return 0;
    if (src == NULL && len > 0) return 0;
    while (i < len && o + 4u < outCap) {
        uint32_t b0 = src[i];
        uint32_t b1 = (i + 1u < len) ? src[i + 1u] : 0u;
        uint32_t b2 = (i + 2u < len) ? src[i + 2u] : 0u;
        uint32_t n = (b0 << 16) | (b1 << 8) | b2;
        out[o++] = T[(n >> 18) & 63u];
        out[o++] = T[(n >> 12) & 63u];
        out[o++] = (i + 1u < len) ? T[(n >> 6) & 63u] : '=';
        out[o++] = (i + 2u < len) ? T[n & 63u] : '=';
        i += 3u;
    }
    out[o] = '\0';
    return (i >= len) ? o : 0u;
}

static int b64_val(unsigned char c)
{
    if (c >= 'A' && c <= 'Z') return (int)(c - 'A');
    if (c >= 'a' && c <= 'z') return (int)(c - 'a' + 26);
    if (c >= '0' && c <= '9') return (int)(c - '0' + 52);
    if (c == '+' || c == '-') return 62;
    if (c == '/' || c == '_') return 63;
    return -1;
}

size_t NitroOnline_B64Decode(const char *src, size_t slen, uint8_t *out, size_t outCap)
{
    int vals[4];
    int n = 0;
    size_t i = 0, o = 0;
    if (src == NULL || out == NULL || outCap == 0) return 0;
    for (i = 0; i < slen && o < outCap; i++) {
        unsigned char c = (unsigned char)src[i];
        int v;
        if (c == '=' || c == ' ' || c == '\r' || c == '\n' || c == '\t') continue;
        v = b64_val(c);
        if (v < 0) break;
        vals[n++] = v;
        if (n == 4) {
            if (o < outCap) out[o++] = (uint8_t)((vals[0] << 2) | (vals[1] >> 4));
            if (o < outCap) out[o++] = (uint8_t)(((vals[1] & 15) << 4) | (vals[2] >> 2));
            if (o < outCap) out[o++] = (uint8_t)(((vals[2] & 3) << 6) | vals[3]);
            n = 0;
        }
    }
    if (n >= 2 && o < outCap) out[o++] = (uint8_t)((vals[0] << 2) | (vals[1] >> 4));
    if (n >= 3 && o < outCap) out[o++] = (uint8_t)(((vals[1] & 15) << 4) | (vals[2] >> 2));
    return o;
}

int NitroOnline_ParseB64FieldJson(const char *json, size_t len, const char *key,
                                  uint8_t *outBytes, size_t outCap, size_t *outLen)
{
    const char *p, *end, *ve = NULL, *sStart, *sEnd;
    if (json == NULL || key == NULL || outBytes == NULL || outLen == NULL) return -1;
    end = json + len;
    p = find_key(json, end, key, &ve);
    if (p == NULL || p >= end || *p != '"') return -1;
    sStart = p + 1;
    sEnd = sStart;
    while (sEnd < end && *sEnd != '"') sEnd++;
    if (sEnd >= end) return -1;
    *outLen = NitroOnline_B64Decode(sStart, (size_t)(sEnd - sStart), outBytes, outCap);
    return 0;
}

int NitroOnline_ParsePwtPackJson(const char *json, size_t len, int *outFound,
                                 uint8_t *outBytes, size_t outCap, size_t *outLen)
{
    const char *end;
    uint8_t found = 0;
    if (json == NULL || outFound == NULL || outBytes == NULL || outLen == NULL) return -1;
    end = json + len;
    *outFound = 0;
    *outLen = 0;
    if (!j_bool(json, end, "found", &found)) return -1;
    if (!found) return 0;
    if (NitroOnline_ParseB64FieldJson(json, len, "dataB64", outBytes, outCap, outLen) != 0) return -1;
    *outFound = 1;
    return 0;
}

int NitroOnline_ParseAvenueVisitorsJson(const char *json, size_t len,
                                        uint8_t outVisitors[NITRO_ONLINE_AVENUE_MAX_VISITORS][NITRO_ONLINE_AVENUE_VISITOR_MAX],
                                        uint16_t outLens[NITRO_ONLINE_AVENUE_MAX_VISITORS],
                                        uint8_t *outCount)
{
    const char *p, *end, *ve = NULL;
    uint8_t count = 0;
    if (json == NULL || outVisitors == NULL || outLens == NULL || outCount == NULL) return -1;
    *outCount = 0;
    end = json + len;
    p = find_key(json, end, "visitors", &ve);
    if (p == NULL || p >= end || *p != '[') return 0;
    p++;
    while (p < end && count < NITRO_ONLINE_AVENUE_MAX_VISITORS) {
        const char *objStart, *objEnd;
        int depth = 0, inStr = 0, esc = 0;
        size_t vlen = 0;
        while (p < end && *p != '{' && *p != ']') p++;
        if (p >= end || *p == ']') break;
        objStart = p;
        objEnd = p;
        while (objEnd < end) {
            char c = *objEnd++;
            if (inStr) {
                if (esc) esc = 0;
                else if (c == '\\') esc = 1;
                else if (c == '"') inStr = 0;
            } else {
                if (c == '"') inStr = 1;
                else if (c == '{') depth++;
                else if (c == '}') { depth--; if (depth == 0) break; }
            }
        }
        if (depth != 0) break;
        if (NitroOnline_ParseB64FieldJson(objStart, (size_t)(objEnd - objStart), "visitorB64",
                                          outVisitors[count], NITRO_ONLINE_AVENUE_VISITOR_MAX, &vlen) == 0 && vlen > 0) {
            outLens[count] = (uint16_t)vlen;
            count++;
        }
        p = objEnd;
    }
    *outCount = count;
    return 0;
}

int NitroOnline_ParseDreamRadarJson(const char *json, size_t len, int *outHasData,
                                    char outBatchId[48],
                                    uint8_t outCygnus[NITRO_ONLINE_CYGNUS_BYTES])
{
    uint8_t hasData = 0;
    size_t decoded = 0;
    if (json == NULL || outHasData == NULL) return -1;
    *outHasData = 0;
    if (outBatchId != NULL) outBatchId[0] = '\0';
    if (!j_bool(json, json + len, "hasData", &hasData) || !hasData) {
        return 0;
    }
    if (outBatchId != NULL) {
        j_str(json, json + len, "batchId", outBatchId, 48);
    }
    if (outCygnus != NULL) {
        if (NitroOnline_ParseB64FieldJson(json, len, "cygnusB64", outCygnus,
                                          NITRO_ONLINE_CYGNUS_BYTES, &decoded) != 0 ||
            decoded != NITRO_ONLINE_CYGNUS_BYTES) {
            return -1;
        }
    }
    *outHasData = 1;
    return 0;
}

int NitroOnline_ParseMemoryLinkJson(const char *json, size_t len, NitroOnlineMemoryLink *out)
{
    const char *end;
    uint8_t found = 0;
    int32_t v = 0;
    if (json == NULL || out == NULL) return -1;
    memset(out, 0, sizeof(*out));
    end = json + len;
    if (!j_bool(json, end, "found", &found)) return -1;
    out->found = found;
    if (!found) return 0;
    if (j_i32(json, end, "trainerId", &v)) out->trainerId = (uint32_t)v;
    if (j_i32(json, end, "gender", &v)) out->gender = (uint8_t)v;
    if (j_i32(json, end, "version", &v)) out->version = (uint8_t)v;
    if (j_i32(json, end, "starter", &v)) out->starter = (uint8_t)v;
    if (j_i32(json, end, "memoriesMask", &v)) out->memoriesMask = (uint8_t)v;
    else out->memoriesMask = 0xFFu;
    if (!j_str(json, end, "trainerName", out->trainerName, sizeof(out->trainerName))) {
        snprintf(out->trainerName, sizeof(out->trainerName), "Hilbert");
    }
    return 0;
}

int NitroOnline_ParseGameSyncRapJson(const char *json, size_t len, int *outHttpStatus,
                                     uint8_t *outBytes, size_t outCap, size_t *outLen)
{
    const char *end;
    int32_t st = 200;
    if (json == NULL || outBytes == NULL || outLen == NULL) return -1;
    end = json + len;
    *outLen = 0;
    j_i32(json, end, "httpStatus", &st);
    if (outHttpStatus != NULL) *outHttpStatus = (int)st;
    if (NitroOnline_ParseB64FieldJson(json, len, "dataB64", outBytes, outCap, outLen) != 0) {
        *outLen = 0;
    }
    return 0;
}

int NitroOnline_ParseGameSyncAssetJson(const char *json, size_t len, int *outFound,
                                       uint8_t *outBytes, size_t outCap, size_t *outLen)
{
    const char *end;
    uint8_t found = 0;
    if (json == NULL || outFound == NULL || outBytes == NULL || outLen == NULL) return -1;
    end = json + len;
    *outFound = 0;
    *outLen = 0;
    if (!j_bool(json, end, "found", &found)) return -1;
    if (!found) return 0;
    if (NitroOnline_ParseB64FieldJson(json, len, "dataB64", outBytes, outCap, outLen) != 0) return -1;
    *outFound = 1;
    return 0;
}
