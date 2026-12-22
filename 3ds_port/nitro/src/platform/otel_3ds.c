/*
 * 3DS unified OpenTelemetry runtime (OTLP/JSON v1 Logs, Metrics, Traces).
 *
 * Implements a zero-hot-path-JSON BatchLogRecordProcessor / BatchSpanProcessor:
 *   - Producer threads (GameThread, GpuMain, VBlankMain, DrawerMain, SoundMain)
 *     only copy fixed-size structs into bounded in-memory rings (< 1 us, zero
 *     malloc, zero JSON formatting on hot threads).
 *   - A low-priority Core-0 background writer thread drains batched OTLP/JSON
 *     payloads (up to 32 LogRecords or 16 Spans per resource envelope) to
 *     <runtimeDir>/telemetry.otel.jsonl during quiet SD intervals.
 *   - Rotates up to 12 launches (telemetry.otel.jsonl .. telemetry_prev_11.otel.jsonl).
 *   - The exact same in-memory rings feed the LiveSync HTTP & WebSocket server
 *     for real-time live debugging over LAN.
 */

#include <3ds.h>
#include <reent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include <nitro_port_otel.h>

#if PORT_DEBUG
#define OTEL_LOG_RING_CAP    512u
#define OTEL_SPAN_RING_CAP   256u
#else
/* Release builds achieved 0 OTel drops post-#138; halving ring BSS frees ~320 KB RAM. */
#define OTEL_LOG_RING_CAP    256u
#define OTEL_SPAN_RING_CAP   128u
#endif
/* Keep batches comfortably inside OTEL_SERIAL_BUF_CAP (~1.8 KB/log in-game)
 * so we never overflow into expensive 1-by-1 full-envelope fallback writes. */
#define OTEL_DRAIN_LOGS_MAX  12u
#define OTEL_DRAIN_SPANS_MAX 8u
#define OTEL_SERIAL_BUF_CAP  (48u * 1024u)
#define OTEL_FILE_IO_BUF_CAP (64u * 1024u)
#define OTEL_SCOPE_THREADS   12
#define OTEL_SCOPE_DEPTH     8
#define OTEL_THREAD_NAME_SLOTS 16

typedef struct OtelThreadNameSlot {
    Thread thread;
    char name[NITRO_OTEL_THREAD_NAME_MAX];
} OtelThreadNameSlot;

typedef struct OtelScopeSlot {
    Thread thread;
    int depth;
    uint8_t traceId[OTEL_SCOPE_DEPTH][16];
    uint8_t spanId[OTEL_SCOPE_DEPTH][8];
} OtelScopeSlot;

typedef struct BufWriter {
    char *buf;
    size_t len;
    size_t cap;
    int overflow;
} BufWriter;

/* ---- Core locks & runtime state ---- */
static volatile int sInited;
static LightLock sLock;
static LightLock sFileLock;
static LightLock sScopeLock;
static LightEvent sWake;

static Thread sWriterThread;
static volatile int sWriterRunning;
static volatile int sDirect = 1;
static volatile int sSuspended;
static volatile int sWakePending;
static volatile int sActiveScopes;
static FILE *sFile;
static char sFilePath[280];
static char sFileIoBuf[OTEL_FILE_IO_BUF_CAP];
static u64 sLastFlushTick;
static u64 sLastSdMetricsTick;
static volatile uint32_t sSdMetricsTargetSeq;

static volatile uint32_t sClockSeq;
static volatile int sUtcSynced;
static uint64_t sBaseUnixNs;
static u64 sBaseTick;
static uint64_t sStartUnixNs;
static volatile uint64_t sIdCounter;
static volatile u64 sSdWriteTicks;

static NitroOtelResource sResource;
static NitroOtelConfig sConfig;
static NitroOtelContext sContext;
static NitroOtelSpanRecord sActiveBattleSpan;
static int sActiveBattleSpanOpen;
static NitroOtelSpanRecord sActiveTurnSpan;
static int sActiveTurnSpanOpen;
static NitroOtelSpanRecord sActiveMoveSpan;
static int sActiveMoveSpanOpen;
static uint16_t sLastLoggedZoneId = 0xFFFFu;

/* Pending OTLP exemplars captured during the current perf metrics window (protected by sLock) */
static NitroOtelExemplar sPendingGameEx;
static NitroOtelExemplar sPendingDisplayEx;
static NitroOtelExemplar sPendingAudioEx;
static NitroOtelExemplar sPendingSessionEx;

static NitroOtelClockU32Fn sFrameFn;
static NitroOtelClockU32Fn sVBlankFn;
static NitroOtelScreenSinkFn sScreenSink;
static NitroOtelQuietCheckFn sQuietFn;
static NitroOtelNotifyFn sNotifyFn;

/* ---- Bounded in-memory rings (shared by SD batch writer & LiveSync) ---- */
static NitroOtelLogRecord sLogRing[OTEL_LOG_RING_CAP];
static uint32_t sLogSeq;
static uint32_t sLogHead;
static uint32_t sLogCount;

static NitroOtelSpanRecord sSpanRing[OTEL_SPAN_RING_CAP];
static uint32_t sSpanSeq;
static uint32_t sSpanHead;
static uint32_t sSpanCount;

static NitroOtelMetricsSnapshot sMetrics;
static int sHasMetrics;

/* ---- SD batch writer cursors & scratch (protected by sFileLock) ---- */
static volatile uint32_t sSdLogSeq;
static volatile uint32_t sSdSpanSeq;
static volatile uint32_t sSdMetricsSeq;
static NitroOtelLogRecord sDrainLogs[OTEL_DRAIN_LOGS_MAX];
static NitroOtelSpanRecord sDrainSpans[OTEL_DRAIN_SPANS_MAX];
static NitroOtelMetricsSnapshot sDrainMetrics;
static char sSerialBuf[OTEL_SERIAL_BUF_CAP];

/* ---- Thread-local active span scope & thread name tables ---- */
static OtelScopeSlot sScopes[OTEL_SCOPE_THREADS];
static OtelThreadNameSlot sThreadNames[OTEL_THREAD_NAME_SLOTS];
static volatile uint32_t sThreadNameCount;

/* ---------------------------------------------------------------- helpers */

static void copy_str(char *dst, size_t cap, const char *src)
{
    size_t n;
    if (dst == NULL || cap == 0) return;
    if (src == NULL) {
        dst[0] = '\0';
        return;
    }
    n = strlen(src);
    if (n >= cap) n = cap - 1;
    memcpy(dst, src, n);
    dst[n] = '\0';
}

static void otel_ensure_locks(void)
{
    if (__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) {
        return;
    }
    LightLock_Init(&sLock);
    LightLock_Init(&sFileLock);
    LightLock_Init(&sScopeLock);
    LightEvent_Init(&sWake, RESET_ONESHOT);
    {
        time_t nowSec = time(NULL);
        if (nowSec < 1577836800LL) {
            nowSec = 1704067200LL;
        }
        sBaseUnixNs = (uint64_t)nowSec * 1000000000ULL;
        sBaseTick = svcGetSystemTick();
        sStartUnixNs = sBaseUnixNs;
    }
    copy_str(sResource.serviceName, sizeof(sResource.serviceName), "bw2-3ds");
    copy_str(sResource.serviceNamespace, sizeof(sResource.serviceNamespace), "pokebw-3ds");
    copy_str(sResource.serviceVersion, sizeof(sResource.serviceVersion), NITRO_OTEL_BUILD_VERSION);
    copy_str(sResource.variant, sizeof(sResource.variant), "black2");
    copy_str(sResource.deviceModel, sizeof(sResource.deviceModel), "3DS");
    copy_str(sResource.buildProfile, sizeof(sResource.buildProfile), "release");
    copy_str(sContext.game.scene, sizeof(sContext.game.scene), "boot");
    sContext.game.weatherId = 0xFFFFu;
    sContext.runtime.speedMultiplier = 1.0;
    sContext.runtime.composeEveryVblanks = 1;
    _snprintf_r(_REENT, sResource.instanceId, sizeof(sResource.instanceId), "%08lx%08lx",
                (unsigned long)(sBaseTick >> 32), (unsigned long)(sBaseTick & 0xFFFFFFFFu));
    sMetrics.startTimeUnixNano = sStartUnixNs;
    sMetrics.windowStartTimeUnixNano = sStartUnixNs;
    sMetrics.timeUnixNano = sStartUnixNs;
    __atomic_store_n(&sInited, 1, __ATOMIC_RELEASE);
}

uint64_t NitroPort_OtelNowUnixNano(void)
{
    uint32_t seq0, seq1;
    uint64_t baseNs;
    u64 baseTick, dt;
    uint64_t sec, rem;

    if (!__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) {
        otel_ensure_locks();
    }
    do {
        seq0 = __atomic_load_n(&sClockSeq, __ATOMIC_ACQUIRE);
        if (seq0 & 1u) continue;
        baseNs = sBaseUnixNs;
        baseTick = sBaseTick;
        seq1 = __atomic_load_n(&sClockSeq, __ATOMIC_ACQUIRE);
    } while (seq0 != seq1 || (seq0 & 1u));
    dt = svcGetSystemTick() - baseTick;
    sec = dt / (uint64_t)SYSCLOCK_ARM11;
    rem = dt % (uint64_t)SYSCLOCK_ARM11;
    return baseNs + sec * 1000000000ULL + (rem * 1000000000ULL) / (uint64_t)SYSCLOCK_ARM11;
}

void NitroPort_OtelSyncUtcUnixSec(uint64_t utcUnixSec)
{
    uint64_t newBaseNs;
    u64 nowTick;

    if (utcUnixSec < 1577836800ULL) {
        return;
    }
    otel_ensure_locks();
    newBaseNs = utcUnixSec * 1000000000ULL;
    nowTick = svcGetSystemTick();

    LightLock_Lock(&sLock);
    __atomic_add_fetch(&sClockSeq, 1u, __ATOMIC_ACQ_REL);
    sBaseUnixNs = newBaseNs;
    sBaseTick = nowTick;
    if (!__atomic_load_n(&sUtcSynced, __ATOMIC_RELAXED)) {
        sStartUnixNs = newBaseNs;
        sMetrics.startTimeUnixNano = newBaseNs;
        sMetrics.windowStartTimeUnixNano = newBaseNs;
    }
    __atomic_add_fetch(&sClockSeq, 1u, __ATOMIC_RELEASE);
    __atomic_store_n(&sUtcSynced, 1, __ATOMIC_RELEASE);
    LightLock_Unlock(&sLock);
}

int NitroPort_OtelIsUtcSynced(void)
{
    return __atomic_load_n(&sUtcSynced, __ATOMIC_ACQUIRE);
}

uint64_t NitroPort_OtelSdWriteTicks(void)
{
    return __atomic_load_n(&sSdWriteTicks, __ATOMIC_RELAXED);
}

static uint32_t cur_frame(void)
{
    NitroOtelClockU32Fn fn = __atomic_load_n(&sFrameFn, __ATOMIC_ACQUIRE);
    return fn != NULL ? fn() : 0u;
}

static uint32_t cur_vblank(void)
{
    NitroOtelClockU32Fn fn = __atomic_load_n(&sVBlankFn, __ATOMIC_ACQUIRE);
    return fn != NULL ? fn() : 0u;
}

static void notify_live(void)
{
    NitroOtelNotifyFn fn = __atomic_load_n(&sNotifyFn, __ATOMIC_ACQUIRE);
    if (fn != NULL) {
        fn();
    }
}

static int buf_write_cb(void *ctx, const char *data, size_t len)
{
    BufWriter *w = (BufWriter *)ctx;
    if (w->len + len + 2 > w->cap) {
        w->overflow = 1;
        return -1;
    }
    memcpy(w->buf + w->len, data, len);
    w->len += len;
    return 0;
}

/* ------------------------------------------------- Batched SD OTLP writer */

enum {
    SD_DRAIN_BG    = 0, /* background writer: abort immediately on suspend or active SD reads, no fsync */
    SD_DRAIN_FLUSH = 1, /* explicit flush / normal shutdown step: drain + fflush, no per-line fsync */
    SD_DRAIN_SYNC  = 2  /* final shutdown or crash emergency flush: drain + fflush + fsync */
};

static int sd_write_logs_batched(const NitroOtelResource *res, const NitroOtelContext *ctx,
                                 const NitroOtelLogRecord *logs, size_t count)
{
    size_t pos = 0;
    int wrote = 0;
    while (pos < count) {
        size_t chunk = count - pos;
        for (;;) {
            BufWriter bw = { sSerialBuf, 0, sizeof(sSerialBuf), 0 };
            if (NitroOtel_WriteLogsJson(buf_write_cb, &bw, res, ctx, &logs[pos], chunk) == 0 && !bw.overflow) {
                bw.buf[bw.len++] = '\n';
                fwrite(bw.buf, 1, bw.len, sFile);
                wrote = 1;
                break;
            }
            if (chunk <= 1u) {
                break;
            }
            chunk /= 2u;
        }
        pos += chunk;
    }
    return wrote;
}

static int sd_write_spans_batched(const NitroOtelResource *res, const NitroOtelContext *ctx,
                                  const NitroOtelSpanRecord *spans, size_t count)
{
    size_t pos = 0;
    int wrote = 0;
    while (pos < count) {
        size_t chunk = count - pos;
        for (;;) {
            BufWriter bw = { sSerialBuf, 0, sizeof(sSerialBuf), 0 };
            if (NitroOtel_WriteSpansJson(buf_write_cb, &bw, res, ctx, &spans[pos], chunk) == 0 && !bw.overflow) {
                bw.buf[bw.len++] = '\n';
                fwrite(bw.buf, 1, bw.len, sFile);
                wrote = 1;
                break;
            }
            if (chunk <= 1u) {
                break;
            }
            chunk /= 2u;
        }
        pos += chunk;
    }
    return wrote;
}

