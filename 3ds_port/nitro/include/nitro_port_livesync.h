#ifndef NITRO_PORT_LIVESYNC_H
#define NITRO_PORT_LIVESYNC_H

/*
 * Native 3DS C-Gear LiveSync interface (HTTP + RFC 6455 WebSocket + mDNS).
 *
 * Uses only standard integer/size types so both libctru (3ds.h) platform code
 * and NitroSDK / pokebw2 game code can include this header without conflicts.
 */

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define NITRO_LIVESYNC_PROTOCOL_VERSION 4
#define NITRO_LS_BIN_MAGIC_0            0xB2u
#define NITRO_LS_BIN_MAGIC_1            0x4Cu /* 'L' */
#define NITRO_LS_BIN_VERSION            4u
#define NITRO_LS_BIN_HDR_SIZE           12u /* magic0, magic1, msgType, ver, u32 seq, u32 sessionId */

enum {
    NITRO_LS_BIN_HELLO         = 1u,
    NITRO_LS_BIN_SNAPSHOT      = 2u,
    NITRO_LS_BIN_PLAYER_POS    = 3u,
    NITRO_LS_BIN_PARTY         = 4u,
    NITRO_LS_BIN_BOX_DATA      = 5u,
    NITRO_LS_BIN_BOX_CHANGED   = 6u,
    NITRO_LS_BIN_BATTLE_START  = 7u,
    NITRO_LS_BIN_BATTLE_UPDATE = 8u,
    NITRO_LS_BIN_EVENT         = 9u
};
#define NITRO_LIVESYNC_DEFAULT_PORT     8765
#define NITRO_LIVESYNC_MAX_PARTY        6
#define NITRO_LIVESYNC_MAX_BOXES        40
#define NITRO_LIVESYNC_BOX_SLOTS        30
#define NITRO_LIVESYNC_MAX_BAG_ITEMS    512
#define NITRO_LIVESYNC_MAX_EXT_FORMS    192
#define NITRO_LIVESYNC_MAX_OWNED_SHINY  256
#define NITRO_LIVESYNC_MAX_OWNED_FORMS  384
#define NITRO_LIVESYNC_MAX_PC_HELD      256
#define NITRO_LIVESYNC_MAX_BATTLE_ALLY  9
#define NITRO_LIVESYNC_MAX_BATTLE_SIDE  6
#define NITRO_LIVESYNC_MAX_BATTLE_OPPS  NITRO_LIVESYNC_MAX_BATTLE_SIDE
#define NITRO_LIVESYNC_QR_MAX_SIZE      33 /* QR Versions 1..4 (21..33 modules) */

enum {
    NITRO_LIVESYNC_OFF = 0,
    NITRO_LIVESYNC_WAITING_WIFI = 1,
    NITRO_LIVESYNC_LISTENING = 2,
    NITRO_LIVESYNC_CONNECTED = 3,
    NITRO_LIVESYNC_ERROR = 4
};

enum {
    NITRO_LS_EVT_NONE = 0,
    NITRO_LS_EVT_SAVE_LOADED,
    NITRO_LS_EVT_NEW_GAME,
    NITRO_LS_EVT_GAME_SAVED,
    NITRO_LS_EVT_ZONE_CHANGED,
    NITRO_LS_EVT_DIFFICULTY_CHANGED,
    NITRO_LS_EVT_STARTER_CHOSEN,
    NITRO_LS_EVT_BADGE_EARNED,
    NITRO_LS_EVT_FLAG_CHANGED,
    NITRO_LS_EVT_WORK_CHANGED,
    NITRO_LS_EVT_SCRIPT_STARTED,
    NITRO_LS_EVT_WORLD_STATE_CHANGED,
    NITRO_LS_EVT_BATTLE_START,
    NITRO_LS_EVT_BATTLE_END,
    NITRO_LS_EVT_POKEMON_CAUGHT,
    NITRO_LS_EVT_POKEMON_RECEIVED,
    NITRO_LS_EVT_POKEMON_EVOLVED,
    NITRO_LS_EVT_EGG_RECEIVED,
    NITRO_LS_EVT_EGG_HATCHED,
    NITRO_LS_EVT_DEX_SEEN,
    NITRO_LS_EVT_ITEM_OBTAINED,
    NITRO_LS_EVT_ITEM_USED,
    NITRO_LS_EVT_GROTTO_VISITED,
    NITRO_LS_EVT_NPC_TRADE_COMPLETED
};

