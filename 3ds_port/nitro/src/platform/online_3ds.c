/*
 * 3DS Async Online Services Runtime (Mystery Gift, Boundless GTS, Wonder Trade).
 *
 * Uses NitroPort_RelayHttpJson() from linkroom_3ds.c (shared 3ds-mbedtls + soc:U
 * transport) on its own Core-0 worker thread so HTTP/TLS calls never stall the DS
 * game thread. Also holds the lock-protected action/status bridge to LiveSync.
 */
#include <3ds.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <nitro_port_online.h>
#include <nitro_port_linkroom.h>

void NitroPort_Log(const char *fmt, ...) __attribute__((format(printf, 1, 2)));

#define ONLINE_STACK_SIZE (48 * 1024)
#define ONLINE_THREAD_PRIO 0x33
#define ONLINE_REQ_Q_CAP 8u
#define ONLINE_LARGE_BODY_CAP 24576u

typedef struct OnlineReq {
    uint8_t kind;
    int8_t largeSlot; /* -1 = use body[], 0..1 = use sLargeBodies[largeSlot] */
    char method[8];
    char path[256];
    char body[1280];
} OnlineReq;

static LightLock sLock;
static int sLockInit;
static LightEvent sWake;
static Thread sThread;
static int sThreadStarted;
static volatile int sQuit;

static OnlineReq sReqQ[ONLINE_REQ_Q_CAP];
static uint32_t sReqHead;
static uint32_t sReqCount;
static uint8_t sReqActive;
static NitroOnlineJobResult sResult;
static NitroOnlineAction sAction;
static NitroOnlineStatusSummary sSummary;
static char sRespBuf[147456];
static char sLargeBodies[2][ONLINE_LARGE_BODY_CAP];
static uint8_t sLargeInUse[2];
static uint8_t sDpwData[NITRO_ONLINE_DPW_MAX_BYTES];
static uint8_t sDpwTmp[NITRO_ONLINE_DPW_MAX_BYTES];
static size_t sDpwDataLen;
static uint8_t sDpwState; /* NITRO_ONLINE_JOB_* */
static uint8_t sGdsData[NITRO_ONLINE_GDS_MAX_BYTES];
static uint8_t sGdsTmp[NITRO_ONLINE_GDS_MAX_BYTES];
static char sGdsReqB64[20480];
static size_t sGdsDataLen;
static uint8_t sGdsState;
static uint8_t sPwtData[NITRO_ONLINE_PWT_MAX_BYTES];
static uint8_t sPwtTmp[NITRO_ONLINE_PWT_MAX_BYTES];
static size_t sPwtDataLen;
static int sPwtFound;
static uint8_t sPwtState;
static uint8_t sAvenueVisitors[NITRO_ONLINE_AVENUE_MAX_VISITORS][NITRO_ONLINE_AVENUE_VISITOR_MAX];
static uint8_t sAvenueTmp[NITRO_ONLINE_AVENUE_MAX_VISITORS][NITRO_ONLINE_AVENUE_VISITOR_MAX];
static uint16_t sAvenueLens[NITRO_ONLINE_AVENUE_MAX_VISITORS];
static uint16_t sAvenueTmpLens[NITRO_ONLINE_AVENUE_MAX_VISITORS];
static uint8_t sAvenueCount;
static uint8_t sAvenueTmpCount;
static uint8_t sAvenueState;
static char sAvenueReqB64[1024];
static uint8_t sDreamRadarData[NITRO_ONLINE_CYGNUS_BYTES];
static uint8_t sDreamRadarTmp[NITRO_ONLINE_CYGNUS_BYTES];
static char sDreamRadarBatchId[48];
static char sDreamRadarTmpBatchId[48];
static int sDreamRadarHasData;
static int sDreamRadarTmpHasData;
static uint8_t sDreamRadarState;
static NitroOnlineMemoryLink sMemoryLinkData;
static NitroOnlineMemoryLink sMemoryLinkTmp;
static uint8_t sMemoryLinkState;
static uint8_t sGameSyncRapData[NITRO_ONLINE_GDS_MAX_BYTES];
static uint8_t sGameSyncRapTmp[NITRO_ONLINE_GDS_MAX_BYTES];
static size_t sGameSyncRapLen;
static int sGameSyncRapHttp;
static int sGameSyncRapTmpHttp;
static uint8_t sGameSyncRapState;
static uint8_t sGameSyncAssetData[NITRO_ONLINE_GAMESYNC_MAX_BYTES];
static uint8_t sGameSyncAssetTmp[NITRO_ONLINE_GAMESYNC_MAX_BYTES];
static size_t sGameSyncAssetLen;
static int sGameSyncAssetFound;
static int sGameSyncAssetTmpFound;
static uint8_t sGameSyncAssetState;

static void ensure_lock(void)
{
    if (!sLockInit) {
        LightLock_Init(&sLock);
        LightEvent_Init(&sWake, RESET_ONESHOT);
        sLockInit = 1;
    }
}

static void clean_json_str(char *dst, size_t cap, const char *src)
{
    size_t i = 0;
    if (cap == 0) return;
    if (src != NULL) {
        while (*src != '\0' && i + 1 < cap) {
            unsigned char c = (unsigned char)*src++;
            if (c >= 0x20u && c < 0x7Fu && c != '"' && c != '\\') {
                dst[i++] = (char)c;
            }
        }
    }
    dst[i] = '\0';
}

