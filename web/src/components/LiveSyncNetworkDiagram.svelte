<script lang="ts">
  import { Badge } from '$lib/components/ui/badge';
  import { Card } from '$lib/components/ui/card';

  interface ArchStep {
    readonly id: string;
    readonly step: string;
    readonly title: string;
    readonly summary: string;
  }

  const ARCH_STEPS: ReadonlyArray<ArchStep> = [
    {
      id: 'lan-1',
      step: '1',
      title: 'Direct Wi-Fi Stream',
      summary:
        'Your browser connects straight to your 3DS on port 8765 using a trusted *.lan.pokebw.dev certificate, so live battle updates and 1 MiB .sav backups stay on your home Wi-Fi.',
    },
    {
      id: 'lan-2',
      step: '2',
      title: 'Stateless DNS & Auto-Reconnect',
      summary:
        'Bunny Scriptable DNS computes your private RFC 1918 LAN IP from <a-b-c-d>.lan.pokebw.dev on the fly. The guide remembers up to 4 verified LAN IPs and silently reconnects when you return.',
    },
    {
      id: 'lan-3',
      step: '3',
      title: 'Read-Only Cert Cache',
      summary:
        'The Cloudflare Worker renews the shared *.lan.pokebw.dev Let’s Encrypt cert via ACME DNS-01 and serves it from edge cache (~once every 65 days per 3DS). Your browser never calls the Worker for LiveSync.',
    },
  ];
</script>

