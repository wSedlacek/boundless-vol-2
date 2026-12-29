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
    assert(gfr_rule_for_trainer(156u) == GFR_NONE);            /* Cheren: clean */
    assert(gfr_rule_for_trainer(157u) == GFR_LIVE_AMPLIFIERS); /* Roxie */
    assert(gfr_rule_for_trainer(765u) == GFR_LIVE_AMPLIFIERS); /* Roxie Challenge */
    assert(gfr_rule_for_trainer(154u) == GFR_SILK_CANOPY);     /* Burgh */
    assert(gfr_rule_for_trainer(766u) == GFR_SILK_CANOPY);     /* Burgh Challenge */
    assert(gfr_rule_for_trainer(158u) == GFR_WEATHER_SAND);    /* Clay */
    assert(gfr_rule_for_trainer(160u) == GFR_WEATHER_RAIN);    /* Marlon */
    assert(gfr_rule_for_trainer(341u) == GFR_NONE);            /* Iris: clean */

    /* Vol. II Johto & Indigo */
    assert(gfr_rule_for_trainer(1059u) == GFR_WEATHER_RAIN);     /* Chuck */
    assert(gfr_rule_for_trainer(1061u) == GFR_LIGHTHOUSE_FORGE); /* Jasmine */
    assert(gfr_rule_for_trainer(1070u) == GFR_HAUNTED_FLOOR);    /* Morty */
    assert(gfr_rule_for_trainer(1086u) == GFR_NONE);             /* Falkner: clean */
    assert(gfr_rule_for_trainer(1108u) == GFR_SWARM_SEASON);     /* Bugsy */
    assert(gfr_rule_for_trainer(1141u) == GFR_NONE);             /* Whitney: clean */
    assert(gfr_rule_for_trainer(1153u) == GFR_WEATHER_SNOW);     /* Pryce */
    assert(gfr_rule_for_trainer(1213u) == GFR_DRAGONS_DEN);      /* Clair */
    assert(gfr_rule_for_trainer(1237u) == GFR_HALL_OF_MIRRORS);  /* Will */
    assert(gfr_rule_for_trainer(1238u) == GFR_POISON_MIST);      /* Koga */
    assert(gfr_rule_for_trainer(1239u) == GFR_IRON_RING);        /* Bruno */
    assert(gfr_rule_for_trainer(1242u) == GFR_FAVORITES);        /* Karen */
    assert(gfr_rule_for_trainer(1243u) == GFR_NONE);             /* Lance: clean */

    /* Double-battle helper checks foe1 then foe3 */
    assert(gfr_rule_for_trainers(0u, 157u) == GFR_LIVE_AMPLIFIERS);
    assert(gfr_rule_for_trainers(154u, 0u) == GFR_SILK_CANOPY);

#if defined(GFR_INCLUDE_UNWRITTEN)
    /* Unwritten Kanto & Act I BW1 gyms/E4 */
    assert(gfr_rule_for_trainer(1109u) == GFR_WEATHER_SAND);      /* Brock */
    assert(gfr_rule_for_trainer(1110u) == GFR_CERULEAN_POOL);     /* Misty */
    assert(gfr_rule_for_trainer(1111u) == GFR_LIVE_WIRE);         /* Lt. Surge */
    assert(gfr_rule_for_trainer(1112u) == GFR_WEATHER_SUN);       /* Erika */
    assert(gfr_rule_for_trainer(1146u) == GFR_HIDDEN_WALLS);      /* Janine */
    assert(gfr_rule_for_trainer(1147u) == GFR_ASTRAL_CHAMBER);    /* Sabrina */
    assert(gfr_rule_for_trainer(1181u) == GFR_WEATHER_SUN);       /* Blaine */
    assert(gfr_rule_for_trainer(1182u) == GFR_NONE);              /* Blue: clean */
    assert(gfr_rule_for_trainer(1365u) == GFR_MUSEUM_HUSH);       /* BW1 Lenora */
    assert(gfr_rule_for_trainer(1366u) == GFR_SILK_CANOPY);       /* BW1 Burgh */
    assert(gfr_rule_for_trainer(1475u) == GFR_WEATHER_SNOW);      /* BW1 Brycen */
    assert(gfr_rule_for_trainer(1572u) == GFR_CLIFFHANGER);       /* BW1 Shauntal */
    /* Unwritten Sinnoh gyms & League */
    assert(gfr_rule_for_trainer(2317u) == GFR_WEATHER_SAND);      /* Sinnoh Roark */
    assert(gfr_rule_for_trainer(2321u) == GFR_LIGHTHOUSE_FORGE);  /* Sinnoh Byron */
    assert(gfr_rule_for_trainer(2387u) == GFR_WEATHER_RAIN);      /* Sinnoh Crasher Wake */
    assert(gfr_rule_for_trainer(2389u) == GFR_HAUNTED_FLOOR);     /* Sinnoh Fantina */
    assert(gfr_rule_for_trainer(2390u) == GFR_WEATHER_SNOW);      /* Sinnoh Candice */
    assert(gfr_rule_for_trainer(2391u) == GFR_LIVE_WIRE);         /* Sinnoh Volkner */
    assert(gfr_rule_for_trainer(2338u) == GFR_NONE);              /* Sinnoh Cynthia: clean */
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
    c = base_ctx(); c.move_type = 7u;  assert(gfr_damage_ratio(GFR_HAUNTED_FLOOR, &c) == GFR_RATIO_120);
    c = base_ctx(); c.move_type = 8u;  assert(gfr_damage_ratio(GFR_LIGHTHOUSE_FORGE, &c) == GFR_RATIO_120);
    c = base_ctx(); c.move_type = 15u; assert(gfr_damage_ratio(GFR_DRAGONS_DEN, &c) == GFR_RATIO_120);
    c = base_ctx(); c.move_type = 10u; assert(gfr_damage_ratio(GFR_CERULEAN_POOL, &c) == GFR_RATIO_120);
    c = base_ctx(); c.move_type = 12u; assert(gfr_damage_ratio(GFR_LIVE_WIRE, &c) == GFR_RATIO_120);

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
    assert(gfr_damage_ratio(GFR_MUSEUM_HUSH, &c) == GFR_RATIO_ONE);
    c.is_sound = 1u;
    assert(gfr_damage_ratio(GFR_MUSEUM_HUSH, &c) == GFR_RATIO_050);

    /* Opening weather & messages */
    assert(gfr_opening_weather(GFR_WEATHER_SUN)  == 1u);
    assert(gfr_opening_weather(GFR_WEATHER_RAIN) == 2u);
    assert(gfr_opening_weather(GFR_WEATHER_SNOW) == 3u);
    assert(gfr_opening_weather(GFR_WEATHER_SAND) == 4u);
    assert(gfr_opening_weather(GFR_LIVE_AMPLIFIERS) == 0u);

    assert(gfr_start_msg_id(GFR_NONE) == 0u);
    assert(gfr_start_msg_id(GFR_WEATHER_SAND) == 0u);
    assert(gfr_start_msg_id(GFR_LIVE_AMPLIFIERS) == GFR_MSG_BASE);
    assert(gfr_start_msg_id(GFR_MUSEUM_HUSH) == GFR_MSG_BASE + 20u);
}

int main(void) {
    test_sound_and_pivot();
    test_lookup_and_isolation();
    test_damage_and_weather_rules();
    puts("gym_field_rules host tests: OK");
    return 0;
}
