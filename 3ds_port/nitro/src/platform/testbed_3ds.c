/*
 * Debug-only 3DS Testbed HTTP + RFC 6455 WebSocket Remote Control Server.
 *
 * Strictly compiled ONLY when PORT_DEBUG == 1 (`resident-debug` builds).
 * Activated at runtime ONLY when `<runtimeDir>/testbed.txt` exists (e.g.
 * `port=18765`, optional `bind=127.0.0.1` or `0.0.0.0`, optional `paused=1`,
 * optional `fast_forward=1`).
 *
 * Architecture:
 *   - Runs on a single low-priority Core-0 thread (`testbed_srv`) with O_NONBLOCK
 *     sockets and poll(), sharing the process's soc:U instance via
 *     NitroPort_SocEnsureReady(). Does not require ACU Wi-Fi on localhost so it
 *     works inside hidden Azahar sandboxes AND on real 3DS hardware over LAN.
 *   - Reuses RFC 6455 helpers from livesync_proto.c (SHA-1/Base64/frame codec).
 *   - Game-thread commands (state inspection, warp, party/bag edits, mock
 *     battle triggers, battle patching, scripts) are marshaled synchronously to
 *     the GameThread via NitroPort_TestbedPollGame() + LightEvent, ensuring
 *     100% thread-safe access to pokebw2/Boundless structures.
 *   - Platform commands (live button/touch/macro input, frame pause/step/resume,
 *     fast-forward toggle, clock override, on-demand PBWS screenshots, and
 *     animation burst capture) execute directly with zero reboot latency.
 */

#include <nitro_port_testbed.h>

#if defined(PORT_DEBUG) && PORT_DEBUG

#include <3ds.h>
#include <arpa/inet.h>
#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <unistd.h>

#include <nitro_port_livesync.h>

extern void NitroPort_Log(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
extern int NitroPort_SocEnsureReady(void);
extern int NitroPort_ComposeSaveShot(const char *path, uint32_t gameFrame);

#define TB_MAX_WS_CLIENTS   4
#define TB_WS_RX_CAP        (NITRO_TESTBED_MAX_REQ_BYTES + 128)
#define TB_EVENT_RING_CAP   64
#define TB_EVENT_JSON_CAP   768
#define TB_INPUT_QUEUE_CAP  256
#define TB_RPC_TIMEOUT_NS   10000000000LL /* 10 s (covers initial map/shader load) */
#define TB_SEND_TIMEOUT_MS  3000

typedef struct TbWsClient {
    int fd;
    uint8_t rx[TB_WS_RX_CAP];
    size_t rxLen;
    uint8_t needHello;
    uint8_t subscribed;
    uint32_t lastEvtSeq;
} TbWsClient;

typedef struct TbEventEntry {
    uint32_t seq;
    uint32_t frame;
    char type[32];
    char data[TB_EVENT_JSON_CAP];
} TbEventEntry;

typedef struct TbInputStep {
    uint32_t frames;
    uint16_t buttons;
    uint8_t touch;
    uint8_t tx;
    uint8_t ty;
    int8_t zl; /* -1=inherit speed override, 0=off, 1=on */
} TbInputStep;

/* ---- Core state ---- */
static int sInited;
static int sActive;
static volatile int sQuit;
static LightLock sLock;
static LightEvent sWake;
static LightEvent sRpcDone;
static Thread sThread;
static int sThreadRunning;

static char sRuntimeDir[256];
static uint16_t sPort = NITRO_TESTBED_DEFAULT_PORT;
static char sBindAddr[32] = "127.0.0.1";
static int sListenFd = -1;
static TbWsClient sClients[TB_MAX_WS_CLIENTS];

/* ---- Game-thread RPC mailbox ---- */
static NitroTestbedCmdHandler sHandler;
static volatile int sRpcState; /* 0=idle, 1=pending, 2=done */
static char sRpcMethod[64];
static char sRpcParams[NITRO_TESTBED_MAX_REQ_BYTES];
static char sRpcResp[NITRO_TESTBED_MAX_RESP_BYTES];
static int sRpcRc;

/* ---- Live event ring ---- */
static TbEventEntry sEvents[TB_EVENT_RING_CAP];
static uint32_t sEventSeq;

/* ---- Input, frame-step, speed & clock control ---- */
static TbInputStep sInputQueue[TB_INPUT_QUEUE_CAP];
static uint32_t sInputHead;
static uint32_t sInputCount;
static uint32_t sInputStepLeft;
static int sHoldActive;
static uint16_t sHoldButtons;
static uint8_t sHoldTouch;
static uint8_t sHoldTx;
static uint8_t sHoldTy;
static int sSpeedOverride = -1; /* -1=auto, 0=1x, 1=fast-forward */
static volatile int sPaused;
static volatile uint32_t sStepBudget;
static volatile uint32_t sGameFrame;
static int sClockOverrideOn;
static long long sClockOverrideBase;
static uint32_t sClockOverrideStartFrame;

/* ---- Animation burst capture ---- */
static int sAnimCapArmed;
static int sAnimCapActive;
static uint32_t sAnimCapEvery = 2;
static uint32_t sAnimCapMax = 24;
static uint32_t sAnimCapCount;
static uint32_t sAnimCapTick;
static char sAnimCapPrefix[48] = "anim";

/* ---- Shared scratch buffer for WS/HTTP TX (server thread only) ---- */
static char sTxBuf[NITRO_TESTBED_MAX_RESP_BYTES + 256];

/* ==========================================================================
 * Socket & Framing Helpers (JSON & button helpers live in testbed_proto.c)
 * ========================================================================== */

static void tb_set_nonblocking(int fd)
{
    int fl = fcntl(fd, F_GETFL, 0);
    fcntl(fd, F_SETFL, (fl < 0 ? 0 : fl) | O_NONBLOCK);
}

static int tb_send_all(int fd, const void *buf, size_t len)
{
    const uint8_t *p = (const uint8_t *)buf;
    size_t sent = 0;
    u64 deadline = osGetTime() + TB_SEND_TIMEOUT_MS;

    while (sent < len) {
        ssize_t n = send(fd, p + sent, len - sent, 0);
        if (n > 0) {
            sent += (size_t)n;
        } else if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
            struct pollfd pfd;
            if (osGetTime() >= deadline) return -1;
            pfd.fd = fd;
            pfd.events = POLLOUT;
            pfd.revents = 0;
            poll(&pfd, 1, 10);
        } else {
            return -1;
        }
    }
    return 0;
}

static int tb_ws_send_frame(int fd, uint8_t opcode, const void *payload, size_t len)
{
    uint8_t hdr[10];
    size_t hlen = NitroLiveSync_WsFrameHeader(hdr, 1, opcode, len);
    if (tb_send_all(fd, hdr, hlen) != 0) return -1;
    if (len > 0 && tb_send_all(fd, payload, len) != 0) return -1;
    return 0;
}

static void tb_close_client(int slot)
{
    if (slot >= 0 && slot < TB_MAX_WS_CLIENTS && sClients[slot].fd >= 0) {
        shutdown(sClients[slot].fd, SHUT_WR);
        closesocket(sClients[slot].fd);
        sClients[slot].fd = -1;
        sClients[slot].rxLen = 0;
        sClients[slot].needHello = 0;
        sClients[slot].subscribed = 0;
    }
}