static void online_thread_main(void *arg)
{
    (void)arg;
    while (!sQuit) {
        OnlineReq req;
        int hasReq = 0;

        LightLock_Lock(&sLock);
        if (sReqCount > 0) {
            req = sReqQ[sReqHead];
            sReqHead = (sReqHead + 1u) % ONLINE_REQ_Q_CAP;
            sReqCount--;
            sReqActive = 1;
            hasReq = 1;
        }
        LightLock_Unlock(&sLock);

        if (!hasReq) {
            LightEvent_WaitTimeout(&sWake, 50000000LL);
            continue;
        }

        {
            int status = 0;
            const char *postBody = NULL;
            if (req.largeSlot >= 0 && req.largeSlot < 2) {
                postBody = sLargeBodies[req.largeSlot][0] ? sLargeBodies[req.largeSlot] : NULL;
            } else if (req.body[0]) {
                postBody = req.body;
            }
            int r = NitroPort_RelayHttpJson(req.method, req.path, postBody,
                                            sRespBuf, sizeof(sRespBuf), &status);
            NitroOnlineJobResult res;
            memset(&res, 0, sizeof(res));
            res.kind = req.kind;
            res.httpStatus = status;

            if (r != 0 || status < 200 || status >= 300) {
                res.state = NITRO_ONLINE_JOB_ERROR;
                if (r != 0) {
                    snprintf(res.errorMsg, sizeof(res.errorMsg), "Network error");
                } else {
                    snprintf(res.errorMsg, sizeof(res.errorMsg), "HTTP %d", status);
                }
            } else {
                size_t rlen = strlen(sRespBuf);
                int pr = -1;
                switch (req.kind) {
                case NITRO_ONLINE_KIND_GIFT_NEXT:
                    pr = NitroOnline_ParseGiftNextJson(sRespBuf, rlen, &res.gift);
                    break;
                case NITRO_ONLINE_KIND_GTS_SEARCH:
                    pr = NitroOnline_ParseGtsSearchJson(sRespBuf, rlen, res.gtsList, &res.gtsCount);
                    break;
                case NITRO_ONLINE_KIND_GTS_DEPOSIT:
                    pr = NitroOnline_ParseGtsDepositJson(sRespBuf, rlen, &res.listingId);
                    break;
                case NITRO_ONLINE_KIND_GTS_TRADE:
                    pr = NitroOnline_ParseGtsTradeJson(sRespBuf, rlen, res.pkmBytes, res.partnerName);
                    if (pr == 0) res.hasPkm = 1;
                    break;
                case NITRO_ONLINE_KIND_GTS_CHECK: {
                    int traded = 0;
                    pr = NitroOnline_ParseGtsCheckJson(sRespBuf, rlen, &traded, &res.listingId,
                                                       res.pkmBytes, res.partnerName);
                    if (pr == 0 && traded) {
                        res.wasTraded = 1;
                        res.hasPkm = 1;
                    }
                    break;
                }
                case NITRO_ONLINE_KIND_GTS_WITHDRAW:
                    pr = NitroOnline_ParseGtsWithdrawJson(sRespBuf, rlen, &res.wasTraded, res.pkmBytes);
                    if (pr == 0) res.hasPkm = 1;
                    break;
                case NITRO_ONLINE_KIND_WONDER_SUBMIT:
                case NITRO_ONLINE_KIND_WONDER_POLL:
                    pr = NitroOnline_ParseWonderJson(sRespBuf, rlen, &res.matched, &res.ticketId,
                                                     res.pkmBytes, res.partnerName);
                    if (pr == 0 && res.matched) res.hasPkm = 1;
                    break;
                case NITRO_ONLINE_KIND_DPW_GTS: {
                    size_t dlen = 0;
                    pr = NitroOnline_ParseDpwGtsJson(sRespBuf, rlen, sDpwTmp, sizeof(sDpwTmp), &dlen);
                    if (pr == 0) {
                        res.listingId = (uint32_t)dlen; /* carry decoded byte count to unified lock */
                    }
                    break;
                }
                case NITRO_ONLINE_KIND_GDS: {
                    size_t glen = 0;
                    pr = NitroOnline_ParseB64FieldJson(sRespBuf, rlen, "dataB64", sGdsTmp, sizeof(sGdsTmp), &glen);
                    if (pr == 0) {
                        res.listingId = (uint32_t)glen;
                    }
                    break;
                }
                case NITRO_ONLINE_KIND_PWT_PACK: {
                    size_t plen = 0;
                    int found = 0;
                    pr = NitroOnline_ParsePwtPackJson(sRespBuf, rlen, &found, sPwtTmp, sizeof(sPwtTmp), &plen);
                    if (pr == 0) {
                        res.matched = found ? 1u : 0u;
                        res.listingId = (uint32_t)plen;
                    }
                    break;
                }
                case NITRO_ONLINE_KIND_AVENUE_PUBLISH:
                    pr = 0;
                    break;
                case NITRO_ONLINE_KIND_AVENUE_FETCH: {
                    sAvenueTmpCount = 0;
                    pr = NitroOnline_ParseAvenueVisitorsJson(sRespBuf, rlen, sAvenueTmp, sAvenueTmpLens, &sAvenueTmpCount);
                    break;
                }
                case NITRO_ONLINE_KIND_DREAMRADAR_NEXT: {
                    sDreamRadarTmpHasData = 0;
                    sDreamRadarTmpBatchId[0] = '\0';
                    pr = NitroOnline_ParseDreamRadarJson(sRespBuf, rlen, &sDreamRadarTmpHasData,
                                                         sDreamRadarTmpBatchId, sDreamRadarTmp);
                    break;
                }
                case NITRO_ONLINE_KIND_DREAMRADAR_ACK:
                    pr = 0;
                    break;
                case NITRO_ONLINE_KIND_MEMORY_LINK:
                    memset(&sMemoryLinkTmp, 0, sizeof(sMemoryLinkTmp));
                    pr = NitroOnline_ParseMemoryLinkJson(sRespBuf, rlen, &sMemoryLinkTmp);
                    break;
                case NITRO_ONLINE_KIND_GAMESYNC_RAP: {
                    size_t rplen = 0;
                    sGameSyncRapTmpHttp = 200;
                    pr = NitroOnline_ParseGameSyncRapJson(sRespBuf, rlen, &sGameSyncRapTmpHttp,
                                                          sGameSyncRapTmp, sizeof(sGameSyncRapTmp), &rplen);
                    if (pr == 0) res.listingId = (uint32_t)rplen;
                    break;
                }
                case NITRO_ONLINE_KIND_GAMESYNC_ASSET: {
                    size_t alen = 0;
                    sGameSyncAssetTmpFound = 0;
                    pr = NitroOnline_ParseGameSyncAssetJson(sRespBuf, rlen, &sGameSyncAssetTmpFound,
                                                            sGameSyncAssetTmp, sizeof(sGameSyncAssetTmp), &alen);
                    if (pr == 0) res.listingId = (uint32_t)alen;
                    break;
                }
                default:
                    pr = -1;
                    break;
                }
                if (pr == 0) {
                    res.state = NITRO_ONLINE_JOB_DONE;
                } else {
                    res.state = NITRO_ONLINE_JOB_ERROR;
                    snprintf(res.errorMsg, sizeof(res.errorMsg), "Bad server response");
                }
            }

            LightLock_Lock(&sLock);
            if (req.kind <= NITRO_ONLINE_KIND_WONDER_POLL) {
                sResult = res;
            }
            if (req.kind == NITRO_ONLINE_KIND_DPW_GTS) {
                if (res.state == NITRO_ONLINE_JOB_DONE) {
                    size_t dlen = (size_t)res.listingId;
                    if (dlen > sizeof(sDpwData)) dlen = sizeof(sDpwData);
                    memcpy(sDpwData, sDpwTmp, dlen);
                    sDpwDataLen = dlen;
                    sDpwState = NITRO_ONLINE_JOB_DONE;
                } else {
                    sDpwDataLen = 0;
                    sDpwState = NITRO_ONLINE_JOB_ERROR;
                }
            } else if (req.kind == NITRO_ONLINE_KIND_GDS) {
                if (res.state == NITRO_ONLINE_JOB_DONE) {
                    size_t glen = (size_t)res.listingId;
                    if (glen > sizeof(sGdsData)) glen = sizeof(sGdsData);
                    memcpy(sGdsData, sGdsTmp, glen);
                    sGdsDataLen = glen;
                    sGdsState = NITRO_ONLINE_JOB_DONE;
                } else {
                    sGdsDataLen = 0;
                    sGdsState = NITRO_ONLINE_JOB_ERROR;
                }
            } else if (req.kind == NITRO_ONLINE_KIND_PWT_PACK) {
                if (res.state == NITRO_ONLINE_JOB_DONE) {
                    size_t plen = (size_t)res.listingId;
                    if (plen > sizeof(sPwtData)) plen = sizeof(sPwtData);
                    if (res.matched && plen > 0) memcpy(sPwtData, sPwtTmp, plen);
                    sPwtDataLen = plen;
                    sPwtFound = res.matched ? 1 : 0;
                    sPwtState = NITRO_ONLINE_JOB_DONE;
                } else {
                    sPwtDataLen = 0;
                    sPwtFound = 0;
                    sPwtState = NITRO_ONLINE_JOB_ERROR;
                }
            } else if (req.kind == NITRO_ONLINE_KIND_AVENUE_FETCH) {
                if (res.state == NITRO_ONLINE_JOB_DONE) {
                    memcpy(sAvenueVisitors, sAvenueTmp, sizeof(sAvenueVisitors));
                    memcpy(sAvenueLens, sAvenueTmpLens, sizeof(sAvenueLens));
                    sAvenueCount = sAvenueTmpCount;
                    sAvenueState = NITRO_ONLINE_JOB_DONE;
                } else {
                    sAvenueCount = 0;
                    sAvenueState = NITRO_ONLINE_JOB_ERROR;
                }
            } else if (req.kind == NITRO_ONLINE_KIND_DREAMRADAR_NEXT) {
                if (res.state == NITRO_ONLINE_JOB_DONE) {
                    sDreamRadarHasData = sDreamRadarTmpHasData;
                    memcpy(sDreamRadarBatchId, sDreamRadarTmpBatchId, sizeof(sDreamRadarBatchId));
                    if (sDreamRadarHasData) {
                        memcpy(sDreamRadarData, sDreamRadarTmp, sizeof(sDreamRadarData));
                    }
                    sDreamRadarState = NITRO_ONLINE_JOB_DONE;
                } else {
                    sDreamRadarHasData = 0;
                    sDreamRadarBatchId[0] = '\0';
                    sDreamRadarState = NITRO_ONLINE_JOB_ERROR;
                }
            } else if (req.kind == NITRO_ONLINE_KIND_MEMORY_LINK) {
                if (res.state == NITRO_ONLINE_JOB_DONE) {
                    sMemoryLinkData = sMemoryLinkTmp;
                    sMemoryLinkState = NITRO_ONLINE_JOB_DONE;
                } else {
                    memset(&sMemoryLinkData, 0, sizeof(sMemoryLinkData));
                    sMemoryLinkState = NITRO_ONLINE_JOB_ERROR;
                }
            } else if (req.kind == NITRO_ONLINE_KIND_GAMESYNC_RAP) {
                if (res.state == NITRO_ONLINE_JOB_DONE) {
                    size_t rplen = (size_t)res.listingId;
                    if (rplen > sizeof(sGameSyncRapData)) rplen = sizeof(sGameSyncRapData);
                    if (rplen > 0) memcpy(sGameSyncRapData, sGameSyncRapTmp, rplen);
                    sGameSyncRapLen = rplen;
                    sGameSyncRapHttp = sGameSyncRapTmpHttp;
                    sGameSyncRapState = NITRO_ONLINE_JOB_DONE;
                } else {
                    sGameSyncRapLen = 0;
                    sGameSyncRapHttp = 500;
                    sGameSyncRapState = NITRO_ONLINE_JOB_ERROR;
                }
            } else if (req.kind == NITRO_ONLINE_KIND_GAMESYNC_ASSET) {
                if (res.state == NITRO_ONLINE_JOB_DONE) {
                    size_t alen = (size_t)res.listingId;
                    if (alen > sizeof(sGameSyncAssetData)) alen = sizeof(sGameSyncAssetData);
                    if (sGameSyncAssetTmpFound && alen > 0) {
                        memcpy(sGameSyncAssetData, sGameSyncAssetTmp, alen);
                    }
                    sGameSyncAssetLen = alen;
                    sGameSyncAssetFound = sGameSyncAssetTmpFound;
                    sGameSyncAssetState = NITRO_ONLINE_JOB_DONE;
                } else {
                    sGameSyncAssetLen = 0;
                    sGameSyncAssetFound = 0;
                    sGameSyncAssetState = NITRO_ONLINE_JOB_ERROR;
                }
            }
            if (req.largeSlot >= 0 && req.largeSlot < 2) {
                sLargeInUse[req.largeSlot] = 0;
            }
            sReqActive = 0;
            LightLock_Unlock(&sLock);
        }
    }
}

