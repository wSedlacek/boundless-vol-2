#include "bb2_b2st.h"

#include <stddef.h>
#include <string.h>

/* ============================================================================
 * Little-Endian Helpers
 * ============================================================================ */

static inline uint16_t rd16(const uint8_t *p)
{
    return (uint16_t)p[0] | (uint16_t)((uint16_t)p[1] << 8);
}

static inline uint32_t rd32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static inline void wr32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
    p[2] = (uint8_t)((v >> 16) & 0xFFu);
    p[3] = (uint8_t)(v >> 24);
}

/* ============================================================================
 * NDS LZ11 Decompressor (B2ST v5)
 * ============================================================================ */

static bool lz11_decompress(const uint8_t *src, uint32_t src_len,
                            uint8_t *dst, uint32_t expected_len)
{
    if (src_len < 4u || src[0] != 0x11u) {
        return false;
    }
    uint32_t out_size = (uint32_t)src[1] | ((uint32_t)src[2] << 8) | ((uint32_t)src[3] << 16);
    if (out_size != expected_len || expected_len < 32u || expected_len > 0x4000u || (expected_len & 1u) != 0) {
        return false;
    }
    uint32_t sp = 4u;
    uint32_t dp = 0u;
    while (dp < expected_len) {
        if (sp >= src_len) return false;
        uint8_t flags = src[sp++];
        for (int bit = 7; bit >= 0 && dp < expected_len; --bit) {
            if (((flags >> bit) & 1u) == 0) {
                if (sp >= src_len) return false;
                dst[dp++] = src[sp++];
            } else {
                if (sp + 1u >= src_len) return false;
                uint8_t b0 = src[sp++];
                uint8_t b1 = src[sp++];
                uint32_t ind = b0 >> 4;
                uint32_t len, disp;
                if (ind == 0u) {
                    if (sp >= src_len) return false;
                    uint8_t b2 = src[sp++];
                    len = (((uint32_t)(b0 & 0x0Fu) << 4) | (b1 >> 4)) + 0x11u;
                    disp = (((uint32_t)(b1 & 0x0Fu) << 8) | b2) + 1u;
                } else if (ind == 1u) {
                    if (sp + 1u >= src_len) return false;
                    uint8_t b2 = src[sp++];
                    uint8_t b3 = src[sp++];
                    len = (((uint32_t)(b0 & 0x0Fu) << 12) | ((uint32_t)b1 << 4) | (b2 >> 4)) + 0x111u;
                    disp = (((uint32_t)(b2 & 0x0Fu) << 8) | b3) + 1u;
                } else {
                    len = ind + 1u;
                    disp = (((uint32_t)(b0 & 0x0Fu) << 8) | b1) + 1u;
                }
                if (disp > dp || dp + len > expected_len) {
                    return false;
                }
                for (uint32_t k = 0; k < len; ++k) {
                    dst[dp] = dst[dp - disp];
                    dp++;
                }
            }
        }
    }
    return dp == expected_len;
}

/* ============================================================================
 * Raw RFC 1951 DEFLATE Decompressor with Preset Dictionary (B2ST v6)
 * ============================================================================ */

typedef struct {
    const uint8_t *src;
    uint32_t len;
    uint32_t pos;
    uint32_t bitbuf;
    int bitcnt;
} BitReader;

static bool br_ensure(BitReader *br, int n)
{
    while (br->bitcnt < n) {
        if (br->pos >= br->len) {
            return false;
        }
        br->bitbuf |= ((uint32_t)br->src[br->pos++]) << br->bitcnt;
        br->bitcnt += 8;
    }
    return true;
}

static bool br_read(BitReader *br, int n, uint32_t *out)
{
    if (n == 0) {
        *out = 0;
        return true;
    }
    if (!br_ensure(br, n)) {
        return false;
    }
    *out = br->bitbuf & ((1u << n) - 1u);
    br->bitbuf >>= n;
    br->bitcnt -= n;
    return true;
}

typedef struct {
    uint16_t count[16];
    uint16_t symbol[288];
} HuffTable;