static int tb_http_send(int fd, const char *status, const char *ctype, const void *body, size_t len)
{
    char head[320];
    int hlen = snprintf(head, sizeof(head),
                        "HTTP/1.1 %s\r\n"
                        "Content-Type: %s\r\n"
                        "Content-Length: %u\r\n"
                        "Access-Control-Allow-Origin: *\r\n"
                        "Connection: close\r\n\r\n",
                        status, ctype, (unsigned)len);
    if (hlen <= 0) return -1;
    if (tb_send_all(fd, head, (size_t)hlen) != 0) return -1;
    if (len > 0 && tb_send_all(fd, body, len) != 0) return -1;
    return 0;
}

static int tb_http_header_value(const char *req, const char *name, char *out, size_t outCap)
{
    size_t nlen = strlen(name);
    const char *p = strstr(req, "\r\n");
    out[0] = '\0';
    while (p != NULL) {
        const char *line = p + 2;
        const char *eol = strstr(line, "\r\n");
        if (eol == NULL || eol == line) break;
        if ((size_t)(eol - line) > nlen && strncasecmp(line, name, nlen) == 0 && line[nlen] == ':') {
            const char *v = line + nlen + 1;
            size_t len;
            while (v < eol && (*v == ' ' || *v == '\t')) v++;
            len = (size_t)(eol - v);
            if (len >= outCap) len = outCap - 1;
            memcpy(out, v, len);
            out[len] = '\0';
            return 1;
        }
        p = eol;
    }
    return 0;
}

/* ==========================================================================
 * Input Queue Helper
 * ========================================================================== */

#define tb_parse_button_mask NitroTestbed_ParseButtonMask

static int tb_queue_input_step(const TbInputStep *step)
{
    int ok = 0;
    if (step->frames == 0) return 1;
    LightLock_Lock(&sLock);
    if (sInputCount < TB_INPUT_QUEUE_CAP) {
        uint32_t idx = (sInputHead + sInputCount) % TB_INPUT_QUEUE_CAP;
        sInputQueue[idx] = *step;
        if (sInputCount == 0) {
            sInputStepLeft = step->frames;
        }
        sInputCount++;
        ok = 1;
    }
    LightLock_Unlock(&sLock);
    return ok;
}

/* ==========================================================================
 * RPC Dispatch (Platform commands + synchronous GameThread commands)
 * ========================================================================== */

static int tb_dispatch_game_rpc(const char *method, const char *paramsJson,
                                char *outJson, size_t outCap)
{
    int rc = -1;

    LightLock_Lock(&sLock);
    if (sHandler == NULL) {
        LightLock_Unlock(&sLock);
        snprintf(outJson, outCap, "game testbed handler not ready");
        return -1;
    }
    /* Wait briefly if another RPC is in flight */
    LightLock_Unlock(&sLock);

    LightLock_Lock(&sLock);
    snprintf(sRpcMethod, sizeof(sRpcMethod), "%s", method);
    snprintf(sRpcParams, sizeof(sRpcParams), "%s", paramsJson ? paramsJson : "{}");
    sRpcResp[0] = '\0';
    sRpcRc = -1;
    LightEvent_Clear(&sRpcDone);
    __atomic_store_n(&sRpcState, 1, __ATOMIC_RELEASE);
    LightLock_Unlock(&sLock);

    if (LightEvent_WaitTimeout(&sRpcDone, TB_RPC_TIMEOUT_NS) != 0 &&
        __atomic_load_n(&sRpcState, __ATOMIC_ACQUIRE) != 2) {
        __atomic_store_n(&sRpcState, 0, __ATOMIC_RELEASE);
        snprintf(outJson, outCap, "timeout waiting for game thread");
        return -1;
    }

    LightLock_Lock(&sLock);
    rc = sRpcRc;
    snprintf(outJson, outCap, "%s", sRpcResp);
    __atomic_store_n(&sRpcState, 0, __ATOMIC_RELEASE);
    LightLock_Unlock(&sLock);
    return rc;
}