static void sd_drain_pending(int mode)
{
    u64 t0;
    int wroteAny = 0;
    int chunks = 0;
    NitroOtelQuietCheckFn quietFn = (mode == SD_DRAIN_BG)
                                    ? __atomic_load_n(&sQuietFn, __ATOMIC_ACQUIRE)
                                    : NULL;

    if (sFile == NULL) {
        return;
    }
    if (mode == SD_DRAIN_BG && __atomic_load_n(&sSuspended, __ATOMIC_ACQUIRE)) {
        return;
    }
    t0 = svcGetSystemTick();
    LightLock_Lock(&sFileLock);
    for (;;) {
        NitroOtelResource resCopy;
        NitroOtelContext ctxCopy;
        uint32_t curLogSeq = __atomic_load_n(&sSdLogSeq, __ATOMIC_ACQUIRE);
        uint32_t curSpanSeq = __atomic_load_n(&sSdSpanSeq, __ATOMIC_ACQUIRE);
        uint32_t curMetSeq = __atomic_load_n(&sSdMetricsSeq, __ATOMIC_ACQUIRE);
        uint32_t targetMetSeq = __atomic_load_n(&sSdMetricsTargetSeq, __ATOMIC_ACQUIRE);
        size_t nLogs = 0, nSpans = 0;
        int haveMetrics = 0;
        uint32_t nextLogSeq = curLogSeq, nextSpanSeq = curSpanSeq, nextMetSeq = curMetSeq;

        if (mode == SD_DRAIN_BG) {
            if (__atomic_load_n(&sSuspended, __ATOMIC_ACQUIRE) ||
                !__atomic_load_n(&sWriterRunning, __ATOMIC_ACQUIRE)) {
                break;
            }
            /* Yield SD card immediately if the game began reading files (e.g. route crossing). */
            if (chunks > 0 && quietFn != NULL && quietFn()) {
                break;
            }
        }

        LightLock_Lock(&sLock);
        resCopy = sResource;
        ctxCopy = sContext;
        /* Drain up to OTEL_DRAIN_LOGS_MAX logs */
        if (sLogSeq > curLogSeq && sLogCount > 0) {
            uint32_t start = (sLogHead + OTEL_LOG_RING_CAP - sLogCount) % OTEL_LOG_RING_CAP;
            uint32_t oldestSeq = sLogRing[start].seq;
            if (oldestSeq > curLogSeq + 1u) {
                sMetrics.otelRecordsDropped += (uint64_t)(oldestSeq - (curLogSeq + 1u));
            }
            for (uint32_t i = 0; i < sLogCount && nLogs < OTEL_DRAIN_LOGS_MAX; i++) {
                const NitroOtelLogRecord *r = &sLogRing[(start + i) % OTEL_LOG_RING_CAP];
                if (r->seq <= curLogSeq) continue;
                sDrainLogs[nLogs++] = *r;
                nextLogSeq = r->seq;
            }
        }
        /* Drain up to OTEL_DRAIN_SPANS_MAX spans */
        if (sSpanSeq > curSpanSeq && sSpanCount > 0) {
            uint32_t start = (sSpanHead + OTEL_SPAN_RING_CAP - sSpanCount) % OTEL_SPAN_RING_CAP;
            uint32_t oldestSeq = sSpanRing[start].seq;
            if (oldestSeq > curSpanSeq + 1u) {
                sMetrics.otelRecordsDropped += (uint64_t)(oldestSeq - (curSpanSeq + 1u));
            }
            for (uint32_t i = 0; i < sSpanCount && nSpans < OTEL_DRAIN_SPANS_MAX; i++) {
                const NitroOtelSpanRecord *sp = &sSpanRing[(start + i) % OTEL_SPAN_RING_CAP];
                if (sp->seq <= curSpanSeq) continue;
                sDrainSpans[nSpans++] = *sp;
                nextSpanSeq = sp->seq;
            }
        }
        /* Drain latest metrics snapshot only when SD-eligible (or during explicit flush/shutdown). */
        if (sHasMetrics && sMetrics.seq > curMetSeq &&
            (mode != SD_DRAIN_BG || targetMetSeq > curMetSeq)) {
            sDrainMetrics = sMetrics;
            nextMetSeq = sMetrics.seq;
            haveMetrics = 1;
        }
        LightLock_Unlock(&sLock);

        if (nLogs == 0 && nSpans == 0 && !haveMetrics) {
            break;
        }

        if (nLogs > 0) {
            if (sd_write_logs_batched(&resCopy, &ctxCopy, sDrainLogs, nLogs)) {
                wroteAny = 1;
            }
            __atomic_store_n(&sSdLogSeq, nextLogSeq, __ATOMIC_RELEASE);
        }

        if (nSpans > 0) {
            if (sd_write_spans_batched(&resCopy, &ctxCopy, sDrainSpans, nSpans)) {
                wroteAny = 1;
            }
            __atomic_store_n(&sSdSpanSeq, nextSpanSeq, __ATOMIC_RELEASE);
        }

        if (haveMetrics) {
            BufWriter bw = { sSerialBuf, 0, sizeof(sSerialBuf), 0 };
            if (NitroOtel_WriteMetricsJson(buf_write_cb, &bw, &resCopy, &sDrainMetrics) == 0 && !bw.overflow) {
                bw.buf[bw.len++] = '\n';
                fwrite(bw.buf, 1, bw.len, sFile);
                wroteAny = 1;
            } else {
                LightLock_Lock(&sLock);
                sMetrics.otelRecordsDropped++;
                LightLock_Unlock(&sLock);
            }
            __atomic_store_n(&sSdMetricsSeq, nextMetSeq, __ATOMIC_RELEASE);
        }

        chunks++;
        if (mode == SD_DRAIN_BG) {
            /* Yield Core 1 & SDMMC between chunks so we never stall OS/APT or game reads. */
            if (chunks >= 4) {
                break;
            }
            svcSleepThread(5000000LL);
        }
    }
    if (wroteAny || mode != SD_DRAIN_BG) {
        u64 now = svcGetSystemTick();
        if (mode == SD_DRAIN_SYNC) {
            fflush(sFile);
            fsync(fileno(sFile));
            sLastFlushTick = now;
        } else if (mode == SD_DRAIN_FLUSH) {
            fflush(sFile);
            sLastFlushTick = now;
        } else if (!__atomic_load_n(&sSuspended, __ATOMIC_ACQUIRE) &&
                   (quietFn == NULL || !quietFn()) &&
                   (sLastFlushTick == 0 || (now - sLastFlushTick) >= (u64)SYSCLOCK_ARM11 * 15ULL)) {
            /* Gentle stdio flush only during quiet windows; never fsync during gameplay. */
            fflush(sFile);
            sLastFlushTick = now;
        }
    }
    LightLock_Unlock(&sFileLock);
    if (wroteAny || mode != SD_DRAIN_BG) {
        u64 dt = svcGetSystemTick() - t0;
        __atomic_fetch_add(&sSdWriteTicks, dt, __ATOMIC_RELAXED);
    }
}

static int sd_has_pending(void)
{
    int pending;
    LightLock_Lock(&sLock);
    pending = (sLogSeq > __atomic_load_n(&sSdLogSeq, __ATOMIC_ACQUIRE)) ||
              (sSpanSeq > __atomic_load_n(&sSdSpanSeq, __ATOMIC_ACQUIRE)) ||
              (sHasMetrics && __atomic_load_n(&sSdMetricsTargetSeq, __ATOMIC_ACQUIRE) >
                              __atomic_load_n(&sSdMetricsSeq, __ATOMIC_ACQUIRE));
    LightLock_Unlock(&sLock);
    return pending;
}

static void sd_signal_or_drain(void)
{
    if (sFile == NULL) return;
    if (__atomic_load_n(&sDirect, __ATOMIC_ACQUIRE)) {
        sd_drain_pending(SD_DRAIN_FLUSH);
    } else if (!__atomic_load_n(&sSuspended, __ATOMIC_ACQUIRE) &&
               __atomic_exchange_n(&sWakePending, 1, __ATOMIC_ACQ_REL) == 0) {
        LightEvent_Signal(&sWake);
    }
}

static void otel_writer_main(void *unused)
{
    extern void NitroPort_CrashHandlerHere(void);
    (void)unused;
    NitroPort_CrashHandlerHere();
    NitroPort_OtelSetThreadName("otel_writer");
    while (__atomic_load_n(&sWriterRunning, __ATOMIC_ACQUIRE)) {
        NitroOtelQuietCheckFn quietFn;
        int waited, quiet;

        LightEvent_Wait(&sWake);
        __atomic_store_n(&sWakePending, 0, __ATOMIC_RELEASE);
        if (!__atomic_load_n(&sWriterRunning, __ATOMIC_ACQUIRE) ||
            __atomic_load_n(&sDirect, __ATOMIC_ACQUIRE) ||
            __atomic_load_n(&sSuspended, __ATOMIC_ACQUIRE)) {
            continue;
        }
        /* Wait until the game has not touched SD/RomFS for 0.5 s before draining. */
        svcSleepThread(100000000LL);
        quietFn = __atomic_load_n(&sQuietFn, __ATOMIC_ACQUIRE);
        if (quietFn != NULL) {
            (void)quietFn();
        }
        for (waited = 0, quiet = 0; waited < 80 && quiet < 5; waited++) {
            svcSleepThread(100000000LL);
            if (!__atomic_load_n(&sWriterRunning, __ATOMIC_ACQUIRE) ||
                __atomic_load_n(&sDirect, __ATOMIC_ACQUIRE) ||
                __atomic_load_n(&sSuspended, __ATOMIC_ACQUIRE)) {
                break;
            }
            quiet = (quietFn != NULL && quietFn()) ? 0 : (quiet + 1);
        }
        if (!__atomic_load_n(&sWriterRunning, __ATOMIC_ACQUIRE) ||
            __atomic_load_n(&sDirect, __ATOMIC_ACQUIRE) ||
            __atomic_load_n(&sSuspended, __ATOMIC_ACQUIRE)) {
            continue;
        }
        /* Never contend with active SD reads: if still busy after 8 s, defer to next wake. */
        if (quiet < 5) {
            continue;
        }
        sd_drain_pending(SD_DRAIN_BG);
        if (sd_has_pending() &&
            __atomic_load_n(&sWriterRunning, __ATOMIC_ACQUIRE) &&
            !__atomic_load_n(&sDirect, __ATOMIC_ACQUIRE) &&
            !__atomic_load_n(&sSuspended, __ATOMIC_ACQUIRE)) {
            if (__atomic_exchange_n(&sWakePending, 1, __ATOMIC_ACQ_REL) == 0) {
                LightEvent_Signal(&sWake);
            }
        }
    }
    threadExit(0);
}

/* ----------------------------------------------------- Thread names & scopes */

void NitroPort_OtelSetThreadName(const char *name)
{
    Thread me;
    uint32_t i, count;

    if (name == NULL || name[0] == '\0') return;
    otel_ensure_locks();
    me = threadGetCurrent();
    LightLock_Lock(&sScopeLock);
    count = __atomic_load_n(&sThreadNameCount, __ATOMIC_RELAXED);
    for (i = 0; i < count; i++) {
        if (sThreadNames[i].thread == me) {
            copy_str(sThreadNames[i].name, sizeof(sThreadNames[i].name), name);
            LightLock_Unlock(&sScopeLock);
            return;
        }
    }
    if (count < OTEL_THREAD_NAME_SLOTS) {
        copy_str(sThreadNames[count].name, sizeof(sThreadNames[count].name), name);
        sThreadNames[count].thread = me;
        __atomic_store_n(&sThreadNameCount, count + 1u, __ATOMIC_RELEASE);
    }
    LightLock_Unlock(&sScopeLock);
}

static const char *thread_name_current(void)
{
    Thread me;
    uint32_t i, count;

    if (!__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) {
        return "";
    }
    count = __atomic_load_n(&sThreadNameCount, __ATOMIC_ACQUIRE);
    if (count == 0u) {
        return "";
    }
    me = threadGetCurrent();
    for (i = 0; i < count; i++) {
        if (sThreadNames[i].thread == me) {
            return sThreadNames[i].name;
        }
    }
    return "";
}

static void scope_current(uint8_t outTrace[16], uint8_t outSpan[8])
{
    Thread me;
    int i;
    memset(outTrace, 0, 16);
    memset(outSpan, 0, 8);
    if (__atomic_load_n(&sActiveScopes, __ATOMIC_ACQUIRE) <= 0 ||
        !__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) {
        return;
    }
    me = threadGetCurrent();
    LightLock_Lock(&sScopeLock);
    for (i = 0; i < OTEL_SCOPE_THREADS; i++) {
        if (sScopes[i].thread == me && sScopes[i].depth > 0) {
            int top = sScopes[i].depth - 1;
            memcpy(outTrace, sScopes[i].traceId[top], 16);
            memcpy(outSpan, sScopes[i].spanId[top], 8);
            break;
        }
    }
    LightLock_Unlock(&sScopeLock);
}

void NitroPort_OtelScopePush(const uint8_t traceId[16], const uint8_t spanId[8])
{
    Thread me;
    int i, freeSlot = -1;

    otel_ensure_locks();
    me = threadGetCurrent();
    LightLock_Lock(&sScopeLock);
    for (i = 0; i < OTEL_SCOPE_THREADS; i++) {
        if (sScopes[i].thread == me) {
            freeSlot = i;
            break;
        }
        if (freeSlot < 0 && sScopes[i].depth == 0) {
            freeSlot = i;
        }
    }
    if (freeSlot >= 0) {
        OtelScopeSlot *sl = &sScopes[freeSlot];
        sl->thread = me;
        if (sl->depth < OTEL_SCOPE_DEPTH) {
            memcpy(sl->traceId[sl->depth], traceId, 16);
            memcpy(sl->spanId[sl->depth], spanId, 8);
            sl->depth++;
            __atomic_add_fetch(&sActiveScopes, 1, __ATOMIC_RELEASE);
        }
    }
    LightLock_Unlock(&sScopeLock);
}

void NitroPort_OtelScopePop(void)
{
    Thread me;
    int i;

    if (!__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) return;
    me = threadGetCurrent();
    LightLock_Lock(&sScopeLock);
    for (i = 0; i < OTEL_SCOPE_THREADS; i++) {
        if (sScopes[i].thread == me && sScopes[i].depth > 0) {
            sScopes[i].depth--;
            __atomic_sub_fetch(&sActiveScopes, 1, __ATOMIC_RELEASE);
            if (sScopes[i].depth == 0) {
                sScopes[i].thread = NULL;
            }
            break;
        }
    }
    LightLock_Unlock(&sScopeLock);
}

/* -------------------------------------------------------------- Lifecycle */

void NitroPort_OtelSetBuildVariant(const char *buildVariant)
{
    if (buildVariant == NULL || buildVariant[0] == '\0') {
        return;
    }
    otel_ensure_locks();
    LightLock_Lock(&sLock);
    copy_str(sResource.buildVariant, sizeof(sResource.buildVariant), buildVariant);
    LightLock_Unlock(&sLock);
}

void NitroPort_OtelInit(const char *runtimeDir, const char *variant,
                        const char *deviceModel, const char *buildProfile)
{
    otel_ensure_locks();
    LightLock_Lock(&sLock);
    if (variant != NULL && variant[0] != '\0') {
        copy_str(sResource.variant, sizeof(sResource.variant), variant);
    }
    if (deviceModel != NULL && deviceModel[0] != '\0') {
        copy_str(sResource.deviceModel, sizeof(sResource.deviceModel), deviceModel);
    }
    if (buildProfile != NULL && buildProfile[0] != '\0') {
        copy_str(sResource.buildProfile, sizeof(sResource.buildProfile), buildProfile);
    }
    LightLock_Unlock(&sLock);

    if (runtimeDir != NULL && runtimeDir[0] != '\0') {
        char verboseFlagPath[280];
        _snprintf_r(_REENT, verboseFlagPath, sizeof(verboseFlagPath), "%s/otel-verbose", runtimeDir);
        if (access(verboseFlagPath, F_OK) == 0) {
            __atomic_store_n(&sConfig.verbose, 1u, __ATOMIC_RELEASE);
        }
#if PORT_DEBUG
        {
            const char *ev = getenv("PORT_OTEL_VERBOSE");
            if (ev != NULL && ev[0] != '\0' && ev[0] != '0') {
                __atomic_store_n(&sConfig.verbose, 1u, __ATOMIC_RELEASE);
            }
        }
#endif
        LightLock_Lock(&sFileLock);
        if (sFile != NULL) {
            fclose(sFile);
            sFile = NULL;
        }
        NitroOtel_RotateFiles(runtimeDir);
        _snprintf_r(_REENT, sFilePath, sizeof(sFilePath), "%s/telemetry.otel.jsonl", runtimeDir);
        sFile = fopen(sFilePath, "wb");
        if (sFile != NULL) {
            setvbuf(sFile, sFileIoBuf, _IOFBF, sizeof(sFileIoBuf));
        }
        LightLock_Unlock(&sFileLock);
        if (sFile != NULL) {
            sd_drain_pending(SD_DRAIN_FLUSH);
        }
    }
}

void NitroPort_OtelSetClocks(NitroOtelClockU32Fn frameFn, NitroOtelClockU32Fn vblankFn)
{
    __atomic_store_n(&sFrameFn, frameFn, __ATOMIC_RELEASE);
    __atomic_store_n(&sVBlankFn, vblankFn, __ATOMIC_RELEASE);
}

