import { get, writable } from 'svelte/store';
import type { Writable } from 'svelte/store';
import type { MapBoundsDataset, MapBoundsTuple, WorldMapDataset, WorldMapNode } from './extras-data';
import type { MapMeta } from './types';

export type LiveLocationSource = 'livesync' | 'save' | null;

export interface LiveWorldPosition {
  /** World fx32 coordinate (worldX = x / 4096, tileX = x >> 16). */
  readonly x: number;
  /** World fx32 elevation (worldY = y / 4096). */
  readonly y: number;
  /** World fx32 coordinate (worldZ = z / 4096, tileZ = z >> 16). */
  readonly z: number;
  /** BW2 facing direction: 0=Up(N), 1=Down(S), 2=Left(W), 3=Right(E). */
  readonly facing: number | null;
}

export interface LiveTrailPoint {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** True when a teleport/warp/re-entry jumped too far to connect to the previous point. */
  readonly breakBefore?: boolean;
  readonly at: number;
}

export interface LiveLocationState {
  readonly connected: boolean;
  readonly source: LiveLocationSource;
  readonly sessionId: string;
  readonly label: string;
  readonly sharedFollower: boolean;
  readonly zoneId: number | null;
  readonly zoneName: string;
  readonly zoneAnchor: string;
  readonly pos: LiveWorldPosition | null;
  readonly trailByZone: Readonly<Record<string, ReadonlyArray<LiveTrailPoint>>>;
  readonly updatedAt: number;
}

export type LivePeerStatus = 'connecting' | 'live' | 'error' | 'off';

export interface LivePeerSession {
  readonly id: string;
  readonly sessionId: string;
  readonly host: string;
  readonly label: string;
  readonly color: string;
  readonly connected: boolean;
  readonly status: LivePeerStatus;
  readonly zoneId: number | null;
  readonly zoneName: string;
  readonly pos: LiveWorldPosition | null;
  readonly trailByZone: Readonly<Record<string, ReadonlyArray<LiveTrailPoint>>>;
  readonly updatedAt: number;
}

export const PEER_COLORS: ReadonlyArray<string> = ['#f59e0b', '#a855f7', '#f43f5e', '#06b6d4', '#fb923c', '#ec4899'];

export function pickPeerColor(index: number): string {
  const safe = Math.abs(Math.floor(index)) % PEER_COLORS.length;
  return PEER_COLORS[safe] ?? '#f59e0b';
}

export const MAX_TRAIL_POINTS_PER_ZONE = 96;
export const MAX_TRAIL_ZONES = 8;
/** Wall-clock fade duration for trail segments (ms). */
export const TRAIL_LIFETIME_MS = 8000;
/** Minimum movement (~0.25 tile in fx32) before appending a new trail breadcrumb. */
const TRAIL_MIN_STEP_FX = 0x40_00;
/** Minimum orthogonal axis delta (~1/16 tile) before inserting a 90° corner vertex. */
const TRAIL_CORNER_EPS_FX = 0x10_00;
/** Jumps larger than 6 tiles break the trail so warps/flies never draw lines across walls. */
export const TRAIL_BREAK_JUMP_FX = 6 * 0x1_00_00;

export const EMPTY_LIVE_LOCATION: LiveLocationState = {
  connected: false,
  source: null,
  sessionId: '',
  label: '',
  sharedFollower: false,
  zoneId: null,
  zoneName: '',
  zoneAnchor: '',
  pos: null,
  trailByZone: {},
  updatedAt: 0,
};

/**
 * Reconstruct the 90° orthogonal corner vertex when a 4-directional grid move changes
 * both X and Z within a single sample interval (preventing diagonal trail shortcuts).
 */
export function buildOrthogonalCorner(
  from: { readonly x: number; readonly y: number; readonly z: number },
  to: { readonly x: number; readonly y: number; readonly z: number },
  facing?: number | null,
): { readonly x: number; readonly y: number; readonly z: number } | null {
  const dx = to.x - from.x;
  const dz = to.z - from.z;
  if (Math.abs(dx) <= TRAIL_CORNER_EPS_FX || Math.abs(dz) <= TRAIL_CORNER_EPS_FX) {
    return null;
  }
  if (Math.hypot(dx, dz) > TRAIL_BREAK_JUMP_FX) {
    return null;
  }
  // If ending facing North (0) or South (1), the player moved horizontally first, then turned vertically.
  if (facing === 0 || facing === 1) {
    return { x: to.x, y: from.y, z: from.z };
  }
  // If ending facing West (2) or East (3) (or unknown), move vertically first, then turn horizontally.
  return { x: from.x, y: from.y, z: to.z };
}

