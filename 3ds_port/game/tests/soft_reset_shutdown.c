#include "soft_reset_shutdown.h"

#include <string.h>

void nitro_soft_reset_shutdown_init(NitroSoftResetShutdown *state, int restart_requested)
{
    if (!state) {
        return;
    }
    memset(state, 0, sizeof(*state));
    state->restart_requested = restart_requested != 0;
    state->ready = 1;
}

int nitro_soft_reset_slot_acquire(NitroSoftResetShutdown *state)
{
    if (!state || !state->ready) {
        return 0;
    }
    if (state->open_slots >= NITRO_SOFT_RESET_THREAD_LIMIT) {
        return 0;
    }
    state->open_slots++;
    if (state->open_slots > state->peak_slots) {
        state->peak_slots = state->open_slots;
    }
    return 1;
}

void nitro_soft_reset_slot_release(NitroSoftResetShutdown *state)
{
    if (!state || !state->ready || state->open_slots == 0) {
        return;
    }
    state->open_slots--;
}

const char *nitro_soft_reset_step_name(NitroSoftResetStep step)
{
    static const char *const names[NITRO_SOFT_RESET_STEP_COUNT] = {
        "drawing threads stopped",
        "the map's drawer stopped",
        "geometry stopped",
        "display stopped",
        "sound stopped",
        "pack refill stopped",
        "the save's file written",
    };

    if ((unsigned)step >= NITRO_SOFT_RESET_STEP_COUNT) {
        return "unknown";
    }
    return names[step];
}

int nitro_soft_reset_allow_relaunch(int restart_requested, int stop_failed)
{
    return restart_requested != 0 && stop_failed == 0;
}

int nitro_soft_reset_shutdown_allow_relaunch(const NitroSoftResetShutdown *state)
{
    if (!state || !state->ready) {
        return 0;
    }
    return state->allow_relaunch;
}

int nitro_soft_reset_shutdown_run(NitroSoftResetShutdown *state,
                                  const NitroSoftResetStopFn *stops,
                                  size_t stop_count,
                                  void *context)
{
    size_t i;

    if (!state || !state->ready || !stops || stop_count != NITRO_SOFT_RESET_STEP_COUNT) {
        return 0;
    }

    state->steps_done = 0;
    state->stop_failed = 0;
    state->allow_relaunch = 0;
    memset(state->step_ok, 0, sizeof(state->step_ok));

    for (i = 0; i < stop_count; i++) {
        int ok;

        if (!stops[i]) {
            return 0;
        }
        ok = stops[i](context) != 0;
        state->step_ok[i] = ok;
        state->steps_done++;
        if (!ok) {
            state->stop_failed = 1;
            /* Keep running later steps so a hung drawer still frees sound/pack
             * when possible; relaunch stays blocked. */
        }
    }

    state->allow_relaunch = nitro_soft_reset_allow_relaunch(state->restart_requested, state->stop_failed)
                            && state->open_slots == 0;
    return 1;
}
