/*
 * Compact pure-C QR Code encoder (ISO/IEC 18004, Versions 1..4, Byte Mode, ECC-L).
 *
 * Covers up to 78 ASCII bytes (more than enough for LAN URLs such as
 * "http://192.168.100.254:8765" or "http://pokebw.local:8765"), with zero
 * dynamic allocations so it can be called directly from the C-Gear UI.
 */

#include <stdint.h>
#include <string.h>

#include <nitro_port_livesync.h>

typedef struct QrVerSpec {
    uint8_t version;
    uint8_t size;
    uint8_t dataCodewords;
    uint8_t eccCodewords;
    uint8_t alignPos; /* 0 for version 1 */
} QrVerSpec;

static const QrVerSpec kQrSpecs[4] = {
    { 1, 21, 19,  7,  0 }, /* max 17 byte-mode chars */
    { 2, 25, 34, 10, 18 }, /* max 32 byte-mode chars */
    { 3, 29, 55, 15, 22 }, /* max 53 byte-mode chars */
    { 4, 33, 80, 20, 26 }, /* max 78 byte-mode chars */
};

/* Precomputed 15-bit format strings for ECC level L (01) and masks 0..7
 * (BCH(15,5) masked with 0x5412, MSB first). */
static const uint16_t kFormatBitsL[8] = {
    0x77C4u, 0x72F3u, 0x7DAAu, 0x789Du,
    0x662Fu, 0x6318u, 0x6C41u, 0x6976u
};

static uint8_t gf_mul(uint8_t a, uint8_t b)
{
    uint8_t r = 0;
    int i;

    for (i = 0; i < 8; i++) {
        if (b & 1u) {
            r ^= a;
        }
        if (a & 0x80u) {
            a = (uint8_t)((a << 1) ^ 0x1Du);
        } else {
            a = (uint8_t)(a << 1);
        }
        b >>= 1;
    }
    return r;
}

static void rs_compute(const uint8_t *data, size_t dataLen, uint8_t *ecc, size_t eccLen)
{
    uint8_t gen[21];
    uint8_t root = 1;
    size_t i, j;

    memset(gen, 0, sizeof(gen));
    gen[eccLen - 1] = 1;
    for (i = 0; i < eccLen; i++) {
        for (j = 0; j < eccLen; j++) {
            gen[j] = gf_mul(gen[j], root);
            if (j + 1 < eccLen) {
                gen[j] ^= gen[j + 1];
            }
        }
        root = gf_mul(root, 2u);
    }

    memset(ecc, 0, eccLen);
    for (i = 0; i < dataLen; i++) {
        uint8_t factor = data[i] ^ ecc[0];
        memmove(ecc, ecc + 1, eccLen - 1);
        ecc[eccLen - 1] = 0;
        for (j = 0; j < eccLen; j++) {
            ecc[j] ^= gf_mul(gen[j], factor);
        }
    }
}

static void qr_set_func(uint8_t *grid, uint8_t *isFunc, int size, int x, int y, uint8_t dark)
{
    if (x >= 0 && x < size && y >= 0 && y < size) {
        grid[y * size + x] = dark;
        isFunc[y * size + x] = 1;
    }
}

static void qr_draw_finder(uint8_t *grid, uint8_t *isFunc, int size, int cx, int cy)
{
    int dy, dx;

    for (dy = -4; dy <= 4; dy++) {
        for (dx = -4; dx <= 4; dx++) {
            int adx = dx < 0 ? -dx : dx;
            int ady = dy < 0 ? -dy : dy;
            int dist = adx > ady ? adx : ady;
            uint8_t dark = (dist != 2 && dist != 4) ? 1u : 0u;
            qr_set_func(grid, isFunc, size, cx + dx, cy + dy, dark);
        }
    }
}

static void qr_draw_align(uint8_t *grid, uint8_t *isFunc, int size, int cx, int cy)
{
    int dy, dx;

    for (dy = -2; dy <= 2; dy++) {
        for (dx = -2; dx <= 2; dx++) {
            int adx = dx < 0 ? -dx : dx;
            int ady = dy < 0 ? -dy : dy;
            int dist = adx > ady ? adx : ady;
            uint8_t dark = (dist != 1) ? 1u : 0u;
            qr_set_func(grid, isFunc, size, cx + dx, cy + dy, dark);
        }
    }
}