static int alloc_large_slot_locked(void)
{
    if (!sLargeInUse[0]) { sLargeInUse[0] = 1; return 0; }
    if (!sLargeInUse[1]) { sLargeInUse[1] = 1; return 1; }
    return -1;
}

static int start_req_slot(uint8_t kind, const char *method, const char *path,
                          const char *body, int8_t largeSlot)
{
    uint32_t tail;
    ensure_lock();
    if (!sThreadStarted) {
        sQuit = 0;
        sThread = threadCreate(online_thread_main, NULL, ONLINE_STACK_SIZE, ONLINE_THREAD_PRIO, 0, false);
        if (sThread != NULL) {
            sThreadStarted = 1;
        } else {
            return -1;
        }
    }
    LightLock_Lock(&sLock);
    if (sReqCount >= ONLINE_REQ_Q_CAP) {
        if (largeSlot >= 0 && largeSlot < 2) sLargeInUse[largeSlot] = 0;
        LightLock_Unlock(&sLock);
        return -1;
    }
    if (kind <= NITRO_ONLINE_KIND_WONDER_POLL && sResult.state == NITRO_ONLINE_JOB_BUSY) {
        if (largeSlot >= 0 && largeSlot < 2) sLargeInUse[largeSlot] = 0;
        LightLock_Unlock(&sLock);
        return -1;
    }
    tail = (sReqHead + sReqCount) % ONLINE_REQ_Q_CAP;
    memset(&sReqQ[tail], 0, sizeof(sReqQ[tail]));
    sReqQ[tail].kind = kind;
    sReqQ[tail].largeSlot = largeSlot;
    snprintf(sReqQ[tail].method, sizeof(sReqQ[tail].method), "%s", method);
    snprintf(sReqQ[tail].path, sizeof(sReqQ[tail].path), "%s", path);
    if (largeSlot < 0 && body != NULL) {
        snprintf(sReqQ[tail].body, sizeof(sReqQ[tail].body), "%s", body);
    }
    sReqCount++;
    if (kind <= NITRO_ONLINE_KIND_WONDER_POLL) {
        memset(&sResult, 0, sizeof(sResult));
        sResult.state = NITRO_ONLINE_JOB_BUSY;
        sResult.kind = kind;
    }
    LightLock_Unlock(&sLock);
    LightEvent_Signal(&sWake);
    return 0;
}

