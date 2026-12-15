#include "bw2_addrs.h"
#include "zone_bg_table.h"

// ============================================================================
// Feature: 3D Animated Battle Backgrounds (Cascade White -> Boundless Black 2)
// Repurposes Collection Options bit 11 (formerly LEVEL CAP):
//   bit 11 == 0 (default): 3D BACKDROPS ON  (Cascade White 3D scenes)
//   bit 11 == 1:           3D BACKDROPS OFF (classic 2D BB2 backgrounds)
// All Cascade White bgIDs >= 21 are shifted by +1 to preserve BB2 bgID 21.
// Johto zones (zoneID >= 615) fall through untouched to BB2's native ZoneData.
// ============================================================================

__attribute__((used, aligned(4)))
const uint16_t OPT_STR_3D_TITLE[] = {
    '3','D',' ','B','A','C','K','D','R','O','P','S', 0xFFFFu
};

__attribute__((used, aligned(4)))
const uint16_t OPT_STR_3D_DESC[] = {
    'O','N',' ','u','s','e','s',' ','C','a','s','c','a','d','e',' ','W','h','i','t','e',' ','3','D',' ','s','c','e','n','e','s','.', 0xFFFEu,
    'O','F','F',' ','u','s','e','s',' ','c','l','a','s','s','i','c',' ','2','D',' ','b','a','c','k','g','r','o','u','n','d','s','.', 0xFFFFu
};

// Patched to 0 by tools/build_patch.py --no-3d-bgs when Cascade White 3D assets are excluded.
__attribute__((used, aligned(4)))
const uint32_t BB2_HAS_3D_BACKDROPS = 1u;

static inline uint32_t is_3d_backdrops_enabled(void) {
    if (*(const volatile uint32_t*)&BB2_HAS_3D_BACKDROPS == 0u) {
        return 0u;
    }
    return (B2_Collection_GetOptionFlags() & (1u << 11)) == 0u;
}

__attribute__((used))
uint32_t c_hook_save_btl_field_status(uint32_t gameData, uint32_t zoneID, uint8_t* btlFieldStatus) {
    uint32_t season = B2_GameData_GetSeason(gameData);

    if (!is_3d_backdrops_enabled()) {
        return season;
    }

    if (zoneID < 615u) {
        *(uint32_t*)btlFieldStatus = (uint32_t)ZONE_BG_TABLE[zoneID];

        // Special Unova sub-zone coordinate overrides (exact Cascade White bounds, bgID + 1)
        if (zoneID == 0x1BDu || zoneID == 0x1BEu || zoneID == 0x227u ||
            zoneID == 0x17Fu || zoneID == 0x149u) {
            void* pState = B2_GameData_GetPlayerState((void*)gameData);
            int32_t* wpos = (int32_t*)B2_PlayerState_GetWPos(pState);
            int32_t wx = wpos[0];
            int32_t wy = wpos[1];
            int32_t wz = wpos[2];

            if (zoneID == 0x1BEu) {
                if (wy <= 0) {
                    *(uint32_t*)btlFieldStatus = 0x18u + 1u;
                }
            } else if (zoneID == 0x1BDu) {
                if (wz < (0x96 << 14)) {
                    *(uint32_t*)btlFieldStatus = 0x1Au + 1u;
                }
            } else if (zoneID == 0x227u) {
                if (wy < 0 && (uint32_t)(wz + (int32_t)0xFDE08000u) <= (0xB0u << 13)) {
                    *(uint32_t*)btlFieldStatus = 0x32u + 1u;
                }
            } else if (zoneID == 0x149u) {
                if (wz <= 0x01AD8000) {
                    *(uint32_t*)btlFieldStatus = 0x3Fu + 1u;
                }
            } else { // zoneID == 0x17Fu
                if (wx > 0x01D97FFF && wz <= 0x01B58000) {
                    *(uint32_t*)btlFieldStatus = 0x41u + 1u;
                }
            }
        }
    }

    return season;
}

__attribute__((used))
uint32_t c_hook_set_trainer_local(uint32_t trClass, uint32_t bgID, uint8_t* btlFieldStatus, uint32_t trainerID) {
    uint32_t bg = B2_CheckOverridenTrainerBattleBG(trClass, bgID);
    *(uint32_t*)btlFieldStatus = bg;

    if (!is_3d_backdrops_enabled()) {
        return bg;
    }

    uint16_t zoneID = *(uint16_t*)(btlFieldStatus + 0x0Au);

    switch (trainerID) {
        case 156u: // Cheren (Normal)
        case 764u: // Cheren (Challenge)
            bg = 0x46u + 1u;
            break;
        case 154u: // Burgh (Normal)
        case 766u: // Burgh (Challenge)
            bg = 0x20u + 1u;
            break;
        case 153u: // Elesa (Normal — runway lighting override)
        case 767u: // Elesa (Challenge — runway lighting override)
            bg = 0x2Au + 1u;
            *(uint16_t*)(btlFieldStatus + 0x0Au) = 0x1C9u;
            *(uint16_t*)(btlFieldStatus + 0x0Cu) = 0x17u;
            break;
        case 158u: // Clay (Normal)
        case 768u: // Clay (Challenge)
            bg = 0x52u + 1u;
            break;
        case 0xABu: // Aspertia Gym Trainer 1 (Youngster Pedro)
            bg = 0x1Eu + 1u;
            break;
        case 0xACu: // Aspertia Gym Trainer 2 (Lass Serena)
            bg = 0x1Fu + 1u;
            break;
        case 0xD2u:
        case 0xD3u:
            *(uint32_t*)(btlFieldStatus + 0x04u) = 6u; // Pedestal override
            break;
        case 0x15Au:
            if (zoneID == 0x60u) {
                bg = 0x4Au + 1u;
            }
            break;
        default:
            break;
    }

    return bg;
}