<Card size="sm" class="gap-3 pf-card mt-3.5" id="pf-ls-arch-card">
  <div class="flex flex-wrap items-center justify-between gap-2.5">
    <div class="min-w-0">
      <h3 class="m-0 text-sm font-bold text-foreground flex items-center gap-1.5">
        <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--network]"></span>
        How 3DS LiveSync Connects
      </h3>
      <p class="m-0 mt-0.5 text-xs text-muted-foreground">
        Direct local Wi-Fi streaming over encrypted LAN TLS with stateless DNS
      </p>
    </div>
    <Badge variant="outline" class="font-mono text-[10.5px] shrink-0">
      wss://&lt;a-b-c-d&gt;.lan.pokebw.dev:8765/ws
    </Badge>
  </div>

  <div class="rounded-[8px] border border-border bg-background p-3 overflow-x-auto">
    <svg
      class="ls-arch-svg w-full min-w-[600px] h-auto block select-none"
      viewBox="0 0 820 344"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label="High-level 3DS LiveSync network architecture diagram showing Direct LAN TLS over home Wi-Fi, read-only Cloudflare Worker wildcard cert cache, stateless Bunny Scriptable DNS, and Let's Encrypt"
    >
      <defs>
        <marker
          id="ls-arr-lan"
          viewBox="0 0 10 10"
          refX="5.5"
          refY="5"
          markerUnits="userSpaceOnUse"
          markerWidth="10"
          markerHeight="10"
          orient="auto-start-reverse"
        >
          <path d="M 1 1.5 L 9.5 5 L 1 8.5 z" fill="var(--success-fg)" />
        </marker>
      </defs>

      <!-- Zone containers -->
      <rect class="ls-zone" x="6" y="6" width="246" height="332" rx="10" />
      <text class="ls-zone-lbl" x="18" y="23">Your Home Wi-Fi</text>

      <rect class="ls-zone" x="340" y="6" width="246" height="332" rx="10" />
      <text class="ls-zone-lbl" x="352" y="23">Cloudflare Worker (Read-Only Cert)</text>

      <rect class="ls-zone" x="626" y="6" width="188" height="332" rx="10" />
      <text class="ls-zone-lbl" x="638" y="23">Stateless DNS &amp; TLS Trust</text>

      <!-- Node: New Nintendo 3DS -->
      <g class="ls-node">
        <rect class="ls-card" x="16" y="34" width="226" height="110" rx="8" />
        <path class="ls-card-hdr" d="M 16 42 Q 16 34 24 34 L 234 34 Q 242 34 242 42 L 242 64 L 16 64 Z" />
        <text class="ls-title" x="26" y="53">New Nintendo 3DS</text>
        <text class="ls-code" x="26" y="81">TCP :8765 · mbedTLS Server</text>
        <text class="ls-sub" x="26" y="97">SD-cached *.lan.pokebw.dev cert</text>
        <text class="ls-sub" x="26" y="112">C-Gear QR displays LAN TLS URL</text>
        <text class="ls-sub" x="26" y="128">Serves /ws, /ws/otel &amp; /api/v1/save</text>
      </g>

      <!-- Node: Strategy Guide Browser -->
      <g class="ls-node">
        <rect class="ls-card" x="16" y="218" width="226" height="110" rx="8" />
        <path class="ls-card-hdr" d="M 16 226 Q 16 218 24 218 L 234 218 Q 242 218 242 226 L 242 248 L 16 248 Z" />
        <text class="ls-title" x="26" y="237">Strategy Guide PWA</text>
        <text class="ls-code" x="26" y="265">boundless.pokebw.dev (HTTPS)</text>
        <text class="ls-sub" x="26" y="281">Zero Worker calls for LiveSync</text>
        <text class="ls-sub" x="26" y="296">Auto-reconnects across 4 saved IPs</text>
        <text class="ls-sub" x="26" y="312">QR scan · live battle · .sav backup</text>
      </g>

      <!-- Node: Worker Cert Issuer -->
      <g class="ls-node">
        <rect class="ls-card" x="350" y="34" width="226" height="134" rx="8" />
        <path class="ls-card-hdr" d="M 350 42 Q 350 34 358 34 L 568 34 Q 576 34 576 42 L 576 64 L 350 64 Z" />
        <text class="ls-title" x="360" y="53">Wildcard Cert Cache</text>
        <text class="ls-code" x="360" y="81">GET /api/v1/lan/cert</text>
        <text class="ls-sub" x="360" y="96">Edge-cached cert (~every 65d)</text>
        <text class="ls-sub" x="360" y="114">Zero player writes or IP storage</text>
        <text class="ls-sub" x="360" y="130">Browser never calls this Worker</text>
        <text class="ls-sub" x="360" y="146">Daily cron renews *.lan.pokebw.dev</text>
      </g>

      <!-- Callout: Privacy Note -->
      <g class="ls-node">
        <rect class="ls-pill-box" x="350" y="232" width="226" height="96" rx="8" />
        <text class="ls-lbl-lan" x="463" y="254" text-anchor="middle">NO IP ADDRESSES SAVED</text>
        <text class="ls-sub" x="463" y="273" text-anchor="middle">Public IP is never saved anywhere.</text>
        <text class="ls-sub" x="463" y="289" text-anchor="middle">Bunny DNS computes your local IP</text>
        <text class="ls-sub" x="463" y="305" text-anchor="middle">statelessly for trusted browser TLS.</text>
      </g>

      <!-- Node: Let's Encrypt -->
      <g class="ls-node">
        <rect class="ls-card" x="636" y="34" width="168" height="110" rx="8" />
        <path class="ls-card-hdr" d="M 636 42 Q 636 34 644 34 L 796 34 Q 804 34 804 42 L 804 64 L 636 64 Z" />
        <text class="ls-title" x="646" y="53">Let’s Encrypt ACME</text>
        <text class="ls-code" x="646" y="81">*.lan.pokebw.dev</text>
        <text class="ls-sub" x="646" y="97">DNS-01 via Cloudflare TXT</text>
        <text class="ls-sub" x="646" y="113">90-day wildcard cert, trusted</text>
        <text class="ls-sub" x="646" y="128">by HTTPS browsers natively</text>
      </g>

      <!-- Node: Bunny Scriptable DNS -->
      <g class="ls-node">
        <rect class="ls-card" x="636" y="182" width="168" height="110" rx="8" />
        <path class="ls-card-hdr" d="M 636 190 Q 636 182 644 182 L 796 182 Q 804 182 804 190 L 804 212 L 636 212 Z" />
        <text class="ls-title" x="646" y="201">Bunny Scriptable DNS</text>
        <text class="ls-code" x="646" y="229">&lt;a-b-c-d&gt;.lan.pokebw.dev</text>
        <text class="ls-sub" x="646" y="245">Stateless A → local LAN IP</text>
        <text class="ls-sub" x="646" y="261">RFC 1918 only · zero database</text>
        <text class="ls-sub" x="646" y="276">_acme-challenge CNAME → CF</text>
      </g>

      <!-- Privacy note pill bottom-right -->
      <g class="ls-node">
        <rect class="ls-pill-box" x="636" y="302" width="168" height="26" rx="6" />
        <text class="ls-sub" x="720" y="319" text-anchor="middle" font-weight="700">1 MiB .sav stays on LAN</text>
      </g>

      <!-- ==================== EDGES ==================== -->

      <!-- Edge 1: Direct LAN TLS WebSocket (3DS <-> Browser) -->
      <g class="ls-edge-grp">
        <path
          class="ls-edge ls-edge-lan"
          d="M 129 148 L 129 214"
          marker-start="url(#ls-arr-lan)"
          marker-end="url(#ls-arr-lan)"
        />
        <rect class="ls-lbl-bg" x="50" y="160" width="158" height="41" rx="5" />
        <text class="ls-lbl-lan" x="129" y="174" text-anchor="middle">Direct LAN TLS (WebSocket)</text>
        <text class="ls-lbl-sub" x="129" y="186" text-anchor="middle">wss://&lt;ip&gt;.lan.pokebw.dev:8765/ws</text>
        <text class="ls-lbl-sub" x="129" y="197" text-anchor="middle">Live events + /api/v1/save</text>
      </g>

      <!-- Edge 2: Worker -> 3DS (read-only CDN cert delivered every ~65d) -->
      <g class="ls-edge-grp">
        <path class="ls-edge ls-edge-ctrl" d="M 350 88 L 246 88" marker-end="url(#ls-arr-lan)" />
        <rect class="ls-lbl-bg" x="255" y="58" width="80" height="24" rx="4" />
        <text class="ls-lbl-txt" x="295" y="68" text-anchor="middle">~every 65d</text>
        <text class="ls-lbl-sub" x="295" y="78" text-anchor="middle">GET /lan/cert</text>
      </g>

      <!-- Edge 3: Let's Encrypt -> Worker (signed wildcard cert) -->
      <g class="ls-edge-grp">
        <path class="ls-edge ls-edge-ctrl" d="M 636 88 L 580 88" marker-end="url(#ls-arr-lan)" />
        <rect class="ls-lbl-bg" x="588" y="68" width="36" height="14" rx="3" />
        <text class="ls-lbl-txt" x="606" y="78" text-anchor="middle">ACME</text>
      </g>

      <!-- Edge 4: Bunny DNS -> Let's Encrypt (_acme-challenge CNAME answer) -->
      <g class="ls-edge-grp">
        <path class="ls-edge ls-edge-ctrl" d="M 720 182 L 720 148" marker-end="url(#ls-arr-lan)" />
        <rect class="ls-lbl-bg" x="698" y="156" width="44" height="14" rx="3" />
        <text class="ls-lbl-txt" x="720" y="166" text-anchor="middle">CNAME</text>
      </g>

      <!-- Edge 5: Bunny Scriptable DNS -> Strategy Guide PWA (resolved local LAN IP) -->
      <g class="ls-edge-grp">
        <path
          class="ls-edge ls-edge-ctrl"
          d="M 636 200 L 302 200 Q 294 200 294 208 L 294 248 Q 294 256 286 256 L 246 256"
          marker-end="url(#ls-arr-lan)"
        />
        <rect class="ls-lbl-bg" x="380" y="187" width="166" height="26" rx="4" />
        <text class="ls-lbl-txt" x="463" y="198" text-anchor="middle">DNS lookup (via resolver)</text>
        <text class="ls-lbl-sub" x="463" y="209" text-anchor="middle">&lt;a-b-c-d&gt;.lan → A &lt;local IP&gt;</text>
      </g>
    </svg>
  </div>

  <ol class="grid grid-cols-1 md:grid-cols-3 gap-2 m-0 p-0 list-none">
    {#each ARCH_STEPS as item (item.id)}
      <li class="rounded-[6px] border border-border bg-[var(--surface-elevated)] p-2.5 text-xs">
        <div class="flex items-center gap-1.5 font-bold text-foreground mb-1">
          <span
            class="inline-flex size-4.5 items-center justify-center rounded-full border border-border bg-background font-mono text-[10px] font-bold shrink-0"
          >
            {item.step}
          </span>
          <span>{item.title}</span>
        </div>
        <p class="m-0 text-[11.5px] leading-relaxed text-muted-foreground">{item.summary}</p>
      </li>
    {/each}
  </ol>

  <p
    class="m-0 flex items-start gap-2 rounded-[6px] border border-border bg-[var(--surface-elevated)] px-3 py-2 text-[11.5px] leading-relaxed text-muted-foreground"
  >
    <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--shield-check] shrink-0 mt-0.5"></span>
    <span>
      Your public IP address is never saved, and no local IP records are stored in DNS. Bunny Scriptable DNS resolves
      your local IP directly from the hostname so your browser can connect with a trusted certificate.
    </span>
  </p>
