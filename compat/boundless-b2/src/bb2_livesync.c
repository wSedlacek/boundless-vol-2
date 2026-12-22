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
        NitroPort_OtelSetBuildVariant(bb2_is_vol2() ? "bb2_vol2" : "bb2_vol1");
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

/* Verified 1:1 bijective mapping from Boundless Black 2 internal species IDs
 * 710..1085 to National Dex IDs 650..1025 (from a/0/0/2 personal table). */
static const uint16_t kBb2InternalToNatDex[376] = {
    656, 657, 658, 661, 662, 663, 669, 670, 671, 674, 675, 742, 743, 744, 745, 819,
    820, 862, 919, 920, 921, 922, 923, 928, 929, 930, 980, 690, 691, 751, 752, 767,
    768, 833, 834, 846, 847, 938, 939, 960, 961, 672, 673, 749, 750, 821, 822, 823,
    827, 828, 915, 916, 917, 918, 926, 927, 940, 941, 781, 659, 660, 831, 832, 835,
    836, 682, 683, 734, 735, 771, 965, 966, 684, 685, 837, 838, 839, 702, 731, 732,
    733, 736, 737, 738, 843, 844, 872, 873, 932, 933, 934, 667, 668, 694, 695, 924,
    925, 759, 760, 650, 651, 652, 653, 654, 655, 686, 687, 950, 764, 757, 758, 747,
    748, 779, 863, 852, 853, 878, 879, 848, 849, 935, 936, 937, 957, 958, 959, 904,
    753, 754, 856, 857, 858, 714, 715, 850, 851, 707, 777, 944, 945, 969, 970, 903,
    859, 860, 861, 962, 948, 949, 692, 693, 829, 830, 870, 845, 871, 677, 678, 942,
    943, 755, 756, 778, 704, 705, 706, 876, 968, 703, 769, 946, 840, 664, 665, 666,
    953, 824, 825, 826, 877, 955, 956, 967, 696, 697, 854, 855, 761, 762, 763, 679,
    680, 681, 999, 1000, 954, 739, 740, 766, 813, 814, 815, 868, 869, 676, 710, 711,
    708, 709, 951, 952, 701, 700, 981, 973, 971, 972, 774, 741, 931, 776, 884, 775,
    885, 886, 887, 963, 964, 746, 977, 978, 782, 783, 784, 875, 780, 688, 689, 976,
    712, 713, 841, 842, 983, 975, 883, 882, 902, 897, 717, 786, 892, 698, 699, 890,
    788, 719, 1015, 787, 773, 802, 896, 900, 795, 724, 770, 722, 723, 725, 726, 727,
    728, 729, 730, 810, 811, 812, 816, 817, 818, 906, 907, 908, 909, 910, 911, 912,
    913, 914, 716, 791, 792, 888, 889, 998, 1007, 1008, 718, 899, 979, 901, 785, 801,
    1001, 1003, 1004, 794, 793, 865, 1018, 721, 765, 864, 866, 880, 881, 996, 997, 1016,
    905, 982, 807, 974, 1011, 1013, 1019, 796, 797, 798, 799, 803, 804, 805, 806, 808,
    809, 893, 898, 947, 1012, 1017, 789, 790, 800, 984, 985, 986, 987, 988, 989, 1005,
    1009, 1020, 1021, 720, 772, 867, 874, 891, 894, 895, 990, 991, 992, 993, 994, 995,
    1002, 1006, 1010, 1014, 1022, 1023, 1024, 1025,
};

uint16_t LiveSyncExt_NormalizeSpecies(uint16_t species)
{
    if (species >= BB2_EXT_SPECIES_FIRST && species <= BB2_EXT_SPECIES_LAST) {
        return kBb2InternalToNatDex[species - BB2_EXT_SPECIES_FIRST];
    }
    return species;
}

uint16_t bb2_natdex_to_internal_species(uint16_t natdex)
{
    if (natdex >= 650u && natdex <= 1025u) {
        for (uint16_t i = 0; i < BB2_EXT_SPECIES_COUNT; i++) {
            if (kBb2InternalToNatDex[i] == natdex) {
                return (uint16_t)(BB2_EXT_SPECIES_FIRST + i);
            }
        }
    }
    return natdex;
}

void LiveSyncExt_OnFlagNotified(uint16_t flagId, uint8_t value)
{
    uint8_t *dst = NULL;
    uint32_t bit = 0;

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
}