/**
 * Interpolate along an orthogonal 1- or 2-segment Manhattan path from `from` -> (`corner`) -> `to`
 * at normalized progress `u` in [0, 1]. Guarantees strictly axis-aligned motion with no diagonals.
 */
export function sampleOrthogonalPath(
  from: LiveWorldPosition,
  corner: { readonly x: number; readonly y: number; readonly z: number } | null,
  to: LiveWorldPosition,
  u: number,
): { readonly pos: LiveWorldPosition; readonly passedCorner: boolean } {
  const clampedU = Math.max(0, Math.min(1, u));
  if (!corner) {
    return {
      pos: {
        x: from.x + (to.x - from.x) * clampedU,
        y: from.y + (to.y - from.y) * clampedU,
        z: from.z + (to.z - from.z) * clampedU,
        facing: to.facing,
      },
      passedCorner: false,
    };
  }
  const d1 = Math.abs(corner.x - from.x) + Math.abs(corner.z - from.z);
  const d2 = Math.abs(to.x - corner.x) + Math.abs(to.z - corner.z);
  const total = d1 + d2;
  if (total <= 0) {
    return { pos: to, passedCorner: true };
  }
  const split = d1 / total;
  if (clampedU <= split && split > 0) {
    const t = clampedU / split;
    return {
      pos: {
        x: from.x + (corner.x - from.x) * t,
        y: from.y + (corner.y - from.y) * t,
        z: from.z + (corner.z - from.z) * t,
        facing: to.facing,
      },
      passedCorner: clampedU >= split,
    };
  }
  const t = split < 1 ? (clampedU - split) / (1 - split) : 1;
  return {
    pos: {
      x: corner.x + (to.x - corner.x) * t,
      y: corner.y + (to.y - corner.y) * t,
      z: corner.z + (to.z - corner.z) * t,
      facing: to.facing,
    },
    passedCorner: true,
  };
}

export function pruneTrailPoints(
  points: ReadonlyArray<LiveTrailPoint>,
  now: number,
  lifetimeMs: number = TRAIL_LIFETIME_MS,
): Array<LiveTrailPoint> {
  const cutoff = now - lifetimeMs;
  const kept: Array<LiveTrailPoint> = [];
  for (const p of points) {
    if (p.at >= cutoff) {
      kept.push(p);
    }
  }
  return kept;
}

export function appendTrailPoint(
  trailByZone: Readonly<Record<string, ReadonlyArray<LiveTrailPoint>>>,
  zoneId: number | null,
  pos: LiveWorldPosition | null,
  now: number,
  forceBreak = false,
): Readonly<Record<string, ReadonlyArray<LiveTrailPoint>>> {
  if (zoneId === null || !pos) {
    return trailByZone;
  }
  const key = String(zoneId);
  const prev = pruneTrailPoints(trailByZone[key] ?? [], now);
  const last = prev.at(-1);
  let breakBefore = forceBreak && prev.length > 0;
  let corner: { readonly x: number; readonly y: number; readonly z: number } | null = null;

  if (last) {
    const dx = pos.x - last.x;
    const dy = pos.y - last.y;
    const dz = pos.z - last.z;
    const distXZ = Math.hypot(dx, dz);
    if (!forceBreak && distXZ < TRAIL_MIN_STEP_FX && Math.abs(dy) < TRAIL_MIN_STEP_FX) {
      return trailByZone;
    }
    if (distXZ > TRAIL_BREAK_JUMP_FX) {
      breakBefore = true;
    } else if (!breakBefore) {
      corner = buildOrthogonalCorner(last, pos, pos.facing);
    }
  }

  const additions: Array<LiveTrailPoint> = [];
  if (corner) {
    additions.push({ x: corner.x, y: corner.y, z: corner.z, at: now });
  }
  additions.push(
    breakBefore
      ? { x: pos.x, y: pos.y, z: pos.z, breakBefore: true, at: now }
      : { x: pos.x, y: pos.y, z: pos.z, at: now },
  );

  const combined = [...prev, ...additions];
  const nextList =
    combined.length > MAX_TRAIL_POINTS_PER_ZONE
      ? combined.slice(combined.length - MAX_TRAIL_POINTS_PER_ZONE)
      : combined;

  // Keep insertion order fresh so oldest zones are evicted first when exceeding MAX_TRAIL_ZONES.
  const nextMap: Record<string, ReadonlyArray<LiveTrailPoint>> = {};
  const existingKeys = Object.keys(trailByZone).filter((k) => k !== key);
  const keepKeys =
    existingKeys.length >= MAX_TRAIL_ZONES
      ? existingKeys.slice(existingKeys.length - MAX_TRAIL_ZONES + 1)
      : existingKeys;
  for (const k of keepKeys) {
    const entry = trailByZone[k];
    if (entry) {
      const fresh = pruneTrailPoints(entry, now);
      if (fresh.length > 0) {
        nextMap[k] = fresh;
      }
    }
  }
  nextMap[key] = nextList;
  return nextMap;
}

