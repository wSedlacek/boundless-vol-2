/*
 * Online Services — Mystery Gift (Wonder Cards), Boundless-Aware GTS,
 * Wonder Trade, and Direct Room Trades over Cloudflare Worker + 3ds-mbedtls.
 *
 * Pure <stdint.h>/<stddef.h> header safe alongside both <3ds.h> and <nitro.h>.
 */
#ifndef NITRO_PORT_ONLINE_H
#define NITRO_PORT_ONLINE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define NITRO_ONLINE_BOXPKM_BYTES  136u
#define NITRO_ONLINE_PGF_BYTES     204u
#define NITRO_ONLINE_MAX_GTS_HITS  12u
#define NITRO_ONLINE_DPW_MAX_BYTES 3072u
#define NITRO_ONLINE_GDS_MAX_BYTES 16384u
#define NITRO_ONLINE_PWT_MAX_BYTES 0xE000u
#define NITRO_ONLINE_AVENUE_MAX_VISITORS 4u
#define NITRO_ONLINE_AVENUE_VISITOR_MAX  512u
#define NITRO_ONLINE_CYGNUS_BYTES        0x98u
#define NITRO_ONLINE_GAMESYNC_MAX_BYTES  0x18000u
#define NITRO_ONLINE_BW1_SAV_BYTES       0x80000u

enum {
    NITRO_ONLINE_GIFT_NONE = 0,
    NITRO_ONLINE_GIFT_POKEMON = 1,
    NITRO_ONLINE_GIFT_ITEM = 2
};

enum {
    NITRO_ONLINE_JOB_IDLE = 0,
    NITRO_ONLINE_JOB_BUSY = 1,
    NITRO_ONLINE_JOB_DONE = 2,
    NITRO_ONLINE_JOB_ERROR = 3
};

enum {
    NITRO_ONLINE_KIND_NONE = 0,
    NITRO_ONLINE_KIND_GIFT_NEXT = 1,
    NITRO_ONLINE_KIND_GTS_SEARCH = 2,
    NITRO_ONLINE_KIND_GTS_DEPOSIT = 3,
    NITRO_ONLINE_KIND_GTS_TRADE = 4,
    NITRO_ONLINE_KIND_GTS_CHECK = 5,
    NITRO_ONLINE_KIND_GTS_WITHDRAW = 6,
    NITRO_ONLINE_KIND_WONDER_SUBMIT = 7,
    NITRO_ONLINE_KIND_WONDER_POLL = 8,
    NITRO_ONLINE_KIND_DPW_GTS = 9,
    NITRO_ONLINE_KIND_GDS = 10,
    NITRO_ONLINE_KIND_PWT_PACK = 11,
    NITRO_ONLINE_KIND_AVENUE_PUBLISH = 12,
    NITRO_ONLINE_KIND_AVENUE_FETCH = 13,
    NITRO_ONLINE_KIND_DREAMRADAR_NEXT = 14,
    NITRO_ONLINE_KIND_DREAMRADAR_ACK = 15,
    NITRO_ONLINE_KIND_MEMORY_LINK = 16,
    NITRO_ONLINE_KIND_GAMESYNC_RAP = 17,
    NITRO_ONLINE_KIND_GAMESYNC_ASSET = 18
};

enum {
    NITRO_ONLINE_ACT_NONE = 0,
    NITRO_ONLINE_ACT_CLAIM_GIFT = 1,
    NITRO_ONLINE_ACT_GTS_DEPOSIT = 2,
    NITRO_ONLINE_ACT_GTS_TRADE = 3,
    NITRO_ONLINE_ACT_GTS_CHECK = 4,
    NITRO_ONLINE_ACT_GTS_WITHDRAW = 5,
    NITRO_ONLINE_ACT_WONDER_SUBMIT = 6,
    NITRO_ONLINE_ACT_WONDER_POLL = 7,
    NITRO_ONLINE_ACT_TRADE_OFFER = 8,
    NITRO_ONLINE_ACT_TRADE_ACCEPT = 9,
    NITRO_ONLINE_ACT_TRADE_CANCEL = 10
};

