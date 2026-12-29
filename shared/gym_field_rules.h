#ifndef BOUNDLESS_SHARED_GYM_FIELD_RULES_H
#define BOUNDLESS_SHARED_GYM_FIELD_RULES_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* ============================================================================
 * Symmetric Gym & Elite Four Field Effects (shared by NDS ARM5TE & 3DS ARM11)
 *
 * Every rule applies identically to both sides (player and leader) in Vol. II
 * (and Unwritten when compiled with unwritten_bw1_offsets.h or GFR_INCLUDE_UNWRITTEN).
 * Vol. I battles never invoke these hooks.
 *
 * Damage multipliers use Gen 5 Q12 fixed-point (0x1000 = 4096 = 1.0x), applied
 * through native BattleEventVar_MulValue(BATTLE_EVAR_RATIO, ratio) right after
 * BATTLE_EVENT_CALCULATION_DAMAGE handlers run on both platforms so live damage
 * and active-battler AI forecasts stay bit-identical.
 * ============================================================================ */

#if !defined(GFR_INCLUDE_UNWRITTEN) && defined(__has_include)
#if __has_include("unwritten_bw1_offsets.h")
#define GFR_INCLUDE_UNWRITTEN 1
#endif
#endif

enum {
    GFR_RATIO_ONE   = 4096u, /* 1.0x */
    GFR_RATIO_120   = 4915u, /* 1.2x */
    GFR_RATIO_130   = 5325u, /* 1.3x */
    GFR_RATIO_080   = 3277u, /* 0.8x */
    GFR_RATIO_050   = 2048u, /* 0.5x */
    GFR_MSG_BASE    = 265u,  /* First appended string ID in a/0/0/2[19] */
};

typedef enum {
    GFR_NONE              = 0,
    /* Message order follows rule order, skipping the four weather entries. */
    GFR_LIVE_AMPLIFIERS   = 1,  /* Virbank (Roxie): sound moves x1.2 */
    GFR_SILK_CANOPY       = 2,  /* Castelia (Burgh): x1.2 vs lowered Speed stage */
    GFR_CATWALK_SPOTLIGHT = 3,  /* Nimbasa (Elesa): U-turn/Volt Switch/Flip Turn x1.3 */
    GFR_WIND_TUNNEL       = 4,  /* Mistralton (Skyla): Flying-type moves x1.2 */
    GFR_COUNTERWEIGHT     = 5,  /* Opelucid (Drayden): x1.2 if attacker took damage this turn */
    GFR_CLIFFHANGER       = 6,  /* Unova E4 (Shauntal): attacker <= 1/3 HP deals x1.3 */
    GFR_ALL_IN            = 7,  /* Unova E4 (Grimsley): moves with 0 < acc < 100 deal x1.2 */
    GFR_IRON_DOJO         = 8,  /* Unova E4 (Marshal): contact moves x1.2 */
    GFR_ASTRAL_CHAMBER    = 9,  /* Unova E4 (Caitlin): Psychic moves x1.2 */
    GFR_SWARM_SEASON      = 10, /* Sinnoh E4 (Aaron): Bug-type moves x1.2 */
    GFR_HAUNTED_FLOOR         = 11,
    GFR_LIGHTHOUSE_FORGE      = 12,
    GFR_DRAGONS_DEN           = 13,
    GFR_HALL_OF_MIRRORS   = 14, /* Indigo E4 (Will): x1.2 vs target with any raised stat */
    GFR_POISON_MIST       = 15, /* Indigo E4 (Koga): x1.3 vs poisoned target */
    GFR_IRON_RING         = 16, /* Indigo E4 (Bruno): punching moves x1.2 */
    GFR_FAVORITES         = 17, /* Indigo E4 (Karen): target at full HP takes x0.8 */
    GFR_CERULEAN_POOL         = 18,
    GFR_ELECTRIC_TERRAIN      = 19,
    GFR_HIDDEN_WALLS      = 20, /* Unwritten Fuchsia (Janine): priority > 0 moves x1.3 */
    GFR_MUSEUM_GUARD          = 21,
    /* Opening-weather rules (22..25): permanent weather (0xFF) until replaced */
    GFR_WEATHER_SAND      = 22, /* Driftveil (Clay): Sandstorm (4) */
    GFR_WEATHER_RAIN      = 23, /* Humilau (Marlon): Rain (2) */
    GFR_WEATHER_SNOW      = 24, /* Mahogany (Pryce): Snow/Hail (3) */
    GFR_WEATHER_SUN       = 25, /* Seafoam (Blaine): Harsh Sunlight (1) */
    GFR_TABLE_SERVICE         = 26,
    GFR_FIRST_LESSON          = 27,
    GFR_HIGH_ALTITUDE         = 28,
    GFR_ROLLING_MOMENTUM      = 29,
    GFR_GRASSY_TERRAIN        = 30,
    GFR_PSYCHIC_TERRAIN       = 31,
    GFR_CHAMPIONS_ARENA       = 32,
    GFR_FAULT_LINE            = 33,
    GFR_PHANTOM_STAGE         = 34,
    GFR_FIGHTING_SPIRIT       = 35,
    GFR_STEELWORKS            = 36,
    GFR_THIN_ICE              = 37,
    GFR_POWER_GRID            = 38,
    GFR_SWARM_RELAY           = 39,
    GFR_SECOND_WIND           = 40,
    GFR_ICE_BREAKER           = 41,
    GFR_BEDROCK               = 42,
    GFR_OVERGROWTH            = 43,
    GFR_RIPTIDE               = 44,
} GymFieldRule;

