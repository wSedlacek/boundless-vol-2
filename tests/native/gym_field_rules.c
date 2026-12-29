#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "gym_field_rules.h"

static GymFieldMoveCtx base_ctx(void) {
    GymFieldMoveCtx c;
    memset(&c, 0, sizeof(c));
    c.move_id = 33u;        /* Tackle */
    c.move_type = 0u;       /* Normal */
    c.move_acc = 100u;
    c.move_priority = 0;
    c.def_speed_stage = 6u; /* Neutral */
    c.atk_hp = 100u;
    c.atk_max_hp = 100u;
    c.def_hp = 80u;
    c.def_max_hp = 100u;
    return c;
}

static void test_sound_and_pivot(void) {
    /* Native flag 8 OR Gen 6-9 sound move table */
    assert(gfr_is_sound_move(304u /* Hyper Voice */, 1u) == 1);
    assert(gfr_is_sound_move(586u /* Boomburst */, 0u) == 1);
    assert(gfr_is_sound_move(786u /* Overdrive */, 0u) == 1);
    assert(gfr_is_sound_move(917u /* Psychic Noise */, 0u) == 1);
    assert(gfr_is_sound_move(33u /* Tackle */, 0u) == 0);

    assert(gfr_is_pivot_move(369u) == 1);
    assert(gfr_is_pivot_move(521u) == 1);
    assert(gfr_is_pivot_move(812u) == 1);
    assert(gfr_is_pivot_move(575u /* Parting Shot - status */) == 0);
}

static void test_lookup_and_isolation(void) {
    /* Vol. II Unova gyms & Challenge duplicates */
    assert(gfr_rule_for_trainer(156u) == GFR_FIRST_LESSON);            /* Cheren */
    assert(gfr_rule_for_trainer(157u) == GFR_LIVE_AMPLIFIERS); /* Roxie */
    assert(gfr_rule_for_trainer(765u) == GFR_LIVE_AMPLIFIERS); /* Roxie Challenge */
    assert(gfr_rule_for_trainer(154u) == GFR_SILK_CANOPY);     /* Burgh */
    assert(gfr_rule_for_trainer(766u) == GFR_SILK_CANOPY);     /* Burgh Challenge */
    assert(gfr_rule_for_trainer(158u) == GFR_WEATHER_SAND);    /* Clay */
    assert(gfr_rule_for_trainer(160u) == GFR_WEATHER_RAIN);    /* Marlon */
    assert(gfr_rule_for_trainer(341u) == GFR_NONE);            /* Iris */

    /* Vol. II Johto & Indigo */
    assert(gfr_rule_for_trainer(1059u) == GFR_SECOND_WIND);     /* Chuck */
    assert(gfr_rule_for_trainer(1061u) == GFR_LIGHTHOUSE_FORGE); /* Jasmine */
    assert(gfr_rule_for_trainer(1070u) == GFR_HAUNTED_FLOOR);    /* Morty */
    assert(gfr_rule_for_trainer(1086u) == GFR_HIGH_ALTITUDE);             /* Falkner */
    assert(gfr_rule_for_trainer(1108u) == GFR_SWARM_RELAY);     /* Bugsy */
    assert(gfr_rule_for_trainer(1141u) == GFR_ROLLING_MOMENTUM);             /* Whitney */
    assert(gfr_rule_for_trainer(1153u) == GFR_WEATHER_SNOW);     /* Pryce */
    assert(gfr_rule_for_trainer(1213u) == GFR_DRAGONS_DEN);      /* Clair */
    assert(gfr_rule_for_trainer(1237u) == GFR_HALL_OF_MIRRORS);  /* Will */
    assert(gfr_rule_for_trainer(1238u) == GFR_POISON_MIST);      /* Koga */
    assert(gfr_rule_for_trainer(1239u) == GFR_IRON_RING);        /* Bruno */
    assert(gfr_rule_for_trainer(1242u) == GFR_FAVORITES);        /* Karen */
    assert(gfr_rule_for_trainer(1243u) == GFR_NONE);             /* Lance */

    /* Double-battle helper checks foe1 then foe3 */
    assert(gfr_rule_for_trainers(0u, 157u) == GFR_LIVE_AMPLIFIERS);
    assert(gfr_rule_for_trainers(154u, 0u) == GFR_SILK_CANOPY);

#if defined(GFR_INCLUDE_UNWRITTEN)
    /* Unwritten Kanto & Act I BW1 gyms/E4 */
    assert(gfr_rule_for_trainer(1109u) == GFR_BEDROCK);      /* Brock */
    assert(gfr_rule_for_trainer(1110u) == GFR_CERULEAN_POOL);     /* Misty */
    assert(gfr_rule_for_trainer(1111u) == GFR_ELECTRIC_TERRAIN);         /* Lt. Surge */
    assert(gfr_rule_for_trainer(1112u) == GFR_GRASSY_TERRAIN);       /* Erika */
    assert(gfr_rule_for_trainer(1146u) == GFR_HIDDEN_WALLS);      /* Janine */
    assert(gfr_rule_for_trainer(1147u) == GFR_PSYCHIC_TERRAIN);    /* Sabrina */
    assert(gfr_rule_for_trainer(1181u) == GFR_WEATHER_SUN);       /* Blaine */
    assert(gfr_rule_for_trainer(1182u) == GFR_CHAMPIONS_ARENA);              /* Blue */
    assert(gfr_rule_for_trainer(1365u) == GFR_MUSEUM_GUARD);       /* BW1 Lenora */
    assert(gfr_rule_for_trainer(1366u) == GFR_SILK_CANOPY);       /* BW1 Burgh */
    assert(gfr_rule_for_trainer(1475u) == GFR_ICE_BREAKER);      /* BW1 Brycen */
    assert(gfr_rule_for_trainer(1572u) == GFR_CLIFFHANGER);       /* BW1 Shauntal */
    /* Unwritten Sinnoh gyms & League */
    assert(gfr_rule_for_trainer(2317u) == GFR_FAULT_LINE);      /* Sinnoh Roark */
    assert(gfr_rule_for_trainer(2321u) == GFR_STEELWORKS);  /* Sinnoh Byron */
    assert(gfr_rule_for_trainer(2387u) == GFR_RIPTIDE);      /* Sinnoh Crasher Wake */
    assert(gfr_rule_for_trainer(2389u) == GFR_PHANTOM_STAGE);     /* Sinnoh Fantina */
    assert(gfr_rule_for_trainer(2390u) == GFR_THIN_ICE);      /* Sinnoh Candice */
    assert(gfr_rule_for_trainer(2391u) == GFR_POWER_GRID);         /* Sinnoh Volkner */
    assert(gfr_rule_for_trainer(2338u) == GFR_NONE);              /* Sinnoh Cynthia */
#else
    /* Vol. II MUST NOT apply Kanto/BW1/Sinnoh rules */
    assert(gfr_rule_for_trainer(1109u) == GFR_NONE);
    assert(gfr_rule_for_trainer(1110u) == GFR_NONE);
    assert(gfr_rule_for_trainer(1111u) == GFR_NONE);
    assert(gfr_rule_for_trainer(1112u) == GFR_NONE);
    assert(gfr_rule_for_trainer(1146u) == GFR_NONE);
    assert(gfr_rule_for_trainer(1147u) == GFR_NONE);
    assert(gfr_rule_for_trainer(1181u) == GFR_NONE);
    assert(gfr_rule_for_trainer(1365u) == GFR_NONE);
    assert(gfr_rule_for_trainer(2317u) == GFR_NONE);
#endif
}

