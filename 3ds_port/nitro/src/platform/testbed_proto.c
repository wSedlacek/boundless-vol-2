/*
 * Portable C99 Testbed JSON & input-spec helpers (zero OS / libctru dependencies).
 *
 * Compiled on 3DS ONLY when PORT_DEBUG == 1 (`resident-debug`), and compiled
 * directly on the host in tests/port/test_testbed_remote.py.
 */

#include <ctype.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#include <nitro_port_testbed.h>

#if defined(PORT_DEBUG) && PORT_DEBUG

static const char *tb_skip_ws(const char *p)
{
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') {
        p++;
    }
    return p;
}

static const char *tb_skip_json_value(const char *p)
{
    p = tb_skip_ws(p);
    if (*p == '"') {
        p++;
        while (*p && *p != '"') {
            if (*p == '\\' && p[1] != '\0') p++;
            p++;
        }
        return *p == '"' ? p + 1 : p;
    }
    if (*p == '{' || *p == '[') {
        char open = *p, close = (open == '{') ? '}' : ']';
        int depth = 1;
        p++;
        while (*p && depth > 0) {
            if (*p == '"') {
                p = tb_skip_json_value(p);
                continue;
            }
            if (*p == open) depth++;
            else if (*p == close) depth--;
            p++;
        }
        return p;
    }
    while (*p && *p != ',' && *p != '}' && *p != ']' &&
           *p != ' ' && *p != '\t' && *p != '\r' && *p != '\n') {
        p++;
    }
    return p;
}

static const char *tb_find_json_key(const char *json, const char *key)
{
    const char *p;
    size_t klen;

    if (json == NULL || key == NULL) return NULL;
    klen = strlen(key);
    p = tb_skip_ws(json);
    if (*p != '{') return NULL;
    p++;
    while (*p) {
        const char *kstart;
        size_t len;
        p = tb_skip_ws(p);
        if (*p == '}' || *p == '\0') return NULL;
        if (*p == ',') { p++; continue; }
        if (*p != '"') return NULL;
        p++;
        kstart = p;
        while (*p && *p != '"') {
            if (*p == '\\' && p[1] != '\0') p++;
            p++;
        }
        len = (size_t)(p - kstart);
        if (*p != '"') return NULL;
        p = tb_skip_ws(p + 1);
        if (*p != ':') return NULL;
        p = tb_skip_ws(p + 1);
        if (len == klen && memcmp(kstart, key, klen) == 0) {
            return p;
        }
        p = tb_skip_json_value(p);
    }
    return NULL;
}

int NitroTestbed_JsonGetStr(const char *json, const char *key, char *out, size_t outCap)
{
    const char *p = tb_find_json_key(json, key);
    size_t o = 0;

    if (p == NULL || *p != '"' || out == NULL || outCap == 0) return 0;
    p++;
    while (*p && *p != '"' && o + 1 < outCap) {
        if (*p == '\\' && p[1] != '\0') {
            p++;
            switch (*p) {
            case 'n': out[o++] = '\n'; break;
            case 'r': out[o++] = '\r'; break;
            case 't': out[o++] = '\t'; break;
            default: out[o++] = *p; break;
            }
            p++;
        } else {
            out[o++] = *p++;
        }
    }
    out[o] = '\0';
    return 1;
}

int NitroTestbed_JsonGetInt(const char *json, const char *key, int *outVal)
{
    const char *p = tb_find_json_key(json, key);
    char *end = NULL;
    long v;

    if (p == NULL || outVal == NULL) return 0;
    if (!(*p == '-' || (*p >= '0' && *p <= '9'))) return 0;
    v = strtol(p, &end, 0);
    if (end == p) return 0;
    *outVal = (int)v;
    return 1;
}

int NitroTestbed_JsonGetU32(const char *json, const char *key, uint32_t *outVal)
{
    const char *p = tb_find_json_key(json, key);
    char *end = NULL;
    unsigned long v;

    if (p == NULL || outVal == NULL) return 0;
    if (!(*p >= '0' && *p <= '9')) return 0;
    v = strtoul(p, &end, 0);
    if (end == p) return 0;
    *outVal = (uint32_t)v;
    return 1;
}

int NitroTestbed_JsonGetI64(const char *json, const char *key, long long *outVal)
{
    const char *p = tb_find_json_key(json, key);
    char *end = NULL;
    long long v;

    if (p == NULL || outVal == NULL) return 0;
    if (!(*p == '-' || (*p >= '0' && *p <= '9'))) return 0;
    v = strtoll(p, &end, 0);
    if (end == p) return 0;
    *outVal = v;
    return 1;
}

int NitroTestbed_JsonGetBool(const char *json, const char *key, int *outVal)
{
    const char *p = tb_find_json_key(json, key);

    if (p == NULL || outVal == NULL) return 0;
    if (strncmp(p, "true", 4) == 0) { *outVal = 1; return 1; }
    if (strncmp(p, "false", 5) == 0) { *outVal = 0; return 1; }
    if (*p == '1') { *outVal = 1; return 1; }
    if (*p == '0') { *outVal = 0; return 1; }
    return 0;
}

int NitroTestbed_JsonGetSub(const char *json, const char *key, char *out, size_t outCap)
{
    const char *p = tb_find_json_key(json, key);
    const char *end;
    size_t len;

    if (p == NULL || out == NULL || outCap == 0) return 0;
    end = tb_skip_json_value(p);
    len = (size_t)(end - p);
    if (len >= outCap) return 0;
    memcpy(out, p, len);
    out[len] = '\0';
    return 1;
}

int NitroTestbed_JsonArrayAt(const char *arrJson, int index, char *out, size_t outCap)
{
    const char *p;
    int cur = 0;

    if (arrJson == NULL || index < 0 || out == NULL || outCap == 0) return 0;
    p = tb_skip_ws(arrJson);
    if (*p != '[') return 0;
    p++;
    while (*p) {
        const char *start, *end;
        p = tb_skip_ws(p);
        if (*p == ']' || *p == '\0') return 0;
        if (*p == ',') { p++; continue; }
        start = p;
        end = tb_skip_json_value(p);
        if (cur == index) {
            size_t len = (size_t)(end - start);
            if (len >= outCap) return 0;
            memcpy(out, start, len);
            out[len] = '\0';
            return 1;
        }
        cur++;
        p = end;
    }
    return 0;
}

uint16_t NitroTestbed_ParseButtonMask(const char *spec, int *outZl)
{
    static const char *const kNames[12] = {
        "A", "B", "SELECT", "START", "RIGHT", "LEFT", "UP", "DOWN", "R", "L", "X", "Y"
    };
    uint16_t mask = 0;
    const char *p = spec;

    if (outZl) *outZl = -1;
    if (spec == NULL) return 0;
    while (*p) {
        char tok[16];
        size_t tlen = 0;
        int i;
        while (*p == ' ' || *p == ',' || *p == '+' || *p == '[' || *p == ']' || *p == '"') p++;
        while (*p && *p != ' ' && *p != ',' && *p != '+' && *p != '[' && *p != ']' && *p != '"') {
            if (tlen + 1 < sizeof(tok)) tok[tlen++] = (char)toupper((unsigned char)*p);
            p++;
        }
        tok[tlen] = '\0';
        if (tlen == 0) continue;
        if (strcmp(tok, "ZL") == 0) {
            if (outZl) *outZl = 1;
            continue;
        }
        for (i = 0; i < 12; i++) {
            if (strcmp(tok, kNames[i]) == 0) {
                mask |= (uint16_t)(1u << i);
                break;
            }
        }
    }
    return mask;
}

#endif /* PORT_DEBUG */
