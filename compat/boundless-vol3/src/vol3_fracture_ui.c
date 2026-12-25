#include "vol3_fracture_ui.h"

#if !defined(BB2_HOST_TEST)

#include <stdlib.h>
#include <string.h>

#include "constants/arc.h"
#include "constants/sound.h"
#include "field/field_task.h"
#include "field/map/map.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/archive/archive_arc_util.h"
#include "gfl/heap/heap.h"
#include "system/game/game_event.h"
#include "system/game/game_system.h"
#include "system/sound/sound_system.h"
#include "vol3_bw1_offsets.h"
#include "vol3_dragon_branch.h"
#include "vol3_save_timeskip.h"

#if defined(SDK_PORT_3DS)
#include <nitro_port_fmv.h>
extern void NitroPort_Log(const char *fmt, ...);
#else
static int NitroPort_CutsceneOverlayBegin(void) { return 0; }
static void NitroPort_CutsceneOverlayPresent(const uint32_t *rgba) { (void)rgba; }
static void NitroPort_CutsceneOverlayEnd(void) {}
static void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
#endif

#define FUI_W 400
#define FUI_H 240
#define FUI_FRAME_BYTES   ((size_t)(FUI_W * FUI_H) * sizeof(uint32_t))
#define FUI_SHUTTER_BYTES ((size_t)(256u * 192u) * sizeof(uint32_t))
#define FUI_HILBERT_BYTES ((size_t)(80u * 80u))

/* Transiently heap-allocated during active cutscenes to avoid pinning ~971 KiB in .bss. */
static uint32_t *sFrameBuf;
static uint32_t *sBgBuf;
static uint32_t *sShutterBuf;
static uint8_t  *sHilbertIdx;
static uint32_t  sHilbertPal[16];
static bool      sHilbertLoaded;
static bool      sShutterLoaded;

static void fui_free_buffers(void)
{
    free(sFrameBuf);   sFrameBuf = NULL;
    free(sBgBuf);      sBgBuf = NULL;
    free(sShutterBuf); sShutterBuf = NULL;
    free(sHilbertIdx); sHilbertIdx = NULL;
    sHilbertLoaded = false;
    sShutterLoaded = false;
}

static bool fui_alloc_buffers(bool needBg, bool needShutter, bool needHilbert)
{
    fui_free_buffers();
    sFrameBuf = (uint32_t *)malloc(FUI_FRAME_BYTES);
    if (sFrameBuf == NULL) {
        return false;
    }
    if (needBg) {
        sBgBuf = (uint32_t *)malloc(FUI_FRAME_BYTES);
        if (sBgBuf == NULL) {
            fui_free_buffers();
            return false;
        }
    }
    if (needShutter) {
        sShutterBuf = (uint32_t *)malloc(FUI_SHUTTER_BYTES);
        if (sShutterBuf == NULL) {
            fui_free_buffers();
            return false;
        }
    }
    if (needHilbert) {
        sHilbertIdx = (uint8_t *)malloc(FUI_HILBERT_BYTES);
        if (sHilbertIdx == NULL) {
            fui_free_buffers();
            return false;
        }
    }
    return true;
}

static inline uint32_t fui_rgba(uint32_t r, uint32_t g, uint32_t b, uint32_t a)
{
    return ((r & 0xFFu) << 24) | ((g & 0xFFu) << 16) | ((b & 0xFFu) << 8) | (a & 0xFFu);
}

static inline uint32_t fui_rgb555(uint16_t c)
{
    uint32_t r = ((uint32_t)(c & 31u) * 255u) / 31u;
    uint32_t g = ((uint32_t)((c >> 5) & 31u) * 255u) / 31u;
    uint32_t b = ((uint32_t)((c >> 10) & 31u) * 255u) / 31u;
    return fui_rgba(r, g, b, 255u);
}

static inline uint32_t fui_blend_over(uint32_t dst, uint32_t src)
{
    uint32_t sa = src & 0xFFu;
    if (sa == 0u) {
        return dst;
    }
    if (sa == 255u) {
        return src;
    }
    uint32_t da = dst & 0xFFu;
    uint32_t inv = 255u - sa;
    uint32_t r = (((src >> 24) & 0xFFu) * sa + ((dst >> 24) & 0xFFu) * inv) / 255u;
    uint32_t g = (((src >> 16) & 0xFFu) * sa + ((dst >> 16) & 0xFFu) * inv) / 255u;
    uint32_t b = (((src >> 8) & 0xFFu) * sa + ((dst >> 8) & 0xFFu) * inv) / 255u;
    uint32_t oa = sa + (da * inv) / 255u;
    if (oa > 255u) oa = 255u;
    return fui_rgba(r, g, b, oa);
}

static inline uint32_t fui_add_color(uint32_t dst, uint32_t rAdd, uint32_t gAdd, uint32_t bAdd, uint32_t aAdd)
{
    uint32_t r = ((dst >> 24) & 0xFFu) + rAdd;
    uint32_t g = ((dst >> 16) & 0xFFu) + gAdd;
    uint32_t b = ((dst >> 8) & 0xFFu) + bAdd;
    uint32_t a = (dst & 0xFFu) + aAdd;
    if (r > 255u) r = 255u;
    if (g > 255u) g = 255u;
    if (b > 255u) b = 255u;
    if (a > 255u) a = 255u;
    return fui_rgba(r, g, b, a);
}

static inline void fui_put_px(int x, int y, uint32_t col)
{
    if (x < 0 || x >= FUI_W || y < 0 || y >= FUI_H) {
        return;
    }
    uint32_t *p = &sFrameBuf[y * FUI_W + x];
    *p = fui_blend_over(*p, col);
}

static void fui_fill_rect(int x, int y, int w, int h, uint32_t col)
{
    int x0 = (x < 0) ? 0 : x;
    int y0 = (y < 0) ? 0 : y;
    int x1 = (x + w > FUI_W) ? FUI_W : (x + w);
    int y1 = (y + h > FUI_H) ? FUI_H : (y + h);
    uint32_t a = col & 0xFFu;
    for (int py = y0; py < y1; ++py) {
        uint32_t *row = &sFrameBuf[py * FUI_W];
        if (a == 255u) {
            for (int px = x0; px < x1; ++px) row[px] = col;
        } else if (a > 0u) {
            for (int px = x0; px < x1; ++px) row[px] = fui_blend_over(row[px], col);
        }
    }
}