void NitroPort_OtelSetScreenSink(NitroOtelScreenSinkFn sinkFn)
{
    __atomic_store_n(&sScreenSink, sinkFn, __ATOMIC_RELEASE);
}

void NitroPort_OtelSetQuietCheck(NitroOtelQuietCheckFn quietFn)
{
    __atomic_store_n(&sQuietFn, quietFn, __ATOMIC_RELEASE);
}

void NitroPort_OtelSetNotifyFn(NitroOtelNotifyFn notifyFn)
{
    __atomic_store_n(&sNotifyFn, notifyFn, __ATOMIC_RELEASE);
}

void NitroPort_OtelStartWriterThread(void)
{
    bool isNew3ds = false;
    int core = 0;

    otel_ensure_locks();
    if (__atomic_load_n(&sWriterRunning, __ATOMIC_ACQUIRE)) {
        return;
    }
    if (R_SUCCEEDED(APT_CheckNew3DS(&isNew3ds)) && isNew3ds) {
        core = 1; /* System core (idle app share): zero CPU contention with Core 0/2/3 */
    }
    __atomic_store_n(&sWriterRunning, 1, __ATOMIC_RELEASE);
    sWriterThread = threadCreate(otel_writer_main, NULL, 16 * 1024, 0x3F, core, false);
    if (sWriterThread == NULL && core != 0) {
        sWriterThread = threadCreate(otel_writer_main, NULL, 16 * 1024, 0x3F, 0, false);
    }
    if (sWriterThread == NULL) {
        __atomic_store_n(&sWriterRunning, 0, __ATOMIC_RELEASE);
        return;
    }
    __atomic_store_n(&sDirect, 0, __ATOMIC_RELEASE);
}

void NitroPort_OtelStopWriterThread(void)
{
    __atomic_store_n(&sDirect, 1, __ATOMIC_RELEASE);
    if (sWriterThread != NULL) {
        s32 prio = 0x2F;
        svcGetThreadPriority(&prio, CUR_THREAD_HANDLE);
        svcSetThreadPriority(threadGetHandle(sWriterThread), prio);
        __atomic_store_n(&sWriterRunning, 0, __ATOMIC_RELEASE);
        LightEvent_Signal(&sWake);
        if (R_SUCCEEDED(threadJoin(sWriterThread, 1000000000ULL))) {
            threadFree(sWriterThread);
        }
        sWriterThread = NULL;
    }
    sd_drain_pending(SD_DRAIN_FLUSH);
}

void NitroPort_OtelSetSuspended(int suspended)
{
    if (!__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) return;
    __atomic_store_n(&sSuspended, suspended ? 1 : 0, __ATOMIC_SEQ_CST);
    if (!suspended && !__atomic_load_n(&sDirect, __ATOMIC_ACQUIRE) && sd_has_pending()) {
        if (__atomic_exchange_n(&sWakePending, 1, __ATOMIC_ACQ_REL) == 0) {
            LightEvent_Signal(&sWake);
        }
    }
}

void NitroPort_OtelFlush(void)
{
    if (!__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) return;
    sd_drain_pending(SD_DRAIN_FLUSH);
}

void NitroPort_OtelEmergencyFlush(void)
{
    if (!__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) return;
    __atomic_store_n(&sDirect, 1, __ATOMIC_RELEASE);
    sd_drain_pending(SD_DRAIN_SYNC);
}

void NitroPort_OtelShutdown(void)
{
    if (!__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) return;
    NitroPort_OtelStopWriterThread();
    sd_drain_pending(SD_DRAIN_SYNC);
    LightLock_Lock(&sFileLock);
    if (sFile != NULL) {
        fclose(sFile);
        sFile = NULL;
    }
    LightLock_Unlock(&sFileLock);
}

const char *NitroPort_OtelFilePath(void)
{
    return sFilePath[0] != '\0' ? sFilePath : NULL;
}

void NitroPort_OtelGetResource(NitroOtelResource *out)
{
    if (out == NULL) return;
    otel_ensure_locks();
    LightLock_Lock(&sLock);
    *out = sResource;
    LightLock_Unlock(&sLock);
}

void NitroPort_OtelGetConfig(NitroOtelConfig *out)
{
    if (out == NULL) return;
    otel_ensure_locks();
    out->traceSampleEvery = __atomic_load_n(&sConfig.traceSampleEvery, __ATOMIC_RELAXED);
    out->gpuProfileNext = __atomic_load_n(&sConfig.gpuProfileNext, __ATOMIC_RELAXED);
    out->verbose = __atomic_load_n(&sConfig.verbose, __ATOMIC_RELAXED);
}

uint32_t NitroPort_OtelTraceSampleEvery(void)
{
    return __atomic_load_n(&sConfig.traceSampleEvery, __ATOMIC_RELAXED);
}

void NitroPort_OtelSetTraceSampleEvery(uint32_t every)
{
    otel_ensure_locks();
    __atomic_store_n(&sConfig.traceSampleEvery, every, __ATOMIC_RELEASE);
}

int NitroPort_OtelIsVerbose(void)
{
    return __atomic_load_n(&sConfig.verbose, __ATOMIC_RELAXED) != 0u ? 1 : 0;
}

void NitroPort_OtelSetVerbose(int enabled)
{
    otel_ensure_locks();
    __atomic_store_n(&sConfig.verbose, enabled ? 1u : 0u, __ATOMIC_RELEASE);
}

void NitroPort_OtelRequestGpuProfile(void)
{
    otel_ensure_locks();
    __atomic_store_n(&sConfig.gpuProfileNext, 1u, __ATOMIC_RELEASE);
}

int NitroPort_OtelConsumeGpuProfileRequest(void)
{
    if (!__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) return 0;
    return __atomic_exchange_n(&sConfig.gpuProfileNext, 0u, __ATOMIC_ACQ_REL) != 0u ? 1 : 0;
}

/* ------------------------------------------- Live Game & Runtime Context */

static int16_t clamp_i16(int32_t v)
{
    if (v > 32767) return 32767;
    if (v < -32768) return -32768;
    return (int16_t)v;
}

static void fill_log_ctx_locked(NitroOtelLogContext *dst)
{
    memset(dst, 0, sizeof(*dst));
    if (!sContext.hasGame && !sContext.hasRuntime) {
        return;
    }
    dst->valid = 1u;
    dst->inGame = sContext.game.inGame;
    dst->facing = sContext.game.facing;
    dst->moveMode = sContext.game.moveMode;
    dst->onRail = sContext.game.playerOnRail;
    dst->battleActive = sContext.game.battleActive;
    dst->battleMoveActive = sContext.game.battleMoveActive;
    dst->fastForward = sContext.runtime.fastForward;
    dst->zoneId = sContext.game.zoneId;
    dst->zoneParentId = sContext.game.zoneParentId;
    dst->zoneAreaId = sContext.game.zoneAreaId;
    dst->weatherId = sContext.game.weatherId;
    dst->battleMoveId = sContext.game.battleMoveId;
    dst->playerRotation = sContext.game.playerRotation;
    dst->railComponentId = sContext.game.railComponentId;
    dst->railFront = sContext.game.railFront;
    dst->railSide = sContext.game.railSide;
    dst->tileX = clamp_i16(sContext.game.playerTileX);
    dst->tileY = clamp_i16(sContext.game.playerTileY);
    dst->tileZ = clamp_i16(sContext.game.playerTileZ);
    dst->posX = sContext.game.playerPosX;
    dst->posY = sContext.game.playerPosY;
    dst->posZ = sContext.game.playerPosZ;
    copy_str(dst->scene, sizeof(dst->scene), sContext.game.scene[0] ? sContext.game.scene : "boot");
}

static void fill_span_ctx_locked(NitroOtelSpanContext *dst)
{
    int tenths;
    const char *spr;
    memset(dst, 0, sizeof(*dst));
    if (!sContext.hasGame && !sContext.hasRuntime) {
        return;
    }
    dst->valid = 1u;
    dst->inGame = sContext.game.inGame;
    dst->facing = sContext.game.facing;
    dst->moveMode = sContext.game.moveMode;
    dst->onRail = sContext.game.playerOnRail;
    dst->season = sContext.game.season;
    dst->timeOfDay = sContext.game.timeOfDay;
    dst->clockHour = sContext.game.clockHour;
    dst->clockMinute = sContext.game.clockMinute;
    dst->clockValid = sContext.game.clockValid;
    dst->battleActive = sContext.game.battleActive;
    dst->battleKind = sContext.game.battleKind;
    dst->battleStyle = sContext.game.battleStyle;
    dst->battleMoveActive = sContext.game.battleMoveActive;
    dst->battleSpriteCount = sContext.game.battleSpriteCount;
    dst->fieldVisibleActors = sContext.game.fieldActorVisible;
    dst->fastForward = sContext.runtime.fastForward;
    dst->stereoActive = sContext.runtime.stereoActive;
    dst->smooth3d = sContext.runtime.smooth3d;
    dst->wide = sContext.runtime.wide;
    dst->fps60 = sContext.runtime.fps60;
    dst->fieldEffect = sContext.runtime.fieldEffect;
    dst->lowerMenuOpen = sContext.runtime.lowerMenuOpen;
    dst->oamEngineA = sContext.runtime.oamEngineASprites;
    dst->oamEngineB = sContext.runtime.oamEngineBSprites;
    dst->batteryLevel = sContext.runtime.batteryLevel;
    dst->zoneId = sContext.game.zoneId;
    dst->zoneParentId = sContext.game.zoneParentId;
    dst->zoneAreaId = sContext.game.zoneAreaId;
    dst->weatherId = sContext.game.weatherId;
    dst->bgmId = sContext.game.bgmId;
    dst->battleMoveId = sContext.game.battleMoveId;
    tenths = (int)(sContext.runtime.speedMultiplier * 10.0 + 0.5);
    if (tenths < 1) tenths = 10;
    if (tenths > 65535) tenths = 65535;
    dst->speedTenths = (uint16_t)tenths;
    dst->playerRotation = sContext.game.playerRotation;
    dst->railComponentId = sContext.game.railComponentId;
    dst->railFront = sContext.game.railFront;
    dst->railSide = sContext.game.railSide;
    dst->tileX = clamp_i16(sContext.game.playerTileX);
    dst->tileY = clamp_i16(sContext.game.playerTileY);
    dst->tileZ = clamp_i16(sContext.game.playerTileZ);
    dst->posX = sContext.game.playerPosX;
    dst->posY = sContext.game.playerPosY;
    dst->posZ = sContext.game.playerPosZ;
    copy_str(dst->scene, sizeof(dst->scene), sContext.game.scene[0] ? sContext.game.scene : "boot");
    spr = sContext.game.battleActive ? sContext.game.battleSprites : sContext.game.fieldSprites;
    if (spr != NULL && spr[0] != '\0') {
        copy_str(dst->sprites, sizeof(dst->sprites), spr);
    }
    if (sContext.game.overlays[0] != '\0') {
        copy_str(dst->overlays, sizeof(dst->overlays), sContext.game.overlays);
    }
}

void NitroPort_OtelGetContext(NitroOtelContext *out)
{
    if (out == NULL) return;
    otel_ensure_locks();
    LightLock_Lock(&sLock);
    *out = sContext;
    LightLock_Unlock(&sLock);
}

void NitroPort_OtelUpdateGameContext(const NitroOtelGameContext *gameCtx)
{
    NitroOtelGameContext prev;
    NitroOtelGameContext cur;
    int hadPrev;

    if (gameCtx == NULL) return;
    otel_ensure_locks();
    cur = *gameCtx;
    if (cur.scene[0] == '\0') {
        copy_str(cur.scene, sizeof(cur.scene), cur.inGame ? "overworld" : "boot");
    }

    LightLock_Lock(&sLock);
    hadPrev = sContext.hasGame;
    prev = sContext.game;
    /* Preserve live battle sprite & move-animation state owned by battle view hooks
     * while battle remains active; clear automatically when leaving battle. */
    if (cur.battleActive) {
        if (cur.battleSprites[0] == '\0' && prev.battleSprites[0] != '\0') {
            copy_str(cur.battleSprites, sizeof(cur.battleSprites), prev.battleSprites);
            cur.battleSpriteCount = prev.battleSpriteCount;
        }
        if (!cur.battleMoveActive && prev.battleMoveActive) {
            cur.battleMoveActive = prev.battleMoveActive;
            cur.battleMoveId = prev.battleMoveId;
            cur.battleMoveAttacker = prev.battleMoveAttacker;
            cur.battleMoveTarget = prev.battleMoveTarget;
            cur.battleMoveVariant = prev.battleMoveVariant;
        }
        if (cur.battleEffectId == 0u && prev.battleEffectId != 0u) {
            cur.battleEffectId = prev.battleEffectId;
        }
    }
    sContext.game = cur;
    sContext.hasGame = 1u;
    LightLock_Unlock(&sLock);

    if (!cur.battleActive && sActiveMoveSpanOpen) {
        NitroPort_OtelBattleMoveEnd();
    }
    if (!cur.battleActive && sActiveBattleSpanOpen) {
        NitroPort_OtelBattleEnd("unknown", 0u);
    }

    if (!hadPrev) {
        return;
    }

    if (prev.inGame && cur.inGame && cur.zoneId != prev.zoneId && cur.zoneId != sLastLoggedZoneId) {
        NitroPort_OtelZoneChange(cur.zoneId, prev.zoneId);
    }
    if (prev.scene[0] != '\0' && cur.scene[0] != '\0' && strcmp(prev.scene, cur.scene) != 0) {
        NitroOtelSpanRecord sp;
        NitroOtelAttr attrs[3];
        uint8_t n = 0;
        char body[96];
        NitroPort_OtelSpanInit(&sp, "bw2.context.scene_change", NITRO_OTEL_SPAN_INTERNAL);
        NitroPort_OtelSpanAttrStr(&sp, "game.scene.prev", prev.scene);
        if (cur.overlays[0] != '\0') {
            NitroPort_OtelSpanAttrStr(&sp, "game.overlays", cur.overlays);
        }
        NitroPort_OtelScopePush(sp.traceId, sp.spanId);
        NitroOtel_AttrStr(&attrs[n++], "game.scene", cur.scene);
        NitroOtel_AttrStr(&attrs[n++], "game.scene.prev", prev.scene);
        if (cur.overlays[0] != '\0') {
            NitroOtel_AttrStr(&attrs[n++], "game.overlays", cur.overlays);
        }
        _snprintf_r(_REENT, body, sizeof(body), "scene changed %s -> %s", prev.scene, cur.scene);
        NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_DEBUG, "game.scene", body, attrs, n);
        NitroPort_OtelScopePop();
        NitroPort_OtelSpanEnd(&sp);
    }
    if (prev.inGame && cur.inGame && cur.weatherId != prev.weatherId) {
        NitroOtelSpanRecord sp;
        NitroOtelAttr attrs[3];
        char body[96];
        const char *prevW = NitroOtel_WeatherName(prev.weatherId);
        const char *curW = NitroOtel_WeatherName(cur.weatherId);
        NitroPort_OtelSpanInit(&sp, "bw2.context.weather_change", NITRO_OTEL_SPAN_INTERNAL);
        NitroPort_OtelSpanAttrStr(&sp, "game.weather.prev", prevW);
        NitroPort_OtelSpanAttrInt(&sp, "game.weather.id", (int64_t)cur.weatherId);
        NitroPort_OtelScopePush(sp.traceId, sp.spanId);
        NitroOtel_AttrStr(&attrs[0], "game.weather", curW);
        NitroOtel_AttrStr(&attrs[1], "game.weather.prev", prevW);
        NitroOtel_AttrInt(&attrs[2], "game.weather.id", (int64_t)cur.weatherId);
        _snprintf_r(_REENT, body, sizeof(body), "weather changed %s -> %s", prevW, curW);
        NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_DEBUG, "game.world", body, attrs, 3u);
        NitroPort_OtelScopePop();
        NitroPort_OtelSpanEnd(&sp);
    }
    if (prev.inGame && cur.inGame && cur.moveMode != prev.moveMode) {
        NitroOtelAttr attrs[2];
        char body[80];
        const char *prevM = NitroOtel_MoveModeName(prev.moveMode);
        const char *curM = NitroOtel_MoveModeName(cur.moveMode);
        NitroOtel_AttrStr(&attrs[0], "game.player.move_mode", curM);
        NitroOtel_AttrStr(&attrs[1], "game.player.move_mode_prev", prevM);
        _snprintf_r(_REENT, body, sizeof(body), "move mode changed %s -> %s", prevM, curM);
        NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_DEBUG, "game.world", body, attrs, 2u);
    }
    if (prev.inGame && cur.inGame && cur.bgmId != prev.bgmId && cur.bgmId != 0u) {
        NitroOtelAttr attrs[2];
        char body[80];
        NitroOtel_AttrInt(&attrs[0], "audio.bgm.id", (int64_t)cur.bgmId);
        NitroOtel_AttrInt(&attrs[1], "audio.bgm.prev_id", (int64_t)prev.bgmId);
        _snprintf_r(_REENT, body, sizeof(body), "bgm changed %u -> %u",
                    (unsigned)prev.bgmId, (unsigned)cur.bgmId);
        NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_DEBUG, "audio.bgm", body, attrs, 2u);
    }
    if (!prev.battleActive && cur.battleActive && !sActiveBattleSpanOpen) {
        NitroPort_OtelBattleStart(cur.battleKind, cur.battleStyle, cur.battleOppCount,
                                  cur.battleTrainer0, cur.battleTrainer1, cur.battleLeadSpecies);
    } else if (prev.battleActive && !cur.battleActive && sActiveBattleSpanOpen) {
        NitroPort_OtelBattleEnd("unknown", 0u);
    }
}

