/* Isolated GPU compositor oracle. No ROM, game tick, gameplay override or save file is used. */
#include "port_pica.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <sys/stat.h>

int NitroPort_ComposeTestReadback(int screen, uint16_t *out, size_t pixels);
static FILE *report;
static uint16_t captured[400 * 240];

void NitroPort_Log(const char *format, ...)
{
    va_list args;
    if (!report) return;
    va_start(args, format);
    vfprintf(report, format, args);
    va_end(args);
    fputc('\n', report);
    fflush(report);
}

static uint16_t color_at(int x, int y, int width, int height, int gradient)
{
    static const uint16_t corners[] = {0x001f, 0x03e0, 0x7c00, 0x7fff};
    if (gradient) {
        unsigned value = (unsigned)x * 32u / (unsigned)width;
        return (uint16_t)(value | (value << 5) | (value << 10));
    }
    return corners[(y >= height / 2) * 2 + (x >= width / 2)];
}

static uint16_t brighten(uint16_t color, int mode, int factor)
{
    unsigned result = 0;
    for (int shift = 0; shift <= 10; shift += 5) {
        unsigned value = (color >> shift) & 31u;
        if (mode == 1) value += ((31u - value) * (unsigned)factor) >> 4;
        if (mode == 2) value -= (value * (unsigned)factor) >> 4;
        result |= value << shift;
    }
    return (uint16_t)result;
}

static int publish(int engine, int width, int gradient, int mode, int factor, unsigned stamp)
{
    ComposeLayers *layers = NitroPort_ComposeLayersOf(engine);
    layers->width = width;
    layers->height = 192;
    layers->gpuBg = layers->gpuSign = -1;
    layers->gpuObjCount = 0;
    layers->has3d = 0;
    layers->displayOff = 0;
    layers->masterBright = mode ? (mode << 14) | factor : 0;
    layers->stamp = stamp;
    for (int y = 0; y < 192; y++) {
        for (int x = 0; x < width; x++) {
            layers->under[y * width + x] = color_at(x, y, width, 192, gradient);
        }
    }
    return NitroPort_ComposePublish(engine, engine);
}

/* The DS's picture exactly; but a partial master brightness (factor 1-15) within 2 steps of 31 a channel: the
 * compositor blends it on the GPU in 8 bits a channel (and the upper screen drawn 2x2 and scaled down rounds
 * again), the DS works it out in 5 (docs/PIPELINE_PORT.md, stage B). */
static unsigned check(int screen, int gradient, int mode, int factor)
{
    int width = NitroPort_ComposeTestReadback(screen, captured, 400 * 240);
    int tolerance = mode != 0 && factor > 0 && factor < 16 ? 2 : 0;
    unsigned bad = 0, inexact = 0;
    int worst = 0;
    if (width != (screen ? 320 : 400)) {
        NitroPort_Log("oracle screen=%d missing_frame width=%d", screen, width);
        return 1;
    }
    for (int y = 0; y < 240; y++) {
        for (int x = 0; x < width; x++) {
            uint16_t got565 = captured[y * width + x];
            uint16_t got = (uint16_t)(((got565 >> 11) & 31) | (((got565 >> 6) & 31) << 5) |
                                      ((got565 & 31) << 10));
            uint16_t expected = brighten(color_at(x, y, width, 240, gradient), mode, factor);
            int off = 0;
            for (int shift = 0; shift <= 10; shift += 5) {
                int d = (int)((got >> shift) & 31u) - (int)((expected >> shift) & 31u);
                if (d < 0) d = -d;
                if (d > off) off = d;
            }
            if (off > worst) worst = off;
            if (off) inexact++;
            if (off > tolerance) {
                if (bad < 3) NitroPort_Log("mismatch screen=%d x=%d y=%d got=%04x expected=%04x", screen, x, y,
                                          (unsigned)got, (unsigned)expected);
                bad++;
            }
        }
    }
    NitroPort_Log("oracle screen=%d gradient=%d mode=%d factor=%d bad=%u/%u inexact=%u worst=%d tolerance=%d", screen,
                  gradient, mode, factor, bad, (unsigned)width * 240u, inexact, worst, tolerance);
    return bad;
}

