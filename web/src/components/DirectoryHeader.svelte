<script lang="ts">
  import { Link } from '$lib/components/ui-extras/link/index.js';
  import PageHeader from '$lib/components/layout/PageHeader.svelte';
  import type { Snippet } from 'svelte';
  import { META } from '$lib/assets';
  import { t } from '$lib/i18n';
  import { FEATURES_BASE_NOTE } from '../lib/features-note';
  let { page, children }: { page: string; children?: Snippet } = $props();
</script>

{#if page === 'app-tutors' || page === 'app-facilities'}
  {@const tutors = page === 'app-tutors'}
  <PageHeader
    prefix="ed-dir"
    class="sec-hdr ed-dir-masthead"
    eyebrow={tutors
      ? 'Volume 1 · Appendix J · ROM-Extracted Move Tutor Compendium'
      : 'Volume 1 · Appendix K · Battle Venues & Competitive Rosters'}
    badge={tutors ? '69 MOVES · 4 CITIES' : '7 VENUES · 230 TRAINERS'}
  >
    {#snippet title()}{tutors ? t('ref.tutors') : t('ref.facilities')}{/snippet}
    {#snippet description()}
      {#if tutors}All 60 Shard Tutor moves across Driftveil, Lentimas, Humilau, and Nacrene Cities plus 9 Special Tutor
        moves, with exact shard costs and live Unwritten compatibility across all {META.dexCounts.total.toLocaleString()}
        Pokémon &amp; forms.{:else}Searchable ROM-extracted trainer &amp; Pokémon sets across all 7 Unova Battle Venues
        (Battle Subway, PWT &amp; Masters, Black Tower / White Treehollow, Big Stadium, Small Court, MS Royal Unova, and
        Ferris Wheel). Send any roster directly into the Gen 5 Damage Calc &amp; Switch Estimate.{/if}
    {/snippet}
  </PageHeader>
{:else if page === 'credits' || page === 'features'}
  {@const credits = page === 'credits'}
  <PageHeader
    prefix={credits ? 'cred' : 'feat'}
    level={1}
    localized
    class={`${credits ? 'cred-top-hdr' : 'feat-top-hdr'} ed-dir-masthead pb-4 mb-2 max-w-[780px]`}
    eyebrow={credits ? t('credits.kicker') : t('features.kicker')}
  >
    {#snippet title()}{credits ? t('credits.title') : t('features.title')}{/snippet}
    {#snippet description()}
      {#if credits}Everyone whose work makes Pokémon Unwritten and Boundless Black 2 Vol. I possible - upstream ROM
        patches, base-hack artists, the native 3DS stack, B4Ya’s Boundless Black 2 Community Guide (<Link
          external
          class="cred-inline-link underline break-all"
          href="https://b4yaa.github.io/boundless-black-2/"
        >
          b4yaa.github.io/boundless-black-2/
        </Link>) for Live Sync tech (<Link
          external
          class="cred-inline-link underline break-all"
          href="https://github.com/B4Yaa/BB2-LiveSync"
        >
          BB2-LiveSync
        </Link>) and Trainer Profile docs (<Link
          external
          class="cred-inline-link underline break-all"
          href="https://b4yaa.github.io/boundless-black-2/docs/profile/"
        >
          docs/profile/
        </Link>), research sources, tooling, and AI assistance.{:else}{FEATURES_BASE_NOTE.headerLead}
        <strong class="font-semibold text-foreground">Vol. I</strong> for UI polish and QoL on the vanilla Boundless
        curve;
        <strong class="font-semibold text-foreground">Unwritten</strong> for the 32-badge, 5-region campaign, difficulty
        modes, and balance overhaul (new save);
        <strong class="font-semibold text-foreground">New 3DS</strong> for widescreen, 60 FPS, stereo 3D, and HOME Menu CIA
        presentation.{/if}
    {/snippet}
    {@render children?.()}
  </PageHeader>
{/if}
