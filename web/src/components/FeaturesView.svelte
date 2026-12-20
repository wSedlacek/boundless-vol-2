<script lang="ts">
  import DirectoryHeader from './DirectoryHeader.svelte';
  import { scrollBehavior } from '$lib/guide-motion';
  import { Button } from '$lib/components/ui/button';
  import { Link } from '$lib/components/ui-extras/link/index.js';
  import { onMount } from 'svelte';
  import { FEATURE_GROUPS, FEATURES_BASE_NOTE, FEATURES_START_NOTE } from '../lib/features-data';
  import { getLang } from '../lib/i18n';

  const lang = $derived(getLang());
  let activeAnchor = $state<string>('features-enhanced');
  let railEl = $state<HTMLElement | null>(null);

  const w = () => window as any;

  const JUMP_ITEMS = FEATURE_GROUPS.map((g) => ({
    anchor: g.anchor,
    label: g.shortTitle,
    iconId: g.iconId,
    count: g.entries.length,
  }));

  const enhancedCount = FEATURE_GROUPS.find((g) => g.id === 'enhanced')?.entries.length ?? 0;
  const reduxCount = FEATURE_GROUPS.find((g) => g.id === 'redux')?.entries.length ?? 0;
  const n3dsCount = FEATURE_GROUPS.find((g) => g.id === '3ds')?.entries.length ?? 0;
  const totalFeatures = enhancedCount + reduxCount + n3dsCount;

  function trailingSpanClass(total: number, index: number): string {
    if (index !== total - 1) {
      return '';
    }
    const classes: Array<string> = [];
    if (total % 2 === 1) {
      classes.push('md:col-span-2');
    } else {
      classes.push('md:col-span-1');
    }
    if (total % 3 === 1) {
      classes.push('lg:col-span-3');
    } else if (total % 3 === 2) {
      classes.push('lg:col-span-2');
    } else {
      classes.push('lg:col-span-1');
    }
    return classes.join(' ');
  }

  function jumpToGroup(anchor: string) {
    activeAnchor = anchor;
    const el = document.getElementById(anchor);

    if (!el) {
      return;
    }

    if (typeof w().scrollToAnchor === 'function') {
      w().scrollToAnchor(anchor, { behavior: scrollBehavior(), centerIfSmall: false, updateHash: false });
    } else {
      el.scrollIntoView({ behavior: scrollBehavior(), block: 'start' });
    }
  }

  function followGuideLink(href: string) {
    const id = href.replace(/^#/, '');

    if (typeof w().jumpToGuideAnchor === 'function') {
      w().jumpToGuideAnchor(id);
    } else if (typeof w().setGuideView === 'function') {
      if (id === 'view-guide' || id === 'top') {
        w().setGuideView('guide', 'top');
      } else if (id === 'vol-patcher' || id === 'view-patcher') {
        w().setGuideView('patcher');
      } else if (id === 'vol-credits' || id === 'view-credits' || id.startsWith('credits-')) {
        w().setGuideView('credits', id.startsWith('credits-') ? id : '');
      } else if (id === 'vol-features' || id === 'view-features' || id.startsWith('features-')) {
        w().setGuideView('features', id.startsWith('features-') ? id : '');
      } else if (id === 'vol-sync' || id === 'vol-profile' || id.startsWith('tool-')) {
        w().setGuideView('profile', id);
      } else if (id === 'vol-ref' || id === 'controls-options' || id === 'trainers-school' || id.startsWith('app-')) {
        w().setGuideView('ref', id === 'vol-ref' ? '' : id);
      } else {
        w().setGuideView('guide', id);
      }
    }
  }

  $effect(() => {
    const anchor = activeAnchor;

    if (!railEl) {
      return;
    }

    const pill = railEl.querySelector<HTMLElement>(`[data-jump="${anchor}"]`);

    if (!pill || railEl.scrollWidth <= railEl.clientWidth) {
      return;
    }

    const target = pill.offsetLeft - (railEl.clientWidth - pill.offsetWidth) / 2;
    railEl.scrollTo({ left: Math.max(0, target), behavior: scrollBehavior() });
  });

  onMount(() => {
    const targets: Array<HTMLElement> = [];
    for (const item of JUMP_ITEMS) {
      const targetEl = document.getElementById(item.anchor);
      if (targetEl) {
        targets.push(targetEl);
      }
    }
    const visible = new Map<string, number>();

    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) {
            visible.set(e.target.id, e.boundingClientRect.top);
          } else {
            visible.delete(e.target.id);
          }
        }

        let best = '';
        let bestTop = Infinity;

        for (const [id, top] of visible) {
          if (top < bestTop) {
            bestTop = top;
            best = id;
          }
        }

        if (best) {
          activeAnchor = best;
        }
      },
      { rootMargin: '-140px 0px -55% 0px', threshold: 0 },
    );

    targets.forEach((el) => io.observe(el));

    return () => {
      io.disconnect();
    };
  });