enum {
    NITRO_LS_BADGE_UNOVA = 0,
    NITRO_LS_BADGE_JOHTO = 1,
    NITRO_LS_BADGE_LEAGUE = 2
};

enum {
    NITRO_LS_BATTLE_WILD = 0,
    NITRO_LS_BATTLE_TRAINER = 1
};

enum {
    NITRO_LS_STYLE_SINGLE = 0,
    NITRO_LS_STYLE_DOUBLE = 1,
    NITRO_LS_STYLE_TRIPLE = 2,
    NITRO_LS_STYLE_ROTATION = 3
};

enum {
    NITRO_LS_RESULT_WIN = 0,
    NITRO_LS_RESULT_LOSE = 1,
    NITRO_LS_RESULT_FLEE = 2,
    NITRO_LS_RESULT_CAPTURE = 3,
    NITRO_LS_RESULT_DRAW = 4
};

enum {
    NITRO_LS_DEST_PARTY = 0,
    NITRO_LS_DEST_BOX = 1
};

enum {
    NITRO_LS_STATUS_NONE = 0,
    NITRO_LS_STATUS_PAR = 1,
    NITRO_LS_STATUS_SLP = 2,
    NITRO_LS_STATUS_FRZ = 3,
    NITRO_LS_STATUS_BRN = 4,
    NITRO_LS_STATUS_PSN = 5,
    NITRO_LS_STATUS_TOX = 6
};

enum {
    NITRO_LS_BMON_EGG            = 1u << 0,
    NITRO_LS_BMON_HIDDEN_ABILITY = 1u << 1,
    NITRO_LS_BMON_TRANSFORMED    = 1u << 2,
    NITRO_LS_BMON_ILLUSION       = 1u << 3,
    NITRO_LS_BMON_APPEARED       = 1u << 4,
    NITRO_LS_BMON_SUBSTITUTE     = 1u << 5,
    NITRO_LS_BMON_PARTNER        = 1u << 6,
    NITRO_LS_BMON_NICKNAMED      = 1u << 7
};

/* Active battle field condition bitmask (v3+) */
enum {
    NITRO_LS_FIELD_TRICK_ROOM  = 1u << 0,
    NITRO_LS_FIELD_GRAVITY     = 1u << 1,
    NITRO_LS_FIELD_WONDER_ROOM = 1u << 2,
    NITRO_LS_FIELD_MAGIC_ROOM  = 1u << 3,
    NITRO_LS_FIELD_WAITING_CMD = 1u << 4
};

/* LiveSync v3 capability bitmask — every bit maps 1-to-1 to endpoints/RPCs */
enum {
    /* Core read-only telemetry (Release LiveSync & Debug Testbed) */
    NITRO_LS_CAP_SNAPSHOT      = 1u << 0,
    NITRO_LS_CAP_EVENTS        = 1u << 1,
    NITRO_LS_CAP_LOCATION      = 1u << 2,
    NITRO_LS_CAP_BATTLE_LIVE   = 1u << 3,
    NITRO_LS_CAP_BATTLE_FIELD  = 1u << 4,
    NITRO_LS_CAPS_TELEMETRY    = (1u << 5) - 1u,

    /* Companion services (Release LiveSync server only) */
    NITRO_LS_CAP_BOXES           = 1u << 5,
    NITRO_LS_CAP_SAVE_EXPORT     = 1u << 6,
    NITRO_LS_CAP_OTEL            = 1u << 7,
    NITRO_LS_CAP_LINKROOM        = 1u << 8,
    NITRO_LS_CAP_TIME_SYNC       = 1u << 9,
    NITRO_LS_CAP_PLAYER_POSITION = 1u << 10, /* ~12.5 Hz live player_position stream + snapshot.playerPos */
    NITRO_LS_CAP_BOUNDLESS_EXT   = 1u << 11, /* dynamic: 40 boxes / Boundless ext save */
    NITRO_LS_CAP_LAN_TLS         = 1u << 12, /* dynamic: Direct LAN TLS ready */
    NITRO_LS_CAPS_COMPANION      = (NITRO_LS_CAP_BOXES | NITRO_LS_CAP_SAVE_EXPORT |
                                    NITRO_LS_CAP_OTEL | NITRO_LS_CAP_LINKROOM |
                                    NITRO_LS_CAP_TIME_SYNC | NITRO_LS_CAP_PLAYER_POSITION),
    NITRO_LS_CAPS_BASE           = (NITRO_LS_CAPS_TELEMETRY | NITRO_LS_CAPS_COMPANION)
};