/* ---- Per-frame Exact Position & Map Telemetry ---- */

static int sPosTracked;
static uint16_t sPrevPosZone;
static int32_t sPrevTileX, sPrevTileY, sPrevTileZ;
static int32_t sPrevPosX, sPrevPosY, sPrevPosZ;
static uint8_t sPrevFacing;
static uint8_t sPrevOnRail;
static uint16_t sPrevRailComp, sPrevRailFront;
static int16_t sPrevRailSide;
static int sPosMovingSubtile;
static uint8_t sPosIdleFrames;

void NitroPort_OtelUpdatePlayerPosition(uint16_t zoneId, uint16_t zoneParentId,
                                        uint16_t zoneAreaId, uint16_t zonePlaceNameId,
                                        int32_t posX, int32_t posY, int32_t posZ,
                                        uint8_t facing, uint16_t rotation, uint8_t moveMode,
                                        uint8_t onRail, uint16_t railComp,
                                        uint16_t railFront, int16_t railSide)
{
    int32_t tileX, tileY, tileZ;
    int changed = 0;

    if (!__atomic_load_n(&sConfig.verbose, __ATOMIC_RELAXED)) {
        return;
    }
    tileX = posX >> 16;
    tileY = posY >> 16;
    tileZ = posZ >> 16;

    otel_ensure_locks();
    LightLock_Lock(&sLock);
    if (!sContext.hasGame || !sContext.game.inGame ||
        sContext.game.zoneId != zoneId ||
        sContext.game.zoneParentId != zoneParentId ||
        sContext.game.zoneAreaId != zoneAreaId ||
        sContext.game.zonePlaceNameId != zonePlaceNameId ||
        sContext.game.playerPosX != posX ||
        sContext.game.playerPosY != posY ||
        sContext.game.playerPosZ != posZ ||
        sContext.game.facing != facing ||
        sContext.game.playerRotation != rotation ||
        sContext.game.moveMode != moveMode ||
        sContext.game.playerOnRail != onRail ||
        sContext.game.railComponentId != railComp ||
        sContext.game.railFront != railFront ||
        sContext.game.railSide != railSide) {
        sContext.hasGame = 1u;
        sContext.game.inGame = 1u;
        sContext.game.zoneId = zoneId;
        sContext.game.zoneParentId = zoneParentId;
        sContext.game.zoneAreaId = zoneAreaId;
        sContext.game.zonePlaceNameId = zonePlaceNameId;
        sContext.game.playerTileX = tileX;
        sContext.game.playerTileY = tileY;
        sContext.game.playerTileZ = tileZ;
        sContext.game.playerPosX = posX;
        sContext.game.playerPosY = posY;
        sContext.game.playerPosZ = posZ;
        sContext.game.facing = facing;
        sContext.game.playerRotation = rotation;
        sContext.game.moveMode = moveMode;
        sContext.game.playerOnRail = onRail;
        sContext.game.railComponentId = railComp;
        sContext.game.railFront = railFront;
        sContext.game.railSide = railSide;
        changed = 1;
    }
    LightLock_Unlock(&sLock);

    if (!sPosTracked || sPrevPosZone != zoneId) {
        sPosTracked = 1;
        sPrevPosZone = zoneId;
        sPrevTileX = tileX;
        sPrevTileY = tileY;
        sPrevTileZ = tileZ;
        sPrevPosX = posX;
        sPrevPosY = posY;
        sPrevPosZ = posZ;
        sPrevFacing = facing;
        sPrevOnRail = onRail;
        sPrevRailComp = railComp;
        sPrevRailFront = railFront;
        sPrevRailSide = railSide;
        sPosMovingSubtile = 0;
        sPosIdleFrames = 0;
        return;
    }

    if (!changed) {
        /* BW2 updates player coordinates at 30 Hz while OnFrame runs at 60 Hz;
         * require 4 consecutive unchanged frames before logging a true stop. */
        if (sPosMovingSubtile && ++sPosIdleFrames >= 4u) {
            NitroOtelAttr attrs[2];
            sPosMovingSubtile = 0;
            sPosIdleFrames = 0;
            NitroOtel_AttrStr(&attrs[0], "game.position.change", "settle");
            NitroOtel_AttrInt(&attrs[1], "game.player.rotation", (int64_t)rotation);
            NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "game.position", attrs, 2u,
                                    "player settled zone=%u tile=(%ld,%ld,%ld) world=(%.2f,%.2f,%.2f) facing=%s",
                                    (unsigned)zoneId, (long)tileX, (long)tileY, (long)tileZ,
                                    (double)posX / 4096.0, (double)posY / 4096.0, (double)posZ / 4096.0,
                                    NitroOtel_FacingName(facing));
        }
        return;
    }
    sPosIdleFrames = 0;

    {
        int tileMoved = (tileX != sPrevTileX || tileY != sPrevTileY || tileZ != sPrevTileZ);
        int railMoved = (onRail != sPrevOnRail) ||
                        (onRail && (railComp != sPrevRailComp || railFront != sPrevRailFront || railSide != sPrevRailSide));
        if (tileMoved || railMoved) {
            NitroOtelAttr attrs[5];
            uint8_t n = 0;
            LightLock_Lock(&sLock);
            sMetrics.totalPlayerSteps++;
            LightLock_Unlock(&sLock);
            NitroOtel_AttrStr(&attrs[n++], "game.position.change", railMoved && !tileMoved ? "rail" : "tile");
            NitroOtel_AttrInt(&attrs[n++], "game.player.prev_x", (int64_t)sPrevTileX);
            NitroOtel_AttrInt(&attrs[n++], "game.player.prev_z", (int64_t)sPrevTileZ);
            NitroOtel_AttrInt(&attrs[n++], "game.player.rotation", (int64_t)rotation);
            if (zonePlaceNameId != 0u) {
                NitroOtel_AttrInt(&attrs[n++], "game.zone.place_name_id", (int64_t)zonePlaceNameId);
            }
            if (onRail) {
                NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_DEBUG, "game.position", attrs, n,
                                        "player moved zone=%u rail=(%u,%u,%d) tile=(%ld,%ld,%ld) world=(%.2f,%.2f,%.2f) facing=%s mode=%s",
                                        (unsigned)zoneId, (unsigned)railComp, (unsigned)railFront, (int)railSide,
                                        (long)tileX, (long)tileY, (long)tileZ,
                                        (double)posX / 4096.0, (double)posY / 4096.0, (double)posZ / 4096.0,
                                        NitroOtel_FacingName(facing), NitroOtel_MoveModeName(moveMode));
            } else {
                NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_DEBUG, "game.position", attrs, n,
                                        "player moved zone=%u tile=(%ld,%ld,%ld) world=(%.2f,%.2f,%.2f) facing=%s mode=%s",
                                        (unsigned)zoneId, (long)tileX, (long)tileY, (long)tileZ,
                                        (double)posX / 4096.0, (double)posY / 4096.0, (double)posZ / 4096.0,
                                        NitroOtel_FacingName(facing), NitroOtel_MoveModeName(moveMode));
            }
            sPrevTileX = tileX;
            sPrevTileY = tileY;
            sPrevTileZ = tileZ;
            sPrevOnRail = onRail;
            sPrevRailComp = railComp;
            sPrevRailFront = railFront;
            sPrevRailSide = railSide;
            sPrevFacing = facing;
            sPrevPosX = posX;
            sPrevPosY = posY;
            sPrevPosZ = posZ;
            sPosMovingSubtile = 1;
        } else if (facing != sPrevFacing) {
            NitroOtelAttr attrs[3];
            NitroOtel_AttrStr(&attrs[0], "game.position.change", "facing");
            NitroOtel_AttrStr(&attrs[1], "game.player.prev_facing", NitroOtel_FacingName(sPrevFacing));
            NitroOtel_AttrInt(&attrs[2], "game.player.rotation", (int64_t)rotation);
            NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "game.position", attrs, 3u,
                                    "player turned zone=%u tile=(%ld,%ld,%ld) world=(%.2f,%.2f,%.2f) facing=%s->%s",
                                    (unsigned)zoneId, (long)tileX, (long)tileY, (long)tileZ,
                                    (double)posX / 4096.0, (double)posY / 4096.0, (double)posZ / 4096.0,
                                    NitroOtel_FacingName(sPrevFacing), NitroOtel_FacingName(facing));
            sPrevFacing = facing;
            sPrevPosX = posX;
            sPrevPosY = posY;
            sPrevPosZ = posZ;
        } else if (posX != sPrevPosX || posY != sPrevPosY || posZ != sPrevPosZ) {
            sPrevPosX = posX;
            sPrevPosY = posY;
            sPrevPosZ = posZ;
            sPosMovingSubtile = 1;
        }
    }
}

/* ---- Comprehensive Player Input & Hardware Input Telemetry ---- */

static const char *input_source_name(uint8_t src)
{
    switch (src) {
    case NITRO_OTEL_INPUT_SRC_SCRIPT:     return "script";
    case NITRO_OTEL_INPUT_SRC_LOWER_MENU: return "lower_menu";
    default:                              return "physical";
    }
}

/* Logical 14-bit digital button mask: bits 0..11 match DS/3DS KEY_A..KEY_Y,
 * bit 12 = ZL, bit 13 = ZR. */
static uint32_t build_digital_mask(const NitroOtelInputState *st)
{
    uint32_t m = (uint32_t)(st->raw3dsHeld & 0x0FFFu);
    if (st->source == NITRO_OTEL_INPUT_SRC_SCRIPT) {
        m |= (uint32_t)(st->dsHeld & 0x0FFFu);
    }
    if (st->raw3dsHeld & KEY_ZL) m |= (1u << 12);
    if (st->raw3dsHeld & KEY_ZR) m |= (1u << 13);
    return m;
}

static void format_button_mask(uint32_t mask, char *out, size_t cap)
{
    static const char *const kNames[14] = {
        "A", "B", "SELECT", "START", "DRIGHT", "DLEFT", "DUP", "DDOWN",
        "R", "L", "X", "Y", "ZL", "ZR"
    };
    size_t pos = 0;
    int i;
    if (cap == 0) return;
    out[0] = '\0';
    for (i = 0; i < 14; i++) {
        if (mask & (1u << i)) {
            const char *nm = kNames[i];
            size_t len = strlen(nm);
            if (pos > 0 && pos + 1 < cap) {
                out[pos++] = ',';
            }
            if (pos + len >= cap) break;
            memcpy(out + pos, nm, len);
            pos += len;
        }
    }
    if (pos == 0) {
        copy_str(out, cap, "none");
    } else {
        out[pos] = '\0';
    }
}

static const char *analog_direction(int16_t x, int16_t y, int deadzone)
{
    int ax = x < 0 ? -x : x;
    int ay = y < 0 ? -y : y;
    int sx, sy;
    if (ax < deadzone && ay < deadzone) return "center";
    sx = (ax >= deadzone) ? (x > 0 ? 1 : -1) : 0;
    sy = (ay >= deadzone) ? (y > 0 ? 1 : -1) : 0;
    if (sy > 0 && sx > 0) return "up_right";
    if (sy > 0 && sx < 0) return "up_left";
    if (sy < 0 && sx > 0) return "down_right";
    if (sy < 0 && sx < 0) return "down_left";
    if (sy > 0) return "up";
    if (sy < 0) return "down";
    if (sx > 0) return "right";
    return "left";
}

typedef struct OtelAnalogTracker {
    int active;
    int16_t lastX;
    int16_t lastY;
    const char *lastDir;
} OtelAnalogTracker;

static void track_analog(OtelAnalogTracker *tr, const char *stickName, const char *srcName,
                         int16_t x, int16_t y, int deadzone, double maxAxis)
{
    int ax = x < 0 ? -x : x;
    int ay = y < 0 ? -y : y;
    int nowActive = (ax >= deadzone || ay >= deadzone);
    const char *dir = analog_direction(x, y, deadzone);

    if (!nowActive && !tr->active) {
        return;
    }
    if (!tr->active && nowActive) {
        NitroOtelAttr attrs[8];
        tr->active = 1;
        tr->lastX = x;
        tr->lastY = y;
        tr->lastDir = dir;
        NitroOtel_AttrStr(&attrs[0], "input.type", stickName);
        NitroOtel_AttrStr(&attrs[1], "input.action", "engage");
        NitroOtel_AttrStr(&attrs[2], "input.source", srcName);
        NitroOtel_AttrInt(&attrs[3], "input.analog.x", (int64_t)x);
        NitroOtel_AttrInt(&attrs[4], "input.analog.y", (int64_t)y);
        NitroOtel_AttrDbl(&attrs[5], "input.analog.norm_x", (double)x / maxAxis);
        NitroOtel_AttrDbl(&attrs[6], "input.analog.norm_y", (double)y / maxAxis);
        NitroOtel_AttrStr(&attrs[7], "input.analog.direction", dir);
        NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "input.analog", attrs, 8u,
                                "%s engage (%d,%d) dir=%s", stickName, (int)x, (int)y, dir);
    } else if (tr->active && !nowActive) {
        NitroOtelAttr attrs[6];
        tr->active = 0;
        tr->lastX = 0;
        tr->lastY = 0;
        tr->lastDir = "center";
        NitroOtel_AttrStr(&attrs[0], "input.type", stickName);
        NitroOtel_AttrStr(&attrs[1], "input.action", "release");
        NitroOtel_AttrStr(&attrs[2], "input.source", srcName);
        NitroOtel_AttrInt(&attrs[3], "input.analog.x", 0);
        NitroOtel_AttrInt(&attrs[4], "input.analog.y", 0);
        NitroOtel_AttrStr(&attrs[5], "input.analog.direction", "center");
        NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "input.analog", attrs, 6u,
                                "%s release", stickName);
    } else {
        int dx = (int)x - (int)tr->lastX;
        int dy = (int)y - (int)tr->lastY;
        if (dx < 0) dx = -dx;
        if (dy < 0) dy = -dy;
        if (dir != tr->lastDir || (dx + dy) >= 32) {
            NitroOtelAttr attrs[8];
            tr->lastX = x;
            tr->lastY = y;
            tr->lastDir = dir;
            NitroOtel_AttrStr(&attrs[0], "input.type", stickName);
            NitroOtel_AttrStr(&attrs[1], "input.action", "move");
            NitroOtel_AttrStr(&attrs[2], "input.source", srcName);
            NitroOtel_AttrInt(&attrs[3], "input.analog.x", (int64_t)x);
            NitroOtel_AttrInt(&attrs[4], "input.analog.y", (int64_t)y);
            NitroOtel_AttrDbl(&attrs[5], "input.analog.norm_x", (double)x / maxAxis);
            NitroOtel_AttrDbl(&attrs[6], "input.analog.norm_y", (double)y / maxAxis);
            NitroOtel_AttrStr(&attrs[7], "input.analog.direction", dir);
            NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "input.analog", attrs, 8u,
                                    "%s move (%d,%d) dir=%s", stickName, (int)x, (int)y, dir);
        }
    }
}