interface LiveLocationHotData {
  liveLocation?: Writable<LiveLocationState>;
  livePeers?: Writable<ReadonlyArray<LivePeerSession>>;
}

type HotMeta = ImportMeta & {
  readonly hot?: {
    readonly data?: LiveLocationHotData;
    readonly dispose?: (cb: (data: LiveLocationHotData) => void) => void;
  };
};

const _hot = (import.meta as HotMeta).hot;
export const liveLocation: Writable<LiveLocationState> =
  _hot?.data?.liveLocation ?? writable<LiveLocationState>(EMPTY_LIVE_LOCATION);
export const livePeers: Writable<ReadonlyArray<LivePeerSession>> =
  _hot?.data?.livePeers ?? writable<ReadonlyArray<LivePeerSession>>([]);
if (_hot?.dispose) {
  _hot.dispose((data) => {
    data.liveLocation = liveLocation;
    data.livePeers = livePeers;
  });
}

export function setLiveSyncConnected(connected: boolean, opts?: { sharedFollower?: boolean }): void {
  liveLocation.update((cur) => {
    const nextShared = connected ? (opts?.sharedFollower ?? cur.sharedFollower) : false;
    if (cur.connected === connected && cur.sharedFollower === nextShared) {
      return cur;
    }
    return {
      ...cur,
      connected,
      sharedFollower: nextShared,
      updatedAt: Date.now(),
    };
  });
}

export function setLiveSessionMeta(params: { sessionId?: string; label?: string }): void {
  liveLocation.update((cur) => {
    const nextSession = params.sessionId !== undefined ? params.sessionId : cur.sessionId;
    const nextLabel = params.label !== undefined ? params.label : cur.label;
    if (nextSession === cur.sessionId && nextLabel === cur.label) {
      return cur;
    }
    return {
      ...cur,
      sessionId: nextSession,
      label: nextLabel,
      updatedAt: Date.now(),
    };
  });
}

export function updateLiveZone(params: {
  zoneId: number | null;
  zoneName?: string;
  zoneAnchor?: string;
  source?: LiveLocationSource;
  connected?: boolean;
  sessionId?: string;
  label?: string;
  pos?: LiveWorldPosition | null;
  keepPosIfSameZone?: boolean;
}): void {
  liveLocation.update((cur) => {
    const nextZone = params.zoneId === null || params.zoneId === undefined ? null : Number(params.zoneId);
    const sameZone = nextZone !== null && cur.zoneId === nextZone;
    let nextPos: LiveWorldPosition | null;
    if (params.pos !== undefined) {
      nextPos = params.pos;
    } else if (params.keepPosIfSameZone && sameZone) {
      nextPos = cur.pos;
    } else {
      nextPos = null;
    }
    const now = Date.now();
    const nextTrail =
      nextPos && nextZone !== null
        ? appendTrailPoint(cur.trailByZone, nextZone, nextPos, now, !sameZone)
        : cur.trailByZone;
    return {
      connected: params.connected ?? cur.connected,
      source: params.source ?? cur.source,
      sessionId: params.sessionId ?? cur.sessionId,
      label: params.label ?? cur.label,
      sharedFollower: (params.connected ?? cur.connected) ? cur.sharedFollower : false,
      zoneId: nextZone,
      zoneName: params.zoneName ?? (sameZone ? cur.zoneName : ''),
      zoneAnchor: params.zoneAnchor ?? (sameZone ? cur.zoneAnchor : ''),
      pos: nextPos,
      trailByZone: nextTrail,
      updatedAt: now,
    };
  });
}

export function updateLivePlayerPos(params: {
  zoneId: number;
  x: number;
  y: number;
  z: number;
  facing?: number | null;
  zoneName?: string;
  zoneAnchor?: string;
  sessionId?: string;
}): void {
  const zid = Number(params.zoneId);
  if (!Number.isFinite(zid)) {
    return;
  }
  const x = Number(params.x);
  const y = Number(params.y);
  const z = Number(params.z);
  if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) {
    return;
  }
  const rawFacing = params.facing === null || params.facing === undefined ? null : Number(params.facing);
  const facing =
    rawFacing !== null && Number.isFinite(rawFacing) && rawFacing >= 0 && rawFacing <= 3 ? rawFacing : null;

  liveLocation.update((cur) => {
    const now = Date.now();
    const pos: LiveWorldPosition = { x, y, z, facing };
    const enteredZone = cur.zoneId !== zid;
    return {
      connected: true,
      source: 'livesync',
      sessionId: params.sessionId || cur.sessionId,
      label: cur.label,
      sharedFollower: cur.sharedFollower,
      zoneId: zid,
      zoneName: params.zoneName ?? (cur.zoneId === zid ? cur.zoneName : ''),
      zoneAnchor: params.zoneAnchor ?? (cur.zoneId === zid ? cur.zoneAnchor : ''),
      pos,
      trailByZone: appendTrailPoint(cur.trailByZone, zid, pos, now, enteredZone),
      updatedAt: now,
    };
  });
}

