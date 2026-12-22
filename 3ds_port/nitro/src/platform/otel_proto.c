/*
 * Portable OpenTelemetry (OTLP/JSON v1) serializer, histogram calculator,
 * subsystem/severity classifier, ID generator, and file rotator.
 *
 * Host-testable pure C99 (zero 3DS/libctru dependencies).
 */

#include <nitro_port_otel.h>

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#ifdef __3DS__
#include <reent.h>
#define OTEL_SNPRINTF(buf, sz, ...) _snprintf_r(_REENT, (buf), (sz), __VA_ARGS__)
#else
#define OTEL_SNPRINTF(buf, sz, ...) snprintf((buf), (sz), __VA_ARGS__)
#endif

/* Explicit frame/LCD interval histogram buckets (milliseconds):
 * tuned for 60 Hz (16.71 ms), 30 Hz (33.43 ms), 20 Hz (50.14 ms), and stalls. */
const double NITRO_OTEL_FRAME_BOUNDS[NITRO_OTEL_HIST_BOUNDS] = {
    4.0, 8.0, 12.0, 17.5, 22.0, 34.5, 51.0, 68.0, 100.0, 250.0
};

/* ----------------------------------------------------------- string helpers */

static void copy_str(char *dst, size_t cap, const char *src)
{
    size_t n;
    if (dst == NULL || cap == 0) {
        return;
    }
    if (src == NULL) {
        dst[0] = '\0';
        return;
    }
    n = strlen(src);
    if (n >= cap) {
        n = cap - 1;
    }
    memcpy(dst, src, n);
    dst[n] = '\0';
}

static int is_finite_dbl(double v)
{
    return (v == v) && ((v - v) == 0.0);
}

static double clean_dbl(double v)
{
    return is_finite_dbl(v) ? v : 0.0;
}

static int ci_contains(const char *hay, const char *needle)
{
    size_t nlen;
    const char *p;
    if (hay == NULL || needle == NULL || needle[0] == '\0') {
        return 0;
    }
    nlen = strlen(needle);
    for (p = hay; *p != '\0'; p++) {
        size_t i = 0;
        while (i < nlen && p[i] != '\0' &&
               tolower((unsigned char)p[i]) == tolower((unsigned char)needle[i])) {
            i++;
        }
        if (i == nlen) {
            return 1;
        }
    }
    return 0;
}

/* ----------------------------------------------------------- attributes */

void NitroOtel_AttrStr(NitroOtelAttr *a, const char *key, const char *val)
{
    if (a == NULL) return;
    memset(a, 0, sizeof(*a));
    copy_str(a->key, sizeof(a->key), key);
    a->type = NITRO_OTEL_ATTR_STRING;
    copy_str(a->u.strVal, sizeof(a->u.strVal), val);
}

void NitroOtel_AttrInt(NitroOtelAttr *a, const char *key, int64_t val)
{
    if (a == NULL) return;
    memset(a, 0, sizeof(*a));
    copy_str(a->key, sizeof(a->key), key);
    a->type = NITRO_OTEL_ATTR_INT;
    a->u.intVal = val;
}

void NitroOtel_AttrDbl(NitroOtelAttr *a, const char *key, double val)
{
    if (a == NULL) return;
    memset(a, 0, sizeof(*a));
    copy_str(a->key, sizeof(a->key), key);
    a->type = NITRO_OTEL_ATTR_DOUBLE;
    a->u.dblVal = clean_dbl(val);
}

void NitroOtel_AttrBool(NitroOtelAttr *a, const char *key, int val)
{
    if (a == NULL) return;
    memset(a, 0, sizeof(*a));
    copy_str(a->key, sizeof(a->key), key);
    a->type = NITRO_OTEL_ATTR_BOOL;
    a->u.boolVal = val ? 1u : 0u;
}

/* ----------------------------------------------------------- histograms */

static int cmp_double(const void *a, const void *b)
{
    double da = *(const double *)a;
    double db = *(const double *)b;
    return (da > db) - (da < db);
}

void NitroOtel_HistogramCompute(NitroOtelHistogram *out, const double *samplesMs, size_t count, uint32_t lost)
{
    double sorted[256];
    size_t i, n;
    double sum = 0.0;

    if (out == NULL) {
        return;
    }
    memset(out, 0, sizeof(*out));
    out->lost = lost;
    if (samplesMs == NULL || count == 0) {
        return;
    }

    n = count;
    if (n > 256u) {
        n = 256u;
    }
    for (i = 0; i < count; i++) {
        double v = clean_dbl(samplesMs[i]);
        size_t b = 0;
        sum += v;
        if (i == 0 || v < out->minVal) out->minVal = v;
        if (i == 0 || v > out->maxVal) out->maxVal = v;
        while (b < NITRO_OTEL_HIST_BOUNDS && v > NITRO_OTEL_FRAME_BOUNDS[b]) {
            b++;
        }
        out->bucketCounts[b]++;
        if (i < n) {
            sorted[i] = v;
        }
    }
    out->count = (uint64_t)count;
    out->sum = sum;
    qsort(sorted, n, sizeof(sorted[0]), cmp_double);
    out->p50 = sorted[((50u * n + 99u) / 100u) - 1u];
    out->p95 = sorted[((95u * n + 99u) / 100u) - 1u];
    out->p99 = sorted[((99u * n + 99u) / 100u) - 1u];
}

/* ------------------------------------------------- subsystem & severity */

void NitroOtel_ParseSubsystem(const char *raw, char *outSubsys, size_t subsysCap, const char **outMsg)
{
    const char *p = raw;

    if (outSubsys != NULL && subsysCap > 0) {
        outSubsys[0] = '\0';
    }
    if (outMsg != NULL) {
        *outMsg = raw != NULL ? raw : "";
    }
    if (raw == NULL) {
        return;
    }
    while (*p == ' ') p++;
    if (*p == '[') {
        const char *end = strchr(p + 1, ']');
        if (end != NULL && end > p + 1 && (size_t)(end - (p + 1)) < NITRO_OTEL_SUBSYS_MAX) {
            size_t len = (size_t)(end - (p + 1));
            int valid = 1;
            size_t i;
            for (i = 0; i < len; i++) {
                unsigned char c = (unsigned char)p[1 + i];
                if (!(isalnum(c) || c == '_' || c == '-' || c == ' ')) {
                    valid = 0;
                    break;
                }
            }
            if (valid) {
                if (outSubsys != NULL && subsysCap > 0) {
                    size_t n = len < subsysCap - 1 ? len : subsysCap - 1;
                    memcpy(outSubsys, p + 1, n);
                    outSubsys[n] = '\0';
                }
                p = end + 1;
                while (*p == ' ') p++;
                if (outMsg != NULL) {
                    *outMsg = p;
                }
                return;
            }
        }
    }
    copy_str(outSubsys, subsysCap, "runtime");
}

static int str_in_list(const char *s, const char *const *list)
{
    size_t i;
    if (s == NULL || s[0] == '\0') {
        return 0;
    }
    for (i = 0; list[i] != NULL; i++) {
        if (strcmp(s, list[i]) == 0) {
            return 1;
        }
    }
    return 0;
}

uint8_t NitroOtel_InferSeverity(const char *subsystem, const char *body)
{
    static const char *const kTraceSubsystems[] = {
        "gxtr", "gxcol", "gxscrn", "gxshade", "gxraw", "gxrb", "gxlite",
        "gxentry", "gxsec", "swrast", "swdbg", "sw3d", "swtex", "swimg",
        "swcap", "blendcheck", "objcheck", "evacheck", "line", "subobj",
        "2ddiff", "2dwhy", "2dvram", "2dregs", "objwhy", "battle-tex",
        "udp", "pxi", "sndring", "alarm", "vcnt", "spin", "stack",
        "thread", "threads", "where",
        "game.flag", "game.work", "battle.effect", "battle.sprite",
        "input.analog",
        NULL
    };
    static const char *const kDebugSubsystems[] = {
        "pak", "pakmiss", "2d", "gx3d", "gx3dstate", "compose", "snd",
        "env", "validate", "perf",
        "game.script", "game.proc", "game.scene", "game.box",
        "game.pokedex", "game.world", "game.position", "game.encounter", "game.dexnav",
        "input.button", "input.touch", "input.hardware",
        "battle.turn", "battle.combat", "battle.status", "battle.switch",
        "battle.reward", "audio.bgm",
        NULL
    };
    int isFallback = 0;

    if (subsystem != NULL && strcmp(subsystem, "crash") == 0) {
        return NITRO_OTEL_SEV_FATAL;
    }
    if (body != NULL) {
        if (strncmp(body, "CRASH:", 6) == 0 || ci_contains(body, "OS_Terminate") ||
            ci_contains(body, "prefetch abort") || ci_contains(body, "data abort") ||
            ci_contains(body, "undefined instruction") || ci_contains(body, "SIGABRT") ||
            ci_contains(body, "panic") || ci_contains(body, "fatal")) {
            return NITRO_OTEL_SEV_FATAL;
        }

        /* Recoverable fallbacks (SD fallback, default settings, stubbed API) are WARN, not ERROR. */
        isFallback = ci_contains(body, "falling back") ||
                     ci_contains(body, "using defaults") ||
                     ci_contains(body, "using real RTC") ||
                     ci_contains(body, "staying on SD") ||
                     ci_contains(body, "answered as failed");
        if (isFallback) {
            return NITRO_OTEL_SEV_WARN;
        }

        {
            int hasErrWord = ci_contains(body, "error");
            int isZeroErr = hasErrWord && (
                ci_contains(body, "0 stack errors") ||
                ci_contains(body, "0 errors") ||
                ci_contains(body, "errors=0") ||
                ci_contains(body, "errors: 0"));
            int hasErrno = ci_contains(body, "errno ");
            int isZeroErrno = hasErrno && ci_contains(body, "errno 0");
            if (ci_contains(body, "failed") || (hasErrWord && !isZeroErr) ||
                (hasErrno && !isZeroErrno) ||
                ci_contains(body, "couldn't") || ci_contains(body, "could not") ||
                ci_contains(body, "can't ") || ci_contains(body, "cannot ") ||
                ci_contains(body, "out of memory") || ci_contains(body, "invalid") ||
                ci_contains(body, "missing or truncated") ||
                ci_contains(body, "required data pack missing") ||
                ci_contains(body, "size mismatch") ||
                ci_contains(body, "timed out") ||
                ci_contains(body, "not at all") ||
                ci_contains(body, "-> FAIL")) {
                return NITRO_OTEL_SEV_ERROR;
            }
        }
        {
            int hasLost = ci_contains(body, "lost:");
            int isZeroLost = hasLost && ci_contains(body, "lost: 0");
            int hasDrop = ci_contains(body, "dropped");
            int isNormalCapEvict = hasDrop && ci_contains(body, "screen's copy dropped");
            int isZeroDrop = hasDrop && (
                isNormalCapEvict ||
                ci_contains(body, "0 dropped") ||
                ci_contains(body, "dropped: 0") ||
                ci_contains(body, "dropped=0"));
            int hasLeftOut = ci_contains(body, "left out");
            int isWideArtShare = hasLeftOut && subsystem != NULL &&
                                 strcmp(subsystem, "wide art") == 0 &&
                                 ci_contains(body, "shared ");
            if ((hasDrop && !isZeroDrop) || (hasLeftOut && !isWideArtShare) ||
                (hasLost && !isZeroLost) || ci_contains(body, "wi-fi lost") ||
                ci_contains(body, "not enough") || ci_contains(body, "no VRAM") ||
                ci_contains(body, "no memory") || ci_contains(body, "no linear memory") ||
                ci_contains(body, "no room") || ci_contains(body, "no socket") ||
                ci_contains(body, "no UDP socket") || ci_contains(body, "no thread") ||
                ci_contains(body, "unavailable") || ci_contains(body, "not implemented") ||
                ci_contains(body, "isn't implemented") || ci_contains(body, "overrun") ||
                ci_contains(body, "disconnected") || ci_contains(body, "queue full") ||
                ci_contains(body, "sockets busy") || ci_contains(body, "isn't finite") ||
                ci_contains(body, "isn't in the data pack") ||
                ci_contains(body, "isn't an address") || ci_contains(body, "-> MISSING") ||
                ci_contains(body, "truncated") || ci_contains(body, "CRC mismatch") ||
                ci_contains(body, "diff at ") || ci_contains(body, "didn't stop") ||
                ci_contains(body, "waiting >") || ci_contains(body, "no 3D scene in time") ||
                ci_contains(body, "off for now") || ci_contains(body, "too small") ||
                ci_contains(body, "too many") || ci_contains(body, "no whole certificate") ||
                ci_contains(body, "network isn't there") || ci_contains(body, "never started") ||
                ci_contains(body, "stopped at ") || ci_contains(body, "no V-blank for")) {
                return NITRO_OTEL_SEV_WARN;
            }
        }
    }
    if (subsystem != NULL) {
        if (strcmp(subsystem, "hitch") == 0 || strcmp(subsystem, "stall") == 0 ||
            strcmp(subsystem, "texstale") == 0) {
            return NITRO_OTEL_SEV_WARN;
        }
        if (str_in_list(subsystem, kTraceSubsystems)) {
            return NITRO_OTEL_SEV_TRACE;
        }
        if (strcmp(subsystem, "nvram") == 0 && body != NULL &&
            (strncmp(body, "rd ", 3) == 0 || strncmp(body, "pw ", 3) == 0 ||
             strncmp(body, "write cb", 8) == 0)) {
            return NITRO_OTEL_SEV_TRACE;
        }
        if (str_in_list(subsystem, kDebugSubsystems)) {
            return NITRO_OTEL_SEV_DEBUG;
        }
        if (body != NULL) {
            if (strcmp(subsystem, "texcache") == 0 && ci_contains(body, "hits=")) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "capture") == 0 &&
                (strncmp(body, "arm ", 4) == 0 || ci_contains(body, "copied for") ||
                 ci_contains(body, "drawn from") || ci_contains(body, "screen's copy dropped"))) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "wm") == 0 &&
                (strncmp(body, "request ", 8) == 0 || strncmp(body, "a scan", 6) == 0 ||
                 strncmp(body, "WVR ", 4) == 0)) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "net") == 0 &&
                (strncmp(body, "TCP ", 4) == 0 || strncmp(body, "DHCP ", 5) == 0 ||
                 ci_contains(body, "reset the connection"))) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "script") == 0 && strncmp(body, "step ", 5) == 0) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "nitro") == 0 && ci_contains(body, "overlay ov338 ")) {
                return NITRO_OTEL_SEV_TRACE;
            }
            if (strcmp(subsystem, "nitro") == 0 &&
                (ci_contains(body, "overlay ") || ci_contains(body, "the process's threads:") ||
                 ci_contains(body, "thread switching:"))) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "options") == 0 &&
                !ci_contains(body, "loaded ") && !ci_contains(body, "migrated ") &&
                !ci_contains(body, "changed") && !ci_contains(body, "written") &&
                !ci_contains(body, "applied")) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "wide art") == 0 && strncmp(body, "picture ", 8) == 0) {
                return NITRO_OTEL_SEV_DEBUG;
            }
        }
    }
    return NITRO_OTEL_SEV_INFO;
}

