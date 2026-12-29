/*
 * Build-time pre-xBRZ / pre-swizzled PICA200 RomFS texture cache generator.
 *
 * Scans a BW2PAK pack (+ manifest.json) for NSBTX / NSBMD (TEX0 + MDL0)
 * 3D textures, executes the exact port_gx3d_texture.c + port_xbrz.c pipeline
 * across multiple CPU threads, compresses each PICA-swizzled texture with
 * standard LZ4 block compression, deduplicates identical output blobs, and
 * writes a sorted binary cache (texcache.bin) for romfs:/texcache.bin.
 *
 * Zero external dependencies beyond libc + libpthread.
 */
#define _POSIX_C_SOURCE 200809L
#include <nitro_port_gx3d_texture.h>
#include <nitro_port_xbrz.h>

#include <ctype.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* Stubs required when linking port_gx3d_texture.c standalone on host. */
unsigned char NitroPort_IoReg[0x1000];
unsigned char NitroPort_LcdcVram[0xA4000];
void NitroPort_TexVramGenBump(void) {}

/* ----------------------------------------------------------- Binary Format */
#define TEXCACHE_MAGIC    0x31435854u /* "TXC1" */
#define TEXCACHE_VERSION  1u
#define TEXCACHE_MAX_COMP (256u * 1024u)

#define TEXCACHE_META_W_SHIFT    0u
#define TEXCACHE_META_H_SHIFT    3u
#define TEXCACHE_META_SCALE2     (1u << 6)
#define TEXCACHE_META_PACKED5551 (1u << 7)
#define TEXCACHE_META_HOLES      (1u << 8)
#define TEXCACHE_META_AACUTOUT   (1u << 9)
#define TEXCACHE_META_CLAMPS     (1u << 10)
#define TEXCACHE_META_CLAMPT     (1u << 11)
#define TEXCACHE_META_RAW        (1u << 12)

typedef struct TexCacheHeader {
    uint32_t magic;
    uint32_t version;
    uint32_t entryCount;
    uint32_t maxCompBytes;
    uint8_t  romSha1[20];
    uint32_t flags;
} TexCacheHeader;

typedef struct TexCacheEntry {
    uint64_t key64;
    uint32_t verify32;
    uint32_t dataOffset;
    uint32_t compSize;
    uint16_t rawMeta;
    uint16_t reserved;
} TexCacheEntry;

/* ------------------------------------------------- Standard LZ4 Block Codec */
#define LZ4_HASH_LOG 14
#define LZ4_HASH_SIZE (1u << LZ4_HASH_LOG)
#define LZ4_MIN_MATCH 4u
#define LZ4_LAST_LITERALS 5u
#define LZ4_MFLIMIT 12u

static inline uint32_t rd_u32(const uint8_t *p)
{
    uint32_t v;
    memcpy(&v, p, 4);
    return v;
}

static inline uint16_t rd_u16(const uint8_t *p)
{
    uint16_t v;
    memcpy(&v, p, 2);
    return v;
}

static inline uint32_t lz4_hash4(uint32_t v)
{
    return (v * 2654435761u) >> (32 - LZ4_HASH_LOG);
}

static size_t lz4_compress_block(const uint8_t *src, size_t srcLen, uint8_t *dst, size_t dstCap)
{
    uint32_t table[LZ4_HASH_SIZE];
    const uint8_t *ip = src;
    const uint8_t *anchor = src;
    const uint8_t *iend = src + srcLen;
    const uint8_t *mflimit = (srcLen > LZ4_MFLIMIT) ? (iend - LZ4_MFLIMIT) : src;
    const uint8_t *matchlimit = (srcLen > LZ4_LAST_LITERALS) ? (iend - LZ4_LAST_LITERALS) : src;
    uint8_t *op = dst;
    uint8_t *oend = dst + dstCap;

    if (srcLen == 0) return 0;
    memset(table, 0, sizeof(table));

    if (srcLen >= LZ4_MFLIMIT + 1u) {
        table[lz4_hash4(rd_u32(ip))] = 0;
        ip++;
        while (ip < mflimit) {
            uint32_t h = lz4_hash4(rd_u32(ip));
            uint32_t refOff = table[h];
            const uint8_t *ref = src + refOff;
            table[h] = (uint32_t)(ip - src);

            if (ref < ip && (size_t)(ip - ref) <= 65535u && rd_u32(ref) == rd_u32(ip)) {
                size_t litLen = (size_t)(ip - anchor);
                size_t matchLen = LZ4_MIN_MATCH;
                size_t off = (size_t)(ip - ref);
                uint8_t *token;

                while (ip + matchLen < matchlimit && ref[matchLen] == ip[matchLen]) {
                    matchLen++;
                }

                if (op + 1 + litLen + (litLen / 255u) + 2 + ((matchLen - LZ4_MIN_MATCH) / 255u) + 2 > oend) {
                    return 0;
                }
                token = op++;
                if (litLen >= 15u) {
                    size_t rem = litLen - 15u;
                    *token = 0xF0u;
                    while (rem >= 255u) { *op++ = 255u; rem -= 255u; }
                    *op++ = (uint8_t)rem;
                } else {
                    *token = (uint8_t)(litLen << 4);
                }
                if (litLen > 0) {
                    memcpy(op, anchor, litLen);
                    op += litLen;
                }
                *op++ = (uint8_t)(off & 0xFFu);
                *op++ = (uint8_t)((off >> 8) & 0xFFu);

                {
                    size_t ml = matchLen - LZ4_MIN_MATCH;
                    if (ml >= 15u) {
                        size_t rem = ml - 15u;
                        *token |= 0x0Fu;
                        while (rem >= 255u) { *op++ = 255u; rem -= 255u; }
                        *op++ = (uint8_t)rem;
                    } else {
                        *token |= (uint8_t)ml;
                    }
                }
                ip += matchLen;
                anchor = ip;
                if (ip < mflimit) {
                    table[lz4_hash4(rd_u32(ip - 2))] = (uint32_t)((ip - 2) - src);
                }
                continue;
            }
            ip++;
        }
    }

    {
        size_t lastRun = (size_t)(iend - anchor);
        if (op + 1 + lastRun + (lastRun / 255u) + 1 > oend) return 0;
        if (lastRun >= 15u) {
            size_t rem = lastRun - 15u;
            *op++ = 0xF0u;
            while (rem >= 255u) { *op++ = 255u; rem -= 255u; }
            *op++ = (uint8_t)rem;
        } else {
            *op++ = (uint8_t)(lastRun << 4);
        }
        memcpy(op, anchor, lastRun);
        op += lastRun;
    }
    return (size_t)(op - dst);
}