static bool huff_build(HuffTable *t, const uint8_t *lengths, int num_syms)
{
    uint16_t offs[16];
    memset(t->count, 0, sizeof(t->count));
    for (int i = 0; i < num_syms; ++i) {
        if (lengths[i] > 15u) return false;
        t->count[lengths[i]]++;
    }
    if (t->count[0] == num_syms) {
        return true;
    }
    int left = 1;
    for (int len = 1; len <= 15; ++len) {
        left <<= 1;
        left -= t->count[len];
        if (left < 0) return false;
    }
    offs[1] = 0;
    for (int len = 1; len < 15; ++len) {
        offs[len + 1] = (uint16_t)(offs[len] + t->count[len]);
    }
    for (int sym = 0; sym < num_syms; ++sym) {
        uint8_t l = lengths[sym];
        if (l != 0) {
            t->symbol[offs[l]++] = (uint16_t)sym;
        }
    }
    return true;
}

static bool huff_decode(BitReader *br, const HuffTable *t, uint32_t *out_sym)
{
    int code = 0;
    int first = 0;
    int index = 0;
    for (int len = 1; len <= 15; ++len) {
        uint32_t bit = 0;
        if (!br_read(br, 1, &bit)) return false;
        code |= (int)bit;
        int count = t->count[len];
        if (code - count < first) {
            *out_sym = t->symbol[index + (code - first)];
            return true;
        }
        index += count;
        first = (first + count) << 1;
        code <<= 1;
    }
    return false;
}