static int start_req(uint8_t kind, const char *method, const char *path, const char *body)
{
    return start_req_slot(kind, method, path, body, -1);
}

int NitroPort_OnlineStartGiftNext(const char *game, const char *skipCsv)
{
    char path[256];
    snprintf(path, sizeof(path), "/api/v1/gifts/next?game=%s&skip=%s",
             (game != NULL && game[0]) ? game : "black2",
             skipCsv != NULL ? skipCsv : "");
    return start_req(NITRO_ONLINE_KIND_GIFT_NEXT, "GET", path, NULL);
}

int NitroPort_OnlineStartGtsSearch(const char *game, uint16_t wantSpecies, const char *excludeDepositor)
{
    char path[256];
    snprintf(path, sizeof(path), "/api/v1/gts/search?game=%s&species=%u&exclude=%s&limit=12",
             (game != NULL && game[0]) ? game : "black2",
             (unsigned)wantSpecies,
             excludeDepositor != NULL ? excludeDepositor : "");
    return start_req(NITRO_ONLINE_KIND_GTS_SEARCH, "GET", path, NULL);
}

int NitroPort_OnlineStartGtsDeposit(const char *game, const char *depositor, const char *trainerName,
                                    uint16_t species, uint8_t form, uint8_t level, uint8_t gender,
                                    uint8_t shiny, uint16_t wantSpecies, uint8_t wantMinLv,
                                    uint8_t wantMaxLv, uint8_t wantGender,
                                    const uint8_t pkm[NITRO_ONLINE_BOXPKM_BYTES])
{
    char body[1024];
    char hex[NITRO_ONLINE_BOXPKM_BYTES * 2u + 1u];
    char cleanDep[32], cleanName[20];

    if (NitroOnline_HexEncode(pkm, NITRO_ONLINE_BOXPKM_BYTES, hex, sizeof(hex)) == 0) return -1;
    clean_json_str(cleanDep, sizeof(cleanDep), depositor);
    clean_json_str(cleanName, sizeof(cleanName), trainerName);
    snprintf(body, sizeof(body),
             "{\"game\":\"%s\",\"depositor\":\"%s\",\"trainerName\":\"%s\","
             "\"species\":%u,\"form\":%u,\"level\":%u,\"gender\":%u,\"shiny\":%s,"
             "\"wantSpecies\":%u,\"wantMinLv\":%u,\"wantMaxLv\":%u,\"wantGender\":%u,"
             "\"pkmHex\":\"%s\"}",
             (game != NULL && game[0]) ? game : "black2", cleanDep, cleanName,
             (unsigned)species, (unsigned)form, (unsigned)level, (unsigned)gender,
             shiny ? "true" : "false",
             (unsigned)wantSpecies, (unsigned)wantMinLv, (unsigned)wantMaxLv, (unsigned)wantGender,
             hex);
    return start_req(NITRO_ONLINE_KIND_GTS_DEPOSIT, "POST", "/api/v1/gts/deposit", body);
}

int NitroPort_OnlineStartGtsTrade(uint32_t listingId, const char *trainerName, uint16_t species,
                                  uint8_t level, uint8_t gender,
                                  const uint8_t pkm[NITRO_ONLINE_BOXPKM_BYTES])
{
    char body[1024];
    char hex[NITRO_ONLINE_BOXPKM_BYTES * 2u + 1u];
    char cleanName[20];

    if (NitroOnline_HexEncode(pkm, NITRO_ONLINE_BOXPKM_BYTES, hex, sizeof(hex)) == 0) return -1;
    clean_json_str(cleanName, sizeof(cleanName), trainerName);
    snprintf(body, sizeof(body),
             "{\"listingId\":%lu,\"trainerName\":\"%s\",\"species\":%u,\"level\":%u,\"gender\":%u,\"pkmHex\":\"%s\"}",
             (unsigned long)listingId, cleanName, (unsigned)species, (unsigned)level, (unsigned)gender, hex);
    return start_req(NITRO_ONLINE_KIND_GTS_TRADE, "POST", "/api/v1/gts/trade", body);
}

int NitroPort_OnlineStartGtsCheck(const char *depositor, uint32_t listingId)
{
    char body[160], cleanDep[32];
    clean_json_str(cleanDep, sizeof(cleanDep), depositor);
    snprintf(body, sizeof(body), "{\"depositor\":\"%s\",\"listingId\":%lu}",
             cleanDep, (unsigned long)listingId);
    return start_req(NITRO_ONLINE_KIND_GTS_CHECK, "POST", "/api/v1/gts/check", body);
}

int NitroPort_OnlineStartGtsWithdraw(const char *depositor, uint32_t listingId)
{
    char body[160], cleanDep[32];
    clean_json_str(cleanDep, sizeof(cleanDep), depositor);
    snprintf(body, sizeof(body), "{\"depositor\":\"%s\",\"listingId\":%lu}",
             cleanDep, (unsigned long)listingId);
    return start_req(NITRO_ONLINE_KIND_GTS_WITHDRAW, "POST", "/api/v1/gts/withdraw", body);
}

int NitroPort_OnlineStartWonderSubmit(const char *game, const char *trainerName, uint16_t species,
                                      uint8_t form, uint8_t level, uint8_t shiny,
                                      const uint8_t pkm[NITRO_ONLINE_BOXPKM_BYTES])
{
    char body[1024];
    char hex[NITRO_ONLINE_BOXPKM_BYTES * 2u + 1u];
    char cleanName[20];

    if (NitroOnline_HexEncode(pkm, NITRO_ONLINE_BOXPKM_BYTES, hex, sizeof(hex)) == 0) return -1;
    clean_json_str(cleanName, sizeof(cleanName), trainerName);
    snprintf(body, sizeof(body),
             "{\"game\":\"%s\",\"trainerName\":\"%s\",\"species\":%u,\"form\":%u,\"level\":%u,\"shiny\":%s,\"pkmHex\":\"%s\"}",
             (game != NULL && game[0]) ? game : "black2", cleanName,
             (unsigned)species, (unsigned)form, (unsigned)level, shiny ? "true" : "false", hex);
    return start_req(NITRO_ONLINE_KIND_WONDER_SUBMIT, "POST", "/api/v1/wondertrade/submit", body);
}