static size_t lz4_decompress_block(const uint8_t *src, size_t srcLen, uint8_t *dst, size_t dstCap)
{
    const uint8_t *ip = src;
    const uint8_t *iend = src + srcLen;
    uint8_t *op = dst;
    uint8_t *oend = dst + dstCap;

    while (ip < iend) {
        unsigned token = *ip++;
        size_t litLen = token >> 4;
        if (litLen == 15u) {
            unsigned s;
            do {
                if (ip >= iend) return 0;
                s = *ip++;
                litLen += s;
            } while (s == 255u);
        }
        if (ip + litLen > iend || op + litLen > oend) return 0;
        if (litLen > 0) {
            memcpy(op, ip, litLen);
            ip += litLen;
            op += litLen;
        }
        if (ip >= iend) break;

        if (ip + 2 > iend) return 0;
        {
            size_t off = (size_t)ip[0] | ((size_t)ip[1] << 8);
            size_t matchLen = (token & 0x0Fu) + LZ4_MIN_MATCH;
            uint8_t *ref;
            ip += 2;
            if (off == 0 || off > (size_t)(op - dst)) return 0;
            if ((token & 0x0Fu) == 15u) {
                unsigned s;
                do {
                    if (ip >= iend) return 0;
                    s = *ip++;
                    matchLen += s;
                } while (s == 255u);
            }
            if (op + matchLen > oend) return 0;
            ref = op - off;
            while (matchLen--) *op++ = *ref++;
        }
    }
    return (size_t)(op - dst);
}

/* ------------------------------------------- Exact port_gx3d_pica.c Helpers */
static inline unsigned cap_morton8(unsigned x, unsigned y)
{
    return (x & 1u) | ((y & 1u) << 1) | ((x & 2u) << 1) | ((y & 2u) << 2) |
           ((x & 4u) << 2) | ((y & 4u) << 3);
}

static int xbrz_wrap(uint32_t param, int repeatBit, int flipBit)
{
    if (!(param & (1u << repeatBit))) return NITRO_XBRZ_CLAMP;
    return (param & (1u << flipBit)) ? NITRO_XBRZ_MIRROR : NITRO_XBRZ_REPEAT;
}

static int any_holes(const uint32_t *t, size_t n)
{
    size_t i;
    for (i = 0; i < n; i++) {
        if ((t[i] & 0xFFu) != 0xFFu) return 1;
    }
    return 0;
}

static int is_aa_cutout(uint32_t param, const uint32_t *t, size_t n)
{
    size_t i, nOpaque = 0, nMid = 0, nTrans = 0;
    if (NitroPort_Gx3dTexFormat(param) != 1u) return 0;
    for (i = 0; i < n; i++) {
        uint32_t a = t[i] & 0xFFu;
        if (a == 0u) nTrans++;
        else if (a == 255u) nOpaque++;
        else nMid++;
    }
    return nTrans > 0u && nOpaque > 0u && nOpaque >= nMid;
}

/* Detect opaque vertical gradients (battle skyboxes, distant horizons) whose
 * DS material left GPU_REPEAT enabled on T: wrapping top <-> bottom bleeds a
 * 1px dark line along the horizon under GPU_LINEAR / 2x xBRZ. */
static int opaque_seam_mismatch_t(const uint32_t *lin, unsigned width, unsigned height)
{
    unsigned x;
    uint32_t edgeDiff = 0, inner0 = 0, inner1 = 0, innerMax;
    const uint32_t *r0, *r1, *rn2, *rn1;
    if (height < 4u || width < 2u) return 0;
    r0  = lin;
    r1  = lin + width;
    rn2 = lin + (size_t)(height - 2u) * width;
    rn1 = lin + (size_t)(height - 1u) * width;
    for (x = 0; x < width; x++) {
        uint32_t a = r0[x], b = rn1[x], c = r1[x], d = rn2[x];
        if ((a & 0xFFu) < 255u || (b & 0xFFu) < 255u) return 0;
        int ar = (int)(a >> 24), ag = (int)((a >> 16) & 0xFFu), ab = (int)((a >> 8) & 0xFFu);
        int br = (int)(b >> 24), bg = (int)((b >> 16) & 0xFFu), bb = (int)((b >> 8) & 0xFFu);
        int cr = (int)(c >> 24), cg = (int)((c >> 16) & 0xFFu), cb = (int)((c >> 8) & 0xFFu);
        int dr = (int)(d >> 24), dg = (int)((d >> 16) & 0xFFu), db = (int)((d >> 8) & 0xFFu);
        edgeDiff += (uint32_t)(abs(ar - br) + abs(ag - bg) + abs(ab - bb));
        inner0   += (uint32_t)(abs(ar - cr) + abs(ag - cg) + abs(ab - cb));
        inner1   += (uint32_t)(abs(br - dr) + abs(bg - dg) + abs(bb - db));
    }
    innerMax = inner0 > inner1 ? inner0 : inner1;
    return edgeDiff >= 64u * width && edgeDiff >= innerMax * 3u + 32u * width;
}

static void compute_seam_clamp(uint32_t param, int filtered, int holes,
                               const uint32_t *lin, unsigned width, unsigned height,
                               int *outClampS, int *outClampT)
{
    int cs = 0, ct = 0;
    if (filtered && holes && width >= 2u && height >= 2u) {
        if ((param & (1u << 16)) && !(param & (1u << 18))) {
            unsigned y, op0 = 0, op1 = 0;
            for (y = 0; y < height; y++) {
                if ((lin[(size_t)y * width] & 0xFFu) > 0u) op0++;
                if ((lin[(size_t)y * width + (width - 1u)] & 0xFFu) > 0u) op1++;
            }
            if ((op0 == 0u && op1 * 4u >= height) || (op1 == 0u && op0 * 4u >= height)) cs = 1;
        }
        if ((param & (1u << 17)) && !(param & (1u << 19))) {
            unsigned x, op0 = 0, op1 = 0;
            const uint32_t *r0 = lin, *r1 = lin + (size_t)(height - 1u) * width;
            for (x = 0; x < width; x++) {
                if ((r0[x] & 0xFFu) > 0u) op0++;
                if ((r1[x] & 0xFFu) > 0u) op1++;
            }
            if ((op0 == 0u && op1 * 4u >= width) || (op1 == 0u && op0 * 4u >= width)) ct = 1;
        }
    }
    if (!ct && filtered && (param & (1u << 17)) && !(param & (1u << 19)) &&
        opaque_seam_mismatch_t(lin, width, height)) {
        ct = 1;
    }
    *outClampS = cs;
    *outClampT = ct;
}

