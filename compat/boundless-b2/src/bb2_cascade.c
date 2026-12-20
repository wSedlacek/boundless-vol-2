#include "bb2_cascade.h"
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

u8 bb2_cascade_battle_scan_get_client_id(BattleMainModule *mainModule, BattleClient *client,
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

/* ============================================================================
 * Feature 2: 3D Animated Battle Backgrounds (Public Definitive Edition Mode)
 * Auto-detected when a/1/5/1 carries Definitive's 5-file table ([3]=3D, [4]=Classic 2D).
 * Toggled by the unified 3D BACKDROPS option (BB2_COL_OPT_3D_BACKDROPS_OFF, OFF by default
 * unless overridden by a local 3D backgrounds build via patches/local/bb2_cascade_3d.c).
 * Note: bb2_cascade_battle_bg_table_id() and bb2_cascade_resolve_def_3d_bg() live in
 * bb2_collection.c so local overrides of bb2_cascade.c link with zero extra symbols.
 * ============================================================================ */

static int8_t sDef3DBgDetected = 0; /* 0=unprobed, -1=absent, 1=present */

BOOL bb2_cascade_has_3d_backdrops(void) {
    if (sDef3DBgDetected == 0) {
        u32 count = GFL_ArcSystemGetDataMax(ARCID_BATTLE_BG_DATA);
        sDef3DBgDetected = (count >= 5u) ? 1 : -1;
    }
    return sDef3DBgDetected > 0;
}

void bb2_cascade_apply_3d_battle_bg(BattleFieldStatus *status, GameData *gameData, u16 zoneId) {
    (void)status; (void)gameData; (void)zoneId;
}
void bb2_cascade_apply_trainer_battle_bg(BattleFieldStatus *status, u32 trainerId) {
    (void)status; (void)trainerId;
}