typedef struct {
    uint16_t trainer_id;
    uint8_t  rule;
    uint8_t  pad;
} GymFieldEntry;

typedef struct {
    uint16_t move_id;
    uint8_t  move_type;       /* 0=Normal..17=Fairy */
    uint8_t  move_acc;        /* a/0/2/1 accuracy: 0 or 101 = always hit */
    int8_t   move_priority;   /* a/0/2/1 signed priority */
    uint8_t  is_sound;        /* gfr_is_sound_move(move_id, flag8) */
    uint8_t  is_contact;      /* PML_MoveGetFlag(move_id, 0) != 0 */
    uint8_t  is_punch;        /* PML_MoveGetFlag(move_id, 7) != 0 */
    uint8_t  atk_took_damage; /* GetTurnFlag(atk, 2) != 0 */
    uint8_t  def_speed_stage; /* 0..12, 6 = neutral */
    uint8_t  def_has_boost;   /* any stat stage 1..7 > 6 */
    uint8_t  def_poisoned;    /* CheckCondition(def, CONDITION_POISON=5) != 0 */
    uint16_t atk_hp;
    uint16_t atk_max_hp;
    uint16_t def_hp;
    uint16_t def_max_hp;
} GymFieldMoveCtx;

/* Unified sound-move predicate across NDS AI, 3DS AI, Battle Info, and 3DS battle engine.
 * Covers Gen 5 native MOVE_FLAG_SOUND (bit 8) plus Gen 6-9 sound moves in Boundless. */
static inline int gfr_is_sound_move(uint16_t move_id, uint8_t native_flag8) {
    if (native_flag8 != 0u) return 1;
    switch (move_id) {
    case 568u: /* Noble Roar */
    case 574u: /* Disarming Voice */
    case 575u: /* Parting Shot */
    case 586u: /* Boomburst */
    case 590u: /* Confide */
    case 664u: /* Sparkling Aria */
    case 691u: /* Clanging Scales */
    case 775u: /* Clangorous Soul */
    case 786u: /* Overdrive */
    case 826u: /* Eerie Spell */
    case 871u: /* Torch Song */
    case 914u: /* Alluring Voice */
    case 917u: /* Psychic Noise */
        return 1;
    default:
        return 0;
    }
}

static inline int gfr_is_pivot_move(uint16_t move_id) {
    return move_id == 369u /* U-turn */ ||
           move_id == 521u /* Volt Switch */ ||
           move_id == 812u /* Flip Turn */;
}