static void xbrz_tile_rows(const uint32_t *in, unsigned width, unsigned height,
                           unsigned y0, unsigned y1, uint32_t *tiled)
{
    static const int dx[8] = { -1, 1, 0, 0, -1, 1, -1, 1 };
    static const int dy[8] = { 0, 0, -1, 1, -1, -1, 1, 1 };
    unsigned x, y;
    if (y1 > height) y1 = height;
    for (y = y0; y < y1; y++) {
        unsigned row = height - 1u - y;
        unsigned rowBase = (row & ~7u) * width;
        unsigned ry = row & 7u;
        for (x = 0; x < width; x++) {
            uint32_t texel = in[(size_t)y * width + x];
            if (!(texel & 0xFFu)) {
                int k;
                for (k = 0; k < 8; k++) {
                    int nx = (int)x + dx[k], ny = (int)y + dy[k];
                    uint32_t nb;
                    if (nx < 0 || ny < 0 || nx >= (int)width || ny >= (int)height) continue;
                    nb = in[(size_t)(unsigned)ny * width + (unsigned)nx];
                    if (nb & 0xFFu) {
                        texel = nb & 0xFFFFFF00u;
                        break;
                    }
                }
            }
            tiled[rowBase + (x & ~7u) * 8u + cap_morton8(x & 7u, ry)] = texel;
        }
    }
}

/* -------------------------------------------------- Material Wrap Name Map */
typedef struct WrapEntry {
    char name[17];
    uint16_t wrapMask; /* bit (wNibble 0..15) set if observed */
    int used;
} WrapEntry;

#define WRAP_MAP_SIZE 65536u
static WrapEntry sWrapMap[WRAP_MAP_SIZE];

static uint32_t str_hash16(const char *s)
{
    uint32_t h = 2166136261u;
    while (*s) { h = (h ^ (uint8_t)*s++) * 16777619u; }
    return h;
}

static void wrap_map_add(const char *name, unsigned nibble)
{
    uint32_t idx = str_hash16(name) & (WRAP_MAP_SIZE - 1u);
    unsigned i;
    for (i = 0; i < WRAP_MAP_SIZE; i++) {
        WrapEntry *e = &sWrapMap[(idx + i) & (WRAP_MAP_SIZE - 1u)];
        if (!e->used) {
            e->used = 1;
            strncpy(e->name, name, 16);
            e->name[16] = '\0';
            e->wrapMask = (uint16_t)(1u << (nibble & 15u));
            return;
        }
        if (strcmp(e->name, name) == 0) {
            e->wrapMask |= (uint16_t)(1u << (nibble & 15u));
            return;
        }
    }
}

static uint16_t wrap_map_get(const char *name)
{
    uint32_t idx = str_hash16(name) & (WRAP_MAP_SIZE - 1u);
    unsigned i;
    for (i = 0; i < WRAP_MAP_SIZE; i++) {
        WrapEntry *e = &sWrapMap[(idx + i) & (WRAP_MAP_SIZE - 1u)];
        if (!e->used) return 0u;
        if (strcmp(e->name, name) == 0) return e->wrapMask;
    }
    return 0u;
}

/* ---------------------------------------------------- Job Queue & Dedup Set */
typedef struct TexJob {
    uint64_t key64;
    uint32_t verify32;
    uint32_t modeTag;
    uint8_t  fmt;
    uint8_t  c0t;
    uint8_t  scale;
    uint8_t  wrapNibble;
    uint16_t width;
    uint16_t height;
    uint32_t texLen;
    uint32_t descLen;
    uint32_t palLen;
    uint8_t *texBytes;
    uint8_t *descBytes;
    uint8_t *palBytes;
    /* Worker outputs */
    uint8_t *compBuf;
    uint32_t compSize;
    uint64_t outHash64;
    uint32_t outHash32;
    uint16_t rawMeta;
    int      ok;
} TexJob;

static TexJob *sJobs = NULL;
static size_t sJobCount = 0;
static size_t sJobCap = 0;

/* Open-addressed hash set for job dedup by (key64, verify32). */
typedef struct DedupSlot {
    uint64_t key64;
    uint32_t verify32;
    uint32_t used;
} DedupSlot;

static DedupSlot *sDedup = NULL;
static size_t sDedupMask = 0;

static void dedup_init(size_t pow2)
{
    sDedup = (DedupSlot *)calloc(pow2, sizeof(DedupSlot));
    sDedupMask = pow2 - 1u;
}

static int dedup_insert(uint64_t k64, uint32_t v32)
{
    size_t idx = (size_t)(k64 ^ ((uint64_t)v32 * 0x9E3779B97F4A7C15ULL)) & sDedupMask;
    for (;;) {
        if (!sDedup[idx].used) {
            sDedup[idx].used = 1u;
            sDedup[idx].key64 = k64;
            sDedup[idx].verify32 = v32;
            return 1;
        }
        if (sDedup[idx].key64 == k64 && sDedup[idx].verify32 == v32) return 0;
        idx = (idx + 1u) & sDedupMask;
    }
}

static void add_job(unsigned fmt, unsigned w, unsigned h, unsigned c0t,
                    unsigned scale, unsigned wrapNibble,
                    const uint8_t *texels, uint32_t texLen,
                    const uint8_t *desc, uint32_t descLen,
                    const uint8_t *pal, uint32_t palLen)
{
    uint32_t modeTag = (scale == 2u) ? (0x200u | (wrapNibble & 0xFu)) : 0x100u;
    uint64_t k64 = 0;
    uint32_t v32 = 0;
    TexJob *j;

    if (fmt == 0 || fmt > 7 || w < 8 || h < 8 || w > 512 || h > 512) return;
    if (scale != 2u || w * h < 32u * 32u || w * 2u > 1024u || h * 2u > 1024u) return;

    NitroPort_Gx3dTextureContentKeyRaw(fmt, w, h, c0t, modeTag,
                                       texels, texLen, desc, descLen, pal, palLen,
                                       &k64, &v32);
    if (!dedup_insert(k64, v32)) return;

    if (sJobCount >= sJobCap) {
        size_t next = sJobCap ? sJobCap * 2u : 16384u;
        sJobs = (TexJob *)realloc(sJobs, next * sizeof(TexJob));
        if (!sJobs) { fprintf(stderr, "OOM jobs\n"); exit(1); }
        sJobCap = next;
    }
    j = &sJobs[sJobCount++];
    memset(j, 0, sizeof(*j));
    j->key64 = k64;
    j->verify32 = v32;
    j->modeTag = modeTag;
    j->fmt = (uint8_t)fmt;
    j->c0t = (uint8_t)c0t;
    j->scale = (uint8_t)scale;
    j->wrapNibble = (uint8_t)(wrapNibble & 0xFu);
    j->width = (uint16_t)w;
    j->height = (uint16_t)h;
    j->texLen = texLen;
    j->descLen = descLen;
    j->palLen = palLen;
    if (texLen) { j->texBytes = (uint8_t *)malloc(texLen); memcpy(j->texBytes, texels, texLen); }
    if (descLen) { j->descBytes = (uint8_t *)malloc(descLen); memcpy(j->descBytes, desc, descLen); }
    if (palLen) { j->palBytes = (uint8_t *)malloc(palLen); memcpy(j->palBytes, pal, palLen); }
}