static int sInputInit;
static uint32_t sPrevBtnMask;
static uint64_t sBtnPressNs[14];
static uint8_t sPrevTouchDown;
static uint64_t sTouchStartNs;
static uint16_t sTouchStartDsX, sTouchStartDsY;
static uint16_t sTouchLastDsX, sTouchLastDsY;
static uint16_t sTouchLastRawX, sTouchLastRawY;
static uint32_t sTouchDragPx;
static OtelAnalogTracker sCpadTracker;
static OtelAnalogTracker sCstickTracker;
static int sPrevSliderValid;
static float sPrevSlider3d;
static int sPrevVolumeValid;
static uint8_t sPrevVolume;
static int sPrevLidValid;
static uint8_t sPrevLidClosed;

void NitroPort_OtelRecordInput(const NitroOtelInputState *state)
{
    uint32_t curMask, pressed, released;
    uint64_t nowNs;
    const char *srcName;

    if (state == NULL || !__atomic_load_n(&sConfig.verbose, __ATOMIC_RELAXED)) return;
    otel_ensure_locks();
    srcName = input_source_name(state->source);
    curMask = build_digital_mask(state);
    nowNs = NitroPort_OtelNowUnixNano();

    if (!sInputInit) {
        sInputInit = 1;
        sPrevBtnMask = curMask;
        sPrevTouchDown = state->touchDown ? 1u : 0u;
        if (state->sliderValid) {
            sPrevSliderValid = 1;
            sPrevSlider3d = state->slider3d;
        }
        if (state->volumeValid) {
            sPrevVolumeValid = 1;
            sPrevVolume = state->volumeLevel;
        }
        if (state->lidValid) {
            sPrevLidValid = 1;
            sPrevLidClosed = state->lidClosed ? 1u : 0u;
        }
        return;
    }

    /* 1. Digital buttons (DS 12-button pad + 3DS ZL/ZR) */
    pressed = curMask & ~sPrevBtnMask;
    released = sPrevBtnMask & ~curMask;
    if (pressed != 0u) {
        char pBuf[64], hBuf[64];
        NitroOtelAttr attrs[6];
        int i, pCount = 0;
        for (i = 0; i < 14; i++) {
            if (pressed & (1u << i)) {
                sBtnPressNs[i] = nowNs;
                pCount++;
            }
        }
        LightLock_Lock(&sLock);
        sMetrics.totalInputButtons += (uint64_t)pCount;
        LightLock_Unlock(&sLock);
        format_button_mask(pressed, pBuf, sizeof(pBuf));
        format_button_mask(curMask, hBuf, sizeof(hBuf));
        NitroOtel_AttrStr(&attrs[0], "input.type", "button");
        NitroOtel_AttrStr(&attrs[1], "input.action", "press");
        NitroOtel_AttrStr(&attrs[2], "input.source", srcName);
        NitroOtel_AttrStr(&attrs[3], "input.buttons", pBuf);
        NitroOtel_AttrStr(&attrs[4], "input.held", hBuf);
        NitroOtel_AttrInt(&attrs[5], "input.mask", (int64_t)curMask);
        NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_DEBUG, "input.button", attrs, 6u,
                                "button press [%s] (held=%s src=%s)", pBuf, hBuf, srcName);
    }
    if (released != 0u) {
        char rBuf[64], hBuf[64];
        NitroOtelAttr attrs[7];
        int i;
        uint64_t maxDurNs = 0;
        for (i = 0; i < 14; i++) {
            if ((released & (1u << i)) && sBtnPressNs[i] > 0 && nowNs >= sBtnPressNs[i]) {
                uint64_t d = nowNs - sBtnPressNs[i];
                if (d > maxDurNs) maxDurNs = d;
                sBtnPressNs[i] = 0;
            }
        }
        format_button_mask(released, rBuf, sizeof(rBuf));
        format_button_mask(curMask, hBuf, sizeof(hBuf));
        NitroOtel_AttrStr(&attrs[0], "input.type", "button");
        NitroOtel_AttrStr(&attrs[1], "input.action", "release");
        NitroOtel_AttrStr(&attrs[2], "input.source", srcName);
        NitroOtel_AttrStr(&attrs[3], "input.buttons", rBuf);
        NitroOtel_AttrStr(&attrs[4], "input.held", hBuf);
        NitroOtel_AttrInt(&attrs[5], "input.mask", (int64_t)curMask);
        NitroOtel_AttrDbl(&attrs[6], "input.duration_ms", (double)maxDurNs / 1e6);
        NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "input.button", attrs, 7u,
                                "button release [%s] (held=%s dur=%.1fms)",
                                rBuf, hBuf, (double)maxDurNs / 1e6);
    }
    sPrevBtnMask = curMask;

    /* 2. Touchscreen taps, drags & releases (both DS 256x192 & 3DS 320x240 coords) */
    if (state->touchDown && !sPrevTouchDown) {
        NitroOtelAttr attrs[8];
        sPrevTouchDown = 1u;
        sTouchStartNs = nowNs;
        sTouchStartDsX = state->touchDsX;
        sTouchStartDsY = state->touchDsY;
        sTouchLastDsX = state->touchDsX;
        sTouchLastDsY = state->touchDsY;
        sTouchLastRawX = state->touchRawX;
        sTouchLastRawY = state->touchRawY;
        sTouchDragPx = 0u;
        LightLock_Lock(&sLock);
        sMetrics.totalInputTaps++;
        LightLock_Unlock(&sLock);
        NitroOtel_AttrStr(&attrs[0], "input.type", "touch");
        NitroOtel_AttrStr(&attrs[1], "input.action", "down");
        NitroOtel_AttrStr(&attrs[2], "input.source", srcName);
        NitroOtel_AttrInt(&attrs[3], "input.touch.x", (int64_t)state->touchDsX);
        NitroOtel_AttrInt(&attrs[4], "input.touch.y", (int64_t)state->touchDsY);
        NitroOtel_AttrInt(&attrs[5], "input.touch.raw_x", (int64_t)state->touchRawX);
        NitroOtel_AttrInt(&attrs[6], "input.touch.raw_y", (int64_t)state->touchRawY);
        NitroOtel_AttrBool(&attrs[7], "input.touch.lower_menu", state->lowerMenuTouch ? 1 : 0);
        NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_DEBUG, "input.touch", attrs, 8u,
                                "touch down ds=(%u,%u) raw=(%u,%u) src=%s",
                                (unsigned)state->touchDsX, (unsigned)state->touchDsY,
                                (unsigned)state->touchRawX, (unsigned)state->touchRawY, srcName);
    } else if (state->touchDown && sPrevTouchDown) {
        int dx = (int)state->touchDsX - (int)sTouchLastDsX;
        int dy = (int)state->touchDsY - (int)sTouchLastDsY;
        int dist = (dx < 0 ? -dx : dx) + (dy < 0 ? -dy : dy);
        if (dist >= 4) {
            NitroOtelAttr attrs[9];
            sTouchDragPx += (uint32_t)dist;
            sTouchLastDsX = state->touchDsX;
            sTouchLastDsY = state->touchDsY;
            sTouchLastRawX = state->touchRawX;
            sTouchLastRawY = state->touchRawY;
            NitroOtel_AttrStr(&attrs[0], "input.type", "touch");
            NitroOtel_AttrStr(&attrs[1], "input.action", "move");
            NitroOtel_AttrStr(&attrs[2], "input.source", srcName);
            NitroOtel_AttrInt(&attrs[3], "input.touch.x", (int64_t)state->touchDsX);
            NitroOtel_AttrInt(&attrs[4], "input.touch.y", (int64_t)state->touchDsY);
            NitroOtel_AttrInt(&attrs[5], "input.touch.raw_x", (int64_t)state->touchRawX);
            NitroOtel_AttrInt(&attrs[6], "input.touch.raw_y", (int64_t)state->touchRawY);
            NitroOtel_AttrInt(&attrs[7], "input.touch.dx", (int64_t)dx);
            NitroOtel_AttrInt(&attrs[8], "input.touch.dy", (int64_t)dy);
            NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "input.touch", attrs, 9u,
                                    "touch move ds=(%u,%u) delta=(%d,%d)",
                                    (unsigned)state->touchDsX, (unsigned)state->touchDsY, dx, dy);
        }
    } else if (!state->touchDown && sPrevTouchDown) {
        NitroOtelAttr attrs[11];
        double durMs = (sTouchStartNs > 0 && nowNs >= sTouchStartNs)
                       ? ((double)(nowNs - sTouchStartNs) / 1e6) : 0.0;
        sPrevTouchDown = 0u;
        NitroOtel_AttrStr(&attrs[0], "input.type", "touch");
        NitroOtel_AttrStr(&attrs[1], "input.action", "up");
        NitroOtel_AttrStr(&attrs[2], "input.source", srcName);
        NitroOtel_AttrInt(&attrs[3], "input.touch.x", (int64_t)sTouchLastDsX);
        NitroOtel_AttrInt(&attrs[4], "input.touch.y", (int64_t)sTouchLastDsY);
        NitroOtel_AttrInt(&attrs[5], "input.touch.raw_x", (int64_t)sTouchLastRawX);
        NitroOtel_AttrInt(&attrs[6], "input.touch.raw_y", (int64_t)sTouchLastRawY);
        NitroOtel_AttrInt(&attrs[7], "input.touch.start_x", (int64_t)sTouchStartDsX);
        NitroOtel_AttrInt(&attrs[8], "input.touch.start_y", (int64_t)sTouchStartDsY);
        NitroOtel_AttrDbl(&attrs[9], "input.touch.duration_ms", durMs);
        NitroOtel_AttrInt(&attrs[10], "input.touch.drag_px", (int64_t)sTouchDragPx);
        NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "input.touch", attrs, 11u,
                                "touch up ds=(%u,%u) dur=%.1fms drag=%lupx",
                                (unsigned)sTouchLastDsX, (unsigned)sTouchLastDsY,
                                durMs, (unsigned long)sTouchDragPx);
    }

    /* 3. Analog Circle Pad & New 3DS C-Stick */
    if (state->source == NITRO_OTEL_INPUT_SRC_PHYSICAL) {
        track_analog(&sCpadTracker, "circle_pad", srcName, state->cpadX, state->cpadY, 24, 156.0);
        track_analog(&sCstickTracker, "c_stick", srcName, state->cstickX, state->cstickY, 24, 146.0);
    }

    /* 4. Hardware sliders & shell/lid inputs */
    if (state->sliderValid) {
        float diff = state->slider3d - sPrevSlider3d;
        if (diff < 0.0f) diff = -diff;
        if (!sPrevSliderValid) {
            sPrevSliderValid = 1;
            sPrevSlider3d = state->slider3d;
        } else if (diff >= 0.05f ||
                   (state->slider3d == 0.0f && sPrevSlider3d != 0.0f) ||
                   (state->slider3d >= 0.99f && sPrevSlider3d < 0.99f)) {
            NitroOtelAttr attrs[4];
            NitroOtel_AttrStr(&attrs[0], "input.type", "slider_3d");
            NitroOtel_AttrStr(&attrs[1], "input.action", "change");
            NitroOtel_AttrDbl(&attrs[2], "input.slider.value", (double)state->slider3d);
            NitroOtel_AttrDbl(&attrs[3], "input.slider.prev_value", (double)sPrevSlider3d);
            NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_DEBUG, "input.hardware", attrs, 4u,
                                    "3d slider changed %.2f -> %.2f",
                                    (double)sPrevSlider3d, (double)state->slider3d);
            sPrevSlider3d = state->slider3d;
        }
    }
    if (state->volumeValid) {
        if (!sPrevVolumeValid) {
            sPrevVolumeValid = 1;
            sPrevVolume = state->volumeLevel;
        } else if (state->volumeLevel != sPrevVolume) {
            NitroOtelAttr attrs[4];
            NitroOtel_AttrStr(&attrs[0], "input.type", "volume_slider");
            NitroOtel_AttrStr(&attrs[1], "input.action", "change");
            NitroOtel_AttrInt(&attrs[2], "input.volume.level", (int64_t)state->volumeLevel);
            NitroOtel_AttrInt(&attrs[3], "input.volume.prev_level", (int64_t)sPrevVolume);
            NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_DEBUG, "input.hardware", attrs, 4u,
                                    "volume slider changed %u -> %u",
                                    (unsigned)sPrevVolume, (unsigned)state->volumeLevel);
            sPrevVolume = state->volumeLevel;
        }
    }
    if (state->lidValid) {
        uint8_t closed = state->lidClosed ? 1u : 0u;
        if (!sPrevLidValid) {
            sPrevLidValid = 1;
            sPrevLidClosed = closed;
        } else if (closed != sPrevLidClosed) {
            NitroOtelAttr attrs[3];
            NitroOtel_AttrStr(&attrs[0], "input.type", "lid");
            NitroOtel_AttrStr(&attrs[1], "input.action", closed ? "close" : "open");
            NitroOtel_AttrBool(&attrs[2], "input.lid.closed", closed);
            NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_INFO, "input.hardware", attrs, 3u,
                                    "3ds lid %s", closed ? "closed" : "opened");
            sPrevLidClosed = closed;
        }
    }
}

void NitroPort_OtelZoneChange(uint16_t zoneId, uint16_t prevZoneId)
{
    NitroOtelSpanRecord sp;
    NitroOtelAttr attrs[2];
    char body[80];

    otel_ensure_locks();
    sLastLoggedZoneId = zoneId;
    NitroPort_OtelSpanInit(&sp, "bw2.context.zone_change", NITRO_OTEL_SPAN_INTERNAL);
    NitroPort_OtelSpanAttrInt(&sp, "game.zone.id", (int64_t)zoneId);
    NitroPort_OtelSpanAttrInt(&sp, "game.zone.prev_id", (int64_t)prevZoneId);
    NitroPort_OtelScopePush(sp.traceId, sp.spanId);
    NitroOtel_AttrInt(&attrs[0], "game.zone.id", (int64_t)zoneId);
    NitroOtel_AttrInt(&attrs[1], "game.zone.prev_id", (int64_t)prevZoneId);
    _snprintf_r(_REENT, body, sizeof(body), "zone changed %u -> %u",
                (unsigned)prevZoneId, (unsigned)zoneId);
    NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_INFO, "game.zone", body, attrs, 2u);
    NitroPort_OtelScopePop();
    NitroPort_OtelSpanEnd(&sp);
}

