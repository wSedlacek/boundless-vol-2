#include "bb2_pml.h"
#include "bb2_compat.h"
#include "bb2_ext_save.h"

#include <stddef.h>

/* ============================================================================
 * Little-Endian Helpers
 * ============================================================================ */

static inline uint16_t rd16(const uint8_t *p)
{
    return (uint16_t)p[0] | (uint16_t)((uint16_t)p[1] << 8);
}

static inline uint32_t rd32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

/* ============================================================================
 * Domain A: Archive Remap, AreaData Seasons, Zone 0x44A Billboard Fog
 * ============================================================================ */

#define AL4_ARC_REMAP_TABLE    0x02215B98u /* 273 * 6B */
#define AL4_ARC_REMAP_COUNT    273u
#define AL4_AREA_SEASONS_TABLE 0x022168A8u /* 485 * 1B */
#define AL4_AREA_SEASONS_COUNT 485u

#include "constants/arc.h"
#include "trainer_difficulty.h"
#include "gfl/archive/archive_arc_tool.h"

static bool sDrawingFieldBillboards;

/* All 18 BW1 Hilbert & Hilda overworld BTX0 sprites already present in vanilla Black 2 a/0/4/8 */
static const uint8_t kBw1OwMap[18] = {
    /* Boy (Nate 209..217 -> Hilbert): Walk/Run, Bike, Surf, ItemGet, Save, PC, Cutin, Dowsing, Fish */
      7u,   8u,   9u, 137u, 139u, 141u, 154u, 156u, 158u,
    /* Girl (Rosa 218..226 -> Hilda):  Walk/Run, Bike, Surf, ItemGet, Save, PC, Cutin, Dowsing, Fish */
     10u,  11u,  12u, 138u, 140u, 142u, 155u, 157u, 159u,
};

static uint32_t bb2_bw1_remap_file(uint32_t arc_id, uint32_t file_id)
{
    uint32_t mapped = file_id;
    bool check_max = false;

    switch (arc_id) {
    case 30u: /* a/0/3/0: Mini walking sprites (BW1 appended at 26..29) */
        if (file_id >= 4u && file_id <= 7u) { mapped = file_id + 22u; check_max = true; }
        break;
    case 39u: /* a/0/3/9: Trainer Card (BW1 RGCN at 98; spliced rank palettes at 99..111) */
        if (file_id == 36u) { mapped = 98u; check_max = true; }
        else if (file_id >= 8u && file_id <= 14u) { mapped = file_id + 91u; check_max = true; }
        else if (file_id >= 18u && file_id <= 23u) { mapped = file_id + 88u; check_max = true; }
        break;
    case 48u: /* a/0/4/8: Overworld BTX0 sprites (all 18 native in Black 2) */
        if (file_id >= 209u && file_id <= 226u) { mapped = kBw1OwMap[file_id - 209u]; }
        break;
    case 63u: /* a/0/6/3 & a/0/7/2: Battle backsprites (Hilbert=88..95, Hilda=96..103 native) */
    case 72u:
        if (file_id <= 15u) { mapped = file_id + 88u; }
        else if (file_id >= 72u && file_id <= 87u) { mapped = file_id + 16u; }
        break;
    case 71u: /* a/0/7/1: Battle front sprites (Hilbert=1152..1159, Hilda=1160..1167 native) */
        if (file_id <= 15u) { mapped = file_id + 1152u; }
        else if (file_id >= 1136u && file_id <= 1151u) { mapped = file_id + 16u; }
        break;
    case 116u: /* a/1/1/6: Fly 3D BMD0s (BW1 appended at 634..637 after Transitions V32.3 [310..633]) */
        if (file_id == 58u) { mapped = 634u; check_max = true; }
        else if (file_id == 66u) { mapped = 635u; check_max = true; }
        else if (file_id == 138u) { mapped = 636u; check_max = true; }
        else if (file_id == 142u) { mapped = 637u; check_max = true; }
        break;
    case 132u: /* a/1/3/2: Xtransceiver portraits + eyes/mouth (BW1 appended at 201..214) */
        if (file_id == 1u) { mapped = 201u; check_max = true; }
        else if (file_id == 16u || file_id == 17u) { mapped = file_id + 186u; check_max = true; }
        else if (file_id >= 52u && file_id <= 55u) { mapped = file_id + 152u; check_max = true; }
        else if (file_id == 2u) { mapped = 208u; check_max = true; }
        else if (file_id == 18u || file_id == 19u) { mapped = file_id + 191u; check_max = true; }
        else if (file_id >= 56u && file_id <= 59u) { mapped = file_id + 155u; check_max = true; }
        break;
    case 158u: /* a/1/5/8: 3D field cutscene models (fmdl_hero=233, fmdl_heroine=234 native) */
        if (file_id == 239u) { mapped = 233u; }
        else if (file_id == 240u) { mapped = 234u; }
        break;
    case 291u: /* a/2/9/1: Static trainer portraits (Hilbert=364..365/368..369, Hilda=366..367/370..371) */
        if (file_id <= 3u) { mapped = file_id + 364u; }
        else if (file_id >= 360u && file_id <= 363u) { mapped = file_id + 8u; }
        break;
    default:
        break;
    }

    if (check_max && mapped != file_id && mapped >= GFL_ArcSystemGetDataMax(arc_id)) {
        return file_id;
    }
    return mapped;
}

