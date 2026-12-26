#include "bb2_jukebox.h"
#include "bb2_ext_save.h"

#define BB2_JUKEBOX_INCLUDE_CATALOG
#include "jukebox_catalog.h"

#include <string.h>
#if defined(SDK_PORT_3DS)
#include "nnsys/snd.h"
extern void NitroPort_PakHintWave(uint32_t offset, uint32_t length);
#endif

static size_t jb_append_str(char *dst, size_t pos, size_t cap, const char *src, size_t max_chars) {
    size_t n = 0u;
    while (*src != '\0' && n < max_chars && pos + 1u < cap) {
        dst[pos++] = *src++;
        ++n;
    }
    return pos;
}

static size_t jb_append_u32(char *dst, size_t pos, size_t cap, uint32_t v) {
    char tmp[12];
    size_t n = 0u;
    if (v == 0u) {
        if (pos + 1u < cap) dst[pos++] = '0';
        return pos;
    }
    while (v > 0u && n < sizeof(tmp)) {
        tmp[n++] = (char)('0' + (v % 10u));
        v /= 10u;
    }
    while (n > 0u && pos + 1u < cap) {
        dst[pos++] = tmp[--n];
    }
    return pos;
}

static int32_t sGameplayRefCount = 0;
static uint16_t sLastZoneBgm = 0u;

uint16_t bb2_jukebox_get_track(void) {
    uint16_t *slot = bb2_event_work_get_work_ptr(BB2_JUKEBOX_RGNV_WORK);
    if (slot == NULL) {
        return 0u;
    }
    return bb2_jukebox_sanitize_id(*slot);
}

void bb2_jukebox_set_track(uint16_t bgm_id) {
    uint16_t *slot = bb2_event_work_get_work_ptr(BB2_JUKEBOX_RGNV_WORK);
    if (slot == NULL) {
        return;
    }
    *slot = bb2_jukebox_sanitize_id(bgm_id);
}

void bb2_jukebox_set_gameplay_active(bool active) {
    if (active) {
        sGameplayRefCount++;
    } else if (sGameplayRefCount > 0) {
        sGameplayRefCount--;
    }
}

bool bb2_jukebox_is_gameplay_active(void) {
    return sGameplayRefCount > 0;
}

bool bb2_jukebox_is_overridable_seq(uint16_t seq_id) {
    return bb2_jukebox_is_overridable_bgm(seq_id) != 0;
}

static void bb2_jukebox_note_zone_bgm(uint16_t bgm_id) {
    if (bb2_jukebox_is_overridable_bgm(bgm_id)) {
        sLastZoneBgm = bgm_id;
    }
}

uint16_t bb2_jukebox_get_restore_bgm(uint16_t fallback) {
    return (sLastZoneBgm != 0u) ? sLastZoneBgm : fallback;
}

uint32_t bb2_jukebox_decide_zone_bgm(uint32_t orig_bgm) {
    bb2_jukebox_note_zone_bgm((uint16_t)orig_bgm);
    uint16_t track = bb2_jukebox_get_track();
    return (track != 0u) ? (uint32_t)track : orig_bgm;
}

#if defined(SDK_PORT_3DS)
static void hint_wave(uint16_t next) {
    const NNSSndArcSeqInfo *seq = next && NNS_SndArcGetCurrent() ? NNS_SndArcGetSeqInfo(next) : NULL;
    const NNSSndArcBankInfo *bank = seq ? NNS_SndArcGetBankInfo(seq->param.bankNo) : NULL;
    uint32_t offset = 0, bytes = 0;
    for (unsigned i = 0; bank && i < NNS_SND_ARC_BANK_TO_WAVEARC_NUM; ++i) {
        if (bank->waveArcNo[i] == NNS_SND_ARC_INVALID_WAVEARC_NO) continue;
        const NNSSndArcWaveArcInfo *wave = NNS_SndArcGetWaveArcInfo(bank->waveArcNo[i]);
        if (!wave || NNS_SndArcGetFileAddress(wave->fileId)) continue;
        uint32_t size = NNS_SndArcGetFileSize(wave->fileId);
        if (size > bytes) {
            offset = NNS_SndArcGetFileOffset(wave->fileId);
            bytes = size;
        }
    }
    NitroPort_PakHintWave(offset, bytes);
}
#endif

