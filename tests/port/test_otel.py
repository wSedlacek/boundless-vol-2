"""Host unit tests for Compact Binary OTel (B2OT v1), OTLP/JSON v1 host decoding, LiveSync OTel endpoints, and host CLI."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]

import build_sdk  # noqa: E402
import otel_tool  # noqa: E402

INC = ROOT / '3ds_port/nitro/include'
OTEL_PROTO_C = ROOT / '3ds_port/nitro/src/platform/otel_proto.c'
TEST_COMMIT_HASH = 'deadbeef'


class OpenTelemetryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls._tmp.name)
        harness = cls.tmp / 'otel_harness.c'
        harness.write_text(r'''
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <nitro_port_otel.h>

static void emit_hex(const char *tag, const uint8_t *buf, size_t len)
{
    size_t i;
    printf("%s:", tag);
    for (i = 0; i < len; i++) {
        printf("%02x", (unsigned)buf[i]);
    }
    putchar('\n');
}

int main(void)
{
    /* 1. Subsystem parsing & severity inference across all 6 OTel levels */
    char sub[24];
    const char *msg = NULL;
    NitroOtel_ParseSubsystem("[nitro] overlay ov167 loaded", sub, sizeof(sub), &msg);
    assert(strcmp(sub, "nitro") == 0);
    assert(strcmp(msg, "overlay ov167 loaded") == 0);
    assert(NitroOtel_InferSeverity(sub, msg) == NITRO_OTEL_SEV_DEBUG);

    NitroOtel_ParseSubsystem("[nitro] overlay ov338 loaded", sub, sizeof(sub), &msg);
    assert(strcmp(sub, "nitro") == 0);
    assert(NitroOtel_InferSeverity(sub, msg) == NITRO_OTEL_SEV_TRACE);

    NitroOtel_ParseSubsystem("CRASH: data abort at pc=00123456", sub, sizeof(sub), &msg);
    assert(strcmp(sub, "runtime") == 0);
    assert(NitroOtel_InferSeverity(sub, msg) == NITRO_OTEL_SEV_FATAL);

    /* TRACE: ultra-verbose hardware / flag / work / battle effect traces */
    assert(NitroOtel_InferSeverity("gxtr", "op 20 p 00000001") == NITRO_OTEL_SEV_TRACE);
    assert(NitroOtel_InferSeverity("udp", "tx game 1234") == NITRO_OTEL_SEV_TRACE);
    assert(NitroOtel_InferSeverity("nvram", "rd 00100 16 -> ff 00") == NITRO_OTEL_SEV_TRACE);
    assert(NitroOtel_InferSeverity("game.flag", "event flag 100 = 1") == NITRO_OTEL_SEV_TRACE);
    assert(NitroOtel_InferSeverity("game.work", "event work 0x4020: 0 -> 1") == NITRO_OTEL_SEV_TRACE);
    assert(NitroOtel_InferSeverity("battle.effect", "battle effect start id=0x23a") == NITRO_OTEL_SEV_TRACE);
    assert(NitroOtel_InferSeverity("battle.sprite", "battle sprite remove slot=1") == NITRO_OTEL_SEV_TRACE);
    assert(NitroOtel_InferSeverity("input.analog", "circle_pad move (80,-40) dir=down_right") == NITRO_OTEL_SEV_TRACE);

    /* DEBUG: routine engine internals & battle step details */
    assert(NitroOtel_InferSeverity("pak", "resident set filled: 4096 KB") == NITRO_OTEL_SEV_DEBUG);
    assert(NitroOtel_InferSeverity("input.button", "button press [A] (held=A src=physical)") == NITRO_OTEL_SEV_DEBUG);
    assert(NitroOtel_InferSeverity("input.touch", "touch down ds=(128,96) raw=(160,120) src=physical") == NITRO_OTEL_SEV_DEBUG);
    assert(NitroOtel_InferSeverity("game.position", "player moved zone=439 tile=(14,0,22)") == NITRO_OTEL_SEV_DEBUG);
    assert(NitroOtel_InferSeverity("compose", "upper screen at 400 x 240") == NITRO_OTEL_SEV_DEBUG);
    assert(NitroOtel_InferSeverity("capture", "the clean wide GPU capture copied for an effect (320x192)") == NITRO_OTEL_SEV_DEBUG);
    assert(NitroOtel_InferSeverity("capture", "the captured screen's VRAM written over: the screen's copy dropped") == NITRO_OTEL_SEV_DEBUG);
    assert(NitroOtel_InferSeverity("game.script", "field script started zone=439 script=104") == NITRO_OTEL_SEV_DEBUG);
    assert(NitroOtel_InferSeverity("battle.combat", "hp subtract mon=1 dmg=24 hp=12/36") == NITRO_OTEL_SEV_DEBUG);
    /* Zero-error / zero-lost status messages must NOT trigger false ERROR/WARN */
    assert(NitroOtel_InferSeverity("gx3d", "0 stack errors, lost: 0, 0 dropped") == NITRO_OTEL_SEV_DEBUG);

    /* INFO: lifecycle & gameplay milestones */
    assert(NitroOtel_InferSeverity("pokebw2", "using RomFS data pack romfs:/game.pak") == NITRO_OTEL_SEV_INFO);
    assert(NitroOtel_InferSeverity("game.item", "item gained id=17 delta=+1 total=5") == NITRO_OTEL_SEV_INFO);
    assert(NitroOtel_InferSeverity("battle.lifecycle", "battle started (wild single)") == NITRO_OTEL_SEV_INFO);
    assert(NitroOtel_InferSeverity("battle.action", "action chosen client=0 slot=0: fight move=53 target=1") == NITRO_OTEL_SEV_INFO);
    assert(NitroOtel_InferSeverity("options", "loaded ARCHIVE_SAVEDATA:/settings.bin (64 bytes)") == NITRO_OTEL_SEV_INFO);
    assert(NitroOtel_InferSeverity("options", "fps_60 1") == NITRO_OTEL_SEV_DEBUG);

    /* WARN: recoverable fallbacks, resource pressure, disconnects, anomalies */
    assert(NitroOtel_InferSeverity("hitch", "late") == NITRO_OTEL_SEV_WARN);
    assert(NitroOtel_InferSeverity("save", "Title ARCHIVE_SAVEDATA read/init failed (-1), falling back to SD") == NITRO_OTEL_SEV_WARN);
    assert(NitroOtel_InferSeverity("options", "settings.bin CRC mismatch; using defaults") == NITRO_OTEL_SEV_WARN);
    assert(NitroOtel_InferSeverity("livesync", "Wi-Fi lost; resetting sockets") == NITRO_OTEL_SEV_WARN);
    assert(NitroOtel_InferSeverity("livesync", "cloud mirror disconnected on send") == NITRO_OTEL_SEV_WARN);
    assert(NitroOtel_InferSeverity("gx3d", "a sun shadow matrix isn't finite: no shadows on this scene") == NITRO_OTEL_SEV_WARN);

    /* ERROR: true failures */
    assert(NitroOtel_InferSeverity("audio", "failed to init") == NITRO_OTEL_SEV_ERROR);
    assert(NitroOtel_InferSeverity("linkroom", "connect(relay:443) timed out") == NITRO_OTEL_SEV_ERROR);
    assert(NitroOtel_InferSeverity("capture", "could not write /shot.png") == NITRO_OTEL_SEV_ERROR);
    assert(NitroOtel_InferSeverity("pokebw2", "required data pack missing: game.pak") == NITRO_OTEL_SEV_ERROR);

    /* Semantic eventName mappings */
    assert(strcmp(NitroOtel_InferEventName("nitro", "overlay ov167 loaded"), "bw2.overlay.load") == 0);
    assert(strcmp(NitroOtel_InferEventName("crash", "CRASH: data abort"), "bw2.crash") == 0);
    assert(strcmp(NitroOtel_InferEventName("game.item", "item gained"), "bw2.game.item") == 0);
    assert(strcmp(NitroOtel_InferEventName("battle.action", "action chosen"), "bw2.battle.action") == 0);
    assert(strcmp(NitroOtel_InferEventName("battle.move", "move used"), "bw2.battle.move") == 0);
    assert(strcmp(NitroOtel_InferEventName("battle.mega", "mega transform"), "bw2.battle.mega") == 0);
    assert(strcmp(NitroOtel_InferEventName("game.nuzlocke", "nuzlocke pokemon died"), "bw2.game.nuzlocke") == 0);
    assert(strcmp(NitroOtel_InferEventName("game.position", "player moved"), "bw2.game.position") == 0);
    assert(strcmp(NitroOtel_InferEventName("input.button", "button press"), "bw2.input.button") == 0);
    assert(strcmp(NitroOtel_InferEventName("input.touch", "touch down"), "bw2.input.touch") == 0);
    assert(strcmp(NitroOtel_InferEventName("input.analog", "circle_pad engage"), "bw2.input.analog") == 0);
    assert(strcmp(NitroOtel_InferEventName("input.hardware", "3ds lid closed"), "bw2.input.hardware") == 0);

    /* 2. Histogram calculation */
    double samples[10] = { 16.6, 16.7, 16.7, 16.7, 16.8, 16.7, 33.4, 16.7, 16.6, 50.2 };
    NitroOtelHistogram hist;
    NitroOtel_HistogramCompute(&hist, samples, 10, 0);
    assert(hist.count == 10);
    assert(hist.minVal > 16.5 && hist.minVal < 16.7);
    assert(hist.maxVal > 50.1 && hist.maxVal < 50.3);
    uint64_t bsum = 0;
    for (int i = 0; i < NITRO_OTEL_HIST_BUCKETS; i++) bsum += hist.bucketCounts[i];
    assert(bsum == 10);

    /* 3. OTLP/JSON serialization for Logs, Spans, Metrics */
    NitroOtelResource res;
    memset(&res, 0, sizeof(res));
    strcpy(res.serviceName, "bw2-3ds");
    strcpy(res.serviceNamespace, "pokebw-3ds");
    strcpy(res.instanceId, "0123456789abcdef");
    strcpy(res.variant, "boundless-b2");
    strcpy(res.buildVariant, "bb2_vol1");
    strcpy(res.deviceModel, "New 3DS");
    strcpy(res.buildProfile, "release");
    strcpy(res.pakSource, "romfs");

    NitroOtelContext octx;
    memset(&octx, 0, sizeof(octx));
    octx.hasGame = 1;
    octx.hasRuntime = 1;
    octx.game.inGame = 1;
    octx.game.zoneId = 439; /* ZONE_ASPERTIA_CITY */
    octx.game.zoneParentId = 439;
    octx.game.zoneAreaId = 12;
    octx.game.zonePlaceNameId = 114;
    octx.game.playerTileX = 14;
    octx.game.playerTileY = 0;
    octx.game.playerTileZ = 22;
    octx.game.playerPosX = (14 << 16) + 2048; /* 224.5 world units */
    octx.game.playerPosY = 0;
    octx.game.playerPosZ = (22 << 16) + 4096; /* 353.0 world units */
    octx.game.facing = 1;
    octx.game.playerRotation = 16384;
    octx.game.moveMode = 1; /* bike */
    octx.game.weatherId = 2; /* rain */
    octx.game.season = 2; /* autumn */
    octx.game.timeOfDay = 2; /* evening */
    octx.game.clockHour = 14;
    octx.game.clockMinute = 37;
    octx.game.clockValid = 1;
    octx.game.difficulty = 2; /* challenge */
    octx.game.partyCount = 6;
    octx.game.bgmId = 1085;
    octx.game.scriptId = 104;
    octx.game.fieldActorTotal = 9;
    octx.game.fieldActorVisible = 4;
    strcpy(octx.game.fieldSprites, "m0,m12,m45");
    octx.game.battleActive = 1;
    octx.game.battleKind = 2;
    octx.game.battleStyle = 0;
    octx.game.battleOppCount = 2;
    octx.game.battleSpriteCount = 2;
    strcpy(octx.game.battleSprites, "P0:495,E1:669");
    octx.game.battleMoveActive = 1;
    octx.game.battleMoveId = 53; /* Flamethrower */
    octx.game.battleMoveAttacker = 0;
    octx.game.battleMoveTarget = 1;
    strcpy(octx.game.scene, "battle");
    strcpy(octx.game.overlays, "ov168,ov167,ov010");
    octx.runtime.speedMultiplier = 4.0;
    octx.runtime.fastForward = 1;
    octx.runtime.composeEveryVblanks = 2;
    octx.runtime.remaster = 1;
    octx.runtime.wide = 1;
    octx.runtime.wide800 = 1;
    octx.runtime.fps60 = 1;
    octx.runtime.smooth3d = 1;
    octx.runtime.spriteCrisp = 0;
    octx.runtime.filter2d = 4;
    octx.runtime.filter3d = 4;
    octx.runtime.stereoEnabled = 1;
    octx.runtime.stereoSlider = 0.75;
    octx.runtime.stereoActive = 1;
    octx.runtime.oamEngineASprites = 18;
    octx.runtime.oamEngineBSprites = 7;
    octx.runtime.batteryLevel = 4;
    octx.runtime.batteryCharging = 1;
    octx.runtime.wifiStrength = 3;
    octx.runtime.livesyncEnabled = 1;
    octx.runtime.livesyncClients = 1;
    strcpy(octx.runtime.pakSource, "romfs");

    uint8_t tid[16], sidParent[8], sidChild[8];
    NitroOtel_GenTraceId(tid, 12345ULL, 67890ULL);
    NitroOtel_GenSpanId(sidParent, 11111ULL);
    NitroOtel_GenSpanId(sidChild, 22222ULL);

    static uint8_t binBuf[8192];
    size_t n;

    n = NitroOtel_EncodeBinResource(binBuf, sizeof(binBuf), 1, &res);
    assert(n > 0);
    emit_hex("RES", binBuf, n);

    NitroOtelLogRecord logs[2];
    memset(logs, 0, sizeof(logs));
    logs[0].seq = 1;
    logs[0].timeUnixNano = 1700000001000000000ULL;
    logs[0].observedTimeUnixNano = 1700000001000000500ULL;
    logs[0].severityNumber = NITRO_OTEL_SEV_INFO;
    logs[0].frame = 714;
    logs[0].vblank = 720;
    strcpy(logs[0].threadName, "game");
    strcpy(logs[0].subsystem, "nitro");
    strcpy(logs[0].body, "overlay ov167 loaded \"quoted\"\nline2");
    memcpy(logs[0].traceId, tid, 16);
    memcpy(logs[0].spanId, sidParent, 8);
    logs[0].ctx.valid = 1;
    logs[0].ctx.inGame = 1;
    logs[0].ctx.zoneId = 439;
    logs[0].ctx.zoneParentId = 439;
    logs[0].ctx.zoneAreaId = 12;
    logs[0].ctx.tileX = 14;
    logs[0].ctx.tileY = 0;
    logs[0].ctx.tileZ = 22;
    logs[0].ctx.posX = (14 << 16) + 2048;
    logs[0].ctx.posY = 0;
    logs[0].ctx.posZ = (22 << 16) + 4096;
    logs[0].ctx.facing = 1;
    logs[0].ctx.moveMode = 1;
    logs[0].ctx.weatherId = 2;
    logs[0].ctx.fastForward = 1;
    strcpy(logs[0].ctx.scene, "overworld");
    NitroOtel_AttrBool(&logs[0].attrs[0], "battle.fast", 1);
    NitroOtel_AttrInt(&logs[0].attrs[1], "game.item.id", 17);
    NitroOtel_AttrInt(&logs[0].attrs[2], "game.pokemon.species", 495);
    logs[0].attrCount = 3;

    logs[1].seq = 2;
    logs[1].timeUnixNano = 1700000002000000000ULL;
    logs[1].severityNumber = NITRO_OTEL_SEV_ERROR;
    logs[1].frame = 1709;
    logs[1].vblank = 1715;
    strcpy(logs[1].threadName, "gpu");
    strcpy(logs[1].subsystem, "capture");
    strcpy(logs[1].body, "capture failed");
    n = NitroOtel_EncodeBinLog(binBuf, sizeof(binBuf), &logs[0]);
    assert(n > 0);
    emit_hex("LOG0", binBuf, n);
    n = NitroOtel_EncodeBinLog(binBuf, sizeof(binBuf), &logs[1]);
    assert(n > 0);
    emit_hex("LOG1", binBuf, n);

    NitroOtelSpanRecord spans[2];
    memset(spans, 0, sizeof(spans));
    spans[0].seq = 1;
    memcpy(spans[0].traceId, tid, 16);
    memcpy(spans[0].spanId, sidParent, 8);
    spans[0].kind = NITRO_OTEL_SPAN_INTERNAL;
    spans[0].statusCode = NITRO_OTEL_STATUS_ERROR;
    spans[0].frame = 2000;
    spans[0].vblank = 2005;
    spans[0].startTimeUnixNano = 1700000003000000000ULL;
    spans[0].endTimeUnixNano   = 1700000003048500000ULL;
    strcpy(spans[0].threadName, "game");
    strcpy(spans[0].name, "bw2.game.stall");
    strcpy(spans[0].statusMessage, "game frame exceeded stall threshold");
    spans[0].ctx.valid = 1;
    spans[0].ctx.inGame = 1;
    spans[0].ctx.zoneId = 439;
    spans[0].ctx.zoneParentId = 439;
    spans[0].ctx.zoneAreaId = 12;
    spans[0].ctx.tileX = 14;
    spans[0].ctx.tileY = 0;
    spans[0].ctx.tileZ = 22;
    spans[0].ctx.posX = (14 << 16) + 2048;
    spans[0].ctx.posY = 0;
    spans[0].ctx.posZ = (22 << 16) + 4096;
    spans[0].ctx.facing = 1;
    spans[0].ctx.moveMode = 1;
    spans[0].ctx.weatherId = 2;
    spans[0].ctx.season = 2;
    spans[0].ctx.timeOfDay = 2;
    spans[0].ctx.clockHour = 14;
    spans[0].ctx.clockMinute = 37;
    spans[0].ctx.clockValid = 1;
    spans[0].ctx.bgmId = 1085;
    spans[0].ctx.battleActive = 1;
    spans[0].ctx.battleKind = 2;
    spans[0].ctx.battleStyle = 0;
    spans[0].ctx.battleMoveActive = 1;
    spans[0].ctx.battleMoveId = 53;
    spans[0].ctx.battleSpriteCount = 2;
    spans[0].ctx.oamEngineA = 18;
    spans[0].ctx.oamEngineB = 7;
    strcpy(spans[0].ctx.sprites, "P0:495,E1:669");
    strcpy(spans[0].ctx.overlays, "ov168,ov167,ov010");
    spans[0].ctx.fastForward = 1;
    spans[0].ctx.speedTenths = 40;
    spans[0].ctx.stereoActive = 1;
    spans[0].ctx.smooth3d = 1;
    spans[0].ctx.wide = 1;
    spans[0].ctx.fps60 = 1;
    spans[0].ctx.batteryLevel = 4;
    strcpy(spans[0].ctx.scene, "overworld");
    NitroOtel_AttrDbl(&spans[0].attrs[0], "stall.duration_ms", 48.5);
    NitroOtel_AttrInt(&spans[0].attrs[1], "fs.reads", 12);
    spans[0].attrCount = 2;
    spans[0].eventCount = 1;
    spans[0].events[0].timeUnixNano = 1700000003010000000ULL;
    strcpy(spans[0].events[0].name, "pak.cache_miss");
    NitroOtel_AttrStr(&spans[0].events[0].attrs[0], "file.path", "a/0/1/2");
    spans[0].events[0].attrCount = 1;

    spans[1].seq = 2;
    memcpy(spans[1].traceId, tid, 16);
    memcpy(spans[1].spanId, sidChild, 8);
    memcpy(spans[1].parentSpanId, sidParent, 8);
    spans[1].kind = NITRO_OTEL_SPAN_INTERNAL;
    spans[1].statusCode = NITRO_OTEL_STATUS_UNSET;
    strcpy(spans[1].statusMessage, "ignored for UNSET");
    spans[1].frame = 2000;
    spans[1].vblank = 2005;
    spans[1].startTimeUnixNano = 1700000003005000000ULL;
    spans[1].endTimeUnixNano   = 1700000003015000000ULL;
    strcpy(spans[1].threadName, "gpu");
    strcpy(spans[1].name, "bw2.gpu.pass");
    NitroOtel_AttrStr(&spans[1].attrs[0], "gpu.part", "3D opaque");
    spans[1].attrCount = 1;
    n = NitroOtel_EncodeBinSpan(binBuf, sizeof(binBuf), &spans[0]);
    assert(n > 0);
    emit_hex("SPAN0", binBuf, n);
    n = NitroOtel_EncodeBinSpan(binBuf, sizeof(binBuf), &spans[1]);
    assert(n > 0);
    emit_hex("SPAN1", binBuf, n);

    NitroOtelMetricsSnapshot snap;
    memset(&snap, 0, sizeof(snap));
    snap.seq = 5;
    snap.startTimeUnixNano       = 1700000000000000000ULL;
    snap.windowStartTimeUnixNano = 1700000002000000000ULL;
    snap.timeUnixNano            = 1700000004000000000ULL;
    snap.context = octx;
    snap.perf.pakPrefetched = 19;
    snap.perf.pakPrefetchUsed = 13;
    snap.perf.pakDemandMisses = 5;
    snap.perf.pakWarmReads = 21;
    snap.perf.frame = 4441;
    snap.perf.vblank = 4450;
    snap.perf.windowSeconds = 2.0;
    snap.perf.remaster = 1;
    snap.perf.hasGeo = 1;
    snap.perf.geoCore = 3;
    snap.perf.gpuCore = 0;
    snap.perf.gameFps = 239.4;
    snap.perf.gameFrameMs = 1.6;
    snap.perf.gameReadWaitMs = 0.0;
    snap.perf.speedMultiplier = 4.0;
    snap.perf.speedComposeEvery = 2;
    snap.perf.mixedSpeed = 1;
    snap.perf.displayFps = 29.9;
    snap.perf.displayBuildMs = 4.2;
    snap.perf.displayGpuMs = 6.1;
    snap.perf.displayUpperPresentDroppedDelta = 0;
    snap.perf.gameFrameIntervals = hist;
    snap.perf.lcdUpperIntervals = hist;
    /* Leave lcdLowerIntervals empty (count=0) to verify OTLP spec omits min/max on empty histograms */
    memset(&snap.perf.lcdLowerIntervals, 0, sizeof(snap.perf.lcdLowerIntervals));
    snap.perf.hasMemory = 1;
    snap.perf.linearFreeBytes = 9 * 1024 * 1024;
    snap.perf.linearTotalBytes = 32 * 1024 * 1024;
    snap.perf.heapUsedBytes = 12 * 1024 * 1024;
    snap.perf.heapTotalBytes = 64 * 1024 * 1024;
    snap.perf.drawerCount = 1;
    snap.perf.drawers[0].active = 1;
    snap.perf.drawers[0].core = 2;
    strcpy(snap.perf.drawers[0].screen, "upper");
    snap.perf.drawers[0].fps = 59.8;
    snap.perf.audioCpuRatio = 0.08;
    snap.perf.audioUnderrunsTotal = 0;
    snap.totalGameStalls = 1;
    snap.totalInputButtons = 42;
    snap.totalInputTaps = 9;
    snap.totalPlayerSteps = 17;
    snap.sessionEx.valid = 1;
    snap.sessionEx.timeUnixNano = 1700000003048500000ULL;
    snap.sessionEx.dblVal = 1.6;
    memcpy(snap.sessionEx.traceId, tid, 16);
    memcpy(snap.sessionEx.spanId, sidParent, 8);
    snap.gameEx.valid = 1;
    snap.gameEx.timeUnixNano = 1700000003048500000ULL;
    snap.gameEx.dblVal = 48.5;
    memcpy(snap.gameEx.traceId, tid, 16);
    memcpy(snap.gameEx.spanId, sidParent, 8);
    snap.displayEx.valid = 1;
    snap.displayEx.timeUnixNano = 1700000003015000000ULL;
    snap.displayEx.dblVal = 10.0;
    memcpy(snap.displayEx.traceId, tid, 16);
    memcpy(snap.displayEx.spanId, sidChild, 8);
    snap.otelLogsEmitted = 2;
    snap.otelSpansEmitted = 2;
    snap.otelMetricsEmitted = 5;
    /* Verify NaN sanitization never emits invalid JSON */
    snap.perf.geoBusyRatio = NAN;
    n = NitroOtel_EncodeBinMetrics(binBuf, sizeof(binBuf), &snap);
    assert(n > 0);
    emit_hex("METRICS", binBuf, n);
    snap.shadow.prepares = 2;
    snap.shadow.maps = 1;
    snap.shadow.views = 4;
    snap.shadow.ms[NITRO_SHADOW_SETUP] = 0.5;
    snap.shadow.ms[NITRO_SHADOW_MAP] = 0.3;
    snap.shadow.ms[NITRO_SHADOW_WORLD] = 0.25;
    n = NitroOtel_EncodeBinMetrics(binBuf, sizeof(binBuf), &snap);
    assert(n > 0);
    emit_hex("SHADOW", binBuf, n);

    {
        NitroOtelResource v3res = res;
        strcpy(v3res.variant, "unwritten");
        v3res.buildVariant[0] = '\0';
        n = NitroOtel_EncodeBinResource(binBuf, sizeof(binBuf), 1, &v3res);
        assert(n > 0);
        emit_hex("RES_UNWRITTEN", binBuf, n);

        NitroOtelResource v1res = res;
        strcpy(v1res.variant, "boundless-b2");
        strcpy(v1res.buildVariant, "bb2_vol1");
        n = NitroOtel_EncodeBinResource(binBuf, sizeof(binBuf), 1, &v1res);
        assert(n > 0);
        emit_hex("RES_VOL1", binBuf, n);

        NitroOtelResource vanRes = res;
        strcpy(vanRes.variant, "black2");
        vanRes.buildVariant[0] = '\0';
        n = NitroOtel_EncodeBinResource(binBuf, sizeof(binBuf), 1, &vanRes);
        assert(n > 0);
        emit_hex("RES_BLACK2", binBuf, n);

        NitroOtelResource w2Res = res;
        strcpy(w2Res.variant, "white2");
        w2Res.buildVariant[0] = '\0';
        n = NitroOtel_EncodeBinResource(binBuf, sizeof(binBuf), 1, &w2Res);
        assert(n > 0);
        emit_hex("RES_WHITE2", binBuf, n);
    }

    return 0;
}
''')
        cls.binary = cls.tmp / 'otel_harness'
        subprocess.run(
            ['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
             f'-DNITRO_OTEL_BUILD_VERSION="{TEST_COMMIT_HASH}"',
             f'-I{INC}', str(OTEL_PROTO_C), str(harness), '-lm', '-o', str(cls.binary)],
            check=True,
        )
        cls.lines = subprocess.run([str(cls.binary)], capture_output=True, text=True, check=True).stdout.splitlines()

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_shadow_pacing_keeps_isolated_misses_and_skips_fast_forward(self):
        good = {'bw2.shadow.views': 120, 'bw2.game.fps': 59.83, 'bw2.speed.multiplier': 1,
                'bw2.display.lcd_upper_p95_ms': 16.72, 'bw2.display.lcd_upper_max_ms': 16.75}
        late = {**good, 'bw2.display.lcd_upper_max_ms': 33.42, 'bw2.display.upper_present_dropped_window': 1}
        windows = [good, late, {**late, 'bw2.speed.multiplier': 4}, {**late, 'bw2.game.fps': 173}]
        self.assertEqual(otel_tool.shadow_pacing(windows), {
            'windows': 2, 'worst_p95_ms': 16.72, 'max_ms': 33.42, 'late_windows': 1, 'dropped': 1,
        })
        self.assertEqual(otel_tool.shadow_pacing([{**late, 'bw2.shadow.views': 0}]), {})

    def test_shadow_timings_only_with_samples(self):
        raw = {tag: bytes.fromhex(data) for tag, data in (line.split(':', 1) for line in self.lines)}
        base = otel_tool.parse_otel_telemetry(raw['RES'] + raw['METRICS'])
        self.assertNotIn('shadow_timings', base)
        self.assertLess(len(raw['SHADOW']), 2048)
        self.assertEqual(len(raw['SHADOW']) - len(raw['METRICS']), 92)
        parsed = otel_tool.parse_otel_telemetry(raw['RES'] + raw['SHADOW'])
        result = parsed['shadow_timings']
        self.assertEqual((result['prepares'], result['maps'], result['views']), (2, 1, 4))
        self.assertEqual((result['setup_ms'], result['map_ms'], result['world_ms']), (0.5, 0.3, 0.25))
        windows = parsed['_metric_windows'] + [{'bw2.shadow.maps': 3, 'bw2.shadow.map_ms': 0.1}]
        self.assertEqual(otel_tool.shadow_timings(windows)['map_ms'], 0.15)

    def test_otlp_json_logs_spans_metrics_and_python_parser(self):
        raw_by_tag = {}
        for line in self.lines:
            tag, payload = line.split(':', 1)
            raw_by_tag[tag] = bytes.fromhex(payload)

        # Compact binary size assertions (huge reduction vs raw OTLP/JSON)
        self.assertLess(len(raw_by_tag['METRICS']), 2048, 'binary B2OT metrics record must be < 2 KB')
        self.assertLess(len(raw_by_tag['LOG0']), 512)
        self.assertLess(len(raw_by_tag['SPAN0']), 640)

        def decode_one(res_bytes: bytes, *rec_bytes: bytes) -> list[dict]:
            return otel_tool.decode_otel_bin(res_bytes + b''.join(rec_bytes))

        logs_envs = decode_one(raw_by_tag['RES'], raw_by_tag['LOG0'], raw_by_tag['LOG1'])
        self.assertEqual(len(logs_envs), 2)
        # Merge logRecords across the two per-record OTLP/JSON envelopes for validation
        rl = logs_envs[0]['resourceLogs'][0]
        recs = [e['resourceLogs'][0]['scopeLogs'][0]['logRecords'][0] for e in logs_envs]

        self.assertEqual(rl['schemaUrl'], 'https://opentelemetry.io/schemas/1.29.0')
        self.assertEqual(rl['scopeLogs'][0]['schemaUrl'], 'https://opentelemetry.io/schemas/1.29.0')
        res_attrs = otel_tool.attrs_to_dict(rl['resource']['attributes'])
        self.assertEqual(res_attrs['service.name'], 'bw2-3ds')
        self.assertEqual(res_attrs['service.version'], TEST_COMMIT_HASH)
        self.assertEqual(res_attrs['deployment.environment.name'], 'release')
        self.assertEqual(res_attrs['session.id'], '0123456789abcdef')
        self.assertEqual(res_attrs['rum.sessionId'], '0123456789abcdef')
        self.assertEqual(res_attrs['os.type'], 'nintendo_3ds')
        self.assertEqual(res_attrs['os.name'], 'Nintendo 3DS Horizon OS')
        self.assertEqual(res_attrs['host.arch'], 'arm32')
        self.assertEqual(res_attrs['device.manufacturer'], 'Nintendo')
        self.assertEqual(res_attrs['device.model.identifier'], 'KTR')
        self.assertEqual(res_attrs['process.executable.name'], 'bb2_vol1.elf')
        self.assertEqual(res_attrs['game.variant'], 'bb2_vol1')
        self.assertEqual(res_attrs['build.variant'], 'bb2_vol1')
        self.assertEqual(res_attrs['storage.pak.source'], 'romfs')

        v3_attrs = otel_tool.attrs_to_dict(
            decode_one(raw_by_tag['RES_UNWRITTEN'], raw_by_tag['LOG0'])[0]['resourceLogs'][0]['resource']['attributes']
        )
        self.assertEqual(v3_attrs['game.variant'], 'unwritten')
        self.assertEqual(v3_attrs['build.variant'], 'unwritten')
        self.assertEqual(v3_attrs['process.executable.name'], 'unwritten.elf')

        v1_attrs = otel_tool.attrs_to_dict(
            decode_one(raw_by_tag['RES_VOL1'], raw_by_tag['LOG0'])[0]['resourceLogs'][0]['resource']['attributes']
        )
        self.assertEqual(v1_attrs['game.variant'], 'bb2_vol1')
        self.assertEqual(v1_attrs['build.variant'], 'bb2_vol1')
        self.assertEqual(v1_attrs['process.executable.name'], 'bb2_vol1.elf')

        b2_attrs = otel_tool.attrs_to_dict(
            decode_one(raw_by_tag['RES_BLACK2'], raw_by_tag['LOG0'])[0]['resourceLogs'][0]['resource']['attributes']
        )
        self.assertEqual(b2_attrs['game.variant'], 'black-2')
        self.assertEqual(b2_attrs['build.variant'], 'black-2')
        self.assertEqual(b2_attrs['process.executable.name'], 'black-2.elf')

        w2_attrs = otel_tool.attrs_to_dict(
            decode_one(raw_by_tag['RES_WHITE2'], raw_by_tag['LOG0'])[0]['resourceLogs'][0]['resource']['attributes']
        )
        self.assertEqual(w2_attrs['game.variant'], 'white-2')
        self.assertEqual(w2_attrs['build.variant'], 'white-2')
        self.assertEqual(w2_attrs['process.executable.name'], 'white-2.elf')
        self.assertEqual(res_attrs['telemetry.sdk.name'], 'nitro-otel-c')
        self.assertEqual(res_attrs['telemetry.sdk.version'], TEST_COMMIT_HASH)
        self.assertEqual(rl['scopeLogs'][0]['scope']['version'], TEST_COMMIT_HASH)
        # Static InstrumentationScope (no dynamic scope.attributes dropped by ClickHouse)
        self.assertNotIn('attributes', rl['scopeLogs'][0]['scope'])
        self.assertEqual(len(recs), 2)
        self.assertEqual(recs[0]['severityText'], 'INFO')
        self.assertEqual(recs[0]['severityNumber'], 9)
        self.assertEqual(recs[0]['eventName'], 'bw2.overlay.load')
        self.assertEqual(recs[0]['flags'], 1)
        self.assertEqual(len(recs[0]['traceId']), 32)
        self.assertEqual(len(recs[0]['spanId']), 16)
        self.assertNotIn('flags', recs[1])
        self.assertEqual(recs[0]['body']['stringValue'], 'overlay ov167 loaded "quoted"\nline2')
        log0_attrs = otel_tool.attrs_to_dict(recs[0]['attributes'])
        self.assertEqual(log0_attrs['session.id'], '0123456789abcdef')
        self.assertEqual(log0_attrs['thread.name'], 'game')
        self.assertEqual(log0_attrs['game.scene'], 'overworld')
        self.assertEqual(log0_attrs['game.zone.id'], 439)
        self.assertEqual(log0_attrs['game.weather'], 'rain')
        self.assertTrue(log0_attrs['speed.fast_forward'])
        log1_attrs = otel_tool.attrs_to_dict(recs[1]['attributes'])
        self.assertEqual(log1_attrs['thread.name'], 'gpu')
        self.assertEqual(log1_attrs['error.type'], 'capture')

        # Spans OTLP/JSON v1 structure + OTel Trace Spec & SemConv
        spans_envs = decode_one(raw_by_tag['RES'], raw_by_tag['SPAN0'], raw_by_tag['SPAN1'])
        rs = spans_envs[0]['resourceSpans'][0]
        spans = [e['resourceSpans'][0]['scopeSpans'][0]['spans'][0] for e in spans_envs]
        self.assertEqual(rs['schemaUrl'], 'https://opentelemetry.io/schemas/1.29.0')
        self.assertEqual(rs['scopeSpans'][0]['schemaUrl'], 'https://opentelemetry.io/schemas/1.29.0')
        self.assertEqual(rs['scopeSpans'][0]['scope']['version'], TEST_COMMIT_HASH)
        self.assertNotIn('attributes', rs['scopeSpans'][0]['scope'])
        self.assertEqual(len(spans), 2)
        self.assertEqual(spans[0]['name'], 'bw2.game.stall')
        self.assertEqual(spans[0]['flags'], 1)
        self.assertEqual(spans[0]['status']['code'], 2)
        self.assertEqual(spans[0]['status']['message'], 'game frame exceeded stall threshold')
        # UNSET span must not carry status.message per OTel Trace Spec
        self.assertEqual(spans[1]['status']['code'], 0)
        self.assertNotIn('message', spans[1]['status'])
        self.assertEqual(spans[1]['flags'], 1)
        self.assertEqual(spans[1]['parentSpanId'], spans[0]['spanId'])
        self.assertEqual(spans[1]['traceId'], spans[0]['traceId'])
        self.assertEqual(spans[0]['events'][0]['name'], 'pak.cache_miss')
        ev0_attrs = otel_tool.attrs_to_dict(spans[0]['events'][0]['attributes'])
        self.assertEqual(ev0_attrs['file.path'], 'a/0/1/2')
        span0_attrs = otel_tool.attrs_to_dict(spans[0]['attributes'])
        self.assertEqual(span0_attrs['session.id'], '0123456789abcdef')
        self.assertEqual(span0_attrs['thread.name'], 'game')
        self.assertEqual(span0_attrs['error.type'], 'game_stall')
        span1_attrs = otel_tool.attrs_to_dict(spans[1]['attributes'])
        self.assertEqual(span1_attrs['session.id'], '0123456789abcdef')
        self.assertEqual(span1_attrs['thread.name'], 'gpu')
        self.assertNotIn('error.type', span1_attrs)
        # Verify Log <-> Trace correlation: log[0] shares traceId + spanId with span[0]
        self.assertEqual(recs[0]['traceId'], spans[0]['traceId'])
        self.assertEqual(recs[0]['spanId'], spans[0]['spanId'])
        self.assertEqual(span0_attrs['game.zone.id'], 439)
        self.assertEqual(span0_attrs['game.player.x'], 14)
        self.assertEqual(span0_attrs['game.player.z'], 22)
        self.assertEqual(span0_attrs['game.player.move_mode'], 'bike')
        self.assertEqual(span0_attrs['game.weather'], 'rain')
        self.assertEqual(span0_attrs['game.season'], 'autumn')
        self.assertEqual(span0_attrs['game.time_of_day'], 'evening')
        self.assertEqual(span0_attrs['game.clock.time'], '14:37')
        self.assertEqual(span0_attrs['audio.bgm.id'], 1085)
        self.assertEqual(span0_attrs['game.sprites'], 'P0:495,E1:669')
        self.assertEqual(span0_attrs['game.overlays'], 'ov168,ov167,ov010')
        self.assertEqual(span0_attrs['game.battle.move_id'], 53)
        self.assertEqual(span0_attrs['gfx.oam.engine_a_sprites'], 18)
        self.assertEqual(span0_attrs['gfx.oam.engine_b_sprites'], 7)
        self.assertTrue(span0_attrs['gfx.stereo_active'])
        self.assertTrue(span0_attrs['speed.fast_forward'])

        # Metrics OTLP/JSON v1 structure decoded from compact binary B2OT
        metrics_obj = decode_one(raw_by_tag['RES'], raw_by_tag['METRICS'])[0]
        rm0 = metrics_obj['resourceMetrics'][0]
        self.assertEqual(rm0['schemaUrl'], 'https://opentelemetry.io/schemas/1.29.0')
        sm0 = rm0['scopeMetrics'][0]
        self.assertEqual(sm0['schemaUrl'], 'https://opentelemetry.io/schemas/1.29.0')
        self.assertEqual(sm0['scope']['version'], TEST_COMMIT_HASH)
        self.assertNotIn('attributes', sm0['scope'])
        metrics = {m['name']: m for m in sm0['metrics']}
        self.assertIn('bw2.game.frame', metrics)
        self.assertIn('sum', metrics['bw2.game.frame'])
        self.assertEqual(metrics['bw2.game.frame']['sum']['aggregationTemporality'], 2)
        self.assertEqual(metrics['bw2.game.frame']['sum']['dataPoints'][0]['startTimeUnixNano'], '1700000000000000000')
        # Verify Metric <-> Trace correlation via OTLP/JSON v1 exemplars
        frame_ex = metrics['bw2.game.frame']['sum']['dataPoints'][0]['exemplars']
        self.assertEqual(len(frame_ex), 1)
        self.assertEqual(frame_ex[0]['traceId'], spans[0]['traceId'])
        self.assertEqual(frame_ex[0]['spanId'], spans[0]['spanId'])
        self.assertEqual(frame_ex[0]['asDouble'], 48.5)
        disp_ex = metrics['bw2.display.fps']['gauge']['dataPoints'][0]['exemplars']
        self.assertEqual(len(disp_ex), 1)
        self.assertEqual(disp_ex[0]['traceId'], spans[1]['traceId'])
        self.assertEqual(disp_ex[0]['spanId'], spans[1]['spanId'])
        stall_ex = metrics['bw2.stall.game_count']['sum']['dataPoints'][0]['exemplars']
        self.assertEqual(stall_ex[0]['traceId'], spans[0]['traceId'])
        self.assertIn('sum', metrics['bw2.otel.sd_flush_ms_total'])
        self.assertEqual(metrics['bw2.otel.sd_flush_ms_total']['sum']['aggregationTemporality'], 2)
        self.assertEqual(metrics['bw2.display.late_frames']['sum']['aggregationTemporality'], 1)
        self.assertEqual(metrics['bw2.display.late_frames']['sum']['dataPoints'][0]['startTimeUnixNano'], '1700000002000000000')
        self.assertIn('bw2.display.vblank', metrics)
        self.assertIn('bw2.display.fps', metrics)
        self.assertIn('bw2.game.fps', metrics)
        self.assertIn('bw2.display.lcd_upper_interval_ms', metrics)
        self.assertIn('bw2.display.lcd_upper_p95_ms', metrics)
        self.assertEqual(metrics['bw2.display.upper_idle']['gauge']['dataPoints'][0]['asDouble'], 0)
        idle = {'bw2.display.upper_idle': 1, 'bw2.display.fps': 32, 'bw2.display.lcd_upper_p95_ms': 1003}
        self.assertFalse(otel_tool.find_fps_dips({'_metric_windows': [idle]}))
        dropped = {**idle, 'bw2.display.upper_present_dropped_window': 1}
        self.assertTrue(otel_tool.find_fps_dips({'_metric_windows': [dropped]}))
        self.assertIn('bw2.display.lcd_upper_max_ms', metrics)
        self.assertIn('bw2.stall.game_count', metrics)
        for name, value in [('prefetch_blocks', 19), ('prefetch_blocks_used', 13),
                            ('demand_misses', 5), ('warm_reads', 21)]:
            point = metrics['bw2.pak.' + name]['sum']['dataPoints'][0]
            self.assertEqual(int(point['asInt']), value)
        self.assertIn('bw2.device.battery_level', metrics)
        self.assertIn('bw2.gfx.stereo_slider', metrics)
        self.assertIn('bw2.gfx.oam_engine_a_sprites', metrics)
        self.assertIn('bw2.gfx.oam_engine_b_sprites', metrics)
        disp_attrs = otel_tool.attrs_to_dict(metrics['bw2.display.fps']['gauge']['dataPoints'][0]['attributes'])
        self.assertEqual(disp_attrs['game.scene'], 'battle')
        self.assertEqual(disp_attrs['game.zone.id'], 439)
        self.assertEqual(disp_attrs['game.weather'], 'rain')
        self.assertEqual(disp_attrs['game.season'], 'autumn')
        self.assertEqual(disp_attrs['game.time_of_day'], 'evening')
        self.assertEqual(disp_attrs['game.battle.move_id'], 53)
        self.assertTrue(disp_attrs['speed.fast_forward'])
        self.assertTrue(disp_attrs['speed.mixed_window'])
        # Regression guard: NEVER emit monotonic/continuous keys into metric attributes (ClickHouse cardinality!)
        for forbidden in ('bw2.frame', 'bw2.vblank', 'game.player.x', 'quantile.p50', 'quantile.p95', 'samples.lost'):
            self.assertNotIn(forbidden, disp_attrs)
        self.assertEqual(metrics['bw2.geo.busy_ratio']['gauge']['dataPoints'][0]['asDouble'], 0.0)
        hist_dp = metrics['bw2.display.lcd_upper_interval_ms']['histogram']['dataPoints'][0]
        self.assertEqual(hist_dp['startTimeUnixNano'], '1700000002000000000')
        hist_attrs = otel_tool.attrs_to_dict(hist_dp.get('attributes'))
        self.assertEqual(hist_attrs['display.screen'], 'upper')
        self.assertNotIn('screen', hist_attrs)
        for forbidden in ('quantile.p50', 'quantile.p95', 'quantile.p99', 'samples.lost', 'bw2.frame'):
            self.assertNotIn(forbidden, hist_attrs)
        self.assertEqual(hist_dp['count'], '10')
        self.assertIn('min', hist_dp)
        self.assertIn('max', hist_dp)
        self.assertEqual(sum(int(x) for x in hist_dp['bucketCounts']), 10)
        # Empty histogram MUST NOT emit min/max per OTLP HistogramDataPoint spec
        empty_hist_dp = metrics['bw2.display.lcd_lower_interval_ms']['histogram']['dataPoints'][0]
        self.assertEqual(empty_hist_dp['count'], '0')
        self.assertNotIn('min', empty_hist_dp)
        self.assertNotIn('max', empty_hist_dp)
        drawer_attrs = otel_tool.attrs_to_dict(metrics['bw2.drawer.fps']['gauge']['dataPoints'][0]['attributes'])
        self.assertEqual(drawer_attrs['display.screen'], 'upper')
        self.assertNotIn('drawer.screen', drawer_attrs)

        # Feed combined raw B2OT binary stream directly into tools/port/otel_tool.py
        bin_stream = (
            raw_by_tag['RES']
            + raw_by_tag['LOG0']
            + raw_by_tag['LOG1']
            + raw_by_tag['SPAN0']
            + raw_by_tag['SPAN1']
            + raw_by_tag['METRICS']
        )
        searchable = otel_tool.extract_searchable_log_text(bin_stream)
        self.assertIn('overlay ov167 loaded', searchable)
        self.assertIn('capture failed', searchable)
        parsed = otel_tool.parse_otel_telemetry(bin_stream)
        self.assertEqual(parsed['format'], 'otlp/json-v1')
        self.assertEqual(parsed['overlay_counts']['ov167'], 1)
        self.assertEqual(parsed['display_fps']['p50'], 29.9)
        self.assertEqual(parsed['game_fps']['max'], 239.4)
        self.assertEqual(parsed['_metric_windows'][0]['bw2.frame'], 4441)
        self.assertEqual(parsed['sound_underruns_total'], 0)
        self.assertEqual(parsed['spans_by_name']['bw2.game.stall'], 1)
        self.assertEqual(parsed['linear_free_min_kb'], 9216.0)
        self.assertEqual(len(parsed['by_location']), 1)
        self.assertEqual(parsed['by_location'][0]['zone_id'], 439)
        self.assertEqual(parsed['by_location'][0]['weather'], 'rain')
        self.assertTrue(parsed['by_location'][0]['fast_forward'])
        self.assertEqual(parsed['logs_by_severity']['INFO'], 1)
        self.assertEqual(parsed['logs_by_severity']['ERROR'], 1)
        parent_tid = parsed['_spans'][0]['traceId']
        parent_sid = parsed['_spans'][0]['spanId']
        self.assertEqual(len(parent_tid), 32)
        self.assertEqual(len(parent_sid), 16)
        self.assertEqual(parsed['_logs'][0]['traceId'], parent_tid)
        self.assertEqual(parsed['_logs'][0]['spanId'], parent_sid)
        self.assertEqual(parsed['_logs'][0]['eventName'], 'bw2.overlay.load')
        log0_attrs = parsed['_logs'][0]['attributes']
        self.assertEqual(log0_attrs['game.zone.id'], 439)
        self.assertEqual(log0_attrs['game.zone.area_id'], 12)
        self.assertEqual(log0_attrs['game.zone.parent_id'], 439)
        self.assertIn('game.zone.parent_name', log0_attrs)
        self.assertEqual(log0_attrs['game.player.x'], 14)
        self.assertEqual(log0_attrs['game.player.y'], 0)
        self.assertEqual(log0_attrs['game.player.z'], 22)
        self.assertAlmostEqual(log0_attrs['game.player.world_x'], 224.5, places=3)
        self.assertAlmostEqual(log0_attrs['game.player.world_z'], 353.0, places=3)
        self.assertEqual(log0_attrs['game.player.facing'], 'south')
        self.assertEqual(log0_attrs['game.player.move_mode'], 'bike')
        self.assertEqual(parsed['_metric_windows'][0]['bw2.input.button_presses'], 42)
        self.assertEqual(parsed['_metric_windows'][0]['bw2.input.touch_taps'], 9)
        self.assertEqual(parsed['_metric_windows'][0]['bw2.game.player.steps'], 17)
        self.assertGreaterEqual(parsed['exemplars_count'], 7)
        self.assertIn(parent_tid, {e['traceId'] for e in parsed['_exemplars']})
        self.assertIn('POTION', parsed['_logs'][0]['attributes'].get('game.item.name', ''))
        self.assertIn('SNIVY', parsed['_logs'][0]['attributes'].get('game.pokemon.species_name', ''))
        self.assertIn('game.zone.name', parsed['latest_context'])
        self.assertIn('FLAMETHROWER', parsed['latest_context'].get('game.battle.move_name', ''))

        dips = otel_tool.find_fps_dips(parsed)
        stall_dips = [d for d in dips if d['kind'] == 'span' and d['name'] == 'bw2.game.stall']
        self.assertEqual(len(stall_dips), 1)
        self.assertEqual(stall_dips[0]['traceId'], parent_tid)
        self.assertEqual(stall_dips[0]['spanId'], parent_sid)
        self.assertEqual(stall_dips[0]['attributes']['game.zone.id'], 439)
        self.assertIn('game.zone.name', stall_dips[0]['attributes'])
        self.assertIn('FLAMETHROWER', stall_dips[0]['attributes'].get('game.battle.move_name', ''))
        self.assertIn('SNIVY', stall_dips[0]['attributes'].get('game.sprites_named', ''))

    def test_commit_version_override_fallback_and_build_wiring(self):
        # 1. Explicit res.serviceVersion overrides service.version while default build falls back to 'unknown'
        src = self.tmp / 'version_check.c'
        src.write_text(r'''
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <nitro_port_otel.h>

static void emit_hex(const char *tag, const uint8_t *buf, size_t len)
{
    size_t i;
    printf("%s:", tag);
    for (i = 0; i < len; i++) printf("%02x", (unsigned)buf[i]);
    putchar('\n');
}

int main(void)
{
    NitroOtelResource res;
    NitroOtelLogRecord rec;
    uint8_t buf[2048];
    size_t n1, n2;
    memset(&res, 0, sizeof(res));
    memset(&rec, 0, sizeof(rec));
    rec.severityNumber = NITRO_OTEL_SEV_INFO;
    strcpy(rec.body, "default");
    n1 = NitroOtel_EncodeBinResource(buf, sizeof(buf), 1, &res);
    n2 = NitroOtel_EncodeBinLog(buf + n1, sizeof(buf) - n1, &rec);
    assert(n1 > 0 && n2 > 0);
    emit_hex("DEFAULT", buf, n1 + n2);

    strcpy(res.serviceVersion, "cafe1234");
    n1 = NitroOtel_EncodeBinResource(buf, sizeof(buf), 2, &res);
    n2 = NitroOtel_EncodeBinLog(buf + n1, sizeof(buf) - n1, &rec);
    assert(n1 > 0 && n2 > 0);
    emit_hex("OVERRIDE", buf, n1 + n2);
    return 0;
}
''')
        exe = self.tmp / 'version_check'
        subprocess.run(
            ['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
             f'-I{INC}', str(OTEL_PROTO_C), str(src), '-lm', '-o', str(exe)],
            check=True,
        )
        out = {}
        for line in subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout.splitlines():
            tag, payload = line.split(':', 1)
            out[tag] = otel_tool.decode_otel_bin(bytes.fromhex(payload))[0]

        def_rl = out['DEFAULT']['resourceLogs'][0]
        def_attrs = otel_tool.attrs_to_dict(def_rl['resource']['attributes'])
        self.assertEqual(def_attrs['service.version'], 'unknown')
        self.assertEqual(def_attrs['telemetry.sdk.version'], 'unknown')
        self.assertEqual(def_rl['scopeLogs'][0]['scope']['version'], 'unknown')

        ov_rl = out['OVERRIDE']['resourceLogs'][0]
        ov_attrs = otel_tool.attrs_to_dict(ov_rl['resource']['attributes'])
        self.assertEqual(ov_attrs['service.version'], 'cafe1234')

        # 2. build_sdk.resolve_git_commit matches git rev-parse --short HEAD
        expected_sha = subprocess.check_output(
            ['git', '-C', str(ROOT), 'rev-parse', '--short', 'HEAD'], text=True
        ).strip()
        self.assertEqual(build_sdk.resolve_git_commit(), expected_sha)

        # 3. 0001 patch wires PORT_GIT_COMMIT -> NITRO_OTEL_BUILD_VERSION into both OTel TUs
        p0001 = (ROOT / 'patches/port/0001-build-and-pak-system.patch').read_text()
        self.assertIn('PORT_GIT_COMMIT', p0001)
        self.assertIn('NITRO_OTEL_BUILD_VERSION', p0001)
        self.assertIn('otel_proto.o:', p0001)
        self.assertIn('otel_3ds.o:', p0001)

    def test_single_otel_implementation_and_livesync_contracts(self):
        p0008 = (ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch').read_text()
        p0009 = (ROOT / 'patches/port/0009-resident-pica200-compositor-and-3d.patch').read_text()
        ls = (ROOT / '3ds_port/nitro/src/platform/livesync_3ds.c').read_text()

        # Legacy logging & perf text dumps removed from resident runtime
        self.assertIn('NitroPort_OtelInit(', p0008)
        self.assertIn('NitroPort_OtelSetBuildVariant(', p0008)
        self.assertIn('romfs:/build_variant.txt', p0008)
        self.assertIn('NitroPort_OtelRecordPerfWindow(&win)', p0008)
        self.assertIn('"bw2.game.stall"', p0008)
        self.assertIn('"bw2.port.stall"', p0008)
        self.assertIn('"bw2.speed.transition"', p0008)
        self.assertIn('"bw2.capture.execute"', p0008)
        self.assertIn('"bw2.crash.exception"', p0008)
        self.assertIn('"bw2.crash.terminate"', p0008)
        self.assertIn('"bw2.crash.abort"', p0008)
        self.assertIn('NitroPort_OtelSpanRecordException(', p0008)
        self.assertIn('NitroPort_OtelSetThreadName(', p0008)
        self.assertIn('"exception.type"', p0008)
        self.assertIn('Pokemon Boundless Black 2 - 3DS', p0008)
        self.assertIn('boundless-b2.elf', p0008)
        self.assertNotIn('+    printf("\\n  Pokemon Platinum - 3DS port\\n")', p0008)
        self.assertNotIn('+    NitroPort_Log("Look up pc and lr in pokeplatinum.elf', p0008)
        self.assertNotIn('+static void RotateLogs(void)', p0008)
        self.assertNotIn('+static void LogWritePending(void)', p0008)

        # Compositor & 3D emit structured OTel histograms & spans
        self.assertIn('void NitroPort_ComposeTakePacing(', p0009)
        self.assertIn('void NitroPort_PicaMemoryStats(', p0009)
        self.assertIn('"bw2.gpu.frame"', p0009)
        self.assertIn('"bw2.gpu.pass"', p0009)
        self.assertIn('"bw2.display.hitch"', p0009)
        self.assertIn('"bw2.display.late_3d"', p0009)

        # LiveSync exposes full OTel HTTP + WS + live debugger UI
        for endpoint in (
            '/api/v1/otel/metrics',
            '/api/v1/otel/traces',
            '/api/v1/otel/logs',
            '/api/v1/otel/snapshot',
            '/api/v1/otel/export',
            '/api/v1/otel/config',
            '/ws/otel',
            '/debug',
            'subscribe_otel',
        ):
            self.assertIn(endpoint, ls)

        # Comprehensive gameplay, battle & Boundless telemetry hooks + trace linking
        p0014 = (ROOT / 'patches/pokebw2/0014-livesync-and-linkroom.patch').read_text()
        otel_3ds = (ROOT / '3ds_port/nitro/src/platform/otel_3ds.c').read_text()
        for sym in (
            'LiveSyncGame_OnBattleTurnStart',
            'LiveSyncGame_OnBattleActionChosen',
            'LiveSyncGame_OnBattleCommand',
            'LiveSyncGame_OnBattleLevelUp',
            'LiveSyncGame_OnBattleEffectStart',
            'LiveSyncGame_OnCashChanged',
            'LiveSyncGame_OnTravel',
            'LiveSyncGame_OnPartyRemovePkm',
            'LiveSyncGame_OnPartyHeal',
            'LiveSyncGame_OnMoveLearned',
            'LiveSyncGame_OnMedalEarned',
            'LiveSyncGame_OnHallOfFame',
            'LiveSyncGame_OnProcChange',
            'NitroPort_OtelBattleStart',
            'NitroPort_OtelBattleTurnStart',
            'NitroPort_OtelBattleEnd',
            'NitroPort_OtelZoneChange',
        ):
            self.assertIn(sym, p0014)
        for sym in (
            'void NitroPort_OtelBattleStart(',
            'void NitroPort_OtelBattleTurnStart(',
            'void NitroPort_OtelBattleEnd(',
            'void NitroPort_OtelZoneChange(',
            'void NitroPort_OtelUpdatePlayerPosition(',
            'void NitroPort_OtelRecordInput(',
            'void NitroPort_OtelLogAttrsF(',
            'sPendingGameEx',
            'sPendingDisplayEx',
        ):
            self.assertIn(sym, otel_3ds)
        for sym in (
            'NitroPort_OtelRecordInput(&otelIn)',
            'hidCircleRead(&cpad)',
            'hidCstickRead(&cstick)',
            'HIDUSER_GetSoundVolume(',
            'PTMU_GetShellState(',
        ):
            self.assertIn(sym, p0008)
        self.assertIn('NitroPort_OtelUpdatePlayerPosition(', p0014)
        for rel, marker in (
            ('compat/boundless-b2/src/bb2_mega.c', '"battle.mega"'),
            ('compat/boundless-b2/src/bb2_nuzlocke.c', '"game.nuzlocke"'),
            ('compat/boundless-b2/src/bb2_dexnav.c', '"game.dexnav"'),
            ('compat/boundless-b2/src/bb2_ow_encounters.c', '"game.encounter"'),
            ('compat/boundless-b2/src/bb2_livesync.c', '"game.work"'),
        ):
            self.assertIn(marker, (ROOT / rel).read_text())

        # Zero-overhead default telemetry, verbose gating, HOME suspend safety, and SDAT front pinning
        p0002 = (ROOT / 'patches/port/0002-nitro-platform-fs-os-options.patch').read_text()
        self.assertIn('int NitroPort_OtelIsVerbose(void)', otel_3ds)
        self.assertIn('void NitroPort_OtelSetVerbose(int enabled)', otel_3ds)
        self.assertIn('void NitroPort_OtelSetSuspended(int suspended)', otel_3ds)
        self.assertIn('NitroPort_OtelHasSubscribers(void)', otel_3ds)
        self.assertIn('bin_ring_drain_since(', otel_3ds)
        self.assertIn('sPosIdleFrames', otel_3ds)
        self.assertIn('NitroPort_OtelSetSuspended(1)', p0008)
        self.assertIn('NitroPort_OtelSetSuspended(0)', p0008)
        self.assertIn('NitroPort_OtelIsVerbose()', p0008)
        self.assertIn('NitroPort_OtelStopWriterThread()', p0008)
        self.assertIn('(now - sPerfStart) < (u64)SYSCLOCK_ARM11 * 2ULL', p0008)
        self.assertIn('reading = (diskReads != lastDiskReads) ? 1 : 0;', p0008)
        self.assertIn('NitroPort_OtelIsVerbose()', p0014)
        self.assertIn('NitroPort_OtelIsVerbose() && ++sProfFrames >= PROF_EVERY', p0009)
        self.assertIn('NitroPort_OtelSetVerbose(', ls)
        self.assertIn('sdatCappedEnd', p0002)

    def test_reconnect_only_skips_accepted_spans(self):
        recent = otel_tool.RecentSpans()

        def batch(*ids):
            spans = [{'traceId': trace, 'spanId': span} for trace, span in ids]
            return {'resourceSpans': [{'scopeSpans': [{'spans': spans}]}]}

        first = batch(('a', '1'), ('a', '1'))
        filtered, pending = recent.filter(first)
        self.assertEqual(filtered, batch(('a', '1')))
        self.assertEqual(recent.filter(first)[0], filtered)  # failed POST can retry
        recent.accept(pending)
        self.assertIsNone(recent.filter(first)[0])
        overlap = batch(('a', '1'), ('a', '2'), ('b', '1'))
        self.assertEqual(recent.filter(overlap)[0], batch(('a', '2'), ('b', '1')))
        self.assertEqual(recent.filter({'resourceMetrics': []})[0], {'resourceMetrics': []})

    def test_cli_mdns_discovery_and_optional_host(self):
        parser = otel_tool.build_parser()
        disc_args = parser.parse_args(['discover', '--json'])
        self.assertEqual(disc_args.cmd, 'discover')
        self.assertEqual(disc_args.port, 8765)
        self.assertTrue(disc_args.json)

        pull_args = parser.parse_args(['pull'])
        self.assertIsNone(pull_args.host)
        live_args = parser.parse_args(['live'])
        self.assertIsNone(live_args.host)

        self.assertEqual(otel_tool._parse_host_port('10.0.0.46'), ('10.0.0.46', 8765))
        self.assertEqual(otel_tool._parse_host_port('https://10-0-0-46.lan.pokebw.dev:8765/ws'), ('10-0-0-46.lan.pokebw.dev', 8765))

        from unittest.mock import patch

        calls: list[str] = []

        def fake_resolve(name: str, port: int):
            calls.append(name)
            if name == 'pokebw.local':
                return (name, '10.0.0.46', port)
            return None

        with patch.object(otel_tool, '_resolve_mdns_one', side_effect=fake_resolve):
            self.assertEqual(otel_tool._resolve_cli_host_port(None), ('10.0.0.46', 8765))
            # first_only short-circuits after pokebw.local resolves
            self.assertEqual(calls, ['pokebw.local'])

            calls.clear()
            found = otel_tool._discover_mdns_hosts(8765)
            self.assertEqual(found, [('pokebw.local', '10.0.0.46', 8765)])
            self.assertEqual(set(calls), set(otel_tool.MDNS_CLI_NAMES))

        with patch.object(otel_tool, '_resolve_mdns_one', return_value=None):
            with self.assertRaises(SystemExit):
                otel_tool._resolve_cli_host_port(None)


if __name__ == '__main__':
    unittest.main()