</Card>

<style>
  .ls-zone {
    fill: color-mix(in srgb, var(--surface-elevated) 72%, transparent);
    stroke: var(--border);
    stroke-width: 1;
    stroke-dasharray: 4 3;
  }
  .ls-zone-lbl {
    font-family: var(--font-sans);
    font-size: 9.8px;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    fill: var(--muted-foreground);
  }
  .ls-card {
    fill: var(--card);
    stroke: var(--border);
    stroke-width: 1.25;
  }
  .ls-card-hdr {
    fill: var(--surface-elevated);
  }
  .ls-pill-box {
    fill: var(--surface-elevated);
    stroke: var(--border);
    stroke-width: 1;
  }
  .ls-title {
    font-family: var(--font-sans);
    font-size: 12px;
    font-weight: 700;
    fill: var(--foreground);
  }
  .ls-code {
    font-family: var(--font-mono);
    font-size: 9.8px;
    font-weight: 600;
    fill: var(--foreground);
  }
  .ls-sub {
    font-family: var(--font-sans);
    font-size: 9.8px;
    fill: var(--muted-foreground);
  }
  .ls-edge {
    fill: none;
    stroke-width: 1.9;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  .ls-edge-lan {
    stroke: var(--success-fg);
  }
  .ls-edge-ctrl {
    stroke: var(--success-fg);
    stroke-dasharray: 5 3;
  }
  .ls-lbl-bg {
    fill: var(--background);
    stroke: var(--border);
    stroke-width: 0.9;
  }
  .ls-lbl-txt {
    font-family: var(--font-mono);
    font-size: 9px;
    font-weight: 700;
    fill: var(--foreground);
  }
  .ls-lbl-lan {
    font-family: var(--font-mono);
    font-size: 9.2px;
    font-weight: 700;
    fill: var(--success-fg);
  }
  .ls-lbl-sub {
    font-family: var(--font-sans);
    font-size: 8.5px;
    fill: var(--muted-foreground);
  }
</style>
