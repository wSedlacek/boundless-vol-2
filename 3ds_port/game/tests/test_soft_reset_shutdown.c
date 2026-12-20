#include "soft_reset_shutdown.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

typedef struct Fixture {
    NitroSoftResetShutdown *state;
    unsigned order[NITRO_SOFT_RESET_STEP_COUNT];
    unsigned order_len;
    int fail_at; /* step index to fail, or -1 */
    unsigned releases[NITRO_SOFT_RESET_STEP_COUNT];
} Fixture;

static int stop_step(void *context, NitroSoftResetStep step, unsigned release_count)
{
    Fixture *f = context;
    unsigned i;

    assert(f->order_len < NITRO_SOFT_RESET_STEP_COUNT);
    f->order[f->order_len++] = (unsigned)step;
    for (i = 0; i < release_count; i++) {
        nitro_soft_reset_slot_release(f->state);
    }
    if (f->fail_at == (int)step) {
        return 0;
    }
    return 1;
}

static int stop_drawers(void *c) { return stop_step(c, NITRO_SOFT_RESET_STEP_DRAWERS, ((Fixture *)c)->releases[0]); }
static int stop_map(void *c) { return stop_step(c, NITRO_SOFT_RESET_STEP_MAP, ((Fixture *)c)->releases[1]); }
static int stop_geo(void *c) { return stop_step(c, NITRO_SOFT_RESET_STEP_GEOMETRY, ((Fixture *)c)->releases[2]); }
static int stop_display(void *c) { return stop_step(c, NITRO_SOFT_RESET_STEP_DISPLAY, ((Fixture *)c)->releases[3]); }
static int stop_sound(void *c) { return stop_step(c, NITRO_SOFT_RESET_STEP_SOUND, ((Fixture *)c)->releases[4]); }
static int stop_pack(void *c) { return stop_step(c, NITRO_SOFT_RESET_STEP_PACK, ((Fixture *)c)->releases[5]); }
static int stop_card(void *c) { return stop_step(c, NITRO_SOFT_RESET_STEP_CARD, ((Fixture *)c)->releases[6]); }

static const NitroSoftResetStopFn kStops[NITRO_SOFT_RESET_STEP_COUNT] = {
    stop_drawers, stop_map, stop_geo, stop_display, stop_sound, stop_pack, stop_card,
};

static void expect_order(const Fixture *f)
{
    unsigned i;

    assert(f->order_len == NITRO_SOFT_RESET_STEP_COUNT);
    for (i = 0; i < NITRO_SOFT_RESET_STEP_COUNT; i++) {
        assert(f->order[i] == i);
    }
}