export function clearLiveLocation(): void {
  liveLocation.set(EMPTY_LIVE_LOCATION);
}

export function getLiveLocationSnapshot(): LiveLocationState {
  return get(liveLocation);
}

export function getLivePeersSnapshot(): ReadonlyArray<LivePeerSession> {
  return get(livePeers);
}

export function upsertLivePeer(params: {
  id: string;
  host: string;
  label?: string;
  color?: string;
  sessionId?: string;
  status?: LivePeerStatus;
  connected?: boolean;
}): void {
  const id = String(params.id || '').trim();
  if (!id) {
    return;
  }
  const now = Date.now();
  livePeers.update((list) => {
    const idx = list.findIndex((p) => p.id === id);
    const cur = idx >= 0 ? list[idx] : undefined;
    if (cur) {
      const updated: LivePeerSession = {
        ...cur,
        host: params.host || cur.host,
        label: params.label !== undefined && params.label !== '' ? params.label : cur.label,
        color: params.color || cur.color,
        sessionId: params.sessionId !== undefined && params.sessionId !== '' ? params.sessionId : cur.sessionId,
        status: params.status ?? cur.status,
        connected: params.connected ?? cur.connected,
        updatedAt: now,
      };
      return [...list.slice(0, idx), updated, ...list.slice(idx + 1)];
    }
    const created: LivePeerSession = {
      id,
      sessionId: params.sessionId ?? '',
      host: params.host,
      label: params.label || params.host,
      color: params.color || pickPeerColor(list.length),
      connected: params.connected ?? false,
      status: params.status ?? 'connecting',
      zoneId: null,
      zoneName: '',
      pos: null,
      trailByZone: {},
      updatedAt: now,
    };
    return [...list, created];
  });
}

export function updateLivePeerZone(params: {
  id: string;
  zoneId: number | null;
  zoneName?: string;
  sessionId?: string;
  label?: string;
  connected?: boolean;
  status?: LivePeerStatus;
  pos?: LiveWorldPosition | null;
  keepPosIfSameZone?: boolean;
}): void {
  const now = Date.now();
  livePeers.update((list) =>
    list.map((cur) => {
      if (cur.id !== params.id) {
        return cur;
      }
      const nextZone = params.zoneId === null || params.zoneId === undefined ? null : Number(params.zoneId);
      const sameZone = nextZone !== null && cur.zoneId === nextZone;
      let nextPos: LiveWorldPosition | null;
      if (params.pos !== undefined) {
        nextPos = params.pos;
      } else if (params.keepPosIfSameZone && sameZone) {
        nextPos = cur.pos;
      } else {
        nextPos = null;
      }
      const nextTrail =
        nextPos && nextZone !== null
          ? appendTrailPoint(cur.trailByZone, nextZone, nextPos, now, !sameZone)
          : cur.trailByZone;
      return {
        ...cur,
        sessionId: params.sessionId || cur.sessionId,
        label: params.label || cur.label,
        connected: params.connected ?? cur.connected,
        status: params.status ?? cur.status,
        zoneId: nextZone,
        zoneName: params.zoneName ?? (sameZone ? cur.zoneName : ''),
        pos: nextPos,
        trailByZone: nextTrail,
        updatedAt: now,
      };
    }),
  );
}

export function updateLivePeerPos(params: {
  id: string;
  zoneId: number;
  x: number;
  y: number;
  z: number;
  facing?: number | null;
  zoneName?: string;
  sessionId?: string;
}): void {
  const zid = Number(params.zoneId);
  const x = Number(params.x);
  const y = Number(params.y);
  const z = Number(params.z);
  if (!Number.isFinite(zid) || !Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) {
    return;
  }
  const rawFacing = params.facing === null || params.facing === undefined ? null : Number(params.facing);
  const facing =
    rawFacing !== null && Number.isFinite(rawFacing) && rawFacing >= 0 && rawFacing <= 3 ? rawFacing : null;
  const now = Date.now();
  livePeers.update((list) =>
    list.map((cur) => {
      if (cur.id !== params.id) {
        return cur;
      }
      const pos: LiveWorldPosition = { x, y, z, facing };
      const enteredZone = cur.zoneId !== zid;
      return {
        ...cur,
        connected: true,
        status: 'live',
        sessionId: params.sessionId || cur.sessionId,
        zoneId: zid,
        zoneName: params.zoneName ?? (cur.zoneId === zid ? cur.zoneName : ''),
        pos,
        trailByZone: appendTrailPoint(cur.trailByZone, zid, pos, now, enteredZone),
        updatedAt: now,
      };
    }),
  );
}