int NitroPort_OnlineStartWonderPoll(uint32_t ticketId)
{
    char path[96];
    snprintf(path, sizeof(path), "/api/v1/wondertrade/status?ticket=%lu", (unsigned long)ticketId);
    return start_req(NITRO_ONLINE_KIND_WONDER_POLL, "GET", path, NULL);
}

int NitroPort_OnlineStartDpwRequest(const char *game, const char *page, int32_t pid,
                                    const uint8_t *payload, size_t payloadLen)
{
    char cleanPage[96];
    char reqHex[1024];
    char reqBody[1280];

    if (page == NULL || page[0] == '\0') return -1;
    if (payloadLen > 480u) payloadLen = 480u;
    reqHex[0] = '\0';
    if (payload != NULL && payloadLen > 0u) {
        if (NitroOnline_HexEncode(payload, payloadLen, reqHex, sizeof(reqHex)) == 0) {
            return -1;
        }
    }
    clean_json_str(cleanPage, sizeof(cleanPage), page);
    snprintf(reqBody, sizeof(reqBody),
             "{\"game\":\"%s\",\"page\":\"%s\",\"pid\":%ld,\"payloadHex\":\"%s\"}",
             (game != NULL && game[0]) ? game : "black2", cleanPage, (long)pid, reqHex);
    ensure_lock();
    LightLock_Lock(&sLock);
    sDpwState = NITRO_ONLINE_JOB_BUSY;
    sDpwDataLen = 0;
    LightLock_Unlock(&sLock);
    if (start_req(NITRO_ONLINE_KIND_DPW_GTS, "POST", "/api/v1/dpw/gts", reqBody) != 0) {
        LightLock_Lock(&sLock);
        sDpwState = NITRO_ONLINE_JOB_ERROR;
        LightLock_Unlock(&sLock);
        return -1;
    }
    return 0;
}

int NitroPort_OnlinePollDpw(uint8_t *outBuf, size_t outCap, size_t *outLen)
{
    int st;
    if (!sLockInit) return NITRO_ONLINE_JOB_IDLE;
    LightLock_Lock(&sLock);
    st = sDpwState;
    if (st == NITRO_ONLINE_JOB_DONE && outBuf != NULL && outLen != NULL) {
        size_t n = sDpwDataLen < outCap ? sDpwDataLen : outCap;
        memcpy(outBuf, sDpwData, n);
        *outLen = n;
    }
    LightLock_Unlock(&sLock);
    return st;
}

void NitroPort_OnlineCancelDpw(void)
{
    if (!sLockInit) return;
    LightLock_Lock(&sLock);
    sDpwState = NITRO_ONLINE_JOB_IDLE;
    sDpwDataLen = 0;
    if (sResult.state != NITRO_ONLINE_JOB_BUSY) {
        sResult.state = NITRO_ONLINE_JOB_IDLE;
        sResult.kind = NITRO_ONLINE_KIND_NONE;
    }
    LightLock_Unlock(&sLock);
}

int NitroPort_OnlineStartGdsRequest(const char *game, uint16_t reqCode, int32_t pid,
                                    const uint8_t *payload, size_t payloadLen)
{
    int slot;
    ensure_lock();
    LightLock_Lock(&sLock);
    slot = alloc_large_slot_locked();
    if (slot < 0) {
        LightLock_Unlock(&sLock);
        return -1;
    }
    sGdsReqB64[0] = '\0';
    if (payload != NULL && payloadLen > 0u) {
        if (payloadLen > 14000u ||
            NitroOnline_B64Encode(payload, payloadLen, sGdsReqB64, sizeof(sGdsReqB64)) == 0) {
            sLargeInUse[slot] = 0;
            LightLock_Unlock(&sLock);
            return -1;
        }
    }
    snprintf(sLargeBodies[slot], ONLINE_LARGE_BODY_CAP,
             "{\"game\":\"%s\",\"reqCode\":%u,\"pid\":%ld,\"payloadB64\":\"%s\"}",
             (game != NULL && game[0]) ? game : "black2", (unsigned)reqCode, (long)pid, sGdsReqB64);
    sGdsState = NITRO_ONLINE_JOB_BUSY;
    sGdsDataLen = 0;
    LightLock_Unlock(&sLock);
    if (start_req_slot(NITRO_ONLINE_KIND_GDS, "POST", "/api/v1/gds", NULL, (int8_t)slot) != 0) {
        LightLock_Lock(&sLock);
        sGdsState = NITRO_ONLINE_JOB_ERROR;
        LightLock_Unlock(&sLock);
        return -1;
    }
    return 0;
}

int NitroPort_OnlinePollGds(uint8_t *outBuf, size_t outCap, size_t *outLen)
{
    int st;
    if (!sLockInit) return NITRO_ONLINE_JOB_IDLE;
    LightLock_Lock(&sLock);
    st = sGdsState;
    if (st == NITRO_ONLINE_JOB_DONE && outBuf != NULL && outLen != NULL) {
        size_t n = sGdsDataLen < outCap ? sGdsDataLen : outCap;
        memcpy(outBuf, sGdsData, n);
        *outLen = n;
    }
    LightLock_Unlock(&sLock);
    return st;
}

void NitroPort_OnlineCancelGds(void)
{
    if (!sLockInit) return;
    LightLock_Lock(&sLock);
    sGdsState = NITRO_ONLINE_JOB_IDLE;
    sGdsDataLen = 0;
    if (sResult.state != NITRO_ONLINE_JOB_BUSY) {
        sResult.state = NITRO_ONLINE_JOB_IDLE;
        sResult.kind = NITRO_ONLINE_KIND_NONE;
    }
    LightLock_Unlock(&sLock);
}

int NitroPort_OnlineStartPwtDownload(const char *game)
{
    char path[128];
    ensure_lock();
    LightLock_Lock(&sLock);
    sPwtState = NITRO_ONLINE_JOB_BUSY;
    sPwtDataLen = 0;
    sPwtFound = 0;
    LightLock_Unlock(&sLock);
    snprintf(path, sizeof(path), "/api/v1/pwt/pack?game=%s",
             (game != NULL && game[0]) ? game : "black2");
    if (start_req(NITRO_ONLINE_KIND_PWT_PACK, "GET", path, NULL) != 0) {
        LightLock_Lock(&sLock);
        sPwtState = NITRO_ONLINE_JOB_ERROR;
        LightLock_Unlock(&sLock);
        return -1;
    }
    return 0;
}