typedef struct NitroOnlineGift {
    uint8_t found;
    uint8_t kind; /* NITRO_ONLINE_GIFT_* */
    uint8_t form;
    uint8_t level;
    uint8_t shiny;
    uint8_t ball;
    uint8_t abilityType;
    uint8_t once;
    uint8_t hasPgf;
    uint8_t isEgg;
    uint8_t special;
    uint8_t perfectIvs;
    uint8_t language;
    uint16_t id;
    uint16_t species;
    uint16_t item;
    uint16_t ribbonMask;
    uint32_t trainerId;
    uint16_t moves[4];
    char title[40];
    char text[256];
    char otName[16];
    uint8_t pgf[NITRO_ONLINE_PGF_BYTES];
} NitroOnlineGift;

typedef struct NitroOnlineGtsEntry {
    uint32_t id;
    uint16_t species;
    uint16_t wantSpecies;
    uint8_t form;
    uint8_t level;
    uint8_t gender;
    uint8_t shiny;
    uint8_t wantMinLv;
    uint8_t wantMaxLv;
    uint8_t wantGender;
    char trainerName[20];
} NitroOnlineGtsEntry;

typedef struct NitroOnlineJobResult {
    uint8_t state; /* NITRO_ONLINE_JOB_* */
    uint8_t kind;  /* NITRO_ONLINE_KIND_* */
    uint8_t matched;
    uint8_t wasTraded;
    uint8_t hasPkm;
    uint8_t gtsCount;
    uint32_t listingId;
    uint32_t ticketId;
    int httpStatus;
    NitroOnlineGift gift;
    NitroOnlineGtsEntry gtsList[NITRO_ONLINE_MAX_GTS_HITS];
    uint8_t pkmBytes[NITRO_ONLINE_BOXPKM_BYTES];
    char partnerName[20];
    char errorMsg[48];
} NitroOnlineJobResult;

typedef struct NitroOnlineAction {
    uint8_t type; /* NITRO_ONLINE_ACT_* */
    uint8_t box;
    uint8_t slot;
    uint8_t peerId;
    uint8_t wantMinLv;
    uint8_t wantMaxLv;
    uint8_t wantGender;
    uint16_t wantSpecies;
    uint32_t listingId;
    uint32_t ticketId;
} NitroOnlineAction;

typedef struct NitroOnlineMemoryLink {
    uint8_t found;
    uint8_t gender;
    uint8_t version;       /* 20=White, 21=Black */
    uint8_t starter;       /* 0=Snivy, 1=Tepig, 2=Oshawott */
    uint8_t memoriesMask;  /* bitmask of unlocked flashbacks (0xFF = all 8) */
    uint32_t trainerId;
    char trainerName[16];
} NitroOnlineMemoryLink;

typedef struct NitroOnlineStatusSummary {
    uint8_t busy;
    uint8_t lastOk;
    uint8_t tradeState; /* 0=idle, 1=offer_sent, 2=offer_recv, 3=done */
    uint8_t tradePeerId;
    uint16_t tradeSpecies;
    uint8_t tradeLevel;
    uint8_t tradeShiny;
    uint32_t activeListingId;
    uint32_t activeWonderTicket;
    char tradePeerName[20];
    char lastMessage[64];
} NitroOnlineStatusSummary;

/* ---- Portable codec & JSON parser (online_proto.c) ---- */

size_t NitroOnline_HexEncode(const uint8_t *src, size_t len, char *out, size_t outCap);
int NitroOnline_HexDecode(const char *hex, uint8_t *out, size_t expectedBytes);
size_t NitroOnline_B64Encode(const uint8_t *src, size_t len, char *out, size_t outCap);
size_t NitroOnline_B64Decode(const char *src, size_t slen, uint8_t *out, size_t outCap);

int NitroOnline_ParseGiftNextJson(const char *json, size_t len, NitroOnlineGift *out);
int NitroOnline_ParseGtsSearchJson(const char *json, size_t len,
                                   NitroOnlineGtsEntry out[NITRO_ONLINE_MAX_GTS_HITS], uint8_t *outCount);
int NitroOnline_ParseGtsDepositJson(const char *json, size_t len, uint32_t *outListingId);
int NitroOnline_ParseGtsTradeJson(const char *json, size_t len,
                                  uint8_t outPkm[NITRO_ONLINE_BOXPKM_BYTES], char outTrader[20]);
