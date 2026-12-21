# Bunny Scriptable DNS for `*.lan.pokebw.dev`

Stateless algorithmic authoritative DNS for 3DS Direct LAN TLS (`*.lan.pokebw.dev`).
Eliminates all per-IP Cloudflare DNS `A` record writes and Cloudflare Free's 1,000-record zone cap while keeping automated Let's Encrypt wildcard cert renewal (`*.lan.pokebw.dev`) on the `unova-link` Cloudflare Worker.

## Architecture

1. **Cloudflare DNS (`pokebw.dev`)** delegates `lan.pokebw.dev` via `NS` records to Bunny DNS.
2. **Bunny DNS (`lan.pokebw.dev`)** holds:
   - `*` (`SCR` / Script): runs [`lan-tls.js`](lan-tls.js), which parses `<a-b-c-d>.lan.pokebw.dev` (RFC 1918 private IPv4 only) and returns `A a.b.c.d` with an 86,400 s TTL. Zero database, zero API writes, zero stored IPs.
   - `_acme-challenge` (`CNAME`): points to `_acme-challenge.pokebw.dev` (TTL 300 s). Because explicit records take precedence over `*`, Let's Encrypt follows this `CNAME` back to Cloudflare DNS.
   - `@` (`CAA`, optional): `0 issue "letsencrypt.org"`.
3. **Cloudflare Worker (`unova-link`)** runs ACME DNS-01 every ~60 days against `_acme-challenge.pokebw.dev` (`LAN_ACME_CHALLENGE_NAME` in `relay/wrangler.toml`) and serves the shared wildcard cert via CDN-cached `GET /api/v1/lan/cert`.

## One-time setup

### 1. Create the Bunny DNS zone & deploy the script
1. In the Bunny.net dashboard, go to **DNS** → **Add DNS Zone** → enter `lan.pokebw.dev`.
2. Note the two assigned Bunny nameservers (e.g. `kiki.bunny.net` and `coco.bunny.net`).
3. Go to **DNS Scripts** → **Create Script** (name: `lan-pokebw-dev`), paste [`lan-tls.js`](lan-tls.js), and click **Publish**.
   - Or deploy via CLI (`npm i -g @bunny.net/cli`):
     ```bash
     bunny dns scripts deploy relay/bunny-dns/lan-tls.js
     ```
4. In the `lan.pokebw.dev` Bunny DNS zone, add these records:
   | Type | Hostname | Value | TTL |
   | --- | --- | --- | --- |
   | `CNAME` | `_acme-challenge` | `_acme-challenge.pokebw.dev` | `300` |
   | `CAA` | `@` | `0 issue "letsencrypt.org"` | `3600` |
   | `SCR` | `*` | Select script `lan-pokebw-dev` | `86400` |

### 2. Delegate `lan.pokebw.dev` in Cloudflare DNS (`pokebw.dev`)
1. Delete any legacy per-IP `<a-b-c-d>.lan.pokebw.dev` `A` records in Cloudflare DNS.
2. Add two `NS` records for `lan` (`lan.pokebw.dev`) pointing to Bunny's nameservers:
   | Type | Name | Target |
   | --- | --- | --- |
   | `NS` | `lan` | `kiki.bunny.net` *(replace with your Bunny NS 1)* |
   | `NS` | `lan` | `coco.bunny.net` *(replace with your Bunny NS 2)* |
3. *(If DNSSEC is enabled on `pokebw.dev`)* Leave `lan.pokebw.dev` as an unsigned delegation (do not add a `DS` record for `lan`).

### 3. Deploy the updated Worker & verify
```bash
cd relay && wrangler deploy
```

Verify DNS resolution and ACME challenge delegation:
```bash
dig +short A 10-0-0-46.lan.pokebw.dev @1.1.1.1          # -> 10.0.0.46
dig +short A 192-168-1-42.lan.pokebw.dev @1.1.1.1       # -> 192.168.1.42
dig +short A 8-8-8-8.lan.pokebw.dev @1.1.1.1            # -> (empty)
dig +short CNAME _acme-challenge.lan.pokebw.dev @1.1.1.1 # -> _acme-challenge.pokebw.dev.
```

Trigger an ACME renewal check and confirm the CDN-cached cert endpoint:
```bash
curl -sS https://unova-link.arcanus-studio.workers.dev/api/v1/lan/status
curl -sS -I https://unova-link.arcanus-studio.workers.dev/api/v1/lan/cert
```

## Local unit tests
```bash
bun test relay/bunny-dns/lan-tls.test.ts
```
