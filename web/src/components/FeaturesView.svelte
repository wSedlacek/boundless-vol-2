<script lang="ts">
  import { REPOSITORY_URL } from '$lib/repository';
  import WaterStoneExample from './WaterStoneExample.svelte';
  import * as Card from '$lib/components/ui/card';
  import ClayBattle from './ClayBattle.svelte';
  import FeaturesHeader from './FeaturesHeader.svelte';
  import FeaturesCharts from './FeaturesCharts.svelte';
  import FeatureMediaSlot from './FeatureMediaSlot.svelte';
  import { scrollBehavior } from '$lib/guide-motion';
  import { Button } from '$lib/components/ui/button';
  import { Link } from '$lib/components/ui-extras/link/index.js';
  import { onMount } from 'svelte';
  import { FEATURE_GROUPS, FEATURES_START_NOTE, LAYER_MATRIX_ROWS } from '../lib/features-data';
  import type { CreditKind, FeatureEntry } from '../lib/features-data';
  import { getLang } from '../lib/i18n';

  const lang = $derived(getLang());
  let activeAnchor = $state<string>('features-compare');
  const comparisonLayers = ['Base BB2', 'Vol. I', 'Vol. II', 'New 3DS'] as const;
  let comparisonLayer = $state('Vol. II');
  let vol1Filter = $state<string>('all');

  const w = () => window as any;

  const NAV_SECTIONS = [
    {
      anchor: 'features-compare',
      label: 'Layer Comparison',
      icon: 'icon-[lucide--table-2]',
      group: 'Overview',
      count: 0,
    },
    ...FEATURE_GROUPS.map((g, idx) => ({
      anchor: g.anchor,
      label: g.shortTitle,
      icon: g.icon,
      group: idx === 0 ? 'Feature Layers' : '',
      count: g.entries.length,
    })),
  ];

  const creditKindLabel: Record<CreditKind, string> = {
    external: 'Upstream',
    extended: 'Extended',
    inspired: 'Inspired by',
  };

  const creditDotClass: Record<CreditKind, string> = {
    external: 'bg-[var(--milestone-fg)]',
    extended: 'bg-[var(--info-fg)]',
    inspired: 'bg-[var(--violet-fg)]',
  };

  // Zero-orphan magazine layout planner per category:
  // - Odd media count -> 1 full-width lead editorial spread + remaining media in balanced 2-up showcase
  // - Even media count -> balanced 2-up magazine showcase cards (flush top media + editorial copy)
  // - Text/spec entries -> exact zero-orphan grid (1, 2, 3, 2x2, 2+3 bento, 3x2)
  function splitCategoryLayout(entries: ReadonlyArray<FeatureEntry>) {
    const withMedia = entries.filter((e) => Boolean(e.media));
    const specs = entries.filter((e) => !e.media);
    const leadSpread = withMedia.length % 2 === 1 ? withMedia[0] : undefined;
    const mediaPair = leadSpread ? withMedia.slice(1) : withMedia;
    return { leadSpread, mediaPair, specs };
  }

  function specGridClass(count: number): string {
    if (count === 1) {
      return 'grid-cols-1';
    }
    if (count === 3 || count === 6) {
      return 'grid-cols-1 md:grid-cols-3';
    }
    if (count === 5) {
      return 'grid-cols-1 md:grid-cols-6';
    }
    return 'grid-cols-1 md:grid-cols-2';
  }

  function specItemSpanClass(count: number, idx: number): string {
    if (count === 5) {
      return idx < 2 ? 'md:col-span-3' : 'md:col-span-2';
    }
    return '';
  }

  function jumpToGroup(anchor: string) {
    const el = document.getElementById(anchor);
    if (!el) {
      return;
    }
    activeAnchor = el.closest('.feat-chapter')?.id ?? anchor;
    if (typeof w().scrollToAnchor === 'function') {
      w().scrollToAnchor?.(anchor, { behavior: scrollBehavior(), centerIfSmall: false, updateHash: false });
    } else {
      el.scrollIntoView({ behavior: scrollBehavior(), block: 'start' });
    }
  }

  function followGuideLink(href: string) {
    const id = href.replace(/^#/, '');
    if (typeof w().jumpToGuideAnchor === 'function') {
      w().jumpToGuideAnchor?.(id);
    } else if (typeof w().setGuideView === 'function') {
      if (id === 'view-guide' || id === 'top') {
        w().setGuideView?.('guide', 'top');
      } else if (id === 'vol-patcher' || id === 'view-patcher') {
        w().setGuideView?.('patcher');
      } else if (id === 'vol-credits' || id === 'view-credits' || id.startsWith('credits-')) {
        w().setGuideView?.('credits', id.startsWith('credits-') ? id : '');
      } else if (id === 'vol-methodology' || id === 'view-methodology') {
        w().setGuideView?.('methodology');
      } else if (id === 'vol-features' || id === 'view-features' || id.startsWith('features-')) {
        w().setGuideView?.('features', id.startsWith('features-') ? id : '');
      } else if (id === 'vol-sync' || id === 'vol-profile' || id.startsWith('tool-')) {
        w().setGuideView?.('profile', id);
      } else if (id === 'vol-ref' || id === 'controls-options' || id === 'trainers-school' || id.startsWith('app-')) {
        w().setGuideView?.('ref', id === 'vol-ref' ? '' : id);
      } else {
        w().setGuideView?.('guide', id);
      }
    }
  }

  function openCredit(creditId: string) {
    followGuideLink(`credits-entry-${creditId}`);
  }

  onMount(() => {
    const targets = NAV_SECTIONS.flatMap((item) => {
      const el = document.getElementById(item.anchor);
      return el ? [el] : [];
    });
    const visible: Record<string, number> = {};

    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) {
            visible[e.target.id] = e.boundingClientRect.top;
          } else {
            delete visible[e.target.id];
          }
        }
        let best = '';
        let bestTop = Infinity;
        for (const [id, top] of Object.entries(visible)) {
          if (top < bestTop) {
            bestTop = top;
            best = id;
          }
        }
        if (best) {
          activeAnchor = best;
        }
      },
      { rootMargin: '-120px 0px -55% 0px', threshold: 0 },
    );

    targets.forEach((el) => io.observe(el));
    return () => io.disconnect();
  });
