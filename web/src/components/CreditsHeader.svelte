<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { t } from '$lib/i18n';
  import { CREDIT_GROUPS, FAN_PROJECT_NOTICE } from '../lib/credits-data';

  let {
    onJump,
    onNavigate,
  }: {
    onJump: (anchor: string) => void;
    onNavigate: (target: string) => void;
  } = $props();

  const totalCredits = CREDIT_GROUPS.reduce((sum, g) => sum + g.entries.length, 0);
  const patchCount = CREDIT_GROUPS.find((g) => g.id === 'patches')?.entries.length ?? 0;
  const n3dsCount = CREDIT_GROUPS.find((g) => g.id === 'engine-3ds')?.entries.length ?? 0;
</script>

<header class="cred-cover">
  <div class="cred-cover-inner">
    <div class="cred-cover-main">
      <div class="cred-cover-kicker" data-no-translate>
        <span class="cred-cover-kicker-rule" aria-hidden="true"></span>
        <span>{t('credits.kicker')}</span>
      </div>
      <h1 data-no-translate>{t('credits.title')}</h1>
      <p class="cred-cover-sub">
        Everyone whose work makes Boundless Black 2 Vol. I &amp; Vol. II possible - upstream ROM patches, base-hack
        artists, the native 3DS stack, B4Ya’s Boundless Black 2 Community Guide (<a
          class="cred-inline-link text-sky-700 dark:text-sky-400 font-semibold underline [text-decoration-thickness:1px] [text-underline-offset:2px] [word-break:break-word]"
          href="https://b4yaa.github.io/boundless-black-2/"
          target="_blank"
          rel="noopener noreferrer"
        >
          b4yaa.github.io/boundless-black-2/
        </a>) for Live Sync tech (<a
          class="cred-inline-link text-sky-700 dark:text-sky-400 font-semibold underline [text-decoration-thickness:1px] [text-underline-offset:2px]"
          href="https://github.com/B4Yaa/BB2-LiveSync"
          target="_blank"
          rel="noopener noreferrer"
        >
          BB2-LiveSync
        </a>) and Trainer Profile docs (<a
          class="cred-inline-link text-sky-700 dark:text-sky-400 font-semibold underline [text-decoration-thickness:1px] [text-underline-offset:2px]"
          href="https://b4yaa.github.io/boundless-black-2/docs/profile/"
          target="_blank"
          rel="noopener noreferrer"
        >
          docs/profile/
        </a>), research sources, tooling, and AI transparency.
      </p>

      <div class="cred-cover-facts">
        <a
          class="cred-cstat"
          href="#credits-patches"
          onclick={(e) => {
            e.preventDefault();
            onJump('credits-patches');
          }}
        >
          <b>{patchCount}</b>
          <span>Upstream patches</span>
        </a>
        <a
          class="cred-cstat"
          href="#credits-3ds"
          onclick={(e) => {
            e.preventDefault();
            onJump('credits-3ds');
          }}
        >
          <b>{n3dsCount}</b>
          <span>3DS engine layers</span>
        </a>
        <a
          class="cred-cstat"
          href="#credits-legal"
          onclick={(e) => {
            e.preventDefault();
            onJump('credits-legal');
          }}
        >
          <b>{totalCredits}</b>
          <span>Total credits</span>
        </a>
        <a
          class="cred-cstat"
          href="#credits-legal"
          onclick={(e) => {
            e.preventDefault();
            onJump('credits-legal');
          }}
        >
          <b>0</b>
          <span>Copyrighted ROMs</span>
        </a>
      </div>
    </div>

    <aside class="prov-card" aria-label="Open provenance summary">
      <div class="prov-head">
        <span aria-hidden="true" class="icon-[lucide--shield-check] size-4 text-[var(--success-fg)] shrink-0"></span>
        <span class="font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-[var(--success-fg)]">
          Verified Clean-Room Provenance
        </span>
      </div>
      <dl class="prov-list m-0">
        <div class="prov-row">
          <dt>NDS Patch Pinning</dt>
          <dd>SHA-256 verified in <code>patches/nds/manifest.json</code></dd>
        </div>
        <div class="prov-row">
          <dt>3DS Decomp &amp; Port</dt>
          <dd>Byte-exact upstream checks via <code>upstream.lock</code></dd>
        </div>
        <div class="prov-row">
          <dt>Maintainer</dt>
          <dd>{FAN_PROJECT_NOTICE.maintainer}</dd>
        </div>
      </dl>
      <div class="flex flex-wrap gap-2 pt-1">
        <Button
          variant="outline"
          size="sm"
          class="no-underline"
          href="/features"
          onclick={(e) => {
            e.preventDefault();
            onNavigate('vol-features');
          }}
        >
          <span aria-hidden="true" class="icon-[lucide--layers] size-3.5 text-muted-foreground"></span>
          <span>Features by Layer</span>
        </Button>
        <Button
          variant="outline"
          size="sm"
          class="no-underline"
          href={FAN_PROJECT_NOTICE.repos[0].url}
          target="_blank"
          rel="noopener noreferrer"
        >
          <span aria-hidden="true" class="icon-[lucide--external-link] size-3.5 text-muted-foreground"></span>
          <span>GitHub Repo</span>
        </Button>
      </div>
    </aside>
  </div>
