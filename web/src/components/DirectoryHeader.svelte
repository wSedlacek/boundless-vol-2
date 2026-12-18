<script lang="ts">
  import type { Snippet } from 'svelte';
  import { t } from '$lib/i18n';
  import { FEATURES_BASE_NOTE } from '../lib/features-data';
  let { page, children }: { page: string; children?: Snippet } = $props();
</script>

{#if page === 'app-tutors'}
  <div class="sec-hdr">
    <div class="sec-eyebrow">Volume 1 · Appendix J · ROM-Extracted Move Tutor Compendium</div>
    <h2>{t('ref.tutors')}</h2>
    <p class="sec-sub">
      All 60 Shard Tutor moves across Driftveil, Lentimas, Humilau, and Nacrene Cities plus 9 Special Tutor moves, with
      exact shard costs and live Layer 2a Redux compatibility across all 1,364 Pokémon &amp; forms.
    </p>
  </div>
{:else if page === 'app-facilities'}
  <div class="sec-hdr">
    <div class="sec-eyebrow">Volume 1 · Appendix K · Battle Venues &amp; Competitive Rosters</div>
    <h2>{t('ref.facilities')}</h2>
    <p class="sec-sub">
      Searchable ROM-extracted trainer &amp; Pokémon sets across all 7 Unova Battle Venues (Battle Subway, PWT &amp;
      Masters, Black Tower / White Treehollow, Big Stadium, Small Court, MS Royal Unova, and Ferris Wheel). Send any
      roster directly into the Gen 5 Damage Calc &amp; Switch Estimate.
    </p>
  </div>
{:else if page === 'credits'}
  <header class="cred-top-hdr flex flex-col gap-1.5 [padding:6px_2px_0] max-w-[760px]">
    <div class="cred-kicker" data-no-translate>
      {t('credits.kicker')}
    </div>
    <h1
      class="cred-title m-0 text-[26px] leading-[1.15] font-black text-foreground tracking-[-0.02em]"
      data-no-translate
    >
      {t('credits.title')}
    </h1>
    <p class="cred-sub">
      Everyone whose work makes Boundless Black 2 Enhanced &amp; Redux possible - upstream ROM patches, base-hack
      artists, the native 3DS stack, B4Ya’s Boundless Black 2 Community Guide (<a
        class="cred-inline-link text-sky-700 font-bold underline [text-decoration-thickness:1px] [text-underline-offset:2px] [word-break:break-all]"
        href="https://b4yaa.github.io/boundless-black-2/"
        target="_blank"
        rel="noopener noreferrer"
      >
        b4yaa.github.io/boundless-black-2/
      </a>) for Live Sync tech (<a
        class="cred-inline-link text-sky-700 font-bold underline [text-decoration-thickness:1px] [text-underline-offset:2px] [word-break:break-all]"
        href="https://github.com/B4Yaa/BB2-LiveSync"
        target="_blank"
        rel="noopener noreferrer"
      >
        BB2-LiveSync
      </a>) and Trainer Profile docs (<a
        class="cred-inline-link text-sky-700 font-bold underline [text-decoration-thickness:1px] [text-underline-offset:2px] [word-break:break-all]"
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
  <header class="feat-top-hdr flex flex-col gap-1.5 [padding:6px_2px_0] max-w-[760px]">
    <div class="feat-kicker" data-no-translate>
      {t('features.kicker')}
    </div>
    <h1
      class="feat-title m-0 text-[26px] leading-[1.15] font-black text-foreground tracking-[-0.02em]"
      data-no-translate
    >
      {t('features.title')}
    </h1>
    <p class="feat-sub">
      {FEATURES_BASE_NOTE.headerLead}
      <b>Enhanced</b> for UI polish and QoL on the vanilla Boundless curve;
      <b>Redux</b> for difficulty and the balance overhaul (new save);
      <b>New 3DS</b> for widescreen, 60 FPS, stereo 3D, and HOME Menu CIA presentation.
    </p>
    {@render children?.()}
  </header>
{/if}
