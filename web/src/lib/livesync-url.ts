// Pure URL, RFC 1918 LAN TLS (*.lan.pokebw.dev), Cloud Mirror, and QR payload
// Helpers for 3DS C-Gear LiveSync.

export const LS_DEFAULT_PORT = '8765';
export const LS_LAN_TLS_DOMAIN = 'lan.pokebw.dev';
export const LS_DEFAULT_RELAY_URL = 'https://unova-link.arcanus-studio.workers.dev';

export type LiveSyncMode = 'lan-tls' | 'cloud' | 'lan';

export interface LiveSyncResolveOptions {
  isHttps?: boolean;
  relayBaseUrl?: string;
}

export interface LiveSyncConnectionMeta {
  url: string;
  mode: LiveSyncMode;
  label: string;
  lanIp: string;
  lanHost: string;
  cloudToken: string;
  httpBase: string;
}

export interface LanDiscoveredDevice {
  ip: string;
  port: number;
  hostname: string;
  wssUrl: string;
  mdns: string;
  lastSeenMs: number;
}

export function isRfc1918Ipv4(host: string): boolean {
  const s = String(host || '').trim();
  const m = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(s);

  if (!m) {
    return false;
  }

  const octets = m.slice(1);
  const nums: Array<number> = [];

  for (const part of octets) {
    if (part.length > 1 && part.startsWith('0')) {
      return false;
    }

    const n = Number(part);

    if (!Number.isInteger(n) || n < 0 || n > 255) {
      return false;
    }

    nums.push(n);
  }

  const [a, b = -1] = nums;

  if (a === 10) {
    return true;
  }

  if (a === 172 && b >= 16 && b <= 31) {
    return true;
  }

  if (a === 192 && b === 168) {
    return true;
  }

  return false;
}

export function formatLanTlsHost(ip: string, domain = LS_LAN_TLS_DOMAIN): string {
  const clean = String(ip || '').trim();

  if (!isRfc1918Ipv4(clean)) {
    return '';
  }

  return `${clean.replaceAll('.', '-')}.${domain}`;
}

export function isLanTlsHost(hostname: string, domain = LS_LAN_TLS_DOMAIN): boolean {
  const clean = String(hostname || '')
    .trim()
    .toLowerCase()
    .replace(/\.$/, '');

  const suffix = `.${domain.toLowerCase()}`;

  if (!clean.endsWith(suffix)) {
    return false;
  }

  const label = clean.slice(0, -suffix.length);

  return /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(label);
}

export function extractMdnsHost(hostOrUrl: string): string {
  let host = String(hostOrUrl || '').trim();

  if (!host) {
    return '';
  }

  if (/^[a-z][a-z0-9+.-]*:\/\//i.test(host)) {
    try {
      host = new URL(host).hostname;
    } catch {
      return '';
    }
  } else {
    host = host.replace(/\/.*$/, '').replace(/:\d{1,5}$/, '');
  }

  const clean = host.toLowerCase().replace(/\.$/, '');

  return /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.local$/.test(clean) ? clean : '';
}

export function lanDiscoverUrl(mdnsHost = '', relayBaseUrl = LS_DEFAULT_RELAY_URL): string {
  const base = String(relayBaseUrl || LS_DEFAULT_RELAY_URL).replace(/\/+$/, '');
  const mdns = extractMdnsHost(mdnsHost);

  return `${base}/api/v1/lan/discover${mdns ? '?mdns=' + encodeURIComponent(mdns) : ''}`;
}

export interface RawLanDiscoveredDevice {
  readonly ip?: string | null;
  readonly port?: number | string | null;
  readonly hostname?: string | null;
  readonly wssUrl?: string | null;
  readonly mdns?: string | null;
  readonly lastSeenMs?: number | string | null;
}

export interface LanDiscoverPayload {
  readonly ok?: boolean | null;
  readonly devices?: ReadonlyArray<RawLanDiscoveredDevice | null | undefined> | null;
  readonly matched?: RawLanDiscoveredDevice | null;
}

