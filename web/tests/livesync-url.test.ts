import { describe, expect, test } from 'bun:test';
import {
  describeLiveSyncConnection,
  formatLanTlsHost,
  httpBaseFromWsUrl,
  isLanTlsHost,
  isLanTlsWsUrl,
  isLoopbackWsUrl,
  isRfc1918Ipv4,
  normalizeSavedLanHost,
  parseLanTlsIp,
  parseLiveSyncQrPayload,
  parseSavedLanHosts,
  recordSavedLanHost,
  resolveLiveSyncWsUrl,
} from '../src/lib/livesync-url';

describe('RFC 1918 & *.lan.pokebw.dev helpers', () => {
  test('isRfc1918Ipv4 validates exact RFC 1918 ranges only', () => {
    expect(isRfc1918Ipv4('10.0.0.46')).toBe(true);
    expect(isRfc1918Ipv4('10.255.255.254')).toBe(true);
    expect(isRfc1918Ipv4('172.16.0.1')).toBe(true);
    expect(isRfc1918Ipv4('172.31.255.254')).toBe(true);
    expect(isRfc1918Ipv4('192.168.1.42')).toBe(true);
    expect(isRfc1918Ipv4('192.168.0.0')).toBe(true);

    expect(isRfc1918Ipv4('127.0.0.1')).toBe(false);
    expect(isRfc1918Ipv4('172.15.255.255')).toBe(false);
    expect(isRfc1918Ipv4('172.32.0.1')).toBe(false);
    expect(isRfc1918Ipv4('192.169.1.1')).toBe(false);
    expect(isRfc1918Ipv4('8.8.8.8')).toBe(false);
    expect(isRfc1918Ipv4('10.0.0.256')).toBe(false);
    expect(isRfc1918Ipv4('10.01.0.1')).toBe(false);
    expect(isRfc1918Ipv4('pokebw.local')).toBe(false);
  });

  test('formatLanTlsHost and parseLanTlsIp round-trip', () => {
    expect(formatLanTlsHost('10.0.0.46')).toBe('10-0-0-46.lan.pokebw.dev');
    expect(formatLanTlsHost('192.168.1.42')).toBe('192-168-1-42.lan.pokebw.dev');
    expect(formatLanTlsHost('127.0.0.1')).toBe('');

    expect(parseLanTlsIp('10-0-0-46.lan.pokebw.dev')).toBe('10.0.0.46');
    expect(parseLanTlsIp('wss://10-0-0-46.lan.pokebw.dev:8765/ws')).toBe('10.0.0.46');
    expect(parseLanTlsIp('https://192-168-1-42.lan.pokebw.dev:8765/api/v1/health')).toBe('192.168.1.42');
    expect(parseLanTlsIp('8-8-8-8.lan.pokebw.dev')).toBe('');
    expect(isLanTlsHost('10-0-0-46.lan.pokebw.dev')).toBe(true);
    expect(isLanTlsHost('a.b.lan.pokebw.dev')).toBe(false);
  });
});