uint32_t bb2_remap_arc_file_id(uint32_t arc_id, uint32_t file_id)
{
    uint16_t style = bb2_get_alt_style();
    if (style == 2u) {
        return bb2_bw1_remap_file(arc_id, file_id);
    }
    if (style != 1u) {
        return file_id;
    }
    const uint8_t *tbl = bb2_al4_ptr(AL4_ARC_REMAP_TABLE, AL4_ARC_REMAP_COUNT * 6u);
    if (tbl == NULL) {
        return file_id;
    }
    for (uint32_t i = 0; i < AL4_ARC_REMAP_COUNT; ++i) {
        const uint8_t *e = tbl + i * 6u;
        if (rd16(e + 0) == arc_id && rd16(e + 2) == file_id) {
            return rd16(e + 4);
        }
    }
    return file_id;
}

bool bb2_area_has_seasons(uint16_t area_id)
{
    if (area_id <= 0x198u) {
        return area_id >= 2u && area_id < 0x11Au;
    }
    uint32_t idx = (uint32_t)area_id - 0x199u;
    if (idx >= AL4_AREA_SEASONS_COUNT) {
        return false;
    }
    const uint8_t *tbl = bb2_al4_ptr(AL4_AREA_SEASONS_TABLE, AL4_AREA_SEASONS_COUNT);
    return tbl != NULL && tbl[idx] != 0;
}

void bb2_set_drawing_field_billboards(bool active)
{
    sDrawingFieldBillboards = active;
}

bool bb2_should_suppress_billboard_fog(uint16_t zone_id)
{
    return sDrawingFieldBillboards && zone_id == 0x044Au;
}

/* ============================================================================
 * Domain C: Form Assets, Icons, Sprites, Auto-Forms, Level Caps, Evolution
 * ============================================================================ */

#define AL4_FORM_ASSET_TABLE   0x02205498u /* 307 * 14B */
#define AL4_FORM_ASSET_COUNT   307u
#define AL4_AUTO_FORM_TABLE    0x02207B7Cu /* 32 * 8B */
#define AL4_AUTO_FORM_COUNT    32u
#define AL4_PLATE_TYPES_TABLE  0x02220FF4u /* 16 * 1B */

static uint32_t sAutoFormStrict;
static void *sPendingItemFormPkm;
static uint32_t sPendingItemNewForm;

static void *sCachedGameData;
static uint32_t sEvoPendingPid;
static uint16_t sEvoPendingSpecies;
static uint16_t sEvoPendingFormPlus1;

bool bb2_find_form_asset(uint16_t species, uint16_t form, Bb2FormAsset *out)
{
    const uint8_t *tbl = bb2_al4_ptr(AL4_FORM_ASSET_TABLE, AL4_FORM_ASSET_COUNT * 14u);
    if (tbl == NULL) {
        return false;
    }
    for (uint32_t i = 0; i < AL4_FORM_ASSET_COUNT; ++i) {
        const uint8_t *e = tbl + i * 14u;
        if (rd16(e + 0) == species && rd16(e + 2) == form) {
            if (out != NULL) {
                out->species = rd16(e + 0);
                out->form = rd16(e + 2);
                out->sprite_base = rd16(e + 4);
                out->icon_file = rd16(e + 6);
                out->icon_palette = rd16(e + 8);
                out->voice_id = rd16(e + 10);
                out->sprite_offset = rd16(e + 12);
            }
            return true;
        }
    }
    return false;
}

