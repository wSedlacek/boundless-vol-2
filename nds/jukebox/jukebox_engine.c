#include <stdint.h>
#include "jukebox_catalog.h"

// ============================================================================
// Always-Resident NDS In-Game Jukebox Engine (AL[9] @ 0x02242F00)
//
// Reads the selected BGM track ID (u16, 0 = Default) from B2DEXEXT 'RGNV'
// EventWork 0x51FF (RAM 0x0220C0DA) and overrides field/battle/event BGM
// seamlessly while pausing cleanly for MEs/fanfares and flash saves.
// ============================================================================

typedef struct {
    uint16_t player;
    uint16_t pad;
    int32_t  depth;
    void**   heap;
} Bb2BgmStack;

typedef struct {
    uint32_t active;        // +0x00
    uint16_t seq;           // +0x04
    uint16_t pad;           // +0x06
    void*    player;        // +0x08 (NNSSndHandle.player)
    int32_t  baseLevel;     // +0x0C
    int32_t  bgmLevel;      // +0x10
    int32_t  sequenceLevel; // +0x14
    int32_t  waveLevel;     // +0x18
} Bb2BgmStackEntry;

#define BB2_BGM_STACK        ((Bb2BgmStack*)0x0209DA70u)
#define BB2_BGM_ENTRIES      ((Bb2BgmStackEntry*)0x0209DA7Cu)
#define BB2_OVL_STATE_PTR    ((void* volatile*)0x02141880u)
#define BB2_AL4_STRM_ACTIVE  ((volatile int32_t*)0x022192F4u)
#define BB2_AL4_STRM_PLAYER  ((void* volatile*)0x022192F8u)

typedef uint32_t (*fn_u32_void)(void);
typedef void     (*fn_void_void)(void);
typedef uint32_t (*fn_u32_2u32)(uint32_t, uint32_t);
typedef void     (*fn_void_2ptr)(void*, void*);
typedef void     (*fn_void_ptr_u32)(void*, uint32_t);
typedef void     (*fn_void_ptr_2u32)(void*, uint32_t, uint32_t);
typedef int32_t  (*fn_i32_ptr)(void*);
typedef void     (*fn_void_i32)(int32_t);
typedef void*    (*fn_ptr_void)(void);
typedef uint32_t (*fn_u32_3u32)(uint32_t, uint32_t, uint32_t);

#define FN_DecideZoneBGM          ((fn_u32_2u32)0x02018969u)
#define FN_FieldSoundEnqueue      ((fn_void_2ptr)0x0202F091u)
#define FN_BGMStack_InitEntry     ((fn_void_i32)0x02005891u)
#define FN_SoundGetLastResID      ((fn_u32_void)0x0200592Du)
#define FN_SoundBGMGetHandle      ((fn_ptr_void)0x02005969u)
#define FN_BGMStack_Push          ((fn_u32_void)0x02005A5Du)
#define FN_SoundUpdateOrig        ((fn_void_void)0x02005C19u)
#define FN_BGMPlayCore            ((fn_u32_2u32)0x02005D99u)
#define FN_SoundSync              ((fn_void_void)0x02005D79u)
#define FN_FinishBGMChange        ((fn_void_void)0x0200602Du)
#define FN_SndPlayerPause         ((fn_void_ptr_u32)0x0206BDDDu)
#define FN_SndPlayerMoveVolume    ((fn_void_ptr_2u32)0x0206BE65u)
#define FN_SndHeapSaveState       ((fn_i32_ptr)0x0206D121u)
#define FN_SndHeapLoadState       ((fn_void_ptr_u32)0x0206D155u)
#define FN_SndArcStrmStart        ((fn_u32_3u32)0x0206DCE5u)
#define FN_SndPlayerGetCurVol     ((fn_i32_ptr)0x0206ED55u)

__attribute__((used))
volatile uint8_t g_jb_save_cooldown = 0u;
static uint8_t s_jb_paused_for_save = 0u;
static uint8_t s_jb_strm_restart_pulse = 0u;

