/*
 * nds_map_render.c — Native Nitro 3D (BMD0 + BTX0 + BLD) orthographic top-down
 * / 3/4-tilt software rasterizer for Pokémon Black 2 / White 2 route & dungeon maps.
 *
 * Compile: clang -O3 -Wall -Wextra nds_map_render.c -o nds_map_render -lz -lm
 *
 * Usage:
 *   nds_map_render <out.png> <width> <height> <minX> <minZ> <scale> <tilt>
 *     [-t <btx0_file>]...               (map textures, checked in order)
 *     [-m <bmd0_file> <tx> <ty> <tz> <rotY_deg>]...   (map chunks / props)
 *     [-b <btx0_file>]...               (building textures, switches active texbank for following -m)
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>

static uint16_t rd16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static int16_t  rds16(const uint8_t *p) { return (int16_t)rd16(p); }
static uint32_t rd32(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
static int32_t rds32(const uint8_t *p) { return (int32_t)rd32(p); }

static uint8_t *read_entire_file(const char *path, size_t *out_sz) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    if (sz <= 0) { fclose(f); return NULL; }
    fseek(f, 0, SEEK_SET);
    uint8_t *buf = (uint8_t *)malloc((size_t)sz);
    if (!buf) { fclose(f); return NULL; }
    if (fread(buf, 1, (size_t)sz, f) != (size_t)sz) { free(buf); fclose(f); return NULL; }
    fclose(f);
    *out_sz = (size_t)sz;
    return buf;
}

/* ============================================================================
 * Minimal PNG Writer (RGBA8 via zlib)
 * ============================================================================ */
static void wr_be32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v >> 24); p[1] = (uint8_t)(v >> 16);
    p[2] = (uint8_t)(v >> 8);  p[3] = (uint8_t)(v & 0xFF);
}
static void write_png_chunk(FILE *f, const char tag[4], const uint8_t *data, uint32_t len) {
    uint8_t hdr[8];
    wr_be32(hdr, len);
    memcpy(hdr + 4, tag, 4);
    fwrite(hdr, 1, 8, f);
    if (len) fwrite(data, 1, len, f);
    uLong crc = crc32(0L, Z_NULL, 0);
    crc = crc32(crc, (const Bytef *)tag, 4);
    if (len) crc = crc32(crc, (const Bytef *)data, len);
    uint8_t cb[4];
    wr_be32(cb, (uint32_t)crc);
    fwrite(cb, 1, 4, f);
}
static int save_png_rgba(const char *path, int w, int h, const uint8_t *rgba) {
    size_t row_bytes = (size_t)w * 3;
    size_t stride = row_bytes + 1;
    uint8_t *raw = (uint8_t *)malloc(stride * (size_t)h);
    if (!raw) return 0;
    for (int y = 0; y < h; y++) {
        uint8_t *dst = raw + (size_t)y * stride;
        const uint8_t *src = rgba + (size_t)y * (size_t)w * 4;
        dst[0] = 1; /* Sub filter: shrinks flat pixel-art runs dramatically */
        for (int x = 0; x < w; x++) {
            uint8_t r = src[x * 4 + 0], g = src[x * 4 + 1], b = src[x * 4 + 2];
            uint8_t pr = x ? src[(x - 1) * 4 + 0] : 0;
            uint8_t pg = x ? src[(x - 1) * 4 + 1] : 0;
            uint8_t pb = x ? src[(x - 1) * 4 + 2] : 0;
            dst[1 + x * 3 + 0] = (uint8_t)(r - pr);
            dst[1 + x * 3 + 1] = (uint8_t)(g - pg);
            dst[1 + x * 3 + 2] = (uint8_t)(b - pb);
        }
    }
    uLongf comp_cap = compressBound((uLong)(stride * (size_t)h));
    uint8_t *comp = (uint8_t *)malloc(comp_cap);
    if (!comp) { free(raw); return 0; }
    if (compress2(comp, &comp_cap, raw, (uLong)(stride * (size_t)h), 9) != Z_OK) {
        free(raw); free(comp); return 0;
    }
    free(raw);
    FILE *f = fopen(path, "wb");
    if (!f) { free(comp); return 0; }
    static const uint8_t sig[8] = {137,80,78,71,13,10,26,10};
    fwrite(sig, 1, 8, f);
    uint8_t ihdr[13];
    wr_be32(ihdr + 0, (uint32_t)w);
    wr_be32(ihdr + 4, (uint32_t)h);
    ihdr[8] = 8; ihdr[9] = 2; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
    write_png_chunk(f, "IHDR", ihdr, 13);
    write_png_chunk(f, "IDAT", comp, (uint32_t)comp_cap);
    write_png_chunk(f, "IEND", NULL, 0);
    fclose(f);
    free(comp);
    return 1;
}

/* ============================================================================
 * Nitro Dict Parser
 * ============================================================================ */
typedef struct {
    char name[17];
    const uint8_t *data;
    uint16_t entry_sz;
} NitroDictEntry;

static int parse_nitro_dict(const uint8_t *buf, size_t buf_sz, size_t off,
                            NitroDictEntry *out, int max_out) {
    if (off + 8 > buf_sz) return 0;
    int cnt = buf[off + 1];
    uint16_t entry_hdr_off = rd16(buf + off + 6);
    size_t dh = off + entry_hdr_off;
    if (dh + 4 > buf_sz) return 0;
    uint16_t esz = rd16(buf + dh);
    size_t eoff = dh + 4;
    size_t noff = eoff + (size_t)cnt * esz;
    if (noff + (size_t)cnt * 16 > buf_sz) return 0;
    int n = cnt < max_out ? cnt : max_out;
    for (int i = 0; i < n; i++) {
        memcpy(out[i].name, buf + noff + (size_t)i * 16, 16);
        out[i].name[16] = '\0';
        out[i].data = buf + eoff + (size_t)i * esz;
        out[i].entry_sz = esz;
    }
    return n;
}

/* ============================================================================
 * BTX0 / TEX0 Texture Bank
 * ============================================================================ */
typedef struct {
    char name[17];
    int w, h, fmt, color0_trans;
    const uint8_t *tex_data;
    size_t tex_data_avail;
    const uint8_t *comp_idx;
    size_t comp_idx_avail;
} TexEntry;

typedef struct {
    char name[17];
    const uint8_t *pal_data;
    size_t pal_avail;
} PalEntry;

#define MAX_TEX_FILES 16
#define MAX_TEX_ENTRIES 1024
#define MAX_PAL_ENTRIES 1024

typedef struct {
    uint8_t *raw_files[MAX_TEX_FILES];
    int num_files;
    TexEntry texs[MAX_TEX_ENTRIES];
    int num_tex;
    PalEntry pals[MAX_PAL_ENTRIES];
    int num_pal;
} TexBank;

static void texbank_clear(TexBank *tb) {
    for (int i = 0; i < tb->num_files; i++) free(tb->raw_files[i]);
    memset(tb, 0, sizeof(*tb));
}

