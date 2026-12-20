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

#define OTEL_LOG_RING_CAP    512u
#define OTEL_SPAN_RING_CAP   256u
#define OTEL_DRAIN_LOGS_MAX  32u
#define OTEL_DRAIN_SPANS_MAX 16u
#define OTEL_SERIAL_BUF_CAP  (48u * 1024u)
#define OTEL_FILE_IO_BUF_CAP (16u * 1024u)
#define OTEL_SCOPE_THREADS   12
#define OTEL_SCOPE_DEPTH     4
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
static volatile int sWakePending;
static volatile int sActiveScopes;
static FILE *sFile;
static char sFilePath[280];
static char sFileIoBuf[OTEL_FILE_IO_BUF_CAP];
static u64 sLastFlushTick;
static u64 sLastFsyncTick;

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
static NitroOtelSpanRecord sActiveMoveSpan;
static int sActiveMoveSpanOpen;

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

static void sd_drain_pending(int forceSync)
{
    u64 t0;
    int wroteAny = 0;

    if (sFile == NULL) {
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
        size_t nLogs = 0, nSpans = 0;
        int haveMetrics = 0;
        uint32_t nextLogSeq = curLogSeq, nextSpanSeq = curSpanSeq, nextMetSeq = curMetSeq;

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
        /* Drain latest metrics snapshot if new */
        if (sHasMetrics && sMetrics.seq > curMetSeq) {
            sDrainMetrics = sMetrics;
            nextMetSeq = sMetrics.seq;
            haveMetrics = 1;
        }
        LightLock_Unlock(&sLock);

        if (nLogs == 0 && nSpans == 0 && !haveMetrics) {
            break;
        }

        if (nLogs > 0) {
            BufWriter bw = { sSerialBuf, 0, sizeof(sSerialBuf), 0 };
            if (NitroOtel_WriteLogsJson(buf_write_cb, &bw, &resCopy, &ctxCopy, sDrainLogs, nLogs) == 0 && !bw.overflow) {
                bw.buf[bw.len++] = '\n';
                fwrite(bw.buf, 1, bw.len, sFile);
                wroteAny = 1;
            } else {
                /* Fallback: emit one-by-one if a 32-record batch exceeded serial buffer */
                for (size_t k = 0; k < nLogs; k++) {
                    BufWriter sbw = { sSerialBuf, 0, sizeof(sSerialBuf), 0 };
                    if (NitroOtel_WriteLogsJson(buf_write_cb, &sbw, &resCopy, &ctxCopy, &sDrainLogs[k], 1u) == 0 && !sbw.overflow) {
                        sbw.buf[sbw.len++] = '\n';
                        fwrite(sbw.buf, 1, sbw.len, sFile);
                        wroteAny = 1;
                    }
                }
            }
            __atomic_store_n(&sSdLogSeq, nextLogSeq, __ATOMIC_RELEASE);
        }

        if (nSpans > 0) {
            BufWriter bw = { sSerialBuf, 0, sizeof(sSerialBuf), 0 };
            if (NitroOtel_WriteSpansJson(buf_write_cb, &bw, &resCopy, &ctxCopy, sDrainSpans, nSpans) == 0 && !bw.overflow) {
                bw.buf[bw.len++] = '\n';
                fwrite(bw.buf, 1, bw.len, sFile);
                wroteAny = 1;
            } else {
                for (size_t k = 0; k < nSpans; k++) {
                    BufWriter sbw = { sSerialBuf, 0, sizeof(sSerialBuf), 0 };
                    if (NitroOtel_WriteSpansJson(buf_write_cb, &sbw, &resCopy, &ctxCopy, &sDrainSpans[k], 1u) == 0 && !sbw.overflow) {
                        sbw.buf[sbw.len++] = '\n';
                        fwrite(sbw.buf, 1, sbw.len, sFile);
                        wroteAny = 1;
                    }
                }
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
    }
    if (wroteAny || forceSync) {
        u64 now = svcGetSystemTick();
        if (forceSync) {
            fflush(sFile);
            fsync(fileno(sFile));
            sLastFlushTick = now;
            sLastFsyncTick = now;
        } else {
            if (sLastFlushTick == 0 || (now - sLastFlushTick) >= (u64)SYSCLOCK_ARM11 * 4ULL) {
                fflush(sFile);
                sLastFlushTick = now;
            }
            if (sLastFsyncTick == 0 || (now - sLastFsyncTick) >= (u64)SYSCLOCK_ARM11 * 30ULL) {
                fflush(sFile);
                fsync(fileno(sFile));
                sLastFlushTick = now;
                sLastFsyncTick = now;
            }
        }
    }
    LightLock_Unlock(&sFileLock);
    if (wroteAny || forceSync) {
        u64 dt = svcGetSystemTick() - t0;
        __atomic_fetch_add(&sSdWriteTicks, dt, __ATOMIC_RELAXED);
    }
}

static int sd_backlog_high(void)
{
    uint32_t logPending, spanPending;
    LightLock_Lock(&sLock);
    logPending = sLogSeq - __atomic_load_n(&sSdLogSeq, __ATOMIC_ACQUIRE);
    spanPending = sSpanSeq - __atomic_load_n(&sSdSpanSeq, __ATOMIC_ACQUIRE);
    LightLock_Unlock(&sLock);
    return (logPending >= (OTEL_LOG_RING_CAP / 2u)) || (spanPending >= (OTEL_SPAN_RING_CAP / 2u));
}

static void sd_signal_or_drain(void)
{
    if (sFile == NULL) return;
    if (__atomic_load_n(&sDirect, __ATOMIC_ACQUIRE)) {
        sd_drain_pending(1);
    } else if (__atomic_exchange_n(&sWakePending, 1, __ATOMIC_ACQ_REL) == 0) {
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
        if (!sd_backlog_high()) {
            svcSleepThread(100000000LL);
            quietFn = __atomic_load_n(&sQuietFn, __ATOMIC_ACQUIRE);
            if (quietFn != NULL) {
                (void)quietFn();
            }
            for (waited = 0, quiet = 0; waited < 80 && quiet < 5; waited++) {
                svcSleepThread(100000000LL);
                if (sd_backlog_high() ||
                    !__atomic_load_n(&sWriterRunning, __ATOMIC_ACQUIRE) ||
                    __atomic_load_n(&sDirect, __ATOMIC_ACQUIRE)) {
                    break;
                }
                quiet = (quietFn != NULL && quietFn()) ? 0 : (quiet + 1);
            }
        }
        sd_drain_pending(0);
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
            sd_drain_pending(0);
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
    sd_drain_pending(1);
}

void NitroPort_OtelFlush(void)
{
    if (!__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) return;
    sd_drain_pending(1);
}

void NitroPort_OtelEmergencyFlush(void)
{
    if (!__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) return;
    __atomic_store_n(&sDirect, 1, __ATOMIC_RELEASE);
    sd_drain_pending(1);
}

void NitroPort_OtelShutdown(void)
{
    if (!__atomic_load_n(&sInited, __ATOMIC_ACQUIRE)) return;
    NitroPort_OtelStopWriterThread();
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
    dst->battleActive = sContext.game.battleActive;
    dst->battleMoveActive = sContext.game.battleMoveActive;
    dst->fastForward = sContext.runtime.fastForward;
    dst->zoneId = sContext.game.zoneId;
    dst->weatherId = sContext.game.weatherId;
    dst->battleMoveId = sContext.game.battleMoveId;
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
    dst->moveMode = sContext.game.moveMode;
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
    dst->weatherId = sContext.game.weatherId;
    dst->bgmId = sContext.game.bgmId;
    dst->battleMoveId = sContext.game.battleMoveId;
    tenths = (int)(sContext.runtime.speedMultiplier * 10.0 + 0.5);
    if (tenths < 1) tenths = 10;
    if (tenths > 65535) tenths = 65535;
    dst->speedTenths = (uint16_t)tenths;
    dst->tileX = clamp_i16(sContext.game.playerTileX);
    dst->tileY = clamp_i16(sContext.game.playerTileY);
    dst->tileZ = clamp_i16(sContext.game.playerTileZ);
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

    if (!hadPrev) {
        return;
    }

    if (prev.inGame && cur.inGame && cur.zoneId != prev.zoneId) {
        NitroOtelSpanRecord sp;
        NitroPort_OtelSpanInit(&sp, "bw2.context.zone_change", NITRO_OTEL_SPAN_INTERNAL);
        NitroPort_OtelSpanAttrInt(&sp, "game.zone.prev_id", (int64_t)prev.zoneId);
        if (cur.overlays[0] != '\0') {
            NitroPort_OtelSpanAttrStr(&sp, "game.overlays", cur.overlays);
        }
        NitroPort_OtelSpanEnd(&sp);
    }
    if (prev.scene[0] != '\0' && cur.scene[0] != '\0' && strcmp(prev.scene, cur.scene) != 0) {
        NitroOtelSpanRecord sp;
        NitroPort_OtelSpanInit(&sp, "bw2.context.scene_change", NITRO_OTEL_SPAN_INTERNAL);
        NitroPort_OtelSpanAttrStr(&sp, "game.scene.prev", prev.scene);
        if (cur.overlays[0] != '\0') {
            NitroPort_OtelSpanAttrStr(&sp, "game.overlays", cur.overlays);
        }
        NitroPort_OtelSpanEnd(&sp);
    }
    if (prev.inGame && cur.inGame && cur.weatherId != prev.weatherId) {
        NitroOtelSpanRecord sp;
        NitroPort_OtelSpanInit(&sp, "bw2.context.weather_change", NITRO_OTEL_SPAN_INTERNAL);
        NitroPort_OtelSpanAttrStr(&sp, "game.weather.prev", NitroOtel_WeatherName(prev.weatherId));
        NitroPort_OtelSpanAttrInt(&sp, "game.weather.id", (int64_t)cur.weatherId);
        NitroPort_OtelSpanEnd(&sp);
    }
    if (!prev.battleActive && cur.battleActive) {
        NitroOtelSpanRecord sp;
        NitroPort_OtelSpanInit(&sp, "bw2.context.battle_start", NITRO_OTEL_SPAN_INTERNAL);
        NitroPort_OtelSpanAttrInt(&sp, "game.battle.opponent_count", (int64_t)cur.battleOppCount);
        if (cur.battleTrainer0 != 0u) {
            NitroPort_OtelSpanAttrInt(&sp, "game.battle.trainer_id", (int64_t)cur.battleTrainer0);
        }
        if (cur.battleTrainer1 != 0u) {
            NitroPort_OtelSpanAttrInt(&sp, "game.battle.trainer2_id", (int64_t)cur.battleTrainer1);
        }
        if (cur.battleLeadSpecies != 0u) {
            NitroPort_OtelSpanAttrInt(&sp, "game.battle.lead_species", (int64_t)cur.battleLeadSpecies);
        }
        NitroPort_OtelSpanEnd(&sp);
    } else if (prev.battleActive && !cur.battleActive) {
        NitroOtelSpanRecord sp;
        NitroPort_OtelSpanInit(&sp, "bw2.context.battle_end", NITRO_OTEL_SPAN_INTERNAL);
        NitroPort_OtelSpanAttrStr(&sp, "game.battle.kind", NitroOtel_BattleKindName(prev.battleKind));
        NitroPort_OtelSpanAttrStr(&sp, "game.battle.style", NitroOtel_BattleStyleName(prev.battleStyle));
        NitroPort_OtelSpanEnd(&sp);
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
        NitroPort_OtelSpanInit(&sp, "bw2.context.scene_change", NITRO_OTEL_SPAN_INTERNAL);
        NitroPort_OtelSpanAttrStr(&sp, "game.scene.prev", prevScene);
        if (overlays != NULL && overlays[0] != '\0') {
            NitroPort_OtelSpanAttrStr(&sp, "game.overlays", overlays);
        }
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
        NitroPort_OtelSpanInit(&sp, "bw2.context.graphics_change", NITRO_OTEL_SPAN_INTERNAL);
        NitroPort_OtelSpanAttrStr(&sp, "gfx.filter_2d", NitroOtel_Filter2dName(rtCtx->filter2d));
        NitroPort_OtelSpanAttrStr(&sp, "gfx.filter_3d", NitroOtel_Filter3dName(rtCtx->filter3d));
        NitroPort_OtelSpanAttrBool(&sp, "gfx.wide_800px", rtCtx->wide800);
        NitroPort_OtelSpanAttrBool(&sp, "gfx.sprite_crisp", rtCtx->spriteCrisp);
        NitroPort_OtelSpanAttrBool(&sp, "gfx.outlines", rtCtx->outlines);
        NitroPort_OtelSpanAttrBool(&sp, "gfx.shadows", rtCtx->shadows);
        NitroPort_OtelSpanAttrBool(&sp, "gfx.color_grade", rtCtx->colorGrade);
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
    otel_ensure_locks();
    LightLock_Lock(&sLock);
    sContext.game.battleEffectId = effectId;
    LightLock_Unlock(&sLock);
}

void NitroPort_OtelBattleMoveStart(uint16_t moveId, uint8_t attackerSlot,
                                   uint8_t targetSlot, uint8_t variant)
{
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
}

void NitroPort_OtelBattleMoveEnd(void)
{
    int wasOpen;
    NitroOtelSpanRecord finished;

    otel_ensure_locks();
    LightLock_Lock(&sLock);
    sContext.game.battleMoveActive = 0u;
    sContext.game.battleMoveId = 0u;
    sContext.game.battleMoveAttacker = 0u;
    sContext.game.battleMoveTarget = 0u;
    sContext.game.battleMoveVariant = 0u;
    LightLock_Unlock(&sLock);

    wasOpen = sActiveMoveSpanOpen;
    if (wasOpen) {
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

    otel_ensure_locks();
    nowNs = NitroPort_OtelNowUnixNano();
    frame = cur_frame();
    vblank = cur_vblank();
    scope_current(tid, sid);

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

    sink = __atomic_load_n(&sScreenSink, __ATOMIC_ACQUIRE);
    if (sink != NULL) {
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
    _vsnprintf_r(_REENT, formatted, sizeof(formatted), fmt, args);
    NitroPort_OtelLogAttrs(severity, subsystem, formatted, NULL, 0);
}

void NitroPort_OtelLog(uint8_t severity, const char *subsystem, const char *fmt, ...)
{
    va_list args;
    va_start(args, fmt);
    NitroPort_OtelLogV(severity, subsystem, fmt, args);
    va_end(args);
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
            NitroPort_OtelSpanSetStatus(&sp, NITRO_OTEL_STATUS_ERROR, "audio stream refill dropped");
        }
        NitroPort_OtelSpanEmit(&sp);
    }
}

void NitroPort_OtelRecordPerfWindow(const NitroOtelPerfWindow *window)
{
    uint64_t nowNs;

    if (window == NULL) return;
    otel_ensure_locks();
    nowNs = NitroPort_OtelNowUnixNano();

    LightLock_Lock(&sLock);
    sMetrics.seq++;
    sMetrics.windowStartTimeUnixNano = sHasMetrics ? sMetrics.timeUnixNano : sStartUnixNs;
    sMetrics.timeUnixNano = nowNs;
    sMetrics.perf = *window;
    sMetrics.context = sContext;
    sMetrics.totalTexConverted += window->texConvertedDelta;
    sMetrics.totalUpperPresentDropped += window->displayUpperPresentDroppedDelta;
    sMetrics.totalScenesDropped += window->displayScenesDroppedDelta;
    sMetrics.totalDrawsCut += window->displayDrawsCutDelta;
    sMetrics.otelMetricsEmitted++;
    sMetrics.otelSdFlushMsTotal = (double)__atomic_load_n(&sSdWriteTicks, __ATOMIC_RELAXED) * 1000.0 / SYSCLOCK_ARM11;
    sHasMetrics = 1;
    LightLock_Unlock(&sLock);

    sd_signal_or_drain();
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