int NitroPort_OnlinePollPwt(uint8_t *outBuf, size_t outCap, size_t *outLen, int *outFound)
{
    int st;
    if (!sLockInit) return NITRO_ONLINE_JOB_IDLE;
    LightLock_Lock(&sLock);
    st = sPwtState;
    if (st == NITRO_ONLINE_JOB_DONE) {
        if (outFound != NULL) *outFound = sPwtFound;
        if (outBuf != NULL && outLen != NULL) {
            size_t n = sPwtDataLen < outCap ? sPwtDataLen : outCap;
            if (n > 0) memcpy(outBuf, sPwtData, n);
            *outLen = n;
        }
    }
    LightLock_Unlock(&sLock);
    return st;
}

void NitroPort_OnlineCancelPwt(void)
{
    if (!sLockInit) return;
    LightLock_Lock(&sLock);
    sPwtState = NITRO_ONLINE_JOB_IDLE;
    sPwtDataLen = 0;
    sPwtFound = 0;
    if (sResult.state != NITRO_ONLINE_JOB_BUSY) {
        sResult.state = NITRO_ONLINE_JOB_IDLE;
        sResult.kind = NITRO_ONLINE_KIND_NONE;
    }
    LightLock_Unlock(&sLock);
}

int NitroPort_OnlineStartAvenuePublish(const char *game, uint32_t trainerId, const char *name,
                                       const uint8_t *visitorBytes, size_t visitorLen)
{
    char cleanName[20];
    int slot;
    if (visitorBytes == NULL || visitorLen == 0u || visitorLen > NITRO_ONLINE_AVENUE_VISITOR_MAX) return -1;
    ensure_lock();
    LightLock_Lock(&sLock);
    slot = alloc_large_slot_locked();
    if (slot < 0) {
        LightLock_Unlock(&sLock);
        return -1;
    }
    if (NitroOnline_B64Encode(visitorBytes, visitorLen, sAvenueReqB64, sizeof(sAvenueReqB64)) == 0) {
        sLargeInUse[slot] = 0;
        LightLock_Unlock(&sLock);
        return -1;
    }
    clean_json_str(cleanName, sizeof(cleanName), name);
    snprintf(sLargeBodies[slot], ONLINE_LARGE_BODY_CAP,
             "{\"game\":\"%s\",\"trainerId\":%lu,\"name\":\"%s\",\"visitorB64\":\"%s\"}",
             (game != NULL && game[0]) ? game : "black2", (unsigned long)trainerId, cleanName, sAvenueReqB64);
    LightLock_Unlock(&sLock);
    return start_req_slot(NITRO_ONLINE_KIND_AVENUE_PUBLISH, "POST", "/api/v1/avenue/publish", NULL, (int8_t)slot);
}

int NitroPort_OnlineStartAvenueFetch(const char *game, uint32_t excludeTrainerId)
{
    char path[160];
    ensure_lock();
    LightLock_Lock(&sLock);
    sAvenueState = NITRO_ONLINE_JOB_BUSY;
    sAvenueCount = 0;
    LightLock_Unlock(&sLock);
    snprintf(path, sizeof(path), "/api/v1/avenue/visitors?game=%s&exclude=%lu&limit=%u",
             (game != NULL && game[0]) ? game : "black2",
             (unsigned long)excludeTrainerId, (unsigned)NITRO_ONLINE_AVENUE_MAX_VISITORS);
    if (start_req(NITRO_ONLINE_KIND_AVENUE_FETCH, "GET", path, NULL) != 0) {
        LightLock_Lock(&sLock);
        sAvenueState = NITRO_ONLINE_JOB_ERROR;
        LightLock_Unlock(&sLock);
        return -1;
    }
    return 0;
}

int NitroPort_OnlinePollAvenue(uint8_t outVisitors[NITRO_ONLINE_AVENUE_MAX_VISITORS][NITRO_ONLINE_AVENUE_VISITOR_MAX],
                               uint16_t outLens[NITRO_ONLINE_AVENUE_MAX_VISITORS],
                               uint8_t *outCount)
{
    int st;
    if (!sLockInit) return NITRO_ONLINE_JOB_IDLE;
    LightLock_Lock(&sLock);
    st = sAvenueState;
    if (st == NITRO_ONLINE_JOB_DONE && outVisitors != NULL && outLens != NULL && outCount != NULL) {
        memcpy(outVisitors, sAvenueVisitors, sizeof(sAvenueVisitors));
        memcpy(outLens, sAvenueLens, sizeof(sAvenueLens));
        *outCount = sAvenueCount;
    }
    LightLock_Unlock(&sLock);
    return st;
}

void NitroPort_OnlineClearAvenue(void)
{
    if (!sLockInit) return;
    LightLock_Lock(&sLock);
    sAvenueState = NITRO_ONLINE_JOB_IDLE;
    sAvenueCount = 0;
    if (sResult.state != NITRO_ONLINE_JOB_BUSY) {
        sResult.state = NITRO_ONLINE_JOB_IDLE;
        sResult.kind = NITRO_ONLINE_KIND_NONE;
    }
    LightLock_Unlock(&sLock);
}

int NitroPort_OnlineStartDreamRadarFetch(const char *game, uint32_t trainerId,
                                         uint32_t seed, uint32_t receivedMask)
{
    char path[192];
    ensure_lock();
    LightLock_Lock(&sLock);
    sDreamRadarState = NITRO_ONLINE_JOB_BUSY;
    sDreamRadarHasData = 0;
    sDreamRadarBatchId[0] = '\0';
    LightLock_Unlock(&sLock);
    snprintf(path, sizeof(path),
             "/api/v1/dreamradar/next?game=%s&trainerId=%lu&seed=%lu&receivedMask=%lu",
             (game != NULL && game[0]) ? game : "black2",
             (unsigned long)trainerId, (unsigned long)seed, (unsigned long)receivedMask);
    if (start_req(NITRO_ONLINE_KIND_DREAMRADAR_NEXT, "GET", path, NULL) != 0) {
        LightLock_Lock(&sLock);
        sDreamRadarState = NITRO_ONLINE_JOB_ERROR;
        LightLock_Unlock(&sLock);
        return -1;
    }
    return 0;
}