void NitroPort_OtelBattleStart(uint8_t kind, uint8_t style, uint8_t oppCount,
                               uint16_t trainer0, uint16_t trainer1, uint16_t leadSpecies)
{
    NitroOtelAttr attrs[7];
    uint8_t n = 0;
    char body[128];
    const char *kindStr = NitroOtel_BattleKindName(kind);
    const char *styleStr = NitroOtel_BattleStyleName(style);

    otel_ensure_locks();
    if (sActiveBattleSpanOpen) {
        NitroPort_OtelBattleEnd("interrupted", 0u);
    }
    LightLock_Lock(&sLock);
    sContext.game.battleActive = 1u;
    sContext.game.battleKind = kind;
    sContext.game.battleStyle = style;
    sContext.game.battleOppCount = oppCount;
    sContext.game.battleTrainer0 = trainer0;
    sContext.game.battleTrainer1 = trainer1;
    sContext.game.battleLeadSpecies = leadSpecies;
    sContext.hasGame = 1u;
    LightLock_Unlock(&sLock);

    NitroPort_OtelSpanInit(&sActiveBattleSpan, "bw2.battle", NITRO_OTEL_SPAN_INTERNAL);
    NitroPort_OtelSpanAttrStr(&sActiveBattleSpan, "game.battle.kind", kindStr);
    NitroPort_OtelSpanAttrStr(&sActiveBattleSpan, "game.battle.style", styleStr);
    NitroPort_OtelSpanAttrInt(&sActiveBattleSpan, "game.battle.opponent_count", (int64_t)oppCount);
    if (trainer0 != 0u) {
        NitroPort_OtelSpanAttrInt(&sActiveBattleSpan, "game.battle.trainer_id", (int64_t)trainer0);
    }
    if (trainer1 != 0u) {
        NitroPort_OtelSpanAttrInt(&sActiveBattleSpan, "game.battle.trainer2_id", (int64_t)trainer1);
    }
    if (leadSpecies != 0u) {
        NitroPort_OtelSpanAttrInt(&sActiveBattleSpan, "game.battle.lead_species", (int64_t)leadSpecies);
    }
    NitroPort_OtelScopePush(sActiveBattleSpan.traceId, sActiveBattleSpan.spanId);
    sActiveBattleSpanOpen = 1;

    NitroOtel_AttrStr(&attrs[n++], "game.battle.phase", "start");
    NitroOtel_AttrStr(&attrs[n++], "game.battle.kind", kindStr);
    NitroOtel_AttrStr(&attrs[n++], "game.battle.style", styleStr);
    NitroOtel_AttrInt(&attrs[n++], "game.battle.opponent_count", (int64_t)oppCount);
    if (trainer0 != 0u) NitroOtel_AttrInt(&attrs[n++], "game.battle.trainer_id", (int64_t)trainer0);
    if (trainer1 != 0u) NitroOtel_AttrInt(&attrs[n++], "game.battle.trainer2_id", (int64_t)trainer1);
    if (leadSpecies != 0u) NitroOtel_AttrInt(&attrs[n++], "game.battle.lead_species", (int64_t)leadSpecies);
    _snprintf_r(_REENT, body, sizeof(body),
                "battle started (%s %s, opps=%u, trainer=%u, lead=%u)",
                kindStr, styleStr, (unsigned)oppCount, (unsigned)trainer0, (unsigned)leadSpecies);
    NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_INFO, "battle.lifecycle", body, attrs, n);
}

void NitroPort_OtelBattleTurnStart(uint32_t turnNumber)
{
    NitroOtelAttr attrs[1];
    char body[64];

    otel_ensure_locks();
    if (sActiveMoveSpanOpen) {
        NitroPort_OtelBattleMoveEnd();
    }
    if (sActiveTurnSpanOpen) {
        NitroOtelSpanRecord finished = sActiveTurnSpan;
        sActiveTurnSpanOpen = 0;
        NitroPort_OtelScopePop();
        NitroPort_OtelSpanEnd(&finished);
    }
    NitroPort_OtelSpanInit(&sActiveTurnSpan, "bw2.battle.turn", NITRO_OTEL_SPAN_INTERNAL);
    NitroPort_OtelSpanAttrInt(&sActiveTurnSpan, "game.battle.turn", (int64_t)turnNumber);
    NitroPort_OtelScopePush(sActiveTurnSpan.traceId, sActiveTurnSpan.spanId);
    sActiveTurnSpanOpen = 1;

    NitroOtel_AttrInt(&attrs[0], "game.battle.turn", (int64_t)turnNumber);
    _snprintf_r(_REENT, body, sizeof(body), "battle turn %lu started", (unsigned long)turnNumber);
    NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_DEBUG, "battle.turn", body, attrs, 1u);
}

void NitroPort_OtelBattleEnd(const char *resultName, uint32_t turns)
{
    const char *resStr = (resultName != NULL && resultName[0] != '\0') ? resultName : "unknown";
    NitroOtelAttr attrs[5];
    uint8_t n = 0;
    char body[128];
    uint8_t kind, style;
    uint16_t trainer0;

    otel_ensure_locks();
    if (sActiveMoveSpanOpen) {
        NitroPort_OtelBattleMoveEnd();
    }
    if (sActiveTurnSpanOpen) {
        NitroOtelSpanRecord finished = sActiveTurnSpan;
        sActiveTurnSpanOpen = 0;
        NitroPort_OtelScopePop();
        NitroPort_OtelSpanEnd(&finished);
    }

    LightLock_Lock(&sLock);
    kind = sContext.game.battleKind;
    style = sContext.game.battleStyle;
    trainer0 = sContext.game.battleTrainer0;
    sContext.game.battleActive = 0u;
    LightLock_Unlock(&sLock);

    NitroOtel_AttrStr(&attrs[n++], "game.battle.phase", "end");
    NitroOtel_AttrStr(&attrs[n++], "game.battle.result", resStr);
    NitroOtel_AttrStr(&attrs[n++], "game.battle.kind", NitroOtel_BattleKindName(kind));
    NitroOtel_AttrInt(&attrs[n++], "game.battle.turns", (int64_t)turns);
    if (trainer0 != 0u) {
        NitroOtel_AttrInt(&attrs[n++], "game.battle.trainer_id", (int64_t)trainer0);
    }
    _snprintf_r(_REENT, body, sizeof(body), "battle ended (%s %s, result=%s, turns=%lu)",
                NitroOtel_BattleKindName(kind), NitroOtel_BattleStyleName(style),
                resStr, (unsigned long)turns);
    NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_INFO, "battle.lifecycle", body, attrs, n);

    if (sActiveBattleSpanOpen) {
        NitroOtelSpanRecord finished = sActiveBattleSpan;
        sActiveBattleSpanOpen = 0;
        NitroPort_OtelSpanAttrStr(&finished, "game.battle.result", resStr);
        NitroPort_OtelSpanAttrInt(&finished, "game.battle.turns", (int64_t)turns);
        NitroPort_OtelScopePop();
        NitroPort_OtelSpanEnd(&finished);
    }
}

void NitroPort_OtelUpdateSceneFallback(const char *scene, const char *overlays)
{
    char prevScene[NITRO_OTEL_SCENE_MAX];
    int emitChange = 0;

    otel_ensure_locks();
    LightLock_Lock(&sLock);
    copy_str(prevScene, sizeof(prevScene), sContext.game.scene);
    if (overlays != NULL) {
        copy_str(sContext.game.overlays, sizeof(sContext.game.overlays), overlays);
    }
    if (scene != NULL && scene[0] != '\0') {
        if (!sContext.game.inGame || strcmp(scene, "boot") != 0) {
            copy_str(sContext.game.scene, sizeof(sContext.game.scene), scene);
            if (sContext.hasGame && prevScene[0] != '\0' && strcmp(prevScene, sContext.game.scene) != 0) {
                emitChange = 1;
            }
        }
    }
    sContext.hasGame = 1u;
    LightLock_Unlock(&sLock);

    if (emitChange) {
        NitroOtelSpanRecord sp;
        NitroOtelAttr attrs[3];
        uint8_t n = 0;
        char body[96];
        NitroPort_OtelSpanInit(&sp, "bw2.context.scene_change", NITRO_OTEL_SPAN_INTERNAL);
        NitroPort_OtelSpanAttrStr(&sp, "game.scene.prev", prevScene);
        if (overlays != NULL && overlays[0] != '\0') {
            NitroPort_OtelSpanAttrStr(&sp, "game.overlays", overlays);
        }
        NitroPort_OtelScopePush(sp.traceId, sp.spanId);
        NitroOtel_AttrStr(&attrs[n++], "game.scene", scene);
        NitroOtel_AttrStr(&attrs[n++], "game.scene.prev", prevScene);
        if (overlays != NULL && overlays[0] != '\0') {
            NitroOtel_AttrStr(&attrs[n++], "game.overlays", overlays);
        }
        _snprintf_r(_REENT, body, sizeof(body), "scene changed %s -> %s", prevScene, scene);
        NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_DEBUG, "game.scene", body, attrs, n);
        NitroPort_OtelScopePop();
        NitroPort_OtelSpanEnd(&sp);
    }
}

void NitroPort_OtelUpdateRuntimeContext(const NitroOtelRuntimeContext *rtCtx)
{
    NitroOtelRuntimeContext prev;
    int hadPrev, gfxChanged = 0;

    if (rtCtx == NULL) return;
    otel_ensure_locks();

    LightLock_Lock(&sLock);
    hadPrev = sContext.hasRuntime;
    prev = sContext.runtime;
    sContext.runtime = *rtCtx;
    sContext.hasRuntime = 1u;
    if (rtCtx->pakSource[0] != '\0') {
        copy_str(sResource.pakSource, sizeof(sResource.pakSource), rtCtx->pakSource);
    }
    LightLock_Unlock(&sLock);

    if (hadPrev) {
        gfxChanged = (prev.remaster != rtCtx->remaster) ||
                     (prev.wide != rtCtx->wide) ||
                     (prev.wide800 != rtCtx->wide800) ||
                     (prev.fps60 != rtCtx->fps60) ||
                     (prev.smooth3d != rtCtx->smooth3d) ||
                     (prev.spriteCrisp != rtCtx->spriteCrisp) ||
                     (prev.filter2d != rtCtx->filter2d) ||
                     (prev.filter3d != rtCtx->filter3d) ||
                     (prev.stereoActive != rtCtx->stereoActive) ||
                     (prev.outlines != rtCtx->outlines) ||
                     (prev.shadows != rtCtx->shadows) ||
                     (prev.colorGrade != rtCtx->colorGrade);
    }
    if (gfxChanged) {
        NitroOtelSpanRecord sp;
        NitroOtelAttr attrs[10];
        uint8_t n = 0;
        char body[160];
        NitroPort_OtelSpanInit(&sp, "bw2.context.graphics_change", NITRO_OTEL_SPAN_INTERNAL);
        NitroPort_OtelSpanAttrStr(&sp, "gfx.filter_2d", NitroOtel_Filter2dName(rtCtx->filter2d));
        NitroPort_OtelSpanAttrStr(&sp, "gfx.filter_3d", NitroOtel_Filter3dName(rtCtx->filter3d));
        NitroPort_OtelSpanAttrBool(&sp, "gfx.wide_800px", rtCtx->wide800);
        NitroPort_OtelSpanAttrBool(&sp, "gfx.sprite_crisp", rtCtx->spriteCrisp);
        NitroPort_OtelSpanAttrBool(&sp, "gfx.outlines", rtCtx->outlines);
        NitroPort_OtelSpanAttrBool(&sp, "gfx.shadows", rtCtx->shadows);
        NitroPort_OtelSpanAttrBool(&sp, "gfx.color_grade", rtCtx->colorGrade);
        NitroPort_OtelScopePush(sp.traceId, sp.spanId);
        NitroOtel_AttrBool(&attrs[n++], "gfx.wide", rtCtx->wide);
        NitroOtel_AttrBool(&attrs[n++], "gfx.wide_800px", rtCtx->wide800);
        NitroOtel_AttrBool(&attrs[n++], "gfx.fps60", rtCtx->fps60);
        NitroOtel_AttrBool(&attrs[n++], "gfx.smooth_3d", rtCtx->smooth3d);
        NitroOtel_AttrBool(&attrs[n++], "gfx.stereo_active", rtCtx->stereoActive);
        NitroOtel_AttrStr(&attrs[n++], "gfx.filter_2d", NitroOtel_Filter2dName(rtCtx->filter2d));
        NitroOtel_AttrStr(&attrs[n++], "gfx.filter_3d", NitroOtel_Filter3dName(rtCtx->filter3d));
        NitroOtel_AttrBool(&attrs[n++], "gfx.outlines", rtCtx->outlines);
        NitroOtel_AttrBool(&attrs[n++], "gfx.shadows", rtCtx->shadows);
        NitroOtel_AttrBool(&attrs[n++], "gfx.color_grade", rtCtx->colorGrade);
        _snprintf_r(_REENT, body, sizeof(body),
                    "graphics changed: wide=%u fps60=%u smooth3d=%u stereo=%u f2d=%s f3d=%s",
                    (unsigned)rtCtx->wide, (unsigned)rtCtx->fps60, (unsigned)rtCtx->smooth3d,
                    (unsigned)rtCtx->stereoActive,
                    NitroOtel_Filter2dName(rtCtx->filter2d),
                    NitroOtel_Filter3dName(rtCtx->filter3d));
        NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_INFO, "options", body, attrs, n);
        NitroPort_OtelScopePop();
        NitroPort_OtelSpanEnd(&sp);
    }
}

void NitroPort_OtelBattleSpritesUpdate(uint8_t count, const char *sprites)
{
    otel_ensure_locks();
    LightLock_Lock(&sLock);
    sContext.game.battleSpriteCount = count;
    copy_str(sContext.game.battleSprites, sizeof(sContext.game.battleSprites), sprites != NULL ? sprites : "");
    sContext.hasGame = 1u;
    LightLock_Unlock(&sLock);
}

void NitroPort_OtelBattleEffectSet(uint16_t effectId)
{
    uint16_t prevId;
    otel_ensure_locks();
    LightLock_Lock(&sLock);
    prevId = sContext.game.battleEffectId;
    sContext.game.battleEffectId = effectId;
    LightLock_Unlock(&sLock);

    if (effectId != 0u && effectId != prevId) {
        NitroOtelAttr attrs[2];
        char body[64];
        NitroOtel_AttrInt(&attrs[0], "game.battle.effect_id", (int64_t)effectId);
        NitroOtel_AttrStr(&attrs[1], "game.battle.effect_phase", "start");
        _snprintf_r(_REENT, body, sizeof(body), "battle effect start id=0x%x", (unsigned)effectId);
        NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_TRACE, "battle.effect", body, attrs, 2u);
    } else if (effectId == 0u && prevId != 0u) {
        NitroOtelAttr attrs[2];
        char body[64];
        NitroOtel_AttrInt(&attrs[0], "game.battle.effect_id", (int64_t)prevId);
        NitroOtel_AttrStr(&attrs[1], "game.battle.effect_phase", "end");
        _snprintf_r(_REENT, body, sizeof(body), "battle effect end id=0x%x", (unsigned)prevId);
        NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_TRACE, "battle.effect", body, attrs, 2u);
    }
}

