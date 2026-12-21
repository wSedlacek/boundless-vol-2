/*
 * LinkRoom — Internet Room Relay WebSocket client & Shared Overworld bridge.
 *
 * Pure <stdint.h>/<stddef.h> header safe to include alongside both <3ds.h> and <nitro.h>.
 * Talks v1 JSON-over-WebSocket to relay/ (Rust Cloudflare Worker + Durable Objects,
 * or relay/dev_relay.py for local/LAN testing).
 */
#ifndef NITRO_PORT_LINKROOM_H
#define NITRO_PORT_LINKROOM_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define NITRO_LINKROOM_PROTOCOL_VERSION 1u
#define NITRO_LINKROOM_MAX_PEERS        8u
#define NITRO_LINKROOM_CODE_MAX         16u
#define NITRO_LINKROOM_URL_MAX          128u
#define NITRO_LINKROOM_NAME_MAX         24u

enum {
    NITRO_LINKROOM_OFF = 0,
    NITRO_LINKROOM_HOSTING = 1,
    NITRO_LINKROOM_CONNECTING = 2,
    NITRO_LINKROOM_JOINED = 3,
    NITRO_LINKROOM_ERROR = 4
};

typedef struct NitroLinkRoomUrl {
    uint8_t isTls;
    uint16_t port;
    char host[96];
    char basePath[64];
} NitroLinkRoomUrl;

typedef struct NitroLinkRoomLocalState {
    uint8_t valid;
    uint8_t gender;
    uint8_t dir;
    uint8_t hasFollower;
    uint8_t followerForm;
    uint8_t followerShiny;
    uint8_t followerHasPose;
    uint8_t followerDir;
    uint8_t followerMoving;
    uint16_t modelId;
    uint16_t zoneId;
    uint16_t drawStatus;
    uint16_t followerSpecies;
    int32_t x;
    int32_t y;
    int32_t z;
    int32_t followerX;
    int32_t followerY;
    int32_t followerZ;
    int32_t followerJumpY;
    uint32_t tsMs;
    char game[20];
    char name[NITRO_LINKROOM_NAME_MAX];
} NitroLinkRoomLocalState;

typedef struct NitroLinkRoomPeer {
    uint8_t active;
    uint8_t id;
    uint8_t gender;
    uint8_t dir;
    uint8_t hasFollower;
    uint8_t followerForm;
    uint8_t followerShiny;
    uint8_t followerHasPose;
    uint8_t followerDir;
    uint8_t followerMoving;
    uint16_t modelId;
    uint16_t zoneId;
    uint16_t drawStatus;
    uint16_t followerSpecies;
    int32_t x;
    int32_t y;
    int32_t z;
    int32_t followerX;
    int32_t followerY;
    int32_t followerZ;
    int32_t followerJumpY;
    uint32_t tsMs;
    uint32_t updateSeq;
    char name[NITRO_LINKROOM_NAME_MAX];
} NitroLinkRoomPeer;

typedef struct NitroLinkRoomStatus {
    uint8_t state;
    uint8_t peerId;
    uint8_t peerCount;
    char code[NITRO_LINKROOM_CODE_MAX];
    char relayUrl[NITRO_LINKROOM_URL_MAX];
    char errorMsg[48];
    char peerNames[NITRO_LINKROOM_MAX_PEERS][NITRO_LINKROOM_NAME_MAX];
} NitroLinkRoomStatus;

typedef void (*NitroLinkRoomDirectCb)(void *ctx, uint8_t fromPeer, const char *kind, const char *payloadJson);

/* ---- Portable protocol helpers (lives in linkroom_proto.c) ---- */

int NitroLinkRoom_ParseUrl(const char *url, NitroLinkRoomUrl *out);
int NitroLinkRoom_SanitizeCode(const char *raw, char out[NITRO_LINKROOM_CODE_MAX]);
size_t NitroLinkRoom_FormatJoinJson(char *buf, size_t cap, const NitroLinkRoomLocalState *st);
size_t NitroLinkRoom_FormatPosJson(char *buf, size_t cap, const NitroLinkRoomLocalState *st);
size_t NitroLinkRoom_FormatDirectJson(char *buf, size_t cap, uint8_t toPeer, const char *kind,
                                      const char *rawPayloadJson);
size_t NitroLinkRoom_BuildClientFrame(uint8_t *out, size_t outCap, uint8_t opcode,
                                      const uint8_t *payload, size_t payloadLen, const uint8_t mask[4]);
