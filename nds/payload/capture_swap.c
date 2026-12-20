#include <stdint.h>
#include "jukebox_catalog.h"

// ============================================================================
// Post-Capture Full-Party Swap (Layer 1 Vol. I)
//
// When the player catches a wild Pokémon with a full 6-Pokémon party:
//   1. OV 166 runs normal Pokédex registration (OV 297) and Nickname prompt /
//      Naming Screen (OV 280), suppressing the premature "transferred to PC"
//      message.
//   2. OV 166 State 3 applies standard post-catch cleanup (0x0219D610) and
//      hands the finalized 220-byte PokemonParam to our OV 12 wrapper event
//      instead of immediately depositing it into the PC Box.
//   3. After any battle level-up evolutions finish and OV 166 unloads, our
//      OV 12 sub-event runs on the black transition before the field reloads:
//        - Prompts via native OV 297 (mode 1):
//            "Your party is full!\nAdd <Name> to your party?" [YES / NO]
//        - NO  -> OV 297 displays "<Name> was transferred to <Box> in
//                 someone's/Amanita's PC!" and deposits caught mon into Box.
//        - YES -> Opens native BW2 Party Screen (EventCall_PokeList: OV 165
//                 mode 18 + full native OV 207 Summary screen!).
//                 * Picking slot 0..5 swaps party[slot] <-> caught mon in
//                   place, deposits party[slot] into Box, and shows:
//                     "<Caught> was added to your party!"
//                     "<Old> was transferred to <Box> in ... PC!"
//                 * Pressing B / CANCEL deposits caught mon into Box and
//                   shows "<Caught> was transferred to <Box> in ... PC!".
// ============================================================================

// Verified Pokémon Black 2 (USA, Europe) / BB2 v1.1.0 ARM9 direct Thumb BL symbols (linker.ld)
extern void*    CS_GFL_HeapAllocMemory(uint32_t, uint32_t, uint32_t, const void*, uint32_t);
extern void     CS_GFL_HeapFreeMemory(void*);
extern void*    CS_GMEVENT_Create(void*, void*, void*, uint32_t);
extern void*    CS_GMEVENT_GetWork(void*);
extern void     CS_GMEVENT_CallEvent(void*, void*);
extern void     CS_GMEVENT_CallSubProc(void*, uint32_t, void*, void*);
extern void*    CS_EventCall_PokeList(void*, void*, void*, void*);
extern void*    CS_PokeList_AllocParam(void*, uint32_t, void*, uint32_t);

extern void*    CS_GameData_GetParty(void*);
extern void*    CS_GameData_GetBoxData(void*);
extern uint32_t CS_GameData_GetSeason(void*);
extern void*    CS_GameData_GetZukanSave(void*);
extern uint32_t CS_ZukanSave_GetFlag(void*);

extern uint32_t CS_PokeParty_GetPkmCount(void*);
extern uint32_t CS_PokeParty_Add(void*, void*);
extern void*    CS_PokeParty_GetMemberPointer(void*, uint32_t);
extern void     CS_PokeParty_SetMember(void*, uint32_t, void*);
extern void     CS_PokeParty_SetSlotFlag(void*, uint32_t, uint32_t);
extern void*    CS_PokemonParam_GetPPP(void*);
extern uint32_t CS_CheckEvolveSpecies(void*, void*, uint32_t, uint32_t, uint32_t, void*, uint32_t);

extern uint32_t CS_BoxData_GetCurrentTray(void*);
extern uint32_t CS_BoxData_SearchEmptySlot(void*, void*, void*);
extern uint32_t CS_BoxData_PutPokemon(void*, void*);

extern void*    CS_GFL_MsgDataCreate(uint32_t, uint32_t, uint32_t, uint32_t);
extern void*    CS_GFL_MsgDataLoadStrbufNew(void*, uint32_t);
extern void     CS_GFL_MsgDataDelete(void*);
extern void     CS_GFL_StrBufFree(void*);
extern void     CS_WordSet_RegisterPokeNick(void*, uint32_t, void*);
extern void     CS_WordSet_RegisterBoxName(void*, uint32_t, void*, uint32_t);
extern void     CS_GFL_WordSetFormatStrbuf(void*, void*, void*);
extern uint32_t CS_GFL_UI_CheckTouchOrKey(void);

