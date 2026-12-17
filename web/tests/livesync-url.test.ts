import { describe, expect, test } from 'bun:test';
import {
  describeLiveSyncConnection,
  extractMdnsHost,
  formatLanTlsHost,
  httpBaseFromWsUrl,
  isCloudMirrorWsUrl,
  isLanTlsHost,
  isLanTlsWsUrl,
  isLoopbackWsUrl,
  isRfc1918Ipv4,
  lanDiscoverUrl,
  parseLanTlsIp,
  parseLiveSyncQrPayload,
  resolveLiveSyncWsUrl,
  selectDiscoveredLanDevice,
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
    expect(resolveLiveSyncWsUrl('', { isHttps: false })).toBe('ws://pokebw.local:8765/ws');
    expect(resolveLiveSyncWsUrl('', { isHttps: true })).toBe('');

    expect(resolveLiveSyncWsUrl('localhost:8765', { isHttps: true })).toBe('ws://localhost:8765/ws');
    expect(resolveLiveSyncWsUrl('127.0.0.1', { isHttps: true })).toBe('ws://127.0.0.1:8765/ws');
    expect(isLoopbackWsUrl('ws://localhost:8765/ws')).toBe(true);
    expect(isLoopbackWsUrl('ws://127.0.0.1:8765/ws')).toBe(true);
    expect(isLoopbackWsUrl('ws://10.0.0.46:8765/ws')).toBe(false);
  });

  test('resolves Cloud Mirror tokens and URLs', () => {
    expect(resolveLiveSyncWsUrl('pokebw-6cb9fe22', { isHttps: true })).toBe(
      'wss://unova-link.arcanus-studio.workers.dev/livesync/pokebw-6cb9fe22',
    );
    expect(
      resolveLiveSyncWsUrl('https://unova-link.arcanus-studio.workers.dev/livesync/pokebw-6cb9fe22', { isHttps: true }),
    ).toBe('wss://unova-link.arcanus-studio.workers.dev/livesync/pokebw-6cb9fe22');
  });
});

describe('describeLiveSyncConnection & httpBaseFromWsUrl', () => {
  test('distinguishes Direct LAN TLS from Cloud Mirror and plaintext LAN', () => {
    const lanTls = describeLiveSyncConnection('wss://10-0-0-46.lan.pokebw.dev:8765/ws');

    expect(lanTls.mode).toBe('lan-tls');
    expect(lanTls.lanIp).toBe('10.0.0.46');
    expect(lanTls.lanHost).toBe('10-0-0-46.lan.pokebw.dev:8765');
    expect(lanTls.label).toBe('10.0.0.46');
    expect(lanTls.httpBase).toBe('https://10-0-0-46.lan.pokebw.dev:8765');
    expect(isLanTlsWsUrl(lanTls.url)).toBe(true);
    expect(isCloudMirrorWsUrl(lanTls.url)).toBe(false);

    const cloud = describeLiveSyncConnection('wss://unova-link.arcanus-studio.workers.dev/livesync/pokebw-6cb9fe22');

    expect(cloud.mode).toBe('cloud');
    expect(cloud.cloudToken).toBe('pokebw-6cb9fe22');
    expect(cloud.label).toBe('pokebw-6cb9fe22');
    expect(isCloudMirrorWsUrl(cloud.url)).toBe(true);
    expect(isLanTlsWsUrl(cloud.url)).toBe(false);

    const lan = describeLiveSyncConnection('ws://10.0.0.46:8765/ws');

    expect(lan.mode).toBe('lan');
    expect(lan.httpBase).toBe('http://10.0.0.46:8765');
    expect(httpBaseFromWsUrl('wss://10-0-0-46.lan.pokebw.dev:8765/ws')).toBe('https://10-0-0-46.lan.pokebw.dev:8765');
  });
});

