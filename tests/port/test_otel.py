"""Host unit tests for the unified OpenTelemetry (OTLP/JSON v1) engine, LiveSync OTel endpoints, and host CLI."""

from __future__ import annotations

import json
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

typedef struct BufCtx {
    char *data;
    size_t len;
    size_t cap;
} BufCtx;

static int buf_write(void *ctx, const char *s, size_t len)
{
    BufCtx *b = (BufCtx *)ctx;
    if (b->len + len + 1 > b->cap) {
        size_t ncap = (b->cap + len + 4096) * 2;
        char *p = (char *)realloc(b->data, ncap);
        if (!p) return -1;
        b->data = p;
        b->cap = ncap;
    }
    memcpy(b->data + b->len, s, len);
    b->len += len;
    b->data[b->len] = '\0';
    return 0;
}

static void emit(const char *tag, BufCtx *b)
{
    printf("%s:%s\n", tag, b->data ? b->data : "");
    b->len = 0;
    if (b->data) b->data[0] = '\0';
}

int main(void)
{
    /* 1. Subsystem parsing & severity inference */
    char sub[24];
    const char *msg = NULL;
    NitroOtel_ParseSubsystem("[nitro] overlay ov167 loaded", sub, sizeof(sub), &msg);
    assert(strcmp(sub, "nitro") == 0);
    assert(strcmp(msg, "overlay ov167 loaded") == 0);
    assert(NitroOtel_InferSeverity(sub, msg) == NITRO_OTEL_SEV_INFO);

    NitroOtel_ParseSubsystem("CRASH: data abort at pc=00123456", sub, sizeof(sub), &msg);
    assert(strcmp(sub, "runtime") == 0);
    assert(NitroOtel_InferSeverity(sub, msg) == NITRO_OTEL_SEV_FATAL);

    assert(NitroOtel_InferSeverity("hitch", "late") == NITRO_OTEL_SEV_WARN);
    assert(NitroOtel_InferSeverity("audio", "failed to init") == NITRO_OTEL_SEV_ERROR);
    /* Zero-error / zero-lost status messages must NOT trigger false ERROR/WARN */
    assert(NitroOtel_InferSeverity("gx3d", "0 stack errors, lost: 0, 0 dropped") == NITRO_OTEL_SEV_INFO);
    assert(strcmp(NitroOtel_InferEventName("nitro", "overlay ov167 loaded"), "bw2.overlay.load") == 0);
    assert(strcmp(NitroOtel_InferEventName("crash", "CRASH: data abort"), "bw2.crash") == 0);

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
    strcpy(res.deviceModel, "New 3DS");
    strcpy(res.buildProfile, "release");
    strcpy(res.pakSource, "romfs");

    NitroOtelContext octx;
    memset(&octx, 0, sizeof(octx));
    octx.hasGame = 1;
    octx.hasRuntime = 1;
    octx.game.inGame = 1;
    octx.game.zoneId = 439; /* ZONE_ASPERTIA_CITY */
    octx.game.playerTileX = 14;
    octx.game.playerTileY = 0;
    octx.game.playerTileZ = 22;
    octx.game.facing = 1;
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

    BufCtx b = {0};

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
    logs[0].ctx.weatherId = 2;
    logs[0].ctx.fastForward = 1;
    strcpy(logs[0].ctx.scene, "overworld");
    NitroOtel_AttrBool(&logs[0].attrs[0], "battle.fast", 1);
    logs[0].attrCount = 1;

    logs[1].seq = 2;
    logs[1].timeUnixNano = 1700000002000000000ULL;
    logs[1].severityNumber = NITRO_OTEL_SEV_ERROR;
    logs[1].frame = 1709;
    logs[1].vblank = 1715;
    strcpy(logs[1].threadName, "gpu");
    strcpy(logs[1].subsystem, "capture");
    strcpy(logs[1].body, "capture failed");
    assert(NitroOtel_WriteLogsJson(buf_write, &b, &res, &octx, logs, 2) == 0);
    emit("LOGS", &b);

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
    spans[0].ctx.tileX = 14;
    spans[0].ctx.tileY = 0;
    spans[0].ctx.tileZ = 22;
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
    assert(NitroOtel_WriteSpansJson(buf_write, &b, &res, &octx, spans, 2) == 0);
    emit("SPANS", &b);

    NitroOtelMetricsSnapshot snap;
    memset(&snap, 0, sizeof(snap));
    snap.seq = 5;
    snap.startTimeUnixNano       = 1700000000000000000ULL;
    snap.windowStartTimeUnixNano = 1700000002000000000ULL;
    snap.timeUnixNano            = 1700000004000000000ULL;
    snap.context = octx;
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
    snap.otelLogsEmitted = 2;
    snap.otelSpansEmitted = 2;
    snap.otelMetricsEmitted = 5;
    /* Verify NaN sanitization never emits invalid JSON */
    snap.perf.geoBusyRatio = NAN;
    assert(NitroOtel_WriteMetricsJson(buf_write, &b, &res, &snap) == 0);
    emit("METRICS", &b);
    assert(NitroOtel_WriteContextJson(buf_write, &b, &octx) == 0);
    emit("CTX", &b);

    free(b.data);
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

    def test_otlp_json_logs_spans_metrics_and_python_parser(self):
        by_tag = {}
        for line in self.lines:
            tag, payload = line.split(':', 1)
            by_tag[tag] = json.loads(payload)

        # Logs OTLP/JSON v1 structure + OTel SemConv
        logs_obj = by_tag['LOGS']
        rl = logs_obj['resourceLogs'][0]
        self.assertEqual(rl['schemaUrl'], 'https://opentelemetry.io/schemas/1.29.0')
        self.assertEqual(rl['scopeLogs'][0]['schemaUrl'], 'https://opentelemetry.io/schemas/1.29.0')
        res_attrs = otel_tool.attrs_to_dict(rl['resource']['attributes'])
        self.assertEqual(res_attrs['service.name'], 'bw2-3ds')
        self.assertEqual(res_attrs['service.version'], TEST_COMMIT_HASH)
        self.assertEqual(res_attrs['deployment.environment.name'], 'release')
        self.assertEqual(res_attrs['rum.sessionId'], '0123456789abcdef')
        self.assertEqual(res_attrs['os.type'], 'nintendo_3ds')
        self.assertEqual(res_attrs['os.name'], 'Nintendo 3DS Horizon OS')
        self.assertEqual(res_attrs['host.arch'], 'arm32')
        self.assertEqual(res_attrs['device.manufacturer'], 'Nintendo')
        self.assertEqual(res_attrs['device.model.identifier'], 'KTR')
        self.assertEqual(res_attrs['process.executable.name'], 'boundless-b2.elf')
        self.assertEqual(res_attrs['game.variant'], 'boundless-b2')
        self.assertEqual(res_attrs['storage.pak.source'], 'romfs')
        self.assertEqual(res_attrs['telemetry.sdk.name'], 'nitro-otel-c')
        self.assertEqual(res_attrs['telemetry.sdk.version'], TEST_COMMIT_HASH)
        self.assertEqual(rl['scopeLogs'][0]['scope']['version'], TEST_COMMIT_HASH)
        # Static InstrumentationScope (no dynamic scope.attributes dropped by ClickHouse)
        self.assertNotIn('attributes', rl['scopeLogs'][0]['scope'])
        recs = rl['scopeLogs'][0]['logRecords']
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
        spans_obj = by_tag['SPANS']
        rs = spans_obj['resourceSpans'][0]
        self.assertEqual(rs['schemaUrl'], 'https://opentelemetry.io/schemas/1.29.0')
        self.assertEqual(rs['scopeSpans'][0]['schemaUrl'], 'https://opentelemetry.io/schemas/1.29.0')
        self.assertEqual(rs['scopeSpans'][0]['scope']['version'], TEST_COMMIT_HASH)
        self.assertNotIn('attributes', rs['scopeSpans'][0]['scope'])
        spans = rs['scopeSpans'][0]['spans']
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
        self.assertEqual(span0_attrs['thread.name'], 'game')
        self.assertEqual(span0_attrs['error.type'], 'game_stall')
        span1_attrs = otel_tool.attrs_to_dict(spans[1]['attributes'])
        self.assertEqual(span1_attrs['thread.name'], 'gpu')
        self.assertNotIn('error.type', span1_attrs)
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

        # LiveSync context JSON
        ctx_obj = by_tag['CTX']
        self.assertEqual(ctx_obj['game.scene'], 'battle')
        self.assertEqual(ctx_obj['game.clock.time'], '14:37')
        self.assertEqual(ctx_obj['field.sprites'], 'm0,m12,m45')
        self.assertEqual(ctx_obj['game.battle.sprites'], 'P0:495,E1:669')
        self.assertEqual(ctx_obj['game.battle.move_id'], 53)
        self.assertEqual(ctx_obj['gfx.oam.engine_a_sprites'], 18)
        self.assertEqual(ctx_obj['device.battery.level'], 4)

        # Metrics OTLP/JSON v1 structure: ZERO high-cardinality attributes & buffer headroom (< 48 KB)
        metrics_raw = next(line.split(':', 1)[1] for line in self.lines if line.startswith('METRICS:'))
        self.assertLess(len(metrics_raw), 40 * 1024, 'metrics OTLP/JSON must stay well inside 48 KB OTEL_SERIAL_BUF_CAP')
        metrics_obj = by_tag['METRICS']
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
        self.assertIn('sum', metrics['bw2.otel.sd_flush_ms_total'])
        self.assertEqual(metrics['bw2.otel.sd_flush_ms_total']['sum']['aggregationTemporality'], 2)
        self.assertEqual(metrics['bw2.display.late_frames']['sum']['aggregationTemporality'], 1)
        self.assertEqual(metrics['bw2.display.late_frames']['sum']['dataPoints'][0]['startTimeUnixNano'], '1700000002000000000')
        self.assertIn('bw2.display.vblank', metrics)
        self.assertIn('bw2.display.fps', metrics)
        self.assertIn('bw2.game.fps', metrics)
        self.assertIn('bw2.display.lcd_upper_interval_ms', metrics)
        self.assertIn('bw2.display.lcd_upper_p95_ms', metrics)
        self.assertIn('bw2.display.lcd_upper_max_ms', metrics)
        self.assertIn('bw2.stall.game_count', metrics)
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

        # Feed combined NDJSON into tools/port/otel_tool.py
        ndjson = '\n'.join(json.dumps(by_tag[k]) for k in ('LOGS', 'SPANS', 'METRICS')) + '\n'
        parsed = otel_tool.parse_otel_telemetry(ndjson)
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
        self.assertIn('game.zone.name', parsed['latest_context'])
        self.assertIn('FLAMETHROWER', parsed['latest_context'].get('game.battle.move_name', ''))

        dips = otel_tool.find_fps_dips(parsed)
        stall_dips = [d for d in dips if d['kind'] == 'span' and d['name'] == 'bw2.game.stall']
        self.assertEqual(len(stall_dips), 1)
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

typedef struct BufCtx { char *data; size_t len; size_t cap; } BufCtx;

static int buf_write(void *ctx, const char *s, size_t len)
{
    BufCtx *b = (BufCtx *)ctx;
    if (b->len + len + 1 > b->cap) {
        size_t ncap = (b->cap + len + 1024) * 2;
        char *p = (char *)realloc(b->data, ncap);
        if (!p) return -1;
        b->data = p;
        b->cap = ncap;
    }
    memcpy(b->data + b->len, s, len);
    b->len += len;
    b->data[b->len] = '\0';
    return 0;
}

int main(void)
{
    NitroOtelResource res;
    NitroOtelLogRecord rec;
    BufCtx b = {0};
    memset(&res, 0, sizeof(res));
    memset(&rec, 0, sizeof(rec));
    rec.severityNumber = NITRO_OTEL_SEV_INFO;
    strcpy(rec.body, "default");
    assert(NitroOtel_WriteLogsJson(buf_write, &b, &res, NULL, &rec, 1) == 0);
    printf("DEFAULT:%s\n", b.data);
    b.len = 0; b.data[0] = '\0';

    strcpy(res.serviceVersion, "cafe1234");
    assert(NitroOtel_WriteLogsJson(buf_write, &b, &res, NULL, &rec, 1) == 0);
    printf("OVERRIDE:%s\n", b.data);
    free(b.data);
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
            out[tag] = json.loads(payload)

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


if __name__ == '__main__':
    unittest.main()
