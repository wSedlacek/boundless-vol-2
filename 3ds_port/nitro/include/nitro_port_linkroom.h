/*
 * LinkRoom & DWC v2 — Pure-Binary WebSocket client & Shared Overworld bridge.
 *
 * Pure <stdint.h>/<stddef.h> header safe to include alongside both <3ds.h> and <nitro.h>.
 * Talks pure-binary v2 WebSocket frames (opcode 0x02, magic 0xB2) to relay/
 * (Rust Cloudflare Worker + Durable Objects, or relay/dev_relay.py).
 */
#ifndef NITRO_PORT_LINKROOM_H
#define NITRO_PORT_LINKROOM_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define NITRO_LINKROOM_PROTOCOL_VERSION 2u
#define NITRO_LINKROOM_MAX_PEERS        8u
#define NITRO_LINKROOM_CODE_MAX         16u
#define NITRO_LINKROOM_URL_MAX          128u
#define NITRO_LINKROOM_NAME_MAX         24u

/* Pure-binary v2 wire opcodes (all multi-byte fields LE, prefix [0xB2, kind]). */
#define NITRO_LR_BIN_MAGIC              0xB2u

/* Hot-path movement & tunnels */
#define NITRO_LR_BIN_POS_DELTA          0x01u /* C->S: 12..21 bytes */
#define NITRO_LR_BIN_PEER_POS_DELTA     0x02u /* S->C: 13..22 bytes */
#define NITRO_LR_BIN_WM_MP              0x03u /* C<->S: 8-byte hdr + raw MP */
#define NITRO_LR_BIN_IRC                0x04u /* C<->S: 4-byte hdr + raw IRC */
#define NITRO_LR_BIN_DIRECT             0x05u /* C<->S: 4-byte hdr + kind + payload */
#define NITRO_LR_BIN_ZONE_SNAPSHOT      0x06u /* S->C: batched zone peer catch-up */

/* Room control & metadata */
#define NITRO_LR_BIN_JOIN               0x10u /* C->S */
#define NITRO_LR_BIN_WELCOME            0x11u /* S->C: batched room state */
#define NITRO_LR_BIN_PEER_JOIN          0x12u /* S->C */
#define NITRO_LR_BIN_PEER_LEAVE         0x13u /* S->C */
#define NITRO_LR_BIN_ERROR              0x14u /* S->C */
#define NITRO_LR_BIN_LEAVE              0x15u /* C->S */
#define NITRO_LR_BIN_PING               0x16u /* C->S */
#define NITRO_LR_BIN_PONG               0x17u /* S->C */
#define NITRO_LR_BIN_PEER_META          0x18u /* C<->S: zone/model/follower meta */

/* DS Local Wireless (WM) binary control */
#define NITRO_LR_BIN_WM_BEACON          0x20u /* C<->S (cached by relay) */
#define NITRO_LR_BIN_WM_CONNECT         0x21u /* C<->S */
#define NITRO_LR_BIN_WM_CONNECT_ACK     0x22u /* C<->S */
#define NITRO_LR_BIN_WM_DISCONNECT      0x23u /* C<->S */

/* Real-Time DWC (/dwc/<bucket>) binary frames */
#define NITRO_LR_BIN_DWC_JOIN           0x30u /* C->S */
#define NITRO_LR_BIN_DWC_MATCHED        0x31u /* S->C */
#define NITRO_LR_BIN_DWC_PKT            0x32u /* C<->S */
#define NITRO_LR_BIN_DWC_PEER_LEFT      0x33u /* S->C */

/* POS_DELTA / PEER_POS_DELTA flag bits */
#define NITRO_LR_POS_FLAG_MOVING        0x01u
#define NITRO_LR_POS_FLAG_HAS_Y         0x02u
#define NITRO_LR_POS_FLAG_FOL_OFFSET    0x04u
#define NITRO_LR_POS_FLAG_FOL_MOVING    0x08u
#define NITRO_LR_POS_FLAG_FOL_JUMPY     0x10u
#define NITRO_LR_POS_FLAG_FOL_DIR_SHIFT 5u
#define NITRO_LR_POS_FLAG_FOL_DIR_MASK  0x60u
#define NITRO_LR_POS_FLAG_RECONCILE     0x80u

/* PEER_META / JOIN / PeerRecord flag bits */
#define NITRO_LR_META_FLAG_FOLLOWER     0x01u
#define NITRO_LR_META_FLAG_FOL_SHINY    0x02u
#define NITRO_LR_META_FLAG_FOL_POSE     0x04u
#define NITRO_LR_META_FLAG_FOL_MOVING   0x08u
#define NITRO_LR_META_FLAG_FOL_JUMPY    0x10u
#define NITRO_LR_META_FLAG_FOL_DIR_SHIFT 5u
#define NITRO_LR_META_FLAG_FOL_DIR_MASK  0x60u