bool bb2_get_icon_index(uint16_t species, uint16_t form, bool egg, uint32_t *out_idx)
{
    if (egg) return false;
    Bb2FormAsset asset;
    if (bb2_find_form_asset(species, form, &asset)) {
        *out_idx = asset.icon_file;
        return true;
    }
    if (rom_species_is_extended(species)) {
        uint32_t ext_idx = (uint32_t)(species - ROM_SPECIES_EXT_FIRST);
        *out_idx = (ext_idx + 0x2F3u) * 2u;
        return true;
    }
    return false;
}

bool bb2_get_icon_palette(uint16_t species, uint16_t form, bool egg, uint8_t *out_pal)
{
    if (egg) return false;
    Bb2FormAsset asset;
    if (bb2_find_form_asset(species, form, &asset)) {
        *out_pal = (uint8_t)asset.icon_palette;
        return true;
    }
    if (rom_species_is_extended(species)) {
        uint32_t ext_idx = (uint32_t)(species - ROM_SPECIES_EXT_FIRST);
        const uint8_t *meta = bb2_al4_ptr(AL4_EXT_SPECIES_META, ROM_SPECIES_EXT_COUNT * 2u);
        if (meta != NULL) {
            *out_pal = (uint8_t)(rd16(meta + ext_idx * 2u) >> EXT_SPECIES_META_PAL_SHIFT);
            return true;
        }
    }
    return false;
}

bool bb2_get_pokemon_sprite_base(uint16_t species, uint16_t form, uint32_t rare, uint32_t dir, bool egg,
                                 uint32_t *base, uint32_t *dir_off, uint32_t *sex_off, uint32_t *rare_off)
{
    if (egg) return false;
    Bb2FormAsset asset;
    bool has_override = bb2_find_form_asset(species, form, &asset);
    bool is_ext = rom_species_is_extended(species);
    if (!has_override && !is_ext) {
        return false;
    }
    if (base != NULL) {
        *base = has_override ? (uint32_t)asset.sprite_base
                             : ((uint32_t)(species - ROM_SPECIES_EXT_FIRST) * 20u + 0x3AD9u);
    }
    if (dir_off != NULL) *dir_off = (dir != 0) ? 9u : 0u;
    if (sex_off != NULL) *sex_off = 0u;
    if (rare_off != NULL) *rare_off = rare;
    return true;
}

bool bb2_is_kyurem_transformed(uint16_t species, uint8_t form)
{
    if (form == 0) return false;
    return species == 646u || species == 1054u || species == 1048u;
}

uint32_t bb2_item_get_arceus_plate_type(uint16_t item)
{
    if (item >= 298u && item <= 313u) {
        const uint8_t *tbl = bb2_al4_ptr(AL4_PLATE_TYPES_TABLE, 16u);
        if (tbl != NULL) {
            return tbl[item - 298u];
        }
        static const uint8_t kFallback[16] = {9,10,12,11,14,1,3,4,2,13,6,5,7,15,16,8};
        return kFallback[item - 298u];
    }
    if (item == 798u) { /* Pixie Plate -> TYPE_FAIRY (17) */
        return 17u;
    }
    return 0u; /* TYPE_NORMAL */
}

void bb2_auto_form_set_strict(uint32_t strict) { sAutoFormStrict = strict; }
uint32_t bb2_auto_form_is_strict(void) { return sAutoFormStrict; }
void bb2_auto_form_set_pending_item(void *pkm, uint32_t new_form)
{
    sPendingItemFormPkm = pkm;
    sPendingItemNewForm = new_form;
}
void *bb2_auto_form_get_pending_pkm(void) { return sPendingItemFormPkm; }
uint32_t bb2_auto_form_get_pending_form(void) { return sPendingItemNewForm; }

bool bb2_is_auto_form_managed(uint16_t species, uint32_t form)
{
    const uint8_t *tbl = bb2_al4_ptr(AL4_AUTO_FORM_TABLE, AL4_AUTO_FORM_COUNT * 8u);
    if (tbl == NULL) return false;
    for (uint32_t i = 0; i < AL4_AUTO_FORM_COUNT; ++i) {
        const uint8_t *r = tbl + i * 8u;
        uint16_t rsp = rd16(r + 0);
        if (rsp == 0 || rsp != species) continue;
        uint16_t rtype = rd16(r + 2);
        uint16_t rform = rd16(r + 6);
        if (sAutoFormStrict == 0) {
            if (form == 0) return true;
            if (rtype != 3u && rform == form) return true;
        } else {
            if (rtype == 2u || rtype == 3u) continue;
            if (form == 0 || rform == form) return true;
        }
    }
    return false;
}