const char *NitroOtel_InferEventName(const char *subsystem, const char *body)
{
    if (subsystem != NULL) {
        if (strcmp(subsystem, "crash") == 0) return "bw2.crash";
        if (strcmp(subsystem, "context") == 0) return "bw2.context.snapshot";
        if (strcmp(subsystem, "capture") == 0) return "bw2.capture";
        if (strcmp(subsystem, "shot") == 0) return "bw2.shot";
        if (strcmp(subsystem, "options") == 0) return "bw2.options";
        if (strcmp(subsystem, "livesync") == 0) return "bw2.livesync";
        if (strcmp(subsystem, "linkroom") == 0) return "bw2.linkroom";
        if (strcmp(subsystem, "online") == 0) return "bw2.online";
        if (strcmp(subsystem, "pak") == 0 || strcmp(subsystem, "pakmiss") == 0) return "bw2.pak";
        if (strcmp(subsystem, "audio") == 0 || strcmp(subsystem, "snd") == 0) return "bw2.audio";
        if (strcmp(subsystem, "audio.bgm") == 0) return "bw2.audio.bgm";
        if (strcmp(subsystem, "perf") == 0) return "bw2.perf";
        if (strcmp(subsystem, "gpu") == 0 || strcmp(subsystem, "gx3d") == 0) return "bw2.gpu";
        if (strcmp(subsystem, "compose") == 0) return "bw2.compose";
        if (strcmp(subsystem, "texcache") == 0) return "bw2.texcache";
        if (strcmp(subsystem, "render2d") == 0 || strcmp(subsystem, "2d") == 0) return "bw2.render2d";
        if (strcmp(subsystem, "hitch") == 0) return "bw2.display.hitch";
        if (strcmp(subsystem, "stall") == 0) return "bw2.stall";
        if (strcmp(subsystem, "replay") == 0 || strcmp(subsystem, "script") == 0) return "bw2.replay";
        if (strcmp(subsystem, "texstale") == 0) return "bw2.texture.stale";
        if (strcmp(subsystem, "quit") == 0) return "bw2.lifecycle.quit";
        if (strcmp(subsystem, "pokebw2") == 0) return "bw2.lifecycle";
        if (strcmp(subsystem, "save") == 0 || strcmp(subsystem, "card") == 0) return "bw2.save";
        if (strcmp(subsystem, "extdata") == 0) return "bw2.extdata";
        if (strcmp(subsystem, "nvram") == 0) return "bw2.nvram";
        if (strcmp(subsystem, "net") == 0 || strcmp(subsystem, "wm") == 0 || strcmp(subsystem, "udp") == 0) return "bw2.network";
        if (strcmp(subsystem, "wide art") == 0) return "bw2.wideart";
        if (strcmp(subsystem, "bb2") == 0) return "bw2.boundless";
        /* Structured gameplay & battle hook event names */
        if (strcmp(subsystem, "game.lifecycle") == 0) return "bw2.game.lifecycle";
        if (strcmp(subsystem, "game.zone") == 0) return "bw2.game.zone";
        if (strcmp(subsystem, "game.scene") == 0) return "bw2.game.scene";
        if (strcmp(subsystem, "game.proc") == 0) return "bw2.game.proc";
        if (strcmp(subsystem, "game.item") == 0) return "bw2.game.item";
        if (strcmp(subsystem, "game.money") == 0) return "bw2.game.money";
        if (strcmp(subsystem, "game.party") == 0) return "bw2.game.party";
        if (strcmp(subsystem, "game.box") == 0) return "bw2.game.box";
        if (strcmp(subsystem, "game.pokedex") == 0) return "bw2.game.pokedex";
        if (strcmp(subsystem, "game.save") == 0) return "bw2.game.save";
        if (strcmp(subsystem, "game.progress") == 0) return "bw2.game.progress";
        if (strcmp(subsystem, "game.world") == 0) return "bw2.game.world";
        if (strcmp(subsystem, "game.position") == 0) return "bw2.game.position";
        if (strcmp(subsystem, "game.script") == 0) return "bw2.game.script";
        if (strcmp(subsystem, "game.flag") == 0) return "bw2.game.flag";
        if (strcmp(subsystem, "game.work") == 0) return "bw2.game.work";
        if (strcmp(subsystem, "game.trade") == 0) return "bw2.game.trade";
        if (strcmp(subsystem, "game.grotto") == 0) return "bw2.game.grotto";
        if (strcmp(subsystem, "game.encounter") == 0) return "bw2.game.encounter";
        if (strcmp(subsystem, "game.dexnav") == 0) return "bw2.game.dexnav";
        if (strcmp(subsystem, "game.nuzlocke") == 0) return "bw2.game.nuzlocke";
        if (strcmp(subsystem, "input.button") == 0) return "bw2.input.button";
        if (strcmp(subsystem, "input.touch") == 0) return "bw2.input.touch";
        if (strcmp(subsystem, "input.analog") == 0) return "bw2.input.analog";
        if (strcmp(subsystem, "input.hardware") == 0) return "bw2.input.hardware";
        if (strcmp(subsystem, "battle.lifecycle") == 0) return "bw2.battle.lifecycle";
        if (strcmp(subsystem, "battle.turn") == 0) return "bw2.battle.turn";
        if (strcmp(subsystem, "battle.action") == 0) return "bw2.battle.action";
        if (strcmp(subsystem, "battle.move") == 0) return "bw2.battle.move";
        if (strcmp(subsystem, "battle.effect") == 0) return "bw2.battle.effect";
        if (strcmp(subsystem, "battle.combat") == 0) return "bw2.battle.combat";
        if (strcmp(subsystem, "battle.status") == 0) return "bw2.battle.status";
        if (strcmp(subsystem, "battle.switch") == 0) return "bw2.battle.switch";
        if (strcmp(subsystem, "battle.catch") == 0) return "bw2.battle.catch";
        if (strcmp(subsystem, "battle.reward") == 0) return "bw2.battle.reward";
        if (strcmp(subsystem, "battle.mega") == 0) return "bw2.battle.mega";
        if (strcmp(subsystem, "battle.sprite") == 0) return "bw2.battle.sprite";
    }
    if (body != NULL) {
        if (strncmp(body, "CRASH", 5) == 0) return "bw2.crash";
        if (strstr(body, "overlay ") != NULL && strstr(body, " loaded") != NULL) return "bw2.overlay.load";
        if (strstr(body, "overlay ") != NULL && strstr(body, " unloaded") != NULL) return "bw2.overlay.unload";
    }
    return "bw2.log";
}

static const char *infer_span_error_type(const char *spanName)
{
    if (spanName == NULL) return "runtime_error";
    if (strcmp(spanName, "bw2.game.stall") == 0) return "game_stall";
    if (strcmp(spanName, "bw2.port.stall") == 0) return "port_stall";
    if (strcmp(spanName, "bw2.display.hitch") == 0) return "display_hitch";
    if (strcmp(spanName, "bw2.display.late_3d") == 0) return "late_3d";
    if (strcmp(spanName, "bw2.speed.transition") == 0) return "fast_forward_stepdown";
    if (strcmp(spanName, "bw2.audio.stream_refill") == 0) return "audio_stream_drop";
    if (strcmp(spanName, "bw2.crash.exception") == 0) return "cpu_exception";
    if (strcmp(spanName, "bw2.crash.terminate") == 0) return "os_terminate";
    if (strcmp(spanName, "bw2.crash.abort") == 0) return "sigabrt";
    return spanName;
}

const char *NitroOtel_SeverityText(uint8_t severityNumber)
{
    if (severityNumber >= 21u) return "FATAL";
    if (severityNumber >= 17u) return "ERROR";
    if (severityNumber >= 13u) return "WARN";
    if (severityNumber >= 9u)  return "INFO";
    if (severityNumber >= 5u)  return "DEBUG";
    return "TRACE";
}

const char *NitroOtel_FacingName(uint8_t facing)
{
    switch (facing) {
    case 0u: return "north";
    case 1u: return "south";
    case 2u: return "west";
    case 3u: return "east";
    default: return "unknown";
    }
}

const char *NitroOtel_MoveModeName(uint8_t moveMode)
{
    switch (moveMode) {
    case 0u: return "walk";
    case 1u: return "bike";
    case 2u: return "surf";
    case 3u: return "dive";
    case 4u: return "rail";
    default: return "unknown";
    }
}

const char *NitroOtel_SeasonName(uint8_t season)
{
    switch (season) {
    case 0u: return "spring";
    case 1u: return "summer";
    case 2u: return "autumn";
    case 3u: return "winter";
    default: return "unknown";
    }
}

const char *NitroOtel_DayPeriodName(uint8_t dayPeriod)
{
    switch (dayPeriod) {
    case 0u: return "morning";
    case 1u: return "day";
    case 2u: return "evening";
    case 3u: return "night";
    case 4u: return "late_night";
    default: return "unknown";
    }
}

const char *NitroOtel_WeatherName(uint16_t weatherId)
{
    switch (weatherId) {
    case 0u:  return "sunny";
    case 1u:  return "snow";
    case 2u:  return "rain";
    case 3u:  return "sandstorm";
    case 4u:  return "blizzard";
    case 5u:  return "petals";
    case 6u:  return "thunderstorm";
    case 7u:  return "gusty_rain";
    case 8u:  return "diamond_dust";
    case 9u:  return "tint";
    case 10u: return "entralink_white";
    case 11u: return "entralink_black";
    case 12u: return "sandstorm_2";
    case 13u: return "entralink_white_unvisited";
    case 14u: return "entralink_black_unvisited";
    case 0xFFFFu: return "none";
    default:  return "unknown";
    }
}

const char *NitroOtel_DifficultyName(uint8_t difficulty)
{
    switch (difficulty) {
    case 0u: return "easy";
    case 1u: return "normal";
    case 2u: return "challenge";
    default: return "unknown";
    }
}

const char *NitroOtel_BattleKindName(uint8_t battleKind)
{
    switch (battleKind) {
    case 1u: return "wild";
    case 2u: return "trainer";
    default: return "none";
    }
}

const char *NitroOtel_BattleStyleName(uint8_t battleStyle)
{
    switch (battleStyle) {
    case 0u: return "single";
    case 1u: return "double";
    case 2u: return "triple";
    case 3u: return "rotation";
    default: return "unknown";
    }
}

