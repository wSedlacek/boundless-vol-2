<script lang="ts">
  import CoverHeader from '$lib/components/layout/CoverHeader.svelte';
  import CoverStat from '$lib/components/layout/CoverStat.svelte';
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

<CoverHeader
  localized
  glow={[
    'color-mix(in oklch, var(--primary) 85%, transparent)',
    'color-mix(in oklch, var(--teal-fg) 75%, transparent)',
  ]}
  columns="minmax(0, 1.2fr) minmax(290px, 0.8fr)"
>
  {#snippet kicker()}{t('credits.kicker')}{/snippet}
  {#snippet title()}{t('credits.title')}{/snippet}
  {#snippet lead()}
    Everyone whose work makes Pokémon Unwritten and Boundless Black 2 Vol. I possible - upstream ROM patches, base-hack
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
  {/snippet}
  {#snippet facts()}
    <CoverStat href="#credits-patches" onjump={() => onJump('credits-patches')} value={patchCount}>
      Upstream patches
    </CoverStat>
    <CoverStat href="#credits-3ds" onjump={() => onJump('credits-3ds')} value={n3dsCount}>3DS engine layers</CoverStat>
    <CoverStat href="#credits-legal" onjump={() => onJump('credits-legal')} value={totalCredits}>
      Total credits
    </CoverStat>
    <CoverStat href="#credits-legal" onjump={() => onJump('credits-legal')} value="0">Copyrighted ROMs</CoverStat>
  {/snippet}
  {#snippet aside()}
    <aside class="prov-card" aria-label="Open provenance summary">
      <div class="prov-head">
        <span aria-hidden="true" class="icon-[lucide--shield-check] size-4 text-[var(--success-fg)] shrink-0"></span>
        <span class="font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-[var(--success-fg)]">
          Clean-Room Provenance Verified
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
  {/snippet}
</CoverHeader>

<style>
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
</style>
