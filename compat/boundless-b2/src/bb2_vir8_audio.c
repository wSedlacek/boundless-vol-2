#include "bb2_vir8_audio.h"

#include <string.h>

#if defined(SDK_PORT_3DS)
#include <stdlib.h>
#include "nitro/fs.h"
#include "nitro/os.h"
#include "nitro/snd.h"
#include "nnsys/snd.h"
extern FSFileID NNS_SndArcGetFileID(void);
extern const char *NNSi_SndArcGetFilePath(void);
extern NNSSndStrm *bb2_vir8_get_strm_storage(void);
#endif

/* Adaptive range coder tables (192 bytes: 2 x 96-byte trees). */
static const uint8_t kVir8RcTrees[192] = {
    /* Tree 0 (0x2e24): 16x u32 adapt + 32x u8 balanced 16-symbol tree */
    0x00, 0x10, 0xff, 0x7f, 0x00, 0x10, 0xc0, 0x5d,
    0x00, 0x10, 0x68, 0x42, 0x00, 0x10, 0xc8, 0x32,
    0x00, 0x10, 0x04, 0x29, 0x00, 0x10, 0x60, 0x22,
    0x00, 0x10, 0x58, 0x1b, 0x00, 0x10, 0xa8, 0x16,
    0x00, 0x10, 0x5c, 0x12, 0x00, 0x10, 0x3c, 0x0f,
    0x00, 0x10, 0x80, 0x0c, 0x00, 0x10, 0x8c, 0x0a,
    0x00, 0x10, 0xfc, 0x08, 0x00, 0x10, 0xd0, 0x07,
    0x00, 0x10, 0x08, 0x07, 0x00, 0x00, 0x40, 0x06,
    0, 0, 68, 70, 72, 74, 76, 78, 80, 82, 84, 86, 88, 90, 92, 94,
    96, 98, 100, 102, 104, 106, 108, 110, 112, 114, 116, 118, 120, 122, 124, 126,
    /* Tree 1 (0x2e84): 16x u32 adapt + 32x u8 coefficient tree */
    0x00, 0x10, 0xff, 0x7f, 0x00, 0x10, 0xc0, 0x5d,
    0x00, 0x10, 0x68, 0x42, 0x00, 0x10, 0xc8, 0x32,
    0x00, 0x10, 0x04, 0x29, 0x00, 0x10, 0x60, 0x22,
    0x00, 0x10, 0x58, 0x1b, 0x00, 0x10, 0xa8, 0x16,
    0x00, 0x10, 0x5c, 0x12, 0x00, 0x10, 0x3c, 0x0f,
    0x00, 0x10, 0x80, 0x0c, 0x00, 0x10, 0x8c, 0x0a,
    0x00, 0x10, 0xfc, 0x08, 0x00, 0x10, 0xd0, 0x07,
    0x00, 0x10, 0x08, 0x07, 0x00, 0x00, 0x40, 0x06,
    0, 0, 96, 68, 74, 70, 98, 72, 112, 126, 100, 76, 102, 78, 104, 80,
    106, 82, 108, 110, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
};

static const uint16_t kVir8WinModes[16] = {
    0x0000u, 0x0008u, 0x0019u, 0x0091u, 0x012au, 0x01a2u, 0x02a1u, 0x0a21u,
    0x123bu, 0x12b3u, 0x13b2u, 0x1b32u, 0x23b1u, 0x2b31u, 0x3b21u, 0xb321u,
};

static const uint8_t kVir8HistCtx[29] = {
    0, 1, 2, 2, 3, 4, 5, 5, 6, 6, 6, 6, 7, 7, 7, 7,
    8, 8, 8, 8, 8, 8, 8, 8, 9, 9, 9, 9, 9,
};

static const uint8_t kVir8PrevCtx[22] = {
    0, 1, 1, 1, 2, 2, 3, 3, 4, 4, 4, 5, 5, 5, 5, 6, 6, 6, 6, 6, 6, 6,
};

static const uint8_t kVir8MagGrp[8] = {
    0, 0, 1, 2, 3, 4, 4, 4,
};