static void fui_draw_rect_border(int x, int y, int w, int h, int t, uint32_t col)
{
    fui_fill_rect(x, y, w, t, col);
    fui_fill_rect(x, y + h - t, w, t, col);
    fui_fill_rect(x, y, t, h, col);
    fui_fill_rect(x + w - t, y, t, h, col);
}

static void fui_draw_line(int x0, int y0, int x1, int y1, int thickness, uint32_t col)
{
    int dx = (x1 >= x0) ? (x1 - x0) : (x0 - x1);
    int dy = (y1 >= y0) ? (y1 - y0) : (y0 - y1);
    int sx = (x0 < x1) ? 1 : -1;
    int sy = (y0 < y1) ? 1 : -1;
    int err = dx - dy;
    int half = thickness / 2;

    for (;;) {
        if (thickness <= 1) {
            fui_put_px(x0, y0, col);
        } else {
            fui_fill_rect(x0 - half, y0 - half, thickness, thickness, col);
        }
        if (x0 == x1 && y0 == y1) {
            break;
        }
        int e2 = err * 2;
        if (e2 > -dy) { err -= dy; x0 += sx; }
        if (e2 < dx)  { err += dx; y0 += sy; }
    }
}

static inline uint32_t fui_hash(uint32_t x)
{
    x ^= x >> 16;
    x *= 0x7FEB352Du;
    x ^= x >> 15;
    x *= 0x846CA68Bu;
    x ^= x >> 16;
    return x;
}

/* Crisp 5x7 uppercase bitmap font (ASCII 32..95). Each glyph is 7 rows of 5-bit masks (bit 4 = leftmost). */
static const uint8_t sFont5x7[64][7] = {
    [' ' - 32] = { 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00 },
    ['!' - 32] = { 0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04 },
    ['\'' - 32]= { 0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00 },
    ['(' - 32] = { 0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02 },
    [')' - 32] = { 0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08 },
    ['-' - 32] = { 0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00 },
    ['.' - 32] = { 0x00, 0x00, 0x00, 0x00, 0x00, 0x06, 0x06 },
    ['/' - 32] = { 0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10 },
    ['0' - 32] = { 0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E },
    ['1' - 32] = { 0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E },
    ['2' - 32] = { 0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F },
    ['3' - 32] = { 0x1F, 0x02, 0x04, 0x06, 0x01, 0x11, 0x0E },
    ['4' - 32] = { 0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02 },
    ['5' - 32] = { 0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E },
    ['6' - 32] = { 0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E },
    ['7' - 32] = { 0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08 },
    ['8' - 32] = { 0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E },
    ['9' - 32] = { 0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C },
    [':' - 32] = { 0x00, 0x06, 0x06, 0x00, 0x06, 0x06, 0x00 },
    ['?' - 32] = { 0x0E, 0x11, 0x01, 0x02, 0x04, 0x00, 0x04 },
    ['A' - 32] = { 0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11 },
    ['B' - 32] = { 0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E },
    ['C' - 32] = { 0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E },
    ['D' - 32] = { 0x1C, 0x12, 0x11, 0x11, 0x11, 0x12, 0x1C },
    ['E' - 32] = { 0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F },
    ['F' - 32] = { 0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10 },
    ['G' - 32] = { 0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F },
    ['H' - 32] = { 0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11 },
    ['I' - 32] = { 0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E },
    ['J' - 32] = { 0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C },
    ['K' - 32] = { 0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11 },
    ['L' - 32] = { 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F },
    ['M' - 32] = { 0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11 },
    ['N' - 32] = { 0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11 },
    ['O' - 32] = { 0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E },
    ['P' - 32] = { 0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10 },
    ['Q' - 32] = { 0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D },
    ['R' - 32] = { 0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11 },
    ['S' - 32] = { 0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E },
    ['T' - 32] = { 0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04 },
    ['U' - 32] = { 0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E },
    ['V' - 32] = { 0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04 },
    ['W' - 32] = { 0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11 },
    ['X' - 32] = { 0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11 },
    ['Y' - 32] = { 0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04 },
    ['Z' - 32] = { 0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F },
};

static void fui_draw_text(int x, int y, const char *str, uint32_t col, uint32_t shadow)
{
    int cx = x;
    if (!str) return;
    for (const char *p = str; *p != '\0'; ++p) {
        unsigned char ch = (unsigned char)*p;
        if (ch >= 'a' && ch <= 'z') {
            ch = (unsigned char)(ch - 'a' + 'A');
        }
        if (ch >= 32u && ch < 96u) {
            const uint8_t *glyph = sFont5x7[ch - 32u];
            for (int r = 0; r < 7; ++r) {
                uint8_t bits = glyph[r];
                for (int c = 0; c < 5; ++c) {
                    if (bits & (1u << (4 - c))) {
                        if ((shadow & 0xFFu) != 0u) {
                            fui_put_px(cx + c + 1, y + r + 1, shadow);
                        }
                        fui_put_px(cx + c, y + r, col);
                    }
                }
            }
        }
        cx += 6;
    }
}

/* Read Hilbert's real saved Act I player name as uppercase ASCII, defaulting to "HILBERT". */
static void fui_get_hilbert_name(char out[16])
{
    const Vol3SaveState *st = vol3_save_get_state();
    int len = 0;
    if (st != NULL) {
        for (int i = 0; i < 12; ++i) {
            uint16_t ch = st->bw1_player_name[i];
            if (ch == 0u || ch == 0xFFFFu) {
                break;
            }
            if (ch >= 32u && ch <= 126u) {
                if (ch >= 'a' && ch <= 'z') ch = (uint16_t)(ch - 'a' + 'A');
                out[len++] = (char)ch;
            }
        }
    }
    if (len == 0) {
        memcpy(out, "HILBERT", 8);
    } else {
        out[len] = '\0';
    }
}