static void texbank_add_tex0(TexBank *tb, const uint8_t *buf, size_t sz, size_t tex0_off) {
    if (tex0_off + 60 > sz) return;
    if (memcmp(buf + tex0_off, "TEX0", 4) != 0) return;

    uint16_t tex_dict_rel = rd16(buf + tex0_off + 14);
    uint32_t tex_data_rel = rd32(buf + tex0_off + 20);
    uint32_t comp_data_rel = rd32(buf + tex0_off + 36);
    uint32_t comp_idx_rel  = rd32(buf + tex0_off + 40);
    uint32_t pal_dict_rel  = rd32(buf + tex0_off + 52);
    uint32_t pal_data_rel  = rd32(buf + tex0_off + 56);

    NitroDictEntry ents[256];
    int nt = parse_nitro_dict(buf, sz, tex0_off + tex_dict_rel, ents, 256);
    for (int i = 0; i < nt && tb->num_tex < MAX_TEX_ENTRIES; i++) {
        uint32_t param = rd32(ents[i].data);
        int fmt = (int)((param >> 26) & 7);
        int w = 8 << ((param >> 20) & 7);
        int h = 8 << ((param >> 23) & 7);
        int c0 = (int)((param >> 29) & 1);
        uint32_t vram_off = (param & 0xFFFFu) << 3;
        size_t base_off = tex0_off + (fmt == 5 ? comp_data_rel : tex_data_rel) + vram_off;
        if (base_off >= sz) continue;
        TexEntry *te = &tb->texs[tb->num_tex++];
        memcpy(te->name, ents[i].name, 17);
        te->w = w; te->h = h; te->fmt = fmt; te->color0_trans = c0;
        te->tex_data = buf + base_off;
        te->tex_data_avail = sz - base_off;
        if (fmt == 5) {
            size_t ioff = tex0_off + comp_idx_rel + (vram_off >> 1);
            te->comp_idx = (ioff < sz) ? (buf + ioff) : NULL;
            te->comp_idx_avail = (ioff < sz) ? (sz - ioff) : 0;
        } else {
            te->comp_idx = NULL;
            te->comp_idx_avail = 0;
        }
    }

    int np = parse_nitro_dict(buf, sz, tex0_off + pal_dict_rel, ents, 256);
    for (int i = 0; i < np && tb->num_pal < MAX_PAL_ENTRIES; i++) {
        uint32_t poff = (uint32_t)rd16(ents[i].data) << 3;
        size_t abs_p = tex0_off + pal_data_rel + poff;
        if (abs_p >= sz) continue;
        PalEntry *pe = &tb->pals[tb->num_pal++];
        memcpy(pe->name, ents[i].name, 17);
        pe->pal_data = buf + abs_p;
        pe->pal_avail = sz - abs_p;
    }
}

static void texbank_load_btx(TexBank *tb, const char *path) {
    if (tb->num_files >= MAX_TEX_FILES) return;
    size_t sz = 0;
    uint8_t *buf = read_entire_file(path, &sz);
    if (!buf) return;
    tb->raw_files[tb->num_files++] = buf;
    if (sz >= 20 && (memcmp(buf, "BTX0", 4) == 0 || memcmp(buf, "BMD0", 4) == 0)) {
        uint16_t nb = rd16(buf + 14);
        for (int b = 0; b < nb && 16 + b * 4 + 4 <= (int)sz; b++) {
            uint32_t bo = rd32(buf + 16 + b * 4);
            if (bo + 4 <= sz && memcmp(buf + bo, "TEX0", 4) == 0) {
                texbank_add_tex0(tb, buf, sz, bo);
            }
        }
    }
}

static const TexEntry *texbank_find_tex(const TexBank *tb, const char *name) {
    for (int i = 0; i < tb->num_tex; i++) {
        if (strcmp(tb->texs[i].name, name) == 0) return &tb->texs[i];
    }
    return NULL;
}

static const PalEntry *texbank_find_pal(const TexBank *tb, const char *name) {
    for (int i = 0; i < tb->num_pal; i++) {
        if (strcmp(tb->pals[i].name, name) == 0) return &tb->pals[i];
    }
    return NULL;
}

static inline void rgb555_to_rgba(uint16_t c, uint8_t a, uint8_t out[4]) {
    int r = c & 31, g = (c >> 5) & 31, b = (c >> 10) & 31;
    out[0] = (uint8_t)((r << 3) | (r >> 2));
    out[1] = (uint8_t)((g << 3) | (g >> 2));
    out[2] = (uint8_t)((b << 3) | (b >> 2));
    out[3] = a;
}

static uint16_t pal_color(const PalEntry *pe, size_t idx) {
    if (!pe || idx * 2 + 2 > pe->pal_avail) return 0x7FFF;
    return rd16(pe->pal_data + idx * 2);
}

static uint8_t *decode_texture_rgba(const TexEntry *te, const PalEntry *pe) {
    int w = te->w, h = te->h;
    uint8_t *rgba = (uint8_t *)calloc((size_t)w * (size_t)h, 4);
    if (!rgba) return NULL;

    for (int y = 0; y < h; y++) {
        for (int x = 0; x < w; x++) {
            uint8_t *dst = rgba + ((size_t)y * w + x) * 4;
            int idx_px = y * w + x;
            switch (te->fmt) {
            case 1: { /* A3I5 */
                if ((size_t)idx_px >= te->tex_data_avail) break;
                uint8_t v = te->tex_data[idx_px];
                uint8_t a = (uint8_t)(((v >> 5) * 255 + 3) / 7);
                rgb555_to_rgba(pal_color(pe, v & 31), a, dst);
                break;
            }
            case 2: { /* PLTT4 */
                size_t bo = (size_t)idx_px >> 2;
                if (bo >= te->tex_data_avail) break;
                int ci = (te->tex_data[bo] >> ((idx_px & 3) * 2)) & 3;
                if (ci == 0 && te->color0_trans) { dst[3] = 0; break; }
                rgb555_to_rgba(pal_color(pe, (size_t)ci), 255, dst);
                break;
            }
            case 3: { /* PLTT16 */
                size_t bo = (size_t)idx_px >> 1;
                if (bo >= te->tex_data_avail) break;
                int ci = (idx_px & 1) ? (te->tex_data[bo] >> 4) : (te->tex_data[bo] & 15);
                if (ci == 0 && te->color0_trans) { dst[3] = 0; break; }
                rgb555_to_rgba(pal_color(pe, (size_t)ci), 255, dst);
                break;
            }
            case 4: { /* PLTT256 */
                if ((size_t)idx_px >= te->tex_data_avail) break;
                int ci = te->tex_data[idx_px];
                if (ci == 0 && te->color0_trans) { dst[3] = 0; break; }
                rgb555_to_rgba(pal_color(pe, (size_t)ci), 255, dst);
                break;
            }
            case 5: { /* COMP4x4 */
                int bx = x >> 2, by = y >> 2;
                int bidx = by * (w >> 2) + bx;
                size_t toff = (size_t)bidx * 4 + (size_t)(y & 3);
                size_t ioff = (size_t)bidx * 2;
                if (toff >= te->tex_data_avail || !te->comp_idx || ioff + 2 > te->comp_idx_avail) break;
                int code = (te->tex_data[toff] >> ((x & 3) * 2)) & 3;
                uint16_t pinfo = rd16(te->comp_idx + ioff);
                size_t pbase = (size_t)(pinfo & 0x3FFF) * 2;
                int mode = (pinfo >> 14) & 3;
                uint8_t c0[4], c1[4];
                rgb555_to_rgba(pal_color(pe, pbase + 0), 255, c0);
                rgb555_to_rgba(pal_color(pe, pbase + 1), 255, c1);
                if (code == 0) { memcpy(dst, c0, 4); }
                else if (code == 1) { memcpy(dst, c1, 4); }
                else if (code == 2) {
                    if (mode == 0 || mode == 2) {
                        rgb555_to_rgba(pal_color(pe, pbase + 2), 255, dst);
                    } else if (mode == 1) {
                        for (int k = 0; k < 3; k++) dst[k] = (uint8_t)((c0[k] + c1[k]) >> 1);
                        dst[3] = 255;
                    } else {
                        for (int k = 0; k < 3; k++) dst[k] = (uint8_t)((c0[k] * 5 + c1[k] * 3) >> 3);
                        dst[3] = 255;
                    }
                } else { /* code == 3 */
                    if (mode == 0 || mode == 1) { dst[3] = 0; }
                    else if (mode == 2) { rgb555_to_rgba(pal_color(pe, pbase + 3), 255, dst); }
                    else {
                        for (int k = 0; k < 3; k++) dst[k] = (uint8_t)((c0[k] * 3 + c1[k] * 5) >> 3);
                        dst[3] = 255;
                    }
                }
                break;
            }
            case 6: { /* A5I3 */
                if ((size_t)idx_px >= te->tex_data_avail) break;
                uint8_t v = te->tex_data[idx_px];
                uint8_t a = (uint8_t)(((v >> 3) * 255 + 15) / 31);
                rgb555_to_rgba(pal_color(pe, v & 7), a, dst);
                break;
            }
            case 7: { /* DIRECT */
                size_t bo = (size_t)idx_px * 2;
                if (bo + 2 > te->tex_data_avail) break;
                uint16_t c = rd16(te->tex_data + bo);
                rgb555_to_rgba(c, (c & 0x8000) ? 255 : 0, dst);
                break;
            }
            default:
                dst[0] = 200; dst[1] = 200; dst[2] = 200; dst[3] = 255;
                break;
            }
        }
    }
    return rgba;
}