/* ------------------------------------------- Nitro BMD0 / BTX0 / NARC Parse */
typedef struct DictEntry {
    char name[17];
    const uint8_t *data;
    uint32_t dataLen;
} DictEntry;

static int parse_nns_dict(const uint8_t *blob, size_t blobLen, size_t baseOff,
                          DictEntry *out, int maxOut)
{
    uint32_t cnt, eHdr, unitSz, namesBase, i;
    if (baseOff + 16u > blobLen) return 0;
    cnt = blob[baseOff + 1u];
    eHdr = (uint32_t)(baseOff + 8u + (cnt + 1u) * 4u);
    if (eHdr + 4u > blobLen) return 0;
    unitSz = rd_u16(blob + eHdr);
    namesBase = eHdr + 4u + cnt * unitSz;
    if (namesBase + cnt * 16u > blobLen) return 0;
    if ((int)cnt > maxOut) cnt = (uint32_t)maxOut;
    for (i = 0; i < cnt; i++) {
        memcpy(out[i].name, blob + namesBase + i * 16u, 16u);
        out[i].name[16] = '\0';
        out[i].data = blob + eHdr + 4u + i * unitSz;
        out[i].dataLen = unitSz;
    }
    return (int)cnt;
}

static void scan_mdl0_wraps(const uint8_t *blob, size_t blobLen, size_t mdl0Off)
{
    DictEntry models[64];
    int nModels = parse_nns_dict(blob, blobLen, mdl0Off + 8u, models, 64);
    int m;
    for (m = 0; m < nModels; m++) {
        uint32_t mOff, matOff, texPairOff, nMat, i;
        size_t mdl, mat;
        DictEntry matDict[256], texMap[256];
        int nMatDict, nTexMap;
        if (models[m].dataLen < 4u) continue;
        mOff = rd_u32(models[m].data);
        mdl = mdl0Off + mOff;
        if (mdl + 0x20u > blobLen) continue;
        matOff = rd_u32(blob + mdl + 0x0Cu);
        mat = mdl + matOff;
        if (mat + 8u > blobLen) continue;
        texPairOff = rd_u16(blob + mat);
        nMatDict = parse_nns_dict(blob, blobLen, mat + 4u, matDict, 256);
        nTexMap = parse_nns_dict(blob, blobLen, mat + texPairOff, texMap, 256);
        nMat = (uint32_t)nMatDict;
        for (i = 0; i < (uint32_t)nTexMap; i++) {
            uint16_t listOff;
            uint8_t nBound, b;
            if (texMap[i].dataLen < 4u) continue;
            listOff = rd_u16(texMap[i].data);
            nBound = texMap[i].data[2];
            for (b = 0; b < nBound; b++) {
                uint8_t matIdx;
                uint32_t mdOff, tp, mask;
                size_t md;
                if (mat + listOff + b >= blobLen) break;
                matIdx = blob[mat + listOff + b];
                if (matIdx >= nMat || matDict[matIdx].dataLen < 4u) continue;
                mdOff = rd_u32(matDict[matIdx].data);
                md = mat + mdOff;
                if (md + 24u > blobLen) continue;
                mask = rd_u32(blob + md + 16u);
                tp = rd_u32(blob + md + 20u) & mask;
                wrap_map_add(texMap[i].name, (tp >> 16) & 0xFu);
            }
        }
    }
}

static void scan_tex0_block(const uint8_t *blob, size_t blobLen, size_t base, unsigned scale)
{
    static const unsigned bitsPerTexel[8] = { 0, 8, 2, 4, 8, 2, 8, 16 };
    static const unsigned paletteColors[8] = { 0, 32, 4, 16, 256, 0, 8, 0 };
    uint16_t texInfoOfs, palInfoOfs;
    uint32_t texDataOfs, compDataOfs, compIdxOfs, palDataOfs;
    DictEntry texs[256], pals[256];
    int nTex, nPal, ti, pi;

    if (base + 0x3Cu > blobLen) return;
    texInfoOfs  = rd_u16(blob + base + 0x0Eu);
    texDataOfs  = rd_u32(blob + base + 0x14u);
    compDataOfs = rd_u32(blob + base + 0x24u);
    compIdxOfs  = rd_u32(blob + base + 0x28u);
    palInfoOfs  = rd_u16(blob + base + 0x34u);
    palDataOfs  = rd_u32(blob + base + 0x38u);

    nTex = parse_nns_dict(blob, blobLen, base + texInfoOfs, texs, 256);
    nPal = parse_nns_dict(blob, blobLen, base + palInfoOfs, pals, 256);

    for (ti = 0; ti < nTex; ti++) {
        uint32_t param, fmt, w, h, c0t, tofs, tlen;
        size_t tbase;
        const uint8_t *descPtr = NULL;
        uint32_t descLen = 0, lastColor = 0;
        int matchPal = -1;
        char altName[24];
        uint8_t palTmp[512];
        uint32_t palLen = 0;

        if (texs[ti].dataLen < 4u) continue;
        param = rd_u32(texs[ti].data);
        fmt = (param >> 26) & 7u;
        w = 8u << ((param >> 20) & 7u);
        h = 8u << ((param >> 23) & 7u);
        c0t = (param >> 29) & 1u;
        if (fmt == 0u || w > 512u || h > 512u) continue;

        tofs = (param & 0xFFFFu) << 3;
        tlen = (w * h * bitsPerTexel[fmt]) / 8u;
        tbase = (fmt == 5u) ? (base + compDataOfs + tofs) : (base + texDataOfs + tofs);
        if (tbase + tlen > blobLen) continue;

        if (fmt == 5u) {
            uint32_t blocks = (w / 4u) * (h / 4u);
            size_t dbase = base + compIdxOfs + (tofs / 2u);
            uint32_t b;
            descLen = blocks * 2u;
            if (dbase + descLen > blobLen) continue;
            descPtr = blob + dbase;
            for (b = 0; b < blocks; b++) {
                uint32_t entry = (rd_u16(descPtr + b * 2u) & 0x3FFFu) * 2u + 4u;
                if (entry > lastColor) lastColor = entry;
            }
        }

        if (fmt != 7u) {
            snprintf(altName, sizeof(altName), "%s_pl", texs[ti].name);
            for (pi = 0; pi < nPal; pi++) {
                if (strcmp(pals[pi].name, texs[ti].name) == 0) { matchPal = pi; break; }
            }
            if (matchPal < 0) {
                for (pi = 0; pi < nPal; pi++) {
                    if (strcmp(pals[pi].name, altName) == 0) { matchPal = pi; break; }
                }
            }
            if (matchPal < 0 && nPal == 1) matchPal = 0;
            if (matchPal < 0) continue;

            {
                uint32_t pofs = (uint32_t)rd_u16(pals[matchPal].data) << 3;
                size_t pbase = base + palDataOfs + pofs;
                palLen = (fmt == 5u) ? (lastColor * 2u) : (paletteColors[fmt] * 2u);
                if (palLen > sizeof(palTmp)) continue;
                memset(palTmp, 0, palLen);
                if (pbase < blobLen) {
                    size_t avail = blobLen - pbase;
                    if (avail > palLen) avail = palLen;
                    memcpy(palTmp, blob + pbase, avail);
                }
            }
        }

        if (scale == 1u) {
            add_job(fmt, w, h, c0t, 1u, 0u,
                    blob + tbase, tlen, descPtr, descLen, palLen ? palTmp : NULL, palLen);
        } else {
            uint16_t mask = wrap_map_get(texs[ti].name);
            unsigned nib;
            if (mask == 0u) mask = (1u << 3); /* default (REPEAT, REPEAT) */
            for (nib = 0; nib < 16u; nib++) {
                if (mask & (1u << nib)) {
                    add_job(fmt, w, h, c0t, 2u, nib,
                            blob + tbase, tlen, descPtr, descLen, palLen ? palTmp : NULL, palLen);
                }
            }
        }
    }
}