static __attribute__((noinline)) int jb_is_overridable(uint16_t seq_id) {
    return bb2_jukebox_is_overridable_bgm(seq_id);
}

static __attribute__((noinline)) uint16_t jb_get_track(void) {
    uint16_t v = *(const volatile uint16_t*)BB2_JUKEBOX_NDS_RAM_ADDR;
    return bb2_jukebox_sanitize_id(v);
}

static __attribute__((noinline)) void jb_note_zone_bgm(uint16_t seq_id) {
    if (jb_is_overridable(seq_id)) {
        *(volatile uint16_t*)BB2_JUKEBOX_NDS_ZONE_BGM_ADDR = seq_id;
    }
}

static int32_t jb_find_stack_slot(Bb2BgmStackEntry** out_entry, uint16_t* out_track) {
    uint16_t track = jb_get_track();
    if (out_track) *out_track = track;
    if (track == 0u) return -1;
    int32_t top = BB2_BGM_STACK->depth;
    for (int32_t i = 0; i <= top && i < 6; ++i) {
        Bb2BgmStackEntry* e = &BB2_BGM_ENTRIES[i];
        if (e->seq == track && e->active != 0u) {
            if (out_entry) *out_entry = e;
            return i;
        }
    }
    return -1;
}

static int jb_is_in_field_or_battle(void) {
    const uint8_t* mgr = (const uint8_t*)(*BB2_OVL_STATE_PTR);
    if (!mgr) return 0;
    uint32_t cnt = mgr[0];
    const uint32_t* slots = *(const uint32_t* const*)(mgr + 4u);
    for (uint32_t i = 0u; i < cnt; ++i) {
        if (slots[i * 2u + 1u] == 1u) {
            uint32_t ov = slots[i * 2u];
            if (ov == 36u || ov == 167u) return 1;
        }
    }
    return 0;
}

// Returns 1 if any BGM stack slot above jb_depth holds a non-overridable ME/fanfare.
static int jb_has_me_above(int32_t jb_depth) {
    int32_t top = BB2_BGM_STACK->depth;
    for (int32_t i = jb_depth + 1; i <= top && i < 6; ++i) {
        uint16_t seq = BB2_BGM_ENTRIES[i].seq;
        if (seq == 0xFFFFu || seq == 0x050Du || seq == 0x0514u) continue;
        return 1;
    }
    return 0;
}

// Hook @ ARM9 0x020300BC (ptr to DecideZoneHeaderBGMID)
__attribute__((used))
uint32_t JB_Hook_DecideZoneBGM(uint32_t zoneId, uint32_t season) {
    uint32_t orig = FN_DecideZoneBGM(zoneId, season);
    jb_note_zone_bgm((uint16_t)orig);
    uint16_t track = jb_get_track();
    if (track != 0u) return (uint32_t)track;
    return orig;
}

// Hook @ ARM9 0x0202EC90 (FieldSound_SendRequest -> enqueue)
__attribute__((used))
void JB_Hook_FieldSoundSend(void* fs, uint32_t* req) {
    uint16_t track = jb_get_track();
    uint32_t cmd = req[0];
    if (cmd >= 5u && cmd <= 7u) {
        uint16_t orig = (uint16_t)req[1];
        if (orig != track) jb_note_zone_bgm(orig);
        if (track != 0u && jb_is_overridable(orig)) {
            req[1] = (uint32_t)track;
        }
    } else if (track != 0u) {
        if (cmd == 2u) {
            return; // skip FIELD_SOUND_FADE_OUT so Jukebox persists seamlessly
        }
        if (cmd == 3u) {
            ((uint16_t*)req)[4] = 0u; // zero fadeOutFrames on FIELD_SOUND_BGM_PUSH
        }
    }
    FN_FieldSoundEnqueue(fs, req);
}

