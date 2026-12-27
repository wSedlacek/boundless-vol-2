#include "bw2_addrs.h"

BW2_THUMB(B2_InitSaveBlkCallbacks, fn_void_ptr);
BW2_THUMB(B2_EraseSave, fn_void_ptr);
BW2_THUMB(B2_G3DActor_SetAnimFrame, fn_void_ptr_u32_ptr);
BW2_THUMB(B2_FieldScriptEnv_GetScriptWork, fn_ptr_ptr);

// ============================================================================
// Feature: Stability & Engine Bugfix Hooks (Backported from 3DS port -> DS)
//   1. OV 287 Battle Party Summary pixel-measured word-wrapping (ability & move descs)
//   2. SaveControl_InitNewGame / SaveControl_Erase: zero B2DEXEXT & B2DEXNAV RAM
//   3. OV 36 FieldPropAnimController_Dynamic_Update: non-NULL &zero_fx32 frame ptr
//   4. OV 36 FindScriptActor(SCRIPT_ACTOR_SELF): return ScriptWork_GetParentActor
// ============================================================================

static void copy_bytes(void* dst, const void* src, uint32_t n) {
    uint8_t* d = (uint8_t*)dst;
    const uint8_t* s = (const uint8_t*)src;
    for (uint32_t i = 0u; i < n; ++i) {
        d[i] = s[i];
        __asm__ volatile("" ::: "memory");
    }
}

static void mem_fill8(void* dst, uint8_t val, uint32_t n) {
    uint8_t* d = (uint8_t*)dst;
    for (uint32_t i = 0u; i < n; ++i) {
        d[i] = val;
        __asm__ volatile("" ::: "memory");
    }
}

// OV 166 checks Burmy's terrain after every battle. The full a/1/5/1[0]
// table can overflow the 4 KiB return heap, so read just the stage ID.
uint32_t c_hook_battle_end_burmy_terrain(const uint32_t* background) {
    uint8_t terrain;
    uint32_t offset = background[0] * 44u + 22u + background[1];
    B2_ArcSys_ReadDataOffset(&terrain, 0x97u, 0u, offset, 1u);
    return terrain;
}

static void* battle_party_wrap_string(void* str, void* font, uint32_t maxWidth, uint32_t heapId) {
    if (!str || !font || maxWidth < 16u) {
        return str;
    }
    const uint16_t* src = B2_GFL_StringBufGetStringPtr(str);
    const uint16_t term = 0xFFFFu;
    const uint16_t cmdIdent = 0xF000u;
    const uint16_t chNewline = 0xFFFEu;

    uint32_t lineW = 0u;
    uint32_t needsWrap = 0u;
    const uint16_t* p = src;
    while (*p != term) {
        if (*p == cmdIdent) {
            p += 3u + p[2];
            continue;
        }
        if (*p == chNewline) {
            lineW = 0u;
            p++;
            continue;
        }
        lineW += B2_GFL_FontGetCharWidth(font, *p);
        if (lineW > maxWidth) {
            needsWrap = 1u;
            break;
        }
        p++;
    }
    if (!needsWrap) {
        return str;
    }

    uint16_t out[256];
    const uint32_t cap = 256u;
    uint32_t outLen = 0u;
    int32_t lastSpaceOut = -1;
    uint32_t widthAfterSpace = 0u;
    uint32_t curLineW = 0u;

    p = src;
    while (*p != term && outLen + 2u < cap) {
        if (*p == cmdIdent) {
            uint32_t cmdLen = 3u + p[2];
            for (uint32_t k = 0u; k < cmdLen && outLen + 2u < cap; ++k) {
                out[outLen++] = p[k];
            }
            p += cmdLen;
            continue;
        }
        uint16_t ch = (*p == chNewline) ? (uint16_t)' ' : *p;
        if (ch == (uint16_t)' ') {
            if (curLineW == 0u || (outLen > 0u && out[outLen - 1u] == (uint16_t)' ')) {
                p++;
                continue;
            }
            lastSpaceOut = (int32_t)outLen;
            widthAfterSpace = 0u;
            uint32_t cw = B2_GFL_FontGetCharWidth(font, ch);
            out[outLen++] = ch;
            curLineW += cw;
            p++;
            continue;
        }
        uint32_t cw = B2_GFL_FontGetCharWidth(font, ch);
        if (curLineW + cw > maxWidth && curLineW > 0u) {
            if (lastSpaceOut >= 0) {
                out[lastSpaceOut] = chNewline;
                curLineW = widthAfterSpace;
                lastSpaceOut = -1;
                widthAfterSpace = 0u;
            } else {
                out[outLen++] = chNewline;
                curLineW = 0u;
            }
        }
        out[outLen++] = ch;
        curLineW += cw;
        if (lastSpaceOut >= 0) {
            widthAfterSpace += cw;
        }
        p++;
    }
    out[outLen] = term;
    void* wrapped = B2_GFL_StringBufCreate(outLen + 1u, heapId);
    if (wrapped) {
        B2_GFL_StringBufLoadString(wrapped, out);
        B2_GFL_StrBufFree(str);
        return wrapped;
    }
    return str;
}

