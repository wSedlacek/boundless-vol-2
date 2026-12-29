/*
 * Portable OpenTelemetry compact binary (B2OT v1) encoder, histogram calculator,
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

static void fold_lower(const char *src, char *dst, size_t cap)
{
    size_t i = 0;
    if (cap == 0) return;
    if (src == NULL) {
        dst[0] = '\0';
        return;
    }
    while (src[i] != '\0' && i + 1 < cap) {
        unsigned char c = (unsigned char)src[i];
        dst[i] = (c >= 'A' && c <= 'Z') ? (char)(c + ('a' - 'A')) : (char)c;
        i++;
    }
    dst[i] = '\0';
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
    char lower[NITRO_OTEL_LOG_BODY_MAX];

    if (subsystem != NULL && strcmp(subsystem, "crash") == 0) {
        return NITRO_OTEL_SEV_FATAL;
    }
    if (body != NULL && body[0] != '\0') {
        /* Fold once to lowercase so all keyword matches use fast libc strstr. */
        fold_lower(body, lower, sizeof(lower));

        if (strncmp(body, "CRASH:", 6) == 0 || strstr(lower, "os_terminate") != NULL ||
            strstr(lower, "prefetch abort") != NULL || strstr(lower, "data abort") != NULL ||
            strstr(lower, "undefined instruction") != NULL || strstr(lower, "sigabrt") != NULL ||
            strstr(lower, "panic") != NULL || strstr(lower, "fatal") != NULL) {
            return NITRO_OTEL_SEV_FATAL;
        }

        if (strstr(lower, "falling back") != NULL ||
            strstr(lower, "using defaults") != NULL ||
            strstr(lower, "using real rtc") != NULL ||
            strstr(lower, "staying on sd") != NULL ||
            strstr(lower, "answered as failed") != NULL) {
            return NITRO_OTEL_SEV_WARN;
        }

        {
            int hasErrWord = strstr(lower, "error") != NULL;
            int isZeroErr = hasErrWord && (
                strstr(lower, "0 stack errors") != NULL ||
                strstr(lower, "0 errors") != NULL ||
                strstr(lower, "errors=0") != NULL ||
                strstr(lower, "errors: 0") != NULL);
            int hasErrno = strstr(lower, "errno ") != NULL;
            int isZeroErrno = hasErrno && strstr(lower, "errno 0") != NULL;
            if (strstr(lower, "failed") != NULL || (hasErrWord && !isZeroErr) ||
                (hasErrno && !isZeroErrno) ||
                strstr(lower, "couldn't") != NULL || strstr(lower, "could not") != NULL ||
                strstr(lower, "can't ") != NULL || strstr(lower, "cannot ") != NULL ||
                strstr(lower, "out of memory") != NULL || strstr(lower, "invalid") != NULL ||
                strstr(lower, "missing or truncated") != NULL ||
                strstr(lower, "required data pack missing") != NULL ||
                strstr(lower, "size mismatch") != NULL ||
                strstr(lower, "timed out") != NULL ||
                strstr(lower, "not at all") != NULL ||
                strstr(lower, "-> fail") != NULL) {
                return NITRO_OTEL_SEV_ERROR;
            }
        }
        {
            int hasLost = strstr(lower, "lost:") != NULL;
            int isZeroLost = hasLost && strstr(lower, "lost: 0") != NULL;
            int hasDrop = strstr(lower, "dropped") != NULL;
            int isNormalCapEvict = hasDrop && strstr(lower, "screen's copy dropped") != NULL;
            int isZeroDrop = hasDrop && (
                isNormalCapEvict ||
                strstr(lower, "0 dropped") != NULL ||
                strstr(lower, "dropped: 0") != NULL ||
                strstr(lower, "dropped=0") != NULL);
            int hasLeftOut = strstr(lower, "left out") != NULL;
            int isWideArtShare = hasLeftOut && subsystem != NULL &&
                                 strcmp(subsystem, "wide art") == 0 &&
                                 strstr(lower, "shared ") != NULL;
            if ((hasDrop && !isZeroDrop) || (hasLeftOut && !isWideArtShare) ||
                (hasLost && !isZeroLost) || strstr(lower, "wi-fi lost") != NULL ||
                strstr(lower, "not enough") != NULL || strstr(lower, "no vram") != NULL ||
                strstr(lower, "no memory") != NULL || strstr(lower, "no linear memory") != NULL ||
                strstr(lower, "no room") != NULL || strstr(lower, "no socket") != NULL ||
                strstr(lower, "no udp socket") != NULL || strstr(lower, "no thread") != NULL ||
                strstr(lower, "unavailable") != NULL || strstr(lower, "not implemented") != NULL ||
                strstr(lower, "isn't implemented") != NULL || strstr(lower, "overrun") != NULL ||
                strstr(lower, "disconnected") != NULL || strstr(lower, "queue full") != NULL ||
                strstr(lower, "sockets busy") != NULL || strstr(lower, "isn't finite") != NULL ||
                strstr(lower, "isn't in the data pack") != NULL ||
                strstr(lower, "isn't an address") != NULL || strstr(lower, "-> missing") != NULL ||
                strstr(lower, "truncated") != NULL || strstr(lower, "crc mismatch") != NULL ||
                strstr(lower, "diff at ") != NULL || strstr(lower, "didn't stop") != NULL ||
                strstr(lower, "waiting >") != NULL || strstr(lower, "no 3d scene in time") != NULL ||
                strstr(lower, "off for now") != NULL || strstr(lower, "too small") != NULL ||
                strstr(lower, "too many") != NULL || strstr(lower, "no whole certificate") != NULL ||
                strstr(lower, "network isn't there") != NULL || strstr(lower, "never started") != NULL ||
                strstr(lower, "stopped at ") != NULL || strstr(lower, "no v-blank for") != NULL) {
                return NITRO_OTEL_SEV_WARN;
            }
        }
    } else {
        lower[0] = '\0';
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
        if (body != NULL && body[0] != '\0') {
            if (strcmp(subsystem, "texcache") == 0 && strstr(lower, "hits=") != NULL) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "capture") == 0 &&
                (strncmp(body, "arm ", 4) == 0 || strstr(lower, "copied for") != NULL ||
                 strstr(lower, "drawn from") != NULL || strstr(lower, "screen's copy dropped") != NULL)) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "wm") == 0 &&
                (strncmp(body, "request ", 8) == 0 || strncmp(body, "a scan", 6) == 0 ||
                 strncmp(body, "WVR ", 4) == 0)) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "net") == 0 &&
                (strncmp(body, "TCP ", 4) == 0 || strncmp(body, "DHCP ", 5) == 0 ||
                 strstr(lower, "reset the connection") != NULL)) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "script") == 0 && strncmp(body, "step ", 5) == 0) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "nitro") == 0 && strstr(lower, "overlay ov338 ") != NULL) {
                return NITRO_OTEL_SEV_TRACE;
            }
            if (strcmp(subsystem, "nitro") == 0 &&
                (strstr(lower, "overlay ") != NULL || strstr(lower, "the process's threads:") != NULL ||
                 strstr(lower, "thread switching:") != NULL)) {
                return NITRO_OTEL_SEV_DEBUG;
            }
            if (strcmp(subsystem, "options") == 0 &&
                strstr(lower, "loaded ") == NULL && strstr(lower, "migrated ") == NULL &&
                strstr(lower, "changed") == NULL && strstr(lower, "written") == NULL &&
                strstr(lower, "applied") == NULL) {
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

const char *NitroOtel_CanonicalBuildVariant(const char *buildVar, const char *var)
{
    char lower[48];
    if (buildVar != NULL && buildVar[0] != '\0') {
        fold_lower(buildVar, lower, sizeof(lower));
        if (strstr(lower, "unwritten") != NULL) return "unwritten";
        if (strstr(lower, "vol1") != NULL) return "bb2_vol1";
        if (strstr(lower, "vol2") != NULL) return "bb2_vol2";
        if (strstr(lower, "white") != NULL) return "white-2";
        if (strstr(lower, "black") != NULL) return "black-2";
        return buildVar;
    }
    if (var != NULL && var[0] != '\0') {
        fold_lower(var, lower, sizeof(lower));
        if (strstr(lower, "unwritten") != NULL) return "unwritten";
        if (strstr(lower, "vol1") != NULL) return "bb2_vol1";
        if (strstr(lower, "vol2") != NULL) return "bb2_vol2";
        if (strstr(lower, "white") != NULL) return "white-2";
        if (strstr(lower, "boundless") == NULL && strstr(lower, "bb2") == NULL) return "black-2";
    }
    return "";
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
    OTEL_SNPRINTF(curPath, sizeof(curPath), "%s/telemetry.otel.bin", runtimeDir);
    OTEL_SNPRINTF(prevPath, sizeof(prevPath), "%s/telemetry_prev.otel.bin", runtimeDir);
    if (access(curPath, F_OK) != 0) {
        return;
    }
    for (i = 11; i >= 2; i--) {
        OTEL_SNPRINTF(to, sizeof(to), "%s/telemetry_prev_%02d.otel.bin", runtimeDir, i);
        if (i == 2) {
            rename(prevPath, to);
        } else {
            OTEL_SNPRINTF(from, sizeof(from), "%s/telemetry_prev_%02d.otel.bin", runtimeDir, i - 1);
            rename(from, to);
        }
    }
    rename(curPath, prevPath);
}

/* ------------------------------------------- Compact binary (B2OT v1) I/O */

typedef struct BinOut {
    uint8_t *buf;
    size_t pos;
    size_t cap;
    int overflow;
} BinOut;

static void bo_init(BinOut *b, uint8_t *buf, size_t cap)
{
    b->buf = buf;
    b->pos = NITRO_OTEL_BIN_HDR_SIZE;
    b->cap = cap;
    b->overflow = (buf == NULL || cap < NITRO_OTEL_BIN_HDR_SIZE) ? 1 : 0;
}

static void bo_bytes(BinOut *b, const void *src, size_t len)
{
    if (b->overflow || len == 0) return;
    if (b->pos + len > b->cap) {
        b->overflow = 1;
        return;
    }
    memcpy(b->buf + b->pos, src, len);
    b->pos += len;
}

static void bo_u8(BinOut *b, uint8_t v)
{
    if (b->overflow) return;
    if (b->pos + 1 > b->cap) {
        b->overflow = 1;
        return;
    }
    b->buf[b->pos++] = v;
}

static void bo_u16(BinOut *b, uint16_t v)
{
    uint8_t t[2];
    t[0] = (uint8_t)(v & 0xFFu);
    t[1] = (uint8_t)((v >> 8) & 0xFFu);
    bo_bytes(b, t, 2);
}

static void bo_i16(BinOut *b, int16_t v)
{
    bo_u16(b, (uint16_t)v);
}

static void bo_u32(BinOut *b, uint32_t v)
{
    uint8_t t[4];
    t[0] = (uint8_t)(v & 0xFFu);
    t[1] = (uint8_t)((v >> 8) & 0xFFu);
    t[2] = (uint8_t)((v >> 16) & 0xFFu);
    t[3] = (uint8_t)((v >> 24) & 0xFFu);
    bo_bytes(b, t, 4);
}

static void bo_i32(BinOut *b, int32_t v)
{
    bo_u32(b, (uint32_t)v);
}

static void bo_u64(BinOut *b, uint64_t v)
{
    uint8_t t[8];
    t[0] = (uint8_t)(v & 0xFFu);
    t[1] = (uint8_t)((v >> 8) & 0xFFu);
    t[2] = (uint8_t)((v >> 16) & 0xFFu);
    t[3] = (uint8_t)((v >> 24) & 0xFFu);
    t[4] = (uint8_t)((v >> 32) & 0xFFu);
    t[5] = (uint8_t)((v >> 40) & 0xFFu);
    t[6] = (uint8_t)((v >> 48) & 0xFFu);
    t[7] = (uint8_t)((v >> 56) & 0xFFu);
    bo_bytes(b, t, 8);
}

static void bo_i64(BinOut *b, int64_t v)
{
    bo_u64(b, (uint64_t)v);
}

static void bo_f64(BinOut *b, double v)
{
    double clean = clean_dbl(v);
    uint64_t bits = 0;
    memcpy(&bits, &clean, sizeof(bits));
    bo_u64(b, bits);
}

static void bo_str8(BinOut *b, const char *s)
{
    size_t n = s != NULL ? strlen(s) : 0;
    if (n > 255u) n = 255u;
    bo_u8(b, (uint8_t)n);
    if (n > 0) bo_bytes(b, s, n);
}

static void bo_str16(BinOut *b, const char *s)
{
    size_t n = s != NULL ? strlen(s) : 0;
    if (n > 65535u) n = 65535u;
    bo_u16(b, (uint16_t)n);
    if (n > 0) bo_bytes(b, s, n);
}

static size_t bo_finish(BinOut *b, uint8_t kind, uint8_t flags)
{
    uint32_t plen;
    if (b->overflow || b->pos < NITRO_OTEL_BIN_HDR_SIZE) {
        return 0;
    }
    plen = (uint32_t)(b->pos - NITRO_OTEL_BIN_HDR_SIZE);
    b->buf[0] = NITRO_OTEL_BIN_MAGIC_0;
    b->buf[1] = NITRO_OTEL_BIN_MAGIC_1;
    b->buf[2] = kind;
    b->buf[3] = flags;
    b->buf[4] = (uint8_t)(plen & 0xFFu);
    b->buf[5] = (uint8_t)((plen >> 8) & 0xFFu);
    b->buf[6] = (uint8_t)((plen >> 16) & 0xFFu);
    b->buf[7] = (uint8_t)((plen >> 24) & 0xFFu);
    return b->pos;
}

static int is_nonzero_bytes(const uint8_t *p, size_t n)
{
    size_t i;
    for (i = 0; i < n; i++) {
        if (p[i] != 0) return 1;
    }
    return 0;
}

static void bo_attrs(BinOut *b, const NitroOtelAttr *attrs, uint8_t count)
{
    uint8_t i, actual = 0;
    size_t countPos;
    for (i = 0; i < count; i++) {
        if (attrs[i].key[0] != '\0') actual++;
    }
    countPos = b->pos;
    (void)countPos;
    bo_u8(b, actual);
    for (i = 0; i < count; i++) {
        const NitroOtelAttr *a = &attrs[i];
        if (a->key[0] == '\0') continue;
        bo_u8(b, a->type);
        bo_str8(b, a->key);
        switch (a->type) {
        case NITRO_OTEL_ATTR_INT:    bo_i64(b, a->u.intVal); break;
        case NITRO_OTEL_ATTR_DOUBLE: bo_f64(b, a->u.dblVal); break;
        case NITRO_OTEL_ATTR_BOOL:   bo_u8(b, a->u.boolVal ? 1u : 0u); break;
        default:                     bo_str8(b, a->u.strVal); break;
        }
    }
}

static void bo_hist(BinOut *b, const NitroOtelHistogram *h)
{
    int i;
    bo_u64(b, h->count);
    bo_f64(b, h->sum);
    bo_f64(b, h->minVal);
    bo_f64(b, h->maxVal);
    bo_f64(b, h->p50);
    bo_f64(b, h->p95);
    bo_f64(b, h->p99);
    bo_u32(b, h->lost);
    for (i = 0; i < NITRO_OTEL_HIST_BUCKETS; i++) {
        uint64_t c = h->bucketCounts[i];
        bo_u32(b, c > 0xFFFFFFFFu ? 0xFFFFFFFFu : (uint32_t)c);
    }
}

static void bo_exemplar(BinOut *b, const NitroOtelExemplar *ex)
{
    bo_u8(b, ex->isInt ? 1u : 0u);
    bo_u64(b, ex->timeUnixNano);
    if (ex->isInt) {
        bo_i64(b, ex->intVal);
    } else {
        bo_f64(b, ex->dblVal);
    }
    bo_bytes(b, ex->traceId, 16);
    bo_bytes(b, ex->spanId, 8);
}

size_t NitroOtel_EncodeBinResource(uint8_t *out, size_t cap, uint32_t seq,
                                   const NitroOtelResource *res)
{
    BinOut b;
    bo_init(&b, out, cap);
    bo_u32(&b, seq);
    bo_str8(&b, (res && res->serviceName[0]) ? res->serviceName : "bw2-3ds");
    bo_str8(&b, (res && res->serviceNamespace[0]) ? res->serviceNamespace : "pokebw-3ds");
    bo_str8(&b, (res && res->serviceVersion[0]) ? res->serviceVersion : NITRO_OTEL_BUILD_VERSION);
    bo_str8(&b, (res && res->instanceId[0]) ? res->instanceId : "00000000");
    bo_str8(&b, (res && res->variant[0]) ? res->variant : "black-2");
    bo_str8(&b, res ? res->buildVariant : "");
    bo_str8(&b, (res && res->deviceModel[0]) ? res->deviceModel : "3ds");
    bo_str8(&b, (res && res->buildProfile[0]) ? res->buildProfile : "release");
    bo_str8(&b, res ? res->pakSource : "");
    return bo_finish(&b, NITRO_OTEL_BIN_RESOURCE, NITRO_OTEL_BIN_VERSION);
}

size_t NitroOtel_EncodeBinLog(uint8_t *out, size_t cap, const NitroOtelLogRecord *r)
{
    BinOut b;
    uint8_t flags = 0;
    int hasTrace;

    if (r == NULL) return 0;
    hasTrace = is_nonzero_bytes(r->traceId, 16);
    if (hasTrace) flags |= 1u << 0;
    if (r->ctx.valid) {
        flags |= 1u << 1;
        if (r->ctx.inGame) flags |= 1u << 2;
        if (r->ctx.onRail) flags |= 1u << 3;
        if (r->ctx.battleActive) flags |= 1u << 4;
        if (r->ctx.battleMoveActive) flags |= 1u << 5;
        if (r->ctx.fastForward) flags |= 1u << 6;
    }

    bo_init(&b, out, cap);
    bo_u32(&b, r->seq);
    bo_u64(&b, r->timeUnixNano);
    bo_u64(&b, r->observedTimeUnixNano ? r->observedTimeUnixNano : r->timeUnixNano);
    bo_u32(&b, r->frame);
    bo_u32(&b, r->vblank);
    bo_u8(&b, flags);
    if (hasTrace) {
        bo_bytes(&b, r->traceId, 16);
        bo_bytes(&b, r->spanId, 8);
    }
    bo_str8(&b, r->threadName);
    bo_str8(&b, r->subsystem);
    bo_str16(&b, r->body);
    if (r->ctx.valid) {
        bo_str8(&b, r->ctx.scene);
        if (r->ctx.inGame) {
            bo_u16(&b, r->ctx.zoneId);
            bo_u16(&b, r->ctx.zoneParentId);
            bo_u16(&b, r->ctx.zoneAreaId);
            bo_u16(&b, r->ctx.weatherId);
            bo_i16(&b, r->ctx.tileX);
            bo_i16(&b, r->ctx.tileY);
            bo_i16(&b, r->ctx.tileZ);
            bo_i32(&b, r->ctx.posX);
            bo_i32(&b, r->ctx.posY);
            bo_i32(&b, r->ctx.posZ);
            bo_u8(&b, r->ctx.facing);
            bo_u8(&b, r->ctx.moveMode);
            bo_u16(&b, r->ctx.playerRotation);
            if (r->ctx.onRail) {
                bo_u16(&b, r->ctx.railComponentId);
                bo_u16(&b, r->ctx.railFront);
                bo_i16(&b, r->ctx.railSide);
            }
            if (r->ctx.battleMoveActive) {
                bo_u16(&b, r->ctx.battleMoveId);
            }
        }
    }
    bo_attrs(&b, r->attrs, r->attrCount <= NITRO_OTEL_MAX_ATTRS ? r->attrCount : NITRO_OTEL_MAX_ATTRS);
    return bo_finish(&b, NITRO_OTEL_BIN_LOG, r->severityNumber);
}

size_t NitroOtel_EncodeBinSpan(uint8_t *out, size_t cap, const NitroOtelSpanRecord *s)
{
    BinOut b;
    uint8_t flags = 0;
    uint8_t ec, ei;
    int hasParent, hasStatusMsg;

    if (s == NULL) return 0;
    hasParent = is_nonzero_bytes(s->parentSpanId, 8);
    hasStatusMsg = (s->statusCode == NITRO_OTEL_STATUS_ERROR && s->statusMessage[0] != '\0');
    if (hasParent) flags |= 1u << 0;
    if (s->ctx.valid) {
        flags |= 1u << 1;
        if (s->ctx.inGame) flags |= 1u << 2;
        if (s->ctx.onRail) flags |= 1u << 3;
        if (s->ctx.battleActive) flags |= 1u << 4;
        if (s->ctx.battleMoveActive) flags |= 1u << 5;
        if (s->ctx.clockValid) flags |= 1u << 6;
    }
    if (hasStatusMsg) flags |= 1u << 7;

    ec = s->eventCount <= NITRO_OTEL_SPAN_EVENTS_MAX ? s->eventCount : NITRO_OTEL_SPAN_EVENTS_MAX;

    bo_init(&b, out, cap);
    bo_u32(&b, s->seq);
    bo_bytes(&b, s->traceId, 16);
    bo_bytes(&b, s->spanId, 8);
    bo_u8(&b, flags);
    bo_u8(&b, s->kind ? s->kind : NITRO_OTEL_SPAN_INTERNAL);
    bo_u8(&b, s->statusCode);
    bo_u8(&b, ec);
    bo_u32(&b, s->frame);
    bo_u32(&b, s->vblank);
    bo_u64(&b, s->startTimeUnixNano);
    bo_u64(&b, s->endTimeUnixNano);
    if (hasParent) {
        bo_bytes(&b, s->parentSpanId, 8);
    }
    bo_str8(&b, s->threadName);
    bo_str8(&b, s->name);
    if (hasStatusMsg) {
        bo_str8(&b, s->statusMessage);
    }
    if (s->ctx.valid) {
        uint8_t rtBits = (uint8_t)(
            (s->ctx.fastForward ? 1u : 0u) |
            ((s->ctx.stereoActive ? 1u : 0u) << 1) |
            ((s->ctx.smooth3d ? 1u : 0u) << 2) |
            ((s->ctx.wide ? 1u : 0u) << 3) |
            ((s->ctx.fps60 ? 1u : 0u) << 4) |
            ((s->ctx.fieldEffect ? 1u : 0u) << 5) |
            ((s->ctx.lowerMenuOpen ? 1u : 0u) << 6));
        bo_u8(&b, rtBits);
        bo_u16(&b, s->ctx.speedTenths);
        bo_u8(&b, s->ctx.oamEngineA);
        bo_u8(&b, s->ctx.oamEngineB);
        bo_u8(&b, s->ctx.batteryLevel);
        bo_str8(&b, s->ctx.scene);
        bo_str8(&b, s->ctx.overlays);
        if (s->ctx.inGame) {
            bo_u16(&b, s->ctx.zoneId);
            bo_u16(&b, s->ctx.zoneParentId);
            bo_u16(&b, s->ctx.zoneAreaId);
            bo_u16(&b, s->ctx.weatherId);
            bo_u16(&b, s->ctx.bgmId);
            bo_i16(&b, s->ctx.tileX);
            bo_i16(&b, s->ctx.tileY);
            bo_i16(&b, s->ctx.tileZ);
            bo_i32(&b, s->ctx.posX);
            bo_i32(&b, s->ctx.posY);
            bo_i32(&b, s->ctx.posZ);
            bo_u8(&b, s->ctx.facing);
            bo_u8(&b, s->ctx.moveMode);
            bo_u8(&b, s->ctx.season);
            bo_u8(&b, s->ctx.timeOfDay);
            bo_u8(&b, s->ctx.fieldVisibleActors);
            bo_u16(&b, s->ctx.playerRotation);
            if (s->ctx.clockValid) {
                bo_u8(&b, s->ctx.clockHour);
                bo_u8(&b, s->ctx.clockMinute);
            }
            if (s->ctx.onRail) {
                bo_u16(&b, s->ctx.railComponentId);
                bo_u16(&b, s->ctx.railFront);
                bo_i16(&b, s->ctx.railSide);
            }
            if (s->ctx.battleActive) {
                bo_u8(&b, s->ctx.battleKind);
                bo_u8(&b, s->ctx.battleStyle);
                bo_u8(&b, s->ctx.battleSpriteCount);
                if (s->ctx.battleMoveActive) {
                    bo_u16(&b, s->ctx.battleMoveId);
                }
            }
            bo_str8(&b, s->ctx.sprites);
        }
    }
    bo_attrs(&b, s->attrs, s->attrCount <= NITRO_OTEL_MAX_ATTRS ? s->attrCount : NITRO_OTEL_MAX_ATTRS);
    for (ei = 0; ei < ec; ei++) {
        const NitroOtelSpanEvent *ev = &s->events[ei];
        bo_u64(&b, ev->timeUnixNano);
        bo_str8(&b, ev->name);
        bo_attrs(&b, ev->attrs, ev->attrCount <= NITRO_OTEL_SPAN_EVENT_ATTRS_MAX ? ev->attrCount : NITRO_OTEL_SPAN_EVENT_ATTRS_MAX);
    }
    return bo_finish(&b, NITRO_OTEL_BIN_SPAN, NITRO_OTEL_BIN_VERSION);
}

static int exemplar_valid(const NitroOtelExemplar *ex)
{
    return ex != NULL && ex->valid &&
           is_nonzero_bytes(ex->traceId, 16) && is_nonzero_bytes(ex->spanId, 8);
}

size_t NitroOtel_EncodeBinMetrics(uint8_t *out, size_t cap, const NitroOtelMetricsSnapshot *snap)
{
    BinOut b;
    const NitroOtelPerfWindow *p;
    const NitroOtelContext *oc;
    uint8_t pFlags, activeDrawers = 0, di, ctxMask = 0, exMask = 0;

    if (snap == NULL) return 0;
    p = &snap->perf;
    oc = &snap->context;

    for (di = 0; di < p->drawerCount && di < NITRO_OTEL_MAX_DRAWERS; di++) {
        if (p->drawers[di].active) activeDrawers++;
    }
    pFlags = (uint8_t)(
        (p->remaster ? 1u : 0u) |
        ((p->hasGeo ? 1u : 0u) << 1) |
        ((p->hasOutlines ? 1u : 0u) << 2) |
        ((p->hasMemory ? 1u : 0u) << 3) |
        ((p->mixedSpeed ? 1u : 0u) << 4));
    if (snap->shadow.prepares || snap->shadow.maps || snap->shadow.views) pFlags |= 1u << 5;
    if (oc->hasGame) ctxMask |= 1u;
    if (oc->hasRuntime) ctxMask |= 2u;
    if (exemplar_valid(&snap->gameEx)) exMask |= 1u << 0;
    if (exemplar_valid(&snap->displayEx)) exMask |= 1u << 1;
    if (exemplar_valid(&snap->audioEx)) exMask |= 1u << 2;
    if (exemplar_valid(&snap->sessionEx)) exMask |= 1u << 3;

    bo_init(&b, out, cap);
    bo_u32(&b, snap->seq);
    bo_u64(&b, snap->startTimeUnixNano);
    bo_u64(&b, snap->windowStartTimeUnixNano ? snap->windowStartTimeUnixNano : snap->startTimeUnixNano);
    bo_u64(&b, snap->timeUnixNano);

    /* Perf window */
    bo_u32(&b, p->frame);
    bo_u32(&b, p->vblank);
    bo_f64(&b, p->windowSeconds);
    bo_u8(&b, pFlags);
    bo_u8(&b, (uint8_t)p->geoCore);
    bo_u8(&b, (uint8_t)p->gpuCore);
    bo_u8(&b, activeDrawers);

    bo_f64(&b, p->gameFps);
    bo_f64(&b, p->gameFrameMs);
    bo_f64(&b, p->gameReadWaitMs);
    bo_f64(&b, p->speedMultiplier);
    bo_i32(&b, p->speedComposeEvery);
    bo_hist(&b, &p->gameFrameIntervals);

    if (p->remaster) {
        bo_f64(&b, p->displayFps);
        bo_f64(&b, p->displayNew3dFps);
        bo_f64(&b, p->displayMidFps);
        bo_f64(&b, p->displayMadeScenesPerSec);
        bo_f64(&b, p->displayBuildMs);
        bo_f64(&b, p->displayGpuMs);
        bo_f64(&b, p->displayWaitMs);
        bo_f64(&b, p->displayPublish2dFps);
        bo_f64(&b, p->displayPublish2dMs);
        bo_f64(&b, p->displayStereoRatio);
        bo_f64(&b, p->displayStereoEdgesRatio);
        bo_f64(&b, p->displaySmooth2x2Ratio);
        bo_f64(&b, p->displaySmooth2x1Ratio);
        bo_f64(&b, p->displayCmdListPeakRatio);
        bo_f64(&b, p->displayUnderFillsPerFrame);
        bo_i32(&b, p->displayLagVblanks);
        bo_u32(&b, p->displayScenesDroppedDelta);
        bo_u32(&b, p->displayLateDelta);
        bo_u32(&b, p->displayMidLateDelta);
        bo_u32(&b, p->displayDrawsCutDelta);
        bo_u32(&b, p->displayUpperPresentDroppedDelta);
        bo_hist(&b, &p->lcdUpperIntervals);
        bo_hist(&b, &p->lcdLowerIntervals);
        if (p->hasOutlines) {
            bo_f64(&b, p->outlinesMovedRatio);
            bo_f64(&b, p->outlinesDrawnRatio);
            bo_f64(&b, p->outlinesPruneMs);
        }
    }
    if (p->hasGeo) {
        bo_f64(&b, p->geoScenesPerSec);
        bo_f64(&b, p->geoSkippedPerSec);
        bo_f64(&b, p->geoSameSkippedPerSec);
        bo_f64(&b, p->geoMsPerScene);
        bo_f64(&b, p->geoBusyRatio);
        bo_f64(&b, p->geoWakeupsPerScene);
        bo_f64(&b, p->geoLongestStretchMs);
        bo_f64(&b, p->geoSwapMs);
        bo_f64(&b, p->geoMidMs);
        bo_f64(&b, p->geoMatchMs);
        bo_f64(&b, p->geoMidDroppedPerSec);
        bo_u32(&b, p->geoVerticesPerScene);
        bo_u32(&b, p->geoCulledVerticesPerScene);
        bo_u32(&b, p->geoPolygonsPerScene);
    }

    bo_f64(&b, p->gpuMsPerScene);
    bo_u32(&b, p->gpuTrianglesPerScene);
    bo_u32(&b, p->gpuDroppedTrianglesPerScene);
    bo_u32(&b, p->texConvertedDelta);
    bo_f64(&b, p->texAvgMs);

    for (di = 0; di < p->drawerCount && di < NITRO_OTEL_MAX_DRAWERS; di++) {
        const NitroOtelDrawerMetrics *dm = &p->drawers[di];
        if (!dm->active) continue;
        bo_u8(&b, (uint8_t)dm->core);
        bo_str8(&b, dm->screen);
        bo_f64(&b, dm->fps);
        bo_f64(&b, dm->newFps);
        bo_f64(&b, dm->frameMs);
        bo_f64(&b, dm->showMs);
        bo_f64(&b, dm->checkMs);
        bo_f64(&b, dm->drawMs);
        bo_f64(&b, dm->spritesMs);
    }

    bo_f64(&b, p->audioCpuRatio);
    bo_u32(&b, p->audioUnderrunsTotal);

    if (p->hasMemory) {
        bo_u64(&b, p->linearFreeBytes);
        bo_u64(&b, p->linearTotalBytes);
        bo_u64(&b, p->heapUsedBytes);
        bo_u64(&b, p->heapTotalBytes);
        bo_u64(&b, p->heapArenaBytes);
        bo_u64(&b, p->heapFreeInArenaBytes);
    }

    bo_u32(&b, p->fsReadsTotal);
    bo_u64(&b, p->fsReadBytesTotal);
    bo_u32(&b, p->pakDiskReadsTotal);
    bo_u64(&b, p->pakDiskBytesTotal);
    bo_u32(&b, p->pakPrefetched);
    bo_u32(&b, p->pakPrefetchUsed);
    bo_u32(&b, p->pakDemandMisses);
    bo_u32(&b, p->pakWarmReads);
    bo_u32(&b, p->pakCacheMissesTotal);
    bo_u32(&b, p->capturesCompletedTotal);
    bo_u32(&b, p->captures2dOnlyTotal);
    bo_u32(&b, p->capturesLostTotal);

    /* Context */
    bo_u8(&b, ctxMask);
    if (oc->hasGame) {
        const NitroOtelGameContext *g = &oc->game;
        uint8_t gBits = (uint8_t)(
            (g->inGame ? 1u : 0u) |
            ((g->clockValid ? 1u : 0u) << 1) |
            ((g->playerOnRail ? 1u : 0u) << 2) |
            ((g->battleActive ? 1u : 0u) << 3) |
            ((g->battleMoveActive ? 1u : 0u) << 4) |
            ((g->fieldFading ? 1u : 0u) << 5) |
            ((g->fieldEffectRunning ? 1u : 0u) << 6) |
            ((g->fieldCasteliaRush ? 1u : 0u) << 7));
        bo_u8(&b, gBits);
        bo_str8(&b, g->scene[0] ? g->scene : "boot");
        bo_str8(&b, g->overlays);
        if (g->inGame) {
            bo_u16(&b, g->zoneId);
            bo_u16(&b, g->zoneParentId);
            bo_u16(&b, g->zoneAreaId);
            bo_u16(&b, g->zonePlaceNameId);
            bo_i32(&b, g->playerTileX);
            bo_i32(&b, g->playerTileY);
            bo_i32(&b, g->playerTileZ);
            bo_i32(&b, g->playerPosX);
            bo_i32(&b, g->playerPosY);
            bo_i32(&b, g->playerPosZ);
            bo_u8(&b, g->facing);
            bo_u16(&b, g->playerRotation);
            bo_u8(&b, g->moveMode);
            if (g->playerOnRail) {
                bo_u16(&b, g->railComponentId);
                bo_u16(&b, g->railFront);
                bo_i16(&b, g->railSide);
            }
            bo_u16(&b, g->weatherId);
            bo_u8(&b, g->season);
            bo_u8(&b, g->timeOfDay);
            if (g->clockValid) {
                bo_u8(&b, g->clockHour);
                bo_u8(&b, g->clockMinute);
            }
            bo_u8(&b, g->difficulty);
            bo_u8(&b, g->partyCount);
            bo_u16(&b, g->bgmId);
            bo_u16(&b, g->scriptId);
            bo_u8(&b, g->fieldActorTotal);
            bo_u8(&b, g->fieldActorVisible);
            bo_str8(&b, g->fieldSprites);
            if (g->battleActive) {
                bo_u8(&b, g->battleKind);
                bo_u8(&b, g->battleStyle);
                bo_u8(&b, g->battleOppCount);
                bo_u8(&b, g->battleSpriteCount);
                bo_str8(&b, g->battleSprites);
                if (g->battleMoveActive) {
                    bo_u16(&b, g->battleMoveId);
                    bo_u8(&b, g->battleMoveAttacker);
                    bo_u8(&b, g->battleMoveTarget);
                }
            }
        }
    }
    if (oc->hasRuntime) {
        const NitroOtelRuntimeContext *r = &oc->runtime;
        uint16_t rBits = (uint16_t)(
            (r->fastForward ? 1u : 0u) |
            ((r->wide ? 1u : 0u) << 1) |
            ((r->wide800 ? 1u : 0u) << 2) |
            ((r->fps60 ? 1u : 0u) << 3) |
            ((r->smooth3d ? 1u : 0u) << 4) |
            ((r->stereoActive ? 1u : 0u) << 5) |
            ((r->batteryCharging ? 1u : 0u) << 6) |
            ((r->fieldEffect ? 1u : 0u) << 7) |
            ((r->lowerMenuOpen ? 1u : 0u) << 8));
        bo_u16(&b, rBits);
        bo_f64(&b, r->speedMultiplier);
        bo_f64(&b, r->stereoSlider);
        bo_u8(&b, r->filter2d);
        bo_u8(&b, r->filter3d);
        bo_u8(&b, r->oamEngineASprites);
        bo_u8(&b, r->oamEngineBSprites);
        bo_u8(&b, r->batteryLevel);
        bo_u8(&b, r->wifiStrength);
        bo_str8(&b, r->pakSource);
    }

    /* Exemplars */
    bo_u8(&b, exMask);
    if (exMask & (1u << 0)) bo_exemplar(&b, &snap->gameEx);
    if (exMask & (1u << 1)) bo_exemplar(&b, &snap->displayEx);
    if (exMask & (1u << 2)) bo_exemplar(&b, &snap->audioEx);
    if (exMask & (1u << 3)) bo_exemplar(&b, &snap->sessionEx);

    /* Cumulative monotonic counters */
    bo_u64(&b, snap->totalGameStalls);
    bo_u64(&b, snap->totalPortStalls);
    bo_u64(&b, snap->totalDisplayHitches);
    bo_u64(&b, snap->totalLate3dHitches);
    bo_u64(&b, snap->totalSpeedTransitions);
    bo_u64(&b, snap->totalTexStale);
    bo_u64(&b, snap->totalTexConverted);
    bo_u64(&b, snap->totalUpperPresentDropped);
    bo_u64(&b, snap->totalScenesDropped);
    bo_u64(&b, snap->totalDrawsCut);
    bo_u64(&b, snap->totalStreamRefills);
    bo_u64(&b, snap->totalStreamDrops);
    bo_u32(&b, snap->streamMaxGapMs);
    bo_u32(&b, snap->streamMaxFillMs);
    bo_u64(&b, snap->totalInputButtons);
    bo_u64(&b, snap->totalInputTaps);
    bo_u64(&b, snap->totalPlayerSteps);
    bo_u64(&b, snap->otelLogsEmitted);
    bo_u64(&b, snap->otelSpansEmitted);
    bo_u64(&b, snap->otelMetricsEmitted);
    bo_u64(&b, snap->otelRecordsDropped);
    bo_f64(&b, snap->otelSdFlushMsTotal);

    /* Optional tail keeps the fixed B2OT metrics layout intact. */
    if (pFlags & (1u << 5)) {
        bo_u32(&b, snap->shadow.prepares);
        bo_u32(&b, snap->shadow.maps);
        bo_u32(&b, snap->shadow.views);
        for (int i = 0; i < NITRO_SHADOW_STAGE_COUNT; i++) bo_f64(&b, snap->shadow.ms[i]);
    }
    return bo_finish(&b, NITRO_OTEL_BIN_METRICS, NITRO_OTEL_BIN_VERSION);
}