extern uint32_t CS_GFL_SoundBGMGetID(void);
extern void     CS_GFL_SoundBGMPlay(uint32_t, uint32_t);
extern void     CS_GFL_SoundBGMFadeOut(uint32_t);
extern uint32_t CS_GFL_SoundBGMIsPlaying(void);

#define CS_SEQ_BGM_WIN1                0x047Cu

// Overlay entry / helper symbols (direct Thumb BL; only called when respective overlay is loaded)
#define CS_OV166_PROCDATA              ((void*)0x0219D6A0u)
#define CS_OV297_PROCDATA              ((void*)0x021F4E38u)
extern void     CS_OV297_SubTick_Orig(void*);
extern void     CS_OV168_BtlYesNo_Setup(void*, uint32_t, void*);
extern void     CS_OV168_BtlYesNo_Tick(void*);
extern uint32_t CS_OV165_IsEgg_Orig(void*, void*);

#define CS_PKM_PARAM_SIZE              0xDCu   // 220 bytes
#define CS_STRBUF_MAGIC                0xB6F8D2ECu

enum {
    OV297_MODE_NORMAL            = 0,
    OV297_MODE_ASK_SWAP          = 1,
    OV297_MODE_SHOW_SWAPPED_MSG  = 2,
    OV297_MODE_SHOW_TRANSFER_ONLY = 3,
};

typedef struct {
    uint32_t mode;            // +0x00: 0=Dex+Prompt, 1=Prompt only
    void*    mon;             // +0x04: PokemonParam*
    uint32_t zukan_count;     // +0x08
    void*    box_msg;         // +0x0C: StrBuf* (transferred to Box X)
    void*    box_data;        // +0x10: BoxData*
    uint32_t dest_box;        // +0x14
    void*    game_data;       // +0x18: GameData*
    uint32_t ret;             // +0x1C: 1=YES, 0=NO
} ZukanGetParam;

typedef struct {
    void*         game_sys;       // +0x00
    void*         after_param;    // +0x04: OV 166 param ({ GameData*, BtlSetup* })
    void*         game_data;      // +0x08
    void*         box_msg;        // +0x0C: StrBuf* owned by this event
    void*         pokelist_param; // +0x10: PokeListParam*
    void*         summary_param;  // +0x14: PokeStatusParam*
    ZukanGetParam zukan_param;    // +0x18..0x38
    uint16_t      win_bgm;        // +0x38: Victory BGM saved before a real evolution fades it out
    uint16_t      pad_;
    uint32_t      caught_pkm[CS_PKM_PARAM_SIZE / 4u];  // 220 B, 4-byte aligned
    uint32_t      swapped_pkm[CS_PKM_PARAM_SIZE / 4u]; // 220 B, 4-byte aligned
} CapSwapEventWork;

typedef struct {
    CapSwapEventWork* work;
    uint16_t          dest_box;
    uint16_t          box_msg_id; // 0xB1 (someone's PC) or 0xB2 (Amanita's PC)
    uint8_t           ov166_full_party;
    uint8_t           pending;
    uint8_t           ov297_mode;
    uint8_t           in_pokelist;
} CapSwapState;

static CapSwapState g_cap_swap;

// Static BW2 GFL_StrBuf templates (UTF-16 + WordSet tag {0xF000, 0x0102, 1, 0})
// "Your party is full!\nAdd {VAR:0102} to your party?"
static const struct {
    uint16_t max_len;
    uint16_t len;
    uint32_t magic;
    uint16_t chars[44];
} kStrAskSwap = {
    44u, 43u, CS_STRBUF_MAGIC,
    {
        'Y','o','u','r',' ','p','a','r','t','y',' ','i','s',' ','f','u','l','l','!',
        0xFFFEu,
        'A','d','d',' ',
        0xF000u, 0x0102u, 0x0001u, 0x0000u,
        ' ','t','o',' ','y','o','u','r',' ','p','a','r','t','y','?',
        0xFFFFu,
    }
};

// "{VAR:0102} was added to\nyour party!"
static const struct {
    uint16_t max_len;
    uint16_t len;
    uint32_t magic;
    uint16_t chars[30];
} kStrAddedToParty = {
    30u, 29u, CS_STRBUF_MAGIC,
    {
        0xF000u, 0x0102u, 0x0001u, 0x0000u,
        ' ','w','a','s',' ','a','d','d','e','d',' ','t','o',
        0xFFFEu,
        'y','o','u','r',' ','p','a','r','t','y','!',
        0xFFFFu,
    }
};

