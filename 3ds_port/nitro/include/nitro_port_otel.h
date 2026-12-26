#ifndef NITRO_PORT_OTEL_H
#define NITRO_PORT_OTEL_H

/*
 * Unified OpenTelemetry engine for bw2-3ds (compact binary B2OT v1 on 3DS,
 * decoded to standard OTLP/JSON v1 Logs, Metrics, and Traces by host tools):
 *   - Logs    (ExportLogsServiceRequest    / resourceLogs)
 *   - Metrics (ExportMetricsServiceRequest / resourceMetrics: Gauge, Sum, Histogram)
 *   - Traces  (ExportTraceServiceRequest   / resourceSpans:   Spans + Events)
 *
 * Persists packed binary frames to SD (telemetry.otel.bin with 12-launch rotation)
 * and streams the same frames over LiveSync HTTP/WebSocket with zero JSON formatting
 * on ARM11.
 *
 * Uses only standard C99 headers so both libctru (3ds.h) platform code,
 * NitroSDK / pokebw2 game code, and host unit tests can include it cleanly.
 */

#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#ifndef NITRO_OTEL_BUILD_VERSION
#define NITRO_OTEL_BUILD_VERSION "unknown"
#endif
#define NITRO_OTEL_SDK_NAME     "nitro-otel-c"
#define NITRO_OTEL_SDK_VERSION  NITRO_OTEL_BUILD_VERSION
#define NITRO_OTEL_SCOPE_NAME   "bw2-3ds"
#define NITRO_OTEL_SCHEMA_URL   "https://opentelemetry.io/schemas/1.29.0"

/* Compact binary wire/storage framing (8-byte LE header: magic0, magic1, kind, flags/sev, u32 len) */
#define NITRO_OTEL_BIN_MAGIC_0   0xB2u
#define NITRO_OTEL_BIN_MAGIC_1   0x0Eu
#define NITRO_OTEL_BIN_VERSION   1u
#define NITRO_OTEL_BIN_HDR_SIZE  8u

enum {
    NITRO_OTEL_BIN_RESOURCE = 1u,
    NITRO_OTEL_BIN_LOG      = 2u,
    NITRO_OTEL_BIN_SPAN     = 3u,
    NITRO_OTEL_BIN_METRICS  = 4u
};

/* Standard OpenTelemetry SeverityNumber values */
enum {
    NITRO_OTEL_SEV_AUTO  = 0,
    NITRO_OTEL_SEV_TRACE = 1,
    NITRO_OTEL_SEV_DEBUG = 5,
    NITRO_OTEL_SEV_INFO  = 9,
    NITRO_OTEL_SEV_WARN  = 13,
    NITRO_OTEL_SEV_ERROR = 17,
    NITRO_OTEL_SEV_FATAL = 21
};

/* Standard OpenTelemetry SpanKind values */
enum {
    NITRO_OTEL_SPAN_INTERNAL = 1,
    NITRO_OTEL_SPAN_SERVER   = 2,
    NITRO_OTEL_SPAN_CLIENT   = 3
};

/* Standard OpenTelemetry StatusCode values */
enum {
    NITRO_OTEL_STATUS_UNSET = 0,
    NITRO_OTEL_STATUS_OK    = 1,
    NITRO_OTEL_STATUS_ERROR = 2
};

/* Attribute value types */
enum {
    NITRO_OTEL_ATTR_STRING = 0,
    NITRO_OTEL_ATTR_INT    = 1,
    NITRO_OTEL_ATTR_DOUBLE = 2,
    NITRO_OTEL_ATTR_BOOL   = 3
};

#define NITRO_OTEL_MAX_ATTRS        12
#define NITRO_OTEL_ATTR_KEY_MAX     32
#define NITRO_OTEL_ATTR_STR_MAX     64
#define NITRO_OTEL_SUBSYS_MAX       24
#define NITRO_OTEL_LOG_BODY_MAX     320
#define NITRO_OTEL_SPAN_NAME_MAX    48
#define NITRO_OTEL_SPAN_STATUS_MAX  64
#define NITRO_OTEL_SPAN_EVENTS_MAX      2
#define NITRO_OTEL_SPAN_EVENT_ATTRS_MAX 4
#define NITRO_OTEL_THREAD_NAME_MAX      16
#define NITRO_OTEL_HIST_BOUNDS          10
#define NITRO_OTEL_HIST_BUCKETS     (NITRO_OTEL_HIST_BOUNDS + 1)
#define NITRO_OTEL_MAX_DRAWERS      2