#if defined(PORT_DEBUG) && PORT_DEBUG
/* Debug-only testbed capability bits — never defined or emitted in release builds */
enum {
    NITRO_LS_CAP_RPC            = 1u << 16,
    NITRO_LS_CAP_INPUT          = 1u << 17,
    NITRO_LS_CAP_FRAME_CONTROL  = 1u << 18,
    NITRO_LS_CAP_CLOCK_OVERRIDE = 1u << 19,
    NITRO_LS_CAP_RNG_CONTROL    = 1u << 20,
    NITRO_LS_CAP_STATE_MUTATE   = 1u << 21,
    NITRO_LS_CAP_WORLD_CONTROL  = 1u << 22,
    NITRO_LS_CAP_MOCK_BATTLE    = 1u << 23,
    NITRO_LS_CAP_SCREENSHOT     = 1u << 24,
    NITRO_LS_CAP_ANIM_CAPTURE   = 1u << 25,
    NITRO_LS_CAPS_DEBUG_ALL     = (0x3FFu << 16),
    NITRO_LS_CAPS_TESTBED_3DS   = (NITRO_LS_CAPS_TELEMETRY | NITRO_LS_CAPS_DEBUG_ALL)
};
#endif

typedef struct NitroLiveSyncStatus {
    uint8_t state;
    uint8_t clientCount;
    uint16_t port;
    uint32_t ip; /* Host-order IPv4 (0 if offline) */
    uint32_t eventsSent;
    char hostname[40];
    char url[64];
    char mdnsUrl[64];
    uint8_t tlsReady;
    char tlsHostname[64];
    char wssUrl[96];
} NitroLiveSyncStatus;

typedef struct NitroLiveSyncMon {
    uint16_t species;
    uint16_t heldItem;
    uint16_t ability;
    uint16_t hp;
    uint16_t maxHp;
    uint16_t moves[4];
    uint16_t metLocation;
    uint32_t exp;
    uint32_t pid;
    uint8_t slot;
    uint8_t form;
    uint8_t gender; /* 0=male, 1=female, 2=genderless */
    uint8_t level;
    uint8_t shiny;
    uint8_t egg;
    uint16_t companionSteps;
    uint8_t markings;
    uint8_t fateful;
    uint8_t hiddenAbility;
    uint8_t status; /* NITRO_LS_STATUS_* */
    uint8_t friendship;
    uint8_t pokerus;
    uint8_t ball;
    uint8_t nature;
    uint8_t ivs[6]; /* HP, Atk, Def, SpA, SpD, Spe */
    uint8_t evs[6]; /* HP, Atk, Def, SpA, SpD, Spe */
    uint8_t pp[4];
    char nickname[28];
    char otName[24];
} NitroLiveSyncMon;

typedef struct NitroLiveSyncBattleMon {
    uint16_t species;
    uint16_t heldItem;
    uint16_t ability;
    uint16_t hp;
    uint16_t maxHp;
    uint16_t stats[5];     /* Atk, Def, SpA, SpD, Spe (live battle stats) */
    uint16_t moves[4];     /* Live moves */
    uint16_t metLocation;
    uint32_t exp;
    uint32_t pid;
    uint8_t slot;          /* Stable team slot 0..5 */
    int8_t activeSlot;     /* 0..2 if on field on this side, -1 if benched */
    uint8_t form;
    uint8_t gender;        /* 0=male, 1=female, 2=genderless */
    uint8_t level;
    uint8_t shiny;
    uint8_t flags;         /* NITRO_LS_BMON_* bitmask */
    uint8_t status;        /* NITRO_LS_STATUS_* */
    uint8_t types[2];      /* Live type1, type2 (0xFF if unset) */
    uint8_t ball;
    uint8_t nature;
    uint8_t friendship;
    uint8_t pokerus;
    int8_t stages[7];      /* Stat stage deltas -6..+6: Atk, Def, SpA, SpD, Spe, Acc, Eva */
    uint8_t ivs[6];        /* HP, Atk, Def, SpA, SpD, Spe */
    uint8_t evs[6];        /* HP, Atk, Def, SpA, SpD, Spe */
    uint8_t pp[4];
    uint8_t maxPp[4];
    char nickname[28];
    char otName[24];
} NitroLiveSyncBattleMon;