static void scan_member_for_wraps(const uint8_t *m, size_t len)
{
    size_t pos = 0;
    while (pos + 16u <= len) {
        if (memcmp(m + pos, "BMD0", 4) == 0) {
            uint16_t nb = rd_u16(m + pos + 0x0Eu);
            uint16_t b;
            for (b = 0; b < nb && pos + 0x10u + (b + 1u) * 4u <= len; b++) {
                uint32_t boff = rd_u32(m + pos + 0x10u + b * 4u);
                if (pos + boff + 16u <= len && memcmp(m + pos + boff, "MDL0", 4) == 0) {
                    scan_mdl0_wraps(m + pos, len - pos, boff);
                }
            }
            break;
        }
        pos += 4u;
    }
}

static void scan_member_for_tex0(const uint8_t *m, size_t len, unsigned scale)
{
    if (len < 16u) return;
    if (memcmp(m, "BTX0", 4) == 0 || memcmp(m, "BMD0", 4) == 0) {
        uint16_t nb = rd_u16(m + 0x0Eu);
        uint16_t b;
        for (b = 0; b < nb && 0x10u + (b + 1u) * 4u <= len; b++) {
            uint32_t boff = rd_u32(m + 0x10u + b * 4u);
            if (boff + 0x3Cu <= len && memcmp(m + boff, "TEX0", 4) == 0) {
                scan_tex0_block(m, len, boff, scale);
            }
        }
    } else if (memcmp(m, "TEX0", 4) == 0) {
        scan_tex0_block(m, len, 0u, scale);
    }
}

static void walk_narc(const uint8_t *data, size_t len, int mode, unsigned scale)
{
    uint16_t p;
    uint32_t btafSz, count, btntP, btntSz, gmifBase, i;
    if (len < 0x20u || memcmp(data, "NARC", 4) != 0) return;
    p = rd_u16(data + 0x0Cu);
    if ((size_t)p + 12u > len || memcmp(data + p, "BTAF", 4) != 0) return;
    btafSz = rd_u32(data + p + 4u);
    count  = rd_u32(data + p + 8u);
    btntP  = p + btafSz;
    if ((size_t)btntP + 8u > len) return;
    btntSz = rd_u32(data + btntP + 4u);
    gmifBase = btntP + btntSz + 8u;
    for (i = 0; i < count; i++) {
        uint32_t s, e;
        if ((size_t)p + 12u + (i + 1u) * 8u > len) break;
        s = rd_u32(data + p + 12u + i * 8u);
        e = rd_u32(data + p + 16u + i * 8u);
        if (e > s && (size_t)gmifBase + e <= len) {
            if (mode == 0) scan_member_for_wraps(data + gmifBase + s, e - s);
            else scan_member_for_tex0(data + gmifBase + s, e - s, scale);
        }
    }
}

/* ----------------------------------------------------- Parallel Worker Pool */
static size_t sNextJob = 0;
static pthread_mutex_t sJobLock = PTHREAD_MUTEX_INITIALIZER;
static int sVerifyLz4 = 0;

static inline unsigned log2_dim8(unsigned d)
{
    unsigned r = 0;
    d >>= 3;
    while (d > 1u) { d >>= 1; r++; }
    return r & 7u;
}