</script>

<section
  id="vol-features"
  class="feat-wrap w-full max-w-[1120px] mx-auto pt-5 pb-7 px-5 max-[720px]:pt-4 max-[720px]:pb-5 max-[720px]:px-3 max-[720px]:gap-4 flex flex-col gap-4 box-border"
  aria-label="Boundless Black 2 Redux Features"
  data-lang={lang}
>
  <DirectoryHeader page="features">
    <p
      class="feat-meta mt-0.5 mb-0 flex flex-wrap items-center gap-y-0.5 gap-x-2 font-mono text-[11px] font-semibold text-muted-foreground tabular-nums"
    >
      <span>{enhancedCount} Enhanced</span>
      <span class="feat-meta-dot" aria-hidden="true">·</span>
      <span>{reduxCount} Redux</span>
      <span class="feat-meta-dot" aria-hidden="true">·</span>
      <span>{n3dsCount} New 3DS</span>
      <span class="feat-meta-dot" aria-hidden="true">·</span>
      <span>{totalFeatures} feature cards</span>
    </p>
  </DirectoryHeader>

  <article
    id="features-base"
    class="feat-base-card rounded-[8px] border border-border border-l-[3px] border-l-[var(--milestone-border)] bg-[var(--card)] overflow-hidden shadow-none"
    aria-labelledby="feat-base-heading"
  >
    <header
      class="feat-note-head flex items-start justify-between gap-3 flex-wrap border-b border-border bg-[var(--background)]/60 px-5 py-3.5"
    >
      <div class="flex items-start gap-2.5 min-w-0">
        <span
          aria-hidden="true"
          class="feat-base-icon icon-[lucide--layers] size-4 shrink-0 mt-1 text-[var(--milestone-fg)]"
        ></span>
        <div class="min-w-0">
          <div
            class="feat-base-kicker font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-[var(--milestone-fg)]"
          >
            {FEATURES_BASE_NOTE.kicker}
          </div>
          <h2
            id="feat-base-heading"
            class="feat-base-title m-0 mt-0.5 font-display text-base font-extrabold tracking-tight text-foreground text-balance"
          >
            {FEATURES_BASE_NOTE.headline}
          </h2>
        </div>
      </div>

      <Button
        variant="outline"
        size="sm"
        class="feat-base-link no-underline"
        href={FEATURES_BASE_NOTE.href}
        target="_blank"
        rel="noopener noreferrer"
      >
        <span aria-hidden="true" class="icon-[lucide--external-link] size-3.5 shrink-0 text-muted-foreground"></span>
        <span>{FEATURES_BASE_NOTE.linkLabel}</span>
      </Button>
    </header>

    <div class="px-5 py-4 flex flex-col gap-3.5">
      <p class="feat-base-body m-0 text-[13px] leading-relaxed text-[var(--body-ink)] max-w-[72ch] text-pretty">
        {FEATURES_BASE_NOTE.summary}
      </p>

      <ol
        class="feat-base-stack m-0 p-0 list-none grid grid-cols-2 sm:grid-cols-4 gap-px bg-[var(--border)] border border-border rounded-[6px] overflow-hidden"
        aria-label={FEATURES_BASE_NOTE.stackAria}
      >
        {#each FEATURES_BASE_NOTE.stack as step, i (step.name)}
          <li class="feat-base-step flex flex-col gap-0.5 bg-[var(--card)] px-3 py-2.5 min-w-0">
            <span class="font-mono text-[10px] font-bold tracking-[0.1em] uppercase text-muted-foreground tabular-nums">
              {String(i + 1).padStart(2, '0')}
            </span>
            <span class="feat-base-step-name text-[12.5px] font-bold text-foreground tracking-tight">
              {step.name}
            </span>
            <span class="feat-base-step-hint text-[11px] text-muted-foreground leading-snug">
              {step.hint}
            </span>
          </li>
        {/each}
      </ol>
    </div>
  </article>

  <nav class="feat-jump min-w-0 border-b border-border" aria-label="Features Sections">
    <div
      class="feat-jump-rail flex gap-1 overflow-x-auto overscroll-x-contain [scrollbar-width:none] min-[900px]:gap-2"
      bind:this={railEl}
    >
      {#each JUMP_ITEMS as item (item.anchor)}
        <Button
          variant="section"
          class="aria-[current=location]:text-foreground"
          aria-current={activeAnchor === item.anchor ? 'location' : undefined}
          data-jump={item.anchor}
          onclick={() => jumpToGroup(item.anchor)}
        >
          <svg class="ui-ic" aria-hidden="true"><use href={`#ic-${item.iconId}`} /></svg>
          <span>{item.label}</span>
          {#if item.count}
            <span class="font-mono text-[11px] font-semibold tabular-nums">{item.count}</span>
          {/if}
        </Button>
      {/each}
    </div>
  </nav>

  <article
    id="features-start"
    class="feat-note-card rounded-[8px] border border-border border-l-[3px] border-l-[var(--info-border)] bg-[var(--card)] overflow-hidden shadow-none"
    aria-labelledby="feat-start-heading"
  >
    <header
      class="feat-note-head flex items-start gap-2.5 border-b border-border bg-[var(--background)]/60 px-5 py-3.5"
    >
      <span aria-hidden="true" class="feat-note-icon icon-[lucide--triangle-alert] size-4 shrink-0 mt-1 text-info"
      ></span>
      <div class="min-w-0">
        <div class="feat-note-kicker font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-info">
          Before You Patch
        </div>
        <h2
          id="feat-start-heading"
          class="feat-note-title m-0 mt-0.5 font-display text-base font-extrabold tracking-tight text-foreground text-balance"
        >
          {FEATURES_START_NOTE.headline}
        </h2>
      </div>
    </header>

    <div class="feat-note-body px-5 py-4 flex flex-col gap-2 text-[13px] leading-relaxed text-muted-foreground">
      <p class="feat-note-lead m-0 font-semibold text-foreground max-w-[72ch] text-pretty">
        {FEATURES_START_NOTE.summary}
      </p>
      <p class="m-0 max-w-[72ch] text-pretty">{FEATURES_START_NOTE.layers}</p>
    </div>

    <div
      class="feat-project-bar flex items-center justify-between gap-y-2 gap-x-4 flex-wrap border-t border-border bg-[var(--background)]/45 px-5 py-2.5"
    >
      <div class="feat-maintainer flex items-baseline gap-2 flex-wrap text-xs">
        <span class="feat-meta-lbl font-mono text-[10px] font-bold tracking-[0.1em] uppercase text-muted-foreground">
          Deep dives
        </span>
        <strong class="font-semibold text-foreground">Controls · Difficulty · Reference appendices</strong>
      </div>
      <div class="feat-repo-links flex flex-wrap items-center gap-2">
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
          <span aria-hidden="true" class="icon-[lucide--chevron-right] size-3.5 shrink-0 text-muted-foreground"></span>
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
          <span>3DS Patcher</span>
          <span aria-hidden="true" class="icon-[lucide--chevron-right] size-3.5 shrink-0 text-muted-foreground"></span>
        </Button>
      </div>
    </div>
  </article>

  {#each FEATURE_GROUPS as group (group.id)}
    <section
      id={group.anchor}
      class={`feat-section tone-${group.tone} rounded-[8px] border border-border bg-[var(--card)] overflow-hidden shadow-none`}
      aria-labelledby={`feat-hdr-${group.id}`}
    >
      <header class="feat-sec-hdr flex items-start gap-3 border-b border-border bg-[var(--background)]/60 px-5 py-3.5">
        <span class="feat-sec-icon size-4 shrink-0 mt-1 inline-flex items-center justify-center" aria-hidden="true">
          <svg class="ui-ic size-4" aria-hidden="true"><use href={`#ic-${group.iconId}`} /></svg>
        </span>
        <div class="feat-sec-copy min-w-0 flex-1">
          <div class="flex items-center justify-between gap-2 flex-wrap">
            <div class="feat-sec-kicker font-mono text-[10px] font-bold tracking-[0.12em] uppercase">
              {group.kicker}
            </div>
            <span
              class="font-mono text-[10px] font-semibold uppercase tracking-[0.08em] text-muted-foreground tabular-nums"
            >
              {group.entries.length} features
            </span>
          </div>
          <h2
            id={`feat-hdr-${group.id}`}
            class="feat-sec-title m-0 mt-0.5 mb-1 font-display text-lg font-extrabold text-foreground tracking-tight text-balance"
          >
            {group.title}
          </h2>
          <p class="feat-sec-intro m-0 text-xs leading-relaxed text-muted-foreground max-w-[72ch] text-pretty">
            {group.intro}
          </p>
        </div>
      </header>

      <div class="feat-grid grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-px bg-[var(--border)]">
        {#each group.entries as entry, idx (entry.id)}
          <article
            class={`feat-card flex flex-col gap-2 bg-[var(--card)] p-4 min-w-0 rounded-none border-0 shadow-none ${trailingSpanClass(group.entries.length, idx)}`}
            data-feature-id={entry.id}
          >
            <header class="feat-card-hd flex items-start justify-between gap-2 min-w-0">
              <h3
                class="feat-card-name m-0 text-[14px] font-bold text-foreground leading-snug tracking-tight text-balance"
              >
                {entry.name}
              </h3>
              {#if entry.badge}
                <span
                  class="feat-card-where inline-flex items-center h-5 px-1.5 rounded-[4px] font-mono text-[10px] font-semibold tracking-[0.06em] uppercase text-muted-foreground bg-[var(--surface-elevated)] border border-border whitespace-nowrap shrink-0 tabular-nums"
                >
                  {entry.badge}
                </span>
              {/if}
            </header>

            <p class="feat-card-lead m-0 text-[12.5px] font-semibold leading-snug text-pretty">
              {entry.blurb}
            </p>
            <p class="feat-card-desc m-0 text-xs leading-relaxed text-muted-foreground text-pretty">
              {entry.details}
            </p>

            {#if entry.highlights && entry.highlights.length > 0}
              <dl
                class="feat-roster m-0 mt-1 grid grid-cols-1 sm:grid-cols-3 gap-px bg-[var(--border)] border border-border rounded-[4px] overflow-hidden"
              >
                {#each entry.highlights as row (row.label)}
                  <div class="feat-roster-row flex flex-col gap-0.5 bg-[var(--background)] px-2.5 py-2 min-w-0">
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

            {#if (entry.tags && entry.tags.length > 0) || entry.guideHref}
              <footer
                class="feat-card-foot flex flex-wrap items-center justify-between gap-2 mt-auto pt-2.5 border-t border-border/75"
              >
                {#if entry.tags && entry.tags.length > 0}
                  <div class="feat-tags flex flex-wrap gap-1.5 min-w-0 flex-auto">
                    {#each entry.tags as tag (tag)}
                      <span
                        class="feat-tag inline-flex items-center h-5 px-1.5 rounded-[4px] bg-[var(--surface-elevated)] border border-border text-muted-foreground font-mono text-[10px] font-medium whitespace-nowrap"
                      >
                        {tag}
                      </span>
                    {/each}
                  </div>
                {/if}
                {#if entry.guideHref}
                  <Button
                    variant="outline"
                    size="sm"
                    class="ml-auto no-underline"
                    href={`#${entry.guideHref.replace(/^#/, '')}`}
                    onclick={(e) => {
                      e.preventDefault();
                      followGuideLink(entry.guideHref!);
                    }}
                  >
                    <span>{entry.guideLabel || 'Open in guide'}</span>
                    <span
                      aria-hidden="true"
                      class="icon-[lucide--chevron-right] size-3.5 shrink-0 text-muted-foreground"
                    ></span>
                  </Button>
                {/if}
              </footer>
            {/if}
          </article>
        {/each}
      </div>
    </section>
  {/each}

  <aside
    class="feat-closing-note rounded-[8px] border border-border bg-[var(--card)] px-5 py-3.5 text-xs leading-relaxed text-muted-foreground"
    aria-label="Further reading"
  >
    <p class="m-0">
      <strong class="font-semibold text-foreground">Want the full tables?</strong>
      Species, moves, wild rates, mart inventories, and boss ladders live in the Reference appendices and the
      <Link href="https://github.com/wSedlacek/bw2-boundless/tree/main/docs/redux" external>docs/redux</Link>
      player hub. Credits for every upstream patch are on the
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
</section>
