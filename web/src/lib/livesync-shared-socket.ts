import { isArrayBuffer, peekLiveSyncBinaryType } from './livesync-bin';
import { normalizeBusWsUrl } from './livesync-bus';
import type { LiveSyncBusLike, LiveSyncBusMessage, LiveSyncBusState, LiveSyncRawFrame } from './livesync-bus';

interface SharedSocketHandlers {
  readonly onState: (state: LiveSyncBusState, msg: string, role: 'leader' | 'follower') => void;
  readonly onMessage: (raw: LiveSyncRawFrame) => void;
  readonly onOpen?: (role: 'leader' | 'follower') => void;
  readonly onClose?: (intentional: boolean) => void;
}

export interface SharedLiveSocket {
  readonly url: string;
  readonly normalizedUrl: string;
  getRole(): 'probing' | 'leader' | 'follower' | 'closed';
  isLive(): boolean;
  send(raw: string): boolean;
  close(): void;
}

interface LiveSyncSocketLike {
  readonly readyState: number;
  binaryType?: string;
  onopen: ((ev: Event) => void) | null;
  onmessage: ((ev: MessageEvent) => void) | null;
  onerror: ((ev: Event) => void) | null;
  onclose: ((ev: CloseEvent) => void) | null;
  send(data: string): void;
  close(): void;
}

interface SharedSocketOptions {
  readonly probeMs?: number;
  readonly heartbeatMs?: number;
  readonly staleMs?: number;
  readonly createWebSocket?: (url: string) => LiveSyncSocketLike;
}

const DEFAULT_PROBE_MS = 160;
const DEFAULT_HEARTBEAT_MS = 3000;
const DEFAULT_STALE_MS = 7500;
const CACHED_JSON_TYPE_RE = /"type"\s*:\s*"(hello|snapshot|player_position)"/;

function isRawFrame(value: LiveSyncRawFrame | undefined): value is LiveSyncRawFrame {
  return typeof value === 'string' || isArrayBuffer(value);
}

function normalizeWsMessageEvent(ev: { readonly data: unknown }): LiveSyncRawFrame | null {
  const data = ev.data;
  if (typeof data === 'string') {
    return data.length > 0 ? data : null;
  }
  if (isArrayBuffer(data)) {
    return data.byteLength > 0 ? data : null;
  }
  if (ArrayBuffer.isView(data) && data.byteLength > 0) {
    const copy = new Uint8Array(data.byteLength);
    copy.set(new Uint8Array(data.buffer, data.byteOffset, data.byteLength));
    return copy.buffer;
  }
  return null;
}

function extractCachedFrame(
  raw: LiveSyncRawFrame,
): { kind: 'hello' | 'snapshot' | 'player_position'; raw: LiveSyncRawFrame } | null {
  if (isArrayBuffer(raw)) {
    const kind = peekLiveSyncBinaryType(raw);
    return kind ? { kind, raw } : null;
  }
  // Fast prefix scan avoids double JSON.parse on 12.5 Hz position frames and large snapshots.
  const head = raw.length > 96 ? raw.slice(0, 96) : raw;
  const m = CACHED_JSON_TYPE_RE.exec(head);
  if (m && (m[1] === 'hello' || m[1] === 'snapshot' || m[1] === 'player_position')) {
    return { kind: m[1], raw };
  }
  return null;
}

