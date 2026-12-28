/*
 * Boundless Black & White 2 Vol. III LiveSync bridge.
 *
 * Overrides weak hooks in compat/boundless-b2/src/bb2_livesync.c so Vol. III
 * builds stream full trilogy metadata, Act I isolated BW1 flags/works
 * (0x6000..0x6BFF / 0x6000..0x61FF), Act I badges, vaulted Mega Stones, and
 * campaign stage transitions over 3DS LiveSync in real time.
 */

#include <stdint.h>
#include <string.h>

#include "bb2_ext_save.h"
#include "vol3_bw1_offsets.h"
#include "vol3_campaign.h"
#include "vol3_save_timeskip.h"
#include <nitro_port_livesync.h>

extern uint8_t LiveSyncExt_GetJohtoBadgeMask(void);

static uint8_t sVol3ShadowInit;
static uint32_t sVol3ShadowGen;
static uint8_t sShadowBw1Flags[VOL3_BW1_FLAG_COUNT / 8u];
static uint16_t sShadowBw1Works[VOL3_BW1_WORK_COUNT];
static uint8_t sShadowCampaignStage;
static uint8_t sShadowIdeologyChoice;
static uint8_t sShadowBw1Badges;
static uint16_t sShadowSinnohStage;
static uint8_t sShadowSinnohBadges;

static void vol3_u16_to_utf8(const uint16_t *src, size_t maxChars, char *dst, size_t dstCap)
{
    size_t i = 0;
    size_t o = 0;
    if (dst == NULL || dstCap == 0u) {
        return;
    }
    dst[0] = '\0';
    if (src == NULL) {
        return;
    }
    for (i = 0; i < maxChars && o + 1u < dstCap; i++) {
        uint16_t c = src[i];
        if (c == 0u || c == 0xFFFFu) {
            break;
        }
        if (c >= 0x20u && c < 0x7Fu) {
            dst[o++] = (char)c;
        } else if (c == 0x246Du && o + 3u < dstCap) {
            dst[o++] = (char)0xE2;
            dst[o++] = (char)0x99;
            dst[o++] = (char)0x82;
        } else if (c == 0x246Eu && o + 3u < dstCap) {
            dst[o++] = (char)0xE2;
            dst[o++] = (char)0x99;
            dst[o++] = (char)0x80;
        } else {
            dst[o++] = '?';
        }
    }
    dst[o] = '\0';
}

void LiveSyncExt_OnVol3FlagNotified(uint16_t flagId, uint8_t value)
{
    uint32_t bit;
    if (!sVol3ShadowInit) {
        return;
    }
    if (flagId >= VOL3_BW1_FLAG_BASE && flagId < (VOL3_BW1_FLAG_BASE + VOL3_BW1_FLAG_COUNT)) {
        bit = (uint32_t)(flagId - VOL3_BW1_FLAG_BASE);
    } else if (vol3_is_bw1_era() && flagId >= 0x0064u && flagId < VOL3_BW1_FLAG_COUNT) {
        bit = (uint32_t)flagId;
    } else {
        return;
    }
    if (value) {
        sShadowBw1Flags[bit >> 3] |= (uint8_t)(1u << (bit & 7u));
    } else {
        sShadowBw1Flags[bit >> 3] &= (uint8_t)~(1u << (bit & 7u));
    }
}