static void copy_u32_words(uint32_t* dst, const uint32_t* src, uint32_t n_words) {
    for (uint32_t i = 0; i < n_words; i++) {
        dst[i] = src[i];
    }
}

static void zero_bytes(void* ptr, uint32_t n) {
    uint8_t* p = (uint8_t*)ptr;
    for (uint32_t i = 0; i < n; i++) {
        p[i] = 0u;
    }
}

static __attribute__((noinline)) void put_mon_in_box(void* box_data, void* pkm) {
    CS_BoxData_PutPokemon(box_data, CS_PokemonParam_GetPPP(pkm));
}

static uint32_t find_dest_box(void* box_data, uint32_t fallback_tray) {
    uint32_t tray = CS_BoxData_GetCurrentTray(box_data);
    uint32_t pos = 0u;
    if (CS_BoxData_SearchEmptySlot(box_data, &tray, &pos) != 0u) {
        return tray;
    }
    return fallback_tray;
}

static void* load_box_transfer_msg(uint32_t heap_id, uint32_t msg_id) {
    void* msg_data = CS_GFL_MsgDataCreate(0u, 2u, 441u, heap_id);
    if (!msg_data) return (void*)0;
    void* str = CS_GFL_MsgDataLoadStrbufNew(msg_data, msg_id);
    CS_GFL_MsgDataDelete(msg_data);
    return str;
}

static void free_work_box_msg(CapSwapEventWork* w) {
    if (w->box_msg) {
        CS_GFL_StrBufFree(w->box_msg);
        w->box_msg = (void*)0;
    }
}

static void launch_ov297(
    void* sub_event,
    CapSwapEventWork* w,
    void* mon,
    void* box_data,
    uint8_t ov297_mode
) {
    uint32_t dest_box = find_dest_box(box_data, g_cap_swap.dest_box);
    g_cap_swap.dest_box = (uint16_t)dest_box;
    free_work_box_msg(w);
    if (ov297_mode != OV297_MODE_SHOW_TRANSFER_ONLY) {
        w->box_msg = load_box_transfer_msg(4u, g_cap_swap.box_msg_id);
    }
    w->zukan_param.mode        = 1u;
    w->zukan_param.mon         = mon;
    w->zukan_param.zukan_count = 0u;
    w->zukan_param.box_msg     = w->box_msg;
    w->zukan_param.box_data    = box_data;
    w->zukan_param.dest_box    = dest_box;
    w->zukan_param.game_data   = w->game_data;
    w->zukan_param.ret         = 0u;
    g_cap_swap.ov297_mode      = ov297_mode;
    CS_GMEVENT_CallSubProc(sub_event, 297u, CS_OV297_PROCDATA, &w->zukan_param);
}

// ============================================================================
// GMEVENT Callback: runs OV 166 (BattleAfter) followed by full-party swap flow
// ============================================================================