export function removeLivePeer(id: string): void {
  livePeers.update((list) => list.filter((p) => p.id !== id));
}

export function clearLivePeers(): void {
  livePeers.set([]);
}

/** Rotation in degrees for an up-pointing chevron (0=N, 1=S, 2=W, 3=E). */
export function facingAngleDeg(facing: number | null | undefined): number | null {
  switch (facing) {
    case 0:
      return 0;
    case 1:
      return 180;
    case 2:
      return 270;
    case 3:
      return 90;
    default:
      return null;
  }
}

export function facingLabel(facing: number | null | undefined): string {
  switch (facing) {
    case 0:
      return 'N';
    case 1:
      return 'S';
    case 2:
      return 'W';
    case 3:
      return 'E';
    default:
      return '';
  }
}

export interface ProjectedMapPoint {
  readonly xPct: number;
  readonly yPct: number;
  readonly clampedX: number;
  readonly clampedY: number;
  readonly inBounds: boolean;
  readonly tileX: number;
  readonly tileZ: number;
}

/**
 * Project a BW2 VecFx32 world position onto an atlas image using its
 * [minX, minZ, spanX, spanZ, tilt] bounds from map_bounds.json.
 */
export function projectWorldPosToMap(bounds: MapBoundsTuple, pos: LiveWorldPosition): ProjectedMapPoint {
  const [minX, minZ, spanX, spanZ, tilt] = bounds;
  // BW2 world coords are fx32 (1/4096 world unit); renderer subtracts 256 so chunk (0,0) centers at 0.
  const wx = pos.x / 4096 - 256;
  const wy = pos.y / 4096;
  const wz = pos.z / 4096 - 256;
  const xPct = spanX > 0 ? ((wx - minX) / spanX) * 100 : 50;
  const yPct = spanZ > 0 ? ((wz - minZ - tilt * wy) / spanZ) * 100 : 50;
  const inBounds = xPct >= -2 && xPct <= 102 && yPct >= -2 && yPct <= 102;
  const clampedX = Math.max(1.5, Math.min(98.5, xPct));
  const clampedY = Math.max(1.5, Math.min(98.5, yPct));
  return {
    xPct,
    yPct,
    clampedX,
    clampedY,
    inBounds,
    tileX: pos.x >> 16,
    tileZ: pos.z >> 16,
  };
}

export interface ProjectedTrailPoint {
  readonly x: number;
  readonly y: number;
  readonly at: number;
}

/**
 * Project a zone's recorded breadcrumb trail onto a specific atlas map image, splitting on
 * warps/re-entries and out-of-bounds transitions (for split routes like Route 4 / Route 20),
 * pruning expired points older than `lifetimeMs`, and keeping all segments strictly orthogonal.
 */
export function projectLiveTrailForMap(
  bounds: MapBoundsTuple,
  trail: ReadonlyArray<LiveTrailPoint> | undefined,
  currentPos?: LiveWorldPosition | null,
  now: number = Date.now(),
  lifetimeMs: number = TRAIL_LIFETIME_MS,
): Array<Array<ProjectedTrailPoint>> {
  if (!trail || trail.length === 0) {
    return [];
  }
  const cutoff = now - lifetimeMs;
  const segments: Array<Array<ProjectedTrailPoint>> = [];
  let current: Array<ProjectedTrailPoint> = [];

  const pushPoint = (
    raw: { readonly x: number; readonly y: number; readonly z: number },
    at: number,
    breakBefore?: boolean,
    forceKeep = false,
  ) => {
    const pt = projectWorldPosToMap(bounds, { x: raw.x, y: raw.y, z: raw.z, facing: null });
    if (!pt.inBounds) {
      if (current.length >= 2) {
        segments.push(current);
      }
      current = [];
      return;
    }
    if (breakBefore && current.length > 0) {
      if (current.length >= 2) {
        segments.push(current);
      }
      current = [];
    }
    const prev = current.at(-1);
    if (!forceKeep && prev && Math.hypot(pt.clampedX - prev.x, pt.clampedY - prev.y) < 0.08) {
      return;
    }
    current.push({ x: pt.clampedX, y: pt.clampedY, at });
  };

  let lastLive: LiveTrailPoint | null = null;
  for (const tp of trail) {
    if (tp.at < cutoff) {
      if (current.length >= 2) {
        segments.push(current);
      }
      current = [];
      lastLive = null;
      continue;
    }
    if (lastLive && !tp.breakBefore) {
      const corner = buildOrthogonalCorner(lastLive, tp, null);
      if (corner) {
        pushPoint(corner, Math.round((lastLive.at + tp.at) / 2), false, true);
      }
    }
    pushPoint(tp, tp.at, tp.breakBefore);
    lastLive = tp;
  }
  if (currentPos && lastLive) {
    const jumpBreak = Math.hypot(currentPos.x - lastLive.x, currentPos.z - lastLive.z) > TRAIL_BREAK_JUMP_FX;
    if (!jumpBreak) {
      const corner = buildOrthogonalCorner(lastLive, currentPos, currentPos.facing);
      if (corner) {
        pushPoint(corner, now, false, true);
      }
    }
    pushPoint(currentPos, now, jumpBreak, true);
  }
  if (current.length >= 2) {
    segments.push(current);
  }
  return segments;
}