/* ============================================================================
 * 4x4 Matrix Math & Software Triangle Rasterizer
 * ============================================================================ */
typedef struct { float m[16]; } Mat4; /* column-major: m[col*4 + row] */

static Mat4 mat4_ident(void) {
    Mat4 r; memset(&r, 0, sizeof(r));
    r.m[0] = r.m[5] = r.m[10] = r.m[15] = 1.0f;
    return r;
}
static Mat4 mat4_mul(Mat4 a, Mat4 b) {
    Mat4 r;
    for (int c = 0; c < 4; c++) {
        for (int row = 0; row < 4; row++) {
            float s = 0.0f;
            for (int k = 0; k < 4; k++) s += a.m[k * 4 + row] * b.m[c * 4 + k];
            r.m[c * 4 + row] = s;
        }
    }
    return r;
}
static Mat4 mat4_trans(float x, float y, float z) {
    Mat4 r = mat4_ident();
    r.m[12] = x; r.m[13] = y; r.m[14] = z;
    return r;
}
static Mat4 mat4_scale(float x, float y, float z) {
    Mat4 r = mat4_ident();
    r.m[0] = x; r.m[5] = y; r.m[10] = z;
    return r;
}
static Mat4 mat4_roty(float deg) {
    float rad = deg * (3.14159265358979f / 180.0f);
    float c = cosf(rad), s = sinf(rad);
    Mat4 r = mat4_ident();
    r.m[0] = c;  r.m[8] = s;
    r.m[2] = -s; r.m[10] = c;
    return r;
}
static void mat4_xf_pt(const Mat4 *m, float x, float y, float z, float out[3]) {
    out[0] = m->m[0]*x + m->m[4]*y + m->m[8]*z  + m->m[12];
    out[1] = m->m[1]*x + m->m[5]*y + m->m[9]*z  + m->m[13];
    out[2] = m->m[2]*x + m->m[6]*y + m->m[10]*z + m->m[14];
}
static void mat4_xf_vec(const Mat4 *m, float x, float y, float z, float out[3]) {
    out[0] = m->m[0]*x + m->m[4]*y + m->m[8]*z;
    out[1] = m->m[1]*x + m->m[5]*y + m->m[9]*z;
    out[2] = m->m[2]*x + m->m[6]*y + m->m[10]*z;
}

typedef struct {
    int w, h;
    float minX, minZ, scale, tilt;
    float min_y, max_y;
    uint8_t *rgba;
    float *zbuf;
    uint8_t *xlu_polyid;
} Framebuf;

typedef struct {
    uint8_t *rgba;
    int w, h;
    int repS, repT, flipS, flipT;
    float scaleS, scaleT, transS, transT;
    float diffR, diffG, diffB, alpha;
    int cullBack, cullFront;
    int hasTex;
    int polyID;
    int xluDepthUpdate;
    int depthEqual;
    int hasOpaquePx;
    int hasXluPx;
} BoundMat;

typedef struct {
    float sx, sy, depth, world_y;
    float u, v;
    float r, g, b;
} ScreenVtx;

static inline int wrap_coord(int c, int sz, int rep, int flip) {
    if (sz <= 0) return 0;
    if (!rep) {
        if (c < 0) return 0;
        if (c >= sz) return sz - 1;
        return c;
    }
    if (flip) {
        int period = sz * 2;
        int m = c % period;
        if (m < 0) m += period;
        return (m >= sz) ? (period - 1 - m) : m;
    }
    int m = c % sz;
    return (m < 0) ? (m + sz) : m;
}

static void raster_tri(Framebuf *fb, const BoundMat *bm, int pass,
                       ScreenVtx v0, ScreenVtx v1, ScreenVtx v2) {
    /* Drop geometry that spans decks, including the silk between cocoons. */
    if (v0.world_y < fb->min_y || v1.world_y < fb->min_y || v2.world_y < fb->min_y ||
        v0.world_y > fb->max_y || v1.world_y > fb->max_y || v2.world_y > fb->max_y) return;
    float area = (v1.sx - v0.sx) * (v2.sy - v0.sy) - (v2.sx - v0.sx) * (v1.sy - v0.sy);
    if (fabsf(area) < 1e-4f) return;
    /* In screen space (X right, Y down), CW/CCW culling: */
    if (area < 0.0f) {
        if (bm->cullBack && !bm->cullFront) return;
        ScreenVtx tmp = v1; v1 = v2; v2 = tmp;
        area = -area;
    } else {
        if (bm->cullFront && !bm->cullBack) return;
    }
    float invArea = 1.0f / area;

    int minX = (int)floorf(fminf(v0.sx, fminf(v1.sx, v2.sx)));
    int maxX = (int)ceilf (fmaxf(v0.sx, fmaxf(v1.sx, v2.sx)));
    int minY = (int)floorf(fminf(v0.sy, fminf(v1.sy, v2.sy)));
    int maxY = (int)ceilf (fmaxf(v0.sy, fmaxf(v1.sy, v2.sy)));
    if (minX < 0) minX = 0;
    if (minY < 0) minY = 0;
    if (maxX >= fb->w) maxX = fb->w - 1;
    if (maxY >= fb->h) maxY = fb->h - 1;
    if (minX > maxX || minY > maxY) return;

    for (int py = minY; py <= maxY; py++) {
        float y = (float)py + 0.5f;
        for (int px = minX; px <= maxX; px++) {
            float x = (float)px + 0.5f;
            float w0 = ((v1.sx - x) * (v2.sy - y) - (v2.sx - x) * (v1.sy - y)) * invArea;
            float w1 = ((v2.sx - x) * (v0.sy - y) - (v0.sx - x) * (v2.sy - y)) * invArea;
            float w2 = 1.0f - w0 - w1;
            if (w0 < -1e-4f || w1 < -1e-4f || w2 < -1e-4f) continue;

            float depth = w0 * v0.depth + w1 * v1.depth + w2 * v2.depth;
            size_t pidx = (size_t)py * (size_t)fb->w + (size_t)px;
            if (bm->depthEqual) {
                if (depth < fb->zbuf[pidx] - 1e-3f) continue;
            } else {
                if (depth <= fb->zbuf[pidx]) continue;
            }

            float cr = (w0 * v0.r + w1 * v1.r + w2 * v2.r);
            float cg = (w0 * v0.g + w1 * v1.g + w2 * v2.g);
            float cb = (w0 * v0.b + w1 * v1.b + w2 * v2.b);
            float ca = bm->alpha;

            if (bm->hasTex && bm->rgba) {
                float u = (w0 * v0.u + w1 * v1.u + w2 * v2.u) * bm->scaleS + bm->transS * (float)bm->w;
                float v = (w0 * v0.v + w1 * v1.v + w2 * v2.v) * bm->scaleT + bm->transT * (float)bm->h;
                int tx = wrap_coord((int)floorf(u), bm->w, bm->repS, bm->flipS);
                int ty = wrap_coord((int)floorf(v), bm->h, bm->repT, bm->flipT);
                const uint8_t *tp = bm->rgba + ((size_t)ty * (size_t)bm->w + (size_t)tx) * 4;
                if (tp[3] < 24) continue; /* alpha-cutout for trees/fences/grass */
                cr *= (float)tp[0] / 255.0f;
                cg *= (float)tp[1] / 255.0f;
                cb *= (float)tp[2] / 255.0f;
                ca *= (float)tp[3] / 255.0f;
            }

            if (ca < 0.08f) continue;
            if (pass == 0) {
                if (ca < 0.96f) continue;
                uint8_t *dst = fb->rgba + pidx * 4;
                int ir = (int)(cr * 255.0f + 0.5f); if (ir > 255) ir = 255; if (ir < 0) ir = 0;
                int ig = (int)(cg * 255.0f + 0.5f); if (ig > 255) ig = 255; if (ig < 0) ig = 0;
                int ib = (int)(cb * 255.0f + 0.5f); if (ib > 255) ib = 255; if (ib < 0) ib = 0;
                dst[0] = (uint8_t)ir; dst[1] = (uint8_t)ig; dst[2] = (uint8_t)ib; dst[3] = 255;
                fb->zbuf[pidx] = depth;
            } else {
                if (ca >= 0.96f) continue;
                if (fb->xlu_polyid[pidx] == (uint8_t)bm->polyID) continue;
                uint8_t *dst = fb->rgba + pidx * 4;
                int ir = (int)(cr * 255.0f + 0.5f); if (ir > 255) ir = 255; if (ir < 0) ir = 0;
                int ig = (int)(cg * 255.0f + 0.5f); if (ig > 255) ig = 255; if (ig < 0) ig = 0;
                int ib = (int)(cb * 255.0f + 0.5f); if (ib > 255) ib = 255; if (ib < 0) ib = 0;
                float ia = 1.0f - ca;
                dst[0] = (uint8_t)(ir * ca + dst[0] * ia + 0.5f);
                dst[1] = (uint8_t)(ig * ca + dst[1] * ia + 0.5f);
                dst[2] = (uint8_t)(ib * ca + dst[2] * ia + 0.5f);
                dst[3] = 255;
                fb->xlu_polyid[pidx] = (uint8_t)bm->polyID;
                if (bm->xluDepthUpdate) fb->zbuf[pidx] = depth;
            }
        }
    }
}