static int tb_handle_rpc(const char *method, const char *paramsJson, char *outJson, size_t outCap)
{
    if (strcmp(method, "ping") == 0) {
        snprintf(outJson, outCap,
                 "{\"pong\":true,\"platform\":\"3ds\",\"protocol\":%u,\"frame\":%lu,\"paused\":%s,\"fast_forward\":%d}",
                 (unsigned)NITRO_LIVESYNC_PROTOCOL_VERSION,
                 (unsigned long)__atomic_load_n(&sGameFrame, __ATOMIC_RELAXED),
                 sPaused ? "true" : "false", sSpeedOverride);
        return 0;
    }

    if (strcmp(method, "capabilities") == 0) {
        char capsJson[384];
        NitroLiveSync_FormatCapabilitiesJson(capsJson, sizeof(capsJson), NITRO_LS_CAPS_TESTBED_3DS);
        snprintf(outJson, outCap,
                 "{\"protocol\":%u,\"platform\":\"3ds\",\"capabilities\":%s}",
                 (unsigned)NITRO_LIVESYNC_PROTOCOL_VERSION, capsJson);
        return 0;
    }

    if (strcmp(method, "request_snapshot") == 0) {
        return tb_dispatch_game_rpc("state", paramsJson, outJson, outCap);
    }

    if (strcmp(method, "frame.pause") == 0) {
        __atomic_store_n(&sPaused, 1, __ATOMIC_RELEASE);
        __atomic_store_n(&sStepBudget, 0u, __ATOMIC_RELEASE);
        snprintf(outJson, outCap, "{\"paused\":true,\"frame\":%lu}",
                 (unsigned long)__atomic_load_n(&sGameFrame, __ATOMIC_RELAXED));
        return 0;
    }
    if (strcmp(method, "frame.resume") == 0) {
        __atomic_store_n(&sPaused, 0, __ATOMIC_RELEASE);
        __atomic_store_n(&sStepBudget, 0u, __ATOMIC_RELEASE);
        snprintf(outJson, outCap, "{\"paused\":false,\"frame\":%lu}",
                 (unsigned long)__atomic_load_n(&sGameFrame, __ATOMIC_RELAXED));
        return 0;
    }
    if (strcmp(method, "frame.step") == 0) {
        int frames = 1;
        NitroTestbed_JsonGetInt(paramsJson, "frames", &frames);
        if (frames < 1) frames = 1;
        if (frames > 6000) frames = 6000;
        __atomic_store_n(&sPaused, 1, __ATOMIC_RELEASE);
        __atomic_add_fetch(&sStepBudget, (uint32_t)frames, __ATOMIC_ACQ_REL);
        snprintf(outJson, outCap, "{\"stepped\":%d,\"frame\":%lu}",
                 frames, (unsigned long)__atomic_load_n(&sGameFrame, __ATOMIC_RELAXED));
        return 0;
    }

    if (strcmp(method, "speed.set") == 0) {
        int ff = 0;
        int mode = -1;
        if (NitroTestbed_JsonGetBool(paramsJson, "fast_forward", &ff)) {
            mode = ff ? 1 : 0;
        } else if (NitroTestbed_JsonGetInt(paramsJson, "mode", &mode)) {
            if (mode < -1) mode = -1;
            if (mode > 1) mode = 1;
        }
        LightLock_Lock(&sLock);
        sSpeedOverride = mode;
        LightLock_Unlock(&sLock);
        snprintf(outJson, outCap, "{\"fast_forward\":%d}", mode);
        return 0;
    }

    if (strcmp(method, "clock.set") == 0) {
        int reset = 0;
        long long unixSec = 0;
        if (NitroTestbed_JsonGetBool(paramsJson, "reset", &reset) && reset) {
            NitroPort_TestbedSetClockOverride(0, 0);
            snprintf(outJson, outCap, "{\"clock_override\":false}");
            return 0;
        }
        if (NitroTestbed_JsonGetI64(paramsJson, "unix_sec", &unixSec)) {
            NitroPort_TestbedSetClockOverride(1, unixSec);
            snprintf(outJson, outCap, "{\"clock_override\":true,\"unix_sec\":%lld}", unixSec);
            return 0;
        }
        snprintf(outJson, outCap, "expected unix_sec or reset=true");
        return -1;
    }

    if (strcmp(method, "input.clear") == 0) {
        LightLock_Lock(&sLock);
        sInputHead = 0;
        sInputCount = 0;
        sInputStepLeft = 0;
        sHoldActive = 0;
        sHoldButtons = 0;
        sHoldTouch = 0;
        LightLock_Unlock(&sLock);
        snprintf(outJson, outCap, "{\"cleared\":true}");
        return 0;
    }

    if (strcmp(method, "input.status") == 0) {
        uint32_t qcnt, left;
        int hold;
        uint16_t btns;
        LightLock_Lock(&sLock);
        qcnt = sInputCount;
        left = sInputStepLeft;
        hold = sHoldActive;
        btns = sHoldButtons;
        LightLock_Unlock(&sLock);
        snprintf(outJson, outCap,
                 "{\"queued_steps\":%lu,\"step_frames_left\":%lu,\"hold_active\":%s,\"hold_buttons\":%u,\"frame\":%lu}",
                 (unsigned long)qcnt, (unsigned long)left, hold ? "true" : "false",
                 (unsigned)btns, (unsigned long)__atomic_load_n(&sGameFrame, __ATOMIC_RELAXED));
        return 0;
    }

    if (strcmp(method, "input.hold") == 0) {
        char btnSpec[128] = "";
        char touchArr[64] = "";
        int tx = 0, ty = 0, hasTouch = 0, zl = -1;
        uint16_t mask = 0;
        if (NitroTestbed_JsonGetStr(paramsJson, "buttons", btnSpec, sizeof(btnSpec)) ||
            NitroTestbed_JsonGetSub(paramsJson, "buttons", btnSpec, sizeof(btnSpec))) {
            mask = tb_parse_button_mask(btnSpec, &zl);
        }
        if (NitroTestbed_JsonGetSub(paramsJson, "touch", touchArr, sizeof(touchArr))) {
            char xs[16], ys[16];
            if (NitroTestbed_JsonArrayAt(touchArr, 0, xs, sizeof(xs)) &&
                NitroTestbed_JsonArrayAt(touchArr, 1, ys, sizeof(ys))) {
                tx = atoi(xs);
                ty = atoi(ys);
                if (tx >= 0 && tx < 256 && ty >= 0 && ty < 192) hasTouch = 1;
            }
        }
        LightLock_Lock(&sLock);
        sHoldActive = 1;
        sHoldButtons = mask;
        sHoldTouch = (uint8_t)hasTouch;
        sHoldTx = (uint8_t)tx;
        sHoldTy = (uint8_t)ty;
        if (zl >= 0) sSpeedOverride = zl;
        LightLock_Unlock(&sLock);
        snprintf(outJson, outCap, "{\"holding\":true,\"buttons\":%u,\"touch\":%s}",
                 (unsigned)mask, hasTouch ? "true" : "false");
        return 0;
    }

    if (strcmp(method, "input.release") == 0) {
        LightLock_Lock(&sLock);
        sHoldActive = 0;
        sHoldButtons = 0;
        sHoldTouch = 0;
        LightLock_Unlock(&sLock);
        snprintf(outJson, outCap, "{\"holding\":false}");
        return 0;
    }

    if (strcmp(method, "input.tap") == 0 || strcmp(method, "input.queue") == 0) {
        char stepsArr[NITRO_TESTBED_MAX_REQ_BYTES];
        int queued = 0;
        if (NitroTestbed_JsonGetSub(paramsJson, "steps", stepsArr, sizeof(stepsArr)) && stepsArr[0] == '[') {
            char elem[512];
            int idx = 0;
            while (NitroTestbed_JsonArrayAt(stepsArr, idx++, elem, sizeof(elem))) {
                TbInputStep st;
                char bspec[128] = "";
                char tarr[64] = "";
                int frames = 6, gap = 0, zlBool = -1, zlParsed = -1;
                memset(&st, 0, sizeof(st));
                st.zl = -1;
                if (NitroTestbed_JsonGetStr(elem, "buttons", bspec, sizeof(bspec)) ||
                    NitroTestbed_JsonGetSub(elem, "buttons", bspec, sizeof(bspec)) ||
                    NitroTestbed_JsonGetStr(elem, "button", bspec, sizeof(bspec))) {
                    st.buttons = tb_parse_button_mask(bspec, &zlParsed);
                }
                if (NitroTestbed_JsonGetSub(elem, "touch", tarr, sizeof(tarr))) {
                    char xs[16], ys[16];
                    if (NitroTestbed_JsonArrayAt(tarr, 0, xs, sizeof(xs)) &&
                        NitroTestbed_JsonArrayAt(tarr, 1, ys, sizeof(ys))) {
                        int tx = atoi(xs), ty = atoi(ys);
                        if (tx >= 0 && tx < 256 && ty >= 0 && ty < 192) {
                            st.touch = 1;
                            st.tx = (uint8_t)tx;
                            st.ty = (uint8_t)ty;
                        }
                    }
                }
                if (NitroTestbed_JsonGetBool(elem, "zl", &zlBool)) {
                    st.zl = (int8_t)(zlBool ? 1 : 0);
                } else if (zlParsed >= 0) {
                    st.zl = (int8_t)zlParsed;
                }
                NitroTestbed_JsonGetInt(elem, "frames", &frames);
                NitroTestbed_JsonGetInt(elem, "gap", &gap);
                if (frames < 1) frames = 1;
                st.frames = (uint32_t)frames;
                if (tb_queue_input_step(&st)) queued++;
                if (gap > 0) {
                    TbInputStep gst;
                    memset(&gst, 0, sizeof(gst));
                    gst.frames = (uint32_t)gap;
                    gst.zl = st.zl;
                    if (tb_queue_input_step(&gst)) queued++;
                }
            }
        } else {
            TbInputStep st;
            char bspec[128] = "";
            char tarr[64] = "";
            int frames = 6, gap = 14, repeat = 1, zlBool = -1, zlParsed = -1;
            memset(&st, 0, sizeof(st));
            st.zl = -1;
            if (NitroTestbed_JsonGetStr(paramsJson, "buttons", bspec, sizeof(bspec)) ||
                NitroTestbed_JsonGetSub(paramsJson, "buttons", bspec, sizeof(bspec)) ||
                NitroTestbed_JsonGetStr(paramsJson, "button", bspec, sizeof(bspec))) {
                st.buttons = tb_parse_button_mask(bspec, &zlParsed);
            }
            if (NitroTestbed_JsonGetSub(paramsJson, "touch", tarr, sizeof(tarr))) {
                char xs[16], ys[16];
                if (NitroTestbed_JsonArrayAt(tarr, 0, xs, sizeof(xs)) &&
                    NitroTestbed_JsonArrayAt(tarr, 1, ys, sizeof(ys))) {
                    int tx = atoi(xs), ty = atoi(ys);
                    if (tx >= 0 && tx < 256 && ty >= 0 && ty < 192) {
                        st.touch = 1;
                        st.tx = (uint8_t)tx;
                        st.ty = (uint8_t)ty;
                    }
                }
            }
            if (NitroTestbed_JsonGetBool(paramsJson, "zl", &zlBool)) {
                st.zl = (int8_t)(zlBool ? 1 : 0);
            } else if (zlParsed >= 0) {
                st.zl = (int8_t)zlParsed;
            }
            NitroTestbed_JsonGetInt(paramsJson, "frames", &frames);
            NitroTestbed_JsonGetInt(paramsJson, "gap", &gap);
            NitroTestbed_JsonGetInt(paramsJson, "repeat", &repeat);
            if (frames < 1) frames = 1;
            if (repeat < 1) repeat = 1;
            if (repeat > 64) repeat = 64;
            st.frames = (uint32_t)frames;
            for (int r = 0; r < repeat; r++) {
                if (tb_queue_input_step(&st)) queued++;
                if (gap > 0) {
                    TbInputStep gst;
                    memset(&gst, 0, sizeof(gst));
                    gst.frames = (uint32_t)gap;
                    gst.zl = st.zl;
                    if (tb_queue_input_step(&gst)) queued++;
                }
            }
        }
        snprintf(outJson, outCap, "{\"queued\":%d,\"frame\":%lu}",
                 queued, (unsigned long)__atomic_load_n(&sGameFrame, __ATOMIC_RELAXED));
        return 0;
    }

    if (strcmp(method, "anim.capture") == 0) {
        int armed = 1, every = 2, maxFrames = 24;
        char prefix[48] = "anim";
        NitroTestbed_JsonGetBool(paramsJson, "armed", &armed);
        NitroTestbed_JsonGetInt(paramsJson, "every", &every);
        NitroTestbed_JsonGetInt(paramsJson, "max_frames", &maxFrames);
        NitroTestbed_JsonGetStr(paramsJson, "prefix", prefix, sizeof(prefix));
        if (every < 1) every = 1;
        if (maxFrames < 1) maxFrames = 1;
        if (maxFrames > 64) maxFrames = 64;
        LightLock_Lock(&sLock);
        sAnimCapArmed = armed ? 1 : 0;
        sAnimCapActive = 0;
        sAnimCapEvery = (uint32_t)every;
        sAnimCapMax = (uint32_t)maxFrames;
        sAnimCapCount = 0;
        sAnimCapTick = 0;
        snprintf(sAnimCapPrefix, sizeof(sAnimCapPrefix), "%s", prefix);
        LightLock_Unlock(&sLock);
        snprintf(outJson, outCap, "{\"armed\":%s,\"every\":%d,\"max_frames\":%d,\"prefix\":\"%s\"}",
                 armed ? "true" : "false", every, maxFrames, prefix);
        return 0;
    }

    if (strcmp(method, "screenshot") == 0) {
        char label[64] = "live";
        char path[320];
        uint32_t frame = __atomic_load_n(&sGameFrame, __ATOMIC_RELAXED);
        int ok;
        NitroTestbed_JsonGetStr(paramsJson, "label", label, sizeof(label));
        snprintf(path, sizeof(path), "%s/tb_shot_%s.raw", sRuntimeDir, label);
        ok = NitroPort_ComposeSaveShot(path, frame);
        if (!ok) {
            snprintf(outJson, outCap, "compositor screenshot failed");
            return -1;
        }
        snprintf(outJson, outCap,
                 "{\"ok\":true,\"frame\":%lu,\"raw_path\":\"%s\",\"http_path\":\"/api/v1/debug/screenshot.raw\",\"width_top\":400,\"height_top\":240,\"width_bottom\":320,\"height_bottom\":240}",
                 (unsigned long)frame, path);
        return 0;
    }

    /* All other methods execute synchronously on the GameThread */
    return tb_dispatch_game_rpc(method, paramsJson, outJson, outCap);
}