export interface LiveAtlasMatch {
  readonly mapKey: string;
  readonly point: ProjectedMapPoint;
}

/** Find all rendered atlas map keys belonging to `zoneId` with their projected coordinates. */
export function findLiveAtlasMatches(
  zoneId: number | null,
  pos: LiveWorldPosition | null,
  boundsData: MapBoundsDataset | null,
): Array<LiveAtlasMatch> {
  if (zoneId === null || zoneId === undefined || !pos || !boundsData) {
    return [];
  }
  const keys = boundsData.byZone[String(zoneId)];
  if (!keys || keys.length === 0) {
    return [];
  }
  const matches: Array<LiveAtlasMatch> = [];
  for (const mapKey of keys) {
    const b = boundsData.maps[mapKey];
    if (!b) {
      continue;
    }
    matches.push({ mapKey, point: projectWorldPosToMap(b, pos) });
  }
  return matches;
}

/**
 * Pick the best atlas map key for `zoneId` (handling split routes like Route 4 / Route 20
 * by selecting the split section whose bounds contain the player's current coordinates).
 */
export function pickPrimaryAtlasMapKey(
  zoneId: number | null,
  pos: LiveWorldPosition | null,
  boundsData: MapBoundsDataset | null,
  mapsMeta?: Record<string, MapMeta> | null,
): string | null {
  if (zoneId === null || zoneId === undefined) {
    return null;
  }
  const matches = findLiveAtlasMatches(zoneId, pos, boundsData);
  if (matches.length > 0) {
    // Prefer a non-90xxx primary map whose bounds contain the player, closest to center if overlapping.
    const inBounds = matches.filter((m) => m.point.inBounds);
    const pool = inBounds.length > 0 ? inBounds : matches;
    const sorted = [...pool].sort((a, b) => {
      const aPost = Number(a.mapKey) >= 90_000 ? 1 : 0;
      const bPost = Number(b.mapKey) >= 90_000 ? 1 : 0;
      if (aPost !== bPost) {
        return aPost - bPost;
      }
      const aDist = Math.hypot(a.point.xPct - 50, a.point.yPct - 50);
      const bDist = Math.hypot(b.point.xPct - 50, b.point.yPct - 50);
      return aDist - bDist;
    });
    return sorted[0]?.mapKey ?? null;
  }
  const key = String(zoneId);
  if (boundsData?.maps[key] || mapsMeta?.[key]) {
    return key;
  }
  const byZoneFirst = boundsData?.byZone[key]?.find((k) => Number(k) < 90_000) ?? boundsData?.byZone[key]?.[0];
  return byZoneFirst ?? null;
}