function normalizeDiscoveredDevice(raw: RawLanDiscoveredDevice | null | undefined): LanDiscoveredDevice | null {
  if (!raw || typeof raw !== 'object') {
    return null;
  }

  const ip = typeof raw.ip === 'string' && isRfc1918Ipv4(raw.ip) ? raw.ip.trim() : '';
  const portNum = Number(raw.port) || Number(LS_DEFAULT_PORT);
  const port = Number.isInteger(portNum) && portNum > 0 && portNum <= 65_535 ? portNum : 8765;

  const hostname =
    typeof raw.hostname === 'string' && isLanTlsHost(raw.hostname)
      ? raw.hostname.trim().toLowerCase()
      : ip
        ? formatLanTlsHost(ip)
        : '';

  const rawWss = typeof raw.wssUrl === 'string' ? raw.wssUrl.trim() : '';

  const wssUrl = rawWss
    ? resolveLiveSyncWsUrl(rawWss, { isHttps: true })
    : hostname
      ? `wss://${hostname}:${port}/ws`
      : '';

  if (!wssUrl || !isLanTlsWsUrl(wssUrl)) {
    return null;
  }

  const mdns = typeof raw.mdns === 'string' ? extractMdnsHost(raw.mdns) || raw.mdns.trim().toLowerCase() : '';
  const lastSeenMs = Number(raw.lastSeenMs) || 0;

  return {
    ip: ip || parseLanTlsIp(wssUrl),
    port,
    hostname: hostname || new URL(wssUrl).hostname,
    wssUrl,
    mdns,
    lastSeenMs,
  };
}

export function selectDiscoveredLanDevice(
  payload: LanDiscoverPayload | null | undefined,
  preferredMdns = '',
): LanDiscoveredDevice | null {
  if (!payload || typeof payload !== 'object') {
    return null;
  }

  if (payload.ok === false) {
    return null;
  }

  const want = extractMdnsHost(preferredMdns);

  const list = Array.isArray(payload.devices)
    ? payload.devices.flatMap((entry) => {
        const device = normalizeDiscoveredDevice(entry);
        return device ? [device] : [];
      })
    : [];

  if (want) {
    const exact = list.find((d) => d.mdns === want);

    if (exact) {
      return exact;
    }
  }

  const matched = normalizeDiscoveredDevice(payload.matched);

  if (matched) {
    return matched;
  }

  return list[0] || null;
}

export function parseLanTlsIp(hostOrUrl: string, domain = LS_LAN_TLS_DOMAIN): string {
  let host = String(hostOrUrl || '').trim();

  if (!host) {
    return '';
  }

  if (/^[a-z][a-z0-9+.-]*:\/\//i.test(host)) {
    try {
      host = new URL(host).hostname;
    } catch {
      return '';
    }
  } else {
    host = host.replace(/\/.*$/, '').replace(/:\d{1,5}$/, '');
  }

  if (!isLanTlsHost(host, domain)) {
    return '';
  }

  const suffix = `.${domain.toLowerCase()}`;
  const label = host.toLowerCase().replace(/\.$/, '').slice(0, -suffix.length);
  const ip = label.replaceAll('-', '.');

  return isRfc1918Ipv4(ip) ? ip : '';
}

export function extractCloudToken(str: string): string {
  const s = String(str || '').trim();

  if (/^pokebw-[a-z0-9_-]{4,64}$/i.test(s)) {
    return s;
  }

  const m = /^\/?livesync\/([a-z0-9_-]{4,64})\/?$/i.exec(s);

  return m ? (m[1] ?? '') : '';
}