/* Vol. II leader table (Unova Gyms, Unova E4, Johto Gyms, Indigo E4 — Normal + Unova Challenge).
 * Keep sorted by trainer_id; validated against data/unwritten/base/trainers_*.json in validate_base.py. */
static const GymFieldEntry kVol2GymFields[] = {
    {   38u, GFR_CLIFFHANGER,       0u }, /* Shauntal (Unova E4) */
    {   39u, GFR_IRON_DOJO,         0u }, /* Marshal (Unova E4) */
    {   40u, GFR_ALL_IN,            0u }, /* Grimsley (Unova E4) */
    {   41u, GFR_ASTRAL_CHAMBER,    0u }, /* Caitlin (Unova E4) */
    {  143u, GFR_CLIFFHANGER,       0u }, /* Shauntal (Unova E4 Rematch) */
    {  144u, GFR_IRON_DOJO,         0u }, /* Marshal (Unova E4 Rematch) */
    {  145u, GFR_ALL_IN,            0u }, /* Grimsley (Unova E4 Rematch) */
    {  146u, GFR_ASTRAL_CHAMBER,    0u }, /* Caitlin (Unova E4 Rematch) */
    {  153u, GFR_CATWALK_SPOTLIGHT, 0u }, /* Elesa (Nimbasa Gym) */
    {  154u, GFR_SILK_CANOPY,       0u }, /* Burgh (Castelia Gym) */
    {  155u, GFR_WIND_TUNNEL,       0u }, /* Skyla (Mistralton Gym) */
    {  156u, GFR_FIRST_LESSON,       0u },
    {  157u, GFR_LIVE_AMPLIFIERS,   0u }, /* Roxie (Virbank Gym) */
    {  158u, GFR_WEATHER_SAND,      0u }, /* Clay (Driftveil Gym) */
    {  159u, GFR_COUNTERWEIGHT,     0u }, /* Drayden (Opelucid Gym) */
    {  160u, GFR_WEATHER_RAIN,      0u }, /* Marlon (Humilau Gym) */
    {  764u, GFR_FIRST_LESSON,       0u },
    {  765u, GFR_LIVE_AMPLIFIERS,   0u }, /* Roxie (Challenge) */
    {  766u, GFR_SILK_CANOPY,       0u }, /* Burgh (Challenge) */
    {  767u, GFR_CATWALK_SPOTLIGHT, 0u }, /* Elesa (Challenge) */
    {  768u, GFR_WEATHER_SAND,      0u }, /* Clay (Challenge) */
    {  769u, GFR_WIND_TUNNEL,       0u }, /* Skyla (Challenge) */
    {  770u, GFR_COUNTERWEIGHT,     0u }, /* Drayden (Challenge) */
    {  771u, GFR_WEATHER_RAIN,      0u }, /* Marlon (Challenge) */
    {  772u, GFR_CLIFFHANGER,       0u }, /* Shauntal (Challenge) */
    {  773u, GFR_ALL_IN,            0u }, /* Grimsley (Challenge) */
    {  774u, GFR_IRON_DOJO,         0u }, /* Marshal (Challenge) */
    {  775u, GFR_ASTRAL_CHAMBER,    0u }, /* Caitlin (Challenge) */
    {  777u, GFR_CLIFFHANGER,       0u }, /* Shauntal (Rematch Challenge) */
    {  778u, GFR_ALL_IN,            0u }, /* Grimsley (Rematch Challenge) */
    {  779u, GFR_IRON_DOJO,         0u }, /* Marshal (Rematch Challenge) */
    {  780u, GFR_ASTRAL_CHAMBER,    0u }, /* Caitlin (Rematch Challenge) */
    { 1059u, GFR_SECOND_WIND,        0u }, /* Chuck (Cianwood Gym) */
    { 1061u, GFR_LIGHTHOUSE_FORGE,  0u }, /* Jasmine (Olivine Gym) */
    { 1070u, GFR_HAUNTED_FLOOR,     0u }, /* Morty (Ecruteak Gym) */
    { 1086u, GFR_HIGH_ALTITUDE,      0u },
    { 1108u, GFR_SWARM_RELAY,        0u }, /* Bugsy (Azalea Gym) */
    { 1141u, GFR_ROLLING_MOMENTUM,   0u },
    { 1153u, GFR_WEATHER_SNOW,      0u }, /* Pryce (Mahogany Gym) */
    { 1213u, GFR_DRAGONS_DEN,       0u }, /* Clair (Blackthorn Gym) */
    { 1237u, GFR_HALL_OF_MIRRORS,   0u }, /* Will (Indigo E4) */
    { 1238u, GFR_POISON_MIST,       0u }, /* Koga (Indigo E4) */
    { 1239u, GFR_IRON_RING,         0u }, /* Bruno (Indigo E4) */
    { 1242u, GFR_FAVORITES,         0u }, /* Karen (Indigo E4) */
};

