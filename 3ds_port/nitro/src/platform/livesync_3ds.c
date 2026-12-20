/*
 * 3DS LiveSync HTTP + RFC 6455 WebSocket + mDNS server (NSA-style non-blocking soc:U).
 *
 * Runs on a single low-priority Core-0 thread (below GameThread, off Core 2/3):
 *   - Shares one socInit() instance with net_3ds.c via NitroPort_SocEnsureReady()
 *   - All sockets O_NONBLOCK, zero-timeout poll(), LightEvent_WaitTimeout() naps
 *   - Graceful close (shutdown SHUT_WR + brief drain) so soc:U flushes TX tails
 *   - Pauses cleanly on APT suspend/sleep and auto-resumes if C-Gear LiveSync is on
 *   - Safe GameThread snapshot/box staging via NitroPort_LiveSyncPollGame()
 */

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

#include <mbedtls/ctr_drbg.h>
#include <mbedtls/entropy.h>
#include <mbedtls/pk.h>
#include <mbedtls/ssl.h>
#include <mbedtls/x509_crt.h>

#include <nitro_port_livesync.h>
#include <nitro_port_linkroom.h>
#include <nitro_port_online.h>
#include <nitro_port_options.h>
#include <nitro_port_otel.h>

/* Platform hooks from other modules (declared cleanly without nitro.h). */
void NitroPort_Log(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
void NitroPort_CardFlush(void);
const char *NitroPort_CardSavePath(void);
int NitroPort_SocEnsureReady(void);

#define LS_MDNS_PORT           5353
#define LS_MDNS_GROUP          "224.0.0.251"
#define LS_MAX_WS_CLIENTS      2
#define LS_MAX_OTEL_WS_CLIENTS 2
#define LS_EVENT_RING          64
#define LS_CHUNK_SIZE      4096
#define LS_HTTP_HEAD_MAX   2048
#define LS_WS_RX_MAX       512
#define LS_SEND_TIMEOUT_MS 3000
#define LS_SNAP_TIMEOUT_NS 1500000000LL /* 1.5 s */
#define LS_TLS_CERT_CAP    8192
#define LS_TLS_KEY_CAP     2048
#define LS_TLS_DOMAIN      "lan.pokebw.dev"

typedef struct LsConn {
    int fd;
    int isTls;
    int tlsReady;
    int hasPeek;
    uint8_t peekByte;
    mbedtls_ssl_context ssl;
} LsConn;

typedef struct WsClient {
    LsConn *conn;
    uint8_t rx[LS_WS_RX_MAX];
    size_t rxLen;
    uint8_t needHello;
    uint8_t needSnapshot;
    uint8_t wantAllBoxes;
    uint8_t nextBoxToSend;
    int8_t wantSingleBox;
    uint8_t otelSubscribed;
    uint8_t otelWantMetrics;
    uint8_t otelWantTraces;
    uint8_t otelWantLogs;
    uint8_t otelMinSeverity;
    uint32_t otelLastMetricsSeq;
    uint32_t otelLastTraceSeq;
    uint32_t otelLastLogSeq;
    u64 lastActivityMs;
} WsClient;

typedef struct OtelWsClient {
    LsConn *conn;
    uint8_t rx[LS_WS_RX_MAX];
    size_t rxLen;
    uint8_t needHello;
    uint8_t needSnapshot;
    uint8_t wantMetrics;
    uint8_t wantTraces;
    uint8_t wantLogs;
    uint8_t minSeverity;
    uint32_t lastMetricsSeq;
    uint32_t lastTraceSeq;
    uint32_t lastLogSeq;
    u64 lastActivityMs;
} OtelWsClient;

/* ---- Synchronization & control state ---- */
static int sInited;
static LightLock sLock;
static LightEvent sWake;
static LightEvent sSnapDone;
static Thread sThread;
static volatile int sThreadRunning;
static volatile int sQuit;
static volatile int sEnabled;
static volatile int sSuspended;
static volatile int sActivityFlag;

/* ---- Network runtime status ---- */
static uint8_t sState = NITRO_LIVESYNC_OFF;
static uint16_t sPort = NITRO_LIVESYNC_DEFAULT_PORT;
static uint32_t sIpHost;
static uint32_t sSeq;
static uint32_t sEventsSent;
static char sSession[16] = "00000000";
static char sHostname[40] = "pokebw.local";
static int sAcReady;

static int sListenFd = -1;
static int sMdnsFd = -1;
static WsClient sWs[LS_MAX_WS_CLIENTS];
static OtelWsClient sOtelWs[LS_MAX_OTEL_WS_CLIENTS];
static volatile int sOtelSubCount;

/* Staging buffers used exclusively by ls_server_thread for streaming OTLP/JSON */
static NitroOtelMetricsSnapshot sOtelMetricsTmp;
static NitroOtelLogRecord sOtelLogsTmp[32];
static NitroOtelSpanRecord sOtelSpansTmp[24];

/* ---- Direct LAN TLS (*.lan.pokebw.dev via 3ds-mbedtls server) ---- */
static int sTlsConfigured;
static mbedtls_ssl_config sTlsConf;
static mbedtls_x509_crt sTlsCert;
static mbedtls_pk_context sTlsKey;
static mbedtls_entropy_context sTlsEntropy;
static mbedtls_ctr_drbg_context sTlsDrbg;
static uint64_t sTlsExpiresAtMs;
static uint32_t sTlsRegisteredIp;
static u64 sTlsNextSyncMs;
static u64 sTlsBackoffMs = 5000;
static char sTlsHostname[64];
static char sTlsLastError[64];
static char sTlsRespBuf[16384];
static char sTlsCertBuf[LS_TLS_CERT_CAP];
static char sTlsKeyBuf[LS_TLS_KEY_CAP];

/* ---- Cloud LiveSync Mirror (wss://unova-link.../livesync/<token>?role=host) ---- */
static NitroCloudWs *sCloudWs;
static char sCloudToken[24] = "pokebw-00000000";
static u64 sCloudNextRetryMs;
static u64 sCloudBackoffMs = 5000;
static u64 sCloudLastPingMs;
static uint8_t sCloudNeedSnap;
static uint8_t sCloudWantAllBoxes;
static uint8_t sCloudNextBox;
static int8_t sCloudWantSingleBox = -1;
static char sCloudJsonBuf[65536];

/* ---- Event ring buffer (GameThread -> WS thread) ---- */
static NitroLiveSyncEvent sRing[LS_EVENT_RING];
static uint32_t sRingHead;
static uint32_t sRingCount;

/* ---- Game-thread provider & staging buffers ---- */
static NitroLiveSyncProvider sProvider;
static int sHasProvider;

static volatile int sSnapReq; /* 0=idle, 1=requested, 2=ready, 3=failed */
static NitroLiveSyncSnapshot sSnapStage;

static volatile int sBoxReq; /* 0=idle, 1=requested, 2=ready, 3=failed */
static uint8_t sBoxReqIdx;
static NitroLiveSyncBox sBoxStage;

static volatile int sPartyDirty;
static volatile int sPartyReady;
static NitroLiveSyncMon sPartyStage[NITRO_LIVESYNC_MAX_PARTY];
static uint8_t sPartyStageCount;

static volatile uint64_t sBoxDirtyMask;
static volatile int sBoxEvtReady;
static NitroLiveSyncBox sBoxEvtStage;

/* ---- Coalesced battle state staging (avoids bloating sRing[64]) ---- */
static NitroLiveSyncBattleInfo sBattleStage;    /* Protected by sLock */
static NitroLiveSyncBattleInfo sBattleTx;       /* Server thread scratch */
static NitroLiveSyncBattleInfo sBattleLastSent; /* Server thread diff baseline */
static uint8_t sBattleStartPending;             /* Protected by sLock */
static uint8_t sBattleUpdatePending;            /* Protected by sLock */
static uint8_t sBattleHasLastSent;              /* Server thread only */

/* ---- Coalesced player position staging (rate-limited latest state) ---- */
static NitroLiveSyncPlayerPos sPosStage;        /* Protected by sLock */
static uint8_t sPosPending;                     /* Protected by sLock */
static u64 sPosLastSentMs;                      /* Server thread only */
static uint16_t sPosLastSentZone = 0xFFFFu;     /* Server thread only */

/* ---------------------------------------------------------------- helpers */

static void ls_ensure_init(void)
{
    int i;

    if (sInited) {
        return;
    }
    LightLock_Init(&sLock);
    LightEvent_Init(&sWake, RESET_ONESHOT);
    LightEvent_Init(&sSnapDone, RESET_ONESHOT);
    for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
        sWs[i].conn = NULL;
        sWs[i].wantSingleBox = -1;
    }
    for (i = 0; i < LS_MAX_OTEL_WS_CLIENTS; i++) {
        sOtelWs[i].conn = NULL;
    }
    sInited = 1;
}

static void ls_new_session(void)
{
    uint32_t r = (uint32_t)svcGetSystemTick() ^ (uint32_t)osGetTime() ^ (sSeq * 2654435761u);
    snprintf(sSession, sizeof(sSession), "%08lx", (unsigned long)r);
    if (strcmp(sCloudToken, "pokebw-00000000") == 0) {
        snprintf(sCloudToken, sizeof(sCloudToken), "pokebw-%08lx", (unsigned long)r);
    }
    sSeq = 0;
}

static uint16_t ls_configured_port(void)
{
    int p = NitroPort_LiveSyncPort();
    if (p >= 1024 && p <= 65535) {
        return (uint16_t)p;
    }
    return NITRO_LIVESYNC_DEFAULT_PORT;
}

static void ls_set_nonblocking(int fd)
{
    int fl = fcntl(fd, F_GETFL, 0);
    fcntl(fd, F_SETFL, (fl < 0 ? 0 : fl) | O_NONBLOCK);
}

static int ls_nap_ms(int waited)
{
    if (waited < 5) return 1;
    if (waited < 40) return 5;
    if (waited < 500) return 15;
    return 30;
}

static int ls_wait_fd(int fd, short events, int timeoutMs)
{
    int waited = 0;

    while (!sQuit && sEnabled && !sSuspended) {
        struct pollfd p;
        int r;

        p.fd = fd;
        p.events = events;
        p.revents = 0;
        r = poll(&p, 1, 0);
        if (r > 0) {
            return (p.revents & (events | POLLHUP | POLLERR)) != 0 ? 1 : 0;
        }
        if (r < 0) {
            return 0;
        }
        if (timeoutMs >= 0 && waited >= timeoutMs) {
            return 0;
        }
        {
            int nap = ls_nap_ms(waited);
            svcSleepThread((s64)nap * 1000000LL);
            waited += nap;
        }
    }
    return 0;
}

static int ls_tls_bio_send(void *ctx, const unsigned char *buf, size_t len)
{
    LsConn *c = (LsConn *)ctx;
    int r = (int)send(c->fd, buf, len, 0);
    if (r < 0) {
        if (errno == EAGAIN || errno == EWOULDBLOCK) {
            return MBEDTLS_ERR_SSL_WANT_WRITE;
        }
        return -1;
    }
    return r;
}

static int ls_tls_bio_recv(void *ctx, unsigned char *buf, size_t len)
{
    LsConn *c = (LsConn *)ctx;
    size_t offset = 0;

    if (len == 0) {
        return 0;
    }
    if (c->hasPeek) {
        buf[0] = c->peekByte;
        c->hasPeek = 0;
        offset = 1;
        if (len == 1) {
            return 1;
        }
    }
    {
        int r = (int)recv(c->fd, buf + offset, len - offset, 0);
        if (r > 0) {
            return (int)offset + r;
        }
        if (offset > 0) {
            return (int)offset;
        }
        if (r < 0) {
            if (errno == EAGAIN || errno == EWOULDBLOCK) {
                return MBEDTLS_ERR_SSL_WANT_READ;
            }
            return -1;
        }
        return MBEDTLS_ERR_SSL_PEER_CLOSE_NOTIFY;
    }
}

static int ls_conn_send_all(LsConn *c, const void *data, size_t len)
{
    const uint8_t *p = (const uint8_t *)data;

    if (c == NULL || c->fd < 0) {
        return -1;
    }
    while (len > 0) {
        if (c->isTls && c->tlsReady) {
            int r = mbedtls_ssl_write(&c->ssl, p, len);
            if (r > 0) {
                p += (size_t)r;
                len -= (size_t)r;
                continue;
            }
            if (r == MBEDTLS_ERR_SSL_WANT_WRITE || r == MBEDTLS_ERR_SSL_WANT_READ) {
                short ev = (r == MBEDTLS_ERR_SSL_WANT_READ) ? POLLIN : POLLOUT;
                if (!ls_wait_fd(c->fd, ev, LS_SEND_TIMEOUT_MS)) {
                    return -1;
                }
                continue;
            }
            return -1;
        } else {
            ssize_t n = send(c->fd, p, len, 0);
            if (n > 0) {
                p += (size_t)n;
                len -= (size_t)n;
                continue;
            }
            if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
                if (!ls_wait_fd(c->fd, POLLOUT, LS_SEND_TIMEOUT_MS)) {
                    return -1;
                }
                continue;
            }
            return -1;
        }
    }
    return 0;
}

/* Returns >0 bytes read, 0 on EAGAIN/would-block, -1 on EOF or fatal error. */
static int ls_conn_recv_nb(LsConn *c, void *buf, size_t len)
{
    uint8_t *out = (uint8_t *)buf;
    size_t offset = 0;

    if (c == NULL || c->fd < 0 || len == 0) {
        return -1;
    }
    if (c->isTls && c->tlsReady) {
        int r = mbedtls_ssl_read(&c->ssl, out, len);
        if (r > 0) {
            return r;
        }
        if (r == MBEDTLS_ERR_SSL_WANT_READ || r == MBEDTLS_ERR_SSL_WANT_WRITE) {
            return 0;
        }
        return -1;
    }
    if (c->hasPeek) {
        out[0] = c->peekByte;
        c->hasPeek = 0;
        offset = 1;
        if (len == 1) {
            return 1;
        }
    }
    {
        ssize_t n = recv(c->fd, out + offset, len - offset, 0);
        if (n > 0) {
            return (int)offset + (int)n;
        }
        if (offset > 0) {
            return (int)offset;
        }
        if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
            return 0;
        }
        return -1;
    }
}

static int ls_conn_has_pending_rx(const LsConn *c)
{
    if (c == NULL || c->fd < 0) return 0;
    if (c->hasPeek) return 1;
    if (c->isTls && c->tlsReady && mbedtls_ssl_get_bytes_avail(&c->ssl) > 0) return 1;
    return 0;
}

static void ls_conn_destroy(LsConn *c, int gentle)
{
    char drain[256];
    int waited = 0;

    if (c == NULL) {
        return;
    }
    if (c->tlsReady) {
        if (gentle) {
            mbedtls_ssl_close_notify(&c->ssl);
        }
        mbedtls_ssl_free(&c->ssl);
        c->tlsReady = 0;
    }
    if (c->fd >= 0) {
        if (gentle) {
            shutdown(c->fd, SHUT_WR);
            while (waited < 250) {
                ssize_t r = recv(c->fd, drain, sizeof(drain), 0);
                if (r == 0 || (r < 0 && errno != EAGAIN && errno != EWOULDBLOCK)) {
                    break;
                }
                if (r < 0) {
                    int nap = ls_nap_ms(waited);
                    svcSleepThread((s64)nap * 1000000LL);
                    waited += nap;
                }
            }
        }
        closesocket(c->fd);
        c->fd = -1;
    }
    free(c);
}

static void ls_recount_otel_subs(void)
{
    int i, count = 0;
    for (i = 0; i < LS_MAX_OTEL_WS_CLIENTS; i++) {
        if (sOtelWs[i].conn != NULL) count++;
    }
    for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
        if (sWs[i].conn != NULL && sWs[i].otelSubscribed) count++;
    }
    __atomic_store_n(&sOtelSubCount, count, __ATOMIC_RELEASE);
}

static void ls_otel_notify(void)
{
    if (__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE) &&
        !__atomic_load_n(&sSuspended, __ATOMIC_ACQUIRE) &&
        __atomic_load_n(&sOtelSubCount, __ATOMIC_ACQUIRE) > 0) {
        LightEvent_Signal(&sWake);
    }
}

static void ls_close_ws_slot(int i)
{
    if (sWs[i].conn != NULL) {
        ls_conn_destroy(sWs[i].conn, 0);
        sWs[i].conn = NULL;
    }
    sWs[i].rxLen = 0;
    sWs[i].needHello = 0;
    sWs[i].needSnapshot = 0;
    sWs[i].wantAllBoxes = 0;
    sWs[i].wantSingleBox = -1;
    sWs[i].otelSubscribed = 0;
    ls_recount_otel_subs();
}

static void ls_close_otel_ws_slot(int i)
{
    if (sOtelWs[i].conn != NULL) {
        ls_conn_destroy(sOtelWs[i].conn, 0);
        sOtelWs[i].conn = NULL;
    }
    sOtelWs[i].rxLen = 0;
    sOtelWs[i].needHello = 0;
    sOtelWs[i].needSnapshot = 0;
    ls_recount_otel_subs();
}

static int ls_count_clients(void)
{
    int i, count = 0;
    for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
        if (sWs[i].conn != NULL) {
            count++;
        }
    }
    for (i = 0; i < LS_MAX_OTEL_WS_CLIENTS; i++) {
        if (sOtelWs[i].conn != NULL) {
            count++;
        }
    }
    return count;
}

/* ------------------------------------------- Direct LAN TLS (mbedTLS srv) */

static void ls_tls_close_all_tls_ws(void)
{
    int i;
    for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
        if (sWs[i].conn != NULL && sWs[i].conn->isTls) {
            ls_close_ws_slot(i);
        }
    }
    for (i = 0; i < LS_MAX_OTEL_WS_CLIENTS; i++) {
        if (sOtelWs[i].conn != NULL && sOtelWs[i].conn->isTls) {
            ls_close_otel_ws_slot(i);
        }
    }
}

static void ls_tls_free_config(void)
{
    ls_tls_close_all_tls_ws();
    if (sTlsConfigured) {
        mbedtls_ssl_config_free(&sTlsConf);
        mbedtls_x509_crt_free(&sTlsCert);
        mbedtls_pk_free(&sTlsKey);
        mbedtls_ctr_drbg_free(&sTlsDrbg);
        mbedtls_entropy_free(&sTlsEntropy);
        sTlsConfigured = 0;
    }
}

