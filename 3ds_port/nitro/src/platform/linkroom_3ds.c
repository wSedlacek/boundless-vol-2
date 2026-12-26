/*
 * 3DS Internet Room Relay WebSocket client (wss:// via 3ds-mbedtls TLS 1.2 + SNI,
 * and ws:// via plain non-blocking TCP).
 *
 * Runs on its own Core-0 thread sharing soc:U via NitroPort_SocEnsureReady().
 * Strictly non-blocking (O_NONBLOCK + poll(0) + svcSleepThread) so the single
 * shared soc:U IPC handle is never stalled.
 */
#include <3ds.h>
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netdb.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <unistd.h>

#include <mbedtls/ctr_drbg.h>
#include <mbedtls/entropy.h>
#include <mbedtls/ssl.h>
#include <mbedtls/x509_crt.h>

#include <nitro_port_linkroom.h>
#include <nitro_port_livesync.h>
#include <nitro_port_online.h>

/* Shared helpers from net_3ds.c / port_options.c */
int NitroPort_SocEnsureReady(void);
void NitroPort_Log(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
const char *NitroPort_LinkRelayUrl(void);

#define LR_THREAD_STACK     (48 * 1024)
#define LR_THREAD_PRIO      0x32
#define LR_POS_RECONCILE_NS (200LL * 1000LL * 1000LL) /* 5 Hz steady-state reconciliation; transitions are immediate */
#define LR_PING_INTERVAL_NS (20LL * 1000LL * 1000LL * 1000LL)
#define LR_RECV_BUF_CAP     8192
#define LR_TX_COALESCE_CAP  2048
#define LR_OUT_QUEUE_CAP    8

typedef struct LrDirectOut {
    uint8_t used;
    uint8_t toPeer;
    char kind[32];
    char payload[512];
} LrDirectOut;

typedef struct LrTransport {
    int fd;
    int isTls;
    int tlsReady;
    mbedtls_ssl_context ssl;
    mbedtls_ssl_config conf;
    mbedtls_entropy_context entropy;
    mbedtls_ctr_drbg_context drbg;
} LrTransport;

static LightLock sLock;
static int sLockInit;
static LightEvent sWake;
static Thread sThread;
static int sThreadStarted;
static volatile int sQuit;
static volatile int sSuspended;

/* Command state guarded by sLock */
enum {
    LR_CMD_NONE = 0,
    LR_CMD_HOST = 1,
    LR_CMD_JOIN = 2,
    LR_CMD_LEAVE = 3
};
static int sPendingCmd;
static char sPendingCode[NITRO_LINKROOM_CODE_MAX];

/* Live room state guarded by sLock */
static char sRelayUrl[NITRO_LINKROOM_URL_MAX];
static uint8_t sState = NITRO_LINKROOM_OFF;
static uint8_t sMyPeerId;
static char sRoomCode[NITRO_LINKROOM_CODE_MAX];
static char sErrorMsg[48];
static NitroLinkRoomPeer sPeers[NITRO_LINKROOM_MAX_PEERS];
static NitroLinkRoomLocalState sLocal;
static uint8_t sLocalDirty;
static uint8_t sLocalUrgent;
static uint8_t sMetaDirty;
static LrDirectOut sDirectOut[LR_OUT_QUEUE_CAP];
static NitroLinkRoomDirectCb sDirectCb;
static void *sDirectCtx;

/* Pure-binary TX ring (WM control, WM MP, IRC) & RX rings guarded by sLock */
#define LR_BIN_TX_CAP   24
#define LR_BIN_TX_MAX   528
#define LR_WM_EV_RX_CAP 16
#define LR_WM_MP_RX_CAP 16
#define LR_WM_MP_MAX    512
static uint8_t sBinTxBuf[LR_BIN_TX_CAP][LR_BIN_TX_MAX];
static uint16_t sBinTxLen[LR_BIN_TX_CAP];
static uint8_t sBinTxHead, sBinTxCount;

static NitroLinkRoomWmEvent sWmEvRx[LR_WM_EV_RX_CAP];
static uint8_t sWmEvRxHead, sWmEvRxCount;

typedef struct LrWmMpRx {
    uint8_t fromPeer;
    uint8_t aid;
    uint16_t port;
    uint16_t seq;
    uint16_t len;
    uint8_t data[LR_WM_MP_MAX];
} LrWmMpRx;
static LrWmMpRx sWmMpRx[LR_WM_MP_RX_CAP];
static uint8_t sWmMpRxHead, sWmMpRxCount;

/* DS Infrared (lib/irc) binary frame RX ring guarded by sLock */
#define LR_IRC_RX_CAP 16
#define LR_IRC_FRAME_MAX 200
static uint8_t sIrcRxBuf[LR_IRC_RX_CAP][LR_IRC_FRAME_MAX];
static uint16_t sIrcRxLen[LR_IRC_RX_CAP];
static uint8_t sIrcRxHead, sIrcRxCount;

static void ensure_lock(void)
{
    if (!sLockInit) {
        LightLock_Init(&sLock);
        LightEvent_Init(&sWake, RESET_ONESHOT);
        sLockInit = 1;
    }
}

static uint64_t now_ns(void)
{
    return (uint64_t)osGetTime() * 1000000ULL;
}

static void set_error_locked(const char *msg)
{
    sState = NITRO_LINKROOM_ERROR;
    snprintf(sErrorMsg, sizeof(sErrorMsg), "%s", msg != NULL ? msg : "Error");
}

static int set_nonblock(int fd)
{
    int flags = fcntl(fd, F_GETFL, 0);
    if (flags < 0) return -1;
    return fcntl(fd, F_SETFL, flags | O_NONBLOCK);
}

/* ----------------------------------------------------- mbedTLS BIO hooks */

static int lr_bio_send(void *ctx, const unsigned char *buf, size_t len)
{
    int fd = *(const int *)ctx;
    int r = (int)send(fd, buf, len, 0);
    if (r < 0) {
        int err = errno;
        if (err == EAGAIN || err == EWOULDBLOCK) {
            return MBEDTLS_ERR_SSL_WANT_WRITE;
        }
        return -1;
    }
    return r;
}

static int lr_bio_recv(void *ctx, unsigned char *buf, size_t len)
{
    int fd = *(const int *)ctx;
    int r = (int)recv(fd, buf, len, 0);
    if (r < 0) {
        int err = errno;
        if (err == EAGAIN || err == EWOULDBLOCK) {
            return MBEDTLS_ERR_SSL_WANT_READ;
        }
        return -1;
    }
    if (r == 0) {
        return MBEDTLS_ERR_SSL_PEER_CLOSE_NOTIFY;
    }
    return r;
}

static void lr_transport_close(LrTransport *t)
{
    if (t == NULL) return;
    if (t->tlsReady) {
        mbedtls_ssl_close_notify(&t->ssl);
        mbedtls_ssl_free(&t->ssl);
        mbedtls_ssl_config_free(&t->conf);
        mbedtls_ctr_drbg_free(&t->drbg);
        mbedtls_entropy_free(&t->entropy);
        t->tlsReady = 0;
    }
    if (t->fd >= 0) {
        shutdown(t->fd, SHUT_WR);
        svcSleepThread(2000000LL);
        closesocket(t->fd);
        t->fd = -1;
    }
}

/* DNS cache (5-min TTL) + TLS 1.2 session cache + persistent HTTP/1.1 Keep-Alive */
#define LR_DNS_CACHE_CAP 4
#define LR_DNS_TTL_NS    (300ULL * 1000000000ULL)
#define LR_HTTP_KEEPALIVE_IDLE_NS (45ULL * 1000000000ULL)
#define LR_CLOUD_PING_INTERVAL_NS (25ULL * 1000000000ULL)

typedef struct LrDnsEntry {
    char host[96];
    struct in_addr ip;
    uint64_t expiresNs;
} LrDnsEntry;

static LightLock sDnsLock;
static int sDnsLockInit;
static LrDnsEntry sDnsCache[LR_DNS_CACHE_CAP];

static LightLock sTlsSessLock;
static int sTlsSessLockInit;
static int sTlsSessValid;
static char sTlsSessHost[96];
static mbedtls_ssl_session sTlsSess;

static LightLock sHttpLock;
static int sHttpLockInit;
static LrTransport sHttpTr;
static int sHttpTrOpen;
static char sHttpTrHost[96];
static uint16_t sHttpTrPort;
static int sHttpTrIsTls;
static uint64_t sHttpTrLastUsedNs;

static void ensure_aux_locks(void)
{
    if (!sDnsLockInit) {
        LightLock_Init(&sDnsLock);
        sDnsLockInit = 1;
    }
    if (!sTlsSessLockInit) {
        LightLock_Init(&sTlsSessLock);
        mbedtls_ssl_session_init(&sTlsSess);
        sTlsSessLockInit = 1;
    }
    if (!sHttpLockInit) {
        LightLock_Init(&sHttpLock);
        sHttpTr.fd = -1;
        sHttpLockInit = 1;
    }
}

static int lr_resolve_host(const char *host, struct in_addr *outIp)
{
    uint64_t now;
    int i, emptySlot = 0;
    struct hostent *he;

    if (host == NULL || !host[0] || outIp == NULL) return -1;
    if (inet_aton(host, outIp) != 0) {
        return 0;
    }
    ensure_aux_locks();
    now = now_ns();
    LightLock_Lock(&sDnsLock);
    for (i = 0; i < LR_DNS_CACHE_CAP; i++) {
        if (sDnsCache[i].host[0] && strcmp(sDnsCache[i].host, host) == 0 && now < sDnsCache[i].expiresNs) {
            *outIp = sDnsCache[i].ip;
            LightLock_Unlock(&sDnsLock);
            return 0;
        }
    }
    LightLock_Unlock(&sDnsLock);

    he = gethostbyname(host);
    if (he == NULL || he->h_addr_list == NULL || he->h_addr_list[0] == NULL) {
        NitroPort_Log("[linkroom] DNS lookup failed for %s", host);
        return -1;
    }
    memcpy(outIp, he->h_addr_list[0], sizeof(*outIp));

    LightLock_Lock(&sDnsLock);
    for (i = 0; i < LR_DNS_CACHE_CAP; i++) {
        if (!sDnsCache[i].host[0] || strcmp(sDnsCache[i].host, host) == 0 || now >= sDnsCache[i].expiresNs) {
            emptySlot = i;
            break;
        }
    }
    snprintf(sDnsCache[emptySlot].host, sizeof(sDnsCache[emptySlot].host), "%s", host);
    sDnsCache[emptySlot].ip = *outIp;
    sDnsCache[emptySlot].expiresNs = now + LR_DNS_TTL_NS;
    LightLock_Unlock(&sDnsLock);
    return 0;
}

static int lr_connect_tcp(const char *host, uint16_t port)
{
    struct sockaddr_in addr;
    int fd;
    int one = 1;
    int r;
    uint64_t deadline;

    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons(port);

    if (lr_resolve_host(host, &addr.sin_addr) != 0) {
        return -1;
    }

    fd = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (fd < 0) {
        return -1;
    }
    setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
    set_nonblock(fd);

    r = connect(fd, (struct sockaddr *)&addr, sizeof(addr));
    if (r == 0) {
        return fd;
    }
    if (errno != EINPROGRESS && errno != EALREADY && errno != EWOULDBLOCK && errno != EAGAIN) {
        NitroPort_Log("[linkroom] connect(%s:%u) failed immediately (errno %d)", host, (unsigned)port, errno);
        closesocket(fd);
        return -1;
    }

    /*
     * 3DS soc:U / libctru quirk (same as net_3ds.c): poll(POLLOUT)+SO_ERROR on a
     * non-blocking connecting socket reports refused immediately; retry connect()
     * until 0 or EISCONN instead.
     */
    deadline = now_ns() + 6000000000ULL;
    while (!sQuit && !sSuspended && now_ns() < deadline) {
        int e;
        svcSleepThread(5000000LL);
        r = connect(fd, (struct sockaddr *)&addr, sizeof(addr));
        e = (r < 0) ? errno : 0;
        if (r == 0 || e == EISCONN) {
            return fd;
        }
        if (e != EINPROGRESS && e != EALREADY && e != EAGAIN && e != EWOULDBLOCK) {
            NitroPort_Log("[linkroom] connect(%s:%u) failed (errno %d)", host, (unsigned)port, e);
            closesocket(fd);
            return -1;
        }
    }

    NitroPort_Log("[linkroom] connect(%s:%u) timed out", host, (unsigned)port);
    closesocket(fd);
    return -1;
}

static int lr_transport_connect(LrTransport *t, const NitroLinkRoomUrl *u)
{
    memset(t, 0, sizeof(*t));
    t->fd = -1;
    t->isTls = u->isTls;

    t->fd = lr_connect_tcp(u->host, u->port);
    if (t->fd < 0) {
        return -1;
    }

    if (!t->isTls) {
        return 0;
    }

    ensure_aux_locks();
    {
        static int sSslcReady;
        if (!sSslcReady) {
            if (R_SUCCEEDED(sslcInit(0))) {
                sSslcReady = 1;
            }
        }
    }
    mbedtls_ssl_init(&t->ssl);
    mbedtls_ssl_config_init(&t->conf);
    mbedtls_ctr_drbg_init(&t->drbg);
    mbedtls_entropy_init(&t->entropy);
    t->tlsReady = 1;

    if (mbedtls_ctr_drbg_seed(&t->drbg, mbedtls_entropy_func, &t->entropy,
                              (const unsigned char *)"pokebw-lr", 9) != 0) {
        lr_transport_close(t);
        return -1;
    }
    if (mbedtls_ssl_config_defaults(&t->conf, MBEDTLS_SSL_IS_CLIENT,
                                    MBEDTLS_SSL_TRANSPORT_STREAM,
                                    MBEDTLS_SSL_PRESET_DEFAULT) != 0) {
        lr_transport_close(t);
        return -1;
    }
    /* Full TLS 1.2 encryption + SNI; verify optional so Cloudflare CA rotations never brick 3DS. */
    mbedtls_ssl_conf_authmode(&t->conf, MBEDTLS_SSL_VERIFY_NONE);
    mbedtls_ssl_conf_rng(&t->conf, mbedtls_ctr_drbg_random, &t->drbg);

    if (mbedtls_ssl_setup(&t->ssl, &t->conf) != 0 ||
        mbedtls_ssl_set_hostname(&t->ssl, u->host) != 0) {
        lr_transport_close(t);
        return -1;
    }
    /* Fast 1-RTT TLS 1.2 session resumption when reconnecting to the same host */
    LightLock_Lock(&sTlsSessLock);
    if (sTlsSessValid && strcmp(sTlsSessHost, u->host) == 0) {
        mbedtls_ssl_set_session(&t->ssl, &sTlsSess);
    }
    LightLock_Unlock(&sTlsSessLock);

    mbedtls_ssl_set_bio(&t->ssl, &t->fd, lr_bio_send, lr_bio_recv, NULL);

    {
        uint64_t deadline = now_ns() + 10000000000ULL;
        while (!sQuit && !sSuspended && now_ns() < deadline) {
            int ret = mbedtls_ssl_handshake(&t->ssl);
            if (ret == 0) {
                LightLock_Lock(&sTlsSessLock);
                if (mbedtls_ssl_get_session(&t->ssl, &sTlsSess) == 0) {
                    snprintf(sTlsSessHost, sizeof(sTlsSessHost), "%s", u->host);
                    sTlsSessValid = 1;
                }
                LightLock_Unlock(&sTlsSessLock);
                return 0;
            }
            if (ret == MBEDTLS_ERR_SSL_WANT_READ || ret == MBEDTLS_ERR_SSL_WANT_WRITE) {
                svcSleepThread(2000000LL);
                continue;
            }
            NitroPort_Log("[linkroom] TLS handshake failed: -0x%04x", (unsigned)(-ret));
            lr_transport_close(t);
            return -1;
        }
    }

    lr_transport_close(t);
    return -1;
}

static int lr_send_all(LrTransport *t, const void *data, size_t len)
{
    const uint8_t *p = (const uint8_t *)data;
    size_t sent = 0;
    uint64_t deadline = now_ns() + 5000000000ULL;

    while (sent < len && !sQuit && !sSuspended && now_ns() < deadline) {
        int r;
        if (t->isTls) {
            r = mbedtls_ssl_write(&t->ssl, p + sent, len - sent);
            if (r == MBEDTLS_ERR_SSL_WANT_READ || r == MBEDTLS_ERR_SSL_WANT_WRITE) {
                svcSleepThread(2000000LL);
                continue;
            }
        } else {
            r = (int)send(t->fd, p + sent, len - sent, 0);
            if (r < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
                svcSleepThread(2000000LL);
                continue;
            }
        }
        if (r <= 0) {
            return -1;
        }
        sent += (size_t)r;
    }
    return sent == len ? 0 : -1;
}

/* Non-blocking single read: >0 bytes read, 0 = would block, -1 = closed/error. */
static int lr_recv_nb(LrTransport *t, void *buf, size_t cap)
{
    if (t->isTls) {
        int r = mbedtls_ssl_read(&t->ssl, (unsigned char *)buf, cap);
        if (r > 0) return r;
        if (r == MBEDTLS_ERR_SSL_WANT_READ || r == MBEDTLS_ERR_SSL_WANT_WRITE) return 0;
        return -1;
    } else {
        int r = (int)recv(t->fd, buf, cap, 0);
        if (r > 0) return r;
        if (r < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) return 0;
        return -1;
    }
}

static void lr_rand_bytes(uint8_t *out, size_t n)
{
    static uint32_t sPrng = 0x9E3779B9u;
    size_t i;
    sPrng ^= (uint32_t)svcGetSystemTick();
    for (i = 0; i < n; i++) {
        sPrng ^= sPrng << 13;
        sPrng ^= sPrng >> 17;
        sPrng ^= sPrng << 5;
        out[i] = (uint8_t)(sPrng & 0xFFu);
    }
}

/* ------------------------------------------- HTTP Header & WS Handshake */

static int lr_http_header_value(const char *headers, const char *name, char *out, size_t outCap)
{
    size_t nlen = strlen(name);
    const char *line = strstr(headers, "\r\n");

    if (out != NULL && outCap > 0) out[0] = '\0';
    while (line != NULL) {
        line += 2;
        if (*line == '\r' || *line == '\0') break;
        if (strncasecmp(line, name, nlen) == 0 && line[nlen] == ':') {
            const char *v = line + nlen + 1;
            const char *end;
            size_t len;
            while (*v == ' ' || *v == '\t') v++;
            end = strstr(v, "\r\n");
            len = end != NULL ? (size_t)(end - v) : strlen(v);
            while (len > 0 && (v[len - 1] == ' ' || v[len - 1] == '\t')) len--;
            if (out != NULL && outCap > 0) {
                if (len >= outCap) len = outCap - 1u;
                memcpy(out, v, len);
                out[len] = '\0';
            }
            return 1;
        }
        line = strstr(line, "\r\n");
    }
    return 0;
}

static int lr_ws_upgrade_handshake(LrTransport *tr, const char *host, const char *basePath,
                                   const char *pathAndQuery, uint8_t *rxBuf, size_t rxCap, size_t *outRxLen)
{
    uint8_t keyRaw[16];
    char wsKey[32];
    char expectedAccept[32];
    char gotAccept[64];
    char req[512];
    size_t rxLen = 0;
    uint64_t deadline;

    *outRxLen = 0;
    lr_rand_bytes(keyRaw, sizeof(keyRaw));
    if (NitroOnline_B64Encode(keyRaw, sizeof(keyRaw), wsKey, sizeof(wsKey)) == 0) {
        return -1;
    }
    if (NitroLiveSync_WsAcceptKey(wsKey, expectedAccept) != 0) {
        return -1;
    }
    snprintf(req, sizeof(req),
             "GET %s%s HTTP/1.1\r\n"
             "Host: %s\r\n"
             "User-Agent: pokebw-3ds/1.0\r\n"
             "Upgrade: websocket\r\n"
             "Connection: Upgrade\r\n"
             "Sec-WebSocket-Key: %s\r\n"
             "Sec-WebSocket-Version: 13\r\n\r\n",
             basePath != NULL ? basePath : "", pathAndQuery, host, wsKey);
    if (lr_send_all(tr, req, strlen(req)) != 0) {
        return -1;
    }

    deadline = now_ns() + 6000000000ULL;
    while (!sQuit && !sSuspended && now_ns() < deadline && rxLen + 1u < rxCap) {
        int r = lr_recv_nb(tr, rxBuf + rxLen, rxCap - 1u - rxLen);
        if (r > 0) {
            char *hdrEnd;
            rxLen += (size_t)r;
            rxBuf[rxLen] = '\0';
            hdrEnd = strstr((char *)rxBuf, "\r\n\r\n");
            if (hdrEnd != NULL) {
                size_t hdrBytes = (size_t)((uint8_t *)(hdrEnd + 4) - rxBuf);
                char saved = hdrEnd[2];
                int ok = 0;
                hdrEnd[2] = '\0';
                if (strstr((char *)rxBuf, " 101 ") != NULL &&
                    lr_http_header_value((char *)rxBuf, "Sec-WebSocket-Accept", gotAccept, sizeof(gotAccept)) &&
                    strcmp(gotAccept, expectedAccept) == 0) {
                    ok = 1;
                }
                hdrEnd[2] = saved;
                if (!ok) {
                    return -1;
                }
                rxLen -= hdrBytes;
                if (rxLen > 0) {
                    memmove(rxBuf, rxBuf + hdrBytes, rxLen);
                }
                *outRxLen = rxLen;
                return 0;
            }
        } else if (r == 0) {
            svcSleepThread(2000000LL);
        } else {
            return -1;
        }
    }
    return -1;
}

/* ------------------------------------------- WebSocket Upgrade + Session */

static int lr_send_ws_binary(LrTransport *tr, const uint8_t *data, size_t len)
{
    uint8_t frame[640];
    uint8_t mask[4];
    size_t flen;

    lr_rand_bytes(mask, 4);
    flen = NitroLinkRoom_BuildClientFrame(frame, sizeof(frame), 2u, data, len, mask);
    if (flen == 0) {
        return -1;
    }
    return lr_send_all(tr, frame, flen);
}

static int lr_send_ws_control(LrTransport *tr, uint8_t opcode, const uint8_t *pl, size_t len)
{
    uint8_t frame[160];
    uint8_t mask[4];
    size_t flen;

    if (len > 125u) len = 125u;
    lr_rand_bytes(mask, 4);
    flen = NitroLinkRoom_BuildClientFrame(frame, sizeof(frame), opcode, pl, len, mask);
    if (flen == 0) {
        return -1;
    }
    return lr_send_all(tr, frame, flen);
}

/* Appends a masked binary WS frame into the coalescing buffer; flushes early if full. */
static int lr_batch_push_bin(LrTransport *tr, uint8_t *batch, size_t *ioLen, size_t cap,
                             const uint8_t *payload, size_t plen)
{
    size_t need = (plen < 126u ? 6u : 8u) + plen;
    uint8_t mask[4];
    size_t flen;

    if (need > cap) {
        if (*ioLen > 0u) {
            if (lr_send_all(tr, batch, *ioLen) != 0) return -1;
            *ioLen = 0u;
        }
        return lr_send_ws_binary(tr, payload, plen);
    }
    if (*ioLen + need > cap) {
        if (lr_send_all(tr, batch, *ioLen) != 0) return -1;
        *ioLen = 0u;
    }
    lr_rand_bytes(mask, 4);
    flen = NitroLinkRoom_BuildClientFrame(batch + *ioLen, cap - *ioLen, 2u, payload, plen, mask);
    if (flen == 0u) return -1;
    *ioLen += flen;
    return 0;
}

static void lr_run_session(const NitroLinkRoomUrl *u, const char *code)
{
    LrTransport tr;
    char roomPath[64];
    static uint8_t rxBuf[LR_RECV_BUF_CAP];
    static uint8_t txBatch[LR_TX_COALESCE_CAP];
    size_t rxLen = 0;
    uint64_t lastPosNs = 0;
    uint64_t lastPingNs = 0;
    int32_t lastSentY = 0;
    int hasSentPos = 0;

    if (lr_transport_connect(&tr, u) != 0) {
        LightLock_Lock(&sLock);
        set_error_locked("Connect failed");
        LightLock_Unlock(&sLock);
        return;
    }

    snprintf(roomPath, sizeof(roomPath), "/room/%s", code);
    if (lr_ws_upgrade_handshake(&tr, u->host, u->basePath, roomPath, rxBuf, sizeof(rxBuf), &rxLen) != 0) {
        lr_transport_close(&tr);
        LightLock_Lock(&sLock);
        set_error_locked("WS upgrade failed");
        LightLock_Unlock(&sLock);
        return;
    }

    /* Send initial pure-binary v2 JOIN frame */
    {
        NitroLinkRoomLocalState loc;
        uint8_t joinMsg[128];
        size_t jlen;
        LightLock_Lock(&sLock);
        loc = sLocal;
        sLocalDirty = 0;
        sLocalUrgent = 0;
        sMetaDirty = 0;
        LightLock_Unlock(&sLock);
        lastSentY = loc.y;
        hasSentPos = 1;
        jlen = NitroLinkRoom_EncodeJoinBin(joinMsg, sizeof(joinMsg), &loc);
        if (jlen == 0 || lr_send_ws_binary(&tr, joinMsg, jlen) != 0) {
            lr_transport_close(&tr);
            LightLock_Lock(&sLock);
            set_error_locked("Join send failed");
            LightLock_Unlock(&sLock);
            return;
        }
    }

    lastPingNs = now_ns();
    lastPosNs = now_ns();

    /* Main active session loop: coalesces all outgoing frames into a single TLS record per tick. */
    while (!sQuit && !sSuspended) {
        uint64_t tNow = now_ns();
        int shouldLeave = 0;
        size_t txLen = 0;

        /* Check for leave/re-join command */
        LightLock_Lock(&sLock);
        if (sPendingCmd != LR_CMD_NONE) {
            shouldLeave = 1;
        }
        LightLock_Unlock(&sLock);
        if (shouldLeave) {
            static const uint8_t kLeave[2] = { NITRO_LR_BIN_MAGIC, NITRO_LR_BIN_LEAVE };
            lr_send_ws_binary(&tr, kLeave, sizeof(kLeave));
            lr_send_ws_control(&tr, 8u, NULL, 0);
            break;
        }

        /* Outgoing metadata + 12..21 byte delta pose (immediate on transitions, 5 Hz steady-state) */
        {
            NitroLinkRoomLocalState loc;
            int sendMeta = 0;
            int sendPos = 0;
            int urgent = 0;
            LightLock_Lock(&sLock);
            if (sState == NITRO_LINKROOM_JOINED && sLocal.valid) {
                if (sMetaDirty) {
                    sendMeta = 1;
                    sMetaDirty = 0;
                }
                if (sendMeta || sLocalUrgent ||
                    (sLocalDirty && (tNow - lastPosNs >= LR_POS_RECONCILE_NS))) {
                    loc = sLocal;
                    urgent = (sLocalUrgent || sendMeta) ? 1 : 0;
                    sLocalDirty = 0;
                    sLocalUrgent = 0;
                    sendPos = 1;
                }
            }
            LightLock_Unlock(&sLock);
            if (sendMeta) {
                uint8_t metaMsg[16];
                size_t mlen = NitroLinkRoom_EncodeMetaBin(metaMsg, sizeof(metaMsg), &loc);
                if (mlen > 0 && lr_batch_push_bin(&tr, txBatch, &txLen, sizeof(txBatch), metaMsg, mlen) != 0) {
                    goto session_done;
                }
            }
            if (sendPos) {
                uint8_t posMsg[NITRO_LR_BIN_POS_MAX_BYTES];
                int includeY = (!hasSentPos || sendMeta || loc.y != lastSentY) ? 1 : 0;
                int includeFolOff = (loc.hasFollower && loc.followerHasPose &&
                                     (loc.followerJumpY != 0 || sendMeta)) ? 1 : 0;
                size_t plen = NitroLinkRoom_EncodePosDeltaBin(posMsg, sizeof(posMsg), &loc,
                                                              includeY, includeFolOff, urgent);
                if (plen > 0 && lr_batch_push_bin(&tr, txBatch, &txLen, sizeof(txBatch), posMsg, plen) != 0) {
                    goto session_done;
                }
                lastSentY = loc.y;
                hasSentPos = 1;
                lastPosNs = tNow;
            }
        }

        /* Outgoing direct messages (binary framed) */
        for (;;) {
            LrDirectOut dout;
            memset(&dout, 0, sizeof(dout));
            LightLock_Lock(&sLock);
            for (int i = 0; i < LR_OUT_QUEUE_CAP; i++) {
                if (sDirectOut[i].used) {
                    dout = sDirectOut[i];
                    sDirectOut[i].used = 0;
                    break;
                }
            }
            LightLock_Unlock(&sLock);
            if (!dout.used) break;
            {
                uint8_t dmsg[600];
                size_t dlen = NitroLinkRoom_EncodeDirectBin(dmsg, sizeof(dmsg), dout.toPeer, dout.kind,
                                                            (const uint8_t *)dout.payload, strlen(dout.payload));
                if (dlen > 0 && lr_batch_push_bin(&tr, txBatch, &txLen, sizeof(txBatch), dmsg, dlen) != 0) {
                    goto session_done;
                }
            }
        }

        /* Drain queued binary frames (WM beacon/connect/ack/disconnect/MP & IRC) */
        for (;;) {
            uint8_t binMsg[LR_BIN_TX_MAX];
            size_t binLen = 0;
            LightLock_Lock(&sLock);
            if (sBinTxCount > 0) {
                binLen = sBinTxLen[sBinTxHead];
                if (binLen > sizeof(binMsg)) binLen = sizeof(binMsg);
                memcpy(binMsg, sBinTxBuf[sBinTxHead], binLen);
                sBinTxHead = (uint8_t)((sBinTxHead + 1u) % LR_BIN_TX_CAP);
                sBinTxCount--;
            }
            LightLock_Unlock(&sLock);
            if (binLen == 0) break;
            if (lr_batch_push_bin(&tr, txBatch, &txLen, sizeof(txBatch), binMsg, binLen) != 0) {
                goto session_done;
            }
        }

        /* Keepalive ping */
        if (tNow - lastPingNs >= LR_PING_INTERVAL_NS) {
            static const uint8_t kPing[2] = { NITRO_LR_BIN_MAGIC, NITRO_LR_BIN_PING };
            if (lr_batch_push_bin(&tr, txBatch, &txLen, sizeof(txBatch), kPing, sizeof(kPing)) != 0) {
                goto session_done;
            }
            lastPingNs = tNow;
        }

        /* Flush all coalesced outgoing WS frames in one single TLS 1.2 write */
        if (txLen > 0u) {
            if (lr_send_all(&tr, txBatch, txLen) != 0) {
                break;
            }
        }

        /* Drain incoming binary frames */
        {
            int r = lr_recv_nb(&tr, rxBuf + rxLen, sizeof(rxBuf) - rxLen);
            if (r < 0) {
                break;
            }
            if (r > 0) {
                rxLen += (size_t)r;
                while (rxLen >= 2) {
                    uint8_t fin = 0, op = 0, mask[4];
                    const uint8_t *pl = NULL;
                    size_t plen = 0, consumed = 0;
                    int pr = NitroLiveSync_WsParseFrame(rxBuf, rxLen, &fin, &op, &pl, &plen, mask, &consumed);
                    if (pr == 0) {
                        break;
                    }
                    if (pr < 0) {
                        rxLen = 0;
                        goto session_done;
                    }
                    if (op == 8u) {
                        goto session_done;
                    } else if (op == 9u) {
                        lr_send_ws_control(&tr, 10u, pl, plen);
                    } else if (op == 2u && pl != NULL && plen >= 2u && pl[0] == NITRO_LR_BIN_MAGIC) {
                        uint8_t kind = pl[1];
                        if (kind == NITRO_LR_BIN_WM_MP) {
                            uint8_t fromPeer = 0, aid = 0;
                            uint16_t port = 0, seq = 0;
                            const uint8_t *mpData = NULL;
                            size_t mpLen = 0;
                            if (NitroLinkRoom_DecodeWmMpBin(pl, plen, &fromPeer, &aid, &port, &seq, &mpData, &mpLen) &&
                                mpLen <= LR_WM_MP_MAX) {
                                LightLock_Lock(&sLock);
                                if (sWmMpRxCount < LR_WM_MP_RX_CAP) {
                                    uint8_t idx = (uint8_t)((sWmMpRxHead + sWmMpRxCount) % LR_WM_MP_RX_CAP);
                                    sWmMpRx[idx].fromPeer = fromPeer;
                                    sWmMpRx[idx].aid = aid;
                                    sWmMpRx[idx].port = port;
                                    sWmMpRx[idx].seq = seq;
                                    sWmMpRx[idx].len = (uint16_t)mpLen;
                                    if (mpLen > 0) memcpy(sWmMpRx[idx].data, mpData, mpLen);
                                    sWmMpRxCount++;
                                }
                                LightLock_Unlock(&sLock);
                            }
                        } else if (kind == NITRO_LR_BIN_IRC) {
                            const uint8_t *ircData = NULL;
                            size_t ircLen = 0;
                            if (NitroLinkRoom_DecodeIrcBin(pl, plen, NULL, &ircData, &ircLen) &&
                                ircLen > 0 && ircLen <= LR_IRC_FRAME_MAX) {
                                LightLock_Lock(&sLock);
                                if (sIrcRxCount < LR_IRC_RX_CAP) {
                                    uint8_t idx = (uint8_t)((sIrcRxHead + sIrcRxCount) % LR_IRC_RX_CAP);
                                    memcpy(sIrcRxBuf[idx], ircData, ircLen);
                                    sIrcRxLen[idx] = (uint16_t)ircLen;
                                    sIrcRxCount++;
                                }
                                LightLock_Unlock(&sLock);
                            }
                        } else if (kind == NITRO_LR_BIN_WM_BEACON || kind == NITRO_LR_BIN_WM_CONNECT ||
                                   kind == NITRO_LR_BIN_WM_CONNECT_ACK || kind == NITRO_LR_BIN_WM_DISCONNECT) {
                            NitroLinkRoomWmEvent ev;
                            if (NitroLinkRoom_DecodeWmEventBin(pl, plen, &ev)) {
                                LightLock_Lock(&sLock);
                                if (sWmEvRxCount < LR_WM_EV_RX_CAP) {
                                    uint8_t idx = (uint8_t)((sWmEvRxHead + sWmEvRxCount) % LR_WM_EV_RX_CAP);
                                    sWmEvRx[idx] = ev;
                                    sWmEvRxCount++;
                                }
                                LightLock_Unlock(&sLock);
                            }
                        } else {
                            char errBuf[48];
                            NitroLinkRoomDirectCb cb;
                            void *cbCtx;
                            int res;
                            errBuf[0] = '\0';
                            LightLock_Lock(&sLock);
                            cb = sDirectCb;
                            cbCtx = sDirectCtx;
                            res = NitroLinkRoom_DecodeServerFrame(pl, plen, sPeers, &sMyPeerId, sRoomCode,
                                                                  errBuf, NULL, NULL);
                            if (res == 1) {
                                sState = NITRO_LINKROOM_JOINED;
                                sErrorMsg[0] = '\0';
                                NitroPort_Log("[linkroom] Joined v2 room %s as peer %u", sRoomCode, (unsigned)sMyPeerId);
                            } else if (res < 0) {
                                set_error_locked(errBuf[0] ? errBuf : "Room error");
                            }
                            LightLock_Unlock(&sLock);
                            if (res == 3 && cb != NULL) {
                                NitroLinkRoomPeer dummy[NITRO_LINKROOM_MAX_PEERS];
                                NitroLinkRoom_DecodeServerFrame(pl, plen, dummy, NULL, NULL, NULL, cb, cbCtx);
                            }
                        }
                    }
                    rxLen -= consumed;
                    if (rxLen > 0) {
                        memmove(rxBuf, rxBuf + consumed, rxLen);
                    }
                }
            } else {
                LightEvent_WaitTimeout(&sWake, 5000000LL);
            }
        }
    }

session_done:
    lr_transport_close(&tr);
    LightLock_Lock(&sLock);
    memset(sPeers, 0, sizeof(sPeers));
    sMyPeerId = 0;
    sMetaDirty = 0;
    sBinTxHead = sBinTxCount = 0;
    sWmEvRxHead = sWmEvRxCount = 0;
    sWmMpRxHead = sWmMpRxCount = 0;
    sIrcRxHead = sIrcRxCount = 0;
    if (sPendingCmd == LR_CMD_LEAVE || sState == NITRO_LINKROOM_JOINED) {
        sState = NITRO_LINKROOM_OFF;
        sRoomCode[0] = '\0';
    }
    LightLock_Unlock(&sLock);
}

/* ----------------------------------------------------- Core-0 worker loop */

static void lr_thread_main(void *arg)
{
    (void)arg;
    while (!sQuit) {
        int cmd = LR_CMD_NONE;
        char code[NITRO_LINKROOM_CODE_MAX];
        char urlStr[NITRO_LINKROOM_URL_MAX];

        if (sSuspended) {
            svcSleepThread(50000000LL);
            continue;
        }

        LightLock_Lock(&sLock);
        cmd = sPendingCmd;
        sPendingCmd = LR_CMD_NONE;
        memcpy(code, sPendingCode, sizeof(code));
        if (sRelayUrl[0] != '\0') {
            memcpy(urlStr, sRelayUrl, sizeof(urlStr));
        } else {
            const char *opt = NitroPort_LinkRelayUrl();
            snprintf(urlStr, sizeof(urlStr), "%s", (opt != NULL && opt[0] != '\0') ? opt : "");
        }
        LightLock_Unlock(&sLock);

        if (cmd == LR_CMD_NONE || cmd == LR_CMD_LEAVE) {
            LightEvent_WaitTimeout(&sWake, 50000000LL);
            continue;
        }

        if (urlStr[0] == '\0') {
            LightLock_Lock(&sLock);
            set_error_locked("No link_relay_url set");
            LightLock_Unlock(&sLock);
            continue;
        }

        if (!NitroPort_SocEnsureReady()) {
            LightLock_Lock(&sLock);
            set_error_locked("Wi-Fi not ready");
            LightLock_Unlock(&sLock);
            continue;
        }

        {
            NitroLinkRoomUrl u;
            if (NitroLinkRoom_ParseUrl(urlStr, &u) != 0) {
                LightLock_Lock(&sLock);
                set_error_locked("Bad relay URL");
                LightLock_Unlock(&sLock);
                continue;
            }

            /* 1-RTT host: connect directly to WS /room/NEW (edge allocates code before DO upgrade). */
            if (cmd == LR_CMD_HOST) {
                snprintf(code, sizeof(code), "NEW");
                LightLock_Lock(&sLock);
                sState = NITRO_LINKROOM_HOSTING;
                sRoomCode[0] = '\0';
                sErrorMsg[0] = '\0';
                LightLock_Unlock(&sLock);
            } else {
                LightLock_Lock(&sLock);
                sState = NITRO_LINKROOM_CONNECTING;
                snprintf(sRoomCode, sizeof(sRoomCode), "%s", code);
                sErrorMsg[0] = '\0';
                LightLock_Unlock(&sLock);
            }

            lr_run_session(&u, code);
        }
    }
}

static void ensure_thread(void)
{
    ensure_lock();
    if (!sThreadStarted) {
        sQuit = 0;
        sThread = threadCreate(lr_thread_main, NULL, LR_THREAD_STACK, LR_THREAD_PRIO, 0, false);
        if (sThread != NULL) {
            sThreadStarted = 1;
        }
    }
}

/* ----------------------------------------------------- Public 3DS API */

void NitroPort_LinkRoomSetRelayUrl(const char *url)
{
    ensure_lock();
    LightLock_Lock(&sLock);
    snprintf(sRelayUrl, sizeof(sRelayUrl), "%s", url != NULL ? url : "");
    LightLock_Unlock(&sLock);
}

const char *NitroPort_LinkRoomGetRelayUrl(void)
{
    ensure_lock();
    if (sRelayUrl[0] != '\0') {
        return sRelayUrl;
    }
    return NitroPort_LinkRelayUrl();
}

void NitroPort_LinkRoomHost(void)
{
    ensure_thread();
    LightLock_Lock(&sLock);
    sPendingCmd = LR_CMD_HOST;
    sPendingCode[0] = '\0';
    sErrorMsg[0] = '\0';
    LightLock_Unlock(&sLock);
    LightEvent_Signal(&sWake);
}

void NitroPort_LinkRoomJoin(const char *code)
{
    char clean[NITRO_LINKROOM_CODE_MAX];
    if (NitroLinkRoom_SanitizeCode(code, clean) != 0) {
        ensure_lock();
        LightLock_Lock(&sLock);
        set_error_locked("Invalid room code");
        LightLock_Unlock(&sLock);
        return;
    }
    ensure_thread();
    LightLock_Lock(&sLock);
    sPendingCmd = LR_CMD_JOIN;
    memcpy(sPendingCode, clean, sizeof(clean));
    sErrorMsg[0] = '\0';
    LightLock_Unlock(&sLock);
    LightEvent_Signal(&sWake);
}

void NitroPort_LinkRoomLeave(void)
{
    if (!sLockInit) return;
    LightLock_Lock(&sLock);
    sPendingCmd = LR_CMD_LEAVE;
    LightLock_Unlock(&sLock);
    LightEvent_Signal(&sWake);
}

int NitroPort_LinkRoomSendDirect(uint8_t toPeer, const char *kind, const char *rawPayloadJson)
{
    int i;
    if (!sLockInit || kind == NULL) return -1;
    LightLock_Lock(&sLock);
    for (i = 0; i < LR_OUT_QUEUE_CAP; i++) {
        if (!sDirectOut[i].used) {
            sDirectOut[i].used = 1;
            sDirectOut[i].toPeer = toPeer;
            snprintf(sDirectOut[i].kind, sizeof(sDirectOut[i].kind), "%s", kind);
            snprintf(sDirectOut[i].payload, sizeof(sDirectOut[i].payload), "%s",
                     rawPayloadJson != NULL ? rawPayloadJson : "null");
            LightLock_Unlock(&sLock);
            LightEvent_Signal(&sWake);
            return 0;
        }
    }
    LightLock_Unlock(&sLock);
    return -1;
}

void NitroPort_LinkRoomSetDirectHandler(NitroLinkRoomDirectCb cb, void *ctx)
{
    ensure_lock();
    LightLock_Lock(&sLock);
    sDirectCb = cb;
    sDirectCtx = ctx;
    LightLock_Unlock(&sLock);
}

void NitroPort_LinkRoomUpdateLocal(const NitroLinkRoomLocalState *st)
{
    int metaChanged = 0;
    int urgent = 0;
    if (st == NULL) return;
    ensure_lock();
    LightLock_Lock(&sLock);
    if (!sLocal.valid || sLocal.zoneId != st->zoneId || sLocal.modelId != st->modelId ||
        sLocal.hasFollower != st->hasFollower || sLocal.followerSpecies != st->followerSpecies ||
        sLocal.followerForm != st->followerForm || sLocal.followerShiny != st->followerShiny) {
        metaChanged = 1;
        urgent = 1;
    }
    if (urgent || sLocal.dir != st->dir || sLocal.drawStatus != st->drawStatus ||
        sLocal.y != st->y || sLocal.followerJumpY != st->followerJumpY ||
        (sLocal.followerMoving != 0 && st->followerMoving == 0)) {
        urgent = 1;
    }
    if (urgent || sLocal.x != st->x || sLocal.z != st->z ||
        sLocal.followerHasPose != st->followerHasPose ||
        sLocal.followerX != st->followerX || sLocal.followerY != st->followerY ||
        sLocal.followerZ != st->followerZ || sLocal.followerDir != st->followerDir ||
        sLocal.followerMoving != st->followerMoving) {
        sLocal = *st;
        sLocalDirty = 1;
        if (metaChanged) sMetaDirty = 1;
        if (urgent) sLocalUrgent = 1;
    }
    LightLock_Unlock(&sLock);
    if (urgent && sThreadStarted) {
        LightEvent_Signal(&sWake);
    }
}

uint8_t NitroPort_LinkRoomGetPeers(NitroLinkRoomPeer out[NITRO_LINKROOM_MAX_PEERS])
{
    uint8_t count = 0;
    uint32_t i;
    if (out == NULL) return 0;
    if (!sLockInit) {
        memset(out, 0, sizeof(NitroLinkRoomPeer) * NITRO_LINKROOM_MAX_PEERS);
        return 0;
    }
    LightLock_Lock(&sLock);
    memcpy(out, sPeers, sizeof(sPeers));
    for (i = 0; i < NITRO_LINKROOM_MAX_PEERS; i++) {
        if (out[i].active) count++;
    }
    LightLock_Unlock(&sLock);
    return count;
}

void NitroPort_LinkRoomGetStatus(NitroLinkRoomStatus *out)
{
    uint32_t i;
    uint8_t count = 0;
    if (out == NULL) return;
    memset(out, 0, sizeof(*out));
    if (!sLockInit) {
        const char *opt = NitroPort_LinkRelayUrl();
        snprintf(out->relayUrl, sizeof(out->relayUrl), "%s", opt != NULL ? opt : "");
        return;
    }
    LightLock_Lock(&sLock);
    out->state = sState;
    out->peerId = sMyPeerId;
    memcpy(out->code, sRoomCode, sizeof(out->code));
    memcpy(out->errorMsg, sErrorMsg, sizeof(out->errorMsg));
    if (sRelayUrl[0] != '\0') {
        memcpy(out->relayUrl, sRelayUrl, sizeof(out->relayUrl));
    } else {
        const char *opt = NitroPort_LinkRelayUrl();
        snprintf(out->relayUrl, sizeof(out->relayUrl), "%s", opt != NULL ? opt : "");
    }
    for (i = 0; i < NITRO_LINKROOM_MAX_PEERS; i++) {
        if (sPeers[i].active && count < NITRO_LINKROOM_MAX_PEERS) {
            memcpy(out->peerNames[count], sPeers[i].name, sizeof(out->peerNames[count]));
            count++;
        }
    }
    out->peerCount = (sState == NITRO_LINKROOM_JOINED) ? (uint8_t)(count + 1u) : 0u;
    LightLock_Unlock(&sLock);
}

int NitroPort_LinkRoomPromptCode(char outCode[NITRO_LINKROOM_CODE_MAX])
{
    /* In-panel Gen 5 4-char picker handles on-3DS entry without stalling PICA200/APT. */
    (void)outCode;
    return 0;
}

void NitroPort_LinkRoomSuspend(int suspended)
{
    sSuspended = suspended ? 1 : 0;
    if (sLockInit) {
        LightEvent_Signal(&sWake);
    }
}

void NitroPort_LinkRoomShutdown(void)
{
    sQuit = 1;
    NitroPort_DwcCloudStop();
    if (sLockInit) {
        LightEvent_Signal(&sWake);
    }
    if (sThreadStarted && sThread != NULL) {
        threadJoin(sThread, 2000000000ULL);
        threadFree(sThread);
        sThread = NULL;
        sThreadStarted = 0;
    }
    if (sHttpLockInit) {
        LightLock_Lock(&sHttpLock);
        if (sHttpTrOpen) {
            lr_transport_close(&sHttpTr);
            sHttpTrOpen = 0;
        }
        LightLock_Unlock(&sHttpLock);
    }
    if (sTlsSessLockInit) {
        LightLock_Lock(&sTlsSessLock);
        if (sTlsSessValid) {
            mbedtls_ssl_session_free(&sTlsSess);
            mbedtls_ssl_session_init(&sTlsSess);
            sTlsSessValid = 0;
        }
        LightLock_Unlock(&sTlsSessLock);
    }
}

int NitroPort_LinkRoomIsJoined(uint8_t *outPeerId)
{
    int joined = 0;
    uint8_t pid = 0;
    if (!sLockInit) return 0;
    LightLock_Lock(&sLock);
    if (sState == NITRO_LINKROOM_JOINED && sMyPeerId != 0) {
        joined = 1;
        pid = sMyPeerId;
    }
    LightLock_Unlock(&sLock);
    if (outPeerId != NULL) *outPeerId = pid;
    return joined;
}

static int lr_queue_bin_tx(const uint8_t *frame, size_t len)
{
    int ok = -1;
    if (frame == NULL || len == 0 || len > LR_BIN_TX_MAX || !sLockInit) return -1;
    LightLock_Lock(&sLock);
    if (sState == NITRO_LINKROOM_JOINED && sBinTxCount < LR_BIN_TX_CAP) {
        uint8_t idx = (uint8_t)((sBinTxHead + sBinTxCount) % LR_BIN_TX_CAP);
        memcpy(sBinTxBuf[idx], frame, len);
        sBinTxLen[idx] = (uint16_t)len;
        sBinTxCount++;
        ok = 0;
    }
    LightLock_Unlock(&sLock);
    if (ok == 0) LightEvent_Signal(&sWake);
    return ok;
}

int NitroPort_LinkRoomSendWmBeacon(const uint8_t mac[6], uint32_t ggid, uint16_t tgid,
                                   uint16_t pSize, uint16_t cSize, uint8_t entry,
                                   const uint8_t *info, size_t infoLen)
{
    uint8_t buf[160];
    size_t n = NitroLinkRoom_EncodeWmBeaconBin(buf, sizeof(buf), mac, ggid, tgid, pSize, cSize, entry, info, infoLen);
    return n > 0 ? lr_queue_bin_tx(buf, n) : -1;
}

int NitroPort_LinkRoomSendWmConnect(uint8_t toPeer, const uint8_t mac[6],
                                    const uint8_t *ssid, size_t ssidLen)
{
    uint8_t buf[64];
    size_t n = NitroLinkRoom_EncodeWmConnectBin(buf, sizeof(buf), toPeer, mac, ssid, ssidLen);
    return n > 0 ? lr_queue_bin_tx(buf, n) : -1;
}

int NitroPort_LinkRoomSendWmConnectAck(uint8_t toPeer, uint8_t aid, uint8_t ok,
                                       uint16_t pSize, uint16_t cSize)
{
    uint8_t buf[16];
    size_t n = NitroLinkRoom_EncodeWmConnectAckBin(buf, sizeof(buf), toPeer, aid, ok, pSize, cSize);
    return n > 0 ? lr_queue_bin_tx(buf, n) : -1;
}

int NitroPort_LinkRoomSendWmDisconnect(uint8_t toPeer, uint8_t aid)
{
    uint8_t buf[8];
    size_t n = NitroLinkRoom_EncodeWmDisconnectBin(buf, sizeof(buf), toPeer, aid);
    return n > 0 ? lr_queue_bin_tx(buf, n) : -1;
}

int NitroPort_LinkRoomPopWmEvent(NitroLinkRoomWmEvent *out)
{
    int got = 0;
    if (out == NULL || !sLockInit) return 0;
    LightLock_Lock(&sLock);
    if (sWmEvRxCount > 0) {
        *out = sWmEvRx[sWmEvRxHead];
        sWmEvRxHead = (uint8_t)((sWmEvRxHead + 1u) % LR_WM_EV_RX_CAP);
        sWmEvRxCount--;
        got = 1;
    }
    LightLock_Unlock(&sLock);
    return got;
}

int NitroPort_LinkRoomSendWmMp(uint8_t toPeer, uint8_t aid, uint16_t port, uint16_t seq,
                               const uint8_t *data, size_t len)
{
    uint8_t buf[LR_BIN_TX_MAX];
    size_t n;
    if (data == NULL || len == 0 || len > LR_WM_MP_MAX) return -1;
    n = NitroLinkRoom_EncodeWmMpBin(buf, sizeof(buf), toPeer, aid, port, seq, data, len);
    return n > 0 ? lr_queue_bin_tx(buf, n) : -1;
}

size_t NitroPort_LinkRoomPopWmMp(uint8_t *outFromPeer, uint8_t *outAid, uint16_t *outPort, uint16_t *outSeq,
                                 uint8_t *outBuf, size_t outCap)
{
    size_t n = 0;
    if (outBuf == NULL || outCap == 0 || !sLockInit) return 0;
    LightLock_Lock(&sLock);
    if (sWmMpRxCount > 0) {
        const LrWmMpRx *m = &sWmMpRx[sWmMpRxHead];
        n = m->len;
        if (n > outCap) n = outCap;
        if (outFromPeer != NULL) *outFromPeer = m->fromPeer;
        if (outAid != NULL) *outAid = m->aid;
        if (outPort != NULL) *outPort = m->port;
        if (outSeq != NULL) *outSeq = m->seq;
        if (n > 0) memcpy(outBuf, m->data, n);
        sWmMpRxHead = (uint8_t)((sWmMpRxHead + 1u) % LR_WM_MP_RX_CAP);
        sWmMpRxCount--;
    }
    LightLock_Unlock(&sLock);
    return n;
}

static size_t lr_dechunk_body(const char *src, size_t srcLen, char *dst, size_t dstCap)
{
    size_t pos = 0, out = 0;
    while (pos < srcLen && out + 1u < dstCap) {
        unsigned long chunkLen = 0;
        size_t hexStart = pos;
        while (pos < srcLen && (src[pos] == '\r' || src[pos] == '\n' || src[pos] == ' ')) pos++;
        hexStart = pos;
        while (pos < srcLen && src[pos] != '\r' && src[pos] != '\n' && src[pos] != ';') {
            char c = src[pos++];
            unsigned v;
            if (c >= '0' && c <= '9') v = (unsigned)(c - '0');
            else if (c >= 'a' && c <= 'f') v = (unsigned)(c - 'a' + 10);
            else if (c >= 'A' && c <= 'F') v = (unsigned)(c - 'A' + 10);
            else break;
            chunkLen = (chunkLen << 4) | v;
        }
        if (pos == hexStart) break;
        while (pos < srcLen && src[pos] != '\n') pos++;
        if (pos < srcLen && src[pos] == '\n') pos++;
        if (chunkLen == 0) break;
        if (pos + chunkLen > srcLen) chunkLen = srcLen - pos;
        if (out + chunkLen >= dstCap) chunkLen = dstCap - 1u - out;
        memcpy(dst + out, src + pos, chunkLen);
        out += chunkLen;
        pos += chunkLen;
        if (pos + 1 < srcLen && src[pos] == '\r' && src[pos + 1] == '\n') pos += 2;
        else if (pos < srcLen && src[pos] == '\n') pos++;
    }
    dst[out] = '\0';
    return out;
}

static int lr_chunked_complete(const char *src, size_t srcLen)
{
    size_t pos = 0;
    while (pos < srcLen) {
        unsigned long chunkLen = 0;
        size_t hexStart;
        while (pos < srcLen && (src[pos] == '\r' || src[pos] == '\n' || src[pos] == ' ')) pos++;
        hexStart = pos;
        while (pos < srcLen && src[pos] != '\r' && src[pos] != '\n' && src[pos] != ';') {
            char c = src[pos++];
            unsigned v;
            if (c >= '0' && c <= '9') v = (unsigned)(c - '0');
            else if (c >= 'a' && c <= 'f') v = (unsigned)(c - 'a' + 10);
            else if (c >= 'A' && c <= 'F') v = (unsigned)(c - 'A' + 10);
            else return 0;
            chunkLen = (chunkLen << 4) | v;
        }
        if (pos == hexStart) return 0;
        while (pos < srcLen && src[pos] != '\n') pos++;
        if (pos >= srcLen) return 0;
        pos++; /* skip '\n' */
        if (chunkLen == 0) {
            /* Terminating chunk must end with CRLF (or LF) */
            if (pos + 1 < srcLen && src[pos] == '\r' && src[pos + 1] == '\n') return 1;
            if (pos < srcLen && src[pos] == '\n') return 1;
            return 0;
        }
        if (pos + chunkLen + 1 > srcLen) return 0;
        pos += chunkLen;
        if (pos + 1 < srcLen && src[pos] == '\r' && src[pos + 1] == '\n') pos += 2;
        else if (pos < srcLen && src[pos] == '\n') pos++;
        else return 0;
    }
    return 0;
}

/* Shared HTTPS/HTTP JSON helper with HTTP/1.1 Keep-Alive + TLS 1.2 session reuse. */
int NitroPort_RelayHttpJson(const char *method, const char *pathAndQuery,
                            const char *reqBody, char *outResp, size_t outRespCap, int *outStatus)
{
    char urlStr[NITRO_LINKROOM_URL_MAX];
    NitroLinkRoomUrl u;
    char hdr[512];
    size_t bodyLen = reqBody != NULL ? strlen(reqBody) : 0;
    static char rawBuf[155648];
    int attempt;

    if (outStatus != NULL) *outStatus = 0;
    if (outResp != NULL && outRespCap > 0) outResp[0] = '\0';
    if (method == NULL || pathAndQuery == NULL || outResp == NULL || outRespCap == 0) {
        return -1;
    }

    ensure_lock();
    ensure_aux_locks();
    LightLock_Lock(&sLock);
    if (sRelayUrl[0] != '\0') {
        memcpy(urlStr, sRelayUrl, sizeof(urlStr));
    } else {
        const char *opt = NitroPort_LinkRelayUrl();
        snprintf(urlStr, sizeof(urlStr), "%s", (opt != NULL && opt[0] != '\0') ? opt : "");
    }
    LightLock_Unlock(&sLock);

    if (urlStr[0] == '\0' || NitroLinkRoom_ParseUrl(urlStr, &u) != 0) {
        return -1;
    }
    if (!NitroPort_SocEnsureReady()) {
        return -1;
    }

    if (bodyLen > 0) {
        snprintf(hdr, sizeof(hdr),
                 "%s %s%s HTTP/1.1\r\n"
                 "Host: %s\r\n"
                 "User-Agent: pokebw-3ds/1.0\r\n"
                 "Content-Type: application/json\r\n"
                 "Content-Length: %u\r\n"
                 "Connection: keep-alive\r\n\r\n",
                 method, u.basePath, pathAndQuery, u.host, (unsigned)bodyLen);
    } else {
        snprintf(hdr, sizeof(hdr),
                 "%s %s%s HTTP/1.1\r\n"
                 "Host: %s\r\n"
                 "User-Agent: pokebw-3ds/1.0\r\n"
                 "Content-Length: 0\r\n"
                 "Connection: keep-alive\r\n\r\n",
                 method, u.basePath, pathAndQuery, u.host);
    }

    LightLock_Lock(&sHttpLock);
    for (attempt = 0; attempt < 2; attempt++) {
        uint64_t now = now_ns();
        int reused = 0;
        size_t rawLen = 0;
        uint64_t deadline;
        char *bodyStart = NULL;
        int headersDone = 0;
        int statusCode = 0;
        int isChunked = 0;
        int hasContentLen = 0;
        size_t contentLen = 0;
        int closeAfter = 0;

        if (sHttpTrOpen) {
            if (strcmp(sHttpTrHost, u.host) != 0 || sHttpTrPort != u.port || sHttpTrIsTls != u.isTls ||
                (now - sHttpTrLastUsedNs) > LR_HTTP_KEEPALIVE_IDLE_NS) {
                lr_transport_close(&sHttpTr);
                sHttpTrOpen = 0;
            } else {
                reused = 1;
            }
        }
        if (!sHttpTrOpen) {
            if (lr_transport_connect(&sHttpTr, &u) != 0) {
                LightLock_Unlock(&sHttpLock);
                return -1;
            }
            sHttpTrOpen = 1;
            snprintf(sHttpTrHost, sizeof(sHttpTrHost), "%s", u.host);
            sHttpTrPort = u.port;
            sHttpTrIsTls = u.isTls;
        }

        if (lr_send_all(&sHttpTr, hdr, strlen(hdr)) != 0 ||
            (bodyLen > 0 && lr_send_all(&sHttpTr, reqBody, bodyLen) != 0)) {
            lr_transport_close(&sHttpTr);
            sHttpTrOpen = 0;
            if (reused) continue;
            LightLock_Unlock(&sHttpLock);
            return -1;
        }

        deadline = now_ns() + 12000000000ULL;
        while (rawLen + 1u < sizeof(rawBuf) && !sQuit && !sSuspended && now_ns() < deadline) {
            int r = lr_recv_nb(&sHttpTr, rawBuf + rawLen, sizeof(rawBuf) - 1u - rawLen);
            if (r > 0) {
                rawLen += (size_t)r;
                rawBuf[rawLen] = '\0';
                if (!headersDone) {
                    bodyStart = strstr(rawBuf, "\r\n\r\n");
                    if (bodyStart != NULL) {
                        char hv[64];
                        const char *sp = strchr(rawBuf, ' ');
                        char saved = bodyStart[2];
                        bodyStart[2] = '\0';
                        if (sp != NULL) statusCode = atoi(sp + 1);
                        if (lr_http_header_value(rawBuf, "Transfer-Encoding", hv, sizeof(hv)) &&
                            (strstr(hv, "chunked") != NULL || strstr(hv, "CHUNKED") != NULL)) {
                            isChunked = 1;
                        }
                        if (!isChunked && lr_http_header_value(rawBuf, "Content-Length", hv, sizeof(hv))) {
                            long cl = strtol(hv, NULL, 10);
                            if (cl >= 0) {
                                hasContentLen = 1;
                                contentLen = (size_t)cl;
                            }
                        }
                        if (lr_http_header_value(rawBuf, "Connection", hv, sizeof(hv)) &&
                            strncasecmp(hv, "close", 5) == 0) {
                            closeAfter = 1;
                        }
                        bodyStart[2] = saved;
                        bodyStart += 4;
                        headersDone = 1;
                    }
                }
                if (headersDone) {
                    size_t bodyHave = rawLen - (size_t)(bodyStart - rawBuf);
                    if (hasContentLen && bodyHave >= contentLen) {
                        break;
                    }
                    if (isChunked && lr_chunked_complete(bodyStart, bodyHave)) {
                        break;
                    }
                }
            } else if (r == 0) {
                svcSleepThread(2000000LL);
            } else {
                closeAfter = 1;
                break;
            }
        }

        if (rawLen == 0 && reused) {
            /* Idle keep-alive connection was closed by server before request arrived; reconnect once */
            lr_transport_close(&sHttpTr);
            sHttpTrOpen = 0;
            continue;
        }

        if (closeAfter || !headersDone || (!hasContentLen && !isChunked)) {
            lr_transport_close(&sHttpTr);
            sHttpTrOpen = 0;
        } else {
            sHttpTrLastUsedNs = now_ns();
        }

        if (rawLen < 12 || !headersDone) {
            LightLock_Unlock(&sHttpLock);
            return -1;
        }
        if (outStatus != NULL) *outStatus = statusCode;
        {
            size_t remLen = rawLen - (size_t)(bodyStart - rawBuf);
            if (hasContentLen && remLen > contentLen) remLen = contentLen;
            if (isChunked) {
                lr_dechunk_body(bodyStart, remLen, outResp, outRespCap);
            } else {
                size_t copy = remLen < (outRespCap - 1u) ? remLen : (outRespCap - 1u);
                memcpy(outResp, bodyStart, copy);
                outResp[copy] = '\0';
            }
        }
        LightLock_Unlock(&sHttpLock);
        return 0;
    }
    LightLock_Unlock(&sHttpLock);
    return -1;
}

/* ------------------------------------------- IR Tunnel Helpers (lib/irc) */

int NitroPort_LinkRoomSendIrcFrame(const uint8_t *data, size_t len)
{
    uint8_t buf[LR_IRC_FRAME_MAX + 8u];
    size_t n;
    if (data == NULL || len == 0 || len > LR_IRC_FRAME_MAX) return -1;
    n = NitroLinkRoom_EncodeIrcBin(buf, sizeof(buf), 0u, data, len);
    return n > 0 ? lr_queue_bin_tx(buf, n) : -1;
}

size_t NitroPort_LinkRoomPopIrcFrame(uint8_t *outBuf, size_t outCap)
{
    size_t n = 0;
    if (outBuf == NULL || outCap == 0 || !sLockInit) return 0;
    LightLock_Lock(&sLock);
    if (sIrcRxCount > 0) {
        uint8_t idx = sIrcRxHead;
        n = sIrcRxLen[idx];
        if (n > outCap) n = outCap;
        memcpy(outBuf, sIrcRxBuf[idx], n);
        sIrcRxHead = (uint8_t)((sIrcRxHead + 1u) % LR_IRC_RX_CAP);
        sIrcRxCount--;
    }
    LightLock_Unlock(&sLock);
    return n;
}

/* ------------------------------------------- Reusable Cloud TLS WebSocket */

struct NitroCloudWs {
    LrTransport tr;
    uint8_t rxBuf[4096];
    size_t rxLen;
    int alive;
};

static int lr_get_relay_url_parsed(NitroLinkRoomUrl *out)
{
    char urlStr[NITRO_LINKROOM_URL_MAX];
    ensure_lock();
    LightLock_Lock(&sLock);
    if (sRelayUrl[0] != '\0') {
        memcpy(urlStr, sRelayUrl, sizeof(urlStr));
    } else {
        const char *opt = NitroPort_LinkRelayUrl();
        snprintf(urlStr, sizeof(urlStr), "%s", (opt != NULL && opt[0] != '\0') ? opt : "");
    }
    LightLock_Unlock(&sLock);
    if (urlStr[0] == '\0' || NitroLinkRoom_ParseUrl(urlStr, out) != 0) {
        return -1;
    }
    return 0;
}

NitroCloudWs *NitroPort_CloudWsOpen(const char *pathAndQuery)
{
    NitroLinkRoomUrl u;
    NitroCloudWs *ws;

    if (pathAndQuery == NULL || !pathAndQuery[0]) return NULL;
    if (lr_get_relay_url_parsed(&u) != 0) return NULL;
    if (!NitroPort_SocEnsureReady()) return NULL;

    ws = (NitroCloudWs *)calloc(1, sizeof(NitroCloudWs));
    if (ws == NULL) return NULL;
    if (lr_transport_connect(&ws->tr, &u) != 0) {
        free(ws);
        return NULL;
    }
    if (lr_ws_upgrade_handshake(&ws->tr, u.host, u.basePath, pathAndQuery,
                                ws->rxBuf, sizeof(ws->rxBuf), &ws->rxLen) != 0) {
        lr_transport_close(&ws->tr);
        free(ws);
        return NULL;
    }
    ws->alive = 1;
    return ws;
}

static int cloud_ws_send_frame(NitroCloudWs *ws, uint8_t opcode, const uint8_t *data, size_t len)
{
    uint8_t mask[4];
    uint8_t chunk[4096];
    size_t hlen = 0;
    size_t off = 0;

    if (ws == NULL || !ws->alive || (data == NULL && len > 0u)) return -1;
    lr_rand_bytes(mask, 4);
    chunk[hlen++] = (uint8_t)(0x80u | (opcode & 0x0Fu));
    if (len < 126u) {
        chunk[hlen++] = (uint8_t)(0x80u | len);
    } else if (len <= 0xFFFFu) {
        chunk[hlen++] = (uint8_t)(0x80u | 126u);
        chunk[hlen++] = (uint8_t)((len >> 8) & 0xFFu);
        chunk[hlen++] = (uint8_t)(len & 0xFFu);
    } else {
        chunk[hlen++] = (uint8_t)(0x80u | 127u);
        chunk[hlen++] = 0; chunk[hlen++] = 0; chunk[hlen++] = 0; chunk[hlen++] = 0;
        chunk[hlen++] = (uint8_t)((len >> 24) & 0xFFu);
        chunk[hlen++] = (uint8_t)((len >> 16) & 0xFFu);
        chunk[hlen++] = (uint8_t)((len >> 8) & 0xFFu);
        chunk[hlen++] = (uint8_t)(len & 0xFFu);
    }
    memcpy(chunk + hlen, mask, 4);
    hlen += 4;

    /* Coalesce header + first chunk into one TLS record (single write for <= ~4 KiB frames) */
    {
        size_t first = len < (sizeof(chunk) - hlen) ? len : (sizeof(chunk) - hlen);
        size_t i;
        for (i = 0; i < first; i++) {
            chunk[hlen + i] = data[i] ^ mask[i & 3u];
        }
        if (lr_send_all(&ws->tr, chunk, hlen + first) != 0) {
            ws->alive = 0;
            return -1;
        }
        off = first;
    }
    while (off < len) {
        size_t n = len - off;
        size_t i;
        if (n > sizeof(chunk)) n = sizeof(chunk);
        for (i = 0; i < n; i++) {
            chunk[i] = data[off + i] ^ mask[(off + i) & 3u];
        }
        if (lr_send_all(&ws->tr, chunk, n) != 0) {
            ws->alive = 0;
            return -1;
        }
        off += n;
    }
    return 0;
}

int NitroPort_CloudWsSendText(NitroCloudWs *ws, const char *text, size_t len)
{
    return cloud_ws_send_frame(ws, 0x1u, (const uint8_t *)text, len);
}

int NitroPort_CloudWsSendBinary(NitroCloudWs *ws, const uint8_t *data, size_t len)
{
    return cloud_ws_send_frame(ws, 0x2u, data, len);
}

int NitroPort_CloudWsSendPing(NitroCloudWs *ws)
{
    if (ws == NULL || !ws->alive) return -1;
    if (lr_send_ws_control(&ws->tr, 0x9u, NULL, 0) != 0) {
        ws->alive = 0;
        return -1;
    }
    return 0;
}

static int cloud_ws_recv_frame(NitroCloudWs *ws, uint8_t wantOp, uint8_t *outBuf, size_t outCap, size_t *outLen, int nulTerm)
{
    int r;
    if (outLen != NULL) *outLen = 0;
    if (ws == NULL || !ws->alive) return -1;
    if (ws->rxLen < sizeof(ws->rxBuf) - 1u) {
        r = lr_recv_nb(&ws->tr, ws->rxBuf + ws->rxLen, sizeof(ws->rxBuf) - 1u - ws->rxLen);
        if (r > 0) {
            ws->rxLen += (size_t)r;
        } else if (r < 0) {
            ws->alive = 0;
            return -1;
        }
    }
    while (ws->rxLen >= 2u) {
        uint8_t fin = 0, op = 0, mask[4];
        const uint8_t *pl = NULL;
        size_t plen = 0, consumed = 0;
        int pr = NitroLiveSync_WsParseFrame(ws->rxBuf, ws->rxLen, &fin, &op, &pl, &plen, mask, &consumed);
        if (pr == 0) {
            return 0;
        }
        if (pr < 0) {
            ws->alive = 0;
            return -1;
        }
        if (op == 0x8u) {
            ws->alive = 0;
            return -1;
        } else if (op == 0x9u) {
            lr_send_ws_control(&ws->tr, 0xAu, pl, plen);
            ws->rxLen -= consumed;
            if (ws->rxLen > 0) memmove(ws->rxBuf, ws->rxBuf + consumed, ws->rxLen);
            continue;
        } else if (op == wantOp) {
            size_t maxCopy = (nulTerm && outCap > 0) ? (outCap - 1u) : outCap;
            size_t copy = plen < maxCopy ? plen : maxCopy;
            if (outBuf != NULL && outCap > 0) {
                if (copy > 0 && pl != NULL) memcpy(outBuf, pl, copy);
                if (nulTerm) outBuf[copy] = '\0';
            }
            if (outLen != NULL) *outLen = copy;
            ws->rxLen -= consumed;
            if (ws->rxLen > 0) memmove(ws->rxBuf, ws->rxBuf + consumed, ws->rxLen);
            return 1;
        }
        ws->rxLen -= consumed;
        if (ws->rxLen > 0) memmove(ws->rxBuf, ws->rxBuf + consumed, ws->rxLen);
    }
    return 0;
}

int NitroPort_CloudWsRecvText(NitroCloudWs *ws, char *outBuf, size_t outCap, size_t *outLen)
{
    return cloud_ws_recv_frame(ws, 0x1u, (uint8_t *)outBuf, outCap, outLen, 1);
}

int NitroPort_CloudWsRecvBinary(NitroCloudWs *ws, uint8_t *outBuf, size_t outCap, size_t *outLen)
{
    return cloud_ws_recv_frame(ws, 0x2u, outBuf, outCap, outLen, 0);
}

void NitroPort_CloudWsClose(NitroCloudWs *ws)
{
    if (ws == NULL) return;
    if (ws->alive) {
        lr_send_ws_control(&ws->tr, 0x8u, NULL, 0);
    }
    lr_transport_close(&ws->tr);
    free(ws);
}

/* ------------------------------------------- DWC Cloud Matchmaking Bridge */

#define LR_DWC_PKT_CAP 16
#define LR_DWC_PKT_MAX 1536
typedef struct DwcCloudPkt {
    uint8_t aid;
    uint8_t reliable;
    uint16_t len;
    uint8_t data[LR_DWC_PKT_MAX];
} DwcCloudPkt;

static LightLock sDwcLock;
static LightEvent sDwcWake;
static int sDwcLockInit;
static Thread sDwcThread;
static volatile int sDwcRun;
static volatile int sDwcMatched;
static uint8_t sDwcSelfAid, sDwcPeerAid;
static int sDwcIsServer;
static int32_t sDwcPeerPid;
static char sDwcBucket[48], sDwcGame[24], sDwcName[20];
static int32_t sDwcLocalPid;
static DwcCloudPkt sDwcTx[LR_DWC_PKT_CAP], sDwcRx[LR_DWC_PKT_CAP];
static uint8_t sDwcTxHead, sDwcTxCount, sDwcRxHead, sDwcRxCount;

static void dwc_ensure_lock(void)
{
    if (!sDwcLockInit) {
        LightLock_Init(&sDwcLock);
        LightEvent_Init(&sDwcWake, RESET_ONESHOT);
        sDwcLockInit = 1;
    }
}

static void dwc_cloud_thread(void *arg)
{
    char path[96];
    uint8_t binBuf[LR_DWC_PKT_MAX + 16u];
    NitroCloudWs *ws;
    uint64_t lastPingNs;
    size_t jlen;
    (void)arg;

    snprintf(path, sizeof(path), "/dwc/%s", sDwcBucket[0] ? sDwcBucket : "default");
    ws = NitroPort_CloudWsOpen(path);
    if (ws == NULL) {
        LightLock_Lock(&sDwcLock);
        sDwcMatched = -1;
        LightLock_Unlock(&sDwcLock);
        sDwcRun = 0;
        return;
    }
    jlen = NitroLinkRoom_EncodeDwcJoinBin(binBuf, sizeof(binBuf), sDwcLocalPid, sDwcGame, sDwcName);
    if (jlen == 0 || NitroPort_CloudWsSendBinary(ws, binBuf, jlen) != 0) {
        NitroPort_CloudWsClose(ws);
        LightLock_Lock(&sDwcLock);
        sDwcMatched = -1;
        LightLock_Unlock(&sDwcLock);
        sDwcRun = 0;
        return;
    }
    lastPingNs = now_ns();

    while (sDwcRun && !sQuit && !sSuspended) {
        int sentAny = 0;
        for (;;) {
            DwcCloudPkt out;
            int hasOut = 0;
            size_t plen;
            LightLock_Lock(&sDwcLock);
            if (sDwcTxCount > 0) {
                out = sDwcTx[sDwcTxHead];
                sDwcTxHead = (uint8_t)((sDwcTxHead + 1u) % LR_DWC_PKT_CAP);
                sDwcTxCount--;
                hasOut = 1;
            }
            LightLock_Unlock(&sDwcLock);
            if (!hasOut) break;
            plen = NitroLinkRoom_EncodeDwcPktBin(binBuf, sizeof(binBuf), out.aid, out.reliable, out.data, out.len);
            if (plen > 0) {
                if (NitroPort_CloudWsSendBinary(ws, binBuf, plen) != 0) goto dwc_done;
                sentAny = 1;
            }
        }

        if (now_ns() - lastPingNs >= LR_CLOUD_PING_INTERVAL_NS) {
            if (NitroPort_CloudWsSendPing(ws) != 0) goto dwc_done;
            lastPingNs = now_ns();
        }

        {
            size_t rlen = 0;
            int rr = NitroPort_CloudWsRecvBinary(ws, binBuf, sizeof(binBuf), &rlen);
            if (rr < 0) goto dwc_done;
            if (rr > 0 && rlen >= 2u && binBuf[0] == NITRO_LR_BIN_MAGIC) {
                uint8_t kind = binBuf[1];
                if (kind == NITRO_LR_BIN_DWC_MATCHED) {
                    uint8_t sa = 0, pa = 1;
                    int srv = 0;
                    int32_t ppid = 0;
                    if (NitroLinkRoom_DecodeDwcMatchedBin(binBuf, rlen, &sa, &pa, &srv, &ppid)) {
                        LightLock_Lock(&sDwcLock);
                        sDwcSelfAid = sa;
                        sDwcPeerAid = pa;
                        sDwcIsServer = srv;
                        sDwcPeerPid = ppid;
                        sDwcMatched = 1;
                        LightLock_Unlock(&sDwcLock);
                    }
                } else if (kind == NITRO_LR_BIN_DWC_PEER_LEFT) {
                    LightLock_Lock(&sDwcLock);
                    sDwcMatched = -1;
                    LightLock_Unlock(&sDwcLock);
                    goto dwc_done;
                } else if (kind == NITRO_LR_BIN_DWC_PKT) {
                    uint8_t fromAid = 0, rel = 1;
                    const uint8_t *pl = NULL;
                    size_t plen = 0;
                    if (NitroLinkRoom_DecodeDwcPktBin(binBuf, rlen, &fromAid, &rel, &pl, &plen) &&
                        plen > 0 && plen <= LR_DWC_PKT_MAX) {
                        (void)rel;
                        LightLock_Lock(&sDwcLock);
                        if (sDwcRxCount < LR_DWC_PKT_CAP) {
                            uint8_t idx = (uint8_t)((sDwcRxHead + sDwcRxCount) % LR_DWC_PKT_CAP);
                            sDwcRx[idx].aid = fromAid;
                            sDwcRx[idx].len = (uint16_t)plen;
                            memcpy(sDwcRx[idx].data, pl, plen);
                            sDwcRxCount++;
                        }
                        LightLock_Unlock(&sDwcLock);
                    }
                }
            } else if (!sentAny) {
                LightEvent_WaitTimeout(&sDwcWake, 4000000LL);
            }
        }
    }
dwc_done:
    NitroPort_CloudWsClose(ws);
    if (sDwcRun) {
        LightLock_Lock(&sDwcLock);
        sDwcMatched = -1;
        LightLock_Unlock(&sDwcLock);
    }
    sDwcRun = 0;
}

int NitroPort_DwcCloudStart(const char *bucket, const char *game, const char *name, int32_t pid)
{
    dwc_ensure_lock();
    NitroPort_DwcCloudStop();
    LightLock_Lock(&sDwcLock);
    snprintf(sDwcBucket, sizeof(sDwcBucket), "%s", (bucket != NULL && bucket[0]) ? bucket : "default");
    snprintf(sDwcGame, sizeof(sDwcGame), "%s", (game != NULL && game[0]) ? game : "boundless-b2");
    snprintf(sDwcName, sizeof(sDwcName), "%s", (name != NULL && name[0]) ? name : "Player");
    sDwcLocalPid = pid;
    sDwcMatched = 0;
    sDwcTxHead = sDwcTxCount = 0;
    sDwcRxHead = sDwcRxCount = 0;
    sDwcRun = 1;
    LightLock_Unlock(&sDwcLock);
    sDwcThread = threadCreate(dwc_cloud_thread, NULL, 32 * 1024, 0x35, 0, false);
    if (sDwcThread == NULL) {
        sDwcRun = 0;
        return -1;
    }
    return 0;
}

int NitroPort_DwcCloudPollMatch(uint8_t *outSelfAid, uint8_t *outPeerAid, int *outIsServer, int32_t *outPeerPid)
{
    int m;
    if (!sDwcLockInit) return 0;
    LightLock_Lock(&sDwcLock);
    m = sDwcMatched;
    if (m > 0) {
        if (outSelfAid) *outSelfAid = sDwcSelfAid;
        if (outPeerAid) *outPeerAid = sDwcPeerAid;
        if (outIsServer) *outIsServer = sDwcIsServer;
        if (outPeerPid) *outPeerPid = sDwcPeerPid;
    }
    LightLock_Unlock(&sDwcLock);
    return m;
}

int NitroPort_DwcCloudSend(uint8_t toAid, int reliable, const uint8_t *data, size_t len)
{
    int ok = -1;
    if (!sDwcLockInit || !sDwcRun || data == NULL || len == 0 || len > LR_DWC_PKT_MAX) return -1;
    LightLock_Lock(&sDwcLock);
    if (sDwcTxCount < LR_DWC_PKT_CAP) {
        uint8_t idx = (uint8_t)((sDwcTxHead + sDwcTxCount) % LR_DWC_PKT_CAP);
        sDwcTx[idx].aid = toAid;
        sDwcTx[idx].reliable = reliable ? 1u : 0u;
        sDwcTx[idx].len = (uint16_t)len;
        memcpy(sDwcTx[idx].data, data, len);
        sDwcTxCount++;
        ok = 0;
    }
    LightLock_Unlock(&sDwcLock);
    if (ok == 0) LightEvent_Signal(&sDwcWake);
    return ok;
}

size_t NitroPort_DwcCloudPop(uint8_t *outFromAid, uint8_t *outBuf, size_t outCap)
{
    size_t n = 0;
    if (!sDwcLockInit || outBuf == NULL || outCap == 0) return 0;
    LightLock_Lock(&sDwcLock);
    if (sDwcRxCount > 0) {
        uint8_t idx = sDwcRxHead;
        n = sDwcRx[idx].len;
        if (n > outCap) n = outCap;
        if (outFromAid) *outFromAid = sDwcRx[idx].aid;
        memcpy(outBuf, sDwcRx[idx].data, n);
        sDwcRxHead = (uint8_t)((sDwcRxHead + 1u) % LR_DWC_PKT_CAP);
        sDwcRxCount--;
    }
    LightLock_Unlock(&sDwcLock);
    return n;
}

void NitroPort_DwcCloudStop(void)
{
    sDwcRun = 0;
    if (sDwcLockInit) {
        LightEvent_Signal(&sDwcWake);
    }
    if (sDwcThread != NULL) {
        threadJoin(sDwcThread, 2000000000ULL);
        threadFree(sDwcThread);
        sDwcThread = NULL;
    }
    if (sDwcLockInit) {
        LightLock_Lock(&sDwcLock);
        sDwcMatched = 0;
        sDwcTxHead = sDwcTxCount = 0;
        sDwcRxHead = sDwcRxCount = 0;
        LightLock_Unlock(&sDwcLock);
    }
}