static void *worker_main(void *arg)
{
    /* Thread-local decode / xBRZ / output buffers (sized for max 512x512 -> 1024x1024). */
    const size_t maxPixels = 512u * 512u;
    uint32_t *tiled1x = (uint32_t *)malloc(maxPixels * 4u);
    uint32_t *lin     = (uint32_t *)malloc(maxPixels * 4u);
    uint8_t  *info    = (uint8_t *)malloc(maxPixels);
    uint32_t *out2x   = (uint32_t *)malloc(maxPixels * 4u * 4u);
    uint32_t *fxaa2x  = (uint32_t *)malloc(maxPixels * 4u * 4u);
    uint8_t  *finalBuf = (uint8_t *)malloc(maxPixels * 4u * 4u);
    uint8_t  *compTmp  = (uint8_t *)malloc(maxPixels * 4u * 4u + 65536u);
    uint8_t  *verTmp   = sVerifyLz4 ? (uint8_t *)malloc(maxPixels * 4u * 4u) : NULL;
    uint8_t  *texSlot0 = (uint8_t *)calloc(1, 0x20000u * 2u);
    uint8_t  *texSlot1 = (uint8_t *)calloc(1, 0x20000u);
    uint8_t  *palSlot0 = (uint8_t *)calloc(1, 0x4000u);
    (void)arg;

    for (;;) {
        size_t idx;
        TexJob *j;
        NitroGx3dTexBanks banks;
        uint32_t param;
        unsigned w, h;
        size_t n, rawBytes, compLen;
        int holes, aaCutout, clampS = 0, clampT = 0, packed;
        uint16_t meta;

        pthread_mutex_lock(&sJobLock);
        idx = sNextJob++;
        pthread_mutex_unlock(&sJobLock);
        if (idx >= sJobCount) break;

        j = &sJobs[idx];
        w = j->width;
        h = j->height;
        n = (size_t)w * h;

        memset(&banks, 0, sizeof(banks));
        if (j->texLen > 0) {
            memcpy(texSlot0, j->texBytes, j->texLen);
            banks.texture[0] = texSlot0;
            if (j->texLen > 0x20000u) banks.texture[1] = texSlot0 + 0x20000u;
        }
        if (j->fmt == 5 && j->descLen > 0) {
            memcpy(texSlot1, j->descBytes, j->descLen);
            banks.texture[1] = texSlot1;
        }
        if (j->palLen > 0) {
            memcpy(palSlot0, j->palBytes, j->palLen);
            banks.palette[0] = palSlot0;
        }

        param = ((uint32_t)j->fmt << 26) | (log2_dim8(w) << 20) | (log2_dim8(h) << 23) |
                ((uint32_t)j->c0t << 29) | ((uint32_t)j->wrapNibble << 16);
        packed = NitroPort_Gx3dTexIs5551(param) && !(j->scale == 2u && NitroPort_Gx3dKeepCoverage(param));

        NitroPort_Gx3dDecodeTextureTiled(&banks, param, 0u, tiled1x);
        NitroPort_Gx3dUntileRGBA8(tiled1x, w, h, lin);
        holes = any_holes(lin, n);
        aaCutout = is_aa_cutout(param, lin, n);
        compute_seam_clamp(param, 1, holes, lin, w, h, &clampS, &clampT);

        if (j->scale == 2u) {
            int ws = clampS ? NITRO_XBRZ_CLAMP : xbrz_wrap(param, 16, 18);
            int wt = clampT ? NITRO_XBRZ_CLAMP : xbrz_wrap(param, 17, 19);
            memset(info, 0, n);
            NitroPort_Xbrz2xCorners(lin, w, h, ws, wt, 0, info, 0, h);
            NitroPort_Xbrz2xHybridBlend(lin, w, h, ws, wt, info, out2x, 0, h);
            NitroPort_Xbrz2xFxaaRows(out2x, fxaa2x, w * 2u, h * 2u, 0, h * 2u);
            xbrz_tile_rows(fxaa2x, w * 2u, h * 2u, 0, h * 2u, out2x);
            if (packed) {
                rawBytes = n * 4u * 2u;
                NitroPort_Gx3dPackRGBA5551(out2x, (uint16_t *)finalBuf, n * 4u);
            } else {
                rawBytes = n * 4u * 4u;
                memcpy(finalBuf, out2x, rawBytes);
            }
        } else {
            if (packed) {
                rawBytes = n * 2u;
                NitroPort_Gx3dFilterTexelsTiled5551(lin, w, h, 1u, (uint16_t *)finalBuf);
            } else {
                rawBytes = n * 4u;
                NitroPort_Gx3dFilterTexelsTiled(lin, w, h, 1u, (uint32_t *)finalBuf);
            }
        }

        /* Hash final output bytes so identical blobs across wrap modes share storage. */
        {
            uint64_t oh64 = UINT64_C(14695981039346656037);
            uint32_t oh32 = 0x9E3779B9u;
            size_t i;
            for (i = 0; i + 4u <= rawBytes; i += 4u) {
                uint32_t wd = rd_u32(finalBuf + i);
                oh64 = (oh64 ^ (uint64_t)wd) * UINT64_C(1099511628211);
                oh32 = (oh32 + wd) * 2654435761u;
                oh32 ^= oh32 >> 15;
            }
            j->outHash64 = oh64 ^ (uint64_t)rawBytes;
            j->outHash32 = oh32;
        }

        meta = (uint16_t)((log2_dim8(w) << TEXCACHE_META_W_SHIFT) |
                          (log2_dim8(h) << TEXCACHE_META_H_SHIFT) |
                          (j->scale == 2u ? TEXCACHE_META_SCALE2 : 0u) |
                          (packed ? TEXCACHE_META_PACKED5551 : 0u) |
                          (holes ? TEXCACHE_META_HOLES : 0u) |
                          (aaCutout ? TEXCACHE_META_AACUTOUT : 0u) |
                          (clampS ? TEXCACHE_META_CLAMPS : 0u) |
                          (clampT ? TEXCACHE_META_CLAMPT : 0u));

        compLen = lz4_compress_block(finalBuf, rawBytes, compTmp, rawBytes);
        if (compLen == 0 || compLen >= rawBytes) {
            /* Incompressible: store raw */
            meta |= TEXCACHE_META_RAW;
            j->compSize = (uint32_t)rawBytes;
            j->compBuf = (uint8_t *)malloc(rawBytes);
            memcpy(j->compBuf, finalBuf, rawBytes);
        } else {
            if (sVerifyLz4) {
                size_t got = lz4_decompress_block(compTmp, compLen, verTmp, rawBytes);
                if (got != rawBytes || memcmp(verTmp, finalBuf, rawBytes) != 0) {
                    fprintf(stderr, "FATAL: LZ4 round-trip mismatch on job %zu\n", idx);
                    exit(2);
                }
            }
            j->compSize = (uint32_t)compLen;
            j->compBuf = (uint8_t *)malloc(compLen);
            memcpy(j->compBuf, compTmp, compLen);
        }
        if (j->compSize > TEXCACHE_MAX_COMP) {
            free(j->compBuf);
            j->compBuf = NULL;
            j->compSize = 0;
            j->ok = 0;
        } else {
            j->rawMeta = meta;
            j->ok = 1;
        }

        free(j->texBytes);  j->texBytes = NULL;
        free(j->descBytes); j->descBytes = NULL;
        free(j->palBytes);  j->palBytes = NULL;
    }

    free(tiled1x); free(lin); free(info); free(out2x); free(fxaa2x);
    free(finalBuf); free(compTmp); free(verTmp);
    free(texSlot0); free(texSlot1); free(palSlot0);
    return NULL;
}

/* ------------------------------------------- Manifest + BW2PAK Reader */
typedef struct PakEntry { uint32_t id, off, sz; } PakEntry;
typedef struct ManifestMap { uint32_t id; char path[64]; } ManifestMap;