static bool inflate_raw_dict(const uint8_t *src, uint32_t src_len,
                             uint8_t *dst, uint32_t dst_len,
                             const uint8_t *dict, uint32_t dict_len)
{
    static const uint16_t kLenBase[29] = {
        3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,
        35,43,51,59,67,83,99,115,131,163,195,227,258
    };
    static const uint8_t kLenExtra[29] = {
        0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,
        3,3,3,3,4,4,4,4,5,5,5,5,0
    };
    static const uint16_t kDistBase[30] = {
        1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,
        257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577
    };
    static const uint8_t kDistExtra[30] = {
        0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,
        7,7,8,8,9,9,10,10,11,11,12,12,13,13
    };
    static const uint8_t kClOrder[19] = {
        16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15
    };

    BitReader br = { src, src_len, 0, 0, 0 };
    uint32_t dp = 0;
    uint32_t bfinal = 0;

    do {
        uint32_t btype = 0;
        if (!br_read(&br, 1, &bfinal) || !br_read(&br, 2, &btype)) {
            return false;
        }
        if (btype == 0u) {
            /* Stored block */
            br.bitbuf = 0;
            br.bitcnt = 0;
            if (br.pos + 4u > br.len) return false;
            uint16_t len = rd16(br.src + br.pos);
            uint16_t nlen = rd16(br.src + br.pos + 2u);
            br.pos += 4u;
            if ((uint16_t)(len ^ nlen) != 0xFFFFu) return false;
            if (br.pos + len > br.len || dp + len > dst_len) return false;
            memcpy(dst + dp, br.src + br.pos, len);
            br.pos += len;
            dp += len;
        } else if (btype == 1u || btype == 2u) {
            HuffTable lit_tbl, dist_tbl;
            if (btype == 1u) {
                uint8_t lens[288], dlens[32];
                for (int i = 0; i <= 143; ++i) lens[i] = 8;
                for (int i = 144; i <= 255; ++i) lens[i] = 9;
                for (int i = 256; i <= 279; ++i) lens[i] = 7;
                for (int i = 280; i <= 287; ++i) lens[i] = 8;
                for (int i = 0; i < 32; ++i) dlens[i] = 5;
                huff_build(&lit_tbl, lens, 288);
                huff_build(&dist_tbl, dlens, 32);
            } else {
                uint32_t hlit = 0, hdist = 0, hclen = 0;
                if (!br_read(&br, 5, &hlit) || !br_read(&br, 5, &hdist) || !br_read(&br, 4, &hclen)) {
                    return false;
                }
                hlit += 257u;
                hdist += 1u;
                hclen += 4u;
                if (hlit > 286u || hdist > 30u) return false;
                uint8_t cl_lens[19];
                memset(cl_lens, 0, sizeof(cl_lens));
                for (uint32_t i = 0; i < hclen; ++i) {
                    uint32_t v = 0;
                    if (!br_read(&br, 3, &v)) return false;
                    cl_lens[kClOrder[i]] = (uint8_t)v;
                }
                HuffTable cl_tbl;
                if (!huff_build(&cl_tbl, cl_lens, 19)) return false;
                uint8_t all_lens[288 + 32];
                uint32_t total = hlit + hdist;
                uint32_t idx = 0;
                while (idx < total) {
                    uint32_t sym = 0;
                    if (!huff_decode(&br, &cl_tbl, &sym)) return false;
                    if (sym < 16u) {
                        all_lens[idx++] = (uint8_t)sym;
                    } else {
                        uint32_t rep = 0;
                        uint8_t val = 0;
                        if (sym == 16u) {
                            if (idx == 0 || !br_read(&br, 2, &rep)) return false;
                            rep += 3u;
                            val = all_lens[idx - 1u];
                        } else if (sym == 17u) {
                            if (!br_read(&br, 3, &rep)) return false;
                            rep += 3u;
                        } else if (sym == 18u) {
                            if (!br_read(&br, 7, &rep)) return false;
                            rep += 11u;
                        } else {
                            return false;
                        }
                        if (idx + rep > total) return false;
                        memset(all_lens + idx, val, rep);
                        idx += rep;
                    }
                }
                if (!huff_build(&lit_tbl, all_lens, (int)hlit) ||
                    !huff_build(&dist_tbl, all_lens + hlit, (int)hdist)) {
                    return false;
                }
            }

            for (;;) {
                uint32_t sym = 0;
                if (!huff_decode(&br, &lit_tbl, &sym)) return false;
                if (sym < 256u) {
                    if (dp >= dst_len) return false;
                    dst[dp++] = (uint8_t)sym;
                } else if (sym == 256u) {
                    break;
                } else {
                    if (sym > 285u) return false;
                    uint32_t lidx = sym - 257u;
                    uint32_t lextra = 0;
                    if (!br_read(&br, kLenExtra[lidx], &lextra)) return false;
                    uint32_t length = kLenBase[lidx] + lextra;

                    uint32_t dsym = 0;
                    if (!huff_decode(&br, &dist_tbl, &dsym) || dsym >= 30u) return false;
                    uint32_t dextra = 0;
                    if (!br_read(&br, kDistExtra[dsym], &dextra)) return false;
                    uint32_t dist = kDistBase[dsym] + dextra;

                    if (dp + length > dst_len || dist == 0 || dist > dp + dict_len) {
                        return false;
                    }
                    for (uint32_t k = 0; k < length; ++k) {
                        uint8_t b;
                        if (dist <= dp) {
                            b = dst[dp - dist];
                        } else {
                            b = dict[dict_len - (dist - dp)];
                        }
                        dst[dp++] = b;
                    }
                }
            }
        } else {
            return false;
        }
    } while (bfinal == 0u);

    return dp == dst_len;
}

/* ============================================================================
 * B2ST Header Validation, Timeline Step, & Frame Decode
 * ============================================================================ */

bool bb2_b2st_suppress_z(const void *mc_bank)
{
    if (mc_bank == NULL) return false;
    const uint8_t *p = (const uint8_t *)mc_bank;
    uint16_t num_mc = rd16(p + 0);
    uint16_t magic = rd16(p + 2);
    return num_mc == 1u && (magic == 0xB202u || magic == 0xB203u);
}