typedef struct NitroOtelAttr {
    char key[NITRO_OTEL_ATTR_KEY_MAX];
    uint8_t type;
    union {
        char strVal[NITRO_OTEL_ATTR_STR_MAX];
        int64_t intVal;
        double dblVal;
        uint8_t boolVal;
    } u;
} NitroOtelAttr;

#define NITRO_OTEL_SCENE_MAX        20
#define NITRO_OTEL_OVERLAYS_MAX     96
#define NITRO_OTEL_SPAN_OVERLAYS_MAX 48
#define NITRO_OTEL_SPRITES_MAX      64
#define NITRO_OTEL_SPAN_SPRITES_MAX 48

typedef struct NitroOtelResource {
    char serviceName[32];
    char serviceNamespace[32];
    char serviceVersion[48];
    char instanceId[24];
    char variant[32];
    char buildVariant[24];
    char deviceModel[32];
    char buildProfile[16];
    char pakSource[12];
} NitroOtelResource;

typedef struct NitroOtelGameContext {
    uint8_t inGame;
    uint8_t facing;          /* 0=up, 1=down, 2=left, 3=right */
    uint8_t moveMode;        /* 0=walk, 1=bike, 2=surf, 3=dive, 4=rail */
    uint8_t season;          /* 0=spring, 1=summer, 2=autumn, 3=winter */
    uint8_t timeOfDay;       /* 0=morning, 1=day, 2=evening, 3=night, 4=late_night */
    uint8_t clockHour;       /* 0..23 */
    uint8_t clockMinute;     /* 0..59 */
    uint8_t clockValid;      /* 1 when RTC time populated */
    uint8_t difficulty;      /* 0=easy, 1=normal, 2=challenge */
    uint8_t partyCount;      /* 0..6 */
    uint8_t battleActive;
    uint8_t battleKind;      /* 0=none, 1=wild, 2=trainer */
    uint8_t battleStyle;     /* 0=single, 1=double, 2=triple, 3=rotation */
    uint8_t battleOppCount;
    uint8_t battleSpriteCount;
    uint8_t battleMoveActive;
    uint8_t battleMoveAttacker;
    uint8_t battleMoveTarget;
    uint8_t battleMoveVariant;
    uint8_t fieldActorTotal;
    uint8_t fieldActorVisible;
    uint8_t fieldFading;
    uint8_t fieldEffectRunning;
    uint8_t fieldCasteliaRush;
    uint8_t fieldRenderMode;
    uint8_t playerOnRail;
    uint16_t zoneId;
    uint16_t zoneParentId;
    uint16_t zoneAreaId;
    uint16_t zonePlaceNameId;
    uint16_t weatherId;      /* WEATHER_SUNNY=0..14, 0xffff=none */
    uint16_t scriptId;
    uint16_t bgmId;          /* GameData_GetNowBGM */
    uint16_t battleTrainer0;
    uint16_t battleTrainer1;
    uint16_t battleLeadSpecies;
    uint16_t battleMoveId;
    uint16_t battleEffectId;
    uint16_t playerRotation; /* PlayerState_GetRotation (0..65535) */
    uint16_t railComponentId;
    uint16_t railFront;
    int16_t railSide;
    int32_t playerTileX;
    int32_t playerTileY;
    int32_t playerTileZ;
    int32_t playerPosX;      /* exact VecFx32.x (20.12 fixed point, /4096.0 = world units) */
    int32_t playerPosY;      /* exact VecFx32.y */
    int32_t playerPosZ;      /* exact VecFx32.z */
    char scene[NITRO_OTEL_SCENE_MAX];
    char overlays[NITRO_OTEL_OVERLAYS_MAX];
    char fieldSprites[NITRO_OTEL_SPRITES_MAX];   /* e.g. "m1,m12,m45,m87" */
    char battleSprites[NITRO_OTEL_SPRITES_MAX];  /* e.g. "P0:495,E1:669,T7:18" */
} NitroOtelGameContext;