int NitroLinkRoom_ParseRoomCreateJson(const char *json, size_t len, char outCode[NITRO_LINKROOM_CODE_MAX]);

/*
 * Applies one server message JSON to `peers[]`.
 * Returns:
 *   1 = welcome (room joined; *ioPeerId and ioCode updated)
 *   2 = peer_join / peer_pos / peer_leave
 *   3 = direct (invoked directCb if non-NULL)
 *   4 = pong
 *  -1 = error (outErr populated)
 *   0 = ignored / unrecognized
 */
int NitroLinkRoom_ParseServerMessage(const char *json, size_t len,
                                     NitroLinkRoomPeer peers[NITRO_LINKROOM_MAX_PEERS],
                                     uint8_t *ioPeerId, char ioCode[NITRO_LINKROOM_CODE_MAX],
                                     char outErr[48], NitroLinkRoomDirectCb directCb, void *directCtx);

/* ---- Platform runtime API (linkroom_3ds.c on 3DS, stubs in host.c) ---- */

void NitroPort_LinkRoomSetRelayUrl(const char *url);
const char *NitroPort_LinkRoomGetRelayUrl(void);
static inline int NitroPort_LinkRoomHasRelayUrl(void) {
    const char *u = NitroPort_LinkRoomGetRelayUrl();
    return (u != NULL && u[0] != '\0') ? 1 : 0;
}
void NitroPort_LinkRoomHost(void);
void NitroPort_LinkRoomJoin(const char *code);
void NitroPort_LinkRoomLeave(void);
int NitroPort_LinkRoomSendDirect(uint8_t toPeer, const char *kind, const char *rawPayloadJson);
void NitroPort_LinkRoomSetDirectHandler(NitroLinkRoomDirectCb cb, void *ctx);
void NitroPort_LinkRoomUpdateLocal(const NitroLinkRoomLocalState *st);
uint8_t NitroPort_LinkRoomGetPeers(NitroLinkRoomPeer out[NITRO_LINKROOM_MAX_PEERS]);
void NitroPort_LinkRoomGetStatus(NitroLinkRoomStatus *out);
int NitroPort_LinkRoomPromptCode(char outCode[NITRO_LINKROOM_CODE_MAX]);
void NitroPort_LinkRoomSuspend(int suspended);
void NitroPort_LinkRoomShutdown(void);

/* DS Local Wireless (WM) internet tunnel over the active LinkRoom WebSocket. */
int NitroPort_LinkRoomIsJoined(uint8_t *outPeerId);
int NitroPort_LinkRoomSendWmJson(const char *json, size_t len);
size_t NitroPort_LinkRoomPopWmJson(char *outBuf, size_t outCap);

/* DS Infrared (lib/irc) internet tunnel over the active LinkRoom WebSocket. */
int NitroPort_LinkRoomSendIrcFrame(const uint8_t *data, size_t len);
size_t NitroPort_LinkRoomPopIrcFrame(uint8_t *outBuf, size_t outCap);

/* Reusable TLS WebSocket client on the configured relay (used by Cloud LiveSync Mirror & DWC). */
typedef struct NitroCloudWs NitroCloudWs;
NitroCloudWs *NitroPort_CloudWsOpen(const char *pathAndQuery);
int NitroPort_CloudWsSendText(NitroCloudWs *ws, const char *text, size_t len);
int NitroPort_CloudWsSendPing(NitroCloudWs *ws);
int NitroPort_CloudWsRecvText(NitroCloudWs *ws, char *outBuf, size_t outCap, size_t *outLen);
void NitroPort_CloudWsClose(NitroCloudWs *ws);

/* Real-Time DWC Matchmaking & Wi-Fi Club WebSocket bridge (/dwc/<bucket>). */
int NitroPort_DwcCloudStart(const char *bucket, const char *game, const char *name, int32_t pid);
int NitroPort_DwcCloudPollMatch(uint8_t *outSelfAid, uint8_t *outPeerAid, int *outIsServer, int32_t *outPeerPid);
int NitroPort_DwcCloudSend(uint8_t toAid, int reliable, const uint8_t *data, size_t len);
size_t NitroPort_DwcCloudPop(uint8_t *outFromAid, uint8_t *outBuf, size_t outCap);
void NitroPort_DwcCloudStop(void);

#ifdef __cplusplus
}
#endif

#endif /* NITRO_PORT_LINKROOM_H */