describe('parseLiveSyncQrPayload', () => {
  test('handles all 3 3DS C-Gear QR modes (HTTPS TLS default, IP, .local)', () => {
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
    // Mode 2: HTTP .local QR
    expect(parseLiveSyncQrPayload('http://pokebw.local:8765', { isHttps: false })).toBe('pokebw.local:8765');
  });

  test('prefers Direct LAN TLS over Cloud Mirror in JSON payloads on HTTPS', () => {
    const healthJson = JSON.stringify({
      ok: true,
      ip: '10.0.0.46',
      port: 8765,
      lanTlsReady: true,
      lanTlsHostname: '10-0-0-46.lan.pokebw.dev',
      lanWssUrl: 'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
      cloudMirrorToken: 'pokebw-6cb9fe22',
      cloudMirrorUrl: 'wss://unova-link.arcanus-studio.workers.dev/livesync/pokebw-6cb9fe22',
    });

    expect(parseLiveSyncQrPayload(healthJson, { isHttps: true })).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');

    const fallbackJson = JSON.stringify({
      ip: '10.0.0.46',
      lanTlsReady: false,
      cloudMirrorToken: 'pokebw-6cb9fe22',
    });

    expect(parseLiveSyncQrPayload(fallbackJson, { isHttps: true })).toBe(
      'wss://unova-link.arcanus-studio.workers.dev/livesync/pokebw-6cb9fe22',
    );
  });

  test('supports lanWss query/hash params and direct *.lan.pokebw.dev URLs', () => {
    expect(
      parseLiveSyncQrPayload(
        'https://boundless.pokebw.dev/?lanWss=wss://10-0-0-46.lan.pokebw.dev:8765/ws&token=pokebw-6cb9fe22',
        { isHttps: true },
      ),
    ).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');

    expect(
      parseLiveSyncQrPayload(
        'https://wsedlacek.github.io/boundless-black2-enhanced/?lanWss=wss://10-0-0-46.lan.pokebw.dev:8765/ws&token=pokebw-6cb9fe22',
        { isHttps: true },
      ),
    ).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');

    expect(parseLiveSyncQrPayload('https://10-0-0-46.lan.pokebw.dev:8765/api/v1/health', { isHttps: true })).toBe(
      'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
    );

    expect(parseLiveSyncQrPayload('pokebw-6cb9fe22', { isHttps: true })).toBe(
      'wss://unova-link.arcanus-studio.workers.dev/livesync/pokebw-6cb9fe22',
    );
  });
});

describe('mDNS & same-WAN-IP LAN auto-discovery helpers', () => {
  test('extractMdnsHost and lanDiscoverUrl handle .local inputs cleanly', () => {
    expect(extractMdnsHost('pokebw.local')).toBe('pokebw.local');
    expect(extractMdnsHost('pokebw.local:8765')).toBe('pokebw.local');
    expect(extractMdnsHost('http://pokebw-2.local:8765')).toBe('pokebw-2.local');
    expect(extractMdnsHost('ws://POKEBW.LOCAL:8765/ws')).toBe('pokebw.local');
    expect(extractMdnsHost('10.0.0.46')).toBe('');
    expect(extractMdnsHost('10-0-0-46.lan.pokebw.dev')).toBe('');
    expect(extractMdnsHost('pokebw-6cb9fe22')).toBe('');

    expect(lanDiscoverUrl('')).toBe('https://unova-link.arcanus-studio.workers.dev/api/v1/lan/discover');
    expect(lanDiscoverUrl('pokebw.local:8765')).toBe(
      'https://unova-link.arcanus-studio.workers.dev/api/v1/lan/discover?mdns=pokebw.local',
    );
  });

  test('selectDiscoveredLanDevice matches preferred mDNS name and falls back cleanly', () => {
    const payload = {
      ok: true,
      domain: 'lan.pokebw.dev',
      devices: [
        {
          ip: '10.0.0.46',
          port: 8765,
          hostname: '10-0-0-46.lan.pokebw.dev',
          wssUrl: 'wss://10-0-0-46.lan.pokebw.dev:8765/ws',
          mdns: 'pokebw.local',
          lastSeenMs: 2000,
        },
        {
          ip: '10.0.0.47',
          port: 8765,
          hostname: '10-0-0-47.lan.pokebw.dev',
          wssUrl: 'wss://10-0-0-47.lan.pokebw.dev:8765/ws',
          mdns: 'pokebw-2.local',
          lastSeenMs: 3000,
        },
      ],
      matched: {
        ip: '10.0.0.47',
        port: 8765,
        hostname: '10-0-0-47.lan.pokebw.dev',
        wssUrl: 'wss://10-0-0-47.lan.pokebw.dev:8765/ws',
        mdns: 'pokebw-2.local',
        lastSeenMs: 3000,
      },
    };

    const exact = selectDiscoveredLanDevice(payload, 'pokebw.local:8765');

    expect(exact?.ip).toBe('10.0.0.46');
    expect(exact?.wssUrl).toBe('wss://10-0-0-46.lan.pokebw.dev:8765/ws');
    expect(exact?.mdns).toBe('pokebw.local');

    const fallback = selectDiscoveredLanDevice(payload, 'pokebw-3.local');

    expect(fallback?.ip).toBe('10.0.0.47');
    expect(fallback?.mdns).toBe('pokebw-2.local');

    expect(selectDiscoveredLanDevice({ ok: true, devices: [], matched: null }, 'pokebw.local')).toBeNull();
    expect(selectDiscoveredLanDevice({ ok: false, devices: payload.devices }, 'pokebw.local')).toBeNull();
  });
});