bool bb2_b2st_step_and_upload(const void *mc_bank,
                              void *bin,
                              uint16_t fallback_frame_idx,
                              bool load_tcb_busy,
                              uint32_t vram_tex_addr,
                              uint32_t *out_row_bytes,
                              uint32_t *out_height,
                              const uint8_t **out_pixels)
{
    (void)vram_tex_addr;
    if (mc_bank == NULL || bin == NULL || load_tcb_busy) {
        return false;
    }
    const uint8_t *mc = (const uint8_t *)mc_bank;
    if (rd16(mc + 0) != 1u || rd16(mc + 2) != 0xB203u) {
        return false;
    }

    /* Validate MultiCellSpriteBin header (u32 count at +0, u16 width at +4, u16 height at +6) */
    uint8_t *bin_bytes = (uint8_t *)bin;
    uint32_t bin_count = rd32(bin_bytes + 0);
    uint16_t width = rd16(bin_bytes + 4);
    uint16_t height = rd16(bin_bytes + 6);
    if (bin_count != 1u || width < 8u || width > 256u || (width & 7u) != 0 || height < 8u || height > 128u) {
        return false;
    }

    uint8_t *b2st = bin_bytes + 0x40u;
    if (rd32(b2st + 0x00) != 0x54533242u) { /* "B2ST" */
        return false;
    }
    uint16_t version = rd16(b2st + 0x04);
    uint16_t num_frames = rd16(b2st + 0x06);
    uint32_t frame_size = rd32(b2st + 0x08);
    uint32_t total_blob = rd32(b2st + 0x0C);
    int32_t cur_frame = (int32_t)rd32(b2st + 0x10);
    uint32_t work_off = rd32(b2st + 0x14);
    uint32_t tl_count = rd32(b2st + 0x18);
    uint32_t anim_state = rd32(b2st + 0x1C);
    uint32_t tl_off = rd32(b2st + 0x20);

    uint32_t expected_fsz = ((uint32_t)width * (uint32_t)height) / 2u;
    if ((version != 5u && version != 6u) ||
        num_frames == 0 || num_frames > 256u ||
        frame_size != expected_fsz ||
        total_blob > 0x117C0u ||
        (work_off & 3u) != 0 ||
        total_blob != work_off + 0x44u + frame_size ||
        tl_count == 0 || tl_count > 256u ||
        tl_off != ((uint32_t)num_frames + 10u) * 4u) {
        return false;
    }
    uint32_t min_work = tl_off + tl_count * 4u + (version == 6u ? frame_size : 0u);
    if (work_off < min_work) {
        return false;
    }

    /* Step B2ST timeline */
    uint32_t seq_idx, wait_timer;
    const uint8_t *timeline = b2st + tl_off;
    if (anim_state == 0xFFFFFFFFu) {
        seq_idx = 0;
        wait_timer = rd16(timeline + 2u);
        if (wait_timer > 0) wait_timer--;
    } else {
        seq_idx = anim_state >> 16;
        wait_timer = anim_state & 0xFFFFu;
        if (seq_idx >= tl_count) {
            seq_idx = 0;
            wait_timer = rd16(timeline + 2u);
        }
        if (wait_timer == 0) {
            seq_idx = (seq_idx + 1u) % tl_count;
            wait_timer = rd16(timeline + seq_idx * 4u + 2u);
        }
        if (wait_timer > 0) wait_timer--;
    }
    wr32(b2st + 0x1C, (seq_idx << 16) | (wait_timer & 0xFFFFu));

    uint32_t target_frame = rd16(timeline + seq_idx * 4u);
    if (target_frame >= num_frames) {
        target_frame = fallback_frame_idx;
    }
    if (target_frame >= num_frames || (int32_t)target_frame == cur_frame) {
        return false;
    }

    uint32_t f_start = rd32(b2st + 0x24u + target_frame * 4u);
    uint32_t f_end = rd32(b2st + 0x24u + (target_frame + 1u) * 4u);
    if (f_end <= f_start || f_end > work_off) {
        return false;
    }

    uint8_t *decoded = b2st + work_off + 0x44u;
    bool ok;
    if (version == 5u) {
        ok = lz11_decompress(b2st + f_start, f_end - f_start, decoded, frame_size);
    } else {
        const uint8_t *base_dict = b2st + tl_off + tl_count * 4u;
        ok = inflate_raw_dict(b2st + f_start, f_end - f_start, decoded, frame_size, base_dict, frame_size);
    }
    if (!ok) {
        return false;
    }

    wr32(b2st + 0x10, target_frame);
    *out_row_bytes = width / 2u;
    *out_height = height;
    *out_pixels = decoded;
    return true;
}