// Place-name prefix rules matching tools/guide/export_guide_extras.py + indoor/sub-zone names.
const WORLD_NODE_NAME_RULES: ReadonlyArray<readonly [nodeId: string, patterns: ReadonlyArray<string>]> = [
  // Johto (checked alongside Unova; longer/specific prefixes always win via best-length scoring)
  ['new-bark', ['new bark']],
  ['j-r29', ['route 29']],
  ['cherrygrove', ['cherrygrove']],
  ['j-r30', ['route 30']],
  ['j-r31', ['route 31']],
  ['violet', ['violet city', 'violet gym']],
  ['sprout-tower', ['sprout tower']],
  ['ruins-alph', ['ruins of alph', 'sinjoh']],
  ['j-r32', ['route 32']],
  ['union-cave', ['union cave']],
  ['j-r33', ['route 33']],
  ['azalea', ['azalea']],
  ['slowpoke-well', ['slowpoke well']],
  ['ilex', ['ilex forest']],
  ['j-r34', ['route 34']],
  ['goldenrod', ['goldenrod']],
  ['j-r35', ['route 35']],
  ['national-park', ['national park', 'pokéathlon dome', 'pokeathlon dome']],
  ['j-r36', ['route 36', 'route 37']],
  ['ecruteak', ['ecruteak', 'kimono', 'bellchime']],
  ['burned-tower', ['burned tower']],
  ['bell-tower', ['bell tower']],
  ['j-r38', ['route 38', 'route 39']],
  ['olivine', ['olivine city', 'olivine gym']],
  ['lighthouse', ['olivine lighthouse', 'lighthouse']],
  ['j-r40', ['route 40', 'route 41']],
  ['whirl-islands', ['whirl islands']],
  ['cianwood', ['cianwood', 'route 47', 'route 48', 'cliff cave', 'cliff edge', 'embedded tower']],
  ['safari-gate', ['safari zone']],
  ['j-r42', ['route 42']],
  ['mt-mortar', ['mt. mortar', 'mt mortar']],
  ['mahogany', ['mahogany']],
  ['j-r43', ['route 43']],
  ['lake-rage', ['lake of rage']],
  ['j-r44', ['route 44', 'ice path']],
  ['blackthorn', ['blackthorn']],
  ['dragons-den', ["dragon's den", 'dragon’s den']],
  ['dark-cave-north', ['dark cave (north)']],
  ['dark-cave', ['dark cave']],
  ['j-r45', ['route 45', 'route 46']],
  ['tohjo-falls', ['tohjo falls']],
  ['j-r27', ['route 27']],
  ['j-r26', ['route 26']],
  ['j-r28', ['route 28']],
  ['mt-silver', ['mt. silver', 'mt silver']],
  ['j-victory-road', ['johto victory road']],
  ['indigo', ['indigo plateau']],

  // Unova
  ['aspertia', ['aspertia']],
  ['r19', ['route 19']],
  ['floccesy-ranch', ['floccesy ranch']],
  ['floccesy', ['floccesy', 'pledge grove']],
  ['r20', ['route 20', 'cave of being']],
  ['virbank-complex', ['virbank complex']],
  ['virbank', ['virbank', 'pokéstar studios', 'pokestar studios']],
  ['castelia-sewers', ['castelia sewers', 'sewers side', 'relic passage']],
  [
    'castelia',
    [
      'castelia',
      'medal office',
      'royal unova',
      'liberty garden',
      'skyarrow bridge',
      'unity tower',
      'alley game corner',
    ],
  ],
  ['r4', ['route 4']],
  ['desert-resort', ['desert resort', 'relic castle']],
  ['join-avenue', ['join avenue']],
  [
    'nimbasa',
    ['nimbasa', 'gear station', 'battle subway', 'musical theater', 'old nimbasa', 'anville', 'entralink', 'entree'],
  ],
  ['r16', ['route 16', 'lostlorn forest']],
  ['r5', ['route 5']],
  ['driftveil-bridge', ['driftveil drawbridge']],
  [
    'driftveil',
    [
      'driftveil',
      'world tournament',
      'pwt',
      'clay tunnel',
      'cold storage',
      'underground ruins',
      'rock peak chamber',
      'iceberg chamber',
      'iron chamber',
    ],
  ],
  ['r6', ['route 6', 'mistralton cave', 'guidance chamber']],
  ['chargestone', ['chargestone cave']],
  ['mistralton', ['mistralton']],
  ['r7', ['route 7', 'celestial tower']],
  ['twist-mountain', ['twist mountain']],
  ['icirrus', ['icirrus', 'dragonspiral']],
  ['r8', ['route 8', 'moor of icirrus']],
  ['tubeline', ['tubeline bridge', 'bridge gate']],
  ['r9', ['route 9', 'shopping mall', "challenger's cave", 'challenger’s cave']],
  ['opelucid', ['opelucid']],
  ['r11', ['route 11']],
  ['village-bridge', ['village bridge']],
  ['r12', ['route 12']],
  ['lacunosa', ['lacunosa']],
  ['r13', ['route 13', 'giant chasm']],
  ['lentimas', ['lentimas', 'strange house']],
  ['reversal-mtn', ['reversal mountain', 'reversal mtn']],
  ['undella', ['undella', 'abyssal ruins', 'marine tube']],
  ['r14', ['route 14', 'abundant shrine']],
  ['black-city', ['black city', 'white forest', 'black tower', 'white treehollow', 'black gate']],
  ['r15', ['route 15', 'marvelous bridge', 'poké transfer lab', 'poke transfer lab']],
  ['r21', ['route 21', 'seaside cave']],
  ['humilau', ['humilau']],
  ['r22', ['route 22']],
  ['r23', ['route 23', 'badge check ruins']],
  [
    'victory-road',
    ['victory road', 'pokémon league', 'pokemon league', "n's castle", 'n’s castle', 'route 10', 'trial chamber'],
  ],
  [
    'striaton',
    [
      'striaton',
      'nacrene',
      'nuvema',
      'accumula',
      'pinwheel forest',
      'dreamyard',
      'rumination field',
      'wellspring cave',
      'route 1',
      'route 2',
      'route 3',
      'route 17',
      'route 18',
      'p2 laboratory',
      'nature preserve',
      'faraway island',
      'flower paradise',
    ],
  ],
];