#if defined(GFR_INCLUDE_UNWRITTEN)
/* Unwritten-only table: Kanto Gyms (retired Team Flare slots 1109..1181) and
 * Act I BW1 Gyms & Elite Four (relocated at UNWRITTEN_BW1_TRAINER_BASE = 1344).
 * Never compiled into Vol. II where 1109..1181 are Team Flare grunts/admins. */
static const GymFieldEntry kUnwrittenGymFields[] = {
    { 1109u, GFR_BEDROCK,            0u }, /* Brock (Pewter Gym) */
    { 1110u, GFR_CERULEAN_POOL,     0u }, /* Misty (Cerulean Gym) */
    { 1111u, GFR_ELECTRIC_TERRAIN,   0u }, /* Lt. Surge (Vermilion Gym) */
    { 1112u, GFR_GRASSY_TERRAIN,     0u }, /* Erika (Celadon Gym) */
    { 1146u, GFR_HIDDEN_WALLS,      0u }, /* Janine (Fuchsia Gym) */
    { 1147u, GFR_PSYCHIC_TERRAIN,    0u }, /* Sabrina (Saffron Gym) */
    { 1181u, GFR_WEATHER_SUN,       0u }, /* Blaine (Seafoam Gym) */
    { 1182u, GFR_CHAMPIONS_ARENA,    0u },
    { 1355u, GFR_TABLE_SERVICE,      0u },
    { 1356u, GFR_TABLE_SERVICE,      0u },
    { 1357u, GFR_TABLE_SERVICE,      0u },
    { 1365u, GFR_MUSEUM_GUARD,       0u }, /* BW1 Lenora (Nacrene Gym, raw 21) */
    { 1366u, GFR_SILK_CANOPY,       0u }, /* BW1 Burgh (Castelia Gym, raw 22) */
    { 1367u, GFR_CATWALK_SPOTLIGHT, 0u }, /* BW1 Elesa (Nimbasa Gym, raw 23) */
    { 1368u, GFR_WEATHER_SAND,      0u }, /* BW1 Clay (Driftveil Gym, raw 24) */
    { 1369u, GFR_WIND_TUNNEL,       0u }, /* BW1 Skyla (Mistralton Gym, raw 25) */
    { 1475u, GFR_ICE_BREAKER,        0u }, /* BW1 Brycen (Icirrus Gym, raw 131) */
    { 1477u, GFR_COUNTERWEIGHT,     0u }, /* BW1 Drayden (Opelucid Gym, raw 133) */
    { 1572u, GFR_CLIFFHANGER,       0u }, /* BW1 Shauntal (raw 228) */
    { 1573u, GFR_IRON_DOJO,         0u }, /* BW1 Marshal (raw 229) */
    { 1574u, GFR_ALL_IN,            0u }, /* BW1 Grimsley (raw 230) */
    { 1575u, GFR_ASTRAL_CHAMBER,    0u }, /* BW1 Caitlin (raw 231) */
    { 1907u, GFR_CLIFFHANGER,       0u }, /* BW1 Shauntal Rematch (raw 563) */
    { 1908u, GFR_IRON_DOJO,         0u }, /* BW1 Marshal Rematch (raw 564) */
    { 1909u, GFR_ALL_IN,            0u }, /* BW1 Grimsley Rematch (raw 565) */
    { 1910u, GFR_ASTRAL_CHAMBER,    0u }, /* BW1 Caitlin Rematch (raw 566) */
    { 2317u, GFR_FAULT_LINE,         0u }, /* Sinnoh Roark (Oreburgh Gym, raw 246) */
    { 2321u, GFR_STEELWORKS,         0u }, /* Sinnoh Byron (Canalave Gym, raw 250) */
    { 2332u, GFR_SWARM_SEASON,      0u }, /* Sinnoh E4 Aaron (raw 261) */
    { 2333u, GFR_WEATHER_SAND,      0u }, /* Sinnoh E4 Bertha (raw 262) */
    { 2334u, GFR_WEATHER_SUN,       0u }, /* Sinnoh E4 Flint (raw 263) */
    { 2335u, GFR_ASTRAL_CHAMBER,    0u }, /* Sinnoh E4 Lucian (raw 264) */
    { 2386u, GFR_OVERGROWTH,         0u }, /* Sinnoh Gardenia (Eterna Gym, raw 315) */
    { 2387u, GFR_RIPTIDE,            0u }, /* Sinnoh Crasher Wake (Pastoria Gym, raw 316) */
    { 2388u, GFR_FIGHTING_SPIRIT,    0u }, /* Sinnoh Maylene (Veilstone Gym, raw 317) */
    { 2389u, GFR_PHANTOM_STAGE,      0u }, /* Sinnoh Fantina (Hearthome Gym, raw 318) */
    { 2390u, GFR_THIN_ICE,           0u }, /* Sinnoh Candice (Snowpoint Gym, raw 319) */
    { 2391u, GFR_POWER_GRID,         0u }, /* Sinnoh Volkner (Sunyshore Gym, raw 320) */
    { 2924u, GFR_THIN_ICE,          0u }, /* Sinnoh Candice Battleground (raw 853) */
    { 2925u, GFR_FIGHTING_SPIRIT,   0u }, /* Sinnoh Maylene Battleground (raw 854) */
    { 2926u, GFR_POWER_GRID,        0u }, /* Sinnoh Volkner Battleground (raw 855) */
    { 2927u, GFR_STEELWORKS,        0u }, /* Sinnoh Byron Battleground (raw 856) */
    { 2928u, GFR_OVERGROWTH,        0u }, /* Sinnoh Gardenia Battleground (raw 857) */
    { 2929u, GFR_FAULT_LINE,        0u }, /* Sinnoh Roark Battleground (raw 858) */
    { 2930u, GFR_RIPTIDE,           0u }, /* Sinnoh Crasher Wake Battleground (raw 859) */
    { 2931u, GFR_PHANTOM_STAGE,     0u }, /* Sinnoh Fantina Battleground (raw 860) */
    { 2937u, GFR_SWARM_SEASON,      0u }, /* Sinnoh E4 Aaron Rematch (raw 866) */
    { 2938u, GFR_WEATHER_SAND,      0u }, /* Sinnoh E4 Bertha Rematch (raw 867) */
    { 2939u, GFR_WEATHER_SUN,       0u }, /* Sinnoh E4 Flint Rematch (raw 868) */
    { 2940u, GFR_ASTRAL_CHAMBER,    0u }, /* Sinnoh E4 Lucian Rematch (raw 869) */
};
#endif

