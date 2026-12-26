#include "bb2_hm_field.h"

#include "app/party_list/party_list.h"
#include "constants/moves.h"
#include "constants/pokemon.h"
#include "field/event/event_hm_event.h"
#include "pml/pml_item.h"
#include "pml/pml_pokemon_party.h"
#include "system/game/game_data.h"
#include "system/save_data/save_data_bag.h"

typedef struct {
    PokemonParty *party;
    BagSave *bag;
    HeapID heapId;
} Bb2HmPartyCtx;

static bool bb2_hm_has_item(void *vctx, uint16_t itemId)
{
    Bb2HmPartyCtx *ctx = (Bb2HmPartyCtx *)vctx;
    if (ctx->bag == NULL) {
        return false;
    }
    return BagSave_CheckAmount(ctx->bag, itemId, 1, ctx->heapId) != FALSE;
}

static bool bb2_hm_knows_move(void *vctx, uint32_t slot, uint16_t moveId)
{
    Bb2HmPartyCtx *ctx = (Bb2HmPartyCtx *)vctx;
    PartyPkm *pkm = PokemonParty_GetPkm(ctx->party, (int)slot);
    if (pkm == NULL || PokemonParty_GetParam(pkm, PKM_PARAM_IS_EGG, NULL) != FALSE) {
        return false;
    }
    for (u32 s = 0u; s < 4u; ++s) {
        if (PokemonParty_GetParam(pkm, PKM_PARAM_MOVE1 + s, NULL) == moveId) {
            return true;
        }
    }
    return false;
}

static bool bb2_hm_can_learn_pkm(PartyPkm *pkm, uint16_t itemId)
{
    if (pkm == NULL || PokemonParty_GetParam(pkm, PKM_PARAM_IS_EGG, NULL) != FALSE) {
        return false;
    }
    u8 tm = PML_ItemGetTMBitMask(itemId);
    if (tm == ITEM_TM_HM_NONE) {
        return false;
    }
    return canPkmLearnTM_Wrapper(pkm, tm) != FALSE;
}

static bool bb2_hm_can_learn_slot(void *vctx, uint32_t slot, uint16_t itemId)
{
    Bb2HmPartyCtx *ctx = (Bb2HmPartyCtx *)vctx;
    PartyPkm *pkm = PokemonParty_GetPkm(ctx->party, (int)slot);
    return bb2_hm_can_learn_pkm(pkm, itemId);
}

u32 bb2_hm_find_party_user(GameData *gameData, u16 move, HeapID heapId)
{
    if (gameData == NULL) {
        return PARTY_SIZE;
    }
    PokemonParty *party = GameData_GetParty(gameData);
    if (party == NULL) {
        return PARTY_SIZE;
    }
    int count = PokemonParty_GetPkmCount(party);
    if (count <= 0) {
        return PARTY_SIZE;
    }
    Bb2HmPartyCtx ctx;
    ctx.party = party;
    ctx.bag = GameData_GetBag(gameData);
    ctx.heapId = heapId;
    return hm_field_find_party_slot(
        (uint32_t)count,
        move,
        true,
        bb2_hm_has_item,
        bb2_hm_knows_move,
        bb2_hm_can_learn_slot,
        &ctx);
}

BOOL bb2_hm_can_fly_from_town_map(GameData *gameData, HeapID heapId)
{
    return bb2_hm_find_party_user(gameData, MOVE_FLY, heapId) != PARTY_SIZE ? TRUE : FALSE;
}

typedef struct {
    PartyPkm *pkm;
    BagSave *bag;
    PlayerActionPossibilities *action;
    HeapID heapId;
} Bb2HmMenuCtx;

static bool bb2_hm_menu_has_item(void *vctx, uint16_t itemId)
{
    Bb2HmMenuCtx *ctx = (Bb2HmMenuCtx *)vctx;
    if (ctx->bag == NULL) {
        return false;
    }
    return BagSave_CheckAmount(ctx->bag, itemId, 1, ctx->heapId) != FALSE;
}

static bool bb2_hm_menu_can_learn(void *vctx, uint16_t itemId)
{
    Bb2HmMenuCtx *ctx = (Bb2HmMenuCtx *)vctx;
    return bb2_hm_can_learn_pkm(ctx->pkm, itemId);
}

static bool bb2_hm_menu_can_use_here(void *vctx, uint32_t kind)
{
    Bb2HmMenuCtx *ctx = (Bb2HmMenuCtx *)vctx;
    return CheckAllowHMEvent(kind, ctx->action) == PARTY_LIST_HM_CHECK_ALLOWED;
}

u32 bb2_hm_collect_party_menu_items(const PokemonListWork *work, PartyPkm *pkm, u32 maxOut, u16 *outMenuItems)
{
    if (work == NULL || work->param == NULL || pkm == NULL || maxOut == 0u || outMenuItems == NULL) {
        return 0u;
    }
    if (work->param->mode != PARTY_LIST_MODE_FIELD) {
        return 0u;
    }
    uint16_t known[4];
    for (u32 s = 0u; s < 4u; ++s) {
        known[s] = (uint16_t)PokemonParty_GetParam(pkm, PKM_PARAM_MOVE1 + s, NULL);
    }
    bool isEgg = PokemonParty_GetParam(pkm, PKM_PARAM_IS_EGG, NULL) != FALSE;

    Bb2HmMenuCtx ctx;
    ctx.pkm = pkm;
    ctx.bag = work->param->bag;
    ctx.action = &work->param->action;
    ctx.heapId = work->heapId;
    return hm_field_collect_party_menu_items(
        isEgg,
        known,
        maxOut,
        bb2_hm_menu_has_item,
        bb2_hm_menu_can_learn,
        bb2_hm_menu_can_use_here,
        &ctx,
        outMenuItems);
}

u16 bb2_hm_party_menu_move_id(u32 menuItem)
{
    return hm_field_party_menu_move(menuItem);
}

u32 bb2_hm_party_menu_result(u32 menuItem)
{
    return hm_field_party_menu_result(menuItem);
}