/* ==========================================================================
 * WebSocket Client Handling
 * ========================================================================== */

static void tb_ws_handle_text(int slot, const char *msg, size_t len)
{
    static char reqBuf[TB_WS_RX_CAP];
    static char paramsBuf[NITRO_TESTBED_MAX_REQ_BYTES];
    static char resultBuf[NITRO_TESTBED_MAX_RESP_BYTES];
    char method[64] = "";
    int reqId = 0;
    int hasId = 0;
    int rc;
    int tlen;

    if (len >= sizeof(reqBuf)) len = sizeof(reqBuf) - 1;
    memcpy(reqBuf, msg, len);
    reqBuf[len] = '\0';

    hasId = NitroTestbed_JsonGetInt(reqBuf, "id", &reqId);
    if (!NitroTestbed_JsonGetStr(reqBuf, "method", method, sizeof(method))) {
        /* Allow LiveSync-style {"type":"..."} control frames too */
        if (!NitroTestbed_JsonGetStr(reqBuf, "type", method, sizeof(method))) {
            return;
        }
    }

    if (strcmp(method, "events.subscribe") == 0) {
        sClients[slot].subscribed = 1;
        tlen = snprintf(sTxBuf, sizeof(sTxBuf),
                        "{\"type\":\"response\",\"id\":%d,\"ok\":true,\"result\":{\"subscribed\":true}}",
                        hasId ? reqId : 0);
        if (tb_ws_send_frame(sClients[slot].fd, 0x1u, sTxBuf, (size_t)tlen) != 0) {
            tb_close_client(slot);
        }
        return;
    }
    if (strcmp(method, "events.unsubscribe") == 0) {
        sClients[slot].subscribed = 0;
        tlen = snprintf(sTxBuf, sizeof(sTxBuf),
                        "{\"type\":\"response\",\"id\":%d,\"ok\":true,\"result\":{\"subscribed\":false}}",
                        hasId ? reqId : 0);
        if (tb_ws_send_frame(sClients[slot].fd, 0x1u, sTxBuf, (size_t)tlen) != 0) {
            tb_close_client(slot);
        }
        return;
    }

    if (!NitroTestbed_JsonGetSub(reqBuf, "params", paramsBuf, sizeof(paramsBuf))) {
        strcpy(paramsBuf, "{}");
    }

    resultBuf[0] = '\0';
    rc = tb_handle_rpc(method, paramsBuf, resultBuf, sizeof(resultBuf));
    if (rc == 0) {
        tlen = snprintf(sTxBuf, sizeof(sTxBuf),
                        "{\"type\":\"response\",\"id\":%d,\"ok\":true,\"result\":%s}",
                        hasId ? reqId : 0, resultBuf[0] ? resultBuf : "{}");
    } else {
        tlen = snprintf(sTxBuf, sizeof(sTxBuf),
                        "{\"type\":\"response\",\"id\":%d,\"ok\":false,\"error\":\"%s\"}",
                        hasId ? reqId : 0, resultBuf[0] ? resultBuf : "command failed");
    }
    if (tlen < 0) return;
    if ((size_t)tlen >= sizeof(sTxBuf)) tlen = (int)sizeof(sTxBuf) - 1;
    if (tb_ws_send_frame(sClients[slot].fd, 0x1u, sTxBuf, (size_t)tlen) != 0) {
        tb_close_client(slot);
    }
}

