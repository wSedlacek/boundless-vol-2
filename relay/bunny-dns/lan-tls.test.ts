import { describe, expect, test } from 'bun:test';
import handleQuery from './lan-tls.js';

class MockARecord {
  ip: string;
  ttl: number;

  constructor(ip: string, ttl: number) {
    this.ip = ip;
    this.ttl = ttl;
  }
}

(globalThis as unknown as { ARecord: typeof MockARecord }).ARecord = MockARecord;

function queryA(hostname: string, queryType = 'A'): MockARecord | Array<unknown> {
  return handleQuery({
    request: {
      hostname,
      queryType,
      clientIP: '1.1.1.1',
      ednsIP: '',
      serverZone: 'US',
      geoLocation: { country: 'US', asn: 13335, latitude: 0, longitude: 0 },
    },
  }) as unknown as MockARecord | Array<unknown>;
}

describe('Bunny Scriptable DNS (*.lan.pokebw.dev)', () => {
  test('answers A queries with 24h TTL for valid RFC 1918 FQDNs and labels', () => {
    const cases: ReadonlyArray<readonly [string, string]> = [
      ['10-0-0-46.lan.pokebw.dev', '10.0.0.46'],
      ['10-255-255-254.lan.pokebw.dev.', '10.255.255.254'],
      ['172-16-0-1.lan.pokebw.dev', '172.16.0.1'],
      ['172-31-255-254.LAN.POKEBW.DEV', '172.31.255.254'],
      ['192-168-1-42.lan.pokebw.dev', '192.168.1.42'],
      ['192-168-0-0.lan.pokebw.dev', '192.168.0.0'],
      ['10-0-0-46', '10.0.0.46'],
    ];

    for (const [host, expectedIp] of cases) {
      const res = queryA(host);
      expect(res).toBeInstanceOf(MockARecord);
      expect((res as MockARecord).ip).toBe(expectedIp);
      expect((res as MockARecord).ttl).toBe(86400);
    }
  });

  test('returns empty answer for non-RFC1918, leading zeros, nested labels, and non-A types', () => {
    const rejected = [
      '127-0-0-1.lan.pokebw.dev',
      '169-254-1-1.lan.pokebw.dev',
      '172-15-255-255.lan.pokebw.dev',
      '172-32-0-1.lan.pokebw.dev',
      '192-169-1-1.lan.pokebw.dev',
      '8-8-8-8.lan.pokebw.dev',
      '10-0-0-256.lan.pokebw.dev',
      '10-01-0-1.lan.pokebw.dev',
      'sub.10-0-0-46.lan.pokebw.dev',
      '_acme-challenge.lan.pokebw.dev',
      'lan.pokebw.dev',
      '10-0-0-46.other.dev',
    ];

    for (const host of rejected) {
      expect(queryA(host)).toEqual([]);
    }

    expect(queryA('192-168-1-42.lan.pokebw.dev', 'AAAA')).toEqual([]);
    expect(queryA('192-168-1-42.lan.pokebw.dev', 'TXT')).toEqual([]);
  });
});