static void test_damage_and_weather_rules(void) {
    GymFieldMoveCtx c;

    /* Live Amplifiers */
    c = base_ctx();
    assert(gfr_damage_ratio(GFR_LIVE_AMPLIFIERS, &c) == GFR_RATIO_ONE);
    c.is_sound = 1u;
    assert(gfr_damage_ratio(GFR_LIVE_AMPLIFIERS, &c) == GFR_RATIO_120);

    /* Silk Canopy */
    c = base_ctx();
    assert(gfr_damage_ratio(GFR_SILK_CANOPY, &c) == GFR_RATIO_ONE);
    c.def_speed_stage = 5u;
    assert(gfr_damage_ratio(GFR_SILK_CANOPY, &c) == GFR_RATIO_120);
    c.def_speed_stage = 7u;
    assert(gfr_damage_ratio(GFR_SILK_CANOPY, &c) == GFR_RATIO_ONE);

    /* Catwalk Spotlight */
    c = base_ctx();
    assert(gfr_damage_ratio(GFR_CATWALK_SPOTLIGHT, &c) == GFR_RATIO_ONE);
    c.move_id = 521u; /* Volt Switch */
    assert(gfr_damage_ratio(GFR_CATWALK_SPOTLIGHT, &c) == GFR_RATIO_130);

    /* Wind Tunnel */
    c = base_ctx();
    assert(gfr_damage_ratio(GFR_WIND_TUNNEL, &c) == GFR_RATIO_ONE);
    c.move_type = 2u; /* Flying */
    assert(gfr_damage_ratio(GFR_WIND_TUNNEL, &c) == GFR_RATIO_120);

    /* Counterweight */
    c = base_ctx();
    assert(gfr_damage_ratio(GFR_COUNTERWEIGHT, &c) == GFR_RATIO_ONE);
    c.atk_took_damage = 1u;
    assert(gfr_damage_ratio(GFR_COUNTERWEIGHT, &c) == GFR_RATIO_120);

    /* Cliffhanger: <= 1/3 HP */
    c = base_ctx();
    c.atk_max_hp = 99u; c.atk_hp = 34u;
    assert(gfr_damage_ratio(GFR_CLIFFHANGER, &c) == GFR_RATIO_ONE);
    c.atk_hp = 33u;
    assert(gfr_damage_ratio(GFR_CLIFFHANGER, &c) == GFR_RATIO_130);

    /* All In: 0 < acc < 100 (excludes 0 and 101 never-miss!) */
    c = base_ctx();
    c.move_acc = 100u; assert(gfr_damage_ratio(GFR_ALL_IN, &c) == GFR_RATIO_ONE);
    c.move_acc = 101u; assert(gfr_damage_ratio(GFR_ALL_IN, &c) == GFR_RATIO_ONE);
    c.move_acc = 0u;   assert(gfr_damage_ratio(GFR_ALL_IN, &c) == GFR_RATIO_ONE);
    c.move_acc = 95u;  assert(gfr_damage_ratio(GFR_ALL_IN, &c) == GFR_RATIO_120);

    /* Iron Dojo */
    c = base_ctx();
    assert(gfr_damage_ratio(GFR_IRON_DOJO, &c) == GFR_RATIO_ONE);
    c.is_contact = 1u;
    assert(gfr_damage_ratio(GFR_IRON_DOJO, &c) == GFR_RATIO_120);

    /* Type-boost rules */
    c = base_ctx(); c.move_type = 13u; assert(gfr_damage_ratio(GFR_ASTRAL_CHAMBER, &c) == GFR_RATIO_120);
    c = base_ctx(); c.move_type = 6u;  assert(gfr_damage_ratio(GFR_SWARM_SEASON, &c) == GFR_RATIO_120);

    /* Hall of Mirrors */
    c = base_ctx();
    assert(gfr_damage_ratio(GFR_HALL_OF_MIRRORS, &c) == GFR_RATIO_ONE);
    c.def_has_boost = 1u;
    assert(gfr_damage_ratio(GFR_HALL_OF_MIRRORS, &c) == GFR_RATIO_120);

    /* Poison Mist */
    c = base_ctx();
    assert(gfr_damage_ratio(GFR_POISON_MIST, &c) == GFR_RATIO_ONE);
    c.def_poisoned = 1u;
    assert(gfr_damage_ratio(GFR_POISON_MIST, &c) == GFR_RATIO_130);

    /* Iron Ring */
    c = base_ctx();
    assert(gfr_damage_ratio(GFR_IRON_RING, &c) == GFR_RATIO_ONE);
    c.is_punch = 1u;
    assert(gfr_damage_ratio(GFR_IRON_RING, &c) == GFR_RATIO_120);

    /* Favorites: defender at full HP takes 0.8x */
    c = base_ctx();
    assert(gfr_damage_ratio(GFR_FAVORITES, &c) == GFR_RATIO_ONE);
    c.def_hp = 100u;
    assert(gfr_damage_ratio(GFR_FAVORITES, &c) == GFR_RATIO_080);

    /* Hidden Walls & Museum Hush */
    c = base_ctx();
    assert(gfr_damage_ratio(GFR_HIDDEN_WALLS, &c) == GFR_RATIO_ONE);
    c.move_priority = 1;
    assert(gfr_damage_ratio(GFR_HIDDEN_WALLS, &c) == GFR_RATIO_130);
    c.move_priority = -1;
    assert(gfr_damage_ratio(GFR_HIDDEN_WALLS, &c) == GFR_RATIO_ONE);

    c = base_ctx();
    c.is_sound = 1u;

    /* Opening weather & messages */
    assert(gfr_opening_weather(GFR_WEATHER_SUN)  == 1u);
    assert(gfr_opening_weather(GFR_WEATHER_RAIN) == 2u);
    assert(gfr_opening_weather(GFR_WEATHER_SNOW) == 3u);
    assert(gfr_opening_weather(GFR_WEATHER_SAND) == 4u);
    assert(gfr_opening_weather(GFR_LIVE_AMPLIFIERS) == 0u);

    assert(gfr_start_msg_id(GFR_NONE) == 0u);
    assert(gfr_start_msg_id(GFR_WEATHER_SAND) == 0u);
    assert(gfr_start_msg_id(GFR_LIVE_AMPLIFIERS) == GFR_MSG_BASE);
    assert(gfr_start_msg_id(GFR_MUSEUM_GUARD) == GFR_MSG_BASE + 20u);
}