static inline uint32_t rd_u32_le(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static inline void wr_u16_le(uint8_t *p, uint16_t v) {
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
}

static inline void wr_u32_le(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
    p[2] = (uint8_t)((v >> 16) & 0xFFu);
    p[3] = (uint8_t)((v >> 24) & 0xFFu);
}

static inline int32_t smulwb(int32_t a, uint32_t b) {
    return (int32_t)(((int64_t)a * (int16_t)(b & 0xFFFFu)) >> 16);
}

static inline int32_t smulwt(int32_t a, uint32_t b) {
    return (int32_t)(((int64_t)a * (int16_t)(b >> 16)) >> 16);
}

static inline int32_t smulwb_s16(int32_t a, int16_t b) {
    return (int32_t)(((int64_t)a * (int32_t)b) >> 16);
}

static inline int16_t clamp_s16(int32_t v) {
    if (v > 32767) return 32767;
    if (v < -32768) return -32768;
    return (int16_t)v;
}

static inline int16_t round_shift12_s16(int32_t v) {
    v += 2048;
    if ((v >> 27) != (v >> 31)) {
        return (int16_t)((v >> 31) ^ 0x7FFF);
    }
    return (int16_t)(v >> 12);
}

static inline uint32_t clz32(uint32_t x) {
#if defined(__GNUC__) || defined(__clang__)
    return x ? (uint32_t)__builtin_clz(x) : 32u;
#else
    uint32_t n = 32u;
    while (x) {
        x >>= 1;
        n--;
    }
    return n;
#endif
}

bool bb2_vir8_parse_header(const uint8_t *hdr_bytes, size_t len, Bb2Vir8Header *out_hdr) {
    if (hdr_bytes == NULL || len < BB2_VIR8_HEADER_SIZE || out_hdr == NULL) {
        return false;
    }
    uint32_t magic = rd_u32_le(hdr_bytes);
    if (magic != BB2_VIR8_MAGIC) {
        return false;
    }
    out_hdr->magic = magic;
    out_hdr->data_off = rd_u32_le(hdr_bytes + 4);
    out_hdr->total_frames = rd_u32_le(hdr_bytes + 8);
    out_hdr->loop_frame = rd_u32_le(hdr_bytes + 12);
    out_hdr->loop_off = rd_u32_le(hdr_bytes + 16);
    out_hdr->stream_len = rd_u32_le(hdr_bytes + 20);
    out_hdr->reserved0 = rd_u32_le(hdr_bytes + 24);
    out_hdr->scratch_off = rd_u32_le(hdr_bytes + 28);
    out_hdr->rate_hint = rd_u32_le(hdr_bytes + 32);
    out_hdr->buf0_off = rd_u32_le(hdr_bytes + 36);
    out_hdr->buf1_off = rd_u32_le(hdr_bytes + 40);
    out_hdr->swar_size = rd_u32_le(hdr_bytes + 44);
    return out_hdr->total_frames > 0u && out_hdr->stream_len >= 4u &&
           out_hdr->loop_frame < out_hdr->total_frames &&
           out_hdr->loop_off < out_hdr->stream_len;
}

static void vir8_init_tables(Bb2Vir8Decoder *dec) {
    if (dec->tables_ready) {
        return;
    }
    int32_t c = 0x40000000;
    int32_t s = 0;
    const int32_t cos_d = 0x3FFFFFB1;
    const int32_t sin_d = 0x0006487F;
    for (int i = 0; i <= 2048; ++i) {
        int32_t vc = (c + 0x4000) >> 15;
        if (vc > 32767) vc = 32767;
        dec->sin_cos[i] = (int16_t)vc;
        int32_t vs = (s + 0x4000) >> 15;
        if (vs > 32767) vs = 32767;
        dec->sin_cos[4096 - i] = (int16_t)vs;
        int32_t nc = (int32_t)(((int64_t)c * cos_d) >> 30) - (int32_t)(((int64_t)s * sin_d) >> 30);
        int32_t ns = (int32_t)(((int64_t)s * cos_d) >> 30) + (int32_t)(((int64_t)c * sin_d) >> 30);
        c = nc;
        s = ns;
    }

    for (int k = 0; k < 256; ++k) {
        int base_ang = k * 16;
        for (int m = 1; m <= 3; ++m) {
            int ang = base_ang * m;
            int16_t re, im;
            if (ang <= 4096) {
                re = dec->sin_cos[ang];
                im = dec->sin_cos[4096 - ang];
            } else if (ang <= 8192) {
                re = (int16_t)(-dec->sin_cos[8192 - ang]);
                im = dec->sin_cos[ang - 4096];
            } else {
                re = (int16_t)(-dec->sin_cos[ang - 8192]);
                im = (int16_t)(-dec->sin_cos[12288 - ang]);
            }
            int slot = (m == 3) ? 2 : (2 - m);
            dec->twiddle_r4[k * 3 + slot] = (uint32_t)(uint16_t)re | ((uint32_t)(uint16_t)im << 16);
        }
    }

    for (int i = 0; i < 1024; ++i) {
        int16_t re = dec->sin_cos[4 * i + 1];
        int16_t im = dec->sin_cos[4095 - 4 * i];
        dec->pre_post_2048[i] = (uint32_t)(uint16_t)re | ((uint32_t)(uint16_t)im << 16);
    }

    for (int i = 0; i < 256; ++i) {
        uint8_t r = 0;
        for (int b = 0; b < 8; ++b) {
            r |= (uint8_t)(((i >> b) & 1) << (7 - b));
        }
        dec->bitrev8[i] = r;
    }

    int pair_idx = 0;
    for (int i = 0; i < 1024; ++i) {
        int rev = (((int)dec->bitrev8[i & 255] << 8) | (int)dec->bitrev8[i >> 8]) >> 6;
        if (i < rev) {
            dec->bitrev_pairs[pair_idx++] = (uint32_t)(i * 8) | ((uint32_t)(rev * 8) << 16);
        }
    }
    dec->tables_ready = true;
}

static void vir8_reset_imdct_state(Bb2Vir8Decoder *dec) {
    memset(dec->overlap, 0, sizeof(dec->overlap));
    dec->prev_win_len = 0;
    dec->rng_state = 0x0012D687u;
    dec->mono_mode = 1;
}

static void vir8_reset_rc(Bb2Vir8Decoder *dec) {
    for (size_t i = 0; i < sizeof(dec->models) / sizeof(dec->models[0]); ++i) {
        dec->models[i] = 0x0800u;
    }
    memset(dec->hist, 0, sizeof(dec->hist));
    dec->noise_ctx = 0;
    dec->rc_range = 0xFFFFFFFFu;
    uint32_t code = 0u;
    for (int i = 0; i < 4; ++i) {
        uint8_t b = (dec->stream_pos < dec->stream_size) ? dec->stream[dec->stream_pos++] : 0u;
        code = (code << 8) | b;
    }
    dec->rc_code = code;
}

static inline uint8_t rc_read_byte(Bb2Vir8Decoder *dec) {
    return (dec->stream_pos < dec->stream_size) ? dec->stream[dec->stream_pos++] : 0u;
}

static inline void rc_write_nibble(Bb2Vir8Decoder *dec, uint32_t nib) {
    int32_t p = dec->nib_write_pos++;
    if ((uint32_t)(p >> 1) < sizeof(dec->nib_buf)) {
        if (p & 1) {
            dec->nib_buf[p >> 1] = (uint8_t)(dec->nib_buf[p >> 1] | ((nib & 0xFu) << 4));
        } else {
            dec->nib_buf[p >> 1] = (uint8_t)(nib & 0xFu);
        }
    }
}

static uint32_t rc_decode_tree(Bb2Vir8Decoder *dec, uint16_t *ctx_a, uint16_t *ctx_b, const uint8_t *tree_tbl) {
    uint32_t range = dec->rc_range;
    uint32_t code = dec->rc_code;
    uint32_t node = 0x42u;
    for (;;) {
        uint32_t idx = (node - 0x40u) >> 1;
        uint32_t a = ctx_a[idx];
        uint32_t b = ctx_b[idx];
        uint32_t pa = a & 0x0FFFu;
        uint32_t pb = b & 0x0FFFu;
        uint32_t mid = (range >> 13) * (pa + pb);
        uint32_t ada = rd_u32_le(tree_tbl + ((a >> 12) << 2));
        uint32_t adb = rd_u32_le(tree_tbl + ((b >> 12) << 2));
        int32_t ta, tb;
        int bit0 = (code < mid);
        if (bit0) {
            range = mid;
            ta = (int32_t)(4096u - pa);
            tb = (int32_t)(4096u - pb);
        } else {
            code -= mid;
            range -= mid;
            ta = -(int32_t)pa;
            tb = -(int32_t)pb;
        }
        int32_t da = ((int32_t)(int16_t)(ada >> 16) * ta + 0x8000) >> 16;
        int32_t db = ((int32_t)(int16_t)(adb >> 16) * tb + 0x8000) >> 16;
        ctx_a[idx] = (uint16_t)(a + (ada & 0xFFFFu) + (uint32_t)da);
        ctx_b[idx] = (uint16_t)(b + (adb & 0xFFFFu) + (uint32_t)db);
        if (bit0) {
            node += 1u;
        }
        node = tree_tbl[node];
        while (range < 0x01000000u) {
            range <<= 8;
            code = (code << 8) | rc_read_byte(dec);
        }
        if (node >= 0x60u) {
            dec->rc_range = range;
            dec->rc_code = code;
            return (node - 0x60u) >> 1;
        }
    }
}

static inline uint32_t rc_decode_raw(Bb2Vir8Decoder *dec, uint32_t ctx_a_id, uint32_t ctx_b_id) {
    uint32_t sym = rc_decode_tree(dec, &dec->models[ctx_a_id * 16u], &dec->models[ctx_b_id * 16u], kVir8RcTrees);
    rc_write_nibble(dec, sym);
    return sym;
}

static uint32_t rc_decode_coeff(Bb2Vir8Decoder *dec, uint32_t ctx_a_id, uint32_t ctx_b_id) {
    uint32_t sym = rc_decode_tree(dec, &dec->models[ctx_a_id * 16u], &dec->models[ctx_b_id * 16u], kVir8RcTrees + 96);
    if (sym >= 2u && sym <= 7u) {
        uint32_t half = dec->rc_range >> 1;
        uint32_t code = dec->rc_code;
        int neg = (code >= half);
        if (neg) {
            code -= half;
        }
        uint32_t range = half;
        while (range < 0x01000000u) {
            range <<= 8;
            code = (code << 8) | rc_read_byte(dec);
        }
        dec->rc_range = range;
        dec->rc_code = code;
        if (neg) {
            sym = 16u - sym;
        }
    }
    rc_write_nibble(dec, sym);
    return sym;
}

static void vir8_rc_decode_channel(Bb2Vir8Decoder *dec, int ch) {
    uint8_t *hist = dec->hist[ch];
    if (ch == 0) {
        dec->nib_write_pos = 0;
        uint32_t s0 = rc_decode_raw(dec, 350u, 714u);
        if (s0 & 8u) {
            uint32_t s1 = rc_decode_raw(dec, 351u, 715u);
            dec->mode_byte = (int32_t)(s0 | (s1 << 4));
        } else {
            dec->mode_byte = (int32_t)(s0 | 16u);
        }
    }

    int32_t mode_nib = (int32_t)kVir8WinModes[(dec->mode_byte >> 4) & 15];
    do {
        uint32_t exp = rc_decode_raw(dec, 352u + (uint32_t)ch, 716u + (uint32_t)ch);
        if (exp == 14u) {
            exp = 14u + rc_decode_raw(dec, 354u, 718u);
        }
        if (exp == 29u) {
            memset(hist + 1, 0, 2048);
            mode_nib >>= 4;
            continue;
        }

        uint32_t shift = (uint32_t)(mode_nib & 7);
        int32_t step = 1 << shift;
        int32_t pos = 0;
        int32_t zero_run = 0;
        int32_t prev_abs = 0;
        int32_t prev2_abs = 0;
        uint32_t prev_hist = 0u;

        while (pos < 2048) {
            uint32_t h0 = hist[pos + 1];
            uint32_t h1 = hist[pos + 2];
            uint32_t hsum = h1 + (h0 << 1) + prev_hist;
            if (pos <= 2045) {
                hsum += hist[pos + 3];
            }
            if (hsum > 28u) hsum = 28u;
            uint32_t ctx_h = kVir8HistCtx[hsum];

            int32_t band = pos >> 2;
            if (band > 3) {
                uint32_t z = clz32((uint32_t)band);
                band = (int32_t)(((31u - z) << 1) + (((uint32_t)band >> (30u - z)) & 1u));
            }

            uint32_t ip;
            if (zero_run == 0) {
                ip = kVir8PrevCtx[prev2_abs + (prev_abs << 1)];
            } else if (zero_run < 9) {
                ip = 7u;
            } else if (zero_run <= 24) {
                ip = 8u;
            } else {
                ip = 9u;
            }

            uint32_t eg;
            if (exp <= 2u) {
                eg = 0u;
            } else if (exp > 13u) {
                eg = 300u;
            } else {
                eg = ((exp - 2u) >> 1) * 50u;
            }

            uint32_t band_grp = 0u;
            if (band > 3) {
                if (band <= 8) band_grp = 0u;
                else if (band <= 11) band_grp = 10u;
                else if (band <= 13) band_grp = 20u;
                else if (band <= 15) band_grp = 30u;
                else band_grp = 40u;
            }
            uint32_t ctx_a = eg + band_grp + ip;

            uint32_t ctx_b;
            if (zero_run == 0) {
                uint32_t bo = 3u + 5u * kVir8MagGrp[prev_abs] + kVir8MagGrp[prev2_abs];
                ctx_b = 434u + ctx_h + bo * 10u;
            } else {
                uint32_t bo = (zero_run <= 2) ? 0u : ((zero_run <= 8) ? 10u : 20u);
                ctx_b = 434u + ctx_h + bo;
            }

            uint32_t sym = rc_decode_coeff(dec, ctx_a, ctx_b);
            if (sym == 0u) {
                uint32_t c = 0u;
                uint32_t zctx;
                for (;;) {
                    uint8_t hv = hist[pos + (int32_t)(c << shift) + 1];
                    if (hv != 0u) {
                        zctx = 360u + c;
                        break;
                    }
                    if (c == 15u) {
                        zctx = 376u;
                        break;
                    }
                    c++;
                    if (pos + (int32_t)(c << shift) >= 2048) {
                        zctx = 360u + c;
                        break;
                    }
                }
                int32_t n = (int32_t)rc_decode_raw(dec, zctx, 724u + (uint32_t)band) + 1;
                zero_run = n;
                int32_t span = n << shift;
                prev_hist = hist[pos + span];
                if (span > 0) {
                    int32_t end = pos + span;
                    if (end > 2048) end = 2048;
                    memset(hist + pos + 1, 0, (size_t)(end - pos));
                }
                pos += span;
                prev_abs = 0;
                prev2_abs = 0;
            } else if (sym == 1u) {
                uint32_t hi = rc_decode_raw(dec, 355u, 719u);
                uint32_t lo = rc_decode_raw(dec, 356u, 720u);
                zero_run = (int32_t)((hi << 4) | lo) + 33;
                int32_t span = zero_run << shift;
                prev_hist = (pos + span < 2052) ? hist[pos + span] : 0u;
                if (span > 0) {
                    int32_t end = pos + span;
                    if (end > 2048) end = 2048;
                    memset(hist + pos + 1, 0, (size_t)(end - pos));
                }
                pos += span;
                prev_abs = 0;
                prev2_abs = 0;
            } else if (sym == 8u) {
                uint32_t hi = rc_decode_raw(dec, 357u, 744u + (uint32_t)band);
                uint32_t lo = rc_decode_raw(dec, 358u, 721u);
                uint32_t lvl = rc_decode_raw(dec, 380u + (uint32_t)(dec->noise_ctx >> 1), 722u);
                dec->noise_ctx = (int32_t)lvl;
                int32_t cnt = (int32_t)((((hi << 4) | lo) << 1) | (lvl & 1u)) + 16;
                int32_t span = cnt << shift;
                prev_hist = (pos + span < 2052) ? hist[pos + span] : 0u;
                if (span > 0) {
                    int32_t end = pos + span;
                    if (end > 2048) end = 2048;
                    memset(hist + pos + 1, 1, (size_t)(end - pos));
                }
                pos += span;
                prev_abs = 1;
                prev2_abs = 1;
                zero_run = 0;
            } else if (sym == 15u) {
                uint32_t ce = (exp < 31u) ? exp : 31u;
                uint32_t ne = rc_decode_raw(dec, 390u + ce, 723u);
                if (ne == 14u) {
                    exp = 14u + rc_decode_raw(dec, 354u, 718u);
                    if (exp == 29u) {
                        if (pos < 2048) {
                            memset(hist + pos + 1, 0, (size_t)(2048 - pos));
                        }
                        break;
                    }
                } else if (ne == 15u) {
                    (void)rc_decode_raw(dec, 430u, 762u);
                    (void)rc_decode_raw(dec, 431u, 763u);
                    (void)rc_decode_raw(dec, 432u, 763u);
                    if (pos < 2048) {
                        memset(hist + pos + 1, 1, (size_t)(2048 - pos));
                    }
                    break;
                } else {
                    exp = ne;
                }
            } else {
                uint32_t mag = (sym > 7u) ? (16u - sym) : sym;
                prev_hist = hist[pos + step];
                int32_t end = pos + step;
                if (end > 2048) end = 2048;
                memset(hist + pos + 1, (int)mag, (size_t)(end - pos));
                prev2_abs = prev_abs;
                prev_abs = (int32_t)mag;
                zero_run = 0;
                pos += step;
            }
        }
        mode_nib >>= 4;
    } while (mode_nib != 0);
}

static inline int32_t nib_read(Bb2Vir8Decoder *dec) {
    int32_t p = dec->nib_read_pos++;
    uint8_t b = dec->nib_buf[p >> 1];
    return (p & 1) ? (int32_t)(b >> 4) : (int32_t)(b & 0xFu);
}

static int32_t nib_read_exp(Bb2Vir8Decoder *dec) {
    int32_t n = nib_read(dec);
    if (n == 15) return -2;
    if (n != 14) return n;
    int32_t n2 = nib_read(dec);
    if (n2 == 15) return -1;
    return n2 + 14;
}

static void vir8_unpack_frame_header(Bb2Vir8Decoder *dec) {
    dec->nib_read_pos = 1;
    uint8_t b0 = dec->nib_buf[0];
    int32_t m = b0 & 0x0F;
    if (b0 & 0x08u) {
        dec->nib_read_pos = 2;
        m = b0;
    } else {
        m |= 16;
    }
    dec->mode_byte = m;
}

static void vir8_unpack_channel(Bb2Vir8Decoder *dec) {
    dec->active_mask = 0u;
    uint32_t bit = 1u;
    int32_t mode_nib = (int32_t)kVir8WinModes[(dec->mode_byte >> 4) & 15];
    int32_t *dst = dec->coeffs;
    uint32_t rng = dec->rng_state;

    do {
        int32_t exp = nib_read_exp(dec);
        int32_t n = 2048 >> (mode_nib & 7);
        int32_t *end = dst + n;
        if (exp >= 0) {
            int32_t *p = dst;
            int valid = 1;
            while (p < end) {
                int32_t nib = nib_read(dec);
                if (nib == 0) {
                    int32_t cnt = nib_read(dec) + 1;
                    if (cnt > (int32_t)(end - p)) {
                        valid = 0;
                        break;
                    }
                    memset(p, 0, (size_t)cnt * sizeof(int32_t));
                    p += cnt;
                } else if (nib == 1) {
                    int32_t hi = nib_read(dec);
                    int32_t lo = nib_read(dec);
                    int32_t cnt = ((hi << 4) | lo) + 33;
                    if (cnt > (int32_t)(end - p)) {
                        valid = 0;
                        break;
                    }
                    memset(p, 0, (size_t)cnt * sizeof(int32_t));
                    p += cnt;
                } else if (nib == 8) {
                    int32_t hi = nib_read(dec);
                    int32_t lo = nib_read(dec);
                    int32_t lvl = nib_read(dec);
                    int32_t cnt = ((((hi << 4) | lo) << 1) | (lvl & 1)) + 16;
                    if (cnt > (int32_t)(end - p)) {
                        valid = 0;
                        break;
                    }
                    int32_t a = (lvl >> 1) + 1;
                    int32_t amp = a * a;
                    if (exp <= 22) amp <<= (22 - exp);
                    else amp >>= (exp - 22);
                    amp >>= 2;
                    for (int32_t i = 0; i < cnt; ++i) {
                        rng = rng * 1664525u + 1013904223u;
                        *p++ = ((int32_t)rng >= 0) ? amp : -amp;
                    }
                } else if (nib == 15) {
                    int32_t ne = nib_read_exp(dec);
                    if (ne >= 0) {
                        exp = ne;
                    } else if (ne == -1) {
                        while (p < end) *p++ = 0;
                        break;
                    } else {
                        /* Decaying noise tail to end of sub-window */
                        int32_t a = nib_read(dec) + 1;
                        int32_t b = nib_read(dec);
                        int32_t c = nib_read(dec);
                        int32_t amp = a * a;
                        if (exp <= 22) amp <<= (22 - exp);
                        else amp >>= (exp - 22);
                        amp >>= 4;
                        int32_t d = (b << 4) | c;
                        int32_t decay = d * d;
                        while (p < end) {
                            rng = rng * 1664525u + 1013904223u;
                            *p++ = ((int32_t)rng >= 0) ? amp : -amp;
                            amp -= (int32_t)(((int64_t)amp * decay) >> 19);
                        }
                        break;
                    }
                } else {
                    int32_t v = nib ^ 8;
                    int32_t d = v - 8;
                    int32_t q = (d >= 0) ? (d * d) : ((8 - v) * d);
                    if (exp <= 22) q <<= (22 - exp);
                    else q >>= (exp - 22);
                    *p++ = q;
                }
            }
            if (valid) {
                dec->rng_state = rng;
                dec->active_mask |= bit;
            }
        }
        dst = end;
        mode_nib >>= 4;
        bit <<= 1;
    } while (mode_nib != 0);
}

static void vir8_fft_r4_pass(int32_t *x, int32_t quarter_bytes, const uint32_t *tw, int32_t tw_step_bytes) {
    int32_t q = quarter_bytes >> 2; /* int32 stride */
    int32_t tw_step = tw_step_bytes >> 2;
    for (int32_t i = 0; i < q; i += 2) {
        int32_t r4 = x[i + 0];
        int32_t r5 = x[i + 1];
        int32_t r6 = x[i + q + 0];
        int32_t r7 = x[i + q + 1];
        int32_t r8 = x[i + 2 * q + 0];
        int32_t r9 = x[i + 2 * q + 1];
        int32_t sl = x[i + 3 * q + 0];
        int32_t fp = x[i + 3 * q + 1];

        int32_t t4 = r4 + r8;
        int32_t t8 = r4 - r8;
        int32_t t5 = r5 + r9;
        int32_t t9 = r5 - r9;
        int32_t t6 = r6 + sl;
        int32_t tsl = r6 - sl;
        int32_t t7 = r7 + fp;
        int32_t tfp = r7 - fp;

        x[i + 0] = t4 + t6;
        x[i + 1] = t5 + t7;

        int32_t a6 = t4 - t6;
        int32_t a7 = t5 - t7;
        int32_t a8 = t8 + tfp;
        int32_t afp = t8 - tfp;
        int32_t a9 = t9 - tsl;
        int32_t asl = t9 + tsl;

        uint32_t w0 = tw[0];
        x[i + q + 0] = (smulwb(a6, w0) + smulwt(a7, w0)) << 1;
        x[i + q + 1] = (smulwb(a7, w0) - smulwt(a6, w0)) << 1;

        uint32_t w1 = tw[1];
        x[i + 2 * q + 0] = (smulwb(a8, w1) + smulwt(a9, w1)) << 1;
        x[i + 2 * q + 1] = (smulwb(a9, w1) - smulwt(a8, w1)) << 1;

        uint32_t w2 = tw[2];
        x[i + 3 * q + 0] = (smulwb(afp, w2) + smulwt(asl, w2)) << 1;
        x[i + 3 * q + 1] = (smulwb(asl, w2) - smulwt(afp, w2)) << 1;

        tw += tw_step;
    }
}

static void vir8_imdct_channel(Bb2Vir8Decoder *dec, int ch, int16_t *out_pcm) {
    int32_t tmp_fft[2048];
    int32_t tmp_win[2048];
    int32_t *ov = dec->overlap[ch];
    int32_t mode_nib = (int32_t)kVir8WinModes[(dec->mode_byte >> 4) & 15];
    uint32_t mask = dec->active_mask;
    int32_t prev_len = dec->prev_win_len;

    if (ch != 0) {
        if (dec->mono_mode != 0 && mask == 0u) {
            int32_t last_nib = mode_nib;
            while (mode_nib >> 4) {
                mode_nib >>= 4;
                last_nib = mode_nib;
            }
            dec->prev_win_len = 2048 >> (last_nib & 7);
            dec->mono_mode = 2;
            return;
        }
        dec->mono_mode = (mode_nib == 8 && mask == 0u) ? 1 : 0;
    }

    const int32_t *src = dec->coeffs;
    int16_t *pcm_cur = out_pcm;
    int32_t cur_len = 2048;

    do {
        cur_len = 2048 >> (mode_nib & 7);
        int32_t next_win;
        if (mode_nib & 8) {
            next_win = cur_len >> (dec->mode_byte & 7);
        } else {
            next_win = cur_len;
        }
        int32_t win_len = (prev_len < next_win) ? prev_len : next_win;
        int32_t half = cur_len >> 1;

        if ((mask & 1u) == 0u) {
            memset(tmp_fft, 0, (size_t)cur_len * sizeof(int32_t));
            if (cur_len == 2048) {
                goto long_overlap_out;
            }
            goto short_overlap_out;
        }

        if (cur_len == 2048) {
            for (int i = 0; i < 1024; ++i) {
                uint32_t w = dec->pre_post_2048[i];
                int32_t x0 = src[2 * i];
                int32_t x1 = src[2047 - 2 * i];
                tmp_fft[2 * i + 0] = (smulwb(x0, w) + smulwt(x1, w)) << 1;
                tmp_fft[2 * i + 1] = (smulwb(x1, w) - smulwt(x0, w)) << 1;
            }
        } else {
            int32_t stride = 2048 / cur_len;
            for (int i = 0; i < half; ++i) {
                int16_t c0 = dec->sin_cos[stride + i * stride * 4];
                int16_t s0 = dec->sin_cos[4096 - stride - i * stride * 4];
                int32_t x0 = src[2 * i];
                int32_t x1 = src[cur_len - 1 - 2 * i];
                tmp_fft[2 * i + 0] = (smulwb_s16(x0, c0) + smulwb_s16(x1, s0)) << 1;
                tmp_fft[2 * i + 1] = (smulwb_s16(x1, c0) - smulwb_s16(x0, s0)) << 1;
            }
        }

        /* Radix-4 FFT passes on `half` complex elements (= cur_len / 2) */
        {
            int32_t n_cplx = half;
            int32_t tw_scale = 1024 / n_cplx;
            int32_t stage = n_cplx;
            while (stage > 4) {
                int32_t q = stage >> 2;
                for (int32_t blk = 0; blk < n_cplx; blk += stage) {
                    vir8_fft_r4_pass(&tmp_fft[blk * 2], q * 8, dec->twiddle_r4, tw_scale * 12);
                }
                stage = q;
                tw_scale <<= 2;
            }
            if (stage == 4) {
                for (int32_t blk = 0; blk < n_cplx; blk += 4) {
                    int32_t *p = &tmp_fft[blk * 2];
                    int32_t r1 = p[0], r2 = p[1], r0 = p[2], r8 = p[3];
                    int32_t ip = p[4], r7 = p[5], r6 = p[6], r5 = p[7];
                    int32_t a0 = r1 + ip, a1 = r1 - ip;
                    int32_t b0 = r2 + r7, b1 = r2 - r7;
                    int32_t c0 = r0 + r6, c1 = r0 - r6;
                    int32_t d0 = r8 + r5, d1 = r8 - r5;
                    p[0] = a0 + c0;
                    p[1] = b0 + d0;
                    p[2] = a0 - c0;
                    p[3] = b0 - d0;
                    p[4] = a1 + d1;
                    p[5] = b1 - c1;
                    p[6] = a1 - d1;
                    p[7] = b1 + c1;
                }
            } else {
                for (int32_t blk = 0; blk < n_cplx; blk += 2) {
                    int32_t *p = &tmp_fft[blk * 2];
                    int32_t a0 = p[0], a1 = p[1], b0 = p[2], b1 = p[3];
                    p[0] = a0 + b0;
                    p[1] = a1 + b1;
                    p[2] = a0 - b0;
                    p[3] = a1 - b1;
                }
            }

            if (cur_len == 2048) {
                for (int i = 0; i < 496; ++i) {
                    uint32_t pair = dec->bitrev_pairs[i];
                    uint32_t o0 = (pair & 0xFFFFu) >> 2;
                    uint32_t o1 = (pair >> 16) >> 2;
                    int32_t t0 = tmp_fft[o0], t1 = tmp_fft[o0 + 1];
                    tmp_fft[o0] = tmp_fft[o1];
                    tmp_fft[o0 + 1] = tmp_fft[o1 + 1];
                    tmp_fft[o1] = t0;
                    tmp_fft[o1 + 1] = t1;
                }
                for (int i = 0; i < 512; ++i) {
                    int32_t r1 = tmp_fft[2 * i + 0];
                    int32_t r6 = tmp_fft[2 * i + 1];
                    uint32_t w0 = dec->pre_post_2048[i];
                    int32_t ip = (smulwt(r1, w0) - smulwb(r6, w0)) << 1;
                    int32_t y0 = (smulwb(r1, w0) + smulwt(r6, w0)) << 1;

                    int32_t j = 1023 - i;
                    int32_t r2 = tmp_fft[2 * j + 0];
                    int32_t r4 = tmp_fft[2 * j + 1];
                    uint32_t w1 = dec->pre_post_2048[j];
                    int32_t y1 = (smulwt(r2, w1) - smulwb(r4, w1)) << 1;
                    int32_t y2 = (smulwb(r2, w1) + smulwt(r4, w1)) << 1;

                    tmp_fft[2 * i + 0] = y0;
                    tmp_fft[2 * i + 1] = y1;
                    tmp_fft[2 * j + 0] = y2;
                    tmp_fft[2 * j + 1] = ip;
                }
            } else {
                uint32_t rshift = clz32((uint32_t)n_cplx) - 15u;
                for (int32_t i = 0; i < n_cplx; ++i) {
                    int32_t rev = (((int32_t)dec->bitrev8[i & 255] << 8) | (int32_t)dec->bitrev8[i >> 8]) >> rshift;
                    if (rev > i) {
                        int32_t t0 = tmp_fft[2 * i], t1 = tmp_fft[2 * i + 1];
                        tmp_fft[2 * i] = tmp_fft[2 * rev];
                        tmp_fft[2 * i + 1] = tmp_fft[2 * rev + 1];
                        tmp_fft[2 * rev] = t0;
                        tmp_fft[2 * rev + 1] = t1;
                    }
                }
                int32_t stride = 2048 / cur_len;
                for (int32_t i = 0; i < (n_cplx >> 1); ++i) {
                    int32_t j = n_cplx - 1 - i;
                    int16_t c0 = dec->sin_cos[stride + i * stride * 4];
                    int16_t s0 = dec->sin_cos[4096 - stride - i * stride * 4];
                    int16_t c1 = dec->sin_cos[stride + j * stride * 4];
                    int16_t s1 = dec->sin_cos[4096 - stride - j * stride * 4];

                    int32_t r3 = tmp_fft[2 * i + 0];
                    int32_t ip = tmp_fft[2 * i + 1];
                    int32_t y0 = (smulwb_s16(r3, c0) + smulwb_s16(ip, s0)) << 1;
                    int32_t y3 = (smulwb_s16(r3, s0) - smulwb_s16(ip, c0)) << 1;

                    int32_t r2 = tmp_fft[2 * j + 0];
                    int32_t r4 = tmp_fft[2 * j + 1];
                    int32_t y2 = (smulwb_s16(r2, c1) + smulwb_s16(r4, s1)) << 1;
                    int32_t y1 = (smulwb_s16(r2, s1) - smulwb_s16(r4, c1)) << 1;

                    tmp_fft[2 * i + 0] = y0;
                    tmp_fft[2 * i + 1] = y1;
                    tmp_fft[2 * j + 0] = y2;
                    tmp_fft[2 * j + 1] = y3;
                }
            }
        }

        if (cur_len == 2048) {
        long_overlap_out: {
            int32_t flat = (2048 - win_len) >> 1;
            int16_t *p_lo = pcm_cur;
            int16_t *p_hi = pcm_cur + 2048;
            const int32_t *ov_end = ov + 1024;
            const int32_t *ft_mid = tmp_fft + 1024;

            for (int32_t i = 0; i < flat; ++i) {
                *p_lo++ = round_shift12_s16(*--ov_end);
                *--p_hi = round_shift12_s16(*ft_mid++);
            }
            if (win_len > 0) {
                int32_t wstride = 2048 / win_len;
                int32_t whalf = win_len >> 1;
                const int16_t *wc = &dec->sin_cos[wstride];
                const int16_t *ws = &dec->sin_cos[4096 - wstride];
                for (int32_t i = 0; i < whalf; ++i) {
                    int32_t a = *--ov_end;
                    int32_t b = *ft_mid++;
                    int16_t cv = wc[i * wstride * 2];
                    int16_t sv = ws[-i * wstride * 2];
                    int32_t lo = (smulwb_s16(a, cv) - smulwb_s16(b, sv)) << 1;
                    int32_t hi = (smulwb_s16(a, sv) + smulwb_s16(b, cv)) << 1;
                    *p_lo++ = round_shift12_s16(lo);
                    *--p_hi = round_shift12_s16(hi);
                }
            }
            memcpy(ov, tmp_fft, 1024 * sizeof(int32_t));
            pcm_cur += 2048;
            prev_len = 2048;
            break;
        }
        }

    short_overlap_out: {
        int32_t flat = (cur_len - win_len) >> 1;
        int32_t *w_lo = tmp_win;
        int32_t *w_hi = tmp_win + cur_len;
        const int32_t *ov_cur = ov + half;
        const int32_t *ft_cur = tmp_fft + half;

        for (int32_t i = 0; i < flat; ++i) {
            *w_lo++ = *--ov_cur;
            *--w_hi = *ft_cur++;
        }
        if (win_len > 0) {
            int32_t wstride = 2048 / win_len;
            int32_t whalf = win_len >> 1;
            const int16_t *wc = &dec->sin_cos[wstride];
            const int16_t *ws = &dec->sin_cos[4096 - wstride];
            for (int32_t i = 0; i < whalf; ++i) {
                int32_t a = *--ov_cur;
                int32_t b = *ft_cur++;
                int16_t cv = wc[i * wstride * 2];
                int16_t sv = ws[-i * wstride * 2];
                *w_lo++ = (smulwb_s16(a, cv) - smulwb_s16(b, sv)) << 1;
                *--w_hi = (smulwb_s16(a, sv) + smulwb_s16(b, cv)) << 1;
            }
        }
        memcpy(ov, tmp_fft, (size_t)half * sizeof(int32_t));

        int32_t delay = (2048 - cur_len) >> 1;
        if (cur_len > delay) {
            const int32_t *tail = ov + 1024;
            for (int32_t i = 0; i < delay; ++i) {
                *pcm_cur++ = round_shift12_s16(*--tail);
            }
            int32_t direct = cur_len - delay;
            for (int32_t i = 0; i < direct; ++i) {
                *pcm_cur++ = round_shift12_s16(tmp_win[i]);
            }
            int32_t *ov_dst = ov + 1024;
            for (int32_t i = 0; i < delay; ++i) {
                *--ov_dst = tmp_win[direct + i];
            }
        } else {
            const int32_t *tail = ov + 1024;
            for (int32_t i = 0; i < cur_len; ++i) {
                *pcm_cur++ = round_shift12_s16(*--tail);
            }
            int32_t keep = delay - cur_len;
            if (keep > 0) {
                int32_t *ov_dst = ov + 1024;
                const int32_t *ov_src = ov + 1024 - cur_len;
                for (int32_t i = 0; i < keep; ++i) {
                    *--ov_dst = *--ov_src;
                }
            }
            int32_t *ov_dst = ov + 1024 - keep;
            for (int32_t i = 0; i < cur_len; ++i) {
                *--ov_dst = tmp_win[i];
            }
        }

        src += cur_len;
        prev_len = cur_len;
        mode_nib >>= 4;
        mask >>= 1;
    }
    } while (mode_nib != 0);

    if (ch != 0) {
        dec->prev_win_len = prev_len;
    }
}

void bb2_vir8_init(Bb2Vir8Decoder *dec) {
    if (dec == NULL) return;
    memset(dec, 0, sizeof(*dec));
    vir8_init_tables(dec);
    vir8_reset_imdct_state(dec);
}

bool bb2_vir8_open_memory(Bb2Vir8Decoder *dec, const Bb2Vir8Header *hdr,
                          const uint8_t *stream_and_seek, size_t total_bytes) {
    if (dec == NULL || hdr == NULL || stream_and_seek == NULL) {
        return false;
    }
    uint32_t seek_entries = (hdr->total_frames + 31u) / 32u;
    if (total_bytes < hdr->stream_len) {
        return false;
    }
    vir8_init_tables(dec);
    dec->hdr = *hdr;
    dec->stream = stream_and_seek;
    dec->stream_size = hdr->stream_len;
    if (total_bytes >= hdr->stream_len + (size_t)seek_entries * 4u) {
        dec->seek_table = (const uint32_t *)(stream_and_seek + hdr->stream_len);
        dec->seek_count = seek_entries;
    } else {
        dec->seek_table = NULL;
        dec->seek_count = 0u;
    }
    dec->cur_frame = 0u;
    dec->stream_pos = 0u;
    dec->need_rc_reset = true;
    vir8_reset_imdct_state(dec);
    return true;
}

bool bb2_vir8_seek_frame(Bb2Vir8Decoder *dec, uint32_t target_frame) {
    if (dec == NULL || dec->stream == NULL || dec->hdr.total_frames == 0u) {
        return false;
    }
    if (target_frame >= dec->hdr.total_frames) {
        uint32_t loop_len = dec->hdr.total_frames - dec->hdr.loop_frame;
        target_frame = dec->hdr.loop_frame + ((target_frame - dec->hdr.loop_frame) % loop_len);
    }
    uint32_t chunk = target_frame >> 5;
    uint32_t base_frame = chunk << 5;
    uint32_t base_off = 0u;
    if (target_frame == dec->hdr.loop_frame) {
        base_frame = dec->hdr.loop_frame;
        base_off = dec->hdr.loop_off;
    } else if (dec->seek_table != NULL && chunk < dec->seek_count) {
        base_off = rd_u32_le((const uint8_t *)&dec->seek_table[chunk]);
    } else if (chunk != 0u) {
        base_frame = 0u;
        base_off = 0u;
    }
    dec->cur_frame = base_frame;
    dec->stream_pos = base_off;
    dec->need_rc_reset = true;
    vir8_reset_imdct_state(dec);

    int16_t dummy_l[BB2_VIR8_FRAME_SAMPLES];
    int16_t dummy_r[BB2_VIR8_FRAME_SAMPLES];
    while (dec->cur_frame < target_frame) {
        if (!bb2_vir8_decode_frame(dec, dummy_l, dummy_r)) {
            return false;
        }
    }
    return true;
}

bool bb2_vir8_decode_frame(Bb2Vir8Decoder *dec, int16_t out_left[BB2_VIR8_FRAME_SAMPLES],
                           int16_t out_right[BB2_VIR8_FRAME_SAMPLES]) {
    if (dec == NULL || dec->stream == NULL || out_left == NULL || out_right == NULL) {
        return false;
    }
    if (dec->cur_frame >= dec->hdr.total_frames) {
        dec->cur_frame = dec->hdr.loop_frame;
        dec->stream_pos = dec->hdr.loop_off;
        dec->need_rc_reset = true;
    }

    bool do_reset = dec->need_rc_reset || ((dec->cur_frame & 31u) == 0u) ||
                    (dec->cur_frame == dec->hdr.loop_frame);
    if (do_reset) {
        if (dec->need_rc_reset) {
            if (dec->cur_frame == dec->hdr.loop_frame) {
                dec->stream_pos = dec->hdr.loop_off;
            } else if ((dec->cur_frame & 31u) == 0u) {
                uint32_t chunk = dec->cur_frame >> 5;
                if (dec->seek_table != NULL && chunk < dec->seek_count) {
                    dec->stream_pos = rd_u32_le((const uint8_t *)&dec->seek_table[chunk]);
                } else if (dec->cur_frame == 0u) {
                    dec->stream_pos = 0u;
                }
            }
            dec->need_rc_reset = false;
        }
        vir8_reset_rc(dec);
    }

    vir8_rc_decode_channel(dec, 0);
    vir8_rc_decode_channel(dec, 1);

    vir8_unpack_frame_header(dec);
    vir8_unpack_channel(dec);
    vir8_imdct_channel(dec, 0, out_left);

    vir8_unpack_channel(dec);
    vir8_imdct_channel(dec, 1, out_right);

    if (dec->mono_mode == 2) {
        memcpy(out_right, out_left, BB2_VIR8_FRAME_SAMPLES * sizeof(int16_t));
    } else {
        for (uint32_t i = 0; i < BB2_VIR8_FRAME_SAMPLES; ++i) {
            int32_t m = out_left[i];
            int32_t s = out_right[i];
            out_left[i] = clamp_s16(m + s);
            out_right[i] = clamp_s16(m - s);
        }
    }

    dec->cur_frame++;
    if (dec->cur_frame >= dec->hdr.total_frames) {
        dec->cur_frame = dec->hdr.loop_frame;
        dec->stream_pos = dec->hdr.loop_off;
        dec->need_rc_reset = true;
    }
    return true;
}

void bb2_vir8_sanitize_loaded_swar(void *wave_arc, uint32_t size) {
    if (wave_arc == NULL || size < BB2_VIR8_HEADER_OFF + BB2_VIR8_HEADER_SIZE) {
        return;
    }
    uint8_t *base = (uint8_t *)wave_arc;
    Bb2Vir8Header hdr;
    if (!bb2_vir8_parse_header(base + BB2_VIR8_HEADER_OFF, size - BB2_VIR8_HEADER_OFF, &hdr)) {
        return;
    }
    /* Write valid 12-byte silent looping PCM16 sample headers so the Nitro sequencer
     * never reads uninitialized wave headers when playing SSEQ[4988]. */
    const uint32_t sample_data_offs[2] = { hdr.buf0_off, hdr.buf1_off };
    for (int i = 0; i < 2; ++i) {
        uint32_t off = sample_data_offs[i];
        if (off >= 12u && off + 4u <= size) {
            uint8_t *sh = base + off - 12u;
            wr_u16_le(sh + 0, 0x0101u); /* PCM16 + loop */
            wr_u16_le(sh + 2, (uint16_t)BB2_VIR8_SAMPLE_RATE);
            wr_u16_le(sh + 4, 0x0200u); /* timer = 512 */
            wr_u16_le(sh + 6, 0u);      /* loop_start = 0 */
            wr_u32_le(sh + 8, 1u);      /* 1 word (4 bytes) of zero PCM */
            wr_u32_le(base + off, 0u);
        }
    }
}

#if defined(SDK_PORT_3DS)

#define BB2_VIR8_STRM_BLOCKS     4u
#define BB2_VIR8_STRM_BLOCK_B    (BB2_VIR8_FRAME_SAMPLES * sizeof(int16_t)) /* 4096 B */
#define BB2_VIR8_STRM_CH_BUF_B   (BB2_VIR8_STRM_BLOCKS * BB2_VIR8_STRM_BLOCK_B) /* 16384 B */

static uint8_t sVir8StrmBuf[BB2_VIR8_STRM_CH_BUF_B * 2u] ATTRIBUTE_ALIGN(32);
static bool sVir8StrmInited = false;
static bool sVir8Active = false;
static uint32_t sVir8ActiveSeq = 0u;
static uint8_t *sVir8StreamData = NULL;
static size_t sVir8StreamCap = 0u;
static Bb2Vir8Decoder sVir8Dec;

static uint32_t sVir8CacheSeq = 0u;
static bool sVir8CacheValid = false;
static bool sVir8CacheIsVir8 = false;
static u32 sVir8CacheFileId = 0u;
static Bb2Vir8Header sVir8CacheHdr;

static bool vir8_find_seq_file(uint32_t seq_no, u32 *out_file_id, Bb2Vir8Header *out_hdr) {
    if (seq_no == 0u || NNS_SndArcGetCurrent() == NULL) {
        return false;
    }
    if (sVir8CacheValid && sVir8CacheSeq == seq_no) {
        if (!sVir8CacheIsVir8) {
            return false;
        }
        if (out_file_id != NULL) *out_file_id = sVir8CacheFileId;
        if (out_hdr != NULL) *out_hdr = sVir8CacheHdr;
        return true;
    }

    bool found = false;
    u32 fid = 0u;
    Bb2Vir8Header hdr;
    const NNSSndArcSeqInfo *seq_info = NNS_SndArcGetSeqInfo((int)seq_no);
    if (seq_info != NULL) {
        const NNSSndArcBankInfo *bank_info = NNS_SndArcGetBankInfo(seq_info->param.bankNo);
        if (bank_info != NULL && bank_info->waveArcNo[0] != NNS_SND_ARC_INVALID_WAVEARC_NO) {
            const NNSSndArcWaveArcInfo *wa_info = NNS_SndArcGetWaveArcInfo(bank_info->waveArcNo[0]);
            if (wa_info != NULL) {
                const uint8_t *loaded = (const uint8_t *)NNS_SndArcGetFileAddress(wa_info->fileId);
                uint32_t fsize = NNS_SndArcGetFileSize(wa_info->fileId);
                if (loaded != NULL && fsize >= BB2_VIR8_HEADER_OFF + BB2_VIR8_HEADER_SIZE) {
                    found = bb2_vir8_parse_header(loaded + BB2_VIR8_HEADER_OFF, BB2_VIR8_HEADER_SIZE, &hdr);
                } else {
                    uint8_t hdr_buf[BB2_VIR8_HEADER_SIZE];
                    if (NNS_SndArcReadFile(wa_info->fileId, hdr_buf, sizeof(hdr_buf), BB2_VIR8_HEADER_OFF) == (s32)sizeof(hdr_buf)) {
                        found = bb2_vir8_parse_header(hdr_buf, sizeof(hdr_buf), &hdr);
                    }
                }
                if (found) {
                    fid = wa_info->fileId;
                }
            }
        }
    }

    sVir8CacheSeq = seq_no;
    sVir8CacheValid = true;
    sVir8CacheIsVir8 = found;
    if (found) {
        sVir8CacheFileId = fid;
        sVir8CacheHdr = hdr;
        if (out_file_id != NULL) *out_file_id = fid;
        if (out_hdr != NULL) *out_hdr = hdr;
    }
    return found;
}

bool bb2_vir8_is_seq(uint32_t seq_no) {
    return vir8_find_seq_file(seq_no, NULL, NULL);
}

static void vir8_strm_callback(NNSSndStrmCallbackStatus status, int num_channels, void *buffer[],
                               u32 len, NNSSndStrmFormat format, void *arg) {
    (void)format;
    (void)arg;
    if (num_channels < 2 || buffer[0] == NULL || buffer[1] == NULL) {
        return;
    }
    u32 blocks = len / BB2_VIR8_STRM_BLOCK_B;
    int16_t *dst_l = (int16_t *)buffer[0];
    int16_t *dst_r = (int16_t *)buffer[1];
    if (status == NNS_SND_STRM_CALLBACK_SETUP || status == NNS_SND_STRM_CALLBACK_INTERVAL) {
        for (u32 i = 0; i < blocks; ++i) {
            if (!bb2_vir8_decode_frame(&sVir8Dec, dst_l + i * BB2_VIR8_FRAME_SAMPLES,
                                       dst_r + i * BB2_VIR8_FRAME_SAMPLES)) {
                memset(dst_l + i * BB2_VIR8_FRAME_SAMPLES, 0, BB2_VIR8_STRM_BLOCK_B);
                memset(dst_r + i * BB2_VIR8_FRAME_SAMPLES, 0, BB2_VIR8_STRM_BLOCK_B);
            }
        }
    }
}

uint32_t bb2_vir8_player_stop(void) {
    uint32_t frame = sVir8Active ? sVir8Dec.cur_frame : 0u;
    if (sVir8Active) {
        NNSSndStrm *strm = bb2_vir8_get_strm_storage();
        NNS_SndStrmStop(strm);
        NNS_SndStrmFreeChannel(strm);
        sVir8Active = false;
        sVir8ActiveSeq = 0u;
    }
    return frame;
}

bool bb2_vir8_player_start(uint32_t seq_no, uint32_t resume_frame) {
    u32 file_id = 0u;
    Bb2Vir8Header hdr;
    if (!vir8_find_seq_file(seq_no, &file_id, &hdr)) {
        return false;
    }
    (void)bb2_vir8_player_stop();

    uint32_t seek_entries = (hdr.total_frames + 31u) / 32u;
    size_t need_bytes = (size_t)hdr.stream_len + (size_t)seek_entries * 4u;
    if (need_bytes > sVir8StreamCap) {
        uint8_t *buf = (uint8_t *)realloc(sVir8StreamData, need_bytes);
        if (buf == NULL) {
            return false;
        }
        sVir8StreamData = buf;
        sVir8StreamCap = need_bytes;
    }

    /* Read compressed bitstream + seek table directly from swan_sound_data.sdat
     * (bypasses NNS_SndArcReadFile's FAT size clamp, which only covers the 203 KB RAM header). */
    FSFile sdat_file;
    FS_InitFile(&sdat_file);
    if (!FS_OpenFileFast(&sdat_file, NNS_SndArcGetFileID())) {
        const char *path = NNSi_SndArcGetFilePath();
        if (path == NULL || !FS_OpenFileEx(&sdat_file, path, FS_FILEMODE_R)) {
            return false;
        }
    }
    u32 base_off = NNS_SndArcGetFileOffset(file_id) + hdr.data_off;
    bool read_ok = FS_SeekFile(&sdat_file, (s32)base_off, FS_SEEK_SET) &&
                   FS_ReadFile(&sdat_file, sVir8StreamData, (s32)need_bytes) == (s32)need_bytes;
    FS_CloseFile(&sdat_file);
    if (!read_ok) {
        return false;
    }
    if (!bb2_vir8_open_memory(&sVir8Dec, &hdr, sVir8StreamData, need_bytes)) {
        return false;
    }
    if (resume_frame > 0u) {
        (void)bb2_vir8_seek_frame(&sVir8Dec, resume_frame);
    }

    NNSSndStrm *strm = bb2_vir8_get_strm_storage();
    if (!sVir8StrmInited) {
        NNS_SndStrmInit(strm);
        sVir8StrmInited = true;
    }

    static const u8 kChPairs[3][2] = { { 4, 5 }, { 6, 7 }, { 14, 15 } };
    bool alloc_ok = false;
    for (int i = 0; i < 3; ++i) {
        if (NNS_SndStrmAllocChannel(strm, 2, kChPairs[i])) {
            alloc_ok = true;
            break;
        }
    }
    if (!alloc_ok) {
        return false;
    }
    if (!NNS_SndStrmSetup(strm, NNS_SND_STRM_FORMAT_PCM16, sVir8StrmBuf, sizeof(sVir8StrmBuf),
                          BB2_VIR8_TIMER_DIV32, BB2_VIR8_STRM_BLOCKS, vir8_strm_callback, NULL)) {
        NNS_SndStrmFreeChannel(strm);
        return false;
    }
    NNS_SndStrmSetChannelPan(strm, 0, 0);
    NNS_SndStrmSetChannelPan(strm, 1, 127);
    NNS_SndStrmSetVolume(strm, 0);
    NNS_SndStrmStart(strm);
    sVir8Active = true;
    sVir8ActiveSeq = seq_no;
    return true;
}

void bb2_vir8_player_set_volume(int volume) {
    if (!sVir8Active) {
        return;
    }
    if (volume < 0) volume = 0;
    if (volume > 127) volume = 127;
    /* NNS_SndStrmSetVolume takes attenuation in 0.1 dB (0 = max, -723 = mute). */
    NNS_SndStrmSetVolume(bb2_vir8_get_strm_storage(), SNDi_DecibelTable[volume]);
}

bool bb2_vir8_player_is_active(void) {
    return sVir8Active;
}

uint32_t bb2_vir8_player_active_seq(void) {
    return sVir8Active ? sVir8ActiveSeq : 0u;
}

uint32_t bb2_vir8_player_current_frame(void) {
    return sVir8Active ? sVir8Dec.cur_frame : 0u;
}

#endif /* SDK_PORT_3DS */
