#include "unwritten_fracture_ui.h"

#if !defined(BB2_HOST_TEST)

#include <stdlib.h>
#include <string.h>

#include "app/pokedex/pokedex_open.h"
#include "constants/arc.h"
#include "constants/sound.h"
#include "field/field_task.h"
#include "field/map/map.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/archive/archive_arc_util.h"
#include "gfl/heap/heap.h"
#include "system/game/game_data.h"
#include "system/game/game_event.h"
#include "system/game/game_system.h"
#include "system/sound/sound_system.h"
#include "gfl/gfl_random.h"
#include "gfl/gfl_rtc_cache.h"
#include "gfl/input/input_key.h"
#include "gfl/input/input_touch_panel.h"
#include "nitro/fx.h"
#include "system/game/game_event_work.h"
#include "unwritten_bw1_offsets.h"
#include "unwritten_dragon_branch.h"
#include "unwritten_save_timeskip.h"

#if defined(SDK_PORT_3DS)
#include <nitro_port_fmv.h>
extern void NitroPort_Log(const char *fmt, ...);
#else
static int NitroPort_CutsceneOverlayBegin(void) { return 0; }
static void NitroPort_CutsceneOverlayPresent(const uint32_t *rgba) { (void)rgba; }
static void NitroPort_CutsceneOverlayEnd(void) {}
static int NitroPort_CutsceneLowerBegin(void) { return 0; }
static void NitroPort_CutsceneLowerPresent(const uint32_t *rgba, int stride) { (void)rgba; (void)stride; }
static void NitroPort_CutsceneLowerEnd(void) {}
static void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
#endif

#define FUI_W 400
#define FUI_H 240
#define FUI_FRAME_BYTES   ((size_t)(FUI_W * FUI_H) * sizeof(uint32_t))
#define FUI_HILBERT_BYTES ((size_t)(80u * 80u))

/* Transiently heap-allocated during active cutscenes to avoid pinning them in .bss. */
static uint32_t *sFrameBuf;
static uint32_t *sBgBuf;
static uint8_t  *sHilbertIdx;
static uint32_t  sHilbertPal[16];
static bool      sHilbertLoaded;

static void fui_free_buffers(void)
{
    free(sFrameBuf);   sFrameBuf = NULL;
    free(sBgBuf);      sBgBuf = NULL;
    free(sHilbertIdx); sHilbertIdx = NULL;
    sHilbertLoaded = false;
}

static bool fui_alloc_buffers(bool needBg, bool needHilbert)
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
    const UnwrittenSaveState *st = unwritten_save_get_state();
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
                                  uint32_t *out256x192)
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
    uint32_t *tmp = (uint32_t *)malloc(256u * 192u * 4u);
    if (tmp && fui_decode_bg_256x192(ARCID_POKEDEX_GRA, 49u, 58u, 64u, tmp)) {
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
    free(tmp);
}