int NitroPort_OnlinePollDreamRadar(int *outHasData, char outBatchId[48],
                                   uint8_t outCygnus[NITRO_ONLINE_CYGNUS_BYTES])
{
    int st;
    if (!sLockInit) return NITRO_ONLINE_JOB_IDLE;
    LightLock_Lock(&sLock);
    st = sDreamRadarState;
    if (st == NITRO_ONLINE_JOB_DONE) {
        if (outHasData != NULL) *outHasData = sDreamRadarHasData;
        if (outBatchId != NULL) memcpy(outBatchId, sDreamRadarBatchId, 48);
        if (outCygnus != NULL && sDreamRadarHasData) {
            memcpy(outCygnus, sDreamRadarData, NITRO_ONLINE_CYGNUS_BYTES);
        }
    }
    LightLock_Unlock(&sLock);
    return st;
}

int NitroPort_OnlineStartDreamRadarAck(const char *batchId, uint32_t trainerId)
{
    char cleanId[48];
    char body[160];
    if (batchId == NULL || !batchId[0]) return -1;
    clean_json_str(cleanId, sizeof(cleanId), batchId);
    snprintf(body, sizeof(body), "{\"batchId\":\"%s\",\"trainerId\":%lu}",
             cleanId, (unsigned long)trainerId);
    return start_req(NITRO_ONLINE_KIND_DREAMRADAR_ACK, "POST", "/api/v1/dreamradar/ack", body);
}

void NitroPort_OnlineClearDreamRadar(void)
{
    if (!sLockInit) return;
    LightLock_Lock(&sLock);
    sDreamRadarState = NITRO_ONLINE_JOB_IDLE;
    sDreamRadarHasData = 0;
    sDreamRadarBatchId[0] = '\0';
    if (sResult.state != NITRO_ONLINE_JOB_BUSY) {
        sResult.state = NITRO_ONLINE_JOB_IDLE;
        sResult.kind = NITRO_ONLINE_KIND_NONE;
    }
    LightLock_Unlock(&sLock);
}

int NitroPort_OnlineLoadLocalDreamRadar(uint8_t outCygnus[NITRO_ONLINE_CYGNUS_BYTES])
{
    static const char *kPaths[] = {
        "sdmc:/3ds/pokebw-3ds/dream_radar.bin",
        "sdmc:/3ds/pokebw2/dream_radar.bin"
    };
    size_t i;
    if (outCygnus == NULL) return 0;
    for (i = 0; i < sizeof(kPaths) / sizeof(kPaths[0]); i++) {
        FILE *f = fopen(kPaths[i], "rb");
        if (f != NULL) {
            size_t n = fread(outCygnus, 1, NITRO_ONLINE_CYGNUS_BYTES, f);
            fclose(f);
            if (n == NITRO_ONLINE_CYGNUS_BYTES) {
                remove(kPaths[i]);
                return 1;
            }
        }
    }
    return 0;
}

int NitroPort_OnlineStartMemoryLinkFetch(const char *game, uint32_t trainerId)
{
    char path[160];
    ensure_lock();
    LightLock_Lock(&sLock);
    sMemoryLinkState = NITRO_ONLINE_JOB_BUSY;
    memset(&sMemoryLinkData, 0, sizeof(sMemoryLinkData));
    LightLock_Unlock(&sLock);
    snprintf(path, sizeof(path), "/api/v1/memorylink?game=%s&gsid=%lu",
             (game != NULL && game[0]) ? game : "black2", (unsigned long)trainerId);
    if (start_req(NITRO_ONLINE_KIND_MEMORY_LINK, "GET", path, NULL) != 0) {
        LightLock_Lock(&sLock);
        sMemoryLinkState = NITRO_ONLINE_JOB_ERROR;
        LightLock_Unlock(&sLock);
        return -1;
    }
    return 0;
}

int NitroPort_OnlinePollMemoryLink(NitroOnlineMemoryLink *out)
{
    int st;
    if (!sLockInit) return NITRO_ONLINE_JOB_IDLE;
    LightLock_Lock(&sLock);
    st = sMemoryLinkState;
    if (st == NITRO_ONLINE_JOB_DONE && out != NULL) {
        *out = sMemoryLinkData;
    }
    LightLock_Unlock(&sLock);
    return st;
}

void NitroPort_OnlineClearMemoryLink(void)
{
    if (!sLockInit) return;
    LightLock_Lock(&sLock);
    sMemoryLinkState = NITRO_ONLINE_JOB_IDLE;
    memset(&sMemoryLinkData, 0, sizeof(sMemoryLinkData));
    LightLock_Unlock(&sLock);
}

int NitroPort_OnlineLoadLocalMemoryLinkSav(uint8_t *outBuf, size_t outCap)
{
    static const char *kPaths[] = {
        "sdmc:/3ds/pokebw-3ds/memory_link_bw1.sav",
        "sdmc:/3ds/pokebw2/memory_link_bw1.sav"
    };
    size_t i;
    if (outBuf == NULL || outCap < NITRO_ONLINE_BW1_SAV_BYTES) return 0;
    for (i = 0; i < sizeof(kPaths) / sizeof(kPaths[0]); i++) {
        FILE *f = fopen(kPaths[i], "rb");
        if (f != NULL) {
            size_t n = fread(outBuf, 1, NITRO_ONLINE_BW1_SAV_BYTES, f);
            fclose(f);
            if (n == NITRO_ONLINE_BW1_SAV_BYTES) {
                NitroPort_Log("[online] Loaded local BW1 Memory Link save: %s", kPaths[i]);
                return 1;
            }
        }
    }
    return 0;
}

int NitroPort_OnlineStartGameSyncRap(const char *game, uint8_t reqType, uint32_t trainerId,
                                     const uint8_t *payload, size_t payloadLen)
{
    int slot;
    ensure_lock();
    LightLock_Lock(&sLock);
    slot = alloc_large_slot_locked();
    if (slot < 0) {
        LightLock_Unlock(&sLock);
        return -1;
    }
    sGdsReqB64[0] = '\0';
    if (payload != NULL && payloadLen > 0u) {
        if (payloadLen > 14000u) payloadLen = 14000u;
        if (NitroOnline_B64Encode(payload, payloadLen, sGdsReqB64, sizeof(sGdsReqB64)) == 0) {
            sLargeInUse[slot] = 0;
            LightLock_Unlock(&sLock);
            return -1;
        }
    }
    snprintf(sLargeBodies[slot], ONLINE_LARGE_BODY_CAP,
             "{\"game\":\"%s\",\"requestType\":%u,\"profileId\":%lu,\"payloadB64\":\"%s\"}",
             (game != NULL && game[0]) ? game : "black2",
             (unsigned)reqType, (unsigned long)trainerId, sGdsReqB64);
    sGameSyncRapState = NITRO_ONLINE_JOB_BUSY;
    sGameSyncRapLen = 0;
    sGameSyncRapHttp = 0;
    LightLock_Unlock(&sLock);
    if (start_req_slot(NITRO_ONLINE_KIND_GAMESYNC_RAP, "POST", "/api/v1/gamesync/rap", NULL, (int8_t)slot) != 0) {
        LightLock_Lock(&sLock);
        sGameSyncRapState = NITRO_ONLINE_JOB_ERROR;
        LightLock_Unlock(&sLock);
        return -1;
    }
    return 0;
}