static void ls_tls_build_path(char *out, size_t cap, const char *filename)
{
    const char *savePath = NitroPort_CardSavePath();
    if (savePath != NULL && savePath[0] != '\0') {
        const char *lastSlash = strrchr(savePath, '/');
        if (lastSlash != NULL) {
            /* Prefer parent dir (sdmc:/3ds/pokebw-3ds) so all variants share the cert */
            const char *p = lastSlash;
            while (p > savePath && *(p - 1) != '/') p--;
            if (p > savePath + 1) {
                size_t dirLen = (size_t)((p - 1) - savePath);
                if (dirLen + 1 + strlen(filename) + 1 <= cap) {
                    memcpy(out, savePath, dirLen);
                    snprintf(out + dirLen, cap - dirLen, "/%s", filename);
                    return;
                }
            }
            {
                size_t dirLen = (size_t)(lastSlash - savePath);
                if (dirLen + 1 + strlen(filename) + 1 <= cap) {
                    memcpy(out, savePath, dirLen);
                    snprintf(out + dirLen, cap - dirLen, "/%s", filename);
                    return;
                }
            }
        }
    }
    snprintf(out, cap, "sdmc:/3ds/pokebw-3ds/%s", filename);
}

static int ls_tls_apply_pem(const char *certPem, const char *keyPem, uint64_t expiresAtMs)
{
    mbedtls_ssl_config conf;
    mbedtls_x509_crt cert;
    mbedtls_pk_context key;
    mbedtls_entropy_context entropy;
    mbedtls_ctr_drbg_context drbg;
    size_t certLen, keyLen;

    if (certPem == NULL || keyPem == NULL || !certPem[0] || !keyPem[0]) {
        return -1;
    }
    {
        static int sLsSslcReady;
        if (!sLsSslcReady) {
            if (R_SUCCEEDED(sslcInit(0))) {
                sLsSslcReady = 1;
            }
        }
    }
    certLen = strlen(certPem) + 1;
    keyLen = strlen(keyPem) + 1;

    mbedtls_ssl_config_init(&conf);
    mbedtls_x509_crt_init(&cert);
    mbedtls_pk_init(&key);
    mbedtls_entropy_init(&entropy);
    mbedtls_ctr_drbg_init(&drbg);

    if (mbedtls_ctr_drbg_seed(&drbg, mbedtls_entropy_func, &entropy,
                              (const unsigned char *)"pokebw-ls-tls", 13) != 0 ||
        mbedtls_x509_crt_parse(&cert, (const unsigned char *)certPem, certLen) != 0 ||
        mbedtls_pk_parse_key(&key, (const unsigned char *)keyPem, keyLen, NULL, 0) != 0 ||
        mbedtls_ssl_config_defaults(&conf, MBEDTLS_SSL_IS_SERVER,
                                    MBEDTLS_SSL_TRANSPORT_STREAM,
                                    MBEDTLS_SSL_PRESET_DEFAULT) != 0) {
        mbedtls_ssl_config_free(&conf);
        mbedtls_x509_crt_free(&cert);
        mbedtls_pk_free(&key);
        mbedtls_ctr_drbg_free(&drbg);
        mbedtls_entropy_free(&entropy);
        return -1;
    }

    mbedtls_ssl_conf_rng(&conf, mbedtls_ctr_drbg_random, &drbg);
    if (cert.next != NULL) {
        mbedtls_ssl_conf_ca_chain(&conf, cert.next, NULL);
    }
    if (mbedtls_ssl_conf_own_cert(&conf, &cert, &key) != 0) {
        mbedtls_ssl_config_free(&conf);
        mbedtls_x509_crt_free(&cert);
        mbedtls_pk_free(&key);
        mbedtls_ctr_drbg_free(&drbg);
        mbedtls_entropy_free(&entropy);
        return -1;
    }

    /*
     * mbedtls_ssl_conf_own_cert / rng store pointers to cert, key, drbg, so
     * move the structs only after freeing the old config and re-binding pointers
     * to our static storage.
     */
    mbedtls_ssl_config_free(&conf);
    mbedtls_x509_crt_free(&cert);
    mbedtls_pk_free(&key);
    mbedtls_ctr_drbg_free(&drbg);
    mbedtls_entropy_free(&entropy);

    ls_tls_free_config();
    mbedtls_ssl_config_init(&sTlsConf);
    mbedtls_x509_crt_init(&sTlsCert);
    mbedtls_pk_init(&sTlsKey);
    mbedtls_entropy_init(&sTlsEntropy);
    mbedtls_ctr_drbg_init(&sTlsDrbg);

    if (mbedtls_ctr_drbg_seed(&sTlsDrbg, mbedtls_entropy_func, &sTlsEntropy,
                              (const unsigned char *)"pokebw-ls-tls", 13) != 0 ||
        mbedtls_x509_crt_parse(&sTlsCert, (const unsigned char *)certPem, certLen) != 0 ||
        mbedtls_pk_parse_key(&sTlsKey, (const unsigned char *)keyPem, keyLen, NULL, 0) != 0 ||
        mbedtls_ssl_config_defaults(&sTlsConf, MBEDTLS_SSL_IS_SERVER,
                                    MBEDTLS_SSL_TRANSPORT_STREAM,
                                    MBEDTLS_SSL_PRESET_DEFAULT) != 0) {
        mbedtls_ssl_config_free(&sTlsConf);
        mbedtls_x509_crt_free(&sTlsCert);
        mbedtls_pk_free(&sTlsKey);
        mbedtls_ctr_drbg_free(&sTlsDrbg);
        mbedtls_entropy_free(&sTlsEntropy);
        return -1;
    }
    mbedtls_ssl_conf_rng(&sTlsConf, mbedtls_ctr_drbg_random, &sTlsDrbg);
    if (sTlsCert.next != NULL) {
        mbedtls_ssl_conf_ca_chain(&sTlsConf, sTlsCert.next, NULL);
    }
    if (mbedtls_ssl_conf_own_cert(&sTlsConf, &sTlsCert, &sTlsKey) != 0) {
        mbedtls_ssl_config_free(&sTlsConf);
        mbedtls_x509_crt_free(&sTlsCert);
        mbedtls_pk_free(&sTlsKey);
        mbedtls_ctr_drbg_free(&sTlsDrbg);
        mbedtls_entropy_free(&sTlsEntropy);
        return -1;
    }

    sTlsConfigured = 1;
    sTlsExpiresAtMs = expiresAtMs;
    NitroPort_Log("[livesync] LAN TLS server ready (expiresAtMs=%llu)", (unsigned long long)expiresAtMs);
    return 0;
}

static size_t ls_read_text_file(const char *path, char *out, size_t cap)
{
    FILE *f = fopen(path, "rb");
    size_t n;
    if (f == NULL || cap == 0) return 0;
    n = fread(out, 1, cap - 1, f);
    fclose(f);
    out[n] = '\0';
    return n;
}

static void ls_write_text_file(const char *path, const char *data)
{
    FILE *f = fopen(path, "wb");
    if (f == NULL || data == NULL) return;
    fwrite(data, 1, strlen(data), f);
    fclose(f);
}

static void ls_tls_load_from_disk(void)
{
    char certPath[192], keyPath[192], metaPath[192], metaBuf[64];
    uint64_t expMs = 0;

    if (sTlsConfigured) return;
    ls_tls_build_path(certPath, sizeof(certPath), "lan_tls_cert.pem");
    ls_tls_build_path(keyPath, sizeof(keyPath), "lan_tls_key.pem");
    ls_tls_build_path(metaPath, sizeof(metaPath), "lan_tls_meta.txt");

    if (ls_read_text_file(certPath, sTlsCertBuf, sizeof(sTlsCertBuf)) == 0 ||
        ls_read_text_file(keyPath, sTlsKeyBuf, sizeof(sTlsKeyBuf)) == 0) {
        return;
    }
    if (ls_read_text_file(metaPath, metaBuf, sizeof(metaBuf)) > 0) {
        expMs = strtoull(metaBuf, NULL, 10);
    }
    if (ls_tls_apply_pem(sTlsCertBuf, sTlsKeyBuf, expMs) == 0) {
        NitroPort_Log("[livesync] loaded cached LAN TLS cert from SD");
    }
}

static void ls_tls_save_to_disk(const char *certPem, const char *keyPem, uint64_t expiresAtMs)
{
    char certPath[192], keyPath[192], metaPath[192], metaBuf[48];

    ls_tls_build_path(certPath, sizeof(certPath), "lan_tls_cert.pem");
    ls_tls_build_path(keyPath, sizeof(keyPath), "lan_tls_key.pem");
    ls_tls_build_path(metaPath, sizeof(metaPath), "lan_tls_meta.txt");
    snprintf(metaBuf, sizeof(metaBuf), "%llu\n", (unsigned long long)expiresAtMs);

    ls_write_text_file(certPath, certPem);
    ls_write_text_file(keyPath, keyPem);
    ls_write_text_file(metaPath, metaBuf);
}

static void ls_tls_sync_step(void)
{
    u64 now = osGetTime();
    char reqBody[160];
    char hostOut[64];
    int status = 0;
    int certReady = 0;
    uint64_t expMs = 0;

    if (sIpHost == 0 || !NitroLiveSync_IsRfc1918(sIpHost)) {
        return;
    }
    if (!NitroPort_LinkRoomHasRelayUrl()) {
        return;
    }
    if (sTlsRegisteredIp == sIpHost && sTlsConfigured && now < sTlsNextSyncMs) {
        return;
    }
    if (now < sTlsNextSyncMs && sTlsRegisteredIp == sIpHost) {
        return;
    }
    if (now < sTlsNextSyncMs && sTlsBackoffMs > 5000 && sTlsRegisteredIp != sIpHost) {
        /* Still backing off after a previous failure */
        return;
    }

    snprintf(reqBody, sizeof(reqBody),
             "{\"ip\":\"%u.%u.%u.%u\",\"port\":%u,\"mdns\":\"%s\",\"haveExpiresAtMs\":%llu}",
             (unsigned)((sIpHost >> 24) & 0xFFu), (unsigned)((sIpHost >> 16) & 0xFFu),
             (unsigned)((sIpHost >> 8) & 0xFFu), (unsigned)(sIpHost & 0xFFu),
             (unsigned)sPort, sHostname,
             (unsigned long long)(sTlsConfigured ? sTlsExpiresAtMs : 0ULL));

    {
        int httpRc = NitroPort_RelayHttpJson("POST", "/api/v1/lan/register", reqBody,
                                             sTlsRespBuf, sizeof(sTlsRespBuf), &status);
        int parseRc = -1;
        if (httpRc == 0 && status >= 200 && status < 300) {
            parseRc = NitroLiveSync_ParseLanRegisterJson(sTlsRespBuf, hostOut, sizeof(hostOut),
                                                         &certReady, &expMs,
                                                         sTlsCertBuf, sizeof(sTlsCertBuf),
                                                         sTlsKeyBuf, sizeof(sTlsKeyBuf));
        }
        if (httpRc == 0 && status >= 200 && status < 300 && parseRc == 0) {
            sTlsRegisteredIp = sIpHost;
            sTlsBackoffMs = 5000;
            if (hostOut[0] != '\0') {
                LightLock_Lock(&sLock);
                snprintf(sTlsHostname, sizeof(sTlsHostname), "%s", hostOut);
                LightLock_Unlock(&sLock);
            }
            if (certReady && sTlsCertBuf[0] != '\0' && sTlsKeyBuf[0] != '\0') {
                if (ls_tls_apply_pem(sTlsCertBuf, sTlsKeyBuf, expMs) == 0) {
                    ls_tls_save_to_disk(sTlsCertBuf, sTlsKeyBuf, expMs);
                    sTlsLastError[0] = '\0';
                } else {
                    snprintf(sTlsLastError, sizeof(sTlsLastError), "pem_parse_failed");
                }
                /* Keep same-WAN auto-discovery fresh and check for 60-day cert renewals */
                sTlsNextSyncMs = now + 8ULL * 60ULL * 1000ULL;
            } else if (certReady && sTlsConfigured && expMs == sTlsExpiresAtMs) {
                sTlsLastError[0] = '\0';
                sTlsNextSyncMs = now + 8ULL * 60ULL * 1000ULL;
            } else {
                snprintf(sTlsLastError, sizeof(sTlsLastError), "cert_pending");
                sTlsNextSyncMs = now + 10000ULL;
            }
            NitroPort_Log("[livesync] LAN DNS registered: wss://%s:%u/ws (certReady=%d)",
                          hostOut[0] ? hostOut : sTlsHostname, (unsigned)sPort, certReady);
        } else {
            if (httpRc != 0) {
                snprintf(sTlsLastError, sizeof(sTlsLastError), "relay_http_err");
            } else if (status < 200 || status >= 300) {
                snprintf(sTlsLastError, sizeof(sTlsLastError), "http_%d", status);
            } else {
                snprintf(sTlsLastError, sizeof(sTlsLastError), "json_parse_err");
            }
            NitroPort_Log("[livesync] LAN register failed (%s)", sTlsLastError);
            sTlsNextSyncMs = now + sTlsBackoffMs;
            if (sTlsBackoffMs < 60000) {
                sTlsBackoffMs *= 2;
                if (sTlsBackoffMs > 60000) sTlsBackoffMs = 60000;
            }
        }
    }
}

/* Accepts raw fd, sniffs 1st byte for TLS ClientHello (0x16) vs plaintext HTTP. */
static LsConn *ls_conn_negotiate(int cfd)
{
    LsConn *c;
    uint8_t firstByte = 0;
    int gotFirst = 0;
    u64 deadline = osGetTime() + 2500ULL;

    while (!sQuit && sEnabled && !sSuspended && osGetTime() < deadline) {
        ssize_t r = recv(cfd, &firstByte, 1, 0);
        if (r == 1) {
            gotFirst = 1;
            break;
        }
        if (r < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
            if (!ls_wait_fd(cfd, POLLIN, 250)) {
                continue;
            }
            continue;
        }
        break;
    }
    if (!gotFirst) {
        closesocket(cfd);
        return NULL;
    }

    c = (LsConn *)calloc(1, sizeof(LsConn));
    if (c == NULL) {
        closesocket(cfd);
        return NULL;
    }
    c->fd = cfd;
    c->hasPeek = 1;
    c->peekByte = firstByte;

    if (firstByte == 0x16u) {
        u64 hsDeadline;
        if (!sTlsConfigured) {
            ls_conn_destroy(c, 0);
            return NULL;
        }
        mbedtls_ssl_init(&c->ssl);
        if (mbedtls_ssl_setup(&c->ssl, &sTlsConf) != 0) {
            mbedtls_ssl_free(&c->ssl);
            ls_conn_destroy(c, 0);
            return NULL;
        }
        mbedtls_ssl_set_bio(&c->ssl, c, ls_tls_bio_send, ls_tls_bio_recv, NULL);
        c->isTls = 1;
        c->tlsReady = 1;

        hsDeadline = osGetTime() + 6000ULL;
        while (!sQuit && sEnabled && !sSuspended && osGetTime() < hsDeadline) {
            int ret = mbedtls_ssl_handshake(&c->ssl);
            if (ret == 0) {
                return c;
            }
            if (ret == MBEDTLS_ERR_SSL_WANT_READ) {
                ls_wait_fd(c->fd, POLLIN, 250);
                continue;
            }
            if (ret == MBEDTLS_ERR_SSL_WANT_WRITE) {
                ls_wait_fd(c->fd, POLLOUT, 250);
                continue;
            }
            NitroPort_Log("[livesync] LAN TLS handshake failed (-0x%04x)", (unsigned)(-ret));
            ls_conn_destroy(c, 0);
            return NULL;
        }
        ls_conn_destroy(c, 0);
        return NULL;
    }

    return c;
}

static void ls_update_state(uint8_t newState)
{
    LightLock_Lock(&sLock);
    sState = newState;
    LightLock_Unlock(&sLock);
}

/* ----------------------------------------------------- Streaming writers */

typedef struct ChunkedHttpCtx {
    LsConn *conn;
    char buf[LS_CHUNK_SIZE];
    size_t used;
    int err;
} ChunkedHttpCtx;

static int http_chunk_flush(ChunkedHttpCtx *c)
{
    char head[16];
    int hlen;

    if (c->err != 0 || c->used == 0) {
        return c->err;
    }
    hlen = snprintf(head, sizeof(head), "%x\r\n", (unsigned)c->used);
    if (ls_conn_send_all(c->conn, head, (size_t)hlen) != 0 ||
        ls_conn_send_all(c->conn, c->buf, c->used) != 0 ||
        ls_conn_send_all(c->conn, "\r\n", 2) != 0) {
        c->err = -1;
        return -1;
    }
    c->used = 0;
    return 0;
}

static int http_chunk_write(void *ctx, const char *data, size_t len)
{
    ChunkedHttpCtx *c = (ChunkedHttpCtx *)ctx;

    while (len > 0 && c->err == 0) {
        size_t room = sizeof(c->buf) - c->used;
        size_t take = len < room ? len : room;

        memcpy(c->buf + c->used, data, take);
        c->used += take;
        data += take;
        len -= take;
        if (c->used == sizeof(c->buf)) {
            if (http_chunk_flush(c) != 0) {
                return -1;
            }
        }
    }
    return c->err;
}

static int http_chunk_finish(ChunkedHttpCtx *c)
{
    if (http_chunk_flush(c) != 0) {
        return -1;
    }
    if (ls_conn_send_all(c->conn, "0\r\n\r\n", 5) != 0) {
        c->err = -1;
        return -1;
    }
    return 0;
}

typedef struct WsStreamCtx {
    LsConn *conn;
    char buf[LS_CHUNK_SIZE];
    size_t used;
    int started;
    int err;
} WsStreamCtx;

static int ws_stream_flush(WsStreamCtx *w, uint8_t fin)
{
    uint8_t hdr[10];
    uint8_t opcode = w->started ? 0x0u : 0x1u; /* TEXT on first fragment, CONT afterwards */
    size_t hlen;

    if (w->err != 0) {
        return -1;
    }
    if (w->used == 0 && !fin) {
        return 0;
    }
    hlen = NitroLiveSync_WsFrameHeader(hdr, fin, opcode, w->used);
    if (ls_conn_send_all(w->conn, hdr, hlen) != 0 ||
        (w->used > 0 && ls_conn_send_all(w->conn, w->buf, w->used) != 0)) {
        w->err = -1;
        return -1;
    }
    w->started = 1;
    w->used = 0;
    return 0;
}

static int ws_stream_write(void *ctx, const char *data, size_t len)
{
    WsStreamCtx *w = (WsStreamCtx *)ctx;

    while (len > 0 && w->err == 0) {
        size_t room = sizeof(w->buf) - w->used;
        size_t take = len < room ? len : room;

        memcpy(w->buf + w->used, data, take);
        w->used += take;
        data += take;
        len -= take;
        if (w->used == sizeof(w->buf)) {
            if (ws_stream_flush(w, 0) != 0) {
                return -1;
            }
        }
    }
    return w->err;
}

static int ws_stream_finish(WsStreamCtx *w)
{
    return ws_stream_flush(w, 1);
}

/* ------------------------------------------- Game-thread snapshot requests */