static uint32_t capswap_event_callback(void* event, uint32_t* seq, void* work_raw) {
    CapSwapEventWork* w = (CapSwapEventWork*)work_raw;
    uint32_t st = *seq;

    if (st == 0u) {
        // Step 0: Run vanilla OV 166 (Dex registration, Nickname, Evolutions)
        CS_GMEVENT_CallSubProc(event, 166u, CS_OV166_PROCDATA, w->after_param);
        *seq = 1u;
        return 0u;
    }

    void* game_data = w->game_data;
    void* party = CS_GameData_GetParty(game_data);
    void* box_data = CS_GameData_GetBoxData(game_data);

    if (st == 1u) {
        // Step 1: OV 166 finished. If not a full-party capture, exit immediately.
        if (!g_cap_swap.pending) {
            g_cap_swap.work = (CapSwapEventWork*)0;
            return 1u;
        }
        // If a real post-capture evolution stopped victory BGM, resume it for the swap/storage flow.
        if (*(const volatile uint16_t*)BB2_JUKEBOX_NDS_RAM_ADDR == 0u &&
            !CS_GFL_SoundBGMIsPlaying()) {
            uint16_t bgm = w->win_bgm ? w->win_bgm : CS_SEQ_BGM_WIN1;
            CS_GFL_SoundBGMPlay((uint32_t)bgm, 0xFFFFu);
        }
        launch_ov297(event, w, w->caught_pkm, box_data, OV297_MODE_ASK_SWAP);
        *seq = 2u;
        return 0u;
    }

    if (st == 2u) {
        // Step 2: OV 297 ("Your party is full! Add <Name> to your party?") finished
        g_cap_swap.ov297_mode = OV297_MODE_NORMAL;
        free_work_box_msg(w);

        if (w->zukan_param.ret != 0u) {
            // Player chose YES: open native BW2 Party Screen (mode 18: "Deposit which Pokemon?")
            // with full native Summary screen (OV 207) support!
            void* pl_param = CS_PokeList_AllocParam(game_data, 18u, party, 4u);
            uint8_t* sum_param = (uint8_t*)CS_GFL_HeapAllocMemory(4u, 0x28u, 1u, "cs", 1u);
            if (pl_param && sum_param) {
                zero_bytes(sum_param, 0x28u);
                *(void**)(sum_param + 0x00u)    = party;
                *(void**)(sum_param + 0x08u)    = game_data;
                sum_param[0x0Cu]                = 1u; // PPT_POKEPARTY
                sum_param[0x0Du]                = 1u; // PST_MODE_NORMAL
                sum_param[0x0Eu]                = (uint8_t)CS_PokeParty_GetPkmCount(party);
                void* zukan_save                = CS_GameData_GetZukanSave(game_data);
                *(uint32_t*)(sum_param + 0x18u) = CS_ZukanSave_GetFlag(zukan_save);

                w->pokelist_param = pl_param;
                w->summary_param  = sum_param;
                g_cap_swap.in_pokelist = 1u;

                void* pl_event = CS_EventCall_PokeList(w->game_sys, (void*)0, pl_param, sum_param);
                CS_GMEVENT_CallEvent(event, pl_event);
                *seq = 3u;
                return 0u;
            }
            if (pl_param) CS_GFL_HeapFreeMemory(pl_param);
            if (sum_param) CS_GFL_HeapFreeMemory(sum_param);
        }

        // Player chose NO (or OOM fallback): deposit caught mon into PC Box
        put_mon_in_box(box_data, w->caught_pkm);
        g_cap_swap.pending = 0u;
        g_cap_swap.work = (CapSwapEventWork*)0;
        return 1u;
    }

    if (st == 3u) {
        // Step 3: Party Screen (OV 165) finished
        g_cap_swap.in_pokelist = 0u;
        uint32_t slot = *(uint32_t*)((uint8_t*)w->pokelist_param + 0x4Cu);
        CS_GFL_HeapFreeMemory(w->pokelist_param);
        CS_GFL_HeapFreeMemory(w->summary_param);
        w->pokelist_param = (void*)0;
        w->summary_param  = (void*)0;
        g_cap_swap.pending = 0u;

        if (slot < 6u) {
            // Swap party[slot] <-> caught_pkm in-place, send old party[slot] to PC Box
            void* old_ptr = CS_PokeParty_GetMemberPointer(party, slot);
            copy_u32_words(w->swapped_pkm, (const uint32_t*)old_ptr, CS_PKM_PARAM_SIZE / 4u);
            put_mon_in_box(box_data, w->swapped_pkm);
            CS_PokeParty_SetMember(party, slot, w->caught_pkm);
            CS_PokeParty_SetSlotFlag(party, slot, 1u);

            // Show "<Caught> was added to your party!" -> "<Old> was transferred to Box X!"
            launch_ov297(event, w, w->swapped_pkm, box_data, OV297_MODE_SHOW_SWAPPED_MSG);
        } else {
            // Player pressed B / CANCEL: send caught_pkm to PC Box and notify
            put_mon_in_box(box_data, w->caught_pkm);
            launch_ov297(event, w, w->caught_pkm, box_data, OV297_MODE_SHOW_TRANSFER_ONLY);
        }

        *seq = 4u;
        return 0u;
    }

    // Step 4: Confirmation OV 297 finished -> clean up and exit back to FieldEvent_Battle
    g_cap_swap.ov297_mode = OV297_MODE_NORMAL;
    free_work_box_msg(w);
    g_cap_swap.work = (CapSwapEventWork*)0;
    return 1u;
}

// ============================================================================
// Hook Entry Points (called from src/trampolines.s)
// ============================================================================