int main(void)
{
    NitroSoftResetShutdown state;
    Fixture fixture;
    unsigned i;
    unsigned soak;

    /* Soft-reset chord matches Black 2 PAD L|R|START|SELECT. */
    assert(NITRO_SOFT_RESET_KEYS == (0x0200u | 0x0100u | 0x0008u | 0x0004u));
    assert((NITRO_SOFT_RESET_KEYS & NITRO_SOFT_RESET_PAD_L) != 0);
    assert((NITRO_SOFT_RESET_KEYS & NITRO_SOFT_RESET_PAD_R) != 0);
    assert((NITRO_SOFT_RESET_KEYS & NITRO_SOFT_RESET_PAD_START) != 0);
    assert((NITRO_SOFT_RESET_KEYS & NITRO_SOFT_RESET_PAD_SELECT) != 0);

    assert(strcmp(nitro_soft_reset_step_name(NITRO_SOFT_RESET_STEP_DRAWERS),
                  "drawing threads stopped") == 0);
    assert(strcmp(nitro_soft_reset_step_name(NITRO_SOFT_RESET_STEP_SOUND),
                  "sound stopped") == 0);
    assert(strcmp(nitro_soft_reset_step_name(NITRO_SOFT_RESET_STEP_PACK),
                  "pack refill stopped") == 0);
    assert(strcmp(nitro_soft_reset_step_name(NITRO_SOFT_RESET_STEP_CARD),
                  "the save's file written") == 0);

    assert(nitro_soft_reset_allow_relaunch(1, 0) == 1);
    assert(nitro_soft_reset_allow_relaunch(1, 1) == 0);
    assert(nitro_soft_reset_allow_relaunch(0, 0) == 0);
    assert(nitro_soft_reset_allow_relaunch(0, 1) == 0);

    /* Clean soft reset: acquire port threads, stop in order, relaunch allowed. */
    nitro_soft_reset_shutdown_init(&state, 1);
    fixture = (Fixture){.state = &state, .fail_at = -1};
    fixture.releases[0] = 2; /* drawers */
    fixture.releases[1] = 1; /* map */
    fixture.releases[2] = 1; /* geometry */
    fixture.releases[3] = 2; /* display / vblank */
    fixture.releases[4] = 1; /* sound */
    fixture.releases[5] = 1; /* pack */
    fixture.releases[6] = 0; /* card flush has no thread slot */
    for (i = 0; i < 8; i++) {
        assert(nitro_soft_reset_slot_acquire(&state));
    }
    assert(state.open_slots == 8);
    assert(nitro_soft_reset_shutdown_run(&state, kStops, NITRO_SOFT_RESET_STEP_COUNT, &fixture));
    expect_order(&fixture);
    assert(state.steps_done == NITRO_SOFT_RESET_STEP_COUNT);
    assert(!state.stop_failed);
    assert(state.open_slots == 0);
    assert(nitro_soft_reset_shutdown_allow_relaunch(&state));

    /* A hung sound thread blocks relaunch even when later steps succeed. */
    nitro_soft_reset_shutdown_init(&state, 1);
    fixture = (Fixture){.state = &state, .fail_at = (int)NITRO_SOFT_RESET_STEP_SOUND};
    fixture.releases[0] = 1;
    fixture.releases[1] = 1;
    fixture.releases[2] = 1;
    fixture.releases[3] = 1;
    fixture.releases[4] = 0; /* failed join: slot stays open */
    fixture.releases[5] = 1;
    fixture.releases[6] = 0;
    for (i = 0; i < 6; i++) {
        assert(nitro_soft_reset_slot_acquire(&state));
    }
    assert(nitro_soft_reset_shutdown_run(&state, kStops, NITRO_SOFT_RESET_STEP_COUNT, &fixture));
    expect_order(&fixture);
    assert(state.stop_failed);
    assert(state.step_ok[NITRO_SOFT_RESET_STEP_SOUND] == 0);
    assert(state.step_ok[NITRO_SOFT_RESET_STEP_PACK] == 1);
    assert(state.open_slots == 1);
    assert(!nitro_soft_reset_shutdown_allow_relaunch(&state));

    /* Slot budget: refuse a 33rd acquire. */
    nitro_soft_reset_shutdown_init(&state, 0);
    for (i = 0; i < NITRO_SOFT_RESET_THREAD_LIMIT; i++) {
        assert(nitro_soft_reset_slot_acquire(&state));
    }
    assert(!nitro_soft_reset_slot_acquire(&state));
    assert(state.peak_slots == NITRO_SOFT_RESET_THREAD_LIMIT);

    /* Twenty consecutive clean shutdown cycles leave no leaked slots. */
    for (soak = 0; soak < 20; soak++) {
        nitro_soft_reset_shutdown_init(&state, 1);
        fixture = (Fixture){.state = &state, .fail_at = -1};
        fixture.releases[0] = 2;
        fixture.releases[1] = 1;
        fixture.releases[2] = 1;
        fixture.releases[3] = 2;
        fixture.releases[4] = 1;
        fixture.releases[5] = 1;
        for (i = 0; i < 8; i++) {
            assert(nitro_soft_reset_slot_acquire(&state));
        }
        assert(nitro_soft_reset_shutdown_run(&state, kStops, NITRO_SOFT_RESET_STEP_COUNT, &fixture));
        assert(state.open_slots == 0);
        assert(nitro_soft_reset_shutdown_allow_relaunch(&state));
    }

    puts("soft reset shutdown: ordered stops, relaunch gate, 32-slot budget, and 20 clean cycles pass");
    return 0;
}