typedef struct NitroLiveSyncBattleInfo {
    uint8_t kind;  /* NITRO_LS_BATTLE_* */
    uint8_t style; /* NITRO_LS_STYLE_* */
    uint8_t allyCount;
    uint8_t foeCount;
    uint8_t result; /* NITRO_LS_RESULT_* (for battle_end) */
    uint8_t weather;       /* 0=none, 1=sun, 2=rain, 3=hail, 4=sandstorm (v3+) */
    uint8_t weatherTurns;  /* remaining weather turns (v3+) */
    uint8_t fieldFlags;    /* NITRO_LS_FIELD_* bitmask (v3+) */
    uint16_t zoneId;
    uint16_t turn;
    uint16_t trainers[2];
    uint32_t fieldState; /* bit 24 valid, terrain + two 10-bit side masks */
    NitroLiveSyncBattleMon ally[NITRO_LIVESYNC_MAX_BATTLE_ALLY];
    NitroLiveSyncBattleMon foe[NITRO_LIVESYNC_MAX_BATTLE_SIDE];
} NitroLiveSyncBattleInfo;

typedef struct NitroLiveSyncExtForm {
    uint16_t species;
    uint32_t normalMask;
    uint32_t shinyMask;
} NitroLiveSyncExtForm;

typedef struct NitroLiveSyncOwnedShiny {
    uint16_t species;
    uint8_t form;
    uint8_t gender; /* 0=male, 1=female, 2=genderless */
    uint8_t box; /* 0 = party, 1..40 = PC box */
    uint8_t slot;
} NitroLiveSyncOwnedShiny;

typedef struct NitroLiveSyncOwnedForm {
    uint16_t species;
    uint8_t form;
    uint8_t shiny;
} NitroLiveSyncOwnedForm;

typedef struct NitroLiveSyncBagEntry {
    uint16_t id;
    uint16_t count;
} NitroLiveSyncBagEntry;

typedef struct NitroLiveSyncPlayerPos {
    uint16_t zoneId;
    int32_t x;      /* World fx32 (worldX = x / 4096.0, tileX = x >> 16) */
    int32_t y;      /* World fx32 (worldY = y / 4096.0) */
    int32_t z;      /* World fx32 (worldZ = z / 4096.0, tileZ = z >> 16) */
    uint8_t facing; /* 0=N/up, 1=S/down, 2=W/left, 3=E/right */
} NitroLiveSyncPlayerPos;

