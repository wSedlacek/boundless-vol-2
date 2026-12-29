/* Native 60 fps 400x240 HD FMV player for pokebw-3ds (resident pipeline).
 *
 * Decodes MPEG-1 video elementary streams (.m1v, I/P-only, BT.601 TV range)
 * on Core 3 (New 3DS) using pl_mpeg and converts YUV420P directly into
 * 8x8 Morton-tiled GPU_RGB565 PICA200 textures via L1-resident LUTs.
 *
 * Compiled with -fshort-enums -O3 so pl_mpeg's IDCT / motion compensation
 * and Morton YUV->RGB565 tiling run at full speed (~5 ms/frame total on
 * New 3DS Core 3, zero Y2R DMA/FIFO hardware quirks).
 */

#include <3ds.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define PL_MPEG_IMPLEMENTATION
#define PLM_BUFFER_DEFAULT_SIZE (64 * 1024)
#include "pl_mpeg.h"

#include "nitro_port_fmv.h"

void NitroPort_Log(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
extern uint64_t NitroPort_HeapFree(void);
extern int NitroPort_ComposeGpuBusy(void);

enum {
    FMV_TEX_W = 512,
    FMV_TEX_H = 256,
    FMV_TEX_BYTES = FMV_TEX_W * FMV_TEX_H * 2,
    FMV_RING_SLOTS = 10,
    FMV_MAX_QUEUED = FMV_RING_SLOTS - 3, /* keep 3 most-recent frames immutable for async PICA200 */
    FMV_PREBUFFER_FRAMES = 6,
    FMV_RAM_RESERVE = 12 * 1024 * 1024,
    FMV_THREAD_STACK = 64 * 1024,
};

typedef struct {
    void *texData;      /* 512x256 GPU_RGB565 Morton-tiled linear buffer */
    uint32_t frameIdx;
} FmvSlot;

static LightLock sLock;
static LightEvent sSlotFreeEv;
static LightEvent sFrameReadyEv;
static int sLockInit;

static volatile int sPrepared;
static volatile int sActive;
static volatile int sPlaying;
static volatile int sDecodeStop;
static volatile int sDecodeEof;
static volatile int sSuspended;
static int sDemoId = -1;

static int sVidW;
static int sVidH;
static uint32_t sFpsNum = 60;
static uint32_t sFpsDen = 1;

static FmvSlot sSlots[FMV_RING_SLOTS];

static uint8_t *sFileMem;
static FILE *sFileHandle;
static plm_buffer_t *sPlmBuf;
static plm_video_t *sPlmVid;
static Thread sDecodeThread;

/* Ring queue indices (protected by sLock):
 * - sQueueRead: next slot to display
 * - sQueueWrite: next slot decoder writes
 * - sQueuedCount: number of decoded unread slots
 * - sDispSlot: currently shown slot (-1 if none)
 * - sPrevSlot: previously shown slot (-1 if none, still potentially read by PICA200) */
static int sQueueRead;
static int sQueueWrite;
static int sQueuedCount;
static int sDispSlot = -1;
static int sPrevSlot = -1;
static uint32_t sSerial;
static uint32_t sDecodedFrames;
static uint32_t sShownFrameIdx;
static uint32_t sUnderruns;

/* Wall-clock pacing */
static u64 sStartTick;
static u64 sPauseStartTick;
static u64 sPausedTicks;

/* Telemetry */
static u64 sDecodeTicksTotal;
static u64 sDecodeTicksMax;
static u64 sConvTicksTotal;

/* L1-resident BT.601 TV-range YUV420P -> RGB565 LUTs (8.5 KB total). */
static int16_t sYlut[256];
static int16_t sVtoR[256];
static int16_t sUtoG[256];
static int16_t sVtoG[256];
static int16_t sUtoB[256];
static uint16_t sClipR5[1024];
static uint16_t sClipG6[1024];
static uint16_t sClipB5[1024];
static int sLutInit;

static void ensure_sync_init(void)
{
    if (!sLockInit) {
        LightLock_Init(&sLock);
        LightEvent_Init(&sSlotFreeEv, RESET_ONESHOT);
        LightEvent_Init(&sFrameReadyEv, RESET_ONESHOT);
        sLockInit = 1;
    }
    if (!sLutInit) {
        int i;
        for (i = 0; i < 256; i++) {
            int c = i - 16;
            int d = i - 128;
            sYlut[i] = (int16_t)(((298 * c + 128) >> 8) + 300);
            sVtoR[i] = (int16_t)((409 * d) >> 8);
            sUtoG[i] = (int16_t)((-100 * d) >> 8);
            sVtoG[i] = (int16_t)((-208 * d) >> 8);
            sUtoB[i] = (int16_t)((516 * d) >> 8);
        }
        for (i = 0; i < 1024; i++) {
            int v = i - 300;
            if (v < 0) v = 0;
            else if (v > 255) v = 255;
            sClipR5[i] = (uint16_t)((v >> 3) << 11);
            sClipG6[i] = (uint16_t)((v >> 2) << 5);
            sClipB5[i] = (uint16_t)(v >> 3);
        }
        sLutInit = 1;
    }
}

/* Convert a 400x240 (multiple of 8x8) YUV420P frame directly into an 8x8
 * Morton-tiled 512x256 GPU_RGB565 PICA200 texture. In PICA200 Morton order,
 * every 2x2 chroma block maps to 4 contiguous uint16_t pixels (2 uint32_t
 * stores), so this runs in ~1.8 ms/frame on New 3DS Core 3 with zero hardware
 * Y2R DMA/FIFO issues. */
static int yuv_to_morton_rgb565(const plm_frame_t *frame, void *dstTex)
{
    static const uint8_t kBlkOff32[4][4] = {
        {  0,  2,  8, 10 },
        {  4,  6, 12, 14 },
        { 16, 18, 24, 26 },
        { 20, 22, 28, 30 },
    };
    const int w = (int)frame->width;
    const int h = (int)frame->height;
    const int yStride = (int)frame->y.width;
    const int cStride = (int)frame->cb.width;
    const uint8_t *yBase = frame->y.data;
    const uint8_t *uBase = frame->cb.data;
    const uint8_t *vBase = frame->cr.data;
    const int tilesX = w >> 3;
    const int tilesY = h >> 3;
    const int texTilesX = FMV_TEX_W >> 3;
    uint32_t *dst32 = (uint32_t *)dstTex;
    int tx, ty;
    u64 t0 = svcGetSystemTick();

    if (w <= 0 || h <= 0 || (w & 7) != 0 || (h & 7) != 0 || w > FMV_TEX_W || h > FMV_TEX_H) {
        return 0;
    }

    for (ty = 0; ty < tilesY; ty++) {
        uint32_t *rowTile = dst32 + (size_t)ty * (size_t)texTilesX * 32u;
        const uint8_t *yTileRow = yBase + (size_t)(ty << 3) * (size_t)yStride;
        const uint8_t *uTileRow = uBase + (size_t)(ty << 2) * (size_t)cStride;
        const uint8_t *vTileRow = vBase + (size_t)(ty << 2) * (size_t)cStride;

        for (tx = 0; tx < tilesX; tx++) {
            uint32_t *tile = rowTile + (size_t)tx * 32u;
            const uint8_t *yp = yTileRow + (tx << 3);
            const uint8_t *up = uTileRow + (tx << 2);
            const uint8_t *vp = vTileRow + (tx << 2);
            int by;

            for (by = 0; by < 4; by++) {
                const uint8_t *y0 = yp + (size_t)(by << 1) * (size_t)yStride;
                const uint8_t *y1 = y0 + yStride;
                const uint8_t *ur = up + (size_t)by * (size_t)cStride;
                const uint8_t *vr = vp + (size_t)by * (size_t)cStride;
                const uint8_t *offs = kBlkOff32[by];
                int bx;

                for (bx = 0; bx < 4; bx++) {
                    int u = ur[bx];
                    int v = vr[bx];
                    int rv = sVtoR[v];
                    int guv = sUtoG[u] + sVtoG[v];
                    int bu = sUtoB[u];
                    int yy00 = sYlut[y0[bx * 2]];
                    int yy01 = sYlut[y0[bx * 2 + 1]];
                    int yy10 = sYlut[y1[bx * 2]];
                    int yy11 = sYlut[y1[bx * 2 + 1]];
                    uint32_t p00 = (uint32_t)(sClipR5[yy00 + rv] | sClipG6[yy00 + guv] | sClipB5[yy00 + bu]);
                    uint32_t p01 = (uint32_t)(sClipR5[yy01 + rv] | sClipG6[yy01 + guv] | sClipB5[yy01 + bu]);
                    uint32_t p10 = (uint32_t)(sClipR5[yy10 + rv] | sClipG6[yy10 + guv] | sClipB5[yy10 + bu]);
                    uint32_t p11 = (uint32_t)(sClipR5[yy11 + rv] | sClipG6[yy11 + guv] | sClipB5[yy11 + bu]);
                    uint32_t off = offs[bx];
                    tile[off]     = p00 | (p01 << 16);
                    tile[off + 1] = p10 | (p11 << 16);
                }
            }
        }
    }

    GSPGPU_FlushDataCache(dstTex, (u32)(FMV_TEX_W * h * 2));
    sConvTicksTotal += svcGetSystemTick() - t0;
    return 1;
}

static void fmv_decode_thread(void *unused)
{
    (void)unused;
    while (!__atomic_load_n(&sDecodeStop, __ATOMIC_ACQUIRE)) {
        int slot;
        plm_frame_t *frame;
        u64 t0, dt;

        /* Wait until a ring slot is free (keeping displayed + prevDisplayed safe). */
        for (;;) {
            int full;
            if (__atomic_load_n(&sDecodeStop, __ATOMIC_ACQUIRE)) {
                return;
            }
            if (__atomic_load_n(&sSuspended, __ATOMIC_ACQUIRE)) {
                svcSleepThread(5000000LL);
                continue;
            }
            LightLock_Lock(&sLock);
            full = (sQueuedCount >= FMV_MAX_QUEUED);
            slot = sQueueWrite;
            LightLock_Unlock(&sLock);
            if (!full) {
                break;
            }
            LightEvent_WaitTimeout(&sSlotFreeEv, 10000000LL);
        }

        t0 = svcGetSystemTick();
        frame = plm_video_decode(sPlmVid);
        dt = svcGetSystemTick() - t0;

        if (frame == NULL) {
            LightLock_Lock(&sLock);
            __atomic_store_n(&sDecodeEof, 1, __ATOMIC_RELEASE);
            LightLock_Unlock(&sLock);
            LightEvent_Signal(&sFrameReadyEv);
            return;
        }

        sDecodeTicksTotal += dt;
        if (dt > sDecodeTicksMax) {
            sDecodeTicksMax = dt;
        }

        /* Wait if APT suspended right while we were decoding. */
        while (__atomic_load_n(&sSuspended, __ATOMIC_ACQUIRE)) {
            if (__atomic_load_n(&sDecodeStop, __ATOMIC_ACQUIRE)) {
                return;
            }
            svcSleepThread(5000000LL);
        }

        if (!yuv_to_morton_rgb565(frame, sSlots[slot].texData)) {
            NitroPort_Log("[fmv] RGB565 Morton conversion failed on frame %lu", (unsigned long)sDecodedFrames);
            __atomic_store_n(&sDecodeEof, 1, __ATOMIC_RELEASE);
            LightEvent_Signal(&sFrameReadyEv);
            return;
        }

        LightLock_Lock(&sLock);
        sSlots[slot].frameIdx = sDecodedFrames++;
        sQueueWrite = (sQueueWrite + 1) % FMV_RING_SLOTS;
        sQueuedCount++;
        LightLock_Unlock(&sLock);
        LightEvent_Signal(&sFrameReadyEv);
    }
}

static FILE *open_fmv_file(int demoId, char *pathOut, size_t pathCap, size_t *sizeOut)
{
    const char *primary = "opening.m1v";
    const char *fallback = NULL;
    const char *dataDir = NitroPort_DataDir();
    char candidates[4][256];
    int i, count = 0;

    if (demoId == NITRO_FMV_DEMO_GFLOGO) {
        primary = "gflogo.m1v";
    } else if (demoId == NITRO_FMV_DEMO_OPENING_W2) {
        primary = "opening_w2.m1v";
        fallback = "opening.m1v";
    } else if (demoId == NITRO_FMV_DEMO_OPENING_BW1) {
        primary = "opening_bw1.m1v";
        fallback = "opening.m1v";
    }

    snprintf(candidates[count++], sizeof(candidates[0]), "romfs:/fmv/%s", primary);
    if (dataDir != NULL && dataDir[0] != '\0') {
        snprintf(candidates[count++], sizeof(candidates[0]), "%.200s/fmv/%s", dataDir, primary);
    }
    if (fallback != NULL) {
        snprintf(candidates[count++], sizeof(candidates[0]), "romfs:/fmv/%s", fallback);
        if (dataDir != NULL && dataDir[0] != '\0') {
            snprintf(candidates[count++], sizeof(candidates[0]), "%.200s/fmv/%s", dataDir, fallback);
        }
    }

    for (i = 0; i < count; i++) {
        FILE *fh = fopen(candidates[i], "rb");
        if (fh != NULL) {
            long sz;
            fseek(fh, 0, SEEK_END);
            sz = ftell(fh);
            fseek(fh, 0, SEEK_SET);
            if (sz >= 64) {
                size_t len = strlen(candidates[i]);
                if (len >= pathCap) {
                    len = pathCap - 1u;
                }
                memcpy(pathOut, candidates[i], len);
                pathOut[len] = '\0';
                *sizeOut = (size_t)sz;
                return fh;
            }
            fclose(fh);
        }
    }
    return NULL;
}

static void fmv_cleanup_locked_stopped(void)
{
    int i;

    if (sDecodeThread != NULL) {
        __atomic_store_n(&sDecodeStop, 1, __ATOMIC_RELEASE);
        LightEvent_Signal(&sSlotFreeEv);
        threadJoin(sDecodeThread, U64_MAX);
        threadFree(sDecodeThread);
        sDecodeThread = NULL;
    }
    if (sPlmVid != NULL) {
        plm_video_destroy(sPlmVid);
        sPlmVid = NULL;
        sPlmBuf = NULL; /* owned & destroyed by sPlmVid */
    } else if (sPlmBuf != NULL) {
        plm_buffer_destroy(sPlmBuf);
        sPlmBuf = NULL;
    }
    if (sFileHandle != NULL) {
        /* If plm_buffer owned the handle, sFileHandle was cleared when handing off. */
        fclose(sFileHandle);
        sFileHandle = NULL;
    }
    if (sFileMem != NULL) {
        free(sFileMem);
        sFileMem = NULL;
    }
    for (i = 0; i < FMV_RING_SLOTS; i++) {
        if (sSlots[i].texData != NULL) {
            linearFree(sSlots[i].texData);
            sSlots[i].texData = NULL;
        }
    }
    sPrepared = 0;
    sPlaying = 0;
    sDecodeStop = 0;
    sDecodeEof = 0;
    sQueueRead = 0;
    sQueueWrite = 0;
    sQueuedCount = 0;
    sDispSlot = -1;
    sPrevSlot = -1;
    sDemoId = -1;
}

int NitroPort_FmvPrepare(int demoId)
{
    char path[256];
    size_t fileSize = 0;
    FILE *fh;
    int i, core;
    s32 prio = 0x28;
    bool isNew3ds = false;
    u64 t0, preWait0;
    int loadedRam = 0;

    ensure_sync_init();

    if (sPrepared && sDemoId == demoId) {
        return 1;
    }
    if (sPrepared || sActive) {
        NitroPort_FmvStop();
    }

    t0 = svcGetSystemTick();
    fh = open_fmv_file(demoId, path, sizeof(path), &fileSize);
    if (fh == NULL) {
        return 0;
    }

    /* Stream in 64 KB chunks on Core 3 (fast <100 ms startup, zero 9 MB spike)
     * unless small enough (<= 2 MB) to preload instantaneously into RAM. */
    if (fileSize <= 2u * 1024u * 1024u &&
        NitroPort_HeapFree() >= (uint64_t)fileSize + (uint64_t)FMV_RAM_RESERVE) {
        sFileMem = (uint8_t *)malloc(fileSize);
        if (sFileMem != NULL) {
            if (fread(sFileMem, 1, fileSize, fh) == fileSize) {
                fclose(fh);
                fh = NULL;
                loadedRam = 1;
                sPlmBuf = plm_buffer_create_with_memory(sFileMem, fileSize, 0);
            } else {
                free(sFileMem);
                sFileMem = NULL;
                fseek(fh, 0, SEEK_SET);
            }
        }
    }
    if (sPlmBuf == NULL) {
        sFileHandle = fh;
        sPlmBuf = plm_buffer_create_with_file(fh, 1);
        if (sPlmBuf != NULL) {
            sFileHandle = NULL; /* pl_mpeg now owns fh */
        }
    }
    if (sPlmBuf == NULL) {
        goto fail;
    }

    sPlmVid = plm_video_create_with_buffer(sPlmBuf, 1);
    if (sPlmVid == NULL || !plm_video_has_header(sPlmVid)) {
        NitroPort_Log("[fmv] invalid MPEG-1 header in %s", path);
        goto fail;
    }
    plm_video_set_no_delay(sPlmVid, 1);

    sVidW = plm_video_get_width(sPlmVid);
    sVidH = plm_video_get_height(sPlmVid);
    if (sVidW <= 0 || sVidH <= 0 || sVidW > FMV_TEX_W || sVidH > FMV_TEX_H ||
        (sVidW & 7) != 0 || (sVidH & 7) != 0) {
        NitroPort_Log("[fmv] unsupported dimensions %dx%d in %s", sVidW, sVidH, path);
        goto fail;
    }
    {
        double fps = plm_video_get_framerate(sPlmVid);
        if (fps > 59.0 && fps < 61.0) {
            sFpsNum = 60;
            sFpsDen = 1;
        } else if (fps > 29.0 && fps < 31.0) {
            sFpsNum = 30;
            sFpsDen = 1;
        } else if (fps > 1.0 && fps <= 60.0) {
            sFpsNum = (uint32_t)(fps * 1000.0 + 0.5);
            sFpsDen = 1000;
        } else {
            sFpsNum = 60;
            sFpsDen = 1;
        }
    }

    for (i = 0; i < FMV_RING_SLOTS; i++) {
        sSlots[i].texData = linearAlloc(FMV_TEX_BYTES);
        if (sSlots[i].texData == NULL) {
            NitroPort_Log("[fmv] linearAlloc failed for texture slot %d", i);
            goto fail;
        }
        memset(sSlots[i].texData, 0, FMV_TEX_BYTES);
        GSPGPU_FlushDataCache(sSlots[i].texData, FMV_TEX_BYTES);
        sSlots[i].frameIdx = 0;
    }

    sQueueRead = 0;
    sQueueWrite = 0;
    sQueuedCount = 0;
    sDispSlot = -1;
    sPrevSlot = -1;
    sDecodedFrames = 0;
    sShownFrameIdx = 0;
    sUnderruns = 0;
    sDecodeStop = 0;
    sDecodeEof = 0;
    sDecodeTicksTotal = 0;
    sDecodeTicksMax = 0;
    sConvTicksTotal = 0;
    sPausedTicks = 0;
    sPauseStartTick = 0;
    sDemoId = demoId;

    /* Run decode thread on dedicated Core 3 on New 3DS (100% idle during FMV),
     * falling back to Core 0 on Old 3DS. */
    APT_CheckNew3DS(&isNew3ds);
    svcGetThreadPriority(&prio, CUR_THREAD_HANDLE);
    core = isNew3ds ? 3 : 0;
    sDecodeThread = threadCreate(fmv_decode_thread, NULL, FMV_THREAD_STACK,
                                 isNew3ds ? 0x20 : (prio + 2), core, false);
    if (sDecodeThread == NULL && core == 3) {
        core = 0;
        sDecodeThread = threadCreate(fmv_decode_thread, NULL, FMV_THREAD_STACK, prio + 2, 0, false);
    }
    if (sDecodeThread == NULL) {
        NitroPort_Log("[fmv] threadCreate failed");
        goto fail;
    }

    /* Pre-fill ring buffer BEFORE BGM starts so Frame 0 hits at 0.0 ms latency. */
    preWait0 = svcGetSystemTick();
    while (svcGetSystemTick() - preWait0 < (u64)SYSCLOCK_ARM11) {
        int q, eof;
        LightLock_Lock(&sLock);
        q = sQueuedCount;
        eof = __atomic_load_n(&sDecodeEof, __ATOMIC_ACQUIRE);
        LightLock_Unlock(&sLock);
        if (q >= FMV_PREBUFFER_FRAMES || eof) {
            break;
        }
        LightEvent_WaitTimeout(&sFrameReadyEv, 10000000LL);
    }

    sPrepared = 1;
    NitroPort_Log("[fmv] prepared %s (%dx%d @ %lu/%lu fps, %.2f MB %s, core %d, prebuf %d in %.0f ms)",
                  path, sVidW, sVidH, (unsigned long)sFpsNum, (unsigned long)sFpsDen,
                  (double)fileSize / (1024.0 * 1024.0), loadedRam ? "RAM" : "stream",
                  core, sQueuedCount,
                  (double)(svcGetSystemTick() - t0) * 1000.0 / (double)SYSCLOCK_ARM11);
    return 1;

fail:
    fmv_cleanup_locked_stopped();
    return 0;
}

int NitroPort_FmvStart(int demoId)
{
    int haveFrame = 0;

    if (!sPrepared || sDemoId != demoId) {
        if (!NitroPort_FmvPrepare(demoId)) {
            return 0;
        }
    }

    LightLock_Lock(&sLock);
    if (sQueuedCount > 0) {
        sDispSlot = sQueueRead;
        sQueueRead = (sQueueRead + 1) % FMV_RING_SLOTS;
        sQueuedCount--;
        sShownFrameIdx = sSlots[sDispSlot].frameIdx;
        sSerial++;
        if (sSerial == 0) {
            sSerial = 1;
        }
        haveFrame = 1;
    }
    sStartTick = svcGetSystemTick();
    sPausedTicks = 0;
    sPauseStartTick = 0;
    __atomic_store_n(&sActive, 1, __ATOMIC_RELEASE);
    __atomic_store_n(&sPlaying, 1, __ATOMIC_RELEASE);
    LightLock_Unlock(&sLock);

    if (haveFrame) {
        LightEvent_Signal(&sSlotFreeEv);
        NitroPort_WakeGpu();
    }
    return 1;
}

int NitroPort_FmvActive(void)
{
    return __atomic_load_n(&sActive, __ATOMIC_ACQUIRE);
}

int NitroPort_FmvStep(void)
{
    u64 now, elapsed;
    int64_t wallQ8, nextQ8;
    uint32_t targetFrame;
    int advanced = 0;
    int done = 0;

    if (!__atomic_load_n(&sPlaying, __ATOMIC_ACQUIRE)) {
        return 0;
    }
    if (__atomic_load_n(&sSuspended, __ATOMIC_ACQUIRE)) {
        return 1;
    }

    now = svcGetSystemTick();
    elapsed = (now >= sStartTick + sPausedTicks) ? (now - sStartTick - sPausedTicks) : 0ULL;
    /* Pace smoothly 1:1 with the 59.826 Hz LCD VBlank using Q8 phase hysteresis
     * so small Core 0 tick jitter never drops a VBlank, while still catching up
     * cleanly (~1 extra frame every 5.8 s) to hold exact 60.00 Hz A/V sync. */
    wallQ8 = (int64_t)((elapsed * (u64)sFpsNum * 256ULL) / ((u64)SYSCLOCK_ARM11 * (u64)sFpsDen));

    LightLock_Lock(&sLock);
    nextQ8 = (int64_t)(sShownFrameIdx + 1u) * 256LL;
    targetFrame = sShownFrameIdx;
    if (wallQ8 >= nextQ8 - 192LL) {
        targetFrame = sShownFrameIdx + 1u;
        if (wallQ8 >= nextQ8 + 384LL) {
            targetFrame = (uint32_t)(wallQ8 >> 8);
        }
    }
    while (sShownFrameIdx < targetFrame && sQueuedCount > 0) {
        sPrevSlot = sDispSlot;
        sDispSlot = sQueueRead;
        sQueueRead = (sQueueRead + 1) % FMV_RING_SLOTS;
        sQueuedCount--;
        sShownFrameIdx = sSlots[sDispSlot].frameIdx;
        advanced = 1;
    }
    if (sShownFrameIdx < targetFrame && sQueuedCount == 0) {
        if (__atomic_load_n(&sDecodeEof, __ATOMIC_ACQUIRE)) {
            if ((uint32_t)(wallQ8 >> 8) >= sDecodedFrames) {
                done = 1;
            }
        } else {
            sUnderruns++;
        }
    }
    if (advanced) {
        sSerial++;
        if (sSerial == 0) {
            sSerial = 1;
        }
    }
    if (done) {
        __atomic_store_n(&sPlaying, 0, __ATOMIC_RELEASE);
    }
    LightLock_Unlock(&sLock);

    if (advanced) {
        LightEvent_Signal(&sSlotFreeEv);
        NitroPort_WakeGpu();
    }
    if (done) {
        double secs = (double)elapsed / (double)SYSCLOCK_ARM11;
        double avgDec = sDecodedFrames ? ((double)sDecodeTicksTotal * 1000.0 / (double)SYSCLOCK_ARM11 / (double)sDecodedFrames) : 0.0;
        double maxDec = (double)sDecodeTicksMax * 1000.0 / (double)SYSCLOCK_ARM11;
        double avgConv = sDecodedFrames ? ((double)sConvTicksTotal * 1000.0 / (double)SYSCLOCK_ARM11 / (double)sDecodedFrames) : 0.0;
        NitroPort_Log("[fmv] done: %lu frames in %.2fs (%.2f fps, dec avg=%.2fms max=%.2fms, conv=%.2fms, underruns=%lu)",
                      (unsigned long)sDecodedFrames, secs, secs > 0.01 ? (double)sDecodedFrames / secs : 0.0,
                      avgDec, maxDec, avgConv, (unsigned long)sUnderruns);
        return 0;
    }
    return 1;
}

void NitroPort_FmvStop(void)
{
    u64 waitStart;

    if (!sPrepared && !sActive) {
        return;
    }
    if (sDecodedFrames > 0) {
        double avgDec = (double)sDecodeTicksTotal * 1000.0 / (double)SYSCLOCK_ARM11 / (double)sDecodedFrames;
        double maxDec = (double)sDecodeTicksMax * 1000.0 / (double)SYSCLOCK_ARM11;
        double avgConv = (double)sConvTicksTotal * 1000.0 / (double)SYSCLOCK_ARM11 / (double)sDecodedFrames;
        NitroPort_Log("[fmv] stop: %lu decoded (%lu shown), dec avg=%.2fms max=%.2fms, conv=%.2fms, underruns=%lu",
                      (unsigned long)sDecodedFrames, (unsigned long)sShownFrameIdx,
                      avgDec, maxDec, avgConv, (unsigned long)sUnderruns);
    }

    /* Detach from compositor first and wake GpuMain so it stops referencing
     * any FMV texture before we free linear memory. */
    LightLock_Lock(&sLock);
    __atomic_store_n(&sPlaying, 0, __ATOMIC_RELEASE);
    __atomic_store_n(&sActive, 0, __ATOMIC_RELEASE);
    sSerial = 0;
    LightLock_Unlock(&sLock);

    NitroPort_WakeGpu();

    /* Wait for any in-flight PICA200 frame that may still sample sDispSlot. */
    waitStart = svcGetSystemTick();
    while (NitroPort_ComposeGpuBusy() &&
           svcGetSystemTick() - waitStart < (u64)(SYSCLOCK_ARM11 / 10)) {
        svcSleepThread(1000000LL);
    }
    /* One extra VBlank margin so previous-frame GX commands have retired. */
    svcSleepThread(20000000LL);

    fmv_cleanup_locked_stopped();
}

void NitroPort_FmvSuspend(int suspended)
{
    if (!sPrepared && !sActive) {
        return;
    }
    if (suspended) {
        if (!__atomic_exchange_n(&sSuspended, 1, __ATOMIC_SEQ_CST)) {
            sPauseStartTick = svcGetSystemTick();
        }
    } else {
        if (__atomic_exchange_n(&sSuspended, 0, __ATOMIC_SEQ_CST)) {
            if (sPauseStartTick != 0) {
                sPausedTicks += svcGetSystemTick() - sPauseStartTick;
                sPauseStartTick = 0;
            }
            LightEvent_Signal(&sSlotFreeEv);
            NitroPort_WakeGpu();
        }
    }
}

uint32_t NitroPort_FmvFrameSerial(void)
{
    if (!__atomic_load_n(&sActive, __ATOMIC_ACQUIRE)) {
        return 0u;
    }
    return __atomic_load_n(&sSerial, __ATOMIC_ACQUIRE);
}

int NitroPort_FmvAcquireFrame(void **texDataOut, uint32_t *serialOut, int *widthOut, int *heightOut)
{
    int slot;
    uint32_t ser;

    if (!__atomic_load_n(&sActive, __ATOMIC_ACQUIRE)) {
        return 0;
    }
    LightLock_Lock(&sLock);
    slot = sDispSlot;
    ser = sSerial;
    if (!__atomic_load_n(&sActive, __ATOMIC_ACQUIRE) || slot < 0 || sSlots[slot].texData == NULL) {
        LightLock_Unlock(&sLock);
        return 0;
    }
    if (texDataOut) *texDataOut = sSlots[slot].texData;
    if (serialOut) *serialOut = ser;
    if (widthOut) *widthOut = sVidW;
    if (heightOut) *heightOut = sVidH;
    LightLock_Unlock(&sLock);
    return 1;
}

void NitroPort_FmvReleaseFrame(void)
{
    /* Slot lifetime is protected by FMV_MAX_QUEUED = FMV_RING_SLOTS - 2
     * (displayed + previously displayed slots are never overwritten until
     * rotated out and freed by NitroPort_FmvStop after GPU settle). */
}

/* =========================================================================
 * Native 400x240 PICA200 GPU_RGBA8 HD Title Logo + PRESS START overlay
 * ========================================================================= */

enum {
    TITLE_HD_TEX_W = 512,
    TITLE_HD_TEX_H = 256,
    TITLE_HD_TEX_BYTES = TITLE_HD_TEX_W * TITLE_HD_TEX_H * 4,
};

typedef struct {
    char magic[4];
    uint16_t version;
    uint16_t psX;
    uint16_t psY;
    uint16_t psW;
    uint16_t psH;
    uint16_t flags;
} TitleHdHeader;

static void *sTitleHdTex;
static volatile int sTitleHdLoaded;
static volatile int sTitleHdLogoVis;
static volatile int sTitleHdPsVis;
static int sTitleHdPsX;
static int sTitleHdPsY;
static int sTitleHdPsW;
static int sTitleHdPsH;

static FILE *open_title_hd_file(int variant, char *openedPath, size_t cap)
{
    static const char *const kNames[4] = {
        "logo_b2.bin",
        "logo_w2.bin",
        "logo_b1.bin",
        "logo_w1.bin",
    };
    const char *name = (variant >= 0 && variant < 4) ? kNames[variant] : kNames[0];
    const char *dataDir = NitroPort_DataDir();
    char path[256];
    FILE *f;

    snprintf(path, sizeof(path), "romfs:/title/%s", name);
    f = fopen(path, "rb");
    if (f) {
        if (openedPath && cap) {
            snprintf(openedPath, cap, "%s", path);
        }
        return f;
    }
    if (dataDir && dataDir[0]) {
        snprintf(path, sizeof(path), "%s/title/%s", dataDir, name);
        f = fopen(path, "rb");
        if (f) {
            if (openedPath && cap) {
                snprintf(openedPath, cap, "%s", path);
            }
            return f;
        }
    }
    return NULL;
}

int NitroPort_TitleHdLoad(int variant)
{
    char path[256];
    TitleHdHeader hdr;
    void *buf;
    FILE *f;

    NitroPort_TitleHdUnload();

    f = open_title_hd_file(variant, path, sizeof(path));
    if (!f) {
        return 0;
    }
    if (fread(&hdr, 1, sizeof(hdr), f) != sizeof(hdr) ||
        memcmp(hdr.magic, "TLHD", 4) != 0 ||
        hdr.version != 1u ||
        hdr.psW > 112u || hdr.psH > 240u) {
        fclose(f);
        NitroPort_Log("[title-hd] invalid header in %s", path);
        return 0;
    }

    buf = linearAlloc(TITLE_HD_TEX_BYTES);
    if (!buf) {
        fclose(f);
        NitroPort_Log("[title-hd] linearAlloc(%u) failed for %s", (unsigned)TITLE_HD_TEX_BYTES, path);
        return 0;
    }
    if (fread(buf, 1, TITLE_HD_TEX_BYTES, f) != (size_t)TITLE_HD_TEX_BYTES) {
        fclose(f);
        linearFree(buf);
        NitroPort_Log("[title-hd] truncated payload in %s", path);
        return 0;
    }
    fclose(f);

    GSPGPU_FlushDataCache(buf, TITLE_HD_TEX_BYTES);
    sTitleHdTex = buf;
    sTitleHdPsX = (int)hdr.psX;
    sTitleHdPsY = (int)hdr.psY;
    sTitleHdPsW = (int)hdr.psW;
    sTitleHdPsH = (int)hdr.psH;
    __atomic_store_n(&sTitleHdLogoVis, 1, __ATOMIC_RELEASE);
    __atomic_store_n(&sTitleHdPsVis, 0, __ATOMIC_RELEASE);
    __atomic_store_n(&sTitleHdLoaded, 1, __ATOMIC_RELEASE);
    NitroPort_WakeGpu();
    NitroPort_Log("[title-hd] loaded native 400x240 overlay %s (variant=%d, ps=%dx%d@%d,%d)",
                  path, variant, sTitleHdPsW, sTitleHdPsH, sTitleHdPsX, sTitleHdPsY);
    return 1;
}

void NitroPort_TitleHdSetVisible(int logoVisible, int pressStartVisible)
{
    if (!__atomic_load_n(&sTitleHdLoaded, __ATOMIC_ACQUIRE)) {
        return;
    }
    __atomic_store_n(&sTitleHdLogoVis, logoVisible ? 1 : 0, __ATOMIC_RELEASE);
    __atomic_store_n(&sTitleHdPsVis, pressStartVisible ? 1 : 0, __ATOMIC_RELEASE);
}

void NitroPort_TitleHdUnload(void)
{
    void *buf;
    u64 waitStart;

    if (!__atomic_exchange_n(&sTitleHdLoaded, 0, __ATOMIC_SEQ_CST)) {
        return;
    }
    __atomic_store_n(&sTitleHdLogoVis, 0, __ATOMIC_RELEASE);
    __atomic_store_n(&sTitleHdPsVis, 0, __ATOMIC_RELEASE);
    NitroPort_WakeGpu();

    waitStart = svcGetSystemTick();
    while (NitroPort_ComposeGpuBusy() &&
           svcGetSystemTick() - waitStart < (u64)(SYSCLOCK_ARM11 / 10)) {
        svcSleepThread(1000000LL);
    }
    svcSleepThread(20000000LL);

    buf = sTitleHdTex;
    sTitleHdTex = NULL;
    if (buf) {
        linearFree(buf);
    }
}

/* Triple-buffered dynamic RGBA8 cutscene overlays (Unwritten fracture / FX): 400x240 upper, 320x240 lower, and a
 * 400x504 strip the game can slide across both screens. */
typedef struct {
    u32 bytes; /* 512 texels a row */
    void *tex[3];
    volatile int allocated;
    volatile int active;
    volatile int front;
    volatile uint32_t serial;
} CutsceneOverlay;

static CutsceneOverlay sCutsceneUpper = { TITLE_HD_TEX_BYTES }, sCutsceneLower = { TITLE_HD_TEX_BYTES };
static CutsceneOverlay sCutsceneStrip = { 512u * 512u * 4u };
static NitroCutsceneStripView sCutsceneStripView[2];

static const u8 sMorton8Lut[64] = {
     0,  1,  4,  5, 16, 17, 20, 21,
     2,  3,  6,  7, 18, 19, 22, 23,
     8,  9, 12, 13, 24, 25, 28, 29,
    10, 11, 14, 15, 26, 27, 30, 31,
    32, 33, 36, 37, 48, 49, 52, 53,
    34, 35, 38, 39, 50, 51, 54, 55,
    40, 41, 44, 45, 56, 57, 60, 61,
    42, 43, 46, 47, 58, 59, 62, 63,
};

static int cutscene_begin(CutsceneOverlay *o)
{
    int i;

    if (__atomic_load_n(&o->allocated, __ATOMIC_ACQUIRE)) {
        return 1;
    }
    for (i = 0; i < 3; ++i) {
        o->tex[i] = linearAlloc(o->bytes);
        if (!o->tex[i]) {
            int j;
            for (j = 0; j < i; ++j) {
                linearFree(o->tex[j]);
                o->tex[j] = NULL;
            }
            NitroPort_Log("[cutscene-ovl] linearAlloc(%u x3) failed", (unsigned)o->bytes);
            return 0;
        }
    }
    for (i = 0; i < 3; ++i) {
        memset(o->tex[i], 0, o->bytes);
        GSPGPU_FlushDataCache(o->tex[i], o->bytes);
    }
    __atomic_store_n(&o->front, 0, __ATOMIC_RELEASE);
    __atomic_store_n(&o->active, 0, __ATOMIC_RELEASE);
    __atomic_store_n(&o->allocated, 1, __ATOMIC_RELEASE);
    return 1;
}

static void cutscene_present(CutsceneOverlay *o, const uint32_t *rgba, int width, int height, int stride)
{
    int next;
    u32 *dst;
    uint32_t ser;
    int ty, tx, ly, lx;

    if (!rgba || !__atomic_load_n(&o->allocated, __ATOMIC_ACQUIRE)) {
        return;
    }
    next = (__atomic_load_n(&o->front, __ATOMIC_ACQUIRE) + 1) % 3;
    dst = (u32 *)o->tex[next];
    if (!dst) {
        return;
    }
    /* Morton-swizzle the picture (8x8 tiles) into the GPU_RGBA8 texture (64 tiles/row).
     * Input words are 0xRRGGBBAA (matching GPU_RGBA8 little-endian bytes [A, B, G, R]). */
    for (ty = 0; ty < height / 8; ++ty) {
        int yBase = ty << 3;
        u32 *tileRow = dst + (ty * 64 * 64);
        for (tx = 0; tx < width / 8; ++tx) {
            int xBase = tx << 3;
            u32 *tile = tileRow + (tx * 64);
            for (ly = 0; ly < 8; ++ly) {
                const uint32_t *srcRow = rgba + (yBase + ly) * stride + xBase;
                const u8 *lutRow = sMorton8Lut + (ly << 3);
                for (lx = 0; lx < 8; ++lx) {
                    tile[lutRow[lx]] = srcRow[lx];
                }
            }
        }
    }
    GSPGPU_FlushDataCache(dst, o->bytes);
    __atomic_store_n(&o->front, next, __ATOMIC_RELEASE);
    __atomic_store_n(&o->active, 1, __ATOMIC_RELEASE);
    ser = __atomic_load_n(&o->serial, __ATOMIC_RELAXED) + 1u;
    if (ser == 0u) {
        ser = 1u;
    }
    __atomic_store_n(&o->serial, ser, __ATOMIC_RELEASE);
    NitroPort_WakeGpu();
}

static void cutscene_end(CutsceneOverlay *o)
{
    u64 waitStart;
    void *bufs[3];
    int i;

    __atomic_store_n(&o->active, 0, __ATOMIC_RELEASE);
    if (!__atomic_exchange_n(&o->allocated, 0, __ATOMIC_SEQ_CST)) {
        return;
    }
    NitroPort_WakeGpu();
    waitStart = svcGetSystemTick();
    while (NitroPort_ComposeGpuBusy() &&
           svcGetSystemTick() - waitStart < (u64)(SYSCLOCK_ARM11 / 10)) {
        svcSleepThread(1000000LL);
    }
    svcSleepThread(20000000LL);
    for (i = 0; i < 3; ++i) {
        bufs[i] = o->tex[i];
        o->tex[i] = NULL;
    }
    for (i = 0; i < 3; ++i) {
        if (bufs[i]) {
            linearFree(bufs[i]);
        }
    }
}

static uint32_t cutscene_serial(CutsceneOverlay *o)
{
    if (!__atomic_load_n(&o->active, __ATOMIC_ACQUIRE) ||
        !__atomic_load_n(&o->allocated, __ATOMIC_ACQUIRE)) {
        return 0u;
    }
    return __atomic_load_n(&o->serial, __ATOMIC_ACQUIRE);
}

static int cutscene_acquire(CutsceneOverlay *o, void **texDataOut)
{
    int front;
    void *tex;

    if (!__atomic_load_n(&o->active, __ATOMIC_ACQUIRE) ||
        !__atomic_load_n(&o->allocated, __ATOMIC_ACQUIRE)) {
        return 0;
    }
    front = __atomic_load_n(&o->front, __ATOMIC_ACQUIRE);
    if (front < 0 || front >= 3) {
        return 0;
    }
    tex = o->tex[front];
    if (!tex) {
        return 0;
    }
    if (texDataOut) {
        *texDataOut = tex;
    }
    return 1;
}

int NitroPort_CutsceneOverlayBegin(void) { return cutscene_begin(&sCutsceneUpper); }
void NitroPort_CutsceneOverlayPresent(const uint32_t *rgba400x240) { cutscene_present(&sCutsceneUpper, rgba400x240, 400, 240, 400); }
void NitroPort_CutsceneOverlayEnd(void) { cutscene_end(&sCutsceneUpper); }
uint32_t NitroPort_CutsceneOverlaySerial(void) { return cutscene_serial(&sCutsceneUpper); }
int NitroPort_CutsceneOverlayAcquire(void **texDataOut) { return cutscene_acquire(&sCutsceneUpper, texDataOut); }

int NitroPort_CutsceneLowerBegin(void) { return cutscene_begin(&sCutsceneLower); }
void NitroPort_CutsceneLowerPresent(const uint32_t *rgba, int stride) { cutscene_present(&sCutsceneLower, rgba, 320, 240, stride); }
void NitroPort_CutsceneLowerEnd(void) { cutscene_end(&sCutsceneLower); }
uint32_t NitroPort_CutsceneLowerSerial(void) { return cutscene_serial(&sCutsceneLower); }
int NitroPort_CutsceneLowerAcquire(void **texDataOut) { return cutscene_acquire(&sCutsceneLower, texDataOut); }

int NitroPort_CutsceneStripBegin(void) { return cutscene_begin(&sCutsceneStrip); }
void NitroPort_CutsceneStripPresent(const uint32_t *rgba400x504) { cutscene_present(&sCutsceneStrip, rgba400x504, 400, 504, 400); }
uint32_t NitroPort_CutsceneStripSerial(void) { return cutscene_serial(&sCutsceneStrip); }
int NitroPort_CutsceneStripAcquire(void **texDataOut) { return cutscene_acquire(&sCutsceneStrip, texDataOut); }
void NitroPort_CutsceneStripPlace(int lower, NitroCutsceneStripView view) { sCutsceneStripView[lower ? 1 : 0] = view; }
NitroCutsceneStripView NitroPort_CutsceneStripPlaced(int lower) { return sCutsceneStripView[lower ? 1 : 0]; }

void NitroPort_CutsceneStripEnd(void)
{
    memset(sCutsceneStripView, 0, sizeof(sCutsceneStripView));
    cutscene_end(&sCutsceneStrip);
}

int NitroPort_TitleHdAcquire(void **texDataOut, int *logoVisOut, int *psVisOut,
                             int *psXOut, int *psYOut, int *psWOut, int *psHOut)
{
    int logoVis, psVis;

    if (__atomic_load_n(&sTitleHdLoaded, __ATOMIC_ACQUIRE) && sTitleHdTex != NULL) {
        logoVis = __atomic_load_n(&sTitleHdLogoVis, __ATOMIC_ACQUIRE);
        psVis = __atomic_load_n(&sTitleHdPsVis, __ATOMIC_ACQUIRE);
        if (!logoVis && !psVis) {
            return 0;
        }
        if (texDataOut) *texDataOut = sTitleHdTex;
        if (logoVisOut) *logoVisOut = logoVis;
        if (psVisOut) *psVisOut = psVis;
        if (psXOut) *psXOut = sTitleHdPsX;
        if (psYOut) *psYOut = sTitleHdPsY;
        if (psWOut) *psWOut = sTitleHdPsW;
        if (psHOut) *psHOut = sTitleHdPsH;
        return 1;
    }
    return 0;
}