int NitroOnline_ParseGtsCheckJson(const char *json, size_t len, int *outTraded, uint32_t *outListingId,
                                  uint8_t outPkm[NITRO_ONLINE_BOXPKM_BYTES], char outTrader[20]);
int NitroOnline_ParseGtsWithdrawJson(const char *json, size_t len, uint8_t *outWasTraded,
                                     uint8_t outPkm[NITRO_ONLINE_BOXPKM_BYTES]);
int NitroOnline_ParseWonderJson(const char *json, size_t len, uint8_t *outMatched, uint32_t *outTicketId,
                                uint8_t outPkm[NITRO_ONLINE_BOXPKM_BYTES], char outPartner[20]);

size_t NitroOnline_FormatTradeDirectJson(char *buf, size_t cap, uint16_t species, uint8_t form,
                                         uint8_t level, uint8_t shiny, const char *trainerName,
                                         const uint8_t pkm[NITRO_ONLINE_BOXPKM_BYTES]);
int NitroOnline_ParseTradeDirectJson(const char *json, size_t len, uint16_t *outSpecies, uint8_t *outForm,
                                     uint8_t *outLevel, uint8_t *outShiny, char outTrainer[20],
                                     uint8_t outPkm[NITRO_ONLINE_BOXPKM_BYTES]);
int NitroOnline_ParseDpwGtsJson(const char *json, size_t len,
                                uint8_t *outBytes, size_t outCap, size_t *outLen);
int NitroOnline_ParseB64FieldJson(const char *json, size_t len, const char *key,
                                  uint8_t *outBytes, size_t outCap, size_t *outLen);
int NitroOnline_ParsePwtPackJson(const char *json, size_t len, int *outFound,
                                 uint8_t *outBytes, size_t outCap, size_t *outLen);
int NitroOnline_ParseAvenueVisitorsJson(const char *json, size_t len,
                                        uint8_t outVisitors[NITRO_ONLINE_AVENUE_MAX_VISITORS][NITRO_ONLINE_AVENUE_VISITOR_MAX],
                                        uint16_t outLens[NITRO_ONLINE_AVENUE_MAX_VISITORS],
                                        uint8_t *outCount);
int NitroOnline_ParseDreamRadarJson(const char *json, size_t len, int *outHasData,
                                    char outBatchId[48],
                                    uint8_t outCygnus[NITRO_ONLINE_CYGNUS_BYTES]);
int NitroOnline_ParseMemoryLinkJson(const char *json, size_t len, NitroOnlineMemoryLink *out);
int NitroOnline_ParseGameSyncRapJson(const char *json, size_t len, int *outHttpStatus,
                                     uint8_t *outBytes, size_t outCap, size_t *outLen);
int NitroOnline_ParseGameSyncAssetJson(const char *json, size_t len, int *outFound,
                                       uint8_t *outBytes, size_t outCap, size_t *outLen);

/* ---- Shared 3DS relay HTTP helper (exported from linkroom_3ds.c) ---- */

int NitroPort_RelayHttpJson(const char *method, const char *pathAndQuery,
                            const char *reqBody, char *outResp, size_t outRespCap, int *outStatus);

/* ---- 3DS async Online Services runtime (online_3ds.c, stubs in host.c) ---- */

int NitroPort_OnlineStartGiftNext(const char *game, const char *skipCsv);
int NitroPort_OnlineStartGtsSearch(const char *game, uint16_t wantSpecies, const char *excludeDepositor);
int NitroPort_OnlineStartGtsDeposit(const char *game, const char *depositor, const char *trainerName,
                                    uint16_t species, uint8_t form, uint8_t level, uint8_t gender,
                                    uint8_t shiny, uint16_t wantSpecies, uint8_t wantMinLv,
                                    uint8_t wantMaxLv, uint8_t wantGender,
                                    const uint8_t pkm[NITRO_ONLINE_BOXPKM_BYTES]);
int NitroPort_OnlineStartGtsTrade(uint32_t listingId, const char *trainerName, uint16_t species,
                                  uint8_t level, uint8_t gender,
                                  const uint8_t pkm[NITRO_ONLINE_BOXPKM_BYTES]);