static inline uint8_t gfr_lookup_sorted(const GymFieldEntry *tbl, uint32_t count, uint16_t tid) {
    uint32_t lo = 0u, hi = count;
    while (lo < hi) {
        uint32_t mid = lo + ((hi - lo) >> 1);
        uint16_t cur = tbl[mid].trainer_id;
        if (cur == tid) return tbl[mid].rule;
        if (cur < tid) lo = mid + 1u;
        else hi = mid;
    }
    return GFR_NONE;
}

static inline uint8_t gfr_rule_for_trainer(uint16_t tid) {
    uint8_t r;
    if (tid == 0u) return GFR_NONE;
    r = gfr_lookup_sorted(kVol2GymFields, (uint32_t)(sizeof(kVol2GymFields) / sizeof(kVol2GymFields[0])), tid);
#if defined(GFR_INCLUDE_UNWRITTEN)
    if (r == GFR_NONE) {
        r = gfr_lookup_sorted(kUnwrittenGymFields, (uint32_t)(sizeof(kUnwrittenGymFields) / sizeof(kUnwrittenGymFields[0])), tid);
    }
#endif
    return r;
}

static inline uint8_t gfr_rule_for_trainers(uint16_t foe1_tid, uint16_t foe3_tid) {
    uint8_t r = gfr_rule_for_trainer(foe1_tid);
    return (r != GFR_NONE) ? r : gfr_rule_for_trainer(foe3_tid);
}

