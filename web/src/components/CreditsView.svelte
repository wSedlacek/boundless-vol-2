<script lang="ts">
  import { scrollBehavior } from '$lib/guide-motion';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Card } from '$lib/components/ui/card';
  import { onMount } from 'svelte';
  import { CREDIT_GROUPS, FAN_PROJECT_NOTICE } from '../lib/credits-data';
  import { getLang, onLangChange, t } from '../lib/i18n';
  import type { GuideLang } from '../lib/i18n';

  let lang = $state<GuideLang>(getLang());
  let activeAnchor = $state<string>('credits-legal');
  let railEl = $state<HTMLElement | null>(null);

  const w = () => window as any;

  const sectionIcons: Record<string, string> = {
    shield: 'icon-[lucide--shield-check]',
    install: 'icon-[lucide--download]',
    ribbon: 'icon-[lucide--award]',
    gamepad: 'icon-[lucide--gamepad-2]',
    book: 'icon-[lucide--book-open]',
    gear: 'icon-[lucide--wrench]',
    sparkle: 'icon-[lucide--sparkles]',
  };

  const JUMP_ITEMS = [
    { anchor: 'credits-legal', label: 'Notice', iconId: 'shield', count: 0 },
    ...CREDIT_GROUPS.map((g) => ({ anchor: g.anchor, label: g.shortTitle, iconId: g.iconId, count: g.entries.length })),
  ];

  const totalCredits = CREDIT_GROUPS.reduce((sum, g) => sum + g.entries.length, 0);
  const patchCount = CREDIT_GROUPS.find((g) => g.id === 'patches')?.entries.length ?? 0;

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

  function fadeOverflow(rail: HTMLElement) {
    const update = () => {
      rail.style.setProperty('--fade-start', rail.scrollLeft > 1 ? '24px' : '0px');
      rail.style.setProperty('--fade-end', rail.scrollWidth - rail.clientWidth - rail.scrollLeft > 1 ? '24px' : '0px');
    };
    const observer = new ResizeObserver(update);
    observer.observe(rail);
    for (const item of rail.children) observer.observe(item);
    rail.addEventListener('scroll', update, { passive: true });
    return () => {
      observer.disconnect();
      rail.removeEventListener('scroll', update);
    };
  }

  // Keep the selected section in view on narrow screens.
  $effect(() => {
    const anchor = activeAnchor;

    if (!railEl) {
      return;
    }

    const link = railEl.querySelector<HTMLElement>(`[data-jump="${anchor}"]`);

    if (!link || railEl.scrollWidth <= railEl.clientWidth) {
      return;
    }

    const target = link.offsetLeft - (railEl.clientWidth - link.offsetWidth) / 2;
    railEl.scrollTo({ left: Math.max(0, target), behavior: scrollBehavior() });
  });

  onMount(() => {
    lang = getLang();

    const offLang = onLangChange((next) => {
      lang = next;
    });

    // Highlight whichever section currently sits just below the fixed header.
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
      offLang();
      io.disconnect();
    };
  });
</script>

<section
  id="vol-credits"
  class="cred-wrap w-full max-w-[1120px] [margin:14px_auto_28px] py-0 px-5.5 flex flex-col gap-4.5 box-border"
  aria-label="Credits, Patch Sources and Attributions"
  data-lang={lang}