/** Open a tab-shared LiveSync WebSocket: probes BroadcastChannel for a leader, otherwise opens one socket and fails over on close. */
export function openSharedLiveSocket(
  bus: LiveSyncBusLike,
  url: string,
  handlers: SharedSocketHandlers,
  opts: SharedSocketOptions = {},
): SharedLiveSocket {
  const normUrl = normalizeBusWsUrl(url);
  const probeMs = opts.probeMs ?? DEFAULT_PROBE_MS;
  const heartbeatMs = opts.heartbeatMs ?? DEFAULT_HEARTBEAT_MS;
  const staleMs = opts.staleMs ?? DEFAULT_STALE_MS;
  const wsFactory = opts.createWebSocket ?? ((u: string) => new WebSocket(u));

  let role: 'probing' | 'leader' | 'follower' | 'closed' = 'probing';
  let live = false;
  let ws: LiveSyncSocketLike | null = null;
  let leaderTabId = '';
  let lastState: LiveSyncBusState = 'connecting';
  let lastStatusMsg = '';
  let lastHelloRaw: LiveSyncRawFrame | undefined;
  let lastSnapshotRaw: LiveSyncRawFrame | undefined;
  let lastPlayerPosRaw: LiveSyncRawFrame | undefined;
  const followers = new Set<string>();

  let probeTimer: ReturnType<typeof setTimeout> | null = null;
  let hbTimer: ReturnType<typeof setInterval> | null = null;
  let staleTimer: ReturnType<typeof setTimeout> | null = null;
  let failoverTimer: ReturnType<typeof setTimeout> | null = null;

  const clearTimers = () => {
    if (probeTimer !== null) {
      clearTimeout(probeTimer);
      probeTimer = null;
    }
    if (hbTimer !== null) {
      clearInterval(hbTimer);
      hbTimer = null;
    }
    if (staleTimer !== null) {
      clearTimeout(staleTimer);
      staleTimer = null;
    }
    if (failoverTimer !== null) {
      clearTimeout(failoverTimer);
      failoverTimer = null;
    }
  };

  const resetStaleWatchdog = () => {
    if (staleTimer !== null) {
      clearTimeout(staleTimer);
    }
    staleTimer = setTimeout(() => {
      if (role !== 'follower') {
        return;
      }
      scheduleFailover();
    }, staleMs);
  };

  const scheduleFailover = () => {
    if (role !== 'follower' || failoverTimer !== null) {
      return;
    }
    live = false;
    leaderTabId = '';
    const jitter = 60 + Math.floor(Math.random() * 180);
    failoverTimer = setTimeout(() => {
      failoverTimer = null;
      if (role !== 'follower') {
        return;
      }
      role = 'probing';
      startProbe();
    }, jitter);
  };

  const broadcastState = (state: LiveSyncBusState, msg: string) => {
    lastState = state;
    lastStatusMsg = msg;
    if (role === 'leader') {
      bus.post({ kind: 'leader_state', tabId: bus.tabId, url: normUrl, state, statusMsg: msg });
    }
  };

  const promoteToLeader = () => {
    if (role === 'closed') {
      return;
    }
    clearTimers();
    role = 'leader';
    leaderTabId = bus.tabId;
    live = false;
    broadcastState('connecting', '');
    handlers.onState('connecting', '', 'leader');

    let sock: LiveSyncSocketLike;
    try {
      sock = wsFactory(url);
      if ('binaryType' in sock) {
        sock.binaryType = 'arraybuffer';
      }
    } catch (error) {
      const msg = error instanceof Error ? error.message : String(error);
      broadcastState('error', msg);
      handlers.onState('error', msg, 'leader');
      handlers.onClose?.(false);
      return;
    }
    ws = sock;

    hbTimer = setInterval(() => {
      if (role === 'leader') {
        bus.post({ kind: 'leader_hb', tabId: bus.tabId, url: normUrl });
      }
    }, heartbeatMs);

    sock.onopen = () => {
      if (ws !== sock || role !== 'leader') {
        try {
          sock.close();
        } catch {
          /* ignore */
        }
        return;
      }
      live = true;
      broadcastState('live', '');
      handlers.onState('live', '', 'leader');
      handlers.onOpen?.('leader');
    };

    sock.onmessage = (ev: { readonly data: unknown }) => {
      if (ws !== sock || role !== 'leader') {
        return;
      }
      const raw = normalizeWsMessageEvent(ev);
      if (!raw) {
        return;
      }
      const cached = extractCachedFrame(raw);
      if (cached?.kind === 'hello') {
        lastHelloRaw = cached.raw;
      } else if (cached?.kind === 'snapshot') {
        lastSnapshotRaw = cached.raw;
      } else if (cached?.kind === 'player_position') {
        lastPlayerPosRaw = cached.raw;
      }
      if (followers.size > 0) {
        bus.post({ kind: 'ws_msg', tabId: bus.tabId, url: normUrl, raw });
      }
      handlers.onMessage(raw);
    };

    sock.onerror = () => {
      if (ws !== sock || role !== 'leader') {
        return;
      }
      live = false;
      broadcastState('error', '');
      handlers.onState('error', '', 'leader');
    };

    sock.onclose = () => {
      if (ws !== sock) {
        return;
      }
      ws = null;
      live = false;
      const wasClosed = role === 'closed';
      if (!wasClosed) {
        broadcastState('error', '');
        handlers.onState('error', '', 'leader');
        handlers.onClose?.(false);
      }
    };
  };

  const enterFollower = (ack: Extract<LiveSyncBusMessage, { kind: 'leader_ack' }>) => {
    clearTimers();
    role = 'follower';
    leaderTabId = ack.tabId;
    live = ack.state === 'live';
    lastState = ack.state;
    lastStatusMsg = ack.statusMsg;
    followers.clear();
    bus.post({ kind: 'follower_join', tabId: bus.tabId, url: normUrl });
    resetStaleWatchdog();
    handlers.onState(ack.state, ack.statusMsg, 'follower');
    if (live) {
      handlers.onOpen?.('follower');
    }
    if (isRawFrame(ack.lastHello)) {
      handlers.onMessage(ack.lastHello);
    }
    if (isRawFrame(ack.lastSnapshot)) {
      handlers.onMessage(ack.lastSnapshot);
    }
    if (isRawFrame(ack.lastPlayerPos)) {
      handlers.onMessage(ack.lastPlayerPos);
    }
  };

  const startProbe = () => {
    if (!bus.supported) {
      promoteToLeader();
      return;
    }
    bus.post({ kind: 'probe', tabId: bus.tabId, url: normUrl });
    probeTimer = setTimeout(() => {
      probeTimer = null;
      if (role === 'probing') {
        promoteToLeader();
      }
    }, probeMs);
  };

  const unsubBus = bus.subscribe((msg) => {
    if (role === 'closed') {
      return;
    }
    if ('url' in msg && msg.url !== normUrl) {
      return;
    }
    switch (msg.kind) {
      case 'probe': {
        if (role === 'leader') {
          followers.add(msg.tabId);
          bus.post({
            kind: 'leader_ack',
            tabId: bus.tabId,
            url: normUrl,
            state: lastState,
            statusMsg: lastStatusMsg,
            lastHello: lastHelloRaw,
            lastSnapshot: lastSnapshotRaw,
            lastPlayerPos: lastPlayerPosRaw,
          });
        }
        break;
      }
      case 'follower_join': {
        if (role === 'leader') {
          followers.add(msg.tabId);
        }
        break;
      }
      case 'follower_bye': {
        if (role === 'leader') {
          followers.delete(msg.tabId);
        }
        break;
      }
      case 'leader_ack': {
        if (role === 'probing') {
          enterFollower(msg);
        } else if (role === 'leader' && msg.tabId < bus.tabId) {
          // Deterministic tie-breaker if two tabs promoted simultaneously: lower tabId stays leader.
          if (ws) {
            const old = ws;
            ws = null;
            try {
              old.close();
            } catch {
              /* ignore */
            }
          }
          enterFollower(msg);
        }
        break;
      }
      case 'leader_state': {
        if (role === 'probing') {
          enterFollower({
            kind: 'leader_ack',
            tabId: msg.tabId,
            url: msg.url,
            state: msg.state,
            statusMsg: msg.statusMsg,
          });
          break;
        }
        if (role === 'follower' && (!leaderTabId || msg.tabId === leaderTabId)) {
          leaderTabId = msg.tabId;
          const wasLive = live;
          live = msg.state === 'live';
          lastState = msg.state;
          lastStatusMsg = msg.statusMsg;
          resetStaleWatchdog();
          handlers.onState(msg.state, msg.statusMsg, 'follower');
          if (!wasLive && live) {
            handlers.onOpen?.('follower');
          }
        }
        break;
      }
      case 'leader_hb': {
        if (role === 'follower' && (!leaderTabId || msg.tabId === leaderTabId)) {
          leaderTabId = msg.tabId;
          resetStaleWatchdog();
        }
        break;
      }
      case 'leader_bye': {
        if (role === 'follower' && msg.tabId === leaderTabId) {
          scheduleFailover();
        }
        break;
      }
      case 'ws_msg': {
        if (role === 'follower' && (!leaderTabId || msg.tabId === leaderTabId)) {
          leaderTabId = msg.tabId;
          resetStaleWatchdog();
          handlers.onMessage(msg.raw);
        }
        break;
      }
      case 'ws_cmd': {
        if (role === 'leader') {
          followers.add(msg.tabId);
          if (ws?.readyState === 1) {
            try {
              ws.send(msg.raw);
            } catch {
              /* ignore */
            }
          }
        }
        break;
      }
      default:
        break;
    }
  });

  const handleUnload = () => {
    if (role === 'leader') {
      bus.post({ kind: 'leader_bye', tabId: bus.tabId, url: normUrl });
    } else if (role === 'follower') {
      bus.post({ kind: 'follower_bye', tabId: bus.tabId, url: normUrl });
    }
  };
  if (typeof window !== 'undefined') {
    window.addEventListener('beforeunload', handleUnload);
  }

  startProbe();

  return {
    url,
    normalizedUrl: normUrl,
    getRole: () => role,
    isLive: () => live,
    send(raw: string): boolean {
      if (role === 'leader') {
        if (ws?.readyState !== 1) {
          return false;
        }
        try {
          ws.send(raw);
          return true;
        } catch {
          return false;
        }
      }
      if (role === 'follower' && live) {
        bus.post({ kind: 'ws_cmd', tabId: bus.tabId, url: normUrl, raw });
        return true;
      }
      return false;
    },
    close() {
      if (role === 'closed') {
        return;
      }
      const prevRole = role;
      role = 'closed';
      live = false;
      followers.clear();
      clearTimers();
      unsubBus();
      if (typeof window !== 'undefined') {
        window.removeEventListener('beforeunload', handleUnload);
      }
      if (prevRole === 'leader') {
        bus.post({ kind: 'leader_bye', tabId: bus.tabId, url: normUrl });
      } else if (prevRole === 'follower') {
        bus.post({ kind: 'follower_bye', tabId: bus.tabId, url: normUrl });
      }
      if (ws) {
        const sock = ws;
        ws = null;
        try {
          sock.close();
        } catch {
          /* ignore */
        }
      }
      handlers.onClose?.(true);
    },
  };
}