int main(void)
{
    ComposeConfig config;
    unsigned bad = 0, frames = 0, cases = 0;
    int initialized = 0, renderer = 0;
    mkdir("sdmc:/3ds", 0777);
    mkdir("sdmc:/3ds/pokebw-3ds", 0777);
    mkdir("sdmc:/3ds/pokebw-3ds/resident-test", 0777);
    report = fopen("sdmc:/3ds/pokebw-3ds/resident-test/report.txt", "w");
    NitroPort_Log("build_id=%s", TEST_BUILD_ID);
    gfxInitDefault();
    gfxSet3D(false);
    osSetSpeedupEnable(true);
    if (!NitroPort_PicaInit()) goto done;
    renderer = 1;
    memset(&config, 0, sizeof(config));
    config.wide = 1;
    config.filter = COMPOSE_FILTER_NEAREST;
    if (!NitroPort_ComposeInit(&config)) goto done;
    initialized = 1;

    /* Reject invalid dimensions without pretending that a frame was published. */
    {
        ComposeLayers *layers = NitroPort_ComposeLayersOf(0);
        uint32_t before = NitroPort_ComposePublished(0);
        const int sizes[][2] = {{401, 192}, {256, 1 << 24}, {400, 2147483647}};
        for (size_t i = 0; i < sizeof(sizes) / sizeof(sizes[0]); ++i) {
            layers->width = sizes[i][0];
            layers->height = sizes[i][1];
            int result = NitroPort_ComposePublish(0, 0);
            int valid = result < 0 && NitroPort_ComposePublished(0) == before;
            NitroPort_Log("invalid_dimensions %dx%d result=%d passed=%d",
                          sizes[i][0], sizes[i][1], result, valid);
            bad += !valid;
        }
    }
    for (int test = 0; test < 9 && aptMainLoop(); test++) {
        int gradient = test != 0;
        int mode = test == 0 ? 0 : test <= 4 ? 1 : 2;
        const int factors[] = {1, 7, 8, 16};
        int factor = test == 0 ? 0 : factors[(test - 1) & 3];
        int top = publish(0, 320, gradient, mode, factor, frames + 1);
        int bottom = publish(1, 256, gradient, mode, factor, frames + 1);
        if (top <= 0 || bottom <= 0) {
            NitroPort_Log("publish_failed top=%d bottom=%d", top, bottom);
            bad++;
            break;
        }
        for (int tick = 0; tick < 12 && aptMainLoop(); tick++) {
            NitroPort_ComposeFrame(NULL, 0, 1, 0.0f, 1, 1, 0);
            gspWaitForVBlank();
            NitroPort_ComposeVBlank();
            frames++;
        }
        /* Diagnostic readback fences the GPU; allow the completed frame onto its LCD queue first. */
        (void)NitroPort_ComposeTestReadback(0, captured, 400 * 240);
        gspWaitForVBlank();
        NitroPort_ComposeVBlank();
        bad += check(0, gradient, mode, factor);
        bad += check(1, gradient, mode, factor);
        cases++;
    }
    NitroPort_ComposeLogPacing();
    NitroPort_Log("RESULT cases=%u frames=%u mismatches=%u passed=%d", cases, frames, bad, cases == 9 && bad == 0);
    while (aptMainLoop()) {
        hidScanInput();
        if (hidKeysDown() & KEY_START) break;
        gspWaitForVBlank();
        NitroPort_ComposeVBlank();
    }
done:
    if (!initialized) NitroPort_Log("RESULT init_failed=1 passed=0");
    if (initialized) NitroPort_ComposeExit();
    if (renderer) NitroPort_PicaExit();
    gfxExit();
    if (report) fclose(report);
    return initialized && cases == 9 && bad == 0 ? 0 : 1;
}
