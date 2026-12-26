// ============================================================================
// Feature: Field HMs Without Teaching (Requires HM + Outside-Battle Ability + Compatible Team Mon)
//
// Hooks:
//   - OV 12 @ 0x02156860 (ScriptCommand_Pokemon_PokemonPartyHasMoveAny)
//   - AL[4] @ 0x02219458 (Surf/Waterfall GameData_FindPartyPkmByMove wrapper)
//   - OV 12 @ 0x0215BFDE (FieldAppCall_CreateTownMapParam Fly check)
//   - OV 165 @ 0x0219D9B8 (PokemonList_GetHMResult: omit overworld-activated field moves)
//   - OV 165 @ 0x0219FB5C (PokemonListMenu_Open: append usable untaught menu-only HMs)
//   - OV 165 @ 0x0219CEE4 (PokemonList_DoMenuItem: dispatch untaught HM selection)
//   - ARM9 @ 0x0203600C (doesPkmHaveTmMove: allow trading Pokemon with HM moves)
//   - OV 207 @ 0x021B97D2 (PokemonStatusSkill_HandleKeys: standalone SELECT move forgetting)
// ============================================================================

#include "bw2_addrs.h"
#include "hm_field_policy.h"
#include <stdbool.h>
#include <stdint.h>

#define HM_PKM_PARAM_MOVE1   0x36u
#define HM_PKM_PARAM_PP1     0x3Au
#define HM_PKM_PARAM_PP_UP1  0x3Eu
#define HM_PKM_PARAM_IS_EGG  0x4Cu
#define HM_HEAP_GAME_EVENT   4u
#define HM_TM_INDEX_NONE     0xFFu
#define HM_PARTY_MENU_MAX    8u
#define HM_TEXT_BANK_MOVES   403u /* 0x193 TEXT_BANK_MOVE_NAMES */
#define HM_PAD_A             0x0001u
#define HM_PAD_B             0x0002u
#define HM_PAD_SELECT        0x0004u
#define HM_PAD_DPAD          0x00F0u
#define HM_SE_DECIDE1        0x054Cu
#define HM_SE_DECIDE2        0x054Du
#define HM_SE_CANCEL1        0x0551u
#define HM_SE_BEEP           0x0557u
#define HM_PRINT_COLOR_WHITE 0x3C40u /* PRINT_COLOR(15, 2, 0) */

extern void    *HM_GameData_GetParty(void *gameData);
extern void    *HM_GameData_GetBag(void *gameData);
extern uint32_t HM_BagSave_CheckAmount(void *bag, uint16_t item, uint16_t count, uint32_t heapId);
extern uint8_t  HM_PML_ItemGetTMBitMask(uint16_t item);
extern uint32_t HM_CanPkmLearnTM(void *pkm, uint8_t tmBit);
extern uint16_t *HM_OV12_ScriptReadVar(void *vm, void *env);
extern uint16_t HM_OV12_ScriptReadAny(void *vm, void *env);
extern void    *HM_OV12_FieldScriptEnv_GetGameData(void *env);
extern uint32_t HM_OV12_CheckAllowHMEvent(uint32_t kind, void *action);
extern uint32_t HM_OV12_EventFly_Check(void *action);
extern void     HM_AL4_PartyListMenu_SetItems(void *work, void *menu, const uint32_t *items);
extern void     HM_COL_PartyList_DoMenuItem(void *work);
extern uint32_t HM_OV207_SkillHandleKeys(void *work, void *skill);
extern void    *HM_OV207_GetBoxPkm(void *work);
extern void     HM_OV207_SetDecrypted(void *work, uint32_t decrypt);
extern void     HM_OV207_SelectMove(void *work, void *skill, uint8_t slot, uint32_t force);
extern void     HM_OV207_LoadPlate(void *work, void *skill, void *plate);
extern void     HM_OV207_UnloadPlate(void *work, void *skill, void *plate);
extern void     HM_OV207_GetPlatePos(void *plate, void *pos);
extern void     HM_OV207_SetPlateAnim(void *plate, uint32_t anim);
extern uint32_t HM_PML_PkmGetParam(void *pkm, uint32_t param, void *buf);
extern void     HM_PML_PkmSetParam(void *pkm, uint32_t param, uint32_t val);
extern void     HM_PML_PkmSetMove(void *pkm, uint16_t move, uint8_t slot);
extern uint32_t HM_HID_GetPressedKeys(void);
extern void     HM_SoundSEPlay(uint32_t se);
extern void     HM_CellActor_SetSurfacePos(void *actor, const void *pos, uint32_t surface);
extern void     HM_CellActor_SetVisible(void *actor, uint32_t visible);
extern void     HM_CellActor_RestartAnim(void *actor);
extern void     HM_PrintQueue_PrintColor(void *pq, void *bmp, uint32_t x, uint32_t y, void *str, void *font, uint32_t color);

