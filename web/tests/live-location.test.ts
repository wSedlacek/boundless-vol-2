import { readFileSync } from 'node:fs';
import { beforeEach, describe, expect, test, vi } from 'vitest';
import {
  MAX_TRAIL_POINTS_PER_ZONE,
  MAX_TRAIL_ZONES,
  TRAIL_LIFETIME_MS,
  buildOrthogonalCorner,
  clearLiveLocation,
  clearLivePeers,
  facingAngleDeg,
  findLiveAtlasMatches,
  getLiveLocationSnapshot,
  getLivePeersSnapshot,
  pickPrimaryAtlasMapKey,
  projectLiveTrailForMap,
  projectWorldPosToMap,
  pruneTrailPoints,
  removeLivePeer,
  resolveLiveWorldMapNode,
  sampleOrthogonalPath,
  setLiveSyncConnected,
  updateLivePeerPos,
  updateLivePeerZone,
  updateLivePlayerPos,
  updateLiveZone,
  upsertLivePeer,
} from '../src/lib/live-location';
import { decodeLiveSyncBinary, isLiveSyncBinary, peekLiveSyncBinaryType } from '../src/lib/livesync-bin';
import type { LiveSyncBusLike, LiveSyncBusMessage, LiveSyncRawFrame } from '../src/lib/livesync-bus';
import { openSharedLiveSocket } from '../src/lib/livesync-shared-socket';
import type { MapBoundsDataset, WorldMapDataset } from '../src/lib/extras-data';
import { loadCore, loadMeta } from './fixtures';

const worldMap = JSON.parse(
  readFileSync(new URL('../public/extras/world_map.json', import.meta.url), 'utf8'),
) as WorldMapDataset;
const mapBounds = JSON.parse(
  readFileSync(new URL('../public/extras/map_bounds.json', import.meta.url), 'utf8'),
) as MapBoundsDataset;
const core = loadCore();
const pfData = JSON.parse(readFileSync(new URL(`../public/${loadMeta().data.pf}`, import.meta.url), 'utf8')) as {
  zones: Record<string, [string, string]>;
};

const tileFx = (tile: number) => (tile << 16) + 0x80_00;

describe('live-location projection & map bounds', () => {
  test('map_bounds.json covers every rendered map in MAPS_META', () => {
    const missing = Object.keys(core.MAPS_META).filter((k) => !mapBounds.maps[k]);
    expect(missing).toEqual([]);
  });

  test('projects tile world coordinates accurately onto Aspertia City (zone 427)', () => {
    const bounds = mapBounds.maps['427'];
    expect(bounds).toBeDefined();
    // Center of Aspertia City's world bounds: wx = minX + spanX/2, wz = minZ + spanZ/2
    const [minX, minZ, spanX, spanZ] = bounds!;
    const centerWx = minX + spanX / 2;
    const centerWz = minZ + spanZ / 2;
    const pt = projectWorldPosToMap(bounds!, {
      x: Math.round((centerWx + 256) * 4096),
      y: 0,
      z: Math.round((centerWz + 256) * 4096),
      facing: 0,
    });
    expect(pt.inBounds).toBe(true);
    expect(pt.xPct).toBeCloseTo(50, 1);
    expect(pt.yPct).toBeCloseTo(50, 1);
  });

  test('elevation tilt shifts yPct upward as wy increases', () => {
    const bounds = mapBounds.maps['427']!;
    const [minX, minZ, spanX, spanZ] = bounds;
    const x = Math.round((minX + spanX / 2 + 256) * 4096);
    const z = Math.round((minZ + spanZ / 2 + 256) * 4096);
    const ground = projectWorldPosToMap(bounds, { x, y: 0, z, facing: null });
    const elevated = projectWorldPosToMap(bounds, { x, y: 64 * 4096, z, facing: null });
    expect(elevated.yPct).toBeLessThan(ground.yPct);
  });

  test('picks exact split map section for multi-part routes (Route 4 South vs North, Route 20)', () => {
    // Route 4 South (32601) center should pick 32601
    const r4s = mapBounds.maps['32601']!;
    const r4sPos = {
      x: Math.round((r4s[0] + r4s[2] * 0.5 + 256) * 4096),
      y: 0,
      z: Math.round((r4s[1] + r4s[3] * 0.75 + 256) * 4096),
      facing: 0,
    };
    expect(pickPrimaryAtlasMapKey(326, r4sPos, mapBounds, core.MAPS_META)).toBe('32601');

    // Route 4 North (326) upper half should pick 326
    const r4n = mapBounds.maps['326']!;
    const r4nPos = {
      x: Math.round((r4n[0] + r4n[2] * 0.5 + 256) * 4096),
      y: 0,
      z: Math.round((r4n[1] + r4n[3] * 0.25 + 256) * 4096),
      facing: 0,
    };
    expect(pickPrimaryAtlasMapKey(326, r4nPos, mapBounds, core.MAPS_META)).toBe('326');

    // Aspertia City prefers primary 427 over postgame revisit 90427
    const asp = mapBounds.maps['427']!;
    const aspPos = {
      x: Math.round((asp[0] + asp[2] * 0.5 + 256) * 4096),
      y: 0,
      z: Math.round((asp[1] + asp[3] * 0.5 + 256) * 4096),
      facing: 1,
    };
    expect(pickPrimaryAtlasMapKey(427, aspPos, mapBounds, core.MAPS_META)).toBe('427');
    expect(findLiveAtlasMatches(427, aspPos, mapBounds).map((m) => m.mapKey)).toEqual(['427', '90427']);
  });
});