/* Load real BW1 Hilbert 80x80 front battle sprite from a/0/7/1[(UNWRITTEN_BW1_HILBERT_FRONT_SPRITE_SLOT)*8 + {1, 7}]. */
static void fui_load_hilbert_sprite(void)
{
    sHilbertLoaded = false;
    u32 baseFile = UNWRITTEN_BW1_HILBERT_FRONT_SPRITE_SLOT * 8u;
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

/* Draw a Gen 5 Poke Ball capsule, either normal or frosted+padlocked, from 3x3 blocks around (cx, cy). */
static void fui_draw_ball_capsule(int cx, int cy, bool locked, bool flash)
{
    enum { Z = 3 };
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
            fui_fill_rect(cx + dx * Z, cy + dy * Z, Z, Z, col);
        }
    }
    /* Center button */
    fui_fill_rect(cx - 2 * Z, cy - 1 * Z, 5 * Z, 3 * Z, fui_rgba(18, 22, 32, 255));
    fui_fill_rect(cx - 1 * Z, cy, 3 * Z, Z, locked ? fui_rgba(140, 225, 255, 255) : fui_rgba(245, 248, 255, 255));

    if (locked) {
        /* Crisp crimson pixel-art padlock overlaid at bottom-right of capsule. */
        int lx = cx + 2 * Z;
        int ly = cy + 1 * Z;
        uint32_t shackle = fui_rgba(255, 110, 120, 255);
        uint32_t body = fui_rgba(215, 28, 42, 255);
        uint32_t dark = fui_rgba(26, 8, 12, 255);
        /* Shackle arch */
        fui_fill_rect(lx + 1 * Z, ly - 3 * Z, 5 * Z, Z, shackle);
        fui_fill_rect(lx + 1 * Z, ly - 2 * Z, Z, 2 * Z, shackle);
        fui_fill_rect(lx + 5 * Z, ly - 2 * Z, Z, 2 * Z, shackle);
        /* Lock body */
        fui_fill_rect(lx - 1 * Z, ly - 1 * Z, 9 * Z, 8 * Z, dark);
        fui_fill_rect(lx, ly, 7 * Z, 6 * Z, body);
        /* Keyhole */
        fui_fill_rect(lx + 3 * Z, ly + 2 * Z, Z, 3 * Z, dark);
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

static void fui_finish_lockout_frame(int f)
{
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

    /* Left cyan holographic portrait frame (Hilbert BW1 battle sprite at 2x) */
    fui_fill_rect(14, 44, 170, 182, fui_rgba(10, 22, 34, 240));
    fui_draw_rect_border(14, 44, 170, 182, 2, fui_rgba(68, 205, 235, 255));
    if (sHilbertLoaded) {
        int ox = 19;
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
                fui_fill_rect(ox + x * 2 + jitterX, oy + y * 2, 2, 2, fui_rgba(r, g, b, 245));
            }
        }
    }
    /* Subtle horizontal CRT lines over portrait box */
    for (int y = 46; y < 224; y += 3) {
        fui_fill_rect(16, y, 166, 1, fui_rgba(90, 225, 255, 26));
    }

    /* Right Owner-ID telemetry panel */
    fui_fill_rect(192, 44, 194, 182, fui_rgba(10, 18, 30, 240));
    fui_draw_rect_border(192, 44, 194, 182, 2, fui_rgba(68, 205, 235, 255));
    fui_draw_text(202, 56, "OWNER RECORD REVERTED", fui_rgba(128, 228, 252, 255), fui_rgba(0, 0, 0, 220));
    fui_fill_rect(200, 70, 178, 1, fui_rgba(55, 130, 165, 220));

    char lineBuf[40];
    memcpy(lineBuf, "OWNER   :  ", 12);
    strncpy(lineBuf + 11, w->hilbertName, 16);
    lineBuf[27] = '\0';
    fui_draw_text(202, 84, lineBuf, fui_rgba(245, 250, 255, 255), fui_rgba(0, 0, 0, 220));
    fui_draw_text(202, 108, "ORIGIN  :  NUVEMA (2 YRS AGO)", fui_rgba(150, 188, 212, 255), fui_rgba(0, 0, 0, 220));
    fui_draw_text(202, 132, "PC LINK :  OWNER MISMATCH", fui_rgba(255, 86, 94, 255), fui_rgba(0, 0, 0, 220));

    /* Crimson ACCESS DENIED warning strip */
    fui_fill_rect(200, 176, 178, 34, fui_rgba(92, 16, 24, 245));
    fui_draw_rect_border(200, 176, 178, 34, 1, fui_rgba(240, 62, 72, 255));
    fui_draw_text(208, 190, "ACCESS DENIED: BOXES LOCKED", fui_rgba(255, 220, 222, 255), fui_rgba(30, 0, 0, 220));

    /* Worn diagonal corner scratch in top-right bezel */
    fui_draw_corner_scratch(f);

    fui_finish_lockout_frame(f);
}