describe('resolveLiveSyncWsUrl', () => {
  test('rewrites RFC 1918 LAN IPs to direct *.lan.pokebw.dev WSS on HTTPS', () => {
    const https = { isHttps: true };

    expect(resolveLiveSyncWsUrl('10.0.0.46', https)).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');
    expect(resolveLiveSyncWsUrl('10.0.0.46:8765', https)).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');
    expect(resolveLiveSyncWsUrl('192.168.1.42:9000', https)).toBe('wss://192-168-1-42.lan.pokebw.dev:9000/ws');
    expect(resolveLiveSyncWsUrl('http://10.0.0.46:8765', https)).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');
    expect(resolveLiveSyncWsUrl('http://172.16.4.9', https)).toBe('wss://172-16-4-9.lan.pokebw.dev:8765/ws');
    expect(resolveLiveSyncWsUrl('ws://10.0.0.46:8765/ws', https)).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');
  });

  test('normalizes explicit *.lan.pokebw.dev inputs to WSS on both HTTPS and HTTP', () => {
    for (const isHttps of [true, false]) {
      const opts = { isHttps };

      expect(resolveLiveSyncWsUrl('wss://10-0-0-46.lan.pokebw.dev:8765/ws', opts)).toBe(
        'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
      );
      expect(resolveLiveSyncWsUrl('wss://10-0-0-46.lan.pokebw.dev', opts)).toBe(
        'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
      );
      expect(resolveLiveSyncWsUrl('https://10-0-0-46.lan.pokebw.dev:8765/api/v1/health', opts)).toBe(
        'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
      );
      expect(resolveLiveSyncWsUrl('http://10-0-0-46.lan.pokebw.dev:8765', opts)).toBe(
        'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
      );
      expect(resolveLiveSyncWsUrl('10-0-0-46.lan.pokebw.dev', opts)).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');
      expect(resolveLiveSyncWsUrl('10-0-0-46.lan.pokebw.dev:8765', opts)).toBe(
        'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
      );
    }
  });

  test('preserves direct plaintext ws:// on HTTP pages and for loopback on HTTPS', () => {
    expect(resolveLiveSyncWsUrl('10.0.0.46', { isHttps: false })).toBe('ws://10.0.0.46:8765/ws');
    expect(resolveLiveSyncWsUrl('http://10.0.0.46:8765', { isHttps: false })).toBe('ws://10.0.0.46:8765/ws');
    expect(resolveLiveSyncWsUrl('', { isHttps: false })).toBe('');
    expect(resolveLiveSyncWsUrl('', { isHttps: true })).toBe('');

    expect(resolveLiveSyncWsUrl('localhost:8765', { isHttps: true })).toBe('ws://localhost:8765/ws');
    expect(resolveLiveSyncWsUrl('127.0.0.1', { isHttps: true })).toBe('ws://127.0.0.1:8765/ws');
    expect(isLoopbackWsUrl('ws://localhost:8765/ws')).toBe(true);
    expect(isLoopbackWsUrl('ws://127.0.0.1:8765/ws')).toBe(true);
    expect(isLoopbackWsUrl('ws://10.0.0.46:8765/ws')).toBe(false);
  });

  test('does not route legacy cloud tokens to any worker relay URL', () => {
    expect(resolveLiveSyncWsUrl('pokebw-6cb9fe22', { isHttps: true })).not.toContain('/livesync/');
    expect(parseLiveSyncQrPayload('pokebw-6cb9fe22', { isHttps: true })).toBe('');
  });
});

describe('describeLiveSyncConnection & httpBaseFromWsUrl', () => {
  test('distinguishes Direct LAN TLS from plaintext LAN', () => {
    const lanTls = describeLiveSyncConnection('wss://10-0-0-46.lan.pokebw.dev:8765/ws');

    expect(lanTls.mode).toBe('lan-tls');
    expect(lanTls.lanIp).toBe('10.0.0.46');
    expect(lanTls.lanHost).toBe('10-0-0-46.lan.pokebw.dev:8765');
    expect(lanTls.label).toBe('10.0.0.46');
    expect(lanTls.httpBase).toBe('https://10-0-0-46.lan.pokebw.dev:8765');
    expect(isLanTlsWsUrl(lanTls.url)).toBe(true);

    const lan = describeLiveSyncConnection('ws://10.0.0.46:8765/ws');

    expect(lan.mode).toBe('lan');
    expect(lan.httpBase).toBe('http://10.0.0.46:8765');
    expect(httpBaseFromWsUrl('wss://10-0-0-46.lan.pokebw.dev:8765/ws')).toBe('https://10-0-0-46.lan.pokebw.dev:8765');
  });
});