typedef struct NitroLiveSyncSnapshot {
    uint8_t inGame;
    char game[20]; /* "black2", "white2", "boundless-b2" */

    /* Trainer & metadata */
    char trainerName[24];
    uint16_t tid;
    uint16_t sid;
    uint8_t gender;
    uint32_t playSeconds;
    uint32_t money;     /* trainer cash (v3+) */
    uint8_t difficulty; /* 0=easy, 1=normal, 2=challenge */
    int8_t starter;     /* -1=none, 0=snivy, 1=tepig, 2=oshawott */
    uint8_t levelCap;   /* active Boundless level cap, 0 if none (v3+) */
    uint8_t nuzlocke;   /* 1 if Nuzlocke active (v3+) */
    uint16_t zoneId;
    uint8_t hasPlayerPos;
    NitroLiveSyncPlayerPos playerPos;
    uint8_t season;
    uint8_t timeOfDay;
    uint8_t hasLocation;   /* 1 if overworld tile coordinates valid (v3+) */
    uint8_t facing;        /* 0=up, 1=down, 2=left, 3=right (v3+) */
    uint8_t fieldWeather;  /* overworld weather ID (v3+) */
    int16_t gridX;
    int16_t gridY;
    int16_t gridZ;

    /* Badges & leagues */
    uint8_t unovaBadgeMask;
    uint8_t johtoBadgeMask;
    uint8_t hasTower, towerBlack, towerWhite, towerRunning, towerFloor, towerRoom;
    uint32_t towerFlags[5];
    uint8_t firstLeague;
    uint8_t johtoLeague;

    /* Party */
    uint8_t partyCount;
    NitroLiveSyncMon party[NITRO_LIVESYNC_MAX_PARTY];

    /* Vanilla Pokédex bitmaps */
    uint8_t hasVanillaDex;
    uint8_t vanillaCaught[84];
    uint8_t vanillaSeen[4][84]; /* male, female, shinyMale, shinyFemale */
    uint8_t vanillaSeenForms[2][11]; /* normal, shiny */

    /* Extended Pokédex (Boundless Black 2) */
    uint8_t hasExtDex;
    uint16_t extDexBytes;
    uint8_t extCaught[154];
    uint8_t extSeen[4][154];
    uint16_t extFormCount;
    NitroLiveSyncExtForm extForms[NITRO_LIVESYNC_MAX_EXT_FORMS];

    /* Bag & extra TMs */
    uint16_t bagCount;
    NitroLiveSyncBagEntry bag[NITRO_LIVESYNC_MAX_BAG_ITEMS];
    uint8_t extraTmLen;
    uint8_t extraTm[64];

    /* Event flags */
    uint16_t stdFlagsLen;
    uint8_t stdFlags[384];
    uint16_t extFlagsLen;
    uint8_t extFlags[128];
    uint16_t rgnFlagsLen;
    uint8_t rgnFlags[384];
    uint16_t rgnExtraFlagsLen;
    uint8_t rgnExtraFlags[64];

    /* Event works */
    uint16_t stdWorksCount;
    uint16_t stdWorks[431];
    uint16_t extWorksCount;
    uint16_t extWorks[128];
    uint16_t rgnWorksCount;
    uint16_t rgnWorks[256];
    uint16_t highWorksCount;
    uint16_t highWorks[64];

    /* PC boxes metadata */
    uint8_t boxesTotal;
    uint8_t boxesUnlocked;
    uint8_t boxOccupiedCounts[NITRO_LIVESYNC_MAX_BOXES];
    uint8_t boxWallpapers[NITRO_LIVESYNC_MAX_BOXES];
    char boxNames[NITRO_LIVESYNC_MAX_BOXES][24];

    /* Owned summary across party + all PC boxes */
    uint16_t ownedShinyCount;
    NitroLiveSyncOwnedShiny ownedShinies[NITRO_LIVESYNC_MAX_OWNED_SHINY];
    uint16_t ownedFormCount;
    NitroLiveSyncOwnedForm ownedForms[NITRO_LIVESYNC_MAX_OWNED_FORMS];
    uint16_t pcHeldItemCount;
    uint16_t pcHeldItems[NITRO_LIVESYNC_MAX_PC_HELD];

    /* Active battle (if mid-battle on snapshot) */
    uint8_t hasActiveBattle;
    NitroLiveSyncBattleInfo activeBattle;

    /* Hidden Grottos (20 grottos, IDs 0..19) */
    uint32_t grottoVisitedMask;
    uint32_t grottoFilledMask;
    int8_t currentGrottoId; /* 0..19 when inside Zone 600, -1 otherwise */

    /* In-game & Xtransceiver (Yancy/Curtis) trades */
    uint32_t xtransceiverCompletedMask; /* bits 0..11 = Yancy, 12..23 = Curtis */
    uint16_t xtransceiverCounter;       /* work 0x4189 (0..11) */
    uint16_t xtransceiverLastSpecies;   /* NatDex species last traded to Yancy/Curtis */
    uint8_t xtransceiverBase;           /* 0=male/Yancy, 12=female/Curtis */
    uint8_t xtransceiverCallCount;      /* HollowRivalSave.values[5] (0..51) */
    uint8_t xtransceiverMeeting;        /* HollowRivalSave.meeting (0/1/2) */
    uint8_t xtransceiverMet;            /* HollowRivalSave.met */
    uint8_t xtransceiverHasSpecies;     /* HollowRivalSave.hasSpecies */
    uint8_t fieldTradedMask;            /* 4-bit mask from TradedPokemonSave slots 0..3 */

    /* Unwritten Trilogy state (only populated in unwritten builds) */
    uint8_t hasUnwritten;
    uint8_t unwrittenVersion;
    uint8_t unwrittenEra;                    /* 0=bw2, 1=bw1 */
    uint8_t unwrittenBw1Started;
    uint8_t unwrittenBw1Completed;
    uint8_t unwrittenCampaignStage;          /* UnwrittenCampaignStage 0..6 */
    uint8_t unwrittenIdeologyChoice;         /* UnwrittenIdeologyChoice 0..3 */
    uint8_t unwrittenIrisCleared;
    uint8_t unwrittenBw1BadgeMask;
    int8_t  unwrittenBw1Starter;             /* -1=none, 0=snivy, 1=tepig, 2=oshawott */
    uint8_t unwrittenBw1MegaRingClaimed;
    uint8_t unwrittenBw1LibertyPassClaimed;
    uint8_t unwrittenBw1E4Cleared;
    uint8_t unwrittenBw1MegaStoneCount;
    uint8_t unwrittenMemoryLinkActive;
    uint8_t unwrittenVaultUnlocked;
    uint8_t unwrittenAct2FractureVaultActive;
    uint8_t unwrittenDexSnapshotFlags;
    uint16_t unwrittenVaultMonCount;
    uint16_t unwrittenVaultClaimedCount;
    uint64_t unwrittenGeneration;
    uint64_t unwrittenCaughtStatics;
    uint16_t unwrittenBw1MegaStones[16];
    char unwrittenBw1PlayerName[24];
    uint16_t unwrittenBw1FlagsLen;
    uint8_t unwrittenBw1Flags[384];
    uint16_t unwrittenBw1WorksCount;
    uint16_t unwrittenBw1Works[512];
} NitroLiveSyncSnapshot;