uint32_t bb2_compute_auto_form(uint16_t species, uint32_t pid, uint32_t sex, uint32_t item)
{
    const uint8_t *tbl = bb2_al4_ptr(AL4_AUTO_FORM_TABLE, AL4_AUTO_FORM_COUNT * 8u);
    if (tbl == NULL) return 0;
    for (uint32_t i = 0; i < AL4_AUTO_FORM_COUNT; ++i) {
        const uint8_t *r = tbl + i * 8u;
        uint16_t rsp = rd16(r + 0);
        if (rsp == 0 || rsp != species) continue;
        uint16_t rtype = rd16(r + 2);
        uint16_t rparam = rd16(r + 4);
        uint16_t rform = rd16(r + 6);
        if (rtype == 2u) {
            return rform;
        }
        if (rtype == 3u) {
            uint32_t h = (pid * 0x9E3779B1u) >> 16;
            return (((uint32_t)rparam * h) >> 16) + rform;
        }
        if (rtype == 0u) {
            if (sex == 1u) return rform; /* GENDER_FEMALE */
        } else {
            if (item == rparam) return rform;
        }
    }
    return 0;
}

bool bb2_is_unwritten_base(void) {
    static int sUnwrittenBaseDetect = -1;
    if (sUnwrittenBaseDetect < 0) {
        uint32_t files = GFL_ArcSystemGetDataMax(ARCID_TRPOKE);
        if (files == 0u) return false;
        uint32_t hdr[4] = {0};
        GFL_ArcSystemReadRange(hdr, ARCID_TRPOKE, files - 1u, 0u, sizeof(hdr));
        if (hdr[0] == 0u) return false;
        sUnwrittenBaseDetect = bb2_tr3d_count(hdr) > 0u;
    }
    return sUnwrittenBaseDetect > 0;
}

uint32_t bb2_get_level_cap(uint32_t badge_mask)
{
    extern uint32_t bb2_battle_get_difficulty_mode(void);
    extern uint32_t bb2_battle_get_post_unova_cap(bool is_unwritten_base);
    extern int bb2_battle_check_event_flag(uint16_t flagId);
    uint32_t diff = bb2_battle_get_difficulty_mode();
    if (diff == 0u) {
        return 0u; /* Easy Mode: level caps disabled */
    }
    /* Layer 2 Vol. II EXP-calibrated level caps (auto-detected from a/0/2/1:
     * Cut (15) == 65 BP && Rock Smash (249) == 60 BP; Layer 1 Vol. I keeps Base caps verbatim). */
    bool is_unwritten_base = bb2_is_unwritten_base();
    if (is_unwritten_base) {
        uint32_t johto_cap = bb2_battle_get_post_unova_cap(true);
        if (johto_cap != 0u) {
            return johto_cap;
        }
    }
    static const uint8_t kBadgeCaps[9] = { 15, 21, 28, 34, 38, 45, 53, 58, 74 };
    uint32_t over = bb2_get_level_cap_override();
    if (over > 99u) {
        return 0u;
    }
    uint32_t m = badge_mask & 0xFFu;
    uint32_t count = 0;
    while (m != 0) {
        count += m & 1u;
        m >>= 1;
    }
    if (count > 8u) count = 8u;
    uint32_t cap = kBadgeCaps[count];
    if (over > cap) {
        cap = over;
    }
    if (is_unwritten_base) {
        static const uint8_t kUnovaBase[8]  = { 15u, 21u, 28u, 34u, 38u, 45u, 53u, 58u };
        static const uint8_t kUnovaVol2[8]  = { 13u, 18u, 24u, 30u, 35u, 41u, 47u, 52u };
        for (uint32_t i = 0u; i < 8u; ++i) {
            if (cap == (uint32_t)kUnovaBase[i]) {
                /* Normal & Challenge share kUnovaVol2[i] so Challenge +1..+4 native zone offsets sit above the player's cap! */
                return (uint32_t)kUnovaVol2[i];
            }
        }
        /* Flag 0x0375 = Ghetsis defeated: Lv 57 for Colress/Ghetsis -> Lv 62 for E4/Iris (shared Normal & Challenge) */
        return (cap == 74u && !bb2_battle_check_event_flag(0x0375u)) ? 57u : 62u;
    }
    return cap;
}

