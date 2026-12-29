#include "bb2_jukebox.h"
#include "bb2_ext_save.h"

#define BB2_JUKEBOX_INCLUDE_CATALOG
#include "jukebox_catalog.h"
#if __has_include("unwritten_jukebox.h")
#include "unwritten_jukebox.h"
#endif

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

static uint16_t sanitize_track(uint16_t id) {
    return bb2_jukebox_find_index(id) ? id : 0u;
}

uint16_t bb2_jukebox_get_track(void) {
    uint16_t *slot = bb2_event_work_get_work_ptr(BB2_JUKEBOX_RGNV_WORK);
    if (slot == NULL) {
        return 0u;
    }
    return sanitize_track(*slot);
}

void bb2_jukebox_set_track(uint16_t bgm_id) {
    uint16_t *slot = bb2_event_work_get_work_ptr(BB2_JUKEBOX_RGNV_WORK);
    if (slot == NULL) {
        return;
    }
    *slot = sanitize_track(bgm_id);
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
#ifdef UNWRITTEN_JUKEBOX_H
    if (seq_id >= 3020u) {
        return seq_id <= 3046u || (seq_id >= 3054u && seq_id <= 3226u) ||
               (seq_id >= 3233u && seq_id <= 3366u) ||
               (seq_id >= 3368u && seq_id <= 3586u);
    }
#endif
    return bb2_jukebox_is_overridable_bgm(seq_id) != 0;
}

static void bb2_jukebox_note_zone_bgm(uint16_t bgm_id) {
    if (bb2_jukebox_is_overridable_seq(bgm_id)) {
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
        if (track != 0u && bb2_jukebox_is_overridable_seq(orig)) {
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

#ifdef UNWRITTEN_JUKEBOX_H
static bool unwritten_has_hg_audio(void) {
#if defined(SDK_PORT_3DS)
    const NNSSndArcSeqInfo *info = NNS_SndArcGetCurrent() ? NNS_SndArcGetSeqInfo(3366) : NULL;
    return info != NULL && info->param.volume != 0u;
#else
    return true;
#endif
}

static bool unwritten_has_sinnoh_audio(void) {
#if defined(SDK_PORT_3DS)
    const NNSSndArcSeqInfo *info = NNS_SndArcGetCurrent() ? NNS_SndArcGetSeqInfo(3568) : NULL;
    return info != NULL && info->param.volume != 0u;
#else
    return true;
#endif
}

static uint32_t unwritten_extra_slot(uint32_t rel) {
    if (!unwritten_has_hg_audio() && rel >= UNWRITTEN_BASE_EXTRAS) {
        return rel + UNWRITTEN_HG_EXTRAS;
    }
    return rel;
}
#endif

uint32_t bb2_jukebox_track_count(void) {
#ifdef UNWRITTEN_JUKEBOX_H
    uint32_t count = UNWRITTEN_BASE_EXTRAS;
    if (unwritten_has_hg_audio()) count += UNWRITTEN_HG_EXTRAS;
    if (unwritten_has_sinnoh_audio()) count += UNWRITTEN_SINNOH_EXTRAS;
    return BB2_JUKEBOX_TRACK_COUNT + count;
#else
    return BB2_JUKEBOX_TRACK_COUNT;
#endif
}

uint16_t bb2_jukebox_track_id(uint32_t idx) {
    if (idx < BB2_JUKEBOX_TRACK_COUNT) return kBb2JukeboxTrackIds[idx];
#ifdef UNWRITTEN_JUKEBOX_H
    if (idx < bb2_jukebox_track_count()) {
        return kUnwrittenTracks[unwritten_extra_slot(idx - BB2_JUKEBOX_TRACK_COUNT)].id;
    }
#endif
    return 0u;
}

uint32_t bb2_jukebox_find_index(uint16_t bgm_id) {
    uint32_t idx = bb2_jukebox_find_track_index(bgm_id);
#ifdef UNWRITTEN_JUKEBOX_H
    if (bgm_id && !idx) {
        uint32_t count = bb2_jukebox_track_count() - BB2_JUKEBOX_TRACK_COUNT;
        for (uint32_t i = 0; i < count; ++i) {
            if (kUnwrittenTracks[unwritten_extra_slot(i)].id == bgm_id) return BB2_JUKEBOX_TRACK_COUNT + i;
        }
    }
#endif
    return idx;
}

static uint32_t step_track(uint32_t cur_idx, int dir) {
    int32_t count = (int32_t)bb2_jukebox_track_count();
    int32_t v = (int32_t)(cur_idx % (uint32_t)count) + dir;
    if (v < 0) {
        v = count - 1;
    } else if (v >= count) {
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

static uint32_t category_start(uint32_t idx, const char **name) {
#ifdef UNWRITTEN_JUKEBOX_H
    if (idx >= BB2_JUKEBOX_TRACK_COUNT) {
        uint32_t slot = unwritten_extra_slot(idx - BB2_JUKEBOX_TRACK_COUNT);
        uint32_t cat = 0;
        while (cat + 1 < sizeof(kUnwrittenCategories) / sizeof(kUnwrittenCategories[0]) &&
               kUnwrittenCategories[cat + 1].start <= slot) ++cat;
        if (name) *name = kUnwrittenCategories[cat].name;
        uint32_t start = kUnwrittenCategories[cat].start;
        if (!unwritten_has_hg_audio() && start >= UNWRITTEN_SINNOH_START) {
            start -= UNWRITTEN_HG_EXTRAS;
        }
        return BB2_JUKEBOX_TRACK_COUNT + start;
    }
#endif
    uint32_t cat = bb2_jukebox_track_category(idx);
    if (name) *name = kBb2JukeboxCatNames[cat];
    return kBb2JukeboxCatBounds[cat];
}

uint32_t bb2_jukebox_step_category(uint32_t cur_idx, int dir) {
    uint32_t count = bb2_jukebox_track_count();
    if (cur_idx >= count) cur_idx = 0;
    uint32_t start = category_start(cur_idx, NULL);
    if (dir < 0) return category_start((start ? start : count) - 1, NULL);
    while (++cur_idx < count && category_start(cur_idx, NULL) == start) {}
    return cur_idx == count ? 0u : cur_idx;
}

void bb2_jukebox_format_label(uint32_t idx, char *buf, size_t cap) {
    if (buf == NULL || cap == 0u) return;
    if (idx >= bb2_jukebox_track_count()) idx = 0u;
    const char *name = bb2_jukebox_track_name(idx);
#ifdef UNWRITTEN_JUKEBOX_H
    if (idx >= BB2_JUKEBOX_TRACK_COUNT) {
        name = kUnwrittenTracks[unwritten_extra_slot(idx - BB2_JUKEBOX_TRACK_COUNT)].name;
    }
#endif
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
    if (idx >= bb2_jukebox_track_count()) idx = 0u;
    const char *category;
    category_start(idx, &category);
    size_t pos = 0u;
    pos = jb_append_str(buf, pos, cap, category, 32u);
    pos = jb_append_str(buf, pos, cap, " (", 2u);
    pos = jb_append_u32(buf, pos, cap, idx + 1u);
    pos = jb_append_str(buf, pos, cap, "/", 1u);
    pos = jb_append_u32(buf, pos, cap, bb2_jukebox_track_count());
    pos = jb_append_str(buf, pos, cap, ")\nL/R: Category  Left/Right: Track  Y: Reset", 64u);
    buf[pos] = '\0';
}