describe('live-location World Map resolver', () => {
  test('disambiguates Castelia City vs Nimbasa City and Route 2 vs Route 20', () => {
    const castelia = resolveLiveWorldMapNode(32, 'Castelia City', worldMap, pfData.zones, core.MAPS_META);
    expect(castelia?.region).toBe('unova');
    expect(castelia?.node.id).toBe('castelia');

    const nimbasa = resolveLiveWorldMapNode(62, 'Nimbasa City', worldMap, pfData.zones, core.MAPS_META);
    expect(nimbasa?.region).toBe('unova');
    expect(nimbasa?.node.id).toBe('nimbasa');

    const r20 = resolveLiveWorldMapNode(446, 'Route 20 - West', worldMap, pfData.zones, core.MAPS_META);
    expect(r20?.region).toBe('unova');
    expect(r20?.node.id).toBe('r20');

    const r2 = resolveLiveWorldMapNode(null, 'Route 2', worldMap, pfData.zones, core.MAPS_META);
    expect(r2?.region).toBe('unova');
    expect(r2?.node.id).toBe('striaton');
  });

  test('resolves Johto cities, caves, and Johto vs Unova Victory Road cleanly', () => {
    const newBark = resolveLiveWorldMapNode(1028, 'New Bark Town', worldMap, pfData.zones, core.MAPS_META);
    expect(newBark?.region).toBe('johto');
    expect(newBark?.node.id).toBe('new-bark');

    const jvr = resolveLiveWorldMapNode(1219, 'Johto Victory Road (1F)', worldMap, pfData.zones, core.MAPS_META);
    expect(jvr?.region).toBe('johto');
    expect(jvr?.node.id).toBe('j-victory-road');

    const uvr = resolveLiveWorldMapNode(589, 'Victory Road (Grove)', worldMap, pfData.zones, core.MAPS_META);
    expect(uvr?.region).toBe('unova');
    expect(uvr?.node.id).toBe('victory-road');

    const darkNorth = resolveLiveWorldMapNode(null, 'Dark Cave (North)', worldMap, pfData.zones, core.MAPS_META);
    expect(darkNorth?.region).toBe('johto');
    expect(darkNorth?.node.id).toBe('dark-cave-north');
  });

  test('resolves interior rooms via parent zone metadata and place name', () => {
    // Striaton Rest House (zone 7, parent pz = 6)
    const restHouse = resolveLiveWorldMapNode(7, '', worldMap, pfData.zones, core.MAPS_META);
    expect(restHouse?.region).toBe('unova');
    expect(restHouse?.node.id).toBe('striaton');
  });
});