static void qr_draw_format(uint8_t *grid, uint8_t *isFunc, int size, int mask)
{
    uint16_t bits = kFormatBitsL[mask & 7];
    int i;

    /* Copy 1 (top-left): bits 14..7 along row 8 (left->right), bits 6..0 along col 8 (bottom->top) */
    for (i = 0; i <= 5; i++) {
        qr_set_func(grid, isFunc, size, i, 8, (uint8_t)((bits >> (14 - i)) & 1u));
    }
    qr_set_func(grid, isFunc, size, 7, 8, (uint8_t)((bits >> 8) & 1u));
    qr_set_func(grid, isFunc, size, 8, 8, (uint8_t)((bits >> 7) & 1u));
    qr_set_func(grid, isFunc, size, 8, 7, (uint8_t)((bits >> 6) & 1u));
    for (i = 0; i <= 5; i++) {
        qr_set_func(grid, isFunc, size, 8, 5 - i, (uint8_t)((bits >> (5 - i)) & 1u));
    }

    /* Copy 2: bits 14..8 along col 8 bottom-left (bottom->top), bits 7..0 along row 8 top-right (left->right) */
    for (i = 0; i < 7; i++) {
        qr_set_func(grid, isFunc, size, 8, size - 1 - i, (uint8_t)((bits >> (14 - i)) & 1u));
    }
    qr_set_func(grid, isFunc, size, 8, size - 8, 1u); /* dark module */
    for (i = 0; i < 8; i++) {
        qr_set_func(grid, isFunc, size, size - 8 + i, 8, (uint8_t)((bits >> (7 - i)) & 1u));
    }
}

static int qr_mask_bit(int mask, int x, int y)
{
    switch (mask) {
    case 0: return ((x + y) % 2) == 0;
    case 1: return (y % 2) == 0;
    case 2: return (x % 3) == 0;
    case 3: return ((x + y) % 3) == 0;
    case 4: return (((y / 2) + (x / 3)) % 2) == 0;
    case 5: return (((x * y) % 2) + ((x * y) % 3)) == 0;
    case 6: return ((((x * y) % 2) + ((x * y) % 3)) % 2) == 0;
    default: return ((((x + y) % 2) + ((x * y) % 3)) % 2) == 0;
    }
}

static int qr_penalty(const uint8_t *grid, int size)
{
    int score = 0;
    int x, y, dark = 0;

    /* Rule 1: runs of 5+ identical modules in rows and columns */
    for (y = 0; y < size; y++) {
        int run = 1;
        uint8_t prev = grid[y * size];
        for (x = 1; x < size; x++) {
            uint8_t cur = grid[y * size + x];
            if (cur == prev) {
                run++;
            } else {
                if (run >= 5) {
                    score += 3 + (run - 5);
                }
                prev = cur;
                run = 1;
            }
        }
        if (run >= 5) {
            score += 3 + (run - 5);
        }
    }
    for (x = 0; x < size; x++) {
        int run = 1;
        uint8_t prev = grid[x];
        for (y = 1; y < size; y++) {
            uint8_t cur = grid[y * size + x];
            if (cur == prev) {
                run++;
            } else {
                if (run >= 5) {
                    score += 3 + (run - 5);
                }
                prev = cur;
                run = 1;
            }
        }
        if (run >= 5) {
            score += 3 + (run - 5);
        }
    }

    /* Rule 2: 2x2 blocks of same color */
    for (y = 0; y + 1 < size; y++) {
        for (x = 0; x + 1 < size; x++) {
            uint8_t c = grid[y * size + x];
            if (c == grid[y * size + x + 1] && c == grid[(y + 1) * size + x] &&
                c == grid[(y + 1) * size + x + 1]) {
                score += 3;
            }
        }
    }

    /* Rule 4: dark module balance */
    for (y = 0; y < size * size; y++) {
        dark += grid[y] ? 1 : 0;
    }
    {
        int total = size * size;
        int pct = (dark * 100) / total;
        int diff = pct > 50 ? pct - 50 : 50 - pct;
        score += (diff / 5) * 10;
    }
    return score;
}