typedef struct NitroOtelRuntimeContext {
    double speedMultiplier;
    double stereoSlider;
    int32_t composeEveryVblanks;
    uint8_t fastForward;
    uint8_t remaster;
    uint8_t wide;
    uint8_t wide800;
    uint8_t fps60;
    uint8_t smooth3d;
    uint8_t spriteCrisp;
    uint8_t filter2d;        /* 0=sharp, 1=nearest, 2=smooth, 3=scale2x, 4=xbrz */
    uint8_t filter3d;        /* 0=off, 1=nearest, 2=smooth, 3=xbrz, 4=xbrz-smooth */
    uint8_t stereoEnabled;
    uint8_t stereoActive;
    uint8_t outlines;
    uint8_t shadows;
    uint8_t colorGrade;
    uint8_t aOnTop;
    uint8_t lowerMenuOpen;
    uint8_t fieldEffect;
    uint8_t oamEngineASprites; /* 0..128 active 2D OAM sprites on Engine A */
    uint8_t oamEngineBSprites; /* 0..128 active 2D OAM sprites on Engine B */
    uint8_t batteryLevel;    /* 0..5 */
    uint8_t batteryCharging; /* 0 or 1 */
    uint8_t wifiStrength;    /* 0..3 */
    uint8_t livesyncEnabled;
    uint8_t livesyncClients;
    char pakSource[12];      /* "romfs" or "sd" */
} NitroOtelRuntimeContext;

typedef struct NitroOtelContext {
    uint8_t hasGame;
    uint8_t hasRuntime;
    NitroOtelGameContext game;
    NitroOtelRuntimeContext runtime;
} NitroOtelContext;

typedef struct NitroOtelLogContext {
    uint8_t valid;
    uint8_t inGame;
    uint8_t facing;
    uint8_t moveMode;
    uint8_t onRail;
    uint8_t battleActive;
    uint8_t battleMoveActive;
    uint8_t fastForward;
    uint16_t zoneId;
    uint16_t zoneParentId;
    uint16_t zoneAreaId;
    uint16_t weatherId;
    uint16_t battleMoveId;
    uint16_t playerRotation;
    uint16_t railComponentId;
    uint16_t railFront;
    int16_t railSide;
    int16_t tileX;
    int16_t tileY;
    int16_t tileZ;
    int32_t posX;
    int32_t posY;
    int32_t posZ;
    char scene[NITRO_OTEL_SCENE_MAX];
} NitroOtelLogContext;

typedef struct NitroOtelSpanContext {
    uint8_t valid;
    uint8_t inGame;
    uint8_t facing;
    uint8_t moveMode;
    uint8_t onRail;
    uint8_t season;
    uint8_t timeOfDay;
    uint8_t clockHour;
    uint8_t clockMinute;
    uint8_t clockValid;
    uint8_t battleActive;
    uint8_t battleKind;
    uint8_t battleStyle;
    uint8_t battleMoveActive;
    uint8_t battleSpriteCount;
    uint8_t fieldVisibleActors;
    uint8_t fastForward;
    uint8_t stereoActive;
    uint8_t smooth3d;
    uint8_t wide;
    uint8_t fps60;
    uint8_t fieldEffect;
    uint8_t lowerMenuOpen;
    uint8_t oamEngineA;
    uint8_t oamEngineB;
    uint8_t batteryLevel;
    uint16_t zoneId;
    uint16_t zoneParentId;
    uint16_t zoneAreaId;
    uint16_t weatherId;
    uint16_t bgmId;
    uint16_t battleMoveId;
    uint16_t speedTenths;
    uint16_t playerRotation;
    uint16_t railComponentId;
    uint16_t railFront;
    int16_t railSide;
    int16_t tileX;
    int16_t tileY;
    int16_t tileZ;
    int32_t posX;
    int32_t posY;
    int32_t posZ;
    char scene[NITRO_OTEL_SCENE_MAX];
    char sprites[NITRO_OTEL_SPAN_SPRITES_MAX];
    char overlays[NITRO_OTEL_SPAN_OVERLAYS_MAX];
} NitroOtelSpanContext;

typedef struct NitroOtelLogRecord {
    uint32_t seq;
    uint64_t timeUnixNano;
    uint64_t observedTimeUnixNano;
    uint8_t severityNumber;
    uint32_t frame;
    uint32_t vblank;
    char threadName[NITRO_OTEL_THREAD_NAME_MAX];
    char subsystem[NITRO_OTEL_SUBSYS_MAX];
    char body[NITRO_OTEL_LOG_BODY_MAX];
    uint8_t traceId[16];
    uint8_t spanId[8];
    NitroOtelLogContext ctx;
    uint8_t attrCount;
    NitroOtelAttr attrs[NITRO_OTEL_MAX_ATTRS];
} NitroOtelLogRecord;

typedef struct NitroOtelSpanEvent {
    uint64_t timeUnixNano;
    char name[32];
    uint8_t attrCount;
    NitroOtelAttr attrs[NITRO_OTEL_SPAN_EVENT_ATTRS_MAX];
} NitroOtelSpanEvent;