// Hook 1: OV 12 @ 0x02168C68 (replaces GMEVENT_CallSubProc(event, 166, 0x0219D6A0, afterParam))
void c_hook_capswap_ov12_after_battle(void* event, uint32_t ov_id, void* proc_data, void* after_param) {
    zero_bytes(&g_cap_swap, sizeof(g_cap_swap));
    g_cap_swap.box_msg_id = 0xB1u;

    void* game_sys = *(void**)((uint8_t*)event + 0x10u);
    void* sub_ev = CS_GMEVENT_Create(game_sys, (void*)0, (void*)capswap_event_callback, sizeof(CapSwapEventWork));
    if (!sub_ev) {
        CS_GMEVENT_CallSubProc(event, ov_id, proc_data, after_param);
        return;
    }
    CapSwapEventWork* w = (CapSwapEventWork*)CS_GMEVENT_GetWork(sub_ev);
    zero_bytes(w, sizeof(CapSwapEventWork));
    w->game_sys    = game_sys;
    w->after_param = after_param;
    w->game_data   = *(void**)after_param;
    g_cap_swap.work = w;

    CS_GMEVENT_CallEvent(event, sub_ev);
}

// Hook 2: OV 166 @ 0x0219D040 (replaces GFL_MsgDataLoadStrbufNew(msgData, 0xB1/0xB2) when party is full)
void* c_hook_capswap_ov166_load_box_msg(void* msg_data, uint32_t msg_id, void* ov166_param) {
    if (g_cap_swap.work && ov166_param) {
        void* game_data = *(void**)ov166_param;
        void* box_data  = CS_GameData_GetBoxData(game_data);
        uint32_t tray   = CS_BoxData_GetCurrentTray(box_data);
        uint32_t pos    = 0u;
        if (CS_BoxData_SearchEmptySlot(box_data, &tray, &pos) != 0u) {
            g_cap_swap.dest_box         = (uint16_t)tray;
            g_cap_swap.box_msg_id       = (uint16_t)msg_id;
            g_cap_swap.ov166_full_party = 1u;
            // Return NULL so OV 297 & OV 280 do NOT show premature "transferred to PC" message!
            return (void*)0;
        }
    }
    g_cap_swap.ov166_full_party = 0u;
    return CS_GFL_MsgDataLoadStrbufNew(msg_data, msg_id);
}

// Hook 3: OV 166 @ 0x0219D1C4 (replaces PokeParty_Add(party, caughtPkm) in State 3)
uint32_t c_hook_capswap_ov166_add_mon(void* party, void* caught_pkm) {
    if (g_cap_swap.ov166_full_party && g_cap_swap.work) {
        copy_u32_words(g_cap_swap.work->caught_pkm, (const uint32_t*)caught_pkm, CS_PKM_PARAM_SIZE / 4u);
        g_cap_swap.ov166_full_party = 0u;
        g_cap_swap.pending          = 1u;
        return 0u;
    }
    return CS_PokeParty_Add(party, caught_pkm);
}

// Hook 4: OV 297 @ 0x021F4932 (replaces GFL_WordSetFormatStrbuf(wordset, dstStrBuf, srcTemplate))
void c_hook_capswap_ov297_format_prompt(
    void* wordset,
    void* dst_strbuf,
    void* src_template,
    void* msg_work,
    void* msg_data
) {
    uint8_t mode = g_cap_swap.ov297_mode;
    if (mode == OV297_MODE_NORMAL || !g_cap_swap.work) {
        CS_GFL_WordSetFormatStrbuf(wordset, dst_strbuf, src_template);
        return;
    }

    uint8_t* mw = (uint8_t*)msg_work;
    CS_WordSet_RegisterPokeNick(wordset, 0u, g_cap_swap.work->caught_pkm);
    if (mode != OV297_MODE_SHOW_TRANSFER_ONLY) {
        // ASK_SWAP: force YES/NO even for foreign OT; SHOW_SWAPPED_MSG: no YES/NO buttons
        mw[0x48u] = (mode == OV297_MODE_ASK_SWAP) ? 0u : 1u;
        CS_GFL_WordSetFormatStrbuf(
            wordset,
            dst_strbuf,
            (void*)(mode == OV297_MODE_ASK_SWAP ? (const void*)&kStrAskSwap : (const void*)&kStrAddedToParty)
        );
        return;
    }

    // OV297_MODE_SHOW_TRANSFER_ONLY (player cancelled Party Screen)
    mw[0x48u] = 1u;
    void* box_data = *(void**)(mw + 0x0Cu);
    uint32_t dest_box = *(uint32_t*)(mw + 0x10u);
    CS_WordSet_RegisterBoxName(wordset, 1u, box_data, dest_box);
    void* tpl = CS_GFL_MsgDataLoadStrbufNew(msg_data, g_cap_swap.box_msg_id);
    if (tpl) {
        CS_GFL_WordSetFormatStrbuf(wordset, dst_strbuf, tpl);
        CS_GFL_StrBufFree(tpl);
    } else {
        CS_GFL_WordSetFormatStrbuf(wordset, dst_strbuf, src_template);
    }
}