typedef struct {
    void    *party;
    void    *bag;
    uint32_t heap_id;
} HmNdsPartyCtx;

static bool nds_hm_has_item(void *vctx, uint16_t item_id)
{
    HmNdsPartyCtx *ctx = (HmNdsPartyCtx *)vctx;
    if (ctx->bag == (void *)0) {
        return false;
    }
    return HM_BagSave_CheckAmount(ctx->bag, item_id, 1u, ctx->heap_id) != 0u;
}

static bool nds_hm_knows_move(void *vctx, uint32_t slot, uint16_t move_id)
{
    HmNdsPartyCtx *ctx = (HmNdsPartyCtx *)vctx;
    void *pkm = B2_PokeParty_GetPkm(ctx->party, slot);
    if (pkm == (void *)0 || B2_PokePara_GetParam(pkm, HM_PKM_PARAM_IS_EGG, 0u) != 0u) {
        return false;
    }
    for (uint32_t s = 0u; s < 4u; ++s) {
        if (B2_PokePara_GetParam(pkm, HM_PKM_PARAM_MOVE1 + s, 0u) == move_id) {
            return true;
        }
    }
    return false;
}

static bool nds_hm_can_learn_pkm(void *pkm, uint16_t item_id)
{
    if (pkm == (void *)0 || B2_PokePara_GetParam(pkm, HM_PKM_PARAM_IS_EGG, 0u) != 0u) {
        return false;
    }
    uint8_t tm = HM_PML_ItemGetTMBitMask(item_id);
    if (tm == HM_TM_INDEX_NONE) {
        return false;
    }
    return HM_CanPkmLearnTM(pkm, tm) != 0u;
}

static bool nds_hm_can_learn_slot(void *vctx, uint32_t slot, uint16_t item_id)
{
    HmNdsPartyCtx *ctx = (HmNdsPartyCtx *)vctx;
    void *pkm = B2_PokeParty_GetPkm(ctx->party, slot);
    return nds_hm_can_learn_pkm(pkm, item_id);
}

uint32_t c_hook_hm_find_party_user(void *gameData, uint32_t move_id)
{
    if (gameData == (void *)0) {
        return HM_FIELD_PARTY_NONE;
    }
    void *party = HM_GameData_GetParty(gameData);
    if (party == (void *)0) {
        return HM_FIELD_PARTY_NONE;
    }
    uint32_t count = B2_PokeParty_GetPkmCount(party);
    HmNdsPartyCtx ctx = {
        .party = party,
        .bag = HM_GameData_GetBag(gameData),
        .heap_id = HM_HEAP_GAME_EVENT,
    };
    return hm_field_find_party_slot(
        count,
        (uint16_t)move_id,
        true,
        nds_hm_has_item,
        nds_hm_knows_move,
        nds_hm_can_learn_slot,
        &ctx);
}

