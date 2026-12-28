#include "bb2_battle_ext.h"
#include "bb2_collection.h"

#include "battle/battle_main.h"
#include "battle/client/client.h"
#include "battle/select/select_party_list_main.h"
#include "battle/view/view_core.h"
#include "constants/arc.h"
#include "constants/battle.h"
#include "field/player/player_state.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/input/input_key.h"
#include "system/battle/battle_setup.h"
#include "system/game/game_data.h"
#include "system/game/game_field_event.h"

/* ============================================================================
 * Feature 1: Battle Scan
 * Hold L (PAD_BUTTON_L) or R (PAD_BUTTON_R) when opening Party in battle to
 * inspect the enemy team (typing, stats, movesets, abilities, items).
 * ============================================================================ */

u8 bb2_battle_scan_get_client_id(BattleMainModule *mainModule, BattleClient *client,
                                 BattlePartyListParam *param, u8 mode) {
    param->isBattleScan = FALSE;
    if (mode == BATTLE_PARTY_LIST_MODE_SELECT) {
        u32 keys = GCTX_HIDGetHeldKeys();
        if ((keys & PAD_BUTTON_L) != 0) {
            param->isBattleScan = TRUE;
            if (IsMultiMode(mainModule) &&
                BattleSetup_GetBattleType(mainModule) != BTL_TYPE_WILD) {
                return 3; /* Second enemy trainer in Multi/Double battle */
            }
            return 1; /* Primary enemy trainer / wild Pokemon */
        }
        if ((keys & PAD_BUTTON_R) != 0) {
            param->isBattleScan = TRUE;
            return 1;
        }
    }
    return BattleClient_GetClientId(client);
}

/* Local background extensions replace these stubs. */
void bb2_battle_apply_3d_bg(BattleFieldStatus *status, GameData *gameData, u16 zoneId) {
    (void)status; (void)gameData; (void)zoneId;
}
void bb2_battle_apply_trainer_bg(BattleFieldStatus *status, u32 trainerId) {
    (void)status; (void)trainerId;
}