const char *NitroOtel_Filter2dName(uint8_t filter2d)
{
    switch (filter2d) {
    case 0u: return "sharp";
    case 1u: return "nearest";
    case 2u: return "smooth";
    case 3u: return "scale2x";
    case 4u: return "xbrz";
    default: return "unknown";
    }
}

const char *NitroOtel_Filter3dName(uint8_t filter3d)
{
    switch (filter3d) {
    case 0u: return "off";
    case 1u: return "nearest";
    case 2u: return "smooth";
    case 3u: return "xbrz";
    case 4u: return "xbrz_smooth";
    default: return "unknown";
    }
}

/* ----------------------------------------------------- W3C Trace/Span IDs */

static uint64_t splitmix64(uint64_t x)
{
    x += 0x9E3779B97F4A7C15ULL;
    x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ULL;
    x = (x ^ (x >> 27)) * 0x94D049BB133111EBULL;
    return x ^ (x >> 31);
}

static void put_be64(uint8_t *dst, uint64_t v)
{
    int i;
    for (i = 7; i >= 0; i--) {
        dst[i] = (uint8_t)(v & 0xFFu);
        v >>= 8;
    }
}

void NitroOtel_GenTraceId(uint8_t out[16], uint64_t seedA, uint64_t seedB)
{
    uint64_t hi = splitmix64(seedA ^ 0xA5A5A5A5A5A5A5A5ULL);
    uint64_t lo = splitmix64(seedB ^ hi);
    if (hi == 0 && lo == 0) {
        lo = 1;
    }
    put_be64(out, hi);
    put_be64(out + 8, lo);
}

void NitroOtel_GenSpanId(uint8_t out[8], uint64_t seed)
{
    uint64_t v = splitmix64(seed ^ 0x5A5A5A5A5A5A5A5AULL);
    if (v == 0) {
        v = 1;
    }
    put_be64(out, v);
}

/* --------------------------------------------------------- file rotation */

void NitroOtel_RotateFiles(const char *runtimeDir)
{
    char curPath[280], prevPath[280], from[300], to[300];
    int i;

    if (runtimeDir == NULL || runtimeDir[0] == '\0') {
        return;
    }
    OTEL_SNPRINTF(curPath, sizeof(curPath), "%s/telemetry.otel.jsonl", runtimeDir);
    OTEL_SNPRINTF(prevPath, sizeof(prevPath), "%s/telemetry_prev.otel.jsonl", runtimeDir);
    if (access(curPath, F_OK) != 0) {
        return;
    }
    for (i = 11; i >= 2; i--) {
        OTEL_SNPRINTF(to, sizeof(to), "%s/telemetry_prev_%02d.otel.jsonl", runtimeDir, i);
        if (i == 2) {
            rename(prevPath, to);
        } else {
            OTEL_SNPRINTF(from, sizeof(from), "%s/telemetry_prev_%02d.otel.jsonl", runtimeDir, i - 1);
            rename(from, to);
        }
    }
    rename(curPath, prevPath);
}

/* ------------------------------------------------ streaming JSON primitives */

typedef struct JsonOut {
    NitroOtelWriteFn fn;
    void *ctx;
    int err;
} JsonOut;

static void j_raw(JsonOut *o, const char *s, size_t len)
{
    if (o->err != 0 || len == 0) return;
    if (o->fn(o->ctx, s, len) != 0) {
        o->err = -1;
    }
}

static void j_lit(JsonOut *o, const char *s)
{
    j_raw(o, s, strlen(s));
}

static void j_str(JsonOut *o, const char *s)
{
    static const char hex[] = "0123456789abcdef";
    const unsigned char *p = (const unsigned char *)(s != NULL ? s : "");
    char buf[128];
    size_t used = 0;

    j_raw(o, "\"", 1);
    while (*p != '\0' && o->err == 0) {
        unsigned char c = *p++;
        if (used + 8 > sizeof(buf)) {
            j_raw(o, buf, used);
            used = 0;
        }
        if (c == '"')       { buf[used++] = '\\'; buf[used++] = '"'; }
        else if (c == '\\') { buf[used++] = '\\'; buf[used++] = '\\'; }
        else if (c == '\b') { buf[used++] = '\\'; buf[used++] = 'b'; }
        else if (c == '\f') { buf[used++] = '\\'; buf[used++] = 'f'; }
        else if (c == '\n') { buf[used++] = '\\'; buf[used++] = 'n'; }
        else if (c == '\r') { buf[used++] = '\\'; buf[used++] = 'r'; }
        else if (c == '\t') { buf[used++] = '\\'; buf[used++] = 't'; }
        else if (c < 0x20u) {
            buf[used++] = '\\'; buf[used++] = 'u'; buf[used++] = '0'; buf[used++] = '0';
            buf[used++] = hex[(c >> 4) & 0xFu];
            buf[used++] = hex[c & 0xFu];
        } else {
            buf[used++] = (char)c;
        }
    }
    if (used > 0) {
        j_raw(o, buf, used);
    }
    j_raw(o, "\"", 1);
}

static void j_u64_str(JsonOut *o, uint64_t v)
{
    char buf[24];
    char *p = buf + sizeof(buf);
    *--p = '"';
    do {
        *--p = (char)('0' + (v % 10ULL));
        v /= 10ULL;
    } while (v != 0ULL);
    *--p = '"';
    j_raw(o, p, (size_t)((buf + sizeof(buf)) - p));
}

static void j_i64_str(JsonOut *o, int64_t v)
{
    char buf[28];
    char *p = buf + sizeof(buf);
    uint64_t uv = (v < 0) ? (0ULL - (uint64_t)v) : (uint64_t)v;
    *--p = '"';
    do {
        *--p = (char)('0' + (uv % 10ULL));
        uv /= 10ULL;
    } while (uv != 0ULL);
    if (v < 0) {
        *--p = '-';
    }
    *--p = '"';
    j_raw(o, p, (size_t)((buf + sizeof(buf)) - p));
}

static void j_u32(JsonOut *o, uint32_t v)
{
    char buf[16];
    char *p = buf + sizeof(buf);
    do {
        *--p = (char)('0' + (v % 10u));
        v /= 10u;
    } while (v != 0u);
    j_raw(o, p, (size_t)((buf + sizeof(buf)) - p));
}

static void j_dbl(JsonOut *o, double v)
{
    char buf[40];
    int n = OTEL_SNPRINTF(buf, sizeof(buf), "%.4f", clean_dbl(v));
    if (n > 0) {
        /* Trim trailing fractional zeros for compact OTLP/JSON */
        char *dot = strchr(buf, '.');
        if (dot != NULL) {
            char *end = buf + n - 1;
            while (end > dot && *end == '0') {
                *end-- = '\0';
            }
            if (end == dot) {
                *end = '\0';
            }
            n = (int)strlen(buf);
        }
        j_raw(o, buf, (size_t)n);
    }
}

static int is_nonzero_bytes(const uint8_t *p, size_t n)
{
    size_t i;
    for (i = 0; i < n; i++) {
        if (p[i] != 0) return 1;
    }
    return 0;
}

static void j_hex_str(JsonOut *o, const uint8_t *bytes, size_t len)
{
    static const char hex[] = "0123456789abcdef";
    char buf[66];
    size_t i;
    if (len > 32u) len = 32u;
    buf[0] = '"';
    for (i = 0; i < len; i++) {
        buf[1 + i * 2] = hex[(bytes[i] >> 4) & 0xFu];
        buf[1 + i * 2 + 1] = hex[bytes[i] & 0xFu];
    }
    buf[1 + len * 2] = '"';
    j_raw(o, buf, 2 + len * 2);
}

static void j_kv_str(JsonOut *o, int *first, const char *k, const char *v)
{
    if (!*first) j_lit(o, ",");
    *first = 0;
    j_lit(o, "{\"key\":");
    j_str(o, k);
    j_lit(o, ",\"value\":{\"stringValue\":");
    j_str(o, v);
    j_lit(o, "}}");
}

static void j_kv_int(JsonOut *o, int *first, const char *k, int64_t v)
{
    if (!*first) j_lit(o, ",");
    *first = 0;
    j_lit(o, "{\"key\":");
    j_str(o, k);
    j_lit(o, ",\"value\":{\"intValue\":");
    j_i64_str(o, v);
    j_lit(o, "}}");
}

static void j_kv_dbl(JsonOut *o, int *first, const char *k, double v)
{
    if (!*first) j_lit(o, ",");
    *first = 0;
    j_lit(o, "{\"key\":");
    j_str(o, k);
    j_lit(o, ",\"value\":{\"doubleValue\":");
    j_dbl(o, v);
    j_lit(o, "}}");
}

static void j_kv_bool(JsonOut *o, int *first, const char *k, int v)
{
    if (!*first) j_lit(o, ",");
    *first = 0;
    j_lit(o, "{\"key\":");
    j_str(o, k);
    j_lit(o, ",\"value\":{\"boolValue\":");
    j_lit(o, v ? "true" : "false");
    j_lit(o, "}}");
}

static void j_attr_list(JsonOut *o, int *first, const NitroOtelAttr *attrs, uint8_t count)
{
    uint8_t i;
    for (i = 0; i < count; i++) {
        const NitroOtelAttr *a = &attrs[i];
        if (a->key[0] == '\0') continue;
        switch (a->type) {
        case NITRO_OTEL_ATTR_INT:    j_kv_int(o, first, a->key, a->u.intVal); break;
        case NITRO_OTEL_ATTR_DOUBLE: j_kv_dbl(o, first, a->key, a->u.dblVal); break;
        case NITRO_OTEL_ATTR_BOOL:   j_kv_bool(o, first, a->key, a->u.boolVal); break;
        default:                     j_kv_str(o, first, a->key, a->u.strVal); break;
        }
    }
}

static int attrs_has_key(const NitroOtelAttr *attrs, uint8_t count, const char *key)
{
    uint8_t i;
    if (attrs == NULL || key == NULL) return 0;
    for (i = 0; i < count; i++) {
        if (strcmp(attrs[i].key, key) == 0) {
            return 1;
        }
    }
    return 0;
}

const char *NitroOtel_CanonicalBuildVariant(const char *buildVar, const char *var)
{
    if (buildVar != NULL && buildVar[0] != '\0') {
        if (ci_contains(buildVar, "vol3")) return "bb2_vol3";
        if (ci_contains(buildVar, "vol1")) return "bb2_vol1";
        if (ci_contains(buildVar, "vol2")) return "bb2_vol2";
        if (ci_contains(buildVar, "white")) return "white-2";
        if (ci_contains(buildVar, "black")) return "black-2";
        return buildVar;
    }
    if (var != NULL && var[0] != '\0') {
        if (ci_contains(var, "vol3")) return "bb2_vol3";
        if (ci_contains(var, "vol1")) return "bb2_vol1";
        if (ci_contains(var, "vol2")) return "bb2_vol2";
        if (ci_contains(var, "white")) return "white-2";
        if (!ci_contains(var, "boundless") && !ci_contains(var, "bb2")) return "black-2";
    }
    return "";
}

static void j_resource(JsonOut *o, const NitroOtelResource *res)
{
    int first = 1;
    const char *svc = (res && res->serviceName[0]) ? res->serviceName : "bw2-3ds";
    const char *ns = (res && res->serviceNamespace[0]) ? res->serviceNamespace : "pokebw-3ds";
    const char *ver = (res && res->serviceVersion[0]) ? res->serviceVersion : NITRO_OTEL_BUILD_VERSION;
    const char *inst = (res && res->instanceId[0]) ? res->instanceId : "00000000";
    const char *rawVar = (res && res->variant[0]) ? res->variant : "black-2";
    const char *buildVar = NitroOtel_CanonicalBuildVariant(res ? res->buildVariant : NULL, rawVar);
    const char *gameVar = buildVar[0] != '\0' ? buildVar : (ci_contains(rawVar, "boundless") ? "bb2_vol2" : rawVar);
    const char *dev = (res && res->deviceModel[0]) ? res->deviceModel : "3ds";
    const char *prof = (res && res->buildProfile[0]) ? res->buildProfile : "release";
    const char *modelId = ci_contains(dev, "new") ? "KTR" : "CTR";
    const char *execName = ci_contains(gameVar, "vol3") ? "bb2_vol3.elf"
                         : ci_contains(gameVar, "vol1") ? "bb2_vol1.elf"
                         : (ci_contains(gameVar, "vol2") || ci_contains(gameVar, "bb2") || ci_contains(gameVar, "boundless")) ? "bb2_vol2.elf"
                         : ci_contains(gameVar, "white") ? "white-2.elf"
                         : "black-2.elf";

    j_lit(o, "{\"attributes\":[");
    j_kv_str(o, &first, "service.name", svc);
    j_kv_str(o, &first, "service.namespace", ns);
    j_kv_str(o, &first, "service.version", ver);
    j_kv_str(o, &first, "service.instance.id", inst);
    j_kv_str(o, &first, "deployment.environment.name", prof);
    j_kv_str(o, &first, "session.id", inst);
    j_kv_str(o, &first, "rum.sessionId", inst);
    j_kv_str(o, &first, "os.type", "nintendo_3ds");
    j_kv_str(o, &first, "os.name", "Nintendo 3DS Horizon OS");
    j_kv_str(o, &first, "host.arch", "arm32");
    j_kv_str(o, &first, "device.manufacturer", "Nintendo");
    j_kv_str(o, &first, "device.model.name", dev);
    j_kv_str(o, &first, "device.model.identifier", modelId);
    j_kv_str(o, &first, "process.executable.name", execName);
    j_kv_str(o, &first, "game.variant", gameVar);
    if (buildVar[0] != '\0') {
        j_kv_str(o, &first, "build.variant", buildVar);
    }
    j_kv_str(o, &first, "build.profile", prof);
    if (res && res->pakSource[0] != '\0') {
        j_kv_str(o, &first, "storage.pak.source", res->pakSource);
    }
    j_kv_str(o, &first, "telemetry.sdk.name", NITRO_OTEL_SDK_NAME);
    j_kv_str(o, &first, "telemetry.sdk.language", "c");
    j_kv_str(o, &first, "telemetry.sdk.version", NITRO_OTEL_SDK_VERSION);
    j_lit(o, "]}");
}