uint32_t c_hook_hm_script_party_has_move_any(void *vm, void *env)
{
    uint16_t *result = HM_OV12_ScriptReadVar(vm, env);
    uint16_t move = HM_OV12_ScriptReadAny(vm, env);
    void *gameData = HM_OV12_FieldScriptEnv_GetGameData(env);
    *result = (uint16_t)c_hook_hm_find_party_user(gameData, move);
    return 0u;
}

void c_hook_hm_townmap_fly(void *work, void *param)
{
    uint8_t *wk = (uint8_t *)work;
    uint8_t *pm = (uint8_t *)param;
    uint8_t *input = *(uint8_t **)(wk + 0x18u);
    uint32_t appId = *(uint32_t *)(input + 0x10u);
    uint32_t mode = 1u; /* TOWNMAP_MODE_VIEW */

    if (appId == 0u) { /* FIELD_APP_PARTY_LIST */
        mode = 0u; /* TOWNMAP_MODE_FLY */
    } else if (HM_OV12_EventFly_Check(wk + 0x54u) == 0u) {
        void *gsys = *(void **)(pm + 0x14u);
        void *gameData = B2_GameSys_GetGameData(gsys);
        if (c_hook_hm_find_party_user(gameData, HM_FIELD_MOVE_FLY) != HM_FIELD_PARTY_NONE) {
            mode = 0u; /* TOWNMAP_MODE_FLY */
        }
    }
    *(uint32_t *)(pm + 0x00u) = mode;
}

typedef struct {
    void    *pkm;
    void    *bag;
    void    *action;
    uint32_t heap_id;
} HmNdsMenuCtx;

static bool nds_menu_has_item(void *vctx, uint16_t item_id)
{
    HmNdsMenuCtx *ctx = (HmNdsMenuCtx *)vctx;
    if (ctx->bag == (void *)0) {
        return false;
    }
    return HM_BagSave_CheckAmount(ctx->bag, item_id, 1u, ctx->heap_id) != 0u;
}

static bool nds_menu_can_learn(void *vctx, uint16_t item_id)
{
    HmNdsMenuCtx *ctx = (HmNdsMenuCtx *)vctx;
    return nds_hm_can_learn_pkm(ctx->pkm, item_id);
}

static bool nds_menu_can_use_here(void *vctx, uint32_t kind)
{
    HmNdsMenuCtx *ctx = (HmNdsMenuCtx *)vctx;
    return HM_OV12_CheckAllowHMEvent(kind, ctx->action) == 0u;
}

typedef struct {
    void    *str;
    uint16_t color;
    uint16_t pad;
    uint32_t type;
} NdsAppTaskMenuItem;

