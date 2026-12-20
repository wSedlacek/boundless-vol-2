#include "bb2_cgear_counter.h"

#include <stdbool.h>
#include "types.h"
#include "gfl/graphics/graphics_bg_system.h"
#include "gfl/graphics/graphics_bmp.h"
#include "gfl/graphics/graphics_bmp_window.h"
#include "gfl/graphics/graphics_gx_layers.h"
#include "gfl/input/input_touch_panel.h"
#include "system/sound/sound_system.h"

#include <string.h>

#define CGEAR_CTR_BG       5u
#define CGEAR_CTR_PAL      15u
#define CGEAR_CTR_TILE_X   10u  /* px 80..176 (96 px wide, centered in 256) */
#define CGEAR_CTR_TILE_Y   9u   /* px 72..128 (56 px tall) */
#define CGEAR_CTR_TILE_W   12u
#define CGEAR_CTR_TILE_H   7u
#define CGEAR_CTR_MAX      9999u

/* Touch hitboxes in DS 256x192 coordinates */
#define HIT_PLUS10_X0      104u
#define HIT_PLUS10_X1      152u
#define HIT_PLUS10_Y0      104u
#define HIT_PLUS10_Y1      124u

#define HIT_MID_X0         48u
#define HIT_MID_X1         208u
#define HIT_MID_Y0         44u
#define HIT_MID_Y1         152u

/* Battery circle reset button (top-right status badge on off C-Gear screen) */
#define HIT_BATT_X0        212u
#define HIT_BATT_X1        252u
#define HIT_BATT_Y0        4u
#define HIT_BATT_Y1        38u

/* 5x7 crisp bitmap glyphs for '0'-'9' and '+' */
static const u8 kGlyph5x7[11][7] = {
    { 0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E }, /* 0 */
    { 0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E }, /* 1 */
    { 0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F }, /* 2 */
    { 0x0E, 0x11, 0x01, 0x06, 0x01, 0x11, 0x0E }, /* 3 */
    { 0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02 }, /* 4 */
    { 0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E }, /* 5 */
    { 0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E }, /* 6 */
    { 0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08 }, /* 7 */
    { 0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E }, /* 8 */
    { 0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C }, /* 9 */
    { 0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00 }, /* + */
};

static u16 sEncounterCount = 0u;
static BmpWindow *sCounterWin = NULL;
static bool sVisible = false;

static void draw_glyph(GFLBitmap *bmp, int x0, int y0, int glyph, int scale, u8 fg, u8 shadow)
{
    if (glyph < 0 || glyph >= 11) {
        return;
    }
    for (int r = 0; r < 7; r++) {
        u8 bits = kGlyph5x7[glyph][r];
        for (int c = 0; c < 5; c++) {
            if ((bits & (0x10u >> c)) == 0u) {
                continue;
            }
            int px = x0 + c * scale;
            int py = y0 + r * scale;
            if (shadow != 0u) {
                GFL_BitmapFillArea(bmp, (s16)(px + 1), (s16)(py + 1), (u16)scale, (u16)scale, shadow);
            }
            GFL_BitmapFillArea(bmp, (s16)px, (s16)py, (u16)scale, (u16)scale, fg);
        }
    }
}

static void redraw_counter(void)
{
    if (sCounterWin == NULL) {
        return;
    }
    GFLBitmap *bmp = BmpWindow_GetBitmap(sCounterWin);
    if (bmp == NULL) {
        return;
    }
    GFL_BitmapFill(bmp, 0);

    if (sVisible) {
        /* Format up to 4 digits (double-size 2x: 10x14 px per digit, 4 px gap) */
        u8 digits[4];
        int ndigits = 0;
        u16 val = sEncounterCount;
        do {
            digits[ndigits++] = (u8)(val % 10u);
            val = (u16)(val / 10u);
        } while (val > 0u && ndigits < 4);

        int totalW = ndigits * 14 - 4;
        int startX = ((int)(CGEAR_CTR_TILE_W * 8u) - totalW) / 2;
        for (int i = 0; i < ndigits; i++) {
            draw_glyph(bmp, startX + i * 14, 6, (int)digits[ndigits - 1 - i], 2, 1u, 2u);
        }

        /* Small "+10" pill button centered beneath the counter (local y=32..48, x=24..72) */
        GFL_BitmapFillArea(bmp, 24, 33, 48, 15, 2u);
        GFL_BitmapFillArea(bmp, 25, 34, 46, 13, 3u);
        GFL_BitmapFillArea(bmp, 25, 34, 46, 1, 4u);
        draw_glyph(bmp, 36, 37, 10, 1, 1u, 2u); /* '+' */
        draw_glyph(bmp, 44, 37, 1,  1, 1u, 2u); /* '1' */
        draw_glyph(bmp, 52, 37, 0,  1, 1u, 2u); /* '0' */
    }

    BmpWindow_TransferNow(sCounterWin);
}

void bb2_cgear_counter_init(void)
{
    static const u16 kPal[16] = {
        0x0000u, /* 0: transparent */
        0x7FFFu, /* 1: crisp white */
        0x1084u, /* 2: dark slate shadow / border */
        0x294Au, /* 3: steel button fill */
        0x4A52u, /* 4: top bevel highlight */
    };
    sCounterWin = BmpWindow_CreateDynamic(CGEAR_CTR_BG, CGEAR_CTR_TILE_X, CGEAR_CTR_TILE_Y,
                                          CGEAR_CTR_TILE_W, CGEAR_CTR_TILE_H, CGEAR_CTR_PAL, FALSE);
    if (sCounterWin != NULL) {
        GFL_BGSystemUploadStdPalette(CGEAR_CTR_BG, kPal, sizeof(kPal), CGEAR_CTR_PAL * 32u);
        sVisible = (sEncounterCount > 0u);
        redraw_counter();
    }
}

void bb2_cgear_counter_update(void)
{
    if (sCounterWin == NULL) {
        return;
    }
    u32 tx = 0u, ty = 0u;
    if (!GFL_HIDGetTouchPressedPoint(&tx, &ty)) {
        return;
    }

    /* Battery circle reset -> 0 */
    if (tx >= HIT_BATT_X0 && tx <= HIT_BATT_X1 && ty >= HIT_BATT_Y0 && ty <= HIT_BATT_Y1) {
        if (sVisible || sEncounterCount != 0u) {
            sEncounterCount = 0u;
            sVisible = false;
            redraw_counter();
            GFL_SoundSEPlay(0x0546);
        }
        return;
    }

    /* "+10" button (only active while counter is shown) */
    if (sVisible && tx >= HIT_PLUS10_X0 && tx <= HIT_PLUS10_X1 && ty >= HIT_PLUS10_Y0 && ty <= HIT_PLUS10_Y1) {
        sEncounterCount = (sEncounterCount + 10u <= CGEAR_CTR_MAX) ? (u16)(sEncounterCount + 10u) : CGEAR_CTR_MAX;
        redraw_counter();
        GFL_SoundSEPlay(0x0547);
        return;
    }

    /* Middle screen tap -> +1 */
    if (tx >= HIT_MID_X0 && tx <= HIT_MID_X1 && ty >= HIT_MID_Y0 && ty <= HIT_MID_Y1) {
        sVisible = true;
        if (sEncounterCount < CGEAR_CTR_MAX) {
            sEncounterCount++;
        }
        redraw_counter();
        GFL_SoundSEPlay(0x0547);
    }
}

void bb2_cgear_counter_release(void)
{
    if (sCounterWin != NULL) {
        BmpWindow_Free(sCounterWin);
        sCounterWin = NULL;
    }
}