/* Room variants share the same Leader. Trainer IDs alone are insufficient for
 * reused parties, scripted battles and multi-room puzzles. */
static inline uint8_t gfr_for_battle(uint16_t zone, uint16_t first, uint16_t second) {
    static const struct { uint16_t zone, leader; } rooms[] = {
        {   29,  154 },
        {   63,  153 },
        {   97,  158 },
        {   98,  158 },
        {  108,  155 },
        {  121,  159 },
        {  436,  156 },
        {  455,  157 },
        {  473,  160 },
        {  489,  156 },
        {  502,  157 },
        { 1076, 1061 },
        { 1087, 1059 },
        { 1098, 1070 },
        { 1110, 1086 },
        { 1111, 1086 },
        { 1125, 1108 },
        { 1126, 1108 },
        { 1146, 1141 },
        { 1162, 1153 },
        { 1163, 1153 },
        { 1164, 1153 },
        { 1172, 1213 },
#if defined(GFR_INCLUDE_UNWRITTEN)
        { 1268, 1182 },
        { 1273, 1109 },
        { 1274, 1110 },
        { 1275, 1111 },
        { 1276, 1112 },
        { 1277, 1146 },
        { 1278, 1147 },
        { 1279, 1181 },
        { 1287, 1355 },
        { 1298, 1365 },
        { 1309, 1366 },
        { 1343, 1367 },
        { 1377, 1368 },
        { 1388, 1369 },
        { 1394, 1475 },
        { 1401, 1477 },
        { 1757, 1111 },
        { 1776, 1112 },
        { 1786, 1147 },
        { 1797, 1110 },
        { 1820, 1181 },
        { 1827, 1109 },
        { 1834, 1146 },
        { 1843, 1182 },
        { 1946, 2321 },
        { 1958, 2317 },
        { 1978, 2386 },
        { 1999, 2389 },
        { 2000, 2389 },
        { 2001, 2389 },
        { 2002, 2389 },
        { 2033, 2387 },
        { 2044, 2388 },
        { 2065, 2391 },
        { 2066, 2391 },
        { 2067, 2391 },
        { 2078, 2390 },
        { 2523, 2387 },
        { 2524, 2387 },
        { 2525, 2321 },
        { 2526, 2321 },
        { 2527, 2321 },
        { 2529, 2391 },
        { 2530, 2391 },
        { 2531, 2391 },
        { 2532, 2391 },
        { 2533, 2391 },
        { 2534, 2391 },
        { 2535, 2391 },
        { 2536, 2391 },
        { 2537, 2391 },
#endif
    };
    unsigned lo = 0, hi = sizeof(rooms) / sizeof(rooms[0]);
    while (lo < hi) {
        unsigned mid = (lo + hi) / 2;
        if (rooms[mid].zone == zone) return gfr_rule_for_trainer(rooms[mid].leader);
        if (zone < rooms[mid].zone) hi = mid;
        else lo = mid + 1;
    }
    /* League and Battleground matches retain their own battle rules. */
    return gfr_rule_for_trainers(first, second);
}

static inline int gfr_rule_is_damage(uint8_t rule) {
    return (rule >= 1 && rule <= 10) || (rule >= 14 && rule <= 17) ||
           rule == GFR_HIDDEN_WALLS || rule == GFR_MUSEUM_GUARD ||
           rule == GFR_ROLLING_MOMENTUM || rule == GFR_STEELWORKS ||
           rule == GFR_POWER_GRID || rule == GFR_BEDROCK;
}

