/*
 * Boundless Black 2 extended LiveSync bridge.
 *
 * Overrides the weak LiveSyncExt_* hooks from src/system/livesync_game.c so
 * Boundless Black 2 builds expose:
 *   - game: "boundless-b2", 40 PC boxes
 *   - Extended Pokédex caught + 4-channel seen bitmaps (normal/shiny M/F)
 *   - Extended DexFormEntry normal & shiny form bitmasks
 *   - Boundless extra TM/HM bitfield & virtual TM pocket items
 *   - Johto badges (0x3F62..0x3F69) & Johto League (0x352B)
 *   - Extended EventWork flag & work banks + live extended work shadow diffing
 */

#include <stdint.h>
#include <string.h>

#include "bb2_ext_save.h"
#include "bb2_species_ids.h"
#include "bb2_nuzlocke.h"
#include "bb2_pml.h"
#include <nitro_port_livesync.h>
#ifdef __3DS__
#include <nitro_port_otel.h>
#include <nitro_port_speed.h>

static uint8_t sOtelBuildVariantSynced;

static void bb2_sync_otel_build_variant(void)
{
    NitroOtelResource res;
    if (sOtelBuildVariantSynced) {
        return;
    }
    sOtelBuildVariantSynced = 1u;
    NitroPort_OtelGetResource(&res);
    if (res.buildVariant[0] == '\0') {
        NitroPort_OtelSetBuildVariant(bb2_is_unwritten_base() ? "unwritten" : "bb2_vol1");
    }
}
#endif

static uint8_t sExtShadowInit;
static uint32_t sExtShadowGen;
static uint16_t sShadowExtWorks[128];
static uint16_t sShadowRgnWorks[256];
static uint16_t sShadowHighWorks[64];
static uint8_t sShadowExtFlags[128];
static uint8_t sShadowRgnFlags[384];
static uint8_t sShadowRgnExtraFlags[64];

static inline uint16_t rd16_le(const uint8_t *p)
{
    return (uint16_t)p[0] | (uint16_t)((uint16_t)p[1] << 8);
}

uint16_t LiveSyncExt_RomSpeciesToNationalDex(uint16_t romSpecies)
{
    return bb2_rom_species_to_national_dex(romSpecies);
}

/* Weak Unwritten extension hooks overridden by compat/unwritten/src/unwritten_livesync.c. */
__attribute__((weak)) void LiveSyncExt_FillUnwrittenSnapshot(void *gameData, NitroLiveSyncSnapshot *out)
{
    (void)gameData;
    (void)out;
}

__attribute__((weak)) void LiveSyncExt_DiffUnwritten(void)
{
}

__attribute__((weak)) void LiveSyncExt_OnUnwrittenFlagNotified(uint16_t flagId, uint8_t value)
{
    (void)flagId;
    (void)value;
}

void LiveSyncExt_OnFlagNotified(uint16_t flagId, uint8_t value)
{
    uint8_t *dst = NULL;
    uint32_t bit = 0;

    LiveSyncExt_OnUnwrittenFlagNotified(flagId, value);
    if (!sExtShadowInit) {
        return;
    }
    if (flagId >= 0x3000u && flagId <= 0x33FFu) {
        bit = (uint32_t)(flagId - 0x3000u);
        dst = &sShadowExtFlags[bit >> 3];
    } else if (flagId >= 0x3400u && flagId <= 0x3FFFu) {
        bit = (uint32_t)(flagId - 0x3400u);
        dst = &sShadowRgnFlags[bit >> 3];
    } else if (flagId >= 0x4400u && flagId <= 0x45FFu) {
        bit = (uint32_t)(flagId - 0x4400u);
        dst = &sShadowRgnExtraFlags[bit >> 3];
    } else {
        return;
    }
    if (value) {
        *dst |= (uint8_t)(1u << (bit & 7u));
    } else {
        *dst &= (uint8_t)~(1u << (bit & 7u));
    }
}

const char *LiveSyncExt_GameId(void)
{
    return "boundless-b2";
}