/* Decode standard 4bpp NCLR/NCGR/NSCR from ARCID_POKEDEX_GRA into a 256x192 buffer. */
static bool fui_decode_bg_256x192(u32 arcId, u32 nclrId, u32 ncgrId, u32 nscrId,
                                  uint32_t *out256x192, bool transparentZero)
{
    u32 palSize = 0u, chrSize = 0u, scrSize = 0u;
    uint8_t *nclr = (uint8_t *)GFL_ArcSystemReadHeapNewLZGetLen(arcId, nclrId, FALSE, HEAPID_TAIL(HEAPID_USER), &palSize);
    uint8_t *ncgr = (uint8_t *)GFL_ArcSystemReadHeapNewLZGetLen(arcId, ncgrId, FALSE, HEAPID_TAIL(HEAPID_USER), &chrSize);
    uint8_t *nscr = (uint8_t *)GFL_ArcSystemReadHeapNewLZGetLen(arcId, nscrId, FALSE, HEAPID_TAIL(HEAPID_USER), &scrSize);
    bool ok = false;

    if (nclr && ncgr && nscr && palSize >= 0x48u && chrSize >= 0x50u && scrSize >= 0x24u + 32u * 24u * 2u) {
        const uint16_t *pal16 = (const uint16_t *)(nclr + 0x28);
        u32 palCount = (palSize - 0x28u) / 2u;
        const uint8_t *tiles = ncgr + 0x30;
        u32 tileCount = (chrSize - 0x30u) / 32u;
        const uint16_t *map = (const uint16_t *)(nscr + 0x24);

        memset(out256x192, 0, 256u * 192u * sizeof(uint32_t));
        for (int ty = 0; ty < 24; ++ty) {
            for (int tx = 0; tx < 32; ++tx) {
                uint16_t entry = map[ty * 32 + tx];
                u32 tid = entry & 0x3FFu;
                int hflip = (entry >> 10) & 1;
                int vflip = (entry >> 11) & 1;
                u32 pbank = (entry >> 12) & 0xFu;
                if (tid >= tileCount) continue;
                const uint8_t *t = tiles + tid * 32u;
                for (int py = 0; py < 8; ++py) {
                    int sy = vflip ? (7 - py) : py;
                    uint32_t *dstRow = &out256x192[(ty * 8 + py) * 256 + tx * 8];
                    for (int px = 0; px < 8; ++px) {
                        int sx = hflip ? (7 - px) : px;
                        uint8_t b = t[sy * 4 + (sx >> 1)];
                        uint8_t ci = (sx & 1) ? (b >> 4) : (b & 0xFu);
                        if (ci == 0u && transparentZero) {
                            continue;
                        }
                        u32 pi = pbank * 16u + ci;
                        if (pi < palCount) {
                            dstRow[px] = fui_rgb555(pal16[pi]);
                        }
                    }
                }
            }
        }
        ok = true;
    }
    if (nscr) GFL_HeapFree(nscr);
    if (ncgr) GFL_HeapFree(ncgr);
    if (nclr) GFL_HeapFree(nclr);
    return ok;
}

/* Load BW2 Unova Pokedex dark red-grid backdrop (a/1/5/7 [49, 58, 64]) seamlessly tiled to 400x240. */
static void fui_load_pokedex_grid_bg(void)
{
    uint32_t *tmp = (uint32_t *)GFL_HeapAllocate(HEAPID_TAIL(HEAPID_USER), 256u * 192u * 4u, FALSE, "fui_bg", 0);
    if (tmp && fui_decode_bg_256x192(ARCID_POKEDEX_GRA, 49u, 58u, 64u, tmp, false)) {
        /* Center 256x192 horizontally (x=72..327) and vertically (y=24..215), and mirror/tile edges seamlessly. */
        for (int y = 0; y < FUI_H; ++y) {
            int sy = (y - 24);
            while (sy < 0) sy += 16;
            if (sy >= 192) sy = 176 + (sy & 15);
            for (int x = 0; x < FUI_W; ++x) {
                int sx = (x - 72);
                while (sx < 0) sx += 16;
                if (sx >= 256) sx = 240 + (sx & 15);
                sBgBuf[y * FUI_W + x] = tmp[sy * 256 + sx];
            }
        }
    } else {
        /* Fallback dark Pokedex grid if archive unavailable. */
        for (int y = 0; y < FUI_H; ++y) {
            for (int x = 0; x < FUI_W; ++x) {
                bool grid = ((x & 15) == 0 || (y & 15) == 0);
                sBgBuf[y * FUI_W + x] = grid ? fui_rgba(32, 42, 58, 255) : fui_rgba(14, 20, 30, 255);
            }
        }
    }
    if (tmp) GFL_HeapFree(tmp);
}

/* Load BW2 Red Pokedex hardware shutter (a/1/5/7 [4, 12, 40]) into sShutterBuf (transparent color 0). */
static void fui_load_pokedex_shutter(void)
{
    sShutterLoaded = fui_decode_bg_256x192(ARCID_POKEDEX_GRA, 4u, 12u, 40u, sShutterBuf, true);
}

/* Load real BW1 Hilbert 80x80 front battle sprite from a/0/7/1[(VOL3_BW1_HILBERT_FRONT_SPRITE_SLOT)*8 + {1, 7}]. */
static void fui_load_hilbert_sprite(void)
{
    sHilbertLoaded = false;
    u32 baseFile = VOL3_BW1_HILBERT_FRONT_SPRITE_SLOT * 8u;
    ArcTool *arc = GFL_ArcSystemCreateFileHandle(ARCID_TRSPRITE_FRONT, HEAPID_TAIL(HEAPID_USER));
    if (!arc) {
        return;
    }
    u32 maxFiles = GFL_ArcToolGetDataMax(arc);
    GFL_ArcToolFree(arc);
    if (maxFiles <= baseFile + 7u) {
        return;
    }
    u32 palSize = 0u, chrSize = 0u;
    uint8_t *nclr = (uint8_t *)GFL_ArcSystemReadHeapNewLZGetLen(
        ARCID_TRSPRITE_FRONT, baseFile + 7u, FALSE, HEAPID_TAIL(HEAPID_USER), &palSize);
    uint8_t *ncgr = (uint8_t *)GFL_ArcSystemReadHeapNewLZGetLen(
        ARCID_TRSPRITE_FRONT, baseFile + 1u, TRUE, HEAPID_TAIL(HEAPID_USER), &chrSize);

    if (nclr && ncgr && palSize >= 0x48u && chrSize >= 0x30u + 80u * 128u) {
        const uint16_t *pal16 = (const uint16_t *)(nclr + 0x28);
        for (int i = 0; i < 16; ++i) {
            sHilbertPal[i] = fui_rgb555(pal16[i]);
        }
        const uint8_t *pix = ncgr + 0x30;
        for (int y = 0; y < 80; ++y) {
            for (int x = 0; x < 80; ++x) {
                uint8_t b = pix[y * 128 + (x >> 1)];
                sHilbertIdx[y * 80 + x] = (x & 1) ? (b >> 4) : (b & 0xFu);
            }
        }
        sHilbertLoaded = true;
    }
    if (ncgr) GFL_HeapFree(ncgr);
    if (nclr) GFL_HeapFree(nclr);
}