// Hook 5: OV 297 @ 0x021F4C40 (replaces sub-tick 0x021F4D28)
// Guarantees both YES and NO buttons appear on our swap prompt even when Layer 2b Nuzlocke
// patches OV 297 @ 0x021F4DC2 for forced nicknames!
void c_hook_capswap_ov297_yesno_tick(void* msg_work) {
    if (g_cap_swap.ov297_mode == OV297_MODE_ASK_SWAP) {
        uint8_t* mw = (uint8_t*)msg_work;
        if (*(uint32_t*)(mw + 0x50u) == 2u) {
            uint32_t touch_mode = CS_GFL_UI_CheckTouchOrKey();
            mw[0x54u] = (touch_mode == 0u) ? 1u : 0u;
            uint16_t heap_id = *(uint16_t*)(mw + 0x00u);
            void* md = CS_GFL_MsgDataCreate(0u, 2u, 440u, heap_id);
            void* yesno_args[3];
            yesno_args[0] = CS_GFL_MsgDataLoadStrbufNew(md, 0u); // YES
            yesno_args[1] = CS_GFL_MsgDataLoadStrbufNew(md, 1u); // NO
            yesno_args[2] = (void*)1u;
            void* btl_yesno = *(void**)(mw + 0x58u);
            CS_OV168_BtlYesNo_Setup(btl_yesno, 4u, yesno_args);
            CS_GFL_StrBufFree(yesno_args[0]);
            CS_GFL_StrBufFree(yesno_args[1]);
            CS_GFL_MsgDataDelete(md);
            *(uint32_t*)(mw + 0x50u) = 3u;
            CS_OV168_BtlYesNo_Tick(btl_yesno);
            return;
        }
    }
    CS_OV297_SubTick_Orig(msg_work);
}

// Hook 6: OV 165 @ 0x0219BA16 (replaces isEgg check in PokeList mode 18 sub-menu)
// Allows swapping an Egg into the PC Box when party is full, while preserving Day Care behavior.
uint32_t c_hook_capswap_ov165_is_egg(void* work, void* panel) {
    if (g_cap_swap.in_pokelist) {
        return 0u;
    }
    return CS_OV165_IsEgg_Orig(work, panel);
}

// Hook 7: OV 166 @ 0x0219D200 (replaces GFL_SoundBGMFadeOut(30) in STEP_CHECK_EVOLUTIONS)
// Vanilla OV 166 fades out and kills SEQ_BGM_WIN1 whenever any party member leveled up during
// battle (even if none can evolve). With EXP-on-capture, that silenced the full-party swap flow.
void c_hook_capswap_ov166_fadeout_bgm(uint32_t frames, void* work_raw, void* prm_raw) {
    uint8_t* wk = (uint8_t*)work_raw;
    void** prm = (void**)prm_raw;
    uint32_t slot = *(uint16_t*)(wk + 0x38u);
    uint32_t mask = *(uint16_t*)(wk + 0x3Au);
    uint32_t heap_id = *(uint16_t*)(wk + 0x3Cu);
    void* game_data = prm[0];
    void* party = CS_GameData_GetParty(game_data);
    uint32_t zone_id = *(uint16_t*)((uint8_t*)prm[1] + 0x12u);
    uint32_t season = CS_GameData_GetSeason(game_data);

    for (; mask != 0u; mask >>= 1, slot++) {
        if ((mask & 1u) &&
            CS_CheckEvolveSpecies(party, CS_PokeParty_GetMemberPointer(party, slot),
                                  0u, zone_id, season, (void*)0, heap_id) != 0u) {
            uint32_t cur_bgm = CS_GFL_SoundBGMGetID();
            if (g_cap_swap.work && cur_bgm != 0u && cur_bgm != 0xFFFFu) {
                g_cap_swap.work->win_bgm = (uint16_t)cur_bgm;
            }
            CS_GFL_SoundBGMFadeOut(frames);
            return;
        }
    }

    *(uint16_t*)(wk + 0x3Au) = 0u; // work->evolveMask = 0
    *(uint32_t*)(wk + 0x44u) = 1u; // work->musicDone = 1
}
