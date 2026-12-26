/** Cross-tab BroadcastChannel coordinator so 3+ open tabs share one 3DS WebSocket (LS_MAX_WS_CLIENTS = 2). */

const LIVESYNC_BUS_CHANNEL = 'bb2-livesync-v1';

export type LiveSyncBusState = 'off' | 'connecting' | 'live' | 'error';

export type LiveSyncRawFrame = string | ArrayBuffer;

export type LiveSyncBusMessage =
  | { readonly kind: 'probe'; readonly tabId: string; readonly url: string }
  | { readonly kind: 'follower_join'; readonly tabId: string; readonly url: string }
  | { readonly kind: 'follower_bye'; readonly tabId: string; readonly url: string }
  | {
      readonly kind: 'leader_ack';
      readonly tabId: string;
      readonly url: string;
      readonly state: LiveSyncBusState;
      readonly statusMsg: string;
      readonly lastHello?: LiveSyncRawFrame | undefined;
      readonly lastSnapshot?: LiveSyncRawFrame | undefined;
      readonly lastPlayerPos?: LiveSyncRawFrame | undefined;
    }
  | {
      readonly kind: 'leader_state';
      readonly tabId: string;
      readonly url: string;
      readonly state: LiveSyncBusState;
      readonly statusMsg: string;
    }
  | { readonly kind: 'leader_hb'; readonly tabId: string; readonly url: string }
  | { readonly kind: 'leader_bye'; readonly tabId: string; readonly url: string }
  | { readonly kind: 'ws_msg'; readonly tabId: string; readonly url: string; readonly raw: LiveSyncRawFrame }
  | { readonly kind: 'ws_cmd'; readonly tabId: string; readonly url: string; readonly raw: string }
  | { readonly kind: 'peers_sync'; readonly tabId: string };

export interface LiveSyncBusLike {
  readonly tabId: string;
  readonly supported: boolean;
  post(msg: LiveSyncBusMessage): void;
  subscribe(listener: (msg: LiveSyncBusMessage) => void): () => void;
  close(): void;
}

function makeTabId(): string {
  try {
    if (typeof crypto !== 'undefined' && typeof crypto.getRandomValues === 'function') {
      const buf = new Uint32Array(2);
      crypto.getRandomValues(buf);
      return `${(buf[0] ?? 0).toString(16).padStart(8, '0')}${(buf[1] ?? 0).toString(16).padStart(8, '0')}`;
    }
  } catch {
    /* fallback below */
  }
  return `${Math.floor(Math.random() * 0xff_ff_ff_ff)
    .toString(16)
    .padStart(8, '0')}`;
}

export function normalizeBusWsUrl(url: string): string {
  return String(url || '')
    .trim()
    .replace(/\/+$/, '')
    .toLowerCase();
}

function isBusMessage(value: unknown): value is LiveSyncBusMessage {
  if (!value || typeof value !== 'object') {
    return false;
  }
  const obj = value as { kind?: unknown; tabId?: unknown };
  return typeof obj.kind === 'string' && typeof obj.tabId === 'string';
}

export function createLiveSyncBus(channelName: string = LIVESYNC_BUS_CHANNEL): LiveSyncBusLike {
  const tabId = makeTabId();
  const listeners = new Set<(msg: LiveSyncBusMessage) => void>();
  let channel: BroadcastChannel | null = null;

  if (typeof BroadcastChannel === 'function') {
    try {
      channel = new BroadcastChannel(channelName);
      channel.onmessage = (ev: MessageEvent) => {
        const data = ev.data;
        if (!isBusMessage(data) || data.tabId === tabId) {
          return;
        }
        for (const fn of listeners) {
          fn(data);
        }
      };
    } catch {
      channel = null;
    }
  }

  return {
    tabId,
    supported: channel !== null,
    post(msg: LiveSyncBusMessage) {
      if (!channel) {
        return;
      }
      try {
        channel.postMessage(msg);
      } catch {
        /* ignore closed channel */
      }
    },
    subscribe(listener: (msg: LiveSyncBusMessage) => void) {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    close() {
      listeners.clear();
      if (channel) {
        try {
          channel.close();
        } catch {
          /* ignore */
        }
        channel = null;
      }
    },
  };
}