void c_hook_hm_party_menu_set_items(void *work, void *menu, const uint32_t *items)
{
    HM_AL4_PartyListMenu_SetItems(work, menu, items);

    uint8_t *wk = (uint8_t *)work;
    uint8_t *mn = (uint8_t *)menu;
    uint8_t *param = *(uint8_t **)(wk + 0x28Cu);
    void *pkm = *(void **)(wk + 0x3Cu);
    if (param == (uint8_t *)0 || pkm == (void *)0) {
        return;
    }
    if (*(uint32_t *)(param + 0x44u) != 0u) { /* PARTY_LIST_MODE_FIELD */
        return;
    }
    /* Only augment the primary Pokemon menu that requests PARTY_LIST_MENU_FIELD_MOVES (1). */
    bool has_field_moves = false;
    for (uint32_t i = 0u; i < HM_PARTY_MENU_MAX; ++i) {
        uint32_t it = items[i];
        if (it == 16u) { /* PARTY_LIST_MENU_END */
            break;
        }
        if (it == 1u) { /* PARTY_LIST_MENU_FIELD_MOVES */
            has_field_moves = true;
            break;
        }
    }
    if (!has_field_moves) {
        return;
    }

    uint32_t cur_count = mn[0];
    if (cur_count >= HM_PARTY_MENU_MAX) {
        return;
    }

    uint16_t known[4];
    for (uint32_t s = 0u; s < 4u; ++s) {
        known[s] = (uint16_t)B2_PokePara_GetParam(pkm, HM_PKM_PARAM_MOVE1 + s, 0u);
    }
    bool is_egg = B2_PokePara_GetParam(pkm, HM_PKM_PARAM_IS_EGG, 0u) != 0u;
    uint16_t heap_id = *(uint16_t *)(wk + 0x00u);

    HmNdsMenuCtx ctx = {
        .pkm = pkm,
        .bag = *(void **)(param + 0x04u),
        .action = param + 0x2Cu,
        .heap_id = heap_id,
    };
    uint16_t added[6];
    uint32_t n_add = hm_field_collect_party_menu_items(
        is_egg, known, HM_PARTY_MENU_MAX - cur_count,
        nds_menu_has_item, nds_menu_can_learn, nds_menu_can_use_here,
        &ctx, added);
    if (n_add == 0u) {
        return;
    }

    uint16_t *menu_items = (uint16_t *)(mn + 0x02u);
    NdsAppTaskMenuItem *entries = (NdsAppTaskMenuItem *)(mn + 0x14u);

    /* Insert directly after Summary (0) and any known field moves (16..19). */
    uint32_t insert_pos = 0u;
    if (insert_pos < cur_count && menu_items[insert_pos] == 0u) {
        ++insert_pos;
    }
    while (insert_pos < cur_count && menu_items[insert_pos] >= 16u && menu_items[insert_pos] <= 19u) {
        ++insert_pos;
    }

    for (uint32_t j = cur_count; j > insert_pos; --j) {
        menu_items[j - 1u + n_add] = menu_items[j - 1u];
        entries[j - 1u + n_add] = entries[j - 1u];
    }

    void *move_names = B2_GFL_MsgDataCreate(0u, 2u, HM_TEXT_BANK_MOVES, heap_id);
    for (uint32_t k = 0u; k < n_add; ++k) {
        uint16_t mv = hm_field_party_menu_move(added[k]);
        menu_items[insert_pos + k] = added[k];
        entries[insert_pos + k].str = B2_GFL_MsgDataLoadStrbufNew(move_names, mv);
        entries[insert_pos + k].color = 0x35E0u;
        entries[insert_pos + k].pad = 0u;
        entries[insert_pos + k].type = 0u;
    }
    B2_GFL_MsgDataDelete(move_names);
    mn[0] = (uint8_t)(cur_count + n_add);
}

uint32_t c_hook_hm_party_get_hm_result(void *pkm, uint32_t slot)
{
    uint32_t move = B2_PokePara_GetParam(pkm, HM_PKM_PARAM_MOVE1 + (slot & 0xFFu), 0u);
    return hm_field_party_menu_known_move_result((uint16_t)move);
}

void c_hook_hm_party_do_menu_item(void *work)
{
    uint8_t *wk = (uint8_t *)work;
    uint32_t menu_item = *(uint32_t *)(wk + 0x40u);
    uint32_t hm_res = hm_field_party_menu_result(menu_item);
    if (hm_res != 0u) {
        uint8_t *param = *(uint8_t **)(wk + 0x28Cu);
        uint32_t kind = menu_item - HM_FIELD_PARTY_MENU_BASE;
        if (param != (uint8_t *)0 && HM_OV12_CheckAllowHMEvent(kind, param + 0x2Cu) == 0u) {
            wk[0x0Cu] = 19u; /* PARTY_LIST_STATE_EXIT_WAIT_BUTTON */
            *(uint32_t *)(param + 0x4Cu) = *(uint32_t *)(wk + 0x30u); /* cursorPos */
            *(uint32_t *)(param + 0x50u) = hm_res;
            return;
        }
        wk[0x0Cu] = 2u; /* PARTY_LIST_STATE_SELECT */
        *(void **)(wk + 0x3Cu) = (void *)0;
        return;
    }
    HM_COL_PartyList_DoMenuItem(work);
}