describe('parseLiveSyncQrPayload', () => {
  test('handles 3DS C-Gear QR payloads (HTTPS Direct LAN TLS and IP)', () => {
    // Mode 0 (default): HTTPS Direct LAN TLS QR
    expect(parseLiveSyncQrPayload('https://10-0-0-46.lan.pokebw.dev:8765', { isHttps: true })).toBe(
      'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
    );
    expect(parseLiveSyncQrPayload('https://10-0-0-46.lan.pokebw.dev:8765', { isHttps: false })).toBe(
      'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
    );
    // Mode 1: HTTP IP QR
    expect(parseLiveSyncQrPayload('http://10.0.0.46:8765', { isHttps: true })).toBe(
      'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
    );
    expect(parseLiveSyncQrPayload('http://10.0.0.46:8765', { isHttps: false })).toBe('10.0.0.46:8765');
  });

  test('extracts Direct LAN TLS from JSON payloads on HTTPS', () => {
    const healthJson = JSON.stringify({
      ok: true,
      ip: '10.0.0.46',
      port: 8765,
      lanTlsReady: true,
      lanTlsHostname: '10-0-0-46.lan.pokebw.dev',
      lanWssUrl: 'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
    });

    expect(parseLiveSyncQrPayload(healthJson, { isHttps: true })).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');

    const ipFallbackJson = JSON.stringify({
      ip: '10.0.0.46',
      lanTlsReady: false,
    });

    expect(parseLiveSyncQrPayload(ipFallbackJson, { isHttps: true })).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');
  });

  test('supports lanWss query/hash params and direct *.lan.pokebw.dev URLs', () => {
    expect(
      parseLiveSyncQrPayload('https://boundless.pokebw.dev/?lanWss=wss://10-0-0-46.lan.pokebw.dev:8765/ws', {
        isHttps: true,
      }),
    ).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');

    expect(
      parseLiveSyncQrPayload(
        'https://wsedlacek.github.io/boundless-black2-vol1/?lanWss=wss://10-0-0-46.lan.pokebw.dev:8765/ws',
        { isHttps: true },
      ),
    ).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');

    expect(parseLiveSyncQrPayload('https://10-0-0-46.lan.pokebw.dev:8765/api/v1/health', { isHttps: true })).toBe(
      'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
    );
  });
});

describe('multi-network recent LAN host memory', () => {
  test('normalizeSavedLanHost canonicalizes concrete RFC 1918 and *.lan.pokebw.dev targets only', () => {
    expect(normalizeSavedLanHost('10.0.0.46')).toBe('10.0.0.46');
    expect(normalizeSavedLanHost('10.0.0.46:8765')).toBe('10.0.0.46');
    expect(normalizeSavedLanHost('192.168.1.42:9000')).toBe('192.168.1.42:9000');
    expect(normalizeSavedLanHost('wss://10-0-0-46.lan.pokebw.dev:8765/ws')).toBe('10.0.0.46');
    expect(normalizeSavedLanHost('wss://172-20-10-4.lan.pokebw.dev:9001/ws')).toBe('172.20.10.4:9001');

    expect(normalizeSavedLanHost('pokebw.local')).toBe('');
    expect(normalizeSavedLanHost('localhost:8765')).toBe('');
    expect(normalizeSavedLanHost('8.8.8.8')).toBe('');
    expect(normalizeSavedLanHost('')).toBe('');
  });

  test('parseSavedLanHosts merges legacy single host, dedupes, and caps at 4', () => {
    expect(parseSavedLanHosts(null, '10.0.0.46:8765')).toEqual(['10.0.0.46']);
    expect(parseSavedLanHosts('bad-json', '192.168.1.42')).toEqual(['192.168.1.42']);
    expect(
      parseSavedLanHosts(
        JSON.stringify(['10.0.0.46', '172.20.10.4', 'pokebw.local', '10.0.0.46:8765', '192.168.1.10', '10.0.0.99']),
        '192.168.1.50',
      ),
    ).toEqual(['10.0.0.46', '172.20.10.4', '192.168.1.10', '10.0.0.99']);
  });

  test('recordSavedLanHost moves active host to front and retains up to 4 networks', () => {
    let list = recordSavedLanHost([], '192.168.1.42');
    list = recordSavedLanHost(list, '172.20.10.4');
    list = recordSavedLanHost(list, '10.0.0.46');
    list = recordSavedLanHost(list, '192.168.0.15');
    list = recordSavedLanHost(list, '10.0.1.8');
    expect(list).toEqual(['10.0.1.8', '192.168.0.15', '10.0.0.46', '172.20.10.4']);

    list = recordSavedLanHost(list, 'wss://10-0-0-46.lan.pokebw.dev:8765/ws');
    expect(list).toEqual(['10.0.0.46', '10.0.1.8', '192.168.0.15', '172.20.10.4']);
  });
});