/* Draw the diagonal worn corner scratch + glinting 4-point star in the top-right Pokedex bezel. */
static void fui_draw_corner_scratch(int frame)
{
    /* Diagonal scratch across top-right corner of bezel (x=376..395, y=4..23). */
    fui_draw_line(379, 6, 394, 21, 1, fui_rgba(220, 245, 255, 210));
    fui_draw_line(380, 6, 395, 21, 1, fui_rgba(80, 120, 145, 180));
    /* Periodic crisp glint sparkle along the scratch. */
    int phase = frame % 70;
    if (phase < 24) {
        int gx = 386;
        int gy = 13;
        int len = (phase < 12) ? (phase / 2 + 2) : ((24 - phase) / 2 + 2);
        uint32_t bright = fui_rgba(255, 255, 255, 255);
        uint32_t glow = fui_rgba(150, 240, 255, 190);
        fui_draw_line(gx - len, gy, gx + len, gy, 1, glow);
        fui_draw_line(gx, gy - len, gx, gy + len, 1, glow);
        fui_put_px(gx, gy, bright);
        fui_put_px(gx - 1, gy, bright);
        fui_put_px(gx + 1, gy, bright);
        fui_put_px(gx, gy - 1, bright);
        fui_put_px(gx, gy + 1, bright);
    }
}

/* Draw a crisp 16x16 Gen 5 Poke Ball capsule icon, either normal or frosted+padlocked. */
static void fui_draw_ball_capsule(int cx, int cy, bool locked, bool flash)
{
    const int r = 7;
    for (int dy = -r; dy <= r; ++dy) {
        for (int dx = -r; dx <= r; ++dx) {
            int d2 = dx * dx + dy * dy;
            if (d2 > r * r + 3) continue;
            uint32_t col;
            if (d2 >= (r - 1) * (r - 1) + 4) {
                col = fui_rgba(12, 16, 24, 255); /* dark outline */
            } else if (dy == 0 || (dy == 1 && dx >= -2 && dx <= 2)) {
                col = fui_rgba(18, 22, 32, 255); /* center band */
            } else if (dy < 0) {
                col = locked ? fui_rgba(84, 108, 128, 255) : fui_rgba(218, 52, 58, 255);
                if (!locked && dx <= -2 && dy <= -3) col = fui_rgba(248, 130, 130, 255);
                if (locked && dx <= -2 && dy <= -3) col = fui_rgba(160, 210, 235, 255);
            } else {
                col = locked ? fui_rgba(128, 152, 174, 255) : fui_rgba(232, 236, 244, 255);
            }
            if (flash) {
                col = fui_add_color(col, 140, 190, 220, 0);
            }
            fui_put_px(cx + dx, cy + dy, col);
        }
    }
    /* Center button */
    fui_fill_rect(cx - 2, cy - 1, 5, 3, fui_rgba(18, 22, 32, 255));
    fui_fill_rect(cx - 1, cy, 3, 1, locked ? fui_rgba(140, 225, 255, 255) : fui_rgba(245, 248, 255, 255));

    if (locked) {
        /* Crisp crimson pixel-art padlock overlaid at bottom-right of capsule. */
        int lx = cx + 2;
        int ly = cy + 1;
        uint32_t shackle = fui_rgba(255, 110, 120, 255);
        uint32_t body = fui_rgba(215, 28, 42, 255);
        uint32_t dark = fui_rgba(26, 8, 12, 255);
        /* Shackle arch */
        fui_fill_rect(lx + 1, ly - 3, 5, 1, shackle);
        fui_fill_rect(lx + 1, ly - 2, 1, 2, shackle);
        fui_fill_rect(lx + 5, ly - 2, 1, 2, shackle);
        /* Lock body */
        fui_fill_rect(lx - 1, ly - 1, 9, 8, dark);
        fui_fill_rect(lx, ly, 7, 6, body);
        /* Keyhole */
        fui_fill_rect(lx + 3, ly + 2, 1, 3, dark);
    }
}

/* Apply authentic DS horizontal scanline tear + RGB-split glitch pass across sFrameBuf. */
static void fui_apply_glitch_pass(uint32_t seed, int intensity)
{
    static uint32_t rowTmp[FUI_W];
    int maxShift = 4 + intensity * 3;
    int rgbSplit = 2 + intensity;

    for (int y = 0; y < FUI_H; ++y) {
        uint32_t h = fui_hash((uint32_t)(y / 3) * 0x9E3779B1u ^ seed);
        int doTear = ((h & 7u) < (uint32_t)(2 + intensity));
        int shift = 0;
        if (doTear) {
            shift = (int)(h % (uint32_t)(maxShift * 2 + 1)) - maxShift;
        }
        uint32_t *row = &sFrameBuf[y * FUI_W];
        memcpy(rowTmp, row, FUI_W * sizeof(uint32_t));
        for (int x = 0; x < FUI_W; ++x) {
            int sx = x + shift;
            if (sx < 0) sx += FUI_W;
            if (sx >= FUI_W) sx -= FUI_W;
            int sr = sx + rgbSplit;
            int sb = sx - rgbSplit;
            if (sr >= FUI_W) sr -= FUI_W;
            if (sb < 0) sb += FUI_W;
            uint32_t r = (rowTmp[sr] >> 24) & 0xFFu;
            uint32_t g = (rowTmp[sx] >> 16) & 0xFFu;
            uint32_t b = (rowTmp[sb] >> 8) & 0xFFu;
            /* Occasional horizontal cyan/magenta static scanlines */
            if ((y & 1) == 0 && (h & 31u) == 0u) {
                r = (r + 40u > 255u) ? 255u : (r + 40u);
                g = (g + 160u > 255u) ? 255u : (g + 160u);
                b = (b + 200u > 255u) ? 255u : (b + 200u);
            }
            row[x] = fui_rgba(r, g, b, 255u);
        }
    }
}

/* ============================================================================
 * STAGE 1: PANELS 03-04: POKEDEX OWNER LOCKOUT CLOSE-UP
 * ============================================================================ */

typedef struct {
    int  frame;
    int  lockedBalls;
    char hilbertName[16];
} FractureLockoutWork;