// Hook @ ARM9 0x02005E02 (GFL_SoundBGMPlay -> GFL_SoundBGMPlayCore)
__attribute__((used))
uint32_t JB_Hook_BGMPlayCore(uint32_t seq, uint32_t channelMask) {
    Bb2BgmStackEntry* e = (Bb2BgmStackEntry*)0;
    uint16_t track = 0u;
    int32_t jb_depth = jb_find_stack_slot(&e, &track);
    if (seq != track) jb_note_zone_bgm((uint16_t)seq);
    if (jb_depth >= 0) {
        if (seq == track || jb_is_overridable((uint16_t)seq)) {
            if (jb_is_in_field_or_battle()) {
                if (jb_depth == BB2_BGM_STACK->depth) {
                    FN_SndPlayerPause(&e->player, 0u);
                    FN_SndPlayerMoveVolume(&e->player, 127u, 0u);
                    return 1u;
                }
                if (e->waveLevel != -1) {
                    seq = 0xFFFFu;
                } else {
                    seq = (uint32_t)track;
                }
            }
        } else if (e->seq < 0x0970u && jb_depth == BB2_BGM_STACK->depth - 1 && e->waveLevel != -1) {
            FN_SndPlayerPause(&e->player, 1u);
            FN_SoundSync();
            FN_SndHeapLoadState(*(BB2_BGM_STACK->heap), (uint32_t)e->sequenceLevel);
            e->waveLevel = -1;
            Bb2BgmStackEntry* child = e + 1;
            child->baseLevel     = e->sequenceLevel;
            child->bgmLevel      = e->sequenceLevel;
            child->sequenceLevel = e->sequenceLevel;
            child->waveLevel     = e->sequenceLevel;
        }
    } else if (track != 0u && jb_is_in_field_or_battle() && jb_is_overridable((uint16_t)seq)) {
        seq = (uint32_t)track;
    }
    return FN_BGMPlayCore(seq, channelMask);
}

// Hook @ ARM9 0x02005F00 (GFL_SoundBGMPush -> GFL_SoundBGMStack_Push)
__attribute__((used))
uint32_t JB_Hook_BGMPush(void) {
    Bb2BgmStackEntry* e = (Bb2BgmStackEntry*)0;
    int32_t jb_depth = jb_find_stack_slot(&e, (uint16_t*)0);
    int32_t top = BB2_BGM_STACK->depth;
    if (jb_depth == top && top < 5 && jb_is_in_field_or_battle() && e->waveLevel != -1) {
        BB2_BGM_STACK->depth = top + 1;
        FN_BGMStack_InitEntry(e->waveLevel);
        return 1u;
    }
    return FN_BGMStack_Push();
}

// Called from JB_Hook_BGMFadeIn trampoline @ ARM9 0x02005E7A
__attribute__((used))
uint32_t c_jb_should_skip_fadein(void) {
    FN_FinishBGMChange();
    Bb2BgmStackEntry* e = (Bb2BgmStackEntry*)0;
    int32_t jb_depth = jb_find_stack_slot(&e, (uint16_t*)0);
    if (jb_depth == BB2_BGM_STACK->depth && e->player != (void*)0) {
        const uint8_t* pl = (const uint8_t*)e->player;
        uint32_t vol = *(const uint32_t*)(pl + 0x20u);
        int32_t  fcur = *(const int32_t*)(pl + 0x24u);
        int32_t  ftgt = *(const int32_t*)(pl + 0x28u);
        if (vol == 0x7F00u && fcur >= ftgt) {
            return 1u;
        }
    }
    return 0u;
}