void LiveSyncExt_FillVol3Snapshot(void *gameData, NitroLiveSyncSnapshot *out)
{
    const Vol3SaveState *st;
    uint32_t i;
    uint8_t stoneCount;

    (void)gameData;
    if (out == NULL) {
        return;
    }
    st = vol3_save_get_state();
    if (st == NULL) {
        return;
    }

    out->hasVol3 = 1u;
    out->vol3Version = (uint8_t)st->version;
    out->vol3Generation = st->generation;
    out->vol3Era = st->active_era == VOL3_ERA_BW1 ? 1u : 0u;
    out->vol3Bw1Started = st->bw1_started ? 1u : 0u;
    out->vol3Bw1Completed = st->bw1_completed ? 1u : 0u;
    out->vol3CampaignStage = st->campaign_stage;
    out->vol3IdeologyChoice = st->bw1_ideology_choice;
    out->vol3IrisCleared = (st->header_flags & VOL3_HDR_FLAG_IRIS_CLEARED) ? 1u : 0u;
    out->vol3Bw1BadgeMask = st->bw1_badges;
    out->vol3Bw1Starter = (st->bw1_started && st->bw1_starter <= 2u) ? (int8_t)st->bw1_starter : (int8_t)-1;
    out->vol3Bw1MegaRingClaimed = st->bw1_mega_ring_claimed ? 1u : 0u;
    out->vol3Bw1LibertyPassClaimed = (st->header_flags & VOL3_HDR_FLAG_BW1_LIBERTY_PASS) ? 1u : 0u;
    out->vol3Bw1E4Cleared = (st->header_flags & VOL3_HDR_FLAG_BW1_E4_CLEARED) ? 1u : 0u;
    stoneCount = st->bw1_mega_stone_count;
    if (stoneCount > VOL3_BW1_MEGA_STONE_MAX) {
        stoneCount = VOL3_BW1_MEGA_STONE_MAX;
    }
    out->vol3Bw1MegaStoneCount = stoneCount;
    for (i = 0u; i < stoneCount; i++) {
        out->vol3Bw1MegaStones[i] = st->bw1_mega_stones[i];
    }
    vol3_u16_to_utf8(st->bw1_player_name, VOL3_PLAYER_NAME_MAX, out->vol3Bw1PlayerName,
                     sizeof(out->vol3Bw1PlayerName));
    out->vol3MemoryLinkActive =
        (st->active_era == VOL3_ERA_BW2 && st->bw1_completed != 0u && st->memory_link_flags != 0u) ? 1u : 0u;
    out->vol3VaultUnlocked = st->vault_unlocked ? 1u : 0u;
    out->vol3VaultMonCount = st->vault_mon_count;
    out->vol3VaultClaimedCount = st->vault_claimed_count;
    out->vol3Act2FractureVaultActive = st->act2_fracture_vault_active ? 1u : 0u;
    out->vol3DexSnapshotFlags = st->dex_snapshot_flags;
    out->vol3CaughtStatics = st->caught_statics;

    out->vol3Bw1FlagsLen = (uint16_t)sizeof(st->bw1_flags);
    memcpy(out->vol3Bw1Flags, st->bw1_flags, sizeof(st->bw1_flags));
    out->vol3Bw1WorksCount = (uint16_t)VOL3_BW1_WORK_COUNT;
    memcpy(out->vol3Bw1Works, st->bw1_works, sizeof(st->bw1_works));

    /* Mirror virtual Vol. III story works into rgnWorks so snapshot.vars reflects live stage & ideology. */
    if (out->rgnWorksCount < 256u) {
        out->rgnWorksCount = 256u;
    }
    out->rgnWorks[VOL3_WORK_CAMPAIGN_STAGE - 0x5100u] = (uint16_t)st->campaign_stage;
    out->rgnWorks[VOL3_WORK_IDEOLOGY_CHOICE - 0x5100u] = (uint16_t)st->bw1_ideology_choice;
    out->rgnWorks[VOL3_WORK_PLAYING_HILBERT - 0x5100u] = vol3_playing_hilbert() ? 1u : 0u;

    out->levelCap = (uint8_t)vol3_get_effective_level_cap(out->unovaBadgeMask);
}