static void tb_ws_poll_rx(int slot)
{
    TbWsClient *cl = &sClients[slot];
    ssize_t n;

    if (cl->fd < 0) return;
    n = recv(cl->fd, cl->rx + cl->rxLen, sizeof(cl->rx) - cl->rxLen, 0);
    if (n == 0 || (n < 0 && errno != EAGAIN && errno != EWOULDBLOCK)) {
        tb_close_client(slot);
        return;
    }
    if (n > 0) {
        cl->rxLen += (size_t)n;
    }
    while (cl->fd >= 0 && cl->rxLen > 0) {
        uint8_t fin = 0, op = 0, mask[4];
        const uint8_t *pl = NULL;
        size_t plen = 0, consumed = 0;
        int r = NitroLiveSync_WsParseFrame(cl->rx, cl->rxLen, &fin, &op, &pl, &plen, mask, &consumed);
        if (r == 0) break;
        if (r < 0) {
            tb_close_client(slot);
            return;
        }
        {
            static uint8_t payloadCopy[TB_WS_RX_CAP];
            size_t clen = plen < sizeof(payloadCopy) ? plen : sizeof(payloadCopy);
            if (clen > 0) {
                memcpy(payloadCopy, pl, clen);
                NitroLiveSync_WsUnmask(payloadCopy, clen, mask);
            }
            if (op == 0x8u) {
                tb_close_client(slot);
                return;
            } else if (op == 0x9u) {
                if (tb_ws_send_frame(cl->fd, 0xAu, payloadCopy, clen) != 0) {
                    tb_close_client(slot);
                    return;
                }
            } else if (op == 0x1u) {
                tb_ws_handle_text(slot, (const char *)payloadCopy, clen);
            }
        }
        if (consumed < cl->rxLen) {
            memmove(cl->rx, cl->rx + consumed, cl->rxLen - consumed);
        }
        cl->rxLen -= consumed;
    }
}

static void tb_ws_pump_events(void)
{
    uint32_t curSeq;
    int i;

    LightLock_Lock(&sLock);
    curSeq = sEventSeq;
    LightLock_Unlock(&sLock);

    for (i = 0; i < TB_MAX_WS_CLIENTS; i++) {
        TbWsClient *cl = &sClients[i];
        if (cl->fd < 0) continue;
        if (cl->needHello) {
            char capsJson[384];
            NitroLiveSync_FormatCapabilitiesJson(capsJson, sizeof(capsJson), NITRO_LS_CAPS_TESTBED_3DS);
            int n = snprintf(sTxBuf, sizeof(sTxBuf),
                             "{\"type\":\"hello\",\"protocol\":%u,\"platform\":\"3ds\","
                             "\"port\":%u,\"frame\":%lu,\"paused\":%s,\"capabilities\":%s}",
                             (unsigned)NITRO_LIVESYNC_PROTOCOL_VERSION, (unsigned)sPort,
                             (unsigned long)__atomic_load_n(&sGameFrame, __ATOMIC_RELAXED),
                             sPaused ? "true" : "false", capsJson);
            cl->needHello = 0;
            if (tb_ws_send_frame(cl->fd, 0x1u, sTxBuf, (size_t)n) != 0) {
                tb_close_client(i);
                continue;
            }
        }
        if (!cl->subscribed || cl->lastEvtSeq >= curSeq) continue;

        /* Catch up at most TB_EVENT_RING_CAP events */
        uint32_t start = cl->lastEvtSeq + 1u;
        if (curSeq > TB_EVENT_RING_CAP && start < curSeq - TB_EVENT_RING_CAP + 1u) {
            start = curSeq - TB_EVENT_RING_CAP + 1u;
        }
        while (start <= curSeq && cl->fd >= 0) {
            TbEventEntry copy;
            int found = 0;
            LightLock_Lock(&sLock);
            {
                TbEventEntry *e = &sEvents[(start - 1u) % TB_EVENT_RING_CAP];
                if (e->seq == start) {
                    copy = *e;
                    found = 1;
                }
            }
            LightLock_Unlock(&sLock);
            if (found) {
                int n = snprintf(sTxBuf, sizeof(sTxBuf),
                                 "{\"type\":\"event\",\"seq\":%lu,\"frame\":%lu,\"event\":\"%s\",\"data\":%s}",
                                 (unsigned long)copy.seq, (unsigned long)copy.frame,
                                 copy.type, copy.data[0] ? copy.data : "{}");
                if (n > 0) {
                    if ((size_t)n >= sizeof(sTxBuf)) n = (int)sizeof(sTxBuf) - 1;
                    if (tb_ws_send_frame(cl->fd, 0x1u, sTxBuf, (size_t)n) != 0) {
                        tb_close_client(i);
                        break;
                    }
                }
            }
            cl->lastEvtSeq = start;
            start++;
        }
    }
}

/* ==========================================================================
 * HTTP Connection Handling (Upgrade /ws/debug + REST /api/v1/debug/...)
 * ========================================================================== */

static void tb_serve_screenshot_raw(int fd)
{
    char path[320];
    uint32_t frame = __atomic_load_n(&sGameFrame, __ATOMIC_RELAXED);
    FILE *f;
    long sz;
    uint8_t *buf;

    snprintf(path, sizeof(path), "%s/.tb_live_shot.raw", sRuntimeDir);
    if (!NitroPort_ComposeSaveShot(path, frame)) {
        tb_http_send(fd, "503 Service Unavailable", "text/plain", "capture failed\n", 15);
        return;
    }
    f = fopen(path, "rb");
    if (f == NULL) {
        tb_http_send(fd, "500 Internal Server Error", "text/plain", "shot open failed\n", 17);
        return;
    }
    fseek(f, 0, SEEK_END);
    sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (sz <= 0 || sz > 512 * 1024) {
        fclose(f);
        tb_http_send(fd, "500 Internal Server Error", "text/plain", "bad shot size\n", 14);
        return;
    }
    buf = (uint8_t *)malloc((size_t)sz);
    if (buf == NULL) {
        fclose(f);
        tb_http_send(fd, "500 Internal Server Error", "text/plain", "oom\n", 4);
        return;
    }
    if (fread(buf, 1, (size_t)sz, f) == (size_t)sz) {
        tb_http_send(fd, "200 OK", "application/octet-stream", buf, (size_t)sz);
    } else {
        tb_http_send(fd, "500 Internal Server Error", "text/plain", "read error\n", 11);
    }
    free(buf);
    fclose(f);
}