static void *s_summary_forget_skill;
static uint8_t s_summary_forget_slot = 0xFFu;
static uint8_t s_summary_hint_cursor = 0xFFu;

static void nds_summary_set_msg(uint8_t *wk, uint8_t *sk, const char *ascii)
{
    void *win = *(void **)(sk + 0x8Cu);
    void *bmp = B2_BmpWindow_GetBitmap(win);
    B2_GFL_BitmapFill(bmp, 0u);
    if (ascii != (const char *)0) {
        uint16_t utf16[48];
        uint32_t n = 0u;
        while (ascii[n] != '\0' && n < 47u) {
            utf16[n] = (uint16_t)(uint8_t)ascii[n];
            ++n;
        }
        utf16[n] = 0xFFFFu;
        uint16_t heap_id = *(uint16_t *)(wk + 0x00u);
        void *str = B2_GFL_StringBufCreate(n + 2u, heap_id);
        B2_GFL_StringBufLoadString(str, utf16);
        void *pq = *(void **)(wk + 0x84u);
        void *font = *(void **)(wk + 0x80u);
        HM_PrintQueue_PrintColor(pq, bmp, 0u, 0u, str, font, HM_PRINT_COLOR_WHITE);
        B2_GFL_StrBufFree(str);
    }
    *(uint32_t *)(sk + 0x0Cu) = 1u; /* skill->redrawMessage = TRUE */
}

static void nds_summary_read_moves(void *pkm, uint16_t out[4])
{
    for (uint32_t i = 0u; i < 4u; ++i) {
        out[i] = (uint16_t)HM_PML_PkmGetParam(pkm, HM_PKM_PARAM_MOVE1 + i, (void *)0);
    }
}