/* ============================================================================
 * BMD0 Renderer (Nodes, Materials, SBC, SHP0 Display Lists)
 * ============================================================================ */
static float sign_ext10(uint32_t v) {
    int32_t s = (int32_t)(v & 0x3FFu);
    if (s & 0x200) s -= 0x400;
    return (float)s / 64.0f; /* fx10: 1 sign, 3 int, 6 frac */
}
static float sign_ext10_norm(uint32_t v) {
    int32_t s = (int32_t)(v & 0x3FFu);
    if (s & 0x200) s -= 0x400;
    return (float)s / 512.0f;
}

static Mat4 parse_node_mtx(const uint8_t *p) {
    uint16_t flags = rd16(p);
    p += 2;
    /* pivot scalar (fx16) at +2 */
    int16_t piv_raw = rds16(p);
    p += 2;
    Mat4 m = mat4_ident();
    if (!(flags & 1)) {
        float tx = (float)rds32(p) / 4096.0f;
        float ty = (float)rds32(p + 4) / 4096.0f;
        float tz = (float)rds32(p + 8) / 4096.0f;
        m.m[12] = tx; m.m[13] = ty; m.m[14] = tz;
        p += 12;
    }
    if (flags & 8) {
        /* Pivot rotation */
        int piv = (flags >> 4) & 15;
        int neg = (flags >> 8) & 1;
        int signC = (flags >> 9) & 1;
        int signD = (flags >> 10) & 1;
        float a = (float)rds16(p) / 4096.0f;
        float b = (float)rds16(p + 2) / 4096.0f;
        p += 4;
        float c = signC ? -b : b;
        float d = signD ? -a : a;
        float r[9] = {0};
        int row = piv / 3, col = piv % 3;
        r[row * 3 + col] = neg ? -1.0f : 1.0f;
        int rows[2], cols[2], ri = 0, ci = 0;
        for (int k = 0; k < 3; k++) { if (k != row) rows[ri++] = k; if (k != col) cols[ci++] = k; }
        r[rows[0]*3 + cols[0]] = a;
        r[rows[0]*3 + cols[1]] = b;
        r[rows[1]*3 + cols[0]] = c;
        r[rows[1]*3 + cols[1]] = d;
        /* Nitro uses row-vector 3x3 (basis vectors in rows) -> column-vector Mat4 (basis vectors in columns) */
        for (int rr = 0; rr < 3; rr++)
            for (int cc = 0; cc < 3; cc++)
                m.m[rr * 4 + cc] = r[rr * 3 + cc];
    } else if (!(flags & 2)) {
        float r[9];
        r[0] = (float)piv_raw / 4096.0f;
        for (int k = 1; k < 9; k++) { r[k] = (float)rds16(p) / 4096.0f; p += 2; }
        for (int rr = 0; rr < 3; rr++)
            for (int cc = 0; cc < 3; cc++)
                m.m[rr * 4 + cc] = r[rr * 3 + cc];
    }
    if (!(flags & 4)) {
        float sx = (float)rds32(p) / 4096.0f;
        float sy = (float)rds32(p + 4) / 4096.0f;
        float sz = (float)rds32(p + 8) / 4096.0f;
        m = mat4_mul(m, mat4_scale(sx, sy, sz));
    }
    return m;
}