#define NITRO_LR_BIN_POS_MAX_BYTES      28u
#define NITRO_LR_WM_INFO_MAX            112u
#define NITRO_LR_WM_SSID_MAX            24u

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
    uint8_t moving;
    uint8_t reconcile;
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

typedef struct NitroLinkRoomWmEvent {
    uint8_t kind; /* NITRO_LR_BIN_WM_BEACON / CONNECT / CONNECT_ACK / DISCONNECT */
    uint8_t fromPeer;
    uint8_t aid;
    uint8_t ok;
    uint8_t entry;
    uint8_t mac[6];
    uint16_t tgid;
    uint16_t pSize;
    uint16_t cSize;
    uint32_t ggid;
    uint8_t dataLen;
    uint8_t data[NITRO_LR_WM_INFO_MAX];
} NitroLinkRoomWmEvent;

typedef void (*NitroLinkRoomDirectCb)(void *ctx, uint8_t fromPeer, const char *kind, const char *payload);

/* ---- Portable pure-binary v2 codec (lives in linkroom_proto.c) ---- */

int NitroLinkRoom_ParseUrl(const char *url, NitroLinkRoomUrl *out);
int NitroLinkRoom_SanitizeCode(const char *raw, char out[NITRO_LINKROOM_CODE_MAX]);
size_t NitroLinkRoom_BuildClientFrame(uint8_t *out, size_t outCap, uint8_t opcode,
                                      const uint8_t *payload, size_t payloadLen, const uint8_t mask[4]);

size_t NitroLinkRoom_EncodeJoinBin(uint8_t *out, size_t outCap, const NitroLinkRoomLocalState *st);
size_t NitroLinkRoom_EncodeMetaBin(uint8_t *out, size_t outCap, const NitroLinkRoomLocalState *st);
size_t NitroLinkRoom_EncodePosDeltaBin(uint8_t *out, size_t outCap, const NitroLinkRoomLocalState *st,
                                       int includeY, int includeFollowerOffset, int reconcile);
size_t NitroLinkRoom_EncodeDirectBin(uint8_t *out, size_t outCap, uint8_t toPeer,
                                     const char *kind, const uint8_t *payload, size_t payloadLen);
size_t NitroLinkRoom_EncodeWmBeaconBin(uint8_t *out, size_t outCap, const uint8_t mac[6],
                                       uint32_t ggid, uint16_t tgid, uint16_t pSize, uint16_t cSize,
                                       uint8_t entry, const uint8_t *info, size_t infoLen);
size_t NitroLinkRoom_EncodeWmConnectBin(uint8_t *out, size_t outCap, uint8_t toPeer,
                                        const uint8_t mac[6], const uint8_t *ssid, size_t ssidLen);
size_t NitroLinkRoom_EncodeWmConnectAckBin(uint8_t *out, size_t outCap, uint8_t toPeer,
                                           uint8_t aid, uint8_t ok, uint16_t pSize, uint16_t cSize);
size_t NitroLinkRoom_EncodeWmDisconnectBin(uint8_t *out, size_t outCap, uint8_t toPeer, uint8_t aid);
size_t NitroLinkRoom_EncodeWmMpBin(uint8_t *out, size_t outCap, uint8_t toPeer, uint8_t aid,
                                   uint16_t port, uint16_t seq, const uint8_t *payload, size_t payloadLen);
size_t NitroLinkRoom_EncodeIrcBin(uint8_t *out, size_t outCap, uint8_t toPeer,
                                  const uint8_t *payload, size_t payloadLen);

size_t NitroLinkRoom_EncodeDwcJoinBin(uint8_t *out, size_t outCap, int32_t pid,
                                      const char *game, const char *name);
size_t NitroLinkRoom_EncodeDwcPktBin(uint8_t *out, size_t outCap, uint8_t toAid, uint8_t reliable,
                                     const uint8_t *payload, size_t payloadLen);
int NitroLinkRoom_DecodeDwcMatchedBin(const uint8_t *data, size_t len, uint8_t *outSelfAid,
                                      uint8_t *outPeerAid, int *outIsServer, int32_t *outPeerPid);
int NitroLinkRoom_DecodeDwcPktBin(const uint8_t *data, size_t len, uint8_t *outFromAid,
                                  uint8_t *outReliable, const uint8_t **outPayload, size_t *outPayloadLen);

int NitroLinkRoom_DecodeWmMpBin(const uint8_t *data, size_t len, uint8_t *outFromPeer, uint8_t *outAid,
                                uint16_t *outPort, uint16_t *outSeq, const uint8_t **outPayload,
                                size_t *outPayloadLen);
int NitroLinkRoom_DecodeIrcBin(const uint8_t *data, size_t len, uint8_t *outFromPeer,
                               const uint8_t **outPayload, size_t *outPayloadLen);