// Hook @ AL[4] 0x02219228 (ptr to 0x02005C19 inside OST per-frame tick)
__attribute__((used))
void JB_Hook_AL4_FrameTick(void) {
    FN_SoundUpdateOrig();
    if (g_jb_save_cooldown != 0u) {
        g_jb_save_cooldown = (uint8_t)(g_jb_save_cooldown - 1u);
    }
    Bb2BgmStackEntry* e = (Bb2BgmStackEntry*)0;
    int32_t jb_depth = jb_find_stack_slot(&e, (uint16_t*)0);
    if (jb_depth < 0) return;

    if (g_jb_save_cooldown != 0u) {
        FN_SndPlayerPause(&e->player, 1u);
        s_jb_paused_for_save = 1u;
        return;
    }
    if (s_jb_paused_for_save != 0u) {
        s_jb_paused_for_save = 0u;
        FN_SndPlayerPause(&e->player, 0u);
    }
    if (jb_depth == BB2_BGM_STACK->depth) return;
    if (!jb_is_in_field_or_battle()) return;

    uint32_t want_pause = 1u;
    if (e->waveLevel != -1) {
        want_pause = (uint32_t)jb_has_me_above(jb_depth);
    }
    FN_SndPlayerPause(&e->player, want_pause);
    if (e->player != (void*)0) {
        const uint8_t* pl = (const uint8_t*)e->player;
        if (pl[0x2Eu] == 0u && *(const uint32_t*)(pl + 0x20u) != 0x7F00u) {
            FN_SndPlayerMoveVolume(&e->player, 127u, 0u);
        }
    }
}

// Hook @ AL[4] 0x0221922C (ptr to GFL_SoundGetLastResourceID inside OST per-frame tick)
__attribute__((used))
uint32_t JB_Hook_AL4_GetPlayingSeq(void) {
    uint16_t track = 0u;
    int32_t jb_depth = jb_find_stack_slot((Bb2BgmStackEntry**)0, &track);
    if (jb_depth >= 0) {
        if (*BB2_AL4_STRM_PLAYER == (void*)0) {
            if (*BB2_AL4_STRM_ACTIVE >= 0 && s_jb_strm_restart_pulse == 0u) {
                s_jb_strm_restart_pulse = 1u;
                return 0u;
            }
        } else {
            s_jb_strm_restart_pulse = 0u;
        }
        return (uint32_t)track;
    }
    return FN_SoundGetLastResID();
}

// Hook @ AL[4] 0x0221924C (ptr to NNS_SndArcStrmStart inside OST per-frame tick)
__attribute__((used))
uint32_t JB_Hook_AL4_StrmStart(uint32_t handle, uint32_t strmNo, uint32_t offset) {
    uint32_t ok = FN_SndArcStrmStart(handle, strmNo, offset);
    if (ok != 0u) {
        Bb2BgmStackEntry* e = (Bb2BgmStackEntry*)0;
        int32_t jb_depth = jb_find_stack_slot(&e, (uint16_t*)0);
        if (jb_depth >= 0 && jb_depth == BB2_BGM_STACK->depth) {
            e->waveLevel = FN_SndHeapSaveState(*(BB2_BGM_STACK->heap));
        }
    }
    return ok;
}

// Hook @ AL[4] 0x022191EE (OST per-frame stream volume sync tail)
__attribute__((used))
void JB_Hook_AL4_StrmVolume(void) {
    if (*BB2_AL4_STRM_ACTIVE < 0) return;
    uint8_t* strm_pl = (uint8_t*)(*BB2_AL4_STRM_PLAYER);
    if (!strm_pl) return;

    Bb2BgmStackEntry* e = (Bb2BgmStackEntry*)0;
    int32_t jb_depth = jb_find_stack_slot(&e, (uint16_t*)0);
    uint8_t* seq_pl = (uint8_t*)0;
    if (jb_depth >= 0) {
        if (jb_has_me_above(jb_depth)) {
            *(int32_t*)(strm_pl + 0x160u) = 0;
            return;
        }
        seq_pl = (uint8_t*)e->player;
        if (!seq_pl) return;
        if (seq_pl[0x2Eu] != 0u) {
            *(int32_t*)(strm_pl + 0x160u) = 0;
            return;
        }
    } else {
        void** h = (void**)FN_SoundBGMGetHandle();
        seq_pl = (uint8_t*)(*h);
        if (!seq_pl) return;
    }
    int32_t vol = FN_SndPlayerGetCurVol(seq_pl + 0x1Cu) >> 8;
    *(int32_t*)(strm_pl + 0x160u) = vol;
}