static void render_shape_dl(Framebuf *fb, const BoundMat *bm, int pass, const Mat4 *curMtx,
                            const Mat4 *mtxStack, float posScale,
                            const uint8_t *dl, size_t dl_sz) {
    Mat4 active = *curMtx;
    Mat4 localStack[32];
    memcpy(localStack, mtxStack, sizeof(localStack));
    Mat4 dlStack[32];
    int dlSp = 0;
    int prim = -1;
    ScreenVtx vbuf[4];
    int vcnt = 0;
    float vx = 0, vy = 0, vz = 0;
    float tu = 0, tv = 0;
    float cr = bm->diffR, cg = bm->diffG, cb = bm->diffB;
    float shade = 1.0f;
    int use_vtx_col = 0;

    static const int kParamCnt[128] = {
        [0x00]=0,[0x10]=1,[0x11]=0,[0x12]=1,[0x13]=1,[0x14]=1,[0x15]=0,[0x16]=16,
        [0x17]=12,[0x18]=16,[0x19]=12,[0x1A]=9,[0x1B]=3,[0x1C]=3,[0x20]=1,[0x21]=1,
        [0x22]=1,[0x23]=2,[0x24]=1,[0x25]=1,[0x26]=1,[0x27]=1,[0x28]=1,[0x29]=1,
        [0x2A]=1,[0x2B]=1,[0x30]=1,[0x31]=1,[0x32]=1,[0x33]=1,[0x34]=32,[0x40]=1,
        [0x41]=0,[0x50]=1,[0x60]=1,[0x70]=3,[0x71]=2,[0x72]=1
    };

    size_t p = 0;
    while (p + 4 <= dl_sz) {
        uint8_t cmds[4] = { dl[p], dl[p+1], dl[p+2], dl[p+3] };
        p += 4;
        for (int ci = 0; ci < 4; ci++) {
            uint8_t cmd = cmds[ci];
            int np = (cmd < 128) ? kParamCnt[cmd] : 0;
            if (p + (size_t)np * 4 > dl_sz) return;
            const uint8_t *args = dl + p;
            p += (size_t)np * 4;

            int emit = 0;
            switch (cmd) {
            case 0x00: break;
            case 0x11: { /* MTX_PUSH */
                if (dlSp < 32) dlStack[dlSp++] = active;
                break;
            }
            case 0x12: { /* MTX_POP */
                int32_t offs = (int32_t)(rd32(args) & 0x3Fu);
                if (offs & 0x20) offs -= 0x40;
                dlSp -= offs;
                if (dlSp < 0) dlSp = 0;
                if (dlSp >= 32) dlSp = 31;
                active = dlStack[dlSp];
                break;
            }
            case 0x13: { /* MTX_STORE */
                uint32_t idx = rd32(args) & 31u;
                localStack[idx] = active;
                break;
            }
            case 0x14: { /* MTX_RESTORE */
                uint32_t idx = rd32(args) & 31u;
                active = localStack[idx];
                break;
            }
            case 0x15: { /* MTX_IDENTITY */
                active = mat4_ident();
                break;
            }
            case 0x16: { /* MTX_LOAD_4x4 */
                Mat4 m;
                for (int k = 0; k < 16; k++) m.m[k] = (float)rds32(args + (size_t)k * 4) / 4096.0f;
                active = m;
                break;
            }
            case 0x17: { /* MTX_LOAD_4x3 */
                Mat4 m = mat4_ident();
                for (int c = 0; c < 4; c++)
                    for (int r = 0; r < 3; r++)
                        m.m[c * 4 + r] = (float)rds32(args + (size_t)(c * 3 + r) * 4) / 4096.0f;
                active = m;
                break;
            }
            case 0x18: { /* MTX_MULT_4x4 */
                Mat4 m;
                for (int k = 0; k < 16; k++) m.m[k] = (float)rds32(args + (size_t)k * 4) / 4096.0f;
                active = mat4_mul(active, m);
                break;
            }
            case 0x19: { /* MTX_MULT_4x3 */
                Mat4 m = mat4_ident();
                for (int c = 0; c < 4; c++)
                    for (int r = 0; r < 3; r++)
                        m.m[c * 4 + r] = (float)rds32(args + (size_t)(c * 3 + r) * 4) / 4096.0f;
                active = mat4_mul(active, m);
                break;
            }
            case 0x1A: { /* MTX_MULT_3x3 */
                Mat4 m = mat4_ident();
                for (int c = 0; c < 3; c++)
                    for (int r = 0; r < 3; r++)
                        m.m[c * 4 + r] = (float)rds32(args + (size_t)(c * 3 + r) * 4) / 4096.0f;
                active = mat4_mul(active, m);
                break;
            }
            case 0x1B: { /* MTX_SCALE */
                float sx = (float)rds32(args) / 4096.0f;
                float sy = (float)rds32(args + 4) / 4096.0f;
                float sz = (float)rds32(args + 8) / 4096.0f;
                active = mat4_mul(active, mat4_scale(sx, sy, sz));
                break;
            }
            case 0x1C: { /* MTX_TRANS */
                float tx = (float)rds32(args) / 4096.0f;
                float ty = (float)rds32(args + 4) / 4096.0f;
                float tz = (float)rds32(args + 8) / 4096.0f;
                active = mat4_mul(active, mat4_trans(tx, ty, tz));
                break;
            }
            case 0x20: { /* COLOR */
                uint32_t c = rd32(args);
                cr = (float)(c & 31) / 31.0f;
                cg = (float)((c >> 5) & 31) / 31.0f;
                cb = (float)((c >> 10) & 31) / 31.0f;
                use_vtx_col = 1;
                break;
            }
            case 0x21: { /* NORMAL */
                uint32_t n = rd32(args);
                float nx = sign_ext10_norm(n);
                float ny = sign_ext10_norm(n >> 10);
                float nz = sign_ext10_norm(n >> 20);
                float wn[3];
                mat4_xf_vec(&active, nx, ny, nz, wn);
                float len = sqrtf(wn[0]*wn[0] + wn[1]*wn[1] + wn[2]*wn[2]);
                if (len > 1e-5f) { wn[0] /= len; wn[1] /= len; wn[2] /= len; }
                /* Bright crisp sunlight from top-front-left */
                float ndotl = wn[0]*(-0.22f) + wn[1]*(0.88f) + wn[2]*(0.42f);
                if (ndotl < 0.0f) ndotl = 0.0f;
                shade = 0.68f + 0.32f * ndotl;
                /* NDS GX hardware: NORMAL overwrites vertex color with lighting output */
                use_vtx_col = 0;
                break;
            }
            case 0x22: { /* TEXCOORD */
                uint32_t tc = rd32(args);
                tu = (float)(int16_t)(tc & 0xFFFF) / 16.0f;
                tv = (float)(int16_t)(tc >> 16) / 16.0f;
                break;
            }
            case 0x23: { /* VTX_16 */
                uint32_t a0 = rd32(args), a1 = rd32(args + 4);
                vx = (float)(int16_t)(a0 & 0xFFFF) / 4096.0f;
                vy = (float)(int16_t)(a0 >> 16) / 4096.0f;
                vz = (float)(int16_t)(a1 & 0xFFFF) / 4096.0f;
                emit = 1;
                break;
            }
            case 0x24: { /* VTX_10 */
                uint32_t a0 = rd32(args);
                vx = sign_ext10(a0);
                vy = sign_ext10(a0 >> 10);
                vz = sign_ext10(a0 >> 20);
                emit = 1;
                break;
            }
            case 0x25: { /* VTX_XY */
                uint32_t a0 = rd32(args);
                vx = (float)(int16_t)(a0 & 0xFFFF) / 4096.0f;
                vy = (float)(int16_t)(a0 >> 16) / 4096.0f;
                emit = 1;
                break;
            }
            case 0x26: { /* VTX_XZ */
                uint32_t a0 = rd32(args);
                vx = (float)(int16_t)(a0 & 0xFFFF) / 4096.0f;
                vz = (float)(int16_t)(a0 >> 16) / 4096.0f;
                emit = 1;
                break;
            }
            case 0x27: { /* VTX_YZ */
                uint32_t a0 = rd32(args);
                vy = (float)(int16_t)(a0 & 0xFFFF) / 4096.0f;
                vz = (float)(int16_t)(a0 >> 16) / 4096.0f;
                emit = 1;
                break;
            }
            case 0x28: { /* VTX_DIFF */
                uint32_t a0 = rd32(args);
                int32_t dx = (int32_t)(a0 & 0x3FF); if (dx & 0x200) dx -= 0x400;
                int32_t dy = (int32_t)((a0 >> 10) & 0x3FF); if (dy & 0x200) dy -= 0x400;
                int32_t dz = (int32_t)((a0 >> 20) & 0x3FF); if (dz & 0x200) dz -= 0x400;
                vx += (float)dx / 4096.0f;
                vy += (float)dy / 4096.0f;
                vz += (float)dz / 4096.0f;
                emit = 1;
                break;
            }
            case 0x40: { /* BEGIN_VTXS */
                prim = (int)(rd32(args) & 3u);
                vcnt = 0;
                break;
            }
            case 0x41: { /* END_VTXS */
                prim = -1;
                vcnt = 0;
                break;
            }
            default: break;
            }

            if (emit && prim >= 0) {
                float wp[3];
                mat4_xf_pt(&active, vx * posScale, vy * posScale, vz * posScale, wp);
                ScreenVtx sv;
                sv.sx = (wp[0] - fb->minX) * fb->scale;
                sv.sy = (wp[2] - fb->minZ - fb->tilt * wp[1]) * fb->scale;
                /* Orthographic camera from above + slightly south: higher Y and larger Z are closer */
                sv.world_y = wp[1];
                sv.depth = wp[1] + fb->tilt * wp[2];
                sv.u = tu;
                sv.v = tv;
                float mult = use_vtx_col ? 1.0f : shade;
                sv.r = (use_vtx_col ? cr : 1.0f) * mult;
                sv.g = (use_vtx_col ? cg : 1.0f) * mult;
                sv.b = (use_vtx_col ? cb : 1.0f) * mult;

                if (prim == 0) { /* TRIANGLES */
                    vbuf[vcnt++] = sv;
                    if (vcnt == 3) {
                        raster_tri(fb, bm, pass, vbuf[0], vbuf[1], vbuf[2]);
                        vcnt = 0;
                    }
                } else if (prim == 1) { /* QUADS */
                    vbuf[vcnt++] = sv;
                    if (vcnt == 4) {
                        raster_tri(fb, bm, pass, vbuf[0], vbuf[1], vbuf[2]);
                        raster_tri(fb, bm, pass, vbuf[0], vbuf[2], vbuf[3]);
                        vcnt = 0;
                    }
                } else if (prim == 2) { /* TRI_STRIP */
                    if (vcnt < 3) {
                        vbuf[vcnt++] = sv;
                        if (vcnt == 3) raster_tri(fb, bm, pass, vbuf[0], vbuf[1], vbuf[2]);
                    } else {
                        if (vcnt & 1) raster_tri(fb, bm, pass, vbuf[2], vbuf[1], sv);
                        else          raster_tri(fb, bm, pass, vbuf[1], vbuf[2], sv);
                        vbuf[0] = vbuf[1]; vbuf[1] = vbuf[2]; vbuf[2] = sv;
                        vcnt++;
                    }
                } else if (prim == 3) { /* QUAD_STRIP */
                    if (vcnt < 4) {
                        vbuf[vcnt++] = sv;
                        if (vcnt == 4) {
                            raster_tri(fb, bm, pass, vbuf[0], vbuf[1], vbuf[3]);
                            raster_tri(fb, bm, pass, vbuf[0], vbuf[3], vbuf[2]);
                        }
                    } else {
                        vbuf[0] = vbuf[2]; vbuf[1] = vbuf[3]; vbuf[2] = sv;
                        vcnt = 3;
                    }
                }
            }
        }
    }
}