/* Per OTel spec (and ClickHouse/ClickStack compatibility), keep InstrumentationScope
 * static; dynamic dimensions belong on Resource/Metric/Span/Log attributes. */
static void j_scope(JsonOut *o)
{
    j_lit(o, "{\"name\":\"" NITRO_OTEL_SCOPE_NAME "\",\"version\":\"" NITRO_OTEL_SDK_VERSION "\"}");
}

static void j_obj_str(JsonOut *o, int *first, const char *k, const char *v)
{
    if (!*first) j_lit(o, ",");
    *first = 0;
    j_str(o, k);
    j_lit(o, ":");
    j_str(o, v);
}

static void j_obj_int(JsonOut *o, int *first, const char *k, int64_t v)
{
    char buf[28];
    char *p = buf + sizeof(buf);
    uint64_t uv = (v < 0) ? (0ULL - (uint64_t)v) : (uint64_t)v;
    if (!*first) j_lit(o, ",");
    *first = 0;
    j_str(o, k);
    j_lit(o, ":");
    do {
        *--p = (char)('0' + (uv % 10ULL));
        uv /= 10ULL;
    } while (uv != 0ULL);
    if (v < 0) *--p = '-';
    j_raw(o, p, (size_t)((buf + sizeof(buf)) - p));
}

static void j_obj_dbl(JsonOut *o, int *first, const char *k, double v)
{
    if (!*first) j_lit(o, ",");
    *first = 0;
    j_str(o, k);
    j_lit(o, ":");
    j_dbl(o, v);
}

static void j_obj_bool(JsonOut *o, int *first, const char *k, int v)
{
    if (!*first) j_lit(o, ",");
    *first = 0;
    j_str(o, k);
    j_lit(o, v ? ":true" : ":false");
}

int NitroOtel_WriteContextJson(NitroOtelWriteFn writeFn, void *ctx,
                               const NitroOtelContext *otelCtx)
{
    JsonOut o;
    int first = 1;

    o.fn = writeFn;
    o.ctx = ctx;
    o.err = 0;
    j_lit(&o, "{");
    if (otelCtx != NULL && (otelCtx->hasGame || otelCtx->hasRuntime)) {
        const NitroOtelGameContext *g = &otelCtx->game;
        const NitroOtelRuntimeContext *r = &otelCtx->runtime;
        if (otelCtx->hasGame) {
            j_obj_str(&o, &first, "game.scene", g->scene[0] ? g->scene : "boot");
            j_obj_bool(&o, &first, "game.in_game", g->inGame);
            if (g->inGame) {
                j_obj_int(&o, &first, "game.zone.id", (int64_t)g->zoneId);
                if (g->zoneAreaId != 0u) j_obj_int(&o, &first, "game.zone.area_id", (int64_t)g->zoneAreaId);
                if (g->zoneParentId != 0u) j_obj_int(&o, &first, "game.zone.parent_id", (int64_t)g->zoneParentId);
                if (g->zonePlaceNameId != 0u) j_obj_int(&o, &first, "game.zone.place_name_id", (int64_t)g->zonePlaceNameId);
                j_obj_int(&o, &first, "game.player.x", (int64_t)g->playerTileX);
                j_obj_int(&o, &first, "game.player.y", (int64_t)g->playerTileY);
                j_obj_int(&o, &first, "game.player.z", (int64_t)g->playerTileZ);
                if (g->playerPosX != 0 || g->playerPosY != 0 || g->playerPosZ != 0) {
                    j_obj_dbl(&o, &first, "game.player.world_x", (double)g->playerPosX / 4096.0);
                    j_obj_dbl(&o, &first, "game.player.world_y", (double)g->playerPosY / 4096.0);
                    j_obj_dbl(&o, &first, "game.player.world_z", (double)g->playerPosZ / 4096.0);
                }
                j_obj_str(&o, &first, "game.player.facing", NitroOtel_FacingName(g->facing));
                if (g->playerRotation != 0u) {
                    j_obj_int(&o, &first, "game.player.rotation", (int64_t)g->playerRotation);
                }
                j_obj_str(&o, &first, "game.player.move_mode", NitroOtel_MoveModeName(g->moveMode));
                if (g->playerOnRail) {
                    j_obj_bool(&o, &first, "game.player.on_rail", 1);
                    j_obj_int(&o, &first, "game.player.rail.component_id", (int64_t)g->railComponentId);
                    j_obj_int(&o, &first, "game.player.rail.front", (int64_t)g->railFront);
                    j_obj_int(&o, &first, "game.player.rail.side", (int64_t)g->railSide);
                }
                j_obj_int(&o, &first, "game.weather.id", (int64_t)g->weatherId);
                j_obj_str(&o, &first, "game.weather", NitroOtel_WeatherName(g->weatherId));
                j_obj_str(&o, &first, "game.season", NitroOtel_SeasonName(g->season));
                j_obj_str(&o, &first, "game.time_of_day", NitroOtel_DayPeriodName(g->timeOfDay));
                if (g->clockValid) {
                    char clockBuf[8];
                    OTEL_SNPRINTF(clockBuf, sizeof(clockBuf), "%02u:%02u",
                                  (unsigned)g->clockHour, (unsigned)g->clockMinute);
                    j_obj_str(&o, &first, "game.clock.time", clockBuf);
                    j_obj_int(&o, &first, "game.clock.hour", (int64_t)g->clockHour);
                }
                j_obj_str(&o, &first, "game.difficulty", NitroOtel_DifficultyName(g->difficulty));
                j_obj_int(&o, &first, "game.party.count", (int64_t)g->partyCount);
                if (g->bgmId != 0u) j_obj_int(&o, &first, "audio.bgm.id", (int64_t)g->bgmId);
                if (g->scriptId != 0u) j_obj_int(&o, &first, "game.script.id", (int64_t)g->scriptId);
                if (g->fieldActorTotal > 0u || g->fieldSprites[0] != '\0') {
                    j_obj_int(&o, &first, "field.actors.total", (int64_t)g->fieldActorTotal);
                    j_obj_int(&o, &first, "field.actors.visible", (int64_t)g->fieldActorVisible);
                    if (g->fieldSprites[0] != '\0') j_obj_str(&o, &first, "field.sprites", g->fieldSprites);
                    if (g->fieldFading) j_obj_bool(&o, &first, "field.fading", 1);
                    if (g->fieldEffectRunning) j_obj_bool(&o, &first, "field.effect_running", 1);
                    if (g->fieldCasteliaRush) j_obj_bool(&o, &first, "field.castelia_rush", 1);
                }
                j_obj_bool(&o, &first, "game.battle.active", g->battleActive);
                if (g->battleActive) {
                    j_obj_str(&o, &first, "game.battle.kind", NitroOtel_BattleKindName(g->battleKind));
                    j_obj_str(&o, &first, "game.battle.style", NitroOtel_BattleStyleName(g->battleStyle));
                    j_obj_int(&o, &first, "game.battle.opponent_count", (int64_t)g->battleOppCount);
                    j_obj_int(&o, &first, "game.battle.sprite_count", (int64_t)g->battleSpriteCount);
                    if (g->battleSprites[0] != '\0') j_obj_str(&o, &first, "game.battle.sprites", g->battleSprites);
                    j_obj_bool(&o, &first, "game.battle.move_active", g->battleMoveActive);
                    if (g->battleMoveActive && g->battleMoveId != 0u) {
                        j_obj_int(&o, &first, "game.battle.move_id", (int64_t)g->battleMoveId);
                        j_obj_int(&o, &first, "game.battle.move_attacker", (int64_t)g->battleMoveAttacker);
                        j_obj_int(&o, &first, "game.battle.move_target", (int64_t)g->battleMoveTarget);
                    }
                }
            }
            if (g->overlays[0] != '\0') j_obj_str(&o, &first, "game.overlays", g->overlays);
        }
        if (otelCtx->hasRuntime) {
            j_obj_bool(&o, &first, "speed.fast_forward", r->fastForward);
            j_obj_dbl(&o, &first, "speed.multiplier", r->speedMultiplier);
            j_obj_bool(&o, &first, "gfx.wide", r->wide);
            j_obj_bool(&o, &first, "gfx.wide_800px", r->wide800);
            j_obj_bool(&o, &first, "gfx.fps60", r->fps60);
            j_obj_bool(&o, &first, "gfx.smooth_3d", r->smooth3d);
            j_obj_str(&o, &first, "gfx.filter_2d", NitroOtel_Filter2dName(r->filter2d));
            j_obj_str(&o, &first, "gfx.filter_3d", NitroOtel_Filter3dName(r->filter3d));
            j_obj_bool(&o, &first, "gfx.stereo_active", r->stereoActive);
            j_obj_dbl(&o, &first, "gfx.stereo_slider", r->stereoSlider);
            j_obj_int(&o, &first, "gfx.oam.engine_a_sprites", (int64_t)r->oamEngineASprites);
            j_obj_int(&o, &first, "gfx.oam.engine_b_sprites", (int64_t)r->oamEngineBSprites);
            j_obj_int(&o, &first, "device.battery.level", (int64_t)r->batteryLevel);
            j_obj_bool(&o, &first, "device.battery.charging", r->batteryCharging);
            j_obj_int(&o, &first, "device.wifi.strength", (int64_t)r->wifiStrength);
            if (r->pakSource[0] != '\0') j_obj_str(&o, &first, "storage.pak.source", r->pakSource);
        }
    }
    j_lit(&o, "}");
    return o.err;
}

/* ------------------------------------------- OTLP/JSON ExportLogsService */