</header>

<style>
  .cred-cover {
    position: relative;
    overflow: hidden;
    isolation: isolate;
    width: 100%;
    background: var(--background);
    padding: 28px 24px;
    border-bottom: 1px solid var(--border);
    color: var(--foreground);
  }
  .cred-cover::before {
    content: '';
    position: absolute;
    inset: -12%;
    z-index: 0;
    pointer-events: none;
    opacity: 0.17;
    background-image:
      radial-gradient(circle at 1px 1px, color-mix(in oklch, var(--foreground) 45%, transparent) 1px, transparent 0),
      radial-gradient(
        ellipse 52% 68% at 18% 26%,
        color-mix(in oklch, var(--primary) 85%, transparent) 0%,
        transparent 68%
      ),
      radial-gradient(
        ellipse 48% 64% at 84% 72%,
        color-mix(in oklch, var(--teal-fg) 75%, transparent) 0%,
        transparent 70%
      );
    background-size:
      28px 28px,
      100% 100%,
      100% 100%;
    background-repeat: repeat, no-repeat, no-repeat;
  }
  .cred-cover-inner {
    position: relative;
    z-index: 2;
    max-width: 1232px;
    width: 100%;
    margin: 0 auto;
    display: grid;
    grid-template-columns: minmax(0, 1.2fr) minmax(290px, 0.8fr);
    gap: 24px 36px;
    align-items: center;
  }
  .cred-cover-main {
    min-width: 0;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
  }
  .cred-cover-kicker {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 12px;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.14em;
    line-height: 1;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }
  .cred-cover-kicker-rule {
    display: inline-block;
    width: 14px;
    height: 2px;
    background: var(--primary);
    flex-shrink: 0;
  }
  h1 {
    margin: 0 0 10px;
    font-family: var(--font-display, 'Fraunces Variable', Georgia, serif);
    font-variation-settings:
      'opsz' 144,
      'wght' 820,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(28px, 3.6vw, 44px);
    font-weight: 820;
    line-height: 1.04;
    letter-spacing: -0.032em;
    color: var(--foreground);
    text-wrap: balance;
  }
  .cred-cover-sub {
    margin: 0 0 18px;
    max-width: 62ch;
    font-size: clamp(13.5px, 1.3vw, 14.5px);
    line-height: 1.56;
    color: var(--muted-foreground);
    text-wrap: pretty;
  }
  .cred-cover-facts {
    display: flex;
    flex-wrap: wrap;
    align-items: stretch;
    gap: 12px 0;
    padding-top: 14px;
    border-top: 1px solid color-mix(in oklch, var(--border) 80%, transparent);
    width: 100%;
  }
  .cred-cstat {
    padding: 0 18px 0 0;
    margin-right: 18px;
    border-right: 1px solid color-mix(in oklch, var(--border) 70%, transparent);
    display: flex;
    flex-direction: column;
    justify-content: center;
    text-decoration: none !important;
  }
  .cred-cstat:last-child {
    border-right: 0;
    padding-right: 0;
    margin-right: 0;
  }
  .cred-cstat b {
    display: block;
    font-family: var(--font-display, 'Fraunces Variable', Georgia, serif);
    font-variation-settings:
      'opsz' 48,
      'wght' 760,
      'SOFT' 0,
      'WONK' 0;
    font-size: 18px;
    font-weight: 760;
    line-height: 1.15;
    color: var(--foreground);
    font-variant-numeric: tabular-nums;
  }
  .cred-cstat:hover b {
    color: var(--milestone-fg);
  }
  .cred-cstat span {
    display: block;
    margin-top: 2px;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--muted-foreground);
    white-space: nowrap;
  }
  .prov-card {
    border: 1px solid var(--border);
    border-radius: 8px;
    background: color-mix(in oklch, var(--card) 92%, var(--background));
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .prov-head {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .prov-list {
    display: flex;
    flex-direction: column;
    gap: 1px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--border);
    overflow: hidden;
  }
  .prov-row {
    background: var(--background);
    padding: 8px 10px;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .prov-row dt {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }
  .prov-row dd {
    margin: 0;
    font-size: 12px;
    line-height: 1.4;
    color: var(--foreground);
  }
  .prov-row code {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 11px;
    color: var(--milestone-fg);
  }
  @media (max-width: 960px) {
    .cred-cover-inner {
      grid-template-columns: minmax(0, 1fr);
      gap: 20px;
    }
  }
  @media (max-width: 760px) {
    .cred-cover {
      padding: 22px 16px 20px;
    }
    h1 {
      font-size: clamp(24px, 6.4vw, 32px);
    }
  }
  @media (max-width: 560px) {
    .cred-cover-facts {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px 14px;
    }
    .cred-cstat {
      border-right: 0;
      padding-right: 0;
      margin-right: 0;
    }
  }
</style>