static void render_bmd0(Framebuf *fb, const TexBank *tb_ext, int pass, const char *path,
                        float worldX, float worldY, float worldZ, float rotY_deg) {
    size_t sz = 0;
    uint8_t *buf = read_entire_file(path, &sz);
    if (!buf) return;
    if (sz < 24 || memcmp(buf, "BMD0", 4) != 0) { free(buf); return; }

    /* Check if this BMD0 has an embedded TEX0 block */
    TexBank local_tb;
    memset(&local_tb, 0, sizeof(local_tb));
    uint16_t nb = rd16(buf + 14);
    size_t mdl0 = 0;
    for (int b = 0; b < nb && 16 + b * 4 + 4 <= (int)sz; b++) {
        uint32_t bo = rd32(buf + 16 + b * 4);
        if (bo + 4 > sz) continue;
        if (memcmp(buf + bo, "MDL0", 4) == 0 && mdl0 == 0) mdl0 = bo;
        if (memcmp(buf + bo, "TEX0", 4) == 0) texbank_add_tex0(&local_tb, buf, sz, bo);
    }
    if (!mdl0) { free(buf); return; }

    NitroDictEntry models[16];
    int nm = parse_nitro_dict(buf, sz, mdl0 + 8, models, 16);
    if (nm <= 0) { free(buf); return; }

    size_t m_off = mdl0 + rd32(models[0].data);
    if (m_off + 64 > sz) { free(buf); return; }
    uint32_t sbc_rel = rd32(buf + m_off + 4);
    uint32_t mat_rel = rd32(buf + m_off + 8);
    uint32_t shp_rel = rd32(buf + m_off + 12);
    uint32_t evp_rel = rd32(buf + m_off + 16);
    float posScale = (float)rds32(buf + m_off + 28) / 4096.0f;

    /* Parse nodes dict (right after 64-byte model header) */
    NitroDictEntry node_ents[128];
    int num_nodes = parse_nitro_dict(buf, sz, m_off + 64, node_ents, 128);
    Mat4 node_local[128];
    for (int i = 0; i < num_nodes; i++) {
        size_t no = m_off + 64 + rd32(node_ents[i].data);
        node_local[i] = (no + 4 <= sz) ? parse_node_mtx(buf + no) : mat4_ident();
    }

    /* Parse materials */
    size_t mat_off = m_off + mat_rel;
    if (mat_off + 8 > sz) { free(buf); return; }
    uint16_t tex_pair_rel = rd16(buf + mat_off);
    uint16_t pal_pair_rel = rd16(buf + mat_off + 2);
    NitroDictEntry mat_ents[128];
    int num_mats = parse_nitro_dict(buf, sz, mat_off + 4, mat_ents, 128);

    char mat_tex_name[128][17];
    char mat_pal_name[128][17];
    memset(mat_tex_name, 0, sizeof(mat_tex_name));
    memset(mat_pal_name, 0, sizeof(mat_pal_name));

    NitroDictEntry tp_ents[128];
    int n_tp = parse_nitro_dict(buf, sz, mat_off + tex_pair_rel, tp_ents, 128);
    for (int i = 0; i < n_tp; i++) {
        uint16_t list_off = rd16(tp_ents[i].data);
        uint8_t cnt = tp_ents[i].data[2];
        for (int k = 0; k < cnt && mat_off + list_off + k < sz; k++) {
            int mi = buf[mat_off + list_off + k];
            if (mi < 128) memcpy(mat_tex_name[mi], tp_ents[i].name, 17);
        }
    }
    int n_pp = parse_nitro_dict(buf, sz, mat_off + pal_pair_rel, tp_ents, 128);
    for (int i = 0; i < n_pp; i++) {
        uint16_t list_off = rd16(tp_ents[i].data);
        uint8_t cnt = tp_ents[i].data[2];
        for (int k = 0; k < cnt && mat_off + list_off + k < sz; k++) {
            int mi = buf[mat_off + list_off + k];
            if (mi < 128) memcpy(mat_pal_name[mi], tp_ents[i].name, 17);
        }
    }

    BoundMat bmats[128];
    memset(bmats, 0, sizeof(bmats));
    for (int i = 0; i < num_mats; i++) {
        BoundMat *bm = &bmats[i];
        bm->scaleS = 1.0f; bm->scaleT = 1.0f;
        bm->diffR = bm->diffG = bm->diffB = bm->alpha = 1.0f;
        size_t mo = mat_off + rd32(mat_ents[i].data);
        if (mo + 44 > sz) continue;
        uint16_t matSz    = rd16(buf + mo + 2);
        uint32_t diffAmb  = rd32(buf + mo + 4);
        uint32_t polyAttr = rd32(buf + mo + 12);
        uint32_t texParam = rd32(buf + mo + 20);
        uint16_t flag     = rd16(buf + mo + 30);
        int alpha5 = (int)((polyAttr >> 16) & 31);
        bm->alpha = (alpha5 == 0) ? 1.0f : ((float)alpha5 / 31.0f);
        bm->polyID = (int)((polyAttr >> 24) & 63);
        bm->xluDepthUpdate = (int)((polyAttr >> 11) & 1);
        bm->depthEqual = (int)((polyAttr >> 14) & 1);
        bm->cullFront = ((polyAttr & (1u << 6)) == 0);
        bm->cullBack  = ((polyAttr & (1u << 7)) == 0);
        bm->repS  = (int)((texParam >> 16) & 1);
        bm->repT  = (int)((texParam >> 17) & 1);
        bm->flipS = (int)((texParam >> 18) & 1);
        bm->flipT = (int)((texParam >> 19) & 1);
        /* Note: In B2W2 daytime lighting, textured map materials receive full ambient+sunlight (1,1,1);
           applying raw diffAmb diffuse to textured materials crushes dark-diffuse daytime-lit chunks
           (e.g., Moor of Icirrus upper bog, Nacrene Museum plaza) to black! Only untextured materials
           use diffAmb RGB555 below. */
        /* Optional texture SRT right after 44-byte NNSG3dResMatData (bounded by matSz) */
        size_t matEnd = mo + matSz;
        if (matEnd > sz) matEnd = sz;
        size_t extra = mo + 44;
        if (!(flag & 2) && extra + 8 <= matEnd) { /* texScale */
            bm->scaleS = (float)rds32(buf + extra) / 4096.0f;
            bm->scaleT = (float)rds32(buf + extra + 4) / 4096.0f;
            extra += 8;
        }
        if (!(flag & 4) && extra + 4 <= matEnd) extra += 4; /* texRot */
        if (!(flag & 8) && extra + 8 <= matEnd) { /* texTrans */
            bm->transS = (float)rds32(buf + extra) / 4096.0f;
            bm->transT = (float)rds32(buf + extra + 4) / 4096.0f;
        }
        if (mat_tex_name[i][0]) {
            const TexEntry *te = texbank_find_tex(&local_tb, mat_tex_name[i]);
            const PalEntry *pe = mat_pal_name[i][0] ? texbank_find_pal(&local_tb, mat_pal_name[i]) : NULL;
            if (!te) te = texbank_find_tex(tb_ext, mat_tex_name[i]);
            if (!pe && mat_pal_name[i][0]) pe = texbank_find_pal(tb_ext, mat_pal_name[i]);
            if (te) {
                bm->rgba = decode_texture_rgba(te, pe);
                bm->w = te->w; bm->h = te->h;
                bm->hasTex = 1;
                if (bm->rgba) {
                    int maxA = 0, hasMidA = 0;
                    size_t npx = (size_t)bm->w * (size_t)bm->h;
                    for (size_t k = 0; k < npx; k++) {
                        int ta = bm->rgba[k * 4 + 3];
                        if (ta > maxA) maxA = ta;
                        if (ta >= 24 && ta < 245) hasMidA = 1;
                    }
                    bm->hasOpaquePx = (bm->alpha >= 0.96f && maxA >= 245);
                    bm->hasXluPx = (bm->alpha >= 0.08f && bm->alpha < 0.96f && maxA >= 24)
                                || (bm->alpha >= 0.96f && hasMidA);
                }
            } else {
                /* Missing texture (e.g., B2W2 dummy void filler chunks michi01b/michi02b):
                   skip drawing so untextured filler chunks never render as giant white squares! */
                bm->alpha = 0.0f;
            }
        } else {
            /* Truly untextured material: always decode RGB555 diffuse color (bits 0..14),
               so black dungeon-void quads (diffAmb=0x0000) render true black instead of white! */
            bm->diffR = (float)(diffAmb & 31) / 31.0f;
            bm->diffG = (float)((diffAmb >> 5) & 31) / 31.0f;
            bm->diffB = (float)((diffAmb >> 10) & 31) / 31.0f;
            bm->hasOpaquePx = (bm->alpha >= 0.96f);
            bm->hasXluPx = (bm->alpha >= 0.08f && bm->alpha < 0.96f);
        }
    }

    /* Parse shapes */
    size_t shp_off = m_off + shp_rel;
    NitroDictEntry shp_ents[128];
    int num_shps = parse_nitro_dict(buf, sz, shp_off, shp_ents, 128);

    /* Execute SBC bytecode */
    Mat4 rootMtx = mat4_mul(mat4_trans(worldX, worldY, worldZ), mat4_roty(rotY_deg));
    Mat4 mtxStack[32];
    for (int i = 0; i < 32; i++) mtxStack[i] = rootMtx;
    Mat4 curMtx = rootMtx;
    int curMat = -1;
    int nodeVis[128];
    for (int i = 0; i < 128; i++) nodeVis[i] = 1;
    int curNode = 0;
    float activeScale = posScale;

    size_t sp = m_off + sbc_rel;
    size_t sbc_end = m_off + mat_rel;
    if (sbc_end > sz) sbc_end = sz;

    while (sp < sbc_end) {
        uint8_t cmd = buf[sp++];
        uint8_t op = cmd & 0x1F;
        uint8_t opt = cmd >> 5;
        if (op == 0x00) continue; /* NOP */
        if (op == 0x01) break;    /* RET */
        switch (op) {
        case 0x02: { /* NODE */
            if (sp + 2 > sbc_end) { sp = sbc_end; break; }
            int nid = buf[sp++]; int vis = buf[sp++];
            curNode = nid;
            if (nid < 128) nodeVis[nid] = vis;
            break;
        }
        case 0x03: { /* MTX */
            if (sp + 1 > sbc_end) { sp = sbc_end; break; }
            curMtx = mtxStack[buf[sp++] & 31];
            break;
        }
        case 0x04: { /* MAT */
            if (sp + 1 > sbc_end) { sp = sbc_end; break; }
            curMat = buf[sp++];
            break;
        }
        case 0x05: { /* SHP */
            if (sp + 1 > sbc_end) { sp = sbc_end; break; }
            int sid = buf[sp++];
            if (curNode < 128 && nodeVis[curNode] && sid < num_shps && curMat >= 0 && curMat < num_mats) {
                const BoundMat *bm = &bmats[curMat];
                if ((pass == 0 && !bm->hasOpaquePx) || (pass == 1 && !bm->hasXluPx)) break;
                size_t so = shp_off + rd32(shp_ents[sid].data);
                if (so + 16 <= sz) {
                    uint32_t dl_rel = rd32(buf + so + 8);
                    uint32_t dl_sz  = rd32(buf + so + 12);
                    if (so + dl_rel + dl_sz <= sz) {
                        render_shape_dl(fb, bm, pass, &curMtx, mtxStack, activeScale,
                                        buf + so + dl_rel, dl_sz);
                    }
                }
            }
            break;
        }
        case 0x06: { /* NODEDESC */
            if (sp + 3 > sbc_end) { sp = sbc_end; break; }
            int nid = buf[sp++]; (void)buf[sp++]; (void)buf[sp++]; /* parent, dummy */
            int storeIdx = -1, restoreIdx = -1;
            if (opt & 1) { if (sp < sbc_end) storeIdx = buf[sp++]; }
            if (opt & 2) { if (sp < sbc_end) restoreIdx = buf[sp++]; }
            if (restoreIdx >= 0) curMtx = mtxStack[restoreIdx & 31];
            if (nid < num_nodes) curMtx = mat4_mul(curMtx, node_local[nid]);
            if (storeIdx >= 0) mtxStack[storeIdx & 31] = curMtx;
            break;
        }
        case 0x07: case 0x08: { /* BB / BBY: billboard orientation only (node_local already applied by NODEDESC!) */
            if (sp + 1 > sbc_end) { sp = sbc_end; break; }
            (void)buf[sp++]; /* nid */
            int storeIdx = -1, restoreIdx = -1;
            if (opt & 1) { if (sp < sbc_end) storeIdx = buf[sp++]; }
            if (opt & 2) { if (sp < sbc_end) restoreIdx = buf[sp++]; }
            if (restoreIdx >= 0) curMtx = mtxStack[restoreIdx & 31];
            if (storeIdx >= 0) mtxStack[storeIdx & 31] = curMtx;
            break;
        }
        case 0x09: { /* NODEMIX: weighted envelope skinning using EVPMTX inverse-bind matrices */
            if (sp + 2 > sbc_end) { sp = sbc_end; break; }
            int dstIdx = buf[sp++] & 31;
            int cnt = buf[sp++];
            if (sp + (size_t)cnt * 3 > sbc_end) { sp = sbc_end; break; }
            Mat4 acc;
            memset(&acc, 0, sizeof(acc));
            acc.m[15] = 1.0f;
            size_t evp_off = m_off + evp_rel;
            for (int k = 0; k < cnt; k++) {
                int srcIdx = buf[sp++] & 31;
                int invIdx = buf[sp++];
                float w = (float)buf[sp++] / 256.0f;
                Mat4 invM = mat4_ident();
                size_t eo = evp_off + (size_t)invIdx * 84;
                if (evp_rel > 0 && eo + 48 <= sz) {
                    for (int c = 0; c < 4; c++)
                        for (int r = 0; r < 3; r++)
                            invM.m[c * 4 + r] = (float)rds32(buf + eo + (size_t)(c * 3 + r) * 4) / 4096.0f;
                }
                Mat4 term = mat4_mul(mtxStack[srcIdx], invM);
                for (int r = 0; r < 3; r++)
                    for (int c = 0; c < 4; c++)
                        acc.m[c * 4 + r] += w * term.m[c * 4 + r];
            }
            mtxStack[dstIdx] = acc;
            break;
        }
        case 0x0B: { /* POSSCALE */
            activeScale = (opt == 0) ? posScale : 1.0f;
            break;
        }
        case 0x0C: sp += 2; break; /* ENVMAP */
        case 0x0D: sp += 2; break; /* PRJMAP */
        default: break;
        }
    }

    for (int i = 0; i < num_mats; i++) free(bmats[i].rgba);
    free(buf);
}