uint32_t bb2_grow_table_get_lv_exp(const unsigned int *cache, uint32_t level)
{
    if (level <= 100u) {
        return cache[level];
    }
    uint32_t exp100 = cache[100];
    uint32_t exp99 = cache[99];
    return exp100 + (level - 100u) * (exp100 - exp99);
}

void bb2_cache_game_data(void *game_data) { sCachedGameData = game_data; }
void *bb2_get_cached_game_data(void) { return sCachedGameData; }

void bb2_evo_clear_pending(void) { sEvoPendingFormPlus1 = 0; }
void bb2_evo_set_pending(uint32_t pid, uint16_t species, uint16_t form_plus_1)
{
    sEvoPendingPid = pid;
    sEvoPendingSpecies = species;
    sEvoPendingFormPlus1 = form_plus_1;
}

bool bb2_evo_match_pending(uint32_t pid, uint16_t species, uint16_t *out_form)
{
    if (sEvoPendingFormPlus1 != 0 && sEvoPendingSpecies == species && sEvoPendingPid == pid) {
        *out_form = (uint16_t)(sEvoPendingFormPlus1 - 1u);
        return true;
    }
    return false;
}

uint16_t bb2_evo_get_form_file_id(uint16_t species, uint16_t form)
{
    typedef struct { uint16_t sp; uint8_t f_lo, f_hi; uint16_t base_id; } EvoFormMap;
    static const EvoFormMap kMap[] = {
        {19,1,1,1232}, {20,1,1,1233}, {25,1,14,1234}, {26,1,1,1249},
        {27,1,1,1252}, {28,1,1,1253}, {37,1,1,1255}, {38,1,1,1256},
        {50,1,1,1257}, {51,1,1,1258}, {52,1,2,1259}, {53,1,1,1262},
        {58,1,1,1263}, {59,1,1,1264}, {74,1,1,1268}, {75,1,1,1269},
        {76,1,1,1270}, {77,1,1,1271}, {78,1,1,1272}, {79,1,1,1273},
        {80,1,1,1274}, {83,1,1,1276}, {88,1,1,1277}, {89,1,1,1278},
        {100,1,1,1282}, {101,1,1,1283}, {103,1,1,1284}, {105,1,1,1285},
        {110,1,1,1286}, {122,1,1,1289}, {128,1,3,1291}, {144,1,1,1299},
        {145,1,1,1300}, {146,1,1,1301}, {157,1,1,1306}, {194,1,1,1309},
        {199,1,1,1310}, {211,1,1,1312}, {215,1,1,1315}, {222,1,1,1316},
        {263,1,1,1323}, {264,1,1,1324}, {483,1,1,1355}, {484,1,1,1356},
        {493,17,17,1375}, {503,1,1,1377}, {549,1,1,1381}, {550,2,2,1383},
        {554,1,1,1384}, {555,2,2,1386}, {562,1,1,1389}, {570,1,1,1391},
        {571,1,1,1392}, {618,1,1,1395}, {628,1,1,1397}, {712,2,2,1399},
        {716,1,4,1401}, {717,1,5,1405}, {718,1,4,1411}, {723,1,1,1415},
        {724,1,2,1416}, {761,1,1,1422}, {830,1,1,1430}, {868,1,1,1439},
        {875,1,1,1443}, {876,1,1,1444}, {877,1,1,1445}, {885,1,19,1446},
        {928,1,7,1473}, {929,1,3,1480}, {930,1,3,1483}, {941,1,2,1489},
        {951,1,1,1497}, {958,1,1,1498}, {962,1,1,1499}, {970,1,17,1503},
        {975,1,1,1520}, {1008,1,3,1526}, {1011,1,1,1531}, {1030,1,1,1533},
        {1048,1,2,1536}, {1051,1,3,1538}, {1054,1,2,1541}, {1065,1,1,1544},
    };
    if (form == 0) {
        return species;
    }
    for (size_t i = 0; i < sizeof(kMap) / sizeof(kMap[0]); ++i) {
        if (kMap[i].sp == species && form >= kMap[i].f_lo && form <= kMap[i].f_hi) {
            return (uint16_t)(kMap[i].base_id + (form - kMap[i].f_lo));
        }
    }
    return species;
}