static int ls_request_snapshot(void)
{
    if (!sHasProvider || sProvider.fill_snapshot == NULL) {
        return 0;
    }
    LightEvent_Clear(&sSnapDone);
    __atomic_store_n(&sSnapReq, 1, __ATOMIC_RELEASE);
    LightEvent_WaitTimeout(&sSnapDone, LS_SNAP_TIMEOUT_NS);
    return __atomic_load_n(&sSnapReq, __ATOMIC_ACQUIRE) == 2 ? 1 : 0;
}

static int ls_request_box(uint8_t boxIdx)
{
    if (!sHasProvider || sProvider.fill_box == NULL || boxIdx >= NITRO_LIVESYNC_MAX_BOXES) {
        return 0;
    }
    sBoxReqIdx = boxIdx;
    LightEvent_Clear(&sSnapDone);
    __atomic_store_n(&sBoxReq, 1, __ATOMIC_RELEASE);
    LightEvent_WaitTimeout(&sSnapDone, LS_SNAP_TIMEOUT_NS);
    return __atomic_load_n(&sBoxReq, __ATOMIC_ACQUIRE) == 2 ? 1 : 0;
}

/* ------------------------------------------------------------------- mDNS */

static struct sockaddr_in mdns_group_addr(void)
{
    struct sockaddr_in to;
    memset(&to, 0, sizeof(to));
    to.sin_family = AF_INET;
    to.sin_port = htons(LS_MDNS_PORT);
    to.sin_addr.s_addr = inet_addr(LS_MDNS_GROUP);
    return to;
}

static void mdns_send_pkt(const uint8_t *data, size_t len, const struct sockaddr_in *to)
{
    if (sMdnsFd >= 0 && len > 0) {
        sendto(sMdnsFd, data, len, 0, (const struct sockaddr *)to, sizeof(*to));
    }
}

static void mdns_poll_packets(const char *probing, int *conflict)
{
    uint8_t pkt[1500];

    if (sMdnsFd < 0) {
        return;
    }
    for (;;) {
        struct sockaddr_in from;
        socklen_t flen = sizeof(from);
        ssize_t n = recvfrom(sMdnsFd, pkt, sizeof(pkt), 0, (struct sockaddr *)&from, &flen);

        if (n <= 0) {
            break;
        }
        if (probing != NULL) {
            if (ntohl(from.sin_addr.s_addr) != sIpHost &&
                NitroLiveSync_MdnsCheckConflict(pkt, (size_t)n, probing)) {
                if (conflict != NULL) {
                    *conflict = 1;
                }
            }
            continue;
        }
        {
            uint8_t reply[256];
            size_t rlen = 0;
            int unicast = 0;
            int legacy = ntohs(from.sin_port) != LS_MDNS_PORT;

            if (NitroLiveSync_MdnsHandleQuery(pkt, (size_t)n, sHostname, sIpHost, legacy,
                                              reply, sizeof(reply), &rlen, &unicast)) {
                if (unicast) {
                    mdns_send_pkt(reply, rlen, &from);
                } else {
                    struct sockaddr_in grp = mdns_group_addr();
                    mdns_send_pkt(reply, rlen, &grp);
                }
            }
        }
    }
}

static void mdns_open_and_claim(void)
{
    static const char *const kNames[3] = { "pokebw.local", "pokebw-2.local", "pokebw-3.local" };
    struct sockaddr_in addr;
    struct ip_mreq mreq;
    int yes = 1;
    uint8_t ttl = 255;
    int i;

    sMdnsFd = socket(AF_INET, SOCK_DGRAM, 0);
    if (sMdnsFd < 0) {
        return;
    }
    setsockopt(sMdnsFd, SOL_SOCKET, SO_REUSEADDR, &yes, sizeof(yes));
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons(LS_MDNS_PORT);
    addr.sin_addr.s_addr = htonl(INADDR_ANY);
    if (bind(sMdnsFd, (struct sockaddr *)&addr, sizeof(addr)) != 0) {
        closesocket(sMdnsFd);
        sMdnsFd = -1;
        return;
    }
    mreq.imr_multiaddr.s_addr = inet_addr(LS_MDNS_GROUP);
    mreq.imr_interface.s_addr = htonl(INADDR_ANY); /* 3DS soc:U requires INADDR_ANY here */
    if (setsockopt(sMdnsFd, IPPROTO_IP, IP_ADD_MEMBERSHIP, &mreq, sizeof(mreq)) != 0) {
        closesocket(sMdnsFd);
        sMdnsFd = -1;
        return;
    }
    setsockopt(sMdnsFd, IPPROTO_IP, IP_MULTICAST_TTL, &ttl, sizeof(ttl));
    ls_set_nonblocking(sMdnsFd);

    /* Probe pokebw.local -> pokebw-2.local -> pokebw-3.local */
    for (i = 0; i < 3 && !sQuit && sEnabled && !sSuspended; i++) {
        uint8_t probe[128];
        size_t plen = NitroLiveSync_MdnsBuildProbe(probe, sizeof(probe), kNames[i]);
        struct sockaddr_in grp = mdns_group_addr();
        int conflict = 0;
        int round;

        for (round = 0; round < 3 && !conflict && !sQuit && sEnabled && !sSuspended; round++) {
            int waited;
            mdns_send_pkt(probe, plen, &grp);
            for (waited = 0; waited < 200 && !conflict && !sQuit && sEnabled && !sSuspended; waited += 25) {
                svcSleepThread(25 * 1000000LL);
                mdns_poll_packets(kNames[i], &conflict);
            }
        }
        if (!conflict) {
            LightLock_Lock(&sLock);
            snprintf(sHostname, sizeof(sHostname), "%s", kNames[i]);
            LightLock_Unlock(&sLock);
            break;
        }
    }

    /* Announce twice */
    {
        uint8_t ann[256];
        size_t alen = NitroLiveSync_MdnsBuildAnswer(ann, sizeof(ann), sHostname, sIpHost, 0, 0);
        struct sockaddr_in grp = mdns_group_addr();
        mdns_send_pkt(ann, alen, &grp);
        svcSleepThread(250 * 1000000LL);
        mdns_send_pkt(ann, alen, &grp);
    }
}

/* --------------------------------------------------------------- HTTP UI */

static const char kCorsHeaders[] =
    "Access-Control-Allow-Origin: *\r\n"
    "Access-Control-Allow-Methods: GET, POST, OPTIONS\r\n"
    "Access-Control-Allow-Headers: Content-Type, Authorization\r\n"
    "Access-Control-Allow-Private-Network: true\r\n"
    "Cache-Control: no-store\r\n";

static const char kStatusPageHtml[] =
    "<!doctype html><html><head><meta charset=utf-8>"
    "<meta name=viewport content='width=device-width,initial-scale=1'>"
    "<title>pokebw-3ds LiveSync</title>"
    "<style>body{font:14px/1.45 system-ui,sans-serif;background:#11141a;color:#e8ecf2;margin:16px}"
    "h1{font-size:18px;margin:0 0 8px}button,a.btn{background:#2a6df4;color:#fff;border:0;border-radius:6px;"
    "padding:7px 12px;margin:4px 6px 4px 0;text-decoration:none;display:inline-block;cursor:pointer}"
    "code{background:#1b202a;padding:4px 8px;border-radius:5px;user-select:all;word-break:break-all}"
    "pre{background:#1b202a;padding:10px;border-radius:8px;overflow:auto;max-height:50vh;font-size:12px}"
    ".meta{color:#9aa4b2;margin-bottom:8px}</style></head><body>"
    "<h1>pokebw-3ds LiveSync</h1><div class=meta id=st>Connecting...</div>"
    "<div class=meta>WS URL: <code id=u></code> <button onclick=\"navigator.clipboard&&navigator.clipboard.writeText(u.textContent)\">Copy</button></div>"
    "<div><button onclick=\"ws&&ws.send(JSON.stringify({type:'request_snapshot'}))\">Refresh Snapshot</button>"
    "<button onclick=\"ws&&ws.send(JSON.stringify({type:'get_boxes'}))\">Load PC Boxes</button>"
    "<a class=btn href='/api/v1/save'>Save Backup (.sav)</a>"
    "<a class=btn href='/debug'>Live OTel Debugger</a>"
    "<a class=btn href='/api/v1/otel/export'>Telemetry (.otel.jsonl)</a></div>"
    "<pre id=log></pre><script>"
    "const st=document.getElementById('st'),lg=document.getElementById('log'),u=document.getElementById('u');"
    "const wsUrl=(location.protocol==='https:'?'wss://':'ws://')+location.host+'/ws';u.textContent=wsUrl;let ws;"
    "function add(s){lg.textContent=s+'\\n'+lg.textContent.slice(0,24000)}"
    "function go(){ws=new WebSocket(wsUrl);"
    "ws.onopen=()=>st.textContent='Connected to '+location.host;"
    "ws.onclose=()=>{st.textContent='Disconnected, retrying...';setTimeout(go,2000)};"
    "ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.type==='snapshot'){"
    "st.textContent=(m.inGame?(m.trainer.name+' | '+m.game+' | '+m.difficulty+' | zone '+m.zoneId+' | '+m.seasonName):'Title screen');}"
    "add('['+m.seq+'] '+m.type+': '+e.data.slice(0,300));};}go();</script></body></html>";

static void http_send_simple(LsConn *conn, const char *status, const char *ctype, const char *body, size_t len)
{
    char head[512];
    int hlen = snprintf(head, sizeof(head),
                        "HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %u\r\n%sConnection: close\r\n\r\n",
                        status, ctype, (unsigned)len, kCorsHeaders);
    if (hlen > 0 && ls_conn_send_all(conn, head, (size_t)hlen) == 0 && len > 0) {
        ls_conn_send_all(conn, body, len);
    }
}

static void http_send_chunked_head(LsConn *conn, const char *ctype)
{
    char head[512];
    int hlen = snprintf(head, sizeof(head),
                        "HTTP/1.1 200 OK\r\nContent-Type: %s\r\nTransfer-Encoding: chunked\r\n%s"
                        "Connection: close\r\n\r\n",
                        ctype, kCorsHeaders);
    if (hlen > 0) {
        ls_conn_send_all(conn, head, (size_t)hlen);
    }
}

static void http_serve_root(LsConn *conn)
{
    const char *guideUrl = NitroPort_LiveSyncGuideUrl();

    if (guideUrl != NULL && guideUrl[0] != '\0') {
        char page[512];
        int n = snprintf(page, sizeof(page),
                         "<!doctype html><html><head><meta charset=utf-8>"
                         "<meta name=viewport content='width=device-width,initial-scale=1'>"
                         "<title>pokebw-3ds LiveSync</title></head><body>"
                         "<div id=root></div><script>window.POKEBW_LIVESYNC_WS=(location.protocol==='https:'?'wss://':'ws://')+location.host+'/ws';</script>"
                         "<script type=module src=\"%s\"></script></body></html>",
                         guideUrl);
        if (n > 0) {
            http_send_simple(conn, "200 OK", "text/html; charset=utf-8", page,
                             (size_t)n < sizeof(page) ? (size_t)n : sizeof(page) - 1);
            return;
        }
    }
    http_send_simple(conn, "200 OK", "text/html; charset=utf-8", kStatusPageHtml, sizeof(kStatusPageHtml) - 1);
}

static void http_serve_save(LsConn *conn)
{
    const char *savePath = NitroPort_CardSavePath();
    FILE *f;
    long size;
    char head[512];
    uint8_t *buf;

    if (savePath == NULL || savePath[0] == '\0') {
        http_send_simple(conn, "404 Not Found", "text/plain", "no save path\n", 13);
        return;
    }
    NitroPort_CardFlush();
    f = fopen(savePath, "rb");
    if (f == NULL) {
        http_send_simple(conn, "404 Not Found", "text/plain", "save not found\n", 15);
        return;
    }
    fseek(f, 0, SEEK_END);
    size = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (size <= 0) {
        fclose(f);
        http_send_simple(conn, "500 Internal Server Error", "text/plain", "empty save\n", 11);
        return;
    }
    snprintf(head, sizeof(head),
             "HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\nContent-Length: %ld\r\n"
             "Content-Disposition: attachment; filename=\"pokebw-backup.sav\"\r\n%sConnection: close\r\n\r\n",
             size, kCorsHeaders);
    buf = (uint8_t *)malloc(8192);
    if (buf != NULL && ls_conn_send_all(conn, head, strlen(head)) == 0) {
        size_t n;
        while ((n = fread(buf, 1, 8192, f)) > 0) {
            if (ls_conn_send_all(conn, buf, n) != 0) {
                break;
            }
        }
    }
    free(buf);
    fclose(f);
}

static const char kOtelDebugPageHtml[] =
    "<!doctype html><html><head><meta charset=utf-8>"
    "<meta name=viewport content='width=device-width,initial-scale=1'>"
    "<title>bw2-3ds OpenTelemetry Live Debugger</title>"
    "<style>body{font:13px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;background:#0d1117;color:#e6edf3;margin:14px}"
    "h1{font-size:17px;margin:0 0 8px}h2{font-size:14px;margin:14px 0 6px;color:#79c0ff}"
    "button,a.btn,select{background:#1f6feb;color:#fff;border:0;border-radius:6px;padding:6px 10px;margin:3px 6px 3px 0;text-decoration:none;cursor:pointer;font:inherit}"
    "select{background:#21262d;border:1px solid #30363d}"
    ".grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:8px;margin:8px 0}"
    ".card{background:#161b22;border:1px solid #30363d;border-radius:8px;padding:8px 10px}"
    ".lbl{color:#8b949e;font-size:11px}.val{font-size:18px;font-weight:700;margin-top:2px}"
    ".ok{color:#3fb950}.warn{color:#d29922}.err{color:#f85149}"
    "pre{background:#161b22;border:1px solid #30363d;border-radius:8px;padding:8px;overflow:auto;max-height:34vh;margin:0}"
    "</style></head><body>"
    "<h1>bw2-3ds OpenTelemetry Live Debugger (OTLP/JSON)</h1>"
    "<div id=st class=lbl>Connecting...</div>"
    "<div><button onclick=\"send({type:'snapshot'})\">Refresh</button>"
    "<button onclick=\"send({type:'profile_gpu'})\">Trace GPU Passes</button>"
    "<button onclick=\"send({type:'trace_sample',every:60})\">Sample Frame Traces (60f)</button>"
    "<button onclick=\"send({type:'trace_sample',every:0})\">Anomalies Only</button>"
    "<button onclick=\"send({type:'verbose',enabled:true})\">Verbose ON</button>"
    "<button onclick=\"send({type:'verbose',enabled:false})\">Verbose OFF</button>"
    "<button onclick=\"send({type:'flush'})\">Flush SD</button>"
    "<a class=btn href='/api/v1/otel/export'>Download .otel.jsonl</a>"
    "<a class=btn href='/api/v1/otel/metrics'>OTLP Metrics</a>"
    "<a class=btn href='/api/v1/otel/traces'>OTLP Traces</a>"
    "<a class=btn href='/api/v1/otel/logs'>OTLP Logs</a></div>"
    "<div class=grid id=ctx></div>"
    "<div class=grid id=cards></div>"
    "<h2>Live Traces (Spans)</h2><pre id=sp></pre>"
    "<h2>Live Logs</h2><pre id=lg></pre>"
    "<script>"
    "const st=document.getElementById('st'),ctxEl=document.getElementById('ctx'),cards=document.getElementById('cards'),sp=document.getElementById('sp'),lg=document.getElementById('lg');"
    "const wsUrl=(location.protocol==='https:'?'wss://':'ws://')+location.host+'/ws/otel';let ws;"
    "function send(o){if(ws&&ws.readyState===1)ws.send(JSON.stringify(o));}"
    "function attrMap(a){const m={};(a||[]).forEach(x=>{const v=x.value||{};m[x.key]=v.stringValue??v.intValue??v.doubleValue??v.boolValue;});return m;}"
    "function mVal(m){if(m.gauge)return m.gauge.dataPoints[0].asDouble??Number(m.gauge.dataPoints[0].asInt);"
    "if(m.sum)return Number(m.sum.dataPoints[0].asInt);if(m.histogram){const dp=m.histogram.dataPoints[0],a=attrMap(dp.attributes);"
    "return `p50=${Number(a['quantile.p50']||0).toFixed(1)} p95=${Number(a['quantile.p95']||0).toFixed(1)} max=${Number(dp.max||0).toFixed(1)}ms`;}return '';}"
    "function renderCtx(sa){if(!sa||!Object.keys(sa).length)return;"
    "const loc=sa['game.in_game']?`Zone ${sa['game.zone.id']} (${sa['game.player.x']},${sa['game.player.y']},${sa['game.player.z']}) ${sa['game.player.move_mode']||''}`:'Not in game';"
    "const env=sa['game.in_game']?`${sa['game.weather']||'-'} / ${sa['game.season']||'-'} / ${sa['game.time_of_day']||'-'} ${sa['game.clock.time']||''} BGM:${sa['audio.bgm.id']||'-'}`:'-';"
    "const btl=sa['game.battle.active']?`${sa['game.battle.kind']} ${sa['game.battle.style']}${sa['game.battle.move_active']?' MOVE#'+sa['game.battle.move_id']+'('+sa['game.battle.move_attacker']+'->'+sa['game.battle.move_target']+')':''}`:'none';"
    "const spr=sa['game.battle.active']?`${sa['game.battle.sprites']||'-'} (${sa['game.battle.sprite_count']||0}) | OAM A:${sa['gfx.oam.engine_a_sprites']??0} B:${sa['gfx.oam.engine_b_sprites']??0}`:"
    "`${sa['field.actors.visible']??0}/${sa['field.actors.total']??0} ${sa['field.sprites']||''} | OAM A:${sa['gfx.oam.engine_a_sprites']??0} B:${sa['gfx.oam.engine_b_sprites']??0}`;"
    "const gfx=`${sa['gfx.wide']?'wide':'4:3'}${sa['gfx.wide_800px']?' 800px':''} ${sa['gfx.fps60']?'60fps':'30fps'} ${sa['gfx.smooth_3d']?'smooth3d':''} ${sa['gfx.stereo_active']?'3D='+Number(sa['gfx.stereo_slider']||0).toFixed(2):'2D'} 2d:${sa['gfx.filter_2d']||'-'} 3d:${sa['gfx.filter_3d']||'-'}`;"
    "const items=[['Scene',sa['game.scene']||'-'],['Location',loc],['Conditions',env],['Sprites / OAM',spr],['Battle / Move',btl],"
    "['Graphics',gfx],['Hardware',`Batt ${sa['device.battery.level'] ?? '-'}/5${sa['device.battery.charging']?'+':''} WiFi ${sa['device.wifi.strength'] ?? '-'}/3 PAK:${sa['storage.pak.source']||'-'}`],"
    "['Overlays',sa['game.overlays']||'-']];"
    "ctxEl.innerHTML=items.map(([k,v])=>`<div class=card><div class=lbl>${k}</div><div class=val style='font-size:13px'>${v ?? '-'}</div></div>`).join('');}"
    "function renderMetrics(otlp,ctx){const by={};const sm=otlp?.resourceMetrics?.[0]?.scopeMetrics?.[0];"
    "if(ctx)renderCtx(ctx);"
    "const ms=sm?.metrics||[];ms.forEach(m=>by[m.name]=mVal(m));"
    "const uLcd=by['bw2.display.lcd_upper_p95_ms']!==undefined?`p50=${Number(by['bw2.display.lcd_upper_p50_ms']||0).toFixed(1)} p95=${Number(by['bw2.display.lcd_upper_p95_ms']||0).toFixed(1)} max=${Number(by['bw2.display.lcd_upper_max_ms']||0).toFixed(1)}ms`:by['bw2.display.lcd_upper_interval_ms'];"
    "const gInt=by['bw2.game.frame_interval_p95_ms']!==undefined?`p95=${Number(by['bw2.game.frame_interval_p95_ms']||0).toFixed(1)} max=${Number(by['bw2.game.frame_interval_max_ms']||0).toFixed(1)}ms`:by['bw2.game.frame_interval_ms'];"
    "const items=[['Display FPS',by['bw2.display.fps']],['Game FPS',by['bw2.game.fps']],['Speed',by['bw2.speed.multiplier']+'x (every '+by['bw2.speed.compose_every_vblanks']+'vb)'],"
    "['Upper LCD',uLcd],['Game Interval',gInt],"
    "['Build / GPU ms',Number(by['bw2.display.build_ms']||0).toFixed(1)+' / '+Number(by['bw2.display.gpu_ms']||0).toFixed(1)],"
    "['Geo ms/sc',Number(by['bw2.geo.ms_per_scene']||0).toFixed(1)+' ('+(Number(by['bw2.geo.busy_ratio']||0)*100).toFixed(0)+'%)'],"
    "['Audio CPU / UR',(Number(by['bw2.audio.cpu_ratio']||0)*100).toFixed(0)+'% / '+by['bw2.audio.underruns']],"
    "['Stalls G/P',by['bw2.stall.game_count']+' / '+by['bw2.stall.port_count']],['Hitches D/L',by['bw2.hitch.display_count']+' / '+by['bw2.hitch.late_3d_count']],"
    "['Upper Drops',by['bw2.display.upper_present_dropped_total']],['Linear Free KB',Math.round(Number(by['bw2.memory.linear_free_bytes']||0)/1024)]];"
    "cards.innerHTML=items.map(([k,v])=>`<div class=card><div class=lbl>${k}</div><div class=val>${v ?? '-'}</div></div>`).join('');}"
    "function addLine(el,s){el.textContent=s+'\\n'+el.textContent.slice(0,24000);}"
    "function go(){ws=new WebSocket(wsUrl);ws.onopen=()=>{st.textContent='Connected: '+wsUrl;send({type:'sync_time',utcUnixSec:Math.floor(Date.now()/1000)});};"
    "ws.onclose=()=>{st.textContent='Disconnected, retrying...';setTimeout(go,2000)};"
    "ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.type==='otel_metrics')renderMetrics(m.otlp,m.context);"
    "else if(m.type==='otel_traces'){(m.otlp?.resourceSpans?.[0]?.scopeSpans?.[0]?.spans||[]).forEach(s=>{"
    "const dur=((Number(BigInt(s.endTimeUnixNano)-BigInt(s.startTimeUnixNano)))/1e6).toFixed(2);"
    "const a=attrMap(s.attributes);addLine(sp,`[F${a['bw2.frame']||0}] ${s.name} ${dur}ms status=${s.status?.code} ${JSON.stringify(a)}`);});}"
    "else if(m.type==='otel_logs'){(m.otlp?.resourceLogs?.[0]?.scopeLogs?.[0]?.logRecords||[]).forEach(r=>{"
    "const a=attrMap(r.attributes);addLine(lg,`[F${a['bw2.frame']||0}] ${r.severityText} [${a['bw2.subsystem']||''}] ${r.body?.stringValue||''}`);});}};}"
    "go();</script></body></html>";