describe('live-location store state', () => {
  beforeEach(() => {
    clearLiveLocation();
  });

  test('tracks zone updates, player positions, facing angles, and disconnect cleanly', () => {
    updateLiveZone({
      zoneId: 427,
      zoneName: 'Aspertia City',
      zoneAnchor: 'zone-427',
      source: 'livesync',
      connected: true,
    });
    expect(getLiveLocationSnapshot().zoneId).toBe(427);
    expect(getLiveLocationSnapshot().connected).toBe(true);
    expect(getLiveLocationSnapshot().pos).toBeNull();

    updateLivePlayerPos({
      zoneId: 427,
      x: tileFx(16),
      y: 0,
      z: tileFx(24),
      facing: 3,
      zoneName: 'Aspertia City',
      zoneAnchor: 'zone-427',
    });
    const afterPos = getLiveLocationSnapshot();
    expect(afterPos.pos?.x).toBe(tileFx(16));
    expect(afterPos.pos?.facing).toBe(3);
    expect(facingAngleDeg(afterPos.pos?.facing)).toBe(90);
    expect(facingAngleDeg(0)).toBe(0);
    expect(facingAngleDeg(1)).toBe(180);
    expect(facingAngleDeg(2)).toBe(270);

    setLiveSyncConnected(false);
    expect(getLiveLocationSnapshot().connected).toBe(false);
    expect(getLiveLocationSnapshot().zoneId).toBe(427);

    clearLiveLocation();
    expect(getLiveLocationSnapshot().zoneId).toBeNull();
    expect(getLiveLocationSnapshot().trailByZone).toEqual({});
  });

  test('records deduplicated breadcrumb trail, inserts 90-degree corners (no diagonals), splits on warps, and expires over time', () => {
    const aspBounds = mapBounds.maps['427']!;
    // Walk 3 tiles north in Aspertia City, with a tiny sub-quarter-tile jitter in between
    updateLivePlayerPos({ zoneId: 427, x: tileFx(48), y: 0, z: tileFx(745), facing: 0 });
    updateLivePlayerPos({ zoneId: 427, x: tileFx(48) + 0x10_00, y: 0, z: tileFx(745), facing: 0 });
    updateLivePlayerPos({ zoneId: 427, x: tileFx(48), y: 0, z: tileFx(744), facing: 0 });
    updateLivePlayerPos({ zoneId: 427, x: tileFx(48), y: 0, z: tileFx(743), facing: 0 });

    let trail = getLiveLocationSnapshot().trailByZone['427'] ?? [];
    expect(trail.length).toBe(3);
    expect(trail.some((p) => p.breakBefore)).toBe(false);

    // Corner turn in a single packet (dx != 0 && dz != 0, facing East -> moved Z first then X)
    updateLivePlayerPos({ zoneId: 427, x: tileFx(50), y: 0, z: tileFx(741), facing: 3 });
    trail = getLiveLocationSnapshot().trailByZone['427'] ?? [];
    expect(trail.length).toBe(5);
    const projectedOrth = projectLiveTrailForMap(aspBounds, trail, getLiveLocationSnapshot().pos);
    expect(projectedOrth.length).toBe(1);
    // Every consecutive pair in the projected segment must be strictly horizontal or vertical (no diagonals)
    for (let i = 1; i < projectedOrth[0]!.length; i++) {
      const a = projectedOrth[0]![i - 1]!;
      const b = projectedOrth[0]![i]!;
      const isHorizontal = Math.abs(a.y - b.y) < 1e-6;
      const isVertical = Math.abs(a.x - b.x) < 1e-6;
      expect(isHorizontal || isVertical).toBe(true);
    }

    // sampleOrthogonalPath stays strictly axis-aligned around corners
    const from = { x: tileFx(48), y: 0, z: tileFx(743), facing: 0 };
    const to = { x: tileFx(50), y: 0, z: tileFx(741), facing: 3 };
    const corner = buildOrthogonalCorner(from, to, to.facing);
    expect(corner).toEqual({ x: tileFx(48), y: 0, z: tileFx(741) });
    const mid1 = sampleOrthogonalPath(from, corner, to, 0.25);
    expect(mid1.pos.x).toBe(from.x);
    expect(mid1.passedCorner).toBe(false);
    const mid2 = sampleOrthogonalPath(from, corner, to, 0.75);
    expect(mid2.pos.z).toBe(to.z);
    expect(mid2.passedCorner).toBe(true);

    // Time-based expiration: trail vanishes once older than TRAIL_LIFETIME_MS
    const futureNow = trail.at(-1)!.at + TRAIL_LIFETIME_MS + 100;
    expect(pruneTrailPoints(trail, futureNow)).toEqual([]);
    expect(projectLiveTrailForMap(aspBounds, trail, getLiveLocationSnapshot().pos, futureNow)).toEqual([]);

    // Warp 12 tiles away -> should break trail into a second segment
    updateLivePlayerPos({ zoneId: 427, x: tileFx(48), y: 0, z: tileFx(728), facing: 1 });
    updateLivePlayerPos({ zoneId: 427, x: tileFx(49), y: 0, z: tileFx(728), facing: 3 });

    trail = getLiveLocationSnapshot().trailByZone['427'] ?? [];
    expect(trail.some((p) => p.breakBefore)).toBe(true);
    const projectedSplit = projectLiveTrailForMap(aspBounds, trail, getLiveLocationSnapshot().pos);
    expect(projectedSplit.length).toBe(2);

    // Cap per-zone trail length
    for (let i = 0; i < MAX_TRAIL_POINTS_PER_ZONE + 20; i++) {
      updateLivePlayerPos({
        zoneId: 427,
        x: tileFx(40 + (i % 5)),
        y: 0,
        z: tileFx(740 - Math.floor(i / 5)),
        facing: 0,
      });
    }
    expect((getLiveLocationSnapshot().trailByZone['427'] ?? []).length).toBeLessThanOrEqual(MAX_TRAIL_POINTS_PER_ZONE);

    // Cap number of retained zones
    for (let z = 1; z <= MAX_TRAIL_ZONES + 3; z++) {
      updateLivePlayerPos({ zoneId: 500 + z, x: tileFx(10), y: 0, z: tileFx(10), facing: 0 });
    }
    expect(Object.keys(getLiveLocationSnapshot().trailByZone).length).toBe(MAX_TRAIL_ZONES);
  });

  test('tracks multiple concurrent peer sessions with isolated positions, zones, and trails', () => {
    clearLivePeers();
    upsertLivePeer({ id: 'peer-a', host: '10.0.0.50', label: 'Alex', color: '#f59e0b' });
    upsertLivePeer({ id: 'peer-b', host: 'pokebw-deadbeef', label: 'Sam', color: '#a855f7' });

    updateLivePeerZone({ id: 'peer-a', zoneId: 427, zoneName: 'Aspertia City', connected: true, status: 'live' });
    updateLivePeerPos({
      id: 'peer-a',
      zoneId: 427,
      x: tileFx(48),
      y: 0,
      z: tileFx(742),
      facing: 0,
      zoneName: 'Aspertia City',
      sessionId: 'aaaa1111',
    });
    updateLivePeerPos({
      id: 'peer-b',
      zoneId: 446,
      x: tileFx(20),
      y: 0,
      z: tileFx(30),
      facing: 3,
      zoneName: 'Route 20',
      sessionId: 'bbbb2222',
    });

    const peers = getLivePeersSnapshot();
    expect(peers.length).toBe(2);
    expect(peers[0]?.sessionId).toBe('aaaa1111');
    expect(peers[0]?.zoneId).toBe(427);
    expect(peers[1]?.sessionId).toBe('bbbb2222');
    expect(peers[1]?.zoneId).toBe(446);
    // Primary liveLocation remains completely untouched by peer updates
    expect(getLiveLocationSnapshot().zoneId).toBeNull();

    removeLivePeer('peer-a');
    expect(getLivePeersSnapshot().map((p) => p.id)).toEqual(['peer-b']);
    clearLivePeers();
  });
});