__attribute__((used))
void* c_hook_ov287_load_wrap_ability_desc(void* msgData, uint32_t abilityId, uint8_t* work) {
    void* str = B2_GFL_MsgDataLoadStrbufNew(msgData, abilityId);
    uint8_t* param = *(uint8_t**)work;
    void* font = *(void**)(param + 0x0Cu);
    uint32_t heapId = *(uint16_t*)(param + 0x10u);
    void* win = *(void**)(work + 0x1F80u);
    uint32_t maxWidth = B2_BmpWindow_GetSizeX(win) * 8u - 4u;
    return battle_party_wrap_string(str, font, maxWidth, heapId);
}

__attribute__((used))
void* c_hook_ov287_load_wrap_move_desc(void* msgData, uint32_t msgId, uint8_t* work, uint32_t windowIdx) {
    void* str = B2_GFL_MsgDataLoadStrbufNew(msgData, msgId);
    uint8_t* param = *(uint8_t**)work;
    void* font = *(void**)(param + 0x0Cu);
    uint32_t heapId = *(uint16_t*)(param + 0x10u);
    void* win = *(void**)(work + 0x1F70u + (windowIdx << 3));
    uint32_t maxWidth = B2_BmpWindow_GetSizeX(win) * 8u - 4u;
    return battle_party_wrap_string(str, font, maxWidth, heapId);
}

static void bb2_reset_ext_save_ram(void* sv, uint32_t markFresh) {
    // Matches BB2 v1.1.0 AL[4] @ 0x02203CF0..0x02203DA4 fresh-state initialization
    uint32_t* aux = (uint32_t*)0x022088C4u;
    uint32_t* ext = (uint32_t*)0x02209510u;
    aux[0x58u >> 2] += 1u; // load_generation++

    mem_fill8((void*)0x02209538u, 0u, 0x0080u); // B2DEXEXT header
    mem_fill8((void*)0x02209638u, 0u, 0x2722u); // B2DEXEXT payload
    mem_fill8((void*)0x0220C3B4u, 0u, 0x0180u);
    mem_fill8((void*)0x0220C29Cu, 0u, 0x0118u);
    aux[0] = 0u;
    aux[1] = 0u;
    mem_fill8((void*)0x022088CCu, 0u, 0x0040u);
    aux[0x48u >> 2] = 0u;
    aux[0x4Cu >> 2] = 0u;
    aux[0x50u >> 2] = 0u;
    aux[0x54u >> 2] = 0u;
    mem_fill8((void*)0x0220C11Cu, 0u, 0x0180u);
    mem_fill8((void*)0x0220BEDCu, 0u, 0x0240u);
    mem_fill8((void*)0x0220BE5Cu, 0u, 0x0080u);
    mem_fill8((void*)0x02208B04u, 0u, 0x0A0Cu); // B2DEXNAV RAM

    copy_bytes((void*)0x02209538u, (const void*)0x02207DB0u, 8u);   // "B2DEXEXT"
    ext[0x30u >> 2] = 0x00800001u;
    *(uint32_t*)0x02209544u = 0x000044E0u;
    *(uint32_t*)0x02209548u = 0x00001000u;
    copy_bytes((void*)0x0220955Cu, (const void*)0x02207DB8u, 16u);  // salt
    mem_fill8((void*)0x02209D62u, 0xFFu, 0x09A0u);

    if (markFresh) {
        ext[0x00u >> 2] = (uint32_t)sv;
        ext[0x1Cu >> 2] = 0x000044E0u;
        ext[0x0Cu >> 2] = 1u;
        ext[0x10u >> 2] = 0u;
        ext[0x08u >> 2] = 0u;
        ext[0x04u >> 2] = 2u;
    } else {
        ext[0x04u >> 2] = 0u;
        ext[0x08u >> 2] = 0u;
        ext[0x10u >> 2] = 0u;
    }
}

__attribute__((used))
void c_hook_save_init_new_game(void* sv) {
    bb2_reset_ext_save_ram(sv, 1u);
    B2_InitSaveBlkCallbacks(sv); // initSaveBlkCallbacks
}

__attribute__((used))
void c_hook_save_erase(void* saveCtrl) {
    B2_EraseSave(saveCtrl); // BB2 v1.1.0 flash erase + SaveData_Erase
    bb2_reset_ext_save_ram((void*)0, 0u);
}

__attribute__((used))
void c_hook_g3d_set_anim_frame_zero(void* actor, uint32_t idx, void* framePtr) {
    int32_t zero = 0;
    B2_G3DActor_SetAnimFrame(actor, idx, framePtr ? framePtr : &zero);
}

__attribute__((used))
void* c_hook_find_script_actor_self(void* env) {
    void* work = B2_FieldScriptEnv_GetScriptWork(env); // FieldScriptEnv_GetScriptWork
    if (!work) {
        return (void*)0;
    }
    return *(void**)((uint8_t*)work + 8u); // ScriptWork_GetParentActor
}