uint8_t LiveSyncExt_BoxCount(void)
{
    return (uint8_t)BB2_BOX_MAX_TRAY;
}

uint8_t LiveSyncExt_GetJohtoBadgeMask(void)
{
    uint16_t len = 0;
    const uint8_t *rgnf = bb2_ext_get_rgnf_buf(&len);
    uint8_t mask = 0;
    uint32_t i;

    if (rgnf == NULL || len < 0x180u) {
        return 0;
    }
    for (i = 0; i < 8u; i++) {
        uint32_t bit = (0x3F62u + i) - 0x3400u;
        if (rgnf[bit >> 3] & (1u << (bit & 7u))) {
            mask |= (uint8_t)(1u << i);
        }
    }
    return mask;
}

uint8_t LiveSyncExt_GetJohtoLeague(void)
{
    uint16_t len = 0;
    const uint8_t *rgnf = bb2_ext_get_rgnf_buf(&len);
    uint32_t bit = 0x352Bu - 0x3400u;

    if (rgnf == NULL || (bit >> 3) >= len) {
        return 0;
    }
    return (rgnf[bit >> 3] & (1u << (bit & 7u))) ? 1u : 0u;
}

void LiveSyncExt_FillSnapshot(void *gameData, NitroLiveSyncSnapshot *out)
{
    uint16_t len = 0;
    uint8_t tmLen = 0;
    const uint8_t *p;
    uint32_t i;

#ifdef __3DS__
    bb2_sync_otel_build_variant();
#endif

    if (out != NULL) {
        out->levelCap = (uint8_t)bb2_get_level_cap(out->unovaBadgeMask);
        out->nuzlocke = bb2_nuzlocke_clause(0) ? 1u : 0u;
    }

    (void)gameData;
    if (out == NULL) {
        return;
    }

    /* Extended Pokédex caught + 4 seen bitmaps (154 bytes each) */
    p = bb2_ext_get_dex_section(0, &len);
    if (p != NULL && len > 0 && len <= sizeof(out->extCaught)) {
        out->hasExtDex = 1;
        out->extDexBytes = len;
        memcpy(out->extCaught, p, len);
        for (i = 0; i < 4u; i++) {
            const uint8_t *sp = bb2_ext_get_dex_section(1u + i, &len);
            if (sp != NULL && len == out->extDexBytes) {
                memcpy(out->extSeen[i], sp, len);
            }
        }
    }

    /* Extended alternate-form bitmasks (normal + shiny) */
    {
        uint16_t sp[NITRO_LIVESYNC_MAX_EXT_FORMS];
        uint32_t nm[NITRO_LIVESYNC_MAX_EXT_FORMS];
        uint32_t sm[NITRO_LIVESYNC_MAX_EXT_FORMS];
        uint32_t count = bb2_ext_get_form_entries(sp, nm, sm, NITRO_LIVESYNC_MAX_EXT_FORMS);

        out->extFormCount = (uint16_t)count;
        for (i = 0; i < count; i++) {
            out->extForms[i].species = sp[i];
            out->extForms[i].normalMask = nm[i];
            out->extForms[i].shinyMask = sm[i];
        }
    }

    /* Extra TM/HM owned bits */
    p = bb2_ext_get_tmhm_buf(&tmLen);
    if (p != NULL && tmLen > 0 && tmLen <= sizeof(out->extraTm)) {
        out->extraTmLen = tmLen;
        memcpy(out->extraTm, p, tmLen);
    }

    /* Extended flags & works: EVNT (+0x000 flags 128B, +0x080 works 128*u16) */
    p = bb2_ext_get_evnt_buf(&len);
    if (p != NULL && len >= 0x180u) {
        out->extFlagsLen = 128u;
        memcpy(out->extFlags, p, 128u);
        out->extWorksCount = 128u;
        for (i = 0; i < 128u; i++) {
            out->extWorks[i] = rd16_le(p + 0x80u + i * 2u);
        }
    }

    /* Regional flags: RGNF (384B, flags 0x3400..0x3FFF) */
    p = bb2_ext_get_rgnf_buf(&len);
    if (p != NULL && len >= 0x180u) {
        out->rgnFlagsLen = 384u;
        memcpy(out->rgnFlags, p, 384u);
    }

    /* Regional works + extra flags: RGNV (+0x000 works 256*u16, +0x200 flags 64B) */
    p = bb2_ext_get_rgnv_buf(&len);
    if (p != NULL && len >= 0x240u) {
        out->rgnWorksCount = 256u;
        for (i = 0; i < 256u; i++) {
            out->rgnWorks[i] = rd16_le(p + i * 2u);
        }
        out->rgnExtraFlagsLen = 64u;
        memcpy(out->rgnExtraFlags, p + 0x200u, 64u);
    }

    /* High works: HVAR (64*u16, works 0x5080..0x50BF) */
    p = bb2_ext_get_hvar_buf(&len);
    if (p != NULL && len >= 0x80u) {
        out->highWorksCount = 64u;
        for (i = 0; i < 64u; i++) {
            out->highWorks[i] = rd16_le(p + i * 2u);
        }
    }

    LiveSyncExt_FillUnwrittenSnapshot(gameData, out);
}