int NitroOtel_WriteLogsJson(NitroOtelWriteFn writeFn, void *ctx,
                            const NitroOtelResource *res,
                            const NitroOtelContext *otelCtx,
                            const NitroOtelLogRecord *records, size_t count)
{
    JsonOut o;
    size_t i;
    const char *sessId = (res && res->instanceId[0]) ? res->instanceId : "00000000";
    (void)otelCtx;

    o.fn = writeFn;
    o.ctx = ctx;
    o.err = 0;

    j_lit(&o, "{\"resourceLogs\":[{\"resource\":");
    j_resource(&o, res);
    j_lit(&o, ",\"schemaUrl\":\"" NITRO_OTEL_SCHEMA_URL "\",\"scopeLogs\":[{\"scope\":");
    j_scope(&o);
    j_lit(&o, ",\"schemaUrl\":\"" NITRO_OTEL_SCHEMA_URL "\",\"logRecords\":[");
    for (i = 0; i < count && o.err == 0; i++) {
        const NitroOtelLogRecord *r = &records[i];
        const char *evName = NitroOtel_InferEventName(r->subsystem, r->body);
        int firstAttr = 1;
        int hasTrace = is_nonzero_bytes(r->traceId, 16);
        if (i > 0) j_lit(&o, ",");
        j_lit(&o, "{\"timeUnixNano\":");
        j_u64_str(&o, r->timeUnixNano);
        j_lit(&o, ",\"observedTimeUnixNano\":");
        j_u64_str(&o, r->observedTimeUnixNano ? r->observedTimeUnixNano : r->timeUnixNano);
        j_lit(&o, ",\"severityNumber\":");
        j_u32(&o, r->severityNumber);
        j_lit(&o, ",\"severityText\":");
        j_str(&o, NitroOtel_SeverityText(r->severityNumber));
        j_lit(&o, ",\"eventName\":");
        j_str(&o, evName);
        j_lit(&o, ",\"body\":{\"stringValue\":");
        j_str(&o, r->body);
        j_lit(&o, "}");
        if (hasTrace) {
            j_lit(&o, ",\"flags\":1,\"traceId\":");
            j_hex_str(&o, r->traceId, 16);
        }
        if (is_nonzero_bytes(r->spanId, 8)) {
            j_lit(&o, ",\"spanId\":");
            j_hex_str(&o, r->spanId, 8);
        }
        j_lit(&o, ",\"attributes\":[");
        j_kv_str(&o, &firstAttr, "session.id", sessId);
        if (r->threadName[0] != '\0' && !attrs_has_key(r->attrs, r->attrCount, "thread.name")) {
            j_kv_str(&o, &firstAttr, "thread.name", r->threadName);
        }
        j_kv_int(&o, &firstAttr, "bw2.seq", (int64_t)r->seq);
        j_kv_int(&o, &firstAttr, "bw2.frame", (int64_t)r->frame);
        j_kv_int(&o, &firstAttr, "bw2.vblank", (int64_t)r->vblank);
        if (r->subsystem[0] != '\0') {
            j_kv_str(&o, &firstAttr, "bw2.subsystem", r->subsystem);
        }
        if (r->severityNumber >= NITRO_OTEL_SEV_ERROR &&
            !attrs_has_key(r->attrs, r->attrCount, "error.type")) {
            const char *errType = (r->severityNumber >= NITRO_OTEL_SEV_FATAL)
                                  ? "fatal"
                                  : (r->subsystem[0] != '\0' ? r->subsystem : "runtime_error");
            j_kv_str(&o, &firstAttr, "error.type", errType);
        }
        if (r->ctx.valid) {
            if (r->ctx.scene[0] != '\0' && !attrs_has_key(r->attrs, r->attrCount, "game.scene")) {
                j_kv_str(&o, &firstAttr, "game.scene", r->ctx.scene);
            }
            if (r->ctx.inGame) {
                if (!attrs_has_key(r->attrs, r->attrCount, "game.zone.id")) {
                    j_kv_int(&o, &firstAttr, "game.zone.id", (int64_t)r->ctx.zoneId);
                }
                if (r->ctx.zoneAreaId != 0u && !attrs_has_key(r->attrs, r->attrCount, "game.zone.area_id")) {
                    j_kv_int(&o, &firstAttr, "game.zone.area_id", (int64_t)r->ctx.zoneAreaId);
                }
                if (r->ctx.zoneParentId != 0u && !attrs_has_key(r->attrs, r->attrCount, "game.zone.parent_id")) {
                    j_kv_int(&o, &firstAttr, "game.zone.parent_id", (int64_t)r->ctx.zoneParentId);
                }
                if (!attrs_has_key(r->attrs, r->attrCount, "game.player.x")) {
                    j_kv_int(&o, &firstAttr, "game.player.x", (int64_t)r->ctx.tileX);
                }
                if (!attrs_has_key(r->attrs, r->attrCount, "game.player.y")) {
                    j_kv_int(&o, &firstAttr, "game.player.y", (int64_t)r->ctx.tileY);
                }
                if (!attrs_has_key(r->attrs, r->attrCount, "game.player.z")) {
                    j_kv_int(&o, &firstAttr, "game.player.z", (int64_t)r->ctx.tileZ);
                }
                if ((r->ctx.posX != 0 || r->ctx.posY != 0 || r->ctx.posZ != 0) &&
                    !attrs_has_key(r->attrs, r->attrCount, "game.player.world_x")) {
                    j_kv_dbl(&o, &firstAttr, "game.player.world_x", (double)r->ctx.posX / 4096.0);
                    j_kv_dbl(&o, &firstAttr, "game.player.world_y", (double)r->ctx.posY / 4096.0);
                    j_kv_dbl(&o, &firstAttr, "game.player.world_z", (double)r->ctx.posZ / 4096.0);
                }
                if (!attrs_has_key(r->attrs, r->attrCount, "game.player.facing")) {
                    j_kv_str(&o, &firstAttr, "game.player.facing", NitroOtel_FacingName(r->ctx.facing));
                }
                if (!attrs_has_key(r->attrs, r->attrCount, "game.player.move_mode")) {
                    j_kv_str(&o, &firstAttr, "game.player.move_mode", NitroOtel_MoveModeName(r->ctx.moveMode));
                }
                if (r->ctx.onRail && !attrs_has_key(r->attrs, r->attrCount, "game.player.on_rail")) {
                    j_kv_bool(&o, &firstAttr, "game.player.on_rail", 1);
                    j_kv_int(&o, &firstAttr, "game.player.rail.component_id", (int64_t)r->ctx.railComponentId);
                    j_kv_int(&o, &firstAttr, "game.player.rail.front", (int64_t)r->ctx.railFront);
                    j_kv_int(&o, &firstAttr, "game.player.rail.side", (int64_t)r->ctx.railSide);
                }
                if (!attrs_has_key(r->attrs, r->attrCount, "game.weather")) {
                    j_kv_str(&o, &firstAttr, "game.weather", NitroOtel_WeatherName(r->ctx.weatherId));
                }
                if (r->ctx.battleActive && !attrs_has_key(r->attrs, r->attrCount, "game.battle.active")) {
                    j_kv_bool(&o, &firstAttr, "game.battle.active", 1);
                }
                if (r->ctx.battleMoveActive && r->ctx.battleMoveId != 0u &&
                    !attrs_has_key(r->attrs, r->attrCount, "game.battle.move_id")) {
                    j_kv_int(&o, &firstAttr, "game.battle.move_id", (int64_t)r->ctx.battleMoveId);
                }
            }
            if (!attrs_has_key(r->attrs, r->attrCount, "speed.fast_forward")) {
                j_kv_bool(&o, &firstAttr, "speed.fast_forward", r->ctx.fastForward);
            }
        }
        j_attr_list(&o, &firstAttr, r->attrs, r->attrCount);
        j_lit(&o, "]}");
    }
    j_lit(&o, "]}]}]}");
    return o.err;
}

/* ------------------------------------------ OTLP/JSON ExportTraceService */