>
  <header class="cred-top-hdr flex flex-col gap-1.5 [padding:6px_2px_0] max-w-[760px]">
    <div class="cred-kicker" data-no-translate>
      {lang ? t('credits.kicker') : 'Boundless Black 2 Redux · Open Attribution'}
    </div>
    <h1
      class="cred-title m-0 text-[26px] leading-[1.15] font-black text-foreground tracking-[-0.02em]"
      data-no-translate
    >
      {lang ? t('credits.title') : 'Credits, Patch Sources & Attributions'}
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
    <p
      class="cred-meta [margin:2px_0_0] flex flex-wrap items-center gap-y-0.5 gap-x-2 text-[11.5px] font-bold text-slate-500 tabular-nums"
    >
      <span>{patchCount} upstream patches</span>
      <span class="cred-meta-dot" aria-hidden="true">·</span>
      <span>DS + New 3DS builds</span>
      <span class="cred-meta-dot" aria-hidden="true">·</span>
      <span>{totalCredits} credits</span>
    </p>
  </header>

  <nav class="cred-jump min-w-0 border-b border-border" aria-label="Credits Sections">
    <div
      class="cred-jump-rail relative flex gap-1 overflow-x-auto overscroll-x-contain scroll-px-6 [scrollbar-width:none] [mask-image:linear-gradient(to_right,transparent,black_var(--fade-start,0px),black_calc(100%_-_var(--fade-end,0px)),transparent)] min-[900px]:gap-2"
      bind:this={railEl}
      {@attach fadeOverflow}
    >
      {#each JUMP_ITEMS as item (item.anchor)}
        <Button
          variant="ghost"
          class="group/section relative h-11 gap-1.5 rounded-none border-0 bg-transparent px-2 text-[12.5px] font-semibold text-muted-foreground transition-colors hover:bg-transparent hover:text-foreground focus-visible:ring-0 aria-[current=location]:text-amber-800 dark:hover:bg-transparent dark:aria-[current=location]:text-amber-300 min-[960px]:gap-2 min-[960px]:px-3 min-[960px]:text-[13px] after:absolute after:inset-x-1 after:bottom-0 after:h-0.5 after:rounded-full after:bg-amber-500 after:opacity-0 after:transition-opacity aria-[current=location]:after:opacity-100 dark:after:bg-amber-400 motion-reduce:after:transition-none"
          aria-current={activeAnchor === item.anchor ? 'location' : undefined}
          data-jump={item.anchor}
          onclick={() => jumpToGroup(item.anchor)}
        >
          <span class={['size-4 shrink-0', sectionIcons[item.iconId]]} aria-hidden="true"></span>
          <span>{item.label}</span>
          {#if item.count}
            <Badge
              variant="secondary"
              class="h-4.5 min-w-4.5 justify-center rounded-full border-0 bg-foreground/[0.07] px-1 py-0 text-[10.5px] font-semibold text-muted-foreground tabular-nums transition-colors group-aria-[current=location]/section:bg-amber-500/15 group-aria-[current=location]/section:text-amber-800 dark:group-aria-[current=location]/section:text-amber-300"
            >
              {item.count}
            </Badge>
          {/if}
        </Button>
      {/each}
    </div>
  </nav>

  <!-- Prominent Fan Project & Legal Disclaimer Card -->
  <Card
    role="article"
    id="credits-legal"
    class="cred-legal-card relative rounded-[14px] py-4.5 px-5 [background:linear-gradient(135deg,_#fffbeb_0%,_#ffffff_55%,_#f8fafc_100%)] [border:1px_solid_rgba(217,_119,_6,_0.42)] [box-shadow:0_4px_16px_rgba(180,_83,_9,_0.07)] flex flex-col gap-3"
    aria-labelledby="cred-legal-heading"
  >
    <div class="cred-legal-head">
      <span
        class="cred-legal-icon w-9.5 h-9.5 rounded-[10px] shrink-0 inline-flex items-center justify-center bg-amber-100 [border:1px_solid_rgba(217,_119,_6,_0.4)] text-amber-700"
        aria-hidden="true"
      >
        <span aria-hidden="true" class="ui-ic icon-[lucide--shield]"></span>
      </span>
      <div>
        <div class="cred-legal-kicker text-[10px] font-black tracking-[0.09em] uppercase text-amber-700">
          Legal &amp; Non-Affiliation Notice
        </div>
        <h2 id="cred-legal-heading" class="cred-legal-title">{FAN_PROJECT_NOTICE.headline}</h2>
      </div>
    </div>

    <div class="cred-legal-body flex flex-col gap-2 text-[12.8px] leading-[1.56] text-slate-700">
      <p class="cred-legal-lead font-semibold text-slate-900">{FAN_PROJECT_NOTICE.summary}</p>
      <p>{FAN_PROJECT_NOTICE.trademarks}</p>
      <p>{FAN_PROJECT_NOTICE.noRoms}</p>
    </div>

    <div class="cred-project-bar">
      <div class="cred-maintainer flex flex-col gap-0.5 text-[12.5px] text-slate-900">
        <span class="cred-meta-lbl">Redux &amp; Companion Maintainer</span>
        <strong>{FAN_PROJECT_NOTICE.maintainer}</strong>
      </div>
      <div class="cred-repo-links flex flex-wrap gap-2">
        {#each FAN_PROJECT_NOTICE.repos as repo (repo.url)}
          <Button
            variant="outline"
            size="auto"
            class="cred-ext-btn"
            href={repo.url}
            target="_blank"
            rel="noopener noreferrer"
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--link]"></span>
            <span>{repo.label}</span>
          </Button>
        {/each}
      </div>
    </div>
  </Card>

  <!-- Structured Attribution Groups -->
  {#each CREDIT_GROUPS as group (group.id)}
    <section id={group.anchor} class={`cred-section tone-${group.tone}`} aria-labelledby={`hdr-${group.id}`}>
      <header class="cred-sec-hdr flex items-start gap-3 pb-3 [border-bottom:1px_solid_var(--line)]">
        <span class="cred-sec-icon" aria-hidden="true">
          <svg class="ui-ic"><use href={`#ic-${group.iconId}`} /></svg>
        </span>
        <div class="cred-sec-copy min-w-0 flex-1">
          <div class="cred-sec-kicker">{group.kicker}</div>
          <h2
            id={`hdr-${group.id}`}
            class="cred-sec-title [margin:2px_0_4px] text-[17.5px] font-black text-foreground tracking-[-0.015em] text-balance"
          >
            {group.title}
          </h2>
          <p class="cred-sec-intro">{group.intro}</p>
        </div>
      </header>

      <div class="cred-grid flex flex-col gap-3.5">
        {#each group.entries as entry (entry.id)}
          <Card role="article" class={['cred-card', { 'is-wide': entry.wide }]} data-credit-id={entry.id}>
            <div class="cred-card-top">
              <div class="cred-card-titles min-w-0 flex-auto">
                <h3 class="cred-card-name">{entry.name}</h3>
                <div class="cred-card-author mt-[3px] text-[12.5px] text-slate-500 leading-[1.4] text-balance">
                  by <strong>{entry.author}</strong>
                </div>
              </div>
              {#if entry.version || entry.license}
                <div class="cred-card-badges">
                  {#if entry.version}
                    <Badge variant="outline" class="cred-pill is-ver">{entry.version}</Badge>
                  {/if}
                  {#if entry.license}
                    <Badge variant="outline" class="cred-pill is-lic">{entry.license}</Badge>
                  {/if}
                </div>
              {/if}
            </div>

            <div
              class="cred-card-role mt-2.5 text-[12px] font-bold tracking-[0.01em] text-amber-700 leading-[1.4] text-balance"
            >
              {entry.role}
            </div>
            <p class="cred-card-desc [margin:8px_0_0] text-[13px] leading-[1.62] text-slate-600 text-pretty">
              {entry.details}
            </p>

            {#if entry.roster && entry.roster.length > 0}
              <dl class="cred-roster">
                {#each entry.roster as row (row.label)}
                  <div class="cred-roster-row flex flex-col gap-[3px]">
                    <dt>{row.label}</dt>
                    <dd>{row.names}</dd>
                  </div>
                {/each}
              </dl>
            {/if}

            {#if (entry.tags && entry.tags.length > 0) || entry.url || entry.secondaryUrl}
              <footer class="cred-card-foot">
                {#if entry.tags && entry.tags.length > 0}
                  <div class="cred-tags flex flex-wrap gap-1.5">
                    {#each entry.tags as tag (tag)}
                      <span class="cred-tag">{tag}</span>
                    {/each}
                  </div>
                {/if}
                {#if entry.url || entry.secondaryUrl}
                  <div class="cred-links flex flex-wrap gap-2">
                    {#if entry.url}
                      <a class="cred-link" href={entry.url} target="_blank" rel="noopener noreferrer">
                        <span>{entry.urlLabel || 'Source'}</span>
                        <span aria-hidden="true">↗</span>
                      </a>
                    {/if}
                    {#if entry.secondaryUrl}
                      <a class="cred-link" href={entry.secondaryUrl} target="_blank" rel="noopener noreferrer">
                        <span>{entry.secondaryUrlLabel || 'More'}</span>
                        <span aria-hidden="true">↗</span>
                      </a>
                    {/if}
                  </div>
                {/if}
              </footer>
            {/if}
          </Card>
        {/each}
      </div>
    </section>
  {/each}

  <!-- Closing Note -->
  <aside
    class="cred-closing-note py-[13px] px-4 rounded-[12px] bg-slate-50 [border:1px_solid_#cbd5e1] text-[12.2px] leading-[1.55] text-slate-600"
    aria-label="Corrections and Attribution Policy"
  >
    <p>
      <strong>Missing an attribution or notice?</strong> Boundless Black 2 Redux strives to credit every upstream
      creator, patch author, reverse engineer, and open-source dependency accurately. If your work is referenced or
      depended on and needs an updated credit or link, please open an issue or pull request on
      <a href="https://github.com/wSedlacek/bw2-boundless" target="_blank" rel="noopener noreferrer">
        wSedlacek/bw2-boundless
      </a>.
    </p>
  </aside>
</section>
