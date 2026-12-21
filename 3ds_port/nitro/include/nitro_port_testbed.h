#ifndef NITRO_PORT_TESTBED_H
#define NITRO_PORT_TESTBED_H

/*
 * Debug-only live Testbed HTTP + RFC 6455 WebSocket remote control & inspection API.
 *
 * Strictly compiled ONLY when PORT_DEBUG == 1 (`resident-debug` builds).
 * In production builds (`PORT_DEBUG == 0`), every entry point compiles away to
 * an empty inline no-op with zero symbols, zero threads, and zero runtime cost.
 *
 * Uses only standard C types so both libctru (`port/`) and NitroSDK / pokebw2
 * game code (`src/`, `compat/`) can include this header cleanly.
 */

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define NITRO_TESTBED_PROTOCOL_VERSION 3
#define NITRO_TESTBED_DEFAULT_PORT     18765
#define NITRO_TESTBED_MAX_RESP_BYTES   65536
#define NITRO_TESTBED_MAX_REQ_BYTES    16384

/* Game-thread RPC handler callback registered by the game/compat layer.
 * Returns 0 on success (with valid JSON object written to outJson), or nonzero
 * on error (with short error text written to outJson). */
typedef int (*NitroTestbedCmdHandler)(const char *method, const char *paramsJson,
                                      char *outJson, size_t outCap);

#if defined(PORT_DEBUG) && PORT_DEBUG

/* ---- Server lifecycle (called from resident main_3ds.c) ---- */
void NitroPort_TestbedInit(const char *runtimeDir);
void NitroPort_TestbedShutdown(void);
int NitroPort_TestbedIsActive(void);
uint16_t NitroPort_TestbedGetPort(void);

/* ---- Game-thread dispatch & live event stream ---- */
void NitroPort_TestbedSetHandler(NitroTestbedCmdHandler handler);
void NitroPort_TestbedPollGame(void);
void NitroPort_TestbedEmitEvent(const char *eventType, const char *dataJson);

/* ---- Input, frame-step, speed, clock & screenshot hooks ---- */
int NitroPort_TestbedApplyInput(uint16_t *outDsButtons, uint8_t *outTouch,
                                uint8_t *outTx, uint8_t *outTy, int *outZl);
void NitroPort_TestbedWaitFrameGate(void);
int NitroPort_TestbedGetSpeedOverride(void); /* -1=auto, 0=1x, 1=fast-forward */
int NitroPort_TestbedIsPaused(void);
uint32_t NitroPort_TestbedGetGameFrame(void);
void NitroPort_TestbedSetGameFrame(uint32_t frame);
int NitroPort_TestbedGetClockOverride(long long *outUnixSec);
void NitroPort_TestbedSetClockOverride(int enabled, long long unixSec);
void NitroPort_TestbedMaybeCaptureAnimFrame(void);
void NitroPort_TestbedOnBattleMoveStart(uint16_t moveId, uint8_t attackerPos,
                                        uint8_t targetPos, uint8_t variant);
void NitroPort_TestbedOnBattleMoveEnd(void);

/* ---- Minimal reusable JSON helpers (zero heap allocations) ---- */
int NitroTestbed_JsonGetStr(const char *json, const char *key, char *out, size_t outCap);
int NitroTestbed_JsonGetInt(const char *json, const char *key, int *outVal);
int NitroTestbed_JsonGetU32(const char *json, const char *key, uint32_t *outVal);
int NitroTestbed_JsonGetI64(const char *json, const char *key, long long *outVal);
int NitroTestbed_JsonGetBool(const char *json, const char *key, int *outVal);
int NitroTestbed_JsonGetSub(const char *json, const char *key, char *out, size_t outCap);
int NitroTestbed_JsonArrayAt(const char *arrJson, int index, char *out, size_t outCap);
uint16_t NitroTestbed_ParseButtonMask(const char *spec, int *outZl);

#else /* !PORT_DEBUG */

static inline void NitroPort_TestbedInit(const char *runtimeDir) { (void)runtimeDir; }
static inline void NitroPort_TestbedShutdown(void) {}
static inline int NitroPort_TestbedIsActive(void) { return 0; }
static inline uint16_t NitroPort_TestbedGetPort(void) { return 0; }
static inline void NitroPort_TestbedSetHandler(NitroTestbedCmdHandler handler) { (void)handler; }
static inline void NitroPort_TestbedPollGame(void) {}
static inline void NitroPort_TestbedEmitEvent(const char *eventType, const char *dataJson) {
    (void)eventType; (void)dataJson;
}
static inline int NitroPort_TestbedApplyInput(uint16_t *outDsButtons, uint8_t *outTouch,
                                              uint8_t *outTx, uint8_t *outTy, int *outZl) {
    (void)outDsButtons; (void)outTouch; (void)outTx; (void)outTy; (void)outZl;
    return 0;
}
static inline void NitroPort_TestbedWaitFrameGate(void) {}
static inline int NitroPort_TestbedGetSpeedOverride(void) { return -1; }
static inline int NitroPort_TestbedIsPaused(void) { return 0; }
static inline uint32_t NitroPort_TestbedGetGameFrame(void) { return 0; }
static inline void NitroPort_TestbedSetGameFrame(uint32_t frame) { (void)frame; }
static inline int NitroPort_TestbedGetClockOverride(long long *outUnixSec) {
    (void)outUnixSec; return 0;
}
static inline void NitroPort_TestbedSetClockOverride(int enabled, long long unixSec) {
    (void)enabled; (void)unixSec;
}
static inline void NitroPort_TestbedMaybeCaptureAnimFrame(void) {}
static inline void NitroPort_TestbedOnBattleMoveStart(uint16_t moveId, uint8_t attackerPos,
                                                      uint8_t targetPos, uint8_t variant) {
    (void)moveId; (void)attackerPos; (void)targetPos; (void)variant;
}
static inline void NitroPort_TestbedOnBattleMoveEnd(void) {}

#endif /* PORT_DEBUG */

#ifdef __cplusplus
}
#endif

#endif /* NITRO_PORT_TESTBED_H */