bool bb2_toxtricity_nature_matches(uint32_t form_idx, uint32_t nature)
{
    static const uint32_t kMasks[2] = { 0x01486B5Du, 0x00B794A2u };
    if (form_idx > 1u || nature >= 32u) return false;
    return ((kMasks[form_idx] >> nature) & 1u) != 0;
}

/* ============================================================================
 * Domain D: Items, Trainers, Boss Overrides, Cries, Streamed BGM, Beacons, UI
 * ============================================================================ */

#define AL4_TYPE_PAL_TABLE      0x02210F58u /* 18 * 1B */
#define AL4_DUMMY_ITEMS         0x02213BF8u /* 37 * 4B */
#define AL4_UNHOLDABLE_ITEMS    0x02213C8Cu /* 37 * 4B */
#define AL4_BEACON_ZONES_LO     0x02216660u /* 21 * 2B (616..636) */
#define AL4_BEACON_ZONES_HI     0x0221668Au /* 244 * 2B (1024..1267) */
#define AL4_BOSS_TR_IDS         0x02216D20u /* 57 * 2B */
#define AL4_BOSS_TR_COUNTS      0x02216D92u /* 57 * 1B */
#define AL4_BOSS_TR_NUM         57u
#define AL4_BGM_STRM_TABLE      0x02219260u /* 74 * 2B (2416..2489) */
#define AL4_OST_V25_STRM_HOOK   0x022191AEu /* BL 0x02222100 = 0xFFA7F008 */
#define AL4_OST_V25_STRM_LUT    0x0222213Cu /* 39 * 1B (2964..3002 -> STRM id, 0xFF=none) */
#define AL4_TR_CLASS_RES        0x0221BC18u /* 512 * 4B */
#define AL4_TR_FRONT_SPRITES    0x0221C418u /* 512 * 2B */
#define AL4_TR_BACK_SPRITES     0x0221C850u /* 36 * 4B */
#define AL4_TR_BACK_COUNT       36u

bool bb2_item_get_ext_graphics_id(uint16_t item, uint32_t is_palette, unsigned int *out_id)
{
    int32_t idx = bb2_item_ext_dense_index(item);
    if (idx < 0) return false;
    *out_id = 0x0401u + (uint32_t)idx * 2u + (is_palette ? 1u : 0u);
    return true;
}

bool bb2_item_is_unholdable(uint16_t item)
{
    if (item > BB2_ITEM_LAST) return false;
    const uint8_t *tbl = bb2_al4_ptr(AL4_UNHOLDABLE_ITEMS, 37u * 4u);
    if (tbl == NULL) return false;
    uint32_t word = rd32(tbl + ((uint32_t)item >> 5) * 4u);
    return ((word >> (item & 31u)) & 1u) != 0;
}

bool bb2_item_is_dummy(uint16_t item)
{
    if (item > BB2_ITEM_LAST) return true;
    const uint8_t *tbl = bb2_al4_ptr(AL4_DUMMY_ITEMS, 37u * 4u);
    if (tbl == NULL) return false;
    uint32_t word = rd32(tbl + ((uint32_t)item >> 5) * 4u);
    return ((word >> (item & 31u)) & 1u) != 0;
}

uint8_t bb2_trainer_class_get_sex(uint16_t tr_class)
{
    if (tr_class >= 512u) return 0;
    const uint8_t *tbl = bb2_al4_ptr(AL4_TR_CLASS_RES, 512u * 4u);
    return tbl != NULL ? tbl[tr_class * 4u + 1u] : 0;
}

uint16_t bb2_trainer_class_get_eye_bgm(uint16_t tr_class)
{
    if (tr_class >= 512u) return 0;
    const uint8_t *tbl = bb2_al4_ptr(AL4_TR_CLASS_RES, 512u * 4u);
    return tbl != NULL ? rd16(tbl + tr_class * 4u + 2u) : 0;
}

uint16_t bb2_trainer_class_get_front_sprite(uint16_t tr_class)
{
    if (tr_class >= 512u) return 0;
    const uint8_t *tbl = bb2_al4_ptr(AL4_TR_FRONT_SPRITES, 512u * 2u);
    return tbl != NULL ? rd16(tbl + tr_class * 2u) : 0;
}