static void http_serve_otel_export(LsConn *conn)
{
    const char *path = NitroPort_OtelFilePath();
    FILE *f;
    long size;
    char head[512];
    uint8_t *buf;

    if (path == NULL || path[0] == '\0') {
        http_send_simple(conn, "404 Not Found", "text/plain", "no telemetry file\n", 18);
        return;
    }
    NitroPort_OtelFlush();
    f = fopen(path, "rb");
    if (f == NULL) {
        http_send_simple(conn, "404 Not Found", "text/plain", "telemetry file not found\n", 25);
        return;
    }
    fseek(f, 0, SEEK_END);
    size = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (size < 0) size = 0;
    snprintf(head, sizeof(head),
             "HTTP/1.1 200 OK\r\nContent-Type: application/x-ndjson\r\nContent-Length: %ld\r\n"
             "Content-Disposition: attachment; filename=\"telemetry.otel.jsonl\"\r\n%sConnection: close\r\n\r\n",
             size, kCorsHeaders);
    buf = (uint8_t *)malloc(8192);
    if (buf != NULL && ls_conn_send_all(conn, head, strlen(head)) == 0) {
        size_t n;
        while ((n = fread(buf, 1, 8192, f)) > 0) {
            if (ls_conn_send_all(conn, buf, n) != 0) {
                break;
            }
        }
    }
    free(buf);
    fclose(f);
}

static uint32_t ls_query_u32(const char *query, const char *key, uint32_t fallback)
{
    size_t klen;
    const char *p;
    if (query == NULL || key == NULL) return fallback;
    klen = strlen(key);
    p = query;
    while (*p != '\0') {
        if (strncmp(p, key, klen) == 0 && p[klen] == '=') {
            return (uint32_t)strtoul(p + klen + 1, NULL, 10);
        }
        p = strchr(p, '&');
        if (p == NULL) break;
        p++;
    }
    return fallback;
}

static int ls_extract_json_int(const char *json, const char *key, int *outVal)
{
    char pat[48];
    const char *p;
    if (json == NULL || key == NULL || outVal == NULL) return 0;
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    p = strstr(json, pat);
    if (p == NULL) return 0;
    p = strchr(p + strlen(pat), ':');
    if (p == NULL) return 0;
    p++;
    while (*p == ' ' || *p == '\t') p++;
    if (!(*p == '-' || (*p >= '0' && *p <= '9'))) return 0;
    *outVal = atoi(p);
    return 1;
}

static int ls_extract_json_u64(const char *json, const char *key, uint64_t *outVal)
{
    char pat[48];
    const char *p;
    if (json == NULL || key == NULL || outVal == NULL) return 0;
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    p = strstr(json, pat);
    if (p == NULL) return 0;
    p = strchr(p + strlen(pat), ':');
    if (p == NULL) return 0;
    p++;
    while (*p == ' ' || *p == '\t' || *p == '"') p++;
    if (!(*p >= '0' && *p <= '9')) return 0;
    *outVal = strtoull(p, NULL, 10);
    return 1;
}

static int ls_extract_json_bool(const char *json, const char *key, int *outVal)
{
    char pat[48];
    const char *p;
    if (json == NULL || key == NULL || outVal == NULL) return 0;
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    p = strstr(json, pat);
    if (p == NULL) return 0;
    p = strchr(p + strlen(pat), ':');
    if (p == NULL) return 0;
    p++;
    while (*p == ' ' || *p == '\t') p++;
    if (strncmp(p, "true", 4) == 0) { *outVal = 1; return 1; }
    if (strncmp(p, "false", 5) == 0) { *outVal = 0; return 1; }
    return 0;
}

static void http_header_value(const char *req, const char *name, char *out, size_t outSize)
{
    size_t nlen = strlen(name);
    const char *line = strstr(req, "\r\n");

    out[0] = '\0';
    while (line != NULL) {
        line += 2;
        if (*line == '\r' || *line == '\0') {
            break;
        }
        if (strncasecmp(line, name, nlen) == 0 && line[nlen] == ':') {
            const char *v = line + nlen + 1;
            const char *end;
            size_t len;

            while (*v == ' ' || *v == '\t') {
                v++;
            }
            end = strstr(v, "\r\n");
            len = end != NULL ? (size_t)(end - v) : strlen(v);
            if (len >= outSize) {
                len = outSize - 1;
            }
            memcpy(out, v, len);
            out[len] = '\0';
            return;
        }
        line = strstr(line, "\r\n");
    }
}

static int ls_extract_json_str(const char *json, const char *key, char *out, size_t cap)
{
    char pat[48];
    const char *p;
    size_t i = 0;

    if (json == NULL || key == NULL || out == NULL || cap == 0) {
        return 0;
    }
    out[0] = '\0';
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    p = strstr(json, pat);
    if (p == NULL) {
        return 0;
    }
    p = strchr(p + strlen(pat), ':');
    if (p == NULL) {
        return 0;
    }
    p++;
    while (*p == ' ' || *p == '\t') p++;
    if (*p != '"') {
        return 0;
    }
    p++;
    while (*p != '\0' && *p != '"' && i + 1 < cap) {
        if (*p == '\\' && p[1] != '\0') p++;
        out[i++] = *p++;
    }
    out[i] = '\0';
    return i > 0 ? 1 : 0;
}

static const char *ls_room_state_name(uint8_t st)
{
    switch (st) {
    case NITRO_LINKROOM_HOSTING: return "hosting";
    case NITRO_LINKROOM_CONNECTING: return "connecting";
    case NITRO_LINKROOM_JOINED: return "joined";
    case NITRO_LINKROOM_ERROR: return "error";
    default: return "off";
    }
}

static int ls_format_room_json(char *buf, size_t cap)
{
    NitroLinkRoomStatus rs;
    int n;
    NitroPort_LinkRoomGetStatus(&rs);
    n = snprintf(buf, cap,
                 "{\"state\":\"%s\",\"code\":\"%s\",\"peerId\":%u,\"peerCount\":%u,\"error\":\"%s\"}",
                 ls_room_state_name(rs.state), rs.code, (unsigned)rs.peerId,
                 (unsigned)rs.peerCount, rs.errorMsg);
    return n > 0 ? n : 0;
}