void NitroPort_OtelBattleMoveStart(uint16_t moveId, uint8_t attackerSlot,
                                   uint8_t targetSlot, uint8_t variant)
{
    NitroOtelAttr attrs[5];
    uint8_t n = 0;
    char body[96];

    otel_ensure_locks();
    if (sActiveMoveSpanOpen) {
        NitroPort_OtelBattleMoveEnd();
    }
    LightLock_Lock(&sLock);
    sContext.game.battleMoveActive = 1u;
    sContext.game.battleMoveId = moveId;
    sContext.game.battleMoveAttacker = attackerSlot;
    sContext.game.battleMoveTarget = targetSlot;
    sContext.game.battleMoveVariant = variant;
    LightLock_Unlock(&sLock);

    NitroPort_OtelSpanInit(&sActiveMoveSpan, "bw2.battle.move_anim", NITRO_OTEL_SPAN_INTERNAL);
    NitroPort_OtelSpanAttrInt(&sActiveMoveSpan, "game.battle.move_id", (int64_t)moveId);
    NitroPort_OtelSpanAttrInt(&sActiveMoveSpan, "game.battle.move_attacker", (int64_t)attackerSlot);
    NitroPort_OtelSpanAttrInt(&sActiveMoveSpan, "game.battle.move_target", (int64_t)targetSlot);
    if (variant != 0u) {
        NitroPort_OtelSpanAttrInt(&sActiveMoveSpan, "game.battle.move_variant", (int64_t)variant);
    }
    NitroPort_OtelScopePush(sActiveMoveSpan.traceId, sActiveMoveSpan.spanId);
    sActiveMoveSpanOpen = 1;

    NitroOtel_AttrStr(&attrs[n++], "game.battle.move_phase", "anim_start");
    NitroOtel_AttrInt(&attrs[n++], "game.battle.move_id", (int64_t)moveId);
    NitroOtel_AttrInt(&attrs[n++], "game.battle.move_attacker", (int64_t)attackerSlot);
    NitroOtel_AttrInt(&attrs[n++], "game.battle.move_target", (int64_t)targetSlot);
    if (variant != 0u) {
        NitroOtel_AttrInt(&attrs[n++], "game.battle.move_variant", (int64_t)variant);
    }
    _snprintf_r(_REENT, body, sizeof(body), "move animation start move=%u atk=%u tgt=%u var=%u",
                (unsigned)moveId, (unsigned)attackerSlot, (unsigned)targetSlot, (unsigned)variant);
    NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_DEBUG, "battle.move", body, attrs, n);
}

void NitroPort_OtelBattleMoveEnd(void)
{
    int wasOpen;
    uint16_t endedMoveId;
    NitroOtelSpanRecord finished;

    otel_ensure_locks();
    LightLock_Lock(&sLock);
    endedMoveId = sContext.game.battleMoveId;
    sContext.game.battleMoveActive = 0u;
    sContext.game.battleMoveId = 0u;
    sContext.game.battleMoveAttacker = 0u;
    sContext.game.battleMoveTarget = 0u;
    sContext.game.battleMoveVariant = 0u;
    LightLock_Unlock(&sLock);

    wasOpen = sActiveMoveSpanOpen;
    if (wasOpen) {
        NitroOtelAttr attrs[2];
        char body[64];
        NitroOtel_AttrStr(&attrs[0], "game.battle.move_phase", "anim_end");
        NitroOtel_AttrInt(&attrs[1], "game.battle.move_id", (int64_t)endedMoveId);
        _snprintf_r(_REENT, body, sizeof(body), "move animation end move=%u", (unsigned)endedMoveId);
        NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_TRACE, "battle.move", body, attrs, 2u);
        sActiveMoveSpanOpen = 0;
        NitroPort_OtelScopePop();
        finished = sActiveMoveSpan;
        NitroPort_OtelSpanEnd(&finished);
    }
}

/* --------------------------------------------------------------- OTel Logs */

void NitroPort_OtelLogAttrs(uint8_t severity, const char *subsystem, const char *body,
                            const NitroOtelAttr *attrs, uint8_t attrCount)
{
    NitroOtelScreenSinkFn sink;
    char subBuf[NITRO_OTEL_SUBSYS_MAX];
    const char *msg;
    uint8_t sev;
    uint64_t nowNs;
    uint32_t frame, vblank;
    uint8_t tid[16], sid[8];
    NitroOtelLogRecord *dst;
    int verbose = __atomic_load_n(&sConfig.verbose, __ATOMIC_RELAXED) != 0u;

    if (severity == NITRO_OTEL_SEV_TRACE && !verbose) {
        return;
    }
    if (subsystem != NULL && subsystem[0] != '\0') {
        copy_str(subBuf, sizeof(subBuf), subsystem);
        msg = body != NULL ? body : "";
    } else {
        msg = body != NULL ? body : "";
        NitroOtel_ParseSubsystem(msg, subBuf, sizeof(subBuf), &msg);
    }
    sev = (severity == NITRO_OTEL_SEV_AUTO)
          ? NitroOtel_InferSeverity(subBuf, msg)
          : severity;
    if (sev < NITRO_OTEL_SEV_DEBUG && !verbose) {
        return;
    }

    otel_ensure_locks();
    nowNs = NitroPort_OtelNowUnixNano();
    frame = cur_frame();
    vblank = cur_vblank();
    scope_current(tid, sid);

    sink = __atomic_load_n(&sScreenSink, __ATOMIC_ACQUIRE);
    if (sink != NULL && sev >= NITRO_OTEL_SEV_INFO) {
        if (subsystem != NULL && subsystem[0] != '\0') {
            char screenBuf[NITRO_OTEL_LOG_BODY_MAX + 32];
            _snprintf_r(_REENT, screenBuf, sizeof(screenBuf), "[%s] %s", subBuf, msg);
            sink(screenBuf);
        } else {
            sink(body != NULL ? body : "");
        }
    }

    if (attrs == NULL) attrCount = 0;
    if (attrCount > NITRO_OTEL_MAX_ATTRS) attrCount = NITRO_OTEL_MAX_ATTRS;

    /* Write directly into the ring slot (avoids 1.5 KB stack memset + memcpy). */
    LightLock_Lock(&sLock);
    dst = &sLogRing[sLogHead];
    dst->seq = ++sLogSeq;
    dst->timeUnixNano = nowNs;
    dst->observedTimeUnixNano = nowNs;
    dst->severityNumber = sev;
    dst->frame = frame;
    dst->vblank = vblank;
    copy_str(dst->threadName, sizeof(dst->threadName), thread_name_current());
    copy_str(dst->subsystem, sizeof(dst->subsystem), subBuf);
    copy_str(dst->body, sizeof(dst->body), msg);
    memcpy(dst->traceId, tid, 16);
    memcpy(dst->spanId, sid, 8);
    fill_log_ctx_locked(&dst->ctx);
    dst->attrCount = attrCount;
    if (attrCount > 0) {
        memcpy(dst->attrs, attrs, (size_t)attrCount * sizeof(NitroOtelAttr));
    }
    sLogHead = (sLogHead + 1u) % OTEL_LOG_RING_CAP;
    if (sLogCount < OTEL_LOG_RING_CAP) {
        sLogCount++;
    }
    sMetrics.otelLogsEmitted++;
    LightLock_Unlock(&sLock);

    sd_signal_or_drain();
    notify_live();
}

void NitroPort_OtelLogV(uint8_t severity, const char *subsystem, const char *fmt, va_list args)
{
    char formatted[NITRO_OTEL_LOG_BODY_MAX];
    if (fmt == NULL) return;
    if (severity == NITRO_OTEL_SEV_TRACE && !__atomic_load_n(&sConfig.verbose, __ATOMIC_RELAXED)) {
        return;
    }
    _vsnprintf_r(_REENT, formatted, sizeof(formatted), fmt, args);
    NitroPort_OtelLogAttrs(severity, subsystem, formatted, NULL, 0);
}

void NitroPort_OtelLog(uint8_t severity, const char *subsystem, const char *fmt, ...)
{
    va_list args;
    if (severity == NITRO_OTEL_SEV_TRACE && !__atomic_load_n(&sConfig.verbose, __ATOMIC_RELAXED)) {
        return;
    }
    va_start(args, fmt);
    NitroPort_OtelLogV(severity, subsystem, fmt, args);
    va_end(args);
}

void NitroPort_OtelLogAttrsF(uint8_t severity, const char *subsystem,
                             const NitroOtelAttr *attrs, uint8_t attrCount,
                             const char *fmt, ...)
{
    char formatted[NITRO_OTEL_LOG_BODY_MAX];
    va_list args;
    if (fmt == NULL) return;
    if (severity == NITRO_OTEL_SEV_TRACE && !__atomic_load_n(&sConfig.verbose, __ATOMIC_RELAXED)) {
        return;
    }
    va_start(args, fmt);
    _vsnprintf_r(_REENT, formatted, sizeof(formatted), fmt, args);
    va_end(args);
    NitroPort_OtelLogAttrs(severity, subsystem, formatted, attrs, attrCount);
}

/* -------------------------------------------------------------- OTel Spans */

void NitroPort_OtelSpanInit(NitroOtelSpanRecord *span, const char *name, uint8_t kind)
{
    uint64_t idSeq;
    uint8_t pTrace[16], pSpan[8];
    int hasParent = 0, i;

    if (span == NULL) return;
    otel_ensure_locks();
    /* Initialize header fields only (avoids zeroing ~2 KB of unused attrs/events). */
    span->seq = 0;
    memset(span->parentSpanId, 0, 8);
    span->statusMessage[0] = '\0';
    span->attrCount = 0;
    span->eventCount = 0;
    idSeq = __atomic_add_fetch(&sIdCounter, 1ULL, __ATOMIC_RELAXED);
    scope_current(pTrace, pSpan);
    for (i = 0; i < 16; i++) {
        if (pTrace[i] != 0) {
            hasParent = 1;
            break;
        }
    }
    if (hasParent) {
        memcpy(span->traceId, pTrace, 16);
        memcpy(span->parentSpanId, pSpan, 8);
    } else {
        NitroOtel_GenTraceId(span->traceId, svcGetSystemTick() ^ (idSeq * 0x9E3779B97F4A7C15ULL), sBaseUnixNs + idSeq);
    }
    NitroOtel_GenSpanId(span->spanId, svcGetSystemTick() ^ (idSeq * 0xBF58476D1CE4E5B9ULL));
    span->kind = kind ? kind : NITRO_OTEL_SPAN_INTERNAL;
    /* Per OTel Trace spec, default Span Status MUST be UNSET (0), not OK (1). */
    span->statusCode = NITRO_OTEL_STATUS_UNSET;
    span->frame = cur_frame();
    span->vblank = cur_vblank();
    span->startTimeUnixNano = NitroPort_OtelNowUnixNano();
    span->endTimeUnixNano = span->startTimeUnixNano;
    copy_str(span->threadName, sizeof(span->threadName), thread_name_current());
    copy_str(span->name, sizeof(span->name), name != NULL ? name : "span");
    LightLock_Lock(&sLock);
    fill_span_ctx_locked(&span->ctx);
    LightLock_Unlock(&sLock);
}

void NitroPort_OtelSpanSetParent(NitroOtelSpanRecord *span, const uint8_t traceId[16], const uint8_t parentSpanId[8])
{
    if (span == NULL) return;
    if (traceId != NULL) memcpy(span->traceId, traceId, 16);
    if (parentSpanId != NULL) memcpy(span->parentSpanId, parentSpanId, 8);
}

void NitroPort_OtelSpanAttrStr(NitroOtelSpanRecord *span, const char *key, const char *val)
{
    if (span == NULL || span->attrCount >= NITRO_OTEL_MAX_ATTRS) return;
    NitroOtel_AttrStr(&span->attrs[span->attrCount++], key, val);
}

void NitroPort_OtelSpanAttrInt(NitroOtelSpanRecord *span, const char *key, int64_t val)
{
    if (span == NULL || span->attrCount >= NITRO_OTEL_MAX_ATTRS) return;
    NitroOtel_AttrInt(&span->attrs[span->attrCount++], key, val);
}

void NitroPort_OtelSpanAttrDbl(NitroOtelSpanRecord *span, const char *key, double val)
{
    if (span == NULL || span->attrCount >= NITRO_OTEL_MAX_ATTRS) return;
    NitroOtel_AttrDbl(&span->attrs[span->attrCount++], key, val);
}

void NitroPort_OtelSpanAttrBool(NitroOtelSpanRecord *span, const char *key, int val)
{
    if (span == NULL || span->attrCount >= NITRO_OTEL_MAX_ATTRS) return;
    NitroOtel_AttrBool(&span->attrs[span->attrCount++], key, val);
}

void NitroPort_OtelSpanAddEventAttrs(NitroOtelSpanRecord *span, const char *name, uint64_t timeUnixNano,
                                     const NitroOtelAttr *attrs, uint8_t attrCount)
{
    NitroOtelSpanEvent *ev;
    if (span == NULL || span->eventCount >= NITRO_OTEL_SPAN_EVENTS_MAX) return;
    ev = &span->events[span->eventCount++];
    memset(ev, 0, sizeof(*ev));
    ev->timeUnixNano = timeUnixNano ? timeUnixNano : NitroPort_OtelNowUnixNano();
    copy_str(ev->name, sizeof(ev->name), name != NULL ? name : "event");
    if (attrs != NULL && attrCount > 0) {
        if (attrCount > NITRO_OTEL_SPAN_EVENT_ATTRS_MAX) {
            attrCount = NITRO_OTEL_SPAN_EVENT_ATTRS_MAX;
        }
        ev->attrCount = attrCount;
        memcpy(ev->attrs, attrs, (size_t)attrCount * sizeof(NitroOtelAttr));
    }
}

void NitroPort_OtelSpanAddEvent(NitroOtelSpanRecord *span, const char *name, uint64_t timeUnixNano)
{
    NitroPort_OtelSpanAddEventAttrs(span, name, timeUnixNano, NULL, 0);
}

void NitroPort_OtelSpanRecordException(NitroOtelSpanRecord *span, const char *type,
                                       const char *message, const char *stacktrace, int escaped)
{
    NitroOtelAttr evAttrs[NITRO_OTEL_SPAN_EVENT_ATTRS_MAX];
    uint8_t n = 0;

    if (span == NULL) return;
    if (type != NULL && type[0] != '\0') {
        NitroOtel_AttrStr(&evAttrs[n++], "exception.type", type);
    }
    if (message != NULL && message[0] != '\0') {
        NitroOtel_AttrStr(&evAttrs[n++], "exception.message", message);
    }
    if (stacktrace != NULL && stacktrace[0] != '\0' && n < NITRO_OTEL_SPAN_EVENT_ATTRS_MAX) {
        NitroOtel_AttrStr(&evAttrs[n++], "exception.stacktrace", stacktrace);
    }
    if (n < NITRO_OTEL_SPAN_EVENT_ATTRS_MAX) {
        NitroOtel_AttrBool(&evAttrs[n++], "exception.escaped", escaped ? 1 : 0);
    }
    NitroPort_OtelSpanAddEventAttrs(span, "exception", 0, evAttrs, n);
}

void NitroPort_OtelSpanSetStatus(NitroOtelSpanRecord *span, uint8_t statusCode, const char *message)
{
    if (span == NULL) return;
    span->statusCode = statusCode;
    copy_str(span->statusMessage, sizeof(span->statusMessage), message != NULL ? message : "");
}