static void tb_handle_http(int fd)
{
    static char req[NITRO_TESTBED_MAX_REQ_BYTES + 2048];
    size_t have = 0;
    const char *headEnd = NULL;
    u64 deadline = osGetTime() + 1500;
    char method[12] = "", path[128] = "";

    while (have + 1 < sizeof(req)) {
        ssize_t n = recv(fd, req + have, sizeof(req) - 1 - have, 0);
        if (n > 0) {
            have += (size_t)n;
            req[have] = '\0';
            headEnd = strstr(req, "\r\n\r\n");
            if (headEnd != NULL) break;
        } else if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
            struct pollfd pfd = { fd, POLLIN, 0 };
            if (osGetTime() >= deadline) break;
            poll(&pfd, 1, 10);
        } else {
            break;
        }
    }
    if (headEnd == NULL) {
        closesocket(fd);
        return;
    }
    if (sscanf(req, "%11s %127s", method, path) != 2) {
        tb_http_send(fd, "400 Bad Request", "text/plain", "bad request\n", 12);
        closesocket(fd);
        return;
    }
    /* Strip query string for path matching */
    {
        char *q = strchr(path, '?');
        if (q) *q = '\0';
    }

    if (strcmp(method, "GET") == 0 && (strcmp(path, "/ws/debug") == 0 || strcmp(path, "/ws") == 0)) {
        char wsKey[128], accept[32], resp[256];
        int slot = -1, i;
        if (!tb_http_header_value(req, "Sec-WebSocket-Key", wsKey, sizeof(wsKey)) ||
            NitroLiveSync_WsAcceptKey(wsKey, accept) != 0) {
            tb_http_send(fd, "400 Bad Request", "text/plain", "missing Sec-WebSocket-Key\n", 26);
            closesocket(fd);
            return;
        }
        for (i = 0; i < TB_MAX_WS_CLIENTS; i++) {
            if (sClients[i].fd < 0) { slot = i; break; }
        }
        if (slot < 0) {
            tb_close_client(0);
            slot = 0;
        }
        int rlen = snprintf(resp, sizeof(resp),
                            "HTTP/1.1 101 Switching Protocols\r\n"
                            "Upgrade: websocket\r\n"
                            "Connection: Upgrade\r\n"
                            "Sec-WebSocket-Accept: %s\r\n\r\n",
                            accept);
        if (tb_send_all(fd, resp, (size_t)rlen) != 0) {
            closesocket(fd);
            return;
        }
        sClients[slot].fd = fd;
        sClients[slot].rxLen = 0;
        sClients[slot].needHello = 1;
        sClients[slot].subscribed = 1;
        LightLock_Lock(&sLock);
        sClients[slot].lastEvtSeq = sEventSeq;
        LightLock_Unlock(&sLock);
        return; /* keep fd open */
    }

    if (strcmp(method, "GET") == 0 &&
        (strcmp(path, "/api/v1/debug/health") == 0 || strcmp(path, "/api/v1/health") == 0)) {
        char capsJson[384];
        char body[768];
        NitroLiveSync_FormatCapabilitiesJson(capsJson, sizeof(capsJson), NITRO_LS_CAPS_TESTBED_3DS);
        int n = snprintf(body, sizeof(body),
                         "{\"ok\":true,\"platform\":\"3ds\",\"protocol\":%u,\"port\":%u,"
                         "\"frame\":%lu,\"paused\":%s,\"fast_forward\":%d,\"handler_ready\":%s,"
                         "\"capabilities\":%s}",
                         (unsigned)NITRO_LIVESYNC_PROTOCOL_VERSION, (unsigned)sPort,
                         (unsigned long)__atomic_load_n(&sGameFrame, __ATOMIC_RELAXED),
                         sPaused ? "true" : "false", sSpeedOverride,
                         sHandler != NULL ? "true" : "false", capsJson);
        tb_http_send(fd, "200 OK", "application/json", body, (size_t)n);
        closesocket(fd);
        return;
    }

    if (strcmp(method, "GET") == 0 && strcmp(path, "/api/v1/debug/state") == 0) {
        static char resp[NITRO_TESTBED_MAX_RESP_BYTES];
        int rc = tb_handle_rpc("state", "{}", resp, sizeof(resp));
        if (rc == 0) {
            tb_http_send(fd, "200 OK", "application/json", resp, strlen(resp));
        } else {
            char err[256];
            int n = snprintf(err, sizeof(err), "{\"ok\":false,\"error\":\"%s\"}", resp);
            tb_http_send(fd, "503 Service Unavailable", "application/json", err, (size_t)n);
        }
        closesocket(fd);
        return;
    }

    if (strcmp(method, "GET") == 0 && strcmp(path, "/api/v1/debug/screenshot.raw") == 0) {
        tb_serve_screenshot_raw(fd);
        closesocket(fd);
        return;
    }

    if (strcmp(method, "POST") == 0 && strcmp(path, "/api/v1/debug/rpc") == 0) {
        char clBuf[32];
        size_t hdrBytes = (size_t)((headEnd + 4) - req);
        size_t contentLen = 0;
        if (tb_http_header_value(req, "Content-Length", clBuf, sizeof(clBuf))) {
            contentLen = (size_t)strtoul(clBuf, NULL, 10);
        }
        if (contentLen >= NITRO_TESTBED_MAX_REQ_BYTES) {
            tb_http_send(fd, "413 Payload Too Large", "application/json", "{\"ok\":false,\"error\":\"body too large\"}", 37);
            closesocket(fd);
            return;
        }
        while (have < hdrBytes + contentLen && have + 1 < sizeof(req)) {
            ssize_t n = recv(fd, req + have, (hdrBytes + contentLen) - have, 0);
            if (n > 0) {
                have += (size_t)n;
                req[have] = '\0';
            } else if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
                struct pollfd pfd = { fd, POLLIN, 0 };
                if (osGetTime() >= deadline) break;
                poll(&pfd, 1, 10);
            } else {
                break;
            }
        }
        {
            const char *body = req + hdrBytes;
            static char paramsBuf[NITRO_TESTBED_MAX_REQ_BYTES];
            static char resBuf[NITRO_TESTBED_MAX_RESP_BYTES];
            char rpcMethod[64] = "";
            int rc;
            if (!NitroTestbed_JsonGetStr(body, "method", rpcMethod, sizeof(rpcMethod))) {
                tb_http_send(fd, "400 Bad Request", "application/json", "{\"ok\":false,\"error\":\"missing method\"}", 37);
                closesocket(fd);
                return;
            }
            if (!NitroTestbed_JsonGetSub(body, "params", paramsBuf, sizeof(paramsBuf))) {
                strcpy(paramsBuf, "{}");
            }
            resBuf[0] = '\0';
            rc = tb_handle_rpc(rpcMethod, paramsBuf, resBuf, sizeof(resBuf));
            if (rc == 0) {
                int n = snprintf(sTxBuf, sizeof(sTxBuf), "{\"ok\":true,\"result\":%s}",
                                 resBuf[0] ? resBuf : "{}");
                tb_http_send(fd, "200 OK", "application/json", sTxBuf, (size_t)n);
            } else {
                int n = snprintf(sTxBuf, sizeof(sTxBuf), "{\"ok\":false,\"error\":\"%s\"}",
                                 resBuf[0] ? resBuf : "command failed");
                tb_http_send(fd, "400 Bad Request", "application/json", sTxBuf, (size_t)n);
            }
        }
        closesocket(fd);
        return;
    }

    tb_http_send(fd, "404 Not Found", "application/json", "{\"ok\":false,\"error\":\"not found\"}", 32);
    closesocket(fd);
}

/* ==========================================================================
 * Server Thread
 * ========================================================================== */

static void tb_write_ready_file(void)
{
    char path[320];
    FILE *f;
    snprintf(path, sizeof(path), "%s/testbed_ready.json", sRuntimeDir);
    f = fopen(path, "wb");
    if (f != NULL) {
        char capsJson[384];
        NitroLiveSync_FormatCapabilitiesJson(capsJson, sizeof(capsJson), NITRO_LS_CAPS_TESTBED_3DS);
        fprintf(f, "{\"ready\":true,\"platform\":\"3ds\",\"bind\":\"%s\",\"port\":%u,"
                   "\"protocol\":%u,\"capabilities\":%s}\n",
                sBindAddr, (unsigned)sPort, (unsigned)NITRO_LIVESYNC_PROTOCOL_VERSION, capsJson);
        fclose(f);
    }
}