static void fui_render_lockout_frame(const FractureLockoutWork *w)
{
    int f = w->frame;
    memcpy(sFrameBuf, sBgBuf, FUI_FRAME_BYTES);

    /* Darken backdrop slightly & frame with authentic BW2 Pokedex crimson bezel. */
    fui_fill_rect(0, 0, FUI_W, FUI_H, fui_rgba(8, 12, 22, 130));
    fui_draw_rect_border(4, 4, FUI_W - 8, FUI_H - 8, 3, fui_rgba(178, 28, 38, 255));
    fui_draw_rect_border(7, 7, FUI_W - 14, FUI_H - 14, 1, fui_rgba(240, 72, 82, 200));

    /* Header bar */
    fui_fill_rect(12, 12, FUI_W - 24, 24, fui_rgba(12, 18, 30, 235));
    fui_draw_rect_border(12, 12, FUI_W - 24, 24, 1, fui_rgba(186, 38, 48, 255));
    fui_draw_text(20, 20, "UNOVA POKEDEX", fui_rgba(225, 238, 255, 255), fui_rgba(0, 0, 0, 220));

    /* Blinking "! SYSTEM LOCKED !" badge */
    bool blinkOn = ((f / 14) & 1) == 0;
    fui_fill_rect(258, 15, 124, 18, blinkOn ? fui_rgba(195, 26, 38, 255) : fui_rgba(105, 18, 26, 255));
    fui_draw_rect_border(258, 15, 124, 18, 1, fui_rgba(255, 120, 128, 255));
    fui_draw_text(269, 21, "! SYSTEM LOCKED !", fui_rgba(255, 245, 245, 255), fui_rgba(40, 0, 0, 200));

    /* Left cyan holographic portrait frame (Hilbert BW1 battle sprite) */
    fui_fill_rect(14, 44, 114, 122, fui_rgba(10, 22, 34, 240));
    fui_draw_rect_border(14, 44, 114, 122, 2, fui_rgba(68, 205, 235, 255));
    if (sHilbertLoaded) {
        int ox = 31;
        int oy = 62;
        int jitterX = (f < 95 && ((f & 3) == 0)) ? ((int)(fui_hash((uint32_t)f) % 5u) - 2) : 0;
        for (int y = 0; y < 80; ++y) {
            bool scanDim = ((y & 1) != 0);
            for (int x = 0; x < 80; ++x) {
                uint8_t ci = sHilbertIdx[y * 80 + x];
                if (ci == 0u) continue;
                uint32_t src = sHilbertPal[ci];
                uint32_t luma = (((src >> 24) & 0xFFu) * 30u +
                                 ((src >> 16) & 0xFFu) * 59u +
                                 ((src >> 8) & 0xFFu) * 11u) / 100u;
                uint32_t r = (luma * 38u) / 100u;
                uint32_t g = 75u + (luma * 68u) / 100u;
                uint32_t b = 115u + (luma * 54u) / 100u;
                if (scanDim) { r = (r * 7u) / 10u; g = (g * 7u) / 10u; b = (b * 7u) / 10u; }
                if (g > 255u) g = 255u;
                if (b > 255u) b = 255u;
                fui_put_px(ox + x + jitterX, oy + y, fui_rgba(r, g, b, 245));
            }
        }
    }
    /* Subtle horizontal CRT lines over portrait box */
    for (int y = 46; y < 164; y += 3) {
        fui_fill_rect(16, y, 110, 1, fui_rgba(90, 225, 255, 26));
    }

    /* Right Owner-ID telemetry panel */
    fui_fill_rect(136, 44, 250, 122, fui_rgba(10, 18, 30, 240));
    fui_draw_rect_border(136, 44, 250, 122, 2, fui_rgba(68, 205, 235, 255));
    fui_draw_text(148, 54, "OWNER RECORD REVERTED", fui_rgba(128, 228, 252, 255), fui_rgba(0, 0, 0, 220));
    fui_fill_rect(146, 66, 230, 1, fui_rgba(55, 130, 165, 220));

    char lineBuf[40];
    memcpy(lineBuf, "OWNER   :  ", 12);
    strncpy(lineBuf + 11, w->hilbertName, 16);
    lineBuf[27] = '\0';
    fui_draw_text(148, 76, lineBuf, fui_rgba(245, 250, 255, 255), fui_rgba(0, 0, 0, 220));
    fui_draw_text(148, 94, "ORIGIN  :  NUVEMA (2 YRS AGO)", fui_rgba(150, 188, 212, 255), fui_rgba(0, 0, 0, 220));
    fui_draw_text(148, 112, "PC LINK :  OWNER MISMATCH", fui_rgba(255, 86, 94, 255), fui_rgba(0, 0, 0, 220));

    /* Crimson ACCESS DENIED warning strip */
    fui_fill_rect(146, 132, 230, 24, fui_rgba(92, 16, 24, 245));
    fui_draw_rect_border(146, 132, 230, 24, 1, fui_rgba(240, 62, 72, 255));
    fui_draw_text(177, 141, "ACCESS DENIED: BOXES LOCKED", fui_rgba(255, 220, 222, 255), fui_rgba(30, 0, 0, 220));

    /* Bottom Belt Capsules tray (6 Gen 5 Poke Balls locking one-by-one) */
    fui_fill_rect(14, 174, 372, 54, fui_rgba(10, 16, 26, 242));
    fui_draw_rect_border(14, 174, 372, 54, 1, fui_rgba(178, 34, 44, 255));
    fui_draw_text(24, 182, "BELT CAPSULES:", fui_rgba(165, 192, 214, 255), fui_rgba(0, 0, 0, 220));

    for (int i = 0; i < 6; ++i) {
        int bx = 54 + i * 58;
        int by = 207;
        bool locked = (i < w->lockedBalls);
        bool flash = (locked && i == w->lockedBalls - 1 && (f % 22) < 5);
        fui_draw_ball_capsule(bx, by, locked, flash);
    }

    /* Worn diagonal corner scratch in top-right bezel */
    fui_draw_corner_scratch(f);

    /* Panels 03 -> 04 glitch transition: intense scanline tear & RGB-split bursts early on */
    if (f < 22 || (f >= 44 && f < 66) || (f >= 82 && f < 94)) {
        int inten = (f < 22) ? 4 : ((f < 66) ? 3 : 2);
        fui_apply_glitch_pass((uint32_t)f * 173u + 0xA511u, inten);
    }

    /* Smooth fade-in from black (0..14) and fade-out to black (285..314) */
    if (f < 14) {
        uint32_t a = (uint32_t)((14 - f) * 255 / 14);
        fui_fill_rect(0, 0, FUI_W, FUI_H, fui_rgba(0, 0, 0, a));
    } else if (f >= 285) {
        uint32_t a = (uint32_t)((f - 285) * 255 / 29);
        if (a > 255u) a = 255u;
        fui_fill_rect(0, 0, FUI_W, FUI_H, fui_rgba(0, 0, 0, a));
    }
}

