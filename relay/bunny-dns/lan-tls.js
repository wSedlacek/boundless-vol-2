/// <reference types="@bunny.net/scriptable-dns-types" />

const LAN_ZONE = 'lan.pokebw.dev';
const A_RECORD_TTL_SECONDS = 86400;

/**
 * Parses `<a-b-c-d>.lan.pokebw.dev` (or a bare `<a-b-c-d>` label) into an
 * RFC 1918 IPv4 address string, or returns `null` for non-RFC1918,
 * multi-label, or malformed names.
 *
 * @param {string | null | undefined} hostname
 * @returns {string | null}
 */
function parseLanTlsHostname(hostname) {
  if (typeof hostname !== 'string') {
    return null;
  }
  const clean = hostname.trim().toLowerCase().replace(/\.$/, '');
  const suffix = `.${LAN_ZONE}`;
  const label = clean.endsWith(suffix) ? clean.slice(0, -suffix.length) : clean;

  if (!label || label.includes('.')) {
    return null;
  }

  const match = /^(\d{1,3})-(\d{1,3})-(\d{1,3})-(\d{1,3})$/.exec(label);
  if (!match) {
    return null;
  }

  const octets = [];
  for (let i = 1; i <= 4; i++) {
    const part = match[i];
    if (part.length > 1 && part.startsWith('0')) {
      return null;
    }
    const n = Number(part);
    if (!Number.isInteger(n) || n < 0 || n > 255) {
      return null;
    }
    octets.push(n);
  }

  const [a, b] = octets;
  const isRfc1918 = a === 10 || (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168);

  return isRfc1918 ? octets.join('.') : null;
}

/**
 * Bunny Scriptable DNS entry point attached to `*.lan.pokebw.dev` (`SCR`).
 *
 * Statelessly answers `A` queries for RFC 1918 private LAN IPs encoded in the
 * leftmost label (`10-0-0-46.lan.pokebw.dev -> A 10.0.0.46`). Returns `[]`
 * for `AAAA`, non-RFC1918 IPs, or invalid hostnames.
 *
 * Explicit zone records (such as `_acme-challenge.lan.pokebw.dev CNAME
 * _acme-challenge.pokebw.dev`) take precedence over the `*` wildcard record.
 *
 * @param {DnsRequest} query
 * @returns {DnsAnswer}
 */
export default function handleQuery(query) {
  const req = query && query.request ? query.request : null;
  if (!req || typeof req.hostname !== 'string') {
    return [];
  }

  const qtype = typeof req.queryType === 'string' ? req.queryType.toUpperCase() : 'A';
  if (qtype !== 'A' && qtype !== 'ANY') {
    return [];
  }

  const ip = parseLanTlsHostname(req.hostname);
  if (!ip) {
    return [];
  }

  return new ARecord(ip, A_RECORD_TTL_SECONDS);
}