int NitroOtel_WriteSpansJson(NitroOtelWriteFn writeFn, void *ctx,
                             const NitroOtelResource *res,
                             const NitroOtelContext *otelCtx,
                             const NitroOtelSpanRecord *spans, size_t count)
{
    JsonOut o;
    size_t i;
    const char *sessId = (res && res->instanceId[0]) ? res->instanceId : "00000000";
    (void)otelCtx;

    o.fn = writeFn;
    o.ctx = ctx;
    o.err = 0;

    j_lit(&o, "{\"resourceSpans\":[{\"resource\":");
    j_resource(&o, res);
    j_lit(&o, ",\"schemaUrl\":\"" NITRO_OTEL_SCHEMA_URL "\",\"scopeSpans\":[{\"scope\":");
    j_scope(&o);
    j_lit(&o, ",\"schemaUrl\":\"" NITRO_OTEL_SCHEMA_URL "\",\"spans\":[");
    for (i = 0; i < count && o.err == 0; i++) {
        const NitroOtelSpanRecord *s = &spans[i];
        int firstAttr = 1;
        uint8_t ei;
        if (i > 0) j_lit(&o, ",");
        j_lit(&o, "{\"traceId\":");
        j_hex_str(&o, s->traceId, 16);
        j_lit(&o, ",\"spanId\":");
        j_hex_str(&o, s->spanId, 8);
        if (is_nonzero_bytes(s->parentSpanId, 8)) {
            j_lit(&o, ",\"parentSpanId\":");
            j_hex_str(&o, s->parentSpanId, 8);
        }
        j_lit(&o, ",\"flags\":1,\"name\":");
        j_str(&o, s->name);
        j_lit(&o, ",\"kind\":");
        j_u32(&o, s->kind ? s->kind : NITRO_OTEL_SPAN_INTERNAL);
        j_lit(&o, ",\"startTimeUnixNano\":");
        j_u64_str(&o, s->startTimeUnixNano);
        j_lit(&o, ",\"endTimeUnixNano\":");
        j_u64_str(&o, s->endTimeUnixNano >= s->startTimeUnixNano ? s->endTimeUnixNano : s->startTimeUnixNano);
        j_lit(&o, ",\"attributes\":[");
        j_kv_str(&o, &firstAttr, "session.id", sessId);
        if (s->threadName[0] != '\0' && !attrs_has_key(s->attrs, s->attrCount, "thread.name")) {
            j_kv_str(&o, &firstAttr, "thread.name", s->threadName);
        }
        if (s->statusCode == NITRO_OTEL_STATUS_ERROR &&
            !attrs_has_key(s->attrs, s->attrCount, "error.type")) {
            j_kv_str(&o, &firstAttr, "error.type", infer_span_error_type(s->name));
        }
        j_kv_int(&o, &firstAttr, "bw2.seq", (int64_t)s->seq);
        j_kv_int(&o, &firstAttr, "bw2.frame", (int64_t)s->frame);
        j_kv_int(&o, &firstAttr, "bw2.vblank", (int64_t)s->vblank);
        if (s->ctx.valid) {
            if (s->ctx.scene[0] != '\0' && !attrs_has_key(s->attrs, s->attrCount, "game.scene")) {
                j_kv_str(&o, &firstAttr, "game.scene", s->ctx.scene);
            }
            if (!attrs_has_key(s->attrs, s->attrCount, "game.in_game")) {
                j_kv_bool(&o, &firstAttr, "game.in_game", s->ctx.inGame);
            }
            if (s->ctx.inGame) {
                if (!attrs_has_key(s->attrs, s->attrCount, "game.zone.id")) {
                    j_kv_int(&o, &firstAttr, "game.zone.id", (int64_t)s->ctx.zoneId);
                }
                if (s->ctx.zoneAreaId != 0u && !attrs_has_key(s->attrs, s->attrCount, "game.zone.area_id")) {
                    j_kv_int(&o, &firstAttr, "game.zone.area_id", (int64_t)s->ctx.zoneAreaId);
                }
                if (s->ctx.zoneParentId != 0u && !attrs_has_key(s->attrs, s->attrCount, "game.zone.parent_id")) {
                    j_kv_int(&o, &firstAttr, "game.zone.parent_id", (int64_t)s->ctx.zoneParentId);
                }
                if (!attrs_has_key(s->attrs, s->attrCount, "game.player.x")) {
                    j_kv_int(&o, &firstAttr, "game.player.x", (int64_t)s->ctx.tileX);
                }
                if (!attrs_has_key(s->attrs, s->attrCount, "game.player.y")) {
                    j_kv_int(&o, &firstAttr, "game.player.y", (int64_t)s->ctx.tileY);
                }
                if (!attrs_has_key(s->attrs, s->attrCount, "game.player.z")) {
                    j_kv_int(&o, &firstAttr, "game.player.z", (int64_t)s->ctx.tileZ);
                }
                if ((s->ctx.posX != 0 || s->ctx.posY != 0 || s->ctx.posZ != 0) &&
                    !attrs_has_key(s->attrs, s->attrCount, "game.player.world_x")) {
                    j_kv_dbl(&o, &firstAttr, "game.player.world_x", (double)s->ctx.posX / 4096.0);
                    j_kv_dbl(&o, &firstAttr, "game.player.world_y", (double)s->ctx.posY / 4096.0);
                    j_kv_dbl(&o, &firstAttr, "game.player.world_z", (double)s->ctx.posZ / 4096.0);
                }
                if (!attrs_has_key(s->attrs, s->attrCount, "game.player.facing")) {
                    j_kv_str(&o, &firstAttr, "game.player.facing", NitroOtel_FacingName(s->ctx.facing));
                }
                if (!attrs_has_key(s->attrs, s->attrCount, "game.player.move_mode")) {
                    j_kv_str(&o, &firstAttr, "game.player.move_mode", NitroOtel_MoveModeName(s->ctx.moveMode));
                }
                if (s->ctx.onRail && !attrs_has_key(s->attrs, s->attrCount, "game.player.on_rail")) {
                    j_kv_bool(&o, &firstAttr, "game.player.on_rail", 1);
                    j_kv_int(&o, &firstAttr, "game.player.rail.component_id", (int64_t)s->ctx.railComponentId);
                    j_kv_int(&o, &firstAttr, "game.player.rail.front", (int64_t)s->ctx.railFront);
                    j_kv_int(&o, &firstAttr, "game.player.rail.side", (int64_t)s->ctx.railSide);
                }
                if (!attrs_has_key(s->attrs, s->attrCount, "game.weather")) {
                    j_kv_str(&o, &firstAttr, "game.weather", NitroOtel_WeatherName(s->ctx.weatherId));
                }
                if (!attrs_has_key(s->attrs, s->attrCount, "game.season")) {
                    j_kv_str(&o, &firstAttr, "game.season", NitroOtel_SeasonName(s->ctx.season));
                }
                if (!attrs_has_key(s->attrs, s->attrCount, "game.time_of_day")) {
                    j_kv_str(&o, &firstAttr, "game.time_of_day", NitroOtel_DayPeriodName(s->ctx.timeOfDay));
                }
                if (s->ctx.clockValid && !attrs_has_key(s->attrs, s->attrCount, "game.clock.time")) {
                    char clockBuf[8];
                    OTEL_SNPRINTF(clockBuf, sizeof(clockBuf), "%02u:%02u",
                                  (unsigned)s->ctx.clockHour, (unsigned)s->ctx.clockMinute);
                    j_kv_str(&o, &firstAttr, "game.clock.time", clockBuf);
                }
                if (s->ctx.bgmId != 0u && !attrs_has_key(s->attrs, s->attrCount, "audio.bgm.id")) {
                    j_kv_int(&o, &firstAttr, "audio.bgm.id", (int64_t)s->ctx.bgmId);
                }
                if (s->ctx.sprites[0] != '\0' && !attrs_has_key(s->attrs, s->attrCount, "game.sprites")) {
                    j_kv_str(&o, &firstAttr, "game.sprites", s->ctx.sprites);
                }
                if (s->ctx.fieldVisibleActors > 0u && !attrs_has_key(s->attrs, s->attrCount, "field.actors.visible")) {
                    j_kv_int(&o, &firstAttr, "field.actors.visible", (int64_t)s->ctx.fieldVisibleActors);
                }
                if (!attrs_has_key(s->attrs, s->attrCount, "game.battle.active")) {
                    j_kv_bool(&o, &firstAttr, "game.battle.active", s->ctx.battleActive);
                }
                if (s->ctx.battleActive) {
                    if (!attrs_has_key(s->attrs, s->attrCount, "game.battle.kind")) {
                        j_kv_str(&o, &firstAttr, "game.battle.kind", NitroOtel_BattleKindName(s->ctx.battleKind));
                    }
                    if (!attrs_has_key(s->attrs, s->attrCount, "game.battle.style")) {
                        j_kv_str(&o, &firstAttr, "game.battle.style", NitroOtel_BattleStyleName(s->ctx.battleStyle));
                    }
                    if (!attrs_has_key(s->attrs, s->attrCount, "game.battle.sprite_count")) {
                        j_kv_int(&o, &firstAttr, "game.battle.sprite_count", (int64_t)s->ctx.battleSpriteCount);
                    }
                    if (s->ctx.battleMoveActive && s->ctx.battleMoveId != 0u &&
                        !attrs_has_key(s->attrs, s->attrCount, "game.battle.move_id")) {
                        j_kv_int(&o, &firstAttr, "game.battle.move_id", (int64_t)s->ctx.battleMoveId);
                    }
                }
            }
            if (!attrs_has_key(s->attrs, s->attrCount, "speed.fast_forward")) {
                j_kv_bool(&o, &firstAttr, "speed.fast_forward", s->ctx.fastForward);
            }
            if (!attrs_has_key(s->attrs, s->attrCount, "speed.multiplier")) {
                j_kv_dbl(&o, &firstAttr, "speed.multiplier", (double)s->ctx.speedTenths / 10.0);
            }
            if (!attrs_has_key(s->attrs, s->attrCount, "gfx.stereo_active")) {
                j_kv_bool(&o, &firstAttr, "gfx.stereo_active", s->ctx.stereoActive);
            }
            if (!attrs_has_key(s->attrs, s->attrCount, "gfx.smooth_3d")) {
                j_kv_bool(&o, &firstAttr, "gfx.smooth_3d", s->ctx.smooth3d);
            }
            if (!attrs_has_key(s->attrs, s->attrCount, "gfx.wide")) {
                j_kv_bool(&o, &firstAttr, "gfx.wide", s->ctx.wide);
            }
            if (!attrs_has_key(s->attrs, s->attrCount, "gfx.fps60")) {
                j_kv_bool(&o, &firstAttr, "gfx.fps60", s->ctx.fps60);
            }
            if (!attrs_has_key(s->attrs, s->attrCount, "gfx.field_effect")) {
                j_kv_bool(&o, &firstAttr, "gfx.field_effect", s->ctx.fieldEffect);
            }
            if (!attrs_has_key(s->attrs, s->attrCount, "gfx.lower_menu")) {
                j_kv_bool(&o, &firstAttr, "gfx.lower_menu", s->ctx.lowerMenuOpen);
            }
            if (!attrs_has_key(s->attrs, s->attrCount, "gfx.oam.engine_a_sprites")) {
                j_kv_int(&o, &firstAttr, "gfx.oam.engine_a_sprites", (int64_t)s->ctx.oamEngineA);
            }
            if (!attrs_has_key(s->attrs, s->attrCount, "gfx.oam.engine_b_sprites")) {
                j_kv_int(&o, &firstAttr, "gfx.oam.engine_b_sprites", (int64_t)s->ctx.oamEngineB);
            }
            if (!attrs_has_key(s->attrs, s->attrCount, "device.battery.level")) {
                j_kv_int(&o, &firstAttr, "device.battery.level", (int64_t)s->ctx.batteryLevel);
            }
            if (s->ctx.overlays[0] != '\0' && !attrs_has_key(s->attrs, s->attrCount, "game.overlays")) {
                j_kv_str(&o, &firstAttr, "game.overlays", s->ctx.overlays);
            }
        }
        j_attr_list(&o, &firstAttr, s->attrs, s->attrCount);
        j_lit(&o, "]");
        if (s->eventCount > 0) {
            j_lit(&o, ",\"events\":[");
            for (ei = 0; ei < s->eventCount; ei++) {
                const NitroOtelSpanEvent *ev = &s->events[ei];
                int evFirst = 1;
                if (ei > 0) j_lit(&o, ",");
                j_lit(&o, "{\"timeUnixNano\":");
                j_u64_str(&o, ev->timeUnixNano);
                j_lit(&o, ",\"name\":");
                j_str(&o, ev->name);
                if (ev->attrCount > 0) {
                    j_lit(&o, ",\"attributes\":[");
                    j_attr_list(&o, &evFirst, ev->attrs, ev->attrCount);
                    j_lit(&o, "]");
                }
                j_lit(&o, "}");
            }
            j_lit(&o, "]");
        }
        j_lit(&o, ",\"status\":{\"code\":");
        j_u32(&o, s->statusCode);
        /* Per OTel Trace spec, status.message is only meaningful for ERROR status. */
        if (s->statusCode == NITRO_OTEL_STATUS_ERROR && s->statusMessage[0] != '\0') {
            j_lit(&o, ",\"message\":");
            j_str(&o, s->statusMessage);
        }
        j_lit(&o, "}}");
    }
    j_lit(&o, "]}]}]}");
    return o.err;
}

/* ---------------------------------------- OTLP/JSON ExportMetricsService */

static void m_begin(JsonOut *o, int *firstMetric, const char *name, const char *unit)
{
    if (!*firstMetric) j_lit(o, ",");
    *firstMetric = 0;
    j_lit(o, "{\"name\":");
    j_str(o, name);
    j_lit(o, ",\"unit\":");
    j_str(o, unit);
}

static void j_exemplars(JsonOut *o, const NitroOtelExemplar *ex)
{
    if (ex == NULL || !ex->valid || !is_nonzero_bytes(ex->traceId, 16) || !is_nonzero_bytes(ex->spanId, 8)) {
        return;
    }
    j_lit(o, ",\"exemplars\":[{\"timeUnixNano\":");
    j_u64_str(o, ex->timeUnixNano);
    if (ex->isInt) {
        j_lit(o, ",\"asInt\":");
        j_i64_str(o, ex->intVal);
    } else {
        j_lit(o, ",\"asDouble\":");
        j_dbl(o, ex->dblVal);
    }
    j_lit(o, ",\"traceId\":");
    j_hex_str(o, ex->traceId, 16);
    j_lit(o, ",\"spanId\":");
    j_hex_str(o, ex->spanId, 8);
    j_lit(o, "}]");
}

static void m_gauge_dbl_ex(JsonOut *o, int *firstMetric, const char *name, const char *unit,
                           uint64_t tStart, uint64_t tNow, double val,
                           const NitroOtelAttr *attrs, uint8_t attrCount,
                           const NitroOtelExemplar *ex)
{
    int firstA = 1;
    m_begin(o, firstMetric, name, unit);
    j_lit(o, ",\"gauge\":{\"dataPoints\":[{\"startTimeUnixNano\":");
    j_u64_str(o, tStart);
    j_lit(o, ",\"timeUnixNano\":");
    j_u64_str(o, tNow);
    j_lit(o, ",\"asDouble\":");
    j_dbl(o, val);
    if (attrCount > 0) {
        j_lit(o, ",\"attributes\":[");
        j_attr_list(o, &firstA, attrs, attrCount);
        j_lit(o, "]");
    }
    j_exemplars(o, ex);
    j_lit(o, "}]}}");
}

static void m_gauge_dbl(JsonOut *o, int *firstMetric, const char *name, const char *unit,
                        uint64_t tStart, uint64_t tNow, double val,
                        const NitroOtelAttr *attrs, uint8_t attrCount)
{
    m_gauge_dbl_ex(o, firstMetric, name, unit, tStart, tNow, val, attrs, attrCount, NULL);
}

static void m_gauge_int(JsonOut *o, int *firstMetric, const char *name, const char *unit,
                        uint64_t tStart, uint64_t tNow, int64_t val,
                        const NitroOtelAttr *attrs, uint8_t attrCount)
{
    int firstA = 1;
    m_begin(o, firstMetric, name, unit);
    j_lit(o, ",\"gauge\":{\"dataPoints\":[{\"startTimeUnixNano\":");
    j_u64_str(o, tStart);
    j_lit(o, ",\"timeUnixNano\":");
    j_u64_str(o, tNow);
    j_lit(o, ",\"asInt\":");
    j_i64_str(o, val);
    if (attrCount > 0) {
        j_lit(o, ",\"attributes\":[");
        j_attr_list(o, &firstA, attrs, attrCount);
        j_lit(o, "]");
    }
    j_lit(o, "}]}}");
}

static void m_sum_u64_ex(JsonOut *o, int *firstMetric, const char *name, const char *unit,
                         uint64_t tStart, uint64_t tNow, uint64_t val,
                         const NitroOtelExemplar *ex)
{
    m_begin(o, firstMetric, name, unit);
    j_lit(o, ",\"sum\":{\"aggregationTemporality\":2,\"isMonotonic\":true,\"dataPoints\":[{\"startTimeUnixNano\":");
    j_u64_str(o, tStart);
    j_lit(o, ",\"timeUnixNano\":");
    j_u64_str(o, tNow);
    j_lit(o, ",\"asInt\":");
    j_u64_str(o, val);
    j_exemplars(o, ex);
    j_lit(o, "}]}}");
}

static void m_sum_u64(JsonOut *o, int *firstMetric, const char *name, const char *unit,
                      uint64_t tStart, uint64_t tNow, uint64_t val)
{
    m_sum_u64_ex(o, firstMetric, name, unit, tStart, tNow, val, NULL);
}

static void m_sum_dbl(JsonOut *o, int *firstMetric, const char *name, const char *unit,
                      uint64_t tStart, uint64_t tNow, double val)
{
    m_begin(o, firstMetric, name, unit);
    j_lit(o, ",\"sum\":{\"aggregationTemporality\":2,\"isMonotonic\":true,\"dataPoints\":[{\"startTimeUnixNano\":");
    j_u64_str(o, tStart);
    j_lit(o, ",\"timeUnixNano\":");
    j_u64_str(o, tNow);
    j_lit(o, ",\"asDouble\":");
    j_dbl(o, val);
    j_lit(o, "}]}}");
}

static void m_sum_delta_u64(JsonOut *o, int *firstMetric, const char *name, const char *unit,
                            uint64_t tStart, uint64_t tNow, uint64_t val)
{
    m_begin(o, firstMetric, name, unit);
    j_lit(o, ",\"sum\":{\"aggregationTemporality\":1,\"isMonotonic\":true,\"dataPoints\":[{\"startTimeUnixNano\":");
    j_u64_str(o, tStart);
    j_lit(o, ",\"timeUnixNano\":");
    j_u64_str(o, tNow);
    j_lit(o, ",\"asInt\":");
    j_u64_str(o, val);
    j_lit(o, "}]}}");
}