static int parse_manifest(const char *path, ManifestMap **outMap)
{
    FILE *f = fopen(path, "rb");
    long fsz;
    char *txt, *p;
    ManifestMap *arr = NULL;
    int cnt = 0, cap = 0;

    if (!f) return 0;
    fseek(f, 0, SEEK_END);
    fsz = ftell(f);
    fseek(f, 0, SEEK_SET);
    txt = (char *)malloc((size_t)fsz + 1u);
    if (!txt) { fclose(f); return 0; }
    if (fread(txt, 1, (size_t)fsz, f) != (size_t)fsz) { free(txt); fclose(f); return 0; }
    txt[fsz] = '\0';
    fclose(f);

    p = txt;
    while ((p = strstr(p, "\"id\"")) != NULL) {
        char *colon = strchr(p + 4, ':');
        char *pathKey, *q1, *q2;
        uint32_t id;
        if (!colon) break;
        id = (uint32_t)strtoul(colon + 1, NULL, 10);
        pathKey = strstr(colon, "\"path\"");
        if (!pathKey) break;
        q1 = strchr(pathKey + 6, '"');
        if (!q1) break;
        q1++;
        q2 = strchr(q1, '"');
        if (!q2) break;
        if (cnt >= cap) {
            cap = cap ? cap * 2 : 512;
            arr = (ManifestMap *)realloc(arr, (size_t)cap * sizeof(ManifestMap));
        }
        arr[cnt].id = id;
        {
            size_t n = (size_t)(q2 - q1);
            if (n >= sizeof(arr[cnt].path)) n = sizeof(arr[cnt].path) - 1u;
            memcpy(arr[cnt].path, q1, n);
            arr[cnt].path[n] = '\0';
        }
        cnt++;
        p = q2 + 1;
    }
    free(txt);
    *outMap = arr;
    return cnt;
}

static int find_manifest_id(const ManifestMap *m, int cnt, const char *path)
{
    int i;
    for (i = 0; i < cnt; i++) {
        if (strcmp(m[i].path, path) == 0) return (int)m[i].id;
    }
    return -1;
}

static uint8_t *read_pak_file(FILE *fp, const PakEntry *entries, uint32_t count, uint32_t fid, size_t *outSz)
{
    uint32_t i;
    for (i = 0; i < count; i++) {
        if (entries[i].id == fid) {
            uint8_t *buf = (uint8_t *)malloc(entries[i].sz);
            if (!buf) return NULL;
            fseek(fp, (long)entries[i].off, SEEK_SET);
            if (fread(buf, 1, entries[i].sz, fp) != entries[i].sz) { free(buf); return NULL; }
            *outSz = entries[i].sz;
            return buf;
        }
    }
    return NULL;
}

static int cmp_entry(const void *a, const void *b)
{
    const TexCacheEntry *ea = (const TexCacheEntry *)a;
    const TexCacheEntry *eb = (const TexCacheEntry *)b;
    if (ea->key64 < eb->key64) return -1;
    if (ea->key64 > eb->key64) return 1;
    return 0;
}

/* Output blob dedup map */
typedef struct BlobSlot {
    uint64_t hash64;
    uint32_t hash32;
    uint32_t compSize;
    uint32_t offset;
    uint32_t used;
} BlobSlot;