bool bb2_jukebox_filter_field_request(int *cmd, uint32_t *bgm, uint16_t *fade_out) {
    uint16_t track = bb2_jukebox_get_track();
    if (cmd == NULL || bgm == NULL || fade_out == NULL) {
        return false;
    }
    if (*cmd >= 5 && *cmd <= 7) {
        uint16_t orig = (uint16_t)(*bgm);
        if (bb2_jukebox_should_remember_field_bgm(*cmd, orig, track)) {
            bb2_jukebox_note_zone_bgm(orig);
        }
        if (track != 0u && bb2_jukebox_is_overridable_bgm(orig)) {
            *bgm = (uint32_t)track;
        }
#if defined(SDK_PORT_3DS)
        if (*bgm && *bgm < UINT16_MAX) hint_wave((uint16_t)*bgm);
#endif
        return false;
    }
    if (track == 0u) {
        return false;
    }
    if (*cmd == 2) {
        /* FIELD_SOUND_FADE_OUT: keep Jukebox playing seamlessly across zone changes. */
        return true;
    }
    if (*cmd == 3) {
        /* FIELD_SOUND_BGM_PUSH: skip fade-out delay before pushing battle/event/ME. */
        *fade_out = 0u;
    }
    return false;
}

uint32_t bb2_jukebox_track_count(void) {
    return BB2_JUKEBOX_TRACK_COUNT;
}

uint16_t bb2_jukebox_track_id(uint32_t idx) {
    if (idx >= BB2_JUKEBOX_TRACK_COUNT) {
        return 0u;
    }
    return kBb2JukeboxTrackIds[idx];
}

uint32_t bb2_jukebox_find_index(uint16_t bgm_id) {
    return bb2_jukebox_find_track_index(bgm_id);
}

static uint32_t step_track(uint32_t cur_idx, int dir) {
    int32_t v = (int32_t)(cur_idx % BB2_JUKEBOX_TRACK_COUNT) + dir;
    if (v < 0) {
        v = (int32_t)BB2_JUKEBOX_TRACK_COUNT - 1;
    } else if (v >= (int32_t)BB2_JUKEBOX_TRACK_COUNT) {
        v = 0;
    }
    return (uint32_t)v;
}

uint32_t bb2_jukebox_step_track(uint32_t cur_idx, int dir) {
    uint32_t selected = step_track(cur_idx, dir);
#if defined(SDK_PORT_3DS)
    uint16_t next = bb2_jukebox_track_id(step_track(selected, dir));
    hint_wave(next);
#endif
    return selected;
}

uint32_t bb2_jukebox_step_category(uint32_t cur_idx, int dir) {
    uint32_t cat = bb2_jukebox_track_category(cur_idx);
    if (dir >= 0) {
        cat = (cat + 1u >= BB2_JUKEBOX_CAT_COUNT) ? 0u : (cat + 1u);
    } else {
        cat = (cat == 0u) ? (BB2_JUKEBOX_CAT_COUNT - 1u) : (cat - 1u);
    }
    return kBb2JukeboxCatBounds[cat];
}

void bb2_jukebox_format_label(uint32_t idx, char *buf, size_t cap) {
    if (buf == NULL || cap == 0u) return;
    if (idx >= BB2_JUKEBOX_TRACK_COUNT) idx = 0u;
    const char *name = bb2_jukebox_track_name(idx);
    size_t len = strlen(name);
    size_t pos = 0u;
    pos = jb_append_str(buf, pos, cap, "< ", 2u);
    if (len <= 16u) {
        pos = jb_append_str(buf, pos, cap, name, 16u);
    } else {
        pos = jb_append_str(buf, pos, cap, name, 14u);
        pos = jb_append_str(buf, pos, cap, "..", 2u);
    }
    pos = jb_append_str(buf, pos, cap, " >", 2u);
    buf[pos] = '\0';
}

void bb2_jukebox_format_desc(uint32_t idx, char *buf, size_t cap) {
    if (buf == NULL || cap == 0u) return;
    if (idx >= BB2_JUKEBOX_TRACK_COUNT) idx = 0u;
    uint32_t cat = bb2_jukebox_track_category(idx);
    size_t pos = 0u;
    pos = jb_append_str(buf, pos, cap, kBb2JukeboxCatNames[cat], 32u);
    pos = jb_append_str(buf, pos, cap, " (", 2u);
    pos = jb_append_u32(buf, pos, cap, idx + 1u);
    pos = jb_append_str(buf, pos, cap, "/", 1u);
    pos = jb_append_u32(buf, pos, cap, BB2_JUKEBOX_TRACK_COUNT);
    pos = jb_append_str(buf, pos, cap, ")\nL/R: Category  Left/Right: Track  Y: Reset", 64u);
    buf[pos] = '\0';
}