static unsigned vars[256], hp[24], heals[24];
#define gym_var(key) vars[key]
#define gym_mon(flow, id) (&hp[id])
#define gym_stat(mon, key) ((key) == 13 ? *(unsigned *)(mon) : 100u)
#define gym_contact(move) ((move) == 33)
#define gym_heal(flow, id, amount) ((void)(flow), ++heals[id])
#define gym_status(mon) 0u
#define gym_raise(flow, id, stat) ((void)(stat))
#define gym_cure(flow, id, status) ((void)(status))
#define gym_rewrite(key, value) (vars[key] = (value))
#define gym_floating(flow, id) 0
#define gym_scale(key, ratio) (vars[key] = (ratio))
#define gym_rocks(flow, id) ((void)(id))
#define gym_clear(flow, id, side) ((void)(side))
#include "gym_field_events.h"

static void test_battle_state(void) {
    gym_reset();
    gym_boost(NULL, GFR_FIRST_LESSON, 0, -1);
    assert(!heals[0]);
    gym_boost(NULL, GFR_FIRST_LESSON, 0, 1);
    gym_boost(NULL, GFR_FIRST_LESSON, 0, 2);
    assert(heals[0] == 1);
    gym_reset();
    vars[2] = vars[3] = 0;
    vars[4] = 13;
    vars[0x12] = 33;
    vars[0x32] = 10;
    for (unsigned i = 0; i < 6; ++i) {
        gym_event(NULL, GFR_ROLLING_MOMENTUM, 3);
        gym_event(NULL, GFR_ROLLING_MOMENTUM, 0x4c);
        gym_event(NULL, GFR_ROLLING_MOMENTUM, 0x4c);
        assert(gym_ratio(GFR_ROLLING_MOMENTUM, 0, 13, 33, 0, 1) ==
               GFR_RATIO_ONE + 410u * (i < 4 ? i : 4));
        gym_event(NULL, GFR_ROLLING_MOMENTUM, 4);
    }
    gym_event(NULL, GFR_ROLLING_MOMENTUM, 3);
    gym_event(NULL, GFR_ROLLING_MOMENTUM, 4);
    assert(gym_ratio(GFR_ROLLING_MOMENTUM, 0, 13, 33, 0, 1) == GFR_RATIO_ONE);
#ifdef GFR_INCLUDE_UNWRITTEN
    gym_reset();
    vars[2] = 12;
    gym_event(NULL, GFR_MUSEUM_GUARD, 0xa3);
    vars[2] = 13;
    gym_event(NULL, GFR_MUSEUM_GUARD, 0x55);
    assert(gym_ratio(GFR_MUSEUM_GUARD, 13, 0, 33, 0, 1) == GFR_RATIO_ONE);
    for (int i = 0; i < 2; ++i)
        assert(gym_ratio(GFR_MUSEUM_GUARD, 0, 13, 33, 0, 1) == GFR_RATIO_050);
    gym_event(NULL, GFR_MUSEUM_GUARD, 0x4c);
    assert(gym_ratio(GFR_MUSEUM_GUARD, 0, 13, 33, 0, 1) == GFR_RATIO_ONE);
    gym_reset();
    gym.opening = 0;
    hp[13] = 100;
    gym_event(NULL, GFR_RIPTIDE, 0x55);
    assert(!heals[13]);
    hp[13] = 60;
    gym_event(NULL, GFR_RIPTIDE, 0x55);
    gym_event(NULL, GFR_RIPTIDE, 0x55);
    assert(heals[13] == 1);
#endif
}

int main(void) {
    test_battle_state();
    test_sound_and_pivot();
    test_lookup_and_isolation();
    test_damage_and_weather_rules();
    assert(gfr_for_battle(502, 178, 179) == GFR_LIVE_AMPLIFIERS);
    assert(gfr_for_battle(455, 822, 0) == GFR_LIVE_AMPLIFIERS);
    assert(gfr_for_battle(1, 178, 0) == GFR_NONE);
    assert(gfr_for_battle(1163, 0, 1150) == GFR_WEATHER_SNOW);
#if defined(GFR_INCLUDE_UNWRITTEN)
    assert(gfr_for_battle(1298, 1431, 0) == GFR_MUSEUM_GUARD);
    assert(gfr_for_battle(1911 + 625, 0, 0) == GFR_POWER_GRID);
#else
    assert(gfr_for_battle(1298, 1431, 0) == GFR_NONE);
#endif
    puts("gym_field_rules host tests: OK");
    return 0;
}