typedef struct NitroOtelSpanRecord {
    uint32_t seq;
    uint8_t traceId[16];
    uint8_t spanId[8];
    uint8_t parentSpanId[8];
    uint8_t kind;
    uint8_t statusCode;
    uint32_t frame;
    uint32_t vblank;
    uint64_t startTimeUnixNano;
    uint64_t endTimeUnixNano;
    char threadName[NITRO_OTEL_THREAD_NAME_MAX];
    char name[NITRO_OTEL_SPAN_NAME_MAX];
    char statusMessage[NITRO_OTEL_SPAN_STATUS_MAX];
    NitroOtelSpanContext ctx;
    uint8_t attrCount;
    NitroOtelAttr attrs[NITRO_OTEL_MAX_ATTRS];
    uint8_t eventCount;
    NitroOtelSpanEvent events[NITRO_OTEL_SPAN_EVENTS_MAX];
} NitroOtelSpanRecord;

typedef struct NitroOtelHistogram {
    uint64_t count;
    double sum;
    double minVal;
    double maxVal;
    double p50;
    double p95;
    double p99;
    uint32_t lost;
    uint64_t bucketCounts[NITRO_OTEL_HIST_BUCKETS];
} NitroOtelHistogram;

typedef struct NitroOtelDrawerMetrics {
    uint8_t active;
    int8_t core;
    char screen[16];     /* "upper", "lower", "both" */
    double fps;
    double newFps;
    double frameMs;
    double showMs;
    double regChangesPerSec;
    double vramChangesPerSec;
    double unseenObjPerSec;
    double spritesOnlyPerSec;
    double checkMs;
    double drawMs;
    double spritesMs;
} NitroOtelDrawerMetrics;

typedef struct NitroOtelPerfWindow {
    uint32_t frame;
    uint32_t vblank;
    double windowSeconds;
    uint8_t remaster;
    uint8_t hasGeo;
    int8_t geoCore;
    int8_t gpuCore;

    /* Game loop */
    double gameFps;
    double gameFrameMs;
    double gameReadWaitMs;
    double speedMultiplier;
    int32_t speedComposeEvery;
    uint8_t mixedSpeed;
    NitroOtelHistogram gameFrameIntervals;

    /* Display & compositor */
    double displayFps;
    double displayNew3dFps;
    double displayMidFps;
    double displayMadeScenesPerSec;
    uint32_t displayScenesDroppedDelta;
    double displayBuildMs;
    double displayGpuMs;
    double displayWaitMs;
    double displayStereoRatio;
    double displayStereoEdgesRatio;
    double displaySmooth2x2Ratio;
    double displaySmooth2x1Ratio;
    double displayPublish2dFps;
    double displayPublish2dMs;
    int32_t displayLagVblanks;
    uint32_t displayLateDelta;
    uint32_t displayMidLateDelta;
    double displayCmdListPeakRatio;
    uint32_t displayDrawsCutDelta;
    double displayUnderFillsPerFrame;
    uint32_t displayUpperPresentDroppedDelta;
    NitroOtelHistogram lcdUpperIntervals;
    NitroOtelHistogram lcdLowerIntervals;

    /* Outlines */
    uint8_t hasOutlines;
    double outlinesMovedRatio;
    double outlinesDrawnRatio;
    double outlinesRunsPerSec;
    double outlinesPruneMs;
    uint32_t outlinesFailsDelta;

    /* Geometry engine */
    double geoScenesPerSec;
    double geoSkippedPerSec;
    double geoSameSkippedPerSec;
    double geoSpeedSkippedPerSec;
    double geoMsPerScene;
    double geoBusyRatio;
    double geoWakeupsPerScene;
    double geoLongestStretchMs;
    double geoSwapMs;
    double geoMidMs;
    double geoMatchMs;
    double geoMidDroppedPerSec;
    uint32_t geoVerticesPerScene;
    uint32_t geoCulledVerticesPerScene;
    uint32_t geoPolygonsPerScene;
    double geoMatchOrderMs;
    double geoMatchMotionMs;
    double geoMatchSpatialMs;
    double geoMatchSingleMs;
    uint32_t geoMatchPolysPerScene;
    uint32_t geoMatchSearchedPerScene;
    uint32_t geoMatchScannedPerScene;

    /* GPU triangles & textures */
    double gpuMsPerScene;
    uint32_t gpuTrianglesPerScene;
    uint32_t gpuDroppedTrianglesPerScene;
    uint32_t texConvertedDelta;
    uint64_t texTexelsDelta;
    double texAvgMs;

    /* 2D drawers */
    uint8_t drawerCount;
    NitroOtelDrawerMetrics drawers[NITRO_OTEL_MAX_DRAWERS];

    /* Audio */
    double audioCpuRatio;
    uint32_t audioUnderrunsTotal;

    /* Memory */
    uint8_t hasMemory;
    uint64_t linearFreeBytes;
    uint64_t linearTotalBytes;
    uint64_t heapUsedBytes;
    uint64_t heapTotalBytes;
    uint64_t heapArenaBytes;
    uint64_t heapFreeInArenaBytes;

    /* Storage / Pak / Captures */
    uint32_t fsReadsTotal;
    uint64_t fsReadBytesTotal;
    uint64_t fsReadMicrosTotal;
    uint32_t pakDiskReadsTotal;
    uint64_t pakDiskBytesTotal;
    uint32_t pakCacheMissesTotal;
    uint32_t pakPrefetched, pakPrefetchUsed, pakDemandMisses, pakWarmReads;
    uint32_t capturesCompletedTotal;
    uint32_t captures2dOnlyTotal;
    uint32_t capturesLostTotal;
} NitroOtelPerfWindow;

