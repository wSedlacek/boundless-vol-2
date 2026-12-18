<script lang="ts">
  import DirectoryHeader from './DirectoryHeader.svelte';
  import { scrollBehavior } from '$lib/guide-motion';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Card } from '$lib/components/ui/card';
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

  function jumpToGroup(anchor: string) {
    activeAnchor = anchor;
    const el = document.querySelector(`#${anchor}`);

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
    const targets = JUMP_ITEMS.map((it) => document.getElementById(it.anchor)).filter(Boolean) as Array<HTMLElement>;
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
  class="feat-wrap w-full max-w-[1120px] mx-auto pt-5 pb-7 px-5.5 max-[720px]:pt-4 max-[720px]:pb-5 max-[720px]:px-3 max-[720px]:gap-3.5 flex flex-col gap-4.5 box-border"
  aria-label="Boundless Black 2 Redux Features"
  data-lang={lang}
>
  <DirectoryHeader page="features">
    <p
      class="feat-meta [margin:2px_0_0] flex flex-wrap items-center gap-y-0.5 gap-x-2 text-[11.5px] font-bold text-slate-500 tabular-nums"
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

  <Card
    role="article"
    id="features-base"
    class="feat-base-card relative rounded-[14px] py-4.5 px-5 flex flex-col gap-3.5"
    aria-labelledby="feat-base-heading"
  >
    <div class="feat-note-head">
      <span
        class="feat-base-icon w-9.5 h-9.5 rounded-[10px] shrink-0 inline-flex items-center justify-center"
        aria-hidden="true"
      >
        <span aria-hidden="true" class="ui-ic icon-[lucide--layers]"></span>
      </span>
      <div>
        <div class="feat-base-kicker text-[10px] font-black tracking-[0.09em] uppercase">
          {FEATURES_BASE_NOTE.kicker}
        </div>
        <h2 id="feat-base-heading" class="feat-base-title">{FEATURES_BASE_NOTE.headline}</h2>
      </div>
    </div>

    <p class="feat-base-body m-0 text-[12.8px] leading-[1.56]">{FEATURES_BASE_NOTE.summary}</p>

    <ol class="feat-base-stack" aria-label={FEATURES_BASE_NOTE.stackAria}>
      {#each FEATURES_BASE_NOTE.stack as step (step.name)}
        <li class="feat-base-step">
          <span class="feat-base-step-name">{step.name}</span>
          <span class="feat-base-step-hint">{step.hint}</span>
        </li>
      {/each}
    </ol>

    <div class="feat-base-bar">
      <Button
        variant="outline"
        size="auto"
        class="feat-base-link"
        href={FEATURES_BASE_NOTE.href}
        target="_blank"
        rel="noopener noreferrer"
      >
        <span aria-hidden="true" class="ui-ic icon-[lucide--external-link]"></span>
        <span>{FEATURES_BASE_NOTE.linkLabel}</span>
      </Button>
    </div>
  </Card>

  <nav class="feat-jump min-w-0 border-b border-border" aria-label="Features Sections">
    <div
      class="feat-jump-rail flex gap-1 overflow-x-auto overscroll-x-contain [scrollbar-width:none] min-[900px]:gap-2"
      bind:this={railEl}
    >
      {#each JUMP_ITEMS as item (item.anchor)}
        <Button
          variant="section"
          class="aria-[current=location]:text-sky-800 dark:aria-[current=location]:text-sky-300"
          aria-current={activeAnchor === item.anchor ? 'location' : undefined}
          data-jump={item.anchor}
          onclick={() => jumpToGroup(item.anchor)}
        >
          <svg class="ui-ic" aria-hidden="true"><use href={`#ic-${item.iconId}`} /></svg>
          <span>{item.label}</span>
          {#if item.count}
            <span class="text-[11px] font-medium tabular-nums opacity-85">{item.count}</span>
          {/if}
        </Button>
      {/each}
    </div>
  </nav>

  <Card
    role="article"
    id="features-start"
    class="feat-note-card relative rounded-[14px] py-4.5 px-5 [background:linear-gradient(135deg,_#f0f9ff_0%,_#ffffff_55%,_#f8fafc_100%)] [border:1px_solid_rgba(2,_132,_199,_0.42)] [box-shadow:0_4px_16px_rgba(3,_105,_161,_0.07)] flex flex-col gap-3"
    aria-labelledby="feat-start-heading"
  >
    <div class="feat-note-head">
      <span
        class="feat-note-icon w-9.5 h-9.5 rounded-[10px] shrink-0 inline-flex items-center justify-center bg-sky-100 [border:1px_solid_rgba(2,_132,_199,_0.4)] text-sky-700"
        aria-hidden="true"
      >
        <span aria-hidden="true" class="ui-ic icon-[lucide--triangle-alert]"></span>
      </span>
      <div>
        <div class="feat-note-kicker text-[10px] font-black tracking-[0.09em] uppercase text-sky-700">
          Before You Patch
        </div>
        <h2 id="feat-start-heading" class="feat-note-title">{FEATURES_START_NOTE.headline}</h2>
      </div>
    </div>

    <div class="feat-note-body flex flex-col gap-2 text-[12.8px] leading-[1.56] text-slate-700">
      <p class="feat-note-lead font-semibold text-slate-900">{FEATURES_START_NOTE.summary}</p>
      <p>{FEATURES_START_NOTE.layers}</p>
    </div>

    <div class="feat-project-bar">
      <div class="feat-maintainer">
        <span class="feat-meta-lbl text-[10px] font-extrabold tracking-[0.08em] uppercase text-slate-500">
          Deep dives
        </span>
        <strong>Controls · Difficulty · Reference appendices</strong>
      </div>
      <div class="feat-repo-links flex flex-wrap items-center gap-y-3.5 gap-x-4.5">
        <Button variant="ghost" size="auto" class="feat-more" onclick={() => followGuideLink('controls-options')}>
          Controls &amp; Options
          <span aria-hidden="true">→</span>
        </Button>
        <Button variant="ghost" size="auto" class="feat-more" onclick={() => followGuideLink('vol-patcher')}>
          3DS Patcher
          <span aria-hidden="true">→</span>
        </Button>
      </div>
    </div>
  </Card>

  {#each FEATURE_GROUPS as group (group.id)}
    <section id={group.anchor} class={`feat-section tone-${group.tone}`} aria-labelledby={`feat-hdr-${group.id}`}>
      <header class="feat-sec-hdr flex items-start gap-3 pb-3 [border-bottom:1px_solid_var(--line)]">
        <span class="feat-sec-icon" aria-hidden="true">
          <svg class="ui-ic"><use href={`#ic-${group.iconId}`} /></svg>
        </span>
        <div class="feat-sec-copy min-w-0 flex-1">
          <div class="feat-sec-kicker">{group.kicker}</div>
          <h2
            id={`feat-hdr-${group.id}`}
            class="feat-sec-title [margin:2px_0_4px] text-[17.5px] font-black text-foreground tracking-[-0.015em] text-balance"
          >
            {group.title}
          </h2>
          <p class="feat-sec-intro">{group.intro}</p>
        </div>
      </header>

      <div class="feat-grid flex flex-col gap-3.5">
        {#each group.entries as entry (entry.id)}
          <Card role="article" class="feat-card" data-feature-id={entry.id}>
            <header class="feat-card-hd flex flex-wrap items-baseline gap-y-1.5 gap-x-2.5 min-w-0">
              <h3 class="feat-card-name">{entry.name}</h3>
              {#if entry.badge}
                <Badge
                  variant="outline"
                  class="feat-card-where inline-flex items-center h-5 py-0 px-[7px] rounded-[5px] text-[10px] font-extrabold tracking-[0.04em] uppercase text-slate-500 bg-[#eef2f7] [border:1px_solid_#e2e8f0] whitespace-nowrap"
                >
                  {entry.badge}
                </Badge>
              {/if}
            </header>

            <p class="feat-card-lead">{entry.blurb}</p>
            <p class="feat-card-desc [margin:6px_0_0] text-[13px] leading-[1.6] text-slate-600 text-pretty">
              {entry.details}
            </p>

            {#if entry.highlights && entry.highlights.length > 0}
              <dl class="feat-roster">
                {#each entry.highlights as row (row)}
                  <div class="feat-roster-row flex flex-col gap-[3px]">
                    <dt>{row.label}</dt>
                    <dd>{row.value}</dd>
                  </div>
                {/each}
              </dl>
            {/if}

            {#if (entry.tags && entry.tags.length > 0) || entry.guideHref}
              <footer
                class="feat-card-foot flex flex-wrap items-center justify-between gap-y-2 gap-x-3.5 mt-3 pt-3 [border-top:1px_solid_rgba(148,_163,_184,_0.28)]"
              >
                {#if entry.tags && entry.tags.length > 0}
                  <div class="feat-tags">
                    {#each entry.tags as tag (tag)}
                      <span
                        class="feat-tag inline-flex items-center h-5.5 py-0 px-2 rounded-[6px] bg-white [border:1px_solid_#e2e8f0] text-slate-500 text-[10.5px] font-bold whitespace-nowrap"
                      >
                        {tag}
                      </span>
                    {/each}
                  </div>
                {/if}
                {#if entry.guideHref}
                  <Button
                    variant="ghost"
                    size="auto"
                    class="feat-more"
                    onclick={() => followGuideLink(entry.guideHref!)}
                  >
                    {entry.guideLabel || 'Open in guide'}
                    <span aria-hidden="true">→</span>
                  </Button>
                {/if}
              </footer>
            {/if}
          </Card>
        {/each}
      </div>
    </section>
  {/each}

  <aside
    class="feat-closing-note py-[13px] px-4 rounded-[12px] bg-slate-50 [border:1px_solid_#cbd5e1] text-[12.2px] leading-[1.55] text-slate-600"
    aria-label="Further reading"
  >
    <p>
      <strong>Want the full tables?</strong>
      Species, moves, wild rates, mart inventories, and boss ladders live in the Reference appendices and the
      <a
        href="https://github.com/wSedlacek/bw2-boundless/tree/main/docs/redux"
        target="_blank"
        rel="noopener noreferrer"
      >
        docs/redux
      </a>
      player hub. Credits for every upstream patch are on the
      <Button variant="ghost" size="auto" class="feat-inline-link" onclick={() => followGuideLink('vol-credits')}>
        Credits &amp; Sources
      </Button>
      page.
    </p>
  </aside>
</section>