</script>

{#snippet metaBadge(entry: FeatureEntry)}
  {#if entry.badge}
    <span
      class="font-mono text-[10px] font-semibold tracking-[0.09em] uppercase text-muted-foreground/85 whitespace-nowrap tabular-nums"
    >
      {entry.badge}
    </span>
  {/if}
{/snippet}

{#snippet entryFooter(entry: FeatureEntry)}
  {#if entry.credit || (entry.tags && entry.tags.length > 0) || entry.guideHref}
    <footer class="flex flex-col justify-end gap-2 mt-4 pt-2.5 border-t border-border/75">
      {#if entry.credit}
        <button
          type="button"
          class="group inline-flex items-center gap-1.5 self-start max-w-full p-0 border-0 bg-transparent font-mono text-[10.5px] leading-snug text-muted-foreground hover:text-foreground transition-colors cursor-pointer text-left"
          title={`View full credit for ${entry.credit.label}`}
          onclick={() => openCredit(entry.credit!.creditId)}
        >
          <span aria-hidden="true" class={`size-1.5 rounded-full shrink-0 ${creditDotClass[entry.credit.kind]}`}></span>
          <span class="break-words">
            <span class="opacity-70">{creditKindLabel[entry.credit.kind]}</span>
            {entry.credit.kind === 'inspired' ? ' ' : ' · '}
            <span class="text-foreground/90 group-hover:text-foreground">{entry.credit.label}</span>
          </span>
          <span
            aria-hidden="true"
            class="icon-[lucide--arrow-up-right] size-3 shrink-0 opacity-60 group-hover:opacity-100 transition-opacity"
          ></span>
        </button>
      {/if}
      {#if (entry.tags && entry.tags.length > 0) || entry.guideHref}
        <div class="flex flex-wrap items-center justify-between gap-x-3 gap-y-2">
          {#if entry.tags && entry.tags.length > 0}
            <div class="flex flex-wrap gap-1.5 min-w-0">
              {#each entry.tags as tag (tag)}
                <span
                  class="inline-flex items-center h-5 px-1.5 rounded-[4px] bg-[var(--surface-elevated)] border border-border/80 text-muted-foreground font-mono text-[10px] font-medium whitespace-nowrap"
                >
                  {tag}
                </span>
              {/each}
            </div>
          {/if}
          {#if entry.guideHref}
            <a
              class="group inline-flex items-center gap-1 h-5 font-mono text-[10.5px] font-semibold tracking-[0.02em] text-muted-foreground hover:text-foreground transition-colors whitespace-nowrap no-underline shrink-0 ml-auto"
              href={`#${entry.guideHref.replace(/^#/, '')}`}
              onclick={(e) => {
                e.preventDefault();
                followGuideLink(entry.guideHref!);
              }}
            >
              <span>{entry.guideLabel || 'Open in guide'}</span>
              <span
                aria-hidden="true"
                class="icon-[lucide--arrow-right] size-3 transition-transform group-hover:translate-x-0.5"
              ></span>
            </a>
          {/if}
        </div>
      {/if}
    </footer>
  {/if}
{/snippet}

{#snippet detailCopy(entry: FeatureEntry)}
  <p class="m-0 text-[12.5px] leading-relaxed text-muted-foreground text-pretty">{entry.details}</p>
  {@render highlightsStrip(entry)}
{/snippet}

{#snippet highlightsStrip(entry: FeatureEntry)}
  {#if entry.highlights && entry.highlights.length > 0}
    <dl
      class="m-0 mt-1.5 grid grid-cols-[repeat(auto-fit,minmax(min(100%,105px),1fr))] gap-px bg-[var(--border)] border border-border rounded-[5px] overflow-hidden"
    >
      {#each entry.highlights as row (row.label)}
        <div class="flex flex-col gap-0.5 bg-[var(--background)] px-3 py-2 min-w-0">
          <dt class="font-mono text-[9.5px] font-bold tracking-[0.08em] uppercase text-muted-foreground">
            {row.label}
          </dt>
          <dd class="m-0 text-xs font-semibold leading-snug text-foreground tabular-nums text-pretty">
            {row.value}
          </dd>
        </div>
      {/each}
    </dl>
  {/if}
{/snippet}

<article
  id="vol-features"
  class="feat-page flex w-full flex-col text-[14px] leading-[1.6] text-muted-foreground"
  aria-label="Boundless Black 2 Features by Layer"
  data-lang={lang}
>
  <FeaturesHeader onJump={jumpToGroup} onNavigate={followGuideLink} />

  <div class="mx-auto w-full max-w-[1280px] px-3.5 pt-5 pb-12 sm:px-6 sm:pt-7">
    <div class="feat-book">
      <!-- Sticky Left Editorial Rail (collapses to compact bar on < 1180px) -->
      <nav class="feat-nav" aria-label="Features Sections">
        <div class="feat-rail">
          {#each NAV_SECTIONS as item, i (item.anchor)}
            {#if item.group}
              <div class="feat-rail-group">{item.group}</div>
            {/if}
            <button
              type="button"
              class="feat-rail-link"
              aria-current={activeAnchor === item.anchor ? 'location' : undefined}
              data-jump={item.anchor}
              onclick={() => jumpToGroup(item.anchor)}
            >
              <span class={item.icon} aria-hidden="true"></span>
              <span class="feat-rail-lbl">{item.label}</span>
              <small>{item.count ? item.count : String(i + 1).padStart(2, '0')}</small>
            </button>
          {/each}

          <div class="feat-rail-group">Related</div>
          <button type="button" class="feat-rail-link" onclick={() => followGuideLink('vol-credits')}>
            <span class="icon-[lucide--award]" aria-hidden="true"></span>
            <span class="feat-rail-lbl">Credits &amp; Sources</span>
          </button>
          <button type="button" class="feat-rail-link" onclick={() => followGuideLink('vol-methodology')}>
            <span class="icon-[lucide--book-open]" aria-hidden="true"></span>
            <span class="feat-rail-lbl">Vol. II Methodology</span>
          </button>
        </div>

        <div class="feat-compact-nav">
          <span aria-hidden="true" class="icon-[lucide--list] size-4 shrink-0 text-muted-foreground"></span>
          <select
            aria-label="Jump to features section"
            value={activeAnchor}
            onchange={(e) => jumpToGroup(e.currentTarget.value)}
          >
            {#each NAV_SECTIONS as item, i (item.anchor)}
              <option value={item.anchor}>{String(i + 1).padStart(2, '0')} · {item.label}</option>
            {/each}
          </select>
        </div>
      </nav>

      <!-- Main Editorial Chapters -->
      <div class="feat-chapters min-w-0 flex flex-col">
        <!-- Chapter 01: Layer Comparison Matrix & Save Notice -->
        <section id="features-compare" class="feat-chapter" aria-labelledby="feat-compare-heading">
          <div class="feat-chapter-head">
            <div class="font-mono text-[10px] font-bold tracking-[0.14em] uppercase text-[var(--milestone-fg)]">
              Overview · Base vs. Vol. I vs. Vol. II vs. New 3DS
            </div>
            <h2 id="feat-compare-heading" class="feat-chapter-title">What each layer changes</h2>
          </div>

          <div class="rounded-[8px] border border-border bg-[var(--card)] overflow-hidden">
            <div class="matrix-controls" role="group" aria-labelledby="feat-compare-heading">
              {#each comparisonLayers as layer (layer)}
                <button
                  type="button"
                  aria-pressed={comparisonLayer === layer}
                  onclick={() => (comparisonLayer = layer)}
                >
                  {layer}
                </button>
              {/each}
            </div>
            <div class="overflow-x-auto">
              <table class="feat-matrix w-full border-collapse text-left text-xs" data-layer={comparisonLayer}>
                <thead>
                  <tr class="border-b border-border bg-[var(--background)]/80">
                    <th
                      class="px-3.5 py-2.5 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-muted-foreground w-[140px]"
                    >
                      Area
                    </th>
                    <th
                      class="px-3.5 py-2.5 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-[var(--milestone-fg)]"
                    >
                      Base BB2 v1.1.0
                    </th>
                    <th
                      class="px-3.5 py-2.5 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-[var(--info-fg)]"
                    >
                      + Vol. I
                    </th>
                    <th
                      class="px-3.5 py-2.5 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-[var(--success-fg)]"
                    >
                      + Vol. II
                    </th>
                    <th
                      class="px-3.5 py-2.5 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-[var(--violet-fg)]"
                    >
                      New 3DS Port
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {#each LAYER_MATRIX_ROWS as row (row.area)}
                    <tr class="border-b border-border/75 last:border-b-0 hover:bg-[var(--surface-elevated)]/40">
                      <th scope="row" class="px-3.5 py-2.5 font-semibold text-foreground align-top whitespace-nowrap">
                        {row.area}
                      </th>
                      <td class="px-3.5 py-2.5 text-muted-foreground align-top leading-snug">{row.base}</td>
                      <td class="px-3.5 py-2.5 text-foreground/90 align-top leading-snug">{row.vol1}</td>
                      <td
                        class="px-3.5 py-2.5 text-foreground align-top leading-snug bg-[color-mix(in_srgb,var(--success-fg)_5%,transparent)]"
                      >
                        {row.vol2}
                      </td>
                      <td class="px-3.5 py-2.5 text-muted-foreground align-top leading-snug">{row.n3ds}</td>
                    </tr>
                  {/each}
                </tbody>
              </table>
            </div>
          </div>

          <article
            id="features-start"
            class="feat-note-card rounded-[8px] border border-border border-l-[3px] border-l-[var(--info-border)] bg-[var(--card)] overflow-hidden"
            aria-labelledby="feat-start-heading"
          >
            <header
              class="feat-note-head flex items-start gap-2.5 border-b border-border bg-[var(--background)]/60 px-4 py-3"
            >
              <span aria-hidden="true" class="icon-[lucide--triangle-alert] size-4 shrink-0 mt-0.5 text-info"></span>
              <div class="min-w-0">
                <div class="font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-info">
                  Before You Patch
                </div>
                <h3
                  id="feat-start-heading"
                  class="m-0 mt-0.5 font-display text-[15px] font-extrabold tracking-tight text-foreground"
                >
                  {FEATURES_START_NOTE.headline}
                </h3>
              </div>
            </header>
            <div class="px-4 py-3.5 flex flex-col gap-2 text-[13px] leading-relaxed text-muted-foreground">
              <p class="m-0 font-semibold text-foreground max-w-[76ch] text-pretty">{FEATURES_START_NOTE.summary}</p>
              <p class="m-0 max-w-[76ch] text-pretty">{FEATURES_START_NOTE.layers}</p>
            </div>
            <div
              class="feat-project-bar flex items-center justify-between gap-3 flex-wrap border-t border-border bg-[var(--background)]/45 px-4 py-2.5"
            >
              <span class="font-mono text-[10.5px] text-muted-foreground">
                Save format: <strong class="text-foreground">1 MiB bw2-boundless-1m</strong> across DS, melonDS &amp; New
                3DS
              </span>
              <div class="flex flex-wrap items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  class="no-underline"
                  href="/ref/controls-options"
                  onclick={(e) => {
                    e.preventDefault();
                    followGuideLink('controls-options');
                  }}
                >
                  <span>Controls &amp; Options</span>
                  <span aria-hidden="true" class="icon-[lucide--chevron-right] size-3.5 text-muted-foreground"></span>
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  class="no-underline"
                  href="/patcher"
                  onclick={(e) => {
                    e.preventDefault();
                    followGuideLink('vol-patcher');
                  }}
                >
                  <span>3DS &amp; NDS Patcher</span>
                  <span aria-hidden="true" class="icon-[lucide--chevron-right] size-3.5 text-muted-foreground"></span>
                </Button>
              </div>
            </div>
          </article>
          <FeaturesCharts />
        </section>

        <!-- Chapters 02–05: Base, Vol. I, Vol. II, New 3DS (Open Magazine Spreads) -->
        {#each FEATURE_GROUPS as group (group.id)}
          {@const visibleCategories =
            group.id === 'vol1' && vol1Filter !== 'all'
              ? group.categories.filter((c) => c.id === vol1Filter)
              : group.categories}
          <section
            id={group.anchor}
            class={`feat-chapter feat-layer tone-${group.tone}`}
            aria-labelledby={`feat-hdr-${group.id}`}
          >
            <div class="feat-chapter-head">
              <div class="flex items-center justify-between gap-2 flex-wrap">
                <div
                  class="feat-sec-kicker font-mono text-[10px] font-bold tracking-[0.14em] uppercase inline-flex items-center gap-1.5"
                >
                  <span class={`${group.icon} size-3.5`} aria-hidden="true"></span>
                  <span>{group.kicker}</span>
                </div>
                <span
                  class="font-mono text-[10.5px] font-semibold uppercase tracking-[0.08em] text-muted-foreground tabular-nums"
                >
                  {group.categories.length} sections · {group.entries.length} features
                </span>
              </div>

              <h2 id={`feat-hdr-${group.id}`} class="feat-chapter-title">
                {group.title}
              </h2>
              <p class="m-0 text-[14px] font-medium text-foreground/95 max-w-[72ch] text-pretty">
                {group.tagline}
              </p>
              <p class="m-0 text-[13px] leading-relaxed text-muted-foreground max-w-[74ch] text-pretty">
                {group.intro}
              </p>

              {#if group.saveNote}
                <div
                  class="inline-flex items-center gap-2 self-start rounded-[5px] border border-border bg-[var(--card)] px-2.5 py-1 text-[11.5px] text-muted-foreground"
                >
                  <span aria-hidden="true" class="icon-[lucide--hard-drive] size-3.5 text-[var(--feat-accent)] shrink-0"
                  ></span>
                  <span>{group.saveNote}</span>
                </div>
              {/if}

              {#if group.id === 'vol1'}
                <div
                  class="flex flex-wrap items-center gap-1.5 pt-1"
                  role="tablist"
                  aria-label="Filter Vol. I feature categories"
                >
                  <button
                    type="button"
                    role="tab"
                    aria-selected={vol1Filter === 'all'}
                    class={['feat-filter-pill', { 'is-active': vol1Filter === 'all' }]}
                    onclick={() => (vol1Filter = 'all')}
                  >
                    All ({group.entries.length})
                  </button>
                  {#each group.categories as cat (cat.id)}
                    <button
                      type="button"
                      role="tab"
                      aria-selected={vol1Filter === cat.id}
                      class={['feat-filter-pill', { 'is-active': vol1Filter === cat.id }]}
                      onclick={() => (vol1Filter = cat.id)}
                    >
                      <span class={`${cat.icon} size-3`} aria-hidden="true"></span>
                      <span>{cat.label}</span>
                      <span class="opacity-70">{cat.entries.length}</span>
                    </button>
                  {/each}
                </div>
              {/if}
            </div>

            <!-- Open Magazine Category Spreads (no nested outer box, zero orphan cells) -->
            <div class="flex flex-col gap-8 pt-1">
              {#each visibleCategories as category (category.id)}
                {@const layout = splitCategoryLayout(category.entries)}
                <div class="feat-spread-group flex flex-col gap-3.5" data-category-id={category.id}>
                  <!-- Editorial Subhead Divider -->
                  <header
                    class="feat-subhead grid grid-cols-[minmax(0,1fr)_auto] items-start gap-3 pb-2.5 border-b border-border"
                  >
                    <div class="flex items-start gap-2.5 min-w-0">
                      <span class={`${category.icon} feat-sec-icon size-4 shrink-0 mt-1`} aria-hidden="true"></span>
                      <div class="min-w-0">
                        <h3 class="m-0 font-display text-[17px] font-bold text-foreground tracking-tight leading-snug">
                          {category.label}
                        </h3>
                        <p class="m-0 mt-0.5 text-[12.5px] text-muted-foreground leading-snug text-pretty">
                          {category.summary}
                        </p>
                      </div>
                    </div>
                    <span
                      class="hidden sm:block pt-1 font-mono text-[10px] font-semibold uppercase tracking-[0.1em] text-muted-foreground tabular-nums"
                    >
                      {category.entries.length}
                      {category.entries.length === 1 ? 'feature' : 'features'}
                    </span>
                  </header>

                  {#if category.id === 'vol2-battles-guide'}
                    <div id="features-driftveil" class="grid gap-3 scroll-mt-[calc(var(--topbar-h)+60px)]">
                      <ClayBattle />
                    </div>
                  {:else if category.id === 'vol2-ecology-economy'}
                    <WaterStoneExample />
                  {/if}
                  <!-- 1. Optional Full-Width Editorial Lead Spread (for odd media count) -->
                  {#if layout.leadSpread}
                    {@const lead = layout.leadSpread}
                    <article
                      class="feat-lead-spread rounded-[8px] border border-border border-t-[2px] border-t-[var(--feat-accent)] bg-[var(--card)] overflow-hidden grid grid-cols-1 lg:grid-cols-[minmax(0,1.05fr)_minmax(320px,0.95fr)] items-stretch"
                      data-feature-id={lead.id}
                    >
                      <div class="p-5 sm:p-6 flex flex-col min-w-0">
                        <div class="flex flex-col gap-2.5 flex-1">
                          <div class="flex items-center justify-between gap-2 flex-wrap">
                            <span
                              class="font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-[var(--feat-accent)]"
                            >
                              Feature Spotlight
                            </span>
                            {@render metaBadge(lead)}
                          </div>
                          <h4
                            class="m-0 font-display text-[21px] sm:text-[23px] font-extrabold text-foreground leading-[1.15] tracking-tight text-balance"
                          >
                            {lead.name}
                          </h4>
                          <p class="feat-card-lead m-0 text-[14px] font-semibold leading-snug text-pretty">
                            {lead.blurb}
                          </p>
                          <p class="m-0 text-[13px] leading-relaxed text-muted-foreground text-pretty">
                            {lead.details}
                          </p>
                          {@render highlightsStrip(lead)}
                        </div>
                        {@render entryFooter(lead)}
                      </div>

                      {#if lead.media}
                        <div class="border-t lg:border-t-0 lg:border-l border-border min-w-0">
                          <FeatureMediaSlot media={lead.media} flush={true} />
                        </div>
                      {/if}
                    </article>
                  {/if}

                  <!-- 2. Balanced 2-Up Visual Magazine Showcase (flush top media, zero vertical voids) -->
                  {#if layout.mediaPair.length > 0}
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-4 items-stretch">
                      {#each layout.mediaPair as entry (entry.id)}
                        <article
                          class="feat-visual-card md:grid md:row-span-3 md:grid-rows-subgrid gap-0 rounded-[8px] border border-border bg-[var(--card)] overflow-hidden flex flex-col min-w-0"
                          data-feature-id={entry.id}
                        >
                          {#if entry.media}
                            <div class="border-b border-border">
                              <FeatureMediaSlot media={entry.media} flush={true} />
                            </div>
                          {/if}
                          <div
                            class="p-4 sm:p-5 flex flex-col flex-1 min-w-0 md:grid md:row-span-2 md:grid-rows-subgrid gap-0"
                          >
                            <div class="flex flex-col gap-2 flex-1">
                              {#if entry.badge}
                                <div class="flex items-center justify-between gap-2">
                                  {@render metaBadge(entry)}
                                </div>
                              {/if}
                              <h4
                                class="m-0 font-display text-[17.5px] font-extrabold text-foreground leading-snug tracking-tight text-balance"
                              >
                                {entry.name}
                              </h4>
                              <p class="feat-card-lead m-0 text-[13px] font-semibold leading-snug text-pretty">
                                {entry.blurb}
                              </p>
                              <p class="m-0 text-[12.5px] leading-relaxed text-muted-foreground text-pretty">
                                {entry.details}
                              </p>
                              {@render highlightsStrip(entry)}
                            </div>
                            {@render entryFooter(entry)}
                          </div>
                        </article>
                      {/each}
                    </div>
                  {/if}

                  {#if layout.specs.length > 0}
                    <div
                      class={`feat-spec-grid grid gap-px rounded-[8px] border border-border bg-[var(--border)] overflow-hidden ${specGridClass(layout.specs.length)}`}
                    >
                      {#each layout.specs as entry, idx (entry.id)}
                        <Card.Root
                          class={`feat-card md:grid md:row-span-2 md:grid-rows-subgrid gap-0 rounded-none p-4 sm:p-5 min-w-0 ${specItemSpanClass(layout.specs.length, idx)}`}
                          data-feature-id={entry.id}
                        >
                          <div class="flex flex-col gap-2 flex-1">
                            <div class="flex items-center justify-between gap-2">
                              <span
                                class="font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-[var(--feat-accent)] tabular-nums"
                              >
                                {String(idx + 1).padStart(2, '0')}
                              </span>
                              {@render metaBadge(entry)}
                            </div>
                            <h4
                              class="m-0 font-display text-[16px] font-bold text-foreground leading-snug tracking-tight text-balance"
                            >
                              {entry.name}
                            </h4>
                            <p class="feat-card-lead m-0 text-[13px] font-semibold leading-snug text-pretty">
                              {entry.blurb}
                            </p>
                            {@render detailCopy(entry)}
                          </div>
                          {@render entryFooter(entry)}
                        </Card.Root>
                      {/each}
                    </div>
                  {/if}
                </div>
              {/each}
            </div>
          </section>
        {/each}

        <aside
          class="feat-closing-note mt-6 rounded-[8px] border border-border bg-[var(--card)] px-5 py-4 text-xs leading-relaxed text-muted-foreground"
          aria-label="Further reading"
        >
          <p class="m-0">
            <strong class="font-semibold text-foreground">Want the full balance tables or upstream provenance?</strong>
            Explore the
            <Link
              href="/methodology"
              onclick={(e) => {
                e.preventDefault();
                followGuideLink('vol-methodology');
              }}
            >
              Vol. II Methodology
            </Link>
            page, browse the
            <Link href={`${REPOSITORY_URL}/tree/main/docs/vol2`} external>docs/vol2</Link>
            player hub, or view every upstream author and open-source dependency on the
            <Link
              href="/credits"
              onclick={(e) => {
                e.preventDefault();
                followGuideLink('vol-credits');
              }}
            >
              Credits &amp; Sources
            </Link>
            page.
          </p>
        </aside>
      </div>
    </div>
  </div>
</article>

<style>
  .matrix-controls {
    display: none;
  }
  @media (max-width: 880px) {
    .matrix-controls {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 3px;
      padding: 5px;
      background: var(--background);
    }
    .matrix-controls button {
      cursor: pointer;
      padding: 10px 2px;
      min-height: 42px;
      border: 0;
      border-radius: 6px;
      background: transparent;
      font: inherit;
      font-size: 12px;
      font-weight: 650;
      color: var(--muted-foreground);
    }
    .matrix-controls button[aria-pressed='true'] {
      background: var(--card);
      color: var(--foreground);
      box-shadow: inset 0 0 0 1px var(--border);
    }
    .feat-matrix tr > :first-child {
      width: 32%;
      white-space: normal;
      padding-inline: 10px;
    }
    .feat-matrix tr > :not(:first-child) {
      display: none;
    }
    .feat-matrix[data-layer='Base BB2'] tr > :nth-child(2),
    .feat-matrix[data-layer='Vol. I'] tr > :nth-child(3),
    .feat-matrix[data-layer='Vol. II'] tr > :nth-child(4),
    .feat-matrix[data-layer='New 3DS'] tr > :nth-child(5) {
      display: table-cell;
    }
  }

  .feat-book {
    display: grid;
    grid-template-columns: 204px minmax(0, 1fr);
    gap: 32px;
    align-items: start;
  }
  .feat-nav {
    position: sticky;
    top: calc(var(--topbar-h) + 16px);
    align-self: start;
    z-index: 5;
    min-width: 0;
  }
  .feat-rail {
    padding-right: 14px;
    border-right: 1px solid var(--border);
    max-height: calc(100dvh - var(--topbar-h) - 32px);
    overflow-y: auto;
    scrollbar-width: thin;
  }
  .feat-rail-group {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.625rem;
    letter-spacing: 0.14em;
    font-weight: 700;
    text-transform: uppercase;
    color: var(--muted-foreground);
    padding: 16px 8px 6px;
  }
  .feat-rail-group:first-child {
    padding-top: 2px;
  }
  .feat-rail-link {
    width: 100%;
    display: flex;
    align-items: center;
    gap: 8px;
    min-height: 34px;
    padding: 0 8px;
    border: 0;
    background: transparent;
    color: var(--muted-foreground);
    font: inherit;
    font-weight: 500;
    font-size: 0.8125rem;
    border-radius: 4px;
    text-align: left;
    cursor: pointer;
    transition:
      background-color 120ms ease,
      color 120ms ease;
  }
  .feat-rail-link > span:first-child {
    width: 14px;
    height: 14px;
    flex-shrink: 0;
    opacity: 0.78;
  }
  .feat-rail-lbl {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .feat-rail-link small {
    margin-left: auto;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.65625rem;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
  .feat-rail-link:hover {
    background: var(--surface-elevated);
    color: var(--foreground);
  }
  .feat-rail-link[aria-current] {
    background: var(--surface-elevated);
    color: var(--foreground);
    font-weight: 700;
    box-shadow: inset 2px 0 0 var(--primary);
  }
  .feat-rail-link[aria-current] > span:first-child,
  .feat-rail-link[aria-current] small {
    color: var(--milestone-fg);
    opacity: 1;
  }
  .feat-compact-nav {
    display: none;
  }
  .feat-chapters {
    counter-reset: feat-chapter;
  }
  .feat-chapter {
    counter-increment: feat-chapter;
    display: flex;
    flex-direction: column;
    gap: 20px;
    padding: 32px 0;
    border-top: 1px solid var(--border);
    scroll-margin-top: calc(var(--topbar-h) + 16px);
  }
  .feat-chapter:first-child {
    padding-top: 4px;
    border-top: 0;
  }
  .feat-chapter-head {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .feat-chapter-title {
    margin: 0;
    display: flex;
    align-items: center;
    gap: 10px;
    font-family: var(--font-display, 'Fraunces Variable', Georgia, serif);
    font-variation-settings:
      'opsz' 72,
      'wght' 760,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(1.3rem, 2.2vw, 1.7rem);
    font-weight: 760;
    line-height: 1.12;
    letter-spacing: -0.025em;
    color: var(--foreground);
    text-wrap: balance;
  }
  .feat-chapter-title::before {
    content: counter(feat-chapter, decimal-leading-zero);
    display: inline-grid;
    place-items: center;
    flex: none;
    min-width: 1.875rem;
    height: 1.625rem;
    padding: 0 6px;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.71875rem;
    font-weight: 800;
    line-height: 1;
    letter-spacing: 0.04em;
    font-variant-numeric: tabular-nums;
    border-radius: 4px;
    border: 1px solid color-mix(in oklch, var(--feat-accent, var(--primary)) 38%, var(--border));
    background: color-mix(in oklch, var(--feat-accent, var(--primary)) 10%, var(--surface-elevated));
    color: var(--feat-accent, var(--milestone-fg));
  }
  .feat-visual-card {
    transition: border-color 140ms ease;
  }
  .feat-visual-card:hover {
    border-color: color-mix(in oklch, var(--feat-accent, var(--primary)) 45%, var(--border));
  }
  .feat-filter-pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    height: 28px;
    padding: 0 10px;
    border-radius: 5px;
    border: 1px solid var(--border);
    background: var(--card);
    color: var(--muted-foreground);
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
    transition:
      background-color 120ms ease,
      color 120ms ease,
      border-color 120ms ease;
  }
  .feat-filter-pill:hover {
    background: var(--surface-elevated);
    color: var(--foreground);
  }
  .feat-filter-pill.is-active {
    background: color-mix(in oklch, var(--info-fg) 14%, var(--surface-elevated));
    border-color: color-mix(in oklch, var(--info-fg) 55%, var(--border));
    color: var(--foreground);
  }
  @media (max-width: 1179px) {
    .feat-book {
      grid-template-columns: minmax(0, 1fr);
      gap: 0;
    }
    .feat-nav {
      top: var(--topbar-h);
      background: var(--background);
      border-bottom: 1px solid var(--border);
      margin: 0 -14px 12px;
      padding: 0 14px;
    }
    .feat-rail {
      display: none;
    }
    .feat-compact-nav {
      display: flex;
      align-items: center;
      height: 44px;
      gap: 8px;
    }
    .feat-compact-nav select {
      border: 0;
      min-width: 0;
      flex: 1;
      background: var(--background);
      color: var(--foreground);
      font: inherit;
      font-weight: 700;
      font-size: 0.875rem;
    }
  }
</style>
