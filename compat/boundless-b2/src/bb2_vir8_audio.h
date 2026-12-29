#ifndef BB2_VIR8_AUDIO_H
#define BB2_VIR8_AUDIO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define BB2_VIR8_MAGIC           0x38524956u /* "VIR8" */
#define BB2_VIR8_HEADER_OFF      0x80u
#define BB2_VIR8_HEADER_SIZE     48u
#define BB2_VIR8_FRAME_SAMPLES   2048u
#define BB2_VIR8_SAMPLE_RATE     32728u
#define BB2_VIR8_TIMER_DIV32     16u /* 16 * 32 = 512 -> 16756991 / 512 = 32728.5 Hz */

typedef struct Bb2Vir8Header {
    uint32_t magic;
    uint32_t data_off;
    uint32_t total_frames;
    uint32_t loop_frame;
    uint32_t loop_off;
    uint32_t stream_len;
    uint32_t reserved0;
    uint32_t scratch_off;
    uint32_t rate_hint;
    uint32_t buf0_off;
    uint32_t buf1_off;
    uint32_t swar_size;
} Bb2Vir8Header;

typedef struct Bb2Vir8Decoder {
    Bb2Vir8Header hdr;
    const uint8_t *stream;
    size_t stream_size;
    const uint32_t *seek_table;
    uint32_t seek_count;

    uint32_t cur_frame;
    size_t stream_pos;
    bool need_rc_reset;
    bool tables_ready;

    /* Range coder state */
    uint16_t models[0x5F80u / 2u];
    uint8_t hist[2][2052];
    uint32_t rc_range;
    uint32_t rc_code;
    int32_t mode_byte;
    int32_t noise_ctx;

    /* Decoded nibble buffer for one frame (2 channels) */
    uint8_t nib_buf[4096];
    int32_t nib_write_pos;
    int32_t nib_read_pos;

    /* IMDCT state & synthesis tables */
    int32_t coeffs[2048];
    int32_t overlap[2][1024];
    int16_t sin_cos[4097];
    uint32_t twiddle_r4[256 * 3];
    uint32_t pre_post_2048[1024];
    uint32_t bitrev_pairs[496];
    uint8_t bitrev8[256];

    int32_t prev_win_len;
    uint32_t active_mask;
    uint32_t rng_state;
    int32_t mono_mode;
} Bb2Vir8Decoder;

bool bb2_vir8_parse_header(const uint8_t *hdr_bytes, size_t len, Bb2Vir8Header *out_hdr);
void bb2_vir8_init(Bb2Vir8Decoder *dec);
bool bb2_vir8_open_memory(Bb2Vir8Decoder *dec, const Bb2Vir8Header *hdr,
                          const uint8_t *stream_and_seek, size_t total_bytes);
bool bb2_vir8_seek_frame(Bb2Vir8Decoder *dec, uint32_t target_frame);
bool bb2_vir8_decode_frame(Bb2Vir8Decoder *dec, int16_t out_left[BB2_VIR8_FRAME_SAMPLES],
                           int16_t out_right[BB2_VIR8_FRAME_SAMPLES]);

/* Neutralizes uninitialized sample headers in a loaded VIR8 SWAR so the Nitro
 * sequencer stays silent while bb2_vir8_audio streams the decoded PCM16 audio. */
void bb2_vir8_sanitize_loaded_swar(void *wave_arc, uint32_t size);

#if defined(SDK_PORT_3DS)
/* 3DS runtime player integrated with bb2_updateStreamedBgm(). */
bool bb2_vir8_is_seq(uint32_t seq_no);
bool bb2_vir8_player_start(uint32_t seq_no, uint32_t resume_frame);
uint32_t bb2_vir8_player_stop(void);
void bb2_vir8_player_set_volume(int volume);
bool bb2_vir8_player_is_active(void);
uint32_t bb2_vir8_player_active_seq(void);
uint32_t bb2_vir8_player_current_frame(void);
#endif

#ifdef __cplusplus
}
#endif

#endif /* BB2_VIR8_AUDIO_H */
