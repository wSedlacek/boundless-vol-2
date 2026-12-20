#include "bb2_compat.h"

#include <stddef.h>
#include <string.h>

extern void NitroPort_Log(const char *fmt, ...);

static const uint8_t *sAl4Data;
static uint32_t sAl4Base;
static uint32_t sAl4Size;

static const uint8_t *sAl6Data;
static uint32_t sAl6Base;
static uint32_t sAl6Size;

static const uint8_t *sAl8Data;
static uint32_t sAl8Base;
static uint32_t sAl8Size;

static const uint8_t *sWildBgmData;
static uint32_t sWildBgmCount;

static uint32_t rd32le(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static uint16_t rd16le(const uint8_t *p)
{
    return (uint16_t)p[0] | (uint16_t)((uint16_t)p[1] << 8);
}

bool bb2_compat_init_buf(const uint8_t *file_buf, size_t file_size)
{
    static const uint8_t kMagic[8] = {'B', 'B', '2', 'A', 'L', '4', 0, 0};
    uint32_t base, size;

    if (sAl4Data != NULL) {
        return true;
    }
    if (file_buf == NULL || file_size < 20u) {
        NitroPort_Log("[bb2] missing or truncated romfs:/boundless_al4.bin");
        return false;
    }
    if (memcmp(file_buf, kMagic, sizeof(kMagic)) != 0) {
        NitroPort_Log("[bb2] invalid header in romfs:/boundless_al4.bin");
        return false;
    }
    base = rd32le(file_buf + 8);
    size = rd32le(file_buf + 12);
    if (size == 0 || size > 0x100000u || (size_t)size > file_size - 20u) {
        NitroPort_Log("[bb2] invalid AL4 size %u (file %u)", (unsigned)size, (unsigned)file_size);
        return false;
    }
    sAl4Data = file_buf + 20u;
    sAl4Base = base;
    sAl4Size = size;
    NitroPort_Log("[bb2] loaded AL4 tables: base=0x%08x size=%u", (unsigned)sAl4Base, (unsigned)sAl4Size);
    return true;
}

bool bb2_compat_init_al6_buf(const uint8_t *file_buf, size_t file_size)
{
    static const uint8_t kMagic[8] = {'B', 'B', '2', 'A', 'L', '6', 0, 0};
    uint32_t base, size;

    if (sAl6Data != NULL) {
        return true;
    }
    if (file_buf == NULL || file_size < 20u) {
        return false;
    }
    if (memcmp(file_buf, kMagic, sizeof(kMagic)) != 0) {
        NitroPort_Log("[bb2] invalid header in romfs:/boundless_al6.bin");
        return false;
    }
    base = rd32le(file_buf + 8);
    size = rd32le(file_buf + 12);
    if (size == 0 || size > 0x100000u || (size_t)size > file_size - 20u) {
        NitroPort_Log("[bb2] invalid AL6 size %u (file %u)", (unsigned)size, (unsigned)file_size);
        return false;
    }
    sAl6Data = file_buf + 20u;
    sAl6Base = base;
    sAl6Size = size;
    NitroPort_Log("[bb2] loaded AL6 tables: base=0x%08x size=%u", (unsigned)sAl6Base, (unsigned)sAl6Size);
    return true;
}

bool bb2_compat_init_al8_buf(const uint8_t *file_buf, size_t file_size)
{
    static const uint8_t kMagic[8] = {'B', 'B', '2', 'A', 'L', '8', 0, 0};
    uint32_t base, size;

    if (sAl8Data != NULL) {
        return true;
    }
    if (file_buf == NULL || file_size < 20u) {
        return false;
    }
    if (memcmp(file_buf, kMagic, sizeof(kMagic)) != 0) {
        NitroPort_Log("[bb2] invalid header in romfs:/boundless_al8.bin");
        return false;
    }
    base = rd32le(file_buf + 8);
    size = rd32le(file_buf + 12);
    if (size == 0 || size > 0x100000u || (size_t)size > file_size - 20u) {
        NitroPort_Log("[bb2] invalid AL8 size %u (file %u)", (unsigned)size, (unsigned)file_size);
        return false;
    }
    sAl8Data = file_buf + 20u;
    sAl8Base = base;
    sAl8Size = size;
    NitroPort_Log("[bb2] loaded AL8 tables: base=0x%08x size=%u", (unsigned)sAl8Base, (unsigned)sAl8Size);
    return true;
}

bool bb2_compat_init_wild_bgm_buf(const uint8_t *file_buf, size_t file_size)
{
    static const uint8_t kMagic[8] = {'B', 'B', '2', 'O', 'W', 'L', 'D', 0};
    uint32_t count;

    if (sWildBgmData != NULL) {
        return true;
    }
    if (file_buf == NULL || file_size < 16u) {
        return false;
    }
    if (memcmp(file_buf, kMagic, sizeof(kMagic)) != 0) {
        NitroPort_Log("[bb2] invalid header in romfs:/boundless_ost_wild.bin");
        return false;
    }
    count = rd32le(file_buf + 8);
    if (count == 0 || count > 4096u || (size_t)count * 4u > file_size - 16u) {
        NitroPort_Log("[bb2] invalid OST wild table count %u (file %u)", (unsigned)count, (unsigned)file_size);
        return false;
    }
    sWildBgmData = file_buf + 16u;
    sWildBgmCount = count;
    NitroPort_Log("[bb2] loaded OST wild BGM table: %u entries", (unsigned)sWildBgmCount);
    return true;
}

const uint8_t *bb2_al4_ptr(uint32_t ds_addr, size_t min_bytes)
{
    uint32_t off;
    if (sAl4Data == NULL || ds_addr < sAl4Base) {
        return NULL;
    }
    off = ds_addr - sAl4Base;
    if (off > sAl4Size || min_bytes > sAl4Size - off) {
        return NULL;
    }
    return sAl4Data + off;
}

uint8_t bb2_al4_u8(uint32_t ds_addr)
{
    const uint8_t *p = bb2_al4_ptr(ds_addr, 1);
    return p != NULL ? p[0] : 0;
}

uint16_t bb2_al4_u16(uint32_t ds_addr)
{
    const uint8_t *p = bb2_al4_ptr(ds_addr, 2);
    return p != NULL ? rd16le(p) : 0;
}

uint32_t bb2_al4_u32(uint32_t ds_addr)
{
    const uint8_t *p = bb2_al4_ptr(ds_addr, 4);
    return p != NULL ? rd32le(p) : 0;
}

const uint8_t *bb2_al6_ptr(uint32_t ds_addr, size_t min_bytes)
{
    uint32_t off;
    if (sAl6Data == NULL || ds_addr < sAl6Base) {
        return NULL;
    }
    off = ds_addr - sAl6Base;
    if (off > sAl6Size || min_bytes > sAl6Size - off) {
        return NULL;
    }
    return sAl6Data + off;
}

uint32_t bb2_al6_u32(uint32_t ds_addr)
{
    const uint8_t *p = bb2_al6_ptr(ds_addr, 4);
    return p != NULL ? rd32le(p) : 0;
}

uint32_t bb2_al6_base(void)
{
    return sAl6Base;
}

size_t bb2_al6_size(void)
{
    return (size_t)sAl6Size;
}

uint32_t bb2_al6_find(const uint8_t *needle, size_t needle_len)
{
    if (sAl6Data == NULL || needle == NULL || needle_len == 0u || needle_len > sAl6Size) {
        return 0u;
    }
    size_t limit = (size_t)sAl6Size - needle_len;
    for (size_t i = 0u; i <= limit; i += 2u) {
        if (sAl6Data[i] == needle[0] && memcmp(sAl6Data + i, needle, needle_len) == 0) {
            return sAl6Base + (uint32_t)i;
        }
    }
    return 0u;
}

const uint8_t *bb2_al8_ptr(uint32_t ds_addr, size_t min_bytes)
{
    uint32_t off;
    if (sAl8Data == NULL || ds_addr < sAl8Base) {
        return NULL;
    }
    off = ds_addr - sAl8Base;
    if (off > sAl8Size || min_bytes > sAl8Size - off) {
        return NULL;
    }
    return sAl8Data + off;
}

uint32_t bb2_al8_base(void)
{
    return sAl8Base;
}

size_t bb2_al8_size(void)
{
    return (size_t)sAl8Size;
}

const uint8_t *bb2_wild_bgm_table(uint32_t *out_count)
{
    if (out_count != NULL) {
        *out_count = sWildBgmCount;
    }
    return sWildBgmData;
}

static size_t append_bytes(char *dst, size_t dst_len, size_t pos, const char *src, size_t src_len)
{
    if (dst == NULL || dst_len == 0u || pos >= dst_len - 1u) {
        return pos;
    }
    size_t avail = (dst_len - 1u) - pos;
    size_t n = src_len < avail ? src_len : avail;
    if (n > 0u) {
        memcpy(dst + pos, src, n);
        pos += n;
    }
    dst[pos] = '\0';
    return pos;
}

static size_t append_cstr(char *dst, size_t dst_len, size_t pos, const char *src)
{
    return append_bytes(dst, dst_len, pos, src, strlen(src));
}

static size_t append_u32(char *dst, size_t dst_len, size_t pos, uint32_t val)
{
    char tmp[12];
    size_t n = 0u;
    if (val == 0u) {
        tmp[n++] = '0';
    } else {
        char rev[12];
        size_t r = 0u;
        while (val > 0u && r < sizeof(rev)) {
            rev[r++] = (char)('0' + (val % 10u));
            val /= 10u;
        }
        while (r > 0u) {
            tmp[n++] = rev[--r];
        }
    }
    return append_bytes(dst, dst_len, pos, tmp, n);
}

bool bb2_compat_verify_romfs(const char *compat_version_txt, char *err_buf, size_t err_buf_len)
{
    if (err_buf != NULL && err_buf_len > 0u) {
        err_buf[0] = '\0';
    }
    if (compat_version_txt != NULL && compat_version_txt[0] != '\0') {
        size_t len = strlen(compat_version_txt);
        while (len > 0u &&
               (compat_version_txt[len - 1u] == '\n' || compat_version_txt[len - 1u] == '\r' ||
                compat_version_txt[len - 1u] == ' ' || compat_version_txt[len - 1u] == '\t')) {
            len--;
        }
        const size_t exp_len = sizeof(BB2_COMPAT_VERSION_STAMP) - 1u;
        if (len != exp_len || memcmp(compat_version_txt, BB2_COMPAT_VERSION_STAMP, exp_len) != 0) {
            size_t p = 0u;
            p = append_cstr(err_buf, err_buf_len, p, "Boundless RomFS version mismatch (got '");
            p = append_bytes(err_buf, err_buf_len, p, compat_version_txt, len);
            p = append_cstr(err_buf, err_buf_len, p, "', expected '" BB2_COMPAT_VERSION_STAMP "'); rebuild CIA with matching RomFS");
            (void)p;
            return false;
        }
    }
    if (sAl4Data == NULL) {
        size_t p = 0u;
        p = append_cstr(err_buf, err_buf_len, p, "missing romfs:/boundless_al4.bin (expected " BB2_COMPAT_VERSION_STAMP " RomFS)");
        (void)p;
        return false;
    }
    if (sAl4Size < BB2_V11_AL4_MIN_SIZE) {
        size_t p = 0u;
        p = append_cstr(err_buf, err_buf_len, p, "stale pre-v1.1.0 Boundless RomFS (AL4=");
        p = append_u32(err_buf, err_buf_len, p, sAl4Size);
        p = append_cstr(err_buf, err_buf_len, p, " bytes < ");
        p = append_u32(err_buf, err_buf_len, p, BB2_V11_AL4_MIN_SIZE);
        p = append_cstr(err_buf, err_buf_len, p, "); rebuild CIA with " BB2_COMPAT_VERSION_STAMP " RomFS");
        (void)p;
        return false;
    }
    if (sAl6Data == NULL) {
        size_t p = 0u;
        p = append_cstr(err_buf, err_buf_len, p, "missing romfs:/boundless_al6.bin (expected " BB2_COMPAT_VERSION_STAMP " RomFS)");
        (void)p;
        return false;
    }
    return true;
}

#if defined(BB2_HOST_TEST)
void bb2_compat_reset_for_test(void)
{
    sAl4Data = NULL;
    sAl4Base = 0u;
    sAl4Size = 0u;
    sAl6Data = NULL;
    sAl6Base = 0u;
    sAl6Size = 0u;
    sAl8Data = NULL;
    sAl8Base = 0u;
    sAl8Size = 0u;
    sWildBgmData = NULL;
    sWildBgmCount = 0u;
}
#endif