/* Returns BTL_WEATHER_* (1=Sun, 2=Rain, 3=Hail/Snow, 4=Sandstorm), or 0 for non-weather rules. */
static inline uint8_t gfr_opening_weather(uint8_t rule) {
    switch (rule) {
    case GFR_WEATHER_SUN:  return 1u;
    case GFR_WEATHER_RAIN: return 2u;
    case GFR_WEATHER_SNOW: return 3u;
    case GFR_WEATHER_SAND: return 4u;
    default:               return 0u;
    }
}

/* Returns a/0/0/2[19] std message ID for battle-start announcement, or 0 for weather/none. */
static inline uint16_t gfr_start_msg_id(uint8_t rule) {
    if (rule == 0 || rule > GFR_RIPTIDE || gfr_opening_weather(rule)) return 0u;
    if (rule > GFR_WEATHER_SUN) rule -= 4;
    return (uint16_t)(GFR_MSG_BASE + (uint16_t)(rule - 1u));
}

static inline uint32_t gfr_damage_ratio(uint8_t rule, const GymFieldMoveCtx *ctx) {
    if (ctx == (const GymFieldMoveCtx *)0 || !gfr_rule_is_damage(rule)) {
        return GFR_RATIO_ONE;
    }
    switch (rule) {
    case GFR_LIVE_AMPLIFIERS:
        return ctx->is_sound ? GFR_RATIO_120 : GFR_RATIO_ONE;
    case GFR_SILK_CANOPY:
        return (ctx->def_speed_stage < 6u) ? GFR_RATIO_120 : GFR_RATIO_ONE;
    case GFR_CATWALK_SPOTLIGHT:
        return gfr_is_pivot_move(ctx->move_id) ? GFR_RATIO_130 : GFR_RATIO_ONE;
    case GFR_WIND_TUNNEL:
        return (ctx->move_type == 2u /* Flying */) ? GFR_RATIO_120 : GFR_RATIO_ONE;
    case GFR_COUNTERWEIGHT:
        return ctx->atk_took_damage ? GFR_RATIO_120 : GFR_RATIO_ONE;
    case GFR_CLIFFHANGER:
        return (ctx->atk_max_hp > 0u && (uint32_t)ctx->atk_hp * 3u <= (uint32_t)ctx->atk_max_hp)
                   ? GFR_RATIO_130 : GFR_RATIO_ONE;
    case GFR_ALL_IN:
        return (ctx->move_acc > 0u && ctx->move_acc < 100u) ? GFR_RATIO_120 : GFR_RATIO_ONE;
    case GFR_IRON_DOJO:
        return ctx->is_contact ? GFR_RATIO_120 : GFR_RATIO_ONE;
    case GFR_ASTRAL_CHAMBER:
        return (ctx->move_type == 13u /* Psychic */) ? GFR_RATIO_120 : GFR_RATIO_ONE;
    case GFR_SWARM_SEASON:
        return (ctx->move_type == 6u /* Bug */) ? GFR_RATIO_120 : GFR_RATIO_ONE;
    case GFR_HALL_OF_MIRRORS:
        return ctx->def_has_boost ? GFR_RATIO_120 : GFR_RATIO_ONE;
    case GFR_POISON_MIST:
        return ctx->def_poisoned ? GFR_RATIO_130 : GFR_RATIO_ONE;
    case GFR_IRON_RING:
        return ctx->is_punch ? GFR_RATIO_120 : GFR_RATIO_ONE;
    case GFR_FAVORITES:
        return (ctx->def_max_hp > 0u && ctx->def_hp >= ctx->def_max_hp)
                   ? GFR_RATIO_080 : GFR_RATIO_ONE;
    case GFR_HIDDEN_WALLS:
        return (ctx->move_priority > 0) ? GFR_RATIO_130 : GFR_RATIO_ONE;
    default:
        return GFR_RATIO_ONE;
    }
}

#ifdef __cplusplus
}
#endif

#endif /* BOUNDLESS_SHARED_GYM_FIELD_RULES_H */
