<script lang="ts">
  import { REPOSITORY, REPOSITORY_URL } from '$lib/repository';
  import CreditsHeader from './CreditsHeader.svelte';
  import { scrollBehavior } from '$lib/guide-motion';
  import { Button } from '$lib/components/ui/button';
  import { Link } from '$lib/components/ui-extras/link/index.js';
  import { onMount } from 'svelte';
  import { CREDIT_GROUPS, FAN_PROJECT_NOTICE } from '../lib/credits-data';
  import { getLang } from '../lib/i18n';

  const lang = $derived(getLang());
  let activeAnchor = $state<string>('credits-legal');
  let query = $state('');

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
    { anchor: 'credits-legal', label: 'Legal Notice', iconId: 'shield', count: 0, group: 'Policy' },
    ...CREDIT_GROUPS.map((g, idx) => ({
      anchor: g.anchor,
      label: g.shortTitle,
      iconId: g.iconId,
      count: g.entries.length,
      group: idx === 0 ? 'Attributions' : '',
    })),
  ];

  const totalCredits = CREDIT_GROUPS.reduce((sum, g) => sum + g.entries.length, 0);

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

  const filteredGroups = $derived.by(() => {
    const q = query.trim().toLowerCase();
    if (!q) {
      return CREDIT_GROUPS.map((g) => ({
        group: g,
        entries: g.entries,
        spans: computeCardSpans(g.entries),
      }));
    }
    return CREDIT_GROUPS.map((g) => {
      const entries = g.entries.filter((e) => {
        const rosterTxt = (e.roster || []).map((r) => `${r.label} ${r.names}`).join(' ');
        return `${e.name} ${e.author} ${e.role} ${e.version || ''} ${e.license || ''} ${e.details} ${(e.tags || []).join(' ')} ${rosterTxt}`
          .toLowerCase()
          .includes(q);
      });
      return { group: g, entries, spans: computeCardSpans(entries) };
    }).filter((item) => item.entries.length > 0);
  });

  const matchingCount = $derived(filteredGroups.reduce((sum, g) => sum + g.entries.length, 0));

  function jumpToGroup(anchor: string) {
    activeAnchor = anchor;
    const el = document.getElementById(anchor);
    if (!el) {
      return;
    }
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
      if (id === 'vol-features' || id.startsWith('features-')) {
        w().setGuideView?.('features', id.startsWith('features-') ? id : '');
      } else if (id === 'vol-methodology') {
        w().setGuideView?.('methodology');
      } else {
        w().setGuideView?.('guide', id);
      }
    }
  }

  onMount(() => {
    const targets = JUMP_ITEMS.flatMap((it) => {
      const el = document.getElementById(it.anchor);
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

<article
  id="vol-credits"
  class="cred-page flex w-full flex-col text-[14px] leading-[1.6] text-muted-foreground"
  aria-label="Credits, Patch Sources and Attributions"
  data-lang={lang}
>
  <CreditsHeader onJump={jumpToGroup} onNavigate={followGuideLink} />

  <div class="mx-auto w-full max-w-[1280px] px-3.5 pt-5 pb-12 sm:px-6 sm:pt-7">
    <div class="cred-book">
      <!-- Sticky Left Rail -->
      <nav class="cred-nav" aria-label="Credits Sections">
        <div class="cred-rail">
          {#each JUMP_ITEMS as item, i (item.anchor)}
            {#if item.group}
              <div class="cred-rail-group">{item.group}</div>
            {/if}
            <button
              type="button"
              class="cred-rail-link"
              aria-current={activeAnchor === item.anchor ? 'location' : undefined}
              data-jump={item.anchor}
              onclick={() => jumpToGroup(item.anchor)}
            >
              <span class={sectionIcons[item.iconId] ?? 'icon-[lucide--award]'} aria-hidden="true"></span>
              <span class="cred-rail-lbl">{item.label}</span>
              <small>{item.count ? item.count : String(i + 1).padStart(2, '0')}</small>
            </button>
          {/each}

          <div class="cred-rail-group">Related</div>
          <button type="button" class="cred-rail-link" onclick={() => followGuideLink('vol-features')}>
            <span class="icon-[lucide--layers]" aria-hidden="true"></span>
            <span class="cred-rail-lbl">Features by Layer</span>
          </button>
        </div>

        <div class="cred-compact-nav">
          <span aria-hidden="true" class="icon-[lucide--list] size-4 shrink-0 text-muted-foreground"></span>
          <select
            aria-label="Jump to credits section"
            value={activeAnchor}
            onchange={(e) => jumpToGroup(e.currentTarget.value)}
          >
            {#each JUMP_ITEMS as item, i (item.anchor)}
              <option value={item.anchor}>{String(i + 1).padStart(2, '0')} · {item.label}</option>
            {/each}
          </select>
        </div>
      </nav>

      <!-- Main Editorial Column -->
      <div class="cred-chapters min-w-0 flex flex-col">
        <!-- Prominent Fan Project & Legal Disclaimer Plate -->
        <section id="credits-legal" class="cred-chapter" aria-labelledby="cred-legal-heading">
          <article
            class="cred-legal-card rounded-[8px] border border-border border-l-[3px] border-l-[var(--warning-border)] bg-[var(--card)] overflow-hidden shadow-none"
          >
            <header
              class="cred-legal-head flex items-start gap-2.5 border-b border-border bg-[var(--background)]/60 px-5 py-3.5"
            >
              <span aria-hidden="true" class="icon-[lucide--shield] size-4 shrink-0 mt-1 text-warning"></span>
              <div class="min-w-0">
                <div class="font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-warning">
                  Legal &amp; Non-Affiliation Notice
                </div>
                <h2
                  id="cred-legal-heading"
                  class="m-0 mt-0.5 font-display text-base font-extrabold tracking-tight text-foreground text-balance"
                >
                  {FAN_PROJECT_NOTICE.headline}
                </h2>
              </div>
            </header>

            <div class="px-5 py-4 flex flex-col gap-2 text-[13px] leading-relaxed text-muted-foreground">
              <p class="m-0 font-semibold text-foreground max-w-[74ch] text-pretty">{FAN_PROJECT_NOTICE.summary}</p>
              <p class="m-0 max-w-[74ch] text-pretty">{FAN_PROJECT_NOTICE.trademarks}</p>
              <p class="m-0 max-w-[74ch] text-pretty">{FAN_PROJECT_NOTICE.noRoms}</p>
            </div>

            <div
              class="cred-project-bar flex items-center justify-between gap-y-2.5 gap-x-4 flex-wrap border-t border-border bg-[var(--background)]/45 px-5 py-2.5"
            >
              <div class="flex flex-col gap-0.5 text-xs text-foreground">
                <span class="font-mono text-[10px] font-bold tracking-[0.1em] uppercase text-muted-foreground">
                  Vol. II &amp; Companion Maintainer
                </span>
                <strong class="font-semibold text-foreground">{FAN_PROJECT_NOTICE.maintainer}</strong>
              </div>
              <div class="flex flex-wrap gap-2">
                {#each FAN_PROJECT_NOTICE.repos as repo (repo.url)}
                  <Button
                    variant="outline"
                    size="sm"
                    class="no-underline"
                    href={repo.url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    <span
                      aria-hidden="true"
                      class="icon-[lucide--external-link] size-3.5 shrink-0 text-muted-foreground"
                    ></span>
                    <span>{repo.label}</span>
                  </Button>
                {/each}
              </div>
            </div>
          </article>

          <!-- Search & Filter Bar -->
          <div class="cred-search-bar flex items-center justify-between gap-3 flex-wrap">
            <label
              class="cred-search-input flex items-center gap-2.5 rounded-[6px] border border-border bg-[var(--card)] px-3 py-2 flex-1 max-w-[460px] min-w-[220px]"
            >
              <span aria-hidden="true" class="icon-[lucide--search] size-4 text-muted-foreground shrink-0"></span>
              <input
                type="search"
                bind:value={query}
                placeholder="Filter by creator, patch, artist, license, or tool…"
                aria-label="Filter credits"
                class="w-full bg-transparent border-0 p-0 text-[13.5px] text-foreground outline-none"
              />
              {#if query}
                <button
                  type="button"
                  class="text-xs font-mono text-muted-foreground hover:text-foreground bg-transparent border-0 cursor-pointer px-1"
                  onclick={() => (query = '')}
                >
                  Clear
                </button>
              {/if}
            </label>
            <span class="font-mono text-[11px] font-semibold text-muted-foreground tabular-nums">
              Showing {matchingCount} of {totalCredits} credits
            </span>
          </div>
        </section>

        <!-- Structured Attribution Groups -->
        {#if filteredGroups.length === 0}
          <div
            class="rounded-[8px] border border-border bg-[var(--card)] p-6 text-center text-sm text-muted-foreground"
          >
            No attribution entries match <strong class="text-foreground">“{query}”</strong>.
          </div>
        {:else}
          {#each filteredGroups as { group, entries, spans } (group.id)}
            <section
              id={group.anchor}
              class={`cred-chapter cred-group-section tone-${group.tone}`}
              aria-labelledby={`hdr-${group.id}`}
            >
              <header class="flex flex-col gap-1.5 pb-1">
                <div class="flex items-center justify-between gap-2 flex-wrap">
                  <div
                    class="cred-sec-kicker font-mono text-[10px] font-bold tracking-[0.14em] uppercase inline-flex items-center gap-1.5"
                  >
                    <span
                      class={['size-3.5 shrink-0', sectionIcons[group.iconId] ?? 'icon-[lucide--award]']}
                      aria-hidden="true"
                    ></span>
                    <span>{group.kicker}</span>
                  </div>
                  <span
                    class="font-mono text-[10px] font-semibold uppercase tracking-[0.08em] text-muted-foreground tabular-nums"
                  >
                    {entries.length}
                    {entries.length === 1 ? 'entry' : 'entries'}
                  </span>
                </div>
                <h2
                  id={`hdr-${group.id}`}
                  class="cred-chapter-title m-0 font-display font-extrabold text-foreground tracking-tight text-balance"
                >
                  {group.title}
                </h2>
                <p class="m-0 text-[13px] leading-relaxed text-muted-foreground max-w-[74ch] text-pretty">
                  {group.intro}
                </p>
              </header>

              <div
                class={`cred-section tone-${group.tone} rounded-[8px] border border-border bg-[var(--card)] overflow-hidden shadow-none`}
              >
                <div class="cred-grid grid grid-cols-1 md:grid-cols-2 gap-px bg-[var(--border)]">
                  {#each entries as entry, idx (entry.id)}
                    <article
                      id={`credits-entry-${entry.id}`}
                      class={[
                        'cred-card bg-[var(--card)] p-4 min-w-0 rounded-none border-0 shadow-none scroll-mt-[calc(var(--topbar-h)+24px)]',
                        { 'is-wide md:col-span-2': spans[idx] },
                      ]}
                      data-credit-id={entry.id}
                    >
                      <div class="flex flex-col flex-1 min-w-0">
                        <div class="cred-card-top">
                          <div class="min-w-0 flex-auto">
                            <h3
                              class="cred-card-name m-0 text-[14.5px] font-bold text-foreground leading-snug tracking-tight text-balance"
                            >
                              {entry.name}
                            </h3>
                            <div
                              class="cred-card-author mt-0.5 text-xs text-muted-foreground leading-snug text-balance"
                            >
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
                        <p class="mt-2 mb-0 text-xs leading-relaxed text-muted-foreground text-pretty">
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
                      </div>

                      {#if (entry.tags && entry.tags.length > 0) || entry.url || entry.secondaryUrl}
                        <footer class="cred-card-foot">
                          {#if entry.tags && entry.tags.length > 0}
                            <div class="flex flex-wrap gap-1.5">
                              {#each entry.tags as tag (tag)}
                                <span class="cred-tag">{tag}</span>
                              {/each}
                            </div>
                          {/if}
                          {#if entry.url || entry.secondaryUrl}
                            <div class="flex flex-wrap gap-2">
                              {#if entry.url}
                                <Button
                                  variant="outline"
                                  size="sm"
                                  class="no-underline"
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
                                  class="no-underline"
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
              </div>
            </section>
          {/each}
        {/if}

        <!-- Closing Note -->
        <aside
          class="cred-closing-note mt-5 rounded-[8px] border border-border bg-[var(--card)] px-5 py-3.5 text-xs leading-relaxed text-muted-foreground"
          aria-label="Corrections and Attribution Policy"
        >
          <p class="m-0">
            <strong class="font-semibold text-foreground">Missing an attribution or notice?</strong> Boundless Black 2
            Vol. II strives to credit every upstream creator, patch author, reverse engineer, and open-source dependency
            accurately. If your work is referenced or depended on and needs an updated credit or link, please open an
            issue or pull request on
            <Link href={REPOSITORY_URL} external>{REPOSITORY}</Link>.
          </p>
        </aside>
      </div>
    </div>
  </div>
</article>

<style>
  .cred-book {
    display: grid;
    grid-template-columns: 204px minmax(0, 1fr);
    gap: 32px;
    align-items: start;
  }
  .cred-nav {
    position: sticky;
    top: calc(var(--topbar-h) + 16px);
    align-self: start;
    z-index: 5;
    min-width: 0;
  }
  .cred-rail {
    padding-right: 14px;
    border-right: 1px solid var(--border);
    max-height: calc(100dvh - var(--topbar-h) - 32px);
    overflow-y: auto;
    scrollbar-width: thin;
  }
  .cred-rail-group {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.625rem;
    letter-spacing: 0.14em;
    font-weight: 700;
    text-transform: uppercase;
    color: var(--muted-foreground);
    padding: 16px 8px 6px;
  }
  .cred-rail-group:first-child {
    padding-top: 2px;
  }
  .cred-rail-link {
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
  .cred-rail-link > span:first-child {
    width: 14px;
    height: 14px;
    flex-shrink: 0;
    opacity: 0.78;
  }
  .cred-rail-lbl {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .cred-rail-link small {
    margin-left: auto;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.65625rem;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
  .cred-rail-link:hover {
    background: var(--surface-elevated);
    color: var(--foreground);
  }
  .cred-rail-link[aria-current] {
    background: var(--surface-elevated);
    color: var(--foreground);
    font-weight: 700;
    box-shadow: inset 2px 0 0 var(--primary);
  }
  .cred-rail-link[aria-current] > span:first-child,
  .cred-rail-link[aria-current] small {
    color: var(--milestone-fg);
    opacity: 1;
  }
  .cred-compact-nav {
    display: none;
  }
  .cred-chapters {
    counter-reset: cred-chapter;
  }
  .cred-chapter {
    display: flex;
    flex-direction: column;
    gap: 14px;
    padding: 26px 0;
    border-top: 1px solid var(--border);
    scroll-margin-top: calc(var(--topbar-h) + 16px);
  }
  .cred-chapter:first-child {
    padding-top: 2px;
    border-top: 0;
  }
  .cred-group-section {
    counter-increment: cred-chapter;
  }
  .cred-chapter-title {
    display: flex;
    align-items: center;
    gap: 10px;
    font-variation-settings:
      'opsz' 72,
      'wght' 760,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(1.22rem, 2vw, 1.55rem);
    line-height: 1.14;
    letter-spacing: -0.024em;
  }
  .cred-chapter-title::before {
    content: counter(cred-chapter, decimal-leading-zero);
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
    border: 1px solid color-mix(in oklch, var(--cred-accent, var(--primary)) 38%, var(--border));
    background: color-mix(in oklch, var(--cred-accent, var(--primary)) 10%, var(--surface-elevated));
    color: var(--cred-accent, var(--milestone-fg));
  }
  .cred-search-input:focus-within {
    outline: 2px solid var(--ring);
  }
  @media (max-width: 1179px) {
    .cred-book {
      grid-template-columns: minmax(0, 1fr);
      gap: 0;
    }
    .cred-nav {
      top: var(--topbar-h);
      background: var(--background);
      border-bottom: 1px solid var(--border);
      margin: 0 -14px 14px;
      padding: 0 14px;
    }
    .cred-rail {
      display: none;
    }
    .cred-compact-nav {
      display: flex;
      align-items: center;
      height: 44px;
      gap: 8px;
    }
    .cred-compact-nav select {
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