static void tb_server_thread(void *arg)
{
    extern void NitroPort_CrashHandlerHere(void);
    int i;
    (void)arg;
    NitroPort_CrashHandlerHere();

    while (!sQuit) {
        if (sListenFd < 0) {
            struct sockaddr_in addr;
            int yes = 1;
            if (!NitroPort_SocEnsureReady()) {
                LightEvent_WaitTimeout(&sWake, 100 * 1000000LL);
                continue;
            }
            sListenFd = socket(AF_INET, SOCK_STREAM, 0);
            if (sListenFd < 0) {
                LightEvent_WaitTimeout(&sWake, 250 * 1000000LL);
                continue;
            }
            setsockopt(sListenFd, SOL_SOCKET, SO_REUSEADDR, &yes, sizeof(yes));
            tb_set_nonblocking(sListenFd);
            memset(&addr, 0, sizeof(addr));
            addr.sin_family = AF_INET;
            addr.sin_port = htons(sPort);
            if (strcmp(sBindAddr, "0.0.0.0") == 0) {
                addr.sin_addr.s_addr = htonl(INADDR_ANY);
            } else {
                addr.sin_addr.s_addr = inet_addr(sBindAddr);
            }
            if (bind(sListenFd, (struct sockaddr *)&addr, sizeof(addr)) != 0 ||
                listen(sListenFd, 4) != 0) {
                NitroPort_Log("[testbed] bind(%s:%u) failed errno=%d", sBindAddr, (unsigned)sPort, errno);
                closesocket(sListenFd);
                sListenFd = -1;
                LightEvent_WaitTimeout(&sWake, 500 * 1000000LL);
                continue;
            }
            NitroPort_Log("[testbed] debug WS/HTTP server listening on http://%s:%u (ws://%s:%u/ws/debug)",
                          sBindAddr, (unsigned)sPort, sBindAddr, (unsigned)sPort);
            tb_write_ready_file();
        }

        {
            struct pollfd fds[1 + TB_MAX_WS_CLIENTS];
            int idxClient[TB_MAX_WS_CLIENTS];
            nfds_t nfds = 0;

            fds[nfds].fd = sListenFd;
            fds[nfds].events = POLLIN;
            fds[nfds].revents = 0;
            nfds++;

            for (i = 0; i < TB_MAX_WS_CLIENTS; i++) {
                idxClient[i] = -1;
                if (sClients[i].fd >= 0) {
                    fds[nfds].fd = sClients[i].fd;
                    fds[nfds].events = POLLIN;
                    fds[nfds].revents = 0;
                    idxClient[i] = (int)nfds++;
                }
            }

            if (poll(fds, nfds, 0) > 0) {
                if (fds[0].revents & POLLIN) {
                    struct sockaddr_in peer;
                    socklen_t plen = sizeof(peer);
                    int cfd = accept(sListenFd, (struct sockaddr *)&peer, &plen);
                    if (cfd >= 0) {
                        int nodelay = 1;
                        setsockopt(cfd, IPPROTO_TCP, TCP_NODELAY, &nodelay, sizeof(nodelay));
                        tb_set_nonblocking(cfd);
                        tb_handle_http(cfd);
                    }
                }
                for (i = 0; i < TB_MAX_WS_CLIENTS; i++) {
                    if (idxClient[i] >= 0 && (fds[idxClient[i]].revents & (POLLIN | POLLERR | POLLHUP))) {
                        tb_ws_poll_rx(i);
                    }
                }
            }
            tb_ws_pump_events();
            LightEvent_WaitTimeout(&sWake, 4 * 1000000LL);
        }
    }

    for (i = 0; i < TB_MAX_WS_CLIENTS; i++) {
        tb_close_client(i);
    }
    if (sListenFd >= 0) {
        closesocket(sListenFd);
        sListenFd = -1;
    }
    sThreadRunning = 0;
}

/* ==========================================================================
 * Public Lifecycle & GameThread Hooks
 * ========================================================================== */

void NitroPort_TestbedInit(const char *runtimeDir)
{
    char cfgPath[320], line[128];
    FILE *f;
    int i;

    if (sInited) return;
    LightLock_Init(&sLock);
    LightEvent_Init(&sWake, RESET_ONESHOT);
    LightEvent_Init(&sRpcDone, RESET_ONESHOT);
    for (i = 0; i < TB_MAX_WS_CLIENTS; i++) {
        sClients[i].fd = -1;
    }
    sInited = 1;

    if (runtimeDir == NULL || runtimeDir[0] == '\0') return;
    snprintf(sRuntimeDir, sizeof(sRuntimeDir), "%s", runtimeDir);
    snprintf(cfgPath, sizeof(cfgPath), "%s/testbed.txt", sRuntimeDir);
    f = fopen(cfgPath, "r");
    if (f == NULL) {
        return; /* Not a live testbed session; zero overhead */
    }
    while (fgets(line, sizeof(line), f) != NULL) {
        char key[32], val[64];
        if (sscanf(line, " %31[^= \t] = %63s", key, val) == 2) {
            if (strcmp(key, "port") == 0) {
                int p = atoi(val);
                if (p >= 1024 && p <= 65535) sPort = (uint16_t)p;
            } else if (strcmp(key, "bind") == 0) {
                snprintf(sBindAddr, sizeof(sBindAddr), "%s", val);
            } else if (strcmp(key, "paused") == 0) {
                sPaused = atoi(val) != 0 ? 1 : 0;
            } else if (strcmp(key, "fast_forward") == 0) {
                sSpeedOverride = atoi(val) != 0 ? 1 : 0;
            }
        }
    }
    fclose(f);

    sActive = 1;
    sQuit = 0;
    sThread = threadCreate(tb_server_thread, NULL, 32 * 1024, 0x32, 0, false);
    if (sThread != NULL) {
        sThreadRunning = 1;
    } else {
        NitroPort_Log("[testbed] failed to create testbed server thread");
        sActive = 0;
    }
}

void NitroPort_TestbedShutdown(void)
{
    if (!sInited || !sActive) return;
    sQuit = 1;
    sPaused = 0;
    LightEvent_Signal(&sWake);
    LightEvent_Signal(&sRpcDone);
    if (sThread != NULL) {
        threadJoin(sThread, 2000000000LL);
        threadFree(sThread);
        sThread = NULL;
    }
    sActive = 0;
}

int NitroPort_TestbedIsActive(void)
{
    return sActive;
}

uint16_t NitroPort_TestbedGetPort(void)
{
    return sActive ? sPort : 0;
}

void NitroPort_TestbedSetHandler(NitroTestbedCmdHandler handler)
{
    if (!sInited) return;
    LightLock_Lock(&sLock);
    sHandler = handler;
    LightLock_Unlock(&sLock);
}

void NitroPort_TestbedPollGame(void)
{
    if (!sActive) return;
    if (__atomic_load_n(&sRpcState, __ATOMIC_ACQUIRE) != 1) return;

    LightLock_Lock(&sLock);
    NitroTestbedCmdHandler fn = sHandler;
    LightLock_Unlock(&sLock);

    if (fn != NULL) {
        sRpcRc = fn(sRpcMethod, sRpcParams, sRpcResp, sizeof(sRpcResp));
    } else {
        snprintf(sRpcResp, sizeof(sRpcResp), "no game handler");
        sRpcRc = -1;
    }
    __atomic_store_n(&sRpcState, 2, __ATOMIC_RELEASE);
    LightEvent_Signal(&sRpcDone);
}