typedef struct NitroOtelExemplar {
    uint8_t valid;
    uint8_t isInt;
    uint64_t timeUnixNano;
    double dblVal;
    int64_t intVal;
    uint8_t traceId[16];
    uint8_t spanId[8];
} NitroOtelExemplar;

/* CPU submission times. One preparation may feed several views and one map. */
typedef enum NitroOtelShadowStage {
    NITRO_SHADOW_SETUP, NITRO_SHADOW_BATCHES, NITRO_SHADOW_ROLES,
    NITRO_SHADOW_REACH, NITRO_SHADOW_CLASSIFY, NITRO_SHADOW_DECALS,
    NITRO_SHADOW_MAP, NITRO_SHADOW_OPAQUE, NITRO_SHADOW_CARDS,
    NITRO_SHADOW_WORLD, NITRO_SHADOW_STAGE_COUNT
} NitroOtelShadowStage;

typedef struct NitroOtelShadowWindow {
    double ms[NITRO_SHADOW_STAGE_COUNT];
    uint32_t prepares, maps, views;
} NitroOtelShadowWindow;

typedef struct NitroOtelMetricsSnapshot {
    uint32_t seq;
    uint64_t startTimeUnixNano;
    uint64_t windowStartTimeUnixNano;
    uint64_t timeUnixNano;
    NitroOtelPerfWindow perf;
    NitroOtelShadowWindow shadow;
    NitroOtelContext context;

    /* OTLP Exemplars linking metric dataPoints to active/anomaly traces (traceId + spanId) */
    NitroOtelExemplar gameEx;
    NitroOtelExemplar displayEx;
    NitroOtelExemplar audioEx;
    NitroOtelExemplar sessionEx;

    /* Cumulative monotonic counters across the session */
    uint64_t totalGameStalls;
    uint64_t totalPortStalls;
    uint64_t totalDisplayHitches;
    uint64_t totalLate3dHitches;
    uint64_t totalSpeedTransitions;
    uint64_t totalTexStale;
    uint64_t totalTexConverted;
    uint64_t totalUpperPresentDropped;
    uint64_t totalScenesDropped;
    uint64_t totalDrawsCut;
    uint64_t totalStreamRefills;
    uint64_t totalStreamDrops;
    uint32_t streamMaxGapMs;
    uint32_t streamMaxFillMs;
    uint64_t totalInputButtons;
    uint64_t totalInputTaps;
    uint64_t totalPlayerSteps;
    uint64_t otelLogsEmitted;
    uint64_t otelSpansEmitted;
    uint64_t otelMetricsEmitted;
    uint64_t otelRecordsDropped;
    double otelSdFlushMsTotal;
} NitroOtelMetricsSnapshot;

typedef struct NitroOtelConfig {
    uint32_t traceSampleEvery;   /* 0 = anomaly/event spans only, N = also sample full frame trace every N frames */
    uint8_t gpuProfileNext;      /* 1 = trigger detailed GPU pass breakdown span on next frame */
    uint8_t verbose;             /* 0 = low-overhead default (INFO/DEBUG + anomalies), 1 = TRACE + per-frame input/position */
} NitroOtelConfig;