int main(int argc, char **argv) {
    if (argc < 8) {
        fprintf(stderr, "Usage: %s <out.png> <w> <h> <minX> <minZ> <scale> <tilt> [-bg r g b] [-height min max] [-t btx] [-b btx] [-m bmd tx ty tz rotY]\n", argv[0]);
        return 1;
    }
    const char *out_path = argv[1];
    Framebuf fb;
    fb.w = atoi(argv[2]);
    fb.h = atoi(argv[3]);
    fb.minX = (float)atof(argv[4]);
    fb.minZ = (float)atof(argv[5]);
    fb.scale = (float)atof(argv[6]);
    fb.tilt = (float)atof(argv[7]);

    uint8_t bg_r = 14, bg_g = 22, bg_b = 20;
    int i = 8;
    if (i + 3 < argc && strcmp(argv[i], "-bg") == 0) {
        bg_r = (uint8_t)atoi(argv[i + 1]);
        bg_g = (uint8_t)atoi(argv[i + 2]);
        bg_b = (uint8_t)atoi(argv[i + 3]);
        i += 4;
    }

    fb.min_y = -INFINITY;
    fb.max_y = INFINITY;
    if (i + 2 < argc && strcmp(argv[i], "-height") == 0) {
        fb.min_y = (float)atof(argv[i + 1]);
        fb.max_y = (float)atof(argv[i + 2]);
        i += 3;
    }
    fb.rgba = (uint8_t *)calloc((size_t)fb.w * (size_t)fb.h, 4);
    fb.zbuf = (float *)malloc((size_t)fb.w * (size_t)fb.h * sizeof(float));
    fb.xlu_polyid = (uint8_t *)malloc((size_t)fb.w * (size_t)fb.h);
    if (!fb.rgba || !fb.zbuf || !fb.xlu_polyid) return 2;
    for (int p = 0; p < fb.w * fb.h; p++) {
        fb.zbuf[p] = -1e30f;
        fb.xlu_polyid[p] = 0xFF;
        fb.rgba[p*4 + 0] = bg_r;
        fb.rgba[p*4 + 1] = bg_g;
        fb.rgba[p*4 + 2] = bg_b;
        fb.rgba[p*4 + 3] = 255;
    }

    typedef struct {
        const char *bmd;
        const TexBank *tb;
        float tx, ty, tz, ry;
    } DrawCmd;
    size_t draw_cap = 256, draw_cnt = 0;
    DrawCmd *draws = (DrawCmd *)malloc(draw_cap * sizeof(DrawCmd));
    if (!draws) return 2;

    TexBank map_tb;
    memset(&map_tb, 0, sizeof(map_tb));
    TexBank *bld_tbs = (TexBank *)calloc(MAX_TEX_FILES, sizeof(TexBank));
    if (!bld_tbs) return 2;
    int num_bld_tbs = 0;
    const TexBank *cur_tb = &map_tb;

    while (i < argc) {
        if (strcmp(argv[i], "-t") == 0 && i + 1 < argc) {
            texbank_load_btx(&map_tb, argv[i + 1]);
            cur_tb = &map_tb;
            i += 2;
        } else if (strcmp(argv[i], "-b") == 0 && i + 1 < argc) {
            if (num_bld_tbs < MAX_TEX_FILES) {
                texbank_load_btx(&bld_tbs[num_bld_tbs], argv[i + 1]);
                cur_tb = &bld_tbs[num_bld_tbs];
                num_bld_tbs++;
            } else {
                texbank_load_btx(&bld_tbs[MAX_TEX_FILES - 1], argv[i + 1]);
                cur_tb = &bld_tbs[MAX_TEX_FILES - 1];
            }
            i += 2;
        } else if (strcmp(argv[i], "-usemap") == 0) {
            cur_tb = &map_tb;
            i += 1;
        } else if (strcmp(argv[i], "-usebld") == 0) {
            cur_tb = (num_bld_tbs > 0) ? &bld_tbs[num_bld_tbs - 1] : &map_tb;
            i += 1;
        } else if (strcmp(argv[i], "-m") == 0 && i + 5 < argc) {
            if (draw_cnt == draw_cap) {
                draw_cap *= 2;
                DrawCmd *nd = (DrawCmd *)realloc(draws, draw_cap * sizeof(DrawCmd));
                if (!nd) return 2;
                draws = nd;
            }
            draws[draw_cnt].bmd = argv[i + 1];
            draws[draw_cnt].tb  = cur_tb;
            draws[draw_cnt].tx  = (float)atof(argv[i + 2]);
            draws[draw_cnt].ty  = (float)atof(argv[i + 3]);
            draws[draw_cnt].tz  = (float)atof(argv[i + 4]);
            draws[draw_cnt].ry  = (float)atof(argv[i + 5]);
            draw_cnt++;
            i += 6;
        } else {
            i++;
        }
    }

    /* Nintendo DS GX two-pass order: render ALL opaque geometry first, then ALL translucent geometry
       so translucent floors/water/shadows never get overwritten by deeper opaque terrain drawn later. */
    for (int pass = 0; pass < 2; pass++) {
        for (size_t d = 0; d < draw_cnt; d++) {
            render_bmd0(&fb, draws[d].tb, pass, draws[d].bmd,
                        draws[d].tx, draws[d].ty, draws[d].tz, draws[d].ry);
        }
    }

    int ok = save_png_rgba(out_path, fb.w, fb.h, fb.rgba);
    free(draws);
    texbank_clear(&map_tb);
    for (int b = 0; b < num_bld_tbs; b++) texbank_clear(&bld_tbs[b]);
    free(bld_tbs);
    free(fb.rgba);
    free(fb.zbuf);
    free(fb.xlu_polyid);
    return ok ? 0 : 3;
}
