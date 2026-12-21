/*
 * Boundless Black 2 — LinkRoom Shared Overworld bridge.
 *
 * Overrides the weak LinkRoomExt_* hooks from src/system/linkroom_game.c:
 *   - Reports the local player's active Boundless follower Pokémon (species/form/shiny)
 *   - Resolves any remote peer's follower (all 1,025 species, alt forms, shiny) into
 *     Boundless's dynamic 0xE000..0xEFFF overworld Pokémon OBJCODE space so up to 7
 *     friends can display distinct followers simultaneously with zero cache collisions.
 */

#include <stdint.h>

#include "types.h"
#include "constants/pokemon.h"
#include "pml/pml_pokemon_party.h"
#include "system/game/game_data.h"
#include "bb2_follower.h"
#include "bb2_overworld.h"

int LinkRoomExt_GetLocalFollower(void *gameDataPtr, uint16_t *outSpecies,
                                 uint8_t *outForm, uint8_t *outShiny)
{
    GameData *gd = (GameData *)gameDataPtr;
    PokemonParty *party;
    int i, count;

    if (gd == NULL || bb2_follower_get_actor() == NULL) {
        return 0;
    }
    party = GameData_GetParty(gd);
    if (party == NULL) {
        return 0;
    }
    count = PokemonParty_GetPkmCount(party);
    for (i = 0; i < count && i < 6; i++) {
        PartyPkm *pkm = PokemonParty_GetPkm(party, (u32)i);
        BoxPkm *bp;
        BOOL wasEnc;
        u32 species, isEgg;

        if (pkm == NULL) continue;
        bp = PokemonParty_GetBoxPkm(pkm);
        if (bp == NULL) continue;
        wasEnc = PML_PkmDecrypt(bp);
        species = PML_PkmGetParam(bp, PKM_PARAM_SPECIES, NULL);
        isEgg = PML_PkmGetParam(bp, PKM_PARAM_IS_EGG, NULL);
        if (species != 0 && !isEgg) {
            if (outSpecies != NULL) *outSpecies = (uint16_t)species;
            if (outForm != NULL) *outForm = (uint8_t)PML_PkmGetParam(bp, PKM_PARAM_FORM, NULL);
            if (outShiny != NULL) *outShiny = PML_PkmIsRare(bp) ? 1u : 0u;
            PML_PkmReEncrypt(bp, wasEnc);
            return 1;
        }
        PML_PkmReEncrypt(bp, wasEnc);
    }
    return 0;
}

uint16_t LinkRoomExt_ResolveFollowerObjCode(uint16_t species, uint8_t form, uint8_t shiny)
{
    int32_t idx;
    if (species == 0) {
        return 0;
    }
    idx = bb2_follower_get_sprite_index(species, (uint32_t)form);
    if (idx < 0 || idx >= 0x05B0) {
        return 0;
    }
    return (uint16_t)(0xE000u | ((uint16_t)idx << 1) | (shiny ? 1u : 0u));
}

uint8_t LinkRoomExt_GetFollowerPushback(uint16_t species, uint8_t form)
{
    int32_t idx;
    if (species == 0) {
        return 0u;
    }
    idx = bb2_follower_get_sprite_index(species, (uint32_t)form);
    if (idx < 0 || idx >= 0x05B0) {
        return 0u;
    }
    return (uint8_t)(bb2_follower_get_sprite_flags((u32)idx) & 0x1Fu);
}

int LinkRoomExt_GetLocalFollowerPose(int32_t *outX, int32_t *outY, int32_t *outZ,
                                     uint8_t *outDir, uint8_t *outMoving, int32_t *outJumpY)
{
    return bb2_follower_get_local_pose(outX, outY, outZ, outDir, outMoving, outJumpY) ? 1 : 0;
}

void LinkRoomExt_SyncRemoteFollowerActor(void *fieldPtr, void *actorPtr, int32_t jumpY)
{
    bb2_follower_sync_remote_actor((Field *)fieldPtr, (FieldActor *)actorPtr, (fx32)jumpY);
}