class FakeLiveSocket {
  readyState = 0;
  binaryType = 'blob';
  sent: Array<string> = [];
  onopen: ((ev: Event) => void) | null = null;
  onmessage: ((ev: MessageEvent) => void) | null = null;
  onerror: ((ev: Event) => void) | null = null;
  onclose: ((ev: CloseEvent) => void) | null = null;
  closed = false;

  triggerOpen() {
    this.readyState = 1;
    this.onopen?.(new Event('open'));
  }
  triggerMessage(raw: LiveSyncRawFrame) {
    this.onmessage?.(new MessageEvent('message', { data: raw }));
  }
  send(raw: string) {
    this.sent.push(raw);
  }
  close() {
    this.closed = true;
    this.readyState = 3;
    this.onclose?.(new Event('close') as CloseEvent);
  }
}

function createBusHub() {
  const subs = new Map<string, Set<(msg: LiveSyncBusMessage) => void>>();
  const makeTab = (tabId: string): LiveSyncBusLike => {
    const set = new Set<(msg: LiveSyncBusMessage) => void>();
    subs.set(tabId, set);
    return {
      tabId,
      supported: true,
      post(msg) {
        for (const [otherId, listeners] of subs) {
          if (otherId === tabId) {
            continue;
          }
          for (const fn of listeners) {
            fn(msg);
          }
        }
      },
      subscribe(fn) {
        set.add(fn);
        return () => {
          set.delete(fn);
        };
      },
      close() {
        set.clear();
        subs.delete(tabId);
      },
    };
  };
  return { makeTab };
}