int NitroLinkRoom_DecodeWmEventBin(const uint8_t *data, size_t len, NitroLinkRoomWmEvent *out);

/*
 * Applies one binary server frame [0xB2, kind, ...] to `peers[]`.
 * Returns:
 *   1 = welcome (room joined; *ioPeerId and ioCode updated)
 *   2 = peer_join / peer_pos_delta / peer_meta / zone_snapshot / peer_leave
 *   3 = direct (invoked directCb if non-NULL)
 *   4 = pong
 *  -1 = error (outErr populated)
 *   0 = not a room-state frame (e.g., WM_*, IRC, or malformed)
 */
int NitroLinkRoom_DecodeServerFrame(const uint8_t *data, size_t len,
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
int NitroPort_LinkRoomSendDirect(uint8_t toPeer, const char *kind, const char *rawPayload);
void NitroPort_LinkRoomSetDirectHandler(NitroLinkRoomDirectCb cb, void *ctx);
void NitroPort_LinkRoomUpdateLocal(const NitroLinkRoomLocalState *st);
uint8_t NitroPort_LinkRoomGetPeers(NitroLinkRoomPeer out[NITRO_LINKROOM_MAX_PEERS]);
void NitroPort_LinkRoomGetStatus(NitroLinkRoomStatus *out);
int NitroPort_LinkRoomPromptCode(char outCode[NITRO_LINKROOM_CODE_MAX]);
void NitroPort_LinkRoomSuspend(int suspended);
void NitroPort_LinkRoomShutdown(void);

/* DS Local Wireless (WM) pure-binary internet tunnel over LinkRoom WebSocket. */
int NitroPort_LinkRoomIsJoined(uint8_t *outPeerId);
int NitroPort_LinkRoomSendWmBeacon(const uint8_t mac[6], uint32_t ggid, uint16_t tgid,
                                   uint16_t pSize, uint16_t cSize, uint8_t entry,
                                   const uint8_t *info, size_t infoLen);
int NitroPort_LinkRoomSendWmConnect(uint8_t toPeer, const uint8_t mac[6],
                                    const uint8_t *ssid, size_t ssidLen);
int NitroPort_LinkRoomSendWmConnectAck(uint8_t toPeer, uint8_t aid, uint8_t ok,
                                       uint16_t pSize, uint16_t cSize);
int NitroPort_LinkRoomSendWmDisconnect(uint8_t toPeer, uint8_t aid);
int NitroPort_LinkRoomPopWmEvent(NitroLinkRoomWmEvent *out);
int NitroPort_LinkRoomSendWmMp(uint8_t toPeer, uint8_t aid, uint16_t port, uint16_t seq,
                               const uint8_t *data, size_t len);
size_t NitroPort_LinkRoomPopWmMp(uint8_t *outFromPeer, uint8_t *outAid, uint16_t *outPort, uint16_t *outSeq,
                                 uint8_t *outBuf, size_t outCap);

/* DS Infrared (lib/irc) pure-binary internet tunnel over LinkRoom WebSocket. */
int NitroPort_LinkRoomSendIrcFrame(const uint8_t *data, size_t len);
size_t NitroPort_LinkRoomPopIrcFrame(uint8_t *outBuf, size_t outCap);

/* Reusable TLS WebSocket client on the configured relay (used by Cloud LiveSync Mirror & DWC). */
typedef struct NitroCloudWs NitroCloudWs;
NitroCloudWs *NitroPort_CloudWsOpen(const char *pathAndQuery);
int NitroPort_CloudWsSendText(NitroCloudWs *ws, const char *text, size_t len);
int NitroPort_CloudWsSendBinary(NitroCloudWs *ws, const uint8_t *data, size_t len);
int NitroPort_CloudWsSendPing(NitroCloudWs *ws);
int NitroPort_CloudWsRecvText(NitroCloudWs *ws, char *outBuf, size_t outCap, size_t *outLen);
int NitroPort_CloudWsRecvBinary(NitroCloudWs *ws, uint8_t *outBuf, size_t outCap, size_t *outLen);
void NitroPort_CloudWsClose(NitroCloudWs *ws);

/* Real-Time DWC Matchmaking & Wi-Fi Club binary WebSocket bridge (/dwc/<bucket>). */
int NitroPort_DwcCloudStart(const char *bucket, const char *game, const char *name, int32_t pid);
int NitroPort_DwcCloudPollMatch(uint8_t *outSelfAid, uint8_t *outPeerAid, int *outIsServer, int32_t *outPeerPid);
int NitroPort_DwcCloudSend(uint8_t toAid, int reliable, const uint8_t *data, size_t len);
size_t NitroPort_DwcCloudPop(uint8_t *outFromAid, uint8_t *outBuf, size_t outCap);
void NitroPort_DwcCloudStop(void);

#ifdef __cplusplus
}
#endif

#endif /* NITRO_PORT_LINKROOM_H */