typedef struct NitroLiveSyncBox {
    uint8_t boxIndex;
    uint8_t wallpaper;
    uint8_t monCount;
    char name[24];
    NitroLiveSyncMon mons[NITRO_LIVESYNC_BOX_SLOTS];
} NitroLiveSyncBox;

typedef struct NitroLiveSyncEvent {
    uint8_t type;
    union {
        struct {
            uint16_t zoneId;
            uint16_t prevZoneId;
        } zone;
        struct {
            uint8_t difficulty;
        } difficulty;
        struct {
            uint8_t starter;
            uint16_t species;
            uint8_t gender; /* 0=male, 1=female, 2=genderless */
        } starter;
        struct {
            uint8_t region;
            uint8_t badge;
            uint8_t unovaMask;
            uint8_t johtoMask;
        } badge;
        struct {
            uint16_t flagId;
            uint8_t value;
        } flag;
        struct {
            uint16_t workId;
            uint16_t oldValue;
            uint16_t value;
        } work;
        struct {
            uint16_t zoneId;
            uint16_t scriptId;
        } script;
        struct {
            uint8_t season;
            uint8_t timeOfDay;
        } world;
        struct {
            uint8_t result;
            uint8_t kind;
            uint16_t trainers[2];
        } battleEnd;
        struct {
            NitroLiveSyncMon mon;
            uint16_t zoneId;
            uint8_t newDex;
            uint8_t destination;
            uint8_t box;
            uint8_t slot;
        } monEvent;
        struct {
            uint8_t slot;
            uint16_t fromSpecies;
            uint16_t toSpecies;
            uint8_t form;
            uint8_t gender;
            uint8_t shiny;
        } evolve;
        struct {
            uint8_t slot;
            uint16_t species;
            uint16_t zoneId;
            uint8_t form;
            uint8_t gender;
            uint8_t shiny;
        } egg;
        struct {
            uint16_t species;
            uint8_t form;
            uint8_t gender;
            uint8_t shiny;
        } dexSeen;
        struct {
            uint16_t itemId;
            int32_t delta;
            uint16_t total;
            uint16_t zoneId;
        } item;
        struct {
            uint8_t grottoId;
            uint32_t visitedMask;
        } grotto;
        struct {
            uint8_t tradeId;
            uint16_t species;
            uint16_t zoneId;
            uint8_t form;
            uint8_t gender;
            uint8_t shiny;
        } npcTrade;
    } u;
} NitroLiveSyncEvent;