/* The lower screen shows columns 40-359: the belt's six Poke Balls, locking one by one. */
static void fui_render_lockout_lower(const FractureLockoutWork *w)
{
    int f = w->frame;
    memcpy(sFrameBuf, sBgBuf, FUI_FRAME_BYTES);
    fui_fill_rect(0, 0, FUI_W, FUI_H, fui_rgba(8, 12, 22, 130));
    fui_draw_rect_border(44, 4, 312, FUI_H - 8, 3, fui_rgba(178, 28, 38, 255));
    fui_draw_rect_border(47, 7, 306, FUI_H - 14, 1, fui_rgba(240, 72, 82, 200));
    fui_fill_rect(52, 12, 296, 24, fui_rgba(12, 18, 30, 235));
    fui_draw_rect_border(52, 12, 296, 24, 1, fui_rgba(186, 38, 48, 255));
    fui_draw_text(60, 20, "BELT CAPSULES", fui_rgba(165, 192, 214, 255), fui_rgba(0, 0, 0, 220));

    char count[] = "0 / 6 LOCKED";
    count[0] = (char)('0' + w->lockedBalls);
    fui_draw_text(268, 20, count, (w->lockedBalls > 0) ? fui_rgba(255, 86, 94, 255) : fui_rgba(150, 188, 212, 255),
                  fui_rgba(0, 0, 0, 220));

    for (int i = 0; i < 6; ++i) {
        bool locked = (i < w->lockedBalls);
        bool flash = (locked && i == w->lockedBalls - 1 && (f % 22) < 5);
        fui_draw_ball_capsule(110 + (i % 3) * 90, 88 + (i / 3) * 88, locked, flash);
    }
    fui_finish_lockout_frame(f);
}