const ROUTE_NUM_RE = /^route\s+(\d+)$/;

function normPlace(s: string): string {
  return String(s || '')
    .toLowerCase()
    .replaceAll(/[’‘]/g, "'")
    .replaceAll(/\s+/g, ' ')
    .trim();
}

function patternMatchesTitle(title: string, pattern: string): boolean {
  const m = ROUTE_NUM_RE.exec(pattern);
  if (m) {
    const num = m[1];
    const re = new RegExp(`(?:^|[^a-z0-9])route\\s+${num}(?!\\d)(?:[\\s\\u2014\\-(/]|$)`);
    return re.test(title);
  }
  return title.startsWith(pattern) || title.includes(pattern);
}

function matchNodeIdByName(rawName: string): string | null {
  const title = normPlace(rawName);
  if (!title) {
    return null;
  }
  let bestId: string | null = null;
  let bestScore = -1;
  for (const [nodeId, patterns] of WORLD_NODE_NAME_RULES) {
    for (const pat of patterns) {
      if (patternMatchesTitle(title, pat)) {
        // Prefer prefix matches and longer (more specific) patterns
        const score = pat.length * 2 + (title.startsWith(pat) ? 100 : 0);
        if (score > bestScore) {
          bestScore = score;
          bestId = nodeId;
        }
      }
    }
  }
  return bestId;
}

export interface LiveWorldMapTarget {
  readonly region: 'unova' | 'johto';
  readonly node: WorldMapNode;
}

/**
 * Resolve any ROM zoneId (exterior, interior, gym, dungeon floor, or gate) to its
 * corresponding World Map region and node in world_map.json.
 */
export function resolveLiveWorldMapNode(
  zoneId: number | null | undefined,
  zoneName: string,
  worldMap: WorldMapDataset | null,
  pfZones?: Record<string, [string, string]> | null,
  mapsMeta?: Record<string, MapMeta> | null,
): LiveWorldMapTarget | null {
  if (!worldMap || (zoneId === null && !zoneName)) {
    return null;
  }

  const nodeById = new Map<string, LiveWorldMapTarget>();
  for (const reg of ['unova', 'johto'] as const) {
    for (const node of worldMap.regions[reg].nodes) {
      nodeById.set(node.id, { region: reg, node });
    }
  }

  const zidStr = zoneId !== null && zoneId !== undefined ? String(zoneId) : '';
  const pfEntry = zidStr && pfZones ? pfZones[zidStr] : undefined;
  const meta = zidStr && mapsMeta ? mapsMeta[zidStr] : undefined;
  const parentZidStr = meta?.pz ? String(meta.pz) : '';
  const parentPfEntry = parentZidStr && pfZones ? pfZones[parentZidStr] : undefined;

  // 1. Name-based matching (handles Castelia vs Nimbasa cleanly + all interiors/sub-zones)
  const nameCandidates = [zoneName, pfEntry?.[0] ?? '', meta?.pt ?? '', meta?.t ?? '', parentPfEntry?.[0] ?? ''].filter(
    Boolean,
  );

  for (const cand of nameCandidates) {
    const matchedId = matchNodeIdByName(cand);
    if (matchedId) {
      const target = nodeById.get(matchedId);
      if (target) {
        return target;
      }
    }
  }

  // 2. Fallback: exact anchor / mapKeys lookup in world_map.json
  const anchorCandidates = new Set<string>();
  const keyCandidates = new Set<string>();
  if (zidStr) {
    keyCandidates.add(zidStr);
    anchorCandidates.add(`zone-${zidStr}`);
  }
  if (pfEntry?.[1]) {
    anchorCandidates.add(pfEntry[1]);
    const zm = /^zone-(\d+)$/.exec(pfEntry[1]);
    if (zm?.[1]) {
      keyCandidates.add(zm[1]);
    }
  }
  if (parentZidStr) {
    keyCandidates.add(parentZidStr);
    anchorCandidates.add(`zone-${parentZidStr}`);
  }

  for (const target of nodeById.values()) {
    if (target.node.anchor && anchorCandidates.has(target.node.anchor)) {
      return target;
    }
    if (target.node.mapKeys.some((mk) => keyCandidates.has(mk))) {
      return target;
    }
  }

  return null;
}
