# unova-link Relay (Rust Cloudflare Worker + Durable Objects)

Zero-Node Internet Room Relay for the `pokemon-unwritten` native New 3DS port built in Rust (`workers-rs` → WebAssembly) with **Cloudflare Durable Objects + WebSocket Hibernation**.

- Fits comfortably inside Cloudflare's **$0/month Free Tier** (SQLite-backed Durable Objects + 20:1 WebSocket Hibernation billing — zero external D1 or KV setup required).
- Supports:
  - **Shared Overworld & Direct Link Rooms (Pure-Binary v2)** (`WS /room/NEW` 1-RTT host, `WS /room/<CODE>`) — up to 8 players per room, game-group isolation (`black2`/`white2` vs `boundless-b2`), 12-byte delta movement frames (`0xB2`), split metadata (`PEER_META`), zone-scoped interest filtering with batched `ZONE_SNAPSHOT` catch-up, cached binary DS Wireless beacons/tunnels, binary `/dwc/<bucket>` matchmaking, and 1-to-1 `DIRECT` channel for Direct Online Trades.
  - **Native Mystery Gift (Wonder Cards)** (`GET /api/v1/gifts`, `GET /api/v1/gifts/next?game=<g>&skip=<csv>`, `POST /api/v1/gifts`) — powers the built-in Title Screen `Mystery Gift → Receive Gift → Get Via Nintendo WFC` flow (JSON or raw 204-byte `.pgf` hex), including Boundless Gen 6–9 species & Mega Stones.
  - **Native Gen 5 GTS (Global Terminal)** (`POST /api/v1/dpw/gts`) — powers the built-in Pokémon Center 2F Global Terminal GTS (`DWCi_EncSession` / `DpwTr_*`) using exact 296-byte `Dpw_Tr_Data` records (full Gen 1–9 Boundless species support, native 3D Globe, animations, trade evolutions, and Pokédex registration).
  - **Direct LAN TLS (`*.lan.pokebw.dev`)** (`GET /api/v1/lan/cert`, `GET /api/v1/lan/status`, `POST /api/v1/lan/renew`) — automatically mints and renews a Let's Encrypt wildcard cert for `*.lan.pokebw.dev` via ACME DNS-01 (`_acme-challenge.pokebw.dev`, using Durable Object alarms + daily cron) and serves it from Cloudflare edge cache. Stateless Bunny Scriptable DNS (`relay/bunny-dns/`) resolves `<a-b-c-d>.lan.pokebw.dev` to RFC1918 LAN IPs on the fly with zero DNS records or player writes.

## Deploy to Cloudflare (no Node required)

```sh
cd relay
rustup target add wasm32-unknown-unknown
bunx wrangler login
bunx wrangler secret put CF_DNS_TOKEN   # Zone:DNS:Edit + Zone:Zone:Read for pokebw.dev
bunx wrangler deploy
```

The `pokemon-unwritten` 3DS port defaults to `wss://unova-link.arcanus-studio.workers.dev` out of the box (configured at compile time via `NITRO_PORT_LINK_RELAY_URL` in `3ds_port/nitro/src/platform/linkroom_3ds.c`, or overridden via `settings.bin` / debug `replay/options.txt` in debug builds).

## Bug reports

The guide’s `/report-bug` page posts form data to `/api/v1/bug-reports`. The Worker accepts up to five submissions per minute per client IP. The separate BugReports SQLite Durable Object stores a numeric ID, UTC time, area and up to 3,000 characters of player text. It also accepts a JPEG up to 1 MiB and one B2OT or UTF-8 log up to 8 MiB. Older JSON submissions still work. Reports and files persist until removed by a maintainer. No player account or save is required.

Deploy the Worker with migration v2 before publishing the guide. The helper reads `BUG_REPORTS_TOKEN` from the environment or falls back to `~/.config/pokemon-unwritten/bug-reports-token` (mode 0600). To configure the same secret on Cloudflare from `relay/`, run `bunx wrangler secret put BUG_REPORTS_TOKEN < ~/.config/pokemon-unwritten/bug-reports-token`. Keep it out of the web build. Without the secret, reads are disabled.

From the repository root, use `$bug-reports` or run `bun .agents/skills/bug-reports/scripts/pull.ts`. The helper sends a bearer-authenticated GET and prints the newest 25 reports. Append a report ID to fetch the page strictly before it. Use `--attachments 42` to download files for report 42 into ignored `build/bug-reports/42/`. Attachment requests use the same read token.

## Local Development / Offline Testing (Azahar or LAN)

```sh
python3 relay/dev_relay.py --host 0.0.0.0 --port 8787
# Record a multi-peer room trace, then replay virtual peers deterministically into a single client:
python3 relay/dev_relay.py --port 8787 --record trace.jsonl
python3 relay/dev_relay.py --port 8787 --replay trace.jsonl --replay-loop
```

Pass `-DNITRO_PORT_LINK_RELAY_URL=\"ws://127.0.0.1:8787\"` (Azahar) or `ws://<your-mac-ip>:8787` (3DS on LAN) in `CFLAGS` when testing against a local dev relay.
