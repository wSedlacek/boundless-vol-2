<script lang="ts">
  import DirectoryHeader from './DirectoryHeader.svelte';
  import { scrollBehavior } from '$lib/guide-motion';
  import { Button } from '$lib/components/ui/button';
  import { Link } from '$lib/components/ui-extras/link/index.js';
  import { onMount } from 'svelte';
  import { CREDIT_GROUPS, FAN_PROJECT_NOTICE } from '../lib/credits-data';
  import { getLang } from '../lib/i18n';

  const lang = $derived(getLang());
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

  function computeCardSpans(entries: ReadonlyArray<{ wide?: boolean }>): Array<boolean> {
    const spans = entries.map((e) => Boolean(e.wide));
    let col = 0;
    for (let i = 0; i < spans.length; i++) {
      if (spans[i]) {
        if (col === 1 && i > 0) {
          spans[i - 1] = true;
        }
        col = 0;
      } else {
        col = col === 0 ? 1 : 0;
      }
    }
    if (col === 1 && spans.length > 0) {
      spans[spans.length - 1] = true;
    }
    return spans;
  }

  const GROUP_SPANS = new Map(CREDIT_GROUPS.map((g) => [g.id, computeCardSpans(g.entries)]));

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

  function fadeOverflow(rail: HTMLElement) {
    const update = () => {
      rail.style.setProperty('--fade-start', rail.scrollLeft > 1 ? '24px' : '0px');
      rail.style.setProperty('--fade-end', rail.scrollWidth - rail.clientWidth - rail.scrollLeft > 1 ? '24px' : '0px');
    };
    const observer = new ResizeObserver(update);
    observer.observe(rail);
    for (const item of rail.children) {
      observer.observe(item);
    }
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
    // Highlight whichever section currently sits just below the fixed header.
    const targets = JUMP_ITEMS.flatMap((it) => {
      const el = document.getElementById(it.anchor);
      return el ? [el] : [];
    });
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
  id="vol-credits"
  class="cred-wrap w-full max-w-[1120px] [margin:14px_auto_28px] py-0 px-5 flex flex-col gap-4 box-border"
  aria-label="Credits, Patch Sources and Attributions"
  data-lang={lang}
>
  <DirectoryHeader page="credits">
    <p
      class="cred-meta mt-0.5 mb-0 flex flex-wrap items-center gap-y-0.5 gap-x-2 font-mono text-[11px] font-semibold text-muted-foreground tabular-nums"
    >
      <span>{patchCount} upstream patches</span>
      <span class="cred-meta-dot" aria-hidden="true">·</span>
      <span>DS + New 3DS builds</span>
      <span class="cred-meta-dot" aria-hidden="true">·</span>
      <span>{totalCredits} credits</span>
    </p>
  </DirectoryHeader>

  <nav class="cred-jump min-w-0 border-b border-border" aria-label="Credits Sections">
    <div
      class="cred-jump-rail relative flex gap-1 overflow-x-auto overscroll-x-contain scroll-px-6 [scrollbar-width:none] [mask-image:linear-gradient(to_right,transparent,black_var(--fade-start,0px),black_calc(100%_-_var(--fade-end,0px)),transparent)] min-[900px]:gap-2"
      bind:this={railEl}
      {@attach fadeOverflow}
    >
      {#each JUMP_ITEMS as item (item.anchor)}
        <Button
          variant="section"
          class="aria-[current=location]:text-foreground"
          aria-current={activeAnchor === item.anchor ? 'location' : undefined}
          data-jump={item.anchor}
          onclick={() => jumpToGroup(item.anchor)}
        >
          <span class={['size-4 shrink-0', sectionIcons[item.iconId]]} aria-hidden="true"></span>
          <span>{item.label}</span>
          {#if item.count}
            <span class="font-mono text-[11px] font-semibold tabular-nums">{item.count}</span>
          {/if}
        </Button>
      {/each}
    </div>
  </nav>

  <!-- Prominent Fan Project & Legal Disclaimer Plate -->
  <article
    id="credits-legal"
    class="cred-legal-card rounded-[8px] border border-border border-l-[3px] border-l-[var(--warning-border)] bg-[var(--card)] overflow-hidden shadow-none"
    aria-labelledby="cred-legal-heading"
  >
    <header
      class="cred-legal-head flex items-start gap-2.5 border-b border-border bg-[var(--background)]/60 px-5 py-3.5"
    >
      <span aria-hidden="true" class="cred-legal-icon icon-[lucide--shield] size-4 shrink-0 mt-1 text-warning"></span>
      <div class="min-w-0">
        <div class="cred-legal-kicker font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-warning">
          Legal &amp; Non-Affiliation Notice
        </div>
        <h2
          id="cred-legal-heading"
          class="cred-legal-title m-0 mt-0.5 font-display text-base font-extrabold tracking-tight text-foreground text-balance"
        >
          {FAN_PROJECT_NOTICE.headline}
        </h2>
      </div>
    </header>

    <div class="cred-legal-body px-5 py-4 flex flex-col gap-2 text-[13px] leading-relaxed text-muted-foreground">
      <p class="cred-legal-lead m-0 font-semibold text-foreground max-w-[72ch] text-pretty">
        {FAN_PROJECT_NOTICE.summary}
      </p>
      <p class="m-0 max-w-[72ch] text-pretty">{FAN_PROJECT_NOTICE.trademarks}</p>
      <p class="m-0 max-w-[72ch] text-pretty">{FAN_PROJECT_NOTICE.noRoms}</p>
    </div>

    <div
      class="cred-project-bar flex items-center justify-between gap-y-2.5 gap-x-4 flex-wrap border-t border-border bg-[var(--background)]/45 px-5 py-2.5"
    >
      <div class="cred-maintainer flex flex-col gap-0.5 text-xs text-foreground">
        <span class="cred-meta-lbl font-mono text-[10px] font-bold tracking-[0.1em] uppercase text-muted-foreground">
          Vol. II &amp; Companion Maintainer
        </span>
        <strong class="font-semibold text-foreground">{FAN_PROJECT_NOTICE.maintainer}</strong>
      </div>
      <div class="cred-repo-links flex flex-wrap gap-2">
        {#each FAN_PROJECT_NOTICE.repos as repo (repo.url)}
          <Button
            variant="outline"
            size="sm"
            class="no-underline"
            href={repo.url}
            target="_blank"
            rel="noopener noreferrer"
          >
            <span aria-hidden="true" class="icon-[lucide--external-link] size-3.5 shrink-0 text-muted-foreground"
            ></span>
            <span>{repo.label}</span>
          </Button>
        {/each}
      </div>
    </div>
  </article>

  <!-- Structured Attribution Groups -->
  {#each CREDIT_GROUPS as group (group.id)}
    {@const spans = GROUP_SPANS.get(group.id) ?? []}
    <section
      id={group.anchor}
      class={`cred-section tone-${group.tone} rounded-[8px] border border-border bg-[var(--card)] overflow-hidden shadow-none`}
      aria-labelledby={`hdr-${group.id}`}
    >
      <header class="cred-sec-hdr flex items-start gap-3 border-b border-border bg-[var(--background)]/60 px-5 py-3.5">
        <span class="cred-sec-icon size-4 shrink-0 mt-1 inline-flex items-center justify-center" aria-hidden="true">
          <span class={['size-4 shrink-0', sectionIcons[group.iconId] ?? 'icon-[lucide--award]']} aria-hidden="true"
          ></span>
        </span>
        <div class="cred-sec-copy min-w-0 flex-1">
          <div class="flex items-center justify-between gap-2 flex-wrap">
            <div class="cred-sec-kicker font-mono text-[10px] font-bold tracking-[0.12em] uppercase">
              {group.kicker}
            </div>
            <span
              class="font-mono text-[10px] font-semibold uppercase tracking-[0.08em] text-muted-foreground tabular-nums"
            >
              {group.entries.length} entries
            </span>
          </div>
          <h2
            id={`hdr-${group.id}`}
            class="cred-sec-title m-0 mt-0.5 mb-1 font-display text-lg font-extrabold text-foreground tracking-tight text-balance"
          >
            {group.title}
          </h2>
          <p class="cred-sec-intro m-0 text-xs leading-relaxed text-muted-foreground max-w-[72ch] text-pretty">
            {group.intro}
          </p>
        </div>
      </header>

      <div class="cred-grid grid grid-cols-1 md:grid-cols-2 gap-px bg-[var(--border)]">
        {#each group.entries as entry, idx (entry.id)}
          <article
            class={[
              'cred-card bg-[var(--card)] p-4 min-w-0 rounded-none border-0 shadow-none',
              { 'is-wide md:col-span-2': spans[idx] },
            ]}
            data-credit-id={entry.id}
          >
            <div class="cred-card-top">
              <div class="cred-card-titles min-w-0 flex-auto">
                <h3
                  class="cred-card-name m-0 text-[14.5px] font-bold text-foreground leading-snug tracking-tight text-balance"
                >
                  {entry.name}
                </h3>
                <div class="cred-card-author mt-0.5 text-xs text-muted-foreground leading-snug text-balance">
                  by <strong class="font-semibold text-foreground/90">{entry.author}</strong>
                </div>
              </div>
              {#if entry.version || entry.license}
                <div class="cred-card-badges">
                  {#if entry.version}
                    <span class="cred-pill is-ver">{entry.version}</span>
                  {/if}
                  {#if entry.license}
                    <span class="cred-pill is-lic">{entry.license}</span>
                  {/if}
                </div>
              {/if}
            </div>

            <div
              class="cred-card-role mt-2 inline-flex self-start items-center px-1.5 py-0.5 rounded-[4px] bg-[var(--surface-elevated)] border border-border font-mono text-[10.5px] font-semibold tracking-tight leading-snug text-balance"
            >
              {entry.role}
            </div>
            <p class="cred-card-desc mt-2 mb-0 text-xs leading-relaxed text-muted-foreground text-pretty">
              {entry.details}
            </p>

            {#if entry.roster && entry.roster.length > 0}
              <dl class="cred-roster">
                {#each entry.roster as row (row.label)}
                  <div class="cred-roster-row flex flex-col gap-0.5">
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
                      <Button
                        variant="outline"
                        size="sm"
                        class="cred-link no-underline"
                        href={entry.url}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        <span
                          aria-hidden="true"
                          class="icon-[lucide--external-link] size-3.5 shrink-0 text-muted-foreground"
                        ></span>
                        <span>{entry.urlLabel || 'Source'}</span>
                      </Button>
                    {/if}
                    {#if entry.secondaryUrl}
                      <Button
                        variant="outline"
                        size="sm"
                        class="cred-link no-underline"
                        href={entry.secondaryUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        <span
                          aria-hidden="true"
                          class="icon-[lucide--external-link] size-3.5 shrink-0 text-muted-foreground"
                        ></span>
                        <span>{entry.secondaryUrlLabel || 'More'}</span>
                      </Button>
                    {/if}
                  </div>
                {/if}
              </footer>
            {/if}
          </article>
        {/each}
      </div>
    </section>
  {/each}

  <!-- Closing Note -->
  <aside
    class="cred-closing-note rounded-[8px] border border-border bg-[var(--card)] px-5 py-3.5 text-xs leading-relaxed text-muted-foreground"
    aria-label="Corrections and Attribution Policy"
  >
    <p class="m-0">
      <strong class="font-semibold text-foreground">Missing an attribution or notice?</strong> Boundless Black 2 Vol. II
      strives to credit every upstream creator, patch author, reverse engineer, and open-source dependency accurately.
      If your work is referenced or depended on and needs an updated credit or link, please open an issue or pull
      request on
      <Link href="https://github.com/wSedlacek/bw2-boundless" external>wSedlacek/bw2-boundless</Link>.
    </p>
  </aside>
</section>
