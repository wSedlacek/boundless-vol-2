#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include "nitro_port_wide.h"

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef struct Engine {
    const void *taken;
} Engine;
typedef struct {
    short x0, x1, off, fixed;
    u16 color;
} Segment;

#include "wide_dialogue_pixels.inc"
#ifndef SEG_CLEAR
#define SEG_CLEAR (-5)
#endif

enum { WIDEN_PLAIN_LOOK = 8, WIDEN_PLAIN_ROWS = 4 };

static u16 TextBgPixel(const Engine *e, int bg, u16 bgcnt, u32 dispcnt, int x, int y)
{
    (void)e; (void)bg; (void)bgcnt; (void)dispcnt; (void)x; (void)y;
    return 1;
}

static bool WidenLinePlain(const Engine *e, int bg, u16 bgcnt, u32 dispcnt, int x, int y, int mapW)
{
    (void)e; (void)bg; (void)bgcnt; (void)dispcnt; (void)x; (void)y; (void)mapW;
    return true;
}

/* Map a four-tile-tall window plus its one-tile frame onto a 320px canvas. */
static int row_segments_height(int ty, int indicator, int dialogue, bool snapshot, bool ownOnly, int bottom, Segment *segs)
{
    const NitroWideWindow wins[] = {{.widen = 1, .frameLeft = 1, .frameRight = 1, .left = 0, .width = 32,
                                    .indicator = indicator, .dialogue = dialogue}};
    const Engine engine = {.taken = snapshot ? &wins : NULL};
    const Engine *e = &engine;
    const int origin = 32, width = 320, top = 144;
    const int i = 0, hofs = 0, mapW = 256, bg = 1;
    const u16 bgcnt = 0;
    const u32 dispcnt = 0;
    int n;
    do {
#include "wide_dialogue.inc"
    } while (0);
    return 0;
}

static int row_segments(int ty, int indicator, int dialogue, bool snapshot, bool ownOnly, Segment *segs)
{
    return row_segments_height(ty, indicator, dialogue, snapshot, ownOnly, 192, segs);
}

static int source_x(int y, int indicator, int x)
{
    Segment segments[8];
    int count = row_segments(y, indicator, 0, true, false, segments);
    for (int i = 0; i < count; i++) {
        Segment s = segments[i];
        if (x >= s.x0 && x < s.x1) {
            return s.fixed >= 0 ? s.fixed : x + s.off;
        }
    }
    return -1;
}

int main(void)
{
    Segment segments[8];
    assert(row_segments(178, NITRO_WIDE_INDICATOR_CONTINUE, 1, true, false, segments) == 3);
    assert(segments[1].x0 == 8 && segments[1].x1 == 304 && segments[1].fixed == SEG_DIALOGUE);
    assert(segments[1].off == 0 && segments[1].color == 26);
    assert(segments[2].x0 == 304 && segments[2].x0 + segments[2].off == 240);
    assert(row_segments(173, NITRO_WIDE_INDICATOR_CONTINUE, 2, true, false, segments) == 3);
    assert(segments[1].x1 == 312 && segments[1].off == 1);
    row_segments(178, NITRO_WIDE_INDICATOR_CONTINUE, 1, false, false, segments);
    assert(segments[1].fixed != SEG_DIALOGUE);
    row_segments(178, NITRO_WIDE_INDICATOR_CONTINUE, 1, true, true, segments);
    assert(segments[1].fixed != SEG_DIALOGUE);
    row_segments(184, NITRO_WIDE_INDICATOR_CONTINUE, 1, true, false, segments);
    assert(segments[1].fixed != SEG_DIALOGUE);

    /* A message collapsing to its two frame rows must not leave glyphs or
     * its continue/key cursor on the lower border. Exercise production runs. */
    for (int kind = NITRO_WIDE_INDICATOR_CONTINUE; kind <= NITRO_WIDE_INDICATOR_KEY_CURSOR; kind++) {
        int count = row_segments_height(152, kind, 1, true, false, 160, segments);
        for (int k = 0; k < count; k++) assert(segments[k].fixed != SEG_DIALOGUE);
        Segment plain[8];
        int ordinary = row_segments_height(152, 0, 1, true, false, 160, plain);
        assert(count == ordinary);
        for (int k = 0; k < count; k++) {
            assert(segments[k].x0 == plain[k].x0 && segments[k].x1 == plain[k].x1);
            assert(segments[k].off == plain[k].off && segments[k].fixed == plain[k].fixed);
        }
    }

    /* Both upper/lower frame edges keep each 16px tail notch aligned with
     * the near-plane geometry: canonical x + the 32px presentation origin.
     * This must not inherit the text interior's separate left translation. */
    for (int y = 144; y < 192; y++) {
        if (y >= 152 && y < 184) continue;
        for (int x = 8; x < 248; x++) assert(source_x(y, 0, 32 + x) == x);
        for (int x = 64; x < 80; x++) assert(source_x(y, 0, 32 + x) == x);
        for (int x = 176; x < 192; x++) assert(source_x(y, 0, 32 + x) == x);
        assert(source_x(y, 0, 177) == 145); /* no second notch at the old shifted location */
        assert(source_x(y, 0, 0) == 0 && source_x(y, 0, 319) == 255);
    }

    static NitroWideDialogue text = {.background = 15};
    int columns = NITRO_WIDE_DIALOGUE_WIDTH / 8;
    text.pixels[32 * (columns * 3 + columns - 1) + 4 * 7 + 3] = 0x95;
    assert(WideDialogueIndex(&text, NITRO_WIDE_DIALOGUE_WIDTH - 2, 31) == 5);
    assert(WideDialogueIndex(&text, NITRO_WIDE_DIALOGUE_WIDTH - 1, 31) == 9);
    assert(WideDialogueIndex(&text, NITRO_WIDE_DIALOGUE_WIDTH, 31) == 15);
    assert(row_segments(178, NITRO_WIDE_INDICATOR_KEY_CURSOR, 1, true, false, segments) == 3);
    assert(segments[1].x0 == 8 && segments[1].x1 == 301);
    assert(segments[1].x1 - segments[1].x0 >= NITRO_WIDE_DIALOGUE_WIDTH);
    assert(segments[2].x0 == 301 && segments[2].x0 + segments[2].off == 237);
    for (int x = 301; x <= 310; x++)
        assert(source_x(178, NITRO_WIDE_INDICATOR_KEY_CURSOR, x) == 237 + x - 301);

    for (int y = 174; y < 184; y++) {
        /* Existing 8px prompt stays proportional and directly inside the new frame. */
        for (int x = 304; x < 312; x++) {
            assert(source_x(y, NITRO_WIDE_INDICATOR_CONTINUE, x) == 240 + x - 304);
        }
        /* The old horizontal position uses the fill, not a second arrow. */
        assert(source_x(y, NITRO_WIDE_INDICATOR_CONTINUE, 244) == 239);
    }
    assert(source_x(173, NITRO_WIDE_INDICATOR_CONTINUE, 304) == 247);
    assert(source_x(184, NITRO_WIDE_INDICATOR_CONTINUE, 304) == 247);
    assert(source_x(178, 0, 304) == 247);
    assert(source_x(178, NITRO_WIDE_INDICATOR_CONTINUE, 319) == 255);
    assert(source_x(152, NITRO_WIDE_INDICATOR_TOP, 288) == 224);
    return 0;
}