typedef struct NitroLiveSyncProvider {
    int (*fill_snapshot)(NitroLiveSyncSnapshot *out);
    int (*fill_box)(uint8_t boxIndex, NitroLiveSyncBox *out);
    int (*fill_party)(NitroLiveSyncMon outParty[NITRO_LIVESYNC_MAX_PARTY], uint8_t *outCount);
} NitroLiveSyncProvider;

/* Streaming write callback used by portable JSON / protocol emitters. */
typedef int (*NitroLiveSyncWriteFn)(void *ctx, const char *data, size_t len);

/* ---- Control & status (3DS platform + C-Gear UI) ---- */
void NitroPort_LiveSyncRegisterProvider(const NitroLiveSyncProvider *provider);
void NitroPort_LiveSyncSetEnabled(int enabled);
int NitroPort_LiveSyncIsEnabled(void);
int NitroPort_LiveSyncHasClients(void);
void NitroPort_LiveSyncGetStatus(NitroLiveSyncStatus *out);
int NitroPort_LiveSyncTakeActivity(void);
void NitroPort_LiveSyncPollGame(void);
void NitroPort_LiveSyncSuspend(int suspended);
void NitroPort_LiveSyncShutdown(void);

/* ---- Event emitters (safe to call from GameThread; no-op when disabled) ---- */
void NitroPort_LiveSyncEmitSimple(uint8_t type);
void NitroPort_LiveSyncEmitZone(uint16_t zoneId, uint16_t prevZoneId);
void NitroPort_LiveSyncEmitDifficulty(uint8_t difficulty);
void NitroPort_LiveSyncEmitStarter(uint8_t starter, uint16_t species, uint8_t gender);
void NitroPort_LiveSyncEmitBadge(uint8_t region, uint8_t badge, uint8_t unovaMask, uint8_t johtoMask);
void NitroPort_LiveSyncEmitFlag(uint16_t flagId, uint8_t value);
void NitroPort_LiveSyncEmitWork(uint16_t workId, uint16_t oldValue, uint16_t value);
void NitroPort_LiveSyncEmitScript(uint16_t zoneId, uint16_t scriptId);
void NitroPort_LiveSyncEmitWorldState(uint8_t season, uint8_t timeOfDay);
void NitroPort_LiveSyncEmitBattleStart(const NitroLiveSyncBattleInfo *info);
void NitroPort_LiveSyncEmitBattleUpdate(const NitroLiveSyncBattleInfo *info);
void NitroPort_LiveSyncEmitBattleEnd(uint8_t result, uint8_t kind, uint16_t trainer0, uint16_t trainer1);
void NitroPort_LiveSyncEmitCatch(const NitroLiveSyncMon *mon, uint8_t newDex, uint8_t dest, uint8_t box, uint8_t slot,
                                 uint16_t zoneId);
void NitroPort_LiveSyncEmitReceiveMon(const NitroLiveSyncMon *mon, uint8_t dest, uint8_t box, uint8_t slot,
                                      uint16_t zoneId);
void NitroPort_LiveSyncEmitEvolve(uint8_t slot, uint16_t fromSpecies, uint16_t toSpecies, uint8_t form,
                                  uint8_t gender, uint8_t shiny);
void NitroPort_LiveSyncEmitEgg(uint8_t hatched, uint8_t slot, uint16_t species, uint8_t form, uint8_t gender,
                               uint8_t shiny, uint16_t zoneId);
void NitroPort_LiveSyncEmitDexSeen(uint16_t species, uint8_t form, uint8_t gender, uint8_t shiny);
void NitroPort_LiveSyncEmitItem(uint16_t itemId, int32_t delta, uint16_t total, uint16_t zoneId);
void NitroPort_LiveSyncEmitGrotto(uint8_t grottoId, uint32_t visitedMask);
void NitroPort_LiveSyncEmitNpcTrade(uint8_t tradeId, uint16_t species, uint8_t form, uint8_t gender, uint8_t shiny,
                                    uint16_t zoneId);
