/*
 * Boundless Black & White 2 Unwritten LiveSync bridge.
 *
 * Overrides weak hooks in compat/boundless-b2/src/bb2_livesync.c so Unwritten
 * builds stream full trilogy metadata, Act I isolated BW1 flags/works
 * (0x6000..0x6BFF / 0x6000..0x61FF), Act I badges, vaulted Mega Stones, and
 * campaign stage transitions over 3DS LiveSync in real time.
 */

#include <stdint.h>
#include <string.h>

#include "bb2_ext_save.h"
#include "unwritten_bw1_offsets.h"
#include "unwritten_campaign.h"
#include "unwritten_save_timeskip.h"
#include <nitro_port_livesync.h>

extern uint8_t LiveSyncExt_GetJohtoBadgeMask(void);

static uint8_t sUnwrittenShadowInit;
static uint32_t sUnwrittenShadowGen;
static uint8_t sShadowBw1Flags[UNWRITTEN_BW1_FLAG_COUNT / 8u];
static uint16_t sShadowBw1Works[UNWRITTEN_BW1_WORK_COUNT];
static uint8_t sShadowCampaignStage;
static uint8_t sShadowIdeologyChoice;
static uint8_t sShadowBw1Badges;
static uint16_t sShadowSinnohStage;
static uint8_t sShadowSinnohBadges;

static void unwritten_u16_to_utf8(const uint16_t *src, size_t maxChars, char *dst, size_t dstCap)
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