static void m_hist(JsonOut *o, int *firstMetric, const char *name, const char *unit,
                   uint64_t tStart, uint64_t tNow, const NitroOtelHistogram *h,
                   const NitroOtelAttr *attrs, uint8_t attrCount,
                   const NitroOtelExemplar *ex)
{
    int i, firstA = 1;
    m_begin(o, firstMetric, name, unit);
    j_lit(o, ",\"histogram\":{\"aggregationTemporality\":1,\"dataPoints\":[{\"startTimeUnixNano\":");
    j_u64_str(o, tStart);
    j_lit(o, ",\"timeUnixNano\":");
    j_u64_str(o, tNow);
    j_lit(o, ",\"count\":");
    j_u64_str(o, h->count);
    j_lit(o, ",\"sum\":");
    j_dbl(o, h->sum);
    /* Per OTLP HistogramDataPoint spec, min and max MUST NOT be set when count is 0. */
    if (h->count > 0) {
        j_lit(o, ",\"min\":");
        j_dbl(o, h->minVal);
        j_lit(o, ",\"max\":");
        j_dbl(o, h->maxVal);
    }
    j_lit(o, ",\"bucketCounts\":[");
    for (i = 0; i < NITRO_OTEL_HIST_BUCKETS; i++) {
        if (i > 0) j_lit(o, ",");
        j_u64_str(o, h->bucketCounts[i]);
    }
    j_lit(o, "],\"explicitBounds\":[");
    for (i = 0; i < NITRO_OTEL_HIST_BOUNDS; i++) {
        if (i > 0) j_lit(o, ",");
        j_dbl(o, NITRO_OTEL_FRAME_BOUNDS[i]);
    }
    j_lit(o, "]");
    if (attrCount > 0) {
        j_lit(o, ",\"attributes\":[");
        j_attr_list(o, &firstA, attrs, attrCount);
        j_lit(o, "]");
    }
    j_exemplars(o, ex);
    j_lit(o, "}]}}");
}

/* Bounded low-cardinality dimensions for Metric DataPoints (never monotonic/continuous values). */
static uint8_t build_metric_dim_attrs(NitroOtelAttr *out, uint8_t maxOut,
                                      const NitroOtelContext *c,
                                      const char *screenName)
{
    uint8_t n = 0;
    if (screenName != NULL && n < maxOut) {
        NitroOtel_AttrStr(&out[n++], "display.screen", screenName);
    }
    if (c != NULL && c->hasGame) {
        if (n < maxOut) {
            NitroOtel_AttrStr(&out[n++], "game.scene", c->game.scene[0] ? c->game.scene : "boot");
        }
        if (c->game.inGame) {
            if (n < maxOut) NitroOtel_AttrInt(&out[n++], "game.zone.id", (int64_t)c->game.zoneId);
            if (n < maxOut) NitroOtel_AttrStr(&out[n++], "game.weather", NitroOtel_WeatherName(c->game.weatherId));
            if (n < maxOut) NitroOtel_AttrStr(&out[n++], "game.season", NitroOtel_SeasonName(c->game.season));
            if (n < maxOut) NitroOtel_AttrStr(&out[n++], "game.time_of_day", NitroOtel_DayPeriodName(c->game.timeOfDay));
            if (n < maxOut) NitroOtel_AttrBool(&out[n++], "game.battle.active", c->game.battleActive);
            if (c->game.battleMoveActive && c->game.battleMoveId != 0u && n < maxOut) {
                NitroOtel_AttrInt(&out[n++], "game.battle.move_id", (int64_t)c->game.battleMoveId);
            }
        }
    }
    if (c != NULL && c->hasRuntime) {
        if (n < maxOut) NitroOtel_AttrBool(&out[n++], "speed.fast_forward", c->runtime.fastForward);
        if (n < maxOut) NitroOtel_AttrBool(&out[n++], "gfx.stereo_active", c->runtime.stereoActive);
        if (n < maxOut) NitroOtel_AttrBool(&out[n++], "gfx.smooth_3d", c->runtime.smooth3d);
        if (n < maxOut) NitroOtel_AttrBool(&out[n++], "gfx.wide", c->runtime.wide);
    }
    return n;
}