void NitroPort_LiveSyncNotifyPartyDirty(void);
void NitroPort_LiveSyncNotifyBoxDirty(uint8_t boxIndex);
void NitroPort_LiveSyncUpdatePlayerPos(uint16_t zoneId, int32_t x, int32_t y, int32_t z, uint8_t facing);

/* ---- Portable protocol helpers (livesync_proto.c, host-testable) ---- */
int NitroLiveSync_WsAcceptKey(const char *clientKey, char outAccept[32]);
size_t NitroLiveSync_WsFrameHeader(uint8_t *out, uint8_t fin, uint8_t opcode, size_t payloadLen);
int NitroLiveSync_WsParseFrame(const uint8_t *buf, size_t len, uint8_t *outFin, uint8_t *outOpcode,
                               const uint8_t **outPayload, size_t *outPayloadLen, uint8_t outMask[4],
                               size_t *outConsumed);
void NitroLiveSync_WsUnmask(uint8_t *data, size_t len, const uint8_t mask[4]);

size_t NitroLiveSync_MdnsBuildProbe(uint8_t *out, size_t outSize, const char *name);
size_t NitroLiveSync_MdnsBuildAnswer(uint8_t *out, size_t outSize, const char *name,
                                     uint32_t ipHostOrder, uint16_t queryId, int legacy);
int NitroLiveSync_MdnsHandleQuery(const uint8_t *pkt, size_t len, const char *ourName,
                                  uint32_t ipHostOrder, int legacy, uint8_t *outReply,
                                  size_t outReplySize, size_t *outReplyLen, int *outUnicast);
int NitroLiveSync_MdnsCheckConflict(const uint8_t *pkt, size_t len, const char *probingName);

int NitroLiveSync_WriteCapabilitiesJson(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t capsMask);
size_t NitroLiveSync_FormatCapabilitiesJson(char *out, size_t outCap, uint32_t capsMask);
int NitroLiveSync_BattleHasDiff(const NitroLiveSyncBattleInfo *prev, const NitroLiveSyncBattleInfo *curr);

/* Pure-binary v4 (B2L) streaming encoders (little-endian, zero snprintf) */
int NitroLiveSync_WriteHelloBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                const char *platform, const char *game, const char *hostname,
                                uint8_t boxCount, uint32_t capsMask);
int NitroLiveSync_WriteEventBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                const NitroLiveSyncEvent *ev);
int NitroLiveSync_WriteBattleStartBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                      const NitroLiveSyncBattleInfo *battle);
int NitroLiveSync_WriteBattleUpdateBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                       const NitroLiveSyncBattleInfo *prev, const NitroLiveSyncBattleInfo *curr);
int NitroLiveSync_WritePartyBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                const NitroLiveSyncMon *party, uint8_t count);
int NitroLiveSync_WriteBoxBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                              uint8_t msgType, const NitroLiveSyncBox *box);
int NitroLiveSync_WritePlayerPosBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                    const NitroLiveSyncPlayerPos *pos);
int NitroLiveSync_WriteSnapshotBin(NitroLiveSyncWriteFn writeFn, void *ctx, uint32_t seq, uint32_t sessionId,
                                   const NitroLiveSyncSnapshot *snap);

/* ---- Direct LAN TLS (*.lan.pokebw.dev) helpers (host-testable) ---- */
int NitroLiveSync_IsRfc1918(uint32_t ipHostOrder);
int NitroLiveSync_FormatLanTlsHost(uint32_t ipHostOrder, const char *domain, char *out, size_t outCap);
int NitroLiveSync_ParseLanRegisterJson(const char *json, char *outHost, size_t hostCap,
                                       int *outCertReady, uint64_t *outExpiresAtMs,
                                       char *outCertPem, size_t certCap,
                                       char *outKeyPem, size_t keyCap);

/* ---- Portable QR encoder (livesync_qr.c, host-testable) ---- */
int NitroPort_LiveSyncEncodeQR(const char *text, uint8_t *outModules, int maxModules);

#ifdef __cplusplus
}
#endif

#endif /* NITRO_PORT_LIVESYNC_H */