void LiveSyncExt_DiffVol3(void)
{
    const Vol3SaveState *st = vol3_save_get_state();
    uint32_t gen = bb2_get_load_generation();
    uint32_t i;

    if (st == NULL) {
        return;
    }
    if (!sVol3ShadowInit || sVol3ShadowGen != gen) {
        memcpy(sShadowBw1Flags, st->bw1_flags, sizeof(sShadowBw1Flags));
        memcpy(sShadowBw1Works, st->bw1_works, sizeof(sShadowBw1Works));
        sShadowCampaignStage = st->campaign_stage;
        sShadowIdeologyChoice = st->bw1_ideology_choice;
        sShadowBw1Badges = st->bw1_badges;
        {
            uint16_t *sp = bb2_event_work_get_work_ptr(VOL3_SINNOH_STORY_WORK);
            sShadowSinnohStage = sp != NULL ? *sp : 0u;
            sShadowSinnohBadges = vol3_sinnoh_badges(sShadowSinnohStage);
        }
        sVol3ShadowGen = gen;
        sVol3ShadowInit = 1u;
        return;
    }

    {
        uint16_t *sp = bb2_event_work_get_work_ptr(VOL3_SINNOH_STORY_WORK);
        uint16_t curStage = sp != NULL ? *sp : 0u;
        if (curStage != sShadowSinnohStage) {
            uint16_t prevStage = sShadowSinnohStage;
            uint8_t curBadges = vol3_sinnoh_badges(curStage);
            sShadowSinnohStage = curStage;
            NitroPort_LiveSyncEmitWork(VOL3_SINNOH_STORY_WORK, prevStage, curStage);
            if (curBadges > sShadowSinnohBadges) {
                uint8_t mask = (uint8_t)((1u << curBadges) - 1u);
                for (uint8_t b = sShadowSinnohBadges; b < curBadges; ++b) {
                    NitroPort_LiveSyncEmitBadge(3u, (uint8_t)(b + 1u), mask, LiveSyncExt_GetJohtoBadgeMask());
                }
                sShadowSinnohBadges = curBadges;
            }
        }
    }

    if (st->campaign_stage != sShadowCampaignStage) {
        uint16_t prev = (uint16_t)sShadowCampaignStage;
        sShadowCampaignStage = st->campaign_stage;
        NitroPort_LiveSyncEmitWork(VOL3_WORK_CAMPAIGN_STAGE, prev, (uint16_t)sShadowCampaignStage);
    }
    if (st->bw1_ideology_choice != sShadowIdeologyChoice) {
        uint16_t prev = (uint16_t)sShadowIdeologyChoice;
        sShadowIdeologyChoice = st->bw1_ideology_choice;
        NitroPort_LiveSyncEmitWork(VOL3_WORK_IDEOLOGY_CHOICE, prev, (uint16_t)sShadowIdeologyChoice);
    }
    if (st->bw1_badges != sShadowBw1Badges) {
        uint8_t diff = (uint8_t)(st->bw1_badges ^ sShadowBw1Badges);
        uint8_t johtoMask = LiveSyncExt_GetJohtoBadgeMask();
        uint8_t bit;
        sShadowBw1Badges = st->bw1_badges;
        for (bit = 0u; bit < 8u; bit++) {
            if ((diff & (1u << bit)) != 0u && (st->bw1_badges & (1u << bit)) != 0u) {
                NitroPort_LiveSyncEmitBadge(NITRO_LS_BADGE_UNOVA, (uint8_t)(bit + 1u), st->bw1_badges, johtoMask);
            }
        }
    }

    for (i = 0u; i < sizeof(sShadowBw1Flags); i++) {
        uint8_t diff = (uint8_t)(st->bw1_flags[i] ^ sShadowBw1Flags[i]);
        if (diff != 0u) {
            uint8_t bit;
            sShadowBw1Flags[i] = st->bw1_flags[i];
            for (bit = 0u; bit < 8u; bit++) {
                if (diff & (1u << bit)) {
                    uint16_t fid = (uint16_t)(VOL3_BW1_FLAG_BASE + i * 8u + bit);
                    uint8_t val = (st->bw1_flags[i] & (1u << bit)) ? 1u : 0u;
                    NitroPort_LiveSyncEmitFlag(fid, val);
                }
            }
        }
    }

    for (i = 0u; i < VOL3_BW1_WORK_COUNT; i++) {
        if (st->bw1_works[i] != sShadowBw1Works[i]) {
            uint16_t oldVal = sShadowBw1Works[i];
            sShadowBw1Works[i] = st->bw1_works[i];
            NitroPort_LiveSyncEmitWork((uint16_t)(VOL3_BW1_WORK_BASE + i), oldVal, st->bw1_works[i]);
        }
    }
}