#define NITRO_OTEL_INPUT_SRC_PHYSICAL   0u
#define NITRO_OTEL_INPUT_SRC_SCRIPT     1u
#define NITRO_OTEL_INPUT_SRC_LOWER_MENU 2u

typedef struct NitroOtelInputState {
    uint32_t raw3dsHeld;    /* libctru hidKeysHeld() bitmask (buttons incl. ZL/ZR/CPAD/CSTICK/TOUCH) */
    uint16_t dsHeld;        /* 12-bit DS button mask (A,B,SELECT,START,RIGHT,LEFT,UP,DOWN,R,L,X,Y) */
    uint8_t lidClosed;      /* 1 when 3DS lid/shell closed */
    uint8_t lidValid;       /* 1 when lidClosed was sampled */
    uint8_t touchDown;      /* 1 when touchscreen pressed */
    uint8_t lowerMenuTouch; /* 1 when touch targeted the lower menu */
    uint16_t touchDsX;      /* mapped DS 256x192 X */
    uint16_t touchDsY;      /* mapped DS 256x192 Y */
    uint16_t touchRawX;     /* raw 3DS 320x240 X */
    uint16_t touchRawY;     /* raw 3DS 320x240 Y */
    int16_t cpadX;          /* Circle Pad dx (-156..+156) */
    int16_t cpadY;          /* Circle Pad dy (-156..+156) */
    int16_t cstickX;        /* New 3DS C-Stick dx (-146..+146) */
    int16_t cstickY;        /* New 3DS C-Stick dy (-146..+146) */
    float slider3d;         /* 3D depth slider (0.0..1.0) */
    uint8_t sliderValid;    /* 1 when slider3d was sampled */
    uint8_t volumeLevel;    /* physical sound volume slider (0..63) */
    uint8_t volumeValid;    /* 1 when volumeLevel was sampled */
    uint8_t source;         /* NITRO_OTEL_INPUT_SRC_* */
} NitroOtelInputState;

/* Streaming write callback used by portable OTLP/JSON emitters */
typedef int (*NitroOtelWriteFn)(void *ctx, const char *data, size_t len);
typedef void (*NitroOtelScreenSinkFn)(const char *line);
typedef int (*NitroOtelQuietCheckFn)(void);
typedef void (*NitroOtelNotifyFn)(void);
typedef uint32_t (*NitroOtelClockU32Fn)(void);

/* ---- Lifecycle & configuration (otel_3ds.c) ---- */
void NitroPort_OtelInit(const char *runtimeDir, const char *variant,
                        const char *deviceModel, const char *buildProfile);
void NitroPort_OtelSetBuildVariant(const char *buildVariant);
void NitroPort_OtelSetClocks(NitroOtelClockU32Fn frameFn, NitroOtelClockU32Fn vblankFn);
void NitroPort_OtelSetScreenSink(NitroOtelScreenSinkFn sinkFn);
void NitroPort_OtelSetQuietCheck(NitroOtelQuietCheckFn quietFn);
void NitroPort_OtelSetNotifyFn(NitroOtelNotifyFn notifyFn);
void NitroPort_OtelStartWriterThread(void);
void NitroPort_OtelStopWriterThread(void);
void NitroPort_OtelSetSuspended(int suspended);
void NitroPort_OtelFlush(void);
void NitroPort_OtelEmergencyFlush(void);
void NitroPort_OtelShutdown(void);
const char *NitroPort_OtelFilePath(void);
uint64_t NitroPort_OtelNowUnixNano(void);
void NitroPort_OtelSyncUtcUnixSec(uint64_t utcUnixSec);
int NitroPort_OtelIsUtcSynced(void);
uint64_t NitroPort_OtelSdWriteTicks(void);
void NitroPort_OtelGetResource(NitroOtelResource *out);
void NitroPort_OtelGetConfig(NitroOtelConfig *out);
uint32_t NitroPort_OtelTraceSampleEvery(void);
void NitroPort_OtelSetTraceSampleEvery(uint32_t every);
int NitroPort_OtelIsVerbose(void);
void NitroPort_OtelSetVerbose(int enabled);
void NitroPort_OtelRequestGpuProfile(void);
int NitroPort_OtelConsumeGpuProfileRequest(void);

/* ---- Live Game & Runtime Context (location, weather, battle, graphics, hardware) ---- */
void NitroPort_OtelUpdateGameContext(const NitroOtelGameContext *gameCtx);
void NitroPort_OtelUpdatePlayerPosition(uint16_t zoneId, uint16_t zoneParentId,
                                        uint16_t zoneAreaId, uint16_t zonePlaceNameId,
                                        int32_t posX, int32_t posY, int32_t posZ,
                                        uint8_t facing, uint16_t rotation, uint8_t moveMode,
                                        uint8_t onRail, uint16_t railComp,
                                        uint16_t railFront, int16_t railSide);