/* Handles a newly accepted connection (HTTP or HTTPS). Returns 1 if upgraded to WebSocket (caller keeps conn open). */
static int ls_handle_http(LsConn *conn)
{
    char req[LS_HTTP_HEAD_MAX + 1];
    size_t have = 0;
    char *headEnd = NULL;
    char method[12] = "";
    char path[128] = "";
    const char *query = "";

    while (have < LS_HTTP_HEAD_MAX) {
        int n = ls_conn_recv_nb(conn, req + have, LS_HTTP_HEAD_MAX - have);
        if (n > 0) {
            have += (size_t)n;
            req[have] = '\0';
            headEnd = strstr(req, "\r\n\r\n");
            if (headEnd != NULL) {
                break;
            }
            continue;
        }
        if (n == 0) {
            if (!ls_wait_fd(conn->fd, POLLIN, 2500)) {
                return 0;
            }
            continue;
        }
        return 0;
    }
    if (headEnd == NULL) {
        http_send_simple(conn, "431 Request Header Fields Too Large", "text/plain", "too large\n", 10);
        return 0;
    }

    if (sscanf(req, "%11s %127s", method, path) != 2) {
        http_send_simple(conn, "400 Bad Request", "text/plain", "bad request\n", 12);
        return 0;
    }
    {
        char *q = strchr(path, '?');
        if (q != NULL) {
            *q = '\0';
            query = q + 1;
        }
    }

    if (strcmp(method, "OPTIONS") == 0) {
        http_send_simple(conn, "204 No Content", "text/plain", "", 0);
        return 0;
    }
    if (strcmp(method, "POST") == 0) {
        char bodyBuf[512];
        size_t bodyHave = 0;
        char clStr[24];
        size_t contentLen = 0;
        size_t hdrBytes = (size_t)((headEnd + 4) - req);

        http_header_value(req, "Content-Length", clStr, sizeof(clStr));
        if (clStr[0] != '\0') {
            long cl = strtol(clStr, NULL, 10);
            if (cl > 0) contentLen = (size_t)cl;
        }
        if (contentLen >= sizeof(bodyBuf)) contentLen = sizeof(bodyBuf) - 1;
        if (have > hdrBytes) {
            size_t extra = have - hdrBytes;
            if (extra >= sizeof(bodyBuf)) extra = sizeof(bodyBuf) - 1;
            memcpy(bodyBuf, headEnd + 4, extra);
            bodyHave = extra;
        }
        while (bodyHave < contentLen) {
            int n = ls_conn_recv_nb(conn, bodyBuf + bodyHave, contentLen - bodyHave);
            if (n > 0) {
                bodyHave += (size_t)n;
            } else if (n == 0) {
                if (!ls_wait_fd(conn->fd, POLLIN, 1500)) break;
            } else {
                break;
            }
        }
        bodyBuf[bodyHave] = '\0';

        if (strcmp(path, "/api/v1/room/host") == 0) {
            char relayUrl[NITRO_LINKROOM_URL_MAX];
            char resp[256];
            if (ls_extract_json_str(bodyBuf, "relayUrl", relayUrl, sizeof(relayUrl))) {
                NitroPort_LinkRoomSetRelayUrl(relayUrl);
            }
            NitroPort_LinkRoomHost();
            int n = ls_format_room_json(resp, sizeof(resp));
            http_send_simple(conn, "200 OK", "application/json", resp, (size_t)n);
            return 0;
        }
        if (strcmp(path, "/api/v1/room/join") == 0) {
            char relayUrl[NITRO_LINKROOM_URL_MAX];
            char code[NITRO_LINKROOM_CODE_MAX];
            char resp[256];
            if (ls_extract_json_str(bodyBuf, "relayUrl", relayUrl, sizeof(relayUrl))) {
                NitroPort_LinkRoomSetRelayUrl(relayUrl);
            }
            if (!ls_extract_json_str(bodyBuf, "code", code, sizeof(code))) {
                http_send_simple(conn, "400 Bad Request", "application/json", "{\"error\":\"missing code\"}", 24);
                return 0;
            }
            NitroPort_LinkRoomJoin(code);
            int n = ls_format_room_json(resp, sizeof(resp));
            http_send_simple(conn, "200 OK", "application/json", resp, (size_t)n);
            return 0;
        }
        if (strcmp(path, "/api/v1/room/leave") == 0) {
            char resp[256];
            NitroPort_LinkRoomLeave();
            int n = ls_format_room_json(resp, sizeof(resp));
            http_send_simple(conn, "200 OK", "application/json", resp, (size_t)n);
            return 0;
        }
        if (strcmp(path, "/api/v1/otel/config") == 0) {
            int val = 0;
            uint64_t utcSec = 0;
            char resp[256];
            NitroOtelConfig cfg;
            if (ls_extract_json_int(bodyBuf, "traceSampleEvery", &val) && val >= 0) {
                NitroPort_OtelSetTraceSampleEvery((uint32_t)val);
            }
            if (ls_extract_json_bool(bodyBuf, "verbose", &val)) {
                NitroPort_OtelSetVerbose(val);
            }
            if (ls_extract_json_bool(bodyBuf, "profileGpu", &val) && val) {
                NitroPort_OtelRequestGpuProfile();
            }
            if (ls_extract_json_u64(bodyBuf, "utcUnixSec", &utcSec) && utcSec >= 1577836800ULL) {
                NitroPort_OtelSyncUtcUnixSec(utcSec);
            }
            if (ls_extract_json_bool(bodyBuf, "flush", &val) && val) {
                NitroPort_OtelFlush();
            }
            NitroPort_OtelGetConfig(&cfg);
            int n = snprintf(resp, sizeof(resp),
                             "{\"ok\":true,\"traceSampleEvery\":%lu,\"gpuProfilePending\":%s,\"verbose\":%s,\"utcSynced\":%s}",
                             (unsigned long)cfg.traceSampleEvery,
                             cfg.gpuProfileNext ? "true" : "false",
                             cfg.verbose ? "true" : "false",
                             NitroPort_OtelIsUtcSynced() ? "true" : "false");
            http_send_simple(conn, "200 OK", "application/json", resp, (size_t)n);
            return 0;
        }
        http_send_simple(conn, "404 Not Found", "text/plain", "not found\n", 10);
        return 0;
    }
    if (strcmp(method, "GET") != 0) {
        http_send_simple(conn, "405 Method Not Allowed", "text/plain", "GET/POST only\n", 14);
        return 0;
    }

    /* WebSocket upgrade at /ws */
    if (strcmp(path, "/ws") == 0) {
        char wsKey[128];
        char accept[32];
        int slot = -1, i;

        http_header_value(req, "Sec-WebSocket-Key", wsKey, sizeof(wsKey));
        if (wsKey[0] == '\0' || NitroLiveSync_WsAcceptKey(wsKey, accept) != 0) {
            http_send_simple(conn, "400 Bad Request", "text/plain", "missing Sec-WebSocket-Key\n", 26);
            return 0;
        }
        for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
            if (sWs[i].conn == NULL) {
                slot = i;
                break;
            }
        }
        if (slot < 0) {
            /* Evict oldest client so a reconnecting phone never gets locked out */
            slot = 0;
            if (LS_MAX_WS_CLIENTS > 1 && sWs[1].lastActivityMs < sWs[0].lastActivityMs) {
                slot = 1;
            }
            ls_close_ws_slot(slot);
        }
        {
            char resp[256];
            int rlen = snprintf(resp, sizeof(resp),
                                "HTTP/1.1 101 Switching Protocols\r\n"
                                "Upgrade: websocket\r\n"
                                "Connection: Upgrade\r\n"
                                "Sec-WebSocket-Accept: %s\r\n\r\n",
                                accept);
            if (ls_conn_send_all(conn, resp, (size_t)rlen) != 0) {
                return 0;
            }
        }
        sWs[slot].conn = conn;
        sWs[slot].rxLen = 0;
        sWs[slot].needHello = 1;
        sWs[slot].needSnapshot = 1;
        sWs[slot].wantAllBoxes = 0;
        sWs[slot].wantSingleBox = -1;
        sWs[slot].otelSubscribed = 0;
        sWs[slot].otelWantMetrics = 1;
        sWs[slot].otelWantTraces = 1;
        sWs[slot].otelWantLogs = 1;
        sWs[slot].otelMinSeverity = 1;
        sWs[slot].lastActivityMs = osGetTime();
        __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
        ls_update_state(NITRO_LIVESYNC_CONNECTED);
        NitroPort_Log("[livesync] WebSocket client connected (slot %d, %s)",
                      slot, conn->isTls ? "wss" : "ws");
        return 1;
    }

    /* Dedicated live OpenTelemetry WebSocket upgrade at /ws/otel */
    if (strcmp(path, "/ws/otel") == 0) {
        char wsKey[128];
        char accept[32];
        int slot = -1, i;

        http_header_value(req, "Sec-WebSocket-Key", wsKey, sizeof(wsKey));
        if (wsKey[0] == '\0' || NitroLiveSync_WsAcceptKey(wsKey, accept) != 0) {
            http_send_simple(conn, "400 Bad Request", "text/plain", "missing Sec-WebSocket-Key\n", 26);
            return 0;
        }
        for (i = 0; i < LS_MAX_OTEL_WS_CLIENTS; i++) {
            if (sOtelWs[i].conn == NULL) {
                slot = i;
                break;
            }
        }
        if (slot < 0) {
            slot = 0;
            if (LS_MAX_OTEL_WS_CLIENTS > 1 && sOtelWs[1].lastActivityMs < sOtelWs[0].lastActivityMs) {
                slot = 1;
            }
            ls_close_otel_ws_slot(slot);
        }
        {
            char resp[256];
            int rlen = snprintf(resp, sizeof(resp),
                                "HTTP/1.1 101 Switching Protocols\r\n"
                                "Upgrade: websocket\r\n"
                                "Connection: Upgrade\r\n"
                                "Sec-WebSocket-Accept: %s\r\n\r\n",
                                accept);
            if (ls_conn_send_all(conn, resp, (size_t)rlen) != 0) {
                return 0;
            }
        }
        sOtelWs[slot].conn = conn;
        sOtelWs[slot].rxLen = 0;
        sOtelWs[slot].needHello = 1;
        sOtelWs[slot].needSnapshot = 1;
        sOtelWs[slot].wantMetrics = 1;
        sOtelWs[slot].wantTraces = 1;
        sOtelWs[slot].wantLogs = 1;
        sOtelWs[slot].minSeverity = 1;
        sOtelWs[slot].lastMetricsSeq = 0;
        sOtelWs[slot].lastTraceSeq = 0;
        sOtelWs[slot].lastLogSeq = 0;
        sOtelWs[slot].lastActivityMs = osGetTime();
        ls_recount_otel_subs();
        __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
        ls_update_state(NITRO_LIVESYNC_CONNECTED);
        NitroPort_Log("[livesync] OTel WebSocket debugger connected (slot %d, %s)",
                      slot, conn->isTls ? "wss" : "ws");
        return 1;
    }

    if (strcmp(path, "/") == 0) {
        http_serve_root(conn);
        return 0;
    }
    if (strcmp(path, "/debug") == 0 || strcmp(path, "/otel") == 0) {
        http_send_simple(conn, "200 OK", "text/html; charset=utf-8",
                         kOtelDebugPageHtml, sizeof(kOtelDebugPageHtml) - 1);
        return 0;
    }
    if (strcmp(path, "/api/v1/health") == 0) {
        char roomJson[256];
        char body[1024];
        const char *wsUrl = NitroPort_LinkRoomGetRelayUrl();
        char mirrorUrl[NITRO_LINKROOM_URL_MAX + 48];
        char lanWssUrl[96];
        ls_format_room_json(roomJson, sizeof(roomJson));
        if (wsUrl != NULL && wsUrl[0] != '\0') {
            snprintf(mirrorUrl, sizeof(mirrorUrl), "%s/livesync/%s", wsUrl, sCloudToken);
        } else {
            mirrorUrl[0] = '\0';
        }
        if (sTlsHostname[0] != '\0') {
            snprintf(lanWssUrl, sizeof(lanWssUrl), "wss://%s:%u/ws", sTlsHostname, (unsigned)sPort);
        } else {
            lanWssUrl[0] = '\0';
        }
        int n = snprintf(body, sizeof(body),
                         "{\"ok\":true,\"protocol\":%u,\"hostname\":\"%s\",\"ip\":\"%u.%u.%u.%u\","
                         "\"port\":%u,\"seq\":%lu,\"clients\":%d,"
                         "\"lanTlsReady\":%s,\"lanTlsHostname\":\"%s\",\"lanWssUrl\":\"%s\","
                         "\"lanTlsError\":\"%s\",\"cloudMirrorConnected\":%s,"
                         "\"cloudMirrorToken\":\"%s\",\"cloudMirrorUrl\":\"%s\","
                         "\"otel\":{\"metrics\":\"/api/v1/otel/metrics\",\"traces\":\"/api/v1/otel/traces\","
                         "\"logs\":\"/api/v1/otel/logs\",\"snapshot\":\"/api/v1/otel/snapshot\","
                         "\"export\":\"/api/v1/otel/export\",\"config\":\"/api/v1/otel/config\","
                         "\"ws\":\"/ws/otel\",\"ui\":\"/debug\"},\"room\":%s}",
                         (unsigned)NITRO_LIVESYNC_PROTOCOL_VERSION, sHostname,
                         (unsigned)((sIpHost >> 24) & 0xFFu), (unsigned)((sIpHost >> 16) & 0xFFu),
                         (unsigned)((sIpHost >> 8) & 0xFFu), (unsigned)(sIpHost & 0xFFu),
                         (unsigned)sPort, (unsigned long)sSeq, ls_count_clients(),
                         sTlsConfigured ? "true" : "false", sTlsHostname, lanWssUrl,
                         sTlsLastError, sCloudWs != NULL ? "true" : "false", sCloudToken, mirrorUrl, roomJson);
        http_send_simple(conn, "200 OK", "application/json", body, (size_t)n);
        return 0;
    }
    if (strcmp(path, "/api/v1/room") == 0) {
        char resp[256];
        int n = ls_format_room_json(resp, sizeof(resp));
        http_send_simple(conn, "200 OK", "application/json", resp, (size_t)n);
        return 0;
    }
    if (strcmp(path, "/api/v1/cloud/relay") == 0) {
        const char *wsUrl = NitroPort_LinkRoomGetRelayUrl();
        char httpUrl[NITRO_LINKROOM_URL_MAX + 8];
        char mirrorUrl[NITRO_LINKROOM_URL_MAX + 48];
        char lanWssUrl[96];
        char resp[1024];
        int n;
        if (wsUrl == NULL) wsUrl = "";
        if (strncmp(wsUrl, "wss://", 6) == 0) {
            snprintf(httpUrl, sizeof(httpUrl), "https://%s", wsUrl + 6);
        } else if (strncmp(wsUrl, "ws://", 5) == 0) {
            snprintf(httpUrl, sizeof(httpUrl), "http://%s", wsUrl + 5);
        } else {
            snprintf(httpUrl, sizeof(httpUrl), "%s", wsUrl);
        }
        if (wsUrl[0] != '\0') {
            snprintf(mirrorUrl, sizeof(mirrorUrl), "%s/livesync/%s", wsUrl, sCloudToken);
        } else {
            mirrorUrl[0] = '\0';
        }
        if (sTlsHostname[0] != '\0') {
            snprintf(lanWssUrl, sizeof(lanWssUrl), "wss://%s:%u/ws", sTlsHostname, (unsigned)sPort);
        } else {
            lanWssUrl[0] = '\0';
        }
        n = snprintf(resp, sizeof(resp),
                     "{\"relayUrl\":\"%s\",\"httpUrl\":\"%s\","
                     "\"lanTlsReady\":%s,\"lanTlsHostname\":\"%s\",\"lanWssUrl\":\"%s\","
                     "\"cloudMirrorToken\":\"%s\",\"cloudMirrorUrl\":\"%s\","
                     "\"cloudMirrorConnected\":%s,"
                     "\"endpoints\":{"
                     "\"leaderboards\":\"/api/v1/leaderboards\","
                     "\"profile\":\"/api/v1/profile/\","
                     "\"profilePublish\":\"/api/v1/profile/publish\","
                     "\"cloudsaves\":\"/api/v1/cloudsaves\","
                     "\"backups\":\"/api/v1/backups\","
                     "\"backupsUpload\":\"/api/v1/backups/upload\","
                     "\"gifts\":\"/api/v1/gifts\","
                     "\"gtsListings\":\"/api/v1/dpw/gts/listings\","
                     "\"videos\":\"/api/v1/gds/videos\","
                     "\"dreamRadarStatus\":\"/api/v1/dreamradar/status\","
                     "\"memoryLink\":\"/api/v1/memorylink\","
                     "\"gameSync\":\"/api/v1/gamesync/queue\"}}",
                     wsUrl, httpUrl,
                     sTlsConfigured ? "true" : "false", sTlsHostname, lanWssUrl,
                     sCloudToken, mirrorUrl,
                     sCloudWs != NULL ? "true" : "false");
        http_send_simple(conn, "200 OK", "application/json", resp, (size_t)n);
        return 0;
    }
    if (strcmp(path, "/api/v1/snapshot") == 0) {
        if (!ls_request_snapshot()) {
            http_send_simple(conn, "503 Service Unavailable", "text/plain", "game not ready\n", 15);
            return 0;
        }
        {
            ChunkedHttpCtx c;
            memset(&c, 0, sizeof(c));
            c.conn = conn;
            http_send_chunked_head(conn, "application/json");
            NitroLiveSync_WriteSnapshotJson(http_chunk_write, &c, ++sSeq, sSession, &sSnapStage);
            http_chunk_finish(&c);
        }
        __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
        return 0;
    }
    if (strcmp(path, "/api/v1/boxes") == 0) {
        if (!ls_request_snapshot()) {
            http_send_simple(conn, "503 Service Unavailable", "text/plain", "game not ready\n", 15);
            return 0;
        }
        {
            ChunkedHttpCtx c;
            uint8_t total = sSnapStage.boxesTotal <= NITRO_LIVESYNC_MAX_BOXES ? sSnapStage.boxesTotal : NITRO_LIVESYNC_MAX_BOXES;
            uint8_t b;
            char hdr[96];

            memset(&c, 0, sizeof(c));
            c.conn = conn;
            http_send_chunked_head(conn, "application/json");
            snprintf(hdr, sizeof(hdr), "{\"total\":%u,\"unlocked\":%u,\"boxes\":[",
                     (unsigned)total, (unsigned)sSnapStage.boxesUnlocked);
            http_chunk_write(&c, hdr, strlen(hdr));
            for (b = 0; b < total && c.err == 0; b++) {
                if (b > 0) {
                    http_chunk_write(&c, ",", 1);
                }
                if (ls_request_box(b)) {
                    NitroLiveSync_WriteBoxJson(http_chunk_write, &c, sSeq, sSession, "box_data", &sBoxStage);
                } else {
                    http_chunk_write(&c, "null", 4);
                }
            }
            http_chunk_write(&c, "]}", 2);
            http_chunk_finish(&c);
        }
        __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
        return 0;
    }
    if (strncmp(path, "/api/v1/boxes/", 14) == 0) {
        int idx = atoi(path + 14);
        if (idx < 0 || idx >= NITRO_LIVESYNC_MAX_BOXES || !ls_request_box((uint8_t)idx)) {
            http_send_simple(conn, "404 Not Found", "text/plain", "box unavailable\n", 16);
            return 0;
        }
        {
            ChunkedHttpCtx c;
            memset(&c, 0, sizeof(c));
            c.conn = conn;
            http_send_chunked_head(conn, "application/json");
            NitroLiveSync_WriteBoxJson(http_chunk_write, &c, ++sSeq, sSession, "box_data", &sBoxStage);
            http_chunk_finish(&c);
        }
        __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
        return 0;
    }
    if (strcmp(path, "/api/v1/save") == 0) {
        http_serve_save(conn);
        __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
        return 0;
    }
    if (strcmp(path, "/api/v1/otel/metrics") == 0) {
        NitroOtelResource res;
        ChunkedHttpCtx c;
        memset(&c, 0, sizeof(c));
        c.conn = conn;
        NitroPort_OtelGetResource(&res);
        NitroPort_OtelCopyMetrics(&sOtelMetricsTmp);
        http_send_chunked_head(conn, "application/json");
        NitroOtel_WriteMetricsJson(http_chunk_write, &c, &res, &sOtelMetricsTmp);
        http_chunk_finish(&c);
        return 0;
    }
    if (strcmp(path, "/api/v1/otel/traces") == 0) {
        NitroOtelResource res;
        NitroOtelContext otelCtx;
        ChunkedHttpCtx c;
        uint32_t since = ls_query_u32(query, "since", 0u);
        uint32_t lastSeq = since;
        size_t n;
        memset(&c, 0, sizeof(c));
        c.conn = conn;
        NitroPort_OtelGetResource(&res);
        NitroPort_OtelGetContext(&otelCtx);
        n = NitroPort_OtelCopySpansSince(since, sOtelSpansTmp, 24u, &lastSeq);
        http_send_chunked_head(conn, "application/json");
        NitroOtel_WriteSpansJson(http_chunk_write, &c, &res, &otelCtx, sOtelSpansTmp, n);
        http_chunk_finish(&c);
        return 0;
    }
    if (strcmp(path, "/api/v1/otel/logs") == 0) {
        NitroOtelResource res;
        NitroOtelContext otelCtx;
        ChunkedHttpCtx c;
        uint32_t since = ls_query_u32(query, "since", 0u);
        uint32_t minSev = ls_query_u32(query, "minSeverity", 1u);
        uint32_t lastSeq = since;
        size_t n;
        memset(&c, 0, sizeof(c));
        c.conn = conn;
        NitroPort_OtelGetResource(&res);
        NitroPort_OtelGetContext(&otelCtx);
        n = NitroPort_OtelCopyLogsSince(since, (uint8_t)minSev, sOtelLogsTmp, 32u, &lastSeq);
        http_send_chunked_head(conn, "application/json");
        NitroOtel_WriteLogsJson(http_chunk_write, &c, &res, &otelCtx, sOtelLogsTmp, n);
        http_chunk_finish(&c);
        return 0;
    }
    if (strcmp(path, "/api/v1/otel/snapshot") == 0) {
        NitroOtelResource res;
        NitroOtelContext otelCtx;
        NitroOtelConfig cfg;
        ChunkedHttpCtx c;
        uint32_t mSeq = 0, tSeq = 0, lSeq = 0, lastT = 0, lastL = 0;
        size_t nSpans, nLogs;
        char hdr[256];
        memset(&c, 0, sizeof(c));
        c.conn = conn;
        NitroPort_OtelGetResource(&res);
        NitroPort_OtelGetContext(&otelCtx);
        NitroPort_OtelGetConfig(&cfg);
        NitroPort_OtelGetSeqs(&mSeq, &tSeq, &lSeq);
        NitroPort_OtelCopyMetrics(&sOtelMetricsTmp);
        nSpans = NitroPort_OtelCopySpansSince(0u, sOtelSpansTmp, 24u, &lastT);
        nLogs = NitroPort_OtelCopyLogsSince(0u, 1u, sOtelLogsTmp, 32u, &lastL);
        http_send_chunked_head(conn, "application/json");
        snprintf(hdr, sizeof(hdr),
                 "{\"ok\":true,\"seqs\":{\"metrics\":%lu,\"traces\":%lu,\"logs\":%lu},"
                 "\"config\":{\"traceSampleEvery\":%lu,\"utcSynced\":%s},\"context\":",
                 (unsigned long)mSeq, (unsigned long)tSeq, (unsigned long)lSeq,
                 (unsigned long)cfg.traceSampleEvery,
                 NitroPort_OtelIsUtcSynced() ? "true" : "false");
        http_chunk_write(&c, hdr, strlen(hdr));
        NitroOtel_WriteContextJson(http_chunk_write, &c, &otelCtx);
        http_chunk_write(&c, ",\"metrics\":", 11);
        NitroOtel_WriteMetricsJson(http_chunk_write, &c, &res, &sOtelMetricsTmp);
        http_chunk_write(&c, ",\"traces\":", 10);
        NitroOtel_WriteSpansJson(http_chunk_write, &c, &res, &otelCtx, sOtelSpansTmp, nSpans);
        http_chunk_write(&c, ",\"logs\":", 8);
        NitroOtel_WriteLogsJson(http_chunk_write, &c, &res, &otelCtx, sOtelLogsTmp, nLogs);
        http_chunk_write(&c, "}", 1);
        http_chunk_finish(&c);
        return 0;
    }
    if (strcmp(path, "/api/v1/otel/export") == 0 || strcmp(path, "/api/v1/telemetry") == 0) {
        http_serve_otel_export(conn);
        __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
        return 0;
    }

    http_send_simple(conn, "404 Not Found", "text/plain", "not found\n", 10);
    return 0;
}

/* ----------------------------------------------------- WebSocket traffic */

static void ws_send_pong(int slot, const uint8_t *payload, size_t len)
{
    uint8_t hdr[10];
    size_t hlen = NitroLiveSync_WsFrameHeader(hdr, 1, 0xAu, len);

    if (ls_conn_send_all(sWs[slot].conn, hdr, hlen) != 0 ||
        (len > 0 && ls_conn_send_all(sWs[slot].conn, payload, len) != 0)) {
        ls_close_ws_slot(slot);
    }
}

static void ws_handle_client_msg(int slot, const char *msg, size_t len)
{
    char text[256];
    size_t copy = len < sizeof(text) - 1 ? len : sizeof(text) - 1;

    memcpy(text, msg, copy);
    text[copy] = '\0';
    if (strstr(text, "request_snapshot") != NULL) {
        sWs[slot].needSnapshot = 1;
    } else if (strstr(text, "get_boxes") != NULL) {
        sWs[slot].wantAllBoxes = 1;
        sWs[slot].nextBoxToSend = 0;
    } else if (strstr(text, "get_box") != NULL) {
        const char *p = strstr(text, "\"box\"");
        if (p != NULL) {
            p = strchr(p, ':');
            if (p != NULL) {
                int idx = atoi(p + 1);
                if (idx >= 0 && idx < NITRO_LIVESYNC_MAX_BOXES) {
                    sWs[slot].wantSingleBox = (int8_t)idx;
                }
            }
        }
    } else if (strstr(text, "room_host") != NULL) {
        char relayUrl[NITRO_LINKROOM_URL_MAX];
        if (ls_extract_json_str(text, "relayUrl", relayUrl, sizeof(relayUrl))) {
            NitroPort_LinkRoomSetRelayUrl(relayUrl);
        }
        NitroPort_LinkRoomHost();
    } else if (strstr(text, "room_join") != NULL) {
        char relayUrl[NITRO_LINKROOM_URL_MAX];
        char code[NITRO_LINKROOM_CODE_MAX];
        if (ls_extract_json_str(text, "relayUrl", relayUrl, sizeof(relayUrl))) {
            NitroPort_LinkRoomSetRelayUrl(relayUrl);
        }
        if (ls_extract_json_str(text, "code", code, sizeof(code))) {
            NitroPort_LinkRoomJoin(code);
        }
    } else if (strstr(text, "room_leave") != NULL) {
        NitroPort_LinkRoomLeave();
    } else if (strstr(text, "subscribe_otel") != NULL) {
        sWs[slot].otelSubscribed = 1;
        sWs[slot].otelWantMetrics = 1;
        sWs[slot].otelWantTraces = 1;
        sWs[slot].otelWantLogs = 1;
        sWs[slot].otelMinSeverity = 1;
        sWs[slot].otelLastMetricsSeq = 0;
        sWs[slot].otelLastTraceSeq = 0;
        sWs[slot].otelLastLogSeq = 0;
        ls_recount_otel_subs();
    } else if (strstr(text, "unsubscribe_otel") != NULL) {
        sWs[slot].otelSubscribed = 0;
        ls_recount_otel_subs();
    } else if (strstr(text, "profile_gpu") != NULL) {
        NitroPort_OtelRequestGpuProfile();
    } else if (strstr(text, "trace_sample") != NULL) {
        int ev = 0;
        if (ls_extract_json_int(text, "every", &ev) && ev >= 0) {
            NitroPort_OtelSetTraceSampleEvery((uint32_t)ev);
        }
    } else if (strstr(text, "verbose") != NULL) {
        int en = 0;
        if (ls_extract_json_bool(text, "enabled", &en)) {
            NitroPort_OtelSetVerbose(en);
        }
    } else if (strstr(text, "sync_time") != NULL) {
        uint64_t utcSec = 0;
        if (ls_extract_json_u64(text, "utcUnixSec", &utcSec) && utcSec >= 1577836800ULL) {
            NitroPort_OtelSyncUtcUnixSec(utcSec);
        }
    }
}