void NitroPort_OtelSpanEmit(const NitroOtelSpanRecord *span)
{
    uint64_t endNs;
    uint8_t ac, ec;
    NitroOtelSpanRecord *dst;

    if (span == NULL) return;
    otel_ensure_locks();
    endNs = span->endTimeUnixNano >= span->startTimeUnixNano
            ? span->endTimeUnixNano
            : NitroPort_OtelNowUnixNano();
    ac = span->attrCount <= NITRO_OTEL_MAX_ATTRS ? span->attrCount : NITRO_OTEL_MAX_ATTRS;
    ec = span->eventCount <= NITRO_OTEL_SPAN_EVENTS_MAX ? span->eventCount : NITRO_OTEL_SPAN_EVENTS_MAX;

    /* Copy header + active attrs/events directly into ring slot (no 2 KB stack copy). */
    LightLock_Lock(&sLock);
    dst = &sSpanRing[sSpanHead];
    dst->seq = ++sSpanSeq;
    memcpy(dst->traceId, span->traceId, 16);
    memcpy(dst->spanId, span->spanId, 8);
    memcpy(dst->parentSpanId, span->parentSpanId, 8);
    dst->kind = span->kind;
    dst->statusCode = span->statusCode;
    dst->frame = span->frame;
    dst->vblank = span->vblank;
    dst->startTimeUnixNano = span->startTimeUnixNano;
    dst->endTimeUnixNano = endNs;
    copy_str(dst->threadName, sizeof(dst->threadName), span->threadName);
    copy_str(dst->name, sizeof(dst->name), span->name);
    copy_str(dst->statusMessage, sizeof(dst->statusMessage), span->statusMessage);
    dst->ctx = span->ctx;
    dst->attrCount = ac;
    if (ac > 0) {
        memcpy(dst->attrs, span->attrs, (size_t)ac * sizeof(NitroOtelAttr));
    }
    dst->eventCount = ec;
    if (ec > 0) {
        memcpy(dst->events, span->events, (size_t)ec * sizeof(NitroOtelSpanEvent));
    }
    sSpanHead = (sSpanHead + 1u) % OTEL_SPAN_RING_CAP;
    if (sSpanCount < OTEL_SPAN_RING_CAP) {
        sSpanCount++;
    }
    sMetrics.otelSpansEmitted++;

    /* Capture OTLP exemplar so the next metrics window links directly to this trace/span. */
    {
        double durMs = (double)(endNs - span->startTimeUnixNano) / 1000000.0;
        NitroOtelExemplar *targetEx = NULL;
        if (strcmp(span->name, "bw2.game.stall") == 0 ||
            strcmp(span->name, "bw2.port.stall") == 0 ||
            strcmp(span->name, "bw2.frame.window") == 0) {
            targetEx = &sPendingGameEx;
        } else if (strcmp(span->name, "bw2.display.hitch") == 0 ||
                   strcmp(span->name, "bw2.display.late_3d") == 0 ||
                   strcmp(span->name, "bw2.gpu.frame") == 0 ||
                   strcmp(span->name, "bw2.capture.execute") == 0) {
            targetEx = &sPendingDisplayEx;
        } else if (strcmp(span->name, "bw2.audio.stream_refill") == 0) {
            targetEx = &sPendingAudioEx;
        } else {
            targetEx = &sPendingSessionEx;
        }
        if (targetEx != NULL) {
            targetEx->valid = 1u;
            targetEx->isInt = 0u;
            targetEx->timeUnixNano = endNs;
            targetEx->dblVal = durMs;
            targetEx->intVal = 0;
            memcpy(targetEx->traceId, span->traceId, 16);
            memcpy(targetEx->spanId, span->spanId, 8);
        }
    }
    LightLock_Unlock(&sLock);

    sd_signal_or_drain();
    notify_live();
}

void NitroPort_OtelSpanEnd(NitroOtelSpanRecord *span)
{
    if (span == NULL) return;
    span->endTimeUnixNano = NitroPort_OtelNowUnixNano();
    NitroPort_OtelSpanEmit(span);
}

/* ------------------------------------------------------------ OTel Metrics */

void NitroPort_OtelCounterAdd(const char *counterName, uint64_t delta)
{
    if (counterName == NULL || delta == 0) return;
    otel_ensure_locks();
    LightLock_Lock(&sLock);
    if (strcmp(counterName, "bw2.stall.game_count") == 0) sMetrics.totalGameStalls += delta;
    else if (strcmp(counterName, "bw2.stall.port_count") == 0) sMetrics.totalPortStalls += delta;
    else if (strcmp(counterName, "bw2.hitch.display_count") == 0) sMetrics.totalDisplayHitches += delta;
    else if (strcmp(counterName, "bw2.hitch.late_3d_count") == 0) sMetrics.totalLate3dHitches += delta;
    else if (strcmp(counterName, "bw2.speed.transitions") == 0) sMetrics.totalSpeedTransitions += delta;
    else if (strcmp(counterName, "bw2.texture.stale_count") == 0) sMetrics.totalTexStale += delta;
    else if (strcmp(counterName, "bw2.input.button_presses") == 0) sMetrics.totalInputButtons += delta;
    else if (strcmp(counterName, "bw2.input.touch_taps") == 0) sMetrics.totalInputTaps += delta;
    else if (strcmp(counterName, "bw2.game.player.steps") == 0) sMetrics.totalPlayerSteps += delta;
    LightLock_Unlock(&sLock);
}

void NitroPort_OtelRecordStreamRefill(int streamId, uint32_t bytes, uint32_t fillMs,
                                      uint32_t gapMs, int dropped)
{
    otel_ensure_locks();
    LightLock_Lock(&sLock);
    sMetrics.totalStreamRefills++;
    if (dropped) sMetrics.totalStreamDrops++;
    if (gapMs > sMetrics.streamMaxGapMs) sMetrics.streamMaxGapMs = gapMs;
    if (fillMs > sMetrics.streamMaxFillMs) sMetrics.streamMaxFillMs = fillMs;
    LightLock_Unlock(&sLock);

    if (dropped || fillMs >= 50u) {
        NitroOtelSpanRecord sp;
        uint64_t nowNs = NitroPort_OtelNowUnixNano();
        uint64_t durNs = (uint64_t)fillMs * 1000000ULL;
        NitroPort_OtelSpanInit(&sp, "bw2.audio.stream_refill", NITRO_OTEL_SPAN_INTERNAL);
        sp.endTimeUnixNano = nowNs;
        sp.startTimeUnixNano = nowNs > durNs ? (nowNs - durNs) : nowNs;
        NitroPort_OtelSpanAttrInt(&sp, "stream.id", streamId);
        NitroPort_OtelSpanAttrInt(&sp, "stream.bytes", (int64_t)bytes);
        NitroPort_OtelSpanAttrInt(&sp, "stream.fill_ms", (int64_t)fillMs);
        NitroPort_OtelSpanAttrInt(&sp, "stream.gap_ms", (int64_t)gapMs);
        NitroPort_OtelSpanAttrBool(&sp, "stream.dropped", dropped);
        if (dropped) {
            NitroOtelAttr attrs[4];
            char body[96];
            NitroPort_OtelSpanSetStatus(&sp, NITRO_OTEL_STATUS_ERROR, "audio stream refill dropped");
            NitroPort_OtelScopePush(sp.traceId, sp.spanId);
            NitroOtel_AttrInt(&attrs[0], "stream.id", streamId);
            NitroOtel_AttrInt(&attrs[1], "stream.bytes", (int64_t)bytes);
            NitroOtel_AttrInt(&attrs[2], "stream.fill_ms", (int64_t)fillMs);
            NitroOtel_AttrInt(&attrs[3], "stream.gap_ms", (int64_t)gapMs);
            _snprintf_r(_REENT, body, sizeof(body),
                        "audio stream %d refill dropped (bytes=%lu fill=%lu ms gap=%lu ms)",
                        streamId, (unsigned long)bytes, (unsigned long)fillMs, (unsigned long)gapMs);
            NitroPort_OtelLogAttrs(NITRO_OTEL_SEV_WARN, "audio", body, attrs, 4u);
            NitroPort_OtelScopePop();
        }
        NitroPort_OtelSpanEmit(&sp);
    }
}

void NitroPort_OtelRecordPerfWindow(const NitroOtelPerfWindow *window)
{
    static uint64_t sPrevGameStalls, sPrevPortStalls, sPrevDispHitches, sPrevLate3d;
    static uint16_t sPrevMetZone = 0xFFFFu;
    static char sPrevMetScene[NITRO_OTEL_SCENE_MAX];
    uint64_t nowNs;
    u64 nowTick;
    int sdEligible = 0;

    if (window == NULL) return;
    otel_ensure_locks();
    nowNs = NitroPort_OtelNowUnixNano();
    nowTick = svcGetSystemTick();

    LightLock_Lock(&sLock);
    sMetrics.seq++;
    sMetrics.windowStartTimeUnixNano = sHasMetrics ? sMetrics.timeUnixNano : sStartUnixNs;
    sMetrics.timeUnixNano = nowNs;
    sMetrics.perf = *window;
    sMetrics.context = sContext;
    sMetrics.gameEx = sPendingGameEx;
    sMetrics.displayEx = sPendingDisplayEx;
    sMetrics.audioEx = sPendingAudioEx;
    sMetrics.sessionEx = sPendingSessionEx;
    if (!sMetrics.sessionEx.valid && (sActiveTurnSpanOpen || sActiveBattleSpanOpen)) {
        const NitroOtelSpanRecord *act = sActiveTurnSpanOpen ? &sActiveTurnSpan : &sActiveBattleSpan;
        sMetrics.sessionEx.valid = 1u;
        sMetrics.sessionEx.isInt = 0u;
        sMetrics.sessionEx.timeUnixNano = nowNs;
        sMetrics.sessionEx.dblVal = window->gameFrameMs;
        memcpy(sMetrics.sessionEx.traceId, act->traceId, 16);
        memcpy(sMetrics.sessionEx.spanId, act->spanId, 8);
    }
    memset(&sPendingGameEx, 0, sizeof(sPendingGameEx));
    memset(&sPendingDisplayEx, 0, sizeof(sPendingDisplayEx));
    memset(&sPendingAudioEx, 0, sizeof(sPendingAudioEx));
    memset(&sPendingSessionEx, 0, sizeof(sPendingSessionEx));
    sMetrics.totalTexConverted += window->texConvertedDelta;
    sMetrics.totalUpperPresentDropped += window->displayUpperPresentDroppedDelta;
    sMetrics.totalScenesDropped += window->displayScenesDroppedDelta;
    sMetrics.totalDrawsCut += window->displayDrawsCutDelta;
    sMetrics.otelMetricsEmitted++;
    sMetrics.otelSdFlushMsTotal = (double)__atomic_load_n(&sSdWriteTicks, __ATOMIC_RELAXED) * 1000.0 / SYSCLOCK_ARM11;
    sHasMetrics = 1;

    /* Always keep 2s metrics fresh in memory for LiveSync /ws/otel; persist to SD
     * every 30s when steady (or immediately on stalls, hitches, or scene/zone changes,
     * and every 2s when verbose is enabled). */
    if (__atomic_load_n(&sConfig.verbose, __ATOMIC_RELAXED) ||
        sLastSdMetricsTick == 0 ||
        (nowTick - sLastSdMetricsTick) >= (u64)SYSCLOCK_ARM11 * 30ULL ||
        window->displayUpperPresentDroppedDelta >= 3u ||
        window->displayScenesDroppedDelta > 0u ||
        window->displayLateDelta > 0u ||
        sMetrics.totalGameStalls != sPrevGameStalls ||
        sMetrics.totalPortStalls != sPrevPortStalls ||
        sMetrics.totalDisplayHitches != sPrevDispHitches ||
        sMetrics.totalLate3dHitches != sPrevLate3d ||
        sContext.game.zoneId != sPrevMetZone ||
        strcmp(sContext.game.scene, sPrevMetScene) != 0) {
        sdEligible = 1;
        sLastSdMetricsTick = nowTick;
        sPrevGameStalls = sMetrics.totalGameStalls;
        sPrevPortStalls = sMetrics.totalPortStalls;
        sPrevDispHitches = sMetrics.totalDisplayHitches;
        sPrevLate3d = sMetrics.totalLate3dHitches;
        sPrevMetZone = sContext.game.zoneId;
        copy_str(sPrevMetScene, sizeof(sPrevMetScene), sContext.game.scene);
        __atomic_store_n(&sSdMetricsTargetSeq, sMetrics.seq, __ATOMIC_RELEASE);
    }
    LightLock_Unlock(&sLock);

    if (sdEligible) {
        sd_signal_or_drain();
    }
    notify_live();
}

/* ----------------------------------------------------- Live Debug Readers */

void NitroPort_OtelGetSeqs(uint32_t *outMetricsSeq, uint32_t *outTraceSeq, uint32_t *outLogSeq)
{
    if (!__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) {
        if (outMetricsSeq) *outMetricsSeq = 0;
        if (outTraceSeq) *outTraceSeq = 0;
        if (outLogSeq) *outLogSeq = 0;
        return;
    }
    LightLock_Lock(&sLock);
    if (outMetricsSeq) *outMetricsSeq = sMetrics.seq;
    if (outTraceSeq) *outTraceSeq = sSpanSeq;
    if (outLogSeq) *outLogSeq = sLogSeq;
    LightLock_Unlock(&sLock);
}

int NitroPort_OtelCopyMetrics(NitroOtelMetricsSnapshot *out)
{
    int ok;
    if (out == NULL || !__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) return 0;
    LightLock_Lock(&sLock);
    ok = sHasMetrics;
    *out = sMetrics;
    out->otelSdFlushMsTotal = (double)__atomic_load_n(&sSdWriteTicks, __ATOMIC_RELAXED) * 1000.0 / SYSCLOCK_ARM11;
    LightLock_Unlock(&sLock);
    return ok;
}

size_t NitroPort_OtelCopyLogsSince(uint32_t sinceSeq, uint8_t minSeverity,
                                   NitroOtelLogRecord *out, size_t maxCount, uint32_t *outLastSeq)
{
    size_t copied = 0;
    uint32_t i, start, lastSeq = sinceSeq;

    if (out == NULL || maxCount == 0 || !__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) {
        if (outLastSeq) *outLastSeq = sinceSeq;
        return 0;
    }
    LightLock_Lock(&sLock);
    start = (sLogHead + OTEL_LOG_RING_CAP - sLogCount) % OTEL_LOG_RING_CAP;
    for (i = 0; i < sLogCount && copied < maxCount; i++) {
        const NitroOtelLogRecord *r = &sLogRing[(start + i) % OTEL_LOG_RING_CAP];
        if (r->seq <= sinceSeq) continue;
        lastSeq = r->seq;
        if (r->severityNumber < minSeverity) continue;
        out[copied++] = *r;
    }
    if (copied == 0 && sLogSeq > lastSeq) {
        lastSeq = sLogSeq;
    }
    LightLock_Unlock(&sLock);
    if (outLastSeq) *outLastSeq = lastSeq;
    return copied;
}

size_t NitroPort_OtelCopySpansSince(uint32_t sinceSeq, NitroOtelSpanRecord *out,
                                    size_t maxCount, uint32_t *outLastSeq)
{
    size_t copied = 0;
    uint32_t i, start, lastSeq = sinceSeq;

    if (out == NULL || maxCount == 0 || !__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) {
        if (outLastSeq) *outLastSeq = sinceSeq;
        return 0;
    }
    LightLock_Lock(&sLock);
    start = (sSpanHead + OTEL_SPAN_RING_CAP - sSpanCount) % OTEL_SPAN_RING_CAP;
    for (i = 0; i < sSpanCount && copied < maxCount; i++) {
        const NitroOtelSpanRecord *s = &sSpanRing[(start + i) % OTEL_SPAN_RING_CAP];
        if (s->seq <= sinceSeq) continue;
        lastSeq = s->seq;
        out[copied++] = *s;
    }
    if (copied == 0 && sSpanSeq > lastSeq) {
        lastSeq = sSpanSeq;
    }
    LightLock_Unlock(&sLock);
    if (outLastSeq) *outLastSeq = lastSeq;
    return copied;
}