int NitroPort_OnlinePollGameSyncRap(int *outHttpStatus, uint8_t *outBuf, size_t outCap, size_t *outLen)
{
    int st;
    if (!sLockInit) return NITRO_ONLINE_JOB_IDLE;
    LightLock_Lock(&sLock);
    st = sGameSyncRapState;
    if (st == NITRO_ONLINE_JOB_DONE) {
        if (outHttpStatus != NULL) *outHttpStatus = sGameSyncRapHttp;
        if (outBuf != NULL && outLen != NULL) {
            size_t n = sGameSyncRapLen < outCap ? sGameSyncRapLen : outCap;
            if (n > 0) memcpy(outBuf, sGameSyncRapData, n);
            *outLen = n;
        }
    }
    LightLock_Unlock(&sLock);
    return st;
}

void NitroPort_OnlineCancelGameSyncRap(void)
{
    if (!sLockInit) return;
    LightLock_Lock(&sLock);
    sGameSyncRapState = NITRO_ONLINE_JOB_IDLE;
    sGameSyncRapLen = 0;
    LightLock_Unlock(&sLock);
}

int NitroPort_OnlineStartGameSyncAsset(const char *game, const char *kind, const char *id)
{
    char path[224];
    char cleanKind[24], cleanId[64];
    clean_json_str(cleanKind, sizeof(cleanKind), (kind != NULL && kind[0]) ? kind : "cgear");
    clean_json_str(cleanId, sizeof(cleanId), id != NULL ? id : "");
    ensure_lock();
    LightLock_Lock(&sLock);
    sGameSyncAssetState = NITRO_ONLINE_JOB_BUSY;
    sGameSyncAssetLen = 0;
    sGameSyncAssetFound = 0;
    LightLock_Unlock(&sLock);
    snprintf(path, sizeof(path), "/api/v1/gamesync/asset?game=%s&kind=%s&id=%s",
             (game != NULL && game[0]) ? game : "black2", cleanKind, cleanId);
    if (start_req(NITRO_ONLINE_KIND_GAMESYNC_ASSET, "GET", path, NULL) != 0) {
        LightLock_Lock(&sLock);
        sGameSyncAssetState = NITRO_ONLINE_JOB_ERROR;
        LightLock_Unlock(&sLock);
        return -1;
    }
    return 0;
}

int NitroPort_OnlinePollGameSyncAsset(int *outFound, uint8_t *outBuf, size_t outCap, size_t *outLen)
{
    int st;
    if (!sLockInit) return NITRO_ONLINE_JOB_IDLE;
    LightLock_Lock(&sLock);
    st = sGameSyncAssetState;
    if (st == NITRO_ONLINE_JOB_DONE) {
        if (outFound != NULL) *outFound = sGameSyncAssetFound;
        if (outBuf != NULL && outLen != NULL) {
            size_t n = sGameSyncAssetLen < outCap ? sGameSyncAssetLen : outCap;
            if (sGameSyncAssetFound && n > 0) memcpy(outBuf, sGameSyncAssetData, n);
            *outLen = n;
        }
    }
    LightLock_Unlock(&sLock);
    return st;
}

void NitroPort_OnlineCancelGameSyncAsset(void)
{
    if (!sLockInit) return;
    LightLock_Lock(&sLock);
    sGameSyncAssetState = NITRO_ONLINE_JOB_IDLE;
    sGameSyncAssetLen = 0;
    sGameSyncAssetFound = 0;
    LightLock_Unlock(&sLock);
}

int NitroPort_OnlinePollJob(NitroOnlineJobResult *out)
{
    int state;
    if (!sLockInit) return NITRO_ONLINE_JOB_IDLE;
    LightLock_Lock(&sLock);
    state = sResult.state;
    if (out != NULL) {
        *out = sResult;
    }
    LightLock_Unlock(&sLock);
    return state;
}

void NitroPort_OnlineClearJob(void)
{
    if (!sLockInit) return;
    LightLock_Lock(&sLock);
    if (sResult.state != NITRO_ONLINE_JOB_BUSY) {
        sResult.state = NITRO_ONLINE_JOB_IDLE;
        sResult.kind = NITRO_ONLINE_KIND_NONE;
    }
    LightLock_Unlock(&sLock);
}

int NitroPort_OnlineQueueAction(const NitroOnlineAction *act)
{
    if (act == NULL) return -1;
    ensure_lock();
    LightLock_Lock(&sLock);
    if (sAction.type != NITRO_ONLINE_ACT_NONE) {
        LightLock_Unlock(&sLock);
        return -1;
    }
    sAction = *act;
    LightLock_Unlock(&sLock);
    return 0;
}

int NitroPort_OnlineTakeAction(NitroOnlineAction *out)
{
    if (out == NULL || !sLockInit) return 0;
    LightLock_Lock(&sLock);
    if (sAction.type == NITRO_ONLINE_ACT_NONE) {
        LightLock_Unlock(&sLock);
        return 0;
    }
    *out = sAction;
    memset(&sAction, 0, sizeof(sAction));
    LightLock_Unlock(&sLock);
    return 1;
}

void NitroPort_OnlineSetSummary(const NitroOnlineStatusSummary *summary)
{
    if (summary == NULL) return;
    ensure_lock();
    LightLock_Lock(&sLock);
    sSummary = *summary;
    LightLock_Unlock(&sLock);
}

void NitroPort_OnlineGetSummary(NitroOnlineStatusSummary *out)
{
    if (out == NULL) return;
    memset(out, 0, sizeof(*out));
    if (!sLockInit) return;
    LightLock_Lock(&sLock);
    *out = sSummary;
    LightLock_Unlock(&sLock);
}

void NitroPort_OnlineShutdown(void)
{
    sQuit = 1;
    if (sLockInit) {
        LightEvent_Signal(&sWake);
    }
    if (sThreadStarted && sThread != NULL) {
        threadJoin(sThread, 2000000000ULL);
        threadFree(sThread);
        sThread = NULL;
        sThreadStarted = 0;
    }
    if (sLockInit) {
        LightLock_Lock(&sLock);
        sReqHead = sReqCount = 0;
        sReqActive = 0;
        sLargeInUse[0] = sLargeInUse[1] = 0;
        LightLock_Unlock(&sLock);
    }
}