void NitroPort_OtelRecordInput(const NitroOtelInputState *state);
void NitroPort_OtelUpdateRuntimeContext(const NitroOtelRuntimeContext *rtCtx);
void NitroPort_OtelUpdateSceneFallback(const char *scene, const char *overlays);
void NitroPort_OtelGetContext(NitroOtelContext *out);

/* Live Battle Session, Turn, Sprite & Move Animation Telemetry (linked trace hierarchy) */
void NitroPort_OtelBattleStart(uint8_t kind, uint8_t style, uint8_t oppCount,
                               uint16_t trainer0, uint16_t trainer1, uint16_t leadSpecies);
void NitroPort_OtelBattleTurnStart(uint32_t turnNumber);
void NitroPort_OtelBattleEnd(const char *resultName, uint32_t turns);
void NitroPort_OtelZoneChange(uint16_t zoneId, uint16_t prevZoneId);
void NitroPort_OtelBattleSpritesUpdate(uint8_t count, const char *sprites);
void NitroPort_OtelBattleMoveStart(uint16_t moveId, uint8_t attackerSlot,
                                   uint8_t targetSlot, uint8_t variant);
void NitroPort_OtelBattleMoveEnd(void);
void NitroPort_OtelBattleEffectSet(uint16_t effectId);

/* Overlay & 2D OAM introspection helpers (implemented in port_overlay.c / port_render2d.c) */
int NitroPort_FieldOverlayLoaded(void);
void NitroPort_OverlaySummary(char *out, size_t cap);
const char *NitroPort_DetectSceneName(int inGame, int battleActive);
int NitroPort_Render2DActiveOamCount(int engine);

/* ---- Structured OTel Logs ---- */
void NitroPort_OtelLogV(uint8_t severity, const char *subsystem, const char *fmt, va_list args);
void NitroPort_OtelLog(uint8_t severity, const char *subsystem, const char *fmt, ...)
    __attribute__((format(printf, 3, 4)));
void NitroPort_OtelLogAttrs(uint8_t severity, const char *subsystem, const char *body,
                            const NitroOtelAttr *attrs, uint8_t attrCount);
void NitroPort_OtelLogAttrsF(uint8_t severity, const char *subsystem,
                             const NitroOtelAttr *attrs, uint8_t attrCount,
                             const char *fmt, ...)
    __attribute__((format(printf, 5, 6)));

/* ---- Structured OTel Spans (Traces) ---- */
void NitroPort_OtelSpanInit(NitroOtelSpanRecord *span, const char *name, uint8_t kind);
void NitroPort_OtelSpanSetParent(NitroOtelSpanRecord *span, const uint8_t traceId[16], const uint8_t parentSpanId[8]);
void NitroPort_OtelSpanAttrStr(NitroOtelSpanRecord *span, const char *key, const char *val);
void NitroPort_OtelSpanAttrInt(NitroOtelSpanRecord *span, const char *key, int64_t val);
void NitroPort_OtelSpanAttrDbl(NitroOtelSpanRecord *span, const char *key, double val);
void NitroPort_OtelSpanAttrBool(NitroOtelSpanRecord *span, const char *key, int val);
void NitroPort_OtelSpanAddEvent(NitroOtelSpanRecord *span, const char *name, uint64_t timeUnixNano);
void NitroPort_OtelSpanAddEventAttrs(NitroOtelSpanRecord *span, const char *name, uint64_t timeUnixNano,
                                     const NitroOtelAttr *attrs, uint8_t attrCount);
void NitroPort_OtelSpanRecordException(NitroOtelSpanRecord *span, const char *type,
                                       const char *message, const char *stacktrace, int escaped);
void NitroPort_OtelSpanSetStatus(NitroOtelSpanRecord *span, uint8_t statusCode, const char *message);
void NitroPort_OtelSpanEnd(NitroOtelSpanRecord *span);
void NitroPort_OtelSpanEmit(const NitroOtelSpanRecord *span);

/* Thread naming & active thread-local span scope (for thread.name & traceId/spanId correlation) */
void NitroPort_OtelSetThreadName(const char *name);
void NitroPort_OtelScopePush(const uint8_t traceId[16], const uint8_t spanId[8]);
void NitroPort_OtelScopePop(void);