static GameEventReturnCode vol3_fracture_lockout_cb(GameEvent *event, u32 *state, void *data)
{
    (void)event;
    FractureLockoutWork *w = (FractureLockoutWork *)data;
    if (*state == 0u) {
        memset(w, 0, sizeof(*w));
        fui_get_hilbert_name(w->hilbertName);
        if (!fui_alloc_buffers(true, false, true)) {
            return GAMEEVENT_DONE;
        }
        if (!NitroPort_CutsceneOverlayBegin()) {
            fui_free_buffers();
            return GAMEEVENT_DONE;
        }
        fui_load_pokedex_grid_bg();
        fui_load_hilbert_sprite();
        GFL_SoundSEPlay(SEQ_SE_BEEP);
        *state = 1u;
        return GAMEEVENT_CONTINUE;
    }

    /* Slam the 6 belt capsules locked one-by-one from frame 110..230 */
    if (w->frame >= 110 && w->lockedBalls < 6 && ((w->frame - 110) % 22) == 0) {
        w->lockedBalls++;
        GFL_SoundSEPlay((w->lockedBalls == 6) ? SEQ_SE_BEEP : SEQ_SE_DECIDE2);
    }
    if (w->frame == 45 || w->frame == 83) {
        GFL_SoundSEPlay(SEQ_SE_BEEP);
    }

    fui_render_lockout_frame(w);
    NitroPort_CutsceneOverlayPresent(sFrameBuf);
    w->frame++;

    if (w->frame >= 315) {
        NitroPort_CutsceneOverlayEnd();
        fui_free_buffers();
        return GAMEEVENT_DONE;
    }
    return GAMEEVENT_CONTINUE;
}

GameEvent *vol3_fracture_ui_create_lockout_event(GameSystem *gsys)
{
    return GameEvent_Create(gsys, NULL, vol3_fracture_lockout_cb, sizeof(FractureLockoutWork));
}

/* ============================================================================
 * STAGE 2: PANEL 08: IN-CAVERN DRAGON ROAR & ROUTE-AWARE BOLT / FLARE SURGE
 * ============================================================================ */

typedef struct {
    int  frame;
    bool isWhite2;
} FractureDragonSurgeWork;

static void fui_render_bolt(int x0, int y0, int x1, int y1, uint32_t seed, int thickness,
                            uint32_t coreCol, uint32_t glowCol)
{
    const int segs = 10;
    int px = x0, py = y0;
    for (int i = 1; i <= segs; ++i) {
        int tx = x0 + ((x1 - x0) * i) / segs;
        int ty = y0 + ((y1 - y0) * i) / segs;
        if (i < segs) {
            uint32_t h = fui_hash(seed + (uint32_t)i * 97u);
            tx += (int)(h % 29u) - 14;
            ty += (int)((h >> 8) % 11u) - 5;
        }
        fui_draw_line(px, py, tx, ty, thickness + 3, glowCol);
        fui_draw_line(px, py, tx, ty, thickness, coreCol);
        px = tx;
        py = ty;
    }
}

static void fui_render_dragon_surge_frame(const FractureDragonSurgeWork *w)
{
    int f = w->frame;
    memset(sFrameBuf, 0, FUI_FRAME_BYTES);

    /* Envelope: rapid ramp 0..14, roaring peak 14..78, smooth dissipate 78..119 */
    int env = 255;
    if (f < 14) {
        env = (f * 255) / 14;
    } else if (f >= 78) {
        env = ((119 - f) * 255) / 41;
        if (env < 0) env = 0;
    }

    if (!w->isWhite2) {
        /* Black 2 (Zekrom): electric-blue atmosphere wash + jagged cyan-white bolts surging across Giant Chasm */
        uint32_t washA = (uint32_t)((env * 105) / 255);
        if (f >= 16 && f < 24) washA = 195u;
        if (f >= 48 && f < 54) washA = 175u;
        fui_fill_rect(0, 0, FUI_W, FUI_H, fui_rgba(70, 175, 255, washA));

        if (f >= 8 && f < 92) {
            uint32_t stepSeed = (uint32_t)(f / 3) * 0x45D9F3Bu + 0x1234u;
            uint32_t core = fui_rgba(235, 252, 255, (uint32_t)((env * 255) / 255));
            uint32_t glow = fui_rgba(40, 170, 255, (uint32_t)((env * 165) / 255));
            /* Main bolt surging up from Zekrom at bottom-center (x=180..220) toward Ghetsis & cavern roof */
            fui_render_bolt(175, 232, 148, 4, stepSeed, 2, core, glow);
            fui_render_bolt(215, 232, 245, 6, stepSeed + 777u, 2, core, glow);
            if (((f / 2) & 1) == 0) {
                fui_render_bolt(195, 224, 118, 95, stepSeed + 333u, 1, core, glow);
                fui_render_bolt(205, 224, 286, 84, stepSeed + 555u, 1, core, glow);
            }
        }
        /* Electric sparks bursting outward */
        for (int i = 0; i < 24; ++i) {
            uint32_t h = fui_hash((uint32_t)i * 211u + (uint32_t)(f / 2) * 31u);
            int sx = (int)(h % (uint32_t)FUI_W);
            int sy = (int)((h >> 10) % (uint32_t)FUI_H);
            uint32_t sa = (uint32_t)((env * 220) / 255);
            fui_fill_rect(sx, sy, 2, 2, fui_rgba(210, 248, 255, sa));
        }
    } else {
        /* White 2 (Reshiram): incandescent white-gold flare wash + rising turbine flame plumes & glowing embers */
        uint32_t washA = (uint32_t)((env * 110) / 255);
        if (f >= 16 && f < 24) washA = 205u;
        if (f >= 48 && f < 54) washA = 180u;
        fui_fill_rect(0, 0, FUI_W, FUI_H, fui_rgba(255, 196, 88, washA));

        if (f >= 8 && f < 92) {
            uint32_t stepSeed = (uint32_t)(f / 3) * 0x27D4EB2Du + 0x7777u;
            uint32_t core = fui_rgba(255, 252, 230, (uint32_t)((env * 255) / 255));
            uint32_t glow = fui_rgba(255, 138, 36, (uint32_t)((env * 170) / 255));
            fui_render_bolt(182, 234, 154, 12, stepSeed, 3, core, glow);
            fui_render_bolt(216, 234, 248, 10, stepSeed + 511u, 3, core, glow);
        }
        /* Rising white-gold embers across the cavern */
        for (int i = 0; i < 36; ++i) {
            uint32_t h = fui_hash((uint32_t)i * 317u + 19u);
            int sx = (int)(h % (uint32_t)FUI_W) + ((f * ((i & 1) ? 1 : -1)) / 4);
            int sy = FUI_H - (((int)((h >> 9) % (uint32_t)FUI_H) + f * (2 + (i & 3))) % FUI_H);
            uint32_t sa = (uint32_t)((env * 235) / 255);
            int sz = (i & 3) == 0 ? 3 : 2;
            uint32_t col = ((i & 1) == 0) ? fui_rgba(255, 244, 185, sa) : fui_rgba(255, 152, 52, sa);
            fui_fill_rect(sx, sy, sz, sz, col);
        }
    }

    /* Brief peak white flash right at the climax of the roar (frames 18..24) */
    if (f >= 18 && f <= 26) {
        int fa = (f <= 21) ? ((f - 17) * 52) : ((27 - f) * 40);
        if (fa > 215) fa = 215;
        fui_fill_rect(0, 0, FUI_W, FUI_H, fui_rgba(255, 255, 255, (uint32_t)fa));
    }
}