static void otel_ws_send_pong(int slot, const uint8_t *payload, size_t len)
{
    uint8_t hdr[10];
    size_t hlen = NitroLiveSync_WsFrameHeader(hdr, 1, 0xAu, len);

    if (ls_conn_send_all(sOtelWs[slot].conn, hdr, hlen) != 0 ||
        (len > 0 && ls_conn_send_all(sOtelWs[slot].conn, payload, len) != 0)) {
        ls_close_otel_ws_slot(slot);
    }
}

static void otel_ws_handle_msg(int slot, const char *msg, size_t len)
{
    char text[256];
    size_t copy = len < sizeof(text) - 1 ? len : sizeof(text) - 1;

    memcpy(text, msg, copy);
    text[copy] = '\0';
    if (strstr(text, "snapshot") != NULL) {
        sOtelWs[slot].needSnapshot = 1;
    } else if (strstr(text, "profile_gpu") != NULL) {
        NitroPort_OtelRequestGpuProfile();
    } else if (strstr(text, "flush") != NULL) {
        NitroPort_OtelFlush();
    } else if (strstr(text, "trace_sample") != NULL) {
        int ev = 0;
        if (ls_extract_json_int(text, "every", &ev) && ev >= 0) {
            NitroPort_OtelSetTraceSampleEvery((uint32_t)ev);
        }
    } else if (strstr(text, "verbose") != NULL) {
        int en = 0;
        if (ls_extract_json_bool(text, "enabled", &en)) {
            NitroPort_OtelSetVerbose(en);
        }
    } else if (strstr(text, "sync_time") != NULL) {
        uint64_t utcSec = 0;
        if (ls_extract_json_u64(text, "utcUnixSec", &utcSec) && utcSec >= 1577836800ULL) {
            NitroPort_OtelSyncUtcUnixSec(utcSec);
        }
    } else if (strstr(text, "filter") != NULL) {
        int v = 0;
        if (strstr(text, "\"signals\"") != NULL) {
            sOtelWs[slot].wantMetrics = strstr(text, "\"metrics\"") != NULL ? 1u : 0u;
            sOtelWs[slot].wantTraces = strstr(text, "\"traces\"") != NULL ? 1u : 0u;
            sOtelWs[slot].wantLogs = strstr(text, "\"logs\"") != NULL ? 1u : 0u;
        }
        if (ls_extract_json_int(text, "minSeverity", &v) && v >= 0 && v <= 24) {
            sOtelWs[slot].minSeverity = (uint8_t)v;
        }
    }
}

static void otel_ws_poll_rx(int slot)
{
    OtelWsClient *cl = &sOtelWs[slot];
    int n;

    if (cl->conn == NULL) return;
    n = ls_conn_recv_nb(cl->conn, cl->rx + cl->rxLen, sizeof(cl->rx) - cl->rxLen);
    if (n < 0) {
        ls_close_otel_ws_slot(slot);
        return;
    }
    if (n > 0) {
        cl->rxLen += (size_t)n;
        cl->lastActivityMs = osGetTime();
    }
    while (cl->conn != NULL && cl->rxLen > 0) {
        uint8_t fin = 0, op = 0, mask[4];
        const uint8_t *pl = NULL;
        size_t plen = 0, consumed = 0;
        int r = NitroLiveSync_WsParseFrame(cl->rx, cl->rxLen, &fin, &op, &pl, &plen, mask, &consumed);

        if (r == 0) break;
        if (r < 0) {
            ls_close_otel_ws_slot(slot);
            return;
        }
        {
            uint8_t copy[LS_WS_RX_MAX];
            size_t clen = plen < sizeof(copy) ? plen : sizeof(copy);
            if (clen > 0) {
                memcpy(copy, pl, clen);
                NitroLiveSync_WsUnmask(copy, clen, mask);
            }
            if (op == 0x8u) {
                ls_close_otel_ws_slot(slot);
                return;
            } else if (op == 0x9u) {
                otel_ws_send_pong(slot, copy, clen);
            } else if (op == 0x1u) {
                otel_ws_handle_msg(slot, (const char *)copy, clen);
            }
        }
        if (consumed < cl->rxLen) {
            memmove(cl->rx, cl->rx + consumed, cl->rxLen - consumed);
        }
        cl->rxLen -= consumed;
    }
}

static int otel_ws_send_stream(LsConn *conn, const char *typeName, uint32_t seq,
                               const NitroOtelResource *res, const NitroOtelContext *otelCtx,
                               int signalKind,
                               const NitroOtelMetricsSnapshot *metrics,
                               const NitroOtelSpanRecord *spans, size_t nSpans,
                               const NitroOtelLogRecord *logs, size_t nLogs)
{
    WsStreamCtx w;
    char hdr[128];
    int hlen;

    memset(&w, 0, sizeof(w));
    w.conn = conn;
    hlen = snprintf(hdr, sizeof(hdr), "{\"type\":\"%s\",\"seq\":%lu,\"otlp\":",
                    typeName, (unsigned long)seq);
    if (hlen <= 0) return -1;
    ws_stream_write(&w, hdr, (size_t)hlen);
    if (signalKind == 0 && metrics != NULL) {
        NitroOtel_WriteMetricsJson(ws_stream_write, &w, res, metrics);
        ws_stream_write(&w, ",\"context\":", 11);
        NitroOtel_WriteContextJson(ws_stream_write, &w, &metrics->context);
    } else if (signalKind == 1 && spans != NULL) {
        NitroOtel_WriteSpansJson(ws_stream_write, &w, res, otelCtx, spans, nSpans);
    } else if (signalKind == 2 && logs != NULL) {
        NitroOtel_WriteLogsJson(ws_stream_write, &w, res, otelCtx, logs, nLogs);
    }
    ws_stream_write(&w, "}", 1);
    return ws_stream_finish(&w);
}

static void otel_ws_pump_conn(LsConn *conn, int isDedicated, int slot,
                              uint8_t *needHello, uint8_t *needSnapshot,
                              uint8_t wantMetrics, uint8_t wantTraces, uint8_t wantLogs,
                              uint8_t minSeverity,
                              uint32_t *lastMetricsSeq, uint32_t *lastTraceSeq, uint32_t *lastLogSeq)
{
    NitroOtelResource res;
    NitroOtelContext otelCtx;
    uint32_t mSeq = 0, tSeq = 0, lSeq = 0;

    if (conn == NULL) return;
    NitroPort_OtelGetResource(&res);
    NitroPort_OtelGetContext(&otelCtx);
    NitroPort_OtelGetSeqs(&mSeq, &tSeq, &lSeq);

    if (needHello && *needHello) {
        WsStreamCtx w;
        char hello[384];
        int hlen;
        memset(&w, 0, sizeof(w));
        w.conn = conn;
        hlen = snprintf(hello, sizeof(hello),
                        "{\"type\":\"otel_hello\",\"protocol\":\"otlp/json-v1\","
                        "\"service\":\"%s\",\"version\":\"%s\",\"variant\":\"%s\",\"device\":\"%s\","
                        "\"build\":\"%s\",\"instanceId\":\"%s\"}",
                        res.serviceName, res.serviceVersion, res.variant, res.deviceModel,
                        res.buildProfile, res.instanceId);
        if (hlen < 0) hlen = 0;
        if ((size_t)hlen >= sizeof(hello)) hlen = (int)sizeof(hello) - 1;
        ws_stream_write(&w, hello, (size_t)hlen);
        if (ws_stream_finish(&w) != 0) {
            if (isDedicated) ls_close_otel_ws_slot(slot);
            else ls_close_ws_slot(slot);
            return;
        }
        *needHello = 0;
    }

    if (needSnapshot && *needSnapshot) {
        *lastMetricsSeq = 0;
        *lastTraceSeq = 0;
        *lastLogSeq = 0;
        *needSnapshot = 0;
    }

    if (wantMetrics && mSeq > *lastMetricsSeq) {
        if (NitroPort_OtelCopyMetrics(&sOtelMetricsTmp)) {
            if (otel_ws_send_stream(conn, "otel_metrics", sOtelMetricsTmp.seq, &res, &otelCtx,
                                    0, &sOtelMetricsTmp, NULL, 0, NULL, 0) != 0) {
                if (isDedicated) ls_close_otel_ws_slot(slot);
                else ls_close_ws_slot(slot);
                return;
            }
            *lastMetricsSeq = sOtelMetricsTmp.seq;
        }
    }
    if (wantTraces && tSeq > *lastTraceSeq) {
        uint32_t nextSeq = *lastTraceSeq;
        size_t n = NitroPort_OtelCopySpansSince(*lastTraceSeq, sOtelSpansTmp, 24u, &nextSeq);
        *lastTraceSeq = nextSeq;
        if (n > 0) {
            if (otel_ws_send_stream(conn, "otel_traces", nextSeq, &res, &otelCtx,
                                    1, NULL, sOtelSpansTmp, n, NULL, 0) != 0) {
                if (isDedicated) ls_close_otel_ws_slot(slot);
                else ls_close_ws_slot(slot);
                return;
            }
        }
    }
    if (wantLogs && lSeq > *lastLogSeq) {
        uint32_t nextSeq = *lastLogSeq;
        size_t n = NitroPort_OtelCopyLogsSince(*lastLogSeq, minSeverity, sOtelLogsTmp, 32u, &nextSeq);
        *lastLogSeq = nextSeq;
        if (n > 0) {
            if (otel_ws_send_stream(conn, "otel_logs", nextSeq, &res, &otelCtx,
                                    2, NULL, NULL, 0, sOtelLogsTmp, n) != 0) {
                if (isDedicated) ls_close_otel_ws_slot(slot);
                else ls_close_ws_slot(slot);
                return;
            }
        }
    }
}

static void otel_ws_broadcast_all(void)
{
    int i;
    if (__atomic_load_n(&sOtelSubCount, __ATOMIC_ACQUIRE) <= 0) {
        return;
    }
    for (i = 0; i < LS_MAX_OTEL_WS_CLIENTS; i++) {
        if (sOtelWs[i].conn != NULL) {
            otel_ws_pump_conn(sOtelWs[i].conn, 1, i,
                              &sOtelWs[i].needHello, &sOtelWs[i].needSnapshot,
                              sOtelWs[i].wantMetrics, sOtelWs[i].wantTraces, sOtelWs[i].wantLogs,
                              sOtelWs[i].minSeverity,
                              &sOtelWs[i].lastMetricsSeq, &sOtelWs[i].lastTraceSeq, &sOtelWs[i].lastLogSeq);
        }
    }
    for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
        if (sWs[i].conn != NULL && sWs[i].otelSubscribed) {
            otel_ws_pump_conn(sWs[i].conn, 0, i,
                              NULL, NULL,
                              sWs[i].otelWantMetrics, sWs[i].otelWantTraces, sWs[i].otelWantLogs,
                              sWs[i].otelMinSeverity,
                              &sWs[i].otelLastMetricsSeq, &sWs[i].otelLastTraceSeq, &sWs[i].otelLastLogSeq);
        }
    }
}

static void ws_poll_client_rx(int slot)
{
    WsClient *cl = &sWs[slot];
    int n;

    if (cl->conn == NULL) {
        return;
    }
    n = ls_conn_recv_nb(cl->conn, cl->rx + cl->rxLen, sizeof(cl->rx) - cl->rxLen);
    if (n < 0) {
        ls_close_ws_slot(slot);
        return;
    }
    if (n > 0) {
        cl->rxLen += (size_t)n;
        cl->lastActivityMs = osGetTime();
    }

    while (cl->conn != NULL && cl->rxLen > 0) {
        uint8_t fin = 0, op = 0, mask[4];
        const uint8_t *pl = NULL;
        size_t plen = 0, consumed = 0;
        int r = NitroLiveSync_WsParseFrame(cl->rx, cl->rxLen, &fin, &op, &pl, &plen, mask, &consumed);

        if (r == 0) {
            break;
        }
        if (r < 0) {
            ls_close_ws_slot(slot);
            return;
        }
        {
            uint8_t copy[LS_WS_RX_MAX];
            size_t clen = plen < sizeof(copy) ? plen : sizeof(copy);
            if (clen > 0) {
                memcpy(copy, pl, clen);
                NitroLiveSync_WsUnmask(copy, clen, mask);
            }
            if (op == 0x8u) { /* CLOSE */
                ls_close_ws_slot(slot);
                return;
            } else if (op == 0x9u) { /* PING */
                ws_send_pong(slot, copy, clen);
            } else if (op == 0x1u) { /* TEXT */
                ws_handle_client_msg(slot, (const char *)copy, clen);
            }
        }
        if (consumed < cl->rxLen) {
            memmove(cl->rx, cl->rx + consumed, cl->rxLen - consumed);
        }
        cl->rxLen -= consumed;
    }
}

static void ws_send_staged_snapshot_to(int slot)
{
    WsStreamCtx w;

    if (sWs[slot].conn == NULL) {
        return;
    }
    memset(&w, 0, sizeof(w));
    w.conn = sWs[slot].conn;
    NitroLiveSync_WriteSnapshotJson(ws_stream_write, &w, ++sSeq, sSession, &sSnapStage);
    if (ws_stream_finish(&w) != 0) {
        ls_close_ws_slot(slot);
    } else {
        sEventsSent++;
        __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
        if (sSnapStage.hasActiveBattle) {
            sBattleLastSent = sSnapStage.activeBattle;
            sBattleHasLastSent = 1;
        }
    }
}

static void ws_send_snapshot_to(int slot)
{
    if (sWs[slot].conn == NULL || !ls_request_snapshot()) {
        return;
    }
    ws_send_staged_snapshot_to(slot);
}

static void ws_service_client_requests(void)
{
    int i;

    for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
        int snapFresh = 0;
        if (sWs[i].conn == NULL) {
            continue;
        }
        if (sWs[i].needHello) {
            WsStreamCtx w;
            const char *game = "black2";
            uint8_t boxes = 24;

            if (ls_request_snapshot()) {
                snapFresh = 1;
                game = sSnapStage.game[0] != '\0' ? sSnapStage.game : "black2";
                boxes = sSnapStage.boxesTotal ? sSnapStage.boxesTotal : 24;
            }
            memset(&w, 0, sizeof(w));
            w.conn = sWs[i].conn;
            NitroLiveSync_WriteHelloJson(ws_stream_write, &w, ++sSeq, sSession, game, sHostname, boxes);
            if (ws_stream_finish(&w) != 0) {
                ls_close_ws_slot(i);
                continue;
            }
            sWs[i].needHello = 0;
        }
        if (sWs[i].needSnapshot) {
            sWs[i].needSnapshot = 0;
            if (snapFresh) {
                ws_send_staged_snapshot_to(i);
            } else {
                ws_send_snapshot_to(i);
            }
            continue;
        }
        if (sWs[i].wantSingleBox >= 0) {
            uint8_t idx = (uint8_t)sWs[i].wantSingleBox;
            sWs[i].wantSingleBox = -1;
            if (ls_request_box(idx)) {
                WsStreamCtx w;
                memset(&w, 0, sizeof(w));
                w.conn = sWs[i].conn;
                NitroLiveSync_WriteBoxJson(ws_stream_write, &w, ++sSeq, sSession, "box_data", &sBoxStage);
                if (ws_stream_finish(&w) != 0) {
                    ls_close_ws_slot(i);
                }
            }
            continue;
        }
        if (sWs[i].wantAllBoxes) {
            uint8_t total = sSnapStage.boxesTotal ? sSnapStage.boxesTotal : 24;
            if (sWs[i].nextBoxToSend >= total) {
                sWs[i].wantAllBoxes = 0;
            } else {
                uint8_t idx = sWs[i].nextBoxToSend++;
                if (ls_request_box(idx)) {
                    WsStreamCtx w;
                    memset(&w, 0, sizeof(w));
                    w.conn = sWs[i].conn;
                    NitroLiveSync_WriteBoxJson(ws_stream_write, &w, ++sSeq, sSession, "box_data", &sBoxStage);
                    if (ws_stream_finish(&w) != 0) {
                        ls_close_ws_slot(i);
                    }
                }
            }
        }
    }
}

/* -------------------------------------------------- Cloud LiveSync Mirror */

typedef struct CloudBufCtx {
    char *buf;
    size_t len;
    size_t cap;
} CloudBufCtx;

static int cloud_buf_write(void *ctx, const char *data, size_t len)
{
    CloudBufCtx *c = (CloudBufCtx *)ctx;
    if (c->len + len >= c->cap) {
        len = (c->cap > c->len + 1u) ? (c->cap - c->len - 1u) : 0u;
    }
    if (len > 0) {
        memcpy(c->buf + c->len, data, len);
        c->len += len;
        c->buf[c->len] = '\0';
    }
    return 0;
}

static void cloud_mirror_close(void)
{
    if (sCloudWs != NULL) {
        NitroPort_CloudWsClose(sCloudWs);
        sCloudWs = NULL;
    }
    sCloudNeedSnap = 0;
    sCloudWantAllBoxes = 0;
    sCloudWantSingleBox = -1;
}

static void cloud_mirror_send_buf(const char *data, size_t len)
{
    if (sCloudWs == NULL || len == 0) return;
    if (NitroPort_CloudWsSendText(sCloudWs, data, len) != 0) {
        NitroPort_Log("[livesync] cloud mirror disconnected on send");
        cloud_mirror_close();
        sCloudNextRetryMs = osGetTime() + 5000;
    } else {
        sEventsSent++;
        __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
    }
}