int NitroOtel_WriteMetricsJson(NitroOtelWriteFn writeFn, void *ctx,
                               const NitroOtelResource *res,
                               const NitroOtelMetricsSnapshot *snap)
{
    JsonOut o;
    const NitroOtelPerfWindow *p;
    const NitroOtelContext *oc;
    uint64_t tS, tW, tN;
    int first = 1;
    NitroOtelAttr dimAttr[13];
    NitroOtelAttr upperAttr[14];
    NitroOtelAttr lowerAttr[1];
    uint8_t dimN, upperN;
    uint8_t di;

    o.fn = writeFn;
    o.ctx = ctx;
    o.err = 0;
    p = &snap->perf;
    oc = &snap->context;
    tS = snap->startTimeUnixNano;
    tW = snap->windowStartTimeUnixNano ? snap->windowStartTimeUnixNano : tS;
    tN = snap->timeUnixNano;

    dimN = build_metric_dim_attrs(dimAttr, 12u, oc, NULL);
    NitroOtel_AttrBool(&dimAttr[dimN++], "speed.mixed_window", p->mixedSpeed);
    upperN = build_metric_dim_attrs(upperAttr, 13u, oc, "upper");
    NitroOtel_AttrStr(&lowerAttr[0], "display.screen", "lower");

    j_lit(&o, "{\"resourceMetrics\":[{\"resource\":");
    j_resource(&o, res);
    j_lit(&o, ",\"schemaUrl\":\"" NITRO_OTEL_SCHEMA_URL "\",\"scopeMetrics\":[{\"scope\":");
    j_scope(&o);
    j_lit(&o, ",\"schemaUrl\":\"" NITRO_OTEL_SCHEMA_URL "\",\"metrics\":[");

    /* ---- Game loop & pacing ---- */
    {
        const NitroOtelExemplar *gEx = snap->gameEx.valid ? &snap->gameEx
                                     : (snap->sessionEx.valid ? &snap->sessionEx : NULL);
        const NitroOtelExemplar *dEx = snap->displayEx.valid ? &snap->displayEx
                                     : (snap->sessionEx.valid ? &snap->sessionEx : NULL);
        const NitroOtelExemplar *aEx = snap->audioEx.valid ? &snap->audioEx : NULL;
        m_sum_u64_ex(&o, &first, "bw2.game.frame", "1", tS, tN, (uint64_t)p->frame, gEx);
        m_sum_u64(&o, &first, "bw2.display.vblank", "1", tS, tN, (uint64_t)p->vblank);
        m_gauge_dbl_ex(&o, &first, "bw2.game.fps", "1/s", tW, tN, p->gameFps, dimAttr, dimN, gEx);
        m_gauge_dbl(&o, &first, "bw2.game.frame_ms", "ms", tW, tN, p->gameFrameMs, NULL, 0);
        m_gauge_dbl(&o, &first, "bw2.game.read_wait_ms", "ms", tW, tN, p->gameReadWaitMs, NULL, 0);
        m_gauge_dbl(&o, &first, "bw2.speed.multiplier", "1", tW, tN, p->speedMultiplier, NULL, 0);
        m_gauge_int(&o, &first, "bw2.speed.compose_every_vblanks", "1", tW, tN, p->speedComposeEvery, NULL, 0);
        if (p->gameFrameIntervals.count > 0) {
            m_hist(&o, &first, "bw2.game.frame_interval_ms", "ms", tW, tN, &p->gameFrameIntervals, dimAttr, dimN, gEx);
            m_gauge_dbl(&o, &first, "bw2.game.frame_interval_p95_ms", "ms", tW, tN, p->gameFrameIntervals.p95, dimAttr, dimN);
            m_gauge_dbl(&o, &first, "bw2.game.frame_interval_max_ms", "ms", tW, tN, p->gameFrameIntervals.maxVal, NULL, 0);
        }

        /* ---- Display & compositor ---- */
        if (p->remaster) {
            m_gauge_dbl_ex(&o, &first, "bw2.display.fps", "1/s", tW, tN, p->displayFps, dimAttr, dimN, dEx);
            m_gauge_dbl(&o, &first, "bw2.display.new_3d_fps", "1/s", tW, tN, p->displayNew3dFps, NULL, 0);
            m_gauge_dbl(&o, &first, "bw2.display.mid_fps", "1/s", tW, tN, p->displayMidFps, NULL, 0);
            m_gauge_dbl(&o, &first, "bw2.display.made_scenes_fps", "1/s", tW, tN, p->displayMadeScenesPerSec, NULL, 0);
            m_gauge_dbl(&o, &first, "bw2.display.build_ms", "ms", tW, tN, p->displayBuildMs, dimAttr, dimN);
            m_gauge_dbl(&o, &first, "bw2.display.gpu_ms", "ms", tW, tN, p->displayGpuMs, dimAttr, dimN);
            m_gauge_dbl(&o, &first, "bw2.display.wait_ms", "ms", tW, tN, p->displayWaitMs, NULL, 0);
            m_gauge_dbl(&o, &first, "bw2.display.publish_2d_fps", "1/s", tW, tN, p->displayPublish2dFps, NULL, 0);
            m_gauge_dbl(&o, &first, "bw2.display.publish_2d_ms", "ms", tW, tN, p->displayPublish2dMs, NULL, 0);
            m_gauge_int(&o, &first, "bw2.display.lag_vblanks", "1", tW, tN, p->displayLagVblanks, NULL, 0);
            m_sum_delta_u64(&o, &first, "bw2.display.late_frames", "1", tW, tN, (uint64_t)p->displayLateDelta);
            m_sum_delta_u64(&o, &first, "bw2.display.mid_late_frames", "1", tW, tN, (uint64_t)p->displayMidLateDelta);
            m_sum_delta_u64(&o, &first, "bw2.display.upper_present_dropped_window", "1", tW, tN, (uint64_t)p->displayUpperPresentDroppedDelta);
            m_gauge_dbl(&o, &first, "bw2.display.stereo_ratio", "1", tW, tN, p->displayStereoRatio, NULL, 0);
            m_gauge_dbl(&o, &first, "bw2.display.stereo_edges_ratio", "1", tW, tN, p->displayStereoEdgesRatio, NULL, 0);
            m_gauge_dbl(&o, &first, "bw2.display.smooth_2x2_ratio", "1", tW, tN, p->displaySmooth2x2Ratio, NULL, 0);
            m_gauge_dbl(&o, &first, "bw2.display.smooth_2x1_ratio", "1", tW, tN, p->displaySmooth2x1Ratio, NULL, 0);
            m_gauge_dbl(&o, &first, "bw2.display.cmd_list_peak_ratio", "1", tW, tN, p->displayCmdListPeakRatio, NULL, 0);
            m_gauge_dbl(&o, &first, "bw2.display.under_fills_per_frame", "1", tW, tN, p->displayUnderFillsPerFrame, NULL, 0);

            /* An unchanged top screen can go a second between presents while
             * the lower menu animates. Preserve raw intervals and real stalls. */
            int idle = 0;
            if (!p->mixedSpeed && p->speedMultiplier == 1.0 && p->gameFps >= 55.0 &&
                p->gameFrameIntervals.count && p->gameFrameIntervals.maxVal < 34.0 &&
                !p->displayUpperPresentDroppedDelta && p->displayNew3dFps == 0.0) {
                for (di = 0; di < p->drawerCount && di < NITRO_OTEL_MAX_DRAWERS; ++di) {
                    const NitroOtelDrawerMetrics *d = &p->drawers[di];
                    if (d->active && !strcmp(d->screen, "upper") && d->fps >= 50.0 && d->newFps <= 1.0)
                        idle = 1;
                }
            }
            NitroOtel_AttrBool(&upperAttr[upperN++], "display.upper_idle", idle);
            m_gauge_dbl(&o, &first, "bw2.display.upper_idle", "1", tW, tN, idle, dimAttr, dimN);
            m_hist(&o, &first, "bw2.display.lcd_upper_interval_ms", "ms", tW, tN, &p->lcdUpperIntervals, upperAttr, upperN, dEx);
            if (p->lcdUpperIntervals.count > 0) {
                m_gauge_dbl(&o, &first, "bw2.display.lcd_upper_p50_ms", "ms", tW, tN, p->lcdUpperIntervals.p50, NULL, 0);
                m_gauge_dbl(&o, &first, "bw2.display.lcd_upper_p95_ms", "ms", tW, tN, p->lcdUpperIntervals.p95, upperAttr, upperN);
                m_gauge_dbl(&o, &first, "bw2.display.lcd_upper_p99_ms", "ms", tW, tN, p->lcdUpperIntervals.p99, NULL, 0);
                m_gauge_dbl(&o, &first, "bw2.display.lcd_upper_max_ms", "ms", tW, tN, p->lcdUpperIntervals.maxVal, upperAttr, upperN);
            }
            m_hist(&o, &first, "bw2.display.lcd_lower_interval_ms", "ms", tW, tN, &p->lcdLowerIntervals, lowerAttr, 1, NULL);

            if (p->hasOutlines) {
                m_gauge_dbl(&o, &first, "bw2.display.outlines_moved_ratio", "1", tW, tN, p->outlinesMovedRatio, NULL, 0);
                m_gauge_dbl(&o, &first, "bw2.display.outlines_drawn_ratio", "1", tW, tN, p->outlinesDrawnRatio, NULL, 0);
                m_gauge_dbl(&o, &first, "bw2.display.outlines_prune_ms", "ms", tW, tN, p->outlinesPruneMs, NULL, 0);
            }
        }
        (void)aEx;
    }

    /* ---- Geometry engine ---- */
    if (p->hasGeo) {
        NitroOtelAttr geoAttr[1];
        NitroOtel_AttrInt(&geoAttr[0], "cpu.core", p->geoCore);
        m_gauge_dbl(&o, &first, "bw2.geo.scenes_per_sec", "1/s", tW, tN, p->geoScenesPerSec, geoAttr, 1);
        m_gauge_dbl(&o, &first, "bw2.geo.skipped_per_sec", "1/s", tW, tN, p->geoSkippedPerSec, NULL, 0);
        m_gauge_dbl(&o, &first, "bw2.geo.same_skipped_per_sec", "1/s", tW, tN, p->geoSameSkippedPerSec, NULL, 0);
        m_gauge_dbl(&o, &first, "bw2.geo.ms_per_scene", "ms", tW, tN, p->geoMsPerScene, NULL, 0);
        m_gauge_dbl(&o, &first, "bw2.geo.busy_ratio", "1", tW, tN, p->geoBusyRatio, NULL, 0);
        m_gauge_dbl(&o, &first, "bw2.geo.wakeups_per_scene", "1", tW, tN, p->geoWakeupsPerScene, NULL, 0);
        m_gauge_dbl(&o, &first, "bw2.geo.longest_stretch_ms", "ms", tW, tN, p->geoLongestStretchMs, NULL, 0);
        m_gauge_dbl(&o, &first, "bw2.geo.swap_ms", "ms", tW, tN, p->geoSwapMs, NULL, 0);
        m_gauge_dbl(&o, &first, "bw2.geo.mid_ms", "ms", tW, tN, p->geoMidMs, NULL, 0);
        m_gauge_dbl(&o, &first, "bw2.geo.match_ms", "ms", tW, tN, p->geoMatchMs, NULL, 0);
        m_gauge_dbl(&o, &first, "bw2.geo.mid_dropped_per_sec", "1/s", tW, tN, p->geoMidDroppedPerSec, NULL, 0);
        m_gauge_int(&o, &first, "bw2.geo.vertices_per_scene", "1", tW, tN, p->geoVerticesPerScene, NULL, 0);
        m_gauge_int(&o, &first, "bw2.geo.culled_vertices_per_scene", "1", tW, tN, p->geoCulledVerticesPerScene, NULL, 0);
        m_gauge_int(&o, &first, "bw2.geo.polygons_per_scene", "1", tW, tN, p->geoPolygonsPerScene, NULL, 0);
    }

    /* ---- GPU triangles & textures ---- */
    m_gauge_dbl(&o, &first, "bw2.gpu.ms_per_scene", "ms", tW, tN, p->gpuMsPerScene, NULL, 0);
    m_gauge_int(&o, &first, "bw2.gpu.triangles_per_scene", "1", tW, tN, p->gpuTrianglesPerScene, NULL, 0);
    m_gauge_int(&o, &first, "bw2.gpu.dropped_triangles_per_scene", "1", tW, tN, p->gpuDroppedTrianglesPerScene, NULL, 0);
    m_sum_delta_u64(&o, &first, "bw2.texture.conversions_window", "1", tW, tN, (uint64_t)p->texConvertedDelta);
    m_gauge_dbl(&o, &first, "bw2.texture.conversion_avg_ms", "ms", tW, tN, p->texAvgMs, NULL, 0);

    /* ---- 2D Drawers ---- */
    for (di = 0; di < p->drawerCount && di < NITRO_OTEL_MAX_DRAWERS; di++) {
        const NitroOtelDrawerMetrics *dm = &p->drawers[di];
        NitroOtelAttr da[2];
        if (!dm->active) continue;
        NitroOtel_AttrStr(&da[0], "display.screen", dm->screen);
        NitroOtel_AttrInt(&da[1], "cpu.core", dm->core);
        m_gauge_dbl(&o, &first, "bw2.drawer.fps", "1/s", tW, tN, dm->fps, da, 2);
        m_gauge_dbl(&o, &first, "bw2.drawer.new_fps", "1/s", tW, tN, dm->newFps, da, 2);
        m_gauge_dbl(&o, &first, "bw2.drawer.frame_ms", "ms", tW, tN, dm->frameMs, da, 2);
        m_gauge_dbl(&o, &first, "bw2.drawer.show_ms", "ms", tW, tN, dm->showMs, da, 2);
        if (dm->checkMs > 0.0 || dm->drawMs > 0.0) {
            m_gauge_dbl(&o, &first, "bw2.drawer.check_ms", "ms", tW, tN, dm->checkMs, da, 2);
            m_gauge_dbl(&o, &first, "bw2.drawer.draw_ms", "ms", tW, tN, dm->drawMs, da, 2);
            if (dm->spritesMs > 0.0) {
                m_gauge_dbl(&o, &first, "bw2.drawer.sprites_ms", "ms", tW, tN, dm->spritesMs, da, 2);
            }
        }
    }

    /* ---- Audio ---- */
    m_gauge_dbl(&o, &first, "bw2.audio.cpu_ratio", "1", tW, tN, p->audioCpuRatio, NULL, 0);
    m_sum_u64(&o, &first, "bw2.audio.underruns", "1", tS, tN, p->audioUnderrunsTotal);
    m_sum_u64_ex(&o, &first, "bw2.audio.stream_refills", "1", tS, tN, snap->totalStreamRefills,
                 snap->audioEx.valid ? &snap->audioEx : NULL);
    m_sum_u64_ex(&o, &first, "bw2.audio.stream_drops", "1", tS, tN, snap->totalStreamDrops,
                 snap->audioEx.valid ? &snap->audioEx : NULL);
    m_gauge_int(&o, &first, "bw2.audio.stream_max_gap_ms", "ms", tW, tN, snap->streamMaxGapMs, NULL, 0);
    m_gauge_int(&o, &first, "bw2.audio.stream_max_fill_ms", "ms", tW, tN, snap->streamMaxFillMs, NULL, 0);

    /* ---- Memory & hardware conditions ---- */
    if (p->hasMemory) {
        m_gauge_int(&o, &first, "bw2.memory.linear_free_bytes", "By", tW, tN, (int64_t)p->linearFreeBytes, dimAttr, dimN);
        m_gauge_int(&o, &first, "bw2.memory.linear_total_bytes", "By", tW, tN, (int64_t)p->linearTotalBytes, NULL, 0);
        m_gauge_int(&o, &first, "bw2.memory.heap_used_bytes", "By", tW, tN, (int64_t)p->heapUsedBytes, dimAttr, dimN);
        m_gauge_int(&o, &first, "bw2.memory.heap_total_bytes", "By", tW, tN, (int64_t)p->heapTotalBytes, NULL, 0);
        m_gauge_int(&o, &first, "bw2.memory.heap_arena_bytes", "By", tW, tN, (int64_t)p->heapArenaBytes, NULL, 0);
        m_gauge_int(&o, &first, "bw2.memory.heap_free_in_arena_bytes", "By", tW, tN, (int64_t)p->heapFreeInArenaBytes, NULL, 0);
    }
    if (oc->hasRuntime) {
        m_gauge_int(&o, &first, "bw2.device.battery_level", "1", tW, tN, (int64_t)oc->runtime.batteryLevel, NULL, 0);
        m_gauge_dbl(&o, &first, "bw2.gfx.stereo_slider", "1", tW, tN, oc->runtime.stereoSlider, NULL, 0);
        m_gauge_int(&o, &first, "bw2.gfx.oam_engine_a_sprites", "1", tW, tN, (int64_t)oc->runtime.oamEngineASprites, NULL, 0);
        m_gauge_int(&o, &first, "bw2.gfx.oam_engine_b_sprites", "1", tW, tN, (int64_t)oc->runtime.oamEngineBSprites, NULL, 0);
    }

    /* ---- Storage, Pak, Captures, and Cumulative Anomaly Counters ---- */
    m_sum_u64(&o, &first, "bw2.fs.reads", "1", tS, tN, p->fsReadsTotal);
    m_sum_u64(&o, &first, "bw2.fs.read_bytes", "By", tS, tN, p->fsReadBytesTotal);
    m_sum_u64(&o, &first, "bw2.pak.disk_reads", "1", tS, tN, p->pakDiskReadsTotal);
    m_sum_u64(&o, &first, "bw2.pak.disk_bytes", "By", tS, tN, p->pakDiskBytesTotal);
    m_sum_u64(&o, &first, "bw2.pak.prefetch_blocks", "1", tS, tN, p->pakPrefetched);
    m_sum_u64(&o, &first, "bw2.pak.prefetch_blocks_used", "1", tS, tN, p->pakPrefetchUsed);
    m_sum_u64(&o, &first, "bw2.pak.demand_misses", "1", tS, tN, p->pakDemandMisses);
    m_sum_u64(&o, &first, "bw2.pak.warm_reads", "1", tS, tN, p->pakWarmReads);
    m_sum_u64(&o, &first, "bw2.pak.cache_misses", "1", tS, tN, p->pakCacheMissesTotal);
    m_sum_u64(&o, &first, "bw2.capture.completed", "1", tS, tN, p->capturesCompletedTotal);
    m_sum_u64(&o, &first, "bw2.capture.2d_only", "1", tS, tN, p->captures2dOnlyTotal);
    m_sum_u64(&o, &first, "bw2.capture.lost", "1", tS, tN, p->capturesLostTotal);

    m_sum_u64_ex(&o, &first, "bw2.stall.game_count", "1", tS, tN, snap->totalGameStalls,
                 snap->gameEx.valid ? &snap->gameEx : NULL);
    m_sum_u64(&o, &first, "bw2.stall.port_count", "1", tS, tN, snap->totalPortStalls);
    m_sum_u64_ex(&o, &first, "bw2.hitch.display_count", "1", tS, tN, snap->totalDisplayHitches,
                 snap->displayEx.valid ? &snap->displayEx : NULL);
    m_sum_u64(&o, &first, "bw2.hitch.late_3d_count", "1", tS, tN, snap->totalLate3dHitches);
    m_sum_u64(&o, &first, "bw2.speed.transitions", "1", tS, tN, snap->totalSpeedTransitions);
    m_sum_u64(&o, &first, "bw2.texture.stale_count", "1", tS, tN, snap->totalTexStale);
    m_sum_u64(&o, &first, "bw2.texture.conversions_total", "1", tS, tN, snap->totalTexConverted);
    m_sum_u64(&o, &first, "bw2.display.upper_present_dropped_total", "1", tS, tN, snap->totalUpperPresentDropped);
    m_sum_u64(&o, &first, "bw2.display.scenes_dropped_total", "1", tS, tN, snap->totalScenesDropped);
    m_sum_u64(&o, &first, "bw2.display.draws_cut_total", "1", tS, tN, snap->totalDrawsCut);

    /* ---- Player input & movement counters (linked to active trace via exemplar) ---- */
    m_sum_u64_ex(&o, &first, "bw2.input.button_presses", "{press}", tS, tN, snap->totalInputButtons,
                 snap->sessionEx.valid ? &snap->sessionEx : NULL);
    m_sum_u64_ex(&o, &first, "bw2.input.touch_taps", "{tap}", tS, tN, snap->totalInputTaps,
                 snap->sessionEx.valid ? &snap->sessionEx : NULL);
    m_sum_u64_ex(&o, &first, "bw2.game.player.steps", "{step}", tS, tN, snap->totalPlayerSteps,
                 snap->sessionEx.valid ? &snap->sessionEx : NULL);

    /* ---- Self-telemetry ---- */
    m_sum_u64(&o, &first, "bw2.otel.logs_emitted", "1", tS, tN, snap->otelLogsEmitted);
    m_sum_u64(&o, &first, "bw2.otel.spans_emitted", "1", tS, tN, snap->otelSpansEmitted);
    m_sum_u64(&o, &first, "bw2.otel.metrics_emitted", "1", tS, tN, snap->otelMetricsEmitted);
    m_sum_u64(&o, &first, "bw2.otel.records_dropped", "1", tS, tN, snap->otelRecordsDropped);
    m_sum_dbl(&o, &first, "bw2.otel.sd_flush_ms_total", "ms", tS, tN, snap->otelSdFlushMsTotal);

    j_lit(&o, "]}]}]}");
    return o.err;
}