/* ---- Structured OTel Metrics ---- */
void NitroPort_OtelRecordShadow(NitroOtelShadowStage first, const uint64_t *marks);
void NitroPort_OtelRecordPerfWindow(const NitroOtelPerfWindow *window);
void NitroPort_OtelCounterAdd(const char *counterName, uint64_t delta);
void NitroPort_OtelRecordStreamRefill(int streamId, uint32_t bytes, uint32_t fillMs,
                                      uint32_t gapMs, int dropped);

/* ---- Live Debugging Readers (consumed by LiveSync HTTP & WebSocket server) ---- */
void NitroPort_OtelGetSeqs(uint32_t *outMetricsSeq, uint32_t *outTraceSeq, uint32_t *outLogSeq);
void NitroPort_OtelSetHasSubscribers(int hasSubscribers);
int NitroPort_OtelHasSubscribers(void);
size_t NitroPort_OtelCopyBinResource(uint8_t *out, size_t cap, uint32_t *outSeq);
size_t NitroPort_OtelCopyBinMetrics(uint8_t *out, size_t cap, uint32_t *outSeq);
size_t NitroPort_OtelCopyBinLogsSince(uint32_t sinceSeq, uint8_t minSeverity,
                                      uint8_t *out, size_t cap, uint32_t *outLastSeq);
size_t NitroPort_OtelCopyBinSpansSince(uint32_t sinceSeq,
                                       uint8_t *out, size_t cap, uint32_t *outLastSeq);

/* ---- Portable Helpers & OTLP/JSON v1 Serializers (otel_proto.c, host-testable) ---- */
extern const double NITRO_OTEL_FRAME_BOUNDS[NITRO_OTEL_HIST_BOUNDS];

void NitroOtel_AttrStr(NitroOtelAttr *a, const char *key, const char *val);
void NitroOtel_AttrInt(NitroOtelAttr *a, const char *key, int64_t val);
void NitroOtel_AttrDbl(NitroOtelAttr *a, const char *key, double val);
void NitroOtel_AttrBool(NitroOtelAttr *a, const char *key, int val);

void NitroOtel_HistogramCompute(NitroOtelHistogram *out, const double *samplesMs, size_t count, uint32_t lost);
uint8_t NitroOtel_InferSeverity(const char *subsystem, const char *body);
const char *NitroOtel_InferEventName(const char *subsystem, const char *body);
void NitroOtel_ParseSubsystem(const char *raw, char *outSubsys, size_t subsysCap, const char **outMsg);
void NitroOtel_GenTraceId(uint8_t out[16], uint64_t seedA, uint64_t seedB);
void NitroOtel_GenSpanId(uint8_t out[8], uint64_t seed);
const char *NitroOtel_SeverityText(uint8_t severityNumber);
const char *NitroOtel_FacingName(uint8_t facing);
const char *NitroOtel_MoveModeName(uint8_t moveMode);
const char *NitroOtel_SeasonName(uint8_t season);
const char *NitroOtel_DayPeriodName(uint8_t dayPeriod);
const char *NitroOtel_WeatherName(uint16_t weatherId);
const char *NitroOtel_DifficultyName(uint8_t difficulty);
const char *NitroOtel_BattleKindName(uint8_t battleKind);
const char *NitroOtel_BattleStyleName(uint8_t battleStyle);
const char *NitroOtel_Filter2dName(uint8_t filter2d);
const char *NitroOtel_Filter3dName(uint8_t filter3d);
const char *NitroOtel_CanonicalBuildVariant(const char *buildVariant, const char *variant);

/* Rotate telemetry.otel.bin -> telemetry_prev.otel.bin .. telemetry_prev_11.otel.bin */
void NitroOtel_RotateFiles(const char *runtimeDir);

/* Compact binary B2OT v1 frame encoders (return total bytes written, or 0 on overflow) */
size_t NitroOtel_EncodeBinResource(uint8_t *out, size_t cap, uint32_t seq,
                                   const NitroOtelResource *res);
size_t NitroOtel_EncodeBinLog(uint8_t *out, size_t cap, const NitroOtelLogRecord *rec);
size_t NitroOtel_EncodeBinSpan(uint8_t *out, size_t cap, const NitroOtelSpanRecord *span);
size_t NitroOtel_EncodeBinMetrics(uint8_t *out, size_t cap, const NitroOtelMetricsSnapshot *snap);

#ifdef __cplusplus
}
#endif

#endif /* NITRO_PORT_OTEL_H */
