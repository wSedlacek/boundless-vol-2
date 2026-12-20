#ifndef NITRO_PORT_FMV_H
#define NITRO_PORT_FMV_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Native 60 fps 400x240 HD FMV playback for BW2 scripted demos (ov264:
 * demo 0 = Game Freak logo, demo 1/2 = Opening movie).
 *
 * Searches romfs:/fmv/<name>.m1v then <DataDir>/fmv/<name>.m1v. If absent,
 * NitroPort_FmvPrepare() and NitroPort_FmvStart() return 0 and the game falls
 * back seamlessly to the original 15 fps DS NARC movie. */

/* Preload .m1v stream, init hardware Y2R + texture ring, and pre-decode the
 * first frames on Core 3 BEFORE BGM starts (called from CDemo_StateInit).
 * Returns 1 if HD FMV is ready, 0 to fall back to the stock 15 fps NARC. */
int NitroPort_FmvPrepare(int demoId);

/* Lock wall-clock start time to frame 0 and activate top-screen presentation
 * (called from CDemo_StateMovie). Returns 1 if active, 0 for fallback. */
int NitroPort_FmvStart(int demoId);

/* Non-zero while HD FMV presentation is active (including end-frame hold
 * during post-movie WAIT_FRAMES / FADE_OUT_BLACK before CDemo_StateExit). */
int NitroPort_FmvActive(void);

/* Advance wall-clock 60 Hz frame pacing by one DS tick. Returns 1 while the
 * stream is still playing, 0 once EOF is reached (final frame stays held
 * on screen until NitroPort_FmvStop()). */
int NitroPort_FmvStep(void);

/* Stop playback, join the decode thread, wait for GPU idle, and release all
 * RAM / linear heap / Y2R resources (called from CDemo_StateExit). */
void NitroPort_FmvStop(void);

/* Pause/resume playback clock and Y2R across APT HOME Menu / sleep hooks. */
void NitroPort_FmvSuspend(int suspended);

/* Compositor (Core 2 / GpuMain) interface.
 * NitroPort_FmvFrameSerial() returns 0 when inactive, or a monotonically
 * increasing non-zero serial when an HD frame should be displayed. */
uint32_t NitroPort_FmvFrameSerial(void);
int NitroPort_FmvAcquireFrame(void **texDataOut, uint32_t *serialOut, int *widthOut, int *heightOut);
void NitroPort_FmvReleaseFrame(void);

/* Platform hooks provided by resident main_3ds.c. */
const char *NitroPort_DataDir(void);
void NitroPort_WakeGpu(void);

#ifdef __cplusplus
}
#endif

#endif /* NITRO_PORT_FMV_H */
