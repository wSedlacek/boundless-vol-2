<script lang="ts">
  import type { Snippet } from 'svelte';
  import { META } from '$lib/assets';
  import { t } from '$lib/i18n';
  import { FEATURES_BASE_NOTE } from '../lib/features-data';
  let { page, children }: { page: string; children?: Snippet } = $props();
</script>

{#if page === 'app-tutors'}
  <header class="sec-hdr ed-dir-masthead border-b border-border pb-3.5 mb-4">
    <div class="flex flex-wrap items-center justify-between gap-2 mb-1.5">
      <div class="sec-eyebrow font-mono text-[10.5px] font-bold tracking-[0.14em] uppercase text-milestone-fg m-0">
        Volume 1 · Appendix J · ROM-Extracted Move Tutor Compendium
      </div>
      <span
        class="ed-dir-badge inline-flex items-center rounded-[4px] border border-border bg-[var(--surface-elevated)] px-2 py-0.5 font-mono text-[10.5px] font-bold uppercase tracking-[0.1em] text-muted-foreground tabular-nums"
      >
        69 MOVES · 4 CITIES
      </span>
    </div>
    <h2 class="ed-dir-title m-0 text-foreground">{t('ref.tutors')}</h2>
    <p
      class="sec-sub ed-dir-sub m-0 mt-1.5 text-[13.5px] font-normal text-muted-foreground leading-[1.55] max-w-[74ch]"
    >
      All 60 Shard Tutor moves across Driftveil, Lentimas, Humilau, and Nacrene Cities plus 9 Special Tutor moves, with
      exact shard costs and live Layer 2a Vol. II compatibility across all {META.dexCounts.total.toLocaleString()} Pokémon
      &amp; forms.
    </p>
  </header>
{:else if page === 'app-facilities'}
  <header class="sec-hdr ed-dir-masthead border-b border-border pb-3.5 mb-4">
    <div class="flex flex-wrap items-center justify-between gap-2 mb-1.5">
      <div class="sec-eyebrow font-mono text-[10.5px] font-bold tracking-[0.14em] uppercase text-milestone-fg m-0">
        Volume 1 · Appendix K · Battle Venues &amp; Competitive Rosters
      </div>
      <span
        class="ed-dir-badge inline-flex items-center rounded-[4px] border border-border bg-[var(--surface-elevated)] px-2 py-0.5 font-mono text-[10.5px] font-bold uppercase tracking-[0.1em] text-muted-foreground tabular-nums"
      >
        7 VENUES · 230 TRAINERS
      </span>
    </div>
    <h2 class="ed-dir-title m-0 text-foreground">{t('ref.facilities')}</h2>
    <p
      class="sec-sub ed-dir-sub m-0 mt-1.5 text-[13.5px] font-normal text-muted-foreground leading-[1.55] max-w-[74ch]"
    >
      Searchable ROM-extracted trainer &amp; Pokémon sets across all 7 Unova Battle Venues (Battle Subway, PWT &amp;
      Masters, Black Tower / White Treehollow, Big Stadium, Small Court, MS Royal Unova, and Ferris Wheel). Send any
      roster directly into the Gen 5 Damage Calc &amp; Switch Estimate.
    </p>
  </header>
{:else if page === 'credits'}
  <header class="cred-top-hdr ed-dir-masthead flex flex-col gap-1.5 border-b border-border pb-4 mb-2 max-w-[780px]">
    <div
      class="cred-kicker font-mono text-[10.5px] font-bold tracking-[0.14em] uppercase text-milestone-fg"
      data-no-translate
    >
      {t('credits.kicker')}
    </div>
    <h1 class="cred-title ed-dir-title m-0 text-foreground" data-no-translate>
      {t('credits.title')}
    </h1>
    <p class="cred-sub ed-dir-sub m-0 text-[13.5px] font-normal text-muted-foreground leading-[1.58]">
      Everyone whose work makes Boundless Black 2 Vol. I &amp; Vol. II possible - upstream ROM patches, base-hack
      artists, the native 3DS stack, B4Ya’s Boundless Black 2 Community Guide (<a
        class="cred-inline-link text-sky-700 dark:text-sky-400 font-semibold underline [text-decoration-thickness:1px] [text-underline-offset:2px] [word-break:break-all]"
        href="https://b4yaa.github.io/boundless-black-2/"
        target="_blank"
        rel="noopener noreferrer"
      >
        b4yaa.github.io/boundless-black-2/
      </a>) for Live Sync tech (<a
        class="cred-inline-link text-sky-700 dark:text-sky-400 font-semibold underline [text-decoration-thickness:1px] [text-underline-offset:2px] [word-break:break-all]"
        href="https://github.com/B4Yaa/BB2-LiveSync"
        target="_blank"
        rel="noopener noreferrer"
      >
        BB2-LiveSync
      </a>) and Trainer Profile docs (<a
        class="cred-inline-link text-sky-700 dark:text-sky-400 font-semibold underline [text-decoration-thickness:1px] [text-underline-offset:2px] [word-break:break-all]"
        href="https://b4yaa.github.io/boundless-black-2/docs/profile/"
        target="_blank"
        rel="noopener noreferrer"
      >
        docs/profile/
      </a>), research sources, tooling, and AI assistance.
    </p>
    {@render children?.()}
  </header>
{:else if page === 'features'}
  <header class="feat-top-hdr ed-dir-masthead flex flex-col gap-1.5 border-b border-border pb-4 mb-2 max-w-[780px]">
    <div
      class="feat-kicker font-mono text-[10.5px] font-bold tracking-[0.14em] uppercase text-milestone-fg"
      data-no-translate
    >
      {t('features.kicker')}
    </div>
    <h1 class="feat-title ed-dir-title m-0 text-foreground" data-no-translate>
      {t('features.title')}
    </h1>
    <p class="feat-sub ed-dir-sub m-0 text-[13.5px] font-normal text-muted-foreground leading-[1.58]">
      {FEATURES_BASE_NOTE.headerLead}
      <strong class="font-semibold text-foreground">Vol. I</strong> for UI polish and QoL on the vanilla Boundless
      curve;
      <strong class="font-semibold text-foreground">Vol. II</strong> for difficulty and the balance overhaul (new save);
      <strong class="font-semibold text-foreground">New 3DS</strong> for widescreen, 60 FPS, stereo 3D, and HOME Menu CIA
      presentation.
    </p>
    {@render children?.()}
  </header>
{/if}

<style>
  .sec-hdr.ed-dir-masthead {
    display: block !important;
  }

  .ed-dir-title {
    font-family: var(--font-display);
    font-variation-settings:
      'opsz' 72,
      'wght' 750,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(1.5rem, 2.5vw, 1.98rem);
    font-weight: 750;
    line-height: 1.08;
    letter-spacing: -0.028em;
  }

  .ed-dir-sub {
    color: var(--muted-foreground) !important;
  }
</style>
