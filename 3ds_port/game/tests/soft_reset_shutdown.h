/* Soft-reset / exit thread hygiene (Feature 12 / ARCHITECTURE §6.2).
 * Host-testable shutdown sequencer: ordered stop steps, slot accounting under
 * the 32-thread app limit, and relaunch only when every join succeeds. */
#ifndef NITRO_SOFT_RESET_SHUTDOWN_H
#define NITRO_SOFT_RESET_SHUTDOWN_H

#include <stddef.h>

/* Matches Black 2 SOFT_RESET_KEYS (PAD L|R|START|SELECT) in gfl/input/input_ui.c. */
#define NITRO_SOFT_RESET_PAD_L      0x0200u
#define NITRO_SOFT_RESET_PAD_R      0x0100u
#define NITRO_SOFT_RESET_PAD_START  0x0008u
#define NITRO_SOFT_RESET_PAD_SELECT 0x0004u
#define NITRO_SOFT_RESET_KEYS \
    (NITRO_SOFT_RESET_PAD_L | NITRO_SOFT_RESET_PAD_R | NITRO_SOFT_RESET_PAD_START | NITRO_SOFT_RESET_PAD_SELECT)

/* 3DS application thread limit (libctru / kernel). Soft reset must free every slot. */
#define NITRO_SOFT_RESET_THREAD_LIMIT 32u

typedef enum NitroSoftResetStep {
    NITRO_SOFT_RESET_STEP_DRAWERS = 0,
    NITRO_SOFT_RESET_STEP_MAP,
    NITRO_SOFT_RESET_STEP_GEOMETRY,
    NITRO_SOFT_RESET_STEP_DISPLAY,
    NITRO_SOFT_RESET_STEP_SOUND,
    NITRO_SOFT_RESET_STEP_PACK,
    NITRO_SOFT_RESET_STEP_CARD,
    NITRO_SOFT_RESET_STEP_COUNT
} NitroSoftResetStep;

/* Stop callback: return 1 on success (joined / flushed), 0 on join failure. */
typedef int (*NitroSoftResetStopFn)(void *context);

typedef struct NitroSoftResetShutdown {
    unsigned open_slots;
    unsigned peak_slots;
    unsigned steps_done;
    int step_ok[NITRO_SOFT_RESET_STEP_COUNT];
    int stop_failed;
    int restart_requested;
    int allow_relaunch;
    int ready;
} NitroSoftResetShutdown;

void nitro_soft_reset_shutdown_init(NitroSoftResetShutdown *state, int restart_requested);

/* Track port-owned threads/resources toward the 32-slot budget. */
int nitro_soft_reset_slot_acquire(NitroSoftResetShutdown *state);
void nitro_soft_reset_slot_release(NitroSoftResetShutdown *state);

const char *nitro_soft_reset_step_name(NitroSoftResetStep step);

/* Run Stop* callbacks in resident quit order. Sets allow_relaunch when
 * restart was requested, every stop succeeded, and no slots remain open. */
int nitro_soft_reset_shutdown_run(NitroSoftResetShutdown *state,
                                  const NitroSoftResetStopFn *stops,
                                  size_t stop_count,
                                  void *context);

int nitro_soft_reset_shutdown_allow_relaunch(const NitroSoftResetShutdown *state);

/* Pure gate used by resident after the existing Stop* path: relaunch only if
 * restart was requested and no stop failed. */
int nitro_soft_reset_allow_relaunch(int restart_requested, int stop_failed);

#endif
