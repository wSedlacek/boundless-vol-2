// Pure URL, RFC 1918 LAN TLS (*.lan.pokebw.dev), and QR payload
// Helpers for 3DS C-Gear LiveSync.

export const LS_DEFAULT_PORT = '8765';
export const LS_LAN_TLS_DOMAIN = 'lan.pokebw.dev';
export const LS_RECENT_HOSTS_MAX = 4;

export type LiveSyncMode = 'lan-tls' | 'lan';

export interface LiveSyncResolveOptions {
  isHttps?: boolean;
}

export interface LiveSyncConnectionMeta {
  url: string;
  mode: LiveSyncMode;
  label: string;
  lanIp: string;
  lanHost: string;
  httpBase: string;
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

export function isLoopbackWsUrl(url: string): boolean {
  return /^ws:\/\/(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:\/|$)/i.test(String(url || ''));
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

  if (!raw) {
    return '';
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
        if (/\/ws(?:$|\?)/i.test(u.pathname)) {
          return `wss://${u.host}${u.pathname}${u.search}`;
        }

        return `wss://${u.host}/ws`;
      }

      // http:// on non-HTTPS page or loopback
      const needsDefaultPort =
        !u.port && (/^(?:\d{1,3}\.){3}\d{1,3}$/.test(u.hostname) || /^localhost$/i.test(u.hostname));

      const hostPort = needsDefaultPort ? `${u.hostname}:${LS_DEFAULT_PORT}` : u.host;

      return `ws://${hostPort}/ws`;
    } catch {
      // Fall through to bare host parsing
    }
  }

  // 2. Bare host / IP[:port][/path]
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

  if (!/:\d{2,5}$/.test(clean) && (/^(?:\d{1,3}\.){3}\d{1,3}$/.test(clean) || /^localhost$/i.test(clean))) {
    clean += `:${LS_DEFAULT_PORT}`;
  }

  return `ws://${clean}/ws`;
}

export function httpBaseFromWsUrl(wsUrl: string, fallbackHost = ''): string {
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

  const h = String(fallbackHost || '')
    .trim()
    .replace(/^https?:\/\//i, '')
    .replace(/^wss?:\/\//i, '')
    .replace(/\/.*$/, '');

  return h ? `http://${h}` : '';
}

export function describeLiveSyncConnection(wsUrl: string): LiveSyncConnectionMeta {
  const url = String(wsUrl || '').trim();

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
    httpBase: httpBaseFromWsUrl(url),
  };
}

export function parseLiveSyncQrPayload(raw: string, opts: LiveSyncResolveOptions = {}): string {
  const txt = String(raw || '').trim();

  if (!txt) {
    return '';
  }

  const isHttps = Boolean(opts.isHttps);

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

      const lanCand = obj.ws || obj.url || obj.livesync || obj.host || obj.ip || '';

      const first = isHttps ? lanTlsCand || lanCand : lanCand || lanTlsCand;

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
      const qLan = u.searchParams.get('livesync') || u.searchParams.get('sync') || u.searchParams.get('host');
      const qp = isHttps ? qLanTls || qLan : qLan || qLanTls;

      if (qp) {
        return parseLiveSyncQrPayload(qp, opts);
      }

      const hLanTls = /(?:lanWssUrl|lanWss|wss)=([^&]+)/i.exec(u.hash || '');
      const hLan = /(?:livesync|sync|host)=([^&]+)/i.exec(u.hash || '');
      const hm = isHttps ? hLanTls || hLan : hLan || hLanTls;

      if (hm) {
        return parseLiveSyncQrPayload(decodeURIComponent(hm[1] ?? ''), opts);
      }

      if (isLanTlsHost(u.hostname)) {
        return buildLanTlsWsUrl(u.hostname, u.port, u.pathname + u.search);
      }

      if (/^wss:/i.test(txt)) {
        return txt;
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

  // 3. Bare host/IP[:port][/path]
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

  if (/^(?:\d{1,3}\.){3}\d{1,3}$/.test(bare)) {
    return `${bare}:${LS_DEFAULT_PORT}`;
  }

  return '';
}

export function normalizeSavedLanHost(raw: string): string {
  const input = String(raw || '').trim();

  if (!input) {
    return '';
  }

  const wsUrl = resolveLiveSyncWsUrl(input, { isHttps: true });

  if (!isLanTlsWsUrl(wsUrl)) {
    return '';
  }

  try {
    const u = new URL(wsUrl);
    const ip = parseLanTlsIp(u.hostname);

    if (!ip) {
      return '';
    }

    const port = u.port && u.port !== LS_DEFAULT_PORT ? `:${u.port}` : '';

    return `${ip}${port}`;
  } catch {
    return '';
  }
}

export function parseSavedLanHosts(
  rawJson: string | null | undefined,
  legacySingleHost?: string | null,
  max = LS_RECENT_HOSTS_MAX,
): Array<string> {
  const out: Array<string> = [];
  const pushUnique = (cand: string): void => {
    const norm = normalizeSavedLanHost(cand);

    if (norm && !out.includes(norm) && out.length < max) {
      out.push(norm);
    }
  };

  if (rawJson) {
    try {
      const parsed: unknown = JSON.parse(rawJson);

      if (Array.isArray(parsed)) {
        for (const item of parsed) {
          if (typeof item === 'string') {
            pushUnique(item);
          }
        }
      }
    } catch {
      // Ignore malformed stored JSON
    }
  }

  if (legacySingleHost) {
    pushUnique(legacySingleHost);
  }

  return out;
}

export function recordSavedLanHost(
  existing: ReadonlyArray<string>,
  newHost: string,
  max = LS_RECENT_HOSTS_MAX,
): Array<string> {
  const norm = normalizeSavedLanHost(newHost);
  const next: Array<string> = [];

  if (norm) {
    next.push(norm);
  }

  for (const item of existing) {
    const clean = normalizeSavedLanHost(item);

    if (clean && !next.includes(clean) && next.length < max) {
      next.push(clean);
    }
  }

  return next;
}