void NitroPort_TestbedEmitEvent(const char *eventType, const char *dataJson)
{
    uint32_t seq;
    TbEventEntry *e;

    if (!sActive || eventType == NULL) return;
    LightLock_Lock(&sLock);
    seq = ++sEventSeq;
    e = &sEvents[(seq - 1u) % TB_EVENT_RING_CAP];
    e->seq = seq;
    e->frame = __atomic_load_n(&sGameFrame, __ATOMIC_RELAXED);
    snprintf(e->type, sizeof(e->type), "%s", eventType);
    snprintf(e->data, sizeof(e->data), "%s", (dataJson && dataJson[0]) ? dataJson : "{}");
    LightLock_Unlock(&sLock);
    LightEvent_Signal(&sWake);
}

int NitroPort_TestbedApplyInput(uint16_t *outDsButtons, uint8_t *outTouch,
                                uint8_t *outTx, uint8_t *outTy, int *outZl)
{
    int owned = 0;
    if (!sActive) return 0;

    LightLock_Lock(&sLock);
    if (sInputCount > 0) {
        TbInputStep *st = &sInputQueue[sInputHead];
        *outDsButtons = st->buttons;
        *outTouch = st->touch;
        *outTx = st->tx;
        *outTy = st->ty;
        *outZl = (st->zl >= 0) ? (int)st->zl : (sSpeedOverride == 1 ? 1 : 0);
        owned = 1;
        if (sInputStepLeft > 0) sInputStepLeft--;
        if (sInputStepLeft == 0) {
            sInputHead = (sInputHead + 1u) % TB_INPUT_QUEUE_CAP;
            sInputCount--;
            sInputStepLeft = (sInputCount > 0) ? sInputQueue[sInputHead].frames : 0;
            if (sInputCount == 0) {
                LightLock_Unlock(&sLock);
                NitroPort_TestbedEmitEvent("input_done", "{\"queue_empty\":true}");
                return owned;
            }
        }
    } else if (sHoldActive) {
        *outDsButtons = sHoldButtons;
        *outTouch = sHoldTouch;
        *outTx = sHoldTx;
        *outTy = sHoldTy;
        *outZl = (sSpeedOverride == 1) ? 1 : 0;
        owned = 1;
    } else if (sSpeedOverride >= 0) {
        *outDsButtons = 0;
        *outTouch = 0;
        *outTx = 0;
        *outTy = 0;
        *outZl = (sSpeedOverride == 1) ? 1 : 0;
        owned = 1;
    }
    LightLock_Unlock(&sLock);
    return owned;
}

void NitroPort_TestbedWaitFrameGate(void)
{
    if (!sActive) return;
    NitroPort_TestbedPollGame();
    while (!sQuit && __atomic_load_n(&sPaused, __ATOMIC_ACQUIRE)) {
        uint32_t budget = __atomic_load_n(&sStepBudget, __ATOMIC_ACQUIRE);
        if (budget > 0) {
            __atomic_sub_fetch(&sStepBudget, 1u, __ATOMIC_ACQ_REL);
            break;
        }
        NitroPort_TestbedPollGame();
        svcSleepThread(5 * 1000000LL);
    }
}

int NitroPort_TestbedGetSpeedOverride(void)
{
    return sActive ? sSpeedOverride : -1;
}

int NitroPort_TestbedIsPaused(void)
{
    return sActive ? (int)__atomic_load_n(&sPaused, __ATOMIC_RELAXED) : 0;
}

uint32_t NitroPort_TestbedGetGameFrame(void)
{
    return __atomic_load_n(&sGameFrame, __ATOMIC_RELAXED);
}

void NitroPort_TestbedSetGameFrame(uint32_t frame)
{
    __atomic_store_n(&sGameFrame, frame, __ATOMIC_RELAXED);
}

void NitroPort_TestbedSetClockOverride(int enabled, long long unixSec)
{
    if (!sInited) return;
    LightLock_Lock(&sLock);
    sClockOverrideOn = enabled ? 1 : 0;
    sClockOverrideBase = unixSec;
    sClockOverrideStartFrame = __atomic_load_n(&sGameFrame, __ATOMIC_RELAXED);
    LightLock_Unlock(&sLock);
}

int NitroPort_TestbedGetClockOverride(long long *outUnixSec)
{
    int on;
    long long base;
    uint32_t startF, curF;
    if (!sActive || outUnixSec == NULL) return 0;
    LightLock_Lock(&sLock);
    on = sClockOverrideOn;
    base = sClockOverrideBase;
    startF = sClockOverrideStartFrame;
    LightLock_Unlock(&sLock);
    if (!on) return 0;
    curF = __atomic_load_n(&sGameFrame, __ATOMIC_RELAXED);
    *outUnixSec = base + (long long)((curF >= startF ? curF - startF : 0u) / 60u);
    return 1;
}

void NitroPort_TestbedOnBattleMoveStart(uint16_t moveId, uint8_t attackerPos,
                                        uint8_t targetPos, uint8_t variant)
{
    char data[160];
    if (!sActive) return;
    snprintf(data, sizeof(data),
             "{\"move_id\":%u,\"attacker_pos\":%u,\"target_pos\":%u,\"variant\":%u}",
             (unsigned)moveId, (unsigned)attackerPos, (unsigned)targetPos, (unsigned)variant);
    NitroPort_TestbedEmitEvent("battle_move_start", data);
    LightLock_Lock(&sLock);
    if (sAnimCapArmed) {
        sAnimCapActive = 1;
        sAnimCapCount = 0;
        sAnimCapTick = 0;
    }
    LightLock_Unlock(&sLock);
}

void NitroPort_TestbedOnBattleMoveEnd(void)
{
    uint32_t captured = 0;
    int wasActive = 0;
    if (!sActive) return;
    LightLock_Lock(&sLock);
    wasActive = sAnimCapActive;
    captured = sAnimCapCount;
    sAnimCapActive = 0;
    sAnimCapArmed = 0;
    LightLock_Unlock(&sLock);
    if (wasActive) {
        char data[128];
        snprintf(data, sizeof(data), "{\"captured_frames\":%lu,\"prefix\":\"%s\"}",
                 (unsigned long)captured, sAnimCapPrefix);
        NitroPort_TestbedEmitEvent("anim_capture_done", data);
    }
    NitroPort_TestbedEmitEvent("battle_move_end", "{}");
}

void NitroPort_TestbedMaybeCaptureAnimFrame(void)
{
    char path[320];
    uint32_t idx = 0;
    int doCap = 0;

    if (!sActive) return;
    LightLock_Lock(&sLock);
    if (sAnimCapActive && sAnimCapCount < sAnimCapMax) {
        if ((sAnimCapTick % sAnimCapEvery) == 0u) {
            idx = sAnimCapCount++;
            snprintf(path, sizeof(path), "%s/tb_%s_%03lu.raw",
                     sRuntimeDir, sAnimCapPrefix, (unsigned long)idx);
            doCap = 1;
        }
        sAnimCapTick++;
    }
    LightLock_Unlock(&sLock);

    if (doCap) {
        NitroPort_ComposeSaveShot(path, __atomic_load_n(&sGameFrame, __ATOMIC_RELAXED));
    }
}

#endif /* PORT_DEBUG */