bool bb2_trainer_class_get_back_sprite(uint16_t tr_class, uint16_t *out_sprite)
{
    const uint8_t *tbl = bb2_al4_ptr(AL4_TR_BACK_SPRITES, AL4_TR_BACK_COUNT * 4u);
    if (tbl == NULL) return false;
    for (uint32_t i = 0; i < AL4_TR_BACK_COUNT; ++i) {
        if (rd16(tbl + i * 4u) == tr_class) {
            *out_sprite = rd16(tbl + i * 4u + 2u);
            return true;
        }
    }
    return false;
}

int bb2_boss_trainer_find(uint16_t trainer_id, uint8_t *out_slots)
{
    const uint8_t *ids = bb2_al4_ptr(AL4_BOSS_TR_IDS, AL4_BOSS_TR_NUM * 2u);
    const uint8_t *cnts = bb2_al4_ptr(AL4_BOSS_TR_COUNTS, AL4_BOSS_TR_NUM);
    if (ids == NULL || cnts == NULL) return -1;
    for (uint32_t i = 0; i < AL4_BOSS_TR_NUM; ++i) {
        if (rd16(ids + i * 2u) == trainer_id) {
            if (out_slots != NULL) *out_slots = cnts[i];
            return (int)i;
        }
    }
    return -1;
}

bool bb2_voice_get_resource(uint16_t species, uint16_t form, unsigned int *out_wave_arc)
{
    Bb2FormAsset asset;
    if (bb2_find_form_asset(species, form, &asset) && asset.voice_id != 0xFFFFu) {
        *out_wave_arc = asset.voice_id;
        return true;
    }
    if (rom_species_is_extended(species)) {
        *out_wave_arc = (uint32_t)species + 1580u;
        return true;
    }
    return false;
}

bool bb2_voice_is_custom(uint16_t species, uint16_t form)
{
    if (rom_species_is_extended(species)) {
        return true;
    }
    Bb2FormAsset asset;
    return bb2_find_form_asset(species, form, &asset) && asset.voice_id != 0xFFFFu;
}

int16_t bb2_bgm_seq_to_stream(uint32_t seq_no)
{
    /* OST V25 / 2026-12-22 (BB2 v1.1.0) patched AL4 0x022191AE to `bl 0x02222100`
     * with a 39-byte STRM LUT at 0x0222213C for seq 2964..3002.
     * OST 2026-12-28 replaced custom STRMs with VIR8 SWARs and placed `cmp r4, #0x49`
     * (0x2C49) at 0x02222100 followed by the trainer BGM table at 0x02222114. */
    if (bb2_al4_u32(AL4_OST_V25_STRM_HOOK) == 0xFFA7F008u &&
        bb2_al4_u16(0x02222100u) != 0x2C49u &&
        seq_no >= 2964u && seq_no <= 3002u) {
        uint8_t strm = bb2_al4_u8(AL4_OST_V25_STRM_LUT + (seq_no - 2964u));
        return (strm != 0xFFu) ? (int16_t)strm : -1;
    }

    if (seq_no < 2416u || seq_no > 2489u) {
        return -1;
    }
    const uint8_t *tbl = bb2_al4_ptr(AL4_BGM_STRM_TABLE, 74u * 2u);
    if (tbl == NULL) return -1;
    return (int16_t)rd16(tbl + (seq_no - 2416u) * 2u);
}

uint16_t bb2_beacon_remap_zone(uint16_t zone_id)
{
    if (zone_id <= 614u) {
        return zone_id;
    }
    if (zone_id >= 616u && zone_id <= 636u) {
        const uint8_t *tbl = bb2_al4_ptr(AL4_BEACON_ZONES_LO, 21u * 2u);
        return tbl != NULL ? rd16(tbl + (zone_id - 616u) * 2u) : 0u;
    }
    if (zone_id >= 1024u && zone_id <= 1267u) {
        const uint8_t *tbl = bb2_al4_ptr(AL4_BEACON_ZONES_HI, 244u * 2u);
        return tbl != NULL ? rd16(tbl + (zone_id - 1024u) * 2u) : 0u;
    }
    return 0u;
}

uint8_t bb2_type_icon_palette(uint32_t type)
{
    static const uint8_t kPal[18] = {0,0,1,1,0,0,2,1,0,0,1,2,0,1,1,2,0,2};
    if (type >= 18u) return 0u;
    const uint8_t *tbl = bb2_al4_ptr(AL4_TYPE_PAL_TABLE, 18u);
    return tbl != NULL ? tbl[type] : kPal[type];
}