export function cloudWsForToken(rawTok: string, relayBaseUrl = LS_DEFAULT_RELAY_URL): string {
  const tok = String(rawTok || '')
    .trim()
    .replace(/^\/?livesync\//i, '')
    .replace(/\/+$/, '');

  const relay = String(relayBaseUrl || LS_DEFAULT_RELAY_URL).replace(/\/+$/, '');
  const wsBase = relay.replace(/^https:/i, 'wss:').replace(/^http:/i, 'ws:');

  return `${wsBase}/livesync/${encodeURIComponent(tok)}`;
}

export function isLoopbackWsUrl(url: string): boolean {
  return /^ws:\/\/(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:\/|$)/i.test(String(url || ''));
}

export function isCloudMirrorWsUrl(url: string): boolean {
  return /^wss?:\/\/[^/]+\/livesync\/[a-z0-9_-]+(?:\/|\?|$)/i.test(String(url || ''));
}

export function isLanTlsWsUrl(url: string, domain = LS_LAN_TLS_DOMAIN): boolean {
  try {
    const u = new URL(String(url || ''));

    return u.protocol === 'wss:' && isLanTlsHost(u.hostname, domain);
  } catch {
    return false;
  }
}

function buildLanTlsWsUrl(host: string, port?: string, pathAndSearch?: string): string {
  const p = port || LS_DEFAULT_PORT;
  const path = pathAndSearch && /^\/ws(?:$|\?)/i.test(pathAndSearch) ? pathAndSearch : '/ws';

  return `wss://${host.toLowerCase()}:${p}${path}`;
}

export function resolveLiveSyncWsUrl(rawInput: string, opts: LiveSyncResolveOptions = {}): string {
  const raw = String(rawInput || '').trim();
  const isHttps = Boolean(opts.isHttps);
  const relay = opts.relayBaseUrl || LS_DEFAULT_RELAY_URL;

  if (!raw) {
    return isHttps ? '' : `ws://pokebw.local:${LS_DEFAULT_PORT}/ws`;
  }

  // 1. Full URL with explicit scheme
  if (/^(?:https?|wss?):\/\//i.test(raw)) {
    try {
      const u = new URL(raw);

      if (isLanTlsHost(u.hostname)) {
        return buildLanTlsWsUrl(u.hostname, u.port, u.pathname + u.search);
      }

      if (isHttps && (u.protocol === 'http:' || u.protocol === 'ws:') && isRfc1918Ipv4(u.hostname)) {
        return buildLanTlsWsUrl(formatLanTlsHost(u.hostname), u.port, u.pathname + u.search);
      }

      if (u.protocol === 'wss:' || u.protocol === 'ws:') {
        return raw;
      }

      if (u.protocol === 'https:') {
        if (/\/livesync\/|\/ws(?:$|\?)/i.test(u.pathname)) {
          return `wss://${u.host}${u.pathname}${u.search}`;
        }

        return `wss://${u.host}/ws`;
      }

      // http:// on non-HTTPS page or non-RFC1918 host (e.g. localhost / pokebw.local)
      const needsDefaultPort =
        !u.port &&
        (/^(?:\d{1,3}\.){3}\d{1,3}$/.test(u.hostname) || /^(?:localhost|[a-z0-9-]+\.local)$/i.test(u.hostname));

      const hostPort = needsDefaultPort ? `${u.hostname}:${LS_DEFAULT_PORT}` : u.host;

      return `ws://${hostPort}/ws`;
    } catch {
      // Fall through to bare host parsing
    }
  }

  // 2. Cloud Mirror token (pokebw-xxxxxxxx) or host/livesync/<token>
  const tok = extractCloudToken(raw);

  if (tok) {
    return cloudWsForToken(tok, relay);
  }

  if (/^[a-z0-9.-]+(?::\d{2,5})?\/livesync\/[a-z0-9_-]+$/i.test(raw)) {
    return `wss://${raw.replace(/^\/+/, '')}`;
  }

  // 3. Bare host / IP[:port][/path]
  let clean = raw
    .replace(/^https?:\/\//i, '')
    .replace(/^wss?:\/\//i, '')
    .replace(/\/.*$/, '');

  const hp = /^([^:]+?)(?::(\d{1,5}))?$/.exec(clean);

  if (hp) {
    const host = hp[1] ?? '';
    const port = hp[2] || '';

    if (isLanTlsHost(host)) {
      return buildLanTlsWsUrl(host, port);
    }

    if (isHttps && isRfc1918Ipv4(host)) {
      return buildLanTlsWsUrl(formatLanTlsHost(host), port);
    }
  }

  if (
    !/:\d{2,5}$/.test(clean) &&
    (/^(?:\d{1,3}\.){3}\d{1,3}$/.test(clean) || /^(?:localhost|[a-z0-9-]+\.local)$/i.test(clean))
  ) {
    clean += `:${LS_DEFAULT_PORT}`;
  }

  return `ws://${clean}/ws`;
}

export function httpBaseFromWsUrl(wsUrl: string, fallbackHost = `pokebw.local:${LS_DEFAULT_PORT}`): string {
  const url = String(wsUrl || '').trim();

  if (/^wss:\/\//i.test(url)) {
    try {
      const u = new URL(url.replace(/^wss:/i, 'https:'));

      return u.origin + u.pathname.replace(/\/ws$/i, '');
    } catch {
      // Fall through
    }
  }

  if (/^ws:\/\//i.test(url)) {
    try {
      const u = new URL(url.replace(/^ws:/i, 'http:'));

      return u.origin + u.pathname.replace(/\/ws$/i, '');
    } catch {
      // Fall through
    }
  }

  const h = String(fallbackHost || `pokebw.local:${LS_DEFAULT_PORT}`)
    .trim()
    .replace(/^https?:\/\//i, '')
    .replace(/^wss?:\/\//i, '')
    .replace(/\/.*$/, '');

  return `http://${h}`;
}

export function describeLiveSyncConnection(wsUrl: string): LiveSyncConnectionMeta {
  const url = String(wsUrl || '').trim();

  if (isCloudMirrorWsUrl(url)) {
    const cloudToken = (/\/livesync\/([^/?#]+)/i.exec(url) || [])[1] || '';

    return {
      url,
      mode: 'cloud',
      label: cloudToken || url,
      lanIp: '',
      lanHost: '',
      cloudToken,
      httpBase: httpBaseFromWsUrl(url),
    };
  }

  if (isLanTlsWsUrl(url)) {
    try {
      const u = new URL(url);
      const lanIp = parseLanTlsIp(u.hostname);

      return {
        url,
        mode: 'lan-tls',
        label: lanIp || u.hostname,
        lanIp,
        lanHost: u.host,
        cloudToken: '',
        httpBase: httpBaseFromWsUrl(url),
      };
    } catch {
      // Fall through
    }
  }

  return {
    url,
    mode: 'lan',
    label: url,
    lanIp: '',
    lanHost: '',
    cloudToken: '',
    httpBase: httpBaseFromWsUrl(url),
  };
}

export function parseLiveSyncQrPayload(raw: string, opts: LiveSyncResolveOptions = {}): string {
  const txt = String(raw || '').trim();

  if (!txt) {
    return '';
  }

  const isHttps = Boolean(opts.isHttps);
  const relay = opts.relayBaseUrl || LS_DEFAULT_RELAY_URL;

  // 1. JSON payload (supports direct LAN TLS fields from /api/v1/health & /api/v1/cloud/relay)
  if (txt.startsWith('{') && txt.endsWith('}')) {
    try {
      const obj = JSON.parse(txt);

      const lanTlsCand =
        obj.lanWssUrl ||
        obj.lanWss ||
        obj.wssUrl ||
        (obj.lanTlsReady !== false && obj.lanTlsHostname
          ? buildLanTlsWsUrl(String(obj.lanTlsHostname), obj.port ? String(obj.port) : '')
          : '');

      const tok = obj.token || obj.cloudMirrorToken || '';

      const cloudCand =
        obj.cloudWs ||
        obj.cloudMirrorUrl ||
        obj.cloud ||
        obj.mirror ||
        (tok ? cloudWsForToken(String(tok), relay) : '');

      const lanCand = obj.ws || obj.url || obj.livesync || obj.host || obj.ip || '';

      const first = isHttps
        ? lanTlsCand || (obj.lanTlsReady === true ? lanCand : '') || cloudCand || lanCand
        : lanCand || lanTlsCand || cloudCand;

      if (first) {
        return parseLiveSyncQrPayload(String(first), opts);
      }
    } catch {
      // Ignore invalid JSON
    }
  }

  // 2. Full URL (http/https/ws/wss)  -  check query/hash params first
  if (/^(?:https?|wss?):\/\//i.test(txt)) {
    try {
      const u = new URL(txt);
      const qLanTls = u.searchParams.get('lanWssUrl') || u.searchParams.get('lanWss') || u.searchParams.get('wss');
      const qCloud = u.searchParams.get('cloudWs') || u.searchParams.get('cloud') || u.searchParams.get('token');
      const qLan = u.searchParams.get('livesync') || u.searchParams.get('sync') || u.searchParams.get('host');
      const qp = isHttps ? qLanTls || qCloud || qLan : qLan || qLanTls || qCloud;

      if (qp) {
        return parseLiveSyncQrPayload(qp, opts);
      }

      const hLanTls = /(?:lanWssUrl|lanWss|wss)=([^&]+)/i.exec(u.hash || '');
      const hCloud = /(?:cloudWs|cloud|token)=([^&]+)/i.exec(u.hash || '');
      const hLan = /(?:livesync|sync|host)=([^&]+)/i.exec(u.hash || '');
      const hm = isHttps ? hLanTls || hCloud || hLan : hLan || hLanTls || hCloud;

      if (hm) {
        return parseLiveSyncQrPayload(decodeURIComponent(hm[1] ?? ''), opts);
      }

      if (isLanTlsHost(u.hostname)) {
        return buildLanTlsWsUrl(u.hostname, u.port, u.pathname + u.search);
      }

      if (/^wss:/i.test(txt)) {
        return txt;
      }

      if (/^https:/i.test(txt) && /\/livesync\/[a-z0-9_-]+/i.test(u.pathname)) {
        return `wss://${u.host}${u.pathname}${u.search}`;
      }

      if (isHttps && isRfc1918Ipv4(u.hostname)) {
        return buildLanTlsWsUrl(formatLanTlsHost(u.hostname), u.port, u.pathname + u.search);
      }

      if (u.host) {
        return u.port ? u.host : `${u.hostname}:${LS_DEFAULT_PORT}`;
      }
    } catch {
      // Fall through
    }
  }

  // 3. Bare Cloud Mirror token (e.g. pokebw-6cb9fe22) or host/livesync/<token>
  const tok = extractCloudToken(txt);

  if (tok) {
    return cloudWsForToken(tok, relay);
  }

  if (/^[a-z0-9.-]+(?::\d{2,5})?\/livesync\/[a-z0-9_-]+$/i.test(txt)) {
    return `wss://${txt.replace(/^\/+/, '')}`;
  }

  // 4. Bare host/IP[:port][/path]
  const bare = txt.replace(/\/.*$/, '').trim();
  const hp = /^([^:]+?)(?::(\d{1,5}))?$/.exec(bare);

  if (hp) {
    const host = hp[1] ?? '';
    const port = hp[2] || '';

    if (isLanTlsHost(host)) {
      return buildLanTlsWsUrl(host, port);
    }

    if (isHttps && isRfc1918Ipv4(host)) {
      return buildLanTlsWsUrl(formatLanTlsHost(host), port);
    }
  }

  if (/^[a-z0-9.-]+:\d{2,5}$/i.test(bare)) {
    return bare;
  }

  if (/^(?:\d{1,3}\.){3}\d{1,3}$/.test(bare) || /^[a-z0-9-]+\.local$/i.test(bare)) {
    return `${bare}:${LS_DEFAULT_PORT}`;
  }

  return '';
}