describe('cross-tab SharedLiveSocket leader/follower bus', () => {
  test('elects one leader tab, shares frames with follower tab, forwards commands, and fails over cleanly', () => {
    vi.useFakeTimers();
    try {
      const hub = createBusHub();
      const tab1Bus = hub.makeTab('tab-1');
      const tab2Bus = hub.makeTab('tab-2');
      const createdSockets: Array<FakeLiveSocket> = [];
      const wsFactory = () => {
        const s = new FakeLiveSocket();
        createdSockets.push(s);
        return s;
      };

      const tab1Msgs: Array<LiveSyncRawFrame> = [];
      const tab2Msgs: Array<LiveSyncRawFrame> = [];
      const tab2Roles: Array<string> = [];

      const s1 = openSharedLiveSocket(
        tab1Bus,
        'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
        {
          onState: () => {},
          onMessage: (raw) => tab1Msgs.push(raw),
        },
        { probeMs: 100, heartbeatMs: 1000, staleMs: 2500, createWebSocket: wsFactory },
      );

      // Tab 1 promotes to leader after probe timeout and opens 1 WebSocket
      vi.advanceTimersByTime(120);
      expect(s1.getRole()).toBe('leader');
      expect(createdSockets.length).toBe(1);
      const ws1 = createdSockets[0]!;
      ws1.triggerOpen();
      ws1.triggerMessage('{"type":"hello","session":"12345678","hostname":"3DS"}');
      ws1.triggerMessage('{"type":"player_position","zoneId":427,"x":3145728,"y":0,"z":48431104,"facing":0}');

      // Tab 2 opens the SAME URL -> joins as follower (0 additional WebSockets opened!)
      const s2 = openSharedLiveSocket(
        tab2Bus,
        'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
        {
          onState: (_st, _m, role) => tab2Roles.push(role),
          onMessage: (raw) => tab2Msgs.push(raw),
        },
        { probeMs: 100, heartbeatMs: 1000, staleMs: 2500, createWebSocket: wsFactory },
      );

      expect(s2.getRole()).toBe('follower');
      expect(createdSockets.length).toBe(1);
      expect(tab2Roles).toContain('follower');
      // Tab 2 immediately receives replayed hello + latest player_position
      expect(tab2Msgs.length).toBe(2);

      // Follower command forwards to leader's real WebSocket
      expect(s2.send('{"type":"request_snapshot"}')).toBe(true);
      expect(ws1.sent).toEqual(['{"type":"request_snapshot"}']);

      // Leader relays live messages to follower
      ws1.triggerMessage('{"type":"zone_changed","zoneId":446}');
      expect(tab2Msgs.at(-1)).toBe('{"type":"zone_changed","zoneId":446}');

      // Closing leader triggers automatic failover -> Tab 2 promotes to leader
      s1.close();
      vi.advanceTimersByTime(450);
      expect(s2.getRole()).toBe('leader');
      expect(createdSockets.length).toBe(2);

      s2.close();
    } finally {
      vi.useRealTimers();
    }
  });

  test('skips BroadcastChannel ws_msg posts when no followers exist and decodes binary v4 frames', () => {
    vi.useFakeTimers();
    try {
      const posted: Array<LiveSyncBusMessage> = [];
      const hub = createBusHub();
      const baseTab1 = hub.makeTab('tab-solo');
      const tab1Bus: LiveSyncBusLike = {
        ...baseTab1,
        post(msg) {
          posted.push(msg);
          baseTab1.post(msg);
        },
      };
      const createdSockets: Array<FakeLiveSocket> = [];
      const received: Array<LiveSyncRawFrame> = [];
      const s1 = openSharedLiveSocket(
        tab1Bus,
        'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
        {
          onState: () => {},
          onMessage: (raw) => received.push(raw),
        },
        {
          probeMs: 50,
          createWebSocket: () => {
            const s = new FakeLiveSocket();
            createdSockets.push(s);
            return s;
          },
        },
      );
      vi.advanceTimersByTime(60);
      const ws = createdSockets[0]!;
      expect(ws.binaryType).toBe('arraybuffer');
      ws.triggerOpen();

      // Construct a 27-byte LiveSync v4 binary player_position frame
      const posBuf = new ArrayBuffer(27);
      const dv = new DataView(posBuf);
      dv.setUint8(0, 0xb2);
      dv.setUint8(1, 0x4c);
      dv.setUint8(2, 3); // PLAYER_POS
      dv.setUint8(3, 4); // v4
      dv.setUint32(4, 14, true);
      dv.setUint32(8, 0xde_ad_be_ef, true);
      dv.setUint16(12, 427, true);
      dv.setInt32(14, (18 << 16) + 0x80_00, true);
      dv.setInt32(18, 16 << 12, true);
      dv.setInt32(22, (31 << 16) + 0x80_00, true);
      dv.setUint8(26, 3);

      expect(isLiveSyncBinary(posBuf)).toBe(true);
      expect(peekLiveSyncBinaryType(posBuf)).toBe('player_position');
      expect(decodeLiveSyncBinary(posBuf)).toEqual({
        seq: 14,
        session: 'deadbeef',
        type: 'player_position',
        zoneId: 427,
        x: (18 << 16) + 0x80_00,
        y: 16 << 12,
        z: (31 << 16) + 0x80_00,
        facing: 3,
      });

      ws.triggerMessage(posBuf);
      expect(received.length).toBe(1);
      // Zero followers -> zero ws_msg BroadcastChannel posts!
      expect(posted.filter((m) => m.kind === 'ws_msg')).toEqual([]);

      // Follower joins -> immediately receives cached binary player_position frame, then leaves -> posts stop again
      const tab2Bus = hub.makeTab('tab-2');
      const tab2Msgs: Array<LiveSyncRawFrame> = [];
      const s2 = openSharedLiveSocket(
        tab2Bus,
        'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
        { onState: () => {}, onMessage: (raw) => tab2Msgs.push(raw) },
        { probeMs: 50, createWebSocket: () => new FakeLiveSocket() },
      );
      expect(s2.getRole()).toBe('follower');
      expect(tab2Msgs.length).toBe(1);
      expect(tab2Msgs[0]).toBeInstanceOf(ArrayBuffer);

      ws.triggerMessage(posBuf);
      expect(posted.filter((m) => m.kind === 'ws_msg').length).toBe(1);

      s2.close();
      ws.triggerMessage(posBuf);
      // Still only 1 ws_msg post because follower sent follower_bye
      expect(posted.filter((m) => m.kind === 'ws_msg').length).toBe(1);

      s1.close();
    } finally {
      vi.useRealTimers();
    }
  });
});