static void cloud_mirror_step(void)
{
    u64 now = osGetTime();
    if (!NitroPort_LinkRoomHasRelayUrl()) {
        if (sCloudWs != NULL) cloud_mirror_close();
        return;
    }
    if (sCloudWs == NULL) {
        if (now >= sCloudNextRetryMs) {
            char path[96];
            snprintf(path, sizeof(path), "/livesync/%s?role=host", sCloudToken);
            sCloudWs = NitroPort_CloudWsOpen(path);
            if (sCloudWs != NULL) {
                sCloudNeedSnap = 1;
                sCloudBackoffMs = 5000;
                sCloudLastPingMs = now;
                NitroPort_Log("[livesync] cloud mirror connected (%s/livesync/%s)",
                              NitroPort_LinkRoomGetRelayUrl(), sCloudToken);
            } else {
                sCloudNextRetryMs = now + sCloudBackoffMs;
                if (sCloudBackoffMs < 60000) {
                    sCloudBackoffMs *= 2;
                    if (sCloudBackoffMs > 60000) sCloudBackoffMs = 60000;
                }
            }
        }
        return;
    }

    /* Keepalive ping every 25s so Cloudflare/NAT never drops idle cloud mirrors */
    if (now - sCloudLastPingMs >= 25000) {
        sCloudLastPingMs = now;
        if (NitroPort_CloudWsSendPing(sCloudWs) != 0) {
            NitroPort_Log("[livesync] cloud mirror disconnected on ping");
            cloud_mirror_close();
            sCloudNextRetryMs = now + 5000;
            return;
        }
    }

    /* Poll inbound viewer requests over cloud mirror */
    {
        char rx[512];
        size_t rxLen = 0;
        int rr = NitroPort_CloudWsRecvText(sCloudWs, rx, sizeof(rx), &rxLen);
        if (rr < 0) {
            NitroPort_Log("[livesync] cloud mirror disconnected on recv");
            cloud_mirror_close();
            sCloudNextRetryMs = now + 5000;
            return;
        }
        if (rr > 0 && rxLen > 0) {
            if (strstr(rx, "request_snapshot") != NULL) {
                sCloudNeedSnap = 1;
            } else if (strstr(rx, "get_boxes") != NULL) {
                sCloudWantAllBoxes = 1;
                sCloudNextBox = 0;
            } else if (strstr(rx, "get_box") != NULL) {
                const char *p = strstr(rx, "\"box\"");
                if (p != NULL) {
                    p = strchr(p, ':');
                    if (p != NULL) {
                        int idx = atoi(p + 1);
                        if (idx >= 0 && idx < NITRO_LIVESYNC_MAX_BOXES) {
                            sCloudWantSingleBox = (int8_t)idx;
                        }
                    }
                }
            } else if (strstr(rx, "room_host") != NULL) {
                NitroPort_LinkRoomHost();
            } else if (strstr(rx, "room_join") != NULL) {
                char code[NITRO_LINKROOM_CODE_MAX];
                if (ls_extract_json_str(rx, "code", code, sizeof(code))) {
                    NitroPort_LinkRoomJoin(code);
                }
            } else if (strstr(rx, "room_leave") != NULL) {
                NitroPort_LinkRoomLeave();
            }
        }
    }

    if (sCloudNeedSnap && ls_request_snapshot()) {
        CloudBufCtx cb = { sCloudJsonBuf, 0, sizeof(sCloudJsonBuf) };
        sCloudNeedSnap = 0;
        NitroLiveSync_WriteSnapshotJson(cloud_buf_write, &cb, ++sSeq, sSession, &sSnapStage);
        cloud_mirror_send_buf(cb.buf, cb.len);
        if (sSnapStage.hasActiveBattle) {
            sBattleLastSent = sSnapStage.activeBattle;
            sBattleHasLastSent = 1;
        }
        return;
    }
    if (sCloudWs != NULL && sCloudWantSingleBox >= 0) {
        uint8_t idx = (uint8_t)sCloudWantSingleBox;
        sCloudWantSingleBox = -1;
        if (ls_request_box(idx)) {
            CloudBufCtx cb = { sCloudJsonBuf, 0, sizeof(sCloudJsonBuf) };
            NitroLiveSync_WriteBoxJson(cloud_buf_write, &cb, ++sSeq, sSession, "box_data", &sBoxStage);
            cloud_mirror_send_buf(cb.buf, cb.len);
        }
        return;
    }
    if (sCloudWs != NULL && sCloudWantAllBoxes) {
        uint8_t total = sSnapStage.boxesTotal ? sSnapStage.boxesTotal : 24;
        if (sCloudNextBox >= total) {
            sCloudWantAllBoxes = 0;
        } else {
            uint8_t idx = sCloudNextBox++;
            if (ls_request_box(idx)) {
                CloudBufCtx cb = { sCloudJsonBuf, 0, sizeof(sCloudJsonBuf) };
                NitroLiveSync_WriteBoxJson(cloud_buf_write, &cb, ++sSeq, sSession, "box_data", &sBoxStage);
                cloud_mirror_send_buf(cb.buf, cb.len);
            }
        }
    }
}

static void ws_broadcast_events(void)
{
    int clients = ls_count_clients();
    int hasSink = (clients > 0 || sCloudWs != NULL);

    /* Coalesced battle_start / delta battle_update */
    {
        uint8_t doStart = 0;
        uint8_t doUpdate = 0;
        LightLock_Lock(&sLock);
        if (sBattleStartPending) {
            sBattleTx = sBattleStage;
            sBattleStartPending = 0;
            sBattleUpdatePending = 0;
            doStart = 1;
        } else if (sBattleUpdatePending) {
            sBattleTx = sBattleStage;
            sBattleUpdatePending = 0;
            doUpdate = 1;
        }
        LightLock_Unlock(&sLock);

        if (doStart) {
            if (hasSink) {
                int i;
                ++sSeq;
                for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
                    WsStreamCtx w;
                    if (sWs[i].conn == NULL) continue;
                    memset(&w, 0, sizeof(w));
                    w.conn = sWs[i].conn;
                    NitroLiveSync_WriteBattleStartJson(ws_stream_write, &w, sSeq, sSession, &sBattleTx);
                    if (ws_stream_finish(&w) != 0) {
                        ls_close_ws_slot(i);
                    } else {
                        sEventsSent++;
                        __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
                    }
                }
                if (sCloudWs != NULL) {
                    CloudBufCtx cb = { sCloudJsonBuf, 0, sizeof(sCloudJsonBuf) };
                    NitroLiveSync_WriteBattleStartJson(cloud_buf_write, &cb, sSeq, sSession, &sBattleTx);
                    cloud_mirror_send_buf(cb.buf, cb.len);
                }
            }
            sBattleLastSent = sBattleTx;
            sBattleHasLastSent = 1;
        } else if (doUpdate) {
            int emitFull = !sBattleHasLastSent;
            int hasDiff = emitFull || NitroLiveSync_BattleHasDiff(&sBattleLastSent, &sBattleTx);
            if (hasDiff) {
                if (hasSink) {
                    int i;
                    ++sSeq;
                    for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
                        WsStreamCtx w;
                        if (sWs[i].conn == NULL) continue;
                        memset(&w, 0, sizeof(w));
                        w.conn = sWs[i].conn;
                        if (emitFull) {
                            NitroLiveSync_WriteBattleStartJson(ws_stream_write, &w, sSeq, sSession, &sBattleTx);
                        } else {
                            NitroLiveSync_WriteBattleUpdateJson(ws_stream_write, &w, sSeq, sSession,
                                                                &sBattleLastSent, &sBattleTx);
                        }
                        if (ws_stream_finish(&w) != 0) {
                            ls_close_ws_slot(i);
                        } else {
                            sEventsSent++;
                            __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
                        }
                    }
                    if (sCloudWs != NULL) {
                        CloudBufCtx cb = { sCloudJsonBuf, 0, sizeof(sCloudJsonBuf) };
                        if (emitFull) {
                            NitroLiveSync_WriteBattleStartJson(cloud_buf_write, &cb, sSeq, sSession, &sBattleTx);
                        } else {
                            NitroLiveSync_WriteBattleUpdateJson(cloud_buf_write, &cb, sSeq, sSession,
                                                                &sBattleLastSent, &sBattleTx);
                        }
                        cloud_mirror_send_buf(cb.buf, cb.len);
                    }
                }
                sBattleLastSent = sBattleTx;
                sBattleHasLastSent = 1;
            }
        }
    }

    /* Drain queued incremental events */
    for (;;) {
        NitroLiveSyncEvent ev;
        int got = 0;
        int i;

        LightLock_Lock(&sLock);
        if (sRingCount > 0) {
            ev = sRing[sRingHead];
            sRingHead = (sRingHead + 1u) % LS_EVENT_RING;
            sRingCount--;
            got = 1;
        }
        LightLock_Unlock(&sLock);
        if (!got) {
            break;
        }
        if (ev.type == NITRO_LS_EVT_BATTLE_END) {
            sBattleHasLastSent = 0;
        }
        if (ev.type == NITRO_LS_EVT_SAVE_LOADED || ev.type == NITRO_LS_EVT_NEW_GAME) {
            sBattleHasLastSent = 0;
            ls_new_session();
            for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
                if (sWs[i].conn != NULL) {
                    sWs[i].needSnapshot = 1;
                }
            }
            if (sCloudWs != NULL) {
                sCloudNeedSnap = 1;
            }
        }
        if (!hasSink) {
            continue;
        }
        ++sSeq;
        for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
            WsStreamCtx w;
            if (sWs[i].conn == NULL) {
                continue;
            }
            memset(&w, 0, sizeof(w));
            w.conn = sWs[i].conn;
            NitroLiveSync_WriteEventJson(ws_stream_write, &w, sSeq, sSession, &ev);
            if (ws_stream_finish(&w) != 0) {
                ls_close_ws_slot(i);
            } else {
                sEventsSent++;
                __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
            }
        }
        if (sCloudWs != NULL) {
            CloudBufCtx cb = { sCloudJsonBuf, 0, sizeof(sCloudJsonBuf) };
            NitroLiveSync_WriteEventJson(cloud_buf_write, &cb, sSeq, sSession, &ev);
            cloud_mirror_send_buf(cb.buf, cb.len);
        }
    }

    /* Coalesced party_changed */
    if (__atomic_load_n(&sPartyReady, __ATOMIC_ACQUIRE)) {
        int i;
        if (hasSink) {
            ++sSeq;
            for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
                WsStreamCtx w;
                if (sWs[i].conn == NULL) {
                    continue;
                }
                memset(&w, 0, sizeof(w));
                w.conn = sWs[i].conn;
                NitroLiveSync_WritePartyJson(ws_stream_write, &w, sSeq, sSession, sPartyStage, sPartyStageCount);
                if (ws_stream_finish(&w) != 0) {
                    ls_close_ws_slot(i);
                } else {
                    sEventsSent++;
                    __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
                }
            }
            if (sCloudWs != NULL) {
                CloudBufCtx cb = { sCloudJsonBuf, 0, sizeof(sCloudJsonBuf) };
                NitroLiveSync_WritePartyJson(cloud_buf_write, &cb, sSeq, sSession, sPartyStage, sPartyStageCount);
                cloud_mirror_send_buf(cb.buf, cb.len);
            }
        }
        __atomic_store_n(&sPartyReady, 0, __ATOMIC_RELEASE);
    }

    /* Coalesced box_changed */
    if (__atomic_load_n(&sBoxEvtReady, __ATOMIC_ACQUIRE)) {
        int i;
        if (hasSink) {
            ++sSeq;
            for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
                WsStreamCtx w;
                if (sWs[i].conn == NULL) {
                    continue;
                }
                memset(&w, 0, sizeof(w));
                w.conn = sWs[i].conn;
                NitroLiveSync_WriteBoxJson(ws_stream_write, &w, sSeq, sSession, "box_changed", &sBoxEvtStage);
                if (ws_stream_finish(&w) != 0) {
                    ls_close_ws_slot(i);
                } else {
                    sEventsSent++;
                    __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
                }
            }
            if (sCloudWs != NULL) {
                CloudBufCtx cb = { sCloudJsonBuf, 0, sizeof(sCloudJsonBuf) };
                NitroLiveSync_WriteBoxJson(cloud_buf_write, &cb, sSeq, sSession, "box_changed", &sBoxEvtStage);
                cloud_mirror_send_buf(cb.buf, cb.len);
            }
        }
        __atomic_store_n(&sBoxEvtReady, 0, __ATOMIC_RELEASE);
    }

    /* Coalesced player_position (rate-limited ~12.5 Hz, immediate on zone change) */
    {
        NitroLiveSyncPlayerPos posTx;
        int sendPos = 0;
        u64 nowMs = osGetTime();

        LightLock_Lock(&sLock);
        if (sPosPending) {
            if (!hasSink) {
                sPosPending = 0;
            } else if (sPosStage.zoneId != sPosLastSentZone || nowMs - sPosLastSentMs >= 80u) {
                posTx = sPosStage;
                sPosPending = 0;
                sendPos = 1;
            }
        }
        LightLock_Unlock(&sLock);

        if (sendPos) {
            int i;
            sPosLastSentMs = nowMs;
            sPosLastSentZone = posTx.zoneId;
            ++sSeq;
            for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
                WsStreamCtx w;
                if (sWs[i].conn == NULL) {
                    continue;
                }
                memset(&w, 0, sizeof(w));
                w.conn = sWs[i].conn;
                NitroLiveSync_WritePlayerPosJson(ws_stream_write, &w, sSeq, sSession, &posTx);
                if (ws_stream_finish(&w) != 0) {
                    ls_close_ws_slot(i);
                } else {
                    sEventsSent++;
                    __atomic_store_n(&sActivityFlag, 1, __ATOMIC_RELEASE);
                }
            }
            if (sCloudWs != NULL) {
                CloudBufCtx cb = { sCloudJsonBuf, 0, sizeof(sCloudJsonBuf) };
                NitroLiveSync_WritePlayerPosJson(cloud_buf_write, &cb, sSeq, sSession, &posTx);
                cloud_mirror_send_buf(cb.buf, cb.len);
            }
        }
    }
}

/* ----------------------------------------------------------- Server loop */

static void ls_teardown_sockets(void)
{
    int i;

    cloud_mirror_close();
    for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
        ls_close_ws_slot(i);
    }
    for (i = 0; i < LS_MAX_OTEL_WS_CLIENTS; i++) {
        ls_close_otel_ws_slot(i);
    }
    if (sListenFd >= 0) {
        closesocket(sListenFd);
        sListenFd = -1;
    }
    if (sMdnsFd >= 0) {
        closesocket(sMdnsFd);
        sMdnsFd = -1;
    }
    LightLock_Lock(&sLock);
    sIpHost = 0;
    sTlsRegisteredIp = 0;
    sTlsHostname[0] = '\0';
    LightLock_Unlock(&sLock);
}

static int ls_open_listener(uint16_t port)
{
    struct sockaddr_in addr;
    int yes = 1;

    sListenFd = socket(AF_INET, SOCK_STREAM, 0);
    if (sListenFd < 0) {
        return 0;
    }
    setsockopt(sListenFd, SOL_SOCKET, SO_REUSEADDR, &yes, sizeof(yes));
    ls_set_nonblocking(sListenFd);
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons(port);
    addr.sin_addr.s_addr = htonl(INADDR_ANY);
    if (bind(sListenFd, (struct sockaddr *)&addr, sizeof(addr)) != 0 || listen(sListenFd, 3) != 0) {
        closesocket(sListenFd);
        sListenFd = -1;
        return 0;
    }
    return 1;
}

static int ls_wifi_is_up(void)
{
    u32 wifi = 0;

    if (!sAcReady) {
        if (R_SUCCEEDED(acInit())) {
            sAcReady = 1;
        }
    }
    if (!sAcReady) {
        return 0;
    }
    if (R_FAILED(ACU_GetWifiStatus(&wifi)) || wifi == 0) {
        return 0;
    }
    return 1;
}