static GameEventReturnCode vol3_fracture_dragon_surge_cb(GameEvent *event, u32 *state, void *data)
{
    (void)event;
    FractureDragonSurgeWork *w = (FractureDragonSurgeWork *)data;
    if (*state == 0u) {
        memset(w, 0, sizeof(*w));
        w->isWhite2 = vol3_dragon_is_act2_white2();
        if (!fui_alloc_buffers(false, false, false)) {
            return GAMEEVENT_DONE;
        }
        if (!NitroPort_CutsceneOverlayBegin()) {
            fui_free_buffers();
            return GAMEEVENT_DONE;
        }
        /* Play route-accurate freed dragon roar + surge SFX! */
        PokemonVoice_Play(w->isWhite2 ? VOL3_SPECIES_RESHIRAM : VOL3_SPECIES_ZEKROM, 0u, 64, 0, 0, 0, 0, 0);
        GFL_SoundSEPlay(SEQ_SE_FLD_166);
        *state = 1u;
        return GAMEEVENT_CONTINUE;
    }

    if (w->frame == 18) {
        GFL_SoundSEPlay(SEQ_SE_W307_EXP);
    }

    fui_render_dragon_surge_frame(w);
    NitroPort_CutsceneOverlayPresent(sFrameBuf);
    w->frame++;

    if (w->frame >= 120) {
        NitroPort_CutsceneOverlayEnd();
        fui_free_buffers();
        return GAMEEVENT_DONE;
    }
    return GAMEEVENT_CONTINUE;
}

GameEvent *vol3_fracture_ui_create_dragon_surge_event(GameSystem *gsys)
{
    return GameEvent_Create(gsys, NULL, vol3_fracture_dragon_surge_cb, sizeof(FractureDragonSurgeWork));
}

/* ============================================================================
 * STAGE 3: PANEL 10: SUBTLE DRIFTING EMERALD CELEBI LEAF & SPARKLES
 * ============================================================================ */

static volatile bool sCelebiLeafActive;
static int sCelebiLeafFrame;

/* Crisp 10x10 pixel-art emerald leaf bitmap (0=empty, 1=dark edge, 2=emerald, 3=bright highlight). */
static const uint8_t sLeafSprite[10][10] = {
    { 0, 0, 0, 0, 0, 0, 1, 1, 1, 0 },
    { 0, 0, 0, 0, 1, 1, 2, 3, 2, 1 },
    { 0, 0, 0, 1, 2, 3, 3, 2, 2, 1 },
    { 0, 0, 1, 2, 3, 2, 2, 3, 1, 0 },
    { 0, 1, 2, 3, 2, 2, 3, 2, 1, 0 },
    { 0, 1, 2, 2, 3, 2, 2, 1, 0, 0 },
    { 0, 1, 2, 3, 2, 2, 1, 0, 0, 0 },
    { 1, 2, 3, 2, 1, 1, 0, 0, 0, 0 },
    { 1, 1, 1, 1, 0, 0, 0, 0, 0, 0 },
    { 1, 0, 0, 0, 0, 0, 0, 0, 0, 0 },
};

static BOOL vol3_celebi_leaf_task(void *data)
{
    (void)data;
    if (!sCelebiLeafActive || sFrameBuf == NULL) {
        return TRUE;
    }

    int f = sCelebiLeafFrame++;
    /* Gentle drift from upper-right (x=310, y=28) down-left across Giant Chasm */
    int lx = 305 - (f * 3) / 4;
    int ly = 26 + (f / 2);
    /* Simple triangle wave sway */
    int swayPhase = (f % 64) - 32;
    int sway = (swayPhase < 0 ? -swayPhase : swayPhase) - 16;
    lx += sway / 2;

    memset(sFrameBuf, 0, FUI_FRAME_BYTES);

    /* Draw 10x10 emerald leaf if on-screen */
    if (lx > -16 && lx < FUI_W + 16 && ly > -16 && ly < FUI_H + 16) {
        for (int py = 0; py < 10; ++py) {
            for (int px = 0; px < 10; ++px) {
                uint8_t v = sLeafSprite[py][px];
                if (v == 0u) continue;
                uint32_t col;
                if (v == 1u) col = fui_rgba(18, 92, 54, 240);
                else if (v == 2u) col = fui_rgba(58, 224, 128, 250);
                else col = fui_rgba(195, 255, 210, 255);
                fui_put_px(lx + px, ly + py, col);
            }
        }
        /* Trailing luminous emerald sparkles */
        for (int i = 1; i <= 5; ++i) {
            int tf = f - i * 11;
            if (tf < 0) continue;
            int sx = 305 - (tf * 3) / 4 + ((i * 7) % 13) - 6;
            int sy = 26 + (tf / 2) + ((i * 5) % 9) - 4;
            uint32_t sa = (uint32_t)(220 - i * 36);
            fui_fill_rect(sx, sy, 2, 2, fui_rgba(145, 255, 185, sa));
        }
    }

    NitroPort_CutsceneOverlayPresent(sFrameBuf);
    return FALSE;
}

void vol3_fracture_ui_start_celebi_leaf(GameSystem *gsys)
{
    if (sCelebiLeafActive || gsys == NULL) {
        return;
    }
    Field *field = GSYS_GetField(gsys);
    if (field == NULL) {
        return;
    }
    FieldTaskManager *mgr = Field_GetTaskManager(field);
    if (mgr == NULL) {
        return;
    }
    if (!fui_alloc_buffers(false, false, false)) {
        return;
    }
    if (!NitroPort_CutsceneOverlayBegin()) {
        fui_free_buffers();
        return;
    }
    FieldTask *task = FieldTask_Create(Field_GetHeapID(field), 4u, vol3_celebi_leaf_task);
    if (task == NULL) {
        NitroPort_CutsceneOverlayEnd();
        fui_free_buffers();
        return;
    }
    sCelebiLeafFrame = 0;
    sCelebiLeafActive = true;
    FieldTaskManager_AddTask(mgr, task, 0);
}