static void bb2_diff_flag_bank(const uint8_t *cur, uint8_t *shadow, uint32_t bytes, uint16_t baseFlag)
{
    uint32_t i;
    for (i = 0; i < bytes; i++) {
        uint8_t diff = (uint8_t)(cur[i] ^ shadow[i]);
        if (diff != 0u) {
            uint8_t bit;
            shadow[i] = cur[i];
            for (bit = 0; bit < 8u; bit++) {
                if (diff & (1u << bit)) {
                    uint16_t fid = (uint16_t)(baseFlag + i * 8u + bit);
                    uint8_t val = (cur[i] & (1u << bit)) ? 1u : 0u;
                    NitroPort_LiveSyncEmitFlag(fid, val);
#ifdef __3DS__
                    {
                        NitroOtelAttr attrs[2];
                        NitroOtel_AttrInt(&attrs[0], "game.flag.id", (int64_t)fid);
                        NitroOtel_AttrBool(&attrs[1], "game.flag.value", val ? 1 : 0);
                        NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "game.flag", attrs, 2u,
                                                "ext event flag 0x%04x = %u", (unsigned)fid, (unsigned)val);
                    }
#endif
                }
            }
        }
    }
}

void LiveSyncExt_DiffWorks(void)
{
    uint32_t gen = bb2_get_load_generation();
    uint16_t evntLen = 0, rgnfLen = 0, rgnvLen = 0, hvarLen = 0;
    const uint8_t *evnt = bb2_ext_get_evnt_buf(&evntLen);
    const uint8_t *rgnf = bb2_ext_get_rgnf_buf(&rgnfLen);
    const uint8_t *rgnv = bb2_ext_get_rgnv_buf(&rgnvLen);
    const uint8_t *hvar = bb2_ext_get_hvar_buf(&hvarLen);
    uint32_t i;

#ifdef __3DS__
    bb2_sync_otel_build_variant();
    if (!NitroPort_LiveSyncIsEnabled() && !NitroPort_OtelIsVerbose()) {
        return;
    }
    if (NitroPort_SpeedComposeEvery() > 1) {
        static uint8_t sFfDiffTick;
        if ((++sFfDiffTick & 3u) != 0u) {
            return;
        }
    }
#endif

    if (evnt == NULL || rgnf == NULL || rgnv == NULL || hvar == NULL ||
        evntLen < 0x180u || rgnfLen < 0x180u || rgnvLen < 0x240u || hvarLen < 0x80u) {
        return;
    }
    if (!sExtShadowInit || sExtShadowGen != gen) {
        for (i = 0; i < 128u; i++) sShadowExtWorks[i] = rd16_le(evnt + 0x80u + i * 2u);
        for (i = 0; i < 256u; i++) sShadowRgnWorks[i] = rd16_le(rgnv + i * 2u);
        for (i = 0; i < 64u; i++) sShadowHighWorks[i] = rd16_le(hvar + i * 2u);
        memcpy(sShadowExtFlags, evnt, 128u);
        memcpy(sShadowRgnFlags, rgnf, 384u);
        memcpy(sShadowRgnExtraFlags, rgnv + 0x200u, 64u);
        sExtShadowGen = gen;
        sExtShadowInit = 1;
        return;
    }

    for (i = 0; i < 128u; i++) {
        uint16_t v = rd16_le(evnt + 0x80u + i * 2u);
        if (v != sShadowExtWorks[i]) {
            uint16_t oldVal = sShadowExtWorks[i];
            uint16_t wid = (uint16_t)(0x5000u + i);
            sShadowExtWorks[i] = v;
            NitroPort_LiveSyncEmitWork(wid, oldVal, v);
#ifdef __3DS__
            {
                NitroOtelAttr attrs[3];
                NitroOtel_AttrInt(&attrs[0], "game.work.id", (int64_t)wid);
                NitroOtel_AttrInt(&attrs[1], "game.work.prev", (int64_t)oldVal);
                NitroOtel_AttrInt(&attrs[2], "game.work.value", (int64_t)v);
                NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "game.work", attrs, 3u,
                                        "ext event work 0x%04x: %u -> %u",
                                        (unsigned)wid, (unsigned)oldVal, (unsigned)v);
            }
#endif
        }
    }
    for (i = 0; i < 64u; i++) {
        uint16_t v = rd16_le(hvar + i * 2u);
        if (v != sShadowHighWorks[i]) {
            uint16_t oldVal = sShadowHighWorks[i];
            uint16_t wid = (uint16_t)(0x5080u + i);
            sShadowHighWorks[i] = v;
            NitroPort_LiveSyncEmitWork(wid, oldVal, v);
#ifdef __3DS__
            {
                NitroOtelAttr attrs[3];
                NitroOtel_AttrInt(&attrs[0], "game.work.id", (int64_t)wid);
                NitroOtel_AttrInt(&attrs[1], "game.work.prev", (int64_t)oldVal);
                NitroOtel_AttrInt(&attrs[2], "game.work.value", (int64_t)v);
                NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "game.work", attrs, 3u,
                                        "ext event work 0x%04x: %u -> %u",
                                        (unsigned)wid, (unsigned)oldVal, (unsigned)v);
            }
#endif
        }
    }
    for (i = 0; i < 256u; i++) {
        uint16_t v = rd16_le(rgnv + i * 2u);
        if (v != sShadowRgnWorks[i]) {
            uint16_t oldVal = sShadowRgnWorks[i];
            uint16_t wid = (uint16_t)(0x5100u + i);
            sShadowRgnWorks[i] = v;
            NitroPort_LiveSyncEmitWork(wid, oldVal, v);
#ifdef __3DS__
            {
                NitroOtelAttr attrs[3];
                NitroOtel_AttrInt(&attrs[0], "game.work.id", (int64_t)wid);
                NitroOtel_AttrInt(&attrs[1], "game.work.prev", (int64_t)oldVal);
                NitroOtel_AttrInt(&attrs[2], "game.work.value", (int64_t)v);
                NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "game.work", attrs, 3u,
                                        "ext event work 0x%04x: %u -> %u",
                                        (unsigned)wid, (unsigned)oldVal, (unsigned)v);
            }
#endif
        }
    }

    /* Catch any direct-buffer writes to EVNT / RGNF / RGNV+0x200 flags that
     * bypassed EventWork_FlagSet (normal script/trainer changes already synced
     * the shadow via LiveSyncExt_OnFlagNotified, so they never double-fire). */
    bb2_diff_flag_bank(evnt, sShadowExtFlags, 128u, 0x3000u);
    bb2_diff_flag_bank(rgnf, sShadowRgnFlags, 384u, 0x3400u);
    bb2_diff_flag_bank(rgnv + 0x200u, sShadowRgnExtraFlags, 64u, 0x4400u);
    LiveSyncExt_DiffUnwritten();
}