int NitroPort_LiveSyncEncodeQR(const char *text, uint8_t *outModules, int maxModules)
{
    const QrVerSpec *spec = NULL;
    uint8_t codewords[100];
    uint8_t baseGrid[NITRO_LIVESYNC_QR_MAX_SIZE * NITRO_LIVESYNC_QR_MAX_SIZE];
    uint8_t isFunc[NITRO_LIVESYNC_QR_MAX_SIZE * NITRO_LIVESYNC_QR_MAX_SIZE];
    uint8_t trial[NITRO_LIVESYNC_QR_MAX_SIZE * NITRO_LIVESYNC_QR_MAX_SIZE];
    size_t textLen, bitPos = 0, i;
    int size, v, right, upward, bestMask = 0, bestPenalty = 0x7FFFFFFF;

    if (text == NULL || outModules == NULL) {
        return 0;
    }
    textLen = strlen(text);
    for (v = 0; v < 4; v++) {
        if (textLen + 2 <= kQrSpecs[v].dataCodewords) {
            spec = &kQrSpecs[v];
            break;
        }
    }
    if (spec == NULL) {
        return 0;
    }
    size = spec->size;
    if (maxModules < size * size) {
        return 0;
    }

    /* Build byte-mode data stream: mode=0100 (4 bits), count (8 bits), bytes, terminator + pad */
    memset(codewords, 0, sizeof(codewords));
    {
        /* Helper macro to append bits MSB-first */
        size_t totalDataBits = (size_t)spec->dataCodewords * 8u;
        uint32_t header = (0x4u << 8) | ((uint32_t)textLen & 0xFFu);
        int b;

        for (b = 11; b >= 0; b--) {
            if ((header >> b) & 1u) {
                codewords[bitPos >> 3] |= (uint8_t)(1u << (7u - (bitPos & 7u)));
            }
            bitPos++;
        }
        for (i = 0; i < textLen; i++) {
            uint8_t ch = (uint8_t)text[i];
            for (b = 7; b >= 0; b--) {
                if ((ch >> b) & 1u) {
                    codewords[bitPos >> 3] |= (uint8_t)(1u << (7u - (bitPos & 7u)));
                }
                bitPos++;
            }
        }
        /* Up to 4 zero terminator bits + pad to byte boundary */
        for (b = 0; b < 4 && bitPos < totalDataBits; b++) {
            bitPos++;
        }
        while ((bitPos & 7u) != 0 && bitPos < totalDataBits) {
            bitPos++;
        }
        {
            static const uint8_t kPad[2] = { 0xECu, 0x11u };
            size_t bytePos = bitPos >> 3;
            size_t p = 0;
            while (bytePos < spec->dataCodewords) {
                codewords[bytePos++] = kPad[p++ & 1u];
            }
        }
    }

    rs_compute(codewords, spec->dataCodewords, codewords + spec->dataCodewords, spec->eccCodewords);

    /* Draw fixed function patterns */
    memset(baseGrid, 0, (size_t)(size * size));
    memset(isFunc, 0, (size_t)(size * size));

    for (v = 0; v < size; v++) {
        qr_set_func(baseGrid, isFunc, size, 6, v, (uint8_t)((v & 1) == 0));
        qr_set_func(baseGrid, isFunc, size, v, 6, (uint8_t)((v & 1) == 0));
    }
    qr_draw_finder(baseGrid, isFunc, size, 3, 3);
    qr_draw_finder(baseGrid, isFunc, size, size - 4, 3);
    qr_draw_finder(baseGrid, isFunc, size, 3, size - 4);
    if (spec->alignPos != 0) {
        qr_draw_align(baseGrid, isFunc, size, spec->alignPos, spec->alignPos);
    }
    /* Reserve format areas before placing data bits */
    qr_draw_format(baseGrid, isFunc, size, 0);

    /* Place data + ECC bits in standard upward/downward 2-column zigzag */
    {
        size_t totalBits = (size_t)(spec->dataCodewords + spec->eccCodewords) * 8u;
        size_t bitIdx = 0;

        upward = 1;
        for (right = size - 1; right >= 1; right -= 2) {
            int vert;

            if (right == 6) {
                right = 5;
            }
            for (vert = 0; vert < size; vert++) {
                int y = upward ? (size - 1 - vert) : vert;
                int j;

                for (j = 0; j < 2; j++) {
                    int x = right - j;
                    if (!isFunc[y * size + x]) {
                        uint8_t dark = 0;
                        if (bitIdx < totalBits) {
                            dark = (uint8_t)((codewords[bitIdx >> 3] >> (7u - (bitIdx & 7u))) & 1u);
                            bitIdx++;
                        }
                        baseGrid[y * size + x] = dark;
                    }
                }
            }
            upward = !upward;
        }
    }

    /* Evaluate all 8 mask patterns and choose lowest penalty */
    for (v = 0; v < 8; v++) {
        int x, y, pen;

        memcpy(trial, baseGrid, (size_t)(size * size));
        for (y = 0; y < size; y++) {
            for (x = 0; x < size; x++) {
                if (!isFunc[y * size + x] && qr_mask_bit(v, x, y)) {
                    trial[y * size + x] ^= 1u;
                }
            }
        }
        qr_draw_format(trial, isFunc, size, v);
        pen = qr_penalty(trial, size);
        if (pen < bestPenalty) {
            bestPenalty = pen;
            bestMask = v;
            memcpy(outModules, trial, (size_t)(size * size));
        }
    }

    (void)bestMask;
    return size;
}