void vol3_fracture_ui_stop_celebi_leaf(void)
{
    if (!sCelebiLeafActive) {
        return;
    }
    sCelebiLeafActive = false;
    NitroPort_CutsceneOverlayEnd();
    fui_free_buffers();
}

/* ============================================================================
 * STAGE 4: PANEL 11: POKEDEX SHUTTER FRACTURE SNAP -> HARD POWER-CUT BLACK
 * ============================================================================ */

typedef struct {
    int frame;
} FractureSnapWork;

/* 7 main crystalline fracture rays radiating out from the center shutter (200, 120). */
static const struct {
    int x1, y1, x2, y2, startFrame;
} sCrackRays[9] = {
    { 200, 120,  22,  14, 34 },
    { 200, 120, 386,  12, 42 }, /* shoots straight to the worn top-right corner scratch! */
    { 200, 120,  16, 178, 50 },
    { 200, 120, 390, 188, 58 },
    { 200, 120,  64, 232, 66 },
    { 200, 120, 336, 234, 74 },
    { 200, 120, 148,   8, 82 },
    { 118,  72,  82, 126, 90 }, /* secondary spiderweb fork */
    { 288,  70, 326, 124, 96 }, /* secondary spiderweb fork */
};

static void fui_render_snap_frame(const FractureSnapWork *w)
{
    int f = w->frame;

    /* Frames >= 152: INSTANT HARD POWER-CUT TO PURE PITCH BLACK (dead silence). */
    if (f >= 152) {
        memset(sFrameBuf, 0, FUI_FRAME_BYTES);
        fui_fill_rect(0, 0, FUI_W, FUI_H, fui_rgba(0, 0, 0, 255));
        return;
    }

    /* Base: Real BW2 Red-Grid Pokedex backdrop + crimson bezel */
    memcpy(sFrameBuf, sBgBuf, FUI_FRAME_BYTES);
    fui_fill_rect(0, 0, FUI_W, FUI_H, fui_rgba(32, 4, 8, 90));
    fui_draw_rect_border(4, 4, FUI_W - 8, FUI_H - 8, 3, fui_rgba(182, 24, 34, 255));

    /* Centered Real BW2 Red Pokedex Hardware Shutter (256x192 -> x=72, y=24) */
    if (sShutterLoaded) {
        for (int y = 0; y < 192; ++y) {
            uint32_t *dstRow = &sFrameBuf[(y + 24) * FUI_W + 72];
            const uint32_t *srcRow = &sShutterBuf[y * 256];
            for (int x = 0; x < 256; ++x) {
                if ((srcRow[x] & 0xFFu) != 0u) {
                    dstRow[x] = fui_blend_over(dstRow[x], srcRow[x]);
                }
            }
        }
    }

    /* Top-right corner scratch glinting brightly */
    fui_draw_corner_scratch(f + 20);

    /* Procedural cyan crystalline frost cracks spiderwebbing outward from shutter center */
    for (int i = 0; i < 9; ++i) {
        if (f < sCrackRays[i].startFrame) continue;
        int dt = f - sCrackRays[i].startFrame;
        int prog = (dt >= 14) ? 14 : dt;
        int ex = sCrackRays[i].x1 + ((sCrackRays[i].x2 - sCrackRays[i].x1) * prog) / 14;
        int ey = sCrackRays[i].y1 + ((sCrackRays[i].y2 - sCrackRays[i].y1) * prog) / 14;
        fui_draw_line(sCrackRays[i].x1, sCrackRays[i].y1, ex, ey, 3, fui_rgba(64, 215, 255, 160));
        fui_draw_line(sCrackRays[i].x1, sCrackRays[i].y1, ex, ey, 1, fui_rgba(220, 252, 255, 255));
    }

    /* Harsh 18-frame DS/3DS horizontal scanline tear & RGB-split glitch right before power-cut! */
    if (f >= 134 && f < 152) {
        int inten = 4 + ((f - 134) / 3);
        fui_apply_glitch_pass((uint32_t)f * 251u + 0xBEEFu, inten);
    }

    /* Brief 10-frame fade-in from black at the start */
    if (f < 10) {
        uint32_t a = (uint32_t)((10 - f) * 255 / 10);
        fui_fill_rect(0, 0, FUI_W, FUI_H, fui_rgba(0, 0, 0, a));
    }
}

static GameEventReturnCode vol3_fracture_snap_cb(GameEvent *event, u32 *state, void *data)
{
    (void)event;
    FractureSnapWork *w = (FractureSnapWork *)data;
    if (*state == 0u) {
        memset(w, 0, sizeof(*w));
        if (!fui_alloc_buffers(true, true, false)) {
            return GAMEEVENT_DONE;
        }
        if (!NitroPort_CutsceneOverlayBegin()) {
            fui_free_buffers();
            return GAMEEVENT_DONE;
        }
        fui_load_pokedex_grid_bg();
        fui_load_pokedex_shutter();
        *state = 1u;
        return GAMEEVENT_CONTINUE;
    }

    if (w->frame == 34 || w->frame == 66) {
        GFL_SoundSEPlay(SEQ_SE_W059_01);
    } else if (w->frame == 90) {
        GFL_SoundSEPlay(SEQ_SE_SW_GIANTHOLE_05);
    } else if (w->frame == 134) {
        GFL_SoundSEPlay(SEQ_SE_BEEP);
    } else if (w->frame == 152) {
        /* Instant hard power-cut click -> dead silence */
        GFL_SoundBGMStopImmediate();
        GFL_SoundSEPlay(SEQ_SE_CANCEL2);
    }

    fui_render_snap_frame(w);
    NitroPort_CutsceneOverlayPresent(sFrameBuf);
    w->frame++;

    if (w->frame >= 210) {
        NitroPort_CutsceneOverlayEnd();
        fui_free_buffers();
        return GAMEEVENT_DONE;
    }
    return GAMEEVENT_CONTINUE;
}

GameEvent *vol3_fracture_ui_create_snap_event(GameSystem *gsys)
{
    return GameEvent_Create(gsys, NULL, vol3_fracture_snap_cb, sizeof(FractureSnapWork));
}

#endif /* !BB2_HOST_TEST */