static void ls_server_thread(void *arg)
{
    extern void NitroPort_CrashHandlerHere(void);
    u64 nextWifiCheck = 0;
    (void)arg;
    NitroPort_CrashHandlerHere();
    NitroPort_OtelSetThreadName("livesync");

    while (!sQuit) {
        if (!sEnabled || sSuspended) {
            if (sListenFd >= 0 || sMdnsFd >= 0) {
                ls_teardown_sockets();
                NitroPort_Log("[livesync] server stopped");
            }
            ls_update_state(NITRO_LIVESYNC_OFF);
            LightEvent_WaitTimeout(&sWake, 100 * 1000000LL);
            continue;
        }

        if (sListenFd < 0) {
            uint32_t ipNet;

            ls_update_state(NITRO_LIVESYNC_WAITING_WIFI);
            if (!ls_wifi_is_up() || !NitroPort_SocEnsureReady()) {
                LightEvent_WaitTimeout(&sWake, 2000 * 1000000LL);
                continue;
            }
            sPort = ls_configured_port();
            if (!ls_open_listener(sPort)) {
                ls_update_state(NITRO_LIVESYNC_ERROR);
                NitroPort_Log("[livesync] failed to bind port %u (errno %d)", (unsigned)sPort, errno);
                LightEvent_WaitTimeout(&sWake, 2000 * 1000000LL);
                continue;
            }
            ipNet = (uint32_t)gethostid();
            LightLock_Lock(&sLock);
            sIpHost = ntohl(ipNet);
            if (NitroLiveSync_FormatLanTlsHost(sIpHost, LS_TLS_DOMAIN, sTlsHostname, sizeof(sTlsHostname)) != 0) {
                sTlsHostname[0] = '\0';
            }
            LightLock_Unlock(&sLock);
            ls_tls_load_from_disk();
            ls_new_session();
            mdns_open_and_claim();
            ls_update_state(NITRO_LIVESYNC_LISTENING);
            nextWifiCheck = osGetTime() + 2000;
            NitroPort_Log("[livesync] listening on http://%u.%u.%u.%u:%u (%s)",
                          (unsigned)((sIpHost >> 24) & 0xFFu), (unsigned)((sIpHost >> 16) & 0xFFu),
                          (unsigned)((sIpHost >> 8) & 0xFFu), (unsigned)(sIpHost & 0xFFu),
                          (unsigned)sPort, sHostname);
        }

        /* Periodically verify Wi-Fi is still up */
        if (osGetTime() >= nextWifiCheck) {
            nextWifiCheck = osGetTime() + 2000;
            if (!ls_wifi_is_up()) {
                NitroPort_Log("[livesync] Wi-Fi lost; resetting sockets");
                ls_teardown_sockets();
                ls_update_state(NITRO_LIVESYNC_WAITING_WIFI);
                continue;
            }
        }

        /* Zero-timeout poll across listener, mDNS, and active WS + OTel WS clients */
        {
            struct pollfd fds[2 + LS_MAX_WS_CLIENTS + LS_MAX_OTEL_WS_CLIENTS];
            nfds_t nfds = 0;
            int idxListen = -1, idxMdns = -1;
            int idxWs[LS_MAX_WS_CLIENTS];
            int idxOtelWs[LS_MAX_OTEL_WS_CLIENTS];
            int i, r;

            fds[nfds].fd = sListenFd;
            fds[nfds].events = POLLIN;
            fds[nfds].revents = 0;
            idxListen = (int)nfds++;

            if (sMdnsFd >= 0) {
                fds[nfds].fd = sMdnsFd;
                fds[nfds].events = POLLIN;
                fds[nfds].revents = 0;
                idxMdns = (int)nfds++;
            }
            for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
                idxWs[i] = -1;
                if (sWs[i].conn != NULL && sWs[i].conn->fd >= 0) {
                    fds[nfds].fd = sWs[i].conn->fd;
                    fds[nfds].events = POLLIN;
                    fds[nfds].revents = 0;
                    idxWs[i] = (int)nfds++;
                }
            }
            for (i = 0; i < LS_MAX_OTEL_WS_CLIENTS; i++) {
                idxOtelWs[i] = -1;
                if (sOtelWs[i].conn != NULL && sOtelWs[i].conn->fd >= 0) {
                    fds[nfds].fd = sOtelWs[i].conn->fd;
                    fds[nfds].events = POLLIN;
                    fds[nfds].revents = 0;
                    idxOtelWs[i] = (int)nfds++;
                }
            }

            r = poll(fds, nfds, 0);
            if (r > 0) {
                if (idxMdns >= 0 && (fds[idxMdns].revents & POLLIN)) {
                    mdns_poll_packets(NULL, NULL);
                }
                if (idxListen >= 0 && (fds[idxListen].revents & POLLIN)) {
                    struct sockaddr_in peer;
                    socklen_t plen = sizeof(peer);
                    int cfd = accept(sListenFd, (struct sockaddr *)&peer, &plen);
                    if (cfd >= 0) {
                        int one = 1;
                        LsConn *conn;
                        setsockopt(cfd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
                        ls_set_nonblocking(cfd);
                        conn = ls_conn_negotiate(cfd);
                        if (conn != NULL) {
                            if (!ls_handle_http(conn)) {
                                ls_conn_destroy(conn, 1);
                            }
                        }
                    }
                }
                for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
                    if (idxWs[i] >= 0 && (fds[idxWs[i]].revents & (POLLIN | POLLHUP | POLLERR))) {
                        ws_poll_client_rx(i);
                    }
                }
                for (i = 0; i < LS_MAX_OTEL_WS_CLIENTS; i++) {
                    if (idxOtelWs[i] >= 0 && (fds[idxOtelWs[i]].revents & (POLLIN | POLLHUP | POLLERR))) {
                        otel_ws_poll_rx(i);
                    }
                }
            }
            /* Drain any buffered TLS application bytes already decrypted by mbedTLS */
            for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
                if (ls_conn_has_pending_rx(sWs[i].conn)) {
                    ws_poll_client_rx(i);
                }
            }
            for (i = 0; i < LS_MAX_OTEL_WS_CLIENTS; i++) {
                if (ls_conn_has_pending_rx(sOtelWs[i].conn)) {
                    otel_ws_poll_rx(i);
                }
            }
        }

        ws_service_client_requests();
        ls_tls_sync_step();
        cloud_mirror_step();
        ws_broadcast_events();
        otel_ws_broadcast_all();
        ls_update_state((ls_count_clients() > 0 || sCloudWs != NULL) ? NITRO_LIVESYNC_CONNECTED : NITRO_LIVESYNC_LISTENING);

        {
            int anyBoxStreaming = (sCloudNeedSnap || sCloudWantAllBoxes || sCloudWantSingleBox >= 0) ? 1 : 0, i;
            for (i = 0; i < LS_MAX_WS_CLIENTS; i++) {
                if (sWs[i].conn != NULL && (sWs[i].needHello || sWs[i].needSnapshot ||
                                            sWs[i].wantAllBoxes || sWs[i].wantSingleBox >= 0)) {
                    anyBoxStreaming = 1;
                    break;
                }
            }
            if (!anyBoxStreaming) {
                LightEvent_WaitTimeout(&sWake, 30 * 1000000LL);
            } else {
                svcSleepThread(2 * 1000000LL);
            }
        }
    }

    ls_teardown_sockets();
    ls_tls_free_config();
    if (sAcReady) {
        acExit();
        sAcReady = 0;
    }
}

/* ----------------------------------------------------------- Public API */

void NitroPort_LiveSyncRegisterProvider(const NitroLiveSyncProvider *provider)
{
    ls_ensure_init();
    if (provider != NULL) {
        sProvider = *provider;
        sHasProvider = 1;
    } else {
        memset(&sProvider, 0, sizeof(sProvider));
        sHasProvider = 0;
    }
}

void NitroPort_LiveSyncSetEnabled(int enabled)
{
    ls_ensure_init();
    enabled = enabled ? 1 : 0;
    if (enabled && !sThreadRunning && !sQuit) {
        s32 prio = 0x30;
        svcGetThreadPriority(&prio, CUR_THREAD_HANDLE);
        if (prio > 0x3C) {
            prio = 0x3C;
        }
        /* Core 0, strictly below GameThread so gameplay/audio/GPU stay untouched */
        sThread = threadCreate(ls_server_thread, NULL, 56 * 1024, prio + 2, 0, false);
        if (sThread != NULL) {
            sThreadRunning = 1;
            NitroPort_OtelSetNotifyFn(ls_otel_notify);
        } else {
            NitroPort_Log("[livesync] failed to start server thread");
            ls_update_state(NITRO_LIVESYNC_ERROR);
            return;
        }
    }
    __atomic_store_n(&sEnabled, enabled, __ATOMIC_RELEASE);
    LightEvent_Signal(&sWake);
}

int NitroPort_LiveSyncIsEnabled(void)
{
    return __atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE);
}

void NitroPort_LiveSyncGetStatus(NitroLiveSyncStatus *out)
{
    if (out == NULL) {
        return;
    }
    ls_ensure_init();
    memset(out, 0, sizeof(*out));
    LightLock_Lock(&sLock);
    out->state = sState;
    out->port = sPort;
    out->ip = sIpHost;
    out->eventsSent = sEventsSent;
    out->clientCount = (uint8_t)ls_count_clients();
    out->tlsReady = sTlsConfigured ? 1u : 0u;
    snprintf(out->hostname, sizeof(out->hostname), "%s", sHostname);
    snprintf(out->tlsHostname, sizeof(out->tlsHostname), "%s", sTlsHostname);
    if (sIpHost != 0) {
        snprintf(out->url, sizeof(out->url), "http://%u.%u.%u.%u:%u",
                 (unsigned)((sIpHost >> 24) & 0xFFu), (unsigned)((sIpHost >> 16) & 0xFFu),
                 (unsigned)((sIpHost >> 8) & 0xFFu), (unsigned)(sIpHost & 0xFFu), (unsigned)sPort);
        snprintf(out->mdnsUrl, sizeof(out->mdnsUrl), "http://%s:%u", sHostname, (unsigned)sPort);
        if (sTlsHostname[0] != '\0') {
            snprintf(out->wssUrl, sizeof(out->wssUrl), "wss://%s:%u/ws", sTlsHostname, (unsigned)sPort);
        }
    }
    LightLock_Unlock(&sLock);
}

int NitroPort_LiveSyncTakeActivity(void)
{
    return __atomic_exchange_n(&sActivityFlag, 0, __ATOMIC_ACQ_REL);
}

void NitroPort_LiveSyncPollGame(void)
{
    if (!sInited || !sHasProvider) {
        return;
    }
    if (__atomic_load_n(&sSnapReq, __ATOMIC_ACQUIRE) == 1) {
        int ok = (sProvider.fill_snapshot != NULL && sProvider.fill_snapshot(&sSnapStage));
        __atomic_store_n(&sSnapReq, ok ? 2 : 3, __ATOMIC_RELEASE);
        LightEvent_Signal(&sSnapDone);
    }
    if (__atomic_load_n(&sBoxReq, __ATOMIC_ACQUIRE) == 1) {
        int ok = (sProvider.fill_box != NULL && sProvider.fill_box(sBoxReqIdx, &sBoxStage));
        __atomic_store_n(&sBoxReq, ok ? 2 : 3, __ATOMIC_RELEASE);
        LightEvent_Signal(&sSnapDone);
    }
    if (__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE) && (ls_count_clients() > 0 || sCloudWs != NULL)) {
        if (__atomic_load_n(&sPartyDirty, __ATOMIC_ACQUIRE) &&
            !__atomic_load_n(&sPartyReady, __ATOMIC_ACQUIRE) &&
            sProvider.fill_party != NULL) {
            __atomic_store_n(&sPartyDirty, 0, __ATOMIC_RELEASE);
            if (sProvider.fill_party(sPartyStage, &sPartyStageCount)) {
                __atomic_store_n(&sPartyReady, 1, __ATOMIC_RELEASE);
                LightEvent_Signal(&sWake);
            }
        }
        if (!__atomic_load_n(&sBoxEvtReady, __ATOMIC_ACQUIRE) && sProvider.fill_box != NULL) {
            uint64_t mask = __atomic_load_n(&sBoxDirtyMask, __ATOMIC_ACQUIRE);
            if (mask != 0) {
                uint8_t idx = 0;
                while (idx < NITRO_LIVESYNC_MAX_BOXES && ((mask >> idx) & 1ull) == 0) {
                    idx++;
                }
                if (idx < NITRO_LIVESYNC_MAX_BOXES) {
                    __atomic_fetch_and(&sBoxDirtyMask, ~(1ull << idx), __ATOMIC_ACQ_REL);
                    if (sProvider.fill_box(idx, &sBoxEvtStage)) {
                        __atomic_store_n(&sBoxEvtReady, 1, __ATOMIC_RELEASE);
                        LightEvent_Signal(&sWake);
                    }
                }
            }
        }
    }
}

void NitroPort_LiveSyncSuspend(int suspended)
{
    if (!sInited) {
        return;
    }
    __atomic_store_n(&sSuspended, suspended ? 1 : 0, __ATOMIC_RELEASE);
    LightEvent_Signal(&sWake);
}

void NitroPort_LiveSyncShutdown(void)
{
    if (!sInited) {
        return;
    }
    NitroPort_OtelSetNotifyFn(NULL);
    __atomic_store_n(&sQuit, 1, __ATOMIC_RELEASE);
    __atomic_store_n(&sEnabled, 0, __ATOMIC_RELEASE);
    LightEvent_Signal(&sWake);
    LightEvent_Signal(&sSnapDone);
    if (sThreadRunning && sThread != NULL) {
        threadJoin(sThread, 1500000000ULL);
        threadFree(sThread);
        sThread = NULL;
        sThreadRunning = 0;
    }
}

/* ------------------------------------------------------- Event emitters */

static void ls_push_event(const NitroLiveSyncEvent *ev)
{
    if (!sInited || !__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) {
        return;
    }
    LightLock_Lock(&sLock);
    if (sRingCount < LS_EVENT_RING) {
        sRing[(sRingHead + sRingCount) % LS_EVENT_RING] = *ev;
        sRingCount++;
    } else {
        /* Overwrite oldest event rather than stalling GameThread */
        sRing[sRingHead] = *ev;
        sRingHead = (sRingHead + 1u) % LS_EVENT_RING;
    }
    LightLock_Unlock(&sLock);
    LightEvent_Signal(&sWake);
}

void NitroPort_LiveSyncEmitSimple(uint8_t type)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = type;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitZone(uint16_t zoneId, uint16_t prevZoneId)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_ZONE_CHANGED;
    ev.u.zone.zoneId = zoneId;
    ev.u.zone.prevZoneId = prevZoneId;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitDifficulty(uint8_t difficulty)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_DIFFICULTY_CHANGED;
    ev.u.difficulty.difficulty = difficulty;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitStarter(uint8_t starter, uint16_t species, uint8_t gender)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_STARTER_CHOSEN;
    ev.u.starter.starter = starter;
    ev.u.starter.species = species;
    ev.u.starter.gender = gender;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitBadge(uint8_t region, uint8_t badge, uint8_t unovaMask, uint8_t johtoMask)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_BADGE_EARNED;
    ev.u.badge.region = region;
    ev.u.badge.badge = badge;
    ev.u.badge.unovaMask = unovaMask;
    ev.u.badge.johtoMask = johtoMask;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitFlag(uint16_t flagId, uint8_t value)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_FLAG_CHANGED;
    ev.u.flag.flagId = flagId;
    ev.u.flag.value = value ? 1u : 0u;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitWork(uint16_t workId, uint16_t oldValue, uint16_t value)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_WORK_CHANGED;
    ev.u.work.workId = workId;
    ev.u.work.oldValue = oldValue;
    ev.u.work.value = value;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitScript(uint16_t zoneId, uint16_t scriptId)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_SCRIPT_STARTED;
    ev.u.script.zoneId = zoneId;
    ev.u.script.scriptId = scriptId;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitWorldState(uint8_t season, uint8_t timeOfDay)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_WORLD_STATE_CHANGED;
    ev.u.world.season = season;
    ev.u.world.timeOfDay = timeOfDay;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitBattleStart(const NitroLiveSyncBattleInfo *info)
{
    if (!sInited || !__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE) || info == NULL) return;
    LightLock_Lock(&sLock);
    sBattleStage = *info;
    sBattleStartPending = 1;
    sBattleUpdatePending = 0;
    LightLock_Unlock(&sLock);
    LightEvent_Signal(&sWake);
}

void NitroPort_LiveSyncEmitBattleUpdate(const NitroLiveSyncBattleInfo *info)
{
    if (!sInited || !__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE) || info == NULL) return;
    LightLock_Lock(&sLock);
    sBattleStage = *info;
    if (!sBattleStartPending) {
        sBattleUpdatePending = 1;
    }
    LightLock_Unlock(&sLock);
    LightEvent_Signal(&sWake);
}

void NitroPort_LiveSyncEmitBattleEnd(uint8_t result, uint8_t kind, uint16_t trainer0, uint16_t trainer1)
{
    NitroLiveSyncEvent ev;
    if (!sInited || !__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    LightLock_Lock(&sLock);
    sBattleStartPending = 0;
    sBattleUpdatePending = 0;
    LightLock_Unlock(&sLock);
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_BATTLE_END;
    ev.u.battleEnd.result = result;
    ev.u.battleEnd.kind = kind;
    ev.u.battleEnd.trainers[0] = trainer0;
    ev.u.battleEnd.trainers[1] = trainer1;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitCatch(const NitroLiveSyncMon *mon, uint8_t newDex, uint8_t dest, uint8_t box, uint8_t slot,
                                 uint16_t zoneId)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE) || mon == NULL) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_POKEMON_CAUGHT;
    ev.u.monEvent.mon = *mon;
    ev.u.monEvent.zoneId = zoneId;
    ev.u.monEvent.newDex = newDex ? 1u : 0u;
    ev.u.monEvent.destination = dest;
    ev.u.monEvent.box = box;
    ev.u.monEvent.slot = slot;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitReceiveMon(const NitroLiveSyncMon *mon, uint8_t dest, uint8_t box, uint8_t slot,
                                      uint16_t zoneId)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE) || mon == NULL) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_POKEMON_RECEIVED;
    ev.u.monEvent.mon = *mon;
    ev.u.monEvent.zoneId = zoneId;
    ev.u.monEvent.destination = dest;
    ev.u.monEvent.box = box;
    ev.u.monEvent.slot = slot;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitEvolve(uint8_t slot, uint16_t fromSpecies, uint16_t toSpecies, uint8_t form,
                                  uint8_t gender, uint8_t shiny)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_POKEMON_EVOLVED;
    ev.u.evolve.slot = slot;
    ev.u.evolve.fromSpecies = fromSpecies;
    ev.u.evolve.toSpecies = toSpecies;
    ev.u.evolve.form = form;
    ev.u.evolve.gender = gender;
    ev.u.evolve.shiny = shiny ? 1u : 0u;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitEgg(uint8_t hatched, uint8_t slot, uint16_t species, uint8_t form, uint8_t gender,
                               uint8_t shiny, uint16_t zoneId)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = hatched ? NITRO_LS_EVT_EGG_HATCHED : NITRO_LS_EVT_EGG_RECEIVED;
    ev.u.egg.slot = slot;
    ev.u.egg.species = species;
    ev.u.egg.zoneId = zoneId;
    ev.u.egg.form = form;
    ev.u.egg.gender = gender;
    ev.u.egg.shiny = shiny ? 1u : 0u;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitDexSeen(uint16_t species, uint8_t form, uint8_t gender, uint8_t shiny)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_DEX_SEEN;
    ev.u.dexSeen.species = species;
    ev.u.dexSeen.form = form;
    ev.u.dexSeen.gender = gender;
    ev.u.dexSeen.shiny = shiny ? 1u : 0u;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitItem(uint16_t itemId, int32_t delta, uint16_t total, uint16_t zoneId)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    if (itemId == 0 || delta == 0) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = delta > 0 ? NITRO_LS_EVT_ITEM_OBTAINED : NITRO_LS_EVT_ITEM_USED;
    ev.u.item.itemId = itemId;
    ev.u.item.delta = delta;
    ev.u.item.total = total;
    ev.u.item.zoneId = zoneId;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitGrotto(uint8_t grottoId, uint32_t visitedMask)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_GROTTO_VISITED;
    ev.u.grotto.grottoId = grottoId;
    ev.u.grotto.visitedMask = visitedMask;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncEmitNpcTrade(uint8_t tradeId, uint16_t species, uint8_t form, uint8_t gender, uint8_t shiny,
                                    uint16_t zoneId)
{
    NitroLiveSyncEvent ev;
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    memset(&ev, 0, sizeof(ev));
    ev.type = NITRO_LS_EVT_NPC_TRADE_COMPLETED;
    ev.u.npcTrade.tradeId = tradeId;
    ev.u.npcTrade.species = species;
    ev.u.npcTrade.form = form;
    ev.u.npcTrade.gender = gender;
    ev.u.npcTrade.shiny = shiny ? 1u : 0u;
    ev.u.npcTrade.zoneId = zoneId;
    ls_push_event(&ev);
}

void NitroPort_LiveSyncNotifyPartyDirty(void)
{
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    __atomic_store_n(&sPartyDirty, 1, __ATOMIC_RELEASE);
}

void NitroPort_LiveSyncNotifyBoxDirty(uint8_t boxIndex)
{
    if (!__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE) || boxIndex >= NITRO_LIVESYNC_MAX_BOXES) return;
    __atomic_fetch_or(&sBoxDirtyMask, 1ull << boxIndex, __ATOMIC_ACQ_REL);
}

void NitroPort_LiveSyncUpdatePlayerPos(uint16_t zoneId, int32_t x, int32_t y, int32_t z, uint8_t facing)
{
    if (!sInited || !__atomic_load_n(&sEnabled, __ATOMIC_ACQUIRE)) return;
    LightLock_Lock(&sLock);
    sPosStage.zoneId = zoneId;
    sPosStage.x = x;
    sPosStage.y = y;
    sPosStage.z = z;
    sPosStage.facing = facing;
    sPosPending = 1;
    LightLock_Unlock(&sLock);
    if (ls_count_clients() > 0 || sCloudWs != NULL) {
        LightEvent_Signal(&sWake);
    }
}