void LiveSyncExt_OnUnwrittenFlagNotified(uint16_t flagId, uint8_t value)
{
    uint32_t bit;
    if (!sUnwrittenShadowInit) {
        return;
    }
    if (flagId >= UNWRITTEN_BW1_FLAG_BASE && flagId < (UNWRITTEN_BW1_FLAG_BASE + UNWRITTEN_BW1_FLAG_COUNT)) {
        bit = (uint32_t)(flagId - UNWRITTEN_BW1_FLAG_BASE);
    } else if (unwritten_is_bw1_era() && flagId >= 0x0064u && flagId < UNWRITTEN_BW1_FLAG_COUNT) {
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

void LiveSyncExt_FillUnwrittenSnapshot(void *gameData, NitroLiveSyncSnapshot *out)
{
    const UnwrittenSaveState *st;
    uint32_t i;
    uint8_t stoneCount;

    (void)gameData;
    if (out == NULL) {
        return;
    }
    st = unwritten_save_get_state();
    if (st == NULL) {
        return;
    }

    out->hasUnwritten = 1u;
    out->unwrittenVersion = (uint8_t)st->version;
    out->unwrittenGeneration = st->generation;
    out->unwrittenEra = st->active_era == UNWRITTEN_ERA_BW1 ? 1u : 0u;
    out->unwrittenBw1Started = st->bw1_started ? 1u : 0u;
    out->unwrittenBw1Completed = st->bw1_completed ? 1u : 0u;
    out->unwrittenCampaignStage = st->campaign_stage;
    out->unwrittenIdeologyChoice = st->bw1_ideology_choice;
    out->unwrittenIrisCleared = (st->header_flags & UNWRITTEN_HDR_FLAG_IRIS_CLEARED) ? 1u : 0u;
    out->unwrittenBw1BadgeMask = st->bw1_badges;
    out->unwrittenBw1Starter = (st->bw1_started && st->bw1_starter <= 2u) ? (int8_t)st->bw1_starter : (int8_t)-1;
    out->unwrittenBw1MegaRingClaimed = st->bw1_mega_ring_claimed ? 1u : 0u;
    out->unwrittenBw1LibertyPassClaimed = (st->header_flags & UNWRITTEN_HDR_FLAG_BW1_LIBERTY_PASS) ? 1u : 0u;
    out->unwrittenBw1E4Cleared = (st->header_flags & UNWRITTEN_HDR_FLAG_BW1_E4_CLEARED) ? 1u : 0u;
    stoneCount = st->bw1_mega_stone_count;
    if (stoneCount > UNWRITTEN_BW1_MEGA_STONE_MAX) {
        stoneCount = UNWRITTEN_BW1_MEGA_STONE_MAX;
    }
    out->unwrittenBw1MegaStoneCount = stoneCount;
    for (i = 0u; i < stoneCount; i++) {
        out->unwrittenBw1MegaStones[i] = st->bw1_mega_stones[i];
    }
    unwritten_u16_to_utf8(st->bw1_player_name, UNWRITTEN_PLAYER_NAME_MAX, out->unwrittenBw1PlayerName,
                     sizeof(out->unwrittenBw1PlayerName));
    out->unwrittenMemoryLinkActive =
        (st->active_era == UNWRITTEN_ERA_BW2 && st->bw1_completed != 0u && st->memory_link_flags != 0u) ? 1u : 0u;
    out->unwrittenVaultUnlocked = st->vault_unlocked ? 1u : 0u;
    out->unwrittenVaultMonCount = st->vault_mon_count;
    out->unwrittenVaultClaimedCount = st->vault_claimed_count;
    out->unwrittenAct2FractureVaultActive = st->act2_fracture_vault_active ? 1u : 0u;
    out->unwrittenDexSnapshotFlags = st->dex_snapshot_flags;
    out->unwrittenCaughtStatics = st->caught_statics;

    out->unwrittenBw1FlagsLen = (uint16_t)sizeof(st->bw1_flags);
    memcpy(out->unwrittenBw1Flags, st->bw1_flags, sizeof(st->bw1_flags));
    out->unwrittenBw1WorksCount = (uint16_t)UNWRITTEN_BW1_WORK_COUNT;
    memcpy(out->unwrittenBw1Works, st->bw1_works, sizeof(st->bw1_works));

    /* Mirror virtual Unwritten story works into rgnWorks so snapshot.vars reflects live stage & ideology. */
    if (out->rgnWorksCount < 256u) {
        out->rgnWorksCount = 256u;
    }
    out->rgnWorks[UNWRITTEN_WORK_CAMPAIGN_STAGE - 0x5100u] = (uint16_t)st->campaign_stage;
    out->rgnWorks[UNWRITTEN_WORK_IDEOLOGY_CHOICE - 0x5100u] = (uint16_t)st->bw1_ideology_choice;
    out->rgnWorks[UNWRITTEN_WORK_PLAYING_HILBERT - 0x5100u] = unwritten_playing_hilbert() ? 1u : 0u;

    out->levelCap = (uint8_t)unwritten_get_effective_level_cap(out->unovaBadgeMask);
}

void LiveSyncExt_DiffUnwritten(void)
{
    const UnwrittenSaveState *st = unwritten_save_get_state();
    uint32_t gen = bb2_get_load_generation();
    uint32_t i;

    if (st == NULL) {
        return;
    }
    if (!sUnwrittenShadowInit || sUnwrittenShadowGen != gen) {
        memcpy(sShadowBw1Flags, st->bw1_flags, sizeof(sShadowBw1Flags));
        memcpy(sShadowBw1Works, st->bw1_works, sizeof(sShadowBw1Works));
        sShadowCampaignStage = st->campaign_stage;
        sShadowIdeologyChoice = st->bw1_ideology_choice;
        sShadowBw1Badges = st->bw1_badges;
        {
            uint16_t *sp = bb2_event_work_get_work_ptr(UNWRITTEN_SINNOH_STORY_WORK);
            sShadowSinnohStage = sp != NULL ? *sp : 0u;
            sShadowSinnohBadges = unwritten_sinnoh_badges(sShadowSinnohStage);
        }
        sUnwrittenShadowGen = gen;
        sUnwrittenShadowInit = 1u;
        return;
    }

    {
        uint16_t *sp = bb2_event_work_get_work_ptr(UNWRITTEN_SINNOH_STORY_WORK);
        uint16_t curStage = sp != NULL ? *sp : 0u;
        if (curStage != sShadowSinnohStage) {
            uint16_t prevStage = sShadowSinnohStage;
            uint8_t curBadges = unwritten_sinnoh_badges(curStage);
            sShadowSinnohStage = curStage;
            NitroPort_LiveSyncEmitWork(UNWRITTEN_SINNOH_STORY_WORK, prevStage, curStage);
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
        NitroPort_LiveSyncEmitWork(UNWRITTEN_WORK_CAMPAIGN_STAGE, prev, (uint16_t)sShadowCampaignStage);
    }
    if (st->bw1_ideology_choice != sShadowIdeologyChoice) {
        uint16_t prev = (uint16_t)sShadowIdeologyChoice;
        sShadowIdeologyChoice = st->bw1_ideology_choice;
        NitroPort_LiveSyncEmitWork(UNWRITTEN_WORK_IDEOLOGY_CHOICE, prev, (uint16_t)sShadowIdeologyChoice);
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
                    uint16_t fid = (uint16_t)(UNWRITTEN_BW1_FLAG_BASE + i * 8u + bit);
                    uint8_t val = (st->bw1_flags[i] & (1u << bit)) ? 1u : 0u;
                    NitroPort_LiveSyncEmitFlag(fid, val);
                }
            }
        }
    }

    for (i = 0u; i < UNWRITTEN_BW1_WORK_COUNT; i++) {
        if (st->bw1_works[i] != sShadowBw1Works[i]) {
            uint16_t oldVal = sShadowBw1Works[i];
            sShadowBw1Works[i] = st->bw1_works[i];
            NitroPort_LiveSyncEmitWork((uint16_t)(UNWRITTEN_BW1_WORK_BASE + i), oldVal, st->bw1_works[i]);
        }
    }
}