int main(int argc, char **argv)
{
    const char *pakPath = NULL, *manifestPath = NULL, *outPath = NULL;
    int threads = 8;
    int i;
    FILE *fp;
    uint8_t pakHdr[68];
    uint32_t pakCount;
    PakEntry *pakEntries;
    ManifestMap *mMap = NULL;
    int mCount;
    struct timespec t0, t1;

    /* NARCs to extract BMD0 material wrap modes from (incl. exterior/interior 3D props) */
    static const char *kWrapNarcs[] = {
        "a/0/0/8", "a/0/1/1", "a/1/1/6", "a/0/4/6", "a/0/7/4",
        "a/2/9/0", "a/0/4/4", "a/2/6/3", "a/2/0/2", "a/1/6/8",
        "a/2/2/5", "a/2/2/6"
    };
    /* NARCs to pre-xBRZ 2x (Overworld maps, buildings, landmarks, exterior/interior props).
     * 1x Battle/Title textures and tiny <32x32 sprites decode faster on CPU
     * (<0.3 ms) than a RomFS IPC read, so only >=32x32 2x xBRZ textures are cached. */
    static const char *kXbrz2xNarcs[] = {
        "a/0/1/4", "a/0/1/1", "a/1/1/6", "a/0/4/6", "a/0/7/4",
        "a/2/9/0", "a/0/4/4", "a/2/6/3", "a/2/0/2", "a/1/6/8",
        "a/1/0/8", "a/1/0/4", "a/2/3/3", "a/0/3/9",
        "a/1/7/4", "a/1/7/5"
    };

    for (i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--pak") == 0 && i + 1 < argc) pakPath = argv[++i];
        else if (strcmp(argv[i], "--manifest") == 0 && i + 1 < argc) manifestPath = argv[++i];
        else if (strcmp(argv[i], "--out") == 0 && i + 1 < argc) outPath = argv[++i];
        else if (strcmp(argv[i], "--threads") == 0 && i + 1 < argc) threads = atoi(argv[++i]);
        else if (strcmp(argv[i], "--verify") == 0) sVerifyLz4 = 1;
    }
    if (!pakPath || !manifestPath || !outPath) {
        fprintf(stderr, "Usage: %s --pak <file.pak> --manifest <manifest.json> --out <texcache.bin> [--threads N] [--verify]\n", argv[0]);
        return 1;
    }
    if (threads < 1) threads = 1;
    if (threads > 32) threads = 32;

    clock_gettime(CLOCK_MONOTONIC, &t0);

    mCount = parse_manifest(manifestPath, &mMap);
    if (mCount <= 0) { fprintf(stderr, "Failed to parse manifest: %s\n", manifestPath); return 1; }

    fp = fopen(pakPath, "rb");
    if (!fp) { fprintf(stderr, "Failed to open pak: %s\n", pakPath); return 1; }
    if (fread(pakHdr, 1, 68, fp) != 68 || memcmp(pakHdr, "BW2PAK\0\0", 8) != 0) {
        fprintf(stderr, "Invalid BW2PAK header\n");
        return 1;
    }
    pakCount = rd_u32(pakHdr + 64);
    pakEntries = (PakEntry *)malloc(pakCount * sizeof(PakEntry));
    for (i = 0; i < (int)pakCount; i++) {
        uint8_t eb[12];
        if (fread(eb, 1, 12, fp) != 12) { fprintf(stderr, "Truncated pak index\n"); return 1; }
        pakEntries[i].id  = rd_u32(eb);
        pakEntries[i].off = rd_u32(eb + 4);
        pakEntries[i].sz  = rd_u32(eb + 8);
    }

    dedup_init(262144u);

    /* Pass 1: collect exact material wrap modes from BMD0s */
    for (i = 0; i < (int)(sizeof(kWrapNarcs) / sizeof(kWrapNarcs[0])); i++) {
        int fid = find_manifest_id(mMap, mCount, kWrapNarcs[i]);
        size_t sz = 0;
        uint8_t *buf;
        if (fid < 0) continue;
        buf = read_pak_file(fp, pakEntries, pakCount, (uint32_t)fid, &sz);
        if (!buf) continue;
        walk_narc(buf, sz, 0, 2u);
        free(buf);
    }

    /* Pass 2: collect >=32x32 2x xBRZ jobs */
    for (i = 0; i < (int)(sizeof(kXbrz2xNarcs) / sizeof(kXbrz2xNarcs[0])); i++) {
        int fid = find_manifest_id(mMap, mCount, kXbrz2xNarcs[i]);
        size_t sz = 0;
        uint8_t *buf;
        if (fid < 0) continue;
        buf = read_pak_file(fp, pakEntries, pakCount, (uint32_t)fid, &sz);
        if (!buf) continue;
        walk_narc(buf, sz, 1, 2u);
        free(buf);
    }
    fclose(fp);
    free(pakEntries);
    free(mMap);

    /* Pass 3: run multi-threaded xBRZ + Morton swizzle + LZ4 compression */
    {
        pthread_t th[32];
        for (i = 0; i < threads; i++) pthread_create(&th[i], NULL, worker_main, NULL);
        for (i = 0; i < threads; i++) pthread_join(th[i], NULL);
    }

    /* Pass 4: deduplicate identical compressed blobs and write texcache.bin */
    {
        FILE *out = fopen(outPath, "wb");
        TexCacheHeader hdr;
        size_t okCount = 0, outIdx = 0;
        TexCacheEntry *idx;
        size_t blobMask = 1u;
        BlobSlot *blobMap;
        uint32_t curOff, maxComp = 0;
        size_t jIdx, uniqueBlobs = 0, rawTotal = 0, dedupSaved = 0;
        uint8_t **blobPtrs;
        uint32_t *blobLens;

        if (!out) { fprintf(stderr, "Cannot open output: %s\n", outPath); return 1; }
        for (jIdx = 0; jIdx < sJobCount; jIdx++) {
            if (sJobs[jIdx].ok) okCount++;
        }
        idx = (TexCacheEntry *)calloc(okCount ? okCount : 1u, sizeof(TexCacheEntry));
        blobPtrs = (uint8_t **)malloc((okCount ? okCount : 1u) * sizeof(uint8_t *));
        blobLens = (uint32_t *)malloc((okCount ? okCount : 1u) * sizeof(uint32_t));
        while (blobMask < okCount * 2u + 16u) blobMask <<= 1;
        blobMap = (BlobSlot *)calloc(blobMask, sizeof(BlobSlot));
        blobMask -= 1u;

        curOff = (uint32_t)(sizeof(TexCacheHeader) + okCount * sizeof(TexCacheEntry));
        for (jIdx = 0; jIdx < sJobCount; jIdx++) {
            TexJob *j = &sJobs[jIdx];
            size_t bIdx;
            uint32_t assignedOff = 0;
            int found = 0;
            size_t rawSz;
            if (!j->ok) continue;
            bIdx = (size_t)(j->outHash64 ^ j->outHash32) & blobMask;
            rawSz = (size_t)j->width * j->height * (j->scale == 2u ? 4u : 1u) *
                    ((j->rawMeta & TEXCACHE_META_PACKED5551) ? 2u : 4u);
            rawTotal += rawSz;

            for (;;) {
                if (!blobMap[bIdx].used) {
                    blobMap[bIdx].used = 1u;
                    blobMap[bIdx].hash64 = j->outHash64;
                    blobMap[bIdx].hash32 = j->outHash32;
                    blobMap[bIdx].compSize = j->compSize;
                    blobMap[bIdx].offset = curOff;
                    assignedOff = curOff;
                    blobPtrs[uniqueBlobs] = j->compBuf;
                    blobLens[uniqueBlobs] = j->compSize;
                    uniqueBlobs++;
                    curOff += j->compSize;
                    if (j->compSize > maxComp) maxComp = j->compSize;
                    break;
                }
                if (blobMap[bIdx].hash64 == j->outHash64 &&
                    blobMap[bIdx].hash32 == j->outHash32 &&
                    blobMap[bIdx].compSize == j->compSize) {
                    assignedOff = blobMap[bIdx].offset;
                    dedupSaved += j->compSize;
                    found = 1;
                    break;
                }
                bIdx = (bIdx + 1u) & blobMask;
            }
            if (found) { free(j->compBuf); j->compBuf = NULL; }

            idx[outIdx].key64      = j->key64;
            idx[outIdx].verify32   = j->verify32;
            idx[outIdx].dataOffset = assignedOff;
            idx[outIdx].compSize   = j->compSize;
            idx[outIdx].rawMeta    = j->rawMeta;
            idx[outIdx].reserved   = 0u;
            outIdx++;
        }

        qsort(idx, okCount, sizeof(TexCacheEntry), cmp_entry);

        memset(&hdr, 0, sizeof(hdr));
        hdr.magic = TEXCACHE_MAGIC;
        hdr.version = TEXCACHE_VERSION;
        hdr.entryCount = (uint32_t)okCount;
        hdr.maxCompBytes = maxComp;
        memcpy(hdr.romSha1, pakHdr + 44, 20);
        hdr.flags = 3u; /* bit0: 2x xBRZ+FXAA, bit1: 1x filtered */

        fwrite(&hdr, 1, sizeof(hdr), out);
        fwrite(idx, sizeof(TexCacheEntry), okCount, out);
        for (jIdx = 0; jIdx < uniqueBlobs; jIdx++) {
            fwrite(blobPtrs[jIdx], 1, blobLens[jIdx], out);
            free(blobPtrs[jIdx]);
        }
        fclose(out);
        free(idx); free(blobMap); free(blobPtrs); free(blobLens);

        clock_gettime(CLOCK_MONOTONIC, &t1);
        {
            double sec = (double)(t1.tv_sec - t0.tv_sec) + (double)(t1.tv_nsec - t0.tv_nsec) * 1e-9;
            printf("[texcache] built %s: %zu entries (%zu unique blobs, %.2f MB deduped), "
                   "%.2f MB raw -> %.2f MB file (%.2fx), maxBlob=%u B in %.2fs (%d threads)\n",
                   outPath, okCount, uniqueBlobs, (double)dedupSaved / 1048576.0,
                   (double)rawTotal / 1048576.0, (double)curOff / 1048576.0,
                   curOff ? ((double)rawTotal / (double)curOff) : 0.0,
                   maxComp, sec, threads);
        }
    }

    free(sJobs);
    free(sDedup);
    return 0;
}