int NitroPort_OnlineStartGtsCheck(const char *depositor, uint32_t listingId);
int NitroPort_OnlineStartGtsWithdraw(const char *depositor, uint32_t listingId);
int NitroPort_OnlineStartWonderSubmit(const char *game, const char *trainerName, uint16_t species,
                                      uint8_t form, uint8_t level, uint8_t shiny,
                                      const uint8_t pkm[NITRO_ONLINE_BOXPKM_BYTES]);
int NitroPort_OnlineStartWonderPoll(uint32_t ticketId);

int NitroPort_OnlineStartDpwRequest(const char *game, const char *page, int32_t pid,
                                    const uint8_t *payload, size_t payloadLen);
int NitroPort_OnlinePollDpw(uint8_t *outBuf, size_t outCap, size_t *outLen);
void NitroPort_OnlineCancelDpw(void);

int NitroPort_OnlineStartGdsRequest(const char *game, uint16_t reqCode, int32_t pid,
                                    const uint8_t *payload, size_t payloadLen);
int NitroPort_OnlinePollGds(uint8_t *outBuf, size_t outCap, size_t *outLen);
void NitroPort_OnlineCancelGds(void);

int NitroPort_OnlineStartPwtDownload(const char *game);
int NitroPort_OnlinePollPwt(uint8_t *outBuf, size_t outCap, size_t *outLen, int *outFound);
void NitroPort_OnlineCancelPwt(void);

int NitroPort_OnlineStartAvenuePublish(const char *game, uint32_t trainerId, const char *name,
                                       const uint8_t *visitorBytes, size_t visitorLen);
int NitroPort_OnlineStartAvenueFetch(const char *game, uint32_t excludeTrainerId);
int NitroPort_OnlinePollAvenue(uint8_t outVisitors[NITRO_ONLINE_AVENUE_MAX_VISITORS][NITRO_ONLINE_AVENUE_VISITOR_MAX],
                               uint16_t outLens[NITRO_ONLINE_AVENUE_MAX_VISITORS],
                               uint8_t *outCount);
void NitroPort_OnlineClearAvenue(void);

int NitroPort_OnlineStartDreamRadarFetch(const char *game, uint32_t trainerId,
                                         uint32_t seed, uint32_t receivedMask);
int NitroPort_OnlinePollDreamRadar(int *outHasData, char outBatchId[48],
                                   uint8_t outCygnus[NITRO_ONLINE_CYGNUS_BYTES]);
int NitroPort_OnlineStartDreamRadarAck(const char *batchId, uint32_t trainerId);
void NitroPort_OnlineClearDreamRadar(void);
int NitroPort_OnlineLoadLocalDreamRadar(uint8_t outCygnus[NITRO_ONLINE_CYGNUS_BYTES]);

int NitroPort_OnlineStartMemoryLinkFetch(const char *game, uint32_t trainerId);
int NitroPort_OnlinePollMemoryLink(NitroOnlineMemoryLink *out);
void NitroPort_OnlineClearMemoryLink(void);
int NitroPort_OnlineLoadLocalMemoryLinkSav(uint8_t *outBuf, size_t outCap);

int NitroPort_OnlineStartGameSyncRap(const char *game, uint8_t reqType, uint32_t trainerId,
                                     const uint8_t *payload, size_t payloadLen);
int NitroPort_OnlinePollGameSyncRap(int *outHttpStatus, uint8_t *outBuf, size_t outCap, size_t *outLen);
void NitroPort_OnlineCancelGameSyncRap(void);

int NitroPort_OnlineStartGameSyncAsset(const char *game, const char *kind, const char *id);
int NitroPort_OnlinePollGameSyncAsset(int *outFound, uint8_t *outBuf, size_t outCap, size_t *outLen);
void NitroPort_OnlineCancelGameSyncAsset(void);

int NitroPort_OnlinePollJob(NitroOnlineJobResult *out);
void NitroPort_OnlineClearJob(void);

/* Action queue & status bridge between LiveSync HTTP/WS and game thread */
int NitroPort_OnlineQueueAction(const NitroOnlineAction *act);
int NitroPort_OnlineTakeAction(NitroOnlineAction *out);
void NitroPort_OnlineSetSummary(const NitroOnlineStatusSummary *summary);
void NitroPort_OnlineGetSummary(NitroOnlineStatusSummary *out);
void NitroPort_OnlineShutdown(void);

#ifdef __cplusplus
}
#endif

#endif /* NITRO_PORT_ONLINE_H */