uint32_t c_hook_hm_summary_skill_keys(void *work, void *skill)
{
    uint8_t *wk = (uint8_t *)work;
    uint8_t *sk = (uint8_t *)skill;
    uint8_t *param = *(uint8_t **)(wk + 0x08u);
    uint8_t mode = (param != (uint8_t *)0) ? param[0x0Du] : 6u;
    uint32_t is_egg = *(uint32_t *)(wk + 0x38u);
    uint32_t input_enabled = *(uint32_t *)(wk + 0x44u);
    uint32_t is_swapping = *(uint32_t *)(sk + 0x14u);
    uint32_t is_dragging = *(uint32_t *)(sk + 0x1Cu);

    if (s_summary_forget_skill != skill || mode != 0u || is_egg != 0u ||
        input_enabled != 0u || is_swapping != 0u || is_dragging != 0u) {
        if (s_summary_forget_skill == skill && s_summary_forget_slot < 4u) {
            HM_CellActor_SetVisible(*(void **)(sk + 0x9Cu), 0u);
        }
        if (s_summary_forget_skill == skill && s_summary_hint_cursor != 0xFFu &&
            input_enabled == 0u && (is_swapping != 0u || is_dragging != 0u)) {
            nds_summary_set_msg(wk, sk, (const char *)0);
        }
        s_summary_forget_skill = skill;
        s_summary_forget_slot = 0xFFu;
        s_summary_hint_cursor = 0xFFu;
        return HM_OV207_SkillHandleKeys(work, skill);
    }

    void *pkm = HM_OV207_GetBoxPkm(work);
    uint16_t moves[4];
    nds_summary_read_moves(pkm, moves);
    uint8_t cursor = sk[0x29u];
    uint32_t pressed = HM_HID_GetPressedKeys();

    if (s_summary_forget_slot < 4u) {
        if ((pressed & (HM_PAD_A | HM_PAD_SELECT)) != 0u) {
            uint8_t del_slot = s_summary_forget_slot;
            HM_OV207_SetDecrypted(work, 1u);
            for (uint32_t i = del_slot; i < 3u; ++i) {
                uint32_t mv = HM_PML_PkmGetParam(pkm, HM_PKM_PARAM_MOVE1 + i + 1u, (void *)0);
                uint32_t pp = HM_PML_PkmGetParam(pkm, HM_PKM_PARAM_PP1 + i + 1u, (void *)0);
                uint32_t ppu = HM_PML_PkmGetParam(pkm, HM_PKM_PARAM_PP_UP1 + i + 1u, (void *)0);
                HM_PML_PkmSetMove(pkm, (uint16_t)mv, (uint8_t)i);
                HM_PML_PkmSetParam(pkm, HM_PKM_PARAM_PP1 + i, pp);
                HM_PML_PkmSetParam(pkm, HM_PKM_PARAM_PP_UP1 + i, ppu);
            }
            HM_PML_PkmSetMove(pkm, 0u, 3u);
            HM_OV207_SetDecrypted(work, 0u);

            nds_summary_read_moves(pkm, moves);
            uint8_t new_cursor = hm_field_post_forget_cursor(moves, del_slot);

            for (uint32_t i = del_slot; i < 4u; ++i) {
                void *plate = sk + 0xB0u + i * 24u;
                HM_OV207_UnloadPlate(work, skill, plate);
                HM_OV207_LoadPlate(work, skill, plate);
            }
            for (uint32_t i = 0u; i < 4u; ++i) {
                HM_OV207_SetPlateAnim(sk + 0xB0u + i * 24u, 0u);
            }
            HM_CellActor_SetVisible(*(void **)(sk + 0x9Cu), 0u);
            s_summary_forget_slot = 0xFFu;
            s_summary_hint_cursor = 0xFFu;
            sk[0x29u] = 0xFFu;
            HM_OV207_SelectMove(work, skill, new_cursor, 1u);
            HM_SoundSEPlay(HM_SE_DECIDE2);
            return 1u;
        }
        if ((pressed & (HM_PAD_B | HM_PAD_DPAD)) != 0u) {
            void *plate = sk + 0xB0u + (uint32_t)s_summary_forget_slot * 24u;
            HM_CellActor_SetVisible(*(void **)(sk + 0x9Cu), 0u);
            HM_OV207_SetPlateAnim(plate, 1u); /* PLATE_ANIM_SELECTED */
            s_summary_forget_slot = 0xFFu;
            s_summary_hint_cursor = 0xFFu;
            nds_summary_set_msg(wk, sk, (const char *)0);
            HM_SoundSEPlay(HM_SE_CANCEL1);
            return 1u;
        }
        return 1u;
    }

    if (cursor < 4u && s_summary_hint_cursor != cursor) {
        s_summary_hint_cursor = cursor;
        if (hm_field_can_forget_move_slot(moves, cursor)) {
            nds_summary_set_msg(wk, sk, "SELECT: Forget Move");
        } else {
            nds_summary_set_msg(wk, sk, (const char *)0);
        }
    }

    if (pressed == HM_PAD_SELECT && cursor < 4u) {
        if (!hm_field_can_forget_move_slot(moves, cursor)) {
            HM_SoundSEPlay(HM_SE_BEEP);
            return 1u;
        }
        int16_t pos[2];
        void *plate = sk + 0xB0u + (uint32_t)cursor * 24u;
        void *held_actor = *(void **)(sk + 0x9Cu);
        wk[0x1Cu] = 0u; /* work->isTouch = FALSE */
        s_summary_forget_slot = cursor;
        HM_OV207_SetPlateAnim(plate, 2u); /* PLATE_ANIM_HELD */
        HM_OV207_GetPlatePos(plate, pos);
        HM_CellActor_SetSurfacePos(held_actor, pos, 0u);
        HM_CellActor_SetVisible(held_actor, 1u);
        HM_CellActor_RestartAnim(held_actor);
        nds_summary_set_msg(wk, sk, "Forget move?  A: Yes  B: No");
        HM_SoundSEPlay(HM_SE_DECIDE1);
        return 1u;
    }

    return HM_OV207_SkillHandleKeys(work, skill);
}