static GameEventReturnCode unwritten_fracture_lockout_cb(GameEvent *event, u32 *state, void *data)
{
    (void)event;
    FractureLockoutWork *w = (FractureLockoutWork *)data;
    if (*state == 0u) {
        memset(w, 0, sizeof(*w));
        fui_get_hilbert_name(w->hilbertName);
        if (!fui_alloc_buffers(true, true)) {
            return GAMEEVENT_DONE;
        }
        if (!NitroPort_CutsceneOverlayBegin()) {
            fui_free_buffers();
            return GAMEEVENT_DONE;
        }
        (void)NitroPort_CutsceneLowerBegin();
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
    fui_render_lockout_lower(w);
    NitroPort_CutsceneLowerPresent(sFrameBuf + 40, FUI_W);
    w->frame++;

    if (w->frame >= 315) {
        NitroPort_CutsceneOverlayEnd();
        NitroPort_CutsceneLowerEnd();
        fui_free_buffers();
        return GAMEEVENT_DONE;
    }
    return GAMEEVENT_CONTINUE;
}

GameEvent *unwritten_fracture_ui_create_lockout_event(GameSystem *gsys)
{
    return GameEvent_Create(gsys, NULL, unwritten_fracture_lockout_cb, sizeof(FractureLockoutWork));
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

/* These effects repeat a short sample until something stops them. */
static void fui_stop_se(u32 se, int fadeFrames)
{
    NNS_SndPlayerStopSeq(GFL_SoundPlayerGetHandle(GFL_SoundSequenceGetPlayerIndex(se)), fadeFrames);
}

static GameEventReturnCode unwritten_fracture_dragon_surge_cb(GameEvent *event, u32 *state, void *data)
{
    (void)event;
    FractureDragonSurgeWork *w = (FractureDragonSurgeWork *)data;
    if (*state == 0u) {
        memset(w, 0, sizeof(*w));
        w->isWhite2 = unwritten_dragon_is_act2_white2();
        if (!fui_alloc_buffers(false, false)) {
            return GAMEEVENT_DONE;
        }
        if (!NitroPort_CutsceneOverlayBegin()) {
            fui_free_buffers();
            return GAMEEVENT_DONE;
        }
        /* Play route-accurate freed dragon roar + surge SFX! */
        PokemonVoice_Play(w->isWhite2 ? UNWRITTEN_SPECIES_RESHIRAM : UNWRITTEN_SPECIES_ZEKROM, 0u, 64, 0, 0, 0, 0, 0);
        GFL_SoundSEPlay(SEQ_SE_FLD_166);
        *state = 1u;
        return GAMEEVENT_CONTINUE;
    }

    if (w->frame == 18) {
        GFL_SoundSEPlay(SEQ_SE_W307_EXP);
    } else if (w->frame == 90) {
        fui_stop_se(SEQ_SE_FLD_166, 30);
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

GameEvent *unwritten_fracture_ui_create_dragon_surge_event(GameSystem *gsys)
{
    return GameEvent_Create(gsys, NULL, unwritten_fracture_dragon_surge_cb, sizeof(FractureDragonSurgeWork));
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

static BOOL unwritten_celebi_leaf_task(void *data)
{
    (void)data;
    if (!sCelebiLeafActive || sFrameBuf == NULL) {
        return TRUE;
    }

    int f = sCelebiLeafFrame++;
    if (unwritten_save_is_true_ending()) {
        /* The bedroom light fades on its own. Giant Chasm has a separate stop cue. */
        if (f >= 90) {
            unwritten_fracture_ui_stop_celebi_leaf();
            return TRUE;
        }
        memset(sFrameBuf, 0, FUI_FRAME_BYTES);
        int brightness = f < 30 ? 2 * f : 90 - f;
        for (int y = -40; y <= 40; ++y) {
            for (int x = -40; x <= 40; ++x) {
                int falloff = 1600 - (x * x + y * y);
                if (falloff <= 0) continue;
                int alpha = (brightness * falloff * falloff) / 640000;
                fui_put_px(270 + x, 60 + y, fui_rgba(118, 255, 171, alpha));
            }
        }
        NitroPort_CutsceneOverlayPresent(sFrameBuf);
        return FALSE;
    }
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

void unwritten_fracture_ui_start_celebi_leaf(GameSystem *gsys)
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
    if (!fui_alloc_buffers(false, false)) {
        return;
    }
    if (!NitroPort_CutsceneOverlayBegin()) {
        fui_free_buffers();
        return;
    }
    FieldTask *task = FieldTask_Create(Field_GetHeapID(field), 4u, unwritten_celebi_leaf_task);
    if (task == NULL) {
        NitroPort_CutsceneOverlayEnd();
        fui_free_buffers();
        return;
    }
    sCelebiLeafFrame = 0;
    sCelebiLeafActive = true;
    FieldTaskManager_AddTask(mgr, task, 0);
}

void unwritten_fracture_ui_stop_celebi_leaf(void)
{
    if (!sCelebiLeafActive) {
        return;
    }
    sCelebiLeafActive = false;
    NitroPort_CutsceneOverlayEnd();
    fui_free_buffers();
}

/* ============================================================================
 * STAGE 4: PANEL 11: THE POKEDEX COVER CRACKS ACROSS BOTH SCREENS
 *
 * pokedex_open.c draws the real Pokedex. This draws only the damage over it: the scratch from Act I, the cracks
 * spreading during the fracture, and then those same cracks each time the Pokedex opens until Rosa's vault does.
 * ============================================================================ */

/* The closed Pokedex is one strip, taller than both screens: the upper glass, a hidden hinge and the ball cover.
 * Opening it slides the strip down by CRACK_LOWER_Y, which brings the glass to the lower screen. */
#define CRACK_H          504
#define CRACK_LOWER_Y    260
#define CRACK_SECTORS    10
#define CRACK_RINGS      7
#define CRACK_CELLS      (CRACK_SECTORS * CRACK_RINGS)
#define CRACK_IMPACT_X   212.0f
#define CRACK_IMPACT_Y   104.0f
#define CRACK_EDGE       5.0f
#define CRACK_TILE       10
#define CRACK_ALL_FRAME  254
#define SNAP_TICKS_PER_FRAME 2 /* The Pokedex runs at 60 frames a second, the scene at 30. */
#define SNAP_FAIL_FRAME  142
#define SNAP_BLACK_FRAME 164
#define SNAP_END_FRAME   220

typedef struct {
    uint8_t shard;
    uint8_t birth; /* Frame the crack reaches this pixel. 255 means no crack here. */
    uint8_t dark;
    uint8_t lip;
    uint8_t dim;
} CrackPixel;

typedef struct {
    CrackPixel px[FUI_W * CRACK_H];
    uint32_t   rgba[FUI_W * CRACK_H];
    float      x[CRACK_CELLS], y[CRACK_CELLS];
    uint8_t    shard[CRACK_CELLS];
    bool       snapping, cracked;
    int        ticks;
    int        slide, zoom;
    int        glint; /* 0-8: the lit edges fade with the screen, which the overlay is drawn over. */
    bool       stale;
} CrackWork;

static CrackWork *sCracks;
static bool sSnapQueued;

static inline float crack_rand(uint32_t seed)
{
    return (float)(fui_hash(seed) & 0xFFFFu) / 32767.5f - 1.0f;
}

static inline float crack_ease(float t)
{
    t = (t < 0.0f) ? 0.0f : (t > 1.0f) ? 1.0f : t;
    return t * t * (3.0f - 2.0f * t);
}

/* Noise that kinks the straight borders between shards. */
static float crack_noise(float x, float y, uint32_t seed)
{
    float gx = x / 17.0f, gy = y / 17.0f;
    int ix = (int)gx, iy = (int)gy;
    float fx = gx - (float)ix, fy = gy - (float)iy;
    uint32_t k = seed + (uint32_t)ix * 31u + (uint32_t)iy * 1009u;
    float top = crack_rand(k) * (1.0f - fx) + crack_rand(k + 31u) * fx;
    float bottom = crack_rand(k + 1009u) * (1.0f - fx) + crack_rand(k + 1040u) * fx;
    return top * (1.0f - fy) + bottom * fy;
}

/* Shards sit in loose rings around the impact, so most cracks run outward from it. */
static void crack_place_shards(CrackWork *w)
{
    static const float dir[CRACK_SECTORS][2] = {
        { 0.98f, 0.20f }, { 0.76f, 0.65f }, { 0.36f, 0.93f }, { -0.06f, 1.00f }, { -0.46f, 0.89f },
        { -0.84f, 0.54f }, { -1.00f, -0.05f }, { -0.68f, -0.73f }, { 0.05f, -1.00f }, { 0.76f, -0.65f },
    };
    static const float radius[CRACK_RINGS] = { 20.0f, 50.0f, 92.0f, 150.0f, 225.0f, 310.0f, 400.0f };

    for (int r = 0; r < CRACK_RINGS; ++r) {
        for (int s = 0; s < CRACK_SECTORS; ++s) {
            int i = r * CRACK_SECTORS + s;
            float wobble = radius[r] * 0.13f;
            w->x[i] = CRACK_IMPACT_X + dir[s][0] * radius[r] + crack_rand((uint32_t)i * 7u + 11u) * wobble;
            w->y[i] = CRACK_IMPACT_Y + dir[s][1] * radius[r] + crack_rand((uint32_t)i * 7u + 12u) * wobble;
            /* Joining some neighbours leaves long splinters instead of an even web. */
            w->shard[i] = (r > 0 && fui_hash((uint32_t)i + 90u) % 100u < 58u) ? w->shard[i - CRACK_SECTORS] : (uint8_t)i;
        }
    }
}

/* The cover gives way in three knocks, timed to the sounds in unwritten_dex_cracks_snap. The last runs down the hinge. */
static uint8_t crack_birth(float dist, uint32_t border)
{
    dist *= 1.0f + 0.18f * crack_rand(border);
    if (dist < 44.0f) return (uint8_t)(34.0f + dist / 11.0f);
    if (dist < 112.0f) return (uint8_t)(66.0f + (dist - 44.0f) / 12.0f);
    dist = 90.0f + (dist - 112.0f) / 11.0f;
    return (uint8_t)((dist > 124.0f) ? 124.0f : dist);
}

static void crack_map_pixel(CrackWork *w, int x, int y, const uint8_t *cells, int count)
{
    CrackPixel *out = &w->px[y * FUI_W + x];
    float fx = (float)x, fy = (float)y;
    float rx = fx - CRACK_IMPACT_X, ry = fy - CRACK_IMPACT_Y;
    float dist = __builtin_sqrtf(rx * rx + ry * ry);
    float bend = (dist > 60.0f) ? 4.5f : dist * 4.5f / 60.0f;
    float wx = fx + crack_noise(fx, fy, 501u) * bend, wy = fy + crack_noise(fx, fy, 907u) * bend;
    float d2[CRACK_CELLS];
    int near = 0, other = 0;
    for (int k = 0; k < count; ++k) {
        float dx = wx - w->x[cells[k]], dy = wy - w->y[cells[k]];
        d2[k] = dx * dx + dy * dy;
        if (d2[k] < d2[near]) near = k;
    }
    int a = cells[near];
    float edge = 1e9f;
    for (int k = 0; k < count; ++k) {
        int i = cells[k];
        if (w->shard[i] == w->shard[a]) continue;
        float dx = w->x[i] - w->x[a], dy = w->y[i] - w->y[a];
        float e = (d2[k] - d2[near]) * 0.5f / __builtin_sqrtf(dx * dx + dy * dy);
        if (e < edge) {
            edge = e;
            other = i;
        }
    }

    uint32_t sa = w->shard[a], sb = w->shard[other];
    /* Where the player looks stays lit; the rest falls into shadow. */
    float lx = (fx - 190.0f) / 330.0f, ly = (fy - 215.0f) / 400.0f;
    float light = 0.66f - 0.62f * crack_ease(__builtin_sqrtf(lx * lx + ly * ly));
    out->shard = (uint8_t)sa;
    out->dim = (uint8_t)(255.0f * (1.0f - light));
    out->birth = 255u;
    out->dark = 0u;
    out->lip = 0u;
    if (edge > CRACK_EDGE) {
        return;
    }
    out->birth = crack_birth(dist, (sa < sb) ? sa * 128u + sb : sb * 128u + sa);

    float half = 0.45f + 1.0f / (1.0f + dist * 0.03f) + 0.25f * crack_noise(fx, fy, 333u);
    /* Thin out before the top edge, which shows once the cover slides. */
    float thin = (y < 14) ? (float)y / 14.0f : 1.0f;
    half = half * thin - 0.5f * (1.0f - thin);
    float dark = half + 0.5f - edge;
    dark = (dark < 0.0f) ? 0.0f : (dark > 1.0f) ? 1.0f : dark;
    float shade = 0.26f * crack_ease(1.0f - edge / CRACK_EDGE) * thin;
    out->dark = (uint8_t)(255.0f * (dark * 0.90f + (1.0f - dark) * shade));
    /* The broken edge facing the light catches a little of it. */
    float nx = w->x[other] - w->x[a], ny = w->y[other] - w->y[a];
    float facing = (-0.62f * nx - 0.78f * ny) / __builtin_sqrtf(nx * nx + ny * ny);
    float lip = 1.0f - (edge - half - 0.7f) * (edge - half - 0.7f) * 1.3f;
    if (facing < 0.0f && lip > 0.0f) out->lip = (uint8_t)(110.0f * -facing * lip);
}

static void crack_build(CrackWork *w)
{
    crack_place_shards(w);
    for (int ty = 0; ty < CRACK_H; ty += CRACK_TILE) {
        for (int tx = 0; tx < FUI_W; tx += CRACK_TILE) {
            /* Only shards about as close as the nearest can border this tile. The margin covers twice
             * the distance to its corner (6.4 and up to 6.4 of bend) and twice CRACK_EDGE. */
            float d[CRACK_CELLS], best = 1e9f;
            uint8_t cells[CRACK_CELLS];
            int count = 0;
            for (int i = 0; i < CRACK_CELLS; ++i) {
                float dx = (float)tx + 4.5f - w->x[i], dy = (float)ty + 4.5f - w->y[i];
                d[i] = __builtin_sqrtf(dx * dx + dy * dy);
                if (d[i] < best) best = d[i];
            }
            for (int i = 0; i < CRACK_CELLS; ++i) {
                if (d[i] <= best + 36.0f) cells[count++] = (uint8_t)i;
            }
            for (int i = 0; i < CRACK_TILE * CRACK_TILE; ++i) {
                crack_map_pixel(w, tx + i % CRACK_TILE, ty + i / CRACK_TILE, cells, count);
            }
        }
    }
}

/* The scrape Hilbert's Pokedex got in Chargestone Cave, on the frame's upper right corner. */
static void crack_add_scratch(CrackWork *w)
{
    static const struct {
        float x0, y0, x1, y1, width, light;
    } strokes[] = {
        { 326.0f, 5.0f, 359.0f, 31.0f, 1.25f, 185.0f }, { 334.0f, 5.0f, 358.0f, 23.0f, 0.85f, 145.0f },
        { 327.0f, 11.0f, 352.0f, 32.0f, 0.75f, 120.0f }, { 344.0f, 6.0f, 358.0f, 17.0f, 0.70f, 115.0f },
        { 334.0f, 23.0f, 350.0f, 36.0f, 0.60f, 95.0f },
    };

    for (int y = 0; y < 44; ++y) {
        for (int x = 316; x < 368; ++x) {
            CrackPixel *out = &w->px[y * FUI_W + x];
            float light = 0.0f, shade = 0.0f;
            for (size_t i = 0; i < sizeof(strokes) / sizeof(strokes[0]); ++i) {
                float vx = strokes[i].x1 - strokes[i].x0, vy = strokes[i].y1 - strokes[i].y0;
                float px = (float)x - strokes[i].x0, py = (float)y - strokes[i].y0;
                float len2 = vx * vx + vy * vy;
                float t = (px * vx + py * vy) / len2;
                float off = (px * vy - py * vx) / __builtin_sqrtf(len2);
                if (t < 0.0f || t > 1.0f) continue;
                /* It bites hardest near the middle and skips over the surface. */
                float bite = crack_ease(4.0f * t * (1.0f - t)) * (0.72f + 0.45f * crack_noise((float)x * 3.0f, (float)y * 3.0f, 77u + (uint32_t)i));
                float half = strokes[i].width * bite;
                float cover = half + 0.5f - ((off < 0.0f) ? -off : off);
                cover = (cover < 0.0f) ? 0.0f : (cover > 1.0f) ? 1.0f : cover;
                if (cover * strokes[i].light > light) light = cover * strokes[i].light;
                /* A thin shadow on the lower side makes it a groove. */
                float lower = 1.0f - ((off + half + 0.8f < 0.0f) ? -(off + half + 0.8f) : off + half + 0.8f);
                if (lower * bite > shade) shade = lower * bite;
            }
            if (out->birth != 255u || (light < 8.0f && shade < 0.1f)) continue;
            out->birth = 0u;
            out->lip = (uint8_t)light;
            out->dark = (uint8_t)(120.0f * ((shade > 1.0f) ? 1.0f : shade));
        }
    }
}

/* f is the fracture's frame: the scratch shows from 0 and every crack by CRACK_ALL_FRAME. */
static void crack_render(CrackWork *w, int f)
{
    bool power = w->snapping;
    if (power && f >= SNAP_BLACK_FRAME) {
        for (int i = 0; i < FUI_W * CRACK_H; ++i) w->rgba[i] = fui_rgba(0, 0, 0, 255);
        return;
    }

    /* The light goes out shard by shard once the power fails. */
    uint32_t lit[CRACK_CELLS];
    for (int i = 0; i < CRACK_CELLS; ++i) {
        float level = 1.0f;
        if (power) {
            float dies = (float)SNAP_FAIL_FRAME + 6.0f + 8.0f * crack_rand((uint32_t)i + 700u);
            level = 1.0f - 0.9f * crack_ease(((float)f - dies) / 5.0f);
            if (f >= SNAP_FAIL_FRAME) level *= 0.88f + 0.12f * crack_rand((uint32_t)(f / 2) + 40u);
        }
        lit[i] = (uint32_t)(256.0f * level);
    }

    for (int i = 0; i < FUI_W * CRACK_H; ++i) {
        const CrackPixel *p = &w->px[i];
        uint32_t show = 256u, lip = 0u;
        if (power) show = (lit[p->shard] * (255u - p->dim)) / 255u;
        if (f >= p->birth) {
            lip = (uint32_t)p->lip * (uint32_t)w->glint / 8u;
            lip = (lip * show) >> 8;
            show = (show * (255u - p->dark)) / 255u;
        }
        /* Black at 1 - show with white at lip over it, as one straight-alpha color. */
        uint32_t a = 255u - (((show * 255u) >> 8) * (255u - lip)) / 255u;
        uint32_t v = (a != 0u) ? lip * 255u / a : 0u;
        w->rgba[i] = fui_rgba(v, v, v, a);
    }
}

/* Moves the damage with the cover, when the cover itself moves: at VBlank. The lower screen's zoom grows from its own center. */
static void crack_place(int slide, int zoom)
{
    float k = 32.0f / (float)(32 + zoom), y = (float)-slide;
    NitroCutsceneStripView upper = { 0.0f, y, (float)FUI_W, (float)FUI_H };
    NitroCutsceneStripView lower = { 200.0f - 160.0f * k, y + (float)CRACK_LOWER_Y + 150.0f * (1.0f - k), 320.0f * k,
                                     (float)FUI_H * k };
    NitroPort_CutsceneStripPlace(0, upper);
    NitroPort_CutsceneStripPlace(1, lower);
}

static void crack_present(CrackWork *w)
{
    crack_render(w, w->snapping ? w->ticks / SNAP_TICKS_PER_FRAME : w->cracked ? CRACK_ALL_FRAME : 0);
    NitroPort_CutsceneStripPresent(w->rgba);
    w->stale = false;
}

void unwritten_dex_cracks_end(void)
{
    if (sCracks == NULL) {
        return;
    }
    NitroPort_CutsceneStripEnd();
    free(sCracks);
    sCracks = NULL;
}

void unwritten_dex_cracks_begin(void)
{
    /* Playing Act II first seals the vault before Act I, where Hilbert's Pokedex is still whole. */
    bool act1 = unwritten_is_bw1_era();
    bool cracked = !act1 && unwritten_save_is_act2_fracture_vault_active();
    /* Rosa's is the same Pokedex, so it always has Hilbert's scratch. */
    bool scratched = !act1 || unwritten_save_get_state()->bw1_works[UNWRITTEN_BW1_WORK_CHARGESTONE - 0x4000u] != 0u;
    if (sCracks != NULL || (!scratched && !sSnapQueued)) {
        return;
    }
    sCracks = (CrackWork *)calloc(1u, sizeof(*sCracks));
    if (sCracks == NULL) {
        return;
    }
    if (!NitroPort_CutsceneStripBegin()) {
        unwritten_dex_cracks_end();
        return;
    }
    sCracks->snapping = sSnapQueued;
    sCracks->cracked = cracked;
    if (cracked || sSnapQueued) {
        crack_build(sCracks);
    } else {
        for (int i = 0; i < FUI_W * CRACK_H; ++i) sCracks->px[i].birth = 255u;
    }
    crack_add_scratch(sCracks);
    crack_place(0, 0);
    crack_present(sCracks);
}

void unwritten_dex_cracks_update(bool lit, int slide, int zoom)
{
    CrackWork *w = sCracks;
    if (w == NULL) {
        return;
    }
    int glint = lit ? ((w->glint < 8) ? w->glint + 1 : 8) : 0;
    w->slide = slide * 5 / 4;
    w->zoom = zoom;
    if (glint != w->glint) {
        w->glint = glint;
        w->stale = true;
    }
    if (w->stale) {
        crack_present(w);
    }
}

void unwritten_dex_cracks_vblank(void)
{
    if (sCracks != NULL) {
        crack_place(sCracks->slide, sCracks->zoom);
    }
}

bool unwritten_dex_cracks_snapping(void)
{
    return sSnapQueued;
}

bool unwritten_dex_cracks_snap(void)
{
    CrackWork *w = sCracks;
    if (w == NULL) {
        return true;
    }
    ++w->ticks;
    if (w->ticks % SNAP_TICKS_PER_FRAME != 0) {
        return false;
    }
    int f = w->ticks / SNAP_TICKS_PER_FRAME;
    if (f == 34 || f == 66) {
        GFL_SoundSEPlay(SEQ_SE_W059_01);
    } else if (f == 90) {
        GFL_SoundSEPlay(SEQ_SE_SW_GIANTHOLE_05);
    } else if (f == SNAP_FAIL_FRAME) {
        GFL_SoundSEPlay(SEQ_SE_BEEP);
    } else if (f == SNAP_BLACK_FRAME) {
        /* Instant hard power-cut click -> dead silence */
        GFL_SoundBGMStopImmediate();
        fui_stop_se(SEQ_SE_W059_01, 0);
        fui_stop_se(SEQ_SE_SW_GIANTHOLE_05, 0);
        GFL_SoundSEPlay(SEQ_SE_CANCEL2);
    }
    if (f <= SNAP_BLACK_FRAME) {
        w->stale = true;
    }
    return f >= SNAP_END_FRAME;
}

static GameEventReturnCode unwritten_fracture_snap_cb(GameEvent *event, u32 *state, void *data)
{
    PokedexOpenParam *param = (PokedexOpenParam *)data;
    if (*state == 0u) {
        param->gameData = GSYS_GetGameData(GameEvent_GetGameSystem(event));
        param->playerInfo = GetGameDataPlayerInfo(param->gameData);
        sSnapQueued = true;
        GSYS_QueueProcAsEvent(event, OVERLAY_POKEDEX_OPEN, &POKEDEX_OPEN_PROC_FUNCTIONS, param);
        *state = 1u;
        return GAMEEVENT_CONTINUE;
    }
    sSnapQueued = false;
    return GAMEEVENT_DONE;
}

GameEvent *unwritten_fracture_ui_create_snap_event(GameSystem *gsys)
{
    return GameEvent_Create(gsys, NULL, unwritten_fracture_snap_cb, sizeof(PokedexOpenParam));
}

#endif /* !BB2_HOST_TEST */
